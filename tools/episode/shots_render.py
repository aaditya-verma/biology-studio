#!/usr/bin/env python3
"""Shot render runner (R1T; D-111 a engine-agnostic, D-110 b): runs each shot of a shot plan with **its own engine command** (Blender
Cycles, Eevee Next, the three.js recorder, the host kit … — the plan names them; this tool picks and tunes none), checks the frames,
packs each shot into an edit clip, and writes shots-log.json (engine, version, settings, seed, frames, s/frame per shot — H7, spec §5).
Resumable: a shot whose clip exists with the same plan hash is skipped (--force re-runs). Laptop GPU work: run it through
tools/live/live.py (RULES I9).
Plan (JSON, written by R1a/R1b — the Blender scene and its scripts come from LD1/R1a, not from here):
  {"cut": "lesson", "fps": 24, "size": [1920, 1080], "preview_scale": 0.5,
   "engines": {"cycles": {"cmd": ["blender", "-b", "{blend}", "--python-exit-code", "1", "-P", "{script}", "--", "--shot", "{shot}", "--engine", "cycles",
                                  "--frames", "{first}", "{last}", "--res", "{w}", "{h}", "--seed", "{seed}", "--out", "{out}", "{preview}"],
                          "version_cmd": ["blender", "--version"]}, "eevee-next": {…}, "threejs": {…}},
   "shots": [{"id": "S13", "engine": "cycles", "frames": [1, 192], "seed": 17, "settings": {"samples": 64}, "args": {"blend": "…", "script": "…"}}]}
  The command must write PNG frames {out}/00001.png …; {preview} becomes "--preview" or "". {settings} = the settings as JSON.
  Blender: keep `--python-exit-code 1` before `-P` — without it a script error still exits 0. The frames folder is emptied before
  each shot and frames older than the shot's start are rejected, so a failed re-render never ships the previous frames.
Usage: python tools/episode/shots_render.py --plan plan.json --out <render>/shots [--only S13,S14] [--preview] [--force] [--debug] [--dry-run]
       python tools/episode/shots_render.py --selftest
EDIT: CLIP_CRF (edit-clip quality, x264)."""
import json, shutil, subprocess, sys, time
from pathlib import Path
import rtools as R

CLIP_CRF = 12   # EDIT: near-lossless edit clips; the renditions tool makes the shipped encodes


def fill(cmd, m):
    out = []
    for c in cmd:
        s = str(c).format(**m)
        if s != "":
            out.append(s)
    return out


def run(plan, outdir, only=None, preview=False, force=False, dry=False):
    outdir = Path(outdir); logp = outdir / "shots-log.json"
    log = R.jload(logp, {"spec": 1, "shots": []}) if logp.exists() else {"spec": 1, "shots": []}
    have = {s["id"]: s for s in log.get("shots", [])}
    W, H = plan["size"]; fps = plan["fps"]
    if preview:
        sc = float(plan.get("preview_scale", 0.5)); W, H = int(W * sc) // 2 * 2, int(H * sc) // 2 * 2
    gpu = R.gpu_name(); vers = {}; errs = []; done = []
    for s in plan["shots"]:
        if only and s["id"] not in only:
            continue
        eng = plan["engines"].get(s["engine"])
        if not eng:
            errs.append(f"{s['id']}: engine '{s['engine']}' not in plan.engines"); continue
        ph = R.sha_text(json.dumps(s, sort_keys=True), json.dumps(eng, sort_keys=True), W, H, fps)[:16]
        clip = outdir / "clips" / f"{s['id']}.mp4"; fdir = outdir / "frames" / s["id"]
        if not force and s["id"] in have and have[s["id"]].get("plan_hash") == ph and clip.exists():
            print(f"skip {s['id']} (done, same plan)"); done.append(have[s["id"]]); continue
        first, last = s["frames"]
        m = dict(shot=s["id"], out=str(fdir), first=first, last=last, w=W, h=H, fps=fps, seed=s.get("seed", 0),
                 preview="--preview" if preview else "", settings=json.dumps(s.get("settings", {})), **s.get("args", {}))
        try:
            cmd = fill(eng["cmd"], m)
        except KeyError as e:
            errs.append(f"{s['id']}: command needs {e} (add it to the shot's args)"); continue
        print(("DRY " if dry else "") + f"{s['id']} [{s['engine']}] " + " ".join(cmd))
        if dry:
            continue
        if s["engine"] not in vers:
            vers[s["engine"]] = R.tool_version(eng["version_cmd"]) if eng.get("version_cmd") else None
        if fdir.exists():
            shutil.rmtree(fdir)
        fdir.mkdir(parents=True, exist_ok=True); t0 = time.time()
        r = subprocess.run(cmd, capture_output=not R.DEBUG, text=True)
        wall = time.time() - t0
        frames = sorted(fdir.glob("*.png")); want = last - first + 1
        stale = [f for f in frames if f.stat().st_mtime < t0 - 1]
        bad = (f"{len(stale)} frames older than this render" if stale else
               f"exit {r.returncode}, {len(frames)} / {want} frames" + (f" — {(r.stderr or '')[-200:]}" if r.returncode else "") if r.returncode or len(frames) != want else None)
        if bad:
            errs.append(f"{s['id']}: {bad}"); have.pop(s["id"], None)   # a failed shot leaves no clip and no log entry behind
            if clip.exists():
                clip.unlink()
            continue
        clip.parent.mkdir(parents=True, exist_ok=True)
        R.need("ffmpeg")
        lst = fdir / "frames.txt"   # concat list, not -pattern_type glob (Windows FFmpeg builds lack glob)
        lst.write_text("".join(R.concat_line(f) + f"duration {1 / fps:.6f}\n" for f in frames) + R.concat_line(frames[-1]), encoding="utf-8")
        subprocess.run(R.FF + ["-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                               "-vf", f"scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv420p",
                               "-c:v", "libx264", "-crf", str(CLIP_CRF), "-preset", "medium", "-r", str(fps), "-frames:v", str(len(frames)), str(clip)], check=True)
        rec = {"id": s["id"], "engine": s["engine"], "engine_version": vers[s["engine"]], "settings": s.get("settings", {}), "seed": s.get("seed", 0),
               "args": s.get("args", {}), "size": [W, H],
               "frames": [first, last], "frame_count": len(frames), "clip": str(clip.relative_to(outdir)), "wall_s": round(wall, 1),
               "s_per_frame": round(wall / max(1, len(frames)), 3), "gpu": gpu, "plan_hash": ph, "preview": preview,
               "rendered": time.strftime("%Y-%m-%d %H:%M")}
        have[s["id"]] = rec; done.append(rec)
        print(f"  {s['id']}: {len(frames)} frames, {rec['s_per_frame']} s/frame")
    if not dry:
        order = [s["id"] for s in plan["shots"]]
        log = {"spec": 1, **R.stamp(plan.get("episode")), "cut": plan["cut"], "fps": fps, "size": [W, H], "preview": preview, "plan_ids": order,
               "shots": [have[i] for i in order if i in have], "errors": errs, "tool": f"tools/episode/shots_render.py @ {R.git_sha()}"}
        R.jsave(logp, log)
    return {"errors": errs, "done": [d["id"] for d in done]}


