# S1E19 Connect the dots (Season 1 recap) — the one source of the scripts and shot list (S1E19P, Bio · Episode · S1E19 script, 24 Dec 2026).
# EDIT: lines live here; build.py --episode S1E19 renders the JSON + docs. Same shape as s1e18_data.py (spec 2), without SLOTS: no Lesson is planned.
# Facts: cards already spoken in S1E01–S1E18. E07.04.01 and E07.05.02 came to main on 28 Dec 2026 (CK1).
# `draft_dep` marks lines that rest on a newer card. `reuse` on a shot names the finished shot(s) it takes its picture from: no new geometry.

import re
EPISODE, TITLE = "S1E19", "Connect the dots"
WPM = 143  # planning rate, as S1E01; the table read adds an estimate in Mary's voice (D-138)

PROFILES = {
  "general": {"name": "General Lesson cut", "frame": "16:9 (1920×1080 master, 1280×720 ship)", "level": "General", "depth": "season recap, Tier A core",
              "type": "Retrieval, you tell the story", "length_target": [100, 190], "language": "English", "host": "Nani (H-a)"},
  "short": {"name": "9:16 Short", "frame": "9:16 (1080×1920 master, 720×1280 ship)", "level": "General / pre-med", "depth": "one idea",
            "type": "Short (6 × 8 s)", "length_target": [44, 60], "language": "English", "host": "Nani (H-a)"},
}

def F(s):  # full refs, space-separated: "E05.01.03#f1 …"
    return s.split()

