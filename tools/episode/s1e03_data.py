# S1E03 Notochord — the one source of the scripts and shot list (S1E03P, Bio · Episode · S1E03 script, 22 Dec 2026).
# EDIT: lines live here; build.py (episode argument: step EPT) renders the JSON + docs. Same shape as s1e01_data.py, spec 2.
# Facts: only E05.02.01 f1–f7. Plain-word glosses that are not facts of their own are listed in studio-docs/episodes/S1E03/table-read.md.

EPISODE, TITLE = "S1E03", "Notochord"
WPM = 143  # planning rate, as S1E01; the table read adds an estimate in Mary's voice (D-138)

PROFILES = {
  "general": {"name": "General Lesson cut", "frame": "16:9 (1920×1080 master, 1280×720 ship)", "level": "General", "depth": "Tier A core + one spoken ⚑ pointer (D-029)",
              "type": "Mystery, traced backwards", "length_target": [100, 190], "language": "English", "host": "Nani (H-a)"},
  "short": {"name": "9:16 Short", "frame": "9:16 (1080×1920 master, 720×1280 ship)", "level": "General / pre-med", "depth": "one idea",
            "type": "Short (6 × 8 s)", "length_target": [44, 60], "language": "English", "host": "Nani (H-a)"},
}

F = lambda *n: [f"E05.02.01#f{i}" for i in n]

GENERAL = [
  # Cold open (the opening to test) — one line, ≤ 10 s
  dict(id="G01", seg="Open", shot="S01", text="A spinal disc's soft core holds bits of a rod from the embryo's third week. How did it form, and what was it for?", facts=F(7, 4), hold=1.0, kind="question"),
  # Meet the parts — names and looks only; the node's job stays open
  dict(id="G02", seg="Open", shot="S02", text="To answer that, meet three parts.", facts=[], hold=0.3, kind="primer"),
  dict(id="G03", seg="Open", shot="S02", text="The notochord: our rod, along the midline.", facts=F(1, 3), new=["notochord"], hold=0.3, kind="primer"),
  dict(id="G04", seg="Open", shot="S03", text="The endoderm: the embryo's bottom layer.", facts=F(2), hold=0.3, kind="primer"),
  dict(id="G05", seg="Open", shot="S04", text="The primitive node: one spot on that midline.", facts=F(1), new=["primitive node"], hold=2.0, kind="primer"),
  # 1 — trace it back: rod ← plate ← moving cells
  dict(id="G06", seg="1 Trace it back", shot="S05", text="Follow the clue back to day eighteen. Here is the rod, cut across: solid right through.", facts=F(3, 4), hold=1.0),
  dict(id="G07", seg="1 Trace it back", shot="S06", text="Now go back further. No rod yet, just a flat plate of cells, lying inside the endoderm.", facts=F(2, 3), hold=1.5),
  dict(id="G08", seg="1 Trace it back", shot="S07", text="And before the plate? Cells on the move. They went in at the node and travelled straight towards the head end. So how did they become a rod?", facts=F(1), hold=2.0),
  # 2 — run it forward
  dict(id="G09", seg="2 Run it forward", shot="S08", text="Now run it forward. In at the node, along the midline, then flat in the endoderm.", facts=F(1, 2), hold=1.0),
  dict(id="G10", seg="2 Run it forward", shot="S09", text="Then comes the big move. The plate peels away from the bottom layer and rolls up, like a mat. Unlike a mat, it has no spiral inside: it is solid.", facts=F(3), hold=2.0),
  dict(id="G11", seg="2 Run it forward", shot="S10", text="Which end is ready first? Our book says the head end, by about day seventeen. The tail end comes later.", facts=F(4), hold=1.0),
  dict(id="G12", seg="2 Run it forward", shot="S10", text="Newer human evidence gives a different order, and later days. It is on the notochord card. Either way, you get a solid rod.", facts=F(6, 3), hold=1.5, kind="flag-pointer"),
  # 3 — what it was for, what is left
  dict(id="G13", seg="3 The job", shot="S11", text="So what was the rod for? Signalling. Its signals help get the spine built.", facts=F(5), hold=1.5),
  dict(id="G14", seg="3 The job", shot="S12", text="Think of a foreman on a building site: giving directions, but not one of the bricks. The rod has no plan, just signals, and it does not turn into bone.", facts=F(5, 7), hold=1.5, kind="analogy"),
  dict(id="G15", seg="3 The job", shot="S13", text="And later? By adulthood only bits are left, in the soft middle of every spinal disc: the nucleus pulposus. That is our clue.", facts=F(7), new=["nucleus pulposus"], hold=2.0),
  # Close — payoff, 2 Checks, teaser
  dict(id="G16", seg="Close", shot="S14", text="So, back to our question. Cells that went in at the node became a rod, and it helped get the spine built.", facts=F(1, 3, 5), hold=1.0),
  dict(id="G17", seg="Close", shot="S15", text="Only traces of that rod are thought to remain, in the discs.", facts=F(7), hold=2.0),
  dict(id="G18", seg="Close", shot="S16", text="Quick check. What came just before the rod: a flat plate, a nerve cord, or a ball of cells?", facts=[], hold=4.0, kind="check", check="own options (card q2 order; nerve cord guards against m2); chips 'Flat plate' / 'Nerve cord' / 'Ball of cells'"),
  dict(id="G18a", seg="Close", shot="S16", text="A flat plate, inside the endoderm.", facts=F(2, 3), hold=2.0, kind="reveal"),
  dict(id="G19", seg="Close", shot="S17", text="And what did the rod do for the spine: turn into it, send it signals, or feed it?", facts=[], hold=4.0, kind="check", check="own options (refutes m1; f5, f7); chips 'Turn into it' / 'Send signals' / 'Feed it'"),
  dict(id="G19a", seg="Close", shot="S17", text="It sent signals. It did not turn into the bones.", facts=F(5, 7), hold=2.0, kind="reveal"),
  dict(id="G20", seg="Close", shot="S18", text="Next: can the place a cell goes in decide what it becomes?", facts=[], hold=1.0, kind="teaser"),
]

