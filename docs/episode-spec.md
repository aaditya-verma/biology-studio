# Episode spec — the one definition of an episode's data (RULES C2)

*(Purpose: the episode file format the episode builder writes, the render pipeline (R1) reads and the player (L3) plays: script lines per profile, shots, builder checks; spec 2 adds learner-paced **ideas** and the **"Meet the parts" primer** (D-107); §5 the render outputs R1's tools read and write. Updated: 1 Jan 2027 · Bio · Fix · S1E05 play files (§6: `APP_TITLE`, optional `about[]`; add only). Before: 28 Dec 2026 · Bio · Content · S1 scripts commit (§2: render.json `overlay.rings`; add only). Before: 26 Dec 2026 · Bio · Fix · Small fixes batch (§3 `title`: `script.json` is the one source; it is drawn in the frame). Before: 24 Dec 2026 · Bio · Fix · S1E03 play files (§6: `cards.core` = the packed episode's own `CORE`; Watch it link order, D-153). Before: 23 Dec 2026 · Bio · Fix · Lesson v06 day stamp (§5: render.json `overlay.stamps`; add only, D-149). Before: 23 Dec 2026 · Bio · Build · episode tools (§2: extra shot + line fields, render.json `build`, `words`, `files`, `overlay.labels`; add only, EPT, D-147). Before: 23 Dec 2026 · Bio · Fix · Lesson S10 corner text (§5 overlay.json strings `hide`; add only, D-145). Before: 21 Dec 2026 · Bio · Build · L3F play files (part 2) (§3 + §6 tap areas per layer when the labels are off at the tap: `region.layers[]`, `region.shot`; add only). Before: 19 Dec 2026 · Bio · Build · L3 player (§3 in-video Check data `checks{}` in `video-checks.json`; §6 play files; add only, D-127). Before: 17 Dec 2026 · Bio · Fix · picture drift + pause check (§5 `frame_count`, `pause_at`: wording only). Before: 17 Dec 2026 · Bio · Fix · timing line length (§5 timings.json: `measured_s`; add only). Before: 15 Dec 2026 · Bio · Fix · R1 tools 2 (§5 overlay.json: fields added by the R1F compositor — anchor, dim_at, carry_of + recall, warnings, errors; add only). Before: 9 Dec 2026 · Bio · Build · R1T render tools (§5 render outputs: voice, timings, overlay track, shot log, mix log, chapters, manifest, render check — add only; D-107, D-108 d, D-110 b, D-111 a). Before: 27 Nov 2026 · Bio · Episode · S1E01 primer (P1F: spec 2 built in `tools/episode/build.py`; §3 gains `kind: primer`, computed `_start`/`_dur`/`_break`, `retired`, spec 2 report fields — add only). Created: 26 Nov 2026 · Bio · Fix · video craft (spec 1 written down as built for S1E01, spec 2 added; docs only, no code yet).)*

