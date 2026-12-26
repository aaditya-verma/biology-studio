#!/usr/bin/env python3
"""Biology Studio — "How far along": a % for all the work, for every group and for every step (PCT). Owner doc: tools/live/README.md.
Nothing here is typed by hand: the numbers come from studio-docs/build/steps.json (status, est, runs, needs, checks, inputs), the live
sub-steps the status ticker reads, curriculum/roadmap.md (work that has no step yet) and content/ (counts, as a cross-check).
Weights: studio-docs/build/progress-weights.json (EDIT there, not here).

  python tools/live/progress.py                   write out/live/progress.html and print the groups
  python tools/live/progress.py --dry-run         print only          --debug   also print why each step has its %
  python tools/live/progress.py --only V5d        one step            --json    the whole model
  python tools/live/progress.py --today 2026-12-25    work it out as on this day (tests)
  python tools/live/progress.py --check           check progress-weights.json; exit 1 on an error
  python tools/live/progress.py --selftest        the rules on a fake steps.json with known answers
  python tools/live/progress.py --page-check [--shots DIR] [--page FILE] [--scheme light|dark]   every layout size,
                                                  light + dark, 100/125/200 % text (--scheme: run the two halves side by side)
  python tools/live/progress.py --hook FILE [--dry-run]   add the panel to a status_refresh.py (keeps a .bak; safe to run twice)
--preview is accepted and changes nothing (already fast). Page debug: ?debug=progress (or ?debug=1).

A step's %: closed (done, or built and waiting for the owner's check, which is a step of its own) = 100 · not started = 0 · started =
(finished parts + how far the open part is) ÷ parts, where the open part is its live sub-steps (4 of 8 = half) or else half; a started
step with nothing to go on = in_progress; never above open_cap until it is closed. A finished Cowork draft that waits for its commit
(tools/live/cowork.py) counts as started: at least in_progress, never closed.
"""
import datetime as dt, html, json, math, os, re, subprocess, sys, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "out" / "live"
STEPS, WEIGHTS, ROADMAP = "studio-docs/build/steps.json", "studio-docs/build/progress-weights.json", "studio-docs/curriculum/roadmap.md"
CLOSED = ("done", "owner check")       # EDIT: the step's own work is finished
STARTED = ("in progress", "gates")
RESTING = ("idea", "parked", "proposed")
PACE_DAYS = 7                          # EDIT: the pace line looks back this many days
LANES = {"lock": "Lock lane", "gpu": "GPU lane", "cowork": "Cowork and no-lock chats", "owner": "Owner lane"}
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass


def sibling(name):
    """A file next to this one. The ticker loads this file by its path, so a plain import would not find it."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("bio_" + name, Path(__file__).resolve().parent / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


try:
    cowork, _cowork_err = sibling("cowork"), ""
except Exception as _e:   # noqa: BLE001 — How far along must draw without it
    cowork, _cowork_err = None, type(_e).__name__
try:      # the GPU lane panel (GNQ); its data is written by tools/gpu-night/night.py
    gpu_night, _gpu_err = sibling("../gpu-night/panel"), ""
except Exception as _e:   # noqa: BLE001
    gpu_night, _gpu_err = None, type(_e).__name__


# ---- reading ---------------------------------------------------------------------------------------------------------
def clean_env():
    """Without git's own variables: inside a git hook they point every git command at the repo being committed, whatever cwd says."""
    return {**{k: v for k, v in os.environ.items() if not k.startswith("GIT_")}, "PYTHONUTF8": "1", "GIT_OPTIONAL_LOCKS": "0"}


def _run(*args, cwd=ROOT, timeout=20):
    p = subprocess.run(args, cwd=str(cwd), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout,
                       env=clean_env())
    return p.stdout if p.returncode == 0 else None


class Content:
    """Read-only access to content/. The ticker's copy of main (out/live/_main/<sha>) has no content folder, so there it asks git for that commit."""
    def __init__(self, root=ROOT):
        self.root = Path(root)
        self.sha = self.root.name if not (self.root / "content").is_dir() and re.fullmatch(r"[0-9a-f]{40}", self.root.name) else None

    def json(self, rel):
        try:
            t = _run("git", "show", f"{self.sha}:{rel}", cwd=self.root) if self.sha else (self.root / rel).read_text(encoding="utf-8")
            return json.loads(t) if t else None
        except (OSError, ValueError, subprocess.SubprocessError):
            return None

    def files(self, rel):
        try:
            if self.sha:
                # --full-tree: the paths start at the top of the repo, wherever this copy sits
                return (_run("git", "ls-tree", "-r", "--full-tree", "--name-only", self.sha, rel, cwd=self.root) or "").splitlines()
            return [p.relative_to(self.root).as_posix() for p in (self.root / rel).rglob("*") if p.is_file()]
        except (OSError, subprocess.SubprocessError):
            return []


def read_content(root=ROOT):
    c = Content(root)
    cards, cmap = c.json("content/E/cards/index.json"), c.json("content/E/map.json")
    out = {"cards": {}, "concepts": {}, "scripts": set(), "parked_scripts": set(), "published": set(), "home": None, "read": bool(cards or cmap)}
    try:
        out["cards"] = {x["id"]: x.get("status", "?") for x in (cards or {}).get("cards", [])}
        out["concepts"] = {x["id"]: x["ch"] for x in (cmap or {}).get("concepts", [])}
    except (TypeError, KeyError, AttributeError):
        out["read"] = False
    for f in c.files("content/E/episodes"):
        m = re.fullmatch(r"content/E/episodes/(S\d+E\d+)/(script\.json|play/index\.json)", f)
        if m:
            out["scripts" if m[2] == "script.json" else "published"].add(m[1])
    for up in Path(root).resolve().parents:        # Studio home, on the owner's laptop only: scripts written but not in the repo yet
        if (up / "handoff").is_dir():
            out["parked_scripts"] = {p.parent.name for p in (up / "handoff").glob("*/content/E/episodes/S*E*/script.json")} - out["scripts"]
            out["home"] = up
            break
    return out


def read_roadmap(text):
    """{season number: {title, chapters, episodes: [{id, title, cards}]}}"""
    seasons, cur = {}, None
    for ln in (text or "").splitlines():
        m = re.match(r"### S(\d+) — [“\"](.+?)[”\"] · ((?:E\d\d(?:, )?)+)", ln)
        if m:
            cur = seasons[int(m[1])] = {"title": m[2], "chapters": m[3].split(", "), "episodes": []}
            continue
        m = re.match(r"\| \**(S(\d+)E\d+)\** \| (.+?) \| (.+?) \|", ln)
        if m and cur is not None and seasons.get(int(m[2])) is cur:
            cur["episodes"].append({"id": m[1], "title": m[3], "cards": re.findall(r"E\d\d\.\d\d\.\d\d", m[4])})
    return seasons


def check_weights(w):
    E = []
    if not isinstance(w, dict) or w.get("schema") != 1:
        return ["schema 1 expected"]
    pos = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0
    kinds = w.get("kinds") if isinstance(w.get("kinds"), dict) else {}
    for k in ("research", "script", "cards", "scene", "render", "play", "app", "fix", "plan", "gate", "idea", "owner_check", "owner_question", "prof"):
        if k not in kinds:
            E.append(f"kinds: `{k}` missing")
    for k, v in kinds.items():
        if not isinstance(v, dict) or not pos(v.get("hours")) or not v.get("name") or not v.get("why"):
            E.append(f"kinds.{k}: needs name, hours > 0 and why")
        elif any(x in v and not pos(v[x]) for x in ("nights", "wait_days")):
            E.append(f"kinds.{k}: nights / wait_days must be > 0")
    for k in ("night_hours", "wait_day_hours", "cards_per_batch", "in_progress", "open_cap"):
        if not isinstance(w.get(k), dict) or not pos(w[k].get("value")) or not w[k].get("why"):
            E.append(f"{k}: needs value > 0 and why")
        elif k in ("in_progress", "open_cap") and w[k]["value"] >= 100:
            E.append(f"{k}: must be below 100")
    if not isinstance(w.get("size_hours"), dict) or not all(pos(w["size_hours"].get(x)) for x in "SML"):
        E.append("size_hours: S, M and L need hours > 0")
    for k in ("planned_episode", "planned_season"):
        v = w.get(k, {}).get("value") if isinstance(w.get(k), dict) else None
        if not isinstance(v, list) or any(x not in kinds for x in v):
            E.append(f"{k}: value must be a list of kinds")
    for k in ("kind_rules", "season_rules"):
        if not isinstance(w.get(k), list) or not w[k]:
            E.append(f"{k}: a list expected"); continue
        for r in w[k]:
            try:
                re.compile(r.get("ids", ""))
                if k == "kind_rules" and (r.get("kind") not in kinds or not (r.get("ids") or r.get("types"))):
                    E.append(f"kind_rules: bad rule {r}")
                if k == "season_rules" and (not isinstance(r.get("season"), int) or not r.get("ids")):
                    E.append(f"season_rules: bad rule {r}")
            except (re.error, AttributeError, TypeError):
                E.append(f"{k}: bad rule {r}")
    return E


# ---- one step --------------------------------------------------------------------------------------------------------
def _date(s):
    try:
        return dt.date.fromisoformat(str(s)[:10])
    except ValueError:
        return None


def rows_of(x):
    return [r for r in x if isinstance(r, dict)] if isinstance(x, list) else []


def tidy(s):
    """A row whose lists and checks have the shape the rest expects: one badly typed field must not blank the whole panel."""
    texts = lambda v: [x for x in v if isinstance(x, str)] if isinstance(v, list) else []
    c = s.get("check")
    return dict(s, uses=texts(s.get("uses")), needs=texts(s.get("needs")), check=c if isinstance(c, dict) and isinstance(c.get("id"), str) else None)


def kind_of(s, w):
    for r in w["kind_rules"]:
        if (r.get("ids") and re.fullmatch(r["ids"], s["id"])) or s.get("type") in r.get("types", []):
            return r["kind"]
    return "app"


