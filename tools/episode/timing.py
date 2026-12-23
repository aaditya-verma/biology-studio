#!/usr/bin/env python3
"""Timing extractor (R1T, D-107 MM3/MM7; playbook §6b.2): word onsets for every spoken line → timings.json (docs/episode-spec.md §5).
Each line also gets `measured_s` = the length of its WAV, read the same way as mix.py: shots.py --timings cuts the picture by it.
Methods (R1 picks one and Measures it, C4 — `--compare` gives the drift between two):
  tts     the TTS engine's own word timings (Kokoro-style {"lines": {id: {"w": [[word, t0, t1], …]}}}) mapped onto the script words
  ctc     free local forced aligner: torchaudio wav2vec2 ASR base 960h (MIT) + torchaudio.functional.forced_align — laptop only,
          needs torch + torchaudio (e.g. apps/venv-parler); Indic Parler-TTS gives no timings, so this is the default for the Parler voice
  energy  no model: voiced regions on the line's WAV, words spread by letter count — approximate (`approx: true`), fallback + selftest
Usage:
  python tools/episode/timing.py --voice <render>/voice.json --method ctc --out <render>/timings.json [--only L01,L02b] [--preview] [--debug] [--dry-run]
  python tools/episode/timing.py --voice … --method tts --tts <kokoro timings.json> --out …
  python tools/episode/timing.py --compare A.json B.json            # mean / max |Δ onset| → A's `compare` (pipeline-reference §3 'drift' row)
  python tools/episode/timing.py --selftest
Script words come from voice.json `text` (the script line); the aligner hears `spoken` (after respelling) and maps back (difflib).
EDIT: CTC_DEVICE below."""
import difflib, json, sys
from pathlib import Path
import rtools as R

CTC_DEVICE = "cuda"   # EDIT: "cpu" if the GPU is busy


def map_words(text, toks, dur):
    """Script words of `text` ← timed tokens [[word, t0, t1], …] (a token may hold several words, e.g. a respelling); unmatched words are
    interpolated between their timed neighbours (same rule as tools/s1e01-animatic/timeline.py align())."""
    W = R.words_of(text); tk = []
    for w, s, e in toks:
        ps = w.split() or [w]; tot = sum(map(len, ps)) or 1; at = s
        for p in ps:
            d = (e - s) * len(p) / tot; tk.append((p, at, at + d)); at += d
    A = [R.norm(w) for w in W]; B = [R.norm(t[0]) for t in tk]; t = [None] * len(W)
    for i, j, n in difflib.SequenceMatcher(None, A, B, autojunk=False).get_matching_blocks():
        for k in range(n):
            t[i + k] = [tk[j + k][1], tk[j + k][2]]
    i = 0
    while i < len(W):
        if t[i] is None:
            j = i
            while j < len(W) and t[j] is None:
                j += 1
            s = t[i - 1][1] if i else (tk[0][1] if tk else 0.0); e = t[j][0] if j < len(W) else (tk[-1][2] if tk else dur)
            for k in range(i, j):
                t[k] = [s + (e - s) * (k - i) / (j - i), s + (e - s) * (k - i + 1) / (j - i)]
            i = j
        else:
            i += 1
    return [[w, round(a, 3), round(b, 3)] for w, (a, b) in zip(W, t)]


def energy_tokens(x, spoken, sr=R.SR):
    """Spread the spoken words over the voiced regions by letter count (approximate)."""
    regs = R.voiced(x, sr) or [[0.0, len(x) / sr]]
    W = R.words_of(spoken); L = [max(1, len(R.norm(w))) for w in W]; tot = sum(L) or 1
    span = sum(b - a for a, b in regs); out, acc = [], 0.0

    def at(v, start=False):   # position along the voiced time → real time (a start on a boundary opens the next region)
        for a, b in regs:
            if v < b - a - 1e-9 or (not start and v <= b - a + 1e-9):
                return a + v
            v -= b - a
        return regs[-1][1]
    if len(regs) == len(W):   # one voiced region per word: take them as they are
        return [[w, a, b] for w, (a, b) in zip(W, regs)]
    starts, v = [], 0.0       # region starts on the voiced-time axis: a word start near one snaps to it (pauses fall between words)
    for a, b in regs:
        starts.append(v); v += b - a
    bounds = [0.0]
    for n in L:
        bounds.append(bounds[-1] + span * n / tot)
    snap = 0.5 * span / max(1, len(W))
    for k in range(1, len(W)):
        near = min(starts, key=lambda s: abs(s - bounds[k]))
        if abs(near - bounds[k]) < snap and bounds[k - 1] < near < bounds[k + 1]:
            bounds[k] = near
    for k, w in enumerate(W):
        out.append([w, round(at(bounds[k], True), 3), round(at(bounds[k + 1]), 3)])
    return out


