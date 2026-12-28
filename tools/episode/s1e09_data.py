# S1E09 Neural plate — the one source of the scripts and shot list (S1E09P, Bio · Episode · S1E09 script, 24 Dec 2026).
# EDIT: lines live here; build.py --episode S1E09 renders the JSON + script.md. Same shape as s1e10_data.py, spec 2.
# Facts: only E06.01.01, .02, .04 (on main) and E06.01.06; "the top layer" (G03, R02) also cites the primer's review card E00.01.04. The newer ones came to main on 28 Dec 2026 (CK1):
# `draft_dep` marks each line whose words lean on its exact wording. `scene_refs` = rows B1-B7 of claude/drafts/v5-scene-facts-draft.md (S-B).
# Plain words that are not card facts: studio-docs/episodes/S1E09/table-read.md.

EPISODE, TITLE = "S1E09", "Neural plate"
WPM = 143  # planning rate, as S1E01; the table read adds an estimate in Mary's voice (D-138)
FLAG_OK = ()  # no ⚑ fact is spoken

PROFILES = {
  "general": {"name": "General Lesson cut", "frame": "16:9 (1920×1080 master, 1280×720 ship)", "level": "General", "depth": "Tier A core, one Tier B card",
              "type": "Puzzle, one sheet, two fates", "length_target": [100, 190], "language": "English", "host": "Nani (H-a)"},
  "short": {"name": "9:16 Short", "frame": "9:16 (1080×1920 master, 720×1280 ship)", "level": "General / pre-med", "depth": "one idea",
            "type": "Short (6 × 8 s)", "length_target": [44, 60], "language": "English", "host": "Nani (H-a)"},
}

F = lambda c: (lambda *n: [f"E06.01.{c}#{i}" for i in n])
P1, N2, X4, E6 = F("01"), F("02"), F("04"), F("06")   # making the plate · neurulation · neural crest (on main) · what ectoderm builds (draft)
DD = dict(draft_dep=True)

