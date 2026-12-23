"""The render queue's page + morning summary (RQ, D-123 e): out/live/render-queue.html, served by the live hub (tools/live/live.py --serve).
Written by the runner from rq.view(); shows, never controls (the static hub can't write). Owner doc: tools/render-queue/README.md.
The page refreshes itself without a reload (scroll place, keyboard focus, selected text and open folds stay), has a button that stops the updates,
and says so when the runner has written nothing for a while (a crash or a restart can't write "stopped" any more).
  python tools/render-queue/page.py --page-check     every layout-check size, light + dark, 100 / 125 / 200 % text, + the update script (needs Playwright)
EDIT: CSS tokens below (contrast ≥ 4.5:1 on both themes)."""
import functools, html, http.server, importlib.util, os, re, sys, tempfile, threading, time
from pathlib import Path

NAME = "render-queue.html"
EVERY = 10              # EDIT: seconds between updates of an open page
SILENT = (5, 30)        # EDIT: minutes without news before the page says the queue may have stopped (second number: while a shot is finished)
STATE = {"rendering": "Rendering", "finishing": "Finishing a shot", "paused": "Paused", "idle": "Waiting", "off": "Not running", None: "Not started yet"}
KIND = {"final": "final", "still": "test pictures", "draft": "draft"}

CSS = """<style>
:root{color-scheme:light dark;--bg:#f6f4f1;--fg:#222;--mut:#595959;--card:#fff;--line:#8a8580;--ok:#17643a;--bad:#a3201a;--you:#6f3a62;--track:#d9d4ce}
@media(prefers-color-scheme:dark){:root{--bg:#1e2126;--fg:#eee;--mut:#b8bcc4;--card:#2a2e35;--line:#7d838d;--ok:#7fd6a0;--bad:#ffb0a8;--you:#e3b3d6;--track:#444a54}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:1rem/1.5 system-ui,sans-serif;overflow-wrap:anywhere}
main{max-width:75rem;margin:0 auto;padding:1rem}h1{font-size:1.5rem;line-height:1.25;margin:.25rem 0}h2{font-size:1.125rem;margin:0 0 .5rem}h3{font-size:1rem;margin:1rem 0 .25rem}
p{margin:.25rem 0 .5rem}a{color:inherit;display:inline-block;padding:.625rem 0;min-height:2.75rem;min-width:2.75rem}a:focus-visible,button:focus-visible,summary:focus-visible,h2:focus-visible{outline:3px solid var(--you);outline-offset:2px;border-radius:4px}
.grid{display:grid;gap:1rem;grid-template-columns:repeat(auto-fit,minmax(min(100%,24rem),1fr));align-items:start}.col{display:grid;gap:1rem}
section{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:1rem;min-width:0}ul{list-style:none;margin:0;padding:0}li{padding:.5rem 0;border-top:1px solid var(--track)}li:first-child{border-top:0}
.mut{color:var(--mut)}.sm{font-size:.875rem}.big{font-size:1.25rem;font-weight:700}.ok{color:var(--ok);font-weight:700}.bad{color:var(--bad);font-weight:700}
.warn{border:2px solid var(--bad);border-radius:8px;padding:.5rem .75rem;margin:.5rem 0}.bar{height:.75rem;background:var(--track);border:1px solid var(--line);border-radius:6px;overflow:hidden;margin:.5rem 0}.bar i{display:block;height:100%;background:var(--you)}
@media(forced-colors:active){.bar i{background:Highlight;forced-color-adjust:none}}
button,summary{font:inherit;min-height:2.75rem;min-width:2.75rem}button{padding:.5rem 1rem;border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--fg);cursor:pointer}
summary{cursor:pointer;padding:.625rem 0}img{max-width:100%;max-height:70vh;height:auto;object-fit:contain;object-position:left;border-radius:6px;display:block}dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,9rem),1fr));gap:.5rem 1rem;margin:.5rem 0}
dt{color:var(--mut);font-size:.875rem}dd{margin:0;font-weight:700}.top{display:flex;flex-wrap:wrap;gap:.25rem 1.25rem;align-items:center}code{font-size:.9375rem}[hidden]{display:none!important}.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
</style>"""

