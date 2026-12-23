#!/usr/bin/env python3
"""Biology Studio — one-off authoring helper for V5b part 2 (D-125, D-143): wires scenes sc-E08.03.01, sc-E08.04.01 and sc-E08.04.02 into their four
cards and adds the 3D drills (card-spec §2a). Owner docs: docs/card-spec.md §2a + §5, docs/scene-spec.md §8a. Kept for the record (I6): re-running it is
a no-op once a card has the drill id. Every edited card goes back to draft with its passes cleared (card-spec §5) — reviews are written separately.
No `trace` drill on blood flow: a tracer's path runs over days, and blood crosses the space in seconds.

Run from the repo root:  python tools/scenes/v5b_part2_cards.py [--dry-run] [--debug] [--only <card id>] [--preview]
EDIT: DRILLS below (one entry per card: scene, scene day, the drill checks); FIXES = wording the reviewers asked for (old text → new text).
"""
import argparse, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CARDS = ROOT / "content" / "E" / "cards"
CHAT = "Bio · Build · V5b placenta scenes (part 2)"
DATE = "23 Dec 2026"
for _f in (sys.stdout, sys.stderr):
    if hasattr(_f, "reconfigure"): _f.reconfigure(encoding="utf-8")

V = "cut"   # scene view: straight onto the cut face

DRILLS = {
    "E08.03.01": {"scene": "sc-E08.03.01", "day": 56, "checks": [
        {"id": "q4", "type": "label", "prompt": "Label the three pinned layers around the sac.",
         "show": {"day": 56, "view": V},
         "pins": [{"at": "capsularis", "answer": 1}, {"at": "basalis", "answer": 0}, {"at": "parietalis", "answer": 2}],
         "options": ["Decidua basalis", "Decidua capsularis", "Decidua parietalis", "Chorion laeve"],
         "alt": "The uterus cut open, week 8. Pin 1: a thin layer under the sac, with an empty space beyond it. Pin 2: a thick layer above the bushy villi. Pin 3: the lining across that empty space.",
         "why": "The basalis lies against the bushy chorion, where the placenta forms. The capsularis covers the smooth side of the sac, and the parietalis lines the rest of the uterus.",
         "tests": "objective"}]},
    "E08.05.01": {"scene": "sc-E08.03.01", "day": 35, "checks": [
        {"id": "q4", "type": "frames", "prompt": "These cut-open views show the sac on three days. Put them in the order they happen.",
         "options": [
             {"text": "The amnion sits close round the embryo. Outside it is a wide space holding the yolk sac.", "show": {"day": 35, "view": V}},
             {"text": "The amnion sits part-way out, with a narrow space outside it. The cord has a bulge of gut at the embryo's end.", "show": {"day": 56, "view": V}},
             {"text": "The amnion lies against the outer sac all round, with no space between them.", "show": {"day": 84, "view": V}}],
         "why": "In week 5 stalks leave through the umbilical ring. The growing amnion wraps them into the cord. By the end of month 3 it reaches the outer sac, the chorion, and the space between them closes.",
         "tests": "objective"}]},
    "E08.04.01": {"scene": "sc-E08.04.01", "day": 266, "checks": [
        {"id": "q4", "type": "label", "prompt": "Label the parts of this placenta near birth, cut open with the baby's side on top.",
         "show": {"day": 266, "view": V},
         "pins": [{"at": "septum-2", "answer": 2}, {"at": "villus", "answer": 0}, {"at": "artery-1", "answer": 3}, {"at": "blood-gap", "answer": 1}],
         "options": ["Villi", "Intervillous space", "Wall between lobes", "Spiral artery", "Umbilical cord"],
         "alt": "A disc cut open. Pin 1: a ridge rising from the lower plate, short of the top. Pin 2: branching trees hanging down. Pin 3: a coiled tube in the lower plate. Pin 4: the gap around the trees.",
         "why": "Villi hang from the baby's side into the intervillous space, which holds the mother's blood. Her coiled spiral arteries open into it from below, and the walls between lobes (decidual septa) stop short of the top.",
         "tests": "objective"}]},
    "E08.04.02": {"scene": "sc-E08.04.02", "day": 28, "checks": [
        # q5 comes first: q4 names the two layers, which would answer it (D-065)
        {"id": "q5", "type": "folded", "prompt": "Where the two bloods come closest, how many layers lie between them in each cut villus?",
         "options": ["Four layers", "Two layers"],
         "items": [
             {"show": {"day": 28, "view": V, "zoom": 1.35}, "answer": 0, "text": "A thick rim, a ring of separate cells inside it, then packing tissue, with small tubes near the middle."},
             {"show": {"day": 112, "view": V, "zoom": 1.35}, "answer": 1, "text": "A thin rim with no ring of cells inside it. Wide tubes press right against the rim."},
             {"show": {"day": 84, "view": V, "zoom": 1.35}, "answer": 0, "text": "A rim with a ring of cells inside it. Packing tissue still separates the tubes from the ring."}],
         "why": "Early on there are four: the syncytium, a ring of cells (cytotrophoblast), packing tissue (connective tissue) and the capillary lining. From month 4 many villi keep only the syncytium and the capillary lining, which speeds exchange.",
         "tests": "objective"},
        {"id": "q4", "type": "label", "prompt": "One villus is cut across. Label the two bloods and the two layers between them.",
         "show": {"day": 112, "view": V},
         "pins": [{"at": "at-wall", "answer": 2}, {"at": "at-blood", "answer": 0}, {"at": "lumen-1", "answer": 3}, {"at": "at-syncytium", "answer": 1}],
         "options": ["Maternal blood", "Syncytium", "Capillary lining", "Fetal blood", "Amniotic fluid"],
         "alt": "A round villus cut across. Pin 1: the thin wall of a small tube inside it. Pin 2: the area all round the villus. Pin 3: what fills a tube. Pin 4: the villus's outer rim.",
         "why": "The mother's blood washes the syncytium from outside; the baby's blood stays inside its capillaries. The syncytium and the capillary lining keep them apart, though a few fetal cells leak across.",
         "tests": "objective", "refutes": "m2"}]},
}


