#!/usr/bin/env python3
"""Play-file packer (L3, D-127 b; docs/episode-spec.md §6): turns one PUBLISHED render version into the small text files the app plays from.
The render folder is outside the repo (RULES I8 (2)) and the app can't read it, so this reads a cut's manifest + the files it names and writes,
into `content/E/episodes/<ep>/play/`:
  <cut>-v<NN>.json           ideas (pause_at from the MEASURED mix, never `_break`, D-108 d), primer, in-video Checks (+ the tap region box),
                             transcript lines, label terms by time, the video's host tag + file + sha256 + bytes per rung, manifest sha
  <cut>-v<NN>.vtt            captions (Lessons; a Short's are burned in, so no VTT is laid over it) — our own words only (G1)
  <cut>-v<NN>.chapters.vtt   one cue per idea (Lessons)
  index.json                 cut → newest play file (add / replace that cut only)
It never writes to the render folder and never uploads: it prints the GitHub Release command for the owner's go-ahead (L3.q1, D-127 a).

Refuses (exit 1, nothing written): a manifest with errors, not signed off (render_check.signed_off) or not published; an input, video or side file
whose sha256 is not the manifest's; a `pause_at` with a word within PAUSE_GAP s (the word after may be timed WORD_TOL early, as mix.py);
chapters ≠ ideas; a Check with no measured line or (spatial) neither a label box for its region nor
layer points in the shot's anchors.json (labels off during the tap); a play file of that version that already differs (H7).

Usage: python tools/episode/play_pack.py --manifest <render>/publish/manifest-short-v01.json [--render <render>] [--episode S1E03 (default: the manifest's)] [--out content/E/episodes/<ep>/play]
         [--dry-run] [--debug] [--preview (print the play file, write nothing)] [--only ideas,checks,lines (report only)]
       python tools/episode/play_pack.py --fixture [--episode S1E03] [--cut lesson|general|short]   testing-only fixtures from script.json (`_break`, fake media
         clock) → tools/layout-check/fixtures/play-<ep>-<cut>.json — the player's ?test=1&fixture=player (never shown as real)
       python tools/episode/play_pack.py --selftest
EDIT: PAUSE_GAP, WORD_TOL, CHECK_PAD, HOST below; the host base URL the app uses is CONFIG.player.host (src/js/02-config.js)."""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rtools as R

PAUSE_GAP = 0.3     # EDIT: no word within this of a pause point (s; D-107)
WORD_TOL = 0.1      # EDIT: the word after a break may be timed this early (= mix.py WORD_TOL, the C4 drift limit)
CHECK_PAD = 0.3     # EDIT: an in-video Check pauses this long after the Check line's last word
HOST = "github-release"   # EDIT (D-127 a): where the video lives; tag media-<ep>-<cut>-v<NN>, one 720p rendition per cut
EP = "S1E01"          # the default; --episode, or the episode the manifest names
TAP_MIN_GAP = 0.02   # EDIT: two layers closer than this (share of the frame height) can't be told apart by a tap
TAP_SLACK = 0.25   # EDIT: the layers curve but the areas are flat: a wrong layer's area stops this share of the gap short of the border with the right one; a tap in that strip is not an answer (G-Learn)
FIX_REGION = [0.44, 0.44, 0.62, 0.60]   # EDIT: fixture only — a made-up tap box for the spatial Check (there is no Lesson overlay yet)


def vtt_cues(text):
    """[(id, t0, t1, text)] from a WebVTT string."""
    out, blk = [], [b for b in re.split(r"\n\s*\n", text.replace("\r", "")) if b.strip() and not b.startswith("WEBVTT")]
    ts = lambda s: sum(float(x) * m for x, m in zip(reversed(s.strip().split(":")), (1, 60, 3600)))
    for b in blk:
        ls = b.strip().split("\n"); i = next((k for k, l in enumerate(ls) if "-->" in l), None)
        if i is None:
            continue
        a, z = ls[i].split("-->"); out.append((ls[i - 1].strip() if i else "", ts(a), ts(z.split()[0]), "\n".join(ls[i + 1:])))
    return out


def question_of(tl):
    """The cold open's question sentence (the panel's episode question)."""
    q = next((L["text"] for L in tl if L.get("kind") == "question"), tl[0]["text"] if tl else "")
    parts = [p.strip() for p in re.split(r"(?<=[.?!])\s+", q) if p.strip()]
    return next((p for p in reversed(parts) if p.endswith("?")), q)


