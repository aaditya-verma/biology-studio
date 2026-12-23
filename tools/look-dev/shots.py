# shots.py - builds and renders the 3D shots of one episode (R1a; --episode, EPT; S1E01 is the default): reads the shot list
# (content/E/episodes/<ep>/shots.json), the state + cameras per shot (render.json) and the word timings, builds each shot segment with scene.py (look) + disc.py (geometry), renders it
# with cam_lesson (16:9) or cam_short (9:16) and writes frames, label anchors and a manifest. Owner doc: tools/look-dev/README.md §6.
# Two modes: system Python = wrapper (plan, checks, starts Blender, encodes, manifest); inside Blender = build + render.
# New look code = a new top-level builder function behind a `build`, seg or cam key: then no finished shot changes its look id (EPT, D-147).
# tools/episode/shots_render.py can call it directly (its contract: --shot --engine --frames A B --res W H --seed --out, PNG 00001.png).
import argparse, hashlib, json, math, os, re, shutil, statistics, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene as S  # noqa: E402

try:
    import bpy
    IN_BLENDER = True
except ImportError:
    IN_BLENDER = False

VERSION = "1.2"      # 1.1 (D16): cam_*.dof_track · 1.2: marked cell tinted to the meso token as it settles (R1b.q6)
HERE = Path(__file__).resolve()
REPO = HERE.parents[2]
STUDIO_HOME = HERE.parents[4]
EPISODE = "S1E01"            # the default; set_episode() / --episode changes it
EP = REPO / "content/E/episodes/S1E01"
SCENES = REPO / "content/E/scenes"
TIMINGS = REPO / "tools/s1e01-animatic/timings.json"      # animatic voice; R1b passes its own with --timings
# EDIT: defaults
BLENDER = r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe"
OUT = STUDIO_HOME / "renders" / "r1a"
FPS = 30
SAMPLES = {"cycles": 128, "eevee": 64}
SAMPLES_PREVIEW = {"cycles": 32, "eevee": 16}
RES = {"lesson": {"720": (1280, 720), "1080": (1920, 1080)}, "short": {"720": (720, 1280), "1080": (1080, 1920)}}
LENS = 60.0
FSTOP = 0.10                # EDIT: macro depth of field at this scene scale
SHARE = (0.45, 0.60)        # subject share of frame height (R1a framing rule)
N_STREAM = 6                # cells in the midline stream (S14)
HOLD = 0.5                  # no camera move in a label's first 0.5 s (visual-style §8)
AT = {"lesson": (0.5, 0.46), "short": (0.5, 0.50)}        # EDIT: where the subject's centre sits (share of width, height from the top)
# EDIT: Cycles path settings (the look needs few bounces; every extra one costs time)
CYCLES = {"adaptive_threshold": 0.08, "max_bounces": 4, "diffuse_bounces": 2, "glossy_bounces": 2, "transmission_bounces": 2, "transparent_max_bounces": 20}
PATTERN = {"epi": "dots", "ecto": "dots", "meso": "diag", "endo": "horiz", "hypo": "vert"}
# label text -> the spoken word it lands on (as tools/s1e01-animatic/shots.mjs LABELS)
WORD = {"Germ layers": "germ", "Epiblast": "epiblast", "Hypoblast": "hypoblast", "Primitive streak": "streak", "Marked cell": "marked|cell",
        "Endoderm": "endoderm", "Mesoderm": "mesoderm", "Ectoderm": "ectoderm", "Primitive node": "node", "Notochord": "notochord",
        "Nucleus pulposus": "nucleus"}
LAYERS = {"epi": ["EpiCells", "Epi"], "meso": ["MesoCells", "Meso", "MesoR"], "endo": ["EndoCells", "Endo", "EndoR"], "hypo": ["HypoCells", "Hypo", "HypoB"], "noto": ["NotoCells"]}
MARKED_TINT, MARKED_TINT_IN = "meso", "mesoderm"      # EDIT (R1b.q6, D-129 e): the marked cell turns to this token as it settles in this layer; None = stays grey (ctx)


# Blender directions of the body axes (adult segment: standing upright, its back toward -y)
AXES = {"embryo": (("cranial", (0, 1, 0)), ("dorsal", (0, 0, 1)), ("left", (-1, 0, 0))), "adult": (("cranial", (0, 0, 1)), ("dorsal", (0, -1, 0)), ("left", (-1, 0, 0)))}


ADULT_BUILDS = {"adult_disc", "disc_core"}      # EDIT: builders that show a standing adult (body axes, no embryo millimetre scale)
EXTRA_LAYERS = {}                  # EDIT: builder → {layer: [object names]} for the graded layers only that builder has (as LAYERS; an edit to LAYERS changes every look id)