JS = """<script>
(()=>{const $=i=>document.getElementById(i),b=$('upd'),say=$('say'),box=$('stale');let on=true,lost=0,last=$('data').dataset.say,told='';b.hidden=false;
const tell=t=>{say.textContent=t};
const check=()=>{const d=$('data'),s=d.dataset.state,at=+d.dataset.at,min=(Date.now()/1000-at)/60,lim=s==='finishing'?%d:%d;let t='';
if(lost>2)t="This page can't reach the laptop's page server. What you see is old.";
else if(s!=='off'&&s!=='none'&&min>lim)t='No news since '+new Date(at*1000).toLocaleString('en-GB',{day:'numeric',month:'short',year:'numeric',hour:'2-digit',minute:'2-digit'})+'. The render queue may have stopped (a crash or a restart). Start it again on the laptop.';
if(t!==box.textContent){box.textContent=t;box.hidden=!t}if(t!==told){told=t;tell(t||$('data').dataset.say)}};
b.onclick=()=>{on=!on;b.textContent=on?'Stop updates':'Start updates';tell(on?(told||$('data').dataset.say):'Updates stopped');if(on)go()};
async function go(){if(!on||document.hidden)return;let n;try{const r=await fetch(location.pathname,{cache:'no-store'});if(!r.ok)throw 0;
n=new DOMParser().parseFromString(await r.text(),'text/html').getElementById('data');if(!n)throw 0;lost=0}catch(e){lost++;check();return}
const o=$('data'),sel=getSelection(),f=document.activeElement,inside=f&&o.contains(f);if(!on)return;if(!sel.isCollapsed&&sel.containsNode(o,true)){lost=0;$('data').dataset.at=n.dataset.at;$('data').dataset.state=n.dataset.state;check();return}
const sec=inside&&f.closest('section');[...o.querySelectorAll('details[open]')].forEach(d=>{const x=n.querySelector('#'+CSS.escape(d.id));if(x)x.open=true});
const y=scrollY;o.replaceWith(n);if(scrollY!==y)scrollTo(0,y);
if(inside){let g=$(f.id);if(!g&&sec&&(g=$('h-'+sec.id)))g.tabIndex=-1;if(g)g.focus({preventScroll:true})}
const s=n.dataset.say;if(s!==last){last=s;tell(s)}check()}
check();setInterval(go,%d);document.addEventListener('visibilitychange',go)})();
</script>""" % (SILENT[1], SILENT[0], EVERY * 1000)


def esc(x):
    return html.escape(str(x if x is not None else "")).replace(" °C", "&nbsp;°C").replace(" GB", "&nbsp;GB")


def hm(h):
    m = round(h * 60)
    return f"{m // 60} h {m % 60:02d} min" if m >= 60 else f"{m} min"


def when(s):
    """2026-12-17 03:10:00 → 17 Dec 2026, 03:10"""
    try:
        return time.strftime("%d %b %Y, %H:%M", time.strptime(s, "%Y-%m-%d %H:%M:%S")).lstrip("0")
    except (ValueError, TypeError):
        return s or ""


def count(n, one, more):
    return f"{n} {one if n == 1 else more}"


def plain(why):
    """The runner's short reasons in plain words for the page."""
    why = str(why or "")
    m = re.match(r"waits for (.+?)(?: \((the look changed.*)\))?$", why)
    if m:
        who = [("the art check" if "G-Art" in g else "the science check") + (" (it failed last time)" if "failed" in g else "") for g in m[1].split(" + ")]
        return "Needs " + " and ".join(who) + "." + (" The picture changed after the last check." if m[2] else "")
    m = re.match(r"(\d+) job\(s\) wait for a gate or a fix$", why)
    if m:
        return count(int(m[1]), "job waits", "jobs wait") + " for a review or a fix"
    for a, b in (("the runner ended without saying so: a crash or a restart", "The queue stopped by itself (a crash or a restart)"), ("unknown key(s)", "The job file has a word the queue does not know"), ("go on at", "start again at"), ("timings file not found", "the voice timings file was not found"), ("shots.py --check: ", "The data of this shot has an error: "),
                 ("stopped by an error: ", "The queue stopped because of an error. Technical details: ")):
        why = why.replace(a, b)
    return why[:1].upper() + why[1:]


