"""Tests of the GPU runner with a stand-in queue, laptop and clock: no GPU, no Blender, no Windows task (also in CI). Run: night.py --selftest"""
import copy, http.client, json, os, sys, tempfile, threading, time
from pathlib import Path

import health as H
import night as N
import plan as P

OK = {"gpu_c": 50, "cpu": {"limit": 100, "load": 10}, "ram_total": 16.0, "ram_free": 9.0, "disk_free": 400, "mains": True, "checks": [], "blender": [], "idle_s": 9999}
DAY, NIGHT = time.mktime((2026, 12, 28, 12, 0, 0, 0, 0, -1)), time.mktime((2026, 12, 28, 23, 0, 0, 0, 0, -1))


class Laptop:
    def __init__(self):
        self.v = dict(OK)

    def full(self, own=None):
        return dict(self.v)

    def fast(self):
        return {"idle_s": self.v["idle_s"]}


class Queue:
    """Stops 10 s after it is asked to, unless `stuck`."""

    def __init__(self, clock):
        self.clock, self.on, self.asked, self.calls, self.jobs, self.h, self.hs, self.stuck, self.other, self.tail = clock, False, None, [], {}, None, [], False, False, []

    def start(self, ids):
        self.on, self.asked = True, None
        self.calls.append("start")

    def running(self):
        if self.on and self.asked and not self.stuck and self.clock() - self.asked >= 10:
            self.on = False
        return self.on

    def pid(self):
        return 1

    def busy_elsewhere(self):
        return self.other

    def stop(self, now=False):
        self.calls.append("now" if now else "stop")
        self.asked = self.asked or self.clock()

    def kill(self):
        self.calls.append("kill")
        self.on = False

    def state(self):
        return {"jobs": self.jobs, "heat": self.h, "now": {"job": "J1", "frame": 1, "total": 9}}

    def heat(self, since):
        return [x for x in self.hs if x >= since]

    def tune(self, range_s, settled):
        self.calls.append(("tune", range_s)) if ("tune", range_s) != (self.calls or [0])[-1] else None


class Source:
    chat, new = None, False

    def fetch(self):
        pass

    def update(self):
        return self.new

    def gpu_chat(self):
        return self.chat


PLAN = {"gpu_chat": None, "todo": ["J1"], "ids": ["J1", "J2"], "settled": ["S1E01"], "gate": [], "needs_chat": [], "hours": 1}


class World:
    def __init__(self, home, t):
        self.t, self.lap, self.src, self.p = t, Laptop(), Source(), copy.deepcopy(PLAN)
        self.q = Queue(lambda: self.t)
        self.home = Path(home)
        self.s = self.new()

    def new(self):
        s = N.Service(self.home, self.lap, self.q, self.src, lambda h, add: self.p, lambda: self.t)
        s.aside = lambda f: f()
        return s

    def go(self, secs, step=2):
        end = self.t + secs
        while self.t < end:
            self.t += step
            self.s.step()
        return self.q.running()


