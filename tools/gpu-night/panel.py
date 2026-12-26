#!/usr/bin/env python3
"""The GPU lane panel of the status page (GNQ): what the GPU runner does, the owner's switch, health, pauses, results. Owner doc: tools/gpu-night/README.md.
tools/live/progress.py puts it on the page (8802), so nothing outside git changes. It only reads <Studio home>/gpu-night; the switch talks to night.py (port 8803).
  python tools/gpu-night/panel.py [--home DIR]              write out/live/gpu-night.html
  python tools/gpu-night/panel.py --page-check [--shots DIR]     every layout size, light + dark, 100/125/200 % text, and the switch
Page debug: ?debug=gpu (or ?debug=1)."""
import argparse, html, json, os, sys, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODES = (("off", "Off"), ("nights", "Nights only"), ("day_night", "Day + night"))      # EDIT: the words of the switch (keys as in night.py MODES)
OLD_S = 180          # EDIT: no news for this long = the runner is not on
CSS = """<style>
.gn{--gn-line:#d0d7de;--gn-mut:#57606a;--gn-link:#0550ae;--gn-ok:#116329;--gn-no:#8a4600;--gn-on:#0550ae;--gn-onfg:#fff;font-size:1rem;line-height:1.4;overflow-wrap:anywhere;container-type:inline-size}
@media(prefers-color-scheme:dark){.gn{--gn-line:#3d444d;--gn-mut:#a5afb9;--gn-link:#79b8ff;--gn-ok:#56d364;--gn-no:#e3b341;--gn-on:#79b8ff;--gn-onfg:#0d1117}}
.gn h2{font-size:1.0625rem;margin:0 0 .5rem;scroll-margin-top:.75rem}
.gn h3{font-size:.875rem;margin:.75rem 0 .25rem}
.gn p{margin:.25rem 0}
.gn .gn-s{color:var(--gn-mut);font-size:.8125rem}
.gn .gn-big{font-weight:600}
.gn .gn-warn{color:var(--gn-no);font-size:.875rem}
.gn .gn-sw{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.5rem;margin:.5rem 0;border:0;padding:0}
.gn .gn-sw button{min-height:44px;font:inherit;font-size:.875rem;padding:.375rem .5rem;border:1px solid var(--gn-mut);border-radius:.5rem;background:none;color:inherit;cursor:pointer;overflow-wrap:normal}
.gn .gn-sw button[aria-pressed=true]{background:var(--gn-on);border-color:var(--gn-on);color:var(--gn-onfg);font-weight:600}
.gn button:focus-visible,.gn h2:focus-visible,.gn summary:focus-visible,.gn .gn-jump:focus-visible{outline:3px solid var(--gn-link);outline-offset:2px;border-radius:.25rem}
.gn ul{list-style:none;margin:.25rem 0;padding:0}
.gn li{padding:.25rem 0;font-size:.875rem;border-top:1px solid var(--gn-line)}
.gn .gn-ok{color:var(--gn-ok);font-weight:600}.gn .gn-no{color:var(--gn-no);font-weight:600}
.gn summary{min-height:44px;display:flex;align-items:center;gap:.5em;cursor:pointer;color:var(--gn-link);font-size:.875rem}
.gn summary::before{content:"▸"}.gn details[open]>summary::before{content:"▾"}
.gn .gn-jump{display:inline-flex;flex-wrap:wrap;gap:0 .3em;align-items:center;min-height:44px;color:var(--gn-link)}
.gn .gn-dbg{display:none;font:.8125rem/1.4 ui-monospace,Consolas,monospace;color:var(--gn-mut)}
.gn-debug .gn .gn-dbg{display:block}
@container (max-width:19rem){.gn .gn-sw{grid-template-columns:minmax(0,1fr)}}
@container (min-width:40rem){.gn .gn-two{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:0 1.5rem}}
</style>"""
# Runs once at the first load; the page swaps its body every few seconds, so clicks are heard on the document, and open lists and focus are put back.
JS = """<script>(function(){var d=document,h=d.documentElement,m=/[?&]debug=([^&#]*)/.exec(location.search),v=m?decodeURIComponent(m[1]).split(','):[];
if(v.indexOf('gpu')>=0||v.indexOf('1')>=0){h.classList.add('gn-debug');try{console.log('[gpu]',JSON.parse(d.getElementById('gn-data').textContent))}catch(e){console.log('[gpu] data not read',e)}}
var want=null,said='',until=0,key=null,open={};
function url(){var l=location;return /^(localhost|127\\.0\\.0\\.1)$/.test(l.hostname)?'http://'+l.hostname+':8803/mode':'/night/mode'}
function draw(){var b=d.querySelectorAll('.gn-sw button'),s=d.getElementById('gn-said');if(want&&Date.now()<until)b.forEach(function(x){x.setAttribute('aria-pressed',x.dataset.mode===want)});if(s&&s.textContent!==said)s.textContent=said;
d.querySelectorAll('.gn details').forEach(function(x){if(open[x.dataset.k]&&!x.open)x.open=true})}
d.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('.gn-sw button');if(!b)return;var w=b.dataset.mode;said='Saving…';draw();
fetch(window.GN_URL||url(),{method:'POST',body:w,headers:{'Content-Type':'text/plain'}}).then(function(r){if(!r.ok)throw 0;want=w;until=Date.now()+15000;said='Saved: '+b.textContent+'.';draw()}).catch(function(){want=null;said='Not saved: the switch can\\u2019t be reached from this device. It works on the laptop.';draw()})});
d.addEventListener('toggle',function(e){var x=e.target;if(x.closest&&x.closest('.gn')&&x.isConnected)open[x.dataset.k]=x.open},true);
function name(x){x=x&&x.closest?x.closest('.gn-sw button,.gn summary,.gn-jump,#gn-h'):null;return !x?null:x.id==='gn-h'?'#gn-h':x.dataset.mode?'.gn-sw [data-mode='+x.dataset.mode+']':x.tagName==='SUMMARY'?'.gn [data-k='+x.parentElement.dataset.k+'] summary':'.gn-jump'}
d.addEventListener('focusin',function(e){key=name(e.target)});d.addEventListener('pointerdown',function(e){if(!name(e.target))key=null});
var root=d.getElementById('live-root');if(!root||!window.MutationObserver)return;
new MutationObserver(function(){draw();if(!key||(d.activeElement&&d.activeElement!==d.body))return;var e=d.querySelector(key);if(e)e.focus({preventScroll:true})}).observe(root,{childList:true});})();</script>"""
esc = lambda s: html.escape(str(s if s is not None else ""))      # noqa: E731


