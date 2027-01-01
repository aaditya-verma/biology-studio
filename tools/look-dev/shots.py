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
    MESO_SAME.clear()      # the queue keeps this module loaded: ask again after a repair
    BODY_SAME.clear()      # the queue keeps this module loaded: ask again after a repair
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
                if build_of(s["id"], spec) == "mesoderm":
                    errs += mesoderm_errors(f"{cut} {s['id']} seg {i}", spec, g, cams_of(cut))
                    continue
                if build_of(s["id"], spec) in ("fold", "wall", "fold_wall"):
                    kind = build_of(s["id"], spec) if build_of(s["id"], spec) != "fold_wall" else g.get("state")
                    rule = {"fold": fold_errors, "wall": wall_errors}.get(kind)
                    errs += rule(f"{cut} {s['id']} seg {i}", spec, g, cams_of(cut)) if rule and (g.get("build") or g.get("state") == kind) else [] if g.get("build") else [f"{cut} {s['id']} seg {i}: state {g.get('state')!r}, not one of its builder's"]
                    continue
                if build_of(s["id"], spec) == "pot":
                    errs += pot_errors(f"{cut} {s['id']} seg {i}", g)
                    continue
                if build_of(s["id"], spec) == "body":
                    errs += body_errors(f"{cut} {s['id']} seg {i}", g, cams_of(cut))
                if build_of(s["id"], spec) == "entry":
                    errs += entry_errors(f"{cut} {s['id']} seg {i}", g, cams_of(cut))
                if build_of(s["id"], spec) == "membrane":
                    errs += membrane_errors(f"{cut} {s['id']} seg {i}", spec, g, cams_of(cut))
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
                moving = any(isinstance(cam_of(g, cm).get(k), list) and cam_of(g, cm)[k][0] != cam_of(g, cm)[k][1] for cm in cams_of(cut) for k in ("fill", "az", "el", "pan", "ortho_mm")) or any(isinstance(v, list) and isinstance(v[0], list) and v[0] != v[1] for v in (cam_of(g, cm).get("look") for cm in cams_of(cut)))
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
    for f in (shot_spec(cut, shot) or {}).get("files", []):      # what else the builder reads
        h.update(text_bytes(REPO / f) if (REPO / f).is_file() else b"-")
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
        elif build == "body":
            return body_shot(a, info, spec, cam_id)      # the whole shot: its own camera and frame loop (S1E08)
        elif build == "pot":
            return pot_shot(a, info, spec, cam_id)      # as body (S1E08 S10)
        elif build == "disc_core":
            built = embryo_seg(scene, subj, seg, R, D, info, (sa, sb), a.seed) if seg.get("scene") else disc_core(scene, subj, seg)      # a segment with a scene file = the embryo, cut to before the disc (S1E03 SS6)
        elif build == "mesoderm":
            return mesoderm_shot(a, info, spec, cam_id)      # the whole shot: its own camera and frame loop (S1E11)
        elif build == "fold":
            return fold_shot(a, info, spec, cam_id)      # the whole shot (S1E13): the midline cut, days 18-35
        elif build == "wall":
            return wall_shot(a, info, spec, cam_id)      # the whole shot (S1E13, S1E15, S1E16): the trunk slice, days 18-28
        elif build == "fold_wall":
            return fold_wall_shot(a, info, spec, cam_id)      # both, a hard cut between them (S1E13 S19): a builder of its own, so a change of one kind leaves the other's look ids alone
        elif build == "entry":
            built = entry_seg(scene, subj, seg, R, D, info, (sa, sb), a.seed)      # the S1E01 disc + where cells go in, their paths, the outside (S1E05)
        elif build == "membrane":
            built = membrane_seg(scene, subj, seg, R, D, info, (sa, sb), a.seed)      # the day-17 disc + the two closed membranes, the prechordal plate, two groups of cells (S1E02)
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


# ------------------------------------------------------------------------------------------------- body + pot (S1E08): whole bodies, clay pots
# Units mm; x front, y the embryo's left, z head. bodies.mjs makes the tubes from the app's own code at render time; body_skin() turns them into one smooth skin.
BODY_SCENE = "sc-E06.00.01"
BODY_DAYS = (21, 28, 35, 56)
BODY_PRINT = {21: "1218f58fc6ac6029", 28: "5ac7b433d07c5f0f", 35: "913bd5b85e86d7ea", 56: "27041ab557803ade"}      # accepted shapes (bodies.mjs `print`); a new value here = somebody looked at the changed bodies
BODY_POSE = {21: (90, 24), 28: (90, 4), 35: (90, 4), 56: (118, 4)}      # EDIT: (az, el) of each body in a line-up; its az also fixes where a turning body's centre sits
BODY_LINE_Y, BODY_STACK_X = 0.39, 0.215      # EDIT: `bodies` side by side sit at this height (16:9), one above the other at this x (9:16)
BODY_VOX = {21: 260, 28: 260, 35: 260, 56: 430}      # EDIT: voxels along the body
BODY_SMOOTH = {21: 14, 28: 90, 35: 90, 56: 260}      # EDIT: smoothing passes on the big masses
BODY_KEEP = {"lip": .06, "helix": .06, "cheek": .9, "chin": .9, "eye": .10, "nose": .12, "ear": .16, "finger": .07, "toe": .02, "palm": .12, "foot": .2, "somite": .5, "fold": .5,
             "face": .9, "arm": .45, "leg": .6, "cord": .04, "tail": .5}      # EDIT: share of the smoothing each small part takes
BODY_LIMBS = {28: {"arm": .9, "leg": 1.0}, 35: {"arm": .5, "leg": .9, "tail": .5}}      # EDIT: per-day overrides (soft, rounded buds)
BODY_DENT = {56: [((.215, .085, .222), .042, .020), ((.215, -.085, .222), .042, .020), ((.215, 0, .098), .022, .008), ((.262, .0, .222), .020, .010)]}      # EDIT: soft hollows (place, radius, depth; shares of the length): eye sockets, under the lip, nose bridge
BODY_LID = {56: ((.212, .088, .220), .026, .016, .0045, .005)}      # EDIT: closed eyelid, both sides (place, bulge radius, bulge height, line half-width, line depth)
BODY_LONG = 29.0            # the length (mm) the shares above belong to
BODY_CORD = .22             # EDIT: hollow of the cord's cut face (share of its radius), so its rim shows it is cut
BODY_SCULPT = 1             # raise when the smoothing or sculpting code changes: a stored skin is then made again
BODY_LOOK = {"sss": .55, "rough": .46, "coat": .3}                                            # EDIT: skin; its one neutral colour is the token ctx
BODY_GRAIN = {21: 2.5, 28: 5.0, 35: 8.5, 56: 29.0}                                             # EDIT: skin grain follows the body's size (mm)
BODY_LIGHT = {"Key": .72, "Back": 1.5, "Back2": 1.4, "Fill": .45, "EnvKey": .55, "EnvRim": .45}      # EDIT: x the shared light rig; the ground stays dim, never a red glow (D6)
BODY_AXES = (("cranial", (0, 0, 1)), ("dorsal", (-1, 0, 0)), ("left", (0, 1, 0)))
BODY_EEVEE = 2.2             # EDIT: the light scale at which Eevee's blur equals Cycles'
BODY_SAME = {}              # --check: "" or the error of bodies.mjs (asked once)
# S1E08's own touches on the app's scene (gate asks, 26 Dec 2026; the scene file is not edited). Keys: [front, left, head, half-width, half-depth], shares of the size.
BODY_TOUCH = {      # tube: {day: keys}. Cord: a short cut stump, never a tail or limb · day 35: rounded paddle, tail in view · day 21: groove open at the head end
    "cord": {"28": [[-0.0312, 0, -0.1293, 0.0462, 0.0405], [0.08, 0, -0.112, 0.05, 0.047], [0.15, 0, -0.103, 0.048, 0.046], [0.205, 0, -0.098, 0.047, 0.045]],
             "35": [[0.0954, 0, -0.1818, 0.0594, 0.054], [0.14, 0, -0.174, 0.053, 0.049], [0.18, 0, -0.167, 0.05, 0.047], [0.215, 0, -0.161, 0.049, 0.046]],
             "56": [[0, 0, -0.17, 0.027, 0.027], [0.04, 0, -0.171, 0.027, 0.027], [0.07, 0, -0.173, 0.027, 0.027], [0.092, 0, -0.175, 0.027, 0.027]]},
    "tail": {"35": [[0.1494, 0, -0.3221, 0.0669, 0.0561], [0.265, 0, -0.305, 0.047, 0.04], [0.335, 0, -0.262, 0.031, 0.027], [0.36, 0, -0.205, 0.0165, 0.0165]]},
    "arm": {"35": [[-0.1204, 0.0863, 0.0125, 0.055, 0.0486], [-0.075, 0.135, -0.015, 0.053, 0.042], [-0.01, 0.17, -0.044, 0.062, 0.032], [0.042, 0.183, -0.071, 0.082, 0.025],
                   [0.085, 0.1889, -0.093, 0.08, 0.021], [0.118, 0.19, -0.109, 0.046, 0.015]]},
    "leg": {"28": [[0.05, 0.02, -0.3, 0.085, 0.06], [0.056, 0.03, -0.298, 0.085, 0.058], [0.061, 0.039, -0.296, 0.083, 0.056], [0.066, 0.047, -0.294, 0.08, 0.053],
                   [0.07, 0.054, -0.292, 0.074, 0.049], [0.073, 0.06, -0.29, 0.064, 0.043]],
            "35": [[0.0631, 0.0594, -0.2951, 0.0594, 0.0432], [0.0857, 0.0853, -0.2821, 0.06, 0.0393], [0.1094, 0.1079, -0.2692, 0.0608, 0.0354], [0.1354, 0.1241, -0.2562, 0.06, 0.0315],
                   [0.16, 0.134, -0.245, 0.05, 0.027], [0.183, 0.1403, -0.2353, 0.026, 0.017]]},
    "fold": {"21": [[-0.012, 0.028, -0.32, 0.012, 0.012], [-0.028, 0.0365, -0.17, 0.026, 0.025], [-0.0333, 0.04, 0, 0.0289, 0.0267], [-0.0333, 0.052, 0.1334, 0.0289, 0.0267],
                    [-0.0333, 0.08, 0.2778, 0.0289, 0.0267], [-0.0333, 0.086, 0.39, 0.0289, 0.0267], [-0.0333, 0.07, 0.452, 0.0289, 0.0267]]}}
BODY_BUTTOCK = [-0.045, 0, -0.41, 0.088, 0.09]      # day 56: the trunk's first key
BODY_CORD_ANCHOR = 0.85
BODY_ADD = (      # (tube, mirrored, across, {day: keys}). Day 56: a gentle, more human face; fuller joins; no new named structure
    ("lip-up", False, "z", {"56": [[0.212, -0.038, 0.141, 0.011, 0.009], [0.229, 0, 0.146, 0.014, 0.012], [0.212, 0.038, 0.141, 0.011, 0.009]]}),
    ("lip-low", False, "z", {"56": [[0.203, -0.032, 0.119, 0.012, 0.01], [0.218, 0, 0.116, 0.015, 0.012], [0.203, 0.032, 0.119, 0.012, 0.01]]}),
    ("chin", False, "y", {"56": [[0.14, 0, 0.09, 0.05, 0.06], [0.172, 0, 0.083, 0.032, 0.042]]}),
    ("cheek", True, "y", {"56": [[0.13, 0.095, 0.165, 0.06, 0.05], [0.172, 0.08, 0.15, 0.042, 0.036]]}),
    ("helix", True, "y", {"56": [[0.024, 0.196, 0.182, 0.008, 0.008], [0.012, 0.204, 0.204, 0.009, 0.009], [-0.014, 0.206, 0.204, 0.009, 0.009], [-0.026, 0.204, 0.176, 0.009, 0.009],
                                 [-0.016, 0.201, 0.146, 0.009, 0.009], [0.002, 0.197, 0.132, 0.01, 0.01]]}),
    ("join", False, "y", {"28": [[-0.02, 0, -0.11, 0.085, 0.075], [0.08, 0, -0.06, 0.055, 0.055], [0.14, 0, -0.045, 0.04, 0.045]],      # on later days it lies inside the body
                          "35": [[-0.12, 0, -0.1, 0.02, 0.02], [-0.1, 0, -0.1, 0.02, 0.02], [-0.08, 0, -0.1, 0.02, 0.02]],
                          "56": [[-0.1, 0, -0.15, 0.02, 0.02], [-0.09, 0, -0.15, 0.02, 0.02], [-0.08, 0, -0.15, 0.02, 0.02]]}),
    ("buttock", True, "y", {"56": [[-0.075, 0.045, -0.36, 0.1, 0.085], [-0.02, 0.062, -0.385, 0.092, 0.078], [0.035, 0.08, -0.352, 0.072, 0.064]]}))


def body_scene():
    """The app's scene with S1E08's touches (BODY_TOUCH, BODY_ADD)"""
    sc = jload(SCENES / f"{BODY_SCENE}.json")
    tubes = sc["parts"][0]["tubes"]
    by = {t["id"]: t for t in tubes}
    for n, keys in BODY_TOUCH.items():
        by[n]["keys"].update(keys)
    by["cord"]["anchor"] = BODY_CORD_ANCHOR
    by["trunk"]["keys"]["56"][0] = BODY_BUTTOCK
    for n, mirror, across, keys in BODY_ADD:
        tubes.append({"id": n, "layer": by["eye"]["layer"], "mirror": mirror, "across": across, "fine": False, "anchor": 0.5, "keys": keys})
    return sc


def body_shapes(days):
    """{day: {turn, size_mm, stage, tubes}} from the app's code (bodies.mjs, node); stops when a shape is not the accepted one"""
    import tempfile
    node = shutil.which("node") or r"C:\Program Files\nodejs\node.exe"
    with tempfile.TemporaryDirectory(prefix="s1e08-") as d:
        src, dst = Path(d) / "scene.json", Path(d) / "bodies.json"
        src.write_text(json.dumps(body_scene()), encoding="utf-8")
        r = subprocess.run([node, str(HERE.parent / "bodies.mjs"), str(src), str(dst), ",".join(str(x) for x in days)], capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=120, creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        if r.returncode:
            raise SystemExit(f"[r1a] FAILED: bodies.mjs: {(r.stdout + r.stderr).strip()[-400:]}")
        T = {int(k): v for k, v in jload(dst).items()}
    new = {k: v["print"] for k, v in T.items() if v["print"] != BODY_PRINT.get(k)}
    if new:
        raise SystemExit(f"[r1a] FAILED: the app's body shapes moved at day {', '.join(map(str, new))}: look at them, then put the new fingerprints into BODY_PRINT (shots.py): {new}")
    return T


def body_errors(name, seg, cams):
    """The --check rules of one body segment (README §8)"""
    if seg.get("build"):
        return []      # a plate made outside shots.py
    if "all" not in BODY_SAME:
        try:
            BODY_SAME["all"] = "" if body_shapes(BODY_DAYS) else "no shapes"
        except (SystemExit, OSError, KeyError, IndexError, ValueError, subprocess.SubprocessError) as e:      # KeyError: a tube that BODY_TOUCH names is gone from the scene
            BODY_SAME["all"] = f"{type(e).__name__}: {e}".replace("SystemExit: [r1a] FAILED: ", "")
    errs = [f"{name}: {BODY_SAME['all']}"] if BODY_SAME["all"] else []      # on every segment: the queue asks per shot
    if seg.get("scene") != BODY_SCENE:
        errs.append(f"{name}: a body is drawn from {BODY_SCENE}, not {seg.get('scene')}")
    try:
        bodies = [d for d, _ in seg["bodies"]] if "bodies" in seg else [seg.get("day")]
    except (TypeError, ValueError):
        return errs + [f"{name}: bodies = [[day, place], …]"]
    if not bodies or any(d not in BODY_DAYS for d in bodies):
        errs.append(f"{name}: day {bodies}: bodies exist at days {', '.join(map(str, BODY_DAYS))} only")
    if any(not isinstance(p, (int, float)) or not 0 <= p <= 1 for _, p in seg.get("bodies", [])):
        errs.append(f"{name}: a place in `bodies` is a share of the frame, 0..1")
    for cam in cams:
        try:
            v = body_cam(seg, cam)
            if min(v["ortho_mm"]) <= 0 or len(v["at"]) != 2 or v["el"][0] != v["el"][1]:
                raise ValueError
            grows, turns, fill = v["ortho_mm"][0] != v["ortho_mm"][1], v["az"][0] != v["az"][1], cam_of(seg, cam)["fill"]
            if grows and turns:
                errs.append(f"{name} {cam}: az and ortho_mm move together (one move per camera)")
            if grows and not (isinstance(fill, list) and fill[0] != fill[1]):
                errs.append(f"{name} {cam}: ortho_mm moves, so `fill` must be a pair too (the easing and label checks look at it)")
        except (IndexError, KeyError, TypeError, ValueError, ZeroDivisionError):
            errs.append(f"{name} {cam}: az, el (one value), ortho_mm (mm per frame height, above 0), fill or at missing or malformed")
    return errs


def body_cam(seg, cam):
    """{az, el, ortho_mm: (start, end), at}. A cam_short without its own ortho_mm keeps the body's size at its `fill`."""
    c = cam_of(seg, cam)
    two = lambda v: (float(v[0]), float(v[1])) if isinstance(v, list) else (float(v), float(v))  # noqa: E731
    o = two(c["ortho_mm"])
    if cam == "short" and "cam_lesson" in seg and "ortho_mm" not in seg.get("cam_short", {}):
        o = (o[1] * two(seg["cam_lesson"]["fill"])[1] / two(c["fill"])[1],) * 2
    return {"az": two(c["az"]), "el": two(c["el"]), "ortho_mm": o, "at": [float(x) for x in c.get("at", AT[cam])]}


def body_tube(t, flip):
    """(points, faces) of one closed tube"""
    import numpy as np
    R, m = np.array(t["rings"]), 40
    f = np.arange(m) / m * 2 * np.pi
    V = (R[:, None, :3] + R[:, None, 3:6] * (np.cos(f)[None, :, None] * R[:, None, None, 9]) + R[:, None, 6:9] * (np.sin(f)[None, :, None] * R[:, None, None, 10])).reshape(-1, 3)
    F = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(len(R) - 1) for j in range(m)]
    F += [tuple(range(m))[::-1], tuple((len(R) - 1) * m + j for j in range(m))]
    return V * [1, -1, 1] if flip else V, F


def body_points(data):
    """Every tube's surface points, turned as the scene turns the body: what the framing measures"""
    import numpy as np
    a = math.radians(data["turn"])
    P = np.vstack([body_tube(t, flip)[0] for t in data["tubes"] for flip in ((False, True) if t["mirror"] else (False,))])
    return P @ np.array([[math.cos(a), math.sin(a), 0], [-math.sin(a), math.cos(a), 0], [0, 0, 1]])


def body_basis(az, el):
    """columns: right, up, towards the camera (az 90 = the embryo's left side)"""
    import numpy as np
    A, E = math.radians(az), math.radians(el)
    return np.array([[-math.sin(A), math.cos(A), 0], [-math.sin(E) * math.cos(A), -math.sin(E) * math.sin(A), math.cos(E)], [math.cos(E) * math.cos(A), math.cos(E) * math.sin(A), math.sin(E)]]).T


def body_mesh(name, V, F):
    """A mesh of quads from arrays"""
    import numpy as np
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", np.asarray(V, np.float32).ravel())
    me.loops.add(F.size)
    me.loops.foreach_set("vertex_index", F.ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.arange(0, F.size, 4, dtype=np.int32))
    me.update(calc_edges=True)
    me.shade_smooth()
    return me