def layer_region(c, t, overlay, slog, anchors_of):
    """Tap areas for a spatial Check whose labels are off at the pause (the label would give the answer away): one band per answer option, from the
    points the shot's own renderer wrote (frames/<shot>/anchors.json, 0–1 of the frame). A layer's anchor name = the one its label uses elsewhere in
    the cut (overlay.json). Bands meet halfway between neighbours, the outer two reach one full gap out; the sides are the subject's box. A wrong layer
    next to the right one stops TAP_SLACK of the gap short of the border: the strip between them is no answer.
    → (region, None) or (None, why not)."""
    if not slog:
        return None, "shots-log.json is missing or changed since the version was built"
    fps, t0, sid = (slog or {}).get("fps") or 30, 0.0, None
    for s in (slog or {}).get("shots", []):
        n = s.get("frame_count") or (s["frames"][1] - s["frames"][0] + 1)
        if t0 <= t < t0 + n / fps:
            sid = s["id"]; break
        t0 += n / fps
    an = (anchors_of(sid) if sid and anchors_of else None) or {}
    fr = (an.get("frames") or {}).get(str(int((t - t0) * fps + 1e-6) + 1))
    if not fr or not fr.get("bbox"):
        return None, f"no anchors.json frame for shot {sid} at {t} s"
    pts = []
    for i, o in enumerate(c.get("options") or []):
        names = [l["anchor"] for l in (overlay or {}).get("labels", []) if (l.get("term") or "").lower() == o.lower() and l.get("anchor") in fr["anchors"]]
        if not names:
            return None, f"option '{o}' has no labelled anchor in shot {sid}"
        pts.append((fr["anchors"][names[0]][1], i, o.lower()))
    pts.sort(); gaps = [b[0] - a[0] for a, b in zip(pts, pts[1:])]
    if not gaps or min(gaps) < TAP_MIN_GAP:
        return None, f"layers too close to tap apart in shot {sid}"
    cuts = [pts[0][0] - gaps[0], *[(a[0] + b[0]) / 2 for a, b in zip(pts, pts[1:])], pts[-1][0] + gaps[-1]]
    x0, x1 = fr["bbox"][0], fr["bbox"][2]
    right = next((k for k, p in enumerate(pts) if p[2] == c.get("region")), None)
    layers = []
    for k, (_, i, o) in enumerate(pts):
        top, bot = cuts[k], cuts[k + 1]
        if right is not None and k == right - 1:
            bot -= TAP_SLACK * gaps[k]
        elif right is not None and k == right + 1:
            top += TAP_SLACK * gaps[k - 1]
        layers.append({"option": i, "term": o, "box": [round(v, 4) for v in (x0, max(0, top), x1, min(1, bot))]})
    hit = next((l for l in layers if l["term"] == c.get("region")), None)
    return ({"term": c.get("region"), "box": hit["box"], "label": None, "layers": layers, "shot": sid, **({"anchors_sha": an["_sha"]} if an.get("_sha") else {})}, None) if hit else (None, f"no option names '{c.get('region')}'")


