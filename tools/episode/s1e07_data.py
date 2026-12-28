# S1E07 Secondary and tertiary villi — the one source of the scripts and shot list (S1E07P, Bio · Episode · S1E07 script, 23 Dec 2026).
# EDIT: lines live here; build.py --episode S1E07 renders the JSON. Same shape as s1e05_data.py, spec 2.
# Facts: only E05.06.01, a DRAFT card (Studio home handoff/c3a, gated, not committed). `draft_dep` marks lines whose words lean on its exact wording.
# scene_refs / rows = scene-fact rows (claude/drafts/v5-scene-facts-draft.md) that the picture uses; they never replace a card fact.
# Plain-word glosses that are not card facts are listed in studio-docs/episodes/S1E07/table-read.md.

EPISODE, TITLE = "S1E07", "Secondary and tertiary villi"
WPM = 143  # planning rate, as S1E01; the table read adds an estimate in Mary's voice (D-138)

PROFILES = {
  "general": {"name": "General Lesson cut", "frame": "16:9 (1920×1080 master, 1280×720 ship)", "level": "General", "depth": "Tier B core",
              "type": "Mystery, one villus", "length_target": [100, 190], "language": "English", "host": "Nani (H-a)"},
  "short": {"name": "9:16 Short", "frame": "9:16 (1080×1920 master, 720×1280 ship)", "level": "General / pre-med", "depth": "one idea",
            "type": "Short (6 × 8 s)", "length_target": [44, 60], "language": "English", "host": "Nani (H-a)"},
}

V = lambda *n: [f"E05.06.01#{i}" for i in n]   # the draft card

