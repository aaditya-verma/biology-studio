# Episode catalog & how to add an episode — draft

*(Purpose: episodes, card tags and how to add one. Updated: 1 Jan 2027 · Bio · Fix · S1E05 play files (row S1E05). Before: 30 Dec 2026 · Bio · Fix · S1E11 + S1E13 play files (rows S1E11, S1E13). Before: 29 Dec 2026 · Bio · Fix · S1E08 play files (rows S1E03, S1E08). Before: 24 Nov 2026 · Bio · Episode · S1E01 commit (S1E01 lengths + script fact-check).)*

Episodes are story-led 3D explainers. The app stores metadata, card tags, the cited script and Drive file ids — never book text or figures (RULES §G). Ids `S<season>E<nn>` are never reused or renumbered.

## How to add an episode
1. **In Studio (draft):** + New episode → pick a story format, the chapter, then tag cards none → **core** (×2) → **support** (×1).
2. **In this catalog (permanent):** add a row with the next free id; copy §5 to `content/episodes.js`.

**Tagging rules:** core = cards the episode can't be followed without; support = used in passing; tag what it actually needs, not every easier card; tags may point at unwritten cards ("Coming in Tier X"); tier = highest tier among core tags.
**Fact rule:** every script line cites a section; uncited lines are ≈ and block "final" (`factChecked` = false).
**Ready to watch:** weighted share of core/support cards Understood → Ready · In reach · Learning · Locked. Never blocks; offers a 30-second recap.

## 1. Catalog by season
### Season 1 — "How does a flat disc become a body?" (Part 1)
| Id | Title | Format | Length | Cards (★ core) | Fact-checked | Notes |
|---|---|---|---|---|---|---|
| S1E01 | Gastrulation | Journey (ride with an epiblast cell) | Lesson 5:12 · General 2:57 · Short 0:52 | ★E05.01.01, ★E05.01.02, ★E05.01.03, ★E05.01.04, E05.02.01, E00.01.04 | ✔ script (G-Sci pass, ①); animatic pending | Pilot (P1, R1) |
| S1E03 | Notochord | Mystery, traced backwards | General 3:09 · Short 0:52 | ★E05.02.01, E00.01.04, E05.01.02 | ✔ published v01 (24 Dec 2026) | In the app since v53 (S1E03L) |
| S1E05 | Mesoderm fates | Puzzle, walk the streak | General 3:09 · Short 0:52 | ★E05.04.02, E05.04.01, E00.01.01, E05.01.02, E00.01.04 | ✔ published v01 (1 Jan 2027) | In the app since v79 (S1E05L); no Lesson |
| S1E08 | Weeks 3 to 8 | Mystery on a week ruler | General 3:10 · Short 0:53 | ★E06.00.01, E00.01.04 | ✔ published v01 (29 Dec 2026) | In the app since v73 (S1E08L); no Lesson |
| S1E11 | Mesoderm strips | Mystery, two clues | General 3:09 · Short 0:51 | ★E06.02.01, ★E06.02.04, ★E06.02.06, E06.02.02 | ✔ published v01 (30 Dec 2026) | In the app since v76 (S1E11L); no Lesson |
| S1E13 | Body folding | How it's made, fold by fold | General 3:10 · Short 0:48 | ★E06.03.01, E06.03.02, E00.01.04 | ✔ published v01 (30 Dec 2026) | In the app since v76 (S1E13L); no Lesson |

## 2. By system / thread · System × Tier counts
Filled as episodes are added.

## 3. By story format
| Format | Episodes |
|---|---|
| Journey | S1E01 |
| Mystery | S1E03, S1E08, S1E11 |
| Factory | S1E13 |
| Puzzle | S1E05 |
| Character | — |
| Countdown | — |

## 4. Card → episodes (unlock count)
Planned slots for every core and exam-high concept: `curriculum/roadmap.md` (K1, D-028). Unlock counts: `curriculum/concept-map.md` § Prerequisite graph and the explorer's Prerequisites tab. This section lists **cards with no episode yet** once episodes are catalogued.

## 5. Data for `content/episodes.js`
```js
// [id, title, format, seconds, coreCards, supportCards, factChecked]
const EPISODES = [
  ['S1E01','Gastrulation','journey',312,['E05.01.01','E05.01.02','E05.01.03','E05.01.04'],['E05.02.01','E00.01.04'],false],
];
```
