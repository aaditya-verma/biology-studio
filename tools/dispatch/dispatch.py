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

  python tools/dispatch/dispatch.py --check                       # validate queue.json + commands file, print the board; writes nothing
  python tools/dispatch/dispatch.py --run-now P1b                 # owner controls: each adds one command for the next tick
  python tools/dispatch/dispatch.py --run-next | --pause-all | --resume-all | --pause ID | --resume ID | --retry ID
  python tools/dispatch/dispatch.py --hold lock|gpu | --release lock|gpu | --move ID up|down|top | --skip ID --reason "why"
  python tools/dispatch/dispatch.py --budget-today 120m|4|ignore|reset | --result ID done|failed|partial [--reason "note"]
  python tools/dispatch/dispatch.py --serve [--port 8798]         # the status page with working buttons (laptop, localhost only)
  python tools/dispatch/dispatch.py --page-check                  # dispatch.html on every layout-check size (Playwright)
  python tools/dispatch/dispatch.py --selftest                    # pure rules + files, no network, no git (also in CI)
  --home <dir>  Studio home (default: found from this file, or BIO_STUDIO_HOME) · --debug  print every rule as it runs
"""
import argparse, contextlib, copy, datetime as dt, html, http.server, json, os, re, secrets, sys, tempfile, threading, time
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
MAX_ATTEMPTS = 2          # 2 failures → paused + notify (item 4)
COOL_MIN = 10             # minutes between two starts (item 11)
POKE_MIN = 5              # a poke within this many minutes of the last one is ignored (logged)
DAY_JOBS = 4              # default daily cap on started jobs (run now skips it); owner: --budget-today 6
NIGHT = None              # EDIT: (from_h, to_h) IST hours when unattended chaining may start jobs, e.g. (22, 7); None = any hour
KIND_MIN = {"commit": 20, "build": 60, "render": 90, "research": 60, "check": 15}   # minutes counted against the budget when a row has no `minutes`
RUN_FLAG_H = 6            # a running row (or open run) older than this is stale
LOG_N, RESULTS_N, APPLIED_N = 20, 10, 500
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
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as e:
        raise QueueError(f"{what} is not readable JSON ({type(e).__name__})")


def write_atomic(p, obj):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    os.replace(tmp, p)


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
        except FileExistsError:
            if time.time() - lk.stat().st_mtime > 60:
                lk.unlink(missing_ok=True)
            elif time.time() - t0 > wait_s:
                raise QueueError("the commands file is busy — try again")
            time.sleep(0.05)
    try:
        yield
    finally:
        os.close(fd)
        lk.unlink(missing_ok=True)


def add_command(handoff, cmd, job=None, arg=None, by=None, now=None, source="cli"):
    """Append one owner command (validated first). Returns the stored command. The tick applies it."""
    now = now or dt.datetime.now(IST)
    c = {"id": f"c{now.strftime('%Y%m%d%H%M%S')}-{secrets.token_hex(3)}", "cmd": cmd, "job": job, "arg": arg, "by": by,
         "at": now.astimezone(IST).strftime("%Y-%m-%d %H:%M"), "source": source}
    why = cmd_shape(c)
    if why:
        raise QueueError(why)
    p = Path(handoff) / COMMANDS_FILE
    with file_lock(p):
        cur = read_json(p, COMMANDS_FILE) or {"schema": 1, "commands": []}
        if not isinstance(cur.get("commands"), list):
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
        if not isinstance(r.get("needs", []), list) or not isinstance(r.get("gate", []), list):
            E.append(f"{tag}: needs and gate are lists")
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
        if r.get("kind") == "commit" and not r.get("handoff"):
            E.append(f"{tag}: a commit row names its handoff folder")
        a = r.get("attempts", 0)
        if not isinstance(a, int) or a < 0:
            E.append(f"{tag}: attempts is a whole number")
        m = r.get("minutes")
        if m is not None and (not isinstance(m, int) or m <= 0):
            E.append(f"{tag}: minutes is a whole number > 0")
    for c in cycles(q["rows"]):
        E.append("needs loop: " + " → ".join(c))
    return E


def cycles(rows):
    by = {r["id"]: r for r in rows if isinstance(r, dict) and isinstance(r.get("id"), str)}
    out, seen = [], set()

    def walk(i, path):
        if i in path:
            loop = path[path.index(i):] + [i]
            key = frozenset(loop)
            if key not in seen:
                seen.add(key)
                out.append(loop)
            return
        for x in (by[i].get("needs") or []) if i in by and isinstance(by[i].get("needs"), list) else []:
            if x in by:
                walk(x, path + [i])
    for i in by:
        walk(i, [])
    return out


def cmd_shape(c):
    """None if the command is well formed, else why (fixed wording, safe to publish)."""
    if not isinstance(c, dict) or c.get("cmd") not in CMDS:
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
        text = rd.read_text(encoding="utf-8", errors="replace") if rd.exists() else ""
        ph = set()
        for f in sorted(p.rglob("*.md")) + sorted(p.rglob("*.json")):
            with contextlib.suppress(OSError):
                ph |= set(PLACEHOLDER_RE.findall(f.read_text(encoding="utf-8", errors="replace")))
        out[p.name] = {"readme": rd.exists(), "committed": bool(COMMITTED_RE.search(text)),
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
            return False, f"handoff {row.get('handoff')} has no README"
        return (not h["committed"], f"handoff {row.get('handoff')} is already committed")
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


def blockers(row, q, world, rows_by, busy):
    """Safety + order reasons this row can't start now (empty = only the budget may stop it). Never skipped by run now."""
    why = []
    if q["state"].get("paused"):
        why.append("paused (all)")
    for x in row.get("needs") or []:
        if not need_done(x, world, rows_by):
            why.append(f"waits for {x}" + (" (failed)" if x in rows_by and rows_by[x].get("status") in ("failed", "paused") else ""))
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
            why.append(f"gate {g}: {w}")
    lane = row.get("lane")
    if lane in (q["state"].get("hold") or []):
        why.append(f"{lane} lane held for you")
    if lane in busy:
        why.append(f"{lane} lane busy: {busy[lane]}")
    if lane == "lock":
        if world["lock"] != "free":
            why.append("the build lock is held" if world["lock"] == "held" else "lock state unknown")
    if lane in ("lock", "gpu"):
        o = [s for s, lanes, _ in open_runs(world) if lane in lanes and s != row.get("step")]
        if o:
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
        if not isinstance(cid, str) or cid in applied:
            continue
        applied.append(cid)
        why = cmd_shape(c)
        if not why and c.get("by") != owner:
            why = "only the owner's commands are applied"
        r = rows_by.get(c.get("job")) if not why and CMDS[c["cmd"]][0] else None
        if not why and CMDS[c["cmd"]][0] and r is None:
            why = "no such job"
        if not why:
            why = do_command(q, c, r, world)
        note(q, {"cmd": c.get("cmd") if isinstance(c, dict) and c.get("cmd") in CMDS else "?", "job": r["id"] if r else None,
                 "state": "refused" if why else "applied", "reason": why, "source": c.get("source") if isinstance(c, dict) else None}, now)
        if why:
            msgs.append(f"Command not applied: {c.get('cmd') if isinstance(c, dict) else '?'} {c.get('job') or ''} — {why}".replace("  ", " "))
        dbg("command", c.get("cmd"), c.get("job"), why or "applied")
    q["applied"] = applied[-APPLIED_N:]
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
        if r["status"] in ("done", "skipped"):
            return f"the job is {r['status']}"
        r["status"] = "paused"
    elif cmd == "resume":
        if r["status"] not in ("paused", "failed"):
            return "the job is not paused"
        r["status"] = "waiting"
    elif cmd in ("hold", "release"):
        h = [x for x in st.get("hold") or [] if x != a]
        st["hold"] = h + [a] if cmd == "hold" else h
    elif cmd == "move":
        i = rows.index(r)
        j = 0 if a == "top" else max(0, i - 1) if a == "up" else min(len(rows) - 1, i + 1)
        rows.insert(j, rows.pop(i))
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
    now, msgs, started = world["now"], [], []
    st = q.setdefault("state", {})
    E = validate(q, world["steps"])
    if E:
        return {"started": [], "notices": ["queue.json has errors — nothing started: " + E[0] + (f" (+{len(E) - 1} more)" if len(E) > 1 else "")],
                "why": {}, "errors": E, "poke": None}
    if poke:
        last = parse_stamp(st.get("last_poke"))
        st["last_poke"] = stamp(now)
        if last and now - last < dt.timedelta(minutes=POKE_MIN):
            note(q, {"cmd": "poke", "job": None, "state": "ignored", "reason": f"within {POKE_MIN} min of the last poke", "source": "poke"}, now)
            return {"started": [], "notices": [], "why": {}, "errors": [], "poke": "ignored"}
    rows_by = {r["id"]: r for r in q["rows"]}
    # finished by themselves
    for r in q["rows"]:
        if r["status"] in ("waiting", "ready", "running", "failed") and is_done(r, world, rows_by):
            if r["status"] == "running":
                finish(q, r, "done", world, "its step or handoff finished")
            else:
                r["status"] = "done"
    budget_today(q, world)
    busy = {r["lane"]: r["id"] for r in q["rows"] if r["status"] == "running" and r["lane"] != "free"}
    why, red = {}, []
    lanes_started = set()
    run_next = st.pop("run_next", False)
    for r in q["rows"]:
        if r["status"] in ("done", "skipped", "running", "paused"):
            continue
        if r["status"] == "failed":
            why[r["id"]] = ["failed — resume or retry it"]
            red.append(r["id"])
            continue
        b = blockers(r, q, world, rows_by, busy)
        if r["lane"] in lanes_started:
            b.append(f"{r['lane']} lane: {busy.get(r['lane'])} started this tick")
        if b:
            r["status"] = "waiting"
            why[r["id"]] = b
            continue
        forced = bool(r.get("run_now")) or run_next
        bud = None if forced else budget_block(q, world)
        if bud:
            r["status"] = "ready"
            why[r["id"]] = [bud]
            continue
        start(q, r, world, msgs, forced)
        started.append(r["id"])
        lanes_started.add(r["lane"])
        if r["lane"] != "free":
            busy[r["lane"]] = r["id"]
        if run_next:
            run_next = False
    if run_next:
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
    return {"started": started, "notices": msgs, "why": why, "errors": [], "poke": "used" if poke else None}


