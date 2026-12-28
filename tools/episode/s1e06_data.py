# S1E06 Growth of the disc — the one source of the scripts and shot list (S1E06P, Bio · Episode · S1E06 script, 23 Dec 2026).
# EDIT: lines live here; build.py --episode S1E06 renders the JSON + script.md. Same shape as s1e05_data.py, spec 2.
# Facts: only E05.05.01 (on main) and E05.05.02, .03, .04. The newer ones came to main on 28 Dec 2026 (CK1):
# `draft_dep` marks each line whose words lean on their exact wording. Plain words that are not card facts: studio-docs/episodes/S1E06/table-read.md.

EPISODE, TITLE = "S1E06", "Growth of the disc"
WPM = 143  # planning rate, as S1E01; the table read adds an estimate in Mary's voice (D-138)
FLAG_OK = ("E05.05.03#f5", "E05.05.03#f7")  # teratoma frequency: the book's figure and the newer one, said together (D-030 b)

PROFILES = {
  "general": {"name": "General Lesson cut", "frame": "16:9 (1920×1080 master, 1280×720 ship)", "level": "General", "depth": "Tier A core + Tier C clinical",
              "type": "Puzzle, why a pear?", "length_target": [100, 190], "language": "English", "host": "Nani (H-a)"},
  "short": {"name": "9:16 Short", "frame": "9:16 (1080×1920 master, 720×1280 ship)", "level": "General / pre-med", "depth": "one idea",
            "type": "Short (6 × 8 s)", "length_target": [44, 60], "language": "English", "host": "Nani (H-a)"},
}

F = lambda c: (lambda *n: [f"E05.05.{c}#{i}" for i in n])
D1, D2, D3, D4 = F("01"), F("02"), F("03"), F("04")   # growth (on main) · going wrong · teratoma · left and right (drafts)

