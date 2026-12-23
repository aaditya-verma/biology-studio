"""Selftest of the render queue (RQ): the real runner as its own process, the real shots.py data functions on a copy of S1E01, and a stand-in
renderer instead of Blender (standin.py). Temporary folders only; needs ffmpeg, no GPU, no Blender.
  python tools/render-queue/rq.py --selftest"""
import collections, contextlib, json, os, shutil, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "tools" / "episode"), str(ROOT / "tools" / "live")]
import lookkey as K    # noqa: E402
import rq              # noqa: E402
import rtools as R     # noqa: E402
import sensors as X    # noqa: E402

PLAIN = "S16"     # a Lesson shot that draws no marked cell
SMALL = {"lesson": "96x54", "short": "54x96"}


class World:
    """A Studio home of its own: repo copy, queue folder, sensors file, stand-in settings."""

    def __init__(self, tmp, name):
        self.home = tmp / name
        self.repo = self.home / "repo" / "biology-studio"
        (self.home / "handoff").mkdir(parents=True)
        for rel in ("tools/look-dev", "content/E/episodes/S1E01", "content/E/scenes"):
            shutil.copytree(ROOT / rel, self.repo / rel, ignore=shutil.ignore_patterns("__pycache__"))
        (self.repo / "tools/s1e01-animatic").mkdir(parents=True)
        shutil.copy2(ROOT / "tools/s1e01-animatic/timings.json", self.repo / "tools/s1e01-animatic/timings.json")
        self.ep, self.q = self.repo / "content/E/episodes/S1E01", self.home / "render-queue"
        self.backup = self.home / "F" / "StudioBackup"
        self.backup.mkdir(parents=True)
        self.sens, self.conf, self.frames = self.home / "sensors.json", self.home / "standin.json", self.home / "frames.log"
        self.sense()
        self.stand()
        self.settings()
        t = json.loads((self.repo / "tools/s1e01-animatic/timings.json").read_text(encoding="utf-8"))
        self.voice = self.home / "timings-final.json"
        self.voice.write_text(json.dumps({"spec": 1, "method": "ctc", "lines": t["lines"]}), encoding="utf-8")
        self.shots = self.repo / "tools/look-dev/shots.py"
        self.args = ["--home", str(self.home), "--shots-py", str(self.shots), "--sensors", str(self.sens), "--live-dir", str(self.home / "live"),
                     "--blender", json.dumps([sys.executable, str(HERE / "standin.py")])]
        self.env = dict(os.environ, RQ_STANDIN=str(self.conf), PYTHONUTF8="1", PYTHONUNBUFFERED="1")
        self.env.pop("R1A_TUNE", None)

    def sense(self, temp=60, others=None):
        tmp = self.sens.with_suffix(".tmp")
        tmp.write_text(json.dumps({"temp": temp, "others": others or {}, "slowdown": 89}))
        for _ in range(50):
            try:
                return os.replace(tmp, self.sens)
            except PermissionError:
                time.sleep(0.02)

    def stand(self, **k):
        self.conf.write_text(json.dumps({"log": str(self.frames), **k}))

    def settings(self, **k):
        self.q.mkdir(exist_ok=True)
        (self.q / "settings.json").write_text(json.dumps({"poll_s": 0.05, "range_max": 10, "min_free_gb": 0, "busy_for_s": 0.3, "quiet_for_s": 0.5, "gate_min_px": 0, "open_file_s": 1, "copy_to": str(self.backup / "renders"),
                                                         "pause_c": 84, "resume_c": 74, "kill_c": 88, "cool_min_s": 0, "settled": [], **k}))      # the tests' temperatures were written for 84/74/88

    def cmd(self, *a):
        r = subprocess.run([sys.executable, str(HERE / "rq.py"), *map(str, a), *self.args], env=self.env, capture_output=True, text=True, encoding="utf-8", timeout=600)
        return r.returncode, r.stdout + r.stderr

    def start(self, *a):
        self.log = open(self.home / "runner.log", "a", encoding="utf-8")
        return subprocess.Popen([sys.executable, str(HERE / "rq.py"), "--run", *a, *self.args], env=self.env, stdout=self.log, stderr=subprocess.STDOUT)

    def add(self, kind, shots, cut="lesson", size=None, *more):
        cam = "short" if cut == "short" else "lesson"
        return self.cmd("--add", "--cut", cut, "--kind", kind, "--shot", shots, "--size", size or SMALL[cam], *(["--timings", self.voice] if kind != "draft" else []), *more)

    def gates(self, shot, cut="lesson", by=("G-Art", "G-Sci"), verdict="pass", look=None):
        look = look or (self.job(f"{cut}-{shot}-" + ("short" if cut == "short" else "lesson") + "-still") or {}).get("look_key", "0" * 8)[:8]
        return [self.cmd("--gate", shot, "--cut", cut, "--look", look, "--by", g, "--verdict", verdict, "--log", "selftest") for g in by]

    def state(self):
        p = self.q / "state.json"
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"jobs": {}, "now": {}}

    def job(self, part):
        return next((j for i, j in self.state()["jobs"].items() if part in i), None)

    def rendered(self):
        return self.frames.read_text(encoding="utf-8").splitlines() if self.frames.exists() else []

    def out(self):
        return (self.home / "runner.log").read_text(encoding="utf-8", errors="replace")

    def edit(self, fn):
        p = self.ep / "render.json"
        d = json.loads(p.read_text(encoding="utf-8"))
        fn(d)
        p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")

    def tree(self):
        return {str(p.relative_to(self.home)): (p.stat().st_mtime_ns, p.stat().st_size) for p in self.home.rglob("*") if p.is_file() and "__pycache__" not in p.parts}


def until(fn, secs=60):
    t = time.time()
    while time.time() - t < secs:
        try:
            if fn():
                return True
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass
        time.sleep(0.03)
    return False


def alive(pid):
    if os.name == "nt":
        return str(pid) in subprocess.run(["tasklist", "/fi", f"PID eq {pid}", "/fo", "csv", "/nh"], capture_output=True, text=True).stdout
    p = Path(f"/proc/{pid}/stat")
    try:      # R1b 20 Dec 2026: the pid can exit between exists() and read_text() (CI race) — gone = not alive
        return p.exists() and p.read_text().rsplit(")", 1)[1].split()[0] != "Z"
    except (ProcessLookupError, FileNotFoundError, OSError):
        return False


