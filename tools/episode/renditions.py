#!/usr/bin/env python3
"""Renditions + manifest (R1T; RULES H7, H8, D-033 rungs, D-045 encode E1/E2, D-111 a; docs/episode-spec.md §5; playbook §9.5 names).
  1. master   the shot clips from shots-log.json in edit order (any mix of engines; each clip already at the plan size/fps) — or one
              ready picture file (--video) — muxed with the final mix → <cut>-master-v<NN>.mp4 (x264 crf 16 · AAC 256k)
  2. rungs    per cut: Lesson/General 720p (1080p only with --rungs 1080p, once Measured — D-033); Short 720x1280. Encoder x264 veryfast
              crf 23 (D-045 E1, default) or NVENC p5 cq 23 (--encoder nvenc, E2). The Short burns in its kinetic captions (--burn short.ass).
              Each rung is re-measured after AAC: −14 ±0.5 LUFS, true peak ≤ −1 dBTP (H6), ≤ 12 MB/min (H8).
  side files  the render folder's <cut>.chapters.vtt/.txt, <cut>.vtt, <cut>.transcript.txt (+ short.ass) are copied INTO the version as
              <cut>-v<NN>.chapters.vtt … and hashed in the manifest (`side_files`), so each version publishes its own (H7).
  3. manifest manifest-<cut>-v<NN>.json (H7): scene hash, inputs + sha256, tools + versions, GPU, engine per shot, settings, seeds,
              voice version, word timings + label onsets, mix, chapters, renditions (bytes, sha256, MB/min, loudness). render_check.py
              adds its result; publish_copy.py copies + verifies.
Never overwrites: the version is the next free v<NN> in --out (H7). --preview: one small fast rung into <out>/preview/ (not versioned).
A published version needs voice.json, timings.json and a full-size shot log (no --preview shot, every clip the plan's size).
Usage: python tools/episode/renditions.py --cut lesson --mix <render>/lesson-mix.wav (--shots-log <render>/shots/shots-log.json | --video pic.mp4)
         --out <render>/publish [--voice voice.json] [--timings timings.json] [--overlay overlay.json] [--chapters lesson.chapters.json]
         [--burn short.ass] [--encoder x264|nvenc] [--rungs 720p,1080p] [--only 720p] [--episode S1E01] [--preview] [--debug] [--dry-run]
       python tools/episode/renditions.py --selftest
EDIT: RUNGS, X264, NVENC, MASTER below."""
import json, platform, shutil, subprocess, sys, time
json_dumps = lambda x: json.dumps(x, sort_keys=True)
from pathlib import Path
import rtools as R

RUNGS = {"lesson": ["720p"], "general": ["720p"], "short": ["720x1280"]}          # EDIT: default rungs per cut (D-033: 1080p waits for Measured)
SIDE = [("{cut}.chapters.vtt", "chapters.vtt"), ("{cut}.chapters.txt", "chapters.txt"), ("{cut}.vtt", "vtt"),
        ("{cut}.transcript.txt", "transcript.txt"), ("short.ass", "ass")]                # render-folder name → version suffix
SIZES = {"720p": (1280, 720), "1080p": (1920, 1080), "720x1280": (720, 1280), "1080x1920": (1080, 1920)}
X264 = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23"]                      # EDIT: D-045 E1
NVENC = ["-c:v", "h264_nvenc", "-preset", "p5", "-tune", "hq", "-rc", "vbr", "-cq", "23", "-b:v", "0"]   # EDIT: D-045 E2
MASTER = ["-c:v", "libx264", "-preset", "slow", "-crf", "16"]                         # EDIT: master quality
AAC_RUNG, AAC_MASTER = ["-c:a", "aac", "-b:a", "128k"], ["-c:a", "aac", "-b:a", "256k"]
MB_PER_MIN = 12.0                                                                    # EDIT: H8
EPISODE_DIR = R.REPO / "content/E/episodes"


