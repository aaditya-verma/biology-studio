"""M1b host-shot runner (Laptop 1). Owner doc: studio-docs/build/pipeline-reference.md §7 · spec: host.json.
Run from this folder in an Anaconda Prompt (conda activate bio):
  python m1b.py check                 # tools, fonts, GPU — writes nothing else
  python m1b.py all                   # tts → tex → sheet → palette → shot → captions → encode → report → compare
  python m1b.py all --preview         # 360×640, 8 samples: whole pipeline in ~3–5 min
  python m1b.py selftest              # v8: checks host.json, the kit code, swatch ΔE, paisley + tassels — no Blender, writes nothing
  python m1b.py shawltest             # v8 test-first: 4 shawl stills at 1080 + a board → out\\review\\shawl_*.png
  python m1b.py t1b                   # D-051: only what owner check T1b needs, one run at 720×1280 → out\\for_drive\\
  python m1b.py ep [--only S01] [--cut lesson] [--cam short] [--timings T --voice V] [--over SS1clip.mp4]
                                      # HSF: the S1E01 host shots (S01, S24, SS1's cut-in) → out\\ep\\<shot>-<cut>-<cam>\\ (README § Episode)
  python m1b.py <step> [--only A|B|<expression>] [--debug] [--dry-run] [--cycles] [--nvenc] [--safe]
Steps: check | tts | tex | sheet | shot | palette | captions | encode | report | compare (palette after shot: it reads the shot probes).  Output: out\\ (never committed) → out\\for_drive\\.
Quality pass (v2): tex = generated shawl/leather textures; palette = ΔE00 on RENDERED pixels (probe masks from the front tile);
compare = side-by-side with the Canva refs for G-Art (refs stay on the laptop: handoff\\m1b-host\\canva-refs)."""
import argparse, glob, hashlib, json, math, os, shutil, subprocess, sys, time
from datetime import datetime

os.environ.setdefault("PYTHONUTF8", "1")  # child steps print Hindi captions
KIT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(KIT, "out")
SPEC = json.load(open(os.path.join(KIT, "host.json"), encoding="utf-8"))
TIMES = os.path.join(OUT, "timings.json")


def studio_home():
    """Studio home = the first parent folder holding apps\\ (works from Studio home tools\\m1b-host\\ or the repo clone's tools/m1b-host/).
    EDIT: or set STUDIO_HOME."""
    if os.environ.get("STUDIO_HOME"):
        return os.environ["STUDIO_HOME"]
    d = KIT
    for _ in range(6):
        d = os.path.dirname(d)
        if os.path.isdir(os.path.join(d, "apps")):
            return d
    return os.path.join(KIT, "..", "..")


def sh(cmd, dry=False, **kw):
    print(">", " ".join(f'"{c}"' if " " in str(c) else str(c) for c in cmd), flush=True)
    if dry:
        return subprocess.CompletedProcess(cmd, 0, "", "")
    return subprocess.run(cmd, **kw)


def cap(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=60).stdout.strip()
    except Exception as e:
        return f"n/a ({e.__class__.__name__})"


