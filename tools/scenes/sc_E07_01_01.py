#!/usr/bin/env python3
"""Biology Studio — authoring helper for scene sc-E07.01.01 "A tube on a tube" (V5a, D-125, D-130). Owner doc: docs/scene-spec.md §6 `loft`.

Writes content/E/scenes/sc-E07.01.01.json: a thin slice across the middle of the trunk, days 18 → 28. The JSON is what the app, stills and
scene-check read; this script only turns a few control points per structure into the dense outlines the `loft` part needs (same point count
on every day, so the viewer can ease them). Facts: claude/drafts/v5-scene-facts-draft.md rows A1–A6 (own words, book sections cited).

Coordinates are [y, z] in scene units (1 unit = 0.1 mm): + y = the embryo's left (each half is mirrored to the right), + z = dorsal.
Every structure is drawn for the left half only, from the midline outward; `mirror` draws the right half.

Run from the repo root:  python tools/scenes/sc_E07_01_01.py [--dry-run] [--debug] [--only <outline id>] [--preview]
  --dry-run  print the outline sizes, write nothing   --debug  print every key's control points   --only  print one outline
  --preview  (kept for the tool convention, I5) same as --dry-run
Then: python tools/scene-check/check.py --only sc-E07.01.01  ·  python tools/stills/stills.py --only sc-E07.01.01
EDIT: shapes in KEYS below (one dict per day), thicknesses in T, facts/labels/disclaimers in the scene dict at the bottom.
"""
import argparse, json, math, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "content" / "E" / "scenes" / "sc-E07.01.01.json"
for _f in (sys.stdout, sys.stderr):
    if hasattr(_f, "reconfigure"): _f.reconfigure(encoding="utf-8")

# ---------- curve helpers ----------
def catmull(ctrl, n):
    """Open Catmull-Rom curve through ctrl, resampled to n points evenly by arc length."""
    P = [ctrl[0]] + list(ctrl) + [ctrl[-1]]
    dense = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(24):
            t = k / 24
            dense.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t
                                      + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in (0, 1)))
    dense.append(tuple(ctrl[-1]))
    L = [0.0]
    for a, b in zip(dense, dense[1:]):
        L.append(L[-1] + math.dist(a, b))
    out, j = [], 0
    for i in range(n):
        s = L[-1] * i / (n - 1)
        while j < len(L) - 2 and L[j + 1] < s:
            j += 1
        seg = (L[j + 1] - L[j]) or 1
        t = (s - L[j]) / seg
        out.append((dense[j][0] + (dense[j + 1][0] - dense[j][0]) * t, dense[j][1] + (dense[j + 1][1] - dense[j][1]) * t))
    return out


def ribbon(ctrl, n, t_left, t_right=None):
    """A band along a centre curve: left side (left normal of the travel direction) then the right side back → closed outline of 2n points.
    t_left / t_right: a number or f(y, z) → half-thickness on that side."""
    c = catmull(ctrl, n)
    tl = t_left if callable(t_left) else (lambda y, z, v=t_left: v)
    tr_ = t_right if t_right is not None else t_left
    tr = tr_ if callable(tr_) else (lambda y, z, v=tr_: v)
    L, R = [], []
    for i, (y, z) in enumerate(c):
        a, b = c[max(0, i - 1)], c[min(len(c) - 1, i + 1)]
        dy, dz = b[0] - a[0], b[1] - a[1]
        d = math.hypot(dy, dz) or 1
        ny, nz = -dz / d, dy / d                      # left normal
        L.append((y + ny * tl(y, z), z + nz * tl(y, z)))
        R.append((y - ny * tr(y, z), z - nz * tr(y, z)))
    out = Band(L + R[::-1])
    out.c, out.tl, out.tr = c, [tl(y, z) for y, z in c], [tr(y, z) for y, z in c]   # kept so a between-key can blend the centre line (G-Eng)
    return out


class Band(list):
    """A ribbon outline that remembers its centre line and half-thicknesses."""


def offset(c, tl, tr):
    L, R = [], []
    for i, (y, z) in enumerate(c):
        a, b = c[max(0, i - 1)], c[min(len(c) - 1, i + 1)]
        dy, dz = b[0] - a[0], b[1] - a[1]
        d = math.hypot(dy, dz) or 1
        ny, nz = -dz / d, dy / d
        L.append((y + ny * tl[i], z + nz * tl[i]))
        R.append((y - ny * tr[i], z - nz * tr[i]))
    return L + R[::-1]