GENERAL = [
  dict(id="G01", seg="Open", shot="S01", text="How does a flat disc become a body? This time, you tell the story.", facts=F("E00.01.04#f1 E06.03.01#f1"), hold=0.8, kind="question"),
  dict(id="G02", seg="Open", shot="S02", text="First, the disc's three layers. Can you name them?", facts=[], hold=2.8, kind="primer"),
  dict(id="G03", seg="Open", shot="S02", text="On top, the ectoderm.", facts=F("E00.01.04#f2"), hold=0.3, kind="primer"),
  dict(id="G04", seg="Open", shot="S02", text="In the middle, the mesoderm.", facts=F("E00.01.04#f3"), hold=0.3, kind="primer"),
  dict(id="G05", seg="Open", shot="S02", text="At the bottom, the endoderm.", facts=F("E00.01.04#f4"), hold=2.0, kind="primer"),
  # 1 — one sheet, three layers
  dict(id="G06", seg="1 One sheet, three layers", shot="S03", text="All three came from one sheet. How?", facts=F("E05.01.04#f4"), hold=2.0, kind="question"),
  dict(id="G07", seg="1 One sheet, three layers", shot="S04", text="Cells dived in through a groove, the primitive streak, and spread underneath.", facts=F("E05.01.02#f1 E05.01.03#f1 E05.01.03#f2 E05.01.03#f3 E05.01.03#f4"), hold=0.7),
  dict(id="G08", seg="1 One sheet, three layers", shot="S05", text="Some went in at its head end and became a rod: the notochord. What did it do?", facts=F("E05.02.01#f1 E05.02.01#f3"), hold=2.0),
  # 2 — the tube
  dict(id="G09", seg="2 The sheet becomes a tube", shot="S06", text="It sent signals. Above it, the top layer thickened into a plate: your future brain and spinal cord.", facts=F("E06.01.01#f1"), hold=0.6),
  dict(id="G10", seg="2 The sheet becomes a tube", shot="S07", text="Its edges rose, met first in the neck, and zipped into a tube.", facts=F("E06.01.02#f3 E06.01.02#f4 E06.01.02#f1"), hold=0.6),
  dict(id="G11", seg="2 The sheet becomes a tube", shot="S08", text="But that tube was growing fast. What does that do to a flat sheet?", facts=F("E06.03.01#f1 E06.01.02#f1"), hold=2.0),
  # 3 — the fold
  dict(id="G12", seg="3 The body folds", shot="S09", text="It bulges, then folds. Head and tail curl under, and the sides meet in front.", facts=F("E06.03.01#f1 E06.03.01#f2 E06.03.01#f4"), hold=0.8),
  dict(id="G13", seg="3 The body folds", shot="S10", text="The bottom layer is tucked inside: the gut. One gap stays for the umbilical cord: your navel.", facts=F("E06.03.02#f1 E06.03.01#f5"), hold=1.0),
  dict(id="G14", seg="3 The body folds", shot="S11", text="But where did the space around the gut come from?", facts=F("E07.01.01#f2"), hold=2.0, kind="question"),
  # 4 — rooms
  dict(id="G15", seg="4 Rooms inside", shot="S12", text="Small gaps had opened inside the middle layer. Folding closed the space in.", facts=F("E07.02.01#f2 E07.02.02#f5 E07.01.01#f2"), hold=0.7),
  dict(id="G16", seg="4 Rooms inside", shot="S13", text="But heart, lungs and gut shared one space. What swung the first wall into place?", facts=F("E07.02.01#f3"), hold=2.0, kind="question"),
  dict(id="G17", seg="4 Rooms inside", shot="S14", text="The head, as it curled under. It carried that wall below the heart: the septum transversum.", facts=F("E07.04.01#f3 E07.04.01#f1 E07.04.01#m2"), hold=0.7, draft_dep=True),
  dict(id="G18", seg="4 Rooms inside", shot="S15", text="But two channels still joined chest and belly. Folds closed them, muscle moved in: your diaphragm. What if a step isn't finished?", facts=F("E07.05.01#f1 E07.05.01#f3 E07.05.01#f5"), hold=2.0),
  # 5 — a step missed
  dict(id="G19", seg="5 A step unfinished", shot="S16", text="Suppose a gap stays open, low in the back. Which step was it: the layers, the tube, or the walls?", facts=[], hold=4.0, kind="check", check="card E06.01.03 f5; chips 'The layers' / 'The tube' / 'The walls'"),
  dict(id="G19a", seg="5 A step unfinished", shot="S16", text="The tube. This is spina bifida.", facts=F("E06.01.03#f5"), new=["spina bifida"], hold=1.4, kind="reveal"),
  dict(id="G20", seg="5 A step unfinished", shot="S17", text="If muscle misses part of the diaphragm, belly organs can slip through the weak patch. Which step finishes last?", facts=F("E07.05.01#f9 E07.05.02#f2 E07.05.02#f5"), hold=2.0, draft_dep=True),
  # Close
  dict(id="G21", seg="Close", shot="S18", text="Is it the tube closing, the sides meeting, or the channels closing?", facts=[], hold=4.0, kind="check", check="card E07.05.01 f2 with E06.01.03 f2, E07.01.01 f2; chips 'Tube closes' / 'Sides meet' / 'Channels close'"),
  dict(id="G21a", seg="Close", shot="S18", text="The channels. The other two finish around the end of week four.", facts=F("E07.05.01#f2 E06.01.03#f2 E07.01.01#f2"), hold=1.0, kind="reveal"),
  dict(id="G22", seg="Close", shot="S19", text="So, how does a flat disc become a body?", facts=F("E06.03.01#f1"), hold=3.4, kind="question"),
  dict(id="G23", seg="Close", shot="S20", text="One sheet became three layers. A rod's signal started a tube. The growing tube bent the body, and walls made rooms inside.", facts=F("E05.01.04#f4 E06.01.01#f1 E06.01.02#f1 E06.03.01#f1 E06.03.01#f2 E07.05.01#f3"), hold=1.2),
  dict(id="G24", seg="Close", shot="S21", text="You told it. But where does it all begin? That's season two.", facts=[], hold=1.0, kind="teaser"),
]

