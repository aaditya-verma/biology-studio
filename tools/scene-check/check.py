#!/usr/bin/env python3
"""Biology Studio — scene-check (RULES C3): every scene file passes before it ships.

Checks content/<book>/scenes/*.json against docs/scene-spec.md (the only definition of the format, C2):
ids + file names + index, required fields, day keys (ascending; stage + size + cite + mark on each), layer tokens only
(no colour values anywhere — B3), parts/labels point at real layers, labels <= 3 words (D8), facts cited + marked (B1, B7),
disclaimers present (B2), cards exist in the K1 map, stamp size vs geometry (scale bar honesty, +-15 %), debug off (I5),
stills days inside the range (C11). V5a (D-125, D-130): `loft` parts (outline keys, equal point counts, simple polygons at every key and halfway,
section width vs stamp in a scene with no disc), fetal keys (stage null + week), at most 8 toggle layers; V5a part 2 (D-125 f): a tracer in a loft scene rides a loft outline (present on every
sampled day). V3 (D-075): `tracer` parts — a marked cell's path keyed by day; the path must sit inside the disc and
never run ahead of the tissue (sampled every 0.05 day against the same geometry as src/js/14-scene3d.mjs: outline, delays, sheet spread).

Run from the repo root:  python tools/scene-check/check.py [--only sc-E00.01.04] [--preview] [--debug] [--dry-run] [--book E] [--selftest]
  --preview  skip the map.json card lookup (fast)    --debug  print every check    --dry-run  list what would be checked
  --selftest broken copies of a real scene must each fail with the right message (CI)
Exit code 1 on any error. Writes out/scene-check/report.md. Owner doc: docs/scene-spec.md §9. EDIT: allowed values below.
"""
import argparse, json, math, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import form   # V5e: the form part's tubes (mirror of formTubes / tubeRings)  # noqa: E402
import curved   # V5d: the curved loft's path maths (mirror of pathAt / curvedShapes in 14-scene3d.mjs)  # noqa: E402
for _f in (sys.stdout, sys.stderr):   # Windows consoles default to cp1252; output prints → − ✔
    if hasattr(_f, "reconfigure"): _f.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[2]
# EDIT: allowed values (keep in step with docs/scene-spec.md)
TOKENS = {"epi", "hypo", "ecto", "meso", "endo", "crest", "ctx", "guide"}   # no "accent": never a fill (B3) — use "ring": true (D-036)
MARKS = {"✔✔", "✔", "⚑", "✚", "≈"}
KINDS = {"disc", "notochord", "axes", "planes", "ruler", "tracer", "loft", "sac", "villi", "neural", "somites", "mark", "form", "levels"}   # V5b: sac + villi; V5c: neural + somites; V5d: mark; V5e: form + levels
SAC_SIZE = (0.7, 1.3)   # V5b: the `size: true` outline's longest extent / stamp size (spec §9)
VILLI_TREE_MAX, VILLI_TRIS = 500, {"tuft": 60, "tree": 152}   # V5b part 2: trees per part; triangles per instance (treeGeo / tuftGeo in 14-scene3d.mjs)
VILLI_TRI_MAX = 120000   # all villi parts together at the densest key (H8: 150k scene cap)
SHADES, SEG_PATTERNS = {"light", "dark"}, {"rings", "bars", "hatch", "speck", "dots"}   # spec §5 (lines, cross, wave belong to maternal tissue and blood)
VILLI_MAX = 1200   # V5b: tufts per villi part at the densest key (H8: ≈ 60 triangles each → ≤ 72k; G-Eng)
SEGMENTS_FILE = ROOT / "content" / "E" / "segments.json"
LOFT_PATHS = {"straight", "curved"}   # curved = V5d (check_curved)
CURVED_SIZE = (0.85, 1.15)   # V5d: longest extent of a curved loft's `size: true` outlines / stamp size at every key (spec §9)
FORM_SIZE = (0.88, 1.12)   # V5e: longest extent of a form's `size: true` tubes / stamp size, at every key and halfway between (spec §9)
FORM_TRI_MAX = 120000   # V5e: triangles of all form tubes (H8: 150k scene cap)
LOFT_FIELDS = {"id", "layer", "keys", "cap", "surround", "rise_mm", "rim_mm", "days", "step", "fuse", "mirror", "draw", "anchor"}   # V5e: fields of a straight loft's outline (spec §6)
LEVELS_MAX = 40   # V5e: names on a levels ladder
CURVED_STEP = 0.1   # V5d: how finely the eased shapes between two keys are sampled
MAX_TOGGLE_LAYERS = 8   # D-125 g (D-113 Layers sheet on a phone)
LOFT_SECTION = (0.15, 1.15)   # section width / stamp size allowed in a scene with no disc (spec §9)
TRACE_IN = {"epiblast", "streak", "mesoderm", "endoderm"}   # EDIT (V3): where a marked cell can be (spec §6 tracer)
TRACE_NEURO = ["tube-roof", "beside-tube", "somite-front"]   # EDIT (V5c part 2): places in a neural scene, in the order of the ventral route — mirror of TRACE_NEURO in src/js/14-scene3d.mjs
TRACE_STEP = 0.05   # days between path samples
DISC_PIECES = {"epiblast", "hypoblast", "mesoderm", "endoderm", "streak", "node"}
PARAMS = {"length_units": (1e-6, 1e4), "width_ratio": (0.05, 1), "pear": (0, 0.6), "tip_frac": (0, 1), "meso": (0, 1), "endo": (0, 1),
          "streak_scale": (0.5, 4), "noto": (0, 1), "noto_plate": (0, 1), "noto_rod": (0, 1),
          "turn": (-180, 180), "lift": (-1, 1), "level": (0, 40)}   # V5e: form (degrees, body lengths) + levels (index in `names`)   # EDIT: allowed ranges (spec §6)
NOTO_PIECES = {"notochord", "prechordal"}
NOTO_ANCHORS = {"noto-cord", "noto-plate", "notochord", "prechordal"}
ID_RE = re.compile(r"^sc-(?:[A-Z]\d\d\.\d\d\.\d\d|S\d+E\d\d-\d\d)$")
HEX_RE = re.compile(r"#[0-9a-fA-F]{3}(?:[0-9a-fA-F]{3})?(?:[0-9a-fA-F]{2})?\b")
SIZE_TOL = 0.15


# ---------- geometry mirror of src/js/14-scene3d.mjs (keyState, delayed, outline, scaleFrom) — for tracer paths (V3) ----------
def _smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def _lerp(a, b, t):
    return a + (b - a) * t


