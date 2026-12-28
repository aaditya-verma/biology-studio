# S1E14 Hox genes pattern the head–tail axis — the one source of the scripts and shot list (S1E14P, Bio · Episode · S1E14 script, 23 Dec 2026).
# EDIT: lines live here; build.py --episode S1E14 renders the JSON + docs. Same shape as s1e13_data.py, spec 2.
# Facts: only E06.04.01 (on main since 28 Dec 2026, CK1). `draft_dep` marks lines whose words lean on its exact wording.
# S-B rows (v5-scene-facts-draft) are cited on shots, never as a spoken fact.

import re
EPISODE, TITLE = "S1E14", "Hox genes pattern the head–tail axis"
WPM = 143  # planning rate, as S1E01; the table read adds an estimate in Mary's voice (D-138)

PROFILES = {
  "general": {"name": "General Lesson cut", "frame": "16:9 (1920×1080 master, 1280×720 ship)", "level": "General", "depth": "Tier D card, core idea only",
              "type": "Mystery, crack the code", "length_target": [100, 190], "language": "English", "host": "Nani (H-a)"},
  "short": {"name": "9:16 Short", "frame": "9:16 (1080×1920 master, 720×1280 ship)", "level": "General / pre-med", "depth": "one idea",
            "type": "Short (6 × 8 s)", "length_target": [44, 60], "language": "English", "host": "Nani (H-a)"},
}

H = lambda s: [f"E06.04.01#{x}" for x in s.split()]

GENERAL = [
  dict(id="G01", seg="Open", shot="S01", text="Run a finger down your spine. In the embryo, how did each level know where it belonged?", facts=H("f8"), hold=1.0, kind="question"),
  dict(id="G02", seg="Open", shot="S02", text="To answer that, meet two parts.", facts=[], hold=0.3, kind="primer"),
  dict(id="G03", seg="Open", shot="S02", text="The somites: paired blocks along the embryo's back.", facts=H("f8"), new=["somites"], hold=0.3, kind="primer", draft_dep=True),
  dict(id="G04", seg="Open", shot="S03", text="And the Hox genes: homeobox genes, drawn here as bars.", facts=H("f1"), new=["homeobox genes", "Hox genes"], hold=2.0, kind="primer"),
  # 1 — numbered, and in order
  dict(id="G05", seg="1 Numbered genes", shot="S04", text="Now pick two blocks: one near the head, one near the tail. What tells them apart?", facts=[], hold=1.0, kind="question"),
  dict(id="G06", seg="1 Numbered genes", shot="S05", text="The clue is in these genes. They are numbered, from one to thirteen.", facts=H("f4"), hold=0.8),
  dict(id="G07", seg="1 Numbered genes", shot="S06", text="Humans have four sets of these genes, numbered the same way. A fruit fly has one.", facts=H("f2 f3 f4"), hold=1.0, draft_dep=True),
  dict(id="G08", seg="1 Numbered genes", shot="S07", text="The genes switch on in the order they sit: low numbers first, high numbers last. But where does each one act?", facts=H("f5"), hold=2.0, draft_dep=True),
  # 2 — the same order along the body
  dict(id="G09", seg="2 Head to tail", shot="S08", text="Now the body. We've drawn zones for just five genes. Low numbers act nearer the head, high numbers further toward the tail.", facts=H("f6"), hold=1.2, draft_dep=True),
  dict(id="G10", seg="2 Head to tail", shot="S08", text="So the order they sit in matches their order along the body.", facts=H("f6"), hold=1.0),
  dict(id="G11", seg="2 Head to tail", shot="S09", text="How do we know they shape the body? Partly from mice with some Hox genes missing.", facts=H("f10"), hold=1.0, draft_dep=True),
  dict(id="G12", seg="2 Head to tail", shot="S10", text="So here is our guess: one gene for each level. Right?", facts=[], hold=2.0, kind="question"),
  # 3 — the mix
  dict(id="G13", seg="3 The mix", shot="S11", text="No. Look closely: their zones overlap.", facts=H("f8 m1"), hold=1.5, draft_dep=True),
  dict(id="G14", seg="3 The mix", shot="S12", text="So stop at one level, and read which genes are on. Move along, and the mix changes.", facts=H("f8"), hold=1.5, draft_dep=True),
  dict(id="G15", seg="3 The mix", shot="S12", text="Each level has its own mix. That mix is the HOX code.", facts=H("f8"), new=["HOX code"], hold=2.0, draft_dep=True),
  dict(id="G16", seg="3 The mix", shot="S13", text="Think of an address. The street alone won't find your house. You need every part.", facts=H("f8"), hold=0.5, kind="analogy"),
  dict(id="G17", seg="3 The mix", shot="S13", text="But an address only names a place. This mix helps make the place what it is.", facts=H("f8 m1"), hold=1.0, draft_dep=True),
  dict(id="G18", seg="3 The mix", shot="S14", text="How? Each Hox gene makes a transcription factor: a protein that controls other genes. More on that later.", facts=H("f1"), new=["transcription factors"], hold=1.0),
  dict(id="G19", seg="3 The mix", shot="S14", text="So, how did each level know where it belonged?", facts=[], hold=2.0, kind="question"),
  # Close
  dict(id="G20", seg="Close", shot="S15", text="Not from one gene. Each level's mix helped set it apart.", facts=H("f8 m1"), hold=1.0, draft_dep=True),
  dict(id="G21", seg="Close", shot="S15", text="And your spine? Each bone formed under its own mix of Hox genes.", facts=H("f8"), hold=2.0, draft_dep=True),
  dict(id="G22", seg="Close", shot="S16", text="Quick check. Where is a gene numbered thirteen most likely to act: near the head, near the tail, or everywhere?", facts=[], hold=4.0, kind="check", check="card E06.04.01 q2; chips 'Near the head' / 'Near the tail' / 'Everywhere'"),
  dict(id="G22a", seg="Close", shot="S16", text="Near the tail. The low numbers act nearer the head.", facts=H("f6"), hold=2.0, kind="reveal"),
  dict(id="G23", seg="Close", shot="S17", text="What tells one level from the next: one private gene, its mix of genes, or the order its genes sit in?", facts=[], hold=4.0, kind="check", check="card E06.04.01 q1 (refutes m1); chips 'One private gene' / 'Mix of genes' / 'Order of genes'"),
  dict(id="G23a", seg="Close", shot="S17", text="The mix: its HOX code. Hox zones overlap.", facts=H("f8 m1"), hold=2.0, kind="reveal"),
  dict(id="G24", seg="Close", shot="S18", text="Next: where do the spaces inside your body come from?", facts=[], hold=1.0, kind="teaser"),
]