SHORT = [
  dict(id="R01", seg="Ch1 hook", shot="SS1", title="DISC TO BODY?", text="How does a flat disc become a body? Watch it happen in five steps.", facts=F("E00.01.04#f1 E06.03.01#f1"), hold=1.0, kind="question"),
  dict(id="R02", seg="Ch2", shot="SS2", title="THREE LAYERS", text="Week three. Cells dive in through a groove, and one sheet becomes three layers.", facts=F("E05.01.04#f2 E05.01.02#f1 E05.01.03#f1 E05.01.04#f4"), hold=1.5),
  dict(id="R03", seg="Ch3", shot="SS3", title="A TUBE", text="Some cells form a rod. Its signal starts a tube above: your future brain and spinal cord.", facts=F("E05.02.01#f3 E06.01.01#f1 E06.01.02#f1"), hold=1.5),
  dict(id="R04", seg="Ch4", shot="SS4", title="IT BENDS", text="The brain grows, the tube lengthens, and the flat sheet bends. Head and tail curl under.", facts=F("E06.03.01#f1 E06.03.01#f2"), hold=1.5),
  dict(id="R05", seg="Ch5", shot="SS5", title="IT CLOSES", text="The sides fold down and meet in front, with the gut tucked inside.", facts=F("E06.03.01#f4 E06.03.02#f1"), hold=1.5),
  dict(id="R06", seg="Ch6 payoff", shot="SS6", title="ROOMS INSIDE", text="A wall divides the space inside: chest and belly. That's how a disc becomes a body.", facts=F("E07.02.01#f3 E07.05.01#f3"), hold=1.5),
  dict(id="R07", seg="End card", shot="SS7", text="Full episode in the app.", facts=[], hold=1.0, kind="endcard"),
]
SCRIPTS = {"general": GENERAL, "short": SHORT}

DISC, GROW, ROD, TRUNK = "sc-E00.01.04", "sc-E00.01.02", "sc-E05.02.01", "sc-E07.01.01"
TUBE, FOLD = "new: sc-E06.01.02 (V5c, not built yet)", "new: sc-E06.03.01 (V5d, not built yet)"
DIA, STRIP = "new: sc-E07.05.01 (V5e, not built yet)", "new: sc-E06.00.01 (growth strip, step V5e, not built)"
def shot(id, kind, scene, day, reuse, view, what, labels=(), tag=None, needs=(), **k):
    n = (["N1"] if reuse else []) + list(needs)
    return dict(id=id, kind=kind, scene=scene, day=day, view=view, what=what, labels=list(labels), tag=tag, needs=n, **({"reuse": reuse} if reuse else {}), **k)

