# S1E18 Diaphragm and its parts — the one source of the scripts and shot list (S1E18P, Bio · Episode · S1E18 script, 24 Dec 2026).
# EDIT: lines live here; build.py --episode S1E18 renders the JSON + docs. Same shape as s1e14_data.py (spec 2) plus SLOTS, as s1e13_data.py.
# Facts: only E07.05.01, E07.01.01 (on main) and E07.05.02 (on main since 28 Dec 2026, CK1).
# `draft_dep` marks lines that rest on the newer card. S-D and S-A rows (v5-scene-facts-draft) are cited on shots, never as a spoken fact.

import re
EPISODE, TITLE = "S1E18", "Diaphragm and its parts"
WPM = 143  # planning rate, as S1E01; the table read adds an estimate in Mary's voice (D-138)

PROFILES = {
  "general": {"name": "General Lesson cut", "frame": "16:9 (1920×1080 master, 1280×720 ship)", "level": "General", "depth": "Tier A core, plus one clinical link",
              "type": "Mystery, follow the nerve", "length_target": [100, 190], "language": "English", "host": "Nani (H-a)"},
  "short": {"name": "9:16 Short", "frame": "9:16 (1080×1920 master, 720×1280 ship)", "level": "General / pre-med", "depth": "one idea",
            "type": "Short (6 × 8 s)", "length_target": [44, 60], "language": "English", "host": "Nani (H-a)"},
}

CARD = {"1": "E07.05.01", "2": "E07.05.02", "T": "E07.01.01"}
def F(s):  # "1.f5 2.f3 T.f2" → full refs (1 = diaphragm, 2 = hernia, draft; T = a tube on a tube)
    return [f"{CARD[x.split('.')[0]]}#{x.split('.')[1]}" for x in s.split()]

GENERAL = [
  dict(id="G01", seg="Open", shot="S01", text="In the embryo, closing two gaps helps build your diaphragm, the breathing muscle. Why does a neck nerve run it?", facts=F("1.f1 1.f3 1.f4 1.f7"), hold=0.8, kind="question"),
  dict(id="G02", seg="Open", shot="S02", text="To answer that, meet two parts.", facts=[], hold=0.3, kind="primer"),
  dict(id="G03", seg="Open", shot="S02", text="The septum transversum: a plate between chest and belly.", facts=F("1.f1"), new=["septum transversum"], hold=0.3, kind="primer"),
  dict(id="G04", seg="Open", shot="S03", text="And the somites: tissue blocks, here at neck level.", facts=F("1.f5"), new=["somites"], hold=2.0, kind="primer"),
  # 1 — a gap inside
  dict(id="G05", seg="1 A gap inside", shot="S04", text="By the end of week four, the embryo's front has almost closed.", facts=F("T.f2 T.f4"), hold=0.5),
  dict(id="G06", seg="1 A gap inside", shot="S05", text="But inside, the plate leaves those gaps: two channels beside the gut. Chest and belly still connect. What closes the channels?", facts=F("1.f1"), hold=2.0),
  # 2 — wall, muscle, centre
  dict(id="G07", seg="2 Building the diaphragm", shot="S06", text="In week five, a fold grows from the wall of each channel.", facts=F("1.f2"), hold=1.2),
  dict(id="G08", seg="2 Building the diaphragm", shot="S07", text="By week seven, the folds have thinned, joined the plate and closed both channels.", facts=F("1.f3"), hold=1.5),
  dict(id="G09", seg="2 Building the diaphragm", shot="S08", text="Now the muscle. It comes from those somites, at neck levels three, four and five.", facts=F("1.f5"), hold=1.0),
  dict(id="G10", seg="2 Building the diaphragm", shot="S09", text="One more part comes from the sheet that holds the food pipe.", facts=F("1.f6"), hold=1.0),
  dict(id="G11", seg="2 Building the diaphragm", shot="S10", text="And the middle? Both folds fuse into the tough centre, the central tendon.", facts=F("1.f4"), new=["central tendon"], hold=1.5),
  dict(id="G12", seg="2 Building the diaphragm", shot="S11", text="So the muscle came from the neck. What about the nerve?", facts=F("1.f5"), hold=2.0),
  # 3 — the way down
  dict(id="G13", seg="3 The way down", shot="S12", text="Go back to week four. The diaphragm starts up here, level with the neck.", facts=F("1.f7"), hold=0.8),
  dict(id="G14", seg="3 The way down", shot="S12", text="So its nerve comes from the neck too: the phrenic nerve, from the same three levels.", facts=F("1.f7"), new=["phrenic nerve"], hold=1.0),
  dict(id="G15", seg="3 The way down", shot="S13", text="From week six, the back outgrows the front, so the diaphragm moves down. The nerve grows longer with it.", facts=F("1.f8"), hold=1.0),
  dict(id="G16", seg="3 The way down", shot="S13", text="The diaphragm's like a lamp moved away, still plugged in, but this cable grows. What if muscle misses a patch?", facts=F("1.f8"), hold=1.5, kind="analogy"),
  # 4 — when a patch gets no muscle
  dict(id="G17", seg="4 A weak patch", shot="S14", text="Sometimes, muscle never fills one patch of the diaphragm, and it stays weak.", facts=F("2.f2"), hold=0.8, draft_dep=True),
  dict(id="G18", seg="4 A weak patch", shot="S15", text="Belly organs can slip through into the chest: a congenital diaphragmatic hernia. Congenital means present at birth.", facts=F("2.f2 2.f5"), note="second sentence: a word meaning, no fact", new=["congenital diaphragmatic hernia"], hold=1.5, draft_dep=True),
  dict(id="G19", seg="4 A weak patch", shot="S16", text="The weak patch is not the biggest danger. Those organs crowd the lungs, so the lungs stay small.", facts=F("2.m1 2.f6"), hold=1.0, draft_dep=True),
  dict(id="G20", seg="4 A weak patch", shot="S16", text="So even the first breath can be hard.", facts=F("2.f12"), hold=2.0, draft_dep=True),
  # Close
  dict(id="G21", seg="Close", shot="S17", text="So, why a neck nerve: lungs dragged it down, the diaphragm began there, or the nerve went searching?", facts=[], hold=4.0, kind="check", check="card E07.05.01 q2 (refutes m2); chips 'Lungs dragged it' / 'Diaphragm began there' / 'Nerve went searching'"),
  dict(id="G21a", seg="Close", shot="S17", text="The diaphragm began there, then moved down.", facts=F("1.f7 1.f8"), hold=1.5, kind="reveal"),
  dict(id="G22", seg="Close", shot="S18", text="Now take a breath. Muscle from the neck, nerve from the neck, still working together.", facts=F("1.f5 1.f7 1.f8"), hold=2.0),
  dict(id="G23", seg="Close", shot="S19", text="In that hernia, what is the biggest danger: the weak patch, small lungs, or a missing nerve?", facts=[], hold=4.0, kind="check", check="card E07.05.02 q1 (refutes m1); chips 'Weak patch' / 'Small lungs' / 'Missing nerve'", draft_dep=True),
  dict(id="G23a", seg="Close", shot="S19", text="Small lungs. They had too little room to grow.", facts=F("2.m1 2.f6"), hold=2.0, kind="reveal", draft_dep=True),
  dict(id="G24", seg="Close", shot="S20", text="Next, the season recap. Can you tell the whole story?", facts=[], hold=1.0, kind="teaser"),
]

