# S1E17 Septum transversum — the one source of the scripts and shot list (S1E17P, Bio · Episode · S1E17 script, 24 Dec 2026).
# EDIT: lines live here; build.py --episode S1E17 renders the JSON + docs. Same shape as s1e14_data.py and s1e15_data.py, spec 2.
# Facts: only E07.04.01 (T) and E07.04.02 (P), both on main since 28 Dec 2026 (CK1). `draft_dep` marks lines whose words lean on their exact wording.
# E07.04.02 f12 (✚, placeholder registry ids until XR11B2) is NOT used. The voice gives the pleuropericardial membranes no date: "later" only (owner, 24 Dec 2026).
# Stamps show the key of the embryo in the frame (S-D rows D1-D3, E07.05). They make no claim about when the membranes form (owner, 24 Dec 2026).
# `rows` = scene-fact rows (v5-scene-facts-draft S-C, S-D; "ch07" = dossier ch07 §1): they give a picture its day, never a spoken fact.

EPISODE, TITLE = "S1E17", "Septum transversum"
WPM = 143  # planning rate, as S1E01; the table read adds an estimate in Mary's voice (D-138)

PROFILES = {
  "general": {"name": "General Lesson cut", "frame": "16:9 (1920×1080 master, 1280×720 ship)", "level": "General", "depth": "Tier B cards, core ideas only",
              "type": "Mystery, the wall with two gaps", "length_target": [100, 190], "language": "English", "host": "Nani (H-a)"},
  "short": {"name": "9:16 Short", "frame": "9:16 (1080×1920 master, 720×1280 ship)", "level": "General / pre-med", "depth": "one idea",
            "type": "Short (6 × 8 s)", "length_target": [44, 60], "language": "English", "host": "Nani (H-a)"},
}

T = lambda s: [f"E07.04.01#{x}" for x in s.split()]   # the septum card
P = lambda s: [f"E07.04.02#{x}" for x in s.split()]   # the heart's-room card