def between(A, B, u=0.5):
    """A key between two keys: bands blend their centre lines and re-offset (the band keeps its thickness, no fold-over); other shapes blend point by point."""
    out = {}
    for k in A:
        a, b = A[k], B.get(k)
        if a is None or b is None:
            out[k] = a if b is None else None
        elif isinstance(a, Band) and isinstance(b, Band):
            m = lambda x, y: [x[i] + (y[i] - x[i]) * u for i in range(len(x))]
            c = [(p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u) for p, q in zip(a.c, b.c)]
            out[k] = offset(c, m(a.tl, b.tl), m(a.tr, b.tr))
        else:
            out[k] = [(p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u) for p, q in zip(a, b)]
    return out


def blob(cy, cz, ry, rz, n=24, e=2.4):
    """Superellipse (e = 2: ellipse; higher = boxier)."""
    f = lambda v: math.copysign(abs(v) ** (2 / e), v)
    return [(cy + ry * f(math.cos(2 * math.pi * i / n)), cz + rz * f(math.sin(2 * math.pi * i / n))) for i in range(n)]


def arc(cy, cz, r, a0, a1, k):
    """k control points on a circle from angle a0 to a1 (degrees; 0 = + y, 90 = dorsal)."""
    return [(cy + r * math.cos(math.radians(a0 + (a1 - a0) * i / (k - 1))), cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / (k - 1))))
            for i in range(k)]


def bump(x, c, w):
    return math.exp(-((x - c) / w) ** 2)


# ---------- sizes (units; 1 unit = 0.1 mm) — EDIT ----------
T = {"ecto": 0.11, "plate": 0.22, "lat": 0.06, "endo": 0.05, "amnion": 0.035, "yolk": 0.045}   # half-thicknesses
N = {"neural": 14, "surface": 24, "parietal": 30, "visceral": 30, "endoderm": 30, "amnion": 24, "yolk": 24}   # points per side

# ---------- shapes per key day (left half) — EDIT ----------
def day18(cleft=False):
    inner = (lambda y, z: T["lat"] * max(0.0, 1 - 1.0 * bump(y, 2.45, 0.24) - 1.0 * bump(y, 3.05, 0.2))) if cleft else T["lat"]
    return {
        "neural": ribbon([(0, 0.22), (0.4, 0.28), (0.8, 0.31), (1.15, 0.31)], N["neural"], T["plate"]),
        "surface": ribbon([(1.15, 0.2), (2.4, 0.2), (3.65, 0.2)], N["surface"], T["ecto"]),
        "notochord": blob(0, -0.17, 0.19, 0.17, e=2.0),
        "paraxial": blob(0.85, -0.2, 0.52, 0.24, e=2.6),
        "intermediate": blob(1.62, -0.22, 0.22, 0.13, e=2.2),
        # lateral plate: two sheets touching (one solid plate) — the parietal (upper) runs on over the amnion, the visceral (lower) over the yolk sac
        "parietal": ribbon([(1.86, 0.0), (2.8, 0.0), (3.55, 0.0), (3.9, 0.22), (4.04, 0.7)], N["parietal"], T["lat"], inner),
        "visceral": ribbon([(1.86, -0.12), (2.8, -0.12), (3.55, -0.12), (3.9, -0.38), (4.0, -0.85)], N["visceral"], inner, T["lat"]),
        "endoderm": ribbon([(0, -0.55), (1.2, -0.55), (1.9, -0.42), (2.7, -0.25), (3.62, -0.24)], N["endoderm"], T["endo"]),
        "amnion": ribbon([(3.68, 0.26), (3.88, 0.75), (3.3, 1.25), (1.8, 1.55), (0, 1.65)], N["amnion"], T["amnion"]),
        "yolk": ribbon([(3.64, -0.3), (3.85, -0.85), (3.25, -1.4), (1.8, -1.72), (0, -1.82)], N["yolk"], T["yolk"]),
        "cavity": blob(2.45, -0.06, 0.04, 0.03, n=8, e=2) if cleft else None,
        "mesentery": None, "exo": None, "fold": None,
    }


