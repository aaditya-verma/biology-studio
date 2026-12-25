#!/usr/bin/env python3
"""Biology Studio — authoring helper for scene sc-E07.05.01 "The diaphragm from below" (V5e, D-151). Owner doc: docs/scene-spec.md §6 `loft`, `levels`.

Writes content/E/scenes/sc-E07.05.01.json: a slice through the body at the diaphragm, seen from the tail side with the back at the top (owner:
back up everywhere, DSK.q-V5VIEW), day 32 → week 16. Facts: claude/drafts/v5cde-scene-facts-draft.md §3 (own words, book sections cited).

Coordinates are [y, z] in scene units (1 unit = 1 mm, size illustrative): + y = the embryo's left, + z = dorsal (the back).
`half(...)` pieces are drawn for the left side and mirrored; the plate, the vena cava and the weak patch are drawn once.
Order of growth (book, D-043 c): folds → membranes over the open canals → joined to the gut's sheet and the plate (day 49, NOT to each other)
→ they spread over the bare plate and meet → only then does muscle fill the rim (`step` keeps the two apart).

Run from the repo root:  python tools/scenes/sc_E07_05_01.py [--dry-run | --preview] [--debug]
  --dry-run / --preview  print point counts, write nothing   --debug  print every outline
Then: python tools/scene-check/check.py --only sc-E07.05.01  ·  python tools/stills/stills.py --only sc-E07.05.01
EDIT: curves in the block below, layers/labels/facts/disclaimers in scene().
"""
import argparse, json, math, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "content" / "E" / "scenes" / "sc-E07.05.01.json"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sc_E07_01_01 import catmull   # the shared open curve, resampled evenly
for _f in (sys.stdout, sys.stderr):
    if hasattr(_f, "reconfigure"): _f.reconfigure(encoding="utf-8")

r3 = lambda P: [[round(max(-9, y), 3), round(z, 3)] for y, z in P]
def oval(cy, cz, a, b, n=28): return r3([(cy + a * math.cos(i / n * 2 * math.pi), cz + b * math.sin(i / n * 2 * math.pi)) for i in range(n)])
def band(outer, inner, n=30):   # outer curve there, inner curve back: one closed piece
    return r3([(max(0, y), z) for y, z in list(catmull(outer, n)) + list(catmull(inner, n))[::-1]])

# EDIT: the inside of the body wall, left half, from the back to the belly (the canal lies in its upper part)
INNER = [(0, 1.0), (0.35, 1.08), (0.85, 1.36), (1.45, 1.36), (2.05, 1.05), (2.42, 0.4), (2.55, -0.4), (2.4, -1.25), (1.8, -1.95), (0.9, -2.33), (0, -2.42)]
OUTER = [(0, 2.7), (1.3, 2.5), (2.4, 1.86), (3.1, 0.92), (3.3, 0), (3.1, -0.92), (2.4, -1.86), (1.3, -2.5), (0, -2.7)]
# EDIT: the folds, three runs so nothing slides along the wall while they grow: wall = on the body wall (back → side), low = the edge facing the belly
# (side → middle), mid = the edge facing the gut (belly side → back)
FOLDS = {
    32:  {"wall": [(1.15, 1.42), (1.65, 1.40), (2.1, 1.12), (2.42, 0.6), (2.54, 0.05)], "low": [(2.54, 0.05), (2.44, 0.02), (2.32, 0.06)], "mid": [(2.32, 0.06), (2.12, 0.45), (1.92, 0.82), (1.6, 1.12), (1.15, 1.30)]},
    40:  {"wall": [(0.85, 1.42), (1.45, 1.44), (2.1, 1.12), (2.47, 0.42), (2.58, -0.25)], "low": [(2.58, -0.25), (2.35, -0.32), (2.0, -0.2)], "mid": [(2.0, -0.2), (1.66, 0.3), (1.46, 0.68), (1.2, 1.0), (0.85, 1.28)]},
    46:  {"wall": [(0.62, 1.28), (1.3, 1.45), (2.1, 1.12), (2.52, 0.3), (2.6, -0.62)], "low": [(2.6, -0.62), (1.9, -0.68), (1.35, -0.42)], "mid": [(1.35, -0.42), (1.02, 0.0), (0.92, 0.4), (0.84, 0.8), (0.66, 1.12)]},
    49:  {"wall": [(0.12, 1.05), (0.95, 1.44), (2.1, 1.12), (2.56, 0.1), (2.55, -1.0)], "low": [(2.55, -1.0), (1.6, -1.04), (0.7, -0.78), (0.12, -0.5)], "mid": [(0.12, -0.5), (0.12, 0.2), (0.12, 0.98)]},
    112: {"wall": [(0, 1.05), (0.95, 1.44), (2.1, 1.12), (2.56, 0.1), (2.52, -1.1)], "low": [(2.52, -1.1), (1.83, -1.97), (0.92, -2.36), (0, -2.47)], "mid": [(0, -2.47), (0, -0.8), (0, 1.0)]},
}
def fold(v): return r3([(max(0, y), z) for y, z in list(catmull(v["wall"], 26)) + list(catmull(v["low"], 22))[1:] + list(catmull(v["mid"], 20))[1:-1]])
SHEET = {   # EDIT: the gut's sheet hugging the midline (left half) → one crus on each side of the aorta (day 112)
    32:  {"out": [(0.16, 1.12), (0.2, 0.78), (0.42, 0.35), (0.22, -0.1), (0.24, -0.42)], "free": [(0, 1.12), (0, 0.78), (0, 0.35), (0, -0.1), (0, -0.42)]},
    112: {"out": [(0.5, 1.75), (0.62, 1.2), (0.6, 0.6), (0.44, 0.12), (0.12, -0.12)], "free": [(0.27, 1.72), (0.25, 1.36), (0.1, 1.08), (0.0, 0.9), (0.0, -0.1)]},
}
RIM = [(0.62, 1.3), (1.3, 1.53), (2.15, 1.18), (2.63, 0.2), (2.6, -1.1), (1.68, -2.17), (0, -2.54)]   # where muscle meets the wall
CORE = [(0.72, 0.62), (1.1, 0.66), (1.5, 0.45), (1.72, -0.1), (1.62, -0.85), (1.0, -1.42), (0, -1.6)]   # where muscle stops: the central tendon inside it
SLIVER = [(0.62, 1.27), (1.3, 1.5), (2.12, 1.16), (2.6, 0.2), (2.57, -1.09), (1.66, -2.14), (0, -2.51)]
DAYS = [32, 40, 46, 49, 112]
NAMES = [f"C{i}" for i in range(3, 9)][:5] + [f"T{i}" for i in range(1, 10)]   # C3 … C7, T1 … T9