GENERAL = [
  # Cold open — one line, ≤ 10 s
  dict(id="G01", seg="Open", shot="S01", text="Your heart, lungs and gut each have a room of their own. But they began in one space. What built the walls?", facts=P("f4 f7") + T("f8"), rows=["A3"], hold=1.0, kind="question"),
  # Meet the parts — names and looks only
  dict(id="G02", seg="Open", shot="S02", text="To answer that, meet two parts.", facts=[], hold=0.3, kind="primer"),
  dict(id="G03", seg="Open", shot="S02", text="The mesoderm: the embryo's middle layer.", facts=T("f1"), hold=0.5, kind="primer"),
  dict(id="G04", seg="Open", shot="S03", text="And the septum transversum: a thick plate of mesoderm, close to the heart.", facts=T("f1 f2"), rows=["C2"], new=["septum transversum"], hold=2.0, kind="primer"),
  # 1 — the first wall
  dict(id="G05", seg="1 The first wall", shot="S04", text="From about day twenty-two, the head end curls under, and the plate swings with it.", facts=T("f3"), rows=["C2", "C3"], hold=1.0, draft_dep=True),
  dict(id="G06", seg="1 The first wall", shot="S04", text="By about day twenty-eight it lies below the heart: the first wall between chest and belly.", facts=T("f3 f1 m2"), rows=["C4"], hold=1.5, draft_dep=True),
  dict(id="G07", seg="1 The first wall", shot="S05", text="The liver grows into it by about week five, and gets its supporting tissue there.", facts=T("f4 f5"), rows=["C5"], hold=0.8),
  dict(id="G08", seg="1 The first wall", shot="S05", text="And the diaphragm, your main breathing muscle, will form on it.", facts=T("f7"), rows=["C5"], hold=0.6, draft_dep=True),
  dict(id="G09", seg="1 The first wall", shot="S06", text="So, a wall. Does it shut the chest off from the belly?", facts=[], hold=2.0, kind="question"),
  # 2 — two gaps
  dict(id="G10", seg="2 Two gaps", shot="S07", text="Not fully. On each side of the gut tube, a channel is still open.", facts=T("f8 m2"), rows=["D1"], hold=1.2),
  dict(id="G11", seg="2 Two gaps", shot="S07", text="Picture a pipe passing a wall, with a gap on each side. The pipe is the gut tube.", facts=T("f8"), rows=["D1"], hold=1.0, kind="analogy"),
  dict(id="G12", seg="2 Two gaps", shot="S08", text="Through these channels, chest and belly still connect. But what grows into them?", facts=T("f8") + P("f1"), rows=["D1"], hold=2.0),
  # 3 — a room for the heart
  dict(id="G13", seg="3 The heart's room", shot="S09", text="The lung buds: the first, tiny lungs. But they share one room with the heart.", facts=P("f1 f4"), rows=["ch07 ~5 wk"], new=["lung buds"], hold=1.0),
  dict(id="G14", seg="3 The heart's room", shot="S10", text="Soon they outgrow the channels, and push out into the body wall, the sides of the chest.", facts=P("f2"), rows=['D1', 'D2'], hold=1.0),
  dict(id="G15", seg="3 The heart's room", shot="S10", text="They split it: its outer part stays, its inner part becomes a sheet on each side.", facts=P("f3"), rows=['D1', 'D2'], hold=1.5, draft_dep=True),
  dict(id="G16", seg="3 The heart's room", shot="S11", text="These are the pleuropericardial membranes: pleuro for the lungs, pericardial for the heart.", facts=P("f3 f7"), rows=['D2'], new=["pleuropericardial membranes"], hold=1.5),
  dict(id="G17", seg="3 The heart's room", shot="S12", text="They carry large veins. As the heart moves down, the veins pull the sheets inward.", facts=P("f5 f6"), rows=['D2'], hold=1.0, draft_dep=True),
  dict(id="G18", seg="3 The heart's room", shot="S13", text="Later, the sheets join, closing against the lung roots too. A second wall: the heart is sealed in.", facts=P("f7"), rows=['D2', 'D3'], hold=2.0, draft_dep=True),
  # Close — payoff, adult anchor, 2 Checks, teaser
  dict(id="G19", seg="Close", shot="S14", text="What built the walls? The curling head carried in the first. The growing lungs freed two sheets: the second wall.", facts=T("f3") + P("f3 f7"), rows=['C4', 'D3'], hold=1.2, draft_dep=True),
  dict(id="G20", seg="Close", shot="S14", text="Today, the sheets are your heart's tough outer sac.", facts=P("f8"), rows=['D3'], hold=2.0),
  dict(id="G21", seg="Close", shot="S15", text="With the first wall, the septum transversum, in place, where do chest and belly connect: nowhere, through its centre, or beside the gut?", facts=[], hold=4.0, kind="check", check="card E07.04.01 q1 (refutes m2); chips 'Nowhere' / 'Through its centre' / 'Beside the gut'"),
  dict(id="G21a", seg="Close", shot="S15", text="Beside the gut: a channel on each side.", facts=T("f8 m2"), rows=["D1"], hold=2.0, kind="reveal"),
  dict(id="G22", seg="Close", shot="S16", text="What walls the heart off from the lungs: the growing lungs, two sheets, or the diaphragm?", facts=[], hold=4.0, kind="check", check="card E07.04.02 q1 (refutes m1); chips 'The growing lungs' / 'Two sheets' / 'The diaphragm'"),
  dict(id="G22a", seg="Close", shot="S16", text="Two sheets from the body wall, freed by the lungs.", facts=P("f3 f7 m1"), rows=['D3'], hold=2.0, kind="reveal"),
  dict(id="G23", seg="Close", shot="S17", text="But in the embryo, each lung's space still opens into the belly. Next: what closes those gaps?", facts=P("f11"), hold=1.0, kind="teaser"),
]

SHORT = [
  dict(id="R01", seg="Ch1 hook", shot="SS1", text="What first divided your chest from your belly? A wall that wasn't fully shut.", facts=T("f1 f8"), rows=["D1"], hold=0.8, kind="question"),
  dict(id="R02", seg="Ch2", shot="SS2", title="A THICK PLATE", text="In the early embryo, a thick plate of tissue lies close to the heart: the septum transversum.", facts=T("f1 f2"), rows=["C2"], new=["septum transversum"], hold=1.2),
  dict(id="R03", seg="Ch3", shot="SS3", title="THE HEAD CURLS", text="As the head curls under, the plate swings below the heart, by about day twenty-eight.", facts=T("f3"), rows=["C2", "C3", "C4"], hold=1.5, draft_dep=True),
  dict(id="R04", seg="Ch4", shot="SS4", title="A BUSY WALL", text="The liver grows into it. And your main breathing muscle, the diaphragm, will form on it.", facts=T("f4 f7"), rows=["C5"], hold=1.2, draft_dep=True),
  dict(id="R05", seg="Ch5", shot="SS5", title="TWO GAPS", text="But look beside the gut tube. A channel on each side still joins chest and belly.", facts=T("f8 m2"), rows=["D1"], hold=1.8),
  dict(id="R06", seg="Ch6 payoff", shot="SS6", title="NOT SHUT YET", text="So the first wall doesn't shut the chest off. Other sheets will close those gaps later.", facts=T("m2"), rows=["D1"], hold=1.8, draft_dep=True),
  dict(id="R07", seg="End card", shot="SS7", text="Full episode in the app.", facts=[], hold=1.0, kind="endcard"),
]
SCRIPTS = {"general": GENERAL, "short": SHORT}