SHORT = [
  dict(id="R01", seg="Ch1 hook", shot="SS1", text="Head end or tail end? How did each level of your spine know where it belonged?", facts=H("f8"), hold=0.8, kind="question"),
  dict(id="R02", seg="Ch2", shot="SS2", title="PAIRED BLOCKS", text="In the embryo, paired blocks line the back. What tells one from the next?", facts=H("f8"), hold=1.0, draft_dep=True),
  dict(id="R03", seg="Ch3", shot="SS3", title="NUMBERED GENES", text="Part of the answer: Hox genes, numbered one to thirteen. Low numbers switch on first.", facts=H("f4 f5"), new=["Hox genes"], hold=1.2),
  dict(id="R04", seg="Ch4", shot="SS4", title="HEAD TO TAIL", text="Low numbers act nearer the head. High numbers act further toward the tail.", facts=H("f6"), hold=1.8, draft_dep=True),
  dict(id="R05", seg="Ch5", shot="SS5", title="ZONES OVERLAP", text="But it is not one gene for each level. Look: their zones overlap.", facts=H("f8 m1"), hold=1.8, draft_dep=True),
  dict(id="R06", seg="Ch6 payoff", shot="SS6", title="THE MIX", text="So each level has its own mix of Hox genes. Each spine bone formed under its own.", facts=H("f8"), hold=1.5, draft_dep=True),
  dict(id="R07", seg="End card", shot="SS7", text="Full episode in the app.", facts=[], hold=1.0, kind="endcard"),
]
SCRIPTS = {"general": GENERAL, "short": SHORT}

SB, STRIP = "new: sc-E06.01.02 (V5c, not built yet)", "new: Hox strip + bands (no app scene planned)"
def shot(id, kind, scene, day, view, what, labels, tag, needs=(), rows="", **k):
    n = list(needs)
    if scene == SB and "N1" not in n: n = ["N1"] + n
    return dict(id=id, kind=kind, scene=scene, day=day, view=view, what=what, labels=list(labels), tag=tag, needs=n, **({"rows": rows} if rows else {}), **k)
