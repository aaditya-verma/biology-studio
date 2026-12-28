# S1E10 Neural crest derivatives — the one source of the scripts and shot list (S1E10P, Bio · Episode · S1E10 script, 23 Dec 2026).
# EDIT: lines live here; build.py --episode S1E10 renders the JSON + script.md. Same shape as s1e06_data.py, spec 2.
# Facts: only E06.01.03 (on main) and E06.01.05, .07. The newer ones came to main on 28 Dec 2026 (CK1):
# `draft_dep` marks each line whose words lean on their exact wording. `scene_refs` = rows B1-B7 of claude/drafts/v5-scene-facts-draft.md (S-B).
# Primer: the voice names three parts; 'neural tube' has no glossary term yet, so PRIMER lists two (N13).
# Plain words that are not card facts: studio-docs/episodes/S1E10/table-read.md.

EPISODE, TITLE = "S1E10", "Neural crest derivatives"
WPM = 143  # planning rate, as S1E01; the table read adds an estimate in Mary's voice (D-138)
FLAG_OK = ()  # no ⚑ fact is spoken

PROFILES = {
  "general": {"name": "General Lesson cut", "frame": "16:9 (1920×1080 master, 1280×720 ship)", "level": "General", "depth": "Tier A + Tier B core, Tier C clinical",
              "type": "Puzzle, what came from one seam?", "length_target": [100, 190], "language": "English", "host": "Nani (H-a)"},
  "short": {"name": "9:16 Short", "frame": "9:16 (1080×1920 master, 720×1280 ship)", "level": "General / pre-med", "depth": "one idea",
            "type": "Short (6 × 8 s)", "length_target": [44, 60], "language": "English", "host": "Nani (H-a)"},
}

F = lambda c: (lambda *n: [f"E06.01.{c}#{i}" for i in n])
N3, C5, T7 = F("03"), F("05"), F("07")   # neuropores close (on main) · what crest builds · open tube (drafts)
DD = dict(draft_dep=True)

