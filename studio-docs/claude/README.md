# Biology Studio — Start here

*(Purpose: what this project is, the doc map and id formats. Updated: 2 Jan 2027 · Bio · Build · LEC1a specs + saved views (doc map: docs/lecture-spec.md; lecture ids). Before: 29 Dec 2026 · Bio · Build · Class packs (doc map: docs/pack-spec.md). Before: 26 Dec 2026 · Bio · Build · GPU night queue (doc map: tools/gpu-night). Before: 21 Dec 2026 · Bio · Fix · pre-commit hook (doc map: tools/hooks). Before: 20 Dec 2026 · Bio · Fix · ticker app timeline (doc map: build/app-timeline.json). Before: 17 Dec 2026 · Bio · Build · RQ render queue (doc map: tools/render-queue). Before: 27 Nov 2026 · Bio · Build · W6 desk (doc map: build/desk-chat.md). Before: 26 Nov 2026 · Bio · Fix · video craft (doc map: docs/episode-spec.md). Before: 25 Nov 2026 · Bio · Episode · S1E01 animatic (doc map: tools/s1e01-animatic). Before: 24 Nov 2026 · Bio · Episode · S1E01 commit (doc map: `episodes/<id>/`, `content/E/episodes/<id>/`, `tools/episode/`). Before: 24 Nov 2026 · Bio · Build · W5 dispatcher (doc map: `tools/dispatch/README.md`). Before: 22 Nov 2026 · Bio · Build · SR1 sources menu (doc map: `research/source-index.md`, D-098). Before: 22 Nov 2026 · Bio · Design · U1 look canvas (doc map: `build/app-look-v2-draft.md`). Before: 22 Nov 2026 · Bio · Build · L2 lessons (doc map: `docs/lesson-spec.md`). Before: 21 Nov 2026 · Bio · Build · W2 scheduler (steps.json schedule data). Before: 21 Nov 2026 · Bio · Build · L1 learning core (ⓘ mark). Before: 20 Nov 2026 · Bio · Fix · Visual style 2 port — visual-style line extended; `content/E/segments.json` (D-046). Before: 20 Nov 2026 · Bio · Build · Visual style commit — build/visual-style.md in the doc map (D-041). Before: 19 Nov 2026 · Bio · Build · W1 progress map — steps.json in the doc map, W + progress-map ids, `tracker` debug area. Before: S1 studio — docs/card-spec.md in the doc map. Before: 19 Nov 2026 · Bio · Build · V1 viewer — docs/scene-spec.md in the doc map. Before: 18 Nov 2026 · Bio · Build · A0 shell — design-plan added to the doc map.); `layout` debug area (D-033). Renamed from "Embryo Studio", D-015.)*

An engine that takes a book or a biology topic, indexes it, maps its concepts, checks them against trusted outside sources, turns them into concept cards and story-led 3D explainer videos (voice-over + subtitles), and helps the learner remember them. **First book: Langman's Medical Embryology, 14th edition** (429 pp, 21 chapters in 3 parts). Other books and topics follow the same pipeline (D-015). We work like a small science-animation studio: a lead biology researcher who is also designer, teacher and storyteller, with a team of engineers (`build/studio-playbook.md`, D-020). Lean on usage, docs always current, debug flags and edit hooks everywhere (RULES §I, D-022).

