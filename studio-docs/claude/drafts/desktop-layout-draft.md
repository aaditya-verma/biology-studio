# Desktop layout v2 — fluid panes, no dead space

> **BUILT 22 Dec 2026** — `Bio · Build · DL2 desktop shell`, app v43, D-140, owner check T27. The live spec is now `build/design-plan.md` §2, §4.3, §7; this file is history.

*(Design · `Bio · Design · DL1 desktop canvas` · 19 Dec 2026. Was an ideation draft (`Bio · Ideation · Desktop layout`, 19 Dec 15:35 IST). No repo change in DL1. Owner docs when built (DL2): `build/design-plan.md` §2 (every desktop column) + §4.3 (Book map); RULES C13 unchanged. Proposed decision **D-140** (was D-128, which is taken: SPM voice pause marker; claim the next free id when DL2 starts). Supersedes the desktop column of D-114 (view │ detail 60/40, max ~1400 px) and the "3 panes" line of the U3 draft. Steps renamed **DL1 / DL2**: `D1` is taken by "D1 Drive sync" and ids are permanent.)*

**Canvas:** https://claude.ai/artifact/TSKRPcg3aN3N9xFrrEhnCj (pages: 0 Before + measure · 1 Book map · 2 Screens · 3 Edge cases · Component).

## 0. Owner picks (all answered 19 Dec 2026, DL1 chat — all as recommended)
- **q1 Scope:** every screen (Today, Learn, Map, 3D, Card, Lessons, Settings).
- **q2 Panes:** 3 panes from 1440 px; 2 below.
- **q3 Empty inspector:** book overview (progress, unlocks most, crosstabs); never "Tap a chapter".
- **q4 Nav:** icon rail < 1440; labelled sidebar from 1440.
- **q5 Mastery on desktop:** thin bar + "0 / 13"; dots stay on touch only.
- **q6 Sidebar:** collapsible, remembered per device (`localStorage`, like the Back dock fold).

## 1. Before — live v35 (cloud browser, 19 Dec; 2560 computed from the 1920 cap)
| Screen | Size | Fault | Rule that fixes it |
|---|---|---|---|
| Book map home | 1920 | Content capped ~1224 px, centred: ~300 px dead each side; 68 % of window used (51 % at 2560) | No page cap; extra width → canvas |
| Book map home | 1280, 1920 | Right pane is a landing card "Tap a chapter…" | Inspector = book overview (q3) |
| Book map home | 1280, 1920 | "Unlocks most" sideways scroller + scrollbar; stray checkboxes | No sideways scrollers on dev-d: vertical ranked list |
| Book map home | 1280, 1920 | Ragged tiles (E01 2×1 beside E00; holes after E07, E12) | Equal-height tiles, auto-fill minmax(220px,1fr) |
| Book map home | all | 4 control rows before content | One command-bar row |
| Book map home | all | Search twice (header icon + box) | One search, Ctrl K and / |
| Book map home | all | 13–26 dots per tile at 0 mastered | Thin bar + count (q5) |
| Book map home | 1280 | `?debug=layout` box sits on Map·Explore and Filters | Debug box bottom-left of main, off controls |
| Book map chapter | 1280, 1440 | Concept pane empty "Pick a concept…" | Inspector shows chapter overview |
| Today | 1280 / 1920 | Hole beside "The book, mapped"; capped at ~1280 at 1920 | 3 equal-height columns that fill |
| Cards | 1280 | Two summary cards push the list below the fold | chapters │ list │ preview |
| 3D list | 1280 | 4 text rows, ~75 % of screen blank | scenes │ stage │ side sheet |
| Card | 1280 | Works; rail repeats a "New" pill per row | Keep; status as short text |
| Lessons | 1920 | Capped; 3 + 2 cards with a hole | lessons │ path │ next step |
| Settings | 1280 | "About" alone on row 2 | 3 columns from 1440 |
| Rail | 1920 | 88 px icon rail, labels under icons | Labelled sidebar 220–232 px |
| 3D viewer | all | Not audited (cloud browser has WebGL off) | the DL2 owner check, on the laptop |