GENERAL = [
  dict(id="G01", seg="Open", shot="S01", text="In week four, a seam closed along your back. Bones of your face began at its edges. What else came from it?", facts=C5("f1", "f2") + N3("f1", "f2"), scene_refs=["B3", "B6"], hold=1.0, kind="question", **DD),
  dict(id="G02", seg="Open", shot="S02", text="To answer that, meet three parts.", facts=[], hold=0.3, kind="primer"),
  dict(id="G03", seg="Open", shot="S02", text="The ectoderm: the embryo's top layer. The neural tube, made from it.", facts=C5("f1"), scene_refs=["B1", "B3"], new=["neural tube"], hold=0.8, kind="primer", **DD),
  dict(id="G04", seg="Open", shot="S03", text="And the neuropores: its two open ends.", facts=N3("f1", "f2"), scene_refs=["B3"], new=["neuropores"], hold=2.0, kind="primer"),
  # 1 — where they start
  dict(id="G05", seg="1 The travellers", shot="S04", text="The tube starts as two raised edges. They join first in the neck; the seam zips both ways.", facts=N3("m1") + C5("f1"), scene_refs=["B2", "B3"], hold=0.8, **DD),
  dict(id="G06", seg="1 The travellers", shot="S05", text="Along those edges, some top-layer cells break free and spread. These are neural crest cells.", facts=C5("f1"), scene_refs=["B6"], new=["neural crest cells"], hold=0.8, **DD),
  dict(id="G07", seg="1 The travellers", shot="S06", text="The cells leave the seam. Where do they go?", facts=C5("f1"), scene_refs=["B7"], hold=1.5, **DD),
  # 2 — what they build
  dict(id="G08", seg="2 What they build", shot="S07", text="In the head, crest cells help build face and skull bones.", facts=C5("f2"), hold=0.6, **DD),
  dict(id="G09", seg="2 What they build", shot="S07", text="Bone doesn't always come from the embryo's middle layer. These cells came from the top.", facts=C5("m1", "f1"), hold=0.8, **DD),
  dict(id="G10", seg="2 What they build", shot="S08", text="In the skin, they become pigment cells. In the gut wall, nerve cells. Elsewhere, they wrap nerves.", facts=C5("f3", "f6", "f7"), hold=0.8, **DD),
  dict(id="G11", seg="2 What they build", shot="S09", text="They also form the core of the adrenal gland, and help divide the heart's outlet in two.", facts=C5("f4", "f8"), hold=1.2, **DD),
  dict(id="G12", seg="2 What they build", shot="S10", text="But was that seam fully shut?", facts=N3("f1", "f2"), hold=1.5),
  # 3 — the seam must shut
  dict(id="G13", seg="3 The seam shuts", shot="S11", text="Not at first: the tube's neuropores were open. The head end closed at about day twenty-five, the tail end at about day twenty-eight.", facts=N3("f1", "f2"), scene_refs=["B4", "B5", "B6"], hold=0.8),
  dict(id="G14", seg="3 The seam shuts", shot="S12", text="Now the tube is sealed. Its broad head end is the future brain; the narrow part, the future spinal cord.", facts=N3("f2", "f3"), scene_refs=["B6"], hold=0.8),
  dict(id="G15", seg="3 The seam shuts", shot="S12", text="Counted from the last period, that's about six weeks, often before pregnancy is known. What if part stays open?", facts=N3("f7"), scene_refs=["B6"], hold=1.5),
  # 4 — if part of it stays open (one calm clinical slot)
  dict(id="G16", seg="4 If it stays open", shot="S13", text="What happens depends on where. An open head end leads to anencephaly: most of the brain never forms. Babies cannot survive it.", facts=T7("f1", "f2", "f3"), new=["anencephaly"], hold=1.5, **DD),
  dict(id="G17", seg="4 If it stays open", shot="S14", text="A gap lower down is spina bifida, most often in the lower back. Its effect on movement and feeling varies.", facts=T7("f4", "f5", "f6"), new=["spina bifida"], hold=1.0, **DD),
  dict(id="G18", seg="4 If it stays open", shot="S15", text="Folic acid, a vitamin, started before pregnancy, prevents many such defects, not all. Follow your doctor's advice. When the seam closes, what comes from it?", facts=T7("f7", "f14") + N3("f7"), hold=1.5, **DD),
  # Close — payoff, 2 Checks, teaser
  dict(id="G19", seg="Close", shot="S16", text="Neural crest cells left the seam and helped build your face, skin colour and gut nerves. The closed tube became your brain and spinal cord.", facts=C5("f1", "f2", "f3", "f6") + N3("f3"), hold=1.5, **DD),
  dict(id="G20", seg="Close", shot="S17", text="The head end is closed, but a gap stays open in the mid-back. Anencephaly, or spina bifida?", facts=[], hold=4.0, kind="check", check="after card E06.01.07 q1, gap moved to the mid-back (f4); chips 'Anencephaly' / 'Spina bifida'"),
  dict(id="G20a", seg="Close", shot="S17", text="Spina bifida. It's below the head.", facts=T7("f4"), hold=1.2, kind="reveal", **DD),
  dict(id="G21", seg="Close", shot="S18", text="Which came from the tube itself: gut nerve cells, spinal cord, or cells that wrap nerves?", facts=[], hold=4.0, kind="check", check="own options (E06.01.03 f3, r3; E06.01.05 f6, f7); chips 'Gut nerve cells' / 'Spinal cord' / 'Nerve-wrapping cells'"),
  dict(id="G21a", seg="Close", shot="S18", text="The spinal cord. Crest cells built the others.", facts=N3("f3") + C5("f6", "f7"), hold=1.5, kind="reveal", **DD),
  dict(id="G22", seg="Close", shot="S19", text="Next: where did your arm bones and muscles begin?", facts=[], hold=1.0, kind="teaser"),
]