def _segs_cross(a, b, c, d):
    def o(p, q, r):
        v = (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
        return 0 if abs(v) < 1e-12 else (1 if v > 0 else -1)
    return o(a, b, c) * o(a, b, d) < 0 and o(c, d, a) * o(c, d, b) < 0


def simple_polygon(P):
    """True if no two non-neighbouring edges of the closed polygon cross (the loft cap triangulation needs it)."""
    n = len(P)
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            if _segs_cross(a, b, P[j], P[(j + 1) % n]):
                return False
    return True


def js_day(x):
    """The day as the engine writes it with String(k.day): 18 → "18", 15.5 → "15.5" (G-Eng: one key format for the check and the engine)."""
    return str(int(x)) if float(x) == int(x) else repr(float(x))


def simple_fast(P):
    """simple_polygon() for long outlines: edges sorted by their left end, only overlapping ones compared."""
    n = len(P)
    E = sorted((min(P[i][0], P[(i + 1) % n][0]), max(P[i][0], P[(i + 1) % n][0]), min(P[i][1], P[(i + 1) % n][1]), max(P[i][1], P[(i + 1) % n][1]), i) for i in range(n))
    for x, (a0, a1, b0, b1, i) in enumerate(E):
        for c0, c1, d0, d1, j in E[x + 1:]:
            if c0 > a1:
                break
            if d0 > b1 or d1 < b0 or (i - j) % n in (1, n - 1):
                continue
            if _segs_cross(P[i], P[(i + 1) % n], P[j], P[(j + 1) % n]):
                return False
    return True


def check_curved(S, p, layer_ids, drill_layers, other_anchors, err, say):
    """V5d: a loft on a `curved` path (spec §6 › curved path): bends, body-frame / world outlines, day ranges, ride weights, eased shapes simple, size vs stamp."""
    K, num = S["days"], lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
    kdays = [k["day"] for k in K if num(k.get("day"))]
    path, n0 = p.get("path") or {}, []
    E = lambda m: (n0.append(1), err(m))
    # shapes of the data first: anything malformed stops here with an error, never a traceback (G-Eng)
    outs, ok_val = p.get("outlines"), lambda v: num(v) or (isinstance(v, str) and v)
    if not isinstance(outs, list) or not outs or any(not isinstance(o, dict) or not isinstance(o.get("id"), str) or not isinstance(o.get("layer"), str) or not isinstance(o.get("keys"), dict) for o in outs):
        E("loft: a curved path needs outlines [{id, layer, keys: {day: points}, …}]"); return set()
    if not ok_val(path.get("length_mm")) or any(isinstance(b, dict) and not all(map(ok_val, b.values())) for b in (path["bends"] if isinstance(path.get("bends"), list) else [])):
        E("loft: curved path values must be finite numbers or param names"); return {o["id"] for o in outs}
    for extra in sorted((set(path) - {"kind", "length_mm", "bends"}) | (set(p) - {"kind", "path", "outlines"})):
        E(f"loft: field `{extra}` not on a curved path")
    B = path.get("bends")
    if not isinstance(B, list) or not B or any(not isinstance(b, dict) or set(b) != {"deg", "from", "to"} for b in B):
        E("loft: a curved path needs bends [{deg, from, to}]"); B = []
    names = ["s_tail", "s_head"] + [v for b in B for v in b.values() if isinstance(v, str)] + ([path["length_mm"]] if isinstance(path.get("length_mm"), str) else [])
    cur = {}
    for kk in K:
        cur.update(kk.get("params") or {})
        miss = sorted({v for v in names if not num(cur.get(v))})
        if miss:
            E(f"day {kk.get('day')}: curved path param(s) {', '.join(miss)} missing or not numbers"); continue
        for v in ("off_x", "off_z"):
            if v in cur and not num(cur[v]):
                E(f"day {kk.get('day')}: {v} must be a number")
        if not cur["s_tail"] < 0 < cur["s_head"]:
            E(f"day {kk.get('day')}: s_tail < 0 < s_head needed")
        for b in B:
            if not curved.num(cur, b["from"]) < curved.num(cur, b["to"]):
                E(f"day {kk.get('day')}: bend `{b['deg']}`: from must lie before to")
        if not curved.num(cur, path.get("length_mm") or 0) > 0:
            E(f"day {kk.get('day')}: loft: path.length_mm must be > 0 (a number or a param)")
    ids = []
    for ol in p.get("outlines") or []:
        oid, band, ride = ol.get("id"), ol.get("band") is True, ol.get("ride")
        ids.append(oid)
        bad = sorted(set(ol) - {"id", "layer", "band", "space", "ride", "days", "draw", "anchor", "size", "keys"})
        if bad:
            E(f"loft outline `{oid}`: field(s) {', '.join(bad)} not on a curved path")
        if not re.match(r"^[a-z][a-z0-9-]*$", str(oid)):
            E(f"loft outline `{oid}`: id must be lower-case letters, digits, dashes")
        if oid in other_anchors:
            E(f"loft outline `{oid}`: id clashes with another anchor")
        if ol.get("layer") not in layer_ids:
            E(f"loft outline `{oid}`: layer `{ol.get('layer')}` not in layers")
        if ol.get("layer") in drill_layers:
            E(f"loft outline `{oid}`: drill-only layer `{ol.get('layer')}`")
        for f in ("band", "space", "draw", "size"):
            if f in ol and not isinstance(ol[f], bool):
                E(f"loft outline `{oid}`: {f} must be true/false")
        an = ol.get("anchor", "centroid")
        if not (an == "centroid" or (num(an) and 0 <= an <= 1)):
            E(f"loft outline `{oid}`: anchor must be \"centroid\" or 0–1")
        dd = ol.get("days")
        if dd is not None and not (isinstance(dd, list) and len(dd) == 2 and all(map(num, dd)) and kdays[0] <= dd[0] < dd[1] <= kdays[-1]):
            E(f"loft outline `{oid}`: days [from, to] must lie inside the scene's days")
        counts = set()
        for d, P in (ol.get("keys") or {}).items():
            if d not in [js_day(k) for k in kdays]:
                E(f"loft outline `{oid}`: key day {d} is not a scene key day (written as the engine reads it)")
            if P is None:
                continue
            if not (isinstance(P, list) and len(P) >= (2 if band else 3) and all(isinstance(q, list) and len(q) == (3 if band else 2) and all(map(num, q)) for q in P)):
                E(f"loft outline `{oid}` day {d}: points must be {'≥ 2 [a, b, half-thickness]' if band else '≥ 3 [a, b]'} numbers"); continue
            if band and any(q[2] <= 0 for q in P):
                E(f"loft outline `{oid}` day {d}: a band's half-thickness must be > 0")
            counts.add(len(P))
            if len({tuple(q[:2]) for q in P}) < (2 if band else 3):
                E(f"loft outline `{oid}` day {d}: its points are all one place (no shape)")
        if len(counts) > 1:
            E(f"loft outline `{oid}`: point counts differ between keys {sorted(counts)} (spec §6: same count, eased point by point)")
        if not counts:
            E(f"loft outline `{oid}`: never present")
        if ride is not None and not (ol.get("space") is True and isinstance(ride, dict) and set(ride) & {"tail", "head"} and set(ride) <= {"tail", "head", "turn"} and isinstance(ride.get("turn", True), bool)
                                     and all(isinstance(w, list) and {len(w)} == counts and all(num(v) and 0 <= v <= 1 for v in w) for e, w in ride.items() if e != "turn")):
            E(f"loft outline `{oid}`: ride {{tail|head: [0–1 per point]}}, on a `space` outline only")
    if len(ids) != len(set(ids)):
        E("loft: outline ids repeat")
    if not any(o.get("size") is True for o in p.get("outlines") or []):
        E("loft: mark the body's outline(s) `size: true` (checked against the stamp, spec §9)")
    if not n0:   # only a well-formed part is drawn
        worst = {}
        for a, b in zip(kdays, kdays[1:]):
            for i in range(round(1 / CURVED_STEP) + (b == kdays[-1])):
                d = a + (b - a) * i * CURVED_STEP
                for ol, P in curved.shapes_at(S, p, d):
                    if ol["id"] not in worst and not simple_fast(P):
                        worst[ol["id"]] = d
        for oid, d in worst.items():
            err(f"loft outline `{oid}`: crosses itself on day {d:g}")
        mm = S["units"]["mm_per_unit"]
        for kk in K:
            pts = [q for ol, P in curved.shapes_at(S, p, kk["day"]) if ol.get("size") is True for q in P]
            ext = max((math.dist(a, b) for a in pts for b in pts), default=0) * mm
            r = ext / kk["size_mm"] if kk.get("size_mm") else 0
            if not CURVED_SIZE[0] <= r <= CURVED_SIZE[1]:
                err(f"day {kk['day']}: body extent {ext:.2f} mm is {r:.0%} of the stamp {kk.get('size_mm')} mm (allowed {CURVED_SIZE[0]:.0%}–{CURVED_SIZE[1]:.0%})")
            say(f"day {kk['day']}: body {ext:.2f} mm · stamp {kk.get('size_mm')} mm")
    say(f"curved loft: {len(ids)} outlines")
    return set(i for i in ids if i)


def check_loft(S, p, layer_ids, drill_layers, other_anchors, err, say):
    """V5a loft part (spec §6): returns its anchor ids. V5b: a `sac` part shares the outline rules (points [x, z] in the cut plane) plus its own."""
    K = S["days"]
    kdays = [k["day"] for k in K if isinstance(k.get("day"), (int, float))]
    sac = p.get("kind") == "sac"
    if sac:
        _err = err
        err = lambda m: _err(m.replace("loft", "sac", 1))
        sw = p.get("sweep_deg", 180)
        if not (isinstance(sw, (int, float)) and 90 <= sw <= 360):
            err("loft: sweep_deg must be 90–360")
        sg = p.get("segments", 32)
        if not (isinstance(sg, int) and 8 <= sg <= 64):
            err("loft: segments must be an int 8–64")
        for ol in p.get("outlines") or []:
            oid = ol.get("id")
            if ol.get("solid", "revolve") not in ("revolve", "slab"):
                err(f"loft outline `{oid}`: solid must be \"revolve\" or \"slab\"")
            if "mirror" in ol:
                err(f"loft outline `{oid}`: no mirror on a sac (a revolve already turns it; a slab spans the plane)")
            if "depth" in ol and not (ol.get("solid") == "slab" and isinstance(ol["depth"], (int, float)) and 0.1 <= ol["depth"] <= 1):
                err(f"loft outline `{oid}`: depth 0.1–1, on a slab only")
            if "size" in ol and not isinstance(ol["size"], bool):
                err(f"loft outline `{oid}`: size must be true/false")
            if ol.get("solid", "revolve") == "revolve":
                for d, P in (ol.get("keys") or {}).items():
                    if isinstance(P, list) and any(isinstance(q, list) and q and isinstance(q[0], (int, float)) and q[0] < -1e-9 for q in P):
                        err(f"loft outline `{oid}` day {d}: a revolved outline keeps x ≥ 0 (it turns about the z axis)")
    else:
        path = p.get("path") or {}
        if path.get("kind") not in LOFT_PATHS:
            err(f"loft: path kind `{path.get('kind')}` not one of {sorted(LOFT_PATHS)}")
        if not (isinstance(path.get("length_mm"), (int, float)) and path["length_mm"] > 0):
            err("loft: path.length_mm must be > 0")
    ids = []
    for ol in p.get("outlines") or []:
        oid = ol.get("id")
        ids.append(oid)
        if not re.match(r"^[a-z][a-z0-9-]*$", str(oid)):
            err(f"loft outline `{oid}`: id must be lower-case letters, digits, dashes")
        if oid in other_anchors:
            err(f"loft outline `{oid}`: id clashes with another anchor")
        if "cap" in ol and ol["cap"] not in ("clear", "open"):
            err(f"loft outline `{oid}`: cap must be \"clear\" or \"open\" (or absent)")
        if not isinstance(ol.get("surround", False), bool):
            err(f"loft outline `{oid}`: surround must be true or false (spec §6)")
        if "rise_mm" in ol and (sac or not (isinstance(ol["rise_mm"], (int, float)) and ol["rise_mm"] >= 0)):
            err(f"loft outline `{oid}`: rise_mm must be ≥ 0, on a loft only")
        if "rim_mm" in ol and (sac or not (isinstance(ol["rim_mm"], (int, float)) and ol["rim_mm"] > 0)):   # V5e
            err(f"loft outline `{oid}`: rim_mm must be > 0, on a loft only")
        if "rim_mm" in ol and ol.get("draw") is False:
            err(f"loft outline `{oid}`: rim_mm on an outline that is not drawn")
        if not sac and set(ol) - LOFT_FIELDS:
            err(f"loft outline `{oid}`: unknown field(s) {', '.join(sorted(set(ol) - LOFT_FIELDS))}")
        if ol.get("fuse") is True and not any(isinstance(q, list) and q and isinstance(q[0], (int, float)) and abs(q[0]) < 1e-3 for P in (ol.get("keys") or {}).values() if isinstance(P, list) for q in P):
            err(f"loft outline `{oid}`: fuse needs an outline that reaches the midline (y = 0)")
        if ol.get("layer") not in layer_ids:
            err(f"loft outline `{oid}`: layer `{ol.get('layer')}` not in layers")
        if ol.get("layer") in drill_layers:
            err(f"loft outline `{oid}`: drill-only layer `{ol.get('layer')}`")
        if "days" in ol:   # V5e: drawn on these days only
            dd = ol["days"]
            if not (isinstance(dd, list) and len(dd) == 2 and all(isinstance(v, (int, float)) for v in dd) and kdays and min(kdays) <= dd[0] < dd[1] <= max(kdays)):
                err(f"loft outline `{oid}`: days must be [from, to] inside the scene's days")
        if "step" in ol:   # V5e: the share of the step into a key in which this outline changes
            sp = ol["step"]
            if sac or not (isinstance(sp, dict) and sp and all(d in {js_day(k) for k in kdays[1:]} and isinstance(w, list) and len(w) == 2 and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in w) and 0 <= w[0] < w[1] <= 1 for d, w in sp.items())):
                err(f"loft outline `{oid}`: step must be {{key day: [from, to]}} with 0 ≤ from < to ≤ 1, on a loft only")
        if "fuse" in ol and (sac or not isinstance(ol["fuse"], bool) or not ol.get("mirror")):
            err(f"loft outline `{oid}`: fuse must be true/false, on a mirrored loft outline")
        for f in ("mirror", "draw"):
            if f in ol and not isinstance(ol[f], bool):
                err(f"loft outline `{oid}`: {f} must be true/false")
        an = ol.get("anchor", "centroid")
        if not (an == "centroid" or (isinstance(an, (int, float)) and 0 <= an <= 1)):
            err(f"loft outline `{oid}`: anchor must be \"centroid\" or 0–1")
        keys = ol.get("keys")
        if not isinstance(keys, dict) or not keys:
            err(f"loft outline `{oid}`: keys {{day: points|null}} needed")
            continue
        counts = set()
        for d, P in keys.items():
            try:
                dv = float(d)
            except ValueError:
                err(f"loft outline `{oid}`: key `{d}` is not a day"); continue
            if not any(abs(dv - k) < 1e-9 for k in kdays):
                err(f"loft outline `{oid}`: key day {d} is not a scene key day")
            elif d != js_day(dv):
                err(f"loft outline `{oid}`: key `{d}` must be written `{js_day(dv)}` (as the engine reads it)")
            if P is None:
                continue
            if not (isinstance(P, list) and len(P) >= 3 and all(isinstance(q, list) and len(q) == 2 and all(isinstance(v, (int, float)) for v in q) for q in P)):
                err(f"loft outline `{oid}` day {d}: points must be ≥ 3 [y, z] numbers"); continue
            counts.add(len(P))
            if not simple_polygon(P):
                err(f"loft outline `{oid}` day {d}: outline crosses itself")
            if ol.get("mirror") and any(q[0] < -1e-9 for q in P):
                err(f"loft outline `{oid}` day {d}: a mirrored outline must keep y ≥ 0 (its copy draws the other side)")
        if len(counts) > 1:
            err(f"loft outline `{oid}`: point counts differ between keys {sorted(counts)} (spec §6: same count, eased point by point)")
        if not counts:
            err(f"loft outline `{oid}`: never present")
            continue
        # between neighbouring key days, sampled every 0.05 of the step: the eased shape must stay simple too (G-Eng: halfway alone missed one)
        seq, cur = [], None
        for kd in kdays:
            if js_day(kd) in keys:
                cur = keys[js_day(kd)]
            seq.append((kd, cur))
        for (d0, A), (d1, B) in zip(seq, seq[1:]):
            if A and B and len(A) == len(B) and A is not B:
                for i in range(1, 20):
                    u = i / 20
                    M = [[a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u] for a, b in zip(A, B)]
                    if not simple_polygon(M):
                        err(f"loft outline `{oid}`: crosses itself between day {d0} and {d1} (at {u:.2f} of the step)")
                        break
    if any("rim_mm" in o for o in p.get("outlines") or []) and sum("rim_mm" in o for q in S["parts"] if q.get("kind") == "loft" for o in q.get("outlines") or [] if isinstance(o, dict)) > 1:   # V5e (B3: one "look here")
        err("loft: rim_mm on one outline only, one per scene")
    if len(ids) != len(set(ids)):
        err("loft: outline ids repeat")
    say(f"{p.get('kind')}: {len(ids)} outlines")
    return set(i for i in ids if i)


def villi_roots(P, v):
    """Mirror of villiRoots() (14-scene3d.mjs): `roots` sites evenly spaced by length along points from…to of the outline → their count."""
    n = len(P)
    i0, i1 = int(math.floor(max(0, min(1, v["from"])) * (n - 1))), int(math.ceil(max(0, min(1, v["to"])) * (n - 1)))
    tot = sum(math.dist(P[i], P[i + 1]) for i in range(i0, i1))
    return max(2, min(200, int(v.get("roots", 12)))) if tot > 0 else 0


def check_villi(S, p, layer_ids, drill_layers, mm, err, say):
    """V5b villi part (spec §6, §9): on an earlier sac/loft outline, stretch, side, sizes, params named, tuft count at the densest key ≤ VILLI_MAX."""
    before = S["parts"][:S["parts"].index(p)]
    O = {str(o.get("id")): o for q in before if q.get("kind") in ("sac", "loft") for o in q.get("outlines") or [] if isinstance(o, dict)}
    vid = p.get("on")
    if p.get("layer") not in layer_ids or p.get("layer") in drill_layers:
        err(f"villi on `{vid}`: layer `{p.get('layer')}` must be a scene layer, not drill-only")
    if str(vid) not in O:
        err(f"villi: on `{vid}` is not an outline of an earlier sac or loft part"); return
    if any((q.get("path") or {}).get("kind") == "curved" and any(o is O[str(vid)] for o in q.get("outlines") or []) for q in before if q.get("kind") == "loft"):
        err(f"villi on `{vid}`: a curved loft cannot carry villi (spec §9)"); return
    fr, to = p.get("from"), p.get("to")
    if not (isinstance(fr, (int, float)) and isinstance(to, (int, float)) and 0 <= fr < to <= 1):
        err(f"villi on `{vid}`: needs 0 ≤ from < to ≤ 1"); return
    if p.get("side") not in (1, -1):
        err(f"villi on `{vid}`: side must be 1 or -1")
    if not (isinstance(p.get("length_mm"), (int, float)) and p["length_mm"] > 0):
        err(f"villi on `{vid}`: length_mm must be > 0"); return
    if not (isinstance(p.get("roots"), int) and 2 <= p["roots"] <= 200):
        err(f"villi on `{vid}`: roots must be an int 2–200"); return
    ar = p.get("around", 12)
    if not (isinstance(ar, int) and 3 <= ar <= 64):
        err(f"villi on `{vid}`: around must be an int 3–64")
    for f in ("len_param", "den_param"):
        if not re.match(r"^[a-z][a-z0-9_]*$", str(p.get(f, ""))):
            err(f"villi on `{vid}`: {f} must name a key param"); return
    cur, worst = {}, 0
    for k in S["days"]:
        cur.update(k.get("params") or {})
        for f in ("len_param", "den_param"):
            if p[f] not in cur:
                err(f"villi on `{vid}`: day {k.get('day')}: param `{p[f]}` not set yet")
        P = None
        for k2 in S["days"]:
            if k2["day"] > k["day"] + 1e-9: break
            if js_day(k2["day"]) in O[str(vid)].get("keys", {}): P = O[str(vid)]["keys"][js_day(k2["day"])]
        if P and isinstance(cur.get(p["den_param"]), (int, float)):
            worst = max(worst, villi_roots(P, p) * (ar if isinstance(ar, int) else 12) * cur[p["den_param"]] * (2 if O[str(vid)].get("mirror") else 1))
    shape = p.get("shape", "tuft")
    if shape not in VILLI_TRIS:
        err(f"villi on `{vid}`: shape must be \"tuft\" or \"tree\""); return
    cap = VILLI_TREE_MAX if shape == "tree" else VILLI_MAX
    if worst > cap:
        err(f"villi on `{vid}`: ≈ {worst:.0f} tufts at the densest key > {cap} (H8 — fewer roots or a lower around)")
    say(f"villi on {vid}: ≈ {worst:.0f} tufts at most ({worst * VILLI_TRIS[shape] / 1000:.0f}k triangles)")
    return worst * VILLI_TRIS[shape]


def loft_section_mm(S, p, day_key, mm, layer_by_id):
    """Width (mm) of the embryo in the section at a key: every drawn outline outside ctx layers, mirrored ones counted both sides."""
    ys = []
    for ol in p.get("outlines") or []:
        if ol.get("draw") is False or (layer_by_id.get(ol.get("layer")) or {}).get("token") == "ctx":
            continue
        cur = None
        for k in S["days"]:
            if k["day"] > day_key + 1e-9: break
            if js_day(k["day"]) in ol.get("keys", {}): cur = ol["keys"][js_day(k["day"])]
        for y, z in cur or []:
            ys.append(y)
            if ol.get("mirror"): ys.append(-y)
    return (max(ys) - min(ys)) * mm if ys else 0


def key_state(S, day):
    K = S["days"]
    d = max(K[0]["day"], min(K[-1]["day"], day))
    i = 0
    while i < len(K) - 2 and d > K[i + 1]["day"]:
        i += 1
    a, b = K[i], K[min(i + 1, len(K) - 1)]
    span = b["day"] - a["day"]
    u = _smooth((d - a["day"]) / span) if span > 0 else 0
    pa = {}
    for j in range(i + 1):
        pa.update(K[j].get("params") or {})
    pb = dict(pa)
    pb.update(b.get("params") or {})
    p = {k: (_lerp(pa.get(k, v), v, u) if isinstance(v, (int, float)) else v) for k, v in pb.items()}
    return a, b, u, p


