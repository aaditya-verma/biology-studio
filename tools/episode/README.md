# tools/episode — episode builder + R1 render tools

*(Purpose: what each episode tool does, the R1 render chain in order, and what R1 still lacks. Updated: 9 Dec 2026 · Bio · Build · R1T render tools (R1T: render check, mix, chapters, renditions + manifest, timing extractor, voice runner, shot runner, captions, F: copy). Owner docs: `docs/episode-spec.md` (§3 ideas + primer, §5 render outputs), `build/studio-playbook.md` §2 (MM1–MM8) + §6b, RULES H5–H7, D-107, D-108, D-110, D-111.)*

## Builder (P1, P1F)
| Tool | Does |
|---|---|
| `build.py` + `s1e01_data.py` + `render_docs.py` | the S1E01 script data → `content/E/episodes/S1E01/` JSON + docs; spec 2 checks (ideas, primer, terms) |
| `selftest.py` | mutation tests for the builder (`python tools/episode/selftest.py`) |

## R1 render chain (R1T, 9 Dec 2026)
Every tool takes `--dry-run --debug --only --preview` (RULES I5) and `--selftest` (synthetic fixtures generated at run time — **no audio or video in the repo**; JSON fixtures in `fixtures/`). Every selftest runs in CI (`.github/workflows/checks.yml`, step *Render tools selftests*). Outputs go to a render folder **outside the repo** (Studio home `out/render/S1E01/…`, never committed). Laptop jobs over about a minute run through `tools/live/live.py` (I9). Engine-agnostic (D-111 a): no tool picks, tunes or assumes a renderer — each shot names its own engine; LD1 decides the engines.

| # | Tool | In → out | Runs on |
|---|---|---|---|
| 1 | `voice_parler.py` | script.json → `voice/<line>.wav` + `voice.json` (Indic Parler-TTS **Thoma**, fixed description + seed, respellings from `content/E/episodes/<ep>/respell.json`; D-045) | laptop, `apps\venv-parler` |
| 2 | `timing.py` | voice.json → `timings.json` (word onsets: `ctc` = torchaudio wav2vec2 forced aligner · `tts` = engine timings · `energy` = approximate fallback); `--compare A B` = the drift Measure (C4) | laptop (`ctc` needs torchaudio in `apps\venv-parler`) |
| 3 | `shots_render.py` | shot plan → `shots/clips/<shot>.mp4` + `shots-log.json` (engine per shot, version, settings, seed, s/frame; resumable) | laptop GPU (the engine commands come from LD1/R1a) |
| 4 | `mix.py` | voice + room tone + music → `<cut>-mix.wav` + `<cut>-mix.json` (idea-break rules: hold ≥ 1.5 s, ±0.3 s quiet, room tone ≥ 300 ms, music ducked or sustained, never a cadence mid-segment; −14 LUFS / TP ≤ −1 dBTP) | laptop (ffmpeg) |
| 5 | `captions.py` | mix + timings → `<cut>.vtt`, `<cut>.transcript.txt`, `short.ass` (burned-in Short only); lists cues > 20 cps | laptop |
| 6 | `chapters.py` | `<cut>-mix.json` + ideas[] → `<cut>.chapters.vtt` + `.chapters.txt` (YouTube list) from the **measured** pauses, not `_break` (D-108 d) | laptop |
| 7 | `renditions.py` | clips (or one picture) + mix → `<cut>-master-v<NN>.mp4`, `<cut>-v<NN>-720p.mp4` (Short `720x1280`, burned captions) + `manifest-<cut>-v<NN>.json` (H7); x264 E1 default, `--encoder nvenc` E2 (D-045); never overwrites | laptop |
| 8 | `render_check.py` | final render + mix + overlay track → MM1–MM8 auto items, pace, frames, loudness → into the manifest; the learning designer signs the human items | laptop |
| 9 | `publish_copy.py` | manifest → copy to F: + size/sha256 verify, then `published: true` (D-110 d) | laptop |

Shared code: `rtools.py` (audio I/O, voice activity, two-pass loudness — the M1b `loud.py` method, versioned paths, selftest runner).

**Order in R1b:** 1 voice → 2 timing → (3 shots, any time after R1a) → 4 mix → 5 captions → 6 chapters → label overlay (see below) → 7 renditions → 8 render check → G-Learn sign-off → 9 F: copy.

## What R1 still needs (not built here — lock-lane Fix `R1F`, steps.json)
- **Frames check on moving shots** — `render_check.py`'s frame grabs (black / frozen / size) are a weak check when the camera moves; G-Art still looks at the shots (it is not a substitute for watching).
- **Label overlay compositor** — draws labels, leaders, token chips, day/scale stamp, honesty tags, legend and Part chip on the rendered frames (visual-style §10–§15) and writes `overlay.json` (spec §5), which `render_check.py` reads. Its anchors come from the scene's cameras, so its route — Blender-projected anchors + a 2D compositor, or a three.js overlay pass with the same cameras — waits for LD1/R1a.
- **T4 part A + P1.q2 wording** into `s1e01_data.py` (+ rebuild) and the **V-need code** in `tools/s1e01-animatic/` + `tools/m1b-host` — both still wait on the owner (T4 part A, P1.q2 open on 9 Dec 2026). No N-item was closed in R1T.
- **Blender shot scripts per engine** — LD1 (`tools/look-dev/`) and R1a own the scene; `shots_render.py` only runs the commands its plan names.
- **Music** — no bed chosen yet; `mix.py` runs without one (room tone only). A track needs a licence check (G4, H10) and a `cues.json`.
- **torchaudio** in `apps\venv-parler` for `timing.py --method ctc` (`pip install torchaudio==2.6.0` to match torch 2.6 cu124).