SHORT = [
  dict(id="R01", seg="Ch1 hook", shot="SS1", title="WHAT LINKS THESE?", text="Face bones, skin colour, nerve cells in your gut. What do they share?", facts=C5("f2", "f3", "f6"), hold=1.0, kind="question", **DD),
  dict(id="R02", seg="Ch2", shot="SS2", title="TWO EDGES MEET", text="Go back to week four. Two raised edges meet along the embryo's back and zip into a tube.", scene_refs=["B2", "B3", "B6"], facts=N3("m1", "f2") + C5("f1"), hold=1.0, **DD),
  dict(id="R03", seg="Ch3", shot="SS3", title="SOME CELLS LEAVE", text="Some cells along those edges break free and travel. These are neural crest cells.", facts=C5("f1"), scene_refs=["B6"], new=["neural crest cells"], hold=1.3, **DD),
  dict(id="R04", seg="Ch4", shot="SS4", title="FACE AND SKIN", text="In the head, they help build face and skull bones. In the skin, they become pigment cells.", facts=C5("f2", "f3"), hold=0.8, **DD),
  dict(id="R05", seg="Ch5", shot="SS5", title="INTO THE GUT", text="And in the gut wall, they become its own nerve cells.", facts=C5("f6"), hold=1.5, **DD),
  dict(id="R06", seg="Ch6 payoff", shot="SS6", title="ONE STARTING LINE", text="So what do they share? They all began with cells that left the edges of one forming tube.", facts=C5("f1", "f2", "f3", "f6"), hold=1.5, **DD),
  dict(id="R07", seg="End card", shot="SS7", text="Full episode in the app.", facts=[], hold=1.0, kind="endcard"),
]
SCRIPTS = {"general": GENERAL, "short": SHORT}

NT = "new: sc-E06.01.02 (V5c, not built yet)"
MAP = "new: sc-S1E10-07 (crest map diagram)"
OPEN = "new: sc-S1E10-13 (open-tube states of sc-E06.01.02)"
def shot(id, kind, scene, day, view, what, labels, tag, needs=(), new="none", reuse=None, **k):
    return dict(id=id, kind=kind, scene=scene, day=day, view=view, what=what, labels=list(labels), tag=tag, needs=list(needs), new=new, **({"reuse": reuse} if reuse else {}), **k)
