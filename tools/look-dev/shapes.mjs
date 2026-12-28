// shapes.mjs - the app's own 3D shapes, for Blender (builder "mesoderm" in shots.py; S1E11 N2). Owner doc: tools/look-dev/README.md §7.
//   node tools/look-dev/shapes.mjs OUT.json trunk:18,19.5 back:20 pair9:24     write these states (shots.py calls this once per day it draws)
//   node tools/look-dev/shapes.mjs --check [trunk back pair9]                  are the app's shapes still the ones in shapes/<kind>.json?
//   node tools/look-dev/shapes.mjs --write [trunk back pair9]                  accept the app's present shapes: the look ids of the shots that use them change
//   --dry-run (with --write: only say what would change) · --debug
// Kinds: trunk = sc-E07.01.01 outlines [y, z] · back = sc-E06.01.02, whole view · pair9 = its fixed cut at somite pair 9, moved so that the cut face is at x = 0 on every day (pair 9 shifts along the growing body).
// Units 0.1 mm; x + head, y + left, z + back. The app files are only read.
// The fingerprints in shapes/<kind>.json are in every such shot's look id (render.json `files`): an app change that leaves these shapes alone
// voids no finished shot, and one that moves them stops the render until somebody accepts it with --write.
import crypto from 'node:crypto'; import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url)), REPO = path.resolve(HERE, '../..');
const PROBE = { trunk: [18, 18.5, 19, 19.5, 20], back: [20, 21.5, 23, 24], pair9: [24, 26, 28, 30] };      // EDIT: the days that are fingerprinted (the range the shots use)
const r4 = v => Math.round(v * 1e4) / 1e4, r3 = v => Math.round(v * 1e3) / 1e3 + 0;
const E = await import(pathToFileURL(path.join(REPO, 'src/js/14-scene3d.mjs')).href);
const scene = f => JSON.parse(fs.readFileSync(path.join(REPO, 'content/E/scenes', f + '.json'), 'utf8'));
const T = scene('sc-E07.01.01'), N = scene('sc-E06.01.02');

function trunk(d) {
  return { size: E.keyState(T, d).size_mm, stage: E.stampOf(T, d)?.stage ?? null,
    shapes: E.loftShapes(T, T.parts[0], d).map(q => ({ id: q.id, layer: q.layer, draw: q.draw, mirror: q.mirror, pts: q.pts.map(p => p.map(r4)), anchor: E.loftAnchor(q.pts, q.anchor).map(r4) })) };
}

function neuro(d, atPair9) {
  const st = E.neuroState(N, d), at = atPair9 ? st.pairX(9) : 0, cut = atPair9 ? { x0: at, x1: at + N.cut.slab_mm / N.units.mm_per_unit } : null, pieces = [], anchors = {};
  const move = p => [r4(p[0] - at), r4(p[1]), r4(p[2])];
  for (const part of N.parts) if (part.kind !== 'tracer') {
    const q = E.neuroPieces(N, part, d, cut); for (const k in q.anchors) anchors[k] = move(q.anchors[k]);
    for (const p of q.pieces) pieces.push(p.cells ? { name: p.name, layer: p.layer, cells: p.cells.map(move), r: p.r }
      : { name: p.name, layer: p.layer, pos: [...p.geo.attributes.position.array].map((v, i) => r4(i % 3 ? v : v - at)), idx: [...p.geo.index.array] });
  }
  const s9 = E.somiteAt(st, 9);
  return { size: E.keyState(N, d).size_mm, stage: E.stampOf(N, d)?.stage ?? null, pairs: st.pairs, x0: atPair9 ? 0 : null, anchors, pieces,
    som: Array.from({ length: Math.ceil(st.pairs) }, (_, i) => { const s = E.somiteAt(st, i + 1); return [s.x - at, s.y, s.z, s.rz, s.grow, s.hx].map(r4); }),
    s9: { y: s9.y, z: s9.z, ry: s9.ry, rz: s9.rz } };
}

const make = (kind, d) => kind === 'trunk' ? trunk(d) : kind === 'back' ? neuro(d, false) : kind === 'pair9' ? neuro(d, true) : null;
const print1 = o => crypto.createHash('sha256').update(JSON.stringify(o, (k, v) => typeof v === 'number' ? r3(v) : v)).digest('hex').slice(0, 16);      // 0.1 µm steps: rounding noise never counts
const prints = kind => Object.fromEntries(PROBE[kind].map(d => [String(d), print1(make(kind, d))]));
const file = kind => path.join(HERE, 'shapes', kind + '.json');

function changed(kind) {      // the days whose shapes are no longer the accepted ones
  let old = {}; try { old = JSON.parse(fs.readFileSync(file(kind), 'utf8')).days; } catch { /* none accepted yet */ }
  const now = prints(kind); return { now, days: [...new Set([...Object.keys(old), ...Object.keys(now)])].filter(d => old[d] !== now[d]) };
}

const argv = process.argv.slice(2), flag = f => argv.includes(f), rest = argv.filter(a => !a.startsWith('--'));
const stop = (m, code = 2) => { console.error('[shapes] FAILED: ' + m); process.exit(code); };
if (flag('--check') || flag('--write')) {
  let bad = 0;
  for (const kind of rest.length ? rest : Object.keys(PROBE)) {
    if (!PROBE[kind]) stop(`no kind ${kind} (${Object.keys(PROBE).join(', ')})`);
    const c = changed(kind); bad += c.days.length;
    console.log(`[shapes] ${kind}: ${c.days.length ? 'changed at day ' + c.days.join(', ') : 'as accepted'}`);
    if (flag('--write') && !flag('--dry-run') && c.days.length) {
      fs.mkdirSync(path.dirname(file(kind)), { recursive: true });
      fs.writeFileSync(file(kind), JSON.stringify({ about: 'Fingerprints of the app shapes that tools/look-dev/shapes.mjs hands to Blender. Made by --write, never by hand.', kind, days: c.now }, null, 1) + '\n');
    }
  }
  process.exit(flag('--check') && bad ? 3 : 0);
}
if (rest.length < 2) stop('usage: shapes.mjs OUT.json kind:day,day … · --check · --write');
const out = {};
for (const a of rest.slice(1)) {
  const [kind, days] = a.split(':');
  if (!PROBE[kind] || !days) stop(`${a}: like trunk:18,19.5 (kinds: ${Object.keys(PROBE).join(', ')})`);
  for (const d of days.split(',').map(Number)) {
    if (!(d >= PROBE[kind][0] && d <= PROBE[kind].at(-1))) stop(`${kind} day ${d}: outside the days that are fingerprinted (${PROBE[kind][0]} to ${PROBE[kind].at(-1)}; PROBE)`);
    out[`${kind}_${d}`] = make(kind, d);
  }
}
fs.writeFileSync(rest[0], JSON.stringify(out));
if (flag('--debug')) for (const k in out) console.log(k, (out[k].shapes || out[k].pieces).length, 'pieces');