# EDIT: reviewer fixes on older lines of the card (G-Sci + G-Learn round 1): (old, new), each old text found once
FIXES = {
    "E08.03.01": [   # "under" / "beneath" clashed with the picture, where the basalis lies above the sac; q3 `why` settled q4 (D-065)
        ("The decidua basalis, under the frondosum,", "The decidua basalis, against the frondosum,"),
        ("(the decidua basalis beneath it)", "(the decidua basalis, right against it)"),
        ("The capsularis covers the far side; the basalis lies under the bushy chorion and the parietalis lines the rest of the uterus.", "The capsularis is the thin layer stretched over the sac's smooth side, between the sac and the uterine cavity."),
        ("Which decidua lies under the bushy chorion?", "Which decidua lies against the bushy chorion?")],
}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--debug", action="store_true")
    ap.add_argument("--only"); ap.add_argument("--preview", action="store_true")
    a = ap.parse_args()
    for cid, d in DRILLS.items():
        if a.only and cid != a.only:
            continue
        p = CARDS / f"{cid}.json"
        c = json.loads(p.read_text(encoding="utf-8"))
        have = {q["id"] for q in c["checks"]}
        new = [q for q in d["checks"] if q["id"] not in have]
        if not new and (c.get("scene") or {}).get("id") == d["scene"]:
            print(f"{cid}: already wired"); continue
        print(f"{cid}: scene {d['scene']} day {d['day']} + {', '.join(q['id'] + ' ' + q['type'] for q in new)}")
        if a.debug:
            print(json.dumps(new, ensure_ascii=False, indent=1))
        if a.dry_run or a.preview:
            continue
        for old, txt in FIXES.get(cid, []):
            raw = json.dumps(c, ensure_ascii=False)
            assert raw.count(old) == 1, (cid, old, raw.count(old))
            c = json.loads(raw.replace(old, txt))
        c["scene"] = {"id": d["scene"], "day": d["day"]}
        c["checks"] = (new + c["checks"]) if d.get("first") else (c["checks"] + new)
        was = c["status"]
        if was in ("reviewed", "shipped"):
            c["status"] = "draft"
        c["review"] = {g: r for g, r in (c.get("review") or {}).items() if r.get("result") != "pass"}   # card-spec §5: an edit clears every pass
        c.setdefault("log", []).append({"date": DATE, "ev": f"V5b part 2: Try it = {d['scene']} (day {d['day']}) + 3D drill {', '.join(q['id'] + ' ' + q['type'] for q in new)}; status {was} → {c['status']}, passes cleared (card-spec §5)", "by": f"Lead engineer · {CHAT}"})
        p.write_text(json.dumps(c, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
