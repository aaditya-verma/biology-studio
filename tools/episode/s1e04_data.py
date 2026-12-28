# S1E04 Body axes are set — the one source of the scripts and shot list (S1E04P, Bio · Episode · S1E04 script, 23 Dec 2026).
# EDIT: lines live here; build.py (episode argument: step EPT) renders the JSON + docs. Same shape as s1e05_data.py, spec 2.
# Facts: only E05.03.01 and E05.03.02. Both on main since 28 Dec 2026 (CK1): `draft_dep` says why a line would change with the card's wording.
# Plain-word glosses that are not card facts are listed in studio-docs/episodes/S1E04/table-read.md.

EPISODE, TITLE = "S1E04", "Body axes are set"
WPM = 143  # planning rate, as S1E01; the table read adds an estimate in Mary's voice (D-138)

PROFILES = {
  "general": {"name": "General Lesson cut", "frame": "16:9 (1920×1080 master, 1280×720 ship)", "level": "General", "depth": "Tier B core + Tier D core",
              "type": "Mystery, one signal and two jobs", "length_target": [100, 190], "language": "English", "host": "Nani (H-a)"},
  "short": {"name": "9:16 Short", "frame": "9:16 (1080×1920 master, 720×1280 ship)", "level": "General / pre-med", "depth": "one idea",
            "type": "Short (6 × 8 s)", "length_target": [44, 60], "language": "English", "host": "Nani (H-a)"},
}

A = lambda *n: [f"E05.03.01#{i}" for i in n]   # setting the body axes
B = lambda *n: [f"E05.03.02#{i}" for i in n]   # left–right signals

