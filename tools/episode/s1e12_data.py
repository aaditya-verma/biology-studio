# S1E12 Intermediate mesoderm — the one source of the scripts and shot list (S1E12P, Bio · Episode · S1E12 script, 23 Dec 2026).
# EDIT: lines live here; build.py (episode argument: step EPT) renders the JSON + docs. Same shape as s1e11_data.py, spec 2.
# Facts: only E06.02.05 (reviewed) and E06.02.07, E06.02.08 (on main since 28 Dec 2026, CK1). Never renumber lines, shots or ideas (A2).
# No Lesson is planned for S1E12, so there are no Lesson slots.

EPISODE, TITLE = "S1E12", "Intermediate mesoderm"
WPM = 143  # planning rate, as S1E01–S1E15; the table read adds an estimate in Mary's voice (D-138)
FLAG_OK = ("E06.02.08#f6",)  # D-039: the lines leave the month out

PROFILES = {
  "general": {"name": "General Lesson cut", "frame": "16:9 (1920×1080 master, 1280×720 ship)", "level": "General", "depth": "Tier A and B core of three cards",
              "type": "Mystery with a false lead", "length_target": [100, 190], "language": "English", "host": "Nani (H-a)"},
  "short": {"name": "9:16 Short", "frame": "9:16 (1080×1920 master, 720×1280 ship)", "level": "General / pre-med", "depth": "one idea",
            "type": "Short (6 × 8 s)", "length_target": [44, 60], "language": "English", "host": "Nani (H-a)"},
}

I = lambda *n: [f"E06.02.05#f{i}" for i in n]   # intermediate mesoderm
V = lambda *n: [f"E06.02.07#f{i}" for i in n]   # two ways to make a vessel
B = lambda *n: [f"E06.02.08#f{i}" for i in n]   # where blood is made

GENERAL = [
  dict(id="G01", seg="Open", shot="S01", text="Your kidneys began in one narrow strip. But your first blood formed outside your body. Is that where your blood comes from?", facts=I(4, 5)+B(1), hold=0.8, kind="question"),
  # Meet the parts — names and looks only
  dict(id="G02", seg="Open", shot="S02", text="To answer that, meet three parts.", facts=[], hold=0.3, kind="primer"),
  dict(id="G03", seg="Open", shot="S02", text="Mesoderm: the embryo's middle layer.", facts=I(5), hold=0.3, kind="primer"),
  dict(id="G04", seg="Open", shot="S03", text="Intermediate mesoderm: the narrow strip, between two wider ones.", facts=I(5), new=["intermediate mesoderm"], hold=0.3, kind="primer"),
  dict(id="G05", seg="Open", shot="S04", text="The yolk sac: a sac below the embryo.", facts=V(3), new=["yolk sac"], hold=2.0, kind="primer"),
  # 1 — the narrow strip
  dict(id="G06", seg="1 The narrow strip", shot="S05", text="Low down, the strip is one long cord. Higher up, from neck to upper chest, it is small repeating clusters.", facts=I(3, 2), hold=1.0),
  dict(id="G07", seg="1 The narrow strip", shot="S06", text="This strip builds the sex glands, and the kidney's urine-making units.", facts=I(4), hold=2.0),
  # 2 — blood islands: the false lead
  dict(id="G08", seg="2 Blood islands", shot="S07", text="Now, blood islands: clumps of mesoderm cells that gather around the yolk sac in week three.", facts=B(1)+V(1, 3), new=["blood islands"], hold=1.0),
  dict(id="G09", seg="2 Blood islands", shot="S08", text="Cells in the middle become blood. Cells at the edge go on to line new vessels.", facts=V(5, 6, 7)+B(1), hold=1.5),
  dict(id="G10", seg="2 Blood islands", shot="S09", text="So blood does start outside your body. But these first cells do not last. Something else must take over.", facts=B(1, 2, 3), hold=2.0),
  # 3 — the first vessels
  dict(id="G11", seg="3 The first vessels", shot="S10", text="To find it, follow the vessels. Soon, islands form inside the embryo too. Their edge cells join into tubes.", facts=V(3, 1, 6, 7), hold=0.5),
  dict(id="G12", seg="3 The first vessels", shot="S10", text="Building a vessel from scratch is vasculogenesis.", facts=V(1), new=["vasculogenesis"], hold=1.5),
  dict(id="G13", seg="3 The first vessels", shot="S11", text="One of these first vessels is the aorta, the embryo's main artery.", facts=V(8), hold=1.0),
  dict(id="G14", seg="3 The first vessels", shot="S12", text="Later, new vessels can sprout from old ones, like side streets off a main road. That is angiogenesis. So which blood lasts?", facts=V(2), new=["angiogenesis"], hold=2.0, kind="analogy"),
  # 4 — the lasting cells
  dict(id="G15", seg="4 The lasting cells", shot="S13", text="Now look beside the aorta. Here the lasting cells begin.", facts=B(3), hold=0.5),
  dict(id="G16", seg="4 The lasting cells", shot="S13", text="These cells keep making new blood. They are blood stem cells.", facts=B(3), new=["blood stem cells"], hold=1.0),
  dict(id="G17", seg="4 The lasting cells", shot="S14", text="Remember our strip? This spot is named after the aorta and two things the strip builds: sex glands and an early kidney.", facts=B(3)+I(1, 4), hold=1.0),
  dict(id="G18", seg="4 The lasting cells", shot="S15", text="From here, stem cells settle in the liver. It makes most of the blood from about month two to seven, before birth.", facts=B(4, 5), hold=1.0),
  dict(id="G19", seg="4 The lasting cells", shot="S16", text="Then stem cells settle in the bone marrow. It takes over, and the liver stops making blood.", facts=B(6, 7), hold=2.0),
  # Close — payoff, 2 Checks, teaser
  dict(id="G20", seg="Close", shot="S17", text="Does your blood come from outside? No. Blood starts twice. First, short-lived cells outside. Then the lasting cells, inside, beside the aorta.", facts=B(1, 2, 3), hold=2.0),
  dict(id="G21", seg="Close", shot="S18", text="Quick check. A small vessel grows from a larger one. Vasculogenesis or angiogenesis?", facts=[], hold=4.0, kind="check", check="card E06.02.07 q1; chips 'Vasculogenesis' / 'Angiogenesis'"),
  dict(id="G21a", seg="Close", shot="S18", text="Angiogenesis. It starts from a vessel already there.", facts=V(2), hold=2.0, kind="reveal"),
  dict(id="G22", seg="Close", shot="S19", text="Month five, before birth. What makes most of the blood: bone marrow, yolk sac, or liver?", facts=[], hold=4.0, kind="check", check="card E06.02.08 q3, three of its options; chips 'Bone marrow' / 'Yolk sac' / 'Liver'"),
  dict(id="G22a", seg="Close", shot="S19", text="The liver. The bone marrow takes over later.", facts=B(5, 6, 7), hold=2.0, kind="reveal"),
  dict(id="G23", seg="Close", shot="S20", text="Next: how a flat sheet becomes a body.", facts=[], hold=1.0, kind="teaser"),
]

