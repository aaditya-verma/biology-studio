#!/usr/bin/env python3
"""Biology Studio — authoring helper for scene sc-E08.03.01 "The sac in the uterus" (V5b, D-125, D-143). Owner doc: docs/scene-spec.md §6 `sac`, `villi`.

Writes content/E/scenes/sc-E08.03.01.json: the uterus cut open on a lengthwise plane, week 3 → month 4 — the deciduae, the chorion (frondosum vs
laeve), the amnion filling the chorionic cavity, the embryo/fetus, the connecting stalk becoming the cord, the yolk sac. Segment mode (placenta organ):
fetal vs maternal tissue. Facts: claude/drafts/v5-scene-facts-draft.md rows F1–F5 (own words, book sections cited); owner answer Q8 (D-143): month 4
shows the capsularis thinned and approaching the parietalis, not fused; the book's Fig 8.10B shows the cavity closed by the end of month 3, R10 ch7 later (closing slowly, closed in its week-22 drawing) — stated in a fact + a disclaimer (book vs Tier 2, so no ⚑).

Coordinates are [x, z] in the cut plane, in mm (1 unit = 1 mm): + x = the embryo's cranial side, + z = its dorsal side and the implantation site
(decidua basalis) above. Shells (`revolve`) turn about the z axis through the sac's centre; the embryo, stalk/cord and yolk sac are slabs.
Sizes: the embryo/fetus matches the stamp (book CRL, Tbl 8.1 band ends — note g); the sacs, deciduae and uterus are drawn not to scale (disclaimer).

Run from the repo root:  python tools/scenes/sc_E08_03_01.py [--dry-run] [--debug] [--only <outline id>] [--preview]
Then: python tools/scene-check/check.py --only sc-E08.03.01  ·  python tools/stills/stills.py --only sc-E08.03.01
EDIT: sizes per key in KEY below, shape builders under "outlines", labels/facts/disclaimers in scene().
"""
import argparse, json, math, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "content" / "E" / "scenes" / "sc-E08.03.01.json"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sc_E07_01_01 import catmull   # noqa: E402  (shared curve helper)
for _f in (sys.stdout, sys.stderr):
    if hasattr(_f, "reconfigure"): _f.reconfigure(encoding="utf-8")

N = 40          # points per side of a band (a band = 2N points)
D2R = math.pi / 180
TH_M = 60       # degrees from the top: the margin of the decidua basalis (frondosum above, laeve below)

# EDIT: per key (mm) — R chorion outer radius · gf / gl villus zone over frondosum / laeve · tch chorion · tb basalis · tc capsularis ·
# td parietalis · tw uterine wall · ar, br uterine cavity half-width / half-height (wall's inner face) · am amnion: [cz, rx, rz, thick, sweep°]
# emb: [cx, cz, chord of the body's centre line (set so the outline's longest extent ≈ the stamp CRL, scene-check ±30 %), curl angle rad, half-thickness body, head] · fit = camera fit (mm)
KEY = {
    21:  dict(R=5,  gf=1.0, gl=0.9, tch=0.45, tb=2.0, tc=1.0, td=1.4, tw=2.5, ar=10, br=10,  am=[0.75, 1.5, 1.2, 0.12, 90],  emb=[0, 0.55, 2.5, 0.2, 0.22, 0.3], fit=18),
    35:  dict(R=12, gf=2.4, gl=1.5, tch=0.7, tb=3.5, tc=1.6, td=2.4, tw=4.5, ar=20, br=21,  am=[0.6, 6.4, 6.4, 0.3, 180],  emb=[0, 0.9, 6.7, 3.4, 1.0, 1.7], fit=36),
    56:  dict(R=25, gf=5.0, gl=1.4, tch=1.1, tb=6.0, tc=2.0, td=4.0, tw=5,  ar=37, br=38,  am=[0, 19.5, 19.5, 0.6, 180],  emb=[-1.5, 2, 24, 2.6, 3.4, 5.0], fit=70),
    84:  dict(R=58, gf=11,  gl=0.4, tch=2.0, tb=8.0, tc=1.6, td=5.0, tw=8,  ar=72, br=80,  am=[0, 55.9, 55.9, 1.0, 180],  emb=[-5, 2, 66, 1.7, 9.0, 15], fit=140),
    112: dict(R=88, gf=15,  gl=0.3, tch=2.5, tb=9.0, tc=1.0, td=5.0, tw=9,  ar=98, br=108, am=[0, 85.4, 85.4, 1.2, 180], emb=[-7.6, 2, 118, 1.5, 15, 25], fit=205),
}
DAYS = sorted(KEY)
VL = 15.0   # villi length_mm at len = 1 (the deepest villus zone, month 4)


