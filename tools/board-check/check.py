#!/usr/bin/env python3
"""Biology Studio — board-check (RULES C3; docs/board-spec.md §4). Every chapter board in content/<book>/boards/ against the board spec.

A board holds ids, titles, questions and labels of 4 words or fewer; the facts, marks and cites stay on the cards.
Errors block (exit 1); warnings never fail. CI runs it on every push.

Run from the repo root:
  python tools/board-check/check.py                  # check every board
  python tools/board-check/check.py --only E06 --debug
  python tools/board-check/check.py --preview        # the board as text, each label beside its fact (what G-Sci reads)
  python tools/board-check/check.py --sign G-Sci --by "<name, role>" --only E06 [--dry-run]   # record a gate pass on today's facts
  python tools/board-check/check.py --dry-run        # list the files, check nothing
  python tools/board-check/check.py --json           # machine-readable results
  python tools/board-check/check.py --selftest       # broken copies of a board must each raise their code
Owner doc: docs/board-spec.md. EDIT: limits in LIMITS, verbs a question may start with in VERBS, words the key-word test skips in SKIP.
"""
import argparse, copy, datetime, hashlib, json, re, subprocess, sys
from pathlib import Path
for _f in (sys.stdout, sys.stderr):   # Windows consoles default to cp1252; output prints → − ✔
    if hasattr(_f, "reconfigure"): _f.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[2]
BOOK = "E"
BASE = ROOT / "content" / BOOK
BOARDS, CARDS, SCENES = BASE / "boards", BASE / "cards", BASE / "scenes"
CONFIG_JS = ROOT / "src" / "js" / "02-config.js"

# EDIT: board-spec §2–§5
LIMITS = {"label": 4, "title": 6, "ask": 14, "options": (3, 4), "branches": (2, 6), "groups": (2, 6), "pics": (3, 3), "switches": (1, 3), "nodes": (3, 6)}
VERBS = {"move", "tap", "pick", "switch", "turn", "choose", "drag"}
STATUSES = ("draft", "reviewed", "shipped")
GATES = ("G-Sci", "G-Learn", "G-Art")              # needed before a board leaves draft
LAYERS = {"epi", "hypo", "ecto", "meso", "endo", "crest", "ctx"}
DRAWINGS = {"neural-back"}                         # drawn by bdBack() in src/js/25-board.js
TYPES = {"chain", "fate", "switch", "pick"}
LATER = {"day", "slice"}                           # CB2
KINDS = {"mcq", "pick"}
LATER_KINDS = {"day", "tap"}
ANCHORS = {"head", "tail"}
END_WORDS = {"head": r"\b(head|cranial)\b", "tail": r"\b(tail|lower|caudal)\b"}   # EDIT: how a label names an end of the back view
LAYER_WORD = {"epi": "epiblast", "hypo": "hypoblast", "ecto": "ectoderm", "meso": "mesoderm", "endo": "endoderm", "crest": "neural crest", "ctx": "other tissue"}   # a tissue group is named after its colour (B3)
DAYS = {"neural-back": (18, 28)}                   # board-spec §5: the days a drawing is made for
STOP_VERBS = ("block", "inhibit", "stop", "prevent", "switch off", "switches off", "turns off")   # EDIT: verbs drawn with a bar
GO_VERBS = ("so ", "release", "turn", "make", "become", "signal", "induce", "form", "let", "allow", "send", "switch on", "switches on")   # EDIT: verbs drawn with an arrow
PART_ID = re.compile(r"^[a-z][a-z0-9]{0,9}$")
OWN_ID = re.compile(r"^E\d\d\.B\.s[1-9]\d?(\.t[1-9]\d?)?$")
PASS_KEYS = {"by", "date", "board", "facts"}
SKIP = {"the", "and", "with", "from", "its", "this", "that", "other", "also", "into", "for"}
MARKS = "✔⚑✚≈ⓘ"
REF = re.compile(r"^(E\d\d\.\d\d\.\d\d)#([fm]\d+)$")
CITE = re.compile(r"\bE\d\d\b|\bR\d\d[a-z]{0,2}\b|\bD-\d{3}\b")
DBG = False

# every key an object may have: an unknown key is an error, so fact text can't slip in under a new name (rule 1)
KEYS = {
    "board": {"spec", "id", "book", "ch", "version", "status", "stops", "retired", "review"},
    "stop": {"id", "type", "title", "ask", "cards", "scene", "test", "more"},
    "chain": {"switch", "show", "nodes", "links"}, "fate": {"groups", "start"},
    "switch": {"draw", "day", "base", "switches"}, "pick": {"draw", "day", "pics"},
    "scene": {"id", "day", "normal", "from"}, "test": {"id", "kind", "state", "fact", "prompt", "options", "answer"},
    "node": {"id", "label", "layer", "fact", "on", "off"}, "nstate": {"label", "fact", "note", "faded"},
    "link": {"id", "fact", "on", "off"}, "lstate": {"kind", "verb"},
    "group": {"id", "layer", "label", "branches"}, "branch": {"id", "from", "to", "fact"},
    "base": {"label", "set", "fact", "labels"}, "sw": {"id", "label", "set", "fact", "labels"},
    "lab": {"at", "text", "fact"}, "pic": {"id", "set", "fact", "right"}, "set": {"closed"}, "swi": {"label", "start"}, "show": {"on", "off"},
}


def dbg(*a):
    if DBG:
        print("  ·", *a)