F = "sc-E06.03.01"          # body folding, midsagittal half (V5d, planned, not built)
TR = "sc-E07.01.01"         # trunk slice (V5a, built)
NEW = "new: chest slice"    # no app scene planned: built for this episode (N4)
def shot(id, kind, scene, day, view, what, labels, tag, needs=(), covered="yes", **k):
    return dict(id=id, kind=kind, scene=scene, day=day, view=view, what=what, labels=list(labels), tag=tag, needs=list(needs), covered=covered, **k)
CS = "chest slice, back side up (as sc-E07.01.01)"
NO = "no: new work"
SHOTS = [
  shot("S01", "host+3D", "host / " + TR, "20", "Nani to camera on her own plate; hard cut at 'But they began' to the cut face, both sides (az 180, el 8)", "Nani asks. Then the day-20 slice: the one space, seen on both sides, before the first wall is in place. Same picture as S1E15 S09", [], "Simplified", ["N1", "N10"], reuse="S1E15/S09", key="Nani: warm key, no tokens on screen"),
  shot("S02", "3D", TR, "18", "cut face (az 180, el 8), still", "Primer 1: all three mesoderm strips on both sides lit, rest dimmed. Same picture as S1E15 S03", ["Mesoderm"], "Simplified", ["N2"], reuse="S1E15/S03"),
  shot("S03", "3D", F, "22", "midsagittal half, head on the left, still", "Primer 2: the septum transversum alone is lit, the heart beside it dimmed. 2 s hold", ["Septum transversum"], "Simplified", ["N2", "N3"], "planned (V5d)"),
  shot("S04", "3D", F, "22→24→28", "midsagittal half, head on the left, still; the frame widens with the embryo", "One take: the head end curls under and the plate swings with it, to lie below the heart; 1.5 s hold at day 28. The label is carried from S03 without a new fade-in", ["Septum transversum"], "Time compressed", ["N3", "N9"], "planned (V5d)"),
  shot("S05", "3D", F, "35", "same side, closer on the plate, slow push-in", "Liver cords inside the plate; at G08 the plate is ringed. The diaphragm is said, not drawn", ["Liver"], "Simplified", ["N3", "N8"], "planned (V5d)"),
  shot("S06", "3D", F + " → chest slice", "35", "from the side view, the cut plane drops across the chest and the camera turns to face it; the turn ends before the 2 s hold", "The question. The plate stays lit through the turn, so it reads as the same wall. The back edge, where the channels are, stays out of frame", [], "Simplified", ["N3", "N4", "N5", "N6"], "part: the side view can't show left and right of the gut tube", stamp="Day 35 · ≈ 7–10 mm", rows=['C5', 'D1']),
  shot("S07", "3D", NEW, "week 5", CS + ", tilted to look down on the plate; a short last tilt lands on 'On each side', then still", "The plate as a floor. The gut tube runs down behind its back edge, joined to the back wall, with an open channel on each side. One ring steps from one channel to the other. The compared wall and pipe are not drawn. A low ridge on each side where in view, unlabelled", ["Gut tube"], "Simplified", ["N4", "N5"], NO, stamp="Week 5 · ≈ 7–10 mm", rows=['D1']),
  shot("S08", "3D", NEW, "week 5", "same camera, slow move to one channel; settles before the hold", "A see-through path runs down a channel from the chest space to the belly space, then the other one. Nothing grows in yet. A low ridge on each side where in view, unlabelled", [], "Simplified", ["N4", "N5"], NO, stamp="Week 5 · ≈ 7–10 mm", rows=['D1']),
  shot("S09", "3D", NEW, "week 5", CS + ", still", "The two lung buds, lit, growing down and outward into the channels from in front of the gut tube. The heart is in view in front, in the same space. A low ridge stands on each side, unlabelled", ["Lung buds"], "Simplified", ["N4", "N6"], NO, stamp="Week 5 · ≈ 7–10 mm", rows=['D1', 'ch07 ~5 wk']),
  shot("S10", "3D", NEW, "week 5→6", CS + ", closer on one side, then both", "The low ridge of S09 stands on each side, in front of the lung. The lungs swell behind it into the body wall; the wall splits into an outer part and an inner sheet that extends the ridge", ["Body wall"], "Time compressed", ["N4", "N6", "N7"], NO, tag_also="Simplified", stamp="Week 5 · ≈ 7–10 mm → Week 6 · ≈ 9–14 mm", rows=['D1', 'D2']),
  shot("S11", "3D", NEW, "week 6", CS + ", still", "The two sheets lit, everything else dimmed", ["Pleuropericardial membranes"], "Simplified", ["N6", "N7", "N8"], NO, stamp="Week 6 · ≈ 9–14 mm", rows=['D2']),
  shot("S12", "3D", NEW, "week 6", "same camera, still", "The large vein in each sheet moves toward the middle; the sheets follow and thin out", ["Large veins"], "Time compressed", ["N6", "N7", "N8"], NO, tag_also="Simplified", stamp="Week 6 · ≈ 9–14 mm", rows=['D2']),
  shot("S13", "3D", NEW, "week 6→7", "same camera, still; ends on the section (D9)", "The sheets meet and close against the lung roots, ringed as they are named. The stamp changes to Week 7 while the sheets are still apart; they join only under Week 7. 2 s hold: one closed heart space, and two lung spaces still visibly open to the belly", [], "Time compressed", ["N6", "N7"], NO, tag_also="Simplified", stamp="Week 6 · ≈ 9–14 mm → Week 7 · ≈ 13–22 mm", rows=['D2', 'D3']),
  shot("S14", "3D", F + " → chest slice", "28 → week 7", "split in time, not in frame: the day-28 side view, then a cut to the sealed chest slice", "Payoff: the plate is ringed through 'the first'; the cut comes on 'The growing lungs' and the sheets are ringed through 'the second wall'. The lung spaces stay open to the belly. At G20 only the sheets stay lit. No adult heart is drawn", [], "Simplified", ["N3", "N6", "N7"], "part: side view planned (V5d); slice is new work", stamp="Day 28 · ≈ 4–6 mm, then Week 7 · ≈ 13–22 mm", rows=['C4', 'D3']),
  shot("S15", "check", NEW, "week 5", "holds the end frame of S06 for the question; on the reveal, cuts to the view of S07", "Check 1: labels and rings off, the plate in view, its back edge out of frame. On the reveal both channels light up. A low ridge on each side where in view, unlabelled", [], "Simplified", ["N4", "N5"], NO, stamp="Week 5 · ≈ 7–10 mm", rows=['D1']),
  shot("S16", "check", NEW, "week 7", "as S13, still", "Check 2 on the sealed slice, labels off, nothing lit; on the reveal the two sheets light up. The lung spaces stay open to the belly", [], "Simplified", ["N6", "N7"], NO, stamp="Week 7 · ≈ 13–22 mm", rows=['D3']),
  shot("S17", "host", "host", None, "to camera", "Teaser: Nani asks. No props, no diagram", [], None, ["N1"], "no 3D", key="warm key"),
  shot("SS1", "host+3D", "new: chest slice / host", "week 5", "frame 1: the plate fills the frame, back edge out of view, no rings; Nani cut-in at ~1.5 s", "Hook: works muted from 0 s. The channels are kept for SS5", [], "Simplified", ["N1", "N4", "N5"], NO, stamp="Week 5 · ≈ 7–10 mm", rows=['D1']),
  shot("SS2", "3D", F, "22", "midsagittal half, still → closer (2 cuts)", "The plate lit beside the heart", ["Septum transversum"], "Simplified", ["N3"], "planned (V5d)"),
  shot("SS3", "3D", F, "22→24→28", "midsagittal half, still", "The curl; the plate swings below the heart", [], "Time compressed", ["N3", "N9"], "planned (V5d)"),
  shot("SS4", "3D", F, "35", "closer on the plate, slow push-in", "Liver cords inside the plate; the plate is ringed at 'form on it'", [], "Simplified", ["N3"], "planned (V5d)"),
  shot("SS5", "3D", NEW, "week 5", "as S07 (2 cuts: wide → one channel, then the other)", "An open channel on each side of the gut tube, ringed in turn. A low ridge on each side where in view, unlabelled", ["Gut tube"], "Simplified", ["N4", "N5"], NO, stamp="Week 5 · ≈ 7–10 mm", rows=['D1']),
  shot("SS6", "3D", NEW, "week 5", "as S08, 1.8 s hold", "The path still runs from chest to belly. The later sheets are said, not drawn. A low ridge on each side where in view, unlabelled", [], "Simplified", ["N4", "N5"], NO, stamp="Week 5 · ≈ 7–10 mm", rows=['D1']),
  shot("SS7", "endcard", "end card", None, "—", "'Full episode in the app' + chip 'Septum transversum · Part 17'; plain backdrop", [], None, (), "yes"),
]

