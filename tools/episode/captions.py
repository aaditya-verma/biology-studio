#!/usr/bin/env python3
"""Captions + transcript from the FINAL word timings (R1T; RULES H5, D8; playbook §6b.2; visual-style §1/§10): per cut
  <cut>.vtt             WebVTT phrases (Lesson: toggle only, never burned in; ≤ CAP chars per line), cues never overlap
  <cut>.transcript.txt  the voice text with idea titles as heads and mm:ss stamps (the app's transcript; terms at their timestamps)
  short.ass             Short only: burned-in kinetic captions (watched muted), key terms in the key colour + weight
Reading speed: cues over CPS_MAX characters per second are listed (carried SHOULD: captions > 20 cps) and recorded in <cut>.captions.json.
Usage: python tools/episode/captions.py --render <render folder> [--script content/E/episodes/S1E01/script.json] [--only lesson,short]
         [--preview (report only)] [--debug] [--dry-run]
       python tools/episode/captions.py --selftest
Reads <cut>-mix.json (line starts) + timings.json (line-relative words). EDIT: CAP, CPS_MAX, ASS style below."""
import re, sys
from pathlib import Path
import rtools as R

CAP = {"lesson": (42, 1), "general": (42, 1), "short": (22, 2)}   # EDIT: max characters per caption line, lines per cue
CPS_MAX = 20.0                                                     # EDIT: reading speed limit (characters per second)
MIN_CUE = 0.8                                                      # EDIT: shortest cue (s)
ASS_FONT, ASS_SIZE, ASS_KEY, ASS_TEXT = "Atkinson Hyperlegible Next", 58, "&H0030C8FF", "&H00F5F5F5"   # EDIT: Short captions (720×1280)
ASS_TOP = R.jload(Path(__file__).with_name("bands.json"))["short"]["caption_top"]   # Short caption top edge from bands.json (one config with overlay.py; visual-style §1, D-119: band 76–80 %, top-anchored; a 2nd line grows down)
EPISODES = R.REPO / "content/E/episodes"; DEFAULT_SCRIPT = EPISODES / "S1E01/script.json"


def timed_tokens(text, w):
    """Whitespace tokens of the script line (punctuation kept) with times from the timing words (in order)."""
    out, k = [], 0
    for tok in text.split():
        n = len(R.words_of(tok))   # '1.5', 'and/or', 'three—how' are one token but several timing words
        if n and k < len(w):
            out.append([tok, w[k][1], w[min(k + n, len(w)) - 1][2]]); k += n
        elif out:
            out[-1][0] += " " + tok
    return out


def phrases(tokens, maxc, nlines):
    cues, cur = [], []
    lim = maxc * nlines
    for t in tokens:
        cand = " ".join(x[0] for x in cur + [t])
        if cur and len(cand) > lim:
            cues.append(cur); cur = []
        cur.append(t)
        if re.search(r"[.?!:;]$", t[0]) and len(" ".join(x[0] for x in cur)) > lim * 0.4:
            cues.append(cur); cur = []
    if cur:
        cues.append(cur)
    return cues


def wrap(s, maxc, nlines):
    if nlines == 1 or len(s) <= maxc:
        return s
    ws = s.split(); best = None
    for i in range(1, len(ws)):
        a, b = " ".join(ws[:i]), " ".join(ws[i:])
        sc = max(len(a), len(b))
        if best is None or sc < best[0]:
            best = (sc, a + "\n" + b)
    return best[1]


