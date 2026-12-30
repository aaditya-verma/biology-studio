# S1E11 Mesoderm strips — the one source of the scripts and shot list (S1E11P, Bio · Episode · S1E11 script, 22 Dec 2026).
# EDIT: lines live here; build.py (episode argument: step EPT) renders the JSON + docs. Same shape as s1e03_data.py, spec 2.
# Facts: only E06.02.01, E06.02.02, E06.02.04, E06.02.06. Plain-word glosses are listed in studio-docs/episodes/S1E11/table-read.md.
# LESSON_SLOTS (S1E11M) is read by no tool: it says where MBBS lines go. Never renumber lines, shots, ideas or slots (A2).

EPISODE, TITLE = "S1E11", "Mesoderm strips"
WPM = 143  # planning rate, as S1E01 and S1E03; the table read adds an estimate in Mary's voice (D-138)

PROFILES = {
  "general": {"name": "General Lesson cut", "frame": "16:9 (1920×1080 master, 1280×720 ship)", "level": "General", "depth": "Tier A core of four cards",
              "type": "Mystery, two clues", "length_target": [100, 190], "language": "English", "host": "Nani (H-a)"},
  "short": {"name": "9:16 Short", "frame": "9:16 (1080×1920 master, 720×1280 ship)", "level": "General / pre-med", "depth": "one idea",
            "type": "Short (6 × 8 s)", "length_target": [44, 60], "language": "English", "host": "Nani (H-a)"},
}

A = lambda *n: [f"E06.02.01#f{i}" for i in n]   # three strips
S = lambda *n: [f"E06.02.02#f{i}" for i in n]   # somites
D = lambda *n: [f"E06.02.04#f{i}" for i in n]   # how a somite splits
P = lambda *n: [f"E06.02.06#f{i}" for i in n]   # lateral plate