def r2(P):
    return [[round(x, 3), round(z, 3)] for x, z in P]


def arc(cx, cz, rx, rz, t0, t1, n):
    """Points (x, z) on an ellipse arc, angle measured from the top (+z) toward +x, t0 → t1 degrees."""
    return [(cx + rx * math.sin((t0 + (t1 - t0) * i / (n - 1)) * D2R), cz + rz * math.cos((t0 + (t1 - t0) * i / (n - 1)) * D2R)) for i in range(n)]


def band(outer, inner):
    """Closed outline: the outer edge in order, then the inner edge back (2N points; anchor 0–1 pairs vertex i with its opposite)."""
    return list(outer) + list(reversed(inner))


def gz(k, t):
    """Villus-zone depth at angle t: gf over the frondosum, easing to gl across the basalis margin."""
    u = min(1, max(0, (t - (TH_M - 15)) / 30)); u = u * u * (3 - 2 * u)
    return k["gf"] + (k["gl"] - k["gf"]) * u


def sphere_g(k, t0, t1, extra=0.0, n=N):
    return [((k["R"] + gz(k, t) + extra) * math.sin(t * D2R), (k["R"] + gz(k, t) + extra) * math.cos(t * D2R))
            for t in (t0 + (t1 - t0) * i / (n - 1) for i in range(n))]


def uterus_geo(k):
    zu = k["R"] + k["gf"] + k["tb"] - k["br"]                                  # the wall's inner face touches the basalis top on the axis
    c_out = ((k["R"] + gz(k, TH_M) + k["tc"]) * math.sin(TH_M * D2R), (k["R"] + gz(k, TH_M) + k["tc"]) * math.cos(TH_M * D2R))
    cj = max(-1, min(1, (c_out[1] - zu) / (k["br"] - k["td"])))
    tj = math.degrees(math.acos(cj))                                             # where the parietalis meets the basalis (same height as the capsularis rim)
    return zu, c_out, tj


def outlines(k):
    zu, c_out, tj = uterus_geo(k)
    o = {}
    # uterine wall (myometrium): the whole wall, top to bottom
    o["wall"] = band(arc(0, zu, k["ar"] + k["tw"], k["br"] + k["tw"], 0, 180, N), arc(0, zu, k["ar"], k["br"], 0, 180, N))
    # decidua basalis: between the wall's inner face and the villus zone over the frondosum, to the margin
    j_in = ((k["ar"] - k["td"]) * math.sin(tj * D2R), zu + (k["br"] - k["td"]) * math.cos(tj * D2R))
    o["basalis"] = arc(0, zu, k["ar"], k["br"], 0, tj, N) + [j_in, c_out] + sphere_g(k, TH_M, 0, n=N - 2)
    # decidua parietalis: lines the rest of the wall
    o["parietalis"] = band(arc(0, zu, k["ar"], k["br"], tj, 180, N), arc(0, zu, k["ar"] - k["td"], k["br"] - k["td"], tj, 180, N))
    # decidua capsularis: over the sac's far side, from the margin to the axis
    o["capsularis"] = band(sphere_g(k, TH_M, 180, extra=k["tc"]), sphere_g(k, TH_M, 180))
    # uterine cavity (a space): between the capsularis and the parietalis
    o["uterine-cavity"] = arc(0, zu, k["ar"] - k["td"], k["br"] - k["td"], tj, 180, N) + list(reversed(sphere_g(k, TH_M, 180, extra=k["tc"])))
    # chorion: frondosum (facing the basalis) and laeve (the rest)
    R, t = k["R"], k["tch"]
    o["frondosum"] = band(arc(0, 0, R, R, 0, TH_M, N), arc(0, 0, R - t, R - t, 0, TH_M, N))
    o["laeve"] = band(arc(0, 0, R, R, TH_M, 180, N), arc(0, 0, R - t, R - t, TH_M, 180, N))
    # amnion: a dome over the disc in week 3, then a sac that fills the chorionic cavity (fused with the chorion by week 12)
    cz, rx, rz, th, sw = k["am"]
    o["amnion"] = band(arc(0, cz, rx, rz, 0, sw, N), arc(0, cz, rx - th, rz - th, 0, sw, N))
    return o


