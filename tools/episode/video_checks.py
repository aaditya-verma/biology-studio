#!/usr/bin/env python3
"""In-video Check data (L3, D-127 d; docs/episode-spec.md §3 `checks{}`): one entry per kind="check" line, so the player can show tappable
answer chips (and, for a spatial Check, a tap region on the held frame) at the end of the Check line. The words come from the card — its Check
question's `why` (mcq) or the fact the reveal cites (spatial) — and from the script's spoken chips, so nothing new needs review.

Written to `content/E/episodes/<ep>/video-checks.json`, BESIDE script.json, never inside it: script.json is a hashed render input
(manifest `inputs{}`), and a change to it fails every render check of a built version (D-127 k).

Entry: `checks{<line id>}` = cut, kind (`mcq` · `spatial`), prompt (the spoken Check line), options[], answer (index), why, cite (book section),
card, reveal (the `<id>a` line), region (spatial: the GLOSSARY term of the overlay label to tap; play_pack.py turns it into a box), panel (the
on-screen question, written for reading — the spoken line leans on the voice; optional, else the prompt). `why` may be set in VCHECKS to
reword the card for the cut (General) — reviewed at G-Learn. `ideas{<idea id>}` = check_by / next_q fixes from `VIDEAS` (play_pack applies them).
Rules: every check line has an entry and every entry is a check line; ≥ 2 options, answer in range, options unique; the card exists, is shown to
learners and holds the question / fact; a spatial Check names a region and its answer option names that term; the reveal line follows the Check.

Usage: python tools/episode/video_checks.py [--repo <clone>] [--episode S1E01] [--only L31,G15] [--dry-run] [--debug] [--preview]
       python tools/episode/video_checks.py --selftest
build.py calls build() and writes the file too (the same rules), so a rebuild keeps them in step. EDIT: the data in s1e01_data.py `VCHECKS`."""
import importlib.util, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rtools as R

SHOWN = ("reviewed", "shipped")   # EDIT: card statuses a learner sees (CONFIG.learn.show)


IDEA_KEYS = ("check_by", "next_q")


def ideas_fix(script, cards, videas):
    """VIDEAS → ({idea id: {check_by?, next_q?}}, errors[]): the idea exists, only known keys, check_by is a card or a Check line."""
    errs, out = [], {}
    ids = {d["id"] for l in (script.get("ideas") or {}).values() for d in l}
    lines = {L["id"] for tl in (script.get("scripts") or {}).values() for L in tl if L.get("kind") == "check"}
    for k, v in (videas or {}).items():
        if ids and k not in ids:
            errs.append(f"{k}: in VIDEAS but no such idea"); continue
        bad = [x for x in v if x not in IDEA_KEYS]
        if bad:
            errs.append(f"{k}: VIDEAS keys {bad} (only {IDEA_KEYS})"); continue
        cb = v.get("check_by")
        if cb is not None and cb not in cards and cb not in lines:
            errs.append(f"{k}: check_by {cb} is neither a card nor a Check line")
        out[k] = dict(v)
    return out, errs


