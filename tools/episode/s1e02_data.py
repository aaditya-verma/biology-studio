# S1E02 Prechordal plate — the one source of the scripts and shot list (S1E02P, Bio · Episode · S1E02 script, 23 Dec 2026).
# EDIT: lines live here; build.py (episode argument: step EPT) renders the JSON + docs. Same shape as s1e03_data.py, spec 2.
# Facts: only cards E05.00.01 and E05.00.02 (on main since 28 Dec 2026, CK1). If a card's wording changes, re-check the lines that cite it.
# `flex` = why a line would change with the card wording (extra field, build.py passes it through).
# Plain-word glosses that are not card facts are listed in studio-docs/episodes/S1E02/table-read.md.

EPISODE, TITLE = "S1E02", "Prechordal plate"
WPM = 143  # planning rate, as S1E01; the table read adds an estimate in Mary's voice (D-138)
FLAG_OK = ("E05.00.01#f10", "E05.00.01#f11")  # the plate's layer: the pair the General points at (D-175)

PROFILES = {
  "general": {"name": "General Lesson cut", "frame": "16:9 (1920×1080 master, 1280×720 ship)", "level": "General", "depth": "Tier B core + one spoken ⚑ pointer",
              "type": "Map, three marks", "length_target": [100, 190], "language": "English", "host": "Nani (H-a)"},
  "short": {"name": "9:16 Short", "frame": "9:16 (1080×1920 master, 720×1280 ship)", "level": "General / pre-med", "depth": "one idea",
            "type": "Short (6 × 8 s)", "length_target": [44, 60], "language": "English", "host": "Nani (H-a)"},
}

P = lambda *n: [f"E05.00.01#{i}" for i in n]   # the plate card
M = lambda *n: [f"E05.00.02#{i}" for i in n]   # the membranes card

