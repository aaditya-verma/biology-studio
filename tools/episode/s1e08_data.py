# S1E08 Weeks 3 to 8 — the one source of the scripts and shot list (S1E08P, Bio · Episode · S1E08 script, 22 Dec 2026).
# EDIT: lines live here; build.py (episode argument: step EPT) renders the JSON + docs. Same shape as s1e03_data.py, spec 2.
# Facts: only E06.00.01 f1–f7, the Part 0 review facts E00.01.04 f1–f4 (the three layers), plus the growth-strip rows S-E E1–E4 and E8 of claude/drafts/v5-scene-facts-draft.md.
# A row is cited in `scene_refs` (add-only line field, copied through by build.py); every line that uses a row also carries a card fact id.
# Plain-word glosses that are not facts of their own are listed in studio-docs/episodes/S1E08/table-read.md.

EPISODE, TITLE = "S1E08", "Weeks 3 to 8"
WPM = 143  # planning rate, as S1E01; the table read adds an estimate in Mary's voice (D-138)

PROFILES = {
  "general": {"name": "General Lesson cut", "frame": "16:9 (1920×1080 master, 1280×720 ship)", "level": "General", "depth": "Tier A core",
              "type": "Mystery on a week ruler", "length_target": [100, 190], "language": "English", "host": "Nani (H-a)"},
  "short": {"name": "9:16 Short", "frame": "9:16 (1080×1920 master, 720×1280 ship)", "level": "General / pre-med", "depth": "one idea",
            "type": "Short (6 × 8 s)", "length_target": [44, 60], "language": "English", "host": "Nani (H-a)"},
}

F = lambda *n: [f"E06.00.01#f{i}" for i in n]
_ROWS = {
  "E1": ("day 21 · CS9 · ≈ 2–3 mm · flat disc, first somites", "✔✔", "E06.06 Tbl 6.4 · R08 CS9"),
  "E2": ("day 28 · CS12/13 · ≈ 4–6 mm · curved embryo, arm buds", "✔✔", "E06.06 Tbl 6.4 · R08 CS12–13"),
  "E3": ("day 35 · CS14/15 · ≈ 7–10 mm · C-shape (✔), paddle-shaped arm buds (✔ book, days 31–35)", "✔", "E06.05, E06.06 Tbl 6.4 · R08"),
  "E4": ("day 56 · CS23 · CRL ≈ 28–30 mm · face more human, tail gone", "✔✔", "E06.05 Tbl 6.3, E06.00 · R08 CS23, R02"),
  "E8": ("week 38 (266 d) · birth", "✔✔", "E08.01, E08.10 · R05ap"),
}
def rows(*n): return [{"row": f"S-E {k}", "text": _ROWS[k][0], "mark": _ROWS[k][1], "cite": _ROWS[k][2]} for k in n]

