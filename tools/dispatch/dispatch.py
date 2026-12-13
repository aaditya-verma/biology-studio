#!/usr/bin/env python3
"""Biology Studio — job queue (W5b, D-116; design: Studio home handoff\\w5-commit-queue items 1–11). Owner doc: tools/dispatch/README.md.

Jobs are rows in Studio home `handoff\\queue.json`, never scheduled tasks. The Dispatcher tick (`desk.py --tick`, the one scheduled task
`Bio · Dispatcher`) is the ONLY writer of queue.json. Each tick it:
  1. applies new owner commands from `handoff\\dispatch-commands.json` (written by the dispatch.html buttons, any chat, or this file's flags);
  2. marks rows done (their step is done / in owner check, or their handoff has a Committed line);
  3. works out which rows are ready (needs, lane free, laptop clone clean + in sync, the row's own gates, no integrity alert, not waiting on you);
  4. starts at most 1 job per lane (lock · gpu · free), in queue order, inside the usage budget (daily jobs + minutes, cool-down, night window);
     run now skips the budget, never a safety gate. Part 1 (cloud build) only HANDS OUT a job: the row goes to `running` with `hand: true`
     and the owner gets one notice with the chat name and prompt ("ready, run by hand", item 4). Part 2 (laptop) launches it (HAND_ONLY).
  5. reports the stale-check (rows whose files are missing, needs loops, placeholder clashes, long runs, orphans) — report only;
  6. writes `out/live/dispatch.html` in the laptop clone (the status page, linked from the live hub) and gives desk.py the public view
     (desk.json schema 2 `queue`: ids, states and counts — no titles, prompts or paths).

  python tools/dispatch/dispatch.py --check [--only ID]           # validate queue.json + commands file, print the board; writes nothing
  python tools/dispatch/dispatch.py --preview | --dry-run         # = --check (RULES I5); with a control flag, --dry-run shows the command, writes nothing
  python tools/dispatch/dispatch.py --run-now P1b                 # owner controls: each adds one command for the next tick
  python tools/dispatch/dispatch.py --run-next | --pause-all | --resume-all | --pause ID | --resume ID | --retry ID
  python tools/dispatch/dispatch.py --hold lock|gpu | --release lock|gpu | --move ID up|down|top | --skip ID --reason "why"
  python tools/dispatch/dispatch.py --budget-today 120m|4|ignore|reset | --result ID done|failed|partial [--reason "note"]
  python tools/dispatch/dispatch.py --serve [--port 8798]         # the status page with working buttons (laptop, localhost only)
  python tools/dispatch/dispatch.py --page-check                  # dispatch.html on every layout-check size (Playwright)
  python tools/dispatch/dispatch.py --selftest                    # pure rules + files, no network, no git (also in CI)
  --home <dir>  Studio home (default: found from this file, or BIO_STUDIO_HOME) · --debug  print every rule as it runs
"""
import argparse, contextlib, copy, datetime as dt, hashlib, html, http.server, json, os, re, secrets, sys, tempfile, threading, time
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
# EDIT: settings
QUEUE_FILE = "queue.json"                 # in <Studio home>/handoff — the Dispatcher is its only writer (W5b.q2)
COMMANDS_FILE = "dispatch-commands.json"  # in <Studio home>/handoff — written by the page, chats and the flags below; the tick only reads it
SCHEMA = 1
HAND_ONLY = True          # Part 1 (W5b.q1): a started job is handed to the owner, never launched. Part 2 sets False once launching is tested.
KINDS = ["commit", "build", "render", "research", "check"]
LANES = ["lock", "gpu", "free"]
ROW_STATES = ["waiting", "ready", "running", "done", "failed", "paused", "skipped"]
GATES = {   # EDIT: a row's own gates (`gate` list) — each must pass before the row may start
    "ci_green": "the newest CI run on main is green",
    "lock_free": "the build lock is free",
    "no_open_build_run": "no open run on a lock step",
    "handoff_ready": "the row's handoff folder has a README and no Committed line",
    "gpu_idle": "the laptop GPU is idle (nvidia-smi; Part 2 — unknown in the cloud)",
}
GATE_WORD = {"ci_green": "CI must be green", "lock_free": "the build lock must be free", "no_open_build_run": "no open build run",
             "handoff_ready": "its handoff must be ready", "gpu_idle": "the GPU must be idle"}    # EDIT: how a gate reads in a waiting reason
MAX_ATTEMPTS = 2          # 2 failures → paused + notify (item 4)
COOL_MIN = 10             # minutes between two starts (item 11)
POKE_MIN = 5              # a poke within this many minutes of the last one is ignored (logged)
DAY_JOBS = 4              # default daily cap on started jobs (run now skips it); owner: --budget-today 6
NIGHT = None              # EDIT: (from_h, to_h) IST hours when unattended chaining may start jobs, e.g. (22, 7); None = any hour
KIND_MIN = {"commit": 20, "build": 60, "render": 90, "research": 60, "check": 15}   # minutes counted against the budget when a row has no `minutes`
CMD_MAX_H = 24            # an owner command older than this is refused, not applied late
RUN_FLAG_H = 6            # a running row (or open run) older than this is stale
LOG_N, RESULTS_N = 20, 10
ID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9.-]{0,39}$")
ROW_KEYS = ["id", "title", "kind", "step", "handoff", "prompt", "chat", "needs", "lane", "gate", "status", "attempts", "last_run",
            "last_result", "created_by", "notes", "minutes", "run_now", "hand"]
CMDS = {   # command → needs a job id · an argument
    "run-now": (True, None), "run-next": (False, None), "pause-all": (False, None), "resume-all": (False, None),
    "pause": (True, None), "resume": (True, None), "hold": (False, "lane"), "release": (False, "lane"), "move": (True, "where"),
    "budget-today": (False, "budget"), "skip": (True, "reason"), "retry": (True, None), "result": (True, "result"),
}
RESULTS = ["done", "failed", "partial"]
COMMITTED_RE = re.compile(r"^[>*\s]*(?:[\w.]+ )?committed (?:[0-9a-f]{7,40}\b|\d{1,2} [A-Z][a-z]{2}\b)", re.I | re.M)   # = desk.py
ALERT_RE = re.compile(r"^\s*INTEGRITY-ALERT\b(.*)$", re.M)
PLACEHOLDER_RE = re.compile(r"\b(D-\?[A-Za-z0-9]+[a-z]|R\?[A-Za-z0-9.]+-\d\d)\b")      # item 3: D-?<step><letter>, R?<step>-nn
ORPHAN_SKIP = {"w5-commit-queue"}   # EDIT: handoff folders that are design notes, never a queue row
DEBUG = False


def dbg(*a):
    if DEBUG:
        print("[dispatch]", *a)


class QueueError(Exception):
    pass


def stamp(d):
    return d.astimezone(IST).strftime("%Y-%m-%d %H:%M IST")


def parse_stamp(s):
    for f in ("%Y-%m-%d %H:%M IST", "%Y-%m-%d %H:%M"):
        try:
            return dt.datetime.strptime(s, f).replace(tzinfo=IST)
        except (TypeError, ValueError):
            pass
    return None


# ---- files ----
def empty_queue():
    return {"schema": SCHEMA, "rows": [], "state": {}, "results": [], "log": [], "applied": []}


def read_json(p, what):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8-sig"))      # a BOM from Notepad / PowerShell 5 is fine (G-Eng r4 S2)
    except FileNotFoundError:
        return None
    except (OSError, ValueError, RecursionError) as e:
        raise QueueError(f"{what} is not readable JSON ({type(e).__name__})")


def write_atomic(p, obj):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    for n in range(10):          # Windows: another program may hold the file open for a moment (G-Eng S7)
        try:
            os.replace(tmp, p)
            return
        except PermissionError:
            time.sleep(0.1 * (n + 1))
    tmp.unlink(missing_ok=True)
    raise QueueError(f"{p.name} is busy — try again")


def load_queue(handoff):
    q = read_json(Path(handoff) / QUEUE_FILE, QUEUE_FILE)
    return empty_queue() if q is None else q


def load_commands(handoff):
    c = read_json(Path(handoff) / COMMANDS_FILE, COMMANDS_FILE)
    if c is None:
        return []
    if not isinstance(c, dict) or not isinstance(c.get("commands"), list):
        raise QueueError(f"{COMMANDS_FILE} has no commands list")
    return c["commands"]