HEAD = {}   # EDIT: head share by body chord (filled after KEY)


def body(k):
    """The embryo/fetus as a slab outline: a curled ribbon (dorsal up, head at + x), thicker at the head."""
    cx, cz, ext, phi, tb, th = k["emb"]
    phi = max(phi, 0.05)
    rho = ext / (2 * math.sin(phi / 2)) if phi > 0.3 else None
    cen = []
    for i in range(N):
        s = i / (N - 1)
        if rho:                                             # arc about O below the back: tail (−x) → head (+x)
            a = -phi / 2 + phi * s
            cen.append((cx + rho * math.sin(a), cz - rho * math.cos(phi / 2) * 0 + rho * (math.cos(a) - 1) + rho * (1 - math.cos(phi / 2)) / 2))
        else:                                               # week 3: a flat disc
            cen.append((cx - ext / 2 + ext * s, cz))
    L, Rr = [], []
    for i, (x, z) in enumerate(cen):
        a, b = cen[max(0, i - 1)], cen[min(N - 1, i + 1)]
        tx, tz = b[0] - a[0], b[1] - a[1]; m = math.hypot(tx, tz) or 1
        nx, nz = -tz / m, tx / m                            # left of travel (tail → head) = dorsal side
        s = i / (N - 1)
        h0 = 1 - HEAD.get(round(ext), 0.14); n0 = h0 - 0.2                              # head share of the body line (G-Art r2: head ≈ half the CRL from week 8)
        if s < n0: w = tb * (0.45 + 0.55 * math.sin(math.pi * min(1, s / n0 * 0.87)))   # tapered tail
        elif s < h0: w = tb + (th - tb) * math.sin(0.5 * math.pi * (s - n0) / 0.2)       # neck → head
        else: w = th * math.sqrt(max(0.0, 1 - ((s - h0) / (1 - h0 + 0.005)) ** 2))       # a rounded crown (G-Art: the head reads as a head)
        w = max(w, tb * 0.35)
        L.append((x + nx * w, z + nz * w)); Rr.append((x - nx * w, z - nz * w))
    return L + list(reversed(Rr)), cen


def ring_point(k):
    """The umbilical ring: the ventral body wall at the middle of the body (week 5 on); the caudal end in week 3."""
    P, cen = body(k)
    if k["emb"][3] < 0.3:
        return cen[0]
    i = N // 2
    return P[2 * N - 1 - i]   # the ventral edge at the middle


def cord_path(k):
    """Centre line of the connecting stalk / cord: from the ring to the chorion's inner face near the top (the frondosum)."""
    R, t = k["R"], k["tch"]
    U = ring_point(k)
    top = (-0.22 * R, R - t * 0.6)
    cx, cz, ext, phi, tb, th = k["emb"]
    if phi < 0.3:     # week 3: a short stalk from the caudal end up to the chorion
        return [U, (U[0] - 0.7, U[1] - 0.05), (U[0] - 1.2, U[1] + 1.0), (top[0] * 0.9, top[1] - 1.2), top]   # leaves the caudal end low, as the ring later does (no flip while easing — G-Eng)
    rho = ext / (2 * math.sin(phi / 2))
    ob = (cx, cz + rho * (1 - math.cos(phi / 2)) / 2 - rho)            # the arc centre (inside the C)
    lowz = ob[1] - 0.15 * rho
    P = [U, (ob[0], ob[1] + 0.2 * rho), (ob[0] - 0.1 * rho, lowz), (-0.95 * rho, ob[1] - 0.75 * rho), (-1.15 * rho - tb, ob[1] + 0.3 * rho),
         (-1.0 * rho - tb, ob[1] + 1.25 * rho + tb)]
    acz, arx = k["am"][0], k["am"][1] - k["am"][3]
    lim = 0.9 * arx - 1.2 * EXTRA_CW[k["R"]]           # the cord stays inside the amnion (it is wrapped by it) until it meets the chorion
    P = [P[0]] + [(x * min(1, lim / max(1e-9, math.hypot(x, z - acz))), acz + (z - acz) * min(1, lim / max(1e-9, math.hypot(x, z - acz)))) for x, z in P[1:]]
    return P + [top]


EXTRA_CW = {}   # filled below: cord half-width by sac radius