GENERAL = [
  dict(id="G01", seg="Open", shot="S01", text="Your brain and your skin's surface began in one sheet of cells. How did part of it become the brain?", facts=P1("f1") + E6("f2", "f3"), scene_refs=["B1"], hold=1.0, kind="question", **DD),
  dict(id="G02", seg="Open", shot="S02", text="To answer that, meet two parts.", facts=[], hold=0.3, kind="primer"),
  dict(id="G03", seg="Open", shot="S02", text="The ectoderm: the embryo's top layer. That's our sheet.", facts=["E00.01.04#f2"] + P1("f1"), scene_refs=["B1"], hold=0.8, kind="primer"),
  dict(id="G04", seg="Open", shot="S03", text="The notochord: a rod of cells beneath it, along the midline.", facts=P1("f1"), scene_refs=["B1"], new=["notochord"], hold=2.0, kind="primer"),
  # 1 — the signal
  dict(id="G05", seg="1 Skin or nerve", shot="S04", text="One chemical signal pushes this sheet to become skin.", facts=P1("f2"), hold=0.8),
  dict(id="G06", seg="1 Skin or nerve", shot="S05", text="And without it? Left alone, the sheet tends to become nerve tissue.", facts=P1("f2"), hold=1.0),
  dict(id="G07", seg="1 Skin or nerve", shot="S06", text="In the embryo, the notochord and its neighbours send out blockers. Above them, the skin signal is stopped.", facts=P1("f3"), hold=0.8),
  dict(id="G08", seg="1 Skin or nerve", shot="S07", text="So the middle of the sheet turns to nerve tissue, not skin. What happens next?", facts=P1("f3", "f1"), hold=1.5),
  # 2 — plate and folds
  dict(id="G09", seg="2 Plate and folds", shot="S08", text="The middle thickens. This is the neural plate, the start of your brain and spinal cord.", facts=P1("f1"), scene_refs=["B1"], new=["neural plate"], hold=1.0),
  dict(id="G10", seg="2 Plate and folds", shot="S09", text="The plate grows longer as its cells crowd towards the midline.", facts=N2("f2"), scene_refs=["B1", "B2"], hold=0.8),
  dict(id="G11", seg="2 Plate and folds", shot="S10", text="Around day nineteen or twenty, its edges rise into two ridges, with a groove between. Those ridges are the neural folds.", facts=N2("f3"), scene_refs=["B2"], new=["neural folds"], hold=0.8),
  dict(id="G12", seg="2 Plate and folds", shot="S11", text="Now the plate looks like a valley. How does a valley become a tube?", facts=N2("f3", "f1"), scene_refs=["B2"], hold=1.5),
  # 3 — the seam
  dict(id="G13", seg="3 The seam", shot="S12", text="The two folds meet. Not at one end, and not all at once: they join first in the future neck.", facts=N2("f4", "m1"), scene_refs=["B3"], hold=0.8),
  dict(id="G14", seg="3 The seam", shot="S13", text="From there, the seam zips both ways, towards the head and towards the tail.", facts=N2("f4"), scene_refs=["B3", "B4"], hold=0.8),
  dict(id="G15", seg="3 The seam", shot="S14", text="The two ends close last. That plate has now become the neural tube.", facts=N2("m1", "f1"), scene_refs=["B5", "B6"], new=["neural tube"], hold=1.0),
  dict(id="G16", seg="3 The seam", shot="S15", text="Some cells along the seam break free. That's another story. But what about the rest of the sheet?", facts=X4("f1"), scene_refs=["B6"], hold=1.5),
  # 4 — the rest of the sheet
  dict(id="G17", seg="4 The rest", shot="S16", text="Beyond the middle, the skin signal does its work: your skin's surface, hair and nails.", facts=P1("f2") + E6("f3"), hold=0.8, **DD),
  dict(id="G18", seg="4 The rest", shot="S17", text="This sheet even made your tooth enamel.", facts=E6("f6"), hold=0.8, **DD),
  dict(id="G19", seg="4 The rest", shot="S18", text="On the head, thick spots sink in. One pair starts the inner ears. Another becomes the lenses of your eyes.", facts=E6("f7", "f8", "f9", "f10"), hold=1.0, **DD),
  dict(id="G20", seg="4 The rest", shot="S19", text="So, how did part of that sheet become the brain?", facts=P1("f1"), hold=1.5),
  # Close — payoff, 2 Checks, teaser
  dict(id="G21", seg="Close", shot="S20", text="Midline blockers stopped the skin signal. The sheet's middle became the neural plate, then folded into a tube: your future brain and spinal cord.", facts=P1("f3", "f1") + N2("f1"), hold=1.5),
  dict(id="G22", seg="Close", shot="S21", text="Now suppose the blockers never came. What would the middle become: skin, brain or neither?", facts=[], hold=4.0, kind="check", check="after card E06.01.01 q2 and q3, turned into a what-if (f2, f3); chips 'Skin' / 'Brain' / 'Neither'"),
  dict(id="G22a", seg="Close", shot="S21", text="Skin. Nothing would stop the skin signal.", facts=P1("f2", "f3"), hold=1.2, kind="reveal"),
  dict(id="G23", seg="Close", shot="S22", text="Where do the two folds first meet: at the head end, in the neck, or at the tail end?", facts=[], hold=4.0, kind="check", check="card E06.01.02 q1, three of its four options (refutes m1); chips 'Head end' / 'Neck' / 'Tail end'"),
  dict(id="G23a", seg="Close", shot="S22", text="In the neck. Then the seam zips both ways.", facts=N2("f4"), hold=1.5, kind="reveal"),
  dict(id="G24", seg="Close", shot="S23", text="Next: what else came from that seam?", facts=[], hold=1.0, kind="teaser"),
]

