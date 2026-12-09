#!/usr/bin/env python3
"""F: copy + hash check (R1T inventory; R1 end duty, D-110 d; RULES H7): copies one version's published files — master, renditions,
the version's own side files (<cut>-v<NN>.chapters.vtt, .vtt, .transcript.txt, .ass — renditions.py `side_files`) and the manifest —
to the backup drive and verifies each copy's size + sha256 against the manifest. Refuses a version whose render check failed or still
waits on the learning designer's sign-off (render_check.signed_off, playbook §2, H2). Never overwrites a different file at the target
(same hash → already there, skipped); writes <manifest>.copy.json with what was copied and verified. Marks the manifest
`published: true` only when every file verified (render_check.py then refuses to rewrite it).
Usage: python tools/episode/publish_copy.py --manifest <render>/publish/manifest-lesson-v01.json --to F:\\BiologyStudio\\renders\\E\\S1E01
         [--only master,720p] [--preview (list only)] [--debug] [--dry-run]
       python tools/episode/publish_copy.py --selftest"""
import json, shutil, sys, time
from pathlib import Path
import rtools as R

def plan(man, mpath):
    src = Path(mpath).parent; cut = man["cut"]; items = []
    m = man.get("master") or {}
    if m:
        items.append(("master", src / m["file"], m.get("sha256"), m.get("bytes")))
    for r in man.get("renditions", []):
        items.append((r["rung"], src / r["file"], r.get("sha256"), r.get("bytes")))
    for suf, s in (man.get("side_files") or {}).items():
        items.append((suf, src / s["file"], s.get("sha256"), s.get("bytes")))
    items.append(("manifest", Path(mpath), None, None))
    return items


def run(mpath, to, only=None, dry=False, preview=False):
    man = R.jload(mpath); to = Path(to); rep = {"manifest": Path(mpath).name, "to": str(to), "at": time.strftime("%Y-%m-%d %H:%M"), "files": [], "errors": []}
    rc = man.get("render_check") or {}
    recheck = rc.get("complete") and rc.get("ok") and not rc.get("pending") and all(v.get("human") != "fail" for v in (rc.get("items") or {}).values())
    if not (rc.get("signed_off") and recheck):   # the stored flag is recomputed, not trusted (G-Learn r3 NIT)
        rep["errors"].append("render check not passed and signed off (render_check.py, then --sign) — not published"
                             + (f"; pending: {rc.get('pending')}" if rc.get("pending") else ""))
    if man.get("errors"):   # renditions' own errors (preview shots, mixed sizes, loudness, MB/min …) block publishing (G-Eng r2)
        rep["errors"].append(f"manifest has {len(man['errors'])} error(s) from renditions.py — not published: " + "; ".join(man["errors"][:3]))
    items = plan(man, mpath)
    if only:
        items = [i for i in items if i[0] in only or i[0] == "manifest"]
    for key, p, sha, size in items:
        if not p.exists():
            rep["errors"].append(f"{key}: source missing {p}"); continue
        if key != "manifest" and sha and R.sha256(p) != sha:
            rep["errors"].append(f"{key}: source {p.name} does not match the manifest hash"); continue
    if rep["errors"] or dry or preview:
        for key, p, _, _ in items:
            print(("DRY " if dry or preview else "NOT COPIED ") + f"{key:10} {p.name} → {to / p.name}")
        return rep
    to.mkdir(parents=True, exist_ok=True)
    # the manifest is copied last, after it is marked published
    for key, p, sha, size in items:
        if key == "manifest":
            continue
        want = sha or R.sha256(p); dst = to / p.name
        if dst.exists():
            if R.sha256(dst) == want:
                rep["files"].append({"file": p.name, "status": "already there", "sha256": want}); continue
            rep["errors"].append(f"{dst} exists with other content — never overwritten (H7)"); continue
        shutil.copy2(p, dst)
        ok = dst.stat().st_size == p.stat().st_size and R.sha256(dst) == want
        rep["files"].append({"file": p.name, "status": "copied" if ok else "MISMATCH", "bytes": dst.stat().st_size, "sha256": want})
        if not ok:
            rep["errors"].append(f"{p.name}: copy does not verify")
    if not rep["errors"]:
        if not man.get("published"):
            man["published"] = True; man["published_at"] = rep["at"]; man["published_to"] = str(to); R.jsave(mpath, man)
        dst = to / Path(mpath).name
        if dst.exists() and R.sha256(dst) != R.sha256(mpath):
            rep["errors"].append(f"{dst} exists with other content — never overwritten (H7)")
        else:
            shutil.copy2(mpath, dst); ok = R.sha256(dst) == R.sha256(mpath)
            rep["files"].append({"file": dst.name, "status": "copied" if ok else "MISMATCH"})
            if not ok:
                rep["errors"].append("manifest copy does not verify")
    R.jsave(str(mpath) + ".copy.json", rep)
    return rep


