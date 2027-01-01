# S1E05 Streak position decides mesoderm type — the one source of the scripts and shot list (S1E05P, Bio · Episode · S1E05 script, 23 Dec 2026).
# EDIT: lines live here; build.py (episode argument: step EPT) renders the JSON + docs. Same shape as s1e03_data.py, spec 2.
# Facts: only E05.04.01 and E05.04.02. E05.04.02 came to main on 28 Dec 2026 (CK1): `draft_dep` marks each line whose words lean on its exact wording.
# Plain-word glosses that are not card facts are listed in studio-docs/episodes/S1E05/table-read.md.

EPISODE, TITLE = "S1E05", "Streak position decides mesoderm type"
WPM = 143  # planning rate, as S1E01; the table read adds an estimate in Mary's voice (D-138)

PROFILES = {
  "general": {"name": "General Lesson cut", "frame": "16:9 (1920×1080 master, 1280×720 ship)", "level": "General", "depth": "Tier A + B core",
              "type": "Puzzle, walk the streak", "length_target": [100, 190], "language": "English", "host": "Nani (H-a)"},
  "short": {"name": "9:16 Short", "frame": "9:16 (1080×1920 master, 720×1280 ship)", "level": "General / pre-med", "depth": "one idea",
            "type": "Short (6 × 8 s)", "length_target": [44, 60], "language": "English", "host": "Nani (H-a)"},
}

E1 = lambda *n: [f"E05.04.01#{i}" for i in n]   # what each layer builds (on main)
E2 = lambda *n: [f"E05.04.02#{i}" for i in n]   # where a cell goes in

