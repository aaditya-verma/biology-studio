# look_dev.py - LD1 anatomy look-dev: one hero shot ("Cut across the disc", day 17, Lesson S13) built in Blender
# in the D-041 look, rendered and timed in Cycles and Eevee Next. Owner doc: tools/look-dev/README.md (spec),
# studio-docs/build/visual-style.md. Runs in two modes: with the system Python it is the wrapper (starts Blender,
# samples VRAM, encodes, writes the manifest); inside Blender (`blender -b -P look_dev.py -- ...`) it builds + renders.
import argparse, hashlib, json, math, os, random, shutil, statistics, subprocess, sys, threading, time

TOOL_VERSION = "1.3"   # 1.0 = first Measure; 1.1 = G-Eng fixes; 1.2 = gate round 2 look; 1.3 = gate round 3 look
from pathlib import Path

try:
    import bpy  # noqa: F401
    IN_BLENDER = True
except ImportError:
    IN_BLENDER = False

HERE = Path(__file__).resolve()
STUDIO_HOME = HERE.parents[4]          # tools/look-dev/look_dev.py -> repo/biology-studio -> repo -> Studio home

# EDIT: tools and defaults
BLENDER = r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe"
OUT_DEFAULT = STUDIO_HOME / "renders" / "look-dev"
FPS = 24
FRAMES_DEFAULT = (1, 192)              # 8 s at 24 fps (LD1 Measure)
SAMPLES = {"cycles": 128, "eevee": 64}
SAMPLES_PREVIEW = {"cycles": 32, "eevee": 16}
SEED = 17

# EDIT: D-031 germ-layer tokens (sRGB hex), copied from src/css/app.css :root --g-* (the owner of the values; keep in step)
TOKENS = {"ecto": "#0072B2", "meso": "#D55E00", "endo": "#E6CF3A", "ctx": "#828A99"}
# EDIT: render albedo per layer - tuned with the ΔE00 probe (--only still) so the *rendered* layer lands within ΔE00 8 of
# its token after SSS, light and AgX (visual-style §5); the token itself never changes
ALBEDO = {**TOKENS, "ecto": "#00538F", "endo": "#F5D21C"}
BACKDROP = ((0.03, 0.011, 0.015), (0.16, 0.055, 0.06))   # far warm background shell: dark rose -> warm glow behind

# EDIT: geometry (Blender units; 1 unit = 0.1 mm, sc-E00.01.04 day 17). Thickness + cell size exaggerated ("Not to scale").
DISC_LEN = 4.0          # cranial +2 .. caudal -2 (y)
WIDTH_RATIO = 0.72
PEAR = 0.35             # narrower caudally
Y_CUT = -0.4            # transverse cut through the primitive streak (streak runs caudal end -> node near y = 0)
CURVE = 0.12            # dorsal-convex curvature: z -= CURVE * x^2
T_ECTO, T_MESO, T_ENDO = 0.32, 0.34, 0.19
GROOVE_DEPTH, GROOVE_SIGMA, RIDGE = 0.13, 0.07, 0.035
CELL = 0.15             # cell diameter at the cut face (exaggerated ~2x so cells read at 720p)
DOME = 0.085            # dorsal-surface cell domes (apical ends of the columnar ectoderm cells)
NUC = 0.52              # nucleus radius as a share of the cell radius
AMNION_H, YOLK_D, MEMBRANE_T = 0.75, 1.15, 0.035

# EDIT: camera (one push-in), DOF, lights
AGX_LOOK = "None"           # EDIT: AgX look
LAYER_SAT = 1.0             # EDIT: scene-linear saturation on the germ layers only, before AgX (AgX greys strong colours;
                            # with this the rendered layers stay near their tokens - checked by the ΔE00 probe)
LENS_MM = 100.0
SUBJECT_START, SUBJECT_END = 0.47, 0.585  # camera targets (bbox); the visible silhouette lands at ~0.45 -> ~0.60 (G-Art r1)
CAM_ELEV_DEG = 26.0     # more dorsal, so the curvature and the groove read in 3D (G-Art r1)
FSTOP = 0.045          # macro: at this scene scale (1 unit = 1 m to Blender) a wide aperture gives the macro falloff
KEY_W, BACK_W, FILL_W = 1300.0, 7000.0, 220.0
BACK_COLOR = (1.0, 0.5, 0.34)
WORLD_COLOR = (0.075, 0.03, 0.038)

# EDIT: grade (ASC CDL, scene-linear, applied in the compositor to everything except the three germ layers)
GRADE = {"slope": (1.10, 0.95, 0.96), "offset": (0.006, 0.001, 0.003), "power": (0.97, 1.0, 1.0)}

# EDIT: S1E01 cut lengths for --project (script.json lengths_s + primer._dur)
CUTS = [("Short", 51.8), ("Lesson primer", 20.7), ("Lesson body", 328.6 - 20.7), ("General", 189.5)]
PROJECT_FPS = 30
NIGHT_H = 8.0

LAYER_OBJS = {"ecto": ["Ecto", "EctoCells"], "meso": ["Meso", "MesoCells"], "endo": ["Endo", "EndoCells"]}