BACK = "flat back seen from above, head end on the left"
GREY = "tissue in neutral grey"
SHOTS = [
  shot("S01", "host+3D", SB, "28", "Nani to camera on her own plate; hard cut at 'In the embryo' to the " + BACK, "Nani asks. Then the embryo's back, somites in two rows beside the closed tube, all lit alike", [], "Simplified", ["N2", "N3", "N4"], "S-B B6", key="Nani: warm key, no tokens on screen"),
  shot("S02", "3D", SB, "28", BACK + ", still", "Primer 1: the somites alone are lit in the mesoderm colour and pattern, rest dimmed", ["Somites"], "Simplified", ["N4"], "S-B B6"),
  shot("S03", "diagram", STRIP, None, "straight on, still", "Primer 2: one row of thirteen plain bars on a plain line, not a DNA strand. No numbers yet, no embryo, no day stamp. Still for the 2 s hold", ["Hox genes"], "Simplified", ["N5", "N6"], media="Diagram"),
  shot("S04", "3D", SB, "28", BACK + ", still", "Two blocks are ringed, one after the other: first near the head end, then near the tail end. One ring at a time", [], "Simplified", ["N4"], "S-B B6"),
  shot("S05", "diagram", STRIP, None, "straight on, slow push-in along the row", "The same row on its plain line: the numbers 1 to 13 appear under the bars. Nothing switches on yet", [], "Simplified", ["N5", "N6"], media="Diagram"),
  shot("S06", "diagram", STRIP, None, "straight on, pull-back", "Four plain strips on the left, then one plain strip on the right. No numbers on these bars", ["Human", "Fruit fly"], "Simplified", ["N5", "N6"], media="Diagram"),
  shot("S07", "diagram", STRIP, None, "straight on, still", "Back to the numbered row on its plain line: the bars switch on one after another, low to high. Order only: no clock, no day, no embryo in frame", ["Low numbers", "High numbers"], "Time compressed", ["N5", "N6", "N7"], media="Diagram"),
  shot("S08", "3D+diagram", SB, "28", BACK + ", " + GREY + "; the numbered row sits above it, low numbers over the head end", "Five colour bands lie beside the back, all fully lit from the first frame. Only the joining lines move: five bars to five bands, low end first, then high end", ["Low numbers", "High numbers"], "Simplified", ["N4", "N5", "N6", "N7", "N8"], "S-B B6"),
  shot("S09", "diagram", STRIP, None, "straight on, still", "Hard cut to a close-up of part of a plain strip, both ends running out of frame, labelled Mouse; two bars fade to dashed outlines. No set count, animal, embryo or effect shown", ["Mouse"], "Simplified", ["N5", "N9"], media="Diagram"),
  shot("S10", "3D+diagram", SB, "28", "as S08, still", "The guess drawn as a guess: five neat bands that don't overlap, in dashed outline, labelled on the spoken words. Still through the hold", ["Our guess"], "Simplified", ["N4", "N5", "N8", "N10"], "S-B B6"),
  shot("S11", "3D+diagram", SB, "28", "as S08, slow push-in", "Hard cut from the dashed guess to the overlapping pattern, sketched: the same five bands along the back, and the 'Our guess' label is gone", [], "Simplified", ["N4", "N5", "N8"], "S-B B6"),
  shot("S12", "3D+diagram", SB, "28", "as S11, still", "A marker stops at a level near the head; the bands that cross it are outlined and copied into a small column of chips beside the marker. It steps to two more levels; each column is different. Label on 'HOX code'. Still through the hold", ["HOX code"], "Simplified", ["N4", "N5", "N8", "N11"], "S-B B6"),
  shot("S13", "3D+diagram", SB, "28", "as S12, slow pull-back", "Two of the columns side by side, each still tied to its level. On 'helps make the place', the blocks at those two levels brighten. No house, street or envelope on screen", [], "Simplified", ["N4", "N5", "N8", "N11"], "S-B B6"),
  shot("S14", "diagram", STRIP, None, "straight on, close on one bar", "One Hox bar makes one small round protein; it drifts to three plain, unnumbered bars on a separate line, and they light. Still through G19 and its hold", ["Transcription factor"], "Not to scale", ["N5", "N12"], media="Diagram"),
  shot("S15", "3D+diagram", SB, "28", "as S11, wide, then an eased push to the row of blocks", "Payoff: the whole back with all five bands. The marker steps between four levels, head to tail, each with a different column. Stops before G21 ends; still through the hold", [], "Simplified", ["N3", "N4", "N5", "N8", "N11"], "S-B B6"),
  shot("S16", "check", SB, "28", "the numbered row alone; on the reveal, as S08", "Check 1: bar 13 alone, centred, with no embryo in frame. On the reveal, a cut to the embryo with the row and all five bands, and a line joins bar 13 to the band nearest the tail. That band is full; the other four are visible but dim from the first frame, never dimmed on screen", [], "Simplified", ["N4", "N5", "N6", "N8"], "S-B B6"),
  shot("S17", "check", SB, "28", BACK + ", " + GREY, "Check 2 with bands and labels off; on the reveal, the overlapping bands return with the column of chips at two levels", [], "Simplified", ["N4", "N5", "N8", "N11"], "S-B B6"),
  shot("S18", "host", "host", None, "to camera", "Teaser: Nani asks. No props, no diagram", [], None, ["N2"], key="warm key"),
  shot("SS1", "3D+host", SB, "28", "frame 1: the embryo's back fills the frame, head end up; Nani cut-in at ~2 s on her own plate", "Hook: one block ringed and the caption 'Head end or tail end?' on screen at 0 s, so it works muted. After Nani's cut-in, back to the ringed block at ~4.5 s", [], "Simplified", ["N2", "N3", "N4"], "S-B B6"),
  shot("SS2", "3D", SB, "28", "head end up: wide → close (2 cuts)", "Two rows of blocks beside the closed tube, all lit alike in the mesoderm colour; one is ringed, then the next one down", [], "Simplified", ["N4"], "S-B B6"),
  shot("SS3", "diagram", STRIP, None, "straight on, row upright, 1 at the top (2 cuts)", "The numbered row on a plain line, not a DNA strand; the low bars switch on first. No embryo in frame", ["Hox genes"], "Time compressed", ["N5", "N6", "N7"], media="Diagram"),
  shot("SS4", "3D+diagram", SB, "28", "head end up, " + GREY + ", row upright beside it (2 cuts), 1.5 s hold", "All five bands fully lit from the first frame; only the joining lines move, low end to the band nearest the head, then high end to the band nearest the tail", ["Low numbers", "High numbers"], "Simplified", ["N4", "N5", "N6", "N7", "N8"], "S-B B6"),
  shot("SS5", "3D+diagram", SB, "28", "as SS4, close (2 cuts), 1.5 s hold", "The dashed one-gene-per-level guess, then the overlapping bands", [], "Simplified", ["N4", "N5", "N8", "N10"], "S-B B6"),
  shot("SS6", "3D+diagram", SB, "28", "as SS4, wide (2 cuts), 1.5 s hold", "The marker stops at two levels; each has a different column of chips", [], "Simplified", ["N3", "N4", "N5", "N8", "N11"], "S-B B6"),
  shot("SS7", "endcard", "end card", None, "—", "'Full episode in the app' + chip 'Hox genes · Part 14'; backdrop = plain colour, no embryo", [], "Simplified"),
]

