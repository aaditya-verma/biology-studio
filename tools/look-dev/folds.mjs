// folds.mjs - the app's own shapes of the folding body, for Blender (builders "fold" and "wall" in shots.py; S1E13, then S1E15 and S1E16). Owner doc: tools/look-dev/README.md §9.
//   node tools/look-dev/folds.mjs OUT.json fold:18,22.5 wall:24       write these days (shots.py calls this once per segment, with every day it draws)
//   node tools/look-dev/folds.mjs --check [fold wall]                 are the shapes still the ones in shapes/<kind>.json?
//   node tools/look-dev/folds.mjs --write [fold wall]                 accept the present shapes: the look ids of the shots that use them change
//   --dry-run (with --write: only say what would change) · --debug
// Kinds: fold = sc-E06.03.01, the midline cut, days 18-35, points [x, z] · wall = sc-E07.01.01, the trunk slice, days 18-28, points [y, z]. shapes.mjs "trunk" (S1E11) is a kind of its own: not touched here.
// Units 0.1 mm; x + head, y + left, z + back. The app files are only read. What is added to the app's shapes: EVEN, GROW, WELD, TIP, APART, SOFT, TUCK and the yolk sac's neck and fade (below).
import crypto from 'node:crypto'; import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url)), REPO = path.resolve(HERE, '../..');
const PROBE = { fold: [18, 19, 19.5, 20, 20.4, 22, 23, 24, 24.4, 26, 28, 31, 35], wall: [18, 19, 19.5, 20, 21, 21.5, 22, 23, 24, 25, 26, 27.5, 28] };      // EDIT: the days that are fingerprinted (first and last = the range)
const GROW = 0.6;               // EDIT: days a part takes to grow in from its first day (the app shows it at once, which would pop in a film). Never seen before that day
const YOLK_FADE = [27, 28];     // EDIT: wall: the yolk sac narrows from day 24 on the edge of the closing gut and fades only over these days, as the gut's edges meet (at day 28 the slice lies above the stalk)
const TUCK = { day: 22, from: 21, to: 24, start: 8, wide: 18, narrow: 0.855, end: 0.88, lift: 0.15, between: [0.1, 0.1] };      // EDIT: wall: the app's day-22 key draws the parietal sheet through the skin; see tuck()
const SEPTUM = 20, HEART = 1.2;      // the septum's first day (as in the scene) · EDIT: days the heart takes to grow in
const SKIP = new Set(['level', 'level-line']);      // the C3-C5 bracket belongs to the app's card, not to the episode
const E = await import(pathToFileURL(path.join(REPO, 'src/js/14-scene3d.mjs')).href);
const scene = f => JSON.parse(fs.readFileSync(path.join(REPO, 'content/E/scenes', f + '.json'), 'utf8'));
const SC = { fold: scene('sc-E06.03.01'), wall: scene('sc-E07.01.01') };
const r4 = v => Math.round(v * 1e4) / 1e4 + 0, r3 = v => Math.round(v * 1e3) / 1e3 + 0, smooth = t => { t = Math.max(0, Math.min(1, t)); return t * t * (3 - 2 * t); };
const middle = P => [0, 1].map(k => P.reduce((n, p) => n + p[k], 0) / P.length);

/* EVEN: the app eases every step between two key days, so a film would stop at days 22, 24 and 28. Same shapes, same key days, an even speed through each key:
   the day asked for is moved inside its step so that the app's own easing gives a curve without stops. Key days stay exactly where they are. */
