#!/usr/bin/env python3
"""Episode mix (R1T; D-107 idea-break rules, playbook §6b.1 + §7; RULES H6): narration + music + room tone → <cut>-mix.wav + mix.json
(docs/episode-spec.md §5). One cut at a time or all (--only lesson,general,short).
  narration  one WAV per line (voice.json), laid end to end: line start = previous start + its length + its script `hold`
             (or an explicit layout: --layout file {"lines": {id: start_s}}). Lines never overlap and are never cut.
  room tone  under the whole cut (a recorded file, looped, or seeded pink noise at ROOM_DB), so a pause is never digital silence.
  music      optional cues {"cues": [{file, start, gain_db, resolves: [s from cue start], fade_out}]}; ducked DUCK_DB under speech and held
             at the ducked level across every idea break (sustained — no swell, no drop-out); a cue may start, end or resolve near a
             break only at a segment end (never a cadence mid-segment).
  checks     per idea break (from the mix, not the plan): narration gap ≥ 1.5 s, no speech within ±0.3 s of the pause point
             (pause_at = gap end − 0.3 s, the builder's rule, D-108 d), room tone ≥ 300 ms, music rule above, no word across the
             pause (timings.json if given; the next word may be timed up to WORD_TOL before its sound). Loudness: two-pass to −14 LUFS, true peak target −1.5 dBTP, pass if ≤ −1 dBTP (H6).
Usage: python tools/episode/mix.py --voice <render>/voice.json --out <render> [--script content/E/episodes/S1E01/script.json]
         [--timings timings.json] [--music cues.json] [--room-tone room.wav] [--layout layout.json] [--only lesson] [--preview] [--debug] [--dry-run]
       python tools/episode/mix.py --selftest
--preview skips the loudness passes (fast check of placement + break rules). Exit 1 on any error. EDIT: limits below."""
import json, sys
from pathlib import Path
import rtools as R

BREAK_HOLD = 1.5      # EDIT: idea break: narration gap ≥ this (s) (D-107)
QUIET = 0.3           # EDIT: no speech within ± this of the pause point (s)
WORD_TOL = 0.1        # EDIT: the word after a break may be timed up to this before its measured sound (s; aligners run early; = the C4 drift limit)
ROOM_MIN_MS = 300     # EDIT: room tone in the gap ≥ this (ms)
ROOM_DB = -62.0       # EDIT: generated room tone level (dBFS RMS)
DUCK_DB = 12.0        # EDIT: music duck under speech (dB)
MUSIC_GUARD = 1.0     # EDIT: no cue start/end/resolve within ± this of a mid-segment pause (s)
SILENT_DB = -90.0     # EDIT: below this a 10-ms frame is digital silence
LUFS, TP_TARGET, TP_MAX = -14.0, -1.5, -1.0   # EDIT: H6
EPISODES = R.REPO / "content/E/episodes"; DEFAULT_SCRIPT = EPISODES / "S1E01/script.json"


def pink(n, level_db, seed=11):
    import numpy as np
    rng = np.random.default_rng(seed); w = rng.normal(0, 1, n)
    f = np.fft.rfft(w); k = np.arange(len(f)); k[0] = 1; f = f / np.sqrt(k); x = np.fft.irfft(f, n)
    x = x / (np.sqrt(np.mean(x ** 2)) + 1e-12) * 10 ** (level_db / 20)
    return x.astype(np.float32)


def smooth_gain(mask, sr, attack=0.15, release=0.5, lo=0.0, hi=1.0):
    """0/1 per-sample mask → gain curve (linear ramps; attack toward duck, release back)."""
    import numpy as np
    g = np.empty(len(mask), dtype=np.float32); cur = hi
    da, dr = (hi - lo) / max(1, attack * sr), (hi - lo) / max(1, release * sr)
    for i, m in enumerate(mask):          # plain loop on a 100-Hz control signal (see caller), cheap
        cur = max(lo, cur - da) if m else min(hi, cur + dr); g[i] = cur
    return g


