#!/usr/bin/env python3
"""Label overlay compositor (R1F; visual-style §1, §10–§15; D-107, D-119; docs/episode-spec.md §5 overlay.json). Engine-agnostic
(D-111 a): it reads rendered PNG frames + the label anchors the shot's own renderer wrote (tools/look-dev/shots.py → anchors.json:
per frame the named points in 0–1 frame space, the subject box, day, stage, size, px per scene unit) and draws on top, in 2D:
  labels    1–3 words + a token chip (colour + pattern, H5) + a leader line to a 6 px dot that tracks the anchor every frame; fade in
            0.3 s at the spoken word (−0.1 s; `lead` shots −0.3 s), dwell ≥ 1.5 s Lesson / 1.0 s Short; Short: out when the voice moves
            on; Lesson: leader + chip dim when the line ends, the text stays to the end of the idea (carried across a cut as a new entry
            with `carry_of`); a label the shot sheet lists but the voice named in an EARLIER shot (an end hold, the payoff) shows for the
            whole shot as a recall (`carry_of` + `recall`, no new onset); ≤ 3 at once (Short) / ≤ 6 (Lesson), the oldest leaves. Placed outside the subject's box, near edge ≤ 12 %
            of the short side from the dot, inside the label band (bands.json), clear of the other labels + leaders; when no place is
            outside the subject, it sits on it with `ctx_ok` and a warning (playbook §6b.2).
            Dot (SPM, 19 Dec 2026): a dot left outside the subject's box is a warning (MM2 fails it); in a shot whose render.json sets
            overlay.anchor for the label, an anchor inside the box wins over one outside it (opt-in, so passed shots keep their places).
            render.json shots.<id>.overlay.anchor {"Mesoderm": ["cell>mesoderm"]} sets a label's anchors for that shot; "A>B" is a rim
            anchor: on A's side of the subject box edge, toward B (RIM_AT). SS4: the dot on our ringed cell's rim toward the meso sheet
            (our cell is a mesoderm cell by then), so the text stays off the cell (G-Art r1). SS4A (20 Dec 2026): an A with a RIM_R
            radius (the marked cell) puts the dot on A's OWN rim (RIM_ON × radius × px_per_unit, per frame), not a share of the box;
            the text never covers A's disc (placement, and a per-frame check) and covers as little of its accent ring as it can.
            LOB (22 Dec 2026, overlay-only data in render.json shots.<id>.overlay — never in the look key): DERIVED anchors made here per
            frame (streak_tail, node_vis, meso_top/up, hypoblast_in, streak_far, cell_dn, cell>rim; R1b first wrote them into anchors.json),
            fixed `points`, `add` {cut: [labels]} (S23's reveal), `ring_clear` [labels] (text off our cell's accent ring), `no_carry` [labels] (never carried in: S23's answer waits for its reveal word), `drop` [labels] (left out of the cut), `reserve` [boxes] (text stays off: a ring measured on the frames), `gaps` [shares] (leader gaps tried), `clear_of_cell` [labels] + `ring_gap` (text off our cell and its ring, with a gap), `corner_fade` [part/stamp/title] (S10C, D-145: those corner strings fade together while our cell's ring passes under them → strings[].hide), `structure`
            {cut: {label: box | "disc"}} (the labelled structure's box for MM2 when the renderer's subject box is only the middle of a
            close-up), and `<cut>` {…} overrides for one cut. Lesson labels keep TAG_CLEAR off the stamp/bar/tag row; strings are live by
            frame (half a frame each side) and an idea title starting < EDGE_TITLE from a cut starts on the cut (no blinks).
  strings   day/stage stamp (from the anchors, so a count-back shows; "Adult" on the adult shot; render.json overlay.stamps {shot: "text"}
            only where the picture has no age, V06 23 Dec 2026), scale bar ("0.1 mm"), one honesty
            tag per shot (render.json overlay.tag, else the shot sheet's tag/tag_also by the §15 order), media tag on non-3D shots,
            Lesson idea title (top-left; "Clinical link" on clinical shots; none on host shots), Part chip (render.json overlay.part),
            legend chip (render.json shot overlay.legend, segment mode only).
  rings     accent-ring spans from render.json (`ring`), for render_check MM6. The renderer draws its own (cell, node, streak, entry, caudal);
            a ring named after an anchor in RINGS (or render.json overlay.rings {"anchor": radius in scene units}) is drawn HERE, tracking it.
In : <render>/<cut>-mix.json (final line starts), <render>/timings.json (final words), <shots>/shots-log.json + frames/<shot>/*.png
     (+ anchors.json), content/E/episodes/<ep>/script.json + shots.json + render.json.
Out: <render>/overlay.json (spec §5) and <render>/shots-ov/clips/<shot>.mp4 + shots-ov/shots-log.json — hand that log to renditions.py
     (--shots-log <render>/shots-ov/shots-log.json). --preview: overlay.json + stills only (no clips). --stills: also one PNG per label at
     full opacity + one per shot (<render>/overlay-stills/) for G-Art. Resumable: a clip with the same overlay hash is skipped.
Usage: python tools/episode/overlay.py --cut lesson --render <render folder> [--shots <render>/shots] [--episode S1E01] [--only S13,S14]
         [--stills] [--preview] [--force] [--debug] [--dry-run]
       python tools/episode/overlay.py --selftest
Exit 1 on any error (a label that can't be placed, a dwell under the limit, a missing anchor at the label's start …).
An episode adds its own labels in render.json: overlay.labels {"text": [[anchor keys], [colour tokens]]} + words {"text": regex}.
EDIT: LABELS, TERM, STYLE, TIMING, TAG_ORDER below; bands in bands.json."""
import json, math, os, re, subprocess, sys, time
from pathlib import Path
import rtools as R

sys.path.insert(0, str(R.REPO / "tools/look-dev"))
import shots as SH  # noqa: E402  (WORD: label → spoken word; PATTERN; scene tokens — one source with the renderer)
import disc as D  # noqa: E402  (MARKED_R: the marked cell's radius, for its rim anchor — SS4A)

BANDS = R.jload(R.HERE / "bands.json")
TOK = {**SH.S.TOKENS_ALL}
PAT = {**SH.PATTERN, "ctx": None, "accent": None, "noto": "diag"}
# EDIT: label text → (anchor names in anchors.json, first that exists wins per side; chip tokens). N2 colour key.
LABELS = {"Germ layers": (["mesoderm", "mesoderm_b"], ["ecto", "meso", "endo"]), "Epiblast": (["epiblast", "epiblast_b"], ["epi"]),
          "Hypoblast": (["hypoblast", "hypoblast_b"], ["hypo"]), "Ectoderm": (["epiblast", "epiblast_b"], ["ecto"]),
          "Mesoderm": (["mesoderm", "mesoderm_b"], ["meso"]), "Endoderm": (["endoderm", "endoderm_b"], ["endo"]),
          "Primitive streak": (["streak"], ["ctx"]), "Primitive node": (["node"], ["ctx"]), "Notochord": (["notochord"], ["noto"]),
          "Marked cell": (["cell"], ["accent"]), "Nucleus pulposus": (["nucleus"], ["noto"]),
          "Sacrococcygeal teratoma": (["teratoma"], ["ctx"])}   # S21 diagram: its renderer writes the anchor
# EDIT (S1 scripts commit, 28 Dec 2026): `ring` names this tool draws itself → radius in scene units (× px_per_unit = px, so it scales with the
# camera). The renderer only writes the anchor. s9-lower-edge: S1E11 S14 + SS5, 0.30 as in its animatic. More per episode: render.json overlay.rings
RINGS = {"s9-lower-edge": 0.30}
RINGS_3D = ("cell", "node", "streak", "entry", "caudal")   # drawn in the frames by tools/look-dev/shots.py: never here
RING_W = {"ring": 5, "halo": 9, "halo_rgb": (255, 240, 245)}   # EDIT: px at 1080 (halo under the plum ring: ≥ 3:1 on any tissue, visual-style §3)
TERM = {}                       # EDIT: label text → GLOSSARY term when it is not the text lower-cased
FONT = R.REPO / "assets/fonts/atkinson-hyperlegible-next-latin-wght.woff2"   # EDIT: OFL, in the app already (titles: Josefin/Inter not yet in the registry)
FALLBACK_CHARS = "≈"            # EDIT: characters FONT has no glyph for; drawn from FALLBACK_FONT (Inter Bold, OFL, registry T36: on the laptop, not in the repo)
FALLBACK_FONT = "apps/fonts/Inter-Bold.ttf"     # under Studio home (STUDIO_HOME, or the first parent folder that has it)
# EDIT: sizes in px at 1080 (Lesson: frame height; Short: frame width) — visual-style §1, §3, §12, §13, §15
STYLE = {"label_cap": {"lesson": 32, "short": 40}, "title_cap": 48, "part_cap": 32, "tag_cap": 32, "stamp_cap": 32, "leader": 2, "leader_720": 3,
         "dot": 6, "pad": 0.45, "scrim": (16, 16, 16, 196), "text": (245, 245, 245, 255), "edge": (16, 16, 16, 255), "dim": 0.4}
# EDIT: timing (s) — D-107 / visual-style §12
TIMING = {"fade": 0.3, "lead": 0.1, "lead_early": 0.3, "dwell": {"lesson": 1.5, "general": 1.5, "short": 1.0}, "after_line": 0.3,
          "max_on": {"lesson": 6, "general": 6, "short": 3}}
RIM_AT = 0.8                    # EDIT: a rim anchor "A>B" whose A has no RIM_R entry sits this share of the way from A to where A→B leaves the subject box (SPM, G-Art r1)
# EDIT (SS4A, 20 Dec 2026): anchor → its own radius in scene units. A sphere shows as a circle of radius r × px_per_unit (anchors.json, per
# frame), so "A>B" sits ON A's own rim toward B, not a share of the subject box (RIM_AT put SS4's dot on the ring: R1b G-Art FAIL x2).
RIM_R = {"cell": D.MARKED_R}    # the marked cell (tools/look-dev/disc.py; shots.py free_cell)
RIM_ON = 0.95                   # EDIT: share of that radius for the dot — just inside A's edge, so it reads as on the cell, not on the ring
RIM_TURN = (0, 15, -15, 30, -30, 45, -45, 60, -60, 75, -75, 90, -90)   # EDIT: degrees the rim dot may turn off the A→B line when no place
#   fits at 0 (key "A>B@-15"); the smallest turn with a place wins. SS4: toward the sheet the 397 px text has no room before the action rail
RING_OUT = 1.84                 # EDIT: outer edge of the accent ring around A, in A's radii (shots.py ring 1.62 × MARKED_R + halo; frame 181 of SS4)
DIST = 0.12                     # near edge ≤ 12 % of the short side from the dot (MM2; render_check.DIST)
TAG_ORDER = ["Not to scale", "Exaggerated for clarity", "Time compressed", "Simplified", "Colours illustrative"]   # §15
MEDIA = {"diagram": "Diagram"}  # EDIT: shot kind → media tag (§13); 3D and host need none
BARS_MM = [0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50]
TAG_CLEAR = 0.015               # EDIT (LOB, 22 Dec 2026): a Lesson label keeps this share of the frame height clear of the stamp/scale-bar/tag row
#   (the row is reserved as it is drawn: the tag sits right of the bar, past stack_block; R1b G-Art r3: S09 Endoderm chip 2-3 px above the tag)
TAG_CLEAR_CUTS = ("lesson",)    # EDIT: cuts that keep it. Not General yet: its published S02f streak chip overlaps the tag by ~38 x 17 px and with the
#   rule its Hypoblast finds no place — fix that in a General v02 (re-place S02f), then add "general" here
EDGE_TITLE = 0.1                # EDIT (LOB): an idea boundary this close (s) to a cut moves onto the cut, so the title never blinks off there
RING_SAMPLES = 9                # EDIT (LOB): frames sampled over a label's time for render.json overlay.ring_clear (the cell moves under its ring)
STAMP_EDGE_S = 0.25             # EDIT: a day/stage stamp run this short at a shot's first/last frames folds into its neighbour (the cut's state)
LESSON = ("lesson", "general")
# EDIT (S10C, 23 Dec 2026, R1b.q8 = B, D-145): render.json overlay.corner_fade [slots] — those corner strings fade out together while our
# cell's accent ring comes within CORNER_GAP px (at 1080) of any of them, and back in after it leaves (Lesson S10: the camera carries the
# ring under the Part chip, then the stamp). The windows go into overlay.json strings[].hide; a stamp may hide ≤ CORNER_MAX_S and only
# where its text stays the same (B2, D-145).
CORNER_SLOTS = ("part", "stamp", "title")
CORNER_GAP = 12                 # EDIT: px at 1080 of clear space kept between the ring's outer edge (RING_OUT) and the chip
CORNER_MERGE_S = 0.6            # EDIT: hide windows closer than this merge (one fade, never a flicker; H5 ≤ 3 flashes/s)
CORNER_MAX_S = 3.0              # EDIT: longest hide (B2: the day stamp is off screen no longer than this)
STAMP_TAIL_CUTS = ("lesson",)      # EDIT (LOB r3): cuts whose last stamp runs under STAMP_EDGE_S fold back (General: v02 follow-up, keeps its gated frames)


# ----------------------------------------------------------------------------------------------------------------- geometry
def box_dist(pt, b):
    dx = max(b[0] - pt[0], 0, pt[0] - b[2]); dy = max(b[1] - pt[1], 0, pt[1] - b[3])
    return math.hypot(dx, dy)


def rim_point(a, b, box, at=RIM_AT, r_px=None, size=None, turn=0):
    """Rim anchor 'A>B' (0–1 frame space): from A toward B, `at` of the way to where that ray leaves the subject box; with r_px (A's
    radius on screen, px) and size (W, H): on A's own rim instead, RIM_ON × r_px from A, the A→B direction turned `turn` degrees on
    screen (SS4A; LOB: A may be outside the box). Box share with A outside the box, or B on A → None (the label then has no such anchor: an error, never a silent fallback)."""
    if not (r_px and size) and (box is None or not (box[0] <= a[0] <= box[2] and box[1] <= a[1] <= box[3])):
        return None    # (LOB: an own-rim dot needs no box — S08's cell is outside the subject box for 145 of 319 frames)
    dx, dy = b[0] - a[0], b[1] - a[1]
    if r_px and size:
        vx, vy = dx * size[0], dy * size[1]; n = math.hypot(vx, vy)
        if n == 0:
            return None
        c, s_ = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        k = r_px * RIM_ON / n
        return [round(a[0] + (vx * c - vy * s_) * k / size[0], 4), round(a[1] + (vx * s_ + vy * c) * k / size[1], 4)]
    ts = [(box[2] - a[0]) / dx if dx > 0 else (box[0] - a[0]) / dx if dx < 0 else math.inf,
          (box[3] - a[1]) / dy if dy > 0 else (box[1] - a[1]) / dy if dy < 0 else math.inf]
    t = min(ts)
    if not math.isfinite(t):
        return None
    return [round(a[0] + dx * t * at, 4), round(a[1] + dy * t * at, 4)]


def rim_disc(key, fr, W, H):
    """A rim anchor's own disc on one frame → (centre px, radius px), or None (no RIM_R entry, no px_per_unit, A missing)."""
    if not key or ">" not in key:
        return None
    a_ = key.split(">", 1)[0]; p = ((fr or {}).get("anchors") or {}).get(a_); ppu = (fr or {}).get("px_per_unit")
    if a_ not in RIM_R or not p or not ppu:
        return None
    return [p[0] * W, p[1] * H], RIM_R[a_] * ppu


def ring_cover(b, disc):
    """share of box b inside the accent ring's outer edge around a rim anchor's disc (sampled 8 × 4; the cell itself is kept out)"""
    (cx, cy), r = disc; R_ = r * RING_OUT
    pts = [(b[0] + (b[2] - b[0]) * (i + 0.5) / 8, b[1] + (b[3] - b[1]) * (j + 0.5) / 4) for i in range(8) for j in range(4)]
    return round(sum(math.hypot(x - cx, y - cy) <= R_ for x, y in pts) / len(pts), 2)


def derive_anchors(frames, keys, size=None):
    """Add rim anchors ('cell>mesoderm') named in render.json overlay.anchor to every frame, in place. size = anchors.json size [W, H]:
    an A with a RIM_R radius then gets its dot on its own rim (SS4A), plus one key per RIM_TURN ("A>B@-15"); else (or no size) the
    RIM_AT box share."""
    for k in {k.split("@", 1)[0] for k in keys if ">" in k}:
        a_, b_ = k.split(">", 1)
        for fr in frames.values():
            A = fr.get("anchors") or {}
            if a_ in A and b_ in A:
                r_px = RIM_R[a_] * fr["px_per_unit"] if size and a_ in RIM_R and fr.get("px_per_unit") else None
                for t in (RIM_TURN if r_px else (0,)):
                    p = rim_point(A[a_], A[b_], fr.get("bbox"), r_px=r_px, size=size, turn=t)
                    if p:
                        A[k + (f"@{t}" if t else "")] = p
    return frames


# ------------------------------------------------------------------------------------------------------- derived anchors (LOB)
# EDIT (Bio · Fix · Lesson labels + overlay blink, 22 Dec 2026): points the renderer does not write, made HERE from its anchors on every frame.
# R1b first wrote them into the shots' anchors.json by hand (Studio home tools/r1b/asmL.py + links.py); now a shot asks for one by naming it in
# render.json shots.<id>.overlay.anchor (or as the B of a rim key "cell>cell_dn"), and a still camera's measured point comes from
# overlay.points {"name": [x, y]}. Neither is in the look key (lookkey.py drops `overlay`), so no frame is re-rendered. A value already in
# anchors.json is replaced by the one made here (same formula: General's R1b points come out identical). Each fn(frames sorted, size) fills
# its name in place; a `sticky` one, once gone, stays gone (its label hides for the rest of the shot instead of jumping back).
def _streak_tail(seq, size):
    """S06/S02f: on the groove, 60 % from the streak point down to the subject box's bottom (G-Learn 21 Dec: the text covered the tail)"""
    for fr in seq:
        A, b = fr.get("anchors") or {}, fr.get("bbox")
        if A.get("streak") and b:
            s = A["streak"]; A["streak_tail"] = [s[0], round(s[1] + .6 * (b[3] - s[1]), 4)]