_P0 = "E00.01.04"   # the three-layers card (primer)
GENERAL = [
  # Cold open — ≤ 10 s
  dict(id="G01", seg="Open", shot="S01", text="This flat embryo has no mouth and no brain yet. But three small spots show what is coming. What are they?", facts=M("f2", "m2") + P("f4"), hold=1.0, kind="question"),
  # Meet the parts — names and looks only
  dict(id="G02", seg="Open", shot="S02", text="To find them, meet the embryo's three layers.", facts=[], hold=0.3, kind="primer"),
  dict(id="G03", seg="Open", shot="S02", text="The ectoderm: the top layer.", facts=M("f1") + [f"{_P0}#f2"], hold=0.3, kind="primer"),
  dict(id="G04", seg="Open", shot="S03", text="The mesoderm: the middle layer.", facts=M("f1") + [f"{_P0}#f3"], hold=0.3, kind="primer"),
  dict(id="G05", seg="Open", shot="S04", text="And the endoderm: the bottom layer.", facts=M("f1") + [f"{_P0}#f4"], hold=2.0, kind="primer"),
  # 1 — what is a thin spot?
  dict(id="G06", seg="1 No filling", shot="S05", text="Does the middle layer lie everywhere in between? Almost. It's missing at two of our spots.", facts=M("f1", "m1"), hold=1.0),
  dict(id="G07", seg="1 No filling", shot="S06", text="Picture a sandwich with the filling left out at two spots: bread on bread. Nothing was squeezed away. The mesoderm just stays out.", facts=M("f1"), hold=1.0, kind="analogy"),
  dict(id="G08", seg="1 No filling", shot="S07", text="Here ectoderm sticks tightly to endoderm. So neither spot is a hole: each is a closed sheet, a membrane. What will they become?", facts=M("f1", "m2"), hold=2.0),
  # 2 — where they are, what they mark, when they open
  dict(id="G09", seg="2 Two openings", shot="S08", text="The first is at the head end, where your mouth will open: the oropharyngeal membrane.", facts=M("f2"), new=["oropharyngeal membrane"], hold=1.0),
  dict(id="G10", seg="2 Two openings", shot="S09", text="The second is at the tail end. It marks the future anus, and the urinary and genital opening: the cloacal membrane.", facts=M("f3", "f4"), new=["cloacal membrane"], hold=1.0),
  dict(id="G11", seg="2 Two openings", shot="S10", text="They don't open together. The front one breaks in week four, the back one at the end of week seven. And the third spot?", facts=M("f5", "f6"), hold=2.0),
  # 3 — the plate
  dict(id="G12", seg="3 The helper", shot="S11", text="Just behind the mouth spot is the third: not a membrane, but a patch of cells, the prechordal plate.", facts=P("f2"), new=["prechordal plate"], hold=1.0),
  dict(id="G13", seg="3 The helper", shot="S12", text="Its cells were among the first to go in at the front of a groove, the primitive streak. Then they moved straight towards the head.", facts=P("f1"), hold=2.5),
  dict(id="G14", seg="3 The helper", shot="S13", text="Our book counts them as mesoderm. Studies of human embryos suggest a different layer. The card in the app has more.", facts=P("f10", "f11"), hold=0.8, kind="flag-pointer", flex="f10/f11 are the ⚑ pair; decision D-175"),
  dict(id="G15", seg="3 The helper", shot="S14", text="Its job? Later, it helps to start the front of the brain. It sends signals, but the ectoderm above builds that part itself.", facts=P("f4", "m2"), hold=1.0),
  dict(id="G16", seg="3 The helper", shot="S15", text="Behind the plate lies a rod, the notochord. They are separate parts. So what are our three spots?", facts=P("f2", "m1"), new=["notochord"], hold=2.0),
  # Close — payoff, 2 Checks, preview, teaser
  dict(id="G17", seg="Close", shot="S16", text="From the head end: the oropharyngeal membrane marks your future mouth. Next, the prechordal plate will help start the forebrain, the front of the brain. Last, the cloacal membrane marks the future anus.", facts=M("f2", "f3", "f4") + P("f2", "f4"), new=["forebrain"], hold=2.0),
  dict(id="G18", seg="Close", shot="S17", text="Quick check. Which layer is missing at the mouth spot: ectoderm, mesoderm or endoderm?", facts=[], hold=4.0, kind="check", check="own options, after card E05.00.02 q1 (refutes m1); chips 'Ectoderm' / 'Mesoderm' / 'Endoderm'"),
  dict(id="G18a", seg="Close", shot="S17", text="The mesoderm. The other two stick together.", facts=M("f1"), hold=2.0, kind="reveal"),
  dict(id="G19", seg="Close", shot="S18", text="And what builds the forebrain itself: the notochord, the prechordal plate or the ectoderm?", facts=[], hold=4.0, kind="check", check="own options, after card E05.00.01 q3 (refutes m2); chips 'Notochord' / 'Prechordal plate' / 'Ectoderm'"),
  dict(id="G19a", seg="Close", shot="S18", text="The ectoderm. The plate signals to it.", facts=P("m2"), hold=2.0, kind="reveal"),
  dict(id="G20", seg="Close", shot="S19", text="How the embryo first became flat is a later story.", facts=[], hold=0.5, kind="frame"),
  dict(id="G21", seg="Close", shot="S19", text="Next: how does it get a head end and a tail end?", facts=[], hold=1.0, kind="teaser"),
]

