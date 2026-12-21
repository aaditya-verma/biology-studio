# disc.py - the S1E01 embryo geometry as a function of the day (R1a): germ layers packed from real cells, the streak as a
# groove, the node as a low mound with a pit, the marked cell + the earlier cells (stubs N3, N4), the notochord stages and the
# amnion / yolk-sac walls. Pure numpy (no bpy), so it can be tested without Blender (its bundled python.exe has numpy): python.exe tools/look-dev/disc.py --selftest
# Owner doc: tools/look-dev/README.md. Blender axes: +x embryo's right, +y cranial, +z dorsal; 1 unit = 0.1 mm (scene spec §2 says
# +x cranial, +y left: to_bl() converts).
import math

import numpy as np

# EDIT: geometry (units). Layer thickness + cell size are exaggerated ("Not to scale").
T_EPI, T_MESO, T_LOW = 0.32, 0.34, 0.19
CURVE_X, CURVE_Y = 0.12, 0.035          # dorsal-convex disc
PITCH = 0.15                            # cell spacing
DOME_H = 0.035                          # apical dome of each dorsal cell
GROOVE_DEPTH, GROOVE_SIGMA, RIDGE = 0.17, 0.075, 0.055
NODE_R, NODE_H, NODE_PIT = 0.17, 0.10, 0.11
STREAK_START = 0.04                     # caudal end of the streak, share of the length (scene file: streak.start_frac)
NOTO_R, NOTO_CELLS, PRECHORDAL_AT = 0.155, 7, 0.86
AMNION_H, YOLK_D = 0.62, 0.80           # membrane height / depth as a share of the disc half-width
ENTRY = -0.55                           # where the first cells go in: share of the half-length, along the streak (E05.04)
RIM = 0.50                              # layer thickness at the margin, share of full
MARKED_R, GHOST_R = 0.115, 0.068
PLATE_FILL_FOLD = 0.55                  # S15F: over this much folding (rod 0..1) the plate's tall cells shorten, ~1 s in S15 (was 0.125: a pop; cross cuts only)
PLATE_FILL_SLOT = 0.22                  # S15F: width of the slope where the endoderm rises to the rolling plate: a shallow arch, no square step
PLATE_LIFT = 0.16                       # S15F: by this much folding the plate has lifted off the endoderm's base by the endoderm's own thickness (which fills in below it: never a hole)
PLATE_FILL_WIDE = 0.45                  # S15P: the tall plate cells are this much wider, so the plate reads as one sheet of cells, not a comb