GENERAL = [
  # Cold open — one line, ≤ 10 s
  dict(id="G01", seg="Open", shot="S01", text="Before your heart's first beat, tiny fingers in the early placenta, the villi, already had blood vessels. Where did those come from?", facts=V("f3", "f5"), new=["villus"], hold=1.0, kind="question"),
  # Meet the parts — names and looks only
  dict(id="G02", seg="Open", shot="S02", text="To answer that, meet two parts.", facts=[], hold=0.3, kind="primer"),
  dict(id="G03", seg="Open", shot="S02", text="The cytotrophoblast: the cells packed inside this finger.", facts=V("f1"), new=["cytotrophoblast"], hold=0.4, kind="primer"),
  dict(id="G04", seg="Open", shot="S03", text="And the mesoderm: here, a tissue at the finger's base.", facts=V("f2", "f4"), hold=2.0, kind="primer", draft_dep=True),
  # 1 — what is inside at the start
  dict(id="G05", seg="1 Inside a finger", shot="S04", text="Let's follow one finger, one villus, from the start of week three.", facts=V("f1"), hold=0.6),
  dict(id="G06", seg="1 Inside a finger", shot="S05", text="Its outer layer is made of cells that have fused together: the syncytium.", facts=V("f1"), new=["syncytium"], hold=0.8),
  dict(id="G07", seg="1 Inside a finger", shot="S06", text="Under that, the whole core is cytotrophoblast. No blood vessels yet.", facts=V("f1", "f3"), hold=0.8, draft_dep=True),
  dict(id="G08", seg="1 Inside a finger", shot="S07", text="Take a guess. Will the vessels grow in from the mother, grow in from the embryo, or form right here?", facts=[], hold=2.0, kind="question"),
  # 2 — a new core
  dict(id="G09", seg="2 A new core", shot="S08", text="First, the mesoderm moves in. It grows into the core, from the base toward the tip.", facts=V("f2"), hold=1.0, draft_dep=True),
  dict(id="G10", seg="2 A new core", shot="S09", text="Cut it across, and it's built like a pencil: paint, wood and lead.", facts=V("f6"), hold=0.6, kind="analogy"),
  dict(id="G11", seg="2 A new core", shot="S09", text="The paint is the syncytium. The wood is the cytotrophoblast. The lead is the mesoderm, but this lead grew in later.", facts=V("f6", "f2"), hold=1.0, kind="analogy", draft_dep=True),
  dict(id="G12", seg="2 A new core", shot="S10", text="Before mesoderm, it was a primary villus. With mesoderm, it's a secondary villus. Same finger, new core. So where are the vessels?", facts=V("f1", "f2", "m1"), new=["primary villus", "secondary villus"], hold=2.0),
  # 3 — vessels, made inside
  dict(id="G13", seg="3 Made inside", shot="S11", text="Watch the core. By the end of week three, the mesoderm has made blood cells and small vessels.", facts=V("f3"), hold=1.0, draft_dep=True),
  dict(id="G14", seg="3 Made inside", shot="S12", text="So the vessels form right here, inside the finger. Now it's a tertiary villus.", facts=V("f3"), new=["tertiary villus"], hold=1.2),
  dict(id="G15", seg="3 Made inside", shot="S13", text="Then they link up: first with vessels at the finger's base, then, through a stalk, with the embryo's own.", facts=V("f4"), hold=1.0, draft_dep=True),
  dict(id="G16", seg="3 Made inside", shot="S14", text="And the mother's blood? It flows around the villi, not inside them.", facts=V("f7", "m2"), hold=1.0),
  dict(id="G17", seg="3 Made inside", shot="S15", text="One thing is still missing: a heartbeat. When it starts, around the end of week three, the villi can supply food and oxygen.", facts=V("f5"), hold=2.0, draft_dep=True),
  # Close — payoff, adult anchor, 2 Checks, preview + teaser
  dict(id="G18", seg="Close", shot="S16", text="So where did the vessels come from? They were made inside. First a core of cells, then mesoderm, then vessels. One finger, three stages.", facts=V("f1", "f2", "f3", "m1"), hold=1.0),
  dict(id="G19", seg="Close", shot="S17", text="Some of these villi go on to form the baby's part of the placenta.", facts=V("f10"), hold=0.6, draft_dep=True),
  dict(id="G20", seg="Close", shot="S18", text="Quick check. What makes a villus secondary: mesoderm in its core, vessels, or a second branch?", facts=[], hold=4.0, kind="check", check="card E05.06.01 q1, spoken short (f2); chips 'Mesoderm in core' / 'Vessels in core' / 'A second branch'"),
  dict(id="G20a", seg="Close", shot="S18", text="Mesoderm in its core. Vessels would make it tertiary.", facts=V("f2", "f3"), hold=1.5, kind="reveal"),
  dict(id="G21", seg="Close", shot="S19", text="And whose blood is inside a tertiary villus: the mother's, the embryo's, or a mix?", facts=[], hold=4.0, kind="check", check="card E05.06.01 q2 (refutes m2; f4, f7); chips 'The mother's' / 'The embryo's' / 'A mix'"),
  dict(id="G21a", seg="Close", shot="S19", text="The embryo's. The mother's blood stays outside.", facts=V("f4", "f7", "m2"), hold=1.5, kind="reveal"),
  dict(id="G22", seg="Close", shot="S20", text="How these fingers first sprout, we'll save for later.", facts=[], hold=0.4, kind="frame"),
  dict(id="G23", seg="Close", shot="S20", text="Next: what can the embryo's three layers build in five weeks?", facts=[], hold=1.0, kind="teaser"),
]