def start(q, r, world, msgs, forced):
    now, b = world["now"], budget_today(q, world)
    r.update(status="running", last_run=stamp(now), run_now=False, hand=HAND_ONLY)
    b["jobs"] += 1
    b["minutes"] += row_min(r)
    q["state"]["last_start"] = stamp(now)
    note(q, {"id": r["id"], "result": "started" + (" (run now)" if forced else "") + (" — by hand" if HAND_ONLY else "")}, now, "results")
    if HAND_ONLY:
        msgs.append(f"Ready, run by hand: {r['id']} — chat «{r.get('chat') or r.get('title') or r['id']}»"
                    + (f", prompt «{r['prompt']}»" if r.get("prompt") else "") + ". When it ends: dispatch.py --result " + r["id"] + " done|failed")


# ---- stale-check (item 5; report only) ----
def stale_check(q, world):
    out = []
    rows = [r for r in q.get("rows") or [] if isinstance(r, dict)]
    H = world["handoffs"]
    if H is not None:
        for r in rows:
            if r.get("handoff") and r.get("status") not in ("done", "skipped") and r["handoff"] not in H:
                out.append({"id": "missing_files", "detail": f"{r.get('id')}: handoff {r['handoff']} not found"})
        named = {r.get("handoff") for r in rows}
        for n, h in H.items():
            if not h["committed"] and n not in named and n not in ORPHAN_SKIP:
                out.append({"id": "orphan_handoff", "detail": f"handoff {n}: no queue row and no Committed line"})
        seen = {}
        for n, h in sorted(H.items()):
            if h["committed"]:
                continue
            for p in sorted(h["placeholders"]):
                if p in seen and seen[p] != n:
                    out.append({"id": "placeholder_clash", "detail": f"{p} in handoffs {seen[p]} and {n}"})
                seen.setdefault(p, n)
    for c in cycles(rows):
        out.append({"id": "needs_loop", "detail": " → ".join(c)})
    for s in world["steps"].values():
        if s.get("status") == "queued" and not any(r.get("step") == s["id"] for r in rows):
            out.append({"id": "queued_no_row", "detail": f"step {s['id']} is queued but has no queue row"})
    for r in rows:
        last = parse_stamp(r.get("last_run"))
        if r.get("status") == "running" and last and world["now"] - last > dt.timedelta(hours=RUN_FLAG_H):
            out.append({"id": "long_running", "detail": f"{r.get('id')}: running over {RUN_FLAG_H} h"})
    return out