GENERAL = [
  # Cold open — one line, ≤ 10 s; takes over S1E02's teaser
  dict(id="G01", seg="Open", shot="S01", text="Your heart leans to one side. But how did a flat embryo tell head from tail, and left from right?", facts=A("f8") + B("f5"), hold=1.0, kind="question"),
  # Meet the parts — names and looks only
  dict(id="G02", seg="Open", shot="S02", text="To find out, meet two parts.", facts=[], hold=0.3, kind="primer"),
  dict(id="G03", seg="Open", shot="S02", text="The primitive streak: a groove where cells move in.", facts=A("f5"), hold=0.3, kind="primer"),
  dict(id="G04", seg="Open", shot="S03", text="And the primitive node: a knot at the streak's tip.", facts=B("f1"), new=["primitive node"], hold=2.0, kind="primer"),
  # 1 — the head end comes first
  dict(id="G05", seg="1 Head end first", shot="S04", text="You might think the streak comes first. But before it appears, the head end is already marked.", facts=A("m1", "f2"), hold=0.8, draft_dep="m1"),
  dict(id="G06", seg="1 Head end first", shot="S05", text="A patch of cells in the bottom layer has moved to the future head end.", facts=A("f2", "f3"), hold=0.8, draft_dep="f2"),
  dict(id="G07", seg="1 Head end first", shot="S06", text="Cells send each other signals. One, NODAL, sets up the streak. But this patch, the AVE, blocks it. So where can a streak form?", facts=A("f3", "f4", "f5"), new=["AVE", "NODAL"], hold=2.0, draft_dep="f4, f5"),
  # 2 — the tail end, and back and belly
  dict(id="G08", seg="2 The other end", shot="S07", text="At the other end. NODAL isn't blocked there, so it stays on, and the streak forms. That's the tail end.", facts=A("f5"), hold=1.0, draft_dep="f5"),
  dict(id="G09", seg="2 The other end", shot="S08", text="Picture a corridor with every light on. Switch off one end. No light moved; the other end just stays lit.", facts=A("f4", "f5"), hold=0.8, kind="analogy"),
  dict(id="G10", seg="2 The other end", shot="S09", text="Back and belly are set early too. Then other signals steer the middle layer toward back or belly.", facts=A("f1", "f6"), hold=1.0, draft_dep="f1, f6"),
  dict(id="G11", seg="2 The other end", shot="S10", text="One direction still isn't set: left and right. How does a disc choose a side?", facts=A("f1", "f7"), hold=2.0),
  # 3 — the same signal, kept to one side
  dict(id="G12", seg="3 Kept to one side", shot="S11", text="It uses NODAL again. A signal from the streak and its node switches it on for a second job.", facts=B("f1") + A("f7"), hold=0.8, draft_dep="f1"),
  dict(id="G13", seg="3 Kept to one side", shot="S11", text="The node is a place; NODAL is a signal.", facts=B("f1", "f2"), hold=1.0),
  dict(id="G14", seg="3 Kept to one side", shot="S12", text="Now NODAL is kept to the left. Signals along the midline act like a fence, so it can't cross over.", facts=B("f2", "f3"), hold=1.0, draft_dep="f2, f3"),
  dict(id="G15", seg="3 Kept to one side", shot="S13", text="On the left, it switches on PITX2, the left side's master gene. Later, PITX2 is back, on the left of the forming heart.", facts=B("f4", "f5"), new=["PITX2"], hold=1.0, draft_dep="f4, f5"),
  dict(id="G16", seg="3 Kept to one side", shot="S14", text="But why the left? Nobody knows. In mice, tiny hairs on the node beat, and may push the signal that way. In humans, that isn't confirmed.", facts=B("f6"), hold=1.0, draft_dep="f6 and its note"),
  dict(id="G16b", seg="3 Kept to one side", shot="S15", text="So how did the disc tell its ends and sides apart?", facts=[], hold=2.0, kind="question"),
  # Close — payoff, 2 Checks, preview, teaser
  dict(id="G17", seg="Close", shot="S15", text="One signal, two jobs. Kept to one end, it marks the tail. Kept to one side, it marks the left. That's why your heart leans.", facts=A("f4", "f5", "f8") + B("f2", "f5"), hold=2.0, draft_dep="both cards' adult lines"),
  dict(id="G18", seg="Close", shot="S16", text="Quick check. What does the patch at the head end do to NODAL: block it, boost it, or move it?", facts=[], hold=4.0, kind="check", check="E05.03.01 q1; chips 'Blocks it' / 'Boosts it' / 'Moves it'"),
  dict(id="G18a", seg="Close", shot="S16", text="It blocks NODAL; it doesn't move it.", facts=A("f4", "f5"), hold=1.5, kind="reveal"),
  dict(id="G19", seg="Close", shot="S17", text="And which direction is set last: head and tail, back and belly, or left and right?", facts=[], hold=4.0, kind="check", check="E05.03.01 q3 (refutes m2); chips 'Head and tail' / 'Back and belly' / 'Left and right'"),
  dict(id="G19a", seg="Close", shot="S17", text="Left and right.", facts=A("f1", "m2"), hold=1.5, kind="reveal"),
  dict(id="G20", seg="Close", shot="S18", text="Some of this probably starts even earlier. That's another story.", facts=A("f1"), hold=0.5, draft_dep="f1"),
  dict(id="G21", seg="Close", shot="S18", text="Next: how does a round disc become a pear?", facts=[], hold=1.0, kind="teaser"),
]

SHORT = [
  dict(id="R01", seg="Ch1 hook", shot="SS1", text="Why does your heart lean to one side? It started when you were a flat disc.", facts=B("f5", "f8"), hold=0.8, kind="question"),
  dict(id="R02", seg="Ch2", shot="SS2", title="WEEK THREE", text="In week three, a groove appears, with a knot at its head end.", facts=B("f1", "f8"), hold=1.2),
  dict(id="R03", seg="Ch3", shot="SS3", title="ONE SIGNAL", text="Cells here switch on NODAL, a signal they send each other.", facts=B("f1"), new=["NODAL"], hold=1.6),
  dict(id="R04", seg="Ch4", shot="SS4", title="LEFT ONLY", text="NODAL is kept to the left. Signals along the midline act like a fence.", facts=B("f2", "f3"), hold=1.5, draft_dep="f2, f3"),
  dict(id="R05", seg="Ch5", shot="SS5", title="THE LEFT GENE", text="On the left, it switches on PITX2, the left side's master gene. Later, PITX2 is on again as your heart forms.", facts=B("f4", "f5"), new=["PITX2"], hold=0.8, draft_dep="f4, f5"),
  dict(id="R06", seg="Ch6 payoff", shot="SS6", title="ONE SIDE", text="So your heart leans because one signal stayed on one side. Why the left? Still a mystery.", facts=B("f2", "f5", "f6"), hold=1.8, draft_dep="f6"),
  dict(id="R07", seg="End card", shot="SS7", text="Full episode in the app.", facts=[], hold=1.0, kind="endcard"),
]
SCRIPTS = {"general": GENERAL, "short": SHORT}