SHORT = [
  dict(id="R01", seg="Ch1 hook", shot="SS1", title="WHY A NECK NERVE?", text="Take a breath. Why is your diaphragm, the breathing muscle, run by a neck nerve?", facts=F("1.f7"), hold=0.8, kind="question"),
  dict(id="R02", seg="Ch2", shot="SS2", title="A GAP INSIDE", text="In week five, an embryo's diaphragm isn't closed. Two channels still link chest and belly.", facts=F("1.f1 1.f2"), hold=1.0),
  dict(id="R03", seg="Ch3", shot="SS3", title="FOLDS CLOSE IT", text="A fold grows from the wall of each one. By week seven, both channels are closed.", facts=F("1.f2 1.f3"), hold=1.5),
  dict(id="R04", seg="Ch4", shot="SS4", title="FROM THE NECK", text="Its muscle comes from tissue blocks at neck level. That is where the diaphragm began.", facts=F("1.f5 1.f7"), hold=1.8),
  dict(id="R05", seg="Ch5", shot="SS5", title="THE WAY DOWN", text="From week six, the back outgrows the front, so the whole diaphragm moves down.", facts=F("1.f8"), hold=1.8),
  dict(id="R06", seg="Ch6 payoff", shot="SS6", title="A LONG NERVE", text="Its nerve, the phrenic nerve, grows longer with it. So you still breathe with a neck nerve.", facts=F("1.f7 1.f8"), new=["phrenic nerve"], hold=1.5),
  dict(id="R07", seg="End card", shot="SS7", text="Full episode in the app.", facts=[], hold=1.0, kind="endcard"),
]
SCRIPTS = {"general": GENERAL, "short": SHORT}

SD, SA, SIDE = "sc-E07.05.01", "sc-E07.01.01", "new: neck-to-belly side diagram (no app scene planned)"
HERN = "new: hernia diagram (no app scene planned)"
def shot(id, kind, scene, day, view, what, labels, tag, needs=(), rows="", **k):
    n = list(needs)
    base = {SD: ["N1", "N3"], SIDE: ["N4"], HERN: ["N5"]}.get(scene, [])
    n = base + [x for x in n if x not in base]
    return dict(id=id, kind=kind, scene=scene, day=day, view=view, what=what, labels=list(labels), tag=tag, needs=n, **({"rows": rows} if rows else {}), **k)