SHORT = [
  dict(id="R01", seg="Ch1 hook", shot="SS1", title="BRAIN OR SKIN?", text="Your brain and your skin's surface began in one sheet of cells. What made the difference?", facts=P1("f1") + E6("f2", "f3"), hold=1.0, kind="question", **DD),
  dict(id="R02", seg="Ch2", shot="SS2", title="THE SKIN SIGNAL", text="Here is that sheet, the embryo's top layer. One chemical signal pushes it to become skin.", facts=["E00.01.04#f2"] + P1("f2"), hold=1.0),
  dict(id="R03", seg="Ch3", shot="SS3", title="LEFT ALONE", text="Without that signal, the sheet tends to become something else: nerve tissue.", facts=P1("f2"), hold=1.5),
  dict(id="R04", seg="Ch4", shot="SS4", title="THE BLOCKERS", text="Under the middle lies a rod, the notochord. It helps release blockers that stop the skin signal above it.", facts=P1("f1", "f3"), scene_refs=["B1"], new=["notochord"], hold=0.8),
  dict(id="R05", seg="Ch5", shot="SS5", title="PLATE TO TUBE", text="So the middle thickens into a plate, then folds into a tube: your future brain and spinal cord.", facts=P1("f1") + N2("f1"), scene_refs=["B1", "B2", "B3", "B6"], hold=0.8),
  dict(id="R06", seg="Ch6 payoff", shot="SS6", title="ONE SIGNAL, STOPPED", text="What made the difference? In the middle of the sheet, the skin signal was stopped.", facts=P1("f2", "f3"), hold=1.5),
  dict(id="R07", seg="End card", shot="SS7", text="Full episode in the app.", facts=[], hold=1.0, kind="endcard"),
]
SCRIPTS = {"general": GENERAL, "short": SHORT}

NT = "new: sc-E06.01.02 (V5c, not built yet)"
SIG = "new: sc-S1E09-04 (signal diagram)"
MAP = "new: sc-S1E09-16 (top-layer map diagram)"
SEC = "sc-E07.01.01"
def shot(id, kind, scene, day, view, what, labels, tag, needs=(), new="none", reuse=None, **k):
    return dict(id=id, kind=kind, scene=scene, day=day, view=view, what=what, labels=list(labels), tag=tag, needs=list(needs), new=new, **({"reuse": reuse} if reuse else {}), **k)