def delayed(S, day, disc):
    a, b, u, p = key_state(S, day)
    ka, kb = a.get("params") or {}, b.get("params") or {}
    pa = {}
    for k in S["days"]:
        if k["day"] > a["day"]:
            break
        pa.update(k.get("params") or {})
    for k, dly in (("meso", disc.get("meso_delay", 0)), ("endo", disc.get("endo_delay", 0))):
        if k not in kb and k not in ka:
            continue
        fr = pa.get(k, 0)
        to = kb.get(k, fr)
        t = max(0.0, min(1.0, (u - dly) / (1 - dly)))
        p[k] = _lerp(fr, to, t)
    return p


def _outline(L, wr, pear, n=96):
    import math
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        x = (L / 2) * math.cos(a)
        pts.append((x, (wr * L / 2) * math.sin(a) * (1 + 0.5 * pear * (x / (L / 2)))))
    return pts


def _inside(poly, x, y):
    c = False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % len(poly)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def tracer_where(S, disc, day, fx, fy):
    """→ (x, y) in units + what is drawn at that day: disc outline, mesoderm + endoderm sheets (None when not drawn), streak box, midline gap."""
    p = delayed(S, day, disc)
    L = p["length_units"]
    wr = p["width_ratio"]
    disc_poly = _outline(L, wr, p.get("pear", 0), disc.get("segments", 96))
    anc = -L / 2 + 0.03 * L

    def sc(k):
        return [(anc + k * (x - anc), k * y) for x, y in disc_poly]
    meso = sc(p.get("meso", 0) * 0.97) if p.get("meso", 0) > 0.02 else None
    endo = sc(p.get("endo", 0) * 0.97) if p.get("endo", 0) > 0.02 else None
    st = None
    if p.get("tip_frac", 0) > 0.02:
        k = p.get("streak_scale", 1)
        sd = disc.get("streak", {})
        nd = disc.get("node", {})
        st = (-L / 2 + sd.get("start_frac", 0) * L, -L / 2 + p["tip_frac"] * L + k * nd.get("radius", 0), k * sd.get("width", 0) / 2 * 1.55)   # x0, x1 (to the node's tip), half width with the lips (engine: w + 0.55 w)
    return fx * L / 2, fy * wr * L / 2, disc_poly, meso, endo, st, disc.get("meso_midline_gap", 0)


def loft_shape_at(S, ol, day):
    """Mirror of loftShapeAt() (14-scene3d.mjs): the eased outline [[y, z] …] at a day, or None when absent."""
    if ol.get("days") and not ol["days"][0] - 1e-9 <= day <= ol["days"][1] + 1e-9:   # V5e: drawn on these days only
        return None
    a, b, u, _ = key_state(S, day)
    w = (ol.get("step") or {}).get(js_day(b["day"]))
    if w and b["day"] > a["day"]:   # V5e (spec §6 `step`): changes only in that share of the step
        lin = (max(a["day"], min(b["day"], day)) - a["day"]) / (b["day"] - a["day"])
        u = _smooth(max(0.0, min(1.0, (lin - w[0]) / (w[1] - w[0]))))
    K = ol.get("keys") or {}
    def at(d):
        v = None
        for k in S["days"]:
            if k["day"] > d + 1e-9: break
            if js_day(k["day"]) in K: v = K[js_day(k["day"])]
        return v
    A, B = at(a["day"]), at(b["day"])
    if A and B and len(A) == len(B):
        return [[_lerp(q[0], r[0], u), _lerp(q[1], r[1], u)] for q, r in zip(A, B)]
    P = A or B
    k = (1 - u) if A else u
    if not P or k < 0.02:
        return None
    cy, cz = sum(q[0] for q in P) / len(P), sum(q[1] for q in P) / len(P)
    return [[cy + k * (q[0] - cy), cz + k * (q[1] - cz)] for q in P]


def check_tracer_loft(S, p, loft, lo, hi, err, say):
    """V5a part 2 (D-125 f): a tracer in a scene with no disc rides a loft outline (scene-spec §6): every key's `in` names one of the loft's
    outlines (pieces or spaces), present that day; an optional `at` 0–1; `y` < 0 (the right side) only on a mirrored outline; and — sampled
    every 0.05 day — the outlines of the two keys around the day are drawn (the cell never sits in a structure that is not there yet)."""
    tid = str(p.get("id", ""))
    P = p.get("path") or []
    O = {str(o.get("id")): o for o in loft.get("outlines", []) if isinstance(o, dict)}
    for q in P:
        d = q["day"]
        ol = O.get(str(q.get("in")))
        if ol is None:
            err(f"tracer {tid}: day {d}: in `{q.get('in')}` is not an outline of the loft (a loft scene's cell rides one of its outlines)")
            continue
        if "at" in q and not (isinstance(q["at"], (int, float)) and not isinstance(q["at"], bool) and 0 <= q["at"] <= 1):
            err(f"tracer {tid}: day {d}: at must be 0–1")
        if isinstance(q.get("y"), (int, float)) and q["y"] < 0 and not ol.get("mirror"):
            err(f"tracer {tid}: day {d}: y < 0 puts the cell on the right side, but `{q['in']}` is not mirrored")
        if loft_shape_at(S, ol, d) is None:
            err(f"tracer {tid}: day {d}: `{q['in']}` is not drawn that day")
    if any(str(q.get("in")) not in O for q in P):
        return
    d, n = P[0]["day"], 0
    while d <= P[-1]["day"] + 1e-9:
        i = 0
        while i < len(P) - 2 and d > P[i + 1]["day"]:
            i += 1
        for q in (P[i], P[i + 1]):
            if loft_shape_at(S, O[str(q["in"])], d) is None:
                err(f"tracer {tid}: day {round(d, 2)}: `{q['in']}` is not drawn yet (the path runs ahead of the tissue)")
                d = P[-1]["day"] + 1
                break
        else:
            n += 1
        d += TRACE_STEP
    say(f"tracer {tid}: {len(P)} keys on the loft, {n} samples inside")


def check_tracer_neuro(S, p, err, say):
    """V5c part 2: a marked crest cell in a neural scene. It belongs to one somite pair (the scene's cut pair), starts in the tube's roof, moves
    only onward along the ventral route, and — sampled every 0.05 day — the pair is formed and the tube shut at that level the whole time
    (trunk crest leaves after closure: E06.01)."""
    tid, P, i = str(p.get("id", "")), p["path"], p.get("pair")
    if not (isinstance(i, int) and not isinstance(i, bool) and 1 <= i <= 35):
        err(f"tracer {tid}: pair 1–35 needed (the somite pair whose level it rides)")
        return
    cp = (S.get("cut") or {}).get("pair")
    if cp and cp != i:
        err(f"tracer {tid}: pair {i} is not the cut's pair {cp} (the cell would sit off the face)")
    bad = [q for q in P if q.get("in") not in TRACE_NEURO]
    for q in bad:
        err(f"tracer {tid}: day {q['day']}: in `{q.get('in')}` not one of {' '.join(TRACE_NEURO)}")
    if any(q["x"] < 0 for q in P):
        err(f"tracer {tid}: x must be 0–1 in a neural scene (the front half of the pair, behind the cut face)")
    if bad:
        return
    if P[0]["in"] != "tube-roof":
        err(f"tracer {tid}: the path must start in the tube-roof (crest comes from the edges of the folds)")
    if any(TRACE_NEURO.index(b["in"]) < TRACE_NEURO.index(a["in"]) for a, b in zip(P, P[1:])):
        err(f"tracer {tid}: the path turns back")
    if not (any(q.get("kind") == "neural" for q in S["parts"]) and any(q.get("kind") == "somites" for q in S["parts"])):
        err(f"tracer {tid}: a neural scene's tracer needs its somites part")
        return
    d, n = P[0]["day"], 0
    while d <= P[-1]["day"] + 1e-9:
        st = neuro_state(S, d)
        s = st["px"](i) / st["L"] + 0.5
        if st["pairs"] < i:
            err(f"tracer {tid}: day {round(d, 2)}: pair {i} is not formed yet")
            return
        if not any(a <= s <= b for a, b in st["J"]):
            err(f"tracer {tid}: day {round(d, 2)}: the tube is still open at pair {i} (trunk crest leaves after closure)")
            return
        n += 1
        d += TRACE_STEP
    say(f"tracer {tid}: {len(P)} keys at pair {i}, {n} samples beside a closed tube")


def check_tracer(S, p, disc, layer_by_id, lo, hi, err, say, loft=None, neuro=False):
    tid = str(p.get("id", ""))
    if not re.match(r"^t-[a-z0-9-]+$", tid):
        err(f"tracer {tid}: id must be t-<lower-case letters, digits, dashes>")
    L = layer_by_id.get(p.get("layer"))
    if not L:
        err(f"tracer {tid}: layer `{p.get('layer')}` not in layers")
    elif not (L.get("drill") is True and L.get("token") == "ctx" and L.get("ring") is True):
        err(f"tracer {tid}: its layer must be drill-only (`drill: true`) with token ctx + ring (spec §5, B3: an accent ring, never a fill)")
    r = p.get("radius_mm", 0.006)
    if not (isinstance(r, (int, float)) and 0.002 <= r <= 0.02):
        err(f"tracer {tid}: radius_mm {r} outside 0.002–0.02")
    if "min_px" in p:
        if not (isinstance(p["min_px"], (int, float)) and 4 <= p["min_px"] <= 12):
            err(f"tracer {tid}: min_px outside 4–12")
        if not str(p.get("disclaimer", "")).strip():
            err(f"tracer {tid}: min_px draws the cell larger — a `disclaimer` must say so (B2)")
    P = p.get("path") or []
    if not isinstance(P, list) or len(P) < 2:
        err(f"tracer {tid}: path needs ≥ 2 keys")
        return
    prev = None
    for q in P:
        d = q.get("day")
        if not isinstance(d, (int, float)):
            err(f"tracer {tid}: a path key without a day")
            return
        if prev is not None and d <= prev:
            err(f"tracer {tid}: path days not ascending at {d}")
        prev = d
        if not lo - 1e-9 <= d <= hi + 1e-9:
            err(f"tracer {tid}: path day {d} outside the scene's days {lo}–{hi}")
        if loft is None and not neuro and q.get("in") not in TRACE_IN:
            err(f"tracer {tid}: day {d}: in `{q.get('in')}` not one of {' '.join(sorted(TRACE_IN))}")
        for ax in ("x", "y"):
            if not (isinstance(q.get(ax), (int, float)) and -1 <= q[ax] <= 1):
                err(f"tracer {tid}: day {d}: {ax} must be −1…1 (share of the half-length / half-width)")
    if any(not isinstance(q.get(ax), (int, float)) for q in P for ax in ("x", "y")):
        return
    if neuro:
        if all(P[i + 1]["day"] > P[i]["day"] for i in range(len(P) - 1)):
            check_tracer_neuro(S, p, err, say)
        return
    if loft is not None and not disc:
        if all(P[i + 1]["day"] > P[i]["day"] for i in range(len(P) - 1)):
            check_tracer_loft(S, p, loft, lo, hi, err, say)
        return
    if any(q.get("in") not in TRACE_IN for q in P) or not disc:
        return
    if any(P[i + 1]["day"] <= P[i]["day"] for i in range(len(P) - 1)):
        return
    if P[0]["in"] != "epiblast":
        err(f"tracer {tid}: the path must start in the epiblast (all three layers come from it — card-spec §2a trace)")
    for q in P:   # every key on the disc; a streak key on the streak drawn that day
        x, y, dp, meso, endo, st, mg = tracer_where(S, disc, q["day"], q["x"], q["y"])
        if not _inside(dp, x, y):
            err(f"tracer {tid}: day {q['day']}: ({q['x']}, {q['y']}) is off the disc")
        if q["in"] == "streak" and not (st and st[0] <= x <= st[1] and abs(y) <= st[2]):
            err(f"tracer {tid}: day {q['day']}: an `in: streak` key must sit on the streak drawn that day")
    d, n = P[0]["day"], 0
    while d <= P[-1]["day"] + 1e-9:   # between two keys in the same sheet, the cell stays inside that sheet as drawn (never ahead of the tissue)
        i = 0
        while i < len(P) - 2 and d > P[i + 1]["day"]:
            i += 1
        a, b = P[i], P[i + 1]
        if a["in"] == b["in"] and a["in"] in ("mesoderm", "endoderm"):
            t = _smooth((d - a["day"]) / (b["day"] - a["day"]))
            x, y, dp, meso, endo, st, mg = tracer_where(S, disc, d, _lerp(a["x"], b["x"], t), _lerp(a["y"], b["y"], t))
            sheet = meso if a["in"] == "mesoderm" else endo
            if not sheet or not _inside(sheet, x, y) or (a["in"] == "mesoderm" and abs(y) < mg):
                err(f"tracer {tid}: day {round(d, 2)}: the cell is outside the {a['in']} drawn that day (the path runs ahead of the tissue)")
                break
            n += 1
        d += TRACE_STEP
    say(f"tracer {tid}: {len(P)} keys, {n} sheet samples inside")


def check_sized(K, outlines, mm, has_drawn, err, say):
    """The `size: true` outlines against the stamp (embryo) or `drawn.mm` (V5b part 2: what is drawn; loft and sac outlines of the whole scene)."""
    sized = [o for o in outlines if o.get("size") is True]
    cited = [k for k in K if isinstance(k.get("drawn"), dict)]
    if not sized and (cited or not has_drawn):
        err("mark the outline(s) the size belongs to `size: true` (checked against the stamp or drawn.mm, spec §9)")
    for kk in K:
        if not isinstance(kk.get("size_mm"), (int, float)) or not isinstance(kk.get("day"), (int, float)) or not sized:
            continue
        want = kk["size_mm"]
        if has_drawn:   # V5b part 2: against the cited size of what is drawn; an illustrative key has none
            want = kk["drawn"].get("mm") if isinstance(kk.get("drawn"), dict) else None
            if not isinstance(want, (int, float)) or want <= 0:
                continue
        pts = []
        for ol in sized:
            cur = None
            for k2 in K:
                if k2["day"] > kk["day"] + 1e-9: break
                if js_day(k2["day"]) in ol.get("keys", {}): cur = ol["keys"][js_day(k2["day"])]
            pts += [q for q in cur or [] if isinstance(q, list) and len(q) == 2]
            if ol.get("mirror") or (ol.get("_sac") and ol.get("solid", "revolve") == "revolve"):   # a revolved (or mirrored) outline spans both sides of the axis
                pts += [[-q[0], q[1]] for q in cur or [] if isinstance(q, list) and len(q) == 2]
        ext = max((math.dist(a, b) for a in pts for b in pts), default=0) * mm
        r = ext / want
        if not SAC_SIZE[0] <= r <= SAC_SIZE[1]:
            err(f"day {kk['day']}: {'drawn' if has_drawn else 'embryo'} extent {ext:.2f} mm is {r:.0%} of the {'cited size' if has_drawn else 'stamp'} {want} mm (allowed {SAC_SIZE[0]:.0%}–{SAC_SIZE[1]:.0%})")
        say(f"day {kk['day']}: sized outline {ext:.2f} mm · cited {want} mm")