SHOTS = [
  shot("S01", "3D+host", FOLD, "18", "S1E13/S05", "Nani to camera; hard cut on 'a flat disc' to the disc from the side, head end on the left, still; back to Nani on 'This time'", "Nani asks the season's question, then hands it over with an open palm. The flat disc lies between its two sacs, unlabelled", (), "Simplified", ["N2"], key="Nani: warm key, no tokens on screen"),
  shot("S02", "3D", DISC, "17", "S1E01/S13", "from the head, cut across, still (so the body's left is on the right of the frame)", "Primer. The three layers with labels off through G02's 2.8 s pause. Each layer lights and gets its label only as it is named; all three stay lit for the end hold", ["Ectoderm", "Mesoderm", "Endoderm"], "Not to scale", ["N3", "N4"]),
  shot("S03", "3D", DISC, "15", "S1E01/S02e", "from the right, cut lengthwise, still, framed on the head half", "Stamp counts back to day 15. The two-layer starting disc, its upper sheet lit. The groove is out of frame, because it is the answer. Still through the pause", (), "Not to scale", ["N3", "N5"]),
  shot("S04", "3D", DISC, "15→17", "S1E01/S08, S1E01/S10, S1E01/S11", "from the right, cut lengthwise; then from the back", "Cells move to the groove, slip under and spread. The marked cell and its ring are left out: this is not one cell's story", ["Primitive streak"], "Exaggerated for clarity", ["N5", "N8"]),
  shot("S05", "3D", ROD, "16→18", "S1E03/S07, S1E03/S14", "low behind the node, looking to the head end; then from the right and above, still", "Cells go in at the front of the streak and stream straight towards the head; dissolve to the finished rod. Still through the pause", ["Notochord"], "Time compressed", ["N5"]),
  shot("S06", "3D", TUBE, "18", "S1E03/S11, S1E09/S08", "cut across, from the head; then from above with a low tilt", "The rod under the top layer, then the same place with the middle of the top layer thickened, ringed once. The signal is said, not drawn", ["Plate"], "Exaggerated for clarity", ["N5"], scene2=ROD),
  shot("S07", "3D", TUBE, "20→28", "S1E09/S10, S1E09/S12, S1E09/S13, S1E09/S14", "from the tail end, low; then from the back, pulling back", "Edges rise, touch at the neck (ringed), and the seam runs both ways until both ends are shut", ["Neck", "Tube"], "Time compressed", ["N5"]),
  shot("S08", "3D", FOLD, "18→22", "S1E13/S05, S1E13/S06", "half cut along the midline, from the side, head end on the left, still", "Stamp counts back to day 18. The flat disc again; the plate, then the closing tube, lights along its back, broad head end first. Stops before the bulge, so the picture doesn't answer. Still through the pause", (), "Simplified", ["N3", "N5"]),
  shot("S09", "3D", FOLD, "18→35, then 28", "S1E13/S19", "as S08, one take; hard cut on 'the sides' to the cut face of the trunk (seen from the tail side: L on the left of the frame, L and R marked)", "The whole fold, once, head end first. Then the closed day-28 slice (CS12, ≈ 5 mm)", (), "Time compressed", ["N5", "N6"], scene2=TRUNK),
  shot("S10", "3D", FOLD, "22→28", "S1E13/S15, S1E13/S14", "half cut along the midline, from the side, head end on the left; close on the belly for the gap", "Part of the lower sac is taken in and becomes the gut; then the one open gap, ringed", ["Gut"], "Time compressed", ["N5"]),
  shot("S11", "3D", TRUNK, "28", "S1E15/S15", "cut face, still (seen from the tail side: L on the left of the frame, L and R marked)", "Gut tube, closed wall, and the space between them, ringed as the voice says 'space'. Still through the pause", (), "Simplified", ["N3"]),
  shot("S12", "3D", TRUNK, "18→20, then 21→28", "S1E15/S07, S1E15/S14", "cut face, close on one side; then wide (seen from the tail side: L on the left of the frame, L and R marked)", "Gaps open in the outer strip and join; then the sides fold down and shut the space in", (), "Time compressed", ["N5"]),
  shot("S13", "3D", FOLD, "28 → 22", "S1E15/S15, S1E17/S04", "cut face, still (seen from the tail side: L on the left of the frame, L and R marked); then the midsagittal half, head on the left, still", "The one space, lit. On 'What swung', cut to the first frame of S1E17's swing: the plate is there, unlabelled and not ringed. Still through the pause", (), "Simplified", ["N3", "N5"], scene2=TRUNK),
  shot("S14", "3D", FOLD, "22→28", "S1E17/S04", "midsagittal half, head on the left, still", "The head end curls under and the plate swings with it, to lie below the heart", ["Septum transversum"], "Time compressed", ["N7"]),
  shot("S15", "3D", DIA, "week 5→month 4", "S1E18/S05, S1E18/S07, S1E18/S08", "from below, back at the top: the body's left on the left of the frame, L and R marked, chip 'Seen from below'", "Two open channels, ringed one after the other; folds close them; muscle fills the rim. One unbroken stamp, 'Week 5 → month 4': the channels close inside it, on no date. Labels off and still through the question", ["Channels", "Diaphragm"], "Time compressed", ["N5", "N7", "N10"]),
  shot("S16", "check", TUBE, "28", "S1E10/S14", "plain plate with the chips; on the reveal, from the back, low on the trunk, still", "Check 1: no anatomy until the reveal, because a ringed gap would show the answer. Then the gap low in the tube, ringed, with its label and the Clinical link tag. No child, no wound", ["Spina bifida"], "Simplified", ["N3", "N7"], clinical=True),
  shot("S17", "3D+diagram", DIA, "month 4", "S1E18/S14, S1E18/S15", "from below, back at the top (chip 'Seen from below', patch on the left of the frame); hard cut on 'belly organs' to the chest (chip 'Seen from the front', patch on the right of the frame); L and R marked in both", "The patch without muscle, ringed: thin, not a hole. Then the plain outline, with bowel and stomach in the chest. No face, no baby; its stamp is the word 'Newborn'. On 'Which step', cut to S18's plain plate, no chips yet; still through the pause", ["Weak patch"], "Simplified", ["N3", "N7", "N10"], clinical=True),
  shot("S18", "check", DIA, "week 6→month 4", "S1E18/S07, S1E18/S08", "plain plate with the chips; on the reveal, from below, back at the top (chip 'Seen from below', L and R marked)", "Check 2: no anatomy until the reveal, because any slice would show what is shut. Then the channels shut under one unbroken stamp, 'Week 6 → month 4', with no date on the closing frame", (), "Time compressed", ["N3", "N7", "N10"]),
  shot("S19", "3D", FOLD, "18", "S1E13/S05", "the disc from the side, head end on the left, still", "The opening picture again, unlabelled, with the season's question. Still through the pause", (), "Simplified", ["N3"]),
  shot("S20", "3D", FOLD, "17 · 28 · 28 · month 4 · end of week 8", "S1E01/S22, S1E09/S14, S1E13/S19, S1E18/S08, S1E08/S08", "five end states, one per phrase, hard cuts, each still", "Payoff. Layers, rod and tube, folded body, diaphragm; on the hold, the end-of-week-8 body. Each is an end state from its own episode, with its own stamp; the step from month 4 back to week 8 counts back on screen. Layers: seen from the head, L on the right of the frame. Tube: whole, from the back, before its cut. Body slice: from the tail side, L on the left. Diaphragm: from below, L on the left. L and R marked", (), "Not to scale", ["N5", "N6", "N10"], scene2=STRIP),
  shot("S21", "host", "host", None, "", "to camera", "Nani, pleased, then curious. No props, no diagram", (), None, ["N2", "N12"], key="warm key"),
  shot("SS1", "3D", FOLD, "18", "S1E13/S05", "the disc: wide, the head end, the tail end (3 set-ups)", "Hook: the disc and the title on screen at 0 s, so it works muted", (), "Simplified", ["N9"]),
  shot("SS2", "3D", DISC, "15→17", "S1E01/S08, S1E01/S10, S1E01/S13", "lengthwise cut, close, then the section (3 set-ups), 1.5 s hold", "Cells slip under; the section ends with three layers. No marked cell", (), "Exaggerated for clarity", ["N5", "N8", "N9"]),
  shot("SS3", "3D", TUBE, "18→28", "S1E03/S14, S1E09/S08, S1E09/S14", "the rod, the plate, the closed tube (3 set-ups), 1.5 s hold", "Rod, plate, tube, in step with the words", ["Rod", "Tube"], "Time compressed", ["N5", "N9"], scene2=ROD),
  shot("SS4", "3D", FOLD, "18→28", "S1E13/S06, S1E13/S07", "from the side: wide, head end, tail end (3 set-ups), 1.5 s hold", "The disc bulges; both ends curl under", (), "Time compressed", ["N5", "N9"]),
  shot("SS5", "3D", TRUNK, "22→28", "S1E15/S14", "cut face (seen from the tail side: L on the left of the frame, L and R marked): wide, one side, closed (3 set-ups), 1.5 s hold", "The sides fold down and meet; the gut tube is inside", ["Gut"], "Time compressed", ["N5", "N9"]),
  shot("SS6", "3D", DIA, "week 5→month 4, then end of week 8", "S1E18/S05, S1E18/S08, S1E08/S08", "from below, back at the top (chip 'Seen from below', L and R marked): open, closed; then the whole body from its left (3 set-ups), 1.5 s hold", "The channels close under one unbroken stamp, on no date; the last picture is the body the disc became", (), "Not to scale", ["N5", "N6", "N9", "N10"], scene2=STRIP),
  shot("SS7", "endcard", "end card", None, "", "—", "'Full episode in the app' + chip 'Season recap · Part 19'; backdrop = plain colour, no embryo, so no stamp is due", (), None, ["N11"]),
]

