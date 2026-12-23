#!/usr/bin/env python3
"""Biology Studio — authoring helper for scene sc-E08.04.02 "The placental membrane" (V5b part 2, D-125, D-143). Owner doc: docs/scene-spec.md §6 `loft`.

Writes content/E/scenes/sc-E08.04.02.json: one villus cut across, with the mother's blood around it — four layers between the two bloods early on, two in
many villi from month 4. Segment mode (placenta organ); the fetal layers are told apart by shade + pattern + label (spec §5).
Facts: studio-docs/claude/drafts/v5-scene-facts-draft.md rows H1–H2 (own words, book sections cited). Every size here is illustrative (Q9): no thickness
or villus width is cited, so the scale bar shows no number (`drawn`: "illustrative" on every key).

Coordinates are [y, z] in the section plane, 1 unit = 1 µm (mm_per_unit 0.001); the outlines are extruded along x into a short length of villus.
Each layer inside another stands further out of the cut face (`rise_mm`), so the section reads as steps, outside → inside.

Run from the repo root:  python tools/scenes/sc_E08_04_02.py [--dry-run] [--debug] [--only <outline id>] [--preview]
Then: python tools/scene-check/check.py --only sc-E08.04.02  ·  python tools/stills/stills.py --only sc-E08.04.02
EDIT: sizes per key in KEY, capillaries in CAPS, labels/facts/disclaimers in scene().
"""
import math, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "content" / "E" / "scenes" / "sc-E08.04.02.json"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sc_E08_03_01 import r2   # noqa: E402
from sc_E08_04_01 import cli   # noqa: E402

N = 72          # points round a closed outline
D2R = math.pi / 180
LEN = 0.028     # mm: length of villus drawn
# EDIT: per key (units ≈ µm, illustrative) — R villus radius · syn syncytium thickness · cyt cytotrophoblast cell half-height (0 = gone)
KEY = {28: dict(R=58, syn=7.5, cyt=5.2), 84: dict(R=54, syn=6.5, cyt=4.2), 112: dict(R=46, syn=3.6, cyt=0)}
DAYS = sorted(KEY)
# EDIT: capillaries — angle (deg), per key [distance of the centre from the villus centre, radius along it, radius across it]; wall thickness WALL
CAPS = [(100, {28: [17, 8.5, 9.5], 84: [21, 9.5, 11], 112: [27.3, 14.5, 17.5]}),
        (222, {28: [18, 8.0, 8.5], 84: [22, 9.5, 11], 112: [28.5, 14.0, 17.0]}),
        (340, {28: [16, 7.5, 8.0], 84: [20.5, 9.0, 10.5], 112: [28.2, 14.0, 17.0]})]
WALL = {28: 2.6, 84: 2.6, 112: 2.3}
NCYT = 18       # cytotrophoblast cells round the villus


def wob(R, a, amp=0.018):
    """A slightly uneven circle (fixed waves, so the villus does not look machined)."""
    return R * (1 + amp * math.sin(3 * a + 0.7) + 0.6 * amp * math.sin(5 * a + 2.1))


def ring(R, n=N):
    return [(wob(R, 2 * math.pi * i / n) * math.cos(2 * math.pi * i / n), wob(R, 2 * math.pi * i / n) * math.sin(2 * math.pi * i / n)) for i in range(n)]


def oval(ang, c, ra, rt, n=36):
    a = ang * D2R; ca, sa = math.cos(a), math.sin(a)
    return [((c + ra * math.cos(t)) * ca - rt * math.sin(t) * sa, (c + ra * math.cos(t)) * sa + rt * math.sin(t) * ca) for t in (2 * math.pi * i / n for i in range(n))]


def cell(i, d):
    """One cytotrophoblast cell: a rounded block just inside the syncytium."""
    k = KEY[d]
    if not k["cyt"]: return None
    a = 2 * math.pi * (i + 0.5) / NCYT; r = wob(k["R"], a) - k["syn"] - k["cyt"] - 0.4
    half = math.pi * r / NCYT - 0.55                      # a small gap: these are separate cells
    ca, sa = math.cos(a), math.sin(a); P = []
    for j in range(20):
        t = 2 * math.pi * j / 20; c, s = math.cos(t), math.sin(t)
        u = k["cyt"] * math.copysign(abs(c) ** 0.45, c); v = half * math.copysign(abs(s) ** 0.45, s)
        P.append(((r + u) * ca - v * sa, (r + u) * sa + v * ca))
    return P