def check_form(S, p, layer_ids, drill_layers, other_anchors, err, say):
    """V5e form part (spec §6): tapered tubes in body lengths; returns the tube ids (its anchors)."""
    K = [k for k in S["days"] if isinstance(k.get("day"), (int, float)) and isinstance(k.get("size_mm"), (int, float))]
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
    if set(p) - {"kind", "tubes"}:
        err(f"form: unknown field(s) {', '.join(sorted(set(p) - {'kind', 'tubes'}))}")
    if sum(q.get("kind") == "form" for q in S["parts"]) > 1:
        err("form: one per scene")
    tubes, kd, bad, ids = p.get("tubes"), {js_day(k["day"]) for k in K}, False, []
    if not (isinstance(tubes, list) and tubes and all(isinstance(t, dict) and isinstance(t.get("keys"), dict) for t in tubes)):
        err("form: tubes [{id, layer, keys}] needed")
        return set()
    if not all(isinstance(t.get("id"), str) and isinstance(t.get("layer"), str) for t in tubes):
        err("form: every tube needs a text id and layer")
        return {t["id"] for t in tubes if isinstance(t.get("id"), str)}
    if not (num(S["units"].get("mm_per_unit")) and S["units"]["mm_per_unit"] > 0 and all(k["size_mm"] > 0 for k in K)):
        err("form: units.mm_per_unit and every size_mm must be > 0")
        return {t["id"] for t in tubes}
    for t in tubes:
        i = t.get("id")
        ids.append(i)
        say(f"form tube {i}")
        if set(t) - {"id", "layer", "mirror", "across", "anchor", "size", "fine", "keys"}:
            err(f"form tube `{i}`: unknown field(s) {', '.join(sorted(set(t) - {'id', 'layer', 'mirror', 'across', 'anchor', 'size', 'fine', 'keys'}))}")
        if not re.match(r"^[a-z][a-z0-9-]*$", str(i)) or i in other_anchors or i == "ruler":
            err(f"form tube `{i}`: id must be lower-case letters, digits, dashes, and no other anchor")
        if t.get("layer") not in layer_ids or t.get("layer") in drill_layers:
            err(f"form tube `{i}`: layer `{t.get('layer')}` not in layers, or drill-only")
        if t.get("across", "y") not in ("x", "y", "z"):
            err(f"form tube `{i}`: across must be x, y or z"); bad = True
        if not (num(t.get("anchor", 0.5)) and 0 <= t.get("anchor", 0.5) <= 1) or any(f in t and not isinstance(t[f], bool) for f in ("mirror", "size", "fine")):
            err(f"form tube `{i}`: anchor 0–1, mirror, size and fine true/false")
        n = set()
        for d, P in t["keys"].items():
            if d not in kd:
                err(f"form tube `{i}`: key `{d}` is not a scene key day (written as the engine reads it)"); bad = True
            if P is None:
                continue
            if not (isinstance(P, list) and len(P) >= 2 and all(isinstance(q, list) and len(q) == 5 and all(num(v) for v in q) and q[3] > 0 and q[4] > 0 for q in P)):
                err(f"form tube `{i}` day {d}: ≥ 2 points [front, left, up, a > 0, b > 0]"); bad = True
                continue
            n.add(len(P))
            if any(math.dist(q[:3], r[:3]) < 1e-6 for q, r in zip(P, P[1:])):
                err(f"form tube `{i}` day {d}: two neighbouring points lie on one spot"); bad = True
            if any(max(abs(v) for v in q[:3]) > 1.2 for q in P):
                err(f"form tube `{i}` day {d}: a point lies more than 1.2 body lengths out (points are in body lengths)")
        if len(n) != 1:
            err(f"form tube `{i}`: {'never present' if not n else 'point counts differ between keys ' + str(sorted(n))}"); bad = True
    if len(ids) != len(set(ids)):
        err("form: tube ids repeat")
    if not any(t.get("size") is True for t in tubes):
        err("form: mark the tube(s) the stamp size measures `size: true` (spec §9)"); bad = True
    if bad or len(K) != len(S["days"]):
        return {i for i in ids if i}
    mm, tri = S["units"]["mm_per_unit"], 0
    for a, b in zip(K, K[1:] + [None]):
        for x in [a["day"]] + ([(a["day"] + b["day"]) / 2] if b else []):
            now = form.tubes(S, p, x)
            for t in now:
                R = form.rings(t["pts"], t["across"], t["fine"])
                if any(r["bad"] for r in R):
                    err(f"form tube `{t['id']}` day {x}: runs along its own `across` axis ({t['across']}) — pick another one"); break
            tri = max(tri, sum((2 if t["mirror"] else 1) * 2 * (form.FINE["seg"] if t["fine"] else form.SEG) * len(form.rings(t["pts"], t["across"], t["fine"])) for t in now))
            want, ext = key_size(S, x), form.extent(S, p, x) * mm
            if not FORM_SIZE[0] <= ext / want <= FORM_SIZE[1]:
                err(f"day {x}: body {ext:.2f} mm is {ext / want:.0%} of the stamp {want:.2f} mm (allowed {FORM_SIZE[0]:.0%}–{FORM_SIZE[1]:.0%})")
            say(f"day {x}: body {ext:.2f} mm · stamp {want:.2f} mm")
    if tri > FORM_TRI_MAX:
        err(f"form: ≈ {tri / 1000:.0f}k triangles > {FORM_TRI_MAX // 1000}k (H8)")
    return {i for i in ids if i}


def key_size(S, day):
    a, b, u, _ = key_state(S, day)
    return _lerp(a["size_mm"], b["size_mm"], u)


def check_levels(S, p, layer_ids, drill_layers, mm, err):
    """V5e levels part (spec §6): a ladder of backbone levels sliding past a slice."""
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
    want = {"kind", "layer", "names", "pitch_mm", "at", "width_mm", "mark", "reach_mm", "days"}
    if set(p) - want:
        err(f"levels: unknown field(s) {', '.join(sorted(set(p) - want))}")
    if sum(q.get("kind") == "levels" for q in S["parts"]) > 1:
        err("levels: one per scene")
    N, days = p.get("names"), [k["day"] for k in S["days"] if num(k.get("day"))]
    if not (isinstance(N, list) and 2 <= len(N) <= LEVELS_MAX and all(isinstance(n, str) and n for n in N) and len(set(N)) == len(N)):
        err("levels: names must be 2–40 different words"); N = ["?"] * 2
    if not isinstance(p.get("layer"), str) or p["layer"] not in layer_ids or p["layer"] in drill_layers:
        err(f"levels: layer `{p.get('layer')}` not in layers, or drill-only")
    if not all(num(p.get(f)) and p[f] > 0 for f in ("pitch_mm", "width_mm", "reach_mm")):
        err("levels: pitch_mm, width_mm, reach_mm must be > 0")
    if not (isinstance(p.get("at"), list) and len(p["at"]) == 2 and all(num(v) for v in p["at"])):
        err("levels: at must be [y, z]")
    m = p.get("mark")
    if not (isinstance(m, list) and len(m) == 2 and all(isinstance(v, int) and not isinstance(v, bool) for v in m) and 0 <= m[0] <= m[1] < len(N)):
        err("levels: mark must be [first, last] places in names")
    d = p.get("days")
    if d is not None and not (isinstance(d, list) and len(d) == 2 and all(num(v) for v in d) and days and min(days) <= d[0] < d[1] <= max(days)):
        err("levels: days must be [from, to] inside the scene's days")
    if "level" not in (S["days"][0].get("params") or {}):
        err("levels: the first key needs params.level (a place in names)")
    if any(num(v := (k.get("params") or {}).get("level")) and v > len(N) - 1 for k in S["days"]):
        err("levels: params.level is past the last name")
    return {"levels-start", "levels-now"}


# V5c: anchors of the neural + somites parts by layer (scene-spec §7) — mirror of NEURO_ANCHORS in src/js/15-cards.js
NEURO_ANCHORS = {
    "neural": {"neural": ["neural", "groove", "neural-fold", "neuropore-head", "neuropore-tail", "join", "join-second", "brain", "cord", "gap", "neural-cut", "groove-cut"],
               "surface": ["surface", "surface-cut"], "notochord": ["notochord-cut"], "endoderm": ["endoderm-cut"], "crest": ["crest", "crest-cut"]},
    "somites": {"somites": ["somite", "somite-first", "somite-fifth", "somite-new", "paraxial", "somite-cut", "somite-space", "wall-cut", "dermomyotome", "paraxial-cut"],
                "sclerotome": ["sclerotome-cut"]}}
NEURO_PARAMS = {"plate_w": (1, 12), "head_w": (1, 3), "plate_tail": (0, 0.6), "fold": (0, 0.6), "swell": (0, 1), "front_tail": (0, 1), "front_head": (0, 1), "front_second": (0.5, 1),
                "gap_at": (0, 1), "gap_len": (0, 0.6), "sheet_w": (1, 12), "crest": (0, 1), "pairs": (0, 35), "som_first": (0.3, 0.9), "som_pitch": (0.2, 3), "som_size": (0.3, 3)}   # EDIT (spec §6)
PARAMS.update(NEURO_PARAMS)
NEURO_NUM = {"site_pair": (1, 35), "site_min_pairs": (1, 35), "second_min_pairs": (14, 35), "thick": (0.1, 1.5), "zone": (0.5, 12), "skin_gap": (0.2, 2), "noto_radius": (0.05, 0.6), "endo_z": (-4, -0.6), "hinge": (0, 1),
             "rings": (24, 120), "crest_cells": (1, 6), "crest_from_pair": (8, 35), "crest_lag": (1, 30), "crest_radius": (0.05, 0.4), "crest_min_px": (0, 14), "crest_every": (1, 8), "crest_start_day": (15, 60)}
SOMITE_NUM = {"gap": (0.3, 2), "cells": (1, 20), "cell_radius": (0.04, 0.4)}


# ---------- mirror of neuroState in src/js/14-scene3d.mjs (V5c) ----------
def neuro_state(S, day, gap=True):   # gap=False: the closed runs as if gap_len were 0
    N = next(p for p in S["parts"] if p.get("kind") == "neural")
    M = next((p for p in S["parts"] if p.get("kind") == "somites"), {})
    K, cur, full = S["days"], {}, []
    for k in K:
        cur = {**cur, **(k.get("params") or {})}
        full.append((k["day"], cur))
    i = max([j for j, (d, _) in enumerate(full) if d <= day + 1e-9] or [0])
    (d0, a), (d1, b) = full[i], full[min(i + 1, len(full) - 1)]
    t = 0 if d1 == d0 else _smooth((day - d0) / (d1 - d0))
    p = {k: _lerp(a[k], b.get(k, a[k]), t) for k in a}
    st = M.get("start_day")
    if isinstance(st, (int, float)) and d0 < st < d1:
        p["pairs"] = _lerp(a["pairs"], b["pairs"], _smooth((day - st) / (d1 - st)))
    L, n = p["length_units"], p.get("pairs", 0)
    px = lambda i: (p["som_first"] - 0.5) * L - (i - 1) * p["som_pitch"]
    site = px(N.get("site_pair", 5)) / L + 0.5
    n1, n2 = N.get("site_min_pairs", 5), N.get("second_min_pairs", 14)
    g1, g2, J = _smooth((n - n1) / 1.5), _smooth(n - n2), []
    if g1 > 0:
        J.append([_lerp(site, p["front_tail"], g1), _lerp(site, p["front_head"], g1)])
    if g2 > 0 and p["front_second"] < 1:
        J.append([_lerp(1, p["front_second"], g2), 1.01])
    if len(J) == 2 and J[0][1] >= J[1][0] - 1e-6:
        J = [[min(J[0][0], J[1][0]), 1.01]]
    if gap and p.get("gap_len", 0) > 0:
        ga, gb, out = p["gap_at"] - p["gap_len"] / 2, p["gap_at"] + p["gap_len"] / 2, []
        for a_, b_ in J:
            if b_ <= ga or a_ >= gb: out.append([a_, b_])
            else:
                if a_ < ga: out.append([a_, ga])
                if b_ > gb: out.append([gb, b_])
        J = out
    return {"p": p, "L": L, "pairs": n, "px": px, "J": J, "site": site, "N": N, "M": M}