def smooth(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def to_bl(x, y):
    """scene-spec (x cranial, y left) -> Blender (x right, y cranial)"""
    return -y, x



class Params:
    """The scene file's day keys, eased as in scene spec §2 (smoothstep between keys)."""

    def __init__(self, scene_json, base=None):
        """base = another scene's Params: its size, stage, streak, mesoderm and endoderm win inside its days, so one day looks the
        same in every shot of an episode (N12); this scene then only adds its own parts (the notochord)."""
        self.base = base
        self.days = scene_json["days"]
        disc = next(p for p in scene_json["parts"] if p["kind"] == "disc")
        self.meso_delay, self.endo_delay = disc.get("meso_delay", 0), disc.get("endo_delay", 0)
        self.midline_gap = disc.get("meso_midline_gap", 0.0)
        self.noto_scene = any(p["kind"] == "notochord" for p in scene_json["parts"])

    def at(self, day, raw=False):
        D = self.days
        day = min(max(day, D[0]["day"]), D[-1]["day"])
        i = max(0, min(len(D) - 2, next((k for k in range(len(D) - 1) if day <= D[k + 1]["day"]), len(D) - 2)))
        a, b = D[i], D[i + 1]
        t = (day - a["day"]) / (b["day"] - a["day"])
        e = float(smooth(t))
        out = {}
        for k in set(a["params"]) | set(b["params"]):
            va, vb = a["params"].get(k, 1.0), b["params"].get(k, a["params"].get(k, 1.0))
            f = e
            if k in ("meso", "endo"):
                d = self.meso_delay if k == "meso" else self.endo_delay
                f = float(smooth((t - d) / max(1e-6, 1 - d)))
            out[k] = va + (vb - va) * f
        out["size_mm"] = a["size_mm"] + (b["size_mm"] - a["size_mm"]) * e
        out["stage"] = a["stage"] if a["stage"] == b["stage"] or t <= 0 else b["stage"] if t >= 1 else f"{a['stage']}–{b['stage'][2:]}"
        out["day"] = day
        if self.base and not raw and self.base.days[0]["day"] <= day <= self.base.days[-1]["day"]:
            b_ = self.base.at(day)
            out.update({k: v for k, v in b_.items() if not k.startswith("noto")})
        return out


class Disc:
    """The disc's fields at one day. Every function takes Blender x, y (arrays)."""

    def __init__(self, P, day, pitch=PITCH):
        p = self.p = P.at(day)
        self.P, self.day, self.pitch = P, day, pitch
        self.L = p["length_units"] / 2
        self.W = p["length_units"] * p["width_ratio"] / 2
        self.tip = -self.L + p["tip_frac"] * 2 * self.L            # cranial end of the streak = the node
        self.y0 = -self.L + STREAK_START * 2 * self.L
        self.k = p.get("streak_scale", 1.0)                        # groove + node drawn wider on day 18 (scene disclaimer)
        self.depth = 0.62 + 0.38 * float(smooth((day - 15.0) / 0.7))     # faint line first, then a groove with raised edges
        self.s_meso, self.s_endo = p["meso"], p["endo"]
        self.noto = P.noto_scene

    # ---- outline
    def hw(self, y):
        e = np.sqrt(np.maximum(0.0, 1 - (np.clip(y, -self.L, self.L) / self.L) ** 2))
        taper = 1 - self.p["pear"] * 0.5 * (1 - (y + self.L) / (2 * self.L))
        return self.W * e * taper

    def margin(self, x, y):
        """~distance inside the outline (negative outside)"""
        taper = 1 - self.p["pear"] * 0.5 * (1 - (np.clip(y, -self.L, self.L) + self.L) / (2 * self.L))
        rho = np.sqrt((x / (self.W * taper)) ** 2 + (y / self.L) ** 2)
        return (1 - rho) * min(self.W, self.L)

    # ---- heights
    def surf(self, x, y):
        return -CURVE_X * np.minimum(np.abs(x), 1.7) ** 2 - CURVE_Y * np.minimum(np.abs(y), 2.4) ** 2

    def along(self, y):
        """1 along the streak, fading at both ends"""
        f = 0.16 * self.k
        return smooth((y - self.y0 + f) / f) * smooth((self.tip - y) / f)

    def groove(self, x, y):
        s = GROOVE_SIGMA * self.k
        return self.along(y) * self.depth * (-GROOVE_DEPTH * np.exp(-(x / s) ** 2)
                                             + RIDGE * np.exp(-((np.abs(x) - 2.3 * s) / (1.1 * s)) ** 2))

    def groove_w(self, x, y):
        return self.along(y) * self.depth * np.exp(-(x / (0.9 * GROOVE_SIGMA * self.k)) ** 2)

    def node(self, x, y):
        r = np.sqrt(x ** 2 + (y - self.tip) ** 2) / self.k
        return min(1.6, self.k) * (NODE_H * np.exp(-(r / NODE_R) ** 2 * 1.1) - NODE_PIT * np.exp(-(r / (0.36 * NODE_R)) ** 2))

    def rim(self, x, y):
        """1 inside, falling to RIM at the margin: the sheet thins to a rounded edge instead of ending as a row of pegs"""
        return RIM + (1 - RIM) * smooth((self.margin(x, y) + 0.02) / 0.30)

    def epi_top(self, x, y):
        return self.surf(x, y) - 0.10 * (1 - self.rim(x, y)) + self.groove(x, y) + self.node(x, y)

    def epi_bot(self, x, y):
        return self.surf(x, y) - 0.10 * (1 - self.rim(x, y)) - T_EPI * self.rim(x, y)

    def q(self, x, y):
        """0 at the streak .. 1 at the disc margin: how far a sheet spreading from the streak must travel"""
        s = 0.16                                                   # the sheet starts under the streak's full width, not on a line
        lat = np.maximum(0, np.abs(x) - s) / np.maximum(self.hw(np.clip(y, -0.93 * self.L, 0.93 * self.L)) - s, 0.25)
        cra = np.maximum(0, y - self.tip) / (self.L - self.tip)
        cau = np.maximum(0, self.y0 - y) / max(1e-6, self.y0 + self.L)
        return np.sqrt(lat ** 2 + cra ** 2 + (0.15 * cau) ** 2)

    face_y, rod_all = None, False
    plate_w, thin_to = 1.0, 0.66            # plate width (shots from above may narrow it) · how far the mesoderm thins out beside the plate

    def noto_stage(self, y):
        """(reached, plate, rod) 0..1 at y: cranial end first (the book's order, D-029)"""
        if not self.noto:
            z = np.zeros_like(y, dtype=float)
            return z, z, z
        if self.face_y is not None:                                # cross cut: rows behind the cut show the cut face's stage, not a later or earlier one
            y = np.full_like(np.asarray(y, float), self.face_y)
        end = -self.L + PRECHORDAL_AT * 2 * self.L
        g = (y - self.tip) / max(1e-6, end - self.tip)
        inside = smooth(g / 0.04 + 0.5) * smooth((1 - g) / 0.04 + 0.5)
        z = 0.12 if self.p["noto_plate"] <= 0 else 0.20
        reach = inside * smooth((self.p["noto"] - g) / z + 0.5)
        plate = inside * smooth((g - (1 - self.p["noto_plate"])) / z + 0.5) * (self.p["noto_plate"] > 0)
        rod = inside * smooth((g - (1 - self.p["noto_rod"])) / z + 0.5) * (self.p["noto_rod"] > 0)
        plate = np.minimum(plate, np.minimum(reach, smooth((reach - 0.5) / 0.5)))                # strictly strand -> plate -> rod at any one place
        rod = np.minimum(rod, np.minimum(plate, smooth((plate - 0.5) / 0.5)))
        if self.rod_all:
            plate = rod = reach
        return reach, plate, rod

    def plate_fill(self, y, cells=False):
        """S15P, cross cuts only (0 in every other view, so they keep their geometry): 0..1, how much the notochordal plate holds the sheet's depth.
        Default: the sheet beside it stays deep until the rod has formed (endoderm level, no wedges). cells=True: the plate's own cells are tall
        (ectoderm to the endoderm's base) only while it is flat; they shorten gradually while it rolls (S15F)."""
        if self.face_y is None or not self.noto:
            return np.zeros_like(np.asarray(y, float))
        _, plate, rod = self.noto_stage(y)
        return plate * (1 - smooth(rod / PLATE_FILL_FOLD)) if cells else plate * (1 - rod)

    def taper(self, y):
        y = y if self.face_y is None else self.face_y
        return self.plate_w * (0.35 + 0.65 * smooth((y - self.tip) / max(1e-6, (2 * PRECHORDAL_AT - 1) * self.L - self.tip) / 0.35))

    def midgap(self, y):
        """half-width of the mesoderm-free midline cranial to the node: narrow beside the strand + rod, wide at the plate, rounded at the prechordal end"""
        _, plate, rod = self.noto_stage(y)
        u = (np.asarray(y, float) + self.L) / (2 * self.L)
        end = np.sqrt(np.maximum(0.0, 1 - ((u - 0.94) / 0.085) ** 2))
        return self.P.midline_gap * np.maximum(np.maximum(0.62, plate * self.taper(y) * (1 - smooth((rod - 0.55) / 0.40))), end)

    def sheet_t(self, x, y):
        """the mesoderm sheet's own thickness, before the midline makes room for the notochord"""
        return T_MESO * smooth((self.s_meso * 1.34 - self.q(x, y)) / 0.34)

    def meso_t(self, x, y):
        """mesoderm thickness: spreads from the streak sideways + cranially; 0 = not there yet (layers touch: no false cavity)"""
        m = self.sheet_t(x, y)
        if self.noto:                                              # cranial midline: the axial cells sit here, not mesoderm
            reach, plate, rod = self.noto_stage(y)
            want = reach * (0.11 * (1 - plate) + 0.02 * plate * (1 - rod) + (2 * NOTO_R + 0.03) * rod) + (1 - reach) * 0.02
            cran = smooth((y - self.tip) / 0.12)
            w = cran * (1 - smooth((np.abs(x) - self.midgap(y) * 0.9) / (0.24 + self.thin_to * (1 - rod ** 2))))      # gentle slope down to the plate, steep beside the rod
            ws = 0.0
            if self.face_y is not None:          # S15P: in a cross cut the sheet keeps its depth beside the plate (endoderm level, no wedges); the plate cells fill the midline (notochord())
                fs, fc = self.plate_fill(y), self.plate_fill(y, cells=True)
                w = w * (1 - smooth(fs / 0.1))
                ws = cran * (1 - smooth((np.abs(x) - np.maximum(self.midgap(y) * 0.9, self.arch_half(rod) - 0.06)) / PLATE_FILL_SLOT)) * smooth(fs / 0.1)   # below the plate
            thin = cran * (1 - smooth((np.abs(x) - 0.12) / 0.14))      # ahead of the mesoderm only the strand itself makes room, not a wide block
            m = np.maximum(m * (1 - w) + want * w * smooth(m / 0.10), want * thin)
            if self.face_y is not None:          # S15P: in the slot the endoderm meets the rolling plate's lowest cell (no hole under it, never into it)
                m = m * (1 - ws) + (fc * m + (1 - fc) * (self.arch_depth(rod) - 0.006)) * ws       # S15F: follows the cells as they shorten
        return m

    def arch_half(self, rod):
        """S15P: half-width of the rolling plate in a cross cut (Embryo.axial_half without the shut rod): the endoderm rises under all of it"""
        k, bend = self.pitch / PITCH, np.maximum(np.pi * 0.86 * np.clip(rod, 0, 1), 1e-3)
        return np.where(bend < np.pi / 2, np.sin(bend), 1.0) / bend * 0.105 * k * (NOTO_CELLS - 1) / 2 + 0.07 * k

    def arch_depth(self, rod):
        """S15P: depth below the ectoderm's base of the rolling plate's lowest point (its end cells), as notochord() draws it once the cells are short"""
        k, n = self.pitch / PITCH, NOTO_CELLS
        bend = np.clip(rod, 0, 1)
        arc = np.pi * bend * 0.86
        R = 0.105 * k * (n - 1) / 2 / np.maximum(arc, 1e-3)
        lift = -0.085 * k + 0.01 * k * smooth(bend * 1.6)
        f = smooth((bend - 0.75) / 0.25)
        ring = -NOTO_R * k - 0.02 - NOTO_R * 0.64 * k * 1.12 * np.abs(np.sin(np.pi / 2 - 3 * 2 * np.pi / n))
        z = (lift + R * np.cos(arc) - R) * (1 - f) + ring * f
        return -z + (0.052 + 0.03 * (1 - bend) + 0.012 * bend) * k + 0.01

    def low_thin(self, x, y):
        """S15F, cross cuts only (0 elsewhere): 0..1, how far the lower layer has given way to the flat plate; it fills in again from its base as the plate lifts"""
        if self.face_y is None or not self.noto:
            return 0.0
        _, plate, rod = self.noto_stage(y)
        fill = smooth(self.plate_fill(y) / 0.9) * (1 - smooth(rod / PLATE_LIFT))
        return fill * (1 - smooth((np.abs(x) - self.arch_half(rod) + 0.05) / 0.10))

    def low_top(self, x, y):
        top = self.epi_bot(x, y) - 0.006 - self.meso_t(x, y)
        if self.face_y is None or not self.noto:
            return top
        return top - 0.985 * T_LOW * self.rim(x, y) * self.low_thin(x, y)

    def low_bot(self, x, y):
        if self.face_y is None or not self.noto:
            return self.low_top(x, y) - T_LOW * self.rim(x, y)
        return self.epi_bot(x, y) - 0.006 - self.meso_t(x, y) - T_LOW * self.rim(x, y)

    def front(self, x):
        """y of the endoderm front (endoderm caudal of it, hypoblast pushed cranially ahead of it)"""
        return ENTRY * self.L + self.endo_e() * ((1.12 - ENTRY) * self.L + 0.15) - self.front_bow(x)

    def endo_e(self):
        return min(1.0, 1.14 * self.s_endo ** 0.7)

    def front_bow(self, x):
        return 0.1 * np.abs(x) ** 1.5 * min(1, self.s_endo * 3) * (self.s_endo < 0.8)

    def back(self, x):
        """y of the endoderm's caudal edge: it opens under the streak and reaches the caudal margin soon after"""
        return ENTRY * self.L - min(1.0, 2.2 * self.endo_e()) * ((1.12 + ENTRY) * self.L + 0.15) + self.front_bow(x)

    # ---- tracer path (scene spec §6): the cell keeps its share of the length + width as the disc grows
    def trace(self, path, day=None):
        day = self.day if day is None else day
        K = path
        if day <= K[0]["day"]:
            a, b, e = K[0], K[0], 0.0
        elif day >= K[-1]["day"]:
            a, b, e = K[-1], K[-1], 0.0
        else:
            i = next(k for k in range(len(K) - 1) if day <= K[k + 1]["day"])
            a, b = K[i], K[i + 1]
            e = float(smooth((day - a["day"]) / (b["day"] - a["day"])))
        sx, sy = a["x"] + (b["x"] - a["x"]) * e, a["y"] + (b["y"] - a["y"]) * e
        y = sx * self.L
        x = -sy * float(self.hw(np.array(y)))
        za, zb = self.depth_of(a["in"], x, y), self.depth_of(b["in"], x, y)
        return np.array([x, y, za + (zb - za) * e]), a["in"] if e < 0.5 else b["in"]

    def depth_of(self, layer, x, y):
        x, y = np.array(x), np.array(y)
        top, bot, lt = float(self.epi_top(x, y)), float(self.epi_bot(x, y)), float(self.low_top(x, y))
        return {"epiblast": (top + bot) / 2, "streak": bot + 0.02, "mesoderm": min((bot + lt) / 2, bot - 0.09),
                "endoderm": lt - T_LOW / 2}[layer]


# ---------------------------------------------------------------------------------------------------------- cell templates
def icosphere(sub):
    t = (1 + math.sqrt(5)) / 2
    V = np.array([[-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0], [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t],
                  [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]], float)
    F = np.array([[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6],
                  [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10],
                  [8, 6, 7], [9, 8, 1]])
    V /= np.linalg.norm(V, axis=1, keepdims=True)
    for _ in range(sub):
        E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1)
        u, inv = np.unique(E, axis=0, return_inverse=True)
        inv = inv.reshape(-1)
        mid = V[u].mean(1)
        mid /= np.linalg.norm(mid, axis=1, keepdims=True)
        n, f = len(V), len(F)
        a, b, c = inv[:f] + n, inv[f:2 * f] + n, inv[2 * f:] + n
        V = np.vstack([V, mid])
        F = np.vstack([np.c_[F[:, 0], a, c], np.c_[F[:, 1], b, a], np.c_[F[:, 2], c, b], np.c_[a, b, c]])
    return V, F