const PACE = {};
function pace(kind) {
  if (PACE[kind]) return PACE[kind];
  const S = SC[kind], days = S.days.map(d => d.day), at = days.map(d => new Map(E.loftShapes(S, S.parts[0], d).filter(q => q.draw).map(q => [q.id, q.pts])));
  const far = days.slice(1).map((d, i) => { let n = 0, m = 0; for (const [id, P] of at[i]) { const Q = at[i + 1].get(id); if (Q) P.forEach((p, k) => { n += Math.hypot(p[0] - Q[k][0], p[1] - Q[k][1]); m++; }); } return Math.max(n / (m || 1), 1e-6); });
  const v = far.map((f, i) => f / (days[i + 1] - days[i]));      // mean speed of each step
  const key = days.map((_, i) => i === 0 ? v[0] : i === v.length ? v[i - 1] : 2 * v[i - 1] * v[i] / (v[i - 1] + v[i]));
  return PACE[kind] = { days, slope: v.map((s, i) => [Math.min(3, key[i] / s), Math.min(3, key[i + 1] / s)]) };
}
function even(kind, d) {
  const { days, slope } = pace(kind), i = Math.min(days.length - 2, Math.max(0, days.findLastIndex(k => k <= d + 1e-9))), a = days[i], b = days[i + 1], t = (d - a) / (b - a);
  if (t < 1e-9 || t > 1 - 1e-9) return d;
  const [m0, m1] = slope[i], u = (t ** 3 - 2 * t * t + t) * m0 + (3 * t * t - 2 * t ** 3) + (t ** 3 - t * t) * m1;      // the wanted share of the step (monotone: both slopes <= 3)
  return a + (b - a) * (0.5 - Math.sin(Math.asin(1 - 2 * Math.max(0, Math.min(1, u))) / 3));      // undo the app's smoothstep
}

/* WELD: from day 18 to 22 the app's gut lining and yolk sac lining do not quite meet at the head end. Both ends go to the middle between them, the pull fades out along each sheet (share WELD of it); the yolk sac's wall follows. */
const WELD = 0.3;               // EDIT
function weld(all) {
  const P = id => all.find(q => q.id === id)?.pts, tip = L => middle([L[L.length / 2 - 1], L[L.length / 2]]), g = P('gut-front'), y = P('yolk-lining'); if (!g || !y) return all;
  const a = tip(g), b = tip(y), pull = (L, v) => L.map((p, k) => { const i = Math.min(k, L.length - 1 - k) / (L.length / 2 - 1), w = smooth((i - 1 + WELD) / WELD); return [p[0] + v[0] * w, p[1] + v[1] * w]; });
  const half = [(b[0] - a[0]) / 2, (b[1] - a[1]) / 2], back = [-half[0], -half[1]];
  return all.map(q => q.id === 'gut-front' ? { ...q, pts: pull(q.pts, half) } : q.id === 'yolk-lining' || q.id === 'yolk-wall' ? { ...q, pts: pull(q.pts, back) } : q);
}

/* TIP: between yolk sac and connecting stalk the yolk sac lining runs on into the allantois (one lining); the app's two ends lie side by side. Both go to the middle between them (share .lining, .allantois of each sheet);
   the grey sheets behind them end short of it, inside the turn: cut back along their own line by .short x the lining's width ([day, share], further back once the turn is a hairpin). */
const TIP = { lining: 0.12, allantois: 0.3, short: [[18, 1.1], [22, 1.1], [24, 3], [28, 4.5], [35, 8]] };      // EDIT
function turn(all, d) {
  const P = id => all.find(q => q.id === id)?.pts, y = P('yolk-lining'), a = P('allantois'); if (!y || !a) return all;
  const at = (L, k) => middle([L[k], L[L.length - 1 - k]]), h = a.length / 2, c = middle([at(y, 0), at(a, h - 1)]), wide = Math.hypot(y[0][0] - y[y.length - 1][0], y[0][1] - y[y.length - 1][1]);
  const pull = (L, share, far, to) => { const H = L.length / 2, e = at(L, far ? H - 1 : 0); return L.map((p, k) => { const i = Math.min(k, L.length - 1 - k) / (H - 1), w = smooth(1 - (far ? 1 - i : i) / share); return [p[0] + (to[0] - e[0]) * w, p[1] + (to[1] - e[1]) * w]; }); };
  const j = Math.max(1, TIP.short.findIndex(q => q[0] >= d)), [[d0, s0], [d1, s1]] = [TIP.short[j - 1], TIP.short[j]], short = (s0 + (s1 - s0) * smooth((d - d0) / (d1 - d0))) * wide;
  const cut = L => { const H = L.length / 2; let u = 0, left = short; for (; u < H - 2; u++) { const p = at(L, u), q = at(L, u + 1), n = Math.hypot(q[0] - p[0], q[1] - p[1]); if (n >= left) { u += left / n; break; } left -= n; }
    const get = (k, x) => { const i = Math.min(H - 2, Math.floor(x)), f = x - i, m = k < H ? n => n : n => L.length - 1 - n; return [0, 1].map(c => L[m(i)][c] + f * (L[m(i + 1)][c] - L[m(i)][c])); };
    return L.map((p, k) => get(k, u + (H - 1 - u) * Math.min(k, L.length - 1 - k) / (H - 1))); };
  return all.map(q => q.id === 'yolk-lining' ? { ...q, pts: pull(q.pts, TIP.lining, false, c) } : q.id === 'allantois' ? { ...q, pts: pull(q.pts, TIP.allantois, true, c) }
    : q.id === 'yolk-wall' || q.id === 'stalk' ? { ...q, pts: cut(q.pts) } : q);
}