def pieces(d):
    k = KEY[d]; o = {}
    B = 76
    o["blood"] = [(B * math.copysign(abs(math.cos(t)) ** 0.5, math.cos(t)), 0.92 * B * math.copysign(abs(math.sin(t)) ** 0.5, math.sin(t))) for t in (2 * math.pi * (i + 0.5) / N for i in range(N))]
    o["syncytium"] = ring(k["R"])
    o["core"] = ring(k["R"] - k["syn"])
    for i in range(NCYT): o[f"cyto-{i + 1}"] = cell(i, d)
    for i, (ang, q) in enumerate(CAPS):
        c, ra, rt = q[d]
        o[f"wall-{i + 1}"] = oval(ang, c, ra, rt)
        o[f"lumen-{i + 1}"] = oval(ang, c, ra - WALL[d], rt - WALL[d])
    sq = lambda y, z, h=0.6: [(y - h, z - h), (y + h, z - h), (y + h, z + h), (y - h, z + h)]
    o["at-blood"] = sq(-56, 44)
    a = 40 * D2R; r = k["R"] - k["syn"] / 2
    o["at-syncytium"] = sq(wob(r, a) * math.cos(a), wob(r, a) * math.sin(a))
    a = 285 * D2R; r = 0.55 * k["R"] if d < 112 else 0.62 * k["R"]
    o["at-core"] = sq(r * math.cos(a), r * math.sin(a))
    ang, q = CAPS[1]; c, ra, rt = q[d]; a = ang * D2R     # the capillary wall on its outer side, where it faces the syncytium
    o["at-wall"] = sq((c + ra - WALL[d] / 2) * math.cos(a), (c + ra - WALL[d] / 2) * math.sin(a), 0.4)
    return o


RISE = {"blood": 0, "syncytium": 0.004, "core": 0.007, "cyto": 0.009, "wall": 0.011, "lumen": 0.013}   # EDIT: mm each layer stands out of the cut face
OUTLINES = [("blood", "mblood", True), ("syncytium", "syncytium", True), ("core", "core", True),
            *[(f"cyto-{i + 1}", "cyto", True) for i in range(NCYT)],
            *[(f"wall-{i + 1}", "endothelium", True) for i in range(len(CAPS))], *[(f"lumen-{i + 1}", "fblood", True) for i in range(len(CAPS))],
            ("at-blood", "mblood", False), ("at-syncytium", "syncytium", False), ("at-core", "core", False), ("at-wall", "endothelium", False)]
RISE_AT = {"at-blood": 0, "at-syncytium": 0.004, "at-core": 0.007, "at-wall": 0.011}