NEEDS = {
  "N1": "Host takes: Nani asks G01, the Short's cut-in and the teaser (S17), in both cameras. Same rig as S1E01. Step: S1E17V.",
  "N2": "Primer: the mesoderm in S02 and the plate in S03 share one colour token, because the plate is mesoderm. Check at 210 px high that the plate stands out from the mesoderm around it. Dim the notochord in S02: same colour, not one of the strips. Step: S1E17V animatic (G-Art).",
  "N3": "Side view sc-E06.03.01 (V5d) is planned, not built. V5d must give: the septum transversum as its own layer with an anchor, at days 22, 24, 28 and 35; the heart in its space; liver cords inside the plate at day 35. S1E13V builds the Blender version. Row S1E17V doesn't list S1E13V as a need: add it. Step: lock chat + V5d.",
  "N4": "NEW WORK, chest slice, base model. No app scene is planned. A cut across the chest, back side up as in sc-E07.01.01: body wall, heart in front, the plate as a floor below it, the gut tube running down behind the plate's back edge on its own sheet from the back wall, one open channel on each side of the gut tube. Follow the cut-face direction of sc-E07.01.01, and state left and right with the axes. V5e's sc-E07.05.01 (day ~32) also draws the plate and both channels, from below: share that geometry if V5e is built first. Step: S1E17V (G-Sci on stills).",
  "N5": "The channels (pericardioperitoneal canals) are open passages beside the gut tube, behind the plate, never holes in the plate. The plate never rings the gut tube. They must be open from the chest space to the belly space in every frame. The on-screen name is left to the cards. Stamp: 'Week 5 · ≈ 7–10 mm' (S-D row D1). Step: S1E17V (G-Sci).",
  "N6": "Stamps (owner, 24 Dec 2026): each frame carries the week and size of the embryo in it, from the S-D rows [E07.05]: D1 'Week 5 · ≈ 7–10 mm', D2 'Week 6 · ≈ 9–14 mm', D3 'Week 7 · ≈ 13–22 mm', with the scale bar. The stamp dates the embryo, not the membranes: no label, title or voice line ties a week to them. Draw a low ridge on each side in every chest slice where it would be in view, from week 5 on, so it never pops in between two stamps. 'Not to scale' only on a frame where the size doesn't apply, such as an enlarged part. CHECK in week 7 frames (S13, S14, S16): row D3 has the channels closed at about day 46, but this story needs them open to the belly (G23). Keep them open: the card has them closing by week 7 (E07.05.01 f3; the date is from Larsen, D-152), and the research pack §5 4b counts most human embryos still open at CS18 and moves D3 to about day 49. So these frames show a week 7 embryo before the channels close. Don't write 'early' or a day. S13: the stamp changes to Week 7 while the sheets are still apart; they join only under Week 7. Step: S1E17V overlay + G-Sci on stills.",
  "N7": "NEW WORK, pleuropericardial membranes: a low ridge on each side in the shared chest space (E07.04.02 f4), then the lung buds swelling behind it into the body wall; the wall splitting into an outer part and an inner sheet that extends the ridge; a large vein (common cardinal) in each sheet moving inward; the sheets thinning, then joining each other and the lung roots. End state: one heart space, two lung spaces, and both lung spaces still open to the belly. The lungs push the wall apart; they never become the wall. Step: S1E17V (G-Sci on stills of S10, S12, S13).",
  "N8": "Labels: 'Pleuropericardial membranes' is long for a phone frame, so test it at 210 px. 'Large veins' is the plain name for the common cardinal veins. GLOSSARY.md has no line for Septum transversum, Lung buds or Pleuropericardial membranes: add them before the overlay. The phrenic nerves run in the sheets too: leave them out of the picture, because the voice doesn't name them. Step: lock chat + S1E17V.",
  "N9": "S04, SS3: S-C has a day-24 key between 22 and 28. Its liver bud (day 24 to 26, D-074 e) may show, unlabelled; the voice speaks of the liver only from day 35. Check the frames between keys: the plate swings with the head end, it doesn't slide or grow there. Step: S1E17V (G-Sci on stills).",
  "N10": "S01 cuts to S1E15's picture of the one space (day 20, trunk level), a key before the first wall comes into place. If S1E16's script changes the hand-over, revisit it. Step: S1E17V.",
}
# spoken text -> the same words with pauses for Mary; written to respell.json by the script chat
PAUSES = {
  "G01": "Your heart, lungs and gut each have a room of their own. [pause 700] But they began in one space. [pause 600] What built the walls?",
  "G03": "The mesoderm: [pause 300] the embryo's middle layer.",
  "G04": "And the septum transversum: [pause 400] a thick plate of mesoderm, [pause 200] close to the heart.",
  "G05": "From about day twenty-two, [pause 300] the head end curls under, [pause 300] and the plate swings with it.",
  "G06": "By about day twenty-eight it lies below the heart: [pause 500] the first wall between chest and belly.",
  "G07": "The liver grows into it by about week five, [pause 400] and gets its supporting tissue there.",
  "G08": "And the diaphragm, [pause 200] your main breathing muscle, [pause 200] will form on it.",
  "G09": "So, a wall. [pause 600] Does it shut the chest off from the belly?",
  "G10": "Not fully. [pause 500] On each side of the gut tube, [pause 300] a channel is still open.",
  "G11": "Picture a pipe passing a wall, [pause 400] with a gap on each side. [pause 600] The pipe is the gut tube.",
  "G12": "Through these channels, chest and belly still connect. [pause 500] But what grows into them?",
  "G13": "The lung buds: [pause 400] the first, tiny lungs. [pause 500] But they share one room with the heart.",
  "G14": "Soon they outgrow the channels, [pause 300] and push out into the body wall, [pause 200] the sides of the chest.",
  "G15": "They split it: [pause 400] its outer part stays, [pause 300] its inner part becomes a sheet on each side.",
  "G16": "These are the pleuropericardial membranes: [pause 400] pleuro for the lungs, [pause 300] pericardial for the heart.",
  "G17": "They carry large veins. [pause 400] As the heart moves down, [pause 200] the veins pull the sheets inward.",
  "G18": "Later, [pause 200] the sheets join, closing against the lung roots too. [pause 500] A second wall: [pause 300] the heart is sealed in.",
  "G19": "What built the walls? [pause 500] The curling head carried in the first. [pause 400] The growing lungs freed two sheets: [pause 200] the second wall.",
  "G21": "With the first wall, [pause 200] the septum transversum, [pause 200] in place, where do chest and belly connect: [pause 300] nowhere, [pause 200] through its centre, [pause 200] or beside the gut?",
  "G21a": "Beside the gut: [pause 300] a channel on each side.",
  "G22": "What walls the heart off from the lungs: [pause 300] the growing lungs, [pause 200] two sheets, [pause 200] or the diaphragm?",
  "G22a": "Two sheets from the body wall, [pause 300] freed by the lungs.",
  "G23": "But in the embryo, [pause 200] each lung's space still opens into the belly. [pause 500] Next: what closes those gaps?",
  "R01": "What first divided your chest from your belly? [pause 400] A wall that wasn't fully shut.",
  "R02": "In the early embryo, a thick plate of tissue lies close to the heart: [pause 400] the septum transversum.",
  "R03": "As the head curls under, [pause 300] the plate swings below the heart, [pause 300] by about day twenty-eight.",
  "R04": "The liver grows into it. [pause 400] And your main breathing muscle, the diaphragm, will form on it.",
  "R05": "But look beside the gut tube. [pause 600] A channel on each side still joins chest and belly.",
  "R06": "So the first wall doesn't shut the chest off. [pause 500] Other sheets will close those gaps later.",
}
PRONUN = [
  ("septum transversum", "SEP-tum trans-VER-sum", "ˈsɛptəm tɹænzˈvɜɹsəm"), ("mesoderm", "MEZ-oh-derm", "ˈmɛzəˌdɜɹm"),
  ("pleuropericardial", "PLOOR-oh-pair-ih-KAR-dee-ul", "ˌplʊɹoʊˌpɛɹɪˈkɑɹdiəl"), ("pleuro", "PLOOR-oh", "ˈplʊɹoʊ"),
  ("pericardial", "pair-ih-KAR-dee-ul", "ˌpɛɹɪˈkɑɹdiəl"), ("diaphragm", "DY-uh-fram", "ˈdaɪəˌfɹæm"),
]
LEXICON = ["septum transversum", "septum", "mesoderm", "ectoderm", "endoderm", "pericardioperitoneal", "pleuroperitoneal", "pleuropericardial membranes", "pericardial", "pleural", "phrenic", "cardinal vein", "sinus venosus",
  "foregut", "mesentery", "lung bud", "central tendon", "fibrous pericardium", "superior vena cava", "mesenchyme", "peritoneal", "somite", "cranial", "caudal", "ventral", "dorsal", "yolk sac", "thoracic"]
