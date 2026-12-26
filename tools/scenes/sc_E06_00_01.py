#!/usr/bin/env python3
"""Biology Studio — authoring helper for scene sc-E06.00.01 "From flat disc to baby" (V5e). Owner doc: docs/scene-spec.md §6 `form`.

Writes content/E/scenes/sc-E06.00.01.json: the outer body at eight ages, day 21 → week 38, each at its true crown–rump (or greatest) length.
Facts: claude/drafts/v5cde-scene-facts-draft.md §4 (own words, book sections cited).

A body = tapered tubes. Points are [front, left, up, a, b] in BODY LENGTHS: a = half-thickness in the plane the tube bends in, b = across it.
`pose(day)` gives rough numbers; `norm()` then scales and centres each day so its `size: true` tubes measure exactly 1 (the stamp's length).
Every tube keeps the same number of points on every key; None = not there. Mirrored tubes are drawn for the left side only.
A part that must vanish on the next key is tucked inside the body there (day 28: folds, somites), so it never floats while it shrinks.

Run from the repo root:  python tools/scenes/sc_E06_00_01.py [--dry-run | --preview] [--debug]
Then: python tools/scene-check/check.py --only sc-E06.00.01  ·  python tools/stills/stills.py --only sc-E06.00.01
EDIT: the numbers in pose(); HEAD = head height as a share of crown–rump length; layers/labels/facts/disclaimers in scene().
"""
import argparse, json, math, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "content" / "E" / "scenes" / "sc-E06.00.01.json"
sys.path.insert(0, str(ROOT / "tools" / "scene-check"))
import form   # the checker's mirror of the engine's tube maths: used here to measure each body
for _f in (sys.stdout, sys.stderr):
    if hasattr(_f, "reconfigure"): _f.reconfigure(encoding="utf-8")

DAYS = [21, 28, 35, 56, 84, 140, 196, 266]
HEAD = {56: 0.5, 84: 0.45, 140: 0.44, 196: 0.385, 266: 0.35}   # EDIT: head height / CRL (book: ½ of CRL at the start of month 3, ⅓ and ¼ of STANDING height at month 5 and birth)


def along(P, i):
    """A point part-way along a list of points (i may be 3.5)."""
    j = min(int(i), len(P) - 2); return [p + (q - p) * (i - j) for p, q in zip(P[j], P[j + 1])]


def ball(cx, cy, cz, h, a, b, tilt=0, n=7):
    """A rounded head `h` high along an axis tilted `tilt`° forward, a = half-depth, b = half-width; n points, caps included in h."""
    U = [-1, -0.8, -0.45, 0, 0.45, 0.8, 1]; F = [1] * 7   # the round caps close it: full width at both ends, else a crease rings the skull
    ze = h / 2 - F[-1] * min(a, b); c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt)); out = []
    for i, f in enumerate(F):
        t = U[i] * ze; out.append([cx + t * s, cy, cz + t * c, a * f, b * f])
    return out


def hand(W, d, s, r, L):
    """Palm + five gently curled fingers from the wrist W along d, spread along s; r = palm half-width, L = finger length. Every finger starts inside the palm."""
    u = lambda v: [x / math.hypot(*v) for x in v]; d, s = u(d), u(s); n = u([d[1] * s[2] - d[2] * s[1], d[2] * s[0] - d[0] * s[2], d[0] * s[1] - d[1] * s[0]])
    at = lambda k, m, c=0.0: [W[j] + d[j] * k + s[j] * m + n[j] * c for j in range(3)]
    palm = [[*at(-r * 0.2, 0), r * 0.5, r * 0.72], [*at(r * 1.3, 0), r * 0.46, r * 0.96]]
    F = {}
    for i, (m, l) in enumerate([(-0.72, 0.62), (-0.62, 0.95), (-0.2, 1), (0.22, 0.93), (0.62, 0.76)]):
        k0, sp = (0.3, 1.5) if i == 0 else (1.2, 0.35); w = 0.27 if i else 0.3
        P = [at(r * k0, r * m), at(r * k0 + L * l * 0.6, r * m * (1 + sp * 0.5), L * 0.04), at(r * k0 + L * l * 1.05, r * m * (1 + sp * 0.75), L * 0.2)]
        F[f"{i + 1}"] = [[*p, r * w * q, r * w * q] for p, q in zip(P, (1, 0.95, 0.82))]
    return palm, F


