"""HSF (18 Dec 2026; any episode: EPT, D-147): plans an episode's host shots for the kit. S1E01, from host.json `episode` — S01 and S24 (Lesson + General, cam_lesson 16:9 + cam_short 9:16)
and SS1's Nani cut-in (Short, corner inset over the day-15 disc). No Blender here: it reads the cut's timeline the same way
tools/look-dev/shots.py does (script.json + word timings, whole frames on the cut's timeline), places each spoken line's WAV in the
shot, makes the viseme track from the line's own word timings (Thoma via timing.py in R1b; any timings.json of that shape works),
and writes one job per (shot, cut, cam): out/ep/<shot>-<cut>-<cam>/job.json + visemes.json + line.wav.
Owner docs: build/studio-playbook.md §5b (host) · docs/episode-spec.md §5 (voice.json, timings.json) · spec: host.json `episode`.
Any other episode: episodes/<EP>.json beside this file = {"id", "shots", + only what differs from S1E01's sizes, cams, inset, lights};
its jobs go to out/ep/<EP>/ and its timings default to tools/s1e01-animatic/ep/<EP>/. Nothing there touches S1E01's hashes or folders.
The voice is never made or changed here (R1b's voice_parler.py makes it); the kit only reads it.
Usage (normally through `python m1b.py ep …`):
  python episode.py [--episode S1E03] --timings T.json (--voice V.json | --wav-dir DIR) [--only S01] [--cut lesson] [--cam short] [--preview] [--dry-run] [--debug]
EDIT: values live in host.json `episode`; REPO below finds the repo clone."""
import argparse, hashlib, importlib.util, json, os, re, sys

KIT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(KIT, "out", "ep")
sys.path.insert(0, KIT)

SPEC = json.load(open(os.path.join(KIT, "host.json"), encoding="utf-8"))
EPS = SPEC["episode"]


def set_episode(ep, spec=None):
    """Point the planner at an episode (S1E01 = host.json's own). `spec` = its file, for tests."""
    global EPS, OUT
    first = SPEC["episode"]
    if ep == first["id"]:
        EPS, OUT = first, os.path.join(KIT, "out", "ep"); return EPS
    p = spec or os.path.join(KIT, "episodes", ep + ".json")
    if not os.path.isfile(p):
        sys.exit(f"[ep] {ep} has no host shots yet: {p} is missing (README § Episode host shots)")
    own = json.load(open(p, encoding="utf-8"))
    if own.get("id") != ep or not own.get("shots"):
        sys.exit(f"[ep] {p} needs \"id\": \"{ep}\" and \"shots\"")
    EPS = {**first, **own, **{k: {**first[k], **own.get(k, {})} for k in ("sizes", "cams", "inset", "lights")}}
    OUT = os.path.join(KIT, "out", "ep", ep)
    return EPS


def find_repo(given=None):
    """The repo clone that holds content/E/episodes (EDIT: or set BIO_REPO). Works from the repo's tools/m1b-host and from
    Studio home tools\\m1b-host (then Studio home repo\\biology-studio)."""
    cands = [given, os.environ.get("BIO_REPO"), os.path.join(KIT, "..", "..")]
    d = KIT
    for _ in range(5):
        d = os.path.dirname(d); cands.append(os.path.join(d, "repo", "biology-studio"))
    for c in cands:
        if c and os.path.isdir(os.path.join(c, "content", "E", "episodes", EPS["id"])):
            return os.path.abspath(c)
    sys.exit("[ep] repo clone not found: pass --repo or set BIO_REPO")


def shots_module(repo):
    """tools/look-dev/shots.py (system-Python half): its timeline() is the one rule for where a shot starts and how many frames it has."""
    p = os.path.join(repo, "tools", "look-dev", "shots.py")
    sys.path.insert(0, os.path.dirname(p))
    spec = importlib.util.spec_from_file_location("lookdev_shots", p); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    if EPS["id"] != "S1E01":
        m.set_episode(EPS["id"])
    return m


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:16] if p and os.path.exists(p) else None


def line_wav(lid, voice, wav_dir):
    """voice.json (R1b, docs/episode-spec.md §5: lines{id}.file, relative to voice.json) or a folder of <line id>.wav (the scratch voice)."""
    if voice:
        V = json.load(open(voice, encoding="utf-8"))
        ln = (V.get("lines") or {}).get(lid)
        if not ln:
            sys.exit(f"[ep] {lid} is not in {voice}")
        p = ln["file"] if os.path.isabs(ln["file"]) else os.path.join(os.path.dirname(voice), ln["file"])
        return p, {"model": (V.get("voice") or {}).get("model"), "speaker": (V.get("voice") or {}).get("speaker"), "seed": ln.get("seed")}
    return os.path.join(wav_dir, lid + ".wav"), {"model": "scratch (wav dir)", "dir": wav_dir}