SHOTS = [
  shot("S01", "host+3D", NT, "18", "the sheet from above, head end up, slow push-in; cut to Nani on 'How did part of it'", "Frame 1: one flat sheet, whole and evenly lit, so it reads as one thing. Then Nani asks to camera, on her own plate, no diagram beside her", [], "Simplified", ["N1", "N2"], "host take", rows=["B1"]),
  shot("S02", "3D", SEC, "18", "slice across the trunk, tilted, still", "Primer 1: the top layer lights, everything else dimmed", ["Ectoderm"], "Simplified", ["N3"]),
  shot("S03", "3D", SEC, "18", "same camera, still", "Primer 2: the rod under the midline, ringed; then both parts in place for the 2 s hold", ["Notochord"], "Simplified", ["N3"]),
  shot("S04", "diagram", SIG, None, "the slice drawn flat: sheet above, rod below; still", "Small dots reach the sheet from edge to edge. Where they land, the sheet takes the skin pattern", ["Signal"], "Simplified", ["N4", "N5"], "signal diagram"),
  shot("S05", "diagram", SIG, None, "same frame, still", "Wind back: the dots go, and the whole sheet takes the nerve pattern. Marked as a what-if by a dashed frame", ["Nerve tissue"], "Simplified", ["N4", "N5"], "what-if state"),
  shot("S06", "diagram", SIG, None, "same frame, slow push-in to the midline", "The dots return. A second kind of dot rises from the rod and the tissue in line with it, and pairs off with the skin dots over the midline only", ["Blockers"], "Simplified", ["N4", "N5"], "blockers rise"),
  shot("S07", "diagram", SIG, None, "same frame, pull-back", "The middle holds the nerve pattern, both sides the skin pattern. The border between them is soft. This frame holds to the end of the pause; S08 opens on the 3D sheet", [], "Simplified", ["N4", "N5"], "none beyond S06"),
  shot("S08", "3D", NT, "18", "from above, then a low tilt to show thickness", "The middle of the sheet stands thicker than its sides, ringed once", ["Neural plate"], "Exaggerated for clarity", ["N2"], rows=["B1"]),
  shot("S09", "3D", NT, "18→20", "from above, still", "Cells slide in from both sides towards the midline and the plate gets longer and narrower. Never one even stretch", [], "Exaggerated for clarity", ["N2", "N6"], "cells crowd inwards", rows=["B1", "B2"]),
  shot("S10", "3D", NT, "20", "three-quarter view from the tail end, low", "Both edges rise into ridges with the groove between; the name lands after the shape", ["Neural folds"], "Time compressed", ["N2"], rows=["B2"]),
  shot("S11", "3D", NT, "20", "cut across, looking along the groove", "The valley, seen end-on. The hold is the question", [], "Simplified", ["N2"], rows=["B2"]),
  shot("S12", "3D", NT, "20→22", "from the back, close on the neck", "The folds touch at one place, in the neck region, level with the fifth somite; that place is ringed", ["Future neck"], "Time compressed", ["N2", "N7"], rows=["B2", "B3"]),
  shot("S13", "3D", NT, "22→24", "from the back, slow pull-back until both ends are in frame", "The join runs towards the head and towards the tail. The second human join near the front of the brain appears at day 24 and runs backwards only: dim, no ring, no label. The moving focus stays on the neck seam", [], "Time compressed", ["N2", "N7"], rows=["B3", "B4"]),
  shot("S14", "3D", NT, "24→28", "whole tube from the back; ends on a cut across the trunk", "The head end closes, then the tail end. The name lands on the closed tube, then the cut shows it round and hollow under the surface", ["Neural tube"], "Time compressed", ["N2", "N7"], rows=["B4", "B5", "B6"]),
  shot("S15", "3D", NT, "28", "trunk, top of the closed tube; then drift sideways to the surface sheet", "A few cells leave the top of the closed trunk tube, no name. On 'the rest', the surface layer lights", [], "Exaggerated for clarity", ["N2", "N8"], "a few cells leave", rows=["B6"]),
  shot("S16", "diagram", MAP, "adult", "plain adult outline, front view, still", "One second on S07's frame, the skin pattern on both sides; then the outline, where the label lands: its surface lights, then hair, then nails", ["Skin's surface"], "Simplified", ["N9"], "top-layer map"),
  shot("S17", "diagram", MAP, "adult", "same outline, push-in to one tooth", "A tooth: only its outer coat lights, the rest stays grey", ["Enamel"], "Simplified", ["N9"], "tooth inset"),
  shot("S18", "diagram", MAP, "adult", "an inset beside the head, then the head", "Inset: a flat spot thickens, then sinks in, once. Then the inner ears light on the outline, then the lenses. Each on its word", ["Inner ears", "Lenses"], "Simplified", ["N9", "N10"], "thick-spot inset"),
  shot("S19", "3D", NT, "18", "S01's opening frame again", "The one flat sheet, as in frame 1. The question is asked again over the same picture", [], "Simplified", ["N2"], rows=["B1"]),
  shot("S20", "diagram+3D", SIG + " → sc-E06.01.02 days 18, 20, 28", "18→28", "one slow move; ends on the cut across the closed tube", "Payoff: blockers over the midline → plate → folds → tube, seen in the same cut each time", ["Neural plate"], "Time compressed", ["N2", "N4", "N5"], "S06, S08, S10 and S14 as one move", rows=["B1", "B2", "B6"]),
  shot("S21", "diagram", SIG, None, "S04's frame, still", "Check 1: skin dots are held still beside the sheet, with no source shown, no blockers leave the rod, the middle is plain grey. On the reveal the dots land everywhere and the middle takes the skin pattern", [], "Simplified", ["N4", "N5"], "no-blockers state"),
  shot("S22", "3D", NT, "20, then 22", "whole length from the back, still", "Check 2: the two folds at day 20, nowhere joined and nothing ringed. On the reveal, the first join in the neck, then the seam running both ways (label cue: G23a only)", ["Neck"], "Simplified", ["N2", "N7"], rows=["B2", "B3"]),
  shot("S23", "host", "host", None, "to camera", "Teaser: Nani asks. No props, no diagram", [], None, ["N1"], "host take", "S1E01/S24"),
  shot("SS1", "3D+host", NT, "18", "the sheet from above → closer → Nani on 'What made the difference' (3 cuts, none over 3 s)", "Hook: frame 1 is the one flat sheet, with the title and first caption at 0 s, so it works muted", [], "Simplified", ["N1", "N2"], "as S01", rows=["B1"]),
  shot("SS2", "3D+diagram", SEC + " → signal diagram", "18", "slice with the top layer lit → drawn flat → dots land (3 cuts, none over 3 s)", "The top layer lights in the slice; then the signal dots land and the skin pattern spreads", ["Signal"], "Simplified", ["N3", "N4", "N5"], "as S02, S04"),
  shot("SS3", "diagram", SIG, None, "whole sheet → dots go → nerve pattern, then the hold (3 cuts, none over 3 s)", "The what-if: no dots, dashed frame, the whole sheet takes the nerve pattern", ["Nerve tissue"], "Simplified", ["N4", "N5"], "as S05"),
  shot("SS4", "3D+diagram", SEC + " → signal diagram", "18", "the rod in the slice → blockers rise → skin dots stop over the midline → closer, held (4 cuts, none over 3 s)", "The rod ringed, then the blockers at work", ["Notochord", "Blockers"], "Simplified", ["N3", "N4", "N5"], "as S03, S06"),
  shot("SS5", "3D", NT, "18→28", "plate → folds → tube, all in the same cut across (3 cuts, none over 3 s)", "The middle thickens, rises, closes", [], "Time compressed", ["N2", "N7"], "as S20", rows=["B1", "B2", "B3", "B6"]),
  shot("SS6", "diagram", SIG, None, "whole sheet → midline → pull-back, then the hold (3 cuts, none over 3 s)", "The answer: nerve pattern in the middle, skin pattern on both sides, blockers over the midline only (as S06)", [], "Simplified", ["N4", "N5"], "as S07"),
  shot("SS7", "end card", "end card", None, "—", "'Full episode in the app' + chip 'Neural plate · Part 9'; backdrop = the SS6 frame", [], "Simplified", reuse="S1E01/SS7"),
]

