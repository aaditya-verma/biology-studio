# M1b host-shot kit — Nani Koshika, shot M1b-hs01

*(Purpose: make the 5-s 9:16 host test shot on the laptop (RTX 5060), and the S1E01 host shots (§ Episode host shots). Owner docs: `build/studio-playbook.md` §5b (host), `build/visual-style.md` (look), `build/pipeline-reference.md` §7 (kit layout). Updated: 23 Dec 2026 · Bio · Build · episode tools (`ep --episode`: any episode; EPT, D-147). Before: 18 Dec 2026 · Bio · Fix · S1E01 host shots (HSF) — `m1b.py ep` + `episode.py`: S01, S24 (cam_lesson 16:9 + cam_short 9:16) and SS1's cut-in from the cut's timeline and the voice's word timings; book closed in S01; neutral key in SS1; cam_pose uses a 16:9 frame's real height. Before: 16 Dec 2026 · Bio · Build · M1b v8 install (M1V8) — v8 installed and tuned: shawl drapes over the arms with the hem off the floor, leafy paisley + vine hem, wool gain, opaque hands and skin lids, whole shawl + fringe in frame (`frame_box`), one caption box per phrase, stamp chain behind QA, shawl baked once per run (360p frame ≈ 15 s → 1.7 s), `--frames`. Before: 21 Nov 2026 · Bio · Build · M1b look pass (v8) — v8 on top of v7c: Cycles lantern body, carved mouth + bigger cheeks/nose, heavy wool shawl that pools, our own paisley, knotted tassels, mitten hands with thumbs, glowing pages, DOF f/2.8; `selftest`, `shawltest`, face-sculpt hook + `FACE-SCULPT.md` (D-059). Before: 21 Nov 2026 · Bio · Build · M1b v7 results — v7c (owner M1b.q9): captions band 68–72 %, shot B pulled back + panned left (`shift_x`), temples end on the body, mouth ×1.3 darker, shawl wool sheen + a dim glow behind the shawl in B (`quality.plate.shawl_lift`). v7b: gate skips body samples touching shawl/book/face parts or the frame edge (hands/arms own region, still gated), grey = skipped in `sep_*.png`; bokeh kept off the host (`quality.plate.bokeh_host_margin`); floor contact shadow (`quality.contact`); `quality.rim.low_boost` hook, off (D-058). Before: Bio · Build · M1b v6 results — v7: rim glow on the body (`quality.rim`) for the host-vs-plate gate, red/green gate overlays `out\review\sep_<tag>.png` (D-052). Before: 21 Nov 2026 · Bio · Build · M1b host results — v6: `t1b` one-run step, two-pass loudness (`loud.py`), body-vs-plate gate + ink outline, per-clip manifests, `--onion` (D-051). Made: 20 Nov 2026 · Bio · Build · M1b host shot.)*