def hexgrid(ext, pitch, cut, rng, jitter=0.16):
    """Jittered hex points over [-X,X]x[-Y,Y]. cut = None | ("x", x0) keep x <= x0 | ("y", y0) keep y <= y0: the first row sits half a
    cell behind the cut plane, in step with it, so the cut face is one clean row. Returns points + row index from the cut."""
    X, Y = ext
    dz = pitch * math.sqrt(3) / 2
    if cut is None:
        n, m = int(Y / dz) + 1, int(X / pitch) + 2
        pts = [((i + 0.5 * (j % 2)) * pitch, j * dz) for j in range(-n, n + 1) for i in range(-m, m + 1)]
        pts = np.array(pts)
        row = np.full(len(pts), 99)
        pts = pts + rng.uniform(-jitter, jitter, pts.shape) * pitch
    else:
        axis, at = cut
        span, deep = (X, Y) if axis == "y" else (Y, X)
        rows = int((deep + at) / dz) + 2
        m = int(span / pitch) + 2
        pts, row = [], []
        for j in range(rows):
            for i in range(-m, m + 1):
                u = (i + 0.5 * (j % 2) + (rng.uniform(-jitter, jitter))) * pitch
                d = at - (0.5 + j * math.sqrt(3) / 2 + (rng.uniform(-jitter, jitter) if j else 0)) * pitch
                pts.append((u, d) if axis == "y" else (d, u))
                row.append(j)
        pts, row = np.array(pts), np.array(row)
    return pts, row


def recentre(pts, row, pitch):
    """cross cuts beside the notochord: the first cell on each side sits half a cell from the midline in every row, so both sides match"""
    pts = pts.copy()
    for j in np.unique(row):
        for side in (1, -1):
            k = (row == j) & (pts[:, 0] * side >= 0)
            if k.any():
                pts[k, 0] += side * (0.5 * pitch - np.abs(pts[k, 0]).min())
    return pts


class CellField:
    """One layer of packed polygonal cells. Topology + polygon shapes are fixed; `place()` moves them each frame."""

    def __init__(self, pts, row, cut, pitch, power=4.0, hi=3, lo=2, hi_rows=1, loose=0.0, rng=None, tightness=0.965):
        self.pts, self.row, self.cut, self.pitch = pts, row, cut, pitch
        N = len(pts)
        near = row < hi_rows
        self.groups = []
        allp = pts
        if cut is not None:                    # mirrored neighbours across the cut: the front cells end flat at the plane
            ax = 0 if cut[0] == "x" else 1
            m = pts[row == 0].copy()
            m[:, ax] = 2 * cut[1] - m[:, ax]
            allp = np.vstack([pts, m])
        nb = min(9, len(allp) - 1)
        for sub, sel in ((hi, np.where(near)[0]), (lo, np.where(~near)[0])):
            if len(sel) == 0:
                continue
            U, F = icosphere(sub)
            h = np.hypot(U[:, 0], U[:, 1])
            r_h = h ** (2 / power)
            z = np.sign(U[:, 2]) * np.abs(U[:, 2]) ** (2 / power)
            with np.errstate(invalid="ignore", divide="ignore"):
                cx, cy = np.where(h > 1e-9, U[:, 0] / h, 1.0), np.where(h > 1e-9, U[:, 1] / h, 0.0)
            R = np.empty((len(sel), len(U)), np.float32)
            for s0 in range(0, len(sel), 400):                 # chunks: keeps the distance table small
                ids = sel[s0:s0 + 400]
                d = allp[None, :, :] - pts[ids][:, None, :]
                dist = np.hypot(d[..., 0], d[..., 1])
                dist[np.arange(len(ids)), ids] = 1e9
                kn = np.argpartition(dist, nb - 1, axis=1)[:, :nb]
                dk = np.take_along_axis(dist, kn, 1)
                dirs = np.take_along_axis(d, kn[..., None], 1) / np.maximum(dk[..., None], 1e-9)
                cosv = np.maximum(dirs[..., 0:1] * cx + dirs[..., 1:2] * cy, 0)      # cells x neighbours x verts
                inv = cosv / (np.maximum(dk, 0.3 * pitch)[..., None] / 2)
                inv = np.concatenate([inv, np.full((len(ids), 1, len(U)), 1 / (0.72 * pitch))], 1)
                R[s0:s0 + 400] = (inv ** 9).sum(1) ** (-1 / 9)
            rot = None
            if loose:
                R = R * rng.uniform(1 - 0.28 * loose, 1 + 0.02 * loose, (len(sel), 1))
            self.groups.append(dict(sel=sel, F=F, rh=r_h.astype(np.float32), z=z.astype(np.float32),
                                    dx=(cx * r_h).astype(np.float32) * R * tightness, dy=(cy * r_h).astype(np.float32) * R * tightness, rot=rot))
        self.N = N
        self.nverts = sum(g["dx"].size for g in self.groups)

    def faces(self):
        out, off = [], 0
        for g in self.groups:
            n, v = g["dx"].shape
            out.append((g["F"][None] + (np.arange(n) * v)[:, None, None] + off).reshape(-1, 3))
            off += n * v
        return np.vstack(out)

    def place(self, cen, top, bot, scale, dome=0.0, part=None, zjit=None, zshrink=0.97):
        """cen (N,2) centres now; top/bot = functions of x, y; scale (N,) 0..1; part = (from, to) shares of the
        layer's depth per cell (dorsal = 0), for a layer several cells deep.
        Returns verts (M,3) and `nuc` (M,3) = the position relative to the nucleus in nucleus radii (the shader draws it where < 1)."""
        V, Nn = [], []
        for g in self.groups:
            s = g["sel"]
            sc = scale[s][:, None]
            x = cen[s, 0][:, None] + g["dx"] * sc
            y = cen[s, 1][:, None] + g["dy"] * sc
            t, b = top(x, y), bot(x, y)
            lo, hi = (0.0, 1.0) if part is None else (part[0][s][:, None], part[1][s][:, None])
            T = (t - b) * (hi - lo)
            zt = t - (t - b) * lo
            mid, half = zt - T / 2, T / 2 * zshrink * np.minimum(1, sc * 1.6)
            if zjit is not None:
                mid = mid + zjit[s][:, None] * T
            z = mid + g["z"] * half
            if dome:
                z = z + dome * np.maximum(0, g["z"]) * (1 - g["rh"] ** 2) * sc
            V.append(np.stack([x, y, z], -1).reshape(-1, 3))
            # nucleus: front row on the cut face, every other cell just under its dorsal surface
            p = self.pitch
            cx, cy = cen[s, 0][:, None], cen[s, 1][:, None]
            cut = self.cut is not None
            front = (self.row[s] == 0)[:, None] if cut else np.zeros((len(s), 1), bool)
            hT = np.maximum(T, 1e-3)
            nr = 0.215 * p
            nz = np.clip(hT * 0.17, nr * 0.8, nr * 1.5)
            if cut and self.cut[0] == "y":
                a, c = x - cx, y - (self.cut[1] - 0.02 * p)
            elif cut:
                a, c = y - cy, x - (self.cut[1] - 0.02 * p)
            else:
                a, c = x - cx, y - cy
            n_cut = np.stack([a / nr, (z - mid) / nz, c / nr], -1)
            zsurf = mid + half + dome * sc
            n_top = np.stack([(x - cx) / (nr * 1.05), (y - cy) / (nr * 1.05), (z - zsurf) / nr], -1)
            Nn.append(np.where(front[..., None], n_cut, n_top).reshape(-1, 3))
        return np.vstack(V), np.vstack(Nn)


