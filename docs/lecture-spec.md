# Lecture spec: one lecture file, shown to a class
*(Purpose: the only definition of the lecture format (RULES C2). Updated: 2 Jan 2027 · Bio · Build · LEC1a specs + saved views (format, checker and saved views in, D-194; the class view itself is LEC1b). Before: 28 Dec 2026 · Bio · Content · LEC1 prep, draft.)*

Owner doc for lectures. Page code: `src/js/29-lecture.js` · checker: `tools/lecture-check/check.py` · data: `content/<book>/lectures/<id>.json` · saved views: `docs/scene-spec.md` §8b · layouts: `studio-docs/build/design-plan.md` §2.

## 1. What a lecture is
- A row of **slides** a teacher shows from the app. Address: `#lecture=E06.L1[&slide=s5][&step=2]`. `slide` is the slide's id, never its number.
- **It has no facts of its own.** Facts, marks, cites, Checks and board diagrams are read by id each time. A corrected card corrects the lecture.
- Its own words are: titles, asks, the case, tags, and the teacher's notes. A note that states biology names its fact (§6).
- **Practice only.** Nothing here changes a card's status, the deck or recall stats (B4).
- **Who sees it:** testing mode opens every lecture in `CONFIG.lectures.list`. Learners see one only when it is in `CONFIG.lectures.live`. Until then the address opens Learn (C1).

## 2. The file
`{spec:1, id, book, version, status, title, audience, goals[], minutes, spare, views[], slides[], checkpoints[], late[], home{}, retired[], review{}}`

| Field | Meaning |
|---|---|
| `id` | `E06.L1` = book + chapter, L, number. Permanent (A2) |
| `status` | `draft` → `reviewed` → `shipped` |
| `audience` | `{level, year, class_max, codes[]}` (B10) |
| `goals` | up to 3 of `{text, card}`; the text starts with a verb. For the teacher only: never on a class slide before the recap |
| `minutes`, `spare` | whole length · minutes kept free. Slide minutes + spare = `minutes` |
| `views` | saved 3D views (§3) |
| `slides` | in teaching order; the number on screen = the place in the list (§4) |
| `checkpoints` | `{after:<slide id>, min}` = that slide should end at this minute |
| `late` | `{behind, skip[], one_vote[]?}` = what to drop when this many minutes late. Only slides not yet shown are offered. If they save too little: one vote on the last question, then the spare minutes. After the last checkpoint: the spare minutes, and no neighbour check on the recap |
| `home` | what goes home (§9) |
| `retired` | ids of removed slides and views; never reused |
| `review` | gate passes, each with a hash of what it read (as board-spec rule 6), and `guard{<check ref>: {langman, moore, larsen, by, date, hash}}` = the pages G-Sci opened for the owner guard (§5) |

## 3. Saved views
`{id:"V4", scene, day, cam{}, lock?, mask_day?, ends?}`. `cam` is the shape of scene-spec §8b: `az`, `el`, `cut`, `hide`, `show`, `see`, `zoom`, `at`, `labels`.

- **Always written out (owner, 26 Dec 2026):** `day`, angle (`az` + `el`), `cut` with `slab_mm` (thin cut = 0.02, also kept when the cut is off), layers (`hide`; `show`, `see` when needed).
- **Also in a lecture:** `zoom` · `labels` (`[]` = none) · `lock`.
- `ends:true` writes *Head end* and *Tail end* at the two ends of the body, placed from the scene's own head-to-tail direction, so the words follow when she turns the picture.
- `mask_day:true` shows **Day ? · stage ? · size ?** until that picture is revealed. Once revealed it stays revealed, also after *Back*, until the lecture is closed. The scale bar stays. **Only on a `question` slide** (owner, LEC1.q3; RULES B2, D-194).
- Opening a view sets everything it lists, whatever was on screen. She may then turn or zoom it. *Next*, then *Back* restores the saved view.
- `lock:true` holds day, Play, cut, layers and labels until the reveal. Turning and zooming still work. The dock shows the locked controls greyed, with *Unlocks after the answer*.

## 4. Slides
Every slide: `{id, type, title, min, facts[], mix, terms[], notes[], steps[]?, tag?, ask?, line?, keep?}`

| Field | Meaning |
|---|---|
| `id` | `s1` … permanent. Order may change, ids do not |
| `title` | up to 6 words |
| `ask` | up to 14 words; ends with a question |
| `line` | up to 4 words, a label and not a sentence |
| `tag` | honesty line, always on screen, up to 14 words: *Example case*, *A model, not to scale*. A list of two is allowed |
| `steps` | one press of *Next* each: `{view, labels?}` or `{state}`. `labels` replaces the view's own list for that step |
| `facts` | fact refs behind the slide; the teacher panel shows them with mark and cite |
| `mix` | the likely mix-up: `{ref, as?}` a card's m-id (`as` = other words for the same mix-up) · `{opt:"E06.B.s6.t1#2"}` a wrong option · `{guess}` a teaching guess, shown to the teacher as *guess* and never to the class |
| `terms` | §7 |
| `keep` | never skipped when late |

### The seven types
| Type | Class sees | Own fields |
|---|---|---|
| `case` | the case, its tag, one question | `case` (up to 40 words) |
| `video` | one stretch of a published episode, then the held frame | `clip{ep, cut, v, idea, from, to}`: inside one idea, never cutting a spoken line; stops by itself |
| `scene` | one saved view at a time, large | `steps[].view` |
| `question` | picture (if any) beside the question, big letters | `check`, `rounds` 1–2, `talk_min` (§5) |
| `diagram` | our own drawing in states | `draw` = `hands` or `two-clocks`; `steps[].state`; `clocks` for `two-clocks` |
| `compare` | one board stop, one state at a time | `stop`, `steps[].state` = `base` or a switch id |
| `recap` | the exit task, then the QR code | `check`, `show_order`, `on_paper`, `qr:"home"` |