NEEDS = {
  "N1": "REUSE, NO NEW GEOMETRY: every shot with a `reuse` field takes its picture from a finished shot of that episode. S1E19V can start only when S1E01, S1E03, S1E08, S1E09, S1E10, S1E13, S1E15, S1E17 and S1E18 have rendered. Use the raw frames without overlay, and put this episode's own labels, stamp and tag on them. If a source shot is cut or changed at its animatic, pick its nearest end state and log it. Step: S1E19V.",
  "N2": "HOST: one new take of Nani for S01 (question, open palm) and one for S21. No other new picture in the episode. Step: S1E19V.",
  "N3": "NOTHING GIVES THE ANSWER AWAY. The picture under every question and its pause is still, unlabelled and does not show the answer (S02, S03, S05, S08, S11, S13, S15–S19). A label comes on only with its word. G-Learn checks this on the animatic. Step: S1E19V.",
  "N4": "PRIMER AS RECALL. The spec wants a primer that names parts and asks nothing new. Here the viewer is asked to name them first, with a 2.8 s pause (visual-style §15: a recap opens with a retrieval question). The builder's primer target still holds. G-Learn signs this. Step: S1E19V.",
  "N5": "TIME JUMPS. The story goes back several times (tube day 28 → disc day 18; closed slice day 28 → gaps day 18). The day stamp must count back on screen before each picture, and nothing un-grows. Weeks and days are after fertilization. One size per day, as the scenes hold it: day 21 ≈ 2.5 mm · day 28 = CS12, ≈ 5 mm · day 35 ≈ 8.5 mm · day 56 ≈ 29 mm crown to rump. Stamps in weeks keep the source episode's range. S1E09's second join near the front of the brain stays dim, no ring. Step: S1E19V (G-Sci).",
  "N6": "MIXED SCALES in S20 and SS6: a disc of about a millimetre, a month-4 diaphragm and a 3 cm embryo in one run. Tag 'Not to scale' for the whole shot, and each picture carries its own stamp. S09 cuts from day 35 back to a day-28 slice: the stamp says so. Step: S1E19V (G-Sci).",
  "N7": "HAND-OFF RULES STILL HOLD: S1E18 N5 (weak patch: thin, never a hole; body's left on the frame's left from below and on its right from the front, L and R marked), N8 (no date on the frame where the channels shut: the book gives none; consistency C01), N9 (plate covered, centre in the folds' colour); S1E10's spina bifida shot (no child, no wound); 'Clinical link' tag from S16's reveal through S17. Step: S1E19V (G-Sci).",
  "N8": "S1E01's shots carry a marked cell with an accent ring, its S13 and S22 included. Render S02, S04, S20 and SS2 again with the cell and ring off (same scene, camera and seed) if the ring is baked into the frames; if it is overlay, just leave it out. Step: S1E19V.",
  "N9": "THE SHORT IN 9:16. Its pictures come from the same scenes, reframed for 9:16; where the source episode has a Short shot of the same state, take that one. New framing, no new geometry. Step: S1E19V.",
  "N10": "SIDES AND PART COLOURS (consistency C05, C16). Trunk slices (S09, S11–S13, SS5) are seen from the tail side and the diaphragm (S15, S17, S18, SS6) from below: the body's left is on the frame's left. The primer section (S02) is seen from the head and the chest (S17) from the front: the body's left is on the frame's right. L and R stay on screen, and S15, S17, S18 and SS6 carry their view chip. Never mirror a frame. The chip 'Colours: diaphragm parts' is on for every diaphragm picture, because the first wall changes from the middle layer's colour (S14) to its part colour (S15). Step: S1E19V (G-Sci, G-Art).",
  "N11": "END CARD (consistency C13, DSK.q-S1ENDCARD). Plain backdrop, no embryo, so no stamp. If S1E19V puts a finished picture behind it, that picture keeps its own day, size and scale bar. Step: S1E19V.",
  "N12": "UP NEXT (consistency C17, DSK.q-S1ORDER). S1E19 is last in the season's release order (01 → 03 → 05 → 02 → 04 → 06, then by number to 19). 'Up next' leads from S1E18 to S1E19. After S1E19 it offers Season 2's first episode once that is out; until then nothing autoplays, and never S1E20 or a jump back by episode number. Step: S1E19L.",
}

