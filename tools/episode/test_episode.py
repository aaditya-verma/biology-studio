"""The two-shot test episode through every episode tool (EPT, D-147): proves the pipeline takes any episode, not only S1E01.
Makes a small copy of the repo in a temporary folder, puts episode S0E00 (fixtures/test_episode/) in it, and runs, as a person would:
  build.py → render_docs.py → video_checks.py → shots.py --check / --plan → the animatic timeline → a stand-in voice (tone bursts, exact word times) →
  rq.py: a draft, gate stills, two gates and 720p finals of both shots → mix → captions → chapters → overlay → renditions → render_check → play_pack → host planner.
No GPU, no Blender, no model: a stand-in renderer writes flat pictures. The real repo is only read; S1E01's episode folder in the copy must come out unchanged.
Usage: python tools/episode/test_episode.py [--keep (leave the folder and print it)] [--only build,look,queue,cut,host] [--debug] [--dry-run]
  --blender [PATH]   on the laptop, queue idle: also renders one small real still per shot (GPU, about a minute)
EDIT: the episode in fixtures/test_episode/; STEPS below."""
import argparse, hashlib, importlib.util, json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; REPO = HERE.parents[1]; FIX = HERE / "fixtures/test_episode"
sys.path.insert(0, str(HERE))
import rtools as R  # noqa: E402
EP, CUT, SHOTS = "S0E00", "lesson", ["T01", "T02"]
STEPS = ("build", "look", "queue", "cut", "host")
BLENDER = r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe"      # EDIT: --blender without a path
HOST_PY = str(Path.home() / "miniconda3/envs/bio/python.exe")      # EDIT: the host kit's own Python (soundfile), when this one has none


def tree(d):
    return {p.relative_to(d).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path(d).rglob("*")) if p.is_file()}


