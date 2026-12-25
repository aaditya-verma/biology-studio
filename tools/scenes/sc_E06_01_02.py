#!/usr/bin/env python3
"""Biology Studio — authoring helper for scene sc-E06.01.02 "Plate to tube" (V5c, D-079 d, D-125). Owner doc: docs/scene-spec.md §6 `neural`, `somites`.

Writes content/E/scenes/sc-E06.01.02.json: the back from above, days 18 → 30 — the neural plate folds into the neural tube while the somite
pairs form beside it. The JSON is what the app, stills and scene-check read. Facts: claude/drafts/v5cde-scene-facts-draft.md rows B1–B7 and
BX1–BX4 (own words, book sections cited).

Run from the repo root:  python tools/scenes/sc_E06_01_02.py [--dry-run] [--debug] [--only <day>] [--preview]
  --dry-run  print each key's numbers, write nothing   --debug  also print the full params   --only  one day   --preview  same as --dry-run
Then: python tools/scene-check/check.py --only sc-E06.01.02  ·  python tools/stills/stills.py --only sc-E06.01.02
EDIT: KEYS (one dict per day), labels, facts and disclaimers in scene().
"""
import argparse, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "content" / "E" / "scenes" / "sc-E06.01.02.json"
for _f in (sys.stdout, sys.stderr):
    if hasattr(_f, "reconfigure"): _f.reconfigure(encoding="utf-8")

# ---------- one row per key day (1 unit = 0.1 mm; shares run from the tail end) — EDIT ----------
# site α opens level with pair 5 and runs both ways; its tail-side front keeps level with the newest pair at CS10 (R06). site β: backwards only, from 14 pairs (D-079 d).
KEYS = [
    {"day": 18, "stage": "CS08", "size_mm": 1.25, "pairs": 0, "fit_mm": 1.3, "cite": "E06.01 · R06 CS8, R08 (1–1.5 mm)", "mark": "✔✔",      # B1
     "p": dict(plate_w=3.2, head_w=1.45, plate_tail=0.24, fold=0.05, swell=0, front_tail=0.52, front_head=0.52, front_second=1, som_first=0.66, som_pitch=0.5, som_size=0.85, sheet_w=3.4, crest=0)},
    {"day": 20, "stage": "CS09", "size_mm": 2.0, "pairs": 3, "fit_mm": 2.1, "cite": "E06.01, E06.02 Tbl 6.2 · R06 CS9, R08, R05m", "mark": "✔✔",   # B2
     "p": dict(plate_w=2.9, head_w=1.6, plate_tail=0.12, fold=0.24, swell=0, front_tail=0.50, front_head=0.50, front_second=1, som_first=0.66, som_pitch=1.0, som_size=0.9, sheet_w=3.4, crest=0)},
    {"day": 22, "stage": "CS10", "size_mm": 3.0, "pairs": 8, "fit_mm": 3.1, "cite": "E06.01, E06.06 Tbl 6.4 · R05l, R06 CS10, R05m", "mark": "✔✔",   # B3
     "p": dict(plate_w=3.8, head_w=1.7, plate_tail=0.06, fold=0.42, swell=0.1, front_tail=0.425, front_head=0.64, front_second=1, som_first=0.66, som_pitch=1.2, som_size=1.05, sheet_w=3.7, crest=0)},
    {"day": 24, "stage": "CS11", "size_mm": 3.75, "pairs": 15, "fit_mm": 3.9, "cite": "E06.01, E18.00 · R05l, R06 CS11, R05qi (D-079 d)", "mark": "⚑",   # B4
     "p": dict(plate_w=4.4, head_w=1.75, plate_tail=0.03, fold=0.44, swell=0.5, front_tail=0.24, front_head=0.80, front_second=0.93, som_first=0.70, som_pitch=1.15, som_size=1.15, sheet_w=4.1, crest=0)},
    {"day": 25, "stage": "CS11", "size_mm": 4.0, "pairs": 19, "fit_mm": 4.2, "cite": "E06.01, E06.06 Tbl 6.4 · R08 CS11, R06 CS11", "mark": "✔✔",   # B5
     "p": dict(plate_w=4.8, head_w=1.8, plate_tail=0.02, fold=0.44, swell=0.8, front_tail=0.16, front_head=0.88, front_second=0.88, som_first=0.70, som_pitch=1.12, som_size=1.2, sheet_w=4.3, crest=0)},
    {"day": 28, "stage": "CS12", "size_mm": 5.0, "pairs": 27, "fit_mm": 5.2, "cite": "E06.01, E06.02 Tbl 6.2 · R06 CS12, R08 CS12, R05m", "mark": "✔✔",   # B6
     "p": dict(plate_w=5.6, head_w=1.9, plate_tail=0.015, fold=0.44, swell=1, front_tail=0.015, front_head=0.88, front_second=0.88, som_first=0.72, som_pitch=1.15, som_size=1.3, sheet_w=4.8, crest=0.3)},
    {"day": 30, "stage": "CS13", "size_mm": 5.5, "pairs": 34, "fit_mm": 5.7, "cite": "E06.01, E06.02 Tbl 6.2 · R05m, R06 CS13", "mark": "✔✔",   # B7
     "p": dict(plate_w=6.0, head_w=1.95, plate_tail=0.015, fold=0.44, swell=1, front_tail=0.015, front_head=0.88, front_second=0.88, som_first=0.72, som_pitch=1.1, som_size=1.35, sheet_w=5.1, crest=1)},
]
CUT_PAIR = 9   # pair 9 = 4 occipital + 5th cervical: arm level [E06.02, E06.05 · R06 CS12] — drawn level fixed, never dated on screen


