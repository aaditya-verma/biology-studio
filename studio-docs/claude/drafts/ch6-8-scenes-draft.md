# Ch 6–8 scenes — draft (ideation, no lock)

*(Purpose: plan the 3D scenes for the 23 Ch 6–8 Tier A cards. Draft only: nothing built, no repo change. Chat: `Bio · Ideation · Ch 6–8 scenes`, 17 Dec 2026. Read: STATUS, RULES B2–B4 C2 C4 C13 H4 H5 H8, scene-spec, scenes + cards index, steps.json C2/V2–V4/GATE, D-036 D-054 D-058 D-075 D-113, dossiers ch06–ch08 §1–§2 + scene notes. Saved to the repo by `Bio · Build · V5a trunk scene`, 20 Dec 2026, as pasted by the owner.)*

## 0. In one screen
- **8 scenes for 23 cards** (today: 0). One new engine piece does most of the work: a **`loft`** part (layer outlines keyed by day, swept along a straight or curved path). Cross-section, folding, neural tube, diaphragm and villus are all lofts.
- **S1 reuse:** 4 scenes feed S1E08–S1E18 (Ch 6–7). Ch 8 scenes feed S4E01–S4E04 later.
- **Cost:** ~11 build chats in 5 rows (V5a–V5e), each scene well under the phone budget (largest ≈ 90k triangles; Measured ceiling > 300k, H8 cap 150k).
- **Spec gaps to fix first (C2):** fetal ages have no Carnegie stage; µm-scale scenes; Ch 8 has no germ-layer colours (maternal vs fetal need telling apart).
- **8 owner questions** in §5, each with a recommendation.

## 1. The scenes

Days = book days after fertilization (B6); sizes from dossier §1 tables; every key gets stage + ≈ size + cite + mark (B2, B7). Drills: R rotate · F folded · T trace · L label · D day · O order the frames.

### S-A `sc-E07.01.01` — A tube on a tube (trunk cross-section) · 7 cards
- **Days:** 17 (CS7, three strips) → 19 (CS8/9, clefts) → 20 (CS9, split) → 21 (CS9/10, cavity open to the outside) → 24 (CS11, side folds meet) → 28 (CS12/13, closed tube + dorsal mesentery). Exactly the ch07 §1 scene note.
- **Parts:** NEW `loft` (straight path, ~0.1 mm thick slab) with one profile per layer per key: surface ectoderm, neural plate → tube, notochord, paraxial / intermediate / lateral plate (somatic + splanchnic), endoderm → gut, amnion + yolk sac rims. Reuse `axes`, `ruler`, `tracer`. No disc.
- **Drills:** L (three strips; somatopleure vs splanchnopleure; dorsal mesentery) · D (19 vs 21 vs 28) · O (order 4 cuts) · F (body wall closed at this level?) · T (a lateral-plate cell → body wall or gut wall).
- **Cards:** E06.02.01, E06.02.05★, E06.02.06, E07.01.01, E07.02.01, E07.02.02★, E07.03.01 (★ = exam-high).

### S-B `sc-E06.01.02` — Neural tube and somites (the back, week 3–4) · 6 cards
- **Days:** 18 (CS8, plate over notochord) → 20 (CS9, folds + 1–4 somites) → 22 (CS10, fusing at the neck, 7–10) → 25 (CS11, cranial neuropore shut, 13–20) → 28 (CS12, caudal shut, 26–29) → 30 (CS13, 34–35; somite split on the cut). ch06 §1 + Tbl 6.2 ✔✔.
- **Parts:** reuse `disc` + `notochord` at day 18 (from sc-E05.02.01). NEW `neural` (a loft: plate → folds → tube, a closure front zipping both ways from somite 5, two neuropores). NEW `somites` (pairs = count(day), head → tail; `split` 0–1 shows sclerotome vs dermomyotome on an x-cut). Reuse `tracer` (crest cell; sclerotome cell).
- **Drills:** D (count the somites → day) · O (plate → groove → tube cuts) · L (folds, neuropores, somite parts) · F (tube closed at this level?) · **R** (match the dorsal view) · T (trunk crest: dorsal route vs through the front half of a somite).
- **Cards:** E06.01.01, E06.01.02, E06.01.03★, E06.01.04, E06.02.02, E06.02.04.
- **Note:** a flat back with a disclaimer "body curling not shown" (owner Q5). Book's one fusion start point, not the human β site (D-039 ✚ stays in More).

### S-C `sc-E06.03.01` — Body folding (midsagittal half) · 3 cards
- **Days:** 17 → 22 (CS10, head fold, heart under the head) → 24 (CS11, portals) → 28 (CS12/13, gut regions, vitelline duct) → 35 (CS14/15, endoderm buds). ch07 §1 midsagittal note + ch06 §2.
- **Parts:** the same `loft` profiles swept along a **curved** midline (head + tail fold params); gut tube regions, oropharyngeal + cloacal membranes, vitelline duct, allantois, septum transversum, heart tube (`ctx`), amnion, yolk sac. Day 35: lung, liver, pancreas, thyroid, bladder buds as small lofts. Cut `y` by default.
- **Drills:** **F** (folded or not — its first real use, C2 to-do) · **R** (side view) · L (fore-, mid-, hindgut; membranes) · O (folding order) · D.
- **Cards:** E06.03.01, E06.03.02, E06.03.03★.

