#!/usr/bin/env python3
"""Biology Studio — one-off authoring helper for V5e part 2 (D-162, D-166): wires scenes sc-E07.05.01 "The diaphragm from below" and sc-E06.00.01
"From flat disc to baby" into their three cards and adds the 3D drills (card-spec §2a). Owner docs: docs/card-spec.md §2a + §5, docs/scene-spec.md
§6 + §8a; which day may carry which question: claude/drafts/v5cde-scene-facts-draft.md §6 (S-D, S-E).
Kept for the record (I6): re-running it is a no-op once a card has the drill id. Every edited card goes back to draft with its passes cleared
(card-spec §5) — reviews are written separately. No drill asks for the day the canals close (D-152) or uses day 46 (the book gives no answer there),
none opens on a day that reads "shape in between", none asks for a head share (no card carries it). No `trace`.

Run from the repo root:  python tools/scenes/v5e_part2_cards.py [--dry-run] [--debug] [--only <card id>] [--preview]
EDIT: DRILLS below (one entry per card: the scene, the Try it day, the drill checks, facts to add).
"""
import argparse, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CARDS = ROOT / "content" / "E" / "cards"
CHAT = "Bio · Build · V5e cards + drills"
DATE = "26 Dec 2026"
for _f in (sys.stdout, sys.stderr):
    if hasattr(_f, "reconfigure"): _f.reconfigure(encoding="utf-8")


def below(day, **kw):   # the slice straight on, from the tail side, back at the top (V5e.q3)
    return {"day": day, "view": "below", **kw}


def side(day, **kw):   # the body from the side (day 21: its back, the scene turns it)
    return {"day": day, "view": "side", **kw}


