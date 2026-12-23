#!/usr/bin/env python3
"""Biology Studio — authoring helper for scene sc-E08.04.01 "Inside the placenta" (V5b part 2, D-125, D-143). Owner doc: docs/scene-spec.md §6 `sac`, `villi`.

Writes content/E/scenes/sc-E08.04.01.json: the placenta cut open, month 4 → month 5 → term — the chorionic plate under the amnion, villous trees in the
blood-filled intervillous space, the decidual plate with septa, spiral arteries and veins, the cord. Segment mode (placenta organ): fetal vs maternal.
Facts: studio-docs/claude/drafts/v5-scene-facts-draft.md rows G1–G3 (own words, book sections cited). Size: cited at term only [E08.04]; months 4 and 5
are "size illustrative" (Q9) — the `drawn` field on each key.

Coordinates are [x, z] in the cut plane, in mm (1 unit = 1 mm): + z = the FETAL side (up), z = 0 = the decidual plate's upper face. Shells (`revolve`)
turn about the z axis through the disc's middle; cord, surface vessels, spiral arteries and veins are slabs in the cut plane.

Run from the repo root:  python tools/scenes/sc_E08_04_01.py [--dry-run] [--debug] [--only <outline id>] [--preview]
Then: python tools/scene-check/check.py --only sc-E08.04.01  ·  python tools/stills/stills.py --only sc-E08.04.01
EDIT: sizes per key in KEY, shape builders in pieces(), labels/facts/disclaimers in scene().
"""
import argparse, json, math, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "content" / "E" / "scenes" / "sc-E08.04.01.json"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sc_E07_01_01 import catmull   # noqa: E402  (shared curve helper)
from sc_E08_03_01 import ribbon, r2   # noqa: E402
for _f in (sys.stdout, sys.stderr):
    if hasattr(_f, "reconfigure"): _f.reconfigure(encoding="utf-8")

N = 32   # points per side of a band
# EDIT: per key (mm) — R half-width of the disc · H depth of the intervillous space at the middle · tp chorionic plate · ta amnion · td decidual plate
# sep = septum height as a share of the space's depth there (never 1: the septa stop short of the chorionic plate) · sw septum half-width
# art = spiral artery half-width [coil, mouth] · cw cord half-width · cl cord length drawn · vl longest villous tree [middle, edge] in mm, vd density · fit = camera fit (mm)
KEY = {
    112: dict(R=48, H=13, tp=2.0, ta=0.9, td=5.0, sep=0.22, sw=0.9, art=[0.55, 0.9], cw=3.2, cl=17, vl=[11.2, 8.4], vd=0.6, fit=112),
    140: dict(R=60, H=17, tp=2.4, ta=1.0, td=5.0, sep=0.62, sw=1.1, art=[0.65, 1.6], cw=4.2, cl=20, vl=[15.2, 11.6], vd=0.8, fit=138),
    266: dict(R=80, H=23, tp=3.2, ta=1.2, td=5.5, sep=0.74, sw=1.4, art=[0.8, 2.3], cw=6.0, cl=26, vl=[20.6, 15.8], vd=1.0, fit=182),
}
DAYS = sorted(KEY)
VL = 21.0                       # villi length_mm at len = 1
SEPTA = [0.25, 0.62]            # EDIT: septum rings, share of R → on the cut face five lobes side by side
ARTS = [-0.80, -0.43, 0.0, 0.43, 0.80]   # spiral arteries: one under the middle of each lobe (share of R)
VEINS = [-0.55, -0.18, 0.18, 0.55]       # endometrial veins, beside the septa
CORD_X = 0.30                   # the cord's insertion, off the middle (usually eccentric)


def top(k, x):
    """Height of the chorionic plate's under-face at x: domed, closing at the margin."""
    return k["H"] * (1 - 0.22 * (abs(x) / k["R"]) ** 2.4)


def base(k, x):
    """The decidual plate's upper face at x (0 at the middle, rising a little at the margin)."""
    return 0.10 * k["H"] * (abs(x) / k["R"]) ** 3