NEEDS = {
  "N1": "Host takes: Nani asks G01's question, the Short's 'What made the difference?' and the teaser (S23), in both cameras. Same rig as S1E01. Step: S1E09V.",
  "N2": "Every shot of the back needs sc-E06.01.02 (V5c, not built), then the neural tube in Blender: S1E09V builds it, S1E10 and S1E14 reuse it. Use days 18, 20, 22, 24, 25 and 28, their sizes, and 'body curling not shown'. Day 28 is CS12 in the facts draft and CS13 in the note to its row: take V5c's one answer, as in S1E10. The plate is broad at the head end and narrow at the tail end. At day 18 a shallow groove has already started (row B1): S01, S08, S09, S19, SS1 and SS5 show it faintly and no line denies it. Step: V5c, then S1E09V.",
  "N3": "Primer uses sc-E07.01.01 day 18, already built. Its middle strip is already thick there: light the whole top layer as one, with no border round the plate, and give no hint of the answer. Both parts must read at 210 px high. Step: S1E09V animatic (G-Art).",
  "N4": "NEW · signal diagram, sc-S1E09-04: our own 2D drawing of S02's slice, laid flat. Two dot kinds, told apart by shape as well as shade (H5). The whole sheet stays --g-ecto; skin and nerve are two patterns on it, never a second layer colour. The rod keeps --g-meso with its pattern. No accent colour on the dots. It shows the choice before the plate has thickened, so it carries no day; the media tag says 'Diagram'. Step: S1E09V (G-Sci on stills of S04–S07, S21).",
  "N5": "Signals, exactly: the skin signal is BMP4; the blockers are noggin, chordin and follistatin; they come from the notochord, the node and the tissue in front of the notochord, not from the rod alone. The voice says 'the notochord and its neighbours'. In the picture some blockers rise from the tissue in line with the rod, in front of and behind the cut. They bind the skin signal: never show a source for the skin signal, and never draw the blockers killing cells or pushing cells inwards. The what-if (S05, SS3) and the no-blockers state (S21) sit in a dashed frame. Step: S1E09V (G-Sci).",
  "N6": "S09: length comes from cells crowding inwards. Mark three or four cells on each side and let the viewer see them end up in one long line. No even stretch, no arrows. Step: S1E09V (G-Sci on stills).",
  "N7": "Closure follows D-079 (d): first join in the neck region, running both ways; a second join near the front of the brain appears only from day 24 (14 or more somite pairs) and runs backwards only. Day 24 for it is our inference (research pack §3: Carnegie stage 11), not a date printed in the source: V5c confirms it with G-Sci before stills. The voice does not mention it, so it gets no label; the description does. S1E10 has the same rule. Never draw the mouse's extra joins. No closing day is spoken: days 25 and 28 belong to S1E10. The stamp runs; it is not pointed at. Step: S1E09V (G-Sci on stills of S12–S14, S22, SS5).",
  "N8": "S15: cells leave only from the closed trunk tube, as in S1E10 (its N5). In the head they leave earlier: no head cells are drawn. No label and no name: S1E10 names them. Crest colour --g-crest with its pattern. Step: S1E09V (G-Sci on the still).",
  "N9": "NEW · top-layer map, sc-S1E09-16: one plain adult outline (start from S1E06's outline if it is built; S1E10's crest map should start from this one). Lights: surface, hair, nails, enamel, inner ears, lenses. Brain and spinal cord stay dim, not lit: they are the other half of the sheet. No real skin tone. For the ear, light the inner ear's lining only, not its bony case. Only the skin's surface is lit, not its depth (card E06.01.06 f11, m2). Everything lit is --g-ecto. The cards do not say where the inner ear and the lens sit: add a book section (Ch 19, Ch 20) to the diagram's facts before stills. Step: S1E09V start check (G-Sci).",
  "N10": "S18's inset shows one generic thick spot sinking in, once, with no day and no name. Ears and lenses do not start at the same time (days 28–30 and week 5), so the inset never shows the two together. Each comes as a left–right pair. Step: S1E09V (G-Sci on the still).",
  "N11": "Description of both cuts: ages count from fertilization; sizes are approximate; time is compressed and cells are drawn larger; the skin signal is BMP4; stopping it is the first step, and the hindbrain and spinal cord need further signals. That last sentence is mandatory (G-Sci: the voice says the signal is stopped, never that this alone is enough). General only: a second joining point near the front of the brain is in the picture; some skin comes from the middle layer, only the surface from this sheet; cells leave the head's folds earlier than the trunk's, and only the trunk is shown. Step: S1E09R.",
  "N12": "Closed: E06.01.06 on main since 28 Dec 2026, CK1; compared with the drafts there, no spoken word changed.",
}

