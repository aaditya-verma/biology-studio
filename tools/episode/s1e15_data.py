# S1E15 Intraembryonic body cavity — the one source of the scripts and shot list (S1E15P, Bio · Episode · S1E15 script, 22 Dec 2026).
# EDIT: lines live here; build.py (episode argument: step EPT) renders the JSON + docs. Same shape as s1e03_data.py, spec 2.
# Facts: only E07.02.01 f1–f4 + m1 and E07.02.02 f1–f5. `rows` = the S-A scene rows (v5-scene-facts-draft §1) that give a line its day; extra field, build.py passes it through.
# Plain-word glosses that are not card facts are listed in studio-docs/episodes/S1E15/table-read.md.

EPISODE, TITLE = "S1E15", "Intraembryonic body cavity"
WPM = 143  # planning rate, as S1E01; the table read adds an estimate in Mary's voice (D-138)

PROFILES = {
  "general": {"name": "General Lesson cut", "frame": "16:9 (1920×1080 master, 1280×720 ship)", "level": "General", "depth": "Tier A core",
              "type": "Mystery, three suspects", "length_target": [100, 190], "language": "English", "host": "Nani (H-a)"},
  "short": {"name": "9:16 Short", "frame": "9:16 (1080×1920 master, 720×1280 ship)", "level": "General / pre-med", "depth": "one idea",
            "type": "Short (6 × 8 s)", "length_target": [44, 60], "language": "English", "host": "Nani (H-a)"},
}

C = lambda *n: [f"E07.02.01#{i}" for i in n]   # the cavity card
W = lambda *n: [f"E07.02.02#{i}" for i in n]   # the two-walls card

GENERAL = [
  # Cold open — one line, ≤ 10 s
  dict(id="G01", seg="Open", shot="S01", text="Your heart, lungs and gut sit in spaces inside you. But the early embryo is flat. Where did the space come from?", facts=C("f3"), rows=["A1"], hold=1.0, kind="question"),
  # Meet the parts — names and looks only
  dict(id="G02", seg="Open", shot="S02", text="To answer that, meet its three layers, in a slice across the body.", facts=[], hold=0.3, kind="primer"),
  dict(id="G03", seg="Open", shot="S02", text="The ectoderm: the top layer.", facts=W("f1"), rows=["A1"], hold=0.3, kind="primer"),
  dict(id="G04", seg="Open", shot="S03", text="The mesoderm: the middle layer.", facts=C("m1"), rows=["A1"], hold=0.3, kind="primer"),
  dict(id="G05", seg="Open", shot="S04", text="And the endoderm: the bottom layer.", facts=W("f3"), rows=["A1"], hold=2.0, kind="primer"),
  # 1 — where does it open?
  dict(id="G06", seg="1 Three suspects", shot="S05", text="Take a guess: will space open above the middle layer, below it, or inside it?", facts=[], hold=2.0, kind="question"),
  dict(id="G07", seg="1 Three suspects", shot="S06", text="In week three, the mesoderm forms three strips on each side. Watch the outer one: the lateral plate.", facts=C("f1"), rows=["A1"], new=["lateral plate"], hold=0.5),
  dict(id="G08", seg="1 Three suspects", shot="S07", text="Around day nineteen, look closely: small gaps appear.", facts=C("f2"), rows=["A2"], hold=1.0),
  dict(id="G09", seg="1 Three suspects", shot="S07", text="They join up, and one strip becomes two sheets with a space between. So: inside. But what kind of space?", facts=C("f2", "m1"), rows=["A2", "A3"], hold=2.0),
  # 2 — what kind of space
  dict(id="G10", seg="2 The pocket", shot="S08", text="Like a puri or a pita: one flat bread, then a pocket inside. Steam opens the bread. Here, gaps join up.", facts=C("f2"), hold=1.0, kind="analogy"),
  dict(id="G11", seg="2 The pocket", shot="S09", text="This is the first body cavity, seen here on both sides. It is one space, not yet split for heart, lungs and belly.", facts=C("f2", "f3"), rows=["A3"], new=["body cavity"], hold=1.5),
  dict(id="G12", seg="2 The pocket", shot="S10", text="But around day twenty-one it is wide open at the sides, to the space outside the embryo. So what closes it in?", facts=C("f4"), rows=["A4"], hold=2.0),
  # 3 — two sheets, two walls, folding
  dict(id="G13", seg="3 Two walls", shot="S11", text="Start with the two sheets. The upper one lies against the ectoderm. Together they are the somatopleure, and they build the body wall.", facts=W("f1", "f2"), rows=["A3"], new=["somatopleure"], hold=1.5),
  dict(id="G14", seg="3 Two walls", shot="S12", text="The lower one lies against the endoderm. Together they are the splanchnopleure, and they build the gut wall.", facts=W("f3", "f4"), rows=["A3"], new=["splanchnopleure"], hold=1.5),
  dict(id="G15", seg="3 Two walls", shot="S13", text="To tell them apart: somato means body, splanchno means inner organs.", facts=W("f1", "f3"), hold=1.0),
  dict(id="G16", seg="3 Two walls", shot="S14", text="Now the sides fold down. The somatopleure makes the side walls, while the splanchnopleure rolls in with the gut.", facts=W("f5"), rows=["A5"], hold=1.0),
  dict(id="G17", seg="3 Two walls", shot="S14", text="By about day twenty-eight the sides meet. So at this level the belly side is closed, with the space inside.", facts=W("f5"), rows=["A6"], hold=2.0),
  # Close — payoff, 2 Checks, teaser
  dict(id="G18", seg="Close", shot="S15", text="So, where did the space come from? Small gaps split the lateral plate into two sheets, and folding closed that space in.", facts=C("f2") + W("f5"), rows=["A6"], hold=1.5),
  dict(id="G19", seg="Close", shot="S15", text="Later, that one space is divided for your heart, lungs and belly.", facts=C("f3"), hold=2.0),
  dict(id="G20", seg="Close", shot="S16", text="Quick check. Where did the space open: above the mesoderm, inside it or below it?", facts=[], hold=4.0, kind="check", check="own options, after card E07.02.01 q1 (refutes m1); chips 'Above mesoderm' / 'Inside mesoderm' / 'Below mesoderm'"),
  dict(id="G20a", seg="Close", shot="S16", text="Inside the mesoderm: not above it, not below it.", facts=C("f2", "m1"), rows=["A3"], hold=2.0, kind="reveal"),
  dict(id="G21", seg="Close", shot="S17", text="And what builds the gut wall: the somatopleure, the ectoderm or the splanchnopleure?", facts=[], hold=4.0, kind="check", check="own options (refutes E07.02.02 m2); chips 'Somatopleure' / 'Ectoderm' / 'Splanchnopleure'"),
  dict(id="G21a", seg="Close", shot="S17", text="The splanchnopleure: the lower sheet plus the endoderm.", facts=W("f4"), hold=2.0, kind="reveal"),
  dict(id="G22", seg="Close", shot="S18", text="Next: what holds the gut in place?", facts=[], hold=1.0, kind="teaser"),
]