class Work:
    def __init__(self, tmp, debug):
        self.home, self.repo, self.debug = tmp, tmp / "repo/bio-test", debug
        for d in ("tools/episode", "tools/look-dev", "tools/render-queue", "tools/m1b-host", "tools/s1e01-animatic", "tools/live", "tools/scene-check", "content", "assets", "src"):
            if (REPO / d).is_dir():
                shutil.copytree(REPO / d, self.repo / d, ignore=shutil.ignore_patterns("out", "audio", "__pycache__", "node_modules", "renders", "*.blend"))
        self.ep, self.render = self.repo / "content/E/episodes" / EP, self.home / "render" / EP
        self.ep.mkdir(parents=True); self.render.mkdir(parents=True)
        shutil.copy2(FIX / "s0e00_data.py", self.repo / "tools/episode"); shutil.copy2(FIX / "render.json", self.ep)
        (self.repo / "tools/m1b-host/episodes").mkdir(exist_ok=True); shutil.copy2(FIX / "host.json", self.repo / f"tools/m1b-host/episodes/{EP}.json")
        self.env = {k: v for k, v in os.environ.items() if k not in ("BIO_REPO", "BIO_HOME", "R1A_TUNE")} | {"PYTHONUTF8": "1", "BIO_REPO": str(self.repo), "RQ_STANDIN": str(self.home / "standin.json")}
        self.q = ["--home", str(self.home), "--sensors", str(self.home / "sensors.json"), "--live-dir", str(self.home / "live"),
                  "--blender", json.dumps([sys.executable, str(self.repo / "tools/render-queue/standin.py")])]

    def run(self, *a, cwd=None, py=sys.executable):
        r = subprocess.run([py, *map(str, a)], cwd=cwd or self.repo, env=self.env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
        if self.debug:
            print("$", " ".join(map(str, a)), "\n" + r.stdout + r.stderr)
        return r.returncode, r.stdout + r.stderr


def build(T, W):
    c, o = W.run("tools/episode/build.py", "--episode", EP, "--repo", W.repo, "--out", W.ep)
    s = R.jload(W.ep / "script.json", {}); sh = R.jload(W.ep / "shots.json", {})
    T.check("build.py --episode: no errors; the id and title are the episode's own", c == 0 and s.get("episode") == sh.get("episode") == EP and s["title"] == "Test rod", o[-600:])
    T.check("extra fields pass through (a shot's reuse + rows, a line's scene_refs)", sh["shots"][0].get("reuse") == "S1E01/S17" and sh["shots"][1].get("rows") == ["test"] and s["scripts"][CUT][3].get("scene_refs") == ["S-X X1"])
    c, o = W.run("tools/episode/render_docs.py", "--episode", EP, "--out", W.ep)
    docs = "".join((W.ep / n).read_text(encoding="utf-8") for n in ("script.md", "table-read.md", "storyboard.md"))
    T.check("render_docs.py --episode: three docs, nothing of S1E01's own notes in them", c == 0 and docs.count(f"# {EP} Test rod") == 3 and "Gastrulation" not in docs and "teratoma" not in docs, o[-400:])
    c, o = W.run("tools/episode/video_checks.py", "--repo", W.repo, "--episode", EP, "--dry-run")
    T.check("video_checks.py --episode", c == 0, o[-400:])
    c, o = W.run("tools/episode/build.py", "--episode", "S1E03", "--repo", W.repo, "--out", W.home / "s1e03")
    same = {n: R.jload(W.home / "s1e03" / n) == R.jload(W.repo / "content/E/episodes/S1E03" / n) for n in ("script.json", "shots.json", "video-checks.json")} if c == 0 else {}
    T.check("a real second episode: S1E03 rebuilds to exactly the JSON in content/", c == 0 and all(same.values()), (same, o[-400:]))


def voice(W):
    """A stand-in final voice: one tone burst per word at the planned rate, so the word times are exactly known."""
    import numpy as np
    sr, script, lines, times = 44100, R.jload(W.ep / "script.json"), {}, {}
    (W.render / "voice").mkdir(exist_ok=True)
    for i, L in enumerate(script["scripts"][CUT]):
        ws = L["text"].split(); step = 60 / script["wpm"]; x = np.zeros(int((len(ws) * step + 0.3) * sr), dtype=np.float32); w = []
        for k, t in enumerate(ws):
            a, b = 0.15 + k * step, 0.15 + (k + 0.8) * step; n0, n1 = int(a * sr), int(b * sr); tt = np.arange(n1 - n0) / sr
            x[n0:n1] = 0.2 * np.sin(2 * np.pi * (180 + 12 * (k % 5)) * tt) * np.minimum(1, np.minimum(tt, tt[::-1]) / 0.02); w.append([t.strip(".,?!"), round(a, 3), round(b, 3)])
        R.write_wav(W.render / f"voice/{L['id']}.wav", x, sr); d = round(len(x) / sr, 4)
        lines[L["id"]] = {"cut": CUT, "file": f"voice/{L['id']}.wav", "sr": sr, "dur_s": round(d, 3), "text": L["text"], "spoken": L["text"], "seed": 17 + i}
        times[L["id"]] = {"cut": CUT, "w": w, "speech": [w[0][1], w[-1][2]], "measured_s": d, "approx": False}
    R.jsave(W.render / "voice.json", {"spec": 1, "episode": EP, "voice": {"model": "tone bursts (test_episode.py)", "speaker": "none", "description": "test", "seed": 17}, "lines": lines})
    R.jsave(W.render / "timings.json", {"spec": 1, "episode": EP, "method": "ctc", "tool": "test_episode.py (exact by construction)", "lines": times})


def look(T, W):
    S = "tools/look-dev/shots.py"
    c, o = W.run(S, "--check", "--episode", EP)
    T.check("shots.py --check --episode, before any voice exists (planned lengths)", c == 0, o[-600:])
    voice(W)
    d = W.repo / "tools/s1e01-animatic/ep" / EP; d.mkdir(parents=True)
    t = R.jload(W.render / "timings.json"); t["lines"] = {k: dict(v, measured_s=round(v["measured_s"] + 0.1, 4)) for k, v in t["lines"].items()}
    R.jsave(d / "timings.json", dict(t, method="scratch"))      # the animatic's own voice: a little slower than the final one
    c, o = W.run("tools/s1e01-animatic/timeline.py", "--episode", EP, "--preview")
    tl = R.jload(d / "out/timeline.json", {}).get(CUT, {})
    T.check("the animatic timeline: its own folder, S1E01's untouched", c == 0 and [s["id"] for s in tl.get("shots", [])] == SHOTS and not (W.repo / "tools/s1e01-animatic/out/timeline.json").exists(), o[-500:])
    p = W.home / "plan.json"
    c, o = W.run(S, "--plan", p, "--episode", EP, "--cut", CUT, "--cam", "lesson", "--timings", W.render / "timings.json")
    plan = R.jload(p, {})
    T.check("shots.py --plan --episode", c == 0 and [s["id"] for s in plan.get("shots", [])] == SHOTS, o[-500:])
    sys.path.insert(0, str(W.repo / "tools/render-queue"))
    import lookkey as K
    SH = K.load_shots(W.repo / S); key = lambda ep, cut, shot: K.look_key(SH.of(ep), cut, shot, "lesson", 128, 17)
    k0 = [key(EP, CUT, "T01"), key(EP, CUT, "T02"), key("S1E01", "lesson", "S17"), key("S1E01", "lesson", "S18")]
    T.check("look keys: four shots, four keys", len(set(k0)) == 4, k0)
    rj = W.ep / "render.json"; was = rj.read_bytes(); rj.write_text(rj.read_text(encoding="utf-8").replace('"el": 10, "fit": "mid"', '"el": 11, "fit": "mid"'), encoding="utf-8")
    k1 = [key(EP, CUT, "T01"), key(EP, CUT, "T02"), key("S1E01", "lesson", "S17"), key("S1E01", "lesson", "S18")]; rj.write_bytes(was)
    T.check("changing one shot of this episode changes that shot's key only (S1E01's stay)", k1[0] != k0[0] and k1[1:] == k0[1:], (k0, k1))


def queue(T, W):
    Q, tm = "tools/render-queue/rq.py", ["--timings", W.render / "timings.json"]
    (W.home / "render-queue").mkdir(); (W.home / "backup").mkdir()
    R.jsave(W.home / "render-queue/settings.json", {"poll_s": 0.05, "min_free_gb": 0, "gate_min_px": 0, "open_file_s": 1, "copy_to": str(W.home / "backup/renders")})
    R.jsave(W.home / "sensors.json", {"temp": 60, "others": {}, "slowdown": 89})
    R.jsave(W.home / "standin.json", {"log": str(W.home / "frames.log"), "anchors": {"notochord": [0.45, 0.42]}})
    add = lambda kind, *m: W.run(Q, "--add", "--episode", EP, "--cut", CUT, "--kind", kind, *m, *W.q)
    out = [add("draft", "--step", "30"), add("still", *tm), W.run(Q, "--run", "--until-empty", *W.q)]
    js = R.jload(W.home / "render-queue/state.json", {"jobs": {}})["jobs"]
    T.check("render queue: drafts and gate stills of both shots", all(c == 0 for c, _ in out) and len(js) == 4 and all(j["status"] == "done" for j in js.values()), [o[-500:] for _, o in out])
    gates = [W.run(Q, "--gate", s, "--episode", EP, "--cut", CUT, "--look", js[f"{EP}-{CUT}-{s}-lesson-still"]["look_key"][:8], "--by", g, "--verdict", "pass", "--log", "test episode", *W.q)
             for s in SHOTS for g in ("G-Art", "G-Sci")]
    out = [add("final", *tm), W.run(Q, "--run", "--until-empty", *W.q)]
    js = R.jload(W.home / "render-queue/state.json")["jobs"]; fin = [j for j in js.values() if j["kind"] == "final"]
    T.check("finals after both gates: 1280×720 by default", all(c == 0 for c, _ in gates + out) and [j["status"] for j in fin] == ["done"] * 2 and all(j["size"] == [1280, 720] for j in fin), [o[-500:] for _, o in gates + out])
    dirs = sorted(p.parent for p in (W.home / "renders/queue" / EP).glob("*/shots-log.json"))
    big = [d for d in dirs if "1280x720" in d.name and "still" not in d.name]
    T.check("the finals sit in the episode's own folder", len(big) == 1 and all((big[0] / f"clips/{s}.mp4").exists() for s in SHOTS), [d.name for d in dirs])
    T.check("the backup has them in the episode's own folder too", all(any(p.name == f"{s}.mp4" for p in (W.home / "backup/renders" / EP).rglob("*.mp4")) for s in SHOTS))
    W.shots = big[0] if big else None


def cut(T, W):
    r, E = W.render, "tools/episode/"; ep = ["--episode", EP]
    say = lambda name, a, ok=lambda: True: (lambda c, o: T.check(name, c == 0 and ok(), o[-900:]))(*W.run(*a))
    say("mix.py", [E + "mix.py", *ep, "--voice", r / "voice.json", "--timings", r / "timings.json", "--out", r], lambda: (r / f"{CUT}-mix.wav").exists())
    say("captions.py, --episode forgotten: read from the files", [E + "captions.py", "--render", r], lambda: "rolls" in (r / f"{CUT}.vtt").read_text(encoding="utf-8"))
    say("chapters.py", [E + "chapters.py", *ep, "--mix", r / f"{CUT}-mix.json", "--out", r], lambda: "Plate to rod" in (r / f"{CUT}.chapters.vtt").read_text(encoding="utf-8"))
    say("overlay.py: the episode's own label lands on its own spoken word", [E + "overlay.py", *ep, "--cut", CUT, "--render", r, "--shots", W.shots],
        lambda: {x["text"] for x in R.jload(r / "overlay.json")["labels"]} == {"Notochord", "Rolled rod"})
    say("renditions.py", [E + "renditions.py", *ep, "--cut", CUT, "--mix", r / f"{CUT}-mix.wav", "--shots-log", r / "shots-ov/shots-log.json", "--out", r / "publish", "--voice", r / "voice.json",
                          "--timings", r / "timings.json", "--overlay", r / "overlay.json", "--chapters", r / f"{CUT}.chapters.json"])
    m = r / f"publish/manifest-{CUT}-v01.json"
    T.check("every file on the way says which episode it is of", all(R.jload(x).get("episode") == EP for x in (r / f"{CUT}-mix.json", r / "overlay.json", W.shots / "shots-log.json", r / "shots-ov/shots-log.json", m)))
    bad = [W.run(E + n, "--episode", "S1E01", *x) for n, x in (("mix.py", ["--voice", r / "voice.json", "--out", W.home / "no"]), ("captions.py", ["--render", r]), ("chapters.py", ["--mix", r / f"{CUT}-mix.json"]),
           ("overlay.py", ["--cut", CUT, "--render", r, "--shots", W.shots, "--dry-run"]), ("renditions.py", ["--cut", CUT, "--mix", r / f"{CUT}-mix.wav", "--shots-log", r / "shots-ov/shots-log.json", "--out", W.home / "no", "--dry-run"]))]
    T.check("mix, captions, chapters, overlay and renditions refuse the wrong episode", all(c != 0 and "not of one episode" in o for c, o in bad), [o[-200:] for _, o in bad])
    say("render_check.py reads the episode from the manifest", [E + "render_check.py", "--cut", CUT, "--render", r, "--manifest", m], lambda: R.jload(m)["render_check"]["ok"])
    say("render_check.py --sign", [E + "render_check.py", "--manifest", m, "--sign", "test", "--verdict", ",".join(f"{k}=pass" for k in ("MM2", "MM5", "MM6", "MM7", "MM8"))])
    say("publish_copy.py: copied and verified", [E + "publish_copy.py", "--manifest", m, "--to", W.home / "backup/published" / EP], lambda: R.jload(m)["published"])
    say("play_pack.py reads the episode from the manifest", [E + "play_pack.py", "--manifest", m, "--render", r], lambda: any((W.ep / "play").glob("*.json")))
    c, o = W.run(E + "play_pack.py", "--manifest", m, "--render", r, "--episode", "S1E01")
    T.check("play_pack.py refuses the wrong episode", c == 2 and "not S1E01" in o, o[-300:])


def host(T, W):
    py = sys.executable if importlib.util.find_spec("soundfile") else HOST_PY if Path(HOST_PY).is_file() else None
    if not py:
        T.check("host planner: a Python with soundfile (pip install soundfile)", False); return
    c, o = W.run("tools/m1b-host/episode.py", "--episode", EP, "--repo", W.repo, "--timings", W.render / "timings.json", "--voice", W.render / "voice.json", py=py)
    j = R.jload(W.repo / f"tools/m1b-host/out/ep/{EP}/T01-{CUT}-lesson/job.json", {})
    T.check("host planner --episode: its own shots, folder and size; cameras inherited", c == 0 and j.get("episode") == EP and j["video"]["ship"] == [1280, 720] and j["video"]["shots"][0]["lens_mm"] == 60, o[-600:])
    c, o = W.run("tools/m1b-host/episode.py", "--episode", "S1E03", "--repo", W.repo, "--dry-run", py=py)
    T.check("host planner: an episode without a host file is refused in plain words", c != 0 and "S1E03 has no host shots yet" in o, o[-300:])


def real(T, W, blender):
    for s in SHOTS:
        out = W.home / f"real-{s}"
        r = subprocess.run([blender, "-b", "--factory-startup", "-P", str(W.repo / "tools/look-dev/shots.py"), "--", "--episode", EP, "--cut", CUT, "--cam", "lesson", "--shot", s, "--at", "0.8", "--res", "640x360",
                            "--samples", "16", "--engine", "cycles", "--timings", str(W.render / "timings.json"), "--out", str(out)], env=W.env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
        T.check(f"real still of {s} in Blender", any(out.rglob("*.png")), r.stdout[-800:] + r.stderr[-400:])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only"); ap.add_argument("--blender", nargs="?", const=BLENDER)
    for f in ("--keep", "--debug", "--dry-run"):
        ap.add_argument(f, action="store_true")
    a = ap.parse_args(); want = [s for s in STEPS if not a.only or s in a.only.split(",")]
    if a.dry_run:
        print("would run:", ", ".join(want)); return
    R.need("ffmpeg"); T = R.Selftest("test episode"); tmp = Path(tempfile.mkdtemp(prefix="test-episode-"))
    try:
        W = Work(tmp, a.debug); first = tree(W.repo / "content/E/episodes/S1E01")
        for s in STEPS[:1 + STEPS.index(want[-1])]:      # each step needs the ones before it
            t0 = time.time(); globals()[s](T, W); print(f"({s}: {time.time() - t0:.0f} s)", flush=True)
        if a.blender:
            real(T, W, a.blender)
        T.check("S1E01's episode folder is unchanged", tree(W.repo / "content/E/episodes/S1E01") == first)
        if a.keep:
            print("kept:", tmp)
    finally:
        if not a.keep:
            shutil.rmtree(tmp, ignore_errors=True)
    T.done()


if __name__ == "__main__":
    main()