GENERAL = [
  dict(id="G01", seg="Open", shot="S01", text="Your arm bones began in one part of the embryo. Most of the muscle began in another. Where did each start?", facts=A(7)+D(7), hold=1.0, kind="question"),
  # Meet the parts — names and looks only
  dict(id="G02", seg="Open", shot="S02", text="To answer that, meet three strips of mesoderm, the embryo's middle layer.", facts=A(1, 2, 3)+["E00.01.04#f3"], hold=0.3, kind="primer"),
  dict(id="G03", seg="Open", shot="S02", text="Paraxial mesoderm: the thick strip, beside the midline.", facts=A(1), new=["paraxial mesoderm"], hold=0.3, kind="primer"),
  dict(id="G04", seg="Open", shot="S03", text="Intermediate mesoderm: the narrow strip, next out.", facts=A(3), new=["intermediate mesoderm"], hold=0.3, kind="primer"),
  dict(id="G05", seg="Open", shot="S04", text="Lateral plate mesoderm: the thin strip, further out.", facts=A(2), new=["lateral plate mesoderm"], hold=2.0, kind="primer"),
  # 1 — three strips; one is ruled out
  dict(id="G06", seg="1 Three strips", shot="S05", text="This is a slice across the trunk, at day eighteen. From the midline out: thick paraxial, narrow intermediate, thin lateral plate.", facts=A(1, 2, 3), hold=1.0),
  dict(id="G07", seg="1 Three strips", shot="S06", text="The narrow strip builds the kidneys and the sex glands. So for our arm, look at the other two.", facts=A(5, 7)+D(7), hold=2.0),
  # 2 — the thin strip: bone
  dict(id="G08", seg="2 The thin strip", shot="S07", text="Start with the thin strip. Small gaps open inside it and join up, until one sheet becomes two.", facts=P(1), hold=1.5),
  dict(id="G09", seg="2 The thin strip", shot="S08", text="The inner sheet helps build the gut wall. The space between the two is the future body cavity.", facts=P(7, 4), hold=1.5),
  dict(id="G10", seg="2 The thin strip", shot="S09", text="And the outer sheet? It builds your breastbone, and your limb bones.", facts=P(6), hold=1.0),
  dict(id="G11", seg="2 The thin strip", shot="S10", text="That is clue one: arm bones, from the thin strip. Most of the muscle came from somewhere else.", facts=A(7)+D(7), hold=2.0),
  # 3 — the thick strip: muscle
  dict(id="G12", seg="3 The thick strip", shot="S11", text="For the muscle, go to the thick strip. From the back of the head down, it breaks into paired blocks: somites.", facts=S(2)+A(4), new=["somites"], hold=1.0),
  dict(id="G13", seg="3 The thick strip", shot="S11", text="The first pair appears at about day twenty. Then about three pairs a day, from head to tail.", facts=S(3, 4), hold=1.0),
  dict(id="G14", seg="3 The thick strip", shot="S12", text="Count them like tally marks, and you can date an embryo. But only in weeks three and four.", facts=S(5, 6), hold=1.5, kind="analogy"),
  dict(id="G15", seg="3 The thick strip", shot="S13", text="From early in week four, cells in each block's lower inner wall let go. They gather around the future spinal cord, and build the backbone and ribs. Bone, but not arm bone.", facts=D(2, 3)+A(7), hold=1.0),
  dict(id="G16", seg="3 The thick strip", shot="S14", text="The rest of the block makes back muscle and the deep skin over it. And some cells travel into the limbs, and make most of the muscle there. That is clue two.", facts=D(5, 6, 7), hold=2.0),
  # Close — payoff, 2 Checks, teaser
  dict(id="G17", seg="Close", shot="S15", text="Back to your arm. Its bones came from the thin strip. Most of its muscle came from the thick one, through the somites. Two strips, one arm.", facts=A(7)+D(7), hold=2.0),
  dict(id="G18", seg="Close", shot="S16", text="Quick check. Which came from the thin strip: the ribs, the breastbone, or the back muscles?", facts=[], hold=4.0, kind="check", check="own options (card E06.02.06 q3; ribs and back muscles are somite work); chips 'Ribs' / 'Breastbone' / 'Back muscles'"),
  dict(id="G18a", seg="Close", shot="S16", text="The breastbone. The other two come from somites.", facts=P(6)+D(3, 6), hold=2.0, kind="reveal"),
  dict(id="G19", seg="Close", shot="S17", text="Take the somite cells out of your arm. What do you lose: bones, most of the muscle, or both?", facts=[], hold=4.0, kind="check", check="own options (refutes m2 of E06.02.04, 'limbs come from somites'); chips 'The bones' / 'Most muscle' / 'Both'"),
  dict(id="G19a", seg="Close", shot="S17", text="Most of the muscle. Not the bones.", facts=D(7)+A(7), hold=2.0, kind="reveal"),
  dict(id="G20", seg="Close", shot="S18", text="Next: back to the narrow strip, where the kidneys begin.", facts=A(5), hold=1.0, kind="teaser"),
]

SHORT = [
  dict(id="R01", seg="Ch1 hook", shot="SS1", text="Your arm bones began in one part of the embryo. Most of the muscle began in another. Where?", facts=A(7)+D(7), hold=0.8),
  dict(id="R02", seg="Ch2", shot="SS2", title="THREE STRIPS", text="Week three. Each side of the trunk has three strips of tissue: thick, narrow, thin.", facts=A(1, 2, 3), hold=1.0),
  dict(id="R03", seg="Ch3", shot="SS3", title="ONE SPLITS", text="The thin strip splits into two sheets. The outer one goes on to build your limb bones.", facts=P(1, 6), hold=1.5),
  dict(id="R04", seg="Ch4", shot="SS4", title="ONE MAKES BLOCKS", text="The thick strip breaks into paired blocks, about three pairs a day. These are somites.", facts=A(4)+S(4), new=["somites"], hold=1.5),
  dict(id="R05", seg="Ch5", shot="SS5", title="SOME CELLS TRAVEL", text="Later, some of their cells travel into the limbs, and make most of the muscle there.", facts=D(7), hold=1.5),
  dict(id="R06", seg="Ch6 payoff", shot="SS6", title="TWO STRIPS, ONE ARM", text="Bones from the thin strip, most of the muscle from the thick one. Two strips, one arm.", facts=A(7)+D(7), hold=1.5),
  dict(id="R07", seg="End card", shot="SS7", text="Full episode in the app.", facts=[], hold=1.0, kind="endcard"),
]
SCRIPTS = {"general": GENERAL, "short": SHORT}