SHORT = [
  dict(id="R01", seg="Ch1 hook", shot="SS1", text="Your mouth's opening began sealed shut, a spot on a flat disc. What sealed it?", facts=M("f2", "m2"), hold=0.8, kind="question"),
  dict(id="R02", seg="Ch2", shot="SS2", title="THREE LAYERS", text="Week three. The embryo is flat, with three layers: top, middle and bottom.", facts=M("f1") + P("f3"), hold=1.5),
  dict(id="R03", seg="Ch3", shot="SS3", title="NO FILLING", text="But at two small spots, the middle is missing. Top sticks to bottom, like a sandwich with no filling.", facts=M("f1"), hold=1.0),
  dict(id="R04", seg="Ch4", shot="SS4", title="TWO ENDS", text="One is at the head end: the future mouth. The other is at the tail end: the future anus.", facts=M("f2", "f3", "f4"), hold=1.0),
  dict(id="R05", seg="Ch5", shot="SS5", title="NEXT DOOR", text="And just behind the mouth spot: the prechordal plate. Later, it helps to start the front of the brain.", facts=P("f2", "f4"), new=["prechordal plate"], hold=1.0),
  dict(id="R06", seg="Ch6 payoff", shot="SS6", title="SEALED SHUT", text="So what sealed your mouth's opening? Two layers, stuck together. In week four, they broke open.", facts=M("f1", "f2", "m2", "f5"), hold=1.8),
  dict(id="R07", seg="End card", shot="SS7", text="Full episode in the app.", facts=[], hold=1.0, kind="endcard"),
]
SCRIPTS = {"general": GENERAL, "short": SHORT}

NC, DISC = "sc-E05.02.01", "sc-E00.01.04"
def shot(id, kind, scene, day, view, what, labels, tag, needs=(), covered="yes", **k):
    return dict(id=id, kind=kind, scene=scene, day=day, view=view, what=what, labels=list(labels), tag=tag, needs=list(needs), covered=covered, **k)