SHORT = [
  dict(id="R01", seg="Ch1 hook", shot="SS1", text="Before your heart's first beat, tiny fingers in the early placenta already had blood vessels. How?", facts=V("f3", "f5"), hold=0.8, kind="question"),
  dict(id="R02", seg="Ch2", shot="SS2", title="ONE FINGER", text="This finger is a villus. In early week three, it's packed with cells under a fused outer layer.", facts=V("f1"), new=["villus"], hold=0.8),
  dict(id="R03", seg="Ch3", shot="SS3", title="A NEW CORE", text="Then a new tissue, mesoderm, grows in from the base and becomes the core.", facts=V("f2"), new=["mesoderm"], hold=1.5, draft_dep=True),
  dict(id="R04", seg="Ch4", shot="SS4", title="MADE INSIDE", text="By the end of week three, that mesoderm has made blood cells and small vessels, right there.", facts=V("f3"), hold=1.5, draft_dep=True),
  dict(id="R05", seg="Ch5", shot="SS5", title="LINKED UP", text="They link up with the embryo's own vessels. The mother's blood stays outside, around the finger.", facts=V("f4", "f7", "m2"), hold=1.5, draft_dep=True),
  dict(id="R06", seg="Ch6 payoff", shot="SS6", title="READY IN TIME", text="So the vessels were made inside the fingers, ready for the heart's first beat.", facts=V("f3", "f5"), hold=1.8, draft_dep=True),
  dict(id="R07", seg="End card", shot="SS7", text="Full episode in the app.", facts=[], hold=1.0, kind="endcard"),
]
SCRIPTS = {"general": GENERAL, "short": SHORT}

NEWV, V5B, SAC = "new: growing villus", "sc-E08.04.02", "sc-E08.03.01"
ILL, SIM, TC = "Size illustrative", "Simplified", "Time compressed"
def shot(id, kind, scene, day, view, what, labels, tag, needs=(), new="none", **k):
    return dict(id=id, kind=kind, scene=scene, day=day, view=view, what=what, labels=list(labels), tag=tag, needs=list(needs), new=new, **k)