@contextlib.contextmanager
def file_lock(p, wait_s=10):
    """A lock file beside the commands file: the page, chats and flags may append at the same time."""
    lk = Path(str(p) + ".lock")
    lk.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    while True:
        try:
            fd = os.open(lk, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except (FileExistsError, PermissionError):      # Windows: PermissionError while the old lock file is being deleted
            try:
                old = time.time() - lk.stat().st_mtime > 60
            except FileNotFoundError:           # released between the two calls, or the folder can't be written (G-Eng r2 S1, r6 S2)
                old = False
                if time.time() - t0 > wait_s:
                    raise QueueError("the commands file can't be written here")
            if old:
                try:
                    lk.unlink(missing_ok=True)
                except OSError:
                    raise QueueError("the commands file is busy — try again")
            elif time.time() - t0 > wait_s:
                raise QueueError("the commands file is busy — try again")
            time.sleep(0.05)
    try:
        yield
    finally:
        os.close(fd)
        lk.unlink(missing_ok=True)


def add_command(handoff, cmd, job=None, arg=None, by=None, now=None, source="cli", dry=False):
    """Append one owner command (validated first). Returns the stored command. The tick applies it."""
    now = now or dt.datetime.now(IST)
    c = {"id": f"c{now.strftime('%Y%m%d%H%M%S')}-{secrets.token_hex(3)}", "cmd": cmd, "job": job, "arg": arg, "by": by,
         "at": now.astimezone(IST).strftime("%Y-%m-%d %H:%M"), "source": source}
    why = cmd_shape(c)
    if why:
        raise QueueError(why)
    if dry:              # --dry-run: checked and shown, nothing written (RULES I5)
        return c
    p = Path(handoff) / COMMANDS_FILE
    with file_lock(p):
        cur = read_json(p, COMMANDS_FILE)
        cur = {"schema": 1, "commands": []} if cur is None else cur
        if not isinstance(cur, dict) or not isinstance(cur.get("commands"), list):
            raise QueueError(f"{COMMANDS_FILE} has no commands list")
        cur["commands"].append(c)
        write_atomic(p, cur)
    return c


# ---- validation ----
def validate(q, steps_by=None):
    """Errors in queue.json (list of str). A queue with errors is shown, never run."""
    E = []
    if not isinstance(q, dict) or q.get("schema") != SCHEMA or not isinstance(q.get("rows"), list):
        return [f"queue.json: schema {SCHEMA} with a rows list expected"]
    for k, t in (("state", dict), ("applied", list), ("log", list), ("results", list)):
        if k in q and not isinstance(q[k], t):
            E.append(f"queue.json: `{k}` must be {'an object' if t is dict else 'a list'}")
    if E:
        return E
    if any(not isinstance(x, str) for x in q.get("applied") or []) or any(not isinstance(x, dict) for x in (q.get("log") or []) + (q.get("results") or [])):
        E.append("queue.json: applied holds command ids; log and results hold objects")
    st = q.get("state") if isinstance(q.get("state"), dict) else {}
    if "hold" in st and not (isinstance(st["hold"], list) and all(x in LANES for x in st["hold"])):
        E.append("queue.json: state.hold must be a list of lanes")
    bud = st.get("budget")
    I = lambda x: isinstance(x, int) and not isinstance(x, bool) and x >= 0
    if "budget" in st and not (isinstance(bud, dict) and all(I(bud.get(k, 0)) for k in ("jobs", "minutes"))
                               and all(bud.get(k) is None or I(bud[k]) for k in ("jobs_cap", "minutes_cap"))):
        E.append("queue.json: state.budget must be an object of whole numbers (jobs, minutes, jobs_cap, minutes_cap)")
    if E:
        return E
    ids = [r.get("id") if isinstance(r, dict) else None for r in q["rows"]]
    for n, r in enumerate(q["rows"]):
        if not isinstance(r, dict):
            E.append(f"row {n + 1}: not an object")
            continue
        i = r.get("id")
        tag = i if isinstance(i, str) else f"row {n + 1}"
        if not isinstance(i, str) or not ID_RE.match(i):
            E.append(f"{tag}: id must be letters, digits, . or - (≤ 40)")
        elif ids.count(i) > 1:
            E.append(f"{i}: id used twice")
        for k in r:
            if k not in ROW_KEYS:
                E.append(f"{tag}: unknown field `{k}`")
        if r.get("kind") not in KINDS:
            E.append(f"{tag}: kind must be one of {KINDS}")
        if r.get("lane") not in LANES:
            E.append(f"{tag}: lane must be one of {LANES}")
        if r.get("status") not in ROW_STATES:
            E.append(f"{tag}: status must be one of {ROW_STATES}")
        if not isinstance(r.get("needs", []), list) or not isinstance(r.get("gate", []), list) \
                or not all(isinstance(x, str) for x in (r.get("needs") or []) + (r.get("gate") or [])):
            E.append(f"{tag}: needs and gate are lists of names")
            continue
        bad = [k for k in ("step", "handoff", "title", "prompt", "chat", "last_run", "last_result", "notes", "created_by")
               if r.get(k) is not None and not isinstance(r[k], str)]
        if bad:
            E.append(f"{tag}: {', '.join(bad)} must be text")
            continue
        for g in r.get("gate", []):
            if g not in GATES:
                E.append(f"{tag}: unknown gate `{g}`")
        for x in r.get("needs", []):
            if x == i:
                E.append(f"{tag}: needs itself")
            elif x not in ids and (steps_by is None or x not in steps_by):
                E.append(f"{tag}: needs `{x}` — no such row or step")
        if r.get("step") is not None and steps_by is not None and r["step"] not in steps_by:
            E.append(f"{tag}: step `{r['step']}` not in steps.json")
        need = step_lanes(r, {"steps": steps_by or {}})
        if need and isinstance(r.get("lane"), str) and r.get("lane") not in need:
            E.append(f"{tag}: lane must be {' or '.join(sorted(need))} (its step / a commit holds {', '.join(sorted(need))})")
        if r.get("kind") == "commit" and not r.get("handoff"):
            E.append(f"{tag}: a commit row names its handoff folder")
        a = r.get("attempts", 0)
        if not isinstance(a, int) or isinstance(a, bool) or a < 0:
            E.append(f"{tag}: attempts is a whole number")
        m = r.get("minutes")
        if m is not None and (not isinstance(m, int) or isinstance(m, bool) or m <= 0):
            E.append(f"{tag}: minutes is a whole number > 0")
    for c in cycles(q["rows"]):
        E.append("needs loop: " + " → ".join(c))
    return E


def cycles(rows):
    """Needs loops, each once — an iterative three-colour walk, O(rows + needs) (G-Eng r4 M2: the old path walk was exponential)."""
    by = {r["id"]: r for r in rows if isinstance(r, dict) and isinstance(r.get("id"), str)}
    nxt = {i: [x for x in (r.get("needs") if isinstance(r.get("needs"), list) else []) if isinstance(x, str) and x in by] for i, r in by.items()}
    colour, out, seen = {i: 0 for i in by}, [], set()       # 0 not seen · 1 on the current path · 2 finished
    for root in by:
        if colour[root]:
            continue
        path, stack = [root], [iter(nxt[root])]
        colour[root] = 1
        while stack:
            x = next(stack[-1], None)
            if x is None:
                colour[path.pop()] = 2
                stack.pop()
            elif colour[x] == 1:
                loop = path[path.index(x):] + [x]
                key = frozenset(loop)
                if key not in seen:
                    seen.add(key)
                    out.append(loop)
            elif colour[x] == 0:
                colour[x] = 1
                path.append(x)
                stack.append(iter(nxt[x]))
    return out


def cmd_name(c):
    """The command's name if it is one of CMDS, else '?' (a list or object never reaches a set lookup; G-Eng r4 M1)."""
    x = c.get("cmd") if isinstance(c, dict) else None
    return x if isinstance(x, str) and x in CMDS else "?"


def cmd_shape(c):
    """None if the command is well formed, else why (fixed wording, safe to publish)."""
    if cmd_name(c) == "?":
        return "unknown command"
    need_job, arg = CMDS[c["cmd"]]
    if need_job and not (isinstance(c.get("job"), str) and ID_RE.match(c["job"])):
        return "a job id is needed"
    a = c.get("arg")
    if arg == "lane" and a not in ("lock", "gpu"):
        return "lane must be lock or gpu"
    if arg == "where" and a not in ("up", "down", "top"):
        return "move: up, down or top"
    if arg == "budget" and budget_arg(a) is None:
        return "budget: 120m, a job count, ignore or reset"
    if arg == "reason" and not (isinstance(a, str) and a.strip() and "\n" not in a and len(a) <= 200):
        return "a one-line reason is needed"
    if arg == "result":
        if not isinstance(a, str) or a.split(" ", 1)[0] not in RESULTS or "\n" in a or len(a) > 200:
            return "result: done, failed or partial"
    if not isinstance(c.get("at"), str) or parse_stamp(c["at"]) is None:
        return "bad time"
    if not isinstance(c.get("id"), str) or not c["id"]:
        return "no command id"
    return None


def budget_arg(a):
    """'120m' → ('minutes', 120) · '4' → ('jobs', 4) · 'ignore' · 'reset' · else None."""
    if not isinstance(a, str):
        return None
    a = a.strip().lower()
    if a in ("ignore", "reset"):
        return (a, None)
    m = re.match(r"^(\d{1,4})\s*m(?:in)?$", a)
    if m:
        return ("minutes", int(m.group(1)))
    m = re.match(r"^(\d{1,2})$", a)
    return ("jobs", int(m.group(1))) if m else None


# ---- the world a tick sees (built by desk.py from the dispatcher clone; a test builds it by hand) ----
def world_of(now, steps, owner, lock, laptop_ok, ci_green, handoffs, day_min, gpu_idle=None):
    """lock: 'free' | 'held' | None (unknown) · laptop_ok: (bool | None, why) · handoffs: scan_handoffs() · gpu_idle: None = can't tell."""
    return {"now": now, "steps": {s["id"]: s for s in steps}, "owner": owner, "lock": lock, "laptop_ok": laptop_ok,
            "ci_green": ci_green, "handoffs": handoffs, "day_min": day_min, "gpu_idle": gpu_idle}


def scan_handoffs(folder):
    """{name: {readme, committed, alerts: [text], placeholders: set}} for each handoff folder (None if the folder is missing)."""
    folder = Path(folder)
    if not folder.is_dir():
        return None
    out = {}
    for p in sorted(folder.iterdir()):
        if not p.is_dir():
            continue
        rd = p / "README.md"
        try:
            text = rd.read_text(encoding="utf-8", errors="replace") if rd.is_file() else ""
        except OSError:          # a locked README is read next tick (G-Eng r5)
            text = ""
        ph = set()
        if not COMMITTED_RE.search(text):          # placeholders matter only in handoffs still open
            for f in sorted(p.rglob("*.md")) + sorted(p.rglob("*.json")):
                with contextlib.suppress(OSError):
                    if f.stat().st_size <= 2_000_000:
                        ph |= set(PLACEHOLDER_RE.findall(f.read_text(encoding="utf-8", errors="replace")))
        out[p.name] = {"readme": rd.is_file(), "committed": bool(COMMITTED_RE.search(text)),
                       "alerts": [m.strip() for m in ALERT_RE.findall(text)], "placeholders": ph}
    return out


def open_runs(world):
    """[(step id, lanes it holds, start)] for every run with no end."""
    out = []
    for s in world["steps"].values():
        lanes = (["lock"] if s.get("lock") else []) + (["gpu"] if "gpu" in (s.get("uses") or []) else [])
        for r in s.get("runs") or []:
            if isinstance(r, dict) and r.get("start") and not r.get("end"):
                out.append((s["id"], lanes, r["start"]))
    return out


def gate_ok(g, row, world):
    """(True | False, why)."""
    if g == "ci_green":
        return (world["ci_green"] is True, "CI on main is not green" if world["ci_green"] is False else "CI state unknown")
    if g == "lock_free":
        return (world["lock"] == "free", "the build lock is held" if world["lock"] == "held" else "lock state unknown")
    if g == "no_open_build_run":
        o = [s for s, lanes, _ in open_runs(world) if "lock" in lanes]
        return (not o, "open run on " + ", ".join(o))
    if g == "handoff_ready":
        h = (world["handoffs"] or {}).get(row.get("handoff") or "")
        if world["handoffs"] is None:
            return False, "handoff folder not found"
        if not h or not h["readme"]:
            return False, f"handoff {safe_name(row.get('handoff'))} has no README"      # a folder name, never free text (G-Eng r3 M1)
        return (not h["committed"], f"handoff {safe_name(row.get('handoff'))} is already committed")
    if g == "gpu_idle":
        return (world["gpu_idle"] is True, "GPU busy" if world["gpu_idle"] is False else "GPU state unknown here")
    return False, f"unknown gate {g}"


# ---- the rules ----
def budget_today(q, world):
    """The day's counters and caps; reset at midnight IST."""
    st = q.setdefault("state", {})
    today = world["now"].astimezone(IST).date().isoformat()
    b = st.get("budget")
    if not isinstance(b, dict) or b.get("date") != today:
        b = st["budget"] = {"date": today, "jobs": 0, "minutes": 0, "jobs_cap": DAY_JOBS, "minutes_cap": world["day_min"], "ignore": False}
    for k, dflt in (("jobs", 0), ("minutes", 0), ("jobs_cap", DAY_JOBS), ("minutes_cap", world["day_min"])):
        b.setdefault(k, dflt)          # a hand-trimmed budget is filled in, never a KeyError (G-Eng r3 S1)
    return b


def budget_block(q, world):
    """Why the budget stops an unattended start now (None = it may start)."""
    b, st, now = budget_today(q, world), q["state"], world["now"]
    if NIGHT and not b.get("ignore"):
        h = now.astimezone(IST).hour
        a, z = NIGHT
        if not (a <= h < z if a < z else h >= a or h < z):
            return f"outside the night window {a}:00–{z}:00"
    last = parse_stamp(st.get("last_start"))
    if last and now - last < dt.timedelta(minutes=COOL_MIN):
        return f"cool-down until {stamp(last + dt.timedelta(minutes=COOL_MIN))[11:16]}"
    if b.get("ignore"):
        return None
    if b["jobs_cap"] is not None and b["jobs"] >= b["jobs_cap"]:
        return f"daily cap: {b['jobs']}/{b['jobs_cap']} jobs"
    if b["minutes_cap"] is not None and b["minutes"] >= b["minutes_cap"]:
        return f"daily cap: {b['minutes']}/{b['minutes_cap']} min"
    return None


def row_min(r):
    return r.get("minutes") or KIND_MIN.get(r.get("kind"), 60)


def owner_wait(row, world):
    """Ids the owner owes for this row (an open owner check on its step, or an open blocking input) — never auto-started (item 11)."""
    s = world["steps"].get(row.get("step") or "")
    if not s:
        return []
    out = [x["id"] for x in s.get("inputs") or [] if x.get("status") == "open" and x.get("blocks") and x.get("for") != "prof"]
    if row.get("kind") == "check" and (s.get("check") or {}).get("state") == "open":
        out.append(s["check"]["id"])        # an owner check is yours: a check row only reminds, it never starts by itself
    return out


def is_done(row, world, rows_by):
    """A row finishes by itself: commit → its handoff has a Committed line · check → its step's owner check passed (or n/a) ·
    any other → its step is done or in owner check."""
    s = world["steps"].get(row.get("step") or "")
    if row.get("kind") == "commit":
        h = (world["handoffs"] or {}).get(row.get("handoff") or "")
        return bool(h and h["committed"])
    if row.get("kind") == "check":
        return bool(s and (s.get("check") or {}).get("state") in ("pass", "na"))
    return bool(s and s.get("status") in ("done", "owner check"))


def need_done(x, world, rows_by):
    if x in rows_by:
        return rows_by[x].get("status") == "done"
    s = world["steps"].get(x)
    return bool(s and s.get("status") in ("done", "owner check"))


def step_lanes(row, world):
    """The lanes a row's work holds: its step's (lock if the step takes the lock, gpu if it uses the GPU) + lock for a commit."""
    s = world["steps"].get(row.get("step") or "") if isinstance(row.get("step"), str) else None
    out = set()
    if s and s.get("lock"):
        out.add("lock")
    if s and "gpu" in (s.get("uses") or []):
        out.add("gpu")
    if row.get("kind") == "commit":
        out.add("lock")
    return out


def holds(row, world):
    """The lanes a row's job occupies while it runs: its own lane + its step's (free is no lane)."""
    return ({row.get("lane")} | step_lanes(row, world)) - {"free", None}


def blockers(row, q, world, rows_by, busy):
    """Safety + order reasons this row can't start now (empty = only the budget may stop it). Never skipped by run now."""
    why = []
    if q["state"].get("paused"):
        why.append("paused (all)")
    for x in row.get("needs") or []:
        if not need_done(x, world, rows_by):
            why.append(f"waits for {x}" + (" (failed)" if x in rows_by and rows_by[x].get("status") in ("failed", "paused")
                                           else " (skipped — retry it or edit the needs)" if x in rows_by and rows_by[x].get("status") == "skipped" else ""))
    s = world["steps"].get(row.get("step") or "")
    if s and s.get("status") not in ("done", "owner check", "in progress", "gates"):
        for x in s.get("needs") or []:       # a step's own needs (steps.json) hold its job too
            if not need_done(x, world, {}):
                why.append(f"step {s['id']} waits for {x}")
    ow = owner_wait(row, world)
    if ow:
        why.append("waiting on you: " + ", ".join(ow))
    h = (world["handoffs"] or {}).get(row.get("handoff") or "")
    if h and h["alerts"]:
        why.append("integrity alert in its handoff")
    for g in row.get("gate") or []:
        ok, w = gate_ok(g, row, world)
        if not ok:
            why.append(f"{GATE_WORD.get(g, g)}: {w}")
    lane = row.get("lane")
    held = holds(row, world)          # every lane the work holds is checked, not only the row's own (G-Eng r4 M3, r5 M1)
    for l in sorted(held & set(q["state"].get("hold") or [])):
        why.append(f"{LANE_NAME.get(l, l)} held for you")
    for l in sorted(held & set(busy)):
        why.append(f"{LANE_NAME.get(l, l)} busy: {busy[l]}")
    if "lock" in held:
        if world["lock"] != "free":
            why.append("the build lock is held" if world["lock"] == "held" else "lock state unknown")
    o = sorted({s for s, lanes, _ in open_runs(world) if held & set(lanes)} | {s for s, _, _ in open_runs(world) if s == row.get("step")})
    if o:          # its own step's open run too, on any lane: that work is already under way (G-Eng r3 M3, r4 S1)
        why.append(f"open run on {', '.join(o)}")
    ok, w = world["laptop_ok"]
    if ok is not True:
        why.append(w or "laptop clone state unknown")
    return why


def note(q, msg, now, kind="log"):
    q.setdefault(kind, []).append({"at": stamp(now), **msg})
    q[kind] = q[kind][-(RESULTS_N if kind == "results" else LOG_N):]


def apply_commands(q, cmds, world, owner):
    """Apply each new, well-formed owner command once. Returns notices. Commands are requests; only the tick changes queue.json."""
    msgs, now = [], world["now"]
    applied = q.setdefault("applied", [])
    rows_by = {r["id"]: r for r in q["rows"]}
    st = q.setdefault("state", {})
    for c in cmds:
        cid = c.get("id") if isinstance(c, dict) else None
        if not isinstance(cid, str) or not cid:          # no id: it can't be applied once only — refused, said once (G-Eng r3 S3)
            key = "noid:" + hashlib.sha1(json.dumps(c, sort_keys=True, default=str).encode("utf-8")).hexdigest()[:12]
            if key not in applied:
                applied.append(key)
                note(q, {"cmd": cmd_name(c), "job": None, "state": "refused",
                         "reason": "no command id", "source": None}, now)
                msgs.append("Command not applied: a command in dispatch-commands.json has no id — add it again with dispatch.py")
            continue
        if cid in applied:
            continue

        applied.append(cid)
        why = cmd_shape(c)
        if not why and (owner is None or c.get("by") != owner):
            why = "only the owner's commands are applied"
        if not why and now - parse_stamp(c["at"]) > dt.timedelta(hours=CMD_MAX_H):
            why = f"older than {CMD_MAX_H} h — send it again"          # a press from days ago never fires late (G-Eng r4/r5)
        r = rows_by.get(c.get("job")) if not why and CMDS[c["cmd"]][0] else None
        if not why and CMDS[c["cmd"]][0] and r is None:
            why = "no such job"
        if not why:
            why = do_command(q, c, r, world)
        note(q, {"cmd": cmd_name(c), "job": r["id"] if r else None,
                 "state": "refused" if why else "applied", "reason": why, "source": c.get("source") if isinstance(c, dict) else None}, now)
        if why:
            msgs.append(f"Command not applied: {cmd_name(c)} {safe_id(c.get('job')) if c.get('job') is not None else ''} — {why}".replace("  ", " "))
        dbg("command", c.get("cmd"), c.get("job"), why or "applied")
    live = {c.get("id") for c in cmds if isinstance(c, dict) and isinstance(c.get("id"), str)}
    live |= {"noid:" + hashlib.sha1(json.dumps(c, sort_keys=True, default=str).encode("utf-8")).hexdigest()[:12]
             for c in cmds if not (isinstance(c, dict) and isinstance(c.get("id"), str) and c.get("id"))}
    q["applied"] = [i for i in applied if i in live]    # an id leaves `applied` only once its command left the file: never replayed (G-Eng M1)
    return msgs


def do_command(q, c, r, world):
    """Change the queue for one command. Returns why it could not, or None."""
    cmd, a, st, rows = c["cmd"], c.get("arg"), q["state"], q["rows"]
    if cmd == "run-now":
        if r["status"] in ("done", "skipped", "running"):
            return f"the job is {r['status']}"
        r["run_now"] = True
        if r["status"] in ("paused", "failed"):
            r["status"] = "waiting"
    elif cmd == "run-next":
        st["run_next"] = True
    elif cmd in ("pause-all", "resume-all"):
        st["paused"] = cmd == "pause-all"
    elif cmd == "pause":
        if r["status"] in ("done", "skipped", "running"):
            return f"the job is {r['status']}"
        r["status"] = "paused"
        r["run_now"] = False            # a Run now pressed before the pause doesn't skip the budget after Resume (G-Eng r4 N3)
    elif cmd == "resume":
        if r["status"] not in ("paused", "failed"):
            return "the job is not paused"
        r["status"] = "waiting"
    elif cmd in ("hold", "release"):
        h = [x for x in st.get("hold") or [] if x != a]
        st["hold"] = h + [a] if cmd == "hold" else h
    elif cmd == "move":           # among the rows still to run, so ↑ ↓ always visibly move it (G-Eng r4 N1)
        live = [k for k, x in enumerate(rows) if x.get("status") in ("waiting", "ready", "paused", "failed")]
        if r["status"] not in ("waiting", "ready", "paused", "failed"):
            return f"the job is {r['status']}"
        k = live.index(rows.index(r))
        t = live[0] if a == "top" else live[max(0, k - 1)] if a == "up" else live[min(len(live) - 1, k + 1)]
        rows.insert(t, rows.pop(rows.index(r)))
    elif cmd == "budget-today":
        b = budget_today(q, world)
        k, v = budget_arg(a)
        if k == "reset":
            b.update(jobs_cap=DAY_JOBS, minutes_cap=world["day_min"], ignore=False)
        elif k == "ignore":
            b["ignore"] = True
        else:
            b[k + "_cap"] = v
            b["ignore"] = False
    elif cmd == "skip":
        if r["status"] in ("done", "running"):
            return f"the job is {r['status']}"
        r["status"] = "skipped"
        r["notes"] = f"skipped: {a.strip()}"
    elif cmd == "retry":
        if r["status"] not in ("failed", "paused", "skipped"):
            return "only a failed, paused or skipped job can be retried"
        r.update(status="waiting", attempts=0)
    elif cmd == "result":
        res = a.split(" ", 1)[0]
        if r["status"] != "running":
            return "the job is not running"
        finish(q, r, res, world, a.split(" ", 1)[1] if " " in a else "")
    return None


def finish(q, r, res, world, why=""):
    """A job ended: done, or a failure (2 failures → paused). Stop on red: dependents stay waiting."""
    r["last_result"] = res + (f" — {why}" if why else "")
    r["hand"] = False
    if res == "done":
        r["status"] = "done"
    else:
        r["attempts"] = int(r.get("attempts") or 0) + 1
        r["status"] = "paused" if r["attempts"] >= MAX_ATTEMPTS else "failed"
    note(q, {"id": r["id"], "result": res if res == "done" else f"{res} ({r['attempts']}/{MAX_ATTEMPTS})"}, world["now"], "results")


def decide(q, world, poke=False):
    """One tick over the queue (q is changed in place). Returns {started, notices, why, errors}. Never raises on bad rows."""
    if not isinstance(q, dict):
        E = validate(q, world["steps"])
        return {"started": [], "notices": ["queue.json has errors — nothing started: " + E[0]], "why": {}, "errors": E, "poke": None}
    now, msgs, started = world["now"], [], []
    st = q.setdefault("state", {})
    E = validate(q, world["steps"])
    if E:
        return {"started": [], "notices": ["queue.json has errors — nothing started: " + E[0] + (f" (+{len(E) - 1} more)" if len(E) > 1 else "")],
                "why": {}, "errors": E, "poke": None}
    no_start = False
    if poke:
        last = parse_stamp(st.get("last_poke"))
        if last and now - last < dt.timedelta(minutes=POKE_MIN):
            note(q, {"cmd": "poke", "job": None, "state": "ignored", "reason": f"within {POKE_MIN} min of the last poke", "source": "poke"}, now)
            no_start = True        # the reasons are still worked out (the page keeps them); nothing starts (G-Eng S3)
        else:
            st["last_poke"] = stamp(now)
    rows_by = {r["id"]: r for r in q["rows"]}
    # finished by themselves
    for r in q["rows"]:
        if r["status"] in ("waiting", "ready", "running", "failed", "paused") and is_done(r, world, rows_by):
            if r["status"] == "running":
                finish(q, r, "done", world, "its step or handoff finished")
            else:
                r["status"] = "done"
    budget_today(q, world)
    busy = {l: r["id"] for r in q["rows"] if r["status"] == "running" for l in holds(r, world)}      # every lane a running job holds (G-Eng r5 M1)
    why, red = {}, []
    lanes_started = {}
    run_next = st.pop("run_next", False)
    for r in q["rows"]:
        if r["status"] in ("done", "skipped", "running", "paused"):
            continue
        if r["status"] == "failed":
            why[r["id"]] = []          # the "failed" badge says it; the action is Retry / Resume (G-Art r2)
            red.append(r["id"])
            continue
        b = blockers(r, q, world, rows_by, busy)
        for l in sorted((holds(r, world) | {r["lane"]}) & set(lanes_started)):
            b.append(f"{LANE_NAME.get(l, l)}: {lanes_started[l]} started this tick")
        if b:
            r["status"] = "waiting"
            why[r["id"]] = b
            continue
        forced = bool(r.get("run_now")) or run_next
        bud = f"poke ignored (within {POKE_MIN} min of the last) — starts on the next tick" if no_start else None if forced else budget_block(q, world)
        if bud:
            r["status"] = "ready"
            why[r["id"]] = [bud]
            continue
        start(q, r, world, msgs, forced)
        started.append(r["id"])
        for l in holds(r, world) | {r["lane"]}:
            lanes_started[l] = r["id"]
            if l != "free":
                busy[l] = r["id"]
        if run_next:
            run_next = False
    if run_next and no_start:
        st["run_next"] = True              # kept for the next real tick
    elif run_next:
        note(q, {"cmd": "run-next", "job": None, "state": "refused", "reason": "nothing ready to start", "source": "tick"}, now)
        msgs.append("Run next: nothing is ready to start (see the waiting reasons)")
    for r in q["rows"]:
        if r["status"] == "running":
            last = parse_stamp(r.get("last_run"))
            if last and now - last > dt.timedelta(hours=RUN_FLAG_H):
                why[r["id"]] = [f"running over {RUN_FLAG_H} h — close it with --result"]
    if red:
        msgs.append("Stopped on red: " + ", ".join(red) + " — its dependents wait (resume or retry it)")
    msgs += [f"Paused after {MAX_ATTEMPTS} failures: {r['id']}" for r in q["rows"] if r["status"] == "paused" and r.get("attempts", 0) >= MAX_ATTEMPTS]
    return {"started": started, "notices": msgs, "why": why, "errors": [], "poke": ("ignored" if no_start else "used") if poke else None}


def start(q, r, world, msgs, forced):
    now, b = world["now"], budget_today(q, world)
    r.update(status="running", last_run=stamp(now), run_now=False, hand=HAND_ONLY)
    b["jobs"] += 1
    b["minutes"] += row_min(r)
    q["state"]["last_start"] = stamp(now)
    note(q, {"id": r["id"], "result": "started" + (" (run now)" if forced else "") + (" — by hand" if HAND_ONLY else "")}, now, "results")
    if HAND_ONLY:
        one = lambda t: " ".join(str(t).split())          # a notice is one line: a multi-line prompt is folded (G-Eng S4)
        msgs.append(f"Ready, run by hand: {r['id']} (started {stamp(now)[11:16]}, try {int(r.get('attempts') or 0) + 1}) — chat «{one(r.get('chat') or r.get('title') or r['id'])}»"
                    + (f", prompt «{one(r['prompt'])}»" if r.get("prompt") else "") + ". When it ends: dispatch.py --result " + r["id"] + " done|failed")


# ---- stale-check (item 5; report only) ----
def stale_check(q, world):
    out = []
    if not isinstance(q, dict) or not isinstance(q.get("rows"), list):
        return out
    rows = [r for r in q["rows"] if isinstance(r, dict)]
    H = world["handoffs"]
    if H is not None:
        for r in rows:
            if isinstance(r.get("handoff"), str) and r.get("status") not in ("done", "skipped") and r["handoff"] not in H:
                out.append({"id": "missing_files", "detail": f"{safe_id(r.get('id'))}: handoff {safe_name(r['handoff'])} not found"})
        named = {r.get("handoff") for r in rows if isinstance(r.get("handoff"), str)}
        for n, h in H.items():
            if not h["committed"] and n not in named and n not in ORPHAN_SKIP:
                out.append({"id": "orphan_handoff", "detail": f"handoff {safe_name(n)}: no queue row and no Committed line"})
        seen = {}
        for n, h in sorted(H.items()):
            if h["committed"]:
                continue
            for p in sorted(h["placeholders"]):
                if p in seen and seen[p] != n:
                    out.append({"id": "placeholder_clash", "detail": f"{p} in handoffs {safe_name(seen[p])} and {safe_name(n)}"})
                seen.setdefault(p, n)
    for c in cycles(rows):
        out.append({"id": "needs_loop", "detail": " → ".join(safe_id(x) for x in c)})
    for s in world["steps"].values():
        if isinstance(s, dict) and s.get("status") == "queued" and not any(r.get("step") == s["id"] for r in rows):
            out.append({"id": "queued_no_row", "detail": f"step {safe_id(s['id'])} is queued but has no queue row"})
    for r in rows:
        last = parse_stamp(r.get("last_run"))
        if r.get("status") == "running" and last and world["now"] - last > dt.timedelta(hours=RUN_FLAG_H):
            out.append({"id": "long_running", "detail": f"{safe_id(r.get('id'))}: running over {RUN_FLAG_H} h"})
    return out


# ---- the public view (desk.json schema 2 `queue`; ids, states and counts only) ----
RESULT_RE = re.compile(r"^(started( \(run now\))?( — by hand)?|done|(failed|partial) \(\d+/\d+\))$")   # = finish() + start() wording
DATE_RE = re.compile(r"^\d{4}-\d\d-\d\d$")
LOG_REASON_RE = re.compile(r"^(unknown command|a job id is needed|lane must be lock or gpu|move: up, down or top|budget: 120m, a job count, ignore or reset"
                           r"|a one-line reason is needed|result: done, failed or partial|bad time|no command id|only the owner's commands are applied"
                           r"|no such job|the job is (waiting|ready|running|done|failed|paused|skipped)|the job is not paused|the job is not running"
                           r"|only a failed, paused or skipped job can be retried|within \d+ min of the last poke|nothing ready to start"
                           r"|older than \d+ h — send it again)$")


def safe_reason(x):
    """A command-log reason is published only in the tick's own wording (G-Eng r3 M1)."""
    return isinstance(x, str) and bool(LOG_REASON_RE.match(x))


NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,59}$")    # a handoff folder name safe to show