SHORT = [
  dict(id="R01", seg="Ch1 hook", shot="SS1", text="How did bits of a rod from the embryo end up in a spinal disc?", facts=F(7), hold=0.8),
  dict(id="R02", seg="Ch2", shot="SS2", title="WEEK THREE", text="Rewind to week three. The rod's cells go in at one spot, then travel straight towards the head end.", facts=F(1, 4), hold=1.0),
  dict(id="R03", seg="Ch3", shot="SS3", title="A FLAT PLATE", text="Next they lie flat: a plate of cells, tucked inside the bottom layer of the embryo.", facts=F(2), hold=1.5),
  dict(id="R04", seg="Ch4", shot="SS4", title="ROLL UP", text="Then the plate peels away and rolls up like a mat, into one solid rod: the notochord.", facts=F(3), new=["notochord"], hold=1.5),
  dict(id="R05", seg="Ch5", shot="SS5", title="ITS JOB", text="Its job? Sending signals that help get the spine built. But it never turns into the bones.", facts=F(5, 7), hold=1.5),
  dict(id="R06", seg="Ch6 payoff", shot="SS6", title="WHAT IS LEFT", text="From plate, to rod, to a trace in the core of your spinal discs.", facts=F(2, 3, 7), hold=2.0),
  dict(id="R07", seg="End card", shot="SS7", text="Full episode in the app.", facts=[], hold=1.0, kind="endcard"),
]
SCRIPTS = {"general": GENERAL, "short": SHORT}

NC, ADULT = "sc-E05.02.01", "new: sc-S1E01-18 (adult disc, built for S1E01 S18)"
def shot(id, kind, scene, day, view, what, labels, tag, needs=(), reuse=None, **k):
    return dict(id=id, kind=kind, scene=scene, day=day, view=view, what=what, labels=list(labels), tag=tag, needs=list(needs), **({"reuse": reuse} if reuse else {}), **k)
