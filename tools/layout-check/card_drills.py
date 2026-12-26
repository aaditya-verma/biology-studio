#!/usr/bin/env python3
"""Biology Studio — drill audit for real cards (V5c part 2; card-spec §2a, RULES C8 + C13). Owner doc: build/design-plan.md §7.

check.py runs every drill type once, on demo cards. This opens the drills of the cards you name, at 7 sizes (phone, tablet, desktop, both ways up)
× 100 / 125 % text: the in-app layout audit, every label pin drawn, a marked cell on the stage and clear of the overlays at the start and end of its
path, stills loaded, the right answer scores, no page errors. Screenshots + report in out/card-drills/.

Run from the repo root:  python tools/layout-check/card_drills.py E06.01.01 E06.01.02 [--preview] [--only <drill type>] [--jobs 4] [--debug] [--dry-run]
  --preview  5 sizes, 100 % text   --only  one drill type   CHROME_ARGS="--disable-gpu" = no GPU while a render queue runs (RULES I12)
"""
import argparse, asyncio, json, os, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check as LC  # noqa: E402

ROOT, OUT = LC.ROOT, LC.ROOT / "out" / "card-drills"
DRILLS = ("rotate", "day", "label", "trace", "frames", "folded")
MORE = [("phone", 360, 640), ("phone", 740, 360), ("tablet", 1024, 553)]   # EDIT: the smallest phone, both ways up
FOLDS = {p.stem for p in (ROOT / "content" / "E" / "scenes").glob("sc-*.json") if '"curved"' in p.read_text(encoding="utf-8")}   # scenes on a curved path (scene-spec §6)
OWNDOT = """(()=>{const A=SC.eng.anchors(false),s=document.querySelector('#vwStage').getBoundingClientRect();return SC.lbl.filter(it=>SC.drill&&it.done===SC.drill.key&&A[it.at]&&!it.el.classList.contains('hidden')).filter(it=>{const r=it.el.getBoundingClientRect(),d=A[it.at].s,x=d.x+s.left,y=d.y+s.top;return x>r.left&&x<r.right&&y>r.top&&y<r.bottom;}).map(it=>it.text);})()"""
# V5e part 2 (G-Art, RULES C13): a whole-body or whole-slice scene (scWide) is never cut off: the live model stays on its stage, a still's edge shows background only
CUTOFF = "(()=>{if(!scWide(scCur()))return [];const P=SC.eng.outline(false),W=SC.eng.screenBox().W,H=SC.eng.screenBox().H;if(!P||P.length<3)return ['no outline'];return P.map(q=>[q.x??q[0],q.y??q[1]]).filter(([x,y])=>x<-1||y<-1||x>W+1||y>H+1).map(q=>q.map(Math.round));})()"
STILLCUT = """(()=>{const c=SC.loaded[LN.open[ROUTE.id].scene.id];if(!scWide(c))return [];return [...document.querySelectorAll('#lnCheck img[data-snap]')].map(im=>{const k=document.createElement('canvas'),w=k.width=im.naturalWidth,h=k.height=im.naturalHeight,g=k.getContext('2d');g.drawImage(im,0,0);
  const D=g.getImageData(0,0,w,h).data,at=(x,y)=>D.slice((y*w+x)*4,(y*w+x)*4+3),b=at(0,0),off=(x,y)=>at(x,y).some((v,i)=>Math.abs(v-b[i])>24);let n=0;for(let x=0;x<w;x++)n+=off(x,0)+off(x,h-1);for(let y=0;y<h;y++)n+=off(0,y)+off(w-1,y);return [im.dataset.snap,n];}).filter(q=>q[1]>2);})()"""
PINS = "[...document.querySelectorAll('.vw-pin')].map(p=>!p.classList.contains('hidden'))"