BELOW = "seen from below, back at the top (so the body's left is on the left of the frame; L and R marked)"
SIDEV = "from the side, head end up, back on the left"
FRONT = "chest and upper belly from the front (the body's left is on the right of the frame)"
ADULT = "plain adult outline from the side, no face, back on the left"
SHOTS = [
  shot("S01", "3D+host+diagram", SD, "week 5", BELOW + "; cut at 'your diaphragm' to the " + ADULT + "; Nani in a corner cut-in on her own plate at 'the breathing muscle'", "Picks up S1E17's last question: the two open channels, lit together, no ring. Then the outline, the diaphragm low. Nani breathes in, one hand below her ribs. One line runs up to the neck; its neck end is ringed at 'neck nerve'. Day stamp only on the first picture", ["Diaphragm", "Nerve"], "Not to scale", ["N2", "N4", "N7", "N10"], "S-D D1", scene2=SIDE, key="Nani: warm key, no tokens on screen"),
  shot("S02", "diagram", SIDE, "week 4", "close on one part, still", "Primer 1: a small embryo outline as locator, then the plate alone, enlarged in its own panel. Its level is not shown", ["Septum transversum"], "Not to scale", ["N3"], "S-C C4", media="Diagram"),
  shot("S03", "diagram", SIDE, "week 4", "same layout as S02, still", "Primer 2: the three neck blocks alone, enlarged in a second panel. Both panels stay lit for the 2 s hold. Nothing says yet that the two lie level (kept for S12)", ["Somites"], "Not to scale", ["N3"], "S-C C4", media="Diagram"),
  shot("S04", "3D", SA, "28", "scene view 'Cut face' (az 180, el 8), slow push-in", "A tube on a tube: neural tube, gut tube, body wall closed in front at this level. The locator shows the cut lies above the cord", [], "Simplified", ["N6"], "S-A A6"),
  shot("S05", "3D", SD, "week 5", BELOW + ", still", "Hard cut inside. The plate, the gut, and one open channel on each side. Ring the first channel, then the second, one ring at a time. Still through the hold", ["Channels"], "Simplified", ["N7"], "S-D D1"),
  shot("S06", "3D", SD, "week 5→6", BELOW + ", slow push-in", "A crescent fold grows from the wall of each channel. Both channels still open at the end", ["Fold"], "Time compressed", ["N7"], "S-D D1–D2"),
  shot("S07", "3D", SD, "week 6→7", BELOW + ", still", "The folds thin, spread over the plate, reach the sheet that holds the food pipe, and the channels close. Closed only at the very end of the move. Still through the hold", [], "Time compressed", ["N7", "N8"], "S-D D2–D3"),
  shot("S08", "3D", SD, "week 7→month 4", BELOW + ", slow pull-back", "First the two folds meet, fuse and cover the plate. Then muscle fills the rim from the outer edge inward; the middle stays free of muscle. The corner inset repeats S03's neck blocks in the muscle's colour on 'those somites'. No path is drawn from inset to rim", ["Somites"], "Time compressed", ["N3", "N9"], "S-D D3–D4"),
  shot("S09", "3D", SD, "month 4", BELOW + ", close on the back edge (top of the frame), still", "The part from the food pipe's sheet lights up on both sides of the aorta. The food pipe, dimmed, lies in front of the aorta", [], "Simplified", ["N3", "N9"], "S-D D4"),
  shot("S10", "3D", SD, "month 4", BELOW + ", wide, still", "The centre lights up in the folds' own colour, inside the muscle rim. Three parts visible: rim, centre, food-pipe part. The plate is fully covered by the fused folds, at most a faint outline under the centre", ["Central tendon"], "Simplified", ["N3", "N9"], "S-D D4"),
  shot("S11", "3D+diagram", SD, "month 4", "as S10, still", "Muscle rim lit, the rest dimmed; the inset with the neck blocks returns. On 'the nerve', a hard cut to the ringed neck end of S01's line (stamp off with the cut). Still through the hold", [], "Simplified", ["N3", "N4", "N9"], "S-D D4", scene2=SIDE),
  shot("S12", "diagram", SIDE, "week 4", SIDEV + ", still", "Hard cut to the embryo; nothing un-grows on screen. For the first time plate and neck blocks share a frame: they lie level. Then a short nerve appears from those same levels to the plate", ["Phrenic nerve"], "Not to scale", ["N3", "N10"], "S-C C4", media="Diagram"),
  shot("S13", "diagram", SIDE, "from week 6", SIDEV + ", slow pull-back", "One move: the back lengthens more than the front, the diaphragm ends up lower and further forward, and the nerve grows with it, its neck end fixed. The end state carries the note 'adult position', no week. Still through G15's hold, then replays once, faster, under G16. No lamp, room or cable on screen. Still for the last 2 s", [], "Not to scale", ["N10"], "S-D D2, D4", media="Diagram"),
  shot("S14", "3D", SD, "month 4", BELOW + ", still", "Clinical link starts. The normal rim fills once more (2 s); then a cut to the same view with one patch on the body's left without muscle, ringed. The thin sheet is still there in the folds' colour: not a hole, and unlike S05's open channels", [], "Simplified", ["N3", "N5", "N9"], "S-D D4", clinical=True),
  shot("S15", "diagram", HERN, None, FRONT + ", slow push-in", "Plain outline of a chest, no face, no baby. Loops of bowel and the stomach push up through the thin patch on the body's left", ["Congenital diaphragmatic hernia"], "Simplified", (), media="Diagram", clinical=True),
  shot("S16", "diagram", HERN, None, FRONT + ", still", "The same chest beside a normal one. The organs sit where lung should be, and both lungs are small. Lungs are drawn small, never shrinking. Still through both holds", ["Lungs"], "Simplified", (), media="Diagram", clinical=True),
  shot("S17", "check", SIDE, None, "close on the neck end of the nerve; on the reveal, " + SIDEV, "Check 1: the ringed neck end alone, no body, no diaphragm, no stamp. On the reveal, S12's week-4 embryo with its stamp, then S13's move ('from week 6')", [], "Not to scale", ["N10"], "S-C C4, S-D D2", media="Diagram"),
  shot("S18", "host+diagram", SIDE, None, "Nani on her own plate, then hard cut on 'Muscle' to the " + ADULT + ", as S01", "Payoff: Nani breathes in as in S01. Then S01's picture, now explained: three marks at neck level light up in the muscle's colour on 'Muscle' (neck levels, not blocks), the whole nerve on 'nerve', the diaphragm on 'working'. Still through the hold", [], "Not to scale", ["N2", "N3", "N10"], media="Diagram"),
  shot("S19", "check", HERN, None, FRONT + ", still", "Check 2: the normal chest, labels off. On the reveal, a hard cut to S16's chest, the small lungs lit, and the Clinical link tag appears with the cut", [], "Simplified", (), media="Diagram", clinical=True),
  shot("S20", "host", "host", None, "to camera", "Teaser: Nani asks. No props, no diagram", [], None, ["N2"], key="warm key"),
  shot("SS1", "host+diagram", SIDE, None, "frame 1: the " + ADULT + ", line from diaphragm to neck; Nani cut-in at ~2 s; back to the neck end (3 set-ups)", "Hook: ring on the neck end and the title on screen at 0 s, so it works muted", ["Diaphragm"], "Not to scale", ["N2", "N10"], media="Diagram"),
  shot("SS2", "3D", SD, "week 5", BELOW + ": wide, one channel, the other (3 set-ups)", "The plate and the two open channels, ringed one after the other", ["Channels"], "Simplified", ["N7"], "S-D D1"),
  shot("SS3", "3D", SD, "week 5→7", BELOW + ": fold, sheet, closed (3 set-ups), 1.5 s hold", "The folds grow, thin and close both channels", [], "Time compressed", ["N7", "N8"], "S-D D1–D3"),
  shot("SS4", "3D+diagram", SD, "month 4 → week 4", BELOW + ": wide, close on the rim; then the side diagram (3 set-ups), 1.8 s hold", "Muscle fills the rim, with the neck-block inset; the plate stays covered. Hard cut to week 4: the diaphragm level with the same blocks", [], "Not to scale", ["N3", "N4", "N9"], "S-D D3–D4, S-C C4", scene2=SIDE),
  shot("SS5", "diagram", SIDE, "from week 6", SIDEV + ": wide, the back, the diaphragm (3 set-ups), 1.8 s hold", "The back lengthens more than the front; the diaphragm moves down", [], "Not to scale", ["N10"], "S-D D2, D4", media="Diagram"),
  shot("SS6", "diagram", SIDE, None, ADULT + ": neck end, along the nerve, wide (3 set-ups), 1.5 s hold", "The long nerve, neck end ringed, framed as SS1 and now explained", ["Phrenic nerve"], "Not to scale", ["N10"], media="Diagram"),
  shot("SS7", "endcard", "end card", None, "—", "'Full episode in the app' + chip 'Diaphragm · Part 18'; backdrop = plain colour", [], "Simplified"),
]