CL = dict(clinical=True)
SHOTS = [
  shot("S01", "host+3D", NT, "22→28", "the back from above, head end up, slow push-in; cut to Nani on 'What else'", "Frame 1: the seam zipping shut along the back, ringed. Then Nani asks to camera, on her own plate, no diagram beside her", [], "Time compressed", ["N1", "N2", "N3"], "host take", rows=["B3", "B4", "B5", "B6"], key="warm key, no tokens on screen with her"),
  shot("S02", "3D", NT, "22", "from the back, tilted, still", "Primer 1 and 2: the top layer lights first, the rest dimmed; then the tube made from it, joined at the neck and open at both ends", ["Ectoderm", "Neural tube"], "Simplified", ["N2", "N4", "N13"], rows=["B3"]),
  shot("S03", "3D", NT, "22", "same camera, still", "Primer 3: both open ends outlined together as one ring pair, then all three parts in place for the 2 s hold", ["Neuropores"], "Simplified", ["N2", "N4"], rows=["B3"]),
  shot("S04", "3D", NT, "20→22", "from the back; starts close on the neck, one slow pull-back", "Two raised edges with a groove between. They touch in the neck region on 'join first'; the join then runs towards the head and towards the tail, and stays in frame", [], "Time compressed", ["N2", "N3"], rows=["B2", "B3"]),
  shot("S05", "3D", NT, "20, then 28→30", "trunk level, three-quarter view of the top of the tube, cut across", "First the day-20 edges for 1 s, edge line lit, stamp on day 20; then the closed trunk tube. Crest cells, in their own colour and pattern, come off the top line where the edges met. The label stays up into S06", ["Neural crest cells"], "Exaggerated for clarity", ["N2", "N5"], "crest cells leaving", rows=["B2", "B6"]),
  shot("S06", "3D", NT, "30", "same camera, pull-back", "The two trunk routes: one under the skin, one through the front half of each somite. Neither is named", ["Neural crest cells"], "Exaggerated for clarity", ["N2", "N5"], "crest routes", rows=["B7"]),
  shot("S07", "diagram", MAP, "adult", "plain adult outline, front view; push-in to the head", "Face bones light in the crest colour and pattern; the skull lights only in the parts cited at N7, the rest stays grey. On 'the top', a small inset of S04's raised edges returns, head end, edge line lit in the crest colour. No cells shown leaving", ["Face and skull"], "Simplified", ["N6", "N7"], "crest map diagram"),
  shot("S08", "diagram", MAP, "adult", "same outline; one light at a time, in the order of the voice", "Pigment cells in a patch of skin; dots in the gut wall, its lining grey; then the wrapping along a few nerves", ["Pigment cells", "Nerve cells"], "Simplified", ["N6", "N7"], "crest map diagram"),
  shot("S09", "diagram", MAP, "adult", "same outline, slow move from gland to heart", "The core of the adrenal gland lights, then the wall in the heart's outlet. In the hold after 'in two', every place the cells reached lights together, calm", ["Adrenal gland", "Heart's outlet"], "Simplified", ["N6", "N7"], "crest map diagram"),
  shot("S10", "3D", NT, "30→24", "whole tube from the back, still", "Opens on the tube on 'But': the day stamp visibly rewinds from 30 to 24 and the ends open again. The crest cells go as the stamp rewinds; none are drawn at day 24. The pause lands on day 24", [], "Time compressed", ["N2", "N3", "N5"], rows=["B4", "B7"]),
  shot("S11", "3D", NT, "24→28", "from the back; the head end for day 25, then tilt down to the tail end for day 28", "Both openings ringed as one pair on 'neuropores'. Each closes as it is named; the stamp runs with the voice", ["Neuropores", "Head end", "Tail end"], "Time compressed", ["N2", "N3"], rows=["B4", "B5", "B6"]),
  shot("S12", "3D", NT, "28", "whole closed tube, from the back: still for G14; in G15 one slow drift to the head end", "The sealed tube. The broad head part lights on 'brain', the narrow part on 'spinal cord'. The drift lands on the head end on 'What if'. No calendar, no test strip", ["Future brain", "Future spinal cord"], "Simplified", ["N2", "N8"], rows=["B6"]),
  shot("S13", "3D", OPEN, "28", "from the back, close to the head end", "Replay the head end closing for 2 s, then the same view with it still open, softly ringed: one opening only. Only the tube: no baby, no face, no brain", ["Anencephaly"], "Simplified", ["N2", "N8", "N9"], "head end stays open", clinical=True),
  shot("S14", "3D", OPEN, "28", "same camera family, slides down to the lower back", "Head end closed; the tail opening never finished shutting, which leaves a short gap low in the back, softly ringed. No child, no wheelchair, no wound", ["Spina bifida"], "Simplified", ["N2", "N8", "N9"], "low gap", clinical=True),
  shot("S15", "3D", NT, "28", "same camera, pull-back", "Back to normal: the closed tube, whole and calm. No tablet, no packet, no dose on screen. In the long pause the clinical tag leaves; on 'when the seam closes' the seam line glows softly end to end", [], "Simplified", ["N2", "N8"], rows=["B6"]),
  shot("S16", "3D+diagram", MAP + " + sc-E06.01.02 day 28", "28 → adult", "the tube, then a match dissolve to the adult outline", "Payoff: face, skin and gut light on the outline as they are named; then brain and spinal cord light in the closed tube's colour, down the midline", ["Brain", "Spinal cord"], "Simplified", ["N2", "N6", "N7"], "both origins on one map"),
  shot("S17", "3D", OPEN, "28", "from the back, whole tube, still", "Check 1: head end closed, one short gap in the mid-back, no name shown. On the reveal, the name lands beside the gap (label cue: G20a only)", ["Spina bifida"], "Simplified", ["N2", "N8", "N9"], "gap in the mid-back", clinical=True),
  shot("S18", "diagram", MAP, "adult", "same outline as S16, still", "Check 2: the outline with nothing lit. On the reveal, the spinal cord lights in the closed tube's colour, then gut wall and nerve wrapping in the crest colour (label cue: G21a only)", ["Spinal cord"], "Simplified", ["N6", "N7"], "none beyond S16"),
  shot("S19", "host", "host", None, "to camera", "Teaser: Nani asks. No props, no diagram, she does not point at her own arm", [], None, ["N1"], "host take", "S1E01/S24"),
  shot("SS1", "diagram+host", MAP, "adult", "all three places → face → skin → gut → Nani on 'What do they share' (5 cuts, none over 3 s)", "Hook: frame 1 is one adult outline with face, skin and gut lit together, the title and the first caption at 0 s, so it works muted", [], "Simplified", ["N1", "N6", "N7"], "as S07, S08"),
  shot("SS2", "3D", NT, "20→28", "two raised edges → neck join and zip towards the head → zip towards the tail (3 cuts, none over 3 s)", "The two raised edges meet and close into a tube", [], "Time compressed", ["N2", "N3"], "as S04, S11", rows=["B2", "B3", "B4", "B5", "B6"]),
  shot("SS3", "3D", NT, "28→30", "top of the closed trunk tube → cells leaving → cells spreading (3 cuts, none over 3 s)", "Crest cells leave the line where the edges met", ["Neural crest cells"], "Exaggerated for clarity", ["N2", "N5"], "as S05, S06", rows=["B6", "B7"]),
  shot("SS4", "diagram", MAP, "adult", "head → face and part of the skull → skin patch (3 cuts, none over 3 s)", "Face bones and the cited skull parts light, then pigment cells in the skin", ["Pigment cells"], "Simplified", ["N6", "N7"], "as S07, S08"),
  shot("SS5", "diagram", MAP, "adult", "whole outline → gut → dots in the gut wall (3 cuts, none over 3 s)", "Nerve cells light as dots in the gut wall; the gut's lining stays grey", ["Nerve cells"], "Simplified", ["N6", "N7"], "as S08"),
  shot("SS6", "diagram+3D", MAP + " → sc-E06.01.02 day 20", "adult → 20", "all three places → the raised edges, whole length → edge line lit, then a 1.5 s hold (3 cuts, none over 3 s before the hold)", "The answer: all three lights, then the raised edges they came from, edge line lit in the crest colour. No cells shown leaving", [], "Simplified", ["N2", "N6"], "as S04, S16", rows=["B2"]),
  shot("SS7", "end card", "end card", None, "—", "'Full episode in the app' + chip 'Neural crest · Part 10'; backdrop = the SS6 frame", [], "Simplified", reuse="S1E01/SS7"),
]