def build(cut, script, mix, timings):
    lines = script["scripts"][cut]; starts = {l["id"]: l["start"] for l in mix["lines"]}
    maxc, nl = CAP.get(cut, (42, 1)); cues, slow, errs = [], [], []
    for L in lines:
        if L["id"] not in starts:
            errs.append(f"{L['id']}: not in the mix"); continue
        tw = timings.get("lines", {}).get(L["id"])
        if not tw:
            errs.append(f"{L['id']}: no word timings"); continue
        toks = [[t, starts[L["id"]] + a, starts[L["id"]] + b] for t, a, b in timed_tokens(L["text"], tw["w"])]
        for ph in phrases(toks, maxc, nl):
            cues.append({"line": L["id"], "start": ph[0][1], "end": ph[-1][2], "text": " ".join(x[0] for x in ph), "words": ph})
    for a, b in zip(cues, cues[1:]):
        a["end"] = min(max(a["end"], a["start"] + MIN_CUE), b["start"])
    if cues:
        cues[-1]["end"] = max(cues[-1]["end"], cues[-1]["start"] + MIN_CUE)
    for c in cues:
        cps = len(c["text"]) / max(0.01, c["end"] - c["start"])
        if cps > CPS_MAX:
            slow.append(f"{c['line']} {R.vtt_ts(c['start'])}: {cps:.0f} cps '{c['text'][:40]}'")
    vtt = "WEBVTT\n\n" + "".join(f"{R.vtt_ts(c['start'])} --> {R.vtt_ts(c['end'])}\n{wrap(c['text'], maxc, nl)}\n\n" for c in cues)
    ideas = {I["from"]: I["title"] for I in (script.get("ideas") or {}).get(cut, [])}
    tr = ""
    for L in lines:
        if L["id"] in ideas:
            tr += f"\n## {ideas[L['id']]}\n"
        if L["id"] in starts:
            tr += f"[{R.yt_ts(starts[L['id']])}] {L['text']}\n"
    ass = None
    if cut == "short":
        keys = {R.norm(t) for L in lines for n in L.get("new", []) for t in n.split()}
        ev = []
        for c in cues:
            txt = " ".join((f"{{\\c{ASS_KEY}\\b1}}{w[0]}{{\\c{ASS_TEXT}\\b0}}" if R.norm(w[0]) in keys else w[0]) for w in c["words"])
            ev.append(f"Dialogue: 0,{ass_ts(c['start'])},{ass_ts(c['end'])},Cap,,0,0,0,,{wrap(txt, 10 ** 6, 1)}")
        ass = ("[Script Info]\nScriptType: v4.00+\nPlayResX: 720\nPlayResY: 1280\nWrapStyle: 0\n\n[V4+ Styles]\n"
               "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
               "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
               f"Style: Cap,{ASS_FONT},{ASS_SIZE},{ASS_TEXT},{ASS_TEXT},&H00101010,&H99000000,1,0,0,0,100,100,0,0,3,2,0,8,60,60,{round(ASS_TOP * 1280)},1\n\n"
               "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n" + "\n".join(ev) + "\n")
    return {"cut": cut, "cues": len(cues), "over_cps": slow, "errors": errs}, vtt, tr.lstrip("\n"), ass


