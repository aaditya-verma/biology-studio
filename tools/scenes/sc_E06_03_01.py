#!/usr/bin/env python3
"""Biology Studio — authoring helper for scene sc-E06.03.01 "The body folds" (V5d, D-125 d). Owner doc: docs/scene-spec.md §6 `loft` › curved path.

Writes content/E/scenes/sc-E06.03.01.json: a thin slice along the midline, days 18 → 35, seen from the embryo's right side (head on the right).
Facts: claude/drafts/v5cde-scene-facts-draft.md rows C1–C5, tables 2b, 2c, 2d (own words, book sections cited).

How it is drawn: every piece of the body is a flat shape in the body's own frame — s = place along the midline (+ head), h = height off it
(+ back, − belly) — and the engine bends that frame with a few angles per day (BENDS). So the head end curls as one piece: the heart and the
septum transversum are carried by it and never slide. The yolk sac and the stalk are world shapes pinned to the two ends of the body.

Run from the repo root:  python tools/scenes/sc_E06_03_01.py [--dry-run] [--debug] [--only <outline id>] [--preview [days]]
  --dry-run  print sizes, write nothing · --debug  also print the key points · --only  one outline
  --preview  draw the slice at these days (default: keys + between) with PIL, no GPU → out/v5d/preview.png; writes no scene
Then: python tools/scene-check/check.py --only sc-E06.03.01  ·  python tools/stills/stills.py --only sc-E06.03.01
EDIT: day numbers in DAY, piece shapes in body() and sacs(), facts/labels/disclaimers in scene().
"""
import argparse, json, math, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "scene-check"))
import curved as C   # the path maths, shared with scene-check  # noqa: E402

OUT = ROOT / "content" / "E" / "scenes" / "sc-E06.03.01.json"
for _f in (sys.stdout, sys.stderr):
    if hasattr(_f, "reconfigure"): _f.reconfigure(encoding="utf-8")

# the path: which angle bends which stretch (params, eased between keys). + = the ends curl toward the belly side
BENDS = [
    {"deg": "curl", "from": "curl_a", "to": "curl_b"},          # the whole back rounds
    {"deg": "neck", "from": "neck_a", "to": "neck_b"},          # the head bends forward on the neck
    {"deg": "fold_head", "from": "head_a", "to": "head_b"},     # the head fold: the sheet turns under at the mouth
    {"deg": "chest", "from": "head_b", "to": "s_head"},         # − = the turned-under part runs back along the neck
    {"deg": "fold_tail", "from": "tail_a", "to": "tail_b"},     # the tail fold
    {"deg": "rump", "from": "s_tail", "to": "tail_a"},          # − = the turned-under tail part runs forward
]
PATH = {"kind": "curved", "bends": BENDS}

# ---------- numbers per key day (units; 1 unit = 0.1 mm) — EDIT ----------
# body: s_tail … cl (cloacal membrane) … nt … nh (nerve tissue ends) … mo (mouth membrane) … s_head
DAY = {   # every length is scaled so the longest line across the body = SIZE (the stamp)
    18: dict(path=dict(s_tail=-6.25, s_head=6.25, curl=8, curl_a=-6, curl_b=6, neck=0, neck_a=1, neck_b=4, fold_head=0, head_a=4, head_b=5.6, chest=0,
                       fold_tail=0, tail_a=-5.6, tail_b=-4, rump=0),
             cl=-5.0, nt=-1.4, nh=4.2, mo=4.75, mw=0.32, cord=0.3, brain=0.42, e=0.1, n=0.13, he=0.72, ph=(5.3, 5.75), hh=0.0, sept=5.8, shut=1, wall=0.3, am=(1.9, 2.2)),
    22: dict(path=dict(s_tail=-13.5, s_head=20.0, curl=34, curl_a=-12, curl_b=12, neck=18, neck_a=5, neck_b=12, fold_head=126, head_a=10.2, head_b=15.4, chest=0,
                       fold_tail=62, tail_a=-13, tail_b=-9.4, rump=0),
             cl=-11.4, nt=-10.2, nh=11.6, mo=13.0, mw=0.55, cord=0.8, brain=1.6, e=0.13, n=0.24, he=1.15, ph=(14.2, 17.7), hh=2.6, sept=17.8, shut=1, hm=0.51, hs=0.43, hr=0.74, wall=0.3, am=(2.4, 2.2)),
    24: dict(path=dict(s_tail=-19.0, s_head=27.0, curl=62, curl_a=-15, curl_b=15, neck=30, neck_a=6, neck_b=16, fold_head=140, head_a=13.8, head_b=20.4, chest=-14,
                       fold_tail=118, tail_a=-17.6, tail_b=-12.2, rump=0),
             cl=-15.6, nt=-14.4, nh=15.6, mo=17.0, mw=0.6, cord=1.0, brain=2.5, e=0.15, n=0.28, he=1.45, ph=(18.8, 23.8), hh=3.9, sept=24.0, shut=1, hm=0.51, hs=0.52, hr=0.74, wall=0.35, am=(2.2, 2.0)),
    28: dict(path=dict(s_tail=-38.0, s_head=49.5, curl=124, curl_a=-26, curl_b=26, neck=60, neck_a=12, neck_b=28, fold_head=122, head_a=25.6, head_b=34.4, chest=-34,
                       fold_tail=158, tail_a=-34.0, tail_b=-25.4, rump=-46),
             cl=-31.0, nt=-28.4, nh=28.0, mo=30.2, mw=0.8, cord=1.5, brain=4.6, e=0.2, n=0.36, he=2.9, ph=(32.6, 43.0), hh=8.0, sept=43.4, shut=0.08, hm=0.51, hs=0.55, hr=0.70, wall=0.5, am=(2.0, 1.8)),
    35: dict(path=dict(s_tail=-59.4, s_head=84.0, curl=166, curl_a=-56, curl_b=50, neck=72, neck_a=18, neck_b=50, fold_head=92, head_a=48.0, head_b=60.0, chest=-52,
                       fold_tail=160, tail_a=-59.0, tail_b=-46.0, rump=-50),
             cl=-55.0, nt=-51.0, nh=50.0, mo=54.0, mw=1.1, cord=2.2, brain=9.5, e=0.28, n=0.5, he=4.6, ph=(57.0, 70.5), hh=11.5, sept=70.8, shut=0.06, hm=0.47, hs=0.50, hr=0.67, wall=0.7, am=(1.9, 1.7)),
}
SIZE = {18: 1.25, 22: 3.0, 24: 3.75, 28: 5.0, 35: 8.5}   # mm, the cited size of each key

# ---------- helpers ----------
def ss(a, b, x):
    return C.smooth((x - a) / (b - a)) if b != a else float(x >= a)


def bump(x, c, w):
    return math.exp(-((x - c) / w) ** 2)


def spread(a, b, n):
    return [a + (b - a) * i / (n - 1) for i in range(n)]


def line(a, b, n, h, t):
    """Band centre line from s = a to b: h and t are numbers or f(s)."""
    f = h if callable(h) else (lambda s: h)
    g = t if callable(t) else (lambda s: t)
    return [(s, f(s), g(s)) for s in spread(a, b, n)]