def mix_cut(script, voice, cut, base, out, music=None, room=None, layout=None, timings=None, preview=False, dry=False):
    import numpy as np
    sr = R.SR; lines = script["scripts"][cut]; errs, warns = [], []
    ids = [L["id"] for L in lines]
    missing = [i for i in ids if i not in voice["lines"]]
    if missing:
        return {"cut": cut, "errors": [f"no voice for lines {missing[:6]}"]}, None
    wav = {i: R.read_audio(Path(base) / voice["lines"][i]["file"]) for i in ids}
    starts, t = {}, 0.0
    lay = (layout or {}).get("lines", {})
    for L in lines:
        starts[L["id"]] = float(lay.get(L["id"], t)); t = starts[L["id"]] + len(wav[L["id"]]) / sr + float(L.get("hold", 0.4))
    order = sorted(ids, key=lambda i: starts[i])
    if order != ids:
        errs.append("layout reorders lines")
    for a, b in zip(ids, ids[1:]):
        if starts[a] + len(wav[a]) / sr > starts[b] + 1e-3:
            errs.append(f"{a} overlaps {b} ({starts[a] + len(wav[a]) / sr:.2f} > {starts[b]:.2f})")
    dur = max(starts[i] + len(wav[i]) / sr for i in ids) + float(lines[-1].get("hold", 0.4))
    n = int(dur * sr) + 1
    N = np.zeros(n, np.float32)
    for i in ids:
        s = int(starts[i] * sr); N[s: s + len(wav[i])] += wav[i][: n - s]
    # room tone
    if room is not None:
        reps = int(np.ceil(n / max(1, len(room)))); Rt = np.tile(room, reps)[:n]
    else:
        Rt = pink(n, ROOM_DB)
    # idea breaks, measured on the narration stem
    vo = R.voiced(N, sr)
    ideas = (script.get("ideas") or {}).get(cut, [])
    seg = {L["id"]: L.get("seg") for L in lines}
    nxt = {a: b for a, b in zip(ids, ids[1:])}
    wordspan = []
    if timings:
        for i in ids:
            for w, a, b in timings.get("lines", {}).get(i, {}).get("w", []):
                wordspan.append((starts[i] + a, starts[i] + b, i, w))
    brk = []
    for k, I in enumerate(ideas):
        rec = {"id": I["id"], "to": I["to"], "break_planned": I.get("_break"), "segment_end": False}
        if k == len(ideas) - 1:
            rec["last"] = True; brk.append(rec); continue
        to, nx = I["to"], nxt.get(I["to"])
        if to not in starts or not nx:
            errs.append(f"{I['id']}: line {to} not in the cut"); brk.append(rec); continue
        rec["segment_end"] = seg.get(to) != seg.get(nx)
        hold = next(float(L.get("hold", 0.4)) for L in lines if L["id"] == to)
        if hold < BREAK_HOLD:
            errs.append(f"{I['id']}: hold after {to} is {hold} s < {BREAK_HOLD} s")
        end_to, st_nx = starts[to] + len(wav[to]) / sr, starts[nx]
        before = [r for r in vo if r[0] < st_nx - 1e-3]; after = [r for r in vo if r[0] >= st_nx - 1e-3]
        g0 = before[-1][1] if before else starts[to]; g1 = after[0][0] if after else dur
        pause = round(g1 - QUIET, 3)
        rec.update({"gap": [round(g0, 3), round(g1, 3)], "pause_at": pause})
        if g1 - g0 < BREAK_HOLD:
            errs.append(f"{I['id']}: narration gap {g1 - g0:.2f} s < {BREAK_HOLD} s")
        if pause - g0 < QUIET - 1e-3:
            errs.append(f"{I['id']}: speech {pause - g0:.2f} s before the pause (< {QUIET} s)")
        for a, b, li, w in wordspan:
            if a - QUIET + WORD_TOL < pause < b + QUIET:      # after the pause: the sound itself is already QUIET away (pause = gap end − QUIET)
                errs.append(f"{I['id']}: word '{w}' ({li}) too close to the pause ({a:.2f}–{b:.2f} s, pause {pause:.2f} s) — mid-phrase"); break
        brk.append(rec)
    # music
    M = np.zeros(n, np.float32); mus = []
    if music:
        ctl = 100; m = int(dur * ctl) + 1; mask = np.zeros(m, bool)
        for a, b in vo:
            mask[int(a * ctl): int(b * ctl) + 1] = True
        for r in brk:
            if "gap" in r:
                mask[int(r["gap"][0] * ctl): int(r["gap"][1] * ctl) + 1] = True   # sustained at the duck level across the break
        lo = 10 ** (-DUCK_DB / 20); g = smooth_gain(mask, ctl, lo=lo)
        G = np.interp(np.arange(n) / sr, np.arange(m) / ctl, g).astype(np.float32)
        for c in music.get("cues", []):
            x = R.read_audio(Path(music.get("_base", ".")) / c["file"]); s = int(float(c["start"]) * sr)
            x = x[: max(0, n - s)] * 10 ** (float(c.get("gain_db", -18)) / 20)
            fo = float(c.get("fade_out", 0))
            if fo:
                k = int(fo * sr); x[-k:] *= np.linspace(1, 0, min(k, len(x)), dtype=np.float32)[-len(x[-k:]):]
            M[s: s + len(x)] += x
            c_end = float(c["start"]) + len(x) / sr
            events = [("start", float(c["start"])), ("end", c_end)] + [("resolve", float(c["start"]) + float(v)) for v in c.get("resolves", [])]
            mus.append({"file": c["file"], "start": c["start"], "end": round(c_end, 3), "gain_db": c.get("gain_db", -18), "resolves": c.get("resolves", [])})
            for r in brk:
                if "pause_at" in r and not r["segment_end"]:
                    g0, g1 = r.get("gap", [r["pause_at"], r["pause_at"]])   # the whole held gap, not just pause_at (G-Learn r2)
                    for kind, at in events:
                        if g0 - MUSIC_GUARD <= at <= g1 + MUSIC_GUARD and not (kind == "start" and at < 0.5) and not (kind == "end" and at >= dur - 0.5):
                            errs.append(f"{r['id']}: music {kind} at {at:.2f} s within {MUSIC_GUARD} s of a mid-segment pause (gap {g0:.2f}–{g1:.2f} s) — never a cadence")
        M *= G
    mixed = N + Rt + M
    # per-break measures on the mix
    fdb = R.frame_db(mixed, sr); ndb = R.frame_db(N, sr); mdb = R.frame_db(M, sr) if music else None
    for r in brk:
        if "gap" not in r:
            continue
        a, b = int(r["gap"][0] * 100), int(r["gap"][1] * 100)
        ok = [(fdb[i] > SILENT_DB and ndb[i] < R.VAD_DB) for i in range(a, min(b, len(fdb)))]
        r["room_tone_ms"] = int(10 * sum(ok)); r["room_tone_dbfs"] = round(float(np.median(fdb[a:b])) if b > a else -120.0, 1)
        if r["room_tone_ms"] < ROOM_MIN_MS:
            errs.append(f"{r['id']}: room tone {r['room_tone_ms']} ms < {ROOM_MIN_MS} ms")
        p = int(r["pause_at"] * 100)
        under = music and mus and any(m_["start"] < r["pause_at"] < m_["end"] for m_ in mus)   # null when no cue plays here
        r["music_db"] = round(float(mdb[min(p, len(mdb) - 1)]), 1) if under else None
        if under and r["music_db"] < SILENT_DB:
            errs.append(f"{r['id']}: music drops out at the pause")
    peak = float(np.max(np.abs(mixed))) if n else 0
    res = {"spec": 1, **R.stamp(voice.get("episode")), "cut": cut, "sr": sr, "dur_s": round(dur, 3),
           "lines": [{"id": i, "start": round(starts[i], 3), "end": round(starts[i] + len(wav[i]) / sr, 3)} for i in ids],
           "ideas": brk, "music": mus, "room_tone": "file" if room is not None else f"pink noise {ROOM_DB} dBFS (seeded)",
           "premix_peak_dbfs": round(R.db(peak), 1), "loudness": None, "preview": preview, "errors": errs, "warnings": warns,
           "tool": f"tools/episode/mix.py @ {R.git_sha()}"}
    return res, mixed