**Where it runs:** Studio home `tools\m1b-host\` (paths to `apps\` and `handoff\` are relative to it). The repo copy `tools/m1b-host/` is the versioned record of the same files.

Our own 3D host in Blender (route H-a, D-047): same mesh, materials and seed from every angle, so the identity holds by construction. No AI model in the shot. The Canva AI images are a look reference only.

## Files
| File | Does |
|---|---|
| `host.json` | The one spec: palette, line, voice, 2 shots, expressions, captions, safe zones, grade. **Edit here.** |
| `lipsync.py` | Kokoro `af_heart` says the line → `line.wav`, word timings, per-frame visemes (phoneme shape × audio envelope). |
| `blender_host.py` | Builds the host (v2: cloth-sim shawl + fringe, sculpted face, eyes with lids, oval glasses + chain, arms, leather book, library plate); renders the sheet (studio plate) or the shot (library plate). Every part is guarded → `out\build_log_<mode>.json`. |
| `tex.py` | Generated textures (ours): wine wool + cream paisley (each boteh holds a leaf sprig, never a round "eye": D5) with vine borders, leather cover → `out\tex\`. |
| `de.py` | ΔE00 vs the germ-layer tokens, worst of normal/deut/prot/trit (used by `palette`). |
| `loud.py` | Two-pass loudness (H6, D-051): measure → gain + 4×-oversampled limiter → loudnorm `linear=true` → AAC → re-measure every mp4 (−14 LUFS ±0.5, true peak ≤ −1.5 dBTP). `python loud.py out\audio\line.wav` tests it alone. |
| `captions.py` | Kinetic captions: ASS (burned) + VTT (app), EN and HI tracks, key word = colour + weight + scale. |
| `m1b.py` | Runner: `selftest · shawltest · check · tts · tex · sheet · shot · palette · captions · encode · report · compare` (+ QA in report). `t1b` = only what owner check T1b needs, one run at 720×1280. |
| `tassel.py` | v8: knotted tassel fringe maths (pure Python; used by `blender_host.py` and `selftest`). |
| `episode.py` | HSF: plans the S1E01 host shots (shot × cut × camera) from the cut's timeline + word timings → `out\ep\<tag>\job.json`, `visemes.json`, `line.wav`; `m1b.py ep` renders them. |
| `FACE-SCULPT.md` | v8: owner face-sculpt guide; the kit picks up `handoff\m1b-host\sculpt\nani_face_v1.blend` by itself. |

Flags on every step (RULES I5): `--dry-run` (print, write nothing) · `--debug` (verbose + saves `out\debug\host_*.blend` to open and nudge `# EDIT:` values) · `--only A|B|<tile>` · `--preview` (360×640, fewer samples). Also `--cycles` / `--eevee` (v8 default = Cycles from `video.engine_default`; Eevee = v7 look, lantern off), `--nvenc`, `--safe` (paints safe zones; review only), `--reduced-motion` (H5 variant), `--frames 39,114` (shot step: single test frames → `out\frames\test_<res>\`, never shipped), `--palette-pass` (Standard transform, for ΔE), `--no-sim` (procedural shawl, fast look-dev), `--strict` (stop on the first failing part), `--onion` (compare: ours at 50 % over the ref, silhouettes aligned → `out\review\onion_*.png`).

**Quality pass (v2):** all new knobs live in `host.json` → `quality` (tex, shawl, face, arms, book, plate). The cloth sim result is cached in `out\cache\shawl_<hash>.json` and re-used until a shawl/arm/book/body value changes. `compare` writes `out\review\compare_sheet.png`, `compare_shot.png`, `compare_expressions.png` (ours vs the Canva refs, local only).