def safe_id(x):
    """A row / step id as published: only a well-formed id, else '?' (a hand edit's free text never leaves the laptop; G-Eng r2 M1)."""
    return x if isinstance(x, str) and ID_RE.match(x) else "?"


def safe_name(x):
    return x if isinstance(x, str) and NAME_RE.match(x) else "?"


def view(q, world, res, stale, pub=lambda s: s):
    """The public view: ids, states and counts only. Every field is checked against its allowed form; free text never goes out."""
    if not isinstance(q, dict):
        q = {}
    st = q.get("state") if isinstance(q.get("state"), dict) else {}
    b = st.get("budget") if isinstance(st.get("budget"), dict) else {}
    hold = st.get("hold") if isinstance(st.get("hold"), list) else []
    rows = [r for r in q.get("rows") or [] if isinstance(r, dict)] if isinstance(q.get("rows"), list) else []
    P = lambda x: pub(x) if isinstance(x, str) else None
    AT = lambda x: x if isinstance(x, str) and parse_stamp(x) else None         # a time, or nothing (G-Eng r3 M1)
    R_ = lambda a: [x for x in a if isinstance(x, dict)] if isinstance(a, list) else []
    one = lambda x, ok: x if x in ok else "?"
    num = lambda x: x if isinstance(x, int) and not isinstance(x, bool) and x >= 0 else 0
    E = res.get("errors") or []
    why = res.get("why") if isinstance(res.get("why"), dict) and not E else {}       # reasons only for a valid queue (ids checked)
    on = lambda r, l: r.get("lane") == l or (isinstance(r.get("lane"), str) and l in step_lanes(r, world if isinstance(world.get("steps"), dict) else {"steps": {}}))
    lanes = {l: {"running": next((safe_id(r.get("id")) for r in rows if r.get("status") == "running" and on(r, l)), None),
                 "held": l in hold} for l in LANES}
    nxt = [safe_id(r.get("id")) for r in rows if r.get("status") in ("ready", "waiting")][:5]
    return {
        "rows": [{"id": safe_id(r.get("id")), "kind": one(r.get("kind"), KINDS), "lane": one(r.get("lane"), LANES),
                  "status": one(r.get("status"), ROW_STATES), "step": safe_id(r["step"]) if r.get("step") is not None else None,
                  "needs": [safe_id(x) for x in r.get("needs")] if isinstance(r.get("needs"), list) else [], "attempts": num(r.get("attempts", 0)),
                  "run_now": bool(r.get("run_now")), "hand": bool(r.get("hand")),
                  "since": P(r["last_run"]) if isinstance(r.get("last_run"), str) and parse_stamp(r["last_run"]) else None,
                  "why": [pub(w) for w in why.get(r.get("id"), [])] if isinstance(r.get("id"), str) else []} for r in rows],
        "next": nxt, "lanes": lanes, "paused": bool(st.get("paused")), "hand_only": HAND_ONLY,
        "budget": {"date": b["date"] if isinstance(b.get("date"), str) and DATE_RE.match(b["date"]) else None, "jobs": num(b.get("jobs", 0)), "jobs_cap": b.get("jobs_cap") if isinstance(b.get("jobs_cap"), int) else None,
                   "minutes": num(b.get("minutes", 0)), "minutes_cap": b.get("minutes_cap") if isinstance(b.get("minutes_cap"), int) else None,
                   "ignore": bool(b.get("ignore")), "cool_min": COOL_MIN, "night": list(NIGHT) if NIGHT else None},
        # the errors themselves quote the file — published as a count; the laptop page and --check show them in full
        "errors": [f"{len(E)} error{'s' if len(E) != 1 else ''} in queue.json — nothing starts; run dispatch.py --check on the laptop"] if E else [],
        "stale": [{"id": x["id"], "detail": pub(x["detail"])} for x in stale],
        "results": [{"id": safe_id(x.get("id")), "result": x["result"] if isinstance(x.get("result"), str) and RESULT_RE.match(x["result"]) else "?",
                     "at": AT(x.get("at"))} for x in R_(q.get("results"))[-RESULTS_N:]],
        "commands": [{"cmd": one(x.get("cmd"), list(CMDS) + ["poke", "?"]), "job": safe_id(x.get("job")) if x.get("job") is not None else None,
                      "state": one(x.get("state"), ("applied", "refused", "ignored")), "reason": None if x.get("reason") is None else x["reason"] if safe_reason(x["reason"]) else "?",
                      "at": AT(x.get("at"))} for x in R_(q.get("log"))[-LOG_N:]],
    }


