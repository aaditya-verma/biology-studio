#!/usr/bin/env python3
"""Biology Studio — one-off authoring helper for V5c part 2 (D-079 d, D-124, D-155): wires scene sc-E06.01.02 "Plate to tube" into its six cards and adds
the 3D drills (card-spec §2a), and makes E06.01.02 follow the owner's pick D-079 (d). Owner docs: docs/card-spec.md §2a + §5, docs/scene-spec.md §8a.
Kept for the record (I6): re-running it is a no-op once a card has the drill id. Every edited card goes back to draft with its passes cleared
(card-spec §5) — reviews are written separately. No drill asks for a day the sources disagree on (never 21, 29 or 30).

Run from the repo root:  python tools/scenes/v5c_part2_cards.py [--dry-run] [--debug] [--only <card id>] [--preview]
EDIT: DRILLS below (one entry per card: the Try it day, the drill checks); FIXES = older wording that changes (old text → new text).
"""
import argparse, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CARDS = ROOT / "content" / "E" / "cards"
SCENE = "sc-E06.01.02"
CHAT = "Bio · Build · V5c cards + drills"
DATE = "25 Dec 2026"
for _f in (sys.stdout, sys.stderr):
    if hasattr(_f, "reconfigure"): _f.reconfigure(encoding="utf-8")


def still(day):   # a cut still: closer in, the same zoom for every day (one scale); a thin slab, so the tube further along never shows behind an open cut (G-Learn + G-Sci r1)
    s = cut(day, zoom=1.6)
    s["cut"]["slab_mm"] = 0.02
    return s


def cut(day, **kw):   # the slice at somite pair 9, straight onto the cut face
    return {"day": day, "view": "face", "cut": {"axis": "x", "at": 0, "on": True}, **kw}


def whole(day, view="back", **kw):
    return {"day": day, "view": view, **kw}


DRILLS = {
    "E06.01.01": {"day": 18, "checks": [
        {"id": "q4", "type": "label", "prompt": "Label this slice across the back: the tissue that sends the signal, and the two things the top layer becomes.",
         "show": cut(18),
         "pins": [{"at": "notochord-cut", "answer": 2}, {"at": "surface-cut", "answer": 1}, {"at": "neural-cut", "answer": 0}],
         "options": ["Neural plate", "Future skin (epidermis)", "Notochord", "Endoderm"],
         "alt": "Day 18 slice across the back. Pin 1: a small round rod in the midline. Pin 2: the thin outer part of the top layer. Pin 3: the thick middle part of the top layer, right above the rod.",
         "why": "The rod is the notochord. The top layer right above it has thickened into the neural plate. Further out, BMP4 is not blocked, so the top layer (surface ectoderm) stays thin and becomes skin (epidermis).",
         "tests": "objective"}]},
    "E06.01.02": {"day": 22, "checks": [
        {"id": "q4", "type": "frames", "prompt": "These slices are all taken at the same level of the back. Put them in the order they happen.",
         "options": [
             {"text": "The thick middle part of the top layer lies almost flat.", "show": still(18)},
             {"text": "Two raised edges stand up, with an open valley between them.", "show": still(22)},
             {"text": "A closed ring lies under a thin, unbroken top layer.", "show": still(28)}],
         "why": "The flat neural plate comes first. Its edges rise as neural folds around the neural groove, then the folds join and leave a closed neural tube under the thin top layer (surface ectoderm).",
         "tests": "objective"},
        {"id": "q5", "type": "folded", "prompt": "These slices show the same level on different days. Is the neural tube closed there?",
         "options": ["Closed", "Still open"],
         "items": [
             {"show": still(22), "answer": 1, "text": "A deep valley with high raised edges, and a clear gap between them at the top."},
             {"show": still(24), "answer": 0, "text": "A complete ring, with the thin top layer running unbroken above it."},
             {"show": still(20), "answer": 1, "text": "A shallow valley with low edges, and nothing across the top."}],
         "why": "The tube is closed once the folds have joined and the thin top layer (surface ectoderm) runs unbroken above it. Closure reaches each level at its own time, because the seam zips along from where the folds first met.",
         "tests": "objective", "refutes": "m1"}]},
    "E06.01.03": {"day": 25, "checks": [
        {"id": "q4", "type": "label", "prompt": "Here the tube is part closed, seen from above. Label the two openings and the neural fold, a raised edge that has not joined yet.",
         "show": whole(22),
         "pins": [{"at": "neuropore-tail", "answer": 1}, {"at": "neural-fold", "answer": 2}, {"at": "neuropore-head", "answer": 0}],
         "options": ["Cranial neuropore", "Caudal neuropore", "Neural fold", "Somite"],
         "alt": "The back from above, joined into a tube only in the middle. Pin 1: the opening at the narrow end. Pin 2: the rim beside the opening at the broad end. Pin 3: that opening.",
         "why": "The cranial neuropore is the opening at the broad head end; the caudal neuropore is the one at the narrow tail end. The neural folds are the raised edges that still have to meet.",
         "tests": "objective"},
        {"id": "q5", "type": "rotate", "prompt": "Turn the embryo until it matches the target view, where one end of the tube is still open.",
         "show": whole(25, "head"), "target": "back", "tol_deg": 25,
         "options": ["From above, onto the back", "From the head end", "From the tail end", "From below, onto the gut side"], "answer": 0,
         "alt": "In the view to find, the whole seam runs down the middle, with paired blocks on both sides. The broad end is shut and the narrow end is still open.",
         "why": "From above you see the whole length of the tube at once. On this day the head end has just shut and the tail end is still open; it closes last.",
         "tests": "objective"}]},
    "E06.01.04": {"day": 28, "checks": [
        {"id": "q4", "type": "trace", "prompt": "Follow the marked cell in this slice across the trunk. Where does it end up?",
         "tracer": "t-crest", "show": cut(28), "ends": "somite-front",
         "options": ["In the neural tube (the big ring)", "In a somite (block beside the tube)", "In the notochord (rod under the tube)", "Just under the skin (top layer)"], "answer": 1,
         "alt": "The cell starts at the top of the closed tube. It slips out, moves down through the gap beside the tube, then turns outward into the paired block next to it.",
         "why": "This trunk crest cell leaves the top of the closed tube and takes the deeper (ventral) route. It enters the front half of the somite, the block beside the tube. Cells on this route make nerve clusters (ganglia), nerve-wrapping cells (Schwann cells) and more.",
         "tests": "objective"}]},
    "E06.02.02": {"day": 24, "checks": [
        {"id": "q4", "type": "day", "prompt": "Count the somite pairs beside the neural tube. Which day is this?",
         "show": whole(24, layers={"surface": False, "endoderm": False}), "options": [20, 22, 24, 28], "answer": 2,
         "alt": "The back of the embryo from above, with fifteen pairs of blocks in two rows beside the neural tube. The day stamp is hidden.",
         "why": "There are 15 pairs. The first came at about day 20 and about three are added a day, which brings you to about day 24.",
         "tests": "objective"}]},
    "E06.02.04": {"day": 30, "checks": [
        {"id": "q4", "type": "label", "prompt": "This somite has split. Label its two parts and the structures they lie beside.",
         "show": cut(30),
         "pins": [{"at": "sclerotome-cut", "answer": 1}, {"at": "notochord-cut", "answer": 3}, {"at": "dermomyotome", "answer": 0}, {"at": "neural-cut", "answer": 2}],
         "options": ["Dermomyotome", "Sclerotome", "Neural tube", "Notochord (rod)", "Endoderm"],
         "alt": "Pin 1: loose cells between a block and the midline. Pin 2: a small round structure in the midline, under pin 4. Pin 3: a curved plate, up and to the side. Pin 4: a large midline ring.",
         "why": "The loose cells are the sclerotome, wrapping round the neural tube and notochord. The curved plate left above them is the dermomyotome.",
         "tests": "objective"}]},
}