def main():
    ok = True

    def chk(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("ok  " if cond else "BAD ") + name, flush=True)

    def world(t=DAY):
        return World(tempfile.mkdtemp(prefix="gpu-night-"), t)
    N.print = lambda *a, **k: None      # the log lines of the stand-in runs
    # ---- the guards, one by one: each stops a running queue, and it starts again only after 10 quiet minutes
    w = world()
    chk("day, all in order: starts by itself (Day + night is the default)", w.go(4) and N.mode_of(w.s.base) == "day_night")
    chk("by day in pieces of 60 s", ("tune", 60) in w.q.calls)
    for name, bad in (("on battery", {"mains": False}), ("GPU at the cap", {"gpu_c": 82}), ("processor held back by heat", {"cpu": {"limit": 80, "load": 50}}), ("5.9 GB free", {"ram_free": 5.9}),
                      ("under 25 % free of 32 GB", {"ram_total": 32.0, "ram_free": 7.0}), ("19 GB disk", {"disk_free": 19}), ("a layout check runs", {"checks": ["check.py"]}), ("another Blender", {"blender": ["Blender 5"]}),
                      ("temperature not readable", {"gpu_c": None}), ("processor not readable", {"cpu": None}), ("processes not readable", {"checks": None, "blender": None}), ("power not readable", {"mains": None})):
        w = world()
        w.go(4)
        w.lap.v.update(bad)
        off = not w.go(75)
        w.lap.v = dict(OK)
        still = not w.go(580)
        back = w.go(100)
        chk(f"{name}: stops within 75 s, 10 min quiet, then goes on", off and still and back)
    w = world()
    w.go(4)
    w.lap.v["idle_s"] = 1
    chk("owner touches the laptop: asked to stop in the next turn (2 s)", w.go(2) and w.q.calls[-1] == "stop" or "stop" in w.q.calls)
    w.go(20)
    chk("… and is off; not again before 15 quiet minutes", not w.q.running() and not w.go(600))
    w.lap.v["idle_s"] = 900
    chk("… then goes on", w.go(700))
    w = world()
    w.go(4)
    w.q.stuck, w.lap.v["idle_s"] = True, 1
    w.go(24)
    now = "now" in w.q.calls
    w.go(70)
    chk("a piece that does not end: stopped at once after 20 s, ended by force a minute later", now and "kill" in w.q.calls)
    w = world()
    w.lap.v["ram_free"] = 7.0
    chk("7 GB free is enough to go on, not to start (Blender needs some itself)", not w.go(20) and all(g[1] for g in N.guards({**OK, "ram_free": 7.0}, N.SETTINGS, "day", True)))
    # ---- night
    w = world(NIGHT)
    w.lap.v["idle_s"] = 0
    chk("night: renders also while the owner uses the laptop, in pieces of 120 s", w.go(4) and ("tune", 120) in w.q.calls)
    w.q.h = {"t0": w.t + 1}
    chk("night: one heat pause is left to the queue", w.go(100))
    t = w.t
    w.q.hs = [t, t + 1]
    two = w.go(100)
    w.q.hs.append(w.t)
    w.go(20)
    chk("third heat pause within an hour: off until the window ends", two and not w.q.running() and w.s.halt and not w.go(3600, 60))
    w.s = w.new()
    chk("… also after a restart of the service", not w.go(600, 60))
    w.lap.v["idle_s"] = 9999
    w.t = time.mktime((2026, 12, 29, 7, 0, 0, 0, 0, -1))
    chk("… and on again in the next window; the night's pauses don't count there", w.go(700))
    w = world()
    w.go(4)
    w.q.h = {"t0": w.t}
    chk("day: a heat pause stops the queue", not w.go(20) and any("GPU heat" in x["why"] for x in N.lines(w.s.base / "log.jsonl")))
    chk("day: the old heat pause does not stop the next run at once", w.go(700) and w.go(60))
    c = N.SETTINGS
    chk("windows: 21:59 day, 22:00 and 06:59 night, 07:00 day", [N.window(time.mktime((2026, 12, 31, h, m, 0, 0, 0, -1)), c)[0] for h, m in ((21, 59), (22, 0), (6, 59), (7, 0))] == ["day", "night", "night", "day"])
    e = N.window(time.mktime((2026, 12, 31, 23, 0, 0, 0, 0, -1)), c)[1]
    chk("the night of 31 Dec ends 1 Jan 07:00 and began at 22:00", time.localtime(e)[:4] == (2027, 1, 1, 7) and time.localtime(N.window_start(e - 60, c))[:4] == (2026, 12, 31, 22))
    late = {**c, "night_from": 1, "night_to": 7}
    chk("a night from 01:00 to 07:00: 15:00 and 00:30 are day, 03:00 is night", [(N.window(x, late)[0], time.localtime(N.window(x, late)[1])[2:4], time.localtime(N.window_start(x, late))[2:4]) for x in (time.mktime((2026, 12, 28, h, 30, 0, 0, 0, -1)) for h in (15, 0, 3))]
        == [("day", (29, 1), (28, 7)), ("day", (28, 1), (27, 7)), ("night", (28, 7), (28, 1))])
    # ---- the switch
    w = world()
    w.go(4)
    N.set_mode(w.s.base, "off", "test")
    chk("switch off: stops a running queue", not w.go(20) and not w.go(1200, 10) and w.s.why == "switched off")
    N.set_mode(w.s.base, "nights", "test")
    d = w.go(700, 10)
    w.t = NIGHT
    chk("nights only: nothing by day, renders at night", not d and w.go(20))
    w.t = time.mktime((2026, 12, 29, 6, 59, 50, 0, 0, -1))
    w.go(4)
    chk("nights only: ends at 07:00", w.q.running() and not w.go(60))
    chk("a broken switch file means the default", (w.s.base / "mode.json").write_text("{") and N.mode_of(w.s.base) == "day_night")
    N.set_mode(w.s.base, "off", "test")
    web = N.http.server.ThreadingHTTPServer(("127.0.0.1", 0), N.handler(w.s.base))
    threading.Thread(target=web.serve_forever, daemon=True).start()

    def post(body, origin, host="localhost:8803"):
        k = http.client.HTTPConnection("127.0.0.1", web.server_port, timeout=5)
        k.request("POST", "/mode", body, {"Host": host, **({"Origin": origin} if origin else {})})
        return k.getresponse().status
    page = "http://localhost:8802"
    chk("switch: a web site, a page without Origin, another port and a foreign host are refused",
        [post("nights", o, h) for o, h in (("https://evil.example", "localhost:8803"), (None, "localhost:8803"), ("http://localhost:9000", "localhost:8803"), ("http://evil.example:8802", "evil.example:8803"), ("null", "localhost:8803"))] == [403] * 5 and N.mode_of(w.s.base) == "off")
    chk("switch: the status page may, on the laptop and over Tailscale", post("nights", page) == 200 and N.mode_of(w.s.base) == "nights" and post("off", "https://x.ts.net:8802", "x.ts.net:8802") == 200)
    chk("switch: an unknown word is refused", post("turbo", page) == 400 and N.mode_of(w.s.base) == "off")
    web.shutdown()
    web.server_close()
    # ---- never with another GPU job
    w = world()
    w.p["gpu_chat"] = "S1E05V"
    chk("a chat has a GPU step open: does not start", not w.go(1300, 10) and "S1E05V" in w.s.why)
    w = world()
    w.go(4)
    w.src.chat = "S1E05V"
    chk("a chat opens a GPU step during a run: stops within 10 min", not w.go(640))
    w.src.chat = None
    chk("… and goes on by itself after the chat has ended", w.go(1300, 10))
    w = world()
    w.src.chat = w.p["gpu_chat"] = "S1E05V"
    w.go(20)
    w.src.chat = w.p["gpu_chat"] = None
    chk("a chat's step was open at the start and ends: the runner starts", w.go(1300, 10))
    for name, during in (("the owner switches it off", lambda w: N.set_mode(w.s.base, "off", "test")), ("the owner is back", lambda w: w.lap.v.update(idle_s=1)), ("the power is pulled", lambda w: w.lap.v.update(mains=False)),
                         ("a chat starts the queue", lambda w: setattr(w.q, "other", True))):
        w = world()
        w.s.plan = lambda h, add, w=w, f=during: (f(w), w.p)[1]
        chk(f"while the plan is worked out {name}: does not start", not w.go(20) and "start" not in w.q.calls)
    w = world()
    w.src.fetch = lambda: 1 / 0
    chk("no internet: renders with the copy it has, and says so", w.go(20) and "older copy" in w.s.err)
    w = world()
    w.s.aside = lambda f: None      # a fetch that never ends
    w.go(700)
    w.lap.v["idle_s"] = 1
    chk("a slow network does not delay a stop", not w.go(20))
    w = world()
    w.q.other = True
    chk("a chat runs the queue itself: does not start", not w.go(20) and "render queue" in w.s.why)
    w = world()
    w.src.new = True
    w.go(4)
    chk("new runner code on main: starts again, renders nothing with the old", w.s.restart and "start" not in w.q.calls)
    w = world()
    w.p["todo"] = []
    chk("nothing to render: says so, looks again after 10 min", not w.go(20) and "nothing to render" in w.s.why)
    w.p["todo"] = ["J1"]
    chk("… new work is found by itself", w.go(620))
    w.s.plan = lambda h, add: 1 / 0
    w.q.on = False
    w.go(1300, 10)
    chk("a plan that fails is an error on the page, not the end", "ZeroDivisionError" in (w.s.err or ""))
    # ---- a helper that hangs: cut off with all it started, logged by name, the runner carries on, the render stays
    d = Path(tempfile.mkdtemp(prefix="gpu-night-hang-"))
    beat = f"import time\nwhile True:\n open({str(d / 'beat')!r},'a').write('x'); time.sleep(.05)"
    hang = f"import subprocess,sys,time\nsubprocess.Popen([sys.executable,'-c',{beat!r}])\ntime.sleep(600)"
    size = lambda: (d / "beat").stat().st_size if (d / "beat").exists() else 0      # noqa: E731

    def ended():
        """The child's child wrote its beat, and does not any more."""
        a = size()
        time.sleep(0.6)
        return a > 0 and size() == a
    (d / "plan.py").write_text(hang)
    old = N.HERE, N.PLAN_S
    N.HERE, N.PLAN_S = d, 12
    try:
        w = world()
        w.s.plan = N.run_plan
        t0 = time.time()
        w.go(2)
        x = [r["why"] for r in N.lines(w.s.base / "log.jsonl") if r["what"] == "error"]
        chk("a planner that hangs: cut off at its limit with everything it started, one plain log line that names it", time.time() - t0 < 45 and ended() and x == ["plan.py --add did not end within 12 s and was cut off"])
        w.s.plan = lambda h, add: w.p
        chk("… the runner carries on: says it on the page, and starts at the next plan", "plan.py" in w.s.why and w.go(620) and not w.s.err)
    finally:
        N.HERE, N.PLAN_S = old
    r = N.X.helper("x", [sys.executable, "-c", "import sys; print('out'); print('err', file=sys.stderr); sys.exit(3)"], 60)
    chk("a helper that ends in time gives its output and its exit code", (r.stdout.strip(), r.stderr.strip(), r.returncode) == ("out", "err", 3))
    if os.name == "nt":
        real, N.X._job_object = N.X._job_object, lambda: None
        try:
            N.X.helper("x", [sys.executable, "-c", "import time; time.sleep(600)"], 1)
            said = ""
        except N.X.Hung as e:
            said = str(e)
        finally:
            N.X._job_object = real
        chk("a hung helper that could not be tied: ended too, and the line says that its children may still run", "could not be tied" in said)
    if os.name == "nt":      # the runner's task has a low priority; its readings must not inherit it
        cls = "import ctypes; k = ctypes.WinDLL('kernel32'); k.GetCurrentProcess.restype = ctypes.c_void_p; k.GetPriorityClass.argtypes = [ctypes.c_void_p]; print(k.GetPriorityClass(k.GetCurrentProcess()))"
        code = f"import sys, subprocess; sys.path.insert(0, {str(P.ROOT / 'tools/render-queue')!r}); import sensors as X; c = [sys.executable, '-c', {cls!r}]; print(subprocess.run(c, capture_output=True, text=True).stdout.strip(), X.out_of(c).strip(), X.helper('x', c, 60).stdout.strip())"
        r = N.subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, creationflags=N.subprocess.CREATE_NO_WINDOW | N.subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        chk("from a below-normal parent: an ordinary child stays below normal, a reading and a helper run at normal priority", r.stdout.split() == ["16384", "32", "32"])
    else:
        print("skip  priority of the readings: Windows only", flush=True)
    q, said, ran = N.Queue(d), [], []
    q.log, q.cmd = lambda *a: said.append(a), lambda *a: ran.append(a)
    st = P.Q.Store(d)
    q.stop()
    a = st.flag("stop"), st.flag("now")
    q.stop(now=True)
    chk("a stop starts no program that could hang: it writes the queue's own flags", a == (True, False) and st.flag("now") and not said and not ran)
    q.base = d / "file"
    q.base.write_text("")
    q.stop()
    chk("a stop flag that can't be written is one line in the log, not an error", len(said) == 1 and "could not be written" in said[0][1])
    # ---- results, summary, docs queue
    w = world()
    w.go(4)
    w.q.jobs = {"J1": {"id": "J1", "episode": "S1E08", "cut": "general", "shot": "S02", "kind": "draft", "status": "done", "finished_t": w.t, "look_key": "ab" * 32, "wall_s": 60}}
    w.q.on = False
    w.go(2)
    h = (w.home / "handoff/gpu-night/README.md").read_text(encoding="utf-8")
    chk("a finished shot is queued as a docs note for a chat", "S1E08 general draft: S02 (look abababab)" in h and "## Paste" in h and not h.startswith("# S1E08"))
    N.docs_done(w.home)
    chk("docs done: emptied, marked Committed", N.jread(w.s.base / "docs-queue.json") == [] and (w.home / "handoff/gpu-night/README.md").read_text(encoding="utf-8").startswith("Committed"))
    w.lap.v["mains"] = False
    w.go(100)
    x = N.sum_up(w.home, w.q, c, w.t)
    f = N.summary(w.home, w.q, c, w.t).read_text(encoding="utf-8")
    chk("summary: finished shots, pauses with their reason, health", len(x["done"]) == 1 and x["why"] == {"Power": 1} and "1 × S1E08 draft" in f and "GPU up to 50 °C" in f)
    w = world(time.mktime((2026, 12, 29, 6, 59, 0, 0, 0, -1)))
    w.go(2)
    a = list(w.s.base.glob("summary-*.md"))
    w.go(80)
    chk("the summary is written once, at 07:00", not a and len(list(w.s.base.glob("summary-2026-12-29.md"))) == 1)
    # ---- the queue's settings file
    q = object.__new__(N.Queue)
    q.base = w.home / "render-queue"
    q.base.mkdir()
    (q.base / "settings.json").write_text('{"cool_min_s": 120, "settled": ["S0E01"]}')
    q.home = w.home
    q.tune(60, ["S1E01", "S1E03"])
    a = N.jread(q.base / "settings.json")
    import rq
    fits = rq.settings(q.base, False)["min_free_gb"] == 20
    q.tune(None, None)
    b = N.jread(q.base / "settings.json")
    chk("queue settings: other keys stay, finished episodes locked, short pieces only while it runs", a == {"cool_min_s": 120, "settled": ["S0E01", "S1E01", "S1E03"], "min_free_gb": 20, "range_s": 60} and b == {"cool_min_s": 120, "settled": a["settled"]})
    chk("the render queue accepts that file", fits)
    (q.base / "settings.json").write_text('{"range_s": 300, "min_free_gb": 50}')
    q.tune(60, [])
    q.tune(120, [])
    a = N.jread(q.base / "settings.json")
    q.tune(None, None)
    chk("queue settings a chat made come back after the run; its larger disk limit counts", a == {"range_s": 120, "min_free_gb": 50} and N.jread(q.base / "settings.json") == {"range_s": 300, "min_free_gb": 50})
    (q.base / "settings.json").write_text('{"range_s": 300,')
    try:
        q.tune(60, [])
        chk("a damaged settings file of the queue is left alone", False)
    except N.Refuse:
        chk("a damaged settings file of the queue is left alone", (q.base / "settings.json").read_text() == '{"range_s": 300,')
    g = N.guards({**OK, "mains": False, "gpu_c": None, "cpu": None}, N.SETTINGS, "day", False)
    chk("on battery: GPU and processor are not asked, Power is the only reason", [x[0] for x in g if not x[1]] == ["Power"])
    chk("the program that started this one is alive", H.parent()())
    # ---- processes
    me, pr = 10, [(10, 1, "python.exe", "night.py"), (11, 10, "python.exe", "rq.py"), (12, 11, "blender.exe", ""), (20, 1, "blender.exe", ""), (30, 1, "python.exe", r"python tools\layout-check\check.py --jobs 1"),
              (31, 1, "python3.12.exe", "python x/card_drills.py"), (32, 1, "chrome.exe", "chrome --headless --x"), (33, 1, "chrome.exe", "chrome --type=renderer"), (35, 32, "chrome.exe", "chrome --headless --type=gpu-process"), (36, 1, "chrome-headless-shell.exe", ""), (34, 1, "node.exe", "grep layout-check/check.py"),
              (37, 1, "python.exe", "python -u tools/layout-check/check.py --shard 3 --out x"), (38, 1, "python.exe", "python ci_local.py light browser"), (39, 1, "python.exe", "python tools/gpu-night/panel.py --page-check")]
    ch, bl = H.judge_processes(pr, H.family(pr, me))
    chk("processes: our own Blender is ours; a full layout check, a full local run and another Blender are found; single-page browser tests and Chrome are not", bl == ["Blender 20"] and ch == ["check.py", "ci_local.py"])
    full = lambda name, cmd: bool(H.judge_processes([(5, 1, name, cmd)], set())[0])      # noqa: E731
    yes = [("python.exe", x) for x in (r'"C:\Py\python.exe" -u E:\repo\x\tools\layout-check\check.py --shard 1 --out o', "python tools/live/live.py NAME -- python -u tools/layout-check/check.py", "python check.py --shard 2", "python layout-check.py", "python x/ci-local.py")] + [("bash.exe", "bash ci_local.sh"), ("sh.exe", "sh /tmp/ci-local2.sh all")]
    no = [("python.exe", x) for x in ("python tools/layout-check/check.py --selftest", "python tools/layout-check/check.py --only progress", "python tools/layout-check/check.py --dry-run --shard 1", "python tools/layout-check/shards.py --merge x", "python tools/tracker/check.py", "python tools/live/live.py --serve --port 8799", "python x/card_drills.py")] + [("bash.exe", "bash -c 'grep x tools/layout-check/check.py'"), ("Code.exe", "code ci_local.py")]
    chk("a full check is seen in the usual ways to start it; a part of it, a page test and other tools are not", [x for x in yes if not full(*x)] == [] and [x for x in no if full(*x)] == [])
    # ---- the ready list
    row = lambda i, status="planned", needs=(), **k: {"id": i, "status": status, "needs": list(needs), "uses": ["gpu"], "title": i, **k}      # noqa: E731
    doc = {"queue": ["S1E05V", "S1E02V"], "steps": [row("S1E02V"), row("S1E05V", needs=["C1"]), row("C1", "owner check", uses=[]), row("S1E05R", needs=["S1E05V"]), row("S1E03R", "done"), row("LD1"),
           row("S1E07V", inputs=[{"id": "q", "status": "open", "blocks": True}]), row("S1E08V", inputs=[{"id": "q", "status": "open", "blocks": False}])]}
    r, chat, wait = P.split_steps(doc, {"S1E05", "S1E08"})
    chk("ready list: in plan order; built and waiting for the owner's check counts as met", [x["step"] for x in r] == ["S1E05V", "S1E08V"])
    chk("ready list: no render.json = needs a chat; open need or blocking question = waits", [x["step"] for x in chat] == ["S1E02V"] and {x["step"] for x in wait} == {"S1E05R", "S1E07V"})
    chk("finished episodes are locked", {"S1E01", "S1E03"} <= set(P.published(doc)) and "S1E05" not in P.published(doc))
    d2 = {"steps": [row("S1E05R", "owner check"), row("S1E05V", "owner check"), row("S1E05M", needs=["S1E05R"]), row("S1E08R", "owner check"), row("S1E08M", "owner check")]}
    chk("shipped steps (owner check) don't render again; the Lesson of a shipped episode does", [x["step"] for x in P.split_steps(d2, {"S1E05", "S1E08"})[0]] == ["S1E05M"])
    doc["steps"][0]["runs"] = [{"start": "x"}]
    chk("an open GPU run is seen", P.gpu_chat(doc) == "S1E02V" and P.gpu_chat({"steps": [row("A", runs=[{"start": "x", "end": "y"}])]}) is None)
    chk("job kinds: scenes = drafts, with a final voice also gate stills; render = stills and finals, only with the voice",
        [[j["kind"] + ("*" if j.get("preview") else "") for j in P.wanted(*a)] for a in (("V", None), ("V", "t"), ("R", None), ("R", "t"))] == [["draft"], ["draft", "still"], [], ["still", "final"]])
    # ---- the real shots of this repo with a pinned plan (never the live steps: a chat that opens or closes one must not turn this red), an empty queue: twice, then with everything rendered
    live = json.loads((P.ROOT / "studio-docs/build/steps.json").read_text(encoding="utf-8"))
    pin = {"steps": [{**next(s for s in live["steps"] if s["id"] == "S1E08V"), "status": "planned", "needs": [], "inputs": [], "runs": []}]}
    home = Path(tempfile.mkdtemp(prefix="gpu-night-plan-"))
    inbox = lambda: len(list((home / "render-queue/inbox").glob("*.json")))      # noqa: E731
    chk("the repo's own plan reads as it is now, whoever works", isinstance(P.text(P.make(home)), str) and P.make(home)["gpu_chat"] == P.gpu_chat(live))
    b = P.make(home, add=True, doc={"steps": [*pin["steps"], row("S1E11V", "in progress", runs=[{"start": "x"}])]})
    chk("a chat with an open GPU run: its step is named and nothing goes into the inbox", b["gpu_chat"] == "S1E11V" and b["todo"] and inbox() == 0)
    a = P.make(home, add=True, doc=pin)
    n = len(list((home / "render-queue/inbox").glob("*.json"))) if (home / "render-queue/inbox").exists() else 0
    new = [j for s in a["ready"] for j in s["jobs"] if j["state"] == "new"]
    chk(f"plan on the repo's own data: {len(new)} new job(s), each one file in the inbox", n == len(new))
    P.make(home, add=True, doc=pin)
    chk("a second plan before the queue has read them puts nothing in twice", not n or len(list((home / "render-queue/inbox").glob("*.json"))) == n)
    SH = P.K.load_shots(P.ROOT / "tools/look-dev/shots.py")
    jobs = {}
    for j in new:
        x = P.Q.check_job(SH, j["job"], home)
        jobs[x["id"]] = {**x, "status": "done", "frame_key": P.Q.keys(SH, x)[1], "done_frames": j["frames"]}
    if jobs:
        one = next(iter(jobs))
        P.Q.jwrite(home / "render-queue/state.json", {"spec": 1, "jobs": jobs, "now": {}, "refused": []})
        chk("unchanged shots are skipped", P.make(home, doc=pin)["todo"] == [])
        own = {**jobs, "mine": {**jobs[one], "id": "mine"}}
        own.pop(one)
        P.Q.jwrite(home / "render-queue/state.json", {"spec": 1, "jobs": own, "now": {}, "refused": []})
        chk("a job under a chat's own id counts as the same shot", P.make(home, doc=pin)["todo"] == [])
        jobs[one]["frame_key"] = "other"
        P.Q.jwrite(home / "render-queue/state.json", {"spec": 1, "jobs": jobs, "now": {}, "refused": []})
        chk("only the changed shot renders again", P.make(home, doc=pin)["todo"] == [one])
        st = P.Q.Store(home)
        ep = jobs[one]["episode"]
        step = next(s for s in a["ready"] if s["episode"] == ep)
        of = lambda settled: next(j["state"] for j in P.jobs_of(step, SH, st, st.load(), 100, settled) if j.get("id") == one)      # noqa: E731
        chk("a changed shot of a locked episode goes in again (the queue would never look at it)", (of(()), of([ep])) == ("todo", "new"))
        real, P.voice = P.voice, lambda *x: str(home / "v2" / "timings.json")
        (home / "v2").mkdir()
        (home / "v2/timings.json").write_text(json.dumps({"episode": ep, "lines": {}}))
        try:
            x = next(j for j in P.jobs_of(step, SH, st, st.load(), 100) if j["shot"] == jobs[one]["shot"] and j["cut"] == jobs[one]["cut"] and j["kind"] == "draft")
            chk("a new voice: the job goes in again with it", x["state"] == "new" and x["job"]["timings"].endswith("timings.json"))
        finally:
            P.voice = real
        jobs[one].update(status="parked", why="Blender exit 1")
        P.Q.jwrite(home / "render-queue/state.json", {"spec": 1, "jobs": jobs, "now": {}, "refused": []})
        chk("a shot that failed twice is not tried every night", P.make(home, doc=pin)["todo"] == [])
    # ---- the real render queue with its stand-in renderer: start, stop within seconds, go on, finish (needs ffmpeg)
    if new:
        jobs = {k: v for k, v in list(jobs.items())[:1]}
        home = Path(tempfile.mkdtemp(prefix="gpu-night-queue-"))
        (home / "sens.json").write_text('{"temp": 50, "others": {}, "slowdown": 89}')
        (home / "conf.json").write_text(json.dumps({"sleep": 0.05, "log": str(home / "frames.log")}))
        os.environ["RQ_STANDIN"] = str(home / "conf.json")
        q = N.Queue(home)
        rqd = P.ROOT / "tools/render-queue"
        q.extra = ["--sensors", str(home / "sens.json"), "--live-dir", str(home / "live"), "--blender", json.dumps([sys.executable, str(rqd / "standin.py")])]
        one = {**new[0]["job"], "frames": [1, 100]}
        jid = P.Q.check_job(SH, dict(one), home)["id"]
        lap = Laptop()
        s = N.Service(home, lap, q, Source(), lambda h, add: {**PLAN, "todo": [jid], "ids": [jid]} if q.state().get("jobs", {}).get(jid, {}).get("status") != "done" else {**PLAN, "todo": []})
        N.jwrite(home / "gpu-night/settings.json", {"night_from": 24, "night_to": 0, "clear_s": 1, "idle_s": 5, "grace_day_s": 1})      # day all the time, a stop at once after 1 s
        P.Q.Store(home).drop(one)

        def until(what, secs):
            end = time.time() + secs
            while time.time() < end and not what():
                s.step()
                time.sleep(0.2)
            return what()
        count = lambda: len((home / "frames.log").read_text().splitlines()) if (home / "frames.log").exists() else 0      # noqa: E731
        went = until(lambda: count() > 3, 40)
        lap.v["idle_s"], t0 = 0, time.time()
        off = until(lambda: not q.running(), 30)
        took = time.time() - t0
        chk(f"real queue code: starts, and is off {took:.0f} s after the owner touches the laptop", went and off and took < 15)
        chk("real queue code: the queue is not left paused or stopped", not any((home / "render-queue/control").glob("*")))
        lap.v["idle_s"] = 99
        end = until(lambda: q.state()["jobs"][jid]["status"] == "done" and not q.running(), 90)
        s.step()
        chk("real queue code: goes on and finishes; the result is queued as a docs note", end and "S1E" in (home / "handoff/gpu-night/README.md").read_text(encoding="utf-8"))
        q.kill()
    del N.print
    print(("PASS" if ok else "FAIL") + ": gpu-night selftest")
    return 0 if ok else 1