def pack(script, vchecks, man, mix, timings, overlay, chapters_vtt, cut=None, ideas_fix=None, slog=None, anchors_of=None):
    """Pure: build the play dict from parsed inputs → (play, errors[]). man=None + mix=None = fixture mode (script `_start`/`_break`)."""
    errs = []
    fixture = man is None
    cut = cut or man["cut"]
    tl = (script.get("scripts") or {}).get(cut) or []
    text = {L["id"]: L for L in tl}
    ideas_s = [dict(d, **(ideas_fix or {}).get(d["id"], {})) for d in (script.get("ideas") or {}).get(cut, [])]   # VIDEAS (video-checks.json ideas{})
    prim_s = (script.get("primer") or {}).get(cut)
    # ---- line times ----
    if fixture:
        lines = [{"id": L["id"], "start": round(L["_start"], 3), "end": round(L["_start"] + L["_dur"], 3)} for L in tl]
        dur = float((script.get("lengths_s") or {}).get(cut) or (lines[-1]["end"] if lines else 0))
        words = {}
    else:
        lines = [{"id": r["id"], "start": round(r["start"], 3), "end": round(r["end"], 3)} for r in mix.get("lines", [])]
        dur = float(mix.get("dur_s") or 0)
        words = {}
        for r in lines:
            w = ((timings.get("lines") or {}).get(r["id"]) or {}).get("w") or []
            words[r["id"]] = [(r["start"] + a, r["start"] + b) for _, a, b in w]
        miss = [L["id"] for L in tl if L["id"] not in {r["id"] for r in lines}]
        if miss:
            errs.append(f"lines in the script but not in the mix: {', '.join(miss[:6])}")
    at = {r["id"]: r for r in lines}
    order = [r["id"] for r in lines]
    nxt_start = {order[i]: (lines[i + 1]["start"] if i + 1 < len(lines) else dur) for i in range(len(lines))}
    last_word = lambda lid: (words.get(lid) or [(None, at[lid]["end"])])[-1][1]
    # ---- ideas ----
    ideas, meas = [], {r["id"]: r for r in (mix or {}).get("ideas", [])}
    for k, d in enumerate(ideas_s):
        frm = d.get("from") or d.get("frm")
        if frm not in at:
            errs.append(f"{d['id']}: first line {frm} not timed"); continue
        last = k == len(ideas_s) - 1
        p = None
        if not last:
            p = d.get("_break") if fixture else (meas.get(d["id"]) or {}).get("pause_at")
            if p is None:
                errs.append(f"{d['id']}: no measured pause_at in the mix (never `_break`, D-108 d)")
            elif not fixture:
                for lid, ws in words.items():
                    for a, b in ws:
                        if b > p - PAUSE_GAP and a < p + PAUSE_GAP - (WORD_TOL if a >= p else 0):
                            errs.append(f"{d['id']}: a word of {lid} at {a:.2f}–{b:.2f} s is within {PAUSE_GAP} s of pause_at {p:.2f}"); break
        ideas.append({"id": d["id"], "title": d.get("title", ""), "next_q": d.get("next_q") or "", "objective": d.get("objective", ""),
                      "check_by": d.get("check_by", ""), "from": frm, "to": d.get("to"), "start": at[frm]["start"], "pause_at": None if p is None else round(p, 3)})
    for k, d in enumerate(ideas):
        d["end"] = ideas[k + 1]["start"] if k + 1 < len(ideas) else round(dur, 3)
    if cut == "short" and ideas:
        errs.append("short: has ideas (Shorts never pause)")
    # ---- chapters = ideas (Lessons) ----
    if not fixture and ideas:
        cues = vtt_cues(chapters_vtt or "")
        if [c[0] for c in cues] != [d["id"] for d in ideas]:
            errs.append(f"chapters ≠ ideas: {[c[0] for c in cues]} vs {[d['id'] for d in ideas]}")
    # ---- primer ----
    primer = None
    if prim_s:
        pl = [L["id"] for L in tl if L.get("kind") == "primer"]
        if pl and all(x in at for x in pl):
            primer = {"start": at[pl[0]]["start"], "end": round(nxt_start[pl[-1]], 3),
                      "parts": [{"term": q["term"], "card": q["card"], "line": q["line"], "start": at[q["line"]]["start"] if q["line"] in at else None} for q in prim_s.get("parts", [])]}
        else:
            errs.append(f"{cut}: primer lines not timed")
    # ---- in-video Checks ----
    checks = []
    for lid, c in (vchecks or {}).items():
        if c.get("cut") != cut:
            continue
        if lid not in at or c.get("reveal") not in at:
            errs.append(f"{lid}: Check or its reveal not timed"); continue
        t = round(last_word(lid) + CHECK_PAD, 3)
        if t > at[c["reveal"]]["start"] - PAUSE_GAP:
            errs.append(f"{lid}: no room to pause before the reveal ({t} vs {at[c['reveal']]['start']})")
        e = {"line": lid, **{k: c[k] for k in ("kind", "prompt", "options", "answer", "why", "cite", "card")}, "panel": c.get("panel") or c["prompt"], "at": t, "reveal_at": at[c["reveal"]]["start"], "region": None}
        if c.get("kind") == "spatial":
            if fixture:
                e["region"] = {"term": c.get("region"), "box": FIX_REGION, "fixture": True}
            else:
                W, H = (overlay or {}).get("size") or [1, 1]
                hit = [l for l in (overlay or {}).get("labels", []) if (l.get("term") or "").lower() == c.get("region") and l.get("box") and l.get("t_in", 1e9) <= t <= l.get("t_out", -1)]
                if not hit:
                    e["region"], why = layer_region(c, t, overlay, slog, anchors_of)
                    if why:
                        errs.append(f"{lid}: no '{c.get('region')}' label on screen at {t} s (overlay.json) and no layer areas ({why}) — a spatial Check needs its tap box")
                else:
                    x0, y0, x1, y1 = hit[0]["box"]
                    e["region"] = {"term": c.get("region"), "box": [round(x0 / W, 4), round(y0 / H, 4), round(x1 / W, 4), round(y1 / H, 4)], "label": hit[0].get("id")}
        checks.append(e)
    checks.sort(key=lambda e: e["at"])
    # ---- transcript lines + label terms ----
    idea_of = {}
    for d in ideas_s:
        ids = [L["id"] for L in tl]; frm, to = d.get("from") or d.get("frm"), d.get("to")
        if frm in ids and to in ids:
            for x in ids[ids.index(frm):ids.index(to) + 1]:
                idea_of[x] = d["id"]
    out_lines = [{"id": r["id"], "start": r["start"], "end": r["end"], "text": (text.get(r["id"]) or {}).get("text", ""), "idea": idea_of.get(r["id"])} for r in lines if r["id"] in text]
    if fixture:
        labels = sorted({(n, at[L["id"]]["start"]) for L in tl for n in L.get("new", [])}, key=lambda x: (x[1], x[0]))
    else:
        labels = sorted({((l.get("term") or "").lower(), round(l.get("t_full", l.get("t_in", 0)), 3)) for l in (overlay or {}).get("labels", []) if l.get("term") and not l.get("carry_of")}, key=lambda x: (x[1], x[0]))
    frame = "9:16" if cut == "short" else "16:9"
    play = {"spec": 1, "episode": script.get("episode", EP), "title": data_value(script.get("episode", EP), "APP_TITLE", "") or script.get("title", ""), "cut": cut, "version": None if fixture else man["version"],
            "fixture": fixture, "question": data_value(script.get("episode", EP), "PANEL_Q", {}).get(cut) or question_of(tl), "frame": frame, "duration": round(dur, 3),
            "ideas": ideas, "primer": primer, "checks": checks, "lines": out_lines, "labels": [{"term": n, "t": t} for n, t in labels],
            "tool": "tools/episode/play_pack.py"}
    # B5: the cards this cut links (primer parts + ideas' check_by cards + Check cards) — core (×2) per the episode brief, the rest support (×1)
    linked = [q["card"] for q in (primer or {}).get("parts", [])] + [d["check_by"] for d in ideas if re.match(r"^E\d\d\.\d\d\.\d\d$", d["check_by"] or "")] + [c["card"] for c in checks]
    linked = list(dict.fromkeys(linked)); core = [c for c in core_cards(script.get("episode", EP)) if c in linked]   # S1E03L: the packed episode's CORE, not S1E01's
    play["cards"] = {"core": core, "support": [c for c in linked if c not in core]}
    about = data_value(script.get("episode", EP), "ABOUT", {}).get(cut)   # S1E05L: the release's public text; no key when the episode sets none (older play files stay byte-identical, H7)
    if about:
        play["about"] = list(about)
    return play, errs


def data_value(episode, name, default):
    """One value of the episode's data module (<episode>_data.py); default when the module or the value is missing."""
    import importlib.util
    f = HERE / f"{episode.lower()}_data.py"
    if not f.exists():
        return default
    spec = importlib.util.spec_from_file_location("d", f); D = importlib.util.module_from_spec(spec); spec.loader.exec_module(D)
    return getattr(D, name, default)


