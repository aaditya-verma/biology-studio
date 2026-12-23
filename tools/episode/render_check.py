#!/usr/bin/env python3
"""render_check — the auto half of the G-Learn MM checklist (MM1–MM8, playbook §2; D-107 (3)) on a FINAL render + FINAL mix (R1),
never the scratch. Writes its result into the manifest (H7, docs/episode-spec.md §5); the learning designer signs the human items
(H2 — never this tool). Engine-agnostic (D-111 a): it reads the picture, the mix and the overlay track, never the renderer.
Inputs (all from the render folder; spec §5): the video (a rendition or the master), <cut>-mix.wav + <cut>-mix.json, timings.json,
overlay.json, script.json (ideas, primer, new terms), <cut>.chapters.vtt, the caption VTT (MM7 transcript), shots.json (MM1).
  MM1 words   labels ≤ 3 · Check chips ≤ 3 · titles ≤ 4 · other strings ≤ 4 (captions, credits, honesty/media tags excepted)
  MM2 place   dot inside the subject's box (when the overlay gives one) · text's near edge ≤ 12 % of the short side from the dot ·
              Lesson: text outside the subject's box (unless `ctx_ok`, §6b.2) · no box overlap, no leader crossing another leader or
              another label's box among labels on screen together · human: dot on the structure, spot check at 210 px high and at 1080
  MM3 onset   fade-in −0.3 … +0.5 s from the term's spoken onset (final word timings) · reports max |Δ|
  MM4 dwell   full opacity ≥ 1.5 s (Lesson) / ≥ 1.0 s (Short)
  MM5 redund. no burned-in captions in Lessons · no on-screen string ≥ 4 words that the voice says at that time · human
  MM6 focus   ≤ 1 accent ring and ≤ 1 moving focus at a time (auto from the overlay track) · clutter dimming: human
  MM7 spoken  every label's term is spoken in the MM3 window and is in the caption text there
  MM8 breaks  per idea break (mix.json): hold ≥ 1.5 s, no speech ±0.3 s (re-measured on the final mix audio; skipped by --preview),
              room tone ≥ 300 ms, music not dropped, never between a Check and its reveal or < 10 s after a reveal; each idea 20–60 s
              on the final timeline; chapters.vtt = one cue per idea, contiguous from 0, ending at the measured pauses and at the
              mix end; each primer part labelled + named in the MM3 window · human: listen (ducked/sustained, never a cadence),
              break placement (§6b.1: cliffhanger, not mid-morph)
  pace        term lines (new[] or primer) ≤ 165 wpm (fail) · other lines outside 130–150 wpm (H6) → human ruling
  frames      video size/fps, duration = mix ±0.1 s, a sampled frame per label shows it (vs 0.35 s before its fade-in; labels that
              fade in before 0.4 s are not sampled)
Sign-off (H2, playbook §2): the learning designer records the human items with --sign "<name>" --verdict MM2=pass,MM5=pass,…
(item → human pass|fail, signed_by, signed_at). A re-check keeps a sign-off only while that item's auto result and the video are
unchanged. publish_copy.py refuses a manifest whose check failed or still has a pending human item.
  loudness    the video's audio −14 ±0.5 LUFS, true peak ≤ −1 dBTP (H6)
Usage: python tools/episode/render_check.py --cut lesson --render <render folder> [--video f.mp4] [--manifest manifest-lesson-v01.json]
         [--script …] [--shots …] [--captions lesson.vtt] [--only MM2,MM3] [--preview (skip frames + loudness)] [--debug] [--dry-run (no manifest write)]
       python tools/episode/render_check.py --selftest
Exit 1 if any auto item fails. EDIT: limits below (copied from D-107; change them only with a D-entry)."""
import json, re, sys, time
from pathlib import Path
import rtools as R

LABEL_WORDS, CHIP_WORDS, TITLE_WORDS, OTHER_WORDS = 3, 3, 4, 4          # EDIT: MM1 (D-107 (2), D8)
DIST = 0.12                                                            # EDIT: MM2, share of the frame's short side
ONSET = (-0.3, 0.5)                                                    # EDIT: MM3 (s, fade-in minus word onset)
DWELL = {"lesson": 1.5, "general": 1.5, "short": 1.0}                  # EDIT: MM4 (s)
BREAK_HOLD, QUIET, ROOM_MIN_MS = 1.5, 0.3, 300                         # EDIT: MM8
TERM_WPM, WPM_RANGE = 165, (130, 150)                                  # EDIT: pace (D-108 carried; H6)
DUR_TOL, FRAME_DIFF = 0.1, 4.0                                         # EDIT: frames: duration tolerance (s), mean |Δ| (0–255) that shows a label
EXEMPT = {"caption", "credit", "tag"}                                  # MM1 exceptions (playbook §2 MM1, §6b.2: captions, credits, honesty/media tags)
EXEMPT_MM5 = EXEMPT | {"stamp"}                                        # MM5: the day/scale stamp (B2) is not narration
IDEA_LEN = (20.0, 60.0)                                                # EDIT: MM8 idea length on the final timeline (s; D-107, playbook §6b.1)
REVEAL_GAP = 10.0                                                      # EDIT: MM8 no break within this after a Check's reveal (s)
LESSON_CUTS = {"lesson", "general"}
EPISODES = R.REPO / "content/E/episodes"; DEFAULT_SCRIPT = EPISODES / "S1E01/script.json"; DEFAULT_SHOTS = EPISODES / "S1E01/shots.json"

nwords = lambda s: len([w for w in re.split(r"\s+", s.strip()) if re.search(r"[A-Za-z0-9]", w)])


def dwell_runs(labels):
    """[(first entry, end)] for each unbroken stretch of one label on screen (overlay.py uses the same): a spoken entry + its carries
    across cuts; or a run of back-to-back recalls of the same label (a recall carried on keeps `recall`)."""
    runs = []
    for lb in labels:
        if lb.get("carry_of") and not lb.get("recall"):
            continue
        if lb.get("recall"):
            same = [x for x in labels if x.get("recall") and x.get("carry_of") == lb["carry_of"] and x is not lb]
            if any(abs(x["t_out"] - lb["t_in"]) < 0.02 and x["t_in"] < lb["t_in"] for x in same):
                continue                                  # not the first of its run
            end, seen = lb["t_out"], {lb["id"]}
            while True:
                nx = [x for x in same if x["id"] not in seen and abs(x["t_in"] - end) < 0.02]
                if not nx:
                    break
                seen |= {x["id"] for x in nx}; end = max([end] + [x["t_out"] for x in nx])
            runs.append((lb, end))
        else:
            runs.append((lb, max([lb["t_out"]] + [x["t_out"] for x in labels if x.get("carry_of") == lb["id"] and not x.get("recall")])))
    return runs


