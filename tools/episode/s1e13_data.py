# S1E13 Body folding — the one source of the scripts and shot list (S1E13P, Bio · Episode · S1E13 script, 22 Dec 2026).
# EDIT: lines live here; build.py (episode argument: step EPT) renders the JSON + docs. Same shape as s1e03_data.py, spec 2.
# Facts: only E06.03.01, E06.03.02, E06.03.03. S-C rows (v5-scene-facts-draft) are cited on shots, never as a spoken fact.

import re
EPISODE, TITLE = "S1E13", "Body folding"
WPM = 143  # planning rate, as S1E01; the table read adds an estimate in Mary's voice (D-138)

PROFILES = {
  "general": {"name": "General Lesson cut", "frame": "16:9 (1920×1080 master, 1280×720 ship)", "level": "General", "depth": "Tier A core",
              "type": "How it's made, fold by fold", "length_target": [100, 190], "language": "English", "host": "Nani (H-a)"},
  "short": {"name": "9:16 Short", "frame": "9:16 (1080×1920 master, 720×1280 ship)", "level": "General / pre-med", "depth": "one idea",
            "type": "Short (6 × 8 s)", "length_target": [44, 60], "language": "English", "host": "Nani (H-a)"},
}

def F(s):  # "1.f5 2.f3" → full refs on cards E06.03.01–.03
    return [f"E06.03.0{x.split('.')[0]}#{x.split('.')[1]}" for x in s.split()]