TR = "sc-E07.01.01"
NS = "sc-E06.01.02"
ARM = "new: sc-S1E11-arm (our own arm diagram)"
def shot(id, kind, scene, day, view, what, labels, tag, needs=(), cover="V5a", **k):
    return dict(id=id, kind=kind, scene=scene, day=day, view=view, what=what, labels=list(labels), tag=tag, needs=list(needs), cover=cover, **k)
CUT = "cut face, from the tail side (az 180, el 8)"
SHOTS = [
  shot("S01", "diagram+host", ARM, "adult", "flat arm diagram, slow push-in; hard cut to Nani on her own plate at 'Where'", "The puzzle: one arm, its bone and its muscle outlined apart. Then Nani asks to camera", [], "Simplified", ["N1", "N5"], "neither", key="Nani: warm key, no layer colours on her plate"),
  shot("S02", "3D", TR, "18", CUT + ", still", "G02: the whole slice. G03: the thick strip lit on both sides, rest dimmed", ["Paraxial mesoderm"], "Simplified", ["N2", "N7"]),
  shot("S03", "3D", TR, "18", "same camera as S02, still", "The narrow strip lit, rest dimmed", ["Intermediate mesoderm"], "Simplified", ["N2", "N7"]),
  shot("S04", "3D", TR, "18", "same camera as S02, still", "The thin strip lit, rest dimmed; then all three in place for the 2 s hold", ["Lateral plate mesoderm"], "Simplified", ["N2", "N7", "N8"]),
  shot("S05", "3D", TR, "18", "from above (az 155, el 45), eases down to the cut face", "The slab from above, then its cut face; the three strips read outward from the midline, each label on its word", ["Paraxial mesoderm", "Intermediate mesoderm", "Lateral plate mesoderm"], "Simplified", ["N2", "N7", "N8"]),
  shot("S06", "3D", TR, "18", "cut face, close on one side, still", "The narrow strip lit, then dimmed: the two strips left stay lit. No kidney is drawn", [], "Simplified", ["N2", "N7"]),
  shot("S07", "3D", TR, "18→20", "cut face, close on the thin strip, still", "Gaps appear (day 19), join, and one sheet becomes two (day 20). Ends on day 20", [], "Time compressed", ["N2"]),
  shot("S08", "3D", TR, "20", "same camera as S07, still", "The inner sheet lit, then the space between the two sheets", ["Future body cavity"], "Simplified", ["N2", "N7"]),
  shot("S09", "3D", TR, "20", "same camera as S07, still", "The outer sheet lit, rest dimmed", [], "Simplified", ["N2", "N7"]),
  shot("S10", "diagram", ARM, "adult", "as S01, still", "Clue one: the arm bone fills in; the muscle stays an empty outline", [], "Simplified", ["N5"], "neither"),
  shot("S11", "3D", NS, "20→24", "the back, head end up (az 180, el 60), slow drift to the tail", "Somites appear in pairs, head to tail, in step with the day stamp. Full stop at 15 pairs before G13's hold. The seam of the closing tube is not named", ["Somites"], "Time compressed", ["N3"], "V5c"),
  shot("S12", "3D", NS, "24", "same camera as S11, still", "One fixed count inside 13–17 (15 pairs), held. Small tick marks light up along the pairs; no total is written", [], "Simplified", ["N3"], "V5c"),
  shot("S13", "3D", NS, "24→30", "cut across one somite pair, from the tail side (az 180, el 8), still", "Opens still on a closed block (day 24). Its lower inner wall loosens and the cells gather around the tube and the notochord. Ends still", ["Future spinal cord"], "Time compressed", ["N3", "N4", "N10"], "V5c, part"),
  shot("S14", "3D", NS, "30, plus adult arm", "same camera as S13, still", "What is left of the somite lit; then its outer lower edge ringed. On 'limbs' the arm diagram comes in beside the slice and its muscle fills in on 'muscle'. No arrow, path or limb bud. The bone stays filled from S10, dimmed; only the muscle fills now. The day-30 stamp and scale bar sit on the slice only; the arm is marked 'Adult'. Both pictures hold", [], "Simplified", ["N3", "N4", "N5", "N6"], "V5c, part + new"),
  shot("S15", "3D+diagram", TR + " + arm diagram", "20, then adult", "cut face, wide, still; hard cut to the arm as S01", "Payoff: the outer sheet lit, then the thick strip, each on its word; then the arm with bone and muscle both filled in", [], "Simplified", ["N2", "N5", "N7"], "V5a + new"),
  shot("S16", "check", TR, "20", "cut face, wide, still", "Check 1: the slice evenly lit, labels off; on the reveal the outer sheet is lit", [], "Simplified", ["N2"]),
  shot("S17", "check", NS, "24", "the back, as S12, still", "Check 2: the same 15 pairs, labels off; the picture holds on the reveal", [], "Simplified", ["N3"], "V5c"),
  shot("S18", "host", "host", None, "to camera", "Teaser: Nani, light. No props, no diagram", [], None, ["N1"], "host kit", key="warm key"),
  shot("SS1", "diagram+host", ARM, "adult", "frame 1: the arm fills the frame; Nani cut-in at ~2 s on her own plate; back to the arm", "Hook: bone and muscle outlined apart, first caption on screen at 0 s, so it works muted", [], "Simplified", ["N1", "N5"], "neither"),
  shot("SS2", "3D", TR, "18", "from above → cut face (2 cuts)", "The slab from above, then the three strips lit one by one", [], "Simplified", ["N2", "N7"]),
  shot("SS3", "3D", TR, "18→20", "cut face, close on the thin strip (2 cuts), 1.5 s hold", "One sheet becomes two; the outer one lit", [], "Time compressed", ["N2"]),
  shot("SS4", "3D", NS, "20→24", "the back, head end up (2 cuts), 1.5 s hold", "Somites appear in pairs, head to tail", ["Somites"], "Time compressed", ["N3"], "V5c"),
  shot("SS5", "3D", NS, "30", "cut across one somite pair: wide → close (2 cuts)", "The outer lower edge of the somite ringed. The journey is said, not drawn", [], "Simplified", ["N3", "N4", "N6"], "V5c, part"),
  shot("SS6", "3D+diagram", TR + " + arm diagram", "20, then adult", "cut face → arm (2 cuts), 1.5 s hold on the arm", "The outer sheet and the thick strip lit; then the arm, bone and muscle filled in", [], "Simplified", ["N2", "N5", "N7"], "V5a + new"),
  shot("SS7", "endcard", "end card", "20", "—", "'Full episode in the app' + chip 'Mesoderm strips · Part 11'; backdrop = the day-20 slice with its stamp and scale bar", [], "Simplified", (), "V5a"),
]