SHORT = [
  dict(id="R01", seg="Ch1 hook", shot="SS1", text="Where did the space around your gut come from? The early embryo is flat.", facts=C("f3"), rows=["A1"], hold=0.8, kind="question"),
  dict(id="R02", seg="Ch2", shot="SS2", title="THREE LAYERS", text="Day eighteen: three layers, stacked. In the middle one, the outer strip on each side is solid.", facts=C("f1", "f2"), rows=["A1"], hold=1.0),
  dict(id="R03", seg="Ch3", shot="SS3", title="SMALL GAPS", text="A day later, small gaps appear inside that strip, and then they join up.", facts=C("f2"), rows=["A2"], hold=1.5),
  dict(id="R04", seg="Ch4", shot="SS4", title="ONE BECOMES TWO", text="Like a puri or pita, minus the steam: one strip, now two sheets with a space between.", facts=C("f2"), rows=["A3"], hold=1.5),
  dict(id="R05", seg="Ch5", shot="SS5", title="TWO WALLS", text="The upper sheet helps build your body wall. The lower sheet helps build your gut wall.", facts=W("f2", "f4"), rows=["A3"], hold=1.5),
  dict(id="R06", seg="Ch6 payoff", shot="SS6", title="FOLDED IN", text="Then the sides fold down and meet, by about day twenty-eight. There is your space: inside.", facts=W("f5"), rows=["A5", "A6"], hold=1.8),
  dict(id="R07", seg="End card", shot="SS7", text="Full episode in the app.", facts=[], hold=1.0, kind="endcard"),
]
SCRIPTS = {"general": GENERAL, "short": SHORT}

SC = "sc-E07.01.01"
def shot(id, kind, scene, day, view, what, labels, tag, needs=(), covered="yes", **k):
    return dict(id=id, kind=kind, scene=scene, day=day, view=view, what=what, labels=list(labels), tag=tag, needs=list(needs), covered=covered, **k)
