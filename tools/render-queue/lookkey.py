"""Per-shot look key for the render queue (RQ, D-123 l). Owner doc: tools/render-queue/README.md.
The look key is a hash of everything tools/look-dev/shots.py reads for ONE shot that changes its picture: the shot's render.json entry
(without `overlay`, cameras resolved to the one camera), the shared trace (only if the shot uses it), env_seed, its shots.json entry, its
scene files and other data files (`files`), its length, line starts and label onsets, camera, samples, seed, grade, R1A_TUNE and the
render code THIS SHOT USES (codescope.py, EPT D-147): a builder made for another episode or another shot does not change it.
Not in it: frame size, fps, step, preview, and what another shot shows — so 720p gate stills match a 1080p final.
One thing reaches later shots: shots are cut on the cut's timeline, so a line whose length changes can make a later shot one frame
longer or shorter, and then that shot's key changes too. Earlier shots never change.
The full shots.py scene_hash() goes into the manifest beside it (H7).
  python tools/render-queue/lookkey.py --shot S13 --cut lesson --cam lesson [--episode S1E03] [--timings FILE] [--debug]     print one key (and its parts)"""
import contextlib, hashlib, importlib.util, io, json, os, sys
from pathlib import Path

import codescope

FINAL_METHODS = {"ctc", "tts"}   # tools/episode/timing.py methods good enough for a final voice ("energy" is approximate)


def load_shots(path, episode="S1E01"):
    """Import a shots.py by path (system Python: no bpy, so only its data functions work), pointed at one episode.
    m.of(ep) gives the same code pointed at another episode (its own copy of the module, loaded once)."""
    path = Path(path).resolve()
    sys.path.insert(0, str(path.parent))
    try:
        spec = importlib.util.spec_from_file_location("rq_shots", path)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
    finally:
        sys.path.remove(str(path.parent))
    if episode != "S1E01":
        m.set_episode(episode)
    m.loaded_code, have = m.code_hash(), {episode: m}

    def of(ep):
        if ep not in have:
            x = load_shots(path, ep)
            if not (x.EP / "render.json").is_file():
                raise ValueError(f"episode {ep} has no render.json in {x.EP}")
            x.of, x.loaded_code = m.of, m.loaded_code
            have[ep] = x
        return have[ep]
    m.of = of
    return m


def inputs(SH, timings=None):
    """Every file a key depends on (for a cheap 'did anything change' test)."""
    try:      # the extra files of render.json `files`
        more = sorted({SH.REPO / f for s in SH.jload(SH.EP / "render.json")["shots"].values() if isinstance(s, dict) for f in s.get("files", [])})
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        more = []
    return [SH.EP / "render.json", SH.EP / "shots.json", SH.EP / "script.json", Path(timings or SH.TIMINGS),
            *(SH.HERE.parent / f for f in ("shots.py", "scene.py", "disc.py")), *sorted(SH.SCENES.glob("*.json")), *more]


def signature(SH, timings=None):
    out = []
    for p in inputs(SH, timings):
        try:
            st = p.stat()
            out.append((str(p), st.st_mtime_ns, st.st_size))
        except OSError:
            out.append((str(p), 0, 0))
    return tuple(out) + (os.environ.get("R1A_TUNE", ""),)


def uses_trace(segs):
    """shots.py reads trace for the marked cell, the earlier cells, the 'entry' ring and a camera fitted to the cell."""
    def has_ring(r, kind):
        return kind in json.dumps(r) if r else False
    return any(g.get("cell") is not None or g.get("ghosts") or has_ring(g.get("ring"), "entry") or g["_cam"].get("fit") == "cell" for g in segs)


def parts(SH, cut, shot, cam, samples, seed, timings=None):
    """The readable ingredients of the key (dict), or raises KeyError / ValueError when the shot is not a rendered shot of the cut."""
    spec, info = SH.shot_spec(cut, shot), SH.shot_info(cut, shot, timings)
    if spec is None or info is None:
        raise ValueError(f"{shot} is not a rendered shot of the {cut} cut")
    R = SH.jload(SH.EP / "render.json")
    segs = []
    for g in spec["segs"]:
        s = {k: v for k, v in g.items() if k not in ("cam_lesson", "cam_short")}
        s["_cam"] = SH.cam_of(g, cam)
        segs.append(s)
    rest = {k: v for k, v in spec.items() if k not in ("segs", "overlay")}
    build = SH.build_of(shot, spec)
    files = {n: hashlib.sha256(SH.text_bytes(SH.SCENES / f"{n}.json")).hexdigest()
             for n in sorted({"sc-E00.01.04"} | {g["scene"] for g in segs if g.get("scene")} if build == "embryo" else {g["scene"] for g in segs if g.get("scene")})}
    files.update({f: hashlib.sha256((SH.REPO / f).read_bytes()).hexdigest() for f in spec.get("files", [])})      # what else a builder reads (render.json `files`, paths in the repo)
    more = getattr(SH, "EXTRA_LAYERS", {}).get(build)
    return {**({"layers": more} if more else {}), "shot": shot, "cam": cam, "segs": segs, "rest": rest, "trace": R.get("trace") if uses_trace(segs) else None, "env_seed": R.get("env_seed"),
            "meta": info["meta"], "scenes": files, "frames": info["frames"], "lines": [[ln["id"], round(ln["s"] - info["start"], 3)] for ln in info["lines"]],
            "labels": info["labels"], "onsets": info["onset"], "samples": samples, "seed": seed, "grade": [SH.S.GRADE, SH.S.AGX_LOOK],
            "tune": os.environ.get("R1A_TUNE", ""), "dur": round(info["dur"], 3), "build": build, "code": codescope.code_of(SH, build, segs)}


