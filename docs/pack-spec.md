# Class pack spec (CPA)

*(Purpose: the format of a class pack link, what the app does with one, and what is never stored. Owner doc for `src/js/27-packs.js` and `src/js/28-homework.js`. Plan: Studio home `handoff/class-packs/README.md`. Updated: 31 Dec 2026 · Bio · Build · Class packs 2 (Part 2: homework run, send back; packs open for everyone, D-189). Written 26 Dec 2026 · Bio · Build · Class packs · by Aaditya.)*

A class pack is a list of app items a teacher picked and put in order. **The link holds the whole pack.** No server, no account. Since app v77 packs open for everyone (`CONFIG.packs.live`); a teacher opens `#packs` once and *Class packs* then stays in the menu on that device.

## 1. The link
`https://aaditya-verma.github.io/biology-studio/#pack=1.<base64url of UTF-8 JSON>`

- `1` is the format version. **A format that has shipped opens for good.** A change that an old reader would misread gets `2.`.
- base64url: `A–Z a–z 0–9 - _`, no `=`.
- The part after `#` is not sent to the web server. Anyone with the link can read it, so nothing private goes in.
- A link made in testing mode has `?test=1` before the `#`, so it opens in testing mode too.

| Key | Meaning | Limit |
|---|---|---|
| `t` | title | 80 characters |
| `n` | note to the class | 400 |
| `i` | items, in order (below) | 20, of which 3 web links |
| `h.q` | homework questions, `<card id>#<question id>` | 10 |
| `h.d` | due date, `YYYY-MM-DD` | a real date |
| `o.g` | 1 = show the guide | default 1 |
| `o.a` | 1 = show the answer after each question, 0 = at the end | default 0 |
| `o.r` | 1 = may explore the full app | default 1 |

| Item | Meaning | Limit |
|---|---|---|
| `c:E05.02.01` | card | reviewed or shipped |
| `s:sc-E05.02.01@17` | 3D scene, opens at day 17 (`@day` optional) | in the scene index, day inside its range |
| `v:S1E01.general` | episode and version | published |
| `l:https://…\|Label` | web link; a `\|` inside the address is written `%7C` | address 300, label 60 |
| `m:text` | short note between items | 200 |
| `h` | where the homework sits | once, needs `h.q` |

Whole link: **1,800 characters** when made (`CONFIG.packs.maxLink`); the reader accepts a code up to 4,096, so a lower limit later never breaks an old link. QR code: up to 900. Only ids travel, never card text, so a corrected card is corrected in every pack already sent.

## 2. Reading (a link is untrusted)
1. Too long, not base64url, bad UTF-8, bad JSON or not an object → a plain page: *This link is broken*. An unknown version → *This link needs a newer version of the app*.
2. Only the keys above are read, one by one. Anything else is ignored.
3. An item that is unknown, malformed, repeated, past a limit, a draft, unpublished or missing from the index is dropped, and the page says *1 item is not available*. If nothing is left, it says so.
4. Text is trimmed of control and text-direction characters (joiners stay: Hindi and emoji need them), then **always escaped**. No HTML, no automatic links. Text over its limit is dropped, not cut.
5. Web links: `https` only, no user name or password in them. The full site name is shown and the student confirms before leaving. They open with `noopener noreferrer`.
6. If the app's own lists can't be loaded, the page says *Could not load* with *Try again*. That is never counted as a missing item.
7. The header always says *Class pack · made with Biology Studio*; the note is labelled *Note from the person who sent this link*. There is no name field.

## 3. Addresses
| Address | Screen |
|---|---|
| `#packs` · `#packs=find&p=<id>` · `=arrange` · `=share` | maker (testing mode: *Class packs* in the menu; on upright screens Share shows message and send, then the QR code) |
| `#pack=<code>` · `&v=guide` · `&at=<n>` | pack home · guide · step n when it is a note, a web link or the homework |
| `#card=…&pk=<key>.<n>` (also `#scene`, `#ep`) | item n inside the pack: pack bar in the top bar |

`key` is a short hash of the code; the code itself is looked up on the device. An unknown key, or a step that does not match the item, opens the item as usual, without the bar. *Next* replaces the address, so Back always returns to the pack.

**Exploring off** hides the menu, search and links to other pages while a pack item is open, and keeps Back in the pack. It is a tidy view, not a lock: the app is public.

## 4. What is stored
| What | Where |
|---|---|
| Packs you make | `state.packs` on your device, in the backup; newest change wins per pack, a deleted pack stays deleted |
| A pack you opened: its code, which steps you opened | this device only: `localStorage` key `biostudio.pack`, never in `state`, the backup or a request. Removed after the due date, or after 60 days |
| The same, opened after the due date or in testing mode | `sessionStorage`, gone when the tab closes |

**Never:** a pack link in `state.last.route`, the save log, the debug overlay or the offline cache (`sw.js` keeps a page without its `#` part); a note's text in the debug overlay. The student's name or roll number is never stored or logged anywhere (§4a).

Reading a card inside a pack counts as reading it (status, Remember deck), as anywhere in the app. The homework run changes no status, deck, recall number or saved answer.

## 4a. Homework (Part 2, `src/js/28-homework.js`)
- **Run:** the pack's homework step asks the cards' own questions by id, one at a time, with the card's own Check engine (`18-learn.js`: `lnHere`, `lnCk`; a question is a small copy of its card, `hw: true`). A 3D question uses the viewer's own **Check mode** (D-168): the dock stays, chips name no answer, 3D beside the question or pinned above it. No separate quiz mode. The card's title is not shown beside its question.
- **Answers:** `o.a` 1 = after each question. 0 = at the end: tap to choose, change your mind, then *Save and go on*; nothing says right or wrong until the result page. There the answers are folded, so a missed question can be tried again first.
- **Score:** the first try counts. A second try is only shown on the page.
- **After the due date** homework still opens. The first page and the message both say so.
- **Send back:** the student's tap builds the message (pack title, name if typed, score on the first try, missed questions with their card's title, time finished) and opens WhatsApp or email, or copies it. The app never sends it by itself and never sees who gets it.

| Homework data | Where | Until |
|---|---|---|
| Right or missed per question, the option picked, time finished | field `h` of the pack's entry in `localStorage` | the student taps WhatsApp, email or copy (the page keeps the result until it is closed, and says so), or the due date passes |
| The same after the due date, or in testing mode | memory only (never `sessionStorage`) | the page is closed |
| That it was sent, and when (no score) | field `z` of the same entry, so a second tab does not write sent answers back | the entry is removed |
| Second tries | memory only | the page is closed |
| Name or roll number | the text field only | the page is left |

None of it is ever in `state`, a backup, IndexedDB, the cache, the address, a log, the debug overlay or a request. The layout check's flow `homework` looks in all of these.

## 5. Settings, words, tests
- `CONFIG.packs` (limits, minutes, `live`, `homework`), `STR.pk` (all words; homework `STR.pk.hw`), `.pk-*` and `.hw-*` in `app.css`.
- `?debug=packs`: format version, link length, items kept and dropped, the reason. Never the note or a name.
- Testing: `?test=1&fixture=pack` (sample packs, one missing id) and `&fixture=pack-bad`; data in `tools/layout-check/fixtures/packs.json`; the links `hw` and `hwnow` hold every kind of question. In testing mode `hwDemo('<card>#<q>' | 'done' | 'again')` jumps to a state.
- QR: `lib/qrcode-generator-1.4.4/` (MIT), loaded on the Share screen only. No online service.