def parse(argv):
    p = argparse.ArgumentParser(description="LD1 look-dev: one hero shot in Cycles + Eevee Next")
    p.add_argument("--engine", default="both", choices=["cycles", "eevee", "both"])
    p.add_argument("--frames", default=None)
    p.add_argument("--res", default="720")
    p.add_argument("--samples", type=int, default=None)
    p.add_argument("--seed", type=int, default=SEED)
    p.add_argument("--only", default=None, choices=["build", "still", "anim", "encode"])
    p.add_argument("--preview", action="store_true")
    p.add_argument("--debug", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--project", action="store_true")
    p.add_argument("--out", default=str(OUT_DEFAULT))
    p.add_argument("--blender", default=BLENDER)
    p.add_argument("--rundir", default=None, help=argparse.SUPPRESS)   # set by the wrapper for Blender
    return p.parse_args(argv)


def res_of(s):
    if "x" in s:
        w, h = s.lower().split("x")
        return int(w), int(h)
    h = int(s)
    return int(round(h * 16 / 9)) // 2 * 2, h


def frames_of(a, still):
    if a.frames:
        if "-" in a.frames:
            f0, f1 = a.frames.split("-")
            return int(f0), int(f1)
        f = int(a.frames)
        return f, f
    if still:
        return 96, 96
    return FRAMES_DEFAULT


def settings_of(a, engine):
    w, h = res_of(a.res)
    still = a.only == "still"
    f0, f1 = frames_of(a, still)
    step = 1
    samples = a.samples or SAMPLES[engine]
    if a.preview:
        w, h = 640, 360
        samples = a.samples or SAMPLES_PREVIEW[engine]
        step = 1 if still else 4
    return {"engine": engine, "res": [w, h], "frames": [f0, f1], "step": step, "fps": FPS, "samples": samples,
            "seed": a.seed, "preview": a.preview, "only": a.only, "debug": a.debug,
            "grade": GRADE, "tokens": TOKENS}


def run_name(s):
    f0, f1 = s["frames"]
    tag = f"{f0}" if f0 == f1 else f"{f0}-{f1}"
    return f"{s['engine']}-{s['res'][1]}p-{tag}" + ("-preview" if s["preview"] else "")


# ----------------------------------------------------------------------------------------------- wrapper (system Python)
def sh(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=30).stdout.strip()
    except Exception as e:  # noqa: BLE001
        return f"n/a ({e.__class__.__name__})"


def gpu_info():
    q = sh(["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader"])
    parts = [x.strip() for x in q.split(",")]
    return {"gpu": parts[0] if parts else q, "driver": parts[1] if len(parts) > 1 else "n/a",
            "vram_total": parts[2] if len(parts) > 2 else "n/a"}


def vram_used():
    q = sh(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"])
    try:
        return int(q.splitlines()[0])
    except Exception:  # noqa: BLE001
        return None


class VramSampler(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.peak, self.stop = 0, threading.Event()

    def run(self):
        while not self.stop.is_set():
            v = vram_used()
            if v is not None:
                self.peak = max(self.peak, v)
            self.stop.wait(1.0)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def encode(rundir, s):
    frames = sorted((rundir / "frames").glob("frame_*.png"))
    if len(frames) < 2:
        print(f"[ld1] encode FAILED: {len(frames)} frames in {rundir / 'frames'}", flush=True)
        return None
    mp4 = rundir / f"ld1-{s['engine']}-{s['res'][1]}p.mp4"
    fps = s["fps"] // s["step"] if s["step"] > 1 else s["fps"]
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-start_number", str(s["frames"][0]),
           "-i", str(rundir / "frames" / "frame_%04d.png"), "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
           "-pix_fmt", "yuv420p", str(mp4)]
    if s["step"] > 1:   # preview: frames are not contiguous -> use a glob-free concat of what exists
        lst = rundir / "frames.txt"
        body = "".join(f"file '{p.as_posix()}'\nduration {1 / fps:.5f}\n" for p in frames)
        lst.write_text(body + f"file '{frames[-1].as_posix()}'\n", encoding="utf-8")   # concat drops the last duration
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c:v", "libx264",
               "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", "-r", str(fps), str(mp4)]
    t = time.perf_counter()
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print("[ld1] ffmpeg FAILED:", r.stderr[-800:], flush=True)
        return None
    return {"file": mp4.name, "bytes": mp4.stat().st_size, "mb": round(mp4.stat().st_size / 1e6, 3),
            "sha256": sha256(mp4), "encode_s": round(time.perf_counter() - t, 2), "codec": "libx264 veryfast crf 23"}


def wrapper(a):
    out = Path(a.out).resolve()
    if a.project:
        return project(out)
    if HERE.parents[2] in (out, *out.parents):
        print(f"[ld1] FAILED: --out {out} is inside the repo; render outputs never go in the repo", flush=True)
        return 2
    if not a.dry_run and a.only in (None, "anim", "encode") and not shutil.which("ffmpeg"):
        print("[ld1] FAILED: ffmpeg not on PATH", flush=True)
        return 2
    tuning = {k: os.environ[k] for k in ("LD1_ALBEDO", "LD1_LAYER_SAT") if os.environ.get(k)}
    if tuning:
        print(f"[ld1] TUNING OVERRIDE (not a Measure run): {tuning}", flush=True)
    engines = ["cycles", "eevee"] if a.engine == "both" else [a.engine]
    script_hash = sha256(HERE)
    rc_all = 0
    for eng in engines:
        s = settings_of(a, eng)
        if tuning:
            s["tuning"] = tuning
        rundir = out / run_name(s)
        scene_hash = hashlib.sha256((script_hash + json.dumps(s, sort_keys=True)).encode()).hexdigest()
        cmd = [a.blender, "-b", "--factory-startup", "-noaudio", "-P", str(HERE), "--",
               "--engine", eng, "--res", f"{s['res'][0]}x{s['res'][1]}", "--frames", f"{s['frames'][0]}-{s['frames'][1]}",
               "--samples", str(s["samples"]), "--seed", str(s["seed"]), "--rundir", str(rundir)]
        if a.only:
            cmd += ["--only", a.only]
        if a.preview:
            cmd += ["--preview"]
        if a.debug:
            cmd += ["--debug"]
        print(f"[ld1] {eng}: {json.dumps({k: s[k] for k in ('res', 'frames', 'step', 'samples', 'seed')})}", flush=True)
        print(f"[ld1] out: {rundir}", flush=True)
        if a.dry_run:
            print("[ld1] dry-run:", subprocess.list2cmdline(cmd), flush=True)
            continue
        rundir.mkdir(parents=True, exist_ok=True)
        render = None
        if a.only != "encode":
            base = vram_used()
            samp = VramSampler()
            samp.start()
            t0 = time.perf_counter()
            p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                                 errors="replace")
            for line in p.stdout:
                if a.debug or line.startswith(("[ld1]", "Error", "Traceback", "FAIL")) or "Error:" in line:
                    print(line.rstrip(), flush=True)
            rc = p.wait()
            wall = time.perf_counter() - t0
            samp.stop.set()
            samp.join(2)
            if rc != 0:
                print(f"[ld1] FAILED: Blender exit {rc}", flush=True)
                rc_all = rc
                continue
            render = {"wall_s": round(wall, 1), "vram_idle_mib": base, "vram_peak_mib": samp.peak,   # device-wide
                      "vram_peak_above_idle_mib": (samp.peak - base) if base is not None else None,
                      "vram_note": "device-wide nvidia-smi memory.used, first GPU; see gpu_processes"}
        enc = encode(rundir, s) if a.only in (None, "anim", "encode") else None
        inner = {}
        if (rundir / "blender.json").exists():
            inner = json.loads((rundir / "blender.json").read_text(encoding="utf-8"))
        if a.only in (None, "anim", "encode") and enc is None:
            rc_all = rc_all or 3
        mpath = rundir / "manifest.json"
        if a.only == "encode" and mpath.exists():      # keep the render record, update the video only
            man = json.loads(mpath.read_text(encoding="utf-8"))
            man["video"], man["encoded"] = enc, time.strftime("%Y-%m-%d %H:%M:%S %z")
            mpath.write_text(json.dumps(man, indent=1), encoding="utf-8")
            continue
        man = {"step": "LD1", "shot": "Cut across the disc (S13, day 17)", "tool": "tools/look-dev/look_dev.py",
               "tool_version": TOOL_VERSION, "written": time.strftime("%Y-%m-%d %H:%M:%S %z"),
               "scene_hash": scene_hash, "script_sha256": script_hash, "settings": s, "gpu": gpu_info(),
               "gpu_processes": sh(["nvidia-smi", "--query-compute-apps=pid,process_name,used_memory",
                                    "--format=csv,noheader"]),
               "ffmpeg": sh(["ffmpeg", "-version"]).splitlines()[0] if shutil.which("ffmpeg") else None,
               "python": sys.version.split()[0], "render": render, "blender": inner, "video": enc}
        mpath.write_text(json.dumps(man, indent=1), encoding="utf-8")
        t = inner.get("timing", {})
        print(f"[ld1] DONE {eng}: {t.get('frames', '?')} frames · mean {t.get('mean_s', '?')} s/frame · "
              f"render {t.get('render_s', '?')} s · wall {render and render['wall_s']} s · "
              f"VRAM peak {render and render['vram_peak_mib']} MiB · mp4 {enc and enc['mb']} MB", flush=True)
    return rc_all