def _node_vis(seq, size):
    """S02d (Lesson cam): the node, lowered just under the title band (y ≥ 0.24) so its dot shows on the disc, not under the title"""
    for fr in seq:
        A = fr.get("anchors") or {}
        if A.get("node"):
            A["node_vis"] = [A["node"][0], max(A["node"][1], 0.24)]


def _meso_share(name, q):
    def f(seq, size):
        """S11: the orange mesoderm strip seen through the endoderm — `q` of the way from the node to the streak point"""
        for fr in seq:
            A = fr.get("anchors") or {}
            if A.get("node") and A.get("streak"):
                A[name] = [round(A["node"][0] + q * (A["streak"][0] - A["node"][0]), 4), round(A["node"][1] + q * (A["streak"][1] - A["node"][1]), 4)]
    return f


def _hypoblast_in(seq, size):
    """S09 (Lesson cam): halfway from the endoderm anchor to the (off-screen) hypoblast anchor while that point is inside the frame
    (3 % margin); sticky: from the first frame it is not, the label hides"""
    gone = False
    for fr in seq:
        A = fr.get("anchors") or {}; e = A.get("endoderm") or A.get("endoderm_b"); h = A.get("hypoblast")
        if gone or not (e and h):
            continue
        p = [e[0] + .5 * (h[0] - e[0]), e[1] + .5 * (h[1] - e[1])]
        if 0.03 < p[0] < 0.96 and 0.03 < p[1] < 0.97:
            A["hypoblast_in"] = [round(p[0], 4), round(p[1], 4)]
        else:
            gone = True


STREAK_FAR = (38, 221, 94, 22, 14)   # EDIT: px left of the streak point; the r2 chip box half-width, top, bottom above its dot; ring clearance


def _streak_far(seq, size):
    """S08: the streak point 38 px left while a chip above it stays 14 px clear of our ring (RING ≈ 1.85 × MARKED_R); sticky: from the
    frame it would not (our cell reaches the streak), the label hides (G-Sci r2 option)"""
    W, H = size; L, hw, top, bot, gap = STREAK_FAR; near = False
    for fr in seq:
        A = fr.get("anchors") or {}; s, c = A.get("streak"), A.get("cell")
        if not (s and c) or near:
            continue
        dx, dy = s[0] * W - L, s[1] * H; cx, cy = c[0] * W, c[1] * H; rr = 1.85 * D.MARKED_R * (fr.get("px_per_unit") or 0)
        bx = min(max(cx, dx - hw), dx + hw); by = min(max(cy, dy - top), dy - bot)
        if math.hypot(cx - bx, cy - by) > rr + gap:
            A["streak_far"] = [round(dx / W, 4), s[1]]
        else:
            near = True


def _cell_dn(seq, size):
    """a point straight below the marked cell on screen: the B of the rim key "cell>cell_dn" (its dot on the cell's lower rim, turnable)"""
    for fr in seq:
        A = fr.get("anchors") or {}
        if A.get("cell"):
            A["cell_dn"] = [A["cell"][0], round(A["cell"][1] + 0.25, 4)]


def _cell_rim(seq, size):
    """General S08: our cell's own right rim (0.95 × its radius) — R1b links.py, kept to the digit so General's dots do not move"""
    W = size[0]
    for fr in seq:
        A = fr.get("anchors") or {}
        if A.get("cell") and fr.get("px_per_unit"):
            A["cell>rim"] = [round(A["cell"][0] + 95.8 / 876.3 * fr["px_per_unit"] / W, 4), A["cell"][1]]


DERIVED = {"streak_tail": _streak_tail, "node_vis": _node_vis, "meso_top": _meso_share("meso_top", .25), "meso_up": _meso_share("meso_up", .5),
           "hypoblast_in": _hypoblast_in, "streak_far": _streak_far, "cell_dn": _cell_dn, "cell>rim": _cell_rim}


def derive_extra(frames, keys, size, points=None):
    """Fill the DERIVED anchors named in keys (also as the B of "A>B", turns dropped) and the fixed overlay.points, in place → names made"""
    want = set()
    for k in keys:
        k = k.split("@", 1)[0]; want.add(k)
        if ">" in k:
            want.add(k.split(">", 1)[1])
    seq = [frames[k] for k in sorted(frames)]
    made = []
    for name in sorted(want):
        if name in DERIVED:
            DERIVED[name](seq, size); made.append(name)
        elif name in (points or {}):
            for fr in seq:
                fr.setdefault("anchors", {})[name] = list(points[name])
            made.append(name)
    return made


def rim_turn(key):
    """degrees a rim key's dot is turned off its A→B line ("cell>mesoderm_b@-15" → 15); 0 for every other key"""
    return abs(int(key.rsplit("@", 1)[1])) if ">" in key and "@" in key else 0


def overlap(a, b, m=0.0):
    return a[0] < b[2] + m and b[0] < a[2] + m and a[1] < b[3] + m and b[1] < a[3] + m


def near_pt(pt, b):
    return [min(max(pt[0], b[0]), b[2]), min(max(pt[1], b[1]), b[3])]


def seg_hits_box(p, q, b):
    for k in range(33):
        x, y = p[0] + (q[0] - p[0]) * k / 32, p[1] + (q[1] - p[1]) * k / 32
        if b[0] < x < b[2] and b[1] < y < b[3]:
            return True
    return False


def seg_cross(p1, p2, q1, q2):
    o = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])  # noqa: E731
    return o(p1, p2, q1) * o(p1, p2, q2) < 0 and o(q1, q2, p1) * o(q1, q2, p2) < 0


def shift_in(b, reg):
    """move box b (not resize) so it sits inside region reg"""
    dx = max(reg[0] - b[0], 0) - max(b[2] - reg[2], 0); dy = max(reg[1] - b[1], 0) - max(b[3] - reg[3], 0)
    return [b[0] + dx, b[1] + dy, b[2] + dx, b[3] + dy]


# ------------------------------------------------------------------------------------------------------------------ drawing
def fallback_font():
    """→ path of the fallback font, or None (CI, or a laptop without apps/fonts)"""
    homes = [Path(os.environ["STUDIO_HOME"])] if os.environ.get("STUDIO_HOME") else list(R.REPO.parents)
    return next((h / FALLBACK_FONT for h in homes if (h / FALLBACK_FONT).exists()), None)


class Ink:
    """fonts + sizes for one frame size and cut"""
    def __init__(self, W, H, cut):
        from PIL import ImageFont
        self.W, self.H, self.cut = W, H, cut
        self.sc = (W if cut == "short" else H) / 1080.0
        self._f = {}
        ref = ImageFont.truetype(str(FONT), 200); ref.set_variation_by_name("Bold")
        b = ref.getbbox("H"); self.cap_ratio = (b[3] - b[1]) / 200
        ImageFont_ = ImageFont
        self._mk = lambda px: ImageFont_.truetype(str(FONT), px)

    def font(self, cap):
        px = max(8, round(cap * self.sc / self.cap_ratio))
        if px not in self._f:
            f = self._mk(px); f.set_variation_by_name("Bold"); self._f[px] = f
        return self._f[px]

    def mixed(self, text, cap):
        """None when FONT has every character (the usual case: drawn exactly as before), else [(run, font), …] with FALLBACK_CHARS in the
        fallback font, sized to the same cap height"""
        if not any(ch in FALLBACK_CHARS for ch in text):
            return None
        from PIL import ImageFont
        fp = fallback_font()
        if not fp:
            raise SystemExit(f"overlay: '{text}' needs {FALLBACK_FONT} under Studio home for '{FALLBACK_CHARS}' (Inter, OFL; tools/m1b-host/README.md §Setup 2)")
        main = self.font(cap); key = ("fallback", main.size)
        if key not in self._f:
            r = ImageFont.truetype(str(fp), 200).getbbox("H"); self._f[key] = ImageFont.truetype(str(fp), max(8, round(main.size * self.cap_ratio * 200 / (r[3] - r[1]))))
        runs = []
        for ch in text:
            f = self._f[key] if ch in FALLBACK_CHARS else main
            if runs and runs[-1][1] is f:
                runs[-1][0] += ch
            else:
                runs.append([ch, f])
        return runs

    def bbox(self, text, cap):
        """ink box of the text drawn at (0, 0), as font.getbbox; mixed runs share the main font's baseline"""
        runs = self.mixed(text, cap)
        if not runs:
            return self.font(cap).getbbox(text)
        asc = self.font(cap).getmetrics()[0]; x, bs = 0.0, []
        for t, f in runs:
            b = f.getbbox(t, anchor="ls"); bs.append((x + b[0], asc + b[1], x + b[2], asc + b[3])); x += f.getlength(t)
        return min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs)

    def draw(self, dr, xy, text, cap, fill):
        runs = self.mixed(text, cap)
        if not runs:
            dr.text(xy, text, font=self.font(cap), fill=fill); return
        x, y = xy[0], xy[1] + self.font(cap).getmetrics()[0]
        for t, f in runs:
            dr.text((x, y), t, font=f, fill=fill, anchor="ls"); x += f.getlength(t)

    def text_box(self, text, cap, chip=False):
        b = self.bbox(text, cap); c = cap * self.sc; pad = STYLE["pad"] * c
        w = (b[2] - b[0]) + 2 * pad + (1.6 * c if chip else 0); h = c + 2 * pad + 0.35 * c
        return w, h

    def line_w(self):
        return STYLE["leader_720"] if min(self.W, self.H) <= 720 else max(2, round(STYLE["leader"] * self.sc))


def chip(tile, x, y, s, toks, a):
    """token chip: colour + pattern (H5), drawn in its own square so the pattern never spills; the accent is a ring, never a fill (D-036)"""
    from PIL import Image, ImageColor, ImageDraw
    sq = Image.new("RGBA", (max(1, round(s)), max(1, round(s))), (0, 0, 0, 0)); dr = ImageDraw.Draw(sq); s = sq.size[0]; X, Y, x, y = x, y, 0, 0
    n = len(toks)
    for i, t in enumerate(toks):
        x0 = x + s * i / n; x1 = x + s * (i + 1) / n
        if t == "accent":
            r = ImageColor.getrgb(TOK["accent"])
            dr.ellipse([x + s * 0.12, y + s * 0.12, x + s * 0.88, y + s * 0.88], outline=r + (a,), width=max(2, round(s * 0.14)))
            continue
        r = ImageColor.getrgb(TOK.get(t, TOK["ctx"]))
        dr.rectangle([x0, y, x1, y + s], fill=r + (a,))
        p, st = PAT.get(t), max(3, s / 5)
        ink = (255, 255, 255, round(a * 0.55)) if sum(r) < 380 else (20, 20, 20, round(a * 0.45))
        k = 0.0
        while k < s + (x1 - x0):
            if p == "dots":
                for j in range(int(s / st)):
                    cx, cy = x0 + st / 2 + k, y + st / 2 + j * st
                    if cx < x1:
                        dr.ellipse([cx - st * 0.18, cy - st * 0.18, cx + st * 0.18, cy + st * 0.18], fill=ink)
            elif p == "diag":
                dr.line([(x0 + k, y + s), (x0 + k + s, y)], fill=ink, width=max(1, round(st * 0.25)))
            elif p == "horiz" and k < s:
                dr.line([(x0, y + k + st / 2), (x1, y + k + st / 2)], fill=ink, width=max(1, round(st * 0.25)))
            elif p == "vert" and k < x1 - x0:
                dr.line([(x0 + k + st / 2, y), (x0 + k + st / 2, y + s)], fill=ink, width=max(1, round(st * 0.25)))
            k += st
        dr.rectangle([x0, y, x1, y + s], outline=(16, 16, 16, a), width=1)
    tile.alpha_composite(sq, (round(X), round(Y)))


def draw_text_box(layer, ink, box, text, cap, alpha, toks=None, chip_alpha=1.0):
    from PIL import Image, ImageDraw
    if alpha <= 0.003:
        return
    c = cap * ink.sc; pad = STYLE["pad"] * c
    x0, y0, x1, y1 = [round(v) for v in box]
    tile = Image.new("RGBA", (max(1, x1 - x0), max(1, y1 - y0)), (0, 0, 0, 0)); dr = ImageDraw.Draw(tile)
    sc = STYLE["scrim"]; dr.rounded_rectangle([0, 0, x1 - x0 - 1, y1 - y0 - 1], radius=round(c * 0.3), fill=sc[:3] + (round(sc[3] * alpha),))
    tx = pad
    if toks:
        s = c * 1.15; chip(tile, pad, (y1 - y0 - s) / 2, s, toks, round(255 * alpha * chip_alpha)); tx = pad + 1.6 * c
    b = ink.bbox(text, cap)
    ink.draw(dr, (tx - b[0], (y1 - y0) / 2 - (b[1] + b[3]) / 2 + 0.05 * c), text, cap, STYLE["text"][:3] + (round(255 * alpha),))
    layer.alpha_composite(tile, (x0, y0))


def draw_leader(dr, ink, pts, dot, alpha):
    if alpha <= 0.003:
        return
    w = ink.line_w(); e = STYLE["edge"][:3] + (round(255 * alpha),); t = STYLE["text"][:3] + (round(255 * alpha),)
    if len(pts) > 1:
        dr.line([tuple(p) for p in pts], fill=e, width=w + 2); dr.line([tuple(p) for p in pts], fill=t, width=w)
    r = max(3, STYLE["dot"] * ink.sc / 2)
    dr.ellipse([dot[0] - r - 1, dot[1] - r - 1, dot[0] + r + 1, dot[1] + r + 1], fill=e); dr.ellipse([dot[0] - r, dot[1] - r, dot[0] + r, dot[1] + r], fill=t)


def draw_ring(layer, ink, ctr, r, alpha):
    """accent ring (plum on a light halo, never a fill: D-036) of radius r px round ctr; drawn 4 × larger and scaled down for smooth edges"""
    from PIL import Image, ImageColor, ImageDraw
    k = 4; wr, wh = max(2.0, RING_W["ring"] * ink.sc), max(4.0, RING_W["halo"] * ink.sc)
    m = math.ceil(r + wh / 2 + 2); x0, y0 = math.floor(ctr[0]) - m, math.floor(ctr[1]) - m; n = 2 * m + 1
    cx, cy = (ctr[0] - x0) * k, (ctr[1] - y0) * k
    big = Image.new("RGBA", (n * k, n * k), RING_W["halo_rgb"] + (0,)); dr = ImageDraw.Draw(big)
    for w, rgb in ((wh, RING_W["halo_rgb"]), (wr, ImageColor.getrgb(TOK["accent"]))):
        o = (r + w / 2) * k; dr.ellipse([cx - o, cy - o, cx + o, cy + o], outline=rgb + (255,), width=round(w * k))
    t = big.resize((n, n), Image.LANCZOS); t.putalpha(t.getchannel("A").point(lambda v: round(v * alpha)))
    tile = Image.new("RGBA", layer.size, (0, 0, 0, 0)); tile.paste(t, (x0, y0)); layer.alpha_composite(tile)     # paste clips at the frame edge


def draw_bar(dr, ink, x, y, px, alpha):
    w = bar_h(ink); a = round(255 * alpha)
    dr.rectangle([x - 1, y - 1, x + px + 1, y + w + 1], fill=STYLE["edge"][:3] + (a,)); dr.rectangle([x, y, x + px, y + w], fill=STYLE["text"][:3] + (a,))


def bar_h(ink):
    return max(3, round(4 * ink.sc))


def bar_geom(ink, cut, text, px):
    """scale-bar row at one frame (px = bar length): → (bar x, bar y, chip box, row right edge). One place for compose, the mm pick and the
    row check. Short (visual-style §1): mm chip ABOVE the bar, both in the axes band at the 4 % inset — the chip alone is ~21 % of the width
    at cap 32, so bar + chip on one line can't stay ≤ axes_max_w (30 %, R1b G-Art 19 Dec 2026: 35–46 %). Lesson (§10 (a)): bar, then the
    chip, then the tag on one row above the 84 % line."""
    W, H = ink.W, ink.H; w, h = ink.text_box(text, STYLE["stamp_cap"])
    if cut == "short":
        sh = BANDS["short"]; x = sh["safe"]["left"] * W; y0 = sh["axes"][0] * H
        by = y0 + h + 0.12 * h
        return x, by, [x, y0, x + w, y0 + h], x + max(w, px + 1)
    ls = BANDS["lesson"]; x = ls["safe"] * W; y = ls["stack_bottom"] * H - h
    return x + 0.4 * h, y + h * 0.5, [x + 0.6 * h + px, y, x + 0.6 * h + px + w, y + h], x + 0.6 * h + px + w


def bar_limit(ink, cut):
    """right edge (px from the frame's left edge) the scale-bar row may reach: Short = bands.json short.axes_max_w (§1, measured from the
    frame edge, as G-Art measures it); Lesson = the bottom-left stack block's right edge"""
    return BANDS["short"]["axes_max_w"] * ink.W if cut == "short" else BANDS["lesson"]["stack_block"][2] * ink.W


def pick_bar_mm(ink, cut, ppm_mid, ppm_max):
    """the bar's mm: it must fit the row limit at the shot's LARGEST px per mm (a push-in grows the bar every frame; R1b SS4: 0.01 mm grew
    5 → 17 % of the width). Of the lengths that fit, the first that is 6–16 % of the width at the mid frame, else the one nearest 10 %.
    → mm or None (none fits)."""
    W = ink.W; lim = bar_limit(ink, cut)
    fit = [m for m in BARS_MM if bar_geom(ink, cut, f"{m:g} mm", m * ppm_max)[3] <= lim + 0.5]
    if not fit:
        return None
    return next((m for m in fit if 0.06 * W <= m * ppm_mid <= 0.16 * W), None) or min(fit, key=lambda m: abs(m * ppm_mid - 0.1 * W))


# ----------------------------------------------------------------------------------------------------------------- the track
def regions(W, H, cut, legend=False, media=False):
    """allowed label region + reserved blocks (px)"""
    if cut == "short":
        B = BANDS["short"]; s = B["safe"]
        return [s["left"] * W, B["subject"][0] * H, (1 - s["right"]) * W, B["subject"][1] * H], []
    B = BANDS["lesson"]; s = B["safe"]
    res = [B["title_block"], B["stack_block"]] + ([B["legend_block"]] if legend else []) + ([B["media_block"]] if media else [])
    return [s * W, s * H, (1 - s) * W, B["label_bottom"] * H], [[r[0] * W, r[1] * H, r[2] * W, r[3] * H] for r in res]


