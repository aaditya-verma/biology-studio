#!/usr/bin/env python3
"""Biology Studio — "Cowork lane": what the Cowork chats are drafting (TCL). Owner doc: tools/live/README.md § Cowork lane.
Cowork chats run in the Claude app and only write to Studio home handoff/<step>/, so the status page (8802) reads the file times there.
READ-ONLY: this file never writes, moves or deletes anything in handoff/. progress.py puts the panel on the status page and gives credit
for finished drafts.

  python tools/live/cowork.py                    write out/live/cowork.html and print the rows
  python tools/live/cowork.py --dry-run          print only           --debug   also print why each row has its state
  python tools/live/cowork.py --only cb5         one folder           --json    the rows as data
  python tools/live/cowork.py --home DIR         another Studio home (default: the first folder above this repo that has handoff/)
  python tools/live/cowork.py --selftest         the rules on a fake handoff/ with known answers
  python tools/live/cowork.py --page-check [--shots DIR]     every layout size, light + dark, 100/125/200 % text
--preview is accepted and changes nothing (already fast). Page debug: ?debug=cowork (or ?debug=1).

A folder's state, first match wins:
  working     a file changed < WORKING_MIN ago, unless the README is finished (or says Committed) and was written last
  committed   its README starts with "Committed", or its step in steps.json is closed
  done        its README has a Paste / Next / End section with a paste-in (a quote or code block), and it does not say it is half way ("8 of 15", "chat 2 of 2" next)
  quiet       everything else
"""
import datetime as dt, html, json, os, re, sys, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "out" / "live"
STEPS = "studio-docs/build/steps.json"
WINDOW_H = 24          # EDIT: the panel lists folders changed in the last … hours
WORKING_MIN = 30       # EDIT: a file changed less than … minutes ago = working
SETTLE_MIN = 2         # EDIT: files copied together with the README may be this many minutes newer than it
CACHE_S = 20           # EDIT: the folder is read again at most this often (the page redraws every 5 s)
CLOSED = ("done", "owner check")
SKIP = re.compile(r"^(~\$|\.)|^(desktop\.ini|thumbs\.db)$|\.(tmp|partial|crdownload)$", re.I)      # EDIT: files that say nothing about work
WORDS = {"working": "working", "done": "done — waiting for commit", "quiet": "quiet", "committed": "committed"}      # EDIT: the words on the page
ORDER = ("working", "done", "quiet", "committed")
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass


# ---- reading ---------------------------------------------------------------------------------------------------------
def find_home(root=ROOT):
    """Studio home: the first folder above the repo that has handoff/. None on GitHub's machines."""
    return next((up for up in Path(root).resolve().parents if (up / "handoff").is_dir()), None)


def files_of(folder):
    """[(path inside the folder, time changed)]. Links are not followed; a file that vanishes while we look is skipped."""
    out, todo = [], [Path(folder)]
    while todo:
        d = todo.pop()
        try:
            with os.scandir(d) as it:
                for e in it:
                    try:
                        if SKIP.search(e.name):
                            continue
                        if e.is_dir(follow_symlinks=False):
                            todo.append(Path(e.path))
                        elif e.is_file(follow_symlinks=False):
                            name = Path(e.path).relative_to(folder).as_posix().encode("utf-8", "replace").decode()      # Windows allows names that are not valid text
                            out.append((name, e.stat(follow_symlinks=False).st_mtime))
                    except OSError:
                        continue
        except OSError:
            continue
    return out


def read_readme(text):
    """What the README says about itself: {title, ids, part, committed, paste}"""
    lines = (text or "").lstrip("\ufeff").splitlines()
    title = next((re.sub(r"^[#>\s*]+", "", x).strip() for x in lines if x.strip(" #>*")), "")
    part = next(((int(a), int(b)) for a, b in re.findall(r"\b(\d+)\s*(?:\w+ )?of\s+(\d+)\b", title) if int(a) < int(b)), None)
    paste, inside, fence = None, None, False
    for ln in lines:
        h = None if fence else re.match(r"(#{1,6})\s+(.*)", ln)
        if ln.lstrip().startswith(("```", "~~~")):
            if inside and not fence:
                paste = paste or inside[1]
            fence = not fence
        elif h:
            level = len(h[1])
            if re.match(r"(\d+[.·)]?\s*)?\W*(paste|next|end)\b", h[2], re.I):      # EDIT: the headings that hold a paste-in
                inside = (level, h[2])
                more = re.search(r"\bchat (\d+) of (\d+)", h[2], re.I)      # the next chat still works on this draft
                if more and int(more[1]) > 1:
                    part = part or (int(more[1]) - 1, int(more[2]))
            elif inside and level <= inside[0]:
                inside = None
        elif inside and not fence and re.match(r"\s*>\s*\S", ln):
            paste = paste or inside[1]
    head = re.split(r"\s[—–-]\s", title, maxsplit=1)
    return {"title": title, "ids": re.split(r"\s*\+\s*", head[0]) if len(head) > 1 else [], "part": part,
            "committed": bool(re.match(r"committed\b", title, re.I)), "paste": paste}