PRONUN = [
  ("ectoderm", "EK-toh-derm", "ˈɛktoʊˌdɝm"), ("mesoderm", "MEZ-oh-derm", "ˈmɛzoʊˌdɝm"), ("endoderm", "EN-doh-derm", "ˈɛndoʊˌdɝm"),
  ("notochord", "NOH-toh-kord", "ˈnoʊtoʊˌkɔɹd"), ("septum transversum", "SEP-tum tranz-VER-sum", "ˈsɛptəm tɹænzˈvɝsəm"),
  ("diaphragm", "DY-uh-fram", "ˈdaɪəˌfɹæm"), ("spina bifida", "SPY-nuh BIF-ih-duh", "ˈspaɪnə ˈbɪfɪdə"),
]
LEXICON = ["primitive streak", "notochord", "neural", "somite", "septum transversum", "ectoderm", "mesoderm", "endoderm", "spina bifida", "hernia", "epiblast", "hypoblast", "pericardioperitoneal", "pleuroperitoneal",
  "phrenic", "mesentery", "lateral plate", "paraxial", "coelom", "somatopleure", "splanchnopleure", "ventral", "dorsal", "caudal", "cranial", "amnion", "yolk sac", "gastrulation", "neurulation", "hox"]
KNOWN = {"general": ["diaphragm", "primitive streak"], "short": ["diaphragm"]}  # everyday words; the streak was S1E01's own primer term (no card lists it as new)