def tick(handoff, world, dry=False, poke=False, page=None, pub=lambda s: s):
    """The queue part of a Dispatcher tick. Returns (public view, notices). dry: nothing written. page: path of dispatch.html to write."""
    handoff = Path(handoff)
    q = load_queue(handoff)
    q0 = copy.deepcopy(q)
    msgs = []
    try:
        cmds = load_commands(handoff)
    except QueueError as e:
        cmds, msgs = None, [f"Owner commands not read: {e}"]     # None: `applied` is left as it is
    if cmds is not None and isinstance(q, dict) and isinstance(q.get("rows"), list) and not validate(q, world["steps"]):
        msgs += apply_commands(q, cmds, world, world["owner"])
    res = decide(q, world, poke=poke)
    msgs += res["notices"]
    stale = stale_check(q, world) if isinstance(q, dict) else []
    v = view(q, world, res, stale, pub)
    if not dry and q != q0 and not res["errors"]:
        try:
            now_q = load_queue(handoff)
        except QueueError:
            now_q = None
        if now_q != q0:          # a hand edit landed during the tick: keep it, apply nothing now (G-Eng S6)
            msgs = [m for m in msgs if not m.startswith("Ready, run by hand:")]     # that start was not saved (G-Eng r2 N8)
            msgs.append("queue.json changed during the tick — not saved; the next tick applies the commands")
            v = view(q0, world, {"errors": [], "why": {}}, stale, pub)
        else:
            write_atomic(handoff / QUEUE_FILE, q)
            try:         # queue.json is saved: from here a failure is a note, never a lost hand-out (G-Eng r2 S1)
                msgs += prune_commands(handoff, set(q.get("applied") or []))
            except Exception as e:          # noqa: BLE001
                msgs.append(f"Owner commands not tidied ({type(e).__name__}) — they stay applied once")
    if not dry and page:
        try:
            write_page(page, v, world["now"], errors=res["errors"])
        except Exception as e:          # noqa: BLE001
            msgs.append(f"Queue page not written ({type(e).__name__}) — the queue itself ran")
    return v, msgs


def prune_commands(handoff, applied):
    """Drop applied commands from dispatch-commands.json (after queue.json is saved), so the file stays short (G-Eng M1)."""
    p = Path(handoff) / COMMANDS_FILE
    if not applied or not p.exists():
        return []
    try:
        with file_lock(p):
            cur = read_json(p, COMMANDS_FILE)
            if isinstance(cur, dict) and isinstance(cur.get("commands"), list):
                key = lambda c: c.get("id") if isinstance(c, dict) and isinstance(c.get("id"), str) and c.get("id") else \
                    "noid:" + hashlib.sha1(json.dumps(c, sort_keys=True, default=str).encode("utf-8")).hexdigest()[:12]
                keep = [c for c in cur["commands"] if key(c) not in applied]          # refused no-id commands go too (G-Eng r6)
                if len(keep) != len(cur["commands"]):
                    cur["commands"] = keep
                    write_atomic(p, cur)
    except QueueError as e:
        return [f"Owner commands not tidied ({e}) — they stay applied once"]
    return []


# ---- dispatch.html (item 6; W5b.q3: working buttons when served by --serve; copyable commands otherwise) ----
LABEL = {"waiting": "waiting", "ready": "ready", "running": "running", "done": "done", "failed": "failed", "paused": "paused", "skipped": "skipped"}
LANE_NAME = {"lock": "Build lock", "gpu": "Laptop GPU", "free": "No lane"}     # = the app's Desk words (STR.tr.dk.q.lane)
PAGE_CSS = """<style>
/* EDIT: page look — the app's ink / grey / plum (red only for a real stop); tap ≥ 44 px; text follows the browser's text size (rem) */
:root{color-scheme:light dark;--bg:#F7F5F0;--fg:#1B1D21;--mut:#55585F;--line:#D6D3CB;--line-strong:#747169;--card:#fff;--plum:#873E66;--bad:#A13A2E}
@media (prefers-color-scheme:dark){:root{--bg:#14161A;--fg:#ECEDEF;--mut:#A9AEB7;--line:#343840;--line-strong:#737985;--card:#1C1F24;--plum:#C77BA2;--bad:#EE9184}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font-size:1rem;line-height:1.45;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;overflow-wrap:anywhere}
main{max-width:1100px;margin:0 auto;padding:12px max(12px,env(safe-area-inset-right)) 32px max(12px,env(safe-area-inset-left))}
h1{font-size:1.4rem;margin:.3em 0}h2{font-size:1.1rem;margin:0 0 .4em}p{margin:.3em 0}
.grid{display:grid;gap:0 12px;grid-template-columns:repeat(auto-fit,minmax(min(100%,22rem),1fr));align-items:start}
section{break-inside:avoid;display:block;margin:0 0 12px;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px}
section.you{border:2px solid var(--bad)}
.mut{color:var(--mut)}.sm{font-size:.9rem}.mono{font-family:ui-monospace,Consolas,monospace}
.badge{display:inline-block;border:1px solid currentColor;border-radius:999px;padding:0 .5em;font-size:.85rem;margin-left:.3em}
.bad{color:var(--bad)}
ul{list-style:none;margin:0;padding:0}li{padding:8px 0;border-top:1px solid var(--line)}li:first-child{border-top:0}
.acts{display:flex;flex-wrap:wrap;gap:8px;margin-top:6px;align-items:center}form{margin:0;display:inline-flex;gap:6px;flex-wrap:wrap;align-items:end;max-width:100%}
.move{display:inline-flex;gap:2px}.move button{padding:0 10px}
button,input{font:inherit;min-height:44px;min-width:44px;border-radius:10px;border:1px solid var(--mut);background:var(--card);color:var(--fg);padding:0 14px;max-width:100%}
button{cursor:pointer;border-color:var(--line-strong);font-weight:600}button.main{background:var(--fg);color:var(--bg);border-color:var(--fg)}
button.risk{color:var(--bad);border-color:var(--bad)}input{width:min(16em,100%);min-width:0}
details.more>summary{display:inline-flex;align-items:center;min-height:44px;min-width:44px;padding:0 10px;cursor:pointer;font-weight:600;border-radius:10px}
details.more>summary::before{content:'▸';margin-right:.35em}details.more[open]>summary::before{content:'▾'}details.more[open]{flex-basis:100%}details.more .acts{margin-top:2px}
.field{display:flex;flex-direction:column;gap:2px;max-width:100%}.field label{font-size:.9rem;color:var(--mut)}
button:focus-visible,input:focus-visible,a:focus-visible,summary:focus-visible{outline:3px solid var(--plum);outline-offset:2px}
a{color:var(--plum)}output{display:block;margin-top:8px}output.said:empty{margin:0;padding:0;border:0;background:none}code{word-break:break-all}
.said{border-left:4px solid var(--plum);padding:6px 10px;background:color-mix(in srgb,var(--plum) 8%,transparent)}.said.bad{border-color:var(--bad);background:color-mix(in srgb,var(--bad) 8%,transparent)}
.banner{border-left:4px solid var(--bad);padding:6px 10px;background:color-mix(in srgb,var(--bad) 8%,transparent)}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
</style>"""
PAGE_JS = """<script>
// EDIT: page script — POST to /command when served by `dispatch.py --serve`; otherwise show the command to copy (W5b.q3). ?debug=1 logs.
// The answer shows right under the button pressed (G-A11y round 1), with a Copy button for the command line.
(function(){var dbg=/[?&]debug=1/.test(location.search);
function q(a){return '"'+String(a).replace(/["`$\\\\]/g,'')+'"';}
function box(f){var x=f.closest('li,section'),o=x.querySelector(':scope > output.said');
  if(!o){o=document.createElement('output');o.className='said';o.setAttribute('role','status');x.appendChild(o);}return o;}   // made empty first, so the first answer is read out (G-A11y r2)
function say(f,t,cli){var o=box(f);
  o.className='said'+(cli?' bad':'');o.textContent=t;
  if(cli){var c=document.createElement('code');c.textContent=cli;var b=document.createElement('button');b.type='button';b.textContent='Copy';var sp=document.createElement('span');sp.className='sr';sp.textContent=' command '+cli.slice(cli.indexOf('.py ')+4);b.appendChild(sp);
    b.addEventListener('click',function(){var sr=b.querySelector('.sr');function lab(t){b.textContent=t;if(sr)b.appendChild(sr);}(navigator.clipboard?navigator.clipboard.writeText(cli):Promise.reject()).then(function(){lab('Copied');},function(){var r=document.createRange();r.selectNodeContents(c);var s=getSelection();s.removeAllRanges();s.addRange(r);lab('Selected — copy it');});});
    o.appendChild(document.createElement('br'));o.appendChild(c);o.appendChild(document.createTextNode(' '));o.appendChild(b);}
  if(o.scrollIntoView)o.scrollIntoView({block:'nearest'});}
document.querySelectorAll('form[data-cli]').forEach(function(f){f.addEventListener('submit',function(e){e.preventDefault();
  var d=new URLSearchParams(new FormData(f)),cli='python tools/dispatch/dispatch.py '+f.getAttribute('data-cli')+(d.get('arg')&&f.hasAttribute('data-arg')?' '+q(d.get('arg')):'');
  box(f);if(dbg)console.log('[dispatch] submit',d.toString());
  fetch('command',{method:'POST',body:d,headers:{'Content-Type':'application/x-www-form-urlencoded'}}).then(function(r){return r.text().then(function(t){
    if(!r.ok)throw new Error(t||('HTTP '+r.status));say(f,t+' It applies on the next tick.');});})
  .catch(function(x){if(dbg)console.log('[dispatch] post failed',x);
    say(f,'Not sent: buttons work only on the laptop page (dispatch.py --serve). Run this in the dispatcher clone, or paste it into any chat:',cli);});});});})();
</script>"""


def esc(x):
    return html.escape("" if x is None else str(x))


def nice(s):
    """'2026-12-13 14:00 IST' → '13 Dec, 14:00' (the app's way)."""
    d = parse_stamp(s) if isinstance(s, str) else None
    return f"{d.day} {d.strftime('%b')}, {d.strftime('%H:%M')}" if d else (s or "")


def form(cmd, label, job=None, arg=None, ask=None, token="", cls="", sr=None, hide=False):
    """One button (a POST form). ask = a visible text-field label (reason / budget). sr = screen-reader words after the label."""
    flag = "--" + cmd + (f" {job}" if job else "") + (f" {arg}" if arg and not ask else "")
    hid = f'<input type="hidden" name="cmd" value="{esc(cmd)}"><input type="hidden" name="token" value="{esc(token)}">'
    hid += f'<input type="hidden" name="job" value="{esc(job)}">' if job else ""
    hid += f'<input type="hidden" name="arg" value="{esc(arg)}">' if arg and not ask else ""
    field = ""
    if ask:
        fid = f"f-{cmd}-{job or 'all'}"
        field = f'<span class="field"><label for="{esc(fid)}">{esc(ask)}</label><input id="{esc(fid)}" name="arg" required></span>'
        flag += " --reason" if cmd == "skip" else ""
    srt = sr if sr is not None else job
    return (f'<form method="post" action="command" data-cli="{esc(flag)}"{" data-arg" if ask else ""}>{hid}{field}'
            f'<button type="submit"{f" class={cls}" if cls else ""}>{f'<span aria-hidden="true">{esc(label)}</span>' if hide else esc(label)}{f"<span class=sr> {esc(srt)}</span>" if srt else ""}</button></form>')