def item(auto="pass", human="na", fails=None, note=""):
    fails = fails or []
    return {"auto": ("fail" if fails else auto), "human": human, "fails": fails, "note": note}


def vtt_cues(text):
    cues = []
    for m in re.finditer(r"(\d+:\d\d:\d\d\.\d+|\d\d:\d\d\.\d+) --> (\d+:\d\d:\d\d\.\d+|\d\d:\d\d\.\d+)[^\n]*\n(.*?)(?:\n\n|\Z)", text, re.S):
        def s(t):
            p = [float(x) for x in t.split(":")]
            return p[0] * 3600 + p[1] * 60 + p[2] if len(p) == 3 else p[0] * 60 + p[1]
        cues.append({"start": s(m.group(1)), "end": s(m.group(2)), "text": m.group(3).strip()})
    return cues


def seg_cross(p1, p2, q1, q2):
    def o(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    return o(p1, p2, q1) * o(p1, p2, q2) < 0 and o(q1, q2, p1) * o(q1, q2, p2) < 0


def seg_box(p, q, b, inset=1.0):
    """True if segment p–q passes through box b (shrunk by inset px; sampled)."""
    x0, y0, x1, y1 = b[0] + inset, b[1] + inset, b[2] - inset, b[3] - inset
    for k in range(65):
        x = p[0] + (q[0] - p[0]) * k / 64; y = p[1] + (q[1] - p[1]) * k / 64
        if x0 < x < x1 and y0 < y < y1:
            return True
    return False


def box_dist(pt, b):
    dx = max(b[0] - pt[0], 0, pt[0] - b[2]); dy = max(b[1] - pt[1], 0, pt[1] - b[3])
    return (dx * dx + dy * dy) ** 0.5


def overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def check(cut, script, overlay, timings, mix, mixwav=None, video=None, chapters=None, captions=None, shots=None, only=None, preview=False):
    import numpy as np
    res = {}; labels = overlay.get("labels", []) if overlay else []
    miss = [n for n, x in (("overlay.json", overlay), ("timings.json", timings), ("mix.json", mix)) if not x]
    res["inputs"] = item(fails=[f"no {n}: nothing to check against" for n in miss])   # an empty input never passes (G-Eng r1)
    mix = mix or {"lines": [], "ideas": [], "dur_s": 0}
    W, H = (overlay or {}).get("size", [1920, 1080]); S = min(W, H)
    lines = script["scripts"][cut]; byid = {L["id"]: L for L in lines}
    starts = {l["id"]: l["start"] for l in mix.get("lines", [])}
    words = []
    for lid, L in (timings or {}).get("lines", {}).items():
        if lid in starts:
            words += [(R.norm(x), starts[lid] + a, starts[lid] + b, lid) for w, a, b in L["w"] for x in (R.words_of(w) or [w])]   # a token may hold two words ("Primitive node")
    words.sort(key=lambda x: x[1])

    def onset(term, near):
        t = [R.norm(x) for x in R.words_of(term)]
        hits = [words[i][1] for i in range(len(words) - len(t) + 1) if [w[0] for w in words[i:i + len(t)]] == t]
        return min(hits, key=lambda h: abs(h - near)) if hits else None
    want = lambda k: not only or k in only
    # MM1
    if want("MM1"):
        f = []
        for lb in labels:
            if nwords(lb["text"]) > LABEL_WORDS:
                f.append(f"label {lb['id']} '{lb['text']}' > {LABEL_WORDS} words")
        for s in (overlay or {}).get("strings", []):
            k = s.get("kind", "other"); n = nwords(s["text"])
            lim = CHIP_WORDS if k == "check" else TITLE_WORDS if k == "title" else LABEL_WORDS if k == "label" else None if k in EXEMPT else OTHER_WORDS
            if lim is not None and n > lim:
                f.append(f"{k} '{s['text']}' {n} words > {lim}")
        for I in (script.get("ideas") or {}).get(cut, []):
            if nwords(I.get("title", "")) > TITLE_WORDS:
                f.append(f"idea title {I['id']} > {TITLE_WORDS} words")
        for sh in (shots or {}).get("shots", []):
            for t in sh.get("labels", []):
                if nwords(t) > LABEL_WORDS:
                    f.append(f"shots.json {sh['id']} label '{t}' > {LABEL_WORDS} words")
        res["MM1"] = item(fails=f)
    # MM2
    if want("MM2"):
        f, nosub = [], []
        for lb in labels:
            if lb.get("subject"):
                if not box_dist(lb["dot"], lb["subject"]) == 0:
                    f.append(f"{lb['id']}: dot outside its structure's box")
            elif cut in LESSON_CUTS:
                nosub.append(lb["id"])
            d = box_dist(lb["dot"], lb["box"])
            if d > DIST * S:
                f.append(f"{lb['id']}: text {d:.0f} px from its dot > {DIST:.0%} of {S} px ({DIST * S:.0f} px)")
            if cut in LESSON_CUTS and lb.get("subject") and overlap(lb["box"], lb["subject"]) and not lb.get("ctx_ok"):
                f.append(f"{lb['id']}: text on the subject (Lesson: outside its outline)")
        for i, a in enumerate(labels):
            for b in labels[i + 1:]:
                apart = a.get("shot") and b.get("shot") and a["shot"] != b["shot"] and not (a["t_in"] < b["t_out"] and b["t_in"] < a["t_out"])   # a hard cut between them
                if a["t_in"] < b["t_out"] + 0.3 and b["t_in"] < a["t_out"] + 0.3 and not apart:
                    if overlap(a["box"], b["box"]):
                        f.append(f"{a['id']} and {b['id']}: boxes overlap")
                    la, lb_ = a.get("leader") or [a["dot"]], b.get("leader") or [b["dot"]]
                    if any(seg_cross(p, q, u, v) for p, q in zip(la, la[1:]) for u, v in zip(lb_, lb_[1:])):
                        f.append(f"{a['id']} and {b['id']}: leaders cross")
                    for x, y in ((a, b), (b, a)):
                        lx = x.get("leader") or []
                        if any(seg_box(p, q, y["box"]) for p, q in zip(lx, lx[1:])):
                            f.append(f"{x['id']}: leader crosses label {y['id']}")
        res["MM2"] = item(fails=f, human="pending", note="human: dot on the structure; spot check at 210 px high and at 1080"
                          + (f"; no subject box for {', '.join(nosub)} — off-subject rule unchecked, check by eye" if nosub else ""))
    # MM3 + MM7
    deltas = []
    cues = vtt_cues(captions) if captions else None
    f3, f7 = [], []
    lab_by = {x["id"]: x for x in labels}; recalls = []
    for lb in labels:
        if lb.get("carry_of"):   # overlay.py: a label continued after a cut, or (recall) shown by state; its onset + term were checked on the first entry
            src = lab_by.get(lb["carry_of"])
            if not src or src["text"] != lb["text"] or src["t_in"] >= lb["t_in"] or src.get("carry_of"):
                f3.append(f"{lb['id']}: carry_of '{lb['carry_of']}' is not an earlier first entry of '{lb['text']}'"); continue
            if not lb.get("recall"):
                chain = sorted([x for x in labels if x.get("carry_of") == lb["carry_of"] and not x.get("recall") and x["t_in"] < lb["t_in"]] + [src], key=lambda x: x["t_in"])
                if abs(chain[-1]["t_out"] - lb["t_in"]) > 0.02:
                    f3.append(f"{lb['id']}: carried, but '{lb['text']}' was off from {chain[-1]['t_out']:.2f} s to {lb['t_in']:.2f} s")
            else:
                recalls.append(f"{lb['id']} '{lb['text']}' {lb['t_in']:.1f} s")
            continue
        said = lb.get("spoken") or lb.get("term") or lb["text"]   # the word the label lands on (overlay.py) — one matcher in both tools
        tw = onset(said, lb["t_in"])
        if tw is None:
            f7.append(f"{lb['id']}: term '{said}' never spoken")
            f3.append(f"{lb['id']}: no spoken onset for its term"); continue
        dl = lb["t_in"] - tw; deltas.append(abs(dl))
        if not ONSET[0] - 1e-6 <= dl <= ONSET[1] + 1e-6:
            f3.append(f"{lb['id']}: fade-in {dl:+.2f} s from the word (window {ONSET[0]}…+{ONSET[1]})")
            f7.append(f"{lb['id']}: term not spoken inside the MM3 window")
        if cues is not None:
            k = [i for i, c in enumerate(cues) if c["start"] - 0.05 <= tw <= c["end"] + 0.05]
            ctext = " ".join(cues[i]["text"] for i in range(max(0, min(k) - 1), min(len(cues), max(k) + 2))) if k else ""
            cw = [R.norm(w) for w in R.words_of(ctext)]; tt = [R.norm(w) for w in R.words_of(said)]
            if not any(cw[i:i + len(tt)] == tt for i in range(len(cw) - len(tt) + 1)):
                f7.append(f"{lb['id']}: term not in the captions at {tw:.2f} s")
    if want("MM3"):
        res["MM3"] = item(fails=f3, note=f"max |Δ| {max(deltas):.2f} s" if deltas else "no labels")
    if want("MM7"):
        allw = [w[0] for w in words]; unsaid = []
        for lb in labels:   # the label lands on one word (`spoken`); its whole GLOSSARY term should still be said somewhere in the cut
            tt = [R.norm(x) for x in R.words_of(lb.get("term") or lb["text"])]
            if not lb.get("carry_of") and tt and not any(allw[i:i + len(tt)] == tt for i in range(len(allw) - len(tt) + 1)) and f"'{lb.get('term')}'" not in " ".join(unsaid):
                unsaid.append(f"'{lb.get('term') or lb['text']}'")
        note = "; ".join(x for x in (("recall labels (shown by state, not spoken then — the learning designer rules each): " + "; ".join(recalls)) if recalls else "",
                                      ("terms on screen never said whole in this cut (label lands on a short form): " + ", ".join(unsaid)) if unsaid else "") if x)
        res["MM7"] = item(fails=f7 + ([] if cues is not None or not labels else ["no caption file: can't show each term reaches the captions"]),
                          human="pending" if recalls or unsaid else "na", note=note)
    # MM4
    if want("MM4"):
        lim = DWELL.get(cut, 1.5)
        f = []
        for lb, end in dwell_runs(labels):   # dwell over an unbroken stretch on screen (carries across a cut; back-to-back recalls)
            if end - lb["t_full"] < lim - 1e-6:
                f.append(f"{lb['id']}: dwell {end - lb['t_full']:.2f} s < {lim} s")
        res["MM4"] = item(fails=f)
    # MM5
    if want("MM5"):
        f = []
        if cut in LESSON_CUTS and (overlay or {}).get("burned_captions"):
            f.append("burned-in captions in a Lesson (VTT toggles only)")
        for s in (overlay or {}).get("strings", []):
            if s.get("kind") in EXEMPT_MM5 or nwords(s["text"]) < 4:
                continue
            said = " ".join(w[0] for w in words if s.get("t0", 0) - 2 <= w[1] <= s.get("t1", 1e9) + 2)
            if R.norm(s["text"]) and R.norm(s["text"]) in R.norm(said).replace(" ", ""):
                f.append(f"'{s['text']}' repeats the voice")
        res["MM5"] = item(fails=f, human="pending")
    # MM6
    if want("MM6"):
        f = []
        for kind in ("rings", "focus"):
            ev = sorted([(x["t0"], 1) for x in (overlay or {}).get(kind, [])] + [(x["t1"], -1) for x in (overlay or {}).get(kind, [])], key=lambda e: (e[0], e[1]))
            n = 0
            for t, s in ev:
                n += s
                if n > 1:
                    f.append(f"{n} {kind} at {t:.2f} s"); break
        res["MM6"] = item(fails=f, human="pending", note="clutter dimmed (ctx): human")
    # MM8
    if want("MM8"):
        f = []
        ideas = (script.get("ideas") or {}).get(cut, [])
        meas = {r["id"]: r for r in mix.get("ideas", [])}
        x = R.read_audio(mixwav) if mixwav and not preview and Path(mixwav).exists() else None
        if x is None and not preview:
            f.append(f"no final mix audio ({Path(mixwav).name if mixwav else '<cut>-mix.wav'}): quiet ±{QUIET} s not re-measured")
        if x is not None:
            fdb = R.frame_db(x); speech = float(np.percentile(fdb, 95)) if len(fdb) else 0
        mstart = {l["id"]: l["start"] for l in mix.get("lines", [])}
        reveals = []   # (Check line start, its reveal start): a Check line, then the next line = its reveal (spec 1: kind check → `…a`)
        for L, N in zip(lines, lines[1:]):
            if L.get("kind") == "check" and L["id"] in mstart and N["id"] in mstart:
                reveals.append((mstart[L["id"]], mstart[N["id"]]))
        t_prev = 0.0
        for k, I in enumerate(ideas):
            t_end = float(mix["dur_s"]) if k == len(ideas) - 1 else (meas.get(I["id"]) or {}).get("pause_at")
            if t_end is not None and not IDEA_LEN[0] - 1e-6 <= t_end - t_prev <= IDEA_LEN[1] + 1e-6:
                f.append(f"{I['id']}: {t_end - t_prev:.1f} s on the final timeline, outside {IDEA_LEN[0]:.0f}–{IDEA_LEN[1]:.0f} s")
            if t_end is not None:
                for c0, r0 in reveals:
                    if c0 <= t_end < r0 and k < len(ideas) - 1:
                        f.append(f"{I['id']}: break between a Check and its reveal")
                    if 0 <= t_end - r0 < REVEAL_GAP and k < len(ideas) - 1:
                        f.append(f"{I['id']}: break {t_end - r0:.1f} s after a Check's reveal (< {REVEAL_GAP:.0f} s)")
                t_prev = t_end
        for k, I in enumerate(ideas[:-1]):
            m = meas.get(I["id"])
            if not m or "pause_at" not in m:
                f.append(f"{I['id']}: no measured pause in the mix"); continue
            g0, g1 = m["gap"]; p = m["pause_at"]
            if g1 - g0 < BREAK_HOLD - 1e-6:
                f.append(f"{I['id']}: hold {g1 - g0:.2f} s < {BREAK_HOLD} s")
            if p - g0 < QUIET - 1e-6 or g1 - p < QUIET - 1e-6:
                f.append(f"{I['id']}: speech within {QUIET} s of the pause")
            if (m.get("room_tone_ms") or 0) < ROOM_MIN_MS:
                f.append(f"{I['id']}: room tone {m.get('room_tone_ms')} ms < {ROOM_MIN_MS}")
            if m.get("music_db") is not None and m["music_db"] < -90:
                f.append(f"{I['id']}: music drops out at the pause")
            if x is not None:
                a, b = int((p - QUIET) * 100), int((p + QUIET) * 100); w = fdb[max(0, a): b]
                if len(w) and (w.max() > speech - 20 or w.min() < -90):
                    f.append(f"{I['id']}: final mix not quiet room tone at {p:.2f} ±{QUIET} s (max {w.max():.0f} dBFS vs speech {speech:.0f})")
        for e in mix.get("errors", []):
            f.append(f"mix: {e}")
        if chapters is not None:
            cu = vtt_cues(chapters)
            if len(cu) != len(ideas):
                f.append(f"chapters.vtt has {len(cu)} cues for {len(ideas)} ideas")
            prev = 0.0
            for k, (c, I) in enumerate(zip(cu, ideas)):
                if c["text"] != I["title"]:
                    f.append(f"chapter '{c['text']}' ≠ idea title '{I['title']}'")
                if abs(c["start"] - prev) > 0.05:
                    f.append(f"{I['id']}: chapter starts {c['start']:.2f} s, not at {prev:.2f} s (contiguous from 0)")
                m = meas.get(I["id"], {})
                want = float(mix["dur_s"]) if k == len(ideas) - 1 else m.get("pause_at")
                if want is not None and abs(c["end"] - want) > 0.05:
                    f.append(f"{I['id']}: chapter ends {c['end']:.2f} s, measured {want:.2f} s (D-108 d)")
                prev = c["end"]
        elif ideas:
            f.append("no chapters.vtt")
        for part in ((script.get("primer") or {}).get(cut) or {}).get("parts", []):
            lb = [l for l in labels if R.norm(l.get("term") or l["text"]) == R.norm(part["term"])]
            ok = False
            for l in lb:
                tw = onset(part["term"], l["t_in"])
                ok = ok or (tw is not None and ONSET[0] - 1e-6 <= l["t_in"] - tw <= ONSET[1] + 1e-6)
            if not ok:
                f.append(f"primer part '{part['term']}' not labelled + named inside the MM3 window")
        res["MM8"] = item(fails=f, human="pending", note="human: listen (music ducked or sustained, never a cadence); break placement per §6b.1"
                          + ("; --preview: final-mix quiet re-measure skipped" if preview else ""))
    # pace
    pf, pw = [], []
    for lid in starts:
        ws = [w for w in words if w[3] == lid]
        L = byid.get(lid, {})
        if len(ws) < 2:
            continue
        nw = sum(max(1, len(R.words_of(w[0]))) for w in ws)   # an aligner token holding two words counts as two
        wpm = round(nw * 60 / max(0.1, ws[-1][2] - ws[0][1]))
        if (L.get("new") or L.get("kind") == "primer") and wpm > TERM_WPM:
            pf.append(f"{lid}: {wpm:.0f} wpm on a term line > {TERM_WPM}")
        elif not WPM_RANGE[0] <= wpm <= WPM_RANGE[1]:
            pw.append(f"{lid}: {wpm:.0f} wpm outside {WPM_RANGE[0]}–{WPM_RANGE[1]} (H6)")
    res["pace"] = item(fails=pf, human="pending" if pw else "na", note="; ".join(pw[:8]) + (f" (+{len(pw) - 8} more)" if len(pw) > 8 else ""))
    # frames + loudness
    if video and not preview:
        p = R.probe(video); f = []
        if abs(p["duration"] - float(mix.get("dur_s", p["duration"]))) > DUR_TOL:
            f.append(f"video {p['duration']:.2f} s vs mix {mix.get('dur_s')} s")
        sx, sy = p["width"] / W, p["height"] / H
        if abs(sx - sy) > 0.01:
            f.append(f"video {p['width']}×{p['height']} not the overlay's aspect {W}×{H}")
        for lb in labels:
            if lb["t_in"] < 0.4 or lb.get("carry_of"):   # a carried label is already on screen before its entry starts
                continue
            b = [int(lb["box"][0] * sx), int(lb["box"][1] * sy), int(lb["box"][2] * sx), int(lb["box"][3] * sy)]
            on = R.grab_frame(video, (lb["t_full"] + lb["t_out"]) / 2).astype(float)[b[1]:b[3], b[0]:b[2]]
            off = R.grab_frame(video, lb["t_in"] - 0.35).astype(float)[b[1]:b[3], b[0]:b[2]]
            dd = float(abs(on - off).mean()) if on.size else 0
            if dd < FRAME_DIFF:
                f.append(f"{lb['id']}: no label visible in its box (mean |Δ| {dd:.1f})")
        res["frames"] = item(fails=f, note=f"{p['width']}×{p['height']} @ {p['fps']} fps, {p['duration']:.2f} s")
        if p["audio"]:
            m = R.loud_measure(video); L = {"I": float(m["input_i"]), "TP": float(m["input_tp"])}
            res["loudness"] = item(fails=[] if R.loud_ok(L) else [f"{L} misses −14 ±0.5 LUFS / TP ≤ −1 dBTP"], note=json.dumps(L))
        else:
            res["loudness"] = item(fails=["video has no audio"])
    else:
        res["frames"] = item(auto="na", note="--preview or no video"); res["loudness"] = item(auto="na", note="--preview or no video")
    ok = all(v["auto"] != "fail" for v in res.values())
    why = ([f"--only {','.join(sorted(only))}"] if only else []) + (["--preview"] if preview else []) + ([] if video else ["no video"]) \
        + [f"{k} not run" for k in ("MM1", "MM2", "MM3", "MM4", "MM5", "MM6", "MM7", "MM8", "pace", "frames", "loudness") if k not in res or res[k]["auto"] == "na" and k in ("frames", "loudness")]
    return {"items": res, "ok": ok, "complete": not why, "incomplete": why, "ran": time.strftime("%Y-%m-%d %H:%M"), "tool": f"tools/episode/render_check.py @ {R.git_sha()}", "cut": cut,
            "video": Path(video).name if video else None, "video_sha256": R.sha256(video) if video and Path(video).exists() else None,
            "pending": sorted(k for k, v in res.items() if v["human"] == "pending")}


def version_match(man, mdir, read, video):
    """The check must be of the version that ships (G-Eng r2): the video is that version's master or a rendition, and every
    input read here still has the sha256 the manifest recorded when the version was built."""
    f = []
    if video and Path(video).exists():
        shas = {(man.get("master") or {}).get("sha256")} | {r.get("sha256") for r in man.get("renditions", [])}
        if R.sha256(video) not in shas:
            f.append(f"{Path(video).name} is not this version's master or a rendition (sha256 differs)")
    rec = {Path(k).name: v for k, v in (man.get("inputs") or {}).items()}
    for p in read:
        if p and Path(p).exists() and Path(p).name in rec and R.sha256(p) != rec[Path(p).name]:
            f.append(f"{Path(p).name} changed since {man.get('cut')} v{man.get('version')} was built — check that version's inputs or build a new version")
    return f


def carry_signoff(new, old):
    """Keep a human verdict only while the video and that item's auto result are unchanged (H2: a changed render is re-signed)."""
    if not old or old.get("video_sha256") != new.get("video_sha256"):
        return new
    for k, v in new["items"].items():
        o = old.get("items", {}).get(k, {})
        if o.get("human") in ("pass", "fail") and o.get("auto") == v["auto"] and o.get("fails") == v["fails"]:
            v.update(human=o["human"], signed_by=o.get("signed_by"), signed_at=o.get("signed_at"))
    new["pending"] = sorted(k for k, v in new["items"].items() if v["human"] == "pending")
    return new


def sign(rc, who, verdicts):
    """The learning designer's sign-off: {item: pass|fail} → human, signed_by, signed_at (playbook §2: pass/fail + timestamp)."""
    errs = []
    for k, v in verdicts.items():
        it = rc["items"].get(k)
        if not it or it["human"] == "na":
            errs.append(f"{k}: no human part to sign"); continue
        if v not in ("pass", "fail"):
            errs.append(f"{k}: verdict must be pass or fail"); continue
        it.update(human=v, signed_by=who, signed_at=time.strftime("%Y-%m-%d %H:%M"))
    rc["pending"] = sorted(k for k, v in rc["items"].items() if v["human"] == "pending")
    rc["signed_off"] = signed_off(rc)
    return errs


def signed_off(rc):
    """Publishable only after a full run (every item, real video, frames + loudness measured — no --only/--preview), all auto
    items green, every human item signed, none failed (G-Learn r2)."""
    return bool(rc.get("complete")) and rc["ok"] and not rc["pending"] and all(v["human"] != "fail" for v in rc["items"].values())


def report(r):
    for k, v in r["items"].items():
        print(f"{k:9} auto {v['auto']:4}  human {v['human']:7}  {v['note']}")
        for x in v["fails"]:
            print("          FAIL", x)
    print("render_check:", "PASS (auto)" if r["ok"] else "FAIL", "— human items wait for the learning designer's sign-off")


def make_fixture_media(d, fx):
    """Synthetic picture + mix for the fixture (generated, never committed): grey frame, a white box per label while it is on."""
    import subprocess
    ov, tim, mix = fx["overlay"], fx["timings"], fx["mix"]; W, H = ov["size"]; dur = mix["dur_s"]
    starts = {l["id"]: l["start"] for l in mix["lines"]}
    spec = [[starts[lid] + a, starts[lid] + b, 300] for lid, L in tim["lines"].items() for _, a, b in L["w"]]
    import numpy as np
    x = R.tone_words(spec, noise_db=-120)
    n = int(dur * R.SR); x = np.pad(x, (0, max(0, n - len(x))))[:n]
    from mix import pink
    x = x + pink(n, -55)
    R.write_wav(d / "pre.wav", x); R.loud_norm(d / "pre.wav", d / "lesson-mix.wav")
    boxes = ",".join(f"drawbox=x={l['box'][0]}:y={l['box'][1]}:w={l['box'][2] - l['box'][0]}:h={l['box'][3] - l['box'][1]}:color=white:t=fill:enable='between(t,{l['t_in']},{l['t_out']})'"
                     for l in ov["labels"])
    subprocess.run(R.FF + ["-y", "-f", "lavfi", "-i", f"color=gray:s={W}x{H}:r={ov['fps']}:d={dur}", "-i", str(d / "lesson-mix.wav"), "-vf", boxes,
                           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-t", str(dur), str(d / "lesson.mp4")], check=True)
    ideas = fx["script"]["ideas"]["lesson"]; me = {r["id"]: r for r in mix["ideas"]}; t0 = 0.0; ch = "WEBVTT\n\n"
    for I in ideas:
        t1 = me[I["id"]].get("pause_at", dur); ch += f"{I['id']}\n{R.vtt_ts(t0)} --> {R.vtt_ts(t1)}\n{I['title']}\n\n"; t0 = t1
    cap = "WEBVTT\n\n" + "".join(f"{R.vtt_ts(starts[lid] + L['w'][0][1])} --> {R.vtt_ts(starts[lid] + L['w'][-1][2])}\n"
                                 f"{' '.join(w for w, _, _ in L['w'])}\n\n" for lid, L in tim["lines"].items())
    return ch, cap


def selftest():
    import copy, subprocess
    T = R.Selftest("render_check"); d = T.tmp; FX = R.FIX / "render_check"
    fx = {k: R.jload(FX / f"{k}.json") for k in ("script", "timings", "mix", "overlay")}
    ch, cap = make_fixture_media(d, fx)
    subprocess.run(R.FF + ["-y", "-i", str(d / "lesson.mp4"), "-af", "volume=-20dB", "-c:v", "copy", "-c:a", "aac", str(d / "quiet.mp4")], check=True)
    run = lambda f, cut="lesson", **kw: check(cut, f["script"], f["overlay"], f["timings"], f["mix"], d / "lesson-mix.wav", kw.get("video", d / "lesson.mp4"),
                                              kw.get("chapters", ch), kw.get("captions", cap), None, None, kw.get("preview", False))
    fails = lambda rr: {k: v["fails"] for k, v in rr["items"].items() if v["fails"]}
    r = run(fx)
    T.check("clean fixture: every auto item passes", r["ok"], fails(r))
    T.check("human items stay pending (signed by the learning designer, not the tool)",
            all(r["items"][k]["human"] == "pending" for k in ("MM2", "MM5", "MM6", "MM8")) and r["pending"] == ["MM2", "MM5", "MM6", "MM8"], r["pending"])

    def mut(name, fn, key, msg, cut="lesson", **kw):
        f = copy.deepcopy(fx); fn(f); kw.setdefault("preview", key not in ("frames", "loudness"))   # preview = skip media reads where the item doesn't need them
        rr = run(f, cut, **kw)
        hit = any(msg in x for x in rr["items"][key]["fails"])
        T.check(f"{name} → {key} fails ('{msg}')", rr["items"][key]["auto"] == "fail" and hit, fails(rr))
    L0 = lambda f: f["overlay"]["labels"][0]; L1 = lambda f: f["overlay"]["labels"][1]
    mut("4-word label", lambda f: L1(f).update(text="The node sits here"), "MM1", "> 3 words")
    carry = lambda f, **kw: f["overlay"]["labels"].append(dict(L1(f), id="lb9", shot="S04", t_in=L1(f)["t_out"], t_full=L1(f)["t_out"], t_out=L1(f)["t_out"] + 0.5, carry_of="lb2", **kw))  # noqa: E731
    mut("carry_of pointing to another text", lambda f: carry(f, text="Notochord"), "MM3", "not an earlier first entry")
    mut("carry_of that is not contiguous", lambda f: (carry(f), L1(f).update(t_out=L1(f)["t_out"] - 0.8)), "MM3", "was off from")
    mut("recall shorter than the dwell", lambda f: carry(f, recall=True), "MM4", "lb9: dwell")
    f9 = copy.deepcopy(fx); carry(f9); L1(f9).update(t_out=L1(f9)["t_in"] + 0.9); f9["overlay"]["labels"][-1].update(t_in=L1(f9)["t_out"], t_full=L1(f9)["t_out"], t_out=L1(f9)["t_out"] + 1.5)
    r9 = run(f9, "lesson", preview=True)
    T.check("a label carried across a cut: dwell counted over the chain, no onset check on the carry", r9["items"]["MM4"]["auto"] == "pass" and not any("lb9" in x for x in r9["items"]["MM3"]["fails"]), fails(r9))
    f7 = copy.deepcopy(fx); carry(f7, recall=True); x7 = f7["overlay"]["labels"][-1]; f7["overlay"]["labels"].append(dict(x7, id="lb10", t_in=x7["t_out"], t_full=x7["t_out"], t_out=x7["t_out"] + 1.2))
    T.check("back-to-back recalls: dwell counted over the run (0.5 s + 1.2 s)", run(f7, "lesson", preview=True)["items"]["MM4"]["auto"] == "pass", fails(run(f7, "lesson", preview=True)))
    f8 = copy.deepcopy(fx); carry(f8, recall=True); f8["overlay"]["labels"][-1]["t_out"] += 1.5; r8 = run(f8, "lesson", preview=True)
    T.check("a recall is listed for the learning designer (MM7 human pending)", r8["items"]["MM7"]["human"] == "pending" and "lb9" in r8["items"]["MM7"]["note"], r8["items"]["MM7"])
    r7 = run(dict(fx, overlay=dict(fx["overlay"], labels=[dict(L1(fx), term="primitive node", spoken="node")])), "lesson", preview=True)
    T.check("a term never said whole in the cut → MM7 human pending with a note", r7["items"]["MM7"]["human"] == "pending" and "primitive node" in r7["items"]["MM7"]["note"], r7["items"]["MM7"])
    T.check("label onset uses the word it lands on (spoken), not the whole term", not any("lb2" in x for x in run(dict(fx, overlay=dict(fx["overlay"], labels=[dict(L1(fx), term="primitive node", spoken="node")])), "lesson", preview=True)["items"]["MM3"]["fails"]))
    mut("5-word legend string", lambda f: f["overlay"]["strings"].append({"text": "one two three four five", "kind": "legend", "t0": 0, "t1": 1}), "MM1", "5 words > 4")
    mut("5-word stamp (not exempt)", lambda f: f["overlay"]["strings"].append({"text": "day 17 about 1.5 mm", "kind": "stamp", "t0": 0, "t1": 1}), "MM1", "stamp")
    mut("label 60 px from its dot", lambda f: L0(f).update(box=[245, 165, 360, 195]), "MM2", "from its dot")
    mut("label on the subject (Lesson)", lambda f: L0(f).update(box=[150, 165, 265, 195]), "MM2", "on the subject")
    mut("dot off its structure", lambda f: L0(f).update(dot=[200, 100], box=[215, 85, 330, 115], leader=[[200, 100], [215, 100]]), "MM2", "dot outside")
    mut("two labels overlap (dots moved with them)", lambda f: L1(f).update(t_in=1.0, t_full=1.3, dot=[230, 210], box=[240, 190, 300, 220], subject=[200, 200, 235, 240]), "MM2", "boxes overlap")
    mut("leaders cross", lambda f: L1(f).update(t_in=1.0, t_full=1.3, dot=[230, 130], box=[240, 115, 300, 145], subject=[200, 120, 235, 140],
                                                leader=[[230, 130], [230, 160], [170, 160]]) or L0(f).update(leader=[[180, 180], [180, 150], [195, 150]]), "MM2", "leaders cross")
    mut("leader through another label's box", lambda f: L1(f).update(t_in=1.0, t_full=1.3, dot=[330, 250], box=[340, 235, 400, 265], subject=[300, 240, 335, 270],
                                                                     leader=[[330, 250], [250, 180], [340, 250]]), "MM2", "crosses label")
    mut("fade-in 0.7 s late", lambda f: L0(f).update(t_in=1.4), "MM3", "fade-in +0.70")
    mut("fade-in 0.5 s early", lambda f: L1(f).update(t_in=23.8), "MM3", "fade-in -0.50")
    mut("label term never spoken (MM3)", lambda f: L1(f).update(text="Notochord", term="notochord"), "MM3", "no spoken onset")
    for dl, nm in ((-0.3, "−0.3"), (0.5, "+0.5")):
        f = copy.deepcopy(fx); L0(f).update(t_in=0.7 + dl, t_full=max(1.1, 0.7 + dl + 0.3)); rr = run(f)
        T.check(f"window edge {nm} s passes (inclusive)", rr["items"]["MM3"]["auto"] == "pass", fails(rr))
    mut("dwell 1.2 s", lambda f: L0(f).update(t_out=2.3), "MM4", "dwell 1.20")
    mut("burned captions in a Lesson", lambda f: f["overlay"].update(burned_captions=True), "MM5", "burned-in")
    mut("on-screen sentence repeats the voice", lambda f: f["overlay"]["strings"].append({"text": "Meet the germ layers", "kind": "other", "t0": 0.5, "t1": 2.5}), "MM5", "repeats the voice")
    mut("two accent rings at once", lambda f: f["overlay"]["rings"].append({"t0": 25.0, "t1": 25.5}), "MM6", "2 rings")
    mut("two moving focuses at once", lambda f: f["overlay"]["focus"].extend([{"t0": 1, "t1": 3}, {"t0": 2, "t1": 4}]), "MM6", "2 focus")
    mut("label term never spoken (MM7)", lambda f: L1(f).update(text="Notochord", term="notochord"), "MM7", "never spoken")
    mut("term missing from the captions", lambda f: None, "MM7", "not in the captions", captions=cap.replace("node", "nodes"))
    mut("idea hold 1.2 s", lambda f: f["mix"]["ideas"][0].update(gap=[22.9, 24.1]), "MM8", "hold 1.20")
    mut("room tone 200 ms", lambda f: f["mix"]["ideas"][0].update(room_tone_ms=200), "MM8", "room tone 200")
    mut("chapter ends at _break, not the measured pause", lambda f: None, "MM8", "measured 23.80", chapters=ch.replace("00:00:23.800", "00:00:23.600"))
    mut("chapter cue starts late", lambda f: None, "MM8", "not at 23.80", chapters=ch.replace("00:00:23.800 --> 00:00:46", "00:00:24.500 --> 00:00:46"))
    mut("last chapter ends before the mix", lambda f: None, "MM8", "measured 46.00", chapters=ch.replace("--> 00:00:46.000", "--> 00:00:40.000"))
    mut("idea over 60 s on the final timeline", lambda f: f["mix"].update(dur_s=90.0), "MM8", "outside 20–60 s")
    mut("break 5 s after a Check's reveal", lambda f: f["script"]["scripts"]["lesson"].insert(0, {"id": "L0", "text": "x", "kind": "check"}) or
        f["script"]["scripts"]["lesson"].insert(1, {"id": "L0a", "text": "x"}) or f["mix"]["lines"].extend([{"id": "L0", "start": 0.0}, {"id": "L0a", "start": 18.8}]), "MM8", "after a Check's reveal")
    mut("primer part not labelled", lambda f: L0(f).update(primer=False, term="layers", text="Layers"), "MM8", "primer part")
    mut("term line at 180 wpm", lambda f: f["timings"]["lines"]["L1"].update(w=[["Meet", 0.2, 0.4], ["the", 0.4, 0.5], ["germ", 0.5, 0.7], ["layers", 0.7, 1.0], ["now", 1.0, 1.85]]), "pace", "term line")
    f = copy.deepcopy(fx); f["timings"]["lines"]["L2"]["w"] = [["The", 0.1, 0.3], ["node", 0.3, 0.6], ["sits", 0.6, 0.9], ["here", 0.9, 1.4]]; rr = run(f)
    T.check("non-term line at 185 wpm → pace auto pass, human pending (H6 ruling)", rr["items"]["pace"]["auto"] == "pass" and rr["items"]["pace"]["human"] == "pending", rr["items"]["pace"])
    mut("overlay claims a label the picture lacks", lambda f: f["overlay"]["labels"].append(dict(L1(f), id="lb3", box=[500, 250, 560, 280], leader=[[540, 240], [540, 250]], dot=[540, 240], subject=[520, 230, 560, 245])), "frames", "no label visible")
    mut("mix 1 s longer than the picture", lambda f: f["mix"].update(dur_s=47.0), "frames", "vs mix")
    mut("audio 20 dB too quiet", lambda f: None, "loudness", "misses", video=d / "quiet.mp4")
    # Short: dwell 1.0 s, burned captions allowed, no off-subject rule, no ideas/chapters
    fs = copy.deepcopy(fx); fs["script"]["scripts"]["short"] = fs["script"]["scripts"].pop("lesson"); fs["script"]["ideas"] = {}; fs["script"]["primer"] = {}
    fs["overlay"].update(burned_captions=True); L0(fs).update(t_out=2.2, box=[150, 165, 265, 195])
    rr = run(fs, "short", chapters=None)
    T.check("Short: dwell 1.1 s, burned captions, label on the subject → pass", all(rr["items"][k]["auto"] == "pass" for k in ("MM2", "MM4", "MM5", "MM8")), fails(rr))
    L0(fs).update(t_out=2.0); rr = run(fs, "short", chapters=None)
    T.check("Short: dwell 0.9 s → MM4 fails", rr["items"]["MM4"]["auto"] == "fail", fails(rr))
    # sign-off + carry-over
    rc = run(fx); e = sign(rc, "Learning designer", {"MM2": "pass", "MM5": "pass", "MM6": "pass"})
    T.check("sign: partial sign-off leaves MM8 pending, not signed off", not e and rc["pending"] == ["MM8"] and not rc["signed_off"] and rc["items"]["MM2"]["signed_by"] == "Learning designer", rc["pending"])
    T.check("sign: an auto-only item can't be signed", sign(rc, "x", {"MM3": "pass"}))
    sign(rc, "Learning designer", {"MM8": "pass"})
    T.check("sign: all human items pass → signed_off", rc["signed_off"] is True)
    again = carry_signoff(run(fx), rc)
    T.check("re-check, same video: sign-offs kept", again["pending"] == [] and again["items"]["MM8"]["human"] == "pass", again["pending"])
    other = run(fx); other["video_sha256"] = "x"; other = carry_signoff(other, rc)
    T.check("re-check, new video: sign-offs dropped", other["pending"] == ["MM2", "MM5", "MM6", "MM8"], other["pending"])
    # CLI: dry run, write, sign, published guard
    for k, v in fx.items():
        R.jsave(d / f"{k}.json", v)
    (d / "lesson.chapters.vtt").write_text(ch, encoding="utf-8"); (d / "lesson.vtt").write_text(cap, encoding="utf-8")
    R.jsave(d / "lesson-mix.json", fx["mix"]); R.jsave(d / "m.json", {"cut": "lesson", "version": "01", "published": False, "renditions": [],
                           "master": {"file": "lesson.mp4", "sha256": R.sha256(d / "lesson.mp4")}, "inputs": {}})
    base = [sys.executable, __file__, "--cut", "lesson", "--render", str(d), "--video", str(d / "lesson.mp4"), "--script", str(d / "script.json"),
            "--manifest", str(d / "m.json"), "--captions", str(d / "lesson.vtt")]
    r1 = subprocess.run(base + ["--dry-run"], capture_output=True, text=True)
    T.check("cli --dry-run: passes, manifest untouched", r1.returncode == 0 and R.jload(d / "m.json").get("render_check") is None, r1.stdout[-400:] + r1.stderr[-400:])
    r2 = subprocess.run(base, capture_output=True, text=True)
    T.check("cli writes render_check into the manifest", r2.returncode == 0 and (R.jload(d / "m.json").get("render_check") or {}).get("ok") is True, r2.stdout[-400:] + r2.stderr[-400:])
    r4 = subprocess.run([sys.executable, __file__, "--manifest", str(d / "m.json"), "--sign", "Learning designer", "--verdict", "MM2=pass,MM5=pass,MM6=pass,MM8=pass"],
                        capture_output=True, text=True)
    T.check("cli --sign records the verdicts", r4.returncode == 0 and R.jload(d / "m.json")["render_check"].get("signed_off") is True, r4.stdout[-300:] + r4.stderr[-300:])
    import publish_copy
    m = R.jload(d / "m.json"); m.update(master={"file": "lesson.mp4", "sha256": R.sha256(d / "lesson.mp4")}, renditions=[]); R.jsave(d / "m.json", m)
    rp = publish_copy.run(d / "m.json", d / "F")
    T.check("end to end: check → --sign → publish_copy accepts and publishes", not rp["errors"] and R.jload(d / "m.json")["published"] is True, rp["errors"])
    T.check("missing overlay.json → inputs fail", not run(dict(fx, overlay={}), preview=True)["ok"])
    man_v = {"cut": "lesson", "version": "01", "master": {"sha256": R.sha256(d / "lesson.mp4")}, "renditions": [], "inputs": {"x/overlay.json": R.sha256(d / "overlay.json")}}
    T.check("version match: same video + inputs → ok", version_match(man_v, d, [d / "overlay.json"], d / "lesson.mp4") == [])
    man_v["inputs"]["x/overlay.json"] = "0" * 64; man_v["master"]["sha256"] = "1" * 64
    vm = version_match(man_v, d, [d / "overlay.json"], d / "lesson.mp4")
    T.check("version match: other video or a changed input → named", len(vm) == 2 and "not this version" in vm[0] and "changed since" in vm[1], vm)
    rp_ = run(fx, preview=True); sign(rp_, "LD", {k: "pass" for k in rp_["pending"]})
    T.check("--preview / --only result can't be signed off, even with every human item signed", not rp_["complete"] and not rp_["signed_off"], rp_.get("incomplete"))
    r3 = subprocess.run(base, capture_output=True, text=True)
    T.check("a published manifest is never rewritten (H7)", r3.returncode != 0 and "published" in (r3.stdout + r3.stderr), r3.stdout[-300:])
    T.done()


def main():
    ap = R.common_args(__doc__, "items: MM1,…,MM8")
    for f in ("--cut", "--render", "--video", "--manifest", "--mix", "--timings", "--overlay", "--chapters", "--captions"):
        ap.add_argument(f)
    ap.add_argument("--episode", help="default: the manifest's, else S1E01"); ap.add_argument("--script"); ap.add_argument("--shots")
    ap.add_argument("--sign", help="learning designer's name (records --verdict into the manifest)"); ap.add_argument("--verdict", help="MM2=pass,MM8=fail,…")
    a = ap.parse_args(); R.set_debug(a)
    if a.selftest:
        return selftest()
    if a.sign:
        if not a.manifest or not a.verdict:
            ap.error("--sign needs --manifest and --verdict")
        man = R.jload(a.manifest)
        if man.get("published"):
            raise SystemExit(f"{a.manifest} is published: never rewritten (H7)")
        rc = man.get("render_check")
        if not rc:
            raise SystemExit("no render_check in the manifest: run the check first")
        errs = sign(rc, a.sign, dict(x.split("=", 1) for x in a.verdict.split(",")))
        for e in errs:
            print("ERROR", e)
        print(f"signed by {a.sign}: pending {rc['pending']} · signed_off {rc['signed_off']}")
        if not a.dry_run and not errs:
            R.jsave(a.manifest, man)
        sys.exit(1 if errs else 0)
    if not a.cut or not a.render:
        ap.error("--cut and --render are required")
    rd = Path(a.render); cut = a.cut
    man = R.jload(a.manifest) if a.manifest else None
    if man and man.get("published"):
        raise SystemExit(f"{a.manifest} is published: never rewritten (H7) — check a new version")
    named = (man or {}).get("episode")
    if named and a.episode and named != a.episode:
        ap.error(f"the manifest is for {named}, not {a.episode}")
    home = EPISODES / (a.episode or named or "S1E01"); a.script, a.shots = a.script or str(home / "script.json"), a.shots or str(home / "shots.json")
    video = a.video or (man and man.get("renditions") and str(Path(a.manifest).parent / man["renditions"][0]["file"]))
    rd_ = lambda opt, name: Path(opt) if opt else rd / name
    rt = lambda p: p.read_text(encoding="utf-8") if p.exists() else None
    sf = (man or {}).get("side_files", {}); mdir = Path(a.manifest).parent if a.manifest else rd
    ver_ = lambda key, opt, name: Path(opt) if opt else (mdir / sf[key]["file"] if key in sf else rd / name)   # the version's own copy ships
    reads = [rd_(a.overlay, "overlay.json"), rd_(a.timings, "timings.json"), rd_(a.mix, f"{cut}-mix.json"), rd / f"{cut}-mix.wav"]
    r = check(cut, R.jload(a.script), R.jload(reads[0], {}), R.jload(reads[1], {}), R.jload(reads[2], {}), reads[3], video,
              rt(ver_("chapters.vtt", a.chapters, f"{cut}.chapters.vtt")), rt(ver_("vtt", a.captions, f"{cut}.vtt")), R.jload(a.shots, {}), R.only_set(a), a.preview)
    if man is not None:
        vm = version_match(man, mdir, reads, video)
        if vm:
            r["items"]["inputs"]["fails"] += vm; r["items"]["inputs"]["auto"] = "fail"; r["ok"] = False
    report(r)
    if man is not None and not a.dry_run:
        r = carry_signoff(r, man.get("render_check")); r["signed_off"] = signed_off(r)
        if not r["complete"]:
            print("partial check (" + "; ".join(r["incomplete"]) + "): recorded, but it can't be signed off — run the full check")
        man["render_check"] = r; R.jsave(a.manifest, man); print("→", a.manifest, "· pending sign-off:", r["pending"])
    sys.exit(0 if r["ok"] else 1)


if __name__ == "__main__":
    main()