def ass_ts(t):
    t = max(0.0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def selftest():
    import subprocess
    T = R.Selftest("captions"); d = T.tmp
    script = {"scripts": {"lesson": [{"id": "L1", "text": "Two flat sheets of cells. One week later, three — how does that happen?", "new": []},
                                     {"id": "L2", "text": "Germ layers: the three sheets.", "new": ["germ layers"]}],
                          "short": [{"id": "R1", "text": "The primitive streak marks the axis.", "new": ["primitive streak"]}]},
              "ideas": {"lesson": [{"id": "X.L.i01", "from": "L1", "to": "L1", "title": "Two sheets"}, {"id": "X.L.i02", "from": "L2", "to": "L2", "title": "Meet the parts"}]}}
    def tw(text, t0=0.1, step=0.35):
        return {"w": [[w, round(t0 + i * step, 3), round(t0 + i * step + step * 0.9, 3)] for i, w in enumerate(R.words_of(text))]}
    tim = {"lines": {"L1": tw(script["scripts"]["lesson"][0]["text"]), "L2": tw(script["scripts"]["lesson"][1]["text"]), "R1": tw(script["scripts"]["short"][0]["text"])}}
    mix = {"lines": [{"id": "L1", "start": 0.0}, {"id": "L2", "start": 6.0}]}
    res, vtt, tr, ass = build("lesson", script, mix, tim)
    cues = [c for c in vtt.split("\n\n")[1:] if c.strip()]
    T.check("phrases ≤ 42 chars, one line (Lesson)", all(len(c.splitlines()[1]) <= 42 and len(c.splitlines()) == 2 for c in cues), cues)
    T.check("punctuation kept, dash rides with its word", "three —" in vtt, vtt)
    tt = timed_tokens("a 1.5 mm disc", [["a", 0, 1], ["1", 1, 2], ["5", 2, 3], ["mm", 3, 4], ["disc", 4, 5]])
    T.check("a token holding two timing words keeps later words in sync", tt == [["a", 0, 1], ["1.5", 1, 3], ["mm", 3, 4], ["disc", 4, 5]], tt)
    T.check("first cue starts on the first word", vtt.split("\n")[2].startswith("00:00:00.100 --> "), vtt[:80])
    T.check("transcript has idea heads + stamps", tr.startswith("## Two sheets\n[0:00] Two flat") and "## Meet the parts\n[0:06] Germ layers" in tr, tr)
    T.check("no ASS for a Lesson (never burned in)", ass is None)
    fast = {"lines": {"L1": tw(script["scripts"]["lesson"][0]["text"], step=0.08), "L2": tw(script["scripts"]["lesson"][1]["text"])}}
    T.check("> 20 cps listed", build("lesson", script, mix, fast)[0]["over_cps"], build("lesson", script, mix, fast)[0])
    r2, vtt2, _, ass2 = build("short", script, {"lines": [{"id": "R1", "start": 1.0}]}, tim)
    T.check("Short: ASS with key terms coloured + 2-line VTT cues ≤ 22 chars", ass2 and "\\b1}primitive" in ass2 and all(len(x) <= 22 for c in vtt2.split("\n\n")[1:] for x in c.splitlines()[1:]), (ass2 or "")[-200:] + vtt2)
    T.check("Short: captions top-anchored at 76 % (alignment 8, MarginV 973 of 1280; D-119)", f",0,8,60,60,{round(ASS_TOP * 1280)}," in (ass2 or ""), (ass2 or "")[:400])
    T.check("missing timings → error", build("lesson", script, mix, {"lines": {}})[0]["errors"])
    R.jsave(d / "script.json", script); R.jsave(d / "timings.json", tim); R.jsave(d / "lesson-mix.json", mix)
    r = subprocess.run([sys.executable, __file__, "--render", str(d), "--script", str(d / "script.json"), "--only", "lesson", "--dry-run"], capture_output=True, text=True)
    T.check("cli --dry-run writes nothing", r.returncode == 0 and not (d / "lesson.vtt").exists(), r.stdout[-300:] + r.stderr[-300:])
    r = subprocess.run([sys.executable, __file__, "--render", str(d), "--script", str(d / "script.json"), "--only", "lesson"], capture_output=True, text=True)
    T.check("cli writes .vtt + transcript", r.returncode == 0 and (d / "lesson.vtt").exists() and (d / "lesson.transcript.txt").exists(), r.stderr[-300:])
    T.done()


def main():
    ap = R.common_args(__doc__, "cuts: lesson,general,short")
    ap.add_argument("--render"); ap.add_argument("--episode", help="default: the timings', else S1E01"); ap.add_argument("--script")
    a = ap.parse_args(); R.set_debug(a)
    if a.selftest:
        return selftest()
    if not a.render:
        ap.error("--render is required")
    rd = Path(a.render); a.episode = R.episode_of(a.episode, rd / "timings.json", *(rd / f"{c}-mix.json" for c in ("lesson", "general", "short")))
    script = R.jload(a.script or EPISODES / a.episode / "script.json"); tim = R.jload(rd / "timings.json"); bad = 0
    for cut in (sorted(R.only_set(a)) if a.only else list(script["scripts"])):
        mp = rd / f"{cut}-mix.json"
        if not mp.exists():
            print(f"{cut}: no {mp.name} — skipped"); continue
        res, vtt, tr, ass = build(cut, script, R.jload(mp), tim)
        print(f"captions {cut}: {res['cues']} cues · {len(res['over_cps'])} over {CPS_MAX:.0f} cps · {len(res['errors'])} errors")
        for x in res["over_cps"][:10]:
            print("  SLOW", x)
        for e in res["errors"]:
            print("  ERROR", e)
        bad += bool(res["errors"])
        if not (a.dry_run or a.preview):
            (rd / f"{cut}.vtt").write_text(vtt, encoding="utf-8"); (rd / f"{cut}.transcript.txt").write_text(tr, encoding="utf-8")
            if ass:
                (rd / "short.ass").write_text(ass, encoding="utf-8")
            R.jsave(rd / f"{cut}.captions.json", res)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