def run(script, voice, base, outdir, cuts, music=None, room_path=None, layout=None, timings=None, preview=False, dry=False):
    room = R.read_audio(room_path) if room_path else None
    allres = {}
    for cut in cuts:
        res, mixed = mix_cut(script, voice, cut, base, outdir, music, room, layout, timings, preview, dry)
        if mixed is not None and not dry:
            out = Path(outdir) / f"{cut}-mix.wav"
            if preview:
                R.write_wav(out, mixed)
            else:
                pre = Path(outdir) / f"{cut}-premix.wav"; R.write_wav(pre, mixed)
                lg = R.loud_norm(pre, out, LUFS, TP_TARGET); pre.unlink()
                res["loudness"] = lg["out"] | {"gain_db": lg["gain_db"], "limiter_dbtp": lg["limiter_dbtp"]}
                if not R.loud_ok(lg["out"], LUFS, 0.5, TP_MAX):
                    res["errors"].append(f"loudness {lg['out']} misses −14 ±0.5 LUFS / TP ≤ {TP_MAX} dBTP")
            res["file"] = out.name
            R.jsave(Path(outdir) / f"{cut}-mix.json", res)
        allres[cut] = res
        R.log("mix", cut, json.dumps({k: res.get(k) for k in ("dur_s", "loudness", "errors")}))
    return allres