## 2. Rules (desktop, `dev-d`)
- **No page-wide cap.** Panes fill the window; only text keeps `--measure` 68ch. Extra width → canvas / stage, never margins.
- **Tiers** (window width inside `dev-d`): `d-s` 1024–1439 = 2 panes + 72 px rail · `d-m` 1440–1919 = 3 panes + 220 px sidebar · `d-l` ≥ 1920 = 3 panes + 232 px sidebar, inspector may show the full concept page. **Short** = height < 800: command bar 52 px, nav items 40 px.
- **Command bar (one row, 60 px):** Back + trail left (last 2 parts at d-s) · one search `<input type=search>` (130 / 240 / 300 / 520 px at < 1200 / d-s / d-m / d-l; "Search" below d-l; `aria-keyshortcuts="/ Control+K"`) · page switches and buttons right, never shrinking, same labels at every width (Map: Map·Explore │ Chapters·By week·By layer │ Colour │ Filters; d-s adds **Contents ☰** = the tree drawer; < 1200 px drops Colour into Filters). Header icon search removed on desktop (P6).
- **Inspector never empty** (q3): book overview → chapter overview → concept page. Sticky, own scroll on desktop only (C8 "no inner scroll" stays for touch).
- **Mouse-first:** hover lifts a tile (one ladder step up + shadow); arrows move selection, Enter opens, Esc = Back (D-084), / and Ctrl K focus search; no sideways snap rows on `dev-d`.
- **Tiles:** equal height 118 px, `repeat(auto-fill, minmax(220px,1fr))`, book order; mastery = 4 px bar + "0 / n" (q5).
- **States:** selected = plum inset bar (3 px) + `--sel` fill (light `#F1E6EC`, dark `#2E232A`) + bold; keyboard focus = 3 px plum ring, 2 px offset; hover = light `#F7F6F2` / dark L0 `#252930` + shadow. Never colour alone: selected also has the bar + bold, current nav has `aria-current`.
- Kept: tokens, B3/H5 swatches (pattern + label), plum only for progress, selection, focus and the one primary button (D-036), 12 px floor, 36 px mouse targets.

## 3. Final pane widths (px; `--pad` 24, `--gap` 16 at dev-d)
| Screen | d-s 1024–1439 | d-m 1440–1919 | d-l ≥ 1920 |
|---|---|---|---|
| Nav | rail 72 | sidebar 220 (72 collapsed) | sidebar 232 (72 collapsed) |
| Book map | canvas │ inspector 38 % (340–420) | tree 264 │ canvas │ inspector 30 % (360–480) | tree 288 │ canvas │ inspector 27 % (440–600) |
| Learn · Cards | list │ preview 42 % (360–440) | chapters 240 │ list │ preview 32 % (380–460) | chapters 280 │ list │ preview 560 |
| Card | 3D 50 % │ text | 3D │ text 68ch │ rail 300 — rail folds under the text when 3D would be < 480 (so 1440 = 3D │ text) | 3D │ text 68ch │ rail 340 |
| 3D viewer | stage │ sheet 340 | stage │ sheet 380 | scenes 280 │ stage │ sheet 400 |
| Lessons | lessons 40 % (320–400) │ path | lessons 300 │ path │ next 380 | lessons 360 │ path │ next 440 |
| Today | 3 columns 1 : 1.3 : 1 | same | same |
| Settings | 2 columns | 3 columns | 3 columns |

Width used (window − outer pad − gaps) ÷ window, nav counted: 1280 95 % · 1440 94 % · 1920 96 % · 2560 97 % (live v35: 95 · 92 · 68 · 51).

## 4. Measure (contrast, 152 pairs, worst surface per token)
Light: text 11.85 · muted 5.00 · plum text 5.07 · control border 3.42 · plum ring 4.20 · germ edges 3.94–3.97. Dark: text 12.46 · muted 6.55 · plum text 4.72 · control border 3.34 · plum ring 4.72 · germ edges 3.51 (ecto) – 9.58. Fixed pairs: white on primary 5.99 · stage text 8.13–15.46. **Found + fixed:** first dark selected/hover (`#3A2A34` / `#2B2F37`) failed 6 pairs (plum text 4.35, ecto edge 3.23, meso edge 3.48) → `#2E232A` / L0. All pass.

## 4b. Gates (separate reviewers, 19 Dec)
- **G-Art — PASS** (round 2). Round 1 fixes: Card 3D squeezed at 1440 → rail folds; repeated layer patterns → one pattern per layer (epiblast rings, hypoblast vertical, crest cross-hatch); targets < 36 px; plum on links → ink + underline; Today columns 1 : 1.3 : 1, content-sized tiles, Lessons list in Plan; Learn minmax 220; one label set at every width; stat captions; tree names on 2 lines. Round 2: tree reachable under 1200 (Contents ☰), duplicate "Chapters" label, Today debug widths. Note kept: Today at 1920 has space below content (accepted).
- **G-A11y — PASS** (round 3). Fixed: layer Hidden/See-through/Solid = `<button aria-pressed>` 36 px with bold + plum underline; all segments 36 px + `aria-pressed` (nav keeps `aria-current`); 3D Layers·Cut·Info = `role=tablist`; links ink + underline (was 2.0–2.2:1 in dark); focus ring not clipped (6 px pane padding); stage ‹ › Play, view buttons and switches are real buttons with names (`aria-labelledby`); real search input with a `:focus-within` ring; `prefers-reduced-motion` stops hover lift / transitions, no 3D autoplay, day slider steps.
- **For DL2:** focus ring on `.stage-dark` = `#C77BA2` in both themes (`#994774` there is 3.03:1). **Focus order:** skip link → command bar → nav → tree → canvas → inspector; **F6** cycles panes. **Keys:** arrows move selection (roving tabindex), Enter opens, Esc = Back, `/` or Ctrl K → search; 3D: `[` `]` day, Space play.