async def one(browser, base, size, text, cards, only, rows):
    kind, w, h = size
    ctx = await browser.new_context(viewport={"width": w, "height": h}, has_touch=kind != "desktop", is_mobile=kind != "desktop", device_scale_factor=1)
    if text != 100:
        await ctx.add_init_script("document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='html{font-size:%d%%!important}';document.head.appendChild(s);});" % text)
    page, errs = await ctx.new_page(), []
    page.on("pageerror", lambda e: errs.append(str(e)))
    for cid in cards:
        await page.goto("about:blank")
        for last in (False, True):   # a page load can time out while several views open at once: reload once; a real failure still fails (G-Eng)
            await page.goto(f"{base}?test=1&debug=0#card={cid}")
            try:
                await page.wait_for_function(f"window.LN_READY==='card={cid}' && window.VW_READY===true", timeout=45000)
                break
            except Exception as e:
                if last: raise RuntimeError(f"{cid} did not load twice: {e}") from e
                print(f"[retry] {cid} at {w}x{h} {text}%", flush=True)
                await page.goto("about:blank")
        C = json.loads((ROOT / "content" / "E" / "cards" / f"{cid}.json").read_text(encoding="utf-8"))
        for i, q in enumerate(C["checks"]):
            ty, at, bad = q["type"], f"{cid} {q['id']} {q['type']} {w}x{h} {text}%", []
            if ty not in DRILLS or (only and ty != only):
                continue
            await page.evaluate(f"(()=>{{const c=LN.open['{cid}'],k=LN.ck[c.id]=lnCkNew(c);k.i={max(i - 1, 0)};lnPaint('check');document.querySelector('#lnCheck').scrollIntoView({{block:'end',behavior:'instant'}});lnCheckAct(c,'{'next' if i else 'start'}');}})()")   # opened the way a learner does: Next (or Start)
            if ty in ("frames", "folded"):
                await page.wait_for_function("(a=>a.length>0&&a.every(i=>i.complete&&i.naturalWidth>0))([...document.querySelectorAll('#lnCheck img[data-snap]')])", timeout=90000)
            else:
                await page.wait_for_function(f"window.VW_READY===true && !!SC.drill && SC.drill.type==='{ty}'", timeout=90000)
            await page.wait_for_timeout(350); hid = await page.evaluate(LC.HIDDENQ)
            if hid: bad.append(f"after Next the question is not in view: {hid}")
            await page.evaluate("document.querySelector('#lnQ').scrollIntoView({block:'start'})"); await page.wait_for_timeout(350)
            if ty == "label":
                p = await page.evaluate(PINS)
                if len(p) != len(q["pins"]) or not all(p): bad.append(f"pins drawn {p}")
            shot = OUT / f"{cid}_{q['id']}_{ty}_{w}x{h}_{text}.png"
            cut = await page.evaluate(STILLCUT if ty in ("frames", "folded") else CUTOFF) if ty != "trace" else []
            if cut: bad.append(f"model cut off: {cut[:4]}")
            iss = await page.evaluate("layoutAudit()")
            if ty == "trace":
                c0 = await page.evaluate(LC.CELLJS)
                if not (c0.get("cell") and c0["on"] and c0["under"] == 0 and c0["lab"]): bad.append(f"cell at the start {c0}")
                await page.screenshot(path=str(shot).replace(".png", "_start.png"))
                for _ in range(await page.evaluate("SC.drill.steps.length") - 1):
                    await page.evaluate("document.querySelector('[data-vw=dnext]').click()"); await page.wait_for_timeout(120)
                await page.wait_for_timeout(300)
                c1 = await page.evaluate(LC.CELLJS)
                if not (c1.get("cell") and c1["in"] == q["ends"] and c1["on"] and c1["under"] == 0 and c1["lab"]): bad.append(f"cell at the end {c1}")
                iss += await page.evaluate("layoutAudit()")
            await page.screenshot(path=str(shot))
            if ty == "label":   # after the answer: each pin carries its label, nothing covers anything (one label may fall back to the feedback at 125 %, scene-spec §8a)
                await page.evaluate(f"(()=>{{const c=LN.ck['{cid}'],k=LN.open['{cid}'];c.sel=k.checks[{i}].pins.map(p=>p.answer);lnCheckAct(k,'lcheck',{{}});}})()"); await page.wait_for_timeout(700)
                await page.evaluate("document.querySelector('#lnQ').scrollIntoView({block:'start'})"); await page.wait_for_timeout(150)
                cut = await page.evaluate(CUTOFF)   # the stage grows back and reframes after the answer
                if cut: bad.append(f"answered: model cut off: {cut[:4]}")
                n = await page.evaluate("SC.lbl.filter(it=>SC.drill&&it.done===SC.drill.key&&it.el.offsetParent!==null&&!it.el.classList.contains('hidden')).length")
                if n < len(q["pins"]) - (text != 100): bad.append(f"answered labels drawn {n}/{len(q['pins'])}")
                if text == 100:   # V5d part 2 (G-Art): an answered label never covers its own dot (folding slices, 100 % text)
                    cov = await page.evaluate(OWNDOT)
                    if cov: bad.append(f"answered label covers its own dot: {cov}")
                iss += [dict(x, kind="answered " + x["kind"]) for x in await page.evaluate("layoutAudit()")]
                await page.screenshot(path=str(shot).replace(".png", "_done.png"))
            if ty in ("trace", "day"):   # the right option scores
                want = json.dumps(str(q["options"][q["answer"]]), ensure_ascii=False)   # the app shuffles: find it by its words
                await page.evaluate(f"(()=>{{const w={want},b=[...document.querySelectorAll('#lnCheck [data-ln=pick]')].find(x=>x.textContent.trim().endsWith(w));b&&b.click();}})()"); await page.wait_for_timeout(250)
                if not await page.evaluate(f"LN.ck['{cid}'].res[{i}]===true"): bad.append("the right answer does not score")
            bad += [f"{x['kind']}: {x['what']}" for x in iss] + [f"js-error: {e}" for e in errs]
            errs.clear(); rows.append((at, bad))
    await ctx.close()


