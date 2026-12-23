"""R1 render tools — shared helpers (R1T, D-107, D-110 b, D-111 a). Owner doc: docs/episode-spec.md §5 · tools/episode/README.md.
Audio in/out (numpy, via ffmpeg for decoding), voice-activity, loudness (ffmpeg two-pass loudnorm, the M1b loud.py method), WebVTT
time stamps, hashing, versioned never-overwrite paths, the common CLI flags (RULES I5: --dry-run --debug --only --preview) and a
tiny selftest runner. Plain Python 3 + numpy; ffmpeg/ffprobe on PATH (laptop: FFmpeg 7.1.1, D-045; CI: apt ffmpeg).
EDIT: SR, VAD_DB, VAD_MIN_GAP below."""
import argparse, hashlib, json, os, re, shutil, struct, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
FIX = HERE / "fixtures"
SR = 48000          # EDIT: mix sample rate (Hz)
VAD_DB = -40.0      # EDIT: a 10-ms frame louder than this (dBFS RMS) counts as speech on a narration stem
VAD_MIN_GAP = 0.08  # EDIT: silences shorter than this (s) are inside a phrase, not a gap
FF = ["ffmpeg", "-hide_banner", "-nostats", "-loglevel", "error"]
DEBUG = False


def log(area, *a):
    if DEBUG:
        print(f"[{area}]", *a, file=sys.stderr, flush=True)