def season_of(sid, w, roadmap, kind="", title=""):
    m = re.match(r"S(\d+)(?:E\d+|GATE)", sid)
    if m:
        return int(m[1])
    m = re.fullmatch(r"X1\.(\d\d)", sid)
    if m:
        return next((n for n, x in roadmap.items() if f"E{m[1]}" in x["chapters"]), 0)
    n = next((r["season"] for r in w["season_rules"] if re.fullmatch(r["ids"], sid)), 0)
    m = re.search(r"\bCh (\d{1,2})\b", title) if not n and kind == "cards" else None     # a new cards row finds its season by its chapter
    return next((s for s, x in roadmap.items() if m and f"E{int(m[1]):02d}" in x["chapters"]), 0) if m else n


def lane_of(s, kind):
    if kind == "gate" or s.get("uses") == ["prof"]:
        return "owner"
    return "lock" if s.get("lock") else "gpu" if "gpu" in (s.get("uses") or []) else "cowork"


def est_chats(s):
    v = (s.get("est") or {}).get("chats") if isinstance(s.get("est"), dict) else None
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0 else None


def weigh(kind, w, s=None, chat_hours=1.0):
    """(hours, where they come from)"""
    k, s = w["kinds"][kind], s or {}
    n = est_chats(s)
    if n is None:
        if kind == "idea" and s.get("size") in ("S", "M", "L"):
            return w["size_hours"][s["size"]], f"size {s['size']}"
        return k["hours"] + k.get("nights", 0) * w["night_hours"]["value"] + k.get("wait_days", 0) * w["wait_day_hours"]["value"], f"default for {k['name'].lower()}"
    days = s["est"].get("days")
    days = days if isinstance(days, (int, float)) and not isinstance(days, bool) and days > 0 else 0
    nights = "gpu" in (s.get("uses") or [])
    return (n * chat_hours + days * w["night_hours" if nights else "wait_day_hours"]["value"],
            f"its estimate: {n:g} chat{'s' if n != 1 else ''}" + (f" + {days:g} {'nights' if nights else 'days'}" if days else ""))


def own_runs(s):
    """The runs that did this step's own work: a research chat logged on a build row is not one of its parts."""
    fam = lambda t: "Build" if t == "Fix" else t
    out = []
    for r in rows_of(s.get("runs")):
        p = [x.strip() for x in str(r.get("chat") or "").split("·")]
        if len(p) < 3 or fam(p[1]) == fam(s.get("type")):
            out.append(r)
    return out


def live_substeps(s, notes, chats):
    """(done, total, source) of the step's open part, from the ticker's sub-step notes or its chat's task list; None if there are none."""
    opened = [r for r in own_runs(s) if not r.get("end")]
    cur = (notes or {}).get("current") if isinstance(notes, dict) else None
    if isinstance(cur, dict) and cur.get("id") == s["id"] and not cur.get("_closed"):
        subs = rows_of(cur.get("substeps"))
        if subs:
            return sum(x.get("status") == "done" for x in subs), len(subs), "sub-step notes"
    names = {str(r.get("chat") or "").strip() for r in opened} - {""}
    best = None
    for c in rows_of(chats):
        if c.get("turn") and c.get("plan") and str(c.get("title") or "").strip() in names and (best is None or (c.get("last") or 0) > (best.get("last") or 0)):
            best = c
    if best:
        return sum(p[1] == "completed" for p in best["plan"]), len(best["plan"]), "its chat's task list"
    return None


def step_pct(s, w, notes=None, chats=None, draft=None):
    """(%, why). draft: the handoff folder with its finished draft, not committed yet: started, never closed."""
    p, why = _step_pct(s, w, notes, chats)
    start = float(w["in_progress"]["value"])
    return (start, f"drafted in Cowork (handoff/{draft}), waiting for commit") if draft and p < start else (p, why)


def _step_pct(s, w, notes, chats):
    st = s.get("status")
    if st in CLOSED:
        return 100.0, "done" if st == "done" else "built; the owner's check is counted on its own"
    runs = own_runs(s)
    ended = [r for r in runs if r.get("end") and r.get("outcome") in ("done", "partial")]
    opened = [r for r in runs if not r.get("end")]
    if st in RESTING or (st not in STARTED and not ended and not opened):
        return 0.0, "not started"
    total = max(1, math.ceil(est_chats(s) or 1))
    n = float(len(ended))
    if n >= total:     # every planned chat has run; if none of them said done, the last one is only half finished
        n = total if any(r["outcome"] == "done" for r in ended) else total - 0.5
    sub = live_substeps(s, notes, chats)
    if n or opened or sub:
        now = sub[0] / sub[1] if sub else 0.5 if opened else 0
        p = 100 * max(n, min(n, total - 1) + now if opened or sub else 0) / total      # never less than the parts already finished
        half = len(ended) >= total and n < total
        why = f"{len(ended)} of {total} part{'s' if total > 1 else ''} run" + (", the last one only partly done" if half else "") + (f", {sub[0]} of {sub[1]} sub-steps of the open one ({sub[2]})" if sub else ", one open" if opened else "")
    else:
        p, why = w["in_progress"]["value"], "started, no parts or sub-steps written"
    cap = w["open_cap"]["value"]
    return (cap, why + "; not closed yet") if p > cap else (float(p), why)


def waiting_on(s, by):
    if s.get("status") == "done":
        return []
    c = s.get("check") if isinstance(s.get("check"), dict) else {}
    if s.get("status") == "owner check":
        return [f"{c.get('id')} (owner check)"] if c.get("state") == "open" else []
    out = [n for n in s.get("needs") or [] if by.get(n, {}).get("status") not in CLOSED]
    out += [f"{x.get('id')} (your answer)" for x in rows_of(s.get("inputs")) if x.get("status") == "open" and x.get("blocks")]
    return out


# ---- the whole thing -------------------------------------------------------------------------------------------------
def items_of(doc, w, roadmap, content, notes=None, chats=None):
    """Every piece of work as a flat list: steps, owner checks and questions, and roadmap work with no step yet."""
    steps = [tidy(s) for s in rows_of(doc["steps"]) if isinstance(s.get("id"), str)]
    by = {s["id"]: s for s in steps}
    cal = doc.get("calendar") if isinstance(doc.get("calendar"), dict) else {}
    num = lambda k, d: cal[k] if isinstance(cal.get(k), (int, float)) and cal[k] > 0 else d
    chat_h = num("chat_min", 60) / 60
    items, checks = [], {}
    drafts = {"steps": {}, "cards": {}}
    if cowork and content.get("home"):
        try:
            drafts = cowork.drafts(content["home"], {s["id"]: str(s.get("status")) for s in steps})
        except Exception:   # noqa: BLE001 — no credit rather than no panel; the Cowork lane panel says what broke
            pass
    for s in steps:
        kind, season = kind_of(s, w), season_of(s["id"], w, roadmap, kind_of(s, w), str(s.get("title") or ""))
        hours, src = weigh(kind, w, s, chat_h)
        pct, why = step_pct(s, w, notes, chats, drafts["steps"].get(s["id"]))
        ends = sorted(filter(None, (_date(r.get("end")) for r in rows_of(s.get("runs")))))
        items.append(dict(id=s["id"], title=str(s.get("title") or s["id"]), season=season, lane=lane_of(s, kind), kind=kind, w=hours, src=src, pct=pct, why=why,
                          status=str(s.get("status")), waiting=waiting_on(s, by), planned=False, closed=ends[-1].isoformat() if pct == 100 and ends else None))
        c = s.get("check")
        if isinstance(c, dict) and c.get("id"):
            old = checks.get(c["id"])
            opened = c.get("state") == "open"
            if old is None:
                checks[c["id"]] = dict(id=c["id"], title=str(s.get("title") or s["id"]), season=season, open=opened, since=c.get("since"),
                                       due=s.get("status") == "owner check", prof=c.get("by") == "Professor", steps=[s["id"]])
            else:
                old["steps"].append(s["id"]); old["open"] |= opened; old["due"] |= s.get("status") == "owner check"
        for x in rows_of(s.get("inputs")):
            opened = x.get("status") == "open"
            k = "prof" if x.get("for") == "prof" else "owner_question"
            soft = not opened and "not yet confirmed by you" in str(x.get("answer") or "")
            items.append(dict(id=str(x.get("id")), title=str(x.get("ask") or ""), season=season, lane="owner", kind=k, w=w["kinds"][k]["hours"], src="default", pct=0.0 if opened else 100.0,
                              why="open" if opened else "answered with the recommended pick; you can still change it" if soft else "answered",
                              status="open" if opened else "answered", waiting=[], planned=False, soft=soft, closed=(_date(x.get("on")) or "") and str(x["on"])[:10] or None))
    for c in checks.values():
        k = "prof" if c["prof"] else "owner_check"
        items.append(dict(id=c["id"], title=c["title"], season=c["season"], lane="owner", kind=k, w=w["kinds"][k]["hours"], src="default", pct=0.0 if c["open"] else 100.0,
                          why=("open" if c["due"] else "comes with its step") if c["open"] else "answered", status="open" if c["open"] else "answered",
                          waiting=[i for i in c["steps"] if by[i].get("status") not in CLOSED] if c["open"] else [], planned=False,
                          closed=None if c["open"] or not _date(c["since"]) else str(c["since"])[:10]))
    # roadmap work with no step yet
    lanes = {"script": "cowork", "research": "cowork", "plan": "cowork", "scene": "gpu", "render": "gpu", "gate": "owner"}
    suffix = {"script": "P", "scene": "V", "render": "R", "play": "L"}

    def plan(i, title, season, kind):
        items.append(dict(id=i, title=title, season=season, lane=lanes.get(kind, "lock"), kind=kind, w=weigh(kind, w)[0], src=weigh(kind, w)[1], pct=0.0, why="on the roadmap, no step yet",
                          status="planned", waiting=[], planned=True, closed=None))
    for n, sea in sorted(roadmap.items()):
        has = {(x["kind"]) for x in items if x["season"] == n and not x["planned"]}
        for ep in sea["episodes"]:
            if ep["id"] == "S1E01":      # built under its own ids (P1, R1a, R1b, L3F …)
                continue
            for k in w["planned_episode"]["value"]:
                if ep["id"] + suffix.get(k, "?") not in by:
                    plan(ep["id"] + suffix.get(k, "-" + k), ep["title"], n, k)
        if sea["chapters"]:
            want = {i for i, ch in content["concepts"].items() if ch in sea["chapters"]} or {i for ep in sea["episodes"] for i in ep["cards"] if i[:3] in sea["chapters"]}
            todo = len(want - set(content["cards"]))
            rowed = sum(math.ceil(est_chats(by[x["id"]]) or 1) for x in items if x["kind"] == "cards" and x["season"] == n and not x["planned"] and x["pct"] < 100)
            batches = max(0, math.ceil(todo / w["cards_per_batch"]["value"]) - rowed)      # rows that will write some of them are counted already
            ready = {i: f for i, f in drafts["cards"].items() if i in want - set(content["cards"])}      # drafted in Cowork, no step row yet
            started = min(batches, math.ceil(len(ready) / w["cards_per_batch"]["value"]))
            for b in range(batches):
                plan(f"S{n} cards {b + 1}", f"batch {b + 1} of {batches}", n, "cards")
                if b < started:
                    items[-1].update(pct=float(w["in_progress"]["value"]), planned=False, status="drafted",
                                     why=f"{len(ready)} cards drafted in Cowork (handoff/{', '.join(sorted(set(ready.values())))}), waiting for commit, no step row yet")
        for k in w["planned_season"]["value"]:
            if k not in has:
                plan(f"S{n}GATE" if k == "gate" else f"S{n} {k}", f"{w['kinds'][k]['name']}, season {n}", n, k)
    return items