def page_html(v, now, token="", pending=0):
    """G-Art round 1: Needs you first; one main button per row (the rest folded under More); cards in columns, no stretched gaps."""
    rows = v.get("rows") or []
    by = {r["id"]: r for r in rows}
    b = v.get("budget") or {}
    F = lambda *a, **k: form(*a, token=token, **k)
    lane = lambda l: LANE_NAME.get(l, l or "?")
    T = lambda r: f'<b class="mono">{esc(r["id"])}</b> <span class="mut">{esc(r.get("kind"))} · {esc(lane(r.get("lane")))}{(" · step " + esc(r["step"])) if r.get("step") else ""}</span>'

    def badge(r):
        s = r.get("status")
        if s in ("failed", "paused"):
            return f' <span class="badge bad">{esc(LABEL[s])}</span>'
        return f' <span class="badge">{esc(LABEL.get(s, s))}</span>' if s in ("ready", "skipped", "done") else ""

    def acts(r):
        s, i, main, more = r["status"], r["id"], [], []
        if i == "?":          # an id that is not a plain id: fix queue.json first, no buttons (G-Eng r3)
            return ""
        if s in ("waiting", "ready"):
            main.append(F("run-now", "Run now", i, cls="main"))
            main.append(f'<span class="move" role="group" aria-label="Move {esc(i)}">{F("move", "↑", i, "up", sr="Up " + i, hide=True)}{F("move", "↓", i, "down", sr="Down " + i, hide=True)}{F("move", "⤒", i, "top", sr="To the top " + i, hide=True)}</span>')
            more += [F("pause", "Pause", i), F("skip", "Skip", i, ask="Reason to skip")]
        elif s == "failed":
            main.append(F("retry", "Retry", i, cls="main"))
            more += [F("resume", "Resume (keep the count)", i), F("skip", "Skip", i, ask="Reason to skip")]
        elif s == "paused":
            main.append(F("resume", "Resume", i, cls="main"))
            more += [F("retry", "Retry from 0", i), F("skip", "Skip", i, ask="Reason to skip")]
        elif s == "skipped":
            main.append(F("retry", "Retry", i))
        elif s == "running":
            main += [F("result", "Done", i, "done"), F("result", "Failed", i, "failed", cls="risk")]
        fold = f'<details class="more"><summary>More<span class="sr"> for {esc(i)}</span></summary><div class="acts">{"".join(more)}</div></details>' if more else ""
        return f'<div class="acts">{"".join(main)}{fold}</div>' if main or fold else ""

    def item(r, act=True):
        w = "".join(f'<br><span class="sm">{esc(x)}</span>' for x in (r.get("why") or []))
        flags = (' <span class="badge">run now</span>' if r.get("run_now") else "") + (' <span class="badge">by hand</span>' if r.get("hand") else "")
        since = f'<br><span class="sm mut">since {esc(nice(r["since"]))}</span>' if r.get("status") == "running" and r.get("since") else ""
        return f"<li>{T(r)}{badge(r)}{flags}{since}{w}{acts(r) if act else ''}</li>"

    li = lambda a, f=item: "<ul>" + "".join(f(r) for r in a) + "</ul>" if a else '<p class="mut">Nothing</p>'
    L = v.get("lanes") or {}
    lanes = "".join(f'<li><b>{esc(lane(l))}</b> — {("running " + esc(x["running"])) if x["running"] else "free"}'
                    f'{" <span class=badge>held for you</span>" if x["held"] else ""}<div class="acts">'
                    f'{F("release" if x["held"] else "hold", ("Release " if x["held"] else "Hold ") + lane(l), arg=l, sr="")}</div></li>'
                    for l, x in L.items() if l != "free") + \
        (f'<li><b>{esc(lane("free"))}</b> — {("running " + esc(L["free"]["running"])) if (L.get("free") or {}).get("running") else "no limit but 1 start a tick"}</li>')
    running = [r for r in rows if r["status"] == "running"]
    nxt = [by[i] for i in v.get("next") or [] if i in by]
    stopped = [r for r in rows if r["status"] in ("failed", "paused")]
    yours = [(r["id"], w) for r in rows if r["status"] in ("waiting", "ready") for w in r.get("why") or [] if w.startswith("waiting on you")]
    long_run = [r for r in running if any("close it with --result" in w for w in r.get("why") or [])]
    held = [lane(l) for l, x in L.items() if x.get("held")]
    other = [r for r in rows if r["status"] in ("skipped", "done")]
    you = (li(stopped) if stopped else "") + (("<ul>" + "".join(f'<li><span class="mono">{esc(i)}</span> — {esc(w)} <span class="sm mut">(under Next 5)</span></li>' for i, w in yours) + "</ul>") if yours else "") \
        + (("<ul>" + "".join(f'<li><span class="mono">{esc(r["id"])}</span> — running long: press Done or Failed under Now running</li>' for r in long_run) + "</ul>") if long_run else "") \
        + (f'<p class="sm">Held for you: {esc(", ".join(held))} (Lanes)</p>' if held else "")
    n_you = len(stopped) + len(yours) + len(long_run)
    cap = lambda n, c: f"{n} of {c}" if c is not None else f"{n} (no cap)"
    bud = (f'<p>Today: {esc(cap(b.get("jobs", 0), b.get("jobs_cap")))} jobs · {esc(cap(b.get("minutes", 0), b.get("minutes_cap")))} minutes'
           f'{" · <b>cap ignored today</b>" if b.get("ignore") else ""}</p><p class="sm mut">{esc(b.get("cool_min"))} min between starts'
           f'{(" · night window " + esc(b["night"][0]) + ":00–" + esc(b["night"][1]) + ":00") if b.get("night") else ""} · Run now skips the budget, never a safety gate</p>'
           f'<div class="acts">{F("budget-today", "Set today", ask="Today’s cap: 120m, 4, ignore or reset")}</div>')
    stale = "<ul>" + "".join(f'<li><span class="mono">{esc(x["id"])}</span> {esc(x["detail"])}</li>' for x in v.get("stale") or []) + "</ul>" if v.get("stale") else '<p class="mut">All clear</p>'
    res = "<ul>" + "".join(f'<li><span class="mono">{esc(x["id"])}</span> {esc(x["result"])} <span class="sm mut">{esc(nice(x["at"]))}</span></li>' for x in reversed(v.get("results") or [])) + "</ul>" if v.get("results") else '<p class="mut">None yet</p>'
    log = "<ul>" + "".join(f'<li><span class="mono">{esc(x["cmd"])}</span> {esc(x.get("job") or "")} <span class="badge{" bad" if x["state"] == "refused" else ""}">{esc(x["state"])}</span>'
                           f'{(" " + esc(x.get("reason"))) if x.get("reason") else ""} <span class="sm mut">{esc(nice(x["at"]))}</span></li>' for x in reversed(v.get("commands") or [])) + "</ul>" if v.get("commands") else '<p class="mut">None yet</p>'
    err = "".join(f'<p class="banner">queue.json error: {esc(e)}</p>' for e in v.get("errors") or [])
    top = ((f'<p class="banner"><b>Paused</b> — nothing starts until you resume.</p>' if v.get("paused") else "")
           + (f'<p class="sm">Part 1: a started job is handed to you (“by hand”) — open its chat and paste its prompt; nothing launches by itself yet.</p>' if v.get("hand_only") else "")
           + (f'<p class="sm">{pending} command{"s" if pending != 1 else ""} waiting for the next tick.</p>' if pending else ""))
    glob = F("run-next", "Run next") + (F("resume-all", "Resume all", cls="main") if v.get("paused") else F("pause-all", "Pause all"))
    sec = lambda k, t, body, c="": f'<section aria-labelledby="h-{k}"{f" class={c}" if c else ""}><h2 id="h-{k}">{t}</h2>{body}</section>'
    return ('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>Dispatcher queue</title>{PAGE_CSS}<main><h1>Dispatcher queue</h1>'
            f'<p class="sm mut">Updated {esc(nice(stamp(now)))} by the Dispatcher tick · <a href="index.html">live runs</a></p>{err}{top}'
            f'<section aria-labelledby="h-g"><h2 id="h-g" class="sr">Whole queue</h2><div class="acts">{glob}</div></section>'
            f'<div class="grid"><div class="col">'
            + (sec("y", f"Needs you ({n_you})", you, "you") if you else "")
            + sec("r", "Now running", li(running)) + sec("n", "Next jobs", li(nxt)) + sec("l", "Lanes", f"<ul>{lanes}</ul>")
            + '</div><div class="col">'      # two fixed columns: opening a fold never moves a card to the other side (G-Art r2)
            + sec("b", "Budget", bud) + sec("s", "Stale-check", stale) + sec("o", "Skipped and done", li(other))
            + sec("x", "Last results", res) + sec("c", "Command log", log)
            + f'</div></div></main>{PAGE_JS}</html>')


def write_page(p, v, now, errors=None):
    """The laptop page (local only, so it may show the full queue.json errors) + the view the --serve page reads."""
    p = Path(p)
    v = dict(v, errors=list(errors)) if errors else v
    write_atomic(p.parent / "dispatch-view.json", {"at": stamp(now), "view": v})
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(page_html(v, now), encoding="utf-8")
    for n in range(10):
        try:
            os.replace(tmp, p)
            return
        except PermissionError:
            time.sleep(0.1 * (n + 1))
    tmp.unlink(missing_ok=True)
    raise QueueError(f"{p.name} is busy")


# ---- --serve: the page with working buttons, localhost only ----
def serve(home, owner, port, out_dir):
    """GET / → dispatch.html from the last tick's view (with this server's token) · POST /command → one owner command."""
    token = secrets.token_urlsafe(16)
    handoff = Path(home) / "handoff"

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            dbg(*a)

        def _send(self, code, body, ctype="text/plain; charset=utf-8"):
            b = body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def _local(self):
            host = (self.headers.get("Host") or "").split(":")[0]
            origin = self.headers.get("Origin")
            o_ok = origin is None or urlsplit(origin).hostname in ("localhost", "127.0.0.1")
            return host in ("localhost", "127.0.0.1") and o_ok

        def do_GET(self):
            if not self._local():
                return self._send(403, "localhost only")
            if urlsplit(self.path).path not in ("/", "/dispatch.html"):
                return self._send(404, "not found")
            try:
                j = json.loads((Path(out_dir) / "dispatch-view.json").read_text(encoding="utf-8"))
                v, at = j["view"], parse_stamp(j["at"]) or dt.datetime.now(IST)
            except (OSError, ValueError, KeyError):
                v, at = view(empty_queue(), {"now": dt.datetime.now(IST)}, {}, []), dt.datetime.now(IST)
            try:
                qq = load_queue(handoff)
                applied = set(qq.get("applied") or []) if isinstance(qq, dict) and isinstance(qq.get("applied"), list) else set()
                pending = sum(1 for c in load_commands(handoff) if isinstance(c, dict) and c.get("id") not in applied)
            except Exception:          # noqa: BLE001 — the page still shows
                pending = 0
            try:
                body = page_html(v, at, token, pending)
            except Exception:          # noqa: BLE001 — a hand-spoilt view file: show the empty page (G-Eng r6)
                body = page_html(view(empty_queue(), {"now": at}, {}, []), at, token, pending)
            self._send(200, body, "text/html; charset=utf-8")

        def do_POST(self):
            if not self._local():
                return self._send(403, "localhost only")
            if urlsplit(self.path).path != "/command":
                return self._send(404, "not found")
            try:
                n = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                n = -1
            if n < 0 or n > 4000:
                return self._send(413, "too long")
            f = {k: v[0] for k, v in parse_qs(self.rfile.read(n).decode("utf-8", "replace")).items()}
            if not secrets.compare_digest(f.get("token", "").encode("utf-8"), token.encode("utf-8")):
                return self._send(403, "Old page — reload it and try again.")
            if not owner:
                return self._send(400, "Not sent: steps.json names no owner, so the tick would refuse it.")
            try:
                c = add_command(handoff, f.get("cmd"), f.get("job") or None, f.get("arg") or None, by=owner, source="page")
            except QueueError as e:
                return self._send(400, f"Not sent: {e}.")
            self._send(200, f"Sent: {c['cmd']}{(' ' + c['job']) if c['job'] else ''}.")

    return http.server.ThreadingHTTPServer(("127.0.0.1", port), H)


# ---- --check board ----
def board(v):
    L = ["queue: " + (", ".join(f"{l} {'held ' if x['held'] else ''}{x['running'] or 'free'}" for l, x in v["lanes"].items()))
         + (" · PAUSED" if v["paused"] else "")]
    for r in v["rows"]:
        L.append(f"  {str(r['status']):<8}{str(r['id']):<14}{str(r['lane']):<5}{'; '.join(map(str, r['why']))}")
    L += [f"  error   {e}" for e in v.get("errors_full") or v["errors"]] + [f"  stale   {x['id']}: {x['detail']}" for x in v["stale"]]
    return "\n".join(L)


# ---- selftest (pure rules + temp files; no git, no network) ----
NOW = dt.datetime(2026, 12, 13, 15, 0, tzinfo=IST)


def fx_steps():
    s = lambda i, **k: dict({"id": i, "title": i, "type": "Build", "chat": f"Bio · Build · {i}", "status": "planned", "lock": True,
                             "inputs": [], "runs": [], "check": None}, **k)
    return [s("A", status="done"), s("B"), s("C", lock=False, uses=["gpu"]), s("D", status="owner check", check={"id": "T9", "state": "open"}),
            s("E", inputs=[{"id": "E.q1", "status": "open", "blocks": True}]), s("Q", status="queued")]


def fx_row(i, **k):
    return dict({"id": i, "title": i, "kind": "build", "step": None, "handoff": None, "prompt": f"{i} prompt", "chat": f"Bio · Build · {i}",
                 "needs": [], "lane": "lock", "gate": [], "status": "waiting", "attempts": 0, "last_run": None, "last_result": None,
                 "created_by": "t", "notes": ""}, **k)


def fx_world(now=NOW, lock="free", laptop=(True, ""), ci=True, handoffs=None, steps=None, gpu=None):
    return world_of(now, steps or fx_steps(), "Owner", lock, laptop, ci, {} if handoffs is None else handoffs, 180, gpu)


def fx_q(*rows):
    q = empty_queue()
    q["rows"] = list(rows)
    return q


def fx_cmd(cmd, job=None, arg=None, by="Owner", n=[0], at="2026-12-13 14:59"):
    n[0] += 1
    return {"id": f"t{n[0]}", "cmd": cmd, "job": job, "arg": arg, "by": by, "at": at, "source": "test"}


def selftest():
    res = []

    def case(name, good, extra=""):
        res.append(bool(good))
        print(("ok  " if good else "BAD ") + name + ("" if good else f"  {extra}"))

    def run(q, w=None, cmds=(), poke=False):
        w = w or fx_world()
        m = apply_commands(q, list(cmds), w, "Owner")
        r = decide(q, w, poke)
        r["notices"] = m + r["notices"]
        return r

    st = lambda q, i: next(r for r in q["rows"] if r["id"] == i)["status"]
    for name, fn in SELF:
        try:
            fn(case, run, st)
        except Exception as e:
            case(name, False, f"{type(e).__name__}: {e}")
    good = sum(res)
    print(f"{'PASS' if good == len(res) else 'FAIL'}: queue selftest {good}/{len(res)}")
    return 0 if good == len(res) else 1


def t_validate(case, run, st):
    E = validate(fx_q(fx_row("x", kind="nope"), fx_row("x"), fx_row("y", needs=["zz"]), fx_row("z", gate=["magic"]), fx_row("c", kind="commit")),
                 {s["id"]: s for s in fx_steps()})
    for bit in ("kind must be", "id used twice", "needs `zz`", "unknown gate", "names its handoff folder"):
        case("validate: " + bit, any(bit in e for e in E), E)
    q = fx_q(fx_row("a", needs=["b"]), fx_row("b", needs=["a"]))
    r = run(q)
    case("needs loop: an error, nothing started", r["errors"] and not r["started"] and "needs loop" in " ".join(r["errors"]), r)


def t_order(case, run, st):
    q = fx_q(fx_row("a"), fx_row("b"), fx_row("g", lane="gpu"), fx_row("f", lane="free"))
    r = run(q)
    case("1 per lane per tick, in queue order", r["started"] == ["a"] and st(q, "b") == "waiting", r)
    case("cool-down holds the other lanes this tick", st(q, "g") == "ready" and "cool-down" in r["why"]["g"][0], r["why"])
    q2 = fx_q(fx_row("a"), fx_row("g", lane="gpu"))
    run(q2, cmds=[fx_cmd("run-now", "g")])
    case("lock and gpu lanes side by side (run now)", st(q2, "a") == "running" and st(q2, "g") == "running")
    r = run(q, fx_world(NOW + dt.timedelta(minutes=11)))
    case("busy lane: the next lock job waits", "Build lock busy: a" in r["why"]["b"], r["why"]["b"])
    case("after the cool-down another lane starts", r["started"] == ["g"], r)


