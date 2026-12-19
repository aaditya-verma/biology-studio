# tools/episode — episode builder + R1 render tools

*(Purpose: what each episode tool does, the R1 render chain in order, and what R1 still lacks. Updated: 19 Dec 2026 · Bio · Build · L3 player (video_checks, play_pack). Before: 17 Dec 2026 · Bio · Fix · picture drift + pause check (`mix.py`: next word may be timed 0.1 s early). Before: 17 Dec 2026 · Bio · Fix · timing line length (`timing.py` writes `measured_s`). Before: 17 Dec 2026 · Bio · Build · RQ render queue (step 3 runs through `tools/render-queue/`). Before: 15 Dec 2026 · Bio · Fix · R1 tools 2 (R1F: label overlay compositor `overlay.py`, `bands.json`). Before: 9 Dec 2026 · Bio · Build · R1T render tools (R1T: render check, mix, chapters, renditions + manifest, timing extractor, voice runner, shot runner, captions, F: copy). Owner docs: `docs/episode-spec.md` (§3 ideas + primer, §5 render outputs), `build/studio-playbook.md` §2 (MM1–MM8) + §6b, RULES H5–H7, D-107, D-108, D-110, D-111.)*

## Builder (P1, P1F)
| Tool | Does |
|---|---|
| `build.py` + `s1e01_data.py` + `render_docs.py` | the S1E01 script data → `content/E/episodes/S1E01/` JSON + docs; spec 2 checks (ideas, primer, terms) |
| `video_checks.py` (L3) | script + cards + `VCHECKS` → `video-checks.json` (in-video Checks: line, kind, options, answer, cite); run by `build.py`; `--selftest` |
| `selftest.py` | mutation tests for the builder (`python tools/episode/selftest.py`) |

## R1 render chain (R1T, 9 Dec 2026)
Every tool takes `--dry-run --debug --only --preview` (RULES I5) and `--selftest` (synthetic fixtures generated at run time — **no audio or video in the repo**; JSON fixtures in `fixtures/`). Every selftest runs in CI (`.github/workflows/checks.yml`, step *Render tools selftests*). Outputs go to a render folder **outside the repo** (Studio home `out/render/S1E01/…`, never committed). Laptop jobs over about a minute run through `tools/live/live.py` (I9). Engine-agnostic (D-111 a): no tool picks, tunes or assumes a renderer — each shot names its own engine; LD1 decides the engines.

