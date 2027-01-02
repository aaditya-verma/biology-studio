#!/usr/bin/env python3
"""Biology Studio — lecture-check (LEC1a; docs/lecture-spec.md). Every lecture in content/<book>/lectures/ against the lecture spec.

A lecture holds ids, titles, asks, the case, tags and the teacher's notes; facts, marks, cites and Checks stay on the cards.
Errors block (exit 1); warnings never fail. CI runs it on every push.

Run from the repo root:
  python tools/lecture-check/check.py                    # check every lecture
  python tools/lecture-check/check.py --only E06.L1 --debug
  python tools/lecture-check/check.py --preview          # the lecture as text, each line beside its fact (what G-Sci reads)
  python tools/lecture-check/check.py --guard E06.01.02#q1 --langman "p75" --moore "p380-381" --larsen "p107" --by "<name, role>" --only E06.L1
                                                         # owner guard (lecture-spec §5): no wrong option is any of the three books' account; pages only
  python tools/lecture-check/check.py --sign G-Sci --by "<name, role>" --only E06.L1 [--dry-run]   # record a gate pass on what the lecture reads today
  python tools/lecture-check/check.py --dry-run          # list the files, check nothing
  python tools/lecture-check/check.py --json             # machine-readable results
  python tools/lecture-check/check.py --selftest         # broken copies of a lecture must each raise their code
Owner doc: docs/lecture-spec.md. EDIT: limits in LIMITS, slide types in TYPES + KEYS, our own drawings in DRAWINGS, stage shapes for W-fit in STAGE.
Shares ref_item, digest and words with tools/board-check/check.py.
"""
import argparse, copy, datetime, importlib.util, json, re, subprocess, sys
from pathlib import Path
for _f in (sys.stdout, sys.stderr):   # Windows consoles default to cp1252; output prints → − ✔
    if hasattr(_f, "reconfigure"): _f.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[2]
_s = importlib.util.spec_from_file_location("board_check", ROOT / "tools" / "board-check" / "check.py")
BC = importlib.util.module_from_spec(_s); _s.loader.exec_module(BC)
ref_item, fact_text, words, digest, load_json = BC.ref_item, BC.fact_text, BC.words, BC.digest, BC.load_json
BASE, LECTURES, CONFIG_JS = BC.BASE, BC.BASE / "lectures", BC.CONFIG_JS

# EDIT: lecture-spec §2–§9
LIMITS = {"title": 6, "ask": 14, "line": 4, "case": 40, "note": 30, "tag": 14}
STATUSES = ("draft", "reviewed", "shipped")
GATES = ("G-Sci", "G-Learn", "G-Art", "G-Eng", "G-A11y")     # needed before a lecture leaves draft
TYPES = {"case", "video", "scene", "question", "diagram", "compare", "recap"}
DRAWINGS = {"hands": {"open", "edges-up", "joined-middle"}, "two-clocks": None}   # drawing: its states (two-clocks: its rows + gap)
NOT_TO_SCALE = {"hands"}                                     # drawings that need a "not to scale" tag (two-clocks is numbers on a line, not a body)
CHECK_TYPES = {"question": {"mcq", "folded"}, "recap": {"order"}}
SLAB = 0.02                                                  # thickest slice that may show open or closed (owner, 26 Dec 2026)
LINKS = "https://aaditya-verma.github.io/biology-studio/"
BOOKS = ("langman", "moore", "larsen")
STAGE = {"question": 1.0, "recap": 1.0}                      # stage width ÷ height on a projector, for W-fit (a picture beside the words) …
STAGE_FULL = 1.6                                             # … and at full width
FACE = re.compile(r"-cut$|^dermomyotome$|^somite-space$")    # anchors that exist on a cut face only (scene-spec §7)
LID = re.compile(r"^E\d\d\.L[1-9]\d?$")
SID, VID = re.compile(r"^s[1-9]\d?$"), re.compile(r"^V[1-9]\d?[a-z]?$")
CHECK = re.compile(r"^(E\d\d\.\d\d\.\d\d)#(q\d+)$")
NUM = "one two three four five six seven eight nine ten eleven twelve".split()
WEEKS = re.compile(r"\b(?:\d+|" + "|".join(NUM) + r") weeks?\b", re.I)
CLOCK = re.compile(r"after (?:her|the) last period|after fertili[sz]ation", re.I)
OPEN_Q = re.compile(r"\b(?:open|closed)\b|\ba tube yet\b", re.I)   # EDIT: how a slide asks open or closed
PLAIN = set("after ahead around because been being between called cannot come count days does ends follow form forms from gets have here just last like means most nearly next only open part runs second screen shut shuts some than that them then there these they third this tell tells today tube under usually what when where which with your".split())   # EDIT: everyday words W-key skips in a note
DBG = False

num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
is_str = lambda v: isinstance(v, str) and bool(v.strip())
strs = lambda v: isinstance(v, list) and all(is_str(x) for x in v)
objs = lambda v: isinstance(v, list) and all(isinstance(x, dict) for x in v)
# every key an object may have, its type, and ! = required: an unknown key is an error, so fact text can't slip in under a new name
S, N, B_, L, O, SL = is_str, num, lambda v: isinstance(v, bool), objs, lambda v: isinstance(v, dict), strs
ANY = lambda v: True
KEYS = {
    "lecture": {"spec!": N, "id!": S, "book!": S, "version!": N, "status!": S, "title!": S, "audience!": O, "goals!": L, "minutes!": N, "spare!": N, "views!": L,
                "slides!": L, "checkpoints!": L, "late!": L, "home!": O, "retired!": SL, "review!": O},
    "audience": {"level!": S, "year!": N, "class_max!": N, "codes!": SL}, "goal": {"text!": S, "card!": S},
    "view": {"id!": S, "scene!": S, "day": N, "cam!": O, "lock": B_, "mask_day": B_, "ends": B_},
    "cam": {"az": N, "el": N, "cut": O, "hide": SL, "show": SL, "see": O, "zoom": N, "at": ANY, "labels": SL}, "cut": {"on": B_, "axis": S, "at": N, "slab_mm": N},
    "slide": {"id!": S, "type!": S, "title!": S, "min!": N, "facts!": SL, "mix!": O, "terms!": lambda v: isinstance(v, list), "notes!": L, "steps": L,
              "tag": lambda v: is_str(v) or strs(v), "ask": S, "line": S, "keep": B_},
    "case": {"case!": S}, "video": {"clip!": O}, "scene": {}, "question": {"check!": S, "rounds!": N, "talk_min": N}, "diagram": {"draw!": S, "clocks": O}, "compare": {"stop!": S},
    "recap": {"check!": S, "show_order": lambda v: isinstance(v, list) and all(num(x) for x in v), "on_paper": B_, "qr": S},
    "clip": {"ep!": S, "cut!": S, "v!": S, "idea!": S, "from!": N, "to!": N}, "step-view": {"view!": S, "labels": SL}, "step-state": {"state!": S},
    "clocks": {"names!": SL, "rows!": L}, "row": {"id!": S, "label!": S, "lmp_weeks": N, "fert_day": N, "about": B_, "f": S, "case": S},
    "mix-ref": {"ref!": S, "as": S}, "mix-opt": {"opt!": S}, "mix-guess": {"guess!": S}, "term": {"word!": S, "card!": S},
    "note": {"k!": S, "t!": S, "f": SL, "when": S}, "checkpoint": {"after!": S, "min!": N}, "late": {"behind!": N, "skip!": SL, "one_vote": SL},
    "home": {"link!": lambda v: v is None or is_str(v), "scenes!": L, "cards!": SL, "checks!": SL, "handout!": S, "if_skipped!": O}, "hscene": {"id!": S, "day!": N},
}