SHORT = [
  dict(id="R01", seg="Ch1 hook", shot="SS1", text="Your first blood cells were made outside your body. Is that where your blood comes from?", facts=B(1, 3), hold=0.8),
  dict(id="R02", seg="Ch2", shot="SS2", title="OUTSIDE FIRST", text="Week three. Cells gather in clumps around the yolk sac, a sac below the embryo.", facts=B(1)+V(1, 3), new=["yolk sac"], hold=1.0),
  dict(id="R03", seg="Ch3", shot="SS3", title="NOT FOR LONG", text="Cells in the middle of each clump become blood. But these first cells do not last.", facts=V(5)+B(1, 2), hold=1.5),
  dict(id="R04", seg="Ch4", shot="SS4", title="THE LASTING CELLS", text="The lasting cells begin inside, beside the main artery, the aorta. These blood stem cells keep making new blood.", facts=B(3)+V(8), new=["blood stem cells"], hold=1.0),
  dict(id="R05", seg="Ch5", shot="SS5", title="TWO MOVES", text="Stem cells settle in the liver first, and make blood there. Later, the bone marrow takes over.", facts=B(4, 5, 6, 7), hold=1.5),
  dict(id="R06", seg="Ch6 payoff", shot="SS6", title="BLOOD STARTS TWICE", text="So, no. Blood starts twice. Once outside, for a short time. Then inside, to last.", facts=B(1, 2, 3), hold=1.8),
  dict(id="R07", seg="End card", shot="SS7", text="Full episode in the app.", facts=[], hold=1.0, kind="endcard"),
]
SCRIPTS = {"general": GENERAL, "short": SHORT}

TR = "sc-E07.01.01"
BI = "new: sc-S1E12-islands (yolk sac and blood islands, N3)"
VS = "new: sc-E07.01.01 + first vessels (N4)"
LG = "new: sc-S1E12-strip (the strip lengthwise, N5)"
BD = "new: sc-S1E12-relay (our own body diagram, N6)"
def shot(id, kind, scene, day, view, what, labels, tag, needs=(), cover="V5a", **k):
    return dict(id=id, kind=kind, scene=scene, day=day, view=view, what=what, labels=list(labels), tag=tag, needs=list(needs), cover=cover, **k)