GENERAL = [
  dict(id="G01", seg="Open", shot="S01", text="Most major birth defects begin in the same six weeks, while the embryo measures about three centimetres or less. Why then?", facts=F(3, 1, 2), hold=1.0, kind="question"),
  dict(id="G02", seg="Open", shot="S02", text="To answer that, meet three layers of cells.", facts=[], hold=0.3, kind="primer"),
  dict(id="G03", seg="Open", shot="S02", text="The ectoderm: the top layer.", facts=["E00.01.04#f2"], hold=0.3, kind="primer"),
  dict(id="G04", seg="Open", shot="S03", text="The mesoderm: the middle layer.", facts=["E00.01.04#f3"], hold=0.3, kind="primer"),
  dict(id="G05", seg="Open", shot="S04", text="The endoderm: the bottom layer.", facts=["E00.01.04#f4"], hold=2.0, kind="primer"),
  dict(id="G06", seg="1 The six weeks", shot="S05", text="This is the end of week three, counting from fertilization. The embryo is a flat disc, two to three millimetres long. What can three thin layers do in the next five weeks?", facts=["E00.01.04#f1"] + F(1), scene_refs=rows("E1"), hold=1.5),
  dict(id="G07", seg="1 The six weeks", shot="S06", text="One week later, the body has curved, and small arm buds show.", facts=F(1), scene_refs=rows("E2"), hold=1.5),
  dict(id="G08", seg="1 The six weeks", shot="S07", text="Another week, and it curls into a tighter C. Its arm buds now look like paddles.", facts=F(1), scene_refs=rows("E3"), hold=1.5),
  dict(id="G09", seg="1 The six weeks", shot="S08", text="By the end of week eight, the face looks more human and the tail has gone. Crown to rump, it is about three centimetres.", facts=F(2, 7), scene_refs=rows("E4"), hold=1.5),
  dict(id="G10", seg="1 The six weeks", shot="S09", text="Inside, each layer has been building its own tissues and organs. The main organ systems are there. Weeks three to eight: the embryonic period.", facts=F(1, 7), new=["embryonic period"], hold=1.5),
  dict(id="G11", seg="2 Why then", shot="S10", text="So why is this the risky time? Think of wet clay on a wheel. Press it while it takes shape, and that shape can change. Later, the same press does less.", facts=F(4), hold=1.0, kind="analogy"),
  dict(id="G12", seg="2 Why then", shot="S11", text="Unlike clay, an embryo shapes itself. But timing matters in the same way: its organs are taking shape now.", facts=F(1, 4), hold=1.0, kind="analogy"),
  dict(id="G13", seg="2 Why then", shot="S11", text="Anything from outside that can cause a birth defect is called a teratogen. The embryo is most sensitive to teratogens in weeks three to eight.", facts=F(4, 3), new=["teratogen"], hold=1.5),
  dict(id="G14", seg="3 The edges", shot="S12", text="And before week three? If serious harm happens then, it usually ends the pregnancy, rather than causing a defect.", facts=F(6), hold=1.5),
  dict(id="G15", seg="3 The edges", shot="S13", text="Weeks three and four, the first of our six, are especially vulnerable. And they often pass before a woman knows she is pregnant.", facts=F(5), hold=1.9),
  dict(id="G16", seg="Close", shot="S14", text="So, why then? Because the organs are being built, and the embryo is most sensitive while they form.", facts=F(1, 3, 4), hold=1.0),
  dict(id="G17", seg="Close", shot="S15", text="Six weeks, out of about thirty-eight.", facts=F(1), scene_refs=rows("E8"), hold=1.2),
  dict(id="G18", seg="Close", shot="S16", text="Quick check. When do most major birth defects begin: weeks one and two, weeks three to eight, or the last month?", facts=[], hold=4.0, kind="check", check="card q1, three of its four options (refutes m1); chips 'Weeks 1–2' / 'Weeks 3–8' / 'Last month'"),
  dict(id="G18a", seg="Close", shot="S16", text="Weeks three to eight, the embryonic period.", facts=F(3), hold=1.5, kind="reveal"),
  dict(id="G19", seg="Close", shot="S17", text="And why then? Is the embryo at its smallest, are its organs forming, or does it have no layers yet?", facts=[], hold=4.0, kind="check", check="own options (the objective: why; f4); chips 'At its smallest' / 'Organs are forming' / 'No layers yet'"),
  dict(id="G19a", seg="Close", shot="S17", text="Its organs are forming.", facts=F(4), hold=1.5, kind="reveal"),
  dict(id="G20", seg="Close", shot="S18", text="Next: how does part of the top layer start to become the brain?", facts=[], hold=0.8, kind="teaser"),
]

SHORT = [
  dict(id="R01", seg="Ch1 hook", shot="SS1", title="WHY THESE SIX WEEKS?", text="Six early weeks. Why do most major birth defects begin in those six?", facts=F(3), hold=1.0),
  dict(id="R02", seg="Ch2", shot="SS2", title="WEEK THREE", text="Here is the end of week three, counted from fertilization: a flat disc, two to three millimetres long.", facts=F(1), scene_refs=rows("E1"), hold=1.0),
  dict(id="R03", seg="Ch3", shot="SS3", title="IT TAKES SHAPE", text="A week later it has curved. One more week, and it curls tighter, with buds for the limbs.", facts=F(1), scene_refs=rows("E2", "E3"), hold=1.0),
  dict(id="R04", seg="Ch4", shot="SS4", title="WEEK EIGHT", text="By the end of week eight, it is about three centimetres long, and the main organ systems are there.", facts=F(2, 7), scene_refs=rows("E4"), hold=1.5),
  dict(id="R05", seg="Ch5", shot="SS5", title="EASY TO MISS", text="But weeks three and four often pass before a woman knows she is pregnant.", facts=F(5), hold=1.5),
  dict(id="R06", seg="Ch6 payoff", shot="SS6", title="BUILDING TIME", text="So why those six weeks? Organs are being built, and the embryo is most sensitive then.", facts=F(1, 3, 4), hold=2.0),
  dict(id="R07", seg="End card", shot="SS7", text="Full episode in the app.", facts=[], hold=1.0, kind="endcard"),
]
SCRIPTS = {"general": GENERAL, "short": SHORT}

