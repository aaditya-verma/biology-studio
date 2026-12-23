#!/usr/bin/env python3
"""Final narration — Indic Parler-TTS speaker Mary (the owner's pick, D-138; S1E01's first takes were Thoma, D-045). One WAV per spoken line + voice.json
(docs/episode-spec.md §5: model, speaker, description, seed, dtype, library versions, respellings — H7 'voice version').
Runs ONLY on the laptop, from apps\\venv-parler (torch 2.6 cu124, transformers 4.46.1, parler_tts 0.2.2) on the fp16 copy
models\\indic-parler-tts-fp16 (the fp32 file crashes the safetensors mmap on Laptop 1). ~20 s per Lesson line on the GTX 1060:
run it through tools/live/live.py (RULES I9). The model is gated (owner's HF account) and never enters the repo (F4, I8 (2)).
Fixed description + fixed seed per render so the voice holds. No IPA dictionary: a wrong term is fixed by respelling it in the
voice text — respellings live in content/E/episodes/<ep>/respell.json ({"term": "respelling"}, whole words, case-insensitive),
never in the script text (captions and labels keep the real word).
Pauses (SPM, 19 Dec 2026): Parler ignores punctuation pauses, so a respelling may carry `[pause]` or `[pause 600]` (ms) markers. The
line is then spoken in parts (same seed + description), the silence at the joins trimmed, and exactly that many ms of silence put
between them. voice.json keeps `spoken` WITHOUT markers (timing.py aligns it) plus `spoken_marked` and `pauses_ms` (H7).
Usage (laptop):  apps\\venv-parler\\Scripts\\python tools\\episode\\voice_parler.py --out <render> [--model models\\indic-parler-tts-fp16]
                   [--only L01,L02b] [--preview (first 3 lines per cut)] [--seed N] [--debug] [--dry-run (print the spoken text)]
                   [--no-pauses (speak each line in one take, markers ignored — to compare)]
                 python tools/episode/voice_parler.py --selftest      (stub synth; no torch needed)
Then: timing.py --method ctc (Parler gives no word timings) → mix.py → captions.py → chapters.py → renditions.py → render_check.py.
EDIT: DESCRIPTION, SEED, SPEAKER below — the exact description of the published S1E01 cuts (their voice.json)."""
import platform, re, sys, time
from pathlib import Path
import rtools as R

SPEAKER = "Mary"                                                                      # EDIT: D-138
DESCRIPTION = ("Mary speaks at a moderate pace with a clear, warm and confident tone. "
               "The recording is very clear, close-sounding, with no background noise.")   # EDIT: word for word as in S1E01's published voice.json
SEED = 1234                                                                           # EDIT: fixed per render (H7)
MODEL = "models/indic-parler-tts-fp16"                                                # EDIT: relative to Studio home
WPM_WARN = (120, 165)                                                                 # EDIT: outside → listen for dropped / rushed words
PAUSE_DEFAULT_MS = 350                                                                # EDIT: a bare [pause]
PAUSE_RANGE_MS = (100, 1500)                                                          # EDIT: allowed [pause N]; outside → error
PART_WPM_WARN = (90, 220)                                                             # EDIT: a part outside → listen (dropped words / babble)
JOIN_TRIM_DB = -40                                                                    # EDIT: below peak = silence trimmed at a join
JOIN_WIN_S = 0.01                                                                     # EDIT: RMS window for the join trim (s)
JOIN_PAD_S = 0.03                                                                     # EDIT: speech tail kept past the last loud sample
PAUSE_RE = re.compile(r"\[pause(?:\s+(\d+))?\]", re.I)
DEFAULT_EP = "S1E01"
SPOKEN_KINDS_SKIP = set()   # every line is spoken in S1E01 (cold open, primer, Checks, end card)


def respell(text, table):
    for term in sorted(table, key=len, reverse=True):
        text = re.sub(r"(?<![\w])" + re.escape(term) + r"(?![\w])", table[term], text, flags=re.I)
    return text