def day20(open_edge=False, folds=0.0):
    """Lateral plate split along its length; at the lateral edge the two layers still meet (day 20) or have parted (day 21: open)."""
    vz = (lambda y: -0.26 - 0.06 * bump(y, 2.8, 0.7)) if True else None
    edge_v = -0.42 if open_edge else -0.12
    if folds <= 0:
        neural = ribbon([(0, 0.2), (0.45, 0.3), (0.85, 0.55), (1.05, 0.9)], N["neural"], T["plate"])
        surf0 = [(1.05, 0.9), (1.35, 0.45), (2.4, 0.2), (3.65, 0.2)]
    else:
        neural = ribbon([(0, 0.18), (0.42, 0.36), (0.66, 0.85), (0.55, 1.32)], N["neural"], T["plate"])
        surf0 = [(0.55, 1.32), (0.98, 1.05), (1.32, 0.5), (2.4, 0.2), (3.65, 0.2)]
    return {
        "neural": neural,
        "surface": ribbon(surf0, N["surface"], T["ecto"]),
        "notochord": blob(0, -0.17, 0.19, 0.17, e=2.0),
        "paraxial": blob(0.9, -0.18, 0.5, 0.26, e=2.6),
        "intermediate": blob(1.64, -0.22, 0.22, 0.13, e=2.2),
        "parietal": ribbon([(1.86, 0.0), (2.8, 0.02), (3.55, 0.0), (3.95, 0.04), (4.22, 0.1)], N["parietal"], T["lat"]),   # tip points out sideways: a dorsal tip folds when blended toward day 24 (G-Eng)
        "visceral": ribbon([(1.86, -0.12), (2.3, -0.24), (2.8, vz(2.8)), (3.3, -0.24), (3.55, edge_v), (3.88, -0.6),
                            (3.98, -1.05)], N["visceral"], T["lat"]),
        "endoderm": ribbon([(0, -0.55), (1.2, -0.55), (1.9, -0.47), (2.7, -0.42), (3.62, -0.5 if open_edge else -0.36)], N["endoderm"], T["endo"]),
        "amnion": ribbon([(3.68, 0.26), (3.88, 0.75), (3.3, 1.25), (1.8, 1.55), (0, 1.65)], N["amnion"], T["amnion"]),
        "yolk": ribbon([(3.64, -0.56 if open_edge else -0.42), (3.82, -1.0), (3.25, -1.5), (1.8, -1.78), (0, -1.88)], N["yolk"], T["yolk"]),
        "cavity": blob(2.75, -0.14, 0.05, 0.04, n=8, e=2),
        "mesentery": None,
        "exo": blob(3.95, -0.25, 0.04, 0.04, n=8, e=2) if open_edge else None,   # just outside the opened edge
        "fold": None,
    }


def day24():
    s = 1.3   # the slice grows; scaled so the scale bar stays exact (orthographic)
    g = lambda P: [(y * s, z * s) for y, z in P]
    return {
        "neural": ribbon(g(arc(0, 1.15, 0.72, -90, 90, 9)), N["neural"], T["plate"] * 0.95),
        "surface": ribbon(g([(0, 2.07), (0.95, 1.98), (1.9, 1.4), (2.7, 0.4), (3.0, -0.8), (2.85, -2.0), (2.45, -2.8), (1.6, -3.25)]), N["surface"], T["ecto"]),
        "notochord": [(y * s, z * s) for y, z in blob(0, 0.0, 0.17, 0.15, e=2.0)],
        "paraxial": [(y * s, z * s) for y, z in blob(1.45, 0.75, 0.45, 0.55, e=2.4)],
        "intermediate": [(y * s, z * s) for y, z in blob(1.42, -0.22, 0.22, 0.16, e=2.2)],
        "parietal": ribbon(g([(0.45, -0.42), (1.2, -0.52), (2.0, -0.5), (2.6, -1.0), (2.72, -1.9), (2.36, -2.62), (1.65, -3.0)]), N["parietal"], T["lat"]),
        "visceral": ribbon(g([(0.45, -0.42), (0.3, -0.6), (0.45, -0.82), (0.74, -1.2), (0.8, -1.75), (0.94, -2.2), (1.04, -2.75)]), N["visceral"], T["lat"]),
        "endoderm": ribbon(g([(0, -0.92), (0.4, -1.0), (0.6, -1.35), (0.64, -1.8), (0.84, -2.28)]), N["endoderm"], T["endo"]),
        "amnion": ribbon(g([(1.62, -3.36), (2.7, -3.4), (3.6, -2.0), (3.75, 0.5), (2.3, 2.6), (0, 3.0)]), N["amnion"], T["amnion"]),
        "yolk": ribbon(g([(0.86, -2.32), (0.93, -2.9), (0.98, -3.7), (0.7, -4.4), (0, -4.6)]), N["yolk"], T["yolk"]),   # from the gut trough's free edges (G-Sci MUST 1)
        "cavity": [(y * s, z * s) for y, z in blob(1.75, -1.7, 0.05, 0.04, n=8, e=2)],
        "mesentery": None,
        "exo": [(y * s, z * s) for y, z in blob(1.3, -3.3, 0.04, 0.04, n=8, e=2)],     # the opening between fold tip and yolk stalk
        "fold": [(y * s, z * s) for y, z in blob(1.85, -2.9, 0.04, 0.04, n=8, e=2)],
    }