GS, DISC, RULER = "sc-E06.00.01", "sc-E00.01.04", "new: week ruler (2D, weeks 1–38)"
def shot(id, kind, scene, day, view, what, labels, tag, needs=(), planned=True, **k):
    return dict(id=id, kind=kind, scene=scene, day=day, view=view, what=what, labels=list(labels), tag=tag, needs=list(needs), v5e=planned, **k)
Y, NO, NA = "yes", "no", "not from V5e"
SHOTS = [
  shot("S01", "3D+host", GS, "56", "embryo from its left side, still; hard cut to Nani on her own plate at 'Why then?'", "The puzzle: the week-8 embryo beside a centimetre bar. Then Nani asks the question to camera", [], "Simplified", ["N1", "N2", "N3"], Y, key="Nani: warm key, no tokens on screen"),
  shot("S02", "3D", DISC, "17", "cut across, from the head, still", "Primer 1: all three layers, then on its name the top layer alone is lit, rest dark", ["Ectoderm"], "Not to scale", ["N4"], NA),
  shot("S03", "3D", DISC, "17", "same camera, still", "Primer 2: the middle layer alone is lit, rest dark", ["Mesoderm"], "Not to scale", ["N4"], NA),
  shot("S04", "3D", DISC, "17", "same camera, still", "Primer 3: the bottom layer lit; then all three in place for the 2 s hold. No size bar: layer thickness is not to scale", ["Endoderm", "Ectoderm", "Mesoderm"], "Not to scale", ["N4"], NA),
  shot("S05", "3D", GS, "21", "from the back and above, slow push-in", "The flat disc with its first somites, and a groove with raised edges along the back; none of it named. One outer colour: the layers are not drawn here", [], "Simplified", ["N2", "N3", "N6"], Y),
  shot("S06", "3D", GS, "28", "from its left side, still", "Dissolve to the curved embryo. A ring marks one arm bud as it is named; the cut cord is labelled once, 'Cord (cut)'", ["Arm bud"], "Simplified", ["N2", "N3", "N5", "N6"], Y),
  shot("S07", "3D", GS, "35", "from its left side, as S06", "Dissolve to the C-shape; ring on one paddle-shaped arm bud. The curled tail is in view, so its loss in S08 can be seen", ["Arm bud"], "Simplified", ["N2", "N3", "N5", "N6"], Y),
  shot("S08", "3D", GS, "56", "from its left side, as S06, then ≤ 15° towards the face", "Dissolve to the end of week 8: face, no tail (the cord is only a short cut stump, so nobody reads it as a tail), crown-to-rump line drawn with the scale bar", ["Crown to rump"], "Simplified", ["N2", "N3", "N5", "N6"], Y),
  shot("S09", "3D", GS, "21 · 28 · 35 · 56", "all four side by side at one true scale, from the left; day 21 from above", "The line-up. Organs are said, not drawn. The label lands on the words 'the embryonic period'; the band marks 3 and 8 at its ends", ["Embryonic period"], "Simplified", ["N3", "N6", "N7", "N8"], NO),
  shot("S10", "host+prop", "host", None, "Nani beside a potter's wheel; close on the pot for the press", "Nani speaks beside the wheel. Close-up: a round wooden tool presses the soft pot and it changes shape. Cut to a firmer pot, the dented one beside it: the same press leaves only a small mark", [], "Not to scale", ["N1", "N9"], NA, key="warm key; plain grey clay, no layer colours"),
  shot("S11", "3D", GS, "28 · 35", "from its left side, slow push-in; hard cut to day 35 at 'Anything from outside'", "Back to the embryo while it is taking shape. The word 'Teratogen' appears as text, pointing at nothing. No agent, no damage and no glow is drawn", [], "Simplified", ["N2", "N3", "N6"], Y),
  shot("S12", "2D", RULER, None, "flat, still", "The week ruler; weeks 1–2 lit in neutral grey (not the risk colour), a thin outline round weeks 3–8. No embryo and no picture of loss (D6)", ["Before week 3"], None, ["N8"], NO),
  shot("S13", "2D", RULER, None, "same ruler, still", "Weeks 3–4 lit inside a thin outline round weeks 3–8. Second line, small: 'Last period (LMP): ≈ 4–6 weeks ago'", ["Weeks 3–4"], None, ["N8", "N10"], NO),
  shot("S14", "3D", GS, "28→35", "from its left side, still; dissolve", "Payoff 1: the body taking shape", [], "Time compressed", ["N3", "N5", "N6"], Y),
  shot("S15", "2D", RULER, None, "the whole ruler, weeks 1–38, still", "Payoff 2: weeks 3–8 lit on the full length. Second line at the end: 'Birth: ≈ 40 weeks after last period (LMP)'", ["Six weeks"], None, ["N8", "N10"], NO),
  shot("S16", "2D", RULER, None, "the ruler, unlit", "Check 1: labels off; on the reveal, weeks 3–8 light up", [], None, ["N8"], NO),
  shot("S17", "check", GS, "28", "from its left side, still", "Check 2: the embryo alone, labels off, day and size stamp on; on the reveal, 'Organs are forming'", [], "Simplified", ["N3", "N6"], Y),
  shot("S18", "host", "host", None, "to camera", "Teaser: Nani tilts her head and asks. No props, no diagram", [], None, ["N1"], NA, key="warm key"),
  shot("SS1", "3D+host", GS, "56", "frame 1: the week-8 embryo with its size bar; Nani cut-in at ~1.5 s on her own plate", "Hook: embryo, bar and the first caption phrase are on screen at 0 s, so it works muted", [], "Simplified", ["N1", "N2", "N3"], Y),
  shot("SS2", "3D", GS, "21", "from the back and above → closer (2 cuts)", "The flat disc, as S05", [], "Simplified", ["N2", "N3", "N6"], Y),
  shot("SS3", "3D", GS, "28 · 35", "from its left side (2 cuts, one per day)", "Curved, then curled. Hard cuts, no in-between shapes; 'Cord (cut)' on day 28", [], "Simplified", ["N2", "N3", "N5", "N6"], Y),
  shot("SS4", "3D", GS, "56", "from its left side → towards the face (2 cuts), 1.5 s hold", "The end of week 8; the crown-to-rump line comes in on 'three centimetres'", [], "Simplified", ["N2", "N3", "N6"], Y),
  shot("SS5", "2D", RULER, None, "vertical ruler, weeks 1–8, still", "Weeks 3–4 lit inside a thin outline round weeks 3–8. Second line: 'Last period (LMP): ≈ 4–6 weeks ago'", ["Weeks 3–4"], None, ["N8", "N10"], NO),
  shot("SS6", "3D", GS, "21 · 28 · 35 · 56", "week ruler with 3–8 lit, cut to day 35, cut to all four stacked at one true scale, 2 s hold", "The answer: the six weeks named on the ruler, then the body taking shape; day 21 ringed", [], "Simplified", ["N3", "N6", "N7"], NO),
  shot("SS7", "endcard", "end card", "56", "—", "'Full episode in the app' + chip 'Weeks 3 to 8 · Part 8'; backdrop = the SS4 embryo with its own day, size and scale bar", [], "Simplified", (), NA),
]

