# S1E16 Serous membranes and mesenteries — the one source of the scripts and shot list (S1E16P, Bio · Episode · S1E16 script, 24 Dec 2026).
# EDIT: lines live here; build.py --episode S1E16 renders the JSON + docs. Same shape as s1e14_data.py, spec 2.
# Facts: E07.03.01 (reviewed, on main) and E07.03.02 (on main since 28 Dec 2026, CK1).
# `draft_dep` = the line rests on the newer card. S-A rows (v5-scene-facts-draft) are cited on shots, never as a spoken fact.

import re
EPISODE, TITLE = "S1E16", "Serous membranes and mesenteries"
WPM = 143  # planning rate, as S1E01; the table read adds an estimate in Mary's voice (D-138)

PROFILES = {
  "general": {"name": "General Lesson cut", "frame": "16:9 (1920×1080 master, 1280×720 ship)", "level": "General", "depth": "Tier A core + the clinical card's main contrast",
              "type": "Journey, follow the sheet", "length_target": [100, 190], "language": "English", "host": "Nani (H-a)"},
  "short": {"name": "9:16 Short", "frame": "9:16 (1080×1920 master, 720×1280 ship)", "level": "General / pre-med", "depth": "one idea",
            "type": "Short (6 × 8 s)", "length_target": [44, 60], "language": "English", "host": "Nani (H-a)"},
}

L = lambda s: [f"E07.03.01#{x}" for x in s.split()]   # linings + mesenteries (on main)
D = lambda s: [f"E07.03.02#{x}" for x in s.split()]   # body-wall defects