NEEDS = {
  "N1": "Host takes: Nani asks G01's last sentence, the Short's 'What do they share?' and the teaser (S19), in both cameras. Same rig as S1E01. Step: S1E10V.",
  "N2": "Every tube shot needs sc-E06.01.02 (V5c, not built). Use its days 20, 22, 24, 25, 28 and 30, its sizes, and its line 'body curling not shown'. On this episode's tube shots the stamp reads 'Day N after fertilization': the voice gives a second clock in G15. Day 28 is CS12 in the facts draft and CS13 in the trunk scene: take V5c's one answer. S1E09's Blender tube is the model to reuse. Step: V5c, then S1E10V.",
  "N3": "Closure follows D-079 (d): the first join is in the neck region and runs both ways; the forebrain site appears at day 24, only from 14 somite pairs, and runs backwards only. The voice does not mention that second site, so it gets no label here; the description does. Never draw the mouse's extra sites. Days are the book's: 25 and 28. Larsen's 24 and 26 is a dossier note, not on screen. Step: S1E10V (G-Sci on stills of S04, S11, SS2).",
  "N4": "Primer on day 22: the tube, the top layer beside it and both open ends must read at 210 px high. The two rings of S03 count as one signal, on and off together. Step: S1E10V animatic (G-Art).",
  "N5": "NEW · crest cells leaving. Show the trunk after closure (rows B6, B7), never cells leaving an open trunk. Head crest leaves earlier (card E06.01.04, S1E09), so no head cells are drawn leaving, and a trunk picture never stands beside the face. Cells larger than life. Crest colour --g-crest with its pattern. Step: V5c or S1E10V (G-Sci on stills of S05, S06, SS3).",
  "N6": "NEW · crest map diagram, sc-S1E10-07: our own drawing, one plain adult outline (start from S1E06's outline if it is built). Places: face, part of the skull, skin, gut wall, nerves, adrenal core, heart's outlet; brain and spinal cord for S16, S18. Skin is a patch with no real skin tone: pigment dots only, so no one skin colour stands for all. Step: S1E10V.",
  "N7": "Citation gap for the picture, not the voice: the cards say what crest builds, not where each organ sits, nor which skull bones are crest. Add the book sections for the skull's crest part, adrenal gland, gut wall and heart's outlet to the diagram's facts before stills. Crest and tube are both ectoderm: name the colour key 'cells that left' and 'closed tube', never by germ layer. Everything else --g-ctx. Step: S1E10V start check (G-Sci).",
  "N8": "Clinical slot, humane (D6, playbook §8.5): 'Clinical link' tag top-left on S13 to the middle of S15; same light and music level as the rest; no red, no alarm sound, no blame. Nothing that points at a mother: no calendar, test strip, tablet or packet. No baby or child is drawn. No name or person: this episode has no case. Step: S1E10V + S1E10R.",
  "N9": "NEW · open-tube defects, sc-S1E10-13: three extra states of sc-E06.01.02 at day 28. (a) S13: head end still open, one opening only, the day-24 forebrain join not drawn. (b) S14: head end closed, the tail opening never finished shutting, a short gap low in the back. (c) S17: head end closed, one short gap in the mid-back. Only the closure line differs from the normal tube; same colours and scale. Never a vertebra number. Step: S1E10V (G-Sci on stills of S13, S14, S17).",
  "N10": "Description of both cuts: ages count from fertilization; sizes are approximate; time is compressed and cells are drawn larger; a second closing point near the front of the brain is in the picture; cells in the head leave earlier than in the trunk, and only the trunk is shown. General only: the open-tube pictures are simplified; folic acid advice is general, not personal, so follow your doctor's advice on whether, when and how much; the book's dose is on the card, not in the video; this video is not medical advice. Step: S1E10R.",
  "N11": "Closed: E06.01.05 and E06.01.07 on main since 28 Dec 2026, CK1; compared with the drafts there, no spoken word changed.",
  "N12": "Hand-overs. S1E09 is not written yet: its last line should lead into G01 (suggestion in the README). G22 leads into S1E11's G01. Step: S1E09P, then S1E10V start check.",
  "N13": "The voice names three primer parts, but 'neural tube' is not a term on any card or in the GLOSSARY, so the data lists two. When the term exists, add the third part. Step: C3B or S1E09P.",
}