GENERAL = [
  dict(id="G01", seg="Open", shot="S01", text="Your navel marks the last gap in a body that began as a flat sheet. How did that sheet fold shut?", facts=F("1.f1 1.f4 1.f5"), hold=1.0, kind="question"),
  dict(id="G02", seg="Open", shot="S02", text="To answer that, meet three parts.", facts=[], hold=0.3, kind="primer"),
  dict(id="G03", seg="Open", shot="S02", text="The amnion: the wall of the fluid sac above.", facts=F("1.f1 1.f6"), new=["amnion"], hold=0.3, kind="primer"),
  dict(id="G04", seg="Open", shot="S03", text="The yolk sac: the sac hanging below.", facts=F("1.f7"), new=["yolk sac"], hold=0.3, kind="primer"),
  dict(id="G05", seg="Open", shot="S04", text="The endoderm: this layer, the future gut lining.", facts=F("3.f1"), hold=2.0, kind="primer"),
  # 1 — head to tail
  dict(id="G06", seg="1 The ends curl", shot="S05", text="Here is the sheet from the side.", facts=F("1.f1"), hold=1.5),
  dict(id="G07", seg="1 The ends curl", shot="S06", text="Then the future brain and spinal cord grow fast, and the sheet bulges up into the fluid.", facts=F("1.f1"), hold=1.0),
  dict(id="G08", seg="1 The ends curl", shot="S07", text="So head and tail swing under, and the body curls.", facts=F("1.f2"), hold=2.0),
  dict(id="G09", seg="1 The ends curl", shot="S08", text="Think of folding paper, except no hand does it. The embryo folds because it grows.", facts=F("1.f1"), hold=1.0, kind="analogy"),
  dict(id="G10", seg="1 The ends curl", shot="S09", text="By day thirty-five, it is a tight C. But what closes the front?", facts=F("1.f3"), hold=2.0),
  # 2 — side to side
  dict(id="G11", seg="2 The sides meet", shot="S10", text="Rewind, and cut across. As the ends curl, the two sides fold down.", facts=F("1.f4"), hold=1.0),
  dict(id="G12", seg="2 The sides meet", shot="S11", text="They meet in front and close the body wall.", facts=F("1.f4"), hold=2.0),
  dict(id="G13", seg="2 The sides meet", shot="S12", text="If they do not, part of the baby's front wall is left open.", facts=F("1.f8"), hold=1.5),
  dict(id="G14", seg="2 The sides meet", shot="S13", text="The folds pull the amnion round too, so the whole embryo lies inside the fluid.", facts=F("1.f6"), hold=1.0),
  dict(id="G15", seg="2 The sides meet", shot="S14", text="But the front keeps one gap, at the future umbilical cord. Remember it.", facts=F("1.f5"), hold=2.0),
  # 3 — what the folds took in
  dict(id="G16", seg="3 Tucked inside", shot="S15", text="Now look inside. Part of the yolk sac got folded in, and became the gut.", facts=F("1.f7 2.f1"), hold=1.0),
  dict(id="G17", seg="3 Tucked inside", shot="S16", text="The rest stays outside, on its own stalk: wide at first, then long and thin.", facts=F("1.f7 2.f3 2.f4"), hold=1.5),
  dict(id="G18", seg="3 Tucked inside", shot="S17", text="The gut has three parts. Foregut by the head, midgut in the middle, hindgut by the tail.", facts=F("2.f2"), new=["foregut", "midgut", "hindgut"], hold=1.5),
  dict(id="G19", seg="3 Tucked inside", shot="S17", text="Its ends start sealed. The mouth end opens in week four, the anus in week seven.", facts=F("2.f5 2.f6"), hold=1.5),
  dict(id="G20", seg="3 Tucked inside", shot="S18", text="So the endoderm will line your gut and airways, and build the working cells of your liver and pancreas.", facts=F("3.f1 3.f2 3.f5"), hold=2.0),
  # Close
  dict(id="G21", seg="Close", shot="S19", text="So, how did that flat sheet fold shut? Its ends curled under, and its sides met in front.", facts=F("1.f2 1.f4"), hold=1.0),
  dict(id="G22", seg="Close", shot="S20", text="And the gap for the cord? Today, it is your navel.", facts=F("1.f5"), hold=2.0),
  dict(id="G23", seg="Close", shot="S21", text="Quick check. What folds the sheet: its own growth, the placenta pulling, or shrinking fluid?", facts=[], hold=4.0, kind="check", check="card E06.03.01 q1, three of its options; chips 'Its own growth' / 'Placenta pulls' / 'Fluid shrinks'"),
  dict(id="G23a", seg="Close", shot="S21", text="Its own growth, led by the future brain and spinal cord.", facts=F("1.f1"), hold=2.0, kind="reveal"),
  dict(id="G24", seg="Close", shot="S22", text="How much of the yolk sac becomes gut: all, part, or none?", facts=[], hold=4.0, kind="check", check="card E06.03.01 q3 (refutes m1); chips 'All' / 'Part' / 'None'"),
  dict(id="G24a", seg="Close", shot="S22", text="Only part. The rest stays outside.", facts=F("1.f7"), hold=2.0, kind="reveal"),
  dict(id="G25", seg="Close", shot="S23", text="Next: how does each part of the body know where it belongs?", facts=[], hold=1.0, kind="teaser"),
]

SHORT = [
  dict(id="R01", seg="Ch1 hook", shot="SS1", text="Your navel marks the last gap in a body that folded itself shut. How?", facts=F("1.f4 1.f5"), hold=0.8),
  dict(id="R02", seg="Ch2", shot="SS2", title="A FLAT SHEET", text="Before folding, the embryo is a flat sheet, with a sac above it and a sac below.", facts=F("1.f1 1.f7"), hold=1.0),
  dict(id="R03", seg="Ch3", shot="SS3", title="THE ENDS CURL", text="The future brain and spinal cord grow fast. The sheet bulges, and both ends curl under.", facts=F("1.f1 1.f2"), hold=1.5),
  dict(id="R04", seg="Ch4", shot="SS4", title="THE SIDES MEET", text="At the same time, the two sides fold down and meet, closing the front.", facts=F("1.f4"), hold=1.5),
  dict(id="R05", seg="Ch5", shot="SS5", title="TUCKED INSIDE", text="Part of the lower sac tucks in as gut. The rest stays outside, on a stalk.", facts=F("1.f7 2.f1"), hold=1.5),
  dict(id="R06", seg="Ch6 payoff", shot="SS6", title="THE LAST GAP", text="One last gap stays, at the future umbilical cord. Today, it is your navel.", facts=F("1.f5"), hold=2.0),
  dict(id="R07", seg="End card", shot="SS7", text="Full episode in the app.", facts=[], hold=1.0, kind="endcard"),
]
SCRIPTS = {"general": GENERAL, "short": SHORT}