GENERAL = [
  dict(id="G01", seg="Open", shot="S01", text="When you jump, your gut moves, but it doesn't drop. What holds it in place?", facts=L("f4"), hold=1.0, kind="question"),
  dict(id="G02", seg="Open", shot="S02", text="To answer that, meet two layers, in a slice across an embryo.", facts=[], hold=0.3, kind="primer"),
  dict(id="G03", seg="Open", shot="S02", text="The parietal layer: it lines the body wall.", facts=L("f1"), new=["parietal"], hold=0.3, kind="primer"),
  dict(id="G04", seg="Open", shot="S03", text="And the visceral layer: it covers the gut.", facts=L("f2"), new=["visceral"], hold=2.0, kind="primer"),
  # 1 — one sheet
  dict(id="G05", seg="1 One sheet", shot="S04", text="They look like two separate bags. Are they?", facts=[], hold=1.0, kind="question"),
  dict(id="G06", seg="1 One sheet", shot="S05", text="Follow the wall layer. It turns at the back, runs down to the gut, wraps around it, and runs back up.", facts=L("f3 f4"), hold=1.0),
  dict(id="G07", seg="1 One sheet", shot="S05", text="So the two are one sheet, folded back on itself.", facts=L("f3 m1"), hold=1.5),
  dict(id="G08", seg="1 One sheet", shot="S06", text="Push a fist into a balloon. The rubber on your fist and the rubber outside are one piece. It's only a comparison. So what holds the gut?", facts=L("f3"), hold=2.0, kind="analogy"),
  # 2 — the hanger
  dict(id="G09", seg="2 The hanger", shot="S07", text="Look at the back. The sheet runs down, then up: a double sheet, the dorsal mesentery. It hangs the gut from the back wall.", facts=L("f4"), new=["dorsal mesentery"], hold=2.0),
  dict(id="G10", seg="2 The hanger", shot="S08", text="Blood vessels and nerves reach the gut through it too.", facts=L("f6"), hold=1.7),
  dict(id="G11", seg="2 The hanger", shot="S09", text="From both layers comes a serous membrane: thin and slippery, so your gut can slide.", facts=L("f1 f2"), new=["serous membrane"], hold=1.0),
  dict(id="G12", seg="2 The hanger", shot="S10", text="And in front? In this slice, no hanging sheet. There's a short front one, but only near the stomach.", facts=L("f7 m2"), hold=1.0),
  dict(id="G13", seg="2 The hanger", shot="S11", text="So here, a closed body wall keeps the gut in. What if something goes wrong?", facts=D("f1"), hold=1.5, draft_dep=True),
  # 3 — two babies
  dict(id="G14", seg="3 Two babies", shot="S12", text="Imagine two newborns with gut outside the belly, for different reasons.", facts=D("f3 f5"), hold=0.8, draft_dep=True),
  dict(id="G15", seg="3 Two babies", shot="S13", text="In the first, the belly wall did not close. Bare gut lies beside the umbilical cord, usually on the baby's right. This is gastroschisis.", facts=D("f1 f3 f4"), new=["gastroschisis"], hold=1.5, draft_dep=True),
  dict(id="G16", seg="3 Two babies", shot="S14", text="In the second, gut lies in the cord. In weeks six to ten of development, that is normal: it slips in, then goes back. This gut stayed.", facts=D("f5 m2"), hold=1.0, draft_dep=True),
  dict(id="G17", seg="3 Two babies", shot="S15", text="It lies under the cord's thin cover, the amnion: an omphalocele.", facts=D("f6"), new=["omphalocele"], hold=1.0, draft_dep=True),
  dict(id="G18", seg="3 Two babies", shot="S16", text="Telling them apart matters: an omphalocele often comes with other serious problems.", facts=D("f8"), hold=1.5, draft_dep=True),
  # Close
  dict(id="G19", seg="Close", shot="S17", text="So, what holds your gut in place? The dorsal mesentery at the back, and a closed wall in front.", facts=L("f4") + D("f1"), hold=1.5, draft_dep=True),
  dict(id="G20", seg="Close", shot="S18", text="Quick check. Are the two layers two separate bags, two loose sheets, or one folded sheet?", facts=[], hold=4.0, kind="check", check="own options, after card E07.03.01 q1 (refutes m1); chips 'Two separate bags' / 'Two loose sheets' / 'One folded sheet'"),
  dict(id="G20a", seg="Close", shot="S18", text="One folded sheet. It turns at the back wall.", facts=L("f3 m1"), hold=2.0, kind="reveal"),
  dict(id="G21", seg="Close", shot="S19", text="And in an omphalocele: the wall never closed, the gut never returned, or it never entered the cord?", facts=[], hold=4.0, kind="check", check="card E07.03.02 q2 (refutes m2); chips 'Wall never closed' / 'Gut never returned' / 'Gut never entered'"),
  dict(id="G21a", seg="Close", shot="S19", text="The gut never returned from the cord.", facts=D("f5"), hold=2.0, kind="reveal", draft_dep=True),
  dict(id="G22", seg="Close", shot="S20", text="The short front sheet comes from a plate below the heart. Next: what is that plate?", facts=L("f7 f8"), hold=1.0, kind="teaser"),
]

SHORT = [
  dict(id="R01", seg="Ch1 hook", shot="SS1", text="What holds your gut in place? Follow one sheet and find out.", facts=L("f4"), hold=1.5, kind="question"),
  dict(id="R02", seg="Ch2", shot="SS2", title="ON THE WALL", text="This is a slice across an embryo. A thin sheet lines the inside of the body wall.", facts=L("f1"), hold=1.2),
  dict(id="R03", seg="Ch3", shot="SS3", title="IT TURNS", text="At the back, the sheet turns and runs down to the gut.", facts=L("f3 f4"), hold=1.8),
  dict(id="R04", seg="Ch4", shot="SS4", title="AROUND THE GUT", text="It wraps around the gut, then runs back up. Still the same sheet.", facts=L("f2 f3 m1"), hold=1.8),
  dict(id="R05", seg="Ch5", shot="SS5", title="A DOUBLE SHEET", text="Down, then up: the sheet is double here. It hangs the gut from the back wall.", facts=L("f4"), hold=1.5),
  dict(id="R06", seg="Ch6 payoff", shot="SS6", title="THE HANGER", text="That is your answer: the dorsal mesentery. It brings the gut its blood vessels and nerves too.", facts=L("f4 f6"), new=["dorsal mesentery"], hold=1.5),
  dict(id="R07", seg="End card", shot="SS7", text="Full episode in the app.", facts=[], hold=1.0, kind="endcard"),
]
SCRIPTS = {"general": GENERAL, "short": SHORT}