CUT = "cut face, from the tail side (az 180, el 8)"
SHOTS = [
  shot("S01", "3D+host", BI, "19", "wide on the embryo and its yolk sac, slow push-in; hard cut to Nani on her own plate at 'Is that'", "The puzzle: on 'narrow strip' the strip is lit; on 'outside' the light moves to the yolk sac wall. Then Nani asks to camera", [], "Simplified", ["N1", "N3", "N9"], "new", key="Nani: warm key, no layer colours on her plate"),
  shot("S02", "3D", TR, "18", CUT + ", still", "G02: the whole slice. G03: all of the mesoderm lit, rest dimmed", ["Mesoderm"], "Simplified", ["N2"]),
  shot("S03", "3D", TR, "18", "same camera as S02, still", "The narrow strip lit on both sides, rest dimmed", ["Intermediate mesoderm"], "Simplified", ["N2", "N8"]),
  shot("S04", "3D", BI, "19", "wide side view, still", "The yolk sac outlined below the embryo, rest dimmed; then all three parts in place for the 2 s hold", ["Yolk sac"], "Simplified", ["N3", "N9"], "new"),
  shot("S05", "diagram", LG, None, "the back, head end up, slow move from the lower trunk up to the neck", "The strip on both sides: one unbroken cord low down, then small repeating clusters from the upper chest to the neck. Three or more clusters, no exact count", [], "Simplified", ["N5"], "new"),
  shot("S06", "diagram", LG, None, "pull back from S05 to the whole strip, ends still", "The whole strip lit, held. No kidney and no sex gland is drawn", [], "Simplified", ["N5"], "new"),
  shot("S07", "3D", BI, "19", "from S04's wide view, push in to the yolk sac wall", "Opens with one or two clumps already formed, so the label has a target. More loose mesoderm cells draw together into clumps. Ends still", ["Blood islands"], "Time compressed", ["N3"], "new"),
  shot("S08", "3D", BI, "19", "one island, cut open, close, still", "The middle cells lit, then the edge cells, each on its word. The edge flattens into a lining", [], "Time compressed", ["N3", "N7"], "new"),
  shot("S09", "3D", BI, "19", "pull back to S04's wide view, still", "The islands on the yolk sac lit, the embryo above dimmed. On 'do not last' the light on the islands goes down and the day stamp goes with it, because they do not end on day 19. No cell is shown dying", [], "Simplified", ["N3", "N9"], "new"),
  shot("S10", "3D", VS, "20→21", "cut face, close on the lateral plate, still", "Clumps appear in the lateral plate mesoderm; their edge cells join end to end into a tube. Ends on an open tube", ["Vasculogenesis"], "Time compressed", ["N2", "N4", "N7"], "V5a, part"),
  shot("S11", "3D", VS, "28", CUT + ", still", "Hard cut to day 28. One vessel under the notochord, ringed", ["Aorta"], "Simplified", ["N2", "N4", "N10"], "V5a, part"),
  shot("S12", "3D", VS, "28", "close on a stretch of one small vessel, lengthwise, still", "A bud grows from the vessel's side and opens into a branch. The road is spoken, never drawn", ["Angiogenesis"], "Time compressed", ["N4"], "new"),
  shot("S13", "3D", VS, "28", "same camera as S11, slow push-in, ends still", "The tissue around the aorta is ringed and a few marked cells light up in it. This says where, not which day (N10)", ["Blood stem cells"], "Simplified", ["N2", "N4", "N10"], "V5a, part"),
  shot("S14", "3D", VS, "28", "same camera as S13's end, still", "On 'our strip' the narrow strip near the aorta lights up on both sides. The marked cells stay beside the aorta, dimmed; none in the strip. No gland and no kidney is drawn", [], "Simplified", ["N2", "N4", "N8"], "V5a, part"),
  shot("S15", "diagram", BD, "none, then months 2–7", "flat body diagram, side view, still", "The stop beside the aorta is lit, with no month. Then the liver lights up, and only now the stamp 'months 2–7' appears. No route is drawn", ["Liver"], "Not to scale", ["N6"], "new"),
  shot("S16", "diagram", BD, "from month 7", "same as S15, still", "The bone marrow in the thigh bone lights up; then the liver's light goes down", ["Bone marrow"], "Not to scale", ["N6", "N11"], "new"),
  shot("S17", "3D", BI + " + first vessels", "19, then 28", "S09's wide view; hard cut to S11's slice, still", "Payoff: the yolk sac islands lit, then dimmed as the day stamp goes; then the slice with the spot beside the aorta lit and held", [], "Simplified", ["N2", "N3", "N4", "N10"], "new + V5a"),
  shot("S18", "check", VS, "28", "a different vessel and angle from S12, still", "Check 1: a branch already halfway out of a larger vessel, labels off; on the reveal the parent vessel is lit", [], "Simplified", ["N4"], "new"),
  shot("S19", "check", BD, "month 5", "as S15, labels off, still", "Check 2: the diagram evenly lit, no stop lit; on the reveal the liver is lit and labelled", ["Liver"], "Not to scale", ["N6"], "new"),
  shot("S20", "host", "host", None, "to camera", "Teaser: Nani, light. No props, no diagram", [], None, ["N1"], "host kit", key="warm key"),
  shot("SS1", "3D+host", BI, "19", "frame 1: embryo and yolk sac fill the frame, islands lit; Nani cut-in at ~2 s on her own plate; back", "Hook: the lit islands sit clearly outside the embryo in frame 1, and the first caption is on screen at 0 s, so it works muted", [], "Simplified", ["N1", "N3", "N9"], "new"),
  shot("SS2", "3D", BI, "19", "wide → the wall → one clump, close (3 views, each under 3 s)", "Clumps gather in the yolk sac wall", ["Yolk sac"], "Time compressed", ["N3", "N9"], "new"),
  shot("SS3", "3D", BI, "19", "one island → cut open, close → wide (3 views), 1.5 s hold", "The middle cells lit; then, wide, the islands' light goes down and the day stamp goes with it", [], "Time compressed", ["N3", "N7"], "new"),
  shot("SS4", "3D", VS, "28", "cut face, wide → under the notochord → closer beside the aorta (3 views)", "The aorta ringed, then a few marked cells lit beside it", ["Aorta", "Blood stem cells"], "Simplified", ["N2", "N4", "N10"], "V5a, part"),
  shot("SS5", "diagram", BD, "months 2–7, then from month 7", "body diagram, wide → liver → thigh bone (3 views), 1.5 s hold", "The liver lights up, then the bone marrow; the liver's light goes down", ["Liver", "Bone marrow"], "Not to scale", ["N6", "N11"], "new"),
  shot("SS6", "3D", BI + " + first vessels", "19, then 28", "wide yolk sac view → slice → closer beside the aorta (3 views), 1.8 s hold", "The islands lit, then dimmed as the day stamp goes; then the spot beside the aorta lit and held", [], "Simplified", ["N3", "N4", "N10"], "new + V5a"),
  shot("SS7", "endcard", "end card", "28", "—", "'Full episode in the app' + chip 'Intermediate mesoderm · Part 12'; backdrop = the day-28 slice with its stamp and scale bar", [], "Simplified", ["N4"], "V5a, part"),
]