def scene_hash(episode, extra=(), shots=()):
    """sha256 over script.json, shots.json, render.json (R1a shot data), every scene JSON the shots name, every file a rendered shot's
    args name (.blend, scripts), each shot's own scene_hash + code_sha256 from its plan settings (tools/look-dev/shots.py) and
    --scene-files — so a shot-data or look-code edit never leaves an old rendition marked current (R1E)."""
    ep = EPISODE_DIR / episode; parts, files = [], []
    for f in ("script.json", "shots.json", "render.json"):
        if (ep / f).exists():
            files.append(ep / f)
    if (ep / "shots.json").exists():
        for s in R.jload(ep / "shots.json").get("shots", []):
            p = R.REPO / "content/E/scenes" / f"{s.get('scene')}.json"
            if p.exists() and p not in files:
                files.append(p)
    files += [Path(x) for x in extra]
    for s in shots:
        for v in (s.get("args") or {}).values():
            if isinstance(v, str) and Path(v).is_file() and Path(v) not in files:
                files.append(Path(v))
        if s.get("args"):
            parts += [f"args:{s['id']}", json_dumps(s["args"])]
        for k in ("scene_hash", "code_sha256"):
            if (s.get("settings") or {}).get(k):
                parts += [f"{k}:{s['id']}", str(s["settings"][k])]
    for f in files:
        parts += [str(f.name), R.sha256(f)]
    return R.sha_text(*parts), {str(f): R.sha256(f) for f in files}


def label_onsets(overlay, timings, mix):
    """For each label: the term's spoken onset nearest its fade-in, on the final timeline (lines placed at mix.json starts)."""
    if not overlay or not timings or not mix:
        return []
    starts = {l["id"]: l["start"] for l in mix.get("lines", [])}; words = []
    for lid, L in timings.get("lines", {}).items():
        if lid in starts:
            words += [(R.norm(w), starts[lid] + a) for w, a, _ in L.get("w", [])]
    words.sort(key=lambda x: x[1]); out = []
    for lb in overlay.get("labels", []):
        term = [R.norm(x) for x in R.words_of(lb.get("term") or lb["text"])]
        hits = [words[i][1] for i in range(len(words) - len(term) + 1) if [w for w, _ in words[i:i + len(term)]] == term]
        tw = min(hits, key=lambda t: abs(t - lb["t_in"])) if hits else None
        out.append({"id": lb["id"], "term": lb.get("term") or lb["text"], "t_in": lb["t_in"], "t_word": None if tw is None else round(tw, 3),
                    "delta": None if tw is None else round(lb["t_in"] - tw, 3)})
    return out


def enc(args, dry, cwd=None):
    R.log("ffmpeg", " ".join(map(str, args)))
    if not dry:
        subprocess.run(R.FF + ["-y"] + [str(x) for x in args], check=True, cwd=cwd)