def t_needs(case, run, st):
    q = fx_q(fx_row("a", needs=["B"]), fx_row("b", needs=["A"]), fx_row("c", needs=["d"]), fx_row("d", status="done"))
    r = run(q)
    case("needs a step not done: waits", "waits for B" in r["why"]["a"])
    case("needs a done step / done row: starts", r["started"] == ["b"] and st(q, "c") == "waiting", r)
    q = fx_q(fx_row("a", step="D", kind="check"), fx_row("b", step="E"))
    r = run(q)
    w = fx_world()
    w["steps"]["B"]["needs"] = ["C"]
    q2 = fx_q(fx_row("s", step="B"))
    r2 = run(q2, w)
    case("a row's step waits for its own needs (steps.json)", "step B waits for C" in r2["why"]["s"], r2["why"])
    case("owner check or blocking input: never auto-started", "waiting on you: T9" in r["why"]["a"] and "waiting on you: E.q1" in r["why"]["b"], r["why"])


def t_safety(case, run, st):
    q = fx_q(fx_row("a"))
    r = run(q, fx_world(lock="held"))
    case("lock held: lock job waits", "the build lock is held" in r["why"]["a"] and not r["started"])
    r = run(q, fx_world(laptop=(False, "laptop clone has 2 uncommitted files")))
    case("laptop clone not clean: waits", "laptop clone has 2 uncommitted files" in r["why"]["a"])
    w = fx_world()
    w["steps"]["B"]["runs"] = [{"chat": "x", "start": "2026-12-13 10:00"}]
    r = run(q, w)
    case("open run on a lock step: waits", "open run on B" in r["why"]["a"], r["why"])
    q = fx_q(fx_row("a", handoff="h", kind="commit", gate=["handoff_ready"]))
    r = run(q, fx_world(handoffs={"h": {"readme": True, "committed": False, "alerts": ["files x.md"], "placeholders": set()}}))
    case("integrity alert: never starts", "integrity alert in its handoff" in r["why"]["a"])
    q = fx_q(fx_row("a", gate=["ci_green"]), fx_row("g", lane="gpu", gate=["gpu_idle"]))
    r = run(q, fx_world(ci=False), cmds=[fx_cmd("run-now", "a"), fx_cmd("run-now", "g")])
    case("run now skips the budget but not a failed gate (says which)", not r["started"] and "CI must be green: CI on main is not green" in r["why"]["a"], r["why"])
    case("gpu_idle unknown in the cloud: gpu job waits", "the GPU must be idle: GPU state unknown here" in r["why"]["g"])


def t_budget(case, run, st):
    q = fx_q(*[fx_row(f"j{i}", lane="free", minutes=10) for i in range(6)])
    t = NOW
    for i in range(6):
        run(q, fx_world(t))
        t += dt.timedelta(minutes=11)
    case("daily cap: 4 jobs", sum(r["status"] == "running" for r in q["rows"]) == DAY_JOBS, [r["status"] for r in q["rows"]])
    r = run(q, fx_world(t))
    case("capped job shows the budget reason", any("daily cap" in w for x in r["why"].values() for w in x), r["why"])
    run(q, fx_world(t), cmds=[fx_cmd("budget-today", arg="ignore")])
    case("budget ignore for today: the next one starts", sum(r["status"] == "running" for r in q["rows"]) == 5)
    r = run(q, fx_world(dt.datetime(2026, 12, 14, 9, 0, tzinfo=IST)))
    case("budget resets at midnight IST", q["state"]["budget"]["date"] == "2026-12-14" and r["started"] == ["j5"] and q["state"]["budget"]["jobs"] == 1, q["state"]["budget"])
    q = fx_q(fx_row("m", lane="free", minutes=200))
    run(q)
    q["rows"].append(fx_row("n", lane="free"))
    r = run(q, fx_world(NOW + dt.timedelta(minutes=30)))
    case("minutes cap (calendar day minutes)", "daily cap: 200/180 min" in r["why"]["n"], r["why"])
    run(q, fx_world(NOW + dt.timedelta(minutes=31)), cmds=[fx_cmd("budget-today", arg="300m")])
    case("budget-today 300m raises the minutes cap", st(q, "n") == "running")
    case("bad budget value refused", cmd_shape(fx_cmd("budget-today", arg="lots")) is not None and budget_arg("120m") == ("minutes", 120) and budget_arg("6") == ("jobs", 6))


def t_night(case, run, st):
    global NIGHT
    old, NIGHT = NIGHT, (22, 7)
    try:
        q = fx_q(fx_row("a", lane="free"))
        r = run(q)
        case("night window: no unattended start at 15:00", "outside the night window" in r["why"]["a"][0], r["why"])
        r = run(q, fx_world(dt.datetime(2026, 12, 13, 23, 0, tzinfo=IST)))
        case("night window: starts at 23:00", r["started"] == ["a"])
        q = fx_q(fx_row("b", lane="free"))
        r = run(q, cmds=[fx_cmd("run-now", "b")])
        case("run now skips the night window", r["started"] == ["b"])
    finally:
        NIGHT = old


def t_chain(case, run, st):
    q = fx_q(fx_row("a"), fx_row("b", needs=["a"]))
    run(q)
    r = run(q, fx_world(NOW + dt.timedelta(minutes=20)), cmds=[fx_cmd("result", "a", "done")], poke=True)
    case("chaining: a done → b starts on the poke", st(q, "a") == "done" and r["started"] == ["b"], r)
    r = run(q, fx_world(NOW + dt.timedelta(minutes=22)), poke=True)
    case("duplicate poke within 5 min: ignored and logged", r["poke"] == "ignored" and q["log"][-1]["state"] == "ignored")
    q = fx_q(fx_row("a"), fx_row("b", needs=["a"]))
    run(q)
    r = run(q, fx_world(NOW + dt.timedelta(minutes=20)), cmds=[fx_cmd("result", "a", "failed tests red")], poke=True)
    case("poke after a red job: dependents wait, one stop-on-red notice", st(q, "a") == "failed" and st(q, "b") == "waiting"
         and any(n.startswith("Stopped on red: a") for n in r["notices"]) and "waits for a (failed)" in r["why"]["b"], r)
    run(q, fx_world(NOW + dt.timedelta(minutes=40)), cmds=[fx_cmd("resume", "a")])
    r = run(q, fx_world(NOW + dt.timedelta(minutes=60)), cmds=[fx_cmd("result", "a", "failed again")])
    case("2 failures → paused + notify", st(q, "a") == "paused" and any("Paused after 2 failures: a" in n for n in r["notices"]), r)
    run(q, fx_world(NOW + dt.timedelta(minutes=80)), cmds=[fx_cmd("retry", "a")])
    case("retry resets attempts and starts again", st(q, "a") == "running" and next(x for x in q["rows"] if x["id"] == "a")["attempts"] == 0)
    q = fx_q(fx_row("a", step="B"))
    run(q)
    w = fx_world(NOW + dt.timedelta(hours=1))
    w["steps"]["B"]["status"] = "owner check"
    run(q, w)
    case("a running row whose step reached owner check is done", st(q, "a") == "done")
    q = fx_q(fx_row("c", kind="commit", handoff="h"))
    run(q, fx_world(handoffs={"h": {"readme": True, "committed": True, "alerts": [], "placeholders": set()}}))
    case("a commit row whose handoff is committed is done", st(q, "c") == "done")


def t_controls(case, run, st):
    q = fx_q(fx_row("a"), fx_row("b", lane="free"))
    r = run(q, cmds=[fx_cmd("pause-all")])
    case("pause all: nothing starts", not r["started"] and all("paused (all)" in w for w in r["why"].values()))
    run(q, cmds=[fx_cmd("resume-all")])
    case("resume all", st(q, "a") == "running")
    q = fx_q(fx_row("a"), fx_row("g", lane="gpu"))
    r = run(q, cmds=[fx_cmd("hold", arg="lock")])
    case("hold lane: lock kept free for you", st(q, "a") == "waiting" and "Build lock held for you" in r["why"]["a"])
    run(q, fx_world(NOW + dt.timedelta(minutes=11)), cmds=[fx_cmd("release", arg="lock")])
    case("release lane", st(q, "a") == "running")
    q = fx_q(fx_row("a"), fx_row("b"), fx_row("c"))
    run(q, fx_world(lock="held"), cmds=[fx_cmd("move", "c", "top"), fx_cmd("move", "a", "down")])
    case("reorder: top and down, ids kept", [r["id"] for r in q["rows"]] == ["c", "b", "a"], [r["id"] for r in q["rows"]])
    run(q, fx_world(lock="held"), cmds=[fx_cmd("skip", "b", "not needed now"), fx_cmd("pause", "c")])
    case("skip keeps the reason; pause", st(q, "b") == "skipped" and "not needed now" in q["rows"][1]["notes"] and st(q, "c") == "paused")
    r = run(q, fx_world(lock="held"), cmds=[fx_cmd("skip", "a", None)])
    case("skip without a reason is refused", st(q, "a") == "waiting" and q["log"][-1]["state"] == "refused")
    q = fx_q(fx_row("a"), fx_row("b", lane="free"))
    run(q, cmds=[fx_cmd("run-now", "a")])
    r = run(q, fx_world(NOW + dt.timedelta(minutes=1)), cmds=[fx_cmd("run-next")])
    case("run next: the next ready job now, skipping the cool-down", r["started"] == ["b"], r)
    q = fx_q(fx_row("a"))
    r = run(q, cmds=[fx_cmd("pause", "a", by="Prof")])
    case("someone else's command is refused", q["log"][-1]["reason"] == "only the owner's commands are applied" and st(q, "a") == "running")
    c = fx_cmd("pause", "a")
    run(q, cmds=[c])
    n = len(q["log"])
    run(q, cmds=[c])
    case("a command is applied once", len(q["log"]) == n)
    q = fx_q(fx_row("a"))
    run(q, cmds=[fx_cmd("run-now", "zz"), {"id": "bad", "cmd": "rm -rf"}])
    case("unknown job / command: refused, logged", [x["state"] for x in q["log"]] == ["refused", "refused"])


def t_stale(case, run, st):
    H = {"h1": {"readme": True, "committed": False, "alerts": [], "placeholders": {"D-?X1a"}},
         "h2": {"readme": True, "committed": False, "alerts": [], "placeholders": {"D-?X1a", "R?X1-01"}},
         "h3": {"readme": True, "committed": True, "alerts": [], "placeholders": {"R?X1-01"}}}
    q = fx_q(fx_row("a", handoff="gone", kind="commit"), fx_row("b", handoff="h1", kind="commit"),
             fx_row("r", status="running", last_run="2026-12-13 06:00 IST"))
    s = {x["id"] for x in stale_check(q, fx_world(handoffs=H))}
    case("stale: row files missing", "missing_files" in s)
    case("stale: handoff with no row (h2), committed one ignored", any(x["detail"].startswith("handoff h2") for x in stale_check(q, fx_world(handoffs=H))) and not any("h3" in x["detail"] and x["id"] == "orphan_handoff" for x in stale_check(q, fx_world(handoffs=H))))
    case("stale: placeholder clash across open handoffs", "placeholder_clash" in s)
    case("stale: queued step with no row; long run", {"queued_no_row", "long_running"} <= s, s)


def t_files(case, run, st):
    d = Path(tempfile.mkdtemp(prefix="queue-selftest-"))
    try:
        (d / "h").mkdir()
        (d / "h" / "README.md").write_text("x\nINTEGRITY-ALERT files a.md\n", encoding="utf-8")
        (d / "h" / "rows.md").write_text("| D-?W5ba | x |\n", encoding="utf-8")
        H = scan_handoffs(d)
        case("scan: alert + placeholder found", H["h"]["alerts"] == ["files a.md"] and H["h"]["placeholders"] == {"D-?W5ba"}, H)
        write_atomic(d / QUEUE_FILE, fx_q(fx_row("a"), fx_row("b", lane="free")))
        add_command(d, "pause", "b", by="Owner", now=NOW)
        try:
            add_command(d, "move", "b", "sideways", by="Owner", now=NOW)
            bad = False
        except QueueError:
            bad = True
        case("add_command validates before writing", bad and len(load_commands(d)) == 1)
        page = d / "out" / "dispatch.html"
        v, m = tick(d, fx_world(handoffs=H), dry=True, page=page)
        case("dry run: nothing written", json.loads((d / QUEUE_FILE).read_text())["rows"][0]["status"] == "waiting" and not page.exists())
        v, m = tick(d, fx_world(handoffs=H), page=page, pub=lambda s: s.replace("Bio", "B"))
        q = load_queue(d)
        case("tick: command applied, job handed out, written", q["rows"][1]["status"] == "paused" and q["rows"][0]["status"] == "running"
             and q["rows"][0]["hand"] and any("Ready, run by hand: a" in x for x in m), (q["rows"], m))
        pub = json.dumps(v)
        case("public view: no titles, prompts or chat names", "a prompt" not in pub and "Bio · Build" not in pub and v["rows"][0]["status"] == "running", pub[:300])
        h = page.read_text(encoding="utf-8")
        case("page: needs you first, then running, next, lanes, budget, stale, results, log, buttons",
             all(x in h for x in ("Needs you (1)", "Now running", "Next jobs", "Lanes", "Budget", "Stale-check", "Last results", "Command log", 'name="cmd" value="resume"'))
             and h.index("Needs you") < h.index("Now running") < h.index("Next jobs") and "Waiting on" not in h and h.count('<div class="col">') == 2)
        case("page: one main button a row, the rest under More; lane words = the app's", h.count('class=main') == 1 and "<summary>More" in h
             and "Hold Build lock" in h and "Hold Laptop GPU" in h and "Hold gpu" not in h, h.count('class=main'))
        h2 = page_html({**v, "rows": [{**v["rows"][0], "why": ['<img src=x onerror=alert(1)>']}]}, NOW)
        case("page escapes text", "<img src=x" not in h2)
        (d / QUEUE_FILE).write_text("{oops", encoding="utf-8")
        try:
            tick(d, fx_world())
            good = False
        except QueueError:
            good = True
        case("broken queue.json: a clear error, not overwritten", good and (d / QUEUE_FILE).read_text() == "{oops")
        write_atomic(d / QUEUE_FILE, fx_q(fx_row("a", needs=["zz"])))
        v, m = tick(d, fx_world())
        case("queue errors: shown, nothing started, file untouched", v["errors"] and load_queue(d)["rows"][0]["status"] == "waiting" and any("queue.json has errors" in x for x in m))
        srv = serve(d.parent if False else d / "home", "Owner", 0, d / "out")
        (d / "home" / "handoff").mkdir(parents=True)
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        import urllib.request
        base = f"http://127.0.0.1:{srv.server_address[1]}"
        page_txt = urllib.request.urlopen(base + "/").read().decode()
        tok = re.search(r'name="token" value="([^"]+)"', page_txt).group(1)

        def post(body, headers=None):
            rq = urllib.request.Request(base + "/command", data=body.encode(), headers=headers or {}, method="POST")
            try:
                with urllib.request.urlopen(rq) as r:
                    return r.status, r.read().decode()
            except urllib.error.HTTPError as e:
                return e.code, e.read().decode()
        ok = post(f"cmd=pause-all&token={tok}")
        no_tok = post("cmd=pause-all&token=nope")
        cross = post(f"cmd=pause-all&token={tok}", {"Origin": "https://evil.example"})
        bad = post(f"cmd=move&job=a&arg=sideways&token={tok}")
        srv.shutdown()
        cmds = load_commands(d / "home" / "handoff")
        case("serve: a button writes one owner command", ok[0] == 200 and len(cmds) == 1 and cmds[0]["cmd"] == "pause-all" and cmds[0]["by"] == "Owner" and cmds[0]["source"] == "page", (ok, cmds))
        case("serve: no token / other origin / bad command refused", no_tok[0] == 403 and cross[0] == 403 and bad[0] == 400 and len(cmds) == 1, (no_tok, cross, bad))
    finally:
        import shutil
        shutil.rmtree(d, ignore_errors=True)