SHOTS = [
  shot("S01", "host+3D", "host / " + SC, "18", "Nani to camera on her own plate; hard cut at 'But the early embryo' to the cut face (az 180, el 8), wide", "Nani asks. Then the day-18 slice: flat layers, no body cavity", [], "Simplified", ["N1", "N3"], "part: the scene has no adult body, so the adult half is Nani's voice only", key="Nani: warm key, no tokens on screen"),
  shot("S02", "3D", SC, "18", "cut face (az 180, el 8), still", "Primer 1: the ectoderm alone is lit, rest dimmed", ["Ectoderm"], "Simplified", ["N2"]),
  shot("S03", "3D", SC, "18", "same camera as S02, still", "Primer 2: all three mesoderm strips on both sides lit; notochord stays dimmed", ["Mesoderm"], "Simplified", ["N2"]),
  shot("S04", "3D", SC, "18", "same camera, eases ≤ 15° up", "Primer 3: the endoderm lit; then all three in place for the 2 s hold (first two labels stay on, dimmed)", ["Endoderm", "Mesoderm", "Ectoderm"], "Simplified", ["N2"]),
  shot("S05", "3D", SC, "18", "cut face, closer on one side (az 180, el 8), still", "Three suspects: one ring steps to above, below, then inside the middle layer. One ring at a time, over the lateral plate only", [], "Simplified", ["N4"], "part: the three ring places are new overlay anchors"),
  shot("S06", "3D", SC, "18", "from above (az 155, el 45), eases down to the cut face", "The three strips on each side; the outer one is ringed", ["Lateral plate"], "Simplified", ["N10"], "part: from above, the ectoderm covers the strips"),
  shot("S07", "3D", SC, "18→19→20", "cut face, close on one side (az 180, el 8), still", "From a solid strip: gaps open inside it, merge, and leave two sheets with a space; 2 s hold at day 20", [], "Time compressed", ["N5"], "part: the days are keys, but the merging between them must be checked"),
  shot("S08", "3D", SC, "20", "same camera as S07, slow push-in to one pocket", "The pocket while the voice makes the bread comparison. No bread on screen", [], "Not to scale", ()),
  shot("S09", "3D", SC, "20", "cut face, pulls back to both sides", "The cavity on both sides at once. How left and right connect is not said and not drawn", ["Body cavity"], "Simplified", ["N6"], "part: one slice can't show how left and right connect"),
  shot("S10", "3D", SC, "20→21", "cut face (az 180, el 8), slow move to one open edge", "The outer edge parts; the space runs out between the amnion side and the yolk sac side, never into either sac", [], "Time compressed", ["N7"]),
  shot("S11", "3D", SC, "21", "cut face, close on one side, still", "Upper sheet and the ectoderm beside it lit, rest dimmed", ["Ectoderm", "Somatopleure"], "Simplified", ["N8"], "part: no somatopleure label or anchor in the scene"),
  shot("S12", "3D", SC, "21", "same camera as S11, still", "Lower sheet and the endoderm lit, rest dimmed", ["Endoderm", "Splanchnopleure"], "Simplified", ["N8"], "part: no splanchnopleure label or anchor in the scene"),
  shot("S13", "3D", SC, "21", "same camera, both pairs lit", "The two pairs, one above the other; both labels carried from S11 and S12, no new fade-in", ["Somatopleure", "Splanchnopleure"], "Simplified", ["N8"], "part: as S11 and S12"),
  shot("S14", "3D", SC, "21→22→24→28", "cut face (az 180, el 8), still; frame widens with the slice", "One take: the sides fold down, the gut rolls into a tube, the two sides meet; 2 s hold at day 28. Both labels fade in on their words in G16, off by G17", ["Somatopleure", "Splanchnopleure"], "Time compressed", ["N8", "N9", "N11"], "part: the yolk sac is drawn at day 24 but not at day 28, so the pinch-off is missing"),
  shot("S15", "3D", SC, "28", "cut face, slow pull-back", "Payoff: gut tube, the space around it, the closed wall. The later dividing walls are said, not drawn", [], "Simplified", ["N9"], "part: the later division (heart, lungs, belly) is after day 28 and not in the scene"),
  shot("S16", "check", SC, "18→20", "cut face, both sides, still", "Check 1 on day 18, labels off, no space visible; on the reveal, hard cut to day 20 with the mesoderm lit, notochord dimmed", [], "Time compressed", ()),
  shot("S17", "check", SC, "28", "cut face, close on the gut tube, still", "Check 2 on day 28, labels off; on the reveal, the gut wall's two layers light up", [], "Simplified", ["N8"], "part: per-sheet lighting, as S11 and S12"),
  shot("S18", "host", "host", None, "to camera", "Teaser: Nani tilts her head and asks. No props, no diagram", [], None, ["N1"], "no 3D", key="warm key"),
  shot("SS1", "host+3D", "host / " + SC, "28", "frame 1: the day-28 slice fills the frame, the space around the gut ringed; Nani cut-in at ~1.5 s on her own plate", "Hook: slice, ring and first caption at 0 s, so it works muted; then stay on Nani to the end of R01: 'the early embryo is flat' must not play over the folded slice", [], "Simplified", ["N1"], "yes: an embryo, not an adult, so the day stamp stays on"),
  shot("SS2", "3D", SC, "18", "from above → cut face (2 cuts)", "Three layers; the outer strip of the middle one is ringed", [], "Simplified", ["N10"], "part: as S06"),
  shot("SS3", "3D", SC, "18→19→20", "cut face, close on one side (2 cuts)", "Gaps open and merge", [], "Time compressed", ["N5"], "part: as S07"),
  shot("SS4", "3D", SC, "20", "cut face, close → wide (2 cuts), 1.5 s hold", "Two sheets, one space. No bread on screen", [], "Simplified", ()),
  shot("SS5", "3D", SC, "21", "cut face, one side: upper pair lit → lower pair lit (2 cuts)", "The two pairs, one after the other", [], "Simplified", ["N8"], "part: per-pair lighting, as S11 and S12"),
  shot("SS6", "3D", SC, "21→22→24→28", "cut face, still; 1.8 s hold at day 28", "The fold, ending on the closed section (D9)", [], "Time compressed", ["N9", "N11"], "part: as S14"),
  shot("SS7", "endcard", "end card", None, "—", "'Full episode in the app' + chip 'Body cavity · Part 15'; backdrop = the day-28 section", [], "Simplified", (), "yes"),
]

