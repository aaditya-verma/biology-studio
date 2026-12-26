#!/usr/bin/env python3
"""Biology Studio — structure index (GAN). Builds content/structure-index.json from the data; nobody edits that file by hand.

  python tools/index/build_index.py            check: the committed file is current, every link opens, no id lost (CI)
  python tools/index/build_index.py --write    rebuild the file
  --selftest   each rule catches a broken copy     --only st.x   print one structure     --dry-run   build, write nothing
  --debug      why each fact and line linked       --preview     every structure with its counts
  --compare F  compare the links with a reviewed draft (entries-draft.json)

Hand-made input, reviewed by G-Sci: content/<book>/structures/aliases.json (ids, names, layers, links by hand). Spec: docs/structure-spec.md.
Everything else is read from cards, scenes, boards, episodes (published cuts) and sources.json."""
import argparse, collections, copy, json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
BOOK = "E"
OUT = "content/structure-index.json"
SHOWN = ("reviewed", "published", "approved")      # the card states a learner can open (lnVisible in 18-learn.js)
load = lambda p: json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
day_list = lambda s: [d["day"] if isinstance(d, dict) else d for d in s["days"]]


def read_data(root=ROOT):
    b = root / "content" / BOOK
    eps, scripts = {}, {}
    for d in sorted((b / "episodes").iterdir()):
        if (d / "script.json").exists():
            scripts[d.name] = load(d / "script.json")
        if (d / "play" / "index.json").exists():      # only a published cut can be opened
            i = load(d / "play" / "index.json")
            eps[d.name] = {"title": i["title"], "cuts": {c: load(d / "play" / v["file"]) for c, v in i["cuts"].items()}}
    src = load(b / "sources.json")
    return {"cards": {p.stem: load(p) for p in sorted((b / "cards").glob("E??.??.??.json"))},
            "scenes": {p.stem: load(p) for p in sorted((b / "scenes").glob("sc-*.json"))},
            "boards": {p.stem: load(p) for p in sorted((b / "boards").glob("E??.json"))},
            "episodes": eps, "scripts": scripts, "registry": {r["id"] for r in src["registry"]}, "concepts": {c["id"] for c in load(b / "map.json")["concepts"]}}


# ---------- names → structures (docs/structure-spec.md §3) ----------
def fold(s):
    """Hyphen, dash and space are the same; straight and curly apostrophes are the same."""
    return re.sub(r"[‐-―-]", " ", s.replace("’", "'").replace("‘", "'"))


class Matcher:
    """Longest name first; words a longer name used are spent. A `context` name counts only in its places."""
    def __init__(self, structures):
        N = []
        for s in structures:
            for a in s["aliases"]:
                if a["rel"] == "label":
                    continue
                n = re.sub(r"\s+", " ", fold(a["n"])).strip()
                plural = "" if n.lower().endswith("s") or a.get("no_plural") else "(?:s|es)?"
                rx = re.compile(r"(?<!\w)" + re.escape(n).replace("\\ ", r"\s+") + plural + r"(?!\w)", 0 if n.isupper() else re.I)
                N.append((n, rx, s["id"], a))
        self.names = sorted(N, key=lambda x: (-len(x[0]), x[0].lower()))

    @staticmethod
    def allowed(a, place):
        at = lambda ps: any(place == p or place.startswith(p + ".") for p in ps)
        if at(a.get("not_in", [])):
            return False
        return a["rel"] != "context" or "only_in" not in a or at(a["only_in"])     # "by hand" is no place: never automatic

    def find(self, text, place):
        t, out, i = fold(text), {}, 0
        used = [False] * len(t)
        while i < len(self.names):
            j, key, spans = i, self.names[i][0].lower(), []
            while j < len(self.names) and self.names[j][0].lower() == key:       # one name, two structures: both, or the one meant here
                n, rx, sid, a = self.names[j]
                if self.allowed(a, place):
                    for m in rx.finditer(t):
                        if not any(used[m.start():m.end()]):
                            spans.append(m.span()); out.setdefault(sid, n)
                j += 1
            for x, y in spans:
                used[x:y] = [True] * (y - x)
            i = j
        return out