NEEDS = {
  "N1": "The app scene sc-E07.05.01 (V5e) is built (D-162); its 3D builder for video is not. Keys used: week 5, 6, 7 and month 4 (S-D D1–D4). The video needs smooth motion between them, and a still, plain frame at every hold. Step: V5e, then S1E18V.",
  "N2": "Host takes: Nani breathes in for G01 and again in S18, the Short's cut-in, and asks the teaser (S20), in both cameras. One hand below her ribs while she breathes in; nothing is drawn on her. Step: S1E18V.",
  "N3": "PART COLOURS (B3, visual-style §11): every part of the diaphragm is mesoderm, so the layer colour can't tell them apart. Four segment tokens are needed in content/E/segments.json, each with a pattern and a legend chip: plate, folds (kept by the central tendon), muscle (shared by the neck somites), food-pipe sheet (kept by its part). Never a layer token or the accent. Same four colours in the side diagram and the hernia diagram. sc-E07.01.01 (S04) stays in layer mode, so the chip changes at the cut to S05. Log as a proposed decision. Step: lock lane, with V5e (G-Art, G-A11y).",
  "N4": "NEW WORK: the side diagram (S01–S03, S11–S13, S17, S18, SS1, SS4–SS6). Straightened body, head end up, back on the left, three neck blocks marked as levels 3, 4, 5, the plate, the nerve. Two embryo states, week 4 and 'adult position', with one eased move between; tag 'Not to scale', note 'body curve not shown'. Plus a plain adult outline (S01, S11, S17, S18, SS1, SS6). Draw one nerve; there are two, left and right, so say so in the description. No scene planned covers it: S-D is seen from below, with only a ruler for the levels. Step: S1E18V.",
  "N5": "NEW WORK: the hernia (S14–S16, S19). S14 is the app scene with one patch without muscle, the thin sheet still in place: a weak patch, never an open channel. Put it where the left fold lay, away from the breastbone edge (bottom of the frame), or it reads as another type. S15, S16 and S19 use a flat diagram with a normal chest beside it. Humane (D6, playbook §8.5): plain outlines, no baby, no face, no wound, no red. 'Clinical link' tag top-left through S14–S16 and from S19's reveal. Patch on the body's left (E07.05.02 f4); check the side in BOTH views: it is on the frame's left in S14 (from below) and on the frame's right in S15, S16 and S19 (from the front), so L and R stay marked across the S14–S15 cut. Step: S1E18V (G-Sci).",
  "N6": "S04 is the day-28 slice, closed only because it lies above the cord. Mark the cut level on the locator, as S1E13 N6 does. The voice says 'almost closed' for the same reason. Step: S1E18V (G-Sci).",
  "N7": "The channels and folds go by plain words in this cut; the Lesson names them pericardioperitoneal canals and pleuroperitoneal folds (slots M1, M2). The long names must not appear on screen here. They lie beside the gut tube, behind the plate, as in S1E17; never draw them as holes in the plate. S1E17's new chest slice shows the same plate and channels: share one base if you can. The liver, lungs and heart are left out of the view from below: say so in the description. Step: S1E18V.",
  "N8": "CLOSING TIME. The voice says 'by week seven' (f3): Larsen's date; Langman gives none (D-152). The picture must not close early: human embryos in the research pack (§4b) are mostly still open at about day 46 and close around days 44–53, the right side often first. End S07 and SS3 at the end of week 7 (~day 49, not V5's ~day 46). The right-first detail stays a note, never spoken. Moore gives week 6; Larsen's text has the canals closed by the 7th week, his table day 52, week 8 (three-book point 3: note only). Step: V5e scope + S1E18V (G-Sci).",
  "N9": "CENTRAL TENDON (D-043 c). The centre keeps the folds' colour, not the plate's: that is the book's answer. Many other textbooks, Moore and Larsen among them, give the plate; the Lesson says so (slot M4). In the General no picture may show the plate turning into the tendon, and the folds must be seen spreading over it. From month 4 the plate is never shown uncovered. Muscle stops short of the centre. Step: S1E18V (G-Sci).",
  "N10": "THE WAY DOWN. The book's reason is uneven growth: the back lengthens more than the front. Draw growth, not a slide and not a pull by the lungs (it is Check 1's wrong answer). The nerve gets longer by growing; its neck end never moves. The card gives a start (week 6) and no arrival day, so the stamp says 'from week 6' and the end state carries no week. S01, S18, SS1 and SS6 share one framing. At the animatic, ask a non-medical viewer after G01 what the line is. Step: S1E18V (G-Sci + G-Story).",
}

