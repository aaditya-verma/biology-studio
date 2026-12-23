# Status — updated 23 Dec 2026

*(Purpose: now · next · lock, one screen (D-040). Every step's status, blocks, pendencies and what you owe: `build/steps.json`, drawn at https://aaditya-verma.github.io/biology-studio/#progress. Finished work: `logs/build-log.md` (older Now lines: its archive section at the end). Updated: 23 Dec 2026 · Bio · Fix · Lesson v06 day stamp (R1b done, Lesson v06, app v49, D-149, lock released). Before: 23 Dec 2026 · Bio · Build · V5b placenta scenes (part 2) (D-148, app v48, T31, lock released). Before: 23 Dec 2026 · Bio · Build · episode tools (EPT: tools take any episode, D-147, S1E08/11/13/15 scripts logged, lock released). Before: 23 Dec 2026 · Bio · Build · L3F play files (part 3) (L3F3: the Lesson plays in the app, v47, T29, D-146, lock released). Before: 23 Dec 2026 · Bio · Fix · Lesson S10 corner text (S10C: Lesson v05 published, R1b.q8 = B, D-145, lock released). Before: 22 Dec 2026 · Bio · Fix · Lesson labels + overlay blink (LOB: Lesson v04 not published, R1b.q8, app v46, D-144, lock released). Before: 22 Dec 2026 · Bio · Build · V5b placenta scenes (part 1, v45, D-143, lock released). Before: 22 Dec 2026 · Bio · Fix · S1 schedule rows (S1S, D-142, lock released).)*

## Lock
- Build lock: free (released by `Bio · Fix · Lesson v06 day stamp`, 23 Dec 2026, 22:23 IST, before CI green — owner order)

## Now
- **App v49 — the corrected Lesson plays (R1b done, D-149)** (23 Dec): Lesson v06 shows **Fetus / newborn** at 4:12–4:29 (v05 said "Day 0"); voice and captions unchanged. G-Sci, G-Art, G-Eng pass. Published on F: and the release; S1E01 is finished. **Your turn: T29** (~5 min, phone, on v49).
- **App v48 — the placenta in 3D (V5b part 2, D-148)** (23 Dec): two new scenes, *Inside the placenta* (month 4 → term) and *The placental membrane* (four layers become two), and five new drills on the Ch 8 cards; tap a structure to see its name; phones show about four labels at a time. G-Sci, G-Learn, G-Eng, G-A11y pass; G-Art passes the pictures and waits only for your phone speed. **Your turn: T31** (~8 min, phone; step 1 first).
- **The video tools now take any episode (EPT, D-147)** (23 Dec): builder, docs, look ids, render queue, labels, packer, host kit and animatic take `--episode`; S1E01's output is byte-identical. A shot's look id covers only the code that shot uses, so preparing one episode no longer voids another's finished shots. New finals render at 720p (about 2× faster; 1080p by choice per hero shot). A two-shot test episode runs in CI. G-Eng pass (fresh reviewer, 3 rounds). No app change.
- **Four more scripts are in (S1E08, S1E11, S1E13, S1E15)** (23 Dec): gated and copied to the repo. S1E05 and S1E02 are written but wait for their cards (C3A). **Your calls:** S1E08P.q2–q6, S1E13P.q4 (app › Progress › Your inputs).
- **App v47 — the Lesson plays in the app (L3F3)** (23 Dec): Today › Watch and Learn › Ch 5 show **Lesson ▶** beside General ▶ and Short ▶ (5:21, Mary, stops after each idea, two questions). G-Eng, G-Learn, G-A11y pass (fresh reviewers); a small player follow-up (card *Watch it* → the Lesson's right idea, the video's name) is logged for the next lock Fix. Also: the S1E03 script is logged (S1E03P done), and two Desk answers are in (D-146: docs-only commits may run the layout check on Progress only; the render queue gets a heat cap in EPT). **Your turn: T29** (~5 min, phone).
- **S1E01 Lesson v05 published (S10C, D-145)** (23 Dec): your pick B is in — in S10 the Part chip and day stamp fade out together while our cell's ring passes under them (~2.5 s), then come back. Overlay only: no frame re-rendered, look ids unchanged, General + Short untouched. A fresh G-Art passed it first round; G-Learn's v04 verdicts carry over (no words changed). On F:, Drive (captions, transcript, manifest — the videos are too big for the Drive connector) and its release. **In the app: v47 (L3F3).**
- **S1E01 Lesson: labels fixed (v04, superseded by v05) (LOB, D-144, app v46)** (22 Dec): the overlay tool now keeps label chips off our cell's ring and every highlight ring, nothing blinks at cuts, the day stamp never flashes; no frame re-rendered, General + Short unchanged. G-Learn and G-Sci pass Lesson v04. G-Art failed its 3rd round on one point: in S10 (121–123 s) the camera carries our cell's ring under the corner text (Part chip, day stamp) for ~2 s. **Your call: R1b.q8** — A accept (recommended; then it publishes) or B fade the corner text there. Also: CI was red from V5b's new Scenes row at 200 % text — fixed (app v46).
- **App v45 — the first placenta scene: the sac in the uterus, weeks 3 → 16 (V5b part 1, D-143)** (22 Dec): 3D › *The sac in the uterus* (cards E08.03.01, E08.05.01) — fetal tissue teal, maternal apricot, with a "Colours:" legend; bushy vs smooth chorion, the three deciduae, the amnion filling the sac, stalk → cord. Your Q8/Q9 answers are in. G-Sci, G-Eng, G-Art, G-A11y pass. **Part 2 next** (two more scenes + card drills); its owner check comes then.
- **Season 1 is scheduled (S1S, D-142)** (22 Dec): 80 new rows — S1E02–S1E19 (script · scenes · render · in the app), Lessons only for S1E09, S1E11, S1E13, S1E18, plus **EPT** (tools take any episode) and **C3A–C3C** (the 19 missing cards, after GATE). Scene-ready order, S1E03 first; season done ~12 Mar 2027 (draft estimate). Overlap rule (next episode's scenes while the last renders) is *proposed*. GATE day 1 = 20 Dec, so it ends ~26 Dec. No app code changed.
- **App v44 — the desktop search box stays wide enough at bigger text (DL2F)** (22 Dec): CI was red on DL2 (search field 34 px on Map at 1440×900, 125 % text); below 11.5 em the "/" hint now drops, so the field keeps 68 px. Nothing else changes. G-Eng + G-A11y pass; full local checks pass.
- **App v43 — the desktop app fills the window (DL2)** (22 Dec): one search (Ctrl K), a menu with words from 1440 px, a side panel that is never empty. Phones and tablets look as before. G-Eng + G-A11y + G-Art pass. **Your turn: T27** (~10 min; confirms D-140 j).
- **App v42 — the General and the new Short play in the app (L3F part 2)** (22 Dec): Today › Watch shows **General ▶** (2:41, stops after each idea, two questions) and **Short ▶** (v03, voice Mary). The tap question scores the layer you touch; border taps ask again; the transcript hides the answers until you try. G-Eng + G-Learn pass. DL2's full layout check covers it. **Your turn: T28** (~5 min).
- **App v41 — the S1E01 videos are easy to find (WEN)** (21 Dec): a **Watch** card on Today and a row in Learn › Ch 5. **Your turn: T26** (~3 min).
- **App v40 — move the 3D view, zoom where you point, zoom the video (VPZ)** (21 Dec). **Your turn: T25** (~5 min) → confirms D-136.
- **S1E01 render (R1b, GPU lane, run closed 22 Dec):** voice **Mary** (D-138). Short v03 and General v01 published and in the app (v42). Lesson v06 replaced v05 on 23 Dec (D-149). **Lesson v05 published** (S10C, 23 Dec: S10 corner text fades over the ring, R1b.q8 = B). **In the app since v47 (L3F3).**
- **A commit can no longer leave sources.json stale (PCH, D-137, confirmed)** (21 Dec).

## Waiting on you
- **T31** (the placenta in 3D, ~8 min, phone; step 1 closes the design gate).
- **S1E08P.q2–q6**, **S1E13P.q4** (script picks) · **EPT.q2** (test every-2nd-frame rendering?).
- **T29** (the Lesson, ~5 min, phone) · **T27** (desktop layout, ~10 min, laptop + monitor) · **T28** (General + Short, ~5 min) · **T26** (Watch, ~3 min) · **T25** (move + zoom, ~5 min) · **T24** (trunk-slice drills on 7 cards, v38, ~12 min; unblocks V5b–V5e). The rest: app › Progress › Your inputs.
- The Professor: T5, T10 part B, H2b.q1 and K1.q1, after PRI.

## Next (in order)
<!-- next:auto -->
Schedule (auto · check.py --next · est. from 23 Dec; order fixed, dates move):
- Lock: XR11B1 [Code] ~24 Dec next → XR11B2 [Code] ~24 Dec → V5c [Code] ~25 Dec → V5d [Code] ~25 Dec
- GPU: S1E03R [Code] ~26 Dec next → S1E08V [Code] ~27 Dec → S1E11V [Code] ~27 Dec → S1E13V [Code] ~2 Jan
- You (no lock): H1·T5 [Cowork] ~23 Dec now → H2·T10 [Cowork] ~23 Dec now → K1·T2 [Cowork] ~23 Dec now → +7 more now → GATE [Cowork] ~28 Dec next → S1E05P [Cowork] ~30 Dec → S1E02P [Cowork] ~31 Dec → S1E04P [Cowork] ~31 Dec
- Critical path: GATE (ends ~28 Dec)
- Your inputs first: T2 (unblocks 113) · T5 (unblocks 113) · M1.q4 (unblocks 76)
- Professor (optional, 7): H2b.q1 · K1.q1 · XR11B1.q4
- Run in: XR11B1 → Code (takes the build lock: changes cards, checkers and docs, runs the checks, pushes) · S1E03R → Code (renders on the laptop GPU: desktop app with the laptop shell on)
- Lock: free
<!-- /next:auto -->
1. Lock lane: **XR11b-1** `Bio · Fix · R11 incorporate (E00–E05)` → **XR11b-2** (Larsen 4e cites; owner, DSK.q-R11) → **C3A → C3B → C3C** (cards, after GATE).
2. GPU lane: **S1E03V** `Bio · Build · S1E03 scenes` (prompt in master plan §13) → **S1E03R**; never two GPU steps at once.
3. No lane: **S1E04P** `Bio · Episode · S1E04 script` (Cowork; prompt in Studio home `handoff\s1e02\README.md`).