def dbg(*a):
    if DBG:
        print("  ·", *a)


def config_lectures():
    """CONFIG.lectures list + live (which lectures the app knows, which learners see)"""
    m = re.search(r"\n  lectures:\{(.*?)\n  \},", CONFIG_JS.read_text(encoding="utf-8"), re.S)
    f = lambda k: re.findall(r"'([^']+)'", (re.search(k + r":\[([^\]]*)\]", m.group(1)) or [0, ""])[1]) if m else []
    return f("list"), f("live")


def load_world():
    lst, live = config_lectures()
    W = BC.load_world()
    W.update(list=lst, live=live, scenes={s["id"]: s for s in map(load_json, sorted(BC.SCENES.glob("sc-*.json")))},
             boards={b["id"]: b for b in map(load_json, sorted(BC.BOARDS.glob("E*.json")))}, index=load_json(ROOT / "content" / "structure-index.json")["structures"], play={})
    for p in sorted((BASE / "episodes").glob("*/play/index.json")):
        for cut, x in load_json(p)["cuts"].items():
            W["play"][(p.parent.parent.name, cut)] = load_json(p.parent / x["file"])
    return W


def check_item(W, ref):
    m = CHECK.match(ref) if isinstance(ref, str) else None
    return next((q for q in W["cards"].get(m.group(1), {}).get("checks", []) if q["id"] == m.group(2)), None) if m else None


def any_item(W, ref):
    return check_item(W, ref) or ref_item(W, ref)


def said(x):
    """everything a fact, mix-up or Check says, as text"""
    if "prompt" not in x:
        return fact_text(x)
    o = [v if isinstance(v, str) else v.get("text", "") for v in x.get("options", []) + x.get("items", [])]
    return " ".join([x["prompt"], *o, x.get("why", "")])


def find_stop(W, sid):
    return next((s for b in W["boards"].values() for s in b["stops"] if s["id"] == sid), None)


def stop_states(s):
    return {"base"} | {x["id"] for x in s.get("switches", [])}


def tags(s):
    t = s.get("tag")
    return [] if t is None else [t] if isinstance(t, str) else t


def shown_labels(v, step):
    return step["labels"] if "labels" in step else v["cam"].get("labels", [])


def class_text(L):
    """(where, kind, text): every word of its own that the class can see"""
    out = [(L["id"], "lecture", L["title"])]
    for s in L["slides"]:
        i = s["id"]
        out.append((i, "title", s["title"]))
        out += [(i, "tag", t) for t in tags(s)] + [(i, k, s[k]) for k in ("case", "ask", "line") if k in s]
        out += [(f"{i} {r['id']}", "label", r["label"]) for r in s.get("clocks", {}).get("rows", [])]
    return out


def own_text(L):
    """class text + what only the teacher reads"""
    out = class_text(L) + [(L["id"], "goal", g["text"]) for g in L["goals"]]
    for s in L["slides"]:
        out += [(f"{s['id']} note {n}", "note", x["t"]) for n, x in enumerate(s["notes"], 1)]
        out += [(f"{s['id']} mix", "mix", s["mix"][k]) for k in ("as", "guess") if k in s["mix"]]
        out += [(f"{s['id']} term", "term", t["word"]) for t in s["terms"] if isinstance(t, dict)]
    return out


def refs_of(L):
    """every (where, ref, kind) the lecture reads: kind = fact (shown as the slide's own), note, mix, check, clock"""
    out = []
    for s in L["slides"]:
        i = s["id"]
        out += [(i, r, "fact") for r in s["facts"]] + [(f"{i} note {n}", r, "note") for n, x in enumerate(s["notes"], 1) for r in x.get("f", [])]
        out += [(f"{i} mix", s["mix"]["ref"], "mix")] if "ref" in s["mix"] else []
        out += [(i, s["check"], "check")] if "check" in s else []
        out += [(f"{i} {r['id']}", r["f"], "clock") for r in s.get("clocks", {}).get("rows", []) if "f" in r]
    return out + [("home", r, "check") for r in L["home"]["checks"]]


def reads(W, L):
    """what a pass was given on: {id: hash} of every fact, mix-up, Check, board stop, scene version and clip"""
    R = {r: digest(any_item(W, r)) for _, r, _ in refs_of(L)}
    for s in L["slides"]:
        for sid in ([s["stop"]] if "stop" in s else []) + ([s["mix"]["opt"].split(".t")[0]] if "opt" in s["mix"] else []):
            R[sid] = digest(find_stop(W, sid))
        if "clip" in s:
            p = W["play"].get((s["clip"]["ep"], s["clip"]["cut"]), {})
            R[f"{s['clip']['ep']} {s['clip']['cut']}"] = digest([p.get("version"), p.get("ideas"), p.get("lines")])
    for sc in {v["scene"] for v in L["views"]} | {x["id"] for x in L["home"]["scenes"]}:
        R[sc] = digest(W["scenes"].get(sc, {}).get("version"))
    return R


def own_digest(L):
    return digest({k: v for k, v in L.items() if k not in ("review", "status", "version")})