def jload(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def set_episode(ep):
    """Point this module at one episode: its data folder and its animatic voice (S1E01's lies in the animatic folder itself)."""
    global EPISODE, EP, TIMINGS
    if not re.fullmatch(r"S\d+E\d+", ep or ""):
        raise SystemExit(f"[r1a] FAILED: --episode {ep!r}: like S1E03")
    EPISODE, EP = ep, REPO / "content/E/episodes" / ep
    TIMINGS = REPO / "tools/s1e01-animatic" / ("" if ep == "S1E01" else f"ep/{ep}") / "timings.json"


def cuts():
    """The cuts this episode has, in the fixed order"""
    sc = jload(EP / "script.json")["scripts"]
    return [c for c in ("lesson", "general", "short") if sc.get(c)]


# ------------------------------------------------------------------------------------------------------------- timing + plan
def timeline(cut, timings=None):
    """[{id, start, end, dur, frames, lines:[{id, s, e, words}]}] for one cut, in edit order, from script.json + word timings.
    Shots are cut at the whole frames nearest to their start and end on the cut's timeline (not each length rounded on its own),
    so in the finished cut the picture is never more than half a frame from the sound."""
    sc = jload(EP / "script.json")["scripts"][cut]
    T = {} if not timings and EPISODE != "S1E01" and not TIMINGS.is_file() else jload(timings or TIMINGS)["lines"]      # a new episode has planned lengths until its animatic voice is made
    shots, t = [], 0.0
    for ln in sc:
        m = T.get(ln["id"])
        d = m["measured_s"] if m else ln["_dur"]
        if not shots or shots[-1]["id"] != ln["shot"]:
            shots.append({"id": ln["shot"], "start": t, "lines": []})
        shots[-1]["lines"].append({"id": ln["id"], "s": t, "e": t + d, "words": [[w, t + a, t + b] for w, a, b in (m or {}).get("w", [])], "text": ln["text"]})
        t += d + ln["hold"]
        shots[-1].update(end=t, dur=t - shots[-1]["start"])
    for s in shots:
        s["frames"] = max(1, round(s["end"] * FPS) - round(s["start"] * FPS))
    return shots


def shot_info(cut, shot, timings=None):
    s = next((x for x in timeline(cut, timings) if x["id"] == shot), None)
    if s is None:
        return None
    meta = next(x for x in jload(EP / "shots.json")["shots"] if x["id"] == shot)
    labels = meta.get("labels_general", meta["labels"]) if cut == "general" else meta["labels"]
    words = [w for ln in s["lines"] for w in ln["words"]]
    on = {}
    word = {**WORD, **(jload(EP / "render.json").get("words", {}) if (EP / "render.json").is_file() else {})}      # an episode's own labels: render.json `words`
    for lb in labels:
        rx = re.compile(word.get(lb, "$^"), re.I)
        w = next((w for w in words if rx.search(w[0])), None)
        on[lb] = round(w[1] - s["start"], 3) if w else None      # None = not spoken in this shot (named before, or shown by state)
    s.update(meta=meta, labels=labels, onset=on)
    return s


def shot_spec(cut, shot):
    R = jload(EP / "render.json")["shots"]
    return R.get(f"{shot}_{cut}") or R.get(shot)


def build_of(shot, spec):
    """Which builder function makes this shot: render.json `build`; none = the embryo disc (S1E01's S18 is older than the key)"""
    return spec.get("build") or ("adult_disc" if EPISODE == "S1E01" and shot == "S18" else "embryo")


def scene_files():
    """The scene JSONs this episode's shots read"""
    segs = [g for s in jload(EP / "render.json")["shots"].values() for g in s.get("segs", [])]
    return [SCENES / f"{n}.json" for n in sorted({"sc-E00.01.04", *(g["scene"] for g in segs if g.get("scene"))})]


def share_key(f, info):
    """A segment/state time: a share of the shot, or a line id = the moment that line starts"""
    if isinstance(f, str):
        ln = next(x for x in info["lines"] if x["id"] == f)
        return (ln["s"] - info["start"]) / info["dur"]
    return f


def shots_of(cut):
    return [s["id"] for s in timeline(cut) if shot_spec(cut, s["id"])]


def cams_of(cut):
    return ["short"] if cut == "short" else ["lesson", "short"]


# ------------------------------------------------------------------------------------------------------------------- checks
def check(timings=None):
    """Data rules for render.json: every 3D shot covered in every cut, segments tile the shot, two cameras, one move per camera,
    subject share 45-60 %, marked-cell shots carry a trace + an exaggeration, tags present."""
    errs = []
    R = jload(EP / "render.json")
    meta = {s["id"]: s for s in jload(EP / "shots.json")["shots"]}
    for cut in cuts():
        for s in timeline(cut, timings):
            m = meta[s["id"]]
            spec = shot_spec(cut, s["id"])
            if not spec:
                if m["kind"].startswith("3D") or m["kind"] in ("check", "host+3D"):
                    errs.append(f"{cut} {s['id']}: 3D shot without a render.json entry")
                continue
            info = shot_info(cut, s["id"], timings)
            at = 0.0
            for i, g in enumerate(spec["segs"]):
                a, b = (share_key(x, info) for x in g["f"])
                if abs(a - at) > 1e-6 or b <= a:
                    errs.append(f"{cut} {s['id']} seg {i}: starts at {a}, expected {at}")
                at = b
                for cam in cams_of(cut):
                    c = cam_of(g, cam)
                    moves = [k for k in ("fill", "az", "el", "pan") if isinstance(c.get(k), list) and c[k][0] != c[k][1]]
                    if len(moves) > 1:
                        errs.append(f"{cut} {s['id']} seg {i} {cam}: {len(moves)} camera moves ({', '.join(moves)})")
                    for v in (c["fill"] if isinstance(c["fill"], list) else [c["fill"]]):
                        if not SHARE[0] <= v <= SHARE[1] and not c.get("why"):
                            errs.append(f"{cut} {s['id']} seg {i} {cam}: subject share {v} outside {SHARE} without a reason (why)")
                if g.get("cell") and not any(x["what"].startswith("marked cell") for x in m.get("exaggerations", [])):
                    errs.append(f"{s['id']}: marked cell drawn larger, but shots.json lists no exaggeration")
            if abs(at - 1) > 1e-6:
                errs.append(f"{cut} {s['id']}: segments end at {at}, not 1")
            if not m.get("tag") and m["kind"] != "endcard":      # SS7: the sheet has no tag field set; the overlay step adds it
                errs.append(f"{s['id']}: no honesty tag")
    follows = EPISODE == "S1E01" or any(g.get("cell") is not None or '"entry"' in json.dumps(g.get("ring")) for s in R["shots"].values() for g in s.get("segs", []))
    for t in ("t-meso",) if follows else ():
        if t not in R.get("trace", {}):
            errs.append(f"trace {t} missing (N4)")
    # camera easing: never backwards, no lurch, moving before a late label, still in each label's first 0.5 s
    for cut in cuts():
        for s in timeline(cut, timings):
            spec = shot_spec(cut, s["id"])
            if not spec:
                continue
            info = shot_info(cut, s["id"], timings)
            ons = [v for v in info["onset"].values() if v is not None]
            for i, g in enumerate(spec["segs"]):
                a_, b_ = (share_key(x, info) for x in g["f"])
                n, t0 = round(b_ * info["frames"]) - round(a_ * info["frames"]), round(a_ * info["frames"]) / FPS
                pr = move_progress(n, t0, FPS, ons)
                if i and any(o <= a_ * info["dur"] < o + HOLD for o in ons):
                    errs.append(f"{cut} {s['id']} seg {i}: cuts inside a label's first {HOLD} s")
                if any(cam_of(g, cm).get("follow") for cm in cams_of(cut)):
                    for o in ons:
                        q_ = [track(g.get("day", 17), min(1, max(0, (o + x * HOLD - a_ * info["dur"]) / ((b_ - a_) * info["dur"])))) for x in (0, 0.5, 1)]
                        if a_ * info["dur"] <= o < b_ * info["dur"] and max(q_) - min(q_) > 1e-9:
                            errs.append(f"{cut} {s['id']} seg {i}: the following camera moves in a label's first {HOLD} s")
                moving = any(isinstance(cam_of(g, cm).get(k), list) and cam_of(g, cm)[k][0] != cam_of(g, cm)[k][1] for cm in cams_of(cut) for k in ("fill", "az", "el", "pan"))
                if not moving:      # a still camera has no easing to judge, whatever the voice timing
                    continue
                mid_ = [o for o in ons if o - 0.25 > t0 + 2 and o < t0 + n / FPS]
                if mid_ and pr[int((min(mid_) - 0.25 - t0) * FPS)] < 0.4 * (min(mid_) - t0) / (n / FPS):
                    print(f"WARN {cut} {s['id']} seg {i}: the camera does most of its move after a late label")      # taste, not an error: the final voice decides
                if n > 30 and pr[1] - pr[0] > 0.8 / n:
                    errs.append(f"{cut} {s['id']} seg {i}: camera starts with a jerk (no slow-in)")
                dv = [y - x for x, y in zip(pr, pr[1:])]
                free = sum(1 for k in range(n) if not any(o - 0.25 <= t0 + k / FPS <= o + HOLD + 0.3 for o in ons)) or 1
                if min(dv, default=0) < 0 or max(dv, default=0) > 3.0 / free:
                    errs.append(f"{cut} {s['id']} seg {i}: camera easing runs backwards or lurches (peak {max(dv) * free:.1f}x)")
                for o in ons:
                    k = [pr[j] for j in range(n) if o <= t0 + j / FPS <= o + HOLD]
                    if k and max(k) - min(k) > 1e-9:
                        errs.append(f"{cut} {s['id']} seg {i}: camera moves in a label's first {HOLD} s")
    return errs


def cam_of(seg, cam):
    """cam_short defaults to cam_lesson (same scene state, two framings); its own keys win"""
    base = dict(seg["cam_lesson"]) if "cam_lesson" in seg else {}
    if cam == "short":
        base = {**base, **({"fill": 0.45} if base and "fill" not in seg.get("cam_short", {}) else {}), **seg.get("cam_short", {})}
        if "at" not in seg.get("cam_short", {}):
            base.pop("at", None)
    return base


# ------------------------------------------------------------------------------------------------------------------ wrapper
def parse(argv):
    p = argparse.ArgumentParser(description="3D shot builder (R1a)")
    p.add_argument("--episode", default="S1E01", help="S1E01 (default), S1E03, … = a folder of content/E/episodes")
    p.add_argument("--shot", "--only", dest="shot", default="all", help="S13 or S03,S13 or all")
    p.add_argument("--cut", default="lesson", choices=["lesson", "general", "short"])
    p.add_argument("--cam", default=None, choices=["lesson", "short"])
    p.add_argument("--engine", default="cycles", choices=["cycles", "eevee"])
    p.add_argument("--frames", nargs="+", default=None, help="A B (1-based, inside the shot)")
    p.add_argument("--at", default=None, help="stills at these shares of the shot, e.g. 0.1,0.9")
    p.add_argument("--res", nargs="+", default=["720"], help="720 | 1080 | W H")
    p.add_argument("--samples", type=int, default=None)
    p.add_argument("--seed", type=int, default=17)
    p.add_argument("--step", type=int, default=1)
    p.add_argument("--out", default=None, help="frames folder (direct mode) or output root (wrapper)")
    p.add_argument("--timings", default=None)
    p.add_argument("--preview", action="store_true", help="half size, few samples")
    p.add_argument("--probe", action="store_true", help="stills only: layer masks + the D-118 grade check")
    p.add_argument("--debug", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--check", action="store_true", help="validate render.json, render nothing")
    p.add_argument("--plan", default=None, help="write a shots_render.py plan for --cut/--cam to this file")
    p.add_argument("--blender", default=BLENDER)
    return p.parse_args(argv)


def wanted(a, n_all):
    """frame numbers to render (1-based, inside the shot); a range outside the shot is an error, never a silent partial render"""
    if a.at:
        if not all(0 <= float(x) <= 1 for x in a.at.split(",")):
            raise SystemExit(f"[r1a] FAILED: --at {a.at}: shares of the shot, 0..1")
        return sorted({min(n_all, max(1, round(float(x) * (n_all - 1)) + 1)) for x in a.at.split(",")})
    f0, f1 = (int(a.frames[0]), int(a.frames[-1])) if a.frames else (1, n_all)
    if not 1 <= f0 <= f1 <= n_all:
        raise SystemExit(f"[r1a] FAILED: --frames {f0} {f1} is outside the shot (1..{n_all})")
    return list(range(f0, f1 + 1, a.step))


def size_of(a, cam):
    if len(a.res) == 2:
        w, h = int(a.res[0]), int(a.res[1])
    elif "x" in a.res[0]:
        w, h = map(int, a.res[0].split("x"))
    else:
        w, h = RES[cam][a.res[0]]
    if a.preview:
        w, h = w // 4 * 2, h // 4 * 2
    return w, h


def text_bytes(p):
    """file content without line-ending differences (git may check files out with CRLF)"""
    return Path(p).read_bytes().replace(b"\r\n", b"\n")


def code_hash():
    h = hashlib.sha256()
    for f in ("shots.py", "scene.py", "disc.py"):
        h.update(text_bytes(HERE.parent / f))
    return h.hexdigest()


def scene_hash(shot, cut, cam, settings, timings=None):
    """everything that changes the picture: code, shot data, script + word timings (length, label onsets), tuning overrides, settings"""
    h = hashlib.sha256(code_hash().encode() + os.environ.get("R1A_TUNE", "").encode())
    for f in (EP / "shots.json", EP / "render.json", EP / "script.json", Path(timings or TIMINGS), *scene_files()):
        h.update(text_bytes(f) if Path(f).is_file() else b"-")
    h.update(json.dumps([shot, cut, cam, settings], sort_keys=True).encode())
    return h.hexdigest()


def encode(frames, mp4, fps):
    lst = mp4.with_suffix(".txt")
    lst.write_text("".join(f"file '{p.as_posix()}'\nduration {1 / fps:.6f}\n" for p in frames) + f"file '{frames[-1].as_posix()}'\n", encoding="utf-8")
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c:v", "libx264", "-preset", "veryfast",
                        "-crf", "20", "-pix_fmt", "yuv420p", "-r", str(fps), str(mp4)], capture_output=True, text=True)
    lst.unlink(missing_ok=True)
    if r.returncode:
        print("[r1a] ffmpeg FAILED:", r.stderr[-500:], flush=True)
        return None
    return {"file": mp4.name, "bytes": mp4.stat().st_size, "sha256": S.sha256(mp4), "fps": fps, "codec": "libx264 veryfast crf 20"}