def build(script, cards, vchecks):
    """script = script.json dict · cards = {id: card} · vchecks = the data module's VCHECKS → ({checks}, errors[])."""
    errs, out = [], {}
    lines = {}
    for cut, tl in (script.get("scripts") or {}).items():
        for i, L in enumerate(tl):
            lines[L["id"]] = (cut, i, L, tl)
    check_ids = [k for k, (c, i, L, tl) in lines.items() if L.get("kind") == "check"]
    for k in check_ids:
        if k not in vchecks:
            errs.append(f"{k}: a Check line with no in-video Check data (VCHECKS)")
    for k, v in vchecks.items():
        if k not in lines:
            errs.append(f"{k}: in VCHECKS but no such line"); continue
        cut, i, L, tl = lines[k]
        if L.get("kind") != "check":
            errs.append(f"{k}: in VCHECKS but kind is {L.get('kind')!r}, not 'check'"); continue
        opts, ans, kind = v.get("options") or [], v.get("answer"), v.get("kind")
        if kind not in ("mcq", "spatial"):
            errs.append(f"{k}: kind {kind!r} (mcq or spatial)")
        if len(opts) < 2:
            errs.append(f"{k}: needs ≥ 2 options")
        if len({o.lower() for o in opts}) != len(opts):
            errs.append(f"{k}: options repeat")
        if not isinstance(ans, int) or not 0 <= ans < len(opts):
            errs.append(f"{k}: answer {ans!r} out of range"); continue
        card = cards.get(v.get("card"))
        if not card:
            errs.append(f"{k}: card {v.get('card')} missing"); continue
        if card.get("status") not in SHOWN:
            errs.append(f"{k}: card {card['id']} is {card.get('status')} (learners see {', '.join(SHOWN)})")
        nxt = tl[i + 1] if i + 1 < len(tl) else None
        if not nxt or nxt["id"] != k + "a" or nxt.get("kind") != "reveal":
            errs.append(f"{k}: the reveal {k}a does not follow the Check")
        why, cite = "", ""
        if kind == "mcq":
            q = next((q for q in card.get("checks") or [] if q.get("id") == v.get("q")), None)
            if not q:
                errs.append(f"{k}: card {card['id']} has no Check question {v.get('q')}"); continue
            why = v.get("why") or q.get("why", "")
            ref = next((m for m in card.get("misconceptions") or [] if m.get("id") == q.get("refutes")), None)
            cite = (ref or {}).get("cite") or ""
        else:
            f = next((f for f in card.get("facts") or [] if f.get("id") == v.get("fact")), None)
            if not f:
                errs.append(f"{k}: card {card['id']} has no fact {v.get('fact')}"); continue
            why = v.get("why") or f.get("text", "")
            cite = f.get("cite") or f.get("section") or ""
            reg = (v.get("region") or "").strip().lower()
            if not reg:
                errs.append(f"{k}: a spatial Check needs a region (the overlay label's term)")
            elif opts[ans].lower() != reg:
                errs.append(f"{k}: the right option {opts[ans]!r} is not the region term {reg!r}")
        if not cite:
            cite = ", ".join(sorted({r.get("section", "") for r in (nxt or {}).get("refs", []) if r.get("section")}))
        if not why:
            errs.append(f"{k}: no why from card {card['id']}")
        if not cite:
            errs.append(f"{k}: no book section to cite (B1)")
        e = {"cut": cut, "kind": kind, "prompt": L["text"], "panel": (v.get("panel") or "").strip() or L["text"], "options": opts, "answer": ans, "why": why, "cite": cite,
             "card": card["id"], "reveal": k + "a"}
        if kind == "spatial":
            e["region"] = (v.get("region") or "").strip().lower()
        out[k] = e
    return out, errs


def load(repo, episode):
    repo = Path(repo); ep = repo / "content/E/episodes" / episode
    script = R.jload(ep / "script.json")
    cards = {}
    for p in (repo / "content/E/cards").glob("E*.json"):
        c = json.loads(p.read_text(encoding="utf-8")); cards[c["id"]] = c
    spec = importlib.util.spec_from_file_location("d", HERE / f"{episode.lower()}_data.py"); D = importlib.util.module_from_spec(spec); spec.loader.exec_module(D)
    return ep, script, cards, getattr(D, "VCHECKS", {}), getattr(D, "VIDEAS", {})