def ids_of(L):
    return {s.get("id") for s in L.get("slides", [])} | {v.get("id") for v in L.get("views", [])}


def _check(W, L, stem, old, E, Wn):
    def keys(o, at, *kinds):
        ks = {k: f for kind in kinds for k, f in KEYS[kind].items()}
        names = {k.rstrip("!"): f for k, f in ks.items()}
        if not isinstance(o, dict):
            return E("E-schema", at, "must be an object") or False
        bad = False
        for k in o:
            if k not in names:
                bad = True; E("E-schema", at, f"unknown field “{k}”")
            elif not names[k](o[k]):
                bad = True; E("E-schema", at, f"“{k}” is empty or of the wrong type")
        for k in ks:
            if k.endswith("!") and k[:-1] not in o:
                bad = True; E("E-schema", at, f"“{k[:-1]}” is missing")
        return not bad

    # ── shape ──
    if not keys(L, stem, "lecture"):
        return
    keys(L["audience"], "audience", "audience"); keys(L["home"], "home", "home")
    for n, g in enumerate(L["goals"], 1):
        keys(g, f"goal {n}", "goal")
    if not 1 <= len(L["goals"]) <= 3:
        E("E-schema", stem, "1 to 3 goals")
    if L["status"] not in STATUSES:
        E("E-schema", stem, f"status must be one of {', '.join(STATUSES)}")
    for v in L["views"]:
        at = str(v.get("id")); keys(v, at, "view")
        if isinstance(v.get("cam"), dict):
            keys(v["cam"], at + " cam", "cam")
            if isinstance(v["cam"].get("cut"), dict):
                keys(v["cam"]["cut"], at + " cut", "cut")
    for s in L["slides"]:
        i, t = str(s.get("id")), s.get("type")
        if t not in TYPES:
            E("E-schema", i, f"slide type “{t}” is not one of {', '.join(sorted(TYPES))}"); continue
        keys(s, i, "slide", t)
        for st in s.get("steps") or []:
            keys(st, i + " step", "step-state" if t in ("diagram", "compare") else "step-view")
        if t in ("scene", "diagram", "compare") and not s.get("steps"):
            E("E-schema", i, "steps are missing")
        for n in s.get("notes") or []:
            keys(n, i + " note", "note")
            if n.get("k") not in ("fact", "ask", "do", "say"):
                E("E-schema", i + " note", "k must be fact, ask, do or say")
            if n.get("when") not in (None, "reveal"):
                E("E-schema", i + " note", "when can only be reveal")
        for x in s.get("terms") or []:
            if not is_str(x):
                keys(x, i + " term", "term")
        m = s.get("mix")
        if isinstance(m, dict):
            k = next((k for k in ("ref", "opt", "guess") if k in m), None)
            keys(m, i + " mix", "mix-" + k) if k else E("E-schema", i + " mix", "needs ref, opt or guess")
        if "clip" in s:
            keys(s["clip"], i + " clip", "clip")
        if t == "diagram":
            if s.get("draw") not in DRAWINGS:
                E("E-schema", i, f"drawing “{s.get('draw')}” is not one of {', '.join(sorted(DRAWINGS))}")
            elif (s["draw"] == "two-clocks") != ("clocks" in s):
                E("E-schema", i, "clocks belong to two-clocks, and it needs them")
            if isinstance(s.get("clocks"), dict) and keys(s["clocks"], i + " clocks", "clocks"):
                for r in s["clocks"]["rows"]:
                    keys(r, i + " row", "row")
                    if ("f" in r) == ("case" in r):
                        E("E-schema", i + " row", "a row has f (a fact) or case (the case slide), not both")
    for c in L["checkpoints"]:
        keys(c, "checkpoint", "checkpoint")
    for c in L["late"]:
        keys(c, "late", "late")
    for x in L["home"].get("scenes") or []:
        keys(x, "home scene", "hscene")
    if "E-schema" in E.seen:
        return   # the rest reads the fields checked above

    SL_, V = {s["id"]: s for s in L["slides"]}, {v["id"]: v for v in L["views"]}
    used = {}                                            # view id → the slides that open it
    for s in L["slides"]:
        for st in s.get("steps", []):
            if "view" in st:
                used.setdefault(st["view"], []).append(s)

    # ── ids (A2) and config ──
    if L["id"] != stem or not LID.match(L["id"]) or not stem.startswith(L["book"]):
        E("E-id", stem, f"id “{L['id']}” must be the file name, like E06.L1")
    for what, lst, pat in (("slide", L["slides"], SID), ("view", L["views"], VID)):
        ids = [x["id"] for x in lst]
        for x in sorted(set(ids)):
            if not pat.match(x):
                E("E-id", x, f"not a {what} id")
            if ids.count(x) > 1:
                E("E-id", x, f"{what} id used twice")
            if x in L["retired"]:
                E("E-id", x, "a retired id is used again")
    for x in L["retired"]:
        if not (SID.match(x) or VID.match(x)):
            E("E-id", stem, f"retired holds ids only, not “{x}”")
    if old:
        for x in sorted((ids_of(old) | set(old.get("retired", []))) - ids_of(L) - set(L["retired"])):
            E("E-id", x, "an id that was on main is gone: list it in retired")
    if stem not in W["list"]:
        E("E-config", stem, "not in CONFIG.lectures.list")
    if (stem in W["live"]) != (L["status"] == "shipped"):
        E("E-config", stem, f"status {L['status']} but {'in' if stem in W['live'] else 'not in'} CONFIG.lectures.live")

    # ── facts ──
    for at, r, kind in refs_of(L):
        x = any_item(W, r)
        if not x or (kind in ("fact", "clock") and "#f" not in r) or (kind == "mix" and "#m" not in r) or (kind == "check" and "#q" not in r):
            E("E-check" if kind == "check" else "E-fact", at, f"{r} does not exist" if not x else f"{r} is not a {kind}"); continue
        c = W["cards"][r.split("#")[0]]
        if c["status"] not in ("reviewed", "shipped"):
            E("E-fact", at, f"card {c['id']} is {c['status']}, not reviewed")
        if x.get("mark", "✔") in ("≈", "✚"):
            E("E-fact", at, f"{r} has mark {x['mark']}: not for a class")
        if x.get("where") == "more":
            E("E-fact", at, f"{r} is a More fact")
        dbg(at, r, "→", said(x)[:110])
    for s in L["slides"]:
        if "opt" in s["mix"]:
            m = re.match(r"^(E\d\d\.B\.s\d+)(\.t\d+)#(\d)$", s["mix"]["opt"]); st = find_stop(W, m.group(1)) if m else None
            q = next((q for q in (st or {}).get("test", []) if q["id"] == m.group(1) + m.group(2)), None) if m else None
            if not q or not 0 <= int(m.group(3)) < len(q.get("options", [])) or int(m.group(3)) == q["answer"]:
                E("E-fact", s["id"] + " mix", f"{s['mix']['opt']} is not a wrong option of a board question")
    for n, g in enumerate(L["goals"], 1):
        if g["card"] not in W["cards"]:
            E("E-term", f"goal {n}", f"card {g['card']} does not exist")

    # ── its own words ──
    for at, k, t in own_text(L):
        if any(m in t for m in BC.MARKS) or BC.CITE.search(t):
            E("E-text", at, f"a mark or a cite is typed in: “{t}”")
        lim = LIMITS.get({"lecture": "title"}.get(k, k))
        if lim and len(words(t)) > lim:
            E("E-words", at, f"{k} has {len(words(t))} words, limit {lim}")
        if k == "ask" and not t.rstrip().endswith("?"):
            E("E-text", at, "an ask ends with a question")
        if k == "line" and re.search(r"[.!?]$", t.strip()):
            E("E-text", at, "a line is a label, not a sentence")
    for at, k, t in class_text(L):
        if WEEKS.search(t) and not CLOCK.search(t):
            E("E-clock", at, f"“{WEEKS.search(t).group(0)}” without its clock (after her last period, after fertilization)")
    for s in L["slides"]:
        i = s["id"]
        if len(tags(s)) > 2:
            E("E-words", i, "more than two tags")
        sc = {V[st["view"]]["scene"] for st in s.get("steps", []) if st.get("view") in V}
        lo_hi = [(W["scenes"][x]["days"][0]["day"], W["scenes"][x]["days"][-1]["day"]) for x in sc if x in W["scenes"]]
        for n, x in enumerate(s["notes"], 1):
            at = f"{i} note {n}"
            if x["k"] == "fact" and not x.get("f"):
                E("E-note", at, "a fact note names its fact (f)")
            if x["k"] != "fact" and x.get("f"):
                E("E-note", at, "only a fact note has f")
            if x["k"] == "ask" and not x["t"].rstrip().endswith("?"):
                E("E-note", at, "an ask note ends with ?")
            if x["k"] in ("do", "say"):
                rest = re.sub(r"\bday (\d+)\b", lambda m: "" if any(a <= int(m.group(1)) <= b for a, b in lo_hi) else m.group(0), x["t"])
                if re.search(r"\d", rest):
                    E("E-note", at, "a do or say note holds no number except a day of its slide's scene")
            if x["k"] == "fact" and x.get("f") and all(any_item(W, r) for r in x["f"]):
                miss = [w for w in BC.missing_words(x["t"], " ".join(said(any_item(W, r)) for r in x["f"])) if w.isdigit() or len(w) > 3 and w.lower() not in PLAIN]
                if miss:
                    Wn("W-key", at, f"not in its facts: {', '.join(miss)} — G-Sci reads this one")
        if "guess" in s["mix"]:
            Wn("W-guess", i, f"a teaching guess: “{s['mix']['guess']}” — G-Learn reads this one")

    # ── saved views ──
    for v in L["views"]:
        i, c, S_ = v["id"], v["cam"], W["scenes"].get(v["scene"])
        if not S_:
            E("E-view", i, f"scene {v['scene']} does not exist"); continue
        for k in ("day", ):
            if k not in v:
                E("E-view", i, "the day is not written out")
        for k in ("az", "el", "cut", "hide", "zoom", "labels"):
            if k not in c:
                E("E-view", i, f"{k} is not written out")
        cut = c.get("cut", {})
        for k in ("on", "axis", "at", "slab_mm"):
            if k not in cut:
                E("E-view", i, f"cut.{k} is not written out")
        lays = {l["id"] for l in S_["layers"]}
        for k in ("hide", "show", "see"):
            for l in c.get(k, []):
                if l not in lays:
                    E("E-view", i, f"{k}: the scene has no layer “{l}”")
        days = [d["day"] for d in S_["days"]]
        if "day" in v and not days[0] <= v["day"] <= days[-1]:
            E("E-view", i, f"day {v['day']} is outside the scene ({days[0]}–{days[-1]})")
        for k, lo, hi in (("el", -89, 89), ("zoom", .35, 10), ("az", -360, 360)):
            if k in c and not lo <= c[k] <= hi:
                E("E-view", i, f"{k} {c[k]} is outside {lo} to {hi}")
        if cut.get("axis", "x") not in ("x", "y") or not -.9 <= cut.get("at", 0) <= .9 or not .002 <= cut.get("slab_mm", SLAB) <= .5:
            E("E-view", i, "cut is outside scene-spec §8b (axis x or y, at ±0.9, slab_mm 0.002–0.5)")
        for l, o in c.get("see", {}).items():
            if not num(o) or not .05 <= o <= 1:
                E("E-view", i, f"see {l}: opacity 0.05–1")
        if any(x[1] == "E-view" and x[2] == i for x in E.out):
            continue
        slides = used.get(i, [])
        if not slides:
            E("E-view", i, "no slide opens this view")
        q_use = [s for s in slides if s["type"] == "question"]
        for s in slides:
            for st in s["steps"]:
                if st.get("view") != i:
                    continue
                for t in shown_labels(v, st):
                    L_ = [l for l in S_["labels"] if l["text"] == t]
                    at = f"{s['id']} {i}"
                    if not L_:
                        E("E-label", at, f"the scene has no label “{t}”"); continue
                    L_ = [l for l in L_ if l.get("days", days)[0] <= v["day"] <= l.get("days", days)[-1] and bool(FACE.search(l.get("at", l["layer"]))) == cut["on"]]
                    if not L_:
                        E("E-label", at, f"“{t}” is not drawn on day {v['day']} with the cut {'on' if cut['on'] else 'off'}"); continue
                    off = set(c["hide"]) | {l["id"] for l in S_["layers"] if (l.get("on") is False or l.get("drill")) and l["id"] not in c.get("show", [])}
                    if all(l["layer"] in off for l in L_):
                        E("E-label", at, f"“{t}” stands on a hidden layer")
                if s in q_use:
                    if shown_labels(v, st):
                        E("E-leak", f"{s['id']} {i}", f"labels on a class question before the reveal: {', '.join(shown_labels(v, st))}")
            q = check_item(W, s.get("check"))
            asks = " ".join([s["title"], s.get("ask", "")] + ([q["prompt"]] + [o for o in q.get("options", []) if isinstance(o, str)] if q else []))
            if (OPEN_Q.search(asks) or v.get("mask_day")) and (not cut["on"] or cut["slab_mm"] > SLAB):
                E("E-slab", f"{s['id']} {i}", f"open or closed shows only on a cut at most {SLAB} mm thick (owner, 26 Dec 2026)")
            if v.get("mask_day"):
                for t in [s["title"], s.get("ask", ""), *tags(s)]:
                    if re.search(rf"\b{v['day']:g}\b", t):
                        E("E-leak", f"{s['id']} {i}", f"the hidden day stands in “{t}”")
            if not cut["on"]:
                D = S_["days"]; f = lambda k: next((a[k] + (b[k] - a[k]) * (v["day"] - a["day"]) / (b["day"] - a["day"]) for a, b in zip(D, D[1:]) if a["day"] <= v["day"] <= b["day"]), D[0][k])
                need, have = f("size_mm") / (f("fit_mm") / c["zoom"]), STAGE.get(s["type"], STAGE_FULL)
                if need > have:
                    Wn("W-fit", f"{s['id']} {i}", f"zoom {c['zoom']} needs a stage {need:.2f} times as wide as tall, this one is about {have}: it opens smaller")
        if q_use and not v.get("lock"):
            E("E-leak", i, "a view on a class question needs lock: true")
        if v.get("mask_day") and any(s not in q_use for s in slides):
            E("E-leak", i, "mask_day is for class-question slides only (RULES B2)")

    # ── slides by type ──
    for s in L["slides"]:
        i, t = s["id"], s["type"]
        for st in s.get("steps", []):
            if "view" in st and st["view"] not in V:
                E("E-view", i, f"view {st['view']} does not exist")
        if "check" in s:
            q = check_item(W, s["check"])
            if not q:
                continue
            if q["type"] not in CHECK_TYPES[t]:
                E("E-check", i, f"{s['check']} is {q['type']}; a {t} slide takes {' or '.join(sorted(CHECK_TYPES[t]))}")
            if t == "question" and s["rounds"] not in (1, 2):
                E("E-check", i, "rounds is 1 or 2")
            if t == "question" and (s["rounds"] == 2) != ("talk_min" in s):
                E("E-check", i, "two rounds need talk_min, one round has none")
            if q["type"] == "folded":
                vs = [V[x["view"]] for x in s.get("steps", []) if x["view"] in V]
                if len(vs) != len(q["items"]):
                    E("E-check", i, f"{len(vs)} pictures for {len(q['items'])} items")
                for n, (v, it) in enumerate(zip(vs, q["items"]), 1):
                    a, b = seen_by(W, v), shown_by(W, W["cards"][s["check"].split("#")[0]], it["show"])
                    if a != b:
                        E("E-check", i, f"picture {n} ({v['id']}) is not what the Check shows: {', '.join(k for k in b if a.get(k) != b[k])}")
            if q["type"] == "order":
                so, n = s.get("show_order"), len(q["options"])
                if so is None or so == list(range(1, n + 1)):
                    E("E-leak", i, "the card lists the right order: show_order must mix it")
                elif sorted(so) != list(range(1, n + 1)):
                    E("E-check", i, f"show_order must hold 1 to {n} once each")
            g = (L["review"].get("guard") or {}).get(s["check"])
            if not isinstance(g, dict) or set(g) != {*BOOKS, "by", "date", "hash"} or not all(re.search(r"\d", str(g[b])) and len(str(g[b])) <= 60 for b in BOOKS):
                E("E-guard", i, f"{s['check']} has no signed owner guard (a page in each of the three books): --guard")
            elif g["hash"] != digest(q):
                E("E-guard", i, f"{s['check']} changed after its guard was signed")
        if t == "compare":
            st = find_stop(W, s["stop"])
            if not st or st["type"] != "switch":
                E("E-stop", i, f"{s['stop']} is not a board stop with states")
            else:
                for x in s["steps"]:
                    if x["state"] not in stop_states(st):
                        E("E-stop", i, f"{s['stop']} has no state “{x['state']}”")
                if L["status"] == "shipped" and W["boards"][s["stop"].split(".")[0]]["status"] == "draft":
                    E("E-stop", i, "the board is still a draft")
        if t == "diagram":
            states = DRAWINGS[s["draw"]] or {r["id"] for r in s["clocks"]["rows"]} | {"gap"}
            for x in s["steps"]:
                if x["state"] not in states:
                    E("E-schema", i, f"{s['draw']} has no state “{x['state']}”")
        if t == "video":
            clip(W, s, E)
        if "clocks" in s:
            if len(s["clocks"]["names"]) != 2 or not re.search("after the last period", s["clocks"]["names"][0]) or not re.search("after fertilization", s["clocks"]["names"][1]):
                E("E-clock", i, "two clocks, each with its full name: … after the last period, … after fertilization")
            for r in s["clocks"]["rows"]:
                at = f"{i} {r['id']}"
                if "lmp_weeks" not in r or "fert_day" not in r:
                    E("E-clock", at, "a row stands on both clocks"); continue
                if r["lmp_weeks"] * 7 - 14 != r["fert_day"]:
                    E("E-clock", at, f"{r['lmp_weeks']} weeks after the last period is day {r['lmp_weeks'] * 7 - 14} after fertilization, not {r['fert_day']}")
                x = ref_item(W, r.get("f"))
                for n in (r["lmp_weeks"], r["fert_day"]) if x else ():
                    if not re.search(rf"\b{n:g}\b", fact_text(x)):
                        E("E-clock", at, f"{n:g} is not in {r['f']}")
                if "case" in r and SL_.get(r["case"], {}).get("type") != "case":
                    E("E-clock", at, f"{r['case']} is not the case slide")
        low = " · ".join(tags(s)).lower()
        if (t == "case" or any("case" in r for r in s.get("clocks", {}).get("rows", []))) and "example case" not in low:
            E("E-tag", i, "needs the tag “Example case”")
        if (t == "compare" or s.get("draw") in NOT_TO_SCALE) and "not to scale" not in low:
            E("E-tag", i, "a drawing says that it is not to scale")
        for x in s["terms"]:
            if isinstance(x, dict):
                if x["card"] not in W["cards"]:
                    E("E-term", i, f"card {x['card']} does not exist")
                continue
            e = W["index"].get(x)
            if not e or not any(k["card"] in W["cards"] for k in e.get("teach", [])):
                E("E-term", i, f"{x} is not in the structure index or no card teaches it")
            elif e.get("differs"):
                Wn("W-disputed", i, f"{x} has a Books differ row — G-Sci reads this one")

    # ── time ──
    if sum(s["min"] for s in L["slides"]) + L["spare"] != L["minutes"]:
        E("E-time", stem, f"slides {sum(s['min'] for s in L['slides'])} + spare {L['spare']} ≠ {L['minutes']} minutes")
    run, tot = {}, 0
    for s in L["slides"]:
        tot += s["min"]; run[s["id"]] = tot
    for c in L["checkpoints"]:
        if run.get(c["after"]) != c["min"]:
            E("E-time", f"checkpoint {c['after']}", f"{c['min']} is not the running total ({run.get(c['after'])})")
    for c in L["late"]:
        at, saved = f"late {c['behind']}", 0
        for x in c["skip"]:
            if x not in SL_:
                E("E-time", at, f"slide {x} does not exist")
            elif SL_[x].get("keep"):
                E("E-time", at, f"{x} is a kept slide")
            else:
                saved += SL_[x]["min"]
        for x in c.get("one_vote", []):
            if x in c["skip"] or SL_.get(x, {}).get("rounds") != 2:
                E("E-time", at, f"{x} has no second vote to drop")
            else:
                saved += SL_[x].get("talk_min", 0)
        if saved < c["behind"]:
            E("E-time", at, f"saves {saved} of {c['behind']} minutes")

    # ── home ──
    H = L["home"]
    for x in H["cards"]:
        if x not in W["cards"]:
            E("E-home", "home", f"card {x} does not exist")
    for x in H["scenes"]:
        d = W["scenes"].get(x["id"], {}).get("days")
        if not d or not d[0]["day"] <= x["day"] <= d[-1]["day"]:
            E("E-home", "home", f"{x['id']} day {x['day']} does not exist")
    if not 1 <= len(H["checks"]) <= 10:
        E("E-home", "home", "1 to 10 Checks")
    if H["link"] is not None and not H["link"].startswith(LINKS):
        E("E-home", "home", f"link must start with {LINKS}")
    for k, x in H["if_skipped"].items():
        if k not in SL_ or not (x == "handout" or x in W["cards"] or check_item(W, x)):
            E("E-home", "home", f"if_skipped {k}: {x} does not exist")

    # ── passes ──
    R = L["review"]
    for k in R:
        if k not in (*GATES, "guard"):
            E("E-review", k, "unknown gate")
    bad = any(x[1] in ("E-fact", "E-check", "E-stop", "E-clip") for x in E.out)
    now = None if bad else reads(W, L)
    for g in GATES:
        r = R.get(g)
        if not r:
            if L["status"] != "draft":
                E("E-review", g, f"a {L['status']} lecture needs this pass")
            continue
        if not isinstance(r, dict) or set(r) != {"by", "date", "own", "read"}:
            E("E-review", g, "a pass holds by, date, own, read"); continue
        ch = (["its own words"] if r["own"] != own_digest(L) else []) + ([k for k in sorted({*now, *r["read"]}) if now.get(k) != r["read"].get(k)] if now is not None else ["a broken reference"])
        if ch:
            E("E-review", g, "older than what it read: " + ", ".join(ch))


