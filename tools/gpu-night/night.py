#!/usr/bin/env python3
"""The GPU runner (GNQ): keeps the laptop GPU rendering day and night without a chat, through the render queue. Owner doc: tools/gpu-night/README.md.
  night.py --status                       what it does now, health, pauses, ready list
  night.py --mode off | nights | day_night      the owner's switch (also on the status page, GPU lane panel)
  night.py --summary                      write the morning summary now       --docs-done   a chat has committed the queued results
  night.py --serve                        the service (the Windows task `Biology Studio - GPU night queue` runs this)
  night.py --once                         one decision, nothing started (with --debug: every reading)
  night.py --install [--dry-run]          the runner's own clone repo/bio-night + the Windows task
  night.py --selftest                     stand-in queue and laptop, no GPU (also in CI)
  every command: --home DIR · --debug · --dry-run
It starts tools/render-queue/rq.py --run and stops it again; it renders nothing itself, never edits the queue's code, never commits, never pushes.
The switch listens on 127.0.0.1:8803 only."""
import argparse, collections, contextlib, http.server, json, os, re, subprocess, sys, threading, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "tools" / "render-queue"), str(ROOT / "tools" / "live")]
import health as H       # noqa: E402
import live as L         # noqa: E402  atomic write
import sensors as X      # noqa: E402

# EDIT: settings. <Studio home>/gpu-night/settings.json with any of these keys wins over this table (no repo edit needed).
SETTINGS = {
    "night_from": 22, "night_to": 7,     # the night window, hours
    "check_s": 60,                       # health check
    "tick_s": 2,                         # owner at the laptop? switch changed?
    "clear_s": 600,                      # go on only after this long with everything in order (owner, 26 Dec 2026)
    "idle_s": 900,                       # day: the laptop must be unused this long
    "ram_pct": 25, "ram_gb": 6,          # free memory: both (owner)
    "ram_start_gb": 2,                   # to start, this much more: Blender itself needs it, else it would start and stop in turns
    "disk_gb": 20,                       # free on the render drive
    "disk_queue_gb": 20,                 # the queue's own disk limit while this runs (min_free_gb)
    "gpu_start_c": 72,                   # start only at or under this (the queue itself pauses at 82 and goes on at 72; RQC.q1)
    "gpu_cap_c": 82,                     # the owner's heat cap
    "cpu_limit_pct": 90,                 # the processor holds itself back below this % of its speed = its own heat cap (health.py cpu())
    "cpu_load_pct": 95,                  # busier than this without us = no room
    "heat_stop": 3, "heat_window_s": 3600,      # so many heat pauses within this time → stop until the next window
    "range_day_s": 60, "range_night_s": 120,    # seconds of rendering per Blender start (the queue's range_s) = the work a stop can cost; shorter pieces waste time starting Blender
    "grace_day_s": 20, "grace_night_s": 180,    # wait this long for the piece in progress, then stop at once
    "replan_s": 600,                     # look for new work, and for a chat that opened a GPU step
}
PLAN_S = 600      # EDIT: a planner that takes longer is cut off. Not shorter: it needed up to about 350 s on a busy laptop (GNR: README, "Readings and helpers")
MODES = {"off": "Off", "nights": "Nights only", "day_night": "Day + night"}
DEFAULT_MODE = "day_night"
PORT = 8803
TASK = "Biology Studio - GPU night queue"
CLONE = "bio-night"
PY = sys.executable
DEBUG = False


class Refuse(Exception):
    pass


def dbg(*m):
    if DEBUG:
        print("[gpu-night]", *m, file=sys.stderr, flush=True)


def stamp(t=None, f="%Y-%m-%d %H:%M:%S"):
    return time.strftime(f, time.localtime(t))


def jread(p, default=None):
    for _ in range(5):
        try:
            return json.loads(Path(p).read_text(encoding="utf-8"))
        except FileNotFoundError:
            return default
        except (OSError, ValueError):
            time.sleep(0.05)
    return default


def jwrite(p, d):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    return L.write_atomic(Path(p), json.dumps(d, ensure_ascii=False, indent=1) + "\n")


def lines(p, since=0, key="t", tail=2_000_000):
    """The rows of a .jsonl file since a moment; a damaged line is skipped."""
    out = []
    with contextlib.suppress(OSError), open(p, "rb") as f:
        f.seek(0, 2)
        f.seek(max(0, f.tell() - tail))
        for x in f.read().decode("utf-8", errors="replace").splitlines():
            with contextlib.suppress(ValueError, TypeError, KeyError):
                r = json.loads(x)
                if r[key] >= since:
                    out.append(r)
    return out