def selftest():
    T = R.Selftest("publish_copy"); d = T.tmp; src = d / "pub"; src.mkdir()
    for f, b in (("lesson-master-v01.mp4", b"M" * 1000), ("lesson-v01-720p.mp4", b"R" * 500)):
        (src / f).write_bytes(b)
    (src / "lesson-v01.chapters.vtt").write_text("WEBVTT\n", encoding="utf-8")
    man = {"cut": "lesson", "version": "01", "master": {"file": "lesson-master-v01.mp4", "sha256": R.sha256(src / "lesson-master-v01.mp4"), "bytes": 1000},
           "renditions": [{"file": "lesson-v01-720p.mp4", "rung": "720p", "sha256": R.sha256(src / "lesson-v01-720p.mp4"), "bytes": 500}], "published": False,
           "side_files": {"chapters.vtt": {"file": "lesson-v01.chapters.vtt", "sha256": R.sha256(src / "lesson-v01.chapters.vtt")}},
           "render_check": {"ok": True, "pending": ["MM8"], "signed_off": False}}
    mp = src / "manifest-lesson-v01.json"; R.jsave(mp, man)
    rep = run(mp, d / "U")
    T.check("unsigned render check → refused, nothing copied", any("signed off" in e for e in rep["errors"]) and not (d / "U").exists(), rep)
    man["render_check"] = {"ok": True, "complete": True, "pending": [], "signed_off": True, "items": {}}; man["errors"] = ["720p: 13.0 MB/min > 12 (H8)"]; R.jsave(mp, man)
    hand = json.loads(json.dumps(man)); hand["errors"] = []; hand["render_check"]["complete"] = False; R.jsave(src / "hand.json", hand)
    rep = run(src / "hand.json", d / "U")
    T.check("signed_off flag set by hand on a partial check → refused", any("signed off" in e for e in rep["errors"]) and not (d / "U").exists(), rep)
    rep = run(mp, d / "U")
    T.check("signed off but renditions recorded errors → refused", any("from renditions.py" in e for e in rep["errors"]) and not (d / "U").exists(), rep)
    man["errors"] = []; R.jsave(mp, man)
    rep = run(mp, d / "F", dry=True)
    T.check("dry run copies nothing", not (d / "F").exists() and not rep["errors"], rep)
    rep = run(mp, d / "F")
    names = sorted(x["file"] for x in rep["files"])
    T.check("master + rendition + chapters + manifest copied and verified", not rep["errors"] and names == sorted(
        ["lesson-master-v01.mp4", "lesson-v01-720p.mp4", "lesson-v01.chapters.vtt", "manifest-lesson-v01.json"]), rep)
    T.check("manifest marked published, copy report written", R.jload(mp)["published"] is True and Path(str(mp) + ".copy.json").exists())
    rep = run(mp, d / "F")
    T.check("re-run: same files are 'already there', no error", not rep["errors"] and all(x["status"] == "already there" for x in rep["files"] if x["file"].endswith(".mp4")), rep)
    v2 = json.loads(json.dumps(man).replace("v01", "v02")); v2["published"] = False
    for f, b in (("lesson-master-v02.mp4", b"m" * 900), ("lesson-v02-720p.mp4", b"r" * 400), ("lesson-v02.chapters.vtt", b"WEBVTT\n\nchanged\n")):
        (src / f).write_bytes(b)
    v2["master"].update(sha256=R.sha256(src / "lesson-master-v02.mp4")); v2["renditions"][0].update(sha256=R.sha256(src / "lesson-v02-720p.mp4"))
    v2["side_files"]["chapters.vtt"]["sha256"] = R.sha256(src / "lesson-v02.chapters.vtt"); R.jsave(src / "manifest-lesson-v02.json", v2)
    rep = run(src / "manifest-lesson-v02.json", d / "F")
    T.check("v02 publishes beside v01 in the same folder (own chapters)", not rep["errors"] and (d / "F/lesson-v02.chapters.vtt").exists()
            and (d / "F/lesson-v01.chapters.vtt").read_text(encoding="utf-8") == "WEBVTT\n", rep)
    (d / "G").mkdir(); (d / "G" / "lesson-v01-720p.mp4").write_bytes(b"X" * 500)
    R.jsave(mp, man)
    rep = run(mp, d / "G")
    T.check("a different file at the target is never overwritten (H7)", any("never overwritten" in e for e in rep["errors"]) and (d / "G" / "lesson-v01-720p.mp4").read_bytes() == b"X" * 500, rep)
    (src / "lesson-v01-720p.mp4").write_bytes(b"Z" * 500)
    rep = run(mp, d / "H")
    T.check("a source that no longer matches its manifest hash → error, nothing copied", rep["errors"] and not (d / "H").exists(), rep)
    T.done()


def main():
    ap = R.common_args(__doc__, "keys: master,720p,…")
    ap.add_argument("--manifest"); ap.add_argument("--to")
    a = ap.parse_args(); R.set_debug(a)
    if a.selftest:
        return selftest()
    if not a.manifest or not a.to:
        ap.error("--manifest and --to are required")
    rep = run(a.manifest, a.to, R.only_set(a), a.dry_run, a.preview)
    for f in rep["files"]:
        print(f"{f['status']:13} {f['file']}")
    for e in rep["errors"]:
        print("ERROR", e)
    sys.exit(1 if rep["errors"] else 0)


if __name__ == "__main__":
    main()