def xs(a, b, n=N):
    return [a + (b - a) * i / (n - 1) for i in range(n)]


def band(up, dn):
    return list(up) + list(reversed(dn))


def artery(k, x0):
    """A coiled ribbon through the decidual plate, opening as a wider mouth into the space."""
    r, m = k["art"]; z0, z1 = -k["td"] * 1.9, base(k, x0) + 0.25
    n = 2 * N; f = lambda s: x0 + (1.3 * r + 0.9) * math.sin(2 * math.pi * 2.5 * s) * (1 - s ** 3)
    L, Rr = [], []
    for i in range(n):                                       # offset sideways (z only rises), so a tight coil never crosses itself
        s = i / (n - 1); w = r + (m - r) * max(0.0, (s - 0.72) / 0.28) ** 1.5
        slope = (f(min(1, s + 0.005)) - f(max(0, s - 0.005))) / ((min(1, s + 0.005) - max(0, s - 0.005)) * (z1 - z0))
        w *= math.sqrt(1 + slope ** 2); z = z0 + (z1 - z0) * s
        L.append((f(s) - w, z)); Rr.append((f(s) + w, z))
    return L + list(reversed(Rr))


def pieces(d):
    k = KEY[d]; R, o = k["R"], {}
    X = xs(0, R)
    under = [(x, top(k, x)) for x in X]
    o["plate"] = band([(x, z + k["tp"]) for x, z in under], under)
    o["amnion"] = band([(x, z + k["tp"] + k["ta"]) for x, z in under], [(x, z + k["tp"] + 0.15) for x, z in under])   # 0.15 mm clear of the plate, so the two surfaces never flicker through each other
    o["space"] = band([(x, z - 0.15) for x, z in under], [(x, base(k, x) + 0.15) for x in X])   # 0.15 mm clear of both plates (no shared surface)
    o["basalis"] = band([(x, base(k, x)) for x in X], [(x, -k["td"] * (1 - 0.25 * (x / R) ** 4)) for x in X])
    # the disc's edge: chorionic plate and decidual plate meet
    o["margin"] = [(R, base(k, R) - k["td"] * 0.75), (R + 2.5, base(k, R) - k["td"] * 0.3), (R + 3.0, (base(k, R) + top(k, R)) / 2), (R + 2.5, top(k, R) + k["tp"] * 0.6), (R, top(k, R) + k["tp"])]
    for i, f in enumerate(SEPTA):
        x, z0 = f * R, base(k, f * R) - 0.3
        z1 = z0 + 0.3 + k["sep"] * (top(k, x) - base(k, x))
        w = k["sw"]
        o[f"septum-{i + 1}"] = [(x - 1.5 * w, z0), (x + 1.5 * w, z0), (x + w, z0 + 0.35 * (z1 - z0)), (x + 0.7 * w, z1 - 0.4 * w), (x, z1), (x - 0.7 * w, z1 - 0.4 * w), (x - w, z0 + 0.35 * (z1 - z0))]
    for i, f in enumerate(ARTS):
        o[f"artery-{i + 1}"] = artery(k, f * R)
    for i, f in enumerate(VEINS):
        x = f * R; w = k["art"][0] * 1.5
        o[f"vein-{i + 1}"] = ribbon([(x + 0.10 * R * 0.3 * s, base(k, x) + 0.25 - s * (k["td"] * 1.9 + base(k, x))) for s in xs(0, 1, 8)], w)
    # cord: from the plate up, leaning out; its vessels as a band inside, then over the fetal face
    cx = CORD_X * R; z0 = top(k, cx) + k["tp"]
    cen = catmull([(cx, z0), (cx + 0.02 * R, z0 + 0.35 * k["cl"]), (cx + 0.12 * R, z0 + 0.72 * k["cl"]), (cx + 0.16 * R, z0 + k["cl"])], N)
    o["cord"] = ribbon(cen, k["cw"])
    o["cord-vessels"] = ribbon(cen, k["cw"] * 0.42)
    for nm, x1 in (("surface-l", -0.82), ("surface-r", 0.88)):
        path = [(x, top(k, x) + k["tp"] + k["ta"] * 0.5) for x in xs(cx, x1 * R, N)]
        w0 = 0.20 * k["cw"]
        up = [(x, z + w0 * (1 - 0.7 * i / (N - 1))) for i, (x, z) in enumerate(path)]
        dn = [(x, z - w0 * (1 - 0.7 * i / (N - 1))) for i, (x, z) in enumerate(path)]
        o[nm] = band(up, dn)
    # places named, drawn as nothing: the villi and one lobe (cotyledon) between two septa
    a, b = SEPTA[0] * R, SEPTA[1] * R; m = (a + b) / 2
    sq = lambda x, z, h: [(x - h, z - h), (x + h, z - h), (x + h, z + h), (x - h, z + h)]
    o["villus"] = sq(0.43 * R, top(k, 0.43 * R) - 0.35 * k["H"], 0.5)
    o["cotyledon"] = sq(-m, 0.3 * k["H"], 0.5)
    o["plate-at"] = sq(-0.22 * R, top(k, -0.22 * R) + 0.5 * k["tp"], 0.5)   # the plate's label point, clear of the cord
    o["blood-gap"] = sq(-0.70 * R, base(k, -0.70 * R) + 0.08 * k["H"], 0.5)   # outer lobe, just under the trees' tips: the red pool shows behind it, not a septum
    return o


