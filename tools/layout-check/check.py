#!/usr/bin/env python3
"""Biology Studio — layout check (RULES C8 + C13, master plan §8a → build/design-plan.md §2). V1: + 3D list, viewer (2 scenes), viewer rotate.
S1: + Studio (list, card on G-Sci and G-Learn, calibration), Studio rotate, Studio review round trip + reviewer = maker blocked + edit reopens.
W1: + progress map (Map, Board, Your inputs, 3 step pages); W2: + Plan (progress=plan, D-063), step page rotate, map with done shown, progress outside testing mode.
L1: + cards list, card reader (concept, guide, clinical), Remember deck; L2: + lessons path, a lesson, a card in a lesson (scene + no-scene), Mixed review, On the go deck; card mid-Check survives rotate (question, 3D day, scroll).
L1F: + D-053 fold (Check hides the card text; Read again ends the run unscored), saved app/savedAt, pins clear of overlays + pinned labels after a
    label drill, the day drill keeps the ruler clear of overlays (2 phone sizes), mid-word titles (in-app audit). V2: + notochord card; every drill type (the demo fixture ?fixture=drills) on 5 classes × 100/125 % with audit + contact sheet; label pins drawn;
    rotate mid-drill moves the stage (in the Check ↔ beside it) and keeps the view; Try it gets its view back; WebGL context loss redraws.
    V3 (D-075): the trace drill on E05.01.03 at 5 classes × 100/125 % — the marked cell on the stage and clear of the overlays at its start and end,
    its label shown, ▶ steps over the path's keys to the endoderm, the stamp unmasked, the right answer scores; reduced-motion Play steps key to key;
    rotate mid-drill keeps the day.
    V5c part 2: the in-app tests also run on a 3D scene page, so the engine tests are no longer skipped (the report counts them).
    U2 part 2 (D-087): + real-tablet sizes where the window is smaller than the screen (system bars, page zoom, split screen; `screen` emulated, so
    the class must come from the screen's short side), + 150 % / 200 % text, + the six new in-app audit checks (ctrl-overlap, ring-touch, pill-wrap,
    slider-label, stage-collide, no-scroll-cue; V5a part 2: slider-crowd, label-clip (viewer screens re-audited with the stage top scrolled under the header)); --selftest runs each against its v18 case (must fail) and its v19 case (must pass).

Serves the repo, opens every screen at every size of the §8a matrix (phones + tablets in portrait AND landscape,
desktop sizes), at 100 % and 125 % text, light and dark, and runs the in-app audit (src/js/90-layout-audit.js):
overlap · spill · page wider than the screen · tap < --tap · text < --fs-min · fixed bars over controls.
Also checks: the device class each size gets, rotating keeps the place, the in-app tests (?test=1), and the D-031
colour re-check on the Colour key screen (fill or edge >= 3.5:1, label text >= 4.5:1, accent >= 3:1) in both themes.
Writes out/layout-check/report.json, report.md and contact sheets (one PNG per device class) for G-Art.

Run from the repo root:  python tools/layout-check/check.py [--preview] [--only concept] [--debug] [--dry-run] [--selftest] [--out DIR]
Needs: pip install playwright pillow  +  python -m playwright install chromium   (or CHROME=/path/to/chrome)
Exit code 1 if any issue. Owner doc: build/design-plan.md §7. EDIT: sizes in MATRIX, screens in SCREENS.
"""
import argparse, asyncio, functools, http.server, json, os, re, socketserver, sys, threading, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
def pack_code(j):
    import base64
    return "1." + base64.urlsafe_b64encode(json.dumps(j, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).decode().rstrip("=")


PACK_FX = json.loads((ROOT / "tools/layout-check/fixtures/packs.json").read_text(encoding="utf-8"))   # CPA: sample class packs


def pack_key(code):
    h = 0x811C9DC5
    for c in code:
        h = ((h ^ ord(c)) * 0x01000193) & 0xFFFFFFFF
    out = ""
    while h:
        h, r = divmod(h, 36); out = "0123456789abcdefghijklmnopqrstuvwxyz"[r] + out
    return out


PACK_CODE = {k: pack_code(v) for k, v in PACK_FX["links"].items()}

# EDIT: §8a test matrix (CSS px, portrait for phones/tablets; landscape is added by swapping)
MATRIX = {
    "phone":   [(360, 640), (390, 844), (412, 915), (430, 932)],
    "tablet":  [(768, 1024), (800, 1280), (820, 1180), (1024, 1366)],
    "desktop": [(1024, 768), (1280, 720), (1366, 768), (1440, 900), (1920, 1080), (2560, 1440)],
}
PREVIEW = [("phone", 390, 844), ("phone", 844, 390), ("tablet", 820, 1180), ("tablet", 1180, 820), ("desktop", 1440, 900)]
# EDIT (D-087): real tablets — window (w, h) on a screen (sw, sh): system bars, page zoom, split screen. 100/125 %, light + dark.
REAL = [
    ("tablet", 937, 550, 1000, 640, "system bars (owner's tablet)"), ("tablet", 1000, 560, 1080, 640, "system bars"),
    ("tablet", 900, 560, 1000, 640, "page zoom"), ("tablet", 1000, 625, 1280, 800, "page zoom"),
    ("tablet", 560, 900, 640, 1000, "page zoom"), ("tablet", 625, 1000, 800, 1280, "page zoom"),
    ("tablet", 640, 800, 1280, 800, "split screen"), ("tablet", 800, 640, 800, 1280, "split screen"),
    ("tablet", 427, 800, 1280, 800, "1/3 split screen"),
]
SPLIT = {"split screen", "1/3 split screen"}   # these must also get html.in-split; the rest must not
# EDIT (D-087): big text (Android font size / browser text zoom), light only — the preview sizes + the owner's tablet + a split screen
BIG_TEXT = [150, 200]
BIG = PREVIEW + [("tablet", 937, 550), ("tablet", 640, 800)]
# EDIT: screens (hash routes)
SCREENS = {
    "today": "today", "map": "map", "chapter": "map=E05", "concept": "concept=E05.02.01",
    "crosstab": "x=layer&y=day", "cell": "x=layer&y=day&cell=meso%7CWk%203", "settings": "settings", "colours": "colours",
    "scenes": "scene", "viewer": "scene=sc-E00.01.04&day=16", "viewer-axes": "scene=sc-E00.01.01&day=17",
    "viewer-2": "scene=sc-E00.01.02", "viewer-noto": "scene=sc-E05.02.01&day=17", "viewer-tube": "scene=sc-E07.01.01&day=20", "viewer-tube-28": "scene=sc-E07.01.01&day=28", "viewer-back": "scene=sc-E06.01.02&day=22", "viewer-back-30": "scene=sc-E06.01.02&day=30", "viewer-grow": "scene=sc-E06.00.01&day=21", "viewer-grow-56": "scene=sc-E06.00.01&day=56", "viewer-grow-266": "scene=sc-E06.00.01&day=266", "viewer-dia": "scene=sc-E07.05.01&day=32", "viewer-dia-46": "scene=sc-E07.05.01&day=46", "viewer-dia-49": "scene=sc-E07.05.01&day=49", "viewer-dia-112": "scene=sc-E07.05.01&day=112", "viewer-fold": "scene=sc-E06.03.01&day=24", "viewer-fold-28": "scene=sc-E06.03.01&day=28", "viewer-fold-35": "scene=sc-E06.03.01&day=35",   # V5d: body folding
      # V5a: the loft scene (cross-section) at its split day and closed day   # U3b: every scene at its start view (framing, labels off the model)
    "studio": "studio", "studio-card": "studio=E05.01.01", "studio-learn": "studio=E05.01.01&gate=G-Learn", "calib": "calib",
    "progress": "progress", "progress-board": "progress=board", "progress-plan": "progress=plan", "progress-inputs": "progress=inputs",
    "progress-desk": "progress=desk&desk=fresh", "progress-desk-stale": "progress=desk&desk=stale", "progress-desk-empty": "progress=desk&desk=empty",   # W6 Desk tab on the demo snapshots (tools/layout-check/fixtures/desk-*.json; never the network)
    "step": "step=C1", "step-blocked": "step=P1", "step-idea": "step=IB01",
    "cards": "cards", "card": "card=E05.01.01", "card-noto": "card=E05.02.01", "card-guide": "card=E00.01.06", "card-clin": "card=E05.05.01", "deck": "deck",
    "card-research": "card=E05.01.01&facts=research", "card-clin-research": "card=E05.05.01&facts=research",   # SR2 (D-115): the card's Research view (chips on every fact, More open)
    # L2 lessons, Today plans, Mixed review (D-070)
    "lessons": "lessons", "lesson": "lesson=E05", "lesson-noscene": "lesson=E06", "card-lesson": "card=E05.02.01&lesson=E05&step=check",
    "card-lesson-noscene": "card=E06.00.01&lesson=E06", "mix": "mix", "mix-go": "mix=go", "deck-go": "deck=go",
    # SR1 Resources + book cites (D-098)
    "res": "res=book", "res-research": "res=research", "res-src": "res=research&id=R05f", "res-curriculum": "res=curriculum",
    "res-tools": "res=tools", "res-marks": "res=marks", "chapter-sec": "map=E06&sec=E06.06",
    # K5 map views (D-114): Mosaic (+ a picked chapter), River, By layer (Bloom), Explore Bloom + Metro
    "map-pick": "map&pick=E13", "map-week": "map&v=week", "map-week4": "map&v=week&wk=4", "map-layer": "map&v=layer", "explore": "explore",
    "explore-node": "explore&node=meso.cv", "metro": "explore=metro", "metro-line": "explore=metro&line=cv",
    # CB1 chapter boards (docs/board-spec.md): one stop per type, Learn; two in Test me (answered states: board_flows)
    "board-chain": "board=E06&stop=1", "board-fate": "board=E06&stop=5", "board-switch": "board=E06&stop=6", "board-pick": "board=E06&stop=7",
    "board-test": "board=E06&stop=5&mode=test", "board-test-pick": "board=E06&stop=7&mode=test",
    # H2 Reviewer mode — opened with the demo issues (?fixture=review, never GitHub); keep these last (the page reloads once with the fixture)
    "review": "review", "review-news": "review=news", "review-mine": "review=mine", "rcard": "rcard=E05.01.02", "rcard-draft": "rcard=E06.02.01",
    "rtour": "rtour", "rtour-3": "rtour=3", "updates": "updates",
    # H2b guided first session (D-126): a chapter page, the username chapter, the Say hello chapter, the practice card (same demo reload)
    "guide": "guide=1", "guide-6": "guide=6", "guide-9": "guide=9", "rpractice": "rpractice",
    # CPA class packs on the demo packs (?fixture=pack): the maker, a student's pack, items inside a pack, exploring off, a broken link
    "packs": "packs", "packs-find": "packs=find&p=pfx1", "packs-arrange": "packs=arrange&p=pfx1", "packs-share": "packs=share&p=pfx1",
    "pack": "pack=" + PACK_CODE["full"], "pack-guide": "pack=" + PACK_CODE["full"] + "&v=guide", "pack-note": "pack=" + PACK_CODE["full"] + "&at=4", "pack-link": "pack=" + PACK_CODE["full"] + "&at=7",
    "pack-card": f"card=E05.02.01&pk={pack_key(PACK_CODE['full'])}.2", "pack-scene": f"scene=sc-E05.02.01&day=17&pk={pack_key(PACK_CODE['full'])}.3",
    "pack-locked": "pack=" + PACK_CODE["locked"], "pack-locked-scene": f"scene=sc-E05.02.01&day=17&pk={pack_key(PACK_CODE['locked'])}.2", "pack-broken": "pack=1.eyJ0",
    # CPA Part 2, the homework run: first page, then states of the same address set with hwDemo (HW_DEMO); keep them together and in this order
    **{k: "pack=" + PACK_CODE["hw"] + "&at=2" for k in ("pack-hw", "pack-hw-q", "pack-hw-label", "pack-hw-turn", "pack-hw-pics", "pack-hw-end")},
    # L3 episode player (D-127) on the testing-only fixtures (?fixture=player: script.json times, a fake media clock — never real video); last, one reload
    "player-lesson": "ep=S1E01&cut=lesson&t=60", "player-lesson-pause": "ep=S1E01&cut=lesson&idea=i03&at=panel",
    "player-check": "ep=S1E01&cut=lesson&at=check", "player-short": "ep=S1E01&cut=short&t=20", "player-general": "ep=S1E01&cut=general&t=14",
    # S1E03L: S1E03's three-option Check; the end card (Up next · a Short's full episode · S1E08L: the newest episode, no Up next)
    "player-check-mcq": "ep=S1E03&cut=general&at=check", "player-end": "ep=S1E01&cut=general&at=end", "player-end-short": "ep=S1E03&cut=short&at=end", "player-end-newest": "ep=S1E13&cut=general&at=end",
    "player-about": "ep=S1E05&cut=general&t=70",   # S1E05L: About this video under the transcript
    # WEN: the Watch entry with every cut published (the fixtures); today + cards above show what is published now
    "today-watch": "today", "cards-watch": "cards",
}
PLAYER_SCREENS = ("player-lesson", "player-lesson-pause", "player-check", "player-short", "player-general", "player-check-mcq", "player-end", "player-end-short", "player-end-newest", "player-about")
WATCH_SCREENS = ("today-watch", "cards-watch")   # in every full run since DL2 (CI limit 120 min)
REVIEW_SCREENS = ("review", "review-news", "review-mine", "rcard", "rcard-draft", "rtour", "rtour-3", "updates", "guide", "guide-6", "guide-9", "rpractice")

HW_DEMO = {"pack-hw-q": "E05.02.01#q1", "pack-hw-label": "E05.02.01#q5", "pack-hw-turn": "E06.01.03#q5", "pack-hw-pics": "E06.01.02#q5", "pack-hw-end": "done"}
PACK_SCREENS = tuple(k for k in SCREENS if k.startswith("pack"))   # CPA


def expected_class(kind, w, h, sw=None, sh=None):
    """design-plan §2 (D-087): touch — phone vs tablet from the SCREEN's short side, orientation from the window; desktop = fine pointer."""
    land = w > h
    if kind == "desktop":
        return "dev-d"
    if min(sw or w, sh or h) < 600:
        return "dev-pl" if land else "dev-p"
    return "dev-tl" if land else "dev-tp"


def screen_of(w, h):
    for k, rw, rh, sw, sh, _ in REAL:
        if (rw, rh) == (w, h):
            return sw, sh
    return None


TEST_SCENE = "sc-E00.01.04"   # EDIT (V5c part 2): the scene the in-app tests run on — its engine tests need this scene loaded


async def scene_tests(browser, base):
    """V5c part 2: appTests() skips its 3D engine tests while no scene is open, so run it on a scene page too. → (all results, how many are engine-only).
    On a page of its own: the screens of the matrix keep their order and state."""
    ctx = await browser.new_context(viewport={"width": 1280, "height": 800})
    page = await ctx.new_page()
    await page.goto(f"{base}?test=1&debug=0#today")
    await page.wait_for_function("window.BOOTED && MAPD && (MAPD.M || MAPD.err)", timeout=40000)
    flat = await page.evaluate("SC.mod ? null : appTests()")
    await page.evaluate(f"location.hash='#scene={TEST_SCENE}'")
    await page.wait_for_function(f"window.VW_READY===true && ROUTE.id==='{TEST_SCENE}' && !!SC.mod && !!SC.loaded['{TEST_SCENE}']", timeout=60000)
    full = await page.evaluate("appTests()")
    await ctx.close()
    return full, len(full) - len(flat) if flat is not None else 0


def viewports(preview):
    if preview:
        return [(k, w, h) for k, w, h in PREVIEW]
    out = []
    for kind, sizes in MATRIX.items():
        for w, h in sizes:
            out.append((kind, w, h))
            if kind != "desktop":
                out.append((kind, h, w))
    return out


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    handler = functools.partial(Quiet, directory=str(ROOT))
    class Srv(socketserver.ThreadingTCPServer):
        request_queue_size = 128   # L3, 19 Dec: the default listen queue (5) refuses some of the ~30 parallel script loads on Windows → a missing script → random READY timeouts (the W3/SR1 "local load flake")
    srv = Srv(("127.0.0.1", 0), handler)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/"


def shell_diff():
    """V5d (G-Eng): every versioned file index.html loads is precached by sw.js at the same ?v= — a stale line breaks an offline open after an update"""
    import re
    pick = lambda f: set(re.findall(r"((?:src|content)/[\w./-]+\?v=\d+)", (ROOT / f).read_text(encoding="utf-8")))
    page, shell = pick("index.html"), pick("sw.js")
    return [{"kind": "sw-shell", "what": f"{x} is in {a} but not in {b}", "at": "sw.js"} for S, T, a, b in ((page, shell, "index.html", "sw.js SHELL"), (shell, page, "sw.js SHELL", "index.html")) for x in sorted(S - T)]


# CIS: the full run is a list of UNITS — one browser page walk per size × theme × text (every screen, in order: some faults only show in that order,
# V5LF) and one per flow. CI spreads the units over parallel jobs (tools/layout-check/shards.py); a local run does them all.
# EDIT: a new flow in run() = a name here + `if U.start("<name>"):` around its call (shards.py --selftest fails if either is missing).
FLOW_UNITS = ["files", "rotate-map", "rotate-viewer", "viewer-cut", "viewer-day", "studio", "tracker", "learn", "drill", "player", "review",
              "guide", "k5", "look", "dock", "tbf", "subject", "v6", "dl2", "board", "packs", "homework", "sfb", "nav", "opencard", "tip", "resize-load", "real-mode"]


def full_plan(preview=False):
    """[(kind, w, h, themes, texts)] in the order the run opens them."""
    themes, texts = (["light"], [100]) if preview else (["light", "dark"], [100, 125])
    plan = [(k, w, h, themes, texts) for k, w, h in viewports(preview)]
    if not preview:   # D-087: real-tablet sizes (screen ≠ window) + big text
        plan += [(k, w, h, themes, texts) for k, w, h, *_ in REAL]
        plan += [(k, w, h, ["light"], BIG_TEXT) for k, w, h in BIG]
    return plan


def page_unit(kind, w, h, theme, text):
    """A page walk's name; a result's label is this + the screen: "820x1180 light 100% card".
    1024x768 is in the matrix twice, touch (a tablet on its side) and mouse: the mouse one says -desktop."""
    scr = screen_of(w, h)
    twin = "-desktop" if kind == "desktop" and (h, w) in MATRIX["tablet"] else ""
    return f"{w}x{h}{twin}{'@' + str(scr[0]) + 'x' + str(scr[1]) if scr else ''} {theme} {text}%"


def page_units(preview=False):
    return [page_unit(k, w, h, th, tx) for k, w, h, ths, txs in full_plan(preview) for th in ths for tx in txs]


class Units:
    """Which units this run does, which it finished, how long each took and how many results it wrote (report["units"]: the shard balance + the join's check)."""
    def __init__(self, report, wanted=None):
        self.report, self.wanted, self.done, self.cur = report, wanted, [], None

    def rows(self):
        return sum(len(self.report[k]) for k in ("runs", "flows", "rotate"))

    def start(self, name, cond=True):
        self.end()
        if not cond or (self.wanted is not None and name not in self.wanted):
            return False
        self.cur, self.t, self.n = name, time.time(), self.rows()
        print(f"[unit] {time.strftime('%H:%M:%S')} {name}", flush=True)   # always: a run cut off by a time limit shows where it was
        return True

    def end(self):
        if self.cur:
            self.done.append({"unit": self.cur, "s": round(time.time() - self.t, 1), "n": self.rows() - self.n})
        self.cur = None


def units_diff(want, got):
    """Every wanted unit exactly once → [] or one issue per unit that was skipped, ran twice or is unknown."""
    out = [{"kind": "coverage", "what": f"{u}: {'did not run' if not got.count(u) else f'ran {got.count(u)} times'}", "at": "units"} for u in dict.fromkeys(want) if got.count(u) != 1]
    return out + [{"kind": "coverage", "what": f"{u}: not in the unit list", "at": "units"} for u in dict.fromkeys(got) if u not in want]


async def run(a):
    from playwright.async_api import async_playwright
    srv, base = serve()
    FONT[0] = a.font
    vps = viewports(a.preview)
    themes = ["light"] if a.preview else ["light", "dark"]
    texts = [100] if a.preview else [100, 125]
    screens = {k: v for k, v in SCREENS.items() if not a.only or k == a.only}
    out = Path(a.out); (out / "shots").mkdir(parents=True, exist_ok=True)
    report = {"started": time.strftime("%Y-%m-%d %H:%M:%S"), "base": base, "runs": [], "issues": [], "tests": None, "colours": [], "rotate": [], "flows": [], "_out": str(out)}
    U = Units(report, a.units)
    if U.start("files"):
        report["issues"] += shell_diff()   # V5d (G-Eng)
    shots = {}  # class -> list of (label, path)
    async with async_playwright() as p:
        kw = {"args": ["--no-sandbox"] + os.environ.get("CHROME_ARGS", "").split()}   # DL2: CHROME_ARGS="--disable-gpu" = no GPU while a render queue runs (RULES I11)
        if os.environ.get("CHROME"):
            kw["executable_path"] = os.environ["CHROME"]
        try:
            browser = await p.chromium.launch(**kw)
        except Exception:
            browser = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        plan, first_unit = full_plan(a.preview), page_units(a.preview)[0]
        for kind, w, h, p_themes, p_texts in plan:
            touch = kind != "desktop"
            scr = screen_of(w, h)
            for theme in p_themes:
                for text in p_texts:
                    unit = page_unit(kind, w, h, theme, text)
                    if not U.start(unit):
                        continue
                    ckw = {"screen": {"width": scr[0], "height": scr[1]}} if scr else {"screen": {"width": w, "height": h}}
                    ctx = await browser.new_context(viewport={"width": w, "height": h}, has_touch=touch, is_mobile=touch, device_scale_factor=1, color_scheme=theme, **ckw)
                    await ctx.add_init_script(f"try{{localStorage.setItem('biostudio.theme','{theme}')}}catch(e){{}}")
                    if text != 100:
                        await ctx.add_init_script("document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='html{font-size:%d%%!important}';document.head.appendChild(s);});" % text)
                    if a.font:
                        await ctx.add_init_script(FONT_JS % a.font)
                    if a.debug:
                        await ctx.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.classList.add('dbg-boxes'));")
                    page = await ctx.new_page()
                    errors = []
                    page.on("pageerror", lambda e: errors.append(str(e)))
                    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
                    first = True
                    in_fx = False
                    in_pl = False
                    in_pk = False
                    for sname, route in screens.items():
                        if sname in PLAYER_SCREENS + WATCH_SCREENS and not in_pl:   # L3: one reload into the player fixtures; the next player screens change the hash only
                            await page.goto(f"{base}?test=1&debug=0&fixture=player#{route}")
                            await page.wait_for_function("window.BOOTED", timeout=40000)
                            in_pl, in_fx, first = True, True, False
                        elif sname in PACK_SCREENS and not in_pk:   # CPA: one reload into the demo packs
                            await page.goto(f"{base}?test=1&debug=0&fixture=pack#{route}")
                            await page.wait_for_function("window.BOOTED", timeout=40000)
                            in_pk, first = True, False
                        elif sname in REVIEW_SCREENS and not in_fx:   # H2: one reload into the demo issues; the next screens change the hash only
                            await page.goto(f"{base}?test=1&debug=0&fixture=review#{route}")
                            try:
                                await page.wait_for_function("window.BOOTED", timeout=20000)
                            except Exception:   # SR1: the same local load flake as Studio (W3 log; it stopped 3 full local runs here) — reload once, wait longer; a real failure still fails
                                print(f"[retry] review fixture reload at {w}x{h} {theme} {text}%", flush=True)
                                await page.goto(f"{base}?test=1&debug=0&fixture=review#{route}")
                                await page.wait_for_function("window.BOOTED", timeout=40000)
                            in_fx, first = True, False
                        elif first:
                            await page.goto(f"{base}?test=1&debug=0#{route}")
                            try:
                                await page.wait_for_function("window.BOOTED && MAPD && (MAPD.M || MAPD.err)", timeout=20000)
                            except Exception:   # the same local load flake (L3 full runs, 19 Dec) — reload once, wait longer; a real failure still fails
                                print(f"[retry] first load at {w}x{h} {theme} {text}%", flush=True)
                                await page.goto(f"{base}?test=1&debug=0#{route}")
                                await page.wait_for_function("window.BOOTED && MAPD && (MAPD.M || MAPD.err)", timeout=40000)
                            first = False
                        else:
                            await page.evaluate(f"location.hash='#{route}'")
                        await page.wait_for_timeout(120)
                        if route.startswith("scene="):   # 3D viewer: wait for the engine + first frame (V1)
                            sid = route.split("=")[1].split("&")[0]
                            await page.wait_for_function(f"window.VW_READY===true && ROUTE.id==='{sid}'", timeout=30000)
                            await page.wait_for_timeout(80)
                        if route.startswith(("studio", "calib")):   # Studio: wait for cards + sources (S1)
                            try:
                                await page.wait_for_function(f"window.ST_READY==={json.dumps(route)}", timeout=20000)
                            except Exception:   # a known local flake (W3 log: Studio load timeout) — reload once, then wait longer; a real failure still fails
                                await page.goto(f"{base}?test=1&debug=0#{route}")
                                await page.wait_for_function("window.BOOTED", timeout=20000)
                                await page.wait_for_function(f"window.ST_READY==={json.dumps(route)}", timeout=40000)
                        if route.startswith(("cards", "card=", "deck")):   # L1: cards loaded + drawn; a card also waits for its inline 3D
                            await page.wait_for_function(f"window.LN_READY==={json.dumps(route.split('&')[0] if route.startswith('card=') else route.split('=')[0] if route.startswith('deck') else route)}", timeout=20000)
                            if route.startswith("card=") and route.split("&")[0] != "card=E06.00.01":   # the one no-scene card in SCREENS (D-058) has no 3D to wait for; other Ch 6 cards do since V5a + V5c
                                await page.wait_for_function("window.VW_READY===true", timeout=30000)
                                await page.wait_for_timeout(80)
                            if "lesson=" in route:   # L2: the lesson bar is drawn
                                await page.wait_for_function("!!document.querySelector('#lsBar .ls-acts')", timeout=20000)
                                await page.wait_for_timeout(80)
                        if route in ("today", "cards"):   # WEN: the play index read, the Watch card / row drawn
                            drawn = f"window.PL_WATCH===true && ROUTE.name==='{route}' && !!document.querySelector('[data-entry] .pl-ebtns')"
                            try:
                                await page.wait_for_function(drawn, timeout=20000)
                            except Exception:   # the same local load flake as above — reload once, wait longer; a real failure still fails
                                print(f"[retry] watch entry on {sname} at {w}x{h} {theme} {text}%", flush=True)
                                await page.goto(f"{base}?test=1&debug=0{'&fixture=player' if in_pl else '&fixture=review' if in_fx else ''}#{route}")
                                await page.reload()
                                await page.wait_for_function(f"window.BOOTED && {drawn}", timeout=40000)
                        if route.startswith("res="):   # SR1: sources (and, for Curriculum, the map) loaded + the tab drawn
                            await page.wait_for_function("!!CD.src && !!document.querySelector('.res .res-h2') && (ROUTE.view!=='curriculum' || !!MAPD.M)", timeout=20000)
                            await page.wait_for_timeout(80)
                        if sname in REVIEW_SCREENS:   # H2: cards, demo issues and the build log loaded + drawn
                            drawn = f"window.RV_READY==={json.dumps(route)} && (!['review','review=news','review=mine'].includes(window.RV_READY) || (RV.idx && RV.upd && !RV.busy))"
                            try:
                                await page.wait_for_function(drawn, timeout=20000)
                            except Exception:   # DL2: the same local load flake as Studio / the player — reload once, wait longer; a real failure still fails
                                print(f"[retry] {sname} reload at {w}x{h} {theme} {text}%", flush=True)
                                await page.goto(f"{base}?test=1&debug=0&fixture=review#{route}")
                                await page.reload()
                                await page.wait_for_function(f"window.BOOTED && {drawn}", timeout=40000)
                            if route.startswith("review"):
                                await page.evaluate("render()")
                            await page.wait_for_timeout(80)
                        if sname in PLAYER_SCREENS:   # L3: the play file loaded + the player (and any panel / Check) drawn
                            try:
                                await page.wait_for_function(f"window.PL_READY==={json.dumps(route)}", timeout=20000)
                            except Exception:   # L3: the same local load flake as Studio / Review (one in a full local run, 19 Dec) — reload once, wait longer; a real failure still fails
                                print(f"[retry] player {sname} reload at {w}x{h} {theme} {text}%", flush=True)
                                await page.goto(f"{base}?test=1&debug=0&fixture=player#{route}")
                                await page.wait_for_function(f"window.BOOTED && window.PL_READY==={json.dumps(route)}", timeout=40000)
                            await page.wait_for_timeout(80)
                        if route.startswith(("lessons", "lesson=", "mix")):   # L2: lessons + their cards loaded + drawn
                            lsd = f"window.LS_READY==={json.dumps(route.split('=')[0] if route.startswith('mix') else route)}"
                            try:
                                await page.wait_for_function(lsd, timeout=20000)
                            except Exception:   # DL2: on desktop #lessons loads every lesson + cards + map; one local load flake in a full run (22 Dec) — reload once, wait longer; a real failure still fails
                                print(f"[retry] lessons {sname} reload at {w}x{h} {theme} {text}%", flush=True)
                                await page.goto(f"{base}?test=1&debug=0#{route}")
                                await page.reload()
                                await page.wait_for_function(f"window.BOOTED && {lsd}", timeout=40000)
                        if route.startswith("pack"):   # CPA: items, cards and the QR library loaded + drawn
                            await page.wait_for_function("h=>window.PK_READY===h", arg=route, timeout=40000)
                            await page.wait_for_timeout(80)
                            if sname in HW_DEMO:   # a homework question or the result
                                await page.evaluate("w=>hwDemo(w)", HW_DEMO[sname]); await page.wait_for_function("h=>window.PK_READY===h", arg=route, timeout=40000)
                                await page.wait_for_function(HW_READY if "#" in HW_DEMO[sname] else "()=>!!document.querySelector('#hwNm')", timeout=40000); await page.wait_for_timeout(120)
                        if route.startswith("board="):   # CB1: the board, its cards and scenes loaded + drawn
                            await page.wait_for_function(f"window.BD_READY==={json.dumps(route)}", timeout=20000)
                        if route.startswith(("progress", "step")):   # progress map: wait for steps.json + draw (W1)
                            await page.wait_for_function(f"window.TR_READY==={json.dumps(route)}", timeout=20000)
                        if sname in ("pack-card", "pack-scene", "pack-link", "pack-note", "pack-locked-scene"):   # CPA: the pack bar is really on screen (the audit cannot see a missing bar)
                            pkb = await page.evaluate("['[data-pk=home]','.pk-n','.pk-next'].map(q=>{const e=document.querySelector('.pk-bar '+q),r=e&&e.getBoundingClientRect();return !!r&&r.width>8&&r.height>8&&r.left>=0&&r.right<=innerWidth+1&&r.top>=0})")
                            if not all(pkb):
                                report["issues"].append({"kind": "pack-bar", "what": f"Pack, n of m, Next on screen: {pkb}", "at": f"{unit} {sname}"})
                        cls = await page.evaluate("[...document.documentElement.classList].find(c=>c.startsWith('dev-'))")
                        got_theme = await page.evaluate("document.documentElement.dataset.theme")
                        want = expected_class(kind, w, h, *(scr or (None, None)))
                        label = f"{unit} {sname}"
                        iss = await page.evaluate("layoutAudit()")
                        await page.evaluate("scrollTo(0,document.scrollingElement.scrollHeight)")
                        await page.wait_for_timeout(60)
                        iss2 = [i for i in await page.evaluate("layoutAudit()") if i["kind"] == "fixed-over"]
                        await page.evaluate("scrollTo(0,0)")
                        if sname.startswith("viewer"):   # V5a part 2 (owner phone test): scroll the stage's top under the header — no label may sit there
                            if await page.evaluate("(()=>{const s=document.querySelector('#vwStage'),h=document.querySelector('header.top');if(!s||!h)return false;const y=s.getBoundingClientRect().top+scrollY-h.getBoundingClientRect().bottom+70;if(y<=0||document.scrollingElement.scrollHeight-innerHeight<y)return false;scrollTo(0,y);return true;})()"):
                                await page.wait_for_timeout(160)
                                iss2 += [i for i in await page.evaluate("layoutAudit()") if i["kind"] == "label-clip"]
                                await page.evaluate("scrollTo(0,0)")
                                await page.wait_for_timeout(60)
                        if sname in ("res-src", "chapter-sec"):   # SR1 (G-Art r1): the shot shows the ringed row / section, not the page top
                            await page.evaluate("(()=>{const h=document.querySelector('.hit');if(h)h.scrollIntoView({block:'center'});})()")
                            await page.wait_for_timeout(60)
                        found = [dict(i, at=label) for i in iss + iss2]
                        if cls != want:
                            found.append({"kind": "device-class", "what": f"got {cls}, want {want}", "at": label})
                        if scr:   # D-087: split screen = compact chrome, the others never
                            sp = await page.evaluate("document.documentElement.classList.contains('in-split')")
                            want_sp = any((rw, rh) == (w, h) and why in SPLIT for _, rw, rh, _, _, why in REAL)
                            if sp != want_sp:
                                found.append({"kind": "device-class", "what": f"in-split {sp}, want {want_sp}", "at": label})
                        if got_theme != theme:
                            found.append({"kind": "theme", "what": f"page drew {got_theme}, asked for {theme}", "at": label})
                        for e in errors:
                            found.append({"kind": "js-error", "what": e, "at": label})
                        errors.clear()
                        if sname == "colours":
                            ck = await page.evaluate("window.CK_LAST")
                            ui = ck.get("ui", {})
                            if ui and not (ui["lineStrong"] >= 3 and ui["muted"] >= 4.5 and ui["heat3"] >= 4.5):
                                found.append({"kind": "colour", "what": "ui " + json.dumps({k: round(v, 2) for k, v in ui.items()}), "at": label})
                            for k, r in ck.items():
                                if not isinstance(r, dict) or k == "ui":
                                    continue
                                ok = True
                                if k == "accent":
                                    ok = r["cFill"] >= 3 and r["cText"] >= 4.5 and r.get("cAccentText", 9) >= 4.5
                                else:
                                    ok = (r["cFill"] >= 3.5 or r["cEdge"] >= 3.5) and r["cText"] >= 4.5
                                report["colours"].append({"at": label, "token": k, "fill": r["fill"], "cFill": round(r["cFill"], 2), "cEdge": round(r.get("cEdge", 0), 2), "cText": round(r["cText"], 2), "ok": ok})
                                if not ok:
                                    found.append({"kind": "colour", "what": f"{k} fill {r['cFill']:.2f} edge {r.get('cEdge', 0):.2f} text {r['cText']:.2f}", "at": label})
                        if sname == "lesson" and text == 100 and theme == "light" and not scr:   # D-087 (G-Art): More sheet open + Back dock folded, shot + audit
                            if cls == "dev-p":
                                await page.evaluate("dockFoldSet(true)"); await page.wait_for_timeout(120)
                                p2 = out / "shots" / f"{cls}_{w}x{h}_dock-folded.png"; await page.screenshot(path=str(p2)); shots.setdefault(cls, []).append((f"{w}×{h} dock folded", p2))
                                found += [dict(i, at=label + " dock-folded") for i in await page.evaluate("layoutAudit()") if i["kind"] in ("fixed-over", "ctrl-overlap", "tap-small")]
                                await page.evaluate("dockFoldSet(false)")
                            await page.evaluate("$('#moresh').showModal()"); await page.wait_for_timeout(350)
                            p3 = out / "shots" / f"{cls}_{w}x{h}_more-open.png"; await page.screenshot(path=str(p3)); shots.setdefault(cls, []).append((f"{w}×{h} More open", p3))
                            found += [dict(i, at=label + " more-open") for i in await page.evaluate("layoutAudit(document.getElementById('moresh'))")]
                            await page.evaluate("$('#moresh').close()")
                        report["runs"].append({"at": label, "class": cls, "issues": len(found)})
                        report["issues"] += found
                        if scr and text == 100 and theme == "light":   # D-087: the real-tablet sizes get their own contact sheet
                            path = out / "shots" / f"real_{w}x{h}_{sname}.png"
                            await page.screenshot(path=str(path))
                            shots.setdefault("real tablets", []).append((f"{w}×{h} on {scr[0]}×{scr[1]} {sname}", path))
                        elif text in BIG_TEXT and sname in ("today", "card", "card-research", "viewer", "settings", "lesson", "map", "map-week4", "metro-line", "progress-plan", "res-research"):
                            path = out / "shots" / f"big{text}_{w}x{h}_{sname}.png"
                            await page.screenshot(path=str(path))
                            shots.setdefault(f"text {text}", []).append((f"{w}×{h} {sname} {text}%", path))
                        elif text == 100 and theme == "light" or (a.preview and theme == "light" and text == 100):
                            path = out / "shots" / f"{cls}_{w}x{h}_{theme}_{sname}.png"
                            await page.screenshot(path=str(path))
                            shots.setdefault(cls, []).append((f"{w}×{h} {sname}", path))
                        elif text == 125 and theme == "light" and sname in ("concept", "chapter", "settings", "viewer", "viewer-axes", "scenes", "studio-card", "calib", "progress", "progress-plan", "step", "review", "rcard", "rtour", "guide", "guide-9", "rpractice"):
                            path = out / "shots" / f"{cls}_{w}x{h}_125_{sname}.png"
                            await page.screenshot(path=str(path))
                            shots.setdefault(cls + " 125", []).append((f"{w}×{h} {sname} 125%", path))
                        elif text == 100 and theme == "dark" and sname in ("concept", "colours", "today", "crosstab", "viewer", "studio-card", "progress", "progress-board", "progress-plan", "step", "review-mine", "rcard", "guide-6"):
                            path = out / "shots" / f"{cls}_{w}x{h}_{theme}_{sname}.png"
                            await page.screenshot(path=str(path))
                            shots.setdefault(cls + " dark", []).append((f"{w}×{h} {sname}", path))
                    if unit == first_unit:
                        report["tests"] = await page.evaluate("appTests()")   # as before, on the last screen of the first size (state left by every screen)
                        try:
                            full, n3d = await scene_tests(browser, base)
                        except Exception as e:   # the run goes on and still writes its report; the issue below fails it (G-Eng)
                            full, n3d = [], 0
                            print(f"[tests] scene page stopped: {type(e).__name__}: {str(e)[:200]}", flush=True)
                        have = {t["name"] for t in report["tests"]}   # one line per test: one that passed here but fails on the scene page fails
                        bad = {t["name"]: t for t in full if not t["ok"]}
                        report["tests"] = [bad.get(t["name"], t) for t in report["tests"]] + [t for t in full if t["name"] not in have]
                        report["tests3d"] = n3d
                        if n3d < 1:
                            report["issues"].append({"kind": "app-test", "what": "the 3D engine tests did not run on the scene page", "at": "?test=1"})
                        print(f"[tests] {sum(t['ok'] for t in report['tests'])}/{len(report['tests'])} in-app tests, {n3d} of them 3D engine tests", flush=True)
                    await ctx.close()
        if U.start("rotate-map"):
            # rotate keeps place (§8a rule 2): phone portrait → landscape → portrait on a concept + scrolled chapter
            ctx = await browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
            page = await ctx.new_page()
            await page.goto(f"{base}?test=1&debug=0#map=E05")
            await page.wait_for_function("window.BOOTED && MAPD && MAPD.M", timeout=20000)
            await page.evaluate("scrollTo(0,400)"); y0 = await page.evaluate("scrollY")
            for vw, vh in [(844, 390), (390, 844)]:
                await page.set_viewport_size({"width": vw, "height": vh}); await page.wait_for_timeout(200)
                st = await page.evaluate("({h:location.hash,cls:DEV.cls,y:scrollY,len:history.length})")
                ok = st["h"] == "#map=E05" and st["cls"] == ("dev-pl" if vw > vh else "dev-p") and st["y"] > 0
                report["rotate"].append(dict(st, size=f"{vw}x{vh}", ok=ok, y0=y0))
                if not ok:
                    report["issues"].append({"kind": "rotate", "what": json.dumps(st), "at": f"{vw}x{vh}"})
            await ctx.close()
        if U.start("rotate-viewer"):
            # rotate keeps place in the 3D viewer (§2 rule 2, V1): day, camera, cut and open tab survive portrait → landscape → portrait
            ctx = await browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
            page = await ctx.new_page()
            await page.goto(f"{base}?test=1&debug=0#scene=sc-E00.01.04&day=16")
            await page.wait_for_function("window.VW_READY===true", timeout=30000)
            await page.evaluate("SC.eng.orbitBy(30,-10); scSave(); document.querySelector('[data-vw=tab][data-t=view]').click()")
            s0 = await page.evaluate("({h:location.hash, cam:SC.eng.state(), tab:SC.tab})")
            for vw, vh in [(844, 390), (390, 844)]:
                await page.set_viewport_size({"width": vw, "height": vh}); await page.wait_for_timeout(250)
                st = await page.evaluate("({h:location.hash, cam:SC.eng.state(), tab:SC.tab, cls:DEV.cls, w:SC.canvas.clientWidth})")
                ok = st["h"] == s0["h"] and abs(st["cam"]["az"] - s0["cam"]["az"]) < 1e-6 and st["cam"]["day"] == s0["cam"]["day"] and st["tab"] == "view" and st["w"] > 100
                report["rotate"].append({"size": f"{vw}x{vh} viewer", "ok": ok, "h": st["h"], "cls": st["cls"]})
                if not ok:
                    report["issues"].append({"kind": "rotate", "what": "viewer " + json.dumps(st), "at": f"{vw}x{vh}"})
            await ctx.close()
        # V5c: the fixed pair cut — on: faces the section, framed, no overlay or label clash; off: the whole back again
        if U.start("viewer-cut", not a.only or a.only.startswith("viewer")):
            for vw, vh, touch in [(360, 640, True), (640, 360, True), (800, 1280, True), (1280, 720, False)]:
                ctx = await browser.new_context(viewport={"width": vw, "height": vh}, has_touch=touch, is_mobile=touch, reduced_motion="reduce")
                page = await ctx.new_page()
                await page.goto(f"{base}?debug=0#scene=sc-E06.01.02&day=28"); await page.wait_for_function("window.VW_READY===true && ROUTE.id==='sc-E06.01.02'", timeout=30000)
                seen = []
                for on in (True, False):
                    await page.evaluate("document.querySelector('[data-vw=cut]').click()"); await page.wait_for_timeout(400)
                    st = await page.evaluate("({on:SC.eng.state().cut.on,az:Math.round(SC.eng.state().az),start:scAtStart(),bad:layoutAudit().map(i=>i.kind+': '+i.what)})")
                    seen.append(st)
                ok = seen[0]["on"] and seen[0]["az"] == 180 and seen[0]["start"] and not seen[1]["on"] and seen[1]["az"] != 180 and seen[1]["start"] and not seen[0]["bad"] and not seen[1]["bad"]
                report.setdefault("flows", []).append({"flow": f"V5c the pair cut frames its section, and off again ({vw}x{vh})", "ok": bool(ok), "seen": seen})
                await ctx.close()
        # V5LF: an open at another day of the same scene (address day 20 → day 28, as the full run's screen order does) frames that day — the model
        # shrinks as the trunk folds, so a kept day-20 fit left day 28 at 40 % × 44 % (frame-small on CI only; --only runs open each day fresh)
        if U.start("viewer-day", not a.only or a.only.startswith("viewer")):
            for vw, vh, txt in [(360, 640, 100), (844, 390, 200)]:   # the CI failures: phone portrait, and phone landscape at 200 % text (G-A11y)
                ctx = await browser.new_context(viewport={"width": vw, "height": vh}, has_touch=True, is_mobile=True)
                if txt != 100:
                    await ctx.add_init_script("document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='html{font-size:%d%%!important}';document.head.appendChild(s);});" % txt)
                page = await ctx.new_page()
                await page.goto(f"{base}?debug=0#scene=sc-E07.01.01&day=20"); await page.wait_for_function("window.VW_READY===true && ROUTE.id==='sc-E07.01.01'", timeout=30000)
                await page.evaluate("location.hash='#scene=sc-E07.01.01&day=28'"); await page.wait_for_function("window.VW_READY===true && SC.eng && SC.eng.state().day===28", timeout=30000); await page.wait_for_timeout(300)
                fs = await page.evaluate("layoutAudit().filter(i=>i.kind==='frame-small').map(i=>i.what)")
                report.setdefault("flows", []).append({"flow": f"V5LF an open at another day frames that day (day 20 → 28, {vw}x{vh} {txt}%)", "ok": not fs, "seen": fs})
                if txt == 100:   # and the opposite: a scrub keeps the zoom, also through a re-render (theme change) — the model never jumps under the finger
                    z0 = await page.evaluate("SC.eng.state().zoom")
                    await page.evaluate("scDay(22)"); await page.wait_for_timeout(200)
                    await page.evaluate("setTheme(state.settings.theme==='dark'?'light':'dark')"); await page.wait_for_function("window.VW_READY===true", timeout=30000); await page.wait_for_timeout(300)
                    z1 = await page.evaluate("({z:SC.eng.state().zoom,d:SC.eng.state().day})")
                    report["flows"].append({"flow": "V5LF a scrub then a re-render (theme) keeps the zoom", "ok": abs(z1["z"] - z0) < 1e-6 and z1["d"] == 22, "seen": [z0, z1]})
                await ctx.close()
        # Studio (S1): rotate keeps the card, gate and draft edits; a review round trip in the UI (draft → reviewed); reviewer = maker is blocked; an edit reopens
        if U.start("studio", not a.only or a.only.startswith(("studio", "calib"))):
            await studio_flows(browser, base, report)
        # progress map (W1): rotate keeps the step page and scroll; the map with Done shown fits every class
        if U.start("tracker", not a.only or a.only.startswith(("progress", "step"))):
            await tracker_flows(browser, base, report, vps if not a.preview else PREVIEW)
        # L1 learning core: mid-Check rotate keeps the question, 3D day and scroll; real mode: statuses + deck survive a reload
        if U.start("learn", not a.only or a.only.startswith(("card", "deck"))):
            await learn_flows(browser, base, report)
        if U.start("drill", not a.only or a.only.startswith(("card", "drill"))):
            await drill_flows(browser, base, report, a.preview)
        if U.start("player", not a.only or a.only.startswith("player")):   # S1E03L
            await player_flows(browser, base, report)
        if U.start("review", not a.only or a.only.startswith(("review", "rcard", "rtour", "updates"))):
            await review_flows(browser, base, report)
        if U.start("guide", not a.only or a.only.startswith(("guide", "rpractice", "review"))):   # H2b: the guide rule on 13 sizes (portrait + landscape, 125 %) + the guide's flows
            await guide_flows(browser, base, report, a.preview, out)
        if U.start("k5", not a.only or a.only.startswith(("map", "explore", "metro", "concept"))):
            await k5_flows(browser, base, report)
        if U.start("look", not a.only or a.only.startswith(("viewer", "card"))):   # LAT
            await look_flows(browser, base, report, a.preview)
        if U.start("dock", not a.only or a.only.startswith(("viewer", "card", "dock"))):   # FVC
            await dock_flows(browser, base, report, out, a.preview)
        # TBF (T17–T20 tablet run): fold kept across a turn, tablet portrait Mosaic 3 across in book order, no stray " · " before chips
        tbf = not a.only or a.only.startswith(("viewer", "map", "card"))
        if U.start("tbf", tbf):
            await tbf_flows(browser, base, report)
        if U.start("subject", tbf):
            await subject_flows(browser, base, report)   # V5d
        if U.start("v6", tbf):
            await v6_flows(browser, base, report)
        if U.start("dl2", tbf):
            await dl2_flows(browser, base, report)
        if U.start("board", not a.only or a.only.startswith("board")):   # CB1
            await board_flows(browser, base, report)
        if U.start("packs", not a.only or a.only.startswith("pack")):   # CPA
            await pack_flows(browser, base, report)
        if U.start("homework", not a.only or a.only.startswith("pack")):   # CPA Part 2
            await hw_flows(browser, base, report)
        if U.start("sfb", not a.only or a.only.startswith(("card", "player", "viewer"))):   # SFB
            await sfb_flows(browser, base, report)
        if U.start("nav", not a.only or a.only.startswith(("card", "map", "viewer"))):   # GAN
            await nav_flows(browser, base, report); await nav_scene(browser, base, report)
        if U.start("opencard", not a.only or a.only.startswith(("card", "map", "concept"))):   # OCM
            await opencard_flows(browser, base, report)
        if U.start("tip", not a.only or a.only.startswith("viewer")):   # TIP
            await tip_flows(browser, base, report)
        if U.start("resize-load", not a.only or a.only == "today"):   # RBL
            await resize_load_flows(browser, base, report, holds=RESIZE_LOAD_PREVIEW if a.preview else None)
        report.setdefault("flows", [])
        if U.start("real-mode"):
            # real mode (no ?test): saving survives a reload; Back at home stays in the app (C8)
            report.setdefault("flows", [])
            ctx = await browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
            page = await ctx.new_page()
            await page.goto(f"{base}#concept=E05.02.01")
            await page.wait_for_function("window.BOOTED && MAPD && MAPD.M && STORE.mode==='idb'", timeout=20000)
            await page.wait_for_timeout(900)  # debounced save
            await page.reload(); await page.wait_for_function("window.BOOTED && STORE.mode==='idb'", timeout=20000)
            saved = await page.evaluate("!!state.visited['E05.02.01'] && STORE.rev>0")
            report["flows"].append({"flow": "save survives reload", "ok": saved})
            page2 = await ctx.new_page()   # fresh open at Today, then Back
            await page2.goto(f"{base}#today"); await page2.wait_for_function("window.BOOTED", timeout=20000); await page2.wait_for_timeout(150)
            await page2.go_back(); await page2.wait_for_timeout(250)
            page_guard = page2
            guard = await page_guard.evaluate("({h:location.hash, toast:(document.querySelector('#toast')||{}).textContent||''})")
            ok_guard = guard["h"] == "#today" and "Back again" in guard["toast"]
            report["flows"].append({"flow": "Back at home asks before leaving", "ok": ok_guard, "seen": guard})
            bad = await page.evaluate("location.hash='#concept=%E0%A4'; new Promise(r=>setTimeout(()=>r(ROUTE.name),150))")
            report["flows"].append({"flow": "malformed address falls back", "ok": bad in ("today", "concept"), "seen": bad})
            st = await page.evaluate("location.hash='#studio'; new Promise(r=>setTimeout(()=>r({nav:!!document.querySelector('[data-nav=studio]'), msg:document.querySelector('#view').textContent.includes('testing mode only')}),200))")
            report["flows"].append({"flow": "Studio hidden outside testing mode", "ok": (not st["nav"]) and st["msg"], "seen": st})
            st = await page.evaluate("location.hash='#progress'; new Promise(r=>{const t0=Date.now();(function w(){if(window.TR_READY==='progress'||Date.now()-t0>8000)r({nav:!!document.querySelector('[data-nav=progress]'), nodes:document.querySelectorAll('.tr-node').length});else setTimeout(w,100);})();})")
            report["flows"].append({"flow": "progress opens outside testing mode, not in the nav", "ok": (not st["nav"]) and st["nodes"] > 5, "seen": st})
            await ctx.close()
        for f in report["flows"]:
            if not f["ok"]:
                report["issues"].append({"kind": "flow", "what": f["flow"] + " " + json.dumps(f.get("seen", "")), "at": "390x844 real mode"})
        U.end()
        await browser.close()
    srv.shutdown()
    for t in report["tests"] or []:
        if not t["ok"]:
            report["issues"].append({"kind": "app-test", "what": t["name"] + " " + str(t["info"]), "at": "?test=1"})
    report["units"] = U.done
    if not a.only:   # nothing left out, nothing twice — also in a local run (CIS)
        want = page_units(a.preview) + FLOW_UNITS if a.units is None else a.units
        report["issues"] += units_diff(want, [u["unit"] for u in U.done])
        report["issues"] += [{"kind": "coverage", "what": f"{u['unit']}: wrote no result", "at": "units"} for u in U.done if not u["n"] and u["unit"] != "files"]   # files = the version lines only
    extra = [(cls, label, Path(path)) for cls, label, path in report.pop("_extra", [])]
    report["shots"] = {"pages": [[c, l, p.name] for c, v in shots.items() for l, p in v], "flows": [[c, l, p.name] for c, l, p in extra]}   # file names in shots/: shards.py joins the sheets
    for cls, label, path in extra:
        shots.setdefault(cls, []).append((label, path))
    contact(shots, out)
    report.pop("_out", None)
    (out / "report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    write_md(report, out, len(vps), themes, texts, screens)
    return report


async def studio_flows(browser, base, report):
    report.setdefault("flows", [])
    ok = lambda name, cond, seen="": report["flows"].append({"flow": name, "ok": bool(cond), "seen": seen})
    # 1. rotate keeps place: card, gate, an unsaved edit and the scroll position (phone → landscape → portrait; tablet portrait → landscape)
    for (w, h) in [(390, 844), (820, 1180)]:
        ctx = await browser.new_context(viewport={"width": w, "height": h}, has_touch=True, is_mobile=True)
        page = await ctx.new_page()
        await page.goto(f"{base}?test=1&debug=0#studio=E05.01.01&gate=G-Learn")
        await page.wait_for_function("window.ST_READY==='studio=E05.01.01&gate=G-Learn'", timeout=20000)
        await page.evaluate("ST.draft['E05.01.01'].title='Rotate test'; scrollTo(0,300)")
        for vw, vh in [(h, w), (w, h)]:
            await page.set_viewport_size({"width": vw, "height": vh}); await page.wait_for_timeout(250)
            st = await page.evaluate("({h:location.hash, t:ST.draft['E05.01.01'].title, y:scrollY, cls:DEV.cls, gate:document.querySelector('.st').dataset.gate})")
            good = st["h"] == "#studio=E05.01.01&gate=G-Learn" and st["t"] == "Rotate test" and st["gate"] == "G-Learn" and st["y"] > 0
            report["rotate"].append({"size": f"{vw}x{vh} studio", "ok": good, "h": st["h"], "cls": st["cls"]})
            if not good:
                report["issues"].append({"kind": "rotate", "what": "studio " + json.dumps(st), "at": f"{vw}x{vh}"})
        await ctx.close()
    # 2. review round trip in the UI on a desktop (in memory; nothing is saved in testing mode)
    ctx = await browser.new_context(viewport={"width": 1440, "height": 900})
    page = await ctx.new_page()
    await page.goto(f"{base}?test=1&debug=0#studio=E05.01.01")
    await page.wait_for_function("window.ST_READY==='studio=E05.01.01'", timeout=20000)
    await page.evaluate("ST.draft['E05.01.01'].status='draft'; ST.draft['E05.01.01'].review={}; ST.rv={}; render()")

    async def who(by, role, agent):
        await page.fill("#sdBy", by); await page.select_option("#sdRole", role); await page.fill("#sdAgent", agent)

    async def sign(gate):
        if gate != "G-Sci":
            await page.click(f"[data-st-gate='{gate}']"); await page.wait_for_timeout(80)
        for k in await page.evaluate("[...document.querySelectorAll('[data-st-ck]')].filter(i=>!i.checked).map(i=>i.dataset.stCk)"):
            await page.click(f"[data-st-ck='{k}']")   # each click redraws the review pane: query by name, never hold handles
        for ln in await page.evaluate("[...document.querySelectorAll('[data-st-v=ok]')].map(b=>b.dataset.ln)"):
            await page.click(f"[data-st-v='ok'][data-ln='{ln}']")
    # maker reviewing own card is blocked
    await who("Aaditya", "Lead scientist", "Bio · Build · S1 studio")
    await sign("G-Sci")
    blocked = await page.evaluate("document.querySelector('[data-st-act=pass]').disabled && document.querySelector('#sdWhoNote').textContent.length>0")
    ok("Studio: maker can't pass their own card (H2)", blocked)
    await who("Layout-check", "Research librarian", "layout-check flow")
    passable = await page.evaluate("!document.querySelector('[data-st-act=pass]').disabled")
    await page.fill("#sdAgent", ""); await page.type("#sdAgent", "chatX"); typed = await page.evaluate("document.querySelector('#sdAgent').value")
    ok("Studio: typing in the reviewer fields keeps the caret", typed == "chatX", typed)
    await page.fill("#sdAgent", "layout-check flow")
    await page.focus("#sdCk-cited"); await page.keyboard.press("Space"); await page.keyboard.press("Space")
    fid = await page.evaluate("document.activeElement.id")
    ok("Studio: keyboard on a checklist box keeps focus", fid == "sdCk-cited", fid)
    await page.click("[data-st-act=pass]"); await page.wait_for_timeout(80)
    await who("Layout-check", "Learning designer", "layout-check flow")
    await sign("G-Learn")
    await page.click("[data-st-act=pass]"); await page.wait_for_timeout(80)
    r = await page.evaluate("(()=>{const c=ST.draft['E05.01.01'];return {st:c.status, sci:c.review['G-Sci'].result, learn:c.review['G-Learn'].result, f:cardCheck(c,c.id,ST.ctx).filter(i=>i.lvl==='E').map(i=>i.code+' '+i.line)}})()")
    ok("Studio: G-Sci + G-Learn by other roles → reviewed, card-check clean", passable and r["st"] == "reviewed" and not r["f"], r)
    fo = await page.evaluate("({a:document.activeElement.id, dis:document.querySelector('[data-st-act=pass]').disabled})")
    ok("Studio: after Pass, focus is on the result and Pass is off", fo["a"] == "sdGateDone" and fo["dis"], fo)
    # an edit after review sends the card back to draft
    await page.focus("#stp-title"); await page.keyboard.press("End"); await page.keyboard.type("XYZ"); await page.wait_for_timeout(350)
    tv = await page.evaluate("document.querySelector('#stp-title').value")
    ok("Studio: typing that clears passes keeps the caret", tv == "Gastrulation in one pictureXYZ", tv)
    r2 = await page.evaluate("({st:ST.draft['E05.01.01'].status, rv:Object.keys(ST.draft['E05.01.01'].review).length})")
    ok("Studio: editing a reviewed card reopens it as draft", r2["st"] == "draft" and r2["rv"] == 0, r2)
    stale = await page.evaluate("Object.entries(ST.rv).filter(([k,r])=>k.startsWith('E05.01.01|')&&(Object.values(r.checklist).some(Boolean)||Object.values(r.lines).some(Boolean))).length")
    ok("Studio: an edit drops the review ticks", stale == 0, stale)
    # a failed line gives a fix prompt
    await page.evaluate("ST.draft['E05.01.01'].title='Gastrulation in one picture'; ST.rv={}; render()")
    await page.click("[data-st-gate='G-Sci']"); await page.wait_for_timeout(80)
    await who("Layout-check", "Research librarian", "layout-check flow")
    await page.click("[data-st-v='fix'][data-ln='f3']"); await page.fill("[data-st-note='f3']", "test note")
    await page.click("[data-st-act=fail]"); await page.wait_for_timeout(80)
    fp = await page.evaluate("ST.draft['E05.01.01'].review['G-Sci'].lines.f3")
    has = await page.evaluate("!!document.querySelector('[data-st-act=fixprompt]')")
    ok("Studio: a Fix line fails the gate and offers a fix prompt", fp == "fix: test note" and has, fp)
    # import links → a cited line
    await page.fill("#sdImp", "https://pubmed.ncbi.nlm.nih.gov/30346967/"); await page.fill("#sdImpLoc", "CS8"); await page.wait_for_timeout(60)
    line = await page.evaluate("document.querySelector('.st-cline').textContent")
    ok("Studio: a PubMed link becomes a cited line", "[E05.01 · R05a CS8] ✔✔" in line, line)
    # calibration
    await page.evaluate("location.hash='#calib'"); await page.wait_for_function("window.ST_READY==='calib'", timeout=20000)
    sc = await page.evaluate("document.querySelector('.st-score').textContent")
    ok("Studio: calibration — suggester 5/5", "suggester 5/5" in sc, sc)
    await ctx.close()


async def learn_flows(browser, base, report):
    """L1: rotate mid-Check keeps place; a passed Check, Can explain and the deck survive a reload (real mode, IndexedDB); an old save opens."""
    report.setdefault("flows", [])
    def ok(name, cond, info=""):   # failed flows become issues at the end of run() (one place)
        report["flows"].append({"flow": "L1 " + name, "ok": bool(cond), "seen": str(info)[:300]})
    card = json.loads((ROOT / "content" / "E" / "cards" / "E00.01.04.json").read_text())
    # 1. rotate mid-Check (testing mode): question index, 3D day and scroll survive phone portrait → landscape → portrait
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    page = await ctx.new_page()
    await page.goto(f"{base}?test=1&debug=0#card=E00.01.04")
    await page.wait_for_function("window.LN_READY==='card=E00.01.04' && window.VW_READY===true", timeout=30000)
    await page.click("[data-ln=start]")
    fold = await page.evaluate("({on:document.querySelector('#lnCard').classList.contains('ck-on'),body:getComputedStyle(document.querySelector('#lnBody')).display,hid:getComputedStyle(document.querySelector('#lnHid')).display,src:getComputedStyle(document.querySelector('#lnSrc')).display})")
    ok("D-053: a Check run folds the card text away", fold["on"] and fold["body"] == "none" and fold["src"] == "none" and fold["hid"] != "none", fold)
    await page.click("[data-ln=reread]"); await page.wait_for_timeout(200)
    back = await page.evaluate("({run:!!LN.ck['E00.01.04'],on:document.querySelector('#lnCard').classList.contains('ck-on'),body:getComputedStyle(document.querySelector('#lnBody')).display,start:!!document.querySelector('[data-ln=start]'),checks:(state.cards['E00.01.04']||{}).checks||0})")
    ok("D-053: Read again ends the run unscored", (not back["run"]) and (not back["on"]) and back["body"] != "none" and back["start"] and back["checks"] == 0, back)
    await page.click("[data-ln=start]")
    q = card["checks"][0]
    if q["type"] == "mcq":
        await page.click(f'[data-ln=pick][data-o="{q["answer"]}"]')
    else:
        await page.click("[data-ln=order]")
    await page.click("[data-ln=next]")
    await page.evaluate("document.querySelector('#lnCheck').scrollIntoView()")
    s0 = await page.evaluate("({h:location.hash,i:LN.ck['E00.01.04'].i,day:SC.st['sc-E00.01.04'].day,y:scrollY})")
    for vw, vh in [(844, 390), (390, 844)]:
        await page.set_viewport_size({"width": vw, "height": vh}); await page.wait_for_timeout(250)
        st = await page.evaluate("({h:location.hash,i:LN.ck['E00.01.04'].i,day:SC.st['sc-E00.01.04'].day,y:scrollY,cls:DEV.cls,q:!!document.querySelector('#lnQ'),w:SC.canvas.clientWidth})")
        good = st["h"] == s0["h"] and st["i"] == 1 and st["day"] == s0["day"] and st["q"] and st["y"] > 0 and st["w"] > 100
        report["rotate"].append({"size": f"{vw}x{vh} card", "ok": good, "h": st["h"], "cls": st["cls"]})
        if not good:
            report["issues"].append({"kind": "rotate", "what": "card " + json.dumps(st), "at": f"{vw}x{vh}"})
    await ctx.close()
    # 2. real mode: pass the Check, explain, reload → statuses + deck kept; the deck schedules Got it at +3 days
    ctx = await browser.new_context(viewport={"width": 1366, "height": 768})
    page = await ctx.new_page()
    await page.goto(f"{base}#card=E00.01.04")
    await page.wait_for_function("window.LN_READY==='card=E00.01.04' && STORE.mode==='idb'", timeout=30000)
    await page.click("[data-ln=start]")
    for q in card["checks"]:
        if q["type"] == "mcq":
            await page.click(f'[data-ln=pick][data-o="{q["answer"]}"]')
        else:
            await page.evaluate("(()=>{const c=LN.ck['E00.01.04'];c.ord=c.ord.slice().sort((a,b)=>a-b);})()")   # the right order = the options as listed (card-spec)
            await page.click("[data-ln=order]")
        await page.click("[data-ln=next]")
    res = await page.inner_text("#lnRes")
    ok("Card: a clean Check run marks Understood", "Understood" in res, res)
    await page.click("[data-ln=exshow]"); await page.click("[data-ln=exyes]")
    await page.wait_for_timeout(900)
    await page.reload(); await page.wait_for_function("window.LN_READY==='card=E00.01.04'", timeout=30000)
    st = await page.evaluate("({s:lnStatus('E00.01.04'),d:Object.keys(state.deck).length,rev:STORE.rev})")
    ok("Card: Can explain + deck survive a reload (IndexedDB)", st["s"] == "exp" and st["d"] == len(card["remember"]), st)
    await page.evaluate("stTouch('E05.01.01')"); await page.wait_for_timeout(900)
    sv = await page.evaluate("(async()=>{const s=await idbGet(STORE.db);return {mem:state.savedAt,db:s.savedAt,app:state.app,dbApp:s.app,v:APP.v,name:stLocalDate()};})()")
    ok("L1F: memory carries savedAt + app of the last write (backup tells the truth)", sv["mem"] == sv["db"] and sv["app"] == sv["v"] == sv["dbApp"], sv)
    await page.evaluate("for(const k in state.deck)state.deck[k].due=Date.now()-1000;stSave()"); await page.wait_for_timeout(700)
    await page.evaluate("location.hash='#deck'"); await page.wait_for_function("window.LN_READY==='deck'", timeout=20000)
    await page.click("[data-ln=dstart]"); await page.click("[data-ln=dshow]"); await page.click("[data-ln=dgot]")
    d = await page.evaluate("(()=>{const x=Object.values(state.deck).find(v=>v.n===1);return x?Math.round((x.due-lnDay0(Date.now()))/864e5):null;})()")
    ok("Deck: Got it brings a prompt back in 3 days", d == 3, d)
    # SR2 (D-115): Book · Research — Book by default; Research adds the chips + opens More, in place (focus stays); saved across a reload; guide cards have no switch
    CH = "(()=>{const t=[...document.querySelectorAll('#lnCard .ln-text .src-chip')].filter(x=>!x.closest('#lnSrc'));return t.length;})()"
    await page.evaluate("location.hash='#card=E05.01.01'"); await page.wait_for_function("window.LN_READY==='card=E05.01.01'", timeout=30000)
    b = await page.evaluate("({sv:lnSV(LN.open['E05.01.01']),chips:" + CH + ",cur:document.querySelector('.ln-sv [aria-current=true]')?.dataset.v,cls:document.querySelector('#lnCard').classList.contains('src-book')})")
    await page.click(".ln-sv [data-v=research]"); await page.wait_for_timeout(200)
    r = await page.evaluate("({sv:state.settings.src,chips:" + CH + ",more:!document.querySelector('#lnMore')||document.querySelector('#lnMore').open,first:document.querySelector('#lnSrc p b')?.textContent,focus:document.activeElement?.dataset?.v,cls:document.querySelector('#lnCard').classList.contains('src-research'),ready:window.LN_READY})")
    ok("SR2 Book by default (fewer chips on fact lines), Research adds them, opens More, lists research first, focus stays",
       b["sv"] == "book" and b["cur"] == "book" and b["cls"] and r["sv"] == "research" and r["chips"] > b["chips"] and r["more"] and r["first"] == "Checked against" and r["focus"] == "research" and r["cls"], [b, r])
    await page.wait_for_timeout(900); await page.reload(); await page.wait_for_function("window.LN_READY==='card=E05.01.01'", timeout=30000)
    k = await page.evaluate("({s:state.settings.src,cur:document.querySelector('.ln-sv [aria-current=true]')?.dataset.v})")
    ok("SR2 the Research choice survives a reload (saved on the device)", k == {"s": "research", "cur": "research"}, k)
    await page.click(".ln-sv [data-v=book]"); await page.wait_for_timeout(900)
    await page.evaluate("location.hash='#card=E00.01.06'"); await page.wait_for_function("window.LN_READY==='card=E00.01.06'", timeout=30000)   # the guide card (kind: guide)
    g = await page.evaluate("({sw:!!document.querySelector('.ln-sv'),s:state.settings.src})")
    ok("SR2 guide cards have no switch; Book is back", g == {"sw": False, "s": "book"}, g)
    # 3. an old (v6) save opens and is back-filled (A1, A4)
    # V5LF: freeze the app's own saves first (a pending debounced save, or one fired by a hash change, overwrote the old save on slow CPUs → CI red)
    await page.evaluate("""(async()=>{STORE.mode='frozen-test';clearTimeout(STORE.timer);localStorage.removeItem(CONFIG.keys.stash);while(STORE.busy)await new Promise(r=>setTimeout(r,50));const tx=STORE.db.transaction('state','readwrite');tx.objectStore('state').put({schema:1,rev:STORE.rev,app:6,visited:{'E05.01.01':5},answers:{},settings:{theme:'light',motion:'system',t:1},last:{route:'today'}},'main');await new Promise(r=>tx.oncomplete=r);})()""")
    await page.evaluate("history.replaceState(history.state,'','#card=E05.01.01')"); await page.reload(); await page.wait_for_function("window.LN_READY==='card=E05.01.01'", timeout=30000)   # V5LF: no hashchange → no save before the reload
    st = await page.evaluate("({c:typeof state.cards,d:typeof state.deck,l:state.settings.level,v:state.visited['E05.01.01']})")
    ok("Old save (v6) opens with cards + deck back-filled", st == {"c": "object", "d": "object", "l": "general", "v": 5}, st)
    av = await page.evaluate("({app:state.app,v:APP.v})")
    ok("L1F: an old save's app is bumped to the running version on load", av["app"] == av["v"], av)
    await ctx.close()


FONT = [None]   # set from --font (drill flows use it too)

TRACE_CARD = "E05.01.03"   # EDIT (V3): the card whose Check carries a trace drill
# V5e part 2 (G-A11y, RULES C13): after Start / Next the question starts below the pinned picture and above the bottom bar (also used by card_drills.py)
HIDDENQ = """(()=>{const q=document.querySelector('#lnQ').getBoundingClientRect(),p=document.querySelector('#lnPin'),n=document.querySelector('#nav'),b=LN.pinAbove&&p?p.getBoundingClientRect().bottom:0,
  r=n&&DEV.cls==='dev-p'?n.getBoundingClientRect():null,lim=r&&r.height&&r.top>innerHeight/2?Math.min(innerHeight,r.top):innerHeight;
  return q.top<b-1||q.top<lookArea().top-1||q.top>lim-24?`question y ${Math.round(q.top)}, picture ends ${Math.round(b)}, room to ${Math.round(lim)}`:'';})()"""
CELLJS = """(()=>{const st=document.querySelector('#vwStage').getBoundingClientRect(),A=SC.eng.anchors(false),k=Object.keys(A).find(x=>x.startsWith('tracer-')),a=k&&A[k];
  const R=e=>e&&e.offsetParent!==null?e.getBoundingClientRect():null,ov=['#vwStamp','#vwDisc','#vwGiz','#vwScale'].map(s=>R(document.querySelector(s))).filter(Boolean);
  if(!a)return {cell:false};const x=st.left+a.s.x,y=st.top+a.s.y,r=10,hit=o=>x+r>o.left&&x-r<o.right&&y+r>o.top&&y-r<o.bottom;
  const lb=SC.lbl.find(it=>it.at===k),lab=!!(lb&&lb.el&&!lb.el.classList.contains('hidden'));
  return {cell:true,in:a.in,on:x-r>=st.left&&x+r<=st.right&&y-r>=st.top&&y+r<=st.bottom,under:ov.filter(hit).length,lab,day:SC.eng.state().day,stamp:document.querySelector('#vwStamp').innerText};})()"""


async def trace_open(page, base):
    await page.goto(f"{base}?test=1&debug=0#card={TRACE_CARD}")
    await page.wait_for_function(f"window.LN_READY==='card={TRACE_CARD}' && window.VW_READY===true", timeout=30000)
    await page.evaluate(f"(()=>{{const c=LN.open['{TRACE_CARD}'],k=LN.ck[c.id]=lnCkNew(c);k.i=c.checks.findIndex(q=>q.type==='trace');lnPaint('check');}})()")
    await page.wait_for_function("window.VW_READY===true && !!SC.drill && SC.drill.type==='trace'", timeout=30000)
    await page.wait_for_timeout(500)


async def trace_flows(browser, base, report, preview, ok, out):
    """V3 (card-spec §2a trace, D-075): the trace drill at 5 classes × 100/125 %, reduced-motion Play, rotate mid-drill."""
    for kind, w, h in PREVIEW:
        for text in ([100] if preview else [100, 125]):
            ctx = await browser.new_context(viewport={"width": w, "height": h}, has_touch=kind != "desktop", is_mobile=kind != "desktop", device_scale_factor=1)
            if FONT[0]:
                await ctx.add_init_script(FONT_JS % FONT[0])
            if text != 100:
                await ctx.add_init_script("document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='html{font-size:%d%%!important}';document.head.appendChild(s);});" % text)
            page = await ctx.new_page(); errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            await trace_open(page, base)
            cls = await page.evaluate("DEV.cls"); at = f"{w}x{h} {text}%"
            await page.evaluate("document.querySelector('#lnQ').scrollIntoView({block:'start'})"); await page.wait_for_timeout(150)
            c0 = await page.evaluate(CELLJS)
            ok(f"V3 trace: the cell starts in the epiblast, on the stage, clear of the overlays, labelled; stamp shows the day at {at}",
               c0.get("cell") and c0["in"] == "epiblast" and c0["on"] and c0["under"] == 0 and c0["lab"] and "?" not in c0["stamp"] and "15" in c0["stamp"], c0)
            iss = await page.evaluate("layoutAudit()")
            report["runs"].append({"at": at + " trace start", "class": cls, "issues": len(iss)})
            report["issues"] += [dict(x, at=at + " trace") for x in iss]
            steps = await page.evaluate("SC.drill.steps.length")
            for _ in range(steps - 1):
                await page.evaluate("document.querySelector('[data-vw=dnext]').click()"); await page.wait_for_timeout(120)
            await page.wait_for_timeout(300)
            c1 = await page.evaluate(CELLJS)
            ok(f"V3 trace: ▶ steps to the path's end — endoderm, on the stage, clear of the overlays at {at}",
               c1.get("cell") and c1["in"] == "endoderm" and abs(c1["day"] - 17) < 1e-6 and c1["on"] and c1["under"] == 0 and c1["lab"], c1)
            iss = await page.evaluate("layoutAudit()")
            report["runs"].append({"at": at + " trace end", "class": cls, "issues": len(iss)})
            report["issues"] += [dict(x, at=at + " trace end") for x in iss] + [{"kind": "js-error", "what": e, "at": at + " trace"} for e in errs]
            path = out / f"{cls}_{w}x{h}_{text}_drill_trace.png"
            await page.screenshot(path=str(path))
            report["_extra"].append((cls + (" 125" if text != 100 else "") + " drills", f"{w}×{h} trace (day 17){' 125%' if text != 100 else ''}", str(path)))
            await page.evaluate("(()=>{const b=[...document.querySelectorAll('#lnCheck [data-ln=pick]')].find(x=>x.textContent.trim()==='Endoderm');b&&b.click();})()"); await page.wait_for_timeout(300)
            res = await page.evaluate(f"(()=>{{const c=LN.ck['{TRACE_CARD}'];return {{res:c.res[c.i],fb:!!document.querySelector('#lnFb')}};}})()")
            ok(f"V3 trace: the right answer scores, feedback shown at {at}", res["res"] is True and res["fb"], res)
            await page.evaluate("document.querySelector('#lnCheck [data-ln=next]').click()"); await page.wait_for_timeout(700)   # finish the run: Try it gets its view back, with no marked cell (G-Eng V3)
            gone = await page.evaluate("({drill:!!SC.drill,trace:SC.eng.state().trace||null,anchor:Object.keys(SC.eng.anchors(false)).some(k=>k.startsWith('tracer-')),saved:Object.values(SC.st).some(s=>s&&s.trace)})")
            ok(f"V3 trace: after the run Try it has no marked cell at {at}", not gone["drill"] and gone["trace"] is None and not gone["anchor"] and not gone["saved"], gone)
            await ctx.close()
    # reduced motion: Play steps from path key to path key (spec §8a)
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, reduced_motion="reduce")
    page = await ctx.new_page()
    await trace_open(page, base)
    await page.evaluate("document.querySelector('[data-vw=play]').click()")
    seen = set()
    for _ in range(40):
        seen.add(round(await page.evaluate("SC.eng.state().day"), 2)); await page.wait_for_timeout(150)
    steps = set(round(x, 2) for x in await page.evaluate("SC.drill.steps"))
    ok("V3 trace: reduced-motion Play steps key to key (no in-between days)", seen <= steps and len(seen) >= 3, {"seen": sorted(seen), "steps": sorted(steps)})
    # rotate mid-drill (phone portrait → landscape → portrait): the day and the drill are kept
    await page.evaluate("scStop();scDay(15.9)"); await page.wait_for_timeout(200)
    kept = []
    for vw, vh in [(844, 390), (390, 844)]:
        await page.set_viewport_size({"width": vw, "height": vh}); await page.wait_for_timeout(700)
        kept.append(await page.evaluate("({type:SC.drill&&SC.drill.type,day:SC.eng.state().day,cls:DEV.cls,cell:!!SC.eng.anchors(false)['tracer-t-endo']})"))
    good = all(k["type"] == "trace" and abs(k["day"] - 15.9) < 1e-6 and k["cell"] for k in kept)
    report["rotate"].append({"size": "844x390 ↔ 390x844 trace", "ok": good, "cls": kept[-1]["cls"]})
    if not good:
        report["issues"].append({"kind": "rotate", "what": "trace " + json.dumps(kept), "at": "844x390"})
    await ctx.close()
FONT_JS = "document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent=':root{--font:\"%s\",sans-serif!important}';document.head.appendChild(s);});"


async def drill_flows(browser, base, report, preview):
    """V2 (card-spec §2a): each drill type of the demo fixture (?test=1&fixture=drills, E05.02.01) at 5 sizes × 100/125 % — audit, pins, contact sheet;
    rotate mid-drill; Try it's view comes back; WebGL context loss redraws (V1 note)."""
    report.setdefault("flows", []); report.setdefault("_extra", [])
    out = Path(report["_out"]) / "shots"
    def ok(name, cond, info=""):
        report["flows"].append({"flow": "V2 " + name, "ok": bool(cond), "seen": str(info)[:300]})
    fx = json.loads((ROOT / "tools" / "layout-check" / "fixtures" / "E05.02.01-drills.json").read_text())
    for kind, w, h in PREVIEW:
        for text in ([100] if preview else [100, 125]):
            ctx = await browser.new_context(viewport={"width": w, "height": h}, has_touch=kind != "desktop", is_mobile=kind != "desktop", device_scale_factor=1)
            if FONT[0]:
                await ctx.add_init_script(FONT_JS % FONT[0])
            if text != 100:
                await ctx.add_init_script("document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='html{font-size:%d%%!important}';document.head.appendChild(s);});" % text)
            page = await ctx.new_page(); errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            await page.goto(f"{base}?test=1&debug=0&fixture=drills#card=E05.02.01")
            await page.wait_for_function("window.LN_READY==='card=E05.02.01' && window.VW_READY===true", timeout=30000)
            await page.click("[data-ln=start]")
            for i, q in enumerate(fx["checks"]):
                if i:
                    await page.evaluate(f"(()=>{{LN.ck['E05.02.01'].i={i - 1};document.querySelector('#lnCheck').scrollIntoView({{block:'end',behavior:'instant'}});lnCheckAct(LN.open['E05.02.01'],'next');}})()")   # the way a learner gets there: scrolled down to Next (V5e part 2)
                await page.wait_for_timeout(300)
                if q["type"] in ("rotate", "day", "label"):
                    await page.wait_for_function("window.VW_READY===true && !!SC.drill", timeout=30000)
                else:
                    await page.wait_for_function("[...document.querySelectorAll('#lnCheck img[data-snap]')].every(i=>i.complete&&i.naturalWidth>0)", timeout=30000)
                await page.wait_for_timeout(250)
                cls = await page.evaluate("DEV.cls")
                label = f"{w}x{h} {text}% drill {q['type']}"
                hid = await page.evaluate(HIDDENQ)
                ok(f"after Next the question is in view at {w}x{h} {text}% ({q['type']})", not hid, hid)
                if q["type"] == "label":
                    pins = await page.evaluate("[...document.querySelectorAll('.vw-pin')].map(p=>!p.classList.contains('hidden'))")
                    ok(f"label pins drawn at {w}x{h} {text}%", len(pins) == len(q["pins"]) and all(pins), pins)
                    PINJS = """(()=>{const R=e=>e&&e.offsetParent!==null?e.getBoundingClientRect():null,ov=['#vwStamp','#vwDisc','#vwGiz','#vwScale'].map(s=>R(document.querySelector(s))).filter(Boolean),
                      hit=(a,b)=>a.left<b.right-1&&a.right>b.left+1&&a.top<b.bottom-1&&a.bottom>b.top+1,pins=[...document.querySelectorAll('.vw-pin:not(.hidden)')].map(R);
                      const labs=SC.lbl.filter(it=>SC.drill&&it.done===SC.drill.key).map(it=>R(it.el));
                      return {pins:pins.length,under:pins.filter(p=>ov.some(o=>hit(p,o))).length,labs:labs.length,labUnder:labs.filter(p=>ov.some(o=>hit(p,o))||pins.some(o=>hit(p,o))).length};})()"""
                    pv = await page.evaluate(PINJS)
                    ok(f"L1F: label pins clear of the stamp, notes, gizmo + scale at {w}x{h} {text}%", pv["under"] == 0, pv)
                    await page.evaluate(f"(()=>{{const c=LN.ck['E05.02.01'],k=LN.open['E05.02.01'];c.sel=k.checks[{i}].pins.map(p=>p.answer);lnCheckAct(k,'lcheck',{{}});}})()"); await page.wait_for_timeout(700)
                    pv = await page.evaluate(PINJS)
                    need = len(q["pins"]) if text == 100 else len(q["pins"]) - 1   # scene-spec §8a: on the tightest stages (125 % text) one pinned label may fall back to the Check feedback (Pin n: …)
                    ok(f"L1F: answered label drill — each pin carries its label, clear of overlays at {w}x{h} {text}%", pv["pins"] == len(q["pins"]) and pv["labs"] >= need and pv["under"] == 0 and pv["labUnder"] == 0, pv)
                if q["type"] == "day":
                    stamp = await page.inner_text("#vwStamp")
                    ok(f"day stamp masked at {w}x{h} {text}%", "?" in stamp and str(q["show"]["day"]) not in stamp, stamp)
                await page.evaluate("document.querySelector('#lnQ').scrollIntoView({block:'start'})"); await page.wait_for_timeout(100)
                iss = await page.evaluate("layoutAudit()")
                report["runs"].append({"at": label, "class": cls, "issues": len(iss)})
                report["issues"] += [dict(x, at=label) for x in iss] + [{"kind": "js-error", "what": e, "at": label} for e in errs]
                errs.clear()
                if text == 100 or q["type"] in ("label", "frames"):
                    path = out / f"{cls}_{w}x{h}_{text}_drill_{q['type']}.png"
                    await page.screenshot(path=str(path))
                    report["_extra"].append((cls + (" 125" if text != 100 else "") + " drills", f"{w}×{h} {q['type']}{' 125%' if text != 100 else ''}", str(path)))
            # leaving the drills gives Try it its own view back
            await page.evaluate("(()=>{const c=LN.ck['E05.02.01'];c.i=0;c.pick=null;c.done=true;lnPaint('check');})()"); await page.wait_for_timeout(500)
            back = await page.evaluate("({drill:!!SC.drill,inVw:!!document.querySelector('#lnVw canvas'),day:SC.eng.state().day})")
            ok(f"Try it gets its view back at {w}x{h} {text}%", not back["drill"] and back["inVw"] and back["day"] == 17, back)
            await ctx.close()
    # rotate mid-drill: phone portrait (stage in the Check) → landscape (beside it) → portrait; the turned view is kept
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    page = await ctx.new_page()
    await page.goto(f"{base}?test=1&debug=0&fixture=drills#card=E05.02.01")
    await page.wait_for_function("window.LN_READY==='card=E05.02.01' && window.VW_READY===true", timeout=30000)
    await page.click("[data-ln=start]"); await page.wait_for_function("window.VW_READY===true && !!SC.drill", timeout=30000)
    await page.evaluate("document.querySelector('[data-vw=turn][data-d=r]').click()"); await page.wait_for_timeout(200)
    az0 = await page.evaluate("SC.eng.state().az")
    for vw, vh, where in [(844, 390, "#lnVw"), (390, 844, "#lnDVw")]:   # phone landscape: the drill sits in the (then sticky) 3D column
        await page.set_viewport_size({"width": vw, "height": vh}); await page.wait_for_timeout(600)
        await page.evaluate("document.querySelector('#lnQ').scrollIntoView({block:'start'})"); await page.wait_for_timeout(150)
        st = await page.evaluate(f"(()=>{{const c=document.querySelector('{where} canvas'),r=c&&c.getBoundingClientRect();return {{in:!!c,vis:!!r&&r.bottom>0&&r.top<innerHeight&&r.height>100,az:SC.eng.state().az,q:LN.ck['E05.02.01'].i,cls:DEV.cls}};}})()")
        good = st["in"] and st["vis"] and abs(st["az"] - az0) < 1e-6 and st["q"] == 0   # the stage is on screen beside/with the question
        report["rotate"].append({"size": f"{vw}x{vh} drill", "ok": good, "cls": st["cls"]})
        if not good:
            report["issues"].append({"kind": "rotate", "what": "drill " + json.dumps(st), "at": f"{vw}x{vh}"})
    # the rotate drill scores the live view: matching the target passes
    await page.evaluate("(()=>{const t=SC.loaded['sc-E05.02.01'].views.find(v=>v.id==='top');SC.eng.view(t.azimuth_deg+10,t.elevation_deg-5,null);scSave();})()")
    await page.click("[data-ln=rcheck]"); await page.wait_for_timeout(200)
    ok("rotate drill: a view 10° off the target counts", await page.evaluate("LN.ck['E05.02.01'].res[0]===true"))
    await ctx.close()
    # L1F (T8): the day drill on E05.05.01 (sc-E00.01.02, with a 1 mm ruler) opens with the embryo + whole ruler clear of the overlays
    day_i = next(i for i, q in enumerate(json.loads((ROOT / "content" / "E" / "cards" / "E05.05.01.json").read_text())["checks"]) if q["type"] == "day")
    for vw, vh in [(360, 804), (640, 360), (390, 844)]:
        ctx = await browser.new_context(viewport={"width": vw, "height": vh}, has_touch=True, is_mobile=True)
        page = await ctx.new_page()
        await page.goto(f"{base}?test=1&debug=0#card=E05.05.01")
        await page.wait_for_function("window.LN_READY==='card=E05.05.01' && window.VW_READY===true", timeout=30000)
        await page.evaluate(f"(()=>{{const c=LN.open['E05.05.01'];const k=LN.ck[c.id]=lnCkNew(c);k.i={day_i};lnPaint('check');}})()")
        await page.wait_for_function("window.VW_READY===true && !!SC.drill && SC.drill.type==='day'", timeout=30000); await page.wait_for_timeout(500)
        fr = await page.evaluate("""(()=>{const st=document.querySelector('#vwStage').getBoundingClientRect(),b=SC.eng.screenBox(),R=e=>e&&e.offsetParent!==null?e.getBoundingClientRect():null;
          const box={left:st.left+b.l,right:st.left+b.r,top:st.top+b.t,bottom:st.top+b.b},ov=['#vwStamp','#vwDisc','#vwGiz','#vwScale'].map(s=>R(document.querySelector(s))).filter(Boolean);
          const hit=o=>box.left<o.right-1&&box.right>o.left+1&&box.top<o.bottom-1&&box.bottom>o.top+1;
          return {inside:box.left>=st.left-1&&box.right<=st.right+1&&box.top>=st.top-1&&box.bottom<=st.bottom+1,under:ov.filter(hit).length,zoom:+SC.eng.state().zoom.toFixed(2),h:Math.round(st.height)};})()""")
        ok(f"L1F: day drill keeps the embryo + ruler in view, clear of overlays at {vw}x{vh}", fr["inside"] and fr["under"] == 0, fr)
        await ctx.close()
    await trace_flows(browser, base, report, preview, ok, out)
    # WebGL context loss (V1 note): lose + restore → the scene draws again, no error message left up
    ctx = await browser.new_context(viewport={"width": 1366, "height": 768})
    page = await ctx.new_page(); errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    await page.goto(f"{base}?test=1&debug=0#scene=sc-E05.02.01&day=17")
    await page.wait_for_function("window.VW_READY===true", timeout=30000)
    lit = "(()=>{const r=SC.eng.snapshot(SC.eng.state(),160,100);return r?r.url.length:0;})()"
    n0 = await page.evaluate(lit)
    lost = await page.evaluate("SC.eng.loseContext(400)")
    await page.wait_for_timeout(300); mid = await page.evaluate("SC.eng.lost()")
    await page.wait_for_timeout(2500)
    st = await page.evaluate("({lost:SC.eng.lost(),msg:!document.querySelector('#vwLost').classList.contains('hidden')})")
    n1 = await page.evaluate(lit)
    # DSC: a still draws the state it is given — two stills that differ only by the cut (the demo frames options, cut.at 0.2 vs 0.6) or only by the day differ
    # (U3b–v25: the cut assignment sat inside a // comment in snapshot(), so every frames / folded still drew the live cut and the options looked the same)
    dsc = await page.evaluate("""(()=>{const c0=JSON.stringify(SC.eng.state().cut),S=SC.loaded['sc-E05.02.01'],o=%s,a=lnShowState(S,o[0].show),b=lnShowState(S,o[2].show),
      U=st=>{const r=SC.eng.snapshot(st,240,150);return r?r.url:null;},ua=U(a),ub=U(b),ua2=U(a),uc=U({...a,cut:{...a.cut,on:false}}),ud=U({...a,cut:{...a.cut,on:false},day:a.day+1}),ud0=U({...a,cut:{...a.cut,on:false}});
      return {ok:!!ua&&!!ub,cutDiffers:ua!==ub,same:ua===ua2,offDiffers:ua!==uc,dayDiffers:ud!==ud0,cutKept:JSON.stringify(SC.eng.state().cut),c0};})()""" % json.dumps(fx["checks"][next(i for i, q in enumerate(fx["checks"]) if q["type"] == "frames")]["options"]))
    ok("DSC: stills differing only by cut (frames cut.at 0.2 vs 0.6, cut on vs off) differ; the same state gives the same still", dsc["ok"] and dsc["cutDiffers"] and dsc["offDiffers"] and dsc["same"], dsc)
    ok("DSC: stills differing only by day differ", dsc["ok"] and dsc["dayDiffers"], dsc)
    ok("DSC: a still leaves the live cut as it was (the scene's own cut here)", dsc["cutKept"] == dsc["c0"] and json.loads(dsc["c0"]) == json.loads((ROOT / "content" / "E" / "scenes" / "sc-E05.02.01.json").read_text())["cut"], dsc)   # G-Eng r1: compare with the cut from before the stills
    # mouse hover names a structure outside drills, with no page error (G-Eng R1: a broken hover went unseen)
    await page.mouse.move(683, 330); await page.mouse.move(700, 345); await page.wait_for_timeout(200)
    hov = await page.evaluate("(()=>{const r=SC.canvas.getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+r.height/2};})()")
    await page.mouse.move(hov["x"], hov["y"]); await page.mouse.move(hov["x"] + 3, hov["y"] + 2); await page.wait_for_timeout(250)
    hshown = await page.evaluate("!!SC.hoverEl && !SC.hoverEl.classList.contains('hidden')")
    ok("mouse hover names a structure (desktop), no page error", hshown and not errs, {"shown": hshown, "errs": errs})
    # U3b (G-Eng r3): a drag ends on release — no pointer left held, a plain move after it doesn't turn the model, labels placed again (a swallowed pointerup listener went unseen twice)
    await page.mouse.move(hov["x"], hov["y"]); await page.mouse.down()
    for i in range(8): await page.mouse.move(hov["x"] + 6 * i, hov["y"])
    await page.mouse.up(); await page.wait_for_timeout(150)
    az0 = await page.evaluate("SC.eng.state().az")
    await page.mouse.move(hov["x"] - 40, hov["y"] + 10); await page.mouse.move(hov["x"] - 80, hov["y"] + 20); await page.wait_for_timeout(150)
    rel = await page.evaluate("({held:SC.ptr.size,az:SC.eng.state().az})")
    ok("drag ends on release (no pointer held, a plain move doesn't turn the model)", rel["held"] == 0 and abs(rel["az"] - az0) < 0.01 and not errs, {**rel, "az0": az0, "errs": errs})
    ok("WebGL context loss: redraws after restore", lost and mid and not st["lost"] and not st["msg"] and n1 > 0.8 * n0 and not errs, {"n0": n0, "n1": n1, **st, "errs": errs})
    await ctx.close()


async def player_flows(browser, base, report):
    """S1E03L: the end of a video, on the fake clock: the card comes into view (also from full screen), hides on a seek and on Watch again, keeps the transcript line
    you are on, never comes back on a reopened video, does not wait for a hanging index; every Watch it link opens the idea that teaches its card (real play files)."""
    ok = lambda name, good, detail=None: (report["flows"].append({"flow": "player: " + name, "ok": bool(good), "seen": "" if good else detail}))   # a failed one becomes an issue at the end of run()
    pos = "(()=>{const x=document.querySelector('#plEnd'),r=x.getBoundingClientRect(),a=document.activeElement.getBoundingClientRect();return {on:!x.classList.contains('hidden'),top:r.top,bottom:r.bottom,h:innerHeight,fs:!!document.fullscreenElement,at:document.activeElement.id,ay:a.top,ab:a.bottom};})()"
    seen = lambda s: s["on"] and s["top"] >= 0 and s["bottom"] <= s["h"] and not s["fs"]
    async def finish(page):
        await page.evaluate("plSeek(PL.play.duration-0.05);PL.media.play()")
        await page.wait_for_function("PL.media.ended", timeout=15000); await page.wait_for_timeout(1300)
        return await page.evaluate(pos)
    # LAT (D-163 g): a question or the intro chips never cover the video or take it away; sideways the question sits beside it; full screen has no header gap
    for vw, vh in [(390, 844), (820, 1180), (844, 390), (1024, 553)]:
        ctx = await browser.new_context(viewport={"width": vw, "height": vh}, has_touch=True, is_mobile=True)
        page = await ctx.new_page(); at = f" at {vw}x{vh}"; r = "ep=S1E01&cut=lesson&at=check"
        box = "(()=>{const q=s=>{const r=document.querySelector(s).getBoundingClientRect();return {l:r.left,t:r.top,r:r.right,b:r.bottom,h:r.height};};return {v:q('#plView'),p:q('#plPanel'),fs:!!document.fullscreenElement};})()"
        await page.goto(f"{base}?test=1&debug=0&fixture=player#{r}"); await page.wait_for_function(f"window.PL_READY==={json.dumps(r)}", timeout=30000); await page.wait_for_timeout(300)
        q = await page.evaluate(box); clear = lambda q: q["v"]["h"] > 100 and (q["p"]["t"] >= q["v"]["b"] - 1 or q["p"]["l"] >= q["v"]["r"] - 1)
        ok("a question leaves the whole video in view" + at, clear(q) and (vw < vh or q["p"]["l"] >= q["v"]["r"] - 1), q)
        await page.evaluate("document.querySelector('#plPanel button').focus()"); low = []   # G-A11y: down into the transcript and back up, no control hides under the header or the video
        for k in ["Tab"] * 14 + ["Shift+Tab"] * 18:
            await page.keyboard.press(k); await page.wait_for_timeout(30)
            f = await page.evaluate("(()=>{const e=document.activeElement;return e.closest('.pl')&&e.matches('button,a,input')&&!e.matches('.edit')?[e.textContent.trim().slice(0,20)||e.id,+lookSeen(e).toFixed(2)]:null})()")
            if f and f[1] < .9: low.append([k] + f)
        ok("keyboard focus is never under the header or the video" + at, not low, low)
        await page.click("#plCtl [data-pl=fs]"); await page.wait_for_timeout(500); q = await page.evaluate(box)
        if vh > vw:   # sideways the full-screen panel lies over the video on purpose
            ok("full screen: the question starts under the video" + at, q["fs"] and clear(q) and q["v"]["t"] < 40, q)
        await page.evaluate("document.fullscreenElement&&document.exitFullscreen()"); await page.wait_for_timeout(200)
        r = "ep=S1E01&cut=lesson&t=2"; await page.evaluate("r=>{location.hash='#'+r}", r); await page.wait_for_function(f"window.PL_READY==={json.dumps(r)}", timeout=30000)
        await page.evaluate("plSeek(PL.play.primer.start+1);plUi(true)"); await page.wait_for_timeout(200)
        q = await page.evaluate("({h:document.querySelector('#plView').getBoundingClientRect().height,on:!document.querySelector('#plPrimer').classList.contains('hidden')})")
        ok("the video keeps its height while the intro chips show" + at, q["on"] and q["h"] > 100, q)
        await ctx.close()
    for vw, vh in [(390, 844), (844, 390), (1000, 700)]:
        ctx = await browser.new_context(viewport={"width": vw, "height": vh}, has_touch=vw < 900, is_mobile=vw < 900)
        page = await ctx.new_page(); errs = []; page.on("pageerror", lambda e: errs.append(str(e))); at = f" at {vw}x{vh}"
        url = f"{base}?test=1&debug=0&fixture=player#ep=S1E03&cut=general"
        await page.goto(url); await page.wait_for_function("window.PL_READY==='ep=S1E03&cut=general'", timeout=30000)
        await page.evaluate("document.querySelector('#plPlay').focus()"); s = await finish(page)
        ok("the end card comes into view, focus stays on Play and on screen" + at, seen(s) and s["at"] == "plPlay" and s["ay"] >= 0 and s["ab"] <= s["h"], s)
        await page.evaluate("plSeek(5)"); s = await page.evaluate(pos); ok("a seek back hides it" + at, not s["on"], s)
        await page.evaluate("scrollTo(0,0)"); await page.click("[data-pl=fs]"); await page.wait_for_timeout(500); fs = (await page.evaluate(pos))["fs"]; s = await finish(page)
        ok("full screen ends, then the card is in view" + at, fs and seen(s), {**s, "was_fs": fs})
        await page.click("[data-pl=again]"); await page.wait_for_timeout(900); s = {**await page.evaluate(pos), "playing": await page.evaluate("!PL.media.paused"), "live": await page.inner_text("#plLive"), "seen": await page.evaluate("(()=>{const r=document.querySelector('#plStage').getBoundingClientRect();return (Math.min(r.bottom,innerHeight)-Math.max(r.top,0))/r.height;})()")}
        ok("Watch again plays, hides the card and its message, shows the video, Play has focus and is on screen" + at, s["playing"] and not s["live"].strip() and s["seen"] >= 0.5 and not s["on"] and s["at"] == "plPlay" and s["ay"] >= 0 and s["ab"] <= s["h"], s)
        await page.evaluate("PL.media.pause();plSeek(PL.play.duration-0.05);scrollTo(0,0);window._b=[...document.querySelectorAll('#plTr button')].pop();_b.focus({preventScroll:true});_b.scrollIntoView({block:'center'})"); await page.wait_for_timeout(700)   # the transcript has followed the voice already
        await page.evaluate("document.documentElement.style.overflowAnchor='none'")   # browsers without scroll anchoring
        y0 = (await page.evaluate(pos))["ay"]; s = await finish(page)
        await page.evaluate("plEnd(false)"); await page.wait_for_timeout(200); y2 = (await page.evaluate(pos))["ay"]
        ok("reading the transcript: the focused line does not move when the card opens or closes" + at, s["on"] and abs(s["ay"] - y0) < 3 and abs(y2 - y0) < 3, {**s, "y0": y0, "closed": y2})
        ok("no page error" + at, not errs, errs); await ctx.close()
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}); page = await ctx.new_page()
    await page.goto(f"{base}?test=1&debug=0&fixture=player#ep=S1E03&cut=general"); await page.wait_for_function("window.PL_READY==='ep=S1E03&cut=general'", timeout=30000)
    await page.evaluate("PL.watch=null;PL.watchP=new Promise(()=>{});0"); await finish(page); await page.wait_for_timeout(900); s = await page.evaluate(pos)
    ok("a hanging index: the card shows without Up next", s["on"] and await page.evaluate("PL.play.title") in await page.inner_text("#plEndT"), s)
    await page.evaluate("plEnd(false);plEnd(true);window.PL_READY='';location.hash='#ep=S1E03&cut=general&t=0'"); await page.wait_for_function("window.PL_READY==='ep=S1E03&cut=general&t=0'", timeout=15000); await page.wait_for_timeout(1900)
    s = await page.evaluate(pos); ok("a reopened video never shows the old end card", not s["on"], s)
    await page.goto("about:blank"); await page.goto(f"{base}?test=1&debug=0#today"); await page.wait_for_function("window.PL_WATCH===true", timeout=30000)
    got = await page.evaluate("""plCardMap().then(m=>{const k=state.settings.level,o={};for(const L of ['mbbs','general']){state.settings.level=L;for(const id of Object.keys(m).sort()){const w=plWatchFor(id);o[L+' '+id]=w.idea+(w.t?' at '+w.t:'');}}state.settings.level=k;return o;})""")
    want = {"mbbs E05.01.01": "S1E01.L.i01", "mbbs E05.01.02": "S1E01.L.i02", "mbbs E05.01.03": "S1E01.L.i03", "mbbs E05.01.04": "S1E01.L.i04", "mbbs E05.02.01": "S1E03.G.i02", "mbbs E05.04.01": "S1E05.G.i02", "mbbs E05.04.02": "S1E05.G.i02", "mbbs E00.01.01": "S1E01.L.i02", "mbbs E06.00.01": "S1E08.G.i03", "mbbs E00.01.04": "S1E08.G.i01 at 10.4",
            "mbbs E06.02.01": "S1E11.G.i01 at 9.3", "mbbs E06.02.02": "S1E11.G.i03", "mbbs E06.02.04": "S1E11.G.i03", "mbbs E06.02.06": "S1E11.G.i02", "mbbs E06.03.01": "S1E13.G.i01", "mbbs E06.03.02": "S1E13.G.i03",   # S1E11L, S1E13L
            "general E05.01.01": "S1E01.G.i01 at 9.5", "general E05.01.02": "S1E01.G.i01", "general E05.01.03": "S1E01.G.i02", "general E05.01.04": "S1E01.G.i03", "general E05.02.01": "S1E03.G.i02", "general E05.04.01": "S1E05.G.i02", "general E05.04.02": "S1E05.G.i02", "general E00.01.01": "S1E01.G.i01", "general E06.00.01": "S1E08.G.i03", "general E00.01.04": "S1E08.G.i01 at 10.4",
            "general E06.02.01": "S1E11.G.i01 at 9.3", "general E06.02.02": "S1E11.G.i03", "general E06.02.04": "S1E11.G.i03", "general E06.02.06": "S1E11.G.i02", "general E06.03.01": "S1E13.G.i01", "general E06.03.02": "S1E13.G.i03"}   # EDIT: when an episode or CONFIG.player.teaches changes
    ok("Watch it opens the idea that teaches the card, per Level", all(got.get(k) == v for k, v in want.items()), got)
    says = await page.evaluate("Object.fromEntries(['E05.04.02','E05.04.01','E00.01.01'].map(id=>[id,plWatchHtml(id)]))")
    ok("Watch it says when the idea covers only a part of the card", "teaches this card" in says["E05.04.02"] and all("covers part of this card" in says[k] for k in ("E05.04.01", "E00.01.01")), says)
    for ep, n in (("S1E05", 3), ("S1E01", 0)):   # S1E05L: About this video is drawn from the play file, and only then
        await page.goto("about:blank"); await page.goto(f"{base}?test=1&debug=0&fixture=player#ep={ep}&cut=general"); await page.wait_for_function(f"window.PL_READY==='ep={ep}&cut=general'", timeout=30000)
        s = await page.evaluate("document.querySelectorAll('#pl .pl-about p').length"); ok(f"About this video: {n} paragraphs on {ep}", s == n, s)
    await ctx.close()


async def review_flows(browser, base, report):
    """H2 Reviewer mode (design plan §4.10, D-061): the form link carries every answer; Send is blocked until the answers are enough;
    rotate on a card review keeps the draft and the scroll; the rate-limit case shows the saved list + message; real mode: the first visit
    opens the tour, finishing it lands on Review and survives a reload, the Review tab appears, and a draft survives a reload."""
    report.setdefault("flows", [])
    def ok(name, cond, info=""):
        report["flows"].append({"flow": "H2 " + name, "ok": bool(cond), "seen": str(info)[:300]})
    from urllib.parse import urlparse, parse_qs
    # 1. demo: fill the form on a card, Send → the GitHub link (testing mode keeps the app on the page)
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    page = await ctx.new_page()
    await page.goto(f"{base}?test=1&debug=0&fixture=review#rcard=E05.01.03")
    await page.wait_for_function("window.RV_READY==='rcard=E05.01.03'", timeout=20000)
    await page.click("#rvSend", force=True); await page.wait_for_timeout(100)   # aria-disabled: a tap still reaches it and explains what is missing
    blocked = await page.evaluate("({url:window.RV_LAST_URL||null, help:document.querySelector('#rvSendHelp').textContent})")
    ok("send blocked with no verdict", blocked["url"] is None and "first" in blocked["help"], blocked)
    await page.click("label.rv-tick:has(input[value=facts])")
    await page.click("button.rv-vb[value=fix]")
    await page.click("#rvSend", force=True); await page.wait_for_timeout(100)   # aria-disabled: a tap still reaches it and explains what is missing
    b2 = await page.evaluate("({url:window.RV_LAST_URL||null, help:document.querySelector('#rvSendHelp').textContent})")
    ok("send blocked: a fix needs a note", b2["url"] is None and "note" in b2["help"], b2)
    await page.select_option("#rvWhere", "body")
    await page.fill("#rvNote", "Day 15 should be day 16 (E05.01).")
    await page.click(".rv-form .seg button[value=mid]")
    await page.click("#rvSend"); await page.wait_for_timeout(150)
    url = await page.evaluate("window.RV_LAST_URL||''")
    q = {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}
    want = q.get("template") == "card-review.yml" and "labels" not in q and bool(re.search(r" · text [0-9a-f]{8}$", q.get("title", ""))) and q.get("title", "").startswith("[review] E05.01.03 v1 ✎") \
        and q.get("card", "").startswith("E05.01.03 v1") and q.get("verdict", "").startswith("✎") and q.get("where") == "The card text" \
        and q.get("sure") == "Fairly sure" and "- [x] The facts are right" in q.get("checklist", "") and q.get("note") == "Day 15 should be day 16 (E05.01)."
    ok("form link carries every answer", want, q)
    await page.click("[data-rv=copy][data-k=card]"); await page.wait_for_timeout(250)   # PRI: the fallback for GitHub's app
    cp = await page.evaluate("(()=>{const d=document.querySelector('#editdlg');if(d&&d.open)d.close();return window.RV_LAST_COPY||'';})()")
    ok("Copy my review holds every answer", all(x in cp for x in ("### Card", "E05.01.03 v1", "✎ Needs a fix", "The card text", "Fairly sure", "- [x] The facts are right", "Day 15 should be day 16")), cp)
    await page.evaluate("location.hash='#rcard=E06.02.01'"); await page.wait_for_function("window.RV_READY==='rcard=E06.02.01' && !document.querySelector('#rvChg').hidden", timeout=20000)
    ch = await page.evaluate("({li:document.querySelectorAll('#rvChg li').length, ok:document.querySelector('#rvAlready').hidden})")
    ok("a card changed since her review says what is new", ch["li"] >= 1 and ch["ok"], ch)
    await page.evaluate("location.hash='#rcard=E05.01.03'"); await page.wait_for_function("window.RV_READY==='rcard=E05.01.03'", timeout=20000)
    # 2. rotate keeps the draft and the place
    await page.evaluate("scrollTo(0,700)")
    for vw, vh in [(844, 390), (390, 844)]:
        await page.set_viewport_size({"width": vw, "height": vh}); await page.wait_for_timeout(250)
        st = await page.evaluate("({h:location.hash, cls:DEV.cls, y:scrollY, note:(document.querySelector('#rvNote')||{}).value, v:(document.querySelector('button.rv-vb[aria-pressed=true]')||{}).value})")
        good = st["h"] == "#rcard=E05.01.03" and st["note"].startswith("Day 15") and st["v"] == "fix" and st["y"] > 0
        report["rotate"].append({"size": f"{vw}x{vh} rcard", "ok": good, "h": st["h"], "cls": st["cls"]})
        if not good:
            report["issues"].append({"kind": "rotate", "what": "rcard " + json.dumps(st), "at": f"{vw}x{vh}"})
    # 3. demo states → words; rate-limit message over the saved list
    await page.goto(f"{base}?test=1&debug=0&fixture=review#review=mine")
    await page.wait_for_function("window.RV_READY==='review=mine' && RV.issues && !RV.busy", timeout=20000)
    await page.evaluate("render()")
    words = await page.evaluate("[...document.querySelectorAll('#rv-mine .rv-st')].map(e=>e.textContent.trim())")
    ok("demo: 11 of hers, 4 without a label (not another person's, not a PR), every state shown", len(words) == 11 and any("Fixed in app update 12" in w for w in words) and any("Being fixed" in w for w in words)
       and any("No change" in w for w in words) and any("Done" in w for w in words) and any("Sent" in w for w in words), words)
    await page.goto(f"{base}?test=1&debug=0&fixture=review&rvlimit=1#review=mine")
    await page.wait_for_function("window.RV_READY==='review=mine' && RV.issues && !RV.busy", timeout=20000)
    await page.evaluate("render()")
    lim = await page.evaluate("({warn:(document.querySelector('#rv-mine .rv-warn')||{}).textContent||'', n:document.querySelectorAll('#rv-mine .rv-mine').length})")
    ok("rate limit: saved list + when to retry", "wait" in lim["warn"] and "Last checked" in lim["warn"] and lim["n"] == 11, lim)
    await ctx.close()
    # 4. real mode (no ?test, no GitHub: the API is answered by a stub): first visit → tour → Review; tab appears; tour + draft survive a reload
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    fx = json.loads((ROOT / "tools" / "layout-check" / "fixtures" / "review-issues.json").read_text())["items"]
    hits = []
    async def stub(route):
        hits.append(route.request.url)
        await route.fulfill(status=200, content_type="application/json", body=json.dumps(fx), headers={"etag": "W/\"h2\"", "x-ratelimit-remaining": "59", "access-control-allow-origin": "*", "access-control-expose-headers": "etag, x-ratelimit-remaining"})
    await ctx.route("https://api.github.com/**", stub)
    page = await ctx.new_page()
    await page.goto(f"{base}#review")
    await page.wait_for_function("window.BOOTED && STORE.mode==='idb' && window.RV_READY==='review' && RV.src==='live'", timeout=20000)
    nav = await page.evaluate("[...document.querySelectorAll('#nav [data-nav]')].map(b=>b.dataset.nav)")
    newl = await page.evaluate("({h:location.hash, line:!!document.querySelector('.gd-new [data-gd=start]')})")
    ok("first visit with her reviews (H2b): stays on Review + the one-time guide line, Review tab after Cards, GitHub asked once with her name",
       newl["h"] == "#review" and newl["line"] and nav[:3] == ["today", "cards", "review"] and len(hits) == 1 and "creator=komalverma00500-byte" in hits[0], [newl, nav, hits])
    await page.click(".gd-new [data-gd=hide]"); await page.wait_for_timeout(150)
    ok("the guide line hides for good (H2b)", await page.evaluate("!document.querySelector('.gd-new') && state.review.guide.dismissed>0"))
    await page.evaluate("location.hash='#rcard=E05.01.03'")
    await page.wait_for_function("window.RV_READY==='rcard=E05.01.03'", timeout=20000)
    await page.click("button.rv-vb[value=ask]"); await page.fill("#rvNote", "Is this day 15 or 16?")
    await page.wait_for_timeout(900)   # saves after CONFIG.saveDelayMs
    await page.reload()
    await page.wait_for_function("window.BOOTED && STORE.mode==='idb' && window.RV_READY==='rcard=E05.01.03'", timeout=20000)
    st = await page.evaluate("({hide:state.review.guide.dismissed>0, on:state.review.on, note:(document.querySelector('#rvNote')||{}).value, v:(document.querySelector('button.rv-vb[aria-pressed=true]')||{}).value, cache:!!(state.review.cache&&state.review.cache.items.length)})")
    ok("reload keeps the hidden guide line, Review tab, draft and the saved list", st["hide"] and st["on"] and st["note"] == "Is this day 15 or 16?" and st["v"] == "ask" and st["cache"], st)
    await page.evaluate("location.hash='#review'"); await page.wait_for_timeout(400)
    ok("cached list within 5 min: no second GitHub call", len(hits) == 1, hits)
    await ctx.close()
    # 5. errors never loop or crash (G-Eng round 1): a 500, a rate limit and offline → at most one call, no page error, the right words
    for case in ("500", "403", "offline"):
        ctx = await browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
        await ctx.add_init_script("indexedDB.deleteDatabase('biostudio')")
        calls, errs = [], []
        def mk(case):
          async def bad(route, *_):   # Playwright may pass the request as a 2nd argument
              calls.append(route.request.url)
              if case == "500":
                  await route.fulfill(status=500, body="oops", headers={"access-control-allow-origin": "*"})
              else:
                  await route.fulfill(status=403, body="{}", content_type="application/json", headers={"access-control-allow-origin": "*", "access-control-expose-headers": "x-ratelimit-remaining, x-ratelimit-reset",
                      "x-ratelimit-remaining": "0", "x-ratelimit-reset": str(int(time.time()) + 1200)})
          return bad
        await ctx.route("https://api.github.com/**", mk(case))
        page = await ctx.new_page()
        page.on("pageerror", lambda e: errs.append(str(e)))
        await page.goto(f"{base}#rtour")
        await page.wait_for_function("window.BOOTED && STORE.mode==='idb'", timeout=20000)
        await page.evaluate("state.review.tour=Date.now()")
        if case == "offline":
            await ctx.set_offline(True)
        await page.evaluate("location.hash='#review=mine'")
        await page.wait_for_timeout(2500)
        txt = await page.evaluate("(document.querySelector('#rv-mine')||{}).textContent||''")
        words = {"500": "Could not reach GitHub", "403": "GitHub asks us to wait", "offline": "offline"}[case]
        ok(f"error {case}: ≤ 1 call, no page error, says so", len(calls) <= 1 and not errs and words in txt, [len(calls), errs[:2], txt[:160]])
        await ctx.close()


GUIDE_N = 9   # EDIT (H2b): chapters in STR.rv.guide
# the guide rule (H2b, D-126): on #guide=n Back / Next are in thumb reach on phone portrait (lower half, in view, not covered); after "Show me" the strip
# never covers the ringed target, which starts in view; the page passes the audit; the ? sheet passes the audit, Close is reachable by Tab, Esc closes it
# and focus goes back to ? (no trap)
GUIDE_JS = """(()=>{const H=innerHeight,W=innerWidth,st=document.querySelector('#gdStrip'),tg=document.querySelector('[data-gd-target]');
  const R=e=>{const r=e.getBoundingClientRect();return {t:r.top,b:r.bottom,l:r.left,r:r.right};};
  if(!st||!tg)return {ok:false,why:'strip '+!!st+' target '+!!tg};const a=R(st),b=R(tg);
  const over=Math.min(a.b,b.b)-Math.max(a.t,b.t)>0.5&&Math.min(a.r,b.r)-Math.max(a.l,b.l)>0.5;
  const y=Math.min(b.t+Math.min(16,(b.b-b.t)/2),H-1),x=Math.min(Math.max((Math.max(b.l,0)+Math.min(b.r,W))/2,0),W-1),hit=document.elementFromPoint(x,y);
  const inView=b.t>=0&&b.t<H-20,top=!!hit&&(tg.contains(hit)||hit.contains(tg)),sv=a.t>=0&&a.b<=H&&a.b>a.t;   // the strip itself is on screen too (G-Art: phone landscape lost it)
  return {ok:!over&&inView&&top&&sv,over,inView,top,sv,hit:hit?hit.tagName+'.'+hit.className:'',id:tg.dataset.gdTarget,b:[Math.round(b.t),Math.round(b.b)],a:[Math.round(a.t),Math.round(a.b)]};})()"""
THUMB_JS = """(()=>{const H=innerHeight;return [...document.querySelectorAll('.gd-nav [data-gd]')].map(e=>{const r=e.getBoundingClientRect(),cx=(r.left+r.right)/2,cy=(r.top+r.bottom)/2,h=document.elementFromPoint(cx,Math.min(cy,H-1));
  return {g:e.dataset.gd,ok:r.top>=0&&r.bottom<=H&&cy>=H*0.5&&!!h&&(e===h||e.contains(h)),cy:Math.round(cy),H};});})()"""


async def guide_flows(browser, base, report, preview, out):
    """H2b guided first session (design plan §4.10b, D-126). (1) the guide rule on the 13 sizes, portrait + landscape, 100 + 125 % text (light);
    (2) real mode, no reviews: first visit → #guide=1; Next keeps the place over a reload and a rotate; a 'do this' screen keeps its strip over a reload;
    (3) the practice card never sends or counts; (4) the username check: 200 / 404 / 403 rate limit; (5) Say hello's link (built by rvFormUrl)."""
    from urllib.parse import urlparse, parse_qs
    report.setdefault("flows", [])
    def ok(name, cond, info=""):
        report["flows"].append({"flow": "H2b " + name, "ok": bool(cond), "seen": str(info)[:300]})
    # 1. the guide rule
    sizes = PREVIEW if preview else [(k, w, h) for k, L in MATRIX.items() for (w, h) in L] + [(k, h, w) for k, L in MATRIX.items() if k != "desktop" for (w, h) in L]
    bad_rule = []
    for kind, w, h in sizes:
        for text in ([100] if preview else [100, 125]):
            touch = kind != "desktop"
            ctx = await browser.new_context(viewport={"width": w, "height": h}, has_touch=touch, is_mobile=touch, device_scale_factor=1, screen={"width": w, "height": h})
            if text != 100:
                await ctx.add_init_script("document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='html{font-size:%d%%!important}';document.head.appendChild(s);});" % text)
            page = await ctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            await page.goto(f"{base}?test=1&debug=0&fixture=guide&ch=1#guide=1")
            await page.wait_for_function("window.BOOTED && window.RV_READY==='guide=1'", timeout=20000)
            label = f"{w}x{h} {text}%"
            cls = await page.evaluate("DEV.cls")
            for ch in range(1, GUIDE_N + 1):
                await page.evaluate(f"location.hash='#guide={ch}'")
                await page.wait_for_function(f"window.RV_READY==='guide={ch}'", timeout=20000)
                await page.wait_for_timeout(60)
                if cls == "dev-p":
                    th = await page.evaluate(THUMB_JS)
                    if not th or not all(x["ok"] for x in th):
                        bad_rule.append({"kind": "guide-thumb", "what": f"chapter {ch} Back/Next out of thumb reach {th}", "at": label})
                bad_rule += [dict(i, at=f"{label} guide={ch}") for i in await page.evaluate("layoutAudit()")]
                if ch == 1:   # the ? sheet: audit, Close reachable by Tab, Esc closes, focus back on ?
                    await page.click("#rvHelpBtn"); await page.wait_for_timeout(250)
                    bad_rule += [dict(i, at=f"{label} help sheet") for i in await page.evaluate("layoutAudit(document.getElementById('rvhelp'))")]
                    reach = False
                    for _ in range(40):
                        await page.keyboard.press("Tab")
                        if await page.evaluate("(document.activeElement||{}).dataset&&document.activeElement.dataset.rv==='helpx'"):
                            reach = True; break
                    await page.keyboard.press("Escape"); await page.wait_for_timeout(150)
                    hs = await page.evaluate("({open:document.getElementById('rvhelp').open, f:(document.activeElement||{}).id})")
                    if not (reach and not hs["open"] and hs["f"] == "rvHelpBtn"):
                        bad_rule.append({"kind": "guide-sheet", "what": f"help sheet traps or loses focus: Close by Tab {reach}, after Esc {hs}", "at": label})
                if text == 100 and (kind, w, h) in PREVIEW and ch in (1, 6):
                    p = out / "shots" / f"guide_{w}x{h}_ch{ch}.png"; await page.screenshot(path=str(p)); report.setdefault("_extra", []).append((cls, f"{w}×{h} guide ch {ch}", str(p)))
                await page.click("[data-gd=do] >> visible=true")
                await page.wait_for_function("!!document.querySelector('#gdStrip') && !!document.querySelector('[data-gd-target]') && window.RV_READY && window.RV_READY!=='(wait)'", timeout=20000)
                await page.wait_for_timeout(120)
                g = await page.evaluate(GUIDE_JS)
                if not g["ok"]:
                    bad_rule.append({"kind": "guide-cover", "what": f"chapter {ch}: {json.dumps(g)}", "at": label})
                bad_rule += [dict(i, at=f"{label} do-this {ch}") for i in await page.evaluate("layoutAudit()")]
                if text == 100 and (kind, w, h) in PREVIEW and ch in (3, 5, 9):
                    p = out / "shots" / f"guide_{w}x{h}_do{ch}.png"; await page.screenshot(path=str(p)); report.setdefault("_extra", []).append((cls, f"{w}×{h} guide do-this {ch}", str(p)))
            for e in errs:
                bad_rule.append({"kind": "js-error", "what": e, "at": label + " guide"})
            await ctx.close()
    report["issues"] += bad_rule
    ok(f"guide rule on {len(sizes)} sizes × {'1' if preview else '2'} text sizes × {GUIDE_N} chapters: thumb reach, strip never over the target, sheet no trap, audit clean", not bad_rule, bad_rule[:3])
    # 2. real mode, no reviews yet (GitHub stubbed: an empty list; users API: her login)
    def stubber(calls, users=None):
        async def stub(route, *_):
            u = route.request.url; calls.append(u)
            hd = {"access-control-allow-origin": "*", "access-control-expose-headers": "etag, x-ratelimit-remaining, x-ratelimit-reset", "x-ratelimit-remaining": "55"}
            if "/users/" in u:
                login = u.rsplit("/", 1)[-1]
                st, body, extra = (users or {}).get(login, (404, {"message": "Not Found"}, {}))
                await route.fulfill(status=st, content_type="application/json", body=json.dumps(body), headers={**hd, **extra})
            else:
                await route.fulfill(status=200, content_type="application/json", body="[]", headers={**hd, "etag": "W/\"h2b\""})
        return stub
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    calls = []
    await ctx.route("https://api.github.com/**", stubber(calls, {"komalverma00500-byte": (200, {"login": "komalverma00500-byte"}, {}),
        "limited-name": (403, {"message": "API rate limit exceeded"}, {"x-ratelimit-remaining": "0", "x-ratelimit-reset": str(int(time.time()) + 1200)})}))
    page = await ctx.new_page()
    await page.goto(f"{base}#review")
    await page.wait_for_function("window.BOOTED && STORE.mode==='idb' && window.RV_READY==='guide=1'", timeout=20000)
    ok("first visit with no reviews → #guide=1", await page.evaluate("location.hash") == "#guide=1", await page.evaluate("location.hash"))
    for _ in range(2):
        await page.click(".gd-nav [data-gd=next]"); await page.wait_for_timeout(150)
    await page.wait_for_timeout(900)   # saves after CONFIG.saveDelayMs
    await page.reload(); await page.wait_for_function("window.BOOTED && STORE.mode==='idb' && window.RV_READY==='guide=3'", timeout=20000)
    st = await page.evaluate("({h:location.hash, ch:state.review.guide.ch, done:state.review.guide.done.join()})")
    ok("guide place survives a reload", st == {"h": "#guide=3", "ch": 3, "done": "1,2"}, st)
    for vw, vh in [(844, 390), (390, 844)]:
        await page.set_viewport_size({"width": vw, "height": vh}); await page.wait_for_timeout(250)
        r = await page.evaluate("({h:location.hash, cls:DEV.cls, h1:(document.querySelector('#gdH')||{}).textContent||''})")
        good = r["h"] == "#guide=3" and r["h1"].startswith("Reading a card")
        report["rotate"].append({"size": f"{vw}x{vh} guide", "ok": good, "h": r["h"], "cls": r["cls"]})
        if not good:
            report["issues"].append({"kind": "rotate", "what": "guide " + json.dumps(r), "at": f"{vw}x{vh}"})
    await page.evaluate("location.hash='#guide=7'"); await page.wait_for_function("window.RV_READY==='guide=7'", timeout=20000)
    await page.click("[data-gd=do] >> visible=true"); await page.wait_for_function("window.RV_READY==='review=mine' && !!document.querySelector('#gdStrip')", timeout=20000)
    await page.wait_for_timeout(900); await page.reload()
    await page.wait_for_function("window.BOOTED && STORE.mode==='idb' && window.RV_READY==='review=mine'", timeout=20000)
    st = await page.evaluate("({doing:state.review.guide.doing, strip:!!document.querySelector('#gdStrip'), ring:(document.querySelector('[data-gd-target]')||{dataset:{}}).dataset.gdTarget})")
    ok("a 'do this' screen keeps its strip + ring over a reload", st == {"doing": 7, "strip": True, "ring": "mine"}, st)
    # 3. practice: never sends, never counts
    await page.wait_for_function("RV.idx && !!document.querySelector('[data-rvtab=todo] .rv-n')", timeout=20000)   # MBL 9: the count is drawn once the index is in
    todo0 = await page.evaluate("(document.querySelector('[data-rvtab=todo] .rv-n')||{}).textContent||''")
    await page.evaluate("location.hash='#rpractice'"); await page.wait_for_function("window.RV_READY==='rpractice'", timeout=20000)
    await page.click("button.rv-vb[value=fix]"); await page.fill("#rvNote", "Fact 2: notochord, not neural tube."); await page.wait_for_timeout(900)
    pr = await page.evaluate("({links:[...document.querySelectorAll('#rvForm a[href]')].map(a=>a.href), url:window.RV_LAST_URL||null, draft:'GUIDE-P1' in state.review.drafts, saved:state.review.guide.p.note})")
    await page.evaluate("location.hash='#review'"); await page.wait_for_function("window.RV_READY==='review'", timeout=20000)
    todo1 = await page.evaluate("(document.querySelector('[data-rvtab=todo] .rv-n')||{}).textContent||''")
    ok("practice card: no GitHub link, nothing sent, answers kept apart, counts unchanged", not pr["links"] and pr["url"] is None and not pr["draft"] and pr["saved"].startswith("Fact 2") and todo0 == todo1, [pr, todo0, todo1])
    # 4. username check: 200 found (saved, nothing else), 404 not found, 403 rate limit
    async def check(name):
        await page.fill("#gdUser", name); await page.click("[data-gd=user]")
        await page.wait_for_function("RV.uc && RV.uc.st!=='checking'", timeout=10000); await page.wait_for_timeout(50)
        return await page.evaluate("({st:RV.uc.st, http:RV.uc.http, msg:document.querySelector('#gdUserMsg').textContent, login:state.review.login})")
    await page.evaluate("location.hash='#guide=6'"); await page.wait_for_function("window.RV_READY==='guide=6'", timeout=20000)
    u404 = await check("nobody-at-all-1"); u200 = await check("komalverma00500-byte"); n_users = len([c for c in calls if "/users/" in c])
    u403 = await check("limited-name"); u403b = await check("someone-else")
    ok("username: 404 → not found", u404["st"] == "none" and u404["http"] == 404 and "no account" in u404["msg"] and u404["login"] == "", u404)
    ok("username: 200 → found, only the login saved", u200["st"] == "found" and u200["login"] == "komalverma00500-byte" and "Found" in u200["msg"], u200)
    ok("username: 403 rate limit → wait message; the next check asks nothing until then", u403["st"] == "limited" and "wait" in u403["msg"] and u403b["st"] == "limited"
       and len([c for c in calls if "/users/" in c]) == n_users + 1, [u403, u403b, len(calls)])
    ok("no token or password anywhere in the guide's calls", not any("token" in c.lower() or "password" in c.lower() for c in calls), calls[:4])
    await ctx.close()
    # 5. Say hello (testing mode keeps the app on the page; the URL is read back)
    ctx = await browser.new_context(viewport={"width": 1440, "height": 900})
    page = await ctx.new_page()
    await page.goto(f"{base}?test=1&debug=0&fixture=guide&ch=9#guide=9")
    await page.wait_for_function("window.BOOTED && window.RV_READY==='guide=9'", timeout=20000)
    await page.fill("#gdHelloNote", "Easy on the phone.")
    await page.click("#gdHello"); await page.wait_for_timeout(150)
    url = await page.evaluate("window.RV_LAST_URL||''")
    q = {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}
    ok("Say hello: General feedback form, [hello] title, report + her note, same builder", q.get("template") == "other-feedback.yml" and "labels" not in q
       and q.get("title") == "[hello] guided session" and q.get("note", "").startswith("Chapters done: ") and q.get("note", "").endswith("Easy on the phone.")
       and "App version: v" in q.get("note", "") and await page.evaluate(f"rvFormUrl('',0,gdHelloData('Easy on the phone.'))==={json.dumps(url)}"), q)
    await ctx.close()


async def k5_flows(browser, base, report):
    """K5 (D-114): a pick replaces the address (no history step) and moves focus to the detail on one pane; rotating keeps the pick and
    puts the detail beside the view; Colour by repaints the tiles; River Later steps the week; search keeps its focus; the
    Constellation filter dims stars; Bloom + Metro rows drill by address."""
    report.setdefault("flows", [])
    def ok(name, cond, info=""):
        report["flows"].append({"flow": "K5 " + name, "ok": bool(cond), "seen": str(info)[:300]})
        if not cond:
            report["issues"].append({"kind": "flow", "what": "K5 " + name + " " + str(info)[:200], "at": "k5"})
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    page = await ctx.new_page()
    await page.goto(f"{base}?test=1&debug=0#map")
    await page.wait_for_function("window.BOOTED && MAPD && MAPD.M && document.querySelector('.mv-tile')", timeout=20000)
    n0 = await page.evaluate("history.length")
    await page.click(".mv-tile[data-mvgo='map&pick=E05']"); await page.wait_for_timeout(400)
    st = await page.evaluate("({h:location.hash, n:history.length, f:document.activeElement&&document.activeElement.hasAttribute('data-mvfocus'), strip:document.querySelectorAll('.mv-det .mv-sd').length, want:MAPD.C.filter(o=>o.ch==='E05').length})")
    ok("pick replaces the address + focuses the strip (phone)", st["h"] == "#map&pick=E05" and st["n"] == n0 and st["f"] and st["strip"] == st["want"], st)
    for vw, vh in [(844, 390), (390, 844)]:
        await page.set_viewport_size({"width": vw, "height": vh}); await page.wait_for_timeout(250)
        st = await page.evaluate("(()=>{const v=document.querySelector('.mv-view').getBoundingClientRect(),d=document.querySelector('.mv-det').getBoundingClientRect();return {h:location.hash,cls:DEV.cls,beside:d.left>=v.right-1}})()")
        good = st["h"] == "#map&pick=E05" and st["beside"] == (vw > vh)
        report["rotate"].append({"size": f"{vw}x{vh} map pick", "ok": good, "h": st["h"], "cls": st["cls"]})
        if not good:
            report["issues"].append({"kind": "rotate", "what": "K5 map pick " + json.dumps(st), "at": f"{vw}x{vh}"})
    await page.click("[data-mvcol=due]:visible"); await page.wait_for_timeout(150)
    st = await page.evaluate("({due:document.querySelector('[data-mvcol=due]').getAttribute('aria-pressed'), f:document.activeElement&&document.activeElement.dataset.mvcol, heat:document.querySelectorAll('.mv-tile.h0').length})")
    await page.click("[data-mvcol=layer]:visible"); await page.wait_for_timeout(150)
    bands = await page.evaluate("document.querySelectorAll('.mv-tile .mv-band').length")
    nch = await page.evaluate("MAPD.M.chapters.length")
    ok("Colour by: Due repaints + keeps focus, Layer draws a band per tile", st["due"] == "true" and st["f"] == "due" and st["heat"] > 0 and bands == nch, dict(st, bands=bands, chapters=nch))
    await page.evaluate("location.hash='#map&v=week&wk=3'"); await page.wait_for_timeout(300)
    await page.click("[data-mvsel=next]:visible"); await page.wait_for_timeout(300)
    st = await page.evaluate("({h:location.hash, cur:document.querySelector('.mv-wk[aria-current=true] .mv-wl b').textContent})")
    ok("River: Later steps the week", st["h"] == "#map&v=week&wk=4" and st["cur"] == "Week 4", st)
    await page.fill("#bmq", "notochord"); await page.wait_for_timeout(200)
    st = await page.evaluate("({rows:document.querySelectorAll('.mv-body .mv-row').length, f:document.activeElement&&document.activeElement.id})")
    ok("search on the home lists rows and keeps focus", st["rows"] >= 1 and st["f"] == "bmq", st)
    await page.evaluate("document.querySelector('[data-act=filtopen]').click()"); await page.select_option("#f-tier", "A"); await page.wait_for_timeout(150)
    fb = await page.evaluate("document.querySelector('.bm-v [data-act=filtopen]').textContent")
    await page.evaluate("document.querySelector('#bmFiltSh [data-act=clearf]').click(); document.querySelector('#bmFiltSh').close()"); await page.wait_for_timeout(150)
    st = await page.evaluate("({q:document.querySelector('#bmq').value, fb:document.querySelector('.bm-v [data-act=filtopen]').textContent, rows:document.querySelectorAll('.mv-body .mv-river').length})")
    ok("Filters count shows on the home; Clear empties the search box too", "(1)" in fb and st["q"] == "" and "(" not in st["fb"] and st["rows"] == 1, dict(st, before=fb))
    await page.evaluate("location.hash='#concept=E05.02.01'"); await page.wait_for_timeout(300)
    await page.click("[data-mvcf=none]:visible"); await page.wait_for_timeout(150)
    st = await page.evaluate("({stars:document.querySelectorAll('.mv-star').length, dim:document.querySelectorAll('.mv-star.dim').length, f:document.activeElement&&document.activeElement.dataset.mvcf})")
    want = await page.evaluate("(o=>o.prereq.filter(i=>MAPD.byId[i]).length+o.unlocks.filter(i=>MAPD.byId[i]).length)(MAPD.byId['E05.02.01'])")
    ok("Constellation: Not started keeps every star, focus stays", st["stars"] == want + 1 and st["f"] == "none", dict(st, want=want))
    await page.click("[data-mvcf=prog]:visible"); await page.wait_for_timeout(150)
    dim = await page.evaluate("document.querySelectorAll('.mv-star.dim').length")
    ok("Constellation: In progress dims the not-started stars (none started in testing mode)", dim == want, dim)
    await page.evaluate("MV.cf='all';location.hash='#explore'"); await page.wait_for_timeout(300)
    await page.click(".mv-det .mv-row[data-mvgo='explore&node=meso']"); await page.wait_for_timeout(300)
    st = await page.evaluate("({h:location.hash, rows:document.querySelectorAll('.mv-det .mv-row').length})")
    ok("Bloom: a list row drills (layer → systems)", st["h"] == "#explore&node=meso" and st["rows"] >= 5, st)
    await page.evaluate("location.hash='#explore=metro'"); await page.wait_for_timeout(300)
    await page.click(".mv-line[data-mvgo='explore=metro&line=cv']"); await page.wait_for_timeout(300)
    st = await page.evaluate("({h:location.hash, stops:document.querySelectorAll('.mv-route .mv-stop').length, want:MAPD.C.filter(o=>o.system==='cv').length, nx:document.querySelectorAll('.mv-stop.nx').length})")
    ok("Metro: a line opens its route with one next stop", st["h"] == "#explore=metro&line=cv" and st["stops"] == st["want"] and st["nx"] == 1, st)
    await ctx.close()
    # G-Eng r1: on the two-pane classes a pick must not jump the page to the top (tablet landscape + phone landscape)
    for vw, vh in [(1180, 820), (932, 430)]:
        ctx = await browser.new_context(viewport={"width": vw, "height": vh}, has_touch=True, is_mobile=True)
        page = await ctx.new_page()
        await page.goto(f"{base}?test=1&debug=0#map")
        await page.wait_for_function("window.BOOTED && MAPD && MAPD.M && document.querySelector('.mv-tile')", timeout=20000)
        await page.evaluate("document.querySelector(\".mv-tile[data-mvgo='map&pick=E16']\").scrollIntoView({block:'center'})"); y0 = await page.evaluate("scrollY")
        await page.click(".mv-tile[data-mvgo='map&pick=E16']"); await page.wait_for_timeout(400)
        st = await page.evaluate("({h:location.hash, y:scrollY, f:document.activeElement&&document.activeElement.dataset.mvgo})")
        ok(f"pick keeps the scroll + focus on the tile ({vw}x{vh})", st["h"] == "#map&pick=E16" and abs(st["y"] - y0) < 4 and st["f"] == "map&pick=E16", dict(st, y0=y0))
        await ctx.close()


async def dl2_flows(browser, base, report):
    """DL2 (D-140) desktop shell: Ctrl K and / reach the one search from any screen, results show in the canvas, Enter opens; F6 walks bar → nav → panes;
    arrows pick a tile and Enter opens the chapter; the canvas keeps its scroll when a concept opens; the sidebar collapse is kept after a reload;
    Learn: a click previews, a second opens; Contents drawer below 1440; 3D tabs by arrow; nothing of it shows on touch."""
    report.setdefault("flows", [])
    def ok(name, cond, info=""):   # failed flows become issues at the end of run()
        report["flows"].append({"flow": "DL2 " + name, "ok": bool(cond), "seen": str(info)[:300]})
    ctx = await browser.new_context(viewport={"width": 1440, "height": 900})
    page = await ctx.new_page()
    errs = []; page.on("pageerror", lambda e: errs.append(str(e)))
    await page.goto(f"{base}?test=1&debug=0#settings")
    await page.wait_for_function("window.BOOTED && MAPD && MAPD.M", timeout=20000)
    await page.keyboard.press("Control+k")
    f1 = await page.evaluate("document.activeElement.id")
    await page.keyboard.type("notochord"); await page.wait_for_timeout(500)
    st = await page.evaluate("({h:location.hash,f:document.activeElement.id,v:document.activeElement.value,rows:document.querySelectorAll('.mv-body .mv-row').length,n:[...document.querySelectorAll('input[type=search]')].filter(e=>e.getClientRects().length).length})")
    ok("Ctrl K → type anywhere → results on the map, focus and text stay, one search box", f1 == "cmdq" and st["h"] == "#map" and st["f"] == "cmdq" and st["v"] == "notochord" and st["rows"] >= 1 and st["n"] == 1, [f1, st])
    await page.keyboard.press("Enter"); await page.keyboard.press("Enter"); await page.wait_for_timeout(400)
    st = await page.evaluate("({h:location.hash,f:document.activeElement.id,cur:document.querySelectorAll('.dk-canvas [aria-current=true]').length})")
    ok("Enter, Enter opens the first result beside its chapter", st["h"].startswith("#concept=") and st["f"] == "cpT" and st["cur"] == 1, st)
    await page.evaluate("document.activeElement.blur()"); await page.keyboard.press("/")
    ok("/ reaches the same search", await page.evaluate("document.activeElement.id") == "cmdq")
    await page.evaluate("BM.q='';location.hash='#map'"); await page.wait_for_timeout(400)
    seen = []
    await page.evaluate("document.querySelector('#cmdq').focus()")
    for _ in range(5):
        await page.keyboard.press("F6")
        seen.append(await page.evaluate("(e=>e.closest('header')?'bar':e.closest('#nav')?'nav':(e.closest('[data-pane]')||{dataset:{}}).dataset.pane||'?')(document.activeElement)"))
    ok("F6 walks nav → tree → canvas → inspector → bar", seen == ["nav", "tree", "canvas", "inspector", "bar"], seen)
    await page.focus(".mv-tile[data-mvgo='map&pick=E00']"); await page.keyboard.press("ArrowRight"); await page.wait_for_timeout(300); await page.keyboard.press("ArrowRight"); await page.wait_for_timeout(300)
    st = await page.evaluate("({h:location.hash,f:document.activeElement.dataset.mvgo,insp:document.querySelector('.mv-det [data-dfill=chap]').dataset.ch})")
    await page.keyboard.press("Enter"); await page.wait_for_timeout(400)
    h2 = await page.evaluate("location.hash")
    ok("arrows pick a tile (focus stays, inspector follows), Enter opens the chapter", st["h"] == "#map&pick=E02" and st["f"] == "map&pick=E02" and st["insp"] == "E02" and h2 == "#map=E02", [st, h2])
    await page.keyboard.press("Escape"); await page.wait_for_timeout(400)
    ok("Esc goes back", await page.evaluate("location.hash") == "#map&pick=E02")
    await page.evaluate("location.hash='#map=E05'"); await page.wait_for_timeout(500)
    await page.evaluate("document.querySelector('.dk-canvas').scrollTop=500")
    await page.evaluate("[...document.querySelectorAll('.dk-canvas [data-ri]')].find(b=>{const r=b.getBoundingClientRect();return r.top>300&&r.bottom<800}).click()"); await page.wait_for_timeout(400)
    y = await page.evaluate("document.querySelector('.dk-canvas').scrollTop")
    ok("opening a concept keeps the canvas scroll", abs(y - 500) < 4, y)
    await page.click("#sbfold"); await page.wait_for_timeout(200)
    a1 = await page.evaluate("({w:document.querySelector('#nav').offsetWidth,l:document.querySelector('#sbfold').getAttribute('aria-label')})")
    await page.reload(); await page.wait_for_function("window.BOOTED"); await page.wait_for_timeout(300)
    a2 = await page.evaluate("document.querySelector('#nav').offsetWidth")
    await page.click("#sbfold"); await page.wait_for_timeout(200)
    a3 = await page.evaluate("document.querySelector('#nav').offsetWidth")
    ok("Collapse → rail, kept after a reload, Expand → sidebar", a1["w"] == 72 and a1["l"] == "Expand sidebar" and a2 == 72 and a3 == 220, [a1, a2, a3])
    await page.evaluate("location.hash='#cards'"); await page.wait_for_function("window.LN_READY==='cards' && document.querySelector('#dkPrev h2')", timeout=20000)
    await page.click(".ln-rowc[data-go='card=E05.02.01']"); await page.wait_for_timeout(500)
    st = await page.evaluate("({h:location.hash,p:document.querySelector('#dkPrev').textContent.includes('E05.02.01'),w:!!document.querySelector('.ln-grp [data-entry=learn]')})")
    await page.click(".ln-rowc[data-go='card=E05.02.01']"); await page.wait_for_timeout(500)
    h2 = await page.evaluate("location.hash")
    ok("Learn: a click previews, a second click opens; the Watch row is there", st["h"] == "#cards" and st["p"] and st["w"] and h2 == "#card=E05.02.01", [st, h2])
    await page.evaluate("location.hash='#cards'"); await page.wait_for_function("window.LN_READY==='cards' && document.querySelector('#dkPrev h2')", timeout=20000)   # G-Eng r1 + G-A11y r1
    await page.evaluate("document.querySelector('.ln-lp').scrollTop=700; document.querySelector('.ln-rowc[data-go=\"card=E06.02.01\"]').click()"); await page.wait_for_timeout(800)
    say = await page.evaluate("document.querySelector('#dkSay').textContent"); y0 = await page.evaluate("document.querySelector('.ln-lp').scrollTop")
    await page.evaluate("document.querySelector('#dkPrev [data-go^=\"card=\"]').click()"); await page.wait_for_function("window.LN_READY==='card=E06.02.01'", timeout=20000)
    await page.go_back(); await page.wait_for_timeout(600)
    y1 = await page.evaluate("document.querySelector('.ln-lp').scrollTop")
    ok("Back from a card returns to the same place in the list; the preview is announced", y0 > 300 and abs(y1 - y0) < 4 and "Preview" in say, [y0, y1, say])
    await page.evaluate("location.hash='#lessons'"); await page.wait_for_function("window.LS_READY==='lessons'", timeout=20000); await page.wait_for_timeout(300)
    await page.goto(f"{base}?test=1&debug=0#settings"); await page.reload(); await page.wait_for_function("window.BOOTED", timeout=20000)
    await page.focus("#nav [data-nav=cards]"); await page.keyboard.press("Enter"); await page.wait_for_function("window.LN_READY==='cards' && document.querySelector('#dkPrev h2')", timeout=20000); await page.wait_for_timeout(300)
    st = await page.evaluate("({t:document.activeElement.tagName,x:document.activeElement.textContent.slice(0,40)})")
    ok("a page that loads first still gets its title focused", st["t"] == "H1", st)
    await page.set_viewport_size({"width": 1100, "height": 768}); await page.evaluate("location.hash='#map=E05'"); await page.wait_for_timeout(500)
    await page.click("[data-dk=tree]"); await page.wait_for_timeout(200)
    st = await page.evaluate("({n:document.querySelectorAll('#dkDraw .dk-ch').length,want:MAPD.M.chapters.length,f:document.activeElement.dataset.go})")
    await page.keyboard.press("ArrowDown"); await page.keyboard.press("Enter"); await page.wait_for_timeout(400)
    st["h"] = await page.evaluate("location.hash"); st["open"] = await page.evaluate("document.querySelector('#dkDraw').open")
    ok("Contents drawer below 1440: all chapters, arrows + Enter open one and close it", st["n"] == st["want"] and st["f"] == "map=E05" and st["h"] == "#map=E06" and not st["open"], st)
    await page.evaluate("location.hash='#scene=sc-E00.01.04'"); await page.wait_for_function("document.querySelector('.vw-tabs')", timeout=20000); await page.wait_for_timeout(300)
    await page.focus(".vw-tabs [aria-selected=true]"); await page.keyboard.press("ArrowRight"); await page.wait_for_timeout(150)
    st = await page.evaluate("({t:document.activeElement.dataset.t,sel:document.activeElement.getAttribute('aria-selected'),vis:[...document.querySelectorAll('.vw-sec')].filter(e=>e.offsetHeight).map(e=>e.dataset.sec)})")
    ok("3D controls: arrow moves to the next tab and shows it alone", st == {"t": "cut", "sel": "true", "vis": ["cut"]}, st)
    ok("no page error on the desktop flows", not errs, errs)
    await ctx.close()
    for vw, vh in [(1440, 900), (1024, 768), (1920, 1080)]:   # DL2F: the search field keeps the tap size with room for wider CI fonts (CI: 34 px at 1440x900 125 %, Windows 39 px)
        for text in (100, 125):
            ctx = await browser.new_context(viewport={"width": vw, "height": vh})
            await ctx.add_init_script("document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='html{font-size:%d%%!important}';document.head.appendChild(s);});" % text)
            page = await ctx.new_page(); await page.goto(f"{base}?test=1&debug=0#today")
            await page.wait_for_function("window.BOOTED && MAPD && MAPD.M", timeout=20000)
            res = {}
            for r in ("map", "map&pick=E13"):
                await page.evaluate(f"location.hash='#{r}'"); await page.wait_for_timeout(300)
                res[r] = await page.evaluate("({q:Math.round(document.getElementById('cmdq').getBoundingClientRect().width),k:[...document.querySelectorAll('.cmd-q kbd')].filter(e=>e.getClientRects().length).length})")
            ok(f"search field >= 48 px on Map ({vw}x{vh}, {text} % text)", all(v["q"] >= 48 for v in res.values()), res)   # k = hints shown, for the record only (G-Eng r1: CI fonts may drop "/" at d-m 100 %, which is fine)
            await ctx.close()
    for vw, vh in [(390, 844), (820, 1180), (1180, 820)]:
        ctx = await browser.new_context(viewport={"width": vw, "height": vh}, has_touch=True, is_mobile=True)
        page = await ctx.new_page(); await page.goto(f"{base}?test=1&debug=0#map")
        await page.wait_for_function("window.BOOTED && document.querySelector('.mv-tile')", timeout=20000)
        st = await page.evaluate("({d:[...document.querySelectorAll('.d-only')].filter(e=>e.getClientRects().length).length,q:[...document.querySelectorAll('input[type=search]')].filter(e=>e.getClientRects().length).map(e=>e.id),tier:DEV.tier})")
        ok(f"touch shows none of it ({vw}x{vh})", st["d"] == 0 and st["q"] == ["bmq"] and st["tier"] == "", st)
        await ctx.close()


async def board_flows(browser, base, report):
    """CB1 (docs/board-spec.md): every move of the four diagram types, Test me right + wrong, keyboard, spoken words, Back keeps stop + mode,
    nothing saved, a learner gets the chapter page; and the moved + answered states audited on phone, tablet and desktop at 100 and 200 % text."""
    report.setdefault("flows", [])

    def ok(name, cond, info=""):
        report["flows"].append({"flow": "board " + name, "ok": bool(cond), "seen": str(info)[:300]})

    async def opn(page, route):
        await page.evaluate(f"location.hash={json.dumps(route)}"); await page.wait_for_function(f"window.BD_READY==={json.dumps(route)}", timeout=20000)

    async def said(page, want):
        try:
            await page.wait_for_function(f"document.querySelector('#bdLive').textContent.includes({json.dumps(want)})", timeout=3000)
        except Exception:
            pass
        return await page.evaluate("document.querySelector('#bdLive').textContent")
    REF = "document.querySelector('#bdPanel .bd-fact')?.dataset.ref"
    ctx = await browser.new_context(viewport={"width": 1280, "height": 800}); page = await ctx.new_page(); errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    await page.goto(f"{base}?test=1&debug=0#board=E06"); await page.wait_for_function("window.BD_READY==='board=E06'", timeout=30000)
    before = await page.evaluate("JSON.stringify([state.cards,state.deck])")
    G3 = "document.querySelector('#bdPanel [data-go^=\"scene=\"]')?.dataset.go"
    ok("chain: 3D opens the stop's day", await page.evaluate(G3) == "scene=sc-E06.01.02&day=18", await page.evaluate(G3)); n0 = await page.evaluate("[HIST.n,history.length]")
    r0 = await page.evaluate(REF); await page.focus("[data-bd=sw]"); await page.keyboard.press("Space"); r1 = await page.evaluate(REF); say = await said(page, "BMP4 turns it into epidermis")
    ok("chain: the switch by keyboard changes the fact, keeps focus, says the fact", r0 == "E06.01.01#f3" and r1 == "E06.01.01#f2" and "epidermis" in say and await page.evaluate("document.activeElement.dataset.bd") == "sw", [r0, r1, say])
    same = await page.evaluate("[...document.querySelectorAll('#bdPanel .bd-fact')].every(e=>{const [i,f]=e.dataset.ref.split('#');return e.querySelector('.bd-ft').textContent===LN.open[i].facts.find(x=>x.id===f).text})")
    ok("the fact shown is the card's own text", same)
    await page.click("[data-bd=stop][data-no='5']"); await page.wait_for_function("window.BD_READY==='board=E06&stop=5'"); await page.click("[data-bd=grp][data-v=crest]"); a = await page.evaluate(REF); await page.click("[data-bd=br][data-v='1']"); b = await page.evaluate(REF)
    await page.click("[data-bd=grp][data-v=meso]"); g3 = await page.evaluate(G3); c = await page.evaluate(REF)
    ok("fate: a new tissue starts at its first branch; 3D = the scene of the fact's card", c == "E06.02.04#f3" and (g3 or "").startswith("scene=sc-"), [c, g3])
    ok("fate: a tissue, then a branch, each show their fact", a == "E06.01.04#f3" and b == "E06.01.04#f8", [a, b])
    await page.click("[data-bd=stop][data-no='6']"); await page.wait_for_function("window.BD_READY==='board=E06&stop=6'")
    SW = "[...document.querySelectorAll('[data-bd=sw]')].map(x=>x.getAttribute('aria-checked')).join()"
    s = [await page.evaluate(SW)]
    for x in ("head", "tail", "tail"):
        await page.click(f"[data-bd=sw][data-v={x}]"); s.append(await page.evaluate(SW))
    ok("switch: one on at a time, both off = closed", s == ["false,false", "true,false", "false,true", "false,false"], s)
    ok("a stop change adds no step to Back", n0 == await page.evaluate("[HIST.n,history.length]"))
    ok("More holds the beyond-the-diagram fact", await page.evaluate("[...document.querySelectorAll('.bd-more .bd-fact')].map(e=>e.dataset.ref).join()") == "E06.01.03#f1,E06.01.03#f7,E06.00.01#f5")
    ok("the 3D button says the 3D is the normal embryo", "normal embryo" in await page.evaluate("document.querySelector('#bdPanel').textContent"))
    await page.click("[data-bd=mode][data-v=test]"); await page.wait_for_function("window.BD_READY==='board=E06&stop=6&mode=test'")
    h = await page.evaluate("[document.querySelector('#bdFig').textContent.includes('Anencephaly'),!!document.querySelector('#bdPanel .bd-fact, #bdPanel [data-go]'),!!document.querySelector('[data-bd=sw]')]")
    ok("Test me hides the answer, the fact, the card buttons and the switches", h == [False, False, False], h)
    for n, ans in ((1, "Epidermis"), (5, "Vertebrae")):
        await opn(page, f"board=E06&stop={n}&mode=test"); f1 = await page.evaluate("document.querySelector('#bdFig').textContent"); live = await page.evaluate("document.querySelectorAll('#bdFig button, #bdFig [aria-pressed]').length")
        await page.click(f"[data-bd=opt][data-v='{0 if n == 1 else 1}']"); f2 = await page.evaluate("document.querySelector('#bdFig').textContent"); l2 = await page.evaluate("document.querySelectorAll('#bdFig button').length")
        ok(f"Test me stop {n}: the answer is hidden, then shown; nothing in the diagram is a button", ans not in f1 and "Neural plate" not in f1 and ans in f2 and live == l2 == 0, [f1, f2, live, l2])
    await page.evaluate("BD.ok.clear();BD.test={}"); await opn(page, "board=E06&stop=6&mode=test")
    await page.click("[data-bd=opt][data-v='0']"); w = await page.evaluate("[document.querySelectorAll('.ln-opt.ok').length,document.querySelectorAll('.ln-opt.no').length,document.querySelector('#bdPanel .bd-fact').dataset.ref,BD.ok.size]"); say = await said(page, "The right answer: Anencephaly")
    ok("a wrong answer shows the right one and the fact, no tick", w == [1, 1, "E06.01.03#f5", 0] and "right answer" in say, [w, say])
    await page.click("[data-bd=retry]"); await page.click("[data-bd=opt][data-v='1']"); n = await page.evaluate("[BD.ok.size,document.querySelector('.bd-stops [data-no=\"6\"] .tick').textContent]")
    ok("Try again, then right: the stop gets its tick", n == [1, "✓"], n)
    await page.click("[data-bd=next]"); await page.wait_for_function("window.BD_READY==='board=E06&stop=7&mode=test' && document.activeElement.id==='bdT'", timeout=5000)
    await page.click("[data-bd=pic][data-v=b]"); await page.click("#bdPanel [data-go^='scene=']"); await page.wait_for_function("ROUTE.name==='scene'", timeout=10000)
    await page.evaluate("history.back()"); await page.wait_for_function("ROUTE.name==='board' && !!document.querySelector('#bdT')", timeout=10000)
    ok("Back from the 3D: same stop, mode and answer", await page.evaluate("location.hash==='#board=E06&stop=7&mode=test' && document.querySelectorAll('.bd-pic.ok').length===1"))
    ok("practice only: no card status or deck entry changed", before == await page.evaluate("JSON.stringify([state.cards,state.deck])"))
    await opn(page, "board=E06&stop=7"); await page.click("[data-bd=pic][data-v=a]")
    ok("pick: a wrong picture shows the mix-up and the card's correction", await page.evaluate("(()=>{const m=LN.open['E06.01.02'].misconceptions[0];return document.querySelector('.bd-wrong').textContent.includes(m.wrong)&&document.querySelector('#bdPanel .bd-ft').textContent===m.right})()"))
    await page.evaluate("location.hash='#board=E06&stop=2'"); await page.wait_for_function("window.BD_READY==='board=E06&stop=1'", timeout=5000); ok("no such stop: the address names the one shown", True)
    ok("no page errors", not errs, errs)
    await ctx.close()

    async def broken(pat, name):   # a failed load says so and Try again recovers (or, for the scene list, the board works and the 3D button comes back on the next visit)
        c = await browser.new_context(viewport={"width": 1280, "height": 800}); p = await c.new_page(); hit = {"on": True}

        async def h(r):
            await (r.fulfill(status=503, body="x") if hit["on"] else r.continue_())
        await p.route(pat, h); await p.goto(f"{base}?test=1&debug=0#board=E06"); sc = "scenes" in pat
        try:
            await p.wait_for_function("window.BD_READY==='board=E06'" if sc else "!!document.querySelector('[data-bd=reload]')", timeout=8000); hit["on"] = False
            if sc:
                await p.evaluate("location.hash='#map'"); await p.wait_for_timeout(200); await p.evaluate("window.BD_READY='';location.hash='#board=E06'")
            else:
                await p.click("[data-bd=reload]")
            await p.wait_for_function("window.BD_READY==='board=E06' && !!document.querySelector('#bdPanel [data-go^=\"scene=\"]')", timeout=8000); good, e = True, ""
        except Exception as x:
            good, e = False, str(x)[:200]
        ok(f"{name} fails to load: said, then recovers", good, e); await c.close()
    await asyncio.gather(broken("**/map.json*", "the map"), broken("**/boards/E06.json*", "the board file"), broken("**/scenes/index.json*", "the scene list"))

    async def seen(w, h, big=False, tap=False):   # 2.4.11: after an answer and after Try again the focused control is not under the header
        c = await browser.new_context(viewport={"width": w, "height": h}, has_touch=w < 900, is_mobile=w < 900); p = await c.new_page(); bad = []
        await p.goto(f"{base}?test=1&debug=0#board=E06"); await p.wait_for_function("window.BD_READY==='board=E06'", timeout=30000)
        if big:
            await p.add_style_tag(content="html{font-size:200%!important}"); await p.evaluate("window.dispatchEvent(new Event('resize'))"); await p.wait_for_timeout(600)
        for n in (1, 5, 6, 7):
            await opn(p, f"board=E06&stop={n}&mode=test"); await p.focus("#bdPanel .ln-opt, #bdFig .bd-pic")
            if tap:   # Safari: a tapped button does not take focus
                y = await p.evaluate("(()=>{const q=()=>document.querySelector('#bdPanel .ln-opt, #bdFig .bd-pic');q().scrollIntoView({block:'center'});q().blur();const s=scrollY;q().click();return [s,scrollY,Math.round(q().getBoundingClientRect().top-Math.max(0,document.querySelector('header.top').getBoundingClientRect().bottom))]})()")
                if y[1] < y[0] - 1 or y[2] < 0:
                    bad.append([n, "tap", y])
                continue
            for key in ("answer", "retry"):
                if key == "retry":
                    await p.focus("[data-bd=retry]")
                await p.keyboard.press("Enter"); await p.wait_for_timeout(80)
                y = await p.evaluate("(()=>{const a=document.activeElement.getBoundingClientRect();return [document.activeElement.dataset.bd,Math.round(a.top-Math.max(0,document.querySelector('header.top').getBoundingClientRect().bottom)),Math.round(innerHeight-a.top)]})()")
                if y[0] not in ("opt", "pic") or y[1] < 0 or y[2] < 40:
                    bad.append([n, key, y])
        ok(f"focus stays in sight after an answer and Try again {w}x{h}{' 200 %' if big else ''}{' (tap without focus)' if tap else ''}", not bad, bad); await c.close()
    await asyncio.gather(seen(390, 844), seen(320, 568), seen(844, 390), seen(1280, 720, big=True), seen(390, 844, tap=True))
    ctx = await browser.new_context(viewport={"width": 1280, "height": 800}, forced_colors="active"); page = await ctx.new_page()
    await page.goto(f"{base}?test=1&debug=0#board=E06&stop=6"); await page.wait_for_function("window.BD_READY==='board=E06&stop=6'", timeout=30000)
    fc = await page.evaluate("(()=>{const o=()=>getComputedStyle(document.querySelector('.bd-stops [aria-current]')).outlineStyle;const a=o();document.querySelector('.bd-stops [aria-current]').focus();return [a,getComputedStyle(document.querySelector('.bd-key .sw')).forcedColorAdjust]})()"); await page.keyboard.press("Shift+Tab"); await page.keyboard.press("Tab")
    fo = await page.evaluate("[document.activeElement.getAttribute('aria-current'),getComputedStyle(document.activeElement).outlineStyle]")
    ok("forced colours: the key keeps its colours, a selected stop shows focus", fc == ["none", "none"] and fo == ["step", "solid"], [fc, fo]); await ctx.close()
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True); page = await ctx.new_page()
    await page.goto(f"{base}#board=E06&stop=5"); await page.wait_for_function("window.BOOTED && MAPD.M && !!document.querySelector('#view h1')", timeout=20000)
    ok("a learner gets the chapter page while the board is a draft (C1)", await page.evaluate("CONFIG.boards.live.includes('E06') || (ROUTE.name==='map' && ROUTE.ch==='E06' && !document.querySelector('#bd'))"))
    await ctx.close()

    async def states(w, h, text):   # sizes in parallel, 3 at a time
        async with sem:
            touch = w < 1280
            c = await browser.new_context(viewport={"width": w, "height": h}, screen={"width": w, "height": h}, has_touch=touch, is_mobile=touch); p = await c.new_page()
            await p.goto(f"{base}?test=1&debug=0#board=E06"); await p.wait_for_function("window.BD_READY==='board=E06'", timeout=30000)
            if text != 100:
                await p.add_style_tag(content=f"html{{font-size:{text}%!important}}"); await p.evaluate("deviceApply()"); await p.wait_for_timeout(150)
            bad = []
            for route, sel in (("board=E06&stop=1", "[data-bd=sw]"), ("board=E06&stop=5", "[data-bd=grp][data-v=endo]"), ("board=E06&stop=6", "[data-bd=sw][data-v=tail]"), ("board=E06&stop=7", "[data-bd=pic][data-v=a]"),
                               ("board=E06&stop=1&mode=test", "[data-bd=opt][data-v='1']"), ("board=E06&stop=5&mode=test", "[data-bd=opt][data-v='1']"), ("board=E06&stop=6&mode=test", "[data-bd=opt][data-v='0']"), ("board=E06&stop=7&mode=test", "[data-bd=pic][data-v=c]")):
                await opn(p, route); await p.click(sel); await p.wait_for_timeout(60); bad += [f"{route}: {i['kind']} {i['what']}" for i in await p.evaluate("layoutAudit()")]
            ok(f"moved + answered states {w}x{h} {text}%", not bad, bad[:3]); await c.close()
    sem = asyncio.Semaphore(3)
    await asyncio.gather(*[states(w, h, t) for w, h in ((360, 640), (844, 390), (820, 1180), (1180, 820), (1440, 900)) for t in (100, 200)])


async def v6_flows(browser, base, report):
    """V6 (D-154): the viewer's layer rows — two switches per layer, focus, reset, guides, L + C keys, session state, drills and
    stills untouched; and the row layout (audit, taps, one line or stacked, never clipped) on the scene with the longest names,
    which the SCREENS list does not open."""
    report.setdefault("flows", [])

    def ok(name, cond, info=""):   # failed flows become issues at the end of run()
        report["flows"].append({"flow": "V6 " + name, "ok": bool(cond), "seen": str(info)[:300]})
    READY = "window.BOOTED && window.VW_READY===true && document.querySelector('#vw [data-lr]')"
    LV = "()=>Object.fromEntries([...document.querySelectorAll('#vw [data-lr]')].map(r=>[r.dataset.lr,['focus','see','show'].map(k=>{const b=r.querySelector('[data-vw='+k+']');return (b.getAttribute('aria-checked')||b.getAttribute('aria-pressed'))==='true'?1:0}).join('')]))"
    ENG = "()=>{const s=SC.eng.state();return {on:s.layersOn,op:s.opac,az:s.az,zoom:s.zoom,day:s.day,cut:s.cut.on}}"
    ctx = await browser.new_context(viewport={"width": 1280, "height": 800}); page = await ctx.new_page(); errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    await page.goto(f"{base}?test=1&debug=0#scene=sc-E08.04.02"); await page.wait_for_function(READY, timeout=30000)
    b = lambda act, lid: f"#vw [data-vw={act}][data-l={lid}]"
    s0, e0 = await page.evaluate(LV), await page.evaluate(ENG)
    async def spoken(want):   # the live line is emptied, then written 30 ms later; a CPU-only rebuild can hold that back (V5c full run: 80 ms was too short), so wait for the words, up to 3 s
        try:
            await page.wait_for_function(f"document.querySelector('#vwLive').textContent.includes({json.dumps(want)})", timeout=3000)
        except Exception:
            pass   # not said: the check below fails
        return await page.evaluate("document.querySelector('#vwLive').textContent")
    names = await page.evaluate("[...document.querySelectorAll('#vw [role=switch]')].map(x=>x.getAttribute('aria-label')||x.textContent.trim())")
    ok("every switch is a role=switch with its own name", "Syncytium: see-through" in names and "Syncytium: show" in names and len(set(names)) == len(names), names)
    await page.focus(b("see", "syncytium")); await page.keyboard.press("Space"); s1, e1 = await page.evaluate(LV), await page.evaluate(ENG)
    ok("See-through by keyboard: the layer turns see-through in the 3D, camera + day stay, focus stays", s1["syncytium"] == "011" and 0 < e1["op"]["syncytium"] < 0.6 and (e1["az"], e1["zoom"], e1["day"]) == (e0["az"], e0["zoom"], e0["day"]) and await page.evaluate("document.activeElement.dataset.vw") == "see", [s1, e1])
    await page.click(b("show", "syncytium")); s2, e2 = await page.evaluate(LV), await page.evaluate(ENG)
    await page.click(b("show", "syncytium")); s3 = await page.evaluate(LV)
    ok("Show off hides it, Show on brings back see-through", s2["syncytium"] == "000" and e2["on"]["syncytium"] is False and s3 == s1, [s2, s3])
    await page.click(b("focus", "cyto")); s4 = await page.evaluate(LV); h4 = await page.evaluate("document.querySelector('#vwLayHint').textContent"); say = await spoken("in focus")
    ok("a tap on a name: that layer solid, the others see-through, said aloud", s4["cyto"] == "101" and all(v == "011" for k, v in s4.items() if k != "cyto") and "in focus" in h4 and "in focus" in say, [s4, h4, say])
    await page.evaluate("render()"); await page.wait_for_function(READY, timeout=30000)
    ok("focus survives a re-render (rotate, theme)", await page.evaluate(LV) == s4)
    await page.focus(b("see", "core")); await page.evaluate("render()"); await page.wait_for_function(READY, timeout=30000)
    fk = await page.evaluate("(document.activeElement.dataset.vw||'')+' '+(document.activeElement.dataset.l||'')")
    ok("keyboard focus stays on its switch after a re-render", fk == "see core", fk)
    await page.click(b("focus", "cyto"))
    ok("the same name again = back to the view before", await page.evaluate(LV) == s1, await page.evaluate(LV))
    await page.click(b("focus", "core")); await page.click("#vw [data-vw=lreset]"); s5, e5 = await page.evaluate(LV), await page.evaluate(ENG)
    ok("Reset layers = the scene's own start values", s5 == s0 and e5["op"] == {} and e5["on"] == e0["on"], [s5, e5])
    await page.click(b("show", "core")); await page.click(b("see", "core")); say = await spoken("shown, see-through")
    ok("See-through on a hidden layer says that it also shows it", "shown, see-through" in say, say)
    await page.click(b("focus", "cyto")); await page.click(b("see", "core")); say = await spoken("Focus off")
    ok("a switch that ends the focus says so", say == "Focus off", say)
    mz = await page.evaluate("(()=>{const L=()=>[...document.querySelectorAll('#vw [data-lr] button')].map(x=>x.getAttribute('aria-checked')||x.getAttribute('aria-pressed')).join(),a=L()+JSON.stringify(SC.eng.state().opac);SC.meas=1;document.querySelectorAll('#vw [data-lr] button').forEach(x=>x.click());SC.meas=0;return a===L()+JSON.stringify(SC.eng.state().opac)})()")
    ok("layer taps are ignored while Measure runs", mz)
    await page.goto("about:blank"); await page.goto(f"{base}?test=1&debug=0#scene=sc-E08.04.01"); await page.wait_for_function(READY, timeout=30000)
    s6 = await page.evaluate(LV); await page.click(b("focus", "villi")); await page.click("#vw [data-vw=lreset]"); s7 = await page.evaluate(LV)
    ok("Reset keeps a layer the scene starts see-through (not all Solid)", s6 == s7 and s6["amnion"] == "011" and s6["blood"] == "011" and s6["plate"] == "001", [s6, s7])
    await page.goto("about:blank"); await page.goto(f"{base}?test=1&debug=0#scene=sc-E00.01.01"); await page.wait_for_function(READY, timeout=30000)
    G = "()=>Object.fromEntries([...document.querySelectorAll('#vw [data-vw=layer]')].map(x=>[x.dataset.l,x.getAttribute('aria-checked')+'/'+SC.eng.state().layersOn[x.dataset.l]]))"
    await page.click(b("layer", "sagittal")); g1 = await page.evaluate(G); await page.click(b("focus", "epiblast")); g2 = await page.evaluate(G)
    ok("a guide row switches its guide; focus leaves guides alone", g1["sagittal"] == "true/true" and g1["frontal"] == "false/false" and g1 == g2, [g1, g2])
    await page.focus("#vwStage"); await page.keyboard.press("l"); await page.keyboard.press("c")
    k = await page.evaluate("({l:SC.labels,la:document.querySelector('[data-vw=labels]').getAttribute('aria-checked'),c:SC.eng.state().cut.on,ca:document.querySelector('[data-vw=cut]').getAttribute('aria-checked'),r:document.querySelector('#vwCut').disabled})")
    ok("keys L and C move the Labels and Cut switches", k == {"l": False, "la": "false", "c": True, "ca": "true", "r": False}, k)
    d = await page.evaluate("(()=>{const f=()=>JSON.stringify([SC.eng.state().opac,SC.eng.state().layersOn]),a=f(),u=SC.eng.snapshot({},160,90);return a.length>40&&!!u&&a===f()})()")
    ok("a still leaves the learner's layers as they were", d)
    # a focused layer never reaches a card's drill; back in the scene the rows are as they were
    await page.goto("about:blank"); await page.goto(f"{base}?test=1&debug=0&fixture=drills#scene=sc-E05.02.01"); await page.wait_for_function(READY, timeout=30000)
    l0 = await page.evaluate(LV); lid = list(l0)[0]; await page.click(b("focus", lid)); l1 = await page.evaluate(LV)
    await page.evaluate("location.hash='card=E05.02.01'"); await page.wait_for_function("window.LN_READY==='card=E05.02.01' && window.VW_READY===true", timeout=30000)
    await page.click("[data-ln=start]"); await page.wait_for_function("window.VW_READY===true && !!SC.drill", timeout=30000)
    dr = await page.evaluate("({type:SC.drill.type,op:SC.eng.state().opac||{}})")
    await page.evaluate("location.hash='scene=sc-E05.02.01'"); await page.wait_for_function("!SC.drill && !!document.querySelector('.vw:not(.drill):not(.inl)') && "+READY, timeout=30000); l2 = await page.evaluate(LV)
    ok("a drill uses the scene's own values, and the learner's focus is back afterwards", not dr["op"] and l1 != l0 and l2 == l1, [dr, l1, l2])
    ok("no page error", not errs, errs)
    await ctx.close()

    async def look(vw, vh, touch, text, sc="sc-E08.04.02"):
        ctx = await browser.new_context(viewport={"width": vw, "height": vh}, has_touch=touch, is_mobile=touch)
        await ctx.add_init_script("document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='html{font-size:%d%%!important}';document.head.appendChild(s);});" % text)
        page = await ctx.new_page(); await page.goto(f"{base}?test=1&debug=0#scene={sc}"); await page.wait_for_function(READY, timeout=60000); await page.evaluate("scSheet(true)"); await page.wait_for_timeout(200)   # FVC: only a laptop opens with the sheet
        r = await page.evaluate("""()=>{const o=[],P=document.querySelector('.vw-ops').getBoundingClientRect(),tap=parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--tap'));
          document.querySelectorAll('.vw-ops button').forEach(b=>{const q=b.getBoundingClientRect(),n=b.getAttribute('aria-label')||b.textContent;if(q.width+.5<tap||q.height+.5<tap)o.push('small '+n);if(q.left<P.left-1||q.right>P.right+1)o.push('out '+n);});
          document.querySelectorAll('.vw-ln .nm').forEach(e=>{if(e.scrollWidth>e.clientWidth+1&&e.clientWidth)o.push('clipped '+e.textContent);});
          const H=[...document.querySelectorAll('.vw-lh span')].map(e=>e.getBoundingClientRect()),R=document.querySelector('.vw-lr').querySelectorAll('.tgl');H.forEach((h,i)=>{const t=R[i].getBoundingClientRect();if(Math.abs((h.left+h.right)/2-(t.left+t.right)/2)>6)o.push('head '+i+' off its column');});
          return {o,h:Math.round(P.height),lh:document.querySelector('.vw-lr').getBoundingClientRect().height|0,audit:layoutAudit()}}""")
        cov = await page.evaluate("""()=>{const B=[...document.querySelectorAll('[data-sec=layers] button')].filter(b=>b.offsetWidth),o=[];
          const go=b=>{b.focus();const q=b.getBoundingClientRect();for(const y of [q.top+5,(q.top+q.bottom)/2]){const e=document.elementFromPoint(q.left+q.width/2,y);if(!e||!b.contains(e)){o.push((b.getAttribute('aria-label')||b.textContent.trim())+' '+Math.round(q.top));break;}}};
          B.forEach(go);B.slice().reverse().forEach(go);return o}""")
        ok(f"a focused control is never covered ({sc}, {vw}x{vh}, {text} % text)", not cov, cov)
        if text == 100 and sc == "sc-E08.04.02": ok(f"one line per layer at 100 % text ({vw}x{vh})", r["lh"] <= 56, r["lh"])
        ok(f"layer rows fit ({sc}, {vw}x{vh}, {text} % text)", not r["o"] and not r["audit"], r)
        await ctx.close()
    for vw, vh, touch in [(360, 640, True), (844, 390, True), (820, 1180, True), (1024, 768, True), (1440, 900, False)]:
        await asyncio.gather(*[look(vw, vh, touch, x) for x in (100, 125, 200)], look(vw, vh, touch, 200 if vh < 700 else 125, "sc-E00.01.01"))


async def subject_flows(browser, base, report):
    """V5d (G-A11y): on the folding scene every subject label (priority 1) due that day is shown on small phones, at 100 % and 125 % text — EDIT: sizes, days"""
    async def one(w, h, text):
        ctx = await browser.new_context(viewport={"width": w, "height": h}, has_touch=True, is_mobile=True); page = await ctx.new_page()
        try:
            await page.goto(f"{base}?test=1&debug=0#scene=sc-E06.03.01&day=24"); await page.wait_for_function("window.VW_READY===true", timeout=30000)
            await page.evaluate("z=>{document.documentElement.style.fontSize=z+'%'}", text); await page.wait_for_timeout(500); bad = []
            for d in (18, 20, 21, 22, 23, 24, 26, 27, 28, 29, 30, 31.5, 33, 35):
                await page.evaluate("d=>scDay(d)", d); await page.wait_for_timeout(120)
                m = await page.evaluate("d=>SC.lbl.filter(i=>i.pri===1&&(!i.days||d>=i.days[0]&&d<=i.days[1])&&i.el.classList.contains('hidden')).map(i=>i.text)", d)
                n = await page.evaluate("d=>SC.lbl.filter(i=>i.pri===1&&(!i.days||d>=i.days[0]&&d<=i.days[1])).length", d)
                over = await page.evaluate("()=>document.querySelectorAll('.vw-lb[data-over]:not(.hidden)').length")
                if over > (2 if text == 100 else 3):   # as in the in-app audit
                    bad.append(f"day {d}: {over} labels on the model")
                if m or not n:
                    bad.append(f"day {d}: {', '.join(m) or 'no subject due'}")
            return f"{w}x{h} {text}%", bad
        finally:
            await ctx.close()
    sizes = [(w, h, t) for w, h in ((360, 740), (390, 844), (740, 360)) for t in (100, 125)]; got = []
    for i in range(0, len(sizes), 3):   # three pages at a time: more starve each other on CI
        got += await asyncio.gather(*(one(*q) for q in sizes[i:i + 3]))
    for at, bad in got:
        report["flows"].append({"flow": f"V5d subject labels shown {at}", "ok": not bad, "seen": "; ".join(bad)[:300]})
        if bad:
            report["issues"].append({"kind": "subject-label", "what": "; ".join(bad)[:200], "at": at + " sc-E06.03.01"})


# EDIT (LAT): drills opened at every look size: card, check number (0 = first). The owner's own: E06.01.03 turn, E06.02.02 count, and the pin drills E06.01.01, E06.02.05, E07.03.01, E07.02.01 (T24)
LOOK_DRILLS = [("E06.01.03", 4), ("E06.02.02", 3), ("E06.01.01", 3), ("E06.02.05", 3), ("E07.03.01", 3), ("E07.02.01", 3), ("E07.02.02", 0), ("E06.01.02", 3), ("E06.01.02", 4)]
LOOK_TRY = ["E06.01.01", "E06.02.02", "E07.02.01"]   # Try it cards measured for how much of the panel the model fills
LOOK_SIZES = [(390, 844, None), (360, 640, None), (844, 390, None), (820, 1180, None), (1024, 553, (1066, 640)), (1440, 900, None)]   # every class; 1024×553 = the owner's tablet in Chrome


async def nav_flows(browser, base, report, views=None):
    """GAN + MBL: Back returns to the same place and the same sheet; a concept link on a Learn card keeps you in Learn; every jump of a structure sheet comes back;
    an open question gives no jumps; the map says what it is filtered by. One view per device class and way up."""
    report.setdefault("flows", []); gate = asyncio.Semaphore(3)

    async def view(w, h, touch, text):
        tag = f"{w}x{h} {text}%"
        def ok(name, cond, info=""):
            report["flows"].append({"flow": f"GAN {name} ({tag})", "ok": bool(cond), "seen": str(info)[:400]})
        async with gate:
            ctx = await browser.new_context(viewport={"width": w, "height": h}, screen={"width": w, "height": 640 if (w, h) == (1024, 553) else h}, has_touch=touch, is_mobile=touch)
            if text != 100:
                await ctx.add_init_script("document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='html{font-size:%d%%!important}';document.head.appendChild(s);});" % text)
            p = await ctx.new_page(); p.set_default_timeout(20000); ev = p.evaluate
            place = "(()=>{const e=[...document.querySelectorAll('.ln-text')].find(x=>x.scrollHeight>x.clientHeight+50&&/auto|scroll/.test(getComputedStyle(x).overflowY));return e?e.scrollTop:scrollY})()"
            sheet = "$('#gnSh')&&$('#gnSh').open?$('#gnSh').dataset.k:''"
            await p.goto(f"{base}?test=1&debug=0#card=E05.02.01"); await p.wait_for_function("window.LN_READY==='card=E05.02.01'&&!!$v('#gnPill')"); await p.wait_for_timeout(900)
            # S1E11L: the places below are scroll numbers, so the page must be complete first: a 3D picture that arrives after y0 moves every number (red on CI, 31 Dec 2026)
            await p.wait_for_function("(()=>{const m=$('#lnVw'),h=document.documentElement.scrollHeight,t=performance.now();if(m&&!m.firstChild||window._sh!==h){window._sh=h;window._st=t;return false;}return t-window._st>1000;})()", timeout=30000)
            # MBL 2: a concept link opens over the card
            b = p.locator('#view [data-go^="concept="]:visible').first
            await b.scroll_into_view_if_needed(); await p.wait_for_timeout(200); y0 = await ev(place); await b.click(); await p.wait_for_timeout(400)
            st = await ev(f"({{k:{sheet},r:ROUTE.name,nav:$('#nav [aria-current=page]').dataset.nav}})")
            ok("a concept link opens over the card, the bar stays on Learn", st == {"k": "concept", "r": "card", "nav": "cards"}, st)
            aud = await ev("(()=>{const r=$('#gnSh').getBoundingClientRect(),bad=[...document.querySelectorAll('#gnSh button')].filter(x=>x.getClientRects().length&&!x.matches('.edit')).filter(x=>{const q=x.getBoundingClientRect();return q.height<43.5||q.width<43.5}).map(x=>x.outerHTML.slice(0,80));return {share:r.width*r.height/(innerWidth*innerHeight),wide:$('#gnB').scrollWidth-$('#gnB').clientWidth,bad}})()")
            ok("a sheet leaves the page in sight, nothing cut, taps 44 px", aud["share"] < .67 and aud["wide"] <= 1 and not aud["bad"], aud)
            ys = await ev(place)   # a sheet over a card's 3D model moves the model into view; closing gives the place back
            # MBL 1: out to the map and back: same card, same sheet, same place; Esc closes the sheet first
            await p.click("#gnSh [data-gnout]"); await p.wait_for_function("ROUTE.name==='concept'"); await p.wait_for_timeout(300)
            await ev("goBack()"); await p.wait_for_function("ROUTE.name==='card'"); await p.wait_for_timeout(1300); y1 = await ev(place)
            ok("Back: same card, same sheet, same place", await ev(sheet) == "concept" and abs(y1 - ys) < 3, [y0, ys, y1, await ev(sheet)])
            await p.keyboard.press("Escape")
            try: await p.wait_for_function(f"!({sheet})", timeout=8000)   # a slow machine needs more than a fixed wait
            except Exception: pass
            await p.wait_for_timeout(500); y2 = await ev(place)
            ok("Esc closes the sheet only, focus returns to its link", await ev(sheet) == "" and await ev("ROUTE.name") == "card" and abs(y2 - y0) < 3 and (await ev("document.activeElement.dataset.go||''")).startswith("concept="), [y0, ys, y1, y2, await ev(sheet), "kept", await ev("(HIST.pos[HIST.n]||{}).y"), "tall", await ev("[window._sh,document.documentElement.scrollHeight]"), "focus", await ev("document.activeElement.dataset.go||document.activeElement.id||document.activeElement.tagName")])
            # the card's 3D picture arrives late (slow phone): the page holds the place, from the first frame to the last, also when a key that does not scroll is pressed
            await ev("go('concept=E05.02.01')"); await p.wait_for_function("ROUTE.name==='concept'"); await p.wait_for_timeout(300)
            await ev("(()=>{const f=window.scFile;window.scFile=(...a)=>new Promise(r=>setTimeout(r,3200)).then(()=>f(...a));window.LP=[];goBack();const t0=performance.now(),g=()=>{if(ROUTE.name==='card'&&$v('#gnPill'))LP.push([$v('#vwStage')?1:0,"+place+"]);if(performance.now()-t0<5200)requestAnimationFrame(g);else window.scFile=f;};requestAnimationFrame(g);})()"); await p.wait_for_timeout(700); await p.keyboard.press("Shift"); await p.wait_for_timeout(5200)
            late = await ev("(()=>{const a=LP.filter(x=>!x[0]),b=LP.filter(x=>x[0]);return [a.length,b.length,Math.min(...b.map(x=>x[1])),Math.max(...b.map(x=>x[1]))]})()")
            await ev("go('concept=E05.02.01')"); await p.wait_for_function("ROUTE.name==='concept'"); await p.wait_for_timeout(300)
            mv = await ev("(async()=>{const f=window.scFile,w=t=>new Promise(r=>setTimeout(r,t));window.scFile=(...a)=>w(2500).then(()=>f(...a));goBack();while(ROUTE.name!=='card'||!$v('#gnPill'))await w(20);await w(500);const a=scrollY;scrollTo({top:Math.max(0,a-300),behavior:'instant'});const b=scrollY;await w(700);window.scFile=f;return [a,b,scrollY]})()"); await p.wait_for_function("!!$v('#vwStage')"); await p.wait_for_timeout(600)
            ok("the page is never pulled back once the reader moves it another way", abs(mv[2] - mv[1]) < 3, mv)
            ok("a picture that arrives late does not move the place you came back to", late[0] and late[1] and abs(late[2] - y0) < 3 and abs(late[3] - y0) < 3, [y0, late])
            # structure sheet: every row goes there and back
            await ev("giLoad().then(()=>{gnOpen('st','st.notochord',$('#gnPill'));0})"); await p.wait_for_timeout(400); bad = []; await ev("$$('#gnB details').forEach(d=>{d.open=true;})"); await p.wait_for_timeout(100)
            rows = await ev("[...document.querySelectorAll('#gnB [data-go]')].map(b=>b.dataset.go)")
            for g in rows if (w, text) == (1440, 100) else list({g.split("=")[0]: g for g in rows}.values()):   # every row once on the desktop; one of each kind elsewhere
                await p.locator(f'#gnB [data-go="{g}"]').first.click(); await p.wait_for_timeout(350); at = await ev("ROUTE.raw"); await ev("goBack()")
                try: await p.wait_for_function(f"({sheet})==='st'&&ROUTE.raw==='card=E05.02.01'&&!HIST.busy", timeout=6000)
                except Exception: pass   # reported just below
                if at.split("&")[0] != g.split("&")[0] or await ev(sheet) != "st" or await ev("ROUTE.raw") != "card=E05.02.01":
                    bad.append([g, at, await ev("ROUTE.raw")])
            ok("the rows of a structure sheet go there and back", rows and not bad, bad)
            await p.keyboard.press("Escape"); await p.wait_for_timeout(400)
            # an open question: the trail has no jumps
            await p.locator("#lnCheck [data-ln=start]:visible").first.click(); await p.wait_for_timeout(500)
            await p.click("#gnPill"); await p.wait_for_timeout(400); q = await ev("({k:$('#gnSh').dataset.k,run:lnRun('E05.02.01'),n:document.querySelectorAll('#gnB [data-go],#gnB [data-gn]').length})")
            ok("an open question: the trail gives no jumps", q == {"k": "trail", "run": True, "n": 0}, q)
            await p.keyboard.press("Escape"); await p.wait_for_timeout(300)
            b = p.locator('#view [data-go^="concept="]:visible').first   # G-Learn r1: a concept link still in sight gave its answer away
            if await b.count():
                await b.click(); await p.wait_for_timeout(400); q = await ev("({k:$('#gnSh').dataset.k,run:lnRun('E05.02.01'),t:$('#gnB').innerText,n:document.querySelectorAll('#gnB [data-go],#gnB [data-gn]').length})")
                ok("an open question: a concept link tells nothing", q["run"] and not q["n"] and q["t"] == await ev("STR.gn.inCheck"), q)
                await p.keyboard.press("Escape"); await p.wait_for_timeout(300)
            # MBL 4
            await ev("BM.F={tier:'A'};go('map=E05')"); await p.wait_for_function("ROUTE.name==='map'"); await p.wait_for_timeout(400)
            if await ev("DEV.cls") in ("dev-tl",):
                ok("the chapter list says what it is filtered by", await ev("!!$v('.bm-fl')&&$v('.bm-fl').innerText.includes('A')"), await ev("($('.bm-fl')||{}).innerText"))
            # the 3D view makes room: an open sheet never covers the stage, and Back gives the stage its size again
            await p.goto(f"{base}?test=1&debug=0#scene=sc-E05.02.01&day=17"); await p.wait_for_function("ROUTE.name==='scene'&&!!$v('.vw-stage canvas')&&!!$v('#gnPill')"); await p.wait_for_timeout(1200)
            box = "(()=>{const s=$v('.vw-stage').getBoundingClientRect(),d=$('#gnSh'),o=d&&d.open,q=o?d.getBoundingClientRect():null,c=q?Math.max(0,Math.min(s.right,q.right)-Math.max(s.left,q.left))*Math.max(0,Math.min(s.bottom,q.bottom)-Math.max(s.top,q.top)):0;return {w:Math.round(s.width),h:Math.round(s.height),seen:Math.round(100*(Math.max(0,Math.min(s.bottom,innerHeight)-Math.max(s.top,0))*s.width-c)/(s.width*s.height))}})()"
            b0 = await ev(box); await ev("giLoad().then(()=>{gnOpen('st','st.notochord',$('#gnPill'));0})"); await p.wait_for_timeout(700); b1 = await ev(box); k = await ev(sheet)
            await p.keyboard.press("Escape"); await p.wait_for_timeout(700); b2 = await ev(box)
            ok("a sheet over the 3D leaves at least half the stage in view, and gives its room back", k == "st" and b1["seen"] >= 50 and min(b1["w"], b1["h"]) >= 150 and abs(b2["w"] - b0["w"]) < 3 and abs(b2["h"] - b0["h"]) < 3, [b0, b1, b2])
            await ctx.close()

    await asyncio.gather(*[view(*v) for v in views or [(390, 844, True, 100), (360, 640, True, 200), (844, 390, True, 100), (820, 1180, True, 100), (1024, 553, True, 100), (1180, 820, True, 125), (1440, 900, False, 100), (1440, 900, False, 200)]])


OC_SIZES = [(390, 844, True, 100), (360, 640, True, 200), (844, 390, True, 100), (820, 1180, True, 100), (1024, 553, True, 100), (1440, 900, False, 100)]


async def opencard_flows(browser, base, report, sizes=None):
    """OCM (Professor session 1): search › concept › Open card › Back, for a learner (no ?test) on phone, tablet and desktop. A concept with a card shows one
    Open card near the top, in the first screen; one without says so and has no button; the row "Card" tells the truth; a card list that loads late moves
    nothing and keeps the focus; one that fails says so, and the next visit loads it."""
    report.setdefault("flows", []); gate = asyncio.Semaphore(3)
    page_js = """(()=>{const a=$('.dk-acts'),r=$('.dk-cardrow'),vis=e=>!!e&&e.getClientRects().length>0,g=[...a.querySelectorAll('[data-go]')].filter(vis),n=$('#nav').getBoundingClientRect(),low=n.top>innerHeight/2?n.top:innerHeight;
      return {id:ROUTE.id,top:g.map(b=>b.dataset.go.split('=')[0]),fold:g[0]?g[0].getBoundingClientRect().bottom<=low:null,tap:g.every(b=>b.getBoundingClientRect().height>=43.5),says:vis(a)?a.innerText.trim():'',row:r.innerText.trim(),link:[...r.querySelectorAll('[data-go]')].map(b=>b.dataset.go),y:Math.round($('.cp dl').getBoundingClientRect().top),f:document.activeElement.id||document.activeElement.tagName,s:Math.round(scrollY)}})()"""

    async def view(w, h, touch, text):
        tag = f"{w}x{h} {text}%"
        def ok(name, cond, info=""):
            report["flows"].append({"flow": f"OCM {name} ({tag})", "ok": bool(cond), "seen": str(info)[:400]})
        async with gate:
            ctx = await browser.new_context(viewport={"width": w, "height": h}, screen={"width": w, "height": 640 if (w, h) == (1024, 553) else h}, has_touch=touch, is_mobile=touch)
            if text != 100:
                await ctx.add_init_script("document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='html{font-size:%d%%!important}';document.head.appendChild(s);});" % text)
            p = await ctx.new_page(); p.set_default_timeout(20000); ev = p.evaluate; errs = []; p.on("pageerror", lambda e: errs.append(str(e)))

            async def find(q, cid):   # as a learner does it: the search button (or Ctrl K), type, tap the row
                if touch:
                    await p.click("#srchb")
                    await p.locator("#bmq:visible").fill(q)
                else:
                    await p.keyboard.press("Control+k"); await p.keyboard.press("Control+a"); await p.keyboard.type(q)
                await p.locator(f'#view [data-go="concept={cid}"]:visible').first.click()
                await p.wait_for_function(f"ROUTE.raw==='concept={cid}'&&!!$('.dk-acts')")

            await p.goto(f"{base}?debug=0#today"); await p.wait_for_function("window.BOOTED&&MAPD&&MAPD.M&&SC.idx")
            await find("neural tube", "E06.01.02"); await p.wait_for_function("!!$v('.dk-acts [data-go^=\"card=\"]')"); st = await ev(page_js)
            want = ["card"] if touch else ["card", "scene"]
            ok("search opens the concept, Open card is there, 44 px, no second 3D button on touch", st["top"] == want and (st["tap"] or not touch), st)
            if text == 100:
                ok("Open card is in the first screen", st["fold"] and st["s"] == 0, st)
            ok("Open in 3D is lower on the page", await p.locator('.dk-scrow [data-go^="scene="]:visible').count() >= 1)
            ok("the row Card links to the card", st["link"] == ["card=E06.01.02"] and await ev("STR.planned") not in st["row"], st)
            b = p.locator('.dk-acts [data-go="card=E06.01.02"]:visible'); await b.scroll_into_view_if_needed(); await p.wait_for_timeout(200); y0 = await ev("scrollY")
            await b.click(); await p.wait_for_function("window.LN_READY==='card=E06.01.02'&&ROUTE.name==='card'")
            ok("one tap opens the card", await ev("ROUTE.raw") == "card=E06.01.02")
            # G-Eng r1: the sheet of a concept over its own card has no Open card (it would lead nowhere); another concept's sheet has one
            sh = "({k:$('#gnSh')&&$('#gnSh').open?$('#gnSh').dataset.k:'',card:[...document.querySelectorAll('#gnB [data-go^=\"card=\"]')].filter(e=>e.getClientRects().length).map(e=>e.dataset.go),here:$('#gnB').innerText.split(STR.gn.hereNow).length-1})"
            await ev("gnOpen('concept','E06.01.01',$('#gnPill'))"); await p.wait_for_function("!!$('#gnB .dk-acts')"); s1 = await ev(sh)
            await ev("gnOpen('concept','E06.01.02',$('#gnPill'))"); await p.wait_for_function("$('#gnB .dk-acts')&&$('#gnB .dk-acts').dataset.id==='E06.01.02'"); s2 = await ev(sh)
            ok("a concept sheet over a card: Open card for another card, You are here for this one", s1["k"] == s2["k"] == "concept" and set(s1["card"]) == {"card=E06.01.01"} and not s1["here"] and not s2["card"] and s2["here"] == 2, [s1, s2])
            for _ in range(2):   # each sheet is one step back: wait for the step, never for a fixed time
                n = await ev("HIST.n"); await p.go_back(); await p.wait_for_function("n=>HIST.n===n-1&&!HIST.busy", arg=n)
            await p.wait_for_function("!GN.open&&!$('#gnSh').open&&ROUTE.raw==='card=E06.01.02'")
            await p.go_back(); await p.wait_for_function("ROUTE.raw==='concept=E06.01.02'&&!!$v('.dk-acts .btn')&&!HIST.busy"); await p.wait_for_timeout(500); back = await ev(page_js)
            ok("Back returns to the concept, same place, button still there", back["top"] == want and abs(back["s"] - y0) < 3, [y0, back])
            await p.go_back(); await p.wait_for_function("ROUTE.name==='map'"); await p.wait_for_timeout(300)   # desktop: leaving the map for a card clears the search (07-dshell.js)
            ok("Back again returns to the map" + (", to the search results" if touch else ""), not touch or await ev("BM.q") == "neural tube" and await p.locator('#view [data-go="concept=E06.01.02"]:visible').count() >= 1, await ev("[ROUTE.raw,BM.q]"))
            none = await ev("(MAPD.C.find(o=>o.ch==='E18'&&!dCardOf(o.id))||MAPD.C.find(o=>!dCardOf(o.id))||{}).id||''")   # the day every concept has a card, this part has nothing to test
            if none:
                await find(none, none); await p.wait_for_timeout(300); st = await ev(page_js)
                ok("a concept without a card: no Open card, and it says so", "card" not in st["top"] and not st["link"] and st["row"] == await ev("STR.planned") and st["says"].startswith(await ev("STR.dk.noCard") if touch else ""), [none, st])
            # the card list arrives late: nothing moves, the focus stays; then it fails once
            hold, mode = asyncio.Event(), {"m": "hold"}
            async def index(route, *_):
                if mode["m"] == "fail" and "cards" in route.request.url:
                    return await route.abort()
                await hold.wait(); await route.continue_()
            await ctx.route("**/cards/index.json*", index); await ctx.route("**/scenes/index.json*", index)
            await p.goto("about:blank"); await p.goto(f"{base}?debug=0#concept=E06.01.02"); await p.wait_for_function("window.BOOTED&&!!$('.dk-acts')"); await p.wait_for_timeout(500)
            await ev("$('#cpT').focus({preventScroll:true})"); a = await ev(page_js); hold.set(); await p.wait_for_function("!!$v('.dk-acts [data-go^=\"card=\"]')&&!!$v('.dk-scrow [data-go]')"); await p.wait_for_timeout(200); c = await ev(page_js)
            ok("a late card list: the button arrives, focus and scroll stay", "card" not in a["top"] and c["top"] == want and c["f"] == "cpT" and a["s"] == c["s"], [a, c])
            if touch:
                ok("a late card list moves nothing", abs(a["y"] - c["y"]) <= 1, [a["y"], c["y"]])
            mode["m"] = "fail"; await p.goto("about:blank"); await p.goto(f"{base}?debug=0#concept=E06.01.02"); await p.wait_for_function("window.BOOTED&&!!$('.dk-cardrow')&&!!LN.err"); await p.wait_for_timeout(300); st = await ev(page_js)
            ok("a card list that fails: says so, never planned", st["row"] == await ev("STR.dk.cardErr") and "card" not in st["top"], st)
            mode["m"] = "ok"; await ev("go('concept=E06.01.04')"); await p.wait_for_function("ROUTE.raw==='concept=E06.01.04'&&!!$v('.dk-acts [data-go=\"card=E06.01.04\"]')")
            
            try: await p.wait_for_function("($('#dkSay')||{}).textContent===STR.dk.openCard", timeout=8000)   # spoken after a pause (deskSay)
            except Exception: pass
            ok("the next concept loads it, and it is spoken", await ev("!LN.err&&$('#dkSay').textContent===STR.dk.openCard"), await ev("$('#dkSay').textContent")); ok("no page error", not errs, errs)
            await ctx.close()

    await asyncio.gather(*[view(*v) for v in sizes or OC_SIZES])


async def nav_scene(browser, base, report, views=None):
    """GAN on the 3D page: tap, drag and double tap; the day, Play and the page under a sheet stay as they were; the pill keeps the focus and every press;
    Forward into a sheet while a question is open tells nothing; the index can fail and be tried again."""
    report.setdefault("flows", []); gate = asyncio.Semaphore(2)

    async def view(w, h, touch):
        def ok(name, cond, info=""):
            report["flows"].append({"flow": f"GAN {name} ({w}x{h})", "ok": bool(cond), "seen": str(info)[:400]})
        async with gate:
            ctx = await browser.new_context(viewport={"width": w, "height": h}, screen={"width": w, "height": 640 if (w, h) == (1024, 553) else h}, has_touch=touch, is_mobile=touch)
            p = await ctx.new_page(); p.set_default_timeout(20000); ev = p.evaluate; fail = {"on": False}
            async def index(route): await (route.abort() if fail["on"] else route.continue_())
            await ctx.route("**/structure-index.json*", index)
            sheet = "($('#gnSh')&&$('#gnSh').open?$('#gnSh').dataset.k:'')"
            esc = lambda: p.keyboard.press("Escape")
            await p.goto(f"{base}?test=1&debug=0#scene=sc-E05.02.01&day=17"); await p.wait_for_function("ROUTE.name==='scene'&&!!SC.eng&&!!$v('#gnPill')&&!!GI.d&&document.querySelectorAll('#vwLbls .vw-lb').length>0"); await p.wait_for_timeout(900)
            # a tap on a part opens its sheet; a drag and a double tap do not
            at = await ev("""(()=>{const s=SC.canvas.getBoundingClientRect();
              for(let y=s.top+20;y<Math.min(s.bottom,innerHeight)-20;y+=12)for(let x=s.left+20;x<s.right-20;x+=12)if(document.elementFromPoint(x,y)===SC.canvas&&gnAt(x,y).length)return [x,y];return null;})()""")
            await (p.touchscreen.tap(*at) if touch else p.mouse.click(*at)); await p.wait_for_timeout(900); k = await ev(sheet)
            ok("a tap on a part opens its sheet", k in ("st", "pick"), [at, k]); await esc(); await p.wait_for_timeout(500)
            if touch:
                await p.touchscreen.tap(*at); await p.touchscreen.tap(*at)
            else:
                await p.mouse.dblclick(*at)
            await p.wait_for_timeout(900); a = await ev(sheet)
            await p.mouse.move(*at); await p.mouse.down(); await p.mouse.move(at[0] + 40, at[1] + 10, steps=4); await p.mouse.up(); await p.wait_for_timeout(700); b = await ev(sheet)
            ok("a double tap and a drag open nothing", not a and not b, [a, b])
            # the day moved, then a sheet: Esc keeps the same page, day and focus
            await ev("(()=>{scDay(18);$('#vwStage').dataset.mark='1';return 0})()"); await p.wait_for_timeout(300); await p.locator(".gn-dock:visible").first.click(); await p.wait_for_timeout(500); k = await ev(sheet); await esc(); await p.wait_for_timeout(500)
            st = await ev("[$('#vwStage').dataset.mark,SC.st['sc-E05.02.01'].day,document.activeElement.dataset.gn||'']")
            ok("after the day moved, a closed sheet leaves the page as it was", k == "scene" and st == ["1", 18, "scene"], [k, st])
            # Play stops under a sheet; the pill is one button all the while
            await ev("(()=>{scDay(17);window.PILL0=$('#gnPill');scPlay();return 0})()"); await p.wait_for_timeout(700); same = await ev("[$('#gnPill')===PILL0,SC.st['sc-E05.02.01'].day>17]")
            await p.click("#gnPill"); await p.wait_for_timeout(300); d0 = await ev("SC.st['sc-E05.02.01'].day"); await p.wait_for_timeout(500); d1 = await ev("SC.st['sc-E05.02.01'].day"); k = await ev(sheet); await esc(); await p.wait_for_timeout(500)
            fin = await ev("[SC.st['sc-E05.02.01'].day,document.activeElement.id]")
            ok("Play stops under a sheet, the day stays, the pill takes the press and gets the focus back", same == [True, True] and k == "trail" and d0 == d1 and fin == [d0, "gnPill"], [same, k, d0, d1, fin])
            # the index fails, then loads
            fail["on"] = True; await ev("(()=>{GI.d=null;GI.p=null;gnOpen('st','st.notochord',$('#gnPill'));return 0})()"); await p.wait_for_function("!!$v('#gnB [data-gnretry]')"); fail["on"] = False
            await p.click("#gnB [data-gnretry]"); await p.wait_for_function("!!GI.d&&!!$v('#gnB [data-go]')"); ok("the list of parts could not load: it says so, and trying again works", True); await esc(); await p.wait_for_timeout(400)
            # Forward into an old sheet while a question is open
            await ev("go('card=E05.02.01')"); await p.wait_for_function("window.LN_READY==='card=E05.02.01'&&!!$v('#lnCheck [data-ln=start]')"); await p.wait_for_timeout(300)
            await ev("gnOpen('st','st.notochord',$('#gnPill'))"); await p.wait_for_timeout(300); await esc(); await p.wait_for_timeout(500); await p.locator("#lnCheck [data-ln=start]:visible").first.click(); await p.wait_for_timeout(400)
            for _ in range(20):
                if await ev("!$('#gnPill .gn-pd')"): break
                await p.wait_for_timeout(150)
            ok("no day in the pill during a Check", await ev("!$('#gnPill .gn-pd')"), await ev("$('#gnPill').innerText"))
            await ev("history.forward()"); await p.wait_for_timeout(700); q = await ev("[lnRun('E05.02.01'),$('#gnT').innerText,$('#gnB').innerText===STR.gn.inCheck]")
            ok("Forward into a sheet while a question is open tells nothing", q[0] and "Noto" not in q[1] and q[2], q)
            # over a card's 3D: the picture keeps its shape after a close, and Back from a jump makes room again
            await ev("go('card=E06.01.01')"); await p.wait_for_function("window.LN_READY==='card=E06.01.01'"); await ev("go('card=E05.02.01')"); await p.wait_for_function("window.LN_READY==='card=E05.02.01'&&SC.ready&&!!$v('#vwStage canvas')")
            await ev("$('#vwStage').scrollIntoView({block:'center'})"); await p.wait_for_timeout(500); y0 = await ev("Math.round(scrollY)"); dock = "(()=>{const d=$('#vwCtl');return d?[d.offsetHeight,$('#vwStage').style.getPropertyValue('--ctl-b')]:null})()"; d0 = await ev(dock)
            shape = "(()=>{const c=SC.canvas,s=c.getBoundingClientRect();return Math.abs(c.width/c.height-s.width/s.height)<.03})()"
            over = "(()=>{const s=$v('#vwStage').getBoundingClientRect(),d=$('#gnSh').getBoundingClientRect();return Math.round(100*Math.max(0,Math.min(s.right,d.right)-Math.max(s.left,d.left))*Math.max(0,Math.min(s.bottom,d.bottom)-Math.max(s.top,d.top))/s.width/s.height)})()"
            await ev("gnOpen('scene','',$('#gnPill'))"); await p.wait_for_timeout(700); a = [await ev(shape), await ev(over)]; await esc(); await p.wait_for_timeout(700); b = [await ev(shape), await ev("Math.round(scrollY)") - y0, await ev(dock) == d0]
            ok("a sheet over a card's 3D: the model is whole, then as it was", a[0] and a[1] < 5 and b[0] and abs(b[1]) < 3 and b[2], [a, b, d0])
            await ev("gnOpen('scene','',$('#gnPill'))"); await p.wait_for_timeout(500); await ev("go('card=E06.01.01')"); await p.wait_for_function("ROUTE.raw==='card=E06.01.01'&&window.LN_READY==='card=E06.01.01'"); await ev("goBack()")
            await p.wait_for_function("ROUTE.raw==='card=E05.02.01'&&SC.ready&&!!$('#gnSh').open&&!!$v('#vwStage canvas')"); await p.wait_for_timeout(1500); a = [await ev(shape), await ev(over)]
            ok("Back to a sheet over a card's 3D makes room again", a[0] and a[1] < 5, a)
            # a saved view opens whole, survives a reload, and coming Back keeps what the reader did since
            V = "scene=sc-E06.01.02&day=20&az=-90&el=86&cut=x,0,0.02&hide=endoderm"
            now = "(()=>{const s=SC.eng.state();return [s.day,Math.round(s.az),Math.round(s.el),s.cut.on,s.cut.axis,s.cut.slab_mm,s.layersOn.endoderm]})()"; there = "ROUTE.id==='sc-E06.01.02'&&SC.cur==='sc-E06.01.02'&&SC.ready&&!!$v('#vwStage canvas')"
            await ev(f"go('{V}')"); await p.wait_for_function(there); await p.wait_for_timeout(400); a = await ev(now); link = await ev("scCamHash()"); fits = await ev("(()=>{const P=SC.eng.outline(),s=$v('#vwStage').getBoundingClientRect(),c=$v('#vwCtl'),y=P.map(q=>q.y),x=P.map(q=>q.x);return Math.min(...y)>=0&&Math.min(...x)>=0&&Math.max(...x)<=s.width&&Math.max(...y)<=(c?c.getBoundingClientRect().top-s.top:s.height)+2})()"); addr = await ev("location.hash.slice(1)")
            await ev("SC.eng.view(30,10);scSave();go('today')"); await p.wait_for_function("ROUTE.name==='today'"); await ev("goBack()"); await p.wait_for_function(there); await p.wait_for_timeout(400); b = await ev(now)
            await ev("go('card=E06.01.02')"); await p.wait_for_function("window.LN_READY==='card=E06.01.02'"); await ev("$('#lnVw')?.scrollIntoView({block:'center'})"); await p.wait_for_function("SC.cur==='sc-E06.01.02'&&SC.ready&&!!$v('#vwStage canvas')"); await p.wait_for_timeout(300); d = await ev(now)
            await ev("goBack()"); await p.wait_for_function(there); await p.wait_for_timeout(400); e = await ev(now)
            ok("a link's cut and layers stay out of the card's Try it, and come back with Back", d[5] != 0.02 and d[6] is not False and e[1:3] == [30, 10] and e[5:] == [0.02, False], [d, e])
            await p.reload(); await p.wait_for_function("typeof SC!=='undefined'&&" + there); await p.wait_for_timeout(400); c = await ev(now); want = [20, -90, 86, True, "x", 0.02, False]
            ok("a saved 3D view opens with its day, angle, cut, thickness and layers", a == want and addr == V and link == V, [a, addr, link])
            side = []
            for u in ("scene=sc-E00.01.02&day=18&az=-90&el=60&cut=x,0.6,0.02", "scene=sc-E00.01.02&day=18&az=-90&el=60&cut=x,0.2", "scene=sc-E05.02.01&day=17&az=-90&el=70&cut=x,0.3"):
                await ev(f"go('{u}')"); await p.wait_for_function(f"ROUTE.id==='{u[6:18]}'&&SC.cur===ROUTE.id&&SC.ready&&!!$v('#vwStage canvas')"); await p.wait_for_timeout(500)
                side.append(await ev("(()=>{const x=SC.eng.outline().map(q=>q.x),W=$v('#vwStage').clientWidth;return [Math.round(100*Math.min(...x)/W),Math.round(100*Math.max(...x)/W)]})()"))
            await ev("go('scene=sc-E00.01.02&day=18')"); await p.wait_for_function("ROUTE.raw.startsWith('scene=sc-E00.01.02&day=18')&&!ROUTE.cam&&SC.cur===ROUTE.id&&SC.ready&&!!$v('#vwStage canvas')"); await p.wait_for_timeout(500)
            chip = "!!$v('#vwReset')&&!$('#vwReset').classList.contains('hidden')"; c0 = await ev(chip); await ev("SC.eng.setCut({axis:'x',at:0.2,on:true});scSave();scOverlay()"); await p.wait_for_timeout(500)
            ok("a cut made by hand does not call for Reset view", not c0 and not await ev(chip), [c0, await ev("[scZoom0(scCur()),SC.eng.state().zoom]")])
            await ev("go('scene=sc-E00.01.04&day=16')"); await p.wait_for_function("ROUTE.id==='sc-E00.01.04'&&SC.cur===ROUTE.id&&SC.ready&&!!$v('#vwStage canvas')"); await p.wait_for_timeout(500)
            late = await ev("(async()=>{const s=$v('#vwStage'),h=s.clientHeight,m=()=>{const P=SC.eng.outline(),f=k=>Math.max(...P.map(q=>q[k]))-Math.min(...P.map(q=>q[k]));return Math.max(f('x')/s.clientWidth,f('y')/s.clientHeight)},a=m();s.style.alignSelf='start';s.style.height=Math.round(h*0.7)+'px';scFit(scCur());await new Promise(r=>setTimeout(r,500));return [h,s.clientHeight,+a.toFixed(3),+m().toFixed(3)]})()")
            ok("a stage that shrinks as it is framed still shows the model at half its size or more", late[1] < late[0] and late[2] >= 0.5 and late[3] >= 0.5, late)   # CI, v65: framed for 441 px, shown on 369 px
            ok("a saved view without a zoom fits the free part of the stage", fits)
            ok("a view with a cut to one side stays on the stage", all(s[0] >= 0 and s[1] <= 100 for s in side), side)
            ok("Back keeps the reader's own angle; a reload gives the saved view again", b[1:3] == [30, 10] and c == want, [b, c])
            await ctx.close()

    await asyncio.gather(*[view(*v) for v in views or [(390, 844, True), (1024, 553, True), (1440, 900, False)]])


async def look_flows(browser, base, report, preview):
    """LAT (RULES C13 "Look and act together"): the visual and the controls being used stay on screen together — card drills, every tab of the full viewer, its sheet.
    layoutAudit() does the measuring (look-apart, pin-hidden); the debug box is on, so it can't cover a pin either. Light + dark, 100 / 125 / 200 % text."""
    report.setdefault("flows", []); gate = asyncio.Semaphore(3)
    def ok(name, cond, info=""):
        report["flows"].append({"flow": "LAT " + name, "ok": bool(cond), "seen": str(info)[:400]})
    AUD = "layoutAudit().filter(i=>['look-apart','pin-hidden'].includes(i.kind)).map(i=>i.what)"

    async def view(w, h, scr, text, theme):
        async with gate:
            touch, tag = w < 1300, f"{w}x{h} {text}% {theme}"
            ctx = await browser.new_context(viewport={"width": w, "height": h}, screen={"width": (scr or (w, h))[0], "height": (scr or (w, h))[1]}, has_touch=touch, is_mobile=touch, device_scale_factor=1, color_scheme=theme)
            await ctx.add_init_script(f"try{{localStorage.setItem('biostudio.theme','{theme}')}}catch(e){{}}")
            if FONT[0]:
                await ctx.add_init_script(FONT_JS % FONT[0])
            if text != 100:
                await ctx.add_init_script("document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='html{font-size:%d%%!important}';document.head.appendChild(s);});" % text)
            page = await ctx.new_page(); errs = []; page.on("pageerror", lambda e: errs.append(str(e)))
            try:
                for cid, i in LOOK_DRILLS:
                    await page.goto("about:blank"); await page.goto(f"{base}?test=1&debug=test#card={cid}")
                    await page.wait_for_function(f"window.LN_READY==='card={cid}' && window.VW_READY===true", timeout=45000)
                    live = await page.evaluate(f"(()=>{{const c=LN.open['{cid}'],k=LN.ck[c.id]=lnCkNew(c);k.i={i};lnPaint('check');return LN_LIVE.includes(c.checks[{i}].type);}})()")
                    await page.wait_for_function("window.VW_READY===true && !!SC.drill" if live else "(a=>a.length>0&&a.every(i=>i.complete&&i.naturalWidth>0))([...document.querySelectorAll('#lnCheck img[data-snap]')])", timeout=45000)
                    await page.wait_for_timeout(350)
                    seen = await page.evaluate(AUD)
                    pins = await page.evaluate("[...document.querySelectorAll('.vw-pin')].every(p=>!p.classList.contains('hidden'))")
                    ok(f"drill {cid} #{i + 1} at {tag}", not seen and pins and not errs, seen or errs or "a pin is not drawn")
                if text == 100:   # owner T24: a card's Try it fills its panel, and stays while the text scrolls (two columns)
                    for cid in LOOK_TRY:
                        await page.goto("about:blank"); await page.goto(f"{base}?test=1&debug=0#card={cid}")
                        await page.wait_for_function(f"window.LN_READY==='card={cid}' && window.VW_READY===true", timeout=45000); await page.wait_for_timeout(300)
                        t = await page.evaluate("(()=>{const r=document.querySelector('#vwStage').getBoundingClientRect(),P=SC.eng.outline(),f=k=>Math.max(...P.map(p=>p[k]))-Math.min(...P.map(p=>p[k]));return {w:+(f('x')/r.width).toFixed(2),h:+(f('y')/r.height).toFixed(2),stage:Math.round(r.height),want:r.height<CONFIG.viewer.fill.small?CONFIG.viewer.fit.min:CONFIG.viewer.fill.want,labels:SC.lbl.filter(i=>i.el&&!i.el.classList.contains('hidden')).length,two:lnTwoPane(),bad:layoutAudit().filter(i=>['label-on-model','stage-collide','frame-small'].includes(i.kind)).map(i=>i.what)}})()")
                        await page.evaluate("scrollTo(0,900)"); await page.wait_for_timeout(150); seen = await page.evaluate("lookSeen(document.querySelector('#vwStage'))")
                        ok(f"Try it {cid} fills its panel at {tag}", max(t["w"], t["h"]) >= t["want"] and t["labels"] > 0 and not t["bad"] and (not t["two"] or seen > .97), [t, seen])
                        # CPA: a resize moves the labels in the same step as the model, also while the next frame is late (red on CI three times: labels stood where the bigger stage had them)
                        SYNC = "(()=>{const r=document.querySelector('#vwCv').getBoundingClientRect(),q=SC.eng.size();return Math.abs(q[0]-r.width)<2.5&&Math.abs(q[1]-r.height)<2.5;})()"   # the engine has the picture area's size (2.5: the stage's border; the steps are 32 px and more)
                        await page.evaluate("scrollTo(0,0)"); late = []
                        for dw, dh in ((0, 32), (14, 32), (30, 40)):
                            was = await page.evaluate("([dw,dh])=>{const s=document.querySelector('#vwStage'),r=s.getBoundingClientRect(),p=(k,v)=>s.style.setProperty(k,v,'important');p('width',r.width+dw+'px');p('height',r.height+dh+'px');p('min-height','0');p('max-width','none');p('max-height','none');return s.getBoundingClientRect().height-r.height;}", [dw, dh]); await page.wait_for_function(SYNC, timeout=20000); await page.wait_for_timeout(200)
                            await page.evaluate("(()=>{const o=window.requestAnimationFrame,q=[];window.lateQ=q;window.requestAnimationFrame=f=>q.push(f);window.lateGo=()=>{window.requestAnimationFrame=o;q.forEach(f=>o(f));};['width','height','min-height','max-width','max-height'].forEach(k=>document.querySelector('#vwStage').style.removeProperty(k));})()"); await page.wait_for_function(SYNC, timeout=20000)
                            late += await page.evaluate("layoutAudit().filter(i=>['label-on-model','stage-collide'].includes(i.kind)).map(i=>i.what)")
                            if abs(was - dh) > 1 or not await page.evaluate("lateQ.some(f=>f.name==='frame')"): late.append(f'the test did not resize the stage or hold a frame: {was}')
                            await page.evaluate("lateGo()"); await page.wait_for_timeout(100)
                        ok(f"Try it {cid} labels follow a resize before the next frame at {tag}", not late, late[:4])
                await page.goto("about:blank"); await page.goto(f"{base}?test=1&debug=0#scene=sc-E07.01.01")
                await page.wait_for_function("window.VW_READY===true", timeout=45000); await page.wait_for_timeout(250)
                await page.evaluate("scSheet(true)"); await page.wait_for_timeout(200)
                for tab in ("layers", "cut", "view", "about"):
                    await page.evaluate(f"document.querySelector('[data-vw=tab][data-t={tab}]').click()"); await page.wait_for_timeout(120)
                    seen = await page.evaluate(AUD)
                    ok(f"viewer {tab} at {tag}", not seen and not errs, seen or errs)
                if theme == "light":   # 2.4.11 (G-A11y): Tab and Shift+Tab through the controls never put focus under the docked day row or the header
                    hid = set()
                    for tab in ("layers", "view", "about"):
                        await page.evaluate("t=>{if(!scOpen())scSheet(true);const b=document.querySelector('[data-vw=tab][data-t='+t+']');b.click();b.focus();}", tab)
                        for key in ["Tab"] * 24 + ["Shift+Tab"] * 24:
                            await page.keyboard.press(key)
                            r = await page.evaluate("(()=>{const a=document.activeElement;if(!a||!a.closest('.vw-panel')||a.matches('.vw-sec'))return '';const r=a.getBoundingClientRect(),x=Math.min(innerWidth-1,Math.max(0,r.left+r.width/2)),ok=[.2,.5,.8].some(k=>{const e=document.elementFromPoint(x,r.top+r.height*k);return !!e&&!e.closest('header.top')&&(!e.closest('.vw-day')||!!a.closest('.vw-day'));});return ok?'':(a.getAttribute('aria-label')||a.textContent).trim().slice(0,30);})()")
                            if r: hid.add(f"{tab} {key}: {r}")
                    ok(f"viewer focus never hidden at {tag}", not hid, sorted(hid)[:6])
                if h > w and text == 100 and theme == "light":   # the sheet: drag part way = that height, drag down = folded, tap = open; the stage takes the rest and nothing runs under the bar
                    ST = "({s:Math.round(document.querySelector('#vwStage').offsetHeight),p:Math.round(document.querySelector('.vw-panel').offsetHeight),fold:!scOpen()})"
                    async def drag(dy):
                        b = await page.locator("#vwGrip").bounding_box(); x, y = b["x"] + b["width"] / 3, b["y"] + 14
                        await page.mouse.move(x, y); await page.mouse.down()
                        for k in range(1, 7): await page.mouse.move(x, y + dy * k / 6)
                        await page.mouse.up(); await page.wait_for_timeout(200)
                        return await page.evaluate(ST)
                    await page.evaluate("scSheet(true)"); await page.wait_for_timeout(200); a0 = await page.evaluate(ST); a1 = await drag(round(a0["p"] * .25)); a2 = await drag(round(a1["p"] * .7)); await page.evaluate("document.querySelector('#vw .vw-set').click()"); await page.wait_for_timeout(200); a3 = await page.evaluate(ST)
                    ok(f"sheet drags, closes and opens at {w}x{h}", not a1["fold"] and a1["p"] < a0["p"] and a1["s"] > a0["s"] and a2["fold"] and a2["s"] > a1["s"] and not a3["fold"] and abs(a3["p"] - a0["p"]) <= 2, [a0, a1, a2, a3])
            except Exception as e:
                ok(f"stopped at {tag}", False, f"{type(e).__name__}: {e}")
            await ctx.close()
    async def split():   # a very short window (split screen): the pinned block lets go before it can cover the answers (G-Eng)
        async with gate:
            ctx = await browser.new_context(viewport={"width": 390, "height": 420}, screen={"width": 390, "height": 844}, has_touch=True, is_mobile=True, device_scale_factor=1); page = await ctx.new_page()
            try:
                await page.goto(f"{base}?test=1&debug=0#card=E06.01.03"); await page.wait_for_function("window.LN_READY==='card=E06.01.03' && window.VW_READY===true", timeout=45000)
                await page.evaluate("(()=>{const c=LN.open['E06.01.03'],k=LN.ck[c.id]=lnCkNew(c);k.i=4;lnPaint('check');})()"); await page.wait_for_function("window.VW_READY===true && !!SC.drill", timeout=45000); await page.wait_for_timeout(350)
                free = await page.evaluate("(()=>{const b=document.querySelector('#lnCheck [data-ln=rcheck]');b.focus();b.scrollIntoView({block:'nearest'});const r=b.getBoundingClientRect(),e=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);return !!e&&b.contains(e);})()")
                ok("a short split window: Check my view is not covered at 390x420", free)
            except Exception as e:
                ok("stopped at 390x420", False, f"{type(e).__name__}: {e}")
            await ctx.close()
    await split()
    await asyncio.gather(*(view(w, h, s, t, th) for w, h, s in LOOK_SIZES for t in ([100] if preview else [100, 125, 200]) for th in (["light"] if preview else ["light", "dark"])))


TIP_VIEWS = [(360, 640, True, x, th) for x in (100, 125, 150, 200) for th in ("light", "dark")] + [(w, h, True, x, "light") for w, h in ((640, 360), (390, 844)) for x in (100, 125, 200)] + [(820, 1180, True, 100, "light"), (1440, 900, False, 100, "light")]   # EDIT


async def tip_flows(browser, base, report):
    """TIP: the first 3D scene shows a one-time tip. This WAITS for the tip (or for its giving up for want of room), then runs the page audit with the settings sheet shut, open and shut again:
    it covers nothing at 100, 125, 150 and 200 % text. Where there is room it does show, and a tip that gave up does not count as shown."""
    report.setdefault("flows", []); gate = asyncio.Semaphore(3)

    async def view(w, h, touch, text, theme):
        tag = f"{w}x{h} {text}% {theme}"
        def ok(name, cond, info=""):
            report["flows"].append({"flow": f"TIP {name} ({tag})", "ok": bool(cond), "seen": str(info)[:400]})
        async with gate:
            ctx = await browser.new_context(viewport={"width": w, "height": h}, has_touch=touch, is_mobile=touch, color_scheme=theme)
            await ctx.add_init_script(f"try{{localStorage.setItem('biostudio.theme','{theme}')}}catch(e){{}}")
            if text != 100:
                await ctx.add_init_script("document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='html{font-size:%d%%!important}';document.head.appendChild(s);});" % text)
            await ctx.add_init_script("document.addEventListener('DOMContentLoaded',()=>{CONFIG.nav2.tipShowMs=60000})")   # the tip stays for the whole look, also when the 3D engine loads slowly; its wait and its fit are the real ones
            p = await ctx.new_page(); errs = []; p.on("pageerror", lambda e: errs.append(str(e)))
            try:
                await p.goto(f"{base}?test=1&debug=0#scene=sc-E08.04.02"); await p.wait_for_function("window.VW_READY===true", timeout=60000)
                await p.wait_for_function("!!document.querySelector('#gnTip')||GN.tipGone===true", timeout=20000)
                seen = {"shown": await p.evaluate("!!document.querySelector('#gnTip')")}
                for name, open_ in (("shut", False), ("open", True), ("shut again", False)):
                    await p.evaluate("o=>scSheet(o)", open_); await p.wait_for_timeout(300)
                    r = await p.evaluate("""()=>{const t=document.querySelector('#gnTip'),q=t&&t.getBoundingClientRect(),o=[];
                      if(q)for(const s of ['#vwStamp','#vwDisc','#vwGiz','#vwReset','#vwScale','#vwCtl .vw-bar','#vwCtl .vw-chips','#vwCtl .vw-dfold','.vw-sheet']){const e=[...document.querySelectorAll(s)].find(x=>x.getClientRects().length);if(!e)continue;const b=e.getBoundingClientRect();if(q.left<b.right-1&&q.right>b.left+1&&q.top<b.bottom-1&&q.bottom>b.top+1)o.push(s);}
                      return {tip:t&&t.textContent,over:o,audit:layoutAudit().map(i=>i.kind+': '+i.what)}}""")
                    ok(f"is there or gave up, sheet {name}", r["tip"] or await p.evaluate("GN.tipGone===true"), r["tip"])
                    ok(f"covers nothing, sheet {name}", not r["over"] and not r["audit"] and not errs, [r, errs])
                if text == 100 and h > 360:
                    ok("shows where there is room", seen["shown"], seen)
                if (w, h, text) == (390, 844, 100):   # the short wording and the giving up, forced by laying the notes button over the tip: does not depend on the fonts
                    block = "(all)=>{const t=document.querySelector('#gnTip').getBoundingClientRect(),d=document.querySelector('#vwDisc');d.style.cssText=`position:fixed!important;left:${t.left-8}px!important;top:${t.top}px!important;width:${all?t.width+400:12}px!important;height:${t.height}px!important;max-width:none!important`;gnTipFit();const n=document.querySelector('#gnTip');return n&&n.textContent===STR.gn.tipShort?'short':n?'full':'gone';}"
                    ok("no room for the sentence: the short one", (s := await p.evaluate(block, False)) == "short", s)
                    ok("no room at all: the tip goes", (s := await p.evaluate(block, True)) == "gone", s)
                if not seen["shown"]:
                    ok("gave up for want of room: does not count as shown", await p.evaluate("!state.settings.tapTip"))
            except Exception as e:
                ok("stopped", False, f"{type(e).__name__}: {e}")
            await ctx.close()
    await asyncio.gather(*[view(*v) for v in TIP_VIEWS])


DOCK_KINDS = ["dock-away", "ctrl-trapped", "sheet-over", "dock-tap", "dock-over", "dock-first", "check-cover", "look-apart", "tap-small", "ctrl-overlap", "stage-collide", "page-wider"]
DOCK_SIZES = LOOK_SIZES + [(1366, 650, None), (740, 360, None), (640, 937, (640, 1024)), (1180, 820, None), (768, 1024, None), (1000, 1200, None)]   # EDIT (FVC): each class in portrait and landscape; 1000×1200 = a tall laptop window


async def dock_flows(browser, base, report, out, preview):
    """FVC (RULES C13, D-168): the floating dock, its layer chips and the settings sheet — in a scene, a card's Try it and a running Check, on every class, both ways round,
    100 / 125 / 200 % text, light + dark. Taps, press-and-hold, mouse, keyboard, fold kept on the device, reduced motion; none of it on a board or in the player."""
    report.setdefault("flows", []); gate = asyncio.Semaphore(3)
    def ok(name, cond, info=""):
        report["flows"].append({"flow": "FVC " + name, "ok": bool(cond), "seen": str(info)[:400]})
    AUD = f"layoutAudit().filter(i=>{json.dumps(DOCK_KINDS)}.includes(i.kind)).map(i=>i.kind+': '+i.what)"
    LV = "id=>{const s=SC.eng.state();return s.layersOn[id]===false?'hide':((s.opac||{})[id]??1)<1?'see':'solid'}"

    FIRST = """()=>{const st=document.querySelector('#vwStage'),H=document.documentElement.classList,p=[...document.querySelectorAll('.vw-ctl :is(.vw-chips,.vw-bar,.vw-dfold)')].filter(e=>e.getClientRects().length),y=document.scrollingElement.scrollTop,side=!['dev-p','dev-tp','d-stack'].some(c=>H.contains(c));
      const under=p.length?Math.round(Math.max(...p.map(e=>e.getBoundingClientRect().bottom))-innerHeight):999,s=st.getBoundingClientRect(),over=p.reduce((n,e)=>{const r=e.getBoundingClientRect();return n+r.width*r.height;},0)/(s.width*s.height),free=lookSeen(st)-over;
      st.scrollIntoView({block:'start',behavior:'instant'});const fit=p.length>0&&p.every(e=>lookSeen(e)>.98);scrollTo(0,y);return {side,y,under,free,fit,stage:Math.round(s.height),tb:getComputedStyle(document.documentElement).getPropertyValue('--tb-h')};}"""
    async def first(w, h, scr, text, mode):   # FVC2: a card just opened, not scrolled: dock and chips on the screen when sideways; in a running Check, Settings (left open in Try it) covers nothing
        async with gate:
            touch, tag = w < 1300 and w != 1000, f"{w}x{h} {text}% {mode}"; q = {"off": "test=0&debug=0", "on": "test=1&debug=0", "box": "test=1&debug=test", "box open": "test=1&debug=test"}[mode]
            ctx = await browser.new_context(viewport={"width": w, "height": h}, screen={"width": (scr or (w, h))[0], "height": (scr or (w, h))[1]}, has_touch=touch, is_mobile=touch, device_scale_factor=1)
            if text != 100:
                await ctx.add_init_script("document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='html{font-size:%d%%!important}';document.head.appendChild(s);});" % text)
            page = await ctx.new_page()
            try:
                await page.goto(f"{base}?{q}#card=E07.02.01"); await page.wait_for_function("window.LN_READY==='card=E07.02.01' && window.VW_READY===true", timeout=45000)
                if mode == "box open":
                    await page.click("#dbg")
                await page.wait_for_timeout(300)
                r = await page.evaluate(FIRST)
                if r["side"]:
                    ok(f"a card opens with its dock in view at {tag}", r["y"] == 0 and r["under"] <= 0 and r["free"] >= .5, r)
                elif mode != "box open":   # upright the text comes first; an unfolded debug box may take picture room there (SFB)
                    ok(f"a card opens upright: one scroll shows picture and dock at {tag}", r["fit"], r)
                if text == 100 and mode in ("off", "on"):
                    path = out / "shots" / f"dockfirst_{w}x{h}_{mode}.png"; path.parent.mkdir(parents=True, exist_ok=True); await page.screenshot(path=str(path)); report.setdefault("_extra", []).append(("Card just opened", f"{w}×{h} testing {mode}", str(path)))
                if mode in ("off", "on"):
                    await page.evaluate("scSheet(true)"); await page.wait_for_timeout(150); await page.evaluate("document.querySelector('[data-ln=start]').click()"); await page.wait_for_timeout(300)
                    c = await page.evaluate("({run:!!document.querySelector('.ln-card.ck-on'),n:[...document.querySelectorAll('.vw-sheet,.vw-set')].filter(e=>e.getClientRects().length).length,a:layoutAudit().filter(i=>i.kind==='check-cover').map(i=>i.what)})")
                    ok(f"Settings left open covers nothing in a Check at {tag}", c["run"] and c["n"] == 0 and not c["a"], c)
                if mode == "on" and text != 125:   # the same with a 3D question first (E07.02.02 q1, trace)
                    await page.evaluate("location.hash='#card=E07.02.02'"); await page.wait_for_function("window.LN_READY==='card=E07.02.02' && window.VW_READY===true", timeout=45000); await page.evaluate("scSheet(true)"); await page.wait_for_timeout(150)
                    await page.evaluate("document.querySelector('[data-ln=start]').click()"); await page.wait_for_function("SC.ready && !!SC.drill", timeout=45000); await page.wait_for_timeout(200)
                    c = await page.evaluate("({n:[...document.querySelectorAll('.vw-sheet,.vw-set')].filter(e=>e.getClientRects().length).length,a:layoutAudit().filter(i=>i.kind==='check-cover').map(i=>i.what)})")
                    ok(f"Settings left open covers nothing in a 3D question at {tag}", c["n"] == 0 and not c["a"], c)
            except Exception as e:
                ok(f"first open stopped at {tag}", False, f"{type(e).__name__}: {e}")
            await ctx.close()

    async def one(w, h, scr, text, theme):
        async with gate:
            touch, tag = w < 1300 and w != 1000, f"{w}x{h} {text}% {theme}"
            ctx = await browser.new_context(viewport={"width": w, "height": h}, screen={"width": (scr or (w, h))[0], "height": (scr or (w, h))[1]}, has_touch=touch, is_mobile=touch, device_scale_factor=1, color_scheme=theme, reduced_motion="reduce" if theme == "dark" else "no-preference")
            await ctx.add_init_script(f"try{{localStorage.setItem('biostudio.theme','{theme}')}}catch(e){{}}")
            if text != 100:
                await ctx.add_init_script("document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='html{font-size:%d%%!important}';document.head.appendChild(s);});" % text)
            page = await ctx.new_page(); errs = []; page.on("pageerror", lambda e: errs.append(str(e)))
            async def shot(name):
                if theme == "light" and text == 100:
                    path = out / "shots" / f"dock_{w}x{h}_{name}.png"; path.parent.mkdir(parents=True, exist_ok=True); await page.screenshot(path=str(path)); report.setdefault("_extra", []).append(("Floating controls", f"{w}×{h} {name}", str(path)))
            try:
                await page.goto(f"{base}?test=1&debug=test#scene=sc-E07.05.01"); await page.wait_for_function("window.VW_READY===true", timeout=45000); await page.wait_for_timeout(300)
                desk = await page.evaluate("DEV.cls==='dev-d'")
                for state in (False, True):
                    await page.evaluate("o=>scSheet(o)", state); await page.wait_for_timeout(250); seen = await page.evaluate(AUD); await shot("scene-sheet" if state else "scene")
                    ok(f"scene, sheet {'open' if state else 'closed'} at {tag}", not seen and not errs, seen or errs)
                if text != 200:
                    await page.goto("about:blank"); await page.goto(f"{base}?test=1&debug=test#card=E07.02.01"); await page.wait_for_function("window.LN_READY==='card=E07.02.01' && window.VW_READY===true", timeout=45000); await page.wait_for_timeout(300)
                    wide = await page.evaluate("(()=>{const c=document.documentElement.classList;return c.contains('d-stack')||c.contains('dev-p')||c.contains('dev-tp')?1:document.querySelector('#vwStage').clientWidth/document.querySelector('.ln-card').clientWidth})()")
                    ok(f"beside the text the picture keeps a third of the card at {tag}", wide >= .33, wide)
                    for state in (False, True):
                        await page.evaluate("o=>scSheet(o)", state); await page.wait_for_timeout(300); seen = await page.evaluate(AUD); await shot("card-sheet" if state else "card")
                        ok(f"Try it, sheet {'open' if state else 'closed'} at {tag}", not seen and not errs, seen or errs)
                if theme == "light" and text == 100:
                    await page.goto("about:blank"); await page.goto(f"{base}?test=1&debug=0#card=E07.03.01"); await page.wait_for_function("window.LN_READY==='card=E07.03.01' && window.VW_READY===true", timeout=45000)
                    await page.click("[data-ln=start]"); await page.wait_for_timeout(500)
                    run = await page.evaluate("[...document.querySelectorAll('.vw:not(.drill) :is(.vw-chip,.vw-set,.vw-sheet)')].filter(e=>e.getClientRects().length).length")
                    ok(f"a Check is running: no layer names on Try it at {tag}", run == 0, run)
                    await page.evaluate("(()=>{const c=LN.open['E07.03.01'],k=LN.ck[c.id]=lnCkNew(c);k.i=3;lnPaint('check');})()"); await page.wait_for_function("window.VW_READY===true && !!SC.drill", timeout=45000); await page.wait_for_timeout(350); await shot("check")
                    c = await page.evaluate("({t:[...document.querySelectorAll('.vw.drill [data-vw=chip]')].map(e=>e.textContent.trim()),dock:!!document.querySelector('.vw.drill .vw-ctl'),o:LN.open['E07.03.01'].checks[3].options})")
                    ok(f"Check: chips say no answer, nothing lies on the picture at {tag}", not c["dock"] and not [1 for x in c["t"] for o in c["o"] if o.lower() in x.lower()], c)
            except Exception as e:
                ok(f"stopped at {tag}", False, f"{type(e).__name__}: {e}")
            await ctx.close()

    async def acts():   # what each press does, on the owner's tablet, then by mouse and keyboard
        ctx = await browser.new_context(viewport={"width": 640, "height": 937}, screen={"width": 640, "height": 1024}, has_touch=True, is_mobile=True, device_scale_factor=1); page = await ctx.new_page()
        try:
            await page.goto(f"{base}?test=1&debug=0#scene=sc-E07.05.01"); await page.wait_for_function("window.VW_READY===true", timeout=45000); await page.wait_for_timeout(250)
            chip = page.locator(".vw-ctl .vw-chip:not([data-guide])").first; lid = await chip.get_attribute("data-l"); s0 = await page.evaluate(LV, lid)
            await chip.tap(); s1 = await page.evaluate(LV, lid); await chip.tap(); s2 = await page.evaluate(LV, lid)
            ok("tap a chip = hide, tap again = as before", s0 != "hide" and s1 == "hide" and s2 == s0, [s0, s1, s2])
            HOLD = "async([sel,ms,dx])=>{const b=document.querySelector(sel),r=b.getBoundingClientRect(),o={bubbles:true,cancelable:true,pointerId:7,pointerType:'touch',isPrimary:true,button:0,clientX:r.left+20,clientY:r.top+20};b.dispatchEvent(new PointerEvent('pointerdown',o));if(dx)b.dispatchEvent(new PointerEvent('pointermove',{...o,clientX:o.clientX+dx}));await new Promise(f=>setTimeout(f,ms));b.dispatchEvent(new MouseEvent('contextmenu',o));b.dispatchEvent(new PointerEvent('pointerup',o));b.click();}"
            sel = f".vw-ctl .vw-chip[data-l='{lid}']"
            await page.evaluate(HOLD, [sel, 600, 0]); h1 = await page.evaluate(LV, lid)
            ok("press and hold = see-through once, and the tap that ends it does nothing", (s0 == "solid" and h1 == "see") or (s0 == "see" and h1 == "solid"), [s0, h1])
            say = await page.evaluate("[...document.querySelectorAll('.vw-ctl .vw-chip.see .vw-cs')].every(e=>e.textContent.trim())"); ok("a see-through chip says so to a screen reader", say)
            await page.locator("#vw .vw-set").tap(); await page.wait_for_timeout(250); a = await page.evaluate("({o:scOpen(),st:lookSeen(document.querySelector('#vwStage')),sh:document.querySelector('#vwSheet').offsetHeight,all:document.querySelector('#vw').offsetHeight})")
            ok("Settings opens the lower half, the scene stays above it", a["o"] and a["st"] > .97 and a["sh"] <= a["all"] * .52, a)
            H = "document.querySelector('#vwSheet').offsetHeight"; z0 = await page.evaluate(H); await page.locator("#vw .vw-shs").tap(); await page.wait_for_timeout(200); z1 = await page.evaluate(H); await page.locator("#vw .vw-shs").tap(); await page.wait_for_timeout(200); z2 = await page.evaluate(H)
            ok("a tap makes the sheet taller, another shorter (no drag needed)", z1 > z0 + 40 and abs(z2 - z0) < 3, [z0, z1, z2])
            await page.focus("#vwDay"); await page.keyboard.press("Escape"); await page.wait_for_timeout(150); v = await page.evaluate("({o:scOpen(),f:document.activeElement.dataset.vw,h:location.hash})")
            ok("Esc on the day slider closes the sheet and keeps the focus in the viewer", not v["o"] and v["f"] == "sheet" and "sc-E07.05.01" in v["h"], v)
            await page.locator("#vw .vw-set").tap(); await page.wait_for_timeout(200)
            await page.locator("#vw .vw-shx").tap(); await page.wait_for_timeout(200); f = await page.evaluate("({o:scOpen(),f:document.activeElement.dataset.vw})"); ok("✕ closes it and focus goes back to Settings", not f["o"] and f["f"] == "sheet", f)
            await page.locator("#vw .vw-dfold").tap(); await page.wait_for_timeout(200); await page.reload(); await page.wait_for_function("window.VW_READY===true", timeout=45000)
            g = await page.evaluate("({c:document.querySelector('#vw').classList.contains('ctl-fold'),n:[...document.querySelectorAll('.vw-ctl :is(button,input)')].filter(e=>e.getClientRects().length).length,i:layoutAudit().length})")
            ok("the folded dock is one handle and stays folded on this device", g["c"] and g["n"] == 1 and not g["i"], g)
            for route, what in (("board=E06", "board"), ("lessons", "lessons")):
                await page.evaluate("h=>{location.hash=h}", route); await page.wait_for_timeout(600); n = await page.evaluate("document.querySelectorAll('.vw-ctl,.vw-chip').length"); ok(f"no dock on a {what} screen", n == 0, n)
            errs = []; page.on("pageerror", lambda e: errs.append(str(e)))
            await page.evaluate("Storage.prototype.setItem=()=>{throw new Error('blocked')};location.hash='#scene=sc-E07.05.01'"); await page.wait_for_function("!!document.querySelector('#vw .vw-dfold')&&SC.ready", timeout=45000); q = []
            for _ in range(2):
                await page.locator("#vw .vw-dfold").tap(); await page.wait_for_timeout(120); q.append(await page.evaluate("document.querySelector('#vw').classList.contains('ctl-fold')"))
            ok("the dock folds and unfolds where storage is blocked", q[0] != q[1], q)
            await page.evaluate("location.hash='#card=E06.02.02'"); await page.wait_for_function("window.LN_READY==='card=E06.02.02'&&SC.ready", timeout=45000); await page.evaluate("scDockFold(false);scSheet(true)"); await page.wait_for_timeout(250)
            await page.evaluate("location.hash='#cards'"); await page.wait_for_timeout(500); await page.evaluate("dispatchEvent(new Event('scroll'))"); await page.wait_for_timeout(250); ok("leaving a card with its settings open breaks nothing", not [x for x in errs if "blocked" not in x], errs)
            await page.evaluate("location.hash='#card=E06.02.02'"); await page.wait_for_function("window.LN_READY==='card=E06.02.02'&&SC.ready", timeout=45000); await page.evaluate("(()=>{const c=LN.open['E06.02.02'],k=LN.ck[c.id]=lnCkNew(c);k.i=3;lnPaint('check');})()"); await page.wait_for_function("SC.ready && !!SC.drill", timeout=45000); await page.wait_for_timeout(400)
            chip = page.locator(".vw.drill [data-vw=chip]").first; lid = await chip.get_attribute("data-l"); d0 = await page.evaluate(LV, lid); await page.locator(".vw.drill .vw-seem").tap(); await chip.tap(); d1 = await page.evaluate(LV, lid)
            ok("Check: See-through on, then a tap = see-through (no hold needed)", d0 != d1 and "hide" not in (d0, d1), [d0, d1])
        except Exception as e:
            ok("stopped on the tablet", False, f"{type(e).__name__}: {e}")
        await ctx.close()
        ctx = await browser.new_context(viewport={"width": 1440, "height": 900}); page = await ctx.new_page()
        try:
            await page.goto(f"{base}?test=1&debug=0#scene=sc-E07.05.01"); await page.wait_for_function("window.VW_READY===true", timeout=45000); await page.wait_for_timeout(250)
            chip = page.locator(".vw-ctl .vw-chip:not([data-guide])").first; lid = await chip.get_attribute("data-l"); s0 = await page.evaluate(LV, lid)
            await chip.focus(); await page.keyboard.press("s"); k1 = await page.evaluate(LV, lid); await page.keyboard.press("s"); await page.keyboard.press("Space"); k2 = await page.evaluate(LV, lid); await page.keyboard.press("Space"); k3 = await page.evaluate(LV, lid)
            ok("keyboard: S = see-through, Space = hide / show", k1 != s0 and k1 != "hide" and k2 == "hide" and k3 != "hide", [s0, k1, k2, k3])
            await chip.click(button="right"); m1 = await page.evaluate(LV, lid); ok("right-click = see-through", m1 != k3 and m1 != "hide", [k3, m1])
            await page.evaluate("scSheet(true)"); await page.focus("#vw .vw-tabs button"); await page.keyboard.press("Escape"); e = await page.evaluate("({o:scOpen(),h:location.hash,f:document.activeElement.dataset.vw})")
            ok("Esc closes the settings, not the page", not e["o"] and "sc-E07.05.01" in e["h"] and e["f"] == "sheet", e)
        except Exception as e:
            ok("stopped on the laptop", False, f"{type(e).__name__}: {e}")
        await ctx.close()
    async def answers():   # every 3D question of every card: no chip holds the right answer's words or a day
        ctx = await browser.new_context(viewport={"width": 1280, "height": 800}); page = await ctx.new_page()
        try:
            await page.goto(f"{base}?test=1&debug=0#scene=sc-E07.05.01"); await page.wait_for_function("window.VW_READY===true", timeout=45000); n = 0; bad = []
            for f in sorted((ROOT / "content/E/cards").glob("*.json")):
                c = json.loads(f.read_text(encoding="utf-8")); qs = [q for q in c.get("checks", []) if q["type"] in ("day", "rotate", "label", "trace")]
                if not qs or not c.get("scene"): continue
                got = await page.evaluate('''async([id,qs])=>{const S=SC.loaded[id]||(await scFile(id),SC.loaded[id]);return qs.map(q=>scChips(S,{type:q.type,home:lnShowState(S,q.show||{}),pins:(q.pins||[]).map((p,i)=>({...p,n:i+1}))}).map(c=>c.text))}''', [c["scene"]["id"], qs])
                for q, chips in zip(qs, got):
                    n += 1; a = q.get("answer"); right = [q["options"][p["answer"]] for p in q["pins"]] if q["type"] == "label" else [str(q["options"][a])] if isinstance(a, int) and q.get("options") and a < len(q["options"]) else []
                    bad += [f"{c['id']} {q['id']}: {t}" for t in chips if any(r.lower() in t.lower() or t.lower() in r.lower() for r in right) or (q["type"] == "day" and re.search(r"\b(day|week)s?\b", t, re.I))]
            ok(f"no chip gives an answer away ({n} questions)", n > 20 and not bad, bad or n)
        except Exception as e:
            ok("stopped at the answers", False, f"{type(e).__name__}: {e}")
        await ctx.close()
    await answers()
    await acts()
    await asyncio.gather(*(one(w, h, s, t, th) for w, h, s in DOCK_SIZES for t in ([100] if preview else [100, 125, 200]) for th in (["light"] if preview else ["light", "dark"])))
    await asyncio.gather(*(first(w, h, s, t, m) for w, h, s in DOCK_SIZES for t, m in ([(100, "on")] if preview else [(t, m) for t in (100, 125, 200) for m in ("off", "on")] + [(100, "box"), (100, "box open")] + ([(150, "off"), (150, "on")] if w >= 1300 else []))),
                         *([] if preview else [first(1920, 1080, None, 200, m) for m in ("off", "on")]))   # a wide laptop at 200 %: still two columns under a wrapped header


async def tbf_flows(browser, base, report):
    """TBF (D-113 (1), D-114 (1)+(8), D-115 (1); owner changes from the T17–T20 tablet run, 12 Dec 2026):
    1. the folded controls sheet stays folded across tablet portrait → landscape → portrait — also when the tablet reports the old
       (landscape) window size at the last resize of the turn back (the class must still settle to portrait);
    3. tablet portrait (dev-tp 640×1024) Mosaic = 3 across, tiles in book order (DOM and on screen), no empty cell before the last row,
       Cardiovascular (2×2) a 2×1 tile;
    4. a fact cite with no book section starts with its chip — never "[ · R…" — in both views."""
    report.setdefault("flows", [])
    def ok(name, cond, info=""):   # failed flows become issues at the end of run()
        report["flows"].append({"flow": "TBF " + name, "ok": bool(cond), "seen": str(info)[:300]})
    SHEET = "({cls:DEV.cls, fold:!scOpen(), k:!document.querySelector('#vw').classList.contains('open'), sb:getComputedStyle(document.querySelector('#vwP-'+SC.tab)).display, exp:document.querySelector('#vw [data-vw=sheet]').getAttribute('aria-expanded')})"
    # 1. fold kept across a turn
    ctx = await browser.new_context(viewport={"width": 640, "height": 1024}, screen={"width": 640, "height": 1024}, has_touch=True, is_mobile=True)
    page = await ctx.new_page()
    await page.goto(f"{base}?test=1&debug=0#scene=sc-E00.01.04&day=16")
    await page.wait_for_function("window.BOOTED && window.VW_READY===true && document.querySelector('#vw [data-vw=sheet]')", timeout=30000)
    await page.evaluate("scSheet(true)"); await page.wait_for_timeout(200); await page.tap("#vw .vw-set"); await page.wait_for_timeout(400)
    st0 = await page.evaluate(SHEET)
    await page.set_viewport_size({"width": 1024, "height": 640}); await page.wait_for_timeout(700)
    st1 = await page.evaluate(SHEET)
    await page.set_viewport_size({"width": 640, "height": 1024}); await page.wait_for_timeout(700)
    st2 = await page.evaluate(SHEET)
    folded = lambda st, cls: st["cls"] == cls and st["fold"] and st["k"] and st["exp"] == "false"
    ok("T17: a closed settings sheet stays closed, tablet portrait → landscape → portrait", folded(st0, "dev-tp") and folded(st1, "dev-tl") and folded(st2, "dev-tp"), [st0, st1, st2])
    # the turn back where the last resize still reads the landscape window (the size settles a moment later, with no resize of its own)
    await page.set_viewport_size({"width": 1024, "height": 640}); await page.wait_for_timeout(700)
    # (in-page timers, G-Eng r1: the size is restored 200 ms after the resize, after the 80 ms read and before the first settle re-read)
    await page.evaluate("""(()=>{const W=Object.getOwnPropertyDescriptor(window,'innerWidth'),H=Object.getOwnPropertyDescriptor(window,'innerHeight');Object.defineProperty(window,'innerWidth',{configurable:true,get:()=>1024});Object.defineProperty(window,'innerHeight',{configurable:true,get:()=>640});
      addEventListener('resize',()=>setTimeout(()=>{window.__mid=DEV.cls;Object.defineProperty(window,'innerWidth',W);Object.defineProperty(window,'innerHeight',H);},200),{once:true});})()""")
    await page.set_viewport_size({"width": 640, "height": 1024}); await page.wait_for_timeout(1600)
    st3 = await page.evaluate(SHEET); mid = await page.evaluate("window.__mid")
    ok("T17: the class settles to portrait after a turn whose last resize read the old size — sheet still folded", mid == "dev-tl" and folded(st3, "dev-tp"), dict(st3, before_settle=mid))
    await ctx.close()
    # 3. tablet portrait Mosaic: 3 across, book order, no hole before the last row; 2×2 → 2×1 (640 = the owner's tablet, 600 = a 7" tablet, G-Eng r1)
    for tw, th in [(640, 1024), (600, 960)]:
        ctx = await browser.new_context(viewport={"width": tw, "height": th}, screen={"width": tw, "height": th}, has_touch=True, is_mobile=True)
        page = await ctx.new_page()
        await page.goto(f"{base}?test=1&debug=0#map")
        await page.wait_for_function("window.BOOTED && MAPD && MAPD.M && document.querySelector('.mv-tile')", timeout=20000)
        m = await page.evaluate("""(()=>{const g=document.querySelector('.mv-mosaic'),t=[...g.querySelectorAll('.mv-tile')],cols=getComputedStyle(g).gridTemplateColumns.split(' ').length;
          const r=t.map(x=>{const b=x.getBoundingClientRect();return {id:(x.dataset.mvgo||'').split('pick=')[1],l:b.left,t:b.top,w:b.width,h:b.height,big:x.classList.contains('t-22')}});
          const vis=[...r].sort((a,b)=>Math.abs(a.t-b.t)>2?a.t-b.t:a.l-b.l).map(o=>o.id),col=(r[0]||{}).w||1;
          const rows={};r.forEach(o=>{const k=Math.round(o.t);rows[k]=(rows[k]||0)+Math.round(o.w/col);});const ks=Object.keys(rows).map(Number).sort((a,b)=>a-b);
          const one=r.find(o=>!o.big),big=r.find(o=>o.big);
          return {cls:DEV.cls,cols,dom:r.map(o=>o.id),vis,book:MAPD.M.chapters.map(c=>c.id),holes:ks.slice(0,-1).filter(k=>rows[k]<cols).map(k=>rows[k]),big:big&&one?{w:Math.round(big.w/one.w),h:Math.round(big.h/one.h)}:null}})()""")
        ok(f"T19: tablet portrait {tw}×{th} Mosaic 3 across, book order (DOM + screen), no empty cell before the last row, Cardiovascular 2×1",
           m["cls"] == "dev-tp" and m["cols"] == 3 and m["dom"] == m["book"] and m["vis"] == m["book"] and not m["holes"] and m["big"] == {"w": 2, "h": 1}, {k: m[k] for k in ("cls", "cols", "holes", "big")})
        await ctx.close()
    # 4. no stray " · " before the chips of a cite with no book section (E05.01.01 f9 = "· R05b, R05c"), Book + Research
    ctx = await browser.new_context(viewport={"width": 820, "height": 1180}, has_touch=True, is_mobile=True)
    page = await ctx.new_page()
    for view in ("book", "research"):
        await page.goto(f"{base}?test=1&debug=0#card=E05.01.01&facts={view}")
        await page.wait_for_function("window.LN_READY==='card=E05.01.01' && document.querySelector('.src-chip')", timeout=30000)
        c = await page.evaluate("[...document.querySelectorAll('#lnCard li > span.xs.mut')].map(s=>s.textContent.trim()).filter(t=>t.startsWith('['))")
        bad = [t for t in c if t.startswith("[ ·") or t.startswith("[·")]
        ok(f"T20: no cite starts with ' · ' ({view} view)", c and not bad and any(t.startswith("[R05b") for t in c), bad or c[:4])
    await ctx.close()


PACK_SIZES = [(390, 844, True), (844, 390, True), (820, 1180, True), (1180, 820, True), (1440, 900, False)]   # EDIT (CPA): one per class


async def pack_flows(browser, base, report):
    """CPA class packs (docs/pack-spec.md): hostile links, nothing leaves the device, Next / Back / reload, exploring off, make → share → open."""
    ok = lambda name, good, detail=None: report["flows"].append({"flow": "CPA " + name, "ok": bool(good), "seen": "" if good else str(detail)[:400]})
    fx, codes = PACK_FX, {k: pack_code(v) for k, v in PACK_FX["links"].items()}
    ready = lambda page, h: page.wait_for_function("h=>window.PK_READY===h", arg=h, timeout=40000)
    # 1. hostile and broken links: a plain page, no script runs, no error
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True); page = await ctx.new_page(); errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    for name, b in fx["bad"].items():
        code = b["code"] if "code" in b else pack_code(b["json"])
        await page.goto("about:blank"); await page.goto(f"{base}?test=1&debug=0#pack={code}"); await page.wait_for_function("window.BOOTED && !!window.PK_READY", timeout=40000)
        s = await page.evaluate("({p:window.PWNED,h1:document.querySelector('#view h1').textContent,rows:document.querySelectorAll('.pk-rows .pk-row').length,gone:(document.querySelector('.pk-gone')||{}).textContent||'',bad:document.querySelectorAll('#view img,#view script,#view [onclick]').length})")
        good = not s["p"] and not s["bad"] and ((s["rows"] > 0 and (s["gone"].startswith(f"{b['gone']} item") if b["gone"] else not s["gone"])) if b["opens"] else s["h1"] == b["title"] and not s["rows"])
        ok(f"link '{name}' opens safely", good and not errs, [s, errs])
    await page.goto("about:blank"); await page.goto(f"{base}?test=1&debug=0&fixture=pack-bad#packs"); await page.wait_for_function("window.BOOTED && window.PK_READY==='packs'", timeout=40000)
    n = await page.locator("#view [data-go^='pack=']").count(); await page.click("#view [data-go^='pack=']:has-text('cut')"); await page.wait_for_timeout(400); ok("demo: the broken links are listed and open", n == len(fx["bad"]) and await page.evaluate("document.querySelector('#view h1').textContent") == "This link is broken", n)
    # the offline cache keeps pages without their #address (a pack link holds the sender's words)
    await page.goto(f"{base}?test=1&debug=0#pack={codes['full']}"); await page.evaluate("navigator.serviceWorker.register('sw.js').then(()=>navigator.serviceWorker.ready).then(()=>1)"); await page.wait_for_timeout(1500)
    await page.goto("about:blank"); await page.goto(f"{base}?test=1&debug=0#pack={codes['full']}"); await page.wait_for_function("window.BOOTED && !!document.querySelector('[data-pk=start]')", timeout=40000); await page.wait_for_timeout(1000)
    ck = await page.evaluate("caches.keys().then(async n=>(await Promise.all(n.map(async k=>(await (await caches.open(k)).keys()).map(r=>r.url)))).flat())"); ok("offline cache: pages are kept without the pack link", len(ck) > 20 and not any("pack=" in u for u in ck) and any("?test=1" in u for u in ck), [len(ck), [u[:120] for u in ck if "pack=" in u or "test=1" in u]])
    await ctx.set_offline(True); await page.goto("about:blank"); await page.goto(f"{base}?test=1&debug=0#pack={codes['full']}")
    try:
        await page.wait_for_function("document.querySelectorAll('.pk-rows .pk-row').length===7", timeout=20000); off = True
    except Exception:
        off = False
    ok("a pack opened once opens offline", off)
    await ctx.close()
    # 1b. outside testing mode: what a student opened stays in this device's own storage; two packs in a row; past its date = this tab only
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True); page = await ctx.new_page()
    try:
        logs = []; page.on("console", lambda m: logs.append(m.text)); await page.goto(f"{base}?debug=1"); await page.wait_for_function("window.BOOTED", timeout=40000); ok("packs open outside testing mode", await page.evaluate("CONFIG.packs.live && CONFIG.packs.homework && !FLAGS.test"))
        for k in ("full", "locked"):
            await page.evaluate("c=>{location.hash='#pack='+c}", codes[k]); await page.wait_for_function("c=>PK.cur&&PK.cur.code===c&&!!document.querySelector('[data-pk=start]')", arg=codes[k], timeout=40000)
        await page.evaluate("c=>{const x=pkRead(c).pack,i=x.items.findIndex(q=>q.k==='c');location.hash='#card='+x.items[i].id+'&pk='+pkKey(c)+'.'+(i+1)}", codes["full"]); await page.wait_for_function("ROUTE.name==='card'&&!!document.querySelector('.pk-next:not([disabled])')", timeout=40000)
        await page.click("[data-pk=home]"); await page.wait_for_function("c=>ROUTE.name==='pack'&&PK.cur&&PK.cur.code===c", arg=codes["full"], timeout=20000); ok("two packs: Pack goes to the item's own pack, not the one opened before", True)
        await page.evaluate("c=>{location.hash='#pack='+c}", codes["past"]); await page.wait_for_function("c=>PK.cur&&PK.cur.code===c", arg=codes["past"], timeout=20000); await page.wait_for_timeout(700)
        z = await page.evaluate("""([a,b,p])=>{const R=s=>JSON.parse(window[s].getItem(CONFIG.keys.pack)||'{}'),L=R('localStorage'),T=R('sessionStorage'),ks=[a,b,p].map(pkKey),o={kept:ks.slice(0,2).every(k=>!!L[k]),seen:(L[ks[0]]||{s:[]}).s.length,late:!L[ks[2]]&&!!T[ks[2]],state:JSON.stringify(state).includes(a.slice(0,60)),dbg:document.body.innerText.includes(a.slice(0,40))};
          L[ks[0]].t=Date.now()-(CONFIG.packs.keepDays+1)*864e5;L[ks[1]].d='2020-01-01';localStorage.setItem(CONFIG.keys.pack,JSON.stringify(L));PKS.mem={};PKS.tidy();o.tidy=!localStorage.getItem(CONFIG.keys.pack);return o}""", [codes["full"], codes["locked"], codes["past"]])
        ok("outside testing mode: opened items are kept on this device, a pack past its date only in the tab, old ones are cleared", z == {"kept": True, "seen": 1, "late": True, "state": False, "dbg": False, "tidy": True}, z)
        bad = [t[:90] for t in logs if any(codes[k][:40] in t for k in ("full", "locked", "past"))]; ok("the console and the debug box never show a pack link", not bad, bad[:3])
        b = await page.evaluate("""()=>{state.packs.list={pa1:pkFill({list:{pa1:{id:'pa1',title:'T',note:'',items:['c:E05.02.01'],q:[],t:5,made:5}}}).list.pa1};const J=JSON.parse(JSON.stringify(state)),m=stMerge(JSON.parse(JSON.stringify(stNew())),J);return [m.packs.list.pa1.title,Object.keys(stFill({...stNew(),packs:undefined}).packs)]}"""); ok("a backup brings a made pack back; an older save gets an empty list", b[0] == "T" and "list" in b[1], b)
    except Exception as e:
        ok("outside testing mode: ran to the end", False, str(e).split("\n")[0])
    await ctx.close()
    # 2. every class: start, Next, Back, reload, exploring off; no request leaves this address; nothing in the saved state
    async def one(w, h, touch):
        at = f" at {w}x{h}"
        ctx = await browser.new_context(viewport={"width": w, "height": h}, screen={"width": w, "height": h}, has_touch=touch, is_mobile=touch); page = await ctx.new_page(); out, every, posts = [], [], []
        page.on("request", lambda r: (every.append(r.url), posts.append(r.url) if r.method != "GET" else None))
        page.on("request", lambda r: out.append(r.url) if not r.url.startswith((base, "data:", "blob:")) else None)
        try:
            home, key = "pack=" + codes["full"], pack_key(codes["full"])
            # the menu reaches Class packs by tapping, from Today, with no address typed (T43: it was missing in testing mode)
            await page.goto(f"{base}?test=1&debug=0#today"); await page.wait_for_function("window.BOOTED && ROUTE.name==='today'", timeout=40000)
            if await page.locator("#moreb").is_visible(): await page.click("#moreb"); await page.click("#moreL [data-nav=packs]", timeout=8000)
            else: await page.click("#nav [data-nav=packs]", timeout=8000)
            await page.wait_for_function("window.PK_READY==='packs' && !!document.querySelector('#view [data-pk=new]')", timeout=20000); ok("the menu opens Class packs" + at, True); await page.goto("about:blank")
            await page.goto(f"{base}?test=1&debug=0#{home}"); await page.wait_for_function("window.BOOTED", timeout=40000); await ready(page, home)
            s = await page.evaluate("({n:document.querySelectorAll('.pk-rows .pk-row').length,gone:document.querySelector('.pk-gone').textContent,start:(()=>{const r=document.querySelector('[data-pk=start]').getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight})()})")
            ok("pack home: every item but the missing one, Start on screen" + at, s["n"] == 7 and s["gone"].startswith("1 item") and s["start"], s)
            await page.click("[data-pk=start]"); await page.wait_for_function("ROUTE.name==='ep' && !!document.querySelector('.pk-bar .pk-next:not([disabled])')", timeout=30000)
            for q in ("[data-pl=pace][aria-pressed=false]", "[data-pl=cut][aria-pressed=false]"):   # another pace or version stays in the pack
                if await page.locator(q).count():
                    await page.locator(q).first.click(); await page.wait_for_timeout(600); v = await page.evaluate("({h:location.hash,n:(document.querySelector('.pk-n')||{}).textContent})"); ok(f"video: {q[9:13].strip(']')} change stays in the pack" + at, f"&pk={key}.1" in v["h"] and v["n"] == "1 of 7", v)
            await page.click(".pk-next"); await page.wait_for_function("ROUTE.name==='card' && window.VW_READY===true", timeout=40000); await page.wait_for_timeout(200)
            fo = await page.evaluate("document.activeElement.tagName+'|'+!!document.activeElement.closest('#view')"); ok("Next puts the focus on the new page" + at, fo.startswith("H1|true"), fo)
            a = await page.evaluate("({r:location.hash,n:document.querySelector('.pk-n').textContent})"); ok("Next opens the second item, 2 of 7" + at, a["r"] == f"#card=E05.02.01&pk={key}.2" and a["n"] == "2 of 7", a)
            await page.reload(); await page.wait_for_function("window.BOOTED && (document.querySelector('.pk-n')||{}).textContent==='2 of 7'", timeout=40000)
            await page.click(".pk-next"); await page.wait_for_function("ROUTE.name==='scene' && window.VW_READY===true", timeout=40000); await page.wait_for_timeout(300)
            # a part sheet inside a pack: the bar keeps the pill's place; a jump leaves the pack, Back returns to the item, its sheet and the bar
            n0 = await page.evaluate("(document.querySelector('.pk-n')||{}).textContent"); await page.evaluate("Promise.resolve(giLoad()).then(()=>gnOpen('scene','',null))"); await page.wait_for_selector("#gnB [data-gn^='st|']", timeout=20000); await page.click("#gnB [data-gn^='st|']"); await page.wait_for_selector("#gnB [data-go^='card=']", timeout=20000)
            await page.click("#gnB [data-go^='card=']"); await page.wait_for_function("ROUTE.name==='card' && !ROUTE.pk", timeout=20000); j = await page.evaluate("({pill:!!document.querySelector('#gnPill'),bar:!!document.querySelector('.pk-bar')})")
            await page.go_back(); await page.wait_for_function("ROUTE.name==='scene' && !!GN.open && !!document.querySelector('.pk-bar')", timeout=20000); await page.wait_for_function("(document.querySelector('#gnSh')||{}).open===true && !HIST.busy", timeout=20000); k0 = await page.evaluate("gnKey(GN.open)"); await page.keyboard.press("Escape"); await page.wait_for_function("k=>GN.open && gnKey(GN.open)!==k && !HIST.busy && document.querySelector('#gnSh').open", arg=k0, timeout=20000); await page.keyboard.press("Escape"); await page.wait_for_function("!GN.open", timeout=20000)   # one Escape per sheet; a press while the last Back is still under way is ignored on purpose (HIST.busy), so wait for it (CI, 29 Dec)
            j2 = await page.evaluate("({n:(document.querySelector('.pk-n')||{}).textContent,pill:!!document.querySelector('#gnPill')})"); ok("a part sheet in a pack: jump out, Back to the item and its bar" + at, j == {"pill": True, "bar": False} and j2 == {"n": n0, "pill": False}, [j, j2, n0])
            b = await page.evaluate("({h:location.hash,d:ROUTE.day,n:document.querySelector('.pk-n').textContent})"); ok("a scene keeps its place in the pack after a reload" + at, f"pk={key}.3" in b["h"] and b["d"] == 17 and b["n"] == "3 of 7", b)
            await page.go_back(); await ready(page, home); c = await page.evaluate("({n:[...document.querySelectorAll('.pk-rows .pk-min svg')].length,saved:JSON.stringify(state).includes('pack=')||JSON.stringify(state).includes('Week 3'),last:state.last.route})")
            ok("Back returns to the pack: three opened, no pack in the saved state" + at, c["n"] == 3 and not c["saved"] and "pk=" not in c["last"], c)
            for n, t in ((4, "m"), (7, "l"), (8, "h")):
                await page.evaluate("h=>{location.hash='#'+h}", f"{home}&at={n}"); await ready(page, f"{home}&at={n}"); bad = await page.evaluate("layoutAudit().map(i=>i.kind+': '+i.what)"); ok(f"step page {t} is clean" + at, not bad, bad)
            u = await page.evaluate("(()=>{location.hash='#'+" + json.dumps(home + "&at=7") + ";return 1})()"); await ready(page, home + "&at=7")
            u = await page.evaluate("(()=>{const a=document.querySelector('[data-pk=leave]');return {h:a.href,r:a.rel,t:a.target,s:document.querySelector('.pk-host').textContent}})()"); ok("a web link names its site and asks first" + at, u["s"] == "example.org" and "noopener" in u["r"] and u["t"] == "_blank" and u["h"].startswith("https://example.org/"), u)
            # exploring off
            lk = "pack=" + codes["locked"]; await page.goto("about:blank"); await page.goto(f"{base}?test=1&debug=0#{lk}"); await page.wait_for_function("window.BOOTED", timeout=40000); await ready(page, lk)
            await page.click("[data-pk=start]"); await page.wait_for_function("ROUTE.name==='card' && window.VW_READY===true && !!document.querySelector('.pk-next:not([disabled])')", timeout=40000)
            L = await page.evaluate("(()=>{const vis=s=>[...document.querySelectorAll(s)].filter(e=>e.getClientRects().length).length,h0=location.hash;go('map');searchGo();const l=[...document.querySelectorAll('#view a[href^=\"#\"]:not([role=button])')][0];if(l)l.click();return {nav:vis('.nav,#srchb,.cmd-q,.ln-related,.ln-rail,.ln-pn'),same:location.hash===h0,bad:layoutAudit().map(i=>i.kind+': '+i.what)}})()")
            ok("exploring off: no menu, search or other links; links outside the pack do nothing" + at, not L["nav"] and L["same"] and not L["bad"], L)
            h0 = await page.evaluate("location.hash")
            for k in ("/", "Control+k"):
                await page.keyboard.press(k); await page.wait_for_timeout(120)
            z = await page.evaluate("[gnOpen('concept','E05.01.01',null),[...document.querySelectorAll('[data-gn]')].filter(e=>e.getClientRects().length).length]"); ok("exploring off: no part sheets" + at, z == [False, 0], z)
            ok("exploring off: / and Ctrl K stay in the pack" + at, await page.evaluate("location.hash") == h0, await page.evaluate("location.hash"))
            await page.evaluate("document.activeElement.blur()"); await page.keyboard.press("Escape"); await ready(page, lk); await page.go_back(); await page.wait_for_timeout(500); z = await page.evaluate("ROUTE.name"); ok("exploring off: Back from the first page stays in the pack" + at, z == "pack", z)
            # maker: find → pick → arrange → share → the link opens the same pack
            await page.goto("about:blank"); await page.goto(f"{base}?test=1&debug=0&fixture=pack#packs=find&p=pfx2"); await page.wait_for_function("window.BOOTED", timeout=40000); await ready(page, "packs=find&p=pfx2")
            await page.fill("#pkQ", "notochord"); await page.wait_for_timeout(150); await page.click("[data-s='c:E05.02.01']"); await page.click("[data-s='q:E05.02.01']"); await page.fill("#pkQ", ""); await page.click("[data-s='s:sc-E05.02.01']")
            m = await page.evaluate("({i:pkGet('pfx2').items,q:pkGet('pfx2').q.length,f:document.querySelector(\"[data-s='s:sc-E05.02.01']\").getAttribute('aria-checked')})"); ok("Find: search, pick a card, its questions and a scene" + at, m["i"] == ["c:E05.02.01", "s:sc-E05.02.01", "h"] and m["q"] == 5 and m["f"] == "true", m)
            await page.focus("[data-s='c:E05.01.01']"); await page.keyboard.press("Space"); await page.keyboard.press("Space"); fo = await page.evaluate("(document.activeElement.dataset||{}).s"); ok("Find: picking keeps the focus" + at, fo == "c:E05.01.01", fo)
            await page.evaluate("location.hash='#packs=arrange&p=pfx2'"); await ready(page, "packs=arrange&p=pfx2"); await page.click("[data-pk=unfold][data-s='c:E05.02.01']"); await page.click("[data-pk=down]"); m = await page.evaluate("({i:pkGet('pfx2').items,f:document.activeElement.dataset.fk,s:document.querySelector('#pkSay').textContent})"); ok("Arrange: Move down moves it, keeps focus" + at, m["i"][:2] == ["s:sc-E05.02.01", "c:E05.02.01"] and m["f"] in ("pk-down", "pk-up"), m)
            g = await page.evaluate("(()=>{const r=document.querySelector('[data-pkdrag=\"0\"]').getBoundingClientRect(),z=document.querySelectorAll('#pkAl>li')[1].getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2,z.bottom-6]})()"); await page.mouse.move(g[0], g[1]); await page.mouse.down(); await page.mouse.move(g[0], g[2], steps=5); await page.mouse.up(); m = await page.evaluate("pkGet('pfx2').items"); ok("Arrange: dragging moves it back" + at, m[:2] == ["c:E05.02.01", "s:sc-E05.02.01"], m)
            if touch:   # turning the device keeps the picks, the open item and half-typed words
                await page.click("[data-pk=form][data-v=l]"); await page.fill("#pkLu", "https://exam"); i0 = await page.evaluate("JSON.stringify(pkGet('pfx2').items)+PK.open")
                await page.set_viewport_size({"width": h, "height": w}); await page.wait_for_timeout(500); m = await page.evaluate("({u:(document.querySelector('#pkLu')||{}).value,i:JSON.stringify(pkGet('pfx2').items)+PK.open,t:!!document.querySelector('.pk-tools'),bad:layoutAudit().map(i=>i.kind+': '+i.what)})")
                ok("turning keeps the picks, the open item and typed words" + at, m["u"] == "https://exam" and m["i"] == i0 and m["t"] and not m["bad"], m)
                await page.set_viewport_size({"width": w, "height": h}); await page.wait_for_timeout(500); await page.click("[data-pk=form][data-v=l]")
            await page.focus("#pkDu"); await page.keyboard.type("11112099"); m = await page.evaluate("({d:pkGet('pfx2').due,f:document.activeElement.id})"); ok("Arrange: the due date can be typed" + at, m["d"] == "2099-11-11" and m["f"] == "pkDu", m)
            await page.fill("#pkDu", "2099-03-15")
            await page.fill("#pkTi", "Test <b>pack</b>"); await page.evaluate("location.hash='#packs=share&p=pfx2'"); await ready(page, "packs=share&p=pfx2"); await page.wait_for_function("!!document.querySelector('#pkQr svg')", timeout=20000)
            m = await page.evaluate("(()=>{scrollTo(0,0);const R=q=>document.querySelector(q).getBoundingClientRect(),w=R('[data-pk=wa]'),q=R('.pk-qrc');return {cls:DEV.cls,wa:w.bottom,qr:q.top,side:q.right<=w.left+1,h:innerHeight}})()")
            ok("Share: sending comes before the QR code, or beside it" + at, m["side"] or m["wa"] <= m["qr"], m)
            await page.click("[data-pk=wa]"); await page.click("[data-pk=opt][data-v=r]"); m = await page.evaluate("({u:window.PK_LAST_URL,o:pkGet('pfx2').o.r,c:document.querySelector('[data-pk=opt][data-v=r]').getAttribute('aria-checked'),x:pkRead(pkOut(pkGet('pfx2')).code)})")
            ok("Share: QR drawn, WhatsApp text holds the message and link, a switch changes the link" + at, m["u"].startswith("https://wa.me/?text=Test%20%3Cb%3E") and "%23pack%3D1." in m["u"] and m["o"] is False and m["c"] == "false" and m["x"]["ok"] and m["x"]["pack"]["title"] == "Test <b>pack</b>" and m["x"]["pack"]["o"]["r"] is False, m)
            m0 = await page.input_value("#pkMs"); await page.fill("#pkMs", "Read this first."); s1 = await page.evaluate("[document.querySelector('#pkOwn').hidden,layoutAudit().length,pkGet('pfx2').msg]"); n = await page.evaluate("(()=>{const b=document.createElement('button');b.dataset.pk='copy';b.dataset.id='pfx2';const k=new Set(Object.keys(state.packs.list));pkClick(b,new Event('click'));const id=Object.keys(state.packs.list).find(x=>!k.has(x));return state.packs.list[id].msg})()")
            await ready(page, "packs=share&p=pfx2"); await page.click("[data-pk=automsg]"); s2 = await page.evaluate("[document.querySelector('#pkOwn').hidden,document.querySelector('#pkMs').value,pkGet('pfx2').msg]")
            ok("Share: an edited message says so, can go back to the automatic one, and is not copied to a new pack; the homework is named" + at, s1 == [False, 0, "Read this first."] and n is None and s2 == [True, m0, None] and "5 questions" in m0 and "Homework is due" in m0, [s1, n, s2, m0])
            await page.evaluate("location.hash='#packs'"); await ready(page, "packs"); await page.click("[data-pk=longest]"); await page.wait_for_function("ROUTE.view==='share' && window.PK_READY===ROUTE.raw", timeout=20000)
            m = await page.evaluate("(()=>{const p=pkGet(ROUTE.p),o=pkOut(p),r=pkRead(o.code);return {len:o.len,max:CONFIG.packs.maxLink,n:r.ok&&r.pack.items.length,drop:r.drop}})()"); ok("the test pack reaches the longest allowed link" + at, 0 <= m["max"] - m["len"] <= 2 and m["n"] == 20 and not m["drop"], m)
            own = [x for x in every if any(k in x for k in (codes["full"], codes["locked"], key, "pack=", "pk="))]   # no address of any request, this site's own files included, names a pack
            out = [x for x in out if not x.startswith(("https://github.com/aaditya-verma/biology-studio/releases/", "https://release-assets.githubusercontent.com/"))]   # the video itself (GitHub sends it on to its file host), as everywhere in the app
            ok("nothing leaves the device" + at, not out and not own and not posts, [out[:3], own[:3], posts[:3]])
        except Exception as e:
            ok("ran to the end" + at, False, str(e).split("\n")[0])
        await ctx.close()
    await asyncio.gather(*(one(*c) for c in PACK_SIZES))


HW_SIZES = [(390, 844, True, "hw"), (844, 390, True, "hwnow"), (820, 1180, True, "hwnow"), (1180, 820, True, "hw"), (1440, 900, False, "hw")]   # EDIT (CPA Part 2): one per class; hw = answers at the end, hwnow = after each question
HW_READY = """()=>hwOn()&&!!document.querySelector('.hw-n')&&(q=>lnLiveQ(PK.hw.card)?!!SC.drill&&window.VW_READY===true&&!!document.querySelector('#vwStage')&&(q.type!=='rotate'||!!document.querySelector('#lnPin img[data-snap][src],#lnCheck img[data-snap][src]')):!document.querySelector('#lnCheck img[data-snap]:not([src])'))(PK.hw.card.checks[0])"""
# what the 3D side of the page says (words, names, tooltips) while a question is open: none of it may be the answer.
# Not counted: the "not to scale" note (.d-long; it may name a structure, never which pin it is; every option is in the list anyway) and the stage nobody sees (.hw-off)
HW_LEAK = """()=>{const q=PK.hw.card.checks[0],box=[...document.querySelectorAll('#lnTry,#lnPin,#gnPill,.vw')],say=box.map(b=>[...b.querySelectorAll('*')].filter(e=>e.getClientRects().length&&!e.closest('.ln-fig,.vw-turn,.d-long')).map(e=>[[...e.childNodes].filter(n=>n.nodeType===3).map(n=>n.data).join(' '),e.getAttribute('aria-label')||'',e.title||'',e.getAttribute('aria-valuetext')||''].join(' ')).join(' | ')).join(' | ').toLowerCase();
  const ans=q.type==='label'?q.pins.map(p=>q.options[p.answer]):q.type==='trace'?[q.options[q.answer]]:q.type==='day'?[STR.ln.dr.dayOpt(q.options[q.answer]),'day '+q.options[q.answer]]:[];
  return {hit:ans.filter(a=>say.includes(String(a).toLowerCase())),chips:q.type==='mcq'||q.type==='order'?document.querySelectorAll('.vw-chip').length:0,card:[...document.querySelectorAll('#view *')].some(e=>!e.closest('option,select,.ln-opt,.ln-opts,#lnQ,.hw-off')&&e.getClientRects().length&&[...e.childNodes].some(n=>n.nodeType===3&&n.data.includes(PK.hw.card.title)))||(e=>!!e&&e.getAttribute('aria-label').includes(PK.hw.card.scene.title||PK.hw.card.title))(document.querySelector('.ln-try #vwStage,#lnPin #vwStage')),marks:document.querySelectorAll('#lnCheck .ln-ok,#lnCheck .ln-x,#lnCheck .ok,#lnCheck .no,#lnFb').length}}"""


async def hw_answer(page, right):
    """answer the open homework question as a student would (a tap on each control); the order questions are sorted by hand first"""
    t = await page.evaluate("PK.hw.card.checks[0].type"); end = await page.evaluate("PK.hw.card.ck.end")
    if t in ("mcq", "day", "trace"):
        k = await page.evaluate("r=>{const q=PK.hw.card.checks[0];return r?q.answer:(q.answer+1)%q.options.length}", right)
        if end:   # change your mind before saving
            await page.click(f"[data-ln=pick][data-o='{0 if k else 1}']")
        await page.click(f"[data-ln=pick][data-o='{k}']")
        if end: await page.click("[data-ln=hwok]")
    elif t in ("order", "frames"):
        await page.evaluate("r=>{const ck=PK.hw.card.ck,n=PK.hw.card.checks[0].options.length;ck.ord=[...Array(n).keys()];if(!r)ck.ord.reverse();lnPaint('check')}", right); await page.click("[data-ln=order]")
    elif t == "label":
        for i, k in enumerate(await page.evaluate("r=>{const q=PK.hw.card.checks[0];return q.pins.map(p=>r?p.answer:(p.answer+1)%q.options.length)}", right)):
            await page.select_option(f"[data-lnpin='{i}']", str(k))
        await page.click("[data-ln=lcheck]")
    elif t == "folded":
        for i, k in enumerate(await page.evaluate("r=>{const q=PK.hw.card.checks[0];return q.items.map(p=>r?p.answer:(p.answer+1)%q.options.length)}", right)):
            await page.click(f"[data-ln=fold][data-i='{i}'][data-o='{k}']")
        await page.click("[data-ln=fcheck]")
    else:
        await page.evaluate("r=>{const q=PK.hw.card.checks[0],v=lnView(SC.loaded[PK.hw.card.scene.id],q.target);SC.eng.view(v.azimuth_deg+(r?0:150),v.elevation_deg,null)}", right); await page.wait_for_timeout(700); await page.click("[data-ln=rcheck]")


async def hw_flows(browser, base, report, extra=True):   # extra=False: only the full runs of HW_SIZES (small local tests)
    """CPA Part 2 (28-homework.js): the homework run outside testing mode: every kind of question, both answer modes, reload, turning, nothing else changes,
    nothing gives the answer away, nothing is kept or sent but by the student's tap."""
    ok = lambda name, good, detail=None: report["flows"].append({"flow": "CPA homework: " + name, "ok": bool(good), "seen": "" if good else str(detail)[:500]})
    codes = {k: pack_code(v) for k, v in PACK_FX["links"].items()}
    played = []
    async def one(w, h, touch, mode, dbg=0):   # dbg=1: with the debug box and console on, for the privacy scan; its bar takes room, so the layout is checked in the runs without it
        at = f" at {w}x{h} ({'answers at the end' if mode == 'hw' else 'answers after each question'}{', debug on' if dbg else ''})"; AUD = "[]" if dbg else "layoutAudit().map(i=>i.kind+': '+i.what)"; code = codes[mode]; end = mode == "hw"; NAME = "Zqx Roll 4711"
        ctx = await browser.new_context(viewport={"width": w, "height": h}, screen={"width": w, "height": h}, has_touch=touch, is_mobile=touch); page = await ctx.new_page(); logs, urls, errs = [], [], []
        page.on("console", lambda m: logs.append(m.text)); page.on("request", lambda r: urls.append(r.method + " " + r.url + " " + (r.post_data or ""))); page.on("pageerror", lambda e: errs.append(str(e)))
        STATE = "JSON.stringify([state.cards,state.deck,state.answers])"; KEPT = "([b,c])=>(JSON.parse(window[b].getItem(CONFIG.keys.pack)||'{}')[pkKey(c)]||{}).h||null"
        try:
            await page.goto(f"{base}?debug={dbg}#pack={code}&at=2"); await page.wait_for_function("window.BOOTED && !!document.querySelector('[data-hw=start]')", timeout=40000)
            await page.evaluate("window.pkOpen=u=>{window.HW_URL=u}"); before = await page.evaluate(STATE)
            bad = await page.evaluate(AUD); ok("the first page is clean" + at, not bad, bad); await page.click("[data-hw=start]")
            n = 8; want = []; leaks = []; dirty = []
            for i in range(n):
                await page.wait_for_function(HW_READY, timeout=40000); await page.wait_for_timeout(250)
                s = await page.evaluate("({k:PK.hw.card.hwk,t:PK.hw.card.checks[0].type,n:document.querySelector('.hw-n').textContent,f:(document.activeElement.id||document.activeElement.tagName),two:lnTwoPane(),live:!!lnLiveQ(PK.hw.card)})")
                if f"question {i + 1} of {n}" not in s["n"] or i != 3 and s["f"] not in ("lnQ", "lnPin"): dirty.append([i + 1, s])
                if i in (0, 4):   # a redraw (light ↔ dark, a late file) leaves the focus on the question
                    await page.evaluate("render()"); await page.wait_for_function(HW_READY, timeout=40000); await page.wait_for_timeout(150); f = await page.evaluate("document.activeElement.id||document.activeElement.tagName")
                    if f not in ("lnQ", "lnPin"): dirty.append([i + 1, "a redraw dropped the focus", f])
                lk = await page.evaluate(HW_LEAK)
                if s["live"]:   # the settings sheet too
                    await page.evaluate("(()=>{const b=[...document.querySelectorAll('#vw [data-vw=sheet]')].find(e=>e.getClientRects().length);if(b)b.click()})()"); await page.wait_for_timeout(150); l2 = await page.evaluate(HW_LEAK); lk["hit"] += l2["hit"]; await page.evaluate("(()=>{const v=document.querySelector('#vw');if(v&&v.classList.contains('open')){const b=[...document.querySelectorAll('#vw .vw-shx,#vw [data-vw=sheet]')].find(e=>e.getClientRects().length);if(b)b.click()}})()"); await page.wait_for_timeout(100)
                    p = await page.evaluate("(()=>{const st=document.querySelector('#vwStage').getBoundingClientRect(),c=document.querySelector('#lnCheck').getBoundingClientRect();return {in:!!document.querySelector('#lnPin #vwStage'),side:st.right<=c.left+1}})()")
                    if (p["side"] if s["two"] else p["in"]) is not True: dirty.append([s["t"], "3D is not beside / above the question", p])
                if lk["hit"] or lk["chips"] or lk["card"] or lk["marks"]: leaks.append([s["t"], lk])
                bad = await page.evaluate(AUD)
                if bad: dirty.append([s["t"], bad[:3]])
                if s["t"] == "day":   # the notes behind (i): none names a day while the day is asked
                    d = await page.evaluate("[...document.querySelectorAll('#vwDiscL li')].map(e=>e.textContent).filter(t=>/\\bdays? \\d/i.test(t))")
                    if d: leaks.append(["day", d])
                if s["t"] == "day":   # Play left running in the question before must not move this one
                    await page.wait_for_timeout(500); d = await page.evaluate("[SC.st[PK.hw.card.scene.id].day,PK.hw.card.checks[0].show.day,!!SC.playing]")
                    if d[0] != d[1] or d[2]: dirty.append(["day", "the model moved by itself", d])
                if s["t"] == "trace" and await page.locator("#vwPlay").is_visible(): await page.click("#vwPlay"); played.append(w)
                right = i not in (1, 4); want.append([s["k"], right]); await hw_answer(page, right)
                if end:
                    await page.wait_for_function("k=>!hwOn()||PK.hw.card.hwk!==k", arg=s["k"], timeout=20000); m = await page.evaluate("document.querySelectorAll('#lnFb').length")
                    if m: dirty.append([s["t"], "an answer showed before the end"])
                else:
                    fb = await page.evaluate("(document.querySelector('#lnFb b')||{}).textContent||''"); bad = await page.evaluate(AUD)
                    if ("✓" in fb) != right or bad: dirty.append([s["t"], fb, bad[:3]])
                    await page.click("[data-ln=next]")
                if i == 2:   # a reload in the middle goes on at the next question; the answers are in this device's own store only
                    keep = await page.evaluate(KEPT, ["localStorage", code]); await page.reload(); await page.wait_for_function("window.BOOTED && hwOn() && !!document.querySelector('.hw-n')", timeout=40000); await page.evaluate("window.pkOpen=u=>{window.HW_URL=u}")
                    r = await page.evaluate("document.querySelector('.hw-n').textContent"); ok("a reload goes on at the next question" + at, "question 4 of 8" in r and keep and len(keep["p"]) == 3 and [v[0] for v in keep["p"].values()] == [1, 0, 1], [r, keep])
                if i == 3 and touch:   # turn the device in the middle of a question
                    await page.wait_for_function(HW_READY, timeout=40000); k0 = await page.evaluate("hwShow(),PK.hw.card.hwk"); await page.wait_for_function(HW_READY, timeout=40000); await page.wait_for_timeout(200); await page.set_viewport_size({"width": h, "height": w}); await page.wait_for_timeout(700); await page.wait_for_function(HW_READY, timeout=40000)
                    z = await page.evaluate("({k:PK.hw.card.hwk,f:document.activeElement.id||document.activeElement.tagName,ok:lnTwoPane()?!document.querySelector('#lnPin #vwStage'):!!document.querySelector('#lnPin #vwStage'),bad:" + AUD + "})"); ok("turning the device keeps the question and the focus, the 3D moves with it" + at, z["k"] == k0 and z["f"] in ("lnQ", "lnPin") and z["ok"] and not z["bad"], z)
                    await page.set_viewport_size({"width": w, "height": h}); await page.wait_for_timeout(700)
            ok("every kind of question: in order, focus on it, 3D beside or above it, clean" + at, not dirty, dirty); ok("no chip, label, sheet or pill gives an answer away" + at, not leaks, leaks)
            await page.wait_for_selector("#hwNm", timeout=20000); s = await page.evaluate("({h:document.querySelector('#hwT').textContent,f:document.activeElement.id,rows:[...document.querySelectorAll('.hw-r')].map(e=>e.textContent),bad:" + AUD + "})")
            ok("the result counts the first try" + at, s["h"] == "6 of 8 right" and s["f"] == "hwT" and [r == "Right" for r in s["rows"]] == [r for _, r in want] and not s["bad"], s)
            await page.click(".hw-d >> nth=1 >> summary"); bad = await page.evaluate(AUD); ok("an opened answer is clean" + at, not bad, bad)
            # the missed ones once more: the first try stays the score
            await page.click("[data-hw=again]")
            for _ in range(2):
                await page.wait_for_function(HW_READY, timeout=40000); await page.wait_for_timeout(150); await hw_answer(page, True); await page.click("[data-ln=next]")
            await page.wait_for_selector("#hwNm", timeout=20000); s = await page.evaluate("[document.querySelector('#hwT').textContent,[...document.querySelectorAll('.hw-r')].filter(e=>e.textContent==='Right on the second try').length]"); ok("a second try never changes the score" + at, s == ["6 of 8 right", 2], s)
            ok("card status, deck, recall and answers did not change" + at, await page.evaluate(STATE) == before)
            # send back: built on the tap, the name only in its field
            await page.fill("#hwNm", NAME)
            if touch:
                await page.set_viewport_size({"width": h, "height": w}); await page.wait_for_timeout(400); v = await page.input_value("#hwNm"); await page.set_viewport_size({"width": w, "height": h}); await page.wait_for_timeout(400); ok("turning keeps the typed name" + at, v == NAME, v)
            SCAN = """async nm=>{const hit=[],L=[nm,encodeURIComponent(nm),'6 of 8'],see=(w,t)=>{if(L.some(x=>String(t).includes(x))||w!=='localStorage'&&w!=='title'&&/E\\d\\d\\.\\d\\d\\.\\d\\d#q\\d/.test(String(t)))hit.push(w)};see('localStorage',JSON.stringify({...localStorage}));see('sessionStorage',JSON.stringify({...sessionStorage}));see('address',location.href);see('title',document.title);see('history',JSON.stringify(history.state));see('state',JSON.stringify(state));see('debug box',(document.querySelector('#dbg')||{}).innerText||'');see('DBG',JSON.stringify(typeof DBG==='undefined'?'':DBG));
              for(const d of await indexedDB.databases()){const db=await new Promise((o,x)=>{const r=indexedDB.open(d.name);r.onsuccess=()=>o(r.result);r.onerror=x});for(const s of db.objectStoreNames){const v=await new Promise(o=>{const r=db.transaction(s).objectStore(s).getAll();r.onsuccess=()=>o(r.result)});see('IndexedDB '+s,JSON.stringify(v))}db.close()}
              for(const k of await caches.keys())for(const r of await (await caches.open(k)).keys())see('cache',r.url);return hit}"""
            z = await page.evaluate(SCAN, NAME); ok("before the tap the name and the score are nowhere but on the page" + at, not z and not await page.evaluate("window.HW_URL"), z)
            await page.click("[data-hw=wa]"); u = await page.evaluate("window.HW_URL"); import urllib.parse as up; txt = up.unquote(u.split("text=", 1)[1]); miss = await page.evaluate("hwMissed(PK.hw).map(k=>hwQ(PK.hw,k).card.title+': '+hwQ(PK.hw,k).q.prompt.slice(0,20))")
            ok("WhatsApp gets title, name, first-try score, missed questions and the time" + at, u.startswith("https://wa.me/?text=") and PACK_FX["links"][mode]["t"] in txt and NAME in txt and "6 of 8" in txt and len(miss) == 2 and all(m in txt for m in miss) and "Finished: " in txt and "not marks" in txt and "after the due date" not in txt, txt)
            z = [await page.evaluate(KEPT, [b, code]) for b in ("localStorage", "sessionStorage")]; ok("sent: the answers are cleared from this device" + at, z == [None, None], z)
            await page.click("[data-hw=mail]"); u = await page.evaluate("window.HW_URL"); ok("email gets the same text, no address filled in" + at, u.startswith("mailto:?subject=") and up.quote(NAME) in u, u[:200])
            await page.evaluate("Object.defineProperty(navigator,'clipboard',{value:undefined,configurable:true})"); await page.click("[data-hw=copy]"); v = await page.input_value("#editTxt"); bad = await page.evaluate(AUD); await page.keyboard.press("Escape")
            try: await page.wait_for_function("!document.querySelector('#editdlg').open&&document.querySelector('#editTxt').value===''", timeout=10000)   # the field is emptied on the dialog's close event, which comes late on a slow device
            except Exception: pass   # still there after 10 s = a real fault: the next line says so
            v2 = await page.input_value("#editTxt"); ok("copy by hand shows the text; it goes when the box closes" + at, NAME in v and v2 == "" and not bad, [v[:80], v2, bad])
            await page.evaluate("typeof stSave==='function'&&stSave()"); await page.wait_for_timeout(600); z = await page.evaluate(SCAN, NAME); g = [t[:120] for t in logs + urls if "Zqx" in t or "6 of 8" in t or "6%20of%208" in t]; ok("after sending: not in storage, cache, address, saved state, console, debug box or any request" + at, not z and not g, [z, g[:3]])
            fr = [x for x in urls if not x.startswith("GET ") or "pack=" in x or code[:30] in x]; ok("no request carries the pack or an answer" + at, not fr and not errs, [fr[:3], errs[:2]])
            await page.reload(); await page.wait_for_function("window.BOOTED && !!document.querySelector('[data-hw=start]')", timeout=40000); ok("after sending and a reload the homework is new" + at, True)
        except Exception as e:
            ok("ran to the end" + at, False, str(e).split("\n")[0] + " · " + "; ".join(errs[:2]))
        await ctx.close()
    await asyncio.gather(*(one(*c) for c in HW_SIZES[:3])); await asyncio.gather(*(one(*c) for c in HW_SIZES[3:]), *([one(*HW_SIZES[0], 1), one(*HW_SIZES[0][:3], "hwnow", 1)] if HW_SIZES else []))
    if HW_SIZES: ok("Play was running when a question was saved, in at least one size", played, "the Play button was never on the page")
    if not extra: return
    # no WebGL: words stand in, the run can be finished; storage blocked: the first page does not promise to keep anything; two tabs: sent answers stay gone
    async def small(name, js, body):
        ctx = await browser.new_context(viewport={"width": 1180, "height": 820}, has_touch=True, is_mobile=True)
        if js: await ctx.add_init_script(js)
        page = await ctx.new_page()
        try:
            await page.goto(f"{base}#pack={codes['hw']}&at=2"); await page.wait_for_function("window.BOOTED && !!document.querySelector('[data-hw=start]')", timeout=40000); await body(ctx, page)
        except Exception as e:
            ok(name + ": ran to the end", False, str(e).split("\n")[0])
        await ctx.close()
    async def nogl(ctx, page):
        await page.click("[data-hw=start]"); await page.evaluate("(()=>{PK.hw.list.filter(k=>k!=='E06.01.03#q5').forEach(k=>{PK.hw.got[k]=[1,-1]});hwStop();hwShow()})()")
        await page.wait_for_function("hwOn()&&PK.hw.card.ck.words&&!!document.querySelector('[data-ln=pick]')", timeout=40000); z = await page.evaluate("({side:[...document.querySelectorAll('.ln-media')].filter(e=>e.getClientRects().length).length,bad:layoutAudit().map(i=>i.kind+': '+i.what)})")
        await hw_answer_words(page); await page.wait_for_selector("#hwNm", timeout=20000); ok("no WebGL: the turn question is asked in words, no empty 3D column", not z["side"] and not z["bad"], z)
    async def hw_answer_words(page):
        await page.click("[data-ln=pick] >> nth=0"); await page.click("[data-ln=hwok]")
    async def blocked(ctx, page):
        t = await page.inner_text("#view"); ok("storage blocked: the page says that closing it clears the answers", "clears your answers" in t and "You can stop and come back" not in t, t[:300])
        await page.click("[data-pk=home]"); await page.wait_for_selector("[data-pk=start]", timeout=20000); t = await page.inner_text("#view"); ok("storage blocked: the pack's first page promises nothing either", "until you close this tab" in t and "only on this device" not in t, t[:300])
    async def tabs(ctx, page):
        await page.click("[data-hw=start]"); await page.wait_for_function(HW_READY, timeout=40000); await hw_answer(page, True); p2 = await ctx.new_page(); await p2.goto(f"{base}#pack={codes['hw']}"); await p2.wait_for_function("window.BOOTED && !!document.querySelector('[data-pk=start]')", timeout=40000)
        a = await p2.evaluate("({h:Object.keys(PKS.hw(PK.cur.key,PK.cur.code).h.p).length,t:document.querySelector('.pk-rows').innerText})"); await page.evaluate("(()=>{PK.hw.sent=true;hwSave()})()"); await p2.click("[data-pk=item][data-n='1']"); await p2.wait_for_timeout(500)
        b = await page.evaluate("PKS.hw(PK.cur.key,PK.cur.code)"); ok("two tabs: progress shows in both, sent answers do not come back", a["h"] == 1 and "1 of 8 answered" in a["t"] and not b.get("h") and 1 in b["s"], [a, b])
    await small("no WebGL", "const g=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(t,...a){return /webgl/.test(t)?null:g.call(this,t,...a)}", nogl)
    await small("storage blocked", "Storage.prototype.setItem=function(){throw new Error('blocked')}", blocked); await small("two tabs", "", tabs)
    # past the due date: still open, the page and the message say so, nothing is kept in any store
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True); page = await ctx.new_page()
    try:
        code = codes["past"]; await page.goto(f"{base}#pack={code}&at=2"); await page.wait_for_function("window.BOOTED && !!document.querySelector('[data-hw=start]')", timeout=40000); await page.evaluate("window.pkOpen=u=>{window.HW_URL=u}"); t = await page.inner_text("#view")
        await page.click("[data-hw=start]"); await page.wait_for_function(HW_READY, timeout=40000); await hw_answer(page, True); await page.wait_for_selector("#hwNm", timeout=20000)
        z = await page.evaluate("[localStorage.getItem(CONFIG.keys.pack),(sessionStorage.getItem(CONFIG.keys.pack)||'').includes('\"h\"')]"); await page.click("[data-hw=wa]"); u = await page.evaluate("decodeURIComponent(window.HW_URL)")
        ok("after the due date: open, marked, kept nowhere", "This was due" in t and "(after the due date)" in u and z == [None, False], [t[:200], u, z])
    except Exception as e:
        ok("after the due date: ran to the end", False, str(e).split("\n")[0])
    await ctx.close()


async def sfb_flows(browser, base, report):
    """SFB (small fixes batch): 1. a version of an episode resumes at its own idea, a parts link opens at the parts, the trail says the name;
    2. words typed in the top search while the app loads are kept and open their results; 3. the debug box: one line, unfolds and folds, remembered,
    never over the page (audited folded and unfolded on every class); 4. order-the-frames pictures: large, tap to enlarge and magnify, same spot when you switch, focus comes back."""
    ok = lambda name, good, detail=None: report["flows"].append({"flow": "SFB " + name, "ok": bool(good), "seen": "" if good else str(detail)[:400]})
    # 1. the fixture's cuts: Lesson idea 3 → General → Lesson
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True); page = await ctx.new_page()
    async def go(h, nav=True):
        if nav: await page.evaluate("h=>{window.PL_READY='';location.hash='#'+h}", h)
        await page.wait_for_function("h=>window.PL_READY===h", arg=h, timeout=30000)
        return await page.evaluate("({k:plIdeaAt(PL.play,PL.media.currentTime),t:PL.media.currentTime,crumb:document.querySelector('header.top').innerText,h1:document.querySelector('#plT').textContent,tab:document.title,head:document.querySelector('.pl-head').innerText})")
    await page.goto(f"{base}?test=1&debug=0&fixture=player#today"); await page.wait_for_function("window.PL_WATCH===true", timeout=30000)
    async def tap(c):   # the version buttons themselves, nothing saved by hand (G-Eng)
        await page.evaluate("window.PL_READY=''"); await page.click(f"#pl [data-pl=cut][data-c={c}]"); await page.wait_for_function("c=>window.PL_READY===`ep=S1E01&cut=${c}`", arg=c, timeout=30000)
        return await go(f"ep=S1E01&cut={c}", False)
    await go("ep=S1E01&cut=lesson&idea=S1E01.L.i03"); g = await tap("general"); b = await tap("lesson")
    ok("the Lesson opens at its own idea after the General was opened", g["k"] == 0 and b["k"] == 2, [g, b])
    await page.evaluate("location.hash='#today'"); await page.wait_for_timeout(300); await page.evaluate("(()=>{const s=plNewEp();delete s.at;state.player.S1E01=Object.assign(s,{cut:'lesson',idea:'S1E01.L.i03',v:'x'});})()")
    o1 = await go("ep=S1E01&cut=general"); o2 = await tap("lesson"); ok("a place saved before v63 survives opening another version first", o1["k"] == 0 and o2["k"] == 2, [o1, o2])
    ok("the player says the episode's name, not its id", b["h1"] and "S1E01" not in b["crumb"] + b["tab"] + b["head"] and b["h1"] in b["tab"], b)
    p = await page.evaluate("plCardMap().then(m=>{const o=Object.values(m).flat().find(x=>x.tier===1);return {h:plWatchHash(o),t:o.t}})")
    a = await go(p["h"]); pr = await page.evaluate("PL.play.primer"); ok("a parts link opens the video at the parts", pr["start"] <= a["t"] < pr["start"] + 0.2, [p, a["t"], pr["start"]])
    await ctx.close()
    # 2. saved state held back: the box is on screen, nothing listens yet
    for r, blur in (("cards", 0), ("map", 0), ("card=E05.01.01", 0), ("cards", 1)):
        ctx = await browser.new_context(viewport={"width": 1440, "height": 900}); page = await ctx.new_page(); await ctx.add_init_script(IDB_HOLD)
        await page.goto(f"{base}#{r}", wait_until="commit"); await page.wait_for_function("window.__idbHit>0", timeout=40000, polling=50)
        await page.click("#cmdq"); await page.keyboard.type("noto"); early = await page.evaluate("!window.BOOTED"); 
        if blur: await page.keyboard.type("chord"); await page.evaluate("document.activeElement.blur()")   # typed, then left the box before the app was ready
        await page.evaluate("window.__idbGo()")
        if not blur: await page.keyboard.type("chord", delay=60)
        await page.wait_for_function("window.BOOTED && MAPD && (MAPD.M || MAPD.err)", timeout=40000); await page.wait_for_timeout(900)
        s = await page.evaluate("({v:document.querySelector('#cmdq').value,h:location.hash,at:document.activeElement.id,n:[...document.querySelectorAll('#view .mv-body .mv-row')].filter(e=>e.getClientRects().length).length})")
        ok(f"words typed while the app loads are kept and show results (#{r}{', box left' if blur else ''})", early and s["v"] == "notochord" and s["h"] == "#map" and (blur or s["at"] == "cmdq") and 0 < s["n"] < 20, [early, s]); await ctx.close()
    # 3 + 4
    sem = asyncio.Semaphore(3)
    async def one(w, h, scr, touch, text):
        async with sem:
            at = f" at {w}x{h} {text}%"; tiny = text == 200 and min(w, h) <= 360   # the page audit does not cover this pair (older faults, logged by SFB): here only the box and the zoom are checked
            ctx = await browser.new_context(viewport={"width": w, "height": h}, screen={"width": scr[0], "height": scr[1]}, has_touch=touch, is_mobile=touch); page = await ctx.new_page()
            if text != 100: await ctx.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>{{document.documentElement.style.fontSize='{text}%';}});")
            try:
                BOX = "(()=>{const d=document.querySelector('#dbg').getBoundingClientRect(),t=document.querySelector('header.top').getBoundingClientRect(),v=document.querySelector('#view').getBoundingClientRect();return {open:DBG.open,h:d.height,b:d.bottom,t:t.bottom,v:v.top+scrollY,y:scrollY,exp:document.querySelector('#dbgB').getAttribute('aria-expanded'),cls:DEV.cls,bad:layoutAudit().map(i=>i.kind+': '+i.what)}})()"
                fit = lambda s: s["b"] <= s["t"] + 1 and s["v"] >= s["t"] - s["y"] - 1 and (tiny or not s["bad"])
                for r in ("card=E06.02.06", "scene=sc-E05.02.01"):
                    await page.goto("about:blank"); await page.goto(f"{base}?test=1#{r}")
                    await page.wait_for_function("window.BOOTED && window.VW_READY===true && !!document.querySelector('#dbg')", timeout=60000); await page.wait_for_timeout(700)
                    s = await page.evaluate(BOX); ok(f"debug box folded: one line in the top bar, nothing under it ({r.split('=')[0]})" + at, not s["open"] and s["h"] <= 24 * max(1, text / 100) + 1 and s["exp"] == "false" and fit(s), s)
                    await page.click("#dbg"); await page.wait_for_timeout(900); s = await page.evaluate(BOX)
                    ok(f"debug box unfolded: the page moves down ({r.split('=')[0]})" + at, s["open"] and s["h"] > 60 and s["exp"] == "true" and fit({**s, "bad": [x for x in s["bad"] if not x.startswith(("look-apart", "dock-away"))]}), s)   # unfolded on purpose, one tap from folded: it may take picture room (C13 holds folded), never cover
                    await page.reload(); await page.wait_for_function("window.BOOTED && !!document.querySelector('#dbg')", timeout=60000)
                    k = await page.evaluate("DBG.open"); await page.focus("#dbgB"); await page.keyboard.press("Enter"); await page.reload(); await page.wait_for_function("window.BOOTED && !!document.querySelector('#dbg')", timeout=60000)
                    ok(f"debug box: unfolded and folded (keyboard) both remembered ({r.split('=')[0]})" + at, k and not await page.evaluate("DBG.open"), k)
                await page.goto("about:blank"); await page.goto(f"{base}?test=1&debug=0#card=E06.02.06"); await page.wait_for_function("window.LN_READY==='card=E06.02.06' && window.VW_READY===true", timeout=60000)
                await page.evaluate("(()=>{const c=LN.open['E06.02.06'],k=LN.ck[c.id]=lnCkNew(c);k.i=c.checks.findIndex(q=>q.type==='frames')-1;lnPaint('check');lnCheckAct(c,'next');})()")
                await page.wait_for_function("(a=>a.length===3&&a.every(i=>i.complete&&i.naturalWidth>0))([...document.querySelectorAll('.ln-frames img[data-snap]')])", timeout=30000)
                f = await page.evaluate("({w:Math.min(...[...document.querySelectorAll('.ln-frames img')].map(i=>i.getBoundingClientRect().width)),li:document.querySelector('.ln-frames li').getBoundingClientRect().width,bad:layoutAudit().map(i=>i.kind+': '+i.what)})")
                ok("frames: each picture takes more than half its row" + at, (tiny or f["w"] >= min(400, .55 * f["li"]) and not f["bad"]), f)
                await page.click(".ln-frames .ln-zoomb >> nth=1"); await page.wait_for_timeout(400); await page.evaluate("Promise.all(document.querySelector('#lnZoom').getAnimations({subtree:true}).map(a=>a.finished.catch(()=>0)))")
                Z = "(()=>{const d=document.querySelector('#lnZoom'),q=s=>d.querySelector(s).getBoundingClientRect(),w=d.querySelector('#lnZoomW'),i=q('#lnZoomI'),x=q('[data-zx]'),r=d.getBoundingClientRect();return {open:d.open,name:d.querySelector('h2').textContent,alt:d.querySelector('img').alt,iw:i.width,nat:d.querySelector('img').naturalWidth,sl:w.scrollLeft,st:w.scrollTop,ww:w.clientWidth,on:x.top>=0&&x.bottom<=innerHeight&&x.right<=innerWidth,in:r.left>=0&&r.right<=innerWidth+1,small:[...d.querySelectorAll('button')].map(b=>b.getBoundingClientRect()).filter(b=>b.width<24||b.height<24).length}})()"
                z = await page.evaluate(Z); ok("frames: a tap enlarges the picture, Close on screen" + at, z["open"] and z["iw"] > f["w"] * 1.05 and z["nat"] == 1200 and z["on"] and z["in"] and not z["small"], [f["w"], z])
                await page.evaluate("document.querySelector('#lnZoomW').scrollIntoView({block:'nearest'})")
                xy = await page.evaluate("(()=>{const r=document.querySelector('#lnZoomI').getBoundingClientRect();return [r.x+r.width*.25,r.y+r.height*.47]})()"); await page.mouse.click(*xy); await page.click("#lnZoom [data-zm='1']"); await page.wait_for_timeout(300)
                a = await page.evaluate(Z); seen = {}
                for n in "ABC":
                    await page.click(f"#lnZoom [data-z]:has-text('Picture {n}')"); await page.wait_for_timeout(200)
                    seen[n] = await page.evaluate("(()=>{const w=document.querySelector('#lnZoomW'),im=document.querySelector('#lnZoomI'),c=document.createElement('canvas');c.width=300;c.height=200;const k=im.naturalWidth/im.getBoundingClientRect().width;c.getContext('2d').drawImage(im,w.scrollLeft*k,w.scrollTop*k,w.clientWidth*k,w.clientHeight*k,0,0,300,200);return {sl:w.scrollLeft,st:w.scrollTop,px:[...c.getContext('2d').getImageData(0,0,300,200).data]}})()")
                diff = lambda p, q: sum(1 for i in range(0, len(p["px"]), 4) if sum(abs(p["px"][i + j] - q["px"][i + j]) for j in range(3)) > 60) / 60000
                d = [round(diff(seen[p], seen[q]), 4) for p, q in ("AB", "AC", "BC")]
                ok("frames: magnified 4 times, the same spot in every picture, and no two look alike there" + at, abs(a["iw"] - 4 * a["ww"]) < 8 and a["nat"] == 2400 and all(abs(v["sl"] - a["sl"]) < 2 and abs(v["st"] - a["st"]) < 2 for v in seen.values()) and min(d) > .01, [a, d])
                await page.keyboard.press("Escape"); await page.wait_for_timeout(200); e = await page.evaluate("[document.querySelector('#lnZoom').open,document.activeElement.getAttribute('aria-label')]")
                ok("frames: Escape closes it, focus is back on the picture last looked at" + at, e == [False, "Enlarge Picture C"], e)
                # which is it: names carry a scale-bar value; the switch and the title stay whole, nothing over the picture (G-A11y)
                await page.goto("about:blank"); await page.goto(f"{base}?test=1&debug=0#card=E06.01.02"); await page.wait_for_function("window.LN_READY==='card=E06.01.02' && window.VW_READY===true", timeout=60000)
                await page.evaluate("(()=>{const c=LN.open['E06.01.02'],k=LN.ck[c.id]=lnCkNew(c);k.i=c.checks.findIndex(q=>q.type==='folded')-1;lnPaint('check');lnCheckAct(c,'next');})()")
                await page.wait_for_function("(a=>a.length>1&&a.every(i=>i.complete&&i.naturalWidth>0))([...document.querySelectorAll('#lnCheck img[data-snap]')])", timeout=30000)
                await page.click("#lnCheck .ln-zoomb >> nth=0"); await page.wait_for_timeout(400)
                q = await page.evaluate("""(()=>{const d=document.querySelector('#lnZoom'),R=e=>e.getBoundingClientRect(),w=R(d.querySelector('#lnZoomW')),r=R(d),over=[...d.querySelectorAll('button,h2,#lnZoomB')].filter(e=>{const b=R(e);return b.width&&b.left<w.right-1&&b.right>w.left+1&&b.top<w.bottom-1&&b.bottom>w.top+1}).length,
                  cut=[...d.querySelectorAll('button,h2')].filter(e=>{const b=R(e);return b.left<r.left||b.right>r.right+1||e.scrollWidth>e.clientWidth+1}).length,s=d.querySelector('.seg');return {over,cut,seg:s.scrollWidth-s.clientWidth,bar:d.querySelector('#lnZoomB').textContent,w:w.width}})()""")
                ok("which is it: the enlarged picture is clear of its names and buttons, none cut off" + at, not q["over"] and not q["cut"] and q["seg"] <= 1 and q["bar"] and q["w"] > 180, q)
            except Exception as e:
                ok("ran to the end" + at, False, str(e).split("\n")[0])
            await ctx.close()
    await asyncio.gather(*(one(*c) for c in SFB_SIZES))


SFB_SIZES = [   # EDIT (SFB): (w, h, screen, touch, text %) — every class, the smallest phones both ways, the owner's tablet, 125 / 200 % text
    (360, 640, (360, 640), True, 100), (360, 640, (360, 640), True, 200), (640, 360, (640, 360), True, 100), (640, 360, (640, 360), True, 200), (390, 844, (390, 844), True, 100), (390, 844, (390, 844), True, 125), (844, 390, (844, 390), True, 100), (820, 1180, (820, 1180), True, 100),
    (1024, 553, (1024, 640), True, 100), (600, 960, (600, 960), True, 100), (1440, 900, (1440, 900), False, 100), (1440, 900, (1440, 900), False, 200), (1000, 700, (1000, 700), False, 100)]


RESIZE_LOAD = [   # EDIT (RBL): (name, from, to, touch, class wanted after the resize)
    ("desktop → narrow", (1440, 900), (700, 900), False, "dev-tp"), ("narrow → desktop", (700, 900), (1440, 900), False, "dev-d"),
    ("phone turn", (390, 844), (844, 390), True, "dev-pl"), ("tablet turn", (820, 1180), (1180, 820), True, "dev-tl"),
    ("system light → dark", (1440, 900), None, False, "dev-d"),   # no resize: the device theme flips while the app loads (G-Eng r1)
]
RESIZE_LOAD_PREVIEW = ["10-today", "11-bookmap", "saved state"]   # EDIT: --preview holds only these
# storage held: indexedDB.open answers only after __idbGo() (all scripts are in, boot waits for the saved state)
IDB_HOLD = """(()=>{const o=IDBFactory.prototype.open;let go;const gate=new Promise(r=>go=r);window.__idbGo=()=>go();window.__idbHit=0;
  IDBFactory.prototype.open=function(...a){window.__idbHit++;const f={};gate.then(()=>{const q=o.apply(this,a);for(const k of ['success','error','upgradeneeded','blocked'])
    q.addEventListener(k,e=>{f.error=k==='error'?q.error:null;f.result=k==='error'?undefined:q.result;f.transaction=q.transaction;if(f['on'+k])f['on'+k](e);});});return f;};})()"""


async def resize_load_flows(browser, base, report, rounds=1, holds=None, jobs=4):
    """RBL: resize, turn or flip the system theme WHILE the app loads. Every script after 03-device.js is held back in turn (then the saved state, then the content files);
    the window changes class while it waits, and only then does it load. No lucky timing: the resize timer has run (the new class is on <html>)
    before the script is let go. Wanted: the right class at once, no script error, and the finished Today screen passes the audit."""
    import re
    report.setdefault("flows", [])
    names = re.findall(r'<script src="(src/js/[^"?]+)', (ROOT / "index.html").read_text(encoding="utf-8"))
    names = names[names.index("src/js/03-device.js") + 1:] + ["saved state", "content/E/"]
    if holds:
        names = [n for n in names if any(h in n for h in holds)]
    if not names:
        raise SystemExit("--hold matches no script")
    sem, bad, seen = asyncio.Semaphore(jobs), {}, {}

    async def one(name, a, b, touch, want, hold):
        async with sem:
            errs, gate, hit = [], asyncio.Event(), asyncio.Event()
            ctx = await browser.new_context(color_scheme="light", viewport={"width": a[0], "height": a[1]}, screen={"width": a[0], "height": a[1]}, has_touch=touch, is_mobile=touch)
            try:
                page = await ctx.new_page()
                page.on("pageerror", lambda e: errs.append(str(e)))
                page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
                idb = hold == "saved state"
                if idb:
                    await ctx.add_init_script(IDB_HOLD)
                else:
                    async def wait(route, *_):
                        hit.set(); await gate.wait(); await route.continue_()
                    await page.route(lambda u: hold in u, wait)
                await page.goto(f"{base}{'' if idb else '?test=1&debug=0'}#today", wait_until="commit")   # testing mode keeps no saved state, so that case runs without it
                if idb:
                    await page.wait_for_function("window.__idbHit>0", timeout=40000, polling=50)
                else:
                    await asyncio.wait_for(hit.wait(), 40)
                    # the browser asks for files ahead of time: wait until the page itself has reached the held tag, so every file before it has run (G-Eng r1)
                    await page.wait_for_function("h=>typeof DEV!=='undefined'&&(!h.endsWith('.js')||[...document.scripts].pop().src.includes(h))", arg=hold, timeout=40000, polling=50)
                if b:
                    await page.set_viewport_size({"width": b[0], "height": b[1]})
                    await page.wait_for_function(f"document.documentElement.classList.contains('{want}')", timeout=10000, polling=50)   # the resize timer ran while the file was held
                else:
                    await page.emulate_media(color_scheme="dark")
                    if await page.evaluate("typeof applyTheme==='function'"):   # 06-shell.js has run: its listener must have answered; before that, boot sets the theme
                        await page.wait_for_function("document.documentElement.dataset.theme==='dark'", timeout=10000, polling=50)
                early = await page.evaluate("!window.BOOTED")
                if idb:
                    await page.evaluate("window.__idbGo()")
                gate.set()
                await page.wait_for_function("window.BOOTED && MAPD && MAPD.M && window.PL_WATCH===true && !!document.querySelector('[data-entry] .pl-ebtns')", timeout=40000, polling=50)
                await page.wait_for_timeout(1300)   # past CONFIG.device.settleMs
                st = await page.evaluate("({cls:DEV.cls,ready:DEV.ready,screen:document.documentElement.dataset.screen,theme:document.documentElement.dataset.theme,held:DEV.held})")
                if not early and hold != "content/E/":
                    errs.append("the app had already started: nothing was held")
                if st["cls"] != want or not st["ready"] or st["screen"] != "today" or st["theme"] != ("light" if b else "dark"):
                    errs.append("state " + json.dumps(st))
                errs += [f"audit {i['kind']}: {i['what']}" for i in await page.evaluate("layoutAudit()")]
            except Exception as e:
                errs.append("load " + str(e).split("\n")[0])
            finally:
                gate.set()
                await ctx.close()
            seen[name] = seen.get(name, 0) + 1
            if errs:
                bad.setdefault(name, []).append(f"{hold.split('/')[-1] or hold}: {errs[0][:120]}")

    for r in range(rounds):
        await asyncio.gather(*(one(*c, h) for c in RESIZE_LOAD for h in names))
        if rounds > 1:
            print(f"resize while loading: round {r + 1}/{rounds}, {sum(seen.values())} loads, {sum(map(len, bad.values()))} bad", flush=True)
    for name, *_ in RESIZE_LOAD:
        report["flows"].append({"flow": f"RBL resize while loading: {name}, {seen[name]} loads", "ok": not bad.get(name), "seen": str(bad.get(name, ""))[:300]})


async def resize_load_only(rounds, holds):
    """--resize-load N: only the RBL flow, N rounds."""
    from playwright.async_api import async_playwright
    srv, base = serve(); report = {}
    async with async_playwright() as p:
        kw = {"args": ["--no-sandbox"] + os.environ.get("CHROME_ARGS", "").split()}
        if os.environ.get("CHROME"):
            kw["executable_path"] = os.environ["CHROME"]
        browser = await p.chromium.launch(**kw)
        await resize_load_flows(browser, base, report, rounds, holds)
        await browser.close()
    srv.shutdown()
    for f in report["flows"]:
        print("ok " if f["ok"] else "BAD", f["flow"], f["seen"])
    n = sum(not f["ok"] for f in report["flows"])
    print(f"{'FAIL' if n else 'PASS'}: resize while loading")
    return 1 if n else 0


async def tracker_flows(browser, base, report, vps):
    """W1: the step page keeps its place on rotate; the Map with Done + Ideas shown has no layout issue on any class."""
    report.setdefault("flows", [])
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    page = await ctx.new_page()
    await page.goto(f"{base}?test=1&debug=0#step=C1")
    await page.wait_for_function("window.TR_READY==='step=C1'", timeout=20000)
    await page.evaluate("scrollTo(0,500)")
    for vw, vh in [(844, 390), (390, 844)]:
        await page.set_viewport_size({"width": vw, "height": vh}); await page.wait_for_timeout(250)
        st = await page.evaluate("({h:location.hash, cls:DEV.cls, y:scrollY, t:document.querySelector('#cpT')&&document.querySelector('#cpT').textContent})")
        ok = st["h"] == "#step=C1" and st["cls"] == ("dev-pl" if vw > vh else "dev-p") and st["y"] > 0
        report["rotate"].append({"size": f"{vw}x{vh} step", "ok": ok, "h": st["h"], "cls": st["cls"]})
        if not ok:
            report["issues"].append({"kind": "rotate", "what": "step " + json.dumps(st), "at": f"{vw}x{vh}"})
    await ctx.close()
    seen = set()
    for kind, w, h in vps:
        touch = kind != "desktop"
        ctx = await browser.new_context(viewport={"width": w, "height": h}, has_touch=touch, is_mobile=touch)
        await ctx.add_init_script("sessionStorage.setItem('biostudio.tracker',JSON.stringify({done:true,ideas:true}))")
        page = await ctx.new_page()
        await page.goto(f"{base}?test=1&debug=0#progress")
        await page.wait_for_function("window.TR_READY==='progress' && document.querySelectorAll('.tr-node').length>20", timeout=20000)
        iss = await page.evaluate("layoutAudit()")
        cls = await page.evaluate("DEV.cls")
        for i in iss:
            report["issues"].append(dict(i, at=f"{w}x{h} progress (done shown)"))
        report["flows"].append({"flow": f"map with done shown {w}x{h}", "ok": not iss, "seen": len(iss)})
        if cls not in seen:
            seen.add(cls)
            path = Path(report.get("_out", "out/layout-check")) / "shots" / f"{cls}_{w}x{h}_progress-all.png"
            await page.screenshot(path=str(path), full_page=True)
            report.setdefault("_extra", []).append((cls, f"{w}×{h} progress (done shown)", str(path)))
        await ctx.close()


def contact(shots, out):
    from PIL import Image, ImageDraw
    for cls, items in shots.items():
        thumbs = []
        for label, path in items:
            im = Image.open(path).convert("RGB")
            tw = 300 if im.width <= 1000 else 420
            im = im.resize((tw, int(im.height * tw / im.width)))
            thumbs.append((label, im))
        cols = 6 if thumbs[0][1].width <= 300 else 4
        cw = max(t.width for _, t in thumbs) + 16
        rows = [thumbs[i:i + cols] for i in range(0, len(thumbs), cols)]
        H = sum(max(t.height for _, t in r) + 34 for r in rows) + 40
        sheet = Image.new("RGB", (cw * cols + 16, H), "#E9E8E3")
        d = ImageDraw.Draw(sheet)
        d.text((12, 10), f"Biology Studio · layout-check contact sheet · {cls}", fill="#111111")
        y = 36
        for r in rows:
            x = 12
            for label, t in r:
                d.text((x, y), label, fill="#111111")
                sheet.paste(t, (x, y + 16))
                x += cw
            y += max(t.height for _, t in r) + 34
        sheet.save(out / f"contact-{cls.replace(' ', '-')}.png", optimize=True)


def write_md(r, out, nvp, themes, texts, screens):
    kinds = {}
    for i in r["issues"]:
        kinds[i["kind"]] = kinds.get(i["kind"], 0) + 1
    ok_tests = sum(t["ok"] for t in r["tests"] or [])
    lines = [f"# Layout check — {r['started']}", "",
             f"{nvp} viewports × {len(themes)} themes × {len(texts)} text sizes × {len(screens)} screens = {len(r['runs'])} checks.",
             f"In-app tests: {ok_tests}/{len(r['tests'] or [])} ({r.get('tests3d', 0)} of them 3D engine tests) · rotate: {sum(x['ok'] for x in r['rotate'])}/{len(r['rotate'])} · flows: {sum(x['ok'] for x in r.get('flows', []))}/{len(r.get('flows', []))} · colour re-checks: {sum(c['ok'] for c in r['colours'])}/{len(r['colours'])}",
             "", "**Issues:** " + (", ".join(f"{k} {v}" for k, v in sorted(kinds.items())) if kinds else "none ✅"), ""]
    for i in r["issues"][:200]:
        lines.append(f"- `{i['kind']}` {i['what']} — {i['at']}")
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


SELFTEST_CHECKS = ["ctrl-overlap", "slider-label", "ring-touch", "pill-wrap", "stage-collide", "no-scroll-cue", "label-on-model", "frame-small", "guide-cover", "slider-crowd", "label-clip", "width-used", "page-scroll", "pane-empty", "sideways", "one-search", "look-apart", "look-apart-under", "pin-hidden", "dock-away", "ctrl-trapped", "sheet-over", "dock-tap", "dock-over", "dock-first", "check-cover"]   # EDIT: one case per check in selftest/cases.html


async def selftest():
    """D-087: every new audit check must flag its v18 case and pass its v19 case (tools/layout-check/selftest/cases.html)."""
    from playwright.async_api import async_playwright
    srv, base = serve()
    bad = 0
    async with async_playwright() as p:
        kw = {"args": ["--no-sandbox"]}
        if os.environ.get("CHROME"):
            kw["executable_path"] = os.environ["CHROME"]
        browser = await p.chromium.launch(**kw)
        for touch in (True, False):
            ctx = await browser.new_context(viewport={"width": 420, "height": 900}, has_touch=touch, is_mobile=touch, device_scale_factor=1)
            page = await ctx.new_page()
            await page.goto(base + "tools/layout-check/selftest/cases.html")
            await page.wait_for_function("typeof layoutAudit==='function'")
            if not touch:
                await page.add_style_tag(content=":root{--tap:36px}")
            for k in SELFTEST_CHECKS:
                for ver, want in (("v18", True), ("v19", False)):
                    kinds = await page.evaluate(f"layoutAudit(document.getElementById('{k}-{ver}')).map(i=>i.kind+': '+i.what)")
                    got = any(x.startswith(k.replace("-under", "") + ":") for x in kinds)   # look-apart-under = a control hidden behind the pinned visual itself
                    ok = got == want
                    bad += not ok
                    print(f"{'ok ' if ok else 'BAD'} {'touch' if touch else 'mouse'} {k} {ver}: {'flagged' if got else 'clean'} (want {'flagged' if want else 'clean'})" + ("" if ok else "  " + "; ".join(kinds)[:300]))
            await ctx.close()
        await browser.close()
    srv.shutdown()
    n = len(SELFTEST_CHECKS) * 4
    print(f"{'PASS' if not bad else 'FAIL'}: selftest {n - bad}/{n}")
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--preview", action="store_true", help="5 key sizes, light, 100 %% text")
    ap.add_argument("--only", choices=list(SCREENS), help="one screen")
    ap.add_argument("--debug", action="store_true", help="outline every box in the screenshots (for looking only: the outlines set off ring-touch)")
    ap.add_argument("--font", help="stress test: render with this font family (e.g. \"DejaVu Sans Mono\") — CI fonts can be wider than yours (V2)")
    ap.add_argument("--dry-run", action="store_true", help="print the plan, open nothing")
    ap.add_argument("--selftest", action="store_true", help="run each new audit check (D-087) on its v18 case (must fail) and v19 case (must pass)")
    ap.add_argument("--shard", type=int, metavar="K", help="CI: only shard K of the full run (tools/layout-check/shards.py has the list; needs its --merge afterwards)")
    ap.add_argument("--resize-load", type=int, metavar="N", help="RBL: only the resize-while-loading flow, N rounds")
    ap.add_argument("--hold", help="with --resize-load: only these files, comma-separated (e.g. 10-today,11-bookmap)")
    ap.add_argument("--out", default=str(ROOT / "out" / "layout-check"))
    a = ap.parse_args()
    if a.selftest:
        return asyncio.run(selftest())
    if (a.resize_load is not None and a.resize_load < 1) or (a.hold and a.resize_load is None):
        ap.error("--resize-load needs 1 round or more; --hold goes with --resize-load N")
    if a.resize_load and not a.dry_run:
        return asyncio.run(resize_load_only(a.resize_load, a.hold.split(",") if a.hold else None))
    a.units = None
    if a.shard is not None:
        if a.only or a.preview or a.resize_load:
            ap.error("--shard is a part of the full run: not with --only, --preview or --resize-load")
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import shards
        if not 1 <= a.shard <= shards.SHARDS:
            ap.error(f"--shard is 1 to {shards.SHARDS}")
        a.units = shards.partition()[a.shard - 1]
    vps = viewports(a.preview)
    if a.dry_run and a.shard:
        print(f"shard {a.shard}: {len(a.units)} units")
        print("\n".join(a.units))
        return 0
    if a.dry_run:
        print(f"{len(vps)} viewports:", ", ".join(f"{w}x{h}->{expected_class(k, w, h)}" for k, w, h in vps))
        if not a.preview:
            print(f"{len(REAL)} real tablets:", ", ".join(f"{w}x{h} on {sw}x{sh} ({why})->{expected_class(k, w, h, sw, sh)}" for k, w, h, sw, sh, why in REAL))
        print(f"big text {BIG_TEXT} on:", ", ".join(f"{w}x{h}" for k, w, h in BIG))
        print("screens:", ", ".join(SCREENS if not a.only else [a.only]))
        if a.resize_load or not a.only or a.only == "today":
            print(f"resize while loading (RBL, Today): {', '.join(c[0] for c in RESIZE_LOAD)}; held: {a.hold or (', '.join(RESIZE_LOAD_PREVIEW) if a.preview else 'every script after 03-device.js, the saved state, the content files')}; rounds: {a.resize_load or 1}")
        return 0
    r = asyncio.run(run(a))
    n = len(r["issues"])
    print((Path(a.out) / "report.md").read_text()[:3000])
    print(f"{'FAIL' if n else 'PASS'}: {n} issues · report {a.out}/report.md · contact sheets {a.out}/contact-*.png")
    return 1 if n else 0


if __name__ == "__main__":
    sys.exit(main())