SC, DEF = "sc-E07.01.01", "new: body-wall defects diagram"
def shot(id, kind, scene, day, view, what, labels, tag, needs=(), covered="yes", rows="", **k):
    n = list(needs)
    if SC in scene and "N1" not in n: n = ["N1"] + n
    if scene == DEF:
        n = ["N7", "N8"] + n; covered = "no: new diagram"; k.setdefault("media", "Diagram")
    if day == "28": rows = rows or "S-A A6"
    return dict(id=id, kind=kind, scene=scene, day=day, view=view, what=what, labels=list(labels), tag=tag, needs=n, covered=covered, **({"rows": rows} if rows else {}), **k)
CUT = "cut face, back side up (az 180, el 8)"
SHOTS = [
  shot("S01", "host+3D", "host / " + SC, "28", "Nani to camera on her own plate; hard cut at 'What holds' to the " + CUT + ", wide", "Nani asks. Then the day-28 slice, where S1E15 ended: gut tube in the middle, the space around it, the closed wall", [], "Simplified", ["N2"], "part: no adult body in the scene, so the jump is Nani's voice only", key="Nani: warm key, no tokens on screen"),
  shot("S02", "3D", SC, "28", CUT + ", still", "Primer 1: the parietal layer alone is lit, rest dimmed", ["Parietal layer"], "Simplified", ["N3"], "part: the two layers share one scene layer, so each needs its own light"),
  shot("S03", "3D", SC, "28", "same camera as S02, still", "Primer 2: the visceral layer lit where it covers the gut only; the double sheet stays dim. Then both layers in place for the 2 s hold, first label still on", ["Visceral layer", "Parietal layer"], "Simplified", ["N3"], "part: as S02"),
  shot("S04", "3D", SC, "28", "same camera, still", "The guess: the two layers lit, with the place where they join kept dim. No outline of a bag is drawn", [], "Simplified", ["N3", "N4"], "part: as S02"),
  shot("S05", "3D", SC, "28", "cut face, close on the back and the gut (az 180, el 8), slow follow", "One ring glides along the sheet: wall, turn at the back, down one side to the gut, around it, up the other side. Its trail stays lit, so by G07 one unbroken line is on screen. Still through G07", [], "Simplified", ["N3", "N4"], "part: the path and trail are new; the scene draws a hairline seam at the turn"),
  shot("S06", "3D", SC, "28", "same camera as S05, still", "The lit sheet stays while the voice makes the balloon comparison. No fist and no balloon on screen", [], "Not to scale", []),
  shot("S07", "3D", SC, "28", "cut face, push-in to the double sheet (az 180, el 8), then still", "Two layers side by side between the back wall and the gut; label lands on the name", ["Dorsal mesentery"], "Simplified", ["N3"]),
  shot("S08", "3D+diagram", SC, "28", "same camera as S07, still", "One plain vessel line and one plain nerve line are drawn between the two layers, from the back wall to the gut. No branching, no blood flow", ["Blood vessel", "Nerve"], "Simplified", ["N6"], "part: the scene has no vessels or nerves"),
  shot("S09", "3D", SC, "28", "cut face, slow pull-back to the whole slice", "The whole sheet lit, on wall and gut, with the space between. The gut does not move: the sliding is said, not drawn", ["Future serous membrane"], "Simplified", ["N5"], "part: no such label in the scene"),
  shot("S10", "3D", SC, "28", "cut face, eases down to the space in front of the gut, still", "The ring rests on the empty space between the gut and the front wall. The short front sheet near the stomach is said, not drawn", [], "Simplified", ["N9"], "part: this slice lies below the stomach, so the front sheet isn't in it"),
  shot("S11", "3D", SC, "24→28", "cut face, still; frame widens with the slice", "The normal step replayed: the two sides come down and meet. Holds closed for 2 s", [], "Time compressed", ["N10"], "part: yolk sac is drawn at day 24 but not at day 28", rows="S-A A5, A6"),
  shot("S12", "diagram", DEF, None, "straight on, still", "Two plain slices side by side, both normal, each with a cord at the front. On 'gut outside', one ring marks the front of the first slice, then of the second; no gut is drawn outside yet. No baby, no face, no body outline. Tag 'Clinical link' comes on", [], "Simplified", ["N11"], clinical=True),
  shot("S13", "diagram", DEF, None, "left slice fills the frame, still", "Fade through the plain background to a slice whose wall never met beside the cord, on the baby's right: the gap is there from the first frame. Never closed to open. A few plain gut loops lie outside with nothing over them. The cord itself is normal", ["Baby's right", "Gastroschisis"], "Simplified", ["N11", "N12"], clinical=True),
  shot("S14", "diagram", DEF, None, "right slice fills the frame, still", "Opens on loops in the cord, wall closed. On 'that is normal' the normal step plays: loops slip in, then go back. On 'stayed', back to the loops in the cord. The cord's thin cover is drawn in every state", ["Weeks 6–10"], "Time compressed", ["N11", "N13"], clinical=True),
  shot("S15", "diagram", DEF, None, "same camera as S14, slow push-in to the cord", "The loops in the widened cord, with the thin cover lit as one unbroken line around them", ["Amnion", "Omphalocele"], "Simplified", ["N11"], clinical=True),
  shot("S16", "diagram", DEF, None, "both slices side by side, still", "The two compared: beside the cord and bare; in the cord and covered. 'Omphalocele' is carried from S15; the first slice has no name label, because the voice doesn't say it here. No other defect is drawn", ["Omphalocele"], "Simplified", ["N11", "N12"], clinical=True),
  shot("S17", "3D", SC, "28", "cut face, slow pull-back from the double sheet to the whole slice", "Payoff, back to normal: the double sheet lights at the back, then the closed wall in front", [], "Simplified", ["N3", "N10"]),
  shot("S18", "check", SC, "28", "cut face, still", "Check 1, labels off, both layers dim; on the reveal the sheet lights along its whole path from wall to gut and back", [], "Simplified", ["N3", "N4"], "part: as S05"),
  shot("S19", "check", DEF, None, "right slice, closed and normal, still", "Check 2, labels off, on the normal closed slice; on the reveal, the loops lie in the cord under the thin cover", [], "Simplified", ["N11"]),
  shot("S20", "host", "host", None, "to camera", "Teaser: Nani asks. No props, no diagram", [], None, ["N2"], "no 3D", key="warm key"),
  shot("SS1", "3D+host", "host / " + SC, "28", "frame 1: the day-28 slice fills the frame; Nani cut-in at ~2 s on her own plate", "Hook: the sheet is lit from frame 1 with one ring on the wall, and the caption 'What holds your gut in place?' is up at 0 s, so it works muted", [], "Simplified", ["N2", "N3"], "yes: an embryo, so the day stamp stays on"),
  shot("SS2", "3D", SC, "28", "cut face: wide → close on the wall (2 cuts)", "The ring starts on the wall sheet; rest dimmed", [], "Simplified", ["N3", "N4"], "part: as S05"),
  shot("SS3", "3D", SC, "28", "cut face, close on the back (2 cuts)", "The ring reaches the back, turns, and runs down toward the gut; the trail stays lit", [], "Simplified", ["N3", "N4"], "part: as S05"),
  shot("SS4", "3D", SC, "28", "cut face, close on the gut (2 cuts), 1.8 s hold", "The ring goes round the gut and back up beside its own trail", [], "Simplified", ["N3", "N4"], "part: as S05"),
  shot("SS5", "3D", SC, "28", "cut face, push-in to the double sheet (2 cuts)", "Two lit lines side by side between the back wall and the gut", [], "Simplified", ["N3"]),
  shot("SS6", "3D+diagram", SC, "28", "cut face, close → wide (2 cuts), 1.5 s hold", "The name lands on the double sheet; one vessel line and one nerve line appear in it. Ends on the whole slice (D9)", ["Dorsal mesentery", "Blood vessel", "Nerve"], "Simplified", ["N6"], "part: as S08"),
  shot("SS7", "endcard", "end card", None, "—", "'Full episode in the app' + chip 'Mesenteries · Part 16'; backdrop = plain colour, no embryo", [], "Simplified", (), "yes"),
]