SC, SA = "new: sc-E06.03.01 (V5d, not built yet)", "sc-E07.01.01"
def shot(id, kind, scene, day, view, what, labels, tag, needs=(), rows="", **k):
    n = list(needs)
    if scene == SC and "N1" not in n: n = ["N1"] + n
    return dict(id=id, kind=kind, scene=scene, day=day, view=view, what=what, labels=list(labels), tag=tag, needs=n, **({"rows": rows} if rows else {}), **k)
SIDE = "half cut along the midline, from the side, head end on the left"
SLICE = "scene view 'Cut face' (az 180, el 8)"
SHOTS = [
  shot("S01", "3D+host", SC, "35", SIDE + "; slow push-in to the belly; hard cut to Nani on her own plate at 'How'", "The clue: a curled embryo, the open gap on its belly ringed. Then Nani asks the question to camera", [], "Simplified", ["N2", "N3", "N4"], "S-C C5"),
  shot("S02", "3D", SC, "18", SIDE + ", still", "Primer 1: the amnion alone is lit, rest dimmed", ["Amnion"], "Simplified", (), "S-C C1"),
  shot("S03", "3D", SC, "18", "same camera as S02, still", "Primer 2: the yolk sac alone is lit, rest dimmed", ["Yolk sac"], "Simplified", (), "S-C C1"),
  shot("S04", "3D", SC, "18", "same camera, eases ≤ 15° up", "Primer 3: the bottom layer lights up as endoderm on 'this layer'; then all three parts lit, no other label, for the 2 s hold", ["Endoderm"], "Simplified", (), "S-C C1"),
  shot("S05", "3D", SC, "18", SIDE + ", wide, still", "The flat disc between its two sacs, before folding. Still through the hold", [], "Simplified", (), "S-C C1"),
  shot("S06", "3D", SC, "18→22", "as S05, slow push-in", "The top layer lengthens, the disc bulges up into the fluid, and the head fold has begun by day 22. Growth, not a pull: no arrows from outside", [], "Time compressed", ["N4"], "S-C C1–C2"),
  shot("S07", "3D", SC, "22→28", "as S05, slow pull-back", "The head fold leads (begun by day 22), the tail fold follows by day 24, and both ends are under at day 28. Camera stops before G08 ends; still through the hold", [], "Time compressed", ["N4", "N7"], "S-C C2–C4"),
  shot("S08", "3D", SC, "18→28", "as S05, body outline only", "Replay of the whole curl in one move, head end first, sacs dimmed. No paper on screen", [], "Time compressed", ["N4"], "S-C C1–C4"),
  shot("S09", "3D", SC, "28→35", SIDE + ", still", "The day stamp runs from 28 to 35 while the curl tightens to a C. Still hold at day 35", [], "Time compressed", ["N4", "N7"], "S-C C4–C5"),
  shot("S10", "3D", SA, "22→24", SLICE, "Hard cut; the day stamp counts back from 35 to 22 and nothing un-folds on screen. The locator shows where the cut is and marks the belly side, then the cut face: both side folds swing down", [], "Time compressed", ["N5", "N6"], "S-A day 22, A5"),
  shot("S11", "3D", SA, "24→28", SLICE + ", close", "The folds meet and the front wall closes. The cut level and belly side stay marked. Still 2 s hold on the exam cross-section (D9)", [], "Time compressed", ["N6"], "S-A A5–A6"),
  shot("S12", "3D", SA, "24", SLICE + ", still", "Hard cut back to the open slice, side folds held apart, day stamp off. A plain diagram of 'not closed': no baby, no defect drawn", [], "Simplified", ["N8"], "S-A A5"),
  shot("S13", "3D", SC, "22→28", SIDE, "The amnion is drawn round the embryo from both ends (the side folds pull it too, out of this view) until it lies inside the sac, except at the open gap", ["Amnion"], "Time compressed", ["N4"], "S-C C2–C4"),
  shot("S14", "3D", SC, "28", SIDE + ", close on the belly, still", "The one open gap, ringed, framed as in S01: the yolk sac's stalk and the connecting stalk both reach it", [], "Simplified", ["N4", "N6"], "S-C C4"),
  shot("S15", "3D", SC, "22→28", SIDE + ", moving inside", "Hard cut; the day stamp counts back to 22. The tucked-in part of the yolk sac keeps the endoderm colour from the primer and becomes the gut", ["Yolk sac"], "Time compressed", ["N4"], "S-C C2–C4"),
  shot("S16", "3D", SC, "28→35", SIDE + ", close on the stalk", "The stalk goes from wide to long and thin; the rest of the yolk sac stays outside. Stalk and camera stop before G17 ends; still through the hold", [], "Time compressed", ["N4"], "S-C C4–C5"),
  shot("S17", "3D", SC, "28", SIDE + ", along the gut, still", "The gut end to end. Three labels in turn. No ring on 'start sealed'. Ring the head end, already open, on 'week four'; ring the still-sealed tail end on 'week seven'. The week-7 opening is said, not drawn", ["Foregut", "Midgut", "Hindgut"], "Simplified", ["N4", "N9", "N11"], "S-C C3–C4"),
  shot("S18", "3D", SC, "35", SIDE + ", slow push-in", "Endoderm lit through the body: lung buds, liver bud, pancreatic buds. No other buds (Q7). Push-in stops before G20 ends; still through the hold", ["Endoderm", "Liver bud", "Pancreatic buds"], "Simplified", ["N4", "N10"], "S-C C5"),
  shot("S19", "3D", SC, "18→35", "as S05, one take, then S11's cut face", "Payoff 1: the whole fold, flat to curled, once, head end first; then a hard cut to the closed day-28 slice of S11 (sc-E07.01.01) on 'its sides met'", [], "Time compressed", ["N4", "N5", "N6", "N7"], "S-C C1–C5, S-A A6", scene2=SA),
  shot("S20", "3D", SC, "35", "as S01, close on the belly, still", "Payoff 2: the ringed gap from the cold open, same framing as S01, now explained", [], "Simplified", ["N3", "N4"], "S-C C5"),
  shot("S21", "check", SC, "18→28", "as S05", "Check 1 on the flat disc, labels off; on the reveal, the disc bulges and curls, head end first", [], "Time compressed", ["N4"], "S-C C1–C4"),
  shot("S22", "check", SC, "18→28", "as S05", "Check 2 on the flat disc over its whole yolk sac, labels off; on the reveal, hard cut to day 28: gut inside, rest outside", [], "Time compressed", ["N4"], "S-C C1, C4"),
  shot("S23", "host", "host", None, "to camera", "Teaser: Nani asks. No props, no diagram", [], None, ["N2"], key="warm key"),
  shot("SS1", "3D+host", SC, "35", "frame 1: the curled embryo fills the frame, belly spot ringed; Nani cut-in at ~2 s on her own plate", "Hook, framed as S01: ring and first caption phrase on screen at 0 s, so it works muted", [], "Simplified", ["N2", "N3", "N4"], "S-C C5"),
  shot("SS2", "3D", SC, "18", "from the side: wide → close (2 cuts)", "The flat disc between its two sacs", [], "Simplified", (), "S-C C1"),
  shot("SS3", "3D", SC, "18→28", "from the side (2 cuts), 1.5 s hold", "The disc bulges; both ends curl under, head end first", [], "Time compressed", ["N4"], "S-C C1–C4"),
  shot("SS4", "3D", SA, "22→28", SLICE + ", close (2 cuts), 1.5 s hold", "The side folds come down and meet (D9)", [], "Time compressed", ["N5", "N6"], "S-A day 22, A5–A6"),
  shot("SS5", "3D", SC, "22→28", "from the side, moving inside (2 cuts)", "Part of the lower sac is taken in as gut; the rest stays outside on its stalk", [], "Time compressed", ["N4"], "S-C C2–C4"),
  shot("SS6", "3D", SC, "28→35", "from the side, close on the belly, 2 s hold", "The last gap, framed as SS1, ringed, with the stalks in it", [], "Time compressed", ["N3", "N4"], "S-C C4–C5"),
  shot("SS7", "endcard", "end card", None, "—", "'Full episode in the app' + chip 'Body folding · Part 13'; backdrop = the SS4 section at its closed end, with that shot's own day, size and scale bar kept on screen", [], "Simplified"),
]