def core_cards(episode=EP):
    """The episode brief's core cards (B5) from the data module's CORE."""
    return list(data_value(episode, "CORE", []))


def media_of(man, folder):
    """Rungs from the manifest, each with its file checked against the manifest's sha256 → (media, errors)."""
    errs, rungs = [], []
    for r in man.get("renditions") or []:
        f = Path(folder) / r["file"]
        if not f.exists():
            errs.append(f"video {r['file']} not next to the manifest"); continue
        if R.sha256(f) != r.get("sha256"):
            errs.append(f"video {r['file']}: sha256 ≠ manifest (sha mismatch)"); continue
        rungs.append({"rung": r.get("rung"), "file": r["file"], "bytes": r.get("bytes"), "sha256": r["sha256"], "size": r.get("size")})
    if not rungs:
        errs.append("no rendition to play")
    tag = f"media-{man.get('episode', EP)}-{man['cut']}-v{man['version']}"
    return {"host": HOST, "tag": tag, "rungs": rungs}, errs


def gate(man):
    """The publish gate: errors [] · render_check.signed_off · published (D-127 b)."""
    e = []
    if man.get("errors"):
        e.append(f"manifest has errors: {man['errors'][:3]}")
    if not (man.get("render_check") or {}).get("signed_off"):
        e.append("not signed off (render_check.signed_off is false; pending: " + ", ".join((man.get("render_check") or {}).get("pending") or []) + ")")
    if man.get("published") is not True:
        e.append("not published (published is false: the F: copy has not run)")
    return e


def find_input(man, name_end, render):
    """A manifest input whose name ends with name_end; its path, else the same name in --render; plus its sha check."""
    for p, sha in (man.get("inputs") or {}).items():
        if Path(p).name.endswith(name_end):
            q = Path(p) if Path(p).exists() else (Path(render) / Path(p).name if render else None)
            if not q or not q.exists():
                return None, [f"input {Path(p).name} not found (give --render)"]
            return q, ([] if R.sha256(q) == sha else [f"input {q.name}: sha256 ≠ manifest (changed since v{man.get('version')} was built)"])
    return None, [f"manifest lists no *{name_end} input"]


def side(man, kind, folder):
    s = (man.get("side_files") or {}).get(kind)
    if not s:
        return None, []
    f = Path(folder) / s["file"]
    if not f.exists():
        return None, [f"side file {s['file']} missing"]
    return f, ([] if R.sha256(f) == s.get("sha256") else [f"side file {s['file']}: sha256 ≠ manifest"])


def run(a):
    man_p = Path(a.manifest); folder = man_p.parent; man = R.jload(man_p)
    errs = gate(man)
    script = R.jload(a.script)
    vcf = R.jload(a.checks, {"checks": {}}) or {}; vc = vcf.get("checks", {})
    mix_p, e1 = find_input(man, f"{man['cut']}-mix.json", a.render); tim_p, e2 = find_input(man, "timings.json", a.render); ov_p, e3 = find_input(man, "overlay.json", a.render)
    errs += e1 + e2 + e3
    lp, lsha = next(((Path(p), h) for p, h in (man.get("inputs") or {}).items() if Path(p).name == "shots-log.json"), (None, None))   # only for a tap Check with labels off
    log_p = next((q for q in ([lp] + ([Path(a.render) / "shots-ov" / lp.name, Path(a.render) / "shots" / lp.name] if a.render else []) if lp else []) if q.exists() and R.sha256(q) == lsha), None)

    def anchors_of(sid):   # the manifest does not list this file, so its sha256 goes into the play file (region.anchors_sha)
        f = Path(a.render or mix_p.parent) / "shots" / "frames" / sid / "anchors.json"
        return {**R.jload(f, {}), "_sha": R.sha256(f)} if f.exists() else {}
    vtt_p, e4 = side(man, "vtt", folder); chap_p, e5 = side(man, "chapters.vtt", folder)
    errs += e4 + e5
    media, e6 = media_of(man, folder); errs += e6
    if errs and not (mix_p and tim_p):
        return None, errs
    play, e7 = pack(script, vc, man, R.jload(mix_p), R.jload(tim_p), R.jload(ov_p) if ov_p else {}, chap_p.read_text(encoding="utf-8") if chap_p else "", ideas_fix=vcf.get("ideas"),
                    slog=R.jload(log_p) if log_p else None, anchors_of=anchors_of)
    errs += e7
    v = man["version"]; stem = f"{man['cut']}-v{v}"
    play["media"] = media
    play["captions"] = {"vtt": f"{stem}.vtt" if (vtt_p and man["cut"] != "short") else None, "burned": man["cut"] == "short"}
    play["chapters"] = f"{stem}.chapters.vtt" if chap_p else None
    play["manifest_sha"] = R.sha256(man_p)
    return {"play": play, "stem": stem, "vtt": vtt_p, "chap": chap_p, "media": media}, errs


PANEL_FREE = (0.42, 0.58)   # EDIT: the Check panel covers x 0.05–0.41 or 0.59–0.95 of a 16:9 frame (app.css .pl-panel); a tap box must clear one side


def panel_warn(play):
    """G-Eng L3 #7: a 16:9 spatial Check's box that spans the middle would sit under the panel on either side."""
    return [f"{c['line']}: tap box {c['region']['box']} spans x {PANEL_FREE[0]}–{PANEL_FREE[1]} — the Check panel will cover part of it"
            for c in play.get("checks", []) if play.get("frame") != "9:16" and c.get("region") and c["region"]["box"][0] < PANEL_FREE[0] and c["region"]["box"][2] > PANEL_FREE[1]]