def day28():
    s = 1.5
    g = lambda P: [(y * s, z * s) for y, z in P]
    gut = arc(0, -1.4, 0.56, 83, -90, 8)   # visceral layer around the gut tube (radius 0.56), from the mesentery down the left side
    return {
        "neural": ribbon(g(arc(0, 1.3, 0.78, -90, 90, 9)), N["neural"], T["plate"] * 0.95),
        "surface": ribbon(g([(0, 2.45), (0.95, 2.3), (1.95, 1.7), (2.7, 0.7), (3.02, -0.4), (2.93, -1.8), (2.45, -2.95), (1.3, -3.55), (0, -3.68)]),
                          N["surface"], T["ecto"]),
        "notochord": [(y * s, z * s) for y, z in blob(0, 0.1, 0.17, 0.15, e=2.0)],
        "paraxial": [(y * s, z * s) for y, z in blob(1.5, 0.95, 0.42, 0.62, e=2.4)],
        "intermediate": [(y * s, z * s) for y, z in blob(1.35, -0.15, 0.24, 0.18, e=2.2)],
        "parietal": ribbon(g([(0.35, -0.42), (1.0, -0.5), (1.9, -0.45), (2.55, -0.9), (2.75, -1.8), (2.3, -2.8), (1.2, -3.35), (0, -3.5)]),
                           N["parietal"], T["lat"]),
        "visceral": ribbon(g([(0.35, -0.42), (0.12, -0.55), (0.07, -0.7)] + gut), N["visceral"], T["lat"]),
        "endoderm": ribbon(g(arc(0, -1.4, 0.45, 90, -90, 9)), N["endoderm"], T["endo"]),
        "amnion": ribbon(g([(0, -4.3), (1.6, -4.1), (3.0, -3.1), (3.65, -1.3), (3.6, 0.9), (2.3, 2.7), (0, 3.05)]), N["amnion"], T["amnion"]),
        "yolk": None,   # this slice lies above the connecting stalk: the yolk sac is not in it
        "cavity": [(y * s, z * s) for y, z in blob(1.65, -1.6, 0.05, 0.04, n=8, e=2)],
        "mesentery": [(y * s, z * s) for y, z in blob(0.0, -0.62, 0.03, 0.03, n=8, e=2)],
        "exo": None, "fold": None,
    }


D21, D24 = day20(open_edge=True, folds=1), day24()


def between_c(A, B, k, u=0.5):
    return [(p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u) for p, q in zip(A[k].c, B[k].c)]


def day22():
    K = between(D21, D24, 0.5)
    pc, vc = between_c(D21, D24, "parietal"), between_c(D21, D24, "visceral")
    i = len(pc) // 2
    K["cavity"] = blob((pc[i][0] + vc[i][0]) / 2, (pc[i][1] + vc[i][1]) / 2, 0.04, 0.04, n=8, e=2)   # in the cavity, between the two layers (G-Art r2)
    K["exo"] = blob((pc[-1][0] + vc[-1][0]) / 2, (pc[-1][1] + vc[-1][1]) / 2, 0.04, 0.04, n=8, e=2)   # in the gap between fold tip and yolk stalk
    return K

KEYS = {18: day18(), 19: day18(cleft=True), 20: day20(), 21: D21, 22: day22(), 24: D24, 28: day28()}   # day 22: the body wall halfway round (G-Eng: a straight blend 21 → 24 folded the bands)