DRILLS = {
    "E07.05.01": {   # asked in this order: open or closed first, because the label answers and the order pictures would settle it (G-Learn)
        "scene": "sc-E07.05.01", "day": 32, "facts": [], "checks": [
        {"id": "q6", "type": "folded", "prompt": "Look beside the gut tube. Are the two canals between chest and belly open or closed?",
         "options": ["Open", "Closed"],
         "items": [
             {"show": below(40), "answer": 0, "text": "There is a gap on each side of the gut tube, with a fold reaching part of the way across it."},
             {"show": below(49), "answer": 1, "text": "A thin sheet runs from the outer wall to the gut tube on each side, with no gap."},
             {"show": below(32), "answer": 0, "text": "There is a wide gap on each side of the gut tube, and only a low fold at its outer edge."}],
         "why": "While there is a gap beside the gut, chest and belly still connect. The canals close when the pleuroperitoneal membranes reach the oesophageal mesentery and the septum transversum.",
         "tests": "objective"},
        {"id": "q5", "type": "label", "prompt": "Seen from below, with the back at the top. Label each part, and mind the body's left and right.",
         "show": below(40),
         "pins": [{"at": "bare", "answer": 0}, {"at": "canal", "answer": 2}, {"at": "fold", "answer": 1}],
         "options": ["Septum transversum", "Left fold", "Right canal", "Right fold", "Left canal"],
         "alt": "L is marked on the left, R on the right. Pin 1: the plate at the front. Pin 2: a gap beside the gut tube, picture right. Pin 3: a ridge on the outer wall, picture left.",
         "why": "From below with the back at the top, the body's right is on your right. Each pleuroperitoneal fold grows from the wall of its canal, and the canal lies beside the septum transversum.",
         "tests": "objective"},
        {"id": "q4", "type": "frames", "prompt": "You look up at the diaphragm from below, with the back at the top. Put the pictures in the order they happen.",
         "options": [
             {"text": "A wide gap on each side of the gut tube. A low fold sits at the outer edge of each gap.", "show": below(32)},
             {"text": "A gap on each side of the gut tube. A broad fold reaches partway across each gap.", "show": below(40)},
             {"text": "No gap beside the gut tube. Two thin sheets reach it, and part of the plate in front is bare.", "show": below(49)},
             {"text": "Two joined sheets cover the whole plate. A band of muscle runs around the edge.", "show": below(112)}],
         "why": "The folds grow in from the canal walls, seal the canals, then meet over the septum transversum. Their rim guides the muscle cells that fill the edge.",
         "tests": "objective"},
        {"id": "q7", "type": "label", "prompt": "The diaphragm in month 4, seen from below. Label what each part has become, as Langman 14e describes it.",
         "show": below(112),
         "pins": [{"at": "sheet", "answer": 2}, {"at": "tendon", "answer": 0}, {"at": "rim-side", "answer": 1}],
         "options": ["Central tendon", "Muscle rim", "Crura (two legs)", "Septum transversum"],
         "alt": "Pin 1: a forked part beside the gut tube, with two prongs toward the back. Pin 2: the broad sheet in the middle. Pin 3: the band around the outer edge.",
         "why": "The fused pleuroperitoneal membranes make the central tendon and cover the septum transversum. Muscle from C3–C5 somites fills the rim. The gut's sheet, the oesophageal mesentery, forms the crura, two legs at the back.",
         "tests": "objective", "refutes": "m1"}]},
    "E06.00.01": {"scene": "sc-E06.00.01", "day": 28, "facts": [
        {"id": "f8", "text": "By about day 28 the arm buds show; the leg buds follow.", "cite": "E06.06 Tbl 6.4 · R06 CS12, R06 CS13", "mark": "✔✔", "where": "more"},
        {"id": "f9", "text": "By the end of week 8 fingers and toes are free and the tail is gone.", "cite": "E06.05, E06.06 Tbl 6.4", "mark": "✔", "where": "more"}], "checks": [
        {"id": "q4", "type": "frames", "prompt": "These four bodies are all from weeks 3 to 8. Use their shape to put them in the order they happen.",
         "options": [
             {"text": "A flat oval seen from its back, with two raised ridges along the middle.", "show": side(21)},
             {"text": "A curled body with a long tail. Small round bumps: one at arm level, one lower down.", "show": side(28)},
             {"text": "A curled body with a tail. A flat paddle at arm level, and a longer bump lower down.", "show": side(35)},
             {"text": "A large rounded head, bent elbows and knees, separate fingers and toes, and no tail.", "show": side(56)}],
         "why": "In about five weeks a flat disc becomes a body with limbs, fingers and toes. So much is being built that harm in these weeks can cause major birth defects.",
         "tests": "objective"},
        {"id": "q5", "type": "label", "prompt": "This embryo is in week 5, inside the most sensitive period. Label the parts you can see.",
         "show": side(35),
         "pins": [{"at": "leg", "answer": 1}, {"at": "arm", "answer": 0}, {"at": "tail", "answer": 2}],
         "options": ["Arm bud", "Leg bud", "Tail", "Heart bulge"],
         "alt": "A curled body from the side, head at the top. Pin 1: a short, flat bump low on the body. Pin 2: a larger flat paddle higher up. Pin 3: the tapering lower end, curled toward the belly.",
         "why": "Arms and legs are only buds in week 5, still being built like most organs. That is why harmful agents can do so much damage at this time.",
         "tests": "objective"}]},
    "E08.01.03": {"scene": "sc-E06.00.01", "day": 266, "facts": [
        {"id": "f15", "text": "Counted from fertilization, crown–rump length is about 3 cm at week 8, up to 8 cm by week 12 and 19 cm by week 20.", "cite": "E08.01 Tbl 8.1, E06.05 Tbl 6.3", "mark": "✔", "where": "more"}], "checks": [
        {"id": "q4", "type": "day", "prompt": "A woman with regular 28-day cycles is exactly 5 weeks from the first day of her last period. How many days after fertilization is this embryo?",
         "show": side(21), "options": [21, 28, 35, 56], "answer": 0,
         "alt": "A flat oval body seen from its back, with two raised ridges along the middle and small blocks beside them. The day stamp is hidden.",
         "why": "Five weeks from the last period is 35 days. Fertilization comes about 2 weeks later, so take away 14 days: day 21.",
         "tests": "objective", "refutes": "m1"},
        {"id": "q5", "type": "folded", "prompt": "Length helps doctors judge age. Use the scale bar: is this body under or over 10 cm, from the top of the head to the rump?",
         "options": ["Under 10 cm", "Over 10 cm"],
         "items": [
             {"show": side(140), "answer": 1, "text": "The bar marks 10 cm. From crown to rump the body is nearly twice as long as the bar."},
             {"show": side(56), "answer": 0, "text": "The bar marks 1 cm. From crown to rump the body is nearly three times as long as the bar."},
             {"show": side(84), "answer": 0, "text": "The bar marks 5 cm. From crown to rump the body is about one and a half times as long as the bar."}],
         "why": "The bodies look alike, but the bars differ. They measure about 19 cm (week 20), 3 cm (week 8) and 8 cm (week 12), counted from fertilization. When the period date is unsure, length helps doctors judge age.",
         "tests": "objective"}]},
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
        what = ", ".join(q["id"] + " " + q["type"] for q in new)
        print(f"{cid}: scene {d['scene']} day {d['day']} + {what}")
        if a.debug:
            print(json.dumps(new, ensure_ascii=False, indent=1))
        if a.dry_run or a.preview:
            continue
        c["scene"] = {"id": d["scene"], "day": d["day"]}
        c["facts"] = c["facts"] + [f for f in d["facts"] if f["id"] not in {x["id"] for x in c["facts"]}]
        c["checks"] = c["checks"] + new
        was = c["status"]
        if was in ("reviewed", "shipped"):
            c["status"] = "draft"
        c["review"] = {g: r for g, r in (c.get("review") or {}).items() if r.get("result") != "pass"}   # card-spec §5: an edit clears every pass
        c.setdefault("log", []).append({"date": DATE, "ev": f"V5e part 2: Try it = {d['scene']} (day {d['day']}) + 3D drill {what}; status {was} → {c['status']}, passes cleared (card-spec §5)", "by": f"Lead engineer · {CHAT}"})
        p.write_text(json.dumps(c, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