NEEDS = {
  "N1": "Blender loft: sc-E07.01.01 exists only in the app. S1E11V builds the first Blender version as a shared module and S1E15V reuses it, but row S1E16V lists neither. Add S1E11V to its needs. Keep the scene's own notes on screen: layer thickness not to scale, head-to-tail curl not shown, amnion drawn close and cut short. Step: lock chat + S1E16V.",
  "N2": "Host takes: Nani asks G01, the Short's cut-in and the teaser (S20), in both cameras. She does not jump and holds no prop. Step: S1E16V.",
  "N3": "Parietal and visceral share one scene layer (`lateral`): each needs its own light, and the double sheet needs its own on top of that. Keep both in the mesoderm colour and pattern (B3); tell them apart by light and label, never by a new colour. Step: S1E16V.",
  "N4": "The sheet's path (S05, S18, SS2–SS4). At day 28 the scene draws parietal and visceral as two separate outlines that only just touch where they turn at the back (a seam of about 0.001 mm). Join them in the Blender version, or a close-up says 'two bags'. The ring and its trail follow the free, smooth side that faces the space. One ring at a time. Step: S1E16V (G-Sci on stills).",
  "N5": "S09: at day 28 this sheet is still mesoderm; the serous membrane is what some of its cells become. So the label reads 'Future serous membrane' and lands on the spoken words (set `words`). Step: S1E16V overlay.",
  "N6": "S08 and SS6: one vessel line and one nerve line are a sketch laid over the scene, which shows no vessels or nerves. Neutral `--g-ctx` with a pattern and a label each; no red or blue, no artery named. Lymph vessels are on the card, not said here. Step: S1E16V (G-Sci).",
  "N7": "NEW WORK: body-wall defects diagram. One flat drawing with four states: closed and normal · wall never closed beside the cord (its own drawing, no morph from the closed state) · loops in the cord, then back · loops staying in the cord. It is the trunk slice redrawn at the level of the cord, back side up, in the same layer colours, so the fault reads as a change of the normal (visual-style §14). Drawn by us from the card's words, not from a book figure. No day stamp, no scale bar number; media tag 'Diagram'. No app scene is planned. Step: S1E16V (G-Sci, G-Art).",
  "N8": "HUMANE (playbook §8.5, RULES D6): a clean line drawing in calm colours. Never a baby, a face, skin, blood, wet tissue, a wound edge or a scream-red. No sound effect and no sudden cut on the reveal; music stays level. No real patient image, no case detail beyond 'invented'. Step: S1E16V (G-Art, G-A11y).",
  "N9": "S10: this slice is mid-trunk, further toward the tail than the stomach, so the empty front is right here and only here. Never slide the slice to the stomach: that geometry doesn't exist. If a non-medical viewer misses the point at the animatic, add a small side-view line drawing (long back sheet, short front sheet). Step: S1E16V (G-Learn).",
  "N10": "⚑ D-043 (a), decided: S11 and S17 show the book's closure, at this level, by day 28. Never animate the later muscle spread: it stays in the More line. Check the frames between day 24 and 28, as S1E15's N11 does; reuse its fix. Step: S1E16V + S1E16R (G-Sci).",
  "N11": "Clinical slots: the tag 'Clinical link' stays top-left from S12 to S16. Two slots: S12–S13 and S14–S16. Grammar as visual-style §14: normal, one ring on the step that fails, result, why it matters, back to normal (S17). The honesty tag beside the scale bar stays on as well. Step: S1E16V overlay.",
  "N12": "SIDES: the opening is on the baby's right. Label the side on screen and check it against the scene's own left and right in this view, so no mirror flip slips in. Step: S1E16V (G-Sci).",
  "N13": "Weeks 6–10 are weeks after fertilization, the book's clock. The label reads 'Weeks 6–10', the voice adds 'of development'; no day and no embryo size. Never link this diagram to the day-28 slice by a morph: the events are weeks apart. The gut returning fits the ch08 scene (sc-E08.03.01) but is not taken from it. Step: S1E16V (G-Sci).",
  "N14": "GLOSSARY has no line for: Parietal layer, Visceral layer, Serous membrane, Dorsal mesentery, Amnion, Gastroschisis, Omphalocele. Add them before the overlay is built. Step: lock chat.",
}
for s in SHOTS:
    if s["labels"]: s["needs"].append("N14")