## Setup (once, ~10 min)
1. Copy this folder to `E:\Projects\biology_studio\tools\m1b-host\` (the chat already put it there).
2. **Fonts (OFL, free):** download **Inter** (static: Regular, Bold, Black) and **Noto Sans Devanagari** (Bold) from fonts.google.com. Unzip the `.ttf`/`.otf` files into `E:\Projects\biology_studio\apps\fonts\`.
3. `bio` conda env (Python 3.12, numpy, pillow), Blender 4.5 LTS, FFmpeg 9.1. Kokoro + soundfile are only needed to say a **new** line: while the words, voice and speed are unchanged, `all` and `t1b` reuse `out\audio\line.wav`.
4. `python m1b.py check`: the output should show Blender, ffmpeg, libass `yes`, your GPU, the fonts, and `kokoro`.

## Run (Anaconda Prompt → `conda activate bio` → `cd E:\Projects\biology_studio\tools\m1b-host`)
**v8 (look pass, D-059):** `python m1b.py selftest` (seconds, no Blender) → `python m1b.py tex` → `python m1b.py shawltest` (4 shawl stills at 1080, Cycles, ~1–2.5 min on the RTX 5060) → score the shawl row on `out\review\shawl_board.png` (pass ≥ 4) → `python m1b.py all --preview` → `python m1b.py t1b`. A failed part is listed in `out\build_log_*.json` (paste the `PART FAILED` lines into the chat). Face: run the scripted face first; sculpt only if the face row stays ≤ 3 (`FACE-SCULPT.md`).

1. **Preview first (~6 min): `python m1b.py all --preview`** → open `out\RESULTS.md` (Host vs plate lines) and `out\review\sep_*.png` (green = OK, red = fails, grey = skipped as contact/frame edge). Front sheet still red on the lower curve → raise `quality.contact.dark` (0.45 → 0.55); shot B crown red → raise `quality.plate.bokeh_host_margin`. Repeat. Then:
2. **For T1b: `python m1b.py t1b`** — one run, 720×1280: tex → sheet → shot → palette → captions → encode → report → compare (time on the RTX 5060: `build/pipeline-reference.md` §3; keep it plugged in and **do not edit the kit while it runs** — QA then fails). Re-uses `out\audio\line.wav` (voice unchanged).
3. Optional: `python m1b.py shot --reduced-motion`, then `captions --reduced-motion`, then `encode --reduced-motion`.
4. Optional: `python m1b.py compare --onion` for the onion boards.

## What the gates check (report → QA)
- **Loudness:** every mp4 −14 LUFS ±0.5 and true peak ≤ −1.5 dBTP, measured after AAC.
- **Host vs plate (G-A11y):** the body edge must reach ≥ 3:1 against the real background behind it (sheet front + the start, middle and end frame of each shot camera) on ≥ 90 % of edge samples. v7 passes it with a view-dependent rim glow on the pearl (`quality.rim`, D-052); the ink outline (`quality.outline`) stays off, fallback only. `palette` writes `out\review\sep_<tag>.png`: green = sample ≥ 3:1, red = fails, grey = skipped (within 2 probe steps of shawl, book, face parts or the frame edge — contact, not figure/ground; D-058).
- **Colour vs germ-layer tokens:** swatches ≥ 15 always; rendered pixels gated only for tokens on screen in the shot (`tokens_on_screen`, [] = info). Embroidery thread vs endoderm is measured on rendered pixels and listed.
- **Render chain (v8):** every step leaves a stamp in `out\stamps\` (kit hash taken before it starts, size, which step it read). QA fails if any output comes from another kit version or size, a part failed, the cloth was not simulated, a frame is missing or damaged, or the shawl/fringe is cut by the frame (`Frame box` lines). On a fail the command exits 1 and `out\for_drive\` is removed. The exact reasons are in the QA line → `problems`.
- **Captions:** scrim contrast ≥ 4.5:1 for text and key word on the brightest frame behind them.

## Episode host shots (HSF, 18 Dec 2026)
**Another episode (EPT, D-147):** `python m1b.py ep --episode S1E03 …` reads `episodes/S1E03.json` = `{"id", "shots"}` in the shape of host.json `episode.shots`, plus only the `sizes`, `cams`, `inset` or `lights` that differ; output in `out\ep\S1E03\`. host.json and S1E01's stamps are not touched. Example: `tools/episode/fixtures/test_episode/host.json`.

The same Nani, look and plate render the real S1E01 host shots: **S01** (question to camera, book closed on her lap) and **S24** (teaser: the book lies closed on her lap as in S01, then she opens it on "fold"; pages blank) in the Lesson and General cuts, each in `cam_lesson` 16:9 and `cam_short` 9:16 (N1), and **SS1's cut-in** (Short: a 4:5 head-and-shoulders inset from ~1.5 s, neutral key because germ-layer tokens are on screen). 9 jobs = shot × cut × camera, all in `host.json` → `episode` (cameras, sizes, keys, book, expressions, inset box: **edit there**).
- **Timing is not stored in the kit.** `episode.py` reads the cut's timeline the way `tools/look-dev/shots.py` does (script.json + the word timings → whole frames), places each spoken line's WAV in the shot and makes the mouth track from that line's own word timings. Expression and book cues are anchored on words (`{"word": "fold"}`), so they follow the final voice.
- **Voice:** R1b passes the final Thoma files: `--timings <render>\timings.json --voice <render>\voice.json` (docs/episode-spec.md §5). Without them the kit uses the animatic's scratch voice (repo `tools/s1e01-animatic/timings.json` + Studio home `tools\s1e01-animatic\audio\`) and every result says *SCRATCH voice*: look-dev only, never a final. The kit never makes or changes a voice.
- **Run** (bio env, render queue paused — `tools/render-queue/README.md`):
  `python m1b.py ep --dry-run` (the 9 jobs: length, frames, book cue, key) · `python m1b.py ep --eevee --preview --only S01 --cut lesson --cam lesson` (Eevee 360p preview) · `python m1b.py ep --only SS1 --frames 150` (Cycles still, ship size) · `python m1b.py ep --timings … --voice …` (all finals, Cycles 720p). Flags: `--only S01,S24,SS1` · `--cut lesson|general|short` · `--cam lesson|short|inset` · `--preview` · `--frames N,M` (stills → `frames\test_<res>\`) · `--debug` (saves `out\debug\host_shot_<tag>.blend`) · `--dry-run` · `--eevee`.
- **Out** (`out\ep\<shot>-<cut>-<cam>\`): `job.json` (the plan), `visemes.json`, `line.wav` (the shot's voice track, review only), `frames\<res>\`, the clip `<tag>_<h>p_<engine>.mp4` (video only, for R1b's assembly), `<tag>_…_review.mp4` (with the voice), `ep-result_<res>.json` (QA + a **shots-log record** for R1b — S01 and S24 only: `engine: host`, frames on the cut's timeline, s/frame, GPU, timings + voice hashes) and `review\sep_*.png`; `out\ep\RESULTS_<res>.md` = one row per shot; its *Use* column says *final* only for the real voice, a simulated shawl and the current kit (else *look-dev: SCRATCH voice / no sim / older kit*).
- **SS1:** `--over <SS1's 3D clip>` composites the inset over it (bottom-left, clear of the streak on the disc's lower right, above the captions band 76–80 %, D-119; cream border + dark stroke; box in `episode.inset`) → `…_over.mp4`. SS1's result has **no record**, only a `cut_in` block: its shots-log record stays the render queue's 3D one (whole shot, look key); R1b only points that record's `clip` at the composite of the final 3D clip.
- **QA per shot** (exit 1 on a fail): every frame present and readable, no failed part, shawl simulated, shawl + fringe inside the frame (`full_body` cameras), S01's book closed, host vs plate ≥ 3:1 on ≥ 90 % of the body's edge samples at start, mid and end (all three measured), kit + job unchanged while rendering. Captions, mix and loudness are R1b's (tools/episode), not the kit's.
- **Reduced motion:** `ep --reduced-motion` stops with a message: the reduced-motion version of the episode is R1b's (tools/episode), not the kit's.
- **Cost:** Cycles at 720p ≈ 9.6 s/frame (M1V8). The 9 jobs are 1,937 frames (8 full frames: 1,790 ≈ 4.8 h; the 288 × 360 inset is far cheaper) with the scratch voice; the final voice changes the lengths. `--only` / `--cam` render a subset.