NEEDS = {
  "N1": "Host takes: Nani asks G01's question, the Short's cut-in, and the teaser (S20), in both cameras. Same rig as S1E01. Step: S1E12V.",
  "N2": "Reuse the shared Blender trunk loft that S1E11V builds from sc-E07.01.01 (S1E11's N2). S1E12V must wait for it. Days used: 18, 20, 21, 28. Step: S1E11V, then S1E12V.",
  "N3": "NEW, the blood islands. One small set, two states. (a) Wide: the day-19 embryo in side section, with its yolk sac below. (b) Close: a patch of yolk sac wall where loose mesoderm cells gather into clumps, one clump cut open to show middle and edge. The card says only 'week 3'; day 19 sits inside it and matches the age of the book's own picture of this stage (E06.02, Fig. 6.15; not copied). Draw the islands in the mesoderm outside the sac's endoderm lining, never inside the sac's space. Do not draw the sac smaller than the embryo. Step: S1E12V.",
  "N4": "NEW, the first vessels in the trunk slice: sc-E07.01.01 lists 'blood vessels not shown'. Add clumps in the lateral plate that join into a tube (days 20 to 21; the book says only a little later than the yolk sac's), the aorta (day 28, in the midline, between the notochord and the root of the dorsal mesentery), drawn as one vessel (add that to the simplifications), and one small vessel with a side branch. Any other vessel in the slice stays unlabelled or is left out, with the tag. S1E13, S1E15 and S1E16 use the same slice without vessels: keep them on a switch. Step: S1E12V.",
  "N5": "NEW and not on the schedule's list: the narrow strip seen lengthwise. The trunk slice is one level only, so it cannot show clusters above and a cord below. A flat, own-design back view, no copied figure (G1). It carries no day, because the card gives none. Segmentation follows the book: clusters at the neck and upper chest, one unsegmented cord below. If it slips: S05 and S06 hold on the day-18 slice and the voice carries it. Step: S1E12V (G-Sci, G-Art).",
  "N6": "NEW and not on the schedule's list: a flat body diagram before birth, side view, with four stops: yolk sac (outside the body outline, on the belly side), beside the aorta (which runs in front of the spine), liver, bone marrow (thigh bone). Used in S15, S16, S19, SS5. Neutral ctx colour; a lit stop gets the ring and a label. Stamp in months 'after fertilization'. Tag 'Not to scale'. One outline for all months: do not suggest a size. Step: S1E12V (G-Sci, G-Art).",
  "N7": "Blood and vessel cells are mesoderm: use the mesoderm token, not red (B3). Tell middle from edge by light and outline. Check at 210 px high. Step: S1E12V animatic (G-Art).",
  "N8": "The narrow strip shares the mesoderm colour with its neighbours. Light, outline and label tell it apart. Same rule as S1E11's N7. Step: S1E12V animatic (G-Art).",
  "N9": "The wide side view of the day-19 embryo is close to what V5d will build for S1E13 (sc-E06.03.01, flat disc, day 18). If V5d is done first, use its embryo, amnion and yolk sac, and add only the islands. Step: V5d if ready, else S1E12V.",
  "N10": "The cards give no day for the stem cells beside the aorta. S13, S17, SS4 and SS6 show the place on the day-28 slice, the last day the scene has. Tag it, and do not say or write that they arise on day 28. The aorta forms earlier too: day 28 shows where it is, not when it starts. Day 28 also has an open stage clash, CS12 or CS13 (S1E11's N10): use V5c's answer. Step: V5c, then G-Sci on stills.",
  "N11": "⚑ D-039 (d): the voice states no month for the marrow, but G18 into G19 implies the book's month 7. Re-check both lines if D-039 (d) changes. The stamp on S16 and SS5 says 'from month 7', the book's answer. The newer finding (marrow earlier) stays in the More line of card E06.02.08. Step: G-Sci on stills.",
}