SHOTS = [
  shot("S01", "3D-adult+host", ADULT, "adult", "low three-quarter push-in to the cut core; hard cut to Nani on her own plate at 'How'", "The puzzle: a cut spinal disc, its core ringed. Then Nani asks the question to camera", [], "Not to scale", ["N1", "N2", "N3"], "S1E01/S18 + S01", key="Nani: warm key, no tokens on screen"),
  shot("S02", "3D", NC, "18", "from the right and above (az −60, el 35), still", "Primer 1: the rod alone is lit, rest dimmed", ["Notochord"], "Simplified", ["N4"], "S1E01/S16"),
  shot("S03", "3D", NC, "18", "same camera as S02, still", "Primer 2: the endoderm alone is lit, rest dimmed", ["Endoderm"], "Simplified", ["N4"], "S1E01/S16"),
  shot("S04", "3D", NC, "18", "same camera, eases ≤ 15° up", "Primer 3: the node ringed; then all three parts in place for the 2 s hold", ["Primitive node", "Notochord", "Endoderm"], "Simplified", ["N4"], "S1E01/S14"),
  shot("S05", "3D", NC, "18", "cut across at x 0.5, from the head, off-axis (az 22, el 16), slow push-in", "The solid rod in cross-section", ["Notochord"], "Simplified", ["N6"], "S1E01/S17"),
  shot("S06", "3D", NC, "18→16.6", "cut across at x 0.5, from the head (az 22, el 16), as S05", "Hard cut while the day stamp counts back; then a held plate in the endoderm. Nothing un-rolls on screen", ["Endoderm"], "Time compressed", ["N5"], "S1E01/S15"),
  shot("S07", "3D", NC, "16", "low behind the node, looking to the head end (az 180, el 28)", "Stamp counts back again; cells go in at the node and stream forward. No marked cell", ["Primitive node"], "Time compressed", ["N5"], "S1E01/S14"),
  shot("S08", "3D", NC, "16→16.6", "cut lengthwise, from the right (az −75, el 14), tracks forward with the cells", "One forward take: node, midline, flat in the endoderm. Frame from the node to mid-disc; keep the head end out of frame, because the rod has already begun there", ["Primitive node", "Endoderm"], "Time compressed", (), "S1E01/S14 + S16"),
  shot("S09", "3D", NC, "16.6→17.2", "cut across at x 0.5, from the head, close (az −18, el 12)", "The plate lifts off the endoderm and rolls into the rod; 2 s hold on the rod", ["Endoderm", "Notochord"], "Time compressed", (), "S1E01/S15"),
  shot("S10", "3D", NC, "17→17.6", "cut lengthwise, from the right, higher (az −70, el 24)", "Book order: head end first, tail parts later. Holds still under G12: the other order is not animated (D-029)", ["Notochord"], "Time compressed", (), "S1E01/S16"),
  shot("S11", "3D", NC, "18", "cut across, from the head (az 0, el 6), slow pull-back", "The rod under the top layer. No glow or waves: signalling is said, not drawn", ["Notochord"], "Simplified", ["N6"], "S1E01/S17"),
  shot("S12", "3D", NC, "18", "from the back, top layer see-through (az 180, el 55)", "The rod's length along the midline; no spine drawn", ["Notochord"], "Simplified", ["N6"], "S1E01/S17"),
  shot("S13", "3D-adult", ADULT, "adult", "spine segment wide, then in to one cut disc (az −24, el 30)", "The core of the disc, ringed. The core is not tinted with a layer colour: only bits of it are rod", ["Nucleus pulposus"], "Not to scale", ["N2", "N3"], "S1E01/S18"),
  shot("S14", "3D", NC, "18", "from the right and above (az −60, el 35), as the primer, still", "Payoff 1: node and finished rod in one picture. The plate is not shown again, so Check 1 stays a real question. The Notochord dot sits on the head-end part: near the node it is not yet a rod", ["Notochord", "Primitive node"], "Simplified", ["N6"], "S1E01/S16"),
  shot("S15", "3D-adult", ADULT, "adult", "close on the cut core (az 14, el 40), still", "Payoff 2: the disc from the cold open, now explained", ["Nucleus pulposus"], "Not to scale", ["N2", "N3"], "S1E01/S18"),
  shot("S16", "check", NC, "18→16.6", "cut across at x 0.5 on both days, from the head (az 22, el 16)", "Check 1 on the day-18 rod, labels off; on the reveal, hard cut to the plate in the endoderm", [], "Time compressed", ["N5"], "S1E01/S17 + S15"),
  shot("S17", "check", NC, "18", "from the back, top layer see-through (az 180, el 55), as S12", "Check 2: the rod alone, labels off, no spine drawn", [], "Simplified", (), "S1E01/S17"),
  shot("S18", "host", "host", None, "to camera", "Teaser: Nani tilts her head and asks. No props, no diagram", [], None, ["N1"], "S1E01/S24", key="warm key"),
  shot("SS1", "3D-adult+host", ADULT, "adult", "frame 1: the cut disc fills the frame, core ringed; Nani cut-in at ~1.5 s on her own plate", "Hook: the ringed core and the first caption phrase are on screen at 0 s, so it works muted; then Nani, then back to the core", [], "Not to scale", ["N1", "N2", "N3"], "S1E01/S18"),
  shot("SS2", "3D", NC, "16", "top → low behind the node (2 cuts)", "Cells go in at the node and stream to the head end", [], "Time compressed", (), "S1E01/S14"),
  shot("SS3", "3D", NC, "16.6", "cut across at x 0.5, from the head: wide → close (2 cuts)", "The plate lying in the bottom layer", [], "Simplified", (), "S1E01/S15"),
  shot("SS4", "3D", NC, "16.6→17.2", "cut across at x 0.5, close (2 cuts), 1.5 s hold on the rod", "The plate peels off and rolls up", ["Notochord"], "Time compressed", (), "S1E01/S15"),
  shot("SS5", "3D", NC, "18", "from the back → cut across, from the head (2 cuts)", "The rod's length, then its section view (D9)", ["Notochord"], "Simplified", (), "S1E01/S17"),
  shot("SS6", "3D-adult", ADULT, "adult", "spine segment → one cut disc → 2 s hold on the core", "What is left: the ringed core, with only bits of the rod in it", [], "Not to scale", ["N2", "N3"], "S1E01/S18"),
  shot("SS7", "endcard", "end card", None, "—", "'Full episode in the app' + chip 'Notochord · Part 3'; backdrop = the SS5 section", [], "Simplified", (), "S1E01/SS7"),
]