NEEDS = {
  "N1": "Host takes: Nani asks G01, the Short's cut-in and the teaser (S18), in both cameras. Same rig as S1E01. Step: S1E15V.",
  "N2": "Primer: check that the three layers read in one day-18 slice at 210 px high. Dim the notochord in S03: it shares the mesoderm colour but isn't one of the strips. Step: S1E15V animatic (G-Art).",
  "N3": "Blender loft: sc-E07.01.01 exists only in the app. The first Blender build is planned in S1E11V as a shared module (its N2), but row S1E15V doesn't list S1E11V as a need. Add it, or S1E15V builds the loft itself. Also use the answer to S1E11's N10: day 28 is stamped CS12 in this scene and CS13 in other notes. Step: lock chat + S1E15V.",
  "N4": "S05 ring places: above, below and inside the middle layer. New overlay anchors, no new geometry. The ring marks a place, never a gap: no space may show at day 18. Keep it over the lateral plate: near the midline the scene has dark gaps between the mesoderm strips that could read as the answer. Step: S1E15V overlay.",
  "N5": "S07, SS3: start from day 18, so gaps really open on screen. At the day-19 key a thin slit (about 0.004 mm) already links the two gaps on each side: pinch it shut. Check the in-between frames: gaps must join, not shrink or slide. If the morph fails, add an in-between shape in Blender or use a hard cut. Step: S1E15V (G-Sci on stills).",
  "N6": "S09: one trunk slice shows the cavity on both sides. The voice says 'one space' (f3: not yet divided); it doesn't say how left and right connect. Don't draw a bridge between them and don't show the slice sliding to the head end: that geometry doesn't exist. Step: S1E15V (G-Sci).",
  "N7": "S10: on-screen day stays the book's day 21 (D-030). Tier 1 puts the opening 1–2 days later; no second day on screen. Step: S1E15V overlay.",
  "N8": "Somatopleure and splanchnopleure: the scene has no label or anchor for either pair. Each label's dot sits on the mesoderm sheet; its partner layer is lit with it. The two sheets share one scene layer, so they need separate lighting (S11, S12, S14, S17, SS5). Light only the surface ectoderm in S11, not the neural part. 'Body cavity', 'Somatopleure', 'Splanchnopleure' and 'Lateral plate' aren't in GLOSSARY.md yet: add them before the overlay. Step: lock chat + S1E15V.",
  "N9": "⚑ D-043 (a), decided: the picture shows the book's closure (day 28, folds met, at this level only). Never animate the later muscle spread; it lives in the More line of card E07.01.01. Keep the scene's own notes: head-to-tail curl not shown, slice above the connecting stalk, amnion and yolk sac drawn close and cut short. Step: S1E15V + S1E15R (G-Sci).",
  "N10": "S06, SS2: seen from above, the ectoderm hides the strips. Dim or hide it, or stay on the cut face. Step: S1E15V.",
  "N11": "S14, SS6: check the frames between day 24 and day 28: the gut leaving the yolk sac, and the wall edges meeting. Fade the yolk sac or cut; it must not pop. Step: S1E15V (G-Sci on stills).",
}