def append(p, row):
    with contextlib.suppress(OSError):
        Path(p).parent.mkdir(parents=True, exist_ok=True)
        with open(p, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def find_home(arg=None):
    if arg or os.environ.get("BIO_STUDIO_HOME"):
        return Path(arg or os.environ["BIO_STUDIO_HOME"]).resolve()
    for p in ROOT.parents:
        if (p / "handoff").is_dir() and (p / "repo").is_dir():
            return p
    raise Refuse("Studio home not found: use --home")


def settings(base):
    s, own = dict(SETTINGS), jread(base / "settings.json", {})
    if isinstance(own, dict):
        s.update({k: v for k, v in own.items() if k in s and type(v) in (int, float) and v >= 0})
    return s


def mode_of(base):
    m = (jread(base / "mode.json") or {}).get("mode")
    return m if m in MODES else DEFAULT_MODE


def set_mode(base, m, by):
    if m not in MODES:
        raise Refuse(f"mode is one of {', '.join(MODES)}")
    if not jwrite(base / "mode.json", {"mode": m, "by": by, "at": stamp()}):
        raise Refuse("the switch could not be saved; try again")
    append(base / "log.jsonl", {"t": time.time(), "what": "switch", "why": f"{MODES[m]} ({by})"})


def window(t, c):
    """("night" or "day", when it ends)"""
    x, a, b = time.localtime(t), int(c["night_from"]), int(c["night_to"])
    night = a <= x.tm_hour < b if a < b else x.tm_hour >= a or x.tm_hour < b      # a night may also start after midnight
    end = b if night else a
    return ("night" if night else "day"), time.mktime((x.tm_year, x.tm_mon, x.tm_mday + (end <= x.tm_hour), end, 0, 0, 0, 0, -1))


def window_start(t, c):
    x = time.localtime(t)
    h = int(c["night_from"] if window(t, c)[0] == "night" else c["night_to"])
    return time.mktime((x.tm_year, x.tm_mon, x.tm_mday - (h > x.tm_hour), h, 0, 0, 0, 0, -1))


# -------------------------------------------------------------------------------------------------------------------- guards
def guards(r, c, period, running):
    """[(name, in order?, words)]. A reading that is missing counts as not in order. running: the queue's own Blender is on."""
    g, battery = [], r.get("mains") is False      # on battery nothing asks the GPU (that would wake it); Power says no anyway
    t = r.get("gpu_c")
    cap = c["gpu_cap_c"] if running else c["gpu_start_c"]
    # while it renders at night the queue handles the heat itself (82 pause, 72 go on); by day the runner also stops and waits
    g.append(("GPU heat", True, "not measured on battery") if battery and t is None else ("GPU heat", t is not None and (t < cap if running and period == "day" else running or t <= cap), "temperature not readable" if t is None else f"{t} °C, {'cap' if running else 'starts at'} {cap} °C"))
    u = r.get("cpu")
    ok = bool(u) and u["limit"] >= c["cpu_limit_pct"] and (running or u["load"] < c["cpu_load_pct"])
    g.append(("Processor", True, "not measured on battery") if battery and not u else ("Processor", ok, "not readable" if not u else f"held back to {u['limit']} % of its speed" if u["limit"] < c["cpu_limit_pct"] else f"{u['load']} % busy, not held back by heat"))
    f, tot = r.get("ram_free"), r.get("ram_total")
    need = max(c["ram_gb"], (tot or 0) * c["ram_pct"] / 100)
    need += 0 if running else c["ram_start_gb"]
    g.append(("Memory", f is not None and f >= need, "not readable" if f is None else f"{f:g} GB free, needs {need:g} GB" + ("" if running else " to start")))
    d = r.get("disk_free")
    g.append(("Disk", d is not None and d >= c["disk_gb"], "not readable" if d is None else f"{d} GB free, needs {c['disk_gb']} GB"))
    g.append(("Power", r.get("mains") is True, "plugged in" if r.get("mains") else "on battery" if r.get("mains") is False else "not readable"))
    k = r.get("checks")
    g.append(("Other checks", k == [], "not readable" if k is None else "none running" if not k else "a chat runs " + ", ".join(k)))
    b = r.get("blender")
    g.append(("Other renders", b == [], "not readable" if b is None else "none" if not b else "another Blender is open"))
    return g


def owner_guard(idle, c, period):
    if period == "night":
        return ("You", True, "nights run also while you use the laptop")
    ok = idle is not None and idle >= c["idle_s"]
    return ("You", ok, "not readable" if idle is None else f"laptop unused for {int(idle // 60)} min" if ok else f"laptop in use (needs {c['idle_s'] // 60} quiet min)")


# --------------------------------------------------------------------------------------------------------------- render queue
class Queue:
    """The render queue as a child process. It ends with this service (Windows job object of sensors.py), and Blender ends with it."""

    def __init__(self, home):
        self.home, self.base = home, home / "render-queue"
        self.p, self.x, self.tail = None, X.Sensors(), collections.deque(maxlen=40)
        self.extra = []      # tests: the queue's stand-in renderer and sensors
        self.log = lambda what, why="": None      # the service puts its own log here

    def cmd(self, *a):
        return [PY, "-X", "utf8", str(ROOT / "tools/render-queue/rq.py"), "--home", str(self.home), *self.extra, *a]

    def start(self, ids):
        self.tail.clear()
        f = self.home / "gpu-night" / "queue.log"
        with contextlib.suppress(OSError):
            if f.stat().st_size > 20_000_000:
                os.replace(f, f.with_suffix(".old.log"))
        self.p = self.x.child(self.cmd("--run", "--until-empty", "--only", ",".join(ids)))

        def pump(p=self.p):
            with contextlib.suppress(Exception), open(self.home / "gpu-night" / "queue.log", "a", encoding="utf-8") as f:
                for ln in p.stdout:
                    self.tail.append(ln.rstrip())
                    f.write(ln)
                    f.flush()
        threading.Thread(target=pump, daemon=True).start()

    def running(self):
        return self.p is not None and self.p.poll() is None

    def pid(self):
        return self.p.pid if self.running() else None

    def busy_elsewhere(self):
        """Another chat's queue runner works on the same queue."""
        return not self.running() and X.locked(self.base)

    def stop(self, now=False):
        """Ask the queue to stop: the same flag files as `rq.py --stop [--now]`, written here. That command needed a new Python each time, up to 41 s on a
        busy laptop, and hung past its limit of 60 s three times (GNR). The queue clears the flags itself at every start and end;
        a stop written while it is still starting is lost: supervise() then asks at once after the grace time, and ends it by force a minute later."""
        try:
            d = self.base / "control"
            d.mkdir(parents=True, exist_ok=True)
            for f in ("stop", "now") if now else ("stop",):
                (d / f).write_text(stamp(), encoding="utf-8")
        except OSError as e:      # supervise() goes on: at once, then by force
            self.log("error", f"the stop flag of the render queue could not be written: {e}")

    def kill(self):
        if self.running():
            self.x.kill(self.p)

    def state(self):
        return jread(self.base / "state.json", {}) or {}

    def heat(self, since):
        """Start times of the heat pauses since a moment."""
        t = {round(r["t0"]) for r in lines(self.base / "heat.jsonl", since, "t0")}
        h = self.state().get("heat")
        return sorted(t | ({round(h["t0"])} if h and h["t0"] >= since else set()))

    def tune(self, range_s, settled):
        """The queue's own settings file. While this runs (range_s): short pieces by day and the owner's disk limit; after it (None) both are again
        what they were. Finished episodes are locked for good. Every other key stays; a file that can't be read is left alone."""
        p, kept = self.base / "settings.json", self.home / "gpu-night" / "queue-settings.json"
        try:
            own = json.loads(p.read_text(encoding="utf-8-sig"))
        except FileNotFoundError:
            own = {}
        except (OSError, ValueError) as e:
            raise Refuse(f"{p} can't be read ({e}); repair it") from e
        if not isinstance(own, dict):
            raise Refuse(f"{p} is not a settings file")
        old = jread(kept)
        new = {**own, **({"settled": sorted({*own.get("settled", []), *settled})} if settled else {})}
        if range_s:
            if old is None:
                old = {k: own.get(k) for k in ("range_s", "min_free_gb")}
                if not jwrite(kept, old):
                    raise Refuse(f"{kept} could not be written")
            new.update(range_s=range_s, min_free_gb=max(settings(kept.parent)["disk_queue_gb"], old.get("min_free_gb") or 0))
        elif old is not None:
            for k, v in old.items():
                new.pop(k, None)
                if v is not None:
                    new[k] = v
        if new != own and not jwrite(p, new):
            raise Refuse(f"{p} could not be written")
        if not range_s:
            kept.unlink(missing_ok=True)


def run_plan(home, add):
    """plan.py as its own process, so it reads the code and data that are on disk now."""
    r = X.helper("plan.py" + (" --add" if add else ""), [PY, "-X", "utf8", str(HERE / "plan.py"), "--json", "--home", str(home), *(["--add"] if add else [])], PLAN_S)
    if r.returncode:
        raise RuntimeError("plan.py: " + (r.stderr.strip().splitlines() or ["no output"])[-1][:300])
    return json.loads(r.stdout.strip().splitlines()[-1])


def git(*a, timeout=120):
    r = subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"}, **X.QUIET)
    if r.returncode:
        raise RuntimeError(f"git {a[0]}: " + (r.stderr.strip().splitlines() or ["failed"])[-1][:200])
    return r.stdout.strip()


class Source:
    """GitHub main, in the runner's own clone. Only ever moves forward to origin/main; never commits, never pushes."""

    def __init__(self):
        self.mine = ROOT.name == CLONE
        self.began = git("rev-parse", "HEAD") if self.mine else None      # the version this program runs

    def fetch(self):
        if self.mine:
            git("fetch", "-q", "origin", "main")

    def update(self):
        """True when this service's own code changed: then it restarts."""
        if not self.mine:
            return False
        if git("status", "--porcelain", "-uno"):
            raise RuntimeError(f"files in repo/{CLONE} were edited by hand: it stays on its old version")
        git("merge", "-q", "--ff-only", "origin/main")
        return bool(git("diff", "--name-only", self.began, "HEAD", "--", "tools/gpu-night", "tools/render-queue/sensors.py", "tools/live/live.py"))

    def gpu_chat(self):
        """A GPU step a chat opened since the last plan (read from origin/main without touching the files in use)."""
        doc = json.loads(git("show", "origin/main:studio-docs/build/steps.json") if self.mine else (ROOT / "studio-docs/build/steps.json").read_text(encoding="utf-8"))
        return next((s["id"] for s in doc["steps"] if "gpu" in (s.get("uses") or []) and any(r.get("start") and not r.get("end") for r in s.get("runs") or [])), None)


# ------------------------------------------------------------------------------------------------------------------ service
class Service:
    def __init__(self, home, laptop, queue, source, plan=run_plan, clock=time.time):
        self.home, self.base = home, home / "gpu-night"
        self.lap, self.q, self.src, self.plan, self.clock = laptop, queue, source, plan, clock
        old = jread(self.base / "status.json", {}) or {}
        self.bad_at = old.get("bad_at")          # the last moment something was not in order (kept over a restart)
        self.halt = old.get("halt")              # {"until", "why"}: stopped after too many heat pauses
        self.summed = old.get("summed")
        self.r, self.g, self.p = {}, [], old.get("plan")
        self.next_check = self.next_plan = 0
        self.stopping = None                     # {"why", "t", "hard"}
        self.why, self.state, self.restart, self.err, self.chat = "starting", "waiting", False, None, None
        self.fresh, self.began = {}, 0           # done jobs and the moment when the run started
        self.saved = (None, 0)                   # what status.json said last, and when
        self.q.log = self.log
        self.aside = lambda f: threading.Thread(target=f, daemon=True).start()      # work that may take long must not hold up the turns

    # ---- log
    def log(self, what, why=""):
        append(self.base / "log.jsonl", {"t": self.clock(), "what": what, "why": why})
        print(stamp(self.clock()), what, why, flush=True)

    def save(self, c, mode, period, end):
        n = (self.q.state().get("now") or {}) if self.q.running() else None
        key = json.dumps([self.state, self.why, mode, period, self.halt, self.summed, self.err, [x[:2] for x in self.g], n and [n.get("job"), n.get("state")]])
        if key == self.saved[0] and 0 <= self.clock() - self.saved[1] < 15:
            return
        self.saved = (key, self.clock())
        jwrite(self.base / "status.json", {
            "t": self.clock(), "at": stamp(self.clock()), "state": self.state, "why": self.why, "mode": mode, "period": period, "period_end": end, "bad_at": self.bad_at, "halt": self.halt, "summed": self.summed,
            "guards": [list(x) for x in self.g], "health": self.r, "plan": self.p, "error": self.err, "pid": os.getpid(), "clear_s": c["clear_s"],
            "now": {k: n.get(k) for k in ("state", "why", "job", "frame", "total", "temp")} if n is not None else None})

    # ---- one turn
    def step(self):
        c, t = settings(self.base), self.clock()
        mode, (period, end) = mode_of(self.base), window(t, c)
        run = self.q.running()
        if self.chat and t >= self.next_plan:
            self.look_for_chat(c, t)
        if self.halt and t >= self.halt["until"]:
            self.halt = None
        self.morning(t, c, period)
        allowed = mode == "day_night" or mode == "nights" and period == "night"
        # full check: always while it may render, and in the last minutes before the night
        if t >= self.next_check and (run or allowed or mode != "off" and end - t <= c["clear_s"] + 120):
            self.next_check = t + c["check_s"]
            self.check(c, t, period, run)
        no = self.blocked(c, mode, period)
        if run:
            self.supervise(c, t, period, no)
        else:
            if self.stopping or self.state == "rendering":
                self.ended(t)
            self.state = "waiting"
            if no:
                self.why = no
                if not allowed or self.halt:
                    self.state = "off"
            elif self.bad_at is not None and t - self.bad_at < c["clear_s"]:
                self.why = f"all in order; starts after {c['clear_s'] // 60} quiet minutes, {int((c['clear_s'] - t + self.bad_at) // 60) + 1} min left"
            elif self.q.busy_elsewhere():
                self.why = "a chat runs the render queue itself"
            elif t >= self.next_plan and self.r:
                self.begin(c, t, period)
        self.save(c, mode, period, end)

    def blocked(self, c, mode, period):
        """Why it must not render now, or None."""
        self.g = [owner_guard(self.lap.fast()["idle_s"], c, period), *[x for x in self.g if x[0] != "You"]]
        bad = [x for x in self.g if not x[1]]
        if mode == "off":
            return "switched off"
        if mode == "nights" and period == "day":
            return f"switched to nights only; starts at {c['night_from']}:00"
        if self.halt:
            return self.halt["why"]
        if bad:
            return f"{bad[0][0]}: {bad[0][2]}" + (f" (+{len(bad) - 1} more)" if len(bad) > 1 else "")
        return f"a chat uses the GPU ({self.chat})" if self.chat else None

    def look_for_chat(self, c, t):
        """Did a chat open or close a GPU step? Beside the turns: a slow network must not delay a stop."""
        self.next_plan = t + c["replan_s"]

        def ask():
            with contextlib.suppress(Exception):
                self.src.fetch()
            with contextlib.suppress(Exception):
                self.chat = self.src.gpu_chat()
        self.aside(ask)

    def check(self, c, t, period, run):
        try:
            self.r = self.lap.full(self.q.pid() if run else None)
        except Exception as e:  # noqa: BLE001 — no reading = not in order
            self.r = {"t": t, "error": f"{type(e).__name__}: {e}"}
        self.g = guards(self.r, c, period, run)
        if any(not x[1] for x in self.g):
            self.bad_at = t
        s = self.q.state().get("now") or {} if run else {}
        append(self.base / "health.jsonl", {"t": t, "gpu": self.r.get("gpu_c"), "cpu": self.r.get("cpu"), "ram": self.r.get("ram_free"), "disk": self.r.get("disk_free"), "mains": self.r.get("mains"),
                                            "job": s.get("job"), "bad": [x[0] for x in self.g if not x[1]]})

    def heat_check(self, c, t, period, end):
        """The third heat pause within the hour ends this window (day or night)."""
        begin = window_start(t, c)
        hot = [h for h in self.q.heat(max(begin, t - c["heat_window_s"]))]
        if len(hot) >= c["heat_stop"] and not self.halt:
            self.halt = {"until": end, "why": f"stopped until {stamp(end, '%H:%M')}: {len(hot)} heat pauses within an hour. Give the laptop more air."}
            self.log("halt", self.halt["why"])
        return bool(self.halt)

    def supervise(self, c, t, period, no):
        self.state = "rendering"
        end = window(t, c)[1]
        if self.heat_check(c, t, period, end):
            no = no or self.halt["why"]
        heat = self.q.state().get("heat")
        if period == "day" and not no and heat and heat["t0"] >= self.began:      # an older one is only the end of the last cool-down
            self.bad_at = t
            no = f"GPU heat: reached the cap of {c['gpu_cap_c']} °C"
        if not no and not self.stopping and t >= self.next_plan:
            self.look_for_chat(c, t)
        if no and not self.stopping:
            self.stopping = {"why": no, "t": t, "hard": False}
            self.log("pause", no)
            self.q.stop()
        elif self.stopping:
            late = t - self.stopping["t"]
            grace = c["grace_day_s"] if period == "day" else c["grace_night_s"]
            if late > grace + 60:
                self.q.kill()
            elif late > grace and not self.stopping["hard"]:
                self.stopping["hard"] = True
                self.q.stop(now=True)
        if self.stopping:
            self.why = "stopping: " + self.stopping["why"]
        else:
            self.why = ""
            with contextlib.suppress(Refuse):
                self.q.tune(c[f"range_{period}_s"], (self.p or {}).get("settled"))

    def ended(self, t):
        done = self.finished()
        new = [j for j in done if done[j] != self.fresh.get(j)]
        if self.stopping:
            self.log("stopped", self.stopping["why"])
        else:
            tail = [x for x in getattr(self.q, "tail", []) if x.strip()]
            self.log("ran", f"{len(new)} job(s) finished" + ("" if new else f"; {tail[-1][:200]}" if tail else ""))
        if new:
            self.queue_docs(new)
        self.next_plan = t if new or self.stopping else t + settings(self.base)["replan_s"]
        self.stopping = None
        with contextlib.suppress(Refuse, OSError):
            self.q.tune(None, None)      # a chat that starts the queue by hand finds its usual piece length

    def finished(self):
        return {i: j.get("finished_t") for i, j in self.q.state().get("jobs", {}).items() if j.get("status") == "done"}

    def begin(self, c, t, period):
        self.next_plan = t + c["replan_s"]
        try:
            old = None
            try:
                self.src.fetch()
                if self.src.update():
                    self.restart = True
                    self.why = "new version from GitHub: starting again"
                    return
            except Exception as e:  # noqa: BLE001 — no internet, or an edited file: go on with what is here
                old = f"works with an older copy of GitHub main ({e})"[:300]
                if old != self.err:
                    self.log("error", old)
            self.p = self.plan(self.home, True)
            self.chat, self.err = self.p.get("gpu_chat"), old
            if self.chat:
                self.why = f"a chat uses the GPU ({self.chat})"
                return
            if not self.p["todo"]:
                self.why = "nothing to render: " + (f"{len(self.p['gate'])} final(s) wait for a review" if self.p["gate"] else "the next shots have to be built by a chat")
                return
            # GitHub and the plan can take minutes: look at everything once more
            c, t = settings(self.base), self.clock()
            period = window(t, c)[0]
            self.check(c, t, period, False)
            no = self.blocked(c, mode_of(self.base), period) or (self.q.busy_elsewhere() and "a chat runs the render queue itself")
            if no:
                self.why, self.next_plan = no, t
                return
            self.q.tune(c[f"range_{period}_s"], self.p["settled"])
            self.fresh, self.began = self.finished(), t
            self.q.start(self.p["ids"])
            self.state, self.why = "rendering", ""
            self.log("start", f"{len(self.p['todo'])} job(s), about {self.p['hours']} h")
        except Exception as e:  # noqa: BLE001 — said on the page; tried again in 10 minutes
            self.err = (str(e) if isinstance(e, X.Hung) else f"{type(e).__name__}: {e}")[:300]
            self.why = "could not start: " + self.err
            self.log("error", self.err)

    # ---- morning summary + docs queue
    def morning(self, t, c, period):
        day = stamp(t, "%Y-%m-%d")
        if period == "day" and self.summed != day:
            self.summed = day
            with contextlib.suppress(OSError):
                summary(self.home, self.q, c, t)
                f = self.base / "health.jsonl"
                if f.exists() and f.stat().st_size > 20_000_000:
                    os.replace(f, f.with_suffix(".old.jsonl"))

    def queue_docs(self, ids):
        """Results a chat should log: collected here, committed by the next chat that holds the lock (RULES I8). One hand-off folder."""
        q = jread(self.base / "docs-queue.json", []) or []
        jobs = self.q.state().get("jobs", {})
        for i in ids:
            j = jobs[i]
            q = [x for x in q if x["id"] != i] + [{"id": i, "episode": j["episode"], "cut": j["cut"], "shot": j["shot"], "kind": j["kind"], "look": (j.get("look_key") or "")[:8], "finished": j.get("finished"), "wall_s": j.get("wall_s")}]
        jwrite(self.base / "docs-queue.json", q)
        write_handoff(self.home, q)


def write_handoff(home, q):
    d = home / "handoff" / "gpu-night"
    by = collections.OrderedDict()
    for x in q:
        by.setdefault((x["episode"], x["cut"], x["kind"]), []).append(x)
    rows = "\n".join(f"- {ep} {cut} {kind}: " + ", ".join(f"{x['shot']} (look {x['look']})" for x in v) + f" · {sum(x['wall_s'] or 0 for x in v) / 60:.0f} min" for (ep, cut, kind), v in by.items())
    d.mkdir(parents=True, exist_ok=True)
    L.write_atomic(d / "README.md", f"# GPU runner results — {len(q)} job(s), not logged yet\n*(Written by tools/gpu-night/night.py; frames: `renders\\queue\\<episode>\\`. Finished stills need G-Art and G-Sci before their finals start.)*\n\n{rows}\n\n"
                   "## Paste into the next lock-lane chat\n> Log the GPU runner's results from handoff\\gpu-night\\README.md: one line per episode in the build log and in its V or R row of steps.json. "
                   "Then run `python tools/gpu-night/night.py --docs-done`.\n")


def docs_done(home):
    jwrite(home / "gpu-night" / "docs-queue.json", [])
    p = home / "handoff" / "gpu-night" / "README.md"
    if p.exists():
        L.write_atomic(p, f"Committed {stamp()}\n\nThe GPU runner writes its next results here.\n")


def sum_up(home, q, c, t):
    """Facts of the last 24 hours, for the panel and the summary."""
    since = t - 86400
    log, hl = lines(home / "gpu-night/log.jsonl", since), lines(home / "gpu-night/health.jsonl", since)
    jobs = q.state().get("jobs", {})
    done = [j for j in jobs.values() if j.get("status") == "done" and (j.get("finished_t") or 0) >= since]
    span = [e for e in lines(home / "render-queue/events.jsonl", since, "t1") if e.get("kind") == "render"]
    why = collections.Counter(x["why"].split(":")[0] for x in log if x["what"] == "pause")
    num = lambda k: [x[k] for x in hl if x.get(k) is not None]      # noqa: E731
    return {"at": stamp(t), "hours": round(sum(e["t1"] - max(since, e["t0"]) for e in span) / 3600, 1), "done": [{k: j.get(k) for k in ("id", "episode", "cut", "shot", "kind")} | {"look": (j.get("look_key") or "")[:8]} for j in done],
            "pauses": [{"at": stamp(x["t"], "%d %b %H:%M"), "why": x["why"]} for x in log if x["what"] in ("pause", "halt")][-20:], "why": dict(why.most_common()), "heat": len(q.heat(since)),
            "gpu_max": max(num("gpu"), default=None), "ram_min": min(num("ram"), default=None), "disk": (num("disk") or [None])[-1], "checks": len(hl),
            "cpu_min": min((x["cpu"]["limit"] for x in hl if x.get("cpu")), default=None), "errors": [x["why"] for x in log if x["what"] == "error"][-3:]}


def summary(home, q, c, t):
    s = sum_up(home, q, c, t)
    p = (jread(home / "gpu-night/status.json", {}) or {}).get("plan") or {}
    kinds = collections.Counter(f"{j['episode']} {j['kind']}" for j in s["done"])
    out = [f"# GPU, last 24 hours — {stamp(t, '%d %b %Y, %H:%M')}", "", f"- Rendered **{s['hours']} h**, finished **{len(s['done'])}** shot job(s)" + (": " + ", ".join(f"{n} × {k}" for k, n in kinds.items()) if kinds else ""),
           f"- Pauses: {', '.join(f'{n} × {k}' for k, n in s['why'].items()) or 'none'} · heat pauses {s['heat']}",
           f"- Health: GPU up to {s['gpu_max']} °C · processor never under {s['cpu_min']} % of its speed · least free memory {s['ram_min']} GB · disk {s['disk']} GB free" if s["checks"] else "- Health: not measured (switched off)"]
    if p.get("gate"):
        out.append(f"- **Needs a review:** {len(p['gate'])} final(s) wait for G-Art and G-Sci on their stills")
    out.append(f"- Next: {len(p.get('todo', []))} job(s), about {p.get('hours', 0)} h" + (f" · {len(p['needs_chat'])} step(s) need a chat to build their shots: {', '.join(x['step'] for x in p['needs_chat'])}" if p.get("needs_chat") else ""))
    out += [f"- Error: {e}" for e in s["errors"]]
    f = home / "gpu-night" / f"summary-{stamp(t, '%Y-%m-%d')}.md"
    f.parent.mkdir(parents=True, exist_ok=True)
    L.write_atomic(f, "\n".join(out) + "\n")
    jwrite(home / "gpu-night" / "summary.json", {**s, "lines": [re.sub(r"\*\*|^- ", "", x) for x in out[2:]]})
    return f


# ------------------------------------------------------------------------------------------------------------------- switch
def host_of(v):
    v = re.sub(r"^https?://", "", (v or "").lower())
    return v[:v.index("]") + 1] if v.startswith("[") and "]" in v else v.split("/")[0].rsplit(":", 1)[0]


def may_switch(host, origin):
    """Only the status page may use the switch: this laptop or the owner's own Tailscale devices, and a page of that same host.
    So no web site the owner visits can press it (a browser always sends Origin with a POST)."""
    h = host_of(host)
    return bool(h) and (h in ("localhost", "127.0.0.1") or h.endswith(".ts.net")) and re.fullmatch(r"https?://[^/]+:8802", (origin or "").lower()) is not None and host_of(origin) == h


def handler(base):
    class Switch(http.server.BaseHTTPRequestHandler):
        timeout = 10

        def answer(self, code, text):
            b = text.encode("utf-8")
            self.send_response(code)
            if may_switch(self.headers.get("Host"), self.headers.get("Origin")):
                self.send_header("Access-Control-Allow-Origin", self.headers["Origin"])
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def do_POST(self):
            try:
                n = int(self.headers.get("Content-Length") or 0)
                m = self.rfile.read(min(max(n, 0), 50)).decode("utf-8", "replace").strip()      # read first: an unread body cuts the answer off
                if not may_switch(self.headers.get("Host"), self.headers.get("Origin")):
                    return self.answer(403, "only from the status page")
                set_mode(base, m, "status page")
                self.answer(200, m)
            except (Refuse, ValueError) as e:
                self.answer(400, str(e))

        def do_GET(self):
            self.answer(404, "the switch is on the status page")

        def log_message(self, *a):
            dbg("switch", *a)
    return Switch


def serve(home, laptop=None):
    base = home / "gpu-night"
    base.mkdir(parents=True, exist_ok=True)
    X_lock = X.lock(base)
    if not X_lock:
        print("another GPU runner is already on")
        return 0
    s = Service(home, laptop or H.Laptop(home), Queue(home), Source())
    with contextlib.suppress(Refuse, OSError):
        s.q.tune(None, None)
    http.server.ThreadingHTTPServer.allow_reuse_address = False
    try:
        web = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), handler(base))
        threading.Thread(target=web.serve_forever, daemon=True).start()
    except OSError as e:
        s.log("error", f"the switch on the page does not work: port {PORT} is taken ({e})")
    s.log("service", "on")
    host = H.parent()      # Stop-ScheduledTask ends the window host of this program, not the program: it ends itself then
    try:
        while not s.restart and host():
            t = time.time()
            try:
                s.step()
            except Exception as e:  # noqa: BLE001 — the service must live; when in doubt it does not render
                s.log("error", f"{type(e).__name__}: {e}"[:300])
                with contextlib.suppress(Exception):
                    if s.q.running() and not s.stopping:
                        s.stopping = {"why": "an error in the runner", "t": t, "hard": False}
                        s.q.stop()
                time.sleep(30)
            time.sleep(SETTINGS["tick_s"])
    finally:
        if s.q.running():
            s.q.stop(now=True)
            with contextlib.suppress(Exception):
                s.q.p.wait(30)
        s.log("service", "off" if not s.restart else "restarts with new code")
        X_lock.close()
    return 0      # after a restart for new code the task's 10-minute trigger starts it again