PRONUN = [
  ("mesoderm", "MEZ-oh-derm", "ˈmɛzoʊˌdɜɹm"), ("intermediate", "in-ter-MEE-dee-ut", "ˌɪntɚˈmidiət"), ("yolk sac", "YOHK sak", "ˈjoʊk sæk"),
  ("vasculogenesis", "VAS-kyoo-loh-JEN-eh-sis", "ˌvæskjəloʊˈdʒɛnəsɪs"), ("angiogenesis", "AN-jee-oh-JEN-eh-sis", "ˌændʒioʊˈdʒɛnəsɪs"),
  ("aorta", "ay-OR-tuh", "eɪˈɔɹtə"), ("urine", "YOOR-in", "ˈjʊɹɪn"), ("marrow", "MAIR-oh", "ˈmæɹoʊ"),
]
LEXICON = ["germ layers", "ectoderm", "mesoderm", "endoderm", "paraxial", "intermediate mesoderm", "lateral plate", "somite", "nephrotome", "nephrogenic", "mesonephros", "gonads",
  "urogenital", "excretory", "yolk sac", "blood island", "vasculogenesis", "angiogenesis", "haemangioblast", "angioblast", "endothelium", "vegf", "fgf", "haematopoietic", "stem cells",
  "dorsal aorta", "cardinal", "definitive", "notochord", "neural tube", "cranial", "caudal", "cervical", "thoracic", "carnegie"]
KNOWN = {"general": [], "short": []}

SPEC = 2
CORE = ["E06.02.05", "E06.02.07", "E06.02.08"]
REVIEW = {"general": {"mesoderm": "E00.01.04"}, "short": {}}
PRIMER = {"general": {"parts": [
    {"term": "mesoderm", "line": "G03", "card": "E00.01.04", "token": "meso", "view": "day 18 slice, still"},
    {"term": "intermediate mesoderm", "line": "G04", "card": "E06.02.05", "token": "meso, lit", "view": "day 18 slice, still"},
    {"term": "yolk sac", "line": "G05", "card": "E06.02.07", "token": "ctx + pattern", "view": "day 19 side view, still; then all three in place"}], "hold": 2.0, "target_s": 15}}
