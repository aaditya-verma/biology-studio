#!/usr/bin/env python3
"""Biology Studio — "On the app — by day": a panel on the live hub that shows, one row per day, what the owner will see in the app,
which steps bring it, and whether that is on time (LTT). Owner doc: tools/live/README.md. Data: studio-docs/build/app-timeline.json
(hand-edited, Desk-owned). States are never stored: they come live from studio-docs/build/steps.json (status) and
tools/tracker/check.py --next --json (the W2 scheduler's dates).

  python tools/live/timeline.py                    write out/live/app-timeline.html and print the rows
  python tools/live/timeline.py --dry-run          print the rows, write nothing
  python tools/live/timeline.py --debug            also print why each row has its state ([timeline] lines)
  python tools/live/timeline.py --only V5b         only rows that name this step id, or this date (2026-12-22)
  python tools/live/timeline.py --today 2026-12-23 work the states out as on this day (tests; default: today on this laptop;
                                                   the scheduler's dates still come from the real today)
  python tools/live/timeline.py --check            check app-timeline.json (shape, dates, order, step ids); exit 1 on an error
  python tools/live/timeline.py --selftest         state rules on fixtures
  python tools/live/timeline.py --page-check [--shots DIR]   the page at every layout-check size, light + dark, 100/125/200 % text
--preview is accepted and changes nothing (the page is already fast). Page debug: open the page with ?debug=timeline (or ?debug=1).

State of a row (EDIT: SHIPPED, the order below):
  ✅ shipped      every step is done or in owner check — or the row has "shipped": "<date>" (Desk, for a row that is one part of a step)
  🔴 slipped      the scheduler dates a step later than the row (shows the new date), or the row's day has passed and it is not shipped
  🟡 in progress  a step is in progress, or some of its steps have shipped; a row with no steps: its day is today
  ⏳ planned      otherwise
"""
import datetime as dt, html, json, os, re, subprocess, sys, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "studio-docs" / "build" / "app-timeline.json"
STEPS = ROOT / "studio-docs" / "build" / "steps.json"
OUT = ROOT / "out" / "live"
SHIPPED = ("done", "owner check")          # EDIT: step statuses that mean "you can see it in the app"
CACHE_S = 60                               # EDIT: the hub works the states out again at most this often
STATES = {                                 # EDIT: words + marks
    "shipped": ("✅", "shipped"), "progress": ("🟡", "in progress"), "planned": ("⏳", "planned"), "slipped": ("🔴", "slipped")}
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass


def day(s):
    return dt.date.fromisoformat(s)


def short(d):
    return f"{d.strftime('%a')} {d.day} {d.strftime('%b')}"


# ---- reading ---------------------------------------------------------------------------------------------------------
def load_data(path=DATA):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_steps(path=STEPS):
    return {s["id"]: s for s in json.loads(Path(path).read_text(encoding="utf-8"))["steps"]}


def load_schedule(root=ROOT):
    """The W2 scheduler's dates: {step id: {start, end, slipped, …}}. (dates, None) or ({}, why it failed)."""
    try:
        p = subprocess.run([sys.executable, str(Path(root) / "tools" / "tracker" / "check.py"), "--next", "--json"], capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=15, cwd=str(root), env=dict(os.environ, PYTHONUTF8="1"))
        if p.returncode != 0:
            return {}, f"check.py --next exited {p.returncode}"
        return json.loads(p.stdout).get("dates") or {}, None
    except Exception as e:   # noqa: BLE001 — the hub must still draw; the panel says the schedule was not read
        return {}, f"check.py --next not read ({type(e).__name__})"