def shown_by(W, card, show):
    """the view a Check opens, in one shape"""
    S_ = W["scenes"][card["scene"]["id"] if isinstance(card.get("scene"), dict) else card["scene"]]
    v = next((v for v in S_["views"] if v["id"] == show.get("view")), None)
    c = {**S_["cut"], **show.get("cut", {})}
    return {"scene": S_["id"], "day": show["day"], "angle": (v["azimuth_deg"], v["elevation_deg"]) if v else None, "cut": (c["on"], c["axis"], c["at"]), "slab": c.get("slab_mm"), "zoom": show.get("zoom", 1)}


def seen_by(W, v):
    c = v["cam"]; k = c.get("cut", {})
    return {"scene": v["scene"], "day": v.get("day"), "angle": (c.get("az"), c.get("el")), "cut": (k.get("on"), k.get("axis"), k.get("at")), "slab": k.get("slab_mm"), "zoom": c.get("zoom")}


def clip(W, s, E):
    c, i = s["clip"], s["id"]
    p = W["play"].get((c["ep"], c["cut"]))
    if not p or p["version"] != c["v"] or p.get("fixture"):
        return E("E-clip", i, f"{c['ep']} {c['cut']} v{c['v']} is not published")
    idea = next((x for x in p["ideas"] if x["id"] == c["idea"]), None)
    if not idea:
        return E("E-clip", i, f"idea {c['idea']} does not exist")
    if not idea["start"] - .01 <= c["from"] < c["to"] <= idea["end"] + .01:
        E("E-clip", i, f"{c['from']}–{c['to']} is not inside {c['idea']} ({idea['start']}–{idea['end']})")
    for l in p["lines"]:
        for k in ("from", "to"):
            if l["start"] + .01 < c[k] < l["end"] - .01:
                E("E-clip", i, f"{k} {c[k]} cuts the spoken line {l['id']} ({l['start']}–{l['end']})")