NEEDS = {
  "N1": "V5c is not built: every sc-E06.01.02 shot waits for it. Only its day-28 key is used (S-B B6: ≈ 4–6 mm, 26–29 somite pairs, tube closed). S1E09V builds the tube in Blender first. Step: V5c, S1E09V, then S1E14V.",
  "N2": "Host takes: Nani asks G01, the Short's cut-in and the teaser (S18), in both cameras. In G01 she draws a fingertip down through the air; she never touches or shows a spine. Step: S1E14V.",
  "N3": "The spine is spoken over an embryo's back, not an adult spine: no such scene exists. At the animatic, ask a non-medical viewer after G01 and G21 what the blocks have to do with their spine. If they can't say, add a plain adult backbone outline (new asset). G-Story made this test a condition of its pass at the animatic. Step: S1E14V (G-Story).",
  "N4": "The scene shows the back flat, but S1E13 ended on a curled embryo. Keep the scene's 'body curling not shown' note on screen with the tag. The day stamp stays at 28 in every embryo shot. Step: S1E14V (G-Sci).",
  "N5": "NEW WORK: the numbered row, the five colour bands and the level marker. No app scene is planned. Bands lie beside the back as see-through lanes, never painted on tissue and never blended where they overlap (side by side). Step: S1E14V.",
  "N6": "The row of 1 to 13 is a number line, not one real set: the book's Fig 6.20 shows gaps in every set (picture guard only, never spoken). So it sits on a plain line, not a DNA strand, and S06's strips carry no numbers. Low numbers always sit at the head end. Step: S1E14V (G-Sci).",
  "N7": "Timing is order only. The card gives no day, so nothing may switch on while an embryo or a day stamp is in frame. S07 and SS3 are the only switch-on shots. In S08 and SS4 only the joining lines move. Step: S1E14V (G-Sci).",
  "N8": "Bands are illustrative. No gene name, no vertebra name and no exact border may be read from them, and five bands must not look like the four sets. Each band starts at its own level and fades out toward the tail. The five joined bars are spread along the row and include 1 and 13; the same five in every shot. The legend chip on every band shot reads 'Hox zones (sketch)'. In the description: 'Hox zones are a sketch, not measured'. Step: S1E14V (G-Sci).",
  "N9": "S09 is a mouse and says so on screen. Never show a whole strip: it would read as a set count. Never put a mouse result on the human embryo, and draw no effect: the card names none. The label lands on 'mice' (set `words`). Step: S1E14V (G-Sci).",
  "N10": "S10 and SS5 show a wrong idea. Dashed outline only, never full colour, and it leaves on a hard cut at 'No' (S11) or 'overlap' (SS5). Step: S1E14V (G-Learn).",
  "N11": "The marker is the one accent ring or line on screen. The column of chips repeats each band's colour and pattern, so it reads without colour. Chips carry no numbers. The label 'HOX code' lands on 'code'. Step: S1E14V (G-A11y).",
  "N12": "S14 is a sketch of one protein acting on other genes. No DNA-binding detail, no cascade: S3E01 owns that. Label is singular, 'Transcription factor'. Step: S1E14V (G-Sci).",
  "N13": "BAND COLOURS (B3): new tokens only, `--s-hox-1` to `--s-hox-5`, in content/E/segments.json with a legend chip. Never a germ-layer colour, --g-ctx or --accent: at least ΔE00 15 from each of those and from each other, also in simulated protan, deutan and tritan vision. Each band has its own pattern. Bands and germ-layer colours never share a frame, so the tissue goes grey in every band shot (visual-style §11). That section covers regions of ONE germ layer, and Hox zones cross all three: log a small extension first. Step: lock lane before S1E14V (G-Art, G-A11y).",
}
for s in SHOTS:
    if s["scene"] == STRIP or s["kind"] == "3D+diagram" or s["id"] in ("S16", "S17"): s["needs"].append("N13")

