"""M1b host v8 — knotted tassel fringe, pure Python (no bpy), so `m1b.py selftest` can check it without Blender.
Owner doc: studio-docs/build/studio-playbook.md §5b · draft: Project claude/drafts/host-look-pass-v8-draft.md knob 3 (fringe).
Spec: host.json → quality.shawl.tassel (RULES I6). blender_host.py turns the strands into one curve object + one knot mesh.
Each hem point gets one tassel: n twisted strands bundled under a knot, then drooping with gravity + noise, uneven lengths,
splayed tips. Strands never go below the floor: past it they lie on the floor and slide outward (the shawl pools there)."""
import math, random

DEFAULT = {"on": True, "every": 1, "strands": [8, 12], "len": [0.11, 0.16], "len_jitter": 0.18, "r": 0.0011,
           "bundle_r": 0.0042, "splay": 2.6, "twist_turns": [1.2, 2.0], "droop": 0.35, "noise": 0.006, "knot_r": 0.0062,
           "knot_drop": 0.010, "points": 10, "budget": 3000}


def _sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def _add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def _mul(a, k): return (a[0] * k, a[1] * k, a[2] * k)
def _dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def _cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _norm(a):
    L = math.sqrt(_dot(a, a)) or 1.0
    return (a[0] / L, a[1] / L, a[2] / L)


def settings(q):
    s = dict(DEFAULT); s.update(q or {}); return s


def tassels(hem, above, floor_z, q, seed):
    """hem[i], above[i] = hem vertex and the vertex one row up (to get the cloth's downward direction).
    Returns (strands, knots): strands = list of point lists [(x, y, z), …]; knots = list of (centre, radius)."""
    s = settings(q); rng = random.Random(seed)
    strands, knots = [], []
    every = max(1, int(s["every"]))
    for i in range(0, len(hem), every):
        b, up = hem[i], above[i]
        dc = _norm(_sub(b, up))                                      # down the cloth
        d = _norm(_add(_mul(dc, s["droop"]), (0.0, 0.0, -1.0)))      # gravity wins
        rad = _norm((b[0], b[1], 0.0))
        e1 = _norm(_sub(rad, _mul(d, _dot(rad, d)))); e2 = _cross(d, e1)
        knot = _add(b, _mul(d, s["knot_drop"]))
        knots.append((knot, s["knot_r"]))
        L0 = rng.uniform(*s["len"])
        n = rng.randint(int(s["strands"][0]), int(s["strands"][1]))
        turns = rng.uniform(*s["twist_turns"])
        for k in range(n):
            a0 = 2 * math.pi * k / n + rng.uniform(-0.3, 0.3)
            L = L0 * (1 + rng.uniform(-s["len_jitter"], s["len_jitter"]))
            nz = (rng.uniform(-1, 1), rng.uniform(-1, 1))
            pts = []
            P = int(s["points"])
            for j in range(P):
                t = j / (P - 1)
                w = a0 + 2 * math.pi * turns * t
                r = s["bundle_r"] * (1 + (s["splay"] - 1) * t ** 2)   # bundled under the knot, splayed at the tip
                off = _add(_mul(e1, math.cos(w) * r + nz[0] * s["noise"] * t * t), _mul(e2, math.sin(w) * r + nz[1] * s["noise"] * t * t))
                p = _add(_add(knot, _mul(d, L * t)), off)
                if p[2] < floor_z + s["r"]:                          # lie on the floor, slide outward
                    over = (floor_z + s["r"]) - p[2]
                    p = (p[0] + rad[0] * over, p[1] + rad[1] * over, floor_z + s["r"])
                pts.append(p)
            strands.append(pts)
    return strands, knots


def estimate(n_hem, q):
    s = settings(q); per = (s["strands"][0] + s["strands"][1]) / 2
    return int(math.ceil(n_hem / max(1, int(s["every"]))) * per)


if __name__ == "__main__":  # tiny demo: a ring of hem points
    hem = [(0.4 * math.cos(a), 0.4 * math.sin(a), -0.45) for a in [i * 2 * math.pi / 129 for i in range(129)]]
    above = [(x * 0.98, y * 0.98, z + 0.02) for x, y, z in hem]
    st, kn = tassels(hem, above, -0.5, {}, 1)
    print(len(kn), "tassels", len(st), "strands", "min z", round(min(p[2] for s_ in st for p in s_), 4))