def run_check(W, L, stem, old=None):
    out = []

    def E(code, at, msg):
        E.seen.add(code); out.append(("E", code, at, msg))
    E.seen, E.out = set(), out
    try:
        _check(W, L, stem, old, E, lambda code, at, msg: out.append(("W", code, at, msg)))
    except (KeyError, TypeError, AttributeError, IndexError, ValueError) as e:
        out.append(("E", "E-schema", stem, f"cannot read the lecture: {type(e).__name__} {e}"))
    return out


def committed(p):
    """every slide and view id this lecture ever had in the history at hand (CI fetches two commits; a local run sees them all)"""
    rel, ids = p.relative_to(ROOT).as_posix(), set()
    git = lambda *x: subprocess.run(["git", "-C", str(ROOT), *x], capture_output=True)
    for rev in git("log", "--format=%H", "--", rel).stdout.decode().split():
        r = git("show", f"{rev}:{rel}")
        if not r.returncode:
            o = json.loads(r.stdout.decode("utf-8")); ids |= ids_of(o) | set(o.get("retired") or [])
    return {"retired": sorted(ids)} if ids else None


def preview(W, L):
    V = {v["id"]: v for v in L["views"]}
    print(f"\n{L['id']} · {L['status']} · v{L['version']} · {L['title']} · {L['minutes']} min")
    for g in L["goals"]:
        print(f"  goal: {g['text']} ({g['card']})")
    for n, s in enumerate(L["slides"], 1):
        print(f"\n{n}. {s['id']} [{s['type']}] {s['title']} · {s['min']} min{' · kept' if s.get('keep') else ''}")
        for t in tags(s):
            print(f"  tag: {t}")
        for k in ("case", "ask", "line"):
            if k in s:
                print(f"  {k}: {s[k]}")
        for st in s.get("steps", []):
            if "view" in st:
                v = V[st["view"]]; c = v["cam"]
                print(f"  view {v['id']}: {v['scene']} day {v['day']}, {c['az']}/{c['el']}, cut {'on' if c['cut']['on'] else 'off'} {c['cut']['slab_mm']} mm, hides {', '.join(c['hide']) or 'nothing'}, "
                      f"labels {', '.join(shown_labels(v, st)) or 'none'}{''.join(' · ' + k for k in ('lock', 'mask_day', 'ends') if v.get(k))}")
            else:
                print(f"  state: {st['state']}")
        if "check" in s:
            q = check_item(W, s["check"]); print(f"  asks {s['check']} [{q['type']}]: {q['prompt']}")
            for a, o in enumerate(s.get("show_order") or range(1, len(q["options"]) + 1)):
                print(f"    {'ABCDEF'[a]}  {q['options'][o - 1]}{'  ← right' if q.get('answer') == o - 1 else ''}")
            for it in q.get("items", []):
                print(f"    picture: {it['text']} → {q['options'][it['answer']]}")
            print(f"    why: {q['why']}")
        for r in s.get("clocks", {}).get("rows", []):
            print(f"  clock: {r['label']} = {r['lmp_weeks']} {s['clocks']['names'][0]} = {r['fert_day']} {s['clocks']['names'][1]}")
        for r in s["facts"]:
            x = ref_item(W, r); print(f"  fact {r} {x['mark']} {fact_text(x)} ({x['cite']})")
        m = s["mix"]; x = ref_item(W, m.get("ref"))
        print("  mix-up:", m.get("guess") and f"guess: {m['guess']}" or m.get("opt") or f"{m['ref']} {m.get('as', '')} {x['mark']} {fact_text(x)}")
        for x in s["notes"]:
            print(f"  note {x['k']}{' (after the reveal)' if x.get('when') else ''}: {x['t']}")
            for r in x.get("f", []):
                print(f"       {r}: {said(any_item(W, r))}")