NEEDS = {
  "N1": "Host takes: Nani asks G01's question, the Short's cut-in and the teaser (S18), in both cameras. Same rig as S1E01. Step: S1E03V.",
  "N2": "Adult disc: use the geometry S1E01 S18 ends with. If S1E01 swaps its stand-in for the Z-Anatomy segment (D-021), these shots follow. Step: S1E03V.",
  "N3": "Adult disc look: ring the core, never tint it with a germ-layer colour or show it as one solid remnant; f7 says only bits remain. 'Adult' stamp + cm scale bar, as S1E01 S18. Step: S1E03V (G-Sci on stills).",
  "N4": "Primer: check that rod, endoderm and node all read in one day-18 frame at 210 px high. Day 17 is too early: most of the rod is still plate. Step: S1E03V animatic (G-Art).",
  "N5": "Day stamp counts back on a hard cut (S06, S07, S16). The size stamp and scale bar change on the same cut (day 18 ≈1.25 mm, day 16.6 ≈0.4 mm). Cells never run backwards. Step: S1E03V overlay.",
  "N6": "S05, S11, S12 and S14 show the Notochord label while the voice says 'the rod'. Carry it with the overlay's recall, or drop it; the label-timing check (MM7) decides. Step: S1E03V.",
  "N7": "⚑ for G-Sci, the adult remnant: G01, G15, G17, G19's why, R01, R06 and SS6 rest on f7 (✔). Larsen 4e ch3 p85 (Tier 2) has these cells dying in early childhood and nearby mesoderm replacing them. No card change (B7). Never word or draw it stronger than f7; re-check these if f7 changes. Step: S1E03V + S1E03R (G-Sci).",
}