def jread(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def load(home, now=None):
    b, now = Path(home) / "gpu-night", now or time.time()
    s, m = jread(b / "status.json"), (jread(b / "mode.json") or {}).get("mode")
    log = []
    try:
        for x in (b / "log.jsonl").read_text(encoding="utf-8", errors="replace").splitlines()[-400:]:
            try:
                r = json.loads(x)
                if r["t"] >= now - 86400:
                    log.append(r)
            except (ValueError, KeyError, TypeError):
                pass
    except OSError:
        pass
    return {"s": s, "mode": m if m in dict(MODES) else "day_night", "on": bool(s) and now - s["t"] < OLD_S, "log": log, "sum": jread(b / "summary.json")}


def job_words(j):
    """S1E08-general-S02-lesson-draft → S1E08 general S02, draft"""
    p = str(j or "").split("-")
    return f"{p[0]} {p[1]} {p[2]}, {p[4]}" if len(p) > 4 else esc(j)


def headline(m):
    s = m["s"]
    if not s:
        return "not started yet"
    if not m["on"]:
        return f"not running since {s['at'][5:16]}"
    if s["state"] == "rendering":
        n = s.get("now") or {}
        if s["why"]:
            return s["why"]
        if n.get("state") == "paused":
            return f"paused: {n.get('why')}"
        return f"rendering {job_words(n['job'])}" + (f", frame {n['frame']} of {n['total']}" if n.get("total") else "") if n.get("job") else "starting"
    return ("off: " if s["state"] == "off" else "waiting: ") + s["why"]


def clock(t):
    return time.strftime("%H:%M", time.localtime(t))


def panel(m, cls="card"):
    s = m["s"] or {}
    head = f'{CSS}<section class="{cls} gn" aria-labelledby="gn-h"><h2 id="gn-h" tabindex="-1">GPU lane: renders without a chat</h2>'
    big = headline(m)
    out = [head, f'<p class="gn-big">{esc(big[:1].upper() + big[1:])}</p>',
           '<div class="gn-sw" role="group" aria-label="When may the GPU render?">' + "".join(f'<button type="button" data-mode="{k}" aria-pressed="{"true" if k == m["mode"] else "false"}">{esc(w)}</button>' for k, w in MODES) + "</div>",
           '<p class="gn-s" id="gn-said" role="status"></p>']
    if s.get("error"):
        out.append(f'<p class="gn-warn">Error: {esc(s["error"])}</p>')
    left, right = [], []
    if s.get("guards") and m["on"]:
        bad = sum(not g[1] for g in s["guards"])
        left.append(f'<h3>Health: {"all in order" if not bad else f"{bad} not in order"}</h3><ul role="list">' + "".join(
            f'<li><span class="{"gn-ok" if ok else "gn-no"}">{"✓" if ok else "✕ wait"}</span> {esc(n)}: {esc(w)}</li>' for n, ok, w in s["guards"]) + "</ul>")
    p = s.get("plan")
    if p:
        t = [f'{len(p["todo"])} shot job(s) ready, about {p["hours"]:g} h']
        if p["gate"]:
            t.append(f'<b>{len(p["gate"])} final(s) wait for a review</b> of their stills')
        for x in p["ready"]:
            stuck = [j for j in x["jobs"] if j["state"] == "stuck"]
            if stuck:
                t.append(f'{esc(x["step"])}: {len(stuck)} shot job(s) can’t render yet: {esc(stuck[0]["why"])}')
        if p["needs_chat"]:
            t.append("Needs a chat to build the shots: " + esc(", ".join(x["step"] for x in p["needs_chat"])))
        if p.get("episode_hours"):
            t.append(f'Measured: about {p["episode_hours"]:g} h of finals per episode (General + Short, 720p)')
        right.append('<h3>Work</h3><ul role="list">' + "".join(f"<li>{x}</li>" for x in t) + "</ul>")
    out.append(f'<div class="gn-two"><div>{"".join(left)}</div><div>{"".join(right)}</div></div>')
    stops = [x for x in m["log"] if x["what"] in ("pause", "halt", "error")]
    if stops:
        out.append(f'<details data-k="pauses"><summary>Pauses in the last 24 h: {len(stops)}</summary><ul role="list">' + "".join(f'<li>{clock(x["t"])} · {esc(x["why"])}</li>' for x in reversed(stops[-20:])) + "</ul></details>")
    z = m["sum"]
    if z:
        out.append(f'<details data-k="sum"><summary>Morning summary, {esc(z["at"][:16])}</summary><ul role="list">' + "".join(f"<li>{esc(x)}</li>" for x in z["lines"]) + "</ul></details>")
    out.append(f'<p class="gn-s">Checked every minute; you at the laptop, every 2 seconds. Last news {esc((s.get("at") or "never")[-8:-3] or "never")}.</p>'
               f'<p class="gn-dbg">[gpu] tools/gpu-night/night.py · {esc(json.dumps(s.get("health") or {}, ensure_ascii=False))} · bad_at {esc(s.get("bad_at"))} · pid {esc(s.get("pid"))}</p>'
               f'<script type="application/json" id="gn-data">{json.dumps(s, ensure_ascii=False).replace("<", chr(92) + "u003c")}</script>{JS}</section>')
    return "".join(out)


def ticker_parts(home):
    """(panel, line for the top of the page). Never raises: the status page must always draw."""
    try:
        m = load(home)
        t = headline(m)
        return panel(m), f'<p class="gn"><a class="gn-jump" href="#gn-h">GPU lane: <b>{esc(t if len(t) < 90 else t[:89] + "…")}</b></a></p>'
    except Exception as e:  # noqa: BLE001
        return f'<section class="card"><h2>GPU lane</h2><p>&mdash; not drawn ({esc(type(e).__name__)})</p></section>', ""


def page(body):
    return ('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>GPU lane</title>'
            '<style>:root{color-scheme:light dark;--bg:#fff;--fg:#1b1f23}@media(prefers-color-scheme:dark){:root{--bg:#161b22;--fg:#e6edf3}}'
            'body{background:var(--bg);color:var(--fg);font:100%/1.4 system-ui,sans-serif;margin:0 auto;padding:12px 16px;max-width:1100px}</style><div id="live-root">' + body + "</div></html>")


# ---- page check ------------------------------------------------------------------------------------------------------
def fx(home, now):
    b = Path(home) / "gpu-night"
    b.mkdir(parents=True, exist_ok=True)
    w = lambda n, d: (b / n).write_text(json.dumps(d), encoding="utf-8")      # noqa: E731
    w("status.json", {"t": now, "at": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now)), "state": "rendering", "why": "", "bad_at": None, "pid": 1, "error": "RuntimeError: git fetch: could not resolve host github.com",
                      "now": {"state": "rendering", "job": "S1E08-general-S02-lesson-draft", "frame": 112, "total": 340}, "health": {"gpu_c": 71},
                      "guards": [["You", True, "laptop unused for 48 min"], ["GPU heat", True, "71 °C, cap 82 °C"], ["Memory", False, "2.1 GB free, needs 6 GB"], ["Other checks", False, "a chat runs check.py, headless browser (process 14220)"], ["Processor", True, "33 % busy, not held back by heat"]],
                      "plan": {"todo": ["a"] * 3, "hours": 1.4, "gate": ["b"] * 24, "needs_chat": [{"step": x} for x in ("S1E11V", "S1E13V", "S1E05V")], "episode_hours": 6.8,
                               "ready": [{"step": "S1E08V", "jobs": [{"state": "stuck", "why": "tools/look-dev has no builder “body” yet"}] * 15}]}})
    with open(b / "log.jsonl", "w", encoding="utf-8") as f:
        for i in range(6):
            f.write(json.dumps({"t": now - i * 900, "what": "pause", "why": "Memory: 2.1 GB free, needs 6 GB (+1 more)" + "verylongwordwithoutabreak" * (i == 2) * 3}) + "\n")
    w("summary.json", {"at": "2026-12-27 07:00:02", "lines": ["Rendered 6.4 h, finished 21 shot job(s): 21 × S1E08 final", "Pauses: 2 × Memory · heat pauses 1", "Health: GPU up to 82 °C"]})