_cache = {}


def folders(home, now=None):
    """Every handoff/<folder> as it is on disk, whatever its age: [{folder, files, readme, readme_at, cards}]"""
    top = Path(home) / "handoff"
    if now is None and _cache.get("top") == top and 0 <= time.time() - _cache["t"] < CACHE_S:
        return _cache["data"]
    out = []
    try:
        dirs = sorted(e.name for e in os.scandir(top) if e.is_dir(follow_symlinks=False) and not SKIP.search(e.name))
    except OSError:
        dirs = []
    for name in dirs:
        files = files_of(top / name)
        rd = next((x for x in files if x[0].lower() == "readme.md"), None)
        try:
            text = (top / name / rd[0]).read_text(encoding="utf-8", errors="replace") if rd else ""
        except OSError:
            text = ""
        out.append({"folder": name.encode("utf-8", "replace").decode(), "files": files, "readme": read_readme(text), "readme_at": rd[1] if rd else None,
                    "cards": sorted(m[1] for m in (re.fullmatch(r"cards/(E\d\d\.\d\d\.\d\d)\.json", f) for f, _ in files) if m)})
    if now is None:
        _cache.update(top=top, t=time.time(), data=out)
    return out


def steps_for(f, ids):
    """The step ids this folder belongs to; ids = every id in steps.json. Exact names only: a near miss would credit the wrong step."""
    low = {i.lower(): i for i in ids}
    name = f["folder"].lower()
    script = name + "p" if re.fullmatch(r"s\d+e\d+", name) else ""      # s1e04 = the script of S1E04
    x1 = "x1." + name[5:] if re.fullmatch(r"x1-ch\d\d", name) else ""
    hit = [low[x] for x in (name, script, x1) if x in low]
    return hit[:1] or list(dict.fromkeys(low[x.lower()] for x in f["readme"]["ids"] if x.lower() in low))


def state_of(f, status, now):
    """(state, why). status: the status words of its steps in steps.json."""
    r, newest = f["readme"], max((t for _, t in f["files"]), default=0)
    ago = max(0, now - newest) / 60
    done = bool(r["paste"]) and not r["part"]
    if ago < WORKING_MIN and not ((done or r["committed"]) and newest <= f["readme_at"] + SETTLE_MIN * 60):
        return "working", f"a file changed {ago:.0f} min ago" + (", after the finished README" if done or r["committed"] else "")
    if r["committed"]:
        return "committed", "its README starts with Committed"
    if status and all(s in CLOSED for s in status):
        return "committed", "its step is closed in steps.json"
    if done:
        return "done", f"README section “{r['paste']}” has a paste-in"
    return "quiet", f"nothing changed for {ago:.0f} min; " + (f"README says {r['part'][0]} of {r['part'][1]}" if r["part"] else "no paste-in in the README" if r["title"] else "no README")