def selftest():
    import numpy as np, subprocess
    T = R.Selftest("mix"); d = T.tmp
    # three lines: L1 (seg A) | idea break | L2 (seg A) | idea break (segment end) | L3 (seg B)
    for i, f in (("L1", 300), ("L2", 360), ("L3", 420)):
        R.write_wav(d / f"{i}.wav", R.tone_words([[0.05, 1.2, f], [1.3, 2.0, f]], noise_db=-120))
    voice = {"lines": {i: {"cut": "lesson", "file": f"{i}.wav", "text": "one two"} for i in ("L1", "L2", "L3")}}
    script = {"scripts": {"lesson": [dict(id="L1", seg="A", hold=2.0), dict(id="L2", seg="A", hold=2.0), dict(id="L3", seg="B", hold=1.0)]},
              "ideas": {"lesson": [dict(id="X.L.i01", to="L1", _break=3.8), dict(id="X.L.i02", to="L2", _break=8.0), dict(id="X.L.i03", to="L3")]}}
    res, mixed = mix_cut(script, voice, "lesson", d, d)
    b = res["ideas"][0]
    T.check("clean mix: no errors", not res["errors"], res["errors"])
    T.check("pause_at = measured gap end − 0.3 s", abs(b["pause_at"] - (b["gap"][1] - 0.3)) < 1e-6 and abs(b["gap"][1] - res["lines"][1]["start"] - 0.05) < 0.02, b)
    T.check("room tone fills the gap (≥ 300 ms, never digital silence)", b["room_tone_ms"] >= 1500 and b["room_tone_dbfs"] > SILENT_DB, b)
    T.check("segment end flagged on the second break", res["ideas"][1]["segment_end"] and not b["segment_end"], res["ideas"][:2])
    s2 = json.loads(json.dumps(script)); s2["scripts"]["lesson"][0]["hold"] = 1.0
    r2, _ = mix_cut(s2, voice, "lesson", d, d)
    T.check("short hold at an idea end → error", any("hold after L1" in e for e in r2["errors"]), r2["errors"])
    r3, _ = mix_cut(script, voice, "lesson", d, d, layout={"lines": {"L1": 0.0, "L2": 1.0, "L3": 9.0}})
    T.check("overlapping layout → error (lines never cut)", any("overlaps" in e for e in r3["errors"]), r3["errors"])
    # music: a pad with a resolve at the first (mid-segment) pause → error; at the segment-end pause → fine
    R.write_wav(d / "pad.wav", (0.2 * np.sin(2 * np.pi * 110 * np.arange(int(14 * R.SR)) / R.SR)).astype(np.float32))
    p1 = res["ideas"][0]["pause_at"]; p2 = res["ideas"][1]["pause_at"]
    m_bad = {"_base": str(d), "cues": [{"file": "pad.wav", "start": 0.0, "gain_db": -12, "resolves": [p1]}]}
    r4, _ = mix_cut(script, voice, "lesson", d, d, music=m_bad)
    T.check("music resolve at a mid-segment pause → error", any("never a cadence" in e for e in r4["errors"]), r4["errors"])
    g0 = res["ideas"][0]["gap"][0]
    r4b, _ = mix_cut(script, voice, "lesson", d, d, music={"_base": str(d), "cues": [{"file": "pad.wav", "start": 0.0, "gain_db": -12, "resolves": [g0 + 0.2]}]})
    T.check("music resolve early in the held gap (far from pause_at) → error", any("never a cadence" in e for e in r4b["errors"]), (g0, p1, r4b["errors"]))
    m_ok = {"_base": str(d), "cues": [{"file": "pad.wav", "start": 0.0, "gain_db": -12, "resolves": [p2]}]}
    r5, mx5 = mix_cut(script, voice, "lesson", d, d, music=m_ok)
    T.check("music resolve at a segment end → allowed", not r5["errors"], r5["errors"])
    T.check("music sustained (not dropped) across the break", r5["ideas"][0]["music_db"] is not None and abs(r5["ideas"][0]["music_db"] - (-29.0 - DUCK_DB)) < 1.5, r5["ideas"][0])
    tm = {"lines": {"L1": {"w": [["one", 0.05, 1.2], ["two", 1.3, 4.0]]}}}
    r6, _ = mix_cut(script, voice, "lesson", d, d, timings=tm)
    T.check("a word across the pause (timings) → error", any("mid-phrase" in e for e in r6["errors"]), r6["errors"])
    near = lambda e: mix_cut(script, voice, "lesson", d, d, timings={"lines": {"L2": {"w": [["one", 0.05 - e, 1.2], ["two", 1.3, 2.0]]}}})[0]["errors"]  # noqa: E731
    T.check("a word timed 0–80 ms before its sound (aligner) → no error", not near(0.005) and not near(0.02) and not near(0.08), (near(0.005), near(0.08)))
    T.check("a word timed 150 ms before its sound → error", any("mid-phrase" in e for e in near(0.15)), near(0.15))
    # full run with loudness + dry run
    R.jsave(d / "voice.json", voice); R.jsave(d / "script.json", script)
    out = d / "o"; out.mkdir()
    r = subprocess.run([sys.executable, __file__, "--voice", str(d / "voice.json"), "--script", str(d / "script.json"), "--out", str(out), "--only", "lesson", "--dry-run"],
                       capture_output=True, text=True)
    T.check("cli --dry-run writes nothing", r.returncode == 0 and not any(out.iterdir()), r.stdout[-300:] + r.stderr[-300:])
    r = subprocess.run([sys.executable, __file__, "--voice", str(d / "voice.json"), "--script", str(d / "script.json"), "--out", str(out), "--only", "lesson"],
                       capture_output=True, text=True)
    j = R.jload(out / "lesson-mix.json", {})
    L = j.get("loudness") or {}
    T.check("loudness −14 ±0.5 LUFS, TP ≤ −1 dBTP on the mix (H6)", r.returncode == 0 and L and R.loud_ok(L), (L, r.stderr[-300:]))
    T.done()