OM, CM, PP = "Oropharyngeal membrane", "Cloacal membrane", "Prechordal plate"
SHOTS = [
  shot("S01", "3D+host", "host / " + NC, "17", "the disc from above (az 180, el 88), slow push-in; hard cut to Nani on her own plate at 'What are they?'", "Opens on the empty flat disc. On 'three small spots' one ring steps head end, just behind it, tail end: one ring at a time, no names. Then Nani asks", [], "Not to scale", ["N1", "N2", "N3", "N4", "N6"], "part: membranes are new; plate not in Blender", key="Nani: warm key, no tokens on screen"),
  shot("S02", "3D", DISC, "17", "cut across, from the head, still", "Primer 1: the ectoderm alone is lit, rest dimmed", ["Ectoderm"], "Not to scale", (), reuse="S1E01/S13"),
  shot("S03", "3D", DISC, "17", "same camera as S02, still", "Primer 2: the mesoderm alone is lit, rest dimmed", ["Mesoderm"], "Not to scale", (), reuse="S1E01/S13"),
  shot("S04", "3D", DISC, "17", "same camera, eases ≤ 15° up", "Primer 3: the endoderm lit; then all three in place for the 2 s hold (first two labels stay on, dimmed)", ["Endoderm", "Mesoderm", "Ectoderm"], "Not to scale", (), reuse="S1E01/S13"),
  shot("S05", "3D", NC, "17", "cut across, from the head: a slice through the streak, then hard cut to the front-membrane slice at 'two of our spots'", "First slice: mesoderm between the other two all the way across. Second slice: mesoderm to the left and right, none in the middle, the two layers touching", [], "Not to scale", ["N2", "N5"], "new: front-membrane slice"),
  shot("S06", "3D", NC, "17", "front-membrane slice, slow push-in", "The place where top meets bottom, while the voice makes the sandwich comparison. No bread on screen; nothing is squeezed or moves", [], "Not to scale", ["N2", "N5"], "new: front-membrane slice"),
  shot("S07", "3D", NC, "17", "front-membrane slice, close, still; hard cut to the back-membrane slice at 'each is'; 2 s hold", "A closed sheet, two layers thick: no gap between them, no hole through them. Then the same at the back membrane, with both labels off", ["Ectoderm", "Endoderm"], "Not to scale", ["N2", "N3", "N5"], "new: both membrane slices"),
  shot("S08", "3D", NC, "17", "from above (az 180, el 88), slow move to the head end", "The front spot ringed; label on its name", [OM], "Not to scale", ["N2", "N4"], "new: front membrane", ),
  shot("S09", "3D", NC, "17", "from above, slow move to the tail end", "The back spot ringed, behind the streak; label on its name", [CM], "Not to scale", ["N2", "N3", "N4"], "new: back membrane"),
  shot("S10", "3D", NC, "17", "cut lengthwise in the midline, from the right (az −90, el 14), wide, still; 2 s hold", "Both membranes in one picture, both closed. The ring sits on the front one, then the back one, as the voice says them. The openings are said, not drawn", [], "Not to scale", ["N2", "N3", "N5", "N7"], "new: both membranes"),
  shot("S11", "3D", NC, "17", "same lengthwise cut, moves in to the head end (az −75, el 14)", "The plate lit, just behind the front membrane; the membrane stays dimmed in frame", [PP], "Not to scale", ["N2", "N6"], "part: plate only in the app scene, and in grey"),
  shot("S12", "3D", NC, "16→17", "low behind the node, looking to the head end (az 180, el 28)", "The first cells go in at the front of the streak, move forward in the midline and settle as the plate. Later cells, which form the notochord, stop behind it. The top layer is epiblast colour at day 16 and morphs to ectoderm by day 17. No marked cell", ["Primitive streak"], "Time compressed", ["N6", "N8"], "part: S1E01 S14's stream stops short of the plate", reuse="S1E01/S14"),
  shot("S13", "3D", NC, "17", "lengthwise cut, close on the plate (az −75, el 14), still", "The plate in the mesoderm colour, as the book has it. The picture does not change when the voice mentions the other layer", ["Mesoderm"], "Colours illustrative", ["N6", "N9"], "part: as S11"),
  shot("S14", "3D", NC, "17", "same cut, pulls back a little", "The plate with the ectoderm above it lit. No glow, no waves, no brain drawn: signalling is said, not drawn", ["Ectoderm"], "Simplified", ["N6"], "part: as S11"),
  shot("S15", "3D", NC, "17", "same cut, slides back to show the plate and the front of the rod; 2 s hold", "Plate and rod meet at a visible boundary, with no empty space between them", ["Notochord"], "Not to scale", ["N2", "N6"], "part: as S11"),
  shot("S16", "3D", NC, "17", "continues S15 without a cut: pulls back to the whole lengthwise section (az −90, el 14); 2 s hold", "Payoff on the section (D9): the ring and the label land on front membrane, plate, back membrane, each as it is named. Both membranes closed", [OM, PP, CM], "Not to scale", ["N2", "N3", "N5", "N6", "N10"], "new: both membranes; plate as S11"),
  shot("S17", "check", NC, "17", "from above, front spot ringed, labels off; on the reveal, hard cut to the front-membrane slice", "Check 1: from above no layer can be counted, so the picture does not give the answer away", [], "Not to scale", ["N2", "N5"], "new: front membrane"),
  shot("S18", "check", NC, "17", "lengthwise cut, as S14, labels off", "Check 2: all layers evenly lit; on the reveal, the ectoderm above the plate lights up", [], "Simplified", ["N6"], "part: as S11"),
  shot("S19", "host", "host", None, "to camera", "Nani closes: one line on a later season, then the teaser question. No props, no diagram", [], None, ["N1"], "no 3D", key="warm key"),
  shot("SS1", "host+3D", "host / " + NC, "17", "frame 1: the disc from above fills the frame, front spot ringed; Nani cut-in at ~1.5 s on her own plate, then back to the spot", "Hook: disc, ring and first caption at 0 s, so it works muted", [], "Not to scale", ["N1", "N2", "N4"], "new: front membrane"),
  shot("SS2", "3D", DISC, "17", "from above → cut across, from the head (2 cuts)", "Three layers, stacked", [], "Not to scale", (), reuse="S1E01/S13"),
  shot("SS3", "3D", NC, "17", "slice through the streak → front-membrane slice, close (2 cuts)", "The middle layer missing, top touching bottom. No bread on screen", [], "Not to scale", ["N2", "N5"], "new: front-membrane slice"),
  shot("SS4", "3D", NC, "17", "from above: head end → tail end (2 cuts)", "Front spot ringed, then back spot ringed", [], "Not to scale", ["N2", "N3", "N4"], "new: both membranes"),
  shot("SS5", "3D", NC, "17", "lengthwise cut, head end, close (2 cuts)", "The plate lit, just behind the front membrane. No brain, no signals drawn", [PP], "Not to scale", ["N2", "N6"], "part: as S11"),
  shot("SS6", "3D", NC, "17", "front-membrane slice, slow push-in; 1.8 s hold", "Two layers stuck together. The opening is said, not drawn", [], "Not to scale", ["N2", "N5", "N7"], "new: front-membrane slice"),
  shot("SS7", "endcard", "end card", "17", "—", "'Full episode in the app' + chip 'Prechordal plate · Part 2'; backdrop = the last picture of SS5 (the lengthwise section) with its own day, size and scale bar", [], "Not to scale", ["N2", "N6"], "part: as S16"),
]