SPEC = 2
CORE = ["E05.01.01", "E05.01.02", "E05.01.03", "E05.01.04", "E05.02.01", "E06.00.01", "E06.01.01", "E06.01.02", "E06.03.01", "E06.03.02", "E07.01.01", "E07.02.01", "E07.02.02", "E07.04.01", "E07.05.01"]
REVIEW = {"general": {"ectoderm": "E00.01.04", "mesoderm": "E00.01.04", "endoderm": "E00.01.04", "notochord": "E05.02.01", "septum transversum": "E07.04.01"}, "short": {}}
PRIMER = {"general": {"parts": [
    {"term": "ectoderm", "line": "G03", "card": "E00.01.04", "token": "ecto", "view": "day 17 cut across, still"},
    {"term": "mesoderm", "line": "G04", "card": "E00.01.04", "token": "meso", "view": "day 17 cut across, still"},
    {"term": "endoderm", "line": "G05", "card": "E00.01.04", "token": "endo", "view": "day 17 cut across, still; then all parts in place"}], "hold": 2.0, "target_s": 15}}
IDEAS = {"general": [
    dict(id="S1E19.G.i01", frm="G01", to="G08", objective="Say how one sheet of cells becomes three layers.", check_by="E05.01.03", title="One sheet, three layers", next_q="What did the rod do?"),
    dict(id="S1E19.G.i02", frm="G09", to="G11", objective="Explain how the rod's signal starts the brain and spinal cord.", check_by="E06.01.01", title="The tube", next_q="What does fast growth do?"),
    dict(id="S1E19.G.i03", frm="G12", to="G14", objective="Explain what makes the flat sheet fold, and what ends up inside.", check_by="E06.03.01", title="The body folds", next_q="Where did the space come from?"),
    dict(id="S1E19.G.i04", frm="G15", to="G18", objective="Say where the body's space comes from, and that it starts as one.", check_by="E07.02.01", title="Rooms inside", next_q="What if a step isn't finished?"),
    dict(id="S1E19.G.i05", frm="G19", to="G20", objective="Match an unfinished step to the birth defect it causes.", check_by="G19", title="A step unfinished", next_q="Which step finishes last?"),
    dict(id="S1E19.G.i06", frm="G21", to="G24", objective="Say which step finishes last, then retell the story.", check_by="G21", title="The whole story"),
]}
RETIRED, SHOTS_RETIRED = [], []
VCHECKS = {
  "G19": {"kind": "mcq", "card": "E06.01.03", "q": "q1", "options": ["The layers", "The tube", "The walls"], "answer": 1,
          "panel": "A gap stays open low in the back. Which step was unfinished?", "why": "The tail end is the tube's last part to shut. If it stays open low down, the result is spina bifida."},
  "G21": {"kind": "mcq", "card": "E07.05.01", "q": "q3", "options": ["Tube closes", "Sides meet", "Channels close"], "answer": 2,
          "panel": "Which of these comes last?", "why": "The tube shuts at about day 28, and the sides meet by the end of week 4. In week 5, the folds that will close the channels are only starting to grow."},
}