def scan(home, steps=None, now=None, only=None):
    """The rows of the panel: folders with a file changed in the last WINDOW_H hours. steps: {id: status}, None = steps.json not read."""
    now_, rows = now or time.time(), []
    for f in folders(home, now):
        if not f["files"] or (only and f["folder"].lower() != only.lower()):
            continue
        name, at = max(f["files"], key=lambda x: (x[1], x[0]))
        if now_ - at >= WINDOW_H * 3600:
            continue
        ids = steps_for(f, steps or {})
        state, why = state_of(f, [steps[i] for i in ids], now_)
        rows.append({"folder": f["folder"], "ids": ids, "status": [steps[i] for i in ids], "title": f["readme"]["title"], "part": f["readme"]["part"], "state": state, "why": why,
                     "newest": name, "at": at, "mins": int(max(0, now_ - at) // 60), "hour": sum(now_ - t < 3600 for _, t in f["files"]), "files": len(f["files"])})
    return sorted(rows, key=lambda r: (ORDER.index(r["state"]), r["mins"], r["folder"]))


def drafts(home, steps, now=None):
    """For progress.py: finished drafts of any age that are not committed: {"steps": {step id: folder}, "cards": {card id: folder, for folders with no step row}}"""
    out = {"steps": {}, "cards": {}}
    for f in folders(home, now):
        if not f["files"]:
            continue
        ids = steps_for(f, steps)
        if state_of(f, [steps[i] for i in ids], now or time.time())[0] == "done":
            out["steps"].update({i: f["folder"] for i in ids if steps[i] not in CLOSED})
            if not ids:
                out["cards"].update({c: f["folder"] for c in f["cards"]})
    return out


def read_steps(root=ROOT):
    try:
        doc = json.loads((Path(root) / STEPS).read_text(encoding="utf-8"))
        return {s["id"]: str(s.get("status")) for s in doc["steps"] if isinstance(s, dict) and isinstance(s.get("id"), str)}
    except (OSError, ValueError, KeyError, TypeError):
        return None


# ---- drawing ---------------------------------------------------------------------------------------------------------
CSS = """<style>
.cw{--cw-line:#d0d7de;--cw-mut:#57606a;--cw-link:#0550ae;--cw-work:#116329;--cw-done:#0550ae;--cw-quiet:#57606a;--cw-warn:#8a4600;font-size:1rem;line-height:1.4;overflow-wrap:anywhere;container-type:inline-size}
@media(prefers-color-scheme:dark){.cw{--cw-line:#3d444d;--cw-mut:#a5afb9;--cw-link:#79b8ff;--cw-work:#56d364;--cw-done:#79b8ff;--cw-quiet:#a5afb9;--cw-warn:#e3b341}}
.cw h2{font-size:1.0625rem;margin:0 0 .5rem;scroll-margin-top:.75rem}
.cw h2:focus-visible,.cw .cw-jump:focus-visible{outline:3px solid var(--cw-link);outline-offset:2px;border-radius:.25rem}
.cw p{margin:.25rem 0}
.cw .cw-s{color:var(--cw-mut);font-size:.8125rem}
.cw .cw-warn{color:var(--cw-warn);font-size:.875rem}
.cw ul{list-style:none;margin:.5rem 0;padding:0}
.cw li{display:grid;grid-template-columns:minmax(0,1fr);gap:.25rem .75rem;padding:.625rem 0;border-top:1px solid var(--cw-line);font-size:.875rem}
.cw code{background:none;padding:0;font:600 .875rem ui-monospace,Consolas,monospace}
.cw .cw-st{justify-self:start;border:1px solid currentColor;border-radius:1rem;padding:.0625rem .625rem;font-size:.8125rem;font-weight:600}
.cw .cw-working{color:var(--cw-work)}.cw .cw-done{color:var(--cw-done)}.cw .cw-quiet{color:var(--cw-quiet);border-style:dashed}.cw .cw-committed{color:var(--cw-mut);border-style:dotted}
.cw .cw-jump{display:inline-flex;flex-wrap:wrap;gap:0 .3em;align-items:center;min-height:44px;color:var(--cw-link)}
.cw .cw-dbg{display:none;font:.8125rem/1.4 ui-monospace,Consolas,monospace;color:var(--cw-mut)}
.cw-debug .cw .cw-dbg{display:block;grid-column:1/-1}
/* by the width of the panel in text sizes, as in How far along: phone = stacked, from 30rem the state sits at the right, from 50rem one line per folder */
@container (min-width:30rem){.cw li{grid-template-columns:minmax(0,1fr) auto;align-items:start}.cw .cw-st{justify-self:end;grid-column:2;grid-row:1}.cw .cw-f{grid-column:1/-1}}
@container (min-width:50rem){.cw li{grid-template-columns:minmax(0,1fr) 14rem minmax(0,1fr)}.cw .cw-f{grid-column:3;grid-row:1}.cw .cw-st{grid-column:2;justify-self:start}}
</style>"""

# As in progress.py: runs once on the first load; the page body is swapped every few seconds, so the debug class sits on <html> and focus is put back.
JS = """<script>(function(){var d=document,h=d.documentElement,m=/[?&]debug=([^&#]*)/.exec(location.search),v=m?decodeURIComponent(m[1]).split(','):[];
if(v.indexOf('cowork')>=0||v.indexOf('1')>=0){h.classList.add('cw-debug');try{console.log('[cowork]',JSON.parse(d.getElementById('cw-data').textContent))}catch(e){console.log('[cowork] data not read',e)}}
var root=d.getElementById('live-root'),key=null;if(!root||!window.MutationObserver)return;
function name(x){x=x&&x.closest?x.closest('.cw-jump,#cw-h'):null;return !x?null:x.id==='cw-h'?'#cw-h':'.cw-jump'}
d.addEventListener('focusin',function(e){key=name(e.target)});
d.addEventListener('pointerdown',function(e){if(!name(e.target))key=null});
new MutationObserver(function(){if(!key||(d.activeElement&&d.activeElement!==d.body))return;var e=d.querySelector(key);if(e)e.focus({preventScroll:true})}).observe(root,{childList:true});})();</script>"""

esc = lambda s: html.escape(str(s if s is not None else ""))


def span(mins):
    return f"{mins}m" if mins < 60 else f"{mins // 60}h" + (f" {mins % 60}m" if mins % 60 else "")


def words(r):
    return WORDS[r["state"]] + (f" {span(r['mins'])}" if r["state"] == "quiet" else "")


def label(r):
    return " + ".join(r["ids"]) or (r["folder"].upper() if re.fullmatch(r"[a-z]{1,3}\d+[a-z]?", r["folder"]) else r["folder"])


def about(r):
    """The README's title without the id in front and without the words the state already says."""
    t = re.sub(rf"^({re.escape(label(r))}|{re.escape(r['folder'])})(\s+[—–-])?\s+", "", r["title"], flags=re.I)
    t = re.sub(r"\s*\((draft|parked)[^()]*\)$", "", t)
    return t if len(t) <= 100 else t[:99].rstrip() + "…"


def step_note(r, known=True):
    if not known:
        return "step not checked: the step list was not read"
    return f"step list: {', '.join(dict.fromkeys(r['status']))}" if r["ids"] else "not in the step list yet"


def row_li(r, known):
    t = dt.datetime.fromtimestamp(r["at"], IST)
    return (f'<li><span class="cw-n"><code>{esc(label(r))}</code> {esc(about(r))}<br><span class="cw-s">{esc(step_note(r, known))}</span></span>'
            f'<span class="cw-st cw-{r["state"]}">{esc(words(r))}</span>'
            f'<span class="cw-f">Newest: {esc(r["newest"])}<br><span class="cw-s">{t.day} {t:%b}, {t:%H:%M} · {r["hour"]} file{"" if r["hour"] == 1 else "s"} changed in the last hour</span></span>'
            f'<span class="cw-dbg">[cowork] handoff/{esc(r["folder"])} · {esc(r["why"])} · {r["files"]} files · rules: tools/live/cowork.py</span></li>')


def summary(rows):
    n = {s: sum(r["state"] == s for r in rows) for s in ORDER}
    return " · ".join(f"{n[s]} {WORDS[s]}" for s in ORDER if n[s]) or f"nothing changed in the last {WINDOW_H} h"


def panel(rows, cls="card", error=None, known=True, at=None):
    at = at or dt.datetime.now(IST).strftime("%H:%M")
    head = f'{CSS}<section class="{cls} cw" aria-labelledby="cw-h"><h2 id="cw-h" tabindex="-1">Cowork lane</h2>'
    blob = json.dumps(rows or [], ensure_ascii=False).replace("<", "\\u003c")
    tail = f'<script type="application/json" id="cw-data">{blob}</script>{JS}</section>'
    if error:
        return head + f'<p class="cw-warn">— {esc(error)}</p>' + tail
    body = f'<ul role="list">{"".join(row_li(r, known) for r in rows)}</ul>' if rows else ""
    return (head + f"<p>{esc(summary(rows))}</p>" + ("" if known else '<p class="cw-warn">steps.json not read: a committed draft may still show as waiting</p>') + body
            + f'<p class="cw-s">Hand-off folders changed in the last {WINDOW_H} h, from file times only: a chat that is thinking writes nothing, so quiet does not mean stopped. Read {esc(at)}.</p>' + tail)


def ticker_parts(root=ROOT, home=None):
    """(panel, line for the top of the page). Never raises: the status page must always draw."""
    try:
        home = home or find_home(root)
        if not home:
            return panel([], error="no handoff folder on this computer"), ""
        steps = read_steps(root)
        rows = scan(home, steps)
        return panel(rows, known=steps is not None), f'<p class="cw"><a class="cw-jump" href="#cw-h">Cowork lane: <b>{esc(summary(rows))}</b></a></p>'
    except Exception as e:   # noqa: BLE001
        return panel([], error=f"not read ({type(e).__name__})"), ""


def page(body):
    return ('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Cowork lane</title>'
            '<style>:root{color-scheme:light dark;--bg:#fff;--fg:#1b1f23}@media(prefers-color-scheme:dark){:root{--bg:#161b22;--fg:#e6edf3}}'
            'body{background:var(--bg);color:var(--fg);font:100%/1.4 system-ui,sans-serif;margin:0 auto;padding:12px 16px;max-width:1100px}</style><div id="live-root">' + body + "</div></html>")


# ---- tests -----------------------------------------------------------------------------------------------------------
NOW = dt.datetime(2026, 12, 25, 20, 48, tzinfo=IST).timestamp()
PASTE = "\n## Paste into the lock-lane chat\n> Commit it.\n"


def fx(home):
    """A fake Studio home. {folder: {file: (minutes ago, text)}}"""
    part = "# CB5 — Ch 1 cards: 8 of 15 (draft, not committed)\n"
    tree = {
        "cb5": {"README.md": (78, part + "## Notes for the lock-lane commit (after chat 2)\n- none\n"), "cards/E01.01.01.json": (78, "{}"), "chat2-prompt.md": (77, "> go")},
        "cb3": {"README.md": (113, "# CB3 — Ch 13 heart cards: 16 of 16 (draft, not committed)\n## Next prompts\n1. x\n" + PASTE), "owner-questions.json": (113, "[]")},
        "c4a": {"README.md": (1000, "# C4A — 2 Ch 2 cards\n## Next prompt\n```\ngo\n```\n"), "cards/E02.01.01.json": (1000, "{}"), "cards/E02.01.02.json": (1000, "{}"), "cards/notes.json": (1000, "{}")},
        "c3bc": {"README.md": (3000, "# C3B + C3C — 10 cards\n## Next chat\n> go\n")},
        "s1e04": {"README.md": (20, "# S1E04 Body axes — script hand-off\n" + PASTE), "script.json": (19, "{}")},
        "s1e06": {"README.md": (90, "# S1E06 Disc — script hand-off\n" + PASTE), "script.json": (5, "{}")},
        "cb4": {"README.md": (29, "# CB4 — board\n## Lessons for the next chapter\n> a quote that is no paste-in\n"), "a.tmp": (1, "")},
        "cb6": {"README.md": (300, part.replace("CB5", "CB6") + "## Next chat: chat 2\n> go\n")},
        "x1-ch02": {"README.md": (60, "# X1 Ch 02 — research\n" + PASTE)},
        "old": {"README.md": (24 * 60, "# Old\n" + PASTE)},
        "gone": {"README.md": (30, "Committed 9e8f8b2, 21 Nov 2026\n" + PASTE)},
        "empty": {}, "bare": {"n & m.md": (59, "")},
        "two": {"README.md": (200, "# T1 + T2 — cards\n" + PASTE)},
        "t3": {"README.md": (200, "# T3 — cards\n## 9. **End of chat**\n~~~\ngo\n~~~\n"), "cards/E03.01.01.json": (200, "{}")},
        "t4": {"README.md": (200, "# T4 — cards\n## Endocardial cushions\n> a quote\n## Next\nnothing\n## Lessons\n> a quote\n")},
        "t5": {"README.md": (200, "# T5 — cards, chat 1\n## Next prompt — chat 2 of 2\n> go\n")},
        "t6": {"README.md": (200, "# T6 — cards: 13 of 13, chat 1 of 2\n" + PASTE)}, "t7": {"README.md": (200, "# T7 — 7 cards of 13\n" + PASTE)}, "t8": {"README.md": (200, "# T8 — Ch 3/4 cards (25/26 Dec)\n" + PASTE)},
        "rework": {"README.md": (900, "Committed abc\n"), "x.json": (1, "{}")}, "x1-ch03": {"README.md": (900, "# X1 Ch 03 — research\n" + PASTE), "x.json": (1, "{}")},
        "justdone": {"README.md": (3, "Committed abc\n"), "x.json": (4, "{}")},
        "s2-research": {"README.md": (400, "# <b>Season 2</b> research & more — hand-off\n### Next prompts\n#### 1\n> Plan it.\n")},
    }
    for d, files in tree.items():
        (Path(home) / "handoff" / d).mkdir(parents=True, exist_ok=True)
        for f, (ago, text) in files.items():
            p = Path(home) / "handoff" / d / f
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
            os.utime(p, (NOW - ago * 60,) * 2)
    (Path(home) / "handoff" / "queue.json").write_text("{}", encoding="utf-8")
    return {"CB3": "planned", "C3B": "planned", "C3C": "planned", "S1E04P": "planned", "S1E06P": "planned", "X1.02": "done", "CB4": "planned", "OLD": "planned", "T1": "done", "T2": "planned", "T3": "planned", "X1.03": "owner check"}


def _odd_names():
    """files_of on a folder with a name that is not valid text (written through a fake, as Linux and Windows differ in what they allow)."""
    from types import SimpleNamespace as N
    real, e = os.scandir, N(name="a\ud800.txt", path="d/a\ud800.txt", is_dir=lambda **k: False, is_file=lambda **k: True, stat=lambda **k: N(st_mtime=1))
    import contextlib
    os.scandir = lambda d: contextlib.nullcontext([e])
    try:
        return files_of("d")
    finally:
        os.scandir = real


def selftest():
    ok = True

    def chk(label_, cond):
        nonlocal ok
        print(("ok  " if cond else "BAD ") + label_); ok &= bool(cond)
    with tempfile.TemporaryDirectory(prefix="cowork-") as home:
        steps = fx(home)
        snap = lambda: sorted((p.as_posix(), p.stat().st_mtime_ns, p.stat().st_size) for p in Path(home).rglob("*"))
        before = snap()
        rows = scan(home, steps, NOW)
        by = {r["folder"]: r for r in rows}
        S = lambda f: by[f]["state"]
        chk("only folders with a file changed in the last 24 h; exactly 24 h is out; empty folders and loose files are out", set(by) == {"cb5", "cb3", "c4a", "s1e04", "s1e06", "cb4", "cb6", "x1-ch02", "gone", "bare", "s2-research", "two", "t3", "t4", "t5", "t6", "t7", "t8", "rework", "x1-ch03", "justdone"})
        chk("newest file and its age", by["cb5"]["newest"] == "chat2-prompt.md" and by["cb5"]["mins"] == 77 and words(by["cb5"]) == "quiet 1h 17m")
        chk("8 of 15 is not done, with or without a paste-in", S("cb5") == "quiet" and S("cb6") == "quiet")
        chk("16 of 16 with a paste-in = waiting for commit, matched to its step", S("cb3") == "done" and by["cb3"]["ids"] == ["CB3"] and words(by["cb3"]) == "done — waiting for commit")
        chk("a code block is a paste-in too; a deeper heading stays inside its section", S("c4a") == "done" and S("s2-research") == "done")
        chk("29 min = working; a quote under another heading is no paste-in; .tmp files are ignored", S("cb4") == "working" and by["cb4"]["newest"] == "README.md")
        chk("30 min is no longer working", state_of({"files": [("a", NOW - 1800)], "readme": read_readme(""), "readme_at": None}, [], NOW)[0] == "quiet")
        chk("finished 20 min ago = done, not working", S("s1e04") == "done")
        chk("a file changed well after the finished README = working again", S("s1e06") == "working")
        chk("files changed in the last hour", by["bare"]["hour"] == 1 and by["x1-ch02"]["hour"] == 0 and by["s1e04"]["hour"] == 2)
        chk("step closed, or README says Committed = committed", S("x1-ch02") == "committed" and S("gone") == "committed")
        chk("new files in a committed or closed folder = working again; just committed = committed", S("rework") == "working" and S("x1-ch03") == "working" and S("justdone") == "committed")
        chk("one of two steps closed is not committed; a numbered, bold End heading with ~~~ counts", S("two") == "done" and S("t3") == "done")
        chk("Endocardial is not End; a quote in the section after Next is no paste-in", S("t4") == "quiet")
        chk("half way in other words: next is chat 2 of 2, chat 1 of 2, 7 cards of 13; a slash is a chapter or a date", [S(x) for x in ("t5", "t6", "t7", "t8")] == ["quiet"] * 3 + ["done"])
        chk("s1e04 is its script step; no row = no id", by["s1e04"]["ids"] == ["S1E04P"] and by["cb5"]["ids"] == [] and about(by["s1e04"]).startswith("Body axes"))
        chk("order: working, done, quiet, committed", [ORDER.index(r["state"]) for r in rows] == sorted(ORDER.index(r["state"]) for r in rows))
        d = drafts(home, steps, NOW)
        chk("credit: finished drafts of any age, one folder may hold two steps; not the open, half or committed ones", d["steps"] == {"CB3": "cb3", "C3B": "c3bc", "C3C": "c3bc", "S1E04P": "s1e04", "OLD": "old", "T2": "two", "T3": "t3"})
        chk("credit: cards only of a finished draft with no step row", d["cards"] == {"E02.01.01": "c4a", "E02.01.02": "c4a"})
        chk("a file time in the future counts as now", state_of({"files": [("a", NOW + 9999)], "readme": read_readme(""), "readme_at": None}, [], NOW) == ("working", "a file changed 0 min ago"))
        h = panel(rows)
        chk("panel: CB5 row, state, newest file, step note, escaped title", all(x in h for x in ("<code>CB5</code>", "quiet 1h 17m", "chat2-prompt.md", "not in the step list yet", "&lt;b&gt;Season 2", "n &amp; m.md")) and "<b>Season" not in h)
        chk("nothing changed: says so", "nothing changed in the last 24 h" in panel([]))
        chk("steps.json not read: still drawn, with a warning", "steps.json not read" in panel(scan(home, None, NOW), known=False))
        chk("a file name that is not valid text never stops the page", "a?.txt" in str([x[0] for x in _odd_names()]))
        (Path(home) / "handoff/cb9").mkdir(); (Path(home) / "handoff/cb9/README.md").write_bytes(b"\xff\xfe\x00# \xff")
        chk("a README that is not text never breaks it", any(r["folder"] == "cb9" for r in scan(home, steps, time.time())))
        for p in sorted((Path(home) / "handoff/cb9").iterdir()):
            p.unlink()
        (Path(home) / "handoff/cb9").rmdir()
        chk("READ-ONLY: nothing in the folder changed", [x for x in snap() if not x[0].endswith("/handoff")] == [x for x in before if not x[0].endswith("/handoff")])
        chk("no handoff folder: a panel that says so, no line", "no handoff folder" in ticker_parts("/no-such-place/repo")[0] and ticker_parts("/no-such-place/repo")[1] == "")
    print(("PASS" if ok else "FAIL") + ": cowork selftest")
    return 0 if ok else 1


PROBE = """() => {const de=document.documentElement,bad=[],R=e=>e.getBoundingClientRect();
 if(de.scrollWidth>de.clientWidth+1)bad.push('page wider than the screen: '+de.scrollWidth+' > '+de.clientWidth);
 for(const e of document.querySelectorAll('.cw *')){const r=R(e);if(!r.width||!r.height||e.closest('script,style'))continue;
  if(r.right>de.clientWidth+1||r.left<-1)bad.push('off the side: '+e.textContent.trim().slice(0,40));
  if([...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim())&&parseFloat(getComputedStyle(e).fontSize)<12.9)bad.push('text < 13 px: '+e.textContent.trim().slice(0,30));
  if(e.classList.contains('cw-jump')&&r.height<43.9)bad.push('tap < 44 px');}
 for(const e of document.querySelectorAll('.cw-n,.cw-f')){const w=R(e).width/parseFloat(getComputedStyle(e).fontSize);if(w<12&&R(e).width<R(e.parentElement).width-2)bad.push('squeezed to '+w.toFixed(1)+' em: '+e.textContent.slice(0,30))}
 for(const p of document.querySelectorAll('.cw li')){const k=[...p.children].map(R).filter(r=>r.width&&r.height);
  for(let i=0;i<k.length;i++)for(let j=i+1;j<k.length;j++){const a=k[i],b=k[j];if(a.left<b.right-1&&b.left<a.right-1&&a.top<b.bottom-1&&b.top<a.bottom-1)bad.push('parts overlap: '+p.textContent.slice(0,40));}}
 const L=c=>c.match(/[\\d.]+/g).map(Number),lum=v=>{const f=v.slice(0,3).map(x=>{x/=255;return x<=.03928?x/12.92:((x+.055)/1.055)**2.4});return .2126*f[0]+.7152*f[1]+.0722*f[2]},back=e=>{for(;e;e=e.parentElement){const c=L(getComputedStyle(e).backgroundColor);if(c.length<4||c[3]>.99)return c}return [255,255,255]};
 for(const e of document.querySelectorAll('.cw h2,.cw p,.cw a,.cw span,.cw code')){if(!R(e).width)continue;const bg=lum(back(e)),a=lum(L(getComputedStyle(e).color)),c=(Math.max(a,bg)+.05)/(Math.min(a,bg)+.05);if(c<4.5)bad.push('contrast '+c.toFixed(2)+': '+e.className)}
 return [...new Set(bad)].slice(0,12)}"""


def page_check(shots=None):
    """The panel and its jump line at every layout-check size. CPU only (--disable-gpu)."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("page-check: playwright not installed (pip install playwright)"); return 2
    import importlib.util
    spec = importlib.util.spec_from_file_location("lc_sizes", ROOT / "tools/layout-check/check.py")
    lc = importlib.util.module_from_spec(spec); spec.loader.exec_module(lc)
    sizes = [(c, a, b) for c, L in lc.MATRIX.items() for (a, b) in L] + [(c, b, a) for c, L in lc.MATRIX.items() if c != "desktop" for (a, b) in L] + [("reflow", 320, 640)]
    issues, n = [], 0
    if shots:
        Path(shots).mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="cowork-page-") as home:
        rows = scan(home, fx(home), NOW)
        rows[0] = dict(rows[0], newest="cards/" + "averylongfilenamethatneverbreaks" * 3 + ".json", title="Supercalifragilisticexpialidocious" * 3)
        line = f'<p class="cw"><a class="cw-jump" href="#cw-h">Cowork lane: <b>{esc(summary(rows))}</b></a></p>'
        f = Path(home) / "cowork.html"
        # as on the status page: a card on a tinted page, in the left column from 901 px (EDIT with PAGE in status_refresh.py)
        col = ("<style>body{padding:24px;max-width:none;--bg:#f6f7f9}.card{background:#fff;border:1px solid #d0d7de;border-radius:10px;padding:16px}@media(prefers-color-scheme:dark){body{--bg:#0d1117}.card{background:#161b22}}"
               "@media(min-width:901px){.left{width:calc((100% - 16px)*.55)}}@media(max-width:640px){body{padding:12px}}</style>")
        f.write_text(page(line + panel(rows, "page", at="20:48")), encoding="utf-8")
        f2 = Path(home) / "cowork-card.html"
        f2.write_text(page(col + '<div class="left">' + line + panel(rows, at="20:48") + "</div>"), encoding="utf-8")
        with sync_playwright() as p:
            b = p.chromium.launch(args=["--disable-gpu"], **({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {}))
            for scheme in ("light", "dark"):
                pg = b.new_page(color_scheme=scheme)
                for zoom in (100, 125, 200):
                    for cls, W, H in sizes if zoom != 200 else [s for s in sizes if s[1] in (320, 360, 640, 768, 1024, 1280)]:
                        dbg = zoom == 125
                        pg.set_viewport_size({"width": W, "height": H})
                        pg.goto(f.as_uri() + ("?debug=cowork" if dbg else ""))
                        pg.add_style_tag(content=f"html{{font-size:{zoom}%}}")
                        tag = f"{cls} {W}x{H} {zoom}% {scheme}"
                        if dbg != pg.evaluate("[...document.querySelectorAll('.cw-dbg')].some(e=>e.getBoundingClientRect().height>0)"):
                            issues.append(f"{tag}: debug lines wrong")
                        issues += [f"{tag}: {x}" for x in pg.evaluate(PROBE)]
                        n += 1
                        pg.goto(f2.as_uri() + ("?debug=cowork" if dbg else ""))
                        pg.add_style_tag(content=f"html{{font-size:{zoom}%}}")
                        issues += [f"{tag} in the status page: {x}" for x in pg.evaluate(PROBE)]
                        n += 1
                        if shots and ((W, H) in ((390, 844), (844, 390), (820, 1180), (1180, 820), (1440, 900)) or zoom == 200 and W == 360):
                            pg.screenshot(path=str(Path(shots) / f"cowork-{cls}-{W}x{H}-{zoom}-{scheme}.png"), full_page=True)
                for q in (".cw-jump", "#cw-h"):      # the status page swaps its body every 5 s: focus must come back
                    if not pg.evaluate("""async q=>{const r=document.getElementById('live-root');document.querySelector(q).focus();r.innerHTML=r.innerHTML;await new Promise(f=>setTimeout(f,50));
                      return document.activeElement===document.querySelector(q)}""", q):
                        issues.append(f"{scheme}: focus lost in the swap: {q}")
                pg.close()
            b.close()
    for x in issues[:40]:
        print("  " + x)
    print(f"{'PASS' if not issues else 'FAIL'}: cowork page {n} views, {len(issues)} issues")
    return 1 if issues else 0


def main(argv):
    import argparse
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("--dry-run", "--debug", "--preview", "--json", "--selftest", "--page-check"):
        a.add_argument(k, action="store_true")
    for k in ("--only", "--home", "--shots"):
        a.add_argument(k)
    a = a.parse_args(argv)
    if a.selftest:
        return selftest()
    if a.page_check:
        return page_check(a.shots)
    home = Path(a.home) if a.home else find_home()
    if not home or not (home / "handoff").is_dir():
        print("no handoff folder on this computer"); return 1
    steps = read_steps()
    rows = scan(home, steps, only=a.only)
    if a.json:
        print(json.dumps(rows, ensure_ascii=False, indent=1)); return 0
    print(f"Cowork lane: {summary(rows)}")
    for r in rows:
        print(f"  {label(r):<14} {words(r):<27} {dt.datetime.fromtimestamp(r['at'], IST):%d %b %H:%M}  {r['newest']}  ({r['hour']} in the last hour; {step_note(r, steps is not None)})" + (f"\n      [cowork] {r['why']}" if a.debug else ""))
    if not a.dry_run and not a.only:
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "cowork.html").write_text(page(panel(rows, "page", known=steps is not None)), encoding="utf-8")
        print(f"cowork: {OUT / 'cowork.html'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