NEEDS = {
  "N1": "Host takes: Nani asks G01, the Short's cut-in and the close (S19), in both cameras. Same rig as S1E01. Step: S1E02V.",
  "N2": "NEW geometry, front (oropharyngeal) membrane: a small patch in the midline at the head end where ectoderm and endoderm touch, no mesoderm, no gap, no hole. The scene has none (its disclaimer says so). Place it just ahead of the plate (plate sits at 0.86 of the length from the tail). Both layers keep their own colours: a membrane is two layers, not a new tissue. Step: S1E02V.",
  "N3": "NEW geometry, back (cloacal) membrane: same build, at the tail end, behind the streak. Two problems. (1) Room: the streak starts at 0.04 of the length, so there is almost none. Start the streak a little further forward in this episode, or make the membrane very small; check it against S1E01, whose streak viewers have seen. (2) disc.py has full-thickness mesoderm in the midline there at day 17. Remove it at this patch so ectoderm and endoderm touch, or S07, S10 and S16 show three layers. Step: S1E02V (G-Sci + G-Art).",
  "N4": "Seen from above, all three spots are hidden by the top layer (for a membrane, the ectoderm is its own top layer). Mark each place with the ring only. No dip, dark patch or hole. Step: S1E02V (G-Sci on stills).",
  "N5": "Ahead of the node, mesoderm in the scene stops at the midline ('mesoderm sheet drawn stopping at the midline'). So a midline section there shows no mesoderm even where there is no membrane, and the episode's point is lost. For S05–S07, S17, SS3 and SS6 use cross slices: mesoderm on both sides, none in the middle, and the two layers touching. Take the comparison slice in S05 and SS3 through the streak, where mesoderm is continuous. In S10 and S16 the gap between the layers must close only at the membranes. Step: S1E02V (G-Sci on stills).",
  "N6": "Plate: it exists in the app scene (day 16–18, grey ctx colour), but tools/look-dev/disc.py only uses its position; no plate mesh was found there. S1E02V must build it: a small flat patch of its own, touching the rod's tip but not part of it. Colour: mesoderm token, as the book and card f10 say. The app scene keeps grey until C3A changes the map colour: settle both together. Step: lock chat + S1E02V.",
  "N7": "Weeks 4 and 7 are said over a day-17 picture (S10, SS6). Never animate a rupture on the flat disc: by then the embryo has folded. Keep the day stamp on. Step: S1E02V (G-Sci).",
  "N8": "S12: two groups of cells, never one stream. The first cells settle as the plate; later ones, the notochord's, stop behind it. One stream feeding both would teach that the plate is the notochord's tip (card m1). The card gives no day for the journey, only 'in place by about day 17': tag 'Time compressed', no extra day in the voice. The app scene already draws the plate at day 16, so fade it in. Step: S1E02V (G-Sci on stills).",
  "N9": "⚑ for G-Sci: G14 is the one hedged line (card f10 book, f11 human evidence, stages 7–8). It names no layer. Never draw the plate in the endoderm colour, or change its colour, while G14 plays. If the owner's pick or f10/f11 changes, G14 and S13 change. Step: S1E02V + S1E02R (G-Sci).",
  "N10": "S16: the two long membrane names must fit beside their spots at 210 px high, and each must stay up at least 1.5 s after its name. Front membrane and plate are close together, so stagger their labels. Step: S1E02V.",
}