# Mary's pauses (respell.json). Words never change.
_P = """How does a flat disc become a body? [pause 400] This time, you tell the story
First, the disc's three layers. [pause 300] Can you name them
On top, [pause 200] the ectoderm
In the middle, [pause 200] the mesoderm
At the bottom, [pause 200] the endoderm
All three came from one sheet. [pause 400] How
Cells dived in through a groove, [pause 200] the primitive streak, [pause 300] and spread underneath
Some went in at its head end [pause 200] and became a rod: [pause 300] the notochord. [pause 400] What did it do
It sent signals. [pause 400] Above it, the top layer thickened into a plate: [pause 300] your future brain and spinal cord
Its edges rose, [pause 200] met first in the neck, [pause 300] and zipped into a tube
But that tube was growing fast. [pause 500] What does that do to a flat sheet
It bulges, [pause 200] then folds. [pause 400] Head and tail curl under, [pause 300] and the sides meet in front
The bottom layer is tucked inside: [pause 300] the gut. [pause 400] One gap stays for the umbilical cord: [pause 300] your navel
But where did the space around the gut come from
Small gaps had opened inside the middle layer. [pause 400] Folding closed the space in
But heart, lungs and gut shared one space. [pause 400] What swung the first wall into place
The head, [pause 200] as it curled under. [pause 300] It carried that wall below the heart: [pause 300] the septum transversum
But two channels still joined chest and belly. [pause 300] Folds closed them, [pause 200] muscle moved in: [pause 200] your diaphragm. [pause 400] What if a step isn't finished
Suppose a gap stays open, low in the back. [pause 400] Which step was it: [pause 300] the layers, [pause 300] the tube, [pause 300] or the walls
The tube. [pause 400] This is spina bifida
If muscle misses part of the diaphragm, [pause 300] belly organs can slip through the weak patch. [pause 400] Which step finishes last
Is it the tube closing, [pause 300] the sides meeting, [pause 300] or the channels closing
The channels. [pause 400] The other two finish around the end of week four
So, [pause 200] how does a flat disc become a body
One sheet became three layers. [pause 300] A rod's signal started a tube. [pause 300] The growing tube bent the body, [pause 300] and walls made rooms inside
You told it. [pause 400] But where does it all begin? [pause 300] That's season two
How does a flat disc become a body? [pause 400] Watch it happen in five steps
Week three. [pause 300] Cells dive in through a groove, [pause 300] and one sheet becomes three layers
Some cells form a rod. [pause 300] Its signal starts a tube above: [pause 300] your future brain and spinal cord
The brain grows, [pause 200] the tube lengthens, [pause 200] and the flat sheet bends. [pause 400] Head and tail curl under
The sides fold down and meet in front, [pause 300] with the gut tucked inside
A wall divides the space inside: [pause 200] chest and belly. [pause 500] That's how a disc becomes a body""".splitlines()
RESPELL = {re.sub(r'\[pause \d+\] ', '', x): x for x in _P}