def expr_track(rule, words, dur):
    """host.json expression entries: {t: s} or {word: regex} (the first shot word that matches, at its onset + `after`), or {end: s before the end}."""
    out = []
    for e in rule:
        if "t" in e:
            t = e["t"]
        elif "end" in e:
            t = dur - e["end"]
        else:
            w = next((w for w in words if re.fullmatch(e["word"], w[0].strip(".,?!:;'\"").lower())), None)
            if not w:
                print(f"[ep] expression word {e['word']!r} not spoken in this shot → skipped"); continue
            t = w[1] + e.get("after", 0.0)
        out.append({"t": round(max(0.0, min(dur - 0.1, t)), 3), "expr": e["expr"]})
    out.sort(key=lambda x: x["t"])
    if not out or out[0]["t"] > 0:
        out.insert(0, {"t": 0.0, "expr": rule[0]["expr"] if rule else "warm"})
    return out


def book_times(b, words, dur):
    """→ [open start, open end] in shot seconds; [0, 0] = book stays as built (closed or open, `state`)."""
    if b.get("state") != "opens":
        return [0.0, 0.0]
    w = next((w for w in words if re.fullmatch(b["at_word"], w[0].strip(".,?!:;'\"").lower())), None) if b.get("at_word") else None
    t0 = w[1] + b.get("after", 0.0) if w else b.get("at_s", dur * 0.5)
    t0 = max(0.05, min(dur - b.get("dur_s", 0.4) - 0.1, t0))
    return [round(t0, 3), round(t0 + b.get("dur_s", 0.4), 3)]


def jobs_wanted(only=None, cut=None, cam=None):
    for sid, s in EPS["shots"].items():
        if sid.startswith("_") or (only and sid not in only.split(",")):
            continue
        for c in s["cuts"]:
            if cut and c != cut:
                continue
            for k in s["cams"]:
                if cam and k != cam:
                    continue
                yield sid, c, k


