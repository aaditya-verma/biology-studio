# Status — updated 10 Dec 2026

*(Purpose: now · next · lock — nothing else (D-040). Every step's status, blocks, pendencies and what you owe: `build/steps.json`, drawn at https://aaditya-verma.github.io/biology-studio/#progress. Finished work: `logs/build-log.md`. Updated: 10 Dec 2026 · Bio · Build · V4 viewer controls (lock taken, run open, scope step 1). Before: 9 Dec 2026 · Bio · Build · R1T render tools (R1T done, D-112 proposed, R1F row; lock released). Before: 28 Nov 2026 · Bio · Build · M1b v8 install (stopped at start checks, M1V8 parked, lock released). Before: 28 Nov 2026 · Bio · Fix · GPU first (D-110; STATUS cut to one screen — the old Now lines are in the build log). Before: 27 Nov 2026 · Bio · Build · W6 desk.)*

## Lock
- Build lock: Aaditya · Bio · Build · V4 viewer controls · 10 Dec 2026, 02:48 IST (cloud clone, route A, lock lane)

## Now
- **R1T done — render tools** (9 Dec, `Bio · Build · R1T render tools`, route A): nine tools in `tools/episode/` (voice, timing, shots, mix, captions, chapters, renditions + manifest, render check MM1–MM8 + sign-off, F: copy), selftests in CI; **D-112 decided** (render defaults; owner confirmed as proposed, 10 Dec). Leftovers → tentative lock-lane Fix **R1F** (overlay compositor, T4/P1.q2 wording + V-needs, music, torchaudio), after LD1; R1 needs it.
- **Look-dev before render — D-111** (9 Dec, `Bio · Fix · look-gap rows`, route A, docs + steps.json): new **LD1** (GPU lane, no lock) proves the D-041 look on one hero shot — "Cut across the disc", day 17 — and times Cycles vs Eevee Next; **R1 held** until LD1 passes G-Art vs QR03 (Short + primer) and QR04/QR05 (Lesson), then splits R1a scene build / R1b render; **T1 superseded** by LD1 (T16); M1V8 runs after LD1.
- **⚠ Laptop drives not safe** (28 Nov): no GPU step (LD1, M1V8, R1) until **M1V8.q1** — back up D:, `chkdsk D: /scan`, plan a new drive, check F:. Cloud-clone steps (V4, SR2) go on.
- **Waiting on you:** **M1V8.q1** (drive fix) → **LD1.q1** (copy QR03–QR05 + Record_2026-11-17 to `_lookgap-tmp\`); P1 + P1F → T4 part A + P1.q2 (~6 min); W6 → T13d; U3b → T13c; SR1 → T14; the rest on Plan › Your inputs.

## Next (in order)
<!-- next:auto -->
Schedule (auto · check.py --next · est. from 10 Dec; order fixed, dates move):
- Lock: V4 [Code] ~12 Dec now → R1F [Code] ~12 Dec next → SR2 [Code] ~12 Dec → W5b [Code] ~12 Dec → FA [Code] ~13 Dec
- GPU: LD1 [Code] ~12 Dec next → R1 [Code] ~13 Dec
- You (no lock): H1·T5 [Cowork] ~10 Dec now → H2·T10 [Cowork] ~10 Dec now → K1·T2 [Cowork] ~10 Dec now → +9 more now → W6·T13d [Cowork] ~11 Dec next → U2·T13b [Cowork] ~11 Dec → SR1·T14 [Cowork] ~11 Dec → U3b·T13c [Cowork] ~11 Dec
- Critical path: GATE (ends ~17 Dec)
- Your inputs first: LD1.q1 (blocks a start · unblocks 4) · T2 (unblocks 50) · H1.q4 (unblocks 49)
- Run in: R1F → Code (takes the build lock: changes app or tools, runs the checks, pushes) · LD1 → Code (renders on the laptop GPU: desktop app with the laptop shell on)
- Lock: Aaditya · Bio · Build · V4 viewer controls · 10 Dec 2026, 02:48 IST (cloud clone, route A, lock lane)
<!-- /next:auto -->
1. **V4** — `Bio · Build · V4 viewer controls` [Code] (cloud clone, route A, prompt in master plan §13), then **R1F** (after LD1; prompt to write), **SR2**, **FA** in the lock lane.
2. You: **M1V8.q1** (fix the laptop drives), then **LD1.q1** (reference copy) — LD1, M1V8 and R1 wait on them; and T4 part A + P1.q2 for R1F → R1.
3. GPU lane: **LD1** `Bio · Build · LD1 look-dev` (laptop clone, route B, prompt in master plan §13) → **M1V8** (unpark) → **R1** (R1a + R1b; LD1 drafts R1a's prompt, a lock-lane `Bio · Fix · LD1 end duties` commits it).