NEEDS = {
  "N1": "Host takes: Nani asks G01's question, the Short's cut-in, and the teaser (S18), in both cameras. Same rig as S1E01. Step: S1E11V.",
  "N2": "First Blender build of the trunk-section loft: read the outlines of sc-E07.01.01 by day, mirror them, sweep the 0.1 mm slab, and ease between day keys. Keep it a shared module, because S1E12, S1E13, S1E15 and S1E16 reuse it. Match the app's stills for days 18, 19, 20. Step: S1E11V.",
  "N3": "Built (V5c, 25 Dec 2026): sc-E06.01.02, the back view with somite pairs by day (day 20: 1–4 · 22: 7–10 · 24: 13–17). The pairs drawn must sit inside the stamp's range on every frame. Its camera angles here are guesses until it is built. Step: V5c, then S1E11V.",
  "N4": "Ask V5c for a cut across ONE fixed somite, at arm level (about pair 9 or 10): a closed block at day 24, split by day 30, with the change in between. Never show it splitting at day 22, when only somite 1 is starting to. The level and timing are G-Sci's inference from the arm-bud level and three pairs a day, not a card fact: G-Sci checks them again on the scene. If V5c only has day 30, S13 becomes two stills with a hard cut. Step: V5c.",
  "N5": "NOT COVERED by V5a or V5c: the adult arm. A flat, own-design diagram (one upper-arm bone, one muscle, skin outline), drawn once and used in S01, S10, S14, S15, SS1, SS6. No copied figure (G1). If it slips: S01 and SS1 open on Nani alone, and S10, S14, S15 and SS6 stay on the slice. Step: S1E11V (G-Art, G-Sci).",
  "N6": "NOT COVERED by V5a or V5c: cells moving from a somite into a limb. Neither scene has a limb. The voice says it, the picture holds on the ringed edge, with the adult arm beside it in S14. Do not improvise a route. Step: S1E11V (G-Sci on stills).",
  "N7": "The three strips share the one mesoderm colour (B3). Tell them apart by light, outline and label, never by a new hue. Check at 210 px high. Step: S1E11V animatic (G-Art).",
  "N8": "S05 shows full names (Paraxial mesoderm …) while the voice says 'thick paraxial, narrow intermediate, thin lateral plate'. Set each label's spoken word in the overlay data so MM3 and MM7 land on it. In the S04 hold the first two labels are carried from S02 and S03. Step: S1E11V.",
  "N10": "Closed (s1-consistency C03, 24 Dec 2026): day 28 = CS12, ≈ 5 mm, as both scenes stamp it.",
  "N9": "NOT COVERED by V5a or V5c, Lesson only: the somite as a ball that becomes a hollow ring (E06.02.04 f1), and the loose somitomeres of the head (E06.02.02 f1–f2). Ask V5c whether they are cheap to add; if not, the Lesson says them over a held picture. Step: V5c or S1E11M.",
}