PRONUN = [
  ("parietal", "puh-RY-uh-tul", "pəˈɹaɪətəl"), ("visceral", "VISS-er-ul", "ˈvɪsəɹəl"), ("serous", "SEER-us", "ˈsɪɹəs"),
  ("mesentery", "MEZ-un-tair-ee", "ˈmɛzənˌtɛɹi"), ("gastroschisis", "gas-TROSS-kih-sis", "ɡæsˈtɹɑskɪsɪs"),
  ("omphalocele", "om-FAL-oh-seel", "ɑmˈfæloʊˌsil"), ("amnion", "AM-nee-on", "ˈæmniˌɑn"),
]
LEXICON = ["parietal", "visceral", "serous membrane", "mesentery", "peritoneum", "pleura", "pericardium", "mesothelium", "coelom", "body cavity", "lateral plate", "somatopleure", "splanchnopleure",
  "ectoderm", "mesoderm", "endoderm", "foregut", "midgut", "hindgut", "amnion", "gastroschisis", "omphalocele", "ectopia", "exstrophy", "cantrell", "alpha-fetoprotein", "septum", "chromosome", "ventral", "dorsal", "cranial", "caudal"]
KNOWN = {"general": ["amnion", "umbilical cord"], "short": []}  # amnion: a primer part in S1E13, an earlier Part (spec §3 review rule); card E07.03.02 lists it as known

