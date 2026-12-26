# Structure spec — one permanent id for every part of the body the studio shows
Owner doc for the structure index (SI, built in GAN). Data by hand: `content/E/structures/aliases.json` · generator + check: `tools/index/build_index.py` · result: `content/structure-index.json` (generated, never typed) · app: `src/js/26-nav.js` · screens: `studio-docs/build/design-plan.md`.

## 1. What it is
- A **structure** is a part you can point at: notochord, neural fold, placenta. The index says where the studio teaches, shows and names it.
- **No facts live here.** It holds ids, names and links. Text, mark and cite are read from the card each time.
- **Teaches or mentions?** A fact *teaches* a structure only on one of its home cards. Every other card that names it is a mention, shown lower in the sheet.
- **Only cards on main are linked.** A structure whose home card is still a draft shows "Its card is written and will be added soon"; the links switch on when the card lands.
- Birth defects are out of v1 (owner, 26 Dec 2026).

## 2. Ids
1. `st.<slug>`, with no book letter (owner, 26 Dec 2026): a second book uses the same structure. An id is permanent and never reused (A2). A better name changes `name`, not the id.
2. An id that was on main and is gone fails the check, unless `retired` gives the reason. Split: new ids, the old one kept with `split_into`. Merge: keep one, give the other `merged_into`.
3. New id when the book gives the part its own name **and** a card, label or episode asks about it apart from its parent. Otherwise it is a `narrower` alias.
4. The same tissue at two stages = two ids joined by `becomes`, if both names are taught (plate → tube).
5. A layer id is never a structure id: "plate" is two structures in two scenes.
6. Not structures: molecules, processes, defects, parts inside a cell, imaging.
7. Tissue follows the book. Where the book disagrees with itself, the flag says which chapter won.

## 3. `aliases.json` — what a person decides
| Part | Holds |
|---|---|
| `structures` | id, name, `area`, `tissue`, `part_of`, `becomes`, `home_cards` (in order: the first one on main is shown as *the card that teaches it*) |
| `aliases` | every name, with how far it may link (`rel`, §4) |
| `flags` | open doubts, `SI.F01` … |
| `scene_layers`, `scene_labels` | which structures a layer or label stands for; a guide is marked as not a structure |
| `links_by_hand`, `never_link` | facts that say "it" or "these cells"; wrong hits |
| `sheet_rows`, `books_differ_rows` | rows of the Professor's three-book table, by its own numbers; rows from the handoffs, `BD.<handoff>.<nn>` |
| `day_table` | what changes on which days (§6) |

A change here is a content change: G-Sci checks it. Edit hook: the pencil in a structure sheet (testing mode).

## 4. How a name links
| `rel` | Links |
|---|---|
| `same` | everywhere |
| `narrower` | everywhere, to the bigger structure it belongs to |
| `shared` | to both of a pair ("neuropores") |
| `context` | only in `only_in`, or everywhere except `not_in`; never by script if it says *by hand* |
| `label` | only in that scene |

- Whole words; longest name first; words used by a longer name are spent; `not_in` always wins. `no_plural` names do not match their plural.
- Episodes: an uncited question that offers a choice is skipped, so a wrong quiz option never becomes a link.
- A script cannot see "it". The report lists every main fact that links to nothing; a person looks at each. **A new card needs this pass.**

## 5. The index file
`{spec, structures, scenes, moments, days, ids, retired}`

| Key | Holds |
|---|---|
| `structures["st.x"]` | `name`, `area`, `teach[{card,facts,more?}]`, `cards[]` (mentions), `scenes[{id,days}]`, `episodes[{ep,cut,t,title}]`, `boards[{ch,stop,title}]`, `differs[]`, `sources[]`, `pending?` |
| `scenes[id]` | `layers{layer:[ids]}`, `labels[{layer,text,ids}]`, `whole?` = the scene as a whole is this structure |
| `moments[ep][cut]` | `[{idea,start,ids}]`: the parts named in each idea |
| `days` | the day rows whose card is on main |
| `ids` | every id ever published |

## 6. Days
Days count from fertilization. A row keeps the card's own precision: `day` shows "day 17", `week` "week 5", `month` "month 3", `birth` "at birth". The day numbers of a week, month or birth row are for sorting only and are never shown (owner, 26 Dec 2026). `dated_by` names a fact that gives only the date; the row waits until a fact with its content is on main. An `order` row has no time on the card, so it never appears under "Also on day N".

## 7. The check
`python tools/index/build_index.py` runs in CI and `--selftest` breaks each rule once.

| Code | Fails when |
|---|---|
| `stale` | the index is not what the generator makes now |
| `link`, `ref` | a card, scene, board stop, source or structure does not exist |
| `day`, `time` | a day is outside its scene, or a second outside its episode |
| `undecided` | a scene layer or label has no structure and is not marked as a guide: a person must decide |
| `home` | a home card teaches nothing about its structure |
| `twice`, `context` | one `same` name on two structures; a `context` name with no limits |
| `lost`, `id` | a published id is gone; an id is malformed |

Reported, not failed: main facts that link to nothing · drawn but not taught · taught but never drawn · structures waiting for their card.

Flags: `--write` · `--dry-run` · `--only st.x` · `--preview` (count draft cards too) · `--compare <entries-draft.json>` · `--debug` · `--selftest`. In the app: `?debug=nav` (jumps and Back), `?debug=structures` (id, links and state of the tapped shape).

**After any change to a card, scene, board, episode or `aliases.json`: run `--write` and commit the result.**