AX, SC = "sc-E00.01.01", "sc-E00.01.04"
BACK = "from the back (az 180, el 85)"
def shot(id, kind, scene, day, view, what, labels, tag, needs=(), new="none", reuse=None, **k):
    return dict(id=id, kind=kind, scene=scene, day=day, view=view, what=what, labels=list(labels), tag=tag, needs=list(needs), new=new, **({"reuse": reuse} if reuse else {}), **k)
PRE = "14 (before the streak)"
STAMP = "Day ≈ 14 · before the streak (day 15) · ≈0.2 mm"   # owner, 23 Dec 2026 (Q-c)
STAMP_CITE = "E05.01.01#f2 (streak day) · E00.01.03#f1 (size)"
SHOTS = [
  shot("S01", "host+3D", "host / " + AX, PRE, "Nani to camera on her own plate; hard cut to the disc " + BACK + " at 'a flat embryo'", "Nani asks. Then the plain disc, no streak, no labels: nothing tells you which way is which. No heart drawn", [], "Simplified", ["N1", "N2"], "host take + pre-streak disc", "S1E01/S01", key="Nani: warm key, no tokens on screen", stamp=STAMP, stamp_cite=STAMP_CITE),
  shot("S02", "3D", AX, "17", BACK + ", still", "Primer 1: the streak lit, rest dimmed", ["Primitive streak"], "Simplified", (), reuse="S1E01/S04"),
  shot("S03", "3D", AX, "17", "same camera as S02, still", "Primer 2: the node ringed at the streak's tip; then both parts in place for the 2 s hold. The streak label carries over", ["Primitive node", "Primitive streak"], "Simplified", (), reuse="S1E01/S05"),
  shot("S04", "3D", AX, "17 → 14 (before the streak)", "same camera, still", "The streak lit; on 'before it appears', streak and node fade out, the stamp changes to the pre-streak one and the empty head end is ringed", [], "Simplified", ["N2"], "streak fades to the pre-streak disc", stamp=STAMP, stamp_cite=STAMP_CITE),
  shot("S05", "3D", AX, PRE, "from below and the right (az −120, el −35), slow; the bottom layer faces us", "The patch is already at the head end: its outline fades in there. No sliding: the voice says it has moved, and that happened much earlier than this day. Same colour as the bottom layer, marked by a pattern and an outline", [], "Simplified", ["N2", "N3"], "pre-streak disc + AVE patch", stamp=STAMP, stamp_cite=STAMP_CITE),
  shot("S06", "3D", AX, PRE, "lengthwise cut, from the right (az −90, el 14), still; 2 s hold", "The NODAL field covers the whole disc; on 'blocks it' it fades out over the patch. The other end keeps it", ["NODAL", "AVE"], "Simplified", ["N2", "N3", "N4"], "AVE patch + NODAL field, blocked at the head end", stamp=STAMP, stamp_cite=STAMP_CITE),
  shot("S07", "3D", AX, PRE + " → 15", BACK + ", still", "The field stays at one end only; the streak appears inside it", ["NODAL", "Primitive streak"], "Time compressed", ["N2", "N4"], "NODAL field, tail end", stamp=STAMP, stamp_cite=STAMP_CITE),
  shot("S08", "3D", AX, PRE, "same camera as S07, still", "A step back in time, with streak and node hidden and the pre-streak stamp. While the voice makes the corridor comparison, the field shows it: whole disc on, head end off, tail end still on. It dims in place and never slides. No corridor and no lamps drawn", ["NODAL"], "Simplified", ["N2", "N4"], "NODAL field, replay", stamp=STAMP, stamp_cite=STAMP_CITE),
  shot("S09", "3D", SC, "16", "lengthwise cut, from the right (az −90, el 14), still", "Dorsal and ventral arrows light in turn on 'back' and 'belly'; the middle layer is lit. No second field drawn: these signals are said, not shown", ["Mesoderm"], "Simplified", (), reuse="S1E01/S10"),
  shot("S10", "3D", SC, "15", BACK + ", still; 2 s hold", "The stamp steps back to day 15, when the streak has just appeared. The midline is a thin dashed guide; the two halves look exactly the same", ["Midline"], "Simplified", ["N6"], "midline guide"),
  shot("S11", "3D", SC, "15→16", "close on the node (az 180, el 70), still", "The node and streak pulse once, plain; the NODAL field comes on evenly around the node. On G13 the ring sits on the node, then the NODAL label lifts", ["Primitive node", "NODAL"], "Time compressed", ["N4", "N6"], "NODAL field at the node"),
  shot("S12", "3D", SC, "16→17", BACK + ", eases back until both halves show", "The right part of the field fades in place and the left stays. It then keeps to the left of the dashed midline", ["NODAL", "Left", "Right", "Midline"], "Simplified", ["N4", "N6"], "NODAL field, left side only"),
  shot("S13", "3D", SC, "17", "same camera as S12, still", "The top layer fades so the middle layer shows. In it, on the left and away from the midline, a second pattern comes on: PITX2. The right stays plain. The heart is said, not drawn", ["PITX2", "Left"], "Simplified", ["N4", "N6"], "PITX2 pattern, left side only"),
  shot("S14", "3D+diagram", SC + " (first beat), then new: sc-S1E04-14 (mouse node diagram)", "17, then none", "S13's camera, still; then an own flat diagram in its own frame, seen from the back with the head end up", "First beat, on 'Nobody knows': the disc of S13, still. Then the diagram: the node with a few short hairs that beat, and a dashed arrow to the left with a question mark. On 'In humans', the diagram dims", ["Mouse", "Cilia", "Left"], "Not to scale", ["N5"], "node cilia diagram"),
  shot("S15", "3D", SC + " / " + AX, "17 → 14 (before the streak) → 17", BACK + ", still; 2 s hold on the question, 2 s at the end", "Opens on the plain day-17 disc for the question (idea pause). Beat 1, pre-streak stamp, streak hidden: the field on at the tail end only, then it fades out. Beat 2, stamp 'Day 17': the left side on, the right plain. No ring on the head end: Check 1 comes next. No heart drawn", ["NODAL", "Tail end", "Left"], "Time compressed", ["N2", "N4", "N6", "N7"], "both NODAL steps, one after the other", stamp=STAMP, stamp_cite=STAMP_CITE),
  shot("S16", "check", AX, PRE, "lengthwise cut, as S06, labels off", "Check 1: the patch ringed, no field shown. On the reveal, the field shows again with its label: off over the patch, on at the other end", ["NODAL"], "Simplified", ["N2", "N3", "N4"], "as S06", stamp=STAMP, stamp_cite=STAMP_CITE),
  shot("S17", "check", SC, "17", "tilted view (az 150, el 45)", "Check 2: no labels, all three axis arrows evenly lit. On the reveal, the left–right arrow lights and its two labels fade in", ["Left", "Right"], "Simplified", ["N6"], "left–right arrow in the axis set", note="Left and Right come on at the reveal only"),
  shot("S18", "host", "host", None, "to camera", "Nani closes: one line on a later season, then the teaser question. No pear, no props, no diagram", [], None, ["N1"], "host take", "S1E01/S24", key="warm key"),
  shot("SS1", "host+3D", "host / " + SC, "17", "frame 1: the disc " + BACK + "; Nani cut-in at ~1.5 s on her own plate; back to the disc at 'It started', closer on 'flat disc'", "Hook: the left half outlined and the first caption at 0 s, so it works muted. Outline only, no stipple and no glow. No heart drawn", [], "Simplified", ["N1", "N6"], "left half outlined"),
  shot("SS2", "3D", AX, PRE + " → 16", "whole disc → close on the streak → close on its head end (3 cuts, none over 3 s)", "The groove appears; the knot ringed at its head end, not named", [], "Time compressed", ["N2"], "pre-streak disc", "S1E01/SS2", stamp=STAMP, stamp_cite=STAMP_CITE),
  shot("SS3", "3D", SC, "16", "close on the knot, then wider (3 cuts, none over 3 s)", "The knot and streak pulse once; the NODAL field comes on evenly around the knot", ["NODAL"], "Simplified", ["N4"], "as S11"),
  shot("SS4", "3D", SC, "16→17", BACK + ": whole disc → the midline, close → whole disc (3 cuts, none over 3 s)", "The right part of the field fades in place; the left stays, up to the dashed midline", ["NODAL", "Left", "Right"], "Simplified", ["N4", "N6"], "as S12"),
  shot("SS5", "3D", SC, "17", BACK + ": left side close → whole disc → left side close → whole disc (4 cuts, none over 3 s)", "The top layer fades; the PITX2 pattern comes on in the left middle layer. No heart drawn", ["PITX2", "Left"], "Simplified", ["N4", "N6"], "as S13"),
  shot("SS6", "3D", SC, "17", BACK + ": whole disc → left side → whole disc, 1.8 s hold (3 cuts, none over 3 s)", "The NODAL field on the left, the right plain; ends on the outline of frame 1, so it loops. No hairs drawn: the Short does not mention them", ["NODAL", "Left"], "Simplified", ["N4", "N6"], "as S15, beat 2"),
  shot("SS7", "endcard", "end card", None, "—", "'Full episode in the app' + chip 'Body axes · Part 4'; backdrop = the SS6 frame", [], "Simplified", (), "none", "S1E01/SS7"),
]