def selftest():
    T = R.Selftest("shots_render"); d = T.tmp
    fake = lambda colour, size: {"cmd": [sys.executable, "-c",
        "import subprocess,sys,os; o=sys.argv[1]; n=int(sys.argv[3])-int(sys.argv[2])+1; os.makedirs(o,exist_ok=True);"
        f"subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','lavfi','-i','color={colour}:s={size}:r=24','-frames:v',str(n),os.path.join(o,'%05d.png')],check=True)",
        "{out}", "{first}", "{last}"], "version_cmd": [sys.executable, "--version"]}
    plan = {"cut": "lesson", "fps": 24, "size": [320, 180], "preview_scale": 0.5,
            "engines": {"cycles": fake("red", "320x180"), "eevee-next": fake("blue", "640x360")},
            "shots": [{"id": "S01", "engine": "cycles", "frames": [1, 12], "seed": 3, "settings": {"samples": 64}},
                      {"id": "S02", "engine": "eevee-next", "frames": [1, 6], "seed": 3, "settings": {}}]}
    r = run(plan, d / "dry", dry=True)
    T.check("dry run: no files", not (d / "dry").exists() and not r["errors"], r)
    r = run(plan, d / "o")
    log = R.jload(d / "o/shots-log.json")
    T.check("two shots rendered, mixed engines logged per shot", not r["errors"] and [s["engine"] for s in log["shots"]] == ["cycles", "eevee-next"], (r, log.get("shots")))
    p = R.probe(d / "o" / log["shots"][1]["clip"])
    T.check("a shot at another size is fitted to the plan size", (p["width"], p["height"]) == (320, 180), p)
    c0 = R.probe(d / "o" / log["shots"][0]["clip"])
    T.check("clip length = frames / fps (no dropped or doubled frame)", abs(c0["duration"] - 12 / 24) < 0.03, c0)
    T.check("frame count + s/frame recorded", log["shots"][0]["frame_count"] == 12 and log["shots"][0]["s_per_frame"] > 0, log["shots"][0])
    r = run(plan, d / "o")
    T.check("resume: unchanged shots are skipped", r["done"] == ["S01", "S02"] and not r["errors"], r)
    plan2 = json.loads(json.dumps(plan)); plan2["shots"][0]["engine"] = "missing"
    T.check("unknown engine → error", run(plan2, d / "o2", only={"S01"})["errors"])
    plan5 = json.loads(json.dumps(plan)); plan5["engines"]["cycles"]["cmd"] = [sys.executable, "-c", "pass", "{out}"]   # 'crashes' but exits 0
    r5 = run(plan5, d / "o", only={"S01"}, force=True)
    l5 = R.jload(d / "o/shots-log.json")
    T.check("--force re-render that writes nothing: error, old clip + log entry removed", any("0 / 12 frames" in e for e in r5["errors"])
            and not (d / "o/clips/S01.mp4").exists() and [s["id"] for s in l5["shots"]] == ["S02"], (r5, l5["shots"]))
    plan3 = json.loads(json.dumps(plan)); plan3["engines"]["cycles"]["cmd"] = [sys.executable, "-c", "pass", "{out}"]
    T.check("missing frames → error", any("0 / 12 frames" in e for e in run(plan3, d / "o3", only={"S01"})["errors"]))
    r = run(plan, d / "o4", only={"S02"}, preview=True)
    l4 = R.jload(d / "o4/shots-log.json")
    T.check("--only + --preview (half size)", r["done"] == ["S02"] and l4["size"] == [160, 90], l4.get("size"))
    T.done()


def main():
    ap = R.common_args(__doc__, "shot ids")
    ap.add_argument("--plan"); ap.add_argument("--out"); ap.add_argument("--force", action="store_true")
    a = ap.parse_args(); R.set_debug(a)
    if a.selftest:
        return selftest()
    if not a.plan or not a.out:
        ap.error("--plan and --out are required")
    r = run(R.jload(a.plan), a.out, R.only_set(a), a.preview, a.force, a.dry_run)
    for e in r["errors"]:
        print("ERROR", e)
    sys.exit(1 if r["errors"] else 0)


if __name__ == "__main__":
    main()