def by_key(rows, key):
    out = collections.defaultdict(set)
    for r in rows:
        for k in (r[key] if isinstance(r[key], list) else [r[key]]):
            out[k].add(r["structure"])
    return out


def link(D, A, why=None):
    """→ (facts {card#fact: ids}, lines {idea:line: ids}) before anything is dropped for the app."""
    M = Matcher(A["structures"])
    hand, never = by_key(A["links_by_hand"], "facts"), by_key(A["never_link"], "fact")
    ehand, enever = by_key(A["episode_links_by_hand"], "line"), by_key(A["episode_never_link"], "line")
    facts, lines = {}, {}
    for cid, c in D["cards"].items():
        for f in c["facts"]:
            k = f"{cid}#{f['id']}"
            hit = M.find(f["text"], cid)
            facts[k] = (set(hit) | hand[k]) - never[k]
            if why is not None:
                why[k] = {**hit, **{s: "by hand" for s in hand[k]}}
    for ep, s in D["scripts"].items():
        for cut, ideas in s.get("ideas", {}).items():
            L = s["scripts"][cut]; ids = [l["id"] for l in L]
            for d in ideas:
                for l in L[ids.index(d["from"]):ids.index(d["to"]) + 1]:
                    k = f"{d['id']}:{l['id']}"
                    choice = l["text"].strip().endswith("?") and not l["facts"] and re.search(r"\bor\b", l["text"])   # a quiz option is not a link
                    hit = {} if choice else M.find(l["text"], ep)
                    lines[k] = (set(hit) | ehand[k]) - enever[k]
                    if why is not None:
                        why[k] = {**hit, **{x: "by hand" for x in ehand[k]}}
    return facts, lines