def project(out):
    rows = []
    for m in sorted(out.glob("*/manifest.json")):
        d = json.loads(m.read_text(encoding="utf-8"))
        t = (d.get("blender") or {}).get("timing") or {}
        s = d["settings"]
        if s["preview"] or s.get("tuning") or not t.get("median_s") or t.get("frames", 0) < 12:
            continue
        rows.append((s["engine"], s["res"][1], t["median_s"], t["frames"], m.parent.name))
    if not rows:
        print("[ld1] no full manifests yet")
        return 1
    best = {}
    for eng, h, med, n, name in rows:   # keep the run with the most frames per engine + height
        if (eng, h) not in best or n > best[(eng, h)][1]:
            best[(eng, h)] = (med, n, name)
    print(f"Projection at {PROJECT_FPS} fps, median s/frame of this hero shot; night = {NIGHT_H:g} h")
    print("| Cut | s | engine | 720p hours | 720p nights | 1080p hours | 1080p nights |")
    print("|---|---|---|---|---|---|---|")
    for cut, sec in CUTS:
        for eng in ("cycles", "eevee"):
            cells = []
            for h in (720, 1080):
                if (eng, h) in best:
                    hrs = sec * PROJECT_FPS * best[(eng, h)][0] / 3600
                    cells += [f"{hrs:.1f}", f"{hrs / NIGHT_H:.2f}"]
                else:
                    cells += ["n/m", "n/m"]
            print(f"| {cut} | {sec:g} | {eng} | " + " | ".join(cells) + " |")
    print("Runs used:", {f"{k[0]} {k[1]}p": v[2] for k, v in best.items()})
    return 0


# ----------------------------------------------------------------------------------------------------- inside Blender
def srgb_to_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_lin(h):
    h = h.lstrip("#")
    return tuple(srgb_to_lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4))


def half_width(y):
    """Disc half-width at y: ellipse, narrower caudally (pear)."""
    L = DISC_LEN / 2
    e = math.sqrt(max(0.0, 1 - (y / L) ** 2))
    taper = 1 - PEAR * 0.5 * (1 - (y + L) / DISC_LEN)
    return DISC_LEN * WIDTH_RATIO / 2 * max(e, 0.12) * taper


def groove_w(x, y):
    """0..1 weight of the groove floor (shading mask)."""
    fade = min(1.0, max(0.0, (y + 1.85) / 0.35))
    return fade * math.exp(-(x / (0.8 * GROOVE_SIGMA)) ** 2)


def surface_z(x, y):
    return -CURVE * x * x


def groove(x, y):
    """Primitive groove (a groove, not a ridge: M1 G-Sci note) flanked by low primitive ridges; fades at the caudal end."""
    fade = min(1.0, max(0.0, (y + 1.85) / 0.35))
    g = -GROOVE_DEPTH * math.exp(-(x / GROOVE_SIGMA) ** 2)
    r = RIDGE * math.exp(-((abs(x) - 2.4 * GROOVE_SIGMA) / (1.2 * GROOVE_SIGMA)) ** 2)
    return fade * (g + r)


