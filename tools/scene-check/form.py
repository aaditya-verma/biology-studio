"""Biology Studio — the `form` part's maths for the checker (V5e, docs/scene-spec.md §6 `form`).

MIRROR of formTubes() + tubeRings() in src/js/14-scene3d.mjs: same names, same formulas, same constants; change both together
(form-fixture.json is read by this file's self-test and by the app's own test, 91-tests.js, so a drift fails both).
Points are [front, left, up, a, b] in body lengths (1 = the day's stamp size). EDIT: SUB, SEG, CAP with the engine's FORM_*.
Use:  python tools/scene-check/form.py --selftest | --write-fixture | --dry-run (= selftest)   ·   imported by check.py
"""
import json, math, sys
from pathlib import Path

SUB, SEG, CAP = 4, 20, [0.08, 0.35, 0.65, 0.88]
FINE = {"sub": 8, "seg": 32, "cap": [0.08, 0.24, 0.4, 0.55, 0.69, 0.81, 0.9, 0.97]}   # `fine: true` tubes (= FORM_FINE)
FIX = Path(__file__).resolve().parent / "form-fixture.json"
REF = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}


def smooth(t):
    t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)


def js_day(x):
    return str(int(x)) if float(x).is_integer() else repr(float(x))


def tubes(S, part, day):
    """→ [{id, layer, mirror, across, size, pts (units)}] at a day."""
    K = S["days"]; d = max(K[0]["day"], min(K[-1]["day"], day)); i = 0
    while i < len(K) - 2 and d > K[i + 1]["day"]: i += 1
    a, b = K[i], K[min(i + 1, len(K) - 1)]; span = b["day"] - a["day"]; u = smooth((d - a["day"]) / span) if span > 0 else 0.0
    k0 = (a["size_mm"] + (b["size_mm"] - a["size_mm"]) * u) / S["units"]["mm_per_unit"]; out = []
    def raw(tb, x):
        v = None
        for k in K:
            if k["day"] > x + 1e-9: break
            if js_day(k["day"]) in tb["keys"]: v = tb["keys"][js_day(k["day"])]
        return v
    for tb in part["tubes"]:
        A, B, k = raw(tb, a["day"]), raw(tb, b["day"]), 1.0
        if not A and not B: continue
        if not A or not B:
            k = 1 - u if A else u
            if k < 0.02: continue
            A = B = A or B
        P = [[p + (q - p) * u for p, q in zip(x, y)] for x, y in zip(A, B)]
        if k < 1:
            c = [sum(q[j] for q in P) / len(P) for j in range(3)]
            P = [[*(c[j] + k * (q[j] - c[j]) for j in range(3)), q[3] * k, q[4] * k] for q in P]
        out.append({"id": tb["id"], "layer": tb["layer"], "mirror": bool(tb.get("mirror")), "across": tb.get("across", "y"), "size": bool(tb.get("size")), "fine": bool(tb.get("fine")), "pts": [[v * k0 for v in q] for q in P]})
    return out