SHOTS = [
  shot("S01", "3D+host", "host / " + SAC, "21", "the sac in the uterus, slow push-in to the villi; hard cut to Nani on her own plate at 'Where did'", "The villi stand all round the sac, one accent ring on a few of them. Then Nani asks", ["Villi"], "Not to scale", ["N1", "N9"], "host take", rows=["F1"], key="Nani: warm key, no tokens on screen"),
  shot("S02", "3D", NEWV, "15", "one villus cut lengthwise, base low, tip high, still", "Primer 1: the cytotrophoblast core lit, rest dimmed", ["Cytotrophoblast"], ILL, ["N2", "N3", "N5"], "villus, stage 1"),
  shot("S03", "3D", NEWV, "15", "same camera, eases ≤ 15°", "Primer 2: the mesoderm lit below the base, outside the villus core; then both parts in place for the 2 s hold. No movement of tissue", ["Mesoderm", "Cytotrophoblast"], ILL, ["N2", "N3", "N5"], "villus, stage 1 + its base"),
  shot("S04", "3D", NEWV, "15", "the whole villus, uncut, among dimmed neighbours; slow push-in", "One villus gets the accent ring and keeps it as 'our villus' until S16. The neighbours stay plain", ["Villus"], ILL, ["N2", "N3"], "villus, stage 1, uncut"),
  shot("S05", "3D", NEWV, "15", "the front opens to the lengthwise cut", "The outer layer lit: one sheet with no cell borders in it", ["Syncytium"], ILL, ["N2", "N4"], "villus, stage 1"),
  shot("S06", "3D", NEWV, "15", "same cut, moves closer to the core", "The core lit: separate cells across its full width, base to tip", ["Cytotrophoblast"], ILL, ["N2", "N4"], "villus, stage 1"),
  shot("S07", "3D", NEWV, "15", "same cut, a little wider, still; 2 s hold", "The guess: one ring steps to the space outside, the base, the core, in time with the voice. The ring leaves our villus for this shot and returns at S08. The labels are edge pointers: an arrow off-frame past the tip (Mother) and past the base (Embryo), no dot on tissue. No vessels drawn anywhere", ["Mother", "Embryo"], ILL, ["N2", "N3"], "ring places"),
  shot("S08", "3D", NEWV, "week 3", "same cut, still, so the change is the only movement", "MORPH 1: mesoderm grows from the base toward the tip inside the core; the cytotrophoblast becomes a layer around it", ["Mesoderm"], TC, ["N2", "N3", "N5", "N6"], "villus, stage 1 → 2", tag_also=ILL),
  shot("S09", "3D", NEWV, "week 3", "turns to the cross-section and holds still", "The three layers light up from outside in, as the voice names them. No pencil on screen", ["Syncytium", "Cytotrophoblast", "Mesoderm"], ILL, ["N2", "N4", "N5"], "cross-section, stage 2"),
  shot("S10", "3D", NEWV, "week 3", "the same cross-section, twice in one frame: left before, right after, an arrow between; 2 s hold", "Same outline, only the core differs, so it reads as one villus at two times. One ring: on the left picture at 'Before', it moves to the right one at 'With'", ["Primary villus", "Secondary villus"], ILL, ["N2", "N5", "N6", "N7"], "cross-sections, stages 1 and 2"),
  shot("S11", "3D", NEWV, "week 3 → 21", "close on the mesoderm core, lengthwise cut, still", "MORPH 2: blood cells and short vessels appear together inside the mesoderm, then the short vessels join. Nothing enters from outside", ["Blood cells", "Vessels"], TC, ["N2", "N5", "N6", "N8"], "villus, stage 2 → 3", tag_also=ILL),
  shot("S12", "3D", NEWV, "21", "turns to the cross-section, still", "The finished cross-section: syncytium, cytotrophoblast, mesoderm core, capillaries in the core", ["Tertiary villus"], ILL, ["N2", "N4", "N5"], "cross-section, stage 3"),
  shot("S13", "3D", NEWV + " + " + SAC, "21", "back to the lengthwise cut, down to the base; hard cut to the whole sac", "The villus vessels join vessels at the base. Then, on the sac, one lit path runs from a villus through the stalk to the embryo", ["Embryo"], SIM, ["N2", "N5", "N9", "N10"], "vessels at the base; path on the sac", scene2=SAC, rows=["F1"], tag_also=ILL),
  shot("S14", "3D", NEWV, "21", "cross-section, a little wider, still", "The space around the villus lit as the mother's blood; the vessels inside stay in the embryo's blood colour, unlabelled. The two never touch", ["Mother's blood"], ILL, ["N2", "N4", "N5"], "cross-section, stage 3"),
  shot("S15", "3D", V5B, "21 → 28", "holds the S14 cross-section through 'a heartbeat'; cuts to the V5b villus on 'the villi can supply'; slow pull-back; 2 s hold", "END STATE: week 4, four layers between the two bloods, core still in the mesoderm pattern. No heart drawn, and nothing crosses before the heartbeat; on 'food and oxygen' a few dots cross from outside to the vessels", [], SIM, ["N2", "N4", "N5", "N11"], "crossing dots", tag_also=ILL, rows=["H1"]),
  shot("S16", "3D", NEWV, "15 → 21", "cross-section, still", "Payoff: the same villus runs through its three stages in place, one step each on 'a core of cells', 'then mesoderm', 'then vessels'; the ring stays on it", [], TC, ["N2", "N5", "N6"], "cross-section, stages 1–3 in one take", tag_also=ILL),
  shot("S17", "3D", SAC, "56", "the sac in the uterus, slow move to the bushy side", "The villi on one side are bushy and lit, the others thin and dimmed", ["Baby's part"], "Not to scale", ["N9"], "none", rows=["F3"]),
  shot("S18", "check", NEWV, "week 3", "cross-section, labels and ring off", "Check 1: the plain stage 1 cross-section, so the picture does not give the answer. On the reveal the mesoderm core grows in, with the tag 'Time compressed'", ["Mesoderm"], ILL, ["N2", "N5", "N6"], "cross-section, stage 1 → 2", tag_also=TC),
  shot("S19", "check", NEWV, "21", "cross-section, labels off, both bloods in neutral grey", "Check 2: on the reveal the vessels take the embryo's blood colour, then the space outside takes the mother's", ["Embryo's blood", "Mother's blood"], ILL, ["N2", "N4", "N5"], "cross-section, stage 3, neutral bloods"),
  shot("S20", "host", "host", None, "to camera", "Nani closes: one line on a later season, then the teaser question. No props, no diagram", [], None, ["N1"], "host take", reuse="S1E01/S24", key="warm key"),
  shot("SS1", "host+3D", NEWV, "21", "frame 1: one stage 3 villus, cut open, fills the frame; Nani cut-in at ~1.5 s on her own plate, then back", "Hook: the villus, its vessels and the first caption at 0 s, so it works muted", [], ILL, ["N1", "N2"], "villus, stage 3"),
  shot("SS2", "3D", NEWV, "15", "whole villus → cut open → close on the core (3 cuts, none over 3 s)", "Separate cells inside, one fused sheet outside", ["Villus"], ILL, ["N2", "N4"], "villus, stage 1"),
  shot("SS3", "3D", NEWV, "week 3", "lengthwise cut → cross-section (2 cuts, the morph runs without a cut)", "Morph 1, as S08; ends on the new core", ["Mesoderm"], TC, ["N2", "N5", "N6"], "stage 1 → 2, as S08", tag_also=ILL),
  shot("SS4", "3D", NEWV, "week 3 → 21", "close on the core → cross-section (2 cuts, the morph runs without a cut)", "Morph 2, as S11", ["Vessels"], TC, ["N2", "N5", "N6", "N8"], "stage 2 → 3, as S11", tag_also=ILL),
  shot("SS5", "3D", NEWV + " + " + SAC, "21", "base → sac with the lit path → cross-section with the mother's blood (3 cuts, none over 3 s)", "The link to the embryo, then the two bloods apart", ["Mother's blood"], SIM, ["N2", "N4", "N5", "N9", "N10"], "as S13 and S14", scene2=SAC, rows=["F1"], tag_also=ILL),
  shot("SS6", "3D", V5B, "21 → 28", "stage 3 villus, lengthwise cut, on 'made inside' → its cross-section, still day 21, on 'first beat' → in the 1.8 s hold, cut to the V5b cross-section with the stamp 'One week later' (3 cuts)", "The vessels in the core, then the end state, week 4", [], ILL, ["N2", "N4", "N5", "N11"], "none", rows=["H1"]),
  shot("SS7", "endcard", "end card", None, "—", "'Full episode in the app' + chip 'Villi · Part 7'; backdrop = the SS6 frame", [], ILL, (), "none", reuse="S1E01/SS7"),
]