NEEDS = {
  "N1": "V5d is not built: every sc-E06.03.01 shot waits for it. Cameras here are starting points. V5d must hold days 18, 22, 24, 28 and 35 (S-C C1–C5), and the video needs smooth motion between them. Step: V5d, then S1E13V.",
  "N2": "Host takes: Nani asks G01's question, the Short's cut-in and the teaser (S23), in both cameras. Same rig as S1E01. Step: S1E13V.",
  "N3": "The navel is spoken over an embryo, not an adult: no adult body scene exists. Ring the open gap with identical ring and framing in S01, S14, S20, SS1 and SS6; no 'Navel' label on the embryo. Test at the animatic: stop after G01 and ask a non-medical viewer what the ring marks. If they do not say navel, add a simple adult outline (new asset). Step: S1E13V (G-Story).",
  "N4": "GAP in V5d's plan: S-C lists the amnion on day 18 only. Every later or moving midline shot needs it through day 35 (S01, S06–S09, S13–S22, SS1, SS3, SS5, SS6): round the embryo except at the open gap, where it meets the body wall around the stalks (E06.03.01 f5, f6). Never seal it over the gap. Ask V5d to keep it, or build it in Blender. Step: V5d scope, then S1E13V.",
  "N5": "GAP: no scene shows the side folds on the whole embryo. sc-E06.03.01 is a midline half and sc-E07.01.01 is a thin slice. S10 and SS4 need a 1 s locator (whole embryo with the cut plane and belly side) in Blender, or a cut-plane icon. S19 cuts to the slice for the same reason. Step: S1E13V.",
  "N6": "Required: mark the cut level on S10–S11, S19 and SS4. The day-28 slice is closed only because it lies above the stalk; S14 then shows the open gap lower down. Check left/right against S1E03's from-the-head sections. Step: S1E13V (G-Sci on stills).",
  "N7": "C-shape timing is the book's (f3: under way days 24–25, tight C days 31–35). The Moore and Larsen timings stay dossier notes, never on screen. S07 stops at day 28 with a loose curl, not a tight C. Step: S1E13V (G-Sci).",
  "N8": "S12 is a held 'open' slice, not a drawn defect. Open is normal on day 24, so the day stamp is off for this one shot (owner OK, 29 Dec 2026: S1E13P.q4), the tag says Simplified and the voice carries the condition. Humane (D6): no baby, no wound. Step: S1E13V (G-Sci + G-Story).",
  "N9": "S17: at day 28 the head-end membrane has already ruptured (S-C C3, day 24) and the tail-end membrane is intact (C4), while the voice starts with both sealed. Follow the ring order in the shot. Draw both membranes as two layers only. Week 7 is outside the scene: say it, do not show it. Step: S1E13V (G-Sci).",
  "N10": "Buds: day 35 shows lung, liver and pancreatic buds only (Q7); both pancreatic buds are there by day 30 and still apart on day 35 [E15.06 Fig 15.19] ✔ (flag F14, 24 Dec 2026). In the overlay, 'Liver bud' lands on 'liver' and 'Pancreatic buds' on 'pancreas' (set `spoken`). Liver bud: ⚑ D-074 (e), pick e2 = early week 4, days 24–26, so none on screen before day 24 (S06, S07, S08, S13, S15, S19, S21, S22, SS3, SS5). Step: V5d + S1E13V (G-Sci).",
  "N11": "For the Lesson (M7): S17's day-28 view must also show the allantois running into the cloaca (S-C C4). Unlabelled in the General. Step: S1E13V.",
}

