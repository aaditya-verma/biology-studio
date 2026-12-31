# Setup guide — run Biology Studio on a second laptop

*(Purpose: §0 = the reviewer's zero-setup start; §0a–§8 = full setup for a collaborator's Windows + NVIDIA laptop, and how two people share the project. Updated: 31 Dec 2026 · Bio · Build · Class packs 2 (§0: make a class pack). Before: 29 Dec 2026 · Bio · Fix · Prof review intake (§0: a changed card comes back, Copy my review). Before: 29 Dec 2026 · Bio · Build · Class packs (§0: class packs, one line). Before: 21 Dec 2026 · Bio · Fix · pre-commit hook (§6a: the pre-commit hook, D-137). Before: 20 Dec 2026 · Bio · Fix · owner answers 19 Dec (§0 + §0a: Drive is view-only for now — renders/ Commenter, research/ Viewer, the rest by link; H1.q4). Before: 15 Dec 2026 · Bio · Fix · R1a end duties (§5 step 6: Playwright's browser not installed on the new laptop; Edge used). Before: 14 Dec 2026 · Bio · Fix · laptop move (§5: new laptop E: Studio home, Python 3.12, Blender 4.5 LTS, PyTorch cu128, conda terms, FFmpeg from a normal window, PowerShell vs Anaconda Prompt). Before: 22 Nov 2026 · Bio · Build · U2 part 2 — §6a: sync.bat lock guard (`--lock-ok`, staged-only commit, D-087) + trouble row. Before: 22 Nov 2026 · Bio · Fix · CI guard — §6a: sync.bat pre-push guard, ci.bat CI status (D-083). Before: 22 Nov 2026 · Bio · Research · X1 Ch 13 — §3 + §5 step 2: private `references\` folder in Studio home that chats stage from (D-069). Before: 21 Nov 2026 · Bio · Build · H2 reviewer mode — §0 Reviewer: start here (D-060, D-061). Before: 17 Nov 2026 · Bio · Build · H1 shared repo — repo live, §6a commit route (D-027).)*

**Reviewing only?** Read **§0** and stop there — nothing to install.

**Who §0a–§8 are for:** a collaborator (first: the Professor, at Level 3) who joins the owner (Aaditya) on one **shared** project (D-025). Same kind of machine: Windows laptop with an NVIDIA GPU.
**Time:** about 1 h 30 min (mostly downloads) + 40 min if you also set up AI video. **Disk:** ≥ 40 GB free (≥ 20 GB without AI video).
**Cost:** free tools only, except your own Claude plan (§1). Nothing paid without the owner's OK (RULES §F).
**Shareable copy:** the owner sends you a Doc made from this page; this markdown is the source of truth — if they differ, this page wins.

---

## 0. Reviewer: start here (no setup, ~5 min)
*For the Professor (Komal Verma) as the human science reviewer (D-060). You need a browser and a free GitHub account — nothing else: no install, no repo, no Claude Project, no book PDF.*

1. **Open the app:** https://aaditya-verma.github.io/biology-studio/#review — on your phone or laptop (Chrome or Edge). On a phone you can keep it: browser menu ⋮ → **Add to Home screen** (or **Install app**).
2. **Take the guided tour** — on the Review page tap **Start** on *New: a guided tour of everything here (~25 min)* (it opens by itself if you have never sent a review). Nine short chapters, each with one thing to try on the real screen and a practice card where nothing is sent. Pause any time; it remembers where you were. In chapter 6 type your GitHub username once so *My feedback* shows your issues; at the end, **Say hello**. The **?** button on every Review page explains that page. The old 3-screen tour is still there (**Short tour**).
3. **Sign in to GitHub once** in the same browser: github.com → **Sign in** (your username `komalverma00500-byte`). The app never asks for your password; GitHub does, on its own page.
4. **Review a card:** Review → **To review** → open the top card → read it → tick what looks right → pick **✓ Looks right**, **✎ Needs a fix** or **? Question** → for ✎ or ? write a short note (a page number or source helps) → **Send on GitHub**. A GitHub page opens with everything filled in → check it → press **Create**. That's it — it isn't sent until you press Create.
5. **Follow it:** **My feedback** shows each thing you sent: *Sent — waiting for Aaditya* → *Being fixed* → *Fixed in app update N* (or *Done*, *Answered*, *No change needed*; tap one to read the reply on GitHub). A fixed card comes back under To review for a last look. On a phone, stay in the browser if GitHub offers its app. **What's new** lists new or changed cards and the team's updates; **All updates** shows the full list in plain words.

**Good to know**
- Your ✓ is the **human science check** for the text you read. When the text or a question changes, the card comes back under To review with a list of what is new. Aaditya decides on each ✎ before anything changes (D-060).
- Feedback on GitHub is **public**. Write as you would on a public page: no patient details, and **don't paste book text or figures** — a chapter and page number is enough (RULES §G).
- Your email address is not in the app or the repo.
- Something general (the app, a screen, an idea)? Review → My feedback → **Send general feedback**.
- **Your devices:** phone, tablet and laptop all work — the same address, no install needed.
- **Drive (links in Aaditya's email):** **renders/** — you can comment (shared with your name); **research/** — you can view (shared with your name); **audio/, assets/, index/, backup/** — anyone with the link can view. The book folder is private (copyright). You can't change files in Drive; that is on purpose for now.

**Send your class a pack (~5 min)**
1. Open https://aaditya-verma.github.io/biology-studio/#packs once. *Class packs* then stays in the menu on that device (phone: **More**).
2. **New pack** → tap the cards, 3D scenes, videos and question sets you want → **Arrange**: put them in order, add a title, a note and a due date. Your own words only: no text or pictures from the book.
3. **Share**: choose whether answers show after each question or at the end, and whether students may explore the full app. Then **Send**, WhatsApp, email or the QR code. **Open as a student** shows what they will see.
4. Students need no sign-in. They do the homework and send you a message with their score on the first try and what they missed. **It is practice, not marks:** the answers are in the app, and the message is not proof.
5. Changing a pack makes a new link. Send that one again. Packs are saved on your device: Settings › **Export backup** keeps a copy.

**If something looks wrong**
| You see | Do this |
|---|---|
| A blank or old page | Pull down to refresh (phone) or press Ctrl + Shift + R (laptop). |
| "GitHub asks us to wait a little" | Normal — GitHub limits how often the app may ask. Your list is still shown; it checks again later by itself. |
| You sent something but it's not in My feedback | Did you press **Create** on GitHub? Then tap **Check for news**. |
| GitHub opens almost empty (often in GitHub's own phone app) | Go back to the app, tap **Copy my review**, then paste into the big box on GitHub. |
| GitHub says "Sign in" | Sign in, then press **Send on GitHub** in the app again — your answers are still there. |

*Later (Level 3), if you want to build too: the rest of this guide, from §0a.*

---

## 0a. How the sharing works (read once)
| Thing | Shared how | Notes |
|---|---|---|
| **Project docs** (plans, rules, status…) | One copy in the private GitHub repo `aaditya-verma/biology-studio`, folder `studio-docs/`; each person's Claude Project reads it via **GitHub → Sync now** | Chats change docs only by a git commit (§6a). |
| **Claude Project** | Each person has their **own** Project "Biology Studio" with the same custom instructions | Sharing one Project needs a Claude Team plan (paid option in D-025). |
| **Code + tool kits** | GitHub repo `biology-studio` (`tools/`, later the app) | Owner adds you as a collaborator. |
| **Media** (renders, audio, research files, index data) | Owner's Google Drive folders: today renders/ **Commenter**, research/ **Viewer**, audio/ assets/ index/ backup/ view by link (owner's choice, 19 Dec 2026, H1.q4). **Before any laptop render setup (§5), the owner upgrades renders/ + backup/ to Editor** | Folder name today: *Embryo Studio* (may be renamed *Biology Studio*). |
| **The book (Langman 14e PDF)** | **Not shared.** Use your own licensed copy, kept private in your own Drive | Copyright (D-005). Only derived data (index, maps) is shared. |
| **Heavy apps + model weights** | Installed on each laptop; never in the repo | Blender, ComfyUI, TTS voices (RULES F4). |
| **Who decides** | The owner logs decisions (DECISIONS) and passes G-Owner | You propose; your chats end with a handoff the owner can act on. |
| **Building** | **One build chat at a time across both people** — take the build lock in STATUS first (RULES I8) | Ideation, Research and Review chats don't need the lock. |

---

## 1. Accounts (10 min)
1. **Google account** — you have one. Tell the owner the address to share Drive folders with.
2. **GitHub** (free): github.com → Sign up. Send the owner your username.
3. **Claude:** claude.ai → sign up. The free plan works for short chats but hits limits quickly on this project's long reads. *Paid suggestion (RULES F2):* Claude Pro, about $20/month (less if paid yearly) — more usage per session; the free alternative is the free plan with shorter, fewer chats.
4. **Hugging Face** (free, optional): only if your GPU can't run the AI video model and you need the online fallback (§5 step 7).

## 2. Accept the invites (5 min, after the owner sends them)
- Drive: the shared folders appear under **Shared with me** → right-click each → **Organize › Add shortcut** → My Drive, so they show in one place.
- GitHub: accept the `biology-studio` collaborator email (github.com/aaditya-verma/biology-studio/invitations).
- GitHub → Settings → Applications → **Claude** → make sure Claude may use `biology-studio` (needed for Project sync and route A in §6a). If your account has no Claude app yet, it is added when you connect GitHub in claude.ai (§4).
- Google Cloud test user: only later, when the app's Drive sync is built (D1). Nothing to do now.

## 3. Your copy of the book (5 min)
Put your own Langman's Medical Embryology 14e PDF in **`<Studio home>\references\book\`** on your laptop (§5 step 2; keep a backup in your private Drive folder `Biology Studio – private/book/` if you like). Never upload it to the shared folders, the repo, or a shared chat. Chats that need it (I1 index, X1 research, C cards) stage it from `references\` once you connect Studio home to the chat in the desktop app (+ → Add folder) — no attaching each time (D-069).

## 4. Claude Project (15 min)
1. Install the **Claude desktop app** for Windows (claude.ai/download) and sign in — chats can then read and write files in your laptop's Studio folder.
2. claude.ai → **Projects → + New Project** → name **Biology Studio**.
3. **Set project instructions:** paste the quoted block from `claude/INSTRUCTIONS.md` §6 (the owner sends it, or copy it from the repo). Don't edit it — both people use the same text.
4. **Add the docs:**
   - claude.ai Settings → Connectors → **GitHub → Connect**. In the Project's knowledge: **+ → GitHub** → repo `aaditya-verma/biology-studio` → tick folder `studio-docs/` only → Add. **Press Sync now before every new chat** (it does not update by itself).
   - Don't upload docs by hand — an uploaded copy goes stale and confuses chats.
5. In the desktop app, connect your Studio folder (§5 step 2) when a chat asks for it.

## 5. Laptop setup (≈ 1 h; Windows, NVIDIA)
Use **Anaconda Prompt** (or Miniconda Prompt) for the project commands (`conda`, `python`, `git`, `sync.bat`) — it is the old Windows command line. System checks written as PowerShell (`Get-PhysicalDisk`, `Get-WinEvent`, `Get-Volume`) go in **Windows PowerShell**, as administrator. After installing anything with `winget`, close and reopen the window (new tools only show up in a new one). *(Updated 14 Dec 2026, `Bio · Fix · laptop move`: set up on an RTX 5060 laptop.)*

1. **Check the GPU.** Run `nvidia-smi`. Note the GPU name, driver version and memory (VRAM). Update the driver if it is old: NVIDIA app → Drivers → **Studio Driver** (more stable for Blender than Game Ready).
2. **Make your Studio home.** Any drive works. Pick a healthy SSD with ≥ 50 GB free (check it first: `Get-PhysicalDisk` Healthy **and** `Get-PhysicalDisk | Get-StorageReliabilityCounter` ReadErrorsUncorrected 0 (blank = not reported: check the System log for disk event 7 instead) — Healthy alone missed a failing disk, D-110 d). Owner uses `E:\Projects\biology_studio` on the new laptop (14 Dec 2026; was `D:\Projects\biology_studio` on the old one, whose D: failed). Inside it:
   ```
   tools\     kits and scripts (from the repo)
   apps\      Blender portable (optional), ComfyUI — never in the repo
   models\    voices, AI weights — laptop only
   repo\      the biology-studio repo clone
   references\  your private source files chats stage from — never in the repo (D-069)
   ```
   **`references\` layout** (one place, so connecting Studio home to a chat covers every file it needs): `book\` — your Langman 14e PDF (`langman-14e.pdf`); `nmc\` — `UG-Curriculum-Vol-I.pdf`, `-Vol-II.pdf`, `-Vol-III.pdf` (from nmc.org.in) and the 2024 MGMUHS reprint if you have it; `papers\` — full-text PDFs you download for a chat (name them by registry id, e.g. `R05en.pdf`); `misc\` — anything else a prompt asks for. It sits beside `repo\`, not inside it, so it can never be committed (RULES G1, I8 (5)). The folder's own `README.md` lists what belongs there.
   Wherever a doc says `D:\Projects\biology_studio`, use your own Studio home.
3. **Install the tools** (one line each; add `--exact --accept-package-agreements --accept-source-agreements` to skip prompts). Run them in a **normal** (not administrator) window — FFmpeg installs per-user and winget refuses that from an administrator window:
   - Python: `winget install Anaconda.Miniconda3` (skip if Anaconda is installed)
   - Git: `winget install Git.Git`
   - ffmpeg: `winget install Gyan.FFmpeg`
   - Node.js: `winget install OpenJS.NodeJS.LTS`
   - eSpeak NG (voice helper): `winget install eSpeak-NG.eSpeak-NG`
   - Blender **4.5 LTS** (the project's version; RTX 50 cards need 4.4+): `winget install --id BlenderFoundation.Blender.LTS.4.5 --exact` — not plain `BlenderFoundation.Blender`, which is the newest (5.x)
4. **Python environment** (≈ 10 min, ~3 GB):
   ```
   conda create -n bio python=3.12 -y
   conda activate bio
   pip install pillow numpy
   pip install torch --index-url https://download.pytorch.org/whl/cu128
   pip install soundfile kokoro piper-tts
   ```
   **Python 3.12, not 3.11:** the repo's tools use 3.12 f-strings (CI runs 3.12); on 3.11 `tools\tracker\check.py` fails with *f-string: unmatched '('*. A fresh Miniconda first asks you to accept its channel terms (*CondaToSNonInteractiveError*): run the three `conda tos accept --override-channels --channel …` lines it prints, then `conda create` again. **PyTorch:** `cu128` is needed for RTX 50 cards (cu124 builds don't run on them); torch, soundfile and the voices are only needed from the voice/render steps (R1) — `pillow numpy` is enough for `sync.bat`, the checks and LD1.
5. **Get the repo.** `cd <Studio home>\repo` → `git clone https://github.com/aaditya-verma/biology-studio.git` (a browser window asks you to sign in to GitHub once). Kits are then in `repo\biology-studio\tools\` — e.g. `tools\m1-bakeoff`. Run `sync.bat` in that folder to pull the latest.
6. **Check everything works** (`conda activate bio`, then `cd` into the kit folder):
   - `ffmpeg -hide_banner -encoders | findstr nvenc` → must list `h264_nvenc`.
   - `python bakeoff.py hw` → writes `out\hw.json` (GPU, VRAM, CPU, RAM, Blender, ffmpeg). Any "MISSING" → see §8.
   - `python bakeoff.py quick` → ~5 min test render of every method (every 12th frame).
   - Blender → Edit › Preferences › System › Cycles Render Devices → **OptiX** lists your GPU. Or from the prompt: `"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe" -b --python-expr "import bpy;p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='OPTIX';p.get_devices();print('DEVICES',[(d.name,d.type) for d in p.devices])"` → your GPU with `OPTIX`.
   - `python -X utf8 tools\tracker\check.py` in the repo → `PASS`. If your Studio home has a `handoff\` folder, it also prints `W-queue` warnings for old handoffs (W5b part 1) — expected.
   - Windows' `Win32_VideoController` reports at most 4 GB VRAM; trust `nvidia-smi`.
   - **Playwright's own browser** (animatic record + layout checks): the new laptop has none installed (R1a, 15 Dec 2026); R1a recorded the animatic with the installed Microsoft Edge instead. To use Playwright's Chromium, run `npx playwright install chromium` once in `tools\m1-bakeoff\B_three\` (the folder whose `node_modules` the animatic scripts load); until then, point the record at the installed Edge as R1a did.
7. **Optional — AI video (≈ 40 min, ~16 GB):** follow the kit's `C_ai\README.md`; put ComfyUI in `<Studio home>\apps\ComfyUI`. Needs about 8 GB VRAM; if it runs out of memory, use the free Hugging Face fallback described there.
8. **Report back:** send `out\hw.json` to the owner (or open a chat, step 9). It goes into `build/pipeline-reference.md` as **Laptop 2**; owner check **T5** is then done.
9. **First chat:** in your Project, start `Bio · Review · Laptop 2 setup` and say: *"Read claude/STATUS.md and build/setup-guide.md. My laptop setup is done — read out\hw.json from my Studio folder, record it as Laptop 2 in build/pipeline-reference.md, tick T5, and tell me what I can work on."*

## 6. Working together (every day)
- **Before a chat:** double-click `sync.bat` in your clone (pulls code) · **Sync now** in the Project (docs) · read STATUS (what's next, who holds the build lock).
- **Chat names:** `Bio · <Type> · <Step>` as usual. One step per chat.
- **Build chats:** take the lock first (RULES I8): the chat writes `Build lock: <your name> · <chat name> · <date, time IST>` in STATUS; it releases it at the end. Lock held by the other person → don't build; do Ideation/Research/Review instead.
- **Code and docs:** pull before, commit + push after — by route A or B below. Never commit `out\`, `apps\`, `models\` or anything from the book (`.gitignore` blocks the usual ones).
- **End of chat:** the usual end-of-chat duties (INSTRUCTIONS §4); log lines say who (`· by Prof` / `· by Aaditya`).
- **Decisions:** your chat may propose a D-entry marked *proposed*; the owner confirms it.

### 6a. How a chat commits doc changes (RULES I8, D-027)
Docs exist **only** in `studio-docs/` of the repo. Project knowledge is a read-only mirror. A chat never changes a doc by uploading it or writing it into Project knowledge.

**Route A — chat pushes itself (default).** Works in any chat whose Claude account can use the repo (Claude GitHub app has `biology-studio` ticked).
1. Chat attaches the repo (`aaditya-verma/biology-studio`, push access) and makes a shallow clone in its own workspace, then turns the pre-commit hook on there: `git config core.hooksPath tools/hooks` (below).
2. It edits `studio-docs/<path>` in the clone (the same paths as in Project knowledge).
3. `git pull --rebase`, then one commit to `main`: `<step>: <what changed> · by <name>` (e.g. `K1: concept map rows Ch 5 · by Aaditya`), then push. Never force-push. On a conflict, keep both people's lines and say so.
4. Tells you: **press Sync now**. The next chat then sees the change.

**Route B — via your laptop clone (if A can't attach the repo).** Needs the desktop app with your Studio home connected.
1. You double-click `sync.bat` in `<Studio home>\repo\biology-studio` (pull).
2. Chat writes the changed files into `repo\biology-studio\studio-docs\…` on your laptop.
3. You run `sync.bat "K1: concept map rows · by Aaditya"` (commit + push) — the chat gives the exact line — then **Sync now**. If the chat gave a `git add` line too, run that first; `sync.bat` still guards the push.

**No route (e.g. phone only).** End with a **handoff note** (templates §10); the next chat with a route applies it.

**The guard (D-083).** Before it commits, `sync.bat "message"` rebuilds `content\E\sources.json` (`card-check --write-sources`) and runs **card-check, scene-check, the tracker check** (`steps.json`) **and lesson-check**, each with its `--selftest` — the fast checks CI runs; after the pull it rebuilds sources.json again (committing it if the other person's lines changed it) and re-runs them on the merged files. CI alone still runs parity, the map build, stills and layout-check. Any error → it stops and **nothing is pushed** (after the pull: your commit stays on the laptop, unpushed). Fix it or ask a chat, then run the same line again. These are the checks CI fails on most (a stale `sources.json` failed pushes on 21 and 22 Nov), so a red CI run should now be rare. Python must be installed (§5).

**The lock guard (D-087).** While STATUS § Lock shows the build lock held, `sync.bat "message"` never sweeps changed **app files** (`src\ index.html sw.js assets\ tools\`) that nobody staged into your commit — the X1 Ch 20 commit `10b13d5` once published U2's unfinished v18 that way. If such files are in your clone: with a chat's `git add` line run first, only the staged files are committed (the app files stay in your folder, listed, untouched); with nothing staged, it **stops** and commits nothing. The chat that **holds** the lock ends its sync line with **`--lock-ok`** (`sync.bat "U2: … · by Aaditya" --lock-ok`). Code: `tools\ci\lock_guard.py` (+ `--selftest`, also in the guard and CI). The pull is now `git pull --rebase --autostash`, so the left-out files survive it.

**The pre-commit hook (D-137).** Every `git commit` that includes `DECISIONS.md`, a card (`content/<book>/cards/`), `steps.json` or the generated `sources.json` / `source-index.md` first runs `card-check --write-sources`, card-check and the progress-map check on **what is being committed**, and puts the rebuilt `sources.json` + `source-index.md` into that commit. A failed check stops the commit and says why; your files stay as they were. Other commits pass at once. It takes a few seconds, more while the laptop renders.
- **Turn it on, once per clone:** any `sync.bat` run that finishes the pull or reaches the guard does it. In a clone where nobody runs `sync.bat` (a chat's fresh clone, cloud): `git config core.hooksPath tools/hooks`. Check: `git config core.hooksPath` prints `tools/hooks`.
- **It does not replace the guard or the full local checks (I12).** Git skips it in a rebase, cherry-pick, revert or a merge without conflicts, and it does not start for a registry, `source-notes.json`, dossier, lesson, index-term or `THIRD_PARTY.md` edit, which can also make `sources.json` stale: there, still run `sync.bat --check` (route A: `card-check --write-sources`) before the push. Never use `git commit --no-verify`.
- `git commit -- <paths>` stops once and prints the generated files to add to the same line.
- Code: `tools/hooks/pre-commit` → `tools/hooks/pre_commit.py` (`--dry-run --debug --selftest --only`; the selftest also runs in CI). What starts it: `TRIGGERS` in that file.

`sync.bat` also takes `--check` (run the guard only — it rebuilds sources.json; commits and pushes nothing) and `--dry-run` (shows what would be committed, changes nothing).

**CI status — `ci.bat`.** Double-click it in the clone (needs the GitHub CLI signed in: `winget install GitHub.cli`, then `gh auth login`). It lists the **last 5 runs** of the automatic checks and, for the newest red one, the **failing step and its error lines** (from `gh run view --log-failed`, cut at the error), and writes it all to `out\ci-status.txt` — paste that file into a chat to get a red run fixed. `ci.bat --preview` = runs only (fast) · `--only <run id>` = one run · `--dry-run` = show the `gh` commands · `--debug` = print each call. Tool: `tools\ci\status.py`.

## 7. What never to do
- Share the book PDF, book sentences, figures or page photos anywhere shared (RULES §G).
- Put NC/ND sources or Z-Anatomy meshes in the repo or app (RULES G4–G5).
- Renumber or reuse an id (RULES A2).
- Build while the other person holds the build lock.

## 8. Troubleshooting
| Problem | Fix |
|---|---|
| `'xyz' is not recognized` after a winget install | Close and reopen the prompt. Still missing → reinstall and tick "Add to PATH". |
| `bakeoff.py hw` says Blender MISSING | Install to `C:\Program Files\Blender Foundation\…`, or put the portable folder in `<Studio home>\apps\blender-…\`. |
| No `h264_nvenc` | Update the NVIDIA driver; check `nvidia-smi` works. The kit falls back to x264 (slower, same quality). |
| OptiX not listed in Blender | Update to the Studio Driver; older (GTX) cards use CUDA — the kit falls back automatically. |
| `torch` says CUDA not available | `pip uninstall torch -y` then the `cu128` install line again (§5 step 4, in the `bio` env; cu128 is needed on RTX 50 cards). |
| three.js step fails on first run | It installs three.js + Playwright itself; run `npx playwright install chromium` in `B_three\` if asked. |
| Out of GPU memory (AI video) | Close games/Chrome; use the online fallback in `C_ai\README.md`. |
| Claude can't see my files | Open the chat in the desktop app on this laptop and connect the Studio folder. |
| Project docs look old | Press **Sync now** in Project knowledge. Still old → the change wasn't pushed: check the repo's commits on github.com. |
| `sync.bat` says *Stopped: a check failed* | Nothing was pushed. Read the `FAILED:` line above it (the failing check's output is also in `out\sync-check.txt`; after the pull, run the same line once more first — it rebuilds sources.json); ask a chat (route B) to fix it, then run the same `sync.bat "message"` line again. |
| `ci.bat` says *gh (GitHub CLI) not found* | Install it: `winget install GitHub.cli`, then `gh auth login`. Already installed → `ci.bat` also looks in `C:\Program Files\GitHub CLI\`; still missing → close and reopen the window (an old window keeps the old PATH). |
| `sync.bat` says *Stopped by the lock guard* | The build lock is held and app files changed in your clone that nobody staged. They belong to the chat holding the lock: if your sync line came from that chat, add `--lock-ok`; otherwise run your chat's `git add` line first, then the same `sync.bat` line (only staged files go in). |
| `sync.bat` says pull failed | You have local edits that clash. Don't delete anything; open a chat with route B and ask it to merge. |
| Chat can't attach the repo (route A) | GitHub → Settings → Applications → Claude → Configure → tick `biology-studio`. Meanwhile use route B. |
