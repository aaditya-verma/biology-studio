#!/usr/bin/env python3
"""Biology Studio — every saved view of a lecture on every screen (LEC1a; docs/lecture-spec.md §3, scene-spec §8b, RULES B2, C13). Owner doc: build/design-plan.md §7.

Opens each picture of each lecture (?test=1&debug=lecture) at full and half stage and fails when: the model or an end word leaves the stage, the labels
on screen are not exactly the listed ones, an open-or-closed slice is thicker than 0.02 mm, the day stands anywhere on the page (text, names, address) while it is hidden,
a held control still changes the picture, Reveal does not free it, or Reset view does not give the saved view back. One browser.

Run from the repo root:  python tools/layout-check/lecture_views.py [--only V3] [--size 1024x768] [--jobs 4] [--preview] [--debug] [--dry-run]
  --preview  3 sizes, full stage   CHROME_ARGS="--disable-gpu" = no GPU while a render queue runs (RULES I12)   out/lecture-views/: pictures + report.json + sheet.png
EDIT: SIZES
"""
import argparse, asyncio, json, os, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check as LC  # noqa: E402

ROOT, OUT = LC.ROOT, LC.ROOT / "out" / "lecture-views"
SIZES = [("desktop", 1920, 1080, None), ("tablet", 1024, 768, None), ("tablet", 937, 550, (937, 586)), ("tablet", 550, 937, (586, 937)),   # the owner's tablet window, both ways up (screen = window + browser bar)
         ("phone", 390, 844, None), ("phone", 844, 390, None)]
STATE = """(()=>{const L=lvNow(),S=scCur(),E=SC.eng,st=document.querySelector('#vwStage'),B=E.screenBox(),P=(E.outline(false)||[]).map(q=>[q.x??q[0],q.y??q[1]]),s=E.state(),vis=e=>!e.classList.contains('hidden')&&e.offsetParent!==null,
 w=B.W,h=B.H,out=P.filter(([x,y])=>x<-.5||x>w+.5||y<-.5||y>h+.5).length,sr=st.getBoundingClientRect(),ends=[...document.querySelectorAll('.vw-end')].map(e=>{const r=e.getBoundingClientRect();return {t:e.textContent,v:vis(e),in:r.left>=sr.left-1&&r.right<=sr.right+1&&r.top>=sr.top-1&&r.bottom<=sr.bottom+1,x:r.left+r.width/2-sr.left,y:r.top+r.height/2-sr.top};});
 const xs=P.map(p=>p[0]),ys=P.map(p=>p[1]);
 return {n:P.length,out,box:[Math.min(...xs),Math.min(...ys),Math.max(...xs),Math.max(...ys)].map(Math.round),W:Math.round(w),H:Math.round(h),labels:SC.lbl.filter(i=>!i.axis&&vis(i.el)).map(i=>i.text).sort(),want:L?L.labels.slice().sort():null,ends,cr:E.axisDirs().cranial,
  day:s.day,az:s.az,el:s.el,zoom:+s.zoom.toFixed(3),cut:s.cut,layers:JSON.stringify(s.layersOn),stamp:document.querySelector('#vwStamp').textContent.trim(),small:[...document.querySelectorAll('.vw-lb,.vw-stamp,.vw-scale,.vw-dbtn,.lv-why')].filter(e=>vis(e)&&parseFloat(getComputedStyle(e).fontSize)<innerHeight/36-.3).map(e=>e.textContent.slice(0,20)+' '+getComputedStyle(e).fontSize),
  onbox:['#vwStamp','#vwDisc','#vwGiz','#vwScale','#lvWhy','#vwCtl .vw-bar'].filter(q=>{const e=document.querySelector(q);if(!e||e.offsetParent===null)return false;const r=e.getBoundingClientRect(),b={l:r.left-sr.left,r:r.right-sr.left,t:r.top-sr.top,b:r.bottom-sr.top};return P.some(([x,y])=>x>b.l&&x<b.r&&y>b.t&&y<b.b)||P.some(([x,y],i)=>{const q=P[(i+1)%P.length];for(let k=0;k<=1;k+=.05){const X=x+(q[0]-x)*k,Y=y+(q[1]-y)*k;if(X>b.l&&X<b.r&&Y>b.t&&Y<b.b)return true;}return false;});}),
  far:ends.filter(e=>e.v&&(e.y<Math.min(...ys)-60||e.y>Math.max(...ys)+60)).map(e=>e.t),note_cut:(e=>e&&e.offsetParent!==null&&e.scrollHeight>e.clientHeight+3?e.textContent.trim().slice(0,60):'')(document.querySelector('.vw-dbtn')),lock:lvLock(),mask:lvMask(),hash:location.hash,inview:sr.top>=-1&&sr.bottom<=innerHeight+1};})()"""