def limb(A, J, B, r, w):
    """Two bones with a rounded joint: A → joint J → B in six points, thickness r × w."""
    mix = lambda p, q, k: [x + (y - x) * k for x, y in zip(p, q)]; p, q = mix(J, A, 0.3), mix(J, B, 0.3); top = [(2 * j + x + y) / 4 for j, x, y in zip(J, p, q)]
    return [[*v, r * k, r * k] for v, k in zip([A, mix(A, J, 0.4), p, top, q, B], w)]


def pose(d):
    """→ {tube id: points or None} for one key day, before norm()."""
    T = {}
    if d == 21:   # a flat, pear-shaped disc standing on its tail end, seen from the back; two raised folds with the groove between them
        T["trunk"] = [[0, 0, z, 0.03, b] for z, b in [(-0.42, 0.07), (-0.34, 0.12), (-0.25, 0.145), (-0.16, 0.15), (-0.07, 0.15), (0.02, 0.15), (0.1, 0.16), (0.17, 0.175), (0.22, 0.185)]]
        T["head"] = [[0, 0, z, 0.03, b] for z, b in [(0.2, 0.18), (0.27, 0.19), (0.33, 0.185), (0.38, 0.16), (0.42, 0.11)]]
        T["fold"] = [[-0.03, y, z, 0.026, 0.024] for y, z in [(0.03, -0.24), (0.034, -0.12), (0.036, 0.0), (0.045, 0.12), (0.07, 0.25), (0.062, 0.36), (0.02, 0.42)]]
        for i, (z, r) in enumerate([(0.045, 0.024), (-0.02, 0.026), (-0.085, 0.026), (-0.145, 0.015)]): T[f"somite-{i + 1}"] = [[-0.026, 0.074, z, r, r * 0.8], [-0.026, 0.108, z, r, r * 0.8]]
        T["heart"] = [[0.0, 0, 0.3, 0.02, 0.05], [0.0, 0, 0.33, 0.02, 0.05]]; T["belly"] = [[0, 0, z, 0.02, 0.06] for z in (0.2, 0.1, 0.0, -0.1, -0.2)]
        T["arm"] = [[0, 0.07 + 0.012 * i, 0.12 - 0.025 * i, 0.014, 0.02] for i in range(4)]; T["leg"] = [[0, 0.03 + 0.01 * i, -0.26 - 0.02 * i, 0.014, 0.02] for i in range(4)]
        T["cord"] = [[0, 0, z, 0.014, 0.03] for z in (-0.12, -0.16, -0.2, -0.24)]
        T["tail"] = [[0, 0, z, 0.02, 0.03] for z in (-0.3, -0.33, -0.36, -0.39)]
        return T
    if d in (28, 35):   # the C: back = a big arc, head bent over the heart, tail curled up in front
        tight = d == 35; R = 0.30 if not tight else 0.285; t0, t1 = (292, 112) if not tight else (300, 108)
        arc = [(math.radians(t0 + (t1 - t0) * i / 8), i / 8) for i in range(9)]
        W = [0.062, 0.078, 0.09, 0.098, 0.1, 0.1, 0.098, 0.097, 0.097] if not tight else [0.07, 0.092, 0.11, 0.12, 0.125, 0.122, 0.118, 0.114, 0.112]
        T["trunk"] = [[R * math.cos(t), 0, R * math.sin(t), W[i], W[i] * 0.86] for i, (t, _) in enumerate(arc)]
        T["head"] = [[-0.09, 0, 0.28, 0.088, 0.078], [0.035, 0, 0.33, 0.108, 0.094], [0.155, 0, 0.32, 0.118, 0.1], [0.235, 0, 0.25, 0.1, 0.092], [0.265, 0, 0.17, 0.07, 0.07]] if not tight else \
                    [[-0.08, 0, 0.27, 0.102, 0.088], [0.05, 0, 0.335, 0.132, 0.116], [0.185, 0, 0.33, 0.148, 0.13], [0.275, 0, 0.235, 0.13, 0.118], [0.29, 0, 0.13, 0.085, 0.085]]
        T["heart"] = [[-0.02, 0, 0.10, 0.125, 0.088], [0.10, 0, 0.06, 0.095, 0.082]] if not tight else [[0.02, 0, 0.05, 0.15, 0.11], [0.10, 0, 0.0, 0.12, 0.105]]
        T["belly"] = [[r * math.cos(math.radians(t)), 0, r * math.sin(math.radians(t)), w, w * 0.8] for r, t, w in ([(0.2, 125, 0.1), (0.19, 160, 0.12), (0.17, 200, 0.13), (0.17, 240, 0.12), (0.2, 275, 0.085)] if not tight else [(0.18, 120, 0.12), (0.16, 160, 0.15), (0.14, 200, 0.16), (0.14, 245, 0.15), (0.18, 285, 0.1)])]
        T["tail"] = [[0.10, 0, -0.275, 0.058, 0.05], [0.185, 0, -0.245, 0.044, 0.038], [0.235, 0, -0.18, 0.032, 0.028], [0.235, 0, -0.115, 0.018, 0.018]] if not tight else \
                    [[0.13, 0, -0.25, 0.062, 0.052], [0.215, 0, -0.205, 0.045, 0.038], [0.25, 0, -0.135, 0.03, 0.026], [0.235, 0, -0.075, 0.016, 0.016]]
        if not tight:   # tucked inside the body
            q = [along(T["trunk"], i) for i in (2, 3.5, 4.8, 6.2)] + [along(T["head"], i) for i in (1, 2.5, 4)]
            T["fold"] = [[p[0], 0.02, p[2], 0.02, 0.02] for p in q]
            for i, k in enumerate((5.3, 4.6, 3.85, 3.1)): p = along(T["trunk"], k); T[f"somite-{i + 1}"] = [[p[0], 0.02, p[2], 0.015, 0.015], [p[0] + 0.01, 0.045, p[2], 0.015, 0.015]]
            T["arm"] = [[-0.12, 0.05, 0.075, 0.05, 0.04], [-0.105, 0.085, 0.068, 0.05, 0.036], [-0.085, 0.11, 0.058, 0.046, 0.03], [-0.065, 0.128, 0.048, 0.04, 0.024]]
            T["leg"] = [[0.03, 0.04, -0.235, 0.045, 0.03], [0.04, 0.056, -0.23, 0.045, 0.03], [0.05, 0.066, -0.226, 0.042, 0.026], [0.056, 0.072, -0.222, 0.038, 0.022]]
            T["cord"] = [[-0.06, 0, -0.08, 0.04, 0.035], [0.18, 0, -0.05, 0.044, 0.042], [0.30, 0, -0.04, 0.042, 0.04], [0.42, 0, -0.02, 0.04, 0.038]]
        else:   # paddles: a flat, rounded end, no wrist, no rays
            T["arm"] = [[-0.12, 0.08, 0.06, 0.055, 0.045], [-0.07, 0.135, 0.03, 0.056, 0.038], [0.0, 0.165, -0.005, 0.066, 0.03], [0.055, 0.175, -0.03, 0.07, 0.024]]
            T["leg"] = [[0.05, 0.055, -0.225, 0.055, 0.04], [0.085, 0.095, -0.205, 0.056, 0.034], [0.125, 0.12, -0.185, 0.058, 0.028], [0.16, 0.13, -0.17, 0.056, 0.024]]
            T["cord"] = [[0.08, 0, -0.12, 0.055, 0.05], [0.2, 0, -0.10, 0.045, 0.042], [0.32, 0, -0.07, 0.042, 0.04], [0.44, 0, -0.03, 0.04, 0.038]]
        return T
    # ---- from day 56: a small baby, sitting curled; EDIT: g = 0 (day 56) → 1 (term) moves the proportions
    h = HEAD[d]; g = {56: 0, 84: 0.3, 140: 0.55, 196: 0.8, 266: 1}[d]; m = lambda a, b: a + (b - a) * g
    top = 0.5; neck = top - h; hw = h * m(0.40, 0.385); hd = h * m(0.455, 0.475); hc = neck + h / 2; fx = m(0.075, 0.06)
    T["head"] = ball(fx, 0, hc, h, hd, hw, 8)
    tw, td = m(0.135, 0.165), m(0.13, 0.15); zs = [-0.42 + (neck + 0.05 + 0.42) * i / 8 for i in range(9)]
    prof = [0.66, 0.9, 1.04, 1.1, 1.08, 1.02, 1.0, 0.94, 0.78]; back = [0.02, -0.02, -0.045, -0.055, -0.055, -0.045, -0.03, -0.01, 0.015]
    T["trunk"] = [[back[i], 0, zs[i], td * prof[i], tw * prof[i]] for i in range(9)]
    T["face"] = [[fx + hd * 0.10, 0, hc - h * 0.20, hd * 0.62, hw * 0.74], [fx + hd * 0.47, 0, hc - h * 0.31, hd * 0.31, hw * 0.44]]   # cheeks + chin, sunk into the head
    T["nose"] = [[fx + hd * 0.95, 0, hc - h * 0.02, h * 0.026, h * 0.03], [fx + hd * 0.995, 0, hc - h * 0.125, h * 0.034, h * 0.042]]   # one small nose running down from the brow
    T["ear"] = [[fx - hd * 0.12, hw * 0.93, hc - h * m(0.24, 0.17), h * 0.05, h * 0.03], [fx - hd * 0.08, hw * 1.0, hc - h * m(0.13, 0.05), h * 0.07, h * 0.036]]
    T["eye"] = [[fx + hd * 0.90, hw * 0.33, hc - h * 0.06, h * 0.03, h * 0.024], [fx + hd * 0.825, hw * 0.53, hc - h * 0.065, h * 0.034, h * 0.026]]   # closed lids, nearly flush
    T["heart"] = [[0.0, 0, neck - 0.2, 0.05, 0.05], [0.02, 0, neck - 0.22, 0.05, 0.05]]; T["belly"] = [[0, 0, -0.05 - 0.05 * i, 0.06, 0.06] for i in range(5)]; T["tail"] = [[0.02, 0, -0.38 + 0.01 * i, 0.02, 0.02] for i in range(4)]
    if d != 56: T["heart"] = T["tail"] = T["belly"] = None
    s, r = neck - 0.055, m(0.036, 0.056)   # shoulder height, upper-arm thickness
    S, E, W = [0.0, tw * 0.86, s], [m(0.085, 0.075), tw + 0.055, s - m(0.15, 0.2)], [m(0.24, 0.25), tw * 0.72, s - m(0.07, 0.09)]
    T["arm"] = limb(S, E, W, r, (1.1, 1.0, 0.95, 0.92, 0.86, 0.68))
    T["palm"], F = hand(W, [0.8, -0.28, 0.5], [-0.42, 0.1, 0.8], m(0.038, 0.04), m(0.05, 0.052))
    for i, q in F.items(): T["finger-" + i] = q
    r = m(0.048, 0.082); H, K, A = [0.03, 0.075, -0.36], [m(0.25, 0.27), 0.135, m(-0.245, -0.2)], [m(0.215, 0.2), 0.075, m(-0.44, -0.46)]
    T["leg"] = limb(H, K, A, r, (1.22, 1.1, 0.95, 0.88, 0.8, 0.58))
    fl = m(0.1, 0.13); T["foot"] = [[A[0] - 0.012, A[1], A[2] - 0.018, r * 0.5, r * 0.5], [A[0] + fl * 0.72, A[1] + 0.012, A[2] - 0.035, r * 0.36, r * 0.58]]
    for i, o in enumerate([-0.42, -0.18, 0.05, 0.27, 0.46]):
        q = [A[0] + fl * 0.74 - i * 0.004, A[1] + 0.014 + o * r * 0.92, A[2] - 0.037]; T[f"toe-{i + 1}"] = [[*q, r * 0.2, r * 0.17], [q[0] + fl * (0.36 - 0.03 * i), q[1] + o * r * 0.12, q[2] - 0.003, r * 0.18, r * 0.15]]   # starts inside the foot
    c = m(0.021, 0.014); z = m(-0.2, -0.17); T["cord"] = [[td * 0.6, 0, z, c * 1.2, c * 1.2], [td + 0.10, 0, z - 0.02, c, c], [td + 0.22, 0, z - 0.02, c, c], [td + 0.34, 0, z - 0.11, c, c]]
    return T