NEEDS = {
  "N1": "Host takes: Nani asks G01, the Short's cut-in, and the close (S18), in both cameras. Same rig as S1E01. She must not point left or right: her left is not the viewer's. Step: S1E04V.",
  "N2": "NEW · the disc before the streak: the day-15 disc with streak and node hidden, no new scene. Stamp on every such shot (owner, 23 Dec 2026): 'Day ≈ 14 · before the streak (day 15) · ≈0.2 mm'. Day from E05.01.01 f2 [E05.01, E06.06 Tbl 6.4 · R06 CS6], size from E00.01.03 f1 [E06.06 Tbl 6.4 · R06, R08]. A size exists, so the scale bar stays on and the tag is not 'Not to scale'. f2 gives the streak as days 14–15: keep the ≈. In S04, S07, S15 and SS2 the size stamp and scale bar change with the day: never carry ≈0.2 mm onto day 16 or 17. It is a long stamp: check it at 210 px high and in the Short's stamp band. Step: S1E04V (G-Sci on stills, G-Art).",
  "N3": "NEW · AVE patch, in the bottom layer at the head end. It keeps the --g-hypo colour (B3): pattern and outline only, no new hue. It is already in place on day ≈ 14: never animate its move, which the book puts at about days 5.5–6 (E03.05). Do not draw or name it as the prechordal plate (S1E02), which comes later and from other cells. Step: S1E04V (G-Sci on stills).",
  "N4": "NEW · signal fields, for NODAL and PITX2. A fine still stipple on the disc surface in the neutral --g-ctx, one pattern each. Its label or a legend chip stays on whenever the field shows (playbook §2 item 8: no unlabelled glow). Not a layer token, not the accent, not floating dots (they read as cells). The field dims or appears in place; it never slides from one end to the other, because that is the wrong answer in Check 1. PITX2 is a gene switched on inside cells: its pattern sits on the middle layer, not between cells. The head–tail step and the left–right step happen at different times: never show both fields at once (S15). Step: S1E04V (G-Sci + G-Art on stills).",
  "N5": "NEW · node cilia, S14 only. A flat diagram with its own frame, labelled 'Mouse' for as long as it shows, no human day or size stamp and 'Not to scale'. Never drawn on our human disc. The arrow to the left is dashed with a question mark ('may'). Draw only what E05.03.02 f6 and its note say: hairs that beat. Hairs per cell and the exact motion need a source: Nonaka 1998, Cell 95:829 (PMID 9865700) is a lead, not yet read or registered. RESEARCH TO-DO, blocks S14 (owner, 23 Dec 2026): no drawing until a source is in the registry. Step: librarian, then S1E04V (G-Sci).",
  "N6": "Left and right are the embryo's own. Every left–right shot looks at the back with the head end up, so the embryo's left is on the viewer's left. Never cut to a view from the belly or from the head during G12–G17 or in the Short: the sides would swap on screen. Keep 'Left' on whenever a one-sided field shows; add 'Right' in S12 and SS4, and at the S17 reveal. The midline is a thin dashed guide, not a wall and not the notochord. Step: S1E04V (G-Sci on stills).",
  "N7": "S15 must read at 210 px high: two beats, never more than two labels at once, each up for at least 1.5 s. Allow time for the change of stamp. Step: S1E04V (G-Art).",
  "N8": "Honesty lines for the description of both cuts: the beating hairs are known from mice and not confirmed on the human node; part of the left–right story (the serotonin step, not spoken) also rests on animal work; NODAL fading at the head end is shown step by step to explain it, not in real time (S06, S08). Step: S1E04R (description).",
  "N9": "Closed: E05.03.01 and E05.03.02 on main since 28 Dec 2026, CK1; compared with the drafts there, no spoken word changed.",
}