GENERAL = [
  # Cold open — one line, ≤ 10 s
  dict(id="G01", seg="Open", shot="S01", text="The cells behind your backbone and kidneys slipped in through one groove in the early embryo. What set them apart?", facts=E2("f3", "f4", "f8"), hold=1.0, kind="question"),
  # Meet the parts — names and looks only
  dict(id="G02", seg="Open", shot="S02", text="To answer that, meet three parts.", facts=[], hold=0.3, kind="primer"),
  dict(id="G03", seg="Open", shot="S02", text="The primitive streak: the groove cells go in through.", facts=E1("f1") + E2("f1"), hold=0.3, kind="primer"),
  dict(id="G04", seg="Open", shot="S03", text="The primitive node: at the streak's head end.", facts=E2("f3"), new=["primitive node"], hold=0.3, kind="primer"),
  dict(id="G05", seg="Open", shot="S04", text="And the mesoderm: the middle layer.", facts=E2("f1") + ["E00.01.04#f3"], hold=2.0, kind="primer"),
  # 1 — does the spot matter?
  dict(id="G06", seg="1 Does it matter?", shot="S05", text="Here is the embryo from above, around day sixteen. Watch the cells forming mesoderm.", facts=[], hold=0.5, kind="frame"),
  dict(id="G07", seg="1 Does it matter?", shot="S06", text="Take a guess: does it matter if a cell goes in at the head end, halfway or at the tail end?", facts=[], hold=2.0, kind="question"),
  dict(id="G08", seg="1 Does it matter?", shot="S07", text="It does. Where a cell goes in decides its kind of mesoderm.", facts=E2("f1"), hold=1.0, draft_dep=True),
  dict(id="G09", seg="1 Does it matter?", shot="S07", text="At a stadium, your ticket picks your gate. Here, the gate picks what the cell helps to build. So which gate builds what?", facts=E1("f1") + E2("f1"), hold=2.0, kind="analogy"),
  # 2 — walk the streak, head end to tail end
  dict(id="G10", seg="2 Walk the streak", shot="S08", text="Start at the head end. Cells entering the very front of the node keep to the midline.", facts=E2("f2"), hold=0.5, draft_dep=True),
  dict(id="G11", seg="2 Walk the streak", shot="S09", text="Cells using the node's edges, or the head end of the streak, make paraxial mesoderm, right beside the midline.", facts=E2("f3"), new=["paraxial mesoderm"], hold=1.0, draft_dep=True),
  dict(id="G12", seg="2 Walk the streak", shot="S09", text="There is your backbone: this mesoderm builds the vertebrae, the ribs and skeletal muscle.", facts=E2("f3", "f8") + E1("f3"), hold=0.8),
  dict(id="G13", seg="2 Walk the streak", shot="S10", text="Halfway along, cells form intermediate mesoderm. It builds your kidneys, and the ovaries or testes.", facts=E2("f4", "f8") + E1("f3"), new=["intermediate mesoderm"], hold=1.0),
  dict(id="G14", seg="2 Walk the streak", shot="S11", text="Farther back, cells form lateral plate mesoderm, which helps build the body wall.", facts=E2("f5"), new=["lateral plate mesoderm"], hold=1.0, draft_dep=True),
  dict(id="G15", seg="2 Walk the streak", shot="S12", text="And the very tail end? Those cells join the mesoderm outside the embryo. So is there a pattern?", facts=E2("f6"), hold=2.0, draft_dep=True),
  # 3 — the pattern
  dict(id="G16", seg="3 The pattern", shot="S13", text="There is. You might think tail-end cells build a tail. But the pattern runs from the midline outward.", facts=E2("f3", "f6", "f7", "m2"), hold=1.0, draft_dep=True),
  dict(id="G17", seg="3 The pattern", shot="S13", text="Go in near the node, and the mesoderm lies near the midline. Go in farther back, and it lies farther out.", facts=E2("f3", "f6", "f7"), hold=1.0, draft_dep=True),
  dict(id="G18", seg="3 The pattern", shot="S14", text="In order: paraxial, intermediate, lateral plate, then outside the embryo.", facts=E2("f7"), hold=2.0, draft_dep=True),
  # Close — payoff, 2 Checks, teaser
  dict(id="G19", seg="Close", shot="S15", text="What set them apart? Where they went in. Backbone: head end, settling by the midline. Kidneys: halfway, settling farther out.", facts=E2("f1", "f3", "f4", "f7", "f8"), hold=1.5, draft_dep=True),
  dict(id="G20", seg="Close", shot="S16", text="Quick check. A cell enters between halfway and the tail end. Will it help build a kidney, the body wall, or tissue outside the embryo?", facts=[], hold=4.0, kind="check", check="own options, after card E05.04.02 q2 (refutes m1; f5); chips 'A kidney' / 'The body wall' / 'Outside the embryo'"),
  dict(id="G20a", seg="Close", shot="S16", text="The body wall, from lateral plate mesoderm.", facts=E2("f5"), hold=1.5, kind="reveal"),
  dict(id="G21", seg="Close", shot="S17", text="And cells from the very tail end: do they build the feet, tissue outside the embryo, or the hips?", facts=[], hold=4.0, kind="check", check="own options, after card E05.04.02 q1 (refutes m2; f6); chips 'The feet' / 'Outside the embryo' / 'The hips'"),
  dict(id="G21a", seg="Close", shot="S17", text="Tissue outside the embryo. The spot sets the kind of mesoderm.", facts=E2("f6", "f1", "m2"), hold=2.0, kind="reveal"),
  dict(id="G22", seg="Close", shot="S18", text="Next: can some of the first cells through the node help start the brain?", facts=[], hold=1.0, kind="teaser"),
]

