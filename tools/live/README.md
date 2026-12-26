# tools/live — live progress page for every build job (D-089, RULES I9)

*(Purpose: how a chat shows the owner a long job as it runs. Updated: 26 Dec 2026 · Bio · Build · GPU night queue (GNQ: the *GPU lane* panel). Before: 25 Dec 2026 · Bio · Build · Ticker Cowork lane (TCL: the *Cowork lane* panel). Before: 20 Dec 2026 · Bio · Fix · ticker app timeline (LTT: the *On the app — by day* panel). Before: 17 Dec 2026 · Bio · Build · RQ render queue (hub link). Before: 22 Nov 2026 · Bio · Fix · split-screen test badge (U2F) — new; G-Eng round 2 fixes.)*

Every build job that takes more than about a minute runs through `live.py`: layout-check (full, `--preview`, `--only`, the selftest), stills, renders, `sync.bat --check`, and any long script. The chat opens the hub in the Claude app's browser pane **before** it waits, so the owner can watch the job instead of a silent terminal.

## Use
```
python tools/live/live.py --serve                     # the hub: http://localhost:8799/index.html
python tools/live/live.py "U2F layout-check full" --shots out/layout-check/shots -- python tools/layout-check/check.py
python tools/live/live.py "U2F guard" -- sync.bat --check
python tools/live/live.py "M1 render" --attach out/render.log --shots out/renders    # a job that is already running
python tools/live/live.py --selftest
```
- **Hub** (`index.html`): every run with its state, start time, elapsed time and screenshot count. It refreshes every 5 s while any run is going. **Run page** (`run-<name>.html`): state, the command, elapsed time, exit code, the last 80 lines of output and the newest 12 screenshots.
- `NAME` starts with the step id (`U2F layout-check full`). Running the same name again replaces that run.
- **Run mode** (`-- <command>`): the command runs in the repo root. The tool exits with the command's exit code, and a command that can't start gives exit 127 and a FAIL page. A `.bat` runs directly (`-- sync.bat --check`). **Never pass `cmd /c` from Git Bash**: Git Bash rewrites `/c` to `C:/`, and cmd then opens a shell instead of the batch file. The tool refuses that form.
- **Attach mode** (`--attach LOG`): the run is done once the log has content and has not grown for `--idle` seconds (default 60). It is FAIL when a line starts with `FAIL`, `FAILED`, `[sync] FAILED` or a Python `Traceback`.
- Relative `--shots` and `--attach` paths are read from the folder you start the tool in.
- The hub links the Dispatcher queue (`dispatch.html`) and the render queue with its morning summary (`render-queue.html`, RQ; `tools/render-queue/README.md`) when those pages exist.
- The status page (8802) shows the **GPU lane** panel first: state, switch, health, work, pauses, morning summary (`tools/gpu-night/panel.py`, joined in `progress.py`; GNQ, D-170).
- Pages go to `out/live/` (gitignored). Screenshots are copied into `out/live/shots/<name>/`, so they can live anywhere. Delete `out/live/` to clear the hub.
- In the Claude desktop app, the local (gitignored) `.claude/launch.json` holds a config named **`live`**: `python tools/live/live.py --serve --port 8799`. The chat opens it with `preview_start {name: "live"}`, and adds the config first if it is missing.
- RULES I5's `--debug` / `--dry-run` / `--only` / `--preview` don't apply: this tool only wraps other jobs.

## On the app — by day (LTT)
The hub opens with a panel: one row per day — the date, what you will see in the app, the steps that bring it, and its state: ✅ shipped · 🟡 in progress · ⏳ planned · 🔴 slipped (with the new date). The same panel is its own page, `out/live/app-timeline.html` (phone-first; one card per row on a phone, four columns from 720 px).
- **Rows** are hand-edited in `studio-docs/build/app-timeline.json` (Desk-owned): `date`, optional `until` (a range) and `label` (a rough date such as *~early Jan*), `what` (plain words), `steps` (step ids; `[]` = nothing new). For a row that is one part of a bigger step (the Short is published while R1b still renders the Lesson), Desk adds `"shipped": "<date>"`.
- **States are never stored.** `tools/live/timeline.py` works them out from `steps.json` (done or owner check = shipped) and the W2 scheduler (`tools/tracker/check.py --next --json`): a step dated later than its row, a step the scheduler marks slipped, or a past day that has not shipped → 🔴. The hub works them out again at most once a minute (`--serve` redraws the hub every 60 s, so it stays current with no run going). If the scheduler can't be read, the panel says so and states come from status alone.
- `python tools/live/timeline.py` (writes the page and prints the rows) · `--dry-run` · `--debug` · `--only <step or date>` · `--today YYYY-MM-DD` · `--check` (the data file; CI) · `--selftest` · `--page-check [--shots DIR]` (every layout-check size, light + dark, 100/125/200 % text, debug on and off; Chromium with `--disable-gpu`). Page debug: `?debug=timeline` (or `?debug=1`) shows why each row has its state and logs the data as `[timeline]`.
- The whole-studio status ticker (`out/live/status-ticker.html`, a local file outside the repo) can show the same panel: `import` `tools/live/timeline.py` from origin/main's docs root and put `timeline.hub_panel()` in its page.