### S-D `sc-E07.05.01` — Diaphragm (seen from below) · 1 card
- **Days:** week 5 (~32 d, CS14) → week 6 (~40 d, CS16) → week 7 (~46 d, CS18) → month 4 (fetal). ch07 §1; folds ✔✔, membranes ✔, month 4 ✔.
- **Parts:** `loft` sheets (straight, thin): septum transversum, pleuroperitoneal folds → membranes, oesophageal mesentery, body-wall rim; a C3–C5 segment ruler for the descent.
- **Drills:** L (four parts) · O (5 → 7 wk → month 4) · D.
- **Cards:** E07.05.01.

### S-E `sc-E06.00.01` — Weeks 3 to birth (growth strip) · 2 cards
- **Days:** 21 → 28 → 35 → 56 (CS23, end of the embryonic period) → wk 12 → 20 → 28 → 38 (266 d). Per-key `fit_mm` (true size, ≈ 1.5 mm → CRL ≈ 36 cm); head ½ → ⅓ → ¼ (ch08 §1).
- **Parts:** NEW `form` (a curved spine + radius profile per key, head as its own lobe; eases between keys). Stamp gains the second clock (wk 38 = 40 wk LMP) for E08.01.03.
- **Drills:** D (which week?) · O (order by size) · L (head share).
- **Cards:** E06.00.01, E08.01.03★.

### S-F `sc-E08.03.01` — The sac in the uterus · 2 cards
- **Days:** wk 3 → wk 5 (umbilical ring) → wk 8 → month 3 (amnion meets chorion; cavity gone) → month 4. ch08 §1–§2.
- **Parts:** NEW `sac` (nested shells: uterine wall, decidua basalis / capsularis / parietalis, chorion with villus density frondosum vs laeve, amnion, chorionic cavity, yolk sac, connecting stalk → cord with gut loops wk 6–12), embryo = `form`. Cut `y` default; "not to scale" disclaimer where the uterus shows (ch08 §8).
- **Drills:** L (three deciduae; frondosum vs laeve; cord 2 A + 1 V on an x-cut) · O (amnion fills the cavity) · D.
- **Cards:** E08.03.01★, E08.05.01★.