def split_pauses(spoken):
    """'A. [pause 600] B.' → (['A.', 'B.'], [600]); clean text = the parts joined by a space. A marker at either end, two in a row,
    or a length outside PAUSE_RANGE_MS raises ValueError (a typo must not reach the voice)."""
    parts, gaps, pos = [], [], 0
    for m in PAUSE_RE.finditer(spoken):
        parts.append(spoken[pos:m.start()].strip()); pos = m.end()
        ms = int(m.group(1)) if m.group(1) else PAUSE_DEFAULT_MS
        if not PAUSE_RANGE_MS[0] <= ms <= PAUSE_RANGE_MS[1]:
            raise ValueError(f"[pause {ms}] outside {PAUSE_RANGE_MS[0]}–{PAUSE_RANGE_MS[1]} ms")
        gaps.append(ms)
    parts.append(spoken[pos:].strip())
    if any(not p for p in parts):
        raise ValueError(f"empty part around a [pause] marker: {spoken!r}")
    if "[" in "".join(parts) and re.search(r"\[\s*pause", " ".join(parts), re.I):
        raise ValueError(f"malformed [pause] marker: {spoken!r}")
    return parts, gaps


def join_trim(x, sr, head=True, tail=True):
    """Trim the silence at a join (only the inner edges; a line keeps its own lead-in and tail-out)."""
    import numpy as np
    if not len(x):
        return x
    hop = max(1, int(JOIN_WIN_S * sr)); n = len(x) // hop
    if n < 1:
        return x
    rms = np.sqrt(np.mean(np.square(x[:n * hop].astype(np.float64)).reshape(n, hop), axis=1))   # windows, not samples: a noise spike is not speech
    loud = np.flatnonzero(rms > float(rms.max()) * 10 ** (JOIN_TRIM_DB / 20))
    if not len(loud):
        return x
    pad = int(JOIN_PAD_S * sr)
    a = max(0, loud[0] * hop - pad) if head else 0
    b = min(len(x), (loud[-1] + 1) * hop + pad) if tail else len(x)
    return x[a:b]


def speak(synth, spoken, desc, seed, pauses=True):
    """One take, or parts + exact silences when the text holds [pause] markers. → (audio, sr, clean spoken, pauses_ms, part warnings)"""
    import numpy as np
    parts, gaps = split_pauses(spoken)
    clean = " ".join(parts)
    if not pauses or not gaps:
        audio, sr = synth(clean, desc, seed); return audio, sr, clean, [], []
    out, sr, warns = [], None, []
    for i, p in enumerate(parts):
        a, r = synth(p, desc, seed)
        if sr is not None and r != sr:
            raise ValueError(f"parts at different rates ({sr} vs {r})")
        sr = r; a = np.asarray(a, dtype=np.float32)
        a = join_trim(a, sr, head=i > 0, tail=i < len(parts) - 1)
        pw = len(R.words_of(p)) * 60 / max(0.1, len(a) / sr)
        R.log("voice", f"part {i + 1}/{len(parts)} {len(a) / sr:.2f} s ~{pw:.0f} wpm: {p}")
        if not PART_WPM_WARN[0] <= pw <= PART_WPM_WARN[1]:
            warns.append(f"part {i + 1} '{p}': {pw:.0f} wpm — listen for dropped words or babble")
        out.append(a)
        if i < len(gaps):
            out.append(np.zeros(int(round(gaps[i] / 1000 * sr)), np.float32))
    return np.concatenate(out), sr, clean, gaps, warns


class Parler:
    def __init__(self, model_path, desc_tok=None, debug=False):
        import torch
        from parler_tts import ParlerTTSForConditionalGeneration
        from transformers import AutoTokenizer
        import transformers, parler_tts
        self.torch = torch; self.dev = "cuda" if torch.cuda.is_available() else "cpu"
        dtype = torch.float16 if self.dev == "cuda" else torch.float32
        self.model = ParlerTTSForConditionalGeneration.from_pretrained(model_path, torch_dtype=dtype).to(self.dev)
        self.tok = AutoTokenizer.from_pretrained(model_path)
        self.dtok = AutoTokenizer.from_pretrained(desc_tok or self.model.config.text_encoder._name_or_path)
        self.sr = self.model.config.sampling_rate
        self.versions = {"torch": torch.__version__, "transformers": transformers.__version__, "parler_tts": getattr(parler_tts, "__version__", "?"),
                         "cuda": torch.version.cuda, "device": self.dev, "dtype": str(dtype).replace("torch.", "")}

    def __call__(self, text, description, seed):
        t = self.torch
        d = self.dtok(description, return_tensors="pt").to(self.dev); p = self.tok(text, return_tensors="pt").to(self.dev)
        t.manual_seed(seed)
        if self.dev == "cuda":
            t.cuda.manual_seed_all(seed)
        with t.inference_mode():
            g = self.model.generate(input_ids=d.input_ids, attention_mask=d.attention_mask, prompt_input_ids=p.input_ids,
                                    prompt_attention_mask=p.attention_mask)
        return g.to(t.float32).cpu().numpy().squeeze(), self.sr