SHORT = [
  dict(id="R01", seg="Ch1 hook", shot="SS1", text="Backbone or kidney? For an early cell, it depends on where it goes in.", facts=E2("f1", "f3", "f4", "f8"), hold=0.8),
  dict(id="R02", seg="Ch2", shot="SS2", title="ONE GROOVE", text="This groove is the primitive streak. We follow the cells that go in here and form the middle layer.", facts=E1("f1") + E2("f1"), new=["primitive streak"], hold=0.8),
  dict(id="R03", seg="Ch3", shot="SS3", title="HEAD END", text="At the groove's head end, cells form the part that builds your backbone, ribs and skeletal muscle.", facts=E2("f3", "f8"), hold=1.5),
  dict(id="R04", seg="Ch4", shot="SS4", title="HALFWAY", text="Halfway along, cells help build your kidneys, and the ovaries or testes.", facts=E2("f4", "f8"), hold=1.5),
  dict(id="R05", seg="Ch5", shot="SS5", title="FARTHER BACK", text="Farther back: the body wall. And the very tail end? Tissue outside the embryo.", facts=E2("f5", "f6"), hold=1.8, draft_dep=True),
  dict(id="R06", seg="Ch6 payoff", shot="SS6", title="THE SPOT DECIDES", text="One groove, many ways in. And where a cell goes in decides what it helps to build.", facts=E1("f1") + E2("f1"), hold=1.8),
  dict(id="R07", seg="End card", shot="SS7", text="Full episode in the app.", facts=[], hold=1.0, kind="endcard"),
]
SCRIPTS = {"general": GENERAL, "short": SHORT}

SC = "sc-E00.01.04"
def shot(id, kind, scene, day, view, what, labels, tag, needs=(), new="none", reuse=None, **k):
    return dict(id=id, kind=kind, scene=scene, day=day, view=view, what=what, labels=list(labels), tag=tag, needs=list(needs), new=new, **({"reuse": reuse} if reuse else {}), **k)