def check_neuro(S, lo, hi, err, say):
    N = [p for p in S["parts"] if p.get("kind") == "neural"]
    M = [p for p in S["parts"] if p.get("kind") == "somites"]
    if len(N) > 1 or len(M) > 1:
        err("neural / somites: one part of each at most (spec §9)")
        return
    if M and not (N and S["parts"].index(N[0]) < S["parts"].index(M[0])):
        err("somites: needs a neural part before it (it reads its sections)")
        return
    if not N:
        return
    for part, num in ((N[0], NEURO_NUM), *(((M[0], SOMITE_NUM),) if M else ())):
        for f, (a, b) in num.items():
            if f in part and not (isinstance(part[f], (int, float)) and not isinstance(part[f], bool) and a <= part[f] <= b):
                err(f"{part['kind']}: {f} = {part[f]} outside {a}–{b}" + (" (D-079 d: the second site only from 14 pairs)" if f == "second_min_pairs" else ""))
    if M:
        sp = M[0].get("split", [6, 24])
        if not (isinstance(sp, list) and len(sp) == 2 and all(isinstance(v, (int, float)) for v in sp) and 0 < sp[0] < sp[1]):
            err("somites: split must be [from, to] ages in pairs, from < to")
        if "start_day" in M[0] and not (isinstance(M[0]["start_day"], (int, float)) and lo <= M[0]["start_day"] <= hi):
            err("somites: start_day outside the scene's days")
    need = ["length_units", *NEURO_PARAMS]
    miss = [f for f in need if f not in (S["days"][0].get("params") or {})]
    if miss:
        err(f"neural: the first key must set every param — missing {' '.join(miss)}")
        return
    cur, prev = {}, None
    for k in S["days"]:
        cur = {**cur, **(k.get("params") or {})}
        if any(not isinstance(cur[f], (int, float)) for f in need):
            return
        geo = cur["length_units"] * S["units"].get("mm_per_unit", 0.1)
        if isinstance(k.get("size_mm"), (int, float)) and abs(geo - k["size_mm"]) / k["size_mm"] > SIZE_TOL:
            err(f"day {k['day']}: neural length {geo:.3f} mm vs stamp {k['size_mm']} mm (> ±{int(SIZE_TOL * 100)} %)")
        if cur["pairs"] != int(cur["pairs"]):
            err(f"day {k['day']}: pairs must be a whole number at a key")
        if prev and cur["pairs"] < prev["pairs"]:
            err(f"day {k['day']}: the pair count falls ({prev['pairs']} → {cur['pairs']})")
        joined = cur["pairs"] >= N[0].get("site_min_pairs", 5)
        site = cur["som_first"] - (N[0].get("site_pair", 5) - 1) * cur["som_pitch"] / cur["length_units"]
        if joined and not cur["front_tail"] <= site <= cur["front_head"]:
            err(f"day {k['day']}: the first site ({site:.2f}) must lie between its two fronts ({cur['front_tail']}–{cur['front_head']})")
        if prev and joined and prev["pairs"] >= N[0].get("site_min_pairs", 5) and (cur["front_tail"] > prev["front_tail"] + 1e-9 or cur["front_head"] < prev["front_head"] - 1e-9 or cur["front_second"] > prev["front_second"] + 1e-9):
            err(f"day {k['day']}: a fusion front runs back (a joined stretch never opens again)")
        if cur["front_second"] < 1 and cur["pairs"] < N[0].get("second_min_pairs", 14):
            err(f"day {k['day']}: front_second < 1 with {cur['pairs']} pairs — the second site starts at 14 (D-079 d)")
        if cur["crest"] > 0 and cur["front_tail"] > cur["plate_tail"]:
            err(f"day {k['day']}: crest > 0 while the tail neuropore is open (spec §9)")
        prev = cur
    D = " ".join(str(d).lower() for d in S.get("disclaimers") or [])
    if "curl" not in D:
        err("neural: a disclaimer must say that body curling is not shown (B2)")
    if (N[0].get("layers") or {}).get("crest") and "crest cells drawn larger" not in D:
        err("neural: a disclaimer must say `crest cells drawn larger` (B2)")
    if not M:
        return
    for k in S["days"]:   # one open stretch must lie inside a closed one, shut on both sides
        st = neuro_state(S, k["day"], False)
        p = st["p"]
        if p["gap_len"] > 0 and not any(a < p["gap_at"] - p["gap_len"] / 2 and p["gap_at"] + p["gap_len"] / 2 < min(b, 0.98) for a, b in st["J"]):
            err(f"day {k['day']}: the gap (gap_at, gap_len) must lie inside a closed stretch of the tube")
    d, last = lo, -1
    while d <= hi + 1e-9:
        st = neuro_state(S, d)
        n, p, L = st["pairs"], st["p"], st["L"]
        if d < M[0].get("start_day", lo) - 1e-9 and n > 1e-9:
            err(f"day {d}: {n:.2f} pairs before start_day")
        if n < last - 1e-9:
            err(f"day {d}: the pair count falls")
        last = n
        for i in range(1, math.ceil(n - 1e-6) + 1):
            x, hx = st["px"](i), 0.4 * p["som_pitch"]
            if i == math.ceil(n - 1e-6) and x - hx < -L / 2:
                err(f"day {d}: pair {i} lies past the tail end")
        d = round(d + 0.25, 4)
    say(f"somites: {last:.0f} pairs at the end; clear of the tube by construction (gap ≥ 0.3; the app test measures the drawn blocks)")


def check_pair_cut(S, cu, err):
    if not any(p.get("kind") == "somites" for p in S["parts"]):
        err("cut.pair: only in a scene with a somites part (spec §3)")
    if cu.get("axis") != "x" or cu.get("at") != 0:
        err("cut.pair: axis must be x and at 0")
    if not (isinstance(cu.get("pair"), int) and not isinstance(cu["pair"], bool) and 1 <= cu["pair"] <= 35):
        err("cut.pair must be 1–35")
    if not (isinstance(cu.get("slab_mm"), (int, float)) and 0.02 <= cu["slab_mm"] <= 2):
        err("cut.pair: slab_mm 0.02–2 needed")
    if not (isinstance(cu.get("fit_mm"), (int, float)) and cu["fit_mm"] > 0):
        err("cut.pair: fit_mm > 0 needed")


