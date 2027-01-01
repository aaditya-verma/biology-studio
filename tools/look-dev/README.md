# tools/look-dev — the Blender look + the S1E01 shot builder

*(Purpose: spec + how-to for the LD1 look-dev script. It builds one Blender shot in the D-041 look and measures it in Cycles and Eevee Next, so the render plan is set from Measured numbers (RULES C4). Owner docs: `studio-docs/build/visual-style.md` §1–§10, D-111. Updated: 1 Jan 2027 · Bio · Build · S1E02 builder port (§11: builder `membrane`). Before: 29 Dec 2026 · Bio · Build · S1E05 builder port (§10: builder `entry`; §9: yolk stalk, allantois and tail gut). Before: 29 Dec 2026 · Bio · Build · S1E13 builder port (§9: builders `fold`, `wall` and `fold_wall`). Before: 28 Dec 2026 · Bio · Build · S1E08 builder port (§8: builders `body` and `pot`). Before: 27 Dec 2026 · Bio · Build · S1E11 builder port (§7: builder `mesoderm`, the app's own shapes, orthographic camera). Before: 23 Dec 2026 · Bio · Build · episode tools (§6: any episode, one builder function per kind of picture; EPT, D-147). Before: 20 Dec 2026 · Bio · Fix · S15P notochord plate (cross-cut plate stage: sheet keeps its depth, plate cells span it). Before: 20 Dec 2026 · Bio · Fix · S15 day-16 scene (D16: no HANDOVER, `dof_track`, marked cell turns meso orange). Before: 17 Dec 2026 · Bio · Fix · picture drift + pause check (shots cut on the cut's timeline); 15 Dec 2026 · Bio · Build · R1a scene build (module split, §6 shot builder); 14 Dec 2026 · Bio · Build · LD1 look-dev (new).)*

GPU lane, no lock (D-105, D-110, D-111 a): LD1 and R1a write this folder. Changes after R1a go through a lock-lane Fix.

| File | What it owns |
|---|---|
| `scene.py` | the look: tokens, materials, lights, background, engine settings, masked grade, the ΔE00 probe. First half = the LD1 v1.3 look, unchanged; second half = the R1a look (LD1.q5 = carry) |
| `disc.py` | the embryo geometry as a function of the day (numpy only, no Blender); `--selftest` |
| `shots.py` | every S1E01 3D shot: segments, cameras, marked cell, label anchors, manifests (§6) |
| `shapes.mjs`, `shapes/` | the app's own 3D shapes for the builder `mesoderm` + their fingerprints (§7) |
| `bodies.mjs` | the app's own body shapes for the builder `body` (§8) |
| `folds.mjs`, `shapes/fold.json`, `shapes/wall.json` | the app's own shapes for the builders `fold` and `wall` + their fingerprints (§9) |
| `look_dev.py` | the LD1 hero shot (§1–§5), now on top of `scene.py` |

## 1. The LD1 hero shot
**"Cut across the disc"**: the day-17 cross-section. Lesson **S13**, lines L16–L17, General G12 (LD1.q3).

| | |
|---|---|
| Stage | day 17 · CS07 · disc ~0.4 mm long (`sc-E00.01.04` day 17: length 4 units, width ratio 0.72, pear 0.35; 1 unit = 0.1 mm) |
| View | from the head (cranial), looking caudally at a transverse cut through the primitive streak; dorsal up |
| Layers (dorsal → ventral) | amnion (`ctx`) · amniotic cavity · ectoderm (`ecto`) with the **primitive groove** in the midline, flanked by low primitive ridges · mesoderm (`meso`), spreading out from the streak to the disc margin · endoderm (`endo`) · yolk-sac cavity · yolk-sac wall (`ctx`) |
| Cell level | dorsal surface: displaced Voronoi cell domes + cell-border bump; cut face: instanced cells per layer (columnar ectoderm, packed round mesoderm cells, flat endoderm cells) in front of a solid backing slab, so no gap reads as a lumen (visual-style §4) |
| Look | Principled BSDF with **random-walk SSS** on the three layers (mesoderm readable, never near-black, M1 G-Art note) · thin coat + transmission on the **membranes only** · soft key from cranial-dorsal · **warm backlight rim** from caudal · **AgX** view transform · macro **DOF** focused on the cut face · **one push-in** (subject 45 % → 60 % of frame height; subject = amnion top to yolk-sac floor) · **grade LUT** (warm) on background, light, dust and `ctx` only: the three layers are masked out by cryptomatte (D-041 (2), visual-style §5) · background dust, out of focus, slow, sparse |
| Colours | D-031 tokens (`--g-ecto #0072B2`, `--g-meso #D55E00`, `--g-endo #E6CF3A`, `--g-ctx #828A99`), each with its pattern (ecto dots, meso diagonal lines, endo horizontal lines; H5). Labels, axes, scale bar, day stamp and the honesty tag are **off** for look-dev; they are 2D overlays added in R1. |
| Honesty | layer thickness and cell size exaggerated for readability (tag "Not to scale", as in shots.json S13) |
| Not built (simplifications, for the shot sheet `exaggerations[]` / description) | the marked mesoderm cell and its plum ring (an R1a overlay) · the notochordal process · the extraembryonic mesoderm lining the amnion and yolk sac · the chorionic cavity · the connecting stalk |

