# tools/dispatch — the dispatcher tick (W5, D-099, D-101)

*(Purpose: what `desk.py` does each hour, the files it reads and writes for Desk and the job queue, and the scheduled task's prompt. Updated: 13 Dec 2026 · Bio · Build · W5b job queue — the job queue (`dispatch.py`), desk.json schema 2, owner controls, Part 2 to-do (D-116). Before: 24 Nov 2026 · Bio · Build · W5 dispatcher — new.)*

One scheduled task, `Bio · Dispatcher`, runs `desk.py --tick` every hour. It reports, commits owner answers and runs the **job queue** (W5b, below). In Part 1 the queue *hands* a job to you instead of launching it (RULES I10).

## Use
```
python tools/dispatch/desk.py --preview           # text board, changes nothing
python tools/dispatch/desk.py --only checks       # one section as JSON, changes nothing
python tools/dispatch/desk.py --tick --dry-run    # what a tick would do; no fetch, nothing written
python tools/dispatch/desk.py --tick              # from the dispatcher clone only
python tools/dispatch/desk.py --selftest          # temporary repos, no network (also in CI)
python tools/dispatch/desk.py --tick --poke       # W5b: a poke (a job ended) — a second one within 5 min only logs
python tools/dispatch/dispatch.py --check         # W5b: validate queue.json + commands, print the board; writes nothing (--only ID: one row)
python tools/dispatch/dispatch.py --preview       # W5b: the same as --check (RULES I5)
python tools/dispatch/dispatch.py --run-now R1F --dry-run   # W5b: any control flag + --dry-run checks the command and writes nothing
python tools/dispatch/dispatch.py --selftest      # W5b: queue rules + files + the local server (also in CI)
python tools/dispatch/dispatch.py --page-check    # W5b: the queue page at every layout-check size, light/dark, 100/125/200 % (CI)
```
Exit 0 = tick done (a failing check is a row, not an error) · 1 = could not publish or commit · 2 = tick could not run. `NOTIFY: ` lines are for the owner, each printed once.

## Where it runs
- **Dispatcher clone:** `<Studio home>\dispatch\clone`, always at `origin/main` and clean. Never edit in it. It is separate so the tick never moves the laptop clone's branch or files.
- **Laptop clone:** `<Studio home>\repo\biology-studio`. The tick fetches in it, reads its git state, and commits Desk answers there.
- Set up once: `git clone https://github.com/aaditya-verma/biology-studio.git <Studio home>\dispatch\clone`

## The snapshot: `out\desk.json`, then `build/desk.json` on branch `desk-data`
**Read `<Studio home>\repo\biology-studio\out\desk.json` first** (untracked, rewritten every tick, same content). Missing or over 6 h old → read the branch.

Desk (and W6's Desk tab) read it at `https://raw.githubusercontent.com/aaditya-verma/biology-studio/desk-data/build/desk.json`. The branch holds only this file; a push to it runs no CI and never touches `main`.
- Published when the content changes, or after 5 h. **Over 6 h since `generated_at` = stale.** `generated_at` and `age_h` alone never count as a change.
- **Public:** ids, states and counts. No answer text, local paths or task descriptions.
- **Schema 2** (W5b, D-116) = schema 1 + `queue` (below); readers (the Desk tab) accept 1 and 2.
- Schema 1: `generated_at` (IST) · `stale_after_h` · `source` (main commit) · `now` · `lock` · `next` (5, with dates) · `inputs` (ranked; the question text is in steps.json under the same id) · `running` · `slips` · `ci` · `checks` (`id`, `state` pass/warn/fail/unknown, `detail`) · `pipeline` (`steps`, `handoffs`, `code_queue`, `scheduled`, `reasons`) · `answers` (`id`, `state`, `reason`) · `reasons`.
- A section that can't be read is `null`, with the cause in `reasons`. Scheduled tasks' on/off state is in no readable file, so `enabled` is always `null`.

## Desk answers — Studio home `handoff\desk-answers.json`
Desk writes it; the tick only reads it.
```json
{"schema": 1, "answers": [{"id": "U3b.q1", "answer": "one line", "by": "Aaditya", "at": "2026-11-24 17:00"}]}
```
- Committed only when the input is open and not the professor's, `by` is the owner, and the id isn't queued twice with different answers — and the lock is free, the laptop clone is clean, on `main` and equal to `origin/main`. Otherwise it stays `queued` (with the reason) or is `bad`.
- The commit holds `steps.json` only, with only those inputs changed. **Never pushed:** the owner gets the `sync.bat` line. The file is checked in memory first (the same rules as `check.py --write`), and the commit is made from exactly those bytes on exactly the HEAD that was checked; if anything moved, the tick undoes its own edit and tries again next hour. Git hooks do not run on it.
- States: `queued` · `committed` (waiting for sync.bat) · `bad`. Once on `origin/main` it leaves the list. Desk may then delete its line.

## The scheduled task (owner creates it: W5.q1)
Name `Bio · Dispatcher`, hourly, on this laptop. Prompt:
> Run one dispatcher tick for Biology Studio. Unattended: never ask questions, never push to main, never edit files yourself, never create, edit or delete scheduled tasks. Studio home = `D:\Projects\biology_studio`.
> 1. `git -C D:\Projects\biology_studio\dispatch\clone pull --ff-only` (if it fails, carry on: the tick reports it).
> 2. `python -X utf8 D:\Projects\biology_studio\dispatch\clone\tools\dispatch\desk.py --tick`
> 3. For each output line starting `NOTIFY: `, send me one push notification with that text. No such line = no notification.
> 4. If step 2 printed nothing at all, a Python traceback, or Python could not start it, send me one notification saying so. Otherwise send nothing else. Do not repair anything.
> 5. Reply with the tick's first line and stop.

## The job queue (W5b, D-116) — Studio home `handoff\queue.json`
What leaves the laptop (desk.json `queue`) is checked field by field: an id that isn't a plain id, or a kind / lane / status outside the lists, goes out as `?`, handoff names only as plain folder names, times only as times, command-log reasons only in the tick's own wording, and queue.json errors go out only as a count — the laptop page and `--check` show them in full. Add or change rows by hand **between ticks** (a tick that finds the file changed under it saves nothing and tries again next hour). A row with an odd shape is a `W-queue` warning in `check.py` and stops the queue (nothing starts) until it's fixed — it never stops `sync.bat`.

**Jobs are rows, never scheduled tasks** (RULES I10). The tick is the only writer; it runs before the snapshot is built, from the dispatcher clone, and only when that clone is at `origin/main` and clean. Design: Studio home `handoff\w5-commit-queue\README.md` items 1–11.
```json
{"schema": 1, "rows": [{"id": "P1b.commit", "title": "S1E01 ② commit", "kind": "commit", "step": "P1", "handoff": "p1b-s1e01",
  "prompt": "Ready prompt — …", "chat": "Bio · Episode · …", "needs": ["P1"], "lane": "lock", "gate": ["handoff_ready"],
  "status": "waiting", "attempts": 0, "last_run": null, "last_result": null, "created_by": "Aaditya", "notes": "", "minutes": 20}],
 "state": {}, "results": [], "log": [], "applied": []}
```
- **Fields:** `kind` commit · build · render · research · check; `lane` lock · gpu · free (a row's lane must be one its step holds — lock for a lock step, gpu for a GPU step — and a commit runs on the lock lane; every lane its step holds is checked before it starts, and a running job keeps all of them busy); an owner command older than 24 h is refused (send it again); `status` waiting · ready · running · done · failed · paused · skipped; `needs` = row ids or step ids; `gate` = ci_green · lock_free · no_open_build_run · handoff_ready · gpu_idle; `minutes` (optional) counts against the budget (default by kind). Ids are permanent (A2). A queue with an error (unknown field, bad kind, a missing need, a needs loop …) is shown, never run.
- **Ready** when every need is done (a row: `done`; a step: done or owner check), the row's step's own needs are met, nothing is owed by you (an open blocking input on its step; a `check` row's owner check), no `INTEGRITY-ALERT` line in its handoff README, its gates pass, its lane is free (lock: STATUS free + no open run on a lock step; gpu: no open run on a GPU step) and not held for you, and the laptop clone is clean and in sync. Not paused.
- **Start:** at most 1 job per lane per tick, in queue order (lock and gpu side by side; free counts too), inside the **budget**: a daily cap on jobs (`DAY_JOBS`, 4) and minutes (your W2 calendar minutes for the day), `COOL_MIN` (10) minutes between starts, an optional `NIGHT` window; resets at midnight IST. **Run now** / **Run next** skip the budget, never a safety gate. Part 1: the row goes `running` with `hand: true` and you get one notice: *Ready, run by hand: <id> — chat «…», prompt «…»*.
- **Done by itself:** a commit row when its handoff README gets a Committed line; a check row when its owner check passes; any other row when its step is done or in owner check. Otherwise give the result: `dispatch.py --result <id> done|failed|partial`.
- **Stop on red:** a failed row stays `failed`, its dependents wait, one notice. **Resume** it to try again; a 2nd failure → `paused` + notice. **Retry** resets the attempts.
- **Poke:** `desk.py --tick --poke` (Part 2: a finished job fires the Dispatcher task). A poke within 5 min of the last is ignored and logged.
- **Stale-check** (report only): a row whose handoff is missing, a handoff with no row and no Committed line, a `queued` step with no row, a needs loop, a D/R placeholder (`D-?<step><letter>`, `R?<step>-nn`) in two open handoffs, a job running over 6 h. `check.py` shows the same as warnings in a laptop clone (W5b.q5).
- **Public** (`desk.json` → `queue`): ids, kinds, lanes, states, reasons, counts, the last 10 results and 20 commands. Never titles, prompts, chat names or paths.

## Your controls (W5b.q3) — `handoff\dispatch-commands.json`
Commands are requests; the next tick applies each once (only yours: `by` = the owner; none at all if steps.json names no owner) and logs it (applied · refused + why). Once queue.json is saved, the tick takes the applied commands out of the file, so it stays short and an old command can never run twice. A running job can't be paused (its lane would look free while the chat still works): close it with `--result`. Three ways, one log:
1. **Laptop page with buttons:** `python tools/dispatch/dispatch.py --serve` → http://localhost:8798/ (localhost only; a page token, so another site can't post). The tick also writes the same page, read-only, to `out\live\dispatch.html` (linked from the live hub). Cards in order: two fixed columns — left: *Needs you* (failed, paused, waiting on your answer, running too long, held lanes), *Now running*, *Next jobs*, *Lanes*; right: *Budget*, *Stale-check*, *Skipped and done*, *Last results*, *Command log* (one column on a phone). Waiting reasons use the app's lane words (*Build lock busy: P1b.commit*, *the GPU must be idle: …*). Each row has one main button (*Run now*, *Retry* or *Resume*), the ↑ ↓ ⤒ moves, and *More* (pause, skip with a reason). The answer to a press shows under that row; on the read-only page it gives the command line and a *Copy* button instead.
2. **Phone:** the Desk tab's *Job queue* section (straight after *Now*): *Needs you*, *Running*, *Next jobs*, the lanes on one line and today's budget. Each control is a ⧉ button that copies the command line; paste it into any chat or run it on the laptop. Runs when the laptop is on.
3. **Command line** (dispatcher clone): `--run-now ID` · `--run-next` · `--pause-all` · `--resume-all` · `--pause ID` · `--resume ID` · `--retry ID` · `--hold lock|gpu` · `--release lock|gpu` · `--move ID up|down|top` · `--skip ID --reason "why"` · `--budget-today 120m|6|ignore|reset` · `--result ID done|failed|partial [--reason "note"]`.
```json
{"schema": 1, "commands": [{"id": "c20261213150000-a1b2c3", "cmd": "run-now", "job": "R1F", "arg": null, "by": "Aaditya", "at": "2026-12-13 15:00", "source": "page"}]}
```

## Part 2 — on the laptop, after M1V8.q1 (W5b.q1)
Not built yet: (1) the day-1 test — may an unattended run fire another task (the poke)? If not, chaining stays hourly and the page says so; (2) launching a started job headless (`HAND_ONLY = False`), opening/closing its run in steps.json; (3) the migration rows (handoff item 8: P1 ②, FD close-out, FA, M1V8, LST docs if still open) and retiring the old scheduled tasks (item 9); (4) one real tick; (5) the new `Bio · Dispatcher` prompt (poke + run lines) — you re-paste it then. Until then the prompt below stays as it is: its NOTIFY lines already carry the queue's notices.

## EDIT
Settings at the top of `desk.py` (`BRANCH`, `PUBLISH_H`, `STALE_H`, `RUN_FLAG_H`, `LOCK_FLAG_H`, `NEXT_N`, `HANDOFF_SKIP`) and of `dispatch.py` (`HAND_ONLY`, `KINDS`, `LANES`, `GATES`, `MAX_ATTEMPTS`, `COOL_MIN`, `POKE_MIN`, `DAY_JOBS`, `NIGHT`, `KIND_MIN`, `ORPHAN_SKIP`; page look in `PAGE_CSS`, script in `PAGE_JS`).