PROBE = """() => {const de=document.documentElement,bad=[],R=e=>e.getBoundingClientRect();
 if(de.scrollWidth>de.clientWidth+1)bad.push('page wider than the screen: '+de.scrollWidth+' > '+de.clientWidth);
 for(const e of document.querySelectorAll('.gn *')){const r=R(e);if(!r.width||!r.height||e.closest('script,style'))continue;
  if(r.right>de.clientWidth+1||r.left<-1)bad.push('off the side: '+e.textContent.trim().slice(0,40));
  if([...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim())&&parseFloat(getComputedStyle(e).fontSize)<12.9)bad.push('text < 13 px: '+e.textContent.trim().slice(0,30));
  if(e.matches('.gn-jump,button,summary')&&(r.height<43.9||r.width<43.9))bad.push('tap < 44 px: '+e.textContent.slice(0,30));
  if(e.matches('button')&&e.scrollWidth>e.clientWidth+1)bad.push('button text cut: '+e.textContent);}
 const b=[...document.querySelectorAll('.gn button,.gn summary')].map(R);for(let i=0;i<b.length;i++)for(let j=i+1;j<b.length;j++){const a=b[i],c=b[j];if(a.width&&c.width&&a.left<c.right-1&&c.left<a.right-1&&a.top<c.bottom-1&&c.top<a.bottom-1)bad.push('controls overlap')}
 const L=c=>c.match(/[\\d.]+/g).map(Number),lum=v=>{const f=v.slice(0,3).map(x=>{x/=255;return x<=.03928?x/12.92:((x+.055)/1.055)**2.4});return .2126*f[0]+.7152*f[1]+.0722*f[2]},back=e=>{for(;e;e=e.parentElement){const c=L(getComputedStyle(e).backgroundColor);if(c.length<4||c[3]>.99)return c}return [255,255,255]};
 for(const e of document.querySelectorAll('.gn h2,.gn h3,.gn p,.gn a,.gn span,.gn li,.gn button,.gn summary')){if(!R(e).width)continue;const bg=lum(back(e)),a=lum(L(getComputedStyle(e).color)),c=(Math.max(a,bg)+.05)/(Math.min(a,bg)+.05);if(c<4.5)bad.push('contrast '+c.toFixed(2)+': '+e.className+e.tagName)}
 return [...new Set(bad)].slice(0,12)}"""