def name_of(j):
    cam = f", {j['cam']} camera" if j["cut"] != "short" and j["cam"] != "lesson" else ""
    ep = "" if j.get("episode", "S1E01") == "S1E01" else f"{esc(j['episode'])} "
    return f"{ep}<b>{esc(j['shot'])}</b> {esc(j['cut'].capitalize())} {KIND[j['kind']]}{esc(cam)}"


def items(jobs, extra, none, fold, more, cap=6):
    """A list; more than `cap` rows go into a fold."""
    if not jobs:
        return f'<p class="mut">{none}</p>'
    li = [f"<li>{name_of(j)}{extra(j)}</li>" for j in jobs]
    out = "<ul>" + "".join(li[:cap]) + "</ul>"
    if len(li) > cap:
        out += f'<details id="{fold}"><summary id="{fold}-s">{len(li) - cap} more {more}</summary><ul>{"".join(li[cap:])}</ul></details>'
    return out


def render(v, pic=False):
    n, c, cfg = v["now"], v["current"], v["cfg"]
    st, why, fails = n.get("state"), plain(n.get("why")), len(v["parked"])
    sec = lambda k, t, body: f'<section id="{k}" aria-labelledby="h-{k}"><h2 id="h-{k}">{t}</h2>{body}</section>'  # noqa: E731
    line = lambda t: f'<br><span class="sm mut">{esc(t)}</span>' if t else ""  # noqa: E731
    warn = ["Test run: the temperature and GPU use come from a file, not from this laptop."] if v["fake"] else []
    warn += list(n.get("warn") or [])

    temp = n.get("temp") if st != "off" else None
    facts = [("GPU temperature", f"{temp} °C" if temp is not None else "Not read"), ("Pauses at", f"{cfg['pause_c']} °C"), ("Starts again at", f"{cfg['resume_c']} °C")]
    now = f'<p class="big" id="state">{STATE.get(st, esc(st))}</p>' + (f"<p>{esc(why)}</p>" if why and st != "rendering" else "")
    cool = n.get("cool") if st != "off" else None
    if cool:      # RQC: the cool-down after a heat pause
        left = ("Starts after the piece in progress ends" if cool["rendering"] else f"At least {cool['left_s']} s more, and until {cool['resume_c']} °C" if cool["left_s"]
                else f"Waits until {cool['resume_c']} °C")
        now += f'<p id="cool"><b>Cooling down.</b> {esc(left)}.{line("Heat pause since " + when(cool["since"]) + ", hottest " + str(cool["peak_c"]) + " °C")}</p>'
        facts += [("Cool-down", f"at least {cool['min_s']:g} s")]
    links = [f'<a id="l-failed" href="#stopped"><b class="bad">{count(fails, "job", "jobs")} failed</b></a>'] if fails else []
    links += [f'<a id="l-blocked" href="#stopped">{count(len(v["blocked"]), "job", "jobs")} can\'t start</a>'] if v["blocked"] else []
    links += [f'<a id="l-gate" href="#gate">{count(len(v["gate"]), "job waits", "jobs wait")} for a review</a>'] if v["gate"] else []
    now += f'<p class="top">{"".join(links)}</p>' if links else ""
    if c:
        f, total = min(n.get("frame", c["done_frames"]), c["total"]), c["total"]
        now += (f"<p>{name_of(c)}: frame {f} of {total}</p>" f'<div class="bar" role="progressbar" aria-label="Frames of {esc(c["shot"])}" aria-valuemin="0" aria-valuemax="{total}" aria-valuenow="{f}" aria-valuetext="frame {f} of {total}">'
                f'<i style="width:{100 * f / max(1, total):.1f}%"></i></div>')
        facts.insert(0, ("Time per frame", f"{v['s_per_frame']:.1f} s" if v["s_per_frame"] else "Not measured yet"))
        if v["s_per_frame"]:
            facts.insert(1, ("This shot ends in", hm((total - f) * v["s_per_frame"] / 3600)))
    now += "<dl>" + "".join(f"<div><dt>{a}</dt><dd>{esc(b)}</dd></div>" for a, b in facts) + "</dl>"
    if v["ready"] < cfg["ready_warn"]:
        now += f'<p class="sm">{count(v["ready"], "shot is", "shots are")} ready for a final render. Aim for {cfg["ready_warn"]} or more, so the laptop does not wait.</p>'
    if n.get("only"):
        now += f'<p class="sm">This run only takes: {esc(", ".join(n["only"]))}</p>'

    prog = lambda j: line(f"{j['done_frames']} of {j['total']} frames done" if j["done_frames"] else f"{j['total']} frames") + line("Failed once. It tries one more time." if j["why"] else "")  # noqa: E731
    reason = lambda j: line(plain(j["why"]))  # noqa: E731
    stopped = items(v["parked"], lambda j: f' <span class="bad">Failed</span>{line("It failed two times, so the queue went on with the next job.")}'
                    f'<br><span class="sm">To try again, run on the laptop:</span> <code>python tools/render-queue/rq.py --retry {esc(j["id"])}</code>'
                    f'<details id="t-{esc(re.sub("[^A-Za-z0-9_-]", "-", j["id"]))}"><summary id="ts-{esc(re.sub("[^A-Za-z0-9_-]", "-", j["id"]))}">Technical details for {esc(j["shot"])}</summary><p class="sm mut">{esc(j["why"][:600])}</p></details>',
                    "No failed jobs.", "f-parked", "failed jobs")
    if v["blocked"]:
        stopped += "<h3>Can't start yet</h3>" + items(v["blocked"], reason, "", "f-blocked", "that can't start")
    if v["refused"]:
        stopped += "<h3>Job files not accepted</h3><ul>" + "".join(f'<li><b>{esc(r["job"])}</b>{line(plain(r["why"]))}{line(when(r["at"]))}</li>' for r in v["refused"][:5]) + "</ul>"

    day = v["finished_day"]
    summ = "<dl>" + "".join(f"<div><dt>{a}</dt><dd>{esc(b)}</dd></div>" for a, b in (
        ("Finished", count(len(day), "job", "jobs")), ("Failed", fails), ("Waiting for a review", len(v["gate"])), ("Rendering time", hm(v["hours"])), ("Not rendering", hm(sum(v["idle"].values()))))) + "</dl>"
    hd = v.get("heat_day") or []
    if hd:
        waits = [r["wait_s"] for r in hd if not r.get("after_restart")]      # a pause that outlasted a stopped runner is not a wait
        summ += (f'<p id="heat">{count(len(hd), "heat pause", "heat pauses")}, hottest {max(r["peak_c"] for r in hd)} °C' + (f', longest wait {hm(max(waits) / 3600)}' if waits else "") + '.'
                 f'{line("Last: " + when(hd[-1]["start"]) + " to " + when(hd[-1]["end"]) + ", " + str(hd[-1]["peak_c"]) + " °C at its hottest")}</p>')
    if v["idle"]:
        summ += "<h3>Why it was not rendering</h3><ul>" + "".join(f"<li>{esc(plain(k))}: <b>{hm(h)}</b></li>" for k, h in sorted(v["idle"].items(), key=lambda x: -x[1])) + "</ul>"
    summ += "<h3>Nights left for the finals</h3>"
    summ += "<ul>" + "".join(
        f"<li><b>{'' if x.get('episode', 'S1E01') == 'S1E01' else esc(x['episode']) + ' '}{esc(x['cut'].capitalize())}</b>{'' if x['cut'] == 'short' or x['cam'] == 'lesson' else ', ' + esc(x['cam']) + ' camera'}, {x['size'][0]} × {x['size'][1]}: <b>{x['nights']:.1f} night{'' if round(x['nights'], 1) == 1 else 's'}</b>"
        + line(f"{x['frames_left']} frames, about {hm(x['hours'])}" + (" (a guess until a frame is measured)" if x["guess"] else "")) + line(f"{x['shots_done']} of {x['shots']} shots done" + (f", {x['not_added']} not in the queue yet" if x["not_added"] else "")) + "</li>"
        for x in v["cuts"]) + f'</ul><p class="sm mut">A night is {cfg["night_h"]} hours.</p>' if v["cuts"] else '<p class="mut">No final renders in the queue yet.</p>'
    if day:
        copied = lambda j: {"ok": "Copied to the backup drive", "waiting": "Copying to the backup drive", None: ""}.get(j.get("copied"), "Not copied to the backup drive yet") if j["kind"] == "final" else ""  # noqa: E731
        summ += "<h3>Finished in the last 24 hours</h3>" + items(day, lambda j: f' <span class="ok">Done</span>{line(when(j.get("finished")) + (" · look " + j["look_key"][:8] if j["kind"] == "still" and j.get("look_key") else ""))}{line(copied(j))}', "", "f-day", "finished jobs")

    new = n.get("newest")
    newest = ""
    if pic and new:
        t, (w, h) = f"{new['shot']}, {new['cut'].capitalize()} {KIND[new['kind']]}, frame {new['frame']}", new.get("size") or (16, 9)
        # the box has its final height before the picture loads, so the text never jumps (G-A11y r1); never taller than 70 % of the screen
        newest = sec("new", "Newest frame", f'<img src="render-queue-newest.png?{new["t"]}" width="{w}" height="{h}" style="aspect-ratio:{w}/{h};width:min(100%,{70 * w / h:.1f}vh)" alt="Newest rendered frame: {esc(t)}"><p class="sm mut">{esc(t)}</p>')
    news = STATE.get(st, str(st)) + (f". {why}" if why and st != "rendering" else "") + (f". {count(fails, 'job', 'jobs')} failed" if fails else "")
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>Render queue</title>{CSS}</head><body><main><h1>Render queue</h1>'
            '<nav class="top" aria-label="Page"><a href="index.html">All live runs</a><a href="#summary">Last 24 hours</a><button type="button" id="upd" hidden>Stop updates</button></nav>'
            '<noscript><p>This page does not update by itself. Reload it.</p></noscript><p id="stale" class="warn" hidden></p><p id="say" role="status" class="sr"></p>'
            f'<div id="data" data-at="{v["at"]:.0f}" data-state="{esc(st or "none")}" data-say="{esc(news)}"><p class="sm mut">Written {when(time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(v["at"])))}</p>'
            '<div class="grid"><div class="col">' + sec("now", "Now", now + "".join(f'<p class="warn"><b>Note:</b> {esc(w)}</p>' for w in warn)) + sec("summary", "Last 24 hours", summ)
            + '</div><div class="col">' + sec("stopped", "Failed or not accepted", stopped) + sec("gate", "Waiting for a review", items(v["gate"], reason, "Nothing waits for a review.", "f-gate", "waiting for a review"))
            + sec("next", "Next", items(v["next"], prog, "Nothing can render right now.", "f-next", "in Next")) + newest + f"</div></div></div></main>{JS}</body></html>")