PRONUN = [
  ("neural", "NYOOR-ul", "ˈnjʊɹəl"), ("ectoderm", "EK-toh-derm", "ˈɛktəˌdɜɹm"), ("neuropores", "NYOOR-oh-pors", "ˈnjʊɹoʊˌpɔɹz"),
  ("adrenal", "uh-DREE-nul", "əˈdɹiːnəl"), ("anencephaly", "an-en-SEF-uh-lee", "ˌænɛnˈsɛfəli"), ("spina bifida", "SPY-nuh BIF-ih-duh", "ˌspaɪnə ˈbɪfɪdə"),
  ("folic", "FOH-lik", "ˈfoʊlɪk"),
]
LEXICON = ["neural tube", "neural crest", "neural fold", "neural plate", "neuropore", "neurulation", "ectoderm", "mesoderm", "endoderm", "somite", "ganglia", "ganglion", "melanocyte",
  "adrenal medulla", "schwann", "glia", "conotruncal", "mesenchyme", "brain vesicles", "anencephaly", "spina bifida", "neural tube defect", "lumbosacral", "cranial", "caudal"]
KNOWN = {"general": [], "short": []}

SPEC = 2
CORE = ["E06.01.05", "E06.01.03", "E06.01.07"]   # ★ = E06.01.05 in the roadmap; the other two support it
REVIEW = {"general": {"ectoderm": "E00.01.04"}, "short": {}}
PRIMER = {"general": {"parts": [
    {"term": "ectoderm", "line": "G03", "card": "E00.01.04", "token": "ecto", "view": "day 22, still; top layer first, then the tube made from it"},
    {"term": "neuropores", "line": "G04", "card": "E06.01.03", "token": "accent ring", "view": "day 22, still; then all three parts in place"}], "hold": 2.0, "target_s": 15}}