def common_args(desc, only_help="ids, comma-separated"):
    ap = argparse.ArgumentParser(description=desc, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true", help="read and check inputs, write nothing")
    ap.add_argument("--debug", action="store_true", help="log every step to stderr")
    ap.add_argument("--only", help=only_help)
    ap.add_argument("--preview", action="store_true", help="low-res / fast variant")
    ap.add_argument("--selftest", action="store_true", help="run the synthetic-fixture selftest and exit")
    return ap


def stamp(ep):
    """The `episode` field every output carries, except S1E01's (its files stay byte for byte as they were; no field = S1E01)."""
    return {"episode": ep} if ep and ep != "S1E01" else {}


def episode_of(asked, *files):
    """The episode these files were made for. Stops when they disagree with each other or with --episode (EPT: a forgotten --episode must
    never put one episode's voice or shots under another's name)."""
    have = {str(f): jload(f).get("episode") or "S1E01" for f in files if f and Path(f).is_file()}
    ids = set(have.values()) | ({asked} if asked else set())
    if len(ids) > 1:
        raise SystemExit("ERROR these files are not of one episode" + (f" (--episode {asked})" if asked else "") + ": " + ", ".join(f"{Path(f).name} = {e}" for f, e in have.items()))
    return ids.pop() if ids else "S1E01"


def set_debug(a):
    global DEBUG
    DEBUG = bool(getattr(a, "debug", False))


def only_set(a):
    return set(x.strip() for x in a.only.split(",")) if getattr(a, "only", None) else None


def jload(p, default=None):
    p = Path(p)
    if not p.exists():
        if default is not None:
            return default
        raise SystemExit(f"missing file: {p}")
    return json.loads(p.read_text(encoding="utf-8"))


def jsave(p, d, dry=False):
    if dry:
        log("dry", "would write", p); return
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def need(tool):
    if not shutil.which(tool):
        raise SystemExit(f"{tool} not found on PATH (RULES C12: install FFmpeg 7.1.1 on the laptop)")


# ---------------- audio ----------------
def read_audio(path, sr=SR):
    """Any audio file → mono float32 numpy array at sr (decoded by ffmpeg)."""
    import numpy as np
    need("ffmpeg")
    r = subprocess.run(FF + ["-i", str(path), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.float32).copy()


def write_wav(path, x, sr=SR, dry=False):
    """mono float32 → 32-bit float WAV (format 3), written by hand (no extra library)."""
    import numpy as np
    if dry:
        log("dry", "would write", path); return
    x = np.asarray(x, dtype=np.float32)
    data = x.tobytes()
    hdr = b"RIFF" + struct.pack("<I", 36 + len(data)) + b"WAVE" + b"fmt " + struct.pack("<IHHIIHH", 16, 3, 1, sr, sr * 4, 4, 32) \
        + b"data" + struct.pack("<I", len(data))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(hdr + data)


def db(x):
    import numpy as np
    return float(20 * np.log10(max(float(x), 1e-12)))


def frame_db(x, sr=SR, hop=0.01):
    """RMS level per 10-ms frame (dBFS)."""
    import numpy as np
    n = max(1, int(sr * hop)); m = len(x) // n
    if m == 0:
        return np.array([db(np.sqrt(np.mean(x ** 2)) if len(x) else 0)])
    f = x[: m * n].reshape(m, n)
    return 20 * np.log10(np.maximum(np.sqrt(np.mean(f ** 2, axis=1)), 1e-12))


def voiced(x, sr=SR, thr=None, min_gap=None, hop=0.01):
    """Speech regions [[t0, t1], …] on a narration stem: frames above thr dBFS, gaps < min_gap closed."""
    thr = VAD_DB if thr is None else thr; min_gap = VAD_MIN_GAP if min_gap is None else min_gap
    L = frame_db(x, sr, hop) > thr
    regs, on = [], None
    for i, v in enumerate(L):
        if v and on is None:
            on = i
        if not v and on is not None:
            regs.append([on * hop, i * hop]); on = None
    if on is not None:
        regs.append([on * hop, len(L) * hop])
    out = []
    for r in regs:
        if out and r[0] - out[-1][1] < min_gap:
            out[-1][1] = r[1]
        else:
            out.append(r)
    return [[round(a, 3), round(b, 3)] for a, b in out]


def loud_measure(path, I=-14.0, TP=-1.5):
    """ffmpeg loudnorm analysis pass → dict with input_i, input_tp, input_lra, input_thresh, target_offset."""
    need("ffmpeg")
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", f"loudnorm=I={I}:TP={TP}:LRA=11:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    return json.loads(e[e.rindex("{"): e.rindex("}") + 1])


def loud_norm(src, dst, I=-14.0, TP=-1.5, margin=1.0):
    """Two-pass loudness (method of tools/m1b-host/loud.py, Measured 21 Nov 2026: −14.05 LUFS / −1.98 dBTP): gain + a 4×-oversampled
    limiter below TP − margin, re-aimed until within 0.1 LU, then loudnorm linear=true from the measured values. Returns a log dict."""
    m1 = loud_measure(src, I, TP)
    if not float(m1["input_i"]) > -70:
        raise SystemExit(f"{src}: silent or near-silent input ({m1['input_i']} LUFS) — nothing to normalise")
    gain = I - float(m1["input_i"]); ceil = TP - margin
    lim = str(dst) + ".lim.wav"
    for _ in range(4):
        subprocess.run(FF + ["-y", "-i", str(src), "-af", f"volume={gain:.2f}dB,aresample=192000,alimiter=limit={10 ** (ceil / 20):.5f}:attack=2:release=60:level=false,aresample={SR}",
                             "-c:a", "pcm_f32le", lim], check=True)
        m2 = loud_measure(lim, I, TP); miss = I - float(m2["input_i"])
        if abs(miss) < 0.1:
            break
        gain += miss
    af = (f"loudnorm=I={I}:TP={TP}:LRA=11:linear=true:measured_I={m2['input_i']}:measured_TP={m2['input_tp']}:measured_LRA={m2['input_lra']}:"
          f"measured_thresh={m2['input_thresh']}:offset={m2['target_offset']},aresample={SR}")
    subprocess.run(FF + ["-y", "-i", lim, "-af", af, "-c:a", "pcm_f32le", str(dst)], check=True)
    os.remove(lim)
    m3 = loud_measure(dst, I, TP)
    return {"pass1": {"I": float(m1["input_i"]), "TP": float(m1["input_tp"])}, "gain_db": round(gain, 2), "limiter_dbtp": ceil,
            "out": {"I": float(m3["input_i"]), "TP": float(m3["input_tp"]), "LRA": float(m3["input_lra"])}}


def loud_ok(m, I=-14.0, tol=0.5, tp_max=-1.0):
    i, tp = float(m["I"]), float(m["TP"])
    return abs(i - I) <= tol and tp <= tp_max


# ---------------- video ----------------
def probe(path):
    need("ffprobe")
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,r_frame_rate,nb_frames,duration:format=duration",
                        "-of", "json", str(path)], capture_output=True, text=True, encoding="utf-8", errors="replace", check=True)
    j = json.loads(r.stdout); v = next((s for s in j.get("streams", []) if s.get("codec_type") == "video"), {})
    num, den = (v.get("r_frame_rate") or "0/1").split("/")
    return {"width": v.get("width"), "height": v.get("height"), "fps": round(float(num) / float(den or 1), 3) if float(den or 1) else 0,
            "duration": float(j.get("format", {}).get("duration") or v.get("duration") or 0),
            "audio": any(s.get("codec_type") == "audio" for s in j.get("streams", []))}


