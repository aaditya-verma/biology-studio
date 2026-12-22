# Status — updated 22 Dec 2026

*(Purpose: now · next · lock, one screen (D-040). Every step's status, blocks, pendencies and what you owe: `build/steps.json`, drawn at https://aaditya-verma.github.io/biology-studio/#progress. Finished work: `logs/build-log.md` (older Now lines: its archive section at the end). Updated: 23 Dec 2026 · Bio · Fix · Lesson S10 corner text (S10C: Lesson v05 published, R1b.q8 = B, D-145, lock released). Before: 22 Dec 2026 · Bio · Fix · Lesson labels + overlay blink (LOB: Lesson v04 not published, R1b.q8, app v46, D-144, lock released). Before: 22 Dec 2026 · Bio · Build · V5b placenta scenes (part 1, v45, D-143, lock released). Before: 22 Dec 2026 · Bio · Fix · S1 schedule rows (S1S, D-142, lock released).)*

## Lock
- Build lock: free (released by `Bio · Fix · Lesson S10 corner text`, 23 Dec 2026 03:00 IST, before CI green — owner order)

## Now
- **S1E01 Lesson v05 published (S10C, D-145)** (23 Dec): your pick B is in — in S10 the Part chip and day stamp fade out together while our cell's ring passes under them (~2.5 s), then come back. Overlay only: no frame re-rendered, look ids unchanged, General + Short untouched. A fresh G-Art passed it first round; G-Learn's v04 verdicts carry over (no words changed). On F:, Drive (captions, transcript, manifest — the videos are too big for the Drive connector) and its release. **L3F3 puts it in the app next.**
- **S1E01 Lesson: labels fixed (v04, superseded by v05) (LOB, D-144, app v46)** (22 Dec): the overlay tool now keeps label chips off our cell's ring and every highlight ring, nothing blinks at cuts, the day stamp never flashes; no frame re-rendered, General + Short unchanged. G-Learn and G-Sci pass Lesson v04. G-Art failed its 3rd round on one point: in S10 (121–123 s) the camera carries our cell's ring under the corner text (Part chip, day stamp) for ~2 s. **Your call: R1b.q8** — A accept (recommended; then it publishes) or B fade the corner text there. Also: CI was red from V5b's new Scenes row at 200 % text — fixed (app v46).
- **App v45 — the first placenta scene: the sac in the uterus, weeks 3 → 16 (V5b part 1, D-143)** (22 Dec): 3D › *The sac in the uterus* (cards E08.03.01, E08.05.01) — fetal tissue teal, maternal apricot, with a "Colours:" legend; bushy vs smooth chorion, the three deciduae, the amnion filling the sac, stalk → cord. Your Q8/Q9 answers are in. G-Sci, G-Eng, G-Art, G-A11y pass. **Part 2 next** (two more scenes + card drills); its owner check comes then.
- **Season 1 is scheduled (S1S, D-142)** (22 Dec): 80 new rows — S1E02–S1E19 (script · scenes · render · in the app), Lessons only for S1E09, S1E11, S1E13, S1E18, plus **EPT** (tools take any episode) and **C3A–C3C** (the 19 missing cards, after GATE). Scene-ready order, S1E03 first; season done ~12 Mar 2027 (draft estimate). Overlap rule (next episode's scenes while the last renders) is *proposed*. GATE day 1 = 20 Dec, so it ends ~26 Dec. No app code changed.
- **App v44 — the desktop search box stays wide enough at bigger text (DL2F)** (22 Dec): CI was red on DL2 (search field 34 px on Map at 1440×900, 125 % text); below 11.5 em the "/" hint now drops, so the field keeps 68 px. Nothing else changes. G-Eng + G-A11y pass; full local checks pass.
- **App v43 — the desktop app fills the window (DL2)** (22 Dec): one search (Ctrl K), a menu with words from 1440 px, a side panel that is never empty. Phones and tablets look as before. G-Eng + G-A11y + G-Art pass. **Your turn: T27** (~10 min; confirms D-140 j).
- **App v42 — the General and the new Short play in the app (L3F part 2)** (22 Dec): Today › Watch shows **General ▶** (2:41, stops after each idea, two questions) and **Short ▶** (v03, voice Mary). The tap question scores the layer you touch; border taps ask again; the transcript hides the answers until you try. G-Eng + G-Learn pass. DL2's full layout check covers it. **Your turn: T28** (~5 min).
- **App v41 — the S1E01 videos are easy to find (WEN)** (21 Dec): a **Watch** card on Today and a row in Learn › Ch 5. **Your turn: T26** (~3 min).
- **App v40 — move the 3D view, zoom where you point, zoom the video (VPZ)** (21 Dec). **Your turn: T25** (~5 min) → confirms D-136.
- **S1E01 render (R1b, GPU lane, run closed 22 Dec):** voice **Mary** (D-138). Short v03 and General v01 published and in the app (v42). **Lesson v05 published** (S10C, 23 Dec: S10 corner text fades over the ring, R1b.q8 = B). Next: **L3F3** wires it in.
- **A commit can no longer leave sources.json stale (PCH, D-137, confirmed)** (21 Dec).

## Waiting on you
- **T27** (desktop layout, ~10 min, laptop + monitor) · **T28** (General + Short, ~5 min) · **T26** (Watch, ~3 min) · **T25** (move + zoom, ~5 min) · **T24** (trunk-slice drills on 7 cards, v38, ~12 min; unblocks V5b–V5e). The rest: app › Progress › Your inputs.
- The Professor: T5, T10 part B, H2b.q1 and K1.q1, after PRI.

## Next (in order)
<!-- next:auto -->
Schedule (auto · check.py --next · est. from 22 Dec; order fixed, dates move):
- Lock: L3F3 [Code] ~23 Dec next → EPT [Code] ~24 Dec → V5b [Code] ~25 Dec → XR11B1 [Code] ~26 Dec
- GPU: R1b run closed 22 Dec (Lesson v05 published by S10C) → S1E03V [Code] ~24 Dec next → S1E03R [Code] ~27 Dec → S1E05V [Code] ~31 Dec → S1E02V [Code] ~1 Jan
- You (no lock): H1·T5 [Cowork] ~22 Dec now → H2·T10 [Cowork] ~22 Dec now → K1·T2 [Cowork] ~22 Dec now → +5 more now → S1E03P [Cowork] ~23 Dec next → GATE [Cowork] ~27 Dec → S1E05P [Cowork] ~30 Dec → S1E02P [Cowork] ~31 Dec
- Critical path: GATE (ends ~27 Dec)
- Your inputs first: T2 (unblocks 121) · T5 (unblocks 121) · M1.q4 (unblocks 79)
- Professor (optional, 7): H2b.q1 · K1.q1 · XR11B1.q4
- Run in: L3F3 → Code (takes the build lock: packs play files, runs the checks, pushes) · S1E03V → Code (renders on the laptop GPU: desktop app with the laptop shell on)
- Lock: free
<!-- /next:auto -->
1. Lock lane: **L3F3** `Bio · Build · L3F play files (part 3)` (the Lesson) → **EPT** `Bio · Build · episode tools` (after R1b closes; prompt in master plan §13) → **V5b part 2** `Bio · Build · V5b placenta scenes (part 2)` (part 1 shipped v45; scope: `claude/drafts/ch6-8-scenes-draft.md` §1 S-F, S-G, S-H) → **XR11b-1** → **XR11b-2** (Larsen 4e cites; owner, DSK.q-R11) → **C3A → C3B → C3C** (cards, after GATE).
2. GPU lane: **R1b** `Bio · Build · R1b render` → **S1E03V** → **S1E03R**; never two GPU steps at once.
3. No lane: **S1E03P** `Bio · Episode · S1E03 script` (Cowork; prompt in `claude/drafts/s1-schedule-draft.md` §8).