KNOWN = {"general": [], "short": []}

SPEC = 2
CORE = ["E07.04.01", "E07.04.02"]
_P0 = "E00.01.04"
REVIEW = {"general": {"mesoderm": _P0}, "short": {}}
PRIMER = {"general": {"parts": [
    {"term": "mesoderm", "line": "G03", "card": _P0, "token": "meso", "view": "day 18 slice, still"},
    {"term": "septum transversum", "line": "G04", "card": "E07.04.01", "token": "meso", "view": "day 22 side view, still"}], "hold": 2.0, "target_s": 15}}
IDEAS = {"general": [
    dict(id="S1E17.G.i01", frm="G01", to="G09", objective="Say what the septum transversum does for the liver and the diaphragm.", check_by="E07.04.01", title="The first wall", next_q="Does it shut the chest off?"),
    dict(id="S1E17.G.i02", frm="G10", to="G12", objective="Say where the chest and belly still connect past the septum transversum.", check_by="G21", title="Two gaps", next_q="What grows into the channels?"),
    dict(id="S1E17.G.i03", frm="G13", to="G18", objective="Say what walls the heart off from the lungs.", check_by="G22", title="The heart's room", next_q="So what built the walls?"),
    dict(id="S1E17.G.i04", frm="G19", to="G23", objective="Put the steps of the second wall in order, from lung buds to sealed heart.", check_by="E07.04.02", title="Back to our question"),
]}
RETIRED, SHOTS_RETIRED = [], []
VCHECKS = {
  "G21": {"kind": "mcq", "card": "E07.04.01", "q": "q1", "options": ["Nowhere", "Through its centre", "Beside the gut"], "answer": 2,
          "panel": "With the first wall in place, where do chest and belly connect?", "why": "The septum transversum divides them only in part. A channel stays open on each side of the gut tube for a while."},
  "G22": {"kind": "mcq", "card": "E07.04.02", "q": "q1", "options": ["The growing lungs", "Two sheets", "The diaphragm"], "answer": 1,
          "panel": "What closes the heart off from the lungs?", "why": "The lungs take up space but don't build the wall. Two sheets from the body wall, the pleuropericardial membranes, join up and do."},
}