def outlines():
    wall = r3(list(catmull(OUTER, 36)) + list(catmull(INNER, 40))[::-1])
    back = [(2.6, -0.12), (1.9, -0.22), (1.1, -0.24), (0.4, -0.34), (0, -0.36), (-0.4, -0.34), (-1.1, -0.24), (-1.9, -0.22), (-2.6, -0.12)]
    front = [(-2.6, -0.12), (-2.6, -0.8), (-2.3, -1.5), (-1.8, -2.0), (-0.9, -2.38), (0, -2.47), (0.9, -2.38), (1.8, -2.0), (2.3, -1.5), (2.6, -0.8), (2.6, -0.12)]
    plate = r3(list(catmull(back, 30)) + list(catmull(front, 50))[1:-1])
    sh = {str(d): band(v["out"], v["free"], 24) for d, v in SHEET.items()}; sh["49"] = sh["32"]
    P = lambda i, layer, keys, rise, **k: {"id": i, "layer": layer, **k, "rise_mm": rise, "keys": keys}
    sp = lambda i, layer, keys, **k: {"id": i, "layer": layer, "draw": False, **k, "keys": keys}
    return [
        P("wall", "wall", {"32": wall}, 0, mirror=True, fuse=True, anchor=0.34),
        P("plate", "plate", {"32": plate}, 0.04),
        P("folds", "folds", {str(d): fold(v) for d, v in FOLDS.items()}, 0.08, mirror=True, fuse=True, step={"112": [0, 0.45]}),
        P("muscle", "muscle", {"32": None, "49": band(RIM, SLIVER), "112": band(RIM, CORE)}, 0.10, mirror=True, fuse=True, step={"112": [0.5, 1]}, days=[80.6, 112], anchor=0.2),
        P("sheet", "sheet", sh, 0.12, mirror=True, fuse=True, step={"112": [0.5, 1]}, anchor=0.12),
        P("gut", "tubes", {"32": oval(0, 0.35, 0.3, 0.3)}, 0.16, anchor=0.12),
        P("lumen", "tubes", {"32": oval(0, 0.35, 0.13, 0.13)}, 0.2),
        P("aorta", "tubes", {"32": oval(0, 1.36, 0.21, 0.21)}, 0.16),
        P("cava", "tubes", {"32": oval(-0.78, -0.75, 0.25, 0.25)}, 0.16),
        P("weak", "weak", {"32": None, "49": None, "112": oval(1.86, 0.78, 0.26, 0.29)}, 0.14, rim_mm=0.07, days=[111.95, 112]),
        sp("canal", "wall", {"32": oval(-1.05, 0.5, 0.5, 0.4), "46": oval(-0.62, 0.45, 0.12, 0.3)}, days=[32, 48]),
        sp("fold", "folds", {"32": oval(2.02, 0.92, 0.06, 0.06), "40": oval(1.9, 0.92, 0.1, 0.1)}, mirror=True, days=[32, 46]),   # where the name points: clear of the canal's own line
        sp("closed", "folds", {"49": oval(-0.8, 0.62, 0.3, 0.3)}),
        sp("rim-side", "muscle", {"49": oval(-2.6, -0.2, 0.05, 0.2), "112": oval(-2.42, -0.2, 0.05, 0.2)}, days=[90, 112]),
        sp("tendon", "folds", {"112": oval(0.85, -1.1, 0.2, 0.2)}, mirror=True),
        sp("bare", "plate", {"32": oval(0.6, -1.75, 0.3, 0.3)}, mirror=False),
    ]