Z = "entry zone"
SHOTS = [
  shot("S01", "host", "host", None, "to camera, on her own plate", "Nani asks the question. No adult organs and no diagram beside her", [], None, ["N1"], "host take", "S1E01/S01", key="warm key, no tokens on screen"),
  shot("S02", "3D", SC, "16", "from the back (az 180, el 85), still", "Primer 1: the streak lit, rest dimmed", ["Primitive streak"], "Simplified", ["N2"], reuse="S1E01/S04"),
  shot("S03", "3D", SC, "16", "same camera as S02, still", "Primer 2: the node ringed at the streak's head end, rest dimmed", ["Primitive node"], "Simplified", ["N2"], reuse="S1E01/S05"),
  shot("S04", "3D", SC, "16", "same camera, eases ≤ 15° down; top layer goes see-through", "Primer 3: the mesoderm lit under the see-through top layer; then all three parts in place for the 2 s hold. The streak and node labels carry over, no new fade-in", ["Mesoderm", "Primitive streak", "Primitive node"], "Simplified", ["N2"], reuse="S1E01/S11"),
  shot("S05", "3D", SC, "16", "from the back, tilted (az 180, el 60), slow push-in to the streak", "The whole disc; a few plain cells go in at several places along the streak", ["Mesoderm"], "Exaggerated for clarity", ["N4"], "entering cells at several places", "S1E01/S06"),
  shot("S06", "3D", SC, "16", "same camera as S05, still", "The guess: one ring steps to the head end, halfway, the tail end, in time with the voice. No paths, no zone names", ["Head end", "Halfway", "Tail end"], "Simplified", ["N3"], "ring places on the streak"),
  shot("S07", "3D", SC, "16", "same camera, still", "Three cells go in at the three ringed places and their paths part. The tail-end cell goes out over the tail edge into the plain margin, which has no label. The cells already outside are left out here (a simplification). No stadium, ticket or gate is drawn", [], "Exaggerated for clarity", ["N3", "N4"], "three paths"),
  shot("S08", "3D", SC, "16", "close on the node (az 180, el 60)", "Zone 0: the front of the node ringed; its cells run straight forward in the midline", ["Primitive node"], "Exaggerated for clarity", ["N3", "N4"], Z + " 0 + path", "S1E01/S14"),
  shot("S09", "3D", SC, "16→17", "close on node and front of the streak (az 180, el 60), eases back", "Zone 1: node edges and front of the streak marked; cells settle on both sides, right beside the midline. No vertebrae or ribs drawn", ["Paraxial mesoderm"], "Exaggerated for clarity", ["N3", "N4", "N5"], Z + " 1 + paths"),
  shot("S10", "3D", SC, "16→17", "tracks back along the streak, same height", "Zone 2: the middle of the streak marked; cells settle a little farther out on both sides", ["Intermediate mesoderm"], "Exaggerated for clarity", ["N3", "N4", "N5"], Z + " 2 + paths"),
  shot("S11", "3D", SC, "16→17", "tracks back along the streak, same height", "Zone 3: the part behind the middle marked; cells settle farther out, still inside the disc", ["Lateral plate mesoderm"], "Exaggerated for clarity", ["N3", "N4", "N5"], Z + " 3 + paths"),
  shot("S12", "3D", SC, "16→17", "tracks to the tail end, then pulls back until the disc edge is clear", "Zone 4: the last stretch marked; cells cross the disc edge and join the tissue outside it. 2 s hold", ["Outside the embryo"], "Exaggerated for clarity", ["N3", "N4", "N6"], Z + " 4 + paths + tissue outside the disc"),
  shot("S13", "3D", SC, "17", "from the back, tilted (az 180, el 60), whole disc, still", "All four zones and their paths together. The ring steps node → tail; at each stop it holds, then the matching settled place lights, midline → edge", [], "Exaggerated for clarity", ["N3", "N5", "N6"], "all zones at once"),
  shot("S14", "3D", SC, "17", "same camera as S13, still", "The four names light up in order on their settled places; 2 s hold", ["Paraxial", "Intermediate", "Lateral plate", "Outside the embryo"], "Exaggerated for clarity", ["N5", "N6", "N7"], "four labels in one frame"),
  shot("S15", "3D", SC, "17", "same camera, push-in to the front half of the streak", "Payoff: zone 1 and its paths light on 'Backbone', zone 2 on 'Kidneys'. No adult organs drawn", ["Head end", "Halfway"], "Exaggerated for clarity", ["N3", "N5"], "zones 1 and 2, relit"),
  shot("S16", "check", SC, "16→17", "from the back, tilted (az 180, el 60), still", "Check 1: labels and paths off; one cell waits behind the middle of the streak, clearly short of the tail end, ringed. On the reveal it goes in and settles in the lateral plate place", ["Lateral plate mesoderm"], "Exaggerated for clarity", ["N3", "N4"], "one cell, zone 3"),
  shot("S17", "check", SC, "16→17", "same camera as S16, a little wider", "Check 2: labels and paths off; one cell waits at the very tail end, ringed. On the reveal it crosses the disc edge", ["Outside the embryo"], "Exaggerated for clarity", ["N4", "N6"], "one cell, zone 4"),
  shot("S18", "host", "host", None, "to camera", "Teaser: Nani tilts her head and asks. No props, no diagram", [], None, ["N1"], "host take", "S1E01/S24", key="warm key"),
  shot("SS1", "host+3D", "host / " + SC, "16", "frame 1: the disc from the back fills the frame, two places on the streak lit in turn; Nani cut-in at ~1.5 s on her own plate", "Hook: disc, two places and first caption at 0 s, so it works muted; then Nani; back to the disc on 'where it goes in'", [], "Simplified", ["N1", "N3"], "two ring places"),
  shot("SS2", "3D", SC, "16", "whole disc → close on the streak → cells going in (3 cuts, none over 3 s)", "The streak, then cells going in and the middle layer lit below", ["Primitive streak"], "Exaggerated for clarity", ["N4"], "entering cells", "S1E01/SS2"),
  shot("SS3", "3D", SC, "16→17", "head end ringed → cells going in → wider (3 cuts, none over 3 s)", "Zone 1: cells go in and settle beside the midline", [], "Exaggerated for clarity", ["N3", "N4"], Z + " 1, as S09"),
  shot("SS4", "3D", SC, "16→17", "halfway ringed → cells going in → wider (3 cuts, none over 3 s)", "Zone 2: cells go in and settle farther out", [], "Exaggerated for clarity", ["N3", "N4"], Z + " 2, as S10"),
  shot("SS5", "3D", SC, "16→17", "behind halfway, cells settling → tail end ringed → disc edge, cells crossing (3 cuts, none over 3 s)", "Zone 3 settles inside the disc; zone 4 crosses the edge on 'Tissue outside'", [], "Exaggerated for clarity", ["N3", "N4", "N6"], Z + "s 3 and 4, as S11 and S12"),
  shot("SS6", "3D", SC, "17", "close along the streak → all zones → whole disc, paths lit → wider, 2 s hold (4 cuts, none over 3 s)", "Close on 'One groove', all zones on 'many ways in', then the whole disc with every path lit", [], "Exaggerated for clarity", ["N3", "N5", "N6"], "all zones, as S13"),
  shot("SS7", "endcard", "end card", None, "—", "'Full episode in the app' + chip 'Mesoderm · Part 5'; backdrop = the SS6 frame, with that shot's own day, size and scale bar kept on screen", [], "Exaggerated for clarity", (), "none", "S1E01/SS7"),
]