MIRROR = {"fold", "arm", "leg", "palm", "foot", "ear", "eye"} | {f"finger-{i}" for i in range(1, 6)} | {f"toe-{i}" for i in range(1, 6)} | {f"somite-{i}" for i in range(1, 5)}
LAYER = {**{k: "limbs" for k in ("arm", "leg", "palm", "foot")}, **{f"{a}-{i}": "limbs" for a in ("finger", "toe") for i in range(1, 6)}, "cord": "cord", "fold": "folds", **{f"somite-{i}": "somites" for i in range(1, 5)}}
ANCHOR = {"tail": 0.45, "arm": 0.6, "leg": 0.6, "cord": 0.7, "head": 0.6, "fold": 0.45}
ACROSS = {"ear": "x", "eye": "x", **{f"somite-{i}": "x" for i in range(1, 5)}}


def build():
    P = {d: pose(d) for d in DAYS}
    for d in DAYS:   # the early heads are written with 5 points: give every key the same 7
        if len(P[d]["head"]) == 5: P[d]["head"] = [along(P[d]["head"], i * 4 / 6) for i in range(7)]
    ids = ["trunk", "head", "face", "nose", "ear", "eye", "heart", "belly", "tail", "fold", *[f"somite-{i}" for i in range(1, 5)], "arm", "palm", *[f"finger-{i}" for i in range(1, 6)], "leg", "foot", *[f"toe-{i}" for i in range(1, 6)], "cord"]
    for d in DAYS:   # norm(): measure the size tubes, scale to 1, centre the body on the origin
        one = {"units": {"mm_per_unit": 1}, "days": [{"day": d, "size_mm": 1}]}
        part = {"tubes": [{"id": i, "layer": "x", "size": True, "keys": {str(d): P[d][i]}} for i in ("trunk", "head")]}
        k = 1 / form.extent(one, part, d); pts = [q for t in form.tubes(one, part, d) for q in form.skin(t)]
        cz = (max(q[2] for q in pts) + min(q[2] for q in pts)) / 2; cx = (max(q[0] for q in pts) + min(q[0] for q in pts)) / 2
        for i, T in P[d].items():
            if T: P[d][i] = [[round(v, 4) for v in ((x - cx) * k, y * k, (z - cz) * k, a * k, b * k)] for x, y, z, a, b in T]
    for i in ids:   # parts that first show on day 56 wait inside the day-35 body, so nothing floats while they grow
        if P[35].get(i) is None and P[56].get(i):
            near = P[35]["arm"][-1] if i == "palm" or i.startswith("finger") else P[35]["leg"][-1] if i == "foot" or i.startswith("toe") else P[35]["head"][4]
            P[35][i] = [[round(near[0] - 0.02 + 0.012 * j, 4), near[1], round(near[2] - 0.008 * j, 4), 0.012, 0.012] for j in range(len(P[56][i]))]
    for d in (21, 28, 35):   # the buds are written with 4 points: give every key the same 6
        for i in ("arm", "leg"): P[d][i] = [[round(v, 4) for v in along(P[d][i], j * 3 / 5)] for j in range(6)]
    tubes = []
    for i in ids:
        keys, last = {}, "none"
        for d in DAYS:
            v = P[d].get(i)
            if v != last: keys[str(d)] = v
            last = v
        t = {"id": i, "layer": LAYER.get(i, "body")}
        if i in MIRROR: t["mirror"] = True
        if i in ACROSS: t["across"] = ACROSS[i]
        if i in ANCHOR: t["anchor"] = ANCHOR[i]
        if i in ("trunk", "head"): t["size"] = True
        if i in ("trunk", "head", "face", "heart", "belly", "leg", "arm"): t["fine"] = True
        tubes.append({**t, "keys": keys})
    return tubes