def look_key(SH, cut, shot, cam, samples, seed, timings=None):
    p = parts(SH, cut, shot, cam, samples, seed, timings)
    return hashlib.sha256(json.dumps(p, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")).hexdigest()


def wrong_episode(SH, timings):
    """The reason when this timings file is another episode's (no `episode` field = S1E01). Line ids are alike in every episode."""
    try:
        t = SH.jload(Path(timings))
        ep = (t.get("episode") if isinstance(t, dict) else None) or "S1E01"
    except (OSError, ValueError):
        return None      # unreadable: said elsewhere
    return None if ep == SH.EPISODE else f"these timings are {ep}'s voice, not {SH.EPISODE}'s ({timings})"


def final_voice_problem(SH, cut, timings):
    """None when `timings` is the cut's final voice, else the reason it is not. shots.py quietly uses planned lengths for a line that has
    no timing, so every line of the cut must be there."""
    if not timings:
        return "needs the final voice timings (--timings FILE); only drafts may use the scratch voice"
    p = Path(timings)
    if not p.is_file():
        return f"timings file not found: {p}"
    if Path(SH.TIMINGS).is_file() and SH.text_bytes(p) == SH.text_bytes(SH.TIMINGS):
        return "these are the animatic's scratch-voice timings, not the final voice"
    try:
        t = SH.jload(p)
        lines = t["lines"]
        need = [ln["id"] for ln in SH.jload(SH.EP / "script.json")["scripts"][cut]]
        miss = [i for i in need if not (isinstance(lines.get(i), dict) and lines[i].get("w"))]
        nolen = [i for i in need if i not in miss and type(lines[i].get("measured_s")) not in (int, float)]
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        return f"timings file can't be read ({e.__class__.__name__}: {e})"
    if wrong_episode(SH, p):
        return wrong_episode(SH, p)
    if t.get("method") not in FINAL_METHODS:
        return f"timings made with method {t.get('method')!r}; the final voice needs {' or '.join(sorted(FINAL_METHODS))} (tools/episode/timing.py)"
    if miss:
        return f"timings miss {len(miss)} line(s) of the {cut} cut: {', '.join(miss[:6])}"
    if nolen:
        return f"timings have no line length (measured_s) for {len(nolen)} line(s) of the {cut} cut ({', '.join(nolen[:6])}): shots.py --timings needs it"
    return None


def all_errors(SH, timings=None):
    """shots.py --check for every shot. One shot with data it can't read stops that check, so then each shot is checked alone."""
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            return SH.check(timings)
        except Exception:  # noqa: BLE001
            errs, real = [], SH.timeline
        try:
            for cut in SH.cuts():
                for s in real(cut, timings):
                    SH.timeline = lambda c, t=None, cut=cut, i=s["id"]: [x for x in real(c, t) if c == cut and x["id"] == i]
                    try:
                        errs += SH.check(timings)
                    except Exception as e:  # noqa: BLE001
                        errs.append(f"{cut} {s['id']}: its data can't be read ({e.__class__.__name__}: {e})")
        finally:
            SH.timeline = real
    return errs


def data_errors(errs, cut, shot):
    """The lines of all_errors() about this shot (direct mode does not run the check)."""
    return [e for e in errs if e.startswith((f"{cut} {shot} ", f"{cut} {shot}:", f"{shot}:", "trace "))]


def main():
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shot", "--only", dest="shot", required=True)
    ap.add_argument("--episode", default="S1E01")
    ap.add_argument("--cut", default="lesson"); ap.add_argument("--cam", default="lesson"); ap.add_argument("--timings")
    ap.add_argument("--samples", type=int, default=128); ap.add_argument("--seed", type=int, default=17); ap.add_argument("--debug", action="store_true")
    a = ap.parse_args()
    SH = load_shots(Path(__file__).resolve().parents[1] / "look-dev" / "shots.py", a.episode)
    if a.debug:
        print(json.dumps(parts(SH, a.cut, a.shot, a.cam, a.samples, a.seed, a.timings), indent=1, ensure_ascii=False, default=str))
    print(look_key(SH, a.cut, a.shot, a.cam, a.samples, a.seed, a.timings))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