def rings(P, across="y", fine=False):
    SUB_, CAP_ = (FINE["sub"], FINE["cap"]) if fine else (SUB, CAP)
    unit = lambda v: [x / (math.hypot(*v) or 1) for x in v]
    cross = lambda a, b: [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
    n = len(P); at = lambda i: P[max(0, min(n - 1, i))]; C = []
    for i in range(n - 1):
        for j in range(SUB_):
            t = j / SUB_; p0, p1, p2, p3 = at(i - 1), at(i), at(i + 1), at(i + 2)
            v = [0.5 * (2 * p1[d] + (p2[d] - p0[d]) * t + (2 * p0[d] - 5 * p1[d] + 4 * p2[d] - p3[d]) * t * t + (3 * p1[d] - p0[d] - 3 * p2[d] + p3[d]) * t ** 3) for d in range(5)]
            C.append([v[d] if d < 3 else max(v[d], min(p1[d], p2[d]) * 0.8) for d in range(5)])
    C.append(list(P[-1])); ref = REF[across]; R = []
    for i, q in enumerate(C):
        f, g = C[min(len(C) - 1, i + 1)], C[max(0, i - 1)]
        T = unit([f[d] - g[d] for d in range(3)]); d = sum(r * x for r, x in zip(ref, T))
        w = unit([r - d * x for r, x in zip(ref, T)]); R.append({"c": q[:3], "T": T, "w": w, "n": cross(w, T), "a": q[3], "b": q[4], "bad": abs(d) > 0.985})
    cap = lambda r, sg: [{**r, "c": [c + sg * t * min(r["a"], r["b"]) * math.sqrt(1 - k * k) for c, t in zip(r["c"], r["T"])], "a": r["a"] * k, "b": r["b"] * k} for k in CAP_]
    return cap(R[0], -1) + R + cap(R[-1], 1)[::-1]


def skin(tb, m=SEG):
    """Every skin point of a tube (both sides when mirrored)."""
    out = []
    for r in rings(tb["pts"], tb["across"], tb["fine"]):
        for j in range(m):
            f = j / m * 2 * math.pi; q = [r["c"][d] + r["n"][d] * math.cos(f) * r["a"] + r["w"][d] * math.sin(f) * r["b"] for d in range(3)]
            out.append(q)
            if tb["mirror"]: out.append([q[0], -q[1], q[2]])
    return out


def extent(S, part, day):
    """Longest line (units) through the `size: true` tubes, seen from the side (front–up plane): the crown–rump or greatest length."""
    P = {(round(q[0], 5), round(q[2], 5)) for tb in tubes(S, part, day) if tb["size"] for q in skin(tb, 12)}
    P = list(P); best = 0.0
    for k in range(180):   # width along each direction = the longest projection
        c, s = math.cos(math.radians(k)), math.sin(math.radians(k)); v = [x * c + z * s for x, z in P]
        best = max(best, max(v) - min(v)) if v else 0.0
    return best


FIXTURE_SCENE = {"units": {"mm_per_unit": 2}, "camera": {"fit_mm": 9}, "days": [{"day": 20, "size_mm": 2}, {"day": 30, "size_mm": 6}], "parts": [{"kind": "form", "tubes": [
    {"id": "body", "layer": "x", "size": True, "fine": True, "keys": {"20": [[0, 0, -0.4, 0.05, 0.2], [0.1, 0, 0, 0.06, 0.25], [0, 0, 0.4, 0.05, 0.2]], "30": [[0.2, 0, -0.3, 0.1, 0.1], [-0.1, 0, 0, 0.2, 0.18], [0.2, 0, 0.3, 0.15, 0.15]]}},
    {"id": "bud", "layer": "x", "mirror": True, "across": "z", "keys": {"20": None, "30": [[0, 0.15, 0.1, 0.03, 0.06], [0.05, 0.25, 0.1, 0.02, 0.07]]}}]}]}


def numbers(day):
    S = FIXTURE_SCENE; out = []
    for tb in tubes(S, S["parts"][0], day):
        R = rings(tb["pts"], tb["across"], tb["fine"])
        for i in (0, 5, len(R) - 1): out.append([round(v, 5) for v in (*R[i]["c"], *R[i]["n"], *R[i]["w"], R[i]["a"], R[i]["b"])])
    return out


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    now = {"scene": FIXTURE_SCENE, "want": {str(d): numbers(d) for d in (20, 24, 30)}}
    if "--write-fixture" in sys.argv: FIX.write_text(json.dumps(now) + "\n", encoding="utf-8"); print("wrote", FIX.name); sys.exit(0)
    old = json.loads(FIX.read_text(encoding="utf-8")) if FIX.exists() else {}
    ok = old == json.loads(json.dumps(now)); print("form selftest", "PASS" if ok else "FAIL (the maths moved: change the engine too, then --write-fixture)"); sys.exit(0 if ok else 1)