**Engines (LD1 gates, 14 Dec 2026):** **Cycles = final, Eevee Next = preview only.** G-Art and G-Sci sign off on Cycles frames only: Eevee's dorsal ectoderm renders flatter and darker, and its amnion shows a white fringe at the apex, so Eevee frames would mislead a review (G-Art r3, G-Sci r3).

## 2. Use
Run with the system Python (3.12). The script starts Blender itself (4.5 LTS, `--factory-startup`), samples VRAM with `nvidia-smi` while Blender renders, encodes the frames with ffmpeg and writes the manifest. Long runs go through `tools/live/live.py` (RULES I9).

```
python tools/look-dev/look_dev.py --dry-run                         # print the plan, run nothing
python tools/look-dev/look_dev.py --preview --engine eevee          # quarter-cost check: 640x360, few samples, every 4th frame
python tools/look-dev/look_dev.py --engine cycles                   # the Measure: 8 s, 720p, 24 fps, 192 frames
python tools/look-dev/look_dev.py --engine eevee --res 1080 --frames 1-24   # 1080p sample for the projection
python tools/look-dev/look_dev.py --only still --engine cycles --frames 96  # one frame + the ΔE00 probe
python tools/look-dev/look_dev.py --project                         # project every S1E01 cut from the manifests
python tools/live/live.py "LD1 cycles 720p" -- python tools/look-dev/look_dev.py --engine cycles
```

