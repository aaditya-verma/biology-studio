/* Biology Studio — 3D scene engine (three.js r170, vendored in lib/three-r170/). Owner docs: docs/scene-spec.md (format, C2),
   build/design-plan.md §2 (3D viewer row) + §7. Loaded on demand by src/js/13-viewer.js (first load stays light, H8).
   Geometry mirrors tools/m1-bakeoff/common/scene_math.py (same names + formulas): outline → half-plane clip → prisms.
   Colours, edges and patterns come ONLY from the CSS tokens read off the stage element (RULES B3) — never from scene files.
   V2 (D-054): `notochord` part (lofted midline tube: prenotochordal strand → notochordal plate → rod, cranial end first per the book, D-029),
   per-key fit_mm, disc streak_scale + meso_midline_gap, stills of any state (snapshot — drills), viewAngle (rotate drills), context-loss hooks.
   L1F: `axis-o` anchor (the arrows' origin — the viewer keeps labels off the axis arrows) and screenBox() (drill framing keeps the embryo + ruler clear of the overlays).
   U3b: outline() — the model's convex outline on screen (labels sit off it; the layout audit checks labels + start framing against it).
   V3 (D-075): `tracer` part — one marked cell on a path keyed by day (traceAt, shared with the viewer + tests; scene-check mirrors it); drawn only while
   a trace drill names it (state.trace), over the tissue, ctx fill + accent ring (B3), at least min_px on screen.
   V5a (D-125 d, D-130): `loft` part — closed section outlines keyed by day, eased point by point, extruded along a straight path into a slab
   (loftShapes(), shared with the tests; scene-check mirrors it); spaces (draw:false) are anchors only. stampOf() reads fetal keys (stage null + week, D-125 b).
   V5c part 2: a `tracer` in a neural scene rides one somite pair's level — traceNeuroPos(); scene-check + card-check mirror its places (TRACE_NEURO).
   V5d (D-125 d): the loft's `curved` path — the midline slice that folds (pathAt(), curvedShapes(); mirror: tools/scene-check/curved.py) + `mark`, an accent ring round a place.
   V5a part 2 (D-125 f): a `tracer` in a loft scene (no disc) rides a loft outline's anchor — traceLoftPos(); scene-check + card-check mirror it.
   V5b (D-125 e, D-143): segment mode — a layer token `s-<organ>-<seg>` reads --s-<organ>-<seg>(-edge, -text) off the stage and its pattern from the
   organ's segments.json entry (S._organ, attached by the viewer); `sac` part — the loft outline format in the cut plane [x, z], each outline revolved
   about z (shells cut open on y = 0) or extruded across it as a slab (sacShapes(), shared with the tests; scene-check mirrors it); `villi` part —
   instanced tufts rooted along a stretch of a sac/loft outline (villiRoots(), shared with the tests + scene-check's count).
   V5c: `neural` + `somites` parts — the neural plate rolled into the tube by its fusion fronts, the pairs beside it (neuroState(), neuralSection(),
   somiteAt(), shared with the tests); a cut fixed at one somite pair (`cut.pair`); loose cells (crest, sclerotome) as instanced spheres (addCells()).
   V5e: `form` part — a whole small body built from tapered tubes in body lengths, scaled by the day's size (formTubes(), tubeGeo()); `levels` part — a ladder of
   backbone levels that slides past a slice; a loft outline may change in only a part of a step (`step`), exist on some days (`days`), or lose its midline seam (`fuse`).
   EDIT: lights + materials in makeRenderer(); pattern drawings in PATTERNS; budgets in CONFIG.viewer (02-config.js). */
import * as THREE from '../../lib/three-r170/three.module.min.js';

const lerp = (a, b, t) => a + (b - a) * t, clamp01 = t => Math.max(0, Math.min(1, t)), smooth = t => { t = clamp01(t); return t * t * (3 - 2 * t); };
export const REVISION = THREE.REVISION;

/* ---------- 1. tokens → colours + pattern textures (B3: colour + pattern + label, always) ---------- */
// EDIT: one pattern per token (design plan §1). Drawn in ink over the fill, 64 px tile, 4 periods.
const PATTERNS = {
  epi: (g, ink) => { g.strokeStyle = ink; g.lineWidth = 1.6; for (let y = 8; y < 64; y += 16) for (let x = 8; x < 64; x += 16) { g.beginPath(); g.arc(x, y, 3.4, 0, 7); g.stroke(); } },
  hypo: (g, ink) => { g.fillStyle = ink; for (let x = 0; x < 64; x += 8) g.fillRect(x, 0, 1.6, 64); },
  ecto: (g, ink) => { g.fillStyle = ink; for (let y = 4; y < 64; y += 10.67) for (let x = 4; x < 64; x += 10.67) { g.beginPath(); g.arc(x, y, 2, 0, 7); g.fill(); } },
  meso: (g, ink) => { g.strokeStyle = ink; g.lineWidth = 1.6; for (let k = -64; k < 128; k += 10.67) { g.beginPath(); g.moveTo(k, 64); g.lineTo(k + 64, 0); g.stroke(); } },
  endo: (g, ink) => { g.fillStyle = ink; for (let y = 0; y < 64; y += 8) g.fillRect(0, y, 64, 1.6); },
  crest: (g, ink) => { g.strokeStyle = ink; g.lineWidth = 1.4; for (let k = -64; k < 128; k += 12.8) { g.beginPath(); g.moveTo(k, 64); g.lineTo(k + 64, 0); g.moveTo(k, 0); g.lineTo(k + 64, 64); g.stroke(); } },
  ctx: (g, ink) => { g.fillStyle = ink; for (let i = 0; i < 90; i++) { const x = (i * 37) % 64, y = (i * 23 + (i >> 3) * 7) % 64; g.fillRect(x, y, 1.6, 1.6); } },
  accent: () => {}, guide: () => {},
};
// V5b: segment patterns by the name in segments.json (`pattern`); the germ drawings are reused under plain names, plus a wave (blood)
const PAT_BY_NAME = { rings: PATTERNS.epi, bars: PATTERNS.hypo, hatch: PATTERNS.meso, lines: PATTERNS.endo, cross: PATTERNS.crest, speck: PATTERNS.ctx,
  dots: (g, ink) => { g.fillStyle = ink; for (let y = 4; y < 64; y += 8) for (let x = 4; x < 64; x += 8) { g.beginPath(); g.arc(x, y, 1.5, 0, 7); g.fill(); } },
  wave: (g, ink) => { g.strokeStyle = ink; g.lineWidth = 1.5; for (let y = 6; y < 64; y += 12.8) { g.beginPath(); for (let x = 0; x <= 64; x += 2) g.lineTo(x, y + 3 * Math.sin(x / 64 * 4 * Math.PI)); g.stroke(); } } };
const SHADE = { light: [1, 0.45], dark: [0, 0.35] };   // EDIT: mix toward white / black — keep in step with .sh-light / .sh-dark (app.css) and tools/colour-check
export function readTokens(el) {
  const cs = getComputedStyle(el), v = k => cs.getPropertyValue(k).trim();
  const T = {};
  for (const k of ['epi', 'hypo', 'ecto', 'meso', 'endo', 'crest', 'ctx']) T[k] = { fill: v('--g-' + k), edge: v('--g-' + k + '-edge') || v('--g-' + k), text: v('--g-' + k + '-text') };
  T.accent = { fill: v('--accent'), edge: v('--accent-on-dark') || v('--accent'), text: v('--accent-ink') || '#fff' };
  T.guide = { fill: v('--muted'), edge: v('--ink'), text: v('--ink') };
  T.bg = v('--stage-bg') || v('--bg'); T.patInk = v('--pat-ink'); T.patInkLight = v('--pat-ink-light');
  return T;
}
function patternTexture(T, token) {
  const c = document.createElement('canvas'); c.width = c.height = 64;
  const g = c.getContext('2d'); g.fillStyle = T[token].fill; g.fillRect(0, 0, 64, 64);
  (PATTERNS[token] || PAT_BY_NAME[T[token].pat] || PATTERNS.guide)(g, token === 'ecto' ? T.patInkLight : T.patInk);
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  return t;
}

/* U3b: convex hull of 2D points [x, y] (monotone chain) → [{x, y}] clockwise on screen; the model outline for labels + framing */
export function hull2(P) {
  P = P.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]); if (P.length < 3) return P.map(([x, y]) => ({ x, y }));
  const cr = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]), lo = [], up = [];
  for (const p of P) { while (lo.length >= 2 && cr(lo[lo.length - 2], lo[lo.length - 1], p) <= 0) lo.pop(); lo.push(p); }
  for (let i = P.length - 1; i >= 0; i--) { const p = P[i]; while (up.length >= 2 && cr(up[up.length - 2], up[up.length - 1], p) <= 0) up.pop(); up.push(p); }
  return lo.slice(0, -1).concat(up.slice(0, -1)).map(([x, y]) => ({ x, y }));
}

/* ---------- 2. geometry (mirror of scene_math.py) ---------- */
function outline(L, wr, pear, n) {
  const pts = [];
  for (let i = 0; i < n; i++) { const a = 2 * Math.PI * i / n, x = (L / 2) * Math.cos(a); pts.push([x, (wr * L / 2) * Math.sin(a) * (1 + 0.5 * pear * (x / (L / 2)))]); }
  return pts;
}
const scaleFrom = (pts, ax, k) => pts.map(([x, y]) => [ax + k * (x - ax), k * y]);
/* Sutherland–Hodgman clip of a closed polygon to the half-plane p[axis] >= c (axis 0 = x, 1 = y) */
function clipGe(pts, axis, c) {
  const out = [];
  for (let i = 0; i < pts.length; i++) {
    const p = pts[i], q = pts[(i + 1) % pts.length], pin = p[axis] >= c, qin = q[axis] >= c;
    if (pin) out.push(p);
    if (pin !== qin) { const t = (c - p[axis]) / (q[axis] - p[axis]); out.push([p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])]); }
  }
  return out;
}
function ccw(pts) { let a = 0; for (let i = 0; i < pts.length; i++) { const p = pts[i], q = pts[(i + 1) % pts.length]; a += p[0] * q[1] - q[0] * p[1]; } return a > 0 ? pts : pts.slice().reverse(); }
let PW = 0.6;   // set per scene by build() (units.pattern_mm, V5b part 2) — EDIT: world units per pattern tile (4 periods → one period ≈ 0.15 units = 15 µm)
/* prism from a closed outline; side faces lying on the cut line go to group 1 (opaque "cap" — G-Art: the slice must read) */
function prismGeometry(poly, z0, z1, cut) {
  const n = poly.length, pos = [], uv = [], cap = [], capUv = [];
  let cx = 0, cy = 0; poly.forEach(([x, y]) => { cx += x; cy += y; }); cx /= n; cy /= n;
  const P = (A, B, x, y, z, u, v) => { A.push(x, y, z); B.push(u / PW, v / PW); };
  const onCut = q => cut && Math.abs(q[cut.ax] - cut.c) < 0.008;
  for (let i = 0; i < n; i++) {
    const p = poly[i], q = poly[(i + 1) % n];
    P(pos, uv, cx, cy, z1, cx, cy); P(pos, uv, p[0], p[1], z1, p[0], p[1]); P(pos, uv, q[0], q[1], z1, q[0], q[1]);   // top
    P(pos, uv, cx, cy, z0, cx, cy); P(pos, uv, q[0], q[1], z0, q[0], q[1]); P(pos, uv, p[0], p[1], z0, p[0], p[1]);   // bottom
    const up = p[0] + p[1], uq = q[0] + q[1], A = onCut(p) && onCut(q) ? cap : pos, B = A === cap ? capUv : uv;   // sides: pattern along the rim
    P(A, B, p[0], p[1], z0, up, z0); P(A, B, q[0], q[1], z0, uq, z0); P(A, B, q[0], q[1], z1, uq, z1);
    P(A, B, p[0], p[1], z0, up, z0); P(A, B, q[0], q[1], z1, uq, z1); P(A, B, p[0], p[1], z1, up, z1);
  }
  const g = new THREE.BufferGeometry(), nMain = pos.length / 3;
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos.concat(cap), 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv.concat(capUv), 2));
  g.addGroup(0, nMain, 0); if (cap.length) g.addGroup(nMain, cap.length / 3, 1);
  g.computeVertexNormals();
  return g;
}

/* scene params at a day: eased between the two neighbouring keys (spec §2, §4) */
export function keyState(scene, day) {
  const K = scene.days, d = Math.max(K[0].day, Math.min(K[K.length - 1].day, day));
  let i = 0; while (i < K.length - 2 && d > K[i + 1].day) i++;
  const a = K[i], b = K[Math.min(i + 1, K.length - 1)], span = b.day - a.day, u = span > 0 ? smooth((d - a.day) / span) : 0;
  const pa = {}, pb = {};
  for (let j = 0; j <= i; j++) Object.assign(pa, K[j].params || {});
  Object.assign(pb, pa, b.params || {});
  const p = {}; for (const k of Object.keys(pb)) p[k] = typeof pb[k] === 'number' ? lerp(pa[k] ?? pb[k], pb[k], u) : pb[k];
  const lin = span > 0 ? (d - a.day) / span : 0;
  const fa = a.fit_mm ?? scene.camera.fit_mm, fb = b.fit_mm ?? scene.camera.fit_mm;
  return { day: d, u, lin, a, b, params: p, size_mm: lerp(a.size_mm, b.size_mm, u), fit_mm: lerp(fa, fb, u) };
}
/* V5b part 2 (Q9): true when the scale bar may not show a number — what is drawn has no cited size at this day (spec §4 `drawn`) */
export function illustrative(scene, day) {
  const at = scene.days.find(k => Math.abs(k.day - day) < 0.05), s = keyState(scene, day);
  return (at ? [at] : [s.a, s.b]).some(k => k.drawn === 'illustrative');
}
/* angle (degrees) between two camera orientations (orbit camera, world up = dorsal): view direction AND screen roll count (rotate drills, card-spec §2a) */
export function viewAngle(az1, el1, az2, el2) {
  const basis = (az, el) => { const a = az * Math.PI / 180, e = el * Math.PI / 180, b = [Math.cos(e) * Math.cos(a), Math.cos(e) * Math.sin(a), Math.sin(e)];   // back = camera → out of the screen
    const r0 = [-b[1], b[0], 0], n = Math.hypot(r0[0], r0[1]) || 1, r = [r0[0] / n, r0[1] / n, 0];                    // right = up(z) × back
    const u = [b[1] * r[2] - b[2] * r[1], b[2] * r[0] - b[0] * r[2], b[0] * r[1] - b[1] * r[0]];                         // up = back × right
    return [r, u, b]; };
  const A = basis(az1, el1), B = basis(az2, el2); let tr = 0; for (let i = 0; i < 3; i++) tr += A[i][0] * B[i][0] + A[i][1] * B[i][1] + A[i][2] * B[i][2];
  return Math.acos(Math.max(-1, Math.min(1, (tr - 1) / 2))) * 180 / Math.PI;
}
/* stamp text pieces (spec §8). On a key day: that key's stage + cited size. Between keys: the day span, the stage pair and the
   eased size — never a key's mark (G-Sci: a cited value is shown only where it was cited). */
export function stampOf(scene, day) {
  const s = keyState(scene, day), d = s.day, at = scene.days.find(k => Math.abs(k.day - d) < 0.05);
  const fmt = mm => mm >= 10 ? String(Math.round(mm)) : mm >= 1 ? mm.toFixed(2).replace(/0$/, '') : mm.toFixed(mm < 0.3 ? 2 : 1);   // V5b: whole mm from 10 mm (no '29.0')
  const fet = k => k && k.stage == null && k.week != null;   // D-125 b: a fetal key — no Carnegie stage; week + CRL (cm from 10 mm up)
  if (fet(at) || (!at && (fet(s.a) || fet(s.b)))) {   // either side fetal (G-Eng: CS23 → fetal must not throw): the week comes from the day
    const wk = at ? at.week : d / 7, mm = at ? at.size_mm : s.size_mm, k = at || (s.a.clock === 'LMP' && s.b.clock === 'LMP' ? s.b : {});
    const crl = mm >= 10 ? '≈' + (mm / 10).toFixed(mm >= 100 ? 0 : 1).replace(/\.0$/, '') + ' cm' : '≈' + fmt(mm) + ' mm';
    return { day: String(Math.round(wk)), week: true, stage: '', blend: !at && !!s.b.blend, size: 'CRL ' + crl, mark: at ? at.mark : '', onKey: !!at, lmp: k.clock === 'LMP' ? Math.round(wk) + 2 : null };   // EDIT: LMP = fertilization + 2 weeks (D-030)
  }
  if (at) return { day: String(at.day), stage: at.stage, size: '≈' + fmt(at.size_mm) + ' mm', mark: at.mark, onKey: true };
  const whole = Math.abs(d - Math.round(d)) < 0.05, dayTxt = whole ? String(Math.round(d)) : Math.floor(d) + '–' + Math.ceil(d);
  const pad = c => c.replace(/^CS0?/, '').padStart(2, '0');
  const stage = s.a.stage === s.b.stage ? s.a.stage : s.a.stage + '–' + pad(s.b.stage);
  return { day: dayTxt, stage: s.b.blend ? '' : stage, blend: !!s.b.blend, size: '≈' + fmt(s.size_mm) + ' mm', mark: '', onKey: false };   // V5e: `blend` on a key = the step before it is only a blend of two shapes — no stage is claimed
}

/* disc pieces at a state — the M1 build() with a general cut and the scene's layer map */
function discPieces(part, p, cut) {
  const n = part.segments || 96, te = part.epiblast_thick, g = part.gap, th = part.hypoblast_thick;
  const L = p.length_units, wr = p.width_ratio, pear = p.pear || 0, disc = outline(L, wr, pear, n);
  const ax = cut && cut.on ? (cut.axis === 'x' ? 0 : 1) : -1, c0 = ax === 0 ? cut.at * (L / 2) : ax === 1 ? cut.at * (wr * L / 2) : 0;
  const sl = ax === 0 && cut.slab > 0 ? c0 + cut.slab : null, flipX = q => q.map(([x, y]) => [-x, y]);   // slab: keep only a thin section beyond the cut (section stills, V2)
  const clip = (poly, eps = 0) => { if (ax < 0) return poly; const k = clipGe(poly, ax, c0 - eps); return sl == null ? k : flipX(clipGe(flipX(k), 0, -sl)); };
  const out = [], M = part.layers || {};
  const add = (name, poly, z0, z1, layerKey = name) => { if (M[layerKey] && poly.length >= 3) out.push({ name, layer: M[layerKey], poly: ccw(poly), z0, z1 }); };
  add('hypoblast', clip(disc), -g - th, -g);
  add('epiblast', clip(disc), 0, te);
  const anc = -L / 2 + 0.03 * L;
  const meso = p.meso || 0, endo = p.endo || 0;
  const mg = part.meso_midline_gap || 0, flip = poly => poly.map(([x, y]) => [x, -y]);
  if (meso > 0.02) { const mp = clip(scaleFrom(disc, anc, meso * 0.97), 0.002);
    if (mg > 0) { add('mesoderm', clipGe(mp, 1, mg), -g + 0.035, -0.02); add('meso-r', flip(clipGe(flip(mp), 1, mg)), -g + 0.035, -0.02, 'mesoderm'); }   // no sheet in the midline: the notochord runs there
    else add('mesoderm', mp, -g + 0.035, -0.02); }
  if (endo > 0.02) add('endoderm', clip(scaleFrom(disc, anc, endo * 0.97), 0.004), -g - th - 0.005, -g + 0.005);
  if ((p.tip_frac || 0) > 0.02) {
    const st = part.streak, k = p.streak_scale || 1, x0 = -L / 2 + st.start_frac * L, x1 = -L / 2 + p.tip_frac * L, w = k * st.width / 2;   // streak_scale: still reads on a big disc (V1 note, day 18)
    add('streak', clip([[x0, -w], [x1, -w], [x1, w], [x0, w]], 0.001), te - st.height, te - 0.008);   // a groove sunk into the epiblast…
    const lw = w * 0.55;                                                                                 // …with raised edges [E05.01]
    add('lip-l', clip([[x0, w], [x1, w], [x1, w + lw], [x0, w + lw]], 0.001), te, te + 0.03, 'streak');
    add('lip-r', clip([[x0, -w - lw], [x1, -w - lw], [x1, -w], [x0, -w]], 0.001), te, te + 0.03, 'streak');
    const nd = part.node, circle = [];
    for (let i = 0; i < 32; i++) circle.push([x1 + k * nd.radius * Math.cos(2 * Math.PI * i / 32), k * nd.radius * Math.sin(2 * Math.PI * i / 32)]);
    add('node', clip(circle, 0.001), te, te + nd.height);
  }
  return { pieces: out, L, wr, te, g, th, cutAxis: ax, cutAt: c0, nodeX: (p.tip_frac || 0) > 0.02 ? -L / 2 + p.tip_frac * L : -L / 2 + 0.3 * L };
}