PRONUN = [
  ("ectoderm", "EK-toh-derm", "ˈɛktəˌdɜɹm"), ("notochord", "NOH-tuh-kord", "ˈnoʊtəˌkɔɹd"), ("neural", "NYOOR-ul", "ˈnjʊɹəl"),
  ("enamel", "ih-NAM-ul", "ɪˈnæməl"),
]
LEXICON = ["neural tube", "neural crest", "neural fold", "neural plate", "neural groove", "neuropore", "neurulation", "neuroectoderm", "ectoderm", "mesoderm", "endoderm", "somite", "notochord",
  "prechordal", "induction", "bmp", "noggin", "chordin", "follistatin", "epidermis", "placode", "otic", "convergent extension", "cranial", "caudal"]
KNOWN = {"general": [], "short": []}

SPEC = 2
CORE = ["E06.01.01", "E06.01.02", "E06.01.04"]   # ★ in the roadmap; E06.01.06 supports
REVIEW = {"general": {"ectoderm": "E00.01.04"}, "short": {}}
PRIMER = {"general": {"parts": [
    {"term": "ectoderm", "line": "G03", "card": "E00.01.04", "token": "ecto", "view": "day 18 slice, still; top layer lit, rest dimmed"},
    {"term": "notochord", "line": "G04", "card": "E06.01.01", "token": "meso", "view": "same slice, still; the rod ringed, then both parts in place"}], "hold": 2.0, "target_s": 15}}