LESSON_SLOTS = [
  # id, after line, shot whose end state is held, what goes in, facts
  ("M1", "G05", "S04, end", "Add nothing inside the primer. The Lesson writes its own primer lines on the same three pictures", A(1, 2, 3)),
  ("M2", "G06", "S05, end", "Paraxial mesoderm thickens by about day 17; the lateral plate stays thin; intermediate mesoderm links them", A(1, 2, 3)),
  ("M3", "G07", "S06, end", "Urogenital system: the kidney's excretory units and the gonads", A(5)),
  ("M4", "G08", "S07, end", "Names: parietal (somatic) and visceral (splanchnic) layers; which one runs on over the amnion and which over the yolk sac", P(1, 2, 3)),
  ("M5", "G09", "S08, end", "The visceral layer builds the gut wall together with the endoderm. Intraembryonic cavity, at first open to the extraembryonic cavity; both layers give peritoneum, pleura and pericardium", P(4, 7, 8)),
  ("M6", "G10", "S09, end", "Dermis of the limbs and body wall, limb connective tissue; with the ectoderm, the lateral body-wall folds", P(5, 6)),
  ("M7", "G13", "S11, end (day 24)", "Somitomeres first; in the head they stay unsegmented and give head mesenchyme (N9)", S(1, 2)),
  ("M8", "G14", "S12, end", "The count, after ⚑ D-039 (a): book answer 42–44 pairs by the end of week 5, with its regions, then one pointer to the lower human counts on the card. Month 2 uses crown–rump length. The picture never shows the total: V5c stops at 34–35 pairs", S(6, 7, 8, 9, 11)),
  ("M9", "G14 (before G15)", "S13, opening frame (closed block)", "Ball, then epithelial ring around a small cavity (N9)", D(1)),
  ("M10", "G15", "S13, end", "The name sclerotome; the notochord as well as the tube", D(2, 3)),
  ("M11", "G16", "S14, end", "Dermomyotome = muscle precursors + dermatome; the named body-wall muscles; each somite keeps its own nerve", D(4, 5, 6, 7, 8)),
  ("M12", "G19a", "S17, end", "One exam Check of its own", D(4) + P(7)),
]