PRONUN = [
  ("amnion", "AM-nee-on", "ˈæmniˌɑn"), ("yolk sac", "YOHK sak", "ˈjoʊk sæk"), ("endoderm", "EN-doh-derm", "ˈɛndoʊˌdɜɹm"),
  ("foregut", "FOR-gut", "ˈfɔɹˌɡʌt"), ("midgut", "MID-gut", "ˈmɪdˌɡʌt"), ("hindgut", "HYND-gut", "ˈhaɪndˌɡʌt"), ("pancreas", "PAN-kree-us", "ˈpæŋkɹiəs"),
]
LEXICON = ["amnion", "amniotic", "yolk sac", "endoderm", "ectoderm", "mesoderm", "neural tube", "vitelline", "connecting stalk", "allantois", "cloaca", "cloacal", "oropharyngeal",
  "foregut", "midgut", "hindgut", "ventral", "dorsal", "cranial", "caudal", "umbilical", "parenchyma", "stroma", "tympanic", "lateral", "placenta", "septum transversum", "coelom", "carnegie"]
KNOWN = {"general": ["placenta", "umbilical cord"], "short": ["umbilical cord"]}  # everyday words

SPEC = 2
CORE = ["E06.03.01", "E06.03.02", "E06.03.03"]
REVIEW = {"general": {"endoderm": "E00.01.04"}, "short": {}}
PRIMER = {"general": {"parts": [
    {"term": "amnion", "line": "G03", "card": "E06.03.01", "token": "ctx, outlined", "view": "day 18, still"},
    {"term": "yolk sac", "line": "G04", "card": "E06.03.01", "token": "ctx + pattern", "view": "day 18, still"},
    {"term": "endoderm", "line": "G05", "card": "E00.01.04", "token": "endo", "view": "day 18, ≤ 15° ease; then all parts in place"}], "hold": 2.0, "target_s": 15}}