SPEC = 2
CORE = ["E07.03.01"]
REVIEW = {"general": {}, "short": {}}
PRIMER = {"general": {"parts": [
    {"term": "parietal", "line": "G03", "card": "E07.03.01", "token": "meso", "view": "day 28 slice, still"},
    {"term": "visceral", "line": "G04", "card": "E07.03.01", "token": "meso", "view": "day 28 slice, still; then both in place"}], "hold": 2.0, "target_s": 15}}
IDEAS = {"general": [
    dict(id="S1E16.G.i01", frm="G01", to="G08", objective="Explain that the parietal and visceral layers are one continuous sheet.", check_by="G20", title="One sheet", next_q="So what holds the gut?"),
    dict(id="S1E16.G.i02", frm="G09", to="G13", objective="Locate the dorsal mesentery, the sheet that hangs the gut from the back wall.", check_by="E07.03.01", title="The hanger", next_q="What if the front goes wrong?"),
    dict(id="S1E16.G.i03", frm="G14", to="G18", objective="Tell gastroschisis from omphalocele by cause, position and cover.", check_by="E07.03.02", title="Two babies", next_q="So what holds your gut?"),
    dict(id="S1E16.G.i04", frm="G19", to="G22", objective="Name the sheet that holds the gut at the back.", check_by="E07.03.01", title="Back to our question"),
]}
RETIRED, SHOTS_RETIRED = [], []
VCHECKS = {
  "G20": {"kind": "mcq", "card": "E07.03.01", "q": "q1", "options": ["Two separate bags", "Two loose sheets", "One folded sheet"], "answer": 2,
          "panel": "How are the parietal and visceral layers related?", "why": "They are one sheet. It lines the body wall, turns at the back, and covers the gut, like a fist pushed into a balloon."},
  "G21": {"kind": "mcq", "card": "E07.03.02", "q": "q2", "options": ["Wall never closed", "Gut never returned", "Gut never entered"], "answer": 1,
          "panel": "What went wrong in an omphalocele?", "why": "Gut loops enter the cord normally in weeks 6–10. The fault is that they stay there. In gastroschisis, it is the belly wall that did not close."},
}
# Mary's pauses (respell.json). Words never change.
_P = """When you jump, your gut moves, [pause 200] but it doesn't drop. [pause 500] What holds it in place
The parietal layer: [pause 300] it lines the body wall
And the visceral layer: [pause 300] it covers the gut
They look like two separate bags. [pause 400] Are they
Follow the wall layer. [pause 400] It turns at the back, [pause 300] runs down to the gut, [pause 300] wraps around it, [pause 300] and runs back up
So the two are one sheet, [pause 300] folded back on itself
Push a fist into a balloon. [pause 400] The rubber on your fist and the rubber outside are one piece. [pause 400] It's only a comparison. [pause 500] So what holds the gut
From both layers comes a serous membrane: [pause 400] thin and slippery, [pause 200] so your gut can slide
Look at the back. [pause 400] The sheet runs down, then up: [pause 300] a double sheet, [pause 200] the dorsal mesentery. [pause 500] It hangs the gut from the back wall
Blood vessels and nerves [pause 200] reach the gut through it too
And in front? [pause 500] In this slice, no hanging sheet. [pause 400] There's a short front one, but only near the stomach
So here, a closed body wall keeps the gut in. [pause 500] What if something goes wrong
Imagine two newborns [pause 200] with gut outside the belly, [pause 300] for different reasons
In the first, the belly wall did not close. [pause 500] Bare gut lies beside the umbilical cord, [pause 300] usually on the baby's right. [pause 400] This is gastroschisis
In the second, gut lies in the cord. [pause 500] In weeks six to ten of development, that is normal: [pause 300] it slips in, then goes back. [pause 500] This gut stayed
It lies under the cord's thin cover, the amnion: [pause 500] an omphalocele
Telling them apart matters: [pause 300] an omphalocele often comes with other serious problems
So, what holds your gut in place? [pause 600] The dorsal mesentery at the back, [pause 400] and a closed wall in front
Quick check. [pause 300] Are the two layers two separate bags, [pause 300] two loose sheets, [pause 300] or one folded sheet
And in an omphalocele: [pause 400] the wall never closed, [pause 300] the gut never returned, [pause 300] or it never entered the cord
The short front sheet comes from a plate below the heart. [pause 500] Next: what is that plate
What holds your gut in place? [pause 500] Follow one sheet and find out
This is a slice across an embryo. [pause 400] A thin sheet lines the inside of the body wall
At the back, the sheet turns [pause 400] and runs down to the gut
It wraps around the gut, [pause 300] then runs back up. [pause 400] Still the same sheet
Down, then up: [pause 300] the sheet is double here. [pause 400] It hangs the gut from the back wall
That is your answer: [pause 400] the dorsal mesentery. [pause 500] It brings the gut its blood vessels and nerves too
One folded sheet. [pause 400] It turns at the back wall""".splitlines()
RESPELL = {re.sub(r'\[pause \d+\] ', '', x): x for x in _P}