_CTC = {}


def ctc_tokens(path, spoken):
    """torchaudio forced alignment (wav2vec2 ASR base 960h, English letters). Laptop only. The model loads once per run."""
    import torch, torchaudio
    b = torchaudio.pipelines.WAV2VEC2_ASR_BASE_960H
    dev = CTC_DEVICE if torch.cuda.is_available() else "cpu"
    if "model" not in _CTC:
        _CTC["model"] = b.get_model().to(dev).eval()
    model = _CTC["model"]; labels = b.get_labels(); idx = {c: i for i, c in enumerate(labels)}
    x = R.read_audio(path, int(b.sample_rate))
    W = [w for w in R.words_of(spoken)]
    keep = [(w, "".join(c for c in w.upper() if c in idx and c not in "-|")) for w in W]
    keep = [(w, s) for w, s in keep if s]
    if not keep:
        return []
    with torch.inference_mode():
        em, _ = model(torch.from_numpy(x).unsqueeze(0).to(dev)); em = torch.log_softmax(em, dim=-1).cpu()
    tokens = []
    for k, (_, s) in enumerate(keep):
        tokens += [idx[c] for c in s] + ([idx["|"]] if k < len(keep) - 1 else [])
    al, sc = torchaudio.functional.forced_align(em, torch.tensor([tokens], dtype=torch.int32), blank=0)
    spans = torchaudio.functional.merge_tokens(al[0], sc[0])
    ratio = len(x) / b.sample_rate / em.shape[1]
    out, k, cur = [], 0, []
    for sp in spans:
        if labels[sp.token] == "|":
            if cur:
                out.append([keep[k][0], cur[0].start * ratio, cur[-1].end * ratio]); k += 1; cur = []
        else:
            cur.append(sp)
    if cur and k < len(keep):
        out.append([keep[k][0], cur[0].start * ratio, cur[-1].end * ratio])
    return [[w, round(a, 3), round(c, 3)] for w, a, c in out]


def extract(voice, method, tts=None, only=None, preview=False, base=None):
    lines, out = voice["lines"], {}
    ids = [i for i in lines if not only or i in only]
    if preview:
        ids = ids[:3]
    base = Path(base or ".")
    for lid in ids:
        L = lines[lid]; path = base / L["file"]; spoken = L.get("spoken", L["text"])
        if not path.is_file():
            raise SystemExit(f"{lid}: no voice file {path}")
        x = R.read_audio(path); size = len(x) / R.SR      # the WAV itself, as mix.py lays it (an engine's raw_s can be untrimmed)
        if not len(x):
            raise SystemExit(f"{lid}: {path} has no sound in it")
        if method == "tts":
            src = (tts or {}).get("lines", {}).get(lid)
            if not src:
                raise SystemExit(f"{lid}: no TTS timings for this line")
            toks, dur = src["w"], src.get("raw_s") or (src["w"][-1][2] if src["w"] else 0)
        else:
            dur = size
            toks = ctc_tokens(path, spoken) if method == "ctc" else energy_tokens(x, spoken)
        w = map_words(L["text"], toks, dur)
        out[lid] = {"cut": L.get("cut"), "w": w, "speech": [w[0][1], w[-1][2]] if w else [0, 0], "measured_s": round(size, 4), "approx": method == "energy"}
        R.log("timing", lid, len(w), "words", out[lid]["speech"])
    return {"spec": 1, **R.stamp(voice.get("episode")), "method": method, "tool": f"tools/episode/timing.py @ {R.git_sha()}", "lines": out}