def run(script, out, synth=None, versions=None, model_path=MODEL, table=None, only=None, preview=False, seed=SEED, desc=DESCRIPTION, dry=False,
        pauses=True):
    out = Path(out); table = table or {}
    vp = out / "voice.json"
    voice = R.jload(vp, {}) if vp.exists() else {}
    if voice.get("lines") and (voice.get("episode") or "S1E01") != (script.get("episode") or "S1E01"):
        raise SystemExit(f"ERROR {vp} holds the voice of {voice.get('episode') or 'S1E01'}, not {script.get('episode') or 'S1E01'}: use another --out")
    voice.setdefault("lines", {}); voice.update(R.stamp(script.get("episode")))
    voice["spec"] = 1
    voice["voice"] = {"model": "ai4bharat/indic-parler-tts (fp16 copy)", "model_path": str(model_path), "speaker": SPEAKER, "description": desc,
                      "seed": seed, "dtype": (versions or {}).get("dtype"), "versions": versions or {},
                      "note": "top level = the last run; each line keeps its own seed + description_sha", "respell": table, "python": platform.python_version(),
                      "tool": f"tools/episode/voice_parler.py @ {R.git_sha()}"}
    warns, n = [], 0
    for cut, lines in script["scripts"].items():
        todo = [L for L in lines if (not only or L["id"] in only) and L.get("kind") not in SPOKEN_KINDS_SKIP]
        if preview:
            todo = todo[:3]
        for L in todo:
            marked = respell(L["text"], table)
            split_pauses(marked)          # a bad marker stops the run before any synth (also in --dry-run)
            if dry:
                print(f"{L['id']:6} {cut:8} {marked}"); continue
            t0 = time.time(); audio, sr, spoken, gaps, pwarn = speak(synth, marked, desc, seed, pauses)
            warns += [f"{L['id']}: {x}" for x in pwarn]
            f = f"voice/{L['id']}.wav"; R.write_wav(out / f, audio, sr)
            dur = len(audio) / sr; wpm = len(R.words_of(L["text"])) * 60 / max(0.1, dur)
            voice["lines"][L["id"]] = {"cut": cut, "file": f, "sr": sr, "dur_s": round(dur, 3), "text": L["text"], "spoken": spoken,
                                       "seed": seed, "description_sha": R.sha_text(desc)[:12], "model_path": str(model_path),
                                       "synth_s": round(time.time() - t0, 1), "wpm_rough": round(wpm)}
            if gaps:
                voice["lines"][L["id"]].update(spoken_marked=marked, pauses_ms=gaps)
            if not WPM_WARN[0] <= wpm <= WPM_WARN[1]:
                warns.append(f"{L['id']}: {wpm:.0f} wpm (whole file) — listen for dropped or rushed words")
            n += 1; print(f"{L['id']:6} {dur:5.1f} s  ~{wpm:.0f} wpm" + (f"  pauses {gaps} ms" if gaps else "") + f"  ({time.time() - t0:.0f} s)", flush=True)
    if not dry:
        voice["warnings"] = warns; R.jsave(vp, voice)
    return n, warns


