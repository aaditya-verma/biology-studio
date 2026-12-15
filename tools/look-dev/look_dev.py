# look_dev.py - LD1 anatomy look-dev: one hero shot ("Cut across the disc", day 17, Lesson S13) built in Blender
# in the D-041 look, rendered and timed in Cycles and Eevee Next. Owner doc: tools/look-dev/README.md (spec),
# studio-docs/build/visual-style.md. Runs in two modes: with the system Python it is the wrapper (starts Blender,
# samples VRAM, encodes, writes the manifest); inside Blender (`blender -b -P look_dev.py -- ...`) it builds + renders.
import argparse, hashlib, json, math, os, random, shutil, statistics, subprocess, sys, time

TOOL_VERSION = "1.4"   # 1.0 = first Measure; 1.1 = G-Eng fixes; 1.2 = gate round 2 look; 1.3 = gate round 3 look; 1.4 = R1a: look moved to scene.py (same pixels), probe on the D-118 rule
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

sys.path.insert(0, str(Path(__file__).resolve().parent))   # Blender runs the script without its folder on sys.path
import scene as S  # noqa: E402
from scene import ALBEDO, CELL, DOME, TOKENS, GRADE, gpu_info, sh, sha256, tri_count, VramSampler, vram_used  # noqa: E402

# EDIT: geometry (Blender units; 1 unit = 0.1 mm, sc-E00.01.04 day 17). Thickness + cell size exaggerated ("Not to scale").
DISC_LEN = 4.0          # cranial +2 .. caudal -2 (y)
WIDTH_RATIO = 0.72
PEAR = 0.35             # narrower caudally
Y_CUT = -0.4            # transverse cut through the primitive streak (streak runs caudal end -> node near y = 0)
CURVE = 0.12            # dorsal-convex curvature: z -= CURVE * x^2
T_ECTO, T_MESO, T_ENDO = 0.32, 0.34, 0.19
GROOVE_DEPTH, GROOVE_SIGMA, RIDGE = 0.13, 0.07, 0.035
NUC = 0.52              # nucleus radius as a share of the cell radius
AMNION_H, YOLK_D, MEMBRANE_T = 0.75, 1.15, 0.035

# EDIT: camera (one push-in), DOF, lights
LENS_MM = 100.0
SUBJECT_START, SUBJECT_END = 0.47, 0.585  # camera targets (bbox); the visible silhouette lands at ~0.45 -> ~0.60 (G-Art r1)
CAM_ELEV_DEG = 26.0     # more dorsal, so the curvature and the groove read in 3D (G-Art r1)
FSTOP = 0.045          # macro: at this scene scale (1 unit = 1 m to Blender) a wide aperture gives the macro falloff
KEY_W, BACK_W, FILL_W = 1300.0, 7000.0, 220.0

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
    script_hash = hashlib.sha256((sha256(HERE) + sha256(HERE.parent / "scene.py")).encode()).hexdigest()   # both files make the look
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
        S.LAYER_SAT = float(os.environ["LD1_LAYER_SAT"])
    rundir = Path(a.rundir)
    (rundir / "frames").mkdir(parents=True, exist_ok=True)
    rng = random.Random(s["seed"])
    log = lambda *m: print("[ld1]", *m, flush=True)  # noqa: E731

    scene = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)

    # ---- materials
    M = S.materials(YOLK_D)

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

    S.backdrop(new_obj)
    S.world_light(scene)

    # ---- lights: soft key from cranial-dorsal, warm backlight from caudal (rim), weak fill
    area = lambda *k: S.area(scene, *k)  # noqa: E731

    area("Key", (2.2, 5.5, 3.6), (0, Y_CUT, -0.3), KEY_W, 5.0)
    area("Back", (0.0, -4.2, 1.2), (0, -0.4, -0.3), BACK_W, 8.0, S.BACK_COLOR)   # warm rim, behind on the camera line (G-Art r2)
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
    vs.look = S.AGX_LOOK
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.filepath = str(rundir / "frames" / "frame_")
    device, denoiser = S.engine(scene, s)

    nt, crypto, graded, raw = S.grade_nodes(scene, LAYER_OBJS)

    probe = None
    if a.only == "still":
        probe = rundir / "probe"
        probe.mkdir(exist_ok=True)
        S.probe_outputs(nt, crypto, graded, raw, probe, list(LAYER_OBJS.items()) + [("ctx", ["Amnion", "YolkSac"])])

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
    info = {"albedo": ALBEDO, "layer_sat": S.LAYER_SAT, "blender": bpy.app.version_string, "build_hash": bpy.app.build_hash.decode(), "engine": scene.render.engine,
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
        info["delta_e00"] = S.delta_e_probe(probe, f0)
    (rundir / "blender.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    log("timing", json.dumps(info["timing"]))
    if probe:
        log("deltaE00", json.dumps(info["delta_e00"]))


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