NEEDS = {
  "N1": "Host takes: Nani asks G01, the Short's cut-in and the teaser (S18), in both cameras. Same rig as S1E01. Step: S1E05V.",
  "N2": "Primer: streak, node and mesoderm must all read in one day-16 frame at 210 px high. The mesoderm sits under the top layer, so the top layer goes see-through, as S1E01 S11. Step: S1E05V animatic (G-Art).",
  "N3": "NEW · entry zones. Overlay on the disc, no new anatomy. Zone 0 front of the node · 1 node edges + front of the streak · 2 middle · 3 behind the middle · 4 very tail end. The book gives the order but no lengths, so the borders are ours: soft ends, no numbers, never a hard line. A bracket and a pattern beside the streak, plus one accent ring at a time. Step: S1E05V.",
  "N4": "NEW · entering cells and paths. Zone 0: straight forward in the midline. Zones 1–3: in through the streak, then sideways and forward under the top layer, on both sides. Zone 4: out over the nearest disc edge at the tail end, not toward the head. No cell crosses back over the streak. Same look as the S1E01 marked cell at 0.83 of its size, the same in every S1E05 shot, with the tag Exaggerated for clarity; no 'our cell' and no cell-size claim. Step: S1E05V (G-Sci on stills).",
  "N5": "Colour: every kind of mesoderm keeps the one --g-meso token (B3). Tell the kinds apart by place, pattern and label, never by a new hue. Do not draw finished strips: on day 17 these are places cells settle, not the separate strips of S1E11. Step: S1E05V (G-Sci on stills).",
  "N6": "NEW · tissue outside the disc. sc-E00.01.04 draws nothing beyond the disc edge. Add a plain, soft-edged margin (--g-ctx, with a few faint --g-meso cells already there before zone 4 cells arrive, because this tissue has a second source: f9), named only 'Outside the embryo'. Do not draw or label a chorion, amnion, yolk sac or stalk. Step: S1E05V (G-Sci on stills).",
  "N7": "S14 has four labels of up to 3 words, in the short form the voice says. Primitive node in S08 is carried by the overlay's recall. Allowed (≤ 6), but check that the leaders don't cross at 210 px high. All four are on the same side of the midline. Step: S1E05V (G-Art).",
  "N8": "Own picture, not the book's: the fate map is a book figure (Fig 5.7). Use our tilted camera, our disc shape and one zone at a time. No flat top-down chart with curved arrows. Step: S1E05V (G-Sci, G1).",
  "N9": "Honesty line for the description of both cuts: fate maps like this come from animal embryos (note on E05.04.02 f1). The voice gives the book's answer and does not say 'in humans'. Step: S1E05R (description).",
  "N10": "Closed: E05.04.02 on main since 28 Dec 2026, CK1; compared with the drafts there, no spoken word changed.",
}