def load_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def config_boards():
    """CONFIG.boards list + live (which boards the app knows, which learners see)"""
    t = CONFIG_JS.read_text(encoding="utf-8")
    m = re.search(r"\n  boards:\{(.*?)\n  \},", t, re.S)
    if not m:
        return [], []
    f = lambda k: re.findall(r"'(E\d\d)'", (re.search(k + r":\[([^\]]*)\]", m.group(1)) or [0, ""])[1])
    return f("list"), f("live")


def load_world():
    m = load_json(BASE / "map.json")
    lst, live = config_boards()
    return {"cards": {c["id"]: c for c in map(load_json, sorted(CARDS.glob("E*.json")))},
            "tier": {c["id"]: c["tier"] for c in m["concepts"]}, "chapters": {c["id"] for c in m["chapters"]},
            "scenes": {s["id"]: s for s in load_json(SCENES / "index.json")["scenes"]}, "list": lst, "live": live}


def ref_item(W, ref):
    """'E06.01.02#f3' → the card's fact; '#m1' → its misconception"""
    m = REF.match(ref) if isinstance(ref, str) else None
    c = W["cards"].get(m.group(1)) if m else None
    return next((x for x in (c["facts"] if m.group(2)[0] == "f" else c.get("misconceptions", [])) if x["id"] == m.group(2)), None) if c else None


def fact_text(x):
    return x.get("text") or f"{x.get('wrong', '')} → {x.get('right', '')}"


def words(t):
    return [w for w in re.split(r"\s+", t.strip()) if re.search(r"\w", w)]


def missing_words(label, text):
    """key words of a label that its fact does not say (compared on the first 5 letters: closes = closed)"""
    low = text.lower()
    return [w for w in re.findall(r"[A-Za-z][A-Za-z0-9]{2,}|\d+", label) if (not re.search(rf"\b{w}\b", low) if w.isdigit() else w.lower() not in SKIP and w.lower()[:5] not in low)]