def catmull(ctrl, n):
    P = [ctrl[0]] + list(ctrl) + [ctrl[-1]]
    dense = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1:i + 3]
        for k in range(24):
            t = k / 24
            dense.append(tuple(0.5 * (2 * p1[j] + (p2[j] - p0[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t
                                      + (3 * p1[j] - p0[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in (0, 1)))
    dense.append(tuple(ctrl[-1]))
    L = [0.0]
    for a, b in zip(dense, dense[1:]): L.append(L[-1] + math.dist(a, b))
    out, j = [], 0
    for i in range(n):
        s = L[-1] * i / (n - 1)
        while j < len(L) - 2 and L[j + 1] < s: j += 1
        t = (s - L[j]) / ((L[j + 1] - L[j]) or 1)
        out.append(tuple(dense[j][k] + (dense[j + 1][k] - dense[j][k]) * t for k in (0, 1)))
    return out


def blob(cs, ch, rs, rh, n=20, e=2.2, tilt=0):
    f = lambda v: math.copysign(abs(v) ** (2 / e), v)
    c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    P = [(rs * f(math.cos(2 * math.pi * i / n)), rh * f(math.sin(2 * math.pi * i / n))) for i in range(n)]
    return [(cs + x * c - y * s, ch + x * s + y * c) for x, y in P]


# ---------- the body, in its own frame (s, h) ----------
def profile(D):
    """Height functions along s for one day: top of the nerve tissue, the skin, the gut's two walls."""
    p = D["path"]
    nt, nh, mo, cl, e = D["nt"], D["nh"], D["mo"], D["cl"], D["e"]
    L = nh - nt
    def tn(s):   # thickness of the nerve tissue: cord → brain with three swellings, tapering at both ends
        x = (s - nt) / L
        b = ss(0.55, 0.78, x)
        sw = 1 + 0.16 * b * (bump(x, 0.70, 0.05) + bump(x, 0.83, 0.05) + 1.2 * bump(x, 0.95, 0.06) - 0.6)
        t = (D["cord"] + (D["brain"] - D["cord"]) * b) * sw
        r = lambda q: math.sqrt(max(0.0, 1 - (1 - min(1.0, max(0.0, q))) ** 2))   # rounded ends
        return t * (0.25 + 0.75 * r(x / 0.10)) * (0.18 + 0.82 * r((1 - x) / (0.07 + 0.05 * b)))
    def top(s):   # the skin's centre height over the back
        if s <= nt: base = (tn(nt) + 0.95 * e) * ss(cl + D["mw"], nt, s)
        elif s >= nh: base = (tn(nh) + 0.95 * e) * (1 - ss(nh, mo - D["mw"], s))
        else: base = tn(s) + 0.95 * e
        return base
    def gut(s):   # depth of the gut's back wall; it rises to touch the skin at the two membranes
        k = min(ss(cl + D["mw"], cl + D["mw"] + 0.22 * L * 0.5, s), 1 - ss(mo - D["mw"] - 0.1 * L, mo - D["mw"], s))
        return -(2 * e + (D["he"] - 2 * e) * k)
    return tn, top, gut


def body(D):
    p, e = D["path"], D["e"]
    tn, top, gut = profile(D)
    cl, mo, mw, nt, nh = D["cl"], D["mo"], D["mw"], D["nt"], D["nh"]
    sT, sH, (h0, h1), Hh, sp, w = p["s_tail"], p["s_head"], D["ph"], D["hh"], D["sept"], D["wall"]
    K = {}
    K["neural"] = [(s, tn(s) / 2, tn(s) / 2) for s in spread(nt, nh, 44)]
    K["skin-back"] = line(cl + mw, mo - mw, 200, top, e)
    # the chest: skin rises over the heart's space and comes down to the septum's rim at the gap
    end = max(0.9 * Hh, 2.2 * e)   # height of the wall where the septum meets the gap
    def chest(s):
        up = ss(mo + mw, h0 + 0.42 * (h1 - h0), s) ** 0.7
        dn = ss(h1 - 0.30 * (h1 - h0), sH, s)
        return (Hh + 2.2 * w) * up * (1 - dn) + (end * 0.62 + 2.2 * w) * dn if Hh else 0.0
    D["_chest"] = chest
    K["skin-chest"] = line(mo + mw, sH, 120, chest, e)
    tailh = lambda s: 0.5 * w * math.sin(math.pi * max(0.0, min(1.0, (cl - mw - s) / (cl - mw - sT)))) if Hh else 0.0
    K["skin-tail"] = line(cl - mw, sT, 16, tailh, e)
    m1 = mo - mw + 2 * mw * D["shut"]   # the mouth membrane: 1 = whole, less = it has started to break, about 0 = open
    K["mouth-skin"] = line(mo - mw, m1, 6, 0, e)
    K["mouth-gut"] = line(mo - mw, m1, 6, -2 * e, e)
    K["cloacal-skin"] = line(cl - mw, cl + mw, 6, 0, e)
    K["cloacal-gut"] = line(cl - mw, cl + mw, 6, -2 * e, e)
    K["gut-back"] = line(cl + mw, mo - mw, 60, gut, e)
    floor = lambda s: -2 * e - (0.4 * w if Hh else D["he"] - 2 * e) * ss(mo + mw, mo + mw + 0.25 * (sH - mo), s)
    D["_floor"] = floor
    K["gut-front"] = line(mo + mw, sH, 30, floor, e)
    tfl = lambda s: -2 * e - (0.8 * w if Hh else D["he"] - 2 * e) * (1 - ss(sT + 0.3 * (cl - sT), cl - mw, s))
    D["_tfl"], D["_tailh"] = tfl, tailh
    K["gut-tail"] = line(cl - mw, sT, 16, tfl, e)
    n = D["n"]
    K["notochord"] = line(nt + 0.02 * (nh - nt), nh - (0.12 if Hh else 0.04) * (nh - nt), 40, -n - 0.03, n)
    # back-wall mesoderm: what lies between the notochord and the gut
    def back(s):
        q = nh - (0.12 if Hh else 0.04) * (nh - nt)
        a, b = C.lerp(-2 * n - 0.1, -0.05, ss(q - 0.2, q + 0.6, s)), gut(s) + e   # in front of the notochord it fills the head under the brain
        end = max(1 - ss(nt, nt + 0.07 * (nh - nt), s), ss(nh - 0.05 * (nh - nt), nh, s))   # past the ends of the nerve tissue it reaches up to the skin (no dark notch)
        a = C.lerp(a, max(a, top(s) - 0.9 * e), end)
        return (a + b) / 2, max(0.02, (a - b) / 2)
    K["back-meso"] = [(s,) + back(s) for s in spread(cl + mw + 0.04 * (nt - cl), mo - mw - 0.05, 60)]
    # chest wall + the floor of the foregut: thin mesoderm round the heart's space
    lo = lambda s: floor(s) + e
    if Hh:
        wl, wg = 0.42 * w, 0.28 * w
        K["chest-wall"] = line(mo + mw + 0.3 * (h0 - mo), sH - 0.02, 40, lambda s: chest(s) - e - wl, wl)
        lw = sp - (0.16 if D["day"] == 35 else 0.06) * (h1 - h0)
        gm = lambda s: wg + (0.17 * Hh * bump(s, lw, 0.16 * (h1 - h0)) if D["day"] >= 28 else 0)   # thicker where the lung buds grow in
        gs = spread(mo + mw + 0.3 * (h0 - mo), sp, 26); K["gut-meso"] = [(s, lo(s)) for s in gs] + [(s, lo(s) + 2 * gm(s)) for s in gs[::-1]]
        hi = lambda s: chest(s) - e - 2 * wl
    else:   # day 18: one flat sheet of mesoderm in front of the mouth membrane, drawn as its two halves (the heart's space opens between them)
        q = lambda s: max(0.02, (-e - lo(s)) / 4)
        K["chest-wall"] = [(s, -e - q(s), q(s)) for s in spread(mo + mw + 0.1, sH - 0.02, 40)]
        gs = spread(mo + mw + 0.1, sH - 0.02, 26); K["gut-meso"] = [(s, lo(s)) for s in gs] + [(s, lo(s) + 2 * q(s)) for s in gs[::-1]]
        hi = lambda s: -e
    S = spread(sp, sH - 0.02, 12)
    f0 = 0.10 * (sH - sp)   # the plate's heart side bows toward the heart
    K["septum"] = [(s, lo(s)) for s in S[::-1]] + [(sp - f0 * math.sin(math.pi * i / 7), lo(sp) + (hi(sp) - lo(sp)) * i / 7) for i in range(1, 7)] + [(s, hi(s)) for s in S]
    qa, qb = (0.5, 0.35) if D["day"] < 24 else (0.13, 0.76); q_ = sp + qa * (sH - sp); K["septum-mid"] = blob(q_, lo(q_) + qb * (hi(q_) - lo(q_)), 0.3, 0.3, 8, 2)   # where its label points: clear of the liver
    mid = h0 + (D.get("hm", 0.54) if Hh else 0.5) * (h1 - h0)   # hm, hs, hr: where the heart sits and how big it is (≥ 6 px of dark space to the septum on a 360 px stage)
    lo0, hi0 = lo(mid) + 0.56 * w, hi(mid)
    if not Hh: lo0, hi0 = lo(mid), hi(mid)
    K["heart"] = blob(mid, (lo0 + hi0) / 2, (h1 - h0) / 2 * D.get("hs", 0.66), (hi0 - lo0) / 2 * D.get("hr", 0.70), 28, 2.2)
    # buds of the gut lining. Before its day a bud is a speck hidden in the lining it grows from, so it grows out of the right place
    g_, d_ = D["_floor"], D["day"]
    speck = lambda s, h: blob(s, h, 0.4 * e, 0.4 * e, 14, 2)
    bk = lambda s: gut(s)
    sl, wd = sp + 0.56 * (sH - sp), sH - sp       # where the liver bud leaves the gut
    H_ = hi(sl) - lo(sl)
    K["liver"] = {24: blob(sl, lo(sl) + 0.06 * H_, 0.15 * wd, 0.17 * H_, 14, 2), 28: blob(sl, lo(sl) + 0.28 * H_, 0.30 * wd, 0.40 * H_, 14, 2.0),
                  35: blob(sl, lo(sl) + 0.18 * H_, 0.18 * wd, 0.31 * H_, 14, 2)}.get(d_, speck(sl, g_(sl)))
    cords = [(0.20, 0.40, 10), (0.46, 0.66, -14), (0.86, 0.42, 20), (0.24, 0.60, -20), (0.66, 0.64, 14), (0.88, 0.62, -8), (0.36, 0.84, 8), (0.70, 0.84, -16)]
    for i, (a, b, tl) in enumerate(cords):
        q = sp + a * wd
        K[f"cord-{i + 1}"] = blob(q, lo(q) + b * (hi(q) - lo(q)), 0.115 * wd, 0.055 * H_, 14, 2, tl) if d_ == 35 else speck(sl + (a - 0.5) * 0.2 * wd, lo(sl) + (0.3 * H_ if d_ == 28 else 0))
    lu = sp - (0.27 if d_ == 35 else 0.10) * (h1 - h0)   # clear of the plate
    K["lung-a"] = {28: blob(lu, g_(lu) + 0.085 * Hh, 0.055 * (h1 - h0), 0.11 * Hh, 14, 2), 35: blob(lu - 0.035 * (h1 - h0), g_(lu) + 0.13 * Hh, 0.075 * (h1 - h0), 0.12 * Hh, 14, 2)}.get(d_, speck(lu, g_(lu)))
    K["lung-b"] = blob(lu + 0.125 * (h1 - h0), g_(lu) + 0.13 * Hh, 0.075 * (h1 - h0), 0.12 * Hh, 14, 2) if d_ == 35 else speck(lu, g_(lu))
    pd = D["cl"] + (D["mo"] - D["cl"]) * 0.43   # the end of the foregut: across from the liver bud, tailward of the lung buds
    K["pancreas-d"] = blob(pd, bk(pd) + 0.95, 1.9, 1.15, 14, 2) if d_ == 35 else speck(pd, bk(pd))
    pv = sp + 0.87 * wd   # beside the root of the liver bud, on its tail side
    K["pancreas-v"] = blob(pv, lo(pv) + 0.10 * H_, 0.075 * wd, 0.13 * H_, 14, 2) if d_ == 35 else speck(pv, g_(pv))
    K["tail-wall"] = [(s, (tailh(s) - e + tfl(s) + e) / 2, max(0.02, (tailh(s) - e - tfl(s) - e) / 2)) for s in spread(cl - mw - 0.05 * (cl - sT), sT + 0.01, 14)]
    # amnion: a dome over the flat sheet, later close round the whole body; it joins the skin at both ends (the gap stays open)
    a0, a1 = D["am"]
    def skin(s):
        if s < cl - mw: return tailh(s)
        if s < mo - mw: return top(s) if s > cl + mw else 0
        return chest(s) if s > mo + mw else 0
    def am(s):
        x = (s - sT) / (sH - sT)
        d = math.sin(math.pi * x) ** 0.5 if not Hh else min(ss(0, 0.07, x), 1 - ss(0.86, 1.0, x))
        wd_ = 0.012 * (sH - sT) * min(1, x / 0.08, (1 - x) / 0.08); at_ = lambda q: skin(min(sH, max(sT, q)))
        k = sum(max(at_(s + (j + 0.6 * i) * wd_) for i in range(-6, 7, 2)) for j in range(-6, 7)) / 13 if Hh else 0   # highest skin nearby, then smoothed: never under the skin, never copies every bump of the head
        return k + e + 0.05 + (a0 + (a1 - a0) * x) * d
    # places (no drawing): label and pin anchors
    dot = lambda s, h: blob(s, h, 0.3, 0.3, 8, 2)
    K["foregut"] = dot(0.62 * nh, gut(0.62 * nh) - {18: 0.3, 22: 0.7, 24: 1.0, 28: 2.4, 35: 5.5}[d_])
    mg = {28: -0.40, 35: -0.60}.get(d_, -0.02) * nh; K["midgut"] = dot(mg, gut(mg) - {18: 0.3, 22: 1.0, 24: 1.6, 28: 2.4, 35: 1.9}[d_])
    hg = cl + (0.07 if d_ == 35 else 0.12) * (nh - cl); K["hindgut"] = dot(hg, gut(hg) - {18: 0.3, 22: 0.7, 24: 1.0, 28: 1.6, 35: 1.6}[d_])
    cg = cl + 0.045 * (nh - cl); K["cloaca"] = dot(cg, gut(cg) - {18: 0.2, 22: 0.3, 24: 0.4, 28: 0.7, 35: 1.0}[d_])
    K["mouth"] = dot(mo, -e); K["cloaca-end"] = dot(cl, -e)
    lv, hw = 0.03 * nh, 0.07 * nh      # neck level of somite pairs 7–9 (C3–C5), only drawn at day 28
    y = top(lv) + 1.1
    K["level"] = [(lv - hw, y - 0.55), (lv - hw, y + 0.16), (lv + hw, y + 0.16), (lv + hw, y - 0.55), (lv + hw - 0.3, y - 0.55), (lv + hw - 0.3, y - 0.14), (lv - hw + 0.3, y - 0.14), (lv - hw + 0.3, y - 0.55)]
    K["_lv"] = (lv, y - 0.14)
    K["amnion"] = [(s, am(s), 0.45 * e) for s in spread(sT, sH, 260)]
    return K


def lay(ctrl, n):
    c = catmull(ctrl, n)
    N = []
    for i in range(n):
        a, b = c[max(0, i - 1)], c[min(n - 1, i + 1)]
        d = math.dist(a, b) or 1
        N.append((-(b[1] - a[1]) / d, (b[0] - a[0]) / d))
    return c, N


# yolk sac: `mid` = its middle line from the gap outward (world steps from the gap's middle), then the sac: where its centre lies along that line, half-width, half-length; `duct` = half-width of the neck
# stalk: `go` = its middle line (world steps from its root), `w` = half-width at the root and at the cut end, `al` = how far the allantois reaches in, `lu` = half-width of its canal — EDIT
SAC = {   # top: where the line starts between the two edges (0 = stalk, 1 = head edge) · tj, hj: lengths over which each side leaves the stalk / the septum's face · down: how the head side goes on
    18: dict(mid=[(0, 0), (0, -3), (0, -6)], at=0.35, rw=6.05, rl=4.4, duct=0, top=0.5, tj=(0, 0.8), hj=(0, 0.8), down=(0, -1), go=[(0, 0), (-1.6, 0.5), (-3.0, 1.9), (-3.9, 3.8)], w=(0.62, 0.8), al=0.42, lu=0.16),
    22: dict(mid=[(0, 0), (0.2, -4), (0, -9), (0, -16)], at=7.6, rw=8.8, rl=6.4, duct=6.0, top=0.5, tj=(0.5, 5.5), hj=(1.5, 7.5), down=(-0.2, -1), go=[(0, 0), (-0.8, -1.8), (-2.6, -4.0), (-5.6, -5.8)], w=(0.75, 1.0), al=0.55, lu=0.2),
    24: dict(mid=[(0, 0), (0.4, -5), (0.6, -11), (0.6, -22)], at=12.5, rw=9.0, rl=7.2, duct=4.4, top=0.5, tj=(2.0, 8.0), hj=(3.5, 9.5), down=(-0.1, -1), go=[(0, 0), (0.9, -1.4), (-0.2, -4.2), (-3.8, -6.4)], w=(0.9, 1.1), al=0.6, lu=0.24),
    28: dict(mid=[(0, 0), (0.1, -3), (0.1, -9), (0.7, -16), (2.0, -36)], at=24.0, rw=9.3, rl=7.8, duct=2.0, top=0.56, tj=(4.0, 11.0), off=7.0, sm=5, hj=(5.5, 11.5), down=(-0.3, -1), go=[(0, 0), (1.9, -0.6), (2.7, -4.0), (0.6, -8.0), (-4.4, -11.4)], w=(1.1, 1.3), al=0.62, lu=0.28),
    35: dict(mid=[(0, 0), (0.2, -5), (0.4, -14), (2.6, -24), (5.4, -34), (6.6, -58)], at=42.0, rw=10.0, rl=8.4, duct=1.0, top=0.66, tj=(13.0, 20.0), hj=(11.0, 17.0), down=(-0.1, -1), go=[(0, 0), (2.4, -0.6), (3.4, -6.0), (2.0, -13.0), (-4.6, -19.6)], w=(1.1, 1.5), al=0.6, lu=0.3),
}


def sacs(D, F):
    """World shapes: yolk sac (lining + wall), stalk with the allantois in it, the belly gap."""
    Q, e, p = SAC[D["day"]], D["e"], D["path"]
    k = 1.0
    Ft, Fh = F(p["s_tail"]), F(p["s_head"])
    tl = lambda a, b: C.from_local(Ft, a, b)
    hd = lambda a, b: C.from_local(Fh, a, b)
    K = {}
    ht, hb = D["_tailh"](p["s_tail"]), D["_tfl"](p["s_tail"])     # skin side and gut side of the tail edge
    lu = Q["lu"]
    # stalk: its root spans the tail edge plus the allantois canal; the canal is a slit open toward the gut
    h_al = hb - lu - 0.4 * e                                       # canal centre at the root
    lo = h_al - lu - 2 * e - 0.55 * Q["w"][0]
    r0 = tl(0, (ht + lo) / 2)
    n = 26
    c, N = lay([(r0[0] + x, r0[1] + z) for x, z in Q["go"]], n)
    d0 = tl(-1, (ht + lo) / 2); dr = (d0[0] - r0[0], d0[1] - r0[1])     # outward at the root
    N[0] = (-dr[1], dr[0])                                          # left of travel = the gut side at the tail edge
    W = [C.lerp((ht - lo) / 2, C.lerp(Q["w"][0], Q["w"][1], i / (n - 1)), C.smooth(i / 5)) for i in range(n)]
    s_ = 1 if (tl(0, lo)[0] - r0[0]) * N[0][0] + (tl(0, lo)[1] - r0[1]) * N[0][1] > 0 else -1     # side of the canal
    shift = [s_ * ((ht + lo) / 2 - h_al) * (1 - C.smooth(i / 6)) for i in range(n)]
    al = [(c[i][0] + N[i][0] * shift[i], c[i][1] + N[i][1] * shift[i]) for i in range(n)]
    ia = max(6, round(Q["al"] * (n - 1)))
    A = [al[min(n - 1, int(j / 13 * ia))] if False else tuple(C.lerp(al[int(j / 13 * ia)][q], al[min(n - 1, int(j / 13 * ia) + 1)][q], j / 13 * ia - int(j / 13 * ia)) for q in (0, 1)) for j in range(14)]
    AN = [N[min(n - 1, round(j / 13 * ia))] for j in range(14)]
    side = lambda pts, nn, w: [(q[0] + m[0] * v, q[1] + m[1] * v) for q, m, v in zip(pts, nn, w)]
    sl = [lu + 2 * e] * 13 + [lu + 2 * e]
    K["stalk"] = side(c, N, W) + side(c, N, [-v for v in W])[::-1] + side(A, AN, [-v for v in sl]) + side(A, AN, sl)[::-1]
    end = (A[-1][0] + (A[-1][0] - A[-2][0]) * 0.02, A[-1][1])
    near, far = side(A, AN, [-s_ * (lu + e)] * 14), side(A, AN, [s_ * (lu + e)] * 14)
    tip = [(A[-1][0] - AN[-1][0] * s_ * (lu + e) * math.cos(t) + (AN[-1][1]) * (lu + e) * math.sin(t), A[-1][1] - AN[-1][1] * s_ * (lu + e) * math.cos(t) - AN[-1][0] * (lu + e) * math.sin(t))
           for t in [math.pi * i / 6 for i in range(1, 6)]]
    # keep the tip pointing outward
    out = (A[-1][0] - A[-2][0], A[-1][1] - A[-2][1])
    if (tip[2][0] - A[-1][0]) * out[0] + (tip[2][1] - A[-1][1]) * out[1] < 0:
        tip = [(2 * A[-1][0] - x, 2 * A[-1][1] - z) for x, z in tip][::-1]
    K["allantois"] = [q + (0.8 * e,) for q in near[:-1] + [near[-1]] + tip + [far[-1]] + far[:-1][::-1]]
    io = min(n - 2, ia + (n - 1 - ia) // 2); K["stalk-out"] = blob(c[io][0], c[io][1], 0.3, 0.3, 8, 2)   # its label points past the allantois
    # yolk sac: a flask; near the body its tail side runs along the stalk and its head side along the septum's free face
    Eh, Sh = hd(0, D["_floor"](p["s_head"])), hd(0, D["_chest"](p["s_head"]))
    along = [(c[i][0] + N[i][0] * s_ * (W[i] + 1.9 * e), c[i][1] + N[i][1] * s_ * (W[i] + 1.9 * e)) for i in range(n)]
    along[0] = (c[0][0] + N[0][0] * s_ * (W[0] - 0.55 * Q["w"][0] + 0.2 * e), c[0][1] + N[0][1] * s_ * (W[0] - 0.55 * Q["w"][0] + 0.2 * e))
    dn = Q["down"]
    off = Q.get("off", 2.2) * e; fo = hd(off, C.lerp(D["_floor"](p["s_head"]), D["_chest"](p["s_head"]), 0.35)); fs = hd(off, D["_chest"](p["s_head"]))
    face = [Eh, fo, fs] + [(fs[0] + dn[0] * k, fs[1] + dn[1] * k) for k in (1, 2, 3, 6, 10, 16)]
    def walk(P, l):
        for a, b in zip(P, P[1:]):
            d = math.dist(a, b)
            if l <= d: return (a[0] + (b[0] - a[0]) * l / d, a[1] + (b[1] - a[1]) * l / d)
            l -= d
        return P[-1]
    G = Q["top"]
    M = tuple(C.lerp(along[0][q], Eh[q], G) for q in (0, 1))
    m = 60
    c2, N2 = lay([(M[0] + x, M[1] + z) for x, z in Q["mid"]], 200)
    L = [0.0]
    for a, b in zip(c2, c2[1:]): L.append(L[-1] + math.dist(a, b))
    tot = Q["at"] + Q["rl"]
    def at(l):
        j = next((i for i in range(len(L) - 1) if L[i + 1] >= l), len(L) - 2)
        t = (l - L[j]) / ((L[j + 1] - L[j]) or 1)
        return [C.lerp(c2[j][q], c2[j + 1][q], t) for q in (0, 1)], N2[j]
    def wid(l):
        u = (l - Q["at"]) / Q["rl"]
        if u >= 0: return Q["rw"] * math.sqrt(max(0.0, 1 - u * u))
        return Q["duct"] + (Q["rw"] - Q["duct"]) * C.smooth((u + 1.45) / 1.45)     # a soft shoulder, no corner where the neck meets the sac
    ls = [tot * (1 - (1 - i / (m - 1)) ** 1.6) for i in range(m)]
    side_t, side_h = [], []
    for l in ls:
        q, nn = at(l); w = wid(l)
        for sgn, P_, S_, (l0, l1) in ((-1, along, side_t, Q["tj"]), (1, face, side_h, Q["hj"])):
            x = C.smooth((l - l0) / (l1 - l0)); f_ = (q[0] + nn[0] * sgn * w, q[1] + nn[1] * sgn * w); g_ = walk(P_, l)
            S_.append((C.lerp(g_[0], f_[0], x), C.lerp(g_[1], f_[1], x)))
    loop = side_t + side_h[::-1][1:]
    for _ in range(Q.get("sm", 14)):     # iron out the joins (the two ends stay put)
        loop = [loop[0]] + [tuple((a[q] + 2 * b[q] + c_[q]) / 4 for q in (0, 1)) for a, b, c_ in zip(loop, loop[1:], loop[2:])] + [loop[-1]]
    # even spacing
    LL = [0.0]
    for a, b in zip(loop, loop[1:]): LL.append(LL[-1] + math.dist(a, b))
    pts, j = [], 0
    NP = 100
    for i in range(NP):
        x = LL[-1] * i / (NP - 1)
        while j < len(LL) - 2 and LL[j + 1] < x: j += 1
        t = (x - LL[j]) / ((LL[j + 1] - LL[j]) or 1)
        pts.append(tuple(C.lerp(loop[j][q], loop[j + 1][q], t) for q in (0, 1)))
    K["yolk-lining"] = [q + (e,) for q in pts]
    out_ = []
    for i, q in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(NP - 1, i + 1)]
        d = math.dist(a, b) or 1
        out_.append((q[0] + (b[1] - a[1]) / d * 1.7 * e, q[1] - (b[0] - a[0]) / d * 1.7 * e, 0.7 * e))
    # the wall lies outside the lining: away from the flask's middle line
    cx, cz = sum(q[0] for q in pts) / NP, sum(q[1] for q in pts) / NP
    i = NP // 2
    if math.dist(out_[i][:2], (cx, cz)) < math.dist(pts[i], (cx, cz)):
        out_ = [(2 * q[0] - o[0], 2 * q[1] - o[1], o[2]) for q, o in zip(pts, out_)]
    K["yolk-wall"] = out_
    # the belly gap: from the head edge's skin to the tail edge's skin
    St = tl(0, ht)
    gx, gz = (Sh[0] + St[0]) / 2, (Sh[1] + St[1]) / 2
    g = math.dist(Sh, St) / 2 + 1.2 * D["wall"]
    tilt = math.degrees(math.atan2(Sh[1] - St[1], Sh[0] - St[0]))
    K["gap"] = blob(gx, gz, g, 0.45 * g, 36, 2, tilt)
    ld = min(0.62 * Q["at"] + 0.5, tot * 0.6)      # the duct's place: half-way between its two walls
    ctr = lambda P: min(P, key=lambda a: abs(math.dist(a[:2], at(ld)[0])))
    half = NP // 2; a, b = ctr(pts[:half]), ctr(pts[half:]); K["duct"] = blob((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0.3, 0.3, 8, 2)
    q = at(max(0.3, Q["at"]))[0]; K["yolk-sac"] = blob(q[0], q[1], 0.3, 0.3, 8, 2)
    return K


HR = 0.14
def ride(oid):
    """How strongly each point goes with the tail edge and the head edge while the days run (1 = fixed to it, 0 = free)."""
    f = lambda i, n, a: round(1 - C.smooth(i / (a * (n - 1))), 3)
    if oid in ("yolk-lining", "yolk-wall"): return {"turn": False, "tail": [f(i, 100, HR) for i in range(100)], "head": [f(99 - i, 100, HR) for i in range(100)]}
    if oid == "stalk":
        return {"tail": [1.0] * 80}    # the whole stalk swings with the tail end
    if oid == "allantois":
        return {"tail": [1.0] * 33}
    if oid == "stalk-out": return {"tail": [1.0] * 8}
    if oid == "gap": return {"tail": [0.5] * 36, "head": [0.5] * 36}
    return {}


def frame(D):
    return C.path_at(PATH, D["path"])


def even(F, c, n):
    """The same band, its points spread evenly along what is seen (a bend opens the outside of a band)."""
    W = [C.to_world(F, q[0], q[1]) for q in c]
    L = [0.0]
    for a, b in zip(W, W[1:]): L.append(L[-1] + math.dist(a, b))
    out, j = [], 0
    for i in range(n):
        x = L[-1] * i / (n - 1)
        while j < len(L) - 2 and L[j + 1] < x: j += 1
        t = (x - L[j]) / ((L[j + 1] - L[j]) or 1)
        out.append(tuple(a + (b - a) * t for a, b in zip(c[j], c[j + 1])))
    return out


ANG = {"curl", "neck", "fold_head", "chest", "fold_tail", "rump"}   # angles; every other number is a length


def scaled(D, k):
    f = lambda q, v: v if q in ANG or q in ("hm", "hs", "hr", "shut", "day") else tuple(x * k for x in v) if isinstance(v, tuple) else v * k
    return {**{q: f(q, v) for q, v in D.items() if q != "path" and q[0] != "_"}, "path": {q: f(q, v) for q, v in D["path"].items()}}


def longest(D):   # greatest length of the body (units): the skin and the nerve tissue
    F, K = frame(D), body(D)
    P = [q for o in ("skin-back", "skin-chest", "skin-tail") for q in C.offset([C.to_world(F, a, b) + (t,) for a, b, t in K[o]])]
    return max(math.dist(a, b) for a in P for b in P[::3])


for d_ in DAY:
    DAY[d_]["day"] = d_
    DAY[d_] = scaled(DAY[d_], SIZE[d_] * 10 / longest(DAY[d_]))


OUTLINES = [   # id, layer, band, draw, anchor (a band: half the share along it — 0.25 = its middle), days (None = all) — EDIT. Listed back to front: a later piece stands a hair further out on the cut face
    ("amnion", "sacs", True, True, 0.36, None), ("yolk-wall", "sacs", True, True, 0.25, None),
    ("stalk", "stalk", False, True, "centroid", None),
    ("back-meso", "mesoderm", True, True, 0.25, None), ("chest-wall", "mesoderm", True, True, 0.25, None), ("gut-meso", "mesoderm", False, True, 0.5, None), ("tail-wall", "mesoderm", True, True, 0.25, None),
    ("notochord", "mesoderm", True, True, 0.2, None),
    ("neural", "ectoderm", True, True, 0.33, None), ("skin-back", "ectoderm", True, True, 0.25, None), ("skin-chest", "ectoderm", True, True, 0.25, None), ("skin-tail", "ectoderm", True, True, 0.25, None),
    ("mouth-skin", "ectoderm", True, True, 0.25, None), ("cloacal-skin", "ectoderm", True, True, 0.25, None),
    ("septum", "septum", False, True, "centroid", (20, 35)), ("heart", "heart", False, True, "centroid", (20, 35)),
    ("yolk-lining", "endoderm", True, True, 0.25, None), ("allantois", "endoderm", True, True, 0.25, None),
    ("gut-back", "endoderm", True, True, 0.25, None), ("gut-front", "endoderm", True, True, 0.25, None), ("gut-tail", "endoderm", True, True, 0.25, None),
    ("mouth-gut", "endoderm", True, True, 0.25, None), ("cloacal-gut", "endoderm", True, True, 0.25, None),
    ("liver", "endoderm", False, True, "centroid", (24, 35)),
] + [(f"cord-{i}", "endoderm", False, True, "centroid", (29, 35)) for i in range(1, 9)] + [
    ("lung-a", "endoderm", False, True, "centroid", (26, 35)), ("lung-b", "endoderm", False, True, "centroid", (29, 35)),
    ("pancreas-d", "endoderm", False, True, "centroid", (30.5, 35)), ("pancreas-v", "endoderm", False, True, "centroid", (30.5, 35)),
    ("level", "level", False, True, "centroid", (27.5, 29)), ("level-line", "level", True, True, 0.25, (27.5, 29)),
    ("foregut", "endoderm", False, False, "centroid", None), ("midgut", "endoderm", False, False, "centroid", None), ("hindgut", "endoderm", False, False, "centroid", None), ("cloaca", "endoderm", False, False, "centroid", None),
    ("mouth", "ectoderm", False, False, "centroid", None), ("cloaca-end", "ectoderm", False, False, "centroid", None),
    ("duct", "sacs", False, False, "centroid", None), ("yolk-sac", "sacs", False, False, "centroid", None), ("gap", "stalk", False, False, "centroid", (27, 35)), ("stalk-out", "stalk", False, False, "centroid", None), ("septum-mid", "septum", False, False, "centroid", (20, 35)),
]


def box(K, F):
    P = []
    for oid, _, band, draw, _, dd in OUTLINES:
        if draw and oid not in ("level", "level-line"): P += [(q[0], q[1]) if oid in WORLD else C.to_world(F, q[0], q[1]) for q in K[oid]]
    X, Z = [q[0] for q in P], [q[1] for q in P]
    return (max(X) + min(X)) / 2, (max(Z) + min(Z)) / 2, max(max(X) - min(X), max(Z) - min(Z))


WORLD = ("yolk-lining", "yolk-wall", "stalk", "allantois", "gap", "duct", "yolk-sac", "stalk-out")   # shapes given in the world, not in the body's frame
KEYS, BOX = {}, {}
EVEN = {"skin-back": 70, "skin-chest": 44, "skin-tail": 20, "gut-back": 60, "gut-front": 40, "chest-wall": 40, "amnion": 110}
for d_, D_ in DAY.items():
    F_, K_ = frame(D_), body(D_)
    K_.update(sacs(D_, F_)); cx_, cz_, BOX[d_] = box(K_, F_)
    D_["path"].update(off_x=-cx_, off_z=-cz_); F_, K_ = frame(D_), body(D_)
    KEYS[d_] = {o: even(F_, c, EVEN[o]) if o in EVEN else c for o, c in K_.items()}
    KEYS[d_].update(sacs(D_, F_))
    lv_, y_ = K_["_lv"]
    def inside(q, P):
        return sum((a[1] > q[1]) != (b[1] > q[1]) and q[0] < (b[0] - a[0]) * (q[1] - a[1]) / (b[1] - a[1]) + a[0] for a, b in zip(P, P[1:] + P[:1])) % 2
    sep_ = [C.to_world(F_, *q) for q in K_["septum"]]
    end_ = next((h / 10 for h in range(0, -300, -1) if inside(C.to_world(F_, lv_, h / 10), sep_)), -6.0) - 0.8 if d_ == 28 else -6.0
    KEYS[d_]["level-line"] = [(lv_, y_ + (end_ - y_) * i / 7, 0.17) for i in range(8)]
SPACE = {o: ride(o) for o in WORLD}



def r3(P):
    return None if P is None else [[round(v, 3) for v in q] for q in P]


THICK = {18: 0.12, 22: 0.25, 24: 0.3, 28: 0.4, 35: 0.7}   # mm, how thick the slice is — EDIT
FIT = {18: 1.36, 22: 1.36, 24: 1.38, 28: 1.44, 35: 1.44}   # the view is this much wider than the drawing, so labels have room beside it — EDIT
CITE = {   # stage, cite, mark (draft rows C1–C5)
    18: ("CS08", "E06.03, E05.02 · R06 CS8, R08 (1–1.5 mm)", "✔✔"), 22: ("CS10", "E06.03, E07.01, E07.04 · R06 CS9, CS10 (3–3.5 mm)", "✔✔"),
    24: ("CS11", "E06.03, E07.01, E07.04, E15.04 · R06 CS11, R05ak", "✔✔"), 28: ("CS12", "E06.03, E07.01, E07.04, E14.01 · R06 CS12, R05gh, R05fb", "✔✔"),
    35: ("CS15", "E06.03, E06.06 Tbl 6.4, E07.04, E14.01, E15.06 · R06 CS15, R05gm, R05ak", "✔✔")}
SIZED = {"skin-back", "skin-chest", "skin-tail"}   # the body's outer edge: checked against the stamp


def outlines():
    outs = []
    for oid, layer, band, draw, anchor, dd in OUTLINES:
        o = {"id": oid, "layer": layer}
        if band: o["band"] = True
        if oid in SPACE:
            o["space"] = True
            if SPACE[oid]: o["ride"] = SPACE[oid]
        if dd: o["days"] = list(dd)
        if not draw: o["draw"] = False
        if oid in SIZED: o["size"] = True
        if anchor != "centroid": o["anchor"] = anchor
        o["keys"] = {str(d): r3(K.get(oid)) for d, K in KEYS.items()}
        outs.append(o)
    return outs


def scene():
    days = []
    for d, D in DAY.items():
        st, cite, mark = CITE[d]
        days.append({"day": d, "stage": st, "size_mm": SIZE[d], "cite": cite, "mark": mark, "fit_mm": round(BOX[d] * FIT[d] / 10, 2),
                     "params": {**{k: round(v, 4) for k, v in D["path"].items()}, "thick": THICK[d]}})
    L = lambda layer, at, text, days, pr: {"layer": layer, "at": at, "text": text, "days": days, "priority": pr}
    F = lambda text, cite, mark: {"text": text, "cite": cite, "mark": mark}
    return {
        "spec": 1, "id": "sc-E06.03.01", "version": 1, "book": "E",
        "cards": ["E06.03.01", "E06.03.02", "E06.03.03"],
        "title": "The body folds",
        "summary": "A slice along the midline, days 18–35: head and tail curl under, the gut is taken in, and the septum transversum swings from under the head to the tail side of the heart, just below it. The ring marks the umbilical ring, the bracket marks neck segments C3–C5; the heart is the rounded block in its own dark space, the septum the plate beside it.",
        "units": {"mm_per_unit": 0.1},
        "days": days, "start_day": 18,
        "layers": [
            {"id": "ectoderm", "token": "ecto", "label": "Ectoderm"},
            {"id": "mesoderm", "token": "meso", "label": "Mesoderm"},
            {"id": "septum", "token": "meso", "label": "Septum transversum"},
            {"id": "heart", "token": "meso", "label": "Heart"},
            {"id": "endoderm", "token": "endo", "label": "Endoderm"},
            {"id": "sacs", "token": "ctx", "label": "Amnion + yolk sac"},
            {"id": "stalk", "token": "ctx", "label": "Stalk + umbilical ring"},
            {"id": "level", "token": "guide", "label": "C3–C5 level"},
        ],
        "parts": [{"kind": "loft", "path": {**PATH, "length_mm": "thick"}, "outlines": outlines()},
                  {"kind": "mark", "on": "gap", "layer": "stalk"}],
        "labels": [   # EDIT: ≤ 3 words; priority 1 = the lesson's subject, placed first
            L("septum", "septum-mid", "Septum transversum", [20, 35], 1), L("heart", "heart", "Heart", [20, 35], 1),
            L("stalk", "gap", "Umbilical ring", [27, 35], 1), L("level", "level", "C3–C5 level", [27.5, 29], 2),
            L("ectoderm", "mouth", "Oropharyngeal membrane", [18, 19.9], 1), L("ectoderm", "cloaca-end", "Cloacal membrane", [18, 19.9], 1), L("ectoderm", "cloaca-end", "Cloacal membrane", [20, 30], 5),
            L("ectoderm", "skin-chest", "Head fold", [20.5, 24.4], 2), L("ectoderm", "skin-tail", "Tail fold", [22.5, 25.5], 2),
            L("ectoderm", "mouth", "Oropharyngeal membrane", [20, 24.4], 4), L("ectoderm", "mouth", "Mouth opening", [24.6, 26.9], 4),
            L("endoderm", "foregut", "Foregut", [21.5, 35], 2), L("endoderm", "midgut", "Midgut", [24.5, 32.9], 3), L("endoderm", "midgut", "Midgut", [33, 35], 4), L("endoderm", "hindgut", "Hindgut", [25.6, 35], 3),
            L("sacs", "duct", "Vitelline duct", [26, 35], 3), L("sacs", "yolk-sac", "Yolk sac", [18, 35], 3), L("sacs", "amnion", "Amnion", [18, 35], 4),
            L("endoderm", "liver", "Liver bud", [24, 29.5], 3), L("endoderm", "cord-5", "Liver cords", [32, 35], 2),
            L("endoderm", "lung-a", "Lung bud", [27, 30], 4), L("endoderm", "lung-b", "Lung buds", [31.5, 35], 4),
            L("endoderm", "pancreas-d", "Dorsal pancreatic bud", [33, 35], 3), L("endoderm", "pancreas-v", "Ventral pancreatic bud", [33, 35], 2),
            L("endoderm", "cloaca", "Cloaca", [27, 30], 5),
            L("stalk", "stalk-out", "Connecting stalk", [18, 35], 4), L("endoderm", "allantois", "Allantois", [27, 30], 5),
            L("ectoderm", "neural", "Neural plate", [18, 20.4], 4), L("ectoderm", "neural", "Neural tube", [21.5, 35], 4), L("mesoderm", "notochord", "Notochord", [18, 20.4], 5),
        ],
        "facts": [
            F("Around day 18 the embryo is still a flat disc between two sacs: the amnion above it and the yolk sac below it.", "E06.03, E05.02 · R06 CS8", "✔"),
            F("At each end of the disc one spot has no mesoderm, only ectoderm on endoderm: the oropharyngeal membrane at the head end, the cloacal membrane at the tail end.", "E05.02, E06.03", "✔"),
            F("The growing brain and the lengthening neural tube push the disc up into the amniotic sac, and its two ends curl under.", "E06.03", "✔"),
            F("Around day 22 the head fold is clear and the tail fold is only starting.", "E06.03 · R06 CS10", "✔✔"),
            F("The septum transversum is a block of mesoderm. As the head end curls, the heart's space and this plate are carried round under the head: the plate rides, it does not slide.", "E07.04", "✔"),
            F("Showing the plate already at days 20–22 follows newer staging; the book's drawings first name it at about day 24.", "E07.04 · R06 CS9", "✚"),
            F("By about day 28 the septum transversum lies on the tail side of the heart, just below it, and above the yolk sac's duct, level with neck segments C3 to C5.", "E07.04, E07.05 · R10 ch8 p148", "✔"),
            F("The gut's middle part stays open to the yolk sac. The vitelline duct that joins them is wide at first and long and thin by week 5.", "E06.03", "✔"),
            F("The mouth end opens when the oropharyngeal membrane breaks down in week 4.", "E06.03 · R06 CS11", "✔✔"),
            F("The cloacal membrane at the tail end is still closed at these days.", "E06.03", "✔"),
            F("A liver bud grows from the gut lining into the septum transversum from about days 24–26; by day 35 cords of liver cells run through the plate.", "E15.04, E07.04 · R06 CS11, R05ak, R05gh", "⚑"),
            F("A lung bud is there by about day 28 and two by day 35.", "E14.01 · R06 CS12, R05fb", "✔✔"),
            F("The dorsal and the ventral pancreatic bud are both clear by about day 35.", "E15.06 · R06 CS15, R05gm", "✔✔"),
            F("Part of the allantois is taken into the body at the tail end as the cloaca; the rest lies in the connecting stalk.", "E06.03", "✔"),
            F("The folding draws the amnion round the whole body. The belly stays open only at the umbilical ring, where the duct and the stalk pass through.", "E06.03, E07.01 · R06 CS13", "✔"),
        ],
        "camera": {"azimuth_deg": -90, "elevation_deg": 0, "fit_mm": days[0]["fit_mm"]},
        "views": [{"id": "slice", "label": "Cut face", "azimuth_deg": -90, "elevation_deg": 0},
                  {"id": "angled", "label": "Turned a little", "azimuth_deg": -62, "elevation_deg": 18}],
        "cut": {"axis": "y", "at": 0.0, "on": False},
        "disclaimers": [
            "colours illustrative",
            "sacs and layer thickness not to scale",
            "side folds not in this view",
            "openings beside the gut not in this cut",
            "a thin slice along the midline: the nerve tube is drawn solid, without its channel",
            "gut drawn wide, without stomach or loops; heart drawn solid, without chambers",
            "the lung buds are turned into this cut; blood vessels are not drawn",
        ],
        "stills": [18, 20, 22, 23, 24, 26, 28, 31.5, 35], "debug": False,
    }


COL = {"sacs": (150, 156, 168), "mesoderm": (214, 96, 84), "ectoderm": (74, 128, 214), "endoderm": (226, 190, 70), "septum": (240, 130, 110), "heart": (190, 50, 60), "stalk": (190, 196, 205), "level": (255, 255, 255)}


def preview(S, days, out, W=640, H=540, cols=3, crop=None):
    from PIL import Image, ImageDraw
    rows = math.ceil(len(days) / cols)
    im = Image.new("RGB", (W * cols, H * rows), (24, 28, 36))
    g = ImageDraw.Draw(im)
    for i, d in enumerate(days):
        shp = C.shapes_at(S, S["parts"][0], d)
        X = [q[0] for _, P in shp for q in P]; Z = [q[1] for _, P in shp for q in P]
        if crop: X, Z = [crop[0], crop[2]], [crop[1], crop[3]]
        k = min((W - 60) / (max(X) - min(X)), (H - 60) / (max(Z) - min(Z)))
        ox, oz = W * (i % cols) + W / 2, H * (i // cols) + H / 2
        cx, cz = (max(X) + min(X)) / 2, (max(Z) + min(Z)) / 2
        f = lambda q: (ox + (q[0] - cx) * k, oz - (q[1] - cz) * k)
        for ol, P in shp:
            if ol.get("draw") is False: g.line([f(q) for q in P] + [f(P[0])], fill=(255, 255, 0)); continue
            c = COL[ol["layer"]]
            g.polygon([f(q) for q in P], fill=c, outline=tuple(v // 2 for v in c))
        body_ = [q for ol, P in shp if ol["layer"] not in ("sacs", "stalk", "level") for q in P]
        gl = max(math.dist(a, b) for a in body_[::7] for b in body_[::7])
        g.text((ox - W / 2 + 12, oz - H / 2 + 10), f"day {d}  length {gl / 10:.2f} mm  centre {cx:.1f},{cz:.1f}  box {max(X)-min(X):.0f}x{max(Z)-min(Z):.0f}", fill=(255, 255, 255))
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out)
    print("preview", out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--preview", nargs="*", type=float)
    ap.add_argument("--debug", action="store_true"); ap.add_argument("--only"); ap.add_argument("--crop", nargs=4, type=float); ap.add_argument("--out", default="out/v5d/preview.png")
    a = ap.parse_args()
    S = scene()
    if a.preview is not None:
        preview(S, a.preview or [18, 20, 22, 23, 24, 26, 28, 31.5, 35], ROOT / a.out, crop=a.crop)
        return 0
    for o in S["parts"][0]["outlines"]:
        if a.only and o["id"] != a.only: continue
        if a.debug or a.dry_run or a.only: print(f"{o['id']:14} {o['layer']:9} {len(next(iter(o['keys'].values()))):4} points", o["keys"] if a.debug and a.only else "")
    print("fit (mm):", {d["day"]: d["fit_mm"] for d in S["days"]})
    if a.dry_run or a.only: return 0
    txt = json.dumps(S, ensure_ascii=False, indent=1)
    txt = re.sub(r"\[\s+((?:-?[\d.e-]+,\s+)*-?[\d.e-]+)\s+\]", lambda m: "[" + ", ".join(x.strip() for x in m.group(1).split(",")) + "]", txt)   # points on one line
    txt = re.sub(r"\[\s+((?:\[[^\[\]]*\],?\s*)+)\]", lambda m: "[" + re.sub(r"\s*\n\s*", " ", m.group(1)).strip() + "]", txt)
    OUT.write_text(txt + "\n", encoding="utf-8", newline="\n")
    print("wrote", OUT.relative_to(ROOT), len(txt) // 1024, "KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