def body_skin(day, data):
    """tubes -> voxel union -> smoothing that spares fingers, toes and the face -> hollows, eyelids, the cord's cut face. About 35 s at day 56, so a finished
    skin is stored in <Studio home>/renders/cache (named by everything that shapes it; safe to delete)."""
    import bmesh
    import numpy as np
    from mathutils.kdtree import KDTree
    key = hashlib.sha256(json.dumps([data["tubes"], BODY_VOX[day], BODY_SMOOTH[day], BODY_KEEP, BODY_LIMBS.get(day), BODY_DENT.get(day), BODY_LID.get(day), BODY_LONG, BODY_CORD, BODY_SCULPT, bpy.app.version_string]).encode()).hexdigest()[:16]
    store, t0 = STUDIO_HOME / "renders" / "cache" / f"body{day}-{key}.npz", time.time()
    try:
        with np.load(store) as z:
            me = body_mesh(f"skin{day}", z["V"], z["F"])
        print(f"[r1a] body day {day}: stored skin, {time.time() - t0:.1f} s", flush=True)
        return me
    except Exception:  # noqa: BLE001 — no store yet, or a damaged one: make it
        pass
    V, F, W, C, n = [], [], [], [], 0
    for t in data["tubes"]:
        if day in BODY_LID and t["id"].startswith("eye"):
            continue      # closed lids are sculpted below
        w = next((x for k, x in BODY_KEEP.items() if t["id"].startswith(k)), 1.0)
        w = next((x for k, x in BODY_LIMBS.get(day, {}).items() if t["id"].startswith(k)), w)
        for flip in (False, True) if t["mirror"] else (False,):
            v, f = body_tube(t, flip)
            V.append(v)
            F += [tuple(i + n for i in q) for q in f]
            W.append(np.full(len(v), w))
            C.append(np.full(len(v), t["id"] == "cord"))
            n += len(v)
    pts, W, C = np.concatenate(V), np.concatenate(W), np.concatenate(C)
    me = bpy.data.meshes.new("tubes")
    me.from_pydata(pts.tolist(), [], F)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("tubes", me)
    bpy.context.scene.collection.objects.link(ob)
    r = ob.modifiers.new("fuse", "REMESH")
    r.mode, r.voxel_size = "VOXEL", max(np.ptp(pts, axis=0)) / BODY_VOX[day]
    fused = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    N = len(fused.vertices)
    X, E, Q = np.empty(N * 3), np.empty(len(fused.edges) * 2, np.int64), np.empty(len(fused.loops), np.int32)
    fused.vertices.foreach_get("co", X)
    fused.edges.foreach_get("vertices", E)
    fused.loops.foreach_get("vertex_index", Q)
    if len(Q) != 4 * len(fused.polygons):
        raise SystemExit(f"[r1a] FAILED: body day {day}: the fused skin is not all quads")
    bpy.data.meshes.remove(fused)
    X, E, Q = X.reshape(-1, 3), E.reshape(-1, 2), Q.reshape(-1, 4)
    kd = KDTree(len(pts))
    for i, q in enumerate(pts.tolist()):
        kd.insert(q, i)
    kd.balance()
    near = np.array([kd.find(q)[1] for q in X.tolist()])
    w, cord = W[near], C[near]      # each skin point smooths like the tube it came from
    deg = np.bincount(E.ravel(), minlength=N).astype(float)

    def lap(A):
        return np.stack([np.bincount(E[:, 0], A[E[:, 1], j], N) + np.bincount(E[:, 1], A[E[:, 0], j], N) for j in range(A.shape[1])], 1) / deg[:, None]
    ww = w[:, None]
    for _ in range(10):
        ww = lap(ww)
    for i in range(BODY_SMOOTH[day]):
        X = X + .5 * ww * (lap(X) - X)
        X = X - .505 * ww * (lap(X) - X) * (.93 if i % 2 else 0)
    L = BODY_LONG
    for c, rad, dep in BODY_DENT.get(day, []):      # hollows first, then lids and lips are smoothed back over them
        g = np.exp(-((np.linalg.norm(X - np.array(c) * L, axis=1) / (rad * L)) ** 2)) * np.clip(w * 1.1, 0, 1)
        out = X - np.array([.02, 0, .25]) * L
        X = X - (out / np.linalg.norm(out, axis=1)[:, None]) * (g * dep * L)[:, None]
    if day in BODY_LID:
        c, rad, high, lw, ld = BODY_LID[day]
        for sgn in (1, -1):
            q = X / L - np.array([c[0], sgn * c[1], c[2]])
            o = np.array([c[0] - .02, sgn * c[1], 0])
            o /= np.linalg.norm(o)
            s, z = q @ np.array([-o[1], o[0], 0]), q[:, 2]
            bulge = np.exp(-(s / (rad * 1.25)) ** 2 - (z / rad) ** 2) * high
            line = np.exp(-((z + .006 - 9 * s ** 2) / lw) ** 2) * np.exp(-(s / (rad * .95)) ** 4) * ld
            X = X + ((bulge - line) * np.exp(-((q @ o) / .05) ** 2) * np.clip(w * 1.1, 0, 1))[:, None] * o * L
    for _ in range(3):
        X = X + .5 * np.maximum(ww, .15) * (lap(X) - X)
    R = np.array(next(t for t in data["tubes"] if t["id"] == "cord")["rings"])      # the cord ends in a flat cut face with a hollow
    k = np.where(R[:, 9] > .93 * R[len(R) * 3 // 4, 9])[0][-1]
    end, rr, ax = R[k, :3], R[k, 9], R[k, :3] - R[k - 3, :3]
    ax /= np.linalg.norm(ax)
    h = (X - end) @ ax
    rad = np.linalg.norm(X - end - h[:, None] * ax, axis=1) / rr
    X = X - (np.clip(h, 0, None) * cord * (h < 2 * rr))[:, None] * ax
    h = (X - end) @ ax
    X = X - (BODY_CORD * rr * np.clip(1 - (rad / .8) ** 6, 0, 1) * (np.abs(h) < .25 * rr) * (rad < .8) * cord)[:, None] * ax
    part = store.with_name(f"{store.stem}-{os.getpid()}.tmp.npz")
    try:
        store.parent.mkdir(parents=True, exist_ok=True)
        np.savez(part, V=X.astype(np.float32), F=Q)
        os.replace(part, store)
    except OSError as e:
        try:
            part.unlink(missing_ok=True)
        except OSError:
            pass      # held by another program: harmless, the skin is made
        print(f"[r1a] body day {day}: skin not stored ({e})", flush=True)
    print(f"[r1a] body day {day}: {N} points, {time.time() - t0:.1f} s", flush=True)
    return body_mesh(f"skin{day}", X, Q)


def body_material(name, scale):
    """One neutral skin (token ctx): soft light under the surface, a paler rim, fine grain"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t, b = S.N(m.node_tree), m.node_tree.nodes["Principled BSDF"]
    c = S.hex_lin(S.TOKENS["ctx"])
    at = t.add("ShaderNodeTexCoord").outputs["Object"]
    blot = t.add("ShaderNodeTexNoise", {"Vector": at, "Scale": 2.2 / scale, "Detail": 6.0}).outputs["Fac"]
    rim = t.add("ShaderNodeLayerWeight", {"Blend": .35}).outputs["Facing"]
    col = t.mix(t.math("MULTIPLY", blot, .35), S.col4(c), S.col4(tuple(v * .72 for v in c)))
    col = t.mix(t.math("MULTIPLY", t.math("POWER", rim, 2.5), .5), col, S.col4(tuple(min(1, v * 1.7) for v in c)))
    t.link(col, b.inputs["Base Color"])
    for k, v in (("Roughness", BODY_LOOK["rough"]), ("Coat Weight", BODY_LOOK["coat"]), ("Coat Roughness", .42), ("Subsurface Weight", BODY_LOOK["sss"]),
                 ("Subsurface Radius", (1.0, .95, .92)), ("Subsurface Scale", .15 * scale)):
        b.inputs[k].default_value = v
    fine = t.add("ShaderNodeTexNoise", {"Vector": at, "Scale": 14 / scale, "Detail": 4.0}).outputs["Fac"]
    t.link(t.add("ShaderNodeBump", {"Height": fine, "Strength": .09, "Distance": .05 * scale}).outputs[0], b.inputs["Normal"])
    return m


def body_anchors(data, B):
    """{tube: its label point on the skin nearest the camera, of a pair the near one} + crown, rump; in the app's turned body space. B = body_basis of the view"""
    import numpy as np
    a = math.radians(data["turn"])
    turn, A, best = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]), {}, {}
    eye = np.array([B[0, 2], B[1, 2], 0])
    lo, hi = None, None
    for t in data["tubes"]:
        R = np.array(t["rings"])
        r = R[round(t["anchor"] * (len(R) - 1))]
        for flip in (1, -1) if t["mirror"] else (1,):
            for j in range(12):
                f = j / 6 * math.pi
                p = turn @ ((r[:3] + r[3:6] * math.cos(f) * r[9] + r[6:9] * math.sin(f) * r[10]) * [1, flip, 1])
                if t["id"] not in best or p @ eye > best[t["id"]]:
                    best[t["id"]], A[t["id"]] = p @ eye, p
        if t["size"]:      # the parts the crown-rump length is measured on
            for q in R:
                e = math.hypot(q[5] * q[9], q[8] * q[10])
                top, low = turn @ q[:3] + [0, 0, e], turn @ q[:3] - [0, 0, e]
                hi, lo = top if hi is None or top[2] > hi[2] else hi, low if lo is None or low[2] < lo[2] else lo
    return {**A, **({"crown": hi, "rump": lo} if hi is not None else {})}


def clean_blender(keep=()):
    """An empty Blender file, but for the meshes in `keep`"""
    for coll in (bpy.data.objects, bpy.data.materials, bpy.data.curves, bpy.data.lights, bpy.data.cameras, bpy.data.collections, bpy.data.meshes):
        for x in list(coll):
            if x not in keep:
                coll.remove(x)


def plate_frames(a, info, cam_id, frs, what, size, frames, times):
    """A 2D plate or the host fills this part of the shot: an even dark frame holds its place"""
    import numpy as np
    out, (w, h) = Path(a.out).resolve(), size
    im = bpy.data.images.new("plate", w, h, alpha=False)
    im.pixels.foreach_set(np.tile(np.array([0.10, 0.07, 0.07, 1.0], np.float32), w * h))
    im.file_format, im.filepath_raw = "PNG", str(out / f"{frs[0]:05d}.png")
    im.save()
    bpy.data.images.remove(im)
    for fr in frs:
        if fr != frs[0]:
            shutil.copyfile(out / f"{frs[0]:05d}.png", out / f"{fr:05d}.png")
        frames[fr] = {"anchors": {}, "bbox": [0, 0, 1, 1], "day": 0, "stage": None, "size_mm": None, "px_per_unit": 0, "axes_px": {}, "share": 0, "dist": 0, "plate": what}
        times.append(0.0)
        print(f"[r1a] {a.shot} {cam_id} frame {fr}/{info['frames']} 0.00s plate: {what}", flush=True)


def shot_files(a, info, cam_id, size, samples, frames, times, meta, tris, mm):
    """anchors.json + blender.json, as blender_main writes them"""
    out, want = Path(a.out).resolve(), wanted(a, info["frames"])
    if len(times) != len(want):
        raise RuntimeError(f"{len(times)} of {len(want)} frames rendered")
    shares = [f["share"] for f in frames.values()]
    (out / "anchors.json").write_text(json.dumps({"shot": a.shot, "cut": a.cut, "cam": f"cam_{cam_id}", "fps": FPS, "size": list(size), "labels": info["onset"], "mm_per_unit": mm, "frames": frames}), encoding="utf-8")
    bl = {"scene_hash": scene_hash(a.shot, a.cut, cam_id, {"engine": a.engine, "res": list(size), "samples": samples, "seed": a.seed}, a.timings), "code_sha256": code_hash(), "gpu": S.gpu_info(),
          "blender": bpy.app.version_string, "build_hash": bpy.app.build_hash.decode(), "engine": bpy.context.scene.render.engine, **meta, "view_transform": "AgX", "triangles": tris,
          "share_range": [min(shares), max(shares)], "timing": {"frames": len(times), "median_s": round(statistics.median(times), 2), "mean_s": round(statistics.mean(times), 2), "max_s": max(times)}}
    (out / "blender.json").write_text(json.dumps(bl, indent=1), encoding="utf-8")


def film(scene, a, size, eng, meta):
    """Frame size, AgX and engine. Cycles keeps scene.py's own path settings, as the approved S1E08 stills; R1A_TUNE = timing tests only"""
    rd = scene.render
    rd.resolution_x, rd.resolution_y, rd.resolution_percentage, rd.fps = *size, 100, FPS
    rd.image_settings.file_format, rd.image_settings.color_mode = "PNG", "RGB"
    scene.view_settings.view_transform, scene.view_settings.look = "AgX", S.AGX_LOOK
    meta["device"], meta["denoiser"] = S.engine(scene, eng)
    rd.use_persistent_data = False
    if a.engine == "cycles":
        meta["cycles"] = json.loads(os.environ.get("R1A_TUNE", "{}"))
        for k, v in meta["cycles"].items():
            if hasattr(scene.cycles, k):
                setattr(scene.cycles, k, v)
        for m in bpy.data.materials:
            m.cycles.emission_sampling = "NONE"


def snap(scene, a, info, cam_id, fr, now, last, times, meta):
    """Render one frame, or copy the one before when nothing changed (`now` = everything that moves). Returns the new `last`."""
    png, t0 = Path(a.out).resolve() / f"{fr:05d}.png", time.perf_counter()
    if last and last[0] == now:
        shutil.copyfile(last[1], png)
        meta["copied"] += 1
    else:
        scene.frame_set(fr)
        scene.render.filepath = str(png)
        bpy.ops.render.render(write_still=True)
    times.append(round(time.perf_counter() - t0, 3))
    print(f"[r1a] {a.shot} {cam_id} frame {fr}/{info['frames']} {times[-1]:.2f}s", flush=True)
    return now, png


def body_shot(a, info, spec, cam_id):
    """A whole S1E08 body shot: orthographic camera (size bars are exact), the light and background stay with the frame, the body turns and grows in it.
    A frame that shows the same as the one before is copied. Writes what blender_main writes."""
    import numpy as np
    from mathutils import Matrix, Vector
    size = w, h = size_of(a, cam_id)
    want, samples = wanted(a, info["frames"]), a.samples or (SAMPLES_PREVIEW if a.preview else SAMPLES)[a.engine]
    eng = {"engine": a.engine, "samples": samples, "seed": a.seed, "debug": a.debug}
    env_seed, ons = jload(EP / "render.json")["env_seed"], [v for v in info["onset"].values() if v is not None]
    frames, times, tris, meta, skins, shapes = {}, [], 0, {"copied": 0}, {}, None
    meta["device"], meta["denoiser"] = S.engine(bpy.context.scene, eng)      # also when only plate frames are asked for: the manifest names the engine
    for gi, seg in enumerate(spec["segs"]):
        g0, g1 = (round(share_key(x, info) * info["frames"]) for x in seg["f"])
        g0 += 1
        mine = [f for f in want if g0 <= f <= g1]
        if not mine:
            continue
        if seg.get("build"):
            plate_frames(a, info, cam_id, mine, seg["build"], size, frames, times)
            continue
        shapes = shapes or body_shapes(BODY_DAYS)
        v, n = body_cam(seg, cam_id), g1 - g0 + 1
        prog = move_progress(n, (g0 - 1) / FPS, FPS, ons)
        if "bodies" in seg:      # a line-up at one scale: each body in its own pose
            if (a.cut == "short") != (h > w):
                raise SystemExit(f"[r1a] FAILED: {a.shot} {cam_id}: a line-up is set for its own cut's frame only")
            who = [(d, [BODY_POSE[d][0]] * 2, BODY_POSE[d][1], [p, BODY_LINE_Y] if w > h else [BODY_STACK_X, p]) for d, p in seg["bodies"]]
        else:
            who = [(seg["day"], v["az"], v["el"][1], v["at"])]
        clean_blender(skins.values())
        scene = bpy.context.scene
        subj, env = bpy.data.collections.new("Subject"), bpy.data.collections.new("Environment")
        scene.collection.children.link(subj)
        scene.collection.children.link(env)
        view = body_basis(90, 4)      # the camera never turns: the body does
        right, up, back = (Vector(view[:, i].tolist()) for i in range(3))
        rot = Matrix(view.tolist()).to_4x4()
        scale = v["ortho_mm"][1] / (4.39 if w > h else 7.8)      # light, background and focus are set once, from the end of the move
        items = []
        for d, az, el, at in who:
            if d not in skins:
                skins[d] = body_skin(d, shapes[d])
            P, home = body_points(shapes[d]), body_basis(BODY_POSE[d][0], el)      # the centre is measured in the home pose, so a turning body stays put
            box = np.stack([P @ home[:, 0], P @ home[:, 1]], 1)
            ob = bpy.data.objects.new(f"Body{d}", skins[d])
            subj.objects.link(ob)
            skins[d].materials.clear()
            skins[d].materials.append(body_material(f"skin{d}", BODY_GRAIN[d] * .376))
            items.append({"day": d, "az": az, "el": el, "at": at, "ob": ob, "P": P, "mid": (box.min(0) + box.max(0)) / 2})
        cd = bpy.data.cameras.new("Cam")
        cd.type, cd.clip_start, cd.clip_end = "ORTHO", .01 * scale, 200 * scale
        cam = bpy.data.objects.new("Cam", cd)
        scene.collection.objects.link(cam)
        scene.camera = cam
        cam.matrix_world = Matrix.Translation(back * 13 * scale) @ rot
        S.light_rig(scene, subj, env, Vector((0, 0, 0)), back, scale)
        for ob in bpy.data.objects:
            if ob.type == "LIGHT":
                ob.data.energy *= BODY_LIGHT.get(ob.name, 1.0)
        S.tissue_environment(scene, env, rot, scale, 7 + env_seed)
        world = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
        scene.world, world.use_nodes = world, True
        bg = world.node_tree.nodes["Background"]
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (.20, .15, .15, 1), .22
        stop = scale / BODY_EEVEE if a.engine == "eevee" else 1      # Eevee blurs more the larger an orthographic picture is, Cycles does not: a draft gets the final's focus
        cd.dof.use_dof, cd.dof.focus_distance, cd.dof.aperture_fstop = True, 13 * scale, stop / (.60 * scale)      # EDIT: background blur
        film(scene, a, size, eng, meta)
        S.grade_nodes(scene, {"none": ["none"]})
        last = None
        for fr in mine:
            q = prog[fr - g0]
            high = v["ortho_mm"][0] + (v["ortho_mm"][1] - v["ortho_mm"][0]) * q
            cd.ortho_scale = high * max(w, h) / h
            A, lo, hi = {}, [], []
            for it in items:
                B = body_basis(it["az"][0] + (it["az"][1] - it["az"][0]) * q, it["el"])
                shift = np.array([(it["at"][0] - .5) * w / h * high, (.5 - it["at"][1]) * high]) - it["mid"]
                it["ob"].matrix_world = Matrix.Translation(right * float(shift[0]) + up * float(shift[1])) @ (Matrix((view @ B.T).tolist()) @ Matrix.Rotation(math.radians(shapes[it["day"]]["turn"]), 3, "Z")).to_4x4()
                xy = lambda p: (np.stack([np.atleast_2d(p) @ B[:, 0], np.atleast_2d(p) @ B[:, 1]], 1) + shift) / [high * w / h, high] * [1, -1] + .5  # noqa: E731,B023
                box = xy(it["P"])
                lo.append(box.min(0))
                hi.append(box.max(0))
                tag = f"@{it['day']}" if len(items) > 1 else ""
                A.update({nm + tag: [round(float(x), 4) for x in xy(p)[0]] for nm, p in body_anchors(shapes[it["day"]], B).items()})
            lo, hi, big = np.min(lo, 0), np.max(hi, 0), items[-1]
            turned = B @ np.eye(3)      # one body: its own axes; a line-up: those of its last body
            a_ = math.radians(shapes[big["day"]]["turn"])
            spin = np.array([[math.cos(a_), -math.sin(a_), 0], [math.sin(a_), math.cos(a_), 0], [0, 0, 1]])
            frames[fr] = {"anchors": A, "bbox": [round(float(x), 4) for x in (*lo, *hi)], "day": big["day"], "stage": shapes[big["day"]]["stage"], "size_mm": shapes[big["day"]]["size_mm"], "px_per_unit": round(h / high, 3),
                          "axes_px": {nm: [round(float(spin @ np.array(x) @ turned[:, 0]) * .1 * h, 1), round(-float(spin @ np.array(x) @ turned[:, 1]) * .1 * h, 1)] for nm, x in BODY_AXES},
                          "share": round(float(hi[1] - lo[1]), 3), "dist": round(13 * scale, 3)}
            bpy.context.view_layer.update()
            last = snap(scene, a, info, cam_id, fr, (round(high, 6), *(round(x, 6) for it in items for row in it["ob"].matrix_world for x in row)), last, times, meta)
        tris = max(tris, S.tri_count(bpy, scene))
        if a.debug:
            bpy.ops.wm.save_as_mainfile(filepath=str(Path(a.out).resolve() / f"seg{gi}.blend"))
    shot_files(a, info, cam_id, size, samples, frames, times, meta, tris, 1.0)


# ---- pot (S1E08 S10): a plain grey pot on a wheel, pressed by a round wooden tool. The same press dents soft clay and barely marks firmer clay. 1 unit = 1 pot of 1.5 high; no scale, no anatomy.
POT_CLAY = {"soft": ((.200, .180, .162), .42, .18), "firm": ((.36, .33, .30), .80, 0)}      # EDIT: colour, roughness, coat: wet clay is darker and shiny, firmer clay paler and matt
POT_DENT = {"none": 0, "soft": .46, "firm": .05}                                              # EDIT: depth of the press
POT_GAP = {"none": .35, "soft": -.004, "firm": .10}                                           # EDIT: from the tool's tip to the clay
POT_VIEWS = {"wide": ([("soft", "none", .55)], 0., 82), "soft": ([("soft", "soft", .16)], 0., 82), "firm": ([("firm", "firm", 0), ("soft", "soft", 2.15)], .95, 66)}      # EDIT: pots (clay, dent, x; the tool is at the first), camera x, lens
POT_H, POT_R, POT_PRESS = 1.5, .62, 205      # EDIT: height, radius; the side that is pressed, degrees (180 = screen left; a little towards the camera)


def pot_errors(name, seg):
    """The --check rules of one pot segment (README §8)"""
    return [] if seg.get("build") or seg.get("view") in list(POT_VIEWS) else [f"{name}: view {seg.get('view')!r}, known: {', '.join(POT_VIEWS)}"]


def pot_material(name, col, rough, coat=0, bump=0, bscale=30, wood=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t, b = S.N(m.node_tree), m.node_tree.nodes["Principled BSDF"]
    for k, v in (("Base Color", (*col, 1)), ("Roughness", rough), ("Coat Weight", coat), ("Coat Roughness", .25)):
        b.inputs[k].default_value = v
    if bump:
        at = t.add("ShaderNodeMapping", {"Vector": t.add("ShaderNodeTexCoord").outputs["Object"], "Scale": (1, 14, 14) if wood else (1, 1, 7)}).outputs[0]
        grain = t.add("ShaderNodeTexNoise", {"Vector": at, "Scale": bscale, "Detail": 5.0}).outputs["Fac"]
        t.link(t.add("ShaderNodeBump", {"Height": grain, "Strength": bump, "Distance": .02}).outputs[0], b.inputs["Normal"])
    return m


def pot_lathe(name, P, mat, n=96, bend=None):
    """A profile [(radius, height), …] turned round z; bend(V) reshapes the points"""
    import numpy as np
    P, th = np.array(P, float), np.arange(n) / n * 2 * np.pi
    V = np.stack([P[:, None, 0] * np.cos(th), P[:, None, 0] * np.sin(th), np.repeat(P[:, None, 1], n, 1)], -1).reshape(-1, 3)
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(P) - 1) for j in range(n)]
    me = bpy.data.meshes.new(name)
    me.from_pydata((bend(V) if bend else V).tolist(), [], F)
    me.shade_smooth()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def pot_wall(v):
    """Outer radius at a share of the height"""
    import numpy as np
    return POT_R * (.62 + .46 * np.sin(np.pi * (.10 + .80 * v)) - .06 * np.exp(-((v - .93) / .05) ** 2) + .05 * np.exp(-((v - 1) / .03) ** 2))