# EDIT: older lines that change: card → [(old, new)], each old text found once in the file's JSON
FIXES = {}


def fix_e060102(c):
    """D-079 (d), owner's pick 2: the card gives the human-embryo answer (second site zips backwards only); the book's answer goes in More (D-124)."""
    F = {f["id"]: f for f in c["facts"]}
    F["f6"].update(text="A second meeting point, at the front of the forebrain, zips backward only.", cite="E18.00 · R05l", mark="⚑", where="main", decision="D-079",
                   note="R05l: 98 human embryos; second site β in the forebrain, spreading backward only")
    F["f8"]["text"] = "One human embryo study found no convincing sign of the mouse's extra fusion sites in humans; others dispute this."
    if "f10" not in F:
        i = c["facts"].index(F["f6"])
        c["facts"].insert(i + 1, {"id": "f10", "text": "Langman has this second site zipping both forward and backward. The card follows a study of human embryos instead.", "cite": "E18.00 · R05l", "mark": "⚑", "where": "more", "decision": "D-079"})
    b = c["body"]
    b["general"] = ("How does a flat sheet roll itself into a tube? Neurulation rolls the flat neural plate into the neural tube [f1]. "   # rewritten: the second seam in, still ≤ 90 words
                    "First the plate lengthens as cells crowd toward the midline [f2]. Its edges rise as ridges, the neural folds, with a groove between them [f3]. "
                    "They first meet in the future neck, beside the fifth somite [f4]. Somites are paired blocks beside the tube [f9]. "
                    "From there the seam zips toward head and tail [f4]. A second seam runs back from the front end to meet it [f6]. "
                    "Until closed, the open ends are the neuropores [f5].")
    b["mbbs"] = b["mbbs"].replace("Fusion then proceeds both cranially and caudally, like a zip [f4].", "Fusion then proceeds both cranially and caudally, like a zip [f4]. A second fusion site, at the front of the forebrain, zips caudally only [f6].")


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
        print(f"{cid}: scene {SCENE} day {d['day']} + {', '.join(q['id'] + ' ' + q['type'] for q in new)}")
        if a.debug:
            print(json.dumps(new, ensure_ascii=False, indent=1))
        if a.dry_run or a.preview:
            continue
        for old, txt in FIXES.get(cid, []):
            raw = json.dumps(c, ensure_ascii=False)
            assert raw.count(old) == 1, (cid, old, raw.count(old))
            c = json.loads(raw.replace(old, txt))
        if cid == "E06.01.02":
            fix_e060102(c)
        c["scene"] = {"id": SCENE, "day": d["day"]}
        c["checks"] = c["checks"] + new
        was = c["status"]
        if was in ("reviewed", "shipped"):
            c["status"] = "draft"
        c["review"] = {g: r for g, r in (c.get("review") or {}).items() if r.get("result") != "pass"}   # card-spec §5: an edit clears every pass
        ev = f"V5c part 2: Try it = {SCENE} (day {d['day']}) + 3D drill {', '.join(q['id'] + ' ' + q['type'] for q in new)}"
        if cid == "E06.01.02":
            ev += "; f6 follows the owner's pick D-079 (d) (⚑, second site in the body), f10 = the book's version in More (D-124)"
        c.setdefault("log", []).append({"date": DATE, "ev": f"{ev}; status {was} → {c['status']}, passes cleared (card-spec §5)", "by": f"Lead engineer · {CHAT}"})
        p.write_text(json.dumps(c, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