NEEDS = {
  "N1": "Host takes: Nani asks G01, the Short's cut-in and the close (S20), in both cameras. Same rig as S1E01. Step: S1E07V.",
  "N2": "NEW geometry · one villus with three stages. Parametric: a blunt finger with a lengthwise cut and a cross-section. Stage 1 = cytotrophoblast core under syncytium. Stage 2 = mesoderm core, one layer of cytotrophoblast around it, syncytium outside. Stage 3 = stage 2 + vessels in the core. The stage 3 cross-section must match sc-E08.04.02 day 28 (outline, layer order, colours, number of vessels; patterns as N5) so S14 can cut to S15. No branches. Step: S1E07V.",
  "N3": "Ends: a villus can point any way, so there is no cranial/caudal key (as sc-E08.04.02). Name the two ends instead: 'Embryo's side' at the base, 'Mother's side' at the tip and around it. Keep the base low in every lengthwise shot. In S07 the ends are pointers, not dots. The stamp gives the embryo's day and length: day 15 ≈ 0.2 mm, day 21 ≈ 2–3 mm, day 28 ≈ 4–6 mm (E06.06 Tbl 6.4), day 56 CRL ≈ 28–30 mm (row F3). Step: S1E07V (G-Sci on stills).",
  "N4": "Size: no source gives a thickness for these layers this early (Q9). Every villus shot carries 'Size illustrative' and no scale number. Do not let the look suggest a measured ratio. Step: S1E07V (G-Sci on stills).",
  "N5": "Colour (owner, 24 Dec 2026, Q-d). V5b's placenta palette for the whole villus, in every shot: segment mode only, as visual-style §11, no exception. The link to S1E01–S1E05 is the pattern and the word: the mesoderm core is the dark placenta 'fetal' shade with the series' mesoderm pattern (`hatch`, the 45° stripe; B3), and it is labelled 'Mesoderm' when it first appears and is named (S03 and S08; SS3 in the Short). V5b uses `hatch` for the capillary lining, which lies against the core, so here the lining takes V5b's `speck` and the core takes `hatch`. Syncytium stays `dots`, cytotrophoblast `rings`. G-ART + G-A11Y, on the animatic: (1) pattern legibility at 210 px high and at 720p after compression (period ≥ 6 px), hatch vs speck above all, and also while the core is growing in S08 and S11. (2) Colour-blind contrast, protan / deutan / tritan and greyscale. Weakest pairs by calculation (ΔE00, floor 15): syncytium vs cytotrophoblast ≈ 9 in normal vision and 5–9 simulated, so dots vs rings and the edge line must carry it; core vs fetal blood ≈ 10 in tritan, with the capillary lining always between them. Mother's vs embryo's blood is safe (≥ 42). Check S06, S09, S12, S14, S15, S19 and SS5. Step: S1E07V (G-Art, G-A11y + G-Sci).",
  "N6": "Morphs, not cuts: S08, S11 and S16 change one villus in place. Never show three villi side by side as three kinds (card m1). S10 is the one double frame: same outline and an arrow. The book gives no day for stage 2, so S08–S10 are stamped 'Week 3', never a day. Step: S1E07V (G-Sci on stills).",
  "N7": "S10 at 210 px high: two cross-sections and two two-word labels. If it is too small, show 'before' first, then 'after', in the same place. Step: S1E07V animatic (G-Art).",
  "N8": "S11: vessels appear inside the mesoderm. No vessel tip grows in from the base or from outside, before or during this shot. Fade both in together; do not show which forms first, and name no cell type. The link at the base comes only in S13. Step: S1E07V (G-Sci on stills).",
  "N9": "The sac shots (S01, S13, S17, SS5) use sc-E08.03.01, rows F1 and F3. It is already built in the app but not in Blender. If Blender time is short, S01 and S17 can be app-scene stills. Step: S1E07V.",
  "N10": "S13 path: one lit line from a villus, through the stalk, to the embryo. The voice says 'a stalk'; do not label it. sc-E08.03.01 has no vessels in the stalk at day 21, so the line is an overlay. No direction arrow and no flow: the heart has not started. Step: S1E07V (G-Sci on stills).",
  "N11": "S15 and SS6 end on sc-E08.04.02 day 28 (row H1, four layers). Same colours as the app scene; only the core and capillary-lining patterns are swapped (N5), so nothing changes at the cut. The app scene keeps its own patterns and its label 'Connective tissue'. Show day 28 only once the voice has said when the heart starts (S15 'the villi can supply', SS6 only after the line, with the stamp 'One week later'): by then it is beating, so it can't sit under 'still missing'. The stamp still reads day 28: that frame shows a week later, not the first beat. It exists in the app; S1E07V needs the same shape in Blender. The dots go from the mother's blood, across all four layers, into the vessels; whole blood cells never cross. Do not show the two-layer state (row H2): that is month 4. Step: S1E07V (G-Sci on stills).",
  "N12": "Draft card: E05.06.01 is gated but not committed. If its wording changes at C3A, re-check the lines marked draft_dep and both Checks. Step: S1E07V start check.",
  "N13": "Own picture, not the book's: the three cross-sections are a book figure (Fig 5.11). Use our cut villus, our angle and one villus changing over time. No row of three flat circles. Cuts: SS3 and SS4 hold one unbroken morph each, a deliberate exception to a cut every 1–3 s (playbook §5b). Step: S1E07V (G-Sci, G1).",
}