PRONUN = [
  ("diaphragm", "DY-uh-fram", "ˈdaɪəˌfɹæm"), ("septum transversum", "SEP-tum tranz-VER-sum", "ˈsɛptəm tɹænzˈvɝsəm"), ("somites", "SOH-mites", "ˈsoʊmaɪts"),
  ("tendon", "TEN-dun", "ˈtɛndən"), ("phrenic", "FREN-ik", "ˈfɹɛnɪk"),
  ("congenital", "kun-JEN-ih-tul", "kənˈdʒɛnɪtəl"), ("diaphragmatic", "dy-uh-frag-MAT-ik", "ˌdaɪəfɹæɡˈmætɪk"), ("hernia", "HER-nee-uh", "ˈhɝniə"),
]
LEXICON = ["septum transversum", "somite", "pericardioperitoneal", "pleuroperitoneal", "pleuropericardial", "central tendon", "phrenic", "crura", "oesophag", "mesentery", "myoblast", "fibroblast", "foregut",
  "hypoplasia", "hernia", "cervical", "thorax", "thoracic", "ventral", "dorsal", "caudal", "cranial", "mesoderm", "ectoderm", "endoderm", "neural tube", "vitelline", "connecting stalk", "peritoneal", "pleural", "carnegie"]
KNOWN = {"general": ["diaphragm"], "short": ["diaphragm"]}  # everyday words

