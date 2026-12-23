#!/usr/bin/env python3
"""chapters.vtt from ideas[] + the measured pauses (R1T; D-107, D-108 d; docs/episode-spec.md §3 + §5): one WebVTT cue per idea, titled
with the idea's `title`; cue k runs from the previous idea's pause point (0 for the first) to this idea's `pause_at` from <cut>-mix.json
— never from the builder's planned `_break`. Also writes <cut>.chapters.txt (`0:00 Title` lines for the YouTube description; YouTube
wants the first at 0:00 and ≥ 3 chapters of ≥ 10 s). Lesson cuts only — Shorts have no ideas and never pause.
Usage: python tools/episode/chapters.py --mix <render>/lesson-mix.json [--script content/E/episodes/S1E01/script.json] [--out <render>]
         [--only S1E01.L.i01,…  (report only)] [--debug] [--dry-run] [--preview (print, write nothing)]
       python tools/episode/chapters.py --selftest
Reports planned vs measured per idea (Δ s). Exit 1 if an idea has no measured pause or a cue would be < 1 s."""
import sys
from pathlib import Path
import rtools as R

EPISODES = R.REPO / "content/E/episodes"; DEFAULT_SCRIPT = EPISODES / "S1E01/script.json"


def build(script, mix):
    cut = mix["cut"]; ideas = (script.get("ideas") or {}).get(cut, [])
    meas = {r["id"]: r for r in mix.get("ideas", [])}
    errs, cues, t0 = [], [], 0.0
    if not ideas:
        errs.append(f"{cut}: no ideas[] (Shorts have no chapters)")
    for k, I in enumerate(ideas):
        last = k == len(ideas) - 1
        m = meas.get(I["id"], {})
        if last:
            t1 = float(mix["dur_s"])
        elif "pause_at" in m:
            t1 = float(m["pause_at"])
        else:
            errs.append(f"{I['id']}: no measured pause in the mix"); continue
        if t1 - t0 < 1.0:
            errs.append(f"{I['id']}: cue {t0:.2f}–{t1:.2f} s shorter than 1 s")
        cues.append({"id": I["id"], "title": I["title"], "start": round(t0, 3), "end": round(t1, 3),
                     "planned": I.get("_break"), "delta": None if last or I.get("_break") is None else round(t1 - float(I["_break"]), 3)})
        t0 = t1
    vtt = "WEBVTT\n\n" + "".join(f"{c['id']}\n{R.vtt_ts(c['start'])} --> {R.vtt_ts(c['end'])}\n{c['title']}\n\n" for c in cues)
    txt = "".join(f"{R.yt_ts(c['start'])} {c['title']}\n" for c in cues)
    if cues and (len(cues) < 3 or any(c["end"] - c["start"] < 10 for c in cues)):
        errs.append("YouTube chapters need ≥ 3 cues of ≥ 10 s")
    return {"cut": cut, "cues": cues, "errors": errs}, vtt, txt


def selftest():
    import subprocess
    T = R.Selftest("chapters"); d = T.tmp
    script = {"ideas": {"lesson": [dict(id="A.L.i01", title="Three layers", _break=49.3), dict(id="A.L.i02", title="The groove", _break=88.3),
                                   dict(id="A.L.i03", title="First cells in")]}}
    mix = {"cut": "lesson", "dur_s": 140.0, "ideas": [{"id": "A.L.i01", "pause_at": 51.2}, {"id": "A.L.i02", "pause_at": 90.4}, {"id": "A.L.i03", "last": True}]}
    res, vtt, txt = build(script, mix)
    T.check("one cue per idea, no errors", len(res["cues"]) == 3 and not res["errors"], res)
    T.check("cue ends = measured pause_at, not _break (D-108 d)", [c["end"] for c in res["cues"]] == [51.2, 90.4, 140.0], res["cues"])
    T.check("contiguous: each cue starts at the previous pause", [c["start"] for c in res["cues"]] == [0.0, 51.2, 90.4])
    T.check("planned vs measured Δ reported", res["cues"][0]["delta"] == 1.9, res["cues"][0])
    T.check("WebVTT shape", vtt.startswith("WEBVTT\n\nA.L.i01\n00:00:00.000 --> 00:00:51.200\nThree layers\n"), vtt[:120])
    T.check("YouTube list starts at 0:00", txt.splitlines()[0] == "0:00 Three layers" and txt.splitlines()[1] == "0:51 The groove", txt)
    bad = {"cut": "lesson", "dur_s": 140.0, "ideas": [{"id": "A.L.i01", "pause_at": 51.2}]}
    T.check("missing measured pause → error", any("no measured pause" in e for e in build(script, bad)[0]["errors"]))
    T.check("Short (no ideas) → error", build({"ideas": {}}, {"cut": "short", "dur_s": 50})[0]["errors"])
    R.jsave(d / "s.json", script); R.jsave(d / "lesson-mix.json", mix)
    r = subprocess.run([sys.executable, __file__, "--mix", str(d / "lesson-mix.json"), "--script", str(d / "s.json"), "--out", str(d), "--dry-run"], capture_output=True, text=True)
    T.check("cli --dry-run writes nothing", r.returncode == 0 and not (d / "lesson.chapters.vtt").exists(), r.stderr[-300:])
    r = subprocess.run([sys.executable, __file__, "--mix", str(d / "lesson-mix.json"), "--script", str(d / "s.json"), "--out", str(d)], capture_output=True, text=True)
    T.check("cli writes .vtt + .txt", r.returncode == 0 and (d / "lesson.chapters.vtt").exists() and (d / "lesson.chapters.txt").exists(), r.stderr[-300:])
    T.done()


def main():
    ap = R.common_args(__doc__, "idea ids (report only)")
    ap.add_argument("--mix"); ap.add_argument("--episode", help="default: the mix's, else S1E01"); ap.add_argument("--script"); ap.add_argument("--out")
    a = ap.parse_args(); R.set_debug(a)
    if a.selftest:
        return selftest()
    if not a.mix:
        ap.error("--mix is required")
    a.episode = R.episode_of(a.episode, a.mix)
    mix = R.jload(a.mix); res, vtt, txt = build(R.jload(a.script or EPISODES / a.episode / "script.json"), mix)
    only = R.only_set(a)
    for c in res["cues"]:
        if not only or c["id"] in only:
            print(f"{c['id']}  {R.yt_ts(c['start'])}–{R.yt_ts(c['end'])}  {c['title']}  (Δ vs _break {c['delta']} s)")
    for e in res["errors"]:
        print("ERROR", e)
    if not (a.dry_run or a.preview or res["errors"]):   # nothing written when the cues are wrong (no empty Short file)
        out = Path(a.out or Path(a.mix).parent)
        (out / f"{mix['cut']}.chapters.vtt").write_text(vtt, encoding="utf-8"); (out / f"{mix['cut']}.chapters.txt").write_text(txt, encoding="utf-8")
        R.jsave(out / f"{mix['cut']}.chapters.json", res)
    sys.exit(1 if res["errors"] else 0)


if __name__ == "__main__":
    main()