PRONUN = [
  ("ectoderm", "EK-toh-derm", "ˈɛktəˌdɜɹm"), ("mesoderm", "MEZ-oh-derm", "ˈmɛzəˌdɜɹm"), ("endoderm", "EN-doh-derm", "ˈɛndoʊˌdɜɹm"),
  ("somatopleure", "soh-MAT-uh-ploor", "soʊˈmætəˌplʊɹ"), ("splanchnopleure", "SPLANK-nuh-ploor", "ˈsplæŋknəˌplʊɹ"),
  ("somato", "soh-MAT-oh", "soʊˈmætoʊ"), ("splanchno", "SPLANK-noh", "ˈsplæŋknoʊ"), ("puri", "POO-ree", "ˈpuːɹi"), ("pita", "PEE-tuh", "ˈpiːtə"),
]
LEXICON = ["body cavity", "ectoderm", "mesoderm", "endoderm", "lateral plate", "paraxial", "intermediate", "somite", "coelom", "extraembryonic", "intraembryonic",
  "parietal", "visceral", "somatic", "splanchnic", "somatopleure", "splanchnopleure", "amnion", "yolk sac", "mesentery", "notochord", "neural tube", "septum", "cranial", "caudal", "ventral", "dorsal"]
KNOWN = {"general": [], "short": []}

SPEC = 2
CORE = ["E07.02.01", "E07.02.02"]
_P0 = "E00.01.04"
REVIEW = {"general": {"ectoderm": _P0, "mesoderm": _P0, "endoderm": _P0}, "short": {}}
PRIMER = {"general": {"parts": [
    {"term": "ectoderm", "line": "G03", "card": _P0, "token": "ecto", "view": "day 18 slice, still"},
    {"term": "mesoderm", "line": "G04", "card": _P0, "token": "meso", "view": "day 18 slice, still"},
    {"term": "endoderm", "line": "G05", "card": _P0, "token": "endo", "view": "day 18 slice, ≤ 15° ease; then all parts in place"}], "hold": 2.0, "target_s": 15}}
IDEAS = {"general": [
    dict(id="S1E15.G.i01", frm="G01", to="G09", objective="Say that the body cavity opens inside the mesoderm, not above or below it.", check_by="G20", title="Three suspects", next_q="What kind of space is it?"),
    dict(id="S1E15.G.i02", frm="G10", to="G12", objective="Say that the new cavity is one undivided space.", check_by="E07.02.01", title="One open pocket", next_q="So what closes it in?"),
    dict(id="S1E15.G.i03", frm="G13", to="G17", objective="Tell the somatopleure (body wall) from the splanchnopleure (gut wall).", check_by="G21", title="Two sheets, two walls", next_q="So what is our answer?"),
    dict(id="S1E15.G.i04", frm="G18", to="G22", objective="Put the steps in order: outer strip, gaps, two sheets with a space.", check_by="E07.02.01", title="Back to our question"),
]}
RETIRED, SHOTS_RETIRED = [], []
VCHECKS = {
  "G20": {"kind": "mcq", "card": "E07.02.01", "q": "q1", "options": ["Above mesoderm", "Inside mesoderm", "Below mesoderm"], "answer": 1,
          "panel": "Where did the body cavity open?", "why": "The space opened inside the mesoderm, in its outer strip, the lateral plate. It did not open above or below the mesoderm."},
  "G21": {"kind": "mcq", "card": "E07.02.02", "q": "q4", "options": ["Somatopleure", "Ectoderm", "Splanchnopleure"], "answer": 2,
          "panel": "What builds the gut wall?", "why": "The splanchnopleure is the lower sheet plus the endoderm. It rolls in with the gut. The somatopleure builds the body wall."},
}