def run(a):
    cut = a.cut; out = Path(a.out); dry = a.dry_run; errs = []
    mixwav = Path(a.mix); mixjson = mixwav.with_name(f"{cut}-mix.json")
    mix = R.jload(mixjson) if mixjson.exists() else {}
    log = R.jload(a.shots_log) if a.shots_log else None
    if log and not a.preview:
        if log.get("preview") or any(s.get("preview") for s in log["shots"]):
            errs.append("shots-log holds --preview shots: not for a published version")
        sizes = {tuple(s["size"]) for s in log["shots"] if s.get("size")}
        if len(sizes) > 1 or (sizes and log.get("size") and sizes != {tuple(log["size"])}):
            errs.append(f"shot clips at mixed sizes {sorted(sizes)}: re-render them at the plan size")
        if log.get("errors"):
            errs.append(f"shots-log has {len(log['errors'])} error(s) from its last run: fix and re-render first")
        miss = [i for i in log.get("plan_ids", []) if i not in {s["id"] for s in log["shots"]}]
        if miss:
            errs.append(f"plan shots missing from the shots-log: {', '.join(miss)} (G-Eng r2: a failed shot must not drop out of the cut)")
    if not a.preview and mix.get("preview"):
        errs.append(f"{mixjson.name} is a --preview mix (not loudness-normalised): re-run mix.py without --preview")
    if not a.preview and not (a.voice and a.timings):
        errs.append("a published version needs --voice and --timings (H7: voice version, word timings)")
    adur = len(R.read_audio(mixwav)) / R.SR
    if a.preview:
        vdir, ver = out / "preview", "preview"
    else:
        vdir = out; ver = a.version or R.next_version(out, f"manifest-{cut}-v{{v}}.json")
        for pat in (f"{cut}-master-v{ver}.mp4", f"manifest-{cut}-v{ver}.json"):
            if (out / pat).exists():
                raise SystemExit(f"refusing to overwrite {out / pat} (H7: bump the version)")
    if not dry:
        vdir.mkdir(parents=True, exist_ok=True)
    # 1. master
    master = vdir / (f"{cut}-master-preview.mp4" if a.preview else f"{cut}-master-v{ver}.mp4")
    if log:
        base = Path(a.shots_log).parent
        clips = [base / s["clip"] for s in log["shots"]]
        miss = [str(c) for c in clips if not c.exists()]
        if miss:
            raise SystemExit(f"missing clips: {miss[:4]}")
        lst = vdir / f".{cut}-clips.txt"
        if not dry:
            lst.write_text("".join(R.concat_line(c) for c in clips), encoding="utf-8")
        pic = ["-f", "concat", "-safe", "0", "-i", lst]
        vdur = sum(R.probe(c)["duration"] for c in clips)
    else:
        pic = ["-i", a.video]; vdur = R.probe(a.video)["duration"]
    if vdur + 0.1 < adur:
        errs.append(f"picture {vdur:.2f} s is shorter than the mix {adur:.2f} s")
    menc = ["-c:v", "libx264", "-preset", "ultrafast", "-crf", "30"] if a.preview else MASTER
    enc(pic + ["-i", mixwav, "-map", "0:v:0", "-map", "1:a:0"] + menc + ["-pix_fmt", "yuv420p"] + AAC_MASTER + ["-t", f"{adur:.3f}", master], dry)
    # 2. rungs
    rungs = [r.strip() for r in a.rungs.split(",")] if a.rungs else RUNGS.get(cut, ["720p"])
    if a.only:
        rungs = [r for r in rungs if r in R.only_set(a)]
    if a.preview:
        rungs = rungs[:1]
    vcodec = NVENC if a.encoder == "nvenc" else X264
    rends = []
    for rung in rungs:
        if rung not in SIZES:
            errs.append(f"unknown rung {rung}"); continue
        W, H = SIZES[rung]
        if a.preview:
            W, H = W // 2 // 2 * 2, H // 2 // 2 * 2
        f = vdir / (f"{cut}-preview-{rung}.mp4" if a.preview else f"{cut}-v{ver}-{rung}.mp4")
        vf = f"scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,setsar=1"
        cwd = None
        if a.burn:   # copied into the version folder and named relatively: a Windows path's "C:" breaks the filtergraph (G-Eng r1)
            assn = f"{cut}-preview.ass" if a.preview else f"{cut}-v{ver}.ass"
            if not dry:
                shutil.copyfile(a.burn, vdir / assn)
            vf += f",subtitles=filename={assn}"; cwd = vdir
        enc(["-i", master.resolve(), "-vf", vf] + vcodec + ["-pix_fmt", "yuv420p"] + AAC_RUNG + ["-movflags", "+faststart", f.resolve()], dry, cwd)
        rec = {"file": f.name, "rung": rung, "size": [W, H], "encoder": a.encoder}
        if not dry:
            m = R.loud_measure(f); L = {"I": float(m["input_i"]), "TP": float(m["input_tp"])}
            b = f.stat().st_size; mpm = b / 1e6 / (adur / 60)
            rec.update({"bytes": b, "sha256": R.sha256(f), "mb_per_min": round(mpm, 2), "loudness": L, "loudness_ok": R.loud_ok(L)})
            if not R.loud_ok(L):
                errs.append(f"{f.name}: loudness {L} misses −14 ±0.5 LUFS / TP ≤ −1 dBTP after AAC (H6)")
            if mpm > MB_PER_MIN:
                errs.append(f"{f.name}: {mpm:.1f} MB/min > {MB_PER_MIN} (H8)")
        rends.append(rec)
    # 3. manifest
    if a.preview or dry:
        print(("DRY " if dry else "PREVIEW ") + f"{cut}: master + {rungs} · picture {vdur:.2f} s · mix {adur:.2f} s · errors {errs}")
        return errs
    voice = R.jload(a.voice) if a.voice else None; tim = R.jload(a.timings) if a.timings else None
    ov = R.jload(a.overlay) if a.overlay else None; ch = R.jload(a.chapters) if a.chapters else None
    sh, inputs = scene_hash(a.episode, a.scene_files or [], (log or {}).get("shots", []))
    side, rdir = {}, mixwav.parent
    for src, suf in SIDE:
        p = rdir / src.format(cut=cut)
        if suf == "ass" and a.burn:
            p = vdir / f"{cut}-v{ver}.ass"
            side["ass"] = {"file": p.name, "bytes": p.stat().st_size, "sha256": R.sha256(p)}; continue
        if p.exists() and not (suf == "ass" and cut != "short"):
            dst = R.safe_target(vdir / f"{cut}-v{ver}.{suf}"); shutil.copyfile(p, dst)
            side[suf] = {"file": dst.name, "from": p.name, "bytes": dst.stat().st_size, "sha256": R.sha256(dst)}
    rdir_ = Path(a.mix).parent   # overlay/timings in the render folder are recorded even when not passed (render_check's version match, G-Eng r3)
    for p in [mixwav, mixjson, a.shots_log, a.video, a.voice, a.timings or rdir_ / "timings.json", a.overlay or rdir_ / "overlay.json", a.chapters, a.burn]:
        if p and Path(p).exists():
            inputs[str(p)] = R.sha256(p)
    man = {"spec": 1, "episode": a.episode, "cut": cut, "version": ver, "created": time.strftime("%Y-%m-%d %H:%M"), "scene_hash": sh, "inputs": inputs,
           "tools": {"renditions.py": f"tools/episode @ {R.git_sha()}", "ffmpeg": R.tool_version(["ffmpeg", "-version"]), "python": platform.python_version(),
                     **({f"engine:{s['engine']}": s.get("engine_version") for s in (log or {}).get("shots", [])})},
           "gpu": R.gpu_name(),
           "shots": [{k: s.get(k) for k in ("id", "engine", "engine_version", "settings", "seed", "args", "frames", "frame_count", "size", "s_per_frame", "gpu")}
                     for s in (log or {}).get("shots", [])],
           "settings": {"fps": (log or {}).get("fps"), "size": (log or {}).get("size"), "master": " ".join(MASTER), "rung_encoder": " ".join(vcodec),
                        "audio": " ".join(AAC_RUNG)},
           "seed": {"voice": (voice or {}).get("voice", {}).get("seed"), "shots": sorted({s.get("seed") for s in (log or {}).get("shots", [])} - {None})},
           "voice": (voice or {}).get("voice"), "timings": {"method": (tim or {}).get("method"), "lines": (tim or {}).get("lines")},
           "label_onsets": label_onsets(ov, tim, mix),
           "mix": {k: mix.get(k) for k in ("dur_s", "loudness", "ideas", "music", "room_tone", "errors")},
           "chapters": ch, "render_check": None, "master": {"file": master.name, "bytes": master.stat().st_size, "sha256": R.sha256(master)},
           "renditions": rends, "side_files": side, "published": False, "errors": errs}
    mp = R.safe_target(out / f"manifest-{cut}-v{ver}.json"); R.jsave(mp, man)
    if log and (out / f".{cut}-clips.txt").exists():
        (out / f".{cut}-clips.txt").unlink()
    print(f"{cut} v{ver}: master + {[r['file'] for r in rends]} → {mp.name} · errors {len(errs)}")
    return errs