def build(D, A, why=None):
    """→ (index, report). Only what a learner can open today is linked."""
    facts, lines = link(D, A, why)
    cards = {c: x for c, x in D["cards"].items() if x["status"] in SHOWN}
    S = {s["id"]: s for s in A["structures"]}
    F = {f"{c}#{f['id']}": f for c, x in cards.items() for f in x["facts"]}
    out = {i: {"name": s["name"], "area": s["area"], "teach": [], "cards": [], "scenes": [], "episodes": [], "boards": [], "differs": [], "sources": []} for i, s in S.items()}
    per = collections.defaultdict(lambda: collections.defaultdict(list))
    for k, ids in facts.items():
        if k in F:
            for i in ids:
                per[i][k.split("#")[0]].append(k)
    for i, cs in per.items():
        teach = []
        for c, ks in sorted(cs.items()):
            if c in S[i]["home_cards"]:
                main = [k for k in ks if F[k]["where"] == "main"]
                teach.append((S[i]["home_cards"].index(c), {"card": c, "facts": [k.split("#")[1] for k in main or ks], **({} if main else {"more": True})}))
                out[i]["sources"] += [r for k in ks for r in re.findall(r"\bR\d\d[a-z]{0,2}\b", F[k]["cite"])]
                out[i]["differs"] += [{"card": c, "fact": k.split("#")[1]} for k in ks if F[k]["mark"] == "⚑"]
            else:
                out[i]["cards"].append(c)
        out[i]["teach"] = [x for _, x in sorted(teach, key=lambda x: x[0])]          # home_cards order: a person puts the best card first
        out[i]["sources"] = sorted(set(out[i]["sources"]))
    for i, s in S.items():
        if not out[i]["teach"] and s["home_cards"]:
            out[i]["pending"] = True                       # its card is written but not in the app yet
    for r in A["sheet_rows"] + A["books_differ_rows"]:      # the Professor's table first, then the rows the handoffs list
        for i in r["structures"]:
            out[i]["differs"] += [{"card": c, "text": r["point"]} for c in r["cards"] if c in cards]
    # scenes: what each layer and label stands for, and the days it is named
    layer = {(x["scene"], x["layer"]): x["structures"] for x in A["scene_layers"]}
    label = {(x["scene"], x["layer"], x["text"], x["days"][0]): x["structures"] for x in A["scene_labels"]}
    whole = {x["scene"]: x["structures"] for x in A["whole_scene"]}
    wdays = {x["scene"]: x["days"] for x in A["whole_scene"] if x.get("days")}
    scenes = {}
    for scid, s in D["scenes"].items():
        days = [min(day_list(s)), max(day_list(s))]
        L = {l["id"]: layer.get((scid, l["id"]), []) for l in s["layers"]}
        T = [{"layer": l["layer"], "text": l["text"], "ids": label.get((scid, l["layer"], l["text"], label_days(l, days)[0]), [])} for l in s["labels"]]
        scenes[scid] = {"layers": {k: v for k, v in L.items() if v}, "labels": [t for t in T if t["ids"]], **({"whole": whole[scid]} if scid in whole else {})}
        seen = {}
        for l in s["labels"]:
            a, b = label_days(l, days)
            for i in label.get((scid, l["layer"], l["text"], a), []):
                q = seen.get(i); seen[i] = [min(a, q[0]), max(b, q[1])] if q else [a, b]
        for i in whole.get(scid, []):
            seen.setdefault(i, wdays.get(scid, days))
        for ids in L.values():
            for i in ids:
                seen.setdefault(i, days)
        for i, d in seen.items():
            out[i]["scenes"].append({"id": scid, "days": d})
    # episodes: the parts each idea names; the row opens at the idea that names a part most
    moments = {}
    for ep, e in D["episodes"].items():
        for cut, p in e["cuts"].items():
            I, best = [], {}
            for d in p.get("ideas") or []:
                n = collections.Counter(); first = {}
                for l in p["lines"]:
                    if l["idea"] == d["id"]:
                        for i in sorted(lines.get(f"{d['id']}:{l['id']}", ())):
                            n[i] += 1; first.setdefault(i, l["start"])
                I.append({"idea": d["id"], "start": d["start"], "ids": sorted(first, key=lambda i: (first[i], i))})
                for i in n:
                    if i not in best or n[i] > best[i][0]:
                        best[i] = (n[i], first[i], d["title"])
            if I:
                moments.setdefault(ep, {})[cut] = I
            for i, (_, t, title) in best.items():
                out[i]["episodes"].append({"ep": ep, "cut": cut, "t": round(t, 1), "title": title})
    for ch, b in D["boards"].items():
        for st in b["stops"]:
            used = {m for m in re.findall(r"E\d\d\.\d\d\.\d\d#f\d+", json.dumps({k: v for k, v in st.items() if k not in ("more", "test")}))}
            for i in sorted({i for k in used if k in F for i in facts.get(k, ()) if k.split("#")[0] in S[i]["home_cards"]}):
                out[i]["boards"].append({"ch": ch, "stop": int(st["id"].split(".s")[1]), "title": st["title"]})
    # what changes on a day, anywhere in the body — each row opens the card its fact is on
    days = []
    for r in A["day_table"]:
        ks = [k for k in r["facts"] if k in F]
        if ks and not r.get("more_only") and r["basis"] != "order":
            days.append({"days": r["days"], "basis": r["basis"], "what": r["what"], "card": ks[0].split("#")[0], "ids": r["structures"]})
    drawn = {i for i, x in out.items() if x["scenes"]}
    keep = {i: x for i, x in out.items() if any(x[k] for k in ("teach", "cards", "scenes", "episodes", "boards"))}
    report = {"facts that link to nothing": sorted(k for k in F if F[k]["where"] == "main" and not facts[k]),
              "drawn, not taught yet": sorted(i for i in drawn if not out[i]["teach"]),
              "taught, never drawn": sorted(i for i, x in keep.items() if x["teach"] and i not in drawn),
              "waiting for their card (not in the app)": sorted(set(out) - set(keep))}
    return ({"spec": 1, "note": "Built by tools/index/build_index.py --write. Never edit by hand.", "book": BOOK, "structures": keep, "scenes": scenes,
             "moments": moments, "days": days, "ids": sorted(S), "retired": A.get("retired", {})}, report)