def main():
    ap = R.common_args(__doc__, "cuts: lesson,general,short")
    ap.add_argument("--voice"); ap.add_argument("--out"); ap.add_argument("--episode", help="default: the voice's, else S1E01"); ap.add_argument("--script")
    ap.add_argument("--timings"); ap.add_argument("--music"); ap.add_argument("--room-tone"); ap.add_argument("--layout")
    a = ap.parse_args(); R.set_debug(a)
    if a.selftest:
        return selftest()
    if not a.voice or not a.out:
        ap.error("--voice and --out are required")
    a.episode = R.episode_of(a.episode, a.voice, a.timings)
    script = R.jload(a.script or EPISODES / a.episode / "script.json"); voice = R.jload(a.voice)
    cuts = sorted(R.only_set(a)) if a.only else list(script["scripts"])
    music = R.jload(a.music) if a.music else None
    if music:
        music["_base"] = str(Path(a.music).parent)
    res = run(script, voice, Path(a.voice).parent, a.out, cuts, music, a.room_tone, R.jload(a.layout) if a.layout else None,
              R.jload(a.timings) if a.timings else None, a.preview, a.dry_run)
    bad = 0
    for cut, r in res.items():
        print(f"mix {cut}: {r.get('dur_s')} s · loudness {r.get('loudness')} · {len(r.get('errors', []))} errors" + (" · dry run" if a.dry_run else ""))
        for e in r.get("errors", []):
            print("  ERROR", e)
        bad += bool(r.get("errors"))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