SPEC = 2
CORE = ["E07.05.01", "E07.01.01"]
REVIEW = {"general": {}, "short": {}}
PRIMER = {"general": {"parts": [
    {"term": "septum transversum", "line": "G03", "card": "E07.05.01", "token": "new: diaphragm-plate (N3)", "view": "side diagram, week 4, still"},
    {"term": "somites", "line": "G04", "card": "E07.05.01", "token": "new: diaphragm-muscle (N3)", "view": "side diagram, week 4, still"}], "hold": 2.0, "target_s": 15}}
IDEAS = {"general": [
    dict(id="S1E18.G.i01", frm="G01", to="G06", objective="Say what still links the chest and the belly before the diaphragm closes.", check_by="E07.05.01", title="A gap inside", next_q="What closes the channels?"),
    dict(id="S1E18.G.i02", frm="G07", to="G12", objective="Say what the diaphragm's muscle and central tendon each come from.", check_by="E07.05.01", title="Building the diaphragm", next_q="Why a neck nerve?"),
    dict(id="S1E18.G.i03", frm="G13", to="G16", objective="Explain why the diaphragm's nerve comes from the neck.", check_by="G21", title="The way down", next_q="What if muscle misses a patch?"),
    dict(id="S1E18.G.i04", frm="G17", to="G20", objective="Explain why small lungs are the bigger danger in a diaphragmatic hernia.", check_by="G23", title="A weak patch", next_q="So, why a neck nerve?"),
    dict(id="S1E18.G.i05", frm="G21", to="G24", objective="Say where the diaphragm begins and which way it moves.", check_by="G21", title="Back to our question"),
]}
RETIRED, SHOTS_RETIRED = [], []
VCHECKS = {
  "G21": {"kind": "mcq", "card": "E07.05.01", "q": "q2", "options": ["Lungs dragged it", "Diaphragm began there", "Nerve went searching"], "answer": 1,
          "panel": "Why is the diaphragm's nerve a neck nerve?", "why": "The diaphragm begins at neck level in week 4. It moves down as the back outgrows the front, and its nerve grows longer with it."},
  "G23": {"kind": "mcq", "card": "E07.05.02", "q": "q1", "options": ["Weak patch", "Small lungs", "Missing nerve"], "answer": 1,
          "panel": "In this hernia, what is the biggest danger?", "why": "Organs in the chest hold back lung growth, so the lungs are small at birth. That can make breathing very hard."},
}

# Episode-quiz items for S1E18L (G-Learn): the card's own Checks use names this cut never says, so i01 and i02 need these.
QUIZ = [
  dict(idea="S1E18.G.i01", q="Before the diaphragm closes, what links chest and belly?", options=["Two channels", "The cord", "The nerve"], answer=0, facts=F("1.f1")),
  dict(idea="S1E18.G.i02", q="Where does the diaphragm's muscle come from?", options=["Neck somites", "The plate", "The lungs"], answer=0, facts=F("1.f5 1.m3")),
  dict(idea="S1E18.G.i02", q="In Langman, what becomes the central tendon?", options=["The two folds", "The plate", "Neck somites"], answer=0, facts=F("1.f4 1.m1")),
]