def label_days(l, days):
    d = l.get("days")
    return [d[0], d[1]] if d else days


def precheck(D, A):
    """The hand-made file on its own, before anything is built from it: a typing mistake never goes by in silence."""
    e, ids = [], {s["id"] for s in A["structures"]}
    bad = lambda code, msg: e.append((code, msg))
    facts = {c: {f["id"] for f in x["facts"]} for c, x in D["cards"].items()}
    lines = {ep: {f"{d['id']}:{l['id']}" for cut, L in s.get("ideas", {}).items() for d in L for l in s["scripts"][cut]} for ep, s in D["scripts"].items()}
    loose = {(x["scene"], x["layer"]) for x in A["scene_layers"] if x.get("not_a_structure")}
    def fact(where, k):      # a card that is still a draft can't be checked yet; an unknown one is a mistake
        c, _, f = k.partition("#")
        if c not in D["concepts"]: bad("ref", f"{where}: card {c} does not exist")
        elif f and c in facts and f not in facts[c]: bad("ref", f"{where}: {k} does not exist")
    def line(where, k):
        ep = k.split(".")[0]
        if ep in lines and k not in lines[ep]: bad("ref", f"{where}: line {k} does not exist")
    for t in ("scene_layers", "scene_labels", "whole_scene", "sheet_rows", "books_differ_rows", "day_table"):
        for x in A[t]:
            n = f"{t} {x.get('sheet') or x.get('row') or x.get('what') or x['scene'] + ' ' + x.get('layer', '')}"
            for i in x["structures"]:
                if i not in ids: bad("ref", f"{n}: {i} does not exist")
            for k in x.get("cards", []) + x.get("facts", []): fact(n, k)
            if t in ("scene_labels", "whole_scene") and not x["structures"] and (x["scene"], x.get("layer")) not in loose: bad("undecided", f"{n}: “{x.get('text', '')}” has no structure")
    for s in A["structures"]:
        for c in s["home_cards"]: fact(s["id"], c)
    for t, k in (("links_by_hand", "facts"), ("never_link", "fact"), ("episode_links_by_hand", "line"), ("episode_never_link", "line")):
        for x in A[t]:
            if x["structure"] not in ids: bad("ref", f"{t}: {x['structure']} does not exist")
            for v in x[k] if isinstance(x[k], list) else [x[k]]: (line if k == "line" else fact)(t, v)
    for i in A.get("retired", {}):
        if i in ids: bad("twice", f"{i} is retired and still in use")
    return e