GENERAL = [
  dict(id="G01", seg="Open", shot="S01", text="Day fifteen: a round disc. Day eighteen: a pear, about six times longer. Why a pear?", facts=D1("f1", "f4"), hold=1.0, kind="question"),
  dict(id="G02", seg="Open", shot="S02", text="To answer that, meet two parts.", facts=[], hold=0.3, kind="primer"),
  dict(id="G03", seg="Open", shot="S02", text="The primitive streak: the groove where cells move in.", facts=D1("f2"), hold=0.5, kind="primer"),
  dict(id="G04", seg="Open", shot="S03", text="And the mesoderm: the middle of three layers.", facts=D2("f5"), hold=2.0, kind="primer"),
  # 1 — the shape
  dict(id="G05", seg="1 Why a pear?", shot="S04", text="Cells move in at the streak, and many stream towards the head end.", facts=D1("f2"), hold=0.5),
  dict(id="G06", seg="1 Why a pear?", shot="S05", text="So the head end grows most. The streak region stays about the same size.", facts=D1("f2"), hold=0.8),
  dict(id="G07", seg="1 Why a pear?", shot="S06", text="By day eighteen it's a pear: broad at the head end, narrow at the tail. But are both ends in step?", facts=D1("f1", "f4"), hold=1.5),
  # 2 — head first, and a sensitive week
  dict(id="G08", seg="2 Head end first", shot="S07", text="No. The head end starts forming its parts in mid-week three. The tail end keeps making layers until the end of week four.", facts=D1("f3", "f5", "m1"), hold=0.8),
  dict(id="G09", seg="2 Head end first", shot="S08", text="Cells for whole organs are being laid down, so early week three is sensitive to harm. Counted from the last period, that's about four weeks, often before a pregnancy is known.", facts=D2("f1", "f4", "m1"), hold=0.8, draft_dep=True),
  dict(id="G10", seg="2 Head end first", shot="S09", text="In animals, heavy alcohol at this stage destroys cells in the middle of the head end, so the front of the brain may not divide fully.", facts=D2("f2", "f3"), hold=0.8, draft_dep=True),
  dict(id="G11", seg="2 Head end first", shot="S10", text="At the tail end, mesoderm helps build the legs, lower spine and kidneys. Too little can affect them all. And the streak?", facts=D2("f5", "f6", "f8"), hold=1.5, draft_dep=True),
  # 3 — what the streak can leave behind
  dict(id="G12", seg="3 A leftover", shot="S11", text="Normally, the streak shrinks away after week four. Sometimes a few cells stay near the tailbone and form a tumour: a sacrococcygeal teratoma.", facts=D3("f1", "f2", "m1"), new=["sacrococcygeal teratoma"], hold=0.8, draft_dep=True),
  dict(id="G13", seg="3 A leftover", shot="S12", text="Those cells can still become almost any tissue, so it often holds tissue from all three layers.", facts=D3("f3"), hold=0.8, draft_dep=True),
  dict(id="G14", seg="3 A leftover", shot="S12", text="It's rare: one in thirty-seven thousand newborns in our book, more often in newer studies. But what about left and right?", facts=D3("f5", "f7"), hold=1.5, kind="flag-pointer", draft_dep=True),
  # 4 — left and right
  dict(id="G15", seg="4 Left and right", shot="S13", text="Imagine Meera: an adult with her heart on the right. Every organ is swapped, like a mirror image: situs inversus.", facts=D4("f2"), new=["situs inversus"], hold=0.8, draft_dep=True),
  dict(id="G16", seg="4 Left and right", shot="S13", text="It can happen when the embryo's left–right plan isn't set up as usual. Heart defects are only slightly more likely.", facts=D4("f15", "f3"), hold=0.8, draft_dep=True),
  dict(id="G17", seg="4 Left and right", shot="S14", text="If only some organs swap, or both sides match inside, it's heterotaxy, often with complex heart defects. Now, why the pear?", facts=D4("f4", "f5"), new=["heterotaxy"], hold=1.5, draft_dep=True),
  # Close — payoff, 2 Checks, teaser
  dict(id="G18", seg="Close", shot="S15", text="Because the head end grows most, and the tail end follows.", facts=D1("f2", "f3", "f5"), hold=1.2),
  dict(id="G19", seg="Close", shot="S16", text="Why is the head end broad: the tail shrinks, the disc folds, or cells stream forward?", facts=[], hold=4.0, kind="check", check="card E05.05.01 q2 (refutes m2; f2); chips 'Tail shrinks' / 'Disc folds' / 'Cells stream forward'"),
  dict(id="G19a", seg="Close", shot="S16", text="Cells stream forward and feed its growth.", facts=D1("f2"), hold=1.2, kind="reveal"),
  dict(id="G20", seg="Close", shot="S17", text="Now the heart is swapped, but the stomach isn't: heterotaxy, or situs inversus?", facts=[], hold=4.0, kind="check", check="after card E05.05.04 q1 (refutes m2; f2, f4); chips 'Heterotaxy' / 'Situs inversus'"),
  dict(id="G20a", seg="Close", shot="S17", text="Heterotaxy: only some are swapped.", facts=D4("f4", "m2"), hold=1.5, kind="reveal", draft_dep=True),
  dict(id="G21", seg="Close", shot="S18", text="Next: where do the placenta's blood vessels come from?", facts=[], hold=1.0, kind="teaser"),
]

SHORT = [
  dict(id="R01", seg="Ch1 hook", shot="SS1", text="In three days, this round embryo becomes a pear. Why?", facts=D1("f1", "f4"), hold=1.8, kind="question"),
  dict(id="R02", seg="Ch2", shot="SS2", title="TINY START", text="Around day fifteen it is nearly round, and about a fifth of a millimetre long.", facts=D1("f1", "f4"), hold=1.0),
  dict(id="R03", seg="Ch3", shot="SS3", title="CELLS MOVE IN", text="See this groove, the primitive streak? Cells move in here, and many stream towards the head end.", facts=D1("f2"), new=["primitive streak"], hold=0.8),
  dict(id="R04", seg="Ch4", shot="SS4", title="HEAD END GROWS", text="So the head end grows most, while the area around the groove stays about the same size.", facts=D1("f2", "m2"), hold=1.0),
  dict(id="R05", seg="Ch5", shot="SS5", title="A PEAR", text="By day eighteen it is about six times longer: broad at the head end, narrow at the tail end.", facts=D1("f1", "f4"), hold=1.0),
  dict(id="R06", seg="Ch6 payoff", shot="SS6", title="HEAD FIRST", text="Why a pear? The head end grows most, and the tail end follows.", facts=D1("f2", "f3", "f5"), hold=1.8),
  dict(id="R07", seg="End card", shot="SS7", text="Full episode in the app.", facts=[], hold=1.0, kind="endcard"),
]
SCRIPTS = {"general": GENERAL, "short": SHORT}