def write(out_dir, res, dry):
    out = Path(out_dir); stem = res["stem"]; play = res["play"]
    for w in panel_warn(play):
        print("WARN", w)
    idx0 = R.jload(out / "index.json", {"cuts": {}}).get("cuts", {}).get(play["cut"])
    if idx0 and int(idx0.get("v") or 0) > int(play["version"] or 0):
        raise SystemExit(f"refusing: index.json already lists {play['cut']} v{idx0['v']}, newer than v{play['version']}")
    sides = [(out / play["captions"]["vtt"], res.get("vtt")) if play["captions"]["vtt"] else None, (out / play["chapters"], res.get("chap")) if play["chapters"] else None]
    for sp in [x for x in sides if x]:
        if sp[0].exists() and sp[0].read_text(encoding="utf-8") != sp[1].read_text(encoding="utf-8"):
            raise SystemExit(f"refusing to overwrite {sp[0]} with different content (H7)")
    body = json.dumps(play, ensure_ascii=False, indent=1) + "\n"
    target = out / f"{stem}.json"
    if target.exists() and target.read_text(encoding="utf-8") != body:
        raise SystemExit(f"refusing to overwrite {target} with different content (H7: a new render version gets a new play file)")
    if dry:
        print("would write", target); return
    out.mkdir(parents=True, exist_ok=True)
    target.write_text(body, encoding="utf-8")
    if play["captions"]["vtt"]:
        (out / play["captions"]["vtt"]).write_text(res["vtt"].read_text(encoding="utf-8"), encoding="utf-8")
    if play["chapters"]:
        (out / play["chapters"]).write_text(res["chap"].read_text(encoding="utf-8"), encoding="utf-8")
    idx_p = out / "index.json"; idx = R.jload(idx_p, {"spec": 1, "episode": play["episode"], "title": play["title"], "cuts": {}})
    idx["cuts"][play["cut"]] = {"v": play["version"], "file": target.name}
    R.jsave(idx_p, idx)
    print("WROTE", target.name, "+ index.json")


def upload_hint(media, folder, ep=EP):
    r = media["rungs"][0] if media["rungs"] else None
    if r:
        print(f"\nUpload (only after the owner's go-ahead in the chat — public by link, D-127 a):\n"
              f"  gh release create {media['tag']} \"{Path(folder) / r['file']}\" --repo aaditya-verma/biology-studio --title \"{media['tag']}\" --latest=false "
              f"--notes \"{ep} {media['tag']} · {r.get('rung') or '720p'} · sha256 {r['sha256'][:12]}… (play file: content/E/episodes/{ep}/play/)\"")


def fixture(cut, repo=R.REPO, EP=EP):
    script = R.jload(repo / f"content/E/episodes/{EP}/script.json"); vcf = R.jload(repo / f"content/E/episodes/{EP}/video-checks.json", {"checks": {}})
    play, errs = pack(script, vcf["checks"], None, None, None, None, None, cut=cut, ideas_fix=vcf.get("ideas"))
    play["media"] = None; play["captions"] = {"vtt": None, "burned": cut == "short"}; play["chapters"] = None; play["manifest_sha"] = None
    play["note"] = "TESTING ONLY (?test=1&fixture=player): times from script.json `_start`/`_break`, a fake media clock, a made-up tap box — never shown as real"
    return play, errs


def published_titles(root=None):
    """docs/episode-spec.md §3: script.json `ideas[].title` is the one source; overlay.py draws it, chapters.py and this tool copy it. The published files of one version must
    agree (bad = an error); a script edited since then is only noted, because the new words reach the video with its next version."""
    out = {"seen": 0, "bad": [], "notes": []}
    for ip in sorted((root or R.REPO / "content/E/episodes").glob("*/play/index.json")):
        script = R.jload(ip.parents[1] / "script.json")
        for cut, c in R.jload(ip)["cuts"].items():
            play = R.jload(ip.parent / c["file"]); src = {d["id"]: d.get("title", "") for d in (script.get("ideas") or {}).get(cut, [])}
            mine = {d["id"]: d["title"] for d in play["ideas"]}; out["seen"] += len(mine)
            if play.get("chapters"):
                blocks = [b.strip().splitlines() for b in (ip.parent / play["chapters"]).read_text(encoding="utf-8").replace("\r", "").split("\n\n")[1:] if b.strip()]
                chap = {b[0]: " ".join(b[2:]) for b in blocks}
                out["bad"] += [f"{c['file']} {i}: play file “{mine.get(i)}”, chapters “{chap.get(i)}”" for i in {**mine, **chap} if mine.get(i) != chap.get(i)]
            out["notes"] += [f"{c['file']} {i}: the video says “{t}”, script.json now says “{src.get(i)}” (needs a new video version)" for i, t in mine.items() if src.get(i) != t]
    return out