def scene():
    k = lambda d, stage, mm, cite, mark, level, **x: {"day": d, "stage": stage, **x, "size_mm": mm, "cite": cite, "mark": mark, "drawn": "illustrative", "params": {"level": level}}
    return {
        "spec": 1, "id": "sc-E07.05.01", "version": 1, "book": "E",
        "cards": ["E07.05.01"],
        "title": "The diaphragm from below",
        "summary": "A slice through the body at the diaphragm, seen from the tail side, day 32 to week 16: two folds close the canals beside the gut, meet over the plate, and muscle fills the rim.",
        "units": {"mm_per_unit": 1, "pattern_mm": 1.65},
        "mode": "segment", "organ": "diaphragm",
        "days": [
            k(32, "CS14", 7.5, "E07.04, E07.05 · R06 CS13, R05lg", "✔✔", 2.5),
            k(40, "CS16", 12, "E07.05 · R05qh", "✔✔", 4.5),
            k(46, "CS18", 17, "E07.05 · R05qh", "✔", 10),
            k(49, "CS19", 20, "E07.05 · R05qh", "✔", 10),
            k(112, None, 140, "E07.05, E07.06, E08.01 Tbl 8.1", "✔", 10, week=16, blend=True),
        ],
        "start_day": 32,
        "layers": [
            {"id": "plate", "token": "s-diaphragm-plate", "label": "Septum transversum"},
            {"id": "folds", "token": "s-diaphragm-folds", "label": "Folds, then membranes"},
            {"id": "muscle", "token": "s-diaphragm-muscle", "label": "Muscle cells"},
            {"id": "sheet", "token": "s-diaphragm-sheet", "label": "Oesophageal mesentery"},
            {"id": "wall", "token": "ctx", "label": "Body wall"},
            {"id": "tubes", "token": "ctx", "label": "Gut tube + big vessels"},
            {"id": "levels", "token": "guide", "on": False, "label": "Backbone levels"},
            {"id": "weak", "token": "s-diaphragm-folds", "ring": True, "on": False, "label": "Weak patch (hernia)"},
        ],
        "parts": [
            {"kind": "loft", "path": {"kind": "straight", "length_mm": 0.5}, "outlines": outlines()},
            {"kind": "levels", "layer": "levels", "names": NAMES, "pitch_mm": 0.3, "at": [0, 2.3], "width_mm": 0.22, "mark": [0, 2], "reach_mm": 0.6, "days": [32, 49]},
        ],
        "labels": [
            {"layer": "wall", "at": "canal", "text": "Canal open", "days": [32, 40], "priority": 1},
            {"layer": "wall", "at": "canal", "text": "Canal", "days": [40.1, 47.9], "priority": 1},
            {"layer": "folds", "at": "closed", "text": "Canal closed", "days": [49, 49], "priority": 1},
            {"layer": "folds", "at": "fold", "text": "Folds", "days": [32, 45.9], "priority": 1},
            {"layer": "folds", "at": "folds", "text": "Membranes", "days": [46, 99.9], "priority": 1},
            {"layer": "folds", "at": "tendon", "text": "Central tendon", "days": [100, 112], "priority": 1},
            {"layer": "muscle", "at": "rim-side", "text": "Muscle rim", "days": [90, 112], "priority": 1},
            {"layer": "sheet", "at": "sheet", "text": "Oesophageal mesentery", "days": [32, 80], "priority": 2},
            {"layer": "sheet", "at": "sheet", "text": "Crura", "days": [100, 112], "priority": 2},
            {"layer": "plate", "at": "bare", "text": "Septum transversum", "days": [32, 60], "priority": 1},
            {"layer": "tubes", "at": "gut", "text": "Gut tube", "priority": 4},
            {"layer": "tubes", "at": "aorta", "text": "Aorta", "priority": 5},
            {"layer": "tubes", "at": "cava", "text": "Future vena cava", "days": [32, 60], "priority": 5},
            {"layer": "tubes", "at": "cava", "text": "Vena cava", "days": [60.1, 112], "priority": 5},
            {"layer": "wall", "at": "wall", "text": "Body wall", "priority": 6},
            {"layer": "weak", "at": "weak", "text": "No muscle here", "days": [112, 112], "priority": 1},
            {"layer": "levels", "at": "levels-start", "text": "Neck C3–C5: start", "days": [32, 40], "priority": 4},
            {"layer": "levels", "at": "levels-now", "text": "C7–T1 level", "days": [40, 40], "priority": 2},
            {"layer": "levels", "at": "levels-now", "text": "T4–T8 level", "days": [46, 49], "priority": 2},
        ],
        "facts": [
            {"text": "The septum transversum is a plate that only partly divides chest from belly: beside the gut tube one canal stays open on each side.", "cite": "E07.04, E07.05 · R06 CS13", "mark": "✔✔"},
            {"text": "From the start of week 5 a crescent-shaped fold, the pleuroperitoneal fold, grows from the wall of each canal.", "cite": "E07.05", "mark": "✔"},
            {"text": "By week 7 the folds are thin membranes. They join the gut's sheet (oesophageal mesentery) and the septum transversum, and the canals are closed.", "cite": "E07.05 · R10 ch8 p146, R11 ch11 p332", "mark": "✔"},
            {"text": "In scans of human embryos 11 of 12 canals were still open at Carnegie stage 18 and 9 of 10 were closed at stage 19; day 49 here follows those scans.", "cite": "· R05qh", "mark": "✚"},
            {"text": "Later the two membranes fuse with each other over the plate; together they become the central tendon.", "cite": "E07.05", "mark": "✔"},
            {"text": "The muscle comes from somites at neck levels C3–C5 and fills the rim after the membranes are in place.", "cite": "E07.05, E07.06", "mark": "✔"},
            {"text": "The gut's sheet becomes the crura, the two muscle legs beside the aorta.", "cite": "E07.05, E07.06 · R10 ch8 p148", "mark": "✔"},
            {"text": "In week 4 the plate lies opposite neck levels C3–C5. As the back outgrows the front, the diaphragm ends up much lower.", "cite": "E07.05 · R10 ch8 p148", "mark": "✔"},
            {"text": "Its level in scans: the plate's top between C7 and T1 at stage 16, its highest point between T4 and T8 from 16 mm length on.", "cite": "· R05qh", "mark": "✚"},
            {"text": "In a congenital diaphragmatic hernia part of one membrane usually stays without muscle: a weak patch that belly organs can push through. Most lie on the left.", "cite": "E07.05 CC", "mark": "✔"},
        ],
        "camera": {"azimuth_deg": 194, "elevation_deg": 12, "fit_mm": 7.4, "phone": {"zoom": 1.0, "shift": 0.04}},
        "views": [{"id": "below", "label": "From below", "azimuth_deg": 180, "elevation_deg": 0},
                  {"id": "side", "label": "From the side", "azimuth_deg": 262, "elevation_deg": 14}],
        "cut": {"axis": "x", "at": 0.0, "on": False},
        "disclaimers": [
            "seen from below, back at the top: the body's right is on your right",
            "size illustrative: drawn at one size at every age; the stamp gives the embryo's or fetus's length",
            "colours show the parts of the diaphragm, not germ layers; grey = other tissue",
            "a flat slice: the real diaphragm is a dome, and its parts lie at slightly different levels",
            "the central tendon follows Langman; Moore (ch8 p145) and Larsen (ch11 p333) name the septum transversum instead",
            "both canals drawn closing together; in the two scanned embryos with only one closed, it was the right one",
            "parts stand out in small steps so they can be told apart",
            "between week 7 and week 16 the picture is a blend; only the order is known: membranes first, then muscle, which may arrive earlier than drawn",
            "backbone levels between the labelled days are estimates; the ladder is not to scale",
            "the weak patch is one example, at the back on the left; its size and place vary",
            "heart, lungs, liver and the membranes beside the heart are not drawn",
        ],
        "stills": DAYS,
        "debug": False,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for f in ("--dry-run", "--preview", "--debug"): ap.add_argument(f, action="store_true")
    a = ap.parse_args(); S = scene()
    for o in S["parts"][0]["outlines"]:
        print(o["id"], {d: (len(P) if P else None) for d, P in o["keys"].items()})
        if a.debug: print(json.dumps(o["keys"]))
    if a.dry_run or a.preview: return 0
    txt = json.dumps(S, ensure_ascii=False, indent=1)
    txt = re.sub(r"\[\s*(-?[\d.]+),\s*(-?[\d.]+)\s*\]", r"[\1,\2]", txt)
    txt = re.sub(r"\[\s*((?:\[-?[\d.]+,-?[\d.]+\],?\s*)+)\]", lambda m: "[" + re.sub(r"\s+", "", m.group(1)) + "]", txt)
    OUT.write_text(txt + "\n", encoding="utf-8", newline="\n"); print("wrote", OUT.relative_to(ROOT)); return 0


if __name__ == "__main__":
    sys.exit(main())