SD, SL = "sc-E00.01.02", "sc-E00.01.04"
def shot(id, kind, scene, day, view, what, labels, tag, needs=(), new="none", reuse=None, **k):
    return dict(id=id, kind=kind, scene=scene, day=day, view=view, what=what, labels=list(labels), tag=tag, needs=list(needs), new=new, **({"reuse": reuse} if reuse else {}), **k)
CL = dict(clinical=True)
MIR = "new: sc-S1E06-13 (mirrored-organs diagram)"
TER = "new: sc-S1E01-21 (caudal remnant diagram)"
SHOTS = [
  shot('S01', 'host+3D', 'host / ' + SD, '15→18', "frame 1: the day-15 disc and the day-18 pear side by side, one scale, one ruler, from the back; ring on the disc, then on the pear; then Nani on her own plate for 'Why a pear?'", 'The puzzle: a tiny round disc and a pear six times longer. Nani asks; no diagram beside her', [], 'Simplified', ['N1', 'N2'], 'host take; two discs at one scale', key='warm key, no tokens on screen with her'),
  shot("S02", "3D", SL, "17", "from the back (az 180, el 85), still", "Primer 1: the streak lit, rest dimmed", ["Primitive streak"], "Simplified", ["N3"], reuse="S1E05/S02"),
  shot("S03", "3D", SL, "17", "same camera, eases ≤ 15° down; top layer goes see-through", "Primer 2: the mesoderm lit between the other two layers; then both parts in place for the 2 s hold. The streak label carries over", ["Mesoderm", "Primitive streak"], "Simplified", ["N3"], reuse="S1E05/S04"),
  shot('S04', '3D', SD, '15→17', 'from the back, tilted (az 180, el 60), ruler in frame', 'The day-15 disc beside the 1 mm ruler; plain cells start to go in at the streak and stream forward under the top layer. The streak is still getting longer here, so nothing is said about its size', ['Primitive streak'], 'Exaggerated for clarity', ['N2', 'N4'], 'forward stream'),
  shot('S05', '3D', SD, '17→18', 'same camera, slow pull-back that keeps the ruler in frame', 'The stream goes on. The part ahead of the streak lengthens and widens; the streak region hardly changes', ['Head end', 'Streak region'], 'Exaggerated for clarity', ['N2', 'N4'], 'growth morph'),
  shot('S06', '3D', SD, '18', 'same camera, pull-back ends on the whole disc', "The pear, held: outline ring on 'broad', then on 'narrow'. The ruler shows it is now longer than 1 mm", ['Head end', 'Tail end'], 'Simplified', ['N2', 'N4'], 'none beyond S05'),
  shot('S07', '3D', SD, '18', "cut 1: close on the head end; cut 2, on 'The tail end': close on the tail end", "The two ends: the head end brightens on 'forming its parts'; at the tail end cells still go in at the streak on 'keeps making layers'. No parts are drawn", ['Head end', 'Tail end'], 'Exaggerated for clarity', ['N4', 'N5'], 'two ends lit in turn'),
  shot("S08", "3D", SL, "15", "from the back (az 180, el 60), slow push-in", "Calm wide view of the day-15 disc. No warning colours, no clock. The stamp stays 'Day 15'; the voice gives the pregnancy date", [], "Simplified", ["N6"], **CL),
  shot('S09', '3D', SL, '15', 'close on the front midline of the disc (az 180, el 60)', 'Replay the plain disc for 2 s, then ring the front midline; a few cells there fade out, softly. No brain, no face, no bottle or glass', ['Head end'], 'Simplified', ['N6', 'N7'], 'front-midline cells fade', **CL),
  shot('S10', '3D', SL, '17', 'tracks to the tail end, top layer see-through', "Normal mesoderm at the tail end; on 'Too little', a thinner sheet there. No child, legs, spine or kidneys drawn", ['Tail end', 'Mesoderm'], 'Exaggerated for clarity', ['N6', 'N8'], 'thinner tail-end mesoderm', **CL),
  shot("S11", "diagram", TER, None, "our own outline diagram, still", "The streak shrinks away on 'shrinks'; then one small remnant is left near the tailbone, ringed. No newborn's face, no photo-like tumour", ["Sacrococcygeal teratoma"], "Simplified", ["N9"], "shrink step before the S21 picture", "S1E01/S21", **CL),
  shot("S12", "diagram", TER, None, "same diagram, push-in to the remnant", "The remnant shows the three layer colours, each with its pattern. On 'rare', pull back to the plain outline; no number on screen", [], "Simplified", ["N9"], "three layer patterns inside the remnant", "S1E01/S21", **CL),
  shot('S13', 'diagram', MIR, 'adult', 'front view of a plain adult torso outline, still; the usual layout first, then the mirrored one', "Usual layout for 1 s, on the name, before the heart is mentioned. Heart, lungs and stomach flip together by 'heart on the right': the heart is ringed and 'Meera's right' lights. Ring off on 'Every organ'", ['Situs inversus'], 'Simplified', ['N10', 'N11', 'N12'], 'mirrored-organs diagram', **CL),
  shot('S14', 'diagram', MIR + ' → sc-E00.01.02 day 18', 'adult → 18', 'same outline, no longer Meera; ends on a cut to the still day-18 pear', "One example of a mixed layout: heart on the person's right, stomach on the left, two right lungs, ringed on 'both sides match inside'. It holds to the end of the heart line. On 'why the pear?', cut to the still day-18 pear from S06 with its stamp and scale, clinical tag off; the idea pause lands there", ['Heterotaxy'], 'Simplified', ['N2', 'N10', 'N11', 'N12'], 'mixed layout', **CL),
  shot('S15', '3D', SD, '15→18', 'as S06, whole growth in one take', "Payoff: the disc grows from round to pear once more. The head end brightens on 'grows most', the tail end on 'follows'", ['Head end', 'Tail end'], 'Exaggerated for clarity', ['N2', 'N4'], 'S05 + S06 as one move'),
  shot('S16', 'check', SD, '18', 'from the back, tilted (az 180, el 60), still', 'Check 1: the pear with the tail label and the moving cells off. On the reveal, cells stream forward from the streak', ['Head end'], 'Exaggerated for clarity', ['N4'], 'none beyond S05'),
  shot('S17', 'check', MIR, 'adult', 'front view, one plain outline, still', "Check 2: heart on the person's right, stomach on the person's left; no lungs drawn, no name. On the reveal, 'Heterotaxy' lands beside it", ['Heterotaxy'], 'Simplified', ['N10', 'N11'], 'mixed layout, heart and stomach only', **CL),
  shot("S18", "host", "host", None, "to camera", "Teaser: Nani asks. No props, no diagram, no food", [], None, ["N1"], "host take", "S1E01/S24", key="warm key"),
  shot('SS1', 'host+3D', 'host / ' + SD, '15→18', "frame 1: tiny day-15 disc and day-18 pear together, one scale, ring on the disc → pear alone, same scale → Nani on 'Why?' (3 cuts, none over 3 s)", 'Hook: both shapes and the first caption at 0 s, so it works muted', [], 'Simplified', ['N1', 'N2'], 'as S01'),
  shot('SS2', '3D', SD, '15', 'whole disc → ruler → close on the outline (3 cuts, none over 3 s)', 'The tiny round disc beside the 1 mm ruler', [], 'Simplified', ['N2'], 'none', 'S1E06/S04'),
  shot('SS3', '3D', SD, '15→17', 'close on the streak → cells going in → stream to the head end (3 cuts, none over 3 s)', 'Cells go in at the streak and stream forward', ['Primitive streak'], 'Exaggerated for clarity', ['N4'], 'as S05'),
  shot('SS4', '3D', SD, '17→18', 'head end widening → streak region → whole disc (3 cuts, none over 3 s)', 'The head end grows; the streak region hardly changes', ['Head end'], 'Exaggerated for clarity', ['N4'], 'as S05, S06'),
  shot('SS5', '3D', SD, '18', 'whole pear with the ruler → outline → head end → tail end (4 cuts, none over 3 s)', 'The pear beside the 1 mm ruler', ['Head end', 'Tail end'], 'Simplified', ['N2'], 'as S06'),
  shot('SS6', '3D', SD, '15→18', 'round to pear in one move → head end lit → tail end, cells still going in → 1.8 s hold (4 cuts, none over 3 s)', 'The answer: the head end grows most, the tail end follows with cells still going in', [], 'Exaggerated for clarity', ['N4', 'N5'], 'as S07, S15'),
  shot("SS7", "endcard", "end card", None, "—", "'Full episode in the app' + chip 'Growth · Part 6'; backdrop = the SS6 frame", [], "Exaggerated for clarity", (), "none", "S1E01/SS7"),
]