PRONUN = [
  ("primitive streak", "PRIM-ih-tiv STREEK", "ˈpɹɪmɪtɪv stɹiːk"), ("primitive node", "PRIM-ih-tiv NOHD", "ˈpɹɪmɪtɪv noʊd"), ("mesoderm", "MEZ-oh-derm", "ˈmɛzəˌdɜɹm"),
  ("paraxial", "pair-AK-see-ul", "pæˈɹæksiəl"), ("intermediate", "in-ter-MEE-dee-it", "ˌɪntɚˈmiːdiət"), ("lateral plate", "LAT-er-ul PLAYT", "ˈlætɚɹəl pleɪt"), ("vertebrae", "VER-tuh-bray", "ˈvɜɹtəˌbɹeɪ"),
]
LEXICON = ["primitive streak", "primitive node", "mesoderm", "ectoderm", "endoderm", "epiblast", "hypoblast", "paraxial", "intermediate", "lateral plate", "extraembryonic", "somite", "somitomere",
  "notochord", "prechordal", "urogenital", "gonad", "chorion", "amnion", "yolk sac", "ingress", "gastrulation", "fate map", "cranial", "caudal", "midstreak"]
KNOWN = {"general": [], "short": []}

SPEC = 2
CORE = ["E05.04.02", "E05.04.01"]
REVIEW = {"general": {"primitive streak": "E00.01.01", "mesoderm": "E00.01.04"}, "short": {}}
PRIMER = {"general": {"parts": [
    {"term": "primitive streak", "line": "G03", "card": "E00.01.01", "token": "ctx, lit", "view": "day 16, still"},
    {"term": "primitive node", "line": "G04", "card": "E05.01.02", "token": "ctx + accent ring", "view": "day 16, still"},
    {"term": "mesoderm", "line": "G05", "card": "E00.01.04", "token": "meso", "view": "day 16, ≤ 15° ease; then all parts in place"}], "hold": 2.0, "target_s": 15}}
IDEAS = {"general": [
    dict(id="S1E05.G.i01", frm="G01", to="G09", objective="Say that the place a cell goes in decides the kind of mesoderm it forms.", check_by="E05.04.02", title="Does it matter?", next_q="Which gate builds what?"),
    dict(id="S1E05.G.i02", frm="G10", to="G15", objective="Match a place along the streak to what its cells help to build.", check_by="G20", title="Walk the streak", next_q="Is there a pattern?"),
    dict(id="S1E05.G.i03", frm="G16", to="G18", objective="Put the four kinds of mesoderm in order, from the head end of the streak to its tail end.", check_by="E05.04.02", title="Midline to outside", next_q="What set them apart?"),
    dict(id="S1E05.G.i04", frm="G19", to="G22", objective="Say that the very tail end of the streak adds to tissue outside the embryo.", check_by="G21", title="Back to our question"),
]}
RETIRED, SHOTS_RETIRED = [], []
APP_TITLE = "Mesoderm fates"   # EDIT: the episode's name in the app, when TITLE is too long for a button; script.json keeps TITLE (a hashed render input) (app text only, play_pack.py; S1E05L)
PANEL_Q = {"general": "What set apart the cells behind your backbone and your kidneys?", "short": "What decides if an early cell builds backbone or kidney?"}   # EDIT: the pause panel's question; the spoken one ("What set them apart?") names nothing (app text only, play_pack.py; S1E05L)
_ABOUT = ["Fate maps like this one come from animal embryos, mainly chick and mouse.", "Simplified: cells are drawn larger, time is shortened, and the borders between entry zones are illustrative.",
          "Narration: AI-generated voice (Indic Parler-TTS). Host: our own 3D model and animation, based on an AI-generated design reference."]
ABOUT = {"general": _ABOUT, "short": _ABOUT}   # EDIT: About this video, under the transcript: the public text of the releases, word for word (N9, H9; play_pack.py; S1E05L)
VCHECKS = {
  "G20": {"kind": "mcq", "card": "E05.04.02", "q": "q2", "options": ["A kidney", "The body wall", "Outside the embryo"], "answer": 1,
          "panel": "A cell enters between halfway and the tail end of the streak. What will it help build?", "why": "Between halfway and the tail end, cells form lateral plate mesoderm, which helps build the body wall. Kidneys come from cells that go in halfway along."},
  "G21": {"kind": "mcq", "card": "E05.04.02", "q": "q1", "options": ["The feet", "Outside the embryo", "The hips"], "answer": 1,
          "panel": "Around day 16, what do cells from the very tail end of the streak build?", "why": "Cells from the very tail end join the mesoderm outside the embryo. Where a cell goes in sets its kind of mesoderm; tail-end cells do not simply build the tail end of the body."},
}