# id, layer, solid, draw, anchor, extras
OUTLINES = [
    ("amnion", "amnion", "revolve", True, 0.42, {}),
    ("plate", "plate", "revolve", True, 0.12, {"size": True}),
    ("margin", "decidua", "revolve", True, "centroid", {}),
    ("basalis", "decidua", "revolve", True, 0.36, {}),
    ("septum-1", "decidua", "revolve", True, "centroid", {}),
    ("septum-2", "decidua", "revolve", True, "centroid", {}),
    ("space", "blood", "revolve", True, 0.5, {"cap": "open"}),
    ("cord", "cord", "slab", True, 0.8, {"depth": 0.42}),
    ("cord-vessels", "vessels", "slab", True, 0.95, {"depth": 0.45}),
    ("surface-l", "vessels", "slab", True, 0.5, {"depth": 0.5}),
    ("surface-r", "vessels", "slab", True, 0.5, {"depth": 0.5}),
    *[(f"artery-{i + 1}", "uterine", "slab", True, 0.35, {"depth": 0.16}) for i in range(len(ARTS))],
    *[(f"vein-{i + 1}", "uterine", "slab", True, 0.5, {"depth": 0.14}) for i in range(len(VEINS))],
    ("villus", "villi", "revolve", False, "centroid", {}),
    ("cotyledon", "decidua", "slab", False, "centroid", {}),
    ("plate-at", "plate", "slab", False, "centroid", {}),
    ("blood-gap", "blood", "slab", False, "centroid", {}),
]


def villi(frm, to, roots, around, lp):
    return {"kind": "villi", "layer": "villi", "on": "plate", "shape": "tree", "from": frm, "to": to, "side": VSIDE, "roots": roots, "around": around,
            "length_mm": VL, "len_param": lp, "den_param": "v_den"}


VSIDE = 1   # the plate's under-face runs from the margin back to the middle (second half of the band); left of that = down, into the space