def check(ix, D, A, old=None):
    """Every link opens; every layer and label is decided; no id is lost or has two owners."""
    e, S, ids = [], ix["structures"], {s["id"] for s in A["structures"]}
    okc = lambda c: c in D["cards"] and D["cards"][c]["status"] in SHOWN
    fact = lambda c, f: okc(c) and f in {x["id"] for x in D["cards"][c]["facts"]}
    bad = lambda code, msg: e.append((code, msg))
    for sid, s in S.items():
        if not re.fullmatch(r"st\.[a-z0-9]+(-[a-z0-9]+)*", sid): bad("id", f"{sid}: ids are st. + lower-case words joined by -")
        for x in s["teach"]:
            for f in x["facts"]:
                if not fact(x["card"], f): bad("link", f"{sid}: {x['card']}#{f} does not exist or is not shown to learners")
        for c in s["cards"] + [x["card"] for x in s["differs"]]:
            if not okc(c): bad("link", f"{sid}: card {c} does not exist or is not shown to learners")
        for x in s["differs"]:
            if "fact" in x and not fact(x["card"], x["fact"]): bad("link", f"{sid}: {x['card']}#{x['fact']} does not exist")
        for x in s["scenes"]:
            sc = D["scenes"].get(x["id"])
            if not sc: bad("link", f"{sid}: scene {x['id']} does not exist")
            elif x["days"][0] < min(day_list(sc)) or x["days"][1] > max(day_list(sc)): bad("day", f"{sid}: {x['id']} does not reach days {x['days']}")
        for x in s["episodes"]:
            p = D["episodes"].get(x["ep"], {}).get("cuts", {}).get(x["cut"])
            if not p: bad("link", f"{sid}: {x['ep']} {x['cut']} is not published")
            elif not 0 <= x["t"] <= p["duration"]: bad("time", f"{sid}: {x['ep']} {x['cut']} has no second {x['t']}")
        for x in s["boards"]:
            if f"{x['ch']}.B.s{x['stop']}" not in {q["id"] for q in D["boards"].get(x["ch"], {"stops": []})["stops"]}: bad("link", f"{sid}: board {x['ch']} has no stop {x['stop']}")
        for r in s["sources"]:
            if r not in D["registry"]: bad("link", f"{sid}: source {r} is not in the registry")
    for scid, x in ix["scenes"].items():
        for i in [i for v in x["layers"].values() for i in v] + [i for t in x["labels"] for i in t["ids"]] + x.get("whole", []):
            if i not in S: bad("link", f"{scid}: {i} is not in the index")
    for r in ix["days"]:
        if not okc(r["card"]): bad("link", f"day row “{r['what']}”: card {r['card']} is not shown to learners")
    # the hand-made file
    for s in A["structures"]:
        for i in [s["part_of"], s.get("replaced_by"), *s["becomes"]]:
            for q in i if isinstance(i, list) else [i]:
                if q and q not in ids: bad("ref", f"{s['id']}: {q} does not exist")
        for a in s["aliases"]:
            if a["rel"] == "context" and not a.get("only_in") and not a.get("not_in"): bad("context", f"{s['id']}: “{a['n']}” needs only_in, not_in or by hand")
        if ids_twice := [q for q in s["home_cards"] if s["home_cards"].count(q) > 1]: bad("twice", f"{s['id']}: home card {ids_twice[0]} twice")
        if any(okc(c) for c in s["home_cards"]):
            got = {x["card"] for x in S.get(s["id"], {"teach": []})["teach"]}
            for c in s["home_cards"]:
                if okc(c) and c not in got: bad("home", f"{s['id']}: home card {c} has no fact about it")
    if len(ids) != len(A["structures"]): bad("twice", "one id is used by two structures")
    own = collections.defaultdict(set)
    for s in A["structures"]:
        for a in s["aliases"]:
            if a["rel"] in ("same", "narrower"): own[re.sub(r"\s+", " ", fold(a["n"])).strip().lower()].add(s["id"])
    for n, v in own.items():
        if len(v) > 1: bad("twice", f"“{n}” names {', '.join(sorted(v))}")
    lay = {(x["scene"], x["layer"]): x for x in A["scene_layers"]}
    lab = {(x["scene"], x["layer"], x["text"], x["days"][0]) for x in A["scene_labels"]}
    for scid, s in D["scenes"].items():
        days = [min(day_list(s)), max(day_list(s))]
        for l in s["layers"]:
            x = lay.get((scid, l["id"]))
            if not x or not (x["structures"] or x.get("not_a_structure")): bad("undecided", f"{scid}: layer {l['id']} has no structure and is not marked not_a_structure")
        for l in s["labels"]:
            if (scid, l["layer"], l["text"], label_days(l, days)[0]) not in lab: bad("undecided", f"{scid}: label “{l['text']}” ({l['layer']}, day {label_days(l, days)[0]:g}) is not in aliases.json")
    if old:
        for i in old.get("ids", []):
            if i not in ids and i not in ix["retired"]: bad("lost", f"{i} was in the index and has gone: ids are permanent — add it to retired in aliases.json")
    return e