def write(live_dir, v):
    import live as L
    live_dir = Path(live_dir)
    live_dir.mkdir(parents=True, exist_ok=True)
    L.write_atomic(live_dir / NAME, render(v, (live_dir / "render-queue-newest.png").exists()))


# ---- --page-check: every layout-check size (C13), light + dark, 100 / 125 / 200 % text
def samples():
    """A full queue and an empty one, with long texts."""
    import rq
    t = time.time()
    J = lambda shot, kind="final", status="queued", **k: {"id": f"S1E01-lesson-{shot}-lesson-{kind}", "shot": shot, "cut": "lesson", "cam": "lesson", "kind": kind, "status": status, "why": "",  # noqa: E731
                                                          "done_frames": 0, "total": 249, "size": [1920, 1080], **k}
    long = "Blender exit 1: Error: Not enough memory | Traceback (most recent call last): C:\\Users\\someone\\a-very-long-folder-name-without-a-break\\tools\\look-dev\\shots.py"
    full = {"now": {"state": "rendering", "temp": 79, "frame": 121, "warn": ["Backup folder F:\\StudioBackup not found. Finished shots are only on the Studio home drive."], "newest": {"shot": "S13", "cut": "lesson", "kind": "final", "frame": 120, "t": 1, "size": [1920, 1080]}},
            "current": J("S13", done_frames=100), "s_per_frame": 3.42, "cfg": rq.SETTINGS, "at": t, "next": [J(f"S{i:02d}", done_frames=i) for i in range(3, 14)],
            "gate": [J("S14", status="gate", why="waits for G-Art + G-Sci (the look changed after an earlier verdict)")], "blocked": [J("S15", status="blocked", why="timings file not found: E:\\x\\timings.json")],
            "parked": [J("S16", status="parked", why=long)], "done": [], "refused": [{"job": "x.json", "why": "unknown key(s): colour", "at": "2026-12-17 08:00:00"}], "ready": 2, "hours": 7.4,
            "idle": {"GPU too hot (pause at 84 °C, go on at 74 °C)": 0.4, "another program is using the GPU": 1.2}, "cuts": [{"cut": "lesson", "cam": "short", "size": [1080, 1920], "frames_left": 8000, "hours": 9.1,
            "nights": 1.1, "guess": True, "shots_done": 3, "shots": 20, "not_added": 3}], "finished_day": [J(f"S2{i}", status="done", finished="2026-12-17 03:10:00", copied="ok") for i in range(9)], "fake": True, "inbox": 0}
    none = {**full, "now": {}, "current": None, "next": [], "gate": [], "blocked": [], "parked": [], "refused": [], "ready": 0, "hours": 0, "idle": {}, "cuts": [], "finished_day": [], "fake": False}
    hot = {**none, "heat_day": [{"start": "2026-12-18 19:40:00", "end": "2026-12-18 19:42:05", "peak_c": 89, "wait_s": 125.0}],
           "now": {"state": "paused", "why": "GPU too hot: cooling down (pause at 84 °C, go on at 74 °C after at least 90 s)", "temp": 86,
                   "cool": {"since": "2026-12-18 20:01:00", "cause": "kill_c", "peak_c": 88, "left_s": 47, "min_s": 90, "resume_c": 74, "kills": 1, "rendering": False}, "newest": {"shot": "SS2", "cut": "short", "kind": "draft", "frame": 9, "t": 2, "size": [1080, 1920]}}, "next": full["next"]}
    off = {**full, "now": {"state": "off", "why": "the runner ended without saying so: a crash or a restart"}, "current": None, "fake": False}
    return {"full": full, "empty": none, "paused": hot, "off": off}