/* APART: from day 28 on the yolk stalk's lining and the allantois hang side by side and touch: one line with a free end. The allantois and the connecting stalk around it move away from the yolk stalk, toward the tail
   (.shift x the lining's width, below the turn, over .over widths), and the allantois ends higher (.keep of each arm, along its own line; its blind end follows). Their shared end, which
   ran on past the branch as a loose tip, is cut back by .tip widths, so both make one round turn. All of it grows in over .days. */
const APART = { days: [26, 31], shift: 1.6, over: 5, keep: 0.72, tip: 4 };      // EDIT
function apart(all, d) {
  const t = smooth((d - APART.days[0]) / (APART.days[1] - APART.days[0])), Y = all.find(q => q.id === 'yolk-lining'), A = all.find(q => q.id === 'allantois'); if (!Y || !A || t <= 0) return all;
  const at = (L, k) => middle([L[k], L[L.length - 1 - k]]), cutBy = APART.tip * t * Math.hypot(Y.pts[0][0] - Y.pts[Y.pts.length - 1][0], Y.pts[0][1] - Y.pts[Y.pts.length - 1][1]);
  const trim = (L, far, over) => { const H = L.length / 2, idx = i => far ? H - 1 - i : i; let u = 0, left = cutBy; for (; u < over; u++) { const p = at(L, idx(u)), q = at(L, idx(u + 1)), n = Math.hypot(q[0] - p[0], q[1] - p[1]); if (n >= left) { u += left / n; break; } left -= n; }
    return L.map((p, k) => { const near = k < H, i = idx(near ? k : L.length - 1 - k); if (i >= over) return p; const x = u + (over - u) * i / over, j = Math.min(over - 1, Math.floor(x)), g = n => L[near ? idx(n) : L.length - 1 - idx(n)]; return [0, 1].map(c => g(j)[c] + (x - j) * (g(j + 1)[c] - g(j)[c])); }); };
  const pull = (L, far, to, n) => { const H = L.length / 2, e = at(L, far ? H - 1 : 0); return L.map((p, k) => { const i = Math.min(k, L.length - 1 - k), w = smooth(1 - (far ? H - 1 - i : i) / n); return [p[0] + (to[0] - e[0]) * w, p[1] + (to[1] - e[1]) * w]; }); };
  const y1 = trim(Y.pts, false, 24), a1 = trim(A.pts, true, 10), c = middle([at(y1, 0), at(a1, a1.length / 2 - 1)]);
  return apart2(all.map(q => q === Y ? { ...q, pts: pull(y1, false, c, 6) } : q === A ? { ...q, pts: pull(a1, true, c, 6) } : q), t);
}
function apart2(all, t) {
  const P = id => all.find(q => q.id === id).pts, y = P('yolk-lining'), a = P('allantois');
  const H = a.length / 2, n = y.length, wide = Math.hypot(y[0][0] - y[n - 1][0], y[0][1] - y[n - 1][1]), top = middle([a[H - 1], a[H]])[1];
  const keep = 1 - (1 - APART.keep) * t, b0 = 13, b1 = 19;      // of the 33 points along it: the two arms end at b0 and b1, between them the blind end
  const along = (T, from, to, more = 1) => { const I = [], L = [0]; for (let k = from; ; k += Math.sign(to - from)) { I.push(T[k]); if (k === to) break; } for (let j = 1; j < I.length; j++) L.push(L[j - 1] + Math.hypot(I[j][0] - I[j - 1][0], I[j][1] - I[j - 1][1]));
    return I.map((_, j) => { const x = L[j] * keep * (1 - (1 - more) * t); let m = 1; while (m < I.length - 1 && L[m] < x) m++; const f = (x - L[m - 1]) / (L[m] - L[m - 1]); return [0, 1].map(c => I[m - 1][c] + f * (I[m][c] - I[m - 1][c])); }); };
  const short = T => { const A = along(T, 0, b0), B = along(T, H - 1, b1).reverse(), v = [0, 1].map(c => A[b0][c] - T[b0][c]), w = [0, 1].map(c => B[0][c] - T[b1][c]);
    return T.map((p, k) => k <= b0 ? A[k] : k >= b1 ? B[k - b1] : p.map((x, c) => x + v[c] + (w[c] - v[c]) * (k - b0) / (b1 - b0))); };
  const pocket = L => { const A = along(L, 54, 67, 0.94), B = along(L, L.length - 1, 69, 0.94).reverse(), low = [0, 1].map(c => (A[13][c] - L[67][c] + B[0][c] - L[69][c]) / 2);      // the hollow of the stalk (points 54 to 79) closes behind the blind end
    return L.map((p, k) => k < 54 ? p : k <= 67 ? A[k - 54] : k === 68 ? [p[0] + low[0], p[1] + low[1]] : B[k - 69]); };
  const back = a.slice(H).reverse(), move = L => L.map(([x, z]) => [x - APART.shift * t * wide * smooth((top - z) / (APART.over * wide)), z]);
  return all.map(q => q.id === 'allantois' ? { ...q, pts: move([...short(a.slice(0, H)), ...short(back).reverse()]) } : q.id === 'stalk' ? { ...q, pts: move(pocket(q.pts)) } : q);
}