PRONUN = [
  ("primitive streak", "PRIM-ih-tiv STREEK", "ˈpɹɪmɪtɪv stɹiːk"), ("primitive node", "PRIM-ih-tiv NOHD", "ˈpɹɪmɪtɪv noʊd"), ("AVE", "AY-vee-EE (three letters)", "ˌeɪviːˈiː"),
  ("NODAL", "NOH-dul", "ˈnoʊdəl"), ("PITX2", "PIT-ex-TOO", "ˌpɪtɛksˈtuː"),
]
LEXICON = ["primitive streak", "primitive node", "ave", "anterior visceral", "nodal", "pitx2", "cilia", "epiblast", "hypoblast", "mesoderm", "ectoderm", "endoderm", "bmp4", "fgf", "lefty", "cerberus", "serotonin",
  "sonic", "gastrulation", "lateral plate", "notochord", "prechordal", "situs", "laterality", "cranial", "caudal", "dorsal", "ventral", "blastocyst", "morula"]
KNOWN = {"general": [], "short": []}

SPEC = 2
CORE = ["E05.03.01", "E05.03.02"]
REVIEW = {"general": {"primitive streak": "E00.01.01"}, "short": {}}
PRIMER = {"general": {"parts": [
    {"term": "primitive streak", "line": "G03", "card": "E00.01.01", "token": "ctx, lit", "view": "day 17, still"},
    {"term": "primitive node", "line": "G04", "card": "E05.01.02", "token": "ctx + accent ring", "view": "day 17, still; then both parts in place"}], "hold": 2.0, "target_s": 15}}