def selftest(D, A):
    assert not precheck(D, A), precheck(D, A)[:3]
    ix, _ = build(D, A); assert not check(ix, D, A, ix), check(ix, D, A, ix)[:3]
    n = "st.notochord"; S = lambda x: x["structures"][n]; hits = 0
    codes = lambda x, a, old=None: {c for c, _ in check(x, D, a, old)}
    for code, f in [("link", lambda x: S(x)["teach"][0].update(facts=["f99"])), ("link", lambda x: S(x)["cards"].append("E99.99.99")), ("link", lambda x: S(x)["scenes"][0].update(id="sc-none")),
                    ("day", lambda x: S(x)["scenes"][0].update(days=[-5, 999])), ("time", lambda x: S(x)["episodes"][0].update(t=1e6)), ("link", lambda x: S(x)["boards"].append({"ch": "E06", "stop": 99, "title": ""})),
                    ("link", lambda x: S(x).update(sources=["R99"])), ("link", lambda x: x["days"][0].update(card="E99.99.99"))]:
        x = copy.deepcopy(ix); f(x); assert code in codes(x, A), (code, "not caught"); hits += 1
    def gone(a): a["structures"] = [s for s in a["structures"] if s["id"] != n]
    st = lambda a, i=n: next(s for s in a["structures"] if s["id"] == i)
    for code, f in [("lost", gone), ("undecided", lambda a: a["scene_layers"].pop(0)), ("undecided", lambda a: a["scene_labels"].pop(0)), ("twice", lambda a: st(a, "st.amnion")["aliases"].append({"n": "Notochord", "rel": "same"})),
                    ("context", lambda a: st(a)["aliases"].append({"n": "rod", "rel": "context"})), ("home", lambda a: st(a)["home_cards"].append("E08.04.02")), ("ref", lambda a: st(a).update(part_of="st.none"))]:
        a = copy.deepcopy(A); f(a)
        assert code in codes(ix, a, ix), (code, "not caught"); hits += 1
    row = lambda t, **k: (lambda a: a[t][0].update(k))
    for code, f in [("ref", row("never_link", fact="E05.02.01#f99")), ("ref", row("day_table", facts=["E05.02.01#f99"])), ("ref", row("day_table", structures=["st.none"])), ("ref", row("episode_links_by_hand", line="S1E01.G.i02:G99")),
                    ("ref", row("episode_never_link", structure="st.none")), ("ref", row("sheet_rows", cards=["E99.99.99"])), ("ref", row("sheet_rows", structures=["st.none"])), ("ref", row("scene_layers", structures=["st.none"])),
                    ("ref", lambda a: st(a)["home_cards"].append("E99.99.99")), ("undecided", row("scene_labels", structures=[])), ("twice", lambda a: a["retired"].update({n: "x"}))]:
        a = copy.deepcopy(A); f(a); assert code in {c for c, _ in precheck(D, a)}, (code, "not caught"); hits += 1
    M = Matcher([{"id": "a", "aliases": [{"n": "yolk sac", "rel": "same"}]}, {"id": "b", "aliases": [{"n": "primitive yolk sac", "rel": "same"}, {"n": "sac wall", "rel": "context", "only_in": ["E04", "by hand"]}]},
                 {"id": "c", "aliases": [{"n": "lung bud", "rel": "same", "no_plural": True}, {"n": "AVE", "rel": "same"}]}, {"id": "d", "aliases": [{"n": "lung buds", "rel": "same"}]}])
    for text, place, want in [("The primitive yolk sac shrinks", "E04.01.01", "b"), ("Two yolk-sacs", "E04.01.01", "a"), ("The sac wall", "E04.01.01", "b"), ("The sac wall", "E05.01.01", ""), ("The lung bud", "E14", "c"),
                              ("The lung buds", "E14", "d"), ("They have the AVE", "E05", "c"), ("They have", "E05", "")]:
        assert "".join(sorted(M.find(text, place))) == want, (text, M.find(text, place)); hits += 1
    print(f"structure index selftest: {hits} cases, each caught or matched as it should")