IDEAS = {"general": [
    dict(id="S1E12.G.i01", frm="G01", to="G07", objective="Say how the narrow strip is laid out and what it builds.", check_by="E06.02.05", title="The narrow strip", next_q="And where does blood start?"),
    dict(id="S1E12.G.i02", frm="G08", to="G10", objective="Say where the first blood cells form.", check_by="E06.02.08", title="Blood islands", next_q="So what takes over?"),
    dict(id="S1E12.G.i03", frm="G11", to="G14", objective="Tell the two ways to make a vessel apart by what each starts from.", check_by="G21", title="Two ways to build", next_q="So which blood lasts?"),
    dict(id="S1E12.G.i04", frm="G15", to="G19", objective="Put the later blood-making places in order: beside the aorta, liver, bone marrow.", check_by="E06.02.08", title="The lasting cells", next_q="So what is our answer?"),
    dict(id="S1E12.G.i05", frm="G20", to="G23", objective="Say where the lasting blood stem cells begin.", check_by="E06.02.08", title="Blood starts twice"),
]}
RETIRED, SHOTS_RETIRED = [], []
VCHECKS = {
  "G21": {"kind": "mcq", "card": "E06.02.07", "q": "q1", "options": ["Vasculogenesis", "Angiogenesis"], "answer": 1,
          "panel": "A small vessel grows from the side of a larger one. Which is it?", "why": "The new vessel starts from one that is already there, so it is angiogenesis. Vasculogenesis starts from clumps of cells, with no vessel yet."},
  "G22": {"kind": "mcq", "card": "E06.02.08", "q": "q3", "options": ["Bone marrow", "Yolk sac", "Liver"], "answer": 2,
          "panel": "Month five before birth: what makes most of the blood?", "why": "The liver has the main role from about month 2 to month 7. The yolk sac came first, and the bone marrow takes over after the liver."},
}

# Mary's pauses (respell.json). Words never change.
import re
_P = """Your kidneys began in one narrow strip. [pause 200] But your first blood formed outside your body. [pause 400] Is that
Mesoderm: [pause 300] the
Intermediate mesoderm: [pause 300] the
The yolk sac: [pause 300] a sac
Low down, the strip is one long cord. [pause 400] Higher up, from neck to upper chest, [pause 200] it
This strip builds the sex glands, [pause 300] and
Now, blood islands: [pause 400] clumps
Cells in the middle become blood. [pause 500] Cells at the edge
So blood does start outside your body. [pause 400] But these first cells do not last. [pause 500] Something
To find it, follow the vessels. [pause 400] Soon, islands form inside the embryo too. [pause 300] Their
Building a vessel from scratch [pause 300] is
like side streets off a main road. [pause 300] That is angiogenesis. [pause 500] So
Now look beside the aorta. [pause 500] Here
These cells keep making new blood. [pause 600] They
Remember our strip? [pause 500] This spot is named after the aorta [pause 200] and two things the strip builds: [pause 300] sex
From here, stem cells settle in the liver. [pause 500] It
Then stem cells settle in the bone marrow. [pause 400] It takes over, [pause 200] and
Does your blood come from outside? [pause 500] No. [pause 400] Blood starts twice. [pause 400] First, short-lived cells outside. [pause 400] Then the lasting cells, inside, [pause 200] beside
Quick check. [pause 300] A small vessel grows from a larger one. [pause 500] Vasculogenesis [pause 300] or
Month five, before birth. [pause 400] What makes most of the blood: [pause 400] bone marrow, [pause 300] yolk sac, [pause 300] or
Next: [pause 300] how
Your first blood cells were made outside your body. [pause 500] Is
Week three. [pause 400] Cells gather in clumps around the yolk sac, [pause 300] a
Cells in the middle of each clump become blood. [pause 500] But
The lasting cells begin inside, [pause 200] beside the main artery, the aorta. [pause 400] These
Stem cells settle in the liver first, [pause 200] and make blood there. [pause 500] Later
So, no. [pause 400] Blood starts twice. [pause 400] Once outside, for a short time. [pause 400] Then inside, [pause 200] to""".splitlines()
RESPELL = {re.sub(r"\[pause \d+\] ", "", x): x for x in _P}