# Notes for the hand-written docs (table read + storyboard)
SHOT_RULES = [
  "**One scene for all the 3D:** `sc-E07.01.01` (built, V5a) at day 28, *Cut face* view, back side up. S11 alone starts at day 24. Camera numbers are starting points for the animatic.",
  "**3D shots** carry the day and size stamp (≈ 5 mm, CS12 in the scene), scale bar and axes. The diagram carries none of these: it has the media tag 'Diagram' (N7, N13).",
  "**One sheet, one colour:** both layers stay in the mesoderm colour and pattern. Light and labels tell them apart (N3).",
  "**The defects diagram is calm and plain:** no baby, face, skin, blood or wound; no sudden cut or sound on a reveal (N8, playbook §8.5).",
  "**The wall is never shown breaking open.** In S13 the gap is there from the first frame.",
  "**Clinical link** tag from S12 to S16: two slots, one per newborn, then back to normal (S17).",
  "**Said, not drawn:** the jump, the balloon, the sliding gut, the front sheet near the stomach, the plate below the heart.",
  "**Frame rules** (captions, safe areas, label distance) are as in S1E01. Reduced motion: moves become cuts.",
]
NEWWORK = [
  ("Trunk slice, day 28 (and 24 → 28 in S11)", "S01–S11, S17, S18, SS1–SS6", "app scene built (V5a); the Blender version comes with S1E11V", "N1, N3, N4, N10"),
  ("**Body-wall defects diagram** (four states)", "S12–S16, S19", "nothing exists; no app scene planned", "N7, N8, N11, N12, N13"),
  ("The followed line: ring, path and lit trail", "S05, S18, SS2–SS4", "new overlay on the scene", "N4"),
  ("One vessel line and one nerve line", "S08, SS6", "new sketch overlay", "N6"),
  ("Seven glossary terms", "every labelled shot", "missing from GLOSSARY.md", "N14"),
]
LEFT_OUT = [
  "The names peritoneum, pleura, pericardium, mesothelium and ventral mesentery: on the card, not in this cut.",
  "Lymph vessels: they also run in mesenteries.",
  "Ectopia cordis, bladder and cloacal exstrophy, Cantrell pentalogy: on the card, not here.",
  "Rates, death rates, chromosome figures, AFP and scans: on the card, not here.",
  "The front body wall's later muscle layer (D-043 a): the More line of the card.",
  "Diagram: gut loops, cord and wall are not to scale, and other organs are not drawn.",
]
READ_NOTES = [
  "**G01** light and quick, then slow down on 'What holds it in place?'",
  "**G05** a real question. No hint of the answer.",
  "**G06** one breath per step, as if a finger moves along the sheet.",
  "**G08** 'It's only a comparison' is an aside. Then lift for the question.",
  "**G09** stress 'double', then the name.",
  "**G13** drop the pace. The tone turns quiet here, not dark.",
  "**G14–G18** calm and kind, never dramatic. No stress on 'bare'.",
  "**G16** stress 'normal', then 'stayed': the whole difference sits there.",
  "**G19** warm again. It answers G01.",
  "**G20, G21** a short lift on each choice, all three alike.",
]
GLOSS = [
  ("'sheet', 'layer', 'slice'", "all", "The card's General text says 'sheet'; its Check q4 says 'slice'"),
  ("'body wall' for the cavity walls", "G03, G06, R02", "f1: the cavity walls. In this slice that is the body wall"),
  ("'covers the gut'", "G04", "f2: the abdominal organs. The gut is the one in this slice"),
  ("'two separate bags'", "G05, G20", "m1's wrong idea ('sacs')"),
  ("'fist', 'rubber', 'balloon'", "G08", "Analogy from f3. Called a comparison on the spot"),
  ("'double sheet'", "G09, R05", "f4: a double layer"),
  ("'thin and slippery', 'slide'", "G11", "The card's General text, first two sentences [f1]"),
  ("'short front one', 'short front sheet'", "G12, G22", "f7: the ventral mesentery"),
  ("'keeps the gut in'", "G13, G19", "Follows from f1 and f3: where the belly wall fails to close, gut comes out"),
  ("'bare'", "G15", "f4 of card E07.03.02: no covering"),
  ("'of development'", "G16", "The book's clock: weeks after fertilization, not weeks of pregnancy"),
  ("'thin cover'", "G17", "Card E07.03.02's General text"),
  ("'a plate below the heart'", "G22", "The card's MBBS text for the septum transversum [f8]. The name is left for S1E17"),
]
CARDQ = {"i02": "q4", "i03": "q1–q3", "i04": "q4"}  # which card Check tests an idea
