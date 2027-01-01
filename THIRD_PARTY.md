# Third-party licences (RULES H10)

*(Purpose: every library, model and asset the project uses, with its licence and where it may live. Updated: 1 Jan 2027 · Bio · Fix · S1E05 play files — S1E05 in the Parler and Arial rows. Before: 30 Dec 2026 · Bio · Fix · S1E11 + S1E13 play files — Parler row: all episodes, speaker Mary; Inter and Arial rows. Before: 22 Nov 2026 · Bio · Build · U2 look tokens — Figtree + Atkinson Hyperlegible Next self-hosted (OFL, D-077). Before: 20 Nov 2026 · Bio · Fix · Visual style 2 port — real-media section mirroring the registry § Media (D-046). Before: 18 Nov 2026 · Bio · Build · V1 viewer — three.js r170 vendored into the app; its licence checked against the file.)*

Licences marked ✔ were checked against the project's own licence file; the rest stay ≈ until checked. "Repo" = may be committed; "Laptop" = installed per person, never committed.

| Name | Used by | Licence | Lives |
|---|---|---|---|
| three.js r170 (0.170.0) | **app 3D viewer** (`lib/three-r170/three.module.min.js`, sha256 `08fd7545…c39e7`, from the `r170` tag of mrdoob/three.js `build/`); `tools/m1-bakeoff/B_three` (npm) | MIT ✔ (`lib/three-r170/LICENSE`, © 2010-2024 three.js authors) | **Repo** (vendored, pinned — RULES C5, D-006/D-019); kit: npm install |
| Figtree (variable, Latin subset; registry T44) | **app** display font — titles + numbers (`assets/fonts/figtree-latin-wght.woff2`, 20.2 KB, from Google Fonts' Latin subset; D-077, replaces D-034 (5)) | SIL OFL 1.1 ✔ (`assets/fonts/OFL-Figtree.txt`, © 2022 The Figtree Project Authors) | **Repo** (self-hosted, cached by `sw.js`; never renamed as a Reserved Font Name) |
| Atkinson Hyperlegible Next (variable, Latin subset; registry T45) | **app** body + label font (`assets/fonts/atkinson-hyperlegible-next-latin-wght.woff2`, 34.0 KB; D-077) | SIL OFL 1.1 ✔ (`assets/fonts/OFL-AtkinsonHyperlegibleNext.txt`, © 2020-2024 The Atkinson Hyperlegible Next Project Authors) | **Repo** (self-hosted, cached by `sw.js`) |
| Playwright | `B_three/record.mjs`; `tools/layout-check`, `tools/stills` (Python) + CI (pinned 1.63.0) | Apache-2.0 | npm / pip install |
| GitHub Actions `checkout`, `setup-python`, `upload-artifact` | CI | MIT | GitHub-hosted |
| pypdf | `tools/indexer` | BSD-3-Clause | pip |
| Poppler (pdftotext) | `tools/indexer` | GPL-2.0+ | Laptop (external program) |
| Blender 4.2 LTS+ | `A_blender` | GPL-3.0+ (our scripts and renders are ours) | Laptop |
| ffmpeg | kit encodes; `tools/episode` render tools (mix, loudness, renditions, render check) + their CI selftests (apt) | LGPL/GPL (build-dependent) | Laptop · CI (apt) |
| NumPy | kit; `tools/stills` (image compare) | BSD-3-Clause | pip |
| Pillow | `common/overlay.py`; layout-check contact sheets | MIT-CMU (HPND) | pip |
| PyTorch | `D_tts`; `tools/episode/voice_parler.py`, `timing.py --method ctc` (R1T) | BSD-3-Clause | pip |
| Indic Parler-TTS (`ai4bharat/indic-parler-tts`, speaker **Mary**; fp16 copy) | narration of every published episode (S1E01, S1E03, S1E05, S1E08, S1E11, S1E13) and of the coming ones — `tools/episode/voice_parler.py` (D-045 V-d, D-138; only S1E01's Shorts v01 and v02 have the earlier speaker, Thoma); credited as an AI voice on every release (H9) | Apache-2.0 ≈ (gated on Hugging Face; accepted on the owner's account) | Laptop (`models/`, never committed) |
| Inter Bold (registry T36) | the character "≈" in video labels — `tools/episode/overlay.py` | SIL OFL 1.1 ✔ (`apps/fonts/OFL-Inter.txt`) | Laptop (`apps/fonts/`); drawn into the video's picture, the font file is never committed |
| Arial Bold (Windows system font, © Monotype) | the burned captions of the Shorts S1E03, S1E05, S1E08, S1E11 and S1E13: ffmpeg falls back to it because Atkinson Hyperlegible Next is not installed on the laptop | Proprietary, comes with Windows ≈ (Microsoft's font terms not read) | Laptop (Windows); only its drawn letters are in the videos, the font file is never committed or shared |
| parler_tts 0.2.2 · transformers 4.46.1 · sentencepiece | `apps/venv-parler` for `voice_parler.py` | Apache-2.0 ≈ · Apache-2.0 ≈ · Apache-2.0 ≈ | Laptop (venv) |
| torchaudio + wav2vec2 ASR base 960h (`WAV2VEC2_ASR_BASE_960H`, fairseq weights) | forced aligner — `tools/episode/timing.py --method ctc` (R1T) | BSD-2-Clause ≈ · MIT ≈ (fairseq) | Laptop (venv; weights downloaded on first use) |
| soundfile | `D_tts` | BSD-3-Clause | pip |
| Kokoro-82M + `af_heart` | `D_tts` (V-a) | Apache-2.0 | Laptop `models/` |
| Piper + `en_US-ryan-high` | `D_tts` (V-b) | GPL-3.0 (engine); voice per its MODEL_CARD | Laptop `models/` |
| ComfyUI | `C_ai` | GPL-3.0 | Laptop `apps/` |
| Wan 2.2 5B | `C_ai` (O4, filler only, H9) | Apache-2.0 | Laptop `models/` |
| Z-Anatomy meshes | video only (D-021) | CC BY-SA 4.0 (BodyParts3D CC BY-SA 2.1 JP) | Laptop/Drive only — never repo/app |

QR codes (class packs, CPA): `lib/qrcode-generator-1.4.4/qrcode.js`, npm `qrcode-generator` 1.4.4, © 2009 Kazuhiko Arase, MIT (text beside it). Runs on the device; loaded only on a pack's Share screen. "QR Code" is a registered trademark of DENSO WAVE INCORPORATED.

Credit line for any video using Z-Anatomy (D-021): "Adult anatomy: Z-Anatomy (CC BY-SA 4.0), based on BodyParts3D © DBCLS (CC BY-SA 2.1 JP), modified".

## Real images and footage in videos (D-046)
Mirror of `studio-docs/research/source-registry.md` § Media (owner of the rows; rules: `studio-docs/build/visual-style.md` §16). CC0, CC BY or public domain only — never CC BY-SA, NC or ND. Videos only; these files never enter the repo or app.

| Id | What | Credit | Licence | Lives |
|---|---|---|---|---|
| — | *(none yet)* | | | |
