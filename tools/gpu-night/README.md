# tools/gpu-night — the GPU runner (GNQ)

*(Purpose: how the laptop GPU keeps rendering day and night without a chat, within the owner's health limits. Updated: 1 Jan 2027 · Bio · Fix · GPU runner readings (GNR: readings and helpers at normal priority, hangs). Before: 26 Dec 2026 · Bio · Build · GPU night queue — new.)*

A Windows task starts it at sign-in. It works out what can render, hands it to `tools/render-queue/` one job at a time, and stops when the laptop is needed or not well. It renders nothing itself, never edits the queue's code or a look id, never commits and never pushes.

## Pause it
**Status page (8802) › GPU lane: Off · Nights only · Day + night** (default Day + night). A running render stops: by day after at most about 20 s, at night after at most 3 min. The choice stays until you change it. Without the page:
```
python tools/gpu-night/night.py --mode off            # or nights, day_night
python tools/gpu-night/night.py --status
```
**On the phone** the switch needs one command on the laptop, once (your own Tailscale devices only): `tailscale serve --bg --https=8802 --set-path /night http://127.0.0.1:8803`. Without it the page says *Not saved*.

## When it renders
| | Night 22:00–07:00 | Day |
|---|---|---|
| You at the laptop | goes on | needs 15 quiet minutes; any touch stops it |
| Heat pause (82 °C) | the queue cools down itself (72 °C and 90 s) | stops, 10 quiet minutes |
| Piece per Blender start | about 120 s | about 60 s (the work a stop can cost) |

**Always, checked every 60 s** (you at the laptop: every 2 s): plugged in · GPU under 82 °C (starts at 72 or less) · processor not held back by heat · free memory ≥ 25 % and ≥ 6 GB (2 GB more to start) · ≥ 20 GB free on the render drive · no full layout check (any shard) or full local run (`ci_local`) of a chat · no other Blender · no chat with an open GPU step in `steps.json` · no other program on the GPU (the queue's own rule). A reading that is missing counts as not in order. After a stop it waits for 10 minutes with everything in order. **Three heat pauses within an hour** end that window (day or night).

- **Processor temperature:** Windows doesn't show it without admin rights on this laptop. Used instead: `% Performance Limit`, which drops under 100 when heat or power holds the processor back (cap: 90 %).
- **"Finish the frame, then stop":** the queue can stop after a piece or at once, not after a frame. By day a piece is about 60 s and gets 20 s to end; after that it is dropped and renders again later. A stop after exactly one frame needs a change in `rq.py` (owner-locked).
- **Memory:** one Blender at a time, closed after every piece. Drafts are Eevee at half size: Cycles' *persistent data* and tiles play no part, and the shots load no picture textures.
- **No internet:** it goes on with its last copy of GitHub main and says so on the page. **On battery** it doesn't ask the GPU, so the GPU can sleep.
- **Single-page browser tests** may run beside a render (owner, 27 Dec 2026); the memory limit protects them. What counts as a full check: `LAYOUT` and `LOCAL_CI` in `health.py`; the layout check with `--only`, `--preview` or `--selftest` doesn't. **A chat that starts the full check from a script of its own names that script `ci_local…`**, or the runner can't see it.
- The laptop must be on and signed in; the runner doesn't wake it (so it never starts in a bag).

## Readings and helpers (GNR, 1 Jan 2027)
- **Normal priority.** The Windows task has priority 7: low processor, low disk and low memory priority, and everything it starts inherits that. The heat and processor readings and `plan.py` now start at normal processor priority (`BRISK`, `out_of()`, `helper()` in `tools/render-queue/sensors.py`). The render (`rq.py --run`, Blender) keeps its own start and priority; no limit changed.
- **Measured** (1 Jan, other checks running, a parent with the task's three priorities): heat reading up to 5.1 s, at normal priority 0.1 s (once 2.8 s); processor reading up to 7.1 s, then 2.2 s. The same plan of 44 jobs: 34 s from a shell, **250 s** with the task's priorities, and the same 30 s of processor time both times; files took 0.1 s. In this measurement the planner did not wait for git or a file lock, it waited for its turn. One low priority alone did not slow it; low processor and low disk priority together did; at normal processor priority it took 36 s again. Not proven: that this was the cause on 30 Dec (that load could not be repeated), and why Windows holds back exactly this pair.
- **When the planner hangs** it and everything it started are ended after 600 s (`PLAN_S` in `night.py`), `log.jsonl` names it in one line, and it is tried again in the next turn. Not shorter, because a plan that worked took about 350 s on 30 Dec; a chat that changes the planner may measure again. While it plans nothing renders, so nothing is stopped late.
- **A stop starts no program any more.** The runner writes the queue's flag files (`render-queue\control\stop`, `now`) itself, as `rq.py --stop` does. That command took 1 to 41 s with the task's priorities on a busy laptop (0.5 to 21 s at normal priority) and hung past 60 s three times.

## What it renders (`plan.py`)
Every GPU step in `steps.json` whose needs are done (or built and waiting for your check), in plan order, if its `render.json` is on main:

| Step | Jobs | Settings |
|---|---|---|
| V scenes | draft of each shot | Eevee, half of 720p (640×360), 16 samples |
| V, final voice there | gate stills | Cycles, OptiX denoiser, adaptive sampling, 128 samples, 720p |
| R render, M Lesson | gate stills, finals | full settings; a final starts only after its G-Art and G-Sci pass |

- **Changed only:** a shot is skipped while its look id (render.json entry, scene files, timing, code of that shot) is the same. A shot that failed twice waits for a chat.
- **Same scene, not the same picture:** every kind uses the same scene, look and grade; no look is ever changed. But a draft comes from another engine (Eevee, not Cycles). Judge framing, layer order and colour identity on it, **not** fine cell edges, rim light, see-through layers or grain: it is a little darker, its pale rims are weaker, membranes are grainy and their edges can merge. Not yet compared: orange mesoderm and see-through layers in a three-layer cut (do this on the first new episode). Compare a draft only with stills of the same look id: older frames may show an older model. **Quick stills** (32 samples, half size) are off until G-Art has seen one beside its full still: `QUICK_STILLS` in `plan.py`.
- **Final voice:** the newest of the timings a chat used in the queue and `out/render/<episode>/timings.json`. A newer voice puts the shots in again. A path with *scratch* in it is never used.
- **What it can't do:** write scripts, build shots (`render.json`, new builders), make the voice, judge stills. Those steps are listed as *needs a chat*.
- **Finished episodes** go into the queue's `settled` list (Studio home `render-queue\settings.json`), so a later edit never takes their shots back; their V steps, and R or M steps at owner check, are not looked at again. While it runs it also sets the queue's `range_s` and `min_free_gb` there, and puts back what was there afterwards.

## Results
`<Studio home>\gpu-night\`: `status.json` · `mode.json` · `health.jsonl` (one line a minute) · `log.jsonl` (starts, pauses with the reason) · `summary-<date>.md` (07:00, also on the page) · `queue.log`. Finished jobs are collected in `handoff\gpu-night\README.md` with a paste-in; the next lock-lane chat logs them and runs `--docs-done`.

## For chats
- A chat that needs the GPU opens its run in `steps.json` first (RULES I8): the runner stops within 10 minutes and stays off until the run ends. At once: `--mode off`, and set it back afterwards.
- Lock-lane browser checks keep `--disable-gpu` (RULES I12), as the runner may be rendering.
- Code: it runs from its own clone `repo\bio-night`, which only follows GitHub main between renders. Don't work in that clone. After an update of its own code it is off for up to 10 minutes (the page says *not running*).

## Set up
`python tools/gpu-night/night.py --install` (from any clone, after the push): the clone and the task *Biology Studio - GPU night queue* (at sign-in; a check every 10 minutes brings it back after a crash). `--dry-run` first. Restart: `Stop-ScheduledTask`, wait a minute (it ends itself and Blender), `Start-ScheduledTask` with that name.

**EDIT:** `SETTINGS` at the top of `night.py`, or `<Studio home>\gpu-night\settings.json` with only the keys to change. The heat limits of the render itself stay in the queue (RQC.q1).

**Debug:** `--once --debug` (every reading and rule, nothing started) · `plan.py --debug` · `health.py` · page `?debug=gpu`.
**Tests:** `night.py --selftest` (about 2 min; stand-in laptop and clock, and the real queue code with its stand-in renderer; also in CI) · `panel.py --page-check`.

Parts: `night.py` service, rules, switch, summary · `plan.py` ready list · `health.py` readings · `panel.py` status page (joined in `tools/live/progress.py`) · `night_selftest.py`.