# ---- text for the docs only (table read, storyboard, script tail, brief) ----
READ_NOTES = [
  "- **G01** three beats: strip, outside, question. Stress \"outside\". If Mary runs over 10 s, cut the second pause first.",
  "- **G03–G05** are names and looks. Same tone, a clear stop after each name.",
  "- **G10** \"Something else must take over\" keeps the story open. Do not let it fall like an ending.",
  "- **G12, G14** slow down on the two long words. They sound alike: stress the first syllable, VAS and AN.",
  "- **G17** stress \"our strip\". This is where the two stories meet.",
  "- **G20** a full stop after \"No\". \"Blood starts twice\" is the line to remember.",
  "- **G21, G22:** a short lift on each choice.",
]
GLOSSES = [
  ("\"the embryo's middle layer\" for mesoderm", "G03", "Review term, card E00.01.04 (Part 0). E06.02.05 also says \"middle-layer tissue\""),
  ("\"a sac below the embryo\"", "G05, R02", "General text of cards E06.02.07 and E06.02.08, without their word \"small\" (G-Sci)"),
  ("\"outside your body\"", "G01, G10, R01", "The yolk sac wall lies outside the embryo proper: E06.02.08, why of q1. \"Your\" means you as an embryo"),
  ("\"do not last\", \"short-lived\"", "G10, G20, R03", "E06.02.08 f2"),
  ("\"the lasting cells\", \"to last\"", "G15, G20, R04, R06", "Card's own gloss of definitive blood stem cells (f3)"),
  ("\"an early kidney\" for mesonephros", "G17", "Plain words for the M in AGM (E06.02.08 f3). The kidney tissue is from the strip: E06.02.05 f1, f4"),
  ("\"the sex glands\" for gonads", "G07, G17", "Card's own gloss, E06.02.05"),
  ("\"one long cord\"", "G06", "E06.02.05 f3, the book's answer. Larsen's segmental buds stay a dossier note"),
  ("\"side streets off a main road\"", "G14", "Analogy for sprouting, f2"),
  ("\"from scratch\"", "G12", "E06.02.07, General text"),
  ("\"takes over\"", "G10, G19, G22a, R05", "E06.02.08 f7"),
  ("\"clumps\" for blood islands", "G08, R02, R03", "The card says clusters. Changed so it is not mixed up with the strip's clusters in G06"),
  ("\"blood starts twice\"", "G20, R06", "Sums up f1 to f3: a short-lived start, then the lasting stem cells"),
]
SHOT_RULES = [
  "- **3D shots** carry the day, stage and size stamp, the scale bar and the axes (B2, H4). Stamps: day 18 · CS08 · ≈ 1.25 mm; day 19 · CS08 · ≈ 1.5 mm; day 20 · CS09 · ≈ 2 mm; day 21 · CS09 · ≈ 2.5 mm; day 28 · CS12 or CS13, see N10 · ≈ 5 mm.",
  "- **Diagrams** (S05, S06, S15, S16, S19, SS5) carry a tag and the head and tail ends. S05 and S06 have no day. The body diagram has months after fertilization.",
  "- **Slices are seen from the tail side** (az 180), as in the app and S1E11.",
  "- **Mesoderm has one colour**, for the strip, the islands, the blood and the vessels. Light, outline and label tell them apart. No red blood (B3).",
  "- **No arrow or path** shows stem cells travelling. The stops light up in turn.",
  "- **No kidney or sex gland is drawn.** The voice names them.",
  "- **Every General shot ends still.** Frame rules (captions, safe areas, label distance) are as in S1E01. Reduced motion: moves become cuts.",
]
NEW_WORK = [
  "The schedule lists only blood islands and first vessels. The script needs two flat diagrams as well.",
  "",
  "| New piece | Need | Shots | If it slips |",
  "|---|---|---|---|",
  "| Yolk sac with blood islands, wide and close | N3, N9 | S01, S04, S07, S08, S09, S17, SS1, SS2, SS3, SS6 | None: the story needs it |",
  "| First vessels and the aorta in the trunk slice, one sprouting vessel | N4 | S10–S14, S17, S18, SS4, SS6, SS7 | None: the story needs it |",
  "| The narrow strip lengthwise, flat | N5 | S05, S06 | Hold the day-18 slice |",
  "| Body diagram with four stops, flat | N6 | S15, S16, S19, SS5 | Nani tells it to camera; Check 2 on a plain plate |",
]
LEFT_OUT = [
  "- The names nephrotomes and nephrogenic cord. The strip's layout is said in plain words; the names would break the limit of 3 new terms a minute. Card E06.02.05 teaches them.",
  "- The lining of the bladder, which is endoderm (E06.02.05 f6).",
  "- The signals (FGF2, VEGF, PDGF, TGF-β, SHH, NOTCH) and the names haemangioblast, angioblast and endothelium.",
  "- That the middle cells of an island form blood stem cells (E06.02.07 f5). The voice says only that they become blood, so it does not clash with R05o.",
  "- A stated month for the bone marrow. ⚑ D-039 (d): G18 into G19 implies the book's month 7. That and the newer, earlier finding are both on card E06.02.08.",
  "- The human study's order of places (E06.02.08 f9, ✚).",
  "- The other first vessels, the cardinal veins.",
]
CARD_RISK_MD = """
## Lines that depend on the two newest cards

Re-check these if the wording of E06.02.07 or E06.02.08 changes before they are committed.

| Draft fact | Lines | What would break them |
|---|---|---|
| E06.02.07 f1, f3 (islands: where and when) | G05, G08, G11, G12, R02 | "week three", "soon", "clumps" |
| E06.02.07 f5–f7 (middle and edge cells) | G08–G11, R03 | "become blood" is softer than f5 on purpose |
| E06.02.07 f8 (the aorta is a first vessel) | G13, R04 | "one of these first vessels" |
| E06.02.07 f2 and check q1 | G14, G21, G21a | "sprout", the Check |
| E06.02.08 f1, f2 (first blood, short-lived) | G01, G08, G10, G20, R01–R03, R06 | The whole false lead |
| E06.02.08 f3 (stem cells beside the aorta) | G01, G10, G15–G17, G20, R01, R04, R06 | The answer. ✔✔ with R05o |
| E06.02.08 f4, f5 and check q3 | G18, G22, G22a, R05 | "month two to seven", the Check |
| E06.02.08 f6 (⚑ D-039 d), f7 | G19, G22a, R05 | No month is stated for the marrow, but G18 into G19 implies month 7. Re-check both if the pick changes |
"""
BRIEF = """
# S1E12 Intermediate mesoderm — episode brief

*(Purpose: what S1E12 is for, who it is for and how it is built. Created: 23 Dec 2026 · Bio · Episode · S1E12 script (S1E12P). Script: `script.md` · timings and voice: `table-read.md` · shots: `storyboard.md` · data: `content/E/episodes/S1E12/`.)*

**Id** S1E12 · **Title** Intermediate mesoderm · **Season 1** Part 12 · **Cards** ★ E06.02.05 (Reviewed) · ★ E06.02.07 · ★ E06.02.08 (on main since 28 Dec 2026, CK1) · **Host** Nani · **Voice** Mary (D-138) · **Language** English · **Cuts** General + Short. No Lesson is planned

## The question
"Your kidneys began in one narrow strip. But your first blood formed outside your body. Is that where your blood comes from?"

**Answer at the close:** no. Only the first, short-lived cells formed outside. The lasting cells begin inside, beside the aorta.

It corrects the mistake card E06.02.08 lists: "blood stem cells come from the yolk sac".

## Where it starts
S1E11 ends: "Next: back to the narrow strip, where the kidneys begin." The first line picks up the strip and the kidneys, then turns to the blood.

## Two story formats
| | **A · Mystery with a false lead (pick)** | **B · Three jobs of the middle layer** |
|---|---|---|
| Spine | Blood starts outside the body. That looks like the answer, but those cells do not last. The real start is beside the aorta, in a spot named partly after the organs our strip builds | A tour: the strip builds kidneys, the islands build vessels, then the stops where blood is made |
| For | One question ties three cards together, and the wrong guess is the card's own misconception. The strip comes back in G17 | Simple. Gives the narrow strip more time |
| Against | The strip leads for only about 20 seconds. It needs new pictures | A list of three topics with no link between them |

**Pick: A.** The title stays "Intermediate mesoderm", because ids and titles are set, but the story is mostly about blood.

## Audience profiles
| | **General** | **Short** |
|---|---|---|
| Frame | 16:9 | 9:16 |
| Length | target 100–190 s | target 44–60 s |
| Viewer | no biology needed; S1E11 helps but is not required | anyone; one idea |
| Depth | core of the three cards | one idea: blood starts twice |
| New terms | intermediate mesoderm · yolk sac · blood islands · vasculogenesis · angiogenesis · blood stem cells (mesoderm is review, Part 0 E00.01.04) | yolk sac · blood stem cells |
| Primer | mesoderm, intermediate mesoderm, yolk sac | none |
| Pace | Study pace, 5 ideas | Watch, never pauses |
| Checks | 2 in the video | none; the end card leads to the app |
| Captions | 85–95 %, toggle | burned in, 76–80 % |

## Objectives
| Idea | Objective | Checked by |
|---|---|---|
""" + "\n".join(f"| {d['id'][-3:]} {d['title']} | {d['objective'].rstrip('.')} | {d['check_by'] if d['check_by'][0]=='G' else 'card '+d['check_by']} |" for d in IDEAS["general"]) + """

## Fact rules met
- Every fact line cites the three cards and nothing else.
- **Layout of the strip:** the book's answer, clusters above and one cord below. Larsen's segmental buds stay a dossier note.
- **Blood stem cells follow R05o,** as card E06.02.08 marks them: they arise around the aorta. The voice never says that islands make stem cells.
- **⚑ D-039 (d), marrow timing:** no month is stated for the marrow. G18 into G19 implies the book's month 7, and the stamp gives it.
- The spot beside the aorta is named partly after organs from the narrow strip. The voice does not say the stem cells come from the strip.
- The teaser leads into S1E13's opening and names no other episode.
"""