IDEAS = {"general": [
    dict(id="S1E10.G.i01", frm="G01", to="G07", objective="Name the layer that neural crest cells start in.", check_by="E06.01.05", title="Some cells leave", next_q="Where do they go?"),
    dict(id="S1E10.G.i02", frm="G08", to="G12", objective="Name the main tissues that neural crest cells build.", check_by="E06.01.05", title="What they build", next_q="Was the seam fully shut?"),
    dict(id="S1E10.G.i03", frm="G13", to="G15", objective="Order the last events that seal the neural tube.", check_by="E06.01.03", title="The seam shuts", next_q="What if part stays open?"),
    dict(id="S1E10.G.i04", frm="G16", to="G18", objective="Predict which defect follows from where the tube stays open.", check_by="G20", title="If it stays open", next_q="What comes from the seam?"),
    dict(id="S1E10.G.i05", frm="G19", to="G22", objective="Tell what crest cells built from what the closed tube became.", check_by="G21", title="What one seam gave"),
]}
RETIRED, SHOTS_RETIRED = [], []
VCHECKS = {
  "G20": {"kind": "mcq", "card": "E06.01.07", "q": "q1", "options": ["Anencephaly", "Spina bifida"], "answer": 1,
          "panel": "The head end is closed. A gap stays open in the mid-back. Which defect is it?", "why": "The gap is below the head end, so this is spina bifida. Anencephaly follows when the head end stays open."},
  "G21": {"kind": "mcq", "card": "E06.01.03", "q": "q2", "options": ["Gut nerve cells", "Spinal cord", "Nerve-wrapping cells"], "answer": 1,
          "panel": "Which one came from the tube itself?", "why": "The narrow part of the closed tube becomes the spinal cord. The gut wall's nerve cells and the cells that wrap nerves are crest cells, which left its edges."},
}
# Pauses for Mary (respell.json). The words never change.
PAUSES = {
  "G01": "In week four, [pause 200] a seam closed along your back. [pause 300] Bones of your face began at its edges. [pause 400] What else came from it?",
  "G02": "To answer that, [pause 200] meet three parts.",
  "G03": "The ectoderm: [pause 300] the embryo's top layer. [pause 400] The neural tube, [pause 200] made from it.",
  "G04": "And the neuropores: [pause 300] its two open ends.",
  "G05": "The tube starts as two raised edges. [pause 300] They join first in the neck; [pause 200] the seam zips both ways.",
  "G06": "Along those edges, [pause 200] some top-layer cells break free and spread. [pause 400] These are neural crest cells.",
  "G07": "The cells leave the seam. [pause 400] Where do they go?",
  "G08": "In the head, [pause 300] crest cells help build [pause 200] face and skull bones.",
  "G09": "Bone doesn't always come from the embryo's middle layer. [pause 300] These cells came from the top.",
  "G10": "In the skin, [pause 200] they become pigment cells. [pause 300] In the gut wall, [pause 200] nerve cells. [pause 300] Elsewhere, [pause 200] they wrap nerves.",
  "G11": "They also form the core of the adrenal gland, [pause 200] and help divide the heart's outlet in two.",
  "G12": "But was that seam fully shut?",
  "G13": "Not at first: [pause 200] the tube's neuropores were open. [pause 300] The head end closed at about day twenty-five, [pause 300] the tail end at about day twenty-eight.",
  "G14": "Now the tube is sealed. [pause 200] Its broad head end is the future brain; [pause 200] the narrow part, the future spinal cord.",
  "G15": "Counted from the last period, that's about six weeks, [pause 200] often before pregnancy is known. [pause 400] What if part stays open?",
  "G16": "What happens depends on where. [pause 300] An open head end leads to anencephaly: [pause 300] most of the brain never forms. [pause 200] Babies cannot survive it.",
  "G17": "A gap lower down is spina bifida, [pause 200] most often in the lower back. [pause 300] Its effect on movement and feeling varies.",
  "G18": "Folic acid, a vitamin, [pause 200] started before pregnancy, prevents many such defects, not all. [pause 300] Follow your doctor's advice. [pause 800] When the seam closes, what comes from it?",
  "G19": "Neural crest cells left the seam [pause 200] and helped build your face, skin colour and gut nerves. [pause 400] The closed tube [pause 200] became your brain and spinal cord.",
  "G20": "The head end is closed, [pause 200] but a gap stays open in the mid-back. [pause 300] Anencephaly, [pause 200] or spina bifida?",
  "G20a": "Spina bifida. [pause 300] It's below the head.",
  "G21": "Which came from the tube itself: [pause 300] gut nerve cells, [pause 200] spinal cord, [pause 200] or cells that wrap nerves?",
  "G21a": "The spinal cord. [pause 300] Crest cells built the others.",
  "G22": "Next: [pause 400] where did your arm bones and muscles begin?",
  "R01": "Face bones, [pause 200] skin colour, [pause 200] nerve cells in your gut. [pause 400] What do they share?",
  "R02": "Go back to week four. [pause 300] Two raised edges meet along the embryo's back [pause 200] and zip into a tube.",
  "R03": "Some cells along those edges [pause 200] break free and travel. [pause 300] These are neural crest cells.",
  "R04": "In the head, [pause 200] they help build face and skull bones. [pause 300] In the skin, [pause 200] they become pigment cells.",
  "R05": "And in the gut wall, [pause 300] they become its own nerve cells.",
  "R06": "So what do they share? [pause 400] They all began with cells that left the edges of one forming tube.",
}