NEEDS = {
  "N1": "Host takes: Nani asks G01's question, the Short's 'Why?' and the teaser (S18), in both cameras. Same rig as S1E01. Step: S1E06V.",
  "N2": "Scale is the point here. Day 15 (≈0.2 mm) and day 18 (≈1.25 mm) share one scale and one ruler wherever they are compared (S01, SS1, S04–S06, S14, S15). At that scale the day-15 disc is small: use the ruler, a ring and a held frame, never a silent zoom. If the camera moves in, the ruler grows with it. sc-E00.01.02 widens the streak on day 18 (streak_scale 2.5): set it to 1 for S01, S05–S07, S14–S16, SS1 and SS4–SS6. Layer thickness is not to scale: say so in the description. Step: S1E06V animatic (G-Sci, G-Art).",
  "N3": "Primer on day 17, when all three layers are there. Streak and mesoderm must both read at 210 px high. Step: S1E06V animatic (G-Art).",
  "N4": "NEW · growth morph. Length added ahead of the streak by cells streaming forward; the streak region keeps about its real size. G06 says 'about the same size' only over day 17→18. Before that the scene's streak still lengthens (about 0.05 mm on day 15, 0.18 on day 17, 0.23 on day 18), so measure its drawn length on the stills. Never a stretch of the whole sheet, and never one even zoom (that is wrong idea m2). Real growth is gradual; the 17→18 jump comes from two book sources (scene disclaimer). Cells drawn larger than life. Step: S1E06V (G-Sci on stills of S05, S06, S15).",
  "N5": "Head end 'forming its parts' is a soft brightening only. Do not draw a neural plate, folds or somites: the scene leaves them out and no line names them. The stamp stays day 18; the voice says 'until the end of week four'. Step: S1E06V (G-Sci).",
  "N6": "Clinical slot, humane (D6, playbook §8.5): 'Clinical link' tag top-left; same calm light and music level as the rest; no red, no alarm sound, no blame. Nothing that points at a mother: no bottle, glass, test strip or calendar. Step: S1E06V + S1E06R.",
  "N7": "S09 shows an animal-study finding on our human disc. Say so in the description, and keep the picture to 'a few cells fade in the middle of the head end'. No dose, no species, no face. Step: S1E06V (G-Sci on stills).",
  "N8": "S10: thinner mesoderm at the tail end only, at the real place, both sides. Not a hole, not a missing tail end. Step: S1E06V (G-Sci on stills).",
  "N9": "Teratoma diagram: start from S1E01 S21. Add the shrinking streak before it and the three layer patterns inside the remnant. The picture shows the book's answer (leftover streak cells); germ cells are not drawn or named. If owner pick 4d (research pack §5) becomes 'thought to', re-check G12, G13, S11 and S12. Step: S1E06V.",
  "N10": "NEW · mirrored-organs diagram, sc-S1E06-13. Our own drawing, 2D, one plain adult outline, three layouts from the same organ shapes: usual · all mirrored · mixed (heart right, stomach left, two right lungs, as card E05.05.04 Check q1). Draw only heart, two lungs and stomach. No liver, spleen or gut: the four cards give no side for them. Organs in --g-ctx greys with one accent ring; no germ-layer colours. Step: S1E06V.",
  "N11": "Sides: a front view shows the person's right on the viewer's left. Mark 'Meera's right' and 'Meera's left' on S13 for the whole shot; on S14 and S17 use 'Right' and 'Left' in the same places. These are orientation marks, like the axes, not labels (so MM7 does not apply). In the usual layout the heart lies to the person's left. The clearest line in the diagram's G-Sci check: left and right are never swapped by a flipped image file. Step: S1E06V (G-Sci on stills).",
  "N12": "Citation gap for the picture, not for the voice: the usual side of heart and stomach, and how the two lungs normally differ, rest only on card E05.05.04 Check q1. Add a book section (Ch 13, 14 or 15) to the scene's facts before stills. Step: S1E06V start check.",
  "N13": "Description of both cuts: sizes are approximate and sources differ. General only: the alcohol finding comes from animal studies; Meera is an invented case; layer thickness is not to scale; newer studies put the teratoma at about 1 in 14,000 to 1 in 33,000 births; this video is not medical advice, so questions about a pregnancy, alcohol or a medicine go to a doctor. Step: S1E06R.",
  "N14": "Closed: E05.05.02, .03 and .04 on main since 28 Dec 2026, CK1; compared with the drafts there, no spoken word changed.",
}