## Send back
- Paste `out\RESULTS.md` into the chat (it lists QA pass/fail, loudness per clip, ΔE, host-vs-plate, sizes).
- **Upload the files inside `out\for_drive\`, not the folder itself**, to Drive › renders › bakeoff › host. It holds this version only: 3 clips (cap-en, cap-hi, clean), one `.manifest.json` per clip, the 2 sheets, the VTTs and RESULTS.md. Older versions stay in `out\video\` on the laptop (never overwritten).
- Then do owner check **T1b** (`build/owner-test-checklist.md`).

## If something looks wrong
- **Face too high or low, or covered by captions:** change `face_at_pct` (add it to host.json, default 38) or the shot `dist`/`lens_mm`.
- **Mouth out of sync:** raise or lower `line.voice.speed`; check `out\audio\words.json` says `timings: kokoro`.
- **Grade missing:** `render_stats_*.json` shows `"grade": "skipped: …"` and QA fails. Paste the error into the chat.
- **Devanagari shows boxes:** the font is missing from `apps\fonts\`.
- **A part failed (RESULTS says `failed parts [...]`):** paste the `PART FAILED` lines from the console (or `out\build_log_*.json`). The render still ran without that part, and QA fails.
- **Shawl looks wrong after a change:** delete `out\cache\` to force a fresh sim; `--no-sim` shows the pre-sim drape.