def plan(sid, cut, cam, a, SH, repo):
    import numpy as np
    import lipsync  # read_wav, write_wav, visemes — one viseme rule for the M1b test shot and the episode (numpy: the kit's bio env)
    S = EPS["shots"][sid]; fps = SPEC["video"]["fps"]
    info = SH.shot_info(cut, sid, a.timings)
    if not info:
        sys.exit(f"[ep] {sid} is not in the {cut} cut")
    dur, frames, t_shot = info["dur"], info["frames"], info["start"]
    n_audio = int(round(dur * lipsync.SR))
    mix, words, voice_info, srcs = np.zeros(n_audio, dtype=np.float32), [], {}, {}
    for ln in info["lines"]:
        p, voice_info = line_wav(ln["id"], a.voice, a.wav_dir)
        if not os.path.exists(p):
            sys.exit(f"[ep] no WAV for {ln['id']}: {p}")
        au, sr = lipsync.read_wav(p)
        if sr != lipsync.SR:  # EDIT: one rate for the shot track (Thoma = 44.1 kHz) — linear resample is fine for visemes + a review mix
            au = np.interp(np.arange(0, len(au), sr / lipsync.SR), np.arange(len(au)), au).astype(np.float32)
        at = int(round((ln["s"] - t_shot) * lipsync.SR)); seg = au[: max(0, n_audio - at)]
        mix[at:at + len(seg)] += seg
        words += [[w, t0 - t_shot, t1 - t_shot] for w, t0, t1 in ln["words"]]
        srcs[ln["id"]] = {"wav": p, "sha": sha(p), "at_s": round(ln["s"] - t_shot, 3), "words": len(ln["words"])}
    if not words:
        sys.exit(f"[ep] {sid} {cut}: no word timings in {a.timings} — run tools/episode/timing.py first")
    cam_d = dict(EPS["cams"][cam]); size = EPS["sizes"][cam]
    from_s = S.get("from_s", 0.0) if cam == "inset" else 0.0      # SS1: the cut-in start (host.json episode.shots.SS1.from_s; shots.json says ~1.5 s)
    secs = frames / fps                                           # Blender's frame count = the cut's whole frames (shots.py rule)
    spec_v = {"video": {"fps": fps, "seconds": secs}}
    vis = lipsync.visemes(mix, lipsync.SR, [{"w": w, "ph": "", "t0": t0, "t1": t1} for w, t0, t1 in words], spec_v, 0.0)
    key = S.get("key", "warm")
    tag = f"{sid}-{cut}-{cam}"; d = os.path.join(OUT, tag)
    job = {"spec": 1, "tag": tag, "episode": EPS["id"], "shot": sid, "cut": cut, "cam": cam, "fps": fps, "seconds": round(dur, 4),
           "frames": frames, "render_from": 1 + int(round(from_s * fps)), "from_s": from_s, "shot_start_s": round(t_shot, 4),
           "video": {"seconds": secs, "design": size["design"], "ship": size["ship"], "preview": size["preview"],
                     "shots": [dict(cam_d, id=cam, start_s=0.0, end_s=secs)],
                     "expression_track": expr_track(S.get("expr", []), words, dur), "book_open_s": book_times(S.get("book", {}), words, dur)},
           "book": S.get("book", {}), "key": key, "lights": EPS["lights"].get(key) or SPEC["lights"], "quality": S.get("quality"), "frame_box_gate": cam_d.get("full_body", True),
           "inset": EPS.get("inset") if cam == "inset" else None,
           "timings": {"file": os.path.abspath(a.timings), "sha": sha(a.timings), "method": json.load(open(a.timings, encoding="utf-8")).get("method")},
           "voice": dict(voice_info, file=os.path.abspath(a.voice) if a.voice else None, scratch=not a.voice, lines=srcs),
           "words": [[w, round(t0, 3), round(t1, 3)] for w, t0, t1 in words], "dir": d}
    if a.dry_run:
        print(f"[ep] {tag}: {dur:.2f} s = {frames} frames from {t_shot:.2f} s on the {cut} timeline · lines {list(srcs)} · "
              f"render frames {job['render_from']}-{frames} · book {job['video']['book_open_s']} · key {key} → {d}")
        return job
    os.makedirs(d, exist_ok=True)
    lipsync.write_wav(os.path.join(d, "line.wav"), mix, lipsync.SR)
    json.dump({"fps": fps, "frames": vis}, open(os.path.join(d, "visemes.json"), "w"), indent=0)
    json.dump(job, open(os.path.join(d, "job.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    if a.debug:
        print(f"[ep] {tag}", json.dumps({k: job[k] for k in ("seconds", "frames", "render_from")}), job["video"]["expression_track"])
    print(f"[ep] {tag}: {dur:.2f} s, {frames} frames, lines {list(srcs)}{' (SCRATCH voice)' if not a.voice else ''} → {os.path.relpath(d, KIT)}")
    return job


def add_args(ap):
    ap.add_argument("--episode", default="S1E01", help="S1E01 (host.json) or an id with a file in episodes/")
    ap.add_argument("--host-spec", help=argparse.SUPPRESS)      # tests: an episode file outside episodes/
    ap.add_argument("--timings", help="timings.json (docs/episode-spec.md §5; R1b: the final Thoma timings). Default: the animatic's")
    ap.add_argument("--voice", help="voice.json from voice_parler.py (R1b). Without it: --wav-dir")
    ap.add_argument("--wav-dir", help="folder of <line id>.wav (default: Studio home tools\\s1e01-animatic\\audio = the scratch voice)")
    ap.add_argument("--cut", choices=["lesson", "general", "short"])
    ap.add_argument("--cam", choices=["lesson", "short", "inset"])
    ap.add_argument("--repo", help="repo clone (default: found from here, or BIO_REPO)")


def resolve(a):
    set_episode(a.episode, a.host_spec)
    repo = find_repo(a.repo); sub = [] if a.episode == "S1E01" else ["ep", a.episode]
    a.timings = a.timings or os.path.join(repo, "tools", "s1e01-animatic", *sub, "timings.json")
    for f in (a.timings, a.voice):      # EPT: line ids are alike in every episode, so a forgotten --episode must not pass
        if f and os.path.isfile(f):
            ep = json.load(open(f, encoding="utf-8")).get("episode") or "S1E01"
            if ep != a.episode and not (f == a.timings and "s1e01-animatic" in os.path.abspath(f)):
                sys.exit(f"[ep] {f} is {ep}'s, not {a.episode}'s")
    if not a.voice and not a.wav_dir:
        sh_ = os.path.dirname(os.path.dirname(repo)) if os.path.basename(os.path.dirname(repo)) == "repo" else os.path.join(KIT, "..", "..")
        a.wav_dir = os.path.join(sh_, "tools", "s1e01-animatic", *sub, "audio")
    return repo, shots_module(repo)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    add_args(ap)
    ap.add_argument("--only", help="shot ids, e.g. S01 or S01,SS1")
    for f in ("--dry-run", "--debug", "--preview"):
        ap.add_argument(f, action="store_true")
    a = ap.parse_args()
    repo, SH = resolve(a)
    for sid, cut, cam in jobs_wanted(a.only, a.cut, a.cam):
        plan(sid, cut, cam, a, SH, repo)


if __name__ == "__main__":
    main()
