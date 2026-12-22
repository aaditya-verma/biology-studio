# Status — updated 22 Dec 2026

*(Purpose: now · next · lock, one screen (D-040). Every step's status, blocks, pendencies and what you owe: `build/steps.json`, drawn at https://aaditya-verma.github.io/biology-studio/#progress. Finished work: `logs/build-log.md` (older Now lines: its archive section at the end). Updated: 22 Dec 2026 · Bio · Fix · DL2 CI (DL2F, app v44).)*

## Lock
- Build lock: free (released by `Bio · Fix · DL2 CI`, 22 Dec 2026, 13:22 IST; checks 50990118704 green on fa6eff6)

## Now
- **App v44 — the desktop search box stays wide enough at bigger text (DL2F)** (22 Dec): CI was red on DL2 (search field 34 px on Map at 1440×900, 125 % text); below 11.5 em the "/" hint now drops, so the field keeps 68 px. Nothing else changes. G-Eng + G-A11y pass; full local checks pass.
- **App v43 — the desktop app fills the window (DL2)** (22 Dec): one search (Ctrl K), a menu with words from 1440 px, a side panel that is never empty. Phones and tablets look as before. G-Eng + G-A11y + G-Art pass. **Your turn: T27** (~10 min; confirms D-140 j).
- **App v42 — the General and the new Short play in the app (L3F part 2)** (22 Dec): Today › Watch shows **General ▶** (2:41, stops after each idea, two questions) and **Short ▶** (v03, voice Mary). The tap question scores the layer you touch; border taps ask again; the transcript hides the answers until you try. G-Eng + G-Learn pass. DL2's full layout check covers it. **Your turn: T28** (~5 min).
- **App v41 — the S1E01 videos are easy to find (WEN)** (21 Dec): a **Watch** card on Today and a row in Learn › Ch 5. **Your turn: T26** (~3 min).
- **App v40 — move the 3D view, zoom where you point, zoom the video (VPZ)** (21 Dec). **Your turn: T25** (~5 min) → confirms D-136.
- **S1E01 render (R1b, GPU lane, running):** voice is now **Mary** for every cut (D-138). Short v03 and General v01 are published and in the app (v42). The **Lesson** is still to render; a short lock-lane chat then wires it in (row **L3F3** = L3F part 3).
- **A commit can no longer leave sources.json stale (PCH, D-137, confirmed)** (21 Dec).

## Waiting on you
- **T27** (desktop layout, ~10 min, laptop + monitor) · **T28** (General + Short, ~5 min) · **T26** (Watch, ~3 min) · **T25** (move + zoom, ~5 min) · **T24** (trunk-slice drills on 7 cards, v38, ~12 min; unblocks V5b–V5e). The rest: app › Progress › Your inputs.
- The Professor: T5, T10 part B, H2b.q1 and K1.q1, after PRI.

## Next (in order)
<!-- next:auto -->
Schedule (auto · check.py --next · est. from 22 Dec; order fixed, dates move):
- Lock: DL2 [Code] ~23 Dec next → V5b [Code] ~24 Dec → L3F3 [Code] ~24 Dec → XR11B1 [Code] ~25 Dec
- GPU: R1b [Code] ~22 Dec now
- You (no lock): H1·T5 [Cowork] ~22 Dec now → H2·T10 [Cowork] ~22 Dec now → K1·T2 [Cowork] ~22 Dec now → +4 more now → GATE [Cowork] ~29 Dec next
- Critical path: GATE (ends ~29 Dec)
- Your inputs first: T2 (unblocks 41) · T5 (unblocks 41) · T28 (unblocks 5)
- Professor (optional, 3): H2b.q1 · K1.q1 · XR11B1.q4
- Run in: DL2 → Code (takes the build lock: changes app or tools, runs the checks, pushes)
- Lock: Aaditya · `Bio · Build · DL2 desktop shell` · 22 Dec 2026, 00:41 IST
<!-- /next:auto -->
1. Lock lane: **V5b** `Bio · Build · V5b placenta scenes` (scope: `claude/drafts/ch6-8-scenes-draft.md` §1 S-F, S-G, S-H). **L3F3** `Bio · Build · L3F play files (part 3)` (the Lesson; needs R1b to publish it) → **XR11b-1** → **XR11b-2** (Larsen 4e cites, E00–E05 then E06–E08; owner, DSK.q-R11).
2. GPU lane: **R1b** `Bio · Build · R1b render`; never two GPU steps at once.
