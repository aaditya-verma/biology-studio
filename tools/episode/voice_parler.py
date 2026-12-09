#!/usr/bin/env python3
"""Final narration — Indic Parler-TTS speaker Thoma (V-d, D-045; R1T inventory for R1). One WAV per spoken line + voice.json
(docs/episode-spec.md §5: model, speaker, description, seed, dtype, library versions, respellings — H7 'voice version').
Runs ONLY on the laptop, from apps\\venv-parler (torch 2.6 cu124, transformers 4.46.1, parler_tts 0.2.2) on the fp16 copy
models\\indic-parler-tts-fp16 (the fp32 file crashes the safetensors mmap on Laptop 1). ~20 s per Lesson line on the GTX 1060:
run it through tools/live/live.py (RULES I9). The model is gated (owner's HF account) and never enters the repo (F4, I8 (2)).
Fixed description + fixed seed per render so the voice holds. No IPA dictionary: a wrong term is fixed by respelling it in the
voice text — respellings live in content/E/episodes/<ep>/respell.json ({"term": "respelling"}, whole words, case-insensitive),
never in the script text (captions and labels keep the real word).
Usage (laptop):  apps\\venv-parler\\Scripts\\python tools\\episode\\voice_parler.py --out <render> [--model models\\indic-parler-tts-fp16]
                   [--only L01,L02b] [--preview (first 3 lines per cut)] [--seed N] [--debug] [--dry-run (print the spoken text)]
                 python tools/episode/voice_parler.py --selftest      (stub synth; no torch needed)
Then: timing.py --method ctc (Parler gives no word timings) → mix.py → captions.py → chapters.py → renditions.py → render_check.py.
EDIT: DESCRIPTION, SEED, SPEAKER below — R1 copies the exact description used in the 27 Nov sample round (Studio home
tools/s1e01-animatic/out/voice-samples/) before the first final line."""
import platform, re, sys, time
from pathlib import Path
import rtools as R

SPEAKER = "Thoma"                                                                     # EDIT: D-045 V-d
DESCRIPTION = ("Thoma speaks at a moderate pace with a clear, warm and confident tone. "
               "The recording is very clear, close-sounding, with no background noise.")   # EDIT: copy the sample-round text (R1 start)
SEED = 1234                                                                           # EDIT: fixed per render (H7)
MODEL = "models/indic-parler-tts-fp16"                                                # EDIT: relative to Studio home
WPM_WARN = (120, 165)                                                                 # EDIT: outside → listen for dropped / rushed words
DEFAULT_EP = "S1E01"
SPOKEN_KINDS_SKIP = set()   # every line is spoken in S1E01 (cold open, primer, Checks, end card)


def respell(text, table):
    for term in sorted(table, key=len, reverse=True):
        text = re.sub(r"(?<![\w])" + re.escape(term) + r"(?![\w])", table[term], text, flags=re.I)
    return text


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


def run(script, out, synth=None, versions=None, model_path=MODEL, table=None, only=None, preview=False, seed=SEED, desc=DESCRIPTION, dry=False):
    out = Path(out); table = table or {}
    vp = out / "voice.json"
    voice = R.jload(vp, {}) if vp.exists() else {}
    voice.setdefault("lines", {})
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
            spoken = respell(L["text"], table)
            if dry:
                print(f"{L['id']:6} {cut:8} {spoken}"); continue
            t0 = time.time(); audio, sr = synth(spoken, desc, seed)
            f = f"voice/{L['id']}.wav"; R.write_wav(out / f, audio, sr)
            dur = len(audio) / sr; wpm = len(R.words_of(L["text"])) * 60 / max(0.1, dur)
            voice["lines"][L["id"]] = {"cut": cut, "file": f, "sr": sr, "dur_s": round(dur, 3), "text": L["text"], "spoken": spoken,
                                       "seed": seed, "description_sha": R.sha_text(desc)[:12], "model_path": str(model_path),
                                       "synth_s": round(time.time() - t0, 1), "wpm_rough": round(wpm)}
            if not WPM_WARN[0] <= wpm <= WPM_WARN[1]:
                warns.append(f"{L['id']}: {wpm:.0f} wpm (whole file) — listen for dropped or rushed words")
            n += 1; print(f"{L['id']:6} {dur:5.1f} s  ~{wpm:.0f} wpm  ({time.time() - t0:.0f} s)", flush=True)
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
    T.check("voice.json: model, speaker, seed, versions", vj["voice"]["speaker"] == "Thoma" and vj["voice"]["seed"] == SEED and vj["voice"]["versions"] == {"stub": "1"})
    T.check("WAV written at the model's rate", (d / "voice/L1.wav").exists() and abs(len(R.read_audio(d / "voice/L1.wav")) / R.SR - vj["lines"]["L1"]["dur_s"]) < 0.01)
    n, w = run(script, d, lambda t, de, s: (np.zeros(4410, np.float32), 44100), only={"L4"})
    T.check("--only one line; too-short audio → listen warning", n == 1 and w and "dropped" in w[0], w)
    run(script, d, stub, only={"L5"}, seed=99); vj = R.jload(d / "voice.json")
    T.check("--only re-run with another seed: each line keeps its own seed", vj["lines"]["L5"]["seed"] == 99 and vj["lines"]["L1"]["seed"] == SEED, vj["lines"]["L1"])
    r = subprocess.run([sys.executable, __file__, "--out", str(d / "dry"), "--dry-run", "--script", str(R.REPO / "content/E/episodes/S1E01/script.json"), "--preview"],
                       capture_output=True, text=True)
    T.check("cli --dry-run prints the spoken text, loads no model, writes nothing", r.returncode == 0 and "L01" in r.stdout and not (d / "dry").exists(), r.stderr[-300:])
    T.done()


def main():
    ap = R.common_args(__doc__, "line ids")
    ap.add_argument("--out"); ap.add_argument("--episode", default=DEFAULT_EP); ap.add_argument("--script")
    ap.add_argument("--model", default=MODEL); ap.add_argument("--desc-tokenizer"); ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--respell")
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
    n, w = run(script, a.out, synth, vers, a.model, table, R.only_set(a), a.preview, a.seed, DESCRIPTION, a.dry_run)
    print(f"voice: {n} lines" + (" · dry run" if a.dry_run else f" → {Path(a.out) / 'voice.json'}"))
    for x in w:
        print("  LISTEN", x)


if __name__ == "__main__":
    main()