def scene():
    P = {d: pieces(d) for d in DAYS}
    outs = []
    for oid, layer, solid, draw, anchor, ex in OUTLINES:
        o = {"id": oid, "layer": layer}
        if solid != "revolve": o["solid"] = solid
        if not draw: o["draw"] = False
        if anchor != "centroid": o["anchor"] = anchor
        o.update(ex)
        o["keys"] = {str(d): r2(P[d][oid]) for d in DAYS}
        outs.append(o)
    vp = {d: {"v_mid": KEY[d]["vl"][0] / VL, "v_edge": KEY[d]["vl"][1] / VL, "v_den": KEY[d]["vd"]} for d in DAYS}
    return {
        "spec": 1, "id": "sc-E08.04.01", "version": 1, "book": "E",
        "cards": ["E08.04.01"],
        "title": "Inside the placenta",
        "summary": "The placenta cut open, month 4 to term: villous trees hang from the fetal side into pools of the mother's blood, walls divide it into lobes, and the cord leaves off-centre.",
        "units": {"mm_per_unit": 1, "pattern_mm": 9},
        "mode": "segment", "organ": "placenta",
        "orient": {"up": "Fetal side", "down": "Maternal side"},
        "days": [
            {"day": 112, "stage": None, "week": 16, "size_mm": 140, "cite": "E08.01 Tbl 8.1", "mark": "✔", "drawn": "illustrative", "fit_mm": KEY[112]["fit"], "params": vp[112]},
            {"day": 140, "stage": None, "week": 20, "size_mm": 190, "cite": "E08.01 Tbl 8.1", "mark": "✔", "drawn": "illustrative", "fit_mm": KEY[140]["fit"], "params": vp[140]},
            {"day": 266, "stage": None, "week": 38, "size_mm": 360, "cite": "E08.01 Tbl 8.1", "mark": "✔", "drawn": {"mm": 160, "cite": "E08.04", "mark": "✔"}, "fit_mm": KEY[266]["fit"], "params": vp[266]},
        ],
        "start_day": 266,
        "layers": [
            {"id": "amnion", "token": "s-placenta-fetal", "pattern": "speck", "opacity": 0.55, "label": "Amnion"},
            {"id": "plate", "token": "s-placenta-fetal", "shade": "dark", "pattern": "bars", "label": "Chorionic plate"},
            {"id": "villi", "token": "s-placenta-fetal", "label": "Villi"},
            {"id": "cord", "token": "s-placenta-fetal", "shade": "light", "pattern": "dots", "label": "Umbilical cord"},
            {"id": "vessels", "token": "s-placenta-fetal-blood", "label": "Fetal vessels"},
            {"id": "blood", "token": "s-placenta-maternal-blood", "opacity": 0.5, "label": "Maternal blood (intervillous space)"},
            {"id": "decidua", "token": "s-placenta-maternal", "label": "Decidual plate + septa"},
            {"id": "uterine", "token": "s-placenta-maternal-blood", "label": "Spiral arteries + veins"},
        ],
        "parts": [
            {"kind": "sac", "sweep_deg": 180, "segments": 32, "outlines": outs},
            villi(0.52, 0.73, 7, 50, "v_edge"),   # the outer half of the disc
            villi(0.73, 0.98, 8, 46, "v_mid"),
        ],
        "labels": [
            {"layer": "villi", "at": "villus", "text": "Villi", "priority": 1},
            {"layer": "blood", "at": "blood-gap", "text": "Intervillous space", "priority": 1},
            {"layer": "decidua", "at": "septum-2", "text": "Decidual septum", "priority": 1},
            {"layer": "plate", "at": "plate-at", "text": "Chorionic plate", "priority": 2},
            {"layer": "decidua", "at": "basalis", "text": "Decidual plate", "priority": 2},
            {"layer": "uterine", "at": "artery-1", "text": "Spiral artery", "priority": 2},
            {"layer": "decidua", "at": "cotyledon", "text": "Cotyledon", "days": [130, 266], "priority": 2},
            {"layer": "cord", "at": "cord", "text": "Umbilical cord", "priority": 4},
            {"layer": "vessels", "at": "surface-l", "text": "Fetal vessels", "priority": 3},
            {"layer": "amnion", "at": "amnion", "text": "Amnion", "priority": 3},
        ],
        "facts": [
            {"text": "By month 4 the placenta has two parts: a fetal part (the chorionic plate and its villi) and a maternal part (the decidua basalis).", "cite": "E08.04", "mark": "✔"},
            {"text": "Between them lie the intervillous spaces, filled with the mother's blood; the villous trees grow into them.", "cite": "E08.04", "mark": "✔"},
            {"text": "In months 4 and 5 the decidua sends up walls (decidual septa) that divide the placenta into lobes, the cotyledons. The septa stop short of the chorionic plate, so blood passes between neighbouring lobes.", "cite": "E08.04", "mark": "✔"},
            {"text": "Cytotrophoblast cells enter the ends of the spiral arteries and replace their lining, which makes them wide, low-resistance vessels.", "cite": "E08.02 · R05az", "mark": "✔✔"},
            {"text": "At term the placenta is a disc 15–25 cm across, about 3 cm thick, weighing 500–600 g.", "cite": "E08.04", "mark": "✔"},
            {"text": "At term the maternal side shows 15–20 cotyledons; the fetal side is covered by the chorionic plate, its large vessels, and the amnion. The cord usually joins off the middle.", "cite": "E08.04", "mark": "✔"},
            {"text": "Some 80–100 spiral arteries bring blood into the spaces, which hold about 150 mL.", "cite": "E08.04", "mark": "✔"},
        ],
        "camera": {"azimuth_deg": -90, "elevation_deg": 12, "fit_mm": KEY[112]["fit"], "phone": {"zoom": 1.0, "shift": 0.06}},
        "views": [{"id": "cut", "label": "Cut face", "azimuth_deg": -90, "elevation_deg": 0},
                  {"id": "fetal", "label": "Fetal side", "azimuth_deg": -90, "elevation_deg": 55},
                  {"id": "maternal", "label": "Maternal side", "azimuth_deg": -90, "elevation_deg": -45}],
        "cut": {"axis": "y", "at": 0.0, "on": False},
        "disclaimers": [
            "colours show fetal vs maternal tissue and blood",
            "far fewer, simpler villi and vessels than real",
            "size in months 4 and 5 illustrative: no cited size; the stamp gives the fetus's length",
            "the fetal side is drawn at the top; cut in half",
            "decidual septa drawn as rings; real ones are irregular walls around each lobe",
            "vessel width and plate thickness not to scale; term disc drawn 16 cm wide",
            "the junctional zone (mixed trophoblast and decidual cells), the anchoring villi and the vessels inside the villi are not drawn",
            "only a few lobes drawn (15–20 at term); the thin syncytium over the septa is not drawn",
            "spiral arteries and veins cut off below the decidua; the uterine muscle is not drawn",
            "cord drawn as a short flat piece, its two arteries and one vein as one band",
        ],
        "stills": DAYS,
        "debug": False,
    }


def write(S, out):
    txt = json.dumps(S, ensure_ascii=False, indent=1)
    txt = re.sub(r"\[\s*(-?[\d.]+),\s*(-?[\d.]+)\s*\]", r"[\1,\2]", txt)
    txt = re.sub(r"\[\s*((?:\[-?[\d.]+,-?[\d.]+\],?\s*)+)\]", lambda m: "[" + re.sub(r"\s+", "", m.group(1)) + "]", txt)
    out.write_text(txt + "\n", encoding="utf-8", newline="\n")
    print("wrote", out.relative_to(ROOT))


def cli(scene, out):
    ap = argparse.ArgumentParser(formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--preview", action="store_true")
    ap.add_argument("--debug", action="store_true"); ap.add_argument("--only")
    a = ap.parse_args(); S = scene()
    for o in S["parts"][0]["outlines"]:
        if a.only and o["id"] != a.only: continue
        print(f"{o['id']:<17} {o['layer']:<8} points { {d: (len(p) if p else None) for d, p in o['keys'].items()} }")
        if a.debug or a.only:
            for d, p in o["keys"].items(): print("   ", d, p)
    if not (a.dry_run or a.preview): write(S, out)
    return 0


if __name__ == "__main__":
    sys.exit(cli(scene, OUT))