## How far along (PCT)
A panel for the status page (8802): one % for all the work, then Season / Infra → lane → step type → step, plus *Your inputs*. Nothing is typed by hand.
- **Code** `tools/live/progress.py` · **weights** `studio-docs/build/progress-weights.json` (hours per step type, each with its why; a step's own `est` wins; a render night counts as 2 h) · **data** `steps.json`, `curriculum/roadmap.md`, `content/E` (counts only, a cross-check).
- **A step's %:** done, or built and waiting for your check = 100 (the check is its own step). Not started = 0. Started = (finished parts + the open part) ÷ parts; the open part is its live sub-steps (4 of 8 = half), else half. A started step with nothing to go on = 50. Never above 90 until it is closed. A run by another chat type (research on a build row) is not a part. A finished Cowork draft that waits for its commit counts as started (at least 50), never closed; one with no step row starts that season's planned card batches instead.
- **Planned:** roadmap work with no step yet counts at the default weights and is marked planned. It disappears as rows are added; a new cards row finds its season by "Ch N" in its title.
- **Last 7 days:** hours of steps and checks closed in the window ÷ all hours. Answered questions carry no date, so they are left out.
- `--dry-run` · `--debug` · `--only <id>` · `--json` · `--today` · `--check` · `--selftest` · `--page-check [--scheme light|dark] [--page FILE]`. Page debug: `?debug=progress` (why each step has its %).
- **On the status page:** `status_refresh.py` lives outside git (`repo\biology-studio\out\live`). `python tools/live/progress.py --hook <that file>` adds the panel once (`--dry-run` first; the old file is kept as `.before-progress.bak`), then restart the 8802 task. After that, code, weights and data follow GitHub main; no further edits there.

## Cowork lane (TCL)
A panel for the status page (8802), above *How far along*, with a jump line at the top. Cowork chats run in the Claude app and only write to Studio home `handoff\<step>\`, so the panel reads the file times there. **Read-only:** it never writes to `handoff\`.
- **Rows:** each folder with a file changed in the last 24 h: step id, newest file and its time, files changed in the last hour, its status in `steps.json` (or "not in the step list yet"). Loose files in `handoff\` are not listed.
- **State** (first match wins): **working** = a file changed < 30 min ago (unless the README is finished, or says *Committed*, and was written last) · **committed** = the README starts with *Committed*, or its step is closed · **done — waiting for commit** = the README has a heading that starts with *Paste*, *Next* or *End* with a paste-in under it (a `>` quote or a code block), and it does not say it is half way (*8 of 15* in the title, or the next prompt is *chat 2 of 2*) · **quiet Nm** = the rest. A chat that is thinking writes nothing, so quiet does not mean stopped.
- **Step id:** the folder name (`cb3` → CB3, `s1e04` → S1E04P, `x1-ch02` → X1.02), else the ids that open the README title (`# C3B + C3C — …`). Exact ids only.
- **For Cowork chats:** start the README title with the step id, write *N of M* while cards are missing, and put the commit prompt under *Paste into the lock-lane chat*.
- `python tools/live/cowork.py` · `--dry-run` · `--debug` (why each row has its state) · `--only <folder>` · `--json` · `--home DIR` · `--selftest` · `--page-check [--shots DIR]`. Page debug: `?debug=cowork`.
- **On the status page:** `progress.py` hands the panel over with its own, so nothing outside git changes; code follows GitHub main.

## EDIT
`WINDOW_H`, `WORKING_MIN`, `SETTLE_MIN`, `WORDS` and `SKIP` at the top of `cowork.py`; `REFRESH`, `TAIL`, `SHOTS`, `TICK` and `IDLE` at the top of `live.py`; `SHIPPED`, `CACHE_S` and `STATES` at the top of `timeline.py`; the rows in `studio-docs/build/app-timeline.json`.