def update_check(b, d):
    """The update script over http: nothing jumps when a new picture comes, folds and focus stay, a silent runner and a lost server are told."""
    issues, full = [], samples()["full"]
    serve = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(type("Q", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None}), directory=str(d)))
    threading.Thread(target=serve.serve_forever, daemon=True).start()
    put = lambda **k: (d / NAME).write_text(render({**full, "at": time.time(), **k}, True), encoding="utf-8")  # noqa: E731
    put()
    pg = b.new_page(viewport={"width": 360, "height": 640})
    pg.clock.install()
    pg.goto(f"http://127.0.0.1:{serve.server_port}/{NAME}")

    def turn(n=1):
        for _ in range(n):
            pg.clock.run_for(EVERY * 1000)
            pg.wait_for_timeout(250)
    top = lambda i: pg.evaluate("i=>document.getElementById(i).getBoundingClientRect().top", i)  # noqa: E731
    pg.evaluate("()=>{scrollTo(0,document.body.scrollHeight);document.getElementById('f-next').open=true;document.getElementById('f-next-s').focus()}")
    y = top("new")
    put(now={**full["now"], "newest": {**full["now"]["newest"], "t": 99, "frame": 180}})
    turn()
    if "frame 180" not in pg.inner_text("#new") or abs(top("new") - y) > 2:
        issues.append(f"update: the text moved {top('new') - y:.0f} px when a new picture came")
    if not pg.evaluate("document.getElementById('f-next').open&&document.activeElement.id==='f-next-s'"):
        issues.append("update: an open fold or the focus was lost")
    put(now={**full["now"], "state": "paused", "why": "another program is using the GPU"})
    turn()
    if "Another program" not in pg.inner_text("#say"):
        issues.append("update: a pause and its reason are not announced")
    put(at=time.time() - 60 * (SILENT[0] + 1))
    turn()
    if "may have stopped" not in pg.inner_text("#stale"):
        issues.append("update: a runner that went silent is not told")
    put()
    pg.evaluate("document.getElementById('l-failed').focus()")
    turn()
    if pg.is_visible("#stale") or "stopped" in pg.inner_text("#say") or "Rendering" not in pg.inner_text("#say"):
        issues.append("update: the old warning stays after new news")
    if pg.evaluate("document.activeElement.id") != "l-failed":
        issues.append("update: a link in Now loses the focus")
    serve.shutdown()
    serve.server_close()
    turn(3)
    if "can't reach" not in pg.inner_text("#stale"):
        issues.append("update: a lost page server is not told")
    pg.close()
    return issues