def compare(A, B):
    d = []
    for lid, a in A["lines"].items():
        b = B["lines"].get(lid)
        if not b:
            continue
        for (wa, ta, _), (wb, tb, _) in zip(a["w"], b["w"]):
            if R.norm(wa) == R.norm(wb):
                d.append(abs(ta - tb))
    return {"a": A.get("method"), "b": B.get("method"), "words": len(d), "mean_abs_ms": round(1000 * sum(d) / len(d), 1) if d else None,
            "max_abs_ms": round(1000 * max(d), 1) if d else None}


def selftest():
    T = R.Selftest("timing")
    # 1. energy backend on tone bursts whose lengths follow the letter counts
    text = "Germ layers form early"
    spec, t = [], 0.2
    for w in R.words_of(text):
        d = 0.06 * len(w); spec.append([t, t + d, 220 + 40 * len(spec)]); t += d + 0.15
    x = R.tone_words(spec); toks = energy_tokens(x, text)
    err = max(abs(a[1] - s[0]) for a, s in zip(toks, spec))
    T.check("energy: onsets within 60 ms of truth", err < 0.06, f"max err {err:.3f}")
    x2 = R.tone_words([[0.2, 0.8, 300], [1.0, 1.6, 300]]); t2 = energy_tokens(x2, "germ layers form early")
    T.check("energy: 4 words over 2 regions stay inside speech", all(0.19 <= a <= 1.61 and 0.19 <= b <= 1.61 for _, a, b in t2) and t2[2][1] >= 0.99, t2)
    # 2. tts mapping: a respelled token covering two words + a missing word interpolated
    toks = [["Two", 0.0, 0.3], ["flat", 0.3, 0.6], ["noh toh", 0.7, 1.3], ["cells", 1.6, 2.0]]
    w = map_words("Two flat noh toh, cells", toks, 2.0)
    T.check("tts map: script words kept in order", [x[0] for x in w] == ["Two", "flat", "noh", "toh", "cells"], w)
    w = map_words("Two flat sheets of cells", [["Two", 0.0, 0.3], ["flat", 0.3, 0.6], ["cells", 1.6, 2.0]], 2.0)
    T.check("tts map: unmatched words interpolated between neighbours", 0.6 <= w[2][1] < w[3][1] < 1.6, w)
    # 3. end to end on a voice.json (energy), --only, dry-run writes nothing
    wav = T.tmp / "L01.wav"; R.write_wav(wav, x)
    voice = {"spec": 1, "voice": {}, "lines": {"L01": {"cut": "lesson", "file": "L01.wav", "text": text, "spoken": text},
                                               "L02": {"cut": "lesson", "file": "L01.wav", "text": text, "spoken": text}}}
    R.jsave(T.tmp / "voice.json", voice)
    j = extract(voice, "energy", only={"L01"}, base=T.tmp)
    T.check("extract: --only keeps one line", list(j["lines"]) == ["L01"], list(j["lines"]))
    T.check("extract: approx flag set for energy", j["lines"]["L01"]["approx"] is True)
    import subprocess
    out = T.tmp / "t.json"
    r = subprocess.run([sys.executable, __file__, "--voice", str(T.tmp / "voice.json"), "--method", "energy", "--out", str(out), "--dry-run"],
                       capture_output=True, text=True)
    T.check("cli --dry-run writes nothing", r.returncode == 0 and not out.exists(), r.stderr[-300:])
    r = subprocess.run([sys.executable, __file__, "--voice", str(T.tmp / "voice.json"), "--method", "energy", "--out", str(out)], capture_output=True, text=True)
    T.check("cli writes timings.json", r.returncode == 0 and out.exists(), r.stderr[-300:])
    # 4. line length (measured_s): the picture (shots.py) and the sound (mix.py) put every line at the same moment
    sys.path.insert(0, str(R.REPO / "tools/look-dev")); import mix as MX, shots as SH
    sc = R.jload(SH.EP / "script.json"); cut = "short"; v = {"lines": {}}
    for k, L in enumerate(sc["scripts"][cut]):
        f = T.tmp / f"{L['id']}.wav"; n = len(R.words_of(L["text"])); sr = 44100      # Parler's rate, not the mix's
        R.write_wav(f, R.tone_words([[0.1 + 0.3 * i, 0.3 + 0.3 * i, 300] for i in range(n)], sr=sr)[: int(sr * (0.3 * n + 0.2 + 0.0137 * k))], sr)
        v["lines"][L["id"]] = {"cut": cut, "file": f.name, "text": L["text"]}
    tts = {"lines": {i: {"w": [["x", 0.1, 0.3]], "raw_s": 99.0} for i in v["lines"]}}
    res, _ = MX.mix_cut(sc, v, cut, T.tmp, T.tmp, preview=True); want = {m["id"]: (m["start"], m["end"]) for m in res["lines"]}
    for method in ("energy", "tts"):
        tf = T.tmp / f"{method}.json"; R.jsave(tf, extract(v, method, tts, base=T.tmp))
        got = {ln["id"]: (ln["s"], ln["e"]) for s in SH.timeline(cut, tf) for ln in s["lines"]}
        off = max(abs(a - b) for i in want for a, b in zip(want[i], got[i]))
        T.check(f"line length ({method}): picture and sound agree on every line within 5 ms", got.keys() == want.keys() and off < 0.005, f"{off:.4f} s")
    # 5. whole frames: over every cut the picture stays within half a frame of the sound (shots are cut on the cut's timeline)
    for cut, ls in sc["scripts"].items():
        tf = T.tmp / f"{cut}-drift.json"
        R.jsave(tf, {"lines": {L["id"]: {"w": [], "measured_s": round(2 + (0.7137 * k) % 1.9, 4)} for k, L in enumerate(ls)}})
        f, off = 0, 0.0
        for s in SH.timeline(cut, tf):
            off = max(off, abs(f - s["start"] * SH.FPS)); f += SH.shot_info(cut, s["id"], tf)["frames"]; off = max(off, abs(f - s["end"] * SH.FPS))
        T.check(f"picture drift ({cut}): every shot starts and ends within half a frame of the sound", off <= 0.5 + 1e-6, f"{off:.2f} frames")
    # 6. compare
    A = {"method": "tts", "lines": {"L01": {"w": [["a", 0.0, 0.1], ["b", 0.5, 0.6]]}}}
    B = {"method": "ctc", "lines": {"L01": {"w": [["a", 0.02, 0.1], ["b", 0.44, 0.6]]}}}
    c = compare(A, B)
    T.check("compare: mean / max |Δ onset| in ms", c["mean_abs_ms"] == 40.0 and c["max_abs_ms"] == 60.0, c)
    try:
        import torchaudio  # noqa: F401
        print("NOTE ctc: torchaudio present — run `timing.py --method ctc` on a real line to Measure it (R1)")
    except Exception:
        print("SKIP ctc: torchaudio not installed here (laptop-only method; not counted)")
    T.done()


def main():
    ap = R.common_args(__doc__, "line ids")
    ap.add_argument("--voice"); ap.add_argument("--method", choices=["tts", "ctc", "energy"], default="ctc")
    ap.add_argument("--tts"); ap.add_argument("--out"); ap.add_argument("--compare", nargs=2)
    a = ap.parse_args(); R.set_debug(a)
    if a.selftest:
        return selftest()
    if a.compare:   # printed, and written into the first file's `compare` (spec §5) unless --dry-run
        A = R.jload(a.compare[0]); c = compare(A, R.jload(a.compare[1])); print(json.dumps(c, indent=1))
        A["compare"] = c; R.jsave(a.compare[0], A, a.dry_run); return
    if not a.voice or not a.out:
        ap.error("--voice and --out are required")
    voice = R.jload(a.voice)
    j = extract(voice, a.method, R.jload(a.tts) if a.tts else None, R.only_set(a), a.preview, Path(a.voice).parent)
    R.jsave(a.out, j, a.dry_run)
    print(f"timing: {len(j['lines'])} lines · method {a.method}" + (" · dry run" if a.dry_run else f" → {a.out}"))


if __name__ == "__main__":
    main()