def grab_frame(path, t, w=None):
    """One RGB frame at t s → numpy uint8 (H, W, 3)."""
    import numpy as np
    p = probe(path); W, H = p["width"], p["height"]
    r = subprocess.run(FF + ["-ss", f"{max(0.0, t):.3f}", "-i", str(path), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.uint8)[: W * H * 3].reshape(H, W, 3)


def tool_version(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
        return (r.stdout or r.stderr).strip().splitlines()[0][:120]
    except Exception:
        return None


def gpu_name():
    if shutil.which("nvidia-smi"):
        v = tool_version(["nvidia-smi", "--query-gpu=name,driver_version", "--format=csv,noheader"])
        if v:
            return v
    return "none (no NVIDIA GPU on this machine)"


def git_sha():
    return tool_version(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"])


# ---------------- text / time ----------------
def vtt_ts(t):
    t = max(0.0, float(t)); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h:02d}:{m:02d}:{s:06.3f}"


def yt_ts(t):
    t = int(max(0.0, float(t))); h, m, s = t // 3600, t % 3600 // 60, t % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


norm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower())
words_of = lambda text: re.findall(r"[A-Za-z0-9][A-Za-z0-9'’\-–]*", text)


# ---------------- files ----------------
def concat_line(p):
    """One ffmpeg concat-demuxer line for path p (a ' in the path is written as '\\'')."""
    return "file '" + Path(p).resolve().as_posix().replace("'", "'\\''") + "'\n"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def sha_text(*parts):
    h = hashlib.sha256()
    for p in parts:
        h.update(p if isinstance(p, bytes) else str(p).encode("utf-8"))
    return h.hexdigest()


def next_version(folder, pattern):
    """pattern with {v} (e.g. 'lesson-master-v{v}.mp4'): first NN (01, 02 …) whose file does not exist (H7: never overwrite)."""
    v = 1
    while (Path(folder) / pattern.format(v=f"{v:02d}")).exists():
        v += 1
    return f"{v:02d}"


def safe_target(path):
    """Refuse to overwrite a file (H7)."""
    if Path(path).exists():
        raise SystemExit(f"refusing to overwrite {path} (H7: bump the version)")
    return path


# ---------------- selftest ----------------
class Selftest:
    def __init__(self, name):
        self.name, self.bad, self.n = name, 0, 0
        self.tmp = Path(tempfile.mkdtemp(prefix=f"{name}-selftest-"))

    def check(self, label, ok, detail=""):
        self.n += 1; self.bad += (not ok)
        print(("PASS " if ok else "FAIL ") + label + ("" if ok else f"  {detail}"), flush=True)
        if not ok and os.environ.get("GITHUB_ACTIONS"):      # the run's public notes then name the failed check (the log needs a sign-in)
            print(f"::error title={self.name} selftest::" + f"{label}  {detail}"[:900].replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A"), flush=True)

    def done(self):
        shutil.rmtree(self.tmp, ignore_errors=True)
        print(f"{self.name} selftest {self.n - self.bad} / {self.n}", flush=True)
        sys.exit(1 if self.bad else 0)


def tone_words(spec, sr=SR, noise_db=-70.0, seed=7):
    """Synthetic narration: [[t0, t1, f_hz], …] tone bursts on a quiet noise floor (no real voice in the repo)."""
    import numpy as np
    dur = max(b for _, b, _ in spec) + 0.5
    rng = np.random.default_rng(seed)
    x = rng.normal(0, 10 ** (noise_db / 20), int(dur * sr)).astype(np.float32)
    for a, b, f in spec:
        i0, i1 = int(a * sr), int(b * sr); t = np.arange(i1 - i0) / sr
        env = np.minimum(1, np.minimum(t, (i1 - i0) / sr - t) / 0.01)
        x[i0:i1] += (0.3 * np.sin(2 * np.pi * f * t) * env).astype(np.float32)
    return x


if __name__ == "__main__":   # a library; --selftest checks the pure helpers (every script takes it, I5)
    if "--selftest" not in sys.argv:
        raise SystemExit("rtools.py is the shared helper library for tools/episode render tools; run --selftest")
    T = Selftest("rtools")
    T.check("words_of: a lone dash is not a word, '1.5' is two", words_of("a – b 1.5") == ["a", "b", "1", "5"], words_of("a – b 1.5"))
    T.check("vtt_ts / yt_ts", vtt_ts(61.25) == "00:01:01.250" and yt_ts(61.25) == "1:01", (vtt_ts(61.25), yt_ts(61.25)))
    T.check("concat_line escapes a quote", concat_line("it's.mp4").strip().endswith("it'\\''s.mp4'"), concat_line("it's.mp4"))
    T.check("loud_ok: −14 / −1.5 pass, TP −0.5 fails", loud_ok({"I": -14.1, "TP": -1.5}) and not loud_ok({"I": -14, "TP": -0.5}))
    T.done()