IDEAS = {"general": [
    dict(id="S1E04.G.i01", frm="G01", to="G07", objective="Say what the patch at the head end does to NODAL.", check_by="G18", title="Head end first", next_q="Where can a streak form?"),
    dict(id="S1E04.G.i02", frm="G08", to="G11", objective="Explain why the streak forms at the tail end.", check_by="E05.03.01", title="The other end", next_q="How does it choose a side?"),
    dict(id="S1E04.G.i03", frm="G12", to="G16b", objective="Explain how NODAL marks the left side.", check_by="E05.03.02", title="Kept to one side", next_q="So how did the disc tell?"),
    dict(id="S1E04.G.i04", frm="G17", to="G21", objective="Say which of the three body axes is set last.", check_by="G19", title="One signal, two jobs"),
]}
RETIRED, SHOTS_RETIRED = [], []
VCHECKS = {
  "G18": {"kind": "mcq", "card": "E05.03.01", "q": "q1", "options": ["Blocks it", "Boosts it", "Moves it"], "answer": 0,
          "panel": "What does the patch at the head end (the AVE) do to NODAL?", "why": "The patch releases blockers that switch NODAL off at the head end. NODAL doesn't travel to the tail end: it just stays on there."},
  "G19": {"kind": "mcq", "card": "E05.03.01", "q": "q3", "options": ["Head and tail", "Back and belly", "Left and right"], "answer": 2,
          "panel": "Which direction is set last?", "why": "Head and tail, and back and belly, are set before the streak forms. Left and right need signals from the node and streak."},
}