PRONUN = [
  ("primitive streak", "PRIM-ih-tiv STREEK", "ˈpɹɪmɪtɪv stɹiːk"), ("mesoderm", "MEZ-oh-derm", "ˈmɛzəˌdɜɹm"), 
  ("sacrococcygeal", "SAY-kroh-kok-SIJ-ee-ul", "ˌseɪkɹoʊkɑkˈsɪdʒiəl"), ("teratoma", "tair-uh-TOH-muh", "ˌtɛɹəˈtoʊmə"),
  ("situs inversus", "SY-tus in-VER-sus", "ˈsaɪtəs ɪnˈvɜɹsəs"), ("heterotaxy", "HET-er-oh-TAK-see", "ˈhɛtəɹoʊˌtæksi"), ("Meera", "MEE-ruh", "ˈmiːɹə"),
]
LEXICON = ["primitive streak", "primitive node", "mesoderm", "ectoderm", "endoderm", "epiblast", "hypoblast", "holoprosencephaly", "caudal dysgenesis", "sirenomelia", "teratogen",
  "sacrococcygeal teratoma", "teratoma", "pluripotent", "situs inversus", "heterotaxy", "isomerism", "laterality", "gastrulation", "germ layer", "cranial", "caudal", "neural"]
KNOWN = {"general": [], "short": []}