PRONUN = [
  ("Hox", "HOKS", "hɑks"), ("homeobox", "HOH-mee-oh-boks", "ˈhoʊmioʊˌbɑks"), ("somites", "SOH-mites", "ˈsoʊmaɪts"),
  ("chromosome", "KROH-muh-sohm", "ˈkɹoʊməˌsoʊm"), ("transcription", "tran-SKRIP-shun", "tɹænˈskɹɪpʃən"),
]
LEXICON = ["somite", "homeobox", "hox", "hox code", "transcription factor", "homeodomain", "cluster", "paralogous", "colinear", "retinoic", "neural tube", "notochord", "ectoderm", "mesoderm", "endoderm",
  "vertebra", "cranial", "caudal", "anterior", "posterior", "chromosome", "protein", "expression", "knockout", "neuropore", "germ layer"]
KNOWN = {"general": ["chromosome", "protein"], "short": []}  # everyday words

SPEC = 2
CORE = ["E06.04.01"]
REVIEW = {"general": {}, "short": {}}
PRIMER = {"general": {"parts": [
    {"term": "somites", "line": "G03", "card": "E06.02.02", "token": "meso", "view": "day 28, still"},
    {"term": "homeobox genes", "line": "G04", "card": "E06.04.01", "token": "none: numbered bars, neutral", "view": "diagram, still"}], "hold": 2.0, "target_s": 15}}