def check(data, steps):
    """Errors in app-timeline.json (list of str)."""
    E = []
    if not isinstance(data, dict) or data.get("schema") != 1 or not isinstance(data.get("rows"), list):
        return ["app-timeline.json: schema 1 with a rows list expected"]
    prev = None
    for n, r in enumerate(data["rows"], 1):
        tag = f"row {n}"
        if not isinstance(r, dict):
            E.append(f"{tag}: not an object"); continue
        for k in r:
            if k not in ("date", "until", "label", "what", "steps", "shipped", "note"):
                E.append(f"{tag}: unknown field `{k}`")
        ok = True
        for k in ("date", "until", "shipped"):
            v = r.get(k)
            if (k == "date" or v is not None) and not (isinstance(v, str) and DATE_RE.match(v)):
                E.append(f"{tag}: {k} must be YYYY-MM-DD"); ok = False
            elif v is not None:
                try:
                    day(v)
                except ValueError:
                    E.append(f"{tag}: {k} {v} is not a real day"); ok = False
        if ok and r.get("until") and r["until"] < r["date"]:
            E.append(f"{tag}: until is before date")
        if ok and prev and r["date"] < prev:
            E.append(f"{tag}: rows out of date order ({r['date']} after {prev})")
        if ok:
            prev = r["date"]
        if not isinstance(r.get("what"), str) or not r["what"].strip() or len(r["what"]) > 140:
            E.append(f"{tag}: what must be plain text, 1–140 characters")
        if r.get("label") is not None and (not isinstance(r["label"], str) or len(r["label"]) > 16):
            E.append(f"{tag}: label must be text ≤ 16 characters")
        st = r.get("steps")
        if not isinstance(st, list) or not all(isinstance(x, str) for x in st):
            E.append(f"{tag}: steps must be a list of step ids")
        else:
            for x in st:
                if x not in steps:
                    E.append(f"{tag}: step `{x}` not in steps.json")
            if len(set(st)) != len(st):
                E.append(f"{tag}: a step is named twice")
    return E


# ---- the state rules -------------------------------------------------------------------------------------------------
def row_state(r, steps, dates, today):
    """(state, new_date or None, why). Never raises on unknown ids: they count as not shipped and say so in `why`."""
    end = day(r.get("until") or r["date"])
    start = day(r["date"])
    if r.get("shipped"):
        return "shipped", None, f"marked shipped {r['shipped']} in app-timeline.json"
    ids = r.get("steps") or []
    if not ids:
        st = "shipped" if end < today else "progress" if start <= today else "planned"
        return st, None, "no steps: state from the day alone"
    stat = {i: (steps.get(i) or {}).get("status", "?") for i in ids}
    why = ", ".join(f"{i} {s}" for i, s in stat.items())
    open_ = [i for i in ids if stat[i] not in SHIPPED]
    if not open_:
        return "shipped", None, why
    later = [(day(dates[i]["end"]), i) for i in open_ if i in dates and dates[i].get("end") and DATE_RE.match(dates[i]["end"])]
    sched = max(later)[0] if later else None
    if sched and sched > end:
        return "slipped", sched, why + f"; scheduler: {max(later)[1]} ends ~{sched.isoformat()} (row: {end.isoformat()})"
    flagged = [i for i in open_ if (dates.get(i) or {}).get("slipped")]
    if flagged:
        return "slipped", None, why + f"; scheduler marks {', '.join(flagged)} slipped"
    if end < today:
        return "slipped", sched if sched and sched > end else None, why + "; the row's day has passed" + ("" if sched else " and the scheduler gives no new date")
    if any(stat[i] == "in progress" for i in ids) or len(open_) < len(ids):
        return "progress", None, why + ("; scheduler: " + ", ".join(f"{i} ~{d.isoformat()}" for d, i in later) if later else "")
    return "planned", None, why + ("; scheduler: " + ", ".join(f"{i} ~{d.isoformat()}" for d, i in later) if later else "")