LEAK = r"""(d=>{const re=new RegExp('\\bday '+d+'\\b|\\bstage 1\\d\\b|CS ?1\\d|\\b\\d+([.]\\d+)? ?somite','i'),hit=[];const own=n=>n.closest('.lv-list,.dbg,#dbg,#debug,script,style,.edit');
 const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);for(let n;n=w.nextNode();)if(re.test(n.data)&&!own(n.parentElement)&&n.parentElement.closest('#vw,header,#gnPill')&&n.parentElement.getClientRects().length)hit.push(n.data.trim().slice(0,80));
 document.querySelectorAll('#vw *,header *').forEach(e=>{for(const a of ['aria-label','aria-valuetext','title'])if(e.getAttribute(a)&&re.test(e.getAttribute(a))&&!own(e)&&e.getClientRects().length)hit.push(a+': '+e.getAttribute(a).slice(0,80));});
 const sl=document.querySelector('#vwDay');if(sl&&+sl.value===d&&+sl.min!==d)hit.push('slider at day '+d);if(/day=/.test(location.hash))hit.push('address '+location.hash);return hit;})"""
HELD = """(async()=>{const pic=()=>{const s=SC.eng.state();return JSON.stringify([s.day,s.cut,s.layersOn,s.opac,SC.labels,!!SC.playing,SC.eng.playing&&SC.eng.playing()]);},a=pic(),bad=[];
 for(const q of ['[data-vw=dprev]','[data-vw=dnext]','[data-vw=play]','[data-vw=chip]','[data-vw=sheet]']){const b=document.querySelector('#vw '+q);if(!b||b.offsetParent===null)continue;if(b.getAttribute('aria-disabled')!=='true'&&!b.disabled)bad.push(q+' not marked');b.click();await new Promise(r=>setTimeout(r,60));if(pic()!==a)bad.push(q+' changed the picture');}
 const st=document.querySelector('#vwStage');st.focus();for(const key of ['[',']',' ','l','c','s']){st.dispatchEvent(new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true}));await new Promise(r=>setTimeout(r,40));if(pic()!==a)bad.push('key '+key+' changed the picture');}
 if(document.querySelector('.vw.open'))bad.push('the sheet opened');return bad;})()"""


async def ready(page):
    await page.wait_for_function("window.VW_READY===true && !!lvNow() && !!SC.eng && SC.ready", timeout=45000)
    await page.wait_for_timeout(350)