def selftest():
    import numpy as np, argparse, types
    T = R.Selftest("renditions"); d = T.tmp
    for sid, col in (("S01", "red"), ("S02", "blue")):
        (d / "clips").mkdir(exist_ok=True)
        subprocess.run(R.FF + ["-y", "-f", "lavfi", "-i", f"color={col}:s=640x360:r=24", "-t", "2", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(d / "clips" / f"{sid}.mp4")], check=True)
    R.jsave(d / "shots-log.json", {"cut": "lesson", "fps": 24, "size": [640, 360], "shots": [
        {"id": "S01", "engine": "cycles", "engine_version": "Blender 4.5", "clip": "clips/S01.mp4", "seed": 1, "settings": {"samples": 64}},
        {"id": "S02", "engine": "eevee-next", "engine_version": "Blender 4.5", "clip": "clips/S02.mp4", "seed": 1, "settings": {}}]})
    x = R.tone_words([[0.1, 1.0, 300], [1.5, 3.6, 350]]); R.write_wav(d / "pre.wav", x)
    R.loud_norm(d / "pre.wav", d / "lesson-mix.wav")
    R.jsave(d / "lesson-mix.json", {"cut": "lesson", "dur_s": 3.9, "lines": [{"id": "L01", "start": 0.0, "end": 3.6}], "ideas": [], "loudness": {"I": -14, "TP": -2}})
    R.jsave(d / "timings.json", {"method": "energy", "lines": {"L01": {"w": [["Germ", 0.1, 0.5], ["layers", 0.5, 1.0], ["form", 1.5, 2.0]]}}})
    R.jsave(d / "overlay.json", {"labels": [{"id": "lb1", "text": "Germ layers", "term": "germ layers", "t_in": 0.3}]})
    R.jsave(d / "voice.json", {"voice": {"speaker": "Thoma", "seed": 1234, "description": "x"}, "lines": {}})
    (d / "lesson.chapters.vtt").write_text("WEBVTT\n\nA\n00:00:00.000 --> 00:00:03.900\nOne\n", encoding="utf-8")
    (d / "lesson.vtt").write_text("WEBVTT\n\n00:00:00.100 --> 00:00:02.000\nGerm layers form\n", encoding="utf-8")
    def args(**kw):
        base = dict(cut="lesson", mix=str(d / "lesson-mix.wav"), shots_log=str(d / "shots-log.json"), video=None, out=str(d / "pub"), voice=str(d / "voice.json"),
                    timings=str(d / "timings.json"), overlay=str(d / "overlay.json"), chapters=None, burn=None, encoder="x264", rungs=None,
                    only=None, episode="S1E01", preview=False, dry_run=False, version=None, scene_files=None, debug=False)
        base.update(kw); return types.SimpleNamespace(**base)
    e = run(args(dry_run=True))
    T.check("dry run writes nothing", not (d / "pub").exists(), e)
    e = run(args())
    man = R.jload(d / "pub/manifest-lesson-v01.json", {})
    T.check("v01: master + 720p, no errors (mixed engines)", not e and (d / "pub/lesson-master-v01.mp4").exists() and (d / "pub/lesson-v01-720p.mp4").exists(), e)
    T.check("manifest: engine per shot (D-111 a)", [s["engine"] for s in man.get("shots", [])] == ["cycles", "eevee-next"], man.get("shots"))
    T.check("manifest: H7 fields present (incl. voice + seed)", all(man.get(k) for k in ("scene_hash", "tools", "gpu", "settings", "renditions", "inputs", "voice"))
            and man["seed"]["voice"] == 1234, list(man))
    r0 = (man.get("renditions") or [{}])[0]
    T.check("rendition: 1280×720, sha256 + MB/min + loudness after AAC", r0.get("size") == [1280, 720] and len(r0.get("sha256", "")) == 64 and r0.get("loudness_ok"), r0)
    T.check("label onset measured from timings (Δ = t_in − word)", man.get("label_onsets") == [{"id": "lb1", "term": "germ layers", "t_in": 0.3, "t_word": 0.1, "delta": 0.2}], man.get("label_onsets"))
    sf = man.get("side_files", {})
    T.check("side files copied into the version + hashed", (d / "pub/lesson-v01.chapters.vtt").exists() and sf.get("chapters.vtt", {}).get("sha256") == R.sha256(d / "pub/lesson-v01.chapters.vtt")
            and "vtt" in sf, sf)
    (d / "lesson.chapters.vtt").write_text("WEBVTT\n\nA\n00:00:00.000 --> 00:00:03.900\nChanged\n", encoding="utf-8")
    e = run(args())
    T.check("never overwrite: the next run is v02 with its own chapters; v01 untouched", (d / "pub/manifest-lesson-v02.json").exists()
            and R.sha256(d / "pub/lesson-v01-720p.mp4") == r0.get("sha256") and "One" in (d / "pub/lesson-v01.chapters.vtt").read_text(encoding="utf-8")
            and "Changed" in (d / "pub/lesson-v02.chapters.vtt").read_text(encoding="utf-8"))
    try:
        run(args(version="01")); T.check("explicit existing version refused", False)
    except SystemExit as ex:
        T.check("explicit existing version refused (H7)", "refusing to overwrite" in str(ex), ex)
    T.check("no voice.json → error for a published version", any("needs --voice" in x for x in run(args(voice=None, dry_run=True))))
    lg = R.jload(d / "shots-log.json"); lg["shots"][1].update(preview=True, size=[320, 180]); R.jsave(d / "shots-prev.json", lg)
    e = run(args(shots_log=str(d / "shots-prev.json"), dry_run=True))
    T.check("a --preview shot in the log → error", any("--preview shots" in x for x in e), e)
    lg = R.jload(d / "shots-log.json"); lg.update(plan_ids=[s["id"] for s in lg["shots"]] + ["S99"], errors=["S99: 0 / 12 frames"]); R.jsave(d / "shots-miss.json", lg)
    e = run(args(shots_log=str(d / "shots-miss.json"), dry_run=True))
    T.check("a failed plan shot (log errors, shot missing) → error, not a silent drop", any("missing from the shots-log" in x for x in e) and any("error(s) from its last run" in x for x in e), e)
    mj = R.jload(d / "lesson-mix.json"); R.jsave(d / "lesson-mix.json", dict(mj, preview=True))
    e = run(args(dry_run=True)); R.jsave(d / "lesson-mix.json", mj)
    T.check("a --preview mix → error for a published version", any("--preview mix" in x for x in e), e)
    # Short with burned captions, out folder with ':' in its name (Windows drive-letter case)
    (d / "short.ass").write_text("[Script Info]\nScriptType: v4.00+\nPlayResX: 720\nPlayResY: 1280\n\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\nStyle: Cap,Sans,60,&H00FFFFFF,&H00FFFFFF,&H00000000,&H99000000,1,0,0,0,100,100,0,0,3,2,0,2,60,60,300,1\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\nDialogue: 0,0:00:00.10,0:00:03.00,Cap,,0,0,0,,GERM LAYERS\n", encoding="utf-8")
    R.jsave(d / "short-mix.json", {"cut": "short", "dur_s": 3.9, "lines": [], "ideas": []}); shutil.copyfile(d / "lesson-mix.wav", d / "short-mix.wav")
    e = run(args(cut="short", mix=str(d / "short-mix.wav"), out=str(d / "C:pub"), burn=str(d / "short.ass")))
    ms = R.jload(d / "C:pub/manifest-short-v01.json", {})
    rs = (ms.get("renditions") or [{}])[0]
    T.check("Short: 720×1280 with burned captions from a folder named 'C:pub'", not e and rs.get("size") == [720, 1280] and ms.get("side_files", {}).get("ass"), (e, rs))
    if not e:
        on = R.grab_frame(d / "C:pub" / rs["file"], 1.0).astype(float); off = R.grab_frame(d / "C:pub" / rs["file"], 3.5).astype(float)
        T.check("Short: the burned caption is in the picture", abs(on - off).mean() > 0.5, abs(on - off).mean())
    R.write_wav(d / "long.wav", np.zeros(int(9 * R.SR), np.float32) + 1e-4)
    e = run(args(mix=str(d / "long.wav"), preview=True))
    T.check("picture shorter than the mix → error", any("shorter than the mix" in x for x in e), e)
    # scene hash (R1E): render.json is an input; a shot's own R1a scene_hash/code_sha256 changes the episode hash
    sh0, inp = scene_hash("S1E01")
    T.check("scene hash covers render.json when the episode has one", not (EPISODE_DIR / "S1E01/render.json").exists()
            or any(Path(k).name == "render.json" for k in inp), sorted(Path(k).name for k in inp))
    a1 = scene_hash("S1E01", shots=[{"id": "S13", "settings": {"scene_hash": "a" * 64, "code_sha256": "c" * 64}}])[0]
    a2 = scene_hash("S1E01", shots=[{"id": "S13", "settings": {"scene_hash": "b" * 64, "code_sha256": "c" * 64}}])[0]
    a3 = scene_hash("S1E01", shots=[{"id": "S13", "settings": {"scene_hash": "a" * 64, "code_sha256": "d" * 64}}])[0]
    T.check("a shot's scene_hash or code_sha256 changes the episode scene hash", len({sh0, a1, a2, a3}) == 4)
    T.done()


def main():
    ap = R.common_args(__doc__, "rungs")
    for f in ("--cut", "--mix", "--shots-log", "--video", "--out", "--voice", "--timings", "--overlay", "--chapters", "--burn", "--rungs", "--version"):
        ap.add_argument(f)
    ap.add_argument("--encoder", choices=["x264", "nvenc"], default="x264"); ap.add_argument("--episode", help="default: the mix's and shots-log's, else S1E01")
    ap.add_argument("--scene-files", nargs="*")
    a = ap.parse_args(); R.set_debug(a)
    if a.selftest:
        return selftest()
    if not (a.cut and a.mix and a.out and (a.shots_log or a.video)):
        ap.error("--cut, --mix, --out and --shots-log or --video are required")
    a.episode = R.episode_of(a.episode, Path(a.mix).with_name(f"{a.cut}-mix.json"), a.shots_log, a.voice, a.timings, a.overlay)
    errs = run(a)
    for e in errs:
        print("ERROR", e)
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