# Lesson slots (S1E18M): where MBBS lines go in without re-cutting the General. Each sits on the still hold after `after`; the Lesson lengthens that hold.
SLOTS = [
  dict(id="M1", after="G06", state="week 5 from below, both channels open, still", say="The channels' name: pericardioperitoneal canals, beside the foregut", facts=F("1.f1")),
  dict(id="M2", after="G08", state="week 7 from below, closed, still", say="The names: pleuroperitoneal folds thin into pleuroperitoneal membranes. They fuse with the oesophageal mesentery and the septum transversum, by week 7 (Larsen's date; Langman gives none, D-152)", facts=F("1.f2 1.f3")),
  dict(id="M3", after="G10", state="month 4, back edge, still", say="The exam names: oesophageal mesentery forms the crura", facts=F("1.f6")),
  dict(id="M4", after="G11", state="month 4, centre lit, still", say="Exam warning: in Langman 14e the fused membranes make the central tendon and the septum transversum is the base under them; many other books list the septum. Their rim is connective tissue that guides the muscle cells", facts=F("1.f4 1.m1")),
  dict(id="M5", after="G14", state="week 4 side diagram, nerve drawn, still", say="C3, C4, C5; motor and sensory", facts=F("1.f7")),
  dict(id="M6", after="G15", state="side diagram, end state ('adult position'), still", say="The move is ventral and caudal, from week 6", facts=F("1.f8")),
  dict(id="M7", after="G17", state="month 4 from below, patch without muscle, still", say="Why the muscle stays away: a fault in the membranes' fibroblasts seems to come first", facts=F("2.f3")),
  dict(id="M8", after="G18", state="hernia diagram, still", say="Stomach, intestines, liver or spleen may enter; 85–90 % of severe defects are on the left; the book's 1 in 2,000 newborns (⚑ D-043 b: the registries' figure, f10, stays on the card)", facts=F("2.f5 2.f4 2.f1")),
  dict(id="M9", after="G20", state="two chests side by side, still", say="An invented newborn who breathes hard from birth, outcome left open. Then lung hypoplasia, a leading cause of death in these babies: say it once, plainly. The rarer types stay on the card", facts=F("2.f12 2.f6 2.f13")),
]
SLOT_NOTES = [
  "After M4, reserve a Check on the central tendon: card E07.05.01 q1, the main exam trap.",
  "M2, M4, M6 and M9 are the long ones. Each may become its own idea; split at that hold.",
  "M1 and M9 sit on an idea break: leave at least 1.5 s silent and still after the added line. The break after G12 has no slot, so it stays as it is.",
  "M1 follows a question: end its line back on 'What closes the channels?'",
  "M8 uses the ⚑ line E07.05.02 f1. The builder needs it in `FLAG_OK` for the Lesson; the General speaks no ⚑ line.",
  "M4 cites E07.05.01 m1 and f4. Say 'in Langman' and leave it there: no 'confirmed in humans'.",
  "Recount new terms per 60 s once the Lesson lines are in. Pericardioperitoneal canals, pleuroperitoneal folds and membranes, crura and lung hypoplasia are all new.",
]
# Mary's pauses (respell.json). Words never change.
_P = """In the embryo, [pause 200] closing two gaps helps build your diaphragm, [pause 200] the breathing muscle. [pause 600] Why does a neck nerve run it
The septum transversum: [pause 400] a plate between chest and belly
And the somites: [pause 400] tissue blocks, [pause 200] here at neck level
By the end of week four, [pause 300] the embryo's front has almost closed
But inside, [pause 200] the plate leaves those gaps: [pause 300] two channels beside the gut. [pause 400] Chest and belly still connect. [pause 500] What closes the channels
In week five, [pause 400] a fold grows from the wall of each channel
By week seven, [pause 300] the folds have thinned, [pause 200] joined the plate [pause 300] and closed both channels
Now the muscle. [pause 400] It comes from those somites, [pause 300] at neck levels three, four and five
One more part [pause 300] comes from the sheet that holds the food pipe
And the middle? [pause 400] Both folds fuse into the tough centre, [pause 400] the central tendon
So the muscle came from the neck. [pause 500] What about the nerve
Go back to week four. [pause 400] The diaphragm starts up here, [pause 300] level with the neck
So its nerve comes from the neck too: [pause 400] the phrenic nerve, [pause 300] from the same three levels
From week six, the back outgrows the front, [pause 300] so the diaphragm moves down. [pause 400] The nerve grows longer with it
The diaphragm's like a lamp moved away, still plugged in, [pause 300] but this cable grows. [pause 700] What if muscle misses a patch
Sometimes, muscle never fills one patch of the diaphragm, [pause 300] and it stays weak
Belly organs can slip through into the chest: [pause 400] a congenital diaphragmatic hernia. [pause 400] Congenital means present at birth
The weak patch is not the biggest danger. [pause 500] Those organs crowd the lungs, [pause 300] so the lungs stay small
So even the first breath [pause 200] can be hard
So, why a neck nerve: [pause 400] lungs dragged it down, [pause 300] the diaphragm began there, [pause 300] or the nerve went searching
The diaphragm began there, [pause 300] then moved down
Now take a breath. [pause 900] Muscle from the neck, [pause 300] nerve from the neck, [pause 300] still working together
In that hernia, what is the biggest danger: [pause 400] the weak patch, [pause 300] small lungs, [pause 300] or a missing nerve
Small lungs. [pause 400] They had too little room to grow
Next, the season recap. [pause 400] Can you tell the whole story
Take a breath. [pause 600] Why is your diaphragm, [pause 200] the breathing muscle, [pause 200] run by a neck nerve
In week five, an embryo's diaphragm isn't closed. [pause 400] Two channels still link chest and belly
A fold grows from the wall of each one. [pause 400] By week seven, both channels are closed
Its muscle comes from tissue blocks at neck level. [pause 400] That is where the diaphragm began
From week six, the back outgrows the front, [pause 400] so the whole diaphragm moves down
Its nerve, [pause 200] the phrenic nerve, [pause 300] grows longer with it. [pause 500] So you still breathe with a neck nerve""".splitlines()
RESPELL = {re.sub(r'\[pause \d+\] ', '', x): x for x in _P}