def sign(W, p, by, dry, gate=None, guard=None, pages=None):
    L = load_json(p); L2 = copy.deepcopy(L); today = datetime.date.today().isoformat()
    if guard:
        q = check_item(W, guard)
        if guard not in [s.get("check") for s in L["slides"]] or not all(re.search(r"\d", x or "") for x in pages.values()):
            print("--guard needs a Check of this lecture and a page in each of the three books"); return 1
        L2["review"].setdefault("guard", {})[guard] = {**pages, "by": by, "date": today, "hash": digest(q)}
    else:
        L2["review"].pop(gate, None)
        bad = [x for x in run_check(W, L2, p.stem, committed(p)) if x[0] == "E" and not (x[1] == "E-review" and x[2] in GATES)]
        if bad:
            print("not signed, fix these first:", *[f"  {c} {at}: {m}" for _, c, at, m in bad], sep="\n"); return 1
        L2["review"][gate] = {"by": by, "date": today, "own": own_digest(L2), "read": reads(W, L2)}
    print("would sign" if dry else "signed", guard or gate, "on", p.stem)
    if not dry:
        # only the review object is rewritten, so the lecture's own lines stay byte for byte
        t = p.read_text(encoding="utf-8"); m = list(re.finditer(r'"review":\s*', t))[-1]
        end = m.end() + json.JSONDecoder().raw_decode(t[m.end():])[1]
        t = t[:m.end()] + json.dumps(L2["review"], ensure_ascii=False, indent=1).replace("\n", "\n ") + t[end:]
        if json.loads(t) != L2:
            print("could not rewrite the review safely; nothing saved"); return 1
        p.write_text(t, encoding="utf-8", newline="\n")
    return 0