PRONUN = [
  ("villus", "VIL-us", "ˈvɪləs"), ("villi", "VIL-eye", "ˈvɪlaɪ"), ("cytotrophoblast", "SY-toh-TROH-fuh-blast", "ˌsaɪtoʊˈtɹoʊfəˌblæst"),
  ("syncytium", "sin-SISH-ee-um", "sɪnˈsɪʃiəm"), ("mesoderm", "MEZ-oh-derm", "ˈmɛzəˌdɜɹm"), ("placenta", "pluh-SEN-tuh", "pləˈsɛntə"), ("lead (pencil)", "LED", "lɛd"), ("tertiary", "TUR-shee-air-ee", "ˈtɜɹʃiˌɛɹi"),
]
LEXICON = ["vill", "cytotrophoblast", "syncytium", "syncytiotrophoblast", "trophoblast", "mesoderm", "ectoderm", "endoderm", "chorion", "decidua", "connecting stalk", "capillar", "lacuna", "intervillous",
  "endothelium", "anchoring", "extraembryonic", "umbilical", "haemochorial", "primary villus", "secondary villus", "tertiary villus"]
KNOWN = {"general": [], "short": []}

SPEC = 2
CORE = ["E05.06.01"]
REVIEW = {"general": {"mesoderm": "E00.01.04"}, "short": {}}
PRIMER = {"general": {"parts": [
    {"term": "cytotrophoblast", "line": "G03", "card": "E05.06.01", "token": "s-placenta-fetal, light + rings", "view": "day 15, lengthwise cut, still"},
    {"term": "mesoderm", "line": "G04", "card": "E05.06.01", "token": "s-placenta-fetal, dark + hatch (mesoderm pattern)", "view": "day 15, ≤ 15° ease; then both parts in place"}], "hold": 2.0, "target_s": 15}}