# Notes for the hand-written docs (table read + storyboard)
NEWWORK = [
  ("Diaphragm from below, week 5 → month 4", "S01, S05–S11, S14, SS2–SS4", "app scene `sc-E07.05.01` is built (V5e); Blender version is new", "N1, N3, N7–N9"),
  ("**Neck-to-belly side diagram**, two states, one move, plus an adult outline", "S01–S03, S11–S13, S17, S18, SS1, SS4–SS6", "no app scene planned; not on the schedule", "N4, N10"),
  ("**Hernia**: a patch without muscle, then a flat chest diagram", "S14–S16, S19", "on the schedule as 'new: hernia'", "N5"),
  ("Four part colours", "every diaphragm shot", "tokens, patterns and a legend chip", "N3"),
  ("Trunk slice, day 28", "S04", "built (V5a); the Blender loft comes with S1E11V", "N6"),
]
SHOT_RULES = [
  "**Two views only:** from below with the back at the top, as in S1E17 and the app's trunk slice (owner, 24 Dec 2026, DSK.q-V5VIEW), and from the side with the head end up. In the first, the body's left is on the left of the frame; in the chest diagram, seen from the front, it is on the right. Mark L and R in both.",
  "**Stamps:** weeks after fertilization. Week 5 ≈ 7–10 mm, week 6 ≈ 9–14 mm, week 7 ≈ 13–22 mm, month 4 ≈ 14 cm crown to rump (S-D rows). Day 28 ≈ 4–6 mm (S-A A6). Scale bar and axes on every embryo shot.",
  "**Part colours, not layer colours** (N3): each part keeps its colour from first to last shot. S04 alone is in layer colours.",
  "**The centre keeps the folds' colour** (D-043 c, N9).",
  "**Clinical link** tag through S14–S16 and from S19's reveal. No baby, no face, no wound (N5).",
  "**Said, not drawn:** the lamp.",
  "**Frame rules** (captions, safe areas, label distance) are as in S1E01. Reduced motion: moves become cuts.",
]
LEFT_OUT = [
  "The names pericardioperitoneal canals, pleuroperitoneal folds and membranes, oesophageal mesentery and crura: on the card, kept for the Lesson.",
  "That many textbooks give the septum transversum for the central tendon: kept for the Lesson (M4).",
  "How common the hernia is, which side it favours, and that it can be fatal: kept for the Lesson (M8, M9).",
  "Rarer kinds of diaphragmatic hernia (parasternal, short foregut, oesophageal): on the card.",
  "There are two phrenic nerves, left and right; the side diagram draws one.",
  "The liver, the lungs and the heart in the view from below.",
  "The day the diaphragm reaches its adult level: the card gives none.",
  "The body is drawn straight in the side diagram; the real embryo is curled.",
]
READ_NOTES = [
  "**G01** the first sentence carries on from S1E17; a clear gap; then stress 'neck'.",
  "**G05, G06** the turn is on 'But inside'.",
  "**G10** the fastest line in the estimate. Slow it.",
  "**G09** three, four, five: evenly, not as a list to memorise.",
  "**G12** lighter, a real question. It opens the next idea.",
  "**G13** stress 'up here'.",
  "**G16** slow 'but this cable grows'. A clear gap, then the question, lighter.",
  "**G17–G20** calm and level. No drama, no whisper. Leave air after 'can be hard'.",
  "**G21, G23** a short lift on each choice.",
  "**G22** a real breath after the first sentence.",
]
GLOSS = [
  ("'neck nerve'", "G01, G21, R01, R06", "The card: the phrenic nerve, motor and sensory, comes from C3–C5 (f7)"),
  ("'gaps', then 'channels'", "G01, G06", "S1E17's teaser says gaps; both mean the two canals (f1)"),
  ("'helps build'", "G01", "The folds that close the canals become the central tendon (f3, f4)"),
  ("'the breathing muscle'", "G01, R01", "The card's plain words for the diaphragm"),
  ("'plate'", "G03, G06, G08", "The card's own word for the septum transversum"),
  ("'tissue blocks'", "G04, R04", "The card's gloss for somites"),
  ("'almost closed'", "G05", "Closed except at the connecting stalk (E07.01.01 f4)"),
  ("'channels'", "G06–G08, R02, R03", "The card's plain word for the pericardioperitoneal canals"),
  ("'the sheet that holds the food pipe'", "G10", "The oesophageal mesentery. 'One more part' is the crura (f6)"),
  ("'both folds fuse'", "G11", "The fused pleuroperitoneal membranes (f4)"),
  ("'the back outgrows the front', 'moves down'", "G15, R05", "f8. The full direction, ventral and caudal, is in the picture and in slot M6"),
  ("the lamp and its cable", "G16", "Analogy for f8. Its last words say where it stops: the nerve grows"),
  ("'patch'", "G16, G17, G19, G23", "f2's own word"),
  ("'congenital means present at birth'", "G18", "Word meaning, not a card fact"),
  ("'even the first breath can be hard'", "G20", "f12: severe trouble breathing in a newborn"),
]
CARDQ = {"i01": "r4 and q3", "i02": "q1, r1, r2", "i05": "q3"}  # which card item tests an idea