## 5. Debug + edit hooks (RULES §I)
`?debug=layout` box bottom-left of main (never over controls): tier `d-s/d-m/d-l` · window W×H · text % · pane px list · % width used. ✎ hooks (testing mode): screen strings → `content/strings.js`; map ids → `map.json`; card/lesson content → `content/E/…`.

## 6. design-plan rows (ready to paste in DL2)
**§2 Layout per screen — Desktop column:**
- Shell: **command bar** (one row: Back + trail · one search Ctrl K / · page switches) + **rail 72 px < 1440, labelled sidebar 220 / 232 px ≥ 1440, collapsible, remembered per device** (D-140)
- Today: 3 equal-height columns 1 : 1.3 : 1 (hero + Start here │ Plan + Lessons │ Next up + book stats), no max width
- Lessons: lessons │ path │ next step (d-m/d-l); lessons │ path (d-s)
- Explorer / Book map: d-s canvas │ inspector; d-m/d-l tree │ canvas │ inspector; no max width (widths §3 of D-140)
- Book map views: as Explorer; inspector default = book overview → chapter overview → concept page; equal-height tiles auto-fill minmax(220px,1fr); mastery bar + count; no sideways scrollers
- Card: 3D (sticky, takes the extra width) │ text ≤ 68ch │ rail
- 3D viewer: (scenes 280 at d-l │) stage │ side sheet 340–400
- Learn · Cards: (chapters │) list │ preview
- Settings: 3 columns ≥ 1440, 2 below
**§4.3 Book map, add:** "Desktop (D-140): three panes from 1440 (tree │ canvas │ inspector), two below (canvas │ inspector, the tree in a *Contents ☰* drawer from the command bar). The inspector is never empty: book overview (stats, Unlocks most as a vertical ranked list of 8, Crosstabs rows) → chapter overview (mastered, cards, lesson, Start here, sections) → concept page (d-l adds stage / card / 3D facts). Concept rows: patterned swatch + name + layer · system + id."

## 7. D-140 (proposed — claim the next free id at DL2 start)
**Desktop layout v2: fluid panes, no dead space** (DL1 · by Aaditya; owner picks q1–q6 = recommended, 19 Dec 2026). (a) No page-wide cap on dev-d; extra width → canvas. (b) Tiers d-s / d-m / d-l; 2 panes < 1440, 3 from 1440. (c) One-row command bar, one search (Ctrl K, /). (d) Rail < 1440, labelled sidebar ≥ 1440, collapsible per device. (e) Inspector never empty. (f) Equal-height tiles, mastery bar + count on desktop. (g) No sideways scrollers on dev-d. (h) Selected / hover / focus tokens incl. dark `--sel #2E232A`. (i) layout-check rules: ≥ 85 % width at ≥ 1440, no empty pane, no sideways scroller on dev-d, one search field. **Why:** at 1920–2560 the app used 51–68 % of the window and showed landing panes. **Rejected:** keep the 1280–1400 cap with wider margins (still dead space); 3 panes from 1280 (the canvas falls under 520 px); always-labelled sidebar (costs 150 px at 1280); dots on desktop (noise at 26 concepts); a fourth pane at 2560 (splits attention; the canvas grows instead).

## 8. steps.json rows
In `build/steps.json` since 21 Dec 2026 (WEN): **DL1** done, **DL2** planned.