IDEAS = {"general": [
    dict(id="S1E14.G.i01", frm="G01", to="G08", objective="Order Hox genes by when they switch on, earliest first.", check_by="E06.04.01", title="Numbered genes", next_q="Where does each one act?"),
    dict(id="S1E14.G.i02", frm="G09", to="G12", objective="Say which end of the body a high-numbered Hox gene acts near.", check_by="G22", title="Head to tail", next_q="One gene for each level?"),
    dict(id="S1E14.G.i03", frm="G13", to="G19", objective="Tell the HOX code from the one-gene-per-level guess.", check_by="G23", title="The mix", next_q="How did each level know?"),
    dict(id="S1E14.G.i04", frm="G20", to="G24", objective="Explain how Hox genes give each level its head-to-tail identity.", check_by="E06.04.01", title="Back to our question"),
]}
RETIRED, SHOTS_RETIRED = [], []
VCHECKS = {
  "G22": {"kind": "mcq", "card": "E06.04.01", "q": "q2", "options": ["Near the head", "Near the tail", "Everywhere"], "answer": 1,
          "panel": "Where does a gene numbered 13 act?", "why": "High-numbered genes act far back; low-numbered genes act nearer the head."},
  "G23": {"kind": "mcq", "card": "E06.04.01", "q": "q1", "options": ["One private gene", "Mix of genes", "Order of genes"], "answer": 1,
          "panel": "What tells one level from the next?", "why": "Hox genes overlap from level to level, so it is the mix that differs, not a single private gene."},
}
# Mary's pauses (respell.json). Words never change.
_P = """Run a finger down your spine. [pause 600] In the embryo, how did each level know where it belonged
The somites: [pause 400] paired blocks along the embryo's back
And the Hox genes: [pause 400] homeobox genes, [pause 300] drawn here as bars
Now pick two blocks: [pause 400] one near the head, [pause 300] one near the tail. [pause 400] What tells them apart
The clue is in these genes. [pause 500] They are numbered, from one to thirteen
Humans have four sets of these genes, [pause 300] numbered the same way. [pause 500] A fruit fly has one
The genes switch on in the order they sit: [pause 300] low numbers first, [pause 300] high numbers last. [pause 500] But where does each one act
Now the body. [pause 400] We've drawn zones for just five genes. [pause 500] Low numbers act nearer the head, [pause 400] high numbers further toward the tail
So the order they sit in [pause 300] matches their order along the body
How do we know they shape the body? [pause 400] Partly from mice [pause 200] with some Hox genes missing
So here is our guess: [pause 400] one gene for each level. [pause 400] Right
No. [pause 500] Look closely: [pause 300] their zones overlap
So stop at one level, [pause 300] and read which genes are on. [pause 500] Move along, [pause 300] and the mix changes
Each level has its own mix. [pause 700] That mix is the HOX code
Think of an address. [pause 400] The street alone won't find your house. [pause 300] You need every part
But an address only names a place. [pause 600] This mix [pause 200] helps make the place what it is
How? [pause 400] Each Hox gene makes a transcription factor: [pause 400] a protein that controls other genes. [pause 500] More on that later
Not from one gene. [pause 500] Each level's mix helped set it apart
And your spine? [pause 500] Each bone [pause 300] formed under its own mix of Hox genes
Quick check. Where is a gene numbered thirteen most likely to act: [pause 400] near the head, [pause 300] near the tail, [pause 300] or everywhere
What tells one level from the next: [pause 400] one private gene, [pause 300] its mix of genes, [pause 300] or the order its genes sit in
Near the tail. [pause 400] The low numbers act nearer the head
The mix: [pause 300] its HOX code. [pause 400] Hox zones overlap
Head end or tail end? [pause 400] How did each level of your spine know where it belonged
In the embryo, paired blocks line the back. [pause 400] What tells one from the next
Part of the answer: [pause 300] Hox genes, numbered one to thirteen. [pause 400] Low numbers switch on first
Low numbers act nearer the head. [pause 400] High numbers act further toward the tail
But it is not one gene for each level. [pause 400] Look: their zones overlap
So each level has its own mix of Hox genes. [pause 500] Each spine bone [pause 300] formed under its own""".splitlines()
RESPELL = {re.sub(r'\[pause \d+\] ', '', x): x for x in _P}