| Flag | Meaning |
|---|---|
| `--engine cycles\|eevee\|both` | Cycles (OptiX device, OptiX denoiser) or Eevee Next. Default `both`. |
| `--frames A-B` or `N` | frame range (default `1-192`) or one frame |
| `--res 720\|1080\|WxH` | output size (default 1280×720, 16:9 Lesson frame, visual-style §10) |
| `--samples N` | override the samples (Cycles default 128 with adaptive sampling; Eevee 64) |
| `--seed N` | the seed for the cell layout and Cycles noise (default 17) |
| `--only build\|still\|anim\|encode` | one stage: save the `.blend` only · one frame + the ΔE00 probe · the frames · encode existing frames |
| `--preview` | 640×360, Cycles 32 / Eevee 16 samples, every 4th frame (RULES I5) |
| `--debug` | verbose Blender log, axes empty + bounding boxes shown, `.blend` saved next to the frames |
| `--dry-run` | print the commands, paths and settings; start nothing |
| `--out DIR` | output root (default Studio home `renders\look-dev\`, outside the repo) |
| `--project` | read the manifests in `--out` and print the cut projection (§4) |
| `--blender PATH` | Blender exe (default `C:\Program Files\Blender Foundation\Blender 4.5\blender.exe`) |

**Tuning only:** the environment variables `LD1_ALBEDO` (JSON, e.g. `{"ecto": "#00538F"}`) and `LD1_LAYER_SAT` override the render albedo and the layer-only saturation for a probe loop (`--only still`). A run with either set prints `TUNING OVERRIDE`, records them under `settings.tuning` (so they enter the scene hash), and `--project` skips it. Measure runs never set them.

**Guards:** `--out` inside the repo is refused. Cycles without an OptiX device fails unless `--debug` is set. A render with missing frames, a failed encode or no ffmpeg on PATH exits non-zero.

## 3. Outputs (never in the repo)
`<out>/<engine>-<res>-<frames>/`: `frames/frame_####.png`, `ld1-<engine>-<res>.mp4` (x264 veryfast crf 23, yuv420p, D-112 d), `timing.json` (per-frame seconds), `manifest.json`, `probe/` (still: final frame + cryptomatte masks + ΔE00 per layer), `scene.blend` (`--debug` / `--only build`).

**Manifest (H7):** scene hash (sha256 of this script + `scene.py` + the settings JSON) · Blender version + build hash · NVIDIA driver + GPU name + VRAM · engine + device + denoiser · samples · resolution · fps · frame range · seed · s/frame (mean, median, first, max) · total wall time and render time · peak VRAM (absolute and above the idle baseline) · mp4 size + sha256 · subject share of frame height at the first and last frame · ΔE00 per layer (still probe).

## 4. Projection
`--project` reads every manifest under `--out` and estimates each S1E01 cut at 720p and 1080p: Short 51.8 s · Lesson primer 20.7 s · Lesson body 307.9 s (328.6 − primer) · General 189.5 s (script.json `lengths_s`, `primer._dur`), at **30 fps** (visual-style §1; LD1 measures at 24 fps per frame, so the frame time carries over). A night = 8 h of render. Assumes every shot costs what this hero shot costs, so the result is an estimate, not a Measured value.

## 5. Edit points
`# EDIT:` blocks: tokens, materials, lights and grade (ASC CDL slope/offset/power) at the top of `scene.py`; geometry, camera, sample counts and cut lengths at the top of `look_dev.py`.

## 6. shots.py — every 3D shot of an episode (R1a; `--episode`, EPT)
**Another episode (EPT, D-147):** `--episode S1E03` reads that episode's folder; before it has a voice, the planned lengths. **New look code = a new top-level builder function**, picked by the shot's `build` in render.json (`embryo` default, `adult_disc` = S1E01 S18) and one `elif build == "…"` in `blender_main`; keep its colours and sizes in its own constants, its own layers in `EXTRA_LAYERS`. Then no finished shot of any episode changes its look id. An edit to a shared function, `scene.TOKENS_ALL` or `scene.LAYERS` changes every shot that uses it. More render.json keys: top-level `words` (label → spoken word, regex) and per shot `build`, `files` (extra files the builder reads: they join the look id).

Reads `content/E/episodes/S1E01/shots.json` (generated: never hand-edit), `render.json` (hand-edited: state + cameras per shot), the scene files and the word timings. Host shots (S01, S24) and the 2D diagram (S21) are not built here.

```
python tools/look-dev/shots.py --check                                        # data rules for render.json, renders nothing
python tools/look-dev/shots.py --shot S13 --cam lesson --at 0.1,0.5,0.9       # Cycles stills at shares of the shot
python tools/look-dev/shots.py --cut short --engine eevee --preview --step 3  # moving previews (10 fps), every Short shot
python tools/look-dev/shots.py --cut lesson --cam lesson --plan plan.json     # a plan for tools/episode/shots_render.py (R1b); write it again after any edit: the runner re-renders a shot only when its plan entry changed
"C:\Program Files\Blender Foundation\Blender 4.5\4.5\python\bin\python.exe" tools/look-dev/disc.py --selftest   # needs numpy
```

| Flag | Meaning |
|---|---|
| `--shot`/`--only S13,S04` · `--cut lesson\|general\|short` · `--cam lesson\|short` | what to render (default: every shot of the Lesson cut, both cameras; the Short cut has `cam_short` only) |
| `--engine cycles\|eevee` | Cycles = finals, Eevee Next = previews only (D-117) |
| `--at 0.1,0.9` · `--frames A B` · `--step N` | stills at shares of the shot · a frame range · every Nth frame |
| `--res 720\|1080\|W H` · `--samples` · `--seed` · `--preview` | size, quality; `--preview` = half size, few samples |
| `--timings FILE` | word timings (default: the animatic's; R1b passes its own) |
| `--probe` | stills: layer masks + the D-118 check (the grade's own shift ≤ 8; rendered ΔE00 reported only) |
| `--out DIR` · `--plan FILE` · `--dry-run` · `--debug` · `--check` · `--blender` | as named; `--out` inside the repo is refused |

**Outputs** (default Studio home `renders\r1a\`, never in the repo): `<stills|clip>/<cut>-<shot>-<cam>-<engine>-<res>p/` with `frames/` (PNG + `anchors.json` + `blender.json`), an mp4 for clips, and `manifest.json` (H7). `anchors.json` gives R1b's overlays, per frame: label anchors and the subject's box (shares of the frame, top-left origin), day, stage, size, pixels per unit, the axes' screen directions. A re-render replaces its folder.

### render.json
`trace.t-meso` = the marked cell's path and `trace.ghosts` = the earlier cells (scene-spec §6 keys: `day`, `x` cranial and `y` left as shares of the half-length and half-width, `in` = layer). `shots.<id>.segs[]`, or `<id>_<cut>` where a cut differs:

| Key | Meaning |
|---|---|
| `f` | `[from, to]` share of the shot; segments tile it |
| `day` | number, `[a, b]` or `[[f, day], …]`; every state value below takes the same three forms |
| `scene`, `cut`, `sacs`, `pitch` | scene file (days 15–17 always take size, stage, streak and layers from `sc-E00.01.04`; `sc-E05.02.01` adds the notochord and day 18; the two files hold the same day-16 and day-17 values (D16, D-129), so nothing is blended at day 17) · cut plane (`["x", at]` crosswise, `["y", at]` lengthwise) · amnion + yolk sac on/off · cell size |
| `mix`, `dim`, `alpha`, `glow`, `hl` | epiblast → ectoderm 0..1 · grey-out and see-through per layer · glow on the `node`, `streak` or `both` |
| `cell`, `squash`, `ghosts`, `stream`, `ring` | marked cell (1, a track, or the line id it appears on; grey `ctx` in the epiblast + streak, turning to `MARKED_TINT` = meso between the trace key before its first `in: mesoderm` key and that key, 15.93 → 16 — R1b.q6, shots.py 1.2) · its squeeze at the streak · earlier cells · midline stream (1, or the share of the segment where it starts) · plum ring: `cell`, `node`, `streak`, `caudal`, `entry` |
| `cam_lesson`, `cam_short` | `az`, `el` (0 = seen from the head, −90 = from the right, 180 = from the tail), `fit` (what is measured), `fill` (its share of frame height, 0.45–0.60), `pan`, `follow` (1 = re-measured each frame, for a subject that grows or travels). One `[a, b]` per camera = the one move. `cam_short` inherits `cam_lesson`. |
| `noto_look` | `[cell size, plate width, 1 = rod all the way to the node]`: how the notochord is drawn from above (S02d only) |
| `overlay` (per shot, not per segment) | read by `tools/episode/overlay.py`, not by shots.py: `tag` (the one honesty tag, overrides the visual-style §15 order) · `lead` (`true` or a list of label texts: fade in 0.3 s before the word, from the first frame if the word is at the start) · `recall` (`true` or a list of label texts: a label the voice named in an earlier shot shows for this whole shot by state, dimmed — D-120 a) · `legend` (segment mode) · `why`. Top-level `overlay.part` = the Lesson Part chip text |
| rare camera keys | `at` (`[x, y]`: where the subject's centre sits, shares of the frame) · `fstop` (depth of field) · `dof_track` (`true`: the f-stop follows each frame's camera distance instead of the mid-shot one, so a push-in stays sharp to its end; off by default, D16) · `rig` (light distance factor) · `why` (the reason for a `fill` outside 0.45–0.60) |

The camera stands still in the first 0.5 s of every label (`--check` tests the easing; every render tests the real camera and stops if it moves). The marked cell is kept in frame by one constant sideways shift per segment. **Simplifications** (shot sheet, "Not to scale"): layer thickness and cell size exaggerated · the marked cell and earlier cells drawn on the cut face, larger than their neighbours · notochord drawn as rows of seven cells · no chorionic cavity, connecting stalk or extraembryonic mesoderm · the sacs are left out of S15–S17 and the S02d section (the scene file says so too) · the S02d hold draws the rod all the way to the node and wider than life · the notochordal process, the oropharyngeal and the cloacal membrane are not drawn in the `sc-E00.01.04` shots, so there mesoderm crosses the midline cranial to the node · in a cross cut (S15) the flat notochordal plate is one row of tall cells from the ectoderm to the endoderm's base; the mesoderm keeps its depth beside it, and as the plate rolls up the endoderm stays closed and rises in a narrow slot to touch it until the rod has formed (S15P, `disc.py` `plate_fill`, `arch_depth`; 0 in every other view, so no other shot's geometry changes; the selftest checks both) · S18 uses our own simplified spine segment, not the Z-Anatomy mesh.

**Edit points:** `# EDIT:` lines in `scene.py` (edges, nucleus, light power, tissue colours), `disc.py` (thickness, groove, node, cell size, S15P plate: `PLATE_FILL_FOLD`, `PLATE_FILL_SLOT`, `PLATE_FILL_WIDE`) and `shots.py` (lens, depth of field, framing, Cycles paths). `R1A_TUNE` (JSON of Cycles settings) is for timing tests only; it is recorded in the manifest.

## 7. Builder `mesoderm` (S1E11): the app's own shapes
Draws the same shapes as the app's 3D scenes, in the studio look. `shots.py` `mesoderm_shot` builds and renders the whole shot with its own camera and frame loop, so no other shot's look id changes. Outputs as in §6. Needs Node (PATH or `C:\Program Files\nodejs`).

**render.json**, per shot: `build: "mesoderm"`, `files: ["tools/look-dev/shapes/<state>.json"]` (each state the shot uses). Per segment:

| Key | Meaning |
|---|---|
| `state` | `trunk` = slice of the trunk, days 18–20 (`sc-E07.01.01`) · `back` = whole embryo from the back, days 20–24 (`sc-E06.01.02`) · `pair9` = the cut at somite pair 9, days 24–30 (same scene); its cut face is always at x = 0 |
| `scene`, `day` | that scene file · a day, `[a, b]` or `[[f, day], …]` (drawn in steps of 0.01 day) |
| `lit` | `[[share of the shot, parts], …]`: the parts that keep their colour from then on, the rest goes grey; `null` = all in colour. Fades over 0.3 s. One outline rule: a lit part of a cut face gets a white outline (`trunk`: every part; `pair9`: the somites, as loose cells have no flat face); the back view has no cut face, so none. While the lateral plate splits (day 18 to 20) the line between the two sheets fades in as the gap opens (`MESO_SEAM`) |
| `cam_lesson`, `cam_short` | orthographic: `az` (180 = from the tail end, the embryo's left on the left), `el` (90 = from the back), `ortho_mm` (mm per frame height, so size bars are exact), `look` (`[x, y, z]`, 0.1 mm: the point that sits at `at`), `at` (`[x, y]`, shares of the frame). Each one value or `[start, end]`. More than one moving needs a `why`. No `fill`, no share rule |
| `ring` | the name of the anchor a ring should sit on (`s9-lower-edge`). This builder only writes the anchor; `tools/episode/overlay.py` draws the ring |
| `build` (on a segment) | `arm`, `host` …: a plate made elsewhere fills this part; here it is an even dark frame |

Parts: trunk `neural surface notochord paraxial intermediate parietal visceral endoderm amnion yolk` · back and pair9 `neural surface notochord endoderm somites sclerotome` (back also `paraxial`). Crest cells are never drawn (not in this episode). Anchors: each trunk part + `lateral`, `cavity` (from about day 18.1), `somite` (back), `neural-cut`, `s9-lower-edge` (pair9); no suffix = the embryo's right, `_b` = its left.

**Shapes:** `shapes.mjs` asks the app's code (`src/js/14-scene3d.mjs`) for the shapes of each day while rendering. `shapes/<state>.json` holds fingerprints of a few days and is part of the look id. So an app change that leaves these shapes alone voids nothing; one that moves them fails `shots.py --check` and stops the render with a message:
```
node tools/look-dev/shapes.mjs --check            # same shapes as accepted?
node tools/look-dev/shapes.mjs --write --dry-run  # what would change; without --dry-run: accept (new look ids)
```
**Same picture as the frame before** (nothing moves, no light change) is copied, not rendered (`copied` in `blender.json`).
**Not to scale:** cell size larger than life. Day 18 draws the lateral plate as one sheet; just after it, two. **EDIT:** the `MESO_*` constants in `shots.py`.

## 8. Builders `body` and `pot` (S1E08)
Both build and render the whole shot with their own camera and frame loop, so no other shot's look id changes. Outputs as in §6. A frame that shows the same as the one before is copied (`copied` in `blender.json`). A segment with its own `build` (`host`, `ruler` …) is a plate made elsewhere: here an even dark frame.

**`body`**: the whole body at day 21, 28, 35 or 56, as one smooth skin over the app's own shapes (`sc-E06.00.01`) plus S1E08's touches (`BODY_TOUCH`, `BODY_ADD`: short cut cord, open folds, paddle, face). Needs Node.

| Key (per segment) | Meaning |
|---|---|
| `scene`, `day` | `sc-E06.00.01` · 21, 28, 35 or 56 (no days between) |
| `cam_lesson`, `cam_short` | orthographic: `az` (90 = the embryo's left side; a pair = the body turns, light and background stay), `el` (one value), `ortho_mm` (mm per frame height, so size bars are exact; a pair = push-in, then `fill` is a pair too), `at` (where the body's centre sits). A `cam_short` without `ortho_mm` keeps the body at its `fill` |
| `bodies` | `[[day, place], …]`: a line-up at one scale. 16:9 = side by side, place = x, all at height `BODY_LINE_Y`; 9:16 = one above the other, place = y, all at `BODY_STACK_X`. Each body in its `BODY_POSE`. A line-up renders only in its own cut's frame (S09 has no `cam_short` picture) |

Anchors: each tube of the scene (`arm`, `cord`, `head` …; of a pair the side nearest the camera), `crown`, `rump`; in a line-up `arm@35` and so on.
**Shapes:** `bodies.mjs` asks the app's code for them while rendering. `BODY_PRINT` holds the accepted fingerprints: if the app's code or scene moves a shape, `--check` and the render stop until somebody has looked at the bodies and put in the new values. The queue remembers a `--check` result until an input file changes: after a repair in the app's code or a Node fault, restart the runner.
**Drafts:** in Eevee the lens is stopped down with the camera's scale (`BODY_EEVEE`), because Eevee blurs an orthographic picture more the larger it is and Cycles does not. Finals are not touched. Bright edges and gloss are weaker in a draft: judge light on Cycles frames.
**Skin store:** `<Studio home>\renders\cache\body*.npz` (day 56 takes about 35 s to make). Safe to delete.

**`pot`**: S10, a plain grey pot pressed by a round wooden tool. Per segment `view`: `wide` (before the press), `soft` (soft clay dents), `firm` (firmer clay barely marks, the soft one beside it). Camera fixed, 16:9 only (another shape is refused). S1E08's `render.json` has no S10 entry yet: until a render chat adds it, the runner makes no pot shot. Tag "Not to scale". No scene file, no grade.

**EDIT:** the `BODY_*` and `POT_*` constants in `shots.py`.

## 9. Builders `fold`, `wall` and `fold_wall` (S1E13; `wall` also for S1E15 and S1E16)
The folding body as two cut faces, in smooth motion. Each builds and renders the whole shot with its own camera and frame loop, so no other shot's look id changes, and a change of one kind leaves the other kind's look ids alone. Outputs as in §6. Needs Node. A frame that shows the same as the one before is copied.

| Builder | Shows | `state`, `scene`, days |
|---|---|---|
| `fold` | the midline cut, seen from the embryo's left, head on the left | `fold` · `sc-E06.03.01` · 18–35 |
| `wall` | the slice across the trunk, seen from the tail end, the embryo's left on the left | `wall` · `sc-E07.01.01` · 18–28 |
| `fold_wall` | both in one shot, a hard cut between them (S1E13 S19) | per segment |

**render.json**, per shot: `build`, `files: ["tools/look-dev/shapes/<state>.json"]` (each state used). Per segment:

| Key | Meaning |
|---|---|
| `day` | a day, `[a, b]` or `[[share of the segment, day], …]`: one movement through all keys (slow in, slow out, no stop at a key in between). Two equal days = a hold |
| `lit` | as §7. Fades over 0.3 s. `wall`: a lit part gets the white outline; `fold`: none, its sheets are too thin |
| `cam_lesson`, `cam_short` | orthographic. `az`, `el` (`fold` 90, 0 · `wall` 180, 8) · **`fit`** (frame height as a multiple of the day's own frame: the body keeps its size on screen while it grows) or **`ortho_mm`** (mm per frame height: it grows on screen), one of the two · `look` = a point of the cut `[a, b]` in 0.1 mm (`fold` head, back · `wall` left, back) or an **anchor's name**, which the camera then follows · `at`. Each one value or `[start, end]`; more than one moving needs a `why` |
| `ring` | the anchor a ring sits on (`gap`, `mouth`, `cloaca-end`); drawn by `tools/episode/overlay.py` |
| `build` (on a segment) | a plate made elsewhere (`host` …): here an even dark frame |

**Lit parts.** fold: `amnion yolk lining stalk allantois ectoderm neural mesoderm heart septum endoderm liver lung pancreas` (`yolk` = the sac's wall, `lining` = its endoderm; the end membranes go with `ectoderm` and `endoderm`, one layer each). wall: `neural surface notochord paraxial intermediate parietal visceral endoderm amnion yolk`. The yolk sac has the endoderm yellow in both (drawn as its lining), so `yolk` in `wall` is yellow, not grey.
**Anchors.** fold: every shape of the scene, also those it does not draw (`foregut midgut hindgut cloaca mouth cloaca-end duct yolk-sac`, `gap` from day 27.5, as the even speed moves the days between two keys). A name is there only on the days its shape is. wall: every part + `cavity mesentery exo`, `somatopleure` (between skin and parietal sheet), `splanchnopleure` (between visceral sheet and endoderm), `place-above`, `place-inside`, `place-below` (amniotic cavity · body cavity · gut or yolk sac, beside the lateral plate); no suffix = the embryo's right, `_b` = its left.

**Shapes:** `folds.mjs` asks the app's code for all days of a segment in one call; fingerprints and commands as §7 (`folds.mjs --check`, `--write`, `--dry-run`). It changes these things in the app's shapes, each an EDIT constant: an even speed through the key days (`EVEN`; key days stay exact) · parts grow in over 0.6 day, never before their first day (`GROW`; buds out of the gut lining, the heart out of the gut's wall over 1.2 days) · days 18 to 22, head end: the gut lining and the yolk sac's lining meet (`WELD`), plain mesoderm (`rim`) closes the rim and turns into the septum from day 20 (`RIM_DONE`; `rim` is lit with `mesoderm`, so light `mesoderm` and `septum` alike in a shot that passes day 20) · all days: the yolk sac's lining turns into the allantois in one line, the grey sheets end inside the turn (`TIP`) · from day 26, full at day 31: allantois and connecting stalk move away from the yolk stalk, the allantois ends higher, and the shared tip is cut back to the branch (`APART`) · the tail end of the gut's back wall is a smooth line (`SOFT`; its label anchor still counts the points before it) · wall: the yolk sac narrows on the edge of the closing gut and fades only on days 27 to 28, as the edges meet (`YOLK_FADE`) · wall: the parietal sheet stays under the skin between days 21 and 24 (`TUCK`; the scene's day-22 key draws it through the skin). **Days 21.1 to 21.9 of `wall` are not clean yet** (the sheet touches the skin and the visceral sheet): start at day 22, or mend the scene first (S1E15). After an edit of `folds.mjs` or of the app's shapes, restart a running render queue: it keeps the answer of `--check` until a file of the shot's look id changes.
**wall, days 18–20:** a segment that ends by day 20 uses S1E11's own bodies (the lateral plate splits). A segment that goes past day 20 draws all its days as sheets: start it at day 20 or later.
**Not to scale:** thin sheets are drawn at least `FOLD_WIDE` / `WALL_WIDE` of the frame wide; cells (wall only) larger than life. **Pancreas:** two anchors, `pancreas-d` (back) and `pancreas-v` (belly); there is no `pancreas`. **EDIT:** the `SLICE_*`, `FOLD_*` and `WALL_*` constants in `shots.py`.

## 10. Builder `entry` (S1E05): where cells go in along the node and streak
The S1E01 disc (`embryo` builder, `disc.py`, both unchanged) plus: soft zone markers beside the streak, cells that go in at several places with their paths, the places where they settle, and a plain soft margin outside the disc. Outputs and manifests as in §6. New code sits in its own functions, so no other shot's look id changes.

**render.json**, per shot: `build: "entry"`. Per segment, besides the `embryo` keys `f`, `day`, `cam_*`, `hl`, `alpha`, `dim`, `glow`, `pitch` (any other key is an error):

| Key | Meaning |
|---|---|
| `scene` | always `sc-E00.01.04` (it puts the scene file into the look id); days 16 to 17 |
| `go` | `{"zone": [from, to]}`, shares of the **segment**: this zone's cells travel |
| `settled` | zones whose cells are already in place; never also in `go` |
| `marks` | zones 1 to 4 with a marker beside the streak (zone 0 has only the ring) |
| `count`, `side`, `stop`, `wait` | first n cells of each zone · one side (1 = the embryo's right, -1 = left) · how far they come (0 to 1; one share, or `{"zone": share}`; zone 4 may not pass the disc's edge without `outside`) · `true`: they wait on the surface instead of coming up out of it |
| `paths` | `false` hides the paths (default: the first `ENTRY_PATHS` cells of a zone and side; a zone that is not lit shows none) |
| `outside` | `true`: the margin outside the disc, with a few cells already there (lit with zone 4); `"margin"`: without them; needed once zone 4 settles |
| `mark_ring` | the one accent ring: `front head half back tail node cell`, or `[[share of the segment, name or null], …]` |
| `lit` | `[[share of the **shot**, [zones] or null], …]`: the other zones go grey; `null` = all lit |
| `cam_*.fit` | the `embryo` fits + `front` (node, zones 0 and 1) · `middle` (2, 3) · `half` (1, 2) · `tail` (4 and the edge) · `all` (disc + margin) |

**Zones:** 0 front of the node (midline) · 1 node sides and head end of the streak (paraxial) · 2 about halfway (intermediate) · 3 farther back (lateral) · 4 tail end (outside the disc). The book gives the order, no lengths: `ENTRY_SPAN` and `ENTRY_CELLS` are ours, so the markers end softly and no number is shown.
**Places** share the one mesoderm colour and lie side by side at one level, midline to edge: the pattern runs outward, not head to tail. Packing tells them apart (1 close cluster, 2 single file, 3 loose, 4 scattered), and the marker's style does the same (line, dashes, dots, dash-dot). Never a finished strip.
**Paths** stay on their own side of the streak; no two cells overlap to the eye (closest: 1.03 of two radii); the left cell of a pair sets off a little later (`ENTRY_PAIR`). After an edit of `ENTRY_CELLS` or `entry_way`, check both again.
**Anchors:** `front head-end halfway farther-back tail-end` (on the streak) · `midline paraxial intermediate lateral outside` (the places; no suffix = the embryo's right, `_b` = its left) · `cell0` to `cell4` (first cell of each zone in the segment, moving or settled) · all `embryo` anchors.
**Not to scale:** cells are larger than life, and 0.83 of S1E01's marked cell (`ENTRY_R`), so three places fit side by side. **Not drawn, on purpose:** amnion, yolk sac, chorion, stalk. **EDIT:** the `ENTRY_*` constants.

## 11. Builder `membrane` (S1E02): the two membranes and the prechordal plate
The disc of `sc-E05.02.01`, days 16 to 17: `embryo_seg` and `disc.py` run unchanged on a `Disc` and an `Embryo` derived in `membrane_geometry`. New code sits in its own functions, so no other shot's look id changes. It also calls `entry_ring` of §10: an edit there changes this episode's look ids too.

**render.json**, per shot: `build: "membrane"` and `files: ["content/E/scenes/sc-E00.01.04.json"]` (the S1E01 disc is read too; without it the look id misses a change there, so the check refuses). Per segment, besides the `embryo` keys `f`, `cam_*`, `hl`, `alpha`, `dim`, `glow`, `mix`, `pitch`, `why` (any other key is an error):

| Key | Meaning |
|---|---|
| `scene`, `sacs` | always `sc-E05.02.01` and `false` |
| `day` | 17; only a segment with `groups` may run from 16 to 17 |
| `cut` | none = from above · `["x", share of the half-length]` = slice across (0.86 front membrane, -0.84 back membrane, -0.3 streak; refused between the node and the front membrane, where rod and plate would be missing) · `["y", 0.0]` = lengthwise in the midline |
| `groups` | `[[from, to], [from, to]]`, shares of the segment: the plate's cells, then the notochord's. The second starts only when the first is in place: two groups, never one stream |
| `mark_ring` | the one accent ring: `front plate back`, or `[[share of the segment, name or null], …]`; not on a slice across |
| `dim.plate` | dims the plate by itself |
| `alpha` | stays on one side of 0.9: above it the see-through material turns solid at once, so a fade across it jumps (the check refuses it). `alpha.epi` under 0.9 only with `groups` |
| `cam_*.fit` | from above: `disc third axis` · across: `layers mid` · lengthwise: `whole head plate plate-wide rod`, or `"a>b"` with `pan: [0, 1]` |

**Membranes:** ectoderm lies on endoderm, nothing between, both layers closed; `MEM_PRESS` presses the rounded cells together so no strip shows. From above there is nothing to see there: the ring only marks the place. No hole, no rupture.
**Plate:** mesoderm colour (the book's count, D-175), one row of tall cells at 84 % of the length, touching the rod's tip.
**Travelling cells:** top-layer colour on the surface; once in, the plate's are mesoderm, the later ones have the rod's paler look and stop behind the plate.
**Streak:** starts at 12 % of the length from the tail (S1E01: 4 %), to make room for the back membrane; the node stays at 50 %.
**Anchors:** `front-membrane plate back-membrane` · lengthwise also `ecto-plate rod notochord`, no `mesoderm` (it would lie on the rod) · across `ecto-mid endo-mid` · the other `embryo` anchors.
**Simplified:** lengthwise cuts show a finished rod from node to plate; sizes are not measured; in the midline there is no mesoderm between the front membrane and the margin (`MEM_RIM`; in the embryo it joins there, so never say that there is none, and do not reuse this cut for the heart field), and little behind the back one; round the back membrane the sheet is about one row deep (`MEM_BACK`), so the endoderm stays an unbroken line there. **EDIT:** the `MEM_*` constants. If `MEM_SPOT` moves, move the slices in render.json too.