def compare(D, A, path):
    """The links by the rules against a reviewed draft: teaches, mentions and episode lines, for what is on main."""
    facts, lines = link(D, A); home = {s["id"]: set(s["home_cards"]) for s in A["structures"]}
    got = {(i, k, "teaches" if k.split("#")[0] in home[i] else "mentions") for k, v in facts.items() for i in v} | {(i, k, "episode") for k, v in lines.items() for i in v}
    want = set()
    for x in load(path)["entries"]:
        want |= {(x["id"], f"{t['card']}#{f}", "teaches") for t in x["teaches"] if t["card"] in D["cards"] for f in t.get("facts", []) + t.get("more", [])}
        want |= {(x["id"], m, "mentions") for m in x["mentions"] if m.split("#")[0] in D["cards"]}
        want |= {(x["id"], f"{q['idea']}:{l}", "episode") for q in x["episodes"] if q["idea"].split(".")[0] in D["scripts"] for l in q["lines"]}
    print(f"compare: {len(want)} links in the draft, {len(got)} built, {len(want - got)} missing, {len(got - want)} extra")
    for t, d in (("missing", want - got), ("extra", got - want)):
        for x in sorted(d)[:20]: print(f"  {t}: {' · '.join(x)}")
    return want == got


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for f in ("write", "dry-run", "debug", "preview", "selftest"): p.add_argument("--" + f, action="store_true")
    p.add_argument("--only"); p.add_argument("--compare")
    a = p.parse_args(); D, A = read_data(), load(ROOT / "content" / BOOK / "structures" / "aliases.json")
    if a.selftest: return selftest(D, A)
    if a.compare: return sys.exit(0 if compare(D, A, a.compare) else 1)
    if pre := precheck(D, A):
        for c, m in pre[:40]: print(f"  FAIL [{c}] {m}")
        print(f"structure index: {len(pre)} errors in aliases.json, nothing built"); sys.exit(1)
    why = {} if a.debug else None
    ix, rep = build(D, A, why); f = ROOT / OUT; old = load(f) if f.exists() else None
    if a.only:
        print(json.dumps(ix["structures"].get(a.only, "not in the app yet"), ensure_ascii=False, indent=1))
        for k, v in (why or {}).items():
            if a.only in v: print(f"  {k}  ← {v[a.only]}")
        return
    rep["episodes named by hand whose script is not on main yet"] = sorted({x["line"].split(".")[0] for t in ("episode_links_by_hand", "episode_never_link") for x in A[t]} - set(D["scripts"]))
    errs = check(ix, D, A, old)
    text = json.dumps(ix, ensure_ascii=False, separators=(",", ":")) + "\n"
    if a.preview:
        for i, s in ix["structures"].items(): print(f"{i}: {len(s['teach'])} teach, {len(s['cards'])} name it, {len(s['scenes'])} scenes, {len(s['episodes'])} episodes, {len(s['boards'])} stops, {len(s['differs'])} differ")
    if a.write and not a.dry_run and not errs: f.write_text(text, encoding="utf-8", newline="\n")
    elif not a.write and (not f.exists() or f.read_text(encoding="utf-8") != text): errs.append(("stale", f"{OUT} is not what the data gives: run tools/index/build_index.py --write"))
    print(f"structure index: {len(ix['structures'])} of {len(A['structures'])} structures in the app, {len(ix['days'])} day rows, {len(text) // 1024} KB · {len(errs)} errors")
    for k, v in rep.items(): print(f"  {k}: {len(v)}" + (" — " + ", ".join(v[:200 if a.debug else 6]) + ("…" if len(v) > 6 and not a.debug else "") if v else ""))
    for c, m in errs[:40]: print(f"  FAIL [{c}] {m}")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