/* ---------- notochord (spec §6): a lofted midline tube along x whose cross-section changes with its phase s(x):
   0 = prenotochordal strand (thin, between epiblast and endoderm) · 1 = notochordal plate (flat, within the endoderm) · 2 = solid rod
   (lifted off the endoderm, under the epiblast) [E05.02]. Cranial end first (book, D-029): plate and rod spread from the prechordal end. ---------- */
const NSEC = 20;
function notoSection(s, D, part) {   // → { pts:[[y,z]…], zc, rz }
  const g = D.g, th = D.th, r = part.radius || 0.06, ph = part.plate_half_width || 0.13;
  const cord = { ry: 0.05, rz: 0.026, zc: -g / 2, n: 2 }, plate = { ry: ph, rz: th / 2 + 0.008, zc: -g - th / 2, n: 5 }, rod = { ry: r, rz: r, zc: -g / 2, n: 2 };   // n: superellipse — the plate is a flat band
  const m = (A, B, t) => ({ ry: lerp(A.ry, B.ry, t), rz: lerp(A.rz, B.rz, t), zc: lerp(A.zc, B.zc, t), n: lerp(A.n, B.n, t) });
  const q = s <= 1 ? m(cord, plate, smooth(s)) : m(plate, rod, smooth(s - 1)), pts = [], f = (v, e) => Math.sign(v) * Math.abs(v) ** e;
  for (let i = 0; i < NSEC; i++) { const a = 2 * Math.PI * i / NSEC; pts.push([q.ry * f(Math.cos(a), 2 / q.n), q.zc + q.rz * f(Math.sin(a), 2 / q.n)]); }
  return { pts, zc: q.zc, rz: q.rz };
}
/* loft rings (one section per x) into a tube with end caps; the cut: x-cut = the first ring sits on the cut (opaque cap), y-cut = ring points
   pressed onto the plane y = c (faces lying on it are cap). Groups: 0 = surface, 1 = cut cap (as prismGeometry). */
function loftGeometry(xs, secs, cut) {
  const pos = [], uv = [], cap = [], capUv = [], n = NSEC;
  const yc = cut && cut.ax === 1 ? cut.c : -Infinity;
  const R = xs.map((x, i) => secs[i].pts.map(([y, z]) => [x, Math.max(y, yc), z]));
  const T = (A, B, a, b, c, ua, ub, uc) => { A.push(...a, ...b, ...c); B.push(...ua, ...ub, ...uc); };
  const onY = (...ps) => ps.every(p => Math.abs(p[1] - yc) < 1e-6);
  for (let i = 0; i < R.length - 1; i++) for (let j = 0; j < n; j++) {
    const a = R[i][j], b = R[i][(j + 1) % n], c = R[i + 1][(j + 1) % n], d = R[i + 1][j], u = k => [a[0] / PW, k / n * 0.5 / PW * 4];
    const A = onY(a, b, c, d) ? cap : pos, B = A === cap ? capUv : uv;
    T(A, B, a, c, b, u(j), [c[0] / PW, (j + 1) / n * 2 / PW], [b[0] / PW, (j + 1) / n * 2 / PW]);
    T(A, B, a, d, c, u(j), [d[0] / PW, j / n * 2 / PW], [c[0] / PW, (j + 1) / n * 2 / PW]);
  }
  const endCap = (ring, flipN, toCap) => { let cy = 0, cz = 0; ring.forEach(p => { cy += p[1]; cz += p[2]; }); cy /= n; cz /= n; const x = ring[0][0], A = toCap ? cap : pos, B = toCap ? capUv : uv;
    for (let j = 0; j < n; j++) { const p = ring[j], q = ring[(j + 1) % n], o = [x, cy, cz];
      if (flipN) T(A, B, o, p, q, [cy / PW, cz / PW], [p[1] / PW, p[2] / PW], [q[1] / PW, q[2] / PW]); else T(A, B, o, q, p, [cy / PW, cz / PW], [q[1] / PW, q[2] / PW], [p[1] / PW, p[2] / PW]); } };
  endCap(R[0], true, !!(cut && cut.ax === 0 && cut.atStart)); endCap(R[R.length - 1], false, false);
  const g = new THREE.BufferGeometry(), nMain = pos.length / 3;
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos.concat(cap), 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv.concat(capUv), 2));
  g.addGroup(0, nMain, 0); if (cap.length) g.addGroup(nMain, cap.length / 3, 1);
  g.computeVertexNormals();
  return g;
}
function notoPieces(part, p, D, cut) {
  const out = [], M = part.layers || {}, L = D.L, noto = clamp01(p.noto || 0), pl = clamp01(p.noto_plate || 0), rd = Math.min(pl, clamp01(p.noto_rod || 0));
  const pc = part.prechordal || { at_frac: 0.86, radius_frac: 0.035 }, a = pc.radius_frac * L, xp = -L / 2 + pc.at_frac * L, xn = D.nodeX, len = xp - a - xn;
  const EPS = 0.006;   // the layer slabs' cut faces sit 0.002–0.004 in front of the cut: the midline pieces' face must sit in front of theirs
  const cx = cut && cut.on && cut.axis === 'x' ? cut.at * (L / 2) - EPS : -Infinity, cyc = cut && cut.on && cut.axis === 'y' ? { ax: 1, c: cut.at * (D.wr * L / 2) - EPS } : null;
  const z = Math.max(0.02, part.zone || 0.12);
  const phase = x => { const c = (xp - a - x) / len; return (pl > 0 ? smooth((pl - c) / z + 0.5) : 0) + (rd > 0 ? smooth((rd - c) / z + 0.5) : 0); };
  if (M.notochord && noto > 0.01 && len > 0) {
    const xt = Math.min(xn + noto * len, cut && cut.on && cut.axis === 'x' && cut.slab > 0 ? cx + EPS + cut.slab : Infinity), x0 = Math.max(xn, cx);
    if (xt - x0 > 0.01) {
      const N = part.rings || 28, xs = []; for (let i = 0; i <= N; i++) xs.push(x0 + (xt - x0) * i / N);
      const ss = xs.map(phase), secs = ss.map(s => notoSection(s, D, part));
      const grow = secs.map(sc => { const n = sc.pts.length; let cy = 0, cz = 0; sc.pts.forEach(([y, z]) => { cy += y; cz += z; }); cy /= n; cz /= n;
        return { pts: sc.pts.map(([y, z]) => { const dy = y - cy, dz = z - cz, d = Math.hypot(dy, dz) || 1; return [y + dy / d * 0.012, z + dz / d * 0.012]; }) }; });
      out.push({ name: 'noto', layer: M.notochord, geo: loftGeometry(xs, secs, cyc ? cyc : cx > xn ? { ax: 0, atStart: true } : null), hull: loftGeometry(xs, grow, cyc ? cyc : null) });   // hull: the accent outline of a ring layer
      // anchors: one per phase region present (spec §7) — on the cut face when the cut falls inside it, else on top of its middle
      for (const [nm, lo, hi] of [['noto-cord', -1, 0.5], ['noto-plate', 0.5, 1.5], ['notochord', 1.5, 3]]) {
        const ix = ss.map((s, i) => s >= lo && s < hi ? i : -1).filter(i => i >= 0); if (ix.length < 2) continue;
        if (cx > xn && ix[0] !== 0) continue;   // with a cross-section, only the stage on the cut face is labelled (G-Sci: no label on a hidden rod)
        const i = cx > xn && ix[0] === 0 ? 0 : ix[Math.floor(ix.length / 2)], sc = secs[i];
        out.push({ name: nm, layer: M.notochord, anchor: [xs[i], 0, sc.zc] });   // the centre of its section: on the cut face, or inside the tube (never on the layer above — G-Art)
      }
    }
  }
  if (M.prechordal && noto > 0.01 && xp + a > cx && !(cut && cut.slab > 0 && xp - a > cx + cut.slab)) {
    const N = 12, xs = [], secs = [], x0 = Math.max(xp - a, cx);
    for (let i = 0; i <= N; i++) { const x = x0 + (xp + a - x0) * i / N, k = Math.sqrt(Math.max(0.04, 1 - ((x - xp) / a) ** 2)), pts = [];
      for (let j = 0; j < NSEC; j++) { const t = 2 * Math.PI * j / NSEC; pts.push([1.3 * a * k * Math.cos(t), -D.g - D.th / 2 + (D.th / 2 + 0.012) * k * Math.sin(t)]); }
      xs.push(x); secs.push({ pts }); }
    out.push({ name: 'prechordal', layer: M.prechordal, geo: loftGeometry(xs, secs, cyc ? cyc : cx > xp - a ? { ax: 0, atStart: true } : null), anchor: [Math.max(xp, x0), 0, -D.g - D.th / 2] });
  }
  return out;
}
/* the delays act inside each key-to-key step: a layer starts spreading after `delay` of the step (scene_math.state) */
function delayed(scene, day, part) {
  const s = keyState(scene, day), p = { ...s.params };
  const ka = s.a.params || {}, kb = s.b.params || {};
  const pa = {}; for (const k of scene.days) { if (k.day > s.a.day) break; Object.assign(pa, k.params || {}); }
  for (const [k, dly] of [['meso', part.meso_delay || 0], ['endo', part.endo_delay || 0]]) {
    if (kb[k] === undefined && ka[k] === undefined) continue;
    const from = pa[k] ?? 0, to = kb[k] ?? from, t = clamp01((s.u - dly) / (1 - dly));
    p[k] = lerp(from, to, t);
  }
  return p;
}

/* ---------- loft (spec §6, V5a — D-125 d): section outlines [[y, z] …] keyed by day, eased point by point; a shape next to `null` shrinks to /
   grows from its centre; extruded along x (straight path) into a slab whose two end faces are cut faces (cap material). ---------- */
const centroid = P => { let y = 0, z = 0; for (const q of P) { y += q[0]; z += q[1]; } return [y / P.length, z / P.length]; };
function loftShapeAt(scene, ol, day) {   // → [[y, z] …] or null (absent)
  const s = keyState(scene, day), K = ol.keys || {};
  const shapeAt = d => { let v; for (const k of scene.days) { if (k.day > d + 1e-9) break; if (Object.prototype.hasOwnProperty.call(K, String(k.day))) v = K[String(k.day)]; } return v || null; };
  if (ol.days && (day < ol.days[0] - 1e-9 || day > ol.days[1] + 1e-9)) return null;   // V5e: present only then
  const w = ol.step && ol.step[String(s.b.day)];   // V5e (spec §6 `step`): this outline changes only in that share of the step
  const A = shapeAt(s.a.day), B = shapeAt(s.b.day), u = w ? smooth((s.lin - w[0]) / (w[1] - w[0])) : s.u;
  if (A && B) return A.map((q, i) => [lerp(q[0], B[i][0], u), lerp(q[1], B[i][1], u)]);
  const P = A || B, k = A ? 1 - u : u; if (!P || k < 0.02) return null;
  const [cy, cz] = centroid(P); return P.map(([y, z]) => [cy + k * (y - cy), cz + k * (z - cz)]);
}
export function loftShapes(scene, part, day) {   // every drawn piece + space at a day: [{id, layer, pts, mirror, draw, anchor}]
  if (part.path && part.path.kind === 'curved') return curvedShapes(scene, part, day);   // V5d: pts are [x, z] in the midline plane
  const out = [];
  for (const ol of part.outlines || []) {
    const pts = loftShapeAt(scene, ol, day); if (!pts) continue;
    out.push({ id: ol.id, layer: ol.layer, pts, draw: ol.draw !== false, mirror: !!ol.mirror, anchor: ol.anchor ?? 'centroid', clear: ol.cap === 'clear', open: ol.cap === 'open', surround: !!ol.surround, fuse: !!ol.fuse, rim: ol.rim_mm > 0 ? ol.rim_mm / scene.units.mm_per_unit : 0, rise: ol.rise_mm > 0 ? ol.rise_mm / scene.units.mm_per_unit : 0 });
  }
  return out;
}
export function loftAnchor(pts, a) {   // spec §6: centroid, or midway between vertex ⌊a·(n−1)⌋ and its opposite (the middle of a there-and-back band)
  if (a === 'centroid' || typeof a !== 'number') return centroid(pts);
  const n = pts.length, i = Math.floor(Math.max(0, Math.min(1, a)) * (n - 1)), j = n - 1 - i;
  return [(pts[i][0] + pts[j][0]) / 2, (pts[i][1] + pts[j][1]) / 2];
}
function loftSlab(pts, x0, x1, seam) {   // seam (V5e `fuse`): no side wall along the midline — it would poke through the other half as a dark line
    // pts [[y, z] …] (any winding) → slab from x0 to x1; groups: 0 = sides, 1 = the two cut faces
  let a = 0; for (let i = 0; i < pts.length; i++) { const p = pts[i], q = pts[(i + 1) % pts.length]; a += p[0] * q[1] - q[0] * p[1]; }
  const P = a > 0 ? pts : pts.slice().reverse(), n = P.length;
  const tri = THREE.ShapeUtils.triangulateShape(P.map(([y, z]) => new THREE.Vector2(y, z)), []);
  const pos = [], uv = [], cap = [], capUv = [];
  const V3 = (A, B, x, y, z, u, v) => { A.push(x, y, z); B.push(u / PW, v / PW); };
  for (const [i, j, k] of tri) {
    for (const m of [i, j, k]) V3(cap, capUv, x1, P[m][0], P[m][1], P[m][0], P[m][1]);   // +x face (ccw in y-z → normal +x)
    for (const m of [i, k, j]) V3(cap, capUv, x0, P[m][0], P[m][1], P[m][0], P[m][1]);   // −x face
  }
  let run = 0;
  for (let i = 0; i < n; i++) { const p = P[i], q = P[(i + 1) % n], L = Math.hypot(q[0] - p[0], q[1] - p[1]);
    if (seam && Math.abs(p[0]) < seam && Math.abs(q[0]) < seam) { run += L; continue; }
    V3(pos, uv, x0, p[0], p[1], run, x0); V3(pos, uv, x0, q[0], q[1], run + L, x0); V3(pos, uv, x1, q[0], q[1], run + L, x1);
    V3(pos, uv, x0, p[0], p[1], run, x0); V3(pos, uv, x1, q[0], q[1], run + L, x1); V3(pos, uv, x1, p[0], p[1], run, x1); run += L; }
  const g = new THREE.BufferGeometry(), nMain = pos.length / 3;
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos.concat(cap), 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv.concat(capUv), 2));
  g.addGroup(0, nMain, 0); g.addGroup(nMain, cap.length / 3, 1);
  g.computeVertexNormals();
  return g;
}

/* ---------- curved loft (spec §6 `loft` › curved path, V5d — D-125 d): the body's midline slice. Body frame: s = place along the midline (+ cranial, 0 = mid-back),
   h = height off it (+ dorsal). Each bend turns the path by an eased angle between two places; whatever sits on a stretch rides with it.
   MIRROR: tools/scene-check/curved.py — same names, same formulas, same table size; change both together (91-tests.js compares numbers). ---------- */
export const PATH_N = 240;   // EDIT with NSTEP in curved.py
const ss01 = t => { t = clamp01(t); return t * t * (3 - 2 * t); };
export function pathAt(path, p) {   // → s ⇒ [x, z, phi] for eased params p
  const num = v => typeof v === 'string' ? p[v] : v, B = path.bends.map(b => { const f = num(b.from), t = num(b.to); return [p[b.deg] * Math.PI / 180, f, t, ss01((0 - f) / (t - f))]; });
  const phi = s => { let q = 0; for (const [d, f, t, z] of B) q -= d * (ss01((s - f) / (t - f)) - z); return q; };
  const a = p.s_tail, b = p.s_head, ox = p.off_x || 0, oz = p.off_z || 0;
  const side = end => { const ds = end / PATH_N, T = [[0, 0]]; let x = 0, z = 0; for (let i = 0; i < PATH_N; i++) { const f = phi((i + 0.5) * ds); x += Math.cos(f) * ds; z += Math.sin(f) * ds; T.push([x, z]); } return [ds, T]; };
  const TT = side(a), HH = side(b);
  return s => { const [ds, T] = s < 0 ? TT : HH, k = s / ds, i = Math.min(PATH_N - 1, Math.floor(k)), u = k - i, q = T[i], r = T[i + 1];   // past the end: straight on
    return [q[0] + (r[0] - q[0]) * u + ox, q[1] + (r[1] - q[1]) * u + oz, phi(Math.max(a, Math.min(b, s)))]; };
}
function bandOutline(C) {   // a band's centre line [[x, z, half-thickness] …] → its closed outline (one side there, the other back)
  const n = C.length, L = [], Q = [];
  C.forEach(([x, z, t], i) => { const a = C[Math.max(0, i - 1)], b = C[Math.min(n - 1, i + 1)], dx = b[0] - a[0], dz = b[1] - a[1], d = Math.hypot(dx, dz) || 1;
    L.push([x - dz / d * t, z + dx / d * t]); Q.push([x + dz / d * t, z - dx / d * t]); });
  return L.concat(Q.reverse());
}
export function curvedShapes(scene, part, day) {
  const s = keyState(scene, day), u = s.u, path = part.path, out = [], pa = {}; for (const k of scene.days) { if (k.day > s.a.day) break; Object.assign(pa, k.params || {}); }
  const pb = { ...pa, ...(s.b.params || {}) }, p = s.params, F = pathAt(path, p); let ends = null;
  const loc = (f, x, z) => { const dx = x - f[0], dz = z - f[1], c = Math.cos(f[2]), n = Math.sin(f[2]); return [dx * c + dz * n, -dx * n + dz * c]; };
  (part.outlines || []).forEach((ol, idx) => {
    if (ol.days && (day < ol.days[0] - 1e-9 || day > ol.days[1] + 1e-9)) return;
    const K = ol.keys || {}, raw = d => { let v = null; for (const k of scene.days) { if (k.day > d + 1e-9) break; if (Object.prototype.hasOwnProperty.call(K, String(k.day))) v = K[String(k.day)]; } return v; };
    let A = raw(s.a.day), B = raw(s.b.day), k = 1; if (!A && !B) return;
    if (!A || !B) { k = A ? 1 - u : u; if (k < 0.02) return; A = B = A || B; }
    let pts;
    if (ol.space) {   // a world shape; `ride` = how far each point is fixed to the tail / head end of the body
      if (!ends) { const fa = pathAt(path, pa), fb = pathAt(path, pb); ends = { tail: [fa(pa.s_tail), fb(pb.s_tail), F(p.s_tail)], head: [fa(pa.s_head), fb(pb.s_head), F(p.s_head)] }; }
      pts = A.map((q, i) => { const r = B[i], x = lerp(q[0], r[0], u), z = lerp(q[1], r[1], u); let dx = 0, dz = 0;
        for (const e of ['tail', 'head']) { const w = ol.ride && ol.ride[e] ? ol.ride[e][i] : 0; if (!(w > 0)) continue;
          const [Fa, Fb, Fn] = ends[e]; if (ol.ride.turn === false) { dx += w * (Fn[0] - lerp(Fa[0], Fb[0], u)); dz += w * (Fn[1] - lerp(Fa[1], Fb[1], u)); continue; }   // it goes along with the end but does not turn with it
          const la = loc(Fa, q[0], q[1]), lb = loc(Fb, r[0], r[1]), a = lerp(la[0], lb[0], u), b = lerp(la[1], lb[1], u), c = Math.cos(Fn[2]), n = Math.sin(Fn[2]);
          dx += w * (Fn[0] + a * c - b * n - x); dz += w * (Fn[1] + a * n + b * c - z); }
        return [x + dx, z + dz, ol.band ? lerp(q[2], r[2], u) : 0]; });
    } else pts = A.map((q, i) => { const r = B[i], [x, z, f] = F(lerp(q[0], r[0], u)), h = lerp(q[1], r[1], u); return [x - h * Math.sin(f), z + h * Math.cos(f), ol.band ? lerp(q[2], r[2], u) : 0]; });
    pts = ol.band ? bandOutline(pts) : pts.map(q => [q[0], q[1]]);
    if (k < 1) { const [cx, cz] = centroid(pts); pts = pts.map(q => [cx + k * (q[0] - cx), cz + k * (q[1] - cz)]); }
    out.push({ id: ol.id, layer: ol.layer, pts, draw: ol.draw !== false, mirror: false, anchor: ol.anchor ?? 'centroid', clear: false, open: false, surround: false, order: idx });
  });
  return out;
}
function curvedEdges(pts, h) {   // the slice's own edge lines: the outline on both faces + a line across at every corner over 35°
  const out = [], n = pts.length;
  for (let i = 0; i < n; i++) { const a = pts[(i + n - 1) % n], p = pts[i], b = pts[(i + 1) % n];
    for (const y of [-h, h]) out.push(p[0], y, p[1], b[0], y, b[1]);
    const ux = p[0] - a[0], uz = p[1] - a[1], wx = b[0] - p[0], wz = b[1] - p[1], l = Math.hypot(ux, uz) * Math.hypot(wx, wz);
    if (l && (ux * wx + uz * wz) / l < 0.819) out.push(p[0], -h, p[1], p[0], h, p[1]); }
  return new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(out, 3));
}