PRONUN = [
  ("mesoderm", "MEZ-oh-derm", "ˈmɛzoʊˌdɜɹm"), ("paraxial", "pa-RAK-see-ul", "pæˈɹæksiəl"), ("intermediate", "in-ter-MEE-dee-ut", "ˌɪntɚˈmidiət"),
  ("lateral", "LAT-er-ul", "ˈlætəɹəl"), ("endoderm", "EN-doh-derm", "ˈɛndoʊˌdɜɹm"), ("somites", "SOH-myts", "ˈsoʊmaɪts"),
]
LEXICON = ["germ layers", "ectoderm", "mesoderm", "endoderm", "paraxial", "intermediate mesoderm", "lateral plate", "somite", "somitomere", "sclerotome", "dermatome",
  "dermomyotome", "parietal", "visceral", "somatic", "splanchnic", "coelom", "intraembryonic", "notochord", "neural tube", "gonads", "sternum", "dermis", "vertebrae",
  "occipital", "caudal", "cranial", "midline", "carnegie", "urogenital"]
KNOWN = {"general": ["midline"], "short": []}

SPEC = 2
CORE = ["E06.02.01", "E06.02.02", "E06.02.04", "E06.02.06"]
REVIEW = {"general": {"mesoderm": "E00.01.04"}, "short": {}}
PRIMER = {"general": {"parts": [
    {"term": "paraxial mesoderm", "line": "G03", "card": "E06.02.01", "token": "meso, lit", "view": "day 18 slice, still"},
    {"term": "intermediate mesoderm", "line": "G04", "card": "E06.02.01", "token": "meso, lit", "view": "day 18 slice, still"},
    {"term": "lateral plate mesoderm", "line": "G05", "card": "E06.02.01", "token": "meso, lit", "view": "day 18 slice, still; then all three in place"}], "hold": 2.0, "target_s": 15}}
IDEAS = {"general": [
    dict(id="S1E11.G.i01", frm="G01", to="G07", objective="Put the three mesoderm strips in order, from the midline out.", check_by="E06.02.01", title="Three strips", next_q="Which strip made the bone?"),
    dict(id="S1E11.G.i02", frm="G08", to="G11", objective="Name what the outer sheet of the thin strip builds.", check_by="G18", title="Clue one: bone", next_q="So where is the muscle?"),
    dict(id="S1E11.G.i03", frm="G12", to="G16", objective="Say what somite cells build in the limbs.", check_by="E06.02.04", title="Clue two: muscle", next_q="So what is our answer?"),
    dict(id="S1E11.G.i04", frm="G17", to="G20", objective="Match arm bone and arm muscle to the strip each came from.", check_by="G19", title="Two strips, one arm"),
]}
RETIRED, SHOTS_RETIRED = [], []
PANEL_Q = {"general": "Where did your arm bones and most of your arm muscle begin?", "short": "Where did your arm bones and most of your arm muscle begin?"}   # EDIT: the pause panel's question; the spoken one ("Where did each start?") names nothing (app text only, play_pack.py; S1E11L)
VCHECKS = {
  "G18": {"kind": "mcq", "card": "E06.02.06", "q": "q3", "options": ["Ribs", "Breastbone", "Back muscles"], "answer": 1,
          "panel": "Which one came from the thin strip?", "why": "The outer sheet of the thin strip builds the breastbone. Ribs and back muscles come from somites."},
  "G19": {"kind": "mcq", "card": "E06.02.04", "q": "q2", "options": ["The bones", "Most muscle", "Both"], "answer": 1,
          "panel": "Take out the somite cells: what does your arm lose?", "why": "Somite cells travel into the limb and form most of its muscle. The limb bones come from the outer sheet of the thin strip, the lateral plate."},
}