def wrapper(a):
    set_episode(a.episode)
    if not (EP / "render.json").is_file():
        print(f"[r1a] FAILED: {a.episode} has no render.json yet ({EP}): its shots are not set up for 3D")
        return 2
    if a.timings and not Path(a.timings).is_file():
        print(f"[r1a] FAILED: timings file not found: {a.timings}")
        return 2
    try:
        size_of(a, "lesson")
        _ = [float(x) for x in a.at.split(",")] if a.at else [int(x) for x in a.frames or []]
        if len(a.res) > 2 or len(a.frames or [0]) > 2:
            raise ValueError
    except (ValueError, KeyError):
        print("[r1a] FAILED: --res is 720, 1080, WxH or W H; --at is numbers 0..1 with commas; --frames is A B")
        return 2
    errs = check(a.timings)
    if not a.check:      # a problem in another cut does not stop this one
        errs = [e for e in errs if e.split()[0] not in {"lesson", "general", "short"} - {a.cut}]
    for e in errs:
        print("FAIL", e)
    if a.check or errs:
        print(f"[r1a] check: {len(errs)} error(s)" if errs else "[r1a] check PASS")
        return 1 if errs else 0
    ids = shots_of(a.cut) if a.shot == "all" else a.shot.split(",")
    cams = [a.cam] if a.cam else cams_of(a.cut)
    bad = [i for i in ids if not shot_spec(a.cut, i) or i not in [s["id"] for s in timeline(a.cut, a.timings)]]
    if bad:
        print(f"[r1a] FAILED: not rendered shots of the {a.cut} cut: {', '.join(bad)} (known: {', '.join(shots_of(a.cut))})")
        return 2
    if not 1 <= a.step <= FPS:
        print(f"[r1a] FAILED: --step must be 1..{FPS}")
        return 2
    if a.plan:
        if a.engine != "cycles" or a.step != 1 or a.preview or a.at or a.frames or a.probe:
            print("[r1a] FAILED: --plan is for full Cycles finals; it takes --cut --cam --shot --res --samples --seed --timings only")
            return 2
        smp = a.samples or SAMPLES["cycles"]
        cam = a.cam or ("short" if a.cut == "short" else "lesson")
        w, h = size_of(a, cam)
        cmd = ["{blender}", "-b", "--factory-startup", "-noaudio", "--python-exit-code", "1", "-P", "{script}", "--", "--shot", "{shot}", "--cut", a.cut, "--cam", cam,
               "--engine", "cycles", "--frames", "{first}", "{last}", "--res", "{w}", "{h}", "--samples", str(smp), "--seed", "{seed}", "--out", "{out}"]
        cmd += ["--timings", str(Path(a.timings).resolve())] if a.timings else []
        cmd += ["--episode", EPISODE] if EPISODE != "S1E01" else []
        plan = {"cut": a.cut, "fps": FPS, "size": [w, h], "preview_scale": 0.5, "engines": {"cycles": {"cmd": cmd, "version_cmd": [a.blender, "--version"]}},
                **({"episode": EPISODE} if EPISODE != "S1E01" else {}), "shots": [{"id": i, "engine": "cycles", "frames": [1, shot_info(a.cut, i, a.timings)["frames"]], "seed": a.seed,
                           "settings": {"samples": smp, "cam": f"cam_{cam}", "code_sha256": code_hash(),
                                        "scene_hash": scene_hash(i, a.cut, cam, {"engine": "cycles", "res": [w, h], "samples": smp, "seed": a.seed}, a.timings)}, "args": {"blender": a.blender, "script": str(HERE)}} for i in ids]}
        if not a.dry_run:
            Path(a.plan).write_text(json.dumps(plan, indent=1), encoding="utf-8")
        n = sum(s["frames"][1] for s in plan["shots"])
        print(f"[r1a] plan: {len(ids)} shots, {n} frames ({n / FPS:.1f} s) -> {a.plan}")
        return 0
    out = Path(a.out or OUT).resolve()
    if REPO == out or REPO in out.parents:
        print(f"[r1a] FAILED: --out {out} is inside the repo; render outputs never go in the repo")
        return 2
    if not a.dry_run and not a.at and not shutil.which("ffmpeg"):
        print("[r1a] FAILED: ffmpeg not on PATH")
        return 2
    rc = 0
    for cam in cams:
        for sid in ids:
            info = shot_info(a.cut, sid, a.timings)
            if info is None or not shot_spec(a.cut, sid):
                print(f"[r1a] FAILED: {sid} is not a rendered shot of the {a.cut} cut")
                rc = 2
                continue
            w, h = size_of(a, cam)
            smp = a.samples or (SAMPLES_PREVIEW if a.preview else SAMPLES)[a.engine]
            kind = "stills" if a.at else "clip"
            rd = out / kind / f"{a.cut}-{sid}-{cam}-{a.engine}-{min(w, h)}p"
            cmd = [a.blender, "-b", "--factory-startup", "-noaudio", "--python-exit-code", "1", "-P", str(HERE), "--", "--shot", sid, "--cut", a.cut, "--cam", cam,
                   "--engine", a.engine, "--res", str(w), str(h), "--samples", str(smp), "--seed", str(a.seed), "--step", str(a.step), "--out", str(rd / "frames")]
            cmd += ["--frames", *a.frames] if a.frames else []
            cmd += ["--at", a.at] if a.at else []
            cmd += ["--timings", a.timings] if a.timings else []
            cmd += ["--episode", EPISODE] if EPISODE != "S1E01" else []
            cmd += [f for f, on in (("--debug", a.debug), ("--probe", a.probe)) if on]
            need = len(wanted(a, info["frames"]))      # checks the range before anything is deleted
            print(f"[r1a] {a.cut} {sid} cam_{cam} {a.engine} {w}x{h} {smp} spp · {info['dur']:.1f} s = {info['frames']} frames", flush=True)
            if a.dry_run:
                print("[r1a] dry-run:", subprocess.list2cmdline(cmd), flush=True)
                continue
            if rd.exists():
                shutil.rmtree(rd)
            (rd / "frames").mkdir(parents=True)
            base, samp = S.vram_used(), S.VramSampler()
            samp.start()
            t0 = time.perf_counter()
            p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
            tail = []
            for line in p.stdout:
                tail = (tail + [line.rstrip()])[-25:]
                if a.debug or line.startswith("[r1a]"):
                    print(line.rstrip(), flush=True)
            code = p.wait()
            samp.stop.set()
            samp.join(2)
            frames = sorted((rd / "frames").glob("[0-9]*.png"))
            if code or len(frames) != need:
                print(f"[r1a] FAILED {sid} {cam}: Blender exit {code}, {len(frames)} of {need} frames\n" + "\n".join(tail), flush=True)
                rc = 1
                continue
            inner = jload(rd / "frames" / "blender.json")
            enc = encode(frames, rd / f"{a.cut}-{sid}-{cam}.mp4", FPS // a.step) if not a.at else None
            rc = rc or (0 if a.at or enc else 3)
            settings = {"engine": a.engine, "res": [w, h], "fps": FPS, "step": a.step, "samples": smp, "seed": a.seed, "preview": a.preview, "grade": S.GRADE}
            man = {"step": "R1a", "episode": EPISODE, "cut": a.cut, "shot": sid, "cam": f"cam_{cam}", "tool": "tools/look-dev/shots.py", "tool_version": VERSION,
                   "written": time.strftime("%Y-%m-%d %H:%M:%S %z"), "scene_hash": scene_hash(sid, a.cut, cam, settings, a.timings), "code_sha256": code_hash(),
                   "settings": settings, "timings": str(a.timings or f"{TIMINGS.relative_to(REPO).as_posix()} (animatic voice)"), "gpu": S.gpu_info(),
                   "ffmpeg": S.sh(["ffmpeg", "-version"]).splitlines()[0], "wall_s": round(time.perf_counter() - t0, 1),
                   "vram_peak_mib": samp.peak, "vram_idle_mib": base, "blender": inner, "video": enc,
                   "frame_files": {f.name: S.sha256(f) for f in frames} if a.at else len(frames)}
            (rd / "manifest.json").write_text(json.dumps(man, indent=1, ensure_ascii=False), encoding="utf-8")
            print(f"[r1a] DONE {sid} cam_{cam}: {len(frames)} frames · {inner['timing']['median_s']} s/frame · share {inner['share_range']} · wall {man['wall_s']} s", flush=True)
    return rc


# ----------------------------------------------------------------------------------------------------------- inside Blender
def track(v, f, default=0.0):
    """A state value at segment share f: number | [a, b] (eased) | [[f, v], ...] (eased between keys)"""
    if v is None:
        return default
    if isinstance(v, (int, float)):
        return float(v)
    if not isinstance(v[0], list):
        v = [[0, v[0]], [1, v[1]]]
    if f <= v[0][0]:
        return float(v[0][1])
    for (a, x), (b, y) in zip(v, v[1:]):
        if f <= b:
            t = (f - a) / max(1e-9, b - a)
            return x + (y - x) * t * t * (3 - 2 * t)
    return float(v[-1][1])


def days_in(v):
    return [float(v)] if isinstance(v, (int, float)) else [float(x[1]) for x in v] if isinstance(v[0], list) else [float(x) for x in v]


def move_progress(n, t0, fps, onsets):
    """Camera progress 0..1 per frame of a segment: eased, and standing still in every label's first 0.5 s"""
    if n <= 1:
        return [0.0]
    w = []
    for i in range(n):
        t, u = t0 + i / fps, i / (n - 1)
        v = math.sin(math.pi * min(1, max(0, u))) ** 0.5 * 0.9 + 0.02         # slow in, slow out
        for o in onsets:
            if o - 0.25 <= t < o:
                v *= (o - t) / 0.25                                       # ease to a stop before the label lands
            elif o <= t <= o + HOLD + 0.02:
                v = 0.0
            elif o + HOLD < t <= o + HOLD + 0.3:
                v *= max(0.0, (t - o - HOLD) / 0.3)
        w.append(max(0.0, v))
    c, out = 0.0, []
    for v in w:
        out.append(c)
        c += v
    tot = out[-1] or 1.0
    return [x / tot for x in out]


def blender_main(a):
    import numpy as np
    from mathutils import Matrix, Vector
    from bpy_extras.object_utils import world_to_camera_view
    import disc as D

    set_episode(a.episode)
    cam_id = a.cam or ("short" if a.cut == "short" else "lesson")
    info = shot_info(a.cut, a.shot, a.timings)
    spec = shot_spec(a.cut, a.shot)
    if info is None or spec is None:
        raise SystemExit(f"[r1a] FAILED: {a.shot} is not a rendered shot of the {a.cut} cut")
    build = build_of(a.shot, spec)
    R = jload(EP / "render.json")
    w, h = size_of(a, cam_id)
    n_all = info["frames"]
    want = wanted(a, n_all)
    out = Path(a.out).resolve()
    if REPO == out or REPO in out.parents:
        raise SystemExit(f"[r1a] FAILED: --out {out} is inside the repo; render outputs never go in the repo")
    out.mkdir(parents=True, exist_ok=True)
    log = lambda *m: print("[r1a]", *m, flush=True)  # noqa: E731
    s = {"engine": a.engine, "samples": a.samples or (SAMPLES_PREVIEW if a.preview else SAMPLES)[a.engine], "seed": a.seed, "debug": a.debug}
    anchors, times, shares, probes, tris = {}, [], [], {}, 0
    meta_out = {}
    for gi, seg in enumerate(spec["segs"]):
        sa, sb = (share_key(x, info) for x in seg["f"])
        g0, g1 = round(sa * n_all) + 1, round(sb * n_all)
        mine = [f for f in want if g0 <= f <= g1]
        if not mine:
            continue
        for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.curves, bpy.data.lights, bpy.data.cameras):
            for x in list(coll):
                coll.remove(x)
        scene = bpy.context.scene
        for x in list(bpy.data.collections):
            bpy.data.collections.remove(x)
        subj, env = bpy.data.collections.new("Subject"), bpy.data.collections.new("Environment")
        scene.collection.children.link(subj)
        scene.collection.children.link(env)
        c = cam_of(seg, cam_id)
        n = g1 - g0 + 1
        ons = [v for v in info["onset"].values() if v is not None]
        prog = move_progress(n, (g0 - 1) / FPS, FPS, ons)
        # EDIT: a new kind of shot = its own function + one `elif build == "…"` here (never an edit inside embryo_seg): then no other shot's look id changes
        if build == "adult_disc":
            built = adult_disc(scene, subj, seg)
        elif build == "disc_core":
            built = embryo_seg(scene, subj, seg, R, D, info, (sa, sb), a.seed) if seg.get("scene") else disc_core(scene, subj, seg)      # a segment with a scene file = the embryo, cut to before the disc (S1E03 SS6)
        elif build != "embryo":
            raise SystemExit(f"[r1a] FAILED: {a.shot}: no builder {build!r}")
        else:
            built = embryo_seg(scene, subj, seg, R, D, info, (sa, sb), a.seed)
        upd, fit_pts, anchor_pts, focus_of, unit = built
        # ---- camera: direction, then distance solved so the subject's projected height = the wanted share
        cd = bpy.data.cameras.new("Cam")
        cd.lens, cd.sensor_width, cd.sensor_fit = LENS, 36.0, "AUTO"
        cam = bpy.data.objects.new("Cam", cd)
        scene.collection.objects.link(cam)
        scene.camera = cam
        scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = w, h, 100
        cx, cy = c.get("at", AT[cam_id])
        cd.shift_x, cd.shift_y = (0.5 - cx) * w / max(w, h), (cy - 0.5) * h / max(w, h)
        pair = lambda k, d=None: (lambda v: v if isinstance(v, list) else [v, v])(c.get(k, d))  # noqa: E731
        az, el, fill, pan = pair("az"), pair("el"), pair("fill"), pair("pan", 0.0)
        fdays = days_in(seg.get("day", 17))
        fit_day = max(fdays)
        panpts = [fit_pts(c.get("fit", "section"), fit_day, p) for p in pan]

        def direction(q):
            A, E = math.radians(az[0] + (az[1] - az[0]) * q), math.radians(el[0] + (el[1] - el[0]) * q)
            return Vector((-math.sin(A) * math.cos(E), math.cos(A) * math.cos(E), math.sin(E)))

        def place(q, day=None, slide=0.0):
            P = panpts[0] + (panpts[1] - panpts[0]) * q
            if c.get("follow") and day is not None:      # the framing keeps up with a subject that grows or travels
                P = fit_pts(c.get("fit", "section"), day, pan[0] + (pan[1] - pan[0]) * q)
            want_h = fill[0] + (fill[1] - fill[0]) * q
            d = direction(q)
            rot = d.to_track_quat("Z", "Y")
            right, up = rot @ Vector((1, 0, 0)), rot @ Vector((0, 1, 0))
            ctr = Vector(((P.max(0) + P.min(0)) / 2).tolist())
            dist = 12.0 * unit
            for _ in range(14):      # perspective: solve distance + centre together
                rel = P - np.array(ctr + d * dist)
                depth = -(rel @ np.array(d))
                u, v = (rel @ np.array(right)) / depth, (rel @ np.array(up)) / depth
                span = v.max() - v.min()
                full = 36.0 / LENS * h / max(w, h)
                ctr = ctr + right * float((u.max() + u.min()) / 2 * dist) + up * float((v.max() + v.min()) / 2 * dist)
                dist *= float(span / full / want_h)
            ctr = ctr + right * slide
            cam.matrix_world = Matrix.Translation(ctr + d * dist) @ rot.to_matrix().to_4x4()
            return ctr, d, dist

        def cell_slide():
            """One sideways shift for the whole segment that keeps the marked cell and its ring inside the frame on every frame.
            It is constant, so it can never move the camera (in a label's first 0.5 s or anywhere else)."""
            if not seg.get("cut") or not hasattr(upd, "cell_at"):
                return 0.0, None
            width = 36.0 / LENS * (1 if w >= h else w / h)
            edge = 0.17 if w >= h else 0.30
            lo, hi, at_ = [], [], []
            for k in sorted({*range(0, n, 4), n - 1}):
                p, show, day = upd.cell_at(k / max(1, n - 1), (g0 - 1 + k) / FPS)
                if show < 0.5:
                    continue
                ctr, d, dist = place(prog[k], day)
                rel = Vector(p.tolist()) - (ctr + d * dist)
                z_ = -rel.dot(d)
                x_ = rel.dot(d.to_track_quat("Z", "Y") @ Vector((1, 0, 0)))
                lo.append(x_ - (1 - edge - cx) * width * z_)      # the shift may not be smaller than this ...
                hi.append(x_ - (edge - cx) * width * z_)          # ... nor larger than this
                at_.append((x_, width * z_))
            if not at_:
                return 0.0, None
            a_, b_ = max(lo), min(hi)
            v = (a_ + b_) / 2 if a_ > b_ else min(max(0.0, a_), b_)      # path longer than the safe width: share the overshoot between both ends
            xs = [(x_ - v) / wz + cx for x_, wz in at_]
            return v, [round(min(xs), 3), round(max(xs), 3)]

        slide, cell_x = cell_slide()
        if cell_x:
            log(f"{a.shot} {cam_id} seg {gi}: marked cell stays at {cell_x[0]:.2f}..{cell_x[1]:.2f} of the frame width (shift {slide:.2f})")
            meta_out.setdefault("cell_x", {})[str(gi)] = cell_x
            if cell_x[0] < 0.1 or cell_x[1] > 0.9:
                raise SystemExit(f"[r1a] FAILED: {a.shot} {cam_id} seg {gi}: the marked cell reaches the frame edge")
        for o in ons:      # the camera itself, not only its easing, must stand still in a label's first 0.5 s
            ks = [k for k in range(n) if o <= (g0 - 1 + k) / FPS <= o + HOLD]
            mv = [place(prog[k], track(seg.get("day", 17), k / max(1, n - 1)), slide) for k in ks]
            if mv and max((m_[0] + m_[1] * m_[2] - mv[0][0] - mv[0][1] * mv[0][2]).length for m_ in mv) > 1e-4:
                raise SystemExit(f"[r1a] FAILED: {a.shot} {cam_id} seg {gi}: the camera moves in the first {HOLD} s of the label at {o:.2f} s")

        ctr, d, dist = place(0.5)
        S.light_rig(scene, subj, env, ctr, d, dist / 13.0 * c.get("rig", 1.0))
        rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        S.tissue_environment(scene, env, Matrix.Translation(ctr) @ rot, dist / 13.0, a.seed + R["env_seed"])
        world = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
        scene.world = world
        world.use_nodes = True
        bg = world.node_tree.nodes["Background"]
        bg.inputs["Color"].default_value = (0.30, 0.15, 0.13, 1)
        bg.inputs["Strength"].default_value = 0.35
        dust(scene, env, ctr, rot, dist / 13.0, a.seed)
        cd.dof.use_dof = True
        fstop0 = c.get("fstop", FSTOP if seg.get("cut") else FSTOP * max(0.8, 2.6 * math.cos(math.radians(min(el)))))      # seen at a slant the disc is deep: stop down; close up too
        cd.dof.aperture_fstop = fstop0 / (dist / 13.0)      # set once from the mid-shot distance ...
        dof_track = bool(c.get("dof_track"))      # EDIT: ... or, with cam_*.dof_track (D16, S14 SHOULD), every frame from that frame's distance, so a push-in stays as sharp at its end as in its middle
        foc = bpy.data.objects.new("Focus", None)
        scene.collection.objects.link(foc)
        cd.dof.focus_object = foc
        # ---- engine, AgX, masked grade
        vs = scene.view_settings
        vs.view_transform, vs.look = "AgX", S.AGX_LOOK
        scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "PNG", "RGB"
        scene.render.fps = FPS
        device, denoiser = S.engine(scene, s)
        scene.render.use_persistent_data = True
        if a.engine == "cycles":
            cy_ = {**CYCLES, **json.loads(os.environ.get("R1A_TUNE", "{}"))}      # tuning only: recorded in the manifest (blender.cycles)
            for k_, v_ in cy_.items():
                if hasattr(scene.cycles, k_):
                    setattr(scene.cycles, k_, v_)
            if "sss" in cy_:
                for m_ in bpy.data.materials:
                    b_ = m_.node_tree and m_.node_tree.nodes.get("Principled BSDF")
                    if b_ and b_.inputs["Subsurface Weight"].default_value > 0:
                        b_.inputs["Subsurface Weight"].default_value = cy_["sss"]
                        if cy_.get("sssm"):
                            b_.subsurface_method = cy_["sssm"]
            meta_out["cycles"] = cy_
            for m_ in bpy.data.materials:
                m_.cycles.emission_sampling = "NONE"      # the glowing cell edges are a look, not lamps (else: a light tree over every cell face)
        present = {k: [x for x in v if x in bpy.data.objects] for k, v in {**LAYERS, **EXTRA_LAYERS.get(build, {})}.items()}
        present = {k: v for k, v in present.items() if v}
        nt, crypto, graded, raw = S.grade_nodes(scene, present or {"none": ["none"]})
        if a.probe:
            S.probe_outputs(nt, crypto, graded, raw, out / "probe", list(present.items()))
        tail = []
        for fr in mine:
            k = fr - g0
            q, f = prog[k], k / max(1, n - 1)
            state = upd(f, (fr - 1) / FPS, place, q)
            ctr, d, dist = place(q, state.get("day"), slide)
            foc.location = focus_of(state, ctr)
            if dof_track:
                cd.dof.aperture_fstop = fstop0 / (dist / 13.0)
            if "ring" in state:
                state["ring"](cam)
            scene.frame_set(fr)
            bpy.context.view_layer.update()
            P = fit_pts(c.get("fit", "section"), state.get("day", 17), pan[0] + (pan[1] - pan[0]) * q)
            co = [world_to_camera_view(scene, cam, Vector(p.tolist())) for p in P]
            share = max(v.y for v in co) - min(v.y for v in co)
            shares.append(round(share, 3))
            A = {}
            for nm, p in anchor_pts(state).items():
                v = world_to_camera_view(scene, cam, Vector([float(x) for x in p]))
                A[nm] = [round(v.x, 4), round(1 - v.y, 4)]
            px = abs(world_to_camera_view(scene, cam, ctr + cam.matrix_world.to_3x3() @ Vector((1, 0, 0))).x - world_to_camera_view(scene, cam, ctr).x)
            ax = {}
            for nm, vec in AXES["adult" if build in ADULT_BUILDS else "embryo"]:
                p0, p1 = world_to_camera_view(scene, cam, ctr), world_to_camera_view(scene, cam, ctr + Vector(vec) * 0.5 * unit)
                ax[nm] = [round((p1.x - p0.x) * w, 1), round((p0.y - p1.y) * h, 1)]
            anchors[fr] = {"anchors": A, "bbox": [round(min(v.x for v in co), 4), round(1 - max(v.y for v in co), 4), round(max(v.x for v in co), 4), round(1 - min(v.y for v in co), 4)],
                           "day": round(state.get("day", 0), 3), "stage": state.get("stage"), "size_mm": state.get("size_mm"), "px_per_unit": round(px * w, 2),
                           "axes_px": ax, "share": round(share, 3), "dist": round(dist, 3)}
            scene.render.filepath = str(out / f"{fr:05d}.png")
            t0 = time.perf_counter()
            bpy.ops.render.render(write_still=True)
            times.append(round(time.perf_counter() - t0, 3))
            log(f"{a.shot} {cam_id} frame {fr}/{n_all} {times[-1]:.2f}s share {share:.2f}")
            tail.append(fr)
            if a.probe:
                tok = {"epi": S.TOKENS_ALL["ecto"] if state.get("mix", 0) > 0.5 else S.TOKENS_ALL["epi"], **{k: S.TOKENS_ALL[k] for k in ("meso", "endo", "hypo", "noto")}}
                probes[fr] = S.delta_e_probe_at(out / "probe", fr, out / f"{fr:05d}.png", tuple(present), tok)
        tris = max(tris, S.tri_count(bpy, scene))
        meta_out.update(device=device, denoiser=denoiser)
        if a.debug:
            bpy.ops.wm.save_as_mainfile(filepath=str(out / f"seg{gi}.blend"))
    (out / "anchors.json").write_text(json.dumps({"shot": a.shot, "cut": a.cut, "cam": f"cam_{cam_id}", "fps": FPS, "size": [w, h], "labels": info["onset"],
                                                  "mm_per_unit": 0.1 if build not in ADULT_BUILDS else None, "frames": anchors}), encoding="utf-8")
    if len(times) != len(want):
        raise RuntimeError(f"{len(times)} of {len(want)} frames rendered")
    bl = {"scene_hash": scene_hash(a.shot, a.cut, cam_id, {"engine": a.engine, "res": [w, h], "samples": s["samples"], "seed": a.seed}, a.timings),
          "code_sha256": code_hash(), "gpu": S.gpu_info(), "blender": bpy.app.version_string, "build_hash": bpy.app.build_hash.decode(), "engine": bpy.context.scene.render.engine, **meta_out, "view_transform": "AgX",
          "triangles": tris, "share_range": [min(shares), max(shares)],
          "timing": {"frames": len(times), "median_s": round(statistics.median(times), 2), "mean_s": round(statistics.mean(times), 2), "max_s": max(times)}}
    if probes:
        bl["delta_e00"] = probes
    (out / "blender.json").write_text(json.dumps(bl, indent=1), encoding="utf-8")