| # | Tool | In → out | Runs on |
|---|---|---|---|
| 1 | `voice_parler.py` | script.json → `voice/<line>.wav` + `voice.json` (Indic Parler-TTS **Thoma**, fixed description + seed, respellings from `content/E/episodes/<ep>/respell.json`; D-045) | laptop, `apps\venv-parler` |
| 2 | `timing.py` | voice.json → `timings.json` (word onsets + each line's length `measured_s`, which the picture is cut by: `ctc` = torchaudio wav2vec2 forced aligner · `tts` = engine timings · `energy` = approximate fallback); `--compare A B` = the drift Measure (C4) | laptop (`ctc` needs torchaudio in `apps\venv-parler`) |
| 3 | `shots_render.py` | shot plan → `shots/clips/<shot>.mp4` + `shots-log.json` (engine per shot, version, settings, seed, s/frame; resumable) | laptop GPU (the engine commands come from LD1/R1a) |
| 4 | `mix.py` | voice + room tone + music → `<cut>-mix.wav` + `<cut>-mix.json` (idea-break rules: hold ≥ 1.5 s, ±0.3 s quiet, room tone ≥ 300 ms, music ducked or sustained, never a cadence mid-segment; −14 LUFS / TP ≤ −1 dBTP) | laptop (ffmpeg) |
| 5 | `captions.py` | mix + timings → `<cut>.vtt`, `<cut>.transcript.txt`, `short.ass` (burned-in Short only); lists cues > 20 cps | laptop |
| 6 | `chapters.py` | `<cut>-mix.json` + ideas[] → `<cut>.chapters.vtt` + `.chapters.txt` (YouTube list) from the **measured** pauses, not `_break` (D-108 d) | laptop |
| 6b | `overlay.py` (R1F) | shot frames + `anchors.json` (from `tools/look-dev/shots.py`) + mix + timings → `overlay.json` (spec §5) + `shots-ov/clips/<shot>.mp4` + `shots-ov/shots-log.json`: labels (token chip + leader + dot that tracks the anchor), day/stage stamp, scale bar, honesty tag, media tag, Lesson idea title + Part chip, legend; `--stills` = one PNG per label for G-Art; `--preview` = track + stills, no clips | laptop (Pillow) |
| 7 | `renditions.py` | clips (or one picture) + mix → `<cut>-master-v<NN>.mp4`, `<cut>-v<NN>-720p.mp4` (Short `720x1280`, burned captions) + `manifest-<cut>-v<NN>.json` (H7); x264 E1 default, `--encoder nvenc` E2 (D-045); never overwrites | laptop |
| 8 | `render_check.py` | final render + mix + overlay track → MM1–MM8 auto items, pace, frames, loudness → into the manifest; the learning designer signs the human items | laptop |
| 9 | `publish_copy.py` | manifest → copy to F: + size/sha256 verify, then `published: true` (D-110 d) | laptop |
| 10 | `play_pack.py` (L3) | signed-off + published manifest + timings + mix + chapters + video-checks → `play/<cut>-vNN.json` + `play/index.json`; prints the `gh release create` line, never uploads (owner asks first); refuses a changed input sha or an overwrite | laptop, no GPU |

Shared code: `rtools.py` (audio I/O, voice activity, two-pass loudness — the M1b `loud.py` method, versioned paths, selftest runner).

**Order in R1b:** 1 voice → 2 timing → 3 shots (through the render queue `tools/render-queue/rq.py`, after the final timings; D-123) → 4 mix → 5 captions → 6 chapters → 6b overlay (renditions then takes `--shots-log <render>/shots-ov/shots-log.json`) → 7 renditions → 8 render check → G-Learn sign-off → 9 F: copy.

## Label overlay (R1F, 15 Dec 2026)
- **Route:** the renderer projects the named points (`anchors.json` per shot, written by `tools/look-dev/shots.py`); `overlay.py` draws in 2D on the PNG frames — no second 3D pass, any engine that writes the same anchors works (D-111 a).
- **Bands** for every rendered cut sit in one file, `bands.json` (D-119: Short subject 38–75 %, captions 76–80 % top-anchored); `captions.py` reads its Short caption top from it. The scratch animatic keeps its own `tools/s1e01-animatic/bands.mjs` (pre-D-119).
- **Per-shot data** in `content/E/episodes/S1E01/render.json` → `shots.<id>.overlay` (`tag`, `lead`, `legend`, `why`) and top-level `overlay.part` (the Part chip: "Gastrulation · Part 1", owner 15 Dec 2026). Format: `tools/look-dev/README.md` §6.
- **Subject box** = the whole fitted subject (R1a's per-frame `bbox`), not the named structure's own outline — stricter than the rule; a label that can only sit on the subject gets `ctx_ok` and a warning for G-Art.
- **Carried + recalled labels** (`carry_of`): a Lesson label still on at a cut, in the same idea, continues as a new entry (dwell counts over the chain; if the voice names it again there it brightens, `lift`); a label the shot sheet lists but the voice named in an earlier shot shows for that whole shot, dimmed, only where `render.json` opts in (`overlay.recall`; D-120 a); carried on, it stays a recall; named by the voice later, it lands fresh. A moving dot that breaks ≤ 12 % or overlaps in a drawn frame is an error in overlay.json and the shots-ov log (kept with the clip, so a skipped re-run repeats it). `render_check.py` checks that `carry_of` points to an earlier first entry of the same text, skips onset + term for carries and recalls, keeps dwell for recalls, and lists recalls under MM7 for the learning designer.
- **One matcher:** a label lands on its word from `shots.py` `WORD` (whole words; a timing token may hold two words); overlay.json writes it as `spoken`, and render_check's MM3/MM7 use the same word.
- **Scale bar (OSB, 19 Dec 2026):** the mm is picked once per shot so the row fits at the shot's **largest** px per unit (a push-in grows the bar every frame): of the lengths that fit, the first that is 6–16 % of the width at the mid frame, else the one nearest 10 %. Short (visual-style §1): the mm chip sits **above** the bar in the axes band (28–34 %) at the 4 % inset, and the row's right edge must stay ≤ `bands.json` `short.axes_max_w` (30 % of the width, measured from the frame's left edge, as G-Art measures it) — the chip alone is ~21 % at cap 32, so chip beside the bar cannot fit. A frame over it is an overlay error; no length that fits is an error. Lesson keeps bar · chip · tag on one row, the bar + chip within the bottom-left stack block. A day/stage stamp run shorter than 0.25 s at a shot's first frames that repeats the previous shot's last stamp (the renderer's state at the cut; R1b SS3 frame 1) folds into the next run, so the stamp changes at the cut; a short first run with new text is kept.
- **Warnings it prints for R1b:** Short framing past the action rail or the caption band (SS1, S02c, S05 per R1a), a label never spoken in the cut, no scale bar on the adult shot (S18 needs a cm bar), the plan older than the final voice.

## What R1 still needs (lock-lane Fix after R1F, or R1b — steps.json)
- **Frames check on moving shots** — `render_check.py`'s frame grabs (black / frozen / size) are a weak check when the camera moves; G-Art still looks at the shots (it is not a substitute for watching).
- **T4 part A + P1.q2 wording** into `s1e01_data.py` (+ rebuild) and the **V-need code** in `tools/s1e01-animatic/` + `tools/m1b-host` — still wait on the owner (open on 15 Dec 2026; R1F.q2 = wait). No N-item was closed in R1T or R1F.
- **Blender shot scripts per engine** — LD1 (`tools/look-dev/`) and R1a own the scene; `shots_render.py` only runs the commands its plan names.
- **Axes gizmo** — `anchors.json` has `axes_px`; `overlay.py` does not draw axes yet (the top-left block / Lesson stack keeps their room).
- **Music** — none for S1E01 (owner, R1F.q3 = none, 15 Dec 2026): `mix.py` runs with room tone only.
- **Laptop steps (R1F.q4, route B — the owner or a laptop chat):** in `apps\venv-parler`, `pip install torchaudio==2.6.0` (matches torch 2.6 cu124) and check `python -c "import torchaudio; print(torchaudio.__version__)"`; then copy the exact Thoma description from the 27 Nov sample round (Studio home `tools/s1e01-animatic/out/voice-samples/`) into `voice_parler.py` `DESCRIPTION` before the first final line — a tools edit, so a laptop chat that holds the lock (route B), never R1b.