NEEDS = {
  "N1": "Host takes: Nani asks G01's question, the clay beat (S10), the Short's cut-in and the teaser (S18), in both cameras. Same rig as S1E01. Step: S1E08V.",
  "N2": "Scene sc-E06.00.01 is built (V5e part 1, app v60; keys day 21, 28, 35, 56). Its app shapes give days, sizes and labels; the close-ups still need finer Blender geometry. Step: S1E08V.",
  "N3": "Stamps: day 21 ≈ 2.5 mm · day 28 ≈ 5 mm · day 35 ≈ 8.5 mm · day 56 CRL ≈ 29 mm (end of week 8). Always with '≈'; 'CRL' only on day 56. Size bar at true scale on every key. Day 35 uses the day table (facts draft Q6, recommended pick). Step: S1E08V overlay.",
  "N4": "Primer uses the built scene sc-E00.01.04 at day 17, because the strip's body form has no layers in it. The stamp reads day 17, then day 21 in S05: a hard cut. Step: S1E08V.",
  "N5": "Day changes are dissolves or hard cuts, not one long morph: V5e eases between keys, and days 35 to 56 have no key in between. Never show an in-between shape as a real day. Step: S1E08V.",
  "N6": "V5e's plan doesn't list these outer details, so check them on its shapes. Day 21: a groove with raised edges along the back, not a smooth disc. Day 28: a clear arm bud, a leg bud only just showing, a short, tapering, curled tail. Day 35: paddle-shaped arm buds, the same kind of tail. Hand plates and rays belong to week 6 (days 36–42), in the book, so no hand plate at day 35. Row E3 of the facts draft lists one, from R08's stage 15 (days 35–38): it needs a correction. Day 56: more human face, no tail, separate fingers and toes, bent elbows and knees, head about half the length. Rays, if ever drawn, follow D-039 (b). Step: V5e (ask) or S1E08V.",
  "N7": "V5e doesn't plan this: several keys on screen together at one true scale. V5e fits the camera to one key at a time. At true scale day 21 is about a tenth of day 56, so it needs a ring to be seen on a phone. Step: S1E08V.",
  "N8": "V5e doesn't plan this: a flat week ruler, weeks 1–38 (weeks 1–8 in the Short), with a lit band. Every week is drawn the same length. Made as an overlay; no 3D. Step: S1E08V.",
  "N9": "New prop: a clay pot, soft and firmer, on a wheel. If it costs more than half a day, Nani mimes it with her hands instead. Step: S1E08V.",
  "N10": "LMP second line, labelled (D-030, D-125 b): in weeks 3–4 after fertilization the last period was ≈ 4–6 weeks ago (elapsed time, not week numbers; E00.01.02 f2); week 38 ≈ 40 weeks (row E8). On screen only, never spoken. Step: S1E08V (G-Sci).",
}