def scene():
    k = lambda d, stage, mm, cite, mark, turn, fit, **x: {"day": d, "stage": stage, **x, "size_mm": mm, "cite": cite, "mark": mark, "fit_mm": round(mm * fit, 2), "params": {"turn": turn}}
    return {
        "spec": 1, "id": "sc-E06.00.01", "version": 1, "book": "E",
        "cards": ["E06.00.01", "E08.01.03"],
        "title": "From flat disc to baby",
        "summary": "The outer body from day 21 to birth: a flat disc curls up, buds become arms and legs, a face appears, and the head's share of the body shrinks.",
        "units": {"mm_per_unit": 1},
        "orient": {"up": "Head end", "down": "Tail end"},
        "days": [
            k(21, "CS09", 2.5, "E06.02 Tbl 6.2, E06.06 Tbl 6.4 · R06 CS9, R08 CS9", "✔✔", -90, 1.4),
            k(28, "CS12", 5.0, "E06.06 Tbl 6.4 · R06 CS12, R08 CS12–13", "✔✔", 8, 1.5, blend=True),
            k(35, "CS15", 8.5, "E06.05, E06.06 Tbl 6.4 · R06 CS15", "✔✔", 12, 1.5),
            k(56, "CS23", 29, "E06.05 Tbl 6.3, E06.06 Tbl 6.4, E08.01 · R08 CS23, R02", "✔✔", 34, 1.45, blend=True),
            k(84, None, 80, "E08.01 Tbl 8.1 · R05li, R05gr", "✔✔", 34, 1.45, week=12, blend=True),
            k(140, None, 190, "E08.01 Tbl 8.1", "✔", 34, 1.45, week=20, blend=True),
            k(196, None, 270, "E08.01 Tbl 8.1", "✔", 34, 1.45, week=28, blend=True),
            k(266, None, 360, "E08.01, E08.10 · R05ap (date only)", "✔", 34, 1.45, week=38, clock="LMP", blend=True),
        ],
        "start_day": 28,
        "layers": [
            {"id": "body", "token": "ctx", "label": "Body"},
            {"id": "limbs", "token": "ctx", "label": "Arms + legs"},
            {"id": "cord", "token": "ctx", "label": "Stalk / cord"},
            {"id": "folds", "token": "ctx", "label": "Neural folds (day 21)"},
            {"id": "somites", "token": "ctx", "label": "Somites (day 21)"},
        ],
        "parts": [{"kind": "form", "tubes": build()}],
        "labels": [
            {"layer": "folds", "at": "fold", "text": "Raised neural folds", "days": [21, 23], "priority": 1},
            {"layer": "somites", "at": "somite-2", "text": "Somites", "days": [21, 22], "priority": 1},
            {"layer": "body", "at": "head", "text": "Head end", "days": [21, 27.9], "priority": 1},
            {"layer": "limbs", "at": "arm", "text": "Arm bud", "days": [28, 34.9], "priority": 1},
            {"layer": "limbs", "at": "arm", "text": "Paddle-shaped arm bud", "days": [35, 38], "priority": 1},
            {"layer": "limbs", "at": "leg", "text": "Leg bud", "days": [28, 38], "priority": 1},
            {"layer": "body", "at": "tail", "text": "Tail", "days": [28, 40], "priority": 1},
            {"layer": "body", "at": "heart", "text": "Heart bulge", "days": [28, 38], "priority": 2},
            {"layer": "body", "at": "head", "text": "Head: ½ crown–rump", "days": [56, 56], "priority": 1},
            {"layer": "body", "at": "head", "text": "Head: ¼ height", "days": [266, 266], "priority": 1},
            {"layer": "limbs", "at": "finger-3", "text": "Free fingers", "days": [54, 84], "priority": 1},
            {"layer": "limbs", "at": "toe-1", "text": "Free toes", "days": [54, 84], "priority": 1},
            {"layer": "limbs", "at": "arm", "text": "Elbow", "days": [54, 266], "priority": 2},
            {"layer": "limbs", "at": "leg", "text": "Knee", "days": [54, 266], "priority": 2},
            {"layer": "cord", "at": "cord", "text": "Connecting stalk", "days": [28, 34.9], "priority": 3},
            {"layer": "cord", "at": "cord", "text": "Umbilical cord", "days": [35, 266], "priority": 3},
        ],
        "facts": [
            {"text": "Around day 21 the embryo is still a flat disc. The neural plate's edges rise into folds beside a groove, and the first somites form next to it.", "cite": "E06.02 Tbl 6.2, E06.06 Tbl 6.4 · R06 CS9", "mark": "✔✔"},
            {"text": "By day 28 the body has curled up and the arm buds show; the leg buds follow.", "cite": "E06.06 Tbl 6.4 · R06 CS12, CS13", "mark": "✔✔"},
            {"text": "At about day 35 the arm buds are paddle-shaped. Hands with finger rays come later.", "cite": "E06.05, E06.06 Tbl 6.4 · R06 CS15", "mark": "✔✔"},
            {"text": "At the end of week 8 the embryo is about 28–30 mm long, crown to rump.", "cite": "E06.05 Tbl 6.3 · R08 CS23", "mark": "✔✔"},
            {"text": "By then fingers and toes are free, elbows and knees bend, the tail is gone and the face looks more human.", "cite": "E06.05, E06.06 Tbl 6.4", "mark": "✔"},
            {"text": "At the start of month 3 the head makes up about half of the crown–rump length.", "cite": "E08.01", "mark": "✔"},
            {"text": "By week 12 the gut loops that lay in the cord are back in the belly.", "cite": "E08.01 · R05gr", "mark": "✔✔"},
            {"text": "At the start of month 5 the head is about a third of the standing height, and at birth about a quarter.", "cite": "E08.01", "mark": "✔"},
            {"text": "Most of the fat under the skin is laid down in the last two months before birth.", "cite": "E08.01", "mark": "✔"},
            {"text": "Birth comes about 38 weeks after fertilization, which is 40 weeks from the last period.", "cite": "E08.01, E08.10 · R05ap", "mark": "✔✔"},
            {"text": "The baby is then about 36 cm crown to rump and about 50 cm in standing height.", "cite": "E08.01", "mark": "✔"},
        ],
        "camera": {"azimuth_deg": 90, "elevation_deg": 8, "fit_mm": 7.5, "phone": {"zoom": 1.0, "shift": 0.04}},
        "views": [{"id": "side", "label": "From the side", "azimuth_deg": 90, "elevation_deg": 0},
                  {"id": "front", "label": "From the front", "azimuth_deg": 20, "elevation_deg": 6}],
        "cut": {"axis": "y", "at": 0.0, "on": False},
        "disclaimers": [
            "seen from the back or the side, whichever shows more at that age",
            "each age fills the screen: read the scale bar for its real size",
            "body shape simplified; colours illustrative",
            "CRL = crown–rump length: top of the head to the bottom",
            "between the marked days the shape is a blend, not a real stage",
            "germ layers, organs and the throat (pharyngeal) arches not shown; amnion, yolk sac and placenta left out",
            "head share: half of crown–rump length in week 8, but a third and a quarter of standing height later",
            "the cord is cut short; legs drawn folded, as they lie in the womb",
            "fine hair, skin creases and nails not drawn",
        ],
        "stills": DAYS,
        "debug": False,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for f in ("--dry-run", "--preview", "--debug"): ap.add_argument(f, action="store_true")
    a = ap.parse_args(); S = scene()
    for t in S["parts"][0]["tubes"]:
        if a.debug or a.dry_run or a.preview: print(t["id"], {d: (len(P) if P else None) for d, P in t["keys"].items()})
    if a.dry_run or a.preview: return 0
    txt = json.dumps(S, ensure_ascii=False, indent=1)
    txt = re.sub(r"\[\s*((?:-?[\d.]+(?:e-\d+)?,?\s*)+)\]", lambda m: "[" + re.sub(r"\s+", "", m.group(1)) + "]", txt)
    txt = re.sub(r"\[\s*((?:\[[^\[\]]*\],?\s*)+)\]", lambda m: "[" + re.sub(r"\s+", "", m.group(1)) + "]" if '"' not in m.group(1) else m.group(0), txt)
    OUT.write_text(txt + "\n", encoding="utf-8", newline="\n"); print("wrote", OUT.relative_to(ROOT), len(txt) // 1024, "kB"); return 0


if __name__ == "__main__":
    sys.exit(main())