def pot_build(x, clay, dent):
    """One pot with its dent; returns the radius of the clay under the tool"""
    import numpy as np
    v = np.linspace(0, 1, 160)
    P = np.concatenate([[[0, 0]], np.stack([pot_wall(v), v * POT_H], 1), [[pot_wall(1.) - .02, POT_H + .028], [pot_wall(1.) - .055, POT_H + .026]],
                        np.stack([pot_wall(v[::-1]) - .075, v[::-1] * POT_H * .96 + .06], 1), [[0, .06]]])

    def press(V):
        V = V.copy()
        r, vv = np.hypot(V[:, 0], V[:, 1]) + 1e-6, V[:, 2] / POT_H
        d = np.angle(np.exp(1j * (np.arctan2(V[:, 1], V[:, 0]) - math.radians(POT_PRESS))))
        g = dent * POT_R * 1.25 * np.exp(-(d / .52) ** 2 - ((vv - .56) / .155) ** 2)
        side = dent * .10 * POT_R * (np.exp(-((np.abs(d) - 1.1) / .4) ** 2) + .5 * np.exp(-((vv - .86) / .10) ** 2 - (d / .8) ** 2))
        f = np.clip((r - g + side) / r, .05, 2)
        V[:, 0] *= f
        V[:, 1] *= f
        V[:, 2] -= dent * .10 * POT_H * np.exp(-(d / .8) ** 2) * vv ** 3      # the rim sags over the dent
        return V
    col, rough, coat = POT_CLAY[clay]
    pot_lathe("Pot", P, pot_material("clay", col, rough, coat, .16, 4), 220, press).location.x = x
    return float(pot_wall(.56)) - dent * POT_R * 1.25