def tally(items, today):
    tot = sum(x["w"] for x in items)
    got = sum(x["w"] * x["pct"] / 100 for x in items)
    since = today - dt.timedelta(days=PACE_DAYS)
    pace = sum(x["w"] for x in items if x["closed"] and since < dt.date.fromisoformat(x["closed"]) <= today)
    return {"hours": round(tot, 2), "done_hours": round(got, 2), "pct": 100 * got / tot if tot else None, "n": len(items), "closed": sum(x["pct"] == 100 for x in items),
            "started": sum(0 < x["pct"] < 100 for x in items), "planned": sum(x["planned"] for x in items), "pace": 100 * pace / tot if tot else None}


def node(key, name, items, today, kids=None, steps=None, counts=None):
    return dict(key=key, name=name, **tally(items, today), kids=kids or [], steps=steps, counts=counts)


def lanes_tree(key, items, w, today):
    out = []
    for ln, lname in LANES.items():
        L = [x for x in items if x["lane"] == ln]
        if L:
            kinds = [k for k in w["kinds"] if any(x["kind"] == k for x in L)]
            out.append(node(f"{key}/{ln}", lname, L, today, kids=[
                node(f"{key}/{ln}/{k}", w["kinds"][k]["name"], K, today, steps=K) for k in kinds for K in [[x for x in L if x["kind"] == k]]]))
    return out


def season_counts(n, sea, items, content):
    """The content cross-check of a season: what is really in the repo, next to what the steps say."""
    eps = [e["id"] for e in sea["episodes"]]
    I = [x for x in items if x["season"] == n]
    by = {x["id"]: x for x in I}
    want = {i for i, ch in content["concepts"].items() if ch in sea["chapters"]}
    have = {i: s for i, s in content["cards"].items() if i in want}
    written = [e for e in eps if e in content["scripts"] or e in content["parked_scripts"]]
    scenes = [x for x in I if x["kind"] == "scene"]
    pub = [e for e in eps if e in content["published"]]
    notes = []
    ahead = [e for e in eps if e in content["parked_scripts"]]
    if ahead:
        notes.append(f"{len(ahead)} scripts are written but wait outside the repo, so their steps are not at 100 %")
    for e in eps:
        L = by.get(e + "L")
        if L and not L["planned"] and (L["pct"] == 100) != (e in pub):
            notes.append(f"{e}: its app step says {L['pct']:.0f} %, but it is {'' if e in pub else 'not '}in the app")
    chapters = []
    for ch in sea["chapters"]:
        w_ = [i for i in want if content["concepts"][i] == ch]
        st = [have[i] for i in w_ if i in have]
        chapters.append({"ch": ch, "all": len(w_), "draft": sum(s == "draft" for s in st), "reviewed": sum(s != "draft" for s in st), "shipped": len(st)})
    return {"scripts": [len(written), len(eps)], "cards": [len(have), len(want)], "scenes": [sum(x["pct"] == 100 for x in scenes), len(scenes)],
            "published": [len(pub), len(eps)], "chapters": chapters, "notes": notes, "read": content["read"]}


def build(doc, w, roadmap=None, content=None, notes=None, chats=None, today=None, end=None, only=None):
    today = today or dt.datetime.now(IST).date()
    roadmap, content = roadmap or {}, content or {"cards": {}, "concepts": {}, "scripts": set(), "parked_scripts": set(), "published": set(), "read": False}
    items = items_of(doc, w, roadmap, content, notes, chats)
    groups, later = [], []
    for n in sorted({x["season"] for x in items} - {0}):
        I = [x for x in items if x["season"] == n]
        sea = roadmap.get(n)
        g = node(f"s{n}", f"Season {n}" + (f": {sea['title']}" if sea else ""), I, today, kids=lanes_tree(f"s{n}", I, w, today),
                 counts=season_counts(n, sea, items, content) if sea else None)
        (groups if n <= 2 else later).append(g)
    if later:
        groups.append(node("later", f"Later seasons ({later[0]['key'][1:]} to {later[-1]['key'][1:]})", [x for x in items if x["season"] > 2], today, kids=later))
    infra = [x for x in items if x["season"] == 0]
    if infra:
        groups.append(node("infra", "Infra: app, tools, all-book research", infra, today, kids=lanes_tree("infra", infra, w, today)))
    mine = [x for x in items if x["kind"] in ("owner_check", "owner_question")]
    prof = [x for x in items if x["kind"] == "prof"]
    lost = [x["id"] for x in infra if x["kind"] == "cards"]
    undated = sum(x["pct"] == 100 and not x["closed"] for x in items)
    return {"today": today.isoformat(), "at": dt.datetime.now(IST).strftime("%H:%M"), "end": end, "errors": [f"no season found for {', '.join(lost)}: add it to season_rules in progress-weights.json"] if lost else [], "overall": node("all", "Overall", items, today), "groups": groups, "undated": undated,
            "inputs": node("inputs", "Your inputs", mine, today, steps=mine), "soft": sum(bool(x.get("soft")) for x in mine), "prof_open": sum(x["pct"] < 100 for x in prof),
            "items": [x for x in items if not only or x["id"] == only]}


def empty(why):
    return {"today": None, "at": dt.datetime.now(IST).strftime("%H:%M"), "end": None, "errors": [why], "overall": None, "groups": [], "inputs": None, "items": [], "undated": 0, "soft": 0, "prof_open": 0}


_content = {}