IDEAS = {"general": [
    dict(id="S1E07.G.i01", frm="G01", to="G08", objective="Recognise the first stage of a villus: a cytotrophoblast core under syncytium.", check_by="E05.06.01", title="Inside a finger", next_q="Where will the vessels come from?"),
    dict(id="S1E07.G.i02", frm="G09", to="G12", objective="Say what makes a villus secondary.", check_by="G20", title="A new core", next_q="So where are the vessels?"),
    dict(id="S1E07.G.i03", frm="G13", to="G17", objective="Say whose blood the vessels of a tertiary villus carry.", check_by="G21", title="Made inside", next_q="Can you order the three stages?"),
    dict(id="S1E07.G.i04", frm="G18", to="G23", objective="Put the three stages of a villus in order.", check_by="E05.06.01", title="One finger, three stages"),
]}
RETIRED, SHOTS_RETIRED = [], []
VCHECKS = {
  "G20": {"kind": "mcq", "card": "E05.06.01", "q": "q1", "options": ["Mesoderm in core", "Vessels in core", "A second branch"], "answer": 0,
          "panel": "What makes a villus secondary?", "why": "Mesoderm growing into the core is what makes a villus secondary. Vessels come one stage later."},
  "G21": {"kind": "mcq", "card": "E05.06.01", "q": "q2", "options": ["The mother's", "The embryo's", "A mix"], "answer": 1,
          "panel": "Whose blood flows inside the vessels of a tertiary villus?", "why": "The vessels in the villus link to the embryo's own. The mother's blood stays in the spaces outside."},
}