async def run(a):
    from playwright.async_api import async_playwright
    OUT.mkdir(parents=True, exist_ok=True)
    srv, base = LC.serve(); rows = []
    jobs = [(s, t) for t in ([100] if a.preview else [100, 125]) for s in list(LC.PREVIEW) + ([] if a.preview else MORE)]
    async with async_playwright() as p:
        kw = {"args": ["--no-sandbox"] + os.environ.get("CHROME_ARGS", "").split()}
        if os.environ.get("CHROME"): kw["executable_path"] = os.environ["CHROME"]
        browser, sem = await p.chromium.launch(**kw), asyncio.Semaphore(a.jobs)

        async def job(s, t):
            async with sem:
                try:
                    await one(browser, base, s, t, a.cards, a.only, rows)
                except Exception as e:
                    rows.append((f"{s[1]}x{s[2]} {t}%", [f"stopped: {type(e).__name__}: {str(e)[:300]}"]))
                if a.debug: print("done", s, t, flush=True)
        await asyncio.gather(*(job(s, t) for s, t in jobs))
        await browser.close()
    srv.shutdown()
    bad = [r for r in sorted(rows) if r[1]]
    for at, b in bad: print("BAD", at, "·", " | ".join(b)[:600])
    (OUT / "report.json").write_text(json.dumps(sorted(rows), ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{'PASS' if rows and not bad else 'FAIL'}: {len(rows) - len(bad)}/{len(rows)} drill views clean · {OUT.relative_to(ROOT)}")
    return 0 if rows and not bad else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cards", nargs="+"); ap.add_argument("--preview", action="store_true"); ap.add_argument("--only", choices=DRILLS)
    ap.add_argument("--jobs", type=int, default=4); ap.add_argument("--debug", action="store_true"); ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if a.dry_run:
        print(f"{len(a.cards)} cards × {5 if a.preview else 14} views"); sys.exit(0)
    sys.exit(asyncio.run(run(a)))