def pot_shot(a, info, spec, cam_id):
    """S10: one still picture per segment (`view`), its frames copied. Composed for 16:9."""
    import numpy as np
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    size = w, h = size_of(a, cam_id)
    if h > w:
        raise SystemExit(f"[r1a] FAILED: {a.shot} {cam_id}: the clay pots are composed for 16:9 only")
    want, samples = wanted(a, info["frames"]), a.samples or (SAMPLES_PREVIEW if a.preview else SAMPLES)[a.engine]
    eng = {"engine": a.engine, "samples": samples, "seed": a.seed, "debug": a.debug}
    frames, times, tris, meta = {}, [], 0, {"copied": 0}
    meta["device"], meta["denoiser"] = S.engine(bpy.context.scene, eng)
    for gi, seg in enumerate(spec["segs"]):
        g0, g1 = (round(share_key(x, info) * info["frames"]) for x in seg["f"])
        mine = [f for f in want if g0 < f <= g1]
        if not mine:
            continue
        if seg.get("build"):
            plate_frames(a, info, cam_id, mine, seg["build"], size, frames, times)
            continue
        clean_blender()
        scene, (pots, cx, lens) = bpy.context.scene, POT_VIEWS[seg["view"]]
        wood, wheel = pot_material("wood", (.30, .17, .085), .5, .1, .06, 9, True), pot_material("wheel", (.055, .046, .040), .45, .1, .1, 8)
        A = {}
        for i, (clay, dent, x) in enumerate(pots):
            edge = pot_build(x, clay, POT_DENT[dent])
            for P in ([(0, -.09), (1.0, -.09), (1.02, -.07), (1.02, -.015), (1.0, 0), (0, 0)], [(.16, -.6), (.16, -.08)]):
                pot_lathe("Wheel", P, wheel).location.x = x
            A[f"pot-{clay}"] = (x, 0, POT_H / 2)
            if i == 0:
                u = Vector((math.cos(math.radians(POT_PRESS)), math.sin(math.radians(POT_PRESS)), .10)).normalized()
                tip, r = Vector((x, 0, .56 * POT_H)) + u * (edge + POT_GAP[dent]), .085
                tool = pot_lathe("Tool", [(r * math.sin(q), r - r * math.cos(q)) for q in np.linspace(0, math.pi / 2, 14)] + [(r, 1.0), (r * 1.1, 4)], wood)
                tool.location, tool.rotation_euler = tip, u.to_track_quat("Z", "Y").to_euler()
                A["tool"] = tuple(tip)
        pot_lathe("Table", [(0, 0), (12, 0), (300, 0)], pot_material("table", (.060, .042, .033), .7)).location.z = -.5
        for name, at, to, wide, power, col in (("Key", (-3.2, -3.6, 4.2), (0, 0, .7), 2.2, 330, (1, .93, .84)), ("Rim", (3.4, 3.2, 3.2), (0, 0, .8), 1.6, 300, (1, .86, .70)), ("Fill", (4, -4, 1.4), (0, 0, .7), 3.5, 45, (.86, .90, 1))):      # EDIT
            lamp = bpy.data.lights.new(name, "AREA")      # not scene.area(): wet clay needs the lamps' own shine
            lamp.size, lamp.energy, lamp.color = wide, power, col
            ob = bpy.data.objects.new(name, lamp)
            scene.collection.objects.link(ob)
            ob.location, ob.rotation_euler = at, (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
        world = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
        scene.world, world.use_nodes = world, True
        bg = world.node_tree.nodes["Background"]
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (.055, .038, .028, 1), .8
        cd = bpy.data.cameras.new("Cam")
        cam = bpy.data.objects.new("Cam", cd)
        scene.collection.objects.link(cam)
        scene.camera = cam
        cam.location = (cx, -9.2, 2.6)
        cam.rotation_euler = (Vector((cx, 0, .56)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cd.lens, cd.dof.use_dof, cd.dof.focus_distance, cd.dof.aperture_fstop = lens, True, 9.1, 2.0
        film(scene, a, size, eng, meta)
        scene.use_nodes = False      # no grade: a kitchen table, not tissue
        bpy.context.view_layer.update()
        see = lambda p: (lambda v: [round(v.x, 4), round(1 - v.y, 4)])(world_to_camera_view(scene, cam, Vector(p)))  # noqa: E731
        box = np.array([see(ob.matrix_world @ Vector(c)) for ob in bpy.data.objects if ob.name.startswith("Pot") for c in ob.bound_box])
        lo, hi, last = box.min(0), box.max(0), None
        for fr in mine:
            frames[fr] = {"anchors": {k: see(p) for k, p in A.items()}, "bbox": [round(float(x), 4) for x in (*lo, *hi)], "day": 0, "stage": None, "size_mm": None, "px_per_unit": 0, "axes_px": {},
                          "share": round(float(hi[1] - lo[1]), 3), "dist": 0}
            last = snap(scene, a, info, cam_id, fr, seg["view"], last, times, meta)
        tris = max(tris, S.tri_count(bpy, scene))
        if a.debug:
            bpy.ops.wm.save_as_mainfile(filepath=str(Path(a.out).resolve() / f"seg{gi}.blend"))
    shot_files(a, info, cam_id, size, samples, frames, times, meta, tris, None)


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


# --------------------------------------------------------------------------------------------- mesoderm (S1E11): the app's own shapes
# Units 0.1 mm; x + head, y + left, z + back. shapes.mjs makes the shapes from the app's code at render time, one file per day drawn.
MESO_KINDS = {"trunk": ("sc-E07.01.01", ("neural", "surface", "notochord", "paraxial", "intermediate", "parietal", "visceral", "endoderm", "amnion", "yolk"), (18, 20)),
              "back": ("sc-E06.01.02", ("neural", "surface", "notochord", "endoderm", "somites", "paraxial", "sclerotome"), (20, 24)),
              "pair9": ("sc-E06.01.02", ("neural", "surface", "notochord", "endoderm", "somites", "sclerotome"), (24, 30))}      # state: (scene, parts, days shapes.mjs fingerprints)
MESO_TOKEN = {"neural": "ecto", "surface": "ecto", "endoderm": "endo", "amnion": "ctx", "yolk": "ctx"}      # every other part = meso
MESO_CELL = {"trunk": 0.17, "pair9": 0.26, "back": 0.42}                                                     # EDIT: drawn cell size, larger than life so it reads at 720p
MESO_VOXEL = {"trunk": 0.022, "pair9": 0.035, "back": 0.06}                                                  # EDIT: mesh fineness
MESO_LOOK = {"nuc": 0.42, "border": 0.42, "pattern": 0.13, "dim": 0.84, "glow": 0.10, "lit": 0.16, "dark": 0.02, "sss": 0.5, "membrane": 0.16, "skin": 0.10}      # EDIT
MESO_LIGHT = {"Key": 0.8, "Back": 0.16, "Back2": 0.16, "Fill": 1.6, "EnvKey": 0.42, "EnvRim": 0.35}            # EDIT: x the shared light rig; the back lamps are low so the dimmed tops stay darker than the lit part
MESO_STOP = {"back": 8, "pair9": 4}                                                                                     # EDIT: x the lens stop. The back is seen at a slant: every pair must be sharp to be counted, and Eevee tears the see-through skin where it leaves the focus. pair9: the cut edge of the skin must be sharp too (G-Art). A state listed here also gets no vessels: in focus they would compete
MESO_SEAM = 0.10                                                                                            # EDIT: 0.1 mm; while the lateral plate splits, the white line between the sheets grows to full strength over a gap this wide
MESO_FADE = 0.3                                                                                             # EDIT: seconds a part takes to light up or grey out
MESO_SAME = {}                                                                                             # --check: state -> error or "" (shapes.mjs asked once)
MESO_AXES = (("cranial", (1, 0, 0)), ("dorsal", (0, 0, 1)), ("left", (0, 1, 0)))


def mesoderm_errors(name, spec, seg, cams):
    """The --check rules of one mesoderm segment (README §7: orthographic camera, so no subject share)"""
    if seg.get("build"):
        return []      # a plate made outside shots.py
    errs, kind = [], seg.get("state")
    if kind not in MESO_KINDS:
        return [f"{name}: state {kind!r}, known: {', '.join(MESO_KINDS)}"]
    scene, parts, (d0, d1) = MESO_KINDS[kind]
    if seg.get("scene") != scene:
        errs.append(f"{name}: state {kind} is drawn from {scene}, not {seg.get('scene')}")
    if f"tools/look-dev/shapes/{kind}.json" not in spec.get("files", []):
        errs.append(f"{name}: `files` must list tools/look-dev/shapes/{kind}.json (else the look id misses a change of the app's shapes)")
    if kind not in MESO_SAME:
        try:
            MESO_SAME[kind] = mesoderm_shapes(kind, None, ".") or ""
        except (SystemExit, OSError) as e:
            MESO_SAME[kind] = str(e).replace("[r1a] FAILED: ", "")
    if MESO_SAME[kind]:
        errs.append(f"{name}: {MESO_SAME[kind]}")
    if seg.get("day") is None or not all(d0 <= d <= d1 for d in days_in(seg["day"])):
        errs.append(f"{name}: day {seg.get('day')} is outside {d0}..{d1} for state {kind}")
    lit = seg.get("lit", [[0, None]])
    if not lit or lit[0][0] != 0 or any(b[0] <= a[0] for a, b in zip(lit, lit[1:])) or not isinstance(seg["f"][1], str) and lit[-1][0] >= seg["f"][1]:
        errs.append(f"{name}: lit = [[0, parts], [share of the shot, parts], …], rising, inside the segment")
    for x in sorted({p for _, ps in lit for p in ps or []} - set(parts)):
        errs.append(f"{name}: lit part {x!r} is not in state {kind} ({', '.join(parts)})")
    for cam in cams:
        c = cam_of(seg, cam)
        try:
            fine = min(ends_of(c.get("ortho_mm"))) > 0
        except (IndexError, TypeError, ValueError):
            fine = False
        if not fine:
            errs.append(f"{name} {cam}: ortho_mm (mm per frame height) missing or not above 0")
        for k, n in (("az", 0), ("el", 0), ("look", 3), ("at", 2)):
            try:
                ends_of(c[k], n)
            except (IndexError, KeyError, TypeError, ValueError):
                errs.append(f"{name} {cam}: {k} missing or malformed")
        moves = [k for k in ("az", "el", "ortho_mm", "look") if isinstance(c.get(k), list) and (k != "look" or c[k] and isinstance(c[k][0], list))]
        if len(moves) > 1 and not c.get("why"):
            errs.append(f"{name} {cam}: {', '.join(moves)} move together without a reason (why)")
    return errs


def ends_of(v, n=0):
    """(start, end) of a camera value; n = its length when it is a point"""
    two = isinstance(v, list) and (n == 0 or isinstance(v[0], list))
    if two and len(v) != 2:
        raise ValueError(v)
    a, b = v if two else (v, v)
    if n and not (len(a) == len(b) == n):
        raise ValueError(v)
    if not all(isinstance(x, (int, float)) for x in ([*a, *b] if n else [a, b])):
        raise TypeError(v)
    return a, b


def mesoderm_shapes(kind, day, folder):
    """The app's shapes at one day, made by shapes.mjs (node)"""
    node = shutil.which("node") or r"C:\Program Files\nodejs\node.exe"
    p = Path(folder) / "shapes.json"
    r = subprocess.run([node, str(HERE.parent / "shapes.mjs"), *(["--check", kind] if day is None else [str(p), f"{kind}:{day:g}"])], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise SystemExit(f"[r1a] FAILED: shapes.mjs {kind}: {(r.stdout + r.stderr).strip()[-400:]}" + (" · the app's shapes moved: look at them, then shapes.mjs --write" if r.returncode == 3 else ""))
    return None if day is None else jload(p)[f"{kind}_{day:g}"]


def mesoderm_solid(name, V, F, voxel, smooth):
    """One closed body: voxel remesh fuses the pieces, a few smoothing steps round the edges"""
    import bmesh
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in V], [], F)
    me.validate()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("tmp", me)
    bpy.context.scene.collection.objects.link(ob)
    if voxel:
        r = ob.modifiers.new("fuse", "REMESH")
        r.mode, r.voxel_size, r.use_smooth_shade = "VOXEL", voxel, True
        q = ob.modifiers.new("round", "SMOOTH")
        q.factor, q.iterations = 0.5, smooth
    done = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    done.shade_smooth()
    return done


def mesoderm_seam(lines, other, day, inner):
    """[(points, True, weight per point)]: while the lateral plate splits, an outline is only as strong as the gap beside it is wide, so no white line
    runs through a sheet that has not split yet. inner = which half of the points faces the other sheet (0 first, 1 second); day 18 and 20 are the plain looks."""
    import numpy as np
    out, start, end = [], min(1.0, (day - 18) / 0.3), min(1.0, (20 - day) / 0.4)
    for (P, _), (Q, _) in zip(lines, other):
        p, a = np.array(P, float), np.array(Q, float)
        b = np.roll(a, -1, 0)
        d = np.maximum(((b - a) ** 2).sum(1), 1e-12)
        u = np.clip(((p[:, None] - a) * (b - a)).sum(2) / d, 0, 1)
        gap = np.linalg.norm(a + (b - a) * u[..., None] - p[:, None], axis=2).min(1)
        x = np.clip((gap - 0.01) / MESO_SEAM, 0, 1)
        w = 1 - (1 - x * x * (3 - 2 * x)) * end
        half = np.arange(len(P)) // (len(P) // 2) == inner
        out.append((P, True, [float(v) for v in np.where(half, w * start, 1.0)]))
    return out


def mesoderm_rim(V, F, x0):
    """[(points, True)]: the edge of a mesh's flat face at x = x0, one closed line per body"""
    import numpy as np
    ids, cap = {}, []
    key = [ids.setdefault(tuple(np.round(v[1:], 3)), len(ids)) for v in V]      # corners that share a place are one point
    pts = {k: (float(v[1]), float(v[2])) for k, v in zip(key, V) if abs(v[0] - x0) < 1e-3}
    for f in F:
        if all(abs(V[i][0] - x0) < 1e-3 for i in f) and len({key[i] for i in f}) == 3:
            cap.append([key[i] for i in f])
    seen = {}
    for f in cap:
        for e in zip(f, f[1:] + f[:1]):
            seen[frozenset(e)] = seen.get(frozenset(e), 0) + 1
    near = {}
    for e, n in seen.items():      # an edge that only one triangle has is on the rim
        if n == 1:
            a, b = e
            near.setdefault(a, []).append(b)
            near.setdefault(b, []).append(a)
    out = []
    while near:
        run = [next(iter(near))]
        while run[-1] in near:
            nxt = [q for q in near.pop(run[-1]) if q in near]
            if not nxt:
                break
            run.append(nxt[0])
        if len(run) > 2:
            out.append(([pts[k] for k in run], True))
    return out


def mesoderm_parts(kind, data):
    """{part: (mesh, outlines on the cut face [(points, closed[, weight per point])])}"""
    import bmesh
    import numpy as np
    from mathutils import Matrix
    out, vox = {}, MESO_VOXEL[kind]
    if kind != "trunk":
        for p in data["pieces"]:
            n = p["name"]
            if n == "crest":
                continue      # not in this episode: never named, so never drawn
            if "cells" in p:
                bm = bmesh.new()
                for c in p["cells"]:
                    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=p["r"] * 1.12, matrix=Matrix.Translation(c))
                me = bpy.data.meshes.new(n)
                bm.to_mesh(me)
                bm.free()
                me.shade_smooth()
            else:
                V, F = np.array(p["pos"]).reshape(-1, 3), np.array(p["idx"]).reshape(-1, 3)
                me = mesoderm_solid(n, V.tolist(), F.tolist(), vox if n in ("somites", "paraxial", "neural", "notochord") else 0, 5 if n in ("somites", "paraxial") else 3)
            out[n] = (me, mesoderm_rim(V, F, data["x0"]) if kind == "pair9" and n == "somites" else [])      # one rule: a lit part of a cut face has the white outline; the back view has no cut face
        return out

    def halves(q):
        """an outline and its mirror; one piece where the two meet on the midline"""
        P = q["pts"]
        M = [[-y, z] for y, z in P]
        if not q["mirror"]:
            return [P]
        if abs(P[0][0]) < 0.02 and abs(P[-1][0]) < 0.12:
            return [P + [m for i, m in enumerate(M[::-1]) if not (i == len(M) - 1 and abs(m[0]) < 1e-3)]]
        return [P, M]

    Q = {q["id"]: halves(q) for q in data["shapes"] if q["draw"]}
    bodies = {n: (pol, [(P, True) for P in pol]) for n, pol in Q.items()}
    if data["day"] <= 18:      # one sheet: both halves of the lateral strip are one body, with one outline that stays open at the rim
        a, b = bodies.pop("parietal")[0], bodies.pop("visceral")[0]
        rim = [(v[len(v) // 2:] + p[:len(p) // 2], False) for p, v in zip(a, b)]      # visceral tip -> inner end -> parietal tip
        bodies["lateral"] = (a + b, rim)
    elif data["day"] < 20:
        a, b = bodies["parietal"], bodies["visceral"]
        bodies["parietal"], bodies["visceral"] = (a[0], mesoderm_seam(a[1], b[1], data["day"], 1)), (b[0], mesoderm_seam(b[1], a[1], data["day"], 0))
    for n, (pol, lines) in bodies.items():
        V, F = [], []
        for P in pol:      # a slab 0.1 mm thick
            k, b = len(P), len(V)
            V += [(-0.5, *p) for p in P] + [(0.5, *p) for p in P]
            F += [tuple(range(b, b + k)), tuple(range(b + 2 * k - 1, b + k - 1, -1))] + [(b + i, b + (i + 1) % k, b + k + (i + 1) % k, b + k + i) for i in range(k)]
        out[n] = (mesoderm_solid(n, V, F, vox, 4 if n in ("amnion", "yolk") else 6), lines)
    return out


def mesoderm_tissue(name, token, cell, alpha=1.0):
    """Cells with nuclei and pale borders, a pattern per layer (H5). Live values: dim (0..1 grey), on (0..1 lit)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = S.N(m.node_tree)
    b, o = m.node_tree.nodes["Principled BSDF"], m.node_tree.nodes["Material Output"]
    dim, on, look = t.value("dim", 0.0), t.value("on", 0.0), MESO_LOOK
    at = t.add("ShaderNodeTexCoord").outputs["Object"]
    c = S.col4(S.hex_lin(S.ALBEDO_ALL[token]))
    grid = {"Vector": at, "Scale": 1 / cell, "Randomness": 0.75}
    mid = t.add("ShaderNodeTexVoronoi", grid).outputs["Distance"]
    edge = t.add("ShaderNodeTexVoronoi", grid, feature="DISTANCE_TO_EDGE").outputs["Distance"]
    nuc = t.add("ShaderNodeMapRange", {"Value": mid, "From Min": 0.34, "From Max": 0.24}).outputs["Result"]
    border = t.add("ShaderNodeMapRange", {"Value": edge, "From Min": 0.09, "From Max": 0.02}).outputs["Result"]
    base = c
    if token != "ctx":
        if token == "ecto":
            mark = t.math("LESS_THAN", t.add("ShaderNodeTexVoronoi", {"Vector": at, "Scale": 1 / (cell * 0.75), "Randomness": 0.0}).outputs["Distance"], 0.26)
        else:
            diag = token == "meso"
            w = t.add("ShaderNodeTexWave", {"Vector": at, "Distortion": 0.0, "Scale": 2 * math.pi / ((10 * math.sqrt(2) if diag else 20) * cell * 0.8)}, bands_direction="DIAGONAL" if diag else "Z")
            mark = t.math("GREATER_THAN", w.outputs["Fac"], 0.74)
        base = t.mix(t.math("MULTIPLY", mark, look["pattern"]), c, (0, 0, 0, 1))
    pale = S.col4(tuple(0.45 * x + 0.55 * y for x, y in zip(c[:3], (1.0, 0.93, 0.86))))
    col = t.mix(t.math("MULTIPLY", border, look["border"]), base, pale)
    col = t.mix(t.math("MULTIPLY", nuc, look["nuc"]), col, S.col4(tuple(x * 0.22 for x in c[:3])))
    grey = t.mix(t.math("MULTIPLY", border, 0.5), (0.075, 0.070, 0.080, 1), (0.20, 0.185, 0.195, 1))
    col = t.mix(t.math("MULTIPLY", dim, look["dim"]), col, grey)
    t.link(col, b.inputs["Base Color"])
    t.link(col, b.inputs["Emission Color"])
    glow = t.math("ADD", look["glow"], t.math("ADD", t.math("MULTIPLY", on, look["lit"] - look["glow"]), t.math("MULTIPLY", dim, look["dark"] - look["glow"])))
    t.link(glow, b.inputs["Emission Strength"])
    for k, v in (("Roughness", 0.38), ("Coat Weight", 0.35), ("Coat Roughness", 0.25), ("Subsurface Weight", look["sss"]), ("Subsurface Radius", (1.0, 0.62, 0.45)), ("Subsurface Scale", cell * 0.3)):
        b.inputs[k].default_value = v
    if alpha < 1:
        rim = t.math("POWER", t.add("ShaderNodeLayerWeight", {"Blend": 0.3}).outputs["Facing"], 1.6)
        see = t.math("ADD", alpha, t.math("MULTIPLY", rim, 0.45), True)
        mixed = t.add("ShaderNodeMixShader", {0: see, 1: t.add("ShaderNodeBsdfTransparent").outputs[0], 2: b.outputs[0]})
        t.link(mixed.outputs[0], o.inputs["Surface"])
        m.surface_render_method = "DITHERED"
    return m


def mesoderm_lit(seg, share, dur):
    """{part: (dim, on)} at a share of the shot: a change of `lit` fades in over MESO_FADE seconds. "lateral" = the one sheet of day 18."""
    keys = seg.get("lit", [[0, None]])
    i = max(k for k, x in enumerate(keys) if k == 0 or x[0] <= share + 1e-9)
    w = 1.0 if i == 0 else min(1.0, max(0.0, (share - keys[i][0]) * dur / MESO_FADE))

    def of(parts, n):
        if parts is None:
            return 0.0, 0.0
        yes = n in parts or n == "lateral" and bool({"parietal", "visceral"} & set(parts))
        return (0.0, 1.0) if yes else (1.0, 0.0)
    out = {}
    for n in (*MESO_KINDS[seg["state"]][1], "lateral"):
        a, b = of(keys[max(0, i - 1)][1], n), of(keys[i][1], n)
        out[n] = tuple(round(x + (y - x) * w, 4) for x, y in zip(a, b))
    return out


def mesoderm_anchors(kind, data):
    """Label points in scene units. No suffix = the embryo's right (the frame's right, seen from the tail), _b = its left."""
    A = {}

    def both(n, x, y, z):
        A[n], A[n + "_b"] = (x, -y, z), (x, y, z)
    if kind == "trunk":
        for q in data["shapes"]:
            both(q["id"], -0.5, *q["anchor"])
        both("lateral", -0.5, 2.7, -0.06)
    else:
        n = min(5, len(data["som"])) if kind == "back" else 0
        if n:
            x, y, z, rz = data["som"][n - 1][:4]
            both("somite", x, y + 0.3, z + rz)
        if kind == "pair9":
            A["neural-cut"] = (data["x0"], 0, data["anchors"]["neural-cut"][2] * 2 - 0.25)
            s9, h = data["s9"], 0.776 - 1.45      # the lower outer edge of the muscle plate: `ring` "s9-lower-edge" (not drawn here)
            both("s9-lower-edge", data["x0"], s9["y"] + 0.82 * s9["ry"] * math.cos(h), s9["z"] + 0.82 * s9["rz"] * math.sin(h))
    return A


def mesoderm_shot(a, info, spec, cam_id):
    """A whole S1E11 shot (its own frame loop: the camera is orthographic, so size bars are exact, and a frame that shows the same as the one
    before is copied, not rendered again). Writes what blender_main writes: 00001.png …, anchors.json, blender.json."""
    import tempfile
    import numpy as np
    from mathutils import Matrix, Vector
    env_seed = jload(EP / "render.json")["env_seed"]
    w, h = size_of(a, cam_id)
    n_all, want, out = info["frames"], wanted(a, info["frames"]), Path(a.out).resolve()
    samples = a.samples or (SAMPLES_PREVIEW if a.preview else SAMPLES)[a.engine]
    ons = [v for v in info["onset"].values() if v is not None]
    frames, times, shares, probes, tris, meta, checked = {}, [], [], {}, 0, {"copied": 0}, set()
    eng = {"engine": a.engine, "samples": samples, "seed": a.seed, "debug": a.debug}
    meta["device"], meta["denoiser"] = S.engine(bpy.context.scene, eng)      # also when only plate frames are asked for: the manifest names the engine
    if a.engine == "cycles":
        meta["cycles"] = {**CYCLES, **json.loads(os.environ.get("R1A_TUNE", "{}"))}
    tmp = tempfile.TemporaryDirectory(prefix="s1e11-")
    for gi, seg in enumerate(spec["segs"]):
        g0, g1 = (round(share_key(x, info) * n_all) for x in seg["f"])
        g0 += 1
        mine = [f for f in want if g0 <= f <= g1]
        if not mine:
            continue
        for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.curves, bpy.data.lights, bpy.data.cameras, bpy.data.collections):
            for x in list(coll):
                coll.remove(x)
        scene, rd = bpy.context.scene, bpy.context.scene.render
        if seg.get("build"):      # a 2D plate or the host fills this part of the shot: an even dark frame holds its place
            im = bpy.data.images.new("plate", w, h, alpha=False)
            im.pixels.foreach_set(np.tile(np.array([0.10, 0.07, 0.07, 1.0], np.float32), w * h))
            im.file_format = "PNG"
            im.filepath_raw = str(out / f"{mine[0]:05d}.png")
            im.save()
            for fr in mine:
                if fr != mine[0]:
                    shutil.copyfile(out / f"{mine[0]:05d}.png", out / f"{fr:05d}.png")
                frames[fr] = {"anchors": {}, "bbox": [0, 0, 1, 1], "day": 0, "stage": None, "size_mm": None, "px_per_unit": 0, "axes_px": {}, "share": 0, "dist": 0, "plate": seg["build"]}
                times.append(0.0)
                print(f"[r1a] {a.shot} {cam_id} frame {fr}/{n_all} 0.00s plate: {seg['build']}", flush=True)
            bpy.data.images.remove(im)
            continue
        kind, c, n = seg["state"], cam_of(seg, cam_id), g1 - g0 + 1
        if kind not in checked:
            mesoderm_shapes(kind, None, tmp.name)
            checked.add(kind)
        prog = move_progress(n, (g0 - 1) / FPS, FPS, ons)
        ends = {k: ends_of(c[k], m) for k, m in (("az", 0), ("el", 0), ("ortho_mm", 0), ("look", 3), ("at", 2))}

        def place(q):
            """(camera turn, the point in the middle of the frame, frame height in units)"""
            v = {k: np.asarray(x, float) + (np.asarray(y, float) - np.asarray(x, float)) * q for k, (x, y) in ends.items()}
            A_, E_ = math.radians(v["az"]), math.radians(v["el"])
            right = Vector((-math.sin(A_), math.cos(A_), 0))
            up = Vector((-math.sin(E_) * math.cos(A_), -math.sin(E_) * math.sin(A_), math.cos(E_)))
            back = Vector((math.cos(E_) * math.cos(A_), math.cos(E_) * math.sin(A_), math.sin(E_)))
            high = float(v["ortho_mm"]) * 10
            mid = Vector(v["look"].tolist()) - right * float((v["at"][0] - 0.5) * w / h * high) - up * float((0.5 - v["at"][1]) * high)
            return Matrix((right, up, back)).transposed().to_4x4(), mid, high

        subj, env = bpy.data.collections.new("Subject"), bpy.data.collections.new("Environment")
        scene.collection.children.link(subj)
        scene.collection.children.link(env)
        rot, mid, high = place(0.5)      # lights, background and focus are set once, from the middle of the move
        scale = high / (4.39 if w > h else 7.8)
        cd = bpy.data.cameras.new("Cam")
        cd.type, cd.clip_start, cd.clip_end = "ORTHO", 0.01 * scale, 200 * scale
        cam = bpy.data.objects.new("Cam", cd)
        scene.collection.objects.link(cam)
        scene.camera = cam
        S.light_rig(scene, subj, env, mid, rot.to_3x3() @ Vector((0, 0, 1)), scale)
        for ob in bpy.data.objects:
            if ob.type == "LIGHT":
                ob.data.energy *= MESO_LIGHT.get(ob.name, 1.0)
                ob.visible_glossy = False      # at 8 degrees the flat tops would mirror the back lamp itself: a cream patch with a hard edge (G-Art)
        S.tissue_environment(scene, env, Matrix.Translation(mid) @ rot, scale, a.seed + env_seed, vessels=kind not in MESO_STOP)
        world = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
        scene.world, world.use_nodes = world, True
        bg = world.node_tree.nodes["Background"]
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.20, 0.16, 0.16, 1), 0.35
        cd.dof.use_dof, cd.dof.focus_distance, cd.dof.aperture_fstop = True, 13 * scale - (0.5 if kind == "trunk" else 0), MESO_STOP.get(kind, 1) / (0.60 * scale)
        rd.resolution_x, rd.resolution_y, rd.resolution_percentage, rd.fps = w, h, 100, FPS
        rd.image_settings.file_format, rd.image_settings.color_mode = "PNG", "RGB"
        scene.view_settings.view_transform, scene.view_settings.look = "AgX", S.AGX_LOOK
        meta["device"], meta["denoiser"] = S.engine(scene, eng)
        rd.use_persistent_data = False      # the shapes are new on every rendered frame
        if a.engine == "cycles":
            for k, v in meta["cycles"].items():
                if hasattr(scene.cycles, k):
                    setattr(scene.cycles, k, v)
        mats = {}
        for p in (*MESO_KINDS[kind][1], "lateral"):
            see = MESO_LOOK["membrane"] if p in ("amnion", "yolk") else MESO_LOOK["skin"] if p == "surface" and kind != "trunk" else 1.0
            mats[p] = mesoderm_tissue(p, MESO_TOKEN.get(p, "meso"), MESO_CELL[kind], see)
        white = S.flat_emission("outline", (1.0, 0.93, 0.86), 1.1)
        if a.engine == "cycles":
            for m in bpy.data.materials:
                m.cycles.emission_sampling = "NONE"      # the tissue's own glow is a look, not a lamp
        layers = {}
        for p in mats:
            if MESO_TOKEN.get(p, "meso") != "ctx":
                layers.setdefault(MESO_TOKEN.get(p, "meso"), []).append(f"Part_{p}")
        nt, crypto, graded, raw = S.grade_nodes(scene, {**layers, "outline": ["Outline"]})
        if a.probe:
            S.probe_outputs(nt, crypto, graded, raw, out / "probe", list(layers.items()))
        last, shown, data, bodies = None, None, None, {}
        for fr in mine:
            k = fr - g0
            q, f = prog[k], k / max(1, n - 1)
            day = round(track(seg["day"], f), 2)
            rot, mid, high = place(q)
            lit = mesoderm_lit(seg, (fr - 1) / max(1, n_all), info["dur"])
            if day != shown:
                for ob in [x for x in bpy.data.objects if x.name.startswith("Part_")]:
                    bpy.data.objects.remove(ob)
                for me, _ in bodies.values():
                    bpy.data.meshes.remove(me)
                data = {**mesoderm_shapes(kind, day, tmp.name), "day": day}
                bodies, shown = mesoderm_parts(kind, data), day
                for p, (me, _) in bodies.items():
                    me.materials.clear()
                    me.materials.append(mats[p])
                    subj.objects.link(bpy.data.objects.new(f"Part_{p}", me))
            for p in bodies:
                S.set_values(mats[p], dim=lit[p][0], on=lit[p][1])
            old = bpy.data.objects.get("Outline")
            if old:
                cu = old.data
                bpy.data.objects.remove(old)
                bpy.data.curves.remove(cu)
            cu = bpy.data.curves.new("Outline", "CURVE")      # a white line round each lit part of a cut face
            cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", high * 0.0016, 2
            for p, (_, lines) in bodies.items():
                for P, closed, *w8 in lines if lit[p][1] > 0 else []:
                    s = cu.splines.new("POLY")
                    s.points.add(len(P) - 1)
                    s.use_cyclic_u = closed
                    for pt, (y, z), k8 in zip(s.points, P, w8[0] if w8 else [1.0] * len(P)):
                        pt.co, pt.radius = (-0.515 if kind == "trunk" else data["x0"] - 0.015, y, z, 1), lit[p][1] * k8
            cu.materials.append(white)
            line = bpy.data.objects.new("Outline", cu)
            subj.objects.link(line)
            line.visible_shadow = False
            cd.ortho_scale = high * max(w, h) / h
            cam.matrix_world = Matrix.Translation(mid + rot.to_3x3() @ Vector((0, 0, 13 * scale))) @ rot
            bpy.context.view_layer.update()
            R3 = np.array(rot.to_3x3())
            to2d = lambda P: np.stack([0.5 + (np.atleast_2d(P) - np.array(mid)) @ R3[:, 0] / (high * w / h), 0.5 - (np.atleast_2d(P) - np.array(mid)) @ R3[:, 1] / high], 1)  # noqa: E731
            box = to2d(np.vstack([np.array(bpy.data.objects[f"Part_{p}"].bound_box) for p in bodies if p not in ("amnion", "yolk")]))
            lo, hi = box.min(0), box.max(0)
            shares.append(round(float(hi[1] - lo[1]), 3))
            frames[fr] = {"anchors": {nm: [round(float(x), 4) for x in to2d(p)[0]] for nm, p in mesoderm_anchors(kind, data).items()},
                          "bbox": [round(float(x), 4) for x in (*lo, *hi)], "day": round(day, 3), "stage": data["stage"], "size_mm": data["size"], "px_per_unit": round(h / high, 2),
                          "axes_px": {nm: [round(float(np.dot(v, R3[:, 0])) * 0.5 * h / high, 1), round(-float(np.dot(v, R3[:, 1])) * 0.5 * h / high, 1)] for nm, v in MESO_AXES},
                          "share": shares[-1], "dist": round(13 * scale, 3), **({"ring": seg["ring"]} if seg.get("ring") else {})}
            now, png = (day, tuple(sorted(lit.items())), tuple(round(x, 6) for row in cam.matrix_world for x in row), round(high, 6)), out / f"{fr:05d}.png"
            t0 = time.perf_counter()
            if last and last[0] == now and not a.probe:
                shutil.copyfile(last[1], png)
                meta["copied"] += 1
            else:
                scene.frame_set(fr)
                rd.filepath = str(png)
                bpy.ops.render.render(write_still=True)
                tris = max(tris, S.tri_count(bpy, scene))
            last = (now, png)
            times.append(round(time.perf_counter() - t0, 3))
            print(f"[r1a] {a.shot} {cam_id} frame {fr}/{n_all} {times[-1]:.2f}s day {day:g}", flush=True)
            if a.probe:
                probes[fr] = S.delta_e_probe_at(out / "probe", fr, png, tuple(layers), S.TOKENS_ALL)
        if a.debug:
            bpy.ops.wm.save_as_mainfile(filepath=str(out / f"seg{gi}.blend"))
    tmp.cleanup()
    if len(times) != len(want):
        raise RuntimeError(f"{len(times)} of {len(want)} frames rendered")
    (out / "anchors.json").write_text(json.dumps({"shot": a.shot, "cut": a.cut, "cam": f"cam_{cam_id}", "fps": FPS, "size": [w, h], "labels": info["onset"], "mm_per_unit": 0.1, "frames": frames}), encoding="utf-8")
    bl = {"scene_hash": scene_hash(a.shot, a.cut, cam_id, {"engine": a.engine, "res": [w, h], "samples": samples, "seed": a.seed}, a.timings), "code_sha256": code_hash(), "gpu": S.gpu_info(),
          "blender": bpy.app.version_string, "build_hash": bpy.app.build_hash.decode(), "engine": bpy.context.scene.render.engine, **meta, "view_transform": "AgX", "triangles": tris,
          "share_range": [min(shares, default=0), max(shares, default=0)],
          "timing": {"frames": len(times), "median_s": round(statistics.median(times), 2), "mean_s": round(statistics.mean(times), 2), "max_s": max(times)}}
    if probes:
        bl["delta_e00"] = probes
    (out / "blender.json").write_text(json.dumps(bl, indent=1), encoding="utf-8")


# --------------------------------------------------------------------------------- fold + wall (S1E13; S1E15 and S1E16 use wall): the app's own shapes
# folds.mjs makes the shapes from the app's code at render time, all days of a segment in one call. Points: fold [x head, z back], wall [y left, z back], 0.1 mm.
# The subject is scaled so that the frame, its light and its background stay the same while the body grows; size bars come from px_per_unit, so they are exact.
FOLD_KIND = ("sc-E06.03.01", (18, 35), 28)      # (scene, days, the day whose lengths carry the pattern, so it moves with the tissue)
WALL_KIND = ("sc-E07.01.01", (18, 28), 24)
SLICE_CELL = 0.083                 # EDIT: drawn cell and pattern size, for a frame 4.39 high
SLICE_DEEP = 0.4                   # EDIT: depth of the pattern, share of the real depth: longer cells, so few cell walls lie flat in the cut
SLICE_LINE = 0.6                   # EDIT: outline of a thin sheet, x the outline of a solid part
SLICE_FADE = 0.3                   # EDIT: seconds a part takes to light up or grey out
SLICE_LIGHT = {"Key": 0.8, "Back": 0.16, "Back2": 0.16, "Fill": 1.6, "EnvKey": 0.42, "EnvRim": 0.35}      # EDIT: x the shared light rig (as S1E11's cut faces)
SLICE_SAME = {}                    # --check: kind -> error or "" (folds.mjs asked once per process and state of the shapes)
FOLD_LIT = {"amnion": ("amnion",), "yolk": ("yolk-wall",), "lining": ("yolk-lining",), "stalk": ("stalk",), "allantois": ("allantois",), "ectoderm": ("skin-", "mouth-skin", "cloacal-skin"), "neural": ("neural",),
            "mesoderm": ("back-meso", "chest-wall", "gut-meso", "tail-wall", "notochord", "rim"), "heart": ("heart",), "septum": ("septum",), "endoderm": ("gut-", "mouth-gut", "cloacal-gut"),
            "liver": ("liver", "cord-"), "lung": ("lung-",), "pancreas": ("pancreas-",)}      # lit part: the shapes it names (start of the id; the first group that fits)
FOLD_TOKEN = {"amnion": "ctx", "yolk": "ctx", "stalk": "ctx", "lining": "endo", "allantois": "endo", "endoderm": "endo", "liver": "endo", "lung": "endo", "pancreas": "endo", "ectoderm": "ecto", "neural": "ecto"}      # every other part = meso
FOLD_WIDE = {"amnion": 0.0058, "yolk-wall": 0.0058}      # EDIT: least width of a thin sheet, share of the day's frame: under 3 pixels it would flicker
FOLD_ROUND = ("gut-front", "gut-back", "gut-tail", "allantois", "yolk-lining", "yolk-wall", "cloacal-gut", "mouth-gut")      # sheets that go on in each other
FOLD_PATTERN = 1.6                 # EDIT: x the pattern strength of the wall and of S1E11: the cut is larger and has no cells
WALL_LIT = {n: (n,) for n in ("neural", "surface", "notochord", "paraxial", "intermediate", "parietal", "visceral", "endoderm", "amnion", "yolk")}
WALL_TOKEN = {"neural": "ecto", "surface": "ecto", "endoderm": "endo", "amnion": "ctx", "yolk": "endo"}      # every other part = meso. The yolk sac is drawn as its lining, as in the fold
WALL_WIDE = {"parietal": 0.0095, "visceral": 0.0095, "endoderm": 0.0095, "amnion": 0.0058, "yolk": 0.0058}      # EDIT: as FOLD_WIDE
WALL_DEEP = 0.07                   # EDIT: half depth of the slice, share of the day's frame


def slice_shapes(kind, days, folder):
    """{day: the app's shapes}, made by folds.mjs (node) in one call; days None = are they still the accepted ones?"""
    node = shutil.which("node") or r"C:\Program Files\nodejs\node.exe"
    p = Path(folder) / f"{kind}.json"
    try:
        r = subprocess.run([node, str(HERE.parent / "folds.mjs"), *(["--check", kind] if days is None else [str(p), f"{kind}:{','.join(f'{d:g}' for d in days)}"])], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise SystemExit(f"[r1a] FAILED: folds.mjs {kind}: {e}")
    if r.returncode:
        raise SystemExit(f"[r1a] FAILED: folds.mjs {kind}: {(r.stdout + r.stderr).strip()[-400:]}" + (" · the app's shapes moved: look at them, then folds.mjs --write" if r.returncode == 3 else ""))
    if days is None:
        return None
    got = jload(p)
    return {d: got[f"{kind}_{d:g}"] for d in days}


def slice_day(v, f):
    """The day at segment share f. number | [a, b] | [[share, day], …]: one movement through all keys (slow in, slow out, no stop at a key in between); equal days = a hold"""
    if isinstance(v, (int, float)):
        return round(float(v), 3)
    K = v if isinstance(v[0], list) else [[0, v[0]], [1, v[1]]]
    if f <= K[0][0] or f >= K[-1][0]:
        return round(float(K[0][1] if f <= K[0][0] else K[-1][1]), 3)
    s = [(b[1] - a[1]) / (b[0] - a[0]) for a, b in zip(K, K[1:])]
    m = [0.0, *(2 * x * y / (x + y) if x * y > 0 else 0.0 for x, y in zip(s, s[1:])), 0.0]
    i = max(k for k in range(len(K) - 1) if K[k][0] <= f)
    L = K[i + 1][0] - K[i][0]
    t = (f - K[i][0]) / L
    return round(K[i][1] * (1 + 2 * t) * (1 - t) ** 2 + m[i] * L * t * (1 - t) ** 2 + K[i + 1][1] * t * t * (3 - 2 * t) + m[i + 1] * L * t * t * (t - 1), 3)


def slice_ends(v, what):
    """(start, end) of a camera value. what = "number", "at" (two shares) or "look" (a point of the cut [a, b] in 0.1 mm, or an anchor's name)"""
    num = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)  # noqa: E731
    one = num if what == "number" else lambda x: what == "look" and isinstance(x, str) or isinstance(x, list) and len(x) == 2 and all(num(y) for y in x)
    if one(v):
        return v, v
    if isinstance(v, list) and len(v) == 2 and all(one(x) for x in v):
        return v[0], v[1]
    raise ValueError(v)


def slice_errors(name, spec, seg, cams, kind, about, parts):
    """The --check rules of one fold or wall segment (README §9: orthographic camera, so no subject share)"""
    import tempfile
    scene, (d0, d1), _ = about
    errs, need = [], f"tools/look-dev/shapes/{kind}.json"
    if seg.get("scene") != scene:
        errs.append(f"{name}: state {kind} is drawn from {scene}, not {seg.get('scene')}")
    if need not in spec.get("files", []):
        errs.append(f"{name}: `files` must list {need} (else the look id misses a change of the app's shapes)")
    try:
        sig = (kind, *(p.stat().st_mtime_ns for p in (SCENES / f"{scene}.json", REPO / "src/js/14-scene3d.mjs", REPO / need, HERE.parent / "folds.mjs")))
        if sig not in SLICE_SAME:
            slice_shapes(kind, None, ".")
            SLICE_SAME[sig] = ""
    except (SystemExit, OSError) as e:
        errs.append(f"{name}: {str(e).replace('[r1a] FAILED: ', '')}")
    day = seg.get("day")
    try:
        fine = all(d0 <= d <= d1 for d in days_in(day)) and (not isinstance(day, list) or (len(day) > 1 and all(len(x) == 2 for x in day) and all(b[0] > a[0] for a, b in zip(day, day[1:])) if isinstance(day[0], list) else len(day) == 2))
    except (IndexError, TypeError, ValueError):
        fine = False
    if not fine:
        errs.append(f"{name}: day {day} is malformed or outside {d0}..{d1} for state {kind}")
    lit = seg.get("lit", [[0, None]])
    if not isinstance(lit, list) or not all(isinstance(x, list) and len(x) == 2 for x in lit):
        return [*errs, f"{name}: lit = [[0, parts], [share of the shot, parts], …]"]
    if not lit or lit[0][0] != 0 or any(b[0] <= a[0] for a, b in zip(lit, lit[1:])) or not isinstance(seg["f"][1], str) and lit[-1][0] >= seg["f"][1]:
        errs.append(f"{name}: lit = [[0, parts], [share of the shot, parts], …], rising, inside the segment")
    for x in sorted({p for _, ps in lit for p in ps or []} - set(parts)):
        errs.append(f"{name}: lit part {x!r} is not in state {kind} ({', '.join(parts)})")
    for cam in cams:
        c = cam_of(seg, cam)
        if ("fit" in c) == ("ortho_mm" in c):
            errs.append(f"{name} {cam}: give fit (x the day's frame) or ortho_mm (mm per frame height), one of them")
        moves = []
        for k, what in (("az", "number"), ("el", "number"), ("fit" if "fit" in c else "ortho_mm", "number"), ("look", "look"), ("at", "at")):
            try:
                x, y = slice_ends(c[k], what)
                if x != y:
                    moves.append(k)
                if k in ("fit", "ortho_mm") and min(x, y) <= 0:
                    raise ValueError(k)
            except (KeyError, TypeError, ValueError):
                errs.append(f"{name} {cam}: {k} missing or malformed")
        if len(moves) > 1 and not c.get("why"):
            errs.append(f"{name} {cam}: {', '.join(moves)} move together without a reason (why)")
    words = {x for cam in cams for v in [cam_of(seg, cam).get("look")] for x in (v if isinstance(v, list) else [v]) if isinstance(x, str)} | ({seg["ring"]} if seg.get("ring") else set())
    if words and not errs:      # a named point must be there on every day of the segment
        try:
            with tempfile.TemporaryDirectory(prefix="slice-") as tmp:
                got_days = slice_shapes(kind, sorted({min(days_in(day)), max(days_in(day))}), tmp)
        except (SystemExit, OSError) as e:
            return [*errs, f"{name}: {str(e).replace('[r1a] FAILED: ', '')}"]
        for d, got in got_days.items():
            have = {q["id"] for q in got["shapes"]}
            if kind == "wall":
                have = {x + s for x in have | {"somatopleure", "splanchnopleure", "place-above", "place-below"} | ({"place-inside"} if "cavity" in have else set()) for s in ("", "_b")}
            errs += [f"{name}: {x!r} is no anchor at day {d:g}" for x in sorted(words - have)]
    return errs


def fold_errors(name, spec, seg, cams):
    return [] if seg.get("build") else slice_errors(name, spec, seg, cams, "fold", FOLD_KIND, FOLD_LIT)


def wall_errors(name, spec, seg, cams):
    return [] if seg.get("build") else slice_errors(name, spec, seg, cams, "wall", WALL_KIND, WALL_LIT)


def slice_curve(P, closed, n=4):
    """n points per step on a smooth line through P (columns 0 and 1 are the place). A sharp corner stays a corner, and the line never swings out past its points."""
    import numpy as np
    P = np.asarray(P, float)
    Q = np.vstack([P[-1:], P, P[:2]]) if closed else np.vstack([2 * P[:1] - P[1:2], P, 2 * P[-1:] - P[-2:-1]])
    step = np.diff(Q, axis=0)
    size = np.maximum(np.linalg.norm(step[:, :2], axis=1), 1e-12)
    straight = (step[:-1, :2] * step[1:, :2]).sum(1) / (size[:-1] * size[1:])      # cos of the turn at each point
    m = (Q[2:] - Q[:-2]) / 2
    m *= (np.minimum(1, np.minimum(size[:-1], size[1:]) / np.maximum(np.linalg.norm(m[:, :2], axis=1), 1e-12)) * (straight > 0.64))[:, None]      # EDIT: 0.64 = a turn of 50 degrees
    b, c, m0, m1 = Q[1:-2], Q[2:-1], m[:-1], m[1:]
    t = (np.arange(n) / n)[:, None, None]
    R = b * (1 + 2 * t) * (1 - t) ** 2 + m0 * t * (1 - t) ** 2 + c * t * t * (3 - 2 * t) + m1 * t * t * (t - 1)
    R = R.transpose(1, 0, 2).reshape(-1, P.shape[1])
    return R if closed else np.vstack([R, P[-1:]])


def slice_crosses(P):
    """Does the closed line P cross itself?"""
    import numpy as np
    A, B = P, np.roll(P, -1, 0)
    side = lambda a, b, p: (b[:, None, 0] - a[:, None, 0]) * (p[None, :, 1] - a[:, None, 1]) - (b[:, None, 1] - a[:, None, 1]) * (p[None, :, 0] - a[:, None, 0])  # noqa: E731
    s = side(A, B, A) * side(A, B, B) < -1e-18
    return bool((s & s.T).any())


def slice_band(P, ref, wide, joins=(False, False)):
    """A sheet: point i of its outline faces point -1-i. joins = its (first, last) end meets its mirror image on the midline: then both sides are one strip,
    a ring when both ends join. Returns (edge a, edge b, pattern length along, pattern width, closed)"""
    import numpy as np

    def lengths(Q):
        a, b = np.array(Q[:len(Q) // 2], float), np.array(Q[::-1][:len(Q) // 2], float)
        c = (a + b) / 2
        return a, b, np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]), np.linalg.norm(a - b, axis=1)
    a, b, _, w = lengths(P)
    _, _, s, wr = lengths(ref)
    if wide:
        k = (np.maximum(w, wide) / np.maximum(w, 1e-6))[:, None]
        k = np.minimum(k, 6)      # a sheet that tapers to a point stays pointed
        a, b = (a + b) / 2 + (a - b) / 2 * k, (a + b) / 2 - (a - b) / 2 * k
    if not any(joins):
        return a, b, s, wr, False
    flip = lambda q: q * [-1, 1]  # noqa: E731
    if joins[0]:
        a[0, 0] = b[0, 0] = 0
    if joins[1]:
        a[-1, 0] = b[-1, 0] = 0
    if joins[0]:      # mirror, last to first · then first to last (a ring leaves out the mirror's last point)
        i = np.arange(len(a) - (2 if joins[1] else 1), 0, -1)
        out = [np.vstack([flip(a[i]), a]), np.vstack([flip(b[i]), b]), np.concatenate([-s[i], s]), np.concatenate([wr[i], wr])]
    else:
        i = np.arange(len(a) - 2, -1, -1)
        out = [np.vstack([a, flip(a[i])]), np.vstack([b, flip(b[i])]), np.concatenate([s, 2 * s[-1] - s[i]]), np.concatenate([wr, wr[i]])]
    return (*out, all(joins))


def slice_round(a, b, s, wr):
    """The two ends of an open band, rounded, so that sheets that meet in a sharp turn make one smooth turn"""
    import numpy as np
    out = []
    for a_, b_, s_, w_ in ((a, b, s, wr), (a[::-1], b[::-1], s[::-1], wr[::-1])):
        m, half = (a_[0] + b_[0]) / 2, (b_[0] - a_[0]) / 2
        go = m - (a_[1] + b_[1]) / 2
        go, r, ds = go / max(1e-9, np.linalg.norm(go)), np.linalg.norm(half), np.sign(s_[0] - s_[1])
        q = [(math.sin(x) * r, max(0.12, math.cos(x))) for x in (1.5, 1.15, 0.75, 0.38)]
        out.append((np.array([m + go * e - half * k for e, k in q]), np.array([m + go * e + half * k for e, k in q]), np.array([s_[0] + ds * e for e, _ in q]), np.array([w_[0] * k for _, k in q])))
    (a0, b0, s0, w0), (a1, b1, s1, w1) = out
    return np.vstack([a0, a, a1[::-1]]), np.vstack([b0, b, b1[::-1]]), np.concatenate([s0, s, s1[::-1]]), np.concatenate([w0, wr, w1[::-1]])


def slice_mesh(name, bodies, axes):
    """One mesh from bands and solid shapes, each with its (front, back) depth: [(body, front, back)], with the attribute "tissue" (where the pattern sits). axes = (depth, a, b) -> scene point. Edges of the cut face are rounded."""
    import bmesh
    import numpy as np
    V, F, T = [], [], []
    for B, front, back in bodies:
        n0 = sum(len(v) for v in V)
        if B[0] == "band":
            _, a, b, s, wr, closed = B
            X = slice_curve(np.column_stack([a, b, s, wr]), False) if not closed else None
            if closed:      # the pattern length does not run round the ring: its own open line
                X = slice_curve(np.column_stack([a, b]), True)
                sw = slice_curve(np.column_stack([np.append(s, 2 * s[-1] - s[-2]), np.append(wr, wr[0])]), False)
                X = np.column_stack([np.vstack([X, X[:1]]), sw])      # the first step again at the end: the pattern runs on to the seam, not back to its start in one face
            a, b, s, wr, m = X[:, 0:2], X[:, 2:4], X[:, 4], X[:, 5], len(X)
            w = np.linalg.norm(a - b, axis=1)
            drop = np.minimum(0.4 * w, 0.3 * (front - back))
            col = [(0, back, 0), (0, front, 1.0), (0.08, front, 0.42), (0.26, front, 0), (0.74, front, 0), (0.92, front, 0.42), (1, front, 1.0), (1, back, 0)]
            for u, d, r in col:
                V.append(np.column_stack([d - r * drop, a + (b - a) * u]))
                T.append(np.column_stack([SLICE_DEEP * (front - d + r * drop), s, (u - 0.5) * wr]))
            k = len(col)
            for i in range(m - 1):
                j = i + 1
                F += [(n0 + c * m + i, n0 + c * m + j, n0 + ((c + 1) % k) * m + j, n0 + ((c + 1) % k) * m + i) for c in range(k)]
            if not closed:
                F += [tuple(n0 + c * m for c in range(k)), tuple(n0 + c * m + m - 1 for c in range(k - 1, -1, -1))]
        else:
            P, R = slice_curve(B[1], True, 3), slice_curve(B[2], True, 3)
            m = len(P)
            q = np.roll(P, -1, 0) - np.roll(P, 1, 0)
            turn = np.sign((P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]).sum())
            area = abs((P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]).sum()) / 2
            nrm = np.column_stack([-q[:, 1], q[:, 0]]) * turn / np.maximum(np.linalg.norm(q, axis=1), 1e-9)[:, None]
            r = min(0.10 * math.sqrt(area), 0.3 * (front - back))
            soft = np.zeros(m)      # the rim, narrower where the shape is: a moved point must stay clear of the whole outline, else the cut face would fold over itself
            for s in (0.1, 0.2, 0.35, 0.5, 0.75, 1.0):
                gap = np.linalg.norm((P + nrm * r * s)[:, None] - P[None], axis=2).min(1)
                soft = np.where((gap > 0.65 * r * s) & (soft >= r * s * 0.45), r * s, soft) if s > 0.1 else np.where(gap > 0.65 * r * s, r * s, 0)
            for _ in range(9):
                soft = np.minimum(soft, (np.roll(soft, 1) + soft + np.roll(soft, -1)) / 3)
            while soft.max() > r / 40 and slice_crosses(P + nrm * soft[:, None]):
                soft = soft / 2
            soft = soft[:, None] if soft.max() > r / 40 else np.zeros((m, 1))
            for d, inset in ((back, 0), (front - r, 0), (front - 0.3 * r, 0.3 * soft), (front, soft)):
                V.append(np.column_stack([np.full(m, d), P + nrm * inset]))
                T.append(np.column_stack([np.full(m, SLICE_DEEP * (front - d)), R]))
            for c in range(3):
                F += [(n0 + c * m + i, n0 + c * m + (i + 1) % m, n0 + (c + 1) * m + (i + 1) % m, n0 + (c + 1) * m + i) for i in range(m)]
            F += [tuple(range(n0 + m - 1, n0 - 1, -1)), tuple(range(n0 + 3 * m, n0 + 4 * m))]
    V, T = axes(np.vstack(V)), np.vstack(T)
    me = bpy.data.meshes.new(name)
    me.from_pydata(V.tolist(), [], F)
    at = me.attributes.new("tissue", "FLOAT_VECTOR", "POINT")
    at.data.foreach_set("vector", T.astype(np.float32).ravel())
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(50))
    return me, V


def slice_tissue(name, token, cells, strong=1.0, rough=0.42):
    """A token colour with its layer's pattern (H5), fixed to the tissue; cells = also borders and nuclei, larger than life. Live values: dim (0..1 grey), on (0..1 lit), show (0..1)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = S.N(m.node_tree)
    b, o = m.node_tree.nodes["Principled BSDF"], m.node_tree.nodes["Material Output"]
    dim, on, show, look, cell = t.value("dim", 0.0), t.value("on", 0.0), t.value("show", 1.0), MESO_LOOK, SLICE_CELL
    at = t.add("ShaderNodeAttribute", attribute_name="tissue").outputs["Vector"]
    c = col = S.col4(S.hex_lin(S.ALBEDO_ALL[token]))
    grey = (0.085, 0.079, 0.089, 1)
    if token == "ecto":
        mark = t.math("LESS_THAN", t.add("ShaderNodeTexVoronoi", {"Vector": at, "Scale": 1 / (cell * 0.75), "Randomness": 0.0}).outputs["Distance"], 0.26)
    elif token != "ctx":
        w = t.add("ShaderNodeTexWave", {"Vector": at, "Distortion": 0.0, "Scale": 2 * math.pi / ((10 * math.sqrt(2) if token == "meso" else 20) * cell * 0.8)}, bands_direction="DIAGONAL" if token == "meso" else "Z")
        mark = t.math("GREATER_THAN", w.outputs["Fac"], 0.74)
    if token != "ctx":
        col = t.mix(t.math("MULTIPLY", mark, min(1.0, strong * look["pattern"])), c, (0, 0, 0, 1))
    if cells:
        grid = {"Vector": at, "Scale": 1 / cell, "Randomness": 0.75}
        nuc = t.add("ShaderNodeMapRange", {"Value": t.add("ShaderNodeTexVoronoi", grid).outputs["Distance"], "From Min": 0.34, "From Max": 0.24}).outputs["Result"]
        border = t.add("ShaderNodeMapRange", {"Value": t.add("ShaderNodeTexVoronoi", grid, feature="DISTANCE_TO_EDGE").outputs["Distance"], "From Min": 0.09, "From Max": 0.02}).outputs["Result"]
        col = t.mix(t.math("MULTIPLY", border, look["border"]), col, S.col4(tuple(0.45 * x + 0.55 * y for x, y in zip(c[:3], (1.0, 0.93, 0.86)))))
        col = t.mix(t.math("MULTIPLY", nuc, look["nuc"]), col, S.col4(tuple(x * 0.22 for x in c[:3])))
        grey = t.mix(t.math("MULTIPLY", border, 0.5), (0.075, 0.070, 0.080, 1), (0.20, 0.185, 0.195, 1))
    col = t.mix(t.math("MULTIPLY", dim, look["dim"]), col, grey)
    t.link(col, b.inputs["Base Color"])
    t.link(col, b.inputs["Emission Color"])
    t.link(t.math("ADD", look["glow"], t.math("ADD", t.math("MULTIPLY", on, look["lit"] - look["glow"]), t.math("MULTIPLY", dim, look["dark"] - look["glow"]))), b.inputs["Emission Strength"])
    for k, v in (("Roughness", rough), ("Coat Weight", 0.3), ("Coat Roughness", 0.3), ("Subsurface Weight", look["sss"]), ("Subsurface Radius", (1.0, 0.62, 0.45)), ("Subsurface Scale", cell * 0.3)):
        b.inputs[k].default_value = v
    mixed = t.add("ShaderNodeMixShader", {0: show, 1: t.add("ShaderNodeBsdfTransparent").outputs[0], 2: b.outputs[0]})
    t.link(mixed.outputs[0], o.inputs["Surface"])
    m.surface_render_method = "DITHERED"
    return m


def slice_lit(seg, info, share, groups):
    """{group: (dim, on)} at a share of the shot: a change of `lit` fades in over SLICE_FADE seconds"""
    keys = seg.get("lit", [[0, None]])
    i = max(k for k, x in enumerate(keys) if k == 0 or x[0] <= share + 1e-9)
    w = 1.0 if i == 0 else min(1.0, max(0.0, (share - keys[i][0]) * info["dur"] / SLICE_FADE))
    of = lambda parts, n: (0.0, 0.0) if parts is None else (0.0, 1.0) if n in parts else (1.0, 0.0)  # noqa: E731
    return {n: tuple(round(x + (y - x) * w, 4) for x, y in zip(of(keys[max(0, i - 1)][1], n), of(keys[i][1], n))) for n in groups}


def fold_parts(data, ref, trunk):
    """({group: (mesh, points, outlines)}, anchors). The midline cut: every shape its own depth step, in the app's drawing order, so nothing flickers."""
    import numpy as np
    k, home, groups = 0.439 / data["fit"], {q["id"]: (q["pts"], 0.439 / ref["fit"]) for q in ref["shapes"]}, {}
    deep = data["thick"] / 2 * k
    for q in data["shapes"]:
        if not q["draw"]:
            continue
        g = next(n for n, ids in FOLD_LIT.items() if any(q["id"].startswith(i) for i in ids))
        P, (R, kr) = np.array(q["pts"], float) * k, home.get(q["id"], (q["pts"], k))
        R = np.array(R, float) * kr
        step = deep + 0.008 * q["order"]
        body = ("band", *slice_band(P, R, FOLD_WIDE.get(q["id"], 0) * 4.39)) if q["band"] or q["id"] == "gut-meso" else ("solid", P, R - R.mean(0))
        if q["id"] in FOLD_ROUND:
            body = ("band", *slice_round(*body[1:5]), False)
        groups.setdefault(g, []).append((body, step, -deep))
    out = {g: [(*slice_mesh(g, items, lambda v: v[:, [1, 0, 2]]), [])] for g, items in groups.items()}      # one object per part: the colour mask goes by object name
    A = {q["id"]: (q["anchor"][0], data["thick"] / 2, q["anchor"][1]) for q in data["shapes"]}
    return out, A


def wall_parts(data, ref, trunk):
    """As fold_parts, for the trunk slice: both halves are one body where they meet on the midline. trunk = every day of the segment is 20 or earlier: S1E11's own bodies (the lateral plate splits)."""
    import numpy as np
    k, home, out = 0.439 / data["fit"], {q["id"]: (q["pts"], 0.439 / ref["fit"]) for q in ref["shapes"]}, {}
    deep, Q = WALL_DEEP * 4.39, {q["id"]: q for q in data["shapes"]}
    flip = lambda v: v * [-1, 1]  # noqa: E731
    if trunk:
        for n, (me, lines) in mesoderm_parts("trunk", data).items():
            V = np.array([v.co for v in me.vertices]) * k
            me.attributes.new("tissue", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", V.astype(np.float32).ravel())
            V[:, 0] *= deep / (0.5 * k)
            me.vertices.foreach_set("co", V.astype(np.float32).ravel())
            for g in ("parietal", "visceral") if n == "lateral" else (n,):      # one sheet at day 18: lit as either
                out[g] = [(me, V, [(np.array(P) * k, c, w[0] if w else None) for P, c, *w in lines])]
        if out["parietal"][0][0] == out["visceral"][0][0]:      # one sheet: it is drawn once, as the parietal one
            out["visceral"] = []
    else:
        for i, q in enumerate(q for q in data["shapes"] if q["draw"]):
            n, P, (R, kr) = q["id"], np.array(q["pts"], float) * k, home.get(q["id"], (q["pts"], k))
            R, h, near = np.array(R, float) * kr, len(q["pts"]) // 2, 0.04 * k
            wide = WALL_WIDE.get(n, 0) * 4.39
            if n in ("notochord", "paraxial", "intermediate"):
                R = R - R.mean(0)
                bodies = [("solid", P, R)] + ([("solid", flip(P), flip(R))] if q["mirror"] else [])
                lines = [(slice_curve(b[1], True, 3), True, None) for b in bodies]
            else:
                meets = lambda a, b: min(abs(P[a][0]), abs(P[b][0])) < near and max(abs(P[a][0]), abs(P[b][0])) < 0.1 * k  # noqa: E731,B023
                joins = (meets(0, -1), meets(h - 1, h))
                a, b, s, w, ring = slice_band(P, R, wide, joins)
                bodies = [("band", a, b, s, w, ring)] + ([] if any(joins) else [("band", flip(a), flip(b), -s if n == "surface" else 2 * s[-1] - s, w, ring)])      # the pattern the half will have when it has joined the other
                lines = []
                for _, a, b, *_ in bodies:
                    a, b = slice_curve(a, ring), slice_curve(b, ring)
                    lines += [(L, True, [SLICE_LINE] * len(L)) for L in ((a, b) if ring else (np.vstack([a, b[::-1]]),))]
            me, V = slice_mesh(n, [(b, deep + 0.004 * i, -deep) for b in bodies], lambda v: v * [-1, 1, 1])
            out[n] = [(me, V, lines)]
    A = {}

    def both(n, p):      # no suffix = the embryo's right (the frame's right, seen from the tail), _b = its left
        A[n], A[n + "_b"] = (-deep / k, -p[0], p[1]), (-deep / k, p[0], p[1])
    for n, q in Q.items():
        both(n, q["anchor"])
    mid = lambda n: (np.array(Q[n]["pts"][:len(Q[n]["pts"]) // 2]) + np.array(Q[n]["pts"][::-1][:len(Q[n]["pts"]) // 2])) / 2  # noqa: E731
    line = {n: mid(n) for n in ("surface", "parietal", "visceral", "endoderm")}
    close = lambda p, L: L[np.linalg.norm(L - p, axis=1).argmin()]  # noqa: E731
    par, vis = line["parietal"][len(line["parietal"]) // 2], line["visceral"][len(line["visceral"]) // 2]
    skin, gut = close(par, line["surface"]), close(vis, line["endoderm"])
    both("somatopleure", (par + skin) / 2)       # ectoderm + parietal sheet
    both("splanchnopleure", (vis + gut) / 2)     # visceral sheet + endoderm
    unit = lambda v: v / max(1e-6, np.linalg.norm(v))  # noqa: E731
    core = np.array([0.0, line["endoderm"][:, 1].mean()])
    if "yolk" in Q:
        core[1] += Q["yolk"]["fade"] * (np.vstack([line["endoderm"], Q["yolk"]["pts"]])[:, 1].mean() - core[1])      # goes with the sac, so the point does not jump when it has faded
    both("place-above", skin + unit(skin - par) * 0.5 * data["fit"])      # in the amniotic cavity, inside the body cavity, in the gut or yolk sac (S1E15)
    if "cavity" in Q:      # not before the plate splits
        both("place-inside", Q["cavity"]["anchor"])
    both("place-below", gut + (core - gut) * 0.45)
    return out, A


def fold_shot(a, info, spec, cam_id):
    return slice_shot(a, info, spec, cam_id, {"fold": (fold_parts, FOLD_LIT, FOLD_TOKEN, ("amnion", "yolk", "lining", "stalk"), FOLD_KIND[2], FOLD_PATTERN)})


def wall_shot(a, info, spec, cam_id):
    return slice_shot(a, info, spec, cam_id, {"wall": (wall_parts, WALL_LIT, WALL_TOKEN, ("amnion", "yolk"), WALL_KIND[2], 1.0)})


def fold_wall_shot(a, info, spec, cam_id):
    """Both kinds in one shot, a hard cut between them (S1E13 S19)"""
    return slice_shot(a, info, spec, cam_id, {"fold": (fold_parts, FOLD_LIT, FOLD_TOKEN, ("amnion", "yolk", "lining", "stalk"), FOLD_KIND[2], FOLD_PATTERN), "wall": (wall_parts, WALL_LIT, WALL_TOKEN, ("amnion", "yolk"), WALL_KIND[2], 1.0)})


def slice_shot(a, info, spec, cam_id, kinds):
    """A whole shot of cut faces: orthographic camera, so size bars are exact; a frame that shows the same as the one before is copied. Writes what blender_main writes."""
    import tempfile
    import numpy as np
    from mathutils import Matrix, Vector
    size = w, h = size_of(a, cam_id)
    want, samples = wanted(a, info["frames"]), a.samples or (SAMPLES_PREVIEW if a.preview else SAMPLES)[a.engine]
    eng = {"engine": a.engine, "samples": samples, "seed": a.seed, "debug": a.debug}
    env_seed, ons, out = jload(EP / "render.json")["env_seed"], [v for v in info["onset"].values() if v is not None], Path(a.out).resolve()
    frames, times, tris, meta, probes, checked = {}, [], 0, {"copied": 0}, {}, set()
    meta["device"], meta["denoiser"] = S.engine(bpy.context.scene, eng)      # also when only plate frames are asked for: the manifest names the engine
    tmp = tempfile.TemporaryDirectory(prefix="slice-")
    H0 = 4.39 if w > h else 7.8      # the frame's height in Blender units, always
    for gi, seg in enumerate(spec["segs"]):
        g0, g1 = (round(share_key(x, info) * info["frames"]) for x in seg["f"])
        g0 += 1
        mine = [f for f in want if g0 <= f <= g1]
        if not mine:
            continue
        if seg.get("build"):
            plate_frames(a, info, cam_id, mine, seg["build"], size, frames, times)
            continue
        kind, c, n = seg["state"], cam_of(seg, cam_id), g1 - g0 + 1
        parts_of, groups, token, sacs, ref_day, strong = kinds[kind]
        if kind not in checked:
            slice_shapes(kind, None, tmp.name)
            checked.add(kind)
        day_at = {f: slice_day(seg["day"], (f - g0) / max(1, n - 1)) for f in mine}
        shapes = slice_shapes(kind, sorted({*day_at.values(), float(ref_day)}), tmp.name)
        trunk = kind == "wall" and max(days_in(seg["day"])) <= 20
        prog = move_progress(n, (g0 - 1) / FPS, FPS, ons)
        zoom = "fit" if "fit" in c else "ortho_mm"
        ends = {k: slice_ends(c[k], what) for k, what in (("az", "number"), ("el", "number"), (zoom, "number"), ("look", "look"), ("at", "at"))}

        def basis(q):
            A_, E_ = (math.radians(ends[k][0] + (ends[k][1] - ends[k][0]) * q) for k in ("az", "el"))  # noqa: B023
            return np.array([[-math.sin(A_), math.cos(A_), 0], [-math.sin(E_) * math.cos(A_), -math.sin(E_) * math.sin(A_), math.cos(E_)], [math.cos(E_) * math.cos(A_), math.cos(E_) * math.sin(A_), math.sin(E_)]])      # rows: right, up, back
        clean_blender()
        scene = bpy.context.scene
        subj, env = bpy.data.collections.new("Subject"), bpy.data.collections.new("Environment")
        scene.collection.children.link(subj)
        scene.collection.children.link(env)
        view = basis(0.5)      # camera, light, background and focus stand still; the subject moves in the frame
        rot = Matrix(view.T.tolist()).to_4x4()
        cd = bpy.data.cameras.new("Cam")
        cd.type, cd.clip_start, cd.clip_end, cd.ortho_scale = "ORTHO", 0.01, 200, H0 * max(w, h) / h
        cam = bpy.data.objects.new("Cam", cd)
        scene.collection.objects.link(cam)
        scene.camera = cam
        cam.matrix_world = Matrix.Translation(Vector((13 * view[2]).tolist())) @ rot
        S.light_rig(scene, subj, env, Vector((0, 0, 0)), Vector(view[2].tolist()), 1.0)
        for ob in bpy.data.objects:
            if ob.type == "LIGHT":
                ob.data.energy *= SLICE_LIGHT.get(ob.name, 1.0)
                ob.visible_glossy = False      # a flat cut face would mirror the lamp itself
        S.tissue_environment(scene, env, rot, 1.0, a.seed + env_seed)
        world = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
        scene.world, world.use_nodes = world, True
        bg = world.node_tree.nodes["Background"]
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.20, 0.16, 0.16, 1), 0.35
        cd.dof.use_dof, cd.dof.focus_distance, cd.dof.aperture_fstop = True, 12.8, 1 / 0.60
        film(scene, a, size, eng, meta)
        if a.engine == "cycles":
            meta["cycles"] = {**CYCLES, **meta["cycles"]}
            for k, v in meta["cycles"].items():
                if hasattr(scene.cycles, k):
                    setattr(scene.cycles, k, v)
        mats = {g: slice_tissue(g, token.get(g, "meso"), kind == "wall" and token.get(g, "meso") != "ctx", strong) for g in groups}
        white = S.flat_emission("outline", (1.0, 0.93, 0.86), 1.1)
        if a.engine == "cycles":
            for m in bpy.data.materials:
                m.cycles.emission_sampling = "NONE"      # the tissue's own glow is a look, not a lamp
        layers = {}
        for g in groups:
            if token.get(g, "meso") != "ctx":
                layers.setdefault(token.get(g, "meso"), []).append(f"Part_{g}")
        nt, crypto, graded, raw = S.grade_nodes(scene, {**layers, "outline": ["Outline"]})
        if a.probe:
            S.probe_outputs(nt, crypto, graded, raw, out / "probe", list(layers.items()))
        last, shown, bodies, A = None, None, {}, {}
        for fr in mine:
            q, day = prog[fr - g0], day_at[fr]
            data, lit = shapes[day], slice_lit(seg, info, (fr - 1) / max(1, info["frames"]), groups)
            if kind == "wall" and "cavity" not in {p["id"] for p in data["shapes"]}:      # the plate is still one sheet: lit as either
                lit["parietal"] = lit["visceral"] = max(lit["parietal"], lit["visceral"], key=lambda x: x[1])
            K = 0.439 / data["fit"]      # 0.1 mm -> the units the parts are built in
            if day != shown:
                for ob in [x for x in bpy.data.objects if x.name.startswith("Part_")]:
                    bpy.data.objects.remove(ob)
                for me in {m for L in bodies.values() for m, _, _ in L}:
                    bpy.data.meshes.remove(me)
                bodies, A = parts_of({**data, "day": day}, shapes[float(ref_day)], trunk)
                shown = day
                for g, L in bodies.items():
                    for me, _, _ in L:
                        me.materials.clear()
                        me.materials.append(mats[g])
                        subj.objects.link(bpy.data.objects.new(f"Part_{g}", me))
            seen = {p["id"]: p.get("fade", 1.0) for p in data["shapes"]}
            for g in groups:
                S.set_values(mats[g], dim=lit[g][0], on=lit[g][1], show=seen.get(g, 1.0))

            def spot(v):      # a point of the cut, or an anchor, in 0.1 mm
                if isinstance(v, str):
                    if v not in A:  # noqa: B023
                        raise SystemExit(f"[r1a] FAILED: {a.shot}: look {v!r} is no anchor at day {day:g}")  # noqa: B023
                    return np.array(A[v], float)  # noqa: B023
                return np.array([v[0], 0, v[1]] if kind == "fold" else [0, v[0], v[1]], float)  # noqa: B023
            zed = [e * (data["fit"] if zoom == "fit" else 1) * 10 for e in ends[zoom]]
            high = zed[0] * (zed[1] / zed[0]) ** q      # even zoom
            p0, p1 = (spot(v) for v in ends["look"])
            at = [x + (y - x) * q for x, y in zip(*ends["at"])]
            B = basis(q)
            shift = np.array([(at[0] - 0.5) * w / h * H0, (0.5 - at[1]) * H0, 0.0])
            turn = view.T @ B * (H0 / high)      # 0.1 mm -> frame
            move = view.T @ shift - turn @ (p0 + (p1 - p0) * q)
            world_m = Matrix([[*(turn[i] / K).tolist(), float(move[i])] for i in range(3)] + [[0, 0, 0, 1]])
            for ob in [x for x in bpy.data.objects if x.name == "Outline"]:
                cu = ob.data
                bpy.data.objects.remove(ob)
                bpy.data.curves.remove(cu)
            cu = bpy.data.curves.new("Outline", "CURVE")      # a white line round each lit part of the slice
            cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", 0.0016 * high * K, 2
            for g, L in bodies.items():
                for _, V, lines in L if lit[g][1] > 0.2 else []:
                    x = float(V[:, 0].min()) - 0.004
                    for P, closed, w8 in lines:
                        s = cu.splines.new("POLY")
                        s.points.add(len(P) - 1)
                        s.use_cyclic_u = closed
                        for pt, (y, z), k8 in zip(s.points, P.tolist(), w8 or [1.0] * len(P)):
                            pt.co, pt.radius = (x, y, z, 1), lit[g][1] * k8 * seen.get(g, 1.0)
            cu.materials.append(white)
            line = bpy.data.objects.new("Outline", cu)
            subj.objects.link(line)
            line.visible_shadow = False
            for ob in subj.objects:
                if ob.type in ("MESH", "CURVE"):
                    ob.matrix_world = world_m
            bpy.context.view_layer.update()
            to2d = lambda P: (np.atleast_2d(P) @ turn.T + move) @ view.T[:, :2] / [H0 * w / h, H0] * [1, -1] + 0.5  # noqa: E731,B023
            box = to2d(np.vstack([V for g, L in bodies.items() if g not in sacs for _, V, _ in L]) / K)
            lo, hi = box.min(0), box.max(0)
            axes = {nm: [round(float(np.dot(v, B[0])) * 0.5 * h / high, 1), round(-float(np.dot(v, B[1])) * 0.5 * h / high, 1)] for nm, v in MESO_AXES}
            frames[fr] = {"anchors": {nm: [round(float(x), 4) for x in to2d(p)[0]] for nm, p in A.items()}, "bbox": [round(float(x), 4) for x in (*lo, *hi)], "day": day, "stage": data["stage"], "size_mm": data["size"],
                          "px_per_unit": round(h / high, 3), "axes_px": axes, "share": round(float(hi[1] - lo[1]), 3), "dist": 13.0, **({"ring": seg["ring"]} if seg.get("ring") else {})}
            now = (day, tuple(sorted(lit.items())), tuple(round(x, 6) for row in world_m for x in row), fr if a.probe else 0)
            last = snap(scene, a, info, cam_id, fr, now, last, times, meta)
            tris = max(tris, S.tri_count(bpy, scene))
            if a.probe:
                probes[fr] = S.delta_e_probe_at(out / "probe", fr, last[1], tuple(layers), S.TOKENS_ALL)
        if a.debug:
            bpy.ops.wm.save_as_mainfile(filepath=str(out / f"seg{gi}.blend"))
    tmp.cleanup()
    if probes:
        meta["delta_e00"] = probes
    shot_files(a, info, cam_id, size, samples, frames, times, meta, tris, 0.1)


# ---- entry (S1E05): the S1E01 disc (sc-E00.01.04, days 16-17, embryo_seg unchanged) + where cells go in along the node and streak, their paths under the see-through top layer,
# the places where they settle, and a plain soft margin outside the disc. The book gives the order of the zones, no lengths: borders are ours, so they end softly. README §10.
ENTRY_SCENE, ENTRY_DAYS = "sc-E00.01.04", (16, 17)
ENTRY_NAMES = {0: "midline", 1: "paraxial", 2: "intermediate", 3: "lateral", 4: "outside"}      # anchors of the settled places (+ _b = the embryo's left)
ENTRY_SPAN = {1: (0.0, 0.24), 2: (0.40, 0.57), 3: (0.65, 0.81), 4: (0.90, 1.0)}      # EDIT: zone along the streak: 0 = node, 1 = tail end. Order from E05.04.02 f3-f7, lengths ours
ENTRY_AT = {"front": -0.055, "head": 0.10, "half": 0.485, "back": 0.73, "tail": 0.95}      # EDIT: where a ring can sit (share of the streak, as above)
# EDIT: cells per side: (share of the streak where it goes in, x and y where it settles, on the 4 x 2.88 disc). Farthest first, so no cell passes through a settled one.
# The places lie side by side, midline to edge, at one level: the pattern runs outward, not head to tail (E05.04.02 m2). Packing tells them apart (one mesoderm colour, B3): 1 a close cluster, 2 single file, 3 loose, 4 scattered. Never a finished strip (S1E05 N5)
ENTRY_CELLS = {0: ((-0.045, 0.0, 0.98), (-0.045, 0.0, 0.70), (-0.045, 0.0, 0.42)),
               1: ((0.0, 0.28, 0.72), (0.13, 0.45, 0.61), (0.08, 0.28, 0.49), (0.15, 0.45, 0.37), (0.19, 0.29, 0.26)),
               2: ((0.42, 0.75, 0.50), (0.50, 0.75, 0.24), (0.56, 0.74, -0.02)),
               3: ((0.66, 1.10, 0.40), (0.72, 1.05, 0.10), (0.77, 1.10, -0.18), (0.80, 1.02, -0.45)),
               4: ((0.92, 0.66, -2.12), (0.95, 0.36, -2.30), (0.98, 0.14, -2.50))}
ENTRY_HERE = ((0.16, 0.24), (0.62, 0.34), (1.12, 0.22), (1.75, 0.33), (2.45, 0.24), (3.05, 0.33), (3.70, 0.22), (3.98, 0.36), (5.46, 0.38), (5.75, 0.24), (4.96, 0.62), (4.43, 0.59))      # EDIT: cells already outside (angle, distance from the disc edge): a second source (E05.04.02 f9)
ENTRY_R = 0.095             # EDIT: cell radius; 0.83 x S1E01's marked cell, so three places fit side by side inside the disc
ENTRY_PHASE = (0.24, 0.38)  # a cell's way: on the surface to the groove, down through it, then under the top layer
ENTRY_INSIDE = (0.48, 0.42)  # zone 4 is still wholly under the disc's edge up to here (first cell alone, more cells); past it the margin must be drawn
ENTRY_START = 0.34          # EDIT: how far beside the midline a cell sets off on the surface
ENTRY_PATHS = 2             # EDIT: paths drawn per zone and side (its first cells)
ENTRY_LINE = 0.024          # EDIT: radius of a path
ENTRY_LIFT = 0.055          # EDIT: a path lies this much above the middle of its cell, so the layer does not cut it into flecks
ENTRY_PAIR = 0.08           # EDIT: the embryo's left cell of a pair sets off this share of the zone's time later: two grey cells in step look like eyes
ENTRY_MARK = {"x": 0.36, "r": 0.027, "rgb": (1.0, 0.90, 0.80), "on": 0.95, "off": 0.16}      # EDIT: zone markers beside the streak: distance, half width, neutral colour, light
ENTRY_STYLE = {1: ((0.5, 0.52),), 2: ((0.22, 0.20), (0.78, 0.20)), 3: ((0.10, 0.05), (0.50, 0.05), (0.90, 0.05)), 4: ((0.24, 0.24), (0.88, 0.05))}      # EDIT: line, dashes, dots, dash-dot: (middle, half length) as shares of the zone
ENTRY_DIM = 0.86            # EDIT: how grey a zone that is not lit gets
ENTRY_FADE = 0.3            # EDIT: seconds a zone takes to light up or grey out
EXTRA_LAYERS = {**EXTRA_LAYERS, "entry": {"meso": [*LAYERS["meso"], "EntryHere", *(f"Entry{k}{z}" for k in ("Cells", "Path") for z in range(5))]}}      # set as a whole: `EXTRA_LAYERS["entry"] = …` would run for every shot and change every look id
ENTRY_RIM = (1.05, 0.48)    # EDIT: the margin outside the disc: how far it reaches, how solid it is at the disc edge
ENTRY_HAZE = 0.55           # EDIT: how bright the margin is


ENTRY_KEYS = {"f", "day", "scene", "pitch", "alpha", "dim", "glow", "hl", "go", "settled", "marks", "count", "side", "stop", "wait", "paths", "outside", "mark_ring", "lit", "cam_lesson", "cam_short", "why"}


def entry_errors(name, seg, cams):
    """Data rules of an entry segment (README §10). First the form of every key, so a wrong value is a line here and never a crash"""
    errs, bad = [], lambda k, want: errs.append(f"{name}: {k} {seg.get(k)!r}: {want}")
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)      # noqa: E731
    zone = lambda v, low=0: isinstance(v, int) and not isinstance(v, bool) and low <= v <= 4      # noqa: E731
    go, stop, ring, lit, names = seg.get("go", {}), seg.get("stop", 1.0), seg.get("mark_ring"), seg.get("lit"), {*ENTRY_AT, "node", "cell"}
    if set(seg) - ENTRY_KEYS:
        errs.append(f"{name}: unknown keys {sorted(set(seg) - ENTRY_KEYS)}; this builder reads {sorted(ENTRY_KEYS)}")
    if seg.get("scene") != ENTRY_SCENE:
        bad("scene", f"must be {ENTRY_SCENE} (it is part of the look id)")
    if not isinstance(go, dict) or any(z not in {str(x) for x in ENTRY_CELLS} or not (isinstance(w, list) and len(w) == 2 and all(map(num, w)) and 0 <= w[0] < w[1] <= 1) for z, w in go.items()):
        bad("go", '{"zone 0-4": [from, to]} in shares of the segment')
    for k, low in (("settled", 0), ("marks", 1)):
        if not isinstance(seg.get(k, []), list) or any(not zone(z, low) for z in seg.get(k, [])):
            bad(k, f"a list of zones {low}-4, as numbers" + (" (zone 0 has only the ring, front)" if low else ""))
    if not zone(min(seg["count"], 4) if num(seg.get("count")) else seg.get("count", 1), 1):
        bad("count", "a whole number from 1")
    if seg.get("side") not in (None, 1, -1):
        bad("side", "1 = the embryo's right, -1 = its left")
    if not (num(stop) and 0 < stop <= 1 or isinstance(stop, dict) and isinstance(go, dict) and all(z in go and num(v) and 0 < v <= 1 for z, v in stop.items())):
        bad("stop", "a share above 0 up to 1, or {zone in go: share}")
    if lit is not None and not (isinstance(lit, list) and all(isinstance(x, list) and len(x) == 2 and num(x[0]) and (x[1] is None or isinstance(x[1], list) and all(map(zone, x[1]))) for x in lit)):
        bad("lit", "[[share of the shot, [zones as numbers] or null], …]")
    if not (ring is None or isinstance(ring, str) or isinstance(ring, list) and all(isinstance(x, list) and len(x) == 2 and num(x[0]) and (x[1] is None or isinstance(x[1], str)) for x in ring)):
        bad("mark_ring", "a name or [[share of the segment, name or null], …]")
    day = seg.get("day", 17)
    if not (num(day) or isinstance(day, list) and day and (all(map(num, day)) or all(isinstance(x, list) and len(x) == 2 and all(map(num, x)) for x in day))):
        bad("day", "a day, [from, to] or [[share, day], …]")
    if errs:
        return errs
    if not all(ENTRY_DAYS[0] <= d <= ENTRY_DAYS[1] for d in days_in(seg.get("day", 17))):
        bad("day", f"outside {ENTRY_DAYS}")
    if seg.get("outside", False) not in (True, False, "margin"):
        bad("outside", 'true, or "margin" = the margin without the cells that are already there')
    if set(go) & {str(z) for z in seg.get("settled", [])}:
        errs.append(f"{name}: a zone is both moving (go) and settled")
    if ("4" in go and entry_stop(seg, 4) > ENTRY_INSIDE[seg.get("count", 9) > 1] or 4 in seg.get("settled", [])) and not seg.get("outside"):
        errs.append(f"{name}: zone 4 goes past the edge of the disc: needs outside: true, or stop at most {ENTRY_INSIDE}")
    for r in [ring] if isinstance(ring, str) else [x[1] for x in ring or []]:
        if r is not None and r not in names:
            bad("mark_ring", f"one of {sorted(names)}")
        if r == "cell" and not go:
            bad("mark_ring", "cell needs a moving cell (go)")
    for cam in cams:
        if cam_of(seg, cam).get("fit", "disc") not in ("disc", "node", "streak", "front", "middle", "half", "tail", "all"):
            errs.append(f"{name} {cam}: fit {cam_of(seg, cam).get('fit')!r} is not one of this builder's")
    return errs


def entry_list(seg):
    """[(zone, side, number, (share, x, y))] of the segment's cells, in a fixed order; `count` = only the first cells of each zone, `side` = one side only"""
    zones = sorted({*(int(z) for z in seg.get("go", {})), *seg.get("settled", [])})
    sides = [seg["side"]] if seg.get("side") else [1, -1]
    return [(z, s, i, c) for z in zones for i, c in enumerate(ENTRY_CELLS[z][:seg.get("count", 9)]) for s in (sides if z else [1 if i % 2 else -1])]


def entry_y(d, share):
    """y of a share of the streak: 0 = the node, 1 = the tail end"""
    return d.tip - share * (d.tip - d.y0)


def entry_under(d, x, y):
    """Height of a cell under the top layer: on the dorsal face of its layer, so it shows; outside the disc it goes on at the height of the edge"""
    import numpy as np
    return d.epi_bot(np.asarray(x, float), np.asarray(y, float)) - 0.02


def entry_way(d, zone, side, cell, u):
    """A cell's place at u (0..1, array) of its way: along the surface to the groove, down, then sideways and forward (zone 4: out over the tail edge). It keeps to its side of the streak."""
    import numpy as np
    import disc as D
    share, tx, ty = cell
    u = np.atleast_1d(np.asarray(u, float))
    y0, kx, ky = entry_y(d, share), d.W / 1.44, d.L / 2.0
    a, b = ENTRY_PHASE
    x_in, x_out = (0.10, 0.10) if zone else (0.02, 0.0)      # its own side of the groove, so a pair never overlaps
    # on the surface
    s1 = np.clip(u / a, 0, 1)
    x = ENTRY_START + (x_in - ENTRY_START) * s1
    y = np.full_like(x, y0) - 0.04 * (1 - s1)
    # through the groove
    s2 = D.smooth((u - a) / (b - a))
    x = x + (x_out - x_in) * s2
    # under the top layer: a curve that leaves the streak sideways and then turns to its place
    s3 = np.clip((u - b) / (1 - b), 0, 1)
    s3 = s3 * (2 - s3)
    mx, my = ((0.62 if zone < 3 else 0.72) * tx, y0 + 0.22 * (ty * ky - y0)) if 0 < zone < 4 else (max(0.115, 0.40 * tx) if zone else 0.0, (y0 + ty * ky) / 2)
    qx = (1 - s3) ** 2 * x_out + 2 * s3 * (1 - s3) * mx * kx + s3 ** 2 * tx * kx
    qy = (1 - s3) ** 2 * y0 + 2 * s3 * (1 - s3) * my + s3 ** 2 * ty * ky
    x, y = np.where(u > b, qx, x), np.where(u > b, qy, y)
    top = d.epi_top(x * side, y) + 0.05
    return np.stack([x * side, y, top + (entry_under(d, x * side, y) - top) * s2], -1)


def entry_stop(seg, zone):
    """How far the cells of a zone come (1 = to their place)"""
    v = seg.get("stop", 1.0)
    return float(v.get(str(zone), 1.0) if isinstance(v, dict) else v)


def entry_u(seg, zone, number, f, side=1):
    """How far a cell of a zone has come at segment share f: they leave one after the other, the left side a little after the right"""
    if zone in seg.get("settled", []):
        return 1.0
    a, b = seg["go"][str(zone)]
    n = len(ENTRY_CELLS[zone][:seg.get("count", 9)])
    late = ENTRY_PAIR if zone else 0.0
    lag = (b - a) * (0.42 * number / max(1, n - 1) + (late if side < 0 else 0.0))
    t = min(1.0, max(0.0, (f - a - lag) / ((b - a) * ((0.58 if n > 1 else 1.0) - late))))
    return entry_stop(seg, zone) * (t * t * (3 - 2 * t) if t < 1 else 1.0)


def entry_lit(seg, zone, share, dur):
    """0..1: is this zone lit at this share of the shot"""
    keys, v = seg.get("lit"), 1.0
    for k, (t, on) in enumerate(keys or []):
        want = 1.0 if on is None or zone in on else 0.0
        v = want if k == 0 else v + (want - v) * min(1.0, max(0.0, (share - t) * dur / ENTRY_FADE))
    return v


def entry_edge(d, ang, out):
    """A point outside the disc, `out` from its edge"""
    import numpy as np
    y = d.L * np.sin(ang)
    x = d.hw(y) * np.sign(np.cos(ang)) + 0.0
    nx, ny = x / d.W ** 2, y / d.L ** 2
    n = np.sqrt(nx ** 2 + ny ** 2) + 1e-9
    return x + nx / n * out, y + ny / n * out


def entry_margin(d, n=180, m=14):
    """The plain margin outside the disc: a soft sheet that starts under the disc's edge and fades outward. Returns vertices, faces, how solid each vertex is"""
    import numpy as np
    import disc as D
    A, K = np.meshgrid(np.linspace(0, 2 * np.pi, n, endpoint=False), np.linspace(0, 1, m), indexing="ij")
    out = -0.16 + (ENTRY_RIM[0] + 0.16) * K
    wave = 1 + 0.16 * np.sin(3 * A + 0.7) * np.sin(5 * A) * K      # never a drawn outline
    x, y = entry_edge(d, A, out * wave)
    V = np.stack([x, y, entry_under(d, x, y) - 0.10], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(n), np.arange(m - 1), indexing="ij")
    F = np.stack([i * m + j, i * m + j + 1, (i + 1) % n * m + j + 1, (i + 1) % n * m + j], -1).reshape(-1, 4)
    return V, F, (ENTRY_RIM[1] * (1 - D.smooth((K - 0.40) / 0.60))).reshape(-1)


def entry_tube(P, r):
    """A path as a thin tube through the points P (n, 3)"""
    import numpy as np
    n, k = len(P), 8
    t = np.gradient(P, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
    side = np.cross(t, [0, 0, 1.0])
    side /= np.linalg.norm(side, axis=1, keepdims=True) + 1e-9
    up = np.cross(side, t)
    a = np.linspace(0, 2 * np.pi, k, endpoint=False)
    V = P[:, None] + r * (np.cos(a)[None, :, None] * side[:, None] + np.sin(a)[None, :, None] * up[:, None])
    i, j = np.meshgrid(np.arange(n - 1), np.arange(k), indexing="ij")
    return V.reshape(-1, 3), np.stack([i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j], -1).reshape(-1, 4)


def entry_marks(d, zone):
    """Middles and radii of a zone's marker, both sides of the streak: long soft drops, so no border is a hard line"""
    import numpy as np
    a, b = ENTRY_SPAN[zone]
    C, R = [], []
    for mid, half in ENTRY_STYLE[zone]:
        y, h = entry_y(d, a + (b - a) * mid), max(ENTRY_MARK["r"], half * (b - a) * (d.tip - d.y0))
        for s in (1, -1):
            x = s * ENTRY_MARK["x"]
            C.append((x, y, float(d.epi_top(np.array(x), np.array(y))) + 0.05))
            R.append((ENTRY_MARK["r"], h, ENTRY_MARK["r"] * 0.6))
    return np.array(C), np.array(R)


def entry_margin_material():
    """Plain tissue outside the disc: the context grey, see-through, no cells, no wall"""
    m = bpy.data.materials.new("entry_margin")
    m.use_nodes = True
    t = S.N(m.node_tree)
    c = S.col4(S.hex_lin(S.TOKENS_ALL["ctx"]))
    b = t.add("ShaderNodeEmission", {"Color": c, "Strength": ENTRY_HAZE})      # light of its own only: no shadow of a cell falls on it
    mix = t.add("ShaderNodeMixShader", {0: t.add("ShaderNodeAttribute", attribute_name="solid").outputs["Fac"], 1: t.add("ShaderNodeBsdfTransparent").outputs[0], 2: b.outputs[0]})
    t.link(mix.outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    m.node_tree.nodes.remove(m.node_tree.nodes["Principled BSDF"])
    m.surface_render_method = "BLENDED"      # smooth: a dithered sheet is grainy, and the background blur then shows its 16-pixel tiles as straight steps (G-Art)
    return m


def entry_cell_material(name):
    """S1E01's marked cell (grey, then mesoderm once it is in), with the tint per cell"""
    m = S.glass_cells(name, "ctx", "meso", None, sss=0.6)
    nt = m.node_tree
    tint = S.N(nt).add("ShaderNodeAttribute", attribute_name="tint").outputs["Fac"]
    for lk in list(nt.nodes["mix"].outputs[0].links):
        nt.links.new(tint, lk.to_socket)
    return m


def entry_ring(scene, coll, name, rgb, minor):
    import numpy as np
    n, k = 96, 12
    U, V = np.meshgrid(np.linspace(0, 2 * np.pi, n, endpoint=False), np.linspace(0, 2 * np.pi, k, endpoint=False), indexing="ij")
    P = np.stack([np.cos(U) * (1 + minor * np.cos(V)), np.sin(U) * (1 + minor * np.cos(V)), minor * np.sin(V) * 0.4], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(n), np.arange(k), indexing="ij")
    F = np.stack([i * k + j, (i + 1) % n * k + j, (i + 1) % n * k + (j + 1) % k, i * k + (j + 1) % k], -1).reshape(-1, 4)
    ob = S.mesh_obj(scene, coll, name, P, F, S.flat_emission(name, rgb, 1.0))
    ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = ob.visible_transmission = False
    return ob


def entry_seg(scene, coll, seg, R, D, info, span, seed):
    """embryo_seg's disc + the entry zones. Returns what embryo_seg returns."""
    import numpy as np
    from mathutils import Matrix, Vector
    base_upd, base_fit, base_anchors, focus, unit = embryo_seg(scene, coll, seg, R, D, info, span, seed)
    P = D.Params(jload(SCENES / f"{ENTRY_SCENE}.json"))
    pitch, day_v, dur = seg.get("pitch", 0.105), seg.get("day", 17), info["dur"]
    cells, zones, marks = entry_list(seg), sorted({c[0] for c in entry_list(seg)}), seg.get("marks", [])
    d0 = D.Disc(P, track(day_v, 0), pitch)
    N = 40                                   # points of a path
    obs, mats = {}, {}

    def balls(name, C, rad, tint, mat):
        """Make or move a group of balls (one mesh); radius 0 = not there"""
        V, F, nuc = D.ball_cells(C, np.maximum(rad, 1e-4), sub=3, cam_dir=(0, 0, 1))
        if name not in obs:
            obs[name] = S.mesh_obj(scene, coll, name, V, F, mat)
        else:
            obs[name].data.vertices.foreach_set("co", np.asarray(V, np.float32).ravel())
            obs[name].data.update()
        S.set_attr(obs[name], "nuc", nuc, "FLOAT_VECTOR")
        S.set_attr(obs[name], "tint", np.repeat(np.asarray(tint, float), len(V) // len(C)))
    for z in zones:
        mats[f"Cells{z}"] = entry_cell_material(f"entry_cells{z}")
        mats[f"Path{z}"] = S.flat_emission(f"entry_path{z}", S.hex_lin(S.ALBEDO_ALL["meso"]), 1.0)
    for z in marks:
        mats[f"Mark{z}"] = S.flat_emission(f"entry_mark{z}", ENTRY_MARK["rgb"], ENTRY_MARK["on"])
        C, r = entry_marks(d0, z)
        balls(f"EntryMark{z}", C, r, np.zeros(len(C)), mats[f"Mark{z}"])
        obs[f"EntryMark{z}"].visible_shadow = False
    if seg.get("outside"):
        V, F, solid = entry_margin(d0)
        ob = S.mesh_obj(scene, coll, "EntryMargin", V, F, entry_margin_material())
        S.set_attr(ob, "solid", solid)
        ob.visible_shadow = False
    if seg.get("outside") and seg["outside"] != "margin":
        x, y = entry_edge(d0, *np.array(ENTRY_HERE).T)
        mats["Here"] = entry_cell_material("entry_here")
        balls("EntryHere", np.stack([x, y, entry_under(d0, x, y)], -1), np.full((len(x), 3), ENTRY_R), np.ones(len(x)), mats["Here"])
    ring_keys = seg.get("mark_ring")
    rings = {}
    if ring_keys:
        rings["halo"] = entry_ring(scene, coll, "RingHalo", (1.0, 0.93, 0.95), 0.15)
        rings["ring"] = entry_ring(scene, coll, "Ring", S.hex_lin(S.TOKENS_ALL["accent"]), 0.095)

    def ring_at(d, f, now):
        """(place, radius) of the one accent ring at segment share f, or None"""
        k = ring_keys if isinstance(ring_keys, str) else next((x[1] for x in reversed(ring_keys) if f >= x[0]), None)
        if k is None:
            return None
        if k == "cell":
            return next(p for (z, *_), p in zip(cells, now) if str(z) in seg["go"]), ENTRY_R * 2.0
        x, y = 0.0, d.tip if k == "node" else entry_y(d, ENTRY_AT[k])
        return np.array([x, y, float(d.epi_top(np.array(0.15), np.array(y))) + 0.06]), 0.31 if k == "node" else 0.26

    def draw(d, f, share):
        """Cells, paths and marker light at segment share f; returns where the cells are"""
        now = []
        for z in zones:
            mine = [c for c in cells if c[0] == z]
            C, r, tint = [], [], []
            for _z, side, i, c in mine:
                u = entry_u(seg, z, i, f, side)
                C.append(entry_way(d, z, side, c, u)[0])
                grow = 1.0 if seg.get("wait") else float(D.smooth(u / 0.05))      # a cell comes up out of the layer, unless it waits there
                r.append([ENTRY_R * grow] * 3)
                tint.append(float(D.smooth((u - ENTRY_PHASE[0]) / 0.22)))
            now += C
            balls(f"EntryCells{z}", np.array(C), np.array(r), tint, mats[f"Cells{z}"])
            lit = entry_lit(seg, z, share, dur)
            S.set_values(mats[f"Cells{z}"], dim=ENTRY_DIM * (1 - lit))
            if seg.get("paths", True):
                Vs, Fs, off = [], [], 0
                for _z, side, i, c in mine:
                    if i >= ENTRY_PATHS and z:
                        continue
                    end = max(ENTRY_PHASE[1] + 1e-3, entry_u(seg, z, i, f, side))
                    V, F = entry_tube(entry_way(d, z, side, c, np.linspace(ENTRY_PHASE[1], end, N)) + [0, 0, ENTRY_LIFT], ENTRY_LINE * max(lit, 0.01) if end > ENTRY_PHASE[1] + 0.02 else 1e-4)      # a zone that is not lit shows no path
                    Vs.append(V)
                    Fs.append(F + off)
                    off += len(V)
                nm = f"EntryPath{z}"
                if nm not in obs:
                    obs[nm] = S.mesh_obj(scene, coll, nm, np.vstack(Vs), np.vstack(Fs), mats[f"Path{z}"])
                    obs[nm].visible_shadow = False
                else:
                    obs[nm].data.vertices.foreach_set("co", np.asarray(np.vstack(Vs), np.float32).ravel())
                    obs[nm].data.update()
                S.set_values(mats[f"Path{z}"], glow=0.4 + 0.6 * lit)
        if "Here" in mats:
            S.set_values(mats["Here"], dim=0.45 + (ENTRY_DIM - 0.45) * (1 - entry_lit(seg, 4, share, dur)))      # part of the outside: lit with zone 4, never before it
        for z in marks:
            S.set_values(mats[f"Mark{z}"], glow=ENTRY_MARK["off"] + (ENTRY_MARK["on"] - ENTRY_MARK["off"]) * entry_lit(seg, z, share, dur))
        return now

    def update(f, t, place, q):
        st = base_upd(f, t, place, q)
        d = st["d"]
        now = draw(d, f, t / dur)
        if ring_keys:
            at = ring_at(d, f, now)

            def orient(cam):
                for nm, ob in rings.items():
                    ob.hide_render = at is None
                    if at is None:
                        continue
                    c0 = Vector([float(x) for x in at[0]])
                    far = (cam.matrix_world.translation - c0).length
                    up = 0.3 + (0.012 if nm == "ring" else 0.0)      # a marker, not tissue: drawn in front of every layer
                    ob.matrix_world = Matrix.Translation(c0 + (cam.matrix_world.translation - c0).normalized() * up) @ cam.matrix_world.to_quaternion().to_matrix().to_4x4() @ Matrix.Scale(at[1] * (far - up) / far, 4)
            st["ring"] = orient
        st["entry"] = now
        return st

    def fit_pts(kind, day, pan=0.0):
        d = D.Disc(P, day, pitch)
        box = {"front": ((-0.62, 0.62), (-0.62, 1.12)), "middle": ((-1.15, 1.15), (-1.55, 0.30)), "half": ((-0.95, 0.95), (-1.25, 0.90)), "tail": ((-0.85, 0.85), (-2.62, -1.20))}      # EDIT: what a closer camera frames: node + zones 0, 1 · zones 2, 3 · zones 1, 2 · zone 4 + the edge
        if kind == "all":
            a = np.linspace(0, 2 * np.pi, 48, endpoint=False)
            x, y = entry_edge(d, a, 0.49 * ENTRY_RIM[0])
        elif kind in box:
            x, y = (v.ravel() for v in np.meshgrid(box[kind][0], np.linspace(*box[kind][1], 6)))
            y = y + pan * d.L
        else:
            return base_fit(kind, day, pan)
        return np.stack([x, y, d.surf(x, y)], -1)

    def anchors_at(st):
        A, d = base_anchors(st), st["d"]
        for nm, s in {"front": "front", "head-end": "head", "halfway": "half", "farther-back": "back", "tail-end": "tail"}.items():
            y = entry_y(d, ENTRY_AT[s])
            A[nm] = (0.0, y, float(d.epi_top(np.array(0.0), np.array(y))))
        for z, L in ENTRY_CELLS.items():
            xy = np.array([c[1:] for c in L])
            m = xy[np.hypot(*(xy - xy.mean(0)).T).argmin()] * [d.W / 1.44, d.L / 2.0]      # on the cell nearest the middle, never in a gap
            for tag, s in (("", 1), ("_b", -1)) if z else (("", 1),):
                A[ENTRY_NAMES[z] + tag] = (s * m[0], m[1], float(entry_under(d, s * m[0], m[1])) + ENTRY_R)
        for (z, side, i, _c), p in zip(cells, st["entry"]):
            if i == 0 and side == cells[0][1]:
                A[f"cell{z}"] = tuple(p)
        return A
    draw(d0, 0.0, span[0])      # blender_main lists the graded objects before the first frame: they must be there by then
    return update, fit_pts, anchors_at, focus, unit


# ---- membrane (S1E02): the day 16-17 disc of sc-E05.02.01 + the two places where ectoderm lies on endoderm (front = oropharyngeal, back = cloacal membrane), the prechordal plate as a
# patch of its own ahead of the rod's tip, and the two groups of cells of S12. embryo_seg and disc.py run unchanged: they get a Disc and an Embryo derived here. README §11.
MEM_SCENE, MEM_DAYS = "sc-E05.02.01", (16, 17)
MEM_FILE = "content/E/scenes/sc-E00.01.04.json"      # the S1E01 disc under it: read too, so every shot lists it in `files` (the look id does not find it by itself)
MEM_STREAK = 0.12           # EDIT: tail end of the streak, share of the length (S1E01: 0.04): makes room for the back membrane behind it (N3)
MEM_SPOT = {"front": (0.86, 0.18, 0.09), "back": (-0.875, 0.10, 0.09)}      # EDIT: (middle, share of the half-length; half width; half length) of the patch where the two layers touch
MEM_EDGE = {"front": (0.26, 0.16), "back": (0.30, 0.16)}      # EDIT: around the patch the mesoderm thins to nothing over this distance (sideways, lengthwise): shorter = the endoderm climbs too steeply, its cells turn into spikes
MEM_PRESS = {"front": 0.03, "back": 0.015}      # EDIT: the endoderm is pressed this far into the ectoderm there, so the rounded cells of the two layers meet and no strip shows between them
MEM_BACK = 0.45             # EDIT: how much thinner the sheet is around the back membrane: less to climb for the endoderm in the little room at the tail
MEM_PLATE = (0.68, 0.19, 0.16, 0.20)      # EDIT: prechordal plate: middle (share of the half-length), half width, half length, thickness. 0.68 = 0.84 of the length from the tail
MEM_RIM = {"front": 1.0, "back": 0.85}      # EDIT: between a membrane and the margin the sheet keeps only 1 - this share of its depth in the midline: there is no room there to climb down again
MEM_JOIN = 0.02             # EDIT: the rod's sheath ends this far behind the plate's edge; its round end cells then touch the plate
MEM_PLATE_CELL = 0.088      # EDIT: its cell spacing: one row of tall cells, so it never looks like the rod's rows of round cells
MEM_R = 0.056               # EDIT: radius of a travelling cell (S12)
MEM_ROD = (7, 0.31, 0.115)  # EDIT: S12, later cells: how many, the first one's distance behind the plate, spacing
MEM_PHASE = (0.16, 0.28)    # a cell's way: on the surface to the front of the streak, in, then forward under the top layer
MEM_FRAMES = {"whole": (0.0, 0.80), "head": (1.28, 0.46), "plate": (1.36, 0.40), "plate-wide": (1.36, 0.48), "rod": (0.98, 0.46)}      # EDIT: lengthwise cut: (middle, half height) of what the camera frames, 0.1 mm
MEM_TOP = {"third": ((-0.9, 0.9), (-0.9, 0.9)), "axis": ((-0.62, 0.62), (-0.35, 1.75))}      # EDIT: from above: x and y range the camera frames
MEM_RING = {"cut": 0.23, "top": 0.22}      # EDIT: radius of the one accent ring
MEM_RING_UP = {"cut": 0.3, "top": 0.12}      # EDIT: how far it floats towards the camera: from above it stays near the surface, so it is in focus
MEM_KEYS = {"f", "day", "scene", "cut", "sacs", "pitch", "mix", "alpha", "dim", "glow", "hl", "groups", "mark_ring", "cam_lesson", "cam_short", "why"}
EXTRA_LAYERS = {**EXTRA_LAYERS, "membrane": {"meso": [*LAYERS["meso"], "MemPlate", "MemPlateCore", "MemCells1", "MemCells2"]}}      # set as a whole, as `entry`


def membrane_errors(name, spec, seg, cams):
    """Data rules of a membrane segment (README §11)"""
    errs, bad = [], lambda k, want: errs.append(f"{name}: {k} {seg.get(k)!r}: {want}")
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)      # noqa: E731
    keys = lambda v: isinstance(v, list) and v and all(isinstance(x, list) and len(x) == 2 and num(x[0]) and 0 <= x[0] <= 1 for x in v) and all(x[0] < y[0] for x, y in zip(v, v[1:]))      # noqa: E731
    state = lambda v: num(v) or isinstance(v, list) and (len(v) == 2 and all(map(num, v)) or keys(v) and all(num(x[1]) for x in v))      # noqa: E731
    cut, groups, ring, day = seg.get("cut"), seg.get("groups"), seg.get("mark_ring"), seg.get("day", 17)
    if MEM_FILE not in (spec.get("files") or []):
        errs.append(f"{name}: `files` of the shot must list {MEM_FILE} (else the look id misses a change of the disc)")
    if set(seg) - MEM_KEYS:
        errs.append(f"{name}: unknown keys {sorted(set(seg) - MEM_KEYS)}; this builder reads {sorted(MEM_KEYS)}")
    if seg.get("scene") != MEM_SCENE:
        bad("scene", f"must be {MEM_SCENE} (it is part of the look id)")
    if seg.get("sacs") is not False:
        bad("sacs", "must be false: amnion and yolk sac are not shown in this episode")
    # types first: what is wrong here would stop the later rules or the build
    form = len(errs)
    if not (cut is None or isinstance(cut, list) and len(cut) == 2 and (cut[0] == "x" and num(cut[1]) and -1 < cut[1] < 1 or cut == ["y", 0.0])):
        bad("cut", 'none = from above, ["x", share of the half-length] = across, ["y", 0.0] = lengthwise in the midline')
    if not state(day):
        bad("day", "a day, [from, to] or [[share, day], …]")
    if "pitch" in seg and not (num(seg["pitch"]) and 0.05 <= seg["pitch"] <= 0.2):
        bad("pitch", "cell spacing, 0.05 to 0.2")
    for k in ("mix", "glow"):
        if k in seg and not state(seg[k]):
            bad(k, "a number, [from, to] or [[share, value], …]")
    for k, known in (("alpha", {"epi", "meso", "endo", "hypo"}), ("dim", {"epi", "meso", "endo", "hypo", "noto", "plate"})):
        v = seg.get(k, {})
        if not (isinstance(v, dict) and set(v) <= known and all(map(state, v.values()))):
            bad(k, f"{{name: number, [from, to] or [[share, value], …]}}, names: {sorted(known)}")
    if seg.get("hl") not in (None, "node", "streak", "both"):
        bad("hl", "node, streak or both")
    if groups is not None and not (isinstance(groups, list) and len(groups) == 2 and all(isinstance(w, list) and len(w) == 2 and all(map(num, w)) and 0 <= w[0] < w[1] <= 1 for w in groups)):
        bad("groups", "[[from, to] of the plate's cells, [from, to] of the notochord's cells], shares of the segment")
    if not (ring is None or isinstance(ring, str) or keys(ring) and all(x[1] is None or isinstance(x[1], str) for x in ring)):
        bad("mark_ring", "a name or [[share of the segment, name or null], …], in order of time")
    if len(errs) > form:
        return errs
    days = days_in(day)
    if not all(MEM_DAYS[0] <= d <= MEM_DAYS[1] for d in days) or days != sorted(days):
        bad("day", f"within {MEM_DAYS}, never backwards")
    elif groups is None and days != [17.0]:
        bad("day", "17; only a segment with groups (S12) may run over days")
    if cut and cut[0] == "x" and cut[1] > 0 and abs(cut[1] - MEM_SPOT["front"][0]) > 0.5 * MEM_SPOT["front"][2]:
        bad("cut", f"a slice across ahead of the node, but not through the front membrane, would show a midline without rod or plate: use 0 or less, or {MEM_SPOT['front'][0]}")
    see = [track((seg.get("alpha") or {}).get("epi"), f / 100, 1.0) for f in range(101)]
    if groups and (cut is not None or max(see) >= 0.9):
        bad("groups", "needs the view from above with a top layer that is see-through all the time (alpha.epi)")
    if groups and groups[1][0] < groups[0][1]:
        bad("groups", "the notochord's cells set off only when the plate's are in place: two groups, never one stream (N8)")
    for k, v in (seg.get("alpha") or {}).items():
        solid = {track(v, f / 100, 1.0) > 0.9 for f in range(101)}
        if len(solid) > 1:
            bad("alpha", f"{k} crosses 0.9: there the see-through material turns solid at once, the picture jumps")
    if min(see) < 0.9 and not groups and cut is None:
        bad("alpha", "a see-through top layer without groups would show a disc with no plate")
    if any(r not in (None, "front", "plate", "back") for r in ([ring] if isinstance(ring, str) else [x[1] for x in ring or []])):
        bad("mark_ring", "front, plate or back")
    if ring and cut and cut[0] == "x":
        bad("mark_ring", "no ring on a slice across")
    for cam in cams:
        c = cam_of(seg, cam)
        fit, pan, kinds = str(c.get("fit")), c.get("pan"), {"layers", "mid"} if cut and cut[0] == "x" else set(MEM_FRAMES) if cut else {"disc", *MEM_TOP}
        if not set(fit.split(">")) <= kinds or fit.count(">") > (1 if cut and cut[0] == "y" else 0):
            errs.append(f"{name} {cam}: fit {fit!r}: one of {sorted(kinds)}" + (', or "a>b" with pan [0, 1]' if cut and cut[0] == "y" else ""))
        elif ">" in fit and not (isinstance(pan, list) and len(pan) == 2 and all(num(x) and 0 <= x <= 1 for x in pan)):
            errs.append(f"{name} {cam}: fit {fit!r} needs pan [from, to] within 0 and 1, not {pan!r}")
    return errs


def membrane_geometry(D, seg):
    """disc.py with this episode's disc: the same module for embryo_seg, but its Disc and Embryo know the membranes, the plate and the rod's tip. disc.py itself is not touched."""
    import types
    import numpy as np
    lengthwise = bool(seg.get("cut")) and seg["cut"][0] == "y"
    yp, px, py, thick = MEM_PLATE

    class MemDisc(D.Disc):
        def __init__(self, P, day, pitch=D.PITCH):
            super().__init__(P, day, pitch)
            self.y0 = -self.L + MEM_STREAK * 2 * self.L
            self.size = pitch / D.PITCH                          # the rod's cells follow the cell size, so its room does too

        def patch(self, x, y, at, rx, ry, edge):
            """1 inside an oval patch on the midline, falling to 0 at the oval that is `edge` (sideways, lengthwise) larger"""
            u = np.asarray(y, float) - at * self.L
            a = np.maximum(2e-6, np.sqrt((x / rx) ** 2 + (u / ry) ** 2))
            b = np.maximum(1e-6, np.sqrt((x / (rx + edge[0])) ** 2 + (u / (ry + edge[1])) ** 2))
            return 1 - D.smooth((1 - 1 / a) / (1 / b - 1 / a))

        def touch(self, x, y):
            """1 where ectoderm lies on endoderm: no mesoderm, no gap"""
            return np.maximum(*(self.patch(x, y, *MEM_SPOT[k], MEM_EDGE[k]) for k in ("front", "back")))

        def rim_thin(self, x, y):
            """How much the sheet is thinned between a membrane and the margin"""
            out = 0.0
            for k, side in (("front", 1), ("back", -1)):
                at, rx, _ry = MEM_SPOT[k]
                out = np.maximum(out, MEM_RIM[k] * D.smooth(side * (np.asarray(y, float) - at * self.L) / 0.10) * (1 - D.smooth((np.abs(x) - rx) / MEM_EDGE[k][0])))
            return out

        def plate(self, x, y):
            return self.patch(x, y, yp, px, py, (0.07, 0.05))

        def reach(self, y):
            """1 along the rod, from the node to its tip at the plate's tail edge"""
            g = (np.asarray(y, float) - self.tip) / (yp * self.L - py - MEM_JOIN - self.tip)
            return D.smooth(g / 0.04 + 0.5) * D.smooth((1 - g) / 0.04 + 0.5)

        def noto_stage(self, y):
            """Lengthwise: a finished rod from the node to the plate, so the layers meet only at the membranes (N5). Every other view: none, its cells are drawn by this builder or not in view"""
            r = self.reach(y) if lengthwise else np.zeros_like(np.asarray(y, float))
            return r, r, r

        def sheet_t(self, x, y):
            """By day 17 the sheet has reached the margin at full depth, also beside and ahead of the front membrane"""
            return np.maximum(super().sheet_t(x, y), D.T_MESO * D.smooth((self.day - 16.4) / 0.5)) * (1 - MEM_BACK * D.smooth((-1.15 - np.asarray(y, float)) / 0.35))

        def meso_t(self, x, y):
            m = self.sheet_t(x, y)
            if lengthwise:
                w = np.maximum(self.reach(y), self.reach(np.asarray(y, float) - 0.05)) * (1 - D.smooth((np.abs(x) - 0.15 * self.size) / 0.20))
                m = m * (1 - w) + (0.33 * self.size + 0.015) * w
            p = self.plate(x, y)
            return (m * (1 - p) + thick * p) * (1 - np.maximum(self.touch(x, y), self.rim_thin(x, y)))

        def press(self, x, y):
            return sum(MEM_PRESS[k] * self.patch(x, y, *MEM_SPOT[k], MEM_EDGE[k]) for k in MEM_PRESS)

        def low_top(self, x, y):
            return super().low_top(x, y) + self.press(x, y)

        def plate_half(self, y):
            return (px + 0.07) * np.sqrt(np.maximum(0.0, 1 - ((np.asarray(y, float) - yp * self.L) / (py + 0.09)) ** 2))

        def midgap(self, y):
            """Where the sheet leaves the midline free: beside the rod (or the cells that will form it) and the plate; closed ahead of them"""
            y = np.asarray(y, float)
            return np.maximum(0.17 * (self.size if lengthwise else 1.0) * self.reach(y), self.plate_half(y))

    class MemEmbryo(D.Embryo):
        def disc(self, day):
            d = MemDisc(self.P, day, self.pitch)
            d.plate_w = self.noto_look[1]
            if self.top_view:
                d.thin_to = 0.10
            if self.cut0 is not None and self.cut0[0] == "y":
                d.face_y = self.cut_spec[1] * d.L
            return d

        def build(self, day, noto_show=True):
            return super().build(day, noto_show and lengthwise)

        def axial_half(self, d, y):
            own = super().axial_half(d, y)
            return np.maximum(own, d.plate_half(y)) if lengthwise else own
    return types.SimpleNamespace(      # named one by one, what embryo_seg reads: handing the whole module on would put all of shots.py and disc.py into every look id
        GHOST_R=D.GHOST_R, GROOVE_SIGMA=D.GROOVE_SIGMA, MARKED_R=D.MARKED_R, NODE_R=D.NODE_R, NOTO_R=D.NOTO_R, PITCH=D.PITCH, Params=D.Params, T_LOW=D.T_LOW,
        ball_cells=D.ball_cells, smooth=D.smooth, Disc=MemDisc, Embryo=MemEmbryo, PRECHORDAL_AT=(1 + yp) / 2)


def membrane_plate_points(D, cut):
    """Cells of the prechordal plate, head end first: points, row from the cut, cell field"""
    import numpy as np
    rng, (_at, px, py, _t) = np.random.default_rng(5), MEM_PLATE
    pts, row = D.hexgrid((px + 0.1, py + 0.1), MEM_PLATE_CELL, cut, rng, jitter=0.05)
    keep = (pts[:, 0] / px) ** 2 + (pts[:, 1] / py) ** 2 <= 1.0
    pts, row = pts[keep], row[keep]
    o = np.argsort(-pts[:, 1], kind="stable")
    return pts[o], row[o], D.CellField(pts[o], row[o], cut, MEM_PLATE_CELL, power=3.4, hi_rows=100, rng=rng)


def membrane_way(d, side, to, u):
    """A cell's place at share u of its way: on the surface to the front of the streak, in through it, then straight forward in the midline to its place"""
    import numpy as np
    import disc as D
    a, b = MEM_PHASE
    s1, s2 = min(1.0, u / a), float(D.smooth((u - a) / (b - a)))
    s3 = min(1.0, max(0.0, (u - b) / (1 - b)))
    x0, y0 = side * (0.34 - 0.30 * s1), d.tip - 0.10 * (1 - s1)
    x = x0 * (1 - 0.6 * s2) if u <= b else side * 0.016 + (to[0] - side * 0.016) * float(D.smooth((s3 - 0.55) / 0.45))
    y = y0 + (to[1] - y0) * s3
    top, low = float(d.epi_top(np.array(x), np.array(y))) + 0.05, float(d.epi_bot(np.array(x), np.array(y))) - 0.03 - MEM_R
    return np.array([x, y, top + (low - top) * s2])


def membrane_u(window, n, i, f):
    """How far cell i of a group of n has come at segment share f: one after the other, all in place at the window's end"""
    a, b = window
    lag = 0.62 * (b - a) * i / max(1, n - 1)
    t = min(1.0, max(0.0, (f - a - lag) / (0.38 * (b - a))))
    return t * t * (3 - 2 * t)


def membrane_cell_material(name, group):
    """A travelling cell: top-layer colour while on the surface; once in, the plate's cells are mesoderm, the later ones have the rod's paler look (two groups, N8). Tint per cell."""
    m = S.glass_cells(name, "epi", "noto" if group == 2 else "meso", None, sss=0.6, outlined=group == 2)
    nt = m.node_tree
    tint = S.N(nt).add("ShaderNodeAttribute", attribute_name="tint").outputs["Fac"]
    for lk in list(nt.nodes["mix"].outputs[0].links):
        nt.links.new(tint, lk.to_socket)
    return m


def membrane_seg(scene, coll, seg, R, D, info, span, seed):
    """embryo_seg on this episode's disc + plate, groups of cells, ring. Returns what embryo_seg returns."""
    import numpy as np
    from mathutils import Matrix, Vector
    G = membrane_geometry(D, seg)
    base_upd, base_fit, base_anchors, focus, unit = embryo_seg(scene, coll, seg, R, G, info, span, seed)
    P = D.Params(jload(SCENES / f"{MEM_SCENE}.json"), base=D.Params(jload(SCENES / "sc-E00.01.04.json")))
    cut, groups, pitch = seg.get("cut"), seg.get("groups"), seg.get("pitch", D.PITCH if seg.get("cut") else 0.105)
    lengthwise = bool(cut) and cut[0] == "y"
    yp, px, py, thick = MEM_PLATE
    d0 = G.Disc(P, track(seg.get("day", 17), 0), pitch)
    obs, mats, ways = {}, {}, {}
    has_plate = lengthwise or bool(groups)                 # elsewhere it lies hidden under the top layer or behind the cut face

    def put(name, V, F, mat, nuc):
        if name not in obs:
            obs[name] = S.mesh_obj(scene, coll, name, V, F, mat)
        else:
            obs[name].data.vertices.foreach_set("co", np.asarray(V, np.float32).ravel())
            obs[name].data.update()
        S.set_attr(obs[name], "nuc", nuc, "FLOAT_VECTOR")
    if has_plate:
        mats["plate"] = S.glass_cells("mem_plate", "meso", None, PATTERN["meso"])      # the book counts it as mesoderm (D-175): this token, never another
        pts, _row, field = membrane_plate_points(D, ("x", 0.0) if lengthwise else None)
        if lengthwise:
            U, F = D.icosphere(4)
            core = U * [px * 0.86, py * 0.86, thick * 0.36]
            core[:, 0] = np.minimum(core[:, 0], -0.42 * MEM_PLATE_CELL)
            core += [0.0, yp * d0.L, float(d0.epi_bot(np.array(0.0), np.array(yp * d0.L))) - thick / 2]
            put("MemPlateCore", core, F, mats["plate"], np.full((len(core), 3), 9.0))
    if groups:
        n, first, step = MEM_ROD
        edge = yp * d0.L - py
        ways = {1: [(1 if i % 2 else -1, (x, y + yp * d0.L)) for i, (x, y) in enumerate(pts)], 2: [(1 if i % 2 else -1, (0.03 if i % 2 else -0.03, edge - first - step * i)) for i in range(n)]}
        for k in ways:
            mats[f"cells{k}"] = membrane_cell_material(f"mem_cells{k}", k)
    ring_keys = seg.get("mark_ring")
    rings = {"halo": entry_ring(scene, coll, "RingHalo", (1.0, 0.93, 0.95), 0.115), "ring": entry_ring(scene, coll, "Ring", S.hex_lin(S.TOKENS_ALL["accent"]), 0.075)} if ring_keys else {}

    def spot(d, k):
        """The point a ring or label sits on: from above on the surface, in the lengthwise cut on the cut face"""
        x, y = np.array(0.0), np.array((yp if k == "plate" else MEM_SPOT[k][0]) * d.L)
        z = float(d.epi_bot(x, y)) - (thick / 2 if k == "plate" else 0.0) if cut else float(d.epi_top(x, y)) + 0.05
        return np.array([0.0, float(y), z])

    def draw(d, f):
        """Plate and travelling cells at segment share f; returns where the travelling cells are"""
        now = {}
        for k, L in ways.items():
            u = [membrane_u(groups[k - 1], len(L), i, f) for i in range(len(L))]
            now[k] = (np.array([membrane_way(d, s, to, v) for (s, to), v in zip(L, u)]), np.array(u))
            fade = 1 - D.smooth((now[k][1] - 0.93) / 0.07) if k == 1 else 1.0      # at its place a cell of the first group becomes a cell of the plate
            rad = MEM_R * D.smooth(now[k][1] / 0.05) * fade
            V, F, nuc = D.ball_cells(now[k][0], np.maximum(np.repeat(rad[:, None], 3, 1), 1e-4), sub=3, cam_dir=(0, 0, 1))
            put(f"MemCells{k}", V, F, mats[f"cells{k}"], nuc)
            S.set_attr(obs[f"MemCells{k}"], "tint", np.repeat(D.smooth((now[k][1] - MEM_PHASE[0]) / 0.14), len(V) // len(L)))
        if has_plate:
            sc = D.smooth((now[1][1] - 0.90) / 0.10) if groups else np.ones(len(pts))
            V, nuc = field.place(pts + [0.0, yp * d.L], lambda x, y: d.epi_bot(x, y) - 0.008, lambda x, y: np.maximum(d.epi_bot(x, y) - 0.002 - d.meso_t(x, y), d.epi_bot(x, y) - thick), np.maximum(sc, 1e-4))
            put("MemPlate", V, field.faces(), mats["plate"], nuc)
        return now

    def update(f, t, place, q):
        st = base_upd(f, t, place, q)
        d = st["d"]
        if groups or "MemPlate" not in obs:
            st["groups"] = draw(d, f)
        if "plate" in mats:
            S.set_values(mats["plate"], dim=track((seg.get("dim") or {}).get("plate"), f, 0.0))
        if ring_keys:
            k = ring_keys if isinstance(ring_keys, str) else next((x[1] for x in reversed(ring_keys) if f >= x[0]), None)

            def orient(cam):
                for nm, ob in rings.items():
                    ob.hide_render = k is None
                    if k is None:
                        continue
                    c0 = Vector([float(x) for x in spot(d, k)])
                    far = (cam.matrix_world.translation - c0).length
                    up = MEM_RING_UP["cut" if cut else "top"] + (0.012 if nm == "ring" else 0.0)      # a marker, not tissue: drawn in front of every layer
                    ob.matrix_world = Matrix.Translation(c0 + (cam.matrix_world.translation - c0).normalized() * up) @ cam.matrix_world.to_quaternion().to_matrix().to_4x4() @ Matrix.Scale(MEM_RING["cut" if cut else "top"] * (far - up) / far, 4)
            st["ring"] = orient
        return st

    def fit_pts(kind, day, pan=0.0):
        d = G.Disc(P, day, pitch)
        if lengthwise:
            a, b = (MEM_FRAMES[k] for k in (kind.split(">") * 2)[:2])
            y, h = a[0] + (b[0] - a[0]) * pan, a[1] + (b[1] - a[1]) * pan
            z = float(d.surf(np.array(0.0), np.array(y))) - 0.43      # the middle of the three layers
            return np.array([(0.0, y + dy, z + dz) for dy in (-0.01, 0.01) for dz in (-h, h)])
        if kind in MEM_TOP:
            x, y = (v.ravel() for v in np.meshgrid(MEM_TOP[kind][0], np.linspace(*MEM_TOP[kind][1], 6)))
            y = y + pan * d.L
            return np.stack([x, y, d.surf(x, y)], -1)
        return base_fit(kind, day, pan)

    def anchors_at(st):
        A, d = base_anchors(st), st["d"]
        one = lambda fn, x, y: float(fn(np.array(float(x)), np.array(float(y))))      # noqa: E731
        if cut and cut[0] == "x":                          # a slice across: the two layers where they meet, in the middle of the slice
            y = cut[1] * d.L
            A["ecto-mid"], A["endo-mid"] = (0.0, y, (one(d.epi_top, 0, y) + one(d.epi_bot, 0, y)) / 2), (0.0, y, (one(d.low_top, 0, y) + one(d.low_bot, 0, y)) / 2)
            A.pop("notochord", None)
            return A
        for nm, k in {"front-membrane": "front", "plate": "plate", "back-membrane": "back"}.items():
            A[nm] = tuple(spot(d, k))
        if lengthwise:
            A.pop("mesoderm", None)      # it would lie on the rod here
            y = yp * d.L
            A["ecto-plate"] = (0.0, y, (one(d.epi_top, 0, y) + one(d.epi_bot, 0, y)) / 2)
            A["rod"] = A["notochord"] = (0.0, 0.92, one(d.epi_bot, 0, 0.92) - 0.17 * d.size)
        else:
            A.pop("notochord", None)
        return A
    draw(d0, 0.0)      # blender_main lists the graded objects before the first frame: they must be there by then
    return update, fit_pts, anchors_at, focus, unit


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