def blender_main(a):
    import bmesh
    import bpy
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view

    s = settings_of(a, a.engine)
    if os.environ.get("LD1_ALBEDO"):          # tuning only: albedo override for the ΔE00 probe loop
        ALBEDO.update(json.loads(os.environ["LD1_ALBEDO"]))
    if os.environ.get("LD1_LAYER_SAT"):
        globals()["LAYER_SAT"] = float(os.environ["LD1_LAYER_SAT"])
    rundir = Path(a.rundir)
    (rundir / "frames").mkdir(parents=True, exist_ok=True)
    rng = random.Random(s["seed"])
    log = lambda *m: print("[ld1]", *m, flush=True)  # noqa: E731

    scene = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)

    # ---- materials
    def principled(name, token, sss=0.0, transmission=0.0, coat=0.0, rough=0.45, alpha=1.0, pattern=None, bump=0.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        base = hex_lin(ALBEDO[token]) + (1.0,)
        bsdf.inputs["Base Color"].default_value = base
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Subsurface Weight"].default_value = sss
        if sss:
            bsdf.subsurface_method = "RANDOM_WALK"
            bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.55, 0.35)
            bsdf.inputs["Subsurface Scale"].default_value = 0.4 * CELL / 2   # ~0.4 cell radius (G-Art r1)
        bsdf.inputs["Transmission Weight"].default_value = transmission
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Alpha"].default_value = alpha
        if transmission:
            bsdf.inputs["IOR"].default_value = 1.35   # thin fluid-filled membrane
            bsdf.inputs["Specular IOR Level"].default_value = 0.3   # no mirror: a membrane, not a shell (G-Art/G-Sci r1)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        if pattern:
            # colour never the only cue (H5): dots / diagonal / horizontal lines darken the base by 18 %
            if pattern == "dots":
                v = nt.nodes.new("ShaderNodeTexVoronoi")
                v.inputs["Scale"].default_value = 1 / 0.11
                v.inputs["Randomness"].default_value = 0.0
                nt.links.new(tc.outputs["Object"], v.inputs["Vector"])
                cut = nt.nodes.new("ShaderNodeMath"); cut.operation = "LESS_THAN"
                cut.inputs[1].default_value = 0.28
                nt.links.new(v.outputs["Distance"], cut.inputs[0])
            else:
                w = nt.nodes.new("ShaderNodeTexWave")
                w.bands_direction = "DIAGONAL" if pattern == "diag" else "Z"
                # Blender wave bands: n = coord * scale * 20 (axis) or * 10 (diagonal) -> period 2*pi / (20 * scale)
                period = 0.14
                w.inputs["Scale"].default_value = 2 * math.pi / ((10 * math.sqrt(2) if pattern == "diag" else 20) * period)
                w.inputs["Distortion"].default_value = 0.0
                nt.links.new(tc.outputs["Object"], w.inputs["Vector"])
                cut = nt.nodes.new("ShaderNodeMath"); cut.operation = "GREATER_THAN"
                cut.inputs[1].default_value = 0.72
                nt.links.new(w.outputs["Fac"], cut.inputs[0])
            mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
            mix.inputs[6].default_value = base
            mix.inputs[7].default_value = tuple(c * 0.86 for c in base[:3]) + (1.0,)
            nt.links.new(cut.outputs[0], mix.inputs[0])
            nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
        if sss:
            # nucleus: attribute `nucw` (cut-face cells only; slabs read 0) darkens the base to 58 %
            at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "nucw"
            mr = nt.nodes.new("ShaderNodeMapRange")
            mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.05, 0.3
            nt.links.new(at.outputs["Fac"], mr.inputs["Value"])
            nm = nt.nodes.new("ShaderNodeMix"); nm.data_type = "RGBA"
            src = bsdf.inputs["Base Color"].links[0].from_socket if bsdf.inputs["Base Color"].is_linked else None
            if src is not None:
                nt.links.new(src, nm.inputs[6])
            else:
                nm.inputs[6].default_value = base
            nm.inputs[7].default_value = tuple(c * 0.34 for c in base[:3]) + (1.0,)
            nt.links.new(mr.outputs["Result"], nm.inputs[0])
            # groove floor shading: attribute `grv` (ectoderm only) darkens the trough so it never reads as a ridge (G-Sci r1)
            ga = nt.nodes.new("ShaderNodeAttribute"); ga.attribute_name = "grv"
            gm = nt.nodes.new("ShaderNodeMix"); gm.data_type = "RGBA"; gm.blend_type = "MULTIPLY"
            nt.links.new(nm.outputs[2], gm.inputs[6])
            gm.inputs[7].default_value = (0.38, 0.38, 0.42, 1.0)
            nt.links.new(ga.outputs["Fac"], gm.inputs[0])
            nt.links.new(gm.outputs[2], bsdf.inputs["Base Color"])
        if bump:
            # cell borders: Voronoi distance-to-edge -> shallow grooves between cells
            vb = nt.nodes.new("ShaderNodeTexVoronoi")
            vb.feature = "DISTANCE_TO_EDGE"
            vb.inputs["Scale"].default_value = 1 / DOME
            nt.links.new(tc.outputs["Object"], vb.inputs["Vector"])
            b = nt.nodes.new("ShaderNodeBump")
            b.inputs["Strength"].default_value = bump
            b.inputs["Distance"].default_value = 0.02
            nt.links.new(vb.outputs["Distance"], b.inputs["Height"])
            nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
        try:  # Eevee Next: ray-traced refraction for the membranes
            m.use_raytrace_refraction = transmission > 0
        except AttributeError:
            pass
        return m

    M = {
        "ecto": principled("ecto", "ecto", sss=0.55, coat=0.1, rough=0.5, pattern="dots", bump=0.35),
        "meso": principled("meso", "meso", sss=0.55, coat=0.2, rough=0.42, pattern="diag", bump=0.25),
        "endo": principled("endo", "endo", sss=0.5, coat=0.2, rough=0.42, pattern="horiz", bump=0.25),
        "membrane": principled("membrane", "ctx", sss=0.0, transmission=0.8, coat=0.2, rough=0.42),
        "dust": principled("dust", "ctx", rough=0.6),
    }
    M["yolk"] = principled("yolk", "ctx", sss=0.0, transmission=0.35, coat=0.2, rough=0.42)
    for key, deep in (("membrane", False), ("yolk", True)):
        mt = M[key].node_tree
        b_ = mt.nodes["Principled BSDF"]
        col = b_.inputs["Base Color"].default_value[:]
        lw = mt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
        edge = mt.nodes.new("ShaderNodeMix"); edge.data_type = "RGBA"
        edge.inputs[6].default_value = col
        edge.inputs[7].default_value = tuple(min(1, c * 1.8) for c in col[:3]) + (1,)
        mt.links.new(lw.outputs["Facing"], edge.inputs[0])           # fresnel edge: the wall reads as a thin membrane
        out_col = edge.outputs[2]
        if deep:   # yolk sac: darker toward the floor + less transmission there, so it reads as a deep, fluid-filled sac (G-Sci r2)
            tc_ = mt.nodes.new("ShaderNodeTexCoord")
            sep = mt.nodes.new("ShaderNodeSeparateXYZ")
            mt.links.new(tc_.outputs["Object"], sep.inputs[0])
            mr_ = mt.nodes.new("ShaderNodeMapRange")
            mr_.inputs["From Min"].default_value, mr_.inputs["From Max"].default_value = -0.6 - YOLK_D, -0.6
            mr_.inputs["To Min"].default_value, mr_.inputs["To Max"].default_value = 0.08, 1.0
            mt.links.new(sep.outputs["Z"], mr_.inputs["Value"])
            dk = mt.nodes.new("ShaderNodeMix"); dk.data_type = "RGBA"; dk.blend_type = "MULTIPLY"
            dk.inputs[0].default_value = 1.0
            mt.links.new(out_col, dk.inputs[6])
            cmb = mt.nodes.new("ShaderNodeCombineXYZ")
            for i_ in range(3):
                mt.links.new(mr_.outputs["Result"], cmb.inputs[i_])
            mt.links.new(cmb.outputs[0], dk.inputs[7])
            out_col = dk.outputs[2]
            b_.inputs["Transmission Weight"].default_value = 0.35
        mt.links.new(out_col, b_.inputs["Base Color"])
    em = M["dust"].node_tree.nodes["Principled BSDF"]
    em.inputs["Emission Color"].default_value = (1.0, 0.75, 0.62, 1)
    em.inputs["Emission Strength"].default_value = 0.6

    def new_obj(name, bm, mat, smooth=True):
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        if smooth:
            me.shade_smooth()
        ob = bpy.data.objects.new(name, me)
        scene.collection.objects.link(ob)
        ob.data.materials.append(mat)
        return ob

    # ---- disc layers: curved sheets clipped to the pear outline, kept caudal of the cut
    def sheet(name, z_top, thick, mat, nu, nv, cells=False, top_groove=False):
        bm = bmesh.new()
        glay = bm.verts.layers.float.new("grv") if top_groove else None
        L = DISC_LEN / 2
        verts = []
        for j in range(nv + 1):
            y = Y_CUT - (Y_CUT + L - 0.02) * j / nv
            row = []
            hw = half_width(y)
            for i in range(nu + 1):
                u = -1 + 2 * i / nu
                x = u * hw
                z = z_top + surface_z(x, y) + (groove(x, y) if top_groove else 0.0)
                vv = bm.verts.new((x, y, z))
                if glay:
                    vv[glay] = groove_w(x, y)
                row.append(vv)
            verts.append(row)
        for j in range(nv):
            for i in range(nu):
                bm.faces.new((verts[j][i], verts[j + 1][i], verts[j + 1][i + 1], verts[j][i + 1]))   # normal +z (dorsal)
        ob = new_obj(name, bm, mat)
        if cells:
            tex = bpy.data.textures.new(name + "Cells", type="VORONOI")
            tex.noise_scale = DOME
            tex.distance_metric = "DISTANCE"
            tex.color_mode = "INTENSITY"
            d = ob.modifiers.new("cells", "DISPLACE")
            d.texture = tex
            d.texture_coords = "LOCAL"
            d.direction = "Z"
            d.mid_level = 0.0
            d.strength = -0.028
        sol = ob.modifiers.new("thick", "SOLIDIFY")
        sol.thickness = thick
        sol.offset = -1.0
        sol.use_even_offset = True
        return ob

    z_ecto = 0.0
    z_meso = z_ecto - T_ECTO - 0.01
    z_endo = z_meso - T_MESO - 0.01
    ecto = sheet("Ecto", z_ecto, T_ECTO, M["ecto"], 360, 200, cells=True, top_groove=True)
    sheet("Meso", z_meso, T_MESO, M["meso"], 180, 100)
    sheet("Endo", z_endo, T_ENDO, M["endo"], 180, 100)

    # ---- cut-face cells: columnar ectoderm, packed round mesoderm, cuboidal endoderm; each with a nucleus (attribute
    # `nucw`, 1 at the nucleus centre on the side facing the cut, 0 elsewhere) - one mesh per layer, backed by its slab
    def cells(name, mat, z_of, thick, shape, rows_z, groove_follow=False, loose=0.0, nuc=NUC):
        bm = bmesh.new()
        lay = bm.verts.layers.float.new("nucw")
        glay = bm.verts.layers.float.new("grv")
        hw = half_width(Y_CUT) * 0.985
        step = shape[0] * 0.93
        n = 0
        for r in range(rows_z):
            x = -hw + step / 2 + (step / 2 if r % 2 else 0)
            while x < hw - step / 3:
                if loose and rng.random() < 0.1 * loose:   # mesenchyme: a few gaps (the meso slab behind stays solid)
                    x += step
                    continue
                jx = x + rng.uniform(-0.08 - 0.3 * loose, 0.08 + 0.3 * loose) * step
                ztop = z_of + surface_z(jx, Y_CUT) + (groove(jx, Y_CUT) if groove_follow else 0.0)
                zc = ztop - (r + 0.5) * thick / rows_z + rng.uniform(-0.05 - 0.2 * loose, 0.05 + 0.2 * loose) * thick / rows_z
                yc = Y_CUT + 0.01 - rng.uniform(0, 0.12) * CELL
                sc = rng.uniform(0.92 - 0.2 * loose, 1.06)
                irr = [1 + rng.uniform(-0.25, 0.25) * loose for _ in range(3)]   # irregular, not beads
                m = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=0.5)
                for v in m["verts"]:
                    u = v.co * 2.0                      # unit sphere coords
                    rr = math.hypot(u.x, u.z)
                    v[lay] = max(0.0, 1.0 - rr / nuc) if u.y > 0.25 else 0.0
                    v.co.x = v.co.x * shape[0] * sc * irr[0] + jx
                    v.co.y = v.co.y * shape[1] * sc * irr[1] + yc
                    v.co.z = v.co.z * shape[2] * sc * irr[2] + zc
                    v[glay] = groove_w(v.co.x, Y_CUT) if groove_follow else 0.0
                n += 1
                x += step
        log(f"{name}: {n} cells")
        return new_obj(name, bm, mat)

    cells("EctoCells", M["ecto"], z_ecto, T_ECTO, (CELL * 0.56, CELL * 0.75, T_ECTO * 0.96), 1, groove_follow=True)
    cells("MesoCells", M["meso"], z_meso, T_MESO, (CELL * 0.95, CELL * 0.9, T_MESO / 2 * 0.98), 2, loose=1.0,
          nuc=NUC * 0.7)   # smaller mesoderm nuclei (G-Art r2)
    cells("EndoCells", M["endo"], z_endo, T_ENDO, (CELL * 1.1, CELL * 0.85, T_ENDO * 0.95), 1)

    # ---- membranes: amnion dome above, yolk-sac bowl below; both cut open at the transverse plane (real cavities)
    def dome(name, z0, a_x, b_y, c_z, up):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=128, v_segments=64, radius=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x * a_x, v.co.y * b_y, z0 + v.co.z * c_z))
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        r = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, z0), plane_no=(0, 0, -1 if up else 1), clear_outer=True)
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, Y_CUT, 0), plane_no=(0, 1, 0), clear_outer=True)
        L = DISC_LEN / 2
        for v in bm.verts:   # follow the disc: pear taper + the same dorsal-convex curvature, so the walls meet its margin
            taper = 1 - PEAR * 0.5 * (1 - (max(-L, min(L, v.co.y)) + L) / DISC_LEN)
            v.co.x *= taper
            xm = min(abs(v.co.x), half_width(max(-L + 0.02, min(L, v.co.y))))
            v.co.z += -CURVE * xm * xm
        ob = new_obj(name, bm, M["membrane" if up else "yolk"])
        sol = ob.modifiers.new("wall", "SOLIDIFY")
        sol.thickness = MEMBRANE_T
        sol.offset = 0.0
        return ob

    hw_max = DISC_LEN * WIDTH_RATIO / 2
    dome("Amnion", z_ecto - 0.04, hw_max * 1.03, DISC_LEN / 2 * 1.04, AMNION_H, up=True)
    dome("YolkSac", z_endo - T_ENDO + 0.03, hw_max * 1.0, DISC_LEN / 2 * 1.04, YOLK_D, up=False)   # joins the endoderm margin

    # ---- dust: background only, out of focus, slow, sparse (visual-style §7)
    bm = bmesh.new()
    dust_pts = []
    for _ in range(28):
        p = Vector((rng.uniform(-9, 9), rng.uniform(-16, -7), rng.uniform(-6, 6)))
        m = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rng.uniform(0.04, 0.09))
        for v in m["verts"]:
            v.co += p
        dust_pts.append(p)
    dust = new_obj("Dust", bm, M["dust"])
    f0, f1 = s["frames"]
    dust.location = (0, 0, 0)
    dust.keyframe_insert("location", frame=FRAMES_DEFAULT[0])
    dust.location = (0.35, 0, 0.18)
    dust.keyframe_insert("location", frame=FRAMES_DEFAULT[1])
    try:
        for fc in dust.animation_data.action.fcurves:
            for k in fc.keyframe_points:
                k.interpolation = "LINEAR"
    except AttributeError:
        pass

    # ---- backdrop: a far shell (background, not tissue) - dark rose with a warm glow behind the subject, soft noise;
    # always far out of focus, graded with the background
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=60.0)
    bmat = bpy.data.materials.new("backdrop")
    bmat.use_nodes = True
    bn = bmat.node_tree
    for n in list(bn.nodes):
        bn.nodes.remove(n)
    o_ = bn.nodes.new("ShaderNodeOutputMaterial")
    emi = bn.nodes.new("ShaderNodeEmission")
    tc = bn.nodes.new("ShaderNodeTexCoord")
    nrm = bn.nodes.new("ShaderNodeVectorMath"); nrm.operation = "NORMALIZE"
    bn.links.new(tc.outputs["Object"], nrm.inputs[0])
    dot = bn.nodes.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = (0.0, -0.97, 0.25)
    bn.links.new(nrm.outputs[0], dot.inputs[0])
    noi = bn.nodes.new("ShaderNodeTexNoise"); noi.inputs["Scale"].default_value = 0.06
    bn.links.new(tc.outputs["Object"], noi.inputs["Vector"])
    add = bn.nodes.new("ShaderNodeMath"); add.operation = "MULTIPLY_ADD"
    bn.links.new(noi.outputs["Fac"], add.inputs[0]); add.inputs[1].default_value = 0.45
    bn.links.new(dot.outputs["Value"], add.inputs[2])
    mr = bn.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.1; mr.inputs["From Max"].default_value = 1.2
    bn.links.new(add.outputs[0], mr.inputs["Value"])
    mx = bn.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
    mx.inputs[6].default_value = BACKDROP[0] + (1,); mx.inputs[7].default_value = BACKDROP[1] + (1,)
    bn.links.new(mr.outputs["Result"], mx.inputs[0])
    bn.links.new(mx.outputs[2], emi.inputs["Color"])
    bn.links.new(emi.outputs[0], o_.inputs["Surface"])
    bd = new_obj("Backdrop", bm, bmat)
    bd.visible_shadow = False

    # ---- world
    world = bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = WORLD_COLOR + (1,)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0

    # ---- lights: soft key from cranial-dorsal, warm backlight from caudal (rim), weak fill
    def area(name, loc, target, power, size, color=(1, 1, 1)):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy, ld.size, ld.color = power, size, color
        ob = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(ob)
        ob.location = loc
        ob.visible_glossy = False          # Cycles: no softbox reflected in the membranes
        ld.specular_factor = 0.0           # Eevee: same (no hotspot in the amnion, G-Art/G-Sci r1)
        d = Vector(target) - Vector(loc)
        ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        return ob

    area("Key", (2.2, 5.5, 3.6), (0, Y_CUT, -0.3), KEY_W, 5.0)
    area("Back", (0.0, -4.2, 1.2), (0, -0.4, -0.3), BACK_W, 8.0, BACK_COLOR)   # warm rim, behind on the camera line (G-Art r2)
    area("Fill", (-5.0, 3.0, -1.5), (0, Y_CUT, -0.6), FILL_W, 6.0, (0.85, 0.9, 1.0))

    # ---- camera: one push-in; DOF focused on the cut face
    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = LENS_MM
    cam_d.sensor_fit = "HORIZONTAL"
    cam_d.sensor_width = 36.0
    cam = bpy.data.objects.new("Cam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam
    w, h = s["res"]
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.resolution_percentage = 100
    subject_top, subject_bot = z_ecto - 0.04 + AMNION_H, z_endo - T_ENDO + 0.03 - YOLK_D
    subj_h = subject_top - subject_bot
    target = Vector((0, Y_CUT, (subject_top + subject_bot) / 2))
    vfov = 2 * math.atan((36.0 * h / w) / 2 / LENS_MM)
    elev = math.radians(CAM_ELEV_DEG)

    def cam_at(frac):
        dist = subj_h / frac / (2 * math.tan(vfov / 2))
        return target + Vector((0, math.cos(elev) * dist, math.sin(elev) * dist)), dist

    for fr, frac in ((FRAMES_DEFAULT[0], SUBJECT_START), (FRAMES_DEFAULT[1], SUBJECT_END)):
        loc, dist = cam_at(frac)
        cam.location = loc
        cam.rotation_euler = (target - loc).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert("location", frame=fr)
        cam.keyframe_insert("rotation_euler", frame=fr)
    cam_d.dof.use_dof = True
    cam_d.dof.aperture_fstop = FSTOP
    focus = bpy.data.objects.new("Focus", None)
    scene.collection.objects.link(focus)
    focus.location = (0, Y_CUT + 0.02, z_meso - T_MESO / 2)
    cam_d.dof.focus_object = focus

    if s["debug"]:
        ax = bpy.data.objects.new("Axes", None)
        ax.empty_display_type = "ARROWS"
        scene.collection.objects.link(ax)
        for o in scene.objects:
            o.show_bounds = True

    # ---- engine
    scene.frame_start, scene.frame_end, scene.frame_step = f0, f1, s["step"]
    scene.render.fps = s["fps"]
    vs = scene.view_settings
    vs.view_transform = "AgX"
    vs.look = AGX_LOOK
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.filepath = str(rundir / "frames" / "frame_")
    device = "n/a"
    denoiser = "n/a"
    if s["engine"] == "cycles":
        scene.render.engine = "CYCLES"
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        names = []
        for d in prefs.devices:
            d.use = d.type == "OPTIX"
            if d.use:
                names.append(d.name)
        scene.cycles.device = "GPU" if names else "CPU"
        device = "OptiX: " + ", ".join(names) if names else "CPU (no OptiX device!)"
        if not names and not s["debug"]:
            raise RuntimeError("no OptiX device: refusing to time Cycles on the CPU (use --debug to allow)")
        scene.cycles.samples = s["samples"]
        scene.cycles.use_adaptive_sampling = True
        scene.cycles.adaptive_threshold = 0.02
        scene.cycles.use_denoising = True
        scene.cycles.denoiser = "OPTIX"
        scene.cycles.seed = s["seed"]
        scene.cycles.use_animated_seed = False
        scene.cycles.max_bounces = 12
        scene.cycles.transmission_bounces = 8
        scene.cycles.transparent_max_bounces = 8
        denoiser = "OptiX"
    else:
        ids = [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
        scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in ids else "BLENDER_EEVEE"
        ee = scene.eevee
        ee.taa_render_samples = s["samples"]
        for attr, val in (("use_raytracing", True), ("use_shadows", True), ("shadow_ray_count", 2),
                          ("shadow_step_count", 8), ("use_volumetric_shadows", False)):
            try:
                setattr(ee, attr, val)
            except (AttributeError, TypeError):
                pass
        try:
            ee.ray_tracing_options.resolution_scale = "1"
        except (AttributeError, TypeError):
            pass
        device = "GPU (Eevee Next)"
    scene.view_layers[0].use_pass_cryptomatte_object = True

    # ---- compositor: CDL warm grade everywhere except the three germ layers (cryptomatte mask)
    scene.use_nodes = True
    nt = scene.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    rl = nt.nodes.new("CompositorNodeRLayers")
    comp = nt.nodes.new("CompositorNodeComposite")
    cb = nt.nodes.new("CompositorNodeColorBalance")
    cb.correction_method = "OFFSET_POWER_SLOPE"
    cb.slope, cb.offset, cb.power = GRADE["slope"], GRADE["offset"], GRADE["power"]
    nt.links.new(rl.outputs["Image"], cb.inputs["Image"])

    def crypto(names):
        c = nt.nodes.new("CompositorNodeCryptomatteV2")
        c.source = "RENDER"
        c.scene = scene
        try:
            c.layer_name = "ViewLayer.CryptoObject"
        except TypeError:
            pass
        c.matte_id = ", ".join(names)
        nt.links.new(rl.outputs["Image"], c.inputs["Image"])
        return c

    layers_mask = crypto(sum(LAYER_OBJS.values(), []))
    mix = nt.nodes.new("CompositorNodeMixRGB")
    nt.links.new(layers_mask.outputs["Matte"], mix.inputs[0])
    nt.links.new(cb.outputs["Image"], mix.inputs[1])     # fac 0 = graded (background, light, dust, ctx)
    hs = nt.nodes.new("CompositorNodeHueSat")
    hs.inputs["Saturation"].default_value = LAYER_SAT
    nt.links.new(rl.outputs["Image"], hs.inputs["Image"])
    nt.links.new(hs.outputs["Image"], mix.inputs[2])     # fac 1 = germ layers: no grade, AgX saturation compensation only
    nt.links.new(mix.outputs["Image"], comp.inputs["Image"])

    probe = None
    if a.only == "still":
        probe = rundir / "probe"
        probe.mkdir(exist_ok=True)
        fo = nt.nodes.new("CompositorNodeOutputFile")
        fo.base_path = str(probe)
        fo.format.file_format = "OPEN_EXR"
        fo.file_slots.clear()
        for key, names in list(LAYER_OBJS.items()) + [("ctx", ["Amnion", "YolkSac"])]:
            fo.file_slots.new(f"mask_{key}_")
            nt.links.new(crypto(names).outputs["Matte"], fo.inputs[f"mask_{key}_"])

    # ---- subject share of frame height at first + last frame (framing rule)
    subj_objs = [o for o in scene.objects if o.name in ("Amnion", "YolkSac", "Ecto", "Meso", "Endo")]
    share = {}
    for fr in FRAMES_DEFAULT:
        scene.frame_set(fr)
        bpy.context.view_layer.update()
        ys = []
        for o in subj_objs:
            for c in o.bound_box:
                ys.append(world_to_camera_view(scene, cam, o.matrix_world @ Vector(c)).y)
        share[str(fr)] = round(max(ys) - min(ys), 3)

    if s["debug"] or a.only == "build":
        bpy.ops.wm.save_as_mainfile(filepath=str(rundir / "scene.blend"))
        log("saved", rundir / "scene.blend")
    info = {"albedo": ALBEDO, "layer_sat": LAYER_SAT, "blender": bpy.app.version_string, "build_hash": bpy.app.build_hash.decode(), "engine": scene.render.engine,
            "device": device, "denoiser": denoiser, "view_transform": "AgX", "subject_share": share,
            "triangles": tri_count(bpy, scene)}
    if a.only == "build":
        (rundir / "blender.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
        return

    # ---- render with per-frame timing
    times, t_start = [], {}

    def pre(sc, *_):
        t_start["t"] = time.perf_counter()

    def post(sc, *_):
        dt = time.perf_counter() - t_start.get("t", time.perf_counter())
        times.append((sc.frame_current, round(dt, 3)))
        log(f"frame {sc.frame_current} {dt:.2f}s ({len(times)} done)")

    bpy.app.handlers.render_pre.append(pre)
    bpy.app.handlers.render_post.append(post)
    t0 = time.perf_counter()
    if a.only == "still":
        scene.frame_set(f0)
        scene.render.filepath = str(probe / "final")
        bpy.ops.render.render(write_still=True)
    else:
        bpy.ops.render.render(animation=True)
    render_s = time.perf_counter() - t0
    secs = [t for _, t in times]
    want = 1 if a.only == "still" else len(range(f0, f1 + 1, s["step"]))
    if len(secs) != want:
        raise RuntimeError(f"rendered {len(secs)} of {want} frames")
    info["timing"] = {"frames": len(secs), "render_s": round(render_s, 1),
                      "mean_s": round(statistics.mean(secs), 3) if secs else None,
                      "median_s": round(statistics.median(secs), 3) if secs else None,
                      "first_s": secs[0] if secs else None, "max_s": max(secs) if secs else None,
                      "mean_after_first_s": round(statistics.mean(secs[1:]), 3) if len(secs) > 1 else None}
    (rundir / "timing.json").write_text(json.dumps(times), encoding="utf-8")
    if probe:
        info["delta_e00"] = delta_e_probe(probe, f0)
    (rundir / "blender.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    log("timing", json.dumps(info["timing"]))
    if probe:
        log("deltaE00", json.dumps(info["delta_e00"]))


def tri_count(bpy, scene):
    dg = bpy.context.evaluated_depsgraph_get()
    n = 0
    for o in scene.objects:
        if o.type != "MESH":
            continue
        oe = o.evaluated_get(dg)
        me = oe.to_mesh()
        me.calc_loop_triangles()
        n += len(me.loop_triangles)
        oe.to_mesh_clear()
    return n


def delta_e_probe(probe, frame):
    """Mean CIELAB of each layer's in-mask pixels in the final frame vs its D-031 token (visual-style §5: ΔE00 <= 8)."""
    import bpy
    import numpy as np

    def load(p):
        im = bpy.data.images.load(str(p))
        a = np.array(im.pixels[:], dtype=np.float32).reshape(im.size[1], im.size[0], im.channels)
        return a

    def to_lab(rgb):  # rgb: sRGB-encoded 0..1, (..., 3)
        c = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
        m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
        xyz = c @ m.T / np.array([0.95047, 1.0, 1.08883])
        f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
        return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)

    def de00(l1, l2):
        L1, a1, b1 = l1
        L2, a2, b2 = l2
        C1, C2 = math.hypot(a1, b1), math.hypot(a2, b2)
        Cb = (C1 + C2) / 2
        G = 0.5 * (1 - math.sqrt(Cb ** 7 / (Cb ** 7 + 25 ** 7)))
        a1p, a2p = a1 * (1 + G), a2 * (1 + G)
        C1p, C2p = math.hypot(a1p, b1), math.hypot(a2p, b2)
        h1 = math.degrees(math.atan2(b1, a1p)) % 360
        h2 = math.degrees(math.atan2(b2, a2p)) % 360
        dL, dC = L2 - L1, C2p - C1p
        dh = 0 if C1p * C2p == 0 else (h2 - h1 if abs(h2 - h1) <= 180 else h2 - h1 - 360 if h2 > h1 else h2 - h1 + 360)
        dH = 2 * math.sqrt(C1p * C2p) * math.sin(math.radians(dh / 2))
        Lb, Cbp = (L1 + L2) / 2, (C1p + C2p) / 2
        hb = (h1 + h2) / 2 if abs(h1 - h2) <= 180 else (h1 + h2 + 360) / 2 if h1 + h2 < 360 else (h1 + h2 - 360) / 2
        if C1p * C2p == 0:
            hb = h1 + h2
        T = (1 - 0.17 * math.cos(math.radians(hb - 30)) + 0.24 * math.cos(math.radians(2 * hb))
             + 0.32 * math.cos(math.radians(3 * hb + 6)) - 0.20 * math.cos(math.radians(4 * hb - 63)))
        SL = 1 + 0.015 * (Lb - 50) ** 2 / math.sqrt(20 + (Lb - 50) ** 2)
        SC, SH = 1 + 0.045 * Cbp, 1 + 0.015 * Cbp * T
        RT = (-2 * math.sqrt(Cbp ** 7 / (Cbp ** 7 + 25 ** 7))
              * math.sin(math.radians(60 * math.exp(-(((hb - 275) / 25) ** 2)))))
        return math.sqrt((dL / SL) ** 2 + (dC / SC) ** 2 + (dH / SH) ** 2 + RT * (dC / SC) * (dH / SH))

    final = load(sorted(probe.glob("final*.png"))[-1])[..., :3]
    lab = to_lab(final)
    out = {}
    for key in ("ecto", "meso", "endo"):
        mf = [probe / f"mask_{key}_{frame:04d}.exr"]
        if not mf[0].exists():
            out[key] = "no mask"
            continue
        mask = load(mf[-1])[..., 0]
        sel = mask > 0.95          # fully covered pixels only: drops edges mixed by anti-aliasing / DOF
        if sel.sum() < 50:
            out[key] = f"only {int(sel.sum())} px"
            continue
        mean = lab[sel].mean(0)
        px = lab[sel]
        lit = px[px[:, 0] >= np.median(px[:, 0])].mean(0)   # lit cell body: brighter half (drops nuclei + shadow)
        h = TOKENS[key].lstrip("#")
        tok = to_lab(np.array([[int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]]))[0]
        out[key] = {"px": int(sel.sum()), "mean_lab": [round(float(v), 1) for v in mean],
                    "token_lab": [round(float(v), 1) for v in tok], "de00": round(de00(tuple(tok), tuple(mean)), 1),
                    "pass_le_8": de00(tuple(tok), tuple(mean)) <= 8,
                    "lit_lab": [round(float(v), 1) for v in lit], "de00_lit": round(de00(tuple(tok), tuple(lit)), 1)}
    return out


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
        sys.exit(wrapper(parse(sys.argv[1:])))