const SEAM = 0.01;   // units each fused half reaches over the midline, so no hairline gap shows between them
function noSeam(geo) {   // V5e (`fuse`): the edge lines of a mirrored half without those lying on the midline — two halves that have met read as one piece
  const e = new THREE.EdgesGeometry(geo, 35), a = e.attributes.position, out = [];
  for (let i = 0; i < a.count; i += 2) { if (Math.abs(a.getY(i)) < SEAM * 1.5 && Math.abs(a.getY(i + 1)) < SEAM * 1.5) continue; for (const j of [i, i + 1]) out.push(a.getX(j), a.getY(j), a.getZ(j)); }
  e.dispose(); return new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(out, 3));
}

/* ---------- form (spec §6, V5e): a whole body from tapered tubes. Points [front, left, up, a, b] in BODY LENGTHS (1 = the day's stamp size), eased point by point
   and multiplied by the eased size, so the body always measures what the stamp says. a = half-thickness in the tube's bending plane, b = across it (along `across`).
   Round caps add min(a, b) at each end. MIRROR: tools/scene-check/form.py — same formulas; change both together (91-tests.js compares numbers). ---------- */
const FORM_SUB = 4, FORM_SEG = 20, FORM_CAP = [0.08, 0.35, 0.65, 0.88], FORM_FINE = { sub: 8, seg: 32, cap: [0.08, 0.24, 0.4, 0.55, 0.69, 0.81, 0.9, 0.97] };   // EDIT with form.py: steps per span, points round a ring, cap rings (share of the end radius kept, tip → tube)
export function formTubes(scene, part, day) {   // → [{id, layer, pts, mirror, across, anchor, size}] in units
  const s = keyState(scene, day), u = s.u, k0 = s.size_mm / scene.units.mm_per_unit, out = [];
  for (const tb of part.tubes || []) {
    const K = tb.keys || {}, raw = d => { let v = null; for (const k of scene.days) { if (k.day > d + 1e-9) break; if (Object.prototype.hasOwnProperty.call(K, String(k.day))) v = K[String(k.day)]; } return v; };
    let A = raw(s.a.day), B = raw(s.b.day), k = 1; if (!A && !B) continue;
    if (!A || !B) { k = A ? 1 - u : u; if (k < 0.02) continue; A = B = A || B; }
    let P = A.map((q, i) => q.map((v, j) => lerp(v, B[i][j], u)));
    if (k < 1) { const c = [0, 1, 2].map(j => P.reduce((n, q) => n + q[j], 0) / P.length); P = P.map(q => [...[0, 1, 2].map(j => c[j] + k * (q[j] - c[j])), q[3] * k, q[4] * k]); }
    out.push({ id: tb.id, layer: tb.layer, mirror: !!tb.mirror, across: tb.across || 'y', anchor: tb.anchor ?? 0.5, size: !!tb.size, fine: !!tb.fine, pts: P.map(q => q.map(v => v * k0)) });
  }
  return out;
}
export function tubeRings(P, across, fine) {   // fine: big smooth pieces (head, trunk) get more steps
  const SUB = fine ? FORM_FINE.sub : FORM_SUB, CAP = fine ? FORM_FINE.cap : FORM_CAP;   // the tube's rings: [{c, n, w, a, b}] — centre, in-plane normal, across direction, half-axes
  const sub = (a, b) => a.map((v, i) => v - b[i]), dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], unit = a => { const l = Math.hypot(...a) || 1; return a.map(v => v / l); }, cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const C = [], n = P.length, at = i => P[Math.max(0, Math.min(n - 1, i))];
  for (let i = 0; i < n - 1; i++) for (let j = 0; j < SUB; j++) { const t = j / SUB, p0 = at(i - 1), p1 = at(i), p2 = at(i + 1), p3 = at(i + 2);
    C.push([0, 1, 2, 3, 4].map(d => { const v = 0.5 * (2 * p1[d] + (p2[d] - p0[d]) * t + (2 * p0[d] - 5 * p1[d] + 4 * p2[d] - p3[d]) * t * t + (3 * p1[d] - p0[d] - 3 * p2[d] + p3[d]) * t ** 3); return d < 3 ? v : Math.max(v, Math.min(p1[d], p2[d]) * 0.8); })); }
  C.push(P[n - 1].slice()); const ref = { x: [1, 0, 0], y: [0, 1, 0], z: [0, 0, 1] }[across];
  const R = C.map((q, i) => { const T = unit(sub(C[Math.min(C.length - 1, i + 1)].slice(0, 3), C[Math.max(0, i - 1)].slice(0, 3))), d = dot(ref, T), w = unit(ref.map((v, j) => v - d * T[j])); return { c: q.slice(0, 3), T, w, n: cross(w, T), a: q[3], b: q[4] }; });
  const cap = (r, sg) => CAP.map(k => ({ ...r, c: r.c.map((v, j) => v + sg * r.T[j] * Math.min(r.a, r.b) * Math.sqrt(1 - k * k)), a: r.a * k, b: r.b * k }));
  return [...cap(R[0], -1), ...R, ...cap(R[R.length - 1], 1).reverse()];
}
function tubeGeo(P, across, flip, fine) {   // closed, smooth; pattern runs round and along
  const R = tubeRings(P, across, fine), m = fine ? FORM_FINE.seg : FORM_SEG, pos = [], uv = [], idx = []; let run = 0;
  R.forEach((r, i) => { if (i) run += Math.hypot(...r.c.map((v, j) => v - R[i - 1].c[j]));
    for (let j = 0; j <= m; j++) { const f = j / m * 2 * Math.PI, ca = Math.cos(f) * r.a, sb = Math.sin(f) * r.b, q = [0, 1, 2].map(d => r.c[d] + r.n[d] * ca + r.w[d] * sb); pos.push(q[0], flip ? -q[1] : q[1], q[2]); uv.push(f * (r.a + r.b) / 2 / PW, run / PW); } });
  for (let i = 0; i < R.length - 1; i++) for (let j = 0; j < m; j++) { const A = i * (m + 1) + j, B = A + 1, C = A + m + 1, D = C + 1; idx.push(A, B, C, B, D, C); }
  for (const [i, s] of [[0, 1], [R.length - 1, -1]]) { const b = i * (m + 1), c = pos.length / 3, q = R[i].c; pos.push(q[0], flip ? -q[1] : q[1], q[2]); uv.push(0, 0); for (let j = 0; j < m; j++) idx.push(...(s > 0 ? [c, b + j + 1, b + j] : [c, b + j, b + j + 1])); }
  if (flip) for (let i = 0; i < idx.length; i += 3) { const v = idx[i + 1]; idx[i + 1] = idx[i + 2]; idx[i + 2] = v; }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals();
  const N = g.attributes.normal; for (let i = 0; i < R.length; i++) { const a = i * (m + 1), b = a + m, v = [N.getX(a) + N.getX(b), N.getY(a) + N.getY(b), N.getZ(a) + N.getZ(b)], l = Math.hypot(...v) || 1; for (const k of [a, b]) N.setXYZ(k, v[0] / l, v[1] / l, v[2] / l); }   // no shading seam where the ring closes
  return g;
}

/* ---------- sac (spec §6, V5b): loft-format outlines in the cut plane [x, z]; `revolve` (default) turns a profile (x ≥ 0) about z through
   sweep_deg from +x toward +y — a shell cut open on y = 0 whose two cut faces show the section; `slab` extrudes a piece across the plane
   (y = −h…h, h = depth × half its own z extent, so it scales as it grows). ---------- */
export function sacShapes(scene, part, day) {   // [{id, layer, pts, draw, anchor, solid, h}]
  return loftShapes(scene, part, day).map(pc => { const ol = part.outlines.find(o => o.id === pc.id), solid = ol.solid === 'slab' ? 'slab' : 'revolve';
    let lo = Infinity, hi = -Infinity; for (const q of pc.pts) { lo = Math.min(lo, q[1]); hi = Math.max(hi, q[1]); }
    return { ...pc, solid, h: solid === 'slab' ? (ol.depth ?? 0.6) * (hi - lo) / 2 : 0 }; });
}
function revolveGeo(pts, sweepDeg, segs) {   // indexed (smooth shells); group 0 = surface, 1 = the two cut faces (sweep < 360)
  let a = 0; for (let i = 0; i < pts.length; i++) { const p = pts[i], q = pts[(i + 1) % pts.length]; a += p[0] * q[1] - q[0] * p[1]; }
  const P = a > 0 ? pts : pts.slice().reverse(), n = P.length, sw = THREE.MathUtils.degToRad(Math.min(360, sweepDeg)), full = sweepDeg >= 360;
  const pos = [], uv = [], idx = [], run = [0];
  for (let i = 1; i <= n; i++) run.push(run[i - 1] + Math.hypot(P[i % n][0] - P[i - 1][0], P[i % n][1] - P[i - 1][1]));
  for (let j = 0; j <= segs; j++) { const f = j / segs * sw, c = Math.cos(f), s = Math.sin(f);
    for (let i = 0; i <= n; i++) { const p = P[i % n]; pos.push(p[0] * c, p[0] * s, p[1]); uv.push(run[i] / PW, p[0] * f / PW); } }
  for (let j = 0; j < segs; j++) for (let i = 0; i < n; i++) { const A = j * (n + 1) + i, B = A + 1, C = A + n + 1, D = C + 1; idx.push(A, B, C, B, D, C); }
  const nMain = idx.length;
  if (!full) { const tri = THREE.ShapeUtils.triangulateShape(P.map(([x, z]) => new THREE.Vector2(x, z)), []);
    for (const f of [0, sw]) { const base = pos.length / 3, c = Math.cos(f), s = Math.sin(f);
      for (const p of P) { pos.push(p[0] * c, p[0] * s, p[1]); uv.push(p[0] / PW, p[1] / PW); }
      for (const [i, j, k] of tri) idx.push(base + i, base + j, base + k); } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx);
  g.addGroup(0, nMain, 0); if (idx.length > nMain) g.addGroup(nMain, idx.length - nMain, 1);
  g.computeVertexNormals();
  return g;
}
function revolveEdges(pts, sweepDeg, segs) {   // V5b part 2: a revolve's edge lines straight from its profile (EdgesGeometry took most of a day step on these shells): the cut outlines + a ring at every corner over 35°; no line along the axis, where the two cut faces only meet
  const out = [], n = pts.length, full = sweepDeg >= 360, sw = THREE.MathUtils.degToRad(Math.min(360, sweepDeg)), on = p => Math.abs(p[0]) < 1e-4, seg = (p, f, q, g) => out.push(p[0] * Math.cos(f), p[0] * Math.sin(f), p[1], q[0] * Math.cos(g), q[0] * Math.sin(g), q[1]);
  if (!full) for (const f of [0, sw]) for (let i = 0; i < n; i++) { const p = pts[i], q = pts[(i + 1) % n]; if (!(on(p) && on(q))) seg(p, f, q, f); }
  for (let i = 0; i < n; i++) { const a = pts[(i + n - 1) % n], p = pts[i], b = pts[(i + 1) % n]; if (on(p)) continue;
    const u = [p[0] - a[0], p[1] - a[1]], w = [b[0] - p[0], b[1] - p[1]], l = Math.hypot(...u) * Math.hypot(...w); if (!l || (u[0] * w[0] + u[1] * w[1]) / l > Math.cos(THREE.MathUtils.degToRad(35))) continue;
    for (let j = 0; j < segs; j++) seg(p, j / segs * sw, p, (j + 1) / segs * sw); }
  return new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(out, 3));
}
function sacSlabGeo(pts, h) {   // the loft slab turned so the section lies in the x–z plane and the thickness runs along y
  const g = loftSlab(pts, -h, h), a = g.attributes.position;
  for (let i = 0; i < a.count; i++) { const x = a.getX(i); a.setX(i, a.getY(i)); a.setY(i, x); }
  a.needsUpdate = true; g.computeVertexNormals(); return g;
}
/* ---------- villi (spec §6, V5b): tufts rooted at `roots` sites evenly spaced by length along a stretch (from…to of the point list) of an earlier sac/loft outline,
   growing to `side` (1 = left of the point order); repeated around a revolved outline (or across a slab / loft); density thins by a fixed hash. ---------- */
const hash = (i, k) => { const v = Math.sin(i * 12.9898 + k * 78.233) * 43758.5453; return v - Math.floor(v); };
export function villiRoots(pts, v) {   // → [{p:[a, b], n:[na, nb], i}] in the outline's own 2D frame, before density
  const n = pts.length, i0 = Math.floor(Math.max(0, Math.min(1, v.from)) * (n - 1)), i1 = Math.ceil(Math.max(0, Math.min(1, v.to)) * (n - 1)), out = [];
  let tot = 0; for (let i = i0; i < i1; i++) tot += Math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]);
  const N = Math.max(2, Math.min(200, v.roots || 12)), step = tot / N; if (!(step > 0)) return out;
  let acc = step / 2, k = 0;
  for (let i = i0; i < i1; i++) { const p = pts[i], q = pts[i + 1], L = Math.hypot(q[0] - p[0], q[1] - p[1]); if (L < 1e-9) continue;
    const t = [(q[0] - p[0]) / L, (q[1] - p[1]) / L], nn = v.side < 0 ? [t[1], -t[0]] : [-t[1], t[0]];
    while (acc <= L && k < N) { const f = acc / L; out.push({ p: [p[0] + f * (q[0] - p[0]), p[1] + f * (q[1] - p[1])], n: nn, i: k++ }); acc += step; }
    acc -= L; }
  return out;
}
let TUFT = null;
function tuftGeo() {   // one tuft along +y, length 1: a stem, two side branches, a twig on each (≈ 60 triangles)
  if (TUFT) return TUFT;
  const parts = [[[0, 0], [0, 0.6], 0.075, 0.055], [[0, 0.32], [-0.3, 0.78], 0.05, 0.03], [[0, 0.5], [0.28, 0.92], 0.05, 0.03], [[0, 0.6], [0.04, 1], 0.05, 0.03],
    [[-0.3, 0.78], [-0.36, 0.98], 0.03, 0.02], [[0.28, 0.92], [0.4, 1.02], 0.03, 0.02]];
  const pos = [], nor = [], uv = [], up = new THREE.Vector3(0, 1, 0);
  for (const [[x0, y0], [x1, y1], r0, r1] of parts) { const L = Math.hypot(x1 - x0, y1 - y0), c = new THREE.CylinderGeometry(r1, r0, L, 5, 1, true).toNonIndexed();
    const m = new THREE.Matrix4().compose(new THREE.Vector3((x0 + x1) / 2, (y0 + y1) / 2, 0), new THREE.Quaternion().setFromUnitVectors(up, new THREE.Vector3(x1 - x0, y1 - y0, 0).normalize()), new THREE.Vector3(1, 1, 1));
    c.applyMatrix4(m); pos.push(...c.attributes.position.array); nor.push(...c.attributes.normal.array); uv.push(...c.attributes.uv.array); c.dispose(); }
  TUFT = new THREE.BufferGeometry(); TUFT.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); TUFT.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); TUFT.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  return TUFT;
}

let TREE = null;
function treeGeo() {   // V5b part 2: a villous tree along +y, length 1 — stem, 4 branches spread round it, 2 twigs on each + a tip (≈ 150 triangles)
  if (TREE) return TREE;
  const pos = [], nor = [], uv = [], up = new THREE.Vector3(0, 1, 0);
  const seg = (a, b, r0, r1, n) => { const d = b.clone().sub(a), L = d.length(), c = new THREE.CylinderGeometry(r1, r0, L, n, 1, true).toNonIndexed();
    c.applyMatrix4(new THREE.Matrix4().compose(a.clone().add(b).multiplyScalar(0.5), new THREE.Quaternion().setFromUnitVectors(up, d.normalize()), new THREE.Vector3(1, 1, 1)));
    pos.push(...c.attributes.position.array); nor.push(...c.attributes.normal.array); uv.push(...c.attributes.uv.array); c.dispose(); };
  const at = (r, f, y) => new THREE.Vector3(r * Math.cos(f), y, r * Math.sin(f));
  seg(at(0, 0, 0), at(0, 0, 0.55), 0.06, 0.045, 6); seg(at(0, 0, 0.55), at(0.02, 1, 1), 0.045, 0.025, 5);
  for (let i = 0; i < 4; i++) { const f = i * 2.4, y0 = 0.22 + 0.15 * i, a = at(0.02, f, y0), b = at(0.17, f, y0 + 0.17);   // EDIT: branch spread + rise
    seg(a, b, 0.036, 0.028, 5); seg(b, at(0.27, f + 0.35, y0 + 0.23), 0.028, 0.02, 4); seg(b, at(0.2, f - 0.4, y0 + 0.34), 0.028, 0.02, 4); }
  TREE = new THREE.BufferGeometry(); TREE.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); TREE.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); TREE.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  return TREE;
}