def scene():
    P = {d: pieces(d) for d in DAYS}
    outs = []
    for oid, layer, draw in OUTLINES:
        o = {"id": oid, "layer": layer}
        if not draw: o["draw"] = False
        rise = RISE_AT.get(oid, RISE.get(oid.split("-")[0], 0))
        if rise: o["rise_mm"] = rise
        if oid == "blood": o["surround"] = True   # it fills the stage: labels may sit on it (else a phone shows only two)
        o["keys"] = {str(d): (r2(P[d][oid]) if P[d][oid] else None) for d in DAYS}
        outs.append(o)
    F = "s-placenta-fetal"
    return {
        "spec": 1, "id": "sc-E08.04.02", "version": 1, "book": "E",
        "cards": ["E08.04.02"],
        "title": "The placental membrane",
        "summary": "One villus cut across, with the mother's blood around it: four layers lie between the two bloods early on, and only two in many villi from month 4.",
        "units": {"mm_per_unit": 0.001, "pattern_mm": 0.022},
        "mode": "segment", "organ": "placenta", "orient": "none",
        "days": [
            {"day": 28, "stage": "CS12", "size_mm": 5, "cite": "E06.06 Tbl 6.4 · R06 CS12", "mark": "✔✔", "drawn": "illustrative", "params": {}},
            {"day": 84, "stage": None, "week": 12, "size_mm": 80, "cite": "E08.01 Tbl 8.1 · R05li", "mark": "✔✔", "drawn": "illustrative", "params": {}},
            {"day": 112, "stage": None, "week": 16, "size_mm": 140, "cite": "E08.01 Tbl 8.1", "mark": "✔", "drawn": "illustrative", "params": {}},
        ],
        "start_day": 28,
        "layers": [
            {"id": "mblood", "token": "s-placenta-maternal-blood", "label": "Maternal blood"},
            {"id": "syncytium", "token": F, "pattern": "dots", "label": "Syncytium"},
            {"id": "cyto", "token": F, "shade": "light", "pattern": "rings", "label": "Cytotrophoblast"},
            {"id": "core", "token": F, "shade": "dark", "pattern": "speck", "label": "Connective tissue"},
            {"id": "endothelium", "token": F, "shade": "light", "pattern": "hatch", "label": "Capillary lining (endothelium)"},
            {"id": "fblood", "token": "s-placenta-fetal-blood", "label": "Fetal blood"},
        ],
        "parts": [{"kind": "loft", "path": {"kind": "straight", "length_mm": LEN}, "outlines": outs}],
        "labels": [
            {"layer": "mblood", "at": "at-blood", "text": "Maternal blood", "days": [28, 100], "priority": 2},
            {"layer": "mblood", "at": "at-blood", "text": "Maternal blood", "days": [100.01, 112], "priority": 1},
            {"layer": "syncytium", "at": "at-syncytium", "text": "Syncytium", "priority": 1},
            {"layer": "cyto", "at": "cyto-8", "text": "Cytotrophoblast", "days": [28, 100], "priority": 1},
            {"layer": "core", "at": "at-core", "text": "Connective tissue", "days": [28, 100], "priority": 1},
            {"layer": "core", "at": "at-core", "text": "Connective tissue", "days": [100.01, 112], "priority": 2},
            {"layer": "endothelium", "at": "at-wall", "text": "Capillary lining", "priority": 1},
            {"layer": "fblood", "at": "lumen-1", "text": "Fetal blood", "days": [28, 100], "priority": 2},
            {"layer": "fblood", "at": "lumen-1", "text": "Fetal blood", "days": [100.01, 112], "priority": 1},
        ],
        "facts": [
            {"text": "At first four layers separate the two bloods: the lining of the fetal capillary (endothelium), the connective tissue in the villus core, the cytotrophoblast, and the syncytium.", "cite": "E08.04", "mark": "✔"},
            {"text": "From month 4 the membrane thins: in many villi the capillary lining comes to lie right against the syncytium, so only these two layers are left.", "cite": "E08.04", "mark": "✔"},
            {"text": "The mother's blood washes the outer surface of the villus, the syncytium, directly. A placenta built this way is called haemochorial.", "cite": "E08.04", "mark": "✔"},
            {"text": "The two bloods do not normally mix: substances cross the layers between them.", "cite": "E08.04", "mark": "✔"},
        ],
        "camera": {"azimuth_deg": 24, "elevation_deg": 16, "fit_mm": 0.19, "phone": {"zoom": 1.0, "shift": 0.06}},
        "views": [{"id": "cut", "label": "Cut face", "azimuth_deg": 0, "elevation_deg": 0}],
        "cut": {"axis": "x", "at": 0.0, "on": False},
        "disclaimers": [
            "size and layer thickness illustrative: no cited size",
            "colours: fetal vs maternal; shades tell the fetal layers apart",
            "each layer stands out in a step so it can be seen; in the body the cut is flat",
            "one short piece of one villus; the mother's blood really fills the space around it",
            "from month 4 many villi, not all, thin to two layers",
            "blood cells, the villus surface's fine folds and other core cells are not drawn",
            "no direction key: a villus can point any way; the stamp gives the embryo's or fetus's length",
        ],
        "stills": DAYS,
        "debug": False,
    }


if __name__ == "__main__":
    sys.exit(cli(scene, OUT))