# Pauses for Mary (respell.json). The words never change.
PAUSES = {
  "G16b": "So how did the disc [pause 300] tell its ends and sides apart?",
  "R05": "On the left, [pause 200] it switches on PITX2, [pause 300] the left side's master gene. [pause 400] Later, PITX2 is on again as your heart forms.",
  "R03": "Cells here switch on NODAL, [pause 400] a signal they send each other.",
  "R02": "In week three, [pause 300] a groove appears, [pause 400] with a knot at its head end.",
  "R01": "Why does your heart lean to one side? [pause 600] It started when you were a flat disc.",
  "G20": "Some of this probably starts even earlier. [pause 300] That's another story.",
  "G19": "And which direction is set last: [pause 400] head and tail, [pause 200] back and belly, [pause 200] or left and right?",
  "G18a": "It blocks NODAL; [pause 300] it doesn't move it.",
  "G17": "One signal, [pause 200] two jobs. [pause 400] Kept to one end, [pause 200] it marks the tail. [pause 400] Kept to one side, [pause 200] it marks the left. [pause 500] That's why your heart leans.",
  "G16": "But why the left? [pause 300] Nobody knows. [pause 400] In mice, tiny hairs on the node beat, [pause 200] and may push the signal that way. [pause 300] In humans, that isn't confirmed.",
  "G15": "On the left, [pause 200] it switches on PITX2, [pause 300] the left side's master gene. [pause 400] Later, PITX2 is back, [pause 200] on the left of the forming heart.",
  "G12": "It uses NODAL again. [pause 400] A signal from the streak and its node [pause 300] switches it on for a second job.",
  "G10": "Back and belly are set early too. [pause 400] Then other signals steer the middle layer [pause 200] toward back or belly.",
  "G09": "Picture a corridor [pause 200] with every light on. [pause 300] Switch off one end. [pause 500] No light moved; [pause 300] the other end just stays lit.",
  "G08": "At the other end. [pause 400] NODAL isn't blocked there, [pause 200] so it stays on, [pause 200] and the streak forms. [pause 300] That's the tail end.",
  "G07": "Cells send each other signals. [pause 300] One, NODAL, [pause 200] sets up the streak. [pause 400] But this patch, the AVE, [pause 200] blocks it. [pause 400] So where can a streak form?",
  "G06": "A patch of cells [pause 200] in the bottom layer [pause 200] has moved to the future head end.",
  "G04": "And the primitive node: [pause 400] a knot at the streak's tip.",
  "G03": "The primitive streak: [pause 300] a groove where cells move in.",
  "G01": "Your heart leans to one side. [pause 500] But how did a flat embryo [pause 200] tell head from tail, [pause 200] and left from right?",
  "G02": "To find out, [pause 200] meet two parts.",
  "G05": "You might think the streak comes first. [pause 400] But before it appears, [pause 200] the head end is already marked.",
  "G11": "One direction still isn't set: [pause 200] left and right. [pause 400] How does a disc choose a side?",
  "G13": "The node is a place; [pause 500] NODAL is a signal.",
  "G14": "Now NODAL is kept to the left. [pause 400] Signals along the midline act like a fence, [pause 400] so it can't cross over.",
  "G18": "Quick check. [pause 400] What does the patch at the head end do to NODAL: [pause 600] block it, [pause 200] boost it, [pause 200] or move it?",
  "G21": "Next: [pause 400] how does a round disc [pause 200] become a pear?",
  "R04": "NODAL is kept to the left. [pause 500] Signals along the midline [pause 200] act like a fence.",
  "R06": "So your heart leans [pause 200] because one signal stayed on one side. [pause 400] Why the left? [pause 300] Still a mystery.",
}