def no_age(fr):
    """V06: day 0 with no stage and no size = the renderer had no age to write (a 2D diagram), not fertilization day."""
    return fr.get("day") == 0 and not fr.get("stage") and fr.get("size_mm") is None


def stamp_text(fr):
    if not fr or no_age(fr):
        return None
    if (fr.get("stage") or "").lower() == "adult" or (fr.get("day") == 0 and fr.get("size_mm") is None and fr.get("stage")):
        return "Adult"
    d = fr.get("day")
    if d is None:
        return None
    t = f"Day {math.floor(d + 1e-6)}"
    return t + (f" · {fr['stage']}" if fr.get("stage") else "")


def pick_tag(meta, ov):
    if ov.get("tag"):
        return ov["tag"]
    have = [t for t in (meta.get("tag"), meta.get("tag_also")) if t]
    have.sort(key=lambda t: TAG_ORDER.index(t) if t in TAG_ORDER else 99)
    return have[0] if have else None


def corner_box(ink, cut, slot, text):
    """S10C: the px box a Lesson corner string (part, stamp, title) is drawn in — the same x/y as compose() uses for these slots."""
    W, H = ink.W, ink.H; ls = BANDS["lesson"]
    cap = {"title": STYLE["title_cap"], "part": STYLE["part_cap"]}.get(slot, STYLE["stamp_cap"])
    w, h = ink.text_box(text, cap); x = ls["safe"] * W; bot = ls["stack_bottom"] * H
    y = {"title": ls["safe"] * H, "part": ls["safe"] * H + ink.text_box("Ag", STYLE["title_cap"])[1] + 0.01 * H, "stamp": bot - 2 * h - 0.01 * H}[slot]
    return [x, y, x + w, y + h]


def corner_fade(sid, sp, sov, c, fkeys, frames, ink, cut, errs, warns):
    """S10C (R1b.q8 = B, D-145): render.json overlay.corner_fade [slots] — find the frames where our cell's accent ring (anchor `cell`,
    RIM_R × px_per_unit × RING_OUT) comes within CORNER_GAP of any listed corner string, and hide those strings there, all together
    (one calm fade, not a part-then-stamp relay). Writes `hide` [[t0, t1], …] on each listed string of the shot (compose() fades out
    TIMING fade before t0 and back in after t1). Errors: a slot that is not a corner slot, a non-Lesson cut, a hide over CORNER_MAX_S,
    a stamp whose text changes inside a hide (B2)."""
    slots = list(sov.get("corner_fade") or [])
    bad = [s for s in slots if s not in CORNER_SLOTS]
    if bad or cut not in LESSON:
        errs.append(f"{sid}: overlay.corner_fade {slots} — slots must be {list(CORNER_SLOTS)} in a Lesson-type cut (not {cut})"); return
    fps = ink.fps; W, H = ink.W, ink.H; hf = 0.5 / fps
    gap = float(sov.get("corner_gap", CORNER_GAP)) * H / 1080
    targets = [s for s in sp["strings"] if s["slot"] in slots]
    if not targets:
        warns.append(f"{sid}: overlay.corner_fade {slots} — no such string in this shot"); return
    hit = []
    for i, k in enumerate(fkeys):
        t = c["t0"] + i / fps; f = frames[k]; pc = (f.get("anchors") or {}).get("cell"); ppu = f.get("px_per_unit")
        if not (pc and ppu):
            continue
        R_ = RIM_R["cell"] * ppu * RING_OUT + gap; ctr = [pc[0] * W, pc[1] * H]
        if any(s["t0"] - hf <= t < s["t1"] - hf and box_dist(ctr, corner_box(ink, cut, s["slot"], s["text"])) < R_ for s in targets):
            hit.append(i)
    if not hit:
        warns.append(f"{sid}: overlay.corner_fade {slots} — the ring never reaches them; nothing hidden (drop the field)"); return
    wins = []
    for i in hit:     # frame runs → [t0, t1) windows, merged when closer than CORNER_MERGE_S
        a_, b_ = c["t0"] + i / fps, c["t0"] + (i + 1) / fps
        if wins and a_ - wins[-1][1] < CORNER_MERGE_S:
            wins[-1][1] = b_
        else:
            wins.append([a_, b_])
    wins = [[round(a_, 3), round(b_, 3)] for a_, b_ in wins]
    for a_, b_ in wins:
        if b_ - a_ > CORNER_MAX_S + 1e-6:
            errs.append(f"{sid}: corner text hidden {b_ - a_:.2f} s > {CORNER_MAX_S} s ({a_:.2f}–{b_:.2f} s; B2, D-145)")
    for s in targets:
        mine = [[max(a_, s["t0"]), min(b_, s["t1"])] for a_, b_ in wins if a_ < s["t1"] and b_ > s["t0"]]
        if s["kind"] == "stamp":   # B2: the hidden stamp shows the same text just before and just after (no day change goes unseen)
            for a_, b_ in mine:
                if a_ - TIMING["fade"] < s["t0"] - hf or b_ + TIMING["fade"] > s["t1"] + hf:
                    errs.append(f"{sid}: stamp '{s['text']}' changes inside its corner fade ({a_:.2f}–{b_:.2f} s) — B2, D-145")
        if mine:
            s["hide"] = mine
    R.log("overlay", f"{sid}: corner_fade {slots} hidden {wins}")


def hide_alpha(s, t):
    """S10C: a string's opacity factor from its `hide` windows — 0 inside, linear TIMING fade out before and back in after."""
    f = TIMING["fade"]; a = 1.0
    for x0, x1 in s.get("hide") or []:
        if x0 <= t <= x1:
            return 0.0
        if x0 - f < t < x0:
            a = min(a, (x0 - t) / f)
        elif x1 < t < x1 + f:
            a = min(a, (t - x1) / f)
    return a