/* SOFT: the tail end of the gut's back wall turns twice by 45 to 60 degrees within three points and shows as an angle when it is lit. Its first .steps steps get .n points each on a smooth line through the same points,
   so it bulges out over the mesoderm behind it and never leaves a slit. */
const SOFT = { steps: 5, n: 4 };      // EDIT
function soft(all) {
  const round = T => T.flatMap((p, k) => { if (k >= SOFT.steps) return [p]; const a = T[k - 1] ?? [2 * p[0] - T[1][0], 2 * p[1] - T[1][1]], b = T[k + 1], c = T[k + 2], q = (u, v) => Math.sqrt(Math.hypot(v[0] - u[0], v[1] - u[1])) || 1e-6, t1 = q(a, p), t2 = t1 + q(p, b), t3 = t2 + q(b, c);
    return Array.from({ length: SOFT.n }, (_, j) => { const t = t1 + (t2 - t1) * j / SOFT.n, mix = (u, v, x, y) => [0, 1].map(i => (u[i] * (y - t) + v[i] * (t - x)) / (y - x)), A = mix(a, p, 0, t1), B = mix(p, b, t1, t2), C = mix(b, c, t2, t3); return mix(mix(A, B, 0, t2), mix(B, C, t1, t3), t1, t2); }); });
  return all.map(q => { if (q.id !== 'gut-back') return q; const H = q.pts.length / 2; return { ...q, was: q.pts, pts: [...round(q.pts.slice(0, H)), ...round(q.pts.slice(H).reverse()).reverse()] }; });
}

/* RIM: up to day 20 the app leaves the head-end rim open between skin and gut lining (R06 CS9: this space is closed to the outside). Plain mesoderm fills it: from the end of the gut's mesoderm along the gut lining to its end,
   across to the chest wall and back along it. Same 30 points in the same order as the septum, which takes its place from its first day and reaches the app's shape at RIM_DONE. */
const RIM_DONE = 22;            // EDIT
function rim(all) {
  const P = id => all.find(q => q.id === id).pts, g = P('gut-front'), m = P('gut-meso'), c = P('chest-wall'), h = g.length / 2, n = c.length / 2, far = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
  const along = (L, u) => { const x = Math.max(0, Math.min(L.length - 1, u)), i = Math.min(L.length - 2, Math.floor(x)), t = x - i; return [0, 1].map(k => L[i][k] + t * (L[i + 1][k] - L[i][k])); };
  const gut = g.slice(0, h).reverse(), wall = c.slice(n), end = m[m.length / 2 - 1];      // both from the rim inwards, on the faces that look at each other
  let near = 0, best = 1e9; for (let u = 0; u <= h * 0.6; u += 0.05) { const f = far(along(gut, u), end); if (f < best) { best = f; near = u; } }
  const back = near / (h - 1) * (n - 1), a = along(gut, near), b = along(wall, back);
  return Array.from({ length: 30 }, (_, i) => i <= 11 ? along(gut, near * i / 11) : i < 18 ? [0, 1].map(k => a[k] + (b[k] - a[k]) * (i - 11) / 7) : along(wall, back * (29 - i) / 11));
}

