"""Stand-in renderer for the render queue's selftest (RQ): called exactly like Blender (`… -P shots.py -- --shot … --out DIR`), it writes small
real PNGs, anchors.json and blender.json in shots.py's format, without a GPU. Never used for a real render.
Its behaviour comes from a JSON file named in RQ_STANDIN: {"sleep": s per frame, "fail": ["S13"], "fail_once": ["S13"], "half": {"S13": frame},
"half_once": true, "black": ["S13"], "hang": ["S13"], "log": "file that gets one line per rendered frame"}."""
import hashlib, json, os, struct, sys, time, zlib
from pathlib import Path


def png(w, h, rgb):
    row = b"\0" + bytes(rgb) * w
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))  # noqa: E731
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(row * h, 1)) + chunk(b"IEND", b"")


def main():
    argv = sys.argv[1:]
    shots_py, rest = argv[argv.index("-P") + 1], argv[argv.index("--") + 1:]
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import lookkey
    SH = lookkey.load_shots(shots_py)
    a = SH.parse(rest)
    SH = SH.of(a.episode)
    conf_path = Path(os.environ["RQ_STANDIN"])
    conf = json.loads(conf_path.read_text(encoding="utf-8"))
    info = SH.shot_info(a.cut, a.shot, a.timings)
    w, h = SH.size_of(a, a.cam)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if a.shot in conf.get("hang", []):
        Path(conf["log"]).with_name("hang.pid").write_text(str(os.getpid()))
        time.sleep(600)      # silent: no output that a dead runner's closed pipe could stop
    once = conf_path.with_name(f"once-{a.shot}")
    if a.shot in conf.get("fail", []) or (a.shot in conf.get("fail_once", []) and not once.exists()):
        once.write_text("x")
        print("Error: stand-in failure")
        sys.exit(1)
    frames, times = {}, []
    for f in SH.wanted(a, info["frames"]):
        t0 = time.perf_counter()
        time.sleep(conf.get("sleep", 0))
        rgb = (0, 0, 0) if a.shot in conf.get("black", []) else (f % 200 + 20, 90, 120)
        data = png(w, h, rgb)
        if conf.get("half", {}).get(a.shot) == f and not (conf.get("half_once") and once.exists()):
            once.write_text("x")
            data = data[:len(data) // 2]
        (out / f"{f:05d}.png").write_bytes(data)
        frames[f] = {"anchors": {"Epi": [0.5, 0.5], **conf.get("anchors", {})}, "bbox": [0.3, 0.2, 0.7, 0.8], "day": 17, "stage": "CS8", "size_mm": 1.5, "px_per_unit": 10, "axes_px": {}, "share": 0.5, "dist": 1}
        times.append(round(time.perf_counter() - t0, 3))
        with open(conf["log"], "a", encoding="utf-8") as lg:
            lg.write(f"{a.cut} {a.shot} {a.cam} {a.engine} {w}x{h} {f}\n")
        print(f"[r1a] {a.shot} {a.cam} frame {f}/{info['frames']} {times[-1]:.2f}s share 0.50", flush=True)
    (out / "anchors.json").write_text(json.dumps({"shot": a.shot, "cut": a.cut, "cam": f"cam_{a.cam}", "fps": SH.FPS, "size": [w, h], "labels": info["onset"], "mm_per_unit": 0.1, "frames": frames}))
    scene = hashlib.sha256(json.dumps([a.shot, a.cut, a.cam, w, h]).encode()).hexdigest()
    (out / "blender.json").write_text(json.dumps({"scene_hash": scene, "code_sha256": SH.code_hash(), "blender": "stand-in", "engine": a.engine, "timing": {
        "frames": len(times), "median_s": sorted(times)[len(times) // 2], "mean_s": sum(times) / len(times), "max_s": max(times)}}))


if __name__ == "__main__":
    main()