### S-G `sc-E08.04.01` — Placenta cut-away · 1 card
- **Days:** month 4 → month 5 (septa, cotyledons) → term.
- **Parts:** NEW `villi` (instanced branching trees in the intervillous space), chorionic + basal plates, decidual septa, spiral arteries, veins, cord insertion. Disclaimer "far fewer villi than real".
- **Drills:** L · T (maternal blood: spiral artery → space → vein; needs `tracer.in` to name this scene's spaces — spec) · O.
- **Cards:** E08.04.01.

### S-H `sc-E08.04.02` — The placental membrane (one villus, cut across) · 1 card
- **Days:** early (4 layers) → month 4 (syncytium + endothelium). ch08 §2 ✔.
- **Parts:** `loft` cross-section at µm scale (`mm_per_unit` 0.001): fetal capillary, endothelium, core, cytotrophoblast, syncytium, maternal blood.
- **Drills:** L (layers) · O (4 → 2) · D.
- **Cards:** E08.04.02★.

Every card's `scene` field gets its scene (D-058 lifted card by card); drills join `checks[]` (D-054), so each card edit clears its passes and goes back to G-Sci + G-Learn (card-spec §5).

## 2. One scene, three outputs — S1 reuse
| Scene | App (viewer · drills · stills) | Video |
|---|---|---|
| S-A tube on a tube | 7 cards | S1E11 strips · S1E12 intermediate · S1E15 cavity · S1E16 mesenteries · S1E13 (side folds) |
| S-B tube + somites | 6 cards | S1E09 neural plate · S1E10 crest · S1E11 somites |
| S-C folding | 3 cards | S1E13 folding · S1E17 septum transversum |
| S-D diaphragm | 1 card | S1E18 diaphragm |
| S-E growth strip | 2 cards | S1E08 weeks 3–8 · S4E01 time of birth |
| S-F, S-G, S-H | 4 cards | S4E02–S4E04 (Season 4) |
Video rule as R1a: the scene JSON stays the source of days, sizes and params; Blender builds its own higher-detail geometry from it later (look-dev lane, one row per episode — not costed here).

## 3. Cost
**Triangles** (estimates, Expected not Measured; existing scenes 0.9–3k; phone Measured > 300k at 60 fps, Adreno 740; H8 cap 150k kept for weaker phones):
| Scene | ≈ triangles | Draw calls |
|---|---|---|
| S-A | 8–12k | ~20 |
| S-B | 25–35k (44 somite pairs) | ~35 |
| S-C | 40–55k | ~40 |
| S-D | 4–6k | ~12 |
| S-E | 8–12k (two forms at once) | ~10 |
| S-F | 15–25k | ~25 |
| S-G | 60–90k (instanced villi) — the only one to Measure early | ~30 |
| S-H | 4–6k | ~10 |
All under budget. Each row Measures fps on the phone (C4) before G-Art.

**Build order (exam-high first, engine dependency kept):**
1. **V5a** S-A + the `loft` part + spec fixes (§4) — 7 cards, 2 exam-high · 2 chats
2. **V5b** Ch 8: S-F, S-H, S-G + `sac`, `villi`, viewer segment mode — 4 cards, 3 exam-high · 3 chats
3. **V5c** S-B + `neural`, `somites` — 6 cards, 1 exam-high · 2 chats
4. **V5d** S-C (curved loft) — 3 cards, 1 exam-high; first `folded` + `rotate` drills · 2 chats
5. **V5e** S-E + S-D + `form` — 3 cards, 1 exam-high · 2 chats
Total ≈ **11 chats**. Book order instead (V5a → V5c → V5d → V5e → V5b) is Q7.

## 4. Spec first (C2) — goes into V5a
- **Fetal ages:** `stage` may be `null` after CS23; the stamp then reads `Week 12 · CRL ≈ 6 cm`; optional `clock: "LMP"` second line (E08.01.03, D-030).
- **Units:** `mm_per_unit` per scene already exists — scene-check must allow 0.001 (S-H) and huge `fit_mm` ranges (S-E).
- **`loft` part:** profiles per layer per key (closed 2D outlines, same vertex count across keys), path straight or curved (`fold_head`, `fold_tail` params), eased like every param; anchors = profile ids.
- **Ch 8 colours:** extraembryonic and maternal tissue are all `ctx` today (B3). Proposal: a `placenta` organ in `segments.json` (fetal · maternal · maternal blood) and the viewer reads `mode: "segment"` (D-046 already defines it for video) — Q3.
- **`tracer.in`** may name this scene's loft spaces (S-G blood path, S-A lateral cell).
- Keep ≤ 8 toggle layers per scene (D-113 sheet rows on a phone).

## 5. Owner questions (recommendation first)
**Answered: all recommended** (owner, 18 Dec 2026, 00:00 IST, in `Bio · Check · T8b + T17`): Q1 yes · Q2 split · Q3 layer mode Ch 6–7, segment mode Ch 8 · Q4 yes · Q5 yes · Q6 after GATE · Q7 exam-high first · Q8 yes. Rows + new D-id go in via `Bio · Fix · V5 rows`.

1. **Ids + grouping** — 8 scenes, ids as above (permanent once shipped, A2). **Rec: yes.**
2. **S-G + S-H merged or split?** **Rec: split** — one stage can't hold cm and µm with an exact scale bar (B2).
3. **Same-colour pieces:** the three mesoderm strips (Ch 6–7) and fetal vs maternal (Ch 8). **Rec:** Ch 6–7 stay layer mode (meso + labels + accent ring on the subject strip); Ch 8 uses segment mode in the viewer (new `placenta` organ, colour re-check like D-086).
4. **Fetal stamp:** `stage: null` + week + CRL, LMP as a second line where the card needs it. **Rec: yes.**
5. **S-B back stays flat** to day 30 with "body curling not shown", folding left to S-C. **Rec: yes** (G-Sci confirms in V5c).
6. **Queue:** after the use GATE (needs GATE; V5a starts ~25 Dec, nothing slips) or now (V5a ~19 Dec, but R1b moves ~19 → ~21 Dec on your chat time). **Rec: after GATE.**
7. **Order:** exam-high first (Ch 8 second) or book order (Ch 6–7 first, matches the S1 video order). **Rec: exam-high first** — the app is the priority (D-047); Ch 8 video is Season 4.
8. **Video source:** scene JSON = source of days/params for later Blender shots, as R1a did with sc-E00.01.04. **Rec: yes.**

## 6. Proposed steps.json rows (tentative, `prompt: null`, D-099 a)
| id | title | lane | needs | est | lands |
|---|---|---|---|---|---|
| V5a | V5a scenes — trunk cross-section + loft | lock · Code | C2, V4, DSC, GATE | 2 | after K4 |
| V5b | V5b scenes — sac, placenta, membrane | lock · Code | V5a | 3 | after V5a |
| V5c | V5c scenes — neural tube + somites | lock · Code | V5a | 2 | after V5b |
| V5d | V5d scene — body folding | lock · Code | V5c | 2 | after V5c |
| V5e | V5e scenes — growth strip + diaphragm | lock · Code | V5a | 2 | last |
Gates each: G-Sci, G-Learn, G-Eng, G-Art, G-A11y; owner check per row (new T-ids). Decisions: D-036, D-054, D-058, D-075, D-113 (+ a new D for §4). C2 to-do "rotate + folded first use" → V5c/V5d.

**check.py --next, simulated** on a local copy (not committed): with `needs GATE` the rows pass (131 steps, 0 errors) and sit after K3/K4 — FA, L3, H2b, R1b, GATE unchanged. Without GATE, V5a jumps to ~19 Dec (lock lane idle while L3 waits for R1b) and R1b slips ~19 → ~21 Dec.