def selftest():
    import numpy as np, subprocess
    T = R.Selftest("voice_parler"); d = T.tmp
    T.check("respell: whole words, case-insensitive, longest first", respell("The Notochord and notochordal node.", {"notochord": "noh-toh-cord", "node": "nohd"})
            == "The noh-toh-cord and notochordal nohd.", respell("The Notochord and notochordal node.", {"notochord": "noh-toh-cord", "node": "nohd"}))
    script = {"scripts": {"lesson": [{"id": f"L{i}", "text": "Germ layers are three sheets of cells today."} for i in range(1, 6)],
                          "short": [{"id": "R1", "text": "The notochord is a rod."}]}}
    calls = []
    def stub(text, desc, seed):
        calls.append((text, desc, seed)); n = len(R.words_of(text))
        sr = 44100; return (0.1 * np.sin(np.arange(int(sr * n * 0.42)) * 0.05)).astype(np.float32), sr
    n, w = run(script, d, stub, {"stub": "1"}, table={"notochord": "noh-toh-cord"}, preview=True)
    vj = R.jload(d / "voice.json")
    T.check("--preview: first 3 lines per cut", n == 4 and sorted(vj["lines"]) == ["L1", "L2", "L3", "R1"], sorted(vj["lines"]))
    T.check("fixed description + seed on every line (H7)", len({(c[1], c[2]) for c in calls}) == 1 and calls[0][2] == SEED)
    T.check("spoken text respelled, script text kept", vj["lines"]["R1"]["spoken"] == "The noh-toh-cord is a rod." and vj["lines"]["R1"]["text"] == "The notochord is a rod.")
    T.check("voice.json: model, speaker, seed, versions", vj["voice"]["speaker"] == SPEAKER == "Mary" and vj["voice"]["description"].startswith("Mary ") and vj["voice"]["seed"] == SEED and vj["voice"]["versions"] == {"stub": "1"})
    T.check("WAV written at the model's rate", (d / "voice/L1.wav").exists() and abs(len(R.read_audio(d / "voice/L1.wav")) / R.SR - vj["lines"]["L1"]["dur_s"]) < 0.01)
    n, w = run(script, d, lambda t, de, s: (np.zeros(4410, np.float32), 44100), only={"L4"})
    T.check("--only one line; too-short audio → listen warning", n == 1 and w and "dropped" in w[0], w)
    run(script, d, stub, only={"L5"}, seed=99); vj = R.jload(d / "voice.json")
    T.check("--only re-run with another seed: each line keeps its own seed", vj["lines"]["L5"]["seed"] == 99 and vj["lines"]["L1"]["seed"] == SEED, vj["lines"]["L1"])
    # SPM: [pause] markers — spoken in parts, joins trimmed, exact silence between; script text + timing text stay clean
    T.check("split_pauses: default + explicit ms, clean parts", split_pauses("Watch. [pause] In week three. [pause 600] The streak.")
            == (["Watch.", "In week three.", "The streak."], [PAUSE_DEFAULT_MS, 600]))
    for bad in ("[pause 400] Watch.", "Watch. [pause 400]", "A. [pause] [pause] B.", "A. [pause 5000] B.", "A. [pause 40] B.", "A. [pause400ms] B."):
        try:
            split_pauses(bad); ok = False
        except ValueError:
            ok = True
        T.check(f"bad marker refused: {bad!r}", ok)
    sil = 0.2
    def stub2(text, desc, seed):
        calls.append((text, desc, seed)); n = len(R.words_of(text)); sr = 44100
        z = (0.1 * 10 ** (-50 / 20) * np.random.default_rng(7).standard_normal(int(sil * sr))).astype(np.float32)   # room noise + breath, −50 dB
        return np.concatenate([z, (0.1 * np.sin(np.arange(int(sr * n * 0.3)) * 0.05)).astype(np.float32), z]), sr
    s2 = {"scripts": {"short": [{"id": "R02", "text": "Watch this cell. In week three a groove appears: the primitive streak."}]}}
    tb = {"Watch this cell. In week three a groove appears: the primitive streak":
          "Watch this cell. [pause 500] In week three a groove appears. [pause 700] The primitive streak"}
    calls.clear(); run(s2, d / "p0", stub2, {"stub": "1"}, table=tb, pauses=False); one = R.jload(d / "p0/voice.json")["lines"]["R02"]
    T.check("--no-pauses: one take, markers dropped from the spoken text", len(calls) == 1 and "[pause" not in calls[0][0] and "pauses_ms" not in one, calls)
    calls.clear(); run(s2, d / "p1", stub2, {"stub": "1"}, table=tb); L2 = R.jload(d / "p1/voice.json")["lines"]["R02"]
    T.check("markers → 3 parts, same seed + description each", len(calls) == 3 and len({(c[1], c[2]) for c in calls}) == 1 and all("[pause" not in c[0] for c in calls), calls)
    T.check("voice.json: spoken clean (timing.py aligns it), spoken_marked + pauses_ms kept, text = script", "[pause" not in L2["spoken"]
            and L2["spoken_marked"] == tb[next(iter(tb))] + "." and L2["pauses_ms"] == [500, 700] and L2["text"] == s2["scripts"]["short"][0]["text"], L2)
    sp = [int(44100 * len(R.words_of(c[0])) * 0.3) for c in calls]; pad = int(JOIN_PAD_S * 44100); z = int(sil * 44100)
    want = (z + sp[0] + pad) + int(0.5 * 44100) + (pad + sp[1] + pad) + int(0.7 * 44100) + (pad + sp[2] + z)
    got = len(R.read_audio(d / "p1/voice/R02.wav", 44100))
    T.check("joins trimmed to the pad, exact pause between, line's own lead-in + tail kept", abs(got - want) <= 2 * int(JOIN_WIN_S * 44100), (got, want))
    calls.clear(); w = run({"scripts": {"short": [{"id": "X", "text": "Watch this cell. The primitive streak forms."}]}}, d / "p2",
                           lambda t, de, se: (np.concatenate([np.zeros(4410, np.float32), 0.1 * np.ones(int(44100 * (0.3 if "Watch" in t else 4.0)), np.float32)]), 44100),
                           table={"Watch this cell. The primitive streak forms": "Watch this cell. [pause] The primitive streak forms"})[1]
    T.check("a part far off pace (babble or dropped words) → its own listen warning", any("part 1" in x and "listen" in x for x in w) and any("part 2" in x for x in w), w)
    T.check("pauses slow the line (wpm_rough down)", L2["wpm_rough"] < one["wpm_rough"], (L2["wpm_rough"], one["wpm_rough"]))
    import timing as TM
    T.check("timing.py maps the clean spoken text back to every script word", len(TM.map_words(L2["text"], [[w, 0.1 * i, 0.1 * i + 0.05] for i, w in enumerate(R.words_of(L2["spoken"]))], L2["dur_s"])) == len(R.words_of(L2["text"])))
    r = subprocess.run([sys.executable, __file__, "--out", str(d / "dry"), "--dry-run", "--script", str(R.REPO / "content/E/episodes/S1E01/script.json"), "--preview"],
                       capture_output=True, text=True)
    T.check("cli --dry-run prints the spoken text, loads no model, writes nothing", r.returncode == 0 and "L01" in r.stdout and not (d / "dry").exists(), r.stderr[-300:])
    T.done()


