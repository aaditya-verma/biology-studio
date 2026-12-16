# Face-sculpt guide — Nani Koshika v8

*(Purpose: owner sculpt pass on Nani's face (cheeks, nose, mouth) that the kit picks up by itself. Owner doc: `build/studio-playbook.md` §5b. Updated: 21 Nov 2026 · Bio · Build · M1b look pass (v8), D-059.)*

**Time:** 2–4 h. **Goal:** look-bar face row ≥ 4 — sculpted cheeks, a small nose, a smiling mouth (no moustache).
**Try first (10 min):** run the v8 scripted face. Only sculpt if the face row stays ≤ 3.

## 0. How it works
- The kit builds the body from numbers. If `handoff\m1b-host\sculpt\nani_face_v1.blend` exists, it copies your sculpted vertex positions onto the body.
- It only works if the **vertex count is the same**: 32,514 (body_seg 256 × 128).
- Eyes, brows, glasses and the lip line sit on the **scripted** surface. They do not follow your sculpt.

## 1. Get the base (5 min)
1. Anaconda Prompt → `conda activate bio` → `cd E:\Projects\biology_studio\tools\m1b-host`
2. `python m1b.py sheet --preview --only front --no-sim --debug`
3. Open `out\debug\host_sheet.blend` in Blender 4.5.
4. Overlays › Statistics on. Click `body`. Check: **Vertices 32,514**.

## 2. Set up (2 min)
- Hide shawl, fringe, arms, book (eye icon) so you see the face.
- Sculpt Mode. Symmetry: **X** on.
- **Never:** Dyntopo, Remesh, Multires, Decimate, Apply modifier, Join. Any of these changes the vertex count and the kit ignores the file.
- Turnaround ref on a second screen: look only, never trace (G1).

## 3. Sculpt, in this order
| Part | Brush | Do | Stop when |
|---|---|---|---|
| Cheeks | Inflate, then Smooth | Soft apples below and outside the eyes, highest just above the mouth corners | They catch the key light as a round highlight in the front view |
| Nose | Clay Strips, Smooth | A small round button between the eyes and the mouth | It shows a soft shadow in the side view, not a horn |
| Mouth | Crease along the carved line | Deepen the corners and turn them up a little | The line reads as a smile from 2 m on a phone |
| Lower lip | Draw (low strength), Pinch on the top edge | A soft fullness under the line | The lip line sits in a groove, not on top of the skin |
| Chin | Smooth | Blend the lower lip into the egg | No step under the lip |

Keep it soft: big brush, low strength, Smooth often.

## 4. Don't
- Don't move the skin under the eyes, brows or glasses (> 2 mm). They would float or sink.
- Don't move the mouth line up or down. If you must, write the new height in the next chat (`quality.face.mouth.z`, now −0.03) so the lip line is re-seated.
- No dots, rings, lumps or blobs anywhere (D5: nothing that reads as an organelle or a cell part).
- Don't change the outline of the egg seen from the side (the host-vs-plate gate measures that edge).

## 5. Save (1 min)
1. Object Mode. The object must still be called `body`.
2. File › Save As → `E:\Projects\biology_studio\handoff\m1b-host\sculpt\nani_face_v1.blend` (make the `sculpt` folder).
3. Later versions: `nani_face_v2.blend`, and change `quality.face.sculpt.file` in `host.json`. Never overwrite (H7).

## 6. Check (5–10 min)
1. `python m1b.py selftest` → `face sculpt file: found`.
2. `python m1b.py sheet --preview --only front` → `out\build_log_sheet.json` › notes says `face sculpt: applied`. If it says `vertex count … ≠ 32514`, redo from step 1 without Remesh or Multires.
3. The shawl sim re-runs once by itself (the sculpt changes the collider).
4. `python m1b.py compare` → score the face row on `out\review\compare_sheet.png` (pass ≥ 4).

## Turn it off
Set `quality.face.sculpt.on` to `false` in `host.json` → the scripted face comes back.