def build(today=None, data=None, steps=None, dates=None, sched_err=None, only=None):
    """Everything the panel shows, as plain data."""
    today = today or dt.date.today()
    err = []
    try:
        data = data if data is not None else load_data()
    except (OSError, ValueError) as e:
        return {"today": today.isoformat(), "rows": [], "errors": [f"app-timeline.json not read: {type(e).__name__}"], "sched_err": None}
    try:
        steps = steps if steps is not None else load_steps()
    except (OSError, ValueError, KeyError) as e:
        steps, err = {}, [f"steps.json not read: {type(e).__name__}"]
    if dates is None:
        dates, sched_err = load_schedule()
    err += check(data, steps) if steps else []
    rows = []
    for r in data.get("rows", []) if isinstance(data, dict) else []:
        try:
            if only and only not in (r.get("steps") or []) and not (DATE_RE.match(only) and r.get("date", "") <= only <= (r.get("until") or r.get("date", ""))):
                continue
            state, new, why = row_state(r, steps, dates, today)
        except Exception as e:   # noqa: BLE001 — one bad row must not hide the others
            state, new, why = "slipped", None, f"row not read: {type(e).__name__}"
            r = {"date": str(r.get("date", "?")) if isinstance(r, dict) else "?", "what": str(r.get("what", "?")) if isinstance(r, dict) else "?", "steps": []}
        rows.append({**r, "state": state, "new": new.isoformat() if new else None, "why": why,
                     "titles": {i: (steps.get(i) or {}).get("title", "not in steps.json") for i in r.get("steps") or []},
                     "status": {i: (steps.get(i) or {}).get("status", "?") for i in r.get("steps") or []}})
    return {"today": today.isoformat(), "rows": rows, "errors": err, "sched_err": sched_err}


# ---- drawing ---------------------------------------------------------------------------------------------------------
CSS = """<style>
.tl{--tl-line:#8884;--tl-mut:#5f6368;--tl-card:#fff;--tl-today:#0b57d0;--tl-red:#b3261e;margin:0 0 1.25rem}
@media(prefers-color-scheme:dark){.tl{--tl-mut:#b0b4ba;--tl-card:#2a2e35;--tl-today:#8ab4f8;--tl-red:#f2b8b5}}
.tl h2{font-size:1.15rem;margin:.25rem 0 .25rem}.tl .tl-sub{color:var(--tl-mut);font-size:.875rem;margin:0 0 .6rem;line-height:1.4}
.tl ol{list-style:none;margin:0;padding:0;display:grid;gap:.5rem}
.tl li{background:var(--tl-card);border:1px solid var(--tl-line);border-radius:10px;padding:.6rem .75rem;display:grid;gap:.2rem .75rem;
  grid-template-columns:minmax(0,1fr) auto;grid-template-areas:"date state" "what what" "steps steps";align-items:baseline}
.tl li.tl-today{border-color:var(--tl-today);box-shadow:0 0 0 1px var(--tl-today)}
.tl li.tl-slipped{box-shadow:inset 5px 0 0 var(--tl-red)}
.tl li.tl-slipped.tl-today{box-shadow:inset 5px 0 0 var(--tl-red),0 0 0 1px var(--tl-today)}
.tl li.tl-shipped:not(.tl-today) .tl-what{color:var(--tl-mut)}
.tl .tl-sub small{display:block;font-size:.8125rem}
.tl .nw{white-space:nowrap}
.tl .tl-date{grid-area:date;font-weight:700;font-size:.9375rem;min-width:0;overflow-wrap:anywhere}
.tl .tl-date small{white-space:nowrap}
.tl .tl-date small{font-weight:400;color:var(--tl-today);font-size:.8125rem;margin-left:.35rem}
.tl .tl-what{grid-area:what;font-size:1rem;line-height:1.4;overflow-wrap:anywhere}
.tl .tl-steps{grid-area:steps;color:var(--tl-mut);font-size:.8125rem;overflow-wrap:anywhere}
.tl .tl-steps abbr{text-decoration:none;padding:0 .3em;border-radius:4px;background:var(--tl-line);margin-right:.3rem;white-space:nowrap}
.tl .tl-state{grid-area:state;font-size:.875rem;font-weight:600;white-space:nowrap;text-align:right}
.tl .tl-state.s-slipped{color:var(--tl-red)}
.tl .tl-new{display:block;font-weight:700;white-space:nowrap}
.tl .tl-dbg{grid-area:auto/1/auto/-1;font:.8125rem/1.4 ui-monospace,Consolas,monospace;color:var(--tl-mut);overflow-wrap:anywhere}
.tl .tl-err{color:var(--tl-red);font-size:.875rem}
@media(min-width:720px){.tl li{grid-template-columns:9.5rem minmax(0,44rem) minmax(8rem,1fr);grid-template-areas:"date what state" "date steps state"}
  .tl .tl-state{text-align:left;white-space:normal}.tl .tl-new{display:inline;margin-left:.35rem}}
</style>"""