def selftest():
    W, stem = load_world(), "E06.L1"
    G = load_json(LECTURES / f"{stem}.json"); W["list"], W["live"] = [stem], []
    G["status"] = "draft"; G["review"] = {"guard": {s["check"]: {"langman": "p1", "moore": "p1", "larsen": "p1", "by": "selftest", "date": "2026-01-01", "hash": digest(check_item(W, s["check"]))} for s in G["slides"] if "check" in s}}
    base = [x for x in run_check(W, G, stem, G) if x[0] == "E"]
    ok = not base
    print("PASS" if ok else "FAIL", "the good lecture has no errors", base or "")
    if not ok:
        return 1
    v = lambda L, i: next(x for x in L["views"] if x["id"] == i)
    s = lambda L, i: next(x for x in L["slides"] if x["id"] == i)
    signed = lambda L, w: L["review"].update({"G-Sci": {"by": "x", "date": "2026-01-01", "own": own_digest(L), "read": reads(w, L)}})
    cases = [   # the 20 of handoff lec1/lecture-check.md, in its order, then a few more
        ("q5's first picture on day 24", "E-check", lambda L, w: v(L, "V7a").update(day=24)),
        ("a thick slice on closed or open", "E-slab", lambda L, w: v(L, "V7a")["cam"]["cut"].update(slab_mm=.25)),
        ("the answer as a label on a question", "E-leak", lambda L, w: v(L, "V3")["cam"].update(labels=["First join"])),
        ("a question view without lock", "E-leak", lambda L, w: v(L, "V3").pop("lock")),
        ("a label not drawn that day", "E-label", lambda L, w: v(L, "V5")["cam"].update(labels=["First join"])),
        ("a layer the scene lacks", "E-view", lambda L, w: v(L, "V4")["cam"].update(hide=["endo"])),
        ("a beyond-the-book fact", "E-fact", lambda L, w: s(L, "s5")["facts"].append("E06.01.02#f8")),
        ("a cite typed into a note", "E-text", lambda L, w: s(L, "s5")["notes"][4].update(t="Closed by about day 25 E06.01")),
        ("a clip that cuts a spoken line", "E-clip", lambda L, w: s(L, "s2")["clip"].update(to=118)),
        ("two clocks that disagree", "E-clock", lambda L, w: s(L, "s12")["clocks"]["rows"][1].update(fert_day=56)),
        ("weeks without their clock", "E-clock", lambda L, w: s(L, "s12").update(title="She started at 8 weeks")),
        ("a case without its tag", "E-tag", lambda L, w: s(L, "s1").pop("tag")),
        ("a kept slide in a skip list", "E-time", lambda L, w: L["late"][0]["skip"].append("s6")),
        ("minutes that do not add up", "E-time", lambda L, w: s(L, "s8").update(min=6)),
        ("fact text under a new field", "E-schema", lambda L, w: s(L, "s6").update(text="The folds meet in the neck.")),
        ("a slide deleted, not retired", "E-id", lambda L, w: (L["slides"].remove(s(L, "s7")), L.update(spare=5))),
        ("a fact changed after G-Sci", "E-review", lambda L, w: (signed(L, w), ref_item(w, "E06.01.03#f7").update(text=fact_text(ref_item(w, "E06.01.03#f7")).replace("often", "usually")))),
        ("an option changed after the guard", "E-guard", lambda L, w: check_item(w, "E06.01.02#q1")["options"].__setitem__(0, "At the top end")),
        ("the card's own order on screen", "E-leak", lambda L, w: s(L, "s13").update(show_order=[1, 2, 3])),
        ("a hidden day off a question slide", "E-leak", lambda L, w: v(L, "V5").update(mask_day=True)),
        # more
        ("no guard", "E-guard", lambda L, w: L["review"].clear()),
        ("a reviewed lecture without passes", "E-review", lambda L, w: L.update(status="reviewed")),
        ("live but a draft", "E-config", lambda L, w: w.update(live=[stem])),
        ("an unknown board state", "E-stop", lambda L, w: s(L, "s10")["steps"][1].update(state="middle")),
        ("a term no card teaches", "E-term", lambda L, w: s(L, "s4")["terms"].append("st.nothing")),
        ("a title of seven words", "E-words", lambda L, w: s(L, "s6").update(title="The first join is in the neck")),
        ("a fact note without its fact", "E-note", lambda L, w: s(L, "s6")["notes"][0].pop("f")),
        ("a number in a stage direction", "E-note", lambda L, w: s(L, "s7")["notes"][0].update(t="Wait for 30 seconds.")),
        ("a home Check that does not exist", "E-check", lambda L, w: L["home"]["checks"].append("E06.01.02#q99")),
        ("a link to another site", "E-home", lambda L, w: L["home"].update(link="https://example.org/")),
        ("a label on a layer that starts switched off", "E-label", lambda L, w: [l.__setitem__("on", False) for l in w["scenes"][v(L, "V4")["scene"]]["layers"] if l["id"] == "somites"]),
        ("a label on a hidden layer", "E-label", lambda L, w: v(L, "V4")["cam"].update(hide=["somites"])),
        ("a view without its slab", "E-view", lambda L, w: v(L, "V4")["cam"]["cut"].pop("slab_mm")),
        ("the hidden day in the ask", "E-leak", lambda L, w: s(L, "s9").update(ask="Is it closed on day 24?")),
    ]
    n = 0
    for name, code, f in cases:
        L, W2 = copy.deepcopy(G), copy.deepcopy(W)
        f(L, W2); got = {x[1] for x in run_check(W2, L, stem, G) if x[0] == "E"}
        good = code in got; n += good; ok = ok and good
        print("PASS" if good else "FAIL", code, name, "" if good else f"got {sorted(got)}")
    L = copy.deepcopy(G); signed(L, W)
    good = not [x for x in run_check(W, L, stem, G) if x[0] == "E"]; ok = ok and good
    print("PASS" if good else "FAIL", "a fresh pass is not out of date")
    print(f"{'PASS' if ok else 'FAIL'}: lecture-check selftest, {n}/{len(cases)} broken lectures caught")
    return 0 if ok else 1