function fold(d) {
  const S = SC.fold, part = S.parts[0], e = even('fold', d), k = E.keyState(S, e), defs = new Map(part.outlines.map(o => [o.id, o])), out = [];
  const raw = apart(turn(weld(E.loftShapes(S, part, e)), d), d), all = soft(raw), gut = raw.filter(q => /^gut-/.test(q.id)).flatMap(q => q.pts), place = id => part.outlines.findIndex(o => o.id === id), plug = d < RIM_DONE ? rim(raw) : null;
  const wallOfGut = all.find(q => q.id === 'gut-meso').pts;
  if (d < SEPTUM) out.push({ id: 'rim', layer: 'mesoderm', draw: true, band: false, order: place('septum'), pts: plug.map(p => p.map(r4)), anchor: middle(plug).map(r4) });
  all.forEach(q => {
    if (SKIP.has(q.id) || (q.id === 'septum' && d < SEPTUM)) return;
    const order = place(q.id), o = defs.get(q.id), born = o.days ? o.days[0] : -1, g = q.draw && born > S.days[0].day ? smooth((d - born) / (q.id === 'heart' ? HEART : GROW)) : 1;
    let P = q.pts;
    if (q.id === 'septum') { if (plug) { const w = smooth((d - SEPTUM) / (RIM_DONE - SEPTUM)); P = P.map((p, i) => [0, 1].map(k => plug[i][k] + w * (p[k] - plug[i][k]))); } }
    else if (g <= 0.01) return;
    else if (g < 1) {      // a bud grows out of the gut lining, the heart out of the gut's wall, any other part from its middle
      const c = middle(P), bud = /^(liver|lung|pancreas|heart)/.test(q.id), r = bud ? (q.id === 'heart' ? wallOfGut : gut).reduce((m, p) => Math.hypot(p[0] - c[0], p[1] - c[1]) < Math.hypot(m[0] - c[0], m[1] - c[1]) ? p : m) : c;
      P = P.map(p => [r[0] + g * (p[0] - r[0]), r[1] + g * (p[1] - r[1])]);
    }
    out.push({ id: q.id, layer: q.layer, draw: q.draw, band: !!o.band, order, pts: P.map(p => p.map(r4)), anchor: E.loftAnchor(q.was ?? P, q.anchor).map(r4) });      // .was: SOFT adds points, an anchor counts them
  });
  return { size: r4(k.size_mm), stage: E.stampOf(S, d)?.stage ?? null, fit: r4(k.fit_mm), thick: r4(k.params.thick / S.units.mm_per_unit), shapes: out };
}

/* TUCK: the parietal sheet of the app's day-22 key, moved to just under the skin: from point `start` to `wide` along the sheet it narrows to x `narrow`, at its free edge it is x `end` wide and `lift` higher.
   The two neighbour keys (from, to) stay as they are and the app's own easing carries the change between them, so nothing jumps. The thickness stays.
   On the way from day 21 to 22 the skin folds down past the sheet's edge: there the sheet is also drawn in and lowered, most at half way (`between`: share of x, 0.1 mm). */
function tuck(P, e) {
  const share = e < TUCK.day ? smooth((e - TUCK.from) / (TUCK.day - TUCK.from)) : 1 - smooth((e - TUCK.day) / (TUCK.to - TUCK.day)), n = P.length, last = n / 2 - 1, mid = e < TUCK.day ? smooth(4 * (e - TUCK.from) * (TUCK.day - e) / (TUCK.day - TUCK.from) ** 2) : 0;
  return P.map((p, k) => {
    const i = Math.min(k, n - 1 - k), y = (P[i][0] + P[n - 1 - i][0]) / 2, w = smooth((i - TUCK.wide) / (last - TUCK.wide));
    const r = smooth((i - TUCK.start) / 10), f = 1 - (1 - TUCK.narrow) * smooth((i - TUCK.start) / (TUCK.wide - TUCK.start)) + (TUCK.end - TUCK.narrow) * w;
    return [p[0] + share * y * (f - 1) - mid * TUCK.between[0] * r * y, p[1] + share * TUCK.lift * w - mid * TUCK.between[1] * r];
  });
}