# ---------- lists for the docs ----------
SHOT_RULES = [
  "**Two pictures, one hand-over.** Idea 1 uses the side view `sc-E06.03.01` (planned, V5d), days 22 to 35. Ideas 2 and 3 use a new **chest slice**. S06 turns the viewer from one to the other.",
  "**Same way up:** every slice has the back side up, as in `sc-E07.01.01`. Every 3D shot carries axes.",
  "**Stamps:** every embryo shot carries day or week, and size. Chest slice: week 5, 6 or 7 with the size from S-D rows D1 to D3 [E07.05]. **The stamp dates the embryo in the frame, not the membranes** (N6).",
  "**The channels are beside the gut tube**, one on each side, and stay open to the belly to the last frame (N5).",
  "**Said, not drawn:** the wall and pipe comparison, the diaphragm, the adult heart sac, the sheets that close the gaps later.",
  "**The accent ring means 'look here'**, one at a time.",
  "**Frame rules** (captions, safe areas, label distance) are as in S1E01. Reduced motion: moves become cuts.",
]
NEWWORK = [
  ("Chest slice, base: body wall, heart, gut tube, plate as a floor, two open channels", "S06-S09, S14-S16, SS1, SS5, SS6", "no app scene; V5e's `sc-E07.05.01` will draw the plate and channels from below", "N4, N5"),
  ("**Pleuropericardial membranes:** lungs push into the wall, wall splits, sheets move in and join", "S10-S14, S16", "**no app scene planned; new for this episode**", "N6, N7, N8"),
  ("Turn from side view to chest slice", "S06", "new camera move across two models", "N4"),
  ("Side view with the septum transversum, days 22 to 35", "S03-S06, S14, SS2-SS4", "app scene `sc-E06.03.01` planned (V5d); Blender version comes with S1E13V", "N3, N9"),
  ("Trunk slice, days 18 and 20", "S01, S02", "app scene built (V5a); Blender version comes with S1E11V; same pictures as S1E15", "N2, N10"),
]
LEFT_OUT = [
  "**Central tendon (D-043 c).** Not said. The card gives the book's answer: it comes from the pleuroperitoneal membranes, which grow over the septum transversum. Moore and Larsen give the septum transversum instead. The voice only says the diaphragm forms on the plate, which is the card's f7.",
  "**Ventral mesentery** (f6): it belongs to the mesentery story, S1E16.",
  "**Names left to the cards:** pericardioperitoneal canals, pleuropericardial folds, common cardinal veins, phrenic nerves, sinus venosus, pericardial and pleural cavities, fibrous pericardium.",
  "**The dated line** (E07.04.02 f12): not used anywhere, this description included.",
  "**Pleuroperitoneal folds:** the chest slice leaves them out, although the book already draws them in week 5. They are S1E18's story. Those shots are tagged 'Simplified'.",
  "The septum transversum can be recognised from stage 9 (E07.04.01 f10, More only): not said.",
]
READ_NOTES = [
  "**G01** three equal beats: heart, lungs, gut.",
  "**G06** pause before 'the first wall': it answers half of G01.",
  "**G09, G10** 'So, a wall.' settles; 'Not fully.' turns it. Lean on 'fully'.",
  "**G11** light. Stress 'gap'.",
  "**G16** slowest line of the cut. Give 'pleuropericardial' its full length.",
  "**G18** 'A second wall' answers G06. 'Sealed in' lands alone, then the 2 s hold.",
  "**G19** stress 'first' and 'second'.",
  "**G21, G22** a short lift on each choice, same weight on all three.",
  "**G23** a question, light, not a cliffhanger voice.",
]
GLOSS = [
  ("'the embryo's middle layer'", "G03", "Card E00.01.04 f3 (Part 0). Card E07.04.01's General text says 'middle-layer tissue (mesoderm)'"),
  ("'room', 'wall', 'sealed'", "G01, G06, G09, G18-G22", "Everyday words for cavity, partition and closed off. The card's title is 'A separate room for the heart'"),
  ("'gut' has a room", "G01", "The belly cavity. The day-20 picture shows the one space before the first wall is in place (S-A row A3)"),
  ("'began in one space'", "G01", "f4: heart and lungs share one chest cavity. E07.04.01 f8: that cavity still connects with the belly"),
  ("'plate', 'chest', 'belly'", "G04-G12, R01-R06", "The card's own words"),
  ("'supporting tissue'", "G07", "The card's gloss for connective tissue"),
  ("'channels', 'gaps'", "G10-G14, R01, R05, R06", "The pericardioperitoneal canals. The card's General text says 'two channels'"),
  ("a pipe passing a wall", "G11", "Analogy for f8. The pipe is the gut tube, said aloud. It passes behind the plate, with a channel on each side; the plate never rings it"),
  ("'the sides of the chest'", "G14", "Gloss for body wall at this level. f3: its outer part stays as the chest wall"),
  ("'tiny lungs'", "G13", "The card's General text: 'the first small lungs'"),
  ("'pleuro for the lungs, pericardial for the heart'", "G16", "Word roots. f7 has the pericardial cavity for the heart and the pleural cavities for the lungs"),
  ("'large veins'", "G17", "The card's General text, for the common cardinal veins"),
  ("'the veins pull the sheets inward'", "G17", "f6: the veins move toward the midline and the membranes are pulled along"),
  ("'lung roots'", "G18", "f7. No gloss in the voice; ringed in S13"),
  ("'curling head'", "G05, G19, R03", "f3: folding of the head end"),
  ("'freed'", "G19, G22a", "The card's General text: the lungs' growth 'frees two sheets'"),
]
CARDQ = {"i01": "q2, q3", "i04": "q2"}