# ---- the public view (desk.json schema 2 `queue`; ids, states and counts only) ----
def view(q, world, res, stale, pub=lambda s: s):
    st, b = q.get("state") or {}, (q.get("state") or {}).get("budget") or {}
    rows = [r for r in q.get("rows") or [] if isinstance(r, dict)]
    lanes = {l: {"running": next((r["id"] for r in rows if r.get("status") == "running" and r.get("lane") == l), None),
                 "held": l in (st.get("hold") or [])} for l in LANES}
    nxt = [r["id"] for r in rows if r.get("status") in ("ready", "waiting")][:5]
    return {
        "rows": [{"id": r.get("id"), "kind": r.get("kind"), "lane": r.get("lane"), "status": r.get("status"), "step": r.get("step"),
                  "needs": [x for x in r.get("needs") or [] if isinstance(x, str)], "attempts": r.get("attempts", 0),
                  "run_now": bool(r.get("run_now")), "hand": bool(r.get("hand")), "since": r.get("last_run"),
                  "why": [pub(w) for w in (res.get("why") or {}).get(r.get("id"), [])]} for r in rows],
        "next": nxt, "lanes": lanes, "paused": bool(st.get("paused")), "hand_only": HAND_ONLY,
        "budget": {"date": b.get("date"), "jobs": b.get("jobs", 0), "jobs_cap": b.get("jobs_cap"), "minutes": b.get("minutes", 0),
                   "minutes_cap": b.get("minutes_cap"), "ignore": bool(b.get("ignore")), "cool_min": COOL_MIN,
                   "night": list(NIGHT) if NIGHT else None},
        "errors": [pub(e) for e in res.get("errors") or []],
        "stale": [{"id": x["id"], "detail": pub(x["detail"])} for x in stale],
        "results": [{"id": x.get("id"), "result": x.get("result"), "at": x.get("at")} for x in (q.get("results") or [])[-RESULTS_N:]],
        "commands": [{"cmd": x.get("cmd"), "job": x.get("job"), "state": x.get("state"), "reason": pub(x["reason"]) if x.get("reason") else None,
                      "at": x.get("at")} for x in (q.get("log") or [])[-LOG_N:]],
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
        cmds, msgs = [], [f"Owner commands not read: {e}"]
    if isinstance(q, dict) and isinstance(q.get("rows"), list) and not validate(q, world["steps"]):
        msgs += apply_commands(q, cmds, world, world["owner"])
    res = decide(q, world, poke=poke)
    msgs += res["notices"]
    stale = stale_check(q, world) if isinstance(q, dict) else []
    v = view(q, world, res, stale, pub)
    if not dry and q != q0 and not res["errors"]:
        write_atomic(handoff / QUEUE_FILE, q)
    if not dry and page:
        write_page(page, v, world["now"])
    return v, msgs


# ---- dispatch.html (item 6; W5b.q3: working buttons when served by --serve; copyable commands otherwise) ----
LABEL = {"waiting": "waiting", "ready": "ready", "running": "running", "done": "done", "failed": "failed", "paused": "paused", "skipped": "skipped"}
PAGE_CSS = """<style>
/* EDIT: page look — sizes follow the app's floor: tap ≥ 44 px, text ≥ 14 px; light and dark */
:root{color-scheme:light dark;--bg:#fbfaf7;--fg:#1d1d1b;--mut:#5c5b57;--line:#d9d6cf;--card:#fff;--acc:#1f5fa8;--bad:#a1271d;--ok:#2d6b2f}
@media (prefers-color-scheme:dark){:root{--bg:#141414;--fg:#ecebe8;--mut:#b4b2ac;--line:#3a3936;--card:#1e1e1d;--acc:#8cb8ef;--bad:#f0938a;--ok:#93cf8f}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif;overflow-wrap:anywhere}
main{max-width:1100px;margin:0 auto;padding:12px max(12px,env(safe-area-inset-right)) 32px max(12px,env(safe-area-inset-left))}
h1{font-size:1.4rem;margin:.3em 0}h2{font-size:1.1rem;margin:0 0 .4em}p{margin:.3em 0}
.grid{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));align-items:start}
section{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px}
.mut{color:var(--mut)}.sm{font-size:.9rem}.mono{font-family:ui-monospace,Consolas,monospace}
.badge{display:inline-block;border:1px solid currentColor;border-radius:999px;padding:0 .5em;font-size:.85rem;margin-left:.3em}
.bad{color:var(--bad)}.ok{color:var(--ok)}
ul{list-style:none;margin:0;padding:0}li{padding:8px 0;border-top:1px solid var(--line)}li:first-child{border-top:0}
.acts{display:flex;flex-wrap:wrap;gap:8px;margin-top:6px}form{margin:0;display:inline-flex;gap:6px;flex-wrap:wrap;align-items:center}
button,input{font:inherit;min-height:44px;min-width:44px;border-radius:10px;border:1px solid var(--line);background:var(--card);color:var(--fg);padding:0 14px}
button{cursor:pointer;border-color:var(--acc);color:var(--acc);font-weight:600}input{max-width:12em}
button:focus-visible,input:focus-visible,a:focus-visible{outline:3px solid var(--acc);outline-offset:2px}
a{color:var(--acc)}output{display:block;margin-top:8px}code{word-break:break-all}
.banner{border-left:4px solid var(--bad);padding:6px 10px;background:color-mix(in srgb,var(--bad) 8%,transparent)}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
</style>"""
PAGE_JS = """<script>
// EDIT: page script — POST to /command when served by `dispatch.py --serve`; otherwise show the command to copy (W5b.q3). ?debug=1 logs.
(function(){var dbg=/[?&]debug=1/.test(location.search),out=document.getElementById('said');
function show(t,bad){out.textContent=t;out.className=bad?'bad':'';}
document.querySelectorAll('form[data-cli]').forEach(function(f){f.addEventListener('submit',function(e){e.preventDefault();
  var d=new URLSearchParams(new FormData(f)),cli=f.getAttribute('data-cli')+(d.get('arg')&&f.hasAttribute('data-arg')?' '+JSON.stringify(d.get('arg')):'');
  if(dbg)console.log('[dispatch] submit',d.toString());
  fetch('command',{method:'POST',body:d,headers:{'Content-Type':'application/x-www-form-urlencoded'}}).then(function(r){return r.text().then(function(t){
    if(!r.ok)throw new Error(t||('HTTP '+r.status));show(t+' It applies on the next tick.');});})
  .catch(function(x){if(dbg)console.log('[dispatch] post failed',x);
    show('Buttons work only on the laptop page (python tools/dispatch/dispatch.py --serve). Run this in the dispatcher clone, or paste it into any chat: python tools/dispatch/dispatch.py '+cli,false);});});});})();
</script>"""


def esc(x):
    return html.escape("" if x is None else str(x))


def form(cmd, label, job=None, arg=None, ask=None, token=""):
    """One button (a POST form). ask = a text field label (reason / budget)."""
    flag = "--" + cmd + (f" {job}" if job else "") + (f" {arg}" if arg and not ask else "")
    hid = f'<input type="hidden" name="cmd" value="{esc(cmd)}"><input type="hidden" name="token" value="{esc(token)}">'
    hid += f'<input type="hidden" name="job" value="{esc(job)}">' if job else ""
    hid += f'<input type="hidden" name="arg" value="{esc(arg)}">' if arg and not ask else ""
    field = ""
    if ask:
        fid = f"f-{cmd}-{job or 'all'}"
        field = f'<label class="sr" for="{esc(fid)}">{esc(ask)}</label><input id="{esc(fid)}" name="arg" required placeholder="{esc(ask)}">'
        flag += " --reason" if cmd == "skip" else ""
    return (f'<form method="post" action="command" data-cli="{esc(flag)}"{" data-arg" if ask else ""}>{hid}{field}'
            f'<button type="submit">{esc(label)}<span class="sr"> {esc(job or "")}</span></button></form>')


def page_html(v, now, token="", pending=0):
    rows = v.get("rows") or []
    by = {r["id"]: r for r in rows}
    b = v.get("budget") or {}
    T = lambda r: f'<b class="mono">{esc(r["id"])}</b> <span class="mut">{esc(r.get("kind"))} · {esc(r.get("lane"))} lane{(" · step " + esc(r["step"])) if r.get("step") else ""}</span>'
    st = lambda r: f'<span class="badge{" bad" if r.get("status") in ("failed", "paused") else ""}">{esc(LABEL.get(r.get("status"), r.get("status")))}</span>'

    def acts(r):
        a = []
        if r["status"] in ("waiting", "ready", "paused", "failed"):
            a.append(form("run-now", "Run now", r["id"], token=token))
        if r["status"] in ("waiting", "ready", "failed"):
            a.append(form("pause", "Pause", r["id"], token=token))
        if r["status"] in ("paused", "failed"):
            a.append(form("resume", "Resume", r["id"], token=token))
        if r["status"] in ("failed", "paused", "skipped"):
            a.append(form("retry", "Retry", r["id"], token=token))
        if r["status"] in ("waiting", "ready", "paused"):
            a += [form("move", "Up", r["id"], "up", token=token), form("move", "Down", r["id"], "down", token=token),
                  form("move", "Top", r["id"], "top", token=token), form("skip", "Skip", r["id"], ask="Reason to skip", token=token)]
        if r["status"] == "running":
            a += [form("result", "Done", r["id"], "done", token=token), form("result", "Failed", r["id"], "failed", token=token)]
        return f'<div class="acts">{"".join(a)}</div>' if a else ""

    def item(r, why=True, act=True):
        w = "".join(f'<br><span class="sm">{esc(x)}</span>' for x in (r.get("why") or [])) if why else ""
        flags = (' <span class="badge">run now</span>' if r.get("run_now") else "") + (' <span class="badge">by hand</span>' if r.get("hand") else "")
        since = f'<br><span class="sm mut">since {esc(r["since"])}</span>' if r.get("status") == "running" and r.get("since") else ""
        return f"<li>{T(r)} {st(r)}{flags}{since}{w}{acts(r) if act else ''}</li>"

    lanes = "".join(f'<li><b>{esc(l)}</b> — {("running " + esc(x["running"])) if x["running"] else "free"}'
                    f'{" · <span class=badge>held for you</span>" if x["held"] else ""}<div class="acts">'
                    f'{form("release" if x["held"] else "hold", ("Release " if x["held"] else "Hold ") + l, arg=l, token=token)}</div></li>'
                    for l, x in (v.get("lanes") or {}).items() if l != "free") + \
        (f'<li><b>free</b> — {("running " + esc(v["lanes"]["free"]["running"])) if (v.get("lanes") or {}).get("free", {}).get("running") else "no lane limit"}</li>')
    running = [r for r in rows if r["status"] == "running"]
    nxt = [by[i] for i in v.get("next") or [] if i in by]
    waiting = [r for r in rows if r["status"] == "waiting" and any(w.startswith("waits for") or w.startswith("waiting on you") for w in r.get("why") or [])]
    other = [r for r in rows if r["status"] in ("failed", "paused", "skipped", "done")]
    li = lambda a, f=item: "<ul>" + "".join(f(r) for r in a) + "</ul>" if a else '<p class="mut">Nothing</p>'
    cap = lambda n, c: f"{n}/{c}" if c is not None else f"{n} (no cap)"
    bud = (f'<p>Today {esc(b.get("date"))}: jobs {esc(cap(b.get("jobs", 0), b.get("jobs_cap")))} · minutes {esc(cap(b.get("minutes", 0), b.get("minutes_cap")))}'
           f'{" · <b>cap ignored today</b>" if b.get("ignore") else ""} · {esc(b.get("cool_min"))} min between starts'
           f'{(" · night window " + esc(b["night"][0]) + ":00–" + esc(b["night"][1]) + ":00") if b.get("night") else ""}</p>'
           f'<div class="acts">{form("budget-today", "Set today", ask="120m, 4, ignore or reset", token=token)}</div>')
    stale = "<ul>" + "".join(f'<li><span class="mono">{esc(x["id"])}</span> {esc(x["detail"])}</li>' for x in v.get("stale") or []) + "</ul>" if v.get("stale") else '<p class="mut">All clear</p>'
    res = "<ul>" + "".join(f'<li><span class="mono">{esc(x["id"])}</span> {esc(x["result"])} <span class="sm mut">{esc(x["at"])}</span></li>' for x in reversed(v.get("results") or [])) + "</ul>" if v.get("results") else '<p class="mut">None yet</p>'
    log = "<ul>" + "".join(f'<li><span class="mono">{esc(x["cmd"])}</span> {esc(x.get("job") or "")} <span class="badge{" bad" if x["state"] == "refused" else ""}">{esc(x["state"])}</span>'
                           f'{(" " + esc(x["reason"])) if x.get("reason") else ""} <span class="sm mut">{esc(x["at"])}</span></li>' for x in reversed(v.get("commands") or [])) + "</ul>" if v.get("commands") else '<p class="mut">None yet</p>'
    err = "".join(f'<p class="banner">queue.json error: {esc(e)}</p>' for e in v.get("errors") or [])
    top = ((f'<p class="banner"><b>Paused</b> — nothing starts until you resume.</p>' if v.get("paused") else "")
           + (f'<p class="sm">Part 1: a started job is handed to you (“by hand”) — open its chat and paste its prompt; nothing launches by itself yet.</p>' if v.get("hand_only") else "")
           + (f'<p class="sm">{pending} command{"s" if pending != 1 else ""} waiting for the next tick.</p>' if pending else ""))
    glob = (form("run-next", "Run next", token=token) + (form("resume-all", "Resume all", token=token) if v.get("paused") else form("pause-all", "Pause all", token=token)))
    return ('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>Dispatcher queue</title>{PAGE_CSS}<main><h1>Dispatcher queue</h1>'
            f'<p class="sm mut">Updated {esc(stamp(now))} by the Dispatcher tick · <a href="index.html">live runs</a></p>{err}{top}'
            f'<div class="acts" role="group" aria-label="Whole queue">{glob}</div><output id="said" role="status" aria-live="polite"></output>'
            f'<div class="grid"><section aria-labelledby="h-l"><h2 id="h-l">Lanes</h2><ul>{lanes}</ul></section>'
            f'<section aria-labelledby="h-r"><h2 id="h-r">Now running</h2>{li(running)}</section>'
            f'<section aria-labelledby="h-n"><h2 id="h-n">Next 5</h2>{li(nxt)}</section>'
            f'<section aria-labelledby="h-w"><h2 id="h-w">Waiting on</h2><p class="sm mut">jobs that wait for another job, a step or you (buttons under Next 5)</p>{li(waiting, lambda r: item(r, act=False))}</section>'
            f'<section aria-labelledby="h-b"><h2 id="h-b">Budget</h2>{bud}</section>'
            f'<section aria-labelledby="h-s"><h2 id="h-s">Stale-check</h2>{stale}</section>'
            f'<section aria-labelledby="h-o"><h2 id="h-o">Stopped, skipped and done</h2>{li(other)}</section>'
            f'<section aria-labelledby="h-x"><h2 id="h-x">Last 10 results</h2>{res}</section>'
            f'<section aria-labelledby="h-c"><h2 id="h-c">Command log</h2>{log}</section></div></main>{PAGE_JS}</html>')


def write_page(p, v, now):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    (p.parent / "dispatch-view.json").write_text(json.dumps({"at": stamp(now), "view": v}, ensure_ascii=False), encoding="utf-8")
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(page_html(v, now), encoding="utf-8")
    os.replace(tmp, p)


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
                applied = set(load_queue(handoff).get("applied") or [])
                pending = sum(1 for c in load_commands(handoff) if isinstance(c, dict) and c.get("id") not in applied)
            except QueueError:
                pending = 0
            self._send(200, page_html(v, at, token, pending), "text/html; charset=utf-8")

        def do_POST(self):
            if not self._local():
                return self._send(403, "localhost only")
            if urlsplit(self.path).path != "/command":
                return self._send(404, "not found")
            n = int(self.headers.get("Content-Length") or 0)
            if n > 4000:
                return self._send(413, "too long")
            f = {k: v[0] for k, v in parse_qs(self.rfile.read(n).decode("utf-8", "replace")).items()}
            if not secrets.compare_digest(f.get("token", ""), token):
                return self._send(403, "Old page — reload it and try again.")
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
        L.append(f"  {r['status']:<8}{r['id']:<14}{r['lane']:<5}{'; '.join(r['why'])}")
    L += [f"  error   {e}" for e in v["errors"]] + [f"  stale   {x['id']}: {x['detail']}" for x in v["stale"]]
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
    case("busy lane: the next lock job waits", "lock lane busy: a" in r["why"]["b"], r["why"]["b"])
    case("after the cool-down another lane starts", r["started"] == ["g"], r)


def t_needs(case, run, st):
    q = fx_q(fx_row("a", needs=["B"]), fx_row("b", needs=["A"]), fx_row("c", needs=["d"]), fx_row("d", status="done"))
    r = run(q)
    case("needs a step not done: waits", "waits for B" in r["why"]["a"])
    case("needs a done step / done row: starts", r["started"] == ["b"] and st(q, "c") == "waiting", r)
    q = fx_q(fx_row("a", step="D", kind="check", lane="free"), fx_row("b", step="E"))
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
    case("run now skips the budget but not a failed gate (says which)", not r["started"] and "gate ci_green: CI on main is not green" in r["why"]["a"], r["why"])
    case("gpu_idle unknown in the cloud: gpu job waits", "gate gpu_idle: GPU state unknown here" in r["why"]["g"])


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
    case("hold lane: lock kept free for you", st(q, "a") == "waiting" and "lock lane held for you" in r["why"]["a"])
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
        case("page: lanes, next, waiting, stale, results, log, buttons", all(x in h for x in ("Lanes", "Next 5", "Waiting on", "Stale-check", "Last 10 results", "Command log", 'name="cmd" value="resume"')))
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


SELF = [("validate", t_validate), ("order", t_order), ("needs", t_needs), ("safety", t_safety), ("budget", t_budget), ("night", t_night),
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
    q["results"] = [{"at": "2026-12-13 14:00 IST", "id": "P1b.commit", "result": "started — by hand"}, {"at": "2026-12-13 13:00 IST", "id": "X.check", "result": "failed (1/2)"}]
    w = fx_world(handoffs={"h1": {"readme": True, "committed": False, "alerts": [], "placeholders": set()},
                           "h-orphan-with-a-very-long-name": {"readme": True, "committed": False, "alerts": [], "placeholders": set()}})
    res = decide(q, w)
    v = view(q, w, res, stale_check(q, w))
    (d / "dispatch.html").write_text(page_html(v, NOW, "tok", 2), encoding="utf-8")
    probe = """() => {const de=document.documentElement,bad=[];if(de.scrollWidth>de.clientWidth+1)bad.push('page wider than the screen: '+de.scrollWidth+' > '+de.clientWidth);
      for(const e of document.querySelectorAll('button,input:not([type=hidden]),a')){const r=e.getBoundingClientRect();if(!r.width)continue;
        if(e.tagName!=='A'&&(r.width<43.5||r.height<43.5))bad.push('tap < 44: '+(e.textContent||e.name).trim().slice(0,30)+' '+Math.round(r.width)+'x'+Math.round(r.height));
        if(r.right>de.clientWidth+1)bad.push('spills right: '+(e.textContent||'').trim().slice(0,30));}
      for(const e of document.querySelectorAll('body *')){if(!e.childNodes.length||![...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim()))continue;
        const fs=parseFloat(getComputedStyle(e).fontSize);if(fs<12.5&&!e.closest('.sr'))bad.push('text < 13 px: '+e.textContent.trim().slice(0,20));}
      const bs=[...document.querySelectorAll('button')].map(b=>b.getBoundingClientRect()).filter(r=>r.width);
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
    for f in ("check", "selftest", "page-check", "run-next", "pause-all", "resume-all", "debug", "serve"):
        ap.add_argument("--" + f, action="store_true")
    for f in ("run-now", "pause", "resume", "retry", "hold", "release", "budget-today", "home", "reason"):
        ap.add_argument("--" + f)
    ap.add_argument("--skip")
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
        cmd = next(((c, j, x) for c, j, x in (
            ("run-now", a.run_now, None), ("pause", a.pause, None), ("resume", a.resume, None), ("retry", a.retry, None),
            ("hold", None, a.hold), ("release", None, a.release), ("budget-today", None, a.budget_today),
            ("skip", a.skip, a.reason), ("move", (a.move or [None])[0], (a.move or [None, None])[1]),
            ("result", (a.result or [None])[0], " ".join(x for x in ((a.result or [None, None])[1], a.reason) if x) or None),
            ("run-next", None, None) if a.run_next else (None, None, None), ("pause-all", None, None) if a.pause_all else (None, None, None),
            ("resume-all", None, None) if a.resume_all else (None, None, None)) if c and (j or x or c in ("run-next", "pause-all", "resume-all"))), None)
        if cmd:
            c = add_command(home / "handoff", cmd[0], cmd[1], cmd[2], by=owner, source="cli")
            print(f"command {c['id']} queued: {c['cmd']} {c['job'] or ''} {c['arg'] or ''} — applied on the next Dispatcher tick".replace("  ", " "))
            return 0
        if a.serve:
            srv = serve(home, owner, a.port, home / "repo" / "biology-studio" / "out" / "live")
            print(f"dispatch: http://localhost:{srv.server_address[1]}/  (Ctrl+C stops)", flush=True)
            with contextlib.suppress(KeyboardInterrupt):
                srv.serve_forever()
            return 0
        if a.check:
            ctx = desk.Ctx(ROOT, home, dry=True)
            v, msgs = tick(home / "handoff", desk.queue_world(ctx), dry=True)
            print(board(v))
            for m in msgs:
                print("note: " + m)
            return 1 if v["errors"] else 0
    except (QueueError, desk.DeskError) as e:
        print(f"dispatch: {e}")
        return 2
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