def t_review(case, run, st):
    """G-Eng round 1 (W5b): replays, odd shapes, pause on running, ignored pokes, one-line notices, free lane."""
    d = Path(tempfile.mkdtemp(prefix="queue-review-"))
    try:
        write_atomic(d / QUEUE_FILE, fx_q(fx_row("a", lane="free"), fx_row("b", lane="free")))
        cs = [dict(fx_cmd("pause-all"), id="c0")] + [dict(fx_cmd("hold", arg="lock"), id=f"h{i}") for i in range(500)] + [dict(fx_cmd("resume-all"), id="c9")]
        write_atomic(d / COMMANDS_FILE, {"schema": 1, "commands": cs})
        w = fx_world(steps=fx_steps())
        tick(d, w)
        case("501+ commands: applied once, then tidied from the file", load_commands(d) == [] and not load_queue(d)["state"].get("paused"),
             len(load_commands(d)))
        tick(d, fx_world(NOW + dt.timedelta(hours=1)))
        case("an old command never replays (pause-all stays undone)", not load_queue(d)["state"].get("paused"))
        q = load_queue(d)
        (d / COMMANDS_FILE).write_text("{oops", encoding="utf-8")
        q["applied"] = ["keep"]
        write_atomic(d / QUEUE_FILE, q)
        tick(d, fx_world(NOW + dt.timedelta(hours=2)))
        case("unreadable commands file: `applied` left as it is", load_queue(d)["applied"] == ["keep"], load_queue(d)["applied"])
    finally:
        import shutil
        shutil.rmtree(d, ignore_errors=True)
    by = {x["id"]: x for x in fx_steps()}
    for name, q in (("a list", []), ("state a list", dict(fx_q(), state=[])), ("needs of objects", fx_q(fx_row("a", needs=[{"x": 1}]))),
                    ("gate of lists", fx_q(fx_row("a", gate=[["x"]]))), ("step a list", fx_q(fx_row("a", step=["A"]))),
                    ("handoff a list", fx_q(fx_row("a", kind="commit", handoff=["h"]))),
                    ("a row with no id", fx_q({k: v for k, v in fx_row("a").items() if k != "id"})), ("needs a number", fx_q(fx_row("a", needs=5))),
                    ("status a list", fx_q(fx_row("a", status=["x"]))), ("id a number", fx_q(fx_row("a", id=5))),
                    ("hold a number", dict(fx_q(fx_row("a")), state={"hold": 5}))):
        try:
            E = validate(q, by)
            S = stale_check(q, fx_world(handoffs={"h": {"readme": True, "committed": False, "alerts": [], "placeholders": set()}}))
            r = decide(q, fx_world()) if isinstance(q, dict) and isinstance(q.get("rows"), list) and isinstance(q.get("state"), dict) else {"errors": E, "started": []}
            v = view(q, fx_world(), r, S)
            board(v), page_html(v, NOW)
            case(f"odd shape ({name}): an error, nothing started, no crash (view, board, page)", E and not r["started"] and isinstance(v["rows"], list), E)
        except Exception as e:          # noqa: BLE001
            case(f"odd shape ({name}): an error, nothing started, no crash", False, f"{type(e).__name__}: {e}")
    q = fx_q(fx_row("a"), fx_row("b"))
    run(q)
    r = run(q, fx_world(NOW + dt.timedelta(hours=1)), cmds=[fx_cmd("pause", "a")])
    case("pause on a running job refused (its lane stays busy)", st(q, "a") == "running" and any("the job is running" in m for m in r["notices"])
         and "Build lock busy: a" in r["why"]["b"], r)
    q = fx_q(fx_row("a"), fx_row("b", needs=["A"]))
    run(q, poke=True)
    r = run(q, fx_world(NOW + dt.timedelta(hours=1, minutes=0)), poke=False)
    q = fx_q(fx_row("a", needs=["B"]), fx_row("g", lane="gpu"))
    q["state"]["last_poke"] = "2026-12-13 14:58 IST"
    r = run(q, poke=True)
    case("ignored poke: reasons kept, nothing started, last poke kept", r["poke"] == "ignored" and not r["started"] and "waits for B" in r["why"]["a"]
         and "poke ignored" in r["why"]["g"][0] and q["state"]["last_poke"] == "2026-12-13 14:58 IST", r)
    q = fx_q(fx_row("a", prompt="line one\nline two", chat="Bio ·\nX"))
    r = run(q)
    n = [m for m in r["notices"] if m.startswith("Ready")]
    case("hand-out notice is one line with the result line", n and "\n" not in n[0] and n[0].endswith("done|failed") and "line one line two" in n[0], n)
    q = fx_q(fx_row("f1", lane="free"), fx_row("f2", lane="free"))
    r = run(q, cmds=[fx_cmd("run-now", "f1"), fx_cmd("run-now", "f2")])
    case("free lane: 1 per tick even with run now on both", r["started"] == ["f1"] and "No lane: f1 started this tick" in r["why"]["f2"][0], r)
    secret = fx_q(fx_row("Meeting with Priya"), fx_row("b", step="Dr Rao grant", needs=["finish the grant for Dr Rao"]),
                  fx_row("c", lane="Dr Rao lane", status="paused"))
    secret["results"] = [{"id": "Dr Rao", "result": "call Dr Rao at 5", "at": "x"}]
    r = decide(secret, fx_world())
    v = json.dumps(view(secret, fx_world(), r, stale_check(secret, fx_world())), ensure_ascii=False)
    case("bad queue.json: no free text in the public view (ids checked, errors as a count) (G-Eng r2 M1)",
         "Rao" not in v and "Priya" not in v and r["errors"] and '"?"' in v and "error" in v, v[:400])
    cs = [dict(fx_cmd("pause-all"), id="c0")] + [dict(fx_cmd("hold", arg="lock"), id=f"h{i}") for i in range(600)] + [dict(fx_cmd("resume-all"), id="c9")]
    q = fx_q(fx_row("a"))
    for k in range(3):          # the file is never tidied here (a failed prune): every id stays applied, nothing replays
        apply_commands(q, cs, fx_world(NOW + dt.timedelta(hours=k)), "Owner")
    case("600 commands left in the file over 3 ticks: none replays (G-Eng r2 N3)", not q["state"].get("paused") and len(q["applied"]) == 602)
    q = fx_q(fx_row("a", step="A", status="paused", attempts=2))
    run(q)
    case("a paused row whose step is done is done (G-Eng r2 N4)", st(q, "a") == "done")
    # G-Eng r3: every published field filled with free text (a valid queue, so the reasons go out too)
    H = {"Call Priya about Dr Rao grant": {"readme": False, "committed": False, "alerts": [], "placeholders": set()}}
    q = fx_q(fx_row("J1", kind="commit", handoff="Call Priya about Dr Rao grant", gate=["handoff_ready"]))
    q["state"]["budget"] = {"date": "Priya secret", "jobs": 0, "minutes": 0, "jobs_cap": 4, "minutes_cap": 180}
    q["results"] = [{"id": "J1", "result": "done", "at": "Priya secret"}]
    q["log"] = [{"cmd": "pause", "job": "J1", "state": "refused", "reason": "Rao secret", "at": "Rao secret", "source": "page"}]
    w = fx_world(handoffs=H)
    r = decide(q, w)
    v = json.dumps(view(q, w, r, stale_check(q, w)), ensure_ascii=False)
    case("every published field: no free text (handoff name, budget date, result time, log reason + time) (G-Eng r3 M1)",
         "Rao" not in v and "Priya" not in v and "handoff ? has no README" in v, v[:500])
    steps = fx_steps()
    steps[2] = dict(steps[2], status="in progress", runs=[{"start": "2026-12-13 10:00", "end": None}])
    r = run(fx_q(fx_row("JC", lane="gpu", step="C")), fx_world(steps=steps, gpu=True))
    case("a lane job waits while its own step already holds that lane (G-Eng r3 M3)", not r["started"] and "open run on C" in r["why"]["JC"], r)
    q = fx_q(fx_row("a"))
    r1 = run(q)
    r2 = run(q, fx_world(NOW + dt.timedelta(minutes=40)), cmds=[fx_cmd("result", "a", "failed", at="2026-12-13 15:30"), fx_cmd("resume", "a", at="2026-12-13 15:31")])
    h1 = [m for m in r1["notices"] if m.startswith("Ready")]
    h2 = [m for m in r2["notices"] if m.startswith("Ready")]
    case("a job handed out again gets a new notice (not deduped as the same text) (G-Eng r3 M2)", h1 and h2 and h1 != h2, (h1, h2))
    q = fx_q(fx_row("a"))
    q["state"]["budget"] = {"date": "2026-12-13"}
    r = run(q)
    q2 = fx_q(fx_row("a"))
    q2["state"]["budget"] = {"date": "2026-12-13", "jobs": "3"}
    case("a trimmed budget is filled in; a typed-wrong one is a queue error, no crash (G-Eng r3 S1)", r["started"] == ["a"] and validate(q2, None), validate(q2, None))
    q = fx_q(fx_row("a"))
    m = apply_commands(q, [{"id": ["x"], "cmd": "pause-all"}, {"cmd": "pause-all", "by": "Owner", "at": "2026-12-13 14:59"}], fx_world(), "Owner")
    m2 = apply_commands(q, [{"id": ["x"], "cmd": "pause-all"}, {"cmd": "pause-all", "by": "Owner", "at": "2026-12-13 14:59"}], fx_world(), "Owner")
    case("commands with a list id or no id: refused and said once, no crash (G-Eng r3 S2, S3)", not q["state"].get("paused") and len(m) == 2 and not m2
         and [x["reason"] for x in q["log"]] == ["no command id", "no command id"], (m, m2))
    q = fx_q(fx_row("a", attempts=True), fx_row("b", minutes=True))
    case("validate: true is not a number (G-Eng r3 N3)", len([e for e in validate(q, None) if "whole number" in e]) == 2)
    # G-Eng r4
    q = fx_q(fx_row("a"))
    try:
        m = apply_commands(q, [{"id": "c1", "cmd": ["run-now"], "job": "a", "by": "Owner", "at": "2026-12-13 14:59"},
                               {"cmd": {"x": 1}, "by": "Owner"}], fx_world(), "Owner")
        ok = len(m) == 2 and all(x["cmd"] == "?" and x["state"] == "refused" for x in q["log"])
    except Exception as e:          # noqa: BLE001
        ok, m = False, repr(e)
    case("a command whose cmd is a list or object: refused, no crash (G-Eng r4 M1)", ok, m)
    rows = []
    for k in range(40):
        rows += [fx_row(f"E{k}.build", lane="lock", needs=[f"E{k - 1}.commit"] if k else []),
                 fx_row(f"E{k}.commit", kind="commit", handoff=f"h{k}", needs=[f"E{k}.build"] + ([f"E{k - 1}.commit"] if k else []))]
    t0 = time.time()
    E = validate(fx_q(*rows), None)
    loop = cycles([fx_row("x", needs=["y"]), fx_row("y", needs=["z"]), fx_row("z", needs=["x"]), fx_row("w", needs=["x"])])
    case("needs loops: 80 rows in the episode pattern checked in < 1 s; a loop still found once (G-Eng r4 M2)",
         time.time() - t0 < 1 and not E and len(loop) == 1 and set(loop[0]) == {"x", "y", "z"}, (time.time() - t0, E, loop))
    chain = [fx_row(f"c{k}", needs=[f"c{k - 1}"] if k else []) for k in range(3000)]
    case("a 3000-row chain: no RecursionError", cycles(chain) == [])
    by = {x["id"]: x for x in fx_steps()}
    E = validate(fx_q(fx_row("a", step="B", lane="free"), fx_row("b", step="C", lane="lock"), fx_row("c", kind="commit", handoff="h", lane="free")), by)
    case("a row's lane must be its step's lane; a commit on the lock lane (G-Eng r4 M3)",
         sum("lane must be" in e for e in E) == 3, E)
    steps = fx_steps()
    steps.append(dict(steps[1], id="F", lock=False, status="in progress", runs=[{"start": "2026-12-13 10:00", "end": None}]))
    r = run(fx_q(fx_row("R", lane="free", step="F")), fx_world(steps=steps))
    case("a free-lane job waits while its own step has an open run (G-Eng r4 S1)", not r["started"] and "open run on F" in r["why"]["R"], r)
    d = Path(tempfile.mkdtemp(prefix="queue-r4-"))
    try:
        (d / QUEUE_FILE).write_bytes(b"\xef\xbb\xbf" + json.dumps(fx_q(fx_row("a"))).encode("utf-8"))
        ok = load_queue(d)["rows"][0]["id"] == "a"
    except QueueError:
        ok = False
    finally:
        import shutil
        shutil.rmtree(d, ignore_errors=True)
    case("a queue.json saved with a BOM reads (G-Eng r4 S2)", ok)
    q = fx_q(fx_row("a"))
    q["log"] = [{"cmd": "pause", "state": "applied"}]
    q2 = fx_q(fx_row("a"))
    q2["applied"] = [["x"]]
    try:
        v = view(q, fx_world(), decide(q, fx_world()), [])
        page_html(v, NOW)
        r2 = decide(q2, fx_world())
        r3 = decide([], fx_world())
        ok = r2["errors"] and r3["errors"] and v["commands"][0]["reason"] is None
    except Exception as e:          # noqa: BLE001
        ok = repr(e)
    case("a log line with no reason, a list in applied, a list queue: no crash (G-Eng r4 S3)", ok is True or bool(ok) and not isinstance(ok, str), ok)
    q = fx_q(fx_row("a"), fx_row("b"))
    q["state"]["last_start"] = "2026-12-13 14:55 IST"
    run(q, cmds=[fx_cmd("run-now", "b"), fx_cmd("pause", "b")])
    case("pause clears run now (G-Eng r4 N3)", st(q, "b") == "paused" and not next(x for x in q["rows"] if x["id"] == "b").get("run_now"))
    q = fx_q(fx_row("a"), fx_row("d1", status="done"), fx_row("d2", status="done"), fx_row("b"))
    apply_commands(q, [fx_cmd("move", "b", "up")], fx_world(), "Owner")
    case("move up skips done rows (G-Eng r4 N1)", [x["id"] for x in q["rows"]].index("b") < [x["id"] for x in q["rows"]].index("a"), [x["id"] for x in q["rows"]])
    # G-Eng r5: a busy lane is every lane a running job holds
    steps = fx_steps() + [dict(fx_steps()[1], id="M", lock=True, uses=["gpu"]), dict(fx_steps()[1], id="G", lock=False, uses=["gpu"])]
    w = fx_world(steps=steps, gpu=True)
    q = fx_q(fx_row("A", lane="gpu", step="G", status="running", last_run="2026-12-13 14:00 IST", hand=True), fx_row("B", lane="lock", step="M"))
    r = run(q, w)
    case("a lock+gpu job waits while another job holds the GPU (G-Eng r5 M1)", not r["started"] and "Laptop GPU busy: A" in r["why"]["B"], r)
    q = fx_q(fx_row("L", lane="lock", status="running", last_run="2026-12-13 14:00 IST"), fx_row("K", kind="commit", handoff="h", lane="gpu", step="G"))
    r = run(q, w)
    case("a commit on a GPU step waits while the build lock is busy", not r["started"] and "Build lock busy: L" in r["why"]["K"], r)
    q = fx_q(fx_row("A", lane="gpu", step="G"), fx_row("B", lane="lock", step="M"))
    r = run(q, w, cmds=[fx_cmd("run-now", "A"), fx_cmd("run-now", "B")])
    case("one tick: a gpu job and a lock+gpu job never both start", r["started"] == ["A"] and any("started this tick" in x for x in r["why"]["B"]), r)
    v = view(fx_q(fx_row("B", lane="lock", step="M", status="running")), w, {"errors": []}, [])
    case("the view shows the GPU as taken by a lock+gpu job", v["lanes"]["gpu"]["running"] == "B" and v["lanes"]["lock"]["running"] == "B", v["lanes"])
    try:
        E = validate(dict(fx_q(fx_row("a")), log="x", results=2.5, applied=5), None) + validate(fx_q(fx_row("a", step="M", lane=["lock"])), {x["id"]: x for x in steps})
        ok = len(E) >= 4
    except Exception as e:          # noqa: BLE001
        ok, E = False, repr(e)
    case("validate: log/results/applied of the wrong type and a list lane are errors, no crash (G-Eng r5 S1)", ok, E)
    q = fx_q(fx_row("a"))
    m = apply_commands(q, [fx_cmd("pause-all", at="2026-12-11 09:00")], fx_world(), "Owner")
    case("a command older than 24 h is refused, not applied late", not q["state"].get("paused") and "older than 24 h" in q["log"][-1]["reason"], m)
    # G-Eng r6: --result with a --reason note (CLI)
    import subprocess
    d = Path(tempfile.mkdtemp(prefix="queue-r6-"))
    try:
        (d / "handoff").mkdir()
        (d / "repo").mkdir()
        out = subprocess.run([sys.executable, str(Path(__file__)), "--home", str(d), "--result", "X1", "failed", "--reason", "fine", "--dry-run"],
                             capture_output=True, text=True, encoding="utf-8", timeout=60).stdout
    finally:
        import shutil
        shutil.rmtree(d, ignore_errors=True)
    case("--result ID failed --reason note works (G-Eng r6 S1)", "would queue: result X1 failed fine" in out, out)
    q = fx_q(fx_row("a"))
    m = apply_commands(q, [fx_cmd("pause-all", by=None)], fx_world(), None)
    case("no owner in steps.json: no command applied", not q["state"].get("paused") and m, m)


