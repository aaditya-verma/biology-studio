# R11 Larsen 4e — cross-check results (XR11a)

*(Purpose: the XR11a line-by-line check of the Ch 0–8 cards against Larsen 4e — input for XR11B1 + XR11B2 and the Professor's three-book table (§3). **Both steps are done (24 Dec 2026)**: what was really cited is in dossiers ch05–ch08, notes X-R11. Updated: 24 Dec 2026 · Bio · Fix · R11 incorporate (E06–E08) (§3 row 3, §4 outcome; D-152). Before: 24 Dec 2026 · Bio · Fix · R11 incorporate (E00–E05) — copied in from the owner's Downloads; row 9 added to §3; one short quoted phrase put in our own words. The locators in Appendix A are proposals: a cite is written only after G-Sci confirms it on the page.)*

*(Research results, 21 Dec 2026 · chat `Bio · Research · XR11 Larsen cross-check` (Cowork, no lock, no commits). Plan: `claude/drafts/r11-larsen-draft.md`. Feeds `Bio · Fix · R11 incorporate` (XR11b). Owner answers were blank in the prompt, so this run used the recommended ones: **R11.q1 = 4e**, **q2 = yes** (hook patterns only), **q3 = yes** (Professor reviews §3). Change any of them before XR11b if you want.)*

## 1. The source and the locator
- *Larsen's Human Embryology* 4e (Schoenwolf, Bleyl, Brauer, Francis-West; Churchill Livingstone/Elsevier 2009), ISBN 978-0-443-06811-9. The ISBN is confirmed on the copyright page. Copy is in Studio home `references\book\` and stays local. © Elsevier: facts only, in our own words. Nothing in this file is Larsen text.
- **Page offset is not constant.** The draft's rule "printed ≈ PDF − 7" is right only for ch1–ch4 (and the end of the Intro). The PDF drops one page at most chapter starts, so the gap shrinks across the book:

| PDF pages | Printed = PDF − | Chapters |
|---|---|---|
| 9–21 | 8 | Intro (printed p1–13) |
| 22–138 | 7 | ch1–ch4 |
| 139–171 | 6 | ch5 |
| 172–196 | 5 | ch6 |
| 197–299 | 4 | ch7–ch9 |
| 300–436 | 3 | ch10–ch13 |
| 437–479 | 2 | ch14 |
| 480–542 | 1 | ch15 |
| 543–687 | 0 | ch16–ch18 |

  Cite the **printed** page, which is the number on the page itself. Every locator below was mapped by printed page number and spot-checked against the page text (20 of 20 matched).
- **New locator form: `R11 Intro p<n>`.** There are 9 lines, all from the Intro timing table (p10–11) or the axes and sections pages (p8, p12). XR11b must check that card-check's locator regex takes `Intro`. If it doesn't, either widen the regex (one line, plus a selftest case) or drop those 9 locators.

## 2. Cross-check results
**Scope.** I checked 284 lines: ✔ 210, ✔✔ 65 and ⚑ 9. I left out 28 lines: 12 ⓘ app lines and 16 ✚ lines. ✚ lines are Tier 1 only, and Tier 2 can't touch them (B7).

**Rule (D-122).** "Agrees" means the page states the same core fact, including any number in the line, on **one page**. An agreeing line gets the locator, and its **mark stays as it is**. Lines needing two pages, or missing one detail, count as "partly". After XR10 (94 lifts proposed, 54 survived), I was deliberately strict.

| Result | ✔ | ✔✔ | ⚑ | Total | Action in XR11b |
|---|---|---|---|---|---|
| **Agrees** | 70 | 30 | 1 | **101** | Add ` · R11 ch<n> p<p>` to `cite`. Mark unchanged |
| Partly | 67 | 21 | 4 | 92 | No change. The locator is kept here for G-Sci |
| Not found | 64 | 9 | 4 | 77 | No change |
| **Larsen differs** | 9 | 5 | 0 | **14** | Dossier note, not ⚑ (B7). See §3 |

Larsen has the most to say on Ch 3–4 (gastrulation, neurulation, somites, folding) and Ch 11 (cavities, diaphragm). It is thin on fetal dating, the cord and placental figures (most "not found" lines are in E08). It also has no "somitomere" stage.

**Method.** I extracted the text of every page and built a sentence index tagged with chapter and printed page. I ran keyword retrieval over the mapped chapters (draft §3), then read each hit in context and judged it. **G-Sci must re-read every agree on its page before XR11b writes it.** Lines whose text is jumbled across columns are marked in Appendix C (for example E06.02.04 f9, ch4 p130).