# Pauses for Mary (respell.json). The words never change, but "lead" is spelled "led" so Mary does not say "leed".
PAUSES = {
  "G22": "How these fingers first sprout, [pause 300] we'll save for later.",
  "G20a": "Mesoderm in its core. [pause 300] Vessels would make it tertiary.",
  "G01": "Before your heart's first beat, [pause 200] tiny fingers in the early placenta, [pause 200] the villi, [pause 200] already had blood vessels. [pause 400] Where did those come from?",
  "G02": "To answer that, [pause 200] meet two parts.",
  "G03": "The cytotrophoblast: [pause 400] the cells packed inside this finger.",
  "G04": "And the mesoderm: [pause 300] here, a tissue at the finger's base.",
  "G05": "Let's follow one finger, [pause 200] one villus, [pause 300] from the start of week three.",
  "G06": "Its outer layer is made of cells that have fused together: [pause 400] the syncytium.",
  "G07": "Under that, [pause 200] the whole core is cytotrophoblast. [pause 400] No blood vessels yet.",
  "G08": "Take a guess. [pause 400] Will the vessels grow in from the mother, [pause 300] grow in from the embryo, [pause 300] or form right here?",
  "G09": "First, the mesoderm moves in. [pause 400] It grows into the core, [pause 200] from the base toward the tip.",
  "G10": "Cut it across, [pause 300] and it's built like a pencil: [pause 300] paint, [pause 200] wood [pause 200] and led.",
  "G11": "The paint is the syncytium. [pause 400] The wood is the cytotrophoblast. [pause 400] The led is the mesoderm, [pause 300] but this led grew in later.",
  "G12": "Before mesoderm, [pause 200] it was a primary villus. [pause 300] With mesoderm, [pause 200] it's a secondary villus. [pause 400] Same finger, new core. [pause 300] So where are the vessels?",
  "G13": "Watch the core. [pause 500] By the end of week three, [pause 300] the mesoderm has made blood cells [pause 300] and small vessels.",
  "G14": "So the vessels form right here, [pause 200] inside the finger. [pause 400] Now it's a tertiary villus.",
  "G15": "Then they link up: [pause 300] first with vessels at the finger's base, [pause 300] then, through a stalk, [pause 200] with the embryo's own.",
  "G16": "And the mother's blood? [pause 400] It flows around the villi, [pause 300] not inside them.",
  "G17": "One thing is still missing: [pause 400] a heartbeat. [pause 400] When it starts, [pause 200] around the end of week three, [pause 200] the villi can supply food and oxygen.",
  "G18": "So where did the vessels come from? [pause 300] They were made inside. [pause 400] First a core of cells, [pause 200] then mesoderm, [pause 200] then vessels. [pause 300] One finger, three stages.",
  "G19": "Some of these villi [pause 400] go on to form [pause 200] the baby's part of the placenta.",
  "G20": "Quick check. [pause 300] What makes a villus secondary: [pause 300] mesoderm in its core, [pause 200] vessels, [pause 200] or a second branch?",
  "G21": "And whose blood is inside a tertiary villus: [pause 300] the mother's, [pause 200] the embryo's, [pause 200] or a mix?",
  "G21a": "The embryo's. [pause 300] The mother's blood stays outside.",
  "G23": "Next: [pause 400] what can the embryo's three layers [pause 200] build in five weeks?",
  "R01": "Before your heart's first beat, [pause 200] tiny fingers in the early placenta [pause 200] already had blood vessels. [pause 300] How?",
  "R02": "This finger is a villus. [pause 400] In early week three, [pause 200] it's packed with cells under a fused outer layer.",
  "R03": "Then a new tissue, [pause 200] mesoderm, [pause 200] grows in from the base and becomes the core.",
  "R04": "By the end of week three, [pause 300] that mesoderm has made blood cells [pause 300] and small vessels, [pause 300] right there.",
  "R05": "They link up with the embryo's own vessels. [pause 400] The mother's blood stays outside, [pause 200] around the finger.",
  "R06": "So the vessels were made inside the fingers, [pause 300] ready for the heart's first beat.",
}
