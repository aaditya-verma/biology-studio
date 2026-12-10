# Status — updated 10 Dec 2026

*(Purpose: now · next · lock — nothing else (D-040). Every step's status, blocks, pendencies and what you owe: `build/steps.json`, drawn at https://aaditya-verma.github.io/biology-studio/#progress. Finished work: `logs/build-log.md`. Updated: 10 Dec 2026 · Bio · Build · K5 map views (K5 → owner check T19, v27, D-114; lock released after CI). Before: 10 Dec 2026 · Bio · Fix · drill still cut (DSC → owner check T18, v26; lock released after CI). Before: 10 Dec 2026 · Bio · Build · V4 viewer controls (V4 → owner check T17, v25, D-113; DSC Fix added; lock released after CI). Before: 9 Dec 2026 · Bio · Build · R1T render tools (R1T done, D-112 proposed, R1F row; lock released). Before: 28 Nov 2026 · Bio · Build · M1b v8 install (stopped at start checks, M1V8 parked, lock released). Before: 28 Nov 2026 · Bio · Fix · GPU first (D-110; STATUS cut to one screen — the old Now lines are in the build log). Before: 27 Nov 2026 · Bio · Build · W6 desk.)*

## Lock
- Build lock: Aaditya · Bio · Build · SR2 book vs research · 10 Dec 2026, 20:02 IST (cloud clone, route A, lock lane)

## Now
- **K5 built — Book map views** (10 Dec, `Bio · Build · K5 map views`, route A, app **v27**, **D-114** proposed): the Book map home is now the **Mosaic** — one tile per chapter, sized by its concepts, coloured by Mastery · Due · Layer; tap → the chapter's concepts. **By week** is the **River** (weeks 1–8, ecto · meso · endo lanes), **By layer** the **Bloom**; every concept shows **Needs · Unlocks** (a star view, a list at big text); new **Explore** tab (Bloom + Metro). Concept-graph data only. Gates G-Eng, G-A11y, G-Art pass; full layout-check 0 issues. → owner check **T19** (~10 min; can share the T17 + T18 sitting).
- **DSC fixed — drill pictures show their cut** (10 Dec, `Bio · Fix · drill still cut`, route A, app **v26**): the 3D still behind each *frames* / *folded* option never drew its cut (a line hidden in a code comment since U3b), so the Notochord card's *put the cuts in order* question showed three identical pictures; now each shows its cross-section (band · rising · rod). Test added; G-Eng + G-Learn pass; full layout-check 0 issues. → owner check **T18** (~3 min, can share the T17 sitting).
- **V4 built — viewer controls** (10 Dec, `Bio · Build · V4 viewer controls`, route A, app **v25**, **D-113** proposed): on phone + tablet portrait the 3D controls fold to title + day row (grip + *Controls* chevron); each tissue layer gets **Hidden · See-through · Solid** (labels hide only at Solid), kept for the visit; drills and stills keep the scene's own look. Gates G-Eng, G-A11y, G-Art pass; full layout-check 0 issues. → owner check **T17** (~15 min; T13c can share the sitting). Found: drill stills never draw their cut (older bug) → new lock-lane Fix **DSC**, next.
- **R1T done — render tools** (9 Dec, `Bio · Build · R1T render tools`, route A): nine tools in `tools/episode/` (voice, timing, shots, mix, captions, chapters, renditions + manifest, render check MM1–MM8 + sign-off, F: copy), selftests in CI; **D-112 decided** (render defaults; owner confirmed as proposed, 10 Dec). Leftovers → tentative lock-lane Fix **R1F** (overlay compositor, T4/P1.q2 wording + V-needs, music, torchaudio), after LD1; R1 needs it.
- **Look-dev before render — D-111** (9 Dec, `Bio · Fix · look-gap rows`, route A, docs + steps.json): new **LD1** (GPU lane, no lock) proves the D-041 look on one hero shot — "Cut across the disc", day 17 — and times Cycles vs Eevee Next; **R1 held** until LD1 passes G-Art vs QR03 (Short + primer) and QR04/QR05 (Lesson), then splits R1a scene build / R1b render; **T1 superseded** by LD1 (T16); M1V8 runs after LD1.
- **⚠ Laptop drives not safe** (28 Nov): no GPU step (LD1, M1V8, R1) until **M1V8.q1** — back up D:, `chkdsk D: /scan`, plan a new drive, check F:. Cloud-clone steps (V4, SR2) go on.
- **Waiting on you:** **T19** (Book map views) + **T17** (V4 viewer controls) + **T18** (drill pictures) on v27 · **M1V8.q1** (drive fix) → **LD1.q1** (copy QR03–QR05 + Record_2026-11-17 to `_lookgap-tmp\`); P1 + P1F → T4 part A + P1.q2 (~6 min); W6 → T13d; U3b → T13c; SR1 → T14; the rest on Plan › Your inputs.

## Next (in order)
<!-- next:auto -->
Schedule (auto · check.py --next · est. from 10 Dec; order fixed, dates move):
- Lock: SR2 [Code] ~12 Dec now → R1F [Code] ~12 Dec next → L3 [Code] ~13 Dec → W5b [Code] ~12 Dec → FA [Code] ~13 Dec
- GPU: LD1 [Code] ~12 Dec next → R1 [Code] ~12 Dec
- You (no lock): H1·T5 [Cowork] ~10 Dec now → H2·T10 [Cowork] ~10 Dec now → K1·T2 [Cowork] ~10 Dec now → +9 more now → V4·T17 [Cowork] ~11 Dec next → DSC·T18 [Cowork] ~11 Dec → K5·T19 [Cowork] ~11 Dec → W6·T13d [Cowork] ~11 Dec
- Critical path: GATE (ends ~17 Dec)
- Your inputs first: LD1.q1 (blocks a start · unblocks 4) · T2 (unblocks 52) · H1.q4 (unblocks 51)
- Run in: R1F → Code (takes the build lock: changes app or tools, runs the checks, pushes) · LD1 → Code (renders on the laptop GPU: desktop app with the laptop shell on)
- Lock: Aaditya · Bio · Build · SR2 book vs research · 10 Dec 2026, 20:02 IST (cloud clone, route A, lock lane)
<!-- /next:auto -->
1. **SR2** — next lock-lane chat (cloud clone, route A, prompt in master plan §13, tentative: scope step first) while LD1 waits; **R1F** goes first once LD1 is done (prompt to write); then **FA** in the lock lane.
2. You: **M1V8.q1** (fix the laptop drives), then **LD1.q1** (reference copy) — LD1, M1V8 and R1 wait on them; and T4 part A + P1.q2 for R1F → R1.
3. GPU lane: **LD1** `Bio · Build · LD1 look-dev` (laptop clone, route B, prompt in master plan §13) → **M1V8** (unpark) → **R1** (R1a + R1b; LD1 drafts R1a's prompt, a lock-lane `Bio · Fix · LD1 end duties` commits it).