# ---------------- selftest ----------------
def selftest():
    T = R.Selftest("play_pack"); d = T.tmp
    script = {"episode": "S1E01", "title": "T", "scripts": {"lesson": [
        {"id": "L01", "text": "Two sheets. How does that happen?", "kind": "question", "_start": 0, "_dur": 4},
        {"id": "L02b", "text": "Meet three parts.", "kind": "primer", "_start": 6, "_dur": 2},
        {"id": "L02c", "text": "Germ layers.", "kind": "primer", "new": ["germ layers"], "_start": 9, "_dur": 2},
        {"id": "L03", "text": "A reveal.", "_start": 13, "_dur": 3},
        {"id": "L31", "text": "Tap the layer.", "kind": "check", "_start": 22, "_dur": 2},
        {"id": "L31a", "text": "Mesoderm.", "kind": "reveal", "_start": 28, "_dur": 1}]},
        "lengths_s": {"lesson": 32}, "ideas": {"lesson": [
            {"id": "S1E01.L.i01", "from": "L01", "to": "L03", "title": "One", "check_by": "C1", "_break": 18.5},
            {"id": "S1E01.L.i02", "from": "L31", "to": "L31a", "title": "Two", "check_by": "L31"}]},
        "primer": {"lesson": {"parts": [{"term": "germ layers", "card": "C1", "line": "L02c"}]}}}
    vc = {"L31": {"cut": "lesson", "kind": "spatial", "prompt": "Tap the layer.", "options": ["Ectoderm", "Mesoderm"], "answer": 1, "why": "w", "cite": "E05.01", "card": "C1", "reveal": "L31a", "region": "mesoderm"}}
    mix = {"cut": "lesson", "dur_s": 32.0, "lines": [{"id": "L01", "start": 0, "end": 4}, {"id": "L02b", "start": 6, "end": 8}, {"id": "L02c", "start": 9, "end": 11},
                                                     {"id": "L03", "start": 13, "end": 16}, {"id": "L31", "start": 22, "end": 24}, {"id": "L31a", "start": 28, "end": 29}],
           "ideas": [{"id": "S1E01.L.i01", "pause_at": 19.0}, {"id": "S1E01.L.i02"}]}
    tim = {"lines": {"L01": {"w": [["Two", 0.1, 0.5], ["happen", 3.0, 3.8]]}, "L03": {"w": [["reveal", 0.2, 2.6]]}, "L31": {"w": [["layer", 0.5, 1.6]]}, "L31a": {"w": [["Mesoderm", 0.1, 0.9]]}}}
    ov = {"size": [1000, 500], "labels": [{"id": "lb3", "term": "mesoderm", "t_in": 20, "t_full": 20.3, "t_out": 30, "box": [400, 200, 600, 300]}]}
    chap = "WEBVTT\n\nS1E01.L.i01\n00:00:00.000 --> 00:00:19.000\nOne\n\nS1E01.L.i02\n00:00:19.000 --> 00:00:32.000\nTwo\n"
    play, errs = pack(script, vc, {"cut": "lesson", "version": "01"}, mix, tim, ov, chap)
    T.check("good inputs → no errors", not errs, errs)
    T.check("pause_at = the measured mix value, not _break (D-108 d)", play["ideas"][0]["pause_at"] == 19.0 and play["ideas"][1]["pause_at"] is None, play["ideas"])
    T.check("ideas carry title, check_by, start/end", play["ideas"][0]["title"] == "One" and play["ideas"][0]["end"] == 22 and play["ideas"][1]["end"] == 32)
    T.check("Check pauses after its last word + pad", play["checks"][0]["at"] == round(22 + 1.6 + CHECK_PAD, 3) and play["checks"][0]["reveal_at"] == 28, play["checks"])
    T.check("spatial region = the label box, normalised", play["checks"][0]["region"]["box"] == [0.4, 0.4, 0.6, 0.6], play["checks"][0]["region"])
    T.check("primer span + part start", play["primer"] == {"start": 6, "end": 13, "parts": [{"term": "germ layers", "card": "C1", "line": "L02c", "start": 9}]}, play["primer"])
    T.check("episode question = the cold open's question sentence", play["question"] == "How does that happen?", play["question"])
    T.check("lines grouped by idea", [l["idea"] for l in play["lines"]] == ["S1E01.L.i01"] * 4 + ["S1E01.L.i02"] * 2)
    near = json.loads(json.dumps(tim)); near["lines"]["L03"]["w"] = [["reveal", 0.2, 5.9]]   # ends 18.9 → within 0.3 s of 19.0
    T.check("refuse: a word within 0.3 s of pause_at", any("within" in e for e in pack(script, vc, {"cut": "lesson", "version": "01"}, mix, near, ov, chap)[1]))
    early = json.loads(json.dumps(tim)); early["lines"]["L31"] = {"w": [["Tap", -2.75, 0.5]]}   # next word at 19.25: 0.25 s after = allowed (WORD_TOL)
    mix2 = json.loads(json.dumps(mix)); mix2["lines"][4]["start"] = 22.0
    T.check("next word timed ≤ WORD_TOL early is allowed (as mix.py)", not [e for e in pack(script, vc, {"cut": "lesson", "version": "01"}, mix2, early, ov, chap)[1] if "within" in e])
    nob = json.loads(json.dumps(mix)); nob["ideas"][0].pop("pause_at")
    T.check("refuse: no measured pause_at (never _break)", any("no measured pause_at" in e for e in pack(script, vc, {"cut": "lesson", "version": "01"}, nob, tim, ov, chap)[1]))
    T.check("refuse: chapters ≠ ideas", any("chapters ≠ ideas" in e for e in pack(script, vc, {"cut": "lesson", "version": "01"}, mix, tim, ov, chap.replace("S1E01.L.i02", "X"))[1]))
    tie = {**ov, "labels": ov["labels"] + [{"id": f"t{n}", "term": n, "t_in": 3, "t_full": 3.3, "t_out": 5, "box": [0, 0, 1, 1]} for n in "fbeacd"]}
    T.check("labels with the same time: always in the same order (by name, S1E05L)", [x["term"] for x in pack(script, vc, {"cut": "lesson", "version": "01"}, mix, tim, tie, chap)[0]["labels"] if x["t"] == 3.3] == list("abcdef"))
    T.check("refuse: spatial Check with no label on screen", any("tap box" in e for e in pack(script, vc, {"cut": "lesson", "version": "01"}, mix, tim, {"size": [1, 1], "labels": []}, chap)[1]))
    # labels off at the tap (the General's G15): areas per layer from the shot's own anchor points
    vc3 = {"L31": {**vc["L31"], "options": ["Ectoderm", "Mesoderm", "Endoderm"]}}
    ov3 = {"size": [1000, 500], "labels": [{"term": n, "anchor": a, "t_in": 0, "t_out": 5} for n, a in (("ectoderm", "epiblast"), ("mesoderm", "mesoderm"), ("endoderm", "endoderm_b"))]}
    log3 = {"fps": 30, "shots": [{"id": "A", "frame_count": 600}, {"id": "B", "frame_count": 360}]}
    an3 = lambda ys: (lambda sid: {"frames": {str(k): {"anchors": dict(zip(("epiblast", "mesoderm", "endoderm_b"), [[0.4, y] for y in ys])), "bbox": [0.3, 0.1, 0.7, 0.8]} for k in range(1, 361)}} if sid == "B" else {})  # noqa: E731
    p3, e3 = pack(script, vc3, {"cut": "lesson", "version": "01"}, mix, tim, ov3, chap, slog=log3, anchors_of=an3([0.4, 0.5, 0.6]))
    rg = p3["checks"][0]["region"] or {}
    T.check("labels off: one area per layer; box = the right layer; a wrong neighbour stops short of the border", not e3 and [l["option"] for l in rg.get("layers", [])] == [0, 1, 2] and rg["box"] == [0.3, 0.45, 0.7, 0.55]
            and rg["layers"][0]["box"] == [0.3, 0.3, 0.7, 0.425] and rg["layers"][2]["box"] == [0.3, 0.575, 0.7, 0.7] and rg["shot"] == "B", e3 or rg)
    vc4 = {"L31": {**vc3["L31"], "options": ["Endoderm", "Ectoderm", "Mesoderm"], "answer": 2}}
    r4 = pack(script, vc4, {"cut": "lesson", "version": "01"}, mix, tim, ov3, chap, slog=log3, anchors_of=an3([0.4, 0.5, 0.6]))[0]["checks"][0]["region"]["layers"]
    T.check("options in another order keep their own layer", {l["option"]: l["term"] for l in r4} == {0: "endoderm", 1: "ectoderm", 2: "mesoderm"} and r4[0]["term"] == "ectoderm", r4)
    T.check("refuse: no shots-log for a tap with labels off", any("shots-log" in e for e in pack(script, vc3, {"cut": "lesson", "version": "01"}, mix, tim, ov3, chap, anchors_of=an3([0.4, 0.5, 0.6]))[1]))
    T.check("refuse: layers too close to tap apart", any("too close" in e for e in pack(script, vc3, {"cut": "lesson", "version": "01"}, mix, tim, ov3, chap, slog=log3, anchors_of=an3([0.4, 0.41, 0.6]))[1]))
    T.check("refuse: labels off and no anchor points", any("tap box" in e for e in pack(script, vc3, {"cut": "lesson", "version": "01"}, mix, tim, ov3, chap, slog=log3, anchors_of=lambda s: {})[1]))
    T.check("gate: unsigned / unpublished / errors refused", len(gate({"errors": ["x"], "render_check": {"signed_off": False}, "published": False})) == 3 and not gate({"errors": [], "render_check": {"signed_off": True}, "published": True}))
    T.check("panel warn: a box across the middle", panel_warn({"frame": "16:9", "checks": [{"line": "L31", "region": {"box": [0.40, 0.4, 0.62, 0.6]}}]}) and
            not panel_warn({"frame": "16:9", "checks": [{"line": "L31", "region": {"box": FIX_REGION}}]}))
    fx2, _ = pack(script, vc, None, None, None, None, None, cut="lesson", ideas_fix={"S1E01.L.i02": {"check_by": "C1", "next_q": "Q?"}})
    T.check("ideas fix applied (check_by, next_q)", fx2["ideas"][1]["check_by"] == "C1" and fx2["ideas"][1]["next_q"] == "Q?", fx2["ideas"][1])
    fx, fe = pack(script, vc, None, None, None, None, None, cut="lesson")
    T.check("fixture: _break as pause, made-up box marked fixture", not fe and fx["fixture"] and fx["ideas"][0]["pause_at"] == 18.5 and fx["checks"][0]["region"]["fixture"], fe)
    s3 = json.loads(json.dumps(script).replace("S1E01", "S1E03").replace('"C1"', '"E05.02.01"')); c3 = pack(s3, None, None, None, None, None, None, cut="lesson")[0]["cards"]
    T.check("core cards come from the packed episode's own data module (S1E03: E05.02.01)", c3["core"] == ["E05.02.01"] and core_cards("S1E01") != core_cards("S1E03"), c3)
    T.check("PANEL_Q names the subject when the spoken question does not; else the spoken question", pack(json.loads(json.dumps(s3).replace('"lesson"', '"general"')), None, None, None, None, None, None, cut="general")[0]["question"].startswith("How did the notochord") and play["question"] == "How does that happen?")
    s5 = json.loads(json.dumps(s3).replace("S1E03", "S1E05").replace('"lesson"', '"general"')); p5 = pack(s5, None, None, None, None, None, None, cut="general")[0]
    T.check("APP_TITLE and ABOUT come from the episode's data module; none set = the script's title and no about", p5["title"] == "Mesoderm fates" and len(p5["about"]) == 3 and "animal embryos" in p5["about"][0] and play["title"] == "T" and "about" not in play, p5.get("about"))
    # a full run on files: sha mismatch is refused, then a good run writes play/ + index.json, and a second, different write is refused (H7)
    vid = d / "lesson-v01-720p.mp4"; vid.write_bytes(b"fake video"); (d / "lesson-v01.vtt").write_text("WEBVTT\n\n1\n00:00:00.000 --> 00:00:01.000\nHi\n", encoding="utf-8")
    (d / "lesson-v01.chapters.vtt").write_text(chap, encoding="utf-8")
    for n, o in (("lesson-mix.json", mix), ("timings.json", tim), ("overlay.json", ov), ("script.json", script), ("vc.json", {"checks": vc})):
        R.jsave(d / n, o)
    man = {"episode": "S1E01", "cut": "lesson", "version": "01", "errors": [], "published": True, "render_check": {"signed_off": True},
           "inputs": {str(d / n): R.sha256(d / n) for n in ("lesson-mix.json", "timings.json", "overlay.json")},
           "renditions": [{"file": vid.name, "rung": "720p", "bytes": 10, "sha256": "0" * 64, "size": [1280, 720]}],
           "side_files": {"vtt": {"file": "lesson-v01.vtt", "sha256": R.sha256(d / "lesson-v01.vtt")}, "chapters.vtt": {"file": "lesson-v01.chapters.vtt", "sha256": R.sha256(d / "lesson-v01.chapters.vtt")}}}
    R.jsave(d / "manifest-lesson-v01.json", man)
    A = type("A", (), dict(manifest=str(d / "manifest-lesson-v01.json"), script=str(d / "script.json"), checks=str(d / "vc.json"), render=None))
    T.check("refuse: video sha ≠ manifest", any("sha mismatch" in e for e in run(A)[1]), run(A)[1])
    man["renditions"][0]["sha256"] = R.sha256(vid); R.jsave(d / "manifest-lesson-v01.json", man)
    res, e = run(A)
    T.check("good published manifest → no errors, host tag per cut + version", not e and res["play"]["media"]["tag"] == "media-S1E01-lesson-v01", e)
    out = d / "play"; write(out, res, False)
    T.check("writes play file + captions + chapters + index", all((out / n).exists() for n in ("lesson-v01.json", "lesson-v01.vtt", "lesson-v01.chapters.vtt", "index.json")) and R.jload(out / "index.json")["cuts"]["lesson"]["file"] == "lesson-v01.json")
    res["play"]["title"] = "changed"
    try:
        write(out, res, False); T.check("refuse: overwrite a play file with different content (H7)", False)
    except SystemExit:
        T.check("refuse: overwrite a play file with different content (H7)", True)
    (d / "timings.json").write_text("{}", encoding="utf-8")
    pub = published_titles()
    T.check("every published video: its chapters and its play file carry the same idea titles", pub["seen"] > 0 and not pub["bad"], pub)
    for n in pub["notes"]:
        print("NOTE", n)
    T.check("refuse: an input changed since the version was built", any("changed since" in e for e in run(A)[1]))
    T.done()