def ball_cells(cens, radii, sub=3, squash=None, cam_dir=(0, -1, 0)):
    """Free cells (marked cell, earlier cells, notochord cells): spheres with a nucleus facing cam_dir. radii (N,3)."""
    U, F = icosphere(sub)
    n, v = len(cens), len(U)
    V = cens[:, None, :] + U[None] * radii[:, None, :]
    cd = np.array(cam_dir, float)
    cd /= np.linalg.norm(cd)
    nc = cens[:, None, :] + cd * radii[:, None, :] * 0.93
    nuc = (V - nc) / (radii[:, None, :] * 0.46)
    faces = (F[None] + (np.arange(n) * v)[:, None, None]).reshape(-1, 3)
    return V.reshape(-1, 3), faces, nuc.reshape(-1, 3)


def slab(nu, nv):
    """Closed box grid topology: 2 x (nu+1)(nv+1) verts (top then bottom). Returns faces (quads)."""
    W = nu + 1
    i, j = np.meshgrid(np.arange(nu), np.arange(nv))
    a = (j * W + i).ravel()
    q = np.stack([a, a + 1, a + W + 1, a + W], 1)
    n = W * (nv + 1)
    F = [q, q[:, ::-1] + n]
    for e in (np.arange(W), nv * W + np.arange(W)[::-1], (np.arange(nv + 1) * W)[::-1], np.arange(nv + 1) * W + nu):
        F.append(np.stack([e[1:], e[:-1], e[:-1] + n, e[1:] + n], 1))
    return np.vstack(F)


def slab_verts(d, cut, top, bot, nu, nv, inset, rim=0.0, y_lo=None, y_hi=None, open_=None, side=-1, bow=None):
    """Grid over the outline (minus the cut-away part), `inset` behind the cut face and the margin."""
    L = d.L * 0.985 - inset * 0.5 - rim
    lo, hi = -L, L
    if cut is not None and cut[0] == "y":
        hi = min(hi, cut[1] - inset)
    if y_lo is not None:
        lo = min(max(lo, y_lo), hi)
    if y_hi is not None:
        hi = max(min(hi, y_hi), lo)
    if hi - lo < 1e-6:                                             # nothing of this part in view: one point inside the tissue
        at = np.array([[0.0, lo - (0.3 if cut is not None else 0.0), float(bot(np.array(0.0), np.array(lo))) + 0.05]])
        return np.repeat(at, 2 * (nu + 1) * (nv + 1), 0)
    v = np.linspace(0, 1, nv + 1)[:, None]
    y = lo + (hi - lo) * v
    w = np.maximum(d.hw(y * d.L / L) * (1 - (inset * 0.8 + rim) / d.W), 0.004)      # closes to a point at both ends, like the outline
    x0, x1 = -w, w
    if cut is not None and cut[0] == "x":
        x1 = np.clip(cut[1] - inset, x0, x1)
    if open_ is not None:                                          # leave the midline free: side -1 ends at -open_(y), +1 starts at +open_(y)
        o = open_(y)
        x0, x1 = (x0, np.maximum(x0, np.minimum(x1, -o))) if side < 0 else (np.minimum(x1, np.maximum(x0, o)), x1)
    u = np.linspace(0, 1, nu + 1)[None, :]
    x = x0 + (x1 - x0) * u
    y = np.broadcast_to(y, x.shape)
    if bow is not None:                                            # (fn(x), share at y_lo, share at y_hi)
        y = y - bow[0](x) * (bow[1] + (bow[2] - bow[1]) * v)
    t, b = top(x, y), bot(x, y)
    b = np.minimum(b, t)
    return np.vstack([np.stack([x, y, t], -1).reshape(-1, 3), np.stack([x, y, b], -1).reshape(-1, 3)])


class Membrane:
    """Amnion (up) or yolk sac (down): a thin dome joined to the disc margin, open at the section plane (a real cavity). Built as arcs
    in planes parallel to the cut, from the cut face to the far end, so the opening is an exact cross-section."""

    def __init__(self, cut, up, nu=72, nv=72):
        self.up, self.cut = up, cut
        self.u = np.linspace(0, 1, nu + 1)
        self.v = np.linspace(0, 1, nv + 1)
        i, j = np.meshgrid(np.arange(nu), np.arange(nv))
        a = (j * (nu + 1) + i).ravel()
        F = np.stack([a, a + 1, a + nu + 2, a + nu + 1], 1)
        flip = up == (cut is not None and cut[0] == "x")
        self.F = F[:, ::-1] if flip else F

    def depth(self):
        """0 at the cut lip .. 1 at the far wall, per vertex (the shader darkens the hollow with it)"""
        return np.repeat(np.sin(np.pi / 2 * self.v), len(self.u))

    def verts(self, d):
        grow = 0.985
        lengthwise = self.cut is not None and self.cut[0] == "x"
        start = self.cut[1] if self.cut is not None else 0.0
        far = -(d.W if lengthwise else d.L) * grow
        st = start + (far - start) * np.sin(np.pi / 2 * self.v)          # stations bunch up where the dome closes
        H = AMNION_H * d.W if self.up else -YOLK_D * d.W
        if lengthwise:
            ys = np.linspace(-d.L, d.L, 801)
            w = d.hw(ys)
            lo, hi = np.empty(len(st)), np.empty(len(st))
            for k, x in enumerate(st / grow):
                y_in = ys[w >= min(abs(x), w.max() * 0.9999)]
                lo[k], hi[k] = y_in.min(), y_in.max()
            rise = np.sqrt(np.maximum(0, 1 - (st / far) ** 2))
            c, r = (lo + hi) / 2, (hi - lo) / 2 * grow
        else:
            c = np.zeros(len(st))
            r = d.hw(st / grow) * grow
            rise = np.sqrt(np.maximum(0, 1 - (st / far) ** 2))
        th = np.pi * self.u[None, :]
        bulge = 1 + (0.13 if self.up else 0.22) * np.sin(th) * np.abs(np.cos(th)) * 1.6
        tuck = (0.50 if self.up else 0.65) * PITCH * (1 - np.sin(th)) ** 4                 # the wall ends on the margin cells, no gap
        along = c[:, None] + (r[:, None] * bulge - np.minimum(tuck, 0.5 * r[:, None])) * np.cos(th)
        sta = np.broadcast_to(st[:, None], along.shape)
        X, Y = (sta, along) if lengthwise else (along, sta)
        mx, my = (sta, c[:, None] + r[:, None] * np.cos(th)) if lengthwise else (r[:, None] * np.cos(th), sta)
        base = d.epi_top(mx * 0.97, my * 0.97) - 0.07 if self.up else d.low_bot(mx * 0.96, my * 0.96) + 0.05
        # the wall leaves from the disc margin: the margin height at both ends, blended over the arc
        e0, e1 = base[:, :1], base[:, -1:]
        m = e0 + (e1 - e0) * (1 - np.cos(th)) / 2
        Z = m + H * rise[:, None] * np.sin(th) ** 0.92
        return np.stack([X, Y, Z], -1).reshape(-1, 3)

    def faces(self, d):
        return self.F