PRONUN = [
  ("ectoderm", "EK-toh-derm", "ˈɛktəˌdɜɹm"), ("mesoderm", "MEZ-oh-derm", "ˈmɛzəˌdɜɹm"), ("endoderm", "EN-doh-derm", "ˈɛndoʊˌdɜɹm"),
  ("oropharyngeal", "OR-oh-fuh-RIN-jee-ul", "ˌɔɹoʊfəˈɹɪndʒiəl"), ("cloacal", "kloh-AY-kul", "kloʊˈeɪkəl"), ("prechordal", "pree-KOR-dul", "pɹiˈkɔɹdəl"),
  ("notochord", "NOH-toh-kord", "ˈnoʊtəˌkɔɹd"), ("primitive streak", "PRIM-ih-tiv STREEK", "ˈpɹɪmɪtɪv stɹik"),
]
LEXICON = ["ectoderm", "mesoderm", "endoderm", "epiblast", "hypoblast", "bilaminar", "oropharyngeal", "cloacal", "urogenital", "prechordal plate", "primitive node", "primitive streak",
  "notochord", "forebrain", "hypothalamus", "thalamus", "neural", "induce", "allantois", "yolk sac", "rupture", "midline", "cranial", "caudal", "gastrulation"]
KNOWN = {"general": ["primitive streak"], "short": []}   # primitive streak: S1E01 General G02e + G04; G13 glosses it again

SPEC = 2
CORE = ["E05.00.01", "E05.00.02"]
REVIEW = {"general": {"ectoderm": _P0, "mesoderm": _P0, "endoderm": _P0}, "short": {}}
PRIMER = {"general": {"parts": [
    {"term": "ectoderm", "line": "G03", "card": _P0, "token": "ecto", "view": "day 17 slice, still"},
    {"term": "mesoderm", "line": "G04", "card": _P0, "token": "meso", "view": "day 17 slice, still"},
    {"term": "endoderm", "line": "G05", "card": _P0, "token": "endo", "view": "day 17 slice, ≤ 15° ease; then all parts in place"}], "hold": 2.0, "target_s": 15}}
IDEAS = {"general": [
    dict(id="S1E02.G.i01", frm="G01", to="G08", objective="Say which layer is missing at the two membranes.", check_by="G18", title="No filling", next_q="What will they become?"),
    dict(id="S1E02.G.i02", frm="G09", to="G11", objective="Say which membrane opens first.", check_by="E05.00.02", title="Two future openings", next_q="What is the third spot?"),
    dict(id="S1E02.G.i03", frm="G12", to="G16", objective="Tell the plate's job (it signals) from the ectoderm's job (it builds the forebrain).", check_by="G19", title="The helper", next_q="So what are the three spots?"),
    dict(id="S1E02.G.i04", frm="G17", to="G21", objective="Put the three spots in order from the head end.", check_by="E05.00.01", title="Three spots, named"),
]}
RETIRED, SHOTS_RETIRED = [], []
VCHECKS = {
  "G18": {"kind": "mcq", "card": "E05.00.02", "q": "q1", "options": ["Ectoderm", "Mesoderm", "Endoderm"], "answer": 1,
          "panel": "Which layer is missing at the mouth spot?", "why": "Ectoderm and endoderm stick together there. The mesoderm, the middle layer, stays out."},
  "G19": {"kind": "mcq", "card": "E05.00.01", "q": "q3", "options": ["Notochord", "Prechordal plate", "Ectoderm"], "answer": 2,
          "panel": "Which one builds the forebrain itself?", "why": "The ectoderm above the plate builds the forebrain. The plate helps to start the forebrain by sending signals; it does not turn into it."},
}