PROBE = """() => {const de=document.documentElement,bad=[],shut=e=>!!e.closest('details:not([open]) > :not(summary)');
 if(de.scrollWidth>de.clientWidth+1)bad.push('page wider than the screen: '+de.scrollWidth+' > '+de.clientWidth);
 for(const e of document.querySelectorAll('button,a,summary')){const r=e.getBoundingClientRect();if(!r.width||shut(e))continue;if(r.width<43.5||r.height<43.5)bad.push('tap < 44: '+e.textContent.trim().slice(0,30)+' '+Math.round(r.width)+'x'+Math.round(r.height));}
 for(const e of document.querySelectorAll('body *')){const r=e.getBoundingClientRect();if(shut(e)||!r.width)continue;if(r.right>de.clientWidth+1)bad.push('spills right: '+(e.textContent||e.tagName).trim().slice(0,40));
  if([...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim())&&parseFloat(getComputedStyle(e).fontSize)<12.5)bad.push('text < 13 px: '+e.textContent.trim().slice(0,30));}
 const lum=c=>{const v=c.match(/[\\d.]+/g).slice(0,3).map(x=>x/255).map(x=>x<=.03928?x/12.92:((x+.055)/1.055)**2.4);return .2126*v[0]+.7152*v[1]+.0722*v[2]};
 const back=e=>{for(;e;e=e.parentElement){const c=getComputedStyle(e).backgroundColor;if(c!=='rgba(0, 0, 0, 0)')return c}return 'rgb(255,255,255)'};
 for(const e of document.querySelectorAll('p,span,b,dt,dd,h1,h2,h3,a,button,summary,code,li')){if(shut(e)||!e.textContent.trim())continue;const a=lum(getComputedStyle(e).color),b=lum(back(e)),k=(Math.max(a,b)+.05)/(Math.min(a,b)+.05);if(k<4.5)bad.push('contrast '+k.toFixed(2)+': '+e.textContent.trim().slice(0,30));}
 return [...new Set(bad)];}"""