async def one(browser, base, size, half, steps, rows, debug):
    kind, w, h, scr = size
    ctx = await browser.new_context(viewport={"width": w, "height": h}, has_touch=kind != "desktop", is_mobile=kind != "desktop", device_scale_factor=1, reduced_motion="reduce",
                                    **({"screen": {"width": scr[0], "height": scr[1]}} if scr else {}))
    page, errs = await ctx.new_page(), []
    page.on("pageerror", lambda e: errs.append(str(e)))
    await page.goto(f"{base}?test=1&debug=lecture#scene")
    await page.wait_for_selector("[data-lv=open]", timeout=45000)
    await page.evaluate(f"LV.half={'true' if half else 'false'}")
    sheet = False
    for x in steps:
        bad, at = [], f"{x['view']} {x['key']} {w}x{h} {'half' if half else 'full'}"
        await page.evaluate("k=>lvOpen(lvAll().find(q=>q.key===k))", x["key"])
        await ready(page)
        s = await page.evaluate(STATE)
        if not s["n"] or s["out"]: bad.append(f"model off the stage: {s['out']} of {s['n']} points, box {s['box']} in {s['W']}x{s['H']}")
        if kind != "phone" and s["small"]: bad.append(f"text under 1/36 of the screen: {s['small']}")
        fill = max((s['box'][2] - s['box'][0]) / s['W'], (s['box'][3] - s['box'][1]) / s['H'])
        if fill < (0.25 if kind == 'phone' else 0.38) and s['zoom'] < x['zoom'] - 0.01: bad.append(f"the model is small: {fill:.0%} of the stage")
        if s["onbox"]: bad.append(f"the model touches {s['onbox']}")
        if s["far"]: bad.append(f"end word away from its end: {s['far']}")
        if s["note_cut"]: bad.append(f"the honesty line is cut: {s['note_cut']}")
        if not s["inview"]: bad.append("the stage is not whole on the screen")
        if s["labels"] != s["want"]: bad.append(f"labels {s['labels']} not {s['want']}")
        if x["slice"] and not (s["cut"]["on"] and 0 < (s["cut"].get("slab_mm") or 9) <= 0.0201): bad.append(f"slice {s['cut']}")
        if abs(s["day"] - x["day"]) > 0.01: bad.append(f"day {s['day']}")
        if s["zoom"] > x["zoom"] + 0.002: bad.append(f"zoom {s['zoom']} over the ceiling {x['zoom']}")
        if x["ends"]:
            e = {q["t"]: q for q in s["ends"]}
            if len(e) != 2 or not all(q["v"] and q["in"] for q in e.values()): bad.append(f"end words {s['ends']}")
            else:
                a, b = e["Head end"], e["Tail end"]
                if (a["x"] - b["x"]) * s["cr"]["x"] + (a["y"] - b["y"]) * s["cr"]["y"] <= 0: bad.append("end words the wrong way round")
        await page.screenshot(path=str(OUT / (at.replace(":", "_").replace(" ", "_") + ".png")))
        bad += [f"audit {i.get('kind')}: {i.get('what')}"[:200] for i in await page.evaluate("layoutAudit()")]
        if x["lock"]:
            if not s["lock"]: bad.append("not locked")
            if x["mask"]:
                if "?" not in s["stamp"]: bad.append(f"stamp {s['stamp']}")
                lk = await page.evaluate(LEAK + f"({x['day']})")
                if lk: bad.append(f"the day shows: {lk[:4]}")
            bad += await page.evaluate(HELD)
            q = await page.evaluate("(()=>{const r=document.querySelector('#vwStage').getBoundingClientRect();return [r.left,r.top];})()"); b = s["box"]
            await page.mouse.click(q[0] + (b[0] + b[2]) / 2, q[1] + (b[1] + b[3]) / 2); await page.wait_for_timeout(700)   # a tap on the model names no part while it is locked (G-Eng)
            if await page.evaluate("!!GN.open || [...document.querySelectorAll('.vw-lb.hov:not(.hidden)')].length>0"): bad.append("a tap on the model named a part")
        elif not sheet:   # a sheet over an open view, closed again: the view is still there after the next redraw (G-Eng)
            sheet = True; await page.click("#gnPill"); await page.wait_for_timeout(500); await page.evaluate("history.back()"); await page.wait_for_timeout(600); await page.evaluate("render()"); await page.wait_for_timeout(500)
            if not await page.evaluate("!!lvNow() && !!document.querySelector('#lvBox') && !GN.open"): bad.append("a sheet closed the view"); await page.evaluate("k=>lvOpen(lvAll().find(q=>q.key===k))", x["key"]); await ready(page)
        # turn and zoom stay free; Reset view gives the saved view back
        await page.evaluate("SC.eng.view(40,20)"); await page.evaluate("scView('reset')"); await ready(page)
        r = await page.evaluate(STATE)
        if [round(r["az"]), round(r["el"]), r["cut"], r["layers"]] != [round(s["az"]), round(s["el"]), s["cut"], s["layers"]] or abs(r["zoom"] - s["zoom"]) > 0.02: bad.append(f"reset: {r['az']},{r['el']} zoom {r['zoom']} (was {s['zoom']}) {r['cut']}")
        if x["lock"]:
            await page.click("[data-lv=reveal]"); await ready(page); r = await page.evaluate(STATE)
            if r["lock"] or r["mask"] or (x["mask"] and "?" in r["stamp"]): bad.append(f"Reveal did not free it: {r['stamp']}")
            if r["labels"] != r["want"]: bad.append(f"labels after Reveal {r['labels']}")
            await page.evaluate("k=>lvOpen(lvAll().find(q=>q.key===k))", x["key"]); await ready(page)   # Back to a revealed picture: it stays revealed (RULES B2)
            if await page.evaluate("!!lvLock()||!!lvMask()"): bad.append("the picture locked again after Back")
        rows.append([at, bad, {k: s[k] for k in ("zoom", "labels", "W", "H", "box")}])
        if debug or bad: print("BAD" if bad else "ok ", at, "· zoom", s["zoom"], "·", " | ".join(bad)[:500], flush=True)
    v3 = next((x for x in steps if x["ends"]), None)   # turn the device and back: the same picture again (G-Eng round 2)
    if v3:
        snap = "JSON.stringify([...document.querySelectorAll('#vwLbls .vw-end')].map(e=>{const q=e.getBoundingClientRect(),s=document.querySelector('#vwStage').getBoundingClientRect();return [Math.round(q.left-s.left),Math.round(q.top-s.top),e.classList.contains('hidden')];}))"
        await page.evaluate("k=>lvOpen(lvAll().find(q=>q.key===k))", v3["key"]); await ready(page); p0 = json.loads(await page.evaluate(snap))
        await page.set_viewport_size({"width": h, "height": w}); await page.wait_for_timeout(900); await page.set_viewport_size({"width": w, "height": h}); await page.wait_for_timeout(900); await ready(page); p1 = json.loads(await page.evaluate(snap))
        ok = len(p0) == len(p1) and all(abs(a[0] - b[0]) < 4 and abs(a[1] - b[1]) < 4 and a[2] == b[2] for a, b in zip(p0, p1))
        rows.append([f"{w}x{h} turned and back", [] if ok else [f"end words {p0} then {p1}"], {}])
    await page.evaluate("go('scene')"); await page.wait_for_timeout(300)
    left = await page.evaluate("!!SC.lec")
    if left or errs: rows.append([f"{w}x{h} end", (["the view stayed open"] if left else []) + [f"page error {e[:200]}" for e in errs], {}])
    await ctx.close()