# ------------------------------------------------------------------------------------------------------------------ install
def install(home, dry):
    """The runner's own clone of main + the Windows task: at sign-in, and again every 10 minutes (a second one ends at once), so it comes back after a crash."""
    clone = home / "repo" / CLONE
    url = git("remote", "get-url", "origin")
    script = clone / "tools/gpu-night/night.py"
    ps = f"""
$a = New-ScheduledTaskAction -Execute 'C:\\Windows\\System32\\conhost.exe' -Argument '--headless "{PY}" -X utf8 "{script}" --serve' -WorkingDirectory '{home}'
$u = "$env:USERDOMAIN\\$env:USERNAME"
$r = New-ScheduledTaskTrigger -Once -At (Get-Date).Date -RepetitionInterval (New-TimeSpan -Minutes 10)
$s = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew -ExecutionTimeLimit ([TimeSpan]::Zero)
$p = New-ScheduledTaskPrincipal -UserId $u -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName '{TASK}' -Description 'Renders day and night within the health limits. Switch: status page, GPU lane. Owner doc: tools/gpu-night/README.md' -Action $a -Trigger @((New-ScheduledTaskTrigger -AtLogOn -User $u), $r) -Settings $s -Principal $p -Force | Out-Null
"""
    print(("DRY " if dry else "") + f"clone {url} → {clone}" + (" (already there)" if clone.exists() else ""))
    print(("DRY " if dry else "") + f"task “{TASK}”: {script} --serve")
    if dry:
        dbg(ps)
        return 0
    if not clone.exists():
        subprocess.run(["git", "clone", "-q", url, str(clone)], check=True)
        subprocess.run(["git", "-C", str(clone), "remote", "set-url", "--push", "origin", "no-push-from-the-gpu-runner"], check=True)
    else:
        subprocess.run(["git", "-C", str(clone), "fetch", "-q", "origin", "main"], check=True)
        subprocess.run(["git", "-C", str(clone), "merge", "-q", "--ff-only", "origin/main"], check=True)
    if not script.exists():
        raise Refuse(f"{script} is not on main yet: push first")
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True)
    if r.returncode or r.stderr.strip():
        raise Refuse("the task was not registered: " + r.stderr.strip()[:300])
    return 0


