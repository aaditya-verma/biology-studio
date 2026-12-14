# tools/look-dev — LD1 anatomy look-dev (one hero shot, two engines)

*(Purpose: spec + how-to for the LD1 look-dev script. It builds one Blender shot in the D-041 look and measures it in Cycles and Eevee Next, so the render plan is set from Measured numbers (RULES C4). Owner docs: `studio-docs/build/visual-style.md` §1–§10, D-111. Updated: 14 Dec 2026 · Bio · Build · LD1 look-dev (new).)*

GPU lane, no lock (D-105, D-110, D-111 a): only LD1 writes this folder. Changes after LD1 go through a lock-lane Fix.

## 1. The shot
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

**Manifest (H7):** scene hash (sha256 of this script + the settings JSON) · Blender version + build hash · NVIDIA driver + GPU name + VRAM · engine + device + denoiser · samples · resolution · fps · frame range · seed · s/frame (mean, median, first, max) · total wall time and render time · peak VRAM (absolute and above the idle baseline) · mp4 size + sha256 · subject share of frame height at the first and last frame · ΔE00 per layer (still probe).

## 4. Projection
`--project` reads every manifest under `--out` and estimates each S1E01 cut at 720p and 1080p: Short 51.8 s · Lesson primer 20.7 s · Lesson body 307.9 s (328.6 − primer) · General 189.5 s (script.json `lengths_s`, `primer._dur`), at **30 fps** (visual-style §1; LD1 measures at 24 fps per frame, so the frame time carries over). A night = 8 h of render. Assumes every shot costs what this hero shot costs, so the result is an estimate, not a Measured value.

## 5. Edit points
`# EDIT:` blocks at the top of `look_dev.py`: tokens, geometry, lights, camera, grade (ASC CDL slope/offset/power), sample counts, cut lengths.