async def run(a):
    from playwright.async_api import async_playwright
    steps = []
    for f in sorted((ROOT / "content" / "E" / "lectures").glob("*.json")):
        L = json.loads(f.read_text(encoding="utf-8")); V = {v["id"]: v for v in L["views"]}
        for s in L["slides"]:
            for j, st in enumerate(s.get("steps") or []):
                v = V.get(st.get("view"))
                if v and (not a.only or v["id"] == a.only):
                    steps.append({"key": f"{L['id']}:{s['id']}:{j + 1}", "view": v["id"], "day": v["day"], "zoom": v["cam"].get("zoom", 1), "slice": (v["cam"].get("cut") or {}).get("on", False),
                                  "lock": bool(v.get("lock")), "mask": bool(v.get("mask_day")), "ends": bool(v.get("ends"))})
    sizes = [s for s in (SIZES[:3] if a.preview else SIZES) if not a.size or f"{s[1]}x{s[2]}" == a.size]
    jobs = [(s, h) for s in sizes for h in ([False] if a.preview else [False, True])]
    if a.dry_run:
        print(f"{len(steps)} pictures × {len(jobs)} stages"); return 0
    OUT.mkdir(parents=True, exist_ok=True)
    srv, base = LC.serve(); rows = []
    async with async_playwright() as p:
        kw = {"args": ["--no-sandbox"] + os.environ.get("CHROME_ARGS", "").split()}
        if os.environ.get("CHROME"): kw["executable_path"] = os.environ["CHROME"]
        browser = await p.chromium.launch(**kw)
        sem = asyncio.Semaphore(a.jobs)

        async def job(s, h):
            async with sem:
                try:
                    await one(browser, base, s, h, steps, rows, a.debug)
                except Exception as e:
                    rows.append([f"{s[1]}x{s[2]} {'half' if h else 'full'}", [f"stopped: {type(e).__name__}: {str(e)[:400]}"], {}]); print("BAD", *rows[-1][:2], flush=True)
        await asyncio.gather(*(job(s, h) for s, h in jobs))
        await browser.close()
    srv.shutdown()
    bad = [r for r in rows if r[1]]
    (OUT / "report.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{'PASS' if rows and not bad else 'FAIL'}: lecture views, {len(rows) - len(bad)}/{len(rows)} clean · {OUT.relative_to(ROOT)}")
    return 0 if rows and not bad else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only"); ap.add_argument("--size"); ap.add_argument("--jobs", type=int, default=4)
    for f in ("--preview", "--debug", "--dry-run"): ap.add_argument(f, action="store_true")
    sys.exit(asyncio.run(run(ap.parse_args())))