# Notes for the hand-written docs (table read + storyboard)
SHOT_RULES = [
  "**Every embryo shot is day 28**, from above, back held flat: stamp, ≈ 4–6 mm, scale bar, axes, and the scene's 'body curling not shown' note (N4).",
  "**Hox bands are a sketch**, and the legend chip says so: 'Hox zones (sketch)'. They lie beside the back as see-through lanes. No gene name, vertebra name or exact border (N8).",
  "**Colours:** bands use their own five tokens, never a germ-layer colour (B3). In any shot with bands the tissue is grey, so the two colour sets never meet (N13).",
  "**Order, not dates:** genes switch on only in diagram shots with no embryo and no day stamp (N7).",
  "**Animals are labelled:** the fly and the mouse have a name on screen and never share a frame with the human embryo.",
  "**Said, not drawn:** the address comparison, the adult spine.",
  "**Frame rules** (captions, safe areas, label distance) are as in S1E01. Reduced motion: moves become cuts.",
]
NEWWORK = [
  ("Neural tube and somites, day 28", "S01, S02, S04, S08, S10–S13, S15–S17, SS1, SS2, SS4–SS6", "app scene `sc-E06.01.02` planned (V5c), Blender version comes with S1E09V", "N1, N4"),
  ("**Hox colour bands** (five overlapping lanes)", "S08, S10–S13, S15–S17, SS4–SS6", "no app scene planned", "N5, N8, N13"),
  ("Numbered row of genes, 1 to 13", "S03, S05, S07, S08, S16, SS3, SS4", "no app scene planned", "N5, N6, N7"),
  ("Level marker + column of chips", "S12, S13, S15, S17, SS6", "no app scene planned", "N11"),
  ("Sets of strips: fly, human, mouse", "S06, S09", "2D diagram", "N6, N9"),
  ("One gene, one protein, other genes", "S14", "2D diagram", "N12"),
  ("Five band colours", "every band and strip shot", "tokens and a legend chip, plus a small visual-style extension", "N13"),
]
LEFT_OUT = [
  "The words chromosome, 3′ and 5′, colinearity, paralogous groups and the names HOXA to HOXD: on the card, not in this cut.",
  "Retinoic acid: on the card, not said here.",
  "What goes wrong when a human Hox gene fails: the card names no effect, so the video names none.",
  "The numbered row is a number line, not a real chromosome.",
  "The back is drawn flat; the real embryo is curled by day 28.",
]
READ_NOTES = [
  "**G01** a slow start, as if tracing the spine. Lift on 'how'.",
  "**G08** three clear steps: order, low, high. Then the question opens the next idea.",
  "**G12** a real guess. 'Right?' is light, not a trick voice.",
  "**G13** 'No' lands alone. Then lower the voice for 'look closely'.",
  "**G15** stress 'own', then 'code'.",
  "**G17** 'But' is the turn. Stress 'names', then 'makes'.",
  "**G18** 'More on that later' is light. **G19** lift again: it reopens the first question.",
  "**G22, G23** a short lift on each choice.",
]
GLOSS = [
  ("'level'", "all", "The card's own word for a head-to-tail position"),
  ("'know where it belonged'", "G01, G19, R01", "A way of speaking: the card's General text asks how a level 'knows'. G17–G18 give the mechanism"),
  ("'paired blocks along the back'", "G03, R02", "The card's gloss for somites, minus the neural tube, which the viewer sees"),
  ("'bars'", "G04", "How we draw genes. The numbers come in G06 (f4)"),
  ("'the order they sit'", "G08, G10", "f5 and f6: their order on the chromosome"),
  ("'we've drawn zones for just five genes'", "G09", "About our picture, not a fact"),
  ("'set'", "G07", "The card's plain word for cluster"),
  ("'with some Hox genes missing'", "G11", "f10: mice lacking one or more Hox genes"),
  ("'zones'", "G09, G13, G23a, R05", "f8's own word"),
  ("'an address': street and the other parts", "G16", "Analogy for f8. G17 says where it stops"),
  ("'each bone in your spine'", "G21, R06", "The card's adult line [f8]: each vertebra"),
]
CARDQ = {"i01": "q3, once i02 is watched too", "i04": "q1–q3"}  # which card Check tests an idea