/* ---------- neural + somites (spec §6, V5c): the back from above. `neural` rolls the neural plate into the tube: every cross-section is a band of fixed
   width (the plate's) whose total bend runs from `fold` (open) to a full circle (closed), so the same tissue is plate, valley and tube. Where it is closed
   is set by the fusion fronts: the neck site (both ways) and the second site at the front end (backwards only), each held back until its pair count.
   `somites` lays the pairs beside it, always `gap` clear of the widest point of the tube. One state for both: neuroState(). ---------- */
export function pairCount(scene, day) {   // eased between keys; 0 until `start_day` (the first pair never shows early)
  const s = keyState(scene, day), M = scene.parts.find(p => p.kind === 'somites'), n = s.params.pairs || 0, t = M && M.start_day;
  if (!(t > s.a.day && t < s.b.day)) return n;
  const pa = keyState(scene, s.a.day).params.pairs || 0, pb = keyState(scene, s.b.day).params.pairs || 0;
  return lerp(pa, pb, smooth((s.day - t) / (s.b.day - t)));
}
export function neuroState(scene, day) {
  const N = scene.parts.find(p => p.kind === 'neural') || {}, M = scene.parts.find(p => p.kind === 'somites') || {}, ks = keyState(scene, day), p = ks.params, L = p.length_units, pairs = pairCount(scene, day);
  const cd = N.crest_start_day; if (cd > ks.a.day && cd < ks.b.day) p.crest = lerp(keyState(scene, ks.a.day).params.crest ?? 0, keyState(scene, ks.b.day).params.crest ?? 0, smooth((day - cd) / (ks.b.day - cd)));   // no crest cell before this day inside its step
  const pairX = i => (p.som_first - 0.5) * L - (i - 1) * p.som_pitch, sOf = x => x / L + 0.5;
  const n1 = N.site_min_pairs ?? 5, n2 = N.second_min_pairs ?? 14, site = sOf(pairX(N.site_pair || 5)), g1 = smooth((pairs - n1) / 1.5), g2 = smooth(pairs - n2), J = [];
  const near = [[site, smooth((pairs - n1 + 1.5) / 1.5)], [1, p.front_second < 1 ? smooth((pairs - n2 + 1.5) / 1.5) : 0]];   // just before a site joins, the folds there lean together (never touching), so nothing jumps
  if (g1 > 0) J.push([lerp(site, p.front_tail, g1), lerp(site, p.front_head, g1)]);
  if (g2 > 0 && p.front_second < 1) J.push([lerp(1, p.front_second, g2), 1.01]);
  if (J.length === 2 && J[0][1] >= J[1][0] - 1e-6) J.splice(0, 2, [Math.min(J[0][0], J[1][0]), 1.01]);   // the two fronts have met: the head neuropore is shut
  let gap = null; if (p.gap_len > 0) { gap = [p.gap_at - p.gap_len / 2, p.gap_at + p.gap_len / 2];   // one stretch left open inside the closed tube (0 = none)
    const K = J.splice(0); for (const [a, b] of K) { if (b <= gap[0] || a >= gap[1]) J.push([a, b]); else { if (a < gap[0]) J.push([a, gap[0]]); if (b > gap[1]) J.push([gap[1], b]); } } }
  const ends = [p.plate_tail || 0, N.head_end ?? 0.985];
  const closed = s => J.some(([a, b]) => s >= a - 1e-9 && s <= b + 1e-9);
  /* how far shut the folds are at s (1 = joined): they part over `zone` ahead of a front; an opening between two fronts is a lens, no wider than its length allows */
  const close = s => { if (closed(s)) return 1; let c = 1 - smooth(dist(s) / (N.zone || 3)); for (const [x, q] of near) if (!J.some(j => x >= j[0] && x <= j[1]) && !(gap && x >= gap[0] && x <= gap[1])) c = Math.max(c, 0.92 * q * (1 - smooth(Math.abs(s - x) * L / (N.zone || 3))));
    const l = J.filter(j => j[1] < s).sort((a, b) => b[1] - a[1])[0], r = J.filter(j => j[0] > s).sort((a, b) => a[0] - b[0])[0]; if (!l || !r) return c;
    const w = r[0] - l[1], lens = 1 - Math.min(1, w * L / (2 * (N.zone || 3))) * Math.sin(Math.PI * (s - l[1]) / w); return r[1] > 1 && !(gap && l[1] <= gap[0] + 1e-9 && r[0] <= gap[1] + 1e-9) ? lerp(c, lens, g2) : lens; };
  const dist = s => closed(s) ? 0 : J.reduce((m, [a, b]) => Math.min(m, Math.abs(s - a) * L, Math.abs(s - b) * L), Infinity);   // units to the nearest front
  return { p, L, pairs, pairX, sOf, J, gap, ends, site, closed, dist, close, N, M };
}
const NH = 10;   // points per half of the neural band — EDIT
export function neuralSection(st, s) {   // one cross-section at share s of the body: {pts closed band, ext widest |y|, top, edge [y, z] of the left margin, c closed 0–1, zone …}
  const { p, L, N } = st, [e0, e1] = st.ends; if (s < e0 - 1e-6 || s > e1 + 1e-6) return null;
  const d = Math.max(0, Math.min(s - e0, e1 - s)) * L, er = N.end_units || 2, k = 1 - Math.min(1, d / er), tap = Math.max(0.18, Math.sqrt(1 - k * k));
  const bump = (c, w) => Math.exp(-(((s - c) / w) ** 2)), sw = p.swell || 0;
  const w = p.plate_w * tap * lerp(1, p.head_w, smooth((s - 0.6) / 0.28)) * (1 + sw * (0.34 * bump(0.95, 0.035) + 0.16 * bump(0.855, 0.03) + 0.06 * bump(0.77, 0.035) - 0.2 * bump(0.9, 0.016) - 0.18 * bump(0.812, 0.016)));   // EDIT: the three brain swellings
  const c = st.close(s), f = p.fold + (1 - p.fold) * c, phi = 2 * Math.PI * f, h = (N.hinge ?? 0.5) * (1 - c), t = Math.min(N.thick || 0.4, 0.27 * w), half = w / 2;
  const F = u => (1 - h) * u + h * (1 - Math.exp(-u / 0.14)) / (1 - Math.exp(-1 / 0.14)), C = [[0, 0, 0]]; let y = 0, z = 0;
  for (let i = 1; i <= NH; i++) { for (let q = 0; q < 4; q++) { const a = phi / 2 * F((i - 1 + (q + 0.5) / 4) / NH); y += Math.cos(a) * half / NH / 4; z += Math.sin(a) * half / NH / 4; } C.push([Math.max(0, y), z, phi / 2 * F(i / NH)]); }
  const out = C.map(([a, b, th]) => [Math.max(0, a + Math.sin(th) * t / 2), b - Math.cos(th) * t / 2]), inn = C.map(([a, b, th]) => [Math.max(0, a - Math.sin(th) * t / 2), b + Math.cos(th) * t / 2]), m = ([a, b]) => [-a, b];
  const pts = [...out.slice(1).reverse().map(m), ...out, ...inn.slice().reverse(), ...inn.slice(1).map(m)];
  return { pts, out, ext: Math.max(...out.map(q => q[0])), top: Math.max(...out.map(q => q[1]), ...inn.map(q => q[1])), edge: [C[NH][0], C[NH][1]], c, f, t, w, floor: inn[0][1], mid: [C[NH >> 1][0], C[NH >> 1][1]] };
}
/* the paraxial mesoderm beside the neural band at share s: centre + half-sizes (left side) */
export function paraxialAt(st, s, hs = 0) {   // hs: half the piece's own length (share) — it clears the widest tube along all of it
  const sec = neuralSection(st, Math.max(st.ends[0], Math.min(st.ends[1], s))), size = st.p.som_size || 1, ry = 0.5 * size, rz = 0.42 * size, f = smooth((sec.f - 0.12) / 0.12), up = smooth((sec.f - 0.24) / 0.12);
  const wide = hs ? Math.max(...[-1, -0.5, 0.5, 1].map(q => (neuralSection(st, Math.max(st.ends[0], Math.min(st.ends[1], s + q * hs))) || sec).ext), sec.ext) : sec.ext;
  return { y: lerp(0.62, wide + (st.M.gap || 0.5), f) + ry, z: lerp(-0.3 - rz, Math.max(rz * 0.6, sec.top * 0.42), up), ry, rz, sec };
}
const NSO = 20, DM = 0.77;   // points per block section; the direction (rad, from + y toward + z) its dermomyotome faces
/* one somite (left side): its section and what has become of it. age = pairs formed after it: a new block hollows out (a ring of cells round a small space), the
   space closes, then the lower inner wall loosens and the cells leave (`split`), and the rest stays as a curved plate above */
export function somiteAt(st, i) {
  const grow = clamp01(st.pairs - i + 1), age = st.pairs - i, x = st.pairX(i), hx = 0.4 * st.p.som_pitch * (0.35 + 0.65 * grow), q = paraxialAt(st, st.sOf(x), hx / st.L), S = st.M.split || [6, 24];
  const split = smooth((age - S[0]) / (S[1] - S[0])), space = smooth((age - 0.4) / 1.1) * (1 - smooth((age - 3) / 2.5)), pts = [], f = (v, e) => Math.sign(v) * Math.abs(v) ** e;
  for (let j = 0; j < NSO; j++) { const a = 2 * Math.PI * j / NSO, u = [f(Math.cos(a), 0.8), f(Math.sin(a), 0.8)];
      const b = ((a - DM + 3 * Math.PI) % (2 * Math.PI)) - Math.PI, o = Math.abs(b) <= Math.PI / 2, h = DM + Math.sign(b || 1) * 1.75 * (o ? Math.abs(b) / (Math.PI / 2) : 2 - Math.abs(b) / (Math.PI / 2)), R = o ? 1.02 : 0.62;   // the curved plate left above: an arc round the block's upper outer side (EDIT: 1.75 rad each way, inner radius 0.62)
      pts.push([q.y + q.ry * lerp(u[0], R * Math.cos(h), split), q.z + q.rz * lerp(u[1], R * Math.sin(h), split)]); }
  return { i, x, hx, grow, age, split, space: grow >= 1 ? space : 0, pts, ...q };
}
/* surface ectoderm (left half): from the band's margin — or, over the closed tube, from the midline — out over the somites to the cut edge of the sheet */
export function surfaceSection(st, s) {
  const sec = s >= st.ends[0] && s <= st.ends[1] ? neuralSection(st, s) : null, g = st.N.skin_gap || 0.55, q = paraxialAt(st, s), c = sec ? sec.c : 0, ext = sec ? sec.ext : 0, top = sec ? sec.top : 0;
  const body = smooth((st.p.som_first + 0.42 * st.p.som_pitch / st.L + 0.05 - s) / 0.05) * smooth(s / 0.032), W = Math.max((st.p.sheet_w || 4) * Math.sqrt(Math.max(0, 1 - Math.abs(2 * s - 1) ** 3.2)), lerp(ext + 0.4, q.y + q.ry + 0.5, body));   // body: 1 all along the paraxial mesoderm, so the skin always arches over it
  const tip = sec ? sec.out[NH] : [0, 0], P0 = sec ? [lerp(tip[0], 0, smooth(c)), lerp(tip[1], top + g, smooth(c))] : [0, 0];   // from the outer lip of the fold, so its rim never stands outside the skin
  const y1 = lerp(ext + 0.9, q.y + 0.1, body), z1 = Math.max(0, lerp(0.25 * top, q.z + q.rz + 0.5, body)), P2 = [Math.min(Math.max(y1 + 0.2, lerp(ext + 1.6, q.y + q.ry + 0.45, body)), W - 0.05), Math.max(0, z1 * 0.6)], zc = top / 2;
  const sh = [lerp(lerp(P0[0], y1, 0.45), (ext + 0.75 * g) * 0.74, c), lerp(lerp(P0[1], z1, 0.35), zc + (top / 2 + g) * 0.76, c)];
  const K = [P0, sh, [Math.min(Math.max(y1, sh[0] + 0.15), P2[0] - 0.05), Math.max(z1, 0)], P2, [W, 0]], n = 22, C = []; for (let i = 1; i < K.length; i++) K[i][0] = Math.max(K[i][0], K[i - 1][0] + 0.02);   // always five knots: none drops out, so the sheet never jumps
  const Q = [[lerp(K[0][0], -K[1][0], c), lerp(K[0][1], K[1][1], c)], ...K, K[K.length - 1]], cr = (a, b, d, e, t) => 0.5 * (2 * b + (d - a) * t + (2 * a - 5 * b + 4 * d - e) * t * t + (3 * b - a - 3 * d + e) * t ** 3);
  for (let i = 0; i <= n; i++) { const u = Math.min(K.length - 1 - 1e-6, i / n * (K.length - 1)), j = Math.floor(u), t = u - j; C.push([0, 1].map(d => cr(Q[j][d], Q[j + 1][d], Q[j + 2][d], Q[j + 3][d], t))); }
  if (sec && c < 1) { const O = sec.out; for (const o of C) { let top0 = -Infinity; for (let i = 1; i < O.length; i++) { const a = O[i - 1], b = O[i], lo = Math.min(a[0], b[0]), hi = Math.max(a[0], b[0]); if (o[0] >= lo && o[0] <= hi) top0 = Math.max(top0, hi - lo < 1e-6 ? Math.max(a[1], b[1]) : a[1] + (b[1] - a[1]) * (o[0] - a[0]) / (b[0] - a[0])); } if (o[1] < top0 + 0.12) o[1] += (top0 + 0.12 - o[1]) * smooth((o[0] - tip[0]) / 0.12); } }   // a fold leaning in never rises through the skin over its shoulder
  const th = (st.N.skin || 0.09) / 2, A = [], B = [];
  C.forEach((o, i) => { const a = C[Math.max(0, i - 1)], b = C[Math.min(n, i + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, ny = -(b[1] - a[1]) / l * th, nz = (b[0] - a[0]) / l * th; A.push([Math.max(0, o[0] + ny), o[1] + nz]); B.push([Math.max(0, o[0] - ny), o[1] - nz]); });
  return { pts: [...A, ...B.reverse()], line: C, W };
}
/* loose cells: neural crest (two routes) and sclerotome. Each cell k has a fixed place in the queue (hash), so the same cells move on as the param grows. */
const alongLine = (P, t) => { let L = 0; const D = [0]; for (let i = 1; i < P.length; i++) D.push(L += Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1], P[i][2] - P[i - 1][2])); const q = clamp01(t) * L; let i = 1; while (i < P.length - 1 && D[i] < q) i++;
  const f = (q - D[i - 1]) / ((D[i] - D[i - 1]) || 1); return [0, 1, 2].map(d => lerp(P[i - 1][d], P[i][d], f)); };