PRONUN = [
  ("notochord", "NOH-toh-kord", "ˈnoʊtəˌkɔɹd"), ("endoderm", "EN-doh-derm", "ˈɛndoʊˌdɜɹm"),
  ("primitive node", "PRIM-ih-tiv NOHD", "ˈpɹɪmɪtɪv noʊd"), ("nucleus pulposus", "NOO-klee-us pul-POH-sus", "ˈnukliəs pʌlˈpoʊsəs"),
]
LEXICON = ["gastrulation", "germ layers", "primitive streak", "primitive node", "primitive pit", "epiblast", "hypoblast", "ectoderm", "mesoderm", "endoderm",
  "invagination", "notochord", "notochordal plate", "prechordal plate", "nucleus pulposus", "intervertebral", "vertebrae", "neural tube", "axial skeleton",
  "spine", "vertebra", "prenotochordal", "caudal", "cranial", "midline", "carnegie"]
KNOWN = {"general": ["spine", "midline"], "short": ["spine"]}

SPEC = 2
CORE = ["E05.02.01"]
REVIEW = {"general": {"endoderm": "E00.01.04"}, "short": {}}
PRIMER = {"general": {"parts": [
    {"term": "notochord", "line": "G03", "card": "E05.02.01", "token": "meso, outlined", "view": "day 18, still"},
    {"term": "endoderm", "line": "G04", "card": "E00.01.04", "token": "endo", "view": "day 18, still"},
    {"term": "primitive node", "line": "G05", "card": "E05.01.02", "token": "ctx + accent ring", "view": "day 18, ≤ 15° ease; then all parts in place"}], "hold": 2.0, "target_s": 15}}
IDEAS = {"general": [
    dict(id="S1E03.G.i01", frm="G01", to="G08", objective="Say what the rod was just before it was a rod.", check_by="G18", title="Trace it back", next_q="How did cells become a rod?"),
    dict(id="S1E03.G.i02", frm="G09", to="G12", objective="Put the steps in order: in at the node, along the midline, plate, rod.", check_by="E05.02.01", title="Plate to rod", next_q="What was the rod for?"),
    dict(id="S1E03.G.i03", frm="G13", to="G15", objective="Say that the notochord signals the spine to form and does not become it.", check_by="G19", title="Foreman, not brick", next_q="So what is our answer?"),
    dict(id="S1E03.G.i04", frm="G16", to="G20", objective="Say where the last bits of the notochord are in adults.", check_by="E05.02.01", title="The clue, solved"),
]}
RETIRED, SHOTS_RETIRED = [], []
PANEL_Q = {"general": "How did the notochord form, and what was it for?"}   # EDIT: the pause panel's question when the spoken one has no noun of its own (app text only, play_pack.py; G-Learn, S1E03L)
VCHECKS = {
  "G18": {"kind": "mcq", "card": "E05.02.01", "q": "q2", "options": ["Flat plate", "Nerve cord", "Ball of cells"], "answer": 0,
          "panel": "What was the rod just before it was a rod?", "why": "The cells first lie inside the endoderm as a flat plate. Then the plate lifts off and rolls into a solid rod."},
  "G19": {"kind": "mcq", "card": "E05.02.01", "q": "q1", "options": ["Turn into it", "Send signals", "Feed it"], "answer": 1,
          "panel": "What did the notochord do for the spine?", "why": "The notochord signals the spine to form. It does not become the bones: in adults only bits of it remain, in the disc cores."},
}