def build(cut, render, shots_dir, epdir, only=None):
    """→ (overlay dict, per-shot draw plan). Pure: reads JSON, writes nothing."""
    render, shots_dir, epdir = Path(render), Path(shots_dir), Path(epdir)
    script = R.jload(epdir / "script.json"); metas = {s["id"]: s for s in R.jload(epdir / "shots.json")["shots"]}
    rj = R.jload(epdir / "render.json"); rshots = rj.get("shots", {}); rov = rj.get("overlay", {})
    ring_r = {**RINGS, **rov.get("rings", {})}      # rings drawn here, not by the renderer
    known = {**LABELS, **{k: tuple(v) for k, v in rov.get("labels", {}).items()}}; words_of_label = {**SH.WORD, **rj.get("words", {})}   # an episode's own label anchors + spoken words (render.json, EPT)
    mix = R.jload(render / f"{cut}-mix.json"); tim = R.jload(render / "timings.json"); log = R.jload(shots_dir / "shots-log.json")
    fps = log["fps"]; W, H = log["size"]; S = min(W, H); errs, warns = [], []
    lines = script["scripts"][cut]; mstart = {l["id"]: l for l in mix.get("lines", [])}
    words = []   # (norm word, t0, t1, line id, shot)
    for ln in lines:
        m, T = mstart.get(ln["id"]), (tim.get("lines") or {}).get(ln["id"])
        if m and T:
            words += [(w, m["start"] + a, m["start"] + b, ln["id"], ln["shot"]) for w, a, b in T["w"]]
    lend = {i: m["end"] for i, m in mstart.items()}
    # ideas → segment spans on the final timeline
    ideas = []
    for I in (script.get("ideas") or {}).get(cut, []):
        if I["from"] in mstart:
            ideas.append({"id": I["id"], "title": I.get("title"), "t0": mstart[I["from"]]["start"]})
    for k, I in enumerate(ideas):
        I["t1"] = ideas[k + 1]["t0"] if k + 1 < len(ideas) else float(mix.get("dur_s", 1e9))
    idea_at = lambda t: next((I for I in ideas if I["t0"] - 1e-6 <= t < I["t1"]), None)  # noqa: E731
    # clips on the picture clock
    clips, t = [], 0.0
    for s in log["shots"]:
        n = s.get("frame_count") or (s["frames"][1] - s["frames"][0] + 1)
        clips.append({"id": s["id"], "t0": t, "t1": t + n / fps, "n": n, "rec": s}); t += n / fps
    for c in clips:
        first = next((ln for ln in lines if ln["shot"] == c["id"] and ln["id"] in mstart), None)
        if first and abs(mstart[first["id"]]["start"] - c["t0"]) > 1.5 / fps:
            warns.append(f"{c['id']}: picture starts at {c['t0']:.2f} s, its first line at {mstart[first['id']]['start']:.2f} s — shot plan older than the final voice (re-plan with --timings)")
    ov = {"spec": 1, "cut": cut, "size": [W, H], "fps": fps, "labels": [], "rings": [], "focus": [], "strings": [], "burned_captions": cut == "short",
          "tool": f"tools/episode/overlay.py @ {R.git_sha()}", "bands": "tools/episode/bands.json"}
    ink = Ink(W, H, cut); ink.fps = fps; plan = {}
    capL = STYLE["label_cap"]["short" if cut == "short" else "lesson"]
    n_id = 0; prev = {}   # label text → last entry (for Lesson carry)
    last_stamp = None     # the previous shot's last day/stage stamp (stamp fold at the cut)
    for c in clips:
        sid = c["id"]; meta = metas.get(sid, {}); sov = (rshots.get(f"{sid}_{cut}") or rshots.get(sid) or {}).get("overlay", {})
        sov = {**sov, **(sov.get(cut) if isinstance(sov.get(cut), dict) else {})}   # LOB: overlay.<cut> {…} overrides for one cut (General keeps its places)
        an = R.jload(shots_dir / "frames" / sid / "anchors.json", {}) if (shots_dir / "frames" / sid / "anchors.json").exists() else {}
        frames = {int(k): v for k, v in (an.get("frames") or {}).items()}
        rk = [k for v in (sov.get("anchor") or {}).values() for k in v]
        made = derive_extra(frames, rk, an.get("size") or [W, H], sov.get("points"))     # LOB: derived anchors live here, not in anchors.json
        derive_anchors(frames, rk, an.get("size") or [W, H])
        for k in {k.split("@", 1)[0] for k in rk if ">" in k and k.split(">", 1)[0] in RIM_R}:     # G-Eng SS4A: rim and box-share dots must not mix in a shot
            if frames and 0 < sum(1 for f in frames.values() if f.get("px_per_unit")) < len(frames):
                warns.append(f"{sid}: rim anchor '{k}' — some frames have no px_per_unit, so the dot falls back to the box share there (it jumps); re-render the anchors")
        fkeys = sorted(frames)
        fr_at = lambda tt, c=c, fkeys=fkeys, frames=frames: frames[fkeys[min(len(fkeys) - 1, max(0, int(round((tt - c["t0"]) * fps))))]] if fkeys else None  # noqa: E731
        sp = {"labels": [], "strings": []}; plan[sid] = sp
        if made:
            sp["derive"] = {"keys": rk, "points": sov.get("points") or {}}; R.log("overlay", f"{sid}: derived anchors {made}")
        legend = sov.get("legend"); media = MEDIA.get(meta.get("kind"))
        region, reserved = regions(W, H, cut, bool(legend), bool(media))
        tag = pick_tag(meta, sov); mpu = an.get("mm_per_unit"); bar_mm = ppu = None
        if fkeys:
            mid = frames[fkeys[len(fkeys) // 2]]; ppu = mid.get("px_per_unit")
            ppu_max = max((frames[k].get("px_per_unit") or 0 for k in fkeys), default=0)
            if mpu and ppu:
                bar_mm = pick_bar_mm(ink, cut, ppu / mpu, max(ppu, ppu_max) / mpu)
        if cut in TAG_CLEAR_CUTS and tag:   # LOB: the tag row as drawn (right of the scale bar at its longest), plus TAG_CLEAR, is off limits to labels
            th = ink.text_box(tag, STYLE["tag_cap"])[1]; m = TAG_CLEAR * H; bot = BANDS["lesson"]["stack_bottom"] * H
            x_tag = (bar_geom(ink, cut, f"{bar_mm:g} mm", bar_mm / mpu * max(ppu, ppu_max))[3] + 0.4 * th) if bar_mm else BANDS["lesson"]["safe"] * W
            reserved.append([BANDS["lesson"]["safe"] * W - m, bot - th - m, x_tag + ink.text_box(tag, STYLE["tag_cap"])[0] + m, bot + m])
        # LOB r3 (G-Art r2 S04): render.json overlay.reserve [[x0, y0, x1, y1], …] (frame shares, per cut via overlay.<cut>) — a ring measured
        # on the shot's raw frames (plum #994774 pixels over the shot) that the text stays off, like the title and stamp blocks
        reserved += [[b[0] * W, b[1] * H, b[2] * W, b[3] * H] for b in (sov.get("reserve") or [])]
        if cut == "short" and fkeys:   # framing vs the D-119 bands (R1a notes: SS1 at the action rail, S02c/S05 fill the frame) — R1b moves cameras in render.json
            B = BANDS["short"]; bbs = [frames[k]["bbox"] for k in fkeys if frames[k].get("bbox")]
            if bbs:
                x1 = max(b[2] for b in bbs); y0 = min(b[1] for b in bbs); y1 = max(b[3] for b in bbs)
                if x1 > 1 - B["safe"]["right"] + 1e-3:
                    warns.append(f"{sid}: subject reaches the action rail (right edge at {x1:.0%} > {1 - B['safe']['right']:.0%})")
                if y1 > B["subject"][1] + 1e-3 or y0 < B["axes"][0] - 1e-3:
                    warns.append(f"{sid}: subject runs {y0:.0%}–{y1:.0%}, outside the {B['axes'][0]:.0%}–{B['subject'][1]:.0%} room (top-left block, captions at {B['caption'][0]:.0%})")
        # rings (render.json `ring`, any non-zero span of a segment; `f` may name a line id = the moment it starts)
        share = lambda f, c=c: f if not isinstance(f, str) else ((mstart[f]["start"] - c["t0"]) / max(1e-6, c["t1"] - c["t0"]) if f in mstart else 0.0)  # noqa: E731
        for sg in (rshots.get(f"{sid}_{cut}") or rshots.get(sid) or {}).get("segs", []):
            rg = sg.get("ring")
            if rg and (not isinstance(rg, list) or any(v for _, v in rg)):
                f0, f1 = [share(f) for f in sg.get("f", [0, 1])]
                ov["rings"].append({"t0": round(c["t0"] + f0 * (c["t1"] - c["t0"]), 3), "t1": round(c["t0"] + f1 * (c["t1"] - c["t0"]), 3), "shot": sid})
                for nm in {rg} if isinstance(rg, str) else {v for _, v in rg if isinstance(v, str)} if isinstance(rg, list) else set():
                    if nm in RINGS_3D:
                        continue
                    if nm not in ring_r or not isinstance(rg, str):
                        errs.append(f"{sid}: ring '{nm}' is drawn by nobody — add it to overlay.RINGS or render.json overlay.rings (one name per segment)")
                    elif not any(nm in (frames[k].get("anchors") or {}) and frames[k].get("px_per_unit") for k in fkeys):
                        errs.append(f"{sid}: ring '{nm}': no such anchor (or no px_per_unit) in anchors.json")
                    else:      # fades in only where it starts inside the shot
                        sp.setdefault("rings", []).append({"anchor": nm, "r": ring_r[nm], "t0": ov["rings"][-1]["t0"], "t1": ov["rings"][-1]["t1"], "_fade": f0 > 1e-6})
        # labels
        names = meta.get("labels_general", meta.get("labels", [])) if cut == "general" else meta.get("labels", [])
        # LOB: render.json overlay.add {"lesson": ["Mesoderm"]} adds a label for one cut without touching shots.json (whose labels are in the
        # look key): S23's reveal line names the layer (L31a), the label comes in on that word
        names = list(names) + [x for x in (sov.get("add") or {}).get(cut, []) if x not in names]
        # LOB r2 (G-Art r1 S10): render.json overlay.drop [labels] (per cut via overlay.<cut>) leaves a listed label out of one cut where no
        # place within DIST clears our cell's ring (the cell 100–145 px in radius); the ring marks it, as in General (labels_general has none)
        names = [x for x in names if x not in (sov.get("drop") or [])]
        if names and not fkeys:
            errs.append(f"{sid}: {len(names)} label(s) but no anchors.json in {shots_dir / 'frames' / sid}"); names = []
        sw = [w for w in words if w[4] == sid]
        rc_ok = sov.get("recall") is True or set(sov.get("recall") or [])
        for text in names:
            if text not in known:
                errs.append(f"{sid}: label '{text}' has no anchor/chip entry in overlay.LABELS or render.json overlay.labels"); continue
            rx = re.compile("(?:" + words_of_label.get(text, re.escape(R.norm(text.split()[-1]))) + ")", re.I)
            hit = next(((R.norm(x),) + w[1:] for w in sw for x in R.words_of(w[0]) if rx.fullmatch(R.norm(x))), None)   # whole word ("cells" is not "cell"); a token may hold two words
            carry = recall = None
            p = prev.get(text)
            if cut in LESSON and p and p["_shot_end"] and abs(p["t_out"] - c["t0"]) < 1e-3 and idea_at(c["t0"] + 1e-3) is idea_at(p["t_full"]) \
                    and not (p.get("recall") and hit) and text not in (sov.get("no_carry") or []):   # LOB: no_carry — a check's answer lands on its word
                carry = p             # still on at the cut, same idea: continue it (even if the voice says it again later: it brightens then, `lift`);
                                      # a recall the voice now names lands fresh instead
            elif hit is None:
                if p and (rc_ok is True or text in rc_ok):
                    recall = p        # opted in (render.json overlay.recall): named in an earlier shot, shown here by state — dimmed, no new onset
                else:
                    warns.append(f"{sid}: '{text}' is not spoken in this shot" + (" (named earlier: add it to render.json overlay.recall to show it by state)" if p else " and not named earlier in the cut") + " — not drawn"); continue
            if carry:
                t_in = t_full = c["t0"]; dim_at = max(c["t0"], carry["_dim"]); ln_end = c["t0"]
            elif recall:
                t_in = c["t0"]; t_full = t_in + TIMING["fade"]; dim_at = t_in; ln_end = c["t1"]
            else:
                lead = TIMING["lead_early"] if sov.get("lead") is True or text in (sov.get("lead") or []) else TIMING["lead"]
                t_in = max(c["t0"], hit[1] - lead); t_full = t_in + TIMING["fade"]; ln_end = lend.get(hit[3], hit[2])
                dim_at = ln_end + TIMING["after_line"]
            if recall:
                want = c["t1"]
            elif cut == "short":
                want = max(t_full + TIMING["dwell"]["short"], ln_end + TIMING["after_line"])
            else:
                I = idea_at(t_full); want = I["t1"] if I else c["t1"]
            t_out = min(want, c["t1"]); shot_end = want > c["t1"] - 1e-6
            n_id += 1
            lb = {"id": f"lb{n_id}", "shot": sid, "text": text, "term": TERM.get(text, text.lower()), "t_in": round(t_in, 3), "t_full": round(t_full, 3),
                  "t_out": round(t_out, 3), "anchor": None, "_shot_end": shot_end, "_toks": known[text][1], "_dim": round(dim_at, 3)}
            if carry or recall:
                src = carry or recall
                lb["carry_of"] = src.get("carry_of") or src["id"]; lb["spoken"] = src.get("spoken")
                if recall or carry.get("recall"):
                    lb["recall"] = True   # a carry out of a recall is still never spoken: listed for the learning designer, own dwell
                if carry and hit:          # the voice names it again in this shot: full leader + chip from the word to the line end + 0.3 s
                    lb["lift"] = [round(max(c["t0"], hit[1] - TIMING["lead"]), 3), round(lend.get(hit[3], hit[2]) + TIMING["after_line"], 3)]
            else:
                lb["spoken"] = R.norm(hit[0])     # the word the label lands on (render_check MM3/MM7 use the same word)
                if next((ln for ln in lines if ln["id"] == hit[3]), {}).get("kind") == "primer":
                    lb["primer"] = True
            if cut in LESSON:
                lb["dim_at"] = lb["_dim"]
            # ≤ N on screen (a fading label still counts): the oldest leaves
            on = sorted([x for x in ov["labels"] if x["t_in"] <= t_in < x["t_out"] + (0 if x["_shot_end"] else TIMING["fade"]) and not (x["shot"] != sid and x["_shot_end"])],
                        key=lambda x: x["t_in"])
            while len(on) >= TIMING["max_on"][cut]:
                old = on.pop(0)
                if old["t_out"] <= t_in:      # already fading out: leave it alone (G-Eng r2) — N+1 may show for ≤ 0.3 s while it fades, accepted
                    continue
                old["t_out"] = round(min(old["t_out"], max(old["t_full"], t_in - TIMING["fade"])), 3); old["_shot_end"] = False; old["_evicted"] = True
            # place at t_full
            fr = fr_at(t_full); A = (fr or {}).get("anchors", {})
            want_keys = (sov.get("anchor") or {}).get(text) or known[text][0]   # EDIT hook: render.json overlay.anchor per shot
            keys = [k for k in want_keys if k in A]
            keys += [f"{k}@{t}" for k in keys if ">" in k for t in RIM_TURN if t and f"{k}@{t}" in A]   # the rim dot may turn (SS4A)
            R.log("overlay", f"{sid} '{text}': anchors {want_keys} → have {keys}" + (" (render.json overlay.anchor)" if want_keys is not known[text][0] else ""))
            if not keys:
                errs.append(f"{sid}: '{text}' — no anchor {want_keys} at {t_full:.2f} s"); n_id -= 1; continue
            bb = fr.get("bbox"); subj = [bb[0] * W, bb[1] * H, bb[2] * W, bb[3] * H] if bb else None
            st = ((sov.get("structure") or {}).get(cut) or {}).get(text)   # LOB, per cut {"lesson": {"Epiblast": [x0, y0, x1, y1]}}: render.json overlay.structure — the labelled structure's own box (MM2), when the
            if st == "disc":                               # renderer's subject box is only the middle of a close-up whose layers run edge to edge
                a0 = keys[0].split(">", 1)[0].split("@", 1)[0]; p0 = A.get(a0)
                if a0 in RIM_R and p0 and fr.get("px_per_unit"):
                    r0 = RIM_R[a0] * fr["px_per_unit"]; subj = [p0[0] * W - r0, p0[1] * H - r0, p0[0] * W + r0, p0[1] * H + r0]
            elif st:
                subj = [st[0] * W, st[1] * H, st[2] * W, st[3] * H]
            bw, bh = ink.text_box(text, capL, chip=True)
            # labels on screen with this one; a label that cut out hard at the end of another shot does not count
            live = [x for x in ov["labels"] if x["t_in"] < t_out + 0.3 and t_in < x["t_out"] + 0.3 and not (x["shot"] != sid and x["_shot_end"])]
            nq = max(3, int(sov.get("samples") or 3))   # LOB: render.json overlay.samples — more frames for a shot whose camera follows a moving cell (S10)
            tracks = [fr_at(t_full + (t_out - t_full) * q / (nq - 1)) for q in range(nq)]   # the place must hold while the dot moves
            clear_cell = text in (sov.get("clear_of_cell") or [])   # LOB: this label's text stays off our marked cell and its ring (S10 Mesoderm)
            ring_clear = text in (sov.get("ring_clear") or [])   # LOB (opt-in, R1b G-Art r3 S08): the text stays off our cell's accent ring too
            rtracks = [fr_at(t_full + (t_out - t_full) * q / (RING_SAMPLES - 1)) for q in range(RING_SAMPLES)] if ring_clear else []
            rgap = float(sov.get("ring_gap") or 0) * S   # LOB (G-Art r1 SHOULD): clear space between the text and the ring, share of the short side
            best = None
            for key in keys:
                dot = [A[key][0] * W, A[key][1] * H]
                dot_out = bool(subj) and box_dist(dot, subj) > 0     # MM2: the dot must sit inside the subject's box
                rank_out = dot_out and text in (sov.get("anchor") or {})  # preference only where render.json opts in (passed shots keep their places; G-Eng r2, G-Art r1)
                ctr = [(subj[0] + subj[2]) / 2, (subj[1] + subj[3]) / 2] if subj else [W / 2, H / 2]
                away = [dot[0] - ctr[0], dot[1] - ctr[1]]; na = math.hypot(*away) or 1
                for ang in range(0, 360, 30):
                    u = [math.cos(math.radians(ang)), math.sin(math.radians(ang))]
                    for g in tuple(sov.get("gaps") or (0.02, 0.04, 0.06, 0.08, 0.10)):   # LOB r3: render.json overlay.gaps (S04: 0.113 clears the streak ring)
                        gap = g * S
                        cx = dot[0] + u[0] * gap + (bw / 2 if u[0] > 0.3 else -bw / 2 if u[0] < -0.3 else 0)
                        cy = dot[1] + u[1] * gap + (bh / 2 if u[1] > 0.3 else -bh / 2 if u[1] < -0.3 else 0)
                        b = [cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2]
                        off = [b[0] - dot[0], b[1] - dot[1]]
                        ok = True
                        for tf in tracks:   # every sampled frame: inside the band, off the reserved blocks, ≤ 12 %
                            pa = ((tf or {}).get("anchors") or {}).get(key)
                            if not pa:
                                continue
                            dd = [pa[0] * W, pa[1] * H]; bb_ = [dd[0] + off[0], dd[1] + off[1], dd[0] + off[0] + bw, dd[1] + off[1] + bh]
                            if not (region[0] <= bb_[0] and bb_[2] <= region[2] and region[1] <= bb_[1] and bb_[3] <= region[3]) or any(overlap(bb_, r) for r in reserved) \
                                    or not 0 < box_dist(dd, bb_) <= (DIST - 0.005) * S:
                                ok = False; break
                            dk = rim_disc(key, tf, W, H)     # a rim anchor's own disc (our cell): the text never covers it (R1b G-Art FAIL, SS4A)
                            if dk and box_dist(dk[0], bb_) < dk[1]:
                                ok = False; break
                        for tf in (tracks if ok and clear_cell else []):
                            pa = ((tf or {}).get("anchors") or {}).get(key); pc = ((tf or {}).get("anchors") or {}).get("cell")
                            if pa and pc and tf.get("px_per_unit"):
                                dd = [pa[0] * W, pa[1] * H]; bb_ = [dd[0] + off[0], dd[1] + off[1], dd[0] + off[0] + bw, dd[1] + off[1] + bh]
                                if box_dist([pc[0] * W, pc[1] * H], bb_) < RIM_R["cell"] * tf["px_per_unit"] * RING_OUT + rgap:
                                    ok = False; break
                        for tf in (rtracks if ok else []):
                            pa = ((tf or {}).get("anchors") or {}).get(key); dk = rim_disc(key, tf, W, H)
                            if pa and dk:
                                dd = [pa[0] * W, pa[1] * H]; bb_ = [dd[0] + off[0], dd[1] + off[1], dd[0] + off[0] + bw, dd[1] + off[1] + bh]
                                if box_dist(dk[0], bb_) < dk[1] * RING_OUT + rgap:
                                    ok = False; break
                        if not ok:
                            continue
                        d = box_dist(dot, b)
                        q = near_pt(dot, b); ld = [dot, q]
                        bad = False
                        for x in live:
                            if overlap(b, x["box"], 4) or seg_hits_box(dot, q, x["box"]) or seg_hits_box(x["dot"], (x.get("leader") or [x["dot"]])[-1], b) \
                                    or seg_cross(dot, q, x["dot"], (x.get("leader") or [x["dot"]])[-1]):
                                bad = True; break
                        if bad:
                            continue
                        on_subj = bool(subj) and overlap(b, subj)
                        dk = rim_disc(key, fr, W, H); cover = ring_cover(b, dk) if dk else 0.0   # less of the accent ring under the text first (SS4A)
                        score = (rank_out, on_subj, rim_turn(key), cover, round(d / S, 3), -(u[0] * away[0] + u[1] * away[1]) / na)
                        if best is None or score < best[0]:
                            best = (score, key, dot, b, ld, on_subj)
            if not best:
                errs.append(f"{sid}: no place for '{text}' at {t_full:.2f} s (band, distance ≤ {DIST:.0%} over the label's time, other labels)"); n_id -= 1; continue
            sc_, key, dot, b, ld, on_subj = best
            if subj and box_dist(dot, subj) > 0:
                warns.append(f"{sid}: '{text}' dot ({key}) outside the subject's box at {t_full:.2f} s — MM2 fails; give it an anchor inside "
                             f"(render.json shots.{sid}.overlay.anchor)")
            lb.update(anchor=key, dot=[round(v, 1) for v in dot], box=[round(v, 1) for v in b], leader=[[round(v, 1) for v in p] for p in ld],
                      _off=[b[0] - dot[0], b[1] - dot[1]], _region=region, _reserved=reserved, **({"_ring": True} if ring_clear else {}),
                      **({"_cellring": True} if clear_cell else {}))
            if subj:
                lb["subject"] = [round(v, 1) for v in subj]
            if on_subj:
                lb["ctx_ok"] = True
                warns.append(f"{sid}: '{text}' sits on the subject (" + ("its dot is inside the subject box, MM2" if subj and box_dist(dot, subj) == 0 and text in (sov.get("anchor") or {})
                             else f"no place outside it within {DIST:.0%}") + ") — ctx_ok; G-Art checks the dimming")
            ov["labels"].append(lb); sp["labels"].append(lb); prev[text] = lb
        # strings: stamp (+ scale bar), tag, media, title, part, legend
        # V06 (R1b.q9, D-104 (4)): top-level render.json overlay.stamps {shot: "text"} = the stamp of a shot whose picture has no day (S21, a 2D diagram, has no `shots` entry). It never
        # replaces a real day/stage (B2), so a shot that has one is an error; a shot with no age and no text gets no stamp and a warning.
        fixed = (rov.get("stamps") or {}).get(sid)
        if fixed and any(stamp_text(frames[k]) for k in fkeys):
            errs.append(f"{sid}: overlay.stamps '{fixed}' on a shot that has its own day/stage — remove it (B2)"); fixed = None
        if fkeys and not fixed and any(no_age(frames[k]) for k in fkeys):
            warns.append(f"{sid}: the picture has no day, stage or size — no stamp drawn; set render.json overlay.stamps if it shows an embryo or fetus (B2)")
        if not fkeys:
            last_stamp = None
        if fkeys:
            runs, run_t, run_s = [], None, None
            for i, k in enumerate(fkeys + [None]):
                txt = (fixed or stamp_text(frames[k])) if k is not None else None
                if txt != run_s:
                    if run_s:
                        runs.append([run_s, run_t, i])
                    run_t, run_s = i, txt
            # a stamp run at the shot's first frames shorter than STAMP_EDGE_S that repeats the previous shot's last stamp is the renderer's
            # state at the cut (R1b SS3: frame 1 still 'CS06', then 'CS06–07'): fold it into the next run, so the stamp changes at the cut,
            # never a frame after it. A short first run with new text (a fast count) is kept.
            edge = max(1, round(STAMP_EDGE_S * fps))
            # LOB (G-Art r1): also a one-frame first run between the previous shot's stamp and its own return (S16 frame 0 'Day 17 · CS07'
            # between two 'CS07–08' runs), and a last run under 2 frames (S05 ticked 'CS07' one frame before the cut): the stamp changes at the cut.
            if len(runs) > 1 and runs[0][1] == 0 and runs[0][2] - runs[0][1] < edge and runs[1][1] == runs[0][2] \
                    and (runs[0][0] == last_stamp or (runs[0][2] - runs[0][1] < 2 and runs[1][0] == last_stamp)):
                runs[1][1] = 0; runs.pop(0)
            while len(runs) > 1 and runs[-1][2] == len(fkeys) and runs[-1][2] - runs[-1][1] < (edge if cut in STAMP_TAIL_CUTS else 2) \
                    and runs[-2][2] == runs[-1][1]:   # LOB r3 (G-Art r2 S05): every run in the last STAMP_EDGE_S folds back (Lesson; General keeps 1 frame)
                runs[-2][2] = runs[-1][2]; runs.pop()
            for txt, i0, i1 in runs:
                sp["strings"].append({"text": txt, "kind": "stamp", "t0": round(c["t0"] + i0 / fps, 3), "t1": round(c["t0"] + i1 / fps, 3), "slot": "stamp"})
            last_stamp = runs[-1][0] if runs and runs[-1][2] == len(fkeys) else None
            mid = frames[fkeys[len(fkeys) // 2]]; mpu = an.get("mm_per_unit"); ppu = mid.get("px_per_unit")
            ppu_max = max((frames[k].get("px_per_unit") or 0 for k in fkeys), default=0)
            if mpu and ppu:
                mm = pick_bar_mm(ink, cut, ppu / mpu, max(ppu, ppu_max) / mpu)
                if mm is None:
                    errs.append(f"{sid}: no scale-bar length fits {bar_limit(ink, cut) / W:.0%} of the width at the shot's largest scale "
                                f"({max(ppu, ppu_max) / mpu:.0f} px/mm) — bands.json {'short.axes_max_w' if cut == 'short' else 'lesson.stack_block'}")
                else:
                    sp["strings"].append({"text": f"{mm:g} mm", "kind": "stamp", "t0": round(c["t0"], 3), "t1": round(c["t1"], 3), "slot": "bar", "_mm": mm, "_mpu": mpu})
            elif meta.get("kind", "").startswith("3D"):
                warns.append(f"{sid}: no scale bar (anchors.json has no mm_per_unit) — needs a cm bar by hand (shot sheet)")
        tag = pick_tag(meta, sov)
        if tag:
            sp["strings"].append({"text": tag, "kind": "tag", "t0": round(c["t0"], 3), "t1": round(c["t1"], 3), "slot": "tag"})
        if media:
            sp["strings"].append({"text": media, "kind": "tag", "t0": round(c["t0"], 3), "t1": round(c["t1"], 3), "slot": "media"})
        if legend:
            sp["strings"].append({"text": legend, "kind": "legend", "t0": round(c["t0"], 3), "t1": round(c["t1"], 3), "slot": "legend"})
        if cut in LESSON and meta.get("kind") != "host":
            if meta.get("clinical"):
                sp["strings"].append({"text": "Clinical link", "kind": "tag", "t0": round(c["t0"], 3), "t1": round(c["t1"], 3), "slot": "title"})
            else:
                for I in ideas:
                    a_, b_ = max(I["t0"], c["t0"]), min(I["t1"], c["t1"])
                    fade = I["t0"] >= c["t0"] - 1e-3    # fades only where the idea starts in this shot; one that began < EDGE_TITLE before the cut is on at once
                    # LOB: an idea boundary within EDGE_TITLE of a cut moves onto the cut (no title gap)
                    a_ = c["t0"] if a_ - c["t0"] < EDGE_TITLE else a_; b_ = c["t1"] if c["t1"] - b_ < EDGE_TITLE else b_
                    if b_ > a_ + 0.1 and I.get("title"):
                        sp["strings"].append({"text": I["title"], "kind": "title", "t0": round(a_, 3), "t1": round(b_, 3), "slot": "title", "_fade": fade})
            if rov.get("part"):
                sp["strings"].append({"text": rov["part"], "kind": "part", "t0": round(c["t0"], 3), "t1": round(c["t1"], 3), "slot": "part"})
        if sov.get("corner_fade"):
            corner_fade(sid, sp, sov, c, fkeys, frames, ink, cut, errs, warns)
        ov["strings"] +=[{k: v for k, v in s.items() if not k.startswith("_") and k != "slot"} for s in sp["strings"]]
    # dwell over each unbroken stretch on screen: a label carried across a cut, or back-to-back recalls
    import render_check as RC
    for lb, end in RC.dwell_runs(ov["labels"]):   # one rule in both tools
        if end - lb["t_full"] < TIMING["dwell"][cut] - 1e-6:
            errs.append(f"{lb['shot']}: '{lb['text']}' dwell {end - lb['t_full']:.2f} s < {TIMING['dwell'][cut]} s"
                        + (" (pushed out by a newer label)" if lb.get("_evicted") else " (its shot ends first)"))
    if cut in LESSON and not rov.get("part"):
        warns.append("no Part chip: render.json has no overlay.part (owner names it, e.g. 'Gastrulation · Part 1')")
    # merge runs of the same string across cuts (title, stamp, tag) for the track
    merged = []
    for s in ov["strings"]:
        m = next((x for x in reversed(merged) if x["text"] == s["text"] and x["kind"] == s["kind"] and abs(x["t1"] - s["t0"]) < 1e-3), None)
        if m:
            m["t1"] = s["t1"]
            if s.get("hide"):    # S10C: a merged run keeps every shot's hide windows
                m["hide"] = (m.get("hide") or []) + s["hide"]
        else:
            merged.append(dict(s))
    ov["strings"] = [s for s in merged if s["t1"] - s["t0"] >= 0.1 or s["kind"] not in ("title", "part")]   # no sub-0.1 s title slices where an idea boundary and a cut nearly meet
    for sp in plan.values():
        sp["strings"] = [s for s in sp["strings"] if s["t1"] - s["t0"] >= 0.1 or s["kind"] not in ("title", "part")]
    if only:
        plan = {k: v for k, v in plan.items() if k in only}
    ov["warnings"], ov["errors"] = warns, errs
    return ov, plan, clips, ink


def clean(ov):
    out = json.loads(json.dumps(ov, default=str))
    for lb in out["labels"]:
        for k in [k for k in lb if k.startswith("_")]:
            del lb[k]
    return out


# ----------------------------------------------------------------------------------------------------------------- frames
def alpha_of(lb, t, hf=1e-6):
    """hf (LOB, G-Art r1): half a frame of slack on t_in — t_in is rounded to 1 ms, so a label carried in at the cut (t_in = the cut,
    rounded up) lost the cut's first frame and blinked (S10→S11, S12→S13, S15→S16, S16→S17)"""
    f = TIMING["fade"]
    if t < lb["t_in"] - max(1e-6, hf):
        return 0.0
    if t < lb["t_full"] and lb["t_full"] > lb["t_in"]:   # a carry (t_full = t_in) is full from its first frame
        return max(0.0, (t - lb["t_in"]) / max(1e-6, lb["t_full"] - lb["t_in"]))
    if t <= lb["t_out"] or lb["_shot_end"]:
        return 1.0
    return max(0.0, 1 - (t - lb["t_out"]) / f)


def compose(img, t, sid, plan, ink, cut, frame, checks):
    """draw everything live at time t on one RGBA frame (in place)"""
    from PIL import Image, ImageDraw
    W, H = img.size; layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dr = ImageDraw.Draw(layer)
    sp = plan[sid]; A = (frame or {}).get("anchors", {})
    live = []
    hf = 0.5 / getattr(ink, "fps", 30)
    for g in sp.get("rings", []):      # under the leaders and the text
        if not g["t0"] - hf <= t < g["t1"] - hf:
            continue
        p = A.get(g["anchor"]); ppu_ = (frame or {}).get("px_per_unit")
        if not (p and ppu_):
            checks.append(f"{sid} ring: anchor '{g['anchor']}' missing at {t:.2f} s — ring hidden"); continue
        a = min(1.0, max(0.0, (t - g["t0"]) / TIMING["fade"])) if g["_fade"] else 1.0
        if a > 0.003:
            draw_ring(layer, ink, [p[0] * W, p[1] * H], g["r"] * ppu_, a)
    for lb in sp["labels"]:
        a = alpha_of(lb, t, hf)
        if a <= 0:
            continue
        p = A.get(lb["anchor"])
        if p is None:
            checks.append(f"{sid} {lb['id']}: anchor '{lb['anchor']}' missing at {t:.2f} s — label hidden"); continue
        dot = [p[0] * W, p[1] * H]
        b = shift_in([dot[0] + lb["_off"][0], dot[1] + lb["_off"][1], dot[0] + lb["_off"][0] + (lb["box"][2] - lb["box"][0]), dot[1] + lb["_off"][1] + (lb["box"][3] - lb["box"][1])], lb["_region"])
        d = box_dist(dot, b)
        if d > DIST * min(W, H) + 0.5:
            checks.append(f"{sid} {lb['id']}: text {d:.0f} px from its dot at {t:.2f} s > {DIST:.0%} (the anchor moved toward the frame edge)")
        dk = rim_disc(lb["anchor"], frame, W, H)
        if dk and box_dist(dk[0], b) < dk[1] - 0.5:     # 0.5 px slack on purpose (placement keeps the full radius): rounding only, never "fix" to match
            checks.append(f"{sid} {lb['id']}: text on its anchor's own disc ({lb['anchor'].split('>')[0]}) at {t:.2f} s (SS4A: the text stays off our cell)")
        if dk and lb.get("_ring") and box_dist(dk[0], b) < dk[1] * RING_OUT - 0.5:
            checks.append(f"{sid} {lb['id']}: text on our cell's accent ring at {t:.2f} s (render.json overlay.ring_clear)")
        pc = A.get("cell"); ppu = (frame or {}).get("px_per_unit")
        if lb.get("_cellring") and pc and ppu and box_dist([pc[0] * W, pc[1] * H], b) < RIM_R["cell"] * ppu * RING_OUT - 0.5:
            checks.append(f"{sid} {lb['id']}: text on our cell's accent ring at {t:.2f} s (render.json overlay.clear_of_cell)")
        if any(overlap(b, r) for r in lb.get("_reserved") or []):     # LOB: the dot moved the text onto the title or the stamp/bar/tag block
            checks.append(f"{sid} {lb['id']}: text on a reserved block (title, stamp, bar, tag) at {t:.2f} s")
        live.append((lb, dot, b, a))
    for i, (x, _, bx, _) in enumerate(live):
        for y, _, by, _ in live[i + 1:]:
            if overlap(bx, by):
                checks.append(f"{sid} {x['id']}+{y['id']}: boxes overlap at {t:.2f} s")
    for lb, dot, b, a in live:
        dim = STYLE["dim"] if cut in LESSON and t >= lb.get("_dim", 1e9) and not (lb.get("lift") and lb["lift"][0] <= t < lb["lift"][1]) else 1.0
        draw_leader(dr, ink, [dot, near_pt(dot, b)], dot, a * dim)
    for lb, dot, b, a in live:
        dim = STYLE["dim"] if cut in LESSON and t >= lb.get("_dim", 1e9) and not (lb.get("lift") and lb["lift"][0] <= t < lb["lift"][1]) else 1.0
        draw_text_box(layer, ink, b, lb["text"], STYLE["label_cap"]["short" if cut == "short" else "lesson"], a, lb["_toks"], dim)
    # strings
    sh = BANDS["short"]; ls = BANDS["lesson"]; sc = ink.sc
    for s in sp["strings"]:
        hf = 0.5 / getattr(ink, "fps", 30)   # LOB: t0/t1 are rounded to 1 ms; a frame test in half frames never drops a string's
        if not s["t0"] - hf <= t < s["t1"] - hf:   # first frame (General blinks at 24.07 s …) nor draws two stamps on one frame
            continue
        a = min(1.0, (t - s["t0"]) / TIMING["fade"]) if s.get("_fade") else 1.0
        if s.get("hide"):     # S10C: corner_fade — the ring passes under this corner string
            a *= hide_alpha(s, t)
            if a <= 0:
                continue
        slot = s["slot"]
        cap = {"title": STYLE["title_cap"], "part": STYLE["part_cap"]}.get(slot, STYLE["tag_cap"] if s["kind"] == "tag" else STYLE["stamp_cap"])
        if slot == "title" and s["kind"] == "tag":
            cap = STYLE["title_cap"]
        w, h = ink.text_box(s["text"], cap)
        if cut == "short":
            x = sh["safe"]["left"] * W
            y = {"title": sh["title"][0] * H, "stamp": sh["stamp"][0] * H, "legend": sh["legend"][0] * H, "bar": sh["axes"][1] * H - h,
                 "tag": sh["tag"][0] * H, "media": sh["tag"][0] * H, "part": sh["title"][0] * H}.get(slot, sh["tag"][0] * H)
        else:
            x = ls["safe"] * W; bot = ls["stack_bottom"] * H
            y = {"title": ls["safe"] * H, "part": ls["safe"] * H + ink.text_box("Ag", STYLE["title_cap"])[1] + 0.01 * H, "bar": bot - h,
                 "tag": bot - h, "stamp": bot - 2 * h - 0.01 * H, "legend": ls["safe"] * H, "media": bot - h}.get(slot, bot - h)
            if slot == "legend" or slot == "media":
                x = (1 - ls["safe"]) * W - w
        if slot == "bar":
            px = s["_mm"] / s["_mpu"] * (frame or {}).get("px_per_unit", 0)
            if px <= 0:
                continue
            bx, by, cb, right = bar_geom(ink, cut, s["text"], px)
            if cut == "short" and right > bar_limit(ink, cut) + 0.5:   # visual-style §1: the top-left block ≤ axes_max_w of the width
                checks.append(f"{sid}: scale-bar row reaches {right / W:.1%} of the width at {t:.2f} s > {BANDS['short']['axes_max_w']:.0%} (bands.json short.axes_max_w)")
            draw_bar(dr, ink, bx, by, px, a)
            draw_text_box(layer, ink, cb, s["text"], cap, a)
            continue
        if slot == "tag":
            bar = next((q for q in sp["strings"] if q["slot"] == "bar" and q["t0"] - hf <= t < q["t1"] - hf), None)   # LOB: same frame test
            if bar and cut in LESSON:   # tag beside the scale bar on one row (§10 (a), §15)
                px = bar["_mm"] / bar["_mpu"] * (frame or {}).get("px_per_unit", 0)
                x = bar_geom(ink, cut, bar["text"], px)[3] + 0.4 * h
        if s["kind"] == "stamp" and slot == "stamp" and cut in LESSON:
            y = bot - 2 * h - 0.01 * H
        draw_text_box(layer, ink, [x, y, x + w, y + h], s["text"], cap, a)
    img.alpha_composite(layer)


def frames_of(shots_dir, sid):
    fd = Path(shots_dir) / "frames" / sid
    return sorted(fd.glob("[0-9]*.png"), key=lambda p: int(p.stem))


def encode(frames_iter, n, W, H, fps, out):
    R.need("ffmpeg")
    from shots_render import CLIP_CRF
    out.parent.mkdir(parents=True, exist_ok=True)
    p = subprocess.Popen(R.FF + ["-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-crf", str(CLIP_CRF),
                                 "-preset", "medium", "-pix_fmt", "yuv420p", "-frames:v", str(n), str(out)], stdin=subprocess.PIPE)
    k = 0
    try:
        for im in frames_iter:
            p.stdin.write(im.convert("RGB").tobytes()); k += 1
        p.stdin.close()
    except BrokenPipeError:
        pass
    except BaseException:
        p.kill(); p.wait(); raise
    if p.wait() != 0:
        raise SystemExit(f"ffmpeg failed on {out}")
    return k


def run(cut, render, shots_dir=None, epdir=None, only=None, stills=False, preview=False, force=False, dry=False):
    from PIL import Image
    render = Path(render); shots_dir = Path(shots_dir or render / "shots"); epdir = Path(epdir or R.REPO / "content/E/episodes/S1E01")
    ov, plan, clips, ink = build(cut, render, shots_dir, epdir, only)
    W, H = ov["size"]; fps = ov["fps"]; checks = []
    out_ov = clean(ov); out_ov.update(R.stamp(R.jload(render / f"{cut}-mix.json").get("episode")))
    print(f"{cut}: {len(ov['labels'])} labels, {len(ov['strings'])} strings, {len(ov['rings'])} rings · {len(ov['warnings'])} warnings · {len(ov['errors'])} errors")
    for w in ov["warnings"]:
        print("WARN", w)
    for e in ov["errors"]:
        print("ERROR", e)
    if dry:
        return {"overlay": out_ov, "errors": ov["errors"], "checks": []}
    ovdir = render / "shots-ov"; log = R.jload(shots_dir / "shots-log.json")
    olog = R.jload(ovdir / "shots-log.json", {"shots": []}) if (ovdir / "shots-log.json").exists() else {"shots": []}
    have = {s["id"]: s for s in olog.get("shots", [])}; recs = []
    fixed = R.sha_text((R.HERE / "bands.json").read_bytes(), FONT.read_bytes(), Path(__file__).read_bytes())   # read once per run
    warn_seen, err_seen = [], []

    def sort_checks(sid, found):
        """per shot: first message per kind; a moved dot breaking ≤ 12 % or an overlap is an error, a hidden anchor a warning"""
        out, keys = [], set()
        for m in found:
            k = m.split(": ", 1)[0] + ": " + re.sub(r"\d+(?:\.\d+)?", "#", m.split(": ", 1)[-1])   # keep the shot + label ids, drop the numbers
            if k not in keys:
                keys.add(k); out.append(m)
        return [m for m in out if "missing" not in m], [m for m in out if "missing" in m]
    for c in clips:
        sid = c["id"]; anp = shots_dir / "frames" / sid / "anchors.json"
        an = R.jload(anp) if anp.exists() else {}; frames = {int(k): v for k, v in (an.get("frames") or {}).items()}
        dv = plan.get(sid, {}).get("derive")
        if dv:
            derive_extra(frames, dv["keys"], an.get("size") or [W, H], dv["points"])
        derive_anchors(frames, [lb["anchor"] for lb in plan.get(sid, {}).get("labels", [])], an.get("size") or [W, H])
        pngs = frames_of(shots_dir, sid)
        h = R.sha_text(json.dumps({k: v for k, v in plan.get(sid, {}).items()}, default=str, sort_keys=True), json.dumps(c["rec"], sort_keys=True, default=str),
                       anp.read_bytes() if anp.exists() else b"", fixed,
                       "".join(f"{q.name}:{q.stat().st_size}:{q.stat().st_mtime_ns}" for q in pngs))[:16]   # any input of the picture changes the hash
        rec = dict(c["rec"], clip=f"clips/{sid}.mp4", overlay_hash=h, overlay_src=str((shots_dir / c["rec"]["clip"]).resolve()))
        clip = ovdir / "clips" / f"{sid}.mp4"
        tt = lambda k, c=c: c["t0"] + k / fps  # noqa: E731
        fr_of = lambda k, frames=frames, pngs=pngs: frames.get(int(pngs[k].stem)) if k < len(pngs) else None  # noqa: E731
        checks = []
        if stills and sid in plan:
            sd = render / "overlay-stills"; sd.mkdir(parents=True, exist_ok=True)
            picks = [(lb["id"] + "-" + re.sub(r"\W+", "_", lb["text"]), lb["t_full"] + 0.05) for lb in plan[sid]["labels"]] + [("mid", (c["t0"] + c["t1"]) / 2)]
            for name, at in picks:
                k = min(len(pngs) - 1, max(0, int((at - c["t0"]) * fps)))
                if pngs:
                    im = Image.open(pngs[k]).convert("RGBA"); compose(im, tt(k), sid, plan, ink, cut, fr_of(k), checks)
                    im.convert("RGB").save(sd / f"{sid}-{name}.png")
        if preview or (only and sid not in only):
            if sid in have:   # not composited this run: its clip's stored frame problems still count (G-Eng r3)
                recs.append(have[sid]); err_seen += have[sid].get("frame_errors", []); warn_seen += have[sid].get("frame_warnings", [])
            e_, w_ = sort_checks(sid, checks); err_seen += [m for m in e_ if m not in err_seen]; warn_seen += [m for m in w_ if m not in warn_seen]
            continue
        if not force and sid in have and have[sid].get("overlay_hash") == h and clip.exists():
            print(f"skip {sid} (same overlay)"); recs.append(have[sid])
            err_seen += have[sid].get("frame_errors", []); warn_seen += have[sid].get("frame_warnings", []); continue
        if len(pngs) != c["n"]:
            ov["errors"].append(f"{sid}: {len(pngs)} frames on disk, the log says {c['n']}"); continue

        def gen(sid=sid, pngs=pngs, checks=checks):
            for k, pth in enumerate(pngs):
                im = Image.open(pth).convert("RGBA")
                if im.size != (W, H):
                    im = im.resize((W, H))
                if plan.get(sid):
                    compose(im, tt(k), sid, plan, ink, cut, fr_of(k), checks)
                yield im
        t0 = time.time(); k = encode(gen(), len(pngs), W, H, fps, clip)
        print(f"  {sid}: {k} frames composited in {time.time() - t0:.1f} s")
        e_, w_ = sort_checks(sid, checks); err_seen += e_; warn_seen += w_
        rec.update(frame_errors=e_, frame_warnings=w_)   # kept with the clip, so a skipped re-run repeats them
        recs.append(rec)
    for m in err_seen:
        print("ERROR frame:", m)
    for m in warn_seen:
        print("WARN frame:", m)
    ov["errors"] += [f"frame: {m}" for m in err_seen]
    out_ov["warnings"] += [f"frame: {m}" for m in warn_seen]; out_ov["errors"] = list(ov["errors"])
    R.jsave(render / "overlay.json", out_ov)   # written once, before the log that names its hash
    if not preview:
        order = [c["id"] for c in clips]; byid = {r["id"]: r for r in recs}
        R.jsave(ovdir / "shots-log.json", dict(log, shots=[byid[i] for i in order if i in byid], errors=list(log.get("errors", [])) + ov["errors"],
                                               overlay=R.sha256(render / "overlay.json"), tool=f"tools/episode/overlay.py @ {R.git_sha()}"))
    return {"overlay": out_ov, "errors": ov["errors"], "checks": err_seen + warn_seen}


# ----------------------------------------------------------------------------------------------------------------- selftest
def selftest():
    import numpy as np
    from PIL import Image
    T = R.Selftest("overlay"); d = T.tmp
    import render_check as RC

    def world(cut, W, H, labels_by_shot, day=(15, 15), lines_by_shot=None, n=(45, 60), tag="Not to scale", tag2=None, rov=None, sov=None, anchors_missing=False,
              ppu=lambda u: 0.2):
        ep = d / f"ep-{cut}-{W}"; rd = d / f"render-{cut}-{W}"; sd = rd / "shots"
        for p in (ep, sd):
            p.mkdir(parents=True, exist_ok=True)
        fps = 30; ids = list(labels_by_shot)
        lines_by_shot = lines_by_shot or {s: [f"{s} the {' and '.join(w.lower() for w in labels_by_shot[s]) or 'disc'} forms here now"] for s in ids}
        sc, ml, tl, t = [], [], {}, 0.0
        log = {"spec": 1, "cut": cut, "fps": fps, "size": [W, H], "preview": False, "plan_ids": ids, "shots": [], "errors": []}
        for k, s in enumerate(ids):
            dur = n[k] / fps; lines = lines_by_shot[s]; per = dur / len(lines)
            for j, text in enumerate(lines):
                lid = f"{s}L{j}"; st = t + j * per; ws = text.split(); step = (per - 0.4) / len(ws)
                sc.append({"id": lid, "shot": s, "text": text, "hold": 0.0, "kind": "primer" if s == ids[0] and j == 0 else "narration"})
                ml.append({"id": lid, "start": round(st, 3), "end": round(st + per - 0.3, 3)})
                tl[lid] = {"w": [[w, round(0.1 + i * step, 3), round(0.1 + (i + 1) * step - 0.02, 3)] for i, w in enumerate(ws)]}
            fd = sd / "frames" / s; fd.mkdir(parents=True, exist_ok=True)
            fr = {}
            for i in range(n[k]):
                Image.new("RGB", (W, H), (60 + 40 * k, 70, 90)).save(fd / f"{i + 1:05d}.png")
                u = i / max(1, n[k] - 1); dd = day[0] + (day[1] - day[0]) * u if k == len(ids) - 1 else day[0]
                A = {"mesoderm": [0.33 + 0.02 * u, 0.5], "epiblast": [0.5, 0.40], "endoderm": [0.66, 0.58], "streak": [0.5, 0.5], "node": [0.5, 0.45], "cell": [0.46, 0.52]}
                if anchors_missing:
                    A = {}
                fr[str(i + 1)] = {"anchors": A, "bbox": [0.3, 0.38, 0.7, 0.62], "day": dd, "stage": None, "size_mm": 0.4, "px_per_unit": ppu(u) * W, "share": 0.24}
            (fd / "anchors.json").write_text(json.dumps({"shot": s, "fps": fps, "size": [W, H], "mm_per_unit": 0.1, "frames": fr}))
            log["shots"].append({"id": s, "engine": "fake", "frames": [1, n[k]], "frame_count": n[k], "clip": f"clips/{s}.mp4", "size": [W, H], "plan_hash": "x", "preview": False})
            t += dur
        R.jsave(sd / "shots-log.json", log)
        ideas = [{"id": "i1", "from": sc[0]["id"], "to": sc[-1]["id"], "title": "Three layers"}]
        R.jsave(ep / "script.json", {"scripts": {cut: sc}, "ideas": {cut: ideas} if cut != "short" else {}})
        R.jsave(ep / "shots.json", {"shots": [{"id": s, "kind": "3D", "labels": labels_by_shot[s], "tag": tag, **({"tag_also": tag2} if tag2 else {})} for s in ids]})
        R.jsave(ep / "render.json", {"shots": {s: {"segs": [{"f": [0, 1], "ring": "cell"}], **({"overlay": sov} if sov else {})} for s in ids}, **({"overlay": rov} if rov else {})})
        R.jsave(rd / f"{cut}-mix.json", {"cut": cut, "dur_s": round(t, 3), "lines": ml, "ideas": []})
        R.jsave(rd / "timings.json", {"lines": tl})
        return ep, rd, sd

    # 1. Lesson: two labels in one shot, carried into the next shot
    ep, rd, sd = world("lesson", 640, 360, {"A1": ["Mesoderm", "Endoderm"], "A2": ["Mesoderm"]}, day=(17, 16),
                       lines_by_shot={"A1": ["the mesoderm and the endoderm form now"], "A2": ["it keeps on going over there"]}, n=(120, 75), rov={"part": "Test · Part 1"})
    r = run("lesson", rd, sd, ep, dry=True)
    T.check("dry run writes nothing", not (rd / "overlay.json").exists() and not (rd / "shots-ov").exists())
    r = run("lesson", rd, sd, ep, stills=True)
    o = R.jload(rd / "overlay.json"); L = o["labels"]
    T.check("overlay.json spec 1 + size + fps", o.get("spec") == 1 and o["size"] == [640, 360] and o["fps"] == 30, o.get("size"))
    T.check("no errors on a clean world", not r["errors"], r["errors"])
    T.check("labels: 2 spoken + 1 carried across the cut", [x["text"] for x in L] == ["Mesoderm", "Endoderm", "Mesoderm"] and L[2].get("carry_of") == L[0]["id"], L)
    T.check("carry starts at the cut at full opacity", abs(L[2]["t_in"] - 4.0) < 1e-3 and L[2]["t_in"] == L[2]["t_full"], L[2])
    on_meso = 0.0 + 0.1 + 1 * ((4.0 - 0.4) / 7)
    T.check("fade-in 0.1 s before the spoken word (MM3 window)", abs(L[0]["t_in"] - (on_meso - 0.1)) < 0.02, (L[0]["t_in"], on_meso))
    T.check("Lesson: leader + chip dim when the line ends (dim_at)", "dim_at" in L[0] and L[0]["dim_at"] < L[0]["t_out"] + 1e-6, L[0])
    S_ = 360
    T.check("every label's near edge ≤ 12 % of the short side", all(box_dist(x["dot"], x["box"]) <= 0.12 * S_ for x in L), [box_dist(x["dot"], x["box"]) for x in L])
    T.check("boxes of labels on screen together don't overlap", not overlap(L[0]["box"], L[1]["box"]), (L[0]["box"], L[1]["box"]))
    T.check("Lesson labels stay above the bottom 15 % and inside the 5 % safe area", all(x["box"][3] <= 0.85 * 360 and x["box"][0] >= 32 for x in L))
    T.check("Lesson labels outside the subject box (or ctx_ok)", all(not overlap(x["box"], x["subject"]) or x.get("ctx_ok") for x in L))
    kinds = {(s["kind"], s["text"]) for s in o["strings"]}
    T.check("stamp counts back 17 → 16 on the second shot", ("stamp", "Day 17") in kinds and ("stamp", "Day 16") in kinds, kinds)
    T.check("scale bar string (mm) + tag + title + Part chip", ("tag", "Not to scale") in kinds and ("title", "Three layers") in kinds and ("part", "Test · Part 1") in kinds
            and any(k == "stamp" and t.endswith(" mm") for k, t in kinds), kinds)
    T.check("rings from render.json for MM6", len(o["rings"]) == 2)
    scr = R.jload(ep / "script.json"); scr["scripts"]["lesson"] = scr["scripts"]["lesson"]
    mix = R.jload(rd / "lesson-mix.json"); tim = R.jload(rd / "timings.json")
    rc = RC.check("lesson", scr, o, tim, mix, only={"MM1", "MM2", "MM3", "MM4", "MM6"})
    T.check("render_check MM1–MM4 + MM6 pass on the track (carried label not onset-checked)", all(rc["items"][k]["auto"] == "pass" for k in ("MM1", "MM2", "MM3", "MM4", "MM6")),
            {k: rc["items"][k]["fails"] for k in rc["items"] if rc["items"][k]["auto"] == "fail"})
    olog = R.jload(rd / "shots-ov/shots-log.json")
    T.check("shots-ov log: same shots, clips in shots-ov/clips", [s["id"] for s in olog["shots"]] == ["A1", "A2"] and all((rd / "shots-ov" / s["clip"]).exists() for s in olog["shots"]))
    p = R.probe(rd / "shots-ov/clips/A1.mp4")
    T.check("clip: plan size + frame count kept", (p["width"], p["height"]) == (640, 360) and abs(p["duration"] - 4.0) < 0.05, p)
    f_on = R.grab_frame(rd / "shots-ov/clips/A1.mp4", L[0]["t_full"] + 0.4).astype(float); f_off = R.grab_frame(rd / "shots-ov/clips/A1.mp4", 0.02).astype(float)
    b = [int(v) for v in L[0]["box"]]
    T.check("the label is drawn in its box (frame differs from before its fade-in)", float(abs(f_on[b[1]:b[3], b[0]:b[2]] - f_off[b[1]:b[3], b[0]:b[2]]).mean()) > 8)
    T.check("--stills: one PNG per label + one per shot", len(list((rd / "overlay-stills").glob("*.png"))) == 5, sorted(x.name for x in (rd / "overlay-stills").glob("*.png")))
    m0 = (rd / "shots-ov/clips/A1.mp4").stat().st_mtime_ns; r2 = run("lesson", rd, sd, ep)
    T.check("resume: unchanged shots are skipped (clip untouched)", not r2["errors"] and (rd / "shots-ov/clips/A1.mp4").stat().st_mtime_ns == m0)
    an = R.jload(sd / "frames/A1/anchors.json"); an["frames"]["1"]["day"] = 17.5; (sd / "frames/A1/anchors.json").write_text(json.dumps(an))
    run("lesson", rd, sd, ep)
    T.check("resume: a changed anchors.json re-composites the shot", (rd / "shots-ov/clips/A1.mp4").stat().st_mtime_ns != m0)
    # one matcher in both tools (G-Eng r1): "Primitive streak" said as "the streak", "Marked cell" never matched by "cells"
    ep, rd, sd = world("lesson", 640, 360, {"H1": ["Primitive streak", "Marked cell"]}, n=(150,),
                       lines_by_shot={"H1": ["epiblast cells move to the streak and our marked one too"]})
    o = run("lesson", rd, sd, ep, dry=True)["overlay"]; L = {x["text"]: x for x in o["labels"]}
    T.check("label lands on its own word: streak → 'streak', Marked cell → 'marked' (not 'cells')", L["Primitive streak"]["spoken"] == "streak" and L["Marked cell"]["spoken"] == "marked", L)
    rc = RC.check("lesson", R.jload(ep / "script.json"), o, R.jload(rd / "timings.json"), R.jload(rd / "lesson-mix.json"), only={"MM3", "MM7"},
                  captions="WEBVTT\n\n00:00.000 --> 00:05.000\nepiblast cells move to the streak and our marked one too\n")
    T.check("render_check MM3 + MM7 pass with the same words", rc["items"]["MM3"]["auto"] == "pass" and rc["items"]["MM7"]["auto"] == "pass", (rc["items"]["MM3"], rc["items"]["MM7"]))
    tm = R.jload(rd / "timings.json"); w = tm["lines"]["H1L0"]["w"]; k = [x[0] for x in w].index("streak"); w[k - 1:k + 1] = [["the streak", w[k - 1][1], w[k][2]]]; R.jsave(rd / "timings.json", tm)
    o2 = run("lesson", rd, sd, ep, dry=True)["overlay"]; L2 = {x["text"]: x for x in o2["labels"]}
    rc2 = RC.check("lesson", R.jload(ep / "script.json"), o2, tm, R.jload(rd / "lesson-mix.json"), only={"MM3"})
    T.check("a timing token holding two words ('the streak') still lands the label, in both tools", L2["Primitive streak"]["spoken"] == "streak" and rc2["items"]["MM3"]["auto"] == "pass", (L2, rc2["items"]["MM3"]))
    # a label still on at the cut is carried even when the next shot says it again; dwell counts over the chain (G-Learn r1, G-Eng r1)
    ep, rd, sd = world("lesson", 640, 360, {"K1": ["Mesoderm"], "K2": ["Mesoderm"]}, n=(45, 120),
                       lines_by_shot={"K1": ["one two three four five mesoderm"], "K2": ["it spreads and the mesoderm grows wide"]})
    o = run("lesson", rd, sd, ep, dry=True); L = o["overlay"]["labels"]
    T.check("carried across the cut even though K2 says it again; no dwell error for the short first entry", len(L) == 2 and L[1].get("carry_of") == L[0]["id"]
            and abs(L[1]["t_in"] - 1.5) < 1e-3 and not o["errors"], (L, o["errors"]))
    gw = dict(n=(75, 75, 60), lines_by_shot={"G1": ["the mesoderm is here"], "G2": ["the endoderm is here"], "G3": ["and now all of it together"]})
    ep, rd, sd = world("lesson", 640, 360, {"G1": ["Mesoderm"], "G2": ["Endoderm"], "G3": ["Mesoderm", "Endoderm"]}, **gw)
    o = run("lesson", rd, sd, ep, dry=True)
    T.check("recall is opt-in: without render.json overlay.recall the label is not drawn (warning)", [x["text"] for x in o["overlay"]["labels"] if x["shot"] == "G3"] == ["Endoderm"]
            and any("overlay.recall" in w for w in o["overlay"]["warnings"]), o["overlay"]["warnings"])
    ep, rd, sd = world("lesson", 640, 360, {"G1": ["Mesoderm"], "G2": ["Endoderm"], "G3": ["Mesoderm", "Endoderm"]}, sov={"recall": ["Mesoderm"]}, **gw)
    o = run("lesson", rd, sd, ep, dry=True)["overlay"]; g3 = [x for x in o["labels"] if x["shot"] == "G3"]
    T.check("recall: a label named two shots back shows for the whole end-hold shot; the one still on is carried", [x["text"] for x in g3] == ["Mesoderm", "Endoderm"]
            and g3[0].get("recall") and g3[0]["carry_of"] == "lb1" and abs(g3[0]["t_in"] - 5.0) < 1e-3 and abs(g3[0]["t_out"] - 7.0) < 1e-3 and g3[0]["dim_at"] == g3[0]["t_in"]
            and not g3[1].get("recall") and g3[1]["carry_of"] == "lb2", g3)
    # round 2: a recall carried on stays a recall; a recall the voice then names lands fresh; a carry the voice names again brightens (lift)
    gw4 = dict(n=(75, 75, 60, 60), lines_by_shot={"G1": ["the mesoderm is here"], "G2": ["the endoderm is here"], "G3": ["and now all of it together"], "G4": ["still holding on here"]})
    ep, rd, sd = world("lesson", 640, 360, {"G1": ["Mesoderm"], "G2": ["Endoderm"], "G3": ["Mesoderm"], "G4": ["Mesoderm"]}, sov={"recall": ["Mesoderm"]}, **gw4)
    o = run("lesson", rd, sd, ep, dry=True)["overlay"]; g4 = [x for x in o["labels"] if x["shot"] == "G4"]
    rc = RC.check("lesson", R.jload(ep / "script.json"), o, R.jload(rd / "timings.json"), R.jload(rd / "lesson-mix.json"), only={"MM3", "MM4", "MM7"})
    T.check("a carry out of a recall stays a recall; render_check MM3 + MM4 pass and MM7 lists it", g4 and g4[0].get("recall") and rc["items"]["MM3"]["auto"] == "pass"
            and rc["items"]["MM4"]["auto"] == "pass" and g4[0]["id"] in rc["items"]["MM7"]["note"], (g4, {k: rc["items"][k] for k in ("MM3", "MM4", "MM7")}))
    gw4["lines_by_shot"]["G4"] = ["here the mesoderm is named"]
    ep, rd, sd = world("lesson", 640, 360, {"G1": ["Mesoderm"], "G2": ["Endoderm"], "G3": ["Mesoderm"], "G4": ["Mesoderm"]}, sov={"recall": ["Mesoderm"]}, **gw4)
    g4 = [x for x in run("lesson", rd, sd, ep, dry=True)["overlay"]["labels"] if x["shot"] == "G4"]
    T.check("a recall the voice then names lands fresh on its word (G-Learn r2)", g4 and not g4[0].get("carry_of") and g4[0]["spoken"] == "mesoderm" and g4[0]["t_in"] > 7.0, g4)
    ep, rd, sd = world("lesson", 640, 360, {"K1": ["Mesoderm"], "K2": ["Mesoderm"]}, n=(45, 120),
                       lines_by_shot={"K1": ["one two three four five mesoderm"], "K2": ["it spreads and the mesoderm grows wide"]})
    k2 = [x for x in run("lesson", rd, sd, ep, dry=True)["overlay"]["labels"] if x["shot"] == "K2"]
    T.check("a carried label brightens (lift) when the voice names it again", k2 and k2[0].get("lift") and k2[0]["lift"][0] > 1.5, k2)
    # round 2: a frame where the moving dot breaks the 12 % rule is an error in overlay.json AND the shots-ov log, and a re-run repeats it
    ep, rd, sd = world("lesson", 640, 360, {"M1": ["Endoderm"]}, n=(90,), lines_by_shot={"M1": ["the endoderm forms now and moves"]})
    an = R.jload(sd / "frames/M1/anchors.json")
    for k, f in an["frames"].items():
        u = (int(k) - 1) / 89; f["anchors"]["endoderm"] = [0.66 + 0.8 * max(0.0, 1 - abs(u - 0.8) / 0.08), 0.58]   # swings off the frame between the sampled frames
    (sd / "frames/M1/anchors.json").write_text(json.dumps(an))
    r1 = run("lesson", rd, sd, ep); lg = R.jload(rd / "shots-ov/shots-log.json"); r2 = run("lesson", rd, sd, ep)
    r3 = run("lesson", rd, sd, ep, only={"none"}); lg3 = R.jload(rd / "shots-ov/shots-log.json")
    T.check("--only other shots: the stored frame error still reaches the shots-ov log (G-Eng r3)", any("frame:" in e for e in r3["errors"]) and any("frame:" in e for e in lg3["errors"]), lg3["errors"])
    T.check("moving dot breaking ≤ 12 % → error in overlay.json + shots-ov log; a skipped re-run repeats it",
            any("frame:" in e for e in r1["errors"]) and any("frame:" in e for e in lg["errors"]) and any("frame:" in e for e in r2["errors"])
            and R.jload(rd / "overlay.json")["errors"] and lg["overlay"] == R.sha256(rd / "overlay.json"), (r1["errors"], lg["errors"], r2["errors"]))
    # 2. Short: band 38–75 %, ≤ 3 at once, Short dwell, burned captions flag
    ep, rd, sd = world("short", 360, 640, {"B1": ["Mesoderm", "Endoderm", "Epiblast", "Primitive streak"]},
                       lines_by_shot={"B1": ["mesoderm then endoderm then epiblast then the streak now"]}, n=(180,), tag="Time compressed", tag2="Not to scale")
    r = run("short", rd, sd, ep, preview=True); o = R.jload(rd / "overlay.json"); L = o["labels"]
    T.check("--preview: track only, no clips", not (rd / "shots-ov/clips").exists())
    T.check("Short labels inside the 38–75 % band", all(0.38 * 640 - 0.5 <= x["box"][1] and x["box"][3] <= 0.75 * 640 + 0.5 for x in L), [x["box"] for x in L])
    ev = sorted([(x["t_in"], 1) for x in L] + [(x["t_out"], -1) for x in L]); mx = max(np.cumsum([e[1] for e in ev]))
    T.check("Short: ≤ 3 labels at once (the oldest leaves)", mx <= 3, ev)
    T.check("tag picked by the §15 order (Not to scale beats Time compressed)", any(s["kind"] == "tag" and s["text"] == "Not to scale" for s in o["strings"]), o["strings"])
    T.check("Short: burned_captions true, no title string", o["burned_captions"] and not any(s["kind"] == "title" for s in o["strings"]))
    an = R.jload(sd / "frames/B1/anchors.json"); [f.update(bbox=[0.2, 0.3, 0.95, 0.8]) for f in an["frames"].values()]; (sd / "frames/B1/anchors.json").write_text(json.dumps(an))
    w = run("short", rd, sd, ep, dry=True)["overlay"]["warnings"]
    T.check("Short framing: action rail + subject past the caption band → warnings", any("action rail" in x for x in w) and any("outside the" in x for x in w), w)
    # 2b. Short scale-bar row ≤ bands.json short.axes_max_w on every frame (OSB, R1b G-Art 19 Dec 2026: 35–46 % through push-ins)
    push = lambda u: 0.07 + 0.23 * max(0.0, (u - 0.9) / 0.1)   # noqa: E731  — mid frame 0.7 W/mm, last frame 3 W/mm (mm_per_unit 0.1)
    ep, rd, sd = world("short", 360, 640, {"P1": ["Mesoderm"]}, lines_by_shot={"P1": ["the mesoderm forms here and spreads now"]}, n=(90,), ppu=push)
    ink = Ink(360, 640, "short"); lim = bar_limit(ink, "short")
    T.check("(the old pick: 0.1 mm, 6–16 % at the mid frame, would reach past 30 % at the last frame)", bar_geom(ink, "short", "0.1 mm", 0.1 * 3 * 360)[3] > lim)
    r = run("short", rd, sd, ep, stills=True); o = R.jload(rd / "overlay.json")
    bars = [s for s in o["strings"] if s["text"].endswith(" mm")]
    T.check("push-in: the bar's mm fits at the shot's largest scale (0.05 mm), no errors", [s["text"] for s in bars] == ["0.05 mm"] and not r["errors"], (bars, r["errors"]))
    fr = R.jload(sd / "frames/P1/anchors.json")["frames"]
    rows = [bar_geom(ink, "short", "0.05 mm", 0.05 / 0.1 * f["px_per_unit"])[3] / 360 for f in fr.values()]
    T.check("every frame: scale-bar row (chip above the bar) ≤ 30 % of the width, inside the axes band", max(rows) <= BANDS["short"]["axes_max_w"] + 1e-9
            and bar_geom(ink, "short", "0.05 mm", 108)[1] + bar_h(ink) + 1 <= BANDS["short"]["axes"][1] * 640, max(rows))
    g = globals(); pick0 = g["pick_bar_mm"]; g["pick_bar_mm"] = lambda *a: 1   # force a too-long bar (0.7 W at the mid frame) past the pick
    try:
        r = run("short", rd, sd, ep, stills=True, preview=True)
    finally:
        g["pick_bar_mm"] = pick0
    T.check("a scale-bar row over axes_max_w on a frame → overlay error (run() errors)", any("frame:" in e and "scale-bar row" in e and "axes_max_w" in e for e in r["errors"]), r["errors"])
    ep, rd, sd = world("short", 360, 640, {"P2": ["Mesoderm"]}, lines_by_shot={"P2": ["the mesoderm forms here and spreads now"]}, n=(60,), ppu=lambda u: 0.1 + 4.9 * u)
    r = run("short", rd, sd, ep, dry=True)
    T.check("no mm fits the row at the largest scale → error", any("no scale-bar length fits" in e for e in r["errors"]), r["errors"])
    # 2c. the stamp changes at the cut, not a frame after it (R1b SS3: frame 1 still the last shot's stage)
    ep, rd, sd = world("short", 360, 640, {"Q1": [], "Q2": []}, n=(45, 60))
    an = R.jload(sd / "frames/Q2/anchors.json")
    for k, f in an["frames"].items():
        f["day"] = 15 if k == "1" else 16
    (sd / "frames/Q2/anchors.json").write_text(json.dumps(an))
    st = [s for s in run("short", rd, sd, ep, dry=True)["overlay"]["strings"] if s["text"].startswith("Day")]
    T.check("a 1-frame stamp run at the shot start folds into the next: Day 15 ends at the cut, Day 16 starts there",
            [(s["text"], s["t0"], s["t1"]) for s in st] == [("Day 15", 0.0, 1.5), ("Day 16", 1.5, 3.5)], st)
    for k, f in an["frames"].items():
        f["day"] = 14 if k == "1" else 16
    (sd / "frames/Q2/anchors.json").write_text(json.dumps(an))
    st = [s for s in run("short", rd, sd, ep, dry=True)["overlay"]["strings"] if s["text"].startswith("Day")]
    T.check("a short first run with NEW text (not the last shot's stamp) is kept",
            [s["text"] for s in st] == ["Day 15", "Day 14", "Day 16"] and abs(st[1]["t1"] - st[1]["t0"] - 1 / 30) < 2e-3, st)
    # 2d. V06 (R1b.q9): a picture with no age (S21, a 2D diagram: day 0, no stage, no size) never reads "Day 0"; overlay.stamps gives its text
    for why, sov_, age, want, err in (("no age, no overlay.stamps → no stamp, a warning", None, (0, "", None), [], None),
                                      ("no age + overlay.stamps → that text for the whole shot", {"stamps": {"D1": "Fetus / newborn"}}, (0, "", None), [("Fetus / newborn", 0.0, 2.0)], None),
                                      ("a real day keeps its stamp; overlay.stamps on it is an error (B2)", {"stamps": {"D1": "Fetus / newborn"}}, (17, "CS07", 1.5), [("Day 17 · CS07", 0.0, 2.0)], "overlay.stamps"),
                                      ("day 0 with a size (fertilization) still reads Day 0", None, (0, "", 0.1), [("Day 0", 0.0, 2.0)], None)):
        ep, rd, sd = world("lesson", 640, 360, {"D1": []}, n=(60,), rov=sov_)
        an = R.jload(sd / "frames/D1/anchors.json"); an["mm_per_unit"] = None
        for f in an["frames"].values():
            f["day"], f["stage"], f["size_mm"] = age
        (sd / "frames/D1/anchors.json").write_text(json.dumps(an))
        r = run("lesson", rd, sd, ep, dry=True); st = [(s["text"], s["t0"], s["t1"]) for s in r["overlay"]["strings"] if s["kind"] == "stamp"]
        T.check(f"stamp: {why}", st == want and any(err in e for e in r["errors"]) if err else st == want and not r["errors"]
                and any("no stamp drawn" in w for w in r["overlay"]["warnings"]) == (not want), (st, r["errors"], r["overlay"]["warnings"]))
    # 3. render.json overlay.tag overrides the order (S14: Time compressed while the day counts back)
    ep, rd, sd = world("lesson", 640, 360, {"C1": ["Mesoderm"]}, tag="Exaggerated for clarity", tag2="Time compressed", sov={"tag": "Time compressed", "lead": True})
    o = run("lesson", rd, sd, ep, dry=True)["overlay"]
    T.check("render.json overlay.tag wins", [s["text"] for s in o["strings"] if s["kind"] == "tag"] == ["Time compressed"], o["strings"])
    T.check("lead: fade-in 0.3 s before the word", abs(o["labels"][0]["t_full"] - o["labels"][0]["t_in"] - 0.3) < 1e-6 and o["labels"][0]["t_in"] < 0.4, o["labels"][0])
    # LOB: overlay.<cut> overrides one cut only; overlay.structure.<cut> is the labelled structure's box (MM2's subject)
    ep, rd, sd = world("lesson", 640, 360, {"C1": ["Mesoderm"]}, sov={"tag": "Not to scale", "general": {"tag": "Simplified"}, "lesson": {"tag": "Time compressed"},
                                                                     "structure": {"lesson": {"Mesoderm": [0.0, 0.0, 1.0, 1.0]}}})
    o = run("lesson", rd, sd, ep, dry=True)["overlay"]
    for nc in (False, True):
        ep, rd, sd = world("lesson", 640, 360, {"N1": ["Mesoderm"], "N2": ["Mesoderm"]}, n=(60, 120),
                           lines_by_shot={"N1": ["the mesoderm forms here now"], "N2": ["tap the layer now please", "the middle layer mesoderm"]},
                           sov={"no_carry": ["Mesoderm"]} if nc else None)
        o2 = run("lesson", rd, sd, ep, dry=True)["overlay"]; l2 = [x for x in o2["labels"] if x["shot"] == "N2"]
        if nc:
            T.check("no_carry: the label lands on its word in the second line, never carried in at the cut", l2 and not l2[0].get("carry_of") and l2[0]["t_in"] > 2.0 + 1.5, l2)
        else:
            T.check("(control) without no_carry the label carries in at the cut", l2 and l2[0].get("carry_of") and abs(l2[0]["t_in"] - 2.0) < 1e-3, l2)
    ep, rd, sd = world("lesson", 640, 360, {"N1": ["Mesoderm"], "N2": ["Mesoderm"]}, n=(60, 120),
                       lines_by_shot={"N1": ["the mesoderm forms here now"], "N2": ["tap the layer now please", "the middle layer mesoderm"]},
                       sov={"lesson": {"drop": ["Mesoderm"]}})
    o3 = run("lesson", rd, sd, ep, dry=True)["overlay"]
    T.check("overlay.lesson.drop leaves the label out of the cut (S10 Marked cell, G-Art r1)", not [x for x in o3["labels"] if x["text"] == "Mesoderm"], o3["labels"])
    T.check("overlay.lesson {…} overrides for the Lesson only", [s["text"] for s in o["strings"] if s["kind"] == "tag"] == ["Time compressed"], o["strings"])
    T.check("overlay.structure.lesson becomes the label's subject box (MM2 dot inside)", o["labels"] and o["labels"][0]["subject"] == [0.0, 0.0, 640.0, 360.0], o["labels"][:1])
    # SPM: dot inside the subject's box (MM2) — SS4 lb3 'Mesoderm' sat on a sheet point outside the ringed cell's box
    def subj_world(sov=None):
        ep, rd, sd = world("short", 360, 640, {"M1": ["Mesoderm"]}, n=(90,), sov=sov)
        af = sd / "frames/M1/anchors.json"; aj = json.loads(af.read_text())
        for fr_ in aj["frames"].values():
            fr_["bbox"] = [0.40, 0.45, 0.55, 0.60]; fr_["anchors"]["mesoderm"] = [0.25, 0.52]; fr_["anchors"]["cell"] = [0.47, 0.52]
        af.write_text(json.dumps(aj)); return ep, rd, sd
    ep, rd, sd = subj_world()
    def mm2(ep, rd, o):
        return RC.check("short", R.jload(ep / "script.json"), o, R.jload(rd / "timings.json"), R.jload(rd / "short-mix.json"), only={"MM2"})["items"]["MM2"]
    o = run("short", rd, sd, ep, dry=True)["overlay"]
    T.check("anchor outside the subject box → MM2 warning (names the render.json hook)", any("outside the subject" in w and "overlay.anchor" in w for w in o["warnings"]), o["warnings"])
    T.check("… and render_check MM2 fails it (the R1b failure, reproduced)", any("outside its structure" in x for x in mm2(ep, rd, o)["fails"]), mm2(ep, rd, o))
    ep, rd, sd = subj_world(sov={"anchor": {"Mesoderm": ["cell"]}})
    o = run("short", rd, sd, ep, dry=True)["overlay"]; lb_ = o["labels"][0]
    T.check("render.json overlay.anchor → dot on our cell, inside the box, no warning", lb_["anchor"] == "cell" and box_dist(lb_["dot"], lb_["subject"]) == 0
            and not any("outside the subject" in w for w in o["warnings"]), (lb_, o["warnings"]))
    T.check("… and render_check MM2 has no fail", not mm2(ep, rd, o)["fails"], mm2(ep, rd, o))
    ep, rd, sd = subj_world(sov={"anchor": {"Mesoderm": ["mesoderm", "cell"]}})
    lb_ = run("short", rd, sd, ep, dry=True)["overlay"]["labels"][0]
    T.check("two anchors: the one inside the subject box wins", lb_["anchor"] == "cell", lb_)
    ep, rd, sd = subj_world(sov={"anchor": {"Mesoderm": ["cell>mesoderm"]}})
    o = run("short", rd, sd, ep, dry=True)["overlay"]; lb_ = o["labels"][0]
    T.check("rim anchor 'cell>mesoderm': dot inside the box, on the rim side toward the sheet, MM2 clean", lb_["anchor"] == "cell>mesoderm"
            and box_dist(lb_["dot"], lb_["subject"]) == 0 and lb_["dot"][0] < 0.47 * 360 and not mm2(ep, rd, o)["fails"], (lb_, mm2(ep, rd, o)))
    T.check("rim_point: 80 % of the way to the box edge; A outside the box → None", rim_point([0.5, 0.5], [0.0, 0.5], [0.4, 0.4, 0.6, 0.6]) == [0.42, 0.5]
            and rim_point([0.3, 0.5], [0.0, 0.5], [0.4, 0.4, 0.6, 0.6]) is None)
    T.check("rim_point edges: vertical ray, A on the edge (stays A), B = A → None", rim_point([0.5, 0.5], [0.5, 0.9], [0.4, 0.4, 0.6, 0.6]) == [0.5, 0.58]
            and rim_point([0.6, 0.5], [0.9, 0.5], [0.4, 0.4, 0.6, 0.6]) == [0.6, 0.5] and rim_point([0.5, 0.5], [0.5, 0.5], [0.4, 0.4, 0.6, 0.6]) is None)
    # SS4A: a RIM_R anchor's dot on A's own rim (R1b G-Art FAIL x2: RIM_AT put SS4's dot on the ring; the chip sat on the cell)
    T.check("rim_point with A's radius: RIM_ON × r px from A toward B, in px (W ≠ H)",
            rim_point([0.5, 0.5], [0.0, 0.5], [0.4, 0.4, 0.6, 0.6], r_px=10, size=(100, 200)) == [round(0.5 - 9.5 / 100, 4), 0.5]
            and rim_point([0.5, 0.5], [0.5, 0.9], [0.4, 0.4, 0.6, 0.6], r_px=10, size=(100, 200)) == [0.5, round(0.5 + 9.5 / 200, 4)]
            and rim_point([0.5, 0.5], [0.5, 0.5], [0.4, 0.4, 0.6, 0.6], r_px=10, size=(100, 200)) is None
            and rim_point([0.3, 0.5], [0.0, 0.5], [0.4, 0.4, 0.6, 0.6], r_px=10, size=(100, 200)) == [round(0.3 - 9.5 / 100, 4), 0.5])   # LOB: no box needed

    def cell_world(r_px=45.0, meso=(0.9, 0.54)):
        """the SS4 close-up in small: a big ringed cell mid-frame, the meso sheet to its right, a wide subject box"""
        ep, rd, sd = world("short", 360, 640, {"M1": ["Mesoderm"]}, n=(90,), sov={"anchor": {"Mesoderm": ["cell>mesoderm_b"]}})
        af = sd / "frames/M1/anchors.json"; aj = json.loads(af.read_text())
        for fr_ in aj["frames"].values():
            fr_["bbox"] = [0.2, 0.38, 0.8, 0.75]; fr_["anchors"] = {"cell": [0.5, 0.55], "mesoderm_b": list(meso)}; fr_["px_per_unit"] = r_px / D.MARKED_R
        af.write_text(json.dumps(aj)); return ep, rd, sd
    ep, rd, sd = cell_world()
    r = run("short", rd, sd, ep, stills=True); o = R.jload(rd / "overlay.json"); lb_ = o["labels"][0]
    c_ = [0.5 * 360, 0.55 * 640]; rr = math.hypot(lb_["dot"][0] - c_[0], lb_["dot"][1] - c_[1])
    T.check("rim anchor on the cell's own rim: dot RIM_ON × r from the centre (not RIM_AT of the box: that lands on the ring)",
            abs(rr - RIM_ON * 45) < 1.0 and lb_["dot"][0] > c_[0] and box_dist(lb_["dot"], lb_["subject"]) == 0, (rr, lb_))
    T.check("… the text never covers the cell, ≤ 12 %, no errors (stills + clip)", box_dist(c_, lb_["box"]) >= 45 and box_dist(lb_["dot"], lb_["box"]) <= 0.12 * 360
            and not r["errors"], (lb_, r["errors"]))
    T.check("… toward the sheet the text has no room (action rail), so the dot turns the least that finds a place", rim_turn(lb_["anchor"]) == 15
            and lb_["anchor"].startswith("cell>mesoderm_b@"), lb_["anchor"])
    T.check("… render_check MM2 clean", not mm2(ep, rd, o)["fails"], mm2(ep, rd, o))
    T.check("… the turned dot tracks in the clip render (run() derives the @ key, no missing-anchor checks)", not any("missing" in w for w in r.get("checks", [])), r.get("checks"))
    ep, rd, sd = cell_world(r_px=20, meso=(0.5, 0.40))
    lb_ = run("short", rd, sd, ep, dry=True)["overlay"]["labels"][0]
    T.check("room toward B → no turn (dot on the A→B line)", lb_["anchor"] == "cell>mesoderm_b" and abs(lb_["dot"][1] - (0.55 * 640 - RIM_ON * 20)) < 0.6, lb_)
    c_ = [0.5 * 360, 0.55 * 640]; ro0 = globals()["RING_OUT"]; globals()["RING_OUT"] = 1e-9      # ring preference off: the nearest place, as before SS4A
    try:
        lbn = run("short", rd, sd, ep, dry=True)["overlay"]["labels"][0]
    finally:
        globals()["RING_OUT"] = ro0
    T.check("… of the places left, the one over less of the accent ring than the nearest place", ring_cover(lb_["box"], (c_, 20)) < ring_cover(lbn["box"], (c_, 20))
            and box_dist(lb_["dot"], lb_["box"]) <= 0.12 * 360, (ring_cover(lb_["box"], (c_, 20)), ring_cover(lbn["box"], (c_, 20))))
    fr1 = {1: {"anchors": {"cell": [0.5, 0.55], "mesoderm_b": [0.9, 0.54]}, "bbox": [0.2, 0.38, 0.8, 0.75], "px_per_unit": 45 / D.MARKED_R}}
    T.check("derive_anchors without a size keeps the box share, no turned keys (old callers)",
            derive_anchors(fr1, ["cell>mesoderm_b"])[1]["anchors"]["cell>mesoderm_b"][0] > 0.7 and not any("@" in k for k in fr1[1]["anchors"]))
    rim0 = globals()["RIM_R"]; globals()["RIM_R"] = {}
    try:
        fr1[1]["anchors"] = {"cell": [0.5, 0.55], "mesoderm_b": [0.9, 0.54]}; derive_anchors(fr1, ["cell>mesoderm_b"], [360, 640])
    finally:
        globals()["RIM_R"] = rim0
    T.check("an A with no RIM_R entry → the old RIM_AT box share (other anchors unchanged)", fr1[1]["anchors"]["cell>mesoderm_b"][0] == round(0.5 + 0.4 * 0.75 * 0.8, 4), fr1)
    chk = []; _, pl, _, ink_ = build("short", rd, sd, ep); L_ = pl["M1"]["labels"][0]
    L_["_off"] = [c_[0] - 10 - L_["dot"][0], c_[1] - 10 - L_["dot"][1]]      # the text moved onto the cell
    ff = R.jload(sd / "frames/M1/anchors.json")["frames"]["45"]; derive_anchors({1: ff}, ["cell>mesoderm_b"], [360, 640])
    compose(Image.new("RGBA", (360, 640)), L_["t_full"], "M1", pl, ink_, "short", ff, chk)
    T.check("a label box moved onto the cell → a per-frame check (an error in the shots-ov log)", any("own disc (cell)" in x for x in chk), chk)
    ep, rd, sd = subj_world(sov={"lead": True})
    o = run("short", rd, sd, ep, dry=True)["overlay"]
    T.check("no overlay.anchor → placement as before (opt-in), the outside dot still warned", o["labels"][0]["anchor"] == "mesoderm"
            and any("outside the subject" in w for w in o["warnings"]), o["labels"][0])
    ep, rd, sd = subj_world(sov={"anchor": {"Mesoderm": ["nucleus"]}})
    T.check("overlay.anchor naming a missing anchor → error", any("no anchor ['nucleus']" in e for e in run("short", rd, sd, ep, dry=True)["errors"]))
    # 4. errors: dwell under the limit, no anchors, unknown label
    ep, rd, sd = world("lesson", 640, 360, {"D1": ["Mesoderm"]}, lines_by_shot={"D1": ["one two three four five six seven mesoderm"]}, n=(45,))
    r = run("lesson", rd, sd, ep, dry=True)
    T.check("dwell < 1.5 s at the shot end → error", any("dwell" in e for e in r["errors"]), r["errors"])
    ep, rd, sd = world("lesson", 640, 360, {"E1": ["Mesoderm"]}, anchors_missing=True)
    T.check("no anchor → error", any("no anchor" in e for e in run("lesson", rd, sd, ep, dry=True)["errors"]))
    ep, rd, sd = world("lesson", 640, 360, {"F1": ["Somite"]})
    T.check("label without a LABELS entry → error", any("LABELS" in e for e in run("lesson", rd, sd, ep, dry=True)["errors"]))
    # 5. one config: captions.py reads the Short caption top from bands.json
    import captions as CP
    T.check("captions.ASS_TOP = bands.json short.caption_top (D-119, one config)", CP.ASS_TOP == BANDS["short"]["caption_top"] == BANDS["short"]["caption"][0])
    # LOB 22 Dec 2026: derived anchors, sticky ones, fixed points, own-rim dot without a box, string frame test, title at the cut
    fx = {i: {"anchors": {"streak": [0.5, 0.4], "node": [0.5, 0.2], "endoderm": [0.5, 0.5], "hypoblast": [0.5, (0.6, 0.8, 1.6, 0.8, 0.8)[i]], "cell": [0.3, 0.5]},
              "bbox": [0.2, 0.1, 0.8, 0.9], "px_per_unit": 400} for i in range(5)}
    made = derive_extra(fx, ["streak_tail", "hypoblast_in", "node_vis", "meso_top", "cell>cell_dn", "pin"], [1920, 1080], {"pin": [0.1, 0.2]})
    T.check("derive_extra: streak_tail on the groove 60 % to the box bottom", fx[0]["anchors"]["streak_tail"] == [0.5, 0.7], fx[0]["anchors"])
    T.check("derive_extra: node_vis lowered under the title band", fx[0]["anchors"]["node_vis"] == [0.5, 0.24])
    T.check("derive_extra: meso_top a quarter of the way node → streak", fx[0]["anchors"]["meso_top"] == [0.5, 0.25])
    T.check("derive_extra: hypoblast_in sticky — gone once it leaves the frame, never back",
            ["hypoblast_in" in fx[i]["anchors"] for i in range(5)] == [True, True, False, False, False], [fx[i]["anchors"].get("hypoblast_in") for i in range(5)])
    T.check("derive_extra: fixed overlay.points + the B of a rim key are made", fx[2]["anchors"]["pin"] == [0.1, 0.2] and "cell_dn" in fx[2]["anchors"] and set(made) >= {"pin", "cell_dn"}, made)
    rp = rim_point([0.9, 0.5], [0.9, 0.7], [0.2, 0.1, 0.8, 0.9], r_px=40, size=[1920, 1080])
    T.check("rim_point: an own-rim dot needs no subject box (S08's cell leaves it)", rp == [0.9, round(0.5 + 38 / 1080, 4)], rp)
    T.check("rim_point: a box-share dot outside the box is still None", rim_point([0.9, 0.5], [0.9, 0.7], [0.2, 0.1, 0.8, 0.9]) is None)
    from PIL import Image as _I
    ik = Ink(640, 360, "lesson"); ik.fps = 30; t0 = 24.0666667
    pl = {"X": {"labels": [], "strings": [{"text": "Not to scale", "kind": "tag", "t0": round(t0, 3), "t1": round(t0 + 1, 3), "slot": "tag"}]}}
    im = _I.new("RGBA", (640, 360), (0, 0, 0, 255)); compose(im, t0, "X", pl, ik, "lesson", None, [])
    im2 = _I.new("RGBA", (640, 360), (0, 0, 0, 255)); compose(im2, t0 + 1 - 1 / 30 + 1e-4, "X", pl, ik, "lesson", None, [])
    im3 = _I.new("RGBA", (640, 360), (0, 0, 0, 255)); compose(im3, t0 + 1, "X", pl, ik, "lesson", None, [])
    T.check("blink: a string rounded up 0.3 ms still draws on the shot's first frame and its last, not the next shot's first",
            im.getbbox() is not None and im.convert("L").getextrema()[1] > 0 and im2.convert("L").getextrema()[1] > 0 and im3.convert("L").getextrema()[1] == 0)
    # LOB G-Art r1: a carried label whose t_in was rounded up 0.3 ms still draws on the cut's first frame; a fading one starts from 0
    cl = {"t_in": round(t0, 3), "t_full": round(t0, 3), "t_out": t0 + 2, "_shot_end": False}
    fl = {"t_in": round(t0, 3), "t_full": round(t0, 3) + 0.3, "t_out": t0 + 2, "_shot_end": False}
    T.check("carry blink: alpha 1 on the cut's first frame with half-frame slack (0 without)",
            alpha_of(cl, t0, 0.5 / 30) == 1.0 and alpha_of(cl, t0) == 0.0 and alpha_of(fl, t0, 0.5 / 30) == 0.0, [alpha_of(cl, t0, 0.5 / 30), alpha_of(fl, t0, 0.5 / 30)])
    # S10C (R1b.q8 = B, D-145): overlay.corner_fade — the corner strings hide together while our cell's ring is near any of them
    def cf_case(near, n=150, stamps=(("Day 15", 0, 5.0),), slots=("part", "stamp"), cut="lesson"):
        ik = Ink(1920, 1080, cut); ik.fps = 30; ppu = 100 / (RIM_R["cell"] * RING_OUT)    # ring outer edge 100 px
        fr = {i: {"anchors": {"cell": [0.2, 0.3] if near(i) else [0.8, 0.5]}, "px_per_unit": ppu} for i in range(n)}
        sp = {"strings": [{"text": "Test · Part 1", "kind": "part", "t0": 0.0, "t1": 5.0, "slot": "part"},
                          {"text": "Idea", "kind": "title", "t0": 0.0, "t1": 5.0, "slot": "title"}]
              + [{"text": tx, "kind": "stamp", "t0": a, "t1": b, "slot": "stamp"} for tx, a, b in stamps]}
        er, wr = [], []
        corner_fade("X", sp, {"corner_fade": list(slots)}, {"t0": 0.0, "t1": n / 30}, list(range(n)), fr, ik, cut, er, wr)
        return sp, er, wr, ik
    sp, er, wr, ik = cf_case(lambda i: 30 <= i < 75)
    hid = {s["kind"]: s.get("hide") for s in sp["strings"]}
    T.check("corner_fade: the ring near the Part chip hides the Part chip AND the stamp together (1.0–2.5 s), not the title",
            hid["part"] == [[1.0, 2.5]] and hid["stamp"] == [[1.0, 2.5]] and hid["title"] is None and not er, [hid, er])
    s0 = sp["strings"][0]
    T.check("corner_fade alpha: 0 inside, fades out over TIMING fade before, back in after",
            hide_alpha(s0, 1.7) == 0.0 and abs(hide_alpha(s0, 0.85) - 0.5) < 1e-6 and hide_alpha(s0, 0.6) == 1.0 and abs(hide_alpha(s0, 2.65) - 0.5) < 1e-6
            and hide_alpha(s0, 2.9) == 1.0, [hide_alpha(s0, x) for x in (0.6, 0.85, 1.7, 2.65, 2.9)])
    sp2, er2, _, _ = cf_case(lambda i: 30 <= i < 45 or 55 <= i < 75)
    T.check("corner_fade: two near spans under CORNER_MERGE_S apart are one hide (no flicker)", sp2["strings"][0].get("hide") == [[1.0, 2.5]], sp2["strings"][0].get("hide"))
    _, er3, _, _ = cf_case(lambda i: 10 <= i < 120)
    T.check("corner_fade: a hide over CORNER_MAX_S is an error (B2)", any("> 3.0 s" in e for e in er3), er3)
    _, er4, _, _ = cf_case(lambda i: 30 <= i < 75, stamps=(("Day 15", 0, 2.0), ("Day 16", 2.0, 5.0)))
    T.check("corner_fade: a stamp that changes inside the hide is an error (B2: no day change goes unseen)", any("changes inside" in e for e in er4), er4)
    _, er5, _, _ = cf_case(lambda i: 30 <= i < 75, slots=("part", "tag"))
    _, er6, _, _ = cf_case(lambda i: 30 <= i < 75, cut="short")
    T.check("corner_fade: a non-corner slot or a Short cut is an error", any("slots must be" in e for e in er5) and any("slots must be" in e for e in er6), [er5, er6])
    _, er7, wr7, _ = cf_case(lambda i: False)
    T.check("corner_fade: a ring that never comes near warns (drop the field), hides nothing", not er7 and any("never reaches" in w for w in wr7), wr7)
    pl = {"X": {"labels": [], "strings": [dict(s, hide=[[1.0, 2.5]]) for s in sp["strings"] if s["kind"] == "part"]}}
    pb = corner_box(ik, "lesson", "part", "Test · Part 1")
    def part_ink(t):
        im = _I.new("RGBA", (1920, 1080), (0, 0, 0, 255)); compose(im, t, "X", pl, ik, "lesson", None, [])
        return im.crop([int(v) for v in pb]).convert("L").getextrema()[1]
    T.check("corner_fade draw: the Part chip is drawn in corner_box before the hide and gone inside it",
            part_ink(0.2) > 0 and part_ink(1.7) == 0, [part_ink(0.2), part_ink(1.7)])
    # S1 scripts commit, 28 Dec 2026: rings drawn here · "≈" from the fallback font · an episode's own labels
    def ring_world(ring, rov=None, f=(0, 1)):
        ep, rd, sd = world("lesson", 640, 360, {"R1": []}, rov=rov); rj = R.jload(ep / "render.json")
        rj["shots"]["R1"]["segs"] = ([{"f": [0, f[0]]}] if f[0] else []) + [{"f": list(f), "ring": ring}]; R.jsave(ep / "render.json", rj)
        return ep, rd, sd
    accent = tuple(int(TOK["accent"].lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    def plum(im):
        a_ = np.asarray(im.convert("RGB")).astype(int); ys, xs = np.nonzero(np.abs(a_ - np.array(accent)).sum(-1) < 40)
        return (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())) if len(xs) else None
    ep, rd, sd = ring_world("streak-x", rov={"rings": {"streak-x": 0.3}})
    an_ = R.jload(sd / "frames/R1/anchors.json")
    for q in an_["frames"].values():
        q["anchors"]["streak-x"] = [0.5, 0.5]
    R.jsave(sd / "frames/R1/anchors.json", an_)
    o_, pl, _, ik = build("lesson", rd, sd, ep); fr_ = an_["frames"]["1"]; r_px = 0.3 * fr_["px_per_unit"]
    def shot_at(t, fr=fr_, pl=None, chk=None):
        im = Image.new("RGBA", (640, 360), (90, 90, 90, 255)); compose(im, t, "R1", pl, ik, "lesson", fr, chk if chk is not None else []); return im
    bx = plum(shot_at(0.5, pl=pl)); want = [320 - r_px, 180 - r_px, 320 + r_px, 180 + r_px]
    T.check("ring on a named anchor (overlay.rings): plum circle, radius × px_per_unit, round its anchor", not o_["errors"] and bx and all(abs(a_ - b_) <= 3 for a_, b_ in zip(bx, want)), [bx, want, o_["errors"]])
    T.check("… the same span is in overlay.json for MM6", len(o_["rings"]) == 1, o_["rings"])
    chk = []; shot_at(0.5, fr={"anchors": {}, "px_per_unit": 100}, pl=pl, chk=chk)
    T.check("… its anchor gone on a frame → hidden, reported", any("ring hidden" in m for m in chk), chk)
    ep, rd, sd = ring_world("streak-x", rov={"rings": {"streak-x": 0.3}}, f=(0.5, 1)); R.jsave(sd / "frames/R1/anchors.json", an_)
    _, pl2, _, _ = build("lesson", rd, sd, ep); g0 = pl2["R1"]["rings"][0]
    T.check("… starting mid-shot: absent before, fades in, then full", plum(shot_at(g0["t0"] - 0.1, pl=pl2)) is None and plum(shot_at(g0["t0"] + 0.05, pl=pl2)) is None and plum(shot_at(g0["t0"] + 0.4, pl=pl2)), g0)
    ep, rd, sd = ring_world("nobody")
    T.check("a ring nobody draws → error", any("drawn by nobody" in e for e in build("lesson", rd, sd, ep)[0]["errors"]))
    ep, rd, sd = ring_world("s9-lower-edge")
    T.check("a ring whose anchor is not in anchors.json → error", any("no such anchor" in e for e in build("lesson", rd, sd, ep)[0]["errors"]))
    ep, rd, sd = ring_world("cell"); o_, pl, _, _ = build("lesson", rd, sd, ep)
    T.check("the renderer's own rings (cell …) are never drawn twice", not o_["errors"] and "rings" not in pl["R1"], o_["errors"])
    ep, rd, sd = world("lesson", 640, 360, {"F2": ["Somite"]}, rov={"labels": {"Somite": [["node"], ["meso"]]}}); r = run("lesson", rd, sd, ep, dry=True)
    T.check("render.json overlay.labels gives an episode's own label its anchor and chip", not any("LABELS" in e for e in r["errors"]) and [x["text"] for x in r["overlay"]["labels"]] == ["Somite"], r["errors"])
    T.check("text without a fallback character takes the old path (byte-identical overlays)", ik.mixed("Day 17 · CS07", 32) is None and ik.bbox("Day 17", 32) == ik.font(32).getbbox("Day 17"))
    if fallback_font():
        ik2 = Ink(1920, 1080, "lesson")
        def word_px(text):
            w, h = ik2.text_box(text, 32); im = Image.new("RGBA", (round(w), round(h)), (0, 0, 0, 255)); draw_text_box(im, ik2, [0, 0, w, h], text, 32, 1.0); return np.asarray(im.convert("L")) > 128
        sg = word_px("≈"); rows = sg.any(1); bands = int(rows[0]) + int(np.sum(rows[1:] & ~rows[:-1]))
        T.check("≈ is drawn as two strokes, not an empty box", bands == 2, bands)
        b_ = ik2.bbox("≈ 5 mm", 32); m_ = ik2.bbox("5 mm", 32)
        T.check("≈ 5 mm: one baseline, wider than 5 mm", abs(b_[3] - m_[3]) <= 1 and b_[2] > m_[2], [b_, m_])
    else:
        print("  note: no fallback font on this machine (it is not in the repo) — the ≈ drawing check is skipped")
    T.done()


def main():
    ap = R.common_args(__doc__, "shot ids")
    ap.add_argument("--cut", choices=["lesson", "general", "short"]); ap.add_argument("--render"); ap.add_argument("--shots")
    ap.add_argument("--episode", help="default: the mix's and shots-log's, else S1E01"); ap.add_argument("--stills", action="store_true"); ap.add_argument("--force", action="store_true")
    a = ap.parse_args(); R.set_debug(a)
    if a.selftest:
        return selftest()
    if not a.cut or not a.render:
        ap.error("--cut and --render are required")
    rd = Path(a.render); a.episode = R.episode_of(a.episode, rd / f"{a.cut}-mix.json", rd / "timings.json", Path(a.shots or rd / "shots") / "shots-log.json")
    r = run(a.cut, a.render, a.shots, R.REPO / "content/E/episodes" / a.episode, R.only_set(a), a.stills, a.preview, a.force, a.dry_run)
    sys.exit(1 if r["errors"] else 0)


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):
        _s.reconfigure(encoding="utf-8", errors="replace")
    main()