def check_scene(path, S, concepts, dbg):
    E, W = [], []
    say = (lambda m: print("   ·", m)) if dbg else (lambda m: None)
    err = E.append
    sid = S.get("id", "?")
    for f in ("spec", "id", "version", "book", "cards", "title", "summary", "units", "days", "layers", "parts", "labels", "facts", "camera", "cut", "disclaimers", "debug"):
        if f not in S:
            err(f"missing field `{f}`")
    if E:
        return E, W
    for q in S["parts"] if isinstance(S["parts"], list) else [None]:   # V5d (G-Eng): a malformed part is an error, not a traceback
        pa = q.get("path") if isinstance(q, dict) else None
        if not isinstance(q, dict) or (q.get("kind") == "loft" and "path" in q and (not isinstance(pa, dict) or not isinstance(pa.get("bends", []), list))) or not all(isinstance(o, dict) for o in q.get("outlines") or []):
            err("parts: every part and outline is an object, a loft's path is an object and its bends a list")
    if E:
        return E, W
    if S["spec"] != 1:
        err(f"spec {S['spec']} (this checker knows 1)")
    if S["id"] != path.stem:
        err(f"id {S['id']} ≠ file name {path.stem}")
    if not ID_RE.match(S["id"]):
        err(f"id {S['id']} does not match sc-<card id> / sc-<episode>-<shot> (README)")
    if not (isinstance(S["version"], int) and S["version"] >= 1):
        err("version must be an int ≥ 1 (H7)")
    if not S["cards"]:
        err("cards: at least one")
    if concepts is not None:
        for c in S["cards"]:
            if c not in concepts:
                err(f"card {c} is not in map.json")
    say(f"cards {S['cards']}")
    mm = S["units"].get("mm_per_unit")
    if not (isinstance(mm, (int, float)) and 0.0005 <= mm <= 10):
        err("units.mm_per_unit must be 0.0005–10 (spec §2)")
        mm = 0.1
    pm = S["units"].get("pattern_mm")
    if pm is not None and not (isinstance(pm, (int, float)) and pm > 0):
        err("units.pattern_mm must be > 0 (spec §6)")
    ori = S.get("orient")   # V5b part 2: a scene that shows no embryo (spec §3)
    if ori is not None and ori != "none" and not (isinstance(ori, dict) and set(ori) == {"up", "down"} and all(isinstance(v, str) and 1 <= len(v.split()) <= 3 for v in ori.values())):
        err("orient must be \"none\" or {up, down} of 1–3 words (spec §3)")
    dr = [k.get("drawn") for k in S["days"]]
    has_drawn = any(x is not None for x in dr)   # spec §4: the scale bar measures an organ or tissue, not the embryo
    if ori == "none" and not any("direction" in str(d).lower() for d in S.get("disclaimers") or []):
        err("orient \"none\": a disclaimer must say why there is no direction key (spec §3)")
    slice_ill = has_drawn and all(x == "illustrative" for x in dr) and any("size illustrative" in str(d).lower() for d in S.get("disclaimers") or [])   # V5e: a slice of an embryo drawn at one constant size — the body axes stay, no size is claimed
    if has_drawn and ori is None and not slice_ill:   # `drawn` switches the embryo-size checks off, so the scene must say it shows no embryo
        err("drawn: only in a scene with `orient` (a scene that shows no embryo), or \"illustrative\" on every key with a \"size illustrative\" disclaimer (spec §3–§4)")
    if has_drawn:
        for k, x in zip(S["days"], dr):
            if x == "illustrative":
                continue
            if not (isinstance(x, dict) and isinstance(x.get("mm"), (int, float)) and x["mm"] > 0 and str(x.get("cite", "")).strip() and x.get("mark") in MARKS - {"≈"}):
                err(f"day {k.get('day')}: drawn must be \"illustrative\" or {{mm > 0, cite, mark}} — on every key once one has it (spec §4, Q9)")
    # day keys (B2, B7)
    K = S["days"]
    villi_params = {q.get(f) for q in S["parts"] if q.get("kind") == "villi" for f in ("len_param", "den_param") if q.get(f)}
    curved_params = {v for p in S["parts"] if p.get("kind") == "loft" and (p.get("path") or {}).get("kind") == "curved" for b in [*(p["path"].get("bends") or []), {"l": p["path"].get("length_mm")}] if isinstance(b, dict) for v in b.values() if isinstance(v, str)}
    if any(p.get("kind") == "loft" and (p.get("path") or {}).get("kind") == "curved" for p in S["parts"]):
        curved_params |= {"s_tail", "s_head", "off_x", "off_z"}
    if not K:
        err("days: at least one key")
    prev = None
    for k in K:
        d = k.get("day")
        if not isinstance(d, (int, float)):
            err(f"day key without a number: {k}")
            continue
        if prev is not None and d <= prev:
            err(f"day keys not ascending at {d}")
        prev = d
        if k.get("stage") is None and "stage" in k:   # D-125 b: a fetal key — no Carnegie stage; week + CRL
            wk = k.get("week")
            if not (isinstance(wk, int) and 9 <= wk <= 40):
                err(f"day {d}: a fetal key (stage null) needs week 9–40")
            elif abs(d - wk * 7) > 3:
                err(f"day {d}: fetal key day must be week × 7 (± 3) — week {wk}")
            if k.get("clock") not in (None, "LMP"):
                err(f"day {d}: clock must be \"LMP\" or absent")
        elif not re.match(r"^CS(0[1-9]|1\d|2[0-3])$", str(k.get("stage", ""))):
            err(f"day {d}: stage must be CS01–CS23 (or null on a fetal key, with week)")
        if not (isinstance(k.get("size_mm"), (int, float)) and k["size_mm"] > 0):
            err(f"day {d}: size_mm missing (B2)")
        if not str(k.get("cite", "")).strip():
            err(f"day {d}: cite missing (B1)")
        if k.get("mark") not in MARKS:
            err(f"day {d}: mark must be one of {' '.join(sorted(MARKS))} (B7)")
        if "blend" in k and (k["blend"] is not True or k is K[0]):
            err(f"day {d}: blend must be true (or absent), never on the first key (spec §4)")
        if "fit_mm" in k and not (isinstance(k["fit_mm"], (int, float)) and k["fit_mm"] > 0):
            err(f"day {d}: fit_mm must be > 0 (spec §4)")
        for p, v in (k.get("params") or {}).items():
            if p in villi_params:   # V5b: a villi part's len/den params, 0–1
                if not (isinstance(v, (int, float)) and 0 <= v <= 1):
                    err(f"day {d}: {p} = {v} outside 0–1 (villi)")
                continue
            if p in curved_params:   # V5d: checked with their part (check_curved)
                continue
            if p not in PARAMS:
                err(f"day {d}: unknown param `{p}` (spec §6)")
            elif not (isinstance(v, (int, float)) and PARAMS[p][0] <= v <= PARAMS[p][1]):
                err(f"day {d}: {p} = {v} outside {PARAMS[p][0]}–{PARAMS[p][1]}")
    days = [k["day"] for k in K if isinstance(k.get("day"), (int, float))]
    lo, hi = (min(days), max(days)) if days else (0, 0)
    sd = S.get("start_day", lo)
    if not lo <= sd <= hi:
        err(f"start_day {sd} outside {lo}–{hi}")
    # layers (B3)
    ids = [l.get("id") for l in S["layers"]]
    if len(ids) != len(set(ids)):
        err("layer ids repeat")
    seg_tokens = None
    if S.get("mode", "layer") not in ("layer", "segment"):
        err("mode must be \"layer\" or \"segment\" (spec §3)")
    if S.get("mode") == "segment":   # V5b (D-125 e): tissue coloured by segment of one organ — never mixed with germ tokens
        try:
            org = next((o for o in json.loads(SEGMENTS_FILE.read_text(encoding="utf-8")).get("organs", []) if o.get("id") == S.get("organ")), None)
        except (OSError, ValueError):
            org = None
        if not org:
            err(f"organ `{S.get('organ')}` is not in content/E/segments.json (segment mode needs one)")
        seg_tokens = {g.get("token") for g in (org or {}).get("segments", [])}
    elif "organ" in S:
        err("organ is only for mode \"segment\"")
    for l in S["layers"]:
        tk = l.get("token")
        if seg_tokens is not None:
            if tk in seg_tokens or tk in ("guide", "ctx"):   # V5e: ctx = neutral tissue round the organ, no segment
                pass
            else:
                err(f"layer {l.get('id')}: token `{tk}` — a segment-mode scene takes s-{S.get('organ')}-<segment> tokens ({' '.join(sorted(t for t in seg_tokens if t))}), guide, or ctx for tissue outside the organ (germ tokens never mixed, spec §5)")
        elif tk not in TOKENS:
            err(f"layer {l.get('id')}: token `{tk}` not allowed (B3: {' '.join(sorted(TOKENS))})")
        if not str(l.get("label", "")).strip():
            err(f"layer {l.get('id')}: label missing (B3: colour + pattern + label)")
        if "shade" in l and (seg_tokens is None or l["shade"] not in SHADES):
            err(f"layer {l.get('id')}: shade must be light|dark, in segment mode only (spec §5)")
        if "pattern" in l and (seg_tokens is None or l["pattern"] not in SEG_PATTERNS):
            err(f"layer {l.get('id')}: pattern must be one of {' '.join(sorted(SEG_PATTERNS))}, in segment mode only (spec §5)")
        if "ring" in l and not isinstance(l["ring"], bool):
            err(f"layer {l.get('id')}: ring must be true/false")
        if "drill" in l and not isinstance(l["drill"], bool):
            err(f"layer {l.get('id')}: drill must be true/false")
        op = l.get("opacity", 1)
        if not (isinstance(op, (int, float)) and 0.2 <= op <= 1):
            err(f"layer {l.get('id')}: opacity {op} outside 0.2–1")
    if len([l for l in S["layers"] if l.get("drill") is not True]) > MAX_TOGGLE_LAYERS:
        err(f"more than {MAX_TOGGLE_LAYERS} toggle layers (D-125 g: the Layers sheet on a phone)")
    layer_ids = set(ids)
    layer_by_id = {l.get("id"): l for l in S["layers"]}
    drill_layers = {l.get("id") for l in S["layers"] if l.get("drill") is True}
    anchors = set()
    tracer_ids = []
    villi_tris = 0
    # parts
    for p in S["parts"]:
        k = p.get("kind")
        if k not in KINDS:
            err(f"part kind `{k}` unknown (spec §6)")
            continue
        if k == "disc":
            for piece, lid in (p.get("layers") or {}).items():
                if piece not in DISC_PIECES:
                    err(f"disc: unknown piece `{piece}`")
                if lid not in layer_ids:
                    err(f"disc: piece {piece} → layer `{lid}` not in layers")
                if lid in drill_layers:
                    err(f"disc: piece {piece} → drill-only layer `{lid}` (spec §5: drill layers draw only a drill's marked cell)")
                anchors.add(piece)
            for f in ("epiblast_thick", "gap", "hypoblast_thick", "streak", "node"):
                if f not in p:
                    err(f"disc: missing `{f}`")
            # stamp size vs geometry at every key (the scale bar must agree with the stamp)
            cur = {}
            for kk in K:
                cur.update(kk.get("params") or {})
                if "length_units" not in cur:
                    err(f"day {kk.get('day')}: disc needs length_units")
                    continue
                if not isinstance(cur["length_units"], (int, float)):
                    continue   # already reported by the param range check
                geo = cur["length_units"] * mm
                if kk.get("size_mm") and abs(geo - kk["size_mm"]) / kk["size_mm"] > SIZE_TOL:
                    err(f"day {kk['day']}: disc length {geo:.3f} mm vs stamp {kk['size_mm']} mm (> ±{int(SIZE_TOL*100)} %)")
                say(f"day {kk.get('day')}: geometry {geo:.3f} mm · stamp {kk.get('size_mm')} mm")
        elif k == "notochord":
            if not any(q.get("kind") == "disc" for q in S["parts"][:S["parts"].index(p)]):
                err("notochord: needs a disc part before it (it reads the node and outline)")
            for piece, lid in (p.get("layers") or {}).items():
                if piece not in NOTO_PIECES:
                    err(f"notochord: unknown piece `{piece}`")
                if lid not in layer_ids:
                    err(f"notochord: piece {piece} → layer `{lid}` not in layers")
            if "notochord" in (p.get("layers") or {}):
                anchors |= {"noto-cord", "noto-plate", "notochord"}
            if "prechordal" in (p.get("layers") or {}):
                anchors.add("prechordal")
            if not (isinstance(p.get("radius"), (int, float)) and p["radius"] > 0):
                err("notochord: radius must be > 0")
            z = p.get("zone", 0.12)
            if not (isinstance(z, (int, float)) and 0.02 <= z <= 0.4):
                err("notochord: zone outside 0.02–0.4")
            pc = p.get("prechordal") or {}
            if not (0 < pc.get("at_frac", 0) < 1 and 0 < pc.get("radius_frac", 0) < 0.2):
                err("notochord: prechordal{at_frac 0–1, radius_frac 0–0.2} needed")
            cur = {}
            for kk in K:
                cur.update(kk.get("params") or {})
                if cur.get("noto_rod", 0) > cur.get("noto_plate", 0) + 1e-9:
                    err(f"day {kk.get('day')}: noto_rod > noto_plate (a rod only forms from the plate, spec §6)")
        elif k == "tracer":
            before = [q for q in S["parts"][:S["parts"].index(p)] if q.get("kind") == "disc"]
            lofts = [q for q in S["parts"][:S["parts"].index(p)] if q.get("kind") == "loft"]
            any_disc = any(q.get("kind") == "disc" for q in S["parts"])
            neuros = not any_disc and not lofts and any(q.get("kind") == "neural" for q in S["parts"][:S["parts"].index(p)])
            if any_disc and not before:
                err("tracer: needs a disc part before it (a scene with a disc traces on the disc)")
            elif not any_disc and not lofts and any(q.get("kind") == "sac" for q in S["parts"]):
                err("tracer: a scene with only sac parts cannot carry a tracer (spec §9)")
            elif not before and not lofts and not neuros:
                err("tracer: needs a disc or a loft part before it (it reads the outline, layer depths and streak — or the loft's outlines)")
            if any((q.get("path") or {}).get("kind") == "curved" for q in lofts):
                err("tracer: a curved loft cannot carry a marked cell (spec §6)"); continue
            tracer_ids.append(p.get("id"))
            anchors.add("tracer-" + str(p.get("id")))
            check_tracer(S, p, before[0] if before else None, layer_by_id, lo, hi, err, say, loft=None if any_disc else (lofts[0] if lofts else None), neuro=neuros)
        elif k == "loft" and (p.get("path") or {}).get("kind") == "curved":   # V5d
            anchors |= check_curved(S, p, layer_ids, drill_layers, anchors, err, say)
        elif k == "mark":   # V5d (spec §6): the accent ring round a named place of an earlier curved loft
            spots = {o.get("id"): o for q in S["parts"][:S["parts"].index(p)] if q.get("kind") == "loft" and (q.get("path") or {}).get("kind") == "curved" for o in q.get("outlines") or []}
            if set(p) - {"kind", "on", "layer"}:
                err(f"mark: unknown field(s) {', '.join(sorted(set(p) - {'kind', 'on', 'layer'}))}")
            if next(q for q in S["parts"] if q.get("kind") == "mark") is not p:
                err("mark: one per scene (B3: one \"look here\")")
            if p.get("on") not in spots or spots[p["on"]].get("draw") is not False or spots[p["on"]].get("band"):
                err(f"mark: on `{p.get('on')}` must be a place (draw: false, no band) of an earlier curved loft")
            if p.get("layer") not in layer_ids or p.get("layer") in drill_layers:
                err(f"mark: layer `{p.get('layer')}` not in layers, or drill-only")
        elif k == "loft":
            new = check_loft(S, p, layer_ids, drill_layers, anchors, err, say)
            anchors |= new
            if not has_drawn and not any(q.get("kind") == "disc" for q in S["parts"]):   # the stamp names the embryo's length; the slice shows its width (spec §9)
                for kk in K:
                    if not isinstance(kk.get("size_mm"), (int, float)) or not isinstance(kk.get("day"), (int, float)):
                        continue
                    w = loft_section_mm(S, p, kk["day"], mm, layer_by_id)
                    r = w / kk["size_mm"]
                    if not LOFT_SECTION[0] <= r <= LOFT_SECTION[1]:
                        err(f"day {kk['day']}: section width {w:.2f} mm is {r:.0%} of the stamp {kk['size_mm']} mm (allowed {LOFT_SECTION[0]:.0%}–{LOFT_SECTION[1]:.0%})")
                    say(f"day {kk['day']}: section {w:.2f} mm · stamp {kk['size_mm']} mm")
        elif k == "sac":
            new = check_loft(S, p, layer_ids, drill_layers, anchors, err, say)
            anchors |= new
            if not has_drawn:
                check_sized(K, [dict(o, _sac=True) for o in p.get("outlines") or []], mm, False, err, say)
        elif k == "villi":
            villi_tris += check_villi(S, p, layer_ids, drill_layers, mm, err, say) or 0
        elif k == "form":   # V5e
            anchors |= check_form(S, p, layer_ids, drill_layers, anchors, err, say)
        elif k == "levels":   # V5e
            anchors |= check_levels(S, p, layer_ids, drill_layers, mm, err)
        elif k in NEURO_ANCHORS:   # V5c
            for piece, lid in (p.get("layers") or {}).items():
                if piece not in NEURO_ANCHORS[k]:
                    err(f"{k}: unknown piece `{piece}`")
                elif lid not in layer_ids:
                    err(f"{k}: piece {piece} → layer `{lid}` not in layers")
                elif lid in drill_layers:
                    err(f"{k}: piece {piece} → drill-only layer `{lid}`")
                else:
                    anchors |= set(NEURO_ANCHORS[k][piece])
        elif k == "axes":
            if p.get("layer") not in layer_ids:
                err("axes: layer missing")
            anchors |= {"axis-" + a for a in ("cranial", "caudal", "left", "right", "dorsal", "ventral")}
        elif k == "planes":
            for pl in p.get("planes", []):
                if pl.get("normal") not in ("x", "y", "z"):
                    err(f"plane {pl.get('id')}: normal must be x, y or z")
                if pl.get("layer") not in layer_ids:
                    err(f"plane {pl.get('id')}: layer missing")
                anchors.add("plane-" + str(pl.get("id")))
        elif k == "ruler":
            if p.get("layer") not in layer_ids:
                err("ruler: layer missing")
            for f in ("length_mm", "tick_mm", "at"):
                if f not in p:
                    err(f"ruler: missing `{f}`")
            anchors.add("ruler")
    if has_drawn:
        check_sized(K, [dict(o, _sac=q["kind"] == "sac") for q in S["parts"] if q.get("kind") in ("loft", "sac") for o in q.get("outlines") or []], mm, True, err, say)
    if villi_tris > VILLI_TRI_MAX:
        err(f"villi: ≈ {villi_tris / 1000:.0f}k triangles over all parts > {VILLI_TRI_MAX // 1000}k (H8)")
    loft_ids = {o.get("id") for q in S["parts"] if q.get("kind") in ("loft", "sac") for o in q.get("outlines") or []}
    if any(q.get("kind") == "ruler" for q in S["parts"]) and "ruler" in loft_ids:   # G-Eng: parts after the loft too
        err("loft outline id `ruler` clashes with the ruler's anchor")
    if len(tracer_ids) != len(set(tracer_ids)):
        err("tracer ids repeat")
    # labels (D8)
    for l in S["labels"]:
        if l.get("layer") not in layer_ids:
            err(f"label `{l.get('text')}`: layer `{l.get('layer')}` not in layers")
        at = l.get("at", l.get("layer"))
        if at not in anchors:
            err(f"label `{l.get('text')}`: anchor `{at}` is drawn by no part")
        if len(str(l.get("text", "")).split()) > 3:
            err(f"label `{l.get('text')}`: more than 3 words (D8)")
        ld = l.get("days")
        if ld and not (isinstance(ld, list) and len(ld) == 2 and lo - 1e-6 <= ld[0] <= ld[1] <= hi + 1e-6):
            err(f"label `{l.get('text')}`: days {ld} outside {lo}–{hi}")
        if "priority" in l and not (isinstance(l["priority"], int) and l["priority"] >= 1):
            err(f"label `{l.get('text')}`: priority must be an int ≥ 1")
    for t in S.get("terms", []):
        if not str(t.get("term", "")).strip() or not str(t.get("text", "")).strip() or "mark" in t:
            err(f"term {t}: needs term + text, no mark (terms are not facts)")
    # facts (B1, B6–B7)
    if not S["facts"]:
        err("facts: at least one (About)")
    for f in S["facts"]:
        if not str(f.get("text", "")).strip() or not str(f.get("cite", "")).strip():
            err(f"fact without text or cite: {f}")
        if f.get("mark") not in MARKS:
            err(f"fact mark `{f.get('mark')}` not allowed")
        if f.get("mark") == "≈":
            W.append(f"≈ fact (labelled, blocks 'final'): {f.get('text')[:60]}")
    # camera, cut, disclaimers, stills, debug
    c = S["camera"]
    for f in ("azimuth_deg", "elevation_deg", "fit_mm"):
        if not isinstance(c.get(f), (int, float)):
            err(f"camera.{f} missing")
    if isinstance(c.get("fit_mm"), (int, float)) and c["fit_mm"] <= 0:
        err("camera.fit_mm must be > 0")
    if "phone" in c:   # L1F: phone-portrait start framing (scene-spec §3)
        ph = c["phone"]
        if not isinstance(ph, dict) or set(ph) - {"zoom", "shift", "pan"}:
            err("camera.phone must be {zoom, shift, pan}")
        else:
            if not (isinstance(ph.get("zoom", 1), (int, float)) and 1 <= ph.get("zoom", 1) <= 4):
                err("camera.phone.zoom must be 1–4")
            if not (isinstance(ph.get("shift", 0), (int, float)) and 0 <= ph.get("shift", 0) <= 0.3):
                err("camera.phone.shift must be 0–0.3")
            if not (isinstance(ph.get("pan", 0), (int, float)) and -0.3 <= ph.get("pan", 0) <= 0.3):
                err("camera.phone.pan must be −0.3…0.3")
    vids = []
    for v in S.get("views", []):
        vids.append(v.get("id"))
        if not re.match(r"^[a-z][a-z0-9-]*$", str(v.get("id", ""))):
            err(f"view {v.get('id')}: id must be lower-case letters, digits, dashes")
        if not (isinstance(v.get("azimuth_deg"), (int, float)) and isinstance(v.get("elevation_deg"), (int, float)) and -89 <= v["elevation_deg"] <= 89):
            err(f"view {v.get('id')}: azimuth_deg + elevation_deg −89…89 needed")
        if not str(v.get("label", "")).strip() or len(str(v.get("label", "")).split()) > 3:
            err(f"view {v.get('id')}: label of 1–3 words needed")
    if len(vids) != len(set(vids)):
        err("view ids repeat")
    cu = S["cut"]
    if cu.get("axis") not in ("x", "y") or not (isinstance(cu.get("at"), (int, float)) and -0.9 <= cu["at"] <= 0.9):
        err("cut: axis x|y and at −0.9…0.9")
    if "pair" in cu:
        check_pair_cut(S, cu, err)
    if not S["disclaimers"]:
        err("disclaimers: at least one (B2 — e.g. 'colours illustrative')")
    check_neuro(S, lo, hi, err, say)
    for d in S.get("stills", days):
        if isinstance(d, dict):   # V5c: {day, cut: true}
            if set(d) != {"day", "cut"} or d["cut"] is not True or "pair" not in cu:
                err(f"stills {d}: must be a day, or {{day, cut: true}} in a scene with cut.pair")
                continue
            d = d["day"]
        if not lo <= d <= hi:
            err(f"stills day {d} outside {lo}–{hi}")
    if S["debug"] is not False:
        err("debug must be false in a shipped scene (I5)")
    return E, W