PRONUN = [
  ("ectoderm", "EK-toh-derm", "ˈɛktoʊˌdɜɹm"), ("mesoderm", "MEZ-oh-derm", "ˈmɛzoʊˌdɜɹm"), ("endoderm", "EN-doh-derm", "ˈɛndoʊˌdɜɹm"),
  ("embryonic", "em-bree-ON-ik", "ˌɛmbɹiˈɑnɪk"), ("teratogen", "teh-RAT-oh-jen", "təˈɹætədʒən"),
]
LEXICON = ["germ layers", "ectoderm", "mesoderm", "endoderm", "embryonic period", "embryogenesis", "organogenesis", "teratogen", "somite", "neural", "crown–rump",
  "malformation", "congenital", "fetus", "fetal", "carnegie", "placenta", "gestation", "trimester", "limb bud"]
KNOWN = {"general": [], "short": []}

SPEC = 2
CORE = ["E06.00.01"]
REVIEW = {"general": {"ectoderm": "E00.01.04", "mesoderm": "E00.01.04", "endoderm": "E00.01.04"}, "short": {}}
PRIMER = {"general": {"parts": [
    {"term": "ectoderm", "line": "G03", "card": "E00.01.04", "token": "ecto", "view": "day 17 cut across, still"},
    {"term": "mesoderm", "line": "G04", "card": "E00.01.04", "token": "meso", "view": "day 17 cut across, still"},
    {"term": "endoderm", "line": "G05", "card": "E00.01.04", "token": "endo", "view": "day 17 cut across, still; then all parts in place"}], "hold": 2.0, "target_s": 15}}
IDEAS = {"general": [
    dict(id="S1E08.G.i01", frm="G01", to="G06", objective="Put the three layers in order, from top to bottom.", check_by="E00.01.04", title="Three thin layers", next_q="What can they do?"),
    dict(id="S1E08.G.i02", frm="G07", to="G10", objective="Say what is being built in weeks 3 to 8.", check_by="G19", title="Five weeks later", next_q="Why is this the risky time?"),
    dict(id="S1E08.G.i03", frm="G11", to="G13", objective="Explain why the embryo is most sensitive while its organs form.", check_by="G19", title="Wet clay", next_q="And before week three?"),
    dict(id="S1E08.G.i04", frm="G14", to="G15", objective="Contrast serious harm before week 3 with the risk in weeks 3 and 4.", check_by="E06.00.01", title="The edges", next_q="So why then?"),
    dict(id="S1E08.G.i05", frm="G16", to="G20", objective="Say when most major birth defects begin.", check_by="G18", title="Back to our question"),
]}
RETIRED, SHOTS_RETIRED = [], []
PANEL_Q = {"general": "Why do most major birth defects begin in the same six weeks?"}   # EDIT: the pause panel's question; the spoken one ("Why then?") has no noun of its own (app text only, play_pack.py; S1E08L)
VCHECKS = {
  "G18": {"kind": "mcq", "card": "E06.00.01", "q": "q1", "options": ["Weeks 1–2", "Weeks 3–8", "Last month"], "answer": 1,
          "panel": "When do most major birth defects begin?", "why": "Weeks 3 to 8 are when the organs form, so that is when most major defects arise."},
  "G19": {"kind": "mcq", "card": "E06.00.01", "q": "q1", "options": ["At its smallest", "Organs are forming", "No layers yet"], "answer": 1,
          "panel": "Why are weeks 3 to 8 the most sensitive?", "why": "The organs are being built in those weeks, and the embryo is most sensitive while they form. It is smaller before week 3, and all three layers are there by the end of week 3."},
}