| | |
|---|---|
| **Owner** | Aaditya (personal project, executive producer; final say, logs decisions, passes G-Owner). Way of working copied from the Drums project (DrumPath). |
| **Collaborator** | The Professor — same project, own Windows + NVIDIA laptop; collaborator chats propose, the owner decides (D-025). Setup: `build/setup-guide.md`. |
| **Audience** | Mainly medical students; every episode also works for non-medical viewers. Level, depth, type, format, length, language (English default) and host (cell/embryo character default) set per request (audience profile, D-016, D-032). |
| **Quality bar** | The owner's reference reels QR01/QR02 — cinematic look, character + humour, local language, short-form pacing; science shots stay exact (D-032, `research/quality-references.md`). |
| **Devices** | Every screen and output designed for phone, tablet and desktop, portrait + landscape (D-033, RULES C13, `build/design-plan.md` §2). |
| **Machines** | Laptop 1 = owner's NVIDIA gaming laptop (Studio home `D:\Projects\biology_studio`); Laptop 2 = the Professor's (Windows + NVIDIA, any Studio home). Local-first rendering, voice and AI (D-014). Phone/tablet to watch and study. |
| **Books** | Langman 14e PDF — per person: each uses their own licensed copy in a private Drive `book/` folder (owner's uploaded 17 Nov 2026), never shared, never in the repo, app or videos (D-005, D-025). Only derived data is shared. The owner's PDF has no Index pages (D-026). |
| **Sources** | Book is the spine; human-embryo atlases, peer-reviewed papers and the NMC curriculum confirm, correct and add depth (D-011). |
| **Cost** | Free first; paid only suggested, owner approves (D-013). |
| **App** | Not built yet. One app, two homes — GitHub Pages viewer (PWA, three.js) + claude.ai Studio (D-003, D-006); media on Drive (D-008). Repo `biology-studio`. |
| **Status** | Live progress map: https://aaditya-verma.github.io/biology-studio/#progress (data `build/steps.json`); now · next · lock in `claude/STATUS.md`. |

---

## Doc map
*(Every doc is listed here. Adding or renaming one updates this map in the same chat — RULES I2.)*

### Read first (routers — keep short)
- `claude/README.md` — this page.
- `claude/INSTRUCTIONS.md` — how every chat works: crew roles, owner per fact, chat types, when to start a new chat, end-of-chat duties. §6 = custom-instructions paste.
- `claude/RULES.md` — non-negotiables (§H craft and review gates; §I usage, upkeep, debug flags, edit hooks).
- `claude/STATUS.md` — now · next · **pendencies** · owner reminders (current only).

### Reference
- `claude/DECISIONS.md` — dated decision log. Check before reopening a question.
- `claude/GLOSSARY.md` — terms by thread, "Don't confuse" pairs, production, app and project terms, Carnegie table.

### Research (what we trust and how we teach)
- `research/source-registry.md` — trusted sources and tools by tier, licences, citation + confidence marks.
- `research/source-index.md` — derived (card-check `--write-sources`, SR1 / D-098): one linked anchor per registry source (DOI, PubMed, web) + where it is used; dossier and registry citations point here. `research/source-notes.json` — learner notes per source for the app (SR1).
- `research/teaching-methods.md` — learning-science evidence → design rules; episode checklist.
- `research/quality-references.md` — the owner's reference reels (QR01, QR02): measured, what makes them work, what we adopt (D-032). Files in Drive › research/quality-refs/ (reference only).
- `research/dossiers/` — one per chapter, written in X1 before its cards. First: `ch05-gastrulation.md`.

### Curriculum (what to learn)
- `curriculum/concept-map.md` — every chapter → section → concept (313), with crosstabs; built by `tools/map/` with `content/E/map.json`. Explorer: https://claude.ai/artifact/Bg2DUqLgdqC3NgroWMEvin.
- `curriculum/roadmap.md` — waves → seasons → episodes covering every core and exam-high concept (built by `tools/map/roadmap.py`).
- `curriculum/book-index-part1.md` — I1 section index, Part 0 orientation + Chapters 1–9; Ch 5 draft cards.
- `curriculum/book-index-part2.md` — I1 section index, Chapters 10–21, with dependencies on Part 1.
- `curriculum/episodes-catalog.md` — episodes, card tags, audience profiles, unlock counts, gaps.
- `episodes/<id>/` — one folder per episode: brief, script, table read, storyboard + shot list, `patches/` (patch notes not yet applied). First: `episodes/S1E01/`.
- `tools/s1e01-animatic/` (repo root) — the S1E01 animatic: scratch voice, player, recorder, layout check; versioned copy of Studio home's folder (D-104).
- `content/E/episodes/<id>/` (repo root `content/`) — the episode data: script, shots and checks JSON (the source of truth; D-102).
- `tools/episode/` (repo root `tools/`) — the episode builder + pipeline checks (`build.py` writes `script.md` and the JSON; `render_docs.py`, `s1e01_data.py`).

### Build (how it is made)
- `build/master-plan.md` — the master build plan (scope, steps, ready prompts). Rich version with flowcharts: https://claude.ai/artifact/92iZDWeXzzA9GcNcru2ZwK (not yet showing X1/K1, the playbook, the host, the device layouts or the new name).
- `build/studio-playbook.md` — crew roles, 7 review gates, craft standards (research, teaching, story, host + Short profile §5b, visual, sound, accessibility, engineering), production pipeline, Definition of Done, metrics.
- `build/visual-style.md` — how our videos look: Short + Lesson formats, segment colours, labels, media, licences (D-041, D-046). Segment colours data: `content/E/segments.json` (format: `docs/scene-spec.md` §10).
- `build/design-plan.md` — the app's design system: tokens (D-031/D-034), device classes + layout per screen (moved from master plan §8a), shell, addresses, screens, storage, testing mode, ✎ hooks, `tools/layout-check`.
- `build/pipeline-reference.md` — Expected vs **Measured** numbers (laptop, phone, tablet, desktop, renders, voice). Build only on Measured.
- `build/steps.json` — **progress map data**: every step's status, needs/unblocks, gates, owner check, D-ids, last log line, to-dos and owner inputs (D-040) and the **schedule data** — calendar, plan order (`queue`), estimates, resource rows, runs (D-063); dates are computed by `src/js/17-plan.js` = `tools/tracker/check.py plan()`, shown at `#progress=plan` and by `check.py --next`. Drawn at https://aaditya-verma.github.io/biology-studio/#progress; checked by `tools/tracker/check.py` (format: `tools/tracker/README.md`).
- `build/app-timeline.json` — **On the app — by day** (LTT, D-134): one hand-edited row per day of what the owner will see in the app and the steps that bring it (Desk-owned); states are worked out live by `tools/live/timeline.py` and shown on the live hub (`tools/live/README.md`).
- `build/progress-weights.json` — **How far along** (PCT, D-158): hours per step type for the completion %, each with its why; the % itself is worked out live by `tools/live/progress.py` (`tools/live/README.md`).
- `build/app-look-v2-draft.md` — app look v2 plan (fonts, tonal ladder, depth, per-class layouts, measured contrast; D-077) until U2 moves it into `build/design-plan.md`; canvas https://claude.ai/artifact/9ToGW4nXqsRve6KGp7znw9.
- `build/owner-test-checklist.md` — owner checks T1… (steps per check; open/pass state lives in steps.json)
- `build/setup-guide.md` — set up a second laptop + person: accounts, invites, own book, Claude Project, tools, daily working, troubleshooting (D-025).
- `build/ideas-backlog.md` — parked ideas, the only place for them (no pick before the use gate).
- `docs/scene-spec.md` (repo root `docs/`) — the 3D scene format (V1, RULES C2).
- `docs/card-spec.md` — the concept card format: one JSON per concept id in `content/E/cards/`, cites, marks, gates, card-check (S1, RULES C2).
- `docs/lesson-spec.md` — the lesson format: one lesson per chapter in `content/E/lessons/<ch>.json`, sittings, steps, time model, lesson-check `tools/lesson-check/` (L2, RULES C2, D-070).
- `docs/structure-spec.md` — the structure index (D-169): one permanent id per body part, what a person decides (`content/E/structures/aliases.json`), how names link, the generated `content/structure-index.json`, checks (`tools/index`).
- `docs/pack-spec.md` — the class pack link: what it holds, limits, what is left out, what is never stored (CPA, RULES C2, D-179).
- `docs/board-spec.md` — the chapter board format: one file per chapter in `content/E/boards/<ch>.json`, stops, diagram types, fact refs by card id, board-check `tools/board-check/` (CB1, RULES C2, D-159).
- `docs/lecture-spec.md` — the lecture format: one file per lecture in `content/E/lectures/<id>.json` (ids `E06.L1`, slides `s1`…, views `V1`…), saved views, class questions, lecture-check `tools/lecture-check/` (LEC1, RULES C2, D-194).
- `docs/episode-spec.md` — the episode format: `content/E/episodes/<id>/` script/shots/checks JSON, spec 2 adds learner-paced `ideas[]` + the `primer{}` (D-107, RULES C2). Later: `build/studio-brief.md`.
- `tools/dispatch/README.md` (repo root `tools/`) — the dispatcher tick: `desk.json` format, Desk answers file, the scheduled task's prompt (W5, D-101).
- `tools/render-queue/README.md` (repo root `tools/`) — the render queue on the laptop GPU: commands, job file, gate, pauses, resume, laptop smoke test (RQ, D-123).
- `tools/gpu-night/README.md` — the GPU runner: what it renders without a chat, health limits, the switch, results, set-up (GNQ, D-170).
- `build/desk-chat.md` — the weekly Desk chat (`Bio · Desk · <date>`, Cowork): standing prompt, stale fallback, answers into the Desk answers file, weekly handoff note; the app's Desk tab (`#progress=desk`) shows the same snapshot (W6, D-099).
- **Repo** `aaditya-verma/biology-studio` (private until A0, D-027): `studio-docs/` (these docs — the only copy) · `tools/indexer/` (I1 script + `books/<code>.json` + README) · `content/E/index/` (I1 JSON: tree, terms, xrefs, timeline, report) · `tools/m1-bakeoff/` · `sync.bat` (one-click git pull/commit/push) · `tools/hooks/` (pre-commit hook, setup guide §6a) · `THIRD_PARTY.md` (H10). Laptop clone: `<Studio home>\repo\biology-studio\`; the old `tools\` and `content\` folders in Studio home are retired after the clone (outputs in `out\` stay).

### Logs and templates
- `logs/build-log.md` — the **changelog**: what changed, newest first.
- `logs/review-log.md` — what the owner noticed while watching/using.
- `templates/templates.md` — handoff, card, episode, review, bug, decision, research dossier.

---

## Id formats (used everywhere — this doc owns them)
- **Book code:** one letter per book. `E` = Langman's Medical Embryology 14e. New books get the next free code here before indexing (then a `tools/indexer/books/<code>.json`).
- **Chapter:** `<book><ch>` — `E05` (chapters numbered 01–21 in book order).
- **Section:** `<book><ch>.<sec>` — `E05.02`, numbered by I1: `.00` = chapter opener (text before the first ■ heading); `.01…` = each ■ heading in book order; Summary and Problems to Solve are the last two. Boxes (Clinical Correlates, Molecular Regulation) and smaller subheads are not numbered — they belong to their section. Full list: `curriculum/book-index-part1.md` / `-part2.md`. The indexer warns if a re-run would change any section id.
- **Concept:** `<book><ch>.<sec>.<nn>` — `E05.02.01` (a concept in the map becomes a card with the same id). Part 0 orientation: `E00.01.01`. Rows live in `tools/map/concepts.txt`; add new concepts at the end of their section.
- **Term:** `<book>.t.<slug>` — `E.t.primitive-streak` (glossary term, I1 `terms.json`).
- **Episode:** `S<season>E<nn>` — `S1E01`; cuts for other audience profiles add a suffix: `S1E01-gen`, `S1E01-short`; other languages add the language: `S1E01-short-hi`.
- **Scene:** `sc-<card id>` or `sc-<episode>-<shot>` — `sc-E05.02.01`, `sc-S1E01-03`.
- **Carnegie stage:** `CS01`–`CS23`.
- **Page locator:** printed page number (`p. 61`); I1 JSON also keeps the PDF page (Langman: printed = PDF − 19).
- **Source:** `R00`–`R39` (registry); tools `T01`…; teaching evidence `M01`…; quality references `QR01`…; citation `[E05.02 · R01 CS8]`.
- **Confidence marks:** ✔✔ book + Tier 1 agree · ✔ book only · ⚑ disagree (logged) · ✚ beyond the book · ≈ blocks final · ⓘ how the app works (guide cards only, `APP <screen>` cite, D-050).
- **Review gates:** G-Sci · G-Learn · G-Story · G-Art · G-Eng · G-A11y · G-Owner (playbook §2).
- **Decision:** `D-001`… · **Owner check:** `T1`, `T1b`… · **Build step:** `M0, R0, M1, M1b, H1, I1, K1, X1, A0, V1, S1, W1, C1, P1, R1, L1` (W = progress map, D-040).
- **Progress-map step ids** (`build/steps.json`): the build steps above · `X1.<ch>` research per chapter (`X1.07`) · `GATE` use gate · `CK1`–`CK6` card batches K1 to K6 · `D1` `G1` after the gate · `IB<nn>` parked backlog idea = backlog item number (`IB01`) · Ideation rows `PB` playbook · `UR` usage rule · `QB` quality bar · `DR` device rule. **Owner input:** `<step>.q<n>` (`C1.q1`).
- **Chat name:** `Bio · <Type> · <Step or id>` — types: Ideation · Research · Build · Content · Episode · Review · Fix.
- **Debug areas:** `map · viewer · sync · audio · player · deck · studio · tracker · layout` (`?debug=map,viewer`); add new areas here. The explorer artifact uses `#debug` (artifact links are plain `#name`: `#c-E05-01-02`, `#x-layer-day`). Tool log tags: `[map]` `[pdf] [tree] [terms] [xrefs] [timeline]`.

Ids are permanent once shipped: never renumber or reuse (RULES A2).

**Depth tiers:** A Foundation · B MBBS exam · C NEET-PG / clinical · D molecular.
**Audience levels:** General · School · NEET · MBBS · PG.
**Languages:** English (`en`, default) · Hinglish (`hien`) · Hindi (`hi`).
**Hosts:** cell/embryo character (default) · animal · stylised human · none.
**Threads:** T timeline · G germ layer · F folding/shape (the spiral strand) · S system · M molecular · C clinical · A adult anatomy.