def selftest(book):
    """Broken copies of the real trace scene must each fail with the right message; the original must pass (CI)."""
    import copy
    src = ROOT / "content" / book / "scenes" / "sc-E00.01.04.json"
    S0 = json.loads(src.read_text(encoding="utf-8"))

    def tr(S):
        return next(p for p in S["parts"] if p.get("kind") == "tracer")

    def path(i, **kv):
        return lambda S: tr(S)["path"][i].update(kv)
    cases = [
        ("original passes", lambda S: None, None),
        ("path starts outside the epiblast", path(0, **{"in": "mesoderm"}), "must start in the epiblast"),
        ("unknown in", path(2, **{"in": "notochord"}), "not one of"),
        ("path ahead of the tissue (endoderm far cranial on day 15.51)", path(3, day=15.51, x=0.9), "runs ahead of the tissue"),   # D16: from day 16 the endoderm covers the disc, so the test key moves earlier
        ("streak key off the streak", path(2, y=0.6), "must sit on the streak"),
        ("path days not ascending", path(2, day=15.2), "not ascending"),
        ("path day outside the scene", path(-1, day=18), "outside the scene's days"),
        ("off the disc", path(0, x=0.99, y=0.9), "off the disc"),
        ("x outside −1…1", path(1, x=1.4), "must be −1…1"),
        ("layer not drill-only", lambda S: next(l for l in S["layers"] if l["id"] == "tracer").pop("drill"), "drill-only"),
        ("min_px with no disclaimer", lambda S: tr(S).pop("disclaimer"), "disclaimer"),
        ("a disc piece on the drill layer", lambda S: S["parts"][0]["layers"].__setitem__("node", "tracer"), "drill-only layer"),
        ("tracer before the disc", lambda S: S["parts"].insert(0, S["parts"].pop()), "needs a disc part before it"),
        ("bad tracer id", lambda S: tr(S).__setitem__("id", "endo"), "id must be t-"),
        ("one path key", lambda S: tr(S).__setitem__("path", tr(S)["path"][:1]), "needs ≥ 2 keys"),
    ]
    ok = 0
    for name, f, want in cases:
        S = copy.deepcopy(S0)
        f(S)
        try:
            E, _ = check_scene(src, S, None, False)
        except Exception as ex:   # a crash is a failed case
            E = [f"crash {type(ex).__name__}: {ex}"]
        good = (not E) if want is None else any(want in e for e in E)
        ok += good
        print(("PASS " if good else "FAIL ") + name + ("" if good else f" — got {E[:3]}"))
    # V5a: the loft scene (spec §6, §9)
    src2 = ROOT / "content" / book / "scenes" / "sc-E07.01.01.json"
    S1 = json.loads(src2.read_text(encoding="utf-8"))

    def lo(S):
        return next(p for p in S["parts"] if p.get("kind") == "loft")

    def curved_of(S):
        return next(q for q in S["parts"] if q.get("kind") == "loft")

    def ol(S, oid):
        return next(o for o in lo(S)["outlines"] if o["id"] == oid)

    def bowtie(S):   # swap two points of a convex blob → the outline crosses itself
        P = ol(S, "notochord")["keys"]["18"]; P[2], P[8] = P[8], P[2]
    loft_cases = [
        ("loft original passes", lambda S: None, None),
        ("loft unknown path kind", lambda S: lo(S)["path"].__setitem__("kind", "spiral"), "path kind"),
        ("loft point counts differ", lambda S: ol(S, "paraxial")["keys"]["20"].pop(), "point counts differ"),
        ("loft key day not a scene key", lambda S: ol(S, "paraxial")["keys"].__setitem__("23", ol(S, "paraxial")["keys"]["20"]), "not a scene key day"),
        ("loft outline crosses itself", bowtie, "crosses itself"),
        ("loft unknown layer", lambda S: ol(S, "intermediate").__setitem__("layer", "nope"), "not in layers"),
        ("loft repeated outline id", lambda S: ol(S, "yolk").__setitem__("id", "amnion"), "outline ids repeat"),
        ("loft section far smaller than the stamp", lambda S: S["days"][-1].__setitem__("size_mm", 40), "section width"),
        ("loft label on a missing anchor", lambda S: S["labels"][0].__setitem__("at", "nowhere"), "drawn by no part"),
        ("nine toggle layers", lambda S: S["layers"].extend([{"id": "x1", "token": "ctx", "label": "X"}, {"id": "x2", "token": "ctx", "label": "Y"}]), "toggle layers"),
        ("fetal key without week", lambda S: S["days"][-1].__setitem__("stage", None), "needs week"),
        ("fetal key day ≠ week × 7", lambda S: S["days"][-1].update(stage=None, week=12), "week × 7"),
        ("loft key written 18.0", lambda S: ol(S, "paraxial")["keys"].__setitem__("18.0", ol(S, "paraxial")["keys"].pop("18")), "must be written"),
        ("mirrored outline past the midline", lambda S: ol(S, "paraxial")["keys"]["20"][0].__setitem__(0, -0.5), "y ≥ 0"),
        # V5a part 2 (D-125 f): the trace rides a loft outline
        ("loft tracer on an unknown outline", lambda S: tr(S)["path"][1].__setitem__("in", "nowhere"), "not an outline of the loft"),
        ("loft tracer in a space not drawn yet", lambda S: tr(S)["path"][0].__setitem__("in", "mesentery"), "not drawn that day"),
        ("loft tracer runs ahead (mesentery from day 24)", lambda S: tr(S)["path"][3].__setitem__("in", "mesentery"), "not drawn"),
        ("loft tracer right side of an unmirrored outline", lambda S: tr(S)["path"][0].update({"in": "notochord", "y": -1}), "not mirrored"),
        ("loft tracer at outside 0–1", lambda S: tr(S)["path"][0].__setitem__("at", 1.5), "at must be 0–1"),
        ("crossing only off halfway", lambda S: lo(S)["outlines"].append({"id": "tst", "layer": ol(S, "notochord")["layer"], "mirror": False, "draw": True, "anchor": "centroid",
            "keys": {"18": [[1.3, 1.8], [3.1, 2.1], [3.2, 1.9], [3.3, 1.4], [2.4, 1.5]], "19": [[1.7, 0.7], [3.4, 1.4], [3.8, 2.6], [0.4, 3.6], [3.4, 2.4]], "20": None}}), "crosses itself between"),
    ]
    for name, f, want in loft_cases:
        S = copy.deepcopy(S1)
        f(S)
        try:
            E, _ = check_scene(src2, S, None, False)
        except Exception as ex:
            E = [f"crash {type(ex).__name__}: {ex}"]
        good = (not E) if want is None else any(want in e for e in E)
        ok += good
        print(("PASS " if good else "FAIL ") + name + ("" if good else f" — got {E[:3]}"))
    # V5b (D-143): the sac scene — sac outlines, villi, segment mode (spec §5, §6, §9)
    src3 = ROOT / "content" / book / "scenes" / "sc-E08.03.01.json"
    S3 = json.loads(src3.read_text(encoding="utf-8"))

    def sc(S):
        return next(p for p in S["parts"] if p.get("kind") == "sac")

    def so(S, oid):
        return next(o for o in sc(S)["outlines"] if o["id"] == oid)

    def vi(S):
        return next(p for p in S["parts"] if p.get("kind") == "villi")
    sac_cases = [
        ("sac original passes", lambda S: None, None),
        ("sac germ token in segment mode", lambda S: S["layers"][0].__setitem__("token", "meso"), "never mixed"),
        ("sac unknown organ", lambda S: S.__setitem__("organ", "heart"), "not in content/E/segments.json"),
        ("sac revolved outline with x < 0", lambda S: so(S, "laeve")["keys"]["35"][0].__setitem__(0, -3), "keeps x ≥ 0"),
        ("sac mirror flag", lambda S: so(S, "wall").__setitem__("mirror", True), "no mirror"),
        ("sac depth on a revolve", lambda S: so(S, "wall").__setitem__("depth", 0.5), "on a slab only"),
        ("sac embryo far larger than the stamp", lambda S: S["days"][2].__setitem__("size_mm", 10), "embryo extent"),
        ("sac no size outline", lambda S: so(S, "embryo").pop("size"), "size: true"),
        ("villi on an unknown outline", lambda S: vi(S).__setitem__("on", "nowhere"), "not an outline of an earlier"),
        ("villi too many tufts", lambda S: vi(S).update({"roots": 200, "around": 64}), "tufts at the densest key"),
        ("villi param out of range", lambda S: S["days"][1]["params"].__setitem__("v_fr_len", 1.5), "outside 0–1"),
        ("villi from ≥ to", lambda S: vi(S).update({"from": 0.6, "to": 0.4}), "from < to"),
    ]
    for name, f, want in sac_cases:
        S = copy.deepcopy(S3)
        f(S)
        try:
            E, _ = check_scene(src3, S, None, False)
        except Exception as ex:
            E = [f"crash {type(ex).__name__}: {ex}"]
        good = (not E) if want is None else any(want in e for e in E)
        ok += good
        print(("PASS " if good else "FAIL ") + name + ("" if good else f" — got {E[:3]}"))
    # V5b part 2: scenes that show no embryo — drawn, orient, shade, pattern, cap, rise, trees (spec §3–§6, §9)
    P4 = [ROOT / "content" / book / "scenes" / f"sc-E08.04.0{i}.json" for i in (1, 2)]
    organ_cases = [
        ("organ original passes", 0, lambda S: None, None),
        ("villus original passes", 1, lambda S: None, None),
        ("drawn missing on one key", 0, lambda S: S["days"][1].pop("drawn"), "drawn must be"),
        ("drawn size without a cite", 0, lambda S: S["days"][2]["drawn"].pop("cite"), "drawn must be"),
        ("drawn size far from the geometry", 0, lambda S: S["days"][2]["drawn"].__setitem__("mm", 300), "of the cited size"),
        ("no sized outline for a cited key", 0, lambda S: so(S, "plate").pop("size"), "size: true"),
        ("cited size in a loft-only scene, no sized outline", 1, lambda S: S["days"][0].__setitem__("drawn", {"mm": 500, "cite": "E08.04", "mark": "✔"}), "size: true"),
        ("drawn without orient", 0, lambda S: S.pop("orient"), "only in a scene with `orient`"),
        ("orient none, no reason", 1, lambda S: S.__setitem__("disclaimers", [d for d in S["disclaimers"] if "direction" not in d]), "why there is no direction key"),
        ("surround not a boolean", 1, lambda S: S["parts"][0]["outlines"][0].__setitem__("surround", "yes"), "surround must be"),
        ("orient with one end", 0, lambda S: S["orient"].pop("down"), "orient must be"),
        ("shade unknown", 1, lambda S: S["layers"][2].__setitem__("shade", "pale"), "shade must be"),
        ("a maternal pattern on a fetal layer", 1, lambda S: S["layers"][2].__setitem__("pattern", "cross"), "pattern must be"),
        ("cap unknown", 0, lambda S: so(S, "space").__setitem__("cap", "none"), "cap must be"),
        ("rise on a sac", 0, lambda S: so(S, "plate").__setitem__("rise_mm", 1), "on a loft only"),
        ("villi shape unknown", 0, lambda S: vi(S).__setitem__("shape", "bush"), "shape must be"),
        ("too many trees", 0, lambda S: vi(S).update({"roots": 40, "around": 40}), "tufts at the densest key > 500"),
        ("villi over the triangle budget", 0, lambda S: S["parts"].extend([dict(vi(S)), dict(vi(S))]), "over all parts"),
        ("tracer in a sac-only scene", 0, lambda S: S["parts"].append({"kind": "tracer", "id": "t-b", "layer": "villi", "path": []}), "cannot carry a tracer"),
        ("pattern_mm zero", 0, lambda S: S["units"].__setitem__("pattern_mm", 0), "pattern_mm must be"),
    ]
    for name, i, f, want in organ_cases:
        S = json.loads(P4[i].read_text(encoding="utf-8"))
        f(S)
        try:
            E, _ = check_scene(P4[i], S, None, False)
        except Exception as ex:
            E = [f"crash {type(ex).__name__}: {ex}"]
        good = (not E) if want is None else any(want in e for e in E)
        ok += good
        print(("PASS " if good else "FAIL ") + name + ("" if good else f" — got {E[:3]}"))
    # V5c: the back from above — neural + somites, pair cut (spec §3, §6, §9)
    src5 = ROOT / "content" / book / "scenes" / "sc-E06.01.02.json"
    S5 = src5.read_text(encoding="utf-8")
    part = lambda S, k: next(p for p in S["parts"] if p.get("kind") == k)
    day = lambda S, d: next(k for k in S["days"] if k["day"] == d)["params"]
    neuro_cases = [
        ("neural original passes", lambda S: None, None),
        ("second site before 14 pairs (part)", lambda S: part(S, "neural").__setitem__("second_min_pairs", 12), "only from 14 pairs"),
        ("second site before 14 pairs (key)", lambda S: day(S, 22).__setitem__("front_second", 0.93), "starts at 14"),
        ("second site that runs back", lambda S: day(S, 28).__setitem__("front_second", 0.95), "runs back"),
        ("first site outside its fronts", lambda S: day(S, 22).__setitem__("front_tail", 0.6), "must lie between"),
        ("somites touching the tube", lambda S: part(S, "somites").__setitem__("gap", 0.1), "gap = 0.1 outside"),
        ("36 pairs", lambda S: day(S, 30).__setitem__("pairs", 36), "outside 0–35"),
        ("the count falls", lambda S: day(S, 25).__setitem__("pairs", 14), "count falls"),
        ("half a pair at a key", lambda S: day(S, 22).__setitem__("pairs", 8.5), "whole number"),
        ("crest from an open tube", lambda S: day(S, 25).__setitem__("crest", 0.2), "tail neuropore is open"),
        ("last pair past the tail", lambda S: day(S, 30).__setitem__("som_pitch", 1.3), "past the tail end"),
        ("length far from the stamp", lambda S: day(S, 24).__setitem__("length_units", 60), "vs stamp"),
        ("first key incomplete", lambda S: day(S, 18).pop("gap_len"), "missing gap_len"),
        ("no curling disclaimer", lambda S: S.__setitem__("disclaimers", ["colours illustrative", "crest cells drawn larger"]), "body curling"),
        ("somites before neural", lambda S: S["parts"].reverse(), "needs a neural part before it"),
        ("pair cut without a slab", lambda S: S["cut"].pop("slab_mm"), "slab_mm"),
        ("pair cut lengthwise", lambda S: S["cut"].__setitem__("axis", "y"), "axis must be x"),
        ("cut still without a pair cut", lambda S: S["cut"].pop("pair"), "must be a day, or"),
        ("gap past the head end", lambda S: day(S, 28).update(gap_at=0.9, gap_len=0.24), "inside a closed stretch"),
        ("gap where the tube is still open", lambda S: day(S, 22).update(gap_at=0.25, gap_len=0.05), "inside a closed stretch"),
        ("unknown piece", lambda S: part(S, "neural")["layers"].__setitem__("brain", "neural"), "unknown piece"),
        # V5c part 2: the marked crest cell
        ("crest tracer at another pair", lambda S: part(S, "tracer").__setitem__("pair", 12), "not the cut's pair"),
        ("crest tracer without a pair", lambda S: part(S, "tracer").pop("pair"), "pair 1–35 needed"),
        ("crest tracer in an unknown place", lambda S: part(S, "tracer")["path"][-1].__setitem__("in", "endoderm"), "not one of tube-roof"),
        ("crest tracer that starts outside the tube", lambda S: part(S, "tracer")["path"][0].__setitem__("in", "beside-tube"), "must start in the tube-roof"),
        ("crest tracer that turns back", lambda S: part(S, "tracer")["path"][-1].__setitem__("in", "tube-roof"), "turns back"),
        ("crest tracer before the tube shuts", lambda S: part(S, "tracer")["path"][0].__setitem__("day", 22.6), "still open at pair"),
        ("crest tracer before its pair", lambda S: part(S, "tracer")["path"][0].__setitem__("day", 21), "not formed yet"),
        ("crest tracer in front of the cut face", lambda S: part(S, "tracer")["path"][0].__setitem__("x", -0.5), "x must be 0–1"),
    ]
    for name, f, want in neuro_cases:
        S = json.loads(S5)
        f(S)
        try:
            E, _ = check_scene(src5, S, None, False)
        except Exception as ex:
            E = [f"crash {type(ex).__name__}: {ex}"]
        good = (not E) if want is None else any(want in e for e in E)
        ok += good
        print(("PASS " if good else "FAIL ") + name + ("" if good else f" — got {E[:3]}"))
    # V5d: the curved loft (spec §6 › curved path)
    src6 = ROOT / "content" / book / "scenes" / "sc-E06.03.01.json"
    S6 = json.loads(src6.read_text(encoding="utf-8"))
    curved_cases = [
        ("curved original passes", lambda S: None, None),
        ("curved bend names no param", lambda S: S["days"][0]["params"].pop("curl"), "missing or not numbers"),
        ("curved bend from after to", lambda S: S["days"][2]["params"].update(curl_a=30, curl_b=-30), "from must lie before to"),
        ("curved band without half-thickness", lambda S: ol(S, "neural")["keys"]["22"][3].pop(), "half-thickness"),
        ("curved field of a straight loft", lambda S: ol(S, "heart").__setitem__("mirror", True), "not on a curved path"),
        ("curved days outside the scene", lambda S: ol(S, "liver").__setitem__("days", [12, 35]), "inside the scene's days"),
        ("curved ride too short", lambda S: ol(S, "stalk")["ride"]["tail"].pop(), "ride {tail|head"),
        ("curved body far from the stamp", lambda S: S["days"][3].__setitem__("size_mm", 9), "body extent"),
        ("curved outline crosses itself between keys", lambda S: ol(S, "heart")["keys"].__setitem__("28", ol(S, "heart")["keys"]["28"][14:] + ol(S, "heart")["keys"]["28"][:14][::-1]), "crosses itself"),
        ("curved off_x a word", lambda S: S["days"][0]["params"].__setitem__("off_x", "a"), "off_x must be a number"),
        ("curved bend deg null", lambda S: curved_of(S)["path"]["bends"][0].__setitem__("deg", None), "finite numbers or param names"),
        ("curved length a list", lambda S: curved_of(S)["path"].__setitem__("length_mm", [1]), "finite numbers or param names"),
        ("curved keys a list", lambda S: ol(S, "heart").__setitem__("keys", []), "needs outlines"),
        ("curved path a word", lambda S: curved_of(S).__setitem__("path", "curved"), "path is an object"),
        ("curved path null", lambda S: curved_of(S).__setitem__("path", None), "path is an object"),
        ("curved outline not an object", lambda S: curved_of(S)["outlines"].append(3), "part and outline is an object"),
        ("curved point not finite", lambda S: ol(S, "heart")["keys"]["28"][0].__setitem__(0, float("nan")), "numbers"),
        ("curved path field unknown", lambda S: curved_of(S)["path"].__setitem__("twist", 1), "not on a curved path"),
        ("curved outline in one place", lambda S: ol(S, "heart")["keys"].__setitem__("28", [[1, 1]] * len(ol(S, "heart")["keys"]["28"])), "all one place"),
        ("curved villi refused", lambda S: S["parts"].append({"kind": "villi", "on": "heart", "layer": "heart"}), "cannot carry villi"),
        ("mark twice", lambda S: S["parts"].append(dict(next(q for q in S["parts"] if q["kind"] == "mark"))), "one per scene"),
        ("curved tracer refused", lambda S: S["parts"].append({"kind": "tracer", "id": "t-x", "layer": "heart", "path": []}), "cannot carry a marked cell"),
        ("mark round a drawn piece", lambda S: S["parts"][1].__setitem__("on", "heart"), "must be a place"),
        ("curved nine toggle layers", lambda S: S["layers"].append({"id": "x1", "token": "ctx", "label": "X"}), "toggle layers"),
    ]
    # V5e: the growth strip (form) and the diaphragm (levels, loft days / step / fuse / rim_mm, ctx in segment mode, blend, illustrative slice)
    P7 = [ROOT / "content" / book / "scenes" / f"{i}.json" for i in ("sc-E06.00.01", "sc-E07.05.01")]
    fo = lambda S, i: next(t for p in S["parts"] if p["kind"] == "form" for t in p["tubes"] if t["id"] == i)
    lv = lambda S: next(p for p in S["parts"] if p["kind"] == "levels")
    v5e_cases = [
        ("growth strip original passes", 0, lambda S: None, None),
        ("diaphragm original passes", 1, lambda S: None, None),
        ("form body far from the stamp", 0, lambda S: [q.__setitem__(2, q[2] * 0.7) for i in ("trunk", "head") for q in fo(S, i)["keys"]["56"]], "of the stamp"),
        ("form point counts differ", 0, lambda S: fo(S, "arm")["keys"]["56"].pop(), "point counts differ"),
        ("form key not a scene day", 0, lambda S: fo(S, "arm")["keys"].__setitem__("30", None), "not a scene key day"),
        ("form thickness zero", 0, lambda S: fo(S, "arm")["keys"]["56"][0].__setitem__(3, 0), "a > 0"),
        ("form tube along its across axis", 0, lambda S: fo(S, "trunk").__setitem__("across", "z"), "runs along its own"),
        ("form repeated tube id", 0, lambda S: fo(S, "nose").__setitem__("id", "face"), "tube ids repeat"),
        ("form no size tube", 0, lambda S: [fo(S, i).pop("size") for i in ("trunk", "head")], "size: true"),
        ("form point far out", 0, lambda S: fo(S, "cord")["keys"]["56"][3].__setitem__(0, 3), "body lengths out"),
        ("form twice", 0, lambda S: S["parts"].append(dict(S["parts"][0])), "one per scene"),
        ("form label on a missing tube", 0, lambda S: S["labels"][0].__setitem__("at", "wing"), "drawn by no part"),
        ("turn out of range", 0, lambda S: S["days"][1]["params"].__setitem__("turn", 400), "outside"),
        ("blend on the first key", 0, lambda S: S["days"][0].__setitem__("blend", True), "blend must be"),
        ("levels mark past the names", 1, lambda S: lv(S).__setitem__("mark", [0, 40]), "mark must be"),
        ("levels without level", 1, lambda S: S["days"][0]["params"].pop("level"), "params.level"),
        ("levels level past the last name", 1, lambda S: S["days"][3]["params"].__setitem__("level", 30), "past the last name"),
        ("loft step backwards", 1, lambda S: ol(S, "folds").__setitem__("step", {"112": [0.5, 0.2]}), "step must be"),
        ("loft step on a day that is no key", 1, lambda S: ol(S, "folds").__setitem__("step", {"100": [0, 0.5]}), "step must be"),
        ("loft days outside the scene", 1, lambda S: ol(S, "muscle").__setitem__("days", [80, 300]), "days must be"),
        ("fuse on an unmirrored piece", 1, lambda S: ol(S, "plate").__setitem__("fuse", True), "fuse must be"),
        ("rim zero", 1, lambda S: ol(S, "weak").__setitem__("rim_mm", 0), "rim_mm must be"),
        ("rim twice", 1, lambda S: ol(S, "cava").__setitem__("rim_mm", 0.1), "one per scene"),
        ("illustrative slice without its disclaimer", 1, lambda S: S.__setitem__("disclaimers", [d for d in S["disclaimers"] if "size illustrative" not in d]), "only in a scene with `orient`"),
        ("rim on an undrawn piece", 1, lambda S: ol(S, "weak").__setitem__("draw", False), "not drawn"),
        ("unknown loft field", 1, lambda S: ol(S, "cava").__setitem__("rims", 1), "unknown field"),
        ("fuse away from the midline", 1, lambda S: ol(S, "weak").update(fuse=True, mirror=True), "reaches the midline"),
        ("levels layer is a list", 1, lambda S: next(p for p in S["parts"] if p["kind"] == "levels").__setitem__("layer", ["levels"]), "not in layers"),
        ("levels with 5000 names", 1, lambda S: next(p for p in S["parts"] if p["kind"] == "levels").__setitem__("names", [f"n{i}" for i in range(5000)]), "2–40"),
        ("form tube id is a list", 0, lambda S: next(p for p in S["parts"] if p["kind"] == "form")["tubes"][0].__setitem__("id", ["x"]), "text id and layer"),
        ("form tube points on one spot", 0, lambda S: [q.__setitem__(slice(0, 3), [0, 0, 0]) for q in next(iter(next(p for p in S["parts"] if p["kind"] == "form")["tubes"][0]["keys"].values()))], "one spot"),
        ("form with size 0", 0, lambda S: S["days"][1].__setitem__("size_mm", 0), "must be > 0"),
        ("germ token beside the diaphragm", 1, lambda S: S["layers"][4].__setitem__("token", "meso"), "never mixed"),
    ]
    for name, i, f, want in v5e_cases:
        S = json.loads(P7[i].read_text(encoding="utf-8"))
        f(S)
        try:
            E, _ = check_scene(P7[i], S, None, False)
        except Exception as ex:
            E = [f"crash {type(ex).__name__}: {ex}"]
        good = (not E) if want is None else any(want in e for e in E)
        ok += good
        print(("PASS " if good else "FAIL ") + name + ("" if good else f" — got {E[:3]}"))
    fx = json.loads(form.FIX.read_text(encoding="utf-8"))
    good = all(form.numbers(float(d)) == w for d, w in fx["want"].items())
    ok += good
    print(("PASS " if good else "FAIL ") + "form numbers = the fixture the app's own test reads")
    global CURVED_STEP
    step = CURVED_STEP
    for name, f, want in curved_cases:
        S = copy.deepcopy(S6)
        CURVED_STEP = step if want is None else 0.5   # a broken copy needs only the halfway sample (the real one keeps them all)
        f(S)
        try:
            E, _ = check_scene(src6, S, None, False)
        except Exception as ex:
            E = [f"crash {type(ex).__name__}: {ex}"]
        good = (not E) if want is None else any(want in e for e in E)
        ok += good
        print(("PASS " if good else "FAIL ") + name + ("" if good else f" — got {E[:3]}"))
    CURVED_STEP = step
    fx = json.loads((Path(__file__).with_name("curved-fixture.json")).read_text(encoding="utf-8"))   # the same scene and numbers as the in-app test in src/js/91-tests.js
    got = {o["id"]: P for o, P in curved.shapes_at(fx["scene"], fx["scene"]["parts"][0], fx["day"])}
    good = list(got) == list(fx["want"]) and all(math.dist(a, b) < 1e-4 for k in got for a, b in zip(got[k], fx["want"][k]))
    ok += good
    print(("PASS " if good else "FAIL ") + "curved shapes = the engine's numbers")
    n = 2 + len(v5e_cases) + len(curved_cases) + len(cases) + len(loft_cases) + len(sac_cases) + len(organ_cases) + len(neuro_cases)
    print(f"selftest: {ok}/{n}")
    return 0 if ok == n else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--book", default="E")
    ap.add_argument("--only")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--debug", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest(a.book)
    sdir = ROOT / "content" / a.book / "scenes"
    files = sorted(p for p in sdir.glob("sc-*.json") if not a.only or p.stem == a.only)
    if a.dry_run:
        print(f"would check {len(files)} scene(s) in {sdir.relative_to(ROOT)}: " + ", ".join(p.stem for p in files))
        return 0
    concepts = None
    if not a.preview:
        m = json.loads((ROOT / "content" / a.book / "map.json").read_text(encoding="utf-8"))
        concepts = {c["id"] for c in m["concepts"]}
    errors, warns, lines = 0, 0, []
    idx = json.loads((sdir / "index.json").read_text(encoding="utf-8"))
    listed = {s["id"]: s for s in idx.get("scenes", [])}
    for p in files:
        raw = p.read_text(encoding="utf-8")
        try:
            S = json.loads(raw)
        except json.JSONDecodeError as ex:
            errors += 1
            lines.append(f"- **{p.stem}**: ❌ not valid JSON ({ex})")
            continue
        if a.debug:
            print(f"── {p.stem}")
        try:
            E, W = check_scene(p, S, concepts, a.debug)
        except Exception as ex:   # a malformed file is a report line, not a traceback
            E, W = [f"could not check: {type(ex).__name__}: {ex}"], []
        for m in HEX_RE.findall(raw):
            E.append(f"colour value {m} in the scene file — use a layer token (B3)")
        ent = listed.get(S.get("id"))
        if not ent:
            E.append("not listed in index.json")
        else:
            for f in ("title", "cards"):
                if ent.get(f) != S.get(f):
                    E.append(f"index.json {f} differs from the scene")
            if S.get("days") and ent.get("days") != [S["days"][0]["day"], S["days"][-1]["day"]]:
                E.append("index.json days differ from the scene's first/last key")
        errors += len(E); warns += len(W)
        lines.append(f"- **{p.stem}** v{S.get('version')}: " + ("✅" if not E else f"❌ {len(E)}") + (f" · {len(W)} note(s)" if W else ""))
        lines += [f"  - ❌ {e}" for e in E] + [f"  - ≈ {w}" for w in W]
    if not a.only:
        for sid in listed:
            if not (sdir / f"{sid}.json").exists():
                errors += 1
                lines.append(f"- ❌ index.json lists {sid} but the file is missing")
    out = ROOT / "out" / "scene-check"
    out.mkdir(parents=True, exist_ok=True)
    rep = f"# Scene check\n\n{len(files)} scene(s) · {errors} error(s) · {warns} note(s)\n\n" + "\n".join(lines) + "\n"
    (out / "report.md").write_text(rep, encoding="utf-8")
    print(rep)
    print(("FAIL" if errors else "PASS") + f": {errors} errors · report out/scene-check/report.md")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