def main():
    ap = R.common_args(__doc__, "line ids")
    ap.add_argument("--out"); ap.add_argument("--episode", default=DEFAULT_EP); ap.add_argument("--script")
    ap.add_argument("--model", default=MODEL); ap.add_argument("--desc-tokenizer"); ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--respell"); ap.add_argument("--no-pauses", action="store_true", help="ignore [pause] markers (one take per line)")
    a = ap.parse_args(); R.set_debug(a)
    if a.selftest:
        return selftest()
    if not a.out:
        ap.error("--out is required")
    ep = R.REPO / "content/E/episodes" / a.episode
    script = R.jload(a.script or ep / "script.json")
    rp = Path(a.respell) if a.respell else ep / "respell.json"
    table = R.jload(rp) if rp.exists() else {}
    synth = vers = None
    if not a.dry_run:
        if not Path(a.model).exists():
            raise SystemExit(f"model not found: {a.model} (fp16 copy on the laptop, D-045)")
        synth = Parler(a.model, a.desc_tokenizer, a.debug); vers = synth.versions
    n, w = run(script, a.out, synth, vers, a.model, table, R.only_set(a), a.preview, a.seed, DESCRIPTION, a.dry_run,
              not a.no_pauses)
    print(f"voice: {n} lines" + (" · dry run" if a.dry_run else f" → {Path(a.out) / 'voice.json'}"))
    for x in w:
        print("  LISTEN", x)


if __name__ == "__main__":
    main()