function wall(d) {
  const S = SC.wall, part = S.parts[0], e = even('wall', d), k = E.keyState(S, e), out = [];
  const pack = (q, P, fade = 1) => out.push({ id: q.id, layer: q.layer, draw: q.draw, mirror: q.mirror, fade: r4(fade), pts: P.map(p => p.map(r4)), anchor: E.loftAnchor(P, q.anchor).map(r4) });
  const now = E.loftShapes(S, part, e);
  for (const q of now) {
    if (q.id === 'parietal' && e > TUCK.from && e < TUCK.to) { pack(q, tuck(q.pts, e)); continue; }
    if (q.id !== 'yolk' || d <= 24) { pack(q, q.pts); continue; }
    const fade = 1 - smooth((d - YOLK_FADE[0]) / (YOLK_FADE[1] - YOLK_FADE[0])); if (fade <= 0.01) continue;
    // after day 24 the app shrinks the yolk sac to a point; here it keeps its day-24 shape, it narrows with the neck, which stays on the edge of the closing gut, and it fades
    const at24 = E.loftShapes(S, part, 24), Y = at24.find(x => x.id === 'yolk').pts, tip = L => { const P = L.find(x => x.id === 'endoderm').pts, h = P.length / 2; return middle([P[h - 1], P[h]]); };
    const a = tip(at24), b = tip(now), low = Math.min(...Y.map(p => p[1])), top = Math.max(...Y.map(p => p[1]));
    pack(q, Y.map(([y, z]) => { const w = smooth((z - low) / (top - low)); return [y * b[0] / a[0], z + w * (b[1] - a[1])]; }), fade);
  }
  return { size: r4(k.size_mm), stage: E.stampOf(S, d)?.stage ?? null, fit: r4(k.fit_mm), shapes: out };
}

const make = (kind, d) => kind === 'fold' ? fold(d) : wall(d);
const print1 = o => crypto.createHash('sha256').update(JSON.stringify(o, (k, v) => typeof v === 'number' ? r3(v) : v)).digest('hex').slice(0, 16);      // 0.1 µm steps: rounding noise never counts
const file = kind => path.join(HERE, 'shapes', kind + '.json');
function changed(kind) {      // the days whose shapes are no longer the accepted ones
  let old = {}; try { old = JSON.parse(fs.readFileSync(file(kind), 'utf8')).days; } catch { /* none accepted yet */ }
  const now = Object.fromEntries(PROBE[kind].map(d => [String(d), print1(make(kind, d))])); return { now, days: [...new Set([...Object.keys(old), ...Object.keys(now)])].filter(d => old[d] !== now[d]) };
}

const argv = process.argv.slice(2), flag = f => argv.includes(f), rest = argv.filter(a => !a.startsWith('--'));
const stop = (m, code = 2) => { console.error('[folds] FAILED: ' + m); process.exit(code); };
if (flag('--check') || flag('--write')) {
  let bad = 0;
  for (const kind of rest.length ? rest : Object.keys(PROBE)) {
    if (!PROBE[kind]) stop(`no kind ${kind} (${Object.keys(PROBE).join(', ')})`);
    const c = changed(kind); bad += c.days.length;
    console.log(`[folds] ${kind}: ${c.days.length ? 'changed at day ' + c.days.join(', ') : 'as accepted'}`);
    if (flag('--write') && !flag('--dry-run') && c.days.length)
      fs.writeFileSync(file(kind), JSON.stringify({ about: 'Fingerprints of the app shapes that tools/look-dev/folds.mjs hands to Blender. Made by --write, never by hand.', kind, days: c.now }, null, 1) + '\n');
  }
  process.exit(flag('--check') && bad ? 3 : 0);
}
if (rest.length < 2) stop('usage: folds.mjs OUT.json kind:day,day … · --check · --write');
const out = {};
for (const a of rest.slice(1)) {
  const [kind, days] = a.split(':');
  if (!PROBE[kind] || !days) stop(`${a}: like fold:18,22.5 (kinds: ${Object.keys(PROBE).join(', ')})`);
  for (const d of days.split(',').map(Number)) {
    if (!(d >= PROBE[kind][0] && d <= PROBE[kind].at(-1))) stop(`${kind} day ${d}: outside ${PROBE[kind][0]} to ${PROBE[kind].at(-1)}`);
    out[`${kind}_${d}`] = make(kind, d);
  }
}
fs.writeFileSync(rest[0], JSON.stringify(out));
if (flag('--debug')) for (const k in out) console.log(k, out[k].shapes.length, 'shapes, frame', out[k].fit, 'mm');