IDEAS = {"general": [
    dict(id="S1E13.G.i01", frm="G01", to="G10", objective="Say what makes the flat disc fold.", check_by="G23", title="The ends curl", next_q="What closes the front?"),
    dict(id="S1E13.G.i02", frm="G11", to="G15", objective="Say where the front body wall stays open after the sides meet.", check_by="E06.03.01", title="The sides meet", next_q="What did the folds tuck in?"),
    dict(id="S1E13.G.i03", frm="G16", to="G20", objective="Say how much of the yolk sac becomes gut.", check_by="G24", title="Tucked inside", next_q="So what is our answer?"),
    dict(id="S1E13.G.i04", frm="G21", to="G25", objective="Say what the last gap in the front wall becomes.", check_by="E06.03.01", title="Back to our question"),
]}
RETIRED, SHOTS_RETIRED = [], []
PANEL_Q = {"general": "How did a flat sheet fold shut into a body?", "short": "How did your body fold itself shut?"}   # EDIT: the pause panel's question; the spoken ones ("How did that sheet fold shut?", "How?") lean on the line before (app text only, play_pack.py; S1E13L)
VCHECKS = {
  "G23": {"kind": "mcq", "card": "E06.03.01", "q": "q1", "options": ["Its own growth", "Placenta pulls", "Fluid shrinks"], "answer": 0,
          "panel": "What makes the flat sheet fold?", "why": "The growing brain and lengthening neural tube (future spinal cord) make the sheet bulge and its ends swing underneath."},
  "G24": {"kind": "mcq", "card": "E06.03.01", "q": "q3", "options": ["All", "Part", "None"], "answer": 1,
          "panel": "How much of the yolk sac becomes gut?", "why": "Folding takes in only part of the yolk sac as gut. The rest stays outside, linked by a stalk called the vitelline duct."},
}

