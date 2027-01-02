# Pipeline reference — Expected vs Measured

*(Purpose: laptop, phone, tablet, desktop, render and voice numbers; build only on Measured. Updated: 26 Dec 2026 · Bio · Build · GPU night queue (finals per episode). Before: 25 Dec 2026 · Bio · Build · V5e growth strip (diaphragm + growth strip fps row, slider step). Before: 25 Dec 2026 · Bio · Build · V5d body folding (3D fps of the Ch 5–8 scenes, owner's tablet). Before: 25 Dec 2026 · Bio · Build · V5d body folding (body folding fps row, slider step). Before: 25 Dec 2026 · Bio · Build · V5c neural tube (neural tube fps row, slider step). Before: 23 Dec 2026 · Bio · Build · V5b placenta scenes (part 2) (placenta fps rows, slider step). Before: 23 Dec 2026 · Bio · Build · episode tools (RS1 render-speed rows, §3). Before: 20 Dec 2026 · Bio · Build · V5a cards + drills (sc-E07.01.01 phone fps row, owner T24). Before: 19 Dec 2026 · Bio · Build · L3 player (stream host rows). Before: 18 Dec 2026 · Bio · Fix · S1E01 host shots (§3 host shot rows for S01/S24/SS1, §7 `episode.py`). Before: 16 Dec 2026 · Bio · Fix · render queue (§3 render queue: s/frame sets the nights per cut, D-123). Before: 16 Dec 2026 · Bio · Build · M1b v8 install (§3 host kit v8 Measured on the new laptop: Cycles 9.6 s/frame at 720p; §7 kit files). Before: 15 Dec 2026 · Bio · Fix · R1a end duties (§3 R1a S1E01 stills Measured: Cycles s/frame per cut and camera, VRAM, triangles, Eevee previews, D-118 grade shift; R1b estimate). Before: 15 Dec 2026 · Bio · Fix · LD1 end duties (§3 LD1 hero shot Measured on the new laptop: Cycles + Eevee Next s/frame at 720p/1080p, VRAM, S1E01 projection; old rows labelled Laptop 1 (retired); §6 new-laptop setup facts). Before: 14 Dec 2026 · Bio · Fix · laptop move (§1 old laptop retired for GPU steps, §1a new laptop: RTX 5060 8 GB, E: Studio home, Python 3.12). Before: 25 Nov 2026 · Bio · Episode · S1E01 animatic (S1E01 voice speeds + animatic record times; venv-bio rebuilt 24 Nov after D: crash damage, same pins). Before: 21 Nov 2026 · Bio · Build · M1b v7c results — §3 host ship rows (720p render, size, laptop loudness, gates) + §5 row (D-062). Before: 21 Nov 2026 · Bio · Fix · L1 polish — §2 notochord fps row still open (T7b step 10). Before: 21 Nov 2026 · Bio · Build · V2 3D drills — §2 notochord scene row (owner fps open, T8) + stills row. Before: 21 Nov 2026 · Bio · Build · M1b host results — §3 host rows from the v5 RESULTS.md, §5 log rows, §7 host kit (D-051). Before: 21 Nov 2026 · Bio · Fix · M1b merge — §1 idle row (P8 · 6 W · 43 °C, from M1b Step 1). Before: 20 Nov 2026 · Bio · Build · M1 bake-off (part 2) — Laptop 1 + toolchain recorded, §3 Measured, §5 log, §6 driver/FFmpeg pin; before: 19 Nov 2026 · Bio · Build · V1 viewer — §2 viewer rows; before: 18 Nov 2026 · Bio · Fix · doc reconcile — ported from the uploaded copy (D-033): §2 phone + tablet + desktop, 1080p rows in §2–§3, §4 check 2.)*

Rule C4: build only on the **Measured** column. Expected values are rough starting guesses, to be replaced by measurements (M1 onwards). Fill "Checked on" with date + device. Local-first on the owner's NVIDIA laptop (D-014, RULES C12).

## 1. Laptop 1 — owner's render machine (fill first in M1)
**Retired for GPU steps 14 Dec 2026 (`Bio · Fix · laptop move`):** its D: (Seagate HDD, the Studio home) kept failing — 80 uncorrected read errors, bad-block events daily. The rows below stay as the M1 record; GPU work moved to **§1a**.
| Item | Expected | Measured | Checked on |
|---|---|---|---|
| Maker / OS family | — | MSI · Windows x64 | 17 Nov 2026 · desktop-app bridge |
| GPU model + driver (`nvidia-smi`) | NVIDIA gaming GPU (owner: runs Adobe apps, F1 games) | **GTX 1060 (Pascal, no RT/tensor cores)** · driver **581.57**, CUDA 13.0 (renders ran on 551.86; encodes re-run on 581.57). 580 branch = last for Pascal → stay on it | owner's MSI, 20 Nov 2026 · `out\hw.json` |
| VRAM | 6–16 GB (decides local video models) | **6 GB** (6144 MiB) — bottom of range; Wan 2.2 5B not run (M1 Method C) | owner's MSI, 20 Nov 2026 · `out\hw.json` |
| CPU / RAM / free disk / OS version | — | i7-8750H 6C/12T · 16 GB (15.9) · 298 GB free on D: · Windows 10 Home 22H2 (19045) | owner's MSI, 20 Nov 2026 · `out\hw.json` |
| Blender OptiX available | yes on RTX cards | **yes** — Blender 4.5.10 LTS Cycles ran OPTIX on the GTX 1060 (no RT cores, so no hardware ray-trace speed-up) | owner's MSI, 20 Nov 2026 · `out\hw.json` |
| ffmpeg NVENC (h264_nvenc / hevc_nvenc) works | yes | **yes** — h264_nvenc, hevc_nvenc listed (av1_nvenc listed but Pascal has no AV1 encoder — don't use). **FFmpeg pinned to 7.1.1** (gyan full build): 8.x+ needs a newer NVENC API than the 580 driver | owner's MSI, 20 Nov 2026 · `out\hw.json` |
| Toolchain (Studio home `apps\`, caches on D:) | — | Blender 4.5.10 LTS portable · Node 26.13 · Python 3.11.9 venv · three.js r170 + Playwright Chromium 159 · Kokoro-82M (CUDA) · Piper `en_US-ryan-high` (CPU) | owner's MSI, 20 Nov 2026 · `out\hw.json` |
| GPU temperature at idle | — | **P8 · 6 W · 43 °C** (NVIDIA overlay off, Power management mode Normal; replaces the earlier ~80 °C reading) | owner, 20 Nov 2026 |

**How to fill:** `python bakeoff.py hw` (kit, §7) writes all of these to `out\hw.json`. By hand: Anaconda Prompt → `nvidia-smi` (top-right box: driver + CUDA; middle: GPU name, `xxxxMiB` total = VRAM) · Task Manager › Performance › GPU (Dedicated GPU memory) / CPU / Memory · Blender › Edit › Preferences › System › Cycles Render Devices › OptiX (your GPU listed = yes).

### 1a. Laptop 1 (new) — owner's render machine from 14 Dec 2026
| Item | Expected | Measured | Checked on |
|---|---|---|---|
| GPU model + driver (`nvidia-smi`) | NVIDIA RTX | **RTX 5060 Laptop GPU (Blackwell)** · driver **610.74** · **8 GB** (8151 MiB; Windows' Win32_VideoController caps at 4 GB — trust nvidia-smi) | owner, 14 Dec 2026 |
| CPU / RAM / disk / OS | — | Core 7 240H 10 cores · 16 GB · SK hynix 1 TB NVMe (Healthy) · Studio home `E:\Projects\biology_studio`, 523 GB free · Windows 11 Home | owner, 14 Dec 2026 |
| Blender OptiX | yes on RTX | **yes** — Blender 4.5.10 LTS lists the RTX 5060 as OPTIX + CUDA (RT cores: hardware ray-trace) | owner, 14 Dec 2026 |
| ffmpeg NVENC | yes | **yes** — h264_nvenc, hevc_nvenc, av1_nvenc (Blackwell has AV1 encode) on FFmpeg 9.1 (gyan full); the 7.1.1 pin was for the old 580 driver | owner, 14 Dec 2026 |
| Toolchain | — | Git 2.56 · Miniconda, env `bio` **Python 3.12** · Node 26.15 · eSpeak NG 1.52 · Blender 4.5.10 LTS (winget, Program Files) · PyTorch not yet (cu128 when R1 needs it) | owner, 14 Dec 2026 |
| s/frame, VRAM peak | — | LD1 measures (8 s at 720p, Cycles + Eevee Next) | — |

### 1b. Laptop 2 — the Professor's (filled in T5 from `out\hw.json`)
| Item | Expected | Measured | Checked on |
|---|---|---|---|
| Maker / OS family | Windows x64, NVIDIA (owner, 17 Nov) | | |
| GPU model + driver / VRAM | — | | |
| CPU / RAM / free disk / OS version | — | | |
| Blender OptiX / ffmpeg NVENC | — | | |
| `bakeoff.py quick` s/frame per method | — | | |

Numbers measured on one laptop are labelled with it; a step built on Measured numbers names which laptop (C4). Manifests already record the GPU (H7).

## 2. Viewing devices & playback (phone · tablet · desktop — D-033)
| Item | Expected | Measured | Checked on |
|---|---|---|---|
| Phone model / Android / Chrome version | — | GPU Adreno 740 (Snapdragon 8 Gen 2 class) · Chrome 158 Android · screen 360×804 CSS px @3 (canvas capped @2 → 660×632) · model name hidden by Chrome's reduced user agent — owner to add | owner's phone, 19 Nov 2026 |
| three.js on owner's phone: fps, 50k-triangle embryo scene | ≥ 30 fps | **60 fps avg (display rate), 5th pct 53.8** at ~51k triangles (portrait, canvas 660×632 @2) | owner's phone (Adreno 740, Chrome 158), 19 Nov 2026, app v3 Measure |
| Triangles before stutter on the phone | ~150k | **> 300k** (60 fps avg, 5th pct 50 at 301k; ceiling not reached) | owner's phone (Adreno 740, Chrome 158), 19 Nov 2026, app v3 Measure |
| three.js on the phone: the 3 Part 0 scenes (~1–2.5k triangles each; `?debug=viewer` › Measure) | ≥ 30 fps (display rate) | **60–62 fps avg · 5th pct 50–52** (sc-E00.01.01 / .02 / .04) | owner's phone (Adreno 740, Chrome 158), 19 Nov 2026, app v3 Measure |
| three.js on the phone with +50k / +150k / +300k test triangles (Measure) | ≥ 30 / ≥ 30 / ? fps | **60 / 60 / 60 fps avg · 5th pct 53.8 / 53.8 / 50** | owner's phone (Adreno 740, Chrome 158), 19 Nov 2026, app v3 Measure |
| Headless stills (SwiftShader, 960×540) — 8 stills, cloud workspace | — | 3 scenes: 852–2 460 triangles, 9–22 draw calls; run ≈ 7 s (19 Nov 2026) | cloud (not a device) |
| three.js on the phone: sc-E05.02.01 notochord (~2.9–3k triangles, 27 draw calls; Measure) | ≥ 30 fps (display rate) | **60 fps avg · 5th pct 50.5** (4.1k triangles, 28 calls) — tablet, not the phone | owner's tablet (Adreno 730, Chrome 159, 640×1024), 25 Dec 2026, app v57 Measure |
| three.js on the phone: sc-E07.01.01 trunk loft (3.6k triangles, 61 draw calls at day 18–24; 3.0k / 53 at day 28; headless count, V5a part 2) | ≥ 30 fps (display rate) | **60 fps avg · 5th pct 55.6** (3.6k triangles, 61 calls) — tablet, not the phone | owner's tablet (Adreno 730, Chrome 159, 640×1024), 25 Dec 2026, app v57 Measure |
| three.js on the phone: sc-E06.01.02 neural tube (V5c part 1) | ≥ 30 fps (display rate) | **60 fps avg · 5th pct 52.9** (49.5k triangles, 14 calls); with +50k / +150k / +300k test triangles 60 / 60 / 60, 5th pct 51.3 / 53.5 / 53.5 — tablet, not the phone | owner's tablet (Adreno 730, Chrome 159, 640×1024), 25 Dec 2026, app v57 Measure |
| Day-slider step, JS only, desktop CPU: sc-E06.01.02 day 22 / day 30 / cut | ≤ 16 ms | **10.3 / 18.9 / 7.5 ms** (day 30 is over; measured in review round 1, before the last fixes) | laptop, no GPU, 24 Dec 2026 |
| three.js on the phone: sc-E06.03.01 body folding (≤ 8.2k triangles, 112 draw calls at day 35; headless count, V5d part 1) | ≥ 30 fps (display rate) | **60 fps avg · 5th pct 54.1** (7.3k triangles, 75 calls) — tablet, not the phone | owner's tablet (Adreno 730, Chrome 159, 640×1024), 25 Dec 2026, app v57 Measure |
| Day-slider step, JS only, desktop CPU: sc-E06.03.01 (model / labels at 360×740) | ≤ 16 ms | model ≈ 3–5 ms; labels **13.1 ms median, 60 ms worst at rest**; while dragging 17 ms median, 34 ms worst (worst is over) | laptop, no GPU, 25 Dec 2026 |
| three.js on the phone: sc-E08.04.01 placenta (≤ 76k triangles, 65 draw calls at term) and sc-E08.04.02 villus (≤ 3.1k, 81; headless counts, V5b part 2) | ≥ 30 fps (display rate) | **57.5 fps avg · 5th pct 40** (.04.01, 67k triangles, 63 calls) · **60 · 50.8** (.04.02, 3.1k, 81 calls) · also sc-E08.03.01 **60 · 56.2** (60.6k, 45 calls) — tablet, not the phone | owner's tablet (Adreno 730, Chrome 159, 640×1024), 25 Dec 2026, app v57 Measure |
| Day-slider step, JS only, headless laptop (median): sc-E08.04.01 / sc-E08.03.01 | ≤ 16 ms | **9.5 / 7.0 ms** (was 32 / 44: edge lines now come from the profile, not EdgesGeometry) | laptop, no GPU, 23 Dec 2026, app v48 |
| three.js on the phone: sc-E06.00.01 growth strip (≤ 48.7k triangles, 40 draw calls) · sc-E07.05.01 diaphragm (≤ 2.6k, 39 calls) (headless count, V5e part 1) | ≥ 30 fps (display rate) | *(owner: T36 step 1; under the 300k measured above)* | |
| Day-slider step, JS only, desktop CPU: growth strip / diaphragm (360×740) | ≤ 16 ms | model 7 ms / 3 ms median (11 / 10 worst); model + labels at rest 20 / 29 ms median, 34 / 54 worst (over; labels hold their place while dragging) | laptop, no GPU, 25 Dec 2026 |
| Headless stills — 11 stills, 4 scenes, cloud workspace | — | 882–2 990 triangles, 15–27 draw calls (sc-E05.02.01 the largest); still Chromium matches the CI baselines pixel-for-pixel (21 Nov 2026) | cloud (not a device) |
| Tablet model / OS / browser (owner's or Professor's) | — (not recorded yet) | GPU Adreno 730 (Snapdragon 8 Gen 1 class) · Chrome 157 Android (desktop UA) · screen 1024×640 CSS px @2.5 (≈2560×1600) · model hidden — owner to add | owner's tablet, 19 Nov 2026 |
| three.js on the tablet: fps at 150k triangles, portrait + landscape | ≥ 30 fps | **Portrait: ~60 fps (display rate) at 1–2.5k (3 scenes), ~100k, ~300k and ~600k drawn triangles; 5th-percentile 52–57 fps** (canvas 1197×1046 @2). Landscape not measured yet | owner's tablet (Adreno 730, Chrome 157), 19 Nov 2026, app v2 Measure |
| Triangles before stutter on the tablet | ~300k | **> 600k** (no drop below the display rate at 600k drawn triangles; ceiling not reached) | owner's tablet, 19 Nov 2026 |
| Laptop browser (Chrome) fps at 150k / 400k triangles, 1080p window | ≥ 60 / ≥ 30 fps | | |
| Drive stream: seconds to first frame, 720p (phone, mobile data) | 2–4 s | | |
| Drive stream: seconds to first frame, 1080p (tablet/laptop, Wi-Fi) | 2–5 s | | |
| App video host = GitHub Release (D-127): seconds to first frame, 720p, phone on mobile data | 2–4 s | pending on a phone — laptop, headless Chromium, Short v02 (720x1280, 3.3 MB): 3.6 s cold, ≤ 0.2 s warm, seek ≈ 0.3 s (L3F, 21 Dec) | |
| Player pause at an idea break: frames past the stop | ≤ 1 frame | ✅ fixture test at 24/30/60 fps (appTests, L3) | |
| Episode file size per minute, 720p H.264 | ~8–12 MB | | |
| Episode file size per minute, 1080p H.264 (proposed rung) | ~15–25 MB | | |
| Free storage on the phone for the cache | — | | |
| `tools/layout-check` full sweep time (13 sizes × orientations × 125 % × light/dark) | ~2–5 min on the laptop | V1: 924 checks ≈ 6 min in the cloud workspace (not the laptop) | cloud |

## 3. Production toolchain
| Item | Expected | Measured | Checked on |
|---|---|---|---|
| **LD1 hero shot** (S13 "Cut across the disc", day 17: 479k triangles, random-walk SSS, DOF, cryptomatte-masked grade) — Cycles + OptiX 720p, 128 spp adaptive, OptiX denoise | ~2–10 s | **1.78 s/frame** (median 1.777; 192 frames in 342 s; first frame 2.1 s) · VRAM peak **2.33 GB** (+1.20 above idle) · x264 crf 23, 8 s clip: encode 8 s, **0.14 MB** | RTX 5060 Laptop 8 GB (Laptop 1 new, §1a), driver 610.74, Blender 4.5.10 LTS, 14 Dec 2026 · F:\StudioBackup\renders\look-dev\LD1-2026-12-14\cycles-720p-1-192\manifest.json |
| Same, Cycles 1080p (24-frame sample) — the D-033 1080p rung | ~2–2.5× the 720p time | **3.26 s/frame** (1.84× 720p) · VRAM **2.72 GB** | same · `cycles-1080p-1-24` |
| Same, Eevee Next 720p, 64 spp | ~0.5–3 s | **0.78 s/frame** (192 frames in 150 s) · VRAM **2.29 GB** · x264 crf 23, 8 s: **0.16 MB** | same · `eevee-720p-1-192` |
| Same, Eevee Next 1080p (24 frames) | ~2–2.5× the 720p time | **1.33 s/frame** · VRAM **2.67 GB** | same · `eevee-1080p-1-24` |
| **R1a S1E01 stills** (every 3D shot, `tools/look-dev/shots.py`), Cycles + OptiX 128 spp adaptive, OptiX denoise, 720p — Lesson, `cam_lesson` | ~1.8 s (LD1 hero shot) | median **2.56 s/frame** (1.8 S20 – 4.6 S08) | RTX 5060 Laptop 8 GB (Laptop 1 new, §1a), Blender 4.5.10 LTS, 15 Dec 2026 · F:\StudioBackup\renders\r1a\R1a-2026-12-15\stills\*\manifest.json |
| Same, Lesson, `cam_short` (9:16) | — | median **2.80** (1.9 – 4.8) | same |
| Same, General, `cam_lesson` | — | median **2.15** (1.8 – 4.6) | same |
| Same, Short, `cam_short` | — | median **2.95** (2.3 – 4.0) | same |
| R1a VRAM peak, all shots | ≤ 8 GB | **3.6 GB** | same |
| R1a triangles per shot | — | **0.14 – 3.3 M** | same |
| R1a Eevee Next moving previews, 360p | — | **0.4 – 1.7 s/frame** | same · `clip\` |
| R1a grade's own shift (D-118, gate ΔE00 ≤ 8) | ≤ 8 | max **0.08** over 259 probes, 0 fails · rendered ΔE00 vs tokens (reported, medians): epiblast/ectoderm 9.9, mesoderm 12.7, notochord 17.8, hypoblast 18.8, endoderm 20.1 | same |
| **RS1** finals, S1E01 S08 / S13 Lesson, Cycles + OptiX 128 spp, 48 frames each — 1080p | — | **10.93 / 9.08 s/frame** · peak 66–67 °C | RTX 5060 Laptop, Blender 4.5.10, 23 Dec 2026 · Studio home `handoff\rs1\README.md` |
| Same at 720p (the default for finals from S1E03 on, D-147) | ~half | **5.10 / 5.42 s/frame** = 2.1× / 1.7× faster · peak 68 °C · blind G-Art + G-Sci pass | same |
| Finals of a whole episode, General + Short, 720p (render time in the queue) | — | **6.8 h** (S1E03: 5.4 + 1.4) → about 1 episode per 9 h night | same laptop, 24–25 Dec 2026 · render-queue `state.json` (GNQ, 26 Dec 2026) |
| Same, Windows slow mode (EcoQoS) off · transparent bounces 20 → 10 | — | no speed-up here (Blender was not throttled) and the same picture · no speed-up, the same picture → stays 20 | same |
| Every 2nd frame + RIFE | ~2× | **not tested** (RIFE not installed) — EPT.q2: owner yes, one test shot, own chat | |
| Two runs of the same shot, same code and seed (16 spp still) | identical | not identical: ~1 % of values differ by **1 of 255**, never more | same laptop, EPT, 23 Dec 2026 |
| 1080p rung (D-033), renders | ~2–2.5× 720p | **1.7–1.8× 720p** on this GPU (both engines) — the 1080p rung timed on the new laptop (the M1 to-do was for the retired one) | same |
| Blender Eevee 720p, seconds per frame | ~0.5–3 s on a gaming GPU | **1.81 s** (Eevee Next) | Laptop 1 (retired), owner's MSI, 20 Nov 2026 · `out\hw.json` |
| Blender Cycles + OptiX 720p, seconds per frame (64 spp, denoised) | ~2–10 s | **5.60 s** (OptiX, OptiX denoise) | Laptop 1 (retired), owner's MSI, 20 Nov 2026 · `out\hw.json` |
| Same at 1080p (decides the 1080p rung, design plan §2) | ~2–2.5× the 720p time | **not measured** — kit ran 720p only; pending (M1 to-do; D-033 rung waits) | |
| 20 s shot at 24 fps, total — Blender Eevee / Cycles | ~5–15 min / ~20–60 min | **14.5 min / 44.8 min** (866 s / 2 689 s wall, 480/480 frames) → a 90 s episode ≈ 65 min Eevee / 3.4 h Cycles | Laptop 1 (retired), owner's MSI, 20 Nov 2026 · `out\hw.json` |
| 20 s shot — headless three.js recorded to frames (WebGL on GPU?) | minutes | **8.9 s** (0.019 s/frame; 10.9 s wall) — WebGL on the GPU via ANGLE/D3D11, not SwiftShader | Laptop 1 (retired), owner's MSI, 20 Nov 2026 · `out\hw.json` |
| 20 s shot — Wan 2.2 TI2V-5B (ComfyUI): time per ~5 s clip, VRAM peak, control, accuracy | — | **not run** — 6 GB is likely too small locally; probably online-only (free tier) — pending, D-045 | |
| 720p H.264 NVENC (p5, cq 23) — MB for 20 s, per method | ~3–5 MB | Cycles **0.63** · Eevee **2.75** · three.js **0.78** MB; encode 8.0 / 5.3 / 3.4 s | Laptop 1 (retired), owner's MSI, 20 Nov 2026 · `out\hw.json` |
| 720p H.264 x264 veryfast crf 23 — MB for 20 s (fallback) | ~3–5 MB | Cycles **0.26** · Eevee **0.30** · three.js **0.27** MB; encode 5.3 / 3.9 / 3.0 s — **x264 smaller and no slower** than Pascal NVENC at 720p/20 s | Laptop 1 (retired), owner's MSI, 20 Nov 2026 · `out\hw.json` |
| Local TTS voice 1 Kokoro-82M `af_heart`: quality, 20 terms, wpm | — | GPU: load 43 s; 20 terms + sentence in 20.1 s (first term 15.7 s warm-up, then ~0.15 s each); **165 wpm**. Quality + wrong terms: T1 | Laptop 1 (retired), owner's MSI, 20 Nov 2026 · `out\hw.json` |
| Local TTS voice 2 Piper `en_US-ryan-high`: same | — | CPU: 49.7 s total (includes Python start per call); **197 wpm** (fast for teaching). Quality + wrong terms: T1 | Laptop 1 (retired), owner's MSI, 20 Nov 2026 · `out\hw.json` |
| Subtitle drift over 90 s after alignment | < 100 ms | | |
| **Host shot M1b-hs01 (Nani, 5 s, 150 frames, Eevee Next, AgX Punchy, cloth-sim shawl, library plate)** — shot render at 360×640, 8 samples | — | **93.4 s** (0.62 s/frame) · v5 preview | Laptop 1 (retired), owner's MSI, 21 Nov 2026 03:53 · `tools\m1b-host\out\RESULTS.md` |
| Host shot — same at 720×1280 ship (`m1b.py t1b`) | ~4× preview ≈ 6–8 min | **584.5 s** (3.9 s/frame, 150 frames; whole `t1b` ≈ 11 min incl. sheet 54 s) · v7c ship | Laptop 1 (retired), owner's MSI, 21 Nov 2026 21:23 · `out\render_stats_ship.json`, `timings.json` |
| Host clip size, 5 s 720×1280 x264 (ship) | ≤ 12 MB/min (H8) | **0.59–0.61 MB** (clean / cap-hi / cap-en) ≈ 7.2 MB/min · v7c; v7b 0.57–0.59 MB | Laptop 1 (retired), owner's MSI, 21 Nov 2026 · `out\RESULTS.md` |
| Host loudness on the laptop, ship (two-pass `loud.py`) | −14 ±0.5 / ≤ −1.5 dBTP | **−14.05 LUFS / −1.98 dBTP** ×3 (gain +14.69 dB, limiter −2.5) · v7c; v7b −14.04 / −2.11 | Laptop 1 (retired), owner's MSI, 21 Nov 2026 · `out\loudness.json` |
| Host vs plate + captions, ship | ≥ 3:1 on ≥ 90 % · text ≥ 4.5:1 | front 91 %, A 100 %, B 98–99 % · captions 11.5:1 text / 7.4:1 key · v7c | Laptop 1 (retired), owner's MSI, 21 Nov 2026 · `out\RESULTS.md` |
| **Host kit v8** (D-121: Nani, 5 s, 150 frames, Cycles + OptiX, glass body + volume glow, cloth shawl, library plate) — shot at 720×1280, ship | ~20–25 min (GTX 1060 guess) | **1 443 s** (9.6 s/frame); whole `t1b` ≈ 27 min incl. sheet 145 s | RTX 5060 Laptop 8 GB (Laptop 1 new, §1a), Blender 4.5.10 LTS, 16 Dec 2026 · F:\StudioBackup\renders\m1b-host\M1V8-2026-12-16 |
| **S1E01 host shots (HSF, kit v8 `m1b.py ep`)** — S01 (285 frames, cam_lesson 16:9), S24 (131), SS1 cut-in (147, 288×360 inset) | — | Eevee preview at 360p: **0.30 s/frame** S01 · **0.37** S24 · **0.24** inset (144×180); Cycles test still at 720p ≈ **21–22 s** incl. scene build (S01, S24 cam_short), inset ≈ **17 s**. Full set: 9 jobs ≈ 1,937 frames; at the M1V8 9.6 s/frame for full frames ≈ 4.8 h, inset far cheaper | RTX 5060 Laptop 8 GB (§1a), Blender 4.5.10 LTS, 18 Dec 2026 · Studio home `tools\m1b-host\out\ep\RESULTS_preview.md` |
| Same, preview 360×640 | — | **282 s** (1.9 s/frame; ~15 s/frame before the shawl was baked once per run); whole `all --preview` ≈ 5–6 min | same |
| Host v8 clips, loudness, contrast | ≤ 12 MB/min · −14 ±0.5 / ≤ −1.5 dBTP · ≥ 3:1 on ≥ 90 % · text ≥ 4.5:1 | **0.77–0.78 MB** / 5 s ≈ 9.4 MB/min · **−14.01 LUFS / −2.14 dBTP** ×3 · body vs plate 98–99 % · captions 10.1:1 text / 6.5:1 key (worst frame) | same |
| Host character sheet (8 tiles + cloth sim 70 frames) at preview | — | **55.8 s** (sim 32.4 s) · v5 | Laptop 1 (retired), owner's MSI, 21 Nov 2026 · `out\build_log_sheet.json` |
| Kokoro `af_heart` S1E01 scratch read (62 lines) | — | Lesson 0.80 = **142 wpm** · General 0.75 = **143** · Short 0.80 = **146** (at 0.66: 115 / 126 / 118) · three.js 720p15 record: Lesson 4,718 frames in 320 s, General 2,644 in 178 s, Short 762 in 51 s | Laptop 1 (retired), owner's MSI (GTX 1060), 25 Nov 2026 · D-104 |
| Kokoro `af_heart` host line (4.6 s, speed 0.66) | — | load 3.2 s (warm) · synth 1.26 s · **143 wpm** · step 12.2 s | Laptop 1 (retired), owner's MSI, 21 Nov 2026 · manifest v5 |
| Host clip size, 5 s 360×640 x264 veryfast crf 20 | — | **0.29–0.30 MB** (clean / cap-en / cap-hi) | Laptop 1 (retired), owner's MSI, 21 Nov 2026 · v5 |
| Host loudness, v5 (single-pass loudnorm + −2 dB limiter) | −14 LUFS / ≤ −1 dBTP | **−15.17 LUFS / −1.10 dBTP** → missed −14 (D-051 fix) | Laptop 1 (retired), owner's MSI, 21 Nov 2026 · `out\loudness.json` |
| Host loudness, v6 method (two-pass, `loud.py`) on the same line | −14 ±0.5 / ≤ −1.5 dBTP | **−14.05 LUFS / −2.1 dBTP after AAC**, linear mode (gain +14.7 dB, limiter −2.5 dBTP) | cloud workspace, 21 Nov 2026, FFmpeg — **not the laptop**; laptop value comes with v6 |
| ffmpeg NVENC assemble time for 90 s | < 30 s | | |

**S1E01 projection from the LD1 hero shot** (`look_dev.py --project`; every shot costed like the hero shot, 30 fps, 1 night = 8 h; lengths from P1F's planned cuts, Lesson 328.6 s = primer 20.7 + body 307.9):

| Cut | s | Cycles 720p | Cycles 1080p | Eevee 720p | Eevee 1080p |
|---|---|---|---|---|---|
| Short | 51.8 | 0.8 h | 1.4 h | 0.3 h | 0.6 h |
| Lesson primer | 20.7 | 0.3 h | 0.6 h | 0.1 h | 0.2 h |
| Lesson body | 307.9 | 4.6 h | 8.4 h (1.05 nights) | 2.0 h | 3.4 h |
| General | 189.5 | 2.8 h | 5.2 h | 1.2 h | 2.1 h |

No cut goes over 2 nights → the paid cloud GPU (LD1.q4, ~$0.34/h RunPod RTX 4090; D-111 h) is **not triggered**; nothing paid is proposed. The projection is an estimate from one hero shot (Expected for R1b); R1b Measures each cut. Render plan: D-117 (decided 15 Dec 2026).

**R1b estimate from the R1a stills** (Expected, not Measured: stills median × frames at 30 fps; scene updates between frames come on top; 1080p = 720p × 1.84, LD1): **Lesson** 8,824 frames ≈ **6.3 h** at 720p, ≈ **11.6 h** at 1080p (≈ 1.4 nights) · **General** 5,103 ≈ 3.0 h / 5.6 h · **Short** 1,523 ≈ 1.2 h / 2.3 h. The Lesson at 1080p is above the LD1 projection (1.05 nights): most shots carry sacs, the depth background and more cells than S13 alone. Still under 2 nights → no cloud GPU (LD1.q4). R1b Measures each cut.

**Render queue (D-123): s/frame sets the nights per cut.** Nights = frames × s/frame ÷ 3,600 ÷ 8 h. LD1's s/frame set the first plan; for S1E01 the R1a medians above are closer. In the owner's order, at 1080p: Short ≈ 2.3 h → Lesson incl. primer ≈ 11.6 h → General ≈ 5.6 h, together ≈ 19.5 h ≈ 2.4 nights (720p ≈ 10.5 h ≈ 1.3 nights). Expected, not Measured: scene updates between frames, Eevee drafts, gate stills and host shots (S01, S24, SS1: 9.6 s/frame at 720p) come on top. The queue runner logs the real s/frame per shot; those numbers replace these (C4).

## 4. Checks to run (M1 bake-off)
0. Record §1 (`bakeoff.py hw`, or by hand as above).
1. Same 20 s shot M1-ps01 via Blender (Eevee and Cycles/OptiX), headless three.js and Wan 2.2 5B (`bakeoff.py all` + `C_ai\README.md`). Time, effort, file size, accuracy vs Ch 5 and R01 CS7 (look only). Time one method at 1080p too.
2. Play each clip on the phone; note smoothness and label readability (T1). Then one clip on a tablet (both orientations) and the laptop: labels legible, not oversized.
3. TTS: 20 terms × 2 voices; mark mispronounced terms; Kokoro's phonemes (in `tts_stats.json`) seed the pronunciation dictionary.
4. Stream one clip from Drive on the phone over mobile data; time to first frame.
5. Open a 50k-triangle test scene in the phone browser; read fps (V1 if not done here). V1 adds the tablet and laptop rows of §2.

## 5. Results log
| Date | Check | Result | Action |
|---|---|---|---|
| 17 Nov 2026 | Kit dry-run in the cloud workspace (no GPU) | Shared geometry, projection, labels, overlay and x264 encode work: 2D spec preview, 480 frames in 18 s (CPU), 20 s clip 0.43 MB. **Not a laptop measurement** | Run the kit on the laptop |
| 17 Nov 2026 | Laptop render runs | Pending — chat bridge can move files but not run commands | Owner: `python bakeoff.py all` |
| 20 Nov 2026 | M1 kit run, Laptop 1 (`bakeoff.py all`) | Done: Cycles 44.8 min, Eevee 14.5 min, three.js 9 s for the 20 s shot; NVENC + x264 both OK; Kokoro + Piper OK; 3 blind clips. Method C (AI) not run. 1080p not timed | T1 on the phone; owner picks D-024/D-045 (T1 superseded by LD1, D-111 f); 1080p + Method C pending |
| 20 Nov 2026 | Encode | Pascal NVENC (p5 cq 23) files 2.4–9× larger than x264 veryfast crf 23 and not faster at 20 s | Re-measure on a 90 s assemble in R1; default encoder per D-045 |
| 21 Nov 2026 | M1b host kit v1–v5 previews, Laptop 1 (`m1b.py all --preview`) | 5 preview rounds 23:37 → 03:53 IST; v5: no failed parts, QA pass, but −15.17 LUFS (target −14) and ΔE on rendered px info-only | D-051: two-pass loudness, body-vs-plate gate + outline, per-clip manifests; owner runs `m1b.py t1b` (v6, 720p) |
| 21 Nov 2026 | M1b host kit v7c `t1b`, Laptop 1 (720×1280) | QA PASS; shot 584.5 s; −14.05 LUFS / −1.98 dBTP; 0.59–0.61 MB / 5 s; T1b pass (owner phone) | M1b done (D-062); v8 look pass next |

## 6. Known setup facts
- Book PDF: Langman 14e, 429 pp, ~211 MB; in Drive › Projects › Embryo Studio › book/ (uploaded 17 Nov 2026; keep private).
- Render machine: owner's MSI NVIDIA gaming laptop, Windows, Anaconda installed (D-014). Owner reads and approves on the phone.
- Laptop 1 driver: Pascal's last branch is 580 → keep driver 581.x; FFmpeg stays **7.1.1** for NVENC (8.x+ needs a newer NVENC API); Blender stays on 4.5 LTS until a newer release is checked against Pascal. Pin these in R1's kit README.
- Laptop 1 (new, §1a): **Python 3.12** was not installed when LD1 started (the M1V8.q1 note said "tracker check PASS on Python 3.12", but no Python was on the laptop) — the owner ran `winget install -e --id Python.Python.3.12` on 14 Dec 2026. FFmpeg there is **9.1** (winget Gyan.FFmpeg): fine for x264; NVENC not used by LD1. The Laptop 1 (retired) driver/FFmpeg pins above are for the old Pascal GPU only.
- Network access in Claude sessions can be off; package installs and model downloads run on the laptop.
- The chat bridge (desktop app) can read/write files under connected folders; it can't run commands unless a device shell tool is offered.
- Exchange format between Blender and three.js: glTF (.glb).
- Second render machine: the Professor's Windows NVIDIA laptop (Laptop 2, D-025); setup in `build/setup-guide.md`.
- Viewing devices to support (D-033): phone, tablet, desktop/laptop — portrait and landscape; classes and test matrix in `build/design-plan.md` §2.

## 7. Laptop layout + M1 kit (D-023)
The **Studio home** can be any folder (D-025): kit paths are relative to the kit; Blender is found on PATH, in `C:\Program Files\Blender Foundation\` or in `<Studio home>\apps\blender*`. Owner's: `D:\Projects\biology_studio\` → `tools\m1-bakeoff\` (kit; later the repo's `tools/`) · `apps\` (Blender portable, ComfyUI — GPL/heavy, never in the repo) · `models\` (TTS voices, AI weights; laptop-only, F4) · `repo\biology-studio\` (from A0). Kit output stays in `tools\m1-bakeoff\out\` (never committed).
**Host kit (M1b, D-048/D-049/D-051):** Studio home `tools\m1b-host\` (runs there; the repo `tools/m1b-host/` holds the same files as the record): `host.json` (one spec) · `lipsync.py` (Kokoro → visemes) · `tex.py` (our textures) · `tassel.py` (fringe maths, v8) · `blender_host.py` (model, cloth sim, plates, probes) · `captions.py` (ASS + VTT, EN/HI) · `de.py` (ΔE00, CVD) · `loud.py` (two-pass loudness) · `m1b.py` (runner; `t1b` = what owner check T1b needs; QA needs an unbroken stamp chain in `out\stamps\`, D-121) · `FACE-SCULPT.md` (owner face-sculpt guide) · `episode.py` (HSF: the S1E01 host shots S01, S24, SS1's cut-in from the cut's timeline + word timings; `m1b.py ep` renders them → `out\ep\<shot>-<cut>-<cam>\`, README § Episode host shots). Output `out\` (never committed) → `out\for_drive\` = this version only, one manifest per clip.
Kit: `shot.json` (one spec) + `common/scene_math.py` (shared geometry; `B_three/shot.js` mirrors it) + `common/overlay.py` (identical day stamp, colour key, scale bar, axis gizmo, labels on every method) → `A_blender/` (Cycles OptiX→CUDA fallback, Eevee; 64 spp; Standard view transform) · `B_three/` (three r170 vendored via npm, Playwright headless, logs the WebGL renderer) · `C_ai/` (Wan 2.2 TI2V-5B in ComfyUI, start image = three.js frame 0, seed 1517) · `D_tts/` (Kokoro + Piper) → `bakeoff.py` (hw, renders, NVENC + x264 encodes, manifests, blind clip-A…D for T1, `RESULTS.md`). Debug (RULES §I): run one step only (`bakeoff.py <step>`), `quick` (every 12th frame), `--every N`, `record.mjs --headed`, `common/preview2d.py` (flat preview, no GPU). Playwright is already in the kit, so `tools/layout-check` (A0) adds no new dependency.