# ---- text for the docs only (table read, storyboard) ----
READ_NOTES = [
  "- **G01** stress \"one part\" and \"another\". If Mary runs over 10 s, cut the pause before \"Where\" first.",
  "- **G03–G05** are names and looks. Same tone, a clear stop after each name.",
  "- **G06** three strips, three beats, in step with the picture.",
  "- **G11** \"came from somewhere else\" keeps the story open. Do not let it fall like an ending.",
  "- **G14** \"But only in weeks three and four\" is the limit of the tally-mark picture. Say it plainly, not as an aside.",
  "- **G16** slow down on \"most of the muscle\"; \"That is clue two\" matches the tone of clue one.",
  "- **G17** \"Two strips, one arm\" is the line to remember. Pause before it.",
  "- **G18, G19:** a short lift on each choice.",
]
GLOSSES = [
  ("\"the embryo's middle layer\" for mesoderm", "G02", "General text of card E06.02.01; S1E01 taught it"),
  ("\"arm\" for limb", "G01, G07, G11, G17, G19, R01, R06", "The facts say limb; an arm is one"),
  ("\"most of the muscle\"", "all", "\"Most\" is in f7 and is never dropped"),
  ("\"take the somite cells out\"", "G19", "A thought question on f7, not a claim about a real condition"),
  ("\"next out\"", "G04", "f3: it lies between the other two"),
  ("\"from the back of the head down\"", "G12", "Plain words for the occipital region (E06.02.02 f2, f3)"),
  ("\"tally marks\"", "G14", "Analogy for f5; its limit, weeks three and four, is in the same line"),
  ("\"lower inner wall\"", "G15", "Card's own General words for ventral and medial"),
  ("\"future spinal cord\"", "G15", "Card's own gloss of the neural tube"),
  ("\"deep skin\"", "G16", "Card's own gloss of dermis"),
  ("\"week three\", \"day eighteen\"", "G06, R02", "f1 says by about day 17; the scene starts at day 18 (row A1)"),
]
SHOT_RULES = [
  "- **3D shots** carry the day, stage and size stamp, the scale bar and the axes (B2, H4). Stamps: day 18 · CS08 · ≈ 1.25 mm; day 19 · CS08 · ≈ 1.5 mm; day 20 · CS09 · ≈ 2 mm; day 22 · CS10 · ≈ 3 mm; day 24 · CS11 · ≈ 3–4.5 mm; day 26 · CS12 · ≈ 3.5–5 mm; day 28 · see N10; day 30 · CS13 · ≈ 4–6 mm.",
  "- **Slices are seen from the tail side**, as in the app's trunk scene (az 180). S1E03 used the head side. Never match-cut between the two.",
  "- **Slices from S13 on** are a different level and scene from S02–S09. Always hard-cut between them.",
  "- **Three strips, one colour.** Light, outline and label tell them apart (B3).",
  "- **Every General shot ends still.** No move, morph or fade in the last hold: that is what lets Lesson lines slot in. S13 also opens still.",
  "- **Somite pairs on screen** always match the day stamp's range (rows B2–B7). No shot shows or writes a total.",
  "- **No kidney, gut, limb bud or breastbone is drawn.** The voice names them.",
  "- **Frame rules** (captions, safe areas, label distance) are as in S1E01. Reduced motion: moves become cuts.",
]
SLOT_RULES = [
  "- The Lesson keeps the General's shots, their order and their end pictures. Its own lines (`L…`) go in at the slots, over the held last frame.",
  "- The General is never edited for this. Its lines, ids and timings stay as published; the Lesson is a longer cut of the same scenes.",
  "- One General idea can become two Lesson ideas (`S1E11.L.i…`), because an idea may not pass 60 s. Break at a slot.",
  "- Three new terms a minute at most (D2). Slots M4, M8 and M11 carry the most: spread them out.",
]
LEFT_OUT = [
  "- The total number of somite pairs. No scene reaches it (the last one stops at 34–35 pairs), and the number has two answers (⚑ D-039 a). It has a place in the Lesson, slot M8.",
  "- The names parietal, visceral, sclerotome, dermomyotome, dermatome and somitomere: Lesson words.",
  "- The neural tube is seen but called \"the future spinal cord\". The notochord is seen, not named.",
  "- The blood vessels, the amnion and yolk sac, and the side folds: not named.",
  "- Layer thickness is not to scale. Time is compressed.",
]