# Lesson slots (S1E13M): where MBBS lines go in without re-cutting the General. Each sits on the still hold after `after`; the Lesson lengthens that hold.
SLOTS = [
  dict(id="M1", after="G06", state="day 18, flat, still", say="Name the two end membranes: oropharyngeal and cloacal", facts=F("2.f5 2.f6")),
  dict(id="M2", after="G08", state="day 28, loose curl, still", say="Amniotic cavity, head fold, tail fold, ventral; the driver is brain growth plus neural-tube lengthening", facts=F("1.f1 1.f2")),
  dict(id="M3", after="G12", state="day 28 slice, still", say="Lateral body-wall folds; ventral body wall", facts=F("1.f4")),
  dict(id="M4", after="G13", state="day 24 slice, still", say="The exam name: ventral body-wall defects", facts=F("1.f8")),
  dict(id="M5", after="G15", state="day 28 belly, still", say="Umbilical region: connecting stalk and vitelline duct attach here", facts=F("1.f5")),
  dict(id="M6", after="G17", state="day 35 stalk, still", say="The stalk is the vitelline duct, still tied to the midgut; by week 5 it lies with the allantois and umbilical vessels", facts=F("2.f3 2.f4 2.f8")),
  dict(id="M7", after="G19", state="day 28 gut, still", say="Cloacal membrane still intact, head-end membrane already gone; cloaca from part of the allantois (book answer only)", facts=F("2.f5 2.f6 2.f7")),
  dict(id="M8", after="G20", state="day 35 endoderm, still", say="New idea: the full endoderm list, then the yolk sac's three jobs. Organs beyond lung, liver and pancreas are spoken, never drawn at day 35 (Q7)", facts=F("3.f3 3.f4 3.f5 3.f6 3.f7 3.f8 3.f9")),
]
# Mary's pauses (respell.json). Words never change.
_P = """The endoderm: [pause 300] this layer, the future gut lining
Your navel marks the last gap in a body that began as a flat sheet. [pause 600] How did that sheet fold shut
The yolk sac: [pause 400] the sac hanging below
Then the future brain and spinal cord grow fast, [pause 300] and the sheet bulges up into the fluid
So head and tail swing under, [pause 400] and the body curls
By day thirty-five, it is a tight C. [pause 600] But what closes the front
Rewind, and cut across. [pause 600] As the ends curl, [pause 200] the two sides fold down
They meet in front [pause 400] and close the body wall
If they do not, [pause 400] part of the baby's front wall is left open
But the front keeps one gap, [pause 400] at the future umbilical cord. [pause 400] Remember it
Now look inside. [pause 600] Part of the yolk sac got folded in, [pause 600] and became the gut
The rest stays outside, on its own stalk: [pause 400] wide at first, [pause 300] then long and thin
The gut has three parts. [pause 500] Foregut by the head, [pause 300] midgut in the middle, [pause 300] hindgut by the tail
Its ends start sealed. [pause 500] The mouth end opens in week four, [pause 400] the anus in week seven
So the endoderm will line your gut and airways, [pause 400] and build the working cells of your liver and pancreas
So, how did that flat sheet fold shut? [pause 600] Its ends curled under, [pause 300] and its sides met in front
Quick check. What folds the sheet: [pause 400] its own growth, [pause 300] the placenta pulling, [pause 300] or shrinking fluid
How much of the yolk sac becomes gut: [pause 500] all, [pause 300] part, [pause 300] or none
Before folding, the embryo is a flat sheet, [pause 400] with a sac above it and a sac below
The future brain and spinal cord grow fast. [pause 400] The sheet bulges, [pause 200] and both ends curl under
At the same time, [pause 200] the two sides fold down and meet, [pause 500] closing the front
Part of the lower sac tucks in as gut. [pause 600] The rest stays outside, [pause 300] on a stalk""".splitlines()
RESPELL = {re.sub(r'\[pause \d+\] ', '', x): x for x in _P}