def digest(o):
    return hashlib.sha256(json.dumps(o, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:12]


def board_digest(B):
    return digest({k: v for k, v in B.items() if k not in ("review", "status", "version")})


def walk(B):
    """every (where, label, fact ref) of a board: what the learner reads on a drawing, next to the fact behind it"""
    out = []
    for s in B.get("stops", []):
        i, t = s["id"], s.get("type")
        for ref in s.get("more", []):
            out.append((f"{i} more", "", ref))
        if t == "chain":
            for st in ("on", "off"):
                out.append((f"{i} show.{st}", "", s["show"].get(st)))
            for n in s["nodes"]:
                for st in ("on", "off"):
                    v = n.get(st, {})
                    out.append((f"{i} {n['id']}.{st}", " ".join(x for x in (v.get("label") or n.get("label") or "",) if x), v.get("fact") or n.get("fact")))
                    if v.get("note"):
                        out.append((f"{i} {n['id']}.{st}:note", v["note"], v.get("fact") or n.get("fact")))
            for l in s["links"]:
                for st in ("on", "off"):
                    out.append((f"{i} {l['id']}.{st}", l[st]["verb"], l.get("fact")))
        elif t == "fate":
            for g in s["groups"]:
                for b in g["branches"]:
                    out.append((f"{i} {g['id']}.{b['id']}", b["from"] + " → " + b["to"], b.get("fact")))
        elif t == "switch":
            for v in [dict(s["base"], id="base")] + s["switches"]:
                out.append((f"{i} {v['id']}", v["label"], v.get("fact")))
                out += [(f"{i} {v['id']}@{x['at']}", x["text"], x.get("fact")) for x in v.get("labels", [])]
        elif t == "pick":
            out += [(f"{i} {p['id']}", "", p.get("fact")) for p in s["pics"]]
        for q in s.get("test", []):
            ans = q["options"][q["answer"]] if q.get("kind") == "mcq" else ""
            out.append((q["id"], ans, q.get("fact")))
    return out


def open_ends(c):
    """which ends of the back view a closed stretch leaves open (same limits as bdBack in the app)"""
    return {e for e, o in (("head", c[0] > .031), ("tail", c[1] < .969)) if o}


def shown_answers(s, q):
    """the words the diagram itself shows for this question: the right option must be one of them"""
    if s["type"] == "chain":
        n = s["nodes"][-1]
        return {n.get(q["state"], {}).get("label") or n.get("label")}
    if s["type"] == "switch":
        v = next((x for x in s["switches"] if x["id"] == q["state"]), s["base"])
        return {x["text"] for x in v.get("labels", [])} or {v["label"]}
    if s["type"] == "fate":
        return {b[k] for g in s["groups"] if g["id"] == q["state"] for b in g["branches"] if b["fact"] == q["fact"] for k in ("from", "to")}
    return set()


def facts_of(W, B):
    """ref → digest of the words, mark and cite the learner sees"""
    return {r: digest([fact_text(x), x.get("mark"), x.get("cite")]) for r in sorted({r for _, _, r in walk(B) if r}) for x in [ref_item(W, r)] if x}


def ids_of(B):
    return {s["id"] for s in B.get("stops", [])} | {q["id"] for s in B.get("stops", []) for q in s.get("test", [])}


def _check(W, B, stem, old, E, Wn):
    def keys(o, at, *kinds):
        if not isinstance(o, dict):
            E("E-schema", at, "must be an object")
            return False
        extra = set(o) - set().union(*(KEYS[k] for k in kinds))
        if extra:
            E("E-schema", at, f"unknown field {', '.join(sorted(extra))} (a board holds no fact text)")
        return True

    def text(v, at, kind):
        if not isinstance(v, str) or not v.strip():
            E("E-schema", at, f"{kind} missing")
            return
        n, mx = len(words(v)), LIMITS[kind]
        if n > mx:
            E("E-words", at, f"“{v}” has {n} words (max {mx})")
        if any(c in v for c in MARKS) or CITE.search(v):
            E("E-text", at, f"“{v}” holds a mark or a cite: the app reads those from the card")
        if kind == "label" and re.search(r"[.!?]\s*$", v):
            E("E-text", at, f"“{v}” reads as a sentence: labels are words, sentences stay on the card")
        if kind == "ask":
            if re.search(r"[:;]|\d", v):
                E("E-text", at, f"“{v}”: no colon, semicolon or number here: it could carry a fact")
            for sent in re.split(r"(?<=[.?!])\s+", v.strip()):
                if not sent.endswith("?") and sent.split()[0].lower() not in VERBS:
                    E("E-text", at, f"“{sent}” states something: ask a question or say what to do ({', '.join(sorted(VERBS))})")

    def count(L, at, kind):
        lo, hi = LIMITS[kind]
        if not isinstance(L, list) or not lo <= len(L) <= hi:
            E("E-schema", at, f"{kind}: {len(L) if isinstance(L, list) else 'no list'} (needs {lo}–{hi})")

    def uniq(L, at):
        ids = [x.get("id") for x in L]
        if None in ids or len(set(ids)) < len(ids):
            E("E-id", at, "ids missing or used twice")
        for x in ids:
            if x and not (PART_ID.match(str(x)) or OWN_ID.match(str(x))):
                E("E-id", at, f"“{x}” is not an id (a short word, or {stem}.B.s<n>)")

    def drawing(s, at, sets):
        if s.get("draw") not in DRAWINGS:
            E("E-schema", at, f"draw '{s.get('draw')}' is not a drawing the app has ({', '.join(sorted(DRAWINGS))})")
        if not isinstance(s.get("day"), (int, float)):
            E("E-day", at, "day missing: the stamp shows time on every drawing of an embryo (B2)")
        elif s.get("draw") in DAYS and not DAYS[s["draw"]][0] <= s["day"] <= DAYS[s["draw"]][1]:
            E("E-day", at, f"day {s['day']}: this drawing is made for days {DAYS[s['draw']][0]}–{DAYS[s['draw']][1]}")
        for v, a in sets:
            c = v.get("set", {}).get("closed") if keys(v.get("set"), a, "set") else None
            if not (isinstance(c, list) and len(c) == 2 and all(isinstance(x, (int, float)) for x in c) and 0 <= c[0] < c[1] <= 1):
                E("E-schema", a, "set.closed must be [from, to] between 0 (head) and 1 (tail)")
                continue
            o, lab = open_ends(c), v.get("label", "")
            named = {e for e, r in END_WORDS.items() if re.search(r, lab, re.I)}
            if (re.search(r"\bopen\b", lab, re.I) and named != o) or (re.search(r"\bclosed\b", lab, re.I) and o):
                E("E-draw", a, f"“{lab}” but the drawing leaves {' + '.join(sorted(o)) or 'no end'} open")
            for x in v.get("labels", []):
                if x.get("at") not in o:
                    E("E-draw", a, f"label “{x.get('text')}” points at the {x.get('at')} end, which is closed in the drawing")

    if not keys(B, stem, "board"):
        return
    ch = B.get("ch")
    if B.get("spec") != 1 or not isinstance(B.get("version"), int) or B.get("status") not in STATUSES:
        E("E-schema", stem, "spec must be 1, version a number, status draft, reviewed or shipped")
    if ch != stem or B.get("id") != f"{stem}.B" or B.get("book") != stem[0] or ch not in W["chapters"]:
        E("E-id", stem, f"id must be {stem}.B, ch {stem}, book {stem[0]}, and the chapter must be in map.json")
    if not B.get("stops"):
        E("E-schema", stem, "no stops")
        return
    draft = B.get("status") == "draft"
    if stem not in W["list"]:
        E("E-config", stem, "not in CONFIG.boards.list (src/js/02-config.js)")
    if (stem in W["live"]) != (B.get("status") == "shipped"):
        E("E-config", stem, "CONFIG.boards.live and status disagree: learners see exactly the shipped boards")
    uniq(B["stops"], stem)

    for s in B["stops"]:
        i, t = s.get("id", "?"), s.get("type")
        if not re.match(rf"^{stem}\.B\.s[1-9]\d?$", str(i)):
            E("E-id", i, f"a stop id is {stem}.B.s<n>")
        if t in LATER:
            E("E-type", i, f"type '{t}' is not built yet (CB2)")
            continue
        if t not in TYPES:
            E("E-type", i, f"type '{t}' is not one of {', '.join(sorted(TYPES))}")
            continue
        keys(s, i, "stop", t)
        text(s.get("title"), i + " title", "title")
        text(s.get("ask"), i + " ask", "ask")
        states = []
        if t == "chain":
            keys(s["switch"], i, "swi"); keys(s["show"], i, "show"); text(s["switch"].get("label"), i + " switch", "label")
            if s["switch"].get("start") not in ("on", "off"):
                E("E-schema", i, "switch.start must be on or off")
            count(s["nodes"], i, "nodes"); uniq(s["nodes"], i); uniq(s["links"], i)
            if len(s["links"]) != len(s["nodes"]) - 1:
                E("E-schema", i, "a chain has one link between each two nodes")
            for n in s["nodes"]:
                keys(n, f"{i} {n['id']}", "node")
                if "layer" in n and n["layer"] not in LAYERS:
                    E("E-schema", f"{i} {n['id']}", f"layer '{n['layer']}' is not a token (B3)")
                for st in ("on", "off"):
                    v = n.get(st, {}); at = f"{i} {n['id']}.{st}"; keys(v, at, "nstate")
                    text(v.get("label") or n.get("label"), at, "label")
                    if "note" in v:
                        text(v["note"], at + " note", "label")
            for l in s["links"]:
                keys(l, f"{i} {l['id']}", "link")
                for st in ("on", "off"):
                    keys(l[st], f"{i} {l['id']}.{st}", "lstate"); text(l[st].get("verb"), f"{i} {l['id']}.{st}", "label")
                    if l[st].get("kind") not in ("go", "stop", "none"):
                        E("E-schema", f"{i} {l['id']}.{st}", "link kind must be go, stop or none")
                    vb = str(l[st].get("verb", "")).lower(); want = "none" if vb.startswith("no longer") else "stop" if vb.startswith(STOP_VERBS) else "go" if vb.startswith(GO_VERBS) else None
                    if want is None:
                        Wn("W-key", f"{i} {l['id']}.{st}", f"“{vb}” is not in STOP_VERBS or GO_VERBS — G-Sci checks that it is drawn as '{l[st].get('kind')}'")
                    elif l[st].get("kind") != want:
                        E("E-draw", f"{i} {l['id']}.{st}", f"“{vb}” is drawn as '{l[st].get('kind')}' (expected '{want}')")
            states = ["on", "off"]
        elif t == "fate":
            count(s["groups"], i, "groups"); uniq(s["groups"], i)
            for g in s["groups"]:
                at = f"{i} {g['id']}"; keys(g, at, "group"); text(g.get("label"), at, "label"); count(g["branches"], at, "branches"); uniq(g["branches"], at)
                if g.get("layer") not in LAYERS:
                    E("E-schema", at, f"layer '{g.get('layer')}' is not a token (B3)")
                elif str(g.get("label")).lower() != LAYER_WORD.get(g["layer"]):
                    E("E-draw", at, f"“{g.get('label')}” is drawn in the colour of {LAYER_WORD.get(g['layer'])} (B3)")
                for b in g["branches"]:
                    keys(b, f"{at}.{b['id']}", "branch"); text(b.get("from"), f"{at}.{b['id']} from", "label"); text(b.get("to"), f"{at}.{b['id']} to", "label")
            states = [g["id"] for g in s["groups"]]
            if s.get("start") not in states:
                E("E-schema", i, "start must be the id of a group")
        elif t == "switch":
            count(s["switches"], i, "switches"); uniq(s["switches"], i)
            keys(s["base"], i + " base", "base"); vs = [dict(s["base"], id="base")] + s["switches"]
            drawing(s, i, [(v, f"{i} {v['id']}") for v in vs])
            for v in vs:
                if v["id"] != "base":
                    keys(v, f"{i} {v['id']}", "sw")
                text(v.get("label"), f"{i} {v['id']}", "label")
                for x in v.get("labels", []):
                    keys(x, f"{i} {v['id']} label", "lab"); text(x.get("text"), f"{i} {v['id']} label", "label")
                    if x.get("at") not in ANCHORS:
                        E("E-schema", f"{i} {v['id']} label", f"at must be one of {', '.join(sorted(ANCHORS))}")
            states = [v["id"] for v in vs]
        elif t == "pick":
            count(s["pics"], i, "pics"); uniq(s["pics"], i); drawing(s, i, [(p, f"{i} {p['id']}") for p in s["pics"]])
            for p in s["pics"]:
                keys(p, f"{i} {p['id']}", "pic")
            if sum(bool(p.get("right")) for p in s["pics"]) != 1:
                E("E-schema", i, "exactly one picture is right")
            if len({json.dumps(p.get("set"), sort_keys=True) for p in s["pics"]}) < len(s["pics"]):
                E("E-draw", i, "two pictures are the same drawing")
            for p in s["pics"]:
                if ("#m" in str(p.get("fact"))) == bool(p.get("right")):
                    E("E-fact", f"{i} {p['id']}", "the right picture points to a fact, a wrong one to the card's mix-up (#m…)")

        cards = s.get("cards") or []
        if not cards:
            E("E-schema", i, "cards missing: a stop lists the cards it covers")
        for c in cards:
            if c not in W["cards"]:
                E("E-fact", i, f"card {c} does not exist")
            elif not c.startswith(stem + "."):
                E("E-cover", i, f"card {c} is from another chapter")
        sc = s.get("scene")
        if sc is not None and keys(sc, i + " scene", "scene"):
            if sc.get("from") is not None:
                if sc["from"] != "card" or len(sc) > 1:
                    E("E-scene", i, "scene is {id, day[, normal]} or {from: card}")
            elif sc.get("id") not in W["scenes"]:
                E("E-scene", i, f"scene {sc.get('id')} does not exist")
            else:
                lo, hi = W["scenes"][sc["id"]]["days"][0], W["scenes"][sc["id"]]["days"][-1]
                if not isinstance(sc.get("day"), (int, float)) or not lo <= sc["day"] <= hi:
                    E("E-scene", i, f"day {sc.get('day')} is outside {sc['id']} ({lo}–{hi})")
        if len(s.get("test") or []) != 1:
            E("E-test", i, "a stop has exactly one Test me question")
        for q in s.get("test") or []:
            at = q.get("id", i + " test"); keys(q, at, "test"); text(q.get("prompt"), at, "ask")
            if not re.match(rf"^{re.escape(i)}\.t[1-9]\d?$", str(q.get("id"))):
                E("E-id", at, f"a test id is {i}.t<n>")
            if q.get("kind") in LATER_KINDS:
                E("E-type", at, f"question kind '{q['kind']}' is not built yet (CB2)")
            elif q.get("kind") not in KINDS:
                E("E-type", at, f"question kind '{q.get('kind')}' is not one of {', '.join(sorted(KINDS))}")
            elif q["kind"] == "pick":
                if t != "pick" or q.get("answer") != next((p["id"] for p in s["pics"] if p.get("right")), None):
                    E("E-test", at, "a pick question belongs to a pick stop; its answer is the right picture")
                elif q.get("fact") != next(p.get("fact") for p in s["pics"] if p.get("right")):
                    E("E-test", at, "a pick question gives the right picture's fact as its why")
            else:
                count(q.get("options"), at, "options")
                for o in q["options"]:
                    text(o, at + " option", "label")
                if len(set(q["options"])) < len(q["options"]):
                    E("E-test", at, "an option is used twice")
                if not isinstance(q.get("answer"), int) or not 0 <= q["answer"] < len(q["options"]):
                    E("E-test", at, "answer must be the place of an option (0 = the first)")
                if q.get("state") not in states:
                    E("E-test", at, f"state must be one of {', '.join(states)} (what the diagram shows while it asks)")

    if any(x in ("E-schema", "E-type") for x in E.seen):
        return   # the rest reads the fields checked above

    # facts: they exist, are cited, and their words match the label (rules 2–4)
    used = {}
    for at, label, ref in walk(B):
        x = ref_item(W, ref)
        dbg(at, "|", label or "—", "|", ref, "|", fact_text(x) if x else "MISSING")
        if not x:
            E("E-fact", at, f"fact {ref} does not exist" if ref else "no fact id")
            continue
        cid = ref.split("#")[0]; used.setdefault(at.split(" ")[0].split(".t")[0], set()).add(cid)
        if W["cards"][cid]["status"] not in ("reviewed", "shipped"):
            E("E-fact", at, f"card {cid} is not reviewed")
        if x.get("mark") == "≈":
            E("E-fact", at, f"{ref} is ≈ (not cited yet)")
        deep = x.get("mark", "") in ("✚", None) or fact_text(x).startswith("Tier D") or W["tier"].get(cid) == "D"
        if deep and not at.endswith(" more"):
            E("E-more", at, f"{ref} is beyond the book or Tier D: it belongs in the stop's more list")
        miss = missing_words(label, fact_text(x))
        if miss:
            Wn("W-key", at, f"“{label}”: {', '.join(miss)} not in {ref} — G-Sci reads this one")
    for s in B["stops"]:
        for g in s.get("groups", []):
            for b in g["branches"]:
                cid = (b.get("fact") or "").split("#")[0]; x = ref_item(W, b.get("fact"))
                own = LAYER_WORD[g["layer"]].split()[-1][:5]
                if x and own not in (fact_text(x) + " " + W["cards"][cid]["title"]).lower() and own not in b["from"].lower():
                    Wn("W-key", f"{s['id']} {g['id']}.{b['id']}", f"{b['fact']} does not name {g['label']}, the tissue it is drawn under — G-Sci reads this one")
        for q in s["test"]:
            if q["kind"] == "mcq":
                want = shown_answers(s, q)
                if q["options"][q["answer"]] not in want:
                    E("E-test", q["id"], f"the answer “{q['options'][q['answer']]}” is not what the diagram shows in state '{q['state']}' ({' or '.join(sorted(want)) or 'no branch with this fact'})")
                elif set(q["options"]) & (want - {q["options"][q["answer"]]}):
                    E("E-test", q["id"], "a second option is right too")
            m = re.search(r"\bday (\d+)", q["options"][q["answer"]], re.I) if q["kind"] == "mcq" else None
            x = ref_item(W, q["fact"])
            if m and x and not re.search(rf"\b{m.group(1)}\b", fact_text(x)):
                E("E-day", q["id"], f"day {m.group(1)} is the answer but {q['fact']} does not say it")
        for c in s["cards"]:
            if c in W["cards"] and c not in used.get(s["id"], set()):
                E("E-cover", s["id"], f"lists card {c} but shows none of its facts")

    # rule 5: every Tier A card of the chapter is on a stop (a draft only lists what is missing)
    on = {c for s in B["stops"] for c in s["cards"]}
    for c in sorted(i for i in W["cards"] if i.startswith(stem + ".") and W["tier"].get(i) == "A" and i not in on):
        (Wn if draft else E)("W-cover" if draft else "E-cover", stem, f"Tier A card {c} is on no stop")

    # rule 6: a pass belongs to the board and the facts it was given on
    now, bd = facts_of(W, B), board_digest(B)
    for g in GATES:
        r = (B.get("review") or {}).get(g)
        if r and (set(r) - PASS_KEYS or len(str(r.get("by", ""))) > 80):
            E("E-review", stem, f"{g}: a pass holds only {', '.join(sorted(PASS_KEYS))}")
        if not r:
            if not draft:
                E("E-review", stem, f"{g} has not passed: a {B['status']} board needs {', '.join(GATES)}")
            continue
        ch_f = sorted(k for k in set(now) | set(r.get("facts", {})) if now.get(k) != r.get("facts", {}).get(k)) if g == "G-Sci" else []
        if ch_f or r.get("board") != bd:
            E("E-review", stem, f"{g} pass is out of date ({'changed: ' + ', '.join(ch_f) if ch_f else 'the board changed'}): review again, then --sign {g}")
    for g in set(B.get("review") or {}) - set(GATES):
        E("E-review", stem, f"unknown gate {g}")

    # rule 7: ids are permanent (A2)
    for x in B.get("retired") or []:
        if not OWN_ID.match(str(x)):
            E("E-id", stem, f"retired holds ids only, not “{x}”")
    gone, ret = (ids_of(old) | set(old.get("retired", []))) if old else set(), set(B.get("retired") or [])
    for x in sorted(gone - ids_of(B) - ret):
        E("E-retired", x, "a committed id disappeared: list it in retired")
    for x in sorted(ret & ids_of(B)):
        E("E-retired", x, "a retired id is used again")


def run_check(W, B, stem, old=None):
    """check() with the codes seen so far, so the fact rules only run on a well-formed board"""
    out = []

    def E(code, at, msg):
        E.seen.add(code); out.append(("E", code, at, msg))
    E.seen = set()
    try:
        _check(W, B, stem, old, E, lambda code, at, msg: out.append(("W", code, at, msg)))
    except (KeyError, TypeError, AttributeError, IndexError, ValueError) as e:
        out.append(("E", "E-schema", stem, f"cannot read the board: {type(e).__name__} {e}"))
    return out


def committed(p):
    """every stop and test id this board ever had in the history at hand (CI fetches two commits; a local run sees them all)"""
    rel = p.relative_to(ROOT).as_posix()
    git = lambda *x: subprocess.run(["git", "-C", str(ROOT), *x], capture_output=True)
    ids = set()
    for rev in git("log", "--format=%H", "--", rel).stdout.decode().split():
        r = git("show", f"{rev}:{rel}")
        if not r.returncode:
            o = json.loads(r.stdout.decode("utf-8")); ids |= ids_of(o) | set(o.get("retired") or [])
    return {"stops": [], "retired": sorted(ids)} if ids else None


def preview(W, B):
    print(f"\n{B['id']} · {B['status']} · v{B['version']}")
    for s in B["stops"]:
        pics = [(v.get("id", "base"), v["set"]["closed"], v.get("right")) for v in ([s["base"]] if "base" in s else []) + s.get("switches", []) + s.get("pics", [])]
        print(f"\n{s['id']} [{s['type']}] {s['title']}\n  asks: {s['ask']}\n  cards: {', '.join(s['cards'])}")
        for at, label, ref in walk({"stops": [s]}):
            x = ref_item(W, ref)
            print(f"  {at.split(' ')[-1]:<14} {label or '—':<40} {ref}  {x['mark'] if x else '?'}  {fact_text(x) if x else 'MISSING'}")
        for v, c, r in pics:
            print(f"  drawing {v}: day {s['day']}, open end: {' + '.join(sorted(open_ends(c))) or 'none'}{' · the right picture' if r else ''}")
        for g in s.get("groups", []):
            print(f"  tissue {g['id']}: {g['label']} in the colour {g['layer']}")
        if "switch" in s:
            print(f"  switch “{s['switch']['label']}”, starts {s['switch']['start']}; faded: " + (", ".join(f"{n['id']} {st}" for n in s["nodes"] for st in ("on", "off") if n.get(st, {}).get("faded")) or "none"))
        for l in s.get("links", []):
            print(f"  link {l['id']}: on {l['on']['kind']}, off {l['off']['kind']}")
        for q in s["test"]:
            print(f"  asks {q['id']}: {q['prompt']}  {q.get('options', '')} → {q['answer']}")


def sign(W, p, gate, by, dry):
    B = load_json(p)
    bad = [x for x in run_check(W, dict(B, review={}, status="draft"), p.stem, committed(p)) if x[0] == "E" and x[1] != "E-config"]
    if bad:
        print("not signed, fix these first:", *[f"  {c} {at}: {m}" for _, c, at, m in bad], sep="\n")
        return 1
    r = {"by": by, "date": datetime.date.today().isoformat(), "board": board_digest(B)}
    if gate == "G-Sci":
        r["facts"] = facts_of(W, B)
    B.setdefault("review", {})[gate] = r
    print(("would write" if dry else "signed"), p.stem, gate, by, f"· {len(r.get('facts', {}))} facts")
    if not dry:
        p.write_text(json.dumps(B, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return 0


def selftest():
    W = load_world()
    G = load_json(BOARDS / "E06.json")
    G["review"] = {}; G["status"] = "draft"; W["list"], W["live"] = ["E06"], []
    base = [x for x in run_check(W, G, "E06") if x[0] == "E"]
    ok = not base
    print("PASS" if ok else "FAIL", "the good board has no errors", base or "")
    st = lambda B, t: next(s for s in B["stops"] if s["type"] == t)

    def ff(ref, **kw):   # change a fact in a copy of the cards
        def f(B, W2):
            x = ref_item(W2, ref); x.update(kw)
        return f
    signed = lambda B, W2: B["review"].update({"G-Sci": {"by": "x", "date": "2026-01-01", "board": board_digest(B), "facts": facts_of(W2, B)}})
    cases = [
        ("label of five words", "E-words", lambda B, w: st(B, "fate")["groups"][0]["branches"][0].update(to="Brain and the spinal cord")),
        ("a sentence as a label", "E-text", lambda B, w: st(B, "switch")["base"].update(label="Both ends close.")),
        ("a statement as the question", "E-text", lambda B, w: st(B, "chain").update(ask="One signal decides what ectoderm becomes.")),
        ("a cite in a title", "E-text", lambda B, w: st(B, "fate").update(title="Tissues (E06.02)")),
        ("a mark in a label", "E-text", lambda B, w: st(B, "chain")["nodes"][0].update(label="Notochord ✔")),
        ("fact text under a new field", "E-schema", lambda B, w: st(B, "pick").update(text="The folds meet in the neck.")),
        ("a fact that does not exist", "E-fact", lambda B, w: st(B, "chain")["links"][0].update(fact="E06.01.01#f99")),
        ("a label with no fact", "E-fact", lambda B, w: st(B, "switch")["switches"][0]["labels"][0].pop("fact")),
        ("an uncited fact", "E-fact", ff("E06.01.01#f3", mark="≈")),
        ("a card still in draft", "E-fact", lambda B, w: w["cards"]["E06.02.04"].update(status="draft")),
        ("a beyond-the-book fact on the diagram", "E-more", ff("E06.01.02#f4", mark="✚")),
        ("a Tier D fact on the diagram", "E-more", lambda B, w: st(B, "fate")["groups"][1]["branches"][0].update(fact="E06.01.04#f10")),
        ("a label that drifted from its fact", "W-key", lambda B, w: st(B, "fate")["groups"][2]["branches"][0].update(to="Limb muscles")),
        ("a day the fact does not say", "E-day", lambda B, w: st(B, "switch")["test"][0].update(options=["Day 21", "Day 25", "Day 28"], answer=0)),
        ("no day on a drawing", "E-day", lambda B, w: st(B, "pick").pop("day")),
        ("a missing Tier A card in a draft", "W-cover", lambda B, w: st(B, "fate").update(cards=["E06.01.04", "E06.02.04"])),
        ("a missing Tier A card in a reviewed board", "E-cover", lambda B, w: B.update(status="reviewed")),
        ("a listed card whose facts are not shown", "E-cover", lambda B, w: st(B, "switch").pop("more")),
        ("a reviewed board with no passes", "E-review", lambda B, w: B.update(status="reviewed")),
        ("a fact changed after G-Sci", "E-review", lambda B, w: (signed(B, w), ff("E06.01.01#f3", text="Changed: noggin, chordin, follistatin block BMP4.")(B, w))),
        ("a label changed after G-Sci", "E-review", lambda B, w: (signed(B, w), st(B, "fate").update(title="Who becomes who"))),
        ("a committed stop that disappeared", "E-retired", lambda B, w: B["stops"].pop()),
        ("a stop with a bad id", "E-id", lambda B, w: st(B, "pick").update(id="E06.s7")),
        ("two stops with one id", "E-id", lambda B, w: B["stops"][1].update(id="E06.B.s1")),
        ("a type that comes later", "E-type", lambda B, w: st(B, "pick").update(type="day")),
        ("a question kind that comes later", "E-type", lambda B, w: st(B, "pick")["test"][0].update(kind="tap")),
        ("no question", "E-test", lambda B, w: st(B, "chain").update(test=[])),
        ("an answer that is no option", "E-test", lambda B, w: st(B, "chain")["test"][0].update(answer=7)),
        ("the wrong picture as the answer", "E-test", lambda B, w: st(B, "pick")["test"][0].update(answer="a")),
        ("a wrong picture with a plain fact", "E-fact", lambda B, w: st(B, "pick")["pics"][0].update(fact="E06.01.02#f3")),
        ("two right pictures", "E-schema", lambda B, w: st(B, "pick")["pics"][0].update(right=True)),
        ("a scene day outside the scene", "E-scene", lambda B, w: st(B, "chain")["scene"].update(day=60)),
        ("a colour that is not a token", "E-schema", lambda B, w: st(B, "fate")["groups"][0].update(layer="blue")),
        ("a drawing the app does not have", "E-schema", lambda B, w: st(B, "switch").update(draw="heart")),
        ("live in the app while still a draft", "E-config", lambda B, w: w.update(live=["E06"])),
        ("a link drawn against its verb", "E-draw", lambda B, w: st(B, "chain")["links"][1]["on"].update(kind="go")),
        ("a bar drawn as an arrow, other verb", "E-draw", lambda B, w: st(B, "chain")["links"][1]["on"].update(verb="inhibit", kind="go")),
        ("a verb the checker does not know", "W-key", lambda B, w: st(B, "chain")["links"][1]["on"].update(verb="dampen")),
        ("a pick question with another why", "E-test", lambda B, w: st(B, "pick")["test"][0].update(fact="E06.01.03#f5")),
        ("two pictures alike", "E-draw", lambda B, w: next(p for p in st(B, "pick")["pics"] if p.get("right")).update(set=dict(st(B, "pick")["pics"][-1]["set"]))),
        ("a note its fact does not say", "W-key", lambda B, w: st(B, "chain")["nodes"][2]["off"].update(note="Turns into nerve")),
        ("a tissue in another tissue's colour", "E-draw", lambda B, w: st(B, "fate")["groups"][0].update(layer="endo")),
        ("a branch under the wrong tissue", "W-key", lambda B, w: st(B, "fate")["groups"][3]["branches"].append(dict(st(B, "fate")["groups"][1]["branches"][0], id="b9"))),
        ("head open, drawn tail open", "E-draw", lambda B, w: st(B, "switch")["switches"][0]["set"].update(closed=[.03, .76])),
        ("closed, drawn open", "E-draw", lambda B, w: st(B, "switch")["base"]["set"].update(closed=[.24, .97])),
        ("a label at the closed end", "E-draw", lambda B, w: st(B, "switch")["switches"][0]["labels"][0].update(at="tail")),
        ("a day in a label that its fact does not say", "W-key", lambda B, w: st(B, "switch")["base"].update(label="Closed by day 21")),
        ("the other defect as the answer", "E-test", lambda B, w: st(B, "switch")["test"][0].update(answer=0)),
        ("a chain question in the wrong state", "E-test", lambda B, w: st(B, "chain")["test"][0].update(state="on")),
        ("a wrong branch as the answer", "E-test", lambda B, w: st(B, "fate")["test"][0].update(answer=0)),
        ("two questions on a stop", "E-test", lambda B, w: st(B, "chain")["test"].append(dict(st(B, "chain")["test"][0]))),
        ("a fact behind a colon in the ask", "E-text", lambda B, w: st(B, "chain").update(ask="Switch off: BMP4 then always turns the ectoderm into skin.")),
        ("a day in the question", "E-text", lambda B, w: st(B, "chain")["test"][0].update(prompt="The caudal neuropore closes at day 21, so what next?")),
        ("a sentence in retired", "E-id", lambda B, w: B.update(retired=["The folds meet in the neck."])),
        ("a sentence as a part id", "E-id", lambda B, w: st(B, "chain")["nodes"][0].update(id="The node releases noggin")),
        ("extra text in a review", "E-review", lambda B, w: B["review"].update({"G-Sci": {"by": "x", "date": "2026-01-01", "board": "x", "facts": {}, "note": "The folds meet."}})),
        ("a day the drawing is not made for", "E-day", lambda B, w: st(B, "pick").update(day=99)),
        ("a field of the wrong shape", "E-schema", lambda B, w: st(B, "fate").update(groups="none")),
    ]
    n = 0
    for name, code, f in cases:
        B, W2 = copy.deepcopy(G), copy.deepcopy(W)
        f(B, W2)
        got = {x[1] for x in run_check(W2, B, "E06", old=G)}
        good = code in got; n += good; ok &= good
        print("PASS" if good else "FAIL", code, name, "" if good else f"got {sorted(got)}")
    B = copy.deepcopy(G); signed(B, W)
    good = not [x for x in run_check(W, B, "E06", old=G) if x[0] == "E"]; ok &= good
    print("PASS" if good else "FAIL", "a fresh G-Sci pass stays valid")
    print(f"{'PASS' if ok else 'FAIL'}: board-check selftest, {n}/{len(cases)} broken boards caught")
    return 0 if ok else 1


def main():
    global DBG
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", metavar="CH", help="one board (E06)")
    for f, h in (("debug", "print every label beside its fact"), ("preview", "the boards as text"), ("dry-run", "list or show, change nothing"), ("json", "machine-readable"), ("selftest", "broken boards must fail")):
        ap.add_argument("--" + f, action="store_true", help=h)
    ap.add_argument("--sign", choices=GATES, help="record a gate pass (needs --only and --by)")
    ap.add_argument("--by", help="who passed it: name, role")
    a = ap.parse_args()
    DBG = a.debug
    if a.selftest:
        return selftest()
    files = [p for p in sorted(BOARDS.glob("*.json")) if not a.only or p.stem == a.only]
    if not files:
        print(f"FAIL: no board {a.only or 'in ' + str(BOARDS)}")
        return 1
    W = load_world()
    if a.sign:
        if not (a.only and a.by):
            ap.error("--sign needs --only and --by")
        return sign(W, files[0], a.sign, a.by, a.dry_run)
    if a.dry_run:
        print("would check:", ", ".join(p.stem for p in files))
        return 0
    res = {}
    for p in files:
        B = load_json(p)
        res[p.stem] = run_check(W, B, p.stem, committed(p))
        if a.preview:
            preview(W, B)
    if not a.only:
        for c in set(W["list"]) - {p.stem for p in files}:
            res[c] = [("E", "E-config", c, "in CONFIG.boards.list but has no file")]
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    else:
        for c, L in res.items():
            for lv, code, at, msg in L:
                print(f"{'ERROR' if lv == 'E' else 'warn '} {code:<10} {at}: {msg}")
    n = sum(x[0] == "E" for L in res.values() for x in L); w = sum(x[0] == "W" for L in res.values() for x in L)
    if not a.json:
        print(f"{'FAIL' if n else 'PASS'}: {len(res)} board(s), {n} errors, {w} warnings")
    return 1 if n else 0


if __name__ == "__main__":
    sys.exit(main())
