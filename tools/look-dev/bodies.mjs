// bodies.mjs - the app's own body shapes (scene sc-E06.00.01, `form` tubes) as rings in mm, for Blender (builder "body" in shots.py; S1E08). Owner doc: tools/look-dev/README.md §8.
//   node tools/look-dev/bodies.mjs SCENE.json OUT.json 21,28,35,56      SCENE.json = the scene file with S1E08's own touches (shots.py body_scene() writes it)
//   --debug: tubes and rings per day · --dry-run: work them out, write nothing
// Every day carries a fingerprint (`print`). shots.py holds the accepted ones (BODY_PRINT): if the app's code or the scene file moves these shapes, --check and the render stop until somebody has looked.
// Units mm; x front, y the embryo's left, z head. The app files are only read.
import crypto from 'node:crypto'; import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';

const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const [src, dst, days] = process.argv.slice(2).filter(a => !a.startsWith('--')), flag = f => process.argv.includes(f);
if (!days) { console.error('[bodies] FAILED: usage: bodies.mjs SCENE.json OUT.json 21,28,…'); process.exit(2); }
const E = await import(pathToFileURL(path.join(REPO, 'src/js/14-scene3d.mjs')).href);
const S = JSON.parse(fs.readFileSync(src, 'utf8')), mm = S.units.mm_per_unit, out = {};
for (const day of days.split(',').map(Number)) {
  const st = E.keyState(S, day);
  const d = { turn: st.params.turn || 0, lift: st.params.lift || 0, size_mm: st.size_mm, stage: E.stampOf(S, day)?.stage ?? null,
    tubes: E.formTubes(S, S.parts[0], day).map(t => ({ id: t.id, mirror: t.mirror, size: t.size, anchor: t.anchor,
      rings: E.tubeRings(t.pts, t.across, true).map(r => [...r.c.map(v => v * mm), ...r.n, ...r.w, r.a * mm, r.b * mm]) })) };
  d.print = crypto.createHash('sha256').update(JSON.stringify(d, (k, v) => typeof v === 'number' ? Math.round(v * 1e4) / 1e4 + 0 : v)).digest('hex').slice(0, 16);      // 0.1 µm steps: rounding noise never counts
  out[day] = d;
  if (flag('--debug')) console.log(day, d.print, d.tubes.length, 'tubes', d.tubes.reduce((n, t) => n + t.rings.length, 0), 'rings');
}
if (!flag('--dry-run')) fs.writeFileSync(dst, JSON.stringify(out));