## 9. Canvas check (called T24 in DL1; that id now belongs to V5a) — **PASS** (owner, 19 Dec 2026 16:11 IST: "mark as ok"; all 8 items yes) → DL1 done
Open the canvas; for each item answer yes / no.
1. **Book map · none · 1440 light** — no dead margins; tree │ tiles │ "Your book" all useful at first glance?
2. **Book map · none · 2560** (or your monitor size) — extra width goes to the tile canvas, not margins; tiles still readable?
3. **Book map · chapter · 1280 and 1440** — right pane shows "E05 at a glance" instead of an empty pane; right content?
4. **Book map · concept · 1920 dark** — the selected row (plum bar) and the concept page read clearly in dark?
5. **Today · 1920 light** — three columns feel balanced; nothing you miss from today's Today?
6. **Card · 1280 and 1920** — 3D stage gets the extra width; text column comfortable to read?
7. **Edge · 1440 sidebar collapsed** and **Book map · none · 1280** — rail vs labelled sidebar: right switch point (1440)?
8. **Edge · 2560 at 125 % text** — still readable from your normal seat?

## 10. Ready prompt — DL2
*(Rewritten 21 Dec 2026 by `Bio · Fix · Watch entry`: order and ids from DSK.q-DL2, CI limit 120 min, the Watch card.)*
Chat `Bio · Build · DL2 desktop shell` · Build · **Run in: Code** (takes the lock; app CSS/JS + checks).
> **Start checks (RULES I8):** fresh clone (never touch `repo\biology-studio`, R1b's live render folder), `git config core.hooksPath tools/hooks`; main = origin/main (note HEAD); tree clean; look at the newest `checks` run and fix a red one first; `python tools/tracker/check.py` PASS and `--next` shows **DL2**; STATUS § Lock **free** → take it, open a run on DL2, push. Else stop with a Fix prompt. No dependency on L3 (dropped, D-139). Claim the next free D-id (now **D-140**) and T-id (now **T27**); renumber the draft if they are taken.
> **Read only:** `claude/STATUS.md`, `claude/RULES.md` (B3, C8, C13, H5, §I), `build/design-plan.md` §1, §2, §4.1, §4.3, §7, DECISIONS D-033, D-036, D-084, D-086, D-087, D-113, D-114, D-139, and `claude/drafts/desktop-layout-draft.md` (all). Canvas: https://claude.ai/artifact/TSKRPcg3aN3N9xFrrEhnCj (component `Shell.dc.html` = the spec in code form).
> **First commit — CI limit:** `.github/workflows/checks.yml` `timeout-minutes: 90` → **120** (the last green run took 82 min and DL2 adds sizes). In the same commit switch on the two Watch screens in the default run: in `tools/layout-check/check.py` drop the `k not in WATCH_SCREENS` filter in `run()`.
> **Build** §2–§5 exactly on `dev-d` only (phone and tablet unchanged): command bar (one search, Ctrl K and /; header icon search gone on desktop), rail < 1440 / labelled sidebar ≥ 1440 with collapse remembered per device, pane widths §3 per screen, no page cap, inspector default states, equal-height tiles + mastery bar, vertical Unlocks most, hover / selected / focus tokens (add `--sel`, `--hover` to `:root`; stage focus `#C77BA2`), the §4b keyboard map + focus order + ARIA (aria-pressed segments, tablist, named switches), reduced motion, `?debug=layout` additions (tier d-s/m/l, pane px, % width used; box bottom-left of main), ✎ hooks unchanged. **New since the canvas:** Today's **Watch** card and the *S1E01 · Watch* row in Learn › E05 (WEN, D-139). Keep both; suggested place for the card: top of Today's third column, above Next up (G-Art decides). Fold §6 rows into design-plan §2/§4.3 and D-140 into DECISIONS; mark the draft *built*.
> **layout-check additions** (via `tools/live/live.py`, I9): at ≥ 1440 content ≥ 85 % of window width; no empty pane (every pane has ≥ 1 focusable or text node and ≥ 40 % of its height used at first paint); no horizontal scroller on dev-d; exactly one search field; plus sizes 1024×768 and 2560×1440 at 125 %. Full run 0 issues.
> **Standing lines:** never edit `tools/look-dev/`, `content/E/episodes/*/render.json` or `tools/render-queue/` (I11). No GPU while R1b's queue renders: browser checks with `--disable-gpu`, no Blender. Before every push run the full local checks CI runs, no `--only` (I12). Any DECISIONS edit → `card-check --write-sources` (the hook does it).
> **Gates** by separate reviewers: G-Eng (code, tests, no regressions on dev-p/pl/tp/tl), G-Art (contact sheet vs the canvas), G-A11y (contrast incl. `--sel`, focus order per §4b, keys). Write owner check **T27** (~10 min, laptop + external monitor).
> **End duties:** bump app version + sw cache; commit + push (route A); CI green; release the lock; steps.json (DL2 status, gates, check, log, to-dos; `check.py --write`), STATUS (one screen), `logs/build-log.md` (with the plain line), DECISIONS, design-plan, the draft, every owner doc touched; gates passed; next prompt = V5b + chat name; usage check.
