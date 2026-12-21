# Viewer pan + zoom-to-point — ideation draft (20 Dec 2026)
*Chat: Bio · Ideation · Viewer pan + zoom. Status: **built** 21 Dec 2026 (`Bio · Fix · VPZ viewer pan + zoom`, app v40) → folded into design-plan §2 + §4.6, scene-spec §3, **D-136** (owner check **T25**; VPZ→D-136, T-VPZ→T25). Built as written except the safe picks in D-136 (chip top-right, plain scroll at 1× scrolls the page, no double-tap zoom in a spatial Check, double-tap brings the point to the centre); §4.4 *Turn it in 3D* not built (play files have no scene + day). Ids `VPZ` / `D-VPZ` / `T-VPZ` are placeholders (W5) — the build takes the next free ids; check.py fails a clash.*

## 1. Problem (owner, 20 Dec)
You can't zoom in and reach the corners of a 3D model. Cause (code read, app v37):
- `14-scene3d.mjs` `placeCamera()`: the camera always `lookAt(0,0,0)`; zoom scales the ortho frustum about the centre. The only offset is `V.pan` (L1F phone framing), which is not user-driven.
- `13-viewer.js` gestures: 1 finger = orbit · 2-finger pinch = zoom (about the centre) · wheel = zoom (about the centre) · dblclick = reset. No pan anywhere.
- `23-player.js` (episode player): plain video; no zoom/pan gestures at all.

## 2. Owner answers
- **VPZ.q1 = both** — 3D viewer **and** episode player.
- **VPZ.q2 = recommended** — 1 finger stays **turn**; no Turn|Move toggle.

## 3. Design — 3D viewer (D-VPZ, proposed)
1. **Pan:** two-finger drag (touch, combined with pinch) · right-drag, middle-drag or Shift+drag (mouse) · Shift+arrows (keys). Pan moves the camera **target** in the camera plane (not the frustum), so…
2. **Turn about the target:** orbit pivots on the screen centre after a pan; the corner you zoomed into stays in view.
3. **Zoom to point:** pinch zooms about the finger midpoint; wheel about the cursor; ＋/− buttons and keys about the screen centre.
4. **Double-tap/click:** on the model → 2× zoom about that point; on empty stage → reset (as now). Rail ⟲ always resets (target, az, el, zoom). In a drill, double-tap keeps going to the drill's home view (unchanged).
5. **Clamp:** at least 20 % of the scene bbox stays inside the visible stage (padding = sheet, V4).
6. **Reset view chip** on the stage when target ≠ home or zoom ≠ 1.
7. **State:** target saved with az/el/zoom (`state()`, `scSave`, survives rotate); `st.zoomed` also set by pan. Rotate drills still score angle only; `still()` ignores the target unless the state gives one.
8. Labels, leader lines, scale bar, gizmo follow (scale bar already zoom-aware).
9. Reduced motion: no inertia, no animated zoom.

## 4. Design — episode player
1. Pinch / wheel / double-tap zoom on the video frame (1×–4×), about the point; **one-finger drag pans when zoomed** (no turn in a video); double-tap at > 1× → back to 1×.
2. Zoom stays through play and pause; a **1×** chip resets. Captions and the idea pause panel stay unzoomed.
3. Spatial Check taps map through the zoom transform (tap box test at 1× and 2×).
4. Optional, only if the play file already names the scene + day: **Turn it in 3D** on the idea pause panel → `#scene=<id>` at that day. Else log as a pendency (play_pack would need the field).

## 5. Layout (C13)
All 5 classes, portrait + landscape: gestures the same; Reset chip top-left of the stage clear of stamp/gizmo; hover hint on desktop ("Right-drag to move"). Touch targets ≥ 44 px.

## 6. Debug + edit hooks (RULES §I)
`?debug=viewer`: target xyz, zoom pivot, clamp hits. `?debug=player`: video zoom + origin. ✎ hooks on the new chip and hint strings (`content/strings.js`).

## 7. Checks
91-tests: pan math, zoom-to-point keeps the point fixed (±1 px), clamp, state round-trip, drill score unchanged, spatial-check mapping at 2×. layout-check: chip at 13 sizes × P/L. Gates: G-Eng, G-A11y (keys, pointer alternatives, SR announces "View moved"/"Reset"), separate reviewers. Owner check **T-VPZ** (~5 min, phone + laptop).