def jload(p, d=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except OSError:
        return d


def jsave(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(d, open(p, "w", encoding="utf-8"), indent=2, ensure_ascii=False)


def timed(name, fn, a):
    t0 = time.time(); fn(a); dt = round(time.time() - t0, 1)
    if not a.dry_run and name != "selftest":
        t = jload(TIMES, {}); t[name + ("_preview" if a.preview else "")] = dt; jsave(TIMES, t)
    print(f"[m1b] {name} {dt} s", flush=True)


def find_blender():
    cands = [shutil.which("blender")] + glob.glob(r"C:\Program Files\Blender Foundation\*\blender.exe") + \
        glob.glob(os.path.join(studio_home(), "apps", "blender*", "blender.exe"))  # EDIT: Blender location
    cands = [c for c in cands if c and os.path.exists(c)]
    return sorted(cands)[-1] if cands else None


def fonts_dir():
    fd = os.path.abspath(os.path.join(KIT, SPEC["captions"]["fonts_dir"]))
    return fd if os.path.isdir(fd) else os.path.join(studio_home(), "apps", "fonts")


def res(a):
    return "preview" if a.preview else "ship"


# ---------------- steps ----------------
def s_check(a):
    fd = fonts_dir()
    have = [os.path.basename(f) for f in glob.glob(os.path.join(fd, "*.[ot]tf"))]
    r = {"blender": find_blender() or "MISSING", "ffmpeg": cap(["ffmpeg", "-version"]).splitlines()[0] if shutil.which("ffmpeg") else "MISSING",
         "libass": "yes" if "ass" in cap(["ffmpeg", "-hide_banner", "-filters"]) else "NO",
         "gpu": cap(["nvidia-smi", "--query-gpu=name,driver_version,memory.total,temperature.gpu", "--format=csv,noheader"]),
         "fonts_dir": fd, "fonts": have,
         "need_fonts": [f for f in ("Inter", "NotoSansDevanagari") if not any(f.lower() in h.lower() for h in have)]}
    try:
        import kokoro; r["kokoro"] = getattr(kokoro, "__version__", "installed")
    except ImportError:
        r["kokoro"] = "MISSING (pip install kokoro)"
    print(json.dumps(r, indent=2))
    if r["need_fonts"]:
        print("[m1b] Fonts missing → see README §Setup 2 (Inter + Noto Sans Devanagari, OFL) into", fd)
    if not a.dry_run:
        jsave(os.path.join(OUT, "check.json"), r)


def voice_current():
    """v8 install: the spoken line is reused while its words, voice and speed are unchanged, so a laptop without Kokoro can still render.
    Force a new line with the `tts` step."""
    A = os.path.join(OUT, "audio"); w = jload(os.path.join(A, "words.json"), {}) or {}; i = w.get("info") or {}; v = SPEC["line"]["voice"]
    norm = lambda s: "".join(c for c in s.lower() if c.isalnum())
    said = norm("".join(x.get("w", x.get("word", x.get("text", ""))) for x in w.get("words", [])))  # the words lipsync.py timed = what is in the audio
    same = i.get("voice") == v["voice"] and i.get("speed") == v["speed"] and said == norm(SPEC["line"]["en"])
    return same and all(os.path.exists(os.path.join(A, f)) for f in ("line.wav", "visemes.json"))


def s_tts(a):
    sh([sys.executable, os.path.join(KIT, "lipsync.py")] + (["--debug"] if a.debug else []) + (["--dry-run"] if a.dry_run else []), check=True)


def s_tex(a):
    h0 = None if a.dry_run else begin("tex", a)
    sh([sys.executable, os.path.join(KIT, "tex.py")] + [f for f, on in (("--preview", a.preview), ("--debug", a.debug), ("--dry-run", a.dry_run)) if on], check=True)
    if not a.dry_run:
        finish("tex", a, h0)


def _plain(x):
    """host.json without its notes (keys starting with _), so rewording a comment never invalidates a render."""
    if isinstance(x, dict):
        return {k: _plain(v) for k, v in x.items() if not k.startswith("_") and k != "version_note"}
    return [_plain(v) for v in x] if isinstance(x, list) else x


def render_hash():
    """Everything that changes the rendered pixels: render code, host.json (no notes, captions, audio or credit), visemes, sculpt file."""
    sp = {k: v for k, v in _plain(jload(os.path.join(KIT, "host.json"))).items() if k not in ("captions", "encode", "credit", "line", "audio", "safe", "episode")}
    h = hashlib.sha256(json.dumps(sp, sort_keys=True).encode())
    sc = (sp.get("quality", {}).get("face", {}).get("sculpt") or {}).get("file")
    for f in [os.path.join(KIT, x) for x in ("blender_host.py", "tex.py", "tassel.py")] + [os.path.join(OUT, "audio", "visemes.json")] + \
            ([os.path.join(studio_home(), sc)] if sc else []):
        h.update(open(f, "rb").read() if os.path.exists(f) else b"-")
    return h.hexdigest()[:16]


def text_hash():
    """What is burned in as captions and written in the transcript (host.json on disk now, not the copy loaded at start)."""
    sp = _plain(jload(os.path.join(KIT, "host.json"))); h = hashlib.sha256(json.dumps({k: sp.get(k) for k in ("captions", "line")}, sort_keys=True).encode())
    h.update(open(os.path.join(KIT, "captions.py"), "rb").read())
    return h.hexdigest()[:16]


TEXT0 = text_hash()  # this run's SPEC was read together with this hash


# v8 (G-Eng): each step leaves a stamp {id, hash, res, uses: ids of the steps it read}. QA walks the chain tex → sheet/shot → palette/encode,
# so nothing from an older kit, another size or a crashed run can pass. tex + sheet folders are shared by both sizes → one stamp each.
def stamp_path(step, a):
    k = "" if step in ("tex", "sheet", "palette") else "_" + res(a) + ("_rm" if a.reduced_motion else "")
    return os.path.join(OUT, "stamps", f"{step}{k}.json")


def get_stamp(step, a):
    return jload(stamp_path(step, a), {}) or {}


def begin(step, a):
    """Drop the old stamp and hash the kit BEFORE the work starts."""
    if os.path.exists(stamp_path(step, a)):
        os.remove(stamp_path(step, a))
    return render_hash()


def finish(step, a, h0, uses=(), **kw):
    if render_hash() != h0:
        sys.exit(f"[m1b] the kit was edited while `{step}` ran → its output is not trusted; run it again")
    os.makedirs(os.path.join(OUT, "stamps"), exist_ok=True)
    jsave(stamp_path(step, a), dict({"id": f"{step}-{time.time():.3f}", "hash": h0, "res": res(a), "uses": {u: get_stamp(u, a).get("id") for u in uses}}, **kw))


def build_facts(mode, a):
    bl = jload(os.path.join(OUT, f"build_log_{mode}.json"), {}) or {}
    return {"engine": engine(a), "failed": bl.get("failed"), "shawl": bl.get("shawl"), "frame_box": bl.get("frame_box"), "no_sim": bool(a.no_sim)}


def good_frames(fd, size):
    """How many frames really decode at the right size (a damaged PNG is silently skipped by ffmpeg)."""
    from PIL import Image
    n = 0
    for f in sorted(glob.glob(os.path.join(fd, "f_*.png"))):
        try:
            with Image.open(f) as im:
                im.load(); n += im.size == tuple(size)
        except Exception as e:
            print("[m1b] bad frame", f, e)
    return n


def chain_check(a):
    """→ list of problems (empty = every output comes from this kit, this size, complete)."""
    bad = []; rh = render_hash(); st = {s: get_stamp(s, a) for s in ("tex", "sheet", "shot", "palette", "captions", "encode")}
    for s, x in st.items():
        if not x:
            bad.append(f"{s}: no finished run"); continue
        if x["hash"] != rh: bad.append(f"{s}: made with another version of the kit")
        if x["res"] != res(a): bad.append(f"{s}: made at {x['res']}")
        if s in ("captions", "encode") and x.get("text") != text_hash(): bad.append(f"{s}: captions / line edited since → run captions, encode, report")
        bad += [f"{s}: older than the current {u}" for u, i in x["uses"].items() if not i or i != st.get(u, {}).get("id")]
    if text_hash() != TEXT0: bad.append("host.json captions / line were edited while this ran")
    for s in ("sheet", "shot"):
        x = st[s]
        if not x: continue
        if x["engine"] != engine(a): bad.append(f"{s}: engine {x['engine']}")
        if x["failed"] != []: bad.append(f"{s}: failed parts {x['failed']}")
        if x["no_sim"] or not str(x["shawl"]).startswith(("sim ok", "cache ")): bad.append(f"{s}: shawl is not simulated ({x['shawl']})")
    if st["shot"]:
        want = round(SPEC["video"]["fps"] * SPEC["video"]["seconds"])
        if st["shot"]["frames"] != want: bad.append(f"shot: {st['shot']['frames']} good frames of {want}")
        fb = st["shot"]["frame_box"] or {}
        bad += [f"shot {s['id']}: shawl cut by the frame {fb.get(s['id'])}" for s in SPEC["video"]["shots"]
                if not fb.get(s["id"]) or fb[s["id"]][0] < -1 or fb[s["id"]][1] > 1]
    return bad


def blender(a, mode, extra=()):
    b = find_blender()
    if not b and a.dry_run:
        b = "blender"
    if not b:
        sys.exit("[m1b] Blender not found — install 4.5 LTS or put it in apps\\blender*")
    cmd = [b, "-b", "--factory-startup", "--python-exit-code", "1", "-P", os.path.join(KIT, "blender_host.py"), "--", "--mode", mode, "--res", res(a),
           "--engine", engine(a)]
    for f, on in (("--preview", a.preview), ("--debug", a.debug), ("--dry-run", a.dry_run), ("--reduced-motion", a.reduced_motion),
                  ("--palette-pass", getattr(a, "palette_pass", False)), ("--no-sim", getattr(a, "no_sim", False)), ("--strict", getattr(a, "strict", False))):
        if on:
            cmd.append(f)
    if a.only and not extra:
        cmd += ["--only", a.only]
    if getattr(a, "frames", None):
        cmd += ["--frames", a.frames]
    sh(cmd + list(extra), dry=a.dry_run, check=True)


def engine(a):
    """v8: host.json video.engine_default (cycles for the lantern body); --eevee forces the v7 Eevee look, --cycles forces Cycles."""
    if getattr(a, "eevee", False):
        return "eevee"
    return "cycles" if a.cycles or SPEC["video"].get("engine_default") == "cycles" else "eevee"


def s_shawltest(a):
    """v8 test-first (draft knob 3): shawl turntable stills on the studio plate, same model + sim cache as the shot → a board with
    a crop of the Canva turnaround beside them if it is on the laptop. Owner/G-Art score the shawl row (pass ≥ 4) before the full shot."""
    blender(a, "shawltest")
    if a.dry_run:
        return
    from PIL import Image, ImageDraw
    rv = os.path.join(OUT, "review"); ims = sorted(glob.glob(os.path.join(rv, "shawl_[0-9]*.png")))
    ref = os.path.join(studio_home(), "handoff", "m1b-host", "canva-refs", "nani-ref-turnaround.png")
    items = ([("REF (crop)", Image.open(ref).convert("RGB"))] if os.path.exists(ref) else []) + [(os.path.basename(p)[6:9] + "°", Image.open(p).convert("RGB")) for p in ims]
    if not ims:
        print("[m1b] shawltest: no stills"); return
    h = 700; items = [(l, im.resize((int(im.width * h / im.height), h))) for l, im in items]
    W = sum(im.width for _, im in items) + 20 * (len(items) + 1); B = Image.new("RGB", (W, h + 60), "#101010"); d = ImageDraw.Draw(B); x = 20
    for l, im in items:
        B.paste(im, (x, 45)); d.text((x, 15), l, fill="#FFFFFF"); x += im.width + 20
    B.save(os.path.join(rv, "shawl_board.png")); print("[m1b] shawltest → out\\review\\shawl_board.png (local only: the ref is an AI image)")


def s_selftest(a):
    """v8: no Blender, no GPU, writes nothing in out\\ — checks the spec, the kit code, colours, paisley density and tassel maths.
    Exit 1 on any FAIL. Run it after every host.json edit."""
    import py_compile, tempfile
    sys.path.insert(0, KIT)
    import de, tassel
    res_ = []

    def ok(name, cond, info=""):
        res_.append((name, bool(cond), info)); print(f"[selftest] {'PASS' if cond else 'FAIL'}  {name}  {info}", flush=True)
    V, Q, PAL = SPEC["video"], SPEC.get("quality", {}), SPEC["host"]["palette"]
    ok("host.json version 8", SPEC.get("version") == 8, f"version {SPEC.get('version')}")
    for f in ("blender_host.py", "m1b.py", "tex.py", "tassel.py", "de.py", "loud.py", "captions.py", "lipsync.py"):
        try:
            py_compile.compile(os.path.join(KIT, f), doraise=True, cfile=os.path.join(tempfile.gettempdir(), f + "c")); ok(f"compiles {f}", True)
        except py_compile.PyCompileError as e:
            ok(f"compiles {f}", False, str(e).splitlines()[-1])
    L = Q.get("lantern", {})
    ok("lantern values", 0 <= L.get("transmission", 0) <= 1 and 1.0 <= L.get("ior", 1.45) <= 2.0 and 0.5 <= L.get("core", {}).get("scale", 0.82) < 0.95,
       f"transmission {L.get('transmission')} · IOR {L.get('ior')} · core {L.get('core', {}).get('scale')}")
    ok("lantern needs Cycles → engine_default cycles", not (L.get("on") and L.get("cycles_only")) or V.get("engine_default") == "cycles", V.get("engine_default"))
    ok("rim glow kept (D-052)", Q.get("rim", {}).get("on") and Q.get("rim", {}).get("strength", 0) > 0)
    ok("outline still off (G-Art R5)", not Q.get("outline", {}).get("on"))
    ok("DOF f-stop", 1.4 <= V.get("dof_fstop", 2.2) <= 8, f"f/{V.get('dof_fstop')}")
    S = Q.get("shawl", {})
    ok("shawl heavy wool sim", S.get("sim") and S.get("self_collision") and S.get("floor_collide") and S.get("mass", 0) >= 0.4, f"mass {S.get('mass')} · bending {S.get('bending')}")
    tl = S.get("tassel", {}).get("len", [0, 0])
    ok("tassels reach the floor, hem stays off it", -0.505 < S.get("z_hem", 0) <= -0.40 and S.get("z_hem", 0) - tl[1] <= -0.505,
       f"z_hem {S.get('z_hem')} · tassel {tl} (floor −0.505; a hem on the floor splays the fringe flat — M1V8 shawltest)")
    M_ = Q.get("face", {}).get("mouth", {})
    ok("mouth = carved crease (moustache fix)", M_.get("style") == "crease" and M_.get("crease_sigma", 0) >= 2 * (math.pi * 0.37 / Q["face"].get("body_seg", [128])[0]) / 2,
       f"sigma {M_.get('crease_sigma')} vs mesh step {math.pi * 0.37 / Q['face'].get('body_seg', [128])[0] * 2:.4f} (subsurf ×2)")
    sp = os.path.join(studio_home(), Q.get("face", {}).get("sculpt", {}).get("file", ""))
    print(f"[selftest] info  face sculpt file: {'found' if os.path.exists(sp) else 'none yet (scripted face)'} — {sp}")
    sw = {k: PAL[k] for k in ("body", "shawl", "shawl_dark", "embroidery", "book_cover")}
    for k, c in sw.items():
        d, t, v = de.check(c); ok(f"swatch {k} {c} ΔE00 ≥ 15", d >= 15 or k == "book_cover", f"{d:.1f} vs {t} ({v})" + (" · prop: logged" if k == "book_cover" else ""))
    for k in ("lip", "page_glow", "blush"):
        d, t, v = de.check(PAL[k]); print(f"[selftest] info  feature {k} {PAL[k]} ΔE00 {d:.1f} vs {t} ({v}) — small feature, logged not gated")
    hem_n = S.get("nu", 128) + 1; est = tassel.estimate(hem_n, S.get("tassel"))
    ok("tassel strands within budget (6 GB)", est <= tassel.settings(S.get("tassel"))["budget"], f"≈{est} strands")
    hem = [(0.42 * math.cos(t_), 0.42 * math.sin(t_), -0.49) for t_ in (2 * math.pi * i / hem_n for i in range(hem_n))]
    above = [(x * 0.99, y * 0.99, z + 0.02) for x, y, z in hem]
    st, kn = tassel.tassels(hem, above, -0.505, S.get("tassel"), 1)
    zmin = min(p[2] for s_ in st for p in s_); lens = [math.dist(s_[0], s_[-1]) for s_ in st]
    tip = sum(math.dist(s_[-1], (k_[0][0], k_[0][1], s_[-1][2])) for s_, k_ in zip(st, [kn[i * len(kn) // len(st)] for i in range(len(st))])) / len(st)
    ok("tassels: none below the floor", zmin >= -0.505, f"min z {zmin:.4f}")
    ok("tassels: uneven lengths", (max(lens) - min(lens)) / max(lens) > 0.2, f"{min(lens):.3f}–{max(lens):.3f}")
    ok("tassels: knots = hem points / every", len(kn) == math.ceil(hem_n / max(1, S.get("tassel", {}).get("every", 1))), f"{len(kn)} knots, {len(st)} strands")
    td = tempfile.mkdtemp(prefix="m1b_selftest_")
    r = subprocess.run([sys.executable, os.path.join(KIT, "tex.py"), "--preview", "--shawl-only", "--stats", "--out", td], capture_output=True, text=True)
    stats = {}
    for line in r.stdout.splitlines():
        if line.startswith("[tex] stats"):
            stats = json.loads(line.split("stats", 1)[1])
    ok("paisley texture builds", r.returncode == 0 and stats, (r.stderr.strip().splitlines() or [""])[-1][:120])
    if stats:
        g_ = S.get("albedo_gain")
        ok("wool gain is three positive channels", g_ is None or (len(g_) == 3 and all(0 < x <= 3 for x in g_)), str(g_))
        ok("paisley covers the field but leaves wool to see (fill 8–40 %, thread 6–40 %)", 0.08 <= stats["fill_frac"] <= 0.40 and 0.06 <= stats["thread_frac"] <= 0.40,
           f"fill {stats['fill_frac']:.0%} · thread {stats['thread_frac']:.0%}")
    shutil.rmtree(td, ignore_errors=True)
    mins = V["seconds"] * V["fps"] * (45 * 60 / 600) * 2 * (V.get("cycles_samples", 64) / 64) / 60
    print(f"[selftest] info  cost estimate: 5 s shot in Cycles + volume ≈ {mins:.0f} min at 720p on the old GTX 1060; the RTX 5060 is measured in pipeline-reference §3")
    bad = [n for n, c, _ in res_ if not c]
    print(f"[selftest] {'ALL PASS' if not bad else 'FAIL: ' + ', '.join(bad)}  ({len(res_) - len(bad)}/{len(res_)})", flush=True)
    if bad:
        sys.exit(1)


def s_sheet(a):
    if a.dry_run or a.palette_pass:
        blender(a, "sheet"); return
    h0 = begin("sheet", a); blender(a, "sheet")
    if not a.only:
        finish("sheet", a, h0, ["tex"], **build_facts("sheet", a))
    compose_sheet(a)


def compose_sheet(a):
    """Tiles → sheet_portrait.png (phone) + sheet_landscape.png (tablet/desktop) — C13."""
    from PIL import Image, ImageDraw, ImageFont
    tdir = os.path.join(OUT, "sheet", "tiles")
    names = ["front", "side"] + SPEC["expressions"]
    tiles = {n: Image.open(os.path.join(tdir, n + ".png")).convert("RGB") for n in names if os.path.exists(os.path.join(tdir, n + ".png"))}
    if not tiles:
        print("[m1b] no tiles yet"); return
    fd = fonts_dir()
    fnt = lambda s, w="Bold": ImageFont.truetype(next(iter(glob.glob(os.path.join(fd, f"Inter*{w}*.[ot]tf"))), "arial.ttf"), s)
    pal = SPEC["host"]["palette"]
    for layout, cols, tw in (("portrait", 2, 540), ("landscape", 4, 480)):
        th = int(tw * 1.25); lab = 56; top = 150; chips = 90
        rows = -(-len(names) // cols)
        W, Hh = cols * tw, top + rows * (th + lab) + chips + 84
        S = Image.new("RGB", (W, Hh), pal["plate_bottom"]); d = ImageDraw.Draw(S)
        d.text((24, 22), f"{SPEC['host']['name']} — character sheet v{SPEC['version']}", fill="#FFFFFF", font=fnt(46))
        d.text((24, 84), "Front · side · 6 expressions · same model + seed (identity by construction)", fill="#D8CCE0", font=fnt(26, "Regular"))
        for i, n in enumerate(names):
            if n not in tiles:
                continue
            x, y = (i % cols) * tw, top + (i // cols) * (th + lab)
            S.paste(tiles[n].resize((tw, th)), (x, y))
            d.text((x + 16, y + th + 10), n, fill="#FFFFFF", font=fnt(30))
        cy = Hh - chips - 64
        for j, (k, v) in enumerate([(k, v) for k, v in pal.items() if k in ("body", "glow", "shawl", "embroidery", "glasses", "book_cover")]):
            d.rectangle([24 + j * 170, cy, 24 + j * 170 + 48, cy + 48], fill=v, outline="#FFFFFF")
            d.text((80 + j * 170, cy + 8), f"{k}\n{v}", fill="#FFFFFF", font=fnt(16, "Regular"))
        cf = fnt(18, "Regular"); cl = [""]  # v8 (G-A11y): wrap the credit, it ran off the portrait sheet
        for wd in SPEC["credit"].split():
            if d.textlength((cl[-1] + " " + wd).strip(), font=cf) > W - 48:
                cl.append("")
            cl[-1] = (cl[-1] + " " + wd).strip()
        d.text((24, Hh - 18 - 24 * len(cl)), "\n".join(cl), fill="#B9AEC2", font=cf, spacing=5)
        S.save(os.path.join(OUT, "sheet", f"sheet_{layout}.png"))
    print("[m1b] sheet → out\\sheet\\sheet_portrait.png + sheet_landscape.png")


MAIN_REGIONS = ("body", "shawl")  # ΔE ≥ 15 vs on-screen tokens (D-046 main colours); props are logged, not gated
HOST_REGIONS = ("body", "hand")  # figure/ground gate (G-A11y, D-051); v7b: hands/arms are their own probe region but still gated (G-Eng #1)
SAME_SKIN = {"body", "hand"}      # body↔hand is one pearl surface: not a contact
SEP_RATIO, SEP_SHARE = 3.0, 0.90  # EDIT: WCAG 1.4.11 non-text contrast ≥ 3:1 on ≥ 90 % of the body's edge samples
SEP_RING = 2  # EDIT: v7b (D-058) skip body edge samples within SEP_RING probe steps of another host part (shawl, fringe, book,
#               pages, hands/arms, face props) or of the frame border — those are contact/cut pixels, not figure vs ground


def hexc(c):
    return "#%02X%02X%02X" % tuple(int(x) for x in c[:3])


def contrast(c1, c2):
    a, b = sorted((lum(c1), lum(c2)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def probe_sets(a):
    """(tag, png, probe json) for the sheet front tile(s) and each shot camera's probe frame."""
    out = []
    for tag in ("front", "front_std"):
        png, pj = os.path.join(OUT, "sheet", "tiles", tag + ".png"), os.path.join(OUT, "sheet", f"probe_{tag}.json")
        if os.path.exists(png) and os.path.exists(pj):
            out.append((tag, png, pj))
    for pj in sorted(glob.glob(os.path.join(OUT, "shot", "probe_shot_*.json"))):
        pr = jload(pj); png = os.path.join(OUT, "frames", pr.get("res", "ship"), "f_%04d.png" % pr["frame"])
        if pr.get("res") != res(a) + ("_rm" if a.reduced_motion else ""):
            continue  # v8 (G-Eng): probes of another size or of the reduced-motion variant never score this one → "not measured" = FAIL
        if os.path.exists(png):
            out.append((os.path.basename(pj)[6:-5], png, pj))
    return out


def separation(im, pr, de, regions=HOST_REGIONS):
    """Host edge vs the real plate behind it: for every body sample with a plate neighbour, take the body pixel one step in,
    the edge pixel and the plate pixel one step out; score = best of (inner vs plate, edge vs plate) — so a dark outline
    counts on a light plate and a light body counts on a dark one. ΔE00 = worst of normal/deut/prot/trit."""
    st = pr["step"]; reg = {(x, y): r for r, pts in pr["pts"].items() for x, y in pts}
    W, Hh = im.size; rat, des, pts, skip = [], [], [], []; drop = {"contact": 0, "frame": 0}
    for r in regions:
        same = SAME_SKIN if r in SAME_SKIN else {r}
        for x, y in pr["pts"].get(r, []):
            for dx, dy in ((st, 0), (-st, 0), (0, st), (0, -st)):
                ox, oy = x + 2 * dx, y + 2 * dy  # plate 2 steps out: past the anti-aliased edge, inside any halo the viewer sees
                if reg.get((x + dx, y + dy)) == "plate" and reg.get((ox, oy)) == "plate" and reg.get((x - dx, y - dy)) in same \
                        and 0 <= ox < W and 0 <= oy < Hh:
                    m = SEP_RING * st  # v7b (D-058): frame-cut pixels are not an edge the viewer reads
                    if min(x, y, ox, oy) < m or max(x, ox) >= W - m or max(y, oy) >= Hh - m:
                        drop["frame"] += 1; skip.append((x, y)); continue
                    if any(reg.get((x + i * st, y + j * st), "host") not in same | {"plate"}
                           for i in range(-SEP_RING, SEP_RING + 1) for j in range(-SEP_RING, SEP_RING + 1)):
                        drop["contact"] += 1; skip.append((x, y)); continue  # touches shawl/book/hand/face part (unlabelled host parts = None → "host")
                    e, i, p = im.getpixel((x, y)), im.getpixel((x - dx, y - dy)), im.getpixel((ox, oy))
                    rat.append(max(contrast(i, p), contrast(e, p))); pts.append((x, y, rat[-1]))
                    des.append(max(min(de.de00(de.sim(hexc(i), v), de.sim(hexc(p), v)) for v in ("norm", "deut", "prot", "trit")),
                                   min(de.de00(de.sim(hexc(e), v), de.sim(hexc(p), v)) for v in ("norm", "deut", "prot", "trit"))))
    if not rat:
        return None
    rat.sort(); des.sort(); k = len(rat) // 10
    share = sum(1 for x in rat if x >= SEP_RATIO) / len(rat)
    return {"n": len(rat), "p10_ratio": round(rat[k], 2), "median_ratio": round(rat[len(rat) // 2], 2), "min_ratio": round(rat[0], 2), "share_ok": round(share, 3),
            "p10_de": round(des[k], 1), "ok": share >= SEP_SHARE, "dropped": drop, "_pts": pts, "_skip": skip}


def sep_overlay(im, sep, path):
    """v7 (D-052) debug board: every edge sample the gate scored — green ≥ 3:1, red < 3:1 — so G-A11y/G-Art see WHERE it fails."""
    from PIL import ImageDraw
    ov = im.copy(); d = ImageDraw.Draw(ov)
    for x, y in sep.get("_skip", []):  # v7b: skipped contact/frame samples in grey, so reviewers see what the gate ignored (G-Eng #7)
        d.rectangle([x - 2, y - 2, x + 2, y + 2], fill=(150, 150, 150))
    for x, y, r in sep.get("_pts", []):
        d.rectangle([x - 2, y - 2, x + 2, y + 2], fill=(0, 230, 0) if r >= SEP_RATIO else (255, 0, 0))
    ov.save(path)


def embroidery(im, pr, de, onscreen):
    """Embroidery is a texture on the shawl, not an object: take shawl-mask pixels ≥ 25 L* brighter than the shawl median."""
    pts = pr["pts"].get("shawl", [])
    if len(pts) < 20:
        return None
    px = [im.getpixel((x, y))[:3] for x, y in pts]
    L = [de.lab(de.s2l(hexc(c)))[0] for c in px]; Lm = sorted(L)[len(L) // 2]
    th = [c for c, l in zip(px, L) if l >= Lm + 25]  # EDIT: thread = ≥ 25 L* over the wool
    if len(th) < 3:
        return {"n": len(th), "note": "too few thread pixels at this resolution"}
    import statistics
    med = hexc([statistics.median(c[i] for c in th) for i in range(3)])
    d, k, v = de.check(med, onscreen or None)
    d2, k2, v2 = de.check(med, ["endo"])
    return {"n": len(th), "median": med, "worst_de": round(d, 1), "vs": k, "vision": v, "vs_endo": round(d2, 1), "endo_vision": v2,
            "ok": d2 >= 15}


def s_palette(a):
    """Rendered-pixel colour checks (D-051): (1) host body vs the real plate behind it (gate, G-A11y); (2) host colours vs the
    germ-layer tokens — gated only for tokens on screen in the shot (owner, 21 Nov), else info; (3) embroidery thread vs endoderm;
    (4) swatches ≥ 15 (gate)."""
    import statistics
    from PIL import Image
    sys.path.insert(0, KIT); import de
    res_ = {"separation": {}}
    onscreen = SPEC.get("tokens_on_screen", [])  # EDIT: e.g. ["endo", "hypo"] when a shot shows germ layers; [] = host-only → info
    for tag, png, pj in probe_sets(a):
        im = Image.open(png).convert("RGB"); pr = jload(pj); step = pr["step"]
        reg_of = {(x, y): r for r, pts in pr["pts"].items() for x, y in pts}
        out = {}
        for r, pts in pr["pts"].items():
            if r == "plate":
                continue
            core = [(x, y) for x, y in pts if all(reg_of.get((x + dx, y + dy)) == r for dx, dy in ((step, 0), (-step, 0), (0, step), (0, -step)))]
            if len(core) < 5:
                continue
            px = [im.getpixel((x, y)) for x, y in core]
            med = hexc([statistics.median(c[i] for c in px) for i in range(3)])
            srt = sorted(px, key=lambda c: sum(c)); lo, hi = hexc(srt[len(px) // 10]), hexc(srt[len(px) * 9 // 10])
            w = min((de.check(h, onscreen or None) for h in (med, lo, hi)), key=lambda t: t[0])
            gate = bool(onscreen) and r in MAIN_REGIONS
            out[r] = {"median": med, "p10": lo, "p90": hi, "n": len(core), "worst_de": round(w[0], 1), "vs": w[1], "vision": w[2],
                      "gate": gate, "ok": (w[0] >= 15) if gate else None}
        emb = embroidery(im, pr, de, onscreen)
        if emb:
            out["embroidery"] = dict(emb, gate=False, worst_de=emb.get("worst_de"), vs=emb.get("vs"), vision=emb.get("vision"),
                                     median=emb.get("median"), ok=emb.get("ok"))
        res_[tag + f" ({pr['view']})"] = out
        sep = separation(im, pr, de)
        if sep:
            if not a.dry_run:  # EDIT: out\review\sep_<tag>.png — red = failing edge samples (local only)
                rv = os.path.join(OUT, "review"); os.makedirs(rv, exist_ok=True); sep_overlay(im, sep, os.path.join(rv, f"sep_{tag}.png"))
            sep.pop("_pts", None); sep.pop("_skip", None); res_["separation"][tag] = sep
        sh_ = separation(im, pr, de, ("shawl",))  # G-A11y R5: shawl edge reported, not gated (costume, not the identity cue)
        if sh_:
            sh_.pop("_pts", None); sh_.pop("_skip", None)
            res_.setdefault("separation_shawl_info", {})[tag] = dict(sh_, ok=None)
    sw = {k: de.check(v) for k, v in SPEC["host"]["palette"].items() if k in ("body", "shawl", "shawl_dark", "embroidery", "book_cover")}
    res_["swatches"] = {k: [round(v[0], 1), v[1], v[2]] for k, v in sw.items()}
    sw_ok = all(sw[k][0] >= 15 for k in ("body", "shawl") if k in sw)
    px_ok = all(v["ok"] for t, rr in res_.items() if t.startswith(("front", "shot")) and isinstance(rr, dict)
                for v in rr.values() if isinstance(v, dict) and v.get("gate"))
    want = ["front"] + [f"shot_{s['id']}_{t}" for s in SPEC["video"]["shots"] for t in ("start", "mid", "end")]  # G-A11y R5: all, or no pass
    missing = [w for w in want if w not in res_["separation"]]
    res_["separation_missing"] = missing
    sep_ok = not missing and all(x["ok"] for x in res_["separation"].values())
    res_["tokens_on_screen"] = onscreen
    res_["pass"] = sw_ok and px_ok and sep_ok
    res_["parts"] = {"swatches": sw_ok, "tokens_px": px_ok, "host_vs_plate": sep_ok}
    if not a.dry_run:
        jsave(os.path.join(OUT, "palette_rendered.json"), res_)
        finish("palette", a, render_hash(), ["sheet", "shot"])
    print("[m1b] palette:", json.dumps(res_, ensure_ascii=False))


def s_compare(a):
    """Side-by-side boards for G-Art: our front/side tiles vs the turnaround ref; shot frames vs the armchair hero ref.
    Writes out/review/compare_*.png (local only; refs are AI images and never leave the laptop/Drive)."""
    from PIL import Image, ImageDraw
    refd = os.path.join(studio_home(), "handoff", "m1b-host", "canva-refs")  # EDIT: where the refs live
    turn, arm = os.path.join(refd, "nani-ref-turnaround.png"), os.path.join(refd, "nani-ref-armchair.png")
    rv = os.path.join(OUT, "review"); os.makedirs(rv, exist_ok=True)
    tiles = os.path.join(OUT, "sheet", "tiles")

    def board(items, name, h=900):
        ims = [(lab, Image.open(p).convert("RGB")) for lab, p in items if p and os.path.exists(p)]
        if len(ims) < 2:
            print("[m1b] compare: missing images for", name); return
        ims = [(lab, im.resize((int(im.width * h / im.height), h))) for lab, im in ims]
        W = sum(im.width for _, im in ims) + 20 * (len(ims) + 1)
        B = Image.new("RGB", (W, h + 70), "#101010"); d = ImageDraw.Draw(B); x = 20
        for lab, im in ims:
            B.paste(im, (x, 50)); d.text((x, 15), lab, fill="#FFFFFF"); x += im.width + 20
        B.save(os.path.join(rv, name)); print("[m1b] compare →", os.path.relpath(os.path.join(rv, name), KIT))
    if os.path.exists(turn):
        T = Image.open(turn).convert("RGB"); w2 = T.width // 2
        T.crop((0, 0, w2, T.height)).save(os.path.join(rv, "_ref_front.png")); T.crop((w2, 0, T.width, T.height)).save(os.path.join(rv, "_ref_side.png"))
    board([("REF front", os.path.join(rv, "_ref_front.png")), ("ours front", os.path.join(tiles, "front.png")),
           ("REF side", os.path.join(rv, "_ref_side.png")), ("ours side", os.path.join(tiles, "side.png"))], "compare_sheet.png")
    fr = sorted(glob.glob(os.path.join(OUT, "frames", res(a), "f_*.png")))
    pick = [fr[int(len(fr) * k)] for k in (0.35, 0.8)] if fr else []
    board([("REF hero", arm)] + [(f"ours {os.path.basename(p)}", p) for p in pick], "compare_shot.png")
    board([("ours " + e, os.path.join(tiles, e + ".png")) for e in SPEC["expressions"]], "compare_expressions.png", h=600)
    if getattr(a, "onion", False):
        for v_ in ("front", "side"):
            onion(os.path.join(rv, f"_ref_{v_}.png"), os.path.join(tiles, v_ + ".png"), os.path.join(rv, f"onion_{v_}.png"))


def silhouette_box(im, bg_tol=28):
    """Bounding box of the figure: pixels that differ from the plate (sampled at the top corners) by more than bg_tol."""
    import numpy as np
    A = np.asarray(im.convert("RGB")).astype(int); h, w, _ = A.shape
    bg = np.median(np.concatenate([A[:h // 10, :w // 10].reshape(-1, 3), A[:h // 10, -w // 10:].reshape(-1, 3)]), axis=0)
    m = np.abs(A - bg).sum(axis=2) > bg_tol * 3
    m[int(h * 0.80):] = False  # EDIT: ignore the floor band (shadows, contact glow)
    ys, xs = np.nonzero(m)
    if len(xs) < 50:
        return (0, 0, w, h)
    return (int(np.percentile(xs, 1)), int(np.percentile(ys, 1)), int(np.percentile(xs, 99)), int(np.percentile(ys, 99)))


def onion(ref_p, ours_p, out_p):
    """G-Art R1 `--onion`: our tile scaled so its silhouette box matches the ref's, laid at 50 % over the ref, plus a
    red (ref) / cyan (ours) edge overlay. Shows proportion drift (egg height/width, shawl line, book height) at a glance."""
    from PIL import Image, ImageChops, ImageFilter, ImageDraw
    if not (os.path.exists(ref_p) and os.path.exists(ours_p)):
        print("[m1b] onion: missing", ref_p if not os.path.exists(ref_p) else ours_p); return
    R = Image.open(ref_p).convert("RGB"); O = Image.open(ours_p).convert("RGB")
    rb, ob = silhouette_box(R), silhouette_box(O)
    sx = (rb[2] - rb[0]) / max(1, ob[2] - ob[0]); sy = (rb[3] - rb[1]) / max(1, ob[3] - ob[1]); s = (sx + sy) / 2  # uniform: keep our proportions
    O2 = O.resize((int(O.width * s), int(O.height * s)))
    canvas = Image.new("RGB", R.size, (0, 0, 0))
    ox = int(rb[0] - ob[0] * s + ((rb[2] - rb[0]) - (ob[2] - ob[0]) * s) / 2); oy = int(rb[3] - ob[3] * s)  # align centres x, feet y
    canvas.paste(O2, (ox, oy))
    blend = Image.blend(R, canvas, 0.5)
    ed = lambda im: im.convert("L").filter(ImageFilter.GaussianBlur(3)).filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 12 else 0)
    er, eo = ed(R), ed(canvas)  # blurred first: silhouette + big shapes, not wool texture
    edges = Image.merge("RGB", (er, eo, eo))
    edges_on = Image.composite(edges, blend, ImageChops.lighter(er, eo))
    W = R.width
    B = Image.new("RGB", (W * 2 + 30, R.height + 60), "#101010"); d = ImageDraw.Draw(B)
    B.paste(blend, (10, 50)); B.paste(edges_on, (W + 20, 50))
    d.text((10, 15), f"onion 50 %: ref + ours (scale {s:.2f}; box ratio ref {(rb[3]-rb[1])/max(1,rb[2]-rb[0]):.2f} · ours {(ob[3]-ob[1])/max(1,ob[2]-ob[0]):.2f} h/w)", fill="#FFFFFF")
    d.text((W + 20, 15), "edges: red = ref · cyan = ours", fill="#FFFFFF")
    B.save(out_p); print("[m1b] onion →", os.path.relpath(out_p, KIT))


def s_shot(a):
    if not os.path.exists(os.path.join(OUT, "audio", "visemes.json")):
        sys.exit("[m1b] run `python m1b.py tts` first")
    if a.dry_run or a.frames:
        blender(a, "shot"); return
    h0 = begin("shot", a); fd = os.path.join(OUT, "frames", res(a) + ("_rm" if a.reduced_motion else ""))
    if not a.only:  # v8 (G-Eng): start from an empty folder, so a crash can never leave an older version's frames to be encoded
        for f in glob.glob(os.path.join(fd, "f_*.png")) + ([] if a.reduced_motion else glob.glob(os.path.join(OUT, "shot", "probe_shot_*.json"))):
            os.remove(f)
    sp_ = os.path.join(OUT, f"render_stats_{res(a)}.json"); keep = open(sp_, "rb").read() if a.reduced_motion and os.path.exists(sp_) else None
    blender(a, "shot")
    if a.reduced_motion:  # blender_host writes one stats file per size → move it aside, put the normal one back
        os.replace(sp_, sp_.replace(".json", "_rm.json"))
        if keep:
            open(sp_, "wb").write(keep)
    if not a.only:
        finish("shot", a, h0, ["tex"], frames=good_frames(fd, SPEC["video"][res(a)]), **build_facts("shot", a))


def s_captions(a):
    h0 = None if a.dry_run else begin("captions", a)
    sh([sys.executable, os.path.join(KIT, "captions.py"), "--res", res(a), "--fonts", fonts_dir()] + (["--debug"] if a.debug else []) + (["--dry-run"] if a.dry_run else [])
       + (["--reduced-motion"] if a.reduced_motion else []), check=True)
    if not a.dry_run:
        finish("captions", a, h0, text=TEXT0)


def ff_path(p):  # libass filter paths on Windows: forward slashes, escaped drive colon
    return p.replace("\\", "/").replace(":", "\\:")


def s_encode(a):
    """Frames + loudness-prepped line → one mp4 per caption track + clean. Audio: loud.py two-pass loudnorm (H6, D-051):
    −14 LUFS ±0.5, true peak ≤ −1.5 dBTP measured on every encoded file; an AAC overshoot lowers the limiter and redoes (≤ 3 rounds)."""
    sys.path.insert(0, KIT); import loud
    r = res(a); E = SPEC["encode"]; A = SPEC["audio"]; h0 = None if a.dry_run or a.safe else begin("encode", a)
    wav = os.path.join(OUT, "audio", "line.wav"); norm = os.path.join(OUT, "audio", "line_norm.wav")
    rm = "_rm" if a.reduced_motion else ""
    v = os.path.join(OUT, "video"); os.makedirs(v, exist_ok=True)
    tag = clip_tag(a)
    fr = os.path.join(OUT, "frames", r + rm, "f_%04d.png")
    W, Hh = SPEC["video"][r]; S = SPEC["safe"]
    safe = (f",drawbox=x=0:y=0:w={W}:h={int(Hh*S['top_pct']/100)}:color=red@0.25:t=fill"
            f",drawbox=x=0:y={int(Hh*(1-S['bottom_pct']/100))}:w={W}:h={int(Hh*S['bottom_pct']/100)}:color=red@0.25:t=fill"
            f",drawbox=x={int(W*(1-S['right_pct']/100))}:y=0:w={int(W*S['right_pct']/100)}:h={Hh}:color=red@0.25:t=fill") if a.safe else ""
    venc = ["-c:v", "h264_nvenc", "-preset", "p5", "-cq", "23"] if a.nvenc else ["-c:v", E["codec"], "-preset", E["preset"], "-crf", str(E["crf"])]
    jobs = [(f"cap-{tr}", f"ass='{ff_path(os.path.join(OUT, 'captions', f'captions_{tr}_{r}{rm}.ass'))}':fontsdir='{ff_path(fonts_dir())}'" + safe)
            for tr in SPEC["captions"]["tracks"]] + [("clean", "null" + safe)]
    margin = A.get("limiter_margin_db", 1.0)  # EDIT: limiter ceiling = TP − margin (AAC overshoot room)
    for rnd in range(3):
        lg = {} if a.dry_run else loud.prep(wav, norm, A["lufs"], A["tp"], margin, a.debug)
        res_ = {}
        for kind, vf in jobs:
            outp = os.path.join(v, f"{tag}_{kind}{'_safe' if a.safe else ''}.mp4")
            sh(["ffmpeg", "-y", "-hide_banner", "-loglevel", "warning", "-framerate", str(SPEC["video"]["fps"]), "-i", fr, "-i", norm,
                "-ar", "48000", "-c:a", "aac", "-b:a", "128k", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-shortest",
                "-vf", vf] + venc + [outp], dry=a.dry_run, check=True)
            if not a.dry_run:
                res_[os.path.basename(outp)] = loud.verdict(loud.measure(outp, A["lufs"], A["tp"]), A["lufs"], A["tp"])
        if a.dry_run:
            return
        worst_tp = max(x["TP"] for x in res_.values())
        if all(x["ok"] for x in res_.values()) or rnd == 2:
            break
        margin += max(0.3, worst_tp - A["tp"] + 0.2)
        print(f"[m1b] loudness miss (worst TP {worst_tp}) → limiter margin {margin:.1f} dB, re-encode", flush=True)
    linear = (lg or {}).get("normalization_type") == "linear"  # G-A11y R5: dynamic mode = pumping → fail
    ok = all(x["ok"] for x in res_.values()) and linear
    jsave(os.path.join(OUT, "loudness_safe.json" if a.safe else "loudness.json"), {"tag": tag, "target": {"I": A["lufs"], "TP": A["tp"]}, "prep": lg, "linear": linear,
                                               "limiter_margin_db": margin, "rounds": rnd + 1, "files": res_, "pass": ok})
    if not ok:
        print(f"[m1b] LOUDNESS FAIL after {rnd + 1} round(s) (linear={linear}) — see out\\loudness.json", flush=True)
    print("[m1b] loudness:", json.dumps(res_), flush=True)
    if not a.safe:
        finish("encode", a, h0, ["shot", "captions"], text=TEXT0, clips=sorted(res_))


def clip_tag(a):
    return f"{SPEC['shot_id']}_v{SPEC['version']}_{SPEC['video'][res(a)][0]}p{'_rm' if a.reduced_motion else ''}"


def sha_files(paths):
    h = hashlib.sha256()
    for p in paths:
        h.update(open(os.path.join(KIT, p), "rb").read())
    return h.hexdigest()[:16]


def lum(c):
    c = [x / 255 for x in c]; c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def qa(man, vids=None):
    """Ship gates the kit can check itself: grade ran; caption scrim contrast on RENDERED frames (G-A11y R2)."""
    from PIL import Image
    out = {"grade_ok": (man.get("render") or {}).get("grade", "on") == "on"}
    C = SPEC["captions"]; clean = [v for v in (vids or []) if v.endswith("_clean.mp4")]
    if clean:
        worst = 0.0  # v7c (G-Eng): was 1.0, which made the check a constant (always the white-background worst case)
        for t in (0.5, 1.5, 2.5, 3.5, 4.5):  # brightest pixel in the caption band, under the scrim
            png = os.path.join(OUT, "qa_frame.png")
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(t), "-i", clean[0], "-frames:v", "1", png], check=True)
            im = Image.open(png).convert("RGB"); W, Hh = im.size
            box = im.crop((int(W * 0.15), int(Hh * (C["band_top_pct"] - 6) / 100), int(W * 0.85), int(Hh * C.get("box_bottom_pct", C["band_bottom_pct"]) / 100)))  # v7c: +6 % above for a 2nd line
            worst = max(worst, max(lum(p) for p in (box.get_flattened_data() if hasattr(box, "get_flattened_data") else box.getdata())))
        s = int(C["outline"][1:3], 16) / 255  # scrim colour ≈ dark; composite: alpha·scrim + (1−alpha)·bg
        bgL = C["scrim_alpha"] * lum(tuple(int(C["outline"][i:i + 2], 16) for i in (1, 3, 5))) + (1 - C["scrim_alpha"]) * worst
        cr = lambda fg: (lum(tuple(int(fg[i:i + 2], 16) for i in (1, 3, 5))) + 0.05) / (bgL + 0.05)
        out.update({"caption_bg_worst_L": round(bgL, 3), "contrast_text": round(cr(C["text"]), 1), "contrast_key": round(cr(C["key"]), 1)})
        out["contrast_ok"] = out["contrast_text"] >= 4.5 and out["contrast_key"] >= 4.5
    out["pass"] = out["grade_ok"] and out.get("contrast_ok", False)
    print("[m1b] QA:", out)
    return out


def s_report(a):
    """One manifest per clip (H7, D-051) + RESULTS.md. for_drive\\ is emptied and refilled with THIS version only:
    the clips, one <clip>.manifest.json each, the sheets, the VTTs and RESULTS.md. Upload the files inside for_drive\\, not the folder."""
    t = jload(TIMES, {}); w = jload(os.path.join(OUT, "audio", "words.json"), {}); L = jload(os.path.join(OUT, "loudness.json"), {})
    rs = {k: jload(os.path.join(OUT, f"render_stats_{k}{'_rm' if a.reduced_motion else ''}.json")) for k in ("ship", "preview", "design")}
    tag = clip_tag(a)
    vids = [v for v in (os.path.join(OUT, "video", c) for c in get_stamp("encode", a).get("clips", [])) if os.path.exists(v)]  # exactly what the last encode wrote
    pal = jload(os.path.join(OUT, "palette_rendered.json"))
    base = {"shot_id": SPEC["shot_id"], "version": SPEC["version"], "made": datetime.now().isoformat(timespec="minutes"),
            "scene_hash": sha_files(["host.json", "blender_host.py", "tex.py", "tassel.py", "lipsync.py", "captions.py", "loud.py"]),
            "host": SPEC["host"]["id"], "seed": SPEC["host"]["seed"], "voice": w.get("info"), "line_s": w.get("line_s"), "wpm": w.get("wpm"),
            "render": rs.get(res(a)), "gpu": cap(["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader"]),
            "ffmpeg": cap(["ffmpeg", "-version"]).splitlines()[0] if shutil.which("ffmpeg") else "n/a",
            "encode": SPEC["encode"], "timings_s": t, "palette": pal,
            "credit": SPEC["credit"], "ai_in_shot": False, "ai_in_reference": "Canva AI concept images (look only)"}
    base["qa"] = qa(base, vids)
    base["qa"]["loudness_ok"] = bool(L.get("pass")) and L.get("tag") == tag
    base["qa"]["palette_ok"] = bool(pal and pal.get("pass"))
    probs = chain_check(a) + [f"clip missing or empty: {c}" for c in get_stamp("encode", a).get("clips", [])
                              if not os.path.exists(os.path.join(OUT, "video", c)) or os.path.getsize(os.path.join(OUT, "video", c)) < 10000]
    base["qa"]["render_ok"] = not probs; base["qa"]["problems"] = probs
    base["qa"]["pass"] = all(base["qa"][k] for k in ("pass", "loudness_ok", "palette_ok", "render_ok"))
    fd = os.path.join(OUT, "for_drive")
    if os.path.isdir(fd):
        shutil.rmtree(fd)  # copies only — the originals stay in out\\video and are never overwritten (H7: bump the version)
    os.makedirs(fd)
    mans = {}
    for v in vids:
        b = os.path.basename(v); kind = b[len(tag) + 1:-4]
        h = hashlib.sha256(open(v, "rb").read()).hexdigest()[:16]
        m = dict(base, clip=b, kind=kind, captions={"clean": None}.get(kind, kind.replace("cap-", "")), sha256_16=h,
                 mb=round(os.path.getsize(v) / 1e6, 2), loudness=(L.get("files") or {}).get(b), loudness_prep=L.get("prep"))
        mp = os.path.join(fd, b[:-4] + ".manifest.json"); jsave(mp, m); mans[b] = m
        shutil.copy2(v, fd)
    for p in glob.glob(os.path.join(OUT, "sheet", "sheet_*.png")) + glob.glob(os.path.join(OUT, "captions", "captions_*.vtt")):
        shutil.copy2(p, fd)
    Ln = SPEC["line"]  # H5: plain transcript beside the captions
    open(os.path.join(fd, f"{tag}_transcript.txt"), "w", encoding="utf-8").write(
        f"{SPEC['shot_id']} v{SPEC['version']} — {SPEC['host']['name']} (host)\nEN (spoken): {Ln['en']}\nHI (caption only; audio is English): {Ln['hi']}\n")
    jsave(os.path.join(OUT, "manifest.json"), dict(base, clips=list(mans)))  # run summary, local only
    lines = ["# M1b results — paste into the chat", "", f"- Made {base['made']} · {tag} · scene {base['scene_hash']} · {base['gpu']}",
             f"- Line {base['line_s']} s · {base['wpm']} wpm · timings {(base['voice'] or {}).get('timings')}",
             f"- QA: {'PASS' if base['qa']['pass'] else 'FAIL'} · {base['qa']}"]
    for b, x in (L.get("files") or {}).items():
        lines.append(f"- Loudness {b}: I {x['I']} LUFS · TP {x['TP']} dBTP {'OK' if x['ok'] else 'FAIL'} (target −14 ±0.5 / ≤ −1.5)")
    if pal:
        for tg, rr in pal.items():
            if tg.startswith(("front", "shot")) and isinstance(rr, dict):
                lines.append(f"- ΔE tokens {tg}{'' if pal.get('tokens_on_screen') else ' (info: no tokens on screen, D-051)'}: " + " · ".join(f"{r} {x['median']} {x['worst_de']} ({x['vs']},{x['vision']}){' OK' if x['ok'] else ((' LOW' if x.get('gate') else ' low (info)') if x['ok'] is False else '')}" for r, x in rr.items()))
        for tg, sep in (pal.get("separation") or {}).items():
            lines.append(f"- Host vs plate {tg}: edge contrast p10 {sep['p10_ratio']}:1 · ΔE p10 {sep['p10_de']} · {round(100 * sep['share_ok'])} % ≥ 3:1 · {'OK' if sep['ok'] else 'FAIL'} (≥ 3:1 on 90 % of the edge; skipped {sep.get('dropped')})")
        if pal.get("separation_missing"):
            lines.append(f"- Host vs plate NOT MEASURED for {pal['separation_missing']} → gate FAIL (run sheet + shot first)")
        for tg, sep in (pal.get("separation_shawl_info") or {}).items():
            lines.append(f"- Shawl vs plate {tg} (info): median {sep['median_ratio']}:1 · p10 {sep['p10_ratio']}:1 · {round(100 * sep['share_ok'])} % ≥ 3:1")
        lines.append(f"- Palette gate (swatches ≥ 15 · host/plate edge ≥ 3:1 · tokens on screen {pal.get('tokens_on_screen') or 'none'}): {pal.get('pass')}")
    for m_ in ("sheet", "shot"):
        bl = jload(os.path.join(OUT, f"build_log_{m_}.json"))
        if bl:
            lines.append(f"- build {m_}: shawl {bl.get('shawl')} · failed parts {bl.get('failed') or 'none'} · {bl.get('seconds')} s")
            lines += [f"  - note: {n}" for n in bl.get("notes", [])]
        for k, v in ((bl or {}).get("frame_box") or {}).items():
            lines.append(f"- Frame box shot {k} (shawl + fringe, −1…1 = frame edges, worst over the shot): x {v[0]} … {v[1]} · {'OK' if v[0] >= -1 and v[1] <= 1 else 'CUT BY THE FRAME'}")
    sfx = "_preview"; lines += [f"- {k}: {v} s" for k, v in t.items() if k.endswith(sfx) == a.preview]  # this size only
    lines += [f"- {b}: {m['mb']} MB · sha {m['sha256_16']}" for b, m in mans.items()]
    open(os.path.join(OUT, "RESULTS.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    if not base["qa"]["pass"]:
        shutil.rmtree(fd)
        sys.exit("[m1b] QA FAIL → nothing to upload (out\\for_drive\\ removed). See the QA line above and out\\RESULTS.md")
    shutil.copy2(os.path.join(OUT, "RESULTS.md"), fd)
    print("[m1b] upload the FILES inside out\\for_drive\\ (not the folder) to Drive › renders › bakeoff › host")


# ---------------- HSF: S1E01 host shots ----------------
def ep_hash(job_p):
    """The render hash of an episode shot: kit code + look (render_hash) + this job (camera, length, book, key, visemes)."""
    h = hashlib.sha256(render_hash().encode())
    for f in (job_p, os.path.join(os.path.dirname(job_p), "visemes.json")):
        h.update(open(f, "rb").read())
    return h.hexdigest()[:16]


def ep_composite(job, clip_in, outp, a):
    """SS1: the inset over the 3D shot's clip (any 9:16 rung), from job.from_s to the end, with a thin border + a short fade.
    Box + border + fade: host.json episode.inset (EDIT there). Audio = the shot's line track (review only; R1b's mix carries the real audio)."""
    I = job["inset"]; W, Hh = (int(x) for x in cap(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                                                    "-of", "csv=p=0:s=x", clip_in]).split("x"))
    iw0, ih0 = SPEC["episode"]["sizes"]["inset"]["design"]
    w = int(W * I["width_pct"] / 100) // 2 * 2; ih = int(w * ih0 / iw0) // 2 * 2; b = max(1, round(I.get("border_px_1080", 4) * W / 1080))
    x, y = int(W * (1 - I["right_pct"] / 100)) - w, int(Hh * I["bottom_pct"] / 100) - ih
    fr = os.path.join(job["dir"], "frames", res(a), "f_%04d.png")
    k = max(1, round(I.get("stroke_px_1080", 2) * W / 1080))  # G-A11y r1: dark outer stroke so the cream border holds ≥ 3:1 on the pale disc
    vf = (f"[1:v]scale={w - 2 * b - 2 * k}:{ih - 2 * b - 2 * k},pad={w - 2 * k}:{ih - 2 * k}:{b}:{b}:color={I.get('border', '#F4E9DC')},"
          f"pad={w}:{ih}:{k}:{k}:color={I.get('stroke', '#1F1A24')},format=rgba,"
          f"fade=in:st=0:d={I.get('fade_s', 0.2)}:alpha=1,setpts=PTS+{job['from_s']}/TB[ins];[0:v]fps={job['fps']}[base];[base][ins]overlay={x}:{y}:eof_action=pass,format=yuv420p[v]")
    sh(["ffmpeg", "-y", "-hide_banner", "-loglevel", "warning", "-i", clip_in, "-framerate", str(job["fps"]), "-start_number", str(job["render_from"]),
        "-i", fr, "-i", os.path.join(job["dir"], "line.wav"), "-filter_complex", vf, "-map", "[v]", "-map", "2:a", "-c:v", "libx264", "-crf", "18",
        "-preset", "veryfast", "-c:a", "aac", "-b:a", "128k", "-shortest", outp], dry=a.dry_run, check=True)
    return {"box_px": [x, y, x + w, y + ih], "frame": [W, Hh], "border_px": b}


def ep_separation(job, r):
    """The kit's host-vs-plate gate (separation(), same thresholds) on an episode shot's probe frames; red/green boards → <job>/review/."""
    from PIL import Image
    sys.path.insert(0, KIT); import de
    out = {}
    for pj in sorted(glob.glob(os.path.join(job["dir"], "shot", "probe_shot_*.json"))):
        pr = jload(pj); png = os.path.join(job["dir"], "frames", r, "f_%04d.png" % pr["frame"])
        if pr.get("res") != r or not os.path.exists(png):
            continue
        im = Image.open(png).convert("RGB"); sep = separation(im, pr, de); tag = os.path.basename(pj)[len("probe_shot_"):-len(".json")]
        if sep:
            rv = os.path.join(job["dir"], "review"); os.makedirs(rv, exist_ok=True); sep_overlay(im, sep, os.path.join(rv, f"sep_{tag}_{r}.png"))
            sep.pop("_pts", None); sep.pop("_skip", None); out[tag] = sep
    return out


def sep_cell(x):
    return " · ".join(f"{t} {v['share_ok']:.0%}" for t, v in (x.get("separation") or {}).items()) or "—"


def ep_use(x):
    """RESULTS 'Use' column: only a real voice, simulated shawl, this kit version is a final (G-Eng r1)."""
    why = (["SCRATCH voice"] if x.get("scratch", True) else []) + (["no sim"] if x.get("no_sim") else []) + \
          (["older kit"] if (x.get("meta") or {}).get("settings", {}).get("kit_hash") != x.get("kit_now") else [])
    return "look-dev: " + ", ".join(why) if why else "final"


def s_ep(a):
    """HSF: every planned host shot (host.json episode; --only / --cut / --cam pick): plan (episode.py) → Blender --job → checks →
    clip (video only, for R1b's assembly) + review mp4 (with the shot's voice) → shots-log record. --frames N,M = stills only.
    SS1: --over <its 3D clip> also writes the composite. Stamps: a per-shot ep-result.json (the M1b t1b chain is not used here)."""
    if a.reduced_motion:  # HSF G-Eng r2: the _rm variant writes frames/probes the ep checks never read → refuse, not a false FAIL
        sys.exit("ep: --reduced-motion is not supported for episode host shots (the reduced-motion version is R1b's, tools/episode)")
    sys.path.insert(0, KIT); import episode as EPm
    repo, SHm = EPm.resolve(a); SPEC["episode"] = EPm.EPS      # S1E01's own block, or episodes/<EP>.json over it (EPT)
    jobs = list(EPm.jobs_wanted(a.only, a.cut, a.cam))
    if not jobs:
        sys.exit("[m1b] ep: no shot matches --only / --cut / --cam (host.json episode.shots)")
    rows = []
    for sid, cut, cam in jobs:
        job = EPm.plan(sid, cut, cam, a, SHm, repo)
        jp = os.path.join(job["dir"], "job.json"); r = res(a)
        if a.dry_run:
            blender(a, "shot", ["--job", jp]); continue
        fd = os.path.join(job["dir"], "frames", r)
        if not a.frames:  # start from an empty folder (same rule as the M1b shot)
            for f in glob.glob(os.path.join(fd, "f_*.png")):
                os.remove(f)
        h0 = ep_hash(jp); t0 = time.time()
        blender(a, "shot", ["--job", jp])
        if a.frames:
            print(f"[m1b] ep {job['tag']}: stills → {os.path.relpath(os.path.join(job['dir'], 'frames', 'test_' + r), KIT)}"); continue
        wall = round(time.time() - t0, 1)
        st = jload(os.path.join(job["dir"], f"render_stats_{r}.json"), {}) or {}; bl = jload(os.path.join(job["dir"], "build_log_shot.json"), {}) or {}
        want = job["frames"] - job["render_from"] + 1; size = SPEC["episode"]["sizes"][cam][r]
        bad = []
        if ep_hash(jp) != h0: bad.append("the kit or the job changed while it rendered")
        n = good_frames(fd, size)
        if n != want: bad.append(f"{n} good frames of {want}")
        if bl.get("failed"): bad.append(f"failed parts {bl['failed']}")
        if not a.no_sim and not str(bl.get("shawl")).startswith(("sim ok", "cache ")): bad.append(f"shawl not simulated ({bl.get('shawl')})")
        fb = (bl.get("frame_box") or {}).get(cam)
        if job["frame_box_gate"] and (not fb or fb[0] < -1 or fb[1] > 1 or fb[2] < -1 or fb[3] > 1): bad.append(f"shawl/fringe cut by the frame {fb}")
        if job["book"].get("state") == "closed" and (bl.get("book") or {}).get("state") != "closed": bad.append(f"{sid}: book is not closed")
        seps = ep_separation(job, r)  # G-A11y (D-051): host body vs the plate behind it, start / mid / end of the shot
        bad += [f"host vs plate {t}: {x['share_ok']:.0%} of edge samples ≥ {SEP_RATIO}:1" for t, x in seps.items() if not x["ok"]]
        if len(seps) < 3: bad.append(f"host vs plate: measured on {len(seps)} of 3 frames (start, mid, end)")
        clip = os.path.join(job["dir"], f"{job['tag']}_{size[1]}p_{engine(a)}.mp4"); review = clip.replace(".mp4", "_review.mp4")
        venc = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p"]
        src = ["-framerate", str(job["fps"]), "-start_number", str(job["render_from"]), "-i", os.path.join(fd, "f_%04d.png")]
        sh(["ffmpeg", "-y", "-hide_banner", "-loglevel", "warning"] + src + venc + ["-an", clip], check=True)
        sh(["ffmpeg", "-y", "-hide_banner", "-loglevel", "warning"] + src + ["-ss", str(job["from_s"]), "-i", os.path.join(job["dir"], "line.wav")]
           + venc + ["-c:a", "aac", "-b:a", "128k", "-shortest", review], check=True)
        comp = None
        if job["inset"] and a.over:
            comp = ep_composite(job, a.over, clip.replace(".mp4", "_over.mp4"), a)
        gpu = cap(["nvidia-smi", "--query-gpu=name,driver_version", "--format=csv,noheader"])
        # SS1's frame_count is the cut-in only (from render_from); shot_frame_count = the whole shot (its 3D clip)
        rec = {"id": sid, "engine": "host", "engine_version": f"Blender {st.get('blender')} · {st.get('engine')} · tools/m1b-host v{SPEC['version']}",
               "settings": {"kit_hash": h0, "cam": cam, "key": job["key"], "book": bl.get("book"), "lantern": bl.get("lantern"), "res": size,
                            "timings": job["timings"], "voice_scratch": job["voice"]["scratch"], "no_sim": bool(a.no_sim), "from_s": job["from_s"]},
               "seed": SPEC["host"]["seed"], "frames": [round(job["shot_start_s"] * job["fps"]) + job["render_from"] - 1, round(job["shot_start_s"] * job["fps"]) + job["frames"] - 1],
               "frame_count": want, "shot_frame_count": job["frames"], "clip": clip, "s_per_frame": round(st.get("render_s", wall) / max(1, n), 2), "wall_s": wall, "gpu": gpu,
               "preview": bool(a.preview), "size": size}
        res_ = {"tag": job["tag"], "pass": not bad, "problems": bad, "frame_box": fb, "separation": seps, "record": rec, "review": review,
                "scratch": job["voice"]["scratch"], "no_sim": bool(a.no_sim)}
        if job["inset"]:  # G-Eng r1: SS1's record is the render queue's 3D one (whole shot, look key); the cut-in is an add-on, never a record
            res_["cut_in"] = {"shot": sid, "clip": clip, "composite": clip.replace(".mp4", "_over.mp4") if comp else None, "box": comp,
                              "frames_in_shot": [job["render_from"], job["frames"]], "from_s": job["from_s"], "kit_hash": h0}
            res_["record"] = None
        res_["meta"] = rec
        jsave(os.path.join(job["dir"], f"ep-result_{r}.json"), res_)
        rows.append(res_)
        print(f"[m1b] ep {job['tag']}: {'PASS' if not bad else 'FAIL ' + '; '.join(bad)} · {n} frames · {rec['s_per_frame']} s/frame"
              f"{' · SCRATCH voice' if job['voice']['scratch'] else ''}", flush=True)
    if rows:  # every shot rendered at this size so far (each run adds its own ep-result file)
        alls = [jload(f) for f in sorted(glob.glob(os.path.join(EPm.OUT, "*", f"ep-result_{res(a)}.json")))]
        for x in alls:
            x["meta"] = x.get("meta") or x["record"]
            jp_ = os.path.join(EPm.OUT, x["tag"], "job.json")
            x["kit_now"] = ep_hash(jp_) if os.path.exists(jp_) else None
        lines = ["# HSF host shots — results", "", f"{datetime.now():%d %b %Y %H:%M} · {res(a)} · this run: {', '.join(x['tag'] for x in rows)}", "",
                 "| Shot | Pass | Use | Engine | Frames | s/frame | Frame box | Host vs plate (share ≥ 3:1) | Problems | Review |", "|---|---|---|---|---|---|---|---|---|---|"]
        lines += [f"| {x['tag']} | {'✅' if x['pass'] else '❌'} | {ep_use(x)} | {x['meta']['engine_version']} | {x['meta']['frame_count']} | {x['meta']['s_per_frame']} | {x['frame_box']} | "
                  f"{sep_cell(x)} | "
                  f"{'; '.join(x['problems']) or '—'} | {os.path.relpath(x['review'], KIT)} |" for x in alls]
        open(os.path.join(EPm.OUT, f"RESULTS_{res(a)}.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
        if not all(x["pass"] for x in rows):
            sys.exit("[m1b] ep: QA FAIL — see out\\ep\\RESULTS_*.md")


STEPS = {"selftest": s_selftest, "shawltest": s_shawltest, "check": s_check, "tts": s_tts, "tex": s_tex, "sheet": s_sheet, "palette": s_palette, "shot": s_shot, "captions": s_captions,
         "encode": s_encode, "report": s_report, "compare": s_compare, "ep": s_ep}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=list(STEPS) + ["all", "t1b"])
    ap.add_argument("--only", help="shot A|B, or one sheet tile (front, side, warm, curious, …); ep: S01 | S24 | SS1 (comma list)")
    ap.add_argument("--frames", help="shot only: single test frames, e.g. 39,114 → out\\frames\\test_<res>\\ (look-dev; never shipped)")
    ap.add_argument("--preview", action="store_true", help="360×640 / small tiles, fewer samples")
    ap.add_argument("--debug", action="store_true", help="verbose + save out\\debug\\host_*.blend")
    ap.add_argument("--dry-run", action="store_true", help="print commands; render and write nothing")
    ap.add_argument("--cycles", action="store_true", help="Cycles instead of Eevee (slow: ~5.6 s/frame at 720p)")
    ap.add_argument("--eevee", action="store_true", help="v8: force Eevee (v7 look, lantern off); default engine = host.json video.engine_default")
    ap.add_argument("--nvenc", action="store_true", help="h264_nvenc instead of x264")
    ap.add_argument("--safe", action="store_true", help="paint the 9:16 safe zones (review only, never publish)")
    ap.add_argument("--reduced-motion", action="store_true", help="H5 variant: no push-in, no caption pop, no book snap")
    ap.add_argument("--palette-pass", action="store_true", help="sheet only: Standard view transform for ΔE checks on rendered pixels")
    ap.add_argument("--no-sim", action="store_true", help="skip the cloth sim (procedural shawl) — fast look-dev")
    ap.add_argument("--strict", action="store_true", help="stop on the first failing build part (default: log it and go on)")
    ap.add_argument("--onion", action="store_true", help="compare: also write onion boards (ours at 50 %% over the ref, silhouettes aligned)")
    sys.path.insert(0, KIT); import episode as EPm  # HSF: ep's own options (--timings, --voice, --wav-dir, --cut, --cam, --repo)
    EPm.add_args(ap)
    ap.add_argument("--over", help="ep, SS1 only: the shot's 3D clip (9:16) → also write the cut-in composited over it (_over.mp4)")
    a = ap.parse_args()
    if a.step == "all":
        order = ["check"] + (["tts"] if not voice_current() else []) + ["tex", "sheet", "shot", "palette", "captions", "encode", "compare", "report"]
    elif a.step == "t1b":  # D-051: exactly what owner check T1b needs, one run, ship res; reuses line.wav if the voice is unchanged
        a.preview = False
        need_tts = not voice_current()
        order = ["check"] + (["tts"] if need_tts else []) + ["tex", "sheet", "shot", "palette", "captions", "encode", "compare", "report"]
    else:
        order = [a.step]
    if len(order) > 1 and not a.dry_run:  # a crash half-way must not leave an older PASS lying there
        shutil.rmtree(os.path.join(OUT, "for_drive"), ignore_errors=True)
        if os.path.exists(os.path.join(OUT, "RESULTS.md")):
            os.remove(os.path.join(OUT, "RESULTS.md"))
    for s in order:
        timed(s, STEPS[s], a)


if __name__ == "__main__":
    main()