def main():
    global DBG
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", metavar="ID", help="one lecture (E06.L1)")
    for f, h in (("debug", "print every fact the lecture reads"), ("preview", "the lecture as text"), ("dry-run", "list or show, change nothing"), ("json", "machine-readable"), ("selftest", "broken lectures must fail")):
        ap.add_argument("--" + f, action="store_true", help=h)
    ap.add_argument("--sign", choices=GATES); ap.add_argument("--guard", metavar="CHECK"); ap.add_argument("--by")
    for b in BOOKS:
        ap.add_argument("--" + b, metavar="PAGES")
    a = ap.parse_args(); DBG = a.debug
    if a.selftest:
        return selftest()
    files = [p for p in sorted(LECTURES.glob("*.json")) if not a.only or p.stem == a.only]
    if a.only and not files:
        print(f"no lecture {a.only}"); return 2
    if a.sign or a.guard:
        if not a.by or len(files) != 1:
            print("--sign and --guard need --by and one lecture (--only)"); return 2
        return sign(load_world(), files[0], a.by, a.dry_run, a.sign, a.guard, {b: getattr(a, b) for b in BOOKS})
    if a.dry_run:
        print(*[p.relative_to(ROOT).as_posix() for p in files], sep="\n"); return 0
    W, res = load_world(), {}
    for p in files:
        L = load_json(p)
        if a.preview:
            preview(W, L); continue
        res[p.stem] = run_check(W, L, p.stem, committed(p))
    for x in [] if a.only else sorted({*W["list"], *W["live"]} - {p.stem for p in files}):
        res[x] = [("E", "E-config", x, "in CONFIG.lectures but there is no file")]
    if a.preview:
        return 0
    errs, warns = ([x for r in res.values() for x in r if x[0] == k] for k in "EW")
    if a.json:
        print(json.dumps({k: [dict(zip(("level", "code", "at", "msg"), x)) for x in r] for k, r in res.items()}, ensure_ascii=False, indent=1))
    else:
        for k, r in res.items():
            for lv, code, at, msg in r:
                print(f"{'ERROR' if lv == 'E' else 'warn '} {k} {code} {at}: {msg}")
        print(f"{'FAIL' if errs else 'PASS'}: {len(files)} lecture(s), {len(errs)} errors, {len(warns)} warnings")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
