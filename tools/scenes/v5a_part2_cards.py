#!/usr/bin/env python3
"""Biology Studio — one-off authoring helper for V5a part 2 (D-125, D-130): wires scene sc-E07.01.01 into its seven cards and adds their 3D
drills (card-spec §2a). Owner docs: docs/card-spec.md §2a + §5, docs/scene-spec.md §8a. Kept for the record (I6): re-running it is a no-op
once a card has the drill id. Every edited card goes back to draft with its passes cleared (card-spec §5) — reviews are written separately.

Run from the repo root:  python tools/scenes/v5a_part2_cards.py [--dry-run] [--debug] [--only <card id>] [--preview]
EDIT: DRILLS below (one entry per card: scene day + the drill checks; `first` = put the drill before the card's other Checks, D-065).
"""
import argparse, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CARDS = ROOT / "content" / "E" / "cards"
SC = "sc-E07.01.01"
CHAT = "Bio · Build · V5a cards + drills"
DATE = "20 Dec 2026"
for _f in (sys.stdout, sys.stderr):
    if hasattr(_f, "reconfigure"): _f.reconfigure(encoding="utf-8")

V = "slice"   # scene view: the cut face, camera on the caudal side

DRILLS = {
    "E06.02.01": {"day": 18, "checks": [
        {"id": "q4", "type": "label", "prompt": "Label the three strips of mesoderm on this slice across the trunk.",
         "show": {"day": 18, "view": V},
         "pins": [{"at": "intermediate", "answer": 1}, {"at": "parietal", "answer": 2}, {"at": "paraxial", "answer": 0}],
         "options": ["Paraxial mesoderm", "Intermediate mesoderm", "Lateral plate", "Notochord"],
         "alt": "Day 18 slice across the trunk. From a midline rod outward, between top and bottom layers: a thick block, a narrow strip, a thin outer sheet. Pin 1 the strip, pin 2 the sheet, pin 3 the block.",
         "why": "Beside the midline the mesoderm is thick (paraxial mesoderm); further out it is thin (the lateral plate); the narrow intermediate strip links the two. The midline rod is the notochord, not one of the strips.",
         "tests": "objective"}]},
    "E06.02.05": {"day": 21, "checks": [
        {"id": "q4", "type": "label", "prompt": "On this slice across the trunk after folding, label the intermediate mesoderm and the structures near it.",
         "show": {"day": 28, "view": V},
         "pins": [{"at": "intermediate", "answer": 0}, {"at": "paraxial", "answer": 1}, {"at": "notochord", "answer": 2}],
         "options": ["Intermediate mesoderm", "Somite", "Notochord", "Dorsal mesentery"],
         "alt": "Day 28 slice across the trunk: neural tube on the back, a rod under it, a large block beside the tube, a small strip just below the block, gut below. Pins: 1 strip, 2 block, 3 rod.",
         "why": "The intermediate mesoderm is the small strip between the somite (paraxial mesoderm) and the lateral plate; it will build the kidney's urine-making units and the gonads. The midline rod is the notochord.",
         "tests": "objective"}]},
    "E06.02.06": {"day": 21, "checks": [
        {"id": "q4", "type": "frames", "prompt": "These slices show the outer strip of mesoderm on three days. Put them in the order they happen.",
         "options": [
             {"text": "At each side, the outer strip of mesoderm is one solid sheet with no gap in it.", "show": {"day": 18, "view": V}},
             {"text": "Small gaps lie inside the outer sheet, between its upper and lower halves.", "show": {"day": 19, "view": V}},
             {"text": "The outer sheet is split into an upper and a lower layer, with a wide space between them.", "show": {"day": 21, "view": V}}],
         "why": "Small clefts appear in the solid lateral plate and merge, splitting it into the parietal and visceral layers; the space between them is the intraembryonic cavity, the future body cavity.",
         "tests": "objective"}]},
    "E07.01.01": {"day": 28, "checks": [
        {"id": "q4", "type": "day", "prompt": "Which day is this slice across the trunk from?",
         "show": {"day": 28, "view": V}, "options": [18, 21, 24, 28], "answer": 3,
         "alt": "A slice across the trunk: the neural tube along the back, a closed round gut tube below it, and the body wall closed underneath the gut. The day stamp is hidden.",
         "why": "By the end of week 4, about day 28, the side walls have met below and the gut is a closed tube: a tube on a tube.",
         "tests": "objective"},
        {"id": "q5", "type": "folded", "prompt": "Has the body finished folding in each slice?",
         "options": ["Folded", "Not yet folded"],
         "items": [
             {"show": {"day": 18, "view": V}, "answer": 1, "text": "A flat slice: the layers spread out sideways, with the yolk sac hanging below."},
             {"show": {"day": 28, "view": V}, "answer": 0, "text": "A round slice: the neural tube on the back, a round gut tube in the middle, the body wall all round."},
             {"show": {"day": 21, "view": V}, "answer": 1, "text": "The layers still spread out sideways; the inner layer is a flat roof over the yolk sac."}],
         "why": "Folding is done when the side walls have swung down and met below a closed gut tube (end of week 4). Before that the walls are still apart and the gut opens into the yolk sac.",
         "tests": "objective"}]},
    "E07.02.01": {"day": 21, "checks": [
        {"id": "q4", "type": "label", "prompt": "Label the new body cavity and the two layers around it on this slice across the trunk.",
         "show": {"day": 21, "view": V},
         "pins": [{"at": "cavity", "answer": 0}, {"at": "parietal", "answer": 1}, {"at": "visceral", "answer": 2}],
         "options": ["Intraembryonic cavity", "Parietal layer", "Visceral layer", "Yolk sac"],
         "alt": "A slice across the trunk on day 21. At each side, the outer mesoderm strip is two sheets with a space between them. Pin 1 is the space, pin 2 the upper sheet, pin 3 the lower sheet.",
         "why": "The cavity opens inside the lateral plate mesoderm: the parietal layer lies above it, the visceral layer below. It is not between the ectoderm and the endoderm.",
         "tests": "objective", "refutes": "m1"}]},
    "E07.02.02": {"day": 24, "first": True, "checks": [
        {"id": "q4", "type": "trace", "prompt": "Follow the marked cell from day 18 to day 28. Where does it end up?",
         "tracer": "t-visceral", "show": {"day": 18, "view": V},
         "options": ["Body wall", "Gut wall", "Somite", "Neural tube"], "answer": 1, "ends": "visceral",
         "alt": "A cell in the lower half of the outer mesoderm strip, at one side. From day 18 to day 28 the sides fold under the body and the cell moves toward the midline.",
         "why": "The cell is in the visceral (splanchnic) layer. With the endoderm it forms the splanchnopleure, which rolls in with the gut and builds the gut wall.",
         "tests": "objective", "refutes": "m2"}]},
    "E07.03.01": {"day": 28, "checks": [
        {"id": "q4", "type": "label", "prompt": "Label the sheets that line the body cavity and hang the gut on this slice across the trunk.",
         "show": {"day": 28, "view": V},
         "pins": [{"at": "mesentery", "answer": 0}, {"at": "parietal", "answer": 1}, {"at": "visceral", "answer": 2}],
         "options": ["Dorsal mesentery", "Parietal layer", "Visceral layer", "Ventral mesentery"],
         "alt": "Day 28 slice across the trunk. Pin 1 is a double sheet running from the back wall down to the gut tube, pin 2 the sheet lining the body wall, pin 3 the sheet wrapped round the gut.",
         "why": "The parietal layer lines the body wall and the visceral layer covers the gut; where they meet at the back, a double sheet of visceral layer, the dorsal mesentery, hangs the gut. This slice is mid-trunk, further toward the tail than the stomach and upper duodenum, so there is no ventral mesentery here.",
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
        if not new and (c.get("scene") or {}).get("id") == SC:
            print(f"{cid}: already wired"); continue
        print(f"{cid}: scene {SC} day {d['day']} + {', '.join(q['id'] + ' ' + q['type'] for q in new)}")
        if a.debug:
            print(json.dumps(new, ensure_ascii=False, indent=1))
        if a.dry_run or a.preview:
            continue
        c["scene"] = {"id": SC, "day": d["day"]}
        c["checks"] = (new + c["checks"]) if d.get("first") else (c["checks"] + new)
        was = c["status"]
        if was in ("reviewed", "shipped"):
            c["status"] = "draft"
        c["review"] = {g: r for g, r in (c.get("review") or {}).items() if r.get("result") != "pass"}   # card-spec §5: an edit clears every pass
        c.setdefault("log", []).append({"date": DATE, "ev": f"V5a part 2: Try it = {SC} (day {d['day']}) + 3D drill {', '.join(q['id'] + ' ' + q['type'] for q in new)}; status {was} → {c['status']}, passes cleared (card-spec §5)", "by": f"Lead engineer · {CHAT}"})
        p.write_text(json.dumps(c, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
