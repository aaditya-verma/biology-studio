# tools/render-queue — the render queue (RQ, D-123)

*(Purpose: how the laptop GPU renders an episode's shots one after another, with gate checks, resume, a temperature pause and a live page. Updated: 23 Dec 2026 · Bio · Build · episode tools (any episode, look ids per shot, 720p finals, Windows slow mode off, published episodes stay; EPT, D-147). Before: 18 Dec 2026 · Bio · Fix · rq cool-down (RQC.q1: thresholds 82 / 72 / 86 °C). Before: 18 Dec 2026 · Bio · Fix · rq cool-down (RQC: a minimum cool-down after every heat pause, heat log, cool-down on the page). Before: 17 Dec 2026 · Bio · Fix · picture drift + pause check (look key: a line length can move later shots by a frame). Before: 17 Dec 2026 · Bio · Build · RQ render queue — new.)*

**Not tested with real Blender, a real hot GPU or a real crash or restart.** The selftest uses a stand-in renderer and a sensor file (the temperature and program readings themselves were read once on the laptop, 17 Dec 2026). **R1b runs the smoke test below first**; a bug → stop, lock-lane Fix.

## Use
```
python tools/render-queue/rq.py --add --cut short --kind draft                       # every 3D shot of a cut; scratch voice is fine for drafts
python tools/render-queue/rq.py --add --cut primer --kind still --timings FINAL.json # primer = Lesson shots S02b, S02c, S02d
python tools/render-queue/rq.py --add --cut lesson --kind final --timings FINAL.json --shot S13,S14
python tools/render-queue/rq.py --add job.json                                       # one job file
python tools/live/live.py "R1b render queue" -- python tools/render-queue/rq.py --run   # start, or go on after a stop, crash or restart (RULES I9)
python tools/render-queue/rq.py --status
python tools/render-queue/rq.py --gate S13 --cut lesson --look 1a2b3c4d --by G-Art --verdict pass --log "<review-log line>"
python tools/render-queue/rq.py --pause · --resume · --stop · --retry ID · --remove ID
python tools/render-queue/rq.py --selftest                                           # about 5 min, no GPU, no Blender (also in CI)
python tools/render-queue/page.py --page-check                                       # the page at every layout-check size (also in CI)
```
Page: `http://localhost:8799/render-queue.html` (start the hub with `python tools/live/live.py --serve`); `#summary` is the morning summary.

- Flags for every command (RULES I5): `--dry-run` writes nothing · `--debug` · `--only ID or shot, …` · `--preview` (with `--add`: half size, few samples) · `--home DIR` (Studio home; also `BIO_STUDIO_HOME`; needed when this repo copy is not inside Studio home).
- `--run --until-empty` ends when nothing more can render. Without it the runner waits for new jobs and verdicts.
- `--pause` and `--stop` wait for the range in progress (about 2 minutes). `--now` ends it at once; its frames render again later. A pause stays on over a restart until `--resume`.
- Exit: 0 done or stopped · 1 ended by an error · 2 wrong use · 3 refused to start.

## The normal way for one shot (D-123)
Final voice → `timing.py` → `shots.py --check --timings FINAL` → draft → stills → G-Art and G-Sci look at the stills → `--gate` for each → final.

1. `--status` and the page show a **look id** beside finished stills. The reviewer's verdict names that id, so a verdict can't land on stills nobody looked at.
2. A **final** starts only with a G-Art **and** a G-Sci pass for the shot's current look. The newest verdict per gate counts. A verdict needs stills of at least 720 px on the shorter side, not preview ones. There is no override.
3. If the look changes later, the stills render again by themselves, the final goes back to *waiting for a review*, and its old frames move to `old/` when it renders again. A later `fail` verdict also takes a finished final back; its frames stay. In both cases `shots-log.json` gets an error, so `renditions.py` refuses the cut. The runner keeps that error up to date, also for a removed job.

**Look key** (`lookkey.py`; `python tools/render-queue/lookkey.py --help`): everything `shots.py` reads for that shot and camera: its `render.json` entry without `overlay`, the shared `trace` if the shot draws the cell, `env_seed`, its `shots.json` entry, its scene files, length, line starts, label onsets, samples, seed, grade, `R1A_TUNE` and the render code. Frame size is left out, so 720p stills can pass a 1080p final. Any edit of the shot's `shots.json` entry counts, also its text. The Blender version is not in it (it is in the manifest). An edit to another shot changes nothing, with one exception: **a new length of a spoken line can make later shots one frame longer or shorter**, so their look ids change too (about a third of the later shots per changed line, G-Eng simulation 17 Dec 2026; earlier shots never change). So finish the voice of the whole cut before the gate stills. **Code (EPT, 23 Dec 2026):** `codescope.py` puts into the key only the functions, constants and `if` branches of `shots.py`, `scene.py` and `disc.py` that this shot's data can reach (`python tools/render-queue/codescope.py --shot S13 --debug` lists them); comments and layout never count. So a new builder function for one episode leaves every other shot's look id alone; an edit to code that all shots share still changes them all. What it can't follow with certainty counts as used. Keep it sharp: a new kind of picture is its own builder behind a `build`; only read `seg` and `c`, never write into them (a builder that does loses the shortcut for its own shots, not for others); render code lives in those three files only (another file is refused); scene.py and disc.py are always `S` and `D`.

**Published episodes** (`settled` in `SETTINGS`, now S1E01): their finished jobs are never taken back by an edit. Don't take S1E01 off the list: EPT changed every look id, so all its finals would go back to the gate. To render such a shot anew, `--add` it again. **Look ids changed once in EPT**, after all S1E01 finals were copied to F: and checked by sha256 (`F:\BiologyStudio\renders-work\E\S1E01-sha256.json`).

## Job file
Drop it into `<Studio home>\render-queue\inbox\` as `*.json`, or use `--add`.
```json
{"cut": "lesson", "shot": "S13", "kind": "final", "timings": "E:/…/timings.json"}
```
| Key | Meaning | Default |
|---|---|---|
| `cut`, `shot` | `short` · `lesson` · `general`, and a 3D shot of it | needed |
| `kind` | `draft` = Eevee · `still` = a few Cycles frames for the gate · `final` = the whole shot in Cycles | needed |
| `cam` | `lesson` or `short` | the cut's own |
| `timings` | voice timings. Stills and finals need the **final** voice (method `ctc` or `tts`, every line of the cut) | scratch voice, drafts only |
| `size` | `[w, h]` in the camera's shape | final 720p (S1E01: 1080p; one hero shot: `--size 1080`; D-147) · still 720p · draft half of 720p |
| `at` | stills: shares of the shot | `0.1,0.5,0.9` |
| `frames`, `step` | drafts: `[first, last]`, every Nth frame | the whole shot, 1 |
| `samples`, `seed`, `preview` | as in `shots.py` | its own values, 17, false |
| `priority` | 0–999, lower first, ahead of every other rule | none (counts as 100) |
| `id`, `episode`, `note` | | built from the rest · `S1E01` (`--episode S1E03`) |

The same id replaces the job and keeps good frames. Unknown keys are refused. Any episode with a `render.json` works; one queue holds several (inside a kind: the earlier episode first).

**Order:** priority → finals with a passed gate → stills → drafts; inside each: Short → primer → Lesson → General.

**Host shots** (S01, S24, SS1's cut-in) and the 2D diagram S21 are not rendered here. Run the host kit with the queue paused (`--pause`, wait for *Paused* on the page, render, `--resume`). A host-shot record added to `shots-log.json` by hand is kept.

## Pauses (RQ.q1, RQ.q2, RQC, RQC.q1)
Thresholds 82 / 72 / 86 °C since 18 Dec 2026 (owner, RQC.q1; before: 84 / 74 / 88, RQ.q1).

| Why | Pause | Go on |
|---|---|---|
| GPU temperature | 82 °C | 72 °C **and** at least 90 s after Blender stopped |
| GPU far too hot | 86 °C: the range ends at once and renders again later; that job's ranges become half as long | 72 °C **and** at least 90 s after Blender stopped |
| Another program | 25 % of the GPU for 20 s; Photoshop, After Effects, Premiere, Illustrator, Lightroom or another Blender from 5 % | 5 quiet minutes |
| No temperature reading · under 30 GB free | at once | when it is back |
| You | `--pause` | `--resume` |

**Windows slow mode (RS1, EPT):** Windows runs a background Blender 2–3 times slower (EcoQoS); the queue switches that off for each Blender it starts (`unthrottle`, same picture). The owner's heat cap (D-146: about 83 °C, go on under 75 °C) is met by the 82 / 72 °C above; every heat pause is in `events.jsonl` and on the page.

A pause starts at the end of the range in progress, so it can take about 2 minutes. **Cool-down (RQC, 18 Dec 2026):** after a heat pause the queue waits at least `cool_min_s` (90 s), counted from when Blender stopped, **and** until the GPU reads `resume_c` or less; a reading of 72 °C two seconds after a stop at the old 88 °C was not enough (R1b's SS4: nine stops in 3 min). The heat pause is kept in `state.json`, so a restart does not cut it short; with no temperature reading it never goes on. Each heat pause is one line in `<Studio home>\render-queue\heat.jsonl` (start, why, peak, when Blender stopped, end, wait, cool-down); `--status` and the page's *Last 24 hours* count them, and *Now* shows the cool-down left. A run on the real GPU refuses a `cool_min_s` under 60 s. This laptop's GPU slows itself down at about 89 °C (worked out from `nvidia-smi`, 17 Dec 2026). At the start the runner refuses if another program uses the GPU, the temperature can't be read, `pause_c` is not under the slowdown point, or under 30 GB is free.

**EDIT:** `SETTINGS` at the top of `rq.py`, or without a repo edit `<Studio home>\render-queue\settings.json` with only the keys to change, e.g. `{"cool_min_s": 120}`. The runner reads it before every range; a bad file is a warning and the last good settings stay.

## Resume
The runner renders small ranges (about 2 minutes) into `render-queue\work\`, checks every PNG and its anchors, then moves them in. After a crash or a Windows restart start the same `--run` again: at most the range in progress is lost. Job files leave the inbox only when the queue has saved them. If the page was open, it says *No news since …* after 5 minutes. Windows does not start the runner by itself (RULES I10). Blender ends with the runner, also when the runner is killed.

A job that fails twice in a row (or 6 times in all) is **parked** and the next one runs; `--retry ID` brings it back. No new frame for 15 minutes counts as a failure, so a frame may never take longer than that (`stall_s`). A picture that is open in another program is not a failure: that shot waits and the others go on.

## Where things are
```
<Studio home>\render-queue\   inbox\ · refused\ · control\ · work\ · newest\ · state.json (runner only) · gates.jsonl · events.jsonl · settings.json
<Studio home>\renders\queue\<ep>\<cut>-cam_<cam>-<kind>-<W>x<H>\
    frames\<shot>\  00001.png … · anchors.json · blender.json · manifest.json · key.json · parts\
    clips\<shot>.mp4 · shots-log.json · old\
F:\StudioBackup\renders\<ep>\<the same folder name>\<shot>-<key>\   finished finals: clip + frames\
```
- For `overlay.py` and `renditions.py`, use a `…-final-…` folder as the render folder. The primer shares the Lesson's folder. A shot still missing is in `plan_ids`, so `renditions.py` refuses an unfinished cut.
- `manifest.json` (H7): look key, `shots.py` scene hash, code, settings, voice file, GPU, Blender, both gate lines, a sha256 per frame and the clip's.
- The copy to F: is checked by size and sha256 and never overwrites a different file (a new folder `-v2` is used instead). A missing F: is a warning on the page. `publish_copy.py` is still the tool for a finished, signed-off cut.
- Nothing is ever deleted except unfinished work in `work\` and older pictures in `newest\`.

## Laptop smoke test (R1b, first)
1. Close Photoshop and other GPU programs. `python tools/render-queue/sensors.py` prints a temperature, the slowdown point and other programs.
2. Add two short jobs: `--add --cut short --kind draft --shot SS2,SS5`. Start `--run --until-empty` through `live.py`; open the page.
3. The page shows the shot, frame number and a temperature that agrees with `nvidia-smi`. Note the highest temperature and the time per frame: R1b measures how much the Blender start of each range costs.
4. In the middle of the first shot: `--stop --now`. Start again: it goes on, and earlier frames keep their file times.
5. In the middle of the second shot: end the **runner** (Python) in Task Manager. Blender must end too. Start again: it goes on.
6. After both: each `frames\<shot>\anchors.json` has every frame, and the clips play.
7. The F: copy runs only for finals: check it on the first gated final (`Copied to the backup drive` on the page, files on F:).
8. Open Photoshop and use it for a minute during a render: the queue pauses, and goes on 5 minutes after it is quiet.

## Parts
`rq.py` runner + commands · `lookkey.py` look key + voice check · `codescope.py` which code a shot uses · `sensors.py` temperature, other programs, lock, child process · `page.py` page + `--page-check` · `standin.py` + `selftest.py` tests.

Limits: it never writes `handoff\queue.json` and adds no scheduled task (RULES I10, D-116). The job queue decides when the GPU step starts; this queue only orders shots inside it (RQ.q3).