export function crestCells(st, every = 1) {   // every: only one pair in `every` carries drawn cells (whole view: so dark gaps stay between them)
    // [[x, y, z] …] — only beside a closed trunk tube, never in the head
  const g = st.p.crest || 0, out = []; if (g < 0.02) return out; const n = st.N.crest_cells || 3, from = st.N.crest_from_pair || 8, lag = st.N.crest_lag || 6;
  for (let i = from; i <= Math.floor(st.pairs - lag); i++) { const so = somiteAt(st, i), s = st.sOf(so.x), sec = so.sec, own = smooth((st.pairs - lag - i) / 3); if (!st.closed(s)) continue; const ph = st.p.som_pitch, g2 = st.N.skin_gap || 0.55, sk = surfaceSection(st, s).line;
    for (const side of [1, -1]) for (let r = 0; r < 2; r++) for (let k = 0; k < n; k++) { const e = hash(i * 7 + r, k + (side > 0 ? 0 : 5)), t = g * own * ((k + 0.35 + 0.5 * e) / n); if ((i - from + r * (every >> 1)) % every) continue;
      const x = so.x + ph * (r ? 0.12 + 0.2 * e : -0.35 + 0.7 * e), a = [x, 0.16, sec.top + g2 * 0.5], under = j => [x, sk[j][0], sk[j][1] - 0.24];
      const path = r ? [a, [x, (sec.ext + so.y - so.ry) / 2, sec.top * 0.8], [x, (sec.ext + so.y - so.ry) / 2, so.z + 0.1], [x, so.y - so.ry * 0.35, so.z - so.rz * 0.35]]   // through the front half of the somite
        : [a, under(6), under(11), under(16)];   // under the skin
      const q = alongLine(path, t); out.push([q[0], side * q[1], q[2]]); } }
  return out;
}
export function sclerotomeCells(st) {   // from the loosened wall to the notochord and the sides of the tube
  const out = [], n = st.M.cells || 9, zn = notoZ(st);
  for (let i = 1; i <= Math.floor(st.pairs); i++) { const so = somiteAt(st, i); if (so.split < 0.08) continue;
    for (const side of [1, -1]) for (let k = 0; k < n; k++) { const e = hash(i * 3 + k, k + 11), x = so.x + so.hx * (1.7 * hash(i + k * 5, 2) - 0.85), t = so.split * ((k + 0.4) / n), up = k % 3 === 2;
      const gy = (so.sec.ext + so.y - so.ry) / 2, a = [x, so.y - so.ry * 0.25, so.z - so.rz * 0.3];
      const path = up ? [a, [x, gy + 0.05, so.z], [x, gy, so.z + so.rz * 0.8 * e]] : [a, [x, gy + 0.05, so.z - so.rz * 0.8], [x, 0.62, zn + 0.05 - 0.2 * e], [x, 0.3 * e, zn - 0.44]];
      const q = alongLine(path, t); out.push([q[0], side * q[1], q[2]]); } }
  return out;
}
const notoZ = st => -(st.N.thick || 0.4) / 2 - 0.42;
/* rings of equal-length closed sections along x → indexed surface; `acc` gathers many of them into one geometry (group 0 = surface, 1 = cut face) */
function ringAcc() { return { pos: [], uv: [], idx: [], cap: [], line: [] }; }
function addRings(A, xs, polys, o = {}) {   // o.cutStart: the first ring is a cut face; o.hole: [[y, z] …] a space in that face; o.lines: 'ends' outlines every ring in o.at
  const n = polys[0].length, b0 = A.pos.length / 3, push = (x, q, u, v) => { A.pos.push(x, q[0], q[1]); A.uv.push(u / PW, v / PW); return A.pos.length / 3 - 1; };
  xs.forEach((x, i) => { let run = 0; for (let j = 0; j <= n; j++) { const q = polys[i][j % n]; if (j) run += Math.hypot(q[0] - polys[i][j - 1][0], q[1] - polys[i][j - 1][1]); push(x, q, x, run); } });
  for (let i = 0; i < xs.length - 1; i++) for (let j = 0; j < n; j++) { const a = b0 + i * (n + 1) + j, b = a + 1, c = a + n + 1, d = c + 1; A.idx.push(a, c, b, b, c, d); }
  const V2 = P => P.map(([y, z]) => new THREE.Vector2(y, z)), face = (x, P, hole, to) => { const H = hole ? [V2(hole)] : [], tri = THREE.ShapeUtils.triangulateShape(V2(P), H), all = hole ? P.concat(hole) : P, b = A.pos.length / 3; all.forEach(q => push(x, q, q[0], q[1])); for (const t of tri) to.push(b + t[0], b + t[1], b + t[2]); };
  face(xs[0], polys[0], o.hole, o.cutStart ? A.cap : A.idx); face(xs[xs.length - 1], polys[polys.length - 1], null, A.idx);
  for (const i of o.at || (o.cutStart ? [0, xs.length - 1] : [0, xs.length - 1])) for (let j = 0; j < n; j++) { const p = polys[i][j], q = polys[i][(j + 1) % n]; A.line.push(xs[i], p[0], p[1], xs[i], q[0], q[1]); }
}
function accGeo(A) { const g = new THREE.BufferGeometry(), n = A.idx.length; g.setAttribute('position', new THREE.Float32BufferAttribute(A.pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(A.uv, 2)); g.setIndex(A.idx.concat(A.cap));
  g.addGroup(0, n, 0); if (A.cap.length) g.addGroup(n, A.cap.length, 1); g.computeVertexNormals(); return g; }
const lineGeo = P => new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
const mirrorY = P => P.map(([y, z]) => [-y, z]);
/* everything the two parts draw at a day → [{name, layer, geo, line}] + cells + anchors. cut = null or {x0, x1}: only this stretch, x0 = the cut face */
export function neuroPieces(scene, part, day, cut) {
  const st = neuroState(scene, day), M = part.layers || {}, out = [], A = {}, L = st.L, x0 = cut ? cut.x0 : -Infinity, x1 = cut ? cut.x1 : Infinity, sOf = st.sOf, face = cut ? x0 - 0.02 : 0;
  const span = (a, b, n) => { const lo = Math.max(a, x0), hi = Math.min(b, x1); if (hi - lo < 0.02) return null; return Array.from({ length: n + 1 }, (_, i) => lo + (hi - lo) * i / n); }, cutAt = xs => !!cut && Math.abs(xs[0] - x0) < 1e-6;
  const put = (name, layer, acc) => { if (acc.idx.length) out.push({ name, layer, geo: accGeo(acc), line: lineGeo(acc.line) }); };
  if (part.kind === 'neural') {
    const [e0, e1] = st.ends, X = s => (s - 0.5) * L, n = cut ? 10 : part.rings || 84;
    let xs = span(X(e0), X(e1), n);
    if (xs && M.neural) { const S = xs.map(x => neuralSection(st, Math.max(e0, Math.min(e1, sOf(x))))), acc = ringAcc(); addRings(acc, xs, S.map(q => q.pts), { cutStart: cutAt(xs), at: cut ? [0] : [0, xs.length - 1] });
      for (let i = 0; i < xs.length - 1; i++) for (const sd of S[i].c > 0.985 && S[i + 1].c > 0.985 ? [1] : [1, -1]) acc.line.push(xs[i], sd * S[i].edge[0], S[i].edge[1] + (S[i].c > 0.5 ? S[i].t / 2 : 0), xs[i + 1], sd * S[i + 1].edge[0], S[i + 1].edge[1] + (S[i + 1].c > 0.5 ? S[i + 1].t / 2 : 0));   // the margins of the folds; one line where they have joined = the seam
      put('neural', M.neural, acc);
      const at = (s, f) => { const q = neuralSection(st, s), r = q && f(q); return r ? [X(s), ...r] : null; }, tops = q => [0, q.top];
      if (cut) { const q = S[0]; if (cutAt(xs)) { A['neural-cut'] = [face, q.mid[0], q.mid[1]]; A['groove-cut'] = q.c < 0.5 ? [face, -0.22, q.floor + 0.2] : null;   // in the groove, just off the midline: its leader never shares the notochord's
      } }
      else { const openMid = (a, b) => b - a > 0.012 ? (a + b) / 2 : null, J = st.J.filter(j => !st.gap || true).slice().sort((a, b) => a[0] - b[0]);
        A.neural = at(0.5, q => q.c > 0.5 ? tops(q) : [0, q.floor]);
        A.groove = at(0.5, q => q.c < 0.4 ? [0, q.floor] : null);
        A['neural-fold'] = at(J.length ? Math.min(0.9, (J[0][1] + (J[1] ? J[1][0] : e1)) / 2) : 0.6, q => q.c < 0.9 ? [q.edge[0], q.edge[1]] : null);
        A.brain = at(0.93, tops); A.cord = at(0.64, tops); A.join = J.length ? at(Math.max(J[0][0], Math.min(J[0][1], st.site)), tops) : null;
        if (J.length) { const last = J[J.length - 1], h = last[1] >= 1 ? (J.length > 1 ? openMid(J[J.length - 2][1], last[0]) : null) : openMid(last[1], e1), tl = openMid(e0, J[0][0]);
          if (h != null && !(st.gap && Math.abs(h - st.p.gap_at) < 0.02)) A['neuropore-head'] = at(h, q => [0, q.edge[1]]); if (tl != null) A['neuropore-tail'] = at(tl, q => [0, lerp(q.floor, q.edge[1], 0.5)]);
          if (last[1] >= 1 && J.length > 1 && !st.gap) A['join-second'] = at((last[0] + e1) / 2, tops); }
        if (st.gap && st.J.some(j => Math.abs(j[1] - st.gap[0]) < 1e-6) && st.J.some(j => Math.abs(j[0] - st.gap[1]) < 1e-6)) A.gap = at(st.p.gap_at, q => [0, q.floor]);   // only a stretch shut on both sides is a gap
        for (const k of Object.keys(A)) if (A[k] && A[k].some(v => v == null || !Number.isFinite(v))) A[k] = null; } }
    if (M.surface && (xs = span(-L / 2, L / 2, cut ? 10 : part.rings || 84))) { const S = xs.map(x => surfaceSection(st, sOf(x))), acc = ringAcc();
      for (const m of [0, 1]) { addRings(acc, xs, S.map(q => m ? mirrorY(q.pts) : q.pts), { cutStart: cutAt(xs), at: cut ? [0] : [] }); if (!cut) for (let i = 0; i < xs.length - 1; i++) { const a = S[i], b = S[i + 1], sd = m ? -1 : 1; acc.line.push(xs[i], sd * a.W, 0, xs[i + 1], sd * b.W, 0); } }
      put('surface', M.surface, acc); const j = cut ? 0 : Math.round(xs.length * 0.36), l = S[j].line; A[cut ? 'surface-cut' : 'surface'] = [cut ? face : xs[j], cut ? l[14][0] : -l[19][0], cut ? l[14][1] : l[19][1]]; }
    if (M.notochord && (xs = span(X(Math.max(e0, 0.02)), X(part.noto_to ?? 0.84), cut ? 4 : 24))) { const r = part.noto_radius || 0.2, z = notoZ(st), P = Array.from({ length: 12 }, (_, i) => [r * Math.cos(Math.PI * i / 6), z + r * Math.sin(Math.PI * i / 6)]), acc = ringAcc(); addRings(acc, xs, xs.map(() => P), { cutStart: cutAt(xs), at: [0] }); put('notochord', M.notochord, acc); if (cut) A['notochord-cut'] = [face, 0, z]; }
    if (M.endoderm && (xs = span(-L / 2 * 0.985, L / 2 * 0.985, cut ? 4 : 40))) { const acc = ringAcc(), z = part.endo_z ?? -1.5; addRings(acc, xs, xs.map(x => { const w = surfaceSection(st, sOf(x)).W * 0.96; return [[-w, z], [0, z], [w, z], [w, z + 0.1], [0, z + 0.1], [-w, z + 0.1]]; }), { cutStart: cutAt(xs), at: [0] }); put('endoderm', M.endoderm, acc); if (cut) A['endoderm-cut'] = [face, surfaceSection(st, sOf(xs[0])).W * 0.85, z + 0.05]; }
    if (M.crest) { const C = crestCells(st, cut ? 1 : part.crest_every || 1).filter(q => q[0] > x0 + 0.05 && q[0] < x1); if (C.length) { out.push({ name: 'crest', layer: M.crest, cells: C, r: part.crest_radius || 0.17, min: part.crest_min_px || 0, halo: true });
      const b = cut ? C.slice().sort((a, c) => (c[2] - a[2]) || (a[0] - c[0]))[0] : C[Math.floor(C.length / 2)]; A[cut ? 'crest-cut' : 'crest'] = b; } }
  } else {
    const n = Math.ceil(st.pairs - 1e-6), acc = ringAcc(), sc = [0.82, 1, 1, 0.82], shrink = (P, c, k) => P.map(q => [c[0] + k * (q[0] - c[0]), c[1] + k * (q[1] - c[1])]);
    /* the uncut band's front end: it draws back over one pair's stretch while the newest block grows out of it, so nothing jumps and the face is never empty */
    const pit = st.p.som_pitch, m0 = Math.max(1, n), g0 = n ? smooth(st.pairs - n + 1) : 0, bandHi = st.pairX(m0) + (0.44 - g0) * pit;
    for (let i = 1; i <= n; i++) { const so = somiteAt(st, i); if (so.grow < 0.12 || (cut && so.x - so.hx < x0 && bandHi > x0 + 0.04) || so.x + so.hx <= x0 + 0.02 || so.x - so.hx >= x1) continue; const c = [so.y, so.z], on = cut && so.x - so.hx < x0;
      let xs = [-1, -0.78, 0.78, 1].map(k => so.x + k * so.hx), P = sc.map(k => shrink(so.pts, c, k * (0.4 + 0.6 * so.grow))); if (on) { const keep = xs.map((x, j) => j).filter(j => xs[j] > x0 + 0.02); xs = [x0, ...keep.map(j => xs[j])]; P = [shrink(so.pts, c, 0.4 + 0.6 * so.grow), ...keep.map(j => P[j])]; }
      const hole = on && so.space > 0.08 ? Array.from({ length: 12 }, (_, j) => [so.y + 0.42 * so.space * so.ry * Math.cos(Math.PI * j / 6), so.z + 0.42 * so.space * so.rz * Math.sin(Math.PI * j / 6)]) : null;
      for (const m of [0, 1]) { const f = q => m ? mirrorY(q) : q; addRings(acc, xs, P.map(f), { cutStart: !!on, hole: hole && f(hole), at: on ? [0] : [1, 2] });
        if (on) { const w = 0.42 * so.space, sd = m ? -1 : 1; for (let j = 0; j < NSO; j++) { const q = so.pts[j], a = 2 * Math.PI * j / NSO, v = -0.72 * Math.cos(a) - 0.69 * Math.sin(a); if (so.split > 0.1 && v > -0.15) continue;   // the walls between the block's cells; they go where the wall has loosened
              const k = so.split > 0.1 ? 0.62 : Math.max(w, 0.16); acc.line.push(x0 - 0.012, sd * q[0], q[1], x0 - 0.012, sd * (so.y + k * (q[0] - so.y)), so.z + k * (q[1] - so.z)); } if (hole) for (let j = 0; j < 12; j++) { const p = hole[j], q = hole[(j + 1) % 12]; acc.line.push(x0 - 0.012, sd * p[0], p[1], x0 - 0.012, sd * q[0], q[1]); } } }
      if (on) { const nm = so.split > 0.6 ? 'dermomyotome' : 'somite-cut', q = nm === 'dermomyotome' ? [so.y + 0.82 * so.ry * Math.cos(DM), so.z + 0.82 * so.rz * Math.sin(DM)] : [so.y, so.z + 0.6 * so.rz]; A[nm] = [face, ...q]; if (hole) A['somite-space'] = [face, so.y, so.z]; if (so.split > 0.3) A['wall-cut'] = [face, so.y - so.ry * 0.35, so.z - so.rz * 0.45]; }
      if (!cut && so.grow >= 1) { const p = [so.x, -so.y, so.z + so.rz]; if (i === 1) A['somite-first'] = p; if (i === Math.floor(st.pairs)) A['somite-new'] = [so.x, so.y, so.z + so.rz]; if (i === Math.max(1, Math.round(st.pairs * 0.55))) A.somite = p; if (i === (st.N.site_pair || 5)) A['somite-fifth'] = p; } }
    put('somites', M.somites, acc);
    /* not yet cut into blocks: one band each side, from behind the newest pair to near the tail end */
    if (M.somites) { const hi = bandHi, lo = (Math.max(st.ends[0] + 0.03, 0.035) - 0.5) * L, xs = hi - lo > 0.6 ? span(lo, hi, cut ? 4 : 16) : null;
      if (xs) { const b = ringAcc(), sec = xs.map(x => { const q = paraxialAt(st, sOf(x)), k = 0.35 + 0.65 * smooth(Math.min(x - lo, hi - x) / 0.5 + 0.35); return Array.from({ length: 16 }, (_, j) => [q.y + q.ry * 0.92 * k * Math.cos(Math.PI * j / 8), q.z + q.rz * 0.72 * k * Math.sin(Math.PI * j / 8)]); }); for (const m of [0, 1]) addRings(b, xs, m ? sec.map(mirrorY) : sec, { cutStart: cutAt(xs), at: [0, xs.length - 1] }); put('paraxial', M.somites, b);
        const x = cut ? xs[0] : (lo + hi) / 2, q = paraxialAt(st, sOf(x)); if (!cut || cutAt(xs)) A[cut ? 'paraxial-cut' : 'paraxial'] = [cut ? face : x, cut ? q.y : -q.y, cut ? q.z : q.z + q.rz * 0.7]; } }
    if (M.sclerotome) { const C = sclerotomeCells(st).filter(q => q[0] > x0 + 0.03 && q[0] < x1); if (C.length) { out.push({ name: 'sclerotome', layer: M.sclerotome, cells: C, r: part.cell_radius || 0.13, min: 0 }); if (cut) { const q9 = neuralSection(st, sOf(x0)), far = q => Math.abs(q[1] - q9.ext - 0.35) + Math.abs(q[2] - q9.top * 0.35) + (q[0] - x0); A['sclerotome-cut'] = C.slice().sort((a, b) => far(a) - far(b))[0]; } } }
  }
  for (const k of Object.keys(A)) if (!A[k]) delete A[k];
  return { pieces: out, anchors: A, st };
}

/* ---------- tracer (spec §6, V3): where the marked cell is at a day. Path keys {day, x, y, in}: x, y = shares of the disc's half-length /
   half-width at that day (so it keeps its place as the disc grows), in = the layer it sits in (depth = that slab's middle; streak = just below the
   epiblast under the groove — going in).
   Between keys x, y and depth ease (smoothstep); outside the keys it stays put. → {x, y, z} in units, in = the layer now (the nearer key's), t ---------- */
export const TRACE_IN = ['epiblast', 'streak', 'mesoderm', 'endoderm'];
export function traceDepth(disc, inLayer) {   // z (units) of the middle of a layer slab — the same numbers as discPieces
  const te = disc.epiblast_thick, g = disc.gap, th = disc.hypoblast_thick;
  return { epiblast: te / 2, streak: -0.4 * g, mesoderm: (-g + 0.035 - 0.02) / 2, endoderm: -g - th / 2 }[inLayer] ?? te / 2;   // streak: just out of the epiblast's underside, below the groove (the dive shows — G-Art)
}
/* In a scene with no disc but a `loft` (V5a part 2, D-125 f): `in` = one of the loft's outline ids (pieces or spaces) and the cell sits at that
   outline's anchor at the day (optional key `at` 0–1 overrides the outline's own anchor); `y` < 0 = on the mirrored (right) side; `x` = share of
   the slab's half-thickness. Between keys it eases from the one place to the other, each read at the current day (so it rides the folding). */
export function traceLoftPos(scene, loft, k, day) {   // → [y, z] (units) or null when that outline is absent at the day
  const ol = (loft.outlines || []).find(o => o.id === k.in), pts = ol && loftShapeAt(scene, ol, day); if (!pts) return null;
  const [y, z] = loftAnchor(pts, typeof k.at === 'number' ? k.at : (ol.anchor ?? 'centroid')); return [k.y < 0 ? -y : y, z];
}
/* In a `neural` scene (V5c part 2): the cell belongs to one somite pair (`pair`, the scene's cut pair) and `in` names a place at that level. x = share of
   the head-side half of the block's length (0 = the cut face, 1 = its front end), y = the side (< 0 = right). Read at the current day, so it rides the closing. */
export const TRACE_NEURO = ['tube-roof', 'beside-tube', 'somite-front'];
export function traceNeuroPos(scene, part, k, day) {   // → [x, y, z] (units, whole-view place) or null while that pair is not formed
  const st = neuroState(scene, day), i = part.pair; if (!(i >= 1) || st.pairs < i) return null;
  const so = somiteAt(st, i), sec = neuralSection(st, st.sOf(so.x)); if (!sec) return null;
  const mid = (sec.ext + so.y - so.ry) / 2, [y, z] = { 'tube-roof': [0, sec.top - sec.t / 2], 'beside-tube': [mid, sec.top * 0.55], 'somite-front': [so.y - so.ry * 0.35, so.z - so.rz * 0.35] }[k.in] || [0, sec.top];
  return [so.x + Math.max(0, k.x) * so.hx, k.y < 0 ? -y : y, z];
}
export function traceAt(scene, id, day) {
  const part = scene.parts.find(p => p.kind === 'tracer' && p.id === id), disc = scene.parts.find(p => p.kind === 'disc');
  const loft = disc ? null : scene.parts.find(p => p.kind === 'loft');
  const neuro = !disc && !loft && scene.parts.some(p => p.kind === 'neural');
  if (!part || !(disc || loft || neuro) || !(part.path || []).length) return null;
  const P = part.path, d = Math.max(P[0].day, Math.min(P[P.length - 1].day, day));
  let i = 0; while (i < P.length - 2 && d > P[i + 1].day) i++;
  const a = P[i], b = P[Math.min(i + 1, P.length - 1)], span = b.day - a.day, t = span > 0 ? smooth((d - a.day) / span) : 0;
  if (neuro) {
    const A = traceNeuroPos(scene, part, a, day), B = traceNeuroPos(scene, part, b, day); if (!A || !B) return null;
    return { x: lerp(A[0], B[0], t), y: lerp(A[1], B[1], t), z: lerp(A[2], B[2], t), fx: lerp(a.x, b.x, t), fy: lerp(a.y, b.y, t), in: t < 0.5 ? a.in : b.in, a: a.in, b: b.in, t, end: P[P.length - 1].in, neuro: true };
  }
  if (loft) {
    if (loft.path && loft.path.kind === 'curved') return null;   // spec §6: no marked cell on a curved path (scene-check refuses it)
    const A = traceLoftPos(scene, loft, a, day), B = traceLoftPos(scene, loft, b, day), Q = A || B, R = B || A; if (!Q) return null;
    const half = (loft.path && loft.path.length_mm || 0.1) / scene.units.mm_per_unit / 2, fx = lerp(a.x, b.x, t);
    return { x: fx * half, y: lerp(Q[0], R[0], t), z: lerp(Q[1], R[1], t), fx, fy: lerp(a.y, b.y, t), in: t < 0.5 ? a.in : b.in, a: a.in, b: b.in, t, end: P[P.length - 1].in, loft: true };
  }
  const p = delayed(scene, day, disc), L = p.length_units, W = p.width_ratio * L;
  const fx = lerp(a.x, b.x, t), fy = lerp(a.y, b.y, t), z = lerp(traceDepth(disc, a.in), traceDepth(disc, b.in), t);
  return { x: fx * L / 2, y: fy * W / 2, z, fx, fy, in: t < 0.5 ? a.in : b.in, a: a.in, b: b.in, t, end: P[P.length - 1].in };
}

/* ---------- 3. the viewer ---------- */
const tgtOf = t => Array.isArray(t) && t.length === 3 && t.every(Number.isFinite) ? t.slice() : [0, 0, 0];   // VPZ: a saved target, or the scene origin
export function createViewer(canvas, stageOf, opt = {}) {   // stageOf(): the CURRENT stage element (re-renders replace it)
  const dprCap = opt.dprCap || 2;
  let renderer;
  try { renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false, preserveDrawingBuffer: !!opt.still, powerPreference: 'default' }); }
  catch (e) { return { ok: false, err: e.message }; }
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, dprCap));
  renderer.toneMapping = THREE.NoToneMapping; renderer.outputColorSpace = THREE.SRGBColorSpace;
  const scene3 = new THREE.Scene(), root = new THREE.Group(); scene3.add(root);
  canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); V.lost = true; if (opt.onLost) opt.onLost(); });   // Android may drop the context in the background…
  canvas.addEventListener('webglcontextrestored', () => { V.lost = false; V.dirty = true; if (V.scene) api.setTokens(); if (opt.onRestored) opt.onRestored(); });   // …redraw when it returns (V1 note; ?debug=viewer › Lose context tests it)
  // EDIT: lights (soft key from front-left above, cool fill, hemisphere ambient) — clarity first, playbook §6.1
  scene3.add(new THREE.HemisphereLight(0xffffff, 0x3a404c, 1.6));
  const key = new THREE.DirectionalLight(0xffffff, 1.8); key.position.set(-3, -4, 8); scene3.add(key);
  const fill = new THREE.DirectionalLight(0xdfe8ff, 0.6); fill.position.set(4, 5, 2); scene3.add(fill);
  const cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.01, 400); cam.up.set(0, 0, 1);
  const V = { scene: null, day: 0, layersOn: {}, cut: { on: false, axis: 'y', at: -0.3 }, az: -90, el: 55, zoom: 1, tgt: [0, 0, 0], fitU: 6,
    T: null, mats: {}, edgeMats: {}, objs: [], anchors: {}, dirty: true, w: 1, h: 1, cont: false, raf: 0, onFrame: null,
    ft: [], stress: null, orbit: 0, dbg: null, hoverables: [], cells: [], marks: [], front: new Set(), trace: null, tracer: null, opac: {}, hull: {}, hullK: {} };

  function tokenOf(layerId) { const L = V.scene.layers.find(l => l.id === layerId), t = L ? L.token : 'guide'; if (/^s-/.test(t)) segTok(t); if (!V.T[t]) return 'guide';
    if (!L || !(L.shade || L.pattern)) return t;
    const k = t + '~' + (L.shade || '') + '~' + (L.pattern || '');   // V5b part 2 (spec §5): the segment's own hue, lighter or darker, with another pattern
    if (!V.T[k]) { const c = new THREE.Color(), b = new THREE.Color(), m = SHADE[L.shade]; c.setStyle(V.T[t].fill, THREE.LinearSRGBColorSpace); if (m) c.lerp(b.setScalar(m[0]), m[1]);   // mixed on the plain sRGB values, as CSS color-mix does for the swatch
      V.T[k] = { ...V.T[t], fill: '#' + c.getHexString(THREE.LinearSRGBColorSpace), pat: L.pattern || V.T[t].pat }; }
    return k; }
  function segTok(t) {   // V5b (D-125 e): a segment token, read off the stage on first use (setTokens starts V.T afresh); pattern from segments.json
    if (V.T[t]) return; const el = stageOf(); if (!el || !el.isConnected) return; const cs = getComputedStyle(el), v = k => cs.getPropertyValue(k).trim();
    const seg = ((V.scene && V.scene._organ && V.scene._organ.segments) || []).find(x => x.token === t);
    if (v('--' + t)) V.T[t] = { fill: v('--' + t), edge: v('--' + t + '-edge') || v('--' + t), text: v('--' + t + '-text'), pat: seg ? seg.pattern : 'speck' }; }
  function opacityOf(layerId) { if (V.opac[layerId] != null) return V.opac[layerId]; const L = V.scene.layers.find(l => l.id === layerId); return L && L.opacity != null ? L.opacity : 1; }   // V4: a learner's See-through / Solid wins over the scene's value (session only; drills pass none, snapshot() clears it for stills)
  function mat(layerId) {
    if (V.mats[layerId]) return V.mats[layerId];
    const tok = tokenOf(layerId), op = opacityOf(layerId);
    const m = new THREE.MeshStandardMaterial({ color: 0xffffff, map: patternTexture(V.T, tok), roughness: 0.62, metalness: 0,
      transparent: op < 1, opacity: op, depthWrite: op >= 1, side: THREE.DoubleSide });
    if (V.front.has(layerId)) { m.polygonOffset = true; m.polygonOffsetFactor = -1; m.polygonOffsetUnits = -4; }   // midline pieces sit IN the endoderm: they win the shared cut face
    return (V.mats[layerId] = m);
  }
  function capMat(layerId) {   // the cut face: opaque, same pattern, a touch lighter
    const k = 'cap:' + layerId; if (V.mats[k]) return V.mats[k];
    const c = new THREE.MeshStandardMaterial({ color: 0xffffff, map: mat(layerId).map, roughness: 0.7, metalness: 0, emissive: 0xffffff, emissiveIntensity: 0.07, side: THREE.DoubleSide });
    if (V.front.has(layerId)) { c.polygonOffset = true; c.polygonOffsetFactor = -1; c.polygonOffsetUnits = -4; }
    return (V.mats[k] = c);
  }
  const noCap = new THREE.MeshBasicMaterial({ visible: false });   // cap 'open' (spec §6): the cut face is left out, so what stands in the space is never veiled
  function treeMat(layerId) {   // V5b part 2: villous trees hang under the plate, away from the lights — a little of their own colour keeps the token's hue readable (B3)
    const k = 'cap:tree:' + layerId; if (V.mats[k]) return V.mats[k];
    const c = mat(layerId).clone(); c.emissive = new THREE.Color(0xffffff); c.emissiveMap = c.map; c.emissiveIntensity = 0.32; return (V.mats[k] = c);   // 'cap:' key: disposeMats leaves the shared texture to its owner. EDIT: intensity
  }
  function sliceMat(layerId) {   // V5d: the cut face of the midline slice, unlit — a flat face seen side-on has nothing to shade, and lights greyed the tokens (B3)
    const k = 'cap:slice:' + layerId, op = opacityOf(layerId); return (V.mats[k] ||= new THREE.MeshBasicMaterial({ map: mat(layerId).map, side: THREE.DoubleSide, transparent: op < 1, opacity: op, depthWrite: op >= 1 })); }   // See-through works on it (it is the whole picture, not a cap); a new opacity drops every material
  /* edges in the layer's edge token; a layer with ring:true is outlined in the accent ("look here" ring, never a fill — B3, D-036) */
  const ringOn = L => !!L.ring && (!V.trace || !!L.drill);   // V3 (G-Art): while a marked cell is drawn, the accent ring is its alone (B3: one "look here")
  function edgeMat(layerId) { const L = V.scene.layers.find(l => l.id === layerId) || {}, tok = tokenOf(layerId), r = ringOn(L), k = r ? 'ring' : tok;
    return V.edgeMats[k] ||= new THREE.LineBasicMaterial({ color: new THREE.Color(r ? V.T.accent.edge : V.T[tok].edge) }); }
  /* V5e (G-Eng): flat colours that parts rebuild every day step are kept like the edge lines — a new material each step makes the browser rebuild its shader */
  const flatMat = (k, col) => (V.edgeMats['flat:' + k] ||= new THREE.MeshBasicMaterial({ color: new THREE.Color(col), side: THREE.DoubleSide }));
  const guideKeep = alpha => (V.edgeMats['guide:' + alpha] ||= guideMat(alpha)), guideLine = () => (V.edgeMats['guide:line'] ||= new THREE.LineBasicMaterial({ color: new THREE.Color(V.T.guide.edge) }));
  function guideMat(alpha) { return new THREE.MeshBasicMaterial({ color: new THREE.Color(V.T.guide.fill), transparent: alpha < 1, opacity: alpha, depthWrite: alpha >= 1, side: THREE.DoubleSide }); }
  function disposeMats() { for (const [k, m] of Object.entries(V.mats)) { if (!k.startsWith('cap:') && m.map) m.map.dispose(); m.dispose(); } V.mats = {};
    for (const m of Object.values(V.edgeMats)) m.dispose(); V.edgeMats = {}; }
  const ORDER = { hypoblast: 0, endoderm: 1, mesoderm: 2, 'meso-r': 2, noto: 2, prechordal: 2, streak: 3, epiblast: 4, 'lip-l': 5, 'lip-r': 5, node: 5 };

  function clear() {
    V.tracer = null;
    for (const o of V.objs) { root.remove(o); o.traverse(c => { if (c.isInstancedMesh) c.dispose(); if (c.geometry && !c.userData.keepGeo) c.geometry.dispose(); if (c.material && c.userData.ownMat) [].concat(c.material).forEach(m => m.dispose()); }); }
    V.objs = []; V.anchors = {}; V.hoverables = []; V.cells = []; V.marks = [];
  }
  /* V5c: the fixed cut of a `pair` scene — the face through one somite pair, whatever the day (spec §3 `cut.pair`); null = no cut */
  function neuroCut(S, u) { const c = V.cut; if (!c.on || !(c.pair > 0)) return null; const x0 = neuroState(S, V.day).pairX(c.pair); return { x0, x1: x0 + (c.slab_mm > 0 ? c.slab_mm / u : Infinity) }; }
  /* V5c: loose cells (crest, sclerotome): one instanced mesh; `halo` = a second one behind it in the stage colour, so a dark gap parts each cell from the tissue behind it
     (crest on tube is the weakest colour pair); sized per frame in scaleCells() so they stay at least `min` px across */
  function addCells(pc) {
    const g = new THREE.SphereGeometry(1, pc.halo ? 12 : 6, pc.halo ? 8 : 4), mk = m => { const im = new THREE.InstancedMesh(g, m, pc.cells.length); im.renderOrder = pc.halo ? 7 : 4; im.visible = V.layersOn[pc.layer] !== false; im.frustumCulled = false; addObj(im, pc.layer); return im; };
    let halo = null; if (pc.halo) { halo = mk(new THREE.MeshBasicMaterial({ color: new THREE.Color(V.T.bg), side: THREE.BackSide, transparent: true })); halo.userData.ownMat = true; halo.userData.halo = true; }
    let cm = treeMat(pc.layer); if (pc.halo) { cm = cm.clone(); cm.transparent = true; }   // drawn after the see-through skin, which would wash the cell and its dark gap out (G-A11y: ≥ 3:1)
    const im = mk(cm); if (pc.halo) im.userData.ownMat = true; im.userData.tips = pc.cells.map(q => new THREE.Vector3(...q)); V.cells.push({ im, halo, P: pc.cells, r: pc.r, min: pc.halo && skinSolid() ? 0 : pc.min, k: 0 }); if (halo && (skinSolid() || opacityOf(pc.layer) < 1)) halo.visible = false;   // a rim behind a see-through cell would show as a black hole (V6 focus)
    scaleCells();
  }
  const skinSolid = () => { const n = V.scene.parts.find(p => p.kind === 'neural'), id = n && (n.layers || {}).surface; return !!id && !V.cut.on && V.layersOn[id] !== false && opacityOf(id) >= 1; };   // a solid skin hides the crest: cells keep their true size, so none pushes through it
  function scaleCells() { if (!V.cells.length) return; const ppu = pxPerUnit(), m = new THREE.Matrix4(), d = cam.getWorldDirection(new THREE.Vector3()).negate();   // d: toward the viewer — the halo sits forward in its cell, so the tissue never cuts the ring
    for (const c of V.cells) { const r = Math.max(c.r, c.min / 2 / ppu), h = r + 2.2 / ppu, key = [r, h, d.x, d.y, d.z].map(v => v.toFixed(4)).join('|'); if (c.k === key || !Number.isFinite(r)) continue; c.k = key;   // EDIT: halo width 2.2 px
      c.P.forEach((q, i) => { m.makeScale(r, r, r).setPosition(q[0], q[1], q[2]); c.im.setMatrixAt(i, m); if (c.halo) { m.makeScale(h, h, h).setPosition(q[0] + d.x * 0.8 * r, q[1] + d.y * 0.8 * r, q[2] + d.z * 0.8 * r); c.halo.setMatrixAt(i, m); } });
      for (const im of [c.im, c.halo]) if (im) { im.instanceMatrix.needsUpdate = true; im.computeBoundingBox(); im.computeBoundingSphere(); } } }
  function scaleMarks() { const ppu = pxPerUnit(); if (!Number.isFinite(ppu)) return;   // V5d: ring 3 px, a stage-dark rim of 2 px on both sides, whatever the zoom — EDIT here
    for (const c of V.marks) { if (Math.abs(c.k - ppu) < 1e-6 * ppu) continue; c.k = ppu; const n = c.pts.length; let A = 0; c.pts.forEach((p, i) => { const q = c.pts[(i + 1) % n]; A += p[0] * q[1] - q[0] * p[1]; }); const sg = A > 0 ? 1 : -1;
      for (const [m, lo, hi] of c.ring ? [[c.ring, 0, 3], [c.halo, -2, 5]] : [[c.halo, 0, 2]]) { const P = m.geometry.attributes.position;
        c.pts.forEach((p, i) => { const a = c.pts[(i + n - 1) % n], b = c.pts[(i + 1) % n], dx = b[0] - a[0], dz = b[1] - a[1], d = Math.hypot(dx, dz) || 1, nx = sg * dz / d, nz = -sg * dx / d;   // outward
          P.setXYZ(2 * i, p[0] + nx * lo / ppu, c.y, p[1] + nz * lo / ppu); P.setXYZ(2 * i + 1, p[0] + nx * hi / ppu, c.y, p[1] + nz * hi / ppu); });
        P.needsUpdate = true; } } }
  function markMesh(pts, color, order, layer) {   // V5d: a flat strip round `pts`, width set per frame in scaleMarks()
    const g = new THREE.BufferGeometry(), n = pts.length, idx = []; g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 6), 3)); for (let i = 0; i < n; i++) { const a = 2 * i, b = 2 * ((i + 1) % n); idx.push(a, a + 1, b, b, a + 1, b + 1); } g.setIndex(idx);
    const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: new THREE.Color(color), side: THREE.DoubleSide, transparent: true, depthTest: false, depthWrite: false })); m.userData.ownMat = m.userData.noFrame = true; m.frustumCulled = false; m.renderOrder = order; m.visible = V.layersOn[layer] !== false; addObj(m, layer); return m; }
  function addObj(o, layer) { o.userData.layer = layer; root.add(o); V.objs.push(o); return o; }

  /* rebuild every part for the current day + cut (cheap: a few thousand triangles) */
  function build() {
    clear(); V.outl = {}; if (!V.scene) return;
    const S = V.scene, u = S.units.mm_per_unit; V.disc = null; PW = S.units.pattern_mm > 0 ? S.units.pattern_mm / u : 0.6; const cutU = V.cut.slab_mm > 0 ? { ...V.cut, slab: V.cut.slab_mm / u } : V.cut; V.fitU = (V.cut.on && V.cut.pair > 0 && V.cut.fit_mm > 0 ? V.cut.fit_mm : keyState(S, V.day).fit_mm) / u;   // per-key fit (spec §4); a pair cut frames its own section (§3)
    for (const part of S.parts) {
      if (part.kind === 'disc') {
        const p = delayed(S, V.day, part), D = discPieces(part, p, cutU);
        for (const pc of D.pieces) {
          const geo = prismGeometry(pc.poly, pc.z0, pc.z1, D.cutAxis >= 0 ? { ax: D.cutAxis, c: D.cutAt } : null), m = new THREE.Mesh(geo, [mat(pc.layer), capMat(pc.layer)]);
          m.renderOrder = ORDER[pc.name] ?? 3; m.visible = V.layersOn[pc.layer] !== false; addObj(m, pc.layer); V.hoverables.push(m);
          const e = new THREE.LineSegments(new THREE.EdgesGeometry(geo, 35), edgeMat(pc.layer)); e.visible = m.visible; e.renderOrder = m.renderOrder; addObj(e, pc.layer);
          if (!pc.name.startsWith('lip') && pc.name !== 'meso-r') V.anchors[pc.name] = { layer: pc.layer, p: anchorFor(pc, D) };
        }
        V.discL = D.L; V.discW = D.wr * D.L; V.disc = { D, p, part };
      } else if (part.kind === 'notochord') {
        if (!V.disc) continue;   // spec: needs a disc part before it
        for (const pc of notoPieces(part, delayed(S, V.day, part), V.disc.D, cutU)) {
          if (!pc.geo) { V.anchors[pc.name] = { layer: pc.layer, p: pc.anchor }; continue; }
          const m = new THREE.Mesh(pc.geo, [mat(pc.layer), capMat(pc.layer)]); m.renderOrder = ORDER[pc.name] ?? 3; m.visible = V.layersOn[pc.layer] !== false; addObj(m, pc.layer); V.hoverables.push(m);
          const e = new THREE.LineSegments(new THREE.EdgesGeometry(pc.geo, 35), edgeMat(pc.layer)); e.visible = m.visible; e.renderOrder = m.renderOrder; addObj(e, pc.layer);
          if (pc.hull) { const L = S.layers.find(l => l.id === pc.layer) || {};
            if (ringOn(L)) { const h = new THREE.Mesh(pc.hull, new THREE.MeshBasicMaterial({ color: new THREE.Color(V.T.accent.edge), side: THREE.BackSide })); h.userData.ownMat = true; h.renderOrder = m.renderOrder; h.visible = m.visible; addObj(h, pc.layer); }   // inverted hull = a silhouette ring in the accent (B3: outline, never a fill)
            else pc.hull.dispose(); }
          if (pc.anchor) V.anchors[pc.name] = { layer: pc.layer, p: pc.anchor };
        }
      } else if (part.kind === 'loft' && part.path && part.path.kind === 'curved') {   // V5d: the midline slice, y across it
        const st = keyState(S, V.day), len = part.path.length_mm; PW = 0.06 * st.fit_mm / u; const half = (typeof len === 'string' ? st.params[len] : len) / u / 2, yF = Math.sin(THREE.MathUtils.degToRad(V.az)) < 0 ? -1 : 1, step = 0.0002 * st.fit_mm / u;   // EDIT: each later outline stands this much further out on both faces, so no two share a plane
        const shapes = curvedShapes(S, part, V.day), top = half + step * (part.outlines.length + 1);
        for (const pc of shapes) {
          const h = half + step * pc.order, [ax, az] = loftAnchor(pc.pts, pc.anchor); V.anchors[pc.id] = { layer: pc.layer, p: [ax, yF * ((pc.draw ? h : top) + 0.004), az] };
          V.outl[pc.id] = { pts: pc.pts, kind: 'curved', y: yF * top };
          if (!pc.draw) continue;
          const guide = tokenOf(pc.layer) === 'guide', geo = sacSlabGeo(pc.pts, h); let m;
          if (guide) { m = new THREE.Mesh(geo, guideMat(1)); m.userData.ownMat = true; V.marks.push({ pts: pc.pts, y: yF * top, halo: markMesh(pc.pts, V.T.bg, 29, pc.layer), ring: null, k: 0 }); scaleMarks(); }   /* a guide line keeps a 2 px dark rim over tissue (G-A11y) */ else { m = new THREE.Mesh(geo, [mat(pc.layer), sliceMat(pc.layer)]); V.hoverables.push(m); }
          m.renderOrder = 3; m.visible = V.layersOn[pc.layer] !== false; addObj(m, pc.layer);
          const e = new THREE.LineSegments(curvedEdges(pc.pts, h), edgeMat(pc.layer)); e.visible = m.visible; e.renderOrder = 3; addObj(e, pc.layer);
        }
      } else if (part.kind === 'mark') {   // V5d (spec §6): a "look here" ring round a named place, in the accent (B3: a ring, never a fill)
        const o = V.outl[part.on]; if (!o || o.kind !== 'curved' || V.trace) continue;
        V.marks.push({ pts: o.pts, y: o.y, halo: markMesh(o.pts, V.T.bg, 30, part.layer), ring: markMesh(o.pts, V.T.accent.edge, 31, part.layer), k: 0 }); scaleMarks();
      } else if (part.kind === 'loft') {
        const half = (part.path && part.path.length_mm || 0.1) / u / 2, xf = Math.cos(THREE.MathUtils.degToRad(V.az)) >= 0 ? half + 0.004 : -half - 0.004;   // anchors on the face toward the camera
        for (const pc of loftShapes(S, part, V.day)) {
          const [ay, az] = loftAnchor(pc.pts, pc.anchor); V.anchors[pc.id] = { layer: pc.layer, p: [xf + Math.sign(xf) * pc.rise, ay, az] };
          V.outl[pc.id] = { pts: pc.pts, kind: 'loft', half, mirror: pc.mirror };   // V5b: villi may grow on a loft outline
          if (!pc.draw) continue;
          const own = pc.fuse ? pc.pts.map(([y, z]) => [y < 1e-3 ? -SEAM : y, z]) : pc.pts;
          for (const P of pc.mirror ? [own, own.map(([y, z]) => [-y, z])] : [own]) {
            const geo = loftSlab(P, -half - pc.rise, half + pc.rise, pc.fuse ? SEAM * 1.5 : 0), m = new THREE.Mesh(geo, [mat(pc.layer), pc.open ? noCap : pc.clear ? mat(pc.layer) : capMat(pc.layer)]);
            m.renderOrder = ORDER[pc.id] ?? 3; m.visible = V.layersOn[pc.layer] !== false; addObj(m, pc.layer); V.hoverables.push(m); m.userData.clear = pc.clear; m.userData.surround = pc.surround;
            const e = new THREE.LineSegments(pc.fuse ? noSeam(geo) : new THREE.EdgesGeometry(geo, 35), edgeMat(pc.layer)); e.visible = m.visible; e.renderOrder = m.renderOrder; addObj(e, pc.layer);
            if (pc.rim) for (const x of [-half - pc.rise - 0.012, half + pc.rise + 0.012]) {   // V5e (`rim_mm`): a flat ring in the accent round the piece, on both faces (B3: a ring, never a fill), a dark line on either side so it shows on every colour (G-A11y)
              const [cy, cz] = centroid(P), off = k => P.map(([y, z]) => { const d = Math.hypot(y - cy, z - cz) || 1, f = (d + pc.rim * k) / d; return [cy + (y - cy) * f, cz + (z - cz) * f]; });
              for (const [k0, k1, col] of [[-0.6, 0, 'bg'], [0, 1, 'ring'], [1, 1.6, 'bg']]) { const pos = [], idx = [], n = P.length;
              for (const q of [...off(k0), ...off(k1)]) pos.push(x, q[0], q[1]);
              for (let i = 0; i < n; i++) { const j = (i + 1) % n; idx.push(i, j, n + i, j, n + j, n + i); }
              const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx);
              const r = new THREE.Mesh(g, flatMat(col, col === 'bg' ? V.T.bg : V.T.accent.edge)); r.renderOrder = m.renderOrder + 1; r.visible = m.visible; addObj(r, pc.layer); }
            }
          }
        }
      } else if (part.kind === 'form') {   // V5e: a whole body from tapered tubes; `turn` (degrees, eased) turns it about the upright axis
        const st = keyState(S, V.day), a = THREE.MathUtils.degToRad(st.params.turn || 0), c = Math.cos(a), sn = Math.sin(a), dz = -(st.params.lift || 0) * st.size_mm / u, spin = ([x, y, z]) => [x * c - y * sn, x * sn + y * c, z + dz]; PW = 0.09 * st.fit_mm / u;   // EDIT: pattern tile = this share of the view, at every size
        const az = THREE.MathUtils.degToRad(V.az), eye = [Math.cos(az), Math.sin(az)];
        for (const tb of formTubes(S, part, V.day)) {
          const R = tubeRings(tb.pts, tb.across, tb.fine), at = R[Math.max(0, Math.min(R.length - 1, Math.round(tb.anchor * (R.length - 1))))];
          for (const flip of tb.mirror ? [false, true] : [false]) {
            const geo = tubeGeo(tb.pts, tb.across, flip, tb.fine); geo.rotateZ(a); geo.translate(0, 0, dz);
            const m = new THREE.Mesh(geo, mat(tb.layer)); m.renderOrder = 3; m.visible = V.layersOn[tb.layer] !== false; addObj(m, tb.layer); V.hoverables.push(m);
            let best = null; for (let j = 0; j < 12; j++) { const f = j / 6 * Math.PI, q = [0, 1, 2].map(d => at.c[d] + at.n[d] * Math.cos(f) * at.a + at.w[d] * Math.sin(f) * at.b), p = spin([q[0], flip ? -q[1] : q[1], q[2]]), v = p[0] * eye[0] + p[1] * eye[1]; if (!best || v > best.v) best = { p, v }; }   // the anchor sits on the skin nearest the viewer
            const old = V.anchors[tb.id]; if (!old || best.v > old.v) V.anchors[tb.id] = { layer: tb.layer, p: best.p, v: best.v };   // of a pair, the near one
          }
        }
      } else if (part.kind === 'levels') {   // V5e: backbone levels as a ladder along the body axis; the slice stays, the ladder slides past it
        const st = keyState(S, V.day), D = part.days; if (D && (V.day < D[0] - 1e-9 || V.day > D[1] + 1e-9)) continue;
        const N = part.names, pitch = part.pitch_mm / u, [y0, z0] = part.at, w = part.width_mm / u, at = st.params.level || 0, g = new THREE.Group(), [m0, m1] = part.mark, xOf = i => (at - i) * pitch;   // + x = cranial: a higher index lies further toward the tail
        N.forEach((n, i) => { const on = i >= m0 && i <= m1, b = new THREE.BoxGeometry(pitch * 0.72, on ? w * 1.5 : w, w), m = new THREE.Mesh(b, guideKeep(on ? 1 : 0.5)); m.position.set(xOf(i), y0, z0); g.add(m);
          const e = new THREE.LineSegments(new THREE.EdgesGeometry(b), guideLine()); e.position.copy(m.position); g.add(e); });
        const pt = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute([0, y0, z0 + w * 0.5, 0, y0, z0 + part.reach_mm / u], 3)), pl = new THREE.LineSegments(pt, guideLine()); g.add(pl);   // a pointer up out of the slice: the level it is at
        g.userData.noFrame = true; g.visible = V.layersOn[part.layer] !== false; addObj(g, part.layer);
        V.anchors['levels-start'] = { layer: part.layer, p: [xOf((m0 + m1) / 2), y0, z0 + w * 0.5] }; V.anchors['levels-now'] = { layer: part.layer, p: [0, y0, z0 + part.reach_mm / u] };
      } else if (part.kind === 'sac') {   // V5b: shells cut open on y = 0 (revolve) + slab pieces across the plane
        const sweep = part.sweep_deg || 180, segs = Math.max(8, Math.min(64, part.segments || 32)), yF = Math.sin(THREE.MathUtils.degToRad(V.az)) < 0 ? -1 : 1;   // anchors on the face toward the camera
        for (const pc of sacShapes(S, part, V.day)) {
          const [ax, az] = loftAnchor(pc.pts, pc.anchor); V.anchors[pc.id] = { layer: pc.layer, p: [ax, yF * (pc.h + 0.004 * V.fitU), az] };
          V.outl[pc.id] = { pts: pc.pts, kind: 'sac', solid: pc.solid, h: pc.h, sweep };
          if (!pc.draw) continue;
          const geo = pc.solid === 'slab' ? sacSlabGeo(pc.pts, pc.h) : revolveGeo(pc.pts, sweep, segs), m = new THREE.Mesh(geo, [mat(pc.layer), pc.open ? noCap : pc.clear ? mat(pc.layer) : capMat(pc.layer)]);
          m.renderOrder = 3; m.visible = V.layersOn[pc.layer] !== false; addObj(m, pc.layer); V.hoverables.push(m); m.userData.clear = pc.clear; m.userData.surround = pc.surround;
          const e = new THREE.LineSegments(pc.solid === 'revolve' ? revolveEdges(pc.pts, sweep, segs) : new THREE.EdgesGeometry(geo, 35), edgeMat(pc.layer)); e.visible = m.visible; e.renderOrder = m.renderOrder; addObj(e, pc.layer);
        }
      } else if (part.kind === 'villi') {   // V5b: one instanced mesh of tufts on an earlier sac / loft outline
        const o = V.outl[part.on], p = keyState(S, V.day).params, len = clamp01(p[part.len_param] || 0), den = clamp01(p[part.den_param] || 0);
        if (!o || len < 0.02 || den < 0.01) continue;
        const R = villiRoots(o.pts, part), rMax = Math.max(1e-9, ...o.pts.map(q => q[0])), k = Math.max(1, Math.min(64, part.around || 12)), M = [], up = new THREE.Vector3(0, 1, 0), full = part.length_mm / u * len;
        for (const r of R) for (let j = 0; j < k; j++) { const h1 = hash(r.i, j); if (h1 >= den * (part.shape === 'tree' && o.kind === 'sac' && o.solid === 'revolve' ? Math.min(1, r.p[0] / rMax) : 1)) continue;   // trees on a revolve thin toward the axis, so they stand evenly by area
          const tree = part.shape === 'tree', rim = tree && o.kind === 'sac' && o.solid === 'revolve', s = full * (tree ? 0.78 + 0.22 * hash(r.i + 7, j) : 0.7 + 0.6 * hash(r.i + 7, j)), tw = (hash(r.i, j + 3) - 0.5) * 0.5;   // length + a small lean vary per tuft (fixed, not random)
          const P = [], D = [];
          if (o.kind === 'sac' && o.solid === 'revolve') { const f = THREE.MathUtils.degToRad(o.sweep) * (j + 0.5) / k, c = Math.cos(f), sn = Math.sin(f);
            if (rim && r.p[0] * sn < 0.5 * s) continue;   // a whole tree never sticks out through the cut plane (branches reach 0.27 s, the lean adds up to 0.25 s)
            P.push([r.p[0] * c, r.p[0] * sn, r.p[1]]); D.push([r.n[0] * c, r.n[0] * sn, r.n[1]]); }
          else if (o.kind === 'sac') { const y = -o.h + 2 * o.h * (j + 0.5) / k; P.push([r.p[0], y, r.p[1]]); D.push([r.n[0], 0, r.n[1]]); }
          else { const x = -o.half + 2 * o.half * (j + 0.5) / k; P.push([x, r.p[0], r.p[1]]); D.push([0, r.n[0], r.n[1]]); if (o.mirror) { P.push([x, -r.p[0], r.p[1]]); D.push([0, -r.n[0], r.n[1]]); } }
          for (let q = 0; q < P.length; q++) { const d = new THREE.Vector3(...D[q]).normalize(), qt = new THREE.Quaternion().setFromUnitVectors(up, d).multiply(new THREE.Quaternion().setFromAxisAngle(up, h1 * 6.283)).multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), tw));
            M.push(new THREE.Matrix4().compose(new THREE.Vector3(...P[q]), qt, new THREE.Vector3(s, s, s))); } }
        if (!M.length) continue;
        const im = new THREE.InstancedMesh(part.shape === 'tree' ? treeGeo() : tuftGeo(), part.shape === 'tree' ? treeMat(part.layer) : mat(part.layer), M.length); im.userData.keepGeo = true; M.forEach((m4, i) => im.setMatrixAt(i, m4)); im.computeBoundingBox(); im.computeBoundingSphere();
        im.renderOrder = 3; im.visible = V.layersOn[part.layer] !== false; addObj(im, part.layer);
        im.userData.tips = M.map(m4 => new THREE.Vector3(0, 1, 0).applyMatrix4(m4));   // tuft tips join the model outline (labels sit off them); per mesh, so a hidden villi layer drops its own (G-Eng)
      } else if (part.kind === 'neural' || part.kind === 'somites') {   // V5c: the back (spec §6) — one state, two parts
        const nc = neuroCut(S, u), R = neuroPieces(S, part, V.day, nc);
        if (nc) { const d = [-nc.x0, 0, -0.35]; for (const pc of R.pieces) { if (pc.cells) pc.cells = pc.cells.map(q => q.map((v, i) => v + d[i])); else { pc.geo.translate(...d); pc.line.translate(...d); } }   // the cut face sits at the scene origin, so the camera turns about it (EDIT: 0.35 = the section's middle height)
          for (const k of Object.keys(R.anchors)) R.anchors[k] = R.anchors[k].map((v, i) => v + d[i]); }
        for (const pc of R.pieces) {
          if (pc.cells) { addCells(pc); continue; }
          const m = new THREE.Mesh(pc.geo, [mat(pc.layer), capMat(pc.layer)]); m.renderOrder = pc.name === 'surface' ? 6 : 3; m.visible = V.layersOn[pc.layer] !== false; addObj(m, pc.layer); V.hoverables.push(m);
          const e = new THREE.LineSegments(pc.line, edgeMat(pc.layer)); e.visible = m.visible; e.renderOrder = m.renderOrder; addObj(e, pc.layer);
        }
        const by = part.layers || {}, own = k => /^crest/.test(k) ? by.crest : /^surface/.test(k) ? by.surface : /^notochord/.test(k) ? by.notochord : /^endoderm/.test(k) ? by.endoderm : /^sclerotome/.test(k) ? by.sclerotome : part.kind === 'neural' ? by.neural : by.somites;
        for (const [k, p] of Object.entries(R.anchors)) if (own(k)) V.anchors[k] = { layer: own(k), p };
      } else if (part.kind === 'tracer') {
        if (V.trace !== part.id) continue;   // drill-only (spec §5 drill layers): the path is the answer, so never in Try it or stills
        const at = traceAt(S, part.id, V.day); if (!at) continue;
        const tc = at.neuro && neuroCut(S, u); if (tc) { at.x -= tc.x0; at.z -= 0.35; }   // V5c part 2: the same shift as the cut tissue (above)
        const r = (part.radius_mm || 0.006) / u, g = new THREE.Group(); g.position.set(at.x, at.y, at.z);
        const fillM = mat(part.layer).clone(); Object.assign(fillM, { transparent: true, opacity: 1, depthTest: false, depthWrite: false, side: THREE.FrontSide });   // over the tissue: it never hides inside a layer; transparent pass, so it draws after the translucent epiblast (G-Art)
        const ringM = new THREE.MeshBasicMaterial({ color: new THREE.Color(V.T.accent.edge), side: THREE.BackSide, transparent: true, opacity: 1, depthTest: false, depthWrite: false });   // inverted hull = the accent ring (B3: a ring, never a fill)
        const cell = new THREE.Mesh(new THREE.SphereGeometry(1, 20, 14), fillM), ring = new THREE.Mesh(new THREE.SphereGeometry(1, 20, 14), ringM);   // ring width set per frame: 22 % of the cell, at least 2.5 px (G-Art)
        cell.renderOrder = 41; ring.renderOrder = 40; cell.userData.ownMat = ring.userData.ownMat = true; g.add(ring, cell);
        g.userData.noFrame = true; addObj(g, part.layer); V.tracer = { g, ring, r, min: part.min_px || 0 };
        V.anchors['tracer-' + part.id] = { layer: part.layer, p: [at.x, at.y, at.z], tracer: true, in: at.in };
      } else if (part.kind === 'axes') {
        const len = part.length_mm / u, c = new THREE.Color(V.T.guide.edge), z = 0.11;
        const dirs = { cranial: [1, 0, 0], caudal: [-1, 0, 0], left: [0, 1, 0], right: [0, -1, 0], dorsal: [0, 0, 1], ventral: [0, 0, -1] };
        const g = new THREE.Group();
        for (const [k, d] of Object.entries(dirs)) {
          const v = new THREE.Vector3(...d), l = k === 'dorsal' || k === 'ventral' ? len * 0.6 : len;
          const a = new THREE.ArrowHelper(v, new THREE.Vector3(0, 0, z), l, c, l * 0.1, l * 0.05); a.traverse(o => { o.userData.keepGeo = true; o.userData.ownMat = true; }); g.add(a);
          V.anchors['axis-' + k] = { layer: part.layer, p: [d[0] * l * 1.2, d[1] * l * 1.2, z + d[2] * l * 1.2], axis: k };
        }
        V.anchors['axis-o'] = { layer: part.layer, p: [0, 0, z], axis: 'o', len: 1.2 };   // origin: arrows run from here to 1/1.2 of the way to each tip anchor (L1F)
        g.userData.noFrame = true; g.visible = V.layersOn[part.layer] !== false; addObj(g, part.layer);
      } else if (part.kind === 'planes') {
        const s = part.size_mm / u;
        for (const pl of part.planes) {
          const geo = new THREE.PlaneGeometry(s, pl.normal === 'z' ? s * 0.8 : s * 0.6), m = new THREE.Mesh(geo, guideMat(0.16)); m.userData.ownMat = true;
          if (pl.normal === 'x') m.rotation.set(Math.PI / 2, Math.PI / 2, 0);
          else if (pl.normal === 'y') m.rotation.set(Math.PI / 2, 0, 0);
          const dash = { x: [0.12, 0.08], y: null, z: [0.03, 0.05] }[pl.normal];   // each plane its own edge: dashed · solid · dotted (G-Art)
          const lm = dash ? new THREE.LineDashedMaterial({ color: new THREE.Color(V.T.guide.edge), dashSize: dash[0], gapSize: dash[1] }) : new THREE.LineBasicMaterial({ color: new THREE.Color(V.T.guide.edge) });
          const e = new THREE.LineSegments(new THREE.EdgesGeometry(geo), lm); if (dash) e.computeLineDistances(); e.userData.ownMat = true; m.add(e);
          m.renderOrder = 8; m.userData.noFrame = true; m.visible = V.layersOn[pl.layer] !== false; addObj(m, pl.layer);
          const h = s / 2, hv = (pl.normal === 'z' ? s * 0.8 : s * 0.6) / 2;
          V.anchors['plane-' + pl.id] = { layer: pl.layer, p: pl.normal === 'x' ? [0, h * 0.95, -hv * 0.9] : pl.normal === 'y' ? [-h * 0.95, 0, hv * 0.9] : [h * 0.95, -hv * 0.95, 0] };   // own outer corner, away from the crossing
        }
      } else if (part.kind === 'ruler') {
        const len = part.length_mm / u, tick = part.tick_mm / u, [x0, y0] = part.at, g = new THREE.Group();
        const bar = new THREE.Mesh(new THREE.BoxGeometry(len, 0.18, 0.02), guideMat(1)); bar.userData.ownMat = true; bar.position.set(x0 + len / 2, y0, 0); g.add(bar);
        const pts = [];
        for (let i = 0, nT = Math.round(len / tick); i <= nT; i++) { const x = x0 + i * tick, big = i % 5 === 0 ? 0.55 : 0.32; pts.push(x, y0 + 0.09, 0.012, x, y0 + 0.09 + big, 0.012); }
        const tg = new THREE.BufferGeometry(); tg.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3));
        const tl = new THREE.LineSegments(tg, new THREE.LineBasicMaterial({ color: new THREE.Color(V.T.guide.edge) })); tl.userData.ownMat = true; g.add(tl);
        g.visible = V.layersOn[part.layer] !== false; addObj(g, part.layer);
        V.anchors.ruler = { layer: part.layer, p: [x0 + len / 2, y0 - 0.3, 0] };
      }
    }
    if (V.stress) { const k = new THREE.Mesh(V.stress.geo, V.stress.mat); k.position.set(0, 0, -1.2); k.userData.keepGeo = true; addObj(k, '_stress'); }   // opaque, single pass: N test triangles = N drawn
    if (V.scene.debug || V.dbg) {   // I5: world axes + bounding boxes
      const ah = new THREE.AxesHelper(Math.max(2, 0.3 * (V.fitU || 0))); ah.userData.ownMat = true; addObj(ah, '_debug');
      for (const m of V.hoverables) { const b = new THREE.BoxHelper(m, 0xff2bd0); b.userData.ownMat = true; addObj(b, '_debug'); }
    }
    V.dirty = true;
  }
  /* label anchor for a piece: the cut face when the cut reaches it, else the rim facing the camera (spec §7) */
  function anchorFor(pc, D) {
    const zm = (pc.z0 + pc.z1) / 2, xs = pc.poly.map(q => q[0]), ys = pc.poly.map(q => q[1]);
    if (pc.name === 'streak') return [(Math.min(...xs) + Math.max(...xs)) / 2, 0, pc.z1];   // the groove's floor line, seen through the epiblast
    if (pc.name === 'node') return [Math.max(...xs) - 0.02, 0, pc.z1];
    if (D.cutAxis >= 0) {
      const on = pc.poly.filter(q => Math.abs(q[D.cutAxis] - D.cutAt) < 0.02);
      if (on.length >= 2) { const o = 1 - D.cutAxis, vs = on.map(q => q[o]), lo = Math.min(...vs), hi = Math.max(...vs);
        let m = pc.name === 'endoderm' ? lo + 0.7 * (hi - lo) : pc.name === 'epiblast' ? lo + 0.35 * (hi - lo) : (lo + hi) / 2;
        if (pc.name === 'hypoblast') {   // the hypoblast shows only where the endoderm has not replaced it (G-Art: the dot must sit on its own layer)
          const en = D.pieces.find(x => x.name === 'endoderm'), eo = en && en.poly.filter(q => Math.abs(q[D.cutAxis] - D.cutAt) < 0.02).map(q => q[o]);
          if (eo && eo.length >= 2) { const elo = Math.min(...eo), ehi = Math.max(...eo), left = elo - lo, right = hi - ehi; m = right >= left ? (ehi + hi) / 2 : (lo + elo) / 2; }
          else m = lo + 0.78 * (hi - lo);
        }
        return D.cutAxis === 1 ? [m, D.cutAt, zm] : [D.cutAt, m, zm]; }
    }
    if (pc.name === 'epiblast') return [0.28 * D.L, 0.16 * D.L * D.wr, pc.z1];
    const a = THREE.MathUtils.degToRad(V.az), dx = Math.cos(a), dy = Math.sin(a);
    let best = pc.poly[0], bv = -Infinity; for (const q of pc.poly) { const v = q[0] * dx + q[1] * dy + (pc.name === 'endoderm' ? q[0] * 0.35 : pc.name === 'mesoderm' ? -q[0] * 0.25 : 0); if (v > bv) { bv = v; best = q; } }
    return [best[0], best[1], zm];
  }

  const camR = () => Math.max(60, 1.5 * (V.fitU || 0));
  function placeCamera() {
    const a = THREE.MathUtils.degToRad(V.az), e = THREE.MathUtils.degToRad(V.el), R = camR();   // G-Eng V5b: big scenes (sac, 215 units) push the camera out so no orbit clips the near plane
    cam.far = 2 * R + V.fitU;
    const T = V.tgt;   // VPZ (D-136): the camera turns about its target — the scene origin until the learner moves the view
    cam.position.set(T[0] + R * Math.cos(e) * Math.cos(a), T[1] + R * Math.cos(e) * Math.sin(a), T[2] + R * Math.sin(e)); cam.lookAt(T[0], T[1], T[2]);
    const view = V.fitU / V.zoom, asp = V.w / V.h;
    let hh, hw; if (asp >= 1) { hh = view / 2; hw = hh * asp; } else { hw = view / 2; hh = hw / asp; }
    const sh = (V.shift || 0) * 2 * hh;   // drills: move the subject down, below the stamp + notes plate
    const px = (V.pan || 0) * 2 * hw;   // L1F phone framing: + moves the subject left (scene-spec §3 camera.phone.pan)
    cam.left = -hw + px; cam.right = hw + px; cam.top = hh + sh; cam.bottom = -hh + sh; cam.updateProjectionMatrix();
  }
  const pxPerUnit = () => V.h / (cam.top - cam.bottom);
  function project(p) { const v = new THREE.Vector3(...p).project(cam); return { x: (v.x + 1) / 2 * V.w, y: (1 - v.y) / 2 * V.h, z: v.z }; }
  /* screen directions of the body axes, for the gizmo (unit 2D vectors + how much each points at the viewer) */
  function axisDirs() {
    const out = {}, m = cam.matrixWorldInverse;
    for (const [k, d] of Object.entries({ cranial: [1, 0, 0], left: [0, 1, 0], dorsal: [0, 0, 1] })) { const v = new THREE.Vector3(...d).transformDirection(m); out[k] = { x: v.x, y: -v.y, z: v.z }; }
    return out;
  }
  function frame(t) {
    V.raf = 0;
    if (V.cont) { if (V.orbit) { V.az += V.orbit * 16 / 1000 * 12; } V.dirty = true; }
    if (V.dirty && !V.lost) {
      placeCamera(); if (V.tracer) { const ppu = pxPerUnit(), s = Math.max(V.tracer.r, V.tracer.min / ppu); V.tracer.g.scale.setScalar(s); V.tracer.ring.scale.setScalar(Math.max(1.22, 1 + 2.5 / (s * ppu))); }   // at least min_px on screen (the drill adds the part's disclaimer); EDIT: ring 22 % / ≥ 2.5 px
      scaleCells(); scaleMarks(); renderer.render(scene3, cam); V.dirty = false;
      if (V.onFrame) V.onFrame();
      const now = performance.now(); if (V.cont) { if (V.lastT) V.ft.push(now - V.lastT); V.lastT = now; }
    }
    if (V.cont) V.raf = requestAnimationFrame(frame);
  }
  function kick() { V.dirty = true; if (!V.raf) V.raf = requestAnimationFrame(frame); }

  const api = {
    ok: true, three: THREE.REVISION,
    gpu() { try { const gl = renderer.getContext(), d = gl.getExtension('WEBGL_debug_renderer_info'); return d ? gl.getParameter(d.UNMASKED_RENDERER_WEBGL) : 'WebGL'; } catch (_) { return '?'; } },
    setTokens() { const el = stageOf(); if (!el || !el.isConnected || V.lost) return; V.T = readTokens(el); disposeMats();
      renderer.setClearColor(new THREE.Color(V.T.bg)); if (V.scene) build(); kick(); },
    setScene(S, st = {}) {
      V.scene = S; V.front = new Set(S.parts.filter(p => p.kind === 'notochord').flatMap(p => Object.values(p.layers || {}))); V.day = st.day ?? S.start_day ?? S.days[0].day; V.fitU = keyState(S, V.day).fit_mm / S.units.mm_per_unit;
      V.layersOn = { ...(st.layersOn || Object.fromEntries(S.layers.map(l => [l.id, l.on !== false]))) };
      V.cut = { ...(st.cut || S.cut) }; V.opac = { ...(st.opac || {}) }; V.trace = st.trace || null; V.az = st.az ?? S.camera.azimuth_deg; V.el = st.el ?? S.camera.elevation_deg; V.zoom = st.zoom ?? 1; V.tgt = tgtOf(st.tgt);
      disposeMats();
      if (!V.T) api.setTokens(); else build(); kick();
    },
    state() { return { day: V.day, layersOn: { ...V.layersOn }, opac: { ...V.opac }, cut: { ...V.cut }, az: V.az, el: V.el, zoom: V.zoom, tgt: V.tgt.slice(), trace: V.trace }; },
    setTrace(id) { V.trace = id || null; build(); kick(); },   // V3: draw this tracer (a trace drill) or none
    setDay(d) { const K = V.scene.days; V.day = Math.max(K[0].day, Math.min(K[K.length - 1].day, d)); build(); kick(); },
    setOpacity(id, op) { const v = op == null ? null : Math.max(0.05, Math.min(1, +op)); if ((V.opac[id] ?? null) === v) return;   // unchanged: no rebuild (G-Eng r2)
      if (v == null) delete V.opac[id]; else V.opac[id] = v; disposeMats(); build(); kick(); },   // V4: per-layer See-through / Solid (null = the scene's own value)
    setLayer(id, on) { V.layersOn[id] = on; for (const o of V.objs) if (o.userData.layer === id) o.visible = on; if (V.cells.length) build(); kick(); },   // loose cells: a solid skin shown or hidden changes how they are drawn
    setCut(c) { Object.assign(V.cut, c); build(); kick(); },
    view(az, el, zoom) { if (az != null) V.az = az; if (el != null) V.el = Math.max(-89, Math.min(89, el)); if (zoom != null) V.zoom = Math.max(0.35, Math.min(10, zoom)); if (!V.scene || !V.scene.parts.every(p => ['neural', 'somites', 'tracer'].includes(p.kind))) build(); kick(); },   // V5c: those parts look the same from everywhere, so a camera move needs no rebuild
    orbitBy(dAz, dEl) { V.az += dAz; V.el = Math.max(-89, Math.min(89, V.el + dEl)); kick(); api.rebuildSoon(); },
    rebuildSoon() { clearTimeout(V.rb); V.rb = setTimeout(() => { build(); kick(); }, 120); },   // rim-facing anchors follow the camera
    zoomBy(f) { V.zoom = Math.max(0.35, Math.min(10, V.zoom * f)); kick(); },
    zoomLimits: [0.35, 10],   // VPZ: the viewer's zoom-to-point clamps to the same range as zoomBy
    /* VPZ (D-136): move the view. The frustum (camera-plane units, relative to the target) + stage size: the viewer's pure math
       (vzPivot, vzClamp in 13-viewer.js) turns a screen point or a drag into a target move along the camera's right/up axes. */
    frustum() { placeCamera(); return { l: cam.left, r: cam.right, t: cam.top, b: cam.bottom, W: V.w, H: V.h }; },
    moveTarget(du, dv) { if (!du && !dv) return; placeCamera(); cam.updateMatrixWorld(); const rx = new THREE.Vector3().setFromMatrixColumn(cam.matrixWorld, 0), uy = new THREE.Vector3().setFromMatrixColumn(cam.matrixWorld, 1);
      V.tgt = [0, 1, 2].map(i => V.tgt[i] + rx.getComponent(i) * du + uy.getComponent(i) * dv); kick(); },
    setTarget(t) { const n = tgtOf(t); if (n.every((v, i) => v === V.tgt[i])) return; V.tgt = n; kick(); },
    atHome() { return V.tgt.every(v => Math.abs(v) < 1e-6); },
    size: () => [V.w, V.h],
    sync() { placeCamera(); cam.updateMatrixWorld(); },   // CPA: the camera as it is now, before its frame is drawn (labels after a resize)
    resize(w, h) { V.w = Math.max(1, w); V.h = Math.max(1, h); renderer.setSize(V.w, V.h, false); kick(); },
    /* anchors on screen; `hid` = an opaque piece of another layer is in front (a label never points at a hidden structure — G-Art, V2).
       Translucent layers (opacity < 0.6, e.g. the epiblast) never hide what is under them. */
    anchors(occlude = true) { const out = {}, back = new THREE.Vector3(); cam.getWorldDirection(back).negate();
      const occ = !occlude ? [] : V.hoverables.filter(m => m.visible && [].concat(m.material)[0].opacity >= 0.6), rc = new THREE.Raycaster();
      for (const [k, a] of Object.entries(V.anchors)) { const p = new THREE.Vector3(...a.p), o = p.clone().addScaledVector(back, camR());
        rc.set(o, back.clone().negate()); const h = occ.length ? rc.intersectObjects(occ, false)[0] : null;
        out[k] = { ...a, s: project(a.p), hid: !!(h && h.object.userData.layer !== a.layer && h.distance < camR() - 0.03) }; }
      return out; },
    illustrative() { return !!V.scene && illustrative(V.scene, V.day); },   // V5b part 2: the scale bar shows no number (spec §4 `drawn`)
    pxPerMm() { return pxPerUnit() / V.scene.units.mm_per_unit; },
    /* screen box (px) of everything drawn except guides (axes, planes, debug) — drill framing (scene-spec §8a, L1F) */
    screenBox() { placeCamera(); cam.updateMatrixWorld(); const b = new THREE.Box3(), t = new THREE.Box3(); let any = false;
      for (const o of V.objs) { if (!o.visible || o.userData.noFrame || o.userData.layer === '_debug') continue; t.setFromObject(o); if (t.isEmpty()) continue; b.union(t); any = true; }
      if (!any) return null; let l = Infinity, tp = Infinity, r = -Infinity, bt = -Infinity;
      for (const x of [b.min.x, b.max.x]) for (const y of [b.min.y, b.max.y]) for (const z of [b.min.z, b.max.z]) { const q = project([x, y, z]); l = Math.min(l, q.x); r = Math.max(r, q.x); tp = Math.min(tp, q.y); bt = Math.max(bt, q.y); }
      return { l, t: tp, r, b: bt, W: V.w, H: V.h, shift: V.shift || 0, pan: V.pan || 0, zoom: V.zoom }; },
    /* U3b: the model's outline on screen (px) — the convex hull of every visible tissue piece's vertices (no guides, tracer, rings or planes).
       The viewer keeps labels off it, and the layout audit checks labels and framing against it. Cached until the view or the build changes. */
    outline(labels) {   // labels = true: without a `surround` piece (spec §6) — it fills the stage, so its labels and its neighbours' may sit on it
      const c = labels ? 'L' : 'M', k = [V.scene && V.scene.id, V.w, V.h, V.az, V.el, V.zoom, V.tgt.join(','), V.shift || 0, V.pan || 0, V.objs.length, V.day, JSON.stringify(V.layersOn), JSON.stringify(V.cut)].join('|');
      if (V.hullK[c] === k) return V.hull[c]; const P = [], v = new THREE.Vector3();
      placeCamera(); cam.updateMatrixWorld(); root.updateMatrixWorld(true);   // only on a miss (G-Eng r1 #2): the camera matrix is otherwise only set by a render (a first call before any frame gave a stale outline)
      for (const m of V.hoverables) { if (!m.visible || (labels && m.userData.surround)) continue; const pos = m.geometry.attributes.position, step = Math.max(1, Math.floor(pos.count / 400));
        for (let i = 0; i < pos.count; i += step) { v.fromBufferAttribute(pos, i).applyMatrix4(m.matrixWorld).project(cam); P.push([(v.x + 1) / 2 * V.w, (1 - v.y) / 2 * V.h]); } }
      for (const o of V.objs) if (o.isInstancedMesh && o.visible && o.userData.tips) for (let T = o.userData.tips, i = 0, st = Math.max(1, Math.floor(T.length / 300)); i < T.length; i += st) { v.copy(T[i]).project(cam); P.push([(v.x + 1) / 2 * V.w, (1 - v.y) / 2 * V.h]); }   // V5b: villus tips
      V.hullK[c] = k; V.hull[c] = hull2(P); return V.hull[c]; },
    axisDirs, onFrame(f) { V.onFrame = f; }, render: kick,
    pick(x, y) { const r = new THREE.Raycaster(), v = new THREE.Vector2(x / V.w * 2 - 1, -(y / V.h) * 2 + 1); r.setFromCamera(v, cam);
      const hits = r.intersectObjects(V.hoverables.concat(V.objs.filter(o => o.isInstancedMesh && !o.userData.halo)).filter(m => m.visible), false).filter(h => !(h.face && Array.isArray(h.object.material) && h.object.material[h.face.materialIndex] === noCap)), hit = hits.find(h => !h.object.userData.clear) || hits[0]; return hit ? hit.object.userData.layer : null; },
    info() { const i = renderer.info.render; return { triangles: i.triangles, calls: i.calls, dpr: renderer.getPixelRatio(), px: Math.round(V.w * renderer.getPixelRatio()) + '×' + Math.round(V.h * renderer.getPixelRatio()) }; },
    setDebug(on) { V.dbg = on; build(); kick(); },
    /* benchmark (?debug=viewer › Measure): render continuously with a slow orbit; frame times → fps */
    continuous(on, orbitDegPerS = 0) { V.cont = on; V.orbit = orbitDegPerS ? orbitDegPerS / 12 : 0; V.ft = []; V.lastT = 0; kick(); },
    frameTimes() { return V.ft.slice(); },
    setStress(tris) { if (V.stress) { V.stress.geo.dispose(); V.stress.mat.dispose(); V.stress = null; }
      if (tris > 0) { const radial = 16, tub = Math.max(8, Math.round(tris / (2 * radial))); V.stress = { geo: new THREE.TorusKnotGeometry(0.9, 0.22, tub, radial), mat: new THREE.MeshStandardMaterial({ color: 0x8a909c, roughness: 0.6 }), tris: tub * radial * 2 }; }
      build(); kick(); return V.stress ? V.stress.tris : 0; },
    /* a still of any state (drills: frames, folded, rotate target — card-spec §2a): render once at w×h, dpr 1, no labels; the live view is put back; st.cut, if given, must be whole (lnShowState builds it from the scene's cut) — DSC */
    snapshot(st, w, h, decorate) {
      if (!V.scene || V.lost || !V.T) return null;
      const keep = api.state(), kw = V.w, kh = V.h, dpr = renderer.getPixelRatio(), had = Object.keys(V.opac).length, ksh = V.shift, kpn = V.pan;
      if (had) { V.opac = {}; disposeMats(); }   // V4 (G-Eng r2): a still always draws the scene's own opacity, never the learner's See-through / Solid
      V.day = st.day ?? keep.day; V.layersOn = { ...keep.layersOn, ...(st.layersOn || {}) }; V.trace = null;   // a still never draws a marked cell (V3: the path is the answer)
      V.cut = st.cut ? { ...st.cut } : { ...keep.cut };   // DSC: the still's own cut, whole (was inside the comment above since U3b, so stills never drew it; whole so no live slab_mm leaks in — G-Eng r1); restored below
      V.az = st.az ?? keep.az; V.el = st.el ?? keep.el; V.zoom = st.zoom ?? 1; V.tgt = tgtOf(st.tgt); V.shift = 0; V.pan = 0;   // V5e part 2 (G-Art): a still is centred, whatever the live drill's framing; VPZ: a still looks at the scene origin unless its state names a target
      build(); renderer.setPixelRatio(1); renderer.setSize(w, h, false); V.w = w; V.h = h; placeCamera(); scaleCells(); scaleMarks(); renderer.render(scene3, cam);
      const ppm = pxPerUnit() / V.scene.units.mm_per_unit, illus = illustrative(V.scene, V.day);
      let url; if (decorate) { const c2 = document.createElement('canvas'); c2.width = w; c2.height = h; const g = c2.getContext('2d'); g.drawImage(canvas, 0, 0, w, h); decorate(g, { w, h, pxPerMm: ppm, illus }); url = c2.toDataURL('image/png'); }
      else url = canvas.toDataURL('image/png');
      Object.assign(V, { day: keep.day, layersOn: keep.layersOn, cut: keep.cut, az: keep.az, el: keep.el, zoom: keep.zoom, tgt: keep.tgt, shift: ksh, pan: kpn, w: kw, h: kh, trace: keep.trace, opac: keep.opac });
      if (had) disposeMats();
      renderer.setPixelRatio(dpr); renderer.setSize(kw, kh, false); build(); kick();
      return { url, pxPerMm: ppm, w, h };
    },
    lost: () => !!V.lost,
    loseContext(ms = 600) { const x = renderer.getContext().getExtension('WEBGL_lose_context'); if (!x) return false; x.loseContext(); setTimeout(() => x.restoreContext(), ms); return true; },   // ?debug=viewer test
    setShift(f) { if ((V.shift || 0) === f) return; V.shift = f; kick(); },
    setPan(f) { if ((V.pan || 0) === f) return; V.pan = f; kick(); },
    dispose() { cancelAnimationFrame(V.raf); clearTimeout(V.rb); if (V.stress) { V.stress.geo.dispose(); V.stress.mat.dispose(); V.stress = null; } clear(); disposeMats(); renderer.dispose(); try { renderer.forceContextLoss(); } catch (_) {} V.scene = null; },   // Restart 3D: nothing left on the dead context (G-Eng)
  };
  return api;
}