def scene():
    days = []
    for k in KEYS:
        L = round(k["size_mm"] * 10, 3)
        params = {"length_units": L, "pairs": k["pairs"], **k["p"], "gap_at": 0.4, "gap_len": 0}   # gap_len 0 in this scene; S1E10V sets it (N9)
        days.append({f: k[f] for f in ("day", "stage", "size_mm", "cite", "mark", "fit_mm")} | {"params": params})
    lab = lambda layer, at, text, d0, d1, pr: {"layer": layer, "at": at, "text": text, "days": [d0, d1], "priority": pr}
    return {
        "spec": 1, "id": "sc-E06.01.02", "version": 2, "book": "E",
        "cards": ["E06.01.02", "E06.01.01", "E06.01.03", "E06.01.04", "E06.02.02", "E06.02.04"],
        "title": "Plate to tube",
        "summary": "The back of the embryo from above, days 18–30: the neural plate folds and joins into the neural tube, while pairs of somites line up beside it.",
        "units": {"mm_per_unit": 0.1},
        "days": days, "start_day": 22,
        "layers": [
            {"id": "surface", "token": "ecto", "opacity": 0.2, "label": "Surface ectoderm"},
            {"id": "neural", "token": "ecto", "label": "Neural plate + tube"},
            {"id": "notochord", "token": "meso", "label": "Notochord"},
            {"id": "somites", "token": "meso", "label": "Somites"},
            {"id": "sclerotome", "token": "meso", "label": "Sclerotome"},
            {"id": "endoderm", "token": "endo", "label": "Endoderm"},
            {"id": "crest", "token": "crest", "label": "Neural crest cells"},
            {"id": "tracer", "token": "ctx", "ring": True, "drill": True, "label": "Marked cell"},   # drill-only (V5c part 2, card E06.01.04)
        ],
        "parts": [
            {"kind": "neural", "layers": {"neural": "neural", "surface": "surface", "notochord": "notochord", "endoderm": "endoderm", "crest": "crest"},
             "site_pair": 5, "site_min_pairs": 5, "second_min_pairs": 14, "thick": 0.5, "zone": 2.6, "skin_gap": 0.6, "noto_radius": 0.22, "endo_z": -1.2, "hinge": 0.5,
             "rings": 84, "crest_cells": 2, "crest_from_pair": 8, "crest_lag": 6, "crest_radius": 0.17, "crest_min_px": 7, "crest_every": 4, "crest_start_day": 27},
            {"kind": "somites", "layers": {"somites": "somites", "sclerotome": "sclerotome"}, "gap": 0.5, "start_day": 19, "split": [6, 24], "cells": 12, "cell_radius": 0.13},
            # one trunk crest cell on the ventral route, at the cut pair; the days between leaving and arriving are illustrative (no source dates them)
            {"kind": "tracer", "id": "t-crest", "layer": "tracer", "pair": CUT_PAIR, "radius_mm": 0.017, "min_px": 8, "disclaimer": "marked cell drawn larger; its days are illustrative",
             "path": [{"day": 28, "x": 0.3, "y": 1, "in": "tube-roof"}, {"day": 29, "x": 0.3, "y": 1, "in": "beside-tube"}, {"day": 30, "x": 0.3, "y": 1, "in": "somite-front"}]},
        ],
        "labels": [
            lab("neural", "neural", "Neural plate", 18, 19.5, 1),
            lab("neural", "neural-fold", "Neural fold", 19.6, 21.9, 1),
            lab("neural", "neural-fold", "Neural fold", 21.91, 24.3, 2),
            lab("neural", "groove", "Neural groove", 19.6, 21.6, 2),
            lab("neural", "join", "First join", 20, 23.4, 1),
            # no "Second join" label: that this closure is the second site is our inference (flag F08); the anchor `join-second` stays
            lab("neural", "neuropore-head", "Head neuropore", 20, 25, 1),
            lab("neural", "neuropore-tail", "Tail neuropore", 20, 28, 1),
            lab("neural", "brain", "Brain swellings", 25, 30, 1),
            lab("neural", "cord", "Neural tube", 25, 30, 2),
            lab("somites", "somite-new", "Newest pair", 20, 27.9, 3),
            lab("somites", "somite", "Somites", 19.6, 30, 2),
            lab("somites", "paraxial", "Paraxial mesoderm", 18, 21.4, 3),
            lab("crest", "crest", "Neural crest cells", 27, 30, 1),
            lab("surface", "surface", "Surface ectoderm", 18, 30, 5),
            lab("neural", "neural-cut", "Neural plate", 18, 19.5, 1),
            lab("neural", "neural-cut", "Neural fold", 19.6, 22.69, 1),
            lab("neural", "neural-cut", "Neural tube", 22.7, 30, 1),
            lab("neural", "groove-cut", "Neural groove", 19.6, 22.4, 3),
            lab("somites", "paraxial-cut", "Paraxial mesoderm", 18, 22.6, 2),
            lab("somites", "somite-cut", "Somite", 22.4, 30, 2),
            lab("somites", "dermomyotome", "Dermomyotome", 26, 30, 2),
            lab("sclerotome", "sclerotome-cut", "Sclerotome", 26, 30, 2),
            lab("crest", "crest-cut", "Neural crest cells", 27, 30, 2),
            lab("tracer", "tracer-t-crest", "Marked cell", 28, 30, 1),
            lab("notochord", "notochord-cut", "Notochord", 18, 30, 3),
            lab("surface", "surface-cut", "Surface ectoderm", 18, 30, 4),
            lab("endoderm", "endoderm-cut", "Endoderm", 18, 30, 5),
        ],
        "facts": [
            {"text": "The neural plate is a thicker stretch of ectoderm lying over the notochord, broad at the head end, with a shallow groove along its midline.", "cite": "E06.01 · R06 CS8", "mark": "✔✔"},
            {"text": "The plate grows longer and narrower because its cells crowd in toward the midline.", "cite": "E06.01", "mark": "✔"},
            {"text": "Its edges rise as neural folds, with the neural groove between them.", "cite": "E06.01 · R06 CS9", "mark": "✔✔"},
            {"text": "The folds first join in the neck region, level with about the fifth somite pair, and the join runs on toward the head and toward the tail.", "cite": "E06.01 · R05l, R06 CS10", "mark": "✔✔"},
            {"text": "A second join starts at the front of the forebrain and runs backwards only. Sources differ on its direction; we follow the one that studied human embryos. Its day is our reading: we draw it from 14 pairs of somites, about day 24, when the front end starts to close.",
             "cite": "E06.01, E18.00 · R05l, R06 CS11, R05qi", "mark": "⚑"},
            {"text": "The open ends are the neuropores. The head one shuts at about day 25, the tail one at about day 28.", "cite": "E06.01, E06.06 Tbl 6.4 · R06 CS11, CS12", "mark": "✔✔"},
            {"text": "Once closed, the tube has a broad head end with the brain swellings and a narrow part behind it, the future spinal cord.", "cite": "E06.01", "mark": "✔"},
            {"text": "Somites form in pairs beside the tube, from the head end backwards: about 3 pairs at day 20, 8 at day 22, 15 at day 24, 19 at day 25, 27 at day 28 and 34 at day 30.",
             "cite": "E06.02 Tbl 6.2 · R06 CS9–CS13", "mark": "✔✔"},
            {"text": "A new somite is a block whose cells stand in a ring round a small space.", "cite": "E06.02 · R06 CS10", "mark": "✔"},
            {"text": "Its lower inner wall then loosens, and the rest of the block stays above as the dermomyotome.", "cite": "E06.02, E10.00", "mark": "✔"},
            {"text": "The loosened cells are the sclerotome. They move round the neural tube and notochord.", "cite": "E06.02 · R05m", "mark": "✔✔"},
            {"text": "In the trunk, neural crest cells leave the top of the tube after it has closed. They take two routes: under the skin, and through the front half of each somite.", "cite": "E06.01, E06.02", "mark": "✔"},
        ],
        "camera": {"azimuth_deg": -68, "elevation_deg": 50, "fit_mm": 3.1, "phone": {"zoom": 1.0, "shift": 0.04}},
        "views": [{"id": "back", "label": "Back view", "azimuth_deg": -90, "elevation_deg": 86},
                  {"id": "head", "label": "Head end", "azimuth_deg": -25, "elevation_deg": 35},
                  {"id": "tail", "label": "Tail end", "azimuth_deg": -155, "elevation_deg": 35},
                  {"id": "face", "label": "Cut face", "azimuth_deg": 180, "elevation_deg": 12}],
        "cut": {"axis": "x", "at": 0, "on": False, "pair": CUT_PAIR, "slab_mm": 0.25, "fit_mm": 1.15},
        "disclaimers": [
            "colours illustrative",
            "layer thickness not to scale",
            "body curling not shown: the back is drawn flat",
            "crest cells drawn larger and fewer: in the whole view only at every fourth somite pair; in life they leave all along the trunk",
            "trunk crest only: head crest leaves before the tube closes",
            "tube and surface ectoderm share a colour, as do notochord and somites: labels and outlines tell them apart",
            "widths illustrative; the drawn length is the embryo's length at that stage, not its uncurled length",
            "primitive streak, lateral mesoderm and head mesoderm not shown",
            "gut folding not shown: the endoderm is drawn as a flat sheet",
            "notochord drawn as a rod from day 18 (at first it sits in the roof of the endoderm)",
            "the cut follows one somite pair; when that pair changes is not known to the day",
        ],
        "stills": [18, 20, 22, 24, 25, 28, 30, {"day": 18, "cut": True}, {"day": 20, "cut": True}, {"day": 22, "cut": True}, {"day": 24, "cut": True}, {"day": 28, "cut": True}, {"day": 30, "cut": True}],
        "debug": False,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--preview", action="store_true")
    ap.add_argument("--debug", action="store_true"); ap.add_argument("--only", type=float)
    a = ap.parse_args()
    S = scene()
    for k in S["days"]:
        if a.only is not None and k["day"] != a.only: continue
        p = k["params"]
        last = p["som_first"] - (p["pairs"] - 1) * p["som_pitch"] / p["length_units"]
        print(f"day {k['day']} {k['stage']} · {k['size_mm']} mm · {p['pairs']} pairs · newest pair at {last:.3f} · closed {p['front_tail']:.2f}–{p['front_head']:.2f}, second from {p['front_second']:.2f}")
        if a.debug: print("   ", p)
    if a.dry_run or a.preview:
        return 0
    txt = json.dumps(S, ensure_ascii=False, indent=1)
    txt = re.sub(r"\[\s*(-?[\d.]+),\s*(-?[\d.]+)\s*\]", r"[\1,\2]", txt)
    OUT.write_text(txt + "\n", encoding="utf-8", newline="\n")
    print("wrote", OUT.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