class Embryo:
    """Every mesh of one shot segment. build(day) -> {name: (verts, nuc | None, extra)}; topology(name) is fixed for the segment."""

    def __init__(self, P, days, cut=None, sacs=True, pitch=PITCH, seed=17, top_view=False, cells=None, focus_y=None):
        self.P, self.pitch, self.sacs = P, pitch, sacs
        self.cut_spec = cut                                  # ("x"|"y", share) in scene-spec axes, or None
        rng = np.random.default_rng(seed)
        big = max((Disc(P, d, pitch) for d in days), key=lambda q: q.L)
        self.ref = big
        self.cut = self.cut_at(big)
        ext = (big.W * 1.04 + pitch, big.L * 1.04 + pitch)
        self.top_view = top_view
        self.epi_pts, self.epi_row = hexgrid(ext, pitch, self.local(), rng)
        low_rows = 99 if (top_view or self.cut is None) else 4

        def sub(pts, row, n):
            k = row < n if n < 99 else np.ones(len(row), bool)
            return pts[k], row[k]
        self.cut0 = self.local()
        self.epi = CellField(self.epi_pts, self.epi_row, self.cut0, pitch, hi_rows=1)
        self.meso = []
        for r in range(2):
            pts, row = sub(*hexgrid(ext, pitch * 1.06, self.cut0, rng, jitter=0.3), low_rows)
            if P.base is not None and self.cut0 and self.cut0[0] == "y":
                pts = recentre(pts, row, pitch * 1.06)
            self.meso.append(dict(f=CellField(pts, row, self.cut0, pitch * 1.06, power=2.7, loose=0.75, rng=rng, tightness=1.0), pts=pts, row=row,
                                  jit=rng.uniform(-0.13, 0.13, len(pts))))
        self.noto_look = (1.0, 1.0)                          # (width of the notochord's cells, width of the plate[, 1 = rod all the way to the node]): set per shot for views from above
        # lower layer: two sheets anchored to the moving front - endoderm behind it, hypoblast pushed ahead of it (G-Sci 5: never a recolour)
        Y = 2 * big.L * 1.1
        self.low = {}
        for name in ("endo", "hypo"):
            pts, row = sub(*hexgrid((ext[0], Y), pitch * 1.12, self.cut0 if self.cut0 and self.cut0[0] == "x" else None, rng, jitter=0.1), low_rows)
            if self.cut0 and self.cut0[0] == "y":            # transverse cut: the front is far away; a plain row grid at the plane
                pts, row = sub(*hexgrid(ext, pitch * 1.12, self.cut0, rng, jitter=0.1), low_rows)
                anchored = False
                if P.base is not None:
                    pts = recentre(pts, row, pitch * 1.12)
            else:
                anchored = True
                if name == "endo":                           # a full cell between the two sets at the front: no shared volume
                    keep = pts[:, 1] < 0
                    pts, row = pts[keep], row[keep]
                face = np.abs(row) == np.abs(row).min() if self.cut0 else np.ones(len(pts), bool)
                edge = pts[face, 1].max() + (1.15 if self.cut0 else 0.85) * pitch * 1.12 if name == "endo" else pts[face & (pts[:, 1] >= 0), 1].min()
                pts = pts - np.array([0.0, edge] + [0.0] * (pts.shape[1] - 2))
            self.low[name] = dict(f=CellField(pts, row, self.cut0, pitch * 1.12, power=3.6, rng=rng), pts=pts, row=row, anchored=anchored)
        self.slabs = slab(72, 96)
        self.mem = {"amnion": Membrane(self.cut0, True), "yolk": Membrane(self.cut0, False)} if sacs else {}
        self.hi_cells = cells

    def cut_at(self, d):
        """the cut plane in Blender axes: scene-spec "x" (cross-section) -> Blender y; "y" (lengthwise) -> Blender x"""
        if self.cut_spec is None:
            return None
        ax, at = self.cut_spec
        return ("y", at * d.L) if ax == "x" else ("x", -at * d.W)

    def local(self):
        return self.cut

    def disc(self, day):
        d = Disc(self.P, day, self.pitch)
        d.plate_w, d.rod_all = self.noto_look[1], len(self.noto_look) > 2 and bool(self.noto_look[2])
        if self.top_view:
            d.thin_to = 0.10
        if self.cut0 is not None and self.cut0[0] == "y":
            d.face_y = self.cut_spec[1] * d.L                    # the same place in the embryo while the disc grows
        return d

    def build(self, day, noto_show=True):
        d = self.disc(day)
        p, cut = self.pitch, self.cut0
        out = {}
        whole = lambda s: s * smooth((s - 0.50) / 0.08)            # a cell under half size is left out: no loose slivers at the edge  # noqa: E731
        mrg = lambda c, at=0.22: whole(smooth((d.margin(c[:, 0], c[:, 1]) - at * p) / (0.22 * p)))  # noqa: E731      (short ramp: whole cells up to the margin, no thin slivers)
        # ---- epiblast / ectoderm
        c = self.epi_pts
        out["EpiCells"] = (*self.epi.place(c, d.epi_top, d.epi_bot, mrg(c), dome=DOME_H * p / PITCH), None)
        out["Epi"] = (slab_verts(d, cut, lambda x, y: d.epi_top(x, y) - 0.045, lambda x, y: d.epi_bot(x, y) + 0.03, 72, 96, 0.42 * p, 0.40 * p), None, None)
        # ---- mesoderm: the sheet spreads from the streak; cells drift outward with it
        drift = 0.84 + 0.16 * min(1.0, d.s_meso / 0.95)
        V, Nn = [], []
        for r, m in enumerate(self.meso):
            c = m["pts"].copy()
            ys = np.clip(c[:, 1], d.y0, d.tip)
            if cut is None or cut[0] == "x":
                c[:, 1] = ys + (c[:, 1] - ys) * drift
            if cut is None or cut[0] == "y":
                c[:, 0] = c[:, 0] * drift
            th = d.meso_t(c[:, 0], c[:, 1])
            rel = th / T_MESO
            split = 1 - 0.5 * smooth((rel - 0.66) / 0.14)            # a thin young sheet is one cell deep, then two
            part = (np.zeros(len(c)), split) if r == 0 else (split, np.ones(len(c)))
            sc = mrg(c, 0.8 if self.top_view else 0.22) * (smooth((rel - 0.20) / 0.12) if r == 0 else smooth((rel - 0.74) / 0.08))
            sc = whole(sc)
            if d.noto and cut is not None and cut[0] == "y":
                _, pl, ro = d.noto_stage(c[:, 1])
                g = self.axial_half(d, c[:, 1])
                w_ = np.maximum(d.hw(c[:, 1]), 0.3)
                c = c.copy()
                c[:, 0] = np.sign(c[:, 0]) * (g + np.abs(c[:, 0]) * np.maximum(0.2, 1 - g / w_))
            elif d.noto:
                sc = sc * np.where(c[:, 1] > d.tip - 0.05, smooth((np.abs(c[:, 0]) - d.midgap(c[:, 1]) * 0.9) / (0.45 * p)), 1.0)
            v, n = m["f"].place(c, lambda x, y: d.epi_bot(x, y) - 0.004, lambda x, y: d.low_top(x, y) + 0.002, sc, part=part, zjit=m["jit"], zshrink=1.0)
            V.append(v)
            Nn.append(n)
        out["MesoCells"] = (np.vstack(V), np.vstack(Nn), None)
        # the core (what shows between the cells) exists only where there is mesoderm; elsewhere it is a zero-thickness sheet hidden inside a
        # neighbour's core, so no orange shows before the layer forms (G-Sci 5)
        sm = dict(open_=lambda y: np.maximum(0, self.axial_half(d, y) - 0.03)) if d.noto and cut is not None and cut[0] == "y" else {}

        def core(x, y):
            th = d.meso_t(x, y)
            if not self.top_view:
                k = smooth(th / 0.10)
                if d.noto and cut is not None and cut[0] == "x":        # lengthwise: the notochord's room in the midline stays free of mesoderm
                    k = k * np.where(y > d.tip, smooth((np.abs(x) - self.axial_half(d, y) + 0.03) / 0.05), 1.0)
                return d.epi_bot(x, y) + 0.06 - 0.04 * k, np.minimum(d.epi_bot(x, y) + 0.06 - 0.04 * k, d.epi_bot(x, y) + 0.06 - k * (0.07 + th))
            strip = (np.abs(x) < d.midgap(y) * 0.95) & (y > d.tip - 0.05) & d.noto      # from above: below the cells' tops; the notochord's strip stays free
            on = (th > 0.06) & ~strip
            hid = d.low_top(x, y) - 0.5 * T_LOW
            return np.where(on, d.epi_bot(x, y) - 0.45 * th, hid), np.where(on, d.low_top(x, y) - 0.01, hid)
        out["Meso"] = (slab_verts(d, cut, lambda x, y: core(x, y)[0], lambda x, y: core(x, y)[1], 72, 96, 0.48 * p, 1.3 * p if self.top_view else 0.85 * p, **sm), None, None)
        out["MesoR"] = (slab_verts(d, cut, lambda x, y: core(x, y)[0], lambda x, y: core(x, y)[1], 72, 96, 0.48 * p, 0.85 * p, y_hi=None if sm else -9.0, **dict(sm, side=1)), None, None)
        # ---- lower layer
        fy, by = float(d.front(np.array(0.0))), float(d.back(np.array(0.0)))
        reach, plate, rod = d.noto_stage(np.array([0.0]))
        for name, m in self.low.items():
            c = m["pts"].copy()
            if m["anchored"]:
                y0_ = c[:, 1].copy()
                if name == "endo":
                    c[:, 1] = y0_ + fy - d.front_bow(c[:, 0])
                    on = smooth((c[:, 1] - d.back(c[:, 0]) - 0.6 * p) / (0.22 * p))
                else:                                         # one sheet, split at the entry point: each half is pushed away from it
                    c[:, 1] = np.where(y0_ >= -1e-9, y0_ + fy - d.front_bow(c[:, 0]), y0_ + by + d.front_bow(c[:, 0]))
                    on = np.ones(len(c))
            else:
                fr = d.front(c[:, 0])
                inside = (c[:, 1] < fr) & (c[:, 1] > d.back(c[:, 0]))
                on = (inside if name == "endo" else ~inside).astype(float)
            if d.noto:                                        # plate stage: the axial cells sit in the endoderm; it closes below the rod
                _, pl, ro = d.noto_stage(c[:, 1])
                gap = self.plate_gap(d, c[:, 1])
                c[:, 0] = c[:, 0] + np.sign(c[:, 0]) * gap
            tuck = lambda x, y: 0.10 * d.low_thin(x, y) ** 3      # S15F: the cells come out from inside the lifting plate at full width (0 elsewhere)  # noqa: E731
            v, n = m["f"].place(c, lambda x, y: d.low_top(x, y) + tuck(x, y), lambda x, y: d.low_bot(x, y) + tuck(x, y), whole(smooth((d.margin(c[:, 0], c[:, 1]) - (0.8 if self.top_view else 0.45) * p) / (0.22 * p)) * on) * smooth((1 - d.low_thin(c[:, 0], c[:, 1])) / 0.06), zshrink=0.96)      # S15F: none under the flat plate
            out["EndoCells" if name == "endo" else "HypoCells"] = (v, n, None)
        mid = lambda f: (lambda x, y: np.where((np.abs(x) < 0.42) & d.noto & (d.noto_stage(y)[1] * (1 - d.noto_stage(y)[2]) > 0.3), d.low_top(x, y) - 0.03, f(x, y)))  # noqa: E731
        lt, lb = (lambda x, y: np.maximum(d.low_top(x, y) - 0.03, d.low_bot(x, y) + 0.025 + 0.10 * d.low_thin(x, y))), (lambda x, y: d.low_bot(x, y) + 0.025 + 0.10 * d.low_thin(x, y))   # (S15F: tucked inside the flat plate)
        if d.noto:
            lb = mid(lb) if self.top_view else lb
            if self.top_view:            # from above, the core must not cover the plate cells that sit in the endoderm
                lt0, lb0 = lt, lb
                strip2 = lambda x, y: (np.abs(x) < 0.40 * d.taper(y)) & (d.noto_stage(y)[1] * (1 - d.noto_stage(y)[2]) > 0.3)  # noqa: E731
                lt, lb = (lambda x, y: np.where(strip2(x, y), d.low_bot(x, y) + 0.01, lt0(x, y))), (lambda x, y: np.where(strip2(x, y), d.low_bot(x, y), lb0(x, y)))
        e_ = (0.05 if self.top_view else 0.5) * p              # from above the two cores meet, so no lit edge shows between them
        side_ = dict(open_=lambda y: self.plate_gap(d, y)) if d.noto and not self.top_view else {}
        g_ = e_ * float(smooth(d.endo_e() / 0.10))       # the hypoblast core is one piece until the endoderm opens it
        out["Endo"] = (slab_verts(d, cut, lt, lb, 72, 96, 0.42 * p, 1.2 * p, y_lo=by + 0.5 * p, y_hi=fy - e_, bow=(d.front_bow, -1, 1), **side_), None, None)
        # the other half, right of the opening (cross cuts with a notochord only)
        out["EndoR"] = (slab_verts(d, cut, lt, lb, 72, 96, 0.42 * p, 1.2 * p, y_lo=by + 0.5 * p, y_hi=fy - e_ if side_ and cut[0] == "y" else -9.0, **dict(side_, side=1)), None, None)
        out["HypoB"] = (slab_verts(d, cut, lt, lb, 72, 96, 0.42 * p, 1.2 * p, y_hi=by - g_ if g_ else -9.0), None, None)
        out["Hypo"] = (slab_verts(d, cut, lt, lb, 72, 96, 0.42 * p, 1.2 * p, y_lo=fy + g_ if g_ else None, bow=(d.front_bow, 1, 0)), None, None)
        # ---- notochord
        if d.noto and noto_show:
            out["NotoCells"] = self.notochord(d)
        for k, m in self.mem.items():
            out["Amnion" if k == "amnion" else "YolkSac"] = (m.verts(d), None, None)
        self.now = d
        return out

    def axial_half(self, d, y):
        """half-width the notochord's cells take up in a cross cut: the plate or arch while it folds, then the rod"""
        reach, pl, ro = d.noto_stage(y)
        k = self.pitch / PITCH
        bend = np.maximum(np.pi * 0.86 * ro, 1e-3)
        arch = np.where(bend < np.pi / 2, np.sin(bend), 1.0) / bend * 0.105 * k * (NOTO_CELLS - 1) / 2 + 0.07 * k       # widest point of the arch
        shut = smooth((ro - 0.70) / 0.20)                                # the arch has closed into the rod
        return np.maximum((arch * (1 - shut) + 0.165 * k * shut) * smooth(pl), 0.13 * k * reach)

    def plate_gap(self, d, y):
        """half-width of the opening in the endoderm that holds the notochordal plate; follows the folding plate's edges, shuts at pinch-off"""
        _, pl, ro = d.noto_stage(y)
        bend = np.maximum(np.pi * 0.86 * ro, 1e-3)
        half = 0.105 * self.pitch / PITCH * (NOTO_CELLS - 1) / 2 * np.sin(bend) / bend + 0.055
        keep = np.where(d.plate_fill(y) > 0, 0.0, 1.0)       # S15F: in a cross cut the endoderm thins under the plate (Disc.low_thin), nothing slides open or shut
        return half * smooth(pl) * (1 - smooth((ro - 0.70) / 0.25)) * keep

    def notochord(self, d):
        """Rows of 7 cells along the midline: a thin strand -> a flat plate within the endoderm -> a solid rod lifted off it."""
        step = 0.135 * self.pitch / PITCH
        end = self.ref.L
        cut = self.cut0
        y1 = cut[1] - 0.5 * step if cut is not None and cut[0] == "y" else end
        y0 = -self.ref.L
        ys = y1 - np.arange(int((y1 - y0) / step)) * step
        if cut is not None and cut[0] == "y":
            ys = ys[:14]
        Y, I = np.meshgrid(ys, np.arange(NOTO_CELLS), indexing="ij")
        reach, plate, rod = d.noto_stage(Y)
        k = self.pitch / PITCH
        n = NOTO_CELLS
        x0 = np.zeros_like(Y)
        zb = d.epi_bot(x0, Y)
        zlow = d.low_top(x0, Y) - T_LOW / 2
        ang = 2 * np.pi * I / (n - 1) + 0.4 * (np.arange(len(ys)) % 2)[:, None]
        r_in = NOTO_R * 0.64 * k
        centre = I == n - 1
        # strand: small flattened cluster under the epiblast
        sx = np.where(centre, 0, 0.085 * k * np.cos(ang))
        sz = zb - 0.06 + np.where(centre, 0, 0.02 * np.sin(ang))
        # plate: a row; order chosen so the ends roll in to become the ring (middle cell of the row = dorsal, ends stay on the endoderm and meet ventrally)
        order = np.array([3, 4, 5, 6, 0, 1, 2])[I] if n == 7 else I
        pos = (order - (n - 1) / 2) * 0.105 * k
        narrow = (0.45 + 0.55 * smooth(plate)) * d.taper(Y)
        pos = pos * narrow                           # the plate tapers into the strand
        px, pz = pos, np.maximum(zlow, zb - 0.085 * k)                     # seated against the ectoderm
        # S15P + S15F (cross cuts): the flat plate is part of the endoderm's roof - tall cells, ectoderm to endoderm base; they lift clear of the
        # endoderm, then shorten gradually onto the rolling path (pf 1 -> 0)
        pf = d.plate_fill(Y, cells=True)
        span = np.maximum(0.0, d.sheet_t(x0, Y) + T_LOW * d.rim(x0, Y) * (1 - smooth(rod / PLATE_LIFT)) + 0.006)
        a2 = np.pi / 2 - (order - (n - 1) / 2) * (2 * np.pi / n)
        rx, rz = r_in * 1.12 * np.cos(a2), zb - NOTO_R * k - 0.02 + r_in * 1.12 * np.sin(a2)
        x = sx + (px - sx) * plate
        z = sz + (pz - sz) * plate
        # folding: the plate arches dorsally, its edges still on the endoderm, until they meet below and the rod pinches off
        bend = np.clip(rod * 1.0, 0, 1)
        arc = (order - (n - 1) / 2) / ((n - 1) / 2) * np.pi * bend * 0.86
        R = 0.105 * k * (n - 1) / 2 / np.maximum(np.pi * bend * 0.86, 1e-3)
        cx, cz = R * np.sin(arc) * (narrow + (1 - narrow) * smooth(bend * 1.1)), R * np.cos(arc) - R
        lift = pz + (zb - 0.075 * k - pz) * smooth(bend * 1.6)
        roll_x, roll_z = cx, lift + cz
        f = smooth((bend - 0.75) / 0.25)
        roll_x, roll_z = roll_x * (1 - f) + rx * f, roll_z * (1 - f) + rz * f
        x = x * (1 - smooth(bend * 8)) + roll_x * smooth(bend * 8)
        z = z * (1 - smooth(bend * 8)) + roll_z * smooth(bend * 8)
        z = z + pf * ((zb - 0.004) - span / 2 - z)
        sc = np.sqrt(np.clip(reach, 0, 1))
        hz = (0.052 + 0.03 * plate * (1 - bend) + 0.012 * bend) * k * sc
        hz = hz + pf * (0.5 * span - hz) * (span > 0)                       # S15P: 0 outside a cross cut's flat plate
        rad = np.stack([0.062 * k * sc * (1 + 0.02 * plate) * (1 + PLATE_FILL_WIDE * pf), 0.078 * k * sc, hz], -1).reshape(-1, 3)
        # one more cell in the rod's centre: the rod is solid
        x = x * self.noto_look[0]
        rad = rad * np.array([self.noto_look[0], self.noto_look[0], 1.0])
        cen = np.stack([x, Y, z], -1).reshape(-1, 3)
        core = np.stack([np.zeros(len(ys)), ys + 0.02, (zb - NOTO_R * k - 0.02)[:, 0]], -1)
        rr = smooth((rod[:, 0] - 0.80) / 0.11) * sc[:, 0]      # grows only inside the closed rod: never a loose cell under the arch
        crad = np.stack([0.06 * k * rr, 0.078 * k * rr, 0.06 * k * rr], -1)
        cen, rad = np.vstack([cen, core]), np.vstack([rad, crad])
        cd = (0, 1, 0) if cut is not None and cut[0] == "y" else (1, 0, 0.2) if cut is not None else (0, 0, 1)
        v, f_, nuc = ball_cells(cen, np.maximum(rad, 1e-5), sub=2, cam_dir=cd)
        self.noto_faces = f_
        return v, nuc, None

    def faces(self, name):
        if name == "EpiCells":
            return self.epi.faces()
        if name == "MesoCells":
            f0 = self.meso[0]["f"].faces()
            return np.vstack([f0, self.meso[1]["f"].faces() + self.meso[0]["f"].nverts])
        if name in ("EndoCells", "HypoCells"):
            return self.low["endo" if name == "EndoCells" else "hypo"]["f"].faces()
        if name == "NotoCells":
            return self.noto_faces
        if name in ("Amnion", "YolkSac"):
            return self.mem["amnion" if name == "Amnion" else "yolk"].faces(self.now)
        return self.slabs