def selftest():
    T = R.Selftest("video_checks")
    card = {"id": "C1", "status": "reviewed", "checks": [{"id": "q2", "why": "Cells replace it.", "refutes": "m1"}],
            "misconceptions": [{"id": "m1", "cite": "E05.01"}], "facts": [{"id": "f3", "text": "Later cells settle as mesoderm.", "cite": "E05.01"}]}
    sc = {"scripts": {"lesson": [{"id": "L30", "text": "x"}, {"id": "L31", "kind": "check", "text": "Tap the layer."}, {"id": "L31a", "kind": "reveal", "text": "Mesoderm.", "refs": []},
                                 {"id": "L32", "kind": "check", "text": "Replaced?"}, {"id": "L32a", "kind": "reveal", "text": "Replaced.", "refs": []}]}}
    vc = {"L31": {"kind": "spatial", "card": "C1", "fact": "f3", "options": ["Ectoderm", "Mesoderm", "Endoderm"], "answer": 1, "region": "mesoderm"},
          "L32": {"kind": "mcq", "card": "C1", "q": "q2", "options": ["Becomes endoderm", "Is replaced"], "answer": 1}}
    out, errs = build(sc, {"C1": card}, vc)
    T.check("good data → 2 entries, no errors", len(out) == 2 and not errs, errs)
    T.check("mcq why + cite from the card", out["L32"]["why"] == "Cells replace it." and out["L32"]["cite"] == "E05.01", out.get("L32"))
    T.check("spatial why = the fact, region kept", out["L31"]["why"].startswith("Later cells") and out["L31"]["region"] == "mesoderm")
    T.check("prompt = the spoken line, reveal = <id>a", out["L31"]["prompt"] == "Tap the layer." and out["L31"]["reveal"] == "L31a")
    T.check("panel falls back to the prompt; set panel + why override kept", out["L31"]["panel"] == "Tap the layer." and
            build(sc, {"C1": card}, dict(vc, L32=dict(vc["L32"], panel="P?", why="W.")))[0]["L32"] == dict(out["L32"], panel="P?", why="W."))
    sci = dict(sc, ideas={"lesson": [{"id": "X.L.i01"}]})
    T.check("ideas fix: good", ideas_fix(sci, {"C1": card}, {"X.L.i01": {"check_by": "C1", "next_q": "Q?"}}) == ({"X.L.i01": {"check_by": "C1", "next_q": "Q?"}}, []))
    T.check("ideas fix: unknown idea / key / check_by refused", all(ideas_fix(sci, {"C1": card}, f)[1] for f in
            ({"X.L.i09": {"next_q": "Q"}}, {"X.L.i01": {"title": "T"}}, {"X.L.i01": {"check_by": "Z9"}})))
    mut = lambda f: (lambda d: (f(d), d)[1])(json.loads(json.dumps(vc)))
    cases = [
        ("check line without data", sc, {"C1": card}, mut(lambda d: d.pop("L32")), "no in-video Check data"),
        ("data for a non-check line", sc, {"C1": card}, mut(lambda d: d.__setitem__("L30", d["L32"])), "kind is"),
        ("answer out of range", sc, {"C1": card}, mut(lambda d: d["L32"].__setitem__("answer", 5)), "out of range"),
        ("one option", sc, {"C1": card}, mut(lambda d: d["L32"].__setitem__("options", ["Only"])), "≥ 2 options"),
        ("repeated options", sc, {"C1": card}, mut(lambda d: d["L32"].__setitem__("options", ["A", "a"])), "repeat"),
        ("missing card question", sc, {"C1": card}, mut(lambda d: d["L32"].__setitem__("q", "q9")), "no Check question"),
        ("draft card", sc, {"C1": dict(card, status="draft")}, vc, "is draft"),
        ("spatial right option ≠ region", sc, {"C1": card}, mut(lambda d: d["L31"].__setitem__("answer", 0)), "not the region term"),
        ("spatial without region", sc, {"C1": card}, mut(lambda d: d["L31"].pop("region")), "needs a region"),
    ]
    for name, s2, c2, v2, want in cases:
        _, e2 = build(s2, c2, v2)
        T.check(name, any(want in e for e in e2), e2)
    s3 = json.loads(json.dumps(sc)); s3["scripts"]["lesson"][2]["kind"] = "frame"
    T.check("reveal must follow the Check", any("reveal" in e for e in build(s3, {"C1": card}, vc)[1]))
    T.done()


def main():
    ap = R.common_args(__doc__, "Check line ids (report only)")
    ap.add_argument("--repo", default=str(R.REPO)); ap.add_argument("--episode", default="S1E01")
    a = ap.parse_args(); R.set_debug(a)
    if a.selftest:
        return selftest()
    ep, script, cards, vc, vi = load(a.repo, a.episode)
    out, errs = build(script, cards, vc)
    fix, e2 = ideas_fix(script, cards, vi); errs += e2
    only = R.only_set(a)
    for k, e in out.items():
        if not only or k in only:
            print(f"{k}  {e['cut']}  {e['kind']}  {' / '.join(('✓ ' if i == e['answer'] else '') + o for i, o in enumerate(e['options']))}  [{e['cite']}]")
    for e in errs:
        print("ERROR", e)
    if not (errs or a.dry_run or a.preview):
        R.jsave(ep / "video-checks.json", {"spec": 1, "episode": a.episode, "tool": "tools/episode/video_checks.py", "checks": out, "ideas": fix})
        print("WROTE", ep / "video-checks.json")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