## 1. Where episodes live
- **Data (source of truth):** `content/E/episodes/<id>/` — `script.json` (lines per profile), `shots.json` (shot list), `checks.json` (the builder's check report, not the in-video Checks). Episode id `S<season>E<nn>` (`S1E01`).
- **Human-readable copies:** `studio-docs/episodes/<id>/` (brief, script, table read, storyboard); `script.md` is written by the builder, never edited by hand (D-102 (9)).
- **Builder:** `tools/episode/build.py` (+ per-episode data module, e.g. `s1e01_data.py`; `render_docs.py`). It writes the JSON and runs the pipeline checks (lexicon, terms per 60 s, lengths, wpm).
- **Ids are permanent (A2):** line ids, shot ids, idea ids. A dropped id goes into the file's `retired` list and is never reused.

## 2. Spec 1 (as built, S1E01)
**`script.json`**
| Field | Meaning |
|---|---|
| `spec` | format version (`1`, or `2` once §3 fields are present) |
| `episode`, `title` | id + title |
| `wpm` | the script's speech rate by construction (143, D-102 (1)) |
| `profiles{}` | one entry per cut: `lesson` (MBBS Lesson), `general` (General Lesson cut), `short` (9:16 Short) — name, frame, level, depth, type, `length_target` [min, max] s, language, host |
| `scripts{}` | per profile, an ordered list of **lines** (below) |
| `lengths_s{}` | built length per profile (s) |
| `needs{}` | `N1…`: visual/tool needs, each with its owning step |

**Line** (`scripts.<profile>[]`): `id` (profile letter + number: `L` Lesson, `G` General, `R` Short; suffix `a` for a Check's reveal, e.g. `L31a`) · `seg` (segment: a 60–120 s group of ideas, e.g. `"2 The dive"`; chapters are ideas, §3) · `shot` (shot id) · `text` (spoken words) · `facts[]` (card fact refs `E05.01.03#f1`) · `refs[]` (ref, mark, section, cite — filled by the builder from the cards) · `new[]` (new terms introduced on this line, D2) · `hold` (s of picture after the words) · `kind` (optional: `question`, `terms`, `frame`, `reveal`, `check`, `flag-pointer`, `analogy`, `teaser`, `endcard`) · `check` (on `kind: check`: what the Check asks) · `title` (Short chapter title, ≤ 4 words, D8). Fields starting `_` are computed by the builder (`_start`, `_words`, `_dur`); never edit them.

**`shots.json`:** `spec`, `episode`, `shots[]` (`id`, `kind`, `scene`, `day`, `what`, `cams`, `key`, `labels[]`, `tag`, `needs[]`), `needs{}`.

**Optional fields (EPT, D-147; add only):** the builder passes them on as written; no tool draws from them unless stated.
| Field | On | Meaning |
|---|---|---|
| `scene_refs[]` | line | the scene-fact rows the picture under this line takes from, e.g. `E2`; the line still carries a card fact id (S1E08) |
| `draft_dep` · `flex` | line | leans on the exact wording of a draft card · why the line would change with it (S1E05, S1E02) |
| `rows` | shot | scene-fact rows the shot uses (S1E13, S1E15) |
| `v5e` · `cover` · `covered` | shot | does the planned scene cover this shot: step V5e's (`yes`, `no`, `not from V5e`) · which step's scene does (S1E11) · how far, and what is missing (S1E15) |
| `reuse` | shot | the finished shot it starts from, `S1E01/S17` |
| `scene2` · `labels_general` · `tag_also` | shot | a second scene · other labels in the General · a second honesty tag |

A data module sets `EPISODE` and `TITLE`, and may set `FLAG_OK` (the ⚑ facts it may speak, whole refs or a card prefix ending in `#f`; default E05.02.01's, D-029), `TWISTERS`, `SHOT_RULES`, `LEFT_OUT` (lists for `render_docs.py`). Other names (`SLOTS`, `PAUSES`, `RESPELL`, …) are notes for the script chats; respellings live in `respell.json` beside `script.json`.

**`render.json`** (hand-written per episode; keys: tools/look-dev/README.md §6). For its own look and labels an episode adds: `words{label: regex}` (the spoken word a label lands on) · `overlay.labels{label: [[anchor names], [colour tokens]]}` · `overlay.rings{anchor: radius in scene units}` (a ring `overlay.py` draws round that anchor) · per shot `build` (which builder function draws it) and `files[]` (extra files it reads).

**`checks.json`:** builder report — `errors[]`, `warnings[]`, `lengths`, `words`, `wpm_speech`, `wpm_overall`, `new_terms`, `max_terms_per_60s`.

## 3. Spec 2 — ideas + primer (D-107; add only)
Spec 2 only **adds** fields; a spec 1 file stays valid and plays as **Watch** (no idea pauses, no primer chips, no Skip offer; a spec 1 `kind: terms` strip plays as part of the video; C1 opt-in).

**Idea** = one learning objective (H1), 20–60 s, ending on a reveal hold. Episode → segment (60–120 s, `seg`) → idea. Studio playbook §6b.1 has the craft rules.

```json
"ideas": {
  "lesson": [
    {"id": "S1E01.L.i01", "from": "L01", "to": "L07",
     "objective": "<one testable objective (H1)>", "check_by": "<Check line id, quiz item or card id>",
     "title": "<≤ 4 words>", "next_q": "<≤ 6 words, optional>"}
  ],
  "general": [ … ]
},
"primer": {
  "lesson": {"parts": [
    {"term": "<GLOSSARY term>", "line": "L02", "card": "<card id>", "token": "<colour token>", "view": "<still view or ≤ 15° turntable>"}
  ], "hold": 2.0},
  "general": { … }
},
"retired": []
```
| Field | Rule |
|---|---|
| `ideas.<profile>[]` | Lesson profiles only (`lesson`, `general`); **never** `short` (Shorts never pause). Ordered and contiguous, covering every line from the first to the last; the first idea holds the cold open and the primer. |
| `id` | `<episode>.<profile letter>.i<nn>` (`S1E01.L.i03`, `S1E01.G.i02`); permanent (A2). |
| `from`, `to` | first + last line id (inclusive). The break is at the end of `to`'s hold. |
| `objective` | one testable objective (H1); one idea = one objective (RULES D2). |
| `check_by` | what tests the objective (H1): an in-video Check line id (`L31`), an episode-quiz item, or a card id whose Check tests it. Required; the builder fails an idea without one. |
| `title` | ≤ 4 words (D8). **`script.json` `ideas[].title` is the one source (SFB):** the builder writes it, and every other place copies it, never retypes it: the title drawn top-left in the Lesson and General frame (`overlay.py`; a clinical shot shows *Clinical link* instead, a host shot none), the chapters file (`chapters.py`) and the play file (`play_pack.py` → the player's idea pause panel, scrubber tick and transcript head). Shorts have no ideas, so no title. A new wording therefore needs a new video version. `play_pack.py --selftest` fails if a published version's play file and chapters disagree, and notes a script edited since. |
| `next_q` | optional, ≤ 6 words: the open loop the voice already set up (playbook §6b.1). |
| `primer.<profile>` | Lesson profiles only. `parts[]` ≤ 3: `term` (GLOSSARY), `line` (the line that names it), `card` (its concept card), `token` (colour token + pattern = the episode's colour key), `view`. `hold` = end hold, s (2.0). |

**Added in P1F (27 Nov 2026, add only; as built in `tools/episode/build.py`):**
| Field | Rule |
|---|---|
| line `kind: primer` | a primer line (spec 2): the opener (no `new[]`, no facts — it opens on the cold-open question) or a part line (its `new[]` holds the part's term and it carries ≥ 1 fact ref, B1). Primer lines are one block right after the cold open; the spec 1 `kind: terms` strip is not used in spec 2. |
| `ideas.<profile>[]._start`, `._dur`, `._break` | computed by the builder (never edit): start (s), length (s, `from` start → end of `to`'s hold), and the pause point = **0.3 s before the end of `to`'s hold**, so the ±0.3 s no-speech rule holds on both sides of the break; the last idea has no `_break` (the episode ends). |
| `primer.<profile>._start`, `._dur` | computed: primer start + length (opener start → end of the end hold). The builder checks `_dur` against the profile's target (~20 s Lesson, 15 s General) ± 3 s. |
| `retired` (`script.json`, `shots.json`) | ids dropped from this file (A2), e.g. the terms-strip line `L02` / `G02` and shot `S02`; the builder fails if one is used again. |
| `checks.json` `ideas`, `primer_s`, `review_terms` | spec 2 report: each idea's id/from/to/length, primer lengths, and the terms counted as review (term → the Part 0 or core card that introduces it; the builder checks that card). |

**Builder checks (spec 2):** each idea 20–60 s; ideas contiguous and non-overlapping; every break lands at a reveal hold ≥ 1.5 s with no speech within 0.3 s either side, never mid-line, never between a Check and its reveal, never within 10 s after a reveal of a Check, never inside or at the end of the cold open (≤ 10 s) or of the primer (the first idea runs from the cold open through the primer to the first reveal in segment 1); the builder **proposes** breaks snapped to the nearest hold and the story director signs them (G-Story). Primer terms go in their line's `new[]` and count toward D2's ≤ 3 new terms in any rolling 60 s (`max_terms_per_60s`); a term introduced in Part 0, an earlier Part or on a Ready-to-watch core card counts as review (decided at build time, not per learner). Every idea has a `check_by`. `chapters.vtt` (R1) is written from `ideas[]`, one cue per idea titled `title` (chapters = ideas; segments are coarse groups).

**Added in L3 (19 Dec 2026, D-127 d; add only) — in-video Check data `checks{}`:**
Lives in **`content/E/episodes/<ep>/video-checks.json`**, beside `script.json`, **not inside it**: `script.json` is a hashed render input (§5 manifest `inputs{}`), so editing it while a version is built would fail that version's render check (D-127 k). Built by `tools/episode/build.py` (and `video_checks.py`, same rules) from the data module's `VCHECKS`.
| Field | Rule |
|---|---|
| `checks{<line id>}` | one entry per `kind: check` line, and no other line |
| `cut` · `kind` | the profile · `mcq` (answer chips) or `spatial` (tap the region on the held frame; chips are its text alternative) |
| `prompt` | the spoken Check line (our words, already reviewed) |
| `options[]` · `answer` | ≥ 2 unique chips — the script's spoken choices (`check` text) or the layer names · index of the right one |
| `why` · `cite` | the card's words: its Check question's `why` (mcq) or the fact the reveal cites (spatial) · that fact's book section (B1) |
| `card` · `reveal` | the card whose Check or fact it uses (Reviewed or Shipped) · the reveal line `<id>a`, which must follow the Check |
| `region` | spatial only: the GLOSSARY term of the overlay label to tap; the right option must be that term. The packer (§6) turns it into the label's box at the pause; with the labels off at the tap (shot S23) it makes one area per answer option from the shot's own layer points |

## 4. Versioning
- `spec` goes 1 → 2 only when §3 fields are added; readers accept both.
- A new field is added, never renamed or repurposed; removing a field needs a D-entry and a reader update in the same change.

## 5. Render outputs (R1T, 9 Dec 2026; add only)
Written by the R1 tools in `tools/episode/` (README there) into a render folder **outside the repo** (Studio home `out/render/<episode>/<cut>/`, never committed — RULES I8 (2)); read by R1, L3 and the F: copy. All times are seconds on the cut's final timeline (t = 0 at the first frame) unless a field says *line-relative*. Every file carries `"spec": 1` (this section's own version; a new field is added, never renamed — §4). Engine-agnostic (D-111 a): no field assumes one renderer; each shot names its own.

| File (writer) | Shape |
|---|---|
| `voice.json` (`voice_parler.py`) | `voice{}` (the last run) = `model`, `model_path`, `speaker`, `description`, `seed`, `dtype`, `versions{}` (torch, transformers, parler_tts), `respell{}` (term → respelling, D-045); `lines{<line id>}` = `cut`, `file` (WAV, line-relative), `sr`, `dur_s`, `text`, `spoken` (text after respelling), `seed`, `description_sha`, `model_path` (each line keeps the settings it was voiced with — `--only` re-runs). |
| `timings.json` (`timing.py`) | `method` (`tts` · `ctc` · `energy`), `tool`, `lines{<line id>}` = `cut`, `w[]` = `[word, t0, t1]` (**line-relative**, the script's own words in order — the animatic `timings.json` shape), `speech` `[t0, t1]`, `measured_s` (length of the line's WAV in seconds, the same length `mix.py` lays; `tools/look-dev/shots.py --timings` needs it), `approx` (true for `energy`); `compare{}` (written by `--compare A B` into A): mean / max \|Δ onset\| between two methods (the R1 Measure, C4). |
| `shots-log.json` (`shots_render.py`) | `cut`, `fps`, `size [w, h]`, `shots[]` = `id`, `engine` (free text: `cycles`, `eevee-next`, `threejs`, `host`, `still` …), `engine_version`, `settings{}`, `seed`, `frames [first, last]`, `frame_count` (from `shots.py`: whole frames on the cut's timeline, round(end × fps) − round(start × fps), so the picture stays within half a frame of the sound), `clip` (path), `s_per_frame`, `wall_s`, `gpu`, `plan_hash`, `preview`, `size`; top level `fps`, `size`, `preview`, `plan_ids[]` (every plan shot, edit order), `errors[]` — `renditions.py` refuses a log with errors, a missing plan shot, a `--preview` shot or mixed sizes. Shots may mix engines; order = edit order. |
| `overlay.json` (the label compositor, R1) | `cut`, `size [w, h]`, `fps`, `labels[]` = `id`, `shot`, `text`, `term` (GLOSSARY term it names), `t_in` (fade-in start), `t_full` (full opacity), `t_out` (fade-out start), `dot [x, y]` px, `box [x0, y0, x1, y1]` px (text + chip), `leader [[x, y], …]` (optional), `subject [x0, y0, x1, y1]` (optional, the named structure's outline box — the dot must sit inside it, and in Lessons the text outside it), `ctx_ok` (optional: the text may sit on a ctx-dimmed region when distance and off-subject can't both hold, playbook §6b.2), `primer` (true on a primer part's label); `rings[]`, `focus[]` = `{t0, t1}` (accent rings, moving focus); `strings[]` = `text`, `kind` (`label` · `check` · `title` · `caption` · `credit` · `tag` · `legend` · `part` · `stamp` · `other`), `t0`, `t1`; `burned_captions` (bool). Added by R1F (15 Dec 2026, `overlay.py`): `spec`, `tool`, `bands` (the band file); per label `anchor` (the anchors.json point it tracks), `spoken` (the word the label lands on — render_check's MM3/MM7 use it, one matcher in both tools; `term` stays the GLOSSARY term; `dot`/`box`/`leader`/`subject` are its place at `t_full` — the box keeps its offset from the dot while the dot moves), `dim_at` (Lesson: leader + chip dim from here, text stays), `lift [t0, t1]` (a carried label the voice names again: full leader + chip in this span), `carry_of` (id of the label's first entry: a Lesson label continued after a cut, or with `recall: true` a label named in an earlier shot and shown by state — render_check checks onset, term and dwell on the first entry only); `rings[]` items may carry `shot`; `warnings[]`, `errors[]`. Strings kind `part` = the Lesson Part chip. Added by S10C (23 Dec 2026, D-145): strings may carry `hide` [[t0, t1], …] — the string fades out over 0.3 s before t0 and back in after t1 (render.json overlay `corner_fade`: our cell's ring passes under a corner string); add only. Added by V06 (23 Dec 2026, D-149): render.json top-level `overlay.stamps` {shot: "text"} gives the `stamp` string of a shot whose picture has no day, stage or size (a 2D diagram); never over a real day (error, B2); add only. |
| `<cut>-mix.json` + `<cut>-mix.wav` (`mix.py`) | `cut`, `sr`, `dur_s`, `lines[]` = `id`, `start`, `end` (final timeline), `ideas[]` = `id`, `to`, `break_planned` (the builder's `_break`, timeline of the plan), `gap [t0, t1]` (measured narration silence after `to`), `pause_at` (= gap end − 0.3 s; the player's pause point; with `--timings` no word may be within 0.3 s of it, but the next word may be timed up to 0.1 s before its sound), `room_tone_ms`, `room_tone_dbfs`, `music_db` (music gain at `pause_at`, null = no music), `segment_end` (bool); `music[]` cues as mixed; `loudness{}` = `I`, `TP`, `LRA` (measured on the mix); `errors[]`, `warnings[]`. |
| `<cut>.chapters.vtt` + `<cut>.chapters.txt` (`chapters.py`) | one WebVTT cue per idea, titled `title`, from `mix.json` `pause_at` — **never** from `_break` (D-108 d); the `.txt` is the `0:00 Title` list for the YouTube description; `<cut>.chapters.json` holds the cues, Δ vs `_break`, `errors[]` (nothing is written when there are errors). |
| `<cut>.vtt`, `<cut>.transcript.txt`, `short.ass` (`captions.py`) | captions from the final word timings (H5); Lesson VTT toggles only; Short: burned-in kinetic ASS + VTT (playbook §6b.2); `<cut>.captions.json` = cue list, cps over `CPS_MAX`, `errors[]`. |
| `manifest-<cut>-v<NN>.json` (`renditions.py`; `render_check.py` adds `render_check`) | H7: `episode`, `cut`, `version`, `created`, `scene_hash` (sha256 over `script.json`, `shots.json` and every scene file the shots name), `inputs{path: sha256}`, `tools{}` (tool + version: ffmpeg, Blender, Python, this repo's commit), `gpu`, `shots[]` (from `shots-log.json`: **engine per shot**), `settings{}`, `seed`, `voice{}` (from `voice.json`), `timings{}` (method + per-line words), `label_onsets[]` = `id`, `term`, `t_in`, `t_word`, `delta`, `mix{}`, `chapters{}`, `render_check{}`, `master{}` = `file`, `bytes`, `sha256`; `side_files{}` = kind → `file` (`<cut>-v<NN>.chapters.vtt`, `.chapters.txt`, `.vtt`, `.transcript.txt`, `.ass` — copied into the version so each version publishes its own) + `sha256`; `renditions[]` = `file`, `rung`, `size`, `encoder`, `bytes`, `sha256`, `mb_per_min`, `loudness{}`; top level `errors[]` (`publish_copy.py` refuses while any) and `published` (false until the F: copy). `render_check.py` reads the version's own `side_files` chapters + captions and fails if the video is not this version's master/rendition or an input changed since the version was built. |

**Names** (these tools' names; playbook §9.5's pattern is followed in spirit — cut + version in every name — and the exact spelling here is what D-112 records): `<cut>-master-v<NN>.mp4`, `<cut>-v<NN>-<rung>.mp4` (rung `720p`, `1080p` once Measured — D-033; Short `720x1280`). A file that exists is **never overwritten** — the tools refuse and the next version is `v<NN+1>` (H7).

**Render check (`render_check`, MM1–MM8, playbook §2):** `items{MM1…MM8}` = `auto` (`pass` · `fail` · `na`), `human` (`pending` · `pass` · `fail` · `na` — only the learning designer sets `pass`/`fail`, with `render_check.py --sign`, never the check itself), `signed_by`, `signed_at` (set by `--sign`), `fails[]`, `note`; `video_sha256`, `pending[]` (items still to sign), `complete` + `incomplete[]` (false after `--only`, `--preview` or no video — such a run is recorded but can never be signed off), `signed_off` (complete + auto ok + nothing pending + no human fail; `publish_copy.py` refuses until true; a re-check keeps a sign-off only while the video and that item's auto result are unchanged); plus `pace` (term lines ≤ 165 wpm; other lines outside 130–150 wpm → human ruling, H6), `frames` (size, fps, duration vs the mix ±0.1 s, a sampled frame per label shows it), `loudness` (−14 ±0.5 LUFS, TP ≤ −1 dBTP, H6), `ok`, `ran`, `tool`. Limits are one `EDIT:` block in `render_check.py`, copied from D-107: label ≤ 3 words, distance ≤ 12 % of the short side, onset −0.3 … +0.5 s, dwell 1.5 s Lesson / 1.0 s Short, idea 20–60 s, break hold ≥ 1.5 s, no speech ±0.3 s, room tone ≥ 300 ms, no break < 10 s after a Check's reveal.

## 6. Play files (L3, 19 Dec 2026; D-127 b; add only)
The app can't read the render folder (§5, outside the repo), so `tools/episode/play_pack.py` turns one **published** version (`errors: []`, `render_check.signed_off`, `published`) into small text files in **`content/E/episodes/<ep>/play/`** (every file carries `"spec": 1`):
| File | Shape |
|---|---|
| `index.json` | `episode`, `title`, `cuts{<cut>: {v, file}}` — the newest play file per cut (an empty `cuts{}` = nothing published yet) |
| `<cut>-v<NN>.json` | `episode`, `title`, `cut`, `version`, `fixture` (false), `question` (the cold open's question sentence, or the data module's `PANEL_Q[<cut>]` when that has no noun of its own); `title` = the script's, or the data module's `APP_TITLE` when that is too long for a button, `frame` (`16:9` · `9:16`), `duration`; optional `about[]` = the data module's `ABOUT[<cut>]`, one paragraph each: the release's public text, shown as *About this video* under the transcript (S1E05L; absent = nothing shown); `ideas[]` = `id`, `title`, `next_q`, `objective`, `check_by`, `from`, `to`, `start`, `end`, `pause_at` (the **measured** mix value, never `_break`; null on the last idea); `primer` = `start`, `end`, `parts[]` (`term`, `card`, `line`, `start`) or null; `checks[]` = the §3 entry + `line`, `at` (the Check line's last word + 0.3 s), `reveal_at`, `region` = `{term, box [x0, y0, x1, y1] as 0–1 of the frame, label}` (spatial) or null — labels off at the tap: `label` null + `layers[]` = `{option, term, box}` (one per answer option, from the shot's `anchors.json`: neighbours meet halfway, a wrong layer stops a quarter gap short of the right one because the layers curve, the outer two reach one gap further, sides = the subject's box) + `shot` + `anchors_sha` (the manifest does not list `anchors.json`, so its sha256 is recorded here, not checked); the player scores the layer tapped, and a tap on no layer is not an answer; `lines[]` = `id`, `start`, `end`, `text`, `idea`; `labels[]` = `term`, `t` (the transcript bolds a label's term at its time); `cards` = `core[]`, `support[]` (B5, Ready to watch; core = `CORE` in the episode's own data module; the app's *Watch it* picks the episode whose core card it is, then the Level's cut, then teaching idea → primer → closing recap, D-153); `media` = `host` (`github-release`), `tag` (`media-<ep>-<cut>-v<NN>`), `rungs[]` (`rung`, `file`, `bytes`, `sha256`, `size`); `captions` = `vtt` (file or null), `burned` (Short); `chapters`; `manifest_sha`; `tool` |
| `<cut>-v<NN>.vtt`, `<cut>-v<NN>.chapters.vtt` | the version's captions (Lessons only; a Short's are burned in) and chapters — our own words |
The video is **not** in the repo: it is the Release asset `<host><tag>/<file>` (`CONFIG.player.host`). **Packer refusals:** a manifest that is not signed off or published, or has errors; an input, video or side file whose sha256 differs from the manifest; a `pause_at` with a word within 0.3 s (the word after may be timed 0.1 s early, as `mix.py`); chapters ≠ ideas; a Check with no time or (spatial) neither a label box nor layer points; a play file of that version that would change (H7). **Fixtures** (testing only): `play_pack.py --fixture` writes `tools/layout-check/fixtures/play-<ep>-<cut>.json` from `script.json` (`_start`, `_break`, a made-up tap box, `fixture: true`, `media: null`) for `?test=1&fixture=player`.