def load(root=ROOT, notes=None, chats=None, today=None, end=None, only=None):
    """The model from the files. Never raises: a missing or broken steps.json gives an empty model that says why."""
    root = Path(root)
    try:
        doc = json.loads((root / STEPS).read_text(encoding="utf-8"))
        if not isinstance(doc, dict) or not rows_of(doc.get("steps")):
            return empty("steps.json has no steps")
    except (OSError, ValueError) as e:
        return empty(f"steps.json not read ({type(e).__name__})")
    warn = []
    try:
        w = json.loads((root / WEIGHTS).read_text(encoding="utf-8"))
        bad = check_weights(w)
    except (OSError, ValueError) as e:
        bad = [f"not read ({type(e).__name__})"]
    if bad:
        return empty("progress-weights.json: " + "; ".join(bad[:3]))
    try:
        roadmap = read_roadmap((root / ROADMAP).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        roadmap = {}
    if not roadmap:
        warn.append("roadmap.md not read: later seasons are missing from the total")
    try:
        if time.time() - _content.get("t", 0) > 60 or _content.get("root") != root:   # git and folder reads: once a minute is enough
            _content.update(t=time.time(), root=root, data=read_content(root))
        content = _content["data"]
        if not content["read"]:
            warn.append("content counts not read")
        m = build(doc, w, roadmap, content, notes, chats, today, end, only)
    except Exception as e:   # noqa: BLE001 — a dashboard must draw; it says what broke
        return empty(f"not worked out ({type(e).__name__}: {e})"[:160])
    m["errors"] = warn + m["errors"]
    return m


# ---- drawing ---------------------------------------------------------------------------------------------------------
CSS = """<style>
.pg{--pg-line:#d0d7de;--pg-mut:#57606a;--pg-track:#d8dee4;--pg-fill:#1a7f37;--pg-link:#0550ae;--pg-warn:#8a4600;font-size:1rem;line-height:1.4;overflow-wrap:anywhere;container-type:inline-size}
@media(prefers-color-scheme:dark){.pg{--pg-line:#3d444d;--pg-mut:#a5afb9;--pg-track:#3a424c;--pg-fill:#3fb950;--pg-link:#79b8ff;--pg-warn:#e3b341}}
.pg h2{font-size:1.0625rem;margin:0 0 .5rem;scroll-margin-top:.75rem}
.pg h2:focus-visible{outline:3px solid var(--pg-link);outline-offset:2px}
.pg h3{font-size:1rem;margin:0;color:inherit;text-transform:none;letter-spacing:0}
.pg p{margin:.25rem 0}
.pg .pg-big{display:flex;flex-wrap:wrap;align-items:baseline;gap:.25rem .75rem}
.pg .pg-big b{font-size:2rem;line-height:1.1}
.pg .pg-s{color:var(--pg-mut);font-size:.8125rem;font-weight:400}
.pg .pg-warn{color:var(--pg-warn);font-size:.875rem}
.pg .pg-bar{display:block;height:.5rem;border-radius:.25rem;background:var(--pg-track);overflow:hidden}
.pg .pg-bar i{display:block;height:100%;background:var(--pg-fill)}
.pg details{border-top:1px solid var(--pg-line)}
.pg details details{margin-left:.75rem}
.pg summary{display:grid;grid-template-columns:1rem minmax(0,1fr) auto;gap:.125rem .5rem;align-items:center;min-height:2.75rem;min-height:max(44px,2.75rem);padding:.375rem 0;cursor:pointer;list-style:none;box-sizing:border-box}
.pg summary::-webkit-details-marker{display:none}
.pg summary::before{content:"";width:.45rem;height:.45rem;border-right:2px solid var(--pg-mut);border-bottom:2px solid var(--pg-mut);transform:rotate(-45deg);justify-self:center}
.pg details[open]>summary::before{transform:rotate(45deg)}
.pg summary:focus-visible{outline:3px solid var(--pg-link);outline-offset:-1px;border-radius:.25rem}
.pg .pg-n{font-weight:600}
.pg .pg-p{font-weight:700;font-variant-numeric:tabular-nums;white-space:nowrap}
.pg summary>.pg-bar,.pg summary>.pg-s{grid-column:2/-1}
.pg ul{list-style:none;margin:0 0 .5rem 1.5rem;padding:0}
.pg li{display:grid;grid-template-columns:minmax(0,1fr) 4rem 2.75rem;gap:.125rem .5rem;align-items:center;padding:.375rem 0;border-top:1px solid var(--pg-line);font-size:.875rem}
.pg li>.pg-p{text-align:right}
.pg li>.pg-s{grid-column:1/-1}
.pg li>.pg-w{color:var(--pg-warn)}
.pg li.pg-many{display:block}
.pg code{background:none;padding:0;font:600 .8125rem ui-monospace,Consolas,monospace}
.pg .pg-ch{margin:0 0 .5rem 1.5rem}
.pg .pg-jump{display:inline-flex;flex-wrap:wrap;gap:0 .3em;align-items:center;min-height:44px;color:var(--pg-link)}
.pg .pg-jump:focus-visible{outline:3px solid var(--pg-link);outline-offset:2px;border-radius:.25rem}
.pg .pg-dbg{display:none;font:.8125rem/1.4 ui-monospace,Consolas,monospace;color:var(--pg-mut)}
.pg-debug .pg .pg-dbg{display:block;grid-column:1/-1}
/* by the width of the panel in text sizes, not of the screen: big text or a narrow column gets the narrow layout */
@container (min-width:40rem){.pg summary{grid-template-columns:1rem minmax(0,1fr) minmax(5rem,30%) 4rem}.pg summary>.pg-bar{grid-column:auto}.pg summary>.pg-p{text-align:right;order:1}.pg summary>.pg-s{order:2}}
@container (max-width:30rem){.pg li{grid-template-columns:minmax(0,1fr) 2.75rem}.pg li>.pg-bar{grid-column:1/-1;order:1}.pg li>.pg-s,.pg li>.pg-dbg{order:2}}
@container (max-width:18rem){.pg summary{grid-template-columns:.75rem minmax(0,1fr)}.pg summary>.pg-p{grid-column:2}.pg details details{margin-left:.125rem}.pg ul,.pg .pg-ch{margin-left:.125rem}
 .pg li{grid-template-columns:minmax(0,1fr)}.pg li>.pg-p{text-align:left}}
@media(forced-colors:active){.pg .pg-bar{border:1px solid CanvasText}.pg .pg-bar i{forced-color-adjust:none;background:Highlight}}
</style>"""

# Runs once, on the first load. The ticker swaps the page body every few seconds and keeps each line's open state by data-key;
# scripts inside a swap do not run, so the debug class sits on <html> and focus is put back by the observer.
JS = """<script>(function(){var d=document,h=d.documentElement,m=/[?&]debug=([^&#]*)/.exec(location.search),v=m?decodeURIComponent(m[1]).split(','):[];
if(v.indexOf('progress')>=0||v.indexOf('1')>=0){h.classList.add('pg-debug');try{console.log('[progress]',JSON.parse(d.getElementById('pg-data').textContent))}catch(e){console.log('[progress] data not read',e)}}
if(matchMedia('(min-width:900px)').matches)d.querySelectorAll('.pg details[data-wide]').forEach(function(e){e.open=true});
var root=d.getElementById('live-root'),key=null;if(!root||!window.MutationObserver)return;
function name(x){x=x&&x.closest?x.closest('.pg summary,.pg-jump,#pg-h'):null;return !x?null:x.tagName==='SUMMARY'?x.parentNode.getAttribute('data-key'):x.id==='pg-h'?'#h':'#jump'}
d.addEventListener('focusin',function(e){key=name(e.target)});
d.addEventListener('pointerdown',function(e){if(!name(e.target))key=null});
new MutationObserver(function(){if(!key||(d.activeElement&&d.activeElement!==d.body))return;
d.querySelectorAll('.pg summary,.pg-jump,#pg-h').forEach(function(x){if(name(x)===key)x.focus({preventScroll:true})})}).observe(root,{childList:true});})();</script>"""

esc = lambda s: html.escape(str(s if s is not None else ""))


def fmt(p, digits=1):
    """Rounded down, so 100 % only ever means finished."""
    if p is None:
        return "—"
    if p >= 100 - 1e-9:
        return "100 %"
    f = 10 ** digits
    v = math.floor(p * f + 1e-9) / f
    return "< 0.1 %" if digits and 0 < p < 0.1 else f"{v:.{digits}f} %"


def bar(p):
    return f'<span class="pg-bar" aria-hidden="true"><i style="width:{max(0, min(100, p or 0)):.1f}%"></i></span>'


def based(n):
    parts = [f"{n['closed']} of {n['n']} closed"]
    if n["started"]:
        parts.append(f"{n['started']} started")
    if n["planned"]:
        parts.append(f"{n['planned']} planned")
    return f"based on: {', '.join(parts)}; {n['done_hours']:.0f} of {n['hours']:.0f} h of work"


def pace(n):
    return "last 7 days: —" if n["pace"] is None else f"last 7 days: +{n['pace']:.1f} %"


def step_li(x):
    note = []
    if x["waiting"]:
        note.append(f'<span class="pg-s pg-w">{"built, " if x["pct"] == 100 else ""}waiting on: {esc(", ".join(x["waiting"]))}</span>')
    t = x["title"] if len(x["title"]) <= 110 or x["lane"] == "owner" else x["title"][:109].rstrip() + "…"
    t = re.sub(r"^" + re.escape(x["id"]) + r"\s+", "", t)
    return (f'<li><span><code>{esc(x["id"])}</code> {esc(t)}</span>{bar(x["pct"])}<span class="pg-p">{fmt(x["pct"], 0)}</span>{"".join(note)}'
            f'<span class="pg-dbg">[progress] {esc(x["why"])} · {x["w"]:g} h ({esc(x["src"])}) · {esc(x["status"])}{" · closed " + x["closed"] if x["closed"] else ""}</span></li>')


def steps_ul(steps):
    own = steps and steps[0]["kind"] in ("owner_check", "owner_question", "prof") or any(x["kind"] == "owner_question" for x in steps)
    lone = [x for x in steps if not x["planned"] and not (own and x["pct"] == 100)]
    out = [step_li(x) for x in sorted(lone, key=lambda x: (x["pct"] == 100, x["pct"] == 0))]
    for name, G in (("answered, 100 % each", [x for x in steps if own and x["pct"] == 100]), ("planned from the roadmap, no step yet, 0 % each", [x for x in steps if x["planned"]])):
        if G:
            out.append(f'<li class="pg-many"><b>{len(G)}</b> {name}: <span class="pg-s">{esc(", ".join(x["id"] for x in G))}</span></li>')
    return f'<ul role="list">{"".join(out)}</ul>'


def counts_html(c, i):
    if not c or not c["read"]:
        return ""
    pct = lambda a: f"{math.floor(100 * a[0] / a[1])} %" if a[1] else "—"
    return (f'<span class="pg-s" id="{i}-c">Scripts {c["scripts"][0]}/{c["scripts"][1]} written · Cards {pct(c["cards"])} ({c["cards"][0]}/{c["cards"][1]}) · '
            f'Scenes {c["scenes"][0]}/{c["scenes"][1]} · Episodes published {c["published"][0]}/{c["published"][1]}</span>')


def node_html(n, before="", after="", top=False):
    # wide screens open the tree; finished groups and the far seasons stay folded so the page is not endless
    wide = " data-wide" if n["pct"] is not None and n["pct"] < 100 and not re.match(r"s([3-9]|\d\d)\b", n["key"]) and not (n["steps"] and all(x["planned"] for x in n["steps"])) else ""
    c = n.get("counts")
    inner = ""
    if c and c["read"]:
        inner += '<p class="pg-s pg-ch">Cards by chapter: ' + " · ".join(f'{esc(x["ch"])} {x["draft"]} draft, {x["reviewed"]} reviewed, {x["shipped"]} shipped of {x["all"]}' for x in c["chapters"]) + "</p>"
        inner += "".join(f'<p class="pg-s pg-ch">Cross-check: {esc(t)}.</p>' for t in c["notes"])
    inner += "".join(node_html(k) for k in n["kids"])
    if n["steps"] is not None:
        inner += steps_ul(n["steps"])
    # a screen reader hears name + % first; the method line is the description, not part of the name
    i, tag = "pg-" + esc(n["key"]).replace("/", "-"), "h3" if top else "span"
    return (f'<details data-key="pg-{esc(n["key"])}"{wide}><summary aria-labelledby="{i}-n {i}-p" aria-describedby="{i + "-c " if c and c["read"] else ""}{i}-b"><{tag} class="pg-n" id="{i}-n">{esc(n["name"])}</{tag}>'
            f'<span class="pg-p" id="{i}-p">{fmt(n["pct"])}</span>{bar(n["pct"])}{counts_html(c, i)}<span class="pg-s" id="{i}-b">{esc(before + based(n) + after)} · {pace(n)}</span></summary>{inner}</details>')


def panel(m, cls="card"):
    return re.sub(r"(\d) %", "\\1\u00a0%", _panel(m, cls))      # a number never loses its % at a line end


def _panel(m, cls):
    o = m["overall"]
    errs = "".join(f'<p class="pg-warn">{esc(x)}</p>' for x in m["errors"])
    head = f'{CSS}<section class="{cls} pg" aria-labelledby="pg-h"><h2 id="pg-h" tabindex="-1">How far along</h2>'
    if not o:
        return head + f'<p class="pg-big"><b>—</b> <span>Overall</span></p><p class="pg-s">Your inputs: —</p>{errs}</section>'
    i = m["inputs"]
    end = _date(m["end"])
    slim = {k: m[k] for k in ("today", "at", "end", "undated", "soft", "prof_open")}
    slim.update(overall=o["pct"], groups={g["key"]: g["pct"] for g in m["groups"]}, inputs=i["pct"])
    blob = json.dumps(slim, ensure_ascii=False).replace("<", "\\u003c")
    return (head + f'<p class="pg-big"><b>{fmt(o["pct"])}</b> <span>of everything planned, all seasons</span></p>{bar(o["pct"])}'
            f'<p class="pg-s">{esc(based(o))} (planned = on the roadmap, no step yet)</p>'
            f'<p>{pace(o).capitalize()} <span class="pg-s">from the dates steps closed; {m["undated"]} closed items have no date and are left out</span></p>'
            f'<p>Critical path ends ~{esc(f"{end.day} {end:%b %Y}") if end else "—"} <span class="pg-s">only for work that has steps, not the later seasons</span></p>{errs}'
            + "".join(node_html(g, top=True) for g in m["groups"])
            + node_html(i, f"{i['n'] - i['closed']} waiting on you; ", ", already counted in the lines above", True)
            + (f'<p class="pg-s">{m["soft"]} of your answers are recommended picks you have not confirmed. The Professor has {m["prof_open"]} open.</p>')
            + f'<p class="pg-s">Weights: build/progress-weights.json · worked out {esc(m["at"])}</p>'
            f'<script type="application/json" id="pg-data">{blob}</script>{JS}</section>')


def page(m):
    return ('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>How far along</title>'
            '<style>:root{color-scheme:light dark;--bg:#fff;--fg:#1b1f23}@media(prefers-color-scheme:dark){:root{--bg:#161b22;--fg:#e6edf3}}'
            'body{background:var(--bg);color:var(--fg);font:100%/1.4 system-ui,sans-serif;margin:0 auto;padding:12px 16px;max-width:1100px}</style><div id="live-root">' + panel(m, "page") + '</div></html>')


def ticker_parts(state=None, act=None, schedule=None):
    """For status_refresh.py: the panel, and one line for the top of the page that jumps to it. Never raises."""
    try:
        m = load(notes=state, chats=(act or {}).get("chats") if isinstance(act, dict) else None, end=(schedule or {}).get("end") if isinstance(schedule, dict) else None)
        body = panel(m)
    except Exception as e:   # noqa: BLE001 — the ticker must always draw
        m = empty(f"not drawn ({type(e).__name__})")
        body = panel(m)
    # the Cowork lane (TCL) comes in through the same two places, so the status page's own file needs no second hook
    lane, lane_line = cowork.ticker_parts(ROOT) if cowork else (f'<section class="card"><h2>Cowork lane</h2><p>&mdash; not drawn ({esc(_cowork_err)})</p></section>', "")
    home = cowork.find_home(ROOT) if cowork else None
    if gpu_night and home:
        gpu, gpu_line = gpu_night.ticker_parts(home)
    else:
        gpu, gpu_line = (f'<section class="card"><h2>GPU lane</h2><p>&mdash; not drawn ({esc(_gpu_err)})</p></section>', "") if home else ("", "")
    pct = lambda n: fmt(n["pct"]) if n else "—"
    return {"progress": gpu + lane + body, "progress_line": gpu_line + lane_line + f'<p class="pg"><a class="pg-jump" href="#pg-h">How far along: <b>{pct(m["overall"])}</b> · your inputs <b>{pct(m["inputs"])}</b></a></p>'}


# ---- the ticker hook -------------------------------------------------------------------------------------------------
HOOK_FN = '''_progress = {"path": None, "mod": None}


def render_progress(state, act, schedule):
    """How far along (PCT): code, weights and data all come from the ticker's copy of GitHub main. Added by tools/live/progress.py --hook."""
    try:
        import importlib.util
        path = os.path.join(activity.docs_root(), "tools", "live", "progress.py")
        if _progress["path"] != path:
            spec = importlib.util.spec_from_file_location("bio_progress", path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            _progress.update(path=path, mod=mod)
        return _progress["mod"].ticker_parts(state=state, act=act, schedule=schedule)
    except Exception as e:  # noqa: BLE001 - never take the page down
        return {"progress": f'<section class="card"><h2>How far along</h2><p>&mdash; not drawn ({esc(type(e).__name__)})</p></section>', "progress_line": ""}


'''
HOOK = [("def render_history(state):\n", HOOK_FN + "def render_history(state):\n"),
        ("        {act_now}\n", "        {progress_line}\n        {act_now}\n"),
        ("        {pipeline}\n", "        {pipeline}\n        {progress}\n"),
        ("        act_now=act_now,\n", "        act_now=act_now,\n        **render_progress(state, act, schedule),\n")]


def hook_text(t):
    """(new text or None, message). Refuses unless every place is found exactly once."""
    if "def render_progress(" in t:
        return None, "already there, nothing changed"
    crlf = "\r\n" in t
    t = t.replace("\r\n", "\n")
    for a, b in HOOK:
        if t.count(a) != 1:
            return None, f"stopped: `{a.strip()}` found {t.count(a)} times, expected once"
        t = t.replace(a, b)
    compile(t, "status_refresh.py", "exec")
    return t.replace("\n", "\r\n") if crlf else t, "panel added"


def hook(path, dry):
    p = Path(path)
    raw = p.read_bytes()
    new, msg = hook_text(raw.decode("utf-8"))
    if new is not None and not dry:
        bak = p.with_name(p.name + ".before-progress.bak")
        if not bak.exists():
            bak.write_bytes(raw)
        tmp = p.with_name(p.name + ".tmp")
        tmp.write_bytes(new.encode("utf-8"))
        os.replace(tmp, p)
        msg += f" (old file kept as {bak.name})"
    print(f"hook: {msg}{' (dry run)' if dry else ''}")
    return 1 if msg.startswith("stopped") else 0


# ---- tests -----------------------------------------------------------------------------------------------------------
def fx():
    """A fake plan with easy numbers: 1 chat = 1 h, 1 night = 2 h."""
    row = lambda i, status, typ="Build", **k: {"id": i, "title": f"{i} title", "type": typ, "status": status, "needs": [], "lock": True, "inputs": [], "check": None, "est": {"chats": 1}, **k}
    run = lambda typ, end=None, outcome="done", name="x": {"chat": f"Bio · {typ} · {name}", "start": "2026-12-20", "outcome": outcome, **({"end": end} if end else {})}
    w = json.loads((Path(__file__).resolve().parents[2] / WEIGHTS).read_text(encoding="utf-8"))
    doc = {"calendar": {"chat_min": 60}, "steps": [
        row("A1", "done", est={"chats": 2}, runs=[run("Build", "2026-12-24")]),
        row("A2", "in progress", est={"chats": 2}, runs=[run("Build", "2026-12-23", "partial"), ], needs=["A1"]),
        row("A3", "in progress", est={"chats": 1}, runs=[run("Build", name="A3 chat")]),
        row("A4", "in progress", est=None),
        row("A5", "planned", est={"chats": 4}, needs=["A2"], runs=[run("Research", "2026-12-24")], inputs=[{"id": "A5.q1", "kind": "decide", "ask": "?", "status": "open", "blocks": True}]),
        row("A6", "owner check", est={"chats": 1}, runs=[run("Fix", "2026-12-10")], check={"id": "T9", "state": "open"}),
        row("S1E02R", "planned", lock=False, uses=["gpu"], est={"chats": 2, "days": 3}),
        row("IB01", "parked", "Idea", lock=False, est=None, size="L"),
    ]}
    rm = read_roadmap("### S1 — “One?” · E05 · 2 concepts\n| **S1E01** | Pilot | ★E05.01.01 | — |\n| S1E02 | Two | E05.01.02 | — |\n"
                      "### S2 — “Two?” · E02, E03 · 9 concepts\n| S2E01 | Three | ★E02.01.01 | — |\n")
    content = {"cards": {"E05.01.01": "reviewed"}, "concepts": {"E05.01.01": "E05", "E05.01.02": "E05", **{f"E02.01.{i:02d}": "E02" for i in range(1, 10)}},
               "scripts": {"S1E01"}, "parked_scripts": {"S1E02"}, "published": {"S1E01"}, "read": True}
    return doc, w, rm, content


def selftest():
    ok = True

    def chk(label, cond):
        nonlocal ok
        print(("ok  " if cond else "BAD ") + label); ok &= bool(cond)
    doc, w, rm, content = fx()
    T = dt.date(2026, 12, 25)
    near = lambda a, b: abs(a - b) < 1e-6
    chk("the real progress-weights.json passes --check", not check_weights(w))
    bad = json.loads(json.dumps(w)); del bad["kinds"]["render"]; bad["open_cap"]["value"] = 100; bad["kind_rules"][0]["ids"] = "("; bad["kinds"]["fix"].pop("why")
    E = " ".join(check_weights(bad))
    chk("--check finds a missing kind, a cap of 100, a broken pattern, a missing why", all(x in E for x in ("`render` missing", "open_cap", "bad rule", "kinds.fix")))
    w = json.loads(json.dumps(w))
    for k, h in {"owner_check": 1, "owner_question": 1, "script": 1, "scene": 2, "play": 2, "cards": 1, "gate": 1, "app": 1}.items():     # round numbers: the test does not move when the real weights do
        w["kinds"][k] = {"name": k, "hours": h, "why": "test"}
    w["kinds"]["render"] = {"name": "render", "hours": 2, "nights": 3, "why": "test"}
    w["night_hours"]["value"] = 2; w["cards_per_batch"]["value"] = 4; w["size_hours"]["L"] = 4; w["in_progress"]["value"] = 50; w["open_cap"]["value"] = 90
    w["planned_episode"]["value"] = ["script", "scene", "render", "play"]; w["planned_season"]["value"] = ["gate"]
    m = build(doc, w, rm, content, today=T, end="2027-03-11")
    by = {x["id"]: x for x in m["items"]}
    P = lambda i: by[i]["pct"]
    chk("done = 100, parked = 0", P("A1") == 100 and P("IB01") == 0)
    chk("part 1 of 2 finished = 50 %", near(P("A2"), 50))
    chk("started, one open chat, no sub-steps = 50 %", near(P("A3"), 50))
    chk("started, nothing to go on = 50 %", near(P("A4"), 50))
    chk("not started = 0, a research chat on a build row is not a part", P("A5") == 0)
    chk("built, waiting for the owner's check = 100, the check itself = 0", P("A6") == 100 and P("T9") == 0)
    chk("blocked row says what it waits on (step + answer)", by["A5"]["waiting"] == ["A2", "A5.q1 (your answer)"] and by["A6"]["waiting"] == ["T9 (owner check)"])
    chk("weights: own estimate, nights, idea size", by["A1"]["w"] == 2 and by["S1E02R"]["w"] == 8 and by["IB01"]["w"] == 4)
    chk("roadmap work with no step is planned; a row that exists is not planned twice", by["S1E02P"]["planned"] and by["S2E01R"]["planned"] and not by["S1E02R"]["planned"] and [x["id"] for x in m["items"]].count("S1E02R") == 1)
    chk("9 missing cards at 4 a batch = 3 planned batches", sum(x["id"].startswith("S2 cards") for x in m["items"]) == 3)
    chk("lanes: lock, gpu, owner, no-lock", [by[i]["lane"] for i in ("A1", "S1E02R", "T9", "IB01")] == ["lock", "gpu", "owner", "cowork"])
    # by hand — infra: A1 2/2 · A2 1/2 · A3 .5/1 · A4 .5/1 (default) · A5 0/4 · A6 1/1 · T9 0/1 · A5.q1 0/1 · IB01 0/4 = 5 of 17
    # season 1: render 8, script 1, scene 2, play 2, gate 1, one missing card = 1 batch → 0 of 15 · season 2: 1+2+8+2, 3 batches, gate 1 → 0 of 17
    g = {x["key"]: x for x in m["groups"]}
    chk("infra = 5 of 17 h", near(g["infra"]["hours"], 17) and near(g["infra"]["pct"], 500 / 17))
    chk("season 1 = 0 of 15 h, season 2 = 0 of 17 h", near(g["s1"]["hours"], 15) and near(g["s2"]["hours"], 17) and g["s1"]["pct"] == 0)
    chk("overall = 5 of 49 h", near(m["overall"]["pct"], 500 / 49))
    chk("groups add up to the overall at every level", near(sum(x["hours"] for x in m["groups"]), m["overall"]["hours"]) and all(
        near(sum(k["done_hours"] for k in x["kids"]), x["done_hours"]) for x in m["groups"]) and all(near(sum(t["hours"] for t in l["kids"]), l["hours"]) for x in m["groups"] for l in x["kids"]))
    chk("last 7 days: only A1 (2 h) closed inside the window", near(m["overall"]["pace"], 200 / 49))
    chk("your inputs: 0 of 2 answered", m["inputs"]["n"] == 2 and m["inputs"]["pct"] == 0)
    doc["steps"][5]["check"]["state"] = "pass"; doc["steps"][4]["inputs"][0]["status"] = "answered"
    chk("answered = done: your inputs 100 %", build(doc, w, rm, content, today=T)["inputs"]["pct"] == 100)
    c = g["s1"]["counts"]
    chk("season counts: scripts 2/2 written, cards 1/2, published 1/2, and the script outside the repo is named", c["scripts"] == [2, 2] and c["cards"] == [1, 2] and c["published"] == [1, 2] and "outside the repo" in c["notes"][0])
    # the rules that only show on particular rows (each line fails when its rule is taken out)
    d2, _, _, c2 = fx()
    rm2 = {**rm, **read_roadmap("### S3 — “Three?” · E01 · 1 concepts\n| S3E01 | Four | ★E01.01.01 | — |\n")}
    base = d2["steps"][0]
    r2 = lambda i, status="done", **k: {**base, "id": i, "title": i, "status": status, "est": {"chats": 1}, "runs": [], **k}
    part = {"chat": "Bio · Build · x", "start": "2026-12-20", "end": "2026-12-21", "outcome": "partial"}
    d2["calendar"]["chat_min"] = 120
    d2["steps"] = [r2("B2", "owner check", check={"id": "T1", "state": "open"}), r2("B1", check={"id": "T1", "state": "pass", "since": "2026-12-24"}),
                   r2("X1.02", type="Research", lock=False), r2("X1.01", type="Research", lock=False), r2("C1", type="Content"),
                   r2("C4A", "planned", type="Content", title="C4A cards — Ch 2", est={"chats": 2}), r2("C9Z", "planned", type="Content", title="no chapter"),
                   r2("B3", "in progress", est={"chats": 2}, runs=[part, part]), r2("B4", "in progress", est={"chats": 2}, runs=[part, part, {"chat": "Bio · Build · x", "start": "2026-12-25", "outcome": "partial"}]),
                   r2("B5", "planned", est={"chats": 1, "days": 4}), r2("B6", runs=[{**part, "outcome": "done", "end": "2026-12-18"}]), r2("B7", runs=[{**part, "outcome": "done", "end": "2026-12-19"}]),
                   r2("B8", inputs=[{"id": "B8.q1", "kind": "ask", "for": "prof", "status": "open"}, {"id": "B8.q2", "kind": "ask", "status": "answered", "answer": "Yes. Recommended, not yet confirmed by you"}])]
    d2["steps"] += [r2("C4B", type="Content", title="C4B cards — Ch 2"), r2("S2GATE", "planned", type="Review", lock=False), r2("B9", "planned", needs=["B1", "B2"])]
    c2["concepts"].update({f"E02.02.{i:02d}": "E02" for i in range(1, 9)})
    c2["cards"]["E02.01.01"] = "reviewed"
    m2 = build(d2, w, rm2, c2, today=T)
    b2 = {x["id"]: x for x in m2["items"]}
    chk("a T-number on two rows counts once, and is open while either row is", [x["id"] for x in m2["items"]].count("T1") == 1 and b2["T1"]["pct"] == 0)
    chk("seasons: X1.02 → 2, X1.01 → 3, C1 by rule → 1, C4A by its chapter → 2, B1 → infra", [b2[i]["season"] for i in ("X1.02", "X1.01", "C1", "C4A", "B1")] == [2, 3, 1, 2, 0])
    chk("season 3 sits under Later seasons", [k["key"] for k in next(x for x in m2["groups"] if x["key"] == "later")["kids"]] == ["s3"])
    chk("a cards row with no season is named", any("C9Z" in e for e in m2["errors"]))
    chk("16 cards missing = 4 batches; a 2-chat row will write 2, a closed row none → 2 planned", sum(x["id"].startswith("S2 cards") for x in m2["items"]) == 2)
    chk("a season gate with its own row is not planned again", [x["id"] for x in m2["items"]].count("S2GATE") == 1 and not b2["S2GATE"]["planned"])
    chk("a need that only waits for the owner's check does not block", b2["B9"]["waiting"] == [])
    chk("two partial runs of two = 75 %, and a third run never lowers it", near(b2["B3"]["pct"], 75) and near(b2["B4"]["pct"], 75))
    chk("2-hour chats; waiting days are not nights", b2["B1"]["w"] == 2 and near(b2["B5"]["w"], 2 + 4 * w["wait_day_hours"]["value"]))
    pace_h = m2["overall"]["pace"] * m2["overall"]["hours"] / 100
    chk("closed 7 days ago is outside the window, 6 days ago is inside", near(pace_h, 2))
    chk("the Professor's inputs are not yours; a recommended pick counts as answered but is named", [x["id"] for x in m2["inputs"]["steps"]] == ["B8.q2", "T1"] and m2["prof_open"] == 1 and m2["soft"] == 1)
    # the ticker's copy of main: a folder named after the commit, no content/, inside a git repo that has moved on
    g0 = Path(tempfile.mkdtemp(prefix="progress-git-"))
    git = lambda *x: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=none", *x], cwd=g0, capture_output=True, text=True, check=True, env=clean_env()).stdout.strip()
    saved = {k: os.environ.get(k) for k in ("GIT_DIR", "GIT_INDEX_FILE")}
    trap = Path(tempfile.mkdtemp(prefix="progress-trap-"))
    os.environ.update(GIT_DIR=str(trap / ".git"), GIT_INDEX_FILE=str(trap / "index"))      # what a git hook would set
    git("init", "-q")
    for rel, txt in (("content/E/cards/index.json", '{"cards": [{"id": "E05.01.01", "status": "reviewed"}]}'), ("content/E/map.json", '{"concepts": [{"id": "E05.01.01", "ch": "E05"}]}'), ("content/E/episodes/S1E01/play/index.json", "{}")):
        (g0 / rel).parent.mkdir(parents=True, exist_ok=True); (g0 / rel).write_text(txt, encoding="utf-8")
    git("add", "-A"); git("commit", "-q", "-m", "one"); sha = git("rev-parse", "HEAD")
    git("rm", "-r", "-q", "content"); git("commit", "-q", "--allow-empty", "-m", "two")
    mir = g0 / "out/live/_main" / sha; mir.mkdir(parents=True)
    got = read_content(mir)
    for k, v in saved.items():
        os.environ.pop(k) if v is None else os.environ.update({k: v})
    chk("run from a git hook, it never touches the repo being committed", (g0 / ".git").is_dir() and not any(trap.iterdir()))
    chk("the ticker's copy reads content from its own commit", got["read"] and got["cards"] == {"E05.01.01": "reviewed"} and got["published"] == {"S1E01"})
    # live sub-steps
    s = doc["steps"][2]
    notes = {"current": {"id": "A3", "substeps": [{"status": "done"}] * 4 + [{"status": "active"}] + [{"status": "pending"}] * 3}}
    chk("live notes 4 of 8 sub-steps = 50 %; 2 of 8 = 25 %", near(step_pct(s, w, notes)[0], 50) and near(step_pct(s, w, {"current": {"id": "A3", "substeps": [{"status": "done"}] * 2 + [{"status": "pending"}] * 6}})[0], 25))
    chat = [{"title": "Bio · Build · A3 chat", "turn": {"start": 1}, "last": 1, "plan": [["a", "completed"]] * 3 + [["b", "in_progress"]]}]
    chk("its chat's task list 3 of 4 = 75 %; another chat's list is ignored", near(step_pct(s, w, None, chat)[0], 75) and near(step_pct(s, w, None, [dict(chat[0], title="Bio · Build · other")])[0], 50))
    two = dict(doc["steps"][1], runs=doc["steps"][1]["runs"] + [{"chat": "Bio · Build · A2 p2", "start": "2026-12-25", "outcome": "partial"}])
    chk("part 2 of 2 at 4 of 8 sub-steps = 75 %", near(step_pct(two, w, {"current": {"id": "A2", "substeps": notes["current"]["substeps"]}})[0], 75))
    chk("all parts run but not closed: capped", step_pct(dict(two, runs=[{"chat": "a", "end": "2026-12-24", "outcome": "done"}] * 2), w)[0] == 90)
    chk("a stopped run is not a finished part", step_pct(dict(s, status="planned", runs=[{"chat": "a", "end": "2026-12-24", "outcome": "stopped"}]), w)[0] == 0)
    # finished Cowork drafts (TCL)
    chk("a finished draft counts as started; never lowers a step, never closes it", step_pct(d2["steps"][5], w, draft="c4a")[0] == 50 and near(step_pct(d2["steps"][7], w, draft="x")[0], 75) and step_pct(dict(d2["steps"][5], status="done"), w, draft="x") == (100.0, "done"))
    with tempfile.TemporaryDirectory(prefix="progress-home-") as home:
        for f, txt in (("c4a/README.md", "# C4A — cards (draft)\n## Next\n> commit\n"), ("zz/README.md", "# ZZ — 5 cards\n## Paste into the lock-lane chat\n> commit\n"), ("half/README.md", "# HF — 1 of 2\n## Next\n> chat 2\n"),
                       *((f"zz/cards/E02.02.{i:02d}.json", "{}") for i in range(1, 6)), ("zz/cards/E02.01.01.json", "{}"), ("half/cards/E02.02.08.json", "{}")):
            f = Path(home) / "handoff" / f
            f.parent.mkdir(parents=True, exist_ok=True); f.write_text(txt, encoding="utf-8")
        m3 = build(d2, w, rm2, dict(c2, home=home), today=T)
        b3 = {x["id"]: x for x in m3["items"]}
        chk("its step = 50 %, not closed, no date", b3["C4A"]["pct"] == 50 and b3["C4A"]["closed"] is None and "waiting for commit" in b3["C4A"]["why"])
        chk("5 drafted cards with no step row start 2 planned batches of 4 (a card already in the app does not count, a half draft neither)", [b3[f"S2 cards {i}"]["pct"] for i in (1, 2)] == [50, 50] and "5 cards drafted" in b3["S2 cards 1"]["why"])
        n2, n3 = m2["overall"], m3["overall"]
        chk("credit moves the %, not the size, the closed count or the 7-day pace", n3["pct"] > n2["pct"] and (n3["hours"], n3["n"], n3["closed"], n3["pace"]) == (n2["hours"], n2["n"], n2["closed"], n2["pace"]) and n3["started"] == n2["started"] + 3)
        chk("drafted batches are listed, not called planned at 0 %", "S2 cards 1</code>" in panel(m3))
    # the way the status page runs it: this code in Studio home/repo/x/out/live/_main/<commit>/, loaded by its path
    with tempfile.TemporaryDirectory(prefix="progress-mirror-") as home:
        import shutil
        mir = Path(home) / "repo/x/out/live/_main" / ("0" * 40)
        for rel, txt in ((STEPS, json.dumps({"steps": [{"id": "CB3", "title": "CB3", "type": "Content", "status": "planned", "est": {"chats": 1}}]})), (WEIGHTS, (ROOT / WEIGHTS).read_text(encoding="utf-8")), (ROADMAP, "")):
            (mir / rel).parent.mkdir(parents=True, exist_ok=True); (mir / rel).write_text(txt, encoding="utf-8")
        (mir / "tools/live").mkdir(parents=True)
        for n in ("progress.py", "cowork.py"):
            shutil.copy(Path(__file__).resolve().parent / n, mir / "tools/live" / n)
        for d, txt in (("cb3", "# CB3 — cards\n## Next\n> commit\n"), ("cb5", "# CB5 — cards: 8 of 15\n")):
            (Path(home) / "handoff" / d).mkdir(parents=True); (Path(home) / "handoff" / d / "README.md").write_text(txt, encoding="utf-8")
        import importlib.util
        spec = importlib.util.spec_from_file_location("bio_progress_mirror", mir / "tools/live/progress.py")
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        out = mod.ticker_parts()
        chk("as the status page runs it: CB5 and CB3 rows, both jump lines, CB3 credited", "<code>CB5</code>" in out["progress"] and "1 done — waiting for commit" in out["progress_line"] and "#cw-h" in out["progress_line"] and "#pg-h" in out["progress_line"]
            and next(x for x in mod.load()["items"] if x["id"] == "CB3")["pct"] == 50)
    # drawing
    doc["steps"][0]["title"] = "<script>alert(1)</script> & more"
    h = panel(build(doc, w, rm, content, today=T, end="2027-03-11"))
    chk("panel: overall %, critical path, pace, waiting line, planned mark", all(x in h for x in ("of everything planned", "11 Mar 2027", "Last 7 days: +", "waiting on: A2", "no step yet, 0\u00a0% each")))
    chk("panel escapes titles", "<script>alert" not in h and "&lt;script&gt;" in h)
    chk("rounded down: 99.96 is not 100", fmt(99.96) == "99.9 %" and fmt(100) == "100 %" and fmt(99.9, 0) == "99 %" and fmt(0.02) == "< 0.1 %" and fmt(None) == "—")
    # broken files
    d = Path(tempfile.mkdtemp(prefix="progress-"))
    (d / "studio-docs/build").mkdir(parents=True)
    f = d / STEPS
    for label, txt in (("missing", None), ("cut off", '{"steps": ['), ("empty", ""), ("a list", "[]"), ("no steps", "{}"), ("steps is text", '{"steps": "x"}')):
        if txt is not None:
            f.write_text(txt, encoding="utf-8")
        mm = load(d)
        chk(f"steps.json {label}: shows —, never crashes", mm["overall"] is None and "<b>—</b>" in panel(mm) and page(mm) and mm["errors"])
    (d / WEIGHTS).write_text((ROOT / WEIGHTS).read_text(encoding="utf-8"), encoding="utf-8")
    f.write_text(json.dumps({"calendar": 3, "steps": [{"id": "Z1"}, {"id": 5}, "x", {"id": "Z2", "status": "in progress", "est": "?", "runs": "?", "inputs": [None, {"id": None}], "check": {"id": [1]}, "needs": None, "uses": 5}]}), encoding="utf-8")
    mm = load(d)
    chk("rows with wrong shapes: still drawn", mm["overall"] and near(next(x for x in mm["items"] if x["id"] == "Z2")["pct"], 50) and any("roadmap" in x for x in mm["errors"]))
    (d / ROADMAP).parent.mkdir(parents=True); (d / ROADMAP).write_bytes(b"\xff\xfe\xff")
    chk("roadmap.md not text: still drawn, with a warning", load(d)["overall"] and any("roadmap" in x for x in load(d)["errors"]))
    (d / WEIGHTS).write_text("{}", encoding="utf-8")
    chk("broken weights file: — and the reason", load(d)["overall"] is None and "weights" in load(d)["errors"][0])
    odd = ticker_parts(state=5, act=[], schedule="x")
    chk("ticker_parts never raises on odd input", "How far along" in odd["progress"] and "Cowork lane" in odd["progress"] and "#pg-h" in odd["progress_line"])
    # the hook
    src = "import os\ndef esc(s): return s\n\ndef render_history(state):\n    pass\nPAGE = '''\n        {act_now}\n        {pipeline}\n'''\ndef render():\n    return PAGE.format(\n        act_now=act_now,\n    )\n"
    new, _ = hook_text(src)
    chk("hook: adds the panel once, refuses a second time and an unknown file", new and new.count("{progress}") == 1 and hook_text(new)[0] is None and hook_text("x = 1\n")[1].startswith("stopped"))
    chk("hook: keeps Windows line ends", "\r\n" in hook_text(src.replace("\n", "\r\n"))[0] and "\r\r" not in hook_text(src.replace("\n", "\r\n"))[0])
    print(("PASS" if ok else "FAIL") + ": progress selftest")
    return 0 if ok else 1


PROBE = """() => {const de=document.documentElement,bad=[],R=e=>e.getBoundingClientRect();
 if(de.scrollWidth>de.clientWidth+1)bad.push('page wider than the screen: '+de.scrollWidth+' > '+de.clientWidth);
 for(const e of document.querySelectorAll('.pg *')){const r=R(e);if(!r.width||!r.height||e.closest('script,style'))continue;const s=getComputedStyle(e);
  if(r.right>de.clientWidth+1||r.left<-1)bad.push('off the side: '+e.textContent.trim().slice(0,40));
  if([...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim())&&parseFloat(s.fontSize)<12.9)bad.push('text < 13 px: '+e.textContent.trim().slice(0,30));
  if(e.tagName==='SUMMARY'&&r.height<43.9)bad.push('tap < 44 px: '+e.textContent.slice(0,30));}
 for(const e of document.querySelectorAll('.pg-n,.pg li:not(.pg-many)>span:first-child')){const r=R(e),em=parseFloat(getComputedStyle(e).fontSize);if(r.width&&r.width<5*em)bad.push('name squeezed to '+(r.width/em).toFixed(1)+' em: '+e.textContent.slice(0,30))}
 for(const p of document.querySelectorAll('.pg summary,.pg li:not(.pg-many)')){const k=[...p.children].map(R).filter(r=>r.width&&r.height);
  for(let i=0;i<k.length;i++)for(let j=i+1;j<k.length;j++){const a=k[i],b=k[j];if(a.left<b.right-1&&b.left<a.right-1&&a.top<b.bottom-1&&b.top<a.bottom-1)bad.push('parts overlap: '+p.textContent.slice(0,40));}}
 const L=c=>{const m=c.match(/[\\d.]+/g).map(Number);return{rgb:m.slice(0,3),a:m.length>3?m[3]:1}},lum=v=>{const f=v.map(x=>{x/=255;return x<=.03928?x/12.92:((x+.055)/1.055)**2.4});return .2126*f[0]+.7152*f[1]+.0722*f[2]};
 const bg=e=>{for(;e;e=e.parentElement){const c=L(getComputedStyle(e).backgroundColor);if(c.a>.99)return c.rgb}return [255,255,255]},ratio=(a,b)=>{a=lum(a);b=lum(b);return(Math.max(a,b)+.05)/(Math.min(a,b)+.05)};
 for(const q of ['.pg-n','.pg-p','.pg-s','.pg-w','.pg-warn','.pg code','.pg h2','.pg-dbg']){const e=[...document.querySelectorAll(q)].find(x=>R(x).width);if(!e)continue;const c=ratio(L(getComputedStyle(e).color).rgb,bg(e));if(c<4.5)bad.push('contrast '+c.toFixed(2)+': '+q)}
 const i=document.querySelector('.pg-bar i');if(i){const c=ratio(L(getComputedStyle(i).backgroundColor).rgb,L(getComputedStyle(i.parentElement).backgroundColor).rgb);if(c<3)bad.push('bar contrast '+c.toFixed(2))}
 return [...new Set(bad)].slice(0,12)}"""


def page_check(shots=None, file=None, scheme_only=None):
    """The panel at every layout-check size: folded as it opens, then with every line open. CPU only (--disable-gpu)."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("page-check: playwright not installed (pip install playwright)"); return 2
    import importlib.util
    spec = importlib.util.spec_from_file_location("lc_sizes", ROOT / "tools/layout-check/check.py")
    lc = importlib.util.module_from_spec(spec); spec.loader.exec_module(lc)
    sizes = [(c, a, b) for c, L in lc.MATRIX.items() for (a, b) in L] + [(c, b, a) for c, L in lc.MATRIX.items() if c != "desktop" for (a, b) in L] + [("reflow", 320, 640)]
    if file:
        f = Path(file).resolve()
    else:
        doc, w, rm, content = fx()
        doc["steps"][0]["title"] = "Supercalifragilisticexpialidociousandthensomemorewordsthatneverbreak " * 2
        doc["steps"] += [dict(doc["steps"][4], id=f"LONGSTEPID{i}", title="a long step title " * 6, inputs=[]) for i in range(3)]
        m = build(doc, w, rm, content, today=dt.date(2026, 12, 25), end="2027-03-11"); m["errors"] = ["content counts not read"]
        f = Path(tempfile.mkdtemp(prefix="progress-page-")) / "progress.html"
        f.write_text(page(m), encoding="utf-8")
    issues, n = [], 0
    if shots:
        Path(shots).mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--disable-gpu"], **({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {}))
        for scheme in ("light", "dark") if not scheme_only else (scheme_only,):
            pg = b.new_page(color_scheme=scheme)      # one tab per scheme, loaded again for each size: much faster than a new tab each time
            for zoom in (100, 125, 200):
                for cls, W, H in sizes if zoom != 200 else [s for s in sizes if s[1] in (320, 360, 640, 768, 1024, 1280)]:
                    dbg = zoom == 125
                    pg.set_viewport_size({"width": W, "height": H})
                    pg.emulate_media(forced_colors="none")
                    pg.goto(f.as_uri() + ("?debug=progress" if dbg else ""))
                    pg.add_style_tag(content=f"html{{font-size:{zoom}%}}")
                    tag = f"{cls} {W}x{H} {zoom}% {scheme}"
                    opened = pg.evaluate("[...document.querySelectorAll('.pg details')].filter(e=>e.open).length")
                    if (opened > 0) != (W >= 900):
                        issues.append(f"{tag}: {opened} lines open at the start")
                    for state in ("folded", "open"):
                        if state == "open":
                            pg.evaluate("document.querySelectorAll('.pg details').forEach(e=>e.open=true)")
                            if dbg != pg.evaluate("[...document.querySelectorAll('.pg-dbg')].some(e=>e.getBoundingClientRect().height>0)"):
                                issues.append(f"{tag}: debug lines wrong")
                        issues += [f"{tag} {state}: {x}" for x in pg.evaluate(PROBE)]
                        n += 1
                        if shots and (W, H) in ((390, 844), (844, 390), (820, 1180), (1180, 820), (1440, 900)) or shots and zoom == 200 and W == 360:
                            pg.screenshot(path=str(Path(shots) / f"progress-{cls}-{W}x{H}-{zoom}-{scheme}-{state}.png"), full_page=state == "folded")
            pg.emulate_media(forced_colors="active")
            if not pg.evaluate("(()=>{const i=document.querySelector('.pg-bar i');return getComputedStyle(i).backgroundColor!==getComputedStyle(document.body).backgroundColor&&parseFloat(getComputedStyle(i.parentElement).borderTopWidth)>0})()"):
                issues.append(f"{scheme}: bars vanish in forced colours")
            pg.emulate_media(forced_colors="none")
            # the ticker's 5 s swap: focus must come back to the line, the jump link and its target
            if pg.query_selector("#live-root"):
                for q in [x for x in (".pg summary", ".pg-jump", "#pg-h") if pg.query_selector(x)]:
                    back = pg.evaluate("""async q=>{const r=document.getElementById('live-root');document.querySelector(q).focus();r.innerHTML=r.innerHTML;await new Promise(f=>setTimeout(f,50));
                      const a=document.activeElement;return !!a&&a===document.querySelector(q)}""", q)
                    if not back:
                        issues.append(f"{scheme}: focus lost in the swap: {q}")
            pg.close()
        b.close()
    for x in issues[:40]:
        print("  " + x)
    print(f"{'PASS' if not issues else 'FAIL'}: progress page {n} views, {len(issues)} issues")
    return 1 if issues else 0


def main(argv):
    import argparse
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("--dry-run", "--debug", "--preview", "--json", "--check", "--selftest", "--page-check"):
        a.add_argument(k, action="store_true")
    for k in ("--only", "--today", "--shots", "--page", "--hook", "--scheme"):
        a.add_argument(k)
    a = a.parse_args(argv)
    if a.selftest:
        return selftest()
    if a.page_check:
        return page_check(a.shots, a.page, a.scheme)
    if a.hook:
        return hook(a.hook, a.dry_run)
    if a.check:
        try:
            E = check_weights(json.loads((ROOT / WEIGHTS).read_text(encoding="utf-8")))
        except (OSError, ValueError) as e:
            E = [f"not read: {e}"]
        for x in E:
            print("ERROR " + x)
        print(f"{'PASS' if not E else 'FAIL'}: progress-weights.json · {len(E)} errors")
        return 1 if E else 0
    try:
        end = json.loads(_run(sys.executable, "tools/tracker/check.py", "--next", "--json", timeout=60) or "{}").get("end")
    except (ValueError, OSError, subprocess.SubprocessError):
        end = None
    m = load(today=dt.date.fromisoformat(a.today) if a.today else None, end=end, only=a.only)
    if a.json:
        print(json.dumps(m, ensure_ascii=False, indent=1)); return 0
    for x in m["errors"]:
        print("WARN " + x)
    if not m["overall"]:
        print("Overall —"); return 1

    def show(n, d):
        print(f"{'  ' * d}{fmt(n['pct']):>8}  {n['name']}  ({based(n)}; {pace(n)})")
        for k in n["kids"] if d < 2 or a.debug else []:
            show(k, d + 1)
    if not a.only:
        for n in [m["overall"], *m["groups"], m["inputs"]]:
            show(n, 0)
    if a.only or a.debug:
        for x in m["items"]:
            print(f"[progress] {x['id']} {fmt(x['pct'], 0)} · {x['why']} · {x['w']:g} h ({x['src']}) · season {x['season'] or 'infra'} · {x['lane']} · {x['kind']}" + (f" · waiting on {', '.join(x['waiting'])}" if x["waiting"] else ""))
    if not a.dry_run and not a.only:
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "progress.html").write_text(page(m), encoding="utf-8")
        print(f"progress: {OUT / 'progress.html'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
