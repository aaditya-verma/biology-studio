"""Biology Studio — the curved loft path (V5d), Python side. Owner doc: docs/scene-spec.md §6 `loft` › curved path.
Mirror of pathAt() / curvedShapes() in src/js/14-scene3d.mjs: same names, same formulas, same table size — change both together.
Shared by tools/scene-check/check.py (checks) and tools/scenes/sc_E06_03_01.py (authoring + preview).

Body frame: s = place along the midline (units, + cranial, 0 = mid-back), h = height off the path (+ dorsal, − ventral).
A bend turns the path by `deg` between `from` and `to` (+ = the ends curl under, toward ventral). World frame: [x, z] in the midline plane.
"""
import math

NSTEP = 240   # EDIT with PATH_N in 14-scene3d.mjs


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def num(p, v):
    return p[v] if isinstance(v, str) else v


def path_at(path, p):
    """→ frame(s) = (x, z, phi) for eased params p (needs s_tail < 0 < s_head, off_x, off_z and every param the bends name)."""
    B = [(math.radians(p[b["deg"]]), num(p, b["from"]), num(p, b["to"])) for b in path["bends"]]

    def phi(s):
        return -sum(d * (smooth((s - f) / (t - f)) - smooth((0 - f) / (t - f))) for d, f, t in B)
    a, b = p["s_tail"], p["s_head"]
    sides = []
    for end in (a, b):
        ds, x, z, T = end / NSTEP, 0.0, 0.0, [(0.0, 0.0)]
        for i in range(NSTEP):
            f = phi((i + 0.5) * ds)
            x += math.cos(f) * ds
            z += math.sin(f) * ds
            T.append((x, z))
        sides.append((ds, T))
    ox, oz = p.get("off_x", 0), p.get("off_z", 0)

    def frame(s):
        ds, T = sides[0] if s < 0 else sides[1]
        k = s / ds
        i = min(NSTEP - 1, int(k))
        u = k - i   # past the end: straight on
        q, r = T[i], T[i + 1]
        return q[0] + (r[0] - q[0]) * u + ox, q[1] + (r[1] - q[1]) * u + oz, phi(max(a, min(b, s)))
    return frame


def to_world(frame, s, h):
    x, z, f = frame(s)
    return x - h * math.sin(f), z + h * math.cos(f)


def to_local(F, x, z):
    dx, dz, c, s = x - F[0], z - F[1], math.cos(F[2]), math.sin(F[2])
    return dx * c + dz * s, -dx * s + dz * c


def from_local(F, a, b):
    c, s = math.cos(F[2]), math.sin(F[2])
    return F[0] + a * c - b * s, F[1] + a * s + b * c


def offset(C):
    """A band's centre line [(x, z, half-thickness)] → its closed outline (left side there, right side back)."""
    n, L, R = len(C), [], []
    for i, (x, z, t) in enumerate(C):
        a, b = C[max(0, i - 1)], C[min(n - 1, i + 1)]
        dx, dz = b[0] - a[0], b[1] - a[1]
        d = math.hypot(dx, dz) or 1
        L.append((x - dz / d * t, z + dx / d * t))
        R.append((x + dz / d * t, z - dx / d * t))
    return L + R[::-1]


def key_params(S, day):
    """Eased params at a day + the two keys and the share between them (keyState() without fit)."""
    K = S["days"]
    d = max(K[0]["day"], min(K[-1]["day"], day))
    i = 0
    while i < len(K) - 2 and d > K[i + 1]["day"]:
        i += 1
    a, b = K[i], K[min(i + 1, len(K) - 1)]
    span = b["day"] - a["day"]
    u = smooth((d - a["day"]) / span) if span > 0 else 0
    pa = {}
    for j in range(i + 1):
        pa.update(K[j].get("params") or {})
    pb = {**pa, **(b.get("params") or {})}
    return a, b, u, pa, pb, {k: lerp(pa.get(k, v), v, u) for k, v in pb.items()}


def js_day(x):
    return str(int(x)) if float(x) == int(x) else repr(float(x))


def shape_at(S, path, ol, day, st=None):
    """One outline at a day → closed world polygon [(x, z)] or None (absent)."""
    a, b, u, pa, pb, p = st or key_params(S, day)
    if ol.get("days") and not (ol["days"][0] - 1e-9 <= day <= ol["days"][1] + 1e-9):
        return None

    def raw(d):
        v = None
        for k in S["days"]:
            if k["day"] > d + 1e-9:
                break
            if js_day(k["day"]) in ol["keys"]:
                v = ol["keys"][js_day(k["day"])]
        return v
    A, B = raw(a["day"]), raw(b["day"])
    if not (A or B):
        return None
    P, k = (A or B), 1.0
    if A and B:
        pass
    else:
        k = 1 - u if A else u
        if k < 0.02:
            return None
        A = B = P
    F = path_at(path, p)
    band = bool(ol.get("band"))
    if ol.get("space"):
        fa, fb = path_at(path, pa), path_at(path, pb)
        W = ol.get("ride") or {}
        ends = [(W[e], [f(s[0 if e == "tail" else 1]) for f, s in ((fa, (pa["s_tail"], pa["s_head"])), (fb, (pb["s_tail"], pb["s_head"])), (F, (p["s_tail"], p["s_head"])))])
                for e in ("tail", "head") if e in W]
        pts = []
        for i, (q, r) in enumerate(zip(A, B)):
            x, z = lerp(q[0], r[0], u), lerp(q[1], r[1], u)
            dx = dz = 0.0
            for w, (Fa, Fb, Fn) in ends:
                if w[i] <= 0:
                    continue
                if W.get("turn") is False:   # it goes along with the end but does not turn with it
                    dx += w[i] * (Fn[0] - lerp(Fa[0], Fb[0], u))
                    dz += w[i] * (Fn[1] - lerp(Fa[1], Fb[1], u))
                    continue
                la, lb = to_local(Fa, q[0], q[1]), to_local(Fb, r[0], r[1])
                X, Z = from_local(Fn, lerp(la[0], lb[0], u), lerp(la[1], lb[1], u))
                dx += w[i] * (X - x)
                dz += w[i] * (Z - z)
            pts.append((x + dx, z + dz) + ((lerp(q[2], r[2], u),) if band else ()))
    else:
        pts = [to_world(F, lerp(q[0], r[0], u), lerp(q[1], r[1], u)) + ((lerp(q[2], r[2], u),) if band else ()) for q, r in zip(A, B)]
    if band:
        pts = offset(pts)
    if k < 1:
        cx, cz = sum(q[0] for q in pts) / len(pts), sum(q[1] for q in pts) / len(pts)
        pts = [(cx + k * (q[0] - cx), cz + k * (q[1] - cz)) for q in pts]
    return pts


def shapes_at(S, part, day):
    """[(outline, polygon)] for every outline present at the day."""
    st = key_params(S, day)
    out = []
    for ol in part["outlines"]:
        P = shape_at(S, part["path"], ol, day, st)
        if P:
            out.append((ol, P))
    return out
