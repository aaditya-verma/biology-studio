#!/usr/bin/env python3
"""Biology Studio — one-off authoring helper for V5d part 2 (D-157): wires scene sc-E06.03.01 "The body folds" into its three cards and adds the 3D
drills (card-spec §2a). Owner docs: docs/card-spec.md §2a + §5, docs/scene-spec.md §6 + §8a; which day may carry which question: claude/drafts/v5cde-scene-facts-draft.md §6 (S-C).
Kept for the record (I6): re-running it is a no-op once a card has the drill id. Every edited card goes back to draft with its passes cleared
(card-spec §5) — reviews are written separately. No drill asks for a day the sources disagree on (the liver bud, D-074 e), and none pins the mouth
membrane after it starts to break (day 24). No `trace` (a curved slice carries no marked cell), no `rotate` (one flat slice).

Run from the repo root:  python tools/scenes/v5d_part2_cards.py [--dry-run] [--debug] [--only <card id>] [--preview]
EDIT: DRILLS below (one entry per card: the Try it day, the drill checks).
"""
import argparse, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CARDS = ROOT / "content" / "E" / "cards"
SCENE = "sc-E06.03.01"
CHAT = "Bio · Build · V5d cards + drills"
DATE = "25 Dec 2026"
for _f in (sys.stdout, sys.stderr):
    if hasattr(_f, "reconfigure"): _f.reconfigure(encoding="utf-8")


def face(day, **kw):   # the midline slice, straight on; the C3–C5 bracket (days 27.5–29) is off: no question is about it
    return {"day": day, "view": "slice", **({"layers": {"level": False}} if 27.5 <= day <= 29 else {}), **kw}


DRILLS = {
    "E06.03.01": {"day": 18, "checks": [
        {"id": "q4", "type": "frames", "prompt": "Each picture is a slice along the middle of the body, head on the right. Put them in the order they happen.",
         "options": [
             {"text": "The body is a flat strip between two sacs, one above it and one below it.", "show": face(18)},
             {"text": "The strip bulges upward. The head end has swung under; the tail end is only starting to.", "show": face(22)},
             {"text": "The body is a loose C. A wide channel joins it to the sac below.", "show": face(28)},
             {"text": "The body is a tight C. Only a long, thin stalk joins it to a small sac.", "show": face(35)}],
         "why": "The flat disc bulges into the amniotic cavity. Head and tail swing underneath, and the body curls into a C. As it folds, the link to the yolk sac narrows to a thin stalk, the vitelline duct.",
         "tests": "objective"},
        {"id": "q5", "type": "day", "prompt": "Look at how far the body has curled. Which day is this?",
         "show": face(35), "options": [18, 22, 28, 35], "answer": 3,
         "alt": "A slice along the middle of the body. Head and tail curl toward each other in a tight C. A long, thin stalk runs from the belly to a small sac. The day stamp is hidden.",
         "why": "The body is tightly C-shaped by days 31–35. On day 18 it is still a flat disc, on day 22 the tail end has barely begun to swing under, and on day 28 the C is looser.",
         "tests": "objective"}]},
    "E06.03.02": {"day": 28, "checks": [
        {"id": "q4", "type": "label", "prompt": "Label the three parts of the gut and the channel that links it to the yolk sac. The head is on the right.",
         "show": face(28),
         "pins": [{"at": "hindgut", "answer": 2}, {"at": "duct", "answer": 3}, {"at": "foregut", "answer": 0}, {"at": "midgut", "answer": 1}],
         "options": ["Foregut", "Midgut", "Hindgut", "Vitelline duct", "Allantois"],
         "alt": "Pin 1: the pocket at the tail end. Pin 2: the passage leading down to the sac. Pin 3: the long pocket at the head end. Pin 4: the space between the pockets, above the passage.",
         "why": "The foregut lies at the head end, the hindgut at the tail end and the midgut between them. The midgut is the part still joined to the yolk sac, by the vitelline duct.",
         "tests": "objective"},
        {"id": "q5", "type": "folded", "prompt": "How is the middle of the gut joined to the yolk sac in each slice?",
         "options": ["Wide open", "By a thin duct"],
         "items": [
             {"show": face(24), "answer": 0, "text": "The space under the body opens straight down into a large sac. The opening is nearly as wide as the sac."},
             {"show": face(35), "answer": 1, "text": "A small sac hangs below the curled body, at the end of a narrow passage."},
             {"show": face(22), "answer": 0, "text": "The body is only gently curved, and most of its underside opens into a large sac."}],
         "why": "At first the midgut opens widely into the yolk sac. As the body folds, the link narrows into a long, thin vitelline duct. The rest of the yolk sac stays outside.",
         "tests": "objective", "refutes": "m1"}]},
    "E06.03.03": {"day": 35, "checks": [
        {"id": "q4", "type": "label", "prompt": "The head is on the right. Two pins mark parts that grow from endoderm. The other marks the septum transversum, the mesoderm (middle layer) plate the liver grows into. Label all three.",
         "show": face(35),
         "pins": [{"at": "cord-5", "answer": 1}, {"at": "septum-mid", "answer": 3}, {"at": "lung-b", "answer": 0}],
         "options": ["Lung buds", "Liver cords", "Pancreas buds", "Septum transversum", "Heart"],
         "alt": "Day 35 slice along the middle, head on the right. Pin 1: one of many small clumps lying inside a plate. Pin 2: the plate itself. Pin 3: a round bud just under the gut, nearer the head.",
         "why": "The lung buds lie nearest the head, just above the heart. Liver cells form small cords inside the septum transversum, the mesoderm plate. The pancreas buds lie further toward the tail. Lung, liver and pancreas buds all grow from endoderm.",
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
        if not new and (c.get("scene") or {}).get("id") == SCENE:
            print(f"{cid}: already wired"); continue
        what = ", ".join(q["id"] + " " + q["type"] for q in new)
        print(f"{cid}: scene {SCENE} day {d['day']} + {what}")
        if a.debug:
            print(json.dumps(new, ensure_ascii=False, indent=1))
        if a.dry_run or a.preview:
            continue
        c["scene"] = {"id": SCENE, "day": d["day"]}
        c["checks"] = c["checks"] + new
        was = c["status"]
        if was in ("reviewed", "shipped"):
            c["status"] = "draft"
        c["review"] = {g: r for g, r in (c.get("review") or {}).items() if r.get("result") != "pass"}   # card-spec §5: an edit clears every pass
        c.setdefault("log", []).append({"date": DATE, "ev": f"V5d part 2: Try it = {SCENE} (day {d['day']}) + 3D drill {what}; status {was} → {c['status']}, passes cleared (card-spec §5)", "by": f"Lead engineer · {CHAT}"})
        p.write_text(json.dumps(c, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