def dust(scene, coll, ctr, rot, scale, seed):
    """Background dust: out of focus, slow, sparse (visual-style §7)"""
    import random
    from mathutils import Vector
    import disc as D
    import numpy as np
    r = random.Random(seed + 3)
    U, F = D.icosphere(1)
    V, Fs = [], []
    for i in range(22):
        p = ctr + rot.to_3x3() @ (Vector((r.uniform(-6, 6), r.uniform(-6, 6), r.uniform(-10, -5))) * scale)
        V.append(U * r.uniform(0.03, 0.07) * scale + np.array(p))
        Fs.append(F + i * len(U))
    m = S.flat_emission("dust", (1.0, 0.72, 0.58), 0.35)
    ob = S.mesh_obj(scene, coll, "Dust", np.vstack(V), np.vstack(Fs), m)
    ob.visible_shadow = False


def embryo_seg(scene, coll, seg, R, D, info, span, seed):
    """Objects + a per-frame update for one segment of an embryo shot. Returns (update, fit points, anchors, focus, unit scale)."""
    import numpy as np
    from mathutils import Vector

    P = D.Params(jload(SCENES / "sc-E00.01.04.json"))
    if seg.get("scene", "sc-E00.01.04") != "sc-E00.01.04":          # days 15-17 look the same in every shot (N12)
        P = D.Params(jload(SCENES / f"{seg['scene']}.json"), base=P)
    day_v = seg.get("day", 17)
    cut = tuple(seg["cut"]) if seg.get("cut") else None
    pitch = seg.get("pitch", D.PITCH if cut else 0.105)      # seen from above: smaller cells, so the groove reads
    E = D.Embryo(P, days_in(day_v), cut=cut, sacs=seg.get("sacs", bool(cut)), pitch=pitch, seed=seed, top_view=cut is None)
    E.noto_look = tuple(seg.get("noto_look", (1.0, 1.0)))
    unit = seg.get("unit", 1.0)
    mats = {"epi": S.glass_cells("epi", "epi", "ecto", PATTERN["epi"]), "meso": S.glass_cells("meso", "meso", None, PATTERN["meso"]),
            "endo": S.glass_cells("endo", "endo", None, PATTERN["endo"]), "hypo": S.glass_cells("hypo", "hypo", None, PATTERN["hypo"]),
            "noto": S.glass_cells("noto", "noto", None, None, outlined=True)}
    mem = {"Amnion": S.clear_membrane("amnion", "amnion"), "YolkSac": S.clear_membrane("yolk", "yolk")}
    of = {o: k for k, v in LAYERS.items() for o in v}
    obs = {}
    days0 = days_in(day_v)
    shown = {k: v for k, v in (seg.get("alpha") or {}).items()}
    for name, (V, nuc, _x) in E.build(days0[0]).items():
        if name in ("Epi", "Meso", "MesoR", "Endo", "EndoR", "Hypo", "HypoB") and track(shown.get(of[name], 1.0), 0) < 0.9:
            continue                                            # a see-through layer is its cells only: no solid core behind them
        ob = S.mesh_obj(scene, coll, name, V, E.faces(name), mats.get(of.get(name)) or mem[name])
        if name in mem:
            S.set_attr(ob, "dep", E.mem["amnion" if name == "Amnion" else "yolk"].depth())
        if nuc is not None:
            S.set_attr(ob, "nuc", nuc, "FLOAT_VECTOR")
        else:
            if name not in mem:
                S.set_attr(ob, "nuc", np.full((len(V), 3), 9.0), "FLOAT_VECTOR")
        if name in mem:
            so = ob.modifiers.new("wall", "SOLIDIFY")
            so.thickness, so.offset = 0.034, 0.0
        obs[name] = ob
    cells = {}

    def free_cell(name, token, r, glow=0.0, outlined=False, token_b=None):
        m = S.glass_cells(name, token, token_b, None, sss=0.6, outlined=outlined)
        S.set_values(m, dim=0.0)
        lift = m.node_tree.nodes["Principled BSDF"]
        if not outlined:
            for lk in list(lift.inputs["Emission Strength"].links):
                m.node_tree.links.remove(lk)
            lift.inputs["Emission Strength"].default_value = glow
        V, F, nuc = D.ball_cells(np.zeros((1, 3)), np.full((1, 3), r), sub=3)
        ob = S.mesh_obj(scene, coll, name, V, F, m)
        S.set_attr(ob, "nuc", nuc, "FLOAT_VECTOR")
        cells[name] = (ob, r)
        return ob
    if seg.get("cell") is not None:
        free_cell("MarkedCell", "ctx", D.MARKED_R, token_b=MARKED_TINT)      # grey while it is an epiblast cell, the layer it joins once it settles (R1b.q6)
    ghosts = R["trace"]["ghosts"] if seg.get("ghosts") else []
    for i, _g in enumerate(ghosts):
        free_cell(f"EarlyCell{i}", "ctx", D.GHOST_R)
    if seg.get("stream"):
        for i in range(N_STREAM):
            free_cell(f"StreamCell{i}", "noto", D.GHOST_R * 1.1, outlined=True)
    ring_kind = seg.get("ring")
    rings = {}

    def torus(name, rgb, strength, minor):
        n, k = 96, 12
        u = np.linspace(0, 2 * np.pi, n, endpoint=False)
        v = np.linspace(0, 2 * np.pi, k, endpoint=False)
        UU, VV = np.meshgrid(u, v, indexing="ij")
        Vt = np.stack([np.cos(UU) * (1 + minor * np.cos(VV)), np.sin(UU) * (1 + minor * np.cos(VV)), minor * np.sin(VV) * 0.4], -1).reshape(-1, 3)
        i, j = np.meshgrid(np.arange(n), np.arange(k), indexing="ij")
        F = np.stack([i * k + j, ((i + 1) % n) * k + j, ((i + 1) % n) * k + (j + 1) % k, i * k + (j + 1) % k], -1).reshape(-1, 4)
        ob = S.mesh_obj(scene, coll, name, Vt, F, S.flat_emission(name, rgb, strength))
        ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False
        ob.visible_transmission = False
        return ob
    wide = 1.4 if not cut and (ring_kind == "cell" or isinstance(ring_kind, list)) else 1.0      # small on a whole disc: a thicker band keeps its plum
    if ring_kind:
        rings["halo"] = torus("RingHalo", (1.0, 0.93, 0.95), 1.0, 0.135 * wide)       # light halo: the plum ring keeps ≥ 3:1 on any tissue
        rings["ring"] = torus("Ring", S.hex_lin(S.TOKENS_ALL["accent"]), 1.0, 0.088 * wide)
    cdir = (0, 1, 0) if cut and cut[0] == "x" else (1, 0, 0) if cut else (0, 0, 1)
    last = {"key": None}
    static = len(set(days0)) == 1

    def on_cut(p, r):
        """cells in a section sit on the cut face, so they are never hidden inside a layer"""
        p = np.array(p, float)
        if cut and cut[0] == "x":
            p[1] = E.cut0[1] + r * 0.15
        elif cut:
            p[0] = E.cut0[1] + r * 0.15
        return p

    def put(name, p, squash=0.0):
        ob, r = cells[name]
        from mathutils import Matrix
        z = np.array(cdir, float)
        ob.matrix_world = Matrix.Translation(Vector(p.tolist())) @ (Vector(z.tolist()).to_track_quat("-Y", "Z").to_matrix().to_4x4())
        sx = 1 - 0.34 * squash
        ob.scale = (sx, sx, 1 + 0.55 * squash)

    def marked_tint(day):
        """0 -> 1 as the marked cell settles: from the trace key before its first `in: mesoderm` key to that key (t-meso: 15.93 -> 16)"""
        K = R["trace"]["t-meso"]
        i = next((k for k, q in enumerate(K) if q["in"] == MARKED_TINT_IN), None)
        if i is None or MARKED_TINT is None:
            return 0.0
        a, b = K[max(0, i - 1)]["day"], K[i]["day"]
        return float(D.smooth((day - a) / max(1e-6, b - a)))

    def cell_at(f, t):
        """(position, shown 0..1, day) of the marked cell at segment share f, shot time t"""
        day = track(day_v, f)
        show = track(seg["cell"], f, 1.0) if not isinstance(seg["cell"], str) else 1.0 if t >= next(x for x in info["lines"] if x["id"] == seg["cell"])["s"] - info["start"] else 0.0
        p, where = D.Disc(P, seg.get("cell_day", day), pitch).trace(R["trace"]["t-meso"])
        d = E.disc(day)
        p = on_cut(p, D.MARKED_R)
        if not cut:
            p[2] = float(d.epi_top(np.array(p[0]), np.array(p[1]))) + 0.02 if where == "epiblast" else float(d.epi_bot(np.array(p[0]), np.array(p[1]))) - 0.02      # on its layer's dorsal face, so it shows
        return p, show, day

    def update(f, t, place, q):
        day = track(day_v, f)
        d = E.disc(day)
        if last["key"] is None or not static:
            for name, (V, nuc, _x) in E.build(day).items():
                if name not in obs:
                    continue
                me = obs[name].data
                me.vertices.foreach_set("co", np.asarray(V, np.float32).ravel())
                if nuc is not None:
                    S.set_attr(obs[name], "nuc", nuc, "FLOAT_VECTOR")
                if name in ("EpiCells", "Epi"):
                    # lengthwise cut: the cut face runs along the groove floor, so the shade stays light (full shade would read as another layer)
                    S.set_attr(obs[name], "grv", d.groove_w(V[:, 0], V[:, 1]) * (0.18 if cut and cut[0] == "y" else 1.0))
                    S.set_attr(obs[name], "rim", 1 - D.smooth((d.margin(V[:, 0], V[:, 1]) - 0.06) / 0.16))
                    hk = seg.get("hl")
                    if hk:
                        nr = np.hypot(V[:, 0], V[:, 1] - d.tip) / d.k
                        w_node = D.smooth((1.35 - nr / D.NODE_R) / 0.2) if E.top_view and track(shown.get("epi"), 0, 1.0) < 0.9 else D.smooth(1.5 - nr / (1.15 * D.NODE_R))      # in a see-through layer the node is solid
                        w_str = d.along(V[:, 1]) * D.smooth(1.6 - np.abs(V[:, 0]) / (2.0 * D.GROOVE_SIGMA * d.k))
                        S.set_attr(obs[name], "hl", w_node if hk == "node" else w_str if hk == "streak" else np.maximum(w_node, w_str))
                me.update()
            last["key"] = day
        mixv = track(seg.get("mix"), f, 0.0)
        for k, m in mats.items():
            S.set_values(m, dim=track((seg.get("dim") or {}).get(k), f, 0.0), alpha=track((seg.get("alpha") or {}).get(k), f, 1.0), glow=track(seg.get("glow"), f, 0.0))
        S.set_values(mats["epi"], mix=mixv)
        st = {"day": day, "stage": d.p["stage"], "size_mm": round(d.p["size_mm"], 3), "mix": mixv, "d": d, "cells": {}}
        if "MarkedCell" in cells:
            p, show, _ = cell_at(f, t)
            sq = track(seg.get("squash"), f, 0.0)
            put("MarkedCell", p, sq)
            for o in (cells["MarkedCell"][0],):
                o.hide_render = show < 0.5
            S.set_values(cells["MarkedCell"][0].data.materials[0], dim=1 - show if show < 1 else 0, mix=marked_tint(seg.get("cell_day", track(day_v, f))))
            st["cells"]["cell"] = p
            st["cell_show"] = show
            st["cell_tint"] = round(marked_tint(seg.get("cell_day", track(day_v, f))), 3)      # debug: 0 grey .. 1 meso (R1b.q6)
        for i, g in enumerate(ghosts):
            p, where = d.trace(g, day)
            p = on_cut(p, D.GHOST_R)
            gday = [k["day"] for k in g if k["in"] == "streak"][0]
            put(f"EarlyCell{i}", p, max(0.0, 1 - abs(day - gday + 0.015) / 0.05))
        if seg.get("stream"):
            end = -d.L + D.PRECHORDAL_AT * 2 * d.L
            reach = d.tip + (end - d.tip) * max(0.25, d.p.get("noto", 0.5)) * 0.95
            for i in range(N_STREAM):
                u = (t * 0.16 + i / N_STREAM) % 1.0
                y = d.tip + (reach - d.tip) * u
                p = np.array([0.03 * math.sin(i * 2.1), y, float(d.epi_bot(np.array(0.0), np.array(y))) + 0.13])
                put(f"StreamCell{i}", p)
                on_ = min(1.0, max(0.0, (f - (seg["stream"] if seg["stream"] < 1 else 0)) / 0.06))      # "stream": the share of the segment where it starts
                cells[f"StreamCell{i}"][0].scale = (max(1e-4, on_ * min(1, u * 8, (1 - u) * 8)),) * 3
                cells[f"StreamCell{i}"][0].hide_render = on_ <= 0
        if ring_kind:
            kind = ring_kind if isinstance(ring_kind, str) else next(k for x, k in reversed(ring_kind) if f >= share_key(x, info))
            if kind == "cell":
                c0, r, rr = st["cells"]["cell"], D.MARKED_R * 1.62, None
                on = st.get("cell_show", 1) >= 0.5
            elif kind == "node":
                c0, r, rr, on = np.array([0, d.tip, float(d.epi_top(np.array(0.15), np.array(d.tip))) + 0.06]), 0.30 * d.k, None, True
            elif kind == "entry":
                p, _ = D.Disc(P, 15.93, pitch).trace(R["trace"]["t-meso"])
                y = p[1] / D.Disc(P, 15.93, pitch).L * d.L
                c0, r, rr, on = np.array([0, y, 0.05]), 0.26, None, True
            else:      # streak / caudal: an oval lying on the disc
                y0, y1 = (d.y0, d.tip) if kind == "streak" else (d.y0, d.y0 + 0.45 * (d.tip - d.y0))
                c0, r, rr, on = np.array([0, (y0 + y1) / 2, float(d.surf(np.array(0.0), np.array((y0 + y1) / 2))) + 0.09]), 0.30, (y1 - y0) / 2 + 0.18, True

            def orient(cam, c0=c0, r=r, rr=rr, on=on):
                from mathutils import Matrix
                v = (cam.matrix_world.translation - Vector(c0.tolist())).normalized()
                for nm, ob in rings.items():
                    ob.hide_render = not on
                    far = (cam.matrix_world.translation - Vector(c0.tolist())).length
                    up_ = (0.09 if cut else 0.3) + (0.012 if nm == "ring" else 0.0)      # a marker, not tissue: drawn in front of every layer
                    if rr is None:
                        ob.matrix_world = Matrix.Translation(Vector(c0.tolist()) + v * up_) @ cam.matrix_world.to_quaternion().to_matrix().to_4x4() @ Matrix.Scale(r * (far - up_) / far, 4)
                    else:
                        ob.matrix_world = Matrix.Translation(Vector(c0.tolist()) + Vector((0, 0, 0.035 if nm == "ring" else 0))) @ Matrix.Diagonal((r, rr, 1.0, 1.0))
            st["ring"] = orient
        return st

    if "MarkedCell" in cells:
        update.cell_at = cell_at

    def fit_pts(kind, day, pan=0.0):
        d = E.disc(day)
        pts = []
        xc = E.cut0[1] if cut and cut[0] == "y" else None            # lengthwise cut: Blender x of the plane
        yc = E.cut0[1] if cut and cut[0] == "x" else 0.0
        if cut:
            xc, yc = (None, E.cut0[1]) if cut[0] == "x" else (E.cut0[1], None)
        one = lambda fn, x, y: float(fn(np.array(float(x)), np.array(float(y))))  # noqa: E731
        if kind == "disc":
            for t in np.linspace(0, 2 * np.pi, 48, endpoint=False):
                y = d.L * math.sin(t)
                x = float(d.hw(np.array(y))) * (1 if math.cos(t) > 0 else -1)
                if abs(math.cos(t)) < 0.05:
                    x = 0
                pts += [(x, y, one(d.epi_top, x, y)), (x, y, one(d.low_bot, x, y))]
        elif kind in ("stack", "section", "mid", "layers"):
            if cut and cut[0] == "x":
                wd = {"stack": 0.35, "mid": 0.45, "section": float(d.hw(np.array(yc)))}.get(kind, float(d.hw(np.array(yc))))
                L = [(x, yc) for x in np.linspace(-wd, wd, 9)]
            else:
                wd = 0.35 if kind not in ("section", "layers") else d.L * 0.98
                L = [(xc or 0.0, y + pan * d.L) for y in np.linspace(-wd, wd, 9)]
            for x, y in L:
                pts += [(x, y, one(d.epi_top, x, y)), (x, y, one(d.low_bot, x, y))]
            if kind == "section":
                for m in E.mem.values():
                    V = m.verts(d)
                    ax = 1 if cut[0] == "x" else 0
                    e = V[V[:, ax] > E.cut0[1] - 0.06]
                    pts += [tuple(e[np.argmax(e[:, 2])]), tuple(e[np.argmin(e[:, 2])])]
        elif kind == "node":
            for t in np.linspace(0, 2 * np.pi, 16):
                x, y = 0.55 * d.k * math.cos(t), d.tip + 0.55 * d.k * math.sin(t)
                pts.append((x, y, one(d.surf, x, y)))
        elif kind == "streak":
            pts = [(x, y, one(d.surf, x, y)) for x in (-0.3, 0.3) for y in np.linspace(d.y0 - 0.1, d.tip + 0.2, 6)]
        elif kind == "axial":
            pts = [(x, y, one(d.surf, x, y)) for x in (-0.3, 0.3) for y in np.linspace(d.tip - 0.3, d.L * 0.9, 6)]
        elif kind == "cell":
            p, _ = d.trace(R["trace"]["t-meso"])
            p = on_cut(p, 0)
            x, y = p[0], p[1]
            pts = [(x, y + dy, z) for dy in (-0.2, 0.2) for z in (one(d.epi_top, 0.4, y), one(d.low_bot, 0, y))]
        return np.array(pts, float)

    def anchors_at(st):
        d = st["d"]
        one = lambda fn, x, y: float(fn(np.array(float(x)), np.array(float(y))))  # noqa: E731
        A = {}
        if cut and cut[0] == "x":
            x, y = 0.55 * float(d.hw(np.array(E.cut0[1]))), E.cut0[1]
            cand = [(x, y), (-x, y)]
        elif cut:
            x = E.cut0[1]
            cand = [(x, 0.42 * d.L), (x, -0.5 * d.L)]
        else:
            cand = [(-0.5 * d.W, 0.35 * d.L), (0.5 * d.W, 0.35 * d.L)]
        for tag, (x, y) in zip(("", "_b"), cand):
            et, eb, lt = one(d.epi_top, x, y), one(d.epi_bot, x, y), one(d.low_top, x, y)
            A["epiblast" + tag] = (x, y, (et + eb) / 2 if cut else et)
            if one(d.meso_t, x, y) > 0.1:
                A["mesoderm" + tag] = (x, y, (eb + lt) / 2)
            A[("endoderm" if one(lambda a_, b_: d.back(a_), x, y) < y < one(lambda a_, b_: d.front(a_), x, y) else "hypoblast") + tag] = (x, y, lt - D.T_LOW / 2)
        fy = float(d.front(np.array(0.0)))
        if cut and cut[0] == "y":
            if d.endo_e() > 0.08:
                y = (max(float(d.back(np.array(0.0))), -d.L * 0.9) + min(fy, d.L)) / 2
                A["endoderm"] = (E.cut0[1], y, one(d.low_top, 0, y) - D.T_LOW / 2)
            if fy < 0.85 * d.L:
                y = (max(fy, -d.L) + d.L * 0.95) / 2
                A["hypoblast"] = (E.cut0[1], y, one(d.low_top, 0, y) - D.T_LOW / 2)
        ym = (d.y0 + d.tip) / 2
        xs = E.cut0[1] if cut and cut[0] == "y" else 0.0
        A["streak"] = (xs, ym, one(d.epi_top, xs, ym))
        A["node"] = (xs + 0.12, d.tip, one(d.epi_top, 0.12, d.tip))
        if d.noto:
            y = E.cut0[1] if cut and cut[0] == "x" else d.tip + 0.6 * (D.PRECHORDAL_AT * 2 * d.L - d.L - d.tip)
            _r, pl, ro = d.noto_stage(np.array([y]))
            A["notochord"] = (0, y, one(d.epi_bot, 0, y) - D.NOTO_R if ro[0] > 0.5 else one(d.low_top, 0, y) - D.T_LOW / 2 if pl[0] > 0.5 else one(d.epi_bot, 0, y) - 0.08)
        for k, p in st["cells"].items():
            A[k] = tuple(p)
        return A

    def focus(st, ctr):
        d = st["d"]
        if cut and cut[0] == "x":
            return Vector((ctr.x, E.cut0[1] + 0.03, ctr.z))
        if cut:
            return Vector((E.cut0[1] + 0.03, ctr.y, ctr.z))
        return Vector((ctr.x, ctr.y, float(d.epi_top(np.array(ctr.x), np.array(ctr.y)))))
    return update, fit_pts, anchors_at, focus, unit