**`two-clocks`:** `clocks{names[2], rows[]}`; a row = `{id, label, lmp_weeks, fert_day, about, f or case}`. Every number on screen stands under its clock's full name. The app never writes a bare "8 weeks".

After the last slide comes **Parked questions**, always, and only if there are any.

## 5. Class questions
- `check` = a card Check by id: `mcq`, `folded` or `order`. Prompt, options, answer and why come from the card.
- **Letters are fixed:** A = the card's first option, never shuffled (the card itself may shuffle). Each letter has its own shape or pattern as well as its colour.
- **`order`: the card lists its options in the right order, so the slide must not.** `show_order` fixes the order on screen (`[3,1,2]` = A is the card's third option), never the right one. The right order shows only at *Reveal*.
- `folded`: each reveal shows that picture's own text; the why shows after the last one. One picture per step, in the Check's own order. The saved view must equal the Check's `show`.
- **Order of a vote:** ask → count → (two rounds) talk `talk_min` → count again → reveal. The answer, the bars and the why appear only at *Reveal*.
- **Counts:** she types one number per letter, 0 to 99. Total shown. Both rounds stand side by side after the reveal. No names.
- On a single mirrored screen the first count is not typed, because seeing it sways the second vote.
- **After round 1** the teacher panel may say *Most have it: explain and move on* above `CONFIG.lectures.moveOn` (0.7). Off until its source is in the registry.
- **Owner guard:** no wrong option may be any of the three books' account. G-Sci opens all three and records the pages (§10).

## 6. Notes
`notes[]` = `{k, t, f?, when?}`, up to 30 words each, for the teacher only. `when:"reveal"` = shown only after the reveal, or after the first *Next* on a slide without one.

| `k` | Is | Rule |
|---|---|---|
| `fact` | biology she says | must have `f` (fact, mix-up or Check ids) |
| `ask` | a question to the class | ends with ? |
| `do` | a stage direction | no biology; names a slide by its title, never its number |
| `say` | plain talk | no biology |

She can change them later (LEC3). Her version is kept on her device beside ours, never over it.

## 7. Term → card → Back
- `terms[]` = a structure id (`st.neural-fold`: the index gives the word, its forms and its card) or `{word, card}` for a word with no structure, such as a birth defect.
- Those words are underlined where they show. A tap opens the card as a sheet over the slide. *Back*, Esc or a tap outside returns to the **same slide, step, view and counts**.
- *Open full card* leaves the lecture; the app's Back comes back to the same place (GAN, D-169 d).
- **No term is a link while a question is open** (D-169 g). They switch on at the reveal.

## 8. Park this
- A button on every slide (key **P**): one line of text, up to 140 characters. It keeps the slide number and stops nothing.
- The list opens on the last slide and from the lecture map: tick off, delete, *Copy list*.
- Hint in the box: *The question, not the student's name.*
- Position, counts and parked questions live in this tab only (`sessionStorage`). **End lecture** or closing the tab clears them. A reload keeps them. Nothing goes into the saved state or the backup.

## 9. Moving, layouts, going home
- **Keys:** → or Space next step · ← back · M lecture map · P park · T teacher panel · F full screen · Esc closes what is open. Clicker keys (Page Up, Page Down) work.
- *Next* and *Back* replace the address, so the browser's Back leaves the lecture once.
- **Lecture map:** all slides with minutes, the kept ones marked. A jump keeps counts.
- **Teacher panel (LEC1):** notes, facts, mix-up, count boxes, on the same screen, off by default. LEC2 moves it to its own window.
- **On a shared screen the panel never gives an answer away.** Until the reveal (or the first *Next* on a slide with an `ask`) it shows only the count boxes and the notes without `when`. Facts, mix-up and `when:"reveal"` notes come after. On a slide with an `ask` and neither a reveal nor steps, such as the case, facts and mix-up stay hidden.

| Class | Layout (C13: picture and controls together) |
|---|---|
| `d`, projector 16:9 | picture beside the words; scene, diagram and compare slides use the full width; no controls until the mouse moves |
| `dev-tl` | picture beside the words; dock on the picture; bottom bar |
| `dev-tp` | picture pinned on top, words and counts below |
| `dev-pl`, `dev-p` | for practising only: picture beside notes · picture above notes |

- **Text for the back row:** ask and options at least 1/22 of the screen height; labels and tags at least 1/36. Nothing under that on a class slide.
- **On every 3D slide:** day, stage, size, direction cross and scale bar (B2, H4), except a masked day.
- `home` = `{link, scenes[], cards[], checks[], handout, if_skipped{}}`. The QR code shows only when `link` is set. What was skipped is added from `if_skipped`.

## 10. Review
G-Sci reads `check.py --preview` (every line beside its fact) and every step on screen, and signs the owner guard for each question. G-Learn reads goals, questions, notes and guesses. Then G-Art (contact sheet), G-Eng, G-A11y. Record a pass: `check.py --sign G-Sci --by "<name, role>" --only E06.L1`. A changed fact, Check, board stop or scene version cancels the passes that read it.

## 11. Edit and debug
✎ on each slide (testing mode) · `?debug=lecture` (slide, step, view, locks, counts, minute) · `check.py --only E06.L1 --debug`. New type: `LCT` in 29-lecture.js, `TYPES` + `KEYS` in the checker, §4 here, one layout-check screen. New drawing: `LCD`, `DRAWINGS`, `docs` line in §4.
