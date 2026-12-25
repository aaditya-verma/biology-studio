# Board spec — one page of diagrams per chapter
Owner doc for chapter boards (CB1). Page code: `src/js/25-board.js` · checker: `tools/board-check/check.py` · data: `content/<book>/boards/<ch>.json` · layouts: `studio-docs/build/design-plan.md` §2 + §4.

## 1. What a board is
- The chapter's diagrams on one page, in the book's order. Each diagram is a **stop**. Address: `#board=E06[&stop=5][&mode=test]`.
- **The board has no facts of its own.** It holds ids, titles, questions and labels. Text, mark and cite are read from the card each time, so a card correction shows on the board at once.
- **Learn:** labels on; every move shows one fact with its mark and cite. **Test me:** answers hidden, one question per stop, then the right answer and the card's fact as the why.
- **Practice only (CB1.q1 = A):** Test me never changes a card's status. The card's own Check sets Understood (B4). CB1 saves nothing; ✓ lasts for the visit.
- **Who sees it:** testing mode opens every board in `CONFIG.boards.list`. Learners see one only when its chapter is in `CONFIG.boards.live`; until then the address opens the chapter page as before (C1).

## 2. The file
`{spec:1, id:"E06.B", book, ch, version, status, stops[], retired[], review{}}` · status `draft` → `reviewed` → `shipped`.

| Stop field | Meaning |
|---|---|
| `id` | `E06.B.s5`. Permanent (A2). The number is the one learners see, so gaps are fine. A removed stop or test id goes in `retired` |
| `type` | `chain` · `fate` · `switch` · `pick` (CB2 adds `day`, `slice`) |
| `title`, `ask` | up to 6 words · up to 14 words; the ask tells the reader what to do |
| `cards` | the cards behind the diagram, in order |
| `scene` | `{id, day}`; `{from:"card"}` = the scene of the shown fact's card; `normal:true` = say that the 3D shows the normal embryo. No scene = no button |
| `more` | fact refs shown only behind *More* |
| `test` | exactly one question: `{id, kind: mcq or pick, state, fact, prompt, options, answer}`; `state` = how the diagram stands while asked |

**Fact ref:** `E06.01.02#f4` = that fact on that card. `#m1` = the card's first mix-up (shown as the mix-up and its correction).

## 3. The types
| Type | Data | Move |
|---|---|---|
| `chain` | `switch`, `show{on,off}`, `nodes[]`, `links[]`; each node or link may differ in `on` and `off`. Link kind `go` (arrow), `stop` (bar), `none` (broken line) | one switch |
| `fate` | `groups[]` (tissue, layer) → `branches[]` (`from`, `to`, `fact`), `start` | pick a tissue, tap a branch |
| `switch` | `draw`, `day`, `base`, `switches[]` with `set`, `labels[]` (`at` head or tail) | one switch on at a time; all off = base |
| `pick` | `draw`, `day`, three `pics[]` with `set`; one has `right:true` | tap a picture |

## 4. Rules (each has a board-check code)
1. No fact sentence, mark or cite in the file; labels are 4 words or fewer; no colon, semicolon or number in an ask or question (`E-text`, `E-words`, `E-schema`, `E-id`).
2. Every label, note, branch, link and answer has a `fact` that exists and is not ≈ (`E-fact`). A label word missing from its fact is listed for G-Sci (`W-key`). The drawing agrees with its words: link kind with verb, tissue with colour, open end with label (`E-draw`).
3. The right answer is what the diagram shows in that state (`E-test`). A day that is an answer appears in its fact's text (`E-day`).
4. ⚑ facts keep the card's wording and mark; ✚ and Tier D facts only in `more` (`E-more`).
5. Every Tier A card of the chapter is on a stop: a warning while the board is a draft, an error after (`W-cover`, `E-cover`).
6. A gate pass is stored with a hash of the facts it read. A changed fact cancels the G-Sci pass (`E-review`).
7. Stop and test ids are permanent (`E-retired`).

## 5. Drawings
- `neural-back`, day 18–28, head on the left. `set.closed: [from, to]` = the shut part of the tube along the body (0 head, 1 tail).
- Drawn by our own code, never traced from a figure. Schematic: each shows its day and *Diagram, not to scale* (B2). Colours = the layer tokens, each with its pattern (B3). The text alternative comes from the same numbers as the drawing.
- Paper = `--paper` (light and dark).

## 6. Review
G-Sci reads `check.py --preview` (each label beside its fact) and every drawing state. Then G-Learn (questions) and G-Art. Record a pass: `check.py --sign G-Sci --by "<name, role>" --only E06`. A board ships when all three pass, then its chapter goes in `CONFIG.boards.live`.

## 7. Edit and debug
✎ on each stop (testing mode) · `?debug=board` (stop, type, state, fact, answers) · `check.py --only E06 --debug`. New type: `BDT` in 25-board.js, `TYPES` + `KEYS` in the checker, §3 here, a layout-check screen.