OUTLINES = [   # id, layer, mirror, draw, anchor (spec §6) — EDIT
    ("neural", "ectoderm", True, True, 0.25), ("surface", "ectoderm", True, True, 0.42), ("notochord", "notochord", False, True, "centroid"),
    ("paraxial", "paraxial", True, True, "centroid"), ("intermediate", "intermediate", True, True, "centroid"),
    ("parietal", "lateral", True, True, 0.13), ("visceral", "lateral", True, True, 0.3), ("endoderm", "endoderm", True, True, 0.2),
    ("amnion", "sacs", True, True, 0.3), ("yolk", "sacs", True, True, 0.3),
    ("cavity", "lateral", False, False, "centroid"), ("mesentery", "lateral", False, False, "centroid"),
    ("exo", "sacs", False, False, "centroid"), ("fold", "ectoderm", False, False, "centroid"),
]


TRACE_DAYS = [18, 20, 22, 24, 28]   # the trace drill's ◀ ▶ steps (spec §6 tracer: path keys)
TRACE_AT = 0.3                      # where along the visceral band the cell sits (0–1, spec §6 loft anchor) — EDIT


def r2(P):
    return None if P is None else [[round(y, 3), round(z, 3)] for y, z in P]


def scene():
    outlines = []
    for oid, layer, mirror, draw, anchor in OUTLINES:
        o = {"id": oid, "layer": layer, "mirror": mirror}
        if not draw: o["draw"] = False
        if anchor != "centroid": o["anchor"] = anchor
        o["keys"] = {str(d): r2([(max(0.0, y), z) for y, z in K[oid]] if mirror and K[oid] else K[oid]) for d, K in KEYS.items()}   # mirrored halves stop at the midline (G-Eng)
        outlines.append(o)
    cite18 = "E06.01, E06.02 · R06 CS8, R08 (1–1.5 mm)"   # G-Sci MUST 2: Tbl 6.4 puts 16–18 d at CS7
    return {
        "spec": 1, "id": "sc-E07.01.01", "version": 2, "book": "E",
        "cards": ["E07.01.01", "E06.02.01", "E06.02.05", "E06.02.06", "E07.02.01", "E07.02.02", "E07.03.01"],
        "title": "A tube on a tube",
        "summary": "A slice across the trunk, days 18–28: mesoderm in three strips, the lateral plate splits around a new cavity, and the side folds close the body around the gut.",
        "units": {"mm_per_unit": 0.1},
        "days": [
            {"day": 18, "stage": "CS08", "size_mm": 1.25, "cite": cite18, "mark": "✔✔", "fit_mm": 0.7},
            {"day": 19, "stage": "CS08", "size_mm": 1.5, "cite": "E07.02 · R06 CS8–9", "mark": "✔✔", "fit_mm": 0.7},
            {"day": 20, "stage": "CS09", "size_mm": 2.0, "cite": "E07.02, E06.02 · R06 CS9", "mark": "✔✔", "fit_mm": 0.7},
            {"day": 21, "stage": "CS09", "size_mm": 2.5, "cite": "E07.02, E06.02 · R06 CS9–10", "mark": "✔✔", "fit_mm": 0.72},
            {"day": 22, "stage": "CS10", "size_mm": 3.0, "cite": "E07.01, E06.02 · R06 CS10 (2–3.5 mm)", "mark": "✔✔", "fit_mm": 0.98},
            {"day": 24, "stage": "CS11", "size_mm": 3.75, "cite": "E07.01, E06.03", "mark": "✔", "fit_mm": 1.35},
            {"day": 28, "stage": "CS12", "size_mm": 5.0, "cite": "E07.01, E06.06 Tbl 6.4 (28–30 d) · R06 CS12", "mark": "✔✔", "fit_mm": 1.45},
        ],
        "start_day": 18,
        "layers": [
            {"id": "ectoderm", "token": "ecto", "label": "Ectoderm"},
            {"id": "notochord", "token": "meso", "label": "Notochord"},
            {"id": "paraxial", "token": "meso", "label": "Paraxial mesoderm"},
            {"id": "intermediate", "token": "meso", "label": "Intermediate mesoderm"},
            {"id": "lateral", "token": "meso", "ring": True, "label": "Lateral plate mesoderm"},
            {"id": "endoderm", "token": "endo", "label": "Endoderm"},
            {"id": "sacs", "token": "ctx", "opacity": 0.45, "label": "Amnion + yolk sac"},
            {"id": "tracer", "token": "ctx", "ring": True, "label": "Marked cell", "drill": True},   # V5a part 2: drill-only (spec §5) — the E07.02.02 trace
        ],
        "parts": [
            {"kind": "loft", "path": {"kind": "straight", "length_mm": 0.1}, "outlines": outlines},   # no ruler: it lies along x, end-on in a cross-section; the scale bar is always on (spec §8)
            # V5a part 2 (D-125 f): a cell of the lateral plate's lower (yolk-sac-facing) sheet, followed as the sides fold — it rides the
            # visceral layer's anchor (TRACE below), so it ends in the gut wall: the E07.02.02 trace drill. EDIT: TRACE
            {"kind": "tracer", "id": "t-visceral", "layer": "tracer", "radius_mm": 0.006, "min_px": 7, "disclaimer": "marked cell drawn larger",
             "path": [{"day": d, "x": 0, "y": 1, "in": "visceral", "at": TRACE_AT} for d in TRACE_DAYS]},
        ],
        "labels": [
            {"layer": "lateral", "at": "cavity", "text": "Clefts", "days": [19, 19.6], "priority": 1},
            {"layer": "lateral", "at": "cavity", "text": "Intraembryonic cavity", "days": [19.7, 28], "priority": 1},
            {"layer": "lateral", "at": "parietal", "text": "Lateral plate", "days": [18, 19.6], "priority": 1},
            {"layer": "lateral", "at": "parietal", "text": "Parietal layer", "days": [19.7, 21.6], "priority": 2},
            {"layer": "lateral", "at": "parietal", "text": "Parietal layer", "days": [22.4, 28], "priority": 2},
            {"layer": "lateral", "at": "visceral", "text": "Visceral layer", "days": [19.7, 28], "priority": 2},
            {"layer": "lateral", "at": "mesentery", "text": "Dorsal mesentery", "days": [27, 28], "priority": 2},
            {"layer": "paraxial", "at": "paraxial", "text": "Paraxial mesoderm", "days": [18, 22], "priority": 1},
            {"layer": "paraxial", "at": "paraxial", "text": "Somite", "days": [22.1, 28], "priority": 3},
            {"layer": "intermediate", "at": "intermediate", "text": "Intermediate mesoderm", "days": [18, 28], "priority": 1},
            {"layer": "ectoderm", "at": "neural", "text": "Neural groove", "days": [18, 19.6], "priority": 3},
            {"layer": "ectoderm", "at": "neural", "text": "Neural fold", "days": [19.7, 22], "priority": 3},
            {"layer": "ectoderm", "at": "neural", "text": "Neural tube", "days": [22.1, 28], "priority": 3},
            {"layer": "endoderm", "at": "endoderm", "text": "Endoderm", "days": [18, 18.6], "priority": 3},
            {"layer": "endoderm", "at": "endoderm", "text": "Endoderm", "days": [19.5, 23.4], "priority": 3},
            {"layer": "endoderm", "at": "endoderm", "text": "Gut (closing)", "days": [23.5, 26.9], "priority": 2},
            {"layer": "endoderm", "at": "endoderm", "text": "Gut tube", "days": [27, 28], "priority": 2},
            {"layer": "sacs", "at": "exo", "text": "Extraembryonic cavity", "days": [21, 24], "priority": 3},
            {"layer": "ectoderm", "at": "fold", "text": "Body-wall fold", "days": [23, 25], "priority": 3},
            {"layer": "notochord", "at": "notochord", "text": "Notochord", "days": [18, 28], "priority": 3},
            {"layer": "ectoderm", "at": "surface", "text": "Surface ectoderm", "days": [22.1, 28], "priority": 4},
            {"layer": "sacs", "at": "amnion", "text": "Amnion", "days": [24, 28], "priority": 5},
            {"layer": "sacs", "at": "yolk", "text": "Yolk sac", "days": [23, 25], "priority": 5},
        ],
        "facts": [
            {"text": "Around day 18 the mesoderm on each side of the midline lies in three strips: thick paraxial mesoderm, a narrow intermediate strip and the thin lateral plate.",
             "cite": "E06.02", "mark": "✔"},
            {"text": "The neural plate lies over the notochord and already has a midline groove (CS8).", "cite": "E06.01 · R06 CS8", "mark": "✔✔"},
            {"text": "Small clefts open in the lateral plate and run together, splitting it into a parietal (somatic) and a visceral (splanchnic) layer around days 19–20.",
             "cite": "E07.02, E06.02 · R06 CS9", "mark": "✔✔"},
            {"text": "The space between the two layers is the intraembryonic cavity, the future body cavity.", "cite": "E06.02, E07.02 · R06 CS9", "mark": "✔✔"},
            {"text": "Parietal mesoderm and the ectoderm over it are the somatopleure, which builds the body wall; visceral mesoderm and the endoderm under it are the splanchnopleure, which builds the gut wall.",
             "cite": "E07.02 · R06 CS9", "mark": "✔✔"},
            {"text": "The parietal layer runs on into the mesoderm over the amnion, the visceral layer into the mesoderm over the yolk sac.",
             "cite": "E06.02, E07.02", "mark": "✔"},
            {"text": "Around day 21 the cavity opens widely into the extraembryonic cavity outside the embryo (Tier 1 puts this 1–2 days later, within the age error, D-030).",
             "cite": "E07.02 · R06 CS10", "mark": "✔✔"},
            {"text": "Intermediate mesoderm, between the paraxial mesoderm and the lateral plate, goes on to form the kidneys' excretory units and the gonads.",
             "cite": "E06.02 · E16", "mark": "✔"},
            {"text": "By about day 24 the neural tube is closed at this level, the side folds of the body wall swing down toward the ventral midline and the endoderm curls into the gut.",
             "cite": "E07.01, E06.03", "mark": "✔"},
            {"text": "By about day 28 the side folds have met, so at this level the ventral body wall is closed; it stays open only at the connecting stalk. The book's closure is shown; a newer study's later muscle-layer spread is in the card's More (D-043 a).",
             "cite": "E07.01 · R06 CS12, R05z", "mark": "⚑"},
            {"text": "The gut tube hangs from the back wall by the dorsal mesentery, a double layer of visceral mesoderm; at its root the parietal and visceral layers are continuous.",
             "cite": "E07.03, E07.01", "mark": "✔"},
        ],
        "camera": {"azimuth_deg": 180, "elevation_deg": 20, "fit_mm": 0.7, "phone": {"zoom": 1.4, "shift": 0.04}},   # phone zoom: the strips readable (G-A11y MUST 2)
        "views": [{"id": "slice", "label": "Cut face", "azimuth_deg": 180, "elevation_deg": 8},
                  {"id": "above", "label": "From above", "azimuth_deg": 155, "elevation_deg": 45}],
        "cut": {"axis": "x", "at": 0.0, "on": False},
        "disclaimers": [
            "colours illustrative",
            "layer thickness not to scale",
            "the three mesoderm strips share one colour: labels and outlines tell them apart",
            "a thin slice across the middle of the trunk",
            "amnion and yolk sac drawn close to the embryo and cut short",
            "the embryo also curls head to tail; a cross-section shows only the side folds",
            "at day 28 the slice lies above the connecting stalk, so the yolk sac is not in it",
            "one level of the trunk: the neural tube and body wall close at different times at other levels",
            "notochord drawn as a rod from day 18 (at first it sits in the roof of the endoderm)",
            "somite parts, blood vessels and nerves not shown",
        ],
        "stills": [18, 19, 20, 21, 22, 24, 28],
        "debug": False,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--preview", action="store_true")
    ap.add_argument("--debug", action="store_true"); ap.add_argument("--only")
    a = ap.parse_args()
    S = scene()
    for o in S["parts"][0]["outlines"]:
        if a.only and o["id"] != a.only: continue
        sizes = {d: (len(p) if p else None) for d, p in o["keys"].items()}
        print(f"{o['id']:<13} {o['layer']:<13} points {sizes}")
        if a.debug or a.only:
            for d, p in o["keys"].items(): print("   ", d, p)
    if a.dry_run or a.preview:
        return 0
    txt = json.dumps(S, ensure_ascii=False, indent=1)
    txt = re.sub(r"\[\s*(-?[\d.]+),\s*(-?[\d.]+)\s*\]", r"[\1,\2]", txt)                 # one [y,z] pair per token
    txt = re.sub(r"\[\s*((?:\[-?[\d.]+,-?[\d.]+\],?\s*)+)\]", lambda m: "[" + re.sub(r"\s+", "", m.group(1)) + "]", txt)   # a shape on one line
    OUT.write_text(txt + "\n", encoding="utf-8")
    print("wrote", OUT.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