def adult_disc(scene, coll, seg):
    """S18 'this becomes': our own simplified adult lumbar segment, seen from the front and above - the vertebra below (context), the disc
    with its rings (annulus) and the nucleus pulposus at its core, the vertebra above as a clear outline so the core shows.
    Stand-in for the Z-Anatomy mesh (N8, D-021). 1 unit = 1 cm here."""
    import numpy as np
    from mathutils import Vector
    gap = 0.5

    def outline(u, r):           # kidney-shaped endplate: 4.6 cm wide, 3.3 cm deep; -y = the back, slightly hollow there
        x, y = 2.3 * np.cos(u), 1.65 * np.sin(u)
        return x * r, (y + 0.40 * np.exp(-((u - 1.5 * np.pi) / 0.5) ** 2) * min(1.0, max(0.0, (r - 0.4) / 0.4))) * r

    def lathe(name, prof, mat, n=220, off=(0.0, 0.0)):
        u = np.linspace(0, 2 * np.pi, n, endpoint=False)
        V = np.vstack([np.stack([outline(u, r)[0] + off[0], outline(u, r)[1] + off[1], np.full(n, z)], -1) for r, z in prof])
        a = (np.arange(len(prof) - 1)[:, None] * n + np.arange(n)[None]).ravel()
        b = (np.arange(len(prof) - 1)[:, None] * n + (np.arange(n)[None] + 1) % n).ravel()
        ob = S.mesh_obj(scene, coll, name, V, np.stack([a, b, b + n, a + n], 1), mat)
        S.set_attr(ob, "nuc", np.full((len(V), 3), 9.0), "FLOAT_VECTOR")
        S.set_attr(ob, "hgt", np.full(len(V), 0.55))
        return ob
    bone = S.tissue_material("bone", (0.14, 0.11, 0.10), (0.36, 0.30, 0.26), (0.62, 0.54, 0.47), 5.0)
    body = [(1e-3, -gap), (0.6, -gap - 0.06), (0.93, -gap - 0.01), (1.0, -gap - 0.10), (0.99, -gap - 0.25), (0.90, -gap - 0.75), (0.86, -gap - 1.35), (0.90, -gap - 1.95),
            (0.99, -gap - 2.45), (1.0, -gap - 2.6), (0.93, -gap - 2.7), (1e-3, -gap - 2.7)]
    lathe("VertebraLow", body[::-1], bone)
    ghost = S.clear_membrane("vertebra_above", "vertebra")
    S.set_values(ghost, alpha=0.55)
    up = lathe("VertebraUp", [(r, -z + 0.12) for r, z in body], ghost)
    up.visible_shadow = False
    rings_ = 8
    for k in range(rings_):                     # the annulus: nested lamellae, alternately lighter and darker
        m = S.glass_cells(f"annulus{k}", "ctx", None, None, sss=0.5)
        S.set_values(m, dim=0.15 if k % 2 else 0.5)
        r1 = 1.0 - k * 0.062
        top = gap * (0.62 + 0.10 * math.sin(math.pi * k / rings_))
        prof = [(r1 - 0.052, -gap + 0.01), (r1 + 0.02, -gap * 0.3), (r1, top - 0.07), (r1 - 0.012, top - 0.015), (r1 - 0.027, top), (r1 - 0.045, top - 0.015), (r1 - 0.056, top - 0.08), (r1 - 0.056, -gap + 0.01)]
        lathe(f"Annulus{k}", prof, m)
    core = S.glass_cells("nucleus", "noto", None, None, sss=0.9, outlined=True)
    S.set_values(core, glow=0.0)
    q = np.linspace(0, 1, 16)
    lathe("NotoCells", [(0.485 * math.sqrt(max(1e-6, 1 - v ** 3.2)), -gap + 0.02 + (gap * 1.75) * v) for v in q], core, off=(0.0, -0.08))

    def update(f, t, place, q):
        return {"day": 0, "stage": "Adult", "size_mm": None}

    def fit_pts(kind, day, pan=0.0):
        u = np.linspace(0, 2 * np.pi, 24)
        x, y = outline(u, 1.0)
        return np.array([(a_, b_, z_) for a_, b_ in zip(x, y) for z_ in (-gap - 0.9, gap + 0.5)], float)
    return update, fit_pts, lambda st: {"nucleus": (0.45, 0.25, gap * 0.8), "annulus": (1.9, 0.3, gap * 0.6)}, lambda st, ctr: Vector((0, 0.5, gap * 0.7)), 1.5