DEBUG_JS = """<script>(function(){var m=/[?&]debug=([^&#]*)/.exec(location.search),v=m?decodeURIComponent(m[1]).split(','):[];
if(v.indexOf('timeline')<0&&v.indexOf('1')<0)return;
document.querySelectorAll('.tl .tl-dbg').forEach(function(e){e.hidden=false});
var d=document.getElementById('tl-data');try{console.log('[timeline]',JSON.parse(d.textContent))}catch(e){console.log('[timeline] data not read',e)}})();</script>"""


def panel(model, standalone_link=True):
    """The panel's HTML (a <section>), for the hub and for app-timeline.html. Escapes everything from the data files."""
    e = html.escape
    today = day(model["today"])
    lis = []
    for r in model["rows"]:
        try:
            d0 = day(r["date"])
            when = e(r["label"]) if r.get("label") else (f'<span class="nw">{e(short(d0))}</span>' + (f' – <span class="nw">{e(short(day(r["until"])))}</span>' if r.get("until") else ""))
            is_today = d0 <= today <= day(r.get("until") or r["date"]) and not r.get("label")
        except (ValueError, KeyError, TypeError):
            when, is_today = e(str(r.get("date", "?"))), False
        mark, word = STATES.get(r["state"], ("?", r["state"]))
        new = f'<span class="tl-new">→ ~{e(short(day(r["new"])))}</span>' if r.get("new") and r["state"] == "slipped" else ""
        steps = "".join(f'<abbr title="{e(r["titles"].get(i, ""))} · {e(r["status"].get(i, "?"))}">{e(i)}</abbr>' for i in r.get("steps") or []) or "nothing new"
        lis.append(f'<li class="tl-{e(r["state"])}{" tl-today" if is_today else ""}">'
                   f'<span class="tl-date">{when}{"<small>today</small>" if is_today else ""}</span>'
                   f'<span class="tl-what">{e(r.get("what", ""))}</span>'
                   f'<span class="tl-steps">From: {steps}</span>'
                   f'<span class="tl-state s-{e(r["state"])}"><span aria-hidden="true">{mark}</span> {e(word)}{new}</span>'
                   f'<span class="tl-dbg" hidden>[timeline] {e(r.get("why", ""))}</span></li>')
    errs = "".join(f'<p class="tl-err">{e(x)}</p>' for x in model["errors"] + ([model["sched_err"]] if model.get("sched_err") else []))
    link = ' · <a href="app-timeline.html">open on its own</a>' if standalone_link else ""
    blob = json.dumps(model, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return (CSS + f'<section class="tl" aria-labelledby="tl-h"><h2 id="tl-h">On the app — by day</h2>'
            f'<p class="tl-sub">✅ shipped · 🟡 in progress · ⏳ planned · 🔴 slipped (new date)'
            f'<small>States live from steps.json and the scheduler · rows from build/app-timeline.json · worked out {e(time.strftime("%H:%M"))}{link}</small></p>{errs}'
            f'<ol>{"".join(lis) or "<li>No rows yet.</li>"}</ol>'
            f'<script type="application/json" id="tl-data">{blob}</script>{DEBUG_JS}</section>')


def page(model):
    return ('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>On the app — by day</title><meta http-equiv="refresh" content="60"><style>:root{--bg:#f6f4f1;--fg:#222}'
            '@media(prefers-color-scheme:dark){:root{--bg:#1e2126;--fg:#eee}}body{background:var(--bg);color:var(--fg);font:100%/1.4 system-ui,sans-serif;'
            'margin:0 auto;padding:12px 16px;max-width:1000px}a{color:inherit}a:focus-visible{outline:3px solid #0b57d0}</style>'
            '<p><a href="index.html">← live hub</a></p>' + panel(model, standalone_link=False) + '</html>')


_cache = {"t": 0, "key": None, "html": ""}


def write_page(m, out=OUT):
    """Atomic, per-thread temp name, retried while Windows holds the file (a browser); never leaves a .tmp behind."""
    import threading
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    tmp = out / f"app-timeline.html.{os.getpid()}.{threading.get_ident()}.tmp"
    try:
        tmp.write_text(page(m), encoding="utf-8")
        for i in range(20):
            try:
                os.replace(tmp, out / "app-timeline.html"); return True
            except PermissionError:
                time.sleep(0.05 * (i + 1))
        return False
    except OSError:
        return False
    finally:
        try:
            tmp.unlink()
        except OSError:
            pass


def hub_panel():
    """For live.py's hub: the panel, worked out again at most every CACHE_S seconds or when a data file changes. Never raises."""
    try:
        key = tuple(p.stat().st_mtime if p.exists() else 0 for p in (DATA, STEPS)) + (dt.date.today().isoformat(),)
        if _cache["html"] and key == _cache["key"] and time.time() - _cache["t"] < CACHE_S:
            return _cache["html"]
        m = build()
        h = panel(m)
        write_page(m)
        _cache.update(t=time.time(), key=key, html=h)
        return h
    except Exception as e:   # noqa: BLE001 — the hub must always draw
        return f'<section class="tl"><h2>On the app — by day</h2><p>Not drawn this time ({html.escape(type(e).__name__)}).</p></section>'


# ---- tests -----------------------------------------------------------------------------------------------------------
def fx():
    steps = {"A": {"status": "done", "title": "A"}, "B": {"status": "in progress", "title": "B"}, "C": {"status": "planned", "title": "C"},
             "D": {"status": "owner check", "title": "D"}, "E": {"status": "planned", "title": "E <b>&"}}
    dates = {"B": {"end": "2026-12-21"}, "C": {"end": "2026-12-24"}, "E": {"end": "2026-12-22", "slipped": True}}
    return steps, dates


def selftest():
    ok = True

    def chk(label, cond):
        nonlocal ok
        print(("ok  " if cond else "BAD ") + label); ok &= bool(cond)
    steps, dates = fx()
    T = day("2026-12-21")
    S = lambda r, t=T, d=dates: row_state(r, steps, d, t)
    chk("all steps done / owner check → shipped", S({"date": "2026-12-22", "steps": ["A", "D"]})[0] == "shipped")
    chk("a step in progress → in progress", S({"date": "2026-12-21", "steps": ["B"]})[0] == "progress")
    chk("one shipped, one planned → in progress", S({"date": "2026-12-25", "steps": ["A", "C"]})[0] == "progress")
    chk("planned, scheduler on time → planned", S({"date": "2026-12-24", "steps": ["C"]})[0] == "planned")
    st, new, _ = S({"date": "2026-12-23", "steps": ["C"]})
    chk("scheduler dates a step later than the row → slipped + the new date", st == "slipped" and new == day("2026-12-24"))
    chk("until counts as the row's end (range not slipped)", S({"date": "2026-12-23", "until": "2026-12-24", "steps": ["C"]})[0] == "planned")
    chk("day passed, not shipped → slipped", S({"date": "2026-12-20", "steps": ["B"]}, d={})[0] == "slipped")
    chk("scheduler marks the step slipped → slipped (no earlier 'new' date)", S({"date": "2026-12-30", "steps": ["E"]})[:2] == ("slipped", None))
    chk("hand mark 'shipped' wins (one part of a step)", S({"date": "2026-12-21", "steps": ["B"], "shipped": "2026-12-21"})[0] == "shipped")
    chk("no steps: past → shipped, today → in progress, later → planned",
        [S({"date": x, "steps": []})[0] for x in ("2026-12-20", "2026-12-21", "2026-12-22")] == ["shipped", "progress", "planned"])
    chk("unknown step id → not shipped, never a crash", S({"date": "2026-12-25", "steps": ["ZZ"]})[0] == "planned")
    data = {"schema": 1, "rows": [{"date": "2026-12-22", "what": "x", "steps": ["A"]}, {"date": "2026-12-21", "what": "", "steps": ["ZZ"], "colour": 1},
                                  {"date": "2026-02-30", "what": "y", "steps": []}, {"date": "2026-12-25", "until": "2026-12-24", "what": "z", "steps": ["C", "C"]}]}
    E = check(data, steps)
    for want in ("out of date order", "what must be", "`ZZ` not in steps.json", "unknown field `colour`", "not a real day", "until is before date", "named twice"):
        chk(f"--check finds: {want}", any(want in x for x in E))
    chk("--check passes the real app-timeline.json", not check(load_data(), load_steps()) or print("  " + "\n  ".join(check(load_data(), load_steps()))))
    m = build(today=T, data={"schema": 1, "rows": [{"date": "2026-12-21", "what": "<script>alert(1)</script>", "steps": ["E"]},
                                                   {"date": "2026-12-23", "what": "ok", "steps": ["C"]}]}, steps=steps, dates=dates)
    h = panel(m)
    chk("panel escapes data text (no raw <script> from the file)", "<script>alert" not in h and "&lt;script&gt;" in h)
    chk("panel escapes step titles", "E &lt;b&gt;&amp;" in h)
    chk("panel marks today's row", "tl-today" in h and "<small>today</small>" in h)
    chk("slipped row shows its new date", "→ ~Thu 24 Dec" in h)
    chk("debug lines hidden by default, ?debug=timeline opens them", 'class="tl-dbg" hidden' in h and "timeline" in DEBUG_JS)
    chk("embedded data cannot close its script tag", "</script>alert" not in h.split('id="tl-data">')[1].split("</script>")[0])
    chk("--only keeps the rows of one step", [r["what"] for r in build(today=T, data={"schema": 1, "rows": [
        {"date": "2026-12-21", "what": "a", "steps": ["B"]}, {"date": "2026-12-22", "what": "b", "steps": ["C"]}]}, steps=steps, dates=dates, only="C")["rows"]] == ["b"])
    bad = build(today=T, data={"schema": 1, "rows": [{"date": "nope", "what": "x", "steps": []}, {"date": "2026-12-22", "what": "y", "steps": []}]}, steps=steps, dates=dates)
    chk("a bad row is shown, the others still drawn", len(bad["rows"]) == 2 and bad["errors"] and panel(bad))
    dd, why = load_schedule(Path(tempfile.gettempdir()))
    chk("schedule failure → no dates + a reason (states from status only)", dd == {} and isinstance(why, str) and why)
    print(("PASS" if ok else "FAIL") + ": timeline selftest")
    return 0 if ok else 1


def page_check(shots=None):
    """The page at the layout-check sizes (C13), light + dark, 100/125/200 % text, debug on and off. CPU only (--disable-gpu)."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("page-check: playwright not installed (pip install playwright)"); return 2
    import importlib.util
    spec = importlib.util.spec_from_file_location("lc_sizes", ROOT / "tools/layout-check/check.py")
    lc = importlib.util.module_from_spec(spec); spec.loader.exec_module(lc)
    sizes = [(c, w, h) for c, a in lc.MATRIX.items() for (w, h) in a] + [(c, h, w) for c, a in lc.MATRIX.items() if c != "desktop" for (w, h) in a]
    steps, dates = fx()
    steps = {**steps, "LONGSTEPID": {"status": "planned", "title": "a very long step title " * 4}}
    rows = [{"date": "2026-12-20", "what": "Nothing new on screen: the Short's final pictures render on the laptop", "steps": []},
            {"date": "2026-12-21", "what": "Seven Ch 6–7 cards get a 3D question on the new trunk slice (app v37 + v38)", "steps": ["A", "D"]},
            {"date": "2026-12-21", "until": "2026-12-22", "what": "The Short plays in the app", "steps": ["B"]},
            {"date": "2026-12-23", "what": "New 3D scenes: growth strip and diaphragm — the Ch 6–8 set is done", "steps": ["C", "LONGSTEPID", "A", "D", "B"]},
            {"date": "2026-12-30", "what": "Supercalifragilisticexpialidociousandthensomemorewordsthatneverbreak", "steps": ["E"]},
            {"date": "2027-01-03", "label": "~early Jan", "what": "Embryo map in 2D (Rings) and side view with a day slider; Trace a cell; your checks → milestone done", "steps": ["C"]}]
    m = build(today=day("2026-12-21"), data={"schema": 1, "rows": rows}, steps=steps, dates=dates)
    d = Path(tempfile.mkdtemp(prefix="timeline-page-")); f = d / "app-timeline.html"
    f.write_text(page(m), encoding="utf-8")
    probe = """() => {const de=document.documentElement,bad=[];if(de.scrollWidth>de.clientWidth+1)bad.push('page wider than the screen: '+de.scrollWidth+' > '+de.clientWidth);
      for(const e of document.querySelectorAll('.tl li > span, .tl h2, .tl p')){const r=e.getBoundingClientRect();if(!r.width)continue;
        if(r.right>de.clientWidth+1)bad.push('spills right: '+e.textContent.trim().slice(0,30));
        const fs=parseFloat(getComputedStyle(e).fontSize);if(fs<12.5)bad.push('text < 13 px: '+e.textContent.trim().slice(0,20));}
      for(const li of document.querySelectorAll('.tl li')){const k=[...li.children].filter(c=>!c.hidden).map(c=>c.getBoundingClientRect());
        for(let i=0;i<k.length;i++)for(let j=i+1;j<k.length;j++){const a=k[i],b=k[j];if(a.width&&b.width&&a.left<b.right-1&&b.left<a.right-1&&a.top<b.bottom-1&&b.top<a.bottom-1)bad.push('row parts overlap: '+li.textContent.slice(0,30));}}
      return [...new Set(bad)];}"""
    issues, n = [], 0
    if shots:
        Path(shots).mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--disable-gpu"], **({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {}))
        for scheme in ("light", "dark"):
            for zoom in (100, 125, 200):
                for cls, w_, h_ in sizes if zoom != 200 else [s for s in sizes if s[1] in (360, 640, 768, 1280)]:
                    for dbg in ("", "?debug=timeline"):
                        pg = b.new_page(viewport={"width": w_, "height": h_}, color_scheme=scheme)
                        pg.goto(f.as_uri() + dbg)
                        pg.add_style_tag(content=f"html{{font-size:{zoom}%}}")
                        shown = pg.evaluate("[...document.querySelectorAll('.tl-dbg')].filter(e=>!e.hidden).length")
                        if bool(dbg) != (shown == len(rows)):
                            issues.append(f"{cls} {w_}x{h_} {zoom}% {scheme}{dbg}: {shown} debug lines shown")
                        for x in pg.evaluate(probe):
                            issues.append(f"{cls} {w_}x{h_} {zoom}% {scheme}{dbg}: {x}")
                        if shots and zoom == 100 and not dbg:
                            pg.screenshot(path=str(Path(shots) / f"timeline-{cls}-{w_}x{h_}-{scheme}.png"), full_page=True)
                        n += 1
                        pg.close()
        b.close()
    for x in issues[:40]:
        print("  " + x)
    print(f"{'PASS' if not issues else 'FAIL'}: timeline page {n} views, {len(issues)} issues")
    return 1 if issues else 0


def main(argv):
    a = list(argv)

    def opt(k):
        if k in a:
            i = a.index(k)
            if i + 1 >= len(a):
                raise SystemExit(f"{k} needs a value")
            v = a[i + 1]; del a[i:i + 2]; return v
        return None

    def flag(k):
        if k in a:
            a.remove(k); return True
        return False
    if flag("--selftest"):
        return selftest()
    if flag("--page-check"):
        return page_check(opt("--shots"))
    if flag("--check"):
        try:
            E = check(load_data(), load_steps())
        except (OSError, ValueError) as e:
            E = [f"not read: {e}"]
        for x in E:
            print("ERROR " + x)
        print(f"{'PASS' if not E else 'FAIL'}: app-timeline.json · {len(E)} errors")
        return 1 if E else 0
    today, only = opt("--today"), opt("--only")
    dry, debug = flag("--dry-run"), flag("--debug")
    flag("--preview")
    if a:
        print(f"unknown options: {' '.join(a)}\n\n{__doc__}"); return 2
    m = build(today=day(today) if today else None, only=only)
    for x in m["errors"] + ([m["sched_err"]] if m["sched_err"] else []):
        print("WARN " + x)
    for r in m["rows"]:
        mark, word = STATES.get(r["state"], ("?", r["state"]))
        print(f"{r.get('label') or r['date']:<11} {mark} {word:<11}{(' → ~' + r['new']) if r['new'] else '':<14} {r['what']}  [{', '.join(r.get('steps') or []) or '—'}]")
        if debug:
            print(f"  [timeline] {r['why']}")
    if not dry:
        write_page(m)
        print(f"timeline: {OUT / 'app-timeline.html'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