def ribbon(cen, w):
    L, Rr = [], []
    for i, (x, z) in enumerate(cen):
        a, b = cen[max(0, i - 1)], cen[min(len(cen) - 1, i + 1)]
        tx, tz = b[0] - a[0], b[1] - a[1]; m = math.hypot(tx, tz) or 1
        nx, nz = -tz / m, tx / m
        L.append((x + nx * w, z + nz * w)); Rr.append((x - nx * w, z - nz * w))
    return L + list(reversed(Rr))


def circle(cx, cz, r, n=16):
    return [(cx + r * math.cos(2 * math.pi * i / n), cz + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


# EDIT: per key — cord half-width (mm), yolk sac [cx, cz, r] or None, yolk stalk on?, gut loops in the cord [share along cord, r] or None
EXTRA = {
    21:  dict(cw=0.22, yolk=[0, -0.25, 0.75], stalk=False, gut=None),
    35:  dict(cw=0.5,  yolk=[8.2, -5.0, 1.3], stalk=True, gut=None),
    56:  dict(cw=1.6,  yolk=[14.2, -16.1, 1.6], stalk=True, gut=[0.16, 3.0]),
    84:  dict(cw=3.0,  yolk=None, stalk=False, gut=None),
    112: dict(cw=4.2,  yolk=None, stalk=False, gut=None),
}


for _d in KEY: HEAD[round(KEY[_d]['emb'][2])] = {21: 0.14, 35: 0.22}.get(_d, 0.32)
for _d in KEY: EXTRA_CW[KEY[_d]["R"]] = EXTRA[_d]["cw"]


def pieces(d):
    k, e = KEY[d], EXTRA[d]
    o = outlines(k)
    P, cen = body(k)
    o["embryo"] = P
    cp = catmull(cord_path(k), N)
    o["cord"] = ribbon(cp, e["cw"])
    o["vessels"] = ribbon(cp[N // 8: N - N // 16], e["cw"] * 0.3)   # a thin inset (G-Art r2), clear of the ring end so the cord's own label point stays visible
    U = ring_point(k)
    if e["yolk"]:
        yx, yz, yr = e["yolk"]
        o["yolk"] = circle(yx, yz, yr, 2 * N)
        if e["stalk"]:   # from the ring out through the C's opening, under the head, to the sac (G-Eng: clear of the head)
            cx, cz, ext, phi, tb, th = k["emb"]; rho = ext / (2 * math.sin(phi / 2)); ob = cz - rho * (1 + math.cos(phi / 2)) / 2
            o["yolk-stalk"] = ribbon(catmull([U, (cx + 0.1 * rho, ob), (cx + 0.7 * rho, ob - 0.8 * rho - th), (yx - 0.8 * yr, yz + 0.5 * yr)], N), max(0.12, e["cw"] * 0.22))
        else:
            o["yolk-stalk"] = None
    else:
        o["yolk"] = None
        o["yolk-stalk"] = None
    if e["gut"]:
        f, r = e["gut"]
        gx, gzv = cp[int(f * (N - 1))]
        o["gut"] = circle(gx, gzv, r, 2 * N)
    else:
        o["gut"] = None
    R, t = k["R"], k["tch"]
    cz, rx, rz, th, sw = k["am"]
    # spaces (anchors only): chorionic cavity between amnion and chorion (gone by week 12), amniotic cavity over the embryo's back
    gap_in, gap_out = (rx if sw >= 180 else 0.0), R - t
    if d < 84:
        mid = (gap_out + max(gap_in, rx)) / 2 if sw >= 180 else 0.62 * gap_out
        a = 150 * D2R
        o["chorionic-cavity"] = circle(mid * math.sin(a), mid * math.cos(a), max(0.12, 0.15 * (gap_out - (rx if sw >= 180 else 0))), 12)
    else:
        o["chorionic-cavity"] = None
    top_back = max(z for x, z in P)
    o["amniotic-cavity"] = circle(0.35 * k["emb"][2] * (0.2 if sw < 180 else 0.6), (top_back + cz + rz - th) / 2 if sw < 180 else (top_back + cz + rz) / 2, 0.08 * max(1, k["emb"][2] ** 0.8), 12)
    return o


# id, layer, solid, draw, anchor, size
OUTLINES = [
    ("wall", "uterus", "revolve", True, 0.35, False),
    ("parietalis", "decidua", "revolve", True, 0.3, False),
    ("basalis", "decidua", "revolve", True, "centroid", False),
    ("capsularis", "decidua", "revolve", True, 0.5, False),
    ("uterine-cavity", "decidua", "revolve", False, 0.42, False),
    ("frondosum", "chorion", "revolve", True, 0.12, False),
    ("laeve", "chorion", "revolve", True, 0.75, False),
    ("chorionic-cavity", "chorion", "revolve", False, "centroid", False),
    ("amnion", "amnion", "revolve", True, 0.18, False),
    ("amniotic-cavity", "amnion", "revolve", False, "centroid", False),
    ("embryo", "embryo", "slab", True, 0.5, True),
    ("cord", "cord", "slab", True, 0.04, False),
    ("vessels", "vessels", "slab", True, 0.46, False),
    ("gut", "embryo", "slab", True, "centroid", False),
    ("yolk", "yolk", "slab", True, "centroid", False),
    ("yolk-stalk", "yolk", "slab", True, 0.5, False),
]
DEPTH = {"embryo": 0.42, "cord": 0.5, "vessels": 0.59, "gut": 0.62, "yolk": 0.8, "yolk-stalk": 0.6}


def keys_for(oid):
    out = {}
    for d in DAYS:
        P = pieces(d)[oid]
        if P is None:
            out[str(d)] = None
            continue
        out[str(d)] = r2([(max(0.0, x) if OUT_SOLID[oid] == "revolve" else x, z) for x, z in P])
    return out


OUT_SOLID = {o[0]: o[2] for o in OUTLINES}


def villi(on, layer, frm, to, roots, around, lp, dp):
    return {"kind": "villi", "layer": layer, "on": on, "from": frm, "to": to, "side": 1, "roots": roots, "around": around,
            "length_mm": VL, "len_param": lp, "den_param": dp}


def scene():
    outs = []
    for oid, layer, solid, draw, anchor, size in OUTLINES:
        o = {"id": oid, "layer": layer}
        if solid != "revolve": o["solid"] = solid
        if oid in DEPTH: o["depth"] = DEPTH[oid]
        if not draw: o["draw"] = False
        if anchor != "centroid": o["anchor"] = anchor
        if size: o["size"] = True
        o["keys"] = keys_for(oid)
        outs.append(o)
    # villus params per key: length share (zone depth / VL) and density — frondosum keeps growing, laeve fades to smooth by month 3 [E08.03]
    vp = {d: {"v_fr_len": round(KEY[d]["gf"] / VL, 3), "v_fr_den": 1 if d > 21 else 0.9,
              "v_lv_len": round(KEY[d]["gl"] / VL, 3), "v_lv_den": {21: 0.9, 35: 0.7, 56: 0.3, 84: 0, 112: 0}[d]} for d in DAYS}
    cite21 = "E08.03, E04 · R08 CS9"
    return {
        "spec": 1, "id": "sc-E08.03.01", "version": 2, "book": "E",
        "cards": ["E08.03.01", "E08.05.01"],
        "title": "The sac in the uterus",
        "summary": "The uterus cut open, week 3 to month 4: the bushy and smooth chorion, the three deciduae, the amnion filling the sac, and the stalk becoming the cord.",
        "units": {"mm_per_unit": 1},
        "mode": "segment", "organ": "placenta",
        "days": [
            {"day": 21, "stage": "CS09", "size_mm": 2.5, "cite": cite21, "mark": "✔", "fit_mm": KEY[21]["fit"], "params": vp[21]},
            {"day": 35, "stage": "CS15", "size_mm": 8.5, "cite": "E08.05, E06.06 Tbl 6.4", "mark": "✔", "fit_mm": KEY[35]["fit"], "params": vp[35]},
            {"day": 56, "stage": "CS23", "size_mm": 29, "cite": "E08.05, E08.01 · R08 CS23", "mark": "✔✔", "fit_mm": KEY[56]["fit"], "params": vp[56]},
            {"day": 84, "stage": None, "week": 12, "size_mm": 80, "cite": "E08.01 Tbl 8.1, E08.03 · R05li", "mark": "✔✔", "fit_mm": KEY[84]["fit"], "params": vp[84]},
            {"day": 112, "stage": None, "week": 16, "size_mm": 140, "cite": "E08.01 Tbl 8.1, E08.03", "mark": "✔", "fit_mm": KEY[112]["fit"], "params": vp[112]},
        ],
        "start_day": 21,
        "layers": [
            {"id": "uterus", "token": "s-placenta-maternal", "opacity": 0.35, "label": "Uterine wall"},
            {"id": "decidua", "token": "s-placenta-maternal", "label": "Decidua"},
            {"id": "chorion", "token": "s-placenta-fetal", "ring": True, "label": "Chorion + villi"},
            {"id": "amnion", "token": "s-placenta-fetal", "opacity": 0.3, "label": "Amnion"},
            {"id": "embryo", "token": "s-placenta-fetal", "shade": "light", "label": "Embryo / fetus"},
            {"id": "yolk", "token": "s-placenta-fetal", "opacity": 0.8, "label": "Yolk sac"},
            {"id": "cord", "token": "s-placenta-fetal", "label": "Stalk / cord"},
            {"id": "vessels", "token": "s-placenta-fetal-blood", "label": "Cord vessels"},
        ],
        "parts": [
            {"kind": "sac", "sweep_deg": 180, "segments": 24, "outlines": outs},
            villi("frondosum", "chorion", 0.0, 0.49, 18, 16, "v_fr_len", "v_fr_den"),
            villi("laeve", "chorion", 0.0, 0.49, 30, 14, "v_lv_len", "v_lv_den"),
        ],
        "labels": [
            {"layer": "chorion", "at": "laeve", "text": "Chorion", "days": [21, 38], "priority": 1},
            {"layer": "chorion", "at": "frondosum", "text": "Chorion frondosum", "days": [40, 112], "priority": 1},
            {"layer": "chorion", "at": "laeve", "text": "Chorion laeve", "days": [40, 112], "priority": 1},
            {"layer": "decidua", "at": "basalis", "text": "Decidua basalis", "days": [21, 112], "priority": 1},
            {"layer": "decidua", "at": "capsularis", "text": "Decidua capsularis", "days": [21, 112], "priority": 1},
            {"layer": "decidua", "at": "parietalis", "text": "Decidua parietalis", "days": [21, 112], "priority": 2},
            {"layer": "decidua", "at": "uterine-cavity", "text": "Uterine cavity", "days": [21, 112], "priority": 4},
            {"layer": "chorion", "at": "chorionic-cavity", "text": "Chorionic cavity", "days": [21, 70], "priority": 4},
            {"layer": "amnion", "at": "amnion", "text": "Amnion", "days": [21, 70], "priority": 2},
            {"layer": "amnion", "at": "amnion", "text": "Amniochorionic membrane", "days": [80, 112], "priority": 2},
            {"layer": "amnion", "at": "amniotic-cavity", "text": "Amniotic cavity", "days": [30, 112], "priority": 5},
            {"layer": "embryo", "at": "embryo", "text": "Embryo", "days": [21, 60], "priority": 2},
            {"layer": "embryo", "at": "embryo", "text": "Fetus", "days": [63, 112], "priority": 2},
            {"layer": "cord", "at": "cord", "text": "Connecting stalk", "days": [21, 38], "priority": 2},
            {"layer": "cord", "at": "cord", "text": "Primitive umbilical cord", "days": [40, 62], "priority": 2},
            {"layer": "cord", "at": "cord", "text": "Umbilical cord", "days": [70, 112], "priority": 2},
            {"layer": "embryo", "at": "gut", "text": "Gut loops", "days": [50, 62], "priority": 2},
            {"layer": "yolk", "at": "yolk", "text": "Yolk sac", "days": [21, 64], "priority": 4},
            {"layer": "yolk", "at": "yolk-stalk", "text": "Yolk stalk", "days": [33, 60], "priority": 4},
            {"layer": "vessels", "at": "vessels", "text": "Cord vessels", "days": [33, 112], "priority": 4},
            {"layer": "uterus", "at": "wall", "text": "Uterine wall", "days": [21, 112], "priority": 5},
        ],
        "facts": [
            {"text": "In week 3, villi cover the whole outer surface of the chorion.", "cite": "E08.03", "mark": "✔"},
            {"text": "The uterine lining in pregnancy, the decidua, is named by where it lies: the basalis over the bushy chorion, the capsularis over the far side of the sac, the parietalis lining the rest of the uterus.",
             "cite": "E08.03", "mark": "✔"},
            {"text": "Villi on the side facing the basalis keep growing and branching (chorion frondosum); those on the far side fade, so by month 3 that side is smooth (chorion laeve).",
             "cite": "E08.03", "mark": "✔"},
            {"text": "In week 5 three things pass through the primitive umbilical ring: the connecting stalk (allantois, two arteries, one vein), the yolk stalk with its vessels, and a canal joining the cavities inside and outside the embryo.",
             "cite": "E08.05", "mark": "✔"},
            {"text": "The growing amnion wraps these into the primitive umbilical cord.", "cite": "E08.05", "mark": "✔"},
            {"text": "From week 6 after fertilization, loops of gut lie in the cord (a normal hernia); they are back in the abdomen by about week 12 after fertilization. Tier 1 gives a spread of 9–12 weeks of pregnancy (≈ 7–10 after fertilization) for the return; the book's week 12 is the late end.",
             "cite": "E08.05, E08.01 · R05gr", "mark": "✔✔"},
            {"text": "Why the gut herniates: it outgrows the abdomen (D-074 b). The book's reason: the fast-growing liver leaves no room.",
             "cite": "E15.07 · R05ge (D-074 b)", "mark": "⚑"},
            {"text": "By the end of month 3 the amnion meets the chorion (the amniochorionic membrane), so the chorionic cavity is gone.", "cite": "E08.03, E08.05", "mark": "✔"},
            {"text": "Once the vitelline structures and allantois regress, the cord carries two arteries and one vein in Wharton jelly.", "cite": "E08.05", "mark": "✔"},
            {"text": "By month 4 the growing sac has stretched the decidua capsularis thin, bringing the chorion laeve close to the parietalis. Later the capsularis degenerates and the laeve fuses with the parietalis, closing the uterine cavity.",
             "cite": "E08.03", "mark": "✔"},
            {"text": "When the uterine cavity closes: the book's figure shows it closed by the end of month 3; another textbook has it closing slowly as the capsularis fuses with the parietalis, closed in its week-22 drawing. Drawn still open here.",
             "cite": "E08.03 · R10 ch7 p108, p111 (D-148)", "mark": "✔"},
            {"text": "Fetal length here is the crown–rump length at the end of the week band: ≈ 8 cm at week 12.", "cite": "E08.01 Tbl 8.1 · R05li", "mark": "✔✔"},
            {"text": "At week 16 the crown–rump length is ≈ 14 cm.", "cite": "E08.01 Tbl 8.1", "mark": "✔"},
        ],
        "camera": {"azimuth_deg": -90, "elevation_deg": 14, "fit_mm": KEY[21]["fit"], "phone": {"zoom": 1.3, "shift": 0.06}},   # phone: the sac, not the uterus, fills the stage
        "views": [{"id": "cut", "label": "Cut face", "azimuth_deg": -90, "elevation_deg": 0},
                  {"id": "oblique", "label": "From below", "azimuth_deg": -60, "elevation_deg": -30}],
        "cut": {"axis": "y", "at": 0.0, "on": False},
        "disclaimers": [
            "colours show fetal vs maternal tissue",
            "uterus, its lining (decidua) and sacs not to scale — the embryo matches the scale bar",
            "far fewer, simpler villi than real",
            "uterus drawn round, cut in half, implantation site at the top",
            "embryo, cord and yolk sac drawn as flat pieces; body shape simplified",
            "cord vessels (two arteries, one vein) drawn as one band; the umbilical ring is not marked",
            "uterine cavity drawn still open at weeks 12 and 16; the book's figure shows it closed by the end of month 3",
            "the canal through the umbilical ring and the cord's coiling not shown",
        ],
        "stills": DAYS,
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
        print(f"{o['id']:<17} {o['layer']:<8} points {sizes}")
        if a.debug or a.only:
            for d, p in o["keys"].items(): print("   ", d, p)
    if a.dry_run or a.preview:
        return 0
    txt = json.dumps(S, ensure_ascii=False, indent=1)
    txt = re.sub(r"\[\s*(-?[\d.]+),\s*(-?[\d.]+)\s*\]", r"[\1,\2]", txt)
    txt = re.sub(r"\[\s*((?:\[-?[\d.]+,-?[\d.]+\],?\s*)+)\]", lambda m: "[" + re.sub(r"\s+", "", m.group(1)) + "]", txt)
    OUT.write_text(txt + "\n", encoding="utf-8")
    print("wrote", OUT.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