## 3. Three-book table (Langman 14e · Moore 10e · Larsen 4e)
For the Professor (R11.q3). Larsen is the 3rd opinion. Nothing here changes a card. (Row 10 on the Professor's own sheet, from the S1E03 script, is the *Nucleus pulposus* note under this table.)

| # | Point (card) | Langman (book) | Moore 10e | Larsen 4e | Next |
|---|---|---|---|---|---|
| 1 | Streak lifespan (E05.01.02 f4, E05.05.01 f3) | Adds cells to end of week 4 | Mesoderm to early wk 4; gone by end wk 4 (ch4 p54) | 10–20 % of length by day 22, appears gone by day 26; tail bud takes over from ~day 20 (ch3 p97) | All three disagree on the detail → Tier 1 (R06 CS10–12) |
| 2 | Cloaca origin (E06.03.02 f7) | Part of allantois taken in | Dilated end of hindgut (ch5 p74) | Expansion of hindgut above cloacal membrane (ch14 p472) | 2 books vs Langman. Teaching note; consider ⚑ only if Tier 1 agrees (R05 cloaca rows, Ch 15 set) |
| 3 | Pleuroperitoneal closure (E07.05.01 f3) | No closing date; thin membranes by week 7 | Week 6 (ch8 p146); summary has canals in week 7 (p151) | Closed by the 7th week in text (ch11 p332); table says day 52 (Intro p11) | Card keeps "by week 7" (D-152 b). Human scans: all closed by CS20 (R05qh) |
| 4 | Midgut return (E08.05.01 f7) | ~Week 12 | Week 10 (ch11 p224) / "11th" (ch8 p144) | During week 10 (ch14 p456) / weeks 10–12 (ch14 p437) | Both 2nd books contradict themselves → Tier 1 (R05 Kyoto midgut rows) |
| 5 | Central tendon (E07.05.01 f4; steps.json Ch 7 to-do) | Pleuroperitoneal membranes | Septum transversum (ch5 p70) | Septum transversum (ch11 p333) | Book answer stays (D-043 c). The note can now say "Moore and Larsen give the septum transversum"; R05aa (mouse) backs Langman |
| 6 | Tonsil/thymus stroma (E06.03.03 f6) | Stroma | Parenchyma framework | Pouches → tonsil, thymus; no tissue split (ch16 p545) | No action |
| 7 | Cord length (E08.05.01 f11) | 50–60 cm | 30–90, avg 55 | Not given | No action |
| 8 | C-shape timing (E06.03.01 f3) | Days 31–35 | By day 26 | Folding from day 22–23; C-shape in week 4 (ch4 p101, p117) | No action |
| 17 | When the uterine cavity closes (E08.03.01 f7; sc-E08.03.01) | Closed by the end of month 3 (E08.03, Fig 8.10B) | Closes slowly as the capsularis fuses with the parietalis; closed in the week-22 drawing (ch7 p108); capsularis gone by 22–24 weeks (ch7 p111) | Capsularis pressed on the parietalis in month 3, breaks down in months 5–6 (ch6 p171); cavity gone by 20 weeks (ch6 p172, figure) | Scene drawn open at month 4 (owner, D-148 a) → Tier 1 date wanted; Professor: which would you teach? |

**New, Larsen-only differences (dossier notes):**
- **Sacrococcygeal teratoma origin** (E05.01.02 f5). Larsen places it with stray primordial germ cells (ch1 p17), not streak remnants. It does agree it is the most common newborn tumour, and gives 1 in 20,000–70,000 births and 4× more in girls (ch1 p18). This is a real origin debate, so it should get a Tier 1 check (R05g–i are rate papers only).
- **Nucleus pulposus** (E05.02.01 f7). Larsen: the notochord cells die in early childhood and nearby mesoderm replaces them (ch3 p85). Candidate ⚑ if Tier 1 agrees.
- **Neuropore closure days** (E06.01.03 f1–f2, both ✔✔). Larsen gives day 24 and day 26 (ch4 p108), against the book's ~25 and ~28. This is within the stage spread (D-030). Note only.
- **Diaphragm muscle and crura** (E07.05.01 f5, f6). In Larsen, myoblasts arise in the septum transversum (C3–C5 nerves) and move into the membranes. The rim comes from body-wall myotomes (T7–T12), and the crura from mesoderm at L1–L3 (ch11 p333). Langman has C3–C5 somites and the oesophageal mesentery. Note.
- **Nephrotome segmentation** (E06.02.05 f3). Larsen has segmental buds from cervical to sacral (ch15 p483), with no unsegmented cord. Note.
- **Chorionic cavity gone** (E08.05.01 f6). Larsen: by weeks 4–8 (ch6 p171; Intro p11 has day 56). Langman: end of month 3. Note → Tier 1 if it reaches a scene.
- **Sperm survival** (E08.01.03 f4, ✔✔ from R05aq). Larsen gives 1–3 days in the ampulla (ch1 p28). The Tier 1 row stands. Note only.
- **Streak start** (E00.01.02 f3, ✔✔). Larsen's table has CS6 at day 13, but its text says ~day 15 (ch3 p71). Larsen is inconsistent. Note only.
- **Somite count** (E06.02.02 f8 ⚑). Larsen repeats the book's 42–44, then says the final count is ~37 pairs (ch3 p87). That figure sits near R05m's 38–39. It adds context to D-039 (a) and changes nothing.
- **Definitive blood stem cells** (E06.03.03 f10, ✔✔). Larsen has HSCs in the AGM aorta at day 27 (ch13 p390). Its summary also gives the liver as the place where they are set (ch13 p385). R05o stands.

## 4. Tier 1 leads (from Larsen's Suggested Readings)
These are aimed at the molecular Tier D lines that neither Moore nor Larsen confirms on one page. I grepped the registry by author and PMID, and none of these were held. PMIDs come from PubMed citation matches.

**Limit (B7, R05aa precedent):** most of these leads are chick, mouse or frog work, or reviews of it. They **cannot lift a human ✔ to ✔✔**. At most they give a labelled ✚ line ("Mouse study: …") in More or Tier D, or stay as reading. Only three are human data (marked H).

| Proposed row | Paper (PMID) | Species | Line(s) | What it could do |
|---|---|---|---|---|
| R05xx-1 | Ciruna & Rossant 2001, *Dev Cell* 1:37 (11703922) | Mouse | E05.01.03 f7 (FGF8, E-cadherin, T) | ✚ mouse: FGF signalling through Snail lowers E-cadherin at the streak |
| R05xx-2 | Wilson & Edlund 2001, *Nat Neurosci* 4:1161 (11687825) | Review (frog/chick) | E06.01.01 f2–f4 | Reading. Possible ✚ on FGF/WNT in neural induction |
| R05xx-3 | Wallingford, Fraser, Harland 2002, *Dev Cell* 2:695 (12062082) | Review | E06.01.02 f2 | ✚ PCP and convergent extension |
| R05xx-4 | Ueno & Greene 2003, *Birth Defects Res C* 69:318 (14745972) | Review, mouse + human genes | E06.01.02 f2, f7 | Backs the PCP–NTD link (f7 already ✔✔ via R05w) |
| R05xx-5 | Garcia-Castro, Marcelle, Bronner-Fraser 2002, *Science* 297:848 (12161657) | Chick | E06.01.04 f5 | ✚ chick: ectodermal Wnt induces crest |
| R05xx-6 | Knecht & Bronner-Fraser 2002, *Nat Rev Genet* 3:453 (12042772) | Review | E06.01.04 f5, f10 | ✚ BMP-level model of crest (animal) |
| R05xx-7 | Dockter 2000, *Curr Top Dev Biol* 48:77 (10635458) | Review | E06.02.04 f9 | ✚ Shh/noggin → Pax1 sclerotome |
| R05xx-8 | Borycki & Emerson 2000, *Curr Top Dev Biol* 48:165 (10635460) | Review | E06.02.04 f10 | ✚ Wnt/Shh/BMP control of Myf5/MyoD |
| R05xx-9 | Stemple 2005, *Development* 132:2503 (15890825) | Review | E05.02.01 f5, f7 | Notochord signalling; may speak to the fate of nucleus pulposus cells (§3) |
| R05xx-10 **H** | Holder et al. 2007, *Am J Hum Genet* 80:825 (17436238) | Human | E07.05.01 f9 | ✚ human CDH genetics (f9 is ✔ since XR11B2) |
| R05xx-11 **H** | Ackerman et al. 2005, *PLoS Genet* (16103912) | Human + mouse | E07.05.01 f9 | ✚ FOG2 in human diaphragm defects |
| R05xx-12 **H** | Honein et al. 2001, *JAMA* 285:2981 (11410096) | Human | E06.01.03 f6 | Second source for folate fortification (R05v covers it); low value |

Leads I did not take: about 30 left–right asymmetry and segmentation-clock reviews (no Ch 0–8 line needs them), and O'Rahilly & Müller 2002, which is already **R05l**. **Before XR11b writes any row, read each abstract** and keep only the ones that support a line's exact claim. I'd expect 4–6 rows to survive. They need real ids from the next free R05 slot (after R05qg).

**Outcome for Ch 6–8 (24 Dec 2026, XR11B2, D-152 f):** five rows kept as reading, no card cites them: R05xx-4 = R05qo, R05xx-5 = R05qp, R05xx-7 = R05qq, R05xx-11 = R05qr, R05xx-12 = R05qs. Left out because the abstract does not back the line: R05xx-2, -3, -6 and -10; R05xx-8 has no abstract in PubMed. Rows 1 and 9 are for Ch 5 lines and were not checked here.

## 5. Story-hook bank (patterns only, our own words)
Larsen opens each chapter with a short case ("Clinical Taster"). Moore uses clinical correlates with numbers (rates, sex ratios). For each Ch 0–8 topic, here is the **kind** of hook. Every case we use is invented. Larsen names one real child (ch3); we never do that.

| Topic | Hook kind (ours to write) |
|---|---|
| E00 Intro / dating | A worried parent asks if something that happened "in the early weeks" could have harmed the baby → timing and the sensitive period |
| E02–E03 Gametes, week 1 | A couple trying for years → what has to go right in the first days |
| E04 Week 2 | An infant's odd finding traced back to implantation-week events |
| E05 Gastrulation | A rare caudal malformation (invented child) → why the streak matters; or "the most common newborn tumour" opener with a rate |
| E06 Neurulation | A young dad-to-be learns about folic acid → closure finishes before many know they're pregnant |
| E06 Somites, crest | "Why does one nerve root supply a stripe of skin?" → segments; a pigment or nerve disorder → crest |
| E07 Body cavities | A scan shows a baby's bowel in the chest → how the diaphragm closes and why the left side fails more |
| E08 Placenta, cord | Routine 20-week scan conversation; "what does the cord carry?"; Rh in a second pregnancy |

Feeds the studio-playbook storyline step. Nothing here is copied wording.

## 6. Dossier "left for later" closures (for XR11b)
- ch05–ch08: R11 part of "Tier 2 second opinions" → done, with the §3 notes.
- ch07: central-tendon item → closed (three-book note, D-043 c).
- steps.json to-do "Ch 5–6 … Tier 2 (R10/R11)" → R11 done.
- Queue for the next X Tier 1 pass: §3 items 1, 3, 4, plus SCT origin, nucleus pulposus and chorionic cavity timing.

## 7. XR11b build prompt
**Chat:** `Bio · Fix · R11 incorporate` (Claude Code, fresh clean clone, **lock lane, no GPU**).
**Dependencies:** the lock is held by `Bio · Fix · Watch entry` (21 Dec, 21:53 IST), with **V5b** next in line. Start only when STATUS shows the lock free and you place XR11b in the queue. First copy this file into `studio-docs/claude/drafts/r11-larsen-results.md` (it lives only in the Project for now). Answer q1–q3 again if the defaults in the header are wrong.

> Read `claude/STATUS.md`, `claude/RULES.md` (B6–B8, §G, I8, I12), `research/source-registry.md` (Tier 2 + R10 row), DECISIONS D-122 + D-043, `claude/drafts/r11-larsen-results.md`. Take the lock, `git pull`, open the XR11b run in steps.json and push. Then: (1) Registry row **R11**: Larsen 4e, ISBN 978-0-443-06811-9, © Elsevier facts only, local-only copy, locator `R11 ch<n> p<printed>` + `R11 Intro p<n>`, and the offset table from results §1 (current edition 6e noted). (2) Check that card-check and the second checker accept `R11 Intro p<n>`. If they don't, widen the regex and add a selftest case. (3) For every line in Appendix A: a **fresh G-Sci agent** re-reads the page in `references\book\larsen-human-embryology.pdf` (printed page via the offset table). If it is confirmed, append ` · R11 ch<n> p<p>` to `cite` and leave the **mark unchanged** (D-122 b). Otherwise drop it and log why. Any card edit reopens review (C2: card log line, G-Sci + G-Learn). Body text doesn't change. (4) Dossiers ch00–ch08: add an "X-R11 (date)" note with the confirmed count, the §3 three-book table rows and the Larsen-only differences. Close the "left for later" items in results §6. (5) Tier 1 leads (§4): read each abstract and add only the rows that back a line's exact claim, at the next free R05 ids. Species go in the text (B7). No book claim becomes ✚. No ✔ → ✔✔ from animal data. (6) DECISIONS: one entry (placeholder id, A2): R11 pinned to 4e, N locators, 14 differences as notes, central-tendon note now cites Moore + Larsen under D-043 (c), the Intro locator form, and the forward rule (Ch 9–21 cards cite R10 + R11 from the start using both chapter maps, `claude/INSTRUCTIONS.md` card-authoring rules). (7) `.gitignore` still covers `references/` and `*.pdf`; no Larsen text in any file.
> Never edit tools/look-dev/, content/E/episodes/*/render.json or tools/render-queue/ — R1b's renders depend on them (look ids). No GPU while R1b's queue renders — browser/layout checks with GPU off (--disable-gpu), no Blender unless the queue is idle. Before every push, run the full local checks CI runs (cards, scenes, tracker, stills; full layout-check when app screens change) — no --only. Any DECISIONS.md edit → run card-check --write-sources to rebuild content/E/sources.json before committing.
> Then: `check.py --write-sources`, card-check, `--selftest`, `--parity`, tracker. G-Sci verdict on every locator in the review log. End duties: steps.json (XR11 status, pendencies: Tier 1 queue items, owner input R11.q3 if not yet done), STATUS (now, next, lock released), build log, review log, DECISIONS, every owner doc touched, gates passed, next prompt + chat name, usage check.

## 8. Usage check (suggest only)
- This chat used a lot of context: the full-book extraction plus about 60 retrieval passes. **Start a new chat for XR11b**; don't continue here.
- XR11b is mostly mechanical (about 100 cite appends plus re-reads). A fresh G-Sci agent re-reading ~100 pages is the main cost. Running it in two batches (E00–E05, then E06–E08) keeps each pass small.
- The Professor's §3 review (~15 min) can happen in parallel with the lock queue. It does not block XR11b, because §3 changes no cards.

## Appendix A — 101 agrees (add locator, mark unchanged)
**E00–E05 done in XR11B1 (24 Dec 2026):** of its 35 rows G-Sci confirmed 18, moved 6 to another page and dropped 11. The final list is the X-R11 note in `research/dossiers/ch05-gastrulation.md` §9; the E00 and E05 rows below are the proposals, kept as history.
`✔✔` after a line id means the line already has that mark. E06.02.02 f8 is a ⚑ line: Larsen states the book's figure.

| Card | Lines |
|---|---|
| E00.01.01 | f2✔✔ → R11 ch3 p69 · f3 → R11 ch3 p71 · f4✔✔ → R11 ch2 p57 · f5 → R11 ch3 p71 |
| E00.01.03 | f2✔✔ → R11 Intro p10 · f3✔✔ → R11 Intro p10 |
| E00.01.04 | f1✔✔ → R11 ch3 p69 · f2 → R11 ch3 p71 · f3 → R11 ch3 p78 |
| E00.01.05 | f1 → R11 Intro p12 · f2✔✔ → R11 ch2 p57 · f4 → R11 ch3 p78 · f5 → R11 Intro p8 |
| E05.01.01 | f1✔✔ → R11 ch3 p69 · f3 → R11 ch3 p78 · f4 → R11 ch3 p78 · f5 → R11 ch3 p78 · f6 → R11 ch3 p78 |
| E05.01.02 | f1✔✔ → R11 ch3 p71 · f2✔✔ → R11 ch3 p71 · f3 → R11 ch3 p71 · f6 → R11 ch1 p18 |
| E05.01.03 | f1 → R11 ch3 p78 · f2 → R11 ch3 p78 · f3 → R11 ch3 p78 · f5 → R11 ch3 p78 |
| E05.01.04 | f1 → R11 ch2 p51 · f2 → R11 ch3 p78 · f3 → R11 ch3 p78 |
| E05.02.01 | f1✔✔ → R11 ch3 p69 · f2✔✔ → R11 ch3 p85 · f3✔✔ → R11 ch3 p85 |
| E05.04.01 | f1 → R11 ch3 p83 |
| E05.05.01 | f5 → R11 ch3 p80 · f6 → R11 ch4 p107 |
| E06.00.01 | f7✔✔ → R11 ch6 p169 |
| E06.01.01 | f7 → R11 ch3 p94 · f2 → R11 ch3 p95 |
| E06.01.02 | f1✔✔ → R11 ch4 p107 · f4✔✔ → R11 ch4 p107 · f5✔✔ → R11 ch4 p108 · f9 → R11 ch3 p87 |
| E06.01.03 | f6✔✔ → R11 ch4 p117 |
| E06.01.04 | f1 → R11 ch4 p107 · f2 → R11 ch4 p119 |
| E06.02.01 | f4 → R11 ch3 p87 · f6 → R11 ch3 p89 · f8 → R11 ch14 p462 |
| E06.02.02 | f3✔✔ → R11 ch3 p87 · f4 → R11 ch3 p87 · f8 → R11 ch3 p87 · f10 → R11 ch3 p87 |
| E06.02.04 | f2✔✔ → R11 ch4 p128 · f5 → R11 ch8 p217 · f6 → R11 ch4 p101 |
| E06.02.05 | f1 → R11 ch3 p69 |
| E06.02.06 | f1 → R11 ch3 p89 · f4 → R11 ch11 p329 · f7 → R11 ch14 p462 · f8 → R11 ch4 p101 |
| E06.03.01 | f2 → R11 ch4 p117 · f5 → R11 ch4 p105 · f6 → R11 ch6 p171 · f7 → R11 ch4 p104 |
| E06.03.02 | f1 → R11 ch4 p101 · f2 → R11 ch4 p101 · f3 → R11 ch4 p101 · f4 → R11 ch4 p101 · f5✔✔ → R11 ch4 p106 · f6 → R11 ch4 p106 |
| E06.03.03 | f1 → R11 ch4 p105 · f2 → R11 ch11 p323 · f4 → R11 ch16 p545 · f8 → R11 ch13 p385 · f9 → R11 ch1 p17 |
| E07.01.01 | f3 → R11 ch4 p103 · f4✔✔ → R11 ch4 p105 |
| E07.02.01 | f2✔✔ → R11 ch3 p89 · f3 → R11 ch11 p329 · f4✔✔ → R11 ch11 p329 |
| E07.03.01 | f1✔✔ → R11 ch4 p106 · f2✔✔ → R11 ch4 p106 · f4✔✔ → R11 ch14 p440 · f5 → R11 ch14 p441 · f7 → R11 ch14 p441 · f8 → R11 ch14 p441 |
| E07.05.01 | f1✔✔ → R11 ch11 p319 · f2 → R11 ch11 p332 · f7 → R11 ch11 p329 · f11✔✔ → R11 ch11 p334 |
| E08.01.03 | f1✔✔ → R11 ch6 p167 |
| E08.03.01 | f6 → R11 ch6 p167 · f9 → R11 ch6 p167 |
| E08.04.01 | f3 → R11 ch6 p167 · f4 → R11 ch6 p171 · f5 → R11 ch6 p167 · f6 → R11 ch6 p171 · f7 → R11 ch6 p171 |
| E08.04.02 | f3 → R11 ch6 p167 · f13✔✔ → R11 ch6 p173 |
| E08.05.01 | f5 → R11 ch6 p173 |

## Appendix B — no change (`·` = partly; others not found)

| Card | Lines |
|---|---|
| E00.01.01 | f1· |
| E00.01.02 | f1· f2 f4· f5 f6· |
| E00.01.03 | f1· f4· f5· |
| E00.01.04 | f4· f5 |
| E00.01.05 | f3· |
| E05.01.01 | f2· f7· f8· |
| E05.01.02 | f7· |
| E05.01.03 | f4· f6 f7 |
| E05.01.04 | f4· |
| E05.02.01 | f4· f5· f6 |
| E05.04.01 | f2· f6 f3 f4· f7 |
| E05.05.01 | f1 f2 f3· f4· |
| E06.00.01 | f1· f2· f3 f4· f5 f6 |
| E06.01.01 | f1· f3· f4· f5 f6· |
| E06.01.02 | f2· f3· f7 |
| E06.01.03 | f3· f5· f7· |
| E06.01.04 | f3· f8· f4 f9· f5· f10 f6 f7· |
| E06.02.01 | f1· f2· f3· f5· f7 |
| E06.02.02 | f1 f2· f5· f6 f7· f9· f11· |
| E06.02.04 | f1 f3· f4 f7· f8 f9· f10· |
| E06.02.05 | f2· f4· f5· f6· |
| E06.02.06 | f2 f3 f5· f6 |
| E06.03.01 | f1· f3· f4· f8 |
| E06.03.02 | f8 |
| E06.03.03 | f3· f5 f6· f7 f10· |
| E07.01.01 | f1· f2· f5· f6 |
| E07.02.01 | f1· |
| E07.02.02 | f1· f2 f3· f4 f5· |
| E07.03.01 | f3 f6 |
| E07.05.01 | f3· f8· f9· f10· |
| E08.01.03 | f2 f3 f5 f6 f7 f8 f9 f10 f11 f12 f13 |
| E08.03.01 | f1 f2· f3· f4 f5· f7· f8· f10 f11 |
| E08.04.01 | f1 f2· f8 f9· f10· f11 f12· f13 f14 f15· f16 f17 f18 |
| E08.04.02 | f1 f2· f4· f5 f6 f7· f8· f9 f10· f11 f12· f14 f15 |
| E08.05.01 | f1 f2· f3· f4 f8 f9 f10 f11 f12 f13 f14 f15 f16· |

## Appendix C — partly: page and what is missing (for G-Sci)

| Card · line | Locator (partly) | What is missing |
|---|---|---|
| E00.01.01 f1 | ch3 p73 | Larsen: streak formation "defines" the axes (ch3 p71); only mouse cranial patterning is placed before the streak (AVE) |
| E00.01.02 f1 | Intro p10 | table gives days + Carnegie stage, not "a stage spans days" |
| E00.01.02 f4 | Intro p11 | table footnote: timing differs slightly between embryos |
| E00.01.02 f6 | ch6 p167 | 266 d / 38 wk only; no 280 d LMP figure |
| E00.01.03 f1 | Intro p10 | 0.2 mm, but at day 13 |
| E00.01.03 f4 | Intro p11 | footnote: "greatest length", timing varies |
| E00.01.03 f5 | Intro p11 | 27–31 mm greatest length at day 56 (not CRL) |
| E00.01.04 f4 | ch3 p71 | dorsal-ventral ≈ ectoderm-endoderm; yolk sac side only in Intro p8 figure legend |
| E00.01.05 f3 | ch3 p79 | figure legend, day 16 not 17 |
| E05.01.01 f2 | ch3 p71 | text day 15; table day 13 (Larsen inconsistent) |
| E05.01.01 f7 | ch3 p78 | all from epiblast; not "every tissue" |
| E05.01.01 f8 | ch6 p177 | "first 8 weeks", not weeks 3–8 |
| E05.01.02 f7 | ch1 p18 | three germ layers yes; prenatal scans not stated |
| E05.01.03 f4 | ch3 p69 | spreads cranially/laterally; meeting extraembryonic mesoderm not stated |
| E05.01.04 f4 | ch3 p78 | as E05.01.01 f7 |
| E05.02.01 f4 | ch3 p85 | process complete ~day 20, plate→rod days 16–22; no head-first claim |
| E05.02.01 f5 | ch3 p85 | vertebral bodies form around it; signalling on ch4 p130 |
| E05.04.01 f2 | ch3 p69 | nervous system here; epidermis ch7 p193 (two pages) |
| E05.04.01 f4 | ch4 p105 | gut lining only |
| E05.05.01 f3 | ch3 p80 | plate formed in cranial 2/3 while streak still caudal; end-of-week-4 not stated |
| E05.05.01 f4 | Intro p10 | 0.2 mm at day 13; 1–1.5 mm at day 18 |
| E06.00.01 f1 | Intro p8 | — |
| E06.00.01 f2 | Intro p11 | 27–31 mm greatest length |
| E06.00.01 f4 | ch6 p177 | "first 8 weeks" |
| E06.01.01 f1 | ch3 p94 | Larsen: the node (organizer) induces the plate |
| E06.01.01 f3 | ch3 p95 | antagonists from the organizer; notochord/prechordal not named |
| E06.01.01 f4 | ch3 p95 | Fgf8/Igf from organizer; no WNT3a/hindbrain claim |
| E06.01.01 f6 | ch3 p69 | nervous system only on this page |
| E06.01.02 f2 | ch4 p107 | convergent extension here; PCP on ch4 p111 |
| E06.01.02 f3 | ch4 p107 | days not on this page |
| E06.01.03 f3 | ch4 p101 | — |
| E06.01.03 f5 | ch4 p113 | spina bifida forms; anencephaly-vs-level rule not on one page |
| E06.01.03 f7 | ch4 p117 | — |
| E06.01.04 f3 | ch4 p121 | figure only |
| E06.01.04 f8 | ch4 p121 | cranial half of somite; derivatives in figure |
| E06.01.04 f9 | ch4 p128 | neurocristopathies; no "one third" |
| E06.01.04 f5 | ch4 p119 | FoxD3, Slug, Bmp2/4 for delamination; no PAX3/SNAIL |
| E06.01.04 f7 | ch4 p127 | figure list of derivatives |
| E06.02.01 f1 | ch3 p89 | figure: days 17–18 |
| E06.02.01 f2 | ch3 p89 | — |
| E06.02.01 f3 | ch3 p78 | — |
| E06.02.01 f5 | ch3 p69 | "urogenital system"; excretory units/gonads not named |
| E06.02.02 f2 | ch3 p87 | — |
| E06.02.02 f5 | Intro p10 | — |
| E06.02.02 f7 | ch4 p107 | 4 occipital only |
| E06.02.02 f9 | ch3 p87 | caudalmost several lost, ~37 pairs remain |
| E06.02.02 f11 | ch3 p87 | final ~37 pairs is close to the 38–39 of R05m |
| E06.02.04 f3 | ch4 p128 | vertebrae; ribs not on page |
| E06.02.04 f7 | ch4 p101 | limbs + ventrolateral wall; named muscles not |
| E06.02.04 f9 | ch4 p130 | Shh/Noggin → Pax1 sclerotome (text garbled across columns; G-Sci must re-read) |
| E06.02.04 f10 | ch4 p130 | Wnts → dermomyotome, Pax3, Bmp4 gradient; MYF5/MYOD/NT-3 not |
| E06.02.05 f2 | ch15 p483 | segmental buds |
| E06.02.05 f4 | ch3 p92 | kidneys only |
| E06.02.05 f5 | ch3 p78 | — |
| E06.02.05 f6 | ch15 p497 | trigone overgrown by bladder endoderm |
| E06.02.06 f5 | ch4 p106 | — |
| E06.03.01 f1 | ch4 p105 | tube + somites overgrow the yolk sac rim |
| E06.03.01 f3 | ch4 p101 | folding starts day 22 (cranial/lateral), day 23 (caudal) |
| E06.03.01 f4 | ch4 p103 | — |
| E06.03.03 f3 | ch15 p497 | — |
| E06.03.03 f6 | ch16 p545 | pouch → tonsil, thymus; stroma/parenchyma not stated |
| E06.03.03 f10 | ch13 p390 | HSCs in AGM aorta at day 27; but ch13 p385 places the setting of definitive HSCs in the liver |
| E07.01.01 f1 | ch4 p101 | — |
| E07.01.01 f2 | ch4 p103 | — |
| E07.01.01 f5 | ch6 p173 | duct narrows; disappearance timing not stated |
| E07.02.01 f1 | ch3 p69 | — |
| E07.02.02 f1 | ch4 p106 | amnion continuity not stated |
| E07.02.02 f3 | ch4 p106 | — |
| E07.02.02 f5 | ch14 p439 | — |
| E07.05.01 f3 | ch11 p333 | weeks 5–7, fuse with septum transversum; Intro p11 table: canals close day 52 |
| E07.05.01 f8 | ch11 p329 | phrenic nerves lengthen as septum moves caudally |
| E07.05.01 f9 | ch11 p334 | — |
| E07.05.01 f10 | ch11 p334 | left 4–8× more often (≈ 80–89 %) |
| E08.03.01 f2 | ch6 p171 | — |
| E08.03.01 f3 | ch6 p171 | villi lost in month 2 |
| E08.03.01 f5 | ch6 p167 | decidual plate not named |
| E08.03.01 f7 | ch6 p172 | figure: uterine cavity obliterated by 20 weeks |
| E08.03.01 f8 | ch6 p167 | — |
| E08.04.01 f2 | ch6 p167 | — |
| E08.04.01 f9 | ch6 p173 | about 100 spiral arteries |
| E08.04.01 f10 | ch6 p173 | 150 mL, 3–4×/min; surface area not given |
| E08.04.01 f12 | ch6 p167 | 15–25 cotyledons; size not given |
| E08.04.01 f15 | ch6 p178 | ~5 %; BP + protein not defined there |
| E08.04.02 f2 | ch6 p173 | — |
| E08.04.02 f4 | ch6 p171 | cytotrophoblast becomes patchy |
| E08.04.02 f7 | ch6 p173 | — |
| E08.04.02 f8 | ch6 p173 | antibodies cross; no week 14, no IgG-only |
| E08.04.02 f10 | ch6 p176 | TORCH incl. CMV |
| E08.04.02 f12 | ch6 p177 | cocaine addiction; heroin not |
| E08.05.01 f2 | ch6 p173 | — |
| E08.05.01 f3 | ch6 p173 | — |
| E08.05.01 f16 | ch13 p387 | vein brings oxygenated blood; arteries on ch13 p385 |