def scope_tests(T, W, SW, key):
    """codescope.py (EPT, D-147): the key holds the code this shot can reach, no less and not more than its data switches on."""
    p = W.shots
    was = p.read_text(encoding="utf-8")
    ids = lambda: (key("S13"), key(PLAIN), key("S18"))  # noqa: E731
    base = ids()

    def after(*edits):
        t = was
        for a, b in edits:
            assert a in t, a
            t = t.replace(a, b, 1)
        p.write_text(t, encoding="utf-8")
        try:
            return [x == y for x, y in zip(ids(), base)]
        finally:
            p.write_text(was, encoding="utf-8")
    new = ("def adult_disc(", "def arm_bones(scene, coll, seg):\n    return S.mesh_obj(scene, coll, 'Arm', [], [], None)\n\n\ndef adult_disc(")
    hook = ('        elif build != "embryo":', '        elif build == "arm_bones":\n            built = arm_bones(scene, subj, seg)\n        elif build != "embryo":')
    T.check("scope: a new builder with its branch in blender_main changes no other shot's key", after(new, hook) == [True] * 3, after(new, hook))
    T.check("scope: an edit in the adult builder changes S18 only", after(("    rings_ = 8", "    rings_ = 9")) == [True, True, False])
    T.check("scope: an edit in the embryo builder changes the embryo shots only", after(('def embryo_seg(scene, coll, seg, R, D, info, span, seed):', 'def embryo_seg(scene, coll, seg, R, D, info, span, seed, more=1):')) == [False, False, True])
    T.check("scope: code behind a segment key the shot does not have is not in its key", after(('free_cell(f"StreamCell{i}", "noto", D.GHOST_R * 1.1', 'free_cell(f"StreamCell{i}", "noto", D.GHOST_R * 1.2')) == [True, True, True]
            and SW.jload(SW.EP / "render.json")["shots"]["S13"]["segs"][0].get("stream") is None)
    T.check("scope: a new episode-only label, layer or path changes no key", after(('EXTRA_LAYERS = {}', 'EXTRA_LAYERS = {"arm_bones": {"bone": ["Arm"]}}'), ('WORD = {', 'WORD = {"Humerus": "humerus", ')) == [True] * 3)
    T.check("scope: camera code every shot runs changes every key", after(("dist = 12.0 * unit", "dist = 12.5 * unit")) == [False] * 3)
    import codescope as C
    f = C.Facts("embryo", [{"cut": ["x", 0], "_cam": {}}, {"_cam": {}}])
    src = lambda body: {"shots": f"def blender_main(a):\n    spec = shot_spec(a)\n    for seg in spec['segs']:\n{body}\ndef one(): return 1\ndef two(): return 2\n", "scene": "", "disc": ""}  # noqa: E731
    got = lambda body: set(C.scope(src(body), f))  # noqa: E731
    T.check("scope: a key only some segments have keeps both branches; a key no segment has keeps the else", {"shots.one", "shots.two"} <= got("        x = one() if seg.get('cut') else two()\n")
            and "shots.one" not in got("        x = one() if seg.get('nope') else two()\n") and "shots.one" not in got("        if seg.get('nope') and a.shot:\n            one()\n"))
    T.check("scope: when seg is bound a second time, changed or unknown, nothing is switched off", all("shots.one" in got(b) for b in (
        "        if seg.get('nope'): one()\n    for seg in range(3): pass\n", "        seg['nope'] = 1\n        if seg.get('nope'): one()\n", "        if a.shot: one()\n", "        seg.update(nope=1)\n        if seg.get('nope'): one()\n")))
    # G-Eng review of EPT: edits a shot's key once missed. `one()` runs in every case, so it must be in the key (or the whole files are)
    def sees(shots, segs=({"tone": 0, "_cam": {}},), more=None):
        s = {"shots": shots, "scene": "", "disc": "def to_bl(): return 1\n", **(more or {})}
        try:
            got_ = C.scope(s, C.Facts("extra", list(segs)))
        except C.Whole:
            return True
        return any("one" in x for x in got_) or "disc.to_bl" in got_
    top = "def one(): return 1\ndef blender_main(a):\n    spec = shot_spec(a); build = build_of(a, spec)\n    for seg in spec['segs']:\n"
    miss = [n for n, s in {
        "or as a value": top + "        if (seg.get('tone') or 'flat') == 'flat': one()\n",
        "and as a value": top + "        if (seg.get('tone') and 1) == 0: one()\n",
        "a tuple is not a list": top + "        if seg.get('tone') != (0,): one()\n",
        "a call before the decider": top + "        if one() and a.probe: pass\n",
        "module handed on": top + "        helper(D)\ndef helper(m): m.to_bl()\n",
        "module renamed": top + "        mm = D; mm.to_bl()\n",
        "import under another name": top + "        import disc as DD; DD.to_bl()\n",
        "import at the top": "import disc as DD\n" + top + "        DD.to_bl()\n",
        "from import at the top": "from disc import to_bl\n" + top + "        to_bl()\n",
        "from import in a try": "try:\n    from disc import to_bl\nexcept ImportError:\n    pass\n" + top + "        to_bl()\n",
        "a decorator's table": top + "        BUILDERS['extra'](seg)\nBUILDERS = {}\ndef reg(f): BUILDERS[f.__name__] = f; return f\n@reg\ndef extra(seg): one()\n",
        "seg changed by a helper": top + "        prep(seg)\n        if seg.get('tone'): one()\ndef prep(g): g['tone'] = 1\n",
        "seg changed by a helper, any key": top + "        prep(seg, 'tone')\n        if seg.get('tone'): one()\ndef prep(g, k): g[k] = 1\n",
        "seg changed two calls down": top + "        prep(seg)\n        if seg.get('tone'): one()\ndef prep(g): deep(g)\ndef deep(h):\n    for k in ('tone',): h[k] = 1\n",
        "seg under a second name": top + "        g = seg; k = 'tone'; g[k] = 1\n        if seg.get('tone'): one()\n",
        "another seg handed over": top + "        paint({**seg, 'tone': 1})\ndef paint(seg):\n    if seg.get('tone'): one()\n",
        "seg handed over from a table": top + "        T['p']({**seg, 'tone': 1})\ndef paint(seg):\n    if seg.get('tone'): one()\nT = {'p': paint}\n",
        "the raw cameras": top + "        if seg.get('cam_short'): one()\n"}.items() if not sees(s)]
    miss += [n for n, s in {
        "alias in a loop": "        for g in [seg]: g['tone'] = 1\n", "alias in a tuple": "        g, h = seg, 1; k = 'tone'; g[k] = 1\n", "alias by choice": "        g = seg if a.shot else {}; k = 'tone'; g[k] = 1\n",
        "through spec": "        k = 'tone'; spec['segs'][0][k] = 1\n", "spec handed on": "        prep(spec, 'tone')\n", "in a list": "        prep([seg], 'tone')\n", "merged in place": "        seg.__ior__({'tone': 1})\n",
        "nested value": "        seg['x']['tone'] = 1\n", "a method": "        Limb(seg)\n"}.items() if not sees(top + s + "        if seg.get('tone'): one()\ndef prep(g, k): g[k] = 1\nclass Limb:\n    def __init__(self, s): s['tone'] = 1\n")]
    cam = top + "        c = cam_of(seg, 'x')\n{}        if c.get('dof'): one()\ndef prep(g, k): g[k] = 1\n"
    miss += [n for n, s in {"camera handed on": "        prep(c, 'dof')\n", "camera renamed": "        q = c; k = 'dof'; q[k] = 1\n"}.items() if not sees(cam.format(s))]
    miss += ["another list"] if not sees(top + "        pass\n    for seg in other: paint(1, seg)\ndef paint(u, seg):\n    if seg.get('tone'): one()\n") else []
    T.check("scope: an untouched camera still switches code off", not sees(cam.format("")))
    for line in ("st = {}; st['cut'] = 1; st['ghosts'] = 1", "g = seg; g['cut'] = 2", "D.limb_params(seg)", "Limb(seg)", "import disc as DD; DD.x(seg)", "for g in [seg]: g.update(cut=1)"):
        e = (("def adult_disc(", f"def arm_bones(scene, coll, seg):\n    {line}\n    return 1\n\n\ndef adult_disc("), hook)
        T.check(f"scope: a new builder with `{line[:24]}…` changes no other shot's key", after(*e) == [True] * 3, after(*e))
    v = json.loads(W.voice.read_text(encoding="utf-8")); v["episode"] = "S1E03"; (W.home / "v3.json").write_text(json.dumps(v), encoding="utf-8")
    import lookkey as KK, rq as RQ
    said = []
    for kind in ("draft", "still", "final"):
        try:
            RQ.check_job(SW, {"cut": "lesson", "shot": "S13", "kind": kind, "timings": str(W.home / "v3.json")}, W.home); said.append("")
        except RQ.Refuse as e:
            said.append(str(e))
    T.check("another episode's voice is refused for every kind of job", all("S1E03" in x for x in said) and "S1E03" in KK.final_voice_problem(SW, "lesson", W.home / "v3.json"), said)
    T.check("scope: 30 ways to reach code that a key once missed", not miss, miss)
    ok = top + "        if seg.get('tone'): one()\n        paint(1, seg)\ndef paint(u, seg):\n    if seg.get('tone'): one()\n"
    T.check("scope: a segment handed on untouched still switches code off", not sees(ok))
    T.check("scope: how files are read, how the render starts and an option's default count", all(after(e) == [False] * 3 for e in (
        ("def jload(", "def jload(more=1, *, p=None, q=None): pass\ndef jload("), ("            blender_main(args)", "            args.seed += 1; blender_main(args)"), ('"--seed", type=int, default=17', '"--seed", type=int, default=18'))))
    T.check("scope: a new option no shot reads changes no key", after(('    p.add_argument("--plan"', '    p.add_argument("--grain", type=int, default=3)\n    p.add_argument("--plan"')) == [True] * 3)
    x = p.parent / "cells.py"; x.write_text("def go(): pass\n", encoding="utf-8")
    p.write_text(was + "\n\ndef late():\n    import cells as Q\n    Q.go()\n", encoding="utf-8")
    try:
        key("S13"); said = ""
    except ValueError as e:
        said = str(e)
    finally:
        p.write_text(was, encoding="utf-8"); x.unlink()
    T.check("scope: a new file next to shots.py is refused in plain words", "cells.py" in said, said)
    import lookkey as K
    rj = SW.EP / "render.json"; rb = rj.read_bytes(); d = json.loads(rb.decode("utf-8")); extra = SW.REPO / "extra.json"; extra.write_text("1", encoding="utf-8")
    d["shots"]["S13"]["files"] = ["extra.json"]; rj.write_text(json.dumps(d), encoding="utf-8")
    a0 = (K.signature(SW), key("S13")); extra.write_text("22", encoding="utf-8"); a1 = (K.signature(SW), key("S13")); rj.write_bytes(rb); extra.unlink()
    T.check("an edit to a file listed in render.json `files` changes the key and is noticed by a running queue", a0[0] != a1[0] and a0[1] != a1[1])
    for label, body in (("getattr", "        getattr(a, 'x')\n"), ("a module name that is not there", "        S.gone()\n")):
        whole = C._hash(tuple(src(body).items()), "embryo", json.dumps(f.segs))
        T.check(f"scope: {label} → the whole files count", whole[0].startswith("whole:") and whole[1], whole)