def status(home):
    s = jread(home / "gpu-night/status.json")
    mode = mode_of(home / "gpu-night")
    if not s:
        return f"GPU runner: never started · switch: {MODES[mode]}"
    old = time.time() - s["t"] > 180
    out = [f"GPU runner: {'NOT RUNNING since ' + s['at'] if old else s['state']}" + (f" · {s['why']}" if s["why"] and not old else "") + f" · switch: {MODES[mode]}"]
    if s.get("now") and not old:
        out.append(f"  now      {s['now'].get('job')} · frame {s['now'].get('frame')} of {s['now'].get('total')}")
    out += [f"  {'ok ' if ok else 'NO '}      {n}: {w}" for n, ok, w in s.get("guards", [])]
    p = s.get("plan")
    if p:
        out.append(f"  to do    {len(p['todo'])} job(s), about {p['hours']} h · {len(p['gate'])} final(s) wait for a review · {len(p['needs_chat'])} step(s) need a chat")
    return "\n".join(out)


def main(argv=None):
    global DEBUG
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    for f in ("serve", "status", "once", "summary", "docs-done", "install", "selftest"):
        g.add_argument("--" + f, action="store_true")
    g.add_argument("--mode", choices=MODES)
    for f in ("debug", "dry-run"):
        ap.add_argument("--" + f, action="store_true")
    ap.add_argument("--home")
    ap.add_argument("--health", help=argparse.SUPPRESS)      # tests: a JSON file instead of the laptop
    a = ap.parse_args(argv)
    DEBUG = a.debug
    if a.selftest:
        import night_selftest      # not `selftest`: the render queue has a file of that name
        return night_selftest.main()
    try:
        home = find_home(a.home)
        base = home / "gpu-night"
        if a.mode:
            print(f"switch: {MODES[a.mode]}" + (" (dry run)" if a.dry_run else ""))
            return 0 if a.dry_run else set_mode(base, a.mode, "command") or 0
        if a.status:
            print(status(home))
        elif a.once:
            c, (period, _) = settings(base), window(time.time(), settings(base))
            r = (H.Fake(a.health) if a.health else H.Laptop(home)).full()
            dbg(json.dumps(r))
            for n, ok, w in [owner_guard(r["idle_s"], c, period), *guards(r, c, period, False)]:
                print(f"{'ok ' if ok else 'NO '} {n}: {w}")
        elif a.summary:
            print(summary(home, Queue(home), settings(base), time.time()) if not a.dry_run else json.dumps(sum_up(home, Queue(home), settings(base), time.time()), indent=1, ensure_ascii=False))
        elif a.docs_done:
            if not a.dry_run:
                docs_done(home)
            print("docs queue emptied" + (" (dry run)" if a.dry_run else ""))
        elif a.install:
            return install(home, a.dry_run)
        else:
            return serve(home, H.Fake(a.health) if a.health else None)
        return 0
    except Refuse as e:
        print(f"[gpu-night] REFUSED: {e}")
        return 2


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError):
            _s.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