DISC_CORE = {"dark": (0.22, 0.23, 0.27), "mid": (0.42, 0.44, 0.50), "light": (0.72, 0.74, 0.80),      # EDIT: the core's own pearly grey, no germ-layer colour
             "ring_at": 1.12, "ring_r": 0.085, "halo_r": 0.125, "ring_z": 0.10}                       # EDIT: ring path (x the core's outline), tube sizes and height over the core's rim (cm)


def disc_core(scene, coll, seg):
    """The adult disc of `adult_disc` (same geometry, so it follows any later change there) with a neutral, ringed core (S1E03 N3): only bits of the
    notochord remain in it, so the core never takes a germ-layer colour. seg `ring: false` leaves the ring out. fit: `segment` = both vertebrae,
    `core` = the ringed core, else as adult_disc. 1 unit = 1 cm."""
    import numpy as np
    from mathutils import Vector
    update, fit_disc, anchors_at, _focus, unit = adult_disc(scene, coll, seg)
    core = bpy.data.objects["NotoCells"]
    core.name = "DiscCore"                                         # not a graded layer: the masked grade leaves it alone
    core.data.materials.clear()
    core.data.materials.append(S.tissue_material("disc_core", DISC_CORE["dark"], DISC_CORE["mid"], DISC_CORE["light"], 3.0))
    V = np.empty(len(core.data.vertices) * 3)
    core.data.vertices.foreach_get("co", V)
    V = V.reshape(16, -1, 3)                                       # adult_disc lathes the core as 16 rings, widest first
    mid = V[0].mean(0)
    path = mid + (V[0] - mid) * np.array([DISC_CORE["ring_at"], DISC_CORE["ring_at"], 0.0])
    path[:, 2] = np.quantile(V[..., 2], 0.8) + DISC_CORE["ring_z"]
    if seg.get("ring", True):
        for name, rgb, r, dz in (("RingHalo", (1.0, 0.93, 0.95), DISC_CORE["halo_r"], -0.03), ("Ring", S.hex_lin(S.TOKENS_ALL["accent"]), DISC_CORE["ring_r"], 0.03)):
            n, k = len(path), 12
            out = path - mid
            out[:, 2] = 0
            out /= np.linalg.norm(out, axis=1, keepdims=True)
            a = np.linspace(0, 2 * np.pi, k, endpoint=False)
            P = path[:, None] + out[:, None] * (r * np.cos(a))[None, :, None]
            P[..., 2] += r * np.sin(a) * 0.5 + dz
            i, j = np.meshgrid(np.arange(n), np.arange(k), indexing="ij")
            F = np.stack([i * k + j, ((i + 1) % n) * k + j, ((i + 1) % n) * k + (j + 1) % k, i * k + (j + 1) % k], -1).reshape(-1, 4)
            ob = S.mesh_obj(scene, coll, name, P.reshape(-1, 3), F, S.flat_emission(name, rgb, 1.0))
            ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = ob.visible_transmission = False
    top = float(V[..., 2].max())

    def fit_pts(kind, day, pan=0.0):
        if kind == "core":
            return np.vstack([path, path * np.array([1.0, 1.0, 0.0])])
        P = fit_disc(kind, day, pan)
        if kind == "segment":
            z = [o.data.vertices for o in (bpy.data.objects["VertebraLow"], bpy.data.objects["VertebraUp"])]
            lo, hi = min(v.co.z for v in z[0]), max(v.co.z for v in z[1])
            P[:, 2] = np.where(P[:, 2] < 0, lo, hi)
        return P

    def anchors(st):
        return {**anchors_at(st), "nucleus": (float(mid[0]) + 0.45, float(mid[1]) + 0.2, top - 0.02)}
    return update, fit_pts, anchors, lambda st, ctr: Vector((float(mid[0]), float(mid[1]), top)), unit


if __name__ == "__main__":
    if IN_BLENDER:
        argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
        args = parse(argv)
        try:
            blender_main(args)
        except Exception:
            import traceback
            traceback.print_exc()
            sys.stdout.flush()
            os._exit(1)
    else:
        for _s in (sys.stdout, sys.stderr):
            _s.reconfigure(encoding="utf-8", errors="replace")
        sys.exit(wrapper(parse(sys.argv[1:])))