def main():
    T = R.Selftest("render-queue")
    R.need("ffmpeg")
    t0 = time.time()

    # ---- pure parts
    SH = K.load_shots(ROOT / "tools/look-dev/shots.py")
    order = rq.edit_order(SH)
    J = lambda cut, shot, kind, pr=None, ep="S1E01", cam=None: {"id": f"{ep}{cut}{shot}{kind}", "episode": ep, "cut": cut, "shot": shot, "kind": kind, "priority": pr, "cam": cam or ("short" if cut == "short" else "lesson")}  # noqa: E731
    mixed = [J("general", "S03", "final"), J("lesson", "S03", "draft"), J("lesson", "S03", "final"), J("short", "SS2", "still"), J("lesson", "S02c", "final"), J("short", "SS1", "final", ep="S1E02"),
             J("short", "SS1", "final"), J("lesson", "S02b", "final"), J("short", "SS7", "draft"), J("general", "S23", "draft", pr=1)]
    got = [(j["episode"][-1], j["cut"], j["shot"], j["kind"]) for j in sorted(mixed, key=lambda j: rq.rank(j, order))]
    T.check("order: own priority, then finals Short → primer → Lesson → General → next episode, then stills, then drafts", got == [
        ("1", "general", "S23", "draft"), ("1", "short", "SS1", "final"), ("1", "lesson", "S02b", "final"), ("1", "lesson", "S02c", "final"), ("1", "lesson", "S03", "final"), ("1", "general", "S03", "final"),
        ("2", "short", "SS1", "final"), ("1", "short", "SS2", "still"), ("1", "short", "SS7", "draft"), ("1", "lesson", "S03", "draft")], got)
    from standin import png
    p = T.tmp / "a.png"
    whole = png(32, 18, (10, 20, 30))
    for label, data, want in (("a whole PNG passes", whole, None), ("a half-written PNG is found", whole[:len(whole) // 2], "half"), ("an empty file is found", b"", "not a PNG"), ("an all-black frame is found", png(32, 18, (0, 0, 0)), "black"),
                              ("a wrong size is found", png(30, 18, (1, 1, 1)), "not 32x18"), ("one changed byte is found", whole[:60] + bytes([whole[60] ^ 1]) + whole[61:], "damaged")):
        p.write_bytes(data)
        r = rq.png_problem(p, (32, 18))
        T.check("png: " + label, r is None if want is None else want in (r or ""), r)

    # ---- look key on a copy of S1E01
    W = World(T.tmp, "keys")
    SW = K.load_shots(W.shots)
    key = lambda shot="S13", cam="lesson", cut="lesson", v=W.voice: K.look_key(SW, cut, shot, cam, 128, 17, v)  # noqa: E731
    cell, plain, short = key(), key(PLAIN), key(cam="short")
    T.check("look key: differs by shot, by camera, by samples", len({cell, plain, short, K.look_key(SW, "lesson", "S13", "lesson", 32, 17, W.voice)}) == 4)
    W.edit(lambda d: d["shots"][PLAIN]["segs"][0].update(glow=0.77))
    T.check("look key: an edit to another shot leaves this one alone, and changes its own", key() == cell and key(PLAIN) != plain)
    W.edit(lambda d: d["shots"]["S13"].setdefault("overlay", {}).update(tag="x"))
    T.check("look key: overlay data is not part of it", key() == cell)
    W.edit(lambda d: d["shots"]["S13"]["segs"][0]["cam_short"].update(fill=[0.45, 0.47]))
    T.check("look key: the other camera's edit leaves this camera alone", key() == cell and key(cam="short") != short)
    s8 = key(PLAIN)
    draws = K.uses_trace(K.parts(SW, "lesson", PLAIN, "lesson", 128, 17, W.voice)["segs"])
    W.edit(lambda d: d["trace"]["t-meso"][-1].update(x=-0.28))
    T.check("look key: a trace edit changes a shot that draws the cell, not one that doesn't", key() != cell and not draws and key(PLAIN) == s8, draws)
    a = key()
    d = json.loads(W.voice.read_text(encoding="utf-8"))
    ids = [ln["id"] for ln in SW.shot_info("lesson", "S13", W.voice)["lines"]]
    d["lines"][ids[0]]["measured_s"] += 0.5
    W.voice.write_text(json.dumps(d), encoding="utf-8")
    T.check("look key: a longer line in the shot changes it", key() != a)
    old, first = W.voice.read_text(encoding="utf-8"), SW.timeline("lesson", W.voice)[0]["lines"][0]["id"]
    d = json.loads(old)
    d["lines"][ids[0]]["measured_s"] += 0.5 / 30      # S13 is now a whole number of frames and a half
    was = json.dumps(d)
    W.voice.write_text(was, encoding="utf-8")
    later, n = key(), []
    for add in [k / 120 for k in range(5)]:      # steps of a quarter frame in the cut's first line, long before S13
        d = json.loads(was)
        d["lines"][first]["measured_s"] += add
        W.voice.write_text(json.dumps(d), encoding="utf-8")
        n.append((SW.shot_info("lesson", "S13", W.voice)["frames"], key()))
    W.voice.write_text(was, encoding="utf-8")
    T.check("look key: a longer line in an earlier shot moves this one by a frame at most, and then the key changes", max(f for f, _ in n) - min(f for f, _ in n) == 1
            and n[0][1] == later and all(k != later for f, k in n if f != n[0][0]), [f for f, _ in n])
    d = json.loads(was)
    after = key(PLAIN)                                # PLAIN comes after S13
    d["lines"][SW.shot_info("lesson", PLAIN, W.voice)["lines"][0]["id"]]["measured_s"] += 0.25
    W.voice.write_text(json.dumps(d), encoding="utf-8")
    T.check("look key: a longer line never changes an earlier shot", key(PLAIN) != after and key() == later)
    W.voice.write_text(old, encoding="utf-8")
    real = SW.shot_info
    a, b = key(), []
    for ch in (lambda i: {**i, "onset": {k: (v or 0) + 0.2 for k, v in i["onset"].items()}}, lambda i: {**i, "labels": [*i["labels"], "x"]}):
        SW.shot_info = lambda *x, ch=ch: ch(real(*x))
        b.append(key())
    SW.shot_info = real
    T.check("look key: label times and labels are part of it", len({a, *b}) == 3 and key() == a)
    cam = {"_cam": {"fit": "disc"}}
    T.check("look key: the trace counts for the cell, earlier cells, the entry ring and a camera on the cell, else not", [K.uses_trace([x]) for x in (
        {**cam, "cell": {}}, {**cam, "ghosts": 2}, {**cam, "ring": [[0, "entry"]]}, {"_cam": {"fit": "cell"}}, {**cam, "ring": "node"}, cam)] == [True] * 4 + [False] * 2)
    disc = W.shots.with_name("disc.py")
    was = disc.read_bytes()
    disc.write_bytes(was + b"\n# x\n")
    same = key()
    disc.write_bytes(was.replace(b"MARKED_R, GHOST_R = ", b"MARKED_R, GHOST_R = 0.5, 0.5 #", 1))
    b = key()
    disc.write_bytes(was)
    T.check("look key: an edit to render code the shot uses changes it, a comment does not", same == a and b != a and key() == a)
    scope_tests(T, W, SW, key)
    T.check("final voice: the scratch timings, a missing line and an approximate method are refused; the final file passes",
            all((K.final_voice_problem(SW, "lesson", SW.TIMINGS), K.final_voice_problem(SW, "lesson", None))) and K.final_voice_problem(SW, "lesson", W.voice) is None)
    bad = json.loads(W.voice.read_text(encoding="utf-8"))
    bad["lines"][ids[0]].pop("measured_s")
    (W.home / "b.json").write_text(json.dumps(bad))
    r1 = K.final_voice_problem(SW, "lesson", W.home / "b.json")
    bad["lines"].pop(ids[0])
    (W.home / "b.json").write_text(json.dumps(bad))
    r2 = K.final_voice_problem(SW, "lesson", W.home / "b.json")
    T.check("final voice: a line without its length, and a missing line, are named", "measured_s" in r1 and ids[0] in r2, (r1, r2))

    # ---- dry run
    W = World(T.tmp, "main")
    b4 = W.tree()
    rc = [W.add("draft", "S13", "lesson", None, "--dry-run")[0], W.cmd("--run", "--dry-run")[0], W.cmd("--pause", "--dry-run")[0], W.cmd("--status")[0]]
    T.check("--dry-run and --status write nothing", rc == [0, 0, 0, 0] and W.tree() == b4, (rc, set(W.tree()) ^ set(b4)))

    # ---- nothing asked for is lost: a crash between reading a job file and writing the state (G-Eng r1)
    Q = World(T.tmp, "inbox")
    Q.add("draft", "S13,S03")
    mk = lambda: (lambda r: (setattr(r, "s", r.st.load()), r)[1])(rq.Runner(K.load_shots(Q.shots), rq.Store(Q.home), X.Sensors(str(Q.sens)), ["x"], live_dir=Q.home / "live"))  # noqa: E731
    r1 = mk()
    r1.st.save = lambda s: (_ for _ in ()).throw(PermissionError(13, "open", "state.json"))
    with contextlib.redirect_stdout(None):
        r1.ingest()
        ok = r1.save(state="idle", why="")
        left = len(list((Q.q / "inbox").glob("*.json")))
        r2 = mk()
        r2.ingest()
    T.check("a job file goes only when the state is on the disk; a state file that can't be written is a warning, not the end", len(r1.s["jobs"]) == 2 and not ok and "state" in r1.warn and left == 2
            and len(Q.state()["jobs"]) == 2 and not list((Q.q / "inbox").glob("*.json")), (left, r1.warn))
    j = {**next(iter(r2.s["jobs"].values())), "step": 1, "timed": 10, "wall_s": 10}
    n = [len(r2.next_range({**j, "halve": h}, list(range(1, 200)))) for h in (0, 1, 2, 9)]
    T.check("every stop at 88 °C halves the next pieces, never to nothing", n == [10, 5, 2, 1], n)
    with contextlib.redirect_stdout(None):
        for _ in range(2):
            r2.st.drop({"remove": next(iter(r2.s["jobs"]), "S1E01-lesson-S13-lesson-draft")})
            r2.ingest()
        r2.st.drop({"remove": "S1E01-lesson-S13-lesson-draft"})
        r2.ingest()
    T.check("a remove that is read twice does no harm", not r2.s["jobs"] and not r2.s["refused"], r2.s["refused"])

    # ---- gate, order of kinds, resolution
    T.check("a final without the final voice is refused", W.cmd("--add", "--cut", "lesson", "--kind", "final", "--shot", "S13")[0] == 2)
    T.check("a gate verdict without finished stills is refused", W.gates("S13", by=("G-Art",))[0][0] == 2)
    W.add("final", "S13", "lesson", "192x108")
    W.add("still", "S13", "lesson", None, "--preview")
    W.start("--until-empty").wait(120)
    T.check("preview stills can't pass a gate", W.job("still-preview")["status"] == "done" and W.gates("S13", by=("G-Art",), look=W.job("still-preview")["look_key"][:8])[0][0] == 2)
    W.cmd("--remove", W.job("still-preview")["id"])
    W.frames.unlink()
    W.add("still", "S13,S08")
    W.add("draft", "S03", "lesson", None, "--step", "10")
    p = W.start("--until-empty")
    p.wait(180)
    lines = W.rendered()
    T.check("no gate pass: the final waits, gate stills render, then the draft fills in", W.job("S13-lesson-final")["status"] == "gate" and not any("192x108" in x for x in lines)
            and [x.split()[1] for x in lines][:6] == ["S08"] * 3 + ["S13"] * 3 and " eevee " in lines[-1] and W.job("S03")["status"] == "done", (lines[:7], W.out()[-800:]))
    W.gates("S13", by=("G-Art",))
    W.start("--until-empty").wait(120)
    T.check("one gate of two is not enough", W.job("S13-lesson-final")["status"] == "gate" and W.job("S13-lesson-final")["why"] == "waits for G-Sci", W.job("S13-lesson-final")["why"])
    W.edit(lambda d: d["shots"]["S08"]["segs"][0].update(glow=0.5))
    W.gates("S13", by=("G-Sci",))
    W.start("--until-empty").wait(240)
    j = W.job("S13-lesson-final")
    T.check("gate passed on small stills → the bigger final renders; an edit to another shot does not matter", j["status"] == "done" and sum("192x108" in x for x in W.rendered()) == j["total"], (j["status"], j["why"], W.out()[-600:]))

    # ---- outputs
    g = W.home / "renders/queue/S1E01/lesson-cam_lesson-final-192x108"
    log, man = json.loads((g / "shots-log.json").read_text(encoding="utf-8")), json.loads((g / "frames/S13/manifest.json").read_text(encoding="utf-8"))
    an = json.loads((g / "frames/S13/anchors.json").read_text(encoding="utf-8"))
    T.check("anchors.json: one entry per frame, in the place overlay.py reads", sorted(map(int, an["frames"])) == list(range(1, j["total"] + 1)) and an["size"] == [192, 108])
    T.check("shots-log.json: the record renditions.py reads; shots still missing are in plan_ids", [s["id"] for s in log["shots"]] == ["S13"] and log["shots"][0]["frame_count"] == j["total"] and not log["preview"]
            and len(log["plan_ids"]) > 5 and R.probe(g / log["shots"][0]["clip"])["width"] == 192, log["shots"])
    T.check("clip length = frames / fps", abs(R.probe(g / "clips/S13.mp4")["duration"] - j["total"] / 30) < 0.05)
    T.check("manifest: look key, scene hash, voice, both gates, a hash per frame", man["look_key"] == j["look_key"] and man["scene_hash"] and man["voice"]["method"] == "ctc" and {r["by"] for r in man["gates"]} == {"G-Art", "G-Sci"}
            and len(man["frames"]) == j["total"])
    cp = next((W.backup / "renders/S1E01").rglob("S13.mp4"), None)
    T.check("backup copy: clip, frames, manifest, anchors with the same content", cp and j["copied"] == "ok" and all(R.sha256(q) == R.sha256(g / "frames/S13" / q.relative_to(cp.parent / "frames")) for q in (cp.parent / "frames").rglob("*") if q.is_file())
            and len(list((cp.parent / "frames").glob("*.png"))) == j["total"], j.get("copied"))
    n = len(W.rendered())
    W.add("final", "S13", "lesson", "192x108")
    W.start("--until-empty").wait(120)
    T.check("the same job again: nothing renders twice, the copy stays valid", len(W.rendered()) == n and W.job("S13-lesson-final")["copied"] == "ok" and len(list((W.backup / "renders/S1E01").rglob("S13.mp4"))) == 1, W.job("S13-lesson-final"))
    victim = cp.parent / "frames/00001.png"
    victim.write_bytes(b"something else")
    res = rq.copy_shot({"src": g / "frames/S13", "clip": g / "clips/S13.mp4", "to": cp.parent})
    T.check("a different file on the backup drive is never overwritten: the shot goes into a new folder", res == "ok" and victim.read_bytes() == b"something else" and (cp.parent.with_name(cp.parent.name + "-v2") / "S13.mp4").exists(), res)
    good = rq.shutil.copyfile
    rq.shutil.copyfile = lambda a, b: Path(b).write_bytes(Path(a).read_bytes()[:-1] + b"x")
    res = rq.copy_shot({"src": g / "frames/S13", "clip": g / "clips/S13.mp4", "to": W.home / "bad-copy"})
    rq.shutil.copyfile = good
    T.check("a copy with one wrong byte is found", "does not match" in res and not list((W.home / "bad-copy").rglob("*.p*")), res)
    W.settings(gate_min_px=720)
    small = W.gates("S13", by=("G-Art",))[0]
    W.settings()
    T.check("stills that are too small can't pass a gate", small[0] == 2 and "at least 720" in small[1], small)
    W.gates("S13", by=("G-Sci",), verdict="fail")
    W.start("--until-empty").wait(120)
    j, errs = W.job("S13-lesson-final"), json.loads((g / "shots-log.json").read_text(encoding="utf-8"))["errors"]
    W.gates("S13", by=("G-Sci",))
    W.start("--until-empty").wait(120)
    errs2 = json.loads((g / "shots-log.json").read_text(encoding="utf-8"))["errors"]
    T.check("a later fail verdict takes a finished final back; a new pass brings it back without a new render", j["status"] == "gate" and "G-Sci (failed)" in j["why"] and "G-Sci" in str(errs) and not errs2
            and W.job("S13-lesson-final")["status"] == "done" and len(W.rendered()) == n, (j["status"], j["why"], errs, errs2))
    page = (W.home / "live/render-queue.html").read_text(encoding="utf-8")
    hub = (W.home / "live/index.html").read_text(encoding="utf-8")
    T.check("page + hub link + newest frames", "Last 24 hours" in page and 'href="render-queue.html' in hub and len(list((W.q / "newest").glob("S13-*.png"))) > 2)
    old = W.job("S13-lesson-still")["look_key"][:8]
    W.edit(lambda d: d["trace"]["t-meso"][-1].update(x=-0.29))
    T.check("a verdict is refused once the look changed after the stills", W.gates("S13", by=("G-Art",))[0][0] == 2)
    W.start("--until-empty").wait(120)
    j = W.job("S13-lesson-final")
    log = json.loads((g / "shots-log.json").read_text(encoding="utf-8"))
    T.check("a trace edit sends a finished shot that draws the cell back to the gate, and the shots-log says so", j["status"] == "gate" and "look changed" in j["why"] and any("S13" in e for e in log["errors"]), (j["status"], j["why"], log["errors"]))
    T.check("the stills rendered again by themselves; a verdict on the earlier ones is refused", W.job("S13-lesson-still")["status"] == "done" and W.job("S13-lesson-still")["look_key"][:8] != old and W.gates("S13", by=("G-Art",), look=old)[0][0] == 2)
    W.gates("S13")
    W.start("--until-empty").wait(240)
    log = json.loads((g / "shots-log.json").read_text(encoding="utf-8"))
    T.check("new stills, new passes → the final renders again; the earlier frames are kept in old/", W.job("S13-lesson-final")["status"] == "done" and not log["errors"] and len(list((g / "old").glob("S13-*/frames/*.png"))) == j["total"], (W.job("S13-lesson-final")["why"], log["errors"]))

    W.cmd("--remove", W.job("S13-lesson-final")["id"])
    W.edit(lambda d: d["trace"]["t-meso"][-1].update(x=-0.3))
    W.start("--until-empty").wait(120)
    log = json.loads((g / "shots-log.json").read_text(encoding="utf-8"))
    T.check("the shots-log also tells a changed look when the job was removed", W.job("S13-lesson-final") is None and any("look changed" in e for e in log["errors"]), log["errors"])

    # ---- an edit in the middle of a range, one shot with unreadable data, an open file
    W = World(T.tmp, "edits")
    W.stand(sleep=0.1)
    W.add("draft", "S13", "lesson", None, "--step", "10")
    p = W.start("--until-empty")
    until(lambda: len(W.rendered()) >= 3)
    W.edit(lambda d: d["shots"]["S13"]["segs"][0].update(glow=0.61))
    W.stand()
    p.wait(120)
    cnt = collections.Counter(x.split()[-1] for x in W.rendered())
    T.check("an edit while a range renders: the range is thrown away and rendered with the new look", "the look changed while it rendered" in W.out() and cnt["1"] == 2 and W.job("S13")["status"] == "done", cnt)
    if os.name == "nt":      # Windows does not move a file that another program has open
        W.edit(lambda d: d["shots"]["S13"]["segs"][0].update(glow=0.62))
        with open(next((W.home / "renders/queue/S1E01").rglob("frames/S13/00001.png")), "rb"):
            p = W.start("--until-empty")
            waits = until(lambda: "open" in W.job("S13")["why"] and W.job("S13")["status"] == "blocked")
        p.wait(120)
        T.check("a picture that is open in another program: the shot waits, then goes on; it is not a failure", waits and W.job("S13")["status"] == "done" and not W.job("S13")["total_fails"], W.job("S13"))
        W.edit(lambda d: d["shots"]["S13"]["segs"][0].update(glow=0.63))
        W.add("draft", "S06", "lesson", None, "--step", "30")
        W.cmd("--remove", W.job("S13")["id"])
        with open(next((W.home / "renders/queue/S1E01").glob("*/shots-log.json")), "rb"):
            p = W.start()
            T.check("an open shots-log.json does not stop the other shots", until(lambda: any(" S06 " in x for x in W.rendered())))
        W.cmd("--stop")
        p.wait(60)
    disc = W.shots.with_name("disc.py")
    was = disc.read_bytes()
    p = W.start()
    until(lambda: W.state()["now"].get("state") == "idle")
    disc.unlink()
    lost = until(lambda: "can't be used" in (W.state()["now"].get("why") or ""))
    W.cmd("--stop")
    with contextlib.suppress(subprocess.TimeoutExpired):
        p.wait(30)
    T.check("a file of the render code is missing: the queue pauses and --stop still works", lost and p.returncode == 0, p.returncode)
    p.kill()
    disc.write_bytes(was)
    r = rq.Runner(K.load_shots(W.shots), rq.Store(W.home), X.Sensors(str(W.sens)), ["x"], until_empty=True, live_dir=W.home / "live")
    r.step, give, rq.GIVE_UP = (lambda: (_ for _ in ()).throw(OSError("drive gone"))), rq.GIVE_UP, 2
    with contextlib.redirect_stdout(None):
        code = r.run()
    rq.GIVE_UP = give
    T.check("a drive that stays away: --until-empty ends with an error, not with 'finished'", code == 1 and "drive gone" in W.state()["now"]["why"], (code, W.state()["now"]["why"]))
    bad = W.home / "no-blender.exe"
    bad.write_bytes(b"not a program")
    bad.chmod(0o755)
    W.add("draft", "S04", "lesson", None, "--step", "30")
    good, W.args = W.args, [*W.args[:-1], json.dumps([str(bad)])]
    W.start("--until-empty").wait(60)
    W.args = good
    T.check("a Blender that can't start: the job is parked, the runner ends", W.job("S04")["status"] == "parked" and "could not be started" in W.job("S04")["why"], W.job("S04"))
    W.edit(lambda d: d["shots"]["S08"]["segs"][0].update(f=[0, "no-such-line"]))
    W.add("draft", "S08,S03", "lesson", None, "--step", "30")
    W.start("--until-empty").wait(120)
    T.check("a shot with unreadable data blocks only itself", W.job("S08")["status"] == "blocked" and W.job("S03")["status"] == "done", (W.job("S08")["why"], W.job("S03")["why"]))

    # ---- killed in the middle of a shot
    W = World(T.tmp, "crash")
    W.stand(sleep=0.02)
    W.add("draft", "S13")
    p = W.start()
    until(lambda: len(W.rendered()) >= 25)
    again = W.cmd("--run")
    T.check("a second runner is refused", again[0] == 3 and "another runner" in again[1], again)
    p.kill()
    p.wait()
    time.sleep(0.5)
    n0 = len(W.rendered())
    time.sleep(0.6)
    T.check("the renderer ends with a killed runner", len(W.rendered()) == n0, (n0, len(W.rendered())))
    T.check("--status after a crash says the runner is gone", "crash or a restart" in W.cmd("--status")[1])
    fd = next((W.home / "renders/queue/S1E01").rglob("frames/S13"))
    kept = {q.name: q.stat().st_mtime_ns for q in fd.glob("*.png")}
    anch = {int(f) for q in (fd / "parts").glob("*.json") for f in json.loads(q.read_text(encoding="utf-8"))["anchors"]["frames"]}
    due = {f for c in (W.q / "work").glob("*/commit.json") for f in json.loads(c.read_text(encoding="utf-8"))["frames"]}      # killed while a checked range moves in
    T.check("killed: every kept frame is whole and has its anchors, or its range is noted to be finished", kept and anch <= {int(Path(k).stem) for k in kept} <= anch | due and all(rq.png_problem(fd / k, (96, 54)) is None for k in kept), (len(kept), len(anch), len(due)))
    half = fd / "00003.png"
    half.write_bytes(half.read_bytes()[:40])
    W.stand()
    W.start("--until-empty").wait(120)
    j = W.job("S13")
    cnt = collections.Counter(int(x.split()[-1]) for x in W.rendered())
    keep = {int(Path(k).stem) for k in kept} - {3}
    an = json.loads((fd / "anchors.json").read_text(encoding="utf-8"))
    T.check("resumed: the shot is whole, kept frames were not rendered again, the half-written one was", j["status"] == "done" and all(cnt[f] == 1 for f in keep) and cnt[3] == 2 and set(cnt) == set(range(1, j["total"] + 1))
            and all((fd / k).stat().st_mtime_ns == m for k, m in kept.items() if k != "00003.png"), (j["status"], cnt[3], {f: cnt[f] for f in keep if cnt[f] != 1}))
    T.check("resumed: anchors.json has every frame", len(an["frames"]) == j["total"])
    part = sorted((fd / "parts").glob("*.json"))[-1]
    pj = json.loads(part.read_text(encoding="utf-8"))
    lost = next(iter(pj["anchors"]["frames"]))
    del pj["anchors"]["frames"][lost]
    part.write_text(json.dumps(pj))
    n = len(W.rendered())
    W.add("draft", "S13")
    W.start("--until-empty").wait(120)
    T.check("a frame without its anchors is not finished: it renders again", [x.split()[-1] for x in W.rendered()[n:]] == [lost] and W.job("S13")["status"] == "done", W.rendered()[n:])
    # a silent renderer (no output) must end with a killed runner too
    W.stand(hang=["S05"])
    W.add("draft", "S05")
    p = W.start()
    up = until(lambda: alive(int((W.home / "hang.pid").read_text())))
    p.kill()
    p.wait()
    pid = int((W.home / "hang.pid").read_text())
    T.check("a silent renderer ends with a killed runner", up and until(lambda: not alive(pid), 10), pid)
    if alive(pid):
        os.kill(pid, 9)
    W.cmd("--add", "--cut", "lesson", "--kind", "draft", "--shot", "S05", "--size", "96x54", "--step", "30")
    W.stand()
    W.start("--until-empty").wait(60)
    # a crash between the check of a range and its last move
    key8 = json.loads((fd / "key.json").read_text(encoding="utf-8"))["frame_key"]
    w = W.q / "work" / "deadbeef"
    w.mkdir(parents=True)
    part = next((fd / "parts").glob("*.json"))
    pj = json.loads(part.read_text(encoding="utf-8"))
    nums = sorted(map(int, pj["anchors"]["frames"]))
    os.replace(fd / f"{nums[0]:05d}.png", w / f"{nums[0]:05d}.png")
    part.unlink()
    (w / "commit.json").write_text(json.dumps({"id": "deadbeef", "dir": fd.relative_to(W.home / "renders/queue").as_posix(), "frame_key": key8, "frames": nums, "part": pj}))
    n = len(W.rendered())
    W.add("draft", "S13")
    W.start("--until-empty").wait(120)
    T.check("a range that was checked but not fully moved in is finished, not rendered again", len(W.rendered()) == n and W.job("S13")["status"] == "done" and not w.exists(), (n, len(W.rendered())))

    # ---- pause, temperature, other programs
    W = World(T.tmp, "pause")
    W.stand(sleep=0.02)
    W.add("draft", "S13")
    p = W.start("--until-empty")
    until(lambda: len(W.rendered()) >= 12)
    W.sense(temp=85)
    hot = until(lambda: "too hot" in (W.state()["now"].get("why") or ""))
    n = len(W.rendered())
    W.sense(temp=80)
    time.sleep(0.8)
    still = len(W.rendered())
    W.sense(temp=74)
    cool = until(lambda: len(W.rendered()) > n)
    T.check("over the limit → pause after the range; 80 °C is still a pause; 74 °C → goes on; both in the log", hot and still == n and n % 10 == 0 and cool and "PAUSE GPU too hot" in W.out() and "GO ON" in W.out(), (hot, n, still, cool))
    until(lambda: W.state()["now"].get("state") == "rendering")
    W.stand(sleep=0.3)      # a range long enough to be caught in the middle, also on a busy computer
    k = W.out().count("RENDER ")
    until(lambda: W.out().count("RENDER ") >= k + 2)
    W.sense(temp=90)
    kill = until(lambda: "hard limit 88" in W.out())
    why = until(lambda: "too hot" in (W.state()["now"].get("why") or "") and any("shorter pieces" in w for w in W.state()["now"]["warn"]))
    W.stand(sleep=0.02)
    W.sense(temp=60)
    T.check("88 °C: the range ends at once, the next ones are shorter, and the page says so", kill and why and W.job("S13")["halve"] >= 1 and until(lambda: W.state()["now"].get("state") == "rendering"), (kill, why))
    W.settings(min_free_gb=10 ** 7)
    disk = until(lambda: "GB free" in (W.state()["now"].get("why") or ""))
    W.settings()
    T.check("too little free space → pause, space again → goes on", disk and until(lambda: W.state()["now"].get("state") == "rendering"))
    W.sense(temp=60, others={"photoshop.exe": 8.0})
    busy = until(lambda: "another program" in (W.state()["now"].get("why") or ""))
    W.sense()
    free = until(lambda: W.state()["now"].get("state") == "rendering")
    T.check("another program on the GPU → pause by itself; quiet again → goes on", busy and free, (busy, free))
    n = len(W.rendered())
    W.cmd("--pause", "--now")
    you = until(lambda: W.state()["now"].get("why") == "paused by you")
    T.check("--pause --now stops at once and leaves nothing half-written", you and not list((W.q / "work").glob("*")))
    rc = W.cmd("--stop")[0]
    p.wait(60)
    T.check("--stop ends the runner while it is paused", rc == 0 and p.returncode == 0 and W.state()["now"]["state"] == "off", p.returncode)
    n = len(W.rendered())
    p = W.start("--until-empty")
    held = until(lambda: W.state()["now"].get("why") == "paused by you")      # a busy computer may need a while to start the runner
    time.sleep(0.8)
    now = W.state()["now"].get("why")
    T.check("a pause lasts over a restart until --resume", held and now == "paused by you" and p.poll() is None and len(W.rendered()) == n, (held, now, p.poll(), n, len(W.rendered())))
    W.cmd("--resume")
    p.wait(120)
    T.check("after the pauses the shot is whole", W.job("S13")["status"] == "done" and W.job("S13")["done_frames"] == W.job("S13")["total"])
    W.sense(temp=89)
    W.add("draft", "S08")
    p = W.start("--until-empty")
    until(lambda: "too hot" in (W.state()["now"].get("why") or ""))
    W.sense(temp=None)
    none = until(lambda: "can't be read" in (W.state()["now"].get("why") or ""))
    W.cmd("--stop")
    p.wait(60)
    T.check("no temperature reading → pause, not a blind render", none and not any(" S08 " in x for x in W.rendered()))
    T.check("another program on the GPU at the start → the runner refuses", (W.sense(others={"game.exe": 60}), W.cmd("--run"))[1][0] == 3)

    # ---- RQC: cool-down after a heat pause (fake sensor: heat spike, slow cooling, sensor missing)
    W = World(T.tmp, "cool")
    W.settings(cool_min_s=3)
    W.stand(sleep=0.3)
    W.add("draft", "S13")
    p = W.start("--until-empty")
    until(lambda: len(W.rendered()) >= 2)
    W.sense(temp=90)
    kill = until(lambda: "HEAT PAUSE" in W.out() and "hard limit 88" in W.out())
    W.sense(temp=60)      # the R1b case: 2 s after the kill the GPU reads cool again
    t1 = time.time()
    until(lambda: W.state()["now"].get("cool") and W.state()["now"]["cool"]["left_s"] is not None, 10)
    n, c = len(W.rendered()), W.state()["now"].get("cool") or {}
    time.sleep(max(0, t1 + 2.0 - time.time()))
    held = len(W.rendered()) == n and "too hot" in (W.state()["now"].get("why") or "")
    went = until(lambda: len(W.rendered()) > n, 30)
    gap = time.time() - t1
    rows = [json.loads(x) for x in (W.q / "heat.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()] if (W.q / "heat.jsonl").exists() else []
    T.check("heat spike: 88 °C stops the range; at 60 °C a moment later it still waits the minimum cool-down, then goes on", kill and held and went and gap >= 2.9
            and c.get("cause") == "kill_c" and c.get("peak_c") == 90 and 0 < c.get("left_s", 0) <= 3, (kill, held, went, round(gap, 1), c, W.out()[-500:]))
    T.check("heat log: one line per pause with start, peak, end and wait", len(rows) == 1 and rows[0]["peak_c"] == 90 and rows[0]["cause"] == "kill_c" and rows[0]["cool_s"] >= 3
            and rows[0]["wait_s"] >= rows[0]["cool_s"] and rows[0]["end_c"] == 60 and {"start", "stopped", "end"} <= set(rows[0]) and "HEAT END" in W.out(), rows)
    W.stand(sleep=0.02)
    until(lambda: W.state()["now"].get("state") == "rendering")
    W.sense(temp=85)      # slow cooling: over pause_c, then it takes long to come down
    until(lambda: "too hot" in (W.state()["now"].get("why") or ""))
    n = len(W.rendered())
    W.sense(temp=87)
    time.sleep(1.0)
    W.sense(temp=80)
    time.sleep(3.5)      # longer than cool_min_s, but still over resume_c
    slow = len(W.rendered()) == n and "too hot" in (W.state()["now"].get("why") or "") and W.state()["now"]["cool"]["left_s"] == 0
    W.sense(temp=75)
    time.sleep(0.6)
    slow = slow and len(W.rendered()) == n
    W.sense(temp=74)
    went = until(lambda: len(W.rendered()) > n, 20)
    rows = [json.loads(x) for x in (W.q / "heat.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    T.check("slow cooling: the minimum time alone is not enough, it waits until 74 °C; the peak is the hottest reading", slow and went and len(rows) == 2 and rows[1]["peak_c"] == 87
            and rows[1]["cause"] == "pause_c" and rows[1]["end_c"] == 74 and rows[1]["cool_s"] >= 4, (slow, went, rows[1:]))
    W.cmd("--pause")
    until(lambda: W.state()["now"].get("why") == "paused by you")
    W.stand(sleep=0.3)
    W.cmd("--resume")
    until(lambda: W.state()["now"].get("state") == "rendering")
    W.sense(temp=90)
    until(lambda: "too hot" in (W.state()["now"].get("why") or ""))
    W.sense(temp=None)      # sensor missing in the cool-down
    gone = until(lambda: "can't be read" in (W.state()["now"].get("why") or ""))
    n = len(W.rendered())
    time.sleep(3.5)      # the cool-down time passes while nothing can be read
    blind = len(W.rendered()) == n and "can't be read" in (W.state()["now"].get("why") or "")
    W.sense(temp=60)
    back = until(lambda: len(W.rendered()) > n, 20)
    rows = [json.loads(x) for x in (W.q / "heat.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    T.check("sensor missing: no render while it can't be read, even after the cool-down; back at 60 °C → goes on and the pause is logged", gone and blind and back and len(rows) == 3
            and rows[2]["end_c"] == 60, (gone, blind, back, len(rows)))
    W.stand(sleep=0.3)
    until(lambda: W.state()["now"].get("state") == "rendering")
    W.sense(temp=90)
    until(lambda: "HEAT PAUSE" in W.out()[-2000:] and "too hot" in (W.state()["now"].get("why") or ""))
    W.cmd("--stop")
    p.wait(60)
    W.settings(cool_min_s=20)      # far longer than the runner's own start, also on a slow computer
    W.sense(temp=60)
    h = W.state().get("heat") or {}
    p = W.start("--until-empty")
    held = until(lambda: "too hot" in (W.state()["now"].get("why") or "") and W.state()["now"]["state"] == "paused" and W.state()["now"]["cool"]["left_s"] > 0, 30)
    W.stand(sleep=0.02)
    went = until(lambda: W.state()["now"].get("state") == "rendering", 40)
    early = time.time() - (h.get("stop_t") or time.time())
    W.cmd("--stop")
    p.wait(60)
    T.check("a restart in the cool-down keeps the heat pause and waits the rest of it, then goes on", h.get("stop_t") and held and went and early >= 19.5 and not W.state().get("heat"), (h, held, went, round(early, 1)))
    status = W.cmd("--status")[1]
    T.check("--status tells the heat pauses of the last 24 hours", "4 heat pause(s) in 24 h · hottest 90 °C" in status, status)
    W.settings(cool_min_s=5)
    rq_dir = W.q
    try:
        rq.settings(rq_dir, fake=False)
        floor = False
    except rq.Refuse as e:
        floor = "cool_min_s" in str(e)
    T.check("on the real GPU a cool-down under 60 s is refused (never go on within seconds)", floor and rq.settings(rq_dir, True)["cool_min_s"] == 5 and rq.SETTINGS["cool_min_s"] >= rq.COOL_FLOOR_S)
    T.check("defaults are the owner's RQC.q1 thresholds: pause 82, go on 72, stop at once 86 °C, under the slowdown point", (rq.SETTINGS["pause_c"], rq.SETTINGS["resume_c"], rq.SETTINGS["kill_c"]) == (82, 72, 86))
    import page
    hot = page.render(page.samples()["paused"])
    T.check("page: the cool-down and the heat pauses of the last 24 hours are shown", "Cooling down." in hot and "At least 47 s more, and until 74" in hot and "1 heat pause, hottest 89" in hot, hot[:300])

    # ---- another episode, a published episode (EPT, D-147)
    W = World(T.tmp, "episodes")
    two = W.repo / "content/E/episodes/S1E09"
    shutil.copytree(W.ep, two)
    W.cmd("--add", "--episode", "S1E09", "--cut", "lesson", "--kind", "draft", "--shot", "S13", "--step", "30")
    W.cmd("--add", "--cut", "lesson", "--kind", "draft", "--shot", "S13", "--step", "30")
    W.start("--until-empty").wait(120)
    js = W.state()["jobs"]
    T.check("two episodes in one queue: own ids, own folders, the earlier episode first", {i: j["status"] for i, j in js.items()} == {"S1E09-lesson-S13-lesson-draft": "done", "S1E01-lesson-S13-lesson-draft": "done"}
            and all((W.home / "renders/queue" / e / "lesson-cam_lesson-draft-640x360/clips/S13.mp4").exists() for e in ("S1E01", "S1E09"))
            and js["S1E01-lesson-S13-lesson-draft"]["finished_t"] < js["S1E09-lesson-S13-lesson-draft"]["finished_t"], (W.out()[-600:], js))
    k0 = {i: j["look_key"] for i, j in js.items()}
    p2 = two / "render.json"
    d = json.loads(p2.read_text(encoding="utf-8"))
    d["shots"]["S13"]["segs"][0]["glow"] = 0.71
    p2.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    W.start("--until-empty").wait(120)
    k1 = {i: j["look_key"] for i, j in W.state()["jobs"].items()}
    T.check("an edit in one episode changes the look of that episode's shot only", {i for i in k0 if k0[i] != k1[i]} == {"S1E09-lesson-S13-lesson-draft"}, (k0, k1))
    n = len(W.rendered())
    log = W.home / "renders/queue/S1E09/lesson-cam_lesson-draft-640x360/shots-log.json"
    was = log.read_bytes()
    d["shots"]["S13"]["segs"][0]["glow"] = 0.72
    p2.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    W.settings(settled=["S1E09"])
    W.start("--until-empty").wait(120)
    kept = len(W.rendered()) == n and W.job("S1E09")["status"] == "done" and log.read_bytes() == was
    W.settings()
    W.start("--until-empty").wait(120)
    T.check("a published (settled) episode is never taken back by an edit; without the setting it renders again", kept and len(W.rendered()) > n, (kept, n, len(W.rendered())))
    S9 = K.load_shots(W.shots).of("S1E09")
    fin = [rq.std_size(S9, {"episode": e, "cam": "lesson", "kind": "final", "preview": False}) for e in ("S1E01", "S1E09")]
    T.check("a final is 1080p for S1E01 and 720p for every other episode; --size 1080 is the exception per shot (RS1.q1)", fin == [[1920, 1080], [1280, 720]], fin)
    r = W.cmd("--add", "--episode", "S1E77", "--cut", "lesson", "--kind", "draft")
    T.check("an episode without render.json is refused in plain words", r[0] == 2 and "S1E77 has no render.json" in r[1], r)
    for v in (["s1e01"], ["S1E1x"], [1]):
        (W.home / "bad").mkdir(exist_ok=True); (W.home / "bad/settings.json").write_text(json.dumps({"settled": v}), encoding="utf-8")
        try:
            rq.settings(W.home / "bad", True); v = None
        except rq.Refuse:
            pass
        T.check("a wrong episode id in `settled` is refused", v is not None)
    T.check("published episodes by default: S1E01; the Windows slow mode is switched off by default", rq.SETTINGS["settled"] == ["S1E01"] and rq.SETTINGS["unthrottle"] is True)
    T.check("Windows' slow mode can be switched off for a process (RS1)", X.unthrottle(os.getpid()) is True)

    # ---- failures
    W = World(T.tmp, "fail")
    W.stand(fail=["S08"], fail_once=["S10"], black=["S12"], half={"S13": 5}, half_once=True)
    W.add("draft", "S08,S10,S12,S13,S03", "lesson", None, "--step", "15")
    W.q.joinpath("inbox/zz-bad.json").write_text('{"cut": "lesson", "shot": "S13", "kind": "final", "colour": 1}')
    W.start("--until-empty").wait(240)
    s = {j["shot"]: j["status"] for j in W.state()["jobs"].values()}
    T.check("two failures → parked and the next jobs run; one failure → retried; an all-black shot is parked", s == {"S08": "parked", "S10": "done", "S12": "parked", "S13": "done", "S03": "done"}, (s, W.out()[-900:]))
    T.check("a bad job file is refused with its reason, the queue goes on", "colour" in W.state()["refused"][0]["why"] and (W.q / "refused/zz-bad.json").exists())
    W.stand()
    W.cmd("--retry", W.job("S08")["id"])
    W.start("--until-empty").wait(120)
    T.check("--retry brings a parked job back", W.job("S08")["status"] == "done")
    W.settings(stall_s=1)
    W.stand(hang=["S09"])
    W.add("draft", "S09")
    W.start("--until-empty").wait(120)
    T.check("a renderer that hangs is ended and the job parked", W.job("S09")["status"] == "parked" and "no new frame" in W.job("S09")["why"], W.job("S09")["why"])
    (W.q / "state.json").write_text("{half")
    T.check("a damaged state file: the copy before it is used", "done     " in W.cmd("--status")[1] and W.cmd("--status")[0] == 0)
    W.settings(copy_to=str(W.home / "no-drive/renders"))
    W.stand()
    W.add("draft", "S11", "lesson", None, "--step", "30")
    W.start("--until-empty").wait(120)
    T.check("a missing backup drive is a warning, not a stop", W.job("S11")["status"] == "done" and any("not found" in w for w in W.state()["now"]["warn"]))
    T.check("handoff/queue.json is never made", not any((T.tmp / w / "handoff/queue.json").exists() for w in ("main", "crash", "pause", "cool", "fail", "edits", "inbox")))

    # ---- summary sums
    st = rq.Store(T.tmp / "sum")
    st.base.mkdir(parents=True)
    t = time.time()
    ev = [("render", "", 7200, 3600), ("pause", "hot", 3600, 1800), ("render", "", 900, 0)]
    st.base.joinpath("events.jsonl").write_text("".join(json.dumps({"kind": k, "why": y, "job": "", "t0": t - a, "t1": t - b}) + "\n" for k, y, a, b in ev) + "{half\n")
    fj = {**rq.check_job(SH, {"cut": "lesson", "shot": "S13", "kind": "draft"}, T.tmp), "kind": "final", "status": "queued", "why": "", "total": 300, "done_frames": 100, "wall_s": 500, "timed": 100}
    v = rq.view(SH, st, {"jobs": {"a": fj}, "now": {}}, dict(rq.SETTINGS), at=t)
    T.check("summary: hours rendered, hours idle and why, nights left from the measured s/frame", abs(v["hours"] - 1.25) < 0.01 and abs(v["idle"]["hot"] - 0.5) < 0.01 and abs(v["idle"]["the runner was not running"] - 0.25) < 0.01
            and abs(v["cuts"][0]["nights"] - 200 * 5 / 3600 / 8) < 1e-6 and not v["cuts"][0]["guess"], (v["hours"], v["idle"], v["cuts"]))
    import page
    txt = page.render(page.samples()["full"], True)
    T.check("page: file names and errors are escaped", "<script>x" not in page.render({**page.samples()["full"], "refused": [{"job": "<script>x", "why": "<b>", "at": ""}]}) and "Technical details for S16" in txt)
    print(f"({time.time() - t0:.0f} s)")
    T.done()


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):
        _s.reconfigure(encoding="utf-8", errors="replace")
    main()