def selftest():
    import json
    from pathlib import Path
    root = Path(__file__).resolve().parents[2] / "content/E/scenes"
    bad = []
    ok = lambda n, c, i="": (print(("ok   " if c else "FAIL ") + n, i), bad.append(n) if not c else None)  # noqa: E731
    S4 = json.loads((root / "sc-E00.01.04.json").read_text(encoding="utf-8"))
    S5 = json.loads((root / "sc-E05.02.01.json").read_text(encoding="utf-8"))
    P = Params(S4)
    for day in (15, 15.5, 16, 17):
        d = Disc(P, day)
        x, y = np.meshgrid(np.linspace(-d.W, d.W, 41), np.linspace(-d.L, d.L, 41))
        i = d.margin(x, y) > 0.05
        ok(f"day {day}: layer order dorsal → ventral", bool((d.epi_top(x, y) > d.epi_bot(x, y))[i].all() and (d.epi_bot(x, y) > d.low_top(x, y))[i].all()))
        gap = (d.epi_bot(x, y) - d.low_top(x, y))[i]
        ok(f"day {day}: no gap without mesoderm (no false cavity)", bool((gap <= d.meso_t(x, y)[i] + 0.0061).all()))
    P5, worst = Params(S5, base=P), (0.0, "", 0.0)                  # G-Art r4: no value may snap where one scene file hands over to the other (day 17)
    for i in range(1500, 1800):
        p0, p1 = P5.at(i / 100), P5.at((i + 1) / 100)
        for k in set(p0) & set(p1) - {"day", "stage"}:
            worst = max(worst, (abs(p1[k] - p0[k]) / max(1.0, abs(p0[k])), k, i / 100))
    ok("no value jumps between days 15 and 18", worst[0] < 0.06, worst)
    for day in (15.2, 15.5, 15.8, 16, 16.4):                        # G-Sci r1: the endoderm is new cells - no shared volume with the hypoblast
        E = Embryo(P, [day], cut=("y", 0.0), sacs=False)
        B, p_ = E.build(day), PITCH * 1.12
        def spans(nm):
            f = E.low["endo" if nm == "EndoCells" else "hypo"]["f"]
            out_, off = [], 0
            for g in f.groups:
                n_, v_ = g["dx"].shape
                y_ = B[nm][0][off:off + n_ * v_, 1].reshape(n_, v_)
                if g is f.groups[0]:
                    out_ += [(a_, b_) for a_, b_ in zip(y_.min(1), y_.max(1)) if b_ - a_ > 0.3 * p_]
                off += n_ * v_
            return out_
        over = max([min(b1, b2) - max(a1, a2) for a1, b1 in spans("EndoCells") for a2, b2 in spans("HypoCells")] or [0])
        ok(f"day {day}: endoderm and hypoblast cells share no volume", over < 0.12 * p_, f"overlap {over:.3f}")
    S5p = Params(S5, base=P)
    for k_ in (k_ for k_ in S5["days"] if S4["days"][0]["day"] <= k_["day"] <= S4["days"][-1]["day"]):   # D16: the files agree on every shared day (no blend at day 17)
        a_, b_ = P.at(k_["day"]), Params(S5).at(k_["day"], raw=True)
        diff_ = [q_ for q_ in a_ if q_ != "day" and q_ in b_ and a_[q_] != b_[q_]]
        ok(f"day {k_['day']}: sc-E00.01.04 and sc-E05.02.01 agree", not diff_, diff_)
    ok("day 16 is one state in every shot (N12)", all(S5p.at(16)[q_] == P.at(16)[q_] for q_ in ("stage", "size_mm", "meso", "endo", "tip_frac", "length_units")))
    E = Embryo(S5p, [16.5, 18], cut=("x", 0.5), sacs=False)
    st_ = np.array([[float(q_[0]) for q_ in E.disc(x_).noto_stage(np.zeros(1))] for x_ in np.linspace(16.5, 18, 61)])
    ok("notochord at one place: strand, plate, rod, in that order and never backwards", bool((np.diff(st_, axis=0) > -0.02).all() and (st_[:, 1] <= st_[:, 0] + 1e-9).all() and (st_[:, 2] <= st_[:, 1] + 1e-9).all()))
    E = Embryo(S5p, [16.5, 17.3], cut=("x", 0.5), sacs=False)
    for x_ in (16.56, 16.62, 16.67, 16.72, 16.8, 16.9, 17.0, 17.1, 17.22):                  # G-Sci r2: no mesoderm between the plate and the ectoderm
        B, d = E.build(x_), E.disc(x_)
        v_ = B["MesoCells"][0]
        spread = np.abs(v_[np.abs(v_[:, 1] - E.cut0[1]) < 0.4 * PITCH, 0])
        spread = spread if len(spread) else np.array([9.0])                                 # no mesoderm cell here yet
        core_ = min(np.abs(B[q_][0][np.abs(B[q_][0][:, 1] - E.cut0[1]) < PITCH, 0]).min() for q_ in ("Meso", "MesoR"))
        need = float(E.axial_half(d, np.zeros(1))[0])
        ok(f"day {x_}: mesoderm stays beside the notochord", min(spread.min(), core_) > need - 0.04, f"{min(spread.min(), core_):.3f} > {need - 0.04:.3f}")
    d15, d17 = Disc(P, 15), Disc(P, 17)
    for nm, cut in (("from above", None), ("lengthwise cut", ("y", 0.0)), ("cross cut", ("x", -0.3))):
        E = Embryo(P, [15], cut=cut, sacs=False, top_view=cut is None)
        B = E.build(15)
        zs = lambda n: B[n][0].reshape(2, -1, 3)  # noqa: E731
        m, host = zs("Meso"), zs("Hypo" if cut is None else "Epi")
        ok(f"day 15 {nm}: no mesoderm core showing", bool(np.ptp(m[:, :, 2], axis=0).max() < 1e-6 and np.abs(m[..., 0]).max() <= np.abs(host[..., 0]).max() + 1e-6
                                                          and m[..., 1].max() <= host[..., 1].max() + 1e-6 and m[..., 1].min() >= host[..., 1].min() - 1e-6))
    ok("day 15 = two layers (no mesoderm)", float(d15.meso_t(np.array(0.0), np.array(d15.y0 + 0.2))) == 0)
    ok("day 17 = three layers at the S13 cut", float(d17.meso_t(np.array(0.4), np.array(-0.3 * d17.L))) > 0.9 * T_MESO)
    ok("the streak is a groove, not a ridge", float(d17.groove(np.array(0.0), np.array(-1.0))) < -0.1)
    ok("size matches the scene keys", abs(2 * d15.L * 0.1 - 0.2) < 1e-9 and abs(2 * d17.L * 0.1 - 0.4) < 1e-9)
    R = json.loads((root.parent / "episodes/S1E01/render.json").read_text(encoding="utf-8")) if (root.parent / "episodes/S1E01/render.json").exists() else None
    if R:
        tm = R["trace"]["t-meso"]
        for day in np.linspace(15.94, 17, 12):
            d = Disc(P, float(day))
            p, _ = d.trace(tm)
            q = float(d.q(np.array(p[0]), np.array(p[1])))
            ok(f"N4 marked cell inside the mesoderm sheet, day {day:.2f}", q < d.s_meso * 1.34 - 0.1, f"q {q:.2f} < {d.s_meso * 1.34 - 0.1:.2f}")
    if R:                                                            # S15P: the plate fill is the only new input; at 0 the arithmetic is the old one exactly
        live, s15, seen = [], [], set()
        for sid, sp in R["shots"].items():
            for g in sp.get("segs", []):
                if g.get("adult") or "day" not in g:
                    continue
                if not g.get("cut") or g["cut"][0] != "x":           # top views + lengthwise cuts: face_y is None, so the fill is 0 by construction (plate_fill)
                    continue
                key = json.dumps([g.get(k_) for k_ in ("scene", "cut", "day", "pitch", "noto_look")])
                if key in seen:
                    continue
                seen.add(key)
                v = g["day"]                                         # built as shots.py embryo_seg() builds it (pitch, noto_look)
                ds = [float(v)] if isinstance(v, (int, float)) else [float(k_[1]) for k_ in v] if isinstance(v[0], list) else [float(k_) for k_ in v]
                Pg = Params(S4) if g.get("scene", "sc-E00.01.04") == "sc-E00.01.04" else Params(json.loads((root / f"{g['scene']}.json").read_text(encoding="utf-8")), base=Params(S4))
                Eg = Embryo(Pg, ds, cut=tuple(g["cut"]), sacs=False, pitch=g.get("pitch", PITCH))
                Eg.noto_look = tuple(g.get("noto_look", (1.0, 1.0)))
                for day in sorted(set(np.linspace(min(ds), max(ds), 121).tolist()) | set(ds)):   # eased day tracks stay inside their keys
                    dg = Eg.disc(day)
                    yy = np.linspace(-dg.L, dg.L, 81)
                    f = max(float(dg.plate_fill(yy).max()), float(dg.plate_fill(yy, cells=True).max()))
                    (s15 if sid.split("_")[0] == "S15" else live).append((f, sid, round(day, 3)))
        ok("S15P: every other shot's geometry is untouched (plate fill exactly 0 at every day)", all(f == 0 for f, *_ in live), [x for x in live if x[0]][:3])
        on = [d_ for f, _, d_ in s15 if f > 0]
        ok("S15P: S15 changes only from the plate stage until the rod has formed (days 16.5-17.22)", bool(on) and min(on) >= 16.5 and max(on) < 17.22, (min(on), max(on)) if on else None)
    E = Embryo(S5p, [16.56, 17.22], cut=("x", 0.5), sacs=False)                                # S15P G-Art MUST (D16): no wedges, no hole under the rolling plate
    for x_ in (16.56, 16.6, 16.62, 16.65, 16.68, 16.72, 16.8, 16.9, 17.0, 17.1, 17.22):
        d = E.disc(x_)
        fy = np.full(1, d.face_y)
        x0_ = max(0.35, float(d.arch_half(d.noto_stage(fy)[2])[0]) + PLATE_FILL_SLOT + 0.05)
        xs = np.linspace(x0_, x0_ + 0.25, 6)                          # beside the plate and its slot, inside the sheet's own thinning towards the disc edge
        drop = d.epi_bot(xs, np.full_like(xs, d.face_y)) - d.low_top(xs, np.full_like(xs, d.face_y))
        own = d.sheet_t(xs, np.full_like(xs, d.face_y)) + 0.006          # S15F: against the sheet's own depth there (it thins by itself towards the disc edge)
        ok(f"S15P day {x_}: endoderm level beside the plate (depth >= 90 % of the sheet's own)", bool((drop >= 0.9 * own).all()), f"worst {(drop / own).min():.3f}")
        if d.plate_fill(fy, cells=True)[0] > 0.9:
            mid = float(d.epi_bot(np.zeros(1), fy)[0] - d.low_top(np.zeros(1), fy)[0])
            ok(f"S15P day {x_}: flat plate spans the sheet (midline depth >= 90 %)", mid >= 0.9 * float(drop.max()), f"{mid:.3f}")
        v_ = E.build(x_)["NotoCells"][0]
        bot = float(v_[np.abs(v_[:, 1] - d.face_y) < 0.1, 2].min())
        gap_ = float(d.low_top(np.zeros(1), fy)[0]) - bot
        ok(f"S15P day {x_}: endoderm meets the notochord's base, never cuts into it (once the opening has shut)", -0.02 <= gap_ <= 0.035 if d.plate_fill(fy, cells=True)[0] < 0.3 else True, f"overlap {gap_:.3f}")
    if R:                                                            # S15F G-Art: walk S15 frame by frame while the plate folds (every length of the shot scales the same way)
        keys, nf = R["shots"]["S15"]["segs"][0]["day"], 404
        prev, step, hole, rows, tall = None, 0.0, -1.0, 9.0, []
        for f_ in range(196, 262):
            d = E.disc(float(np.interp((f_ - 1) / (nf - 1), [k_[0] for k_ in keys], [k_[1] for k_ in keys])))
            fy = np.full(1, d.face_y)
            half = float(d.arch_half(d.noto_stage(fy)[2])[0])
            v_, _, _ = E.notochord(d)
            v_ = v_[np.abs(v_[:, 1] - d.face_y) < 0.08]
            mid_ = v_[np.abs(v_[:, 0]) < 0.05, 2]                     # the middle cell on the cut face
            xs = np.linspace(0, half + 0.5, 60)
            yy = np.full_like(xs, d.face_y)
            now = np.concatenate([d.low_top(xs, yy), d.low_bot(xs, yy), [mid_.max(), mid_.min()]])
            step = max(step, float(np.abs(now - prev).max())) if prev is not None else step
            prev = now
            if float(d.noto_stage(fy)[2][0]) < 0.3:                   # its lowest cells sit on the endoderm all along (the middle may arch)
                hole = max(hole, float(v_[:, 2].min() - d.low_top(np.zeros(1), fy)[0]))
            out_ = np.linspace(half + 0.10, half + 0.40, 12)
            rows = min(rows, float(d.meso_t(out_, np.full_like(out_, d.face_y)).min()) / T_MESO)
            tall.append(float(mid_.max() - mid_.min()))
        t_ = np.array(tall)
        n_ = int(((t_ < 0.9 * t_[0]) & (t_ > t_.min() + 0.1 * (t_[0] - t_.min()))).sum())
        ok("S15F: no part of the plate or endoderm moves more than 0.03 per frame", step <= 0.03, f"{step:.3f}")
        ok("S15F: the rolling plate stays seated on the endoderm (no slit)", hole <= 0.012, f"{hole:.3f}")
        ok("S15F: the mesoderm stays two rows deep beside the plate", rows >= 0.80, f"{rows:.2f} of full")
        ok("S15F: the plate's cells take at least 0.5 s to shorten", n_ >= 15, f"{n_} frames")
    P5 = Params(S5)
    for day, what in ((16, "strand"), (17, "plate + rod"), (18, "rod")):
        d = Disc(P5, day)
        y = np.array([d.tip + 0.8 * (PRECHORDAL_AT * 2 * d.L - d.L - d.tip)])
        ok(f"notochord day {day} cranial = {what}", {16: d.noto_stage(y)[1][0] < 0.1, 17: d.noto_stage(y)[2][0] > 0.5, 18: d.noto_stage(y)[2][0] > 0.9}[day])
    e = Embryo(P, [17], cut=("x", -0.3))
    b = e.build(17)
    for n, (v, nuc, _) in b.items():
        f = e.faces(n)
        ok(f"mesh {n}", f.max() < len(v) and np.isfinite(v).all(), f"{len(v)} verts {len(f)} faces")
    print("FAILED: " + ", ".join(bad) if bad else "selftest PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    import sys
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    print(__doc__ or "python tools/look-dev/disc.py --selftest")