def page_check(shots=None):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("page-check: playwright not installed (pip install playwright)")
        return 2
    root = Path(__file__).resolve().parents[2]
    spec = importlib.util.spec_from_file_location("lc_sizes", root / "tools/layout-check/check.py")
    lc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lc)
    sizes = [(c, w, h) for c, a in lc.MATRIX.items() for w, h in a] + [(c, h, w) for c, a in lc.MATRIX.items() if c != "desktop" for w, h in a]
    d, issues, n = Path(tempfile.mkdtemp(prefix="rq-page-")), [], 0
    from standin import png
    (d / "render-queue-newest.png").write_bytes(png(960, 540, (90, 60, 70)))
    for k, v in samples().items():
        (d / f"{k}.html").write_text(render(v, k in ("full", "paused")), encoding="utf-8")
    with sync_playwright() as p:
        b = p.chromium.launch(**({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {}))
        issues += update_check(b, d)
        for k in samples():
            for scheme in ("light", "dark"):
                for zoom in (100, 125, 200):
                    for cls, w, h in sizes:
                        pg = b.new_page(viewport={"width": w, "height": h}, color_scheme=scheme)
                        pg.goto((d / f"{k}.html").as_uri())
                        pg.add_style_tag(content=f"html{{font-size:{zoom}%}}")
                        tag = f"{k} {cls} {w}x{h} {zoom}% {scheme}"
                        issues += [f"{tag}: {x}" for x in pg.evaluate(PROBE)]
                        pg.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)")
                        issues += [f"{tag}, folds open: {x}" for x in pg.evaluate(PROBE)]
                        if shots and (w, h, zoom) in ((360, 640, 100), (360, 640, 200), (768, 1024, 100), (1280, 720, 100)):
                            pg.screenshot(path=str(Path(shots) / f"{k}-{w}x{h}-{zoom}-{scheme}.png"), full_page=True)
                        n += 1
                        pg.close()
        b.close()
    for x in issues[:40]:
        print("  " + x)
    print(f"{'PASS' if not issues else 'FAIL'}: render queue page {n} views + the update script, {len(issues)} issues")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:2] != ["--page-check"]:
        raise SystemExit("page.py writes the render queue's page for rq.py; run --page-check [screenshot folder]")
    if len(sys.argv) > 2:
        Path(sys.argv[2]).mkdir(parents=True, exist_ok=True)
    sys.exit(page_check(sys.argv[2] if len(sys.argv) > 2 else None))