SELF = [("validate", t_validate), ("review", t_review), ("order", t_order), ("needs", t_needs), ("safety", t_safety), ("budget", t_budget), ("night", t_night),
        ("chain", t_chain), ("controls", t_controls), ("stale", t_stale), ("files", t_files)]


# ---- --page-check: dispatch.html at the layout-check sizes (C13), light + dark, 100/125/200 % text ----
def page_check():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("page-check: playwright not installed (pip install playwright)")
        return 2
    lc = load(ROOT / "tools/layout-check/check.py", "lc_sizes")
    sizes = [(c, w, h) for c, a in lc.MATRIX.items() for (w, h) in a] + [(c, h, w) for c, a in lc.MATRIX.items() if c != "desktop" for (w, h) in a]
    d = Path(tempfile.mkdtemp(prefix="dispatch-page-"))
    q = fx_q(fx_row("P1b.commit", kind="commit", handoff="h1", status="running", last_run="2026-12-13 14:00 IST", hand=True),
             fx_row("R1F", step="B"), fx_row("LD1.render", lane="gpu", gate=["gpu_idle"]),
             fx_row("FA", needs=["P1b.commit"], status="waiting"), fx_row("X.check", kind="check", lane="free", status="failed", attempts=1),
             fx_row("Y", status="paused", attempts=2), fx_row("Z", status="skipped", notes="skipped: later"), fx_row("W", status="done"))
    q["log"] = [{"at": "2026-12-13 14:5" + str(i) + " IST", "cmd": c, "job": j, "state": s, "reason": rs, "source": "page"}
                for i, (c, j, s, rs) in enumerate([("run-now", "R1F", "applied", None), ("move", "FA", "refused", "no such job"), ("pause-all", None, "applied", None)])]
    q["results"] = [{"at": "2026-12-13 13:00 IST", "id": "X.check", "result": "failed (1/2)"}, {"at": "2026-12-13 14:00 IST", "id": "P1b.commit", "result": "started — by hand"}]   # file order: oldest first
    w = fx_world(handoffs={"h1": {"readme": True, "committed": False, "alerts": [], "placeholders": set()},
                           "h-orphan-with-a-very-long-name": {"readme": True, "committed": False, "alerts": [], "placeholders": set()}})
    res = decide(q, w)
    v = view(q, w, res, stale_check(q, w))
    (d / "dispatch.html").write_text(page_html(v, NOW, "tok", 2), encoding="utf-8")
    probe = """() => {const de=document.documentElement,bad=[],shut=e=>!!e.closest('details:not([open]) > :not(summary)');if(de.scrollWidth>de.clientWidth+1)bad.push('page wider than the screen: '+de.scrollWidth+' > '+de.clientWidth);
      for(const e of document.querySelectorAll('button,input:not([type=hidden]),a,summary')){const r=e.getBoundingClientRect();if(!r.width||shut(e))continue;
        if(e.tagName!=='A'&&(r.width<43.5||r.height<43.5))bad.push('tap < 44: '+(e.textContent||e.name).trim().slice(0,30)+' '+Math.round(r.width)+'x'+Math.round(r.height));
        if(r.right>de.clientWidth+1)bad.push('spills right: '+(e.textContent||'').trim().slice(0,30));}
      for(const e of document.querySelectorAll('body *')){if(!e.childNodes.length||![...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim()))continue;
        const fs=parseFloat(getComputedStyle(e).fontSize);if(fs<12.5&&!e.closest('.sr'))bad.push('text < 13 px: '+e.textContent.trim().slice(0,20));}
      const bs=[...document.querySelectorAll('button')].filter(b=>!shut(b)).map(b=>b.getBoundingClientRect()).filter(r=>r.width);
      for(let i=0;i<bs.length;i++)for(let j=i+1;j<bs.length;j++){const a=bs[i],b=bs[j];if(a.left<b.right-1&&b.left<a.right-1&&a.top<b.bottom-1&&b.top<a.bottom-1)bad.push('buttons overlap');}
      return [...new Set(bad)];}"""
    issues, n = [], 0
    with sync_playwright() as p:
        b = p.chromium.launch(**({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {}))
        for scheme in ("light", "dark"):
            for zoom in (100, 125, 200):
                for cls, w_, h_ in sizes if zoom != 200 else [s for s in sizes if s[1] in (360, 640, 768, 1280)]:
                    pg = b.new_page(viewport={"width": w_, "height": h_}, color_scheme=scheme)
                    pg.goto((d / "dispatch.html").as_uri())
                    pg.add_style_tag(content=f"html{{font-size:{zoom}%}}")
                    for x in pg.evaluate(probe):
                        issues.append(f"{cls} {w_}x{h_} {zoom}% {scheme}: {x}")
                    pg.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)")     # every More fold open
                    for x in pg.evaluate(probe):
                        issues.append(f"{cls} {w_}x{h_} {zoom}% {scheme} folds open: {x}")
                    pg.evaluate("document.querySelectorAll('details').forEach(d=>d.open=false)")
                    fs = pg.evaluate("parseFloat(getComputedStyle(document.body).fontSize)")
                    if fs < 16 * zoom / 100 - 0.5:          # G-A11y round 1: body text follows the browser's text size
                        issues.append(f"{cls} {w_}x{h_} {zoom}% {scheme}: body text {fs} px does not follow {zoom} % text")
                    if zoom in (100, 200) and w_ in (360, 1280):    # G-A11y round 1: the answer shows where the button was pressed
                        btn = pg.locator("button", has_text="Hold Laptop GPU")
                        btn.scroll_into_view_if_needed()
                        btn.click()
                        pg.wait_for_function("document.querySelector('output.said') && document.querySelector('output.said').textContent.length > 0", timeout=5000)
                        vis = pg.evaluate("""() => {const o=document.querySelector('output.said'),r=o.getBoundingClientRect();
                          return r.top>=0&&r.bottom<=innerHeight+1&&!!o.querySelector('code')&&!!o.querySelector('button');}""")
                        if not vis:
                            issues.append(f"{cls} {w_}x{h_} {zoom}% {scheme}: after a press the answer (+ command, Copy) is not on screen")
                        for x in pg.evaluate(probe):
                            issues.append(f"{cls} {w_}x{h_} {zoom}% {scheme} after a press: {x}")
                    n += 1
                    pg.close()
        b.close()
    for x in issues[:40]:
        print("  " + x)
    print(f"{'PASS' if not issues else 'FAIL'}: dispatch page {n} views, {len(issues)} issues")
    return 1 if issues else 0


def load(path, name):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main():
    global DEBUG
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for f in ("check", "selftest", "page-check", "run-next", "pause-all", "resume-all", "debug", "serve", "dry-run", "preview"):
        ap.add_argument("--" + f, action="store_true")
    for f in ("run-now", "pause", "resume", "retry", "hold", "release", "budget-today", "home", "reason"):
        ap.add_argument("--" + f)
    ap.add_argument("--skip")
    ap.add_argument("--only", metavar="ID", help="with --check / --preview: that row only")
    ap.add_argument("--move", nargs=2, metavar=("ID", "WHERE"))
    ap.add_argument("--result", nargs=2, metavar=("ID", "RESULT"))
    ap.add_argument("--port", type=int, default=8798)
    a = ap.parse_args()
    DEBUG = a.debug
    if a.selftest:
        return selftest()
    if a.page_check:
        return page_check()
    desk = load(Path(__file__).with_name("desk.py"), "dispatch_desk")
    try:
        home = desk.find_home(a.home)
        steps = json.loads((ROOT / "studio-docs/build/steps.json").read_text(encoding="utf-8"))
        owner = steps.get("owner")
        cmds_ = [c for c, on in (("run-now", a.run_now), ("pause", a.pause), ("resume", a.resume), ("retry", a.retry), ("hold", a.hold),
                                 ("release", a.release), ("budget-today", a.budget_today), ("skip", a.skip), ("move", a.move), ("result", a.result),
                                 ("run-next", a.run_next), ("pause-all", a.pause_all), ("resume-all", a.resume_all)) if on]
        if len(cmds_) > 1:
            raise QueueError("one control a call: " + ", ".join("--" + c for c in cmds_))
        cmd = next(((c, j, x) for c, j, x in (
            ("run-now", a.run_now, None), ("pause", a.pause, None), ("resume", a.resume, None), ("retry", a.retry, None),
            ("hold", None, a.hold), ("release", None, a.release), ("budget-today", None, a.budget_today),
            ("skip", a.skip, a.reason) if a.skip else (None, None, None), ("move", (a.move or [None])[0], (a.move or [None, None])[1]),
            ("result", (a.result or [None])[0], " ".join(x for x in ((a.result or [None, None])[1], a.reason) if x) or None),
            ("run-next", None, None) if a.run_next else (None, None, None), ("pause-all", None, None) if a.pause_all else (None, None, None),
            ("resume-all", None, None) if a.resume_all else (None, None, None)) if c and (j or x or c in ("run-next", "pause-all", "resume-all"))), None)
        if cmd:
            c = add_command(home / "handoff", cmd[0], cmd[1], cmd[2], by=owner, source="cli", dry=a.dry_run)
            if a.dry_run:
                print(f"dry run — would queue: {c['cmd']} {c['job'] or ''} {c['arg'] or ''} (nothing written)".replace("  ", " "))
                return 0
            print(f"command {c['id']} queued: {c['cmd']} {c['job'] or ''} {c['arg'] or ''} — applied on the next Dispatcher tick".replace("  ", " "))
            return 0
        if a.serve:
            srv = serve(home, owner, a.port, home / "repo" / "biology-studio" / "out" / "live")
            print(f"dispatch: http://localhost:{srv.server_address[1]}/  (Ctrl+C stops)", flush=True)
            with contextlib.suppress(KeyboardInterrupt):
                srv.serve_forever()
            return 0
        if a.check or a.preview or a.dry_run:      # all three only read: the board as the next tick would see it
            ctx = desk.Ctx(ROOT, home, dry=True)
            w = desk.queue_world(ctx)
            v, msgs = tick(home / "handoff", w, dry=True)
            q_ = load_queue(home / "handoff")
            v["errors_full"] = validate(q_, w["steps"]) if v["errors"] else []      # local only: --check shows them in full
            if a.only:
                v = dict(v, rows=[r for r in v["rows"] if r["id"] == a.only])
                msgs = [m for m in msgs if a.only in m]
            print(board(v))
            for m in msgs:
                print("note: " + m.replace("Ready, run by hand:", "Next tick would hand out:"))
            return 1 if v["errors"] else 0
    except (QueueError, desk.DeskError) as e:
        print(f"dispatch: {e}")
        return 2
    except Exception as e:          # noqa: BLE001 — a hand-edit nobody foresaw: one line, not a traceback (G-Eng r3 S1)
        print(f"dispatch: could not read the queue ({type(e).__name__}: {e}) — run with --debug for the details")
        if DEBUG:
            raise
        return 2
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