# Pauses for Mary (respell.json). The words never change.
PAUSES = {
  "G22": "Next: [pause 400] can some of the first cells through the node [pause 300] help start the brain?",
  "G02": "To answer that, [pause 200] meet three parts.",
  "G03": "The primitive streak: [pause 300] the groove cells go in through.",
  "G04": "The primitive node: [pause 300] at the streak's head end.",
  "G01": "The cells behind your backbone and kidneys [pause 300] slipped in through one groove in the early embryo. [pause 400] What set them apart?",
  "G07": "Take a guess: [pause 300] does it matter if a cell goes in at the head end, halfway or at the tail end?",
  "G08": "It does. [pause 500] Where a cell goes in [pause 300] decides its kind of mesoderm.",
  "G09": "At a stadium, your ticket picks your gate. [pause 400] Here, the gate picks what the cell helps to build. [pause 500] So which gate builds what?",
  "G10": "Start at the head end. [pause 500] Cells entering the very front of the node [pause 300] keep to the midline.",
  "G11": "Cells using the node's edges, [pause 200] or the head end of the streak, [pause 200] make paraxial mesoderm, [pause 300] right beside the midline.",
  "G12": "There is your backbone: [pause 200] this mesoderm builds the vertebrae, the ribs and skeletal muscle.",
  "G13": "Halfway along, cells form intermediate mesoderm. [pause 500] It builds your kidneys, [pause 200] and the ovaries or testes.",
  "G14": "Farther back, [pause 300] cells form lateral plate mesoderm, [pause 500] which helps build the body wall.",
  "G15": "And the very tail end? [pause 400] Those cells join the mesoderm [pause 200] outside the embryo. [pause 400] So is there a pattern?",
  "G16": "There is. [pause 400] You might think tail-end cells build a tail. [pause 400] But the pattern runs [pause 200] from the midline outward.",
  "G17": "Go in near the node, [pause 200] and the mesoderm lies near the midline. [pause 400] Go in farther back, [pause 200] and it lies farther out.",
  "G18": "In order: paraxial, [pause 200] intermediate, [pause 200] lateral plate, [pause 200] then outside the embryo.",
  "G19": "What set them apart? [pause 400] Where they went in. [pause 400] Backbone: [pause 200] head end, settling by the midline. [pause 400] Kidneys: [pause 200] halfway, settling farther out.",
  "G20": "Quick check. [pause 300] A cell enters between halfway and the tail end. [pause 400] Will it help build a kidney, [pause 200] the body wall, [pause 200] or tissue outside the embryo?",
  "G21": "And cells from the very tail end: [pause 400] do they build the feet, [pause 200] tissue outside the embryo, [pause 200] or the hips?",
  "G21a": "Tissue outside the embryo. [pause 400] The spot sets the kind of mesoderm.",
  "R01": "Backbone or kidney? [pause 400] For an early cell, it depends on where it goes in.",
  "R02": "This groove is the primitive streak. [pause 400] We follow the cells that go in here and form the middle layer.",
  "R03": "At the groove's head end, [pause 300] cells form the part that builds your backbone, ribs and skeletal muscle.",
  "R04": "Halfway along, cells help build your kidneys, [pause 300] and the ovaries or testes.",
  "R05": "Farther back: [pause 300] the body wall. [pause 500] And the very tail end? [pause 400] Tissue outside the embryo.",
  "R06": "One groove, [pause 200] many ways in. [pause 400] And where a cell goes in [pause 300] decides what it helps to build.",
}