SPEC = 2
CORE = ["E05.05.01", "E05.05.02", "E05.05.03", "E05.05.04"]
REVIEW = {"general": {"primitive streak": "E00.01.01", "mesoderm": "E00.01.04"}, "short": {}}
PRIMER = {"general": {"parts": [
    {"term": "primitive streak", "line": "G03", "card": "E00.01.01", "token": "ctx, lit", "view": "day 17, still"},
    {"term": "mesoderm", "line": "G04", "card": "E00.01.04", "token": "meso", "view": "day 17, ≤ 15° ease; then both parts in place"}], "hold": 2.0, "target_s": 15}}
IDEAS = {"general": [
    dict(id="S1E06.G.i01", frm="G01", to="G07", objective="Explain why the disc turns from round to pear-shaped in week three.", check_by="G19", title="Why a pear?", next_q="Are both ends in step?"),
    dict(id="S1E06.G.i02", frm="G08", to="G11", objective="Explain why harm early in week three can affect different parts of the body.", check_by="E05.05.02", title="Why timing matters", next_q="And the streak?"),
    dict(id="S1E06.G.i03", frm="G12", to="G14", objective="Explain why a tumour from leftover streak cells can hold many kinds of tissue.", check_by="E05.05.03", title="What stays behind", next_q="What about left and right?"),
    dict(id="S1E06.G.i04", frm="G15", to="G17", objective="Tell a full mirror image from a mixed layout of the organs.", check_by="G20", title="Left and right swapped", next_q="Now, why the pear?"),
    dict(id="S1E06.G.i05", frm="G18", to="G21", objective="Say how growth and timing differ between the head end and the tail end.", check_by="E05.05.01", title="Back to our question"),
]}
RETIRED, SHOTS_RETIRED = [], []
VCHECKS = {
  "G19": {"kind": "mcq", "card": "E05.05.01", "q": "q2", "options": ["Tail shrinks", "Disc folds", "Cells stream forward"], "answer": 2,
          "panel": "Why is the head end of the disc broad by day 18?", "why": "Cells stream forward from the streak, so the head end grows most. The streak region stays about the same size."},
  "G20": {"kind": "mcq", "card": "E05.05.04", "q": "q1", "options": ["Heterotaxy", "Situs inversus"], "answer": 0,
          "panel": "The heart is swapped, the stomach isn't. Which is it?", "why": "In situs inversus every organ is swapped. Here only some are, so the layout is mixed: heterotaxy."},
}
# Pauses for Mary (respell.json). The words never change.
PAUSES = {
  "G05": "Cells move in at the streak, [pause 300] and many stream [pause 200] towards the head end.",
  "G01": "Day fifteen: [pause 200] a round disc. [pause 400] Day eighteen: [pause 200] a pear, about six times longer. [pause 400] Why a pear?",
  "G02": "To answer that, [pause 200] meet two parts.",
  "G03": "The primitive streak: [pause 300] the groove where cells move in.",
  "G04": "And the mesoderm: [pause 300] the middle of three layers.",
  "G06": "So the head end [pause 200] grows most. [pause 400] The streak region [pause 200] stays about the same size.",
  "G07": "By day eighteen it's a pear: [pause 200] broad at the head end, [pause 200] narrow at the tail. [pause 400] But are both ends in step?",
  "G08": "No. [pause 400] The head end starts forming its parts in mid-week three. [pause 300] The tail end keeps making layers until the end of week four.",
  "G09": "Cells for whole organs are being laid down, so early week three is sensitive to harm. [pause 300] Counted from the last period, that's about four weeks, [pause 200] often before a pregnancy is known.",
  "G10": "In animals, [pause 200] heavy alcohol at this stage destroys cells in the middle of the head end, [pause 200] so the front of the brain may not divide fully.",
  "G11": "At the tail end, [pause 200] mesoderm helps build the legs, lower spine and kidneys. [pause 200] Too little can affect them all. [pause 400] And the streak?",
  "G12": "Normally, the streak shrinks away after week four. [pause 300] Sometimes a few cells stay near the tailbone and form a tumour: [pause 300] a sacrococcygeal teratoma.",
  "G13": "Those cells can still become almost any tissue, [pause 200] so it often holds tissue from all three layers.",
  "G14": "It's rare: [pause 200] one in thirty-seven thousand newborns in our book, [pause 200] more often in newer studies. [pause 400] But what about left and right?",
  "G15": "Imagine Meera: [pause 200] an adult with her heart on the right. [pause 200] Every organ is swapped, like a mirror image: [pause 300] situs inversus.",
  "G16": "It can happen when the embryo's left–right plan isn't set up as usual. [pause 300] Heart defects are only slightly more likely.",
  "G17": "If only some organs swap, or both sides match inside, [pause 200] it's heterotaxy, [pause 200] often with complex heart defects. [pause 600] Now, why the pear?",
  "G18": "Because the head end grows most, [pause 500] and the tail end follows.",
  "G19": "Why is the head end broad: [pause 300] the tail shrinks, [pause 200] the disc folds, [pause 200] or cells stream forward?",
  "G19a": "Cells stream forward [pause 200] and feed its growth.",
  "G20": "Now the heart is swapped, but the stomach isn't: [pause 300] heterotaxy, [pause 200] or situs inversus?",
  "G20a": "Heterotaxy: [pause 200] only some are swapped.",
  "G21": "Next: [pause 400] where do the placenta's blood vessels come from?",
  "R01": "In three days, [pause 200] this round embryo becomes a pear. [pause 400] Why?",
  "R02": "Around day fifteen it is nearly round, [pause 200] and about a fifth of a millimetre long.",
  "R03": "See this groove, [pause 200] the primitive streak? [pause 400] Cells move in here, [pause 200] and many stream towards the head end.",
  "R04": "So the head end grows most, [pause 300] while the area around the groove [pause 200] stays about the same size.",
  "R05": "By day eighteen it is about six times longer: [pause 300] broad at the head end, [pause 300] narrow at the tail end.",
  "R06": "Why a pear? [pause 400] The head end grows most, [pause 300] and the tail end follows.",
}