def main():
    ap = R.common_args(__doc__, "sections to print: ideas,checks,lines,primer (report only)")
    ap.add_argument("--episode", help=f"default: the manifest's, else {EP}")
    ap.add_argument("--manifest"); ap.add_argument("--render"); ap.add_argument("--out"); ap.add_argument("--script"); ap.add_argument("--checks")
    ap.add_argument("--fixture", action="store_true", help="write the testing-only player fixtures from script.json"); ap.add_argument("--cut")
    a = ap.parse_args(); R.set_debug(a)
    if a.selftest:
        return selftest()
    named = R.jload(a.manifest).get("episode") if a.manifest else None
    if named and a.episode and named != a.episode:
        ap.error(f"the manifest is for {named}, not {a.episode}")
    ep = a.episode or named or EP; home = R.REPO / "content/E/episodes" / ep
    a.out, a.script, a.checks = a.out or str(home / "play"), a.script or str(home / "script.json"), a.checks or str(home / "video-checks.json")
    if a.fixture:
        bad = 0
        for cut in ([a.cut] if a.cut else ["lesson", "general", "short"]):
            play, errs = fixture(cut, EP=ep)
            for e in errs:
                print("ERROR", cut, e)
            bad += bool(errs)
            p = R.REPO / f"tools/layout-check/fixtures/play-{ep}-{cut}.json"
            if not (errs or a.dry_run or a.preview):
                p.write_text(json.dumps(play, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"); print("WROTE", p.relative_to(R.REPO))
            else:
                print("fixture", cut, len(play["ideas"]), "ideas", len(play["checks"]), "checks", len(play["lines"]), "lines")
        sys.exit(1 if bad else 0)
    if not a.manifest:
        ap.error("--manifest is required (or --fixture / --selftest)")
    res, errs = run(a)
    for e in errs:
        print("REFUSE", e)
    if res:
        only = R.only_set(a) or set()
        for k in ("ideas", "checks", "primer", "lines"):
            if k in only or a.preview:
                print(k, json.dumps(res["play"].get(k), ensure_ascii=False, indent=1)[:4000])
        print(f"{res['stem']}: {len(res['play']['ideas'])} ideas · {len(res['play']['checks'])} checks · {len(res['play']['lines'])} lines · "
              f"{res['play']['duration']} s · {res['media']['tag']}")
    if errs:
        sys.exit(1)
    if not a.preview:
        write(a.out, res, a.dry_run)
    upload_hint(res["media"], Path(a.manifest).parent, ep)


if __name__ == "__main__":
    main()