SWAP = "()=>{const r=document.getElementById('live-root');r.innerHTML=r.innerHTML;return new Promise(f=>setTimeout(f,60))}"


def page_check(shots=None):
    """CPU only (--disable-gpu)."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("page-check: playwright not installed (pip install playwright)")
        return 2
    import importlib.util
    spec = importlib.util.spec_from_file_location("lc_sizes", ROOT / "tools/layout-check/check.py")
    lc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lc)
    sizes = [(c, a, b) for c, q in lc.MATRIX.items() for (a, b) in q] + [(c, b, a) for c, q in lc.MATRIX.items() if c != "desktop" for (a, b) in q] + [("reflow", 320, 640)]
    issues, n = [], 0
    if shots:
        Path(shots).mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="gpu-panel-") as home:
        fx(home, time.time())
        body, line = ticker_parts(home)
        # as on the status page: a card in the left column from 901 px (EDIT with PAGE in status_refresh.py)
        col = ("<style>body{padding:24px;max-width:none;--bg:#f6f7f9}.card{background:#fff;border:1px solid #d0d7de;border-radius:10px;padding:16px}@media(prefers-color-scheme:dark){body{--bg:#0d1117}.card{background:#161b22}}"
               "@media(min-width:901px){.left{width:calc((100% - 16px)*.55)}}@media(max-width:640px){body{padding:12px}}</style>")
        f = Path(home) / "p.html"
        f.write_text(page(col + '<div class="left">' + line + body + "</div>"), encoding="utf-8")
        with sync_playwright() as p:
            b = p.chromium.launch(args=["--disable-gpu"], **({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {}))
            for scheme in ("light", "dark"):
                pg = b.new_page(color_scheme=scheme)
                for zoom in (100, 125, 200):
                    for cls, W, Ht in sizes if zoom != 200 else [s for s in sizes if s[1] in (320, 360, 640, 768, 1024, 1280)]:
                        pg.set_viewport_size({"width": W, "height": Ht})
                        pg.goto(f.as_uri() + ("?debug=gpu" if zoom == 125 else ""))
                        pg.add_style_tag(content=f"html{{font-size:{zoom}%}}")
                        tag = f"{cls} {W}x{Ht} {zoom}% {scheme}"
                        if (zoom == 125) != pg.evaluate("document.querySelector('.gn-dbg').getBoundingClientRect().height>0"):
                            issues.append(f"{tag}: debug line wrong")
                        issues += [f"{tag}: {x}" for x in pg.evaluate(PROBE)]
                        pg.evaluate("document.querySelectorAll('.gn details').forEach(x=>x.open=true)")
                        issues += [f"{tag} open: {x}" for x in pg.evaluate(PROBE)]
                        n += 2
                        if shots and ((W, Ht) in ((390, 844), (844, 390), (820, 1180), (1180, 820), (1440, 900)) or zoom == 200 and W == 360):
                            pg.screenshot(path=str(Path(shots) / f"gpu-{cls}-{W}x{Ht}-{zoom}-{scheme}.png"), full_page=True)
                pressed = "()=>document.querySelector('.gn-sw [aria-pressed=true]').dataset.mode+'|'+document.getElementById('gn-said').textContent"
                pg.goto(f.as_uri())
                sent = []
                pg.route("**/mode", lambda r: (sent.append(r.request.post_data), r.fulfill(status=200, body="ok", headers={"Access-Control-Allow-Origin": "*"})))
                pg.evaluate("window.GN_URL='http://localhost:8803/mode'")
                if not pg.evaluate(pressed).startswith("day_night|"):
                    issues.append("the default is not Day + night")
                pg.click("[data-mode=off]")
                pg.wait_for_function("document.getElementById('gn-said').textContent.startsWith('Saved')", timeout=5000)
                pg.evaluate(SWAP)      # the page draws itself anew before the runner has written the new mode
                if sent != ["off"] or not pg.evaluate(pressed).startswith("off|Saved: Off."):
                    issues.append(f"{scheme}: the switch does not keep its new place: {sent} {pg.evaluate(pressed)}")
                pg.unroute("**/mode")
                pg.route("**/mode", lambda r: r.abort())
                pg.click("[data-mode=nights]")
                pg.wait_for_function("document.getElementById('gn-said').textContent.startsWith('Not saved')", timeout=5000)
                for q in (".gn-sw [data-mode=nights]", ".gn [data-k=pauses] summary", ".gn-jump", "#gn-h"):
                    pg.focus(q)
                    pg.evaluate(SWAP)
                    if not pg.evaluate("q=>document.activeElement===document.querySelector(q)", q):
                        issues.append(f"{scheme}: focus lost in the swap: {q}")
                pg.click(".gn [data-k=sum] summary")
                pg.wait_for_timeout(50)
                pg.evaluate(SWAP)
                if not pg.evaluate("document.querySelector('.gn [data-k=sum]').open"):
                    issues.append(f"{scheme}: an open list shuts when the page draws itself anew")
                pg.close()
            b.close()
    for x in issues[:40]:
        print("  " + x)
    print(f"{'PASS' if not issues else 'FAIL'}: gpu panel {n} views, {len(issues)} issues")
    return 1 if issues else 0


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("page-check", "dry-run", "debug"):
        a.add_argument("--" + k, action="store_true")
    for k in ("home", "shots"):
        a.add_argument("--" + k)
    a = a.parse_args(argv)
    if a.page_check:
        return page_check(a.shots)
    home = Path(a.home) if a.home else next((p for p in ROOT.parents if (p / "handoff").is_dir()), None)
    if not home:
        print("no Studio home on this computer")
        return 1
    m = load(home)
    print("GPU lane:", headline(m))
    if a.debug:
        print(json.dumps(m, ensure_ascii=False, indent=1))
    if not a.dry_run:
        f = ROOT / "out/live/gpu-night.html"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(page(panel(m, "page")), encoding="utf-8")
        print(f)
    return 0


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):
        _s.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