IDEAS = {"general": [
    dict(id="S1E09.G.i01", frm="G01", to="G08", objective="Explain why the middle of the sheet becomes nerve tissue, not skin.", check_by="G22", title="Skin or nerve", next_q="What happens next?"),
    dict(id="S1E09.G.i02", frm="G09", to="G12", objective="Describe how the flat neural plate becomes two folds with a groove.", check_by="E06.01.02", title="Plate and folds", next_q="How does it become a tube?"),
    dict(id="S1E09.G.i03", frm="G13", to="G16", objective="Say where the two neural folds first meet.", check_by="G23", title="The seam", next_q="What about the rest?"),
    dict(id="S1E09.G.i04", frm="G17", to="G20", objective="Name parts of the body, besides the brain, that come from ectoderm.", check_by="E06.01.06", title="The rest", next_q="How did part become brain?"),
    dict(id="S1E09.G.i05", frm="G21", to="G24", objective="Put the steps from neural plate to neural tube in order.", check_by="E06.01.02", title="From sheet to brain"),
]}
RETIRED, SHOTS_RETIRED = [], []
VCHECKS = {
  "G22": {"kind": "mcq", "card": "E06.01.01", "q": "q2", "options": ["Skin", "Brain", "Neither"], "answer": 0,
          "panel": "The blockers never come. What does the middle of the sheet become?", "why": "The skin signal would reach the middle too, so it would become skin. Nerve tissue forms only where that signal is missing or stopped."},
  "G23": {"kind": "mcq", "card": "E06.01.02", "q": "q1", "options": ["Head end", "Neck", "Tail end"], "answer": 1,
          "panel": "Where do the two folds first meet?", "why": "The first join is in the neck region. From there the seam runs both ways, and the two ends close last."},
}
# Pauses for Mary (respell.json). The words never change.
PAUSES = {
  "G01": "Your brain and your skin's surface [pause 200] began in one sheet of cells. [pause 400] How did part of it become the brain?",
  "G02": "To answer that, [pause 200] meet two parts.",
  "G03": "The ectoderm: [pause 300] the embryo's top layer. [pause 300] That's our sheet.",
  "G04": "The notochord: [pause 300] a rod of cells beneath it, [pause 200] along the midline.",
  "G05": "One chemical signal [pause 200] pushes this sheet to become skin.",
  "G06": "And without it? [pause 500] Left alone, [pause 200] the sheet tends to become nerve tissue.",
  "G07": "In the embryo, [pause 200] the notochord and its neighbours send out blockers. [pause 300] Above them, [pause 200] the skin signal is stopped.",
  "G08": "So the middle of the sheet turns to nerve tissue, [pause 200] not skin. [pause 400] What happens next?",
  "G09": "The middle thickens. [pause 400] This is the neural plate, [pause 300] the start of your brain and spinal cord.",
  "G10": "The plate grows longer [pause 200] as its cells crowd towards the midline.",
  "G11": "Around day nineteen or twenty, [pause 200] its edges rise into two ridges, [pause 200] with a groove between. [pause 300] Those ridges are the neural folds.",
  "G12": "Now the plate looks like a valley. [pause 400] How does a valley become a tube?",
  "G13": "The two folds meet. [pause 300] Not at one end, [pause 200] and not all at once: [pause 200] they join first in the future neck.",
  "G14": "From there, [pause 200] the seam zips both ways, [pause 200] towards the head [pause 200] and towards the tail.",
  "G15": "The two ends close last. [pause 400] That plate has now become [pause 200] the neural tube.",
  "G16": "Some cells along the seam break free. [pause 200] That's another story. [pause 500] But what about the rest of the sheet?",
  "G17": "Beyond the middle, [pause 200] the skin signal does its work: [pause 300] your skin's surface, [pause 200] hair and nails.",
  "G18": "This sheet even made [pause 200] your tooth enamel.",
  "G19": "On the head, [pause 200] thick spots sink in. [pause 300] One pair starts the inner ears. [pause 300] Another becomes the lenses of your eyes.",
  "G20": "So, [pause 300] how did part of that sheet become the brain?",
  "G21": "Midline blockers stopped the skin signal. [pause 300] The sheet's middle became the neural plate, [pause 200] then folded into a tube: [pause 200] your future brain and spinal cord.",
  "G22": "Now suppose the blockers never came. [pause 300] What would the middle become: [pause 200] skin, [pause 200] brain [pause 200] or neither?",
  "G22a": "Skin. [pause 300] Nothing would stop the skin signal.",
  "G23": "Where do the two folds first meet: [pause 300] at the head end, [pause 200] in the neck, [pause 200] or at the tail end?",
  "G23a": "In the neck. [pause 300] Then the seam zips both ways.",
  "G24": "Next: [pause 400] what else came from that seam?",
  "R01": "Your brain and your skin's surface [pause 200] began in one sheet of cells. [pause 400] What made the difference?",
  "R02": "Here is that sheet, [pause 200] the embryo's top layer. [pause 300] One chemical signal pushes it to become skin.",
  "R03": "Without that signal, [pause 200] the sheet tends to become something else: [pause 400] nerve tissue.",
  "R04": "Under the middle lies a rod, [pause 200] the notochord. [pause 300] It helps release blockers [pause 200] that stop the skin signal above it.",
  "R05": "So the middle thickens into a plate, [pause 200] then folds into a tube: [pause 300] your future brain and spinal cord.",
  "R06": "What made the difference? [pause 500] In the middle of the sheet, [pause 200] the skin signal was stopped.",
}
