#!/usr/bin/env python3
"""Render queue runner (RQ, D-123): renders the episodes' shots one after another on the laptop GPU through tools/look-dev/shots.py (direct mode),
with a gate check per shot, resume after a crash, a temperature pause and a live page. Owner doc: tools/render-queue/README.md.
  rq.py --run [--until-empty] [--only S13,S14]        start, or go on after a stop, crash or restart
  rq.py --add job.json                                add one job (or drop the file into <Studio home>/render-queue/inbox)
  rq.py --add --cut short --kind still --timings F    add every shot of a cut (--shot, --cam, --size, --at, --step, --priority); cut `primer` = S02b,S02c,S02d
      [--episode S1E03] with --add and --gate: S1E01 is the default. Finals render at 720p (RS1, D-147; S1E01 1080p); --size 1080 for a hero shot
  rq.py --gate S13 --cut lesson --cam lesson --look <id of the stills> --by G-Art --verdict pass --log "<review-log line>"
  rq.py --status · --pause [--now] · --resume · --stop [--now] · --retry ID · --remove ID
  every command: --home DIR (or BIO_STUDIO_HOME) · --dry-run (writes nothing) · --debug · --only ID · --preview (with --add: half size, few samples)
  rq.py --selftest
The runner is the only writer of state.json; every other command leaves a file for it. It never writes handoff/queue.json and adds no
scheduled task (RULES I10). Exit: 0 done / stopped · 1 ended by an error · 2 wrong use · 3 refused to start."""
import argparse, contextlib, json, os, queue, re, shutil, statistics, subprocess, sys, threading, time, uuid, zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "tools" / "episode"), str(ROOT / "tools" / "live")]
import live as L              # noqa: E402  hub + atomic write
import lookkey as K           # noqa: E402
import rtools as R            # noqa: E402  sha256, concat_line, versions
import sensors as X           # noqa: E402  GPU temperature, other programs, lock, keep-awake, child clean-up
from shots_render import CLIP_CRF  # noqa: E402

# EDIT: settings. A file <Studio home>/render-queue/settings.json with any of these keys wins over this table (no repo edit needed).
SETTINGS = {
    # EDIT: heat. pause_c, resume_c and kill_c are the owner's settings decision (RQ.q1, RQC): change them only with the owner's OK.
    "pause_c": 82,            # EDIT: RQC.q1 (owner, 18 Dec 2026; was 84, RQ.q1): GPU at or over this → heat pause at the end of the range (7 °C under the ~89 °C slowdown point)
    "resume_c": 72,           # EDIT: RQC.q1 (was 74): … go on only at or under this, and only after cool_min_s
    "kill_c": 86,             # EDIT: RQC.q1 (was 88, only 1 °C under the slowdown point, now 3 °C under; R1b's SS4 reached 89): at or over this the range is stopped at once (also a heat pause)
    "cool_min_s": 90,         # EDIT: RQC: after a heat pause wait at least this long, counted from when Blender stopped, AND until resume_c; 60–120 s (never under COOL_FLOOR_S on the real GPU)
    "busy_pct": 25,           # RQ.q2: another program using this share of the GPU …
    "busy_for_s": 20,         # … for this long → pause
    "quiet_for_s": 300,       # … and go on after this long without it
    "busy_apps": ["photoshop.exe", "afterfx.exe", "adobe premiere pro.exe", "illustrator.exe", "lightroom.exe", "blender.exe"],  # these count from busy_app_pct
    "busy_app_pct": 5,
    "min_free_gb": 30,        # Studio home drive (D-110 d)
    "range_s": 120,           # seconds of rendering per Blender start = about how long a pause can take, and the most work a crash can lose
    "range_max": 60,          # frames
    "open_file_s": 60,        # a file of the shot is open in another program → try again after this long
    "stall_s": 900,           # no new frame for this long → the range counts as failed
    "gate_min_px": 720,       # gate verdicts need stills at least this big (their shorter side)
    "ready_warn": 3,          # D-123 d: warn when fewer shots are ready
    "copy_to": "F:/StudioBackup/renders",   # D-110 d; its parent folder must exist (a missing drive is a warning)
    "unthrottle": True,       # RS1 (D-147): Windows slows a background Blender 2–3 times (EcoQoS); the queue switches that off for the Blender it starts. Same picture
    "settled": ["S1E01"],     # EDIT: published episodes (EPT, D-147): a finished job of theirs is never taken back by itself when code or data changes; --add the shot again to render it anew
    "night_h": 8,
    "poll_s": 2,
}
KINDS = ("final", "still", "draft")
ENGINE = {"final": "cycles", "still": "cycles", "draft": "eevee"}
GATES = ("G-Art", "G-Sci")
CUTS = ("short", "lesson", "general")
PRIMER = ("S02b", "S02c", "S02d")          # S1E01's Lesson shots that render first (the primer is not a cut in shots.py); other episodes: primer_of()
FINAL_SIZE, FINAL_SIZE_OF = "720", {"S1E01": "1080"}     # EDIT: size of a final (RS1.q1, D-147: 720p from S1E03 on, 1.7–2.1 times faster; the published video is 720p). One hero shot in 1080p: --add --shot S13 --size 1080
AT = "0.1,0.5,0.9"                         # EDIT: gate stills, shares of the shot
GUESS = {"cycles": 4.0, "eevee": 1.0}      # s/frame before anything is measured
# what the runner adds to a job (everything else in it is the job itself)
RUN_KEYS = {"status", "added", "fails", "total_fails", "why", "done_frames", "total", "wall_s", "timed", "start_s", "changed", "look_key", "frame_key",
            "finished", "finished_t", "copied", "copy_at", "halve", "wait_t", "waits"}
COOL_FLOOR_S = 60     # RQC: a run on the real GPU refuses a cool_min_s under this (the queue must never go on seconds after a heat pause)
GIVE_UP = 60          # turns in a row with a file or drive that can't be used, then --until-empty ends with an error
DEBUG = False


class Refuse(Exception):
    """A reason the owner can act on."""


def now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def say(*m):
    print(time.strftime("%H:%M:%S"), *m, flush=True)


def dbg(*m):
    if DEBUG:
        print("[rq]", *m, file=sys.stderr, flush=True)


def jread(p, default=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def jwrite(p, d):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    if not L.write_atomic(p, json.dumps(d, ensure_ascii=False, indent=1) + "\n"):
        raise PermissionError(13, "another program has this file open", str(p))


def find_home(arg):
    if arg or os.environ.get("BIO_STUDIO_HOME"):
        h = Path(arg or os.environ["BIO_STUDIO_HOME"]).resolve()
        if not h.is_dir():
            raise Refuse(f"Studio home {h} does not exist")
        return h
    for p in ROOT.parents:
        if (p / "handoff").is_dir() and (p / "repo").is_dir():
            return p
    raise Refuse("Studio home not found (a folder with handoff/ and repo/): use --home or BIO_STUDIO_HOME")


def settings(base, fake):
    """SETTINGS + settings.json. fake=False (the real GPU sensors) also refuses a cool-down under COOL_FLOOR_S; fake=True only for test
    sensors and for commands that only read (--status, --gate)."""
    s = dict(SETTINGS)
    p = base / "settings.json"
    try:
        own = jread(p, {})
    except ValueError as e:
        raise Refuse(f"{p} is not valid JSON ({e})")
    if not isinstance(own, dict):
        raise Refuse(f"{p} must be one JSON object")
    for k, v in own.items():
        if k not in s:
            raise Refuse(f"{p}: unknown setting {k!r}")
        if isinstance(v, bool) != isinstance(s[k], bool) or not isinstance(v, (int, float) if isinstance(s[k], int) else type(s[k])):
            raise Refuse(f"{p}: {k} has the wrong type")
        if not isinstance(v, bool) and isinstance(v, (int, float)) and not v >= 0:
            raise Refuse(f"{p}: {k} must be 0 or more")
        s[k] = v
    if not all(isinstance(e, str) and re.fullmatch(r"S\d+E\d+", e) for e in s["settled"]):
        raise Refuse(f"{p}: settled must be a list of episode ids like S1E01, not {s['settled']}")
    s["busy_apps"] = [str(a).lower() for a in s["busy_apps"]]
    s["range_max"] = max(1, int(s["range_max"]))
    if not s["resume_c"] < s["pause_c"] <= s["kill_c"]:
        raise Refuse("settings: resume_c must be under pause_c, and kill_c not under pause_c")
    if not fake and s["cool_min_s"] < COOL_FLOOR_S:
        raise Refuse(f"settings: cool_min_s {s['cool_min_s']} is under {COOL_FLOOR_S} s: the GPU would go on seconds after a heat pause (RQC)")
    return s


def settings_or_old(base, old, warn, fake):
    try:
        s = settings(base, fake)
        warn.pop("settings", None)
        return s
    except (Refuse, OSError) as e:
        warn["settings"] = f"{e}. The last good settings stay in use."
        return old


# ------------------------------------------------------------------------------------------------------------------- PNG check
def png_problem(path, size):
    """None for a whole PNG of this size with a picture in it, else the reason (half-written, damaged, wrong size, all black)."""
    try:
        b = Path(path).read_bytes()
    except OSError as e:
        return f"can't be read ({e.__class__.__name__})"
    if b[:8] != b"\x89PNG\r\n\x1a\n":
        return "not a PNG"
    at, idat, hdr, end = 8, [], None, False
    while at + 12 <= len(b):
        n, typ = int.from_bytes(b[at:at + 4], "big"), b[at + 4:at + 8]
        data, crc = b[at + 8:at + 8 + n], b[at + 8 + n:at + 12 + n]
        if len(crc) < 4 or zlib.crc32(typ + data) != int.from_bytes(crc, "big"):
            return "damaged or half-written"
        if typ == b"IHDR":
            hdr = data
        elif typ == b"IDAT":
            idat.append(data)
        elif typ == b"IEND":
            end = True
            break
        at += 12 + n
    if not (hdr and len(hdr) == 13 and idat and end):
        return "half-written"
    w, h = int.from_bytes(hdr[:4], "big"), int.from_bytes(hdr[4:8], "big")
    depth, colour, lace = hdr[8], hdr[9], hdr[12]
    if (w, h) != tuple(size):
        return f"{w}x{h}, not {size[0]}x{size[1]}"
    try:
        raw = zlib.decompress(b"".join(idat))
    except zlib.error:
        return "damaged picture data"
    row = 1 + (w * {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(colour, 0) * depth + 7) // 8
    if not lace and len(raw) != h * row:
        return "picture data cut short"
    if not lace and colour in (0, 2) and not any(raw[i * row + 1:(i + 1) * row].strip(b"\0") for i in range(h)):
        return "all black"
    return None


# ------------------------------------------------------------------------------------------------------------------------ jobs
def need_int(j, k, lo, hi):
    v = j.get(k)
    if type(v) is not int or not lo <= v <= hi:
        raise Refuse(f"{k} must be a whole number {lo}..{hi}, not {v!r}")


def check_job(SH, j, home):
    """Fill the defaults and check one job; returns the clean job or raises Refuse."""
    if not isinstance(j, dict):
        raise Refuse("a job is one JSON object")
    known = {"id", "episode", "cut", "shot", "cam", "kind", "frames", "at", "step", "size", "samples", "seed", "priority", "timings", "preview", "note"}
    if set(j) - known:
        raise Refuse(f"unknown key(s): {', '.join(sorted(set(j) - known))}")
    j = {**dict.fromkeys(("frames", "at", "step", "size", "samples", "priority", "timings")), "episode": "S1E01", "seed": 17, "preview": False, **j}
    if not re.fullmatch(r"S\d+E\d+", str(j["episode"])):
        raise Refuse(f"episode is like S1E03, not {j['episode']!r}")
    try:
        SH = SH.of(j["episode"])
    except (ValueError, OSError) as e:
        raise Refuse(str(e))
    kind, cut, shot = j.get("kind"), j.get("cut"), j.get("shot")
    if kind not in KINDS:
        raise Refuse(f"kind must be {', '.join(KINDS)}, not {kind!r}")
    if cut not in CUTS:
        raise Refuse(f"cut must be {', '.join(CUTS)} (the primer is Lesson shots {', '.join(primer_of(SH))}), not {cut!r}")
    if not isinstance(shot, str) or shot not in SH.shots_of(cut):
        raise Refuse(f"{shot!r} is not a 3D shot of the {cut} cut (host shots and 2D diagrams are not rendered here); known: {', '.join(SH.shots_of(cut))}")
    j["cam"] = j.get("cam") or SH.cams_of(cut)[0]
    if j["cam"] not in SH.cams_of(cut):
        raise Refuse(f"the {cut} cut has camera {' or '.join(SH.cams_of(cut))}, not {j['cam']!r}")
    if type(j["preview"]) is not bool:
        raise Refuse("preview is true or false")
    if kind == "final" and j["preview"]:
        raise Refuse("a final has no preview: use kind draft")
    small = kind == "draft" or j["preview"]
    if j["size"] is None:
        j["size"] = std_size(SH, j)
    if not (isinstance(j["size"], list) and len(j["size"]) == 2 and all(type(v) is int and 16 <= v <= 4096 and v % 2 == 0 for v in j["size"])):
        raise Refuse(f"size is [width, height], even numbers 16..4096, not {j['size']!r}")
    w, h = SH.RES[j["cam"]]["720"]
    if abs(j["size"][0] / j["size"][1] / (w / h) - 1) > 0.02:
        raise Refuse(f"size {j['size']} does not have the camera's shape ({w}:{h})")
    if j["samples"] is None:
        j["samples"] = (SH.SAMPLES_PREVIEW if small else SH.SAMPLES)[ENGINE[kind]]
    j["step"] = 1 if j["step"] is None else j["step"]
    need_int(j, "samples", 1, 4096)
    need_int(j, "seed", 0, 2 ** 31 - 1)
    need_int(j, "step", 1, SH.FPS)
    if j["priority"] is not None:
        need_int(j, "priority", 0, 999)
    if kind != "draft" and j["step"] != 1:
        raise Refuse("step is for drafts only")
    if j["timings"] is not None:
        if not isinstance(j["timings"], str) or not j["timings"]:
            raise Refuse("timings is a file path")
        j["timings"] = str((home / j["timings"]).resolve())      # an absolute path stays as it is
        if not Path(j["timings"]).is_file():
            raise Refuse(f"timings file not found: {j['timings']}")
        if Path(j["timings"]) != Path(SH.TIMINGS).resolve() and K.wrong_episode(SH, j["timings"]):
            raise Refuse(K.wrong_episode(SH, j["timings"]))
    if kind != "draft":
        why = K.final_voice_problem(SH, cut, j["timings"])
        if why:
            raise Refuse(why)
    if kind == "still":
        if j["frames"] is not None:
            raise Refuse("a still job takes `at`, not `frames`")
        j["at"] = str(j["at"] or AT)
        try:
            ok = all(0 <= float(x) <= 1 for x in j["at"].split(","))
        except ValueError:
            ok = False
        if not ok:
            raise Refuse(f"at is shares of the shot, e.g. {AT}, not {j['at']!r}")
    elif j["at"] is not None:
        raise Refuse("`at` is for still jobs")
    f = j["frames"]
    if f is not None:
        n = SH.shot_info(cut, shot, j["timings"])["frames"]
        if not (isinstance(f, list) and len(f) == 2 and all(type(v) is int for v in f) and 1 <= f[0] <= f[1] <= n):
            raise Refuse(f"frames is [first, last] inside 1..{n}, not {f!r}")
        if kind == "final":
            if f != [1, n]:
                raise Refuse(f"a final is always the whole shot: frames {f} but the shot has 1..{n} (leave frames out)")
            j["frames"] = None      # the whole shot, also when the voice timings change its length
    if j.get("id") is None:
        j["id"] = f"{j['episode']}-{cut}-{shot}-{j['cam']}-{kind}" + ("-preview" if j["preview"] else "") + ("" if j["size"] == std_size(SH, j) else f"-{j['size'][0]}x{j['size'][1]}")
    if not isinstance(j["id"], str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}", j["id"]):
        raise Refuse(f"id {j['id']!r}: letters, digits, . _ - only, 80 at most")
    return j


def std_size(SH, j):
    """FINAL_SIZE for finals, 720p for gate stills, half of 720p for drafts and previews (as shots.py --preview)"""
    s = list(SH.RES[j["cam"]][FINAL_SIZE_OF.get(j["episode"], FINAL_SIZE) if j["kind"] == "final" else "720"])
    return [v // 4 * 2 for v in s] if j["kind"] == "draft" or j["preview"] else s


def primer_of(SH):
    """The Lesson's primer shots, in order: the 3D shots of its lines of kind `primer`."""
    if SH.EPISODE == "S1E01":
        return PRIMER
    return tuple(dict.fromkeys(ln["shot"] for ln in SH.jload(SH.EP / "script.json")["scripts"].get("lesson", []) if ln.get("kind") == "primer" and SH.shot_spec("lesson", ln["shot"])))


def frames_wanted(SH, j):
    """The frame numbers of a job, worked out by shots.py's own rule."""
    SH = SH.of(j["episode"])
    n = SH.shot_info(j["cut"], j["shot"], j["timings"])["frames"]
    return SH.wanted(argparse.Namespace(at=j["at"], frames=j["frames"], step=j["step"]), n)


def group_dir(j):
    return f"{j['cut']}-cam_{j['cam']}-{j['kind']}-{j['size'][0]}x{j['size'][1]}" + ("-preview" if j["preview"] else "")


def keys(SH, j):
    """(look key, frame key). Frames may only be mixed inside one frame key: look + engine + size + step."""
    SH = SH.of(j["episode"])
    lk = K.look_key(SH, j["cut"], j["shot"], j["cam"], j["samples"], j["seed"], j["timings"])
    return lk, frame_key(SH, lk, j)


def frame_key(SH, look, j):
    return R.sha_text(look, ENGINE[j["kind"]], json.dumps(j["size"]), j["step"], SH.FPS)


def rank(j, order):
    """Default order (D-123 d). A job's own priority goes first (lower first; none = 100), then kind, then what the Professor watches first."""
    ep = [int(x) for x in re.findall(r"\d+", j["episode"])]
    at, primer = order[j["episode"], j["cut"], j["shot"]]
    part = 0 if j["cut"] == "short" else 1 if j["cut"] == "lesson" and primer else 2 if j["cut"] == "lesson" else 3
    return (100 if j["priority"] is None else j["priority"], KINDS.index(j["kind"]), ep, part, j["cam"] != SH_FIRST_CAM[j["cut"]], at, j["id"])


SH_FIRST_CAM = {"short": "short", "lesson": "lesson", "general": "lesson"}


class edit_order(dict):
    """(episode, cut, shot) → (its place in the cut, is it a primer shot); an episode is read when its first job asks for it."""

    def __init__(self, SH):
        super().__init__()
        self.SH = SH

    def __missing__(self, k):
        try:
            sh = self.SH.of(k[0])
            self.update({(k[0], c, s["id"]): (i, c == "lesson" and s["id"] in primer_of(sh)) for c in sh.cuts() for i, s in enumerate(sh.timeline(c))})
        except (ValueError, KeyError, TypeError, OSError):
            pass      # data that can't be read now: last, and asked again next time
        return self.get(k, (999, False))


# ----------------------------------------------------------------------------------------------------------------------- gates
def gate_rows(base):
    """gates.jsonl, one line per verdict; a damaged line is skipped (no pass is better than a wrong pass)."""
    out = []
    try:
        text = (base / "gates.jsonl").read_text(encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return out
    for line in text.splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if isinstance(r, dict) and r.get("by") in GATES and r.get("verdict") in ("pass", "fail") and isinstance(r.get("look_key"), str):
            out.append(r)
    return out


def same_shot(r, j):
    return all(r.get(k) == j[k] for k in ("episode", "cut", "shot", "cam"))


def gate_missing(rows, j, look):
    """Gates still needed for this look of the shot: the newest verdict per gate counts."""
    last = {r["by"]: r["verdict"] for r in rows if same_shot(r, j) and r["look_key"] == look}
    return [f"{g} (failed)" if last.get(g) == "fail" else g for g in GATES if last.get(g) != "pass"]


# ----------------------------------------------------------------------------------------------------------------------- store
class Store:
    """Folders + files under <Studio home>/render-queue. Only the Runner calls save()."""

    def __init__(self, home):
        self.home, self.base = home, home / "render-queue"
        self.out = home / "renders" / "queue"      # one folder per episode in it
        self.inbox, self.control = self.base / "inbox", self.base / "control"

    def load(self):
        seen = False
        for name in ("state.json", "state.bak.json"):
            try:
                s = jread(self.base / name)
            except ValueError:
                s = None
                seen = True
                print(f"WARN {name} is damaged", flush=True)
            if isinstance(s, dict) and isinstance(s.get("jobs"), dict):
                return s
        if seen:
            raise Refuse(f"{self.base / 'state.json'} and its copy can't be read: move them away and add the jobs again (finished frames are kept and reused)")
        return {"spec": 1, "jobs": {}, "now": {}, "refused": []}

    def save(self, s):
        s["saved"] = now()
        p = self.base / "state.json"
        with contextlib.suppress(ValueError, OSError):
            if jread(p) is not None:
                shutil.copy2(p, self.base / "state.bak.json")
        jwrite(p, s)

    def flag(self, name):
        return (self.control / name).exists()

    def set_flag(self, name, on=True):
        p = self.control / name
        if on:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(now(), encoding="utf-8")
        else:
            p.unlink(missing_ok=True)

    def drop(self, d):
        """Leave one inbox file for the runner (complete before it gets its .json name)."""
        self.inbox.mkdir(parents=True, exist_ok=True)
        name = f"{time.time_ns()}-{uuid.uuid4().hex[:6]}"
        tmp = self.inbox / (name + ".part")
        tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, self.inbox / (name + ".json"))

    def heat(self, since):
        """Heat pauses that ended since a moment (heat.jsonl: start, peak, end, wait; RQC)."""
        try:
            with open(self.base / "heat.jsonl", "rb") as f:
                f.seek(0, 2)
                f.seek(max(0, f.tell() - 200_000))
                text = f.read().decode("utf-8", errors="replace")
        except FileNotFoundError:
            return []
        out = []
        for line in text.splitlines():
            with contextlib.suppress(ValueError, KeyError, TypeError, AttributeError):
                r = json.loads(line)
                if r["t1"] >= since and all(k in r for k in ("start", "end", "peak_c", "wait_s")):
                    out.append(r)
        return out

    def events(self, since):
        """The time line since a moment (one line a minute, so the last 600 kB hold several days)."""
        out = []
        try:
            with open(self.base / "events.jsonl", "rb") as f:
                f.seek(0, 2)
                f.seek(max(0, f.tell() - 600_000))
                text = f.read().decode("utf-8", errors="replace")
        except FileNotFoundError:
            return out
        for line in text.splitlines():
            try:
                e = json.loads(line)
                if e["t1"] >= since and e["t0"] <= e["t1"] and e["kind"] in ("render", "pause", "idle"):
                    out.append(e)
            except (ValueError, KeyError, TypeError):
                pass
        return out


# ---------------------------------------------------------------------------------------------------------------------- runner
class Runner:
    def __init__(self, SH, store, sens, blender, only=None, until_empty=False, live_dir=None):
        self.SH, self.st, self.X, self.blender, self.only, self.until_empty = SH, store, sens, blender, only, until_empty
        self.live = Path(live_dir or L.OUT)
        self.cfg = settings(store.base, bool(sens.fake))
        self.s = None
        self.good = {}            # (path, mtime, size) → is the PNG whole
        self.kcache = {}
        self.order = edit_order(SH)
        self.span = None          # running entry of events.jsonl: [kind, why, job, t0]
        self.copies, self.copied, self.halt_copy = queue.Queue(), queue.Queue(), threading.Event()
        self.busy_since = self.quiet_since = None
        self.busy = False
        self.warn = {}
        self.taken = set()        # inbox files read, not yet safe in state.json
        self.errs = {}            # shots.py --check per voice file: (signature, lines)
        self.logs = {}            # look key per finished record of a shots-log
        self.shown, self.page_at = None, 0.0

    # ---- bookkeeping
    def event(self, kind, why="", job=""):
        """Time line for the morning summary: what the runner did, from when to when (a new line at least every minute)."""
        t = time.time()
        if self.span:
            k, w, jb, t0 = self.span
            if (k, w, jb) == (kind, why, job) and t - t0 < 60:
                return
            with contextlib.suppress(OSError), open(self.st.base / "events.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps({"kind": k, "why": w, "job": jb, "t0": round(t0, 1), "t1": round(t, 1)}, ensure_ascii=False) + "\n")
        self.span = [kind, why, job, t] if kind else None

    def save(self, **cur):
        """Write state.json and the page; while nothing but the frame number changes, only every 4 s."""
        what, t = (cur.get("state"), cur.get("job"), cur.get("why")), time.time()
        if what == self.shown and t - self.page_at < 4:
            return
        self.shown, self.page_at = what, t
        self.s["now"] = {"newest": (self.s.get("now") or {}).get("newest"), **cur, "pid": os.getpid(), "at": now(), "t": t, "temp": self.X.temp(),
                         "warn": list(self.warn.values()), "only": sorted(self.only) if self.only else None, "cool": self.cool_view(t)}
        ok = self.save_state()
        try:
            import page as P
            P.write(self.live, view(self.SH, self.st, self.s, self.cfg, self))
            L.hub(self.live)
        except Exception as e:  # noqa: BLE001 — a page that can't be written must never stop a render
            dbg("page not written:", repr(e))
        return ok

    def save_state(self):
        """Never raises: a state file that another program holds open is a warning, and the next turn writes it."""
        try:
            self.st.save(self.s)
        except OSError as e:
            if "state" not in self.warn:
                say(f"WARN {e}")
            self.warn["state"] = "The queue can't write its state file: another program has it open, or the drive has a problem. It tries again."
            self.shown = None
            return False
        self.warn.pop("state", None)
        for p in sorted(self.taken):         # in their order; M1: job files go only when what they asked for is on the disk
            with contextlib.suppress(OSError):
                p.unlink()
        self.taken = {p for p in self.taken if p.exists()}
        return True

    def cached(self, j):
        """[signature, job text, keys, data errors or None]: worked out again only when an input file or the job changed."""
        sig, spec = K.signature(self.SH.of(j["episode"]), j["timings"]), json.dumps({k: v for k, v in j.items() if k not in RUN_KEYS}, sort_keys=True)
        hit = self.kcache.get(j["id"])
        if not hit or hit[:2] != [sig, spec]:
            hit = self.kcache[j["id"]] = [sig, spec, keys(self.SH, j), None]
        return hit

    def data_errors(self, j):
        hit = self.cached(j)
        if hit[3] is None:
            k = (j["episode"], j["timings"])
            if self.errs.get(k, (None,))[0] != hit[0]:
                self.errs[k] = (hit[0], K.all_errors(self.SH.of(j["episode"]), j["timings"]))
            hit[3] = K.data_errors(self.errs[k][1], j["cut"], j["shot"])
        return hit[3]

    # ---- inbox
    def ingest(self):
        """Take the job files in. A crash at any moment leaves each job in its file or in state.json; a file read twice does no harm."""
        new = [p for p in sorted(self.st.inbox.glob("*.json")) if p not in self.taken]
        for p in new:
            try:
                d = json.loads(p.read_text(encoding="utf-8-sig"))
            except (ValueError, OSError) as e:
                with contextlib.suppress(OSError):
                    if time.time() - p.stat().st_mtime > 10:     # younger: perhaps still being written
                        self.refuse(p, f"can't be read ({e})")
                continue
            try:
                if isinstance(d, dict) and len(d) == 1 and set(d) <= {"retry", "remove"}:
                    self.command(d)
                else:
                    self.add(check_job(self.SH, d, self.st.home))
                self.taken.add(p)
            except Refuse as e:
                self.refuse(p, str(e), d.get("id") if isinstance(d, dict) else None)
            except Exception as e:  # noqa: BLE001 — one odd file must not stop the queue
                self.refuse(p, f"{e.__class__.__name__}: {e}")
        if self.taken:
            self.save_state()

    def refuse(self, p, why, jid=None):
        say(f"REFUSED {jid or p.name}: {why}")
        d = self.st.base / "refused"
        d.mkdir(parents=True, exist_ok=True)
        with contextlib.suppress(OSError):
            os.replace(p, d / p.name)
        self.s["refused"] = ([{"at": now(), "job": str(jid or p.name), "why": why}] + self.s.get("refused", []))[:20]

    def add(self, j):
        for o in self.s["jobs"].values():
            if o["id"] != j["id"] and o["episode"] == j["episode"] and group_dir(o) == group_dir(j) and o["shot"] == j["shot"]:
                raise Refuse(f"job {o['id']} already renders this shot, camera, kind and size: use the same id to replace it, or --remove it first")
        old = self.s["jobs"].get(j["id"], {})
        keep = {k: old[k] for k in ("wall_s", "timed", "look_key", "frame_key", "changed", "finished", "finished_t") if k in old} if group_dir(old or j) == group_dir(j) and [old.get(k) for k in ("episode", "shot")] == [j["episode"], j["shot"]] else {}
        self.s["jobs"][j["id"]] = {**j, **keep, "status": "queued", "added": now(), "fails": 0, "total_fails": 0, "why": "", "done_frames": 0, "total": len(frames_wanted(self.SH, j)), "copied": None}
        say(("REPLACED " if old else "ADDED ") + j["id"])

    def command(self, d):
        (what, jid), = d.items()
        if jid not in self.s["jobs"]:
            if what == "remove":      # also the second reading after a crash
                return say(f"REMOVED {jid} (it was already gone)")
            raise Refuse(f"no job {jid!r}")
        if what == "remove":
            self.s["jobs"].pop(jid)
            say(f"REMOVED {jid} (its frames stay on disk)")
        else:
            self.s["jobs"][jid].update(status="queued", fails=0, total_fails=0, why="", copied=None, halve=0, wait_t=0, waits=0)
            say(f"RETRY {jid}")

    # ---- frames on disk
    def group(self, j):
        return self.st.out / j["episode"] / group_dir(j)

    def shot_dir(self, j):
        return self.group(j) / "frames" / j["shot"]

    def clip_of(self, j):
        return self.group(j) / "clips" / f"{j['shot']}.mp4"

    def parts(self, j):
        """One file per rendered range: its anchors and Blender facts. A damaged one is dropped, so its frames render again."""
        out = []
        for p in sorted((self.shot_dir(j) / "parts").glob("*.json")):
            try:
                x = jread(p)
                x["anchors"]["frames"], x["blender"]["timing"]["frames"], x["wall_s"]  # noqa: B018
                out.append(x)
            except (ValueError, KeyError, TypeError):
                say(f"WARN {j['shot']}/{p.name} is damaged: its frames render again")
                p.unlink(missing_ok=True)
        return out

    def missing(self, j):
        have = {int(f) for x in self.parts(j) for f in x["anchors"]["frames"]}
        return [f for f in frames_wanted(self.SH, j) if f not in have or not self.frame_ok(self.shot_dir(j) / f"{f:05d}.png", j["size"])]

    def frame_ok(self, p, size):
        try:
            st = p.stat()
        except OSError:
            return False
        k = (str(p), st.st_mtime_ns, st.st_size)
        if k not in self.good:
            why = png_problem(p, size)
            self.good[k] = not why
            if why:
                say(f"WARN {p.parent.name}/{p.name} {why}: it renders again")
        return self.good[k]

    def prepare(self, j, look, fkey):
        """The shot's folder holds frames of one frame key only; anything else moves to old/ (never deleted, H7)."""
        d, ident = self.shot_dir(j), None
        if d.exists():
            with contextlib.suppress(ValueError):
                ident = jread(d / "key.json")
            if not isinstance(ident, dict) or ident.get("frame_key") != fkey:
                old = self.group(j) / "old" / f"{j['shot']}-{str((ident or {}).get('look_key', 'unknown'))[:8]}-{time.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:4]}"
                old.mkdir(parents=True)
                try:
                    if self.clip_of(j).exists():
                        os.replace(self.clip_of(j), old / self.clip_of(j).name)
                    os.replace(d, old / "frames")
                except OSError:
                    with contextlib.suppress(OSError):
                        old.rmdir()      # only when nothing was moved
                    raise
                say(f"{j['id']}: the look or the size changed, earlier frames moved to {old.relative_to(self.st.out)}")
                ident = None
        if not ident:
            jwrite(d / "key.json", {"frame_key": fkey, "look_key": look, "made": now()})
            j.update(wall_s=0, timed=0)

    def recover(self):
        """After a crash: a range that was checked but not fully moved in is finished; everything else in work/ is thrown away."""
        work = self.st.base / "work"
        for w in sorted(work.glob("*")) if work.exists() else []:
            with contextlib.suppress(ValueError, KeyError, TypeError, OSError):
                c = jread(w / "commit.json")
                if c and jread(self.st.out / c["dir"] / "key.json", {}).get("frame_key") == c["frame_key"]:
                    self.move_in(w, c)
                    say(f"RECOVERED frames {c['frames'][0]}–{c['frames'][-1]} of {Path(c['dir']).name}")
            shutil.rmtree(w, ignore_errors=True)
        for root in (self.st.base, self.st.out):      # half-written small files
            for p in root.rglob("*.tmp"):
                with contextlib.suppress(OSError):
                    p.unlink()
        for p in self.live.glob("render-queue.html.*.tmp"):
            with contextlib.suppress(OSError):
                p.unlink()

    def move_in(self, w, c):
        d = self.st.out / c["dir"]
        for f in c["frames"]:
            src = w / f"{f:05d}.png"
            if src.exists():
                os.replace(src, d / src.name)
        jwrite(d / "parts" / f"{c['frames'][0]:05d}-{c['frames'][-1]:05d}-{c['id']}.json", c["part"])

    # ---- choosing
    def look_over(self):
        """Work out every job's state now (voice, gate, changed look, finished). Returns the jobs that can render, best first."""
        rows, ready = gate_rows(self.st.base), []
        for j in self.s["jobs"].values():
            try:
                if j["status"] == "parked" or j.get("wait_t", 0) > time.time():
                    continue
                voice = None if j["kind"] == "draft" or j["status"] == "done" and j["episode"] in self.cfg["settled"] else K.final_voice_problem(self.SH.of(j["episode"]), j["cut"], j["timings"])
                if voice:
                    j.update(status="blocked", why=voice)
                    continue
                if j["status"] == "done" and j["episode"] in self.cfg["settled"]:
                    j["changed"] = False
                    continue
                look, fkey = self.cached(j)[2]
                j["changed"] = bool(j.get("frame_key")) and j["frame_key"] != fkey      # finished once, with another look
                if j["status"] == "done":
                    if not j["changed"] and not (j["kind"] == "final" and gate_missing(rows, j, look)):
                        continue      # a final whose newest verdict became a fail goes back to the gate; its frames stay
                    j.update(status="queued", copied=None)
                if j["changed"]:
                    j.update(done_frames=0, total=len(frames_wanted(self.SH, j)))
                if j["kind"] == "final":
                    miss = gate_missing(rows, j, look)
                    if miss:
                        other = j["changed"] or any(same_shot(r, j) and r["look_key"] != look for r in rows)
                        j.update(status="gate", why=f"waits for {' + '.join(miss)}" + (" (the look changed after an earlier verdict)" if other else ""))
                        continue
                err = self.data_errors(j)
                if err:
                    j.update(status="blocked", why="shots.py --check: " + "; ".join(err)[:300])
                    continue
                if j["status"] != "running":
                    j["status"] = "queued"
                    if not j["fails"]:
                        j["why"] = ""
                if not self.only or j["shot"] in self.only or j["id"] in self.only:
                    ready.append(j)
            except Exception as e:  # noqa: BLE001 — a job that can't be worked out waits; the others go on
                j.update(status="blocked", why=f"{e.__class__.__name__}: {e}"[:300])
        hot = [j for j in self.s["jobs"].values() if j.get("halve") and j["status"] != "done"]
        self.warn.pop("kill", None)
        if hot:
            self.warn["kill"] = f"The GPU reached {self.cfg['kill_c']} °C while rendering {', '.join(j['shot'] for j in hot[:3])}. The queue now renders shorter pieces. Check that the laptop gets enough air."
        return sorted(ready, key=lambda j: rank(j, self.order))

    # ---- pausing
    @property
    def hot(self):
        return bool(self.s and self.s.get("heat"))

    def heat_start(self, t, cause, job=""):
        """A heat pause begins (cause: pause_c or kill_c). Kept in state.json, so a restart keeps the cool-down."""
        h = self.s.get("heat")
        if h:
            h["peak_c"] = max(h["peak_c"], t)
            if cause == "kill_c":
                h["cause"], h["kills"] = "kill_c", h.get("kills", 0) + 1
            return h
        h = self.s["heat"] = {"t0": time.time(), "start": now(), "cause": cause, "job": job, "start_c": t, "peak_c": t, "stop_t": None, "kills": int(cause == "kill_c")}
        say(f"HEAT PAUSE at {t} °C ({cause} {self.cfg[cause]} °C{', ' + job if job else ''}) · cools at least {self.cfg['cool_min_s']:g} s and until {self.cfg['resume_c']} °C")
        return h

    def heat_tick(self, t, rendering=False):
        """Heat pause bookkeeping. It ends only when Blender has been stopped for cool_min_s AND the GPU reads resume_c or less."""
        c, h, tt = self.cfg, self.s.get("heat"), time.time()
        if not h:
            if t is not None and t >= c["pause_c"]:
                self.heat_start(t, "pause_c", self.span[2] if self.span and self.span[0] == "render" else "")
            return
        if t is not None:
            h["peak_c"] = max(h["peak_c"], t)
        if rendering:
            return                      # the range in progress goes on to its end (or kill_c stops it); the cool-down starts after it
        if h["stop_t"] is None:
            h["stop_t"] = tt
        cooled = tt - h["stop_t"]
        if t is None or t > c["resume_c"] or cooled < c["cool_min_s"]:
            return
        row = {"start": h["start"], "cause": h["cause"], "job": h["job"], "start_c": h["start_c"], "peak_c": h["peak_c"], "kills": h.get("kills", 0),
               "stopped": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(h["stop_t"])), "end": now(), "end_c": t, "wait_s": round(tt - h["t0"], 1),
               "cool_s": round(cooled, 1), "after_restart": cooled > 10 * max(c["cool_min_s"], COOL_FLOOR_S), "cool_min_s": c["cool_min_s"], "pause_c": c["pause_c"], "resume_c": c["resume_c"], "kill_c": c["kill_c"], "t0": round(h["t0"], 1), "t1": round(tt, 1)}
        with contextlib.suppress(OSError), open(self.st.base / "heat.jsonl", "a", encoding="utf-8") as f:
            f.write("\n" + json.dumps(row, ensure_ascii=False) + "\n")      # the first \n closes a line a crash cut short
        say(f"HEAT END at {t} °C · peak {h['peak_c']} °C · waited {row['wait_s']:.0f} s (cool-down {row['cool_s']:.0f} s, at least {c['cool_min_s']:g} s)")
        self.s["heat"] = None

    def cool_view(self, t=None):
        """What the page shows while a heat pause lasts, or None."""
        h = self.s.get("heat") if self.s else None
        if not h:
            return None
        t = t or time.time()
        left = None if h["stop_t"] is None else max(0.0, self.cfg["cool_min_s"] - (t - h["stop_t"]))
        return {"since": h["start"], "cause": h["cause"], "peak_c": h["peak_c"], "left_s": None if left is None else round(left), "min_s": self.cfg["cool_min_s"],
                "resume_c": self.cfg["resume_c"], "kills": h.get("kills", 0), "rendering": h["stop_t"] is None}

    def hold(self, rendering=False):
        """Why the queue should not render right now, or None. Temperature and other programs have a gap between stop and go;
        after a heat pause also a minimum cool-down (RQC)."""
        c, t = self.cfg, self.X.temp()
        self.heat_tick(t, rendering)
        self.watch_others()
        if self.st.flag("pause"):
            return "paused by you"
        if t is None:
            return "the GPU temperature can't be read"
        if self.hot:
            return f"GPU too hot: cooling down (pause at {c['pause_c']} °C, go on at {c['resume_c']} °C after at least {c['cool_min_s']:g} s)"
        if self.busy:
            return "another program is using the GPU"
        if shutil.disk_usage(self.st.home).free / 1e9 < c["min_free_gb"]:
            return f"under {c['min_free_gb']} GB free on the Studio home drive"
        return None

    def watch_others(self):
        t, o = time.time(), self.X.others()
        if o is None:
            self.warn["others"] = "The queue can't see what other programs use the GPU. Pause it yourself when you need the laptop."
            self.busy, self.busy_since = False, None
            return
        self.warn.pop("others", None)
        if is_busy(o, self.cfg):
            self.quiet_since, self.busy_since = None, self.busy_since or t
            self.busy |= t - self.busy_since >= self.cfg["busy_for_s"]
        else:
            self.busy_since, self.quiet_since = None, self.quiet_since or t
            if t - self.quiet_since >= self.cfg["quiet_for_s"]:
                self.busy = False

    # ---- one range
    def next_range(self, j, miss):
        """The first run of missing frames, cut to about range_s seconds of rendering."""
        n = max(1, min(self.cfg["range_max"], int(self.cfg["range_s"] / max(0.01, speed(self.s["jobs"].values(), j) or GUESS[ENGINE[j["kind"]]]))))
        n = max(1, n >> min(6, j.get("halve") or 0))      # every stop at kill_c halves the pieces of this job, so it still gets on
        if j["kind"] == "still":
            return miss[:n]
        out, left = [miss[0]], set(miss)
        while len(out) < n and out[-1] + j["step"] in left:
            out.append(out[-1] + j["step"])
        return out

    def command_for(self, j, fr, out):
        a = [*self.blender, "-b", "--factory-startup", "-noaudio", "--python-exit-code", "1", "-P", str(self.SH.HERE), "--", "--shot", j["shot"], "--cut", j["cut"],
             "--cam", j["cam"], "--engine", ENGINE[j["kind"]], "--res", str(j["size"][0]), str(j["size"][1]), "--samples", str(j["samples"]), "--seed", str(j["seed"])]
        if j["kind"] == "still":
            n = self.SH.of(j["episode"]).shot_info(j["cut"], j["shot"], j["timings"])["frames"]
            a += ["--at", ",".join(repr((f - 1) / max(1, n - 1)) for f in fr)]
        else:
            a += ["--frames", str(fr[0]), str(fr[-1]), "--step", str(j["step"])]
        return a + (["--timings", j["timings"]] if j["timings"] else []) + (["--episode", j["episode"]] if j["episode"] != "S1E01" else []) + ["--out", str(out)]

    def render(self, j, fr, look, fkey, done0):
        """Render frames `fr` into work/, check them, move them in. Returns None, "stopped" or what went wrong."""
        rid = uuid.uuid4().hex[:8]
        w = self.st.base / "work" / rid
        w.mkdir(parents=True)
        cmd = self.command_for(j, fr, w)
        self.X.full_speed = bool(self.cfg["unthrottle"])
        dbg(subprocess.list2cmdline(cmd))
        tail, got, t0 = [], [0, time.time()], time.time()
        stop = None
        try:
            try:
                p = self.X.child(cmd)
            except OSError as e:
                return f"Blender could not be started: {e}"

            def pump():
                for line in p.stdout:
                    tail.append(line.rstrip())
                    del tail[:-25]
                    if re.match(r"\[r1a\] \S+ \S+ frame \d+/\d+ ", line):
                        got[:] = [got[0] + 1, time.time()]
            th = threading.Thread(target=pump, daemon=True)
            th.start()
            try:
                while p.poll() is None and not stop:
                    self.hold(rendering=True)      # keeps the memory of heat and other programs up to date; acted on after this range
                    t = self.X.temp()
                    if self.st.flag("now") and (self.st.flag("pause") or self.st.flag("stop")):
                        stop = "stopped"
                        say("Range stopped at once; it renders again later")
                    elif t is not None and t >= self.cfg["kill_c"]:
                        stop = "stopped"
                        self.heat_start(t, "kill_c", j["id"])
                        j["halve"] = (j.get("halve") or 0) + 1
                        say(f"GPU at {t} °C (hard limit {self.cfg['kill_c']}): range stopped at once")
                    elif time.time() - got[1] > self.cfg["stall_s"]:
                        stop = f"no new frame for {self.cfg['stall_s']} s"
                    else:
                        self.event("render", "", j["id"])
                        self.save(state="rendering", job=j["id"], frame=done0 + got[0], total=j["total"])
                        with contextlib.suppress(subprocess.TimeoutExpired):
                            p.wait(self.cfg["poll_s"])
            finally:
                if p.poll() is None:
                    self.X.kill(p)
                th.join(10)
            if stop:
                return stop
            if p.returncode:
                return f"Blender exit {p.returncode}: " + (" | ".join([x for x in tail if x][-4:]) or "no output")[-400:]
            return self.accept(j, fr, look, fkey, w, rid, time.time() - t0)
        finally:
            shutil.rmtree(w, ignore_errors=True)

    def accept(self, j, fr, look, fkey, w, rid, wall):
        try:
            an, bl = jread(w / "anchors.json"), jread(w / "blender.json")
            have = {int(k) for k in an["frames"]}
            if [an["size"], an["shot"], an["cut"], an["cam"]] != [j["size"], j["shot"], j["cut"], f"cam_{j['cam']}"]:
                return f"anchors.json is for {an['shot']} {an['cut']} {an['cam']} {an['size']}"
            code, timing = bl["code_sha256"], bl["timing"]
            start = wall - timing["mean_s"] * timing["frames"]
        except (ValueError, KeyError, TypeError) as e:
            return f"anchors.json or blender.json missing or damaged ({e.__class__.__name__})"
        if keys(self.SH, j) != (look, fkey) or code != self.SH.loaded_code:      # the shot, the voice or the code was edited during the range
            say(f"{j['id']}: the look changed while it rendered, range thrown away")
            return "stopped"
        bad = {f: png_problem(w / f"{f:05d}.png", j["size"]) or (None if f in have else "no anchors") for f in fr}
        ok = [f for f in fr if not bad[f]]
        if ok:
            an["frames"] = {str(f): an["frames"][str(f)] for f in ok}
            c = {"id": rid, "dir": self.shot_dir(j).relative_to(self.st.out).as_posix(), "frame_key": fkey, "frames": ok,
                 "part": {"anchors": an, "blender": bl, "wall_s": round(wall, 1), "rendered": now()}}
            for f in ok:                                     # really on the disk before the commit note says so
                with open(w / f"{f:05d}.png", "rb+") as fh:
                    os.fsync(fh.fileno())
            jwrite(w / "commit.json", c)
            self.move_in(w, c)
            j.update(wall_s=round((j.get("wall_s") or 0) + wall, 1), timed=(j.get("timed") or 0) + len(ok), start_s=round(max(0.0, start), 1))
            self.newest(j, ok[-1])
        return "; ".join([f"frame {f}: {why}" for f, why in bad.items() if why][:3]) or None

    def newest(self, j, f):
        """One folder with the newest frames under unique names (live.py --shots skips a name it already has), and one picture for the page."""
        d = self.st.base / "newest"
        try:
            d.mkdir(exist_ok=True)
            name = d / f"{j['shot']}-{f:05d}-{j['cut']}-{j['kind']}-{uuid.uuid4().hex[:4]}.png"
            shutil.copyfile(self.shot_dir(j) / f"{f:05d}.png", name)
            for old in sorted(d.glob("*.png"), key=lambda p: p.stat().st_mtime)[:-24]:
                old.unlink()
            self.live.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(name, self.live / "render-queue-newest.png")
            self.s.setdefault("now", {})["newest"] = {"shot": j["shot"], "cut": j["cut"], "kind": j["kind"], "frame": f, "t": int(time.time()), "size": j["size"]}
        except OSError as e:
            dbg("newest frame not copied:", e)

    # ---- finishing a shot
    def finish(self, j, look, fkey):
        SH, d, fr = self.SH.of(j["episode"]), self.shot_dir(j), frames_wanted(self.SH, j)
        pngs, clip = [d / f"{f:05d}.png" for f in fr], None if j["kind"] == "still" else self.clip_of(j)
        sums = {p.name: R.sha256(p) for p in pngs}
        parts = self.parts(j)
        done = dict(status="done", why="", changed=False, look_key=look, frame_key=fkey, finished=now(), finished_t=time.time(), done_frames=len(fr), total=len(fr), copied=None, halve=0, waits=0)
        with contextlib.suppress(ValueError, KeyError, TypeError, OSError):      # the same job added again: nothing to do, and the copy on the backup drive stays valid
            m = jread(d / "manifest.json")
            logged = clip is None or j["shot"] in {s["id"] for s in jread(self.group(j) / "shots-log.json")["shots"]}
            if m["frame_key"] == fkey and m["frames"] == sums and logged and (clip is None or R.sha256(clip) == m["clip"]["sha256"]):
                j.update(done)
                if clip:
                    self.shots_log(j)
                return
        an = {**parts[-1]["anchors"], "frames": {}}
        for x in parts:
            an["frames"].update(x["anchors"]["frames"])
        an["frames"] = {str(f): an["frames"][str(f)] for f in fr}
        jwrite(d / "anchors.json", an)
        ranges = [x["blender"] for x in parts]
        jwrite(d / "blender.json", {**ranges[-1], "ranges": len(ranges), "timing": {
            "frames": sum(r["timing"]["frames"] for r in ranges), "median_s": round(statistics.median(r["timing"]["median_s"] for r in ranges), 2),
            "max_s": max(r["timing"]["max_s"] for r in ranges)}})
        if clip:
            self.encode(pngs, clip, SH.FPS / j["step"])
        wall, gpu, voice = round(sum(x["wall_s"] for x in parts), 1), R.gpu_name(), j["timings"] or (str(SH.TIMINGS) if SH.TIMINGS.is_file() else None)      # None: planned lengths, no voice made yet
        scene = ranges[-1]["scene_hash"]
        jwrite(d / "manifest.json", {
            "step": "RQ", "job": {k: v for k, v in j.items() if k not in RUN_KEYS}, "episode": j["episode"], "cut": j["cut"], "shot": j["shot"], "cam": f"cam_{j['cam']}",
            "kind": j["kind"], "written": now(), "tool": f"tools/render-queue/rq.py @ {R.git_sha()}", "look_key": look, "frame_key": fkey, "scene_hash": scene, "code_sha256": SH.loaded_code,
            "settings": {"engine": ENGINE[j["kind"]], "size": j["size"], "fps": SH.FPS, "step": j["step"], "samples": j["samples"], "seed": j["seed"], "grade": SH.S.GRADE},
            "voice": {"timings": voice, "scratch": not j["timings"], "sha256": R.sha256(voice) if voice else None, "method": SH.jload(voice).get("method") if voice else "planned lengths (script.json)"},
            "gates": [r for r in gate_rows(self.st.base) if same_shot(r, j) and r["look_key"] == look],
            "gpu": gpu, "blender": ranges[-1].get("blender"), "ffmpeg": R.tool_version(["ffmpeg", "-version"]), "wall_s": wall, "ranges": ranges,
            "clip": {"file": clip.name, "bytes": clip.stat().st_size, "sha256": R.sha256(clip)} if clip else None, "frames": sums})
        j.update(done)
        if clip:
            self.shots_log(j, {"id": j["shot"], "engine": ENGINE[j["kind"]], "engine_version": ranges[-1].get("blender"), "seed": j["seed"], "args": {},
                               "settings": {"samples": j["samples"], "cam": f"cam_{j['cam']}", "code_sha256": SH.loaded_code, "scene_hash": scene, "look_key": look, "timings": j["timings"]},
                               "size": j["size"], "frames": [fr[0], fr[-1]], "frame_count": len(fr), "clip": f"clips/{clip.name}", "wall_s": wall, "s_per_frame": round(wall / len(fr), 3),
                               "gpu": gpu, "plan_hash": fkey[:16], "preview": j["kind"] == "draft" or j["preview"], "rendered": now()})

    def encode(self, pngs, clip, fps):
        """The edit clip, as tools/episode/shots_render.py makes it."""
        R.need("ffmpeg")
        clip.parent.mkdir(parents=True, exist_ok=True)
        lst, tmp = clip.with_suffix(".txt"), clip.with_suffix(".part.mp4")
        lst.write_text("".join(R.concat_line(p) + f"duration {1 / fps:.6f}\n" for p in pngs) + R.concat_line(pngs[-1]), encoding="utf-8")
        cmd = (R.FF + ["-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-vf", "setsar=1,format=yuv420p", "-c:v", "libx264", "-crf", str(CLIP_CRF),
                                   "-preset", "medium", "-r", f"{fps:g}", "-frames:v", str(len(pngs)), str(tmp)])
        try:
            p = self.X.child(cmd)
        except OSError as e:
            raise RuntimeError(f"ffmpeg could not be started: {e}")
        try:
            text = p.communicate()[0]
        finally:
            if p.poll() is None:
                self.X.kill(p)
            lst.unlink(missing_ok=True)
        if p.returncode:
            raise RuntimeError("ffmpeg: " + text[-300:])
        os.replace(tmp, clip)

    def shots_log(self, j, rec=None):
        """shots-log.json as overlay.py and renditions.py read it. A record somebody else put in (a host shot) is kept. A shot whose look
        changed after its render is an error there, so renditions.py refuses the cut until the shot is rendered again."""
        p = self.group(j) / "shots-log.json"
        try:
            log = jread(p, {})
            have = {r["id"]: r for r in log.get("shots", [])}
        except (ValueError, KeyError, TypeError):
            have = {}
        if rec:
            have[rec["id"]] = rec
        SH = self.SH.of(j["episode"])
        order, fps = [s["id"] for s in SH.timeline(j["cut"])], SH.FPS / j["step"]
        jwrite(p, {"spec": 1, **R.stamp(j["episode"]), "cut": j["cut"], "fps": int(fps) if fps == int(fps) else fps, "size": j["size"], "preview": j["kind"] == "draft" or j["preview"],
                   "plan_ids": [i for i in order if SH.shot_spec(j["cut"], i) or i in have], "shots": [have[i] for i in order if i in have],
                   "errors": self.log_errors(j["episode"], j["cut"], j["cam"], j["kind"], have.values()), "tool": f"tools/render-queue/rq.py @ {R.git_sha()}"})

    def log_errors(self, episode, cut, cam, kind, recs):
        """Why finished clips are no longer good, worked out from the log's own records, so it also holds for a job that was removed."""
        out, rows, sigs, SH = [], gate_rows(self.st.base), {}, self.SH.of(episode)
        for r in recs:
            x = r.get("settings") or {}
            if "look_key" not in x:
                continue                  # a host shot somebody else put in
            try:
                k = (cut, r["id"], cam, x["samples"], r["seed"], x.get("timings"))      # the arguments of look_key
                sig = sigs[k[5]] = sigs.get(k[5]) or K.signature(SH, k[5])
                if self.logs.get((episode, kind, k), (None,))[0] != sig:
                    self.logs[episode, kind, k] = (sig, (K.final_voice_problem(SH, cut, k[5]) if kind == "final" else None, K.look_key(SH, *k)))
                voice, look = self.logs[episode, kind, k][1]
            except Exception as e:  # noqa: BLE001
                voice, look = f"its data can't be read ({e.__class__.__name__})", None
            if voice:
                out.append(f"{r['id']}: {voice}")
            elif look != x["look_key"]:
                out.append(f"{r['id']}: the look changed after this render")
            elif kind == "final":
                bad = [g for g in gate_missing(rows, {"episode": episode, "cut": cut, "shot": r["id"], "cam": cam}, look) if "failed" in g]
                out += [f"{r['id']}: {' + '.join(bad)} after this render"] if bad else []
        return out

    def mark_changed(self):
        """Keep `errors` in every shots-log true (written only when it changes): renditions.py refuses a log with errors."""
        self.warn.pop("log", None)
        for p in self.st.out.glob("*/*/shots-log.json"):
            if p.parent.parent.name in self.cfg["settled"]:
                continue      # published: its log stays as it was when the video was made
            m = re.match(r"(\w+)-cam_(\w+)-(final|draft)-", p.parent.name)
            try:
                log = jread(p)
                errs = self.log_errors(p.parent.parent.name, m[1], m[2], m[3], log["shots"])
                if errs != log["errors"]:
                    jwrite(p, {**log, "errors": errs})
            except (ValueError, KeyError, TypeError) as e:
                dbg(f"{p}: {e!r}")
            except OSError:      # open in another program: the rest of the queue goes on
                self.warn["log"] = f"{p.parent.name}/shots-log.json can't be updated: another program has it open. Close it before you make the video from this folder."

    # ---- copy to the backup drive (own thread: the GPU does not wait for it)
    def copier(self):
        while True:
            job = self.copies.get()
            if job is None:
                return
            try:
                res = copy_shot(job, self.halt_copy)
            except Exception as e:  # noqa: BLE001
                res = f"{e.__class__.__name__}: {e}"
            self.copied.put((job["id"], job["frame_key"], res))

    def copy_round(self):
        while not self.copied.empty():
            jid, fkey, res = self.copied.get()
            say(f"COPY {jid}: {res}")
            j = self.s["jobs"].get(jid)
            if j and j.get("frame_key") == fkey and j["status"] == "done":
                j.update(copied="ok" if res == "ok" else f"failed: {res}", copy_at=time.time())
        root = Path(self.cfg["copy_to"])
        if not root.parent.is_dir():
            self.warn["copy"] = f"Backup folder {root.parent} not found. Finished shots are only on the Studio home drive."
            return
        bad = [j["id"] for j in self.s["jobs"].values() if str(j.get("copied") or "").startswith("failed")]
        self.warn.pop("copy", None)
        if bad:
            self.warn["copy"] = f"Copy to {root} failed for {', '.join(bad[:4])}. The queue tries again every 10 minutes."
        for j in self.s["jobs"].values():
            c = j.get("copied")
            if j["kind"] == "final" and j["status"] == "done" and (c is None or c.startswith("failed") and time.time() - j["copy_at"] > 600):
                j["copied"] = "waiting"
                self.copies.put({"id": j["id"], "frame_key": j["frame_key"], "src": self.shot_dir(j), "clip": self.clip_of(j),
                                 "to": root / j["episode"] / group_dir(j) / f"{j['shot']}-{j['frame_key'][:8]}"})

    # ---- main loop
    def step(self):
        """One turn: take new files in, choose, render at most one range. Returns False when the runner should end."""
        self.cfg = settings_or_old(self.st.base, self.cfg, self.warn, bool(self.X.fake))
        if self.SH.code_hash() != self.SH.loaded_code:
            say("The render code (tools/look-dev) changed. Start the runner again so it reads the new code.")
            return False
        self.ingest()
        self.copy_round()
        if self.st.flag("stop"):
            say("STOP")
            return False
        ready = self.look_over()
        self.mark_changed()
        why = self.hold() if ready else self.heat_tick(self.X.temp())      # the cool-down also counts while nothing can render
        kind = "pause"
        if not ready:
            waits = sum(j["status"] in ("gate", "blocked") for j in self.s["jobs"].values())
            kind, why = "idle", f"{waits} job(s) wait for a gate or a fix" if waits else "nothing left to render"
            if any(j.get("wait_t", 0) > time.time() for j in self.s["jobs"].values()):
                kind, why = "pause", "a file of a shot is open in another program"
            elif self.until_empty:
                say(f"EMPTY {why}")
                return False
        if why:
            if not self.span or self.span[:2] != [kind, why]:
                say(f"{kind.upper()} {why} · GPU {self.X.temp()} °C")
            self.event(kind, why)
            self.save(state="paused" if kind == "pause" else "idle", why=why)
            time.sleep(self.cfg["poll_s"])
            return True
        if self.span and self.span[0] != "render":
            say(f"GO ON · GPU {self.X.temp()} °C")
        j = ready[0]
        for o in self.s["jobs"].values():
            if o["status"] == "running":
                o["status"] = "queued"
        j["status"] = "running"
        self.event("render", "", j["id"])
        try:
            look, fkey = self.cached(j)[2]
            self.prepare(j, look, fkey)
            want, miss = frames_wanted(self.SH, j), self.missing(j)
            j.update(total=len(want), done_frames=len(want) - len(miss))
            if not miss:
                self.save(state="finishing", job=j["id"], frame=len(want), total=len(want))
                self.finish(j, look, fkey)
                say(f"DONE {j['id']}: {len(want)} frames" + (f" · {j['wall_s'] / j['timed']:.2f} s/frame with Blender starts" if j.get("timed") else "") + f" · look {look[:8]}")
                return True
            fr = self.next_range(j, miss)
            say(f"RENDER {j['id']} frames {fr[0]}–{fr[-1]} ({j['done_frames']} of {len(want)} done) · GPU {self.X.temp()} °C")
            err = self.render(j, fr, look, fkey, j["done_frames"])
            j["done_frames"] = len(want) - len(self.missing(j))
        except PermissionError as e:      # somebody looks at a picture: wait, don't count it as a failure
            j["waits"] = (j.get("waits") or 0) + 1
            if j["waits"] >= 30:      # about half an hour: not somebody looking at a picture any more
                j.update(status="parked", why=f"a file could not be written or moved for a long time: {e}")
                say(f"PARKED {j['id']}: {e}")
                return True
            j.update(status="blocked", wait_t=time.time() + self.cfg["open_file_s"], why=f"another program has a file of this shot open ({Path(str(e.filename or '')).name}). Close it; the queue tries again by itself.")
            say(f"WAITS {j['id']}: {e}")
            return True
        except Exception as e:  # noqa: BLE001 — an encode or disk error is this job's failure, not the queue's end
            dbg(repr(e))
            err = f"{e.__class__.__name__}: {e}"
        if err == "stopped":
            j["status"] = "queued"
        elif err:
            j["fails"] += 1
            j["total_fails"] = j.get("total_fails", 0) + 1
            parked = j["fails"] >= 2 or j["total_fails"] >= 6
            j.update(status="parked" if parked else "queued", why=err)
            say(f"{'PARKED' if parked else 'WILL RETRY ONCE'} {j['id']}: {err}")
        else:
            j["fails"] = 0
        return True

    def run(self):
        for d in (self.st.inbox, self.st.control, self.st.out):
            d.mkdir(parents=True, exist_ok=True)
        self.s = self.st.load()
        self.st.set_flag("stop", False)
        self.st.set_flag("now", False)
        self.recover()
        for j in self.s["jobs"].values():
            if j["status"] == "running":
                j["status"] = "queued"
            if j.get("copied") != "ok":
                j["copied"] = None
        th = threading.Thread(target=self.copier, daemon=True)
        th.start()
        say(f"RUN {self.st.base} · pause at {self.cfg['pause_c']} °C, go on at {self.cfg['resume_c']} °C after at least {self.cfg['cool_min_s']:g} s, stop at once at {self.cfg['kill_c']} °C · {len(self.s['jobs'])} job(s)"
            + (f" · a heat pause since {self.s['heat']['start']} goes on" if self.hot else "") + (" · TEST SENSORS" if self.X.fake else ""))
        why, bad = "stopped", 0
        try:
            while True:
                try:
                    if not self.step():
                        break
                    self.warn.pop("disk", None)
                    bad = 0
                except OSError as e:      # a file or drive that can't be used for a moment must not end the night
                    say(f"WARN {e.__class__.__name__}: {e}")
                    self.warn["disk"] = f"A file or drive could not be used ({e}). The queue tries again."
                    self.event("pause", "a file or drive can't be used")
                    self.save(state="paused", why="a file or drive can't be used")
                    bad += 1
                    if self.st.flag("stop"):
                        say("STOP")
                        break
                    if self.until_empty and bad >= GIVE_UP:
                        why = f"stopped by an error: {e}"
                        break
                    time.sleep(max(1, self.cfg["poll_s"]))
            if self.until_empty and bad < GIVE_UP and not self.st.flag("stop"):
                why = "finished everything that could render"
                self.copy_round()
                while any(j.get("copied") == "waiting" for j in self.s["jobs"].values()) and not self.st.flag("stop"):
                    self.event("idle", "copying to the backup drive")
                    self.save(state="idle", why="copying to the backup drive")
                    time.sleep(0.2)
                    self.copy_round()
        except KeyboardInterrupt:
            say("STOP (Ctrl+C)")
        except BaseException as e:
            why = f"stopped by an error: {e.__class__.__name__}: {e}"
            raise
        finally:
            self.halt_copy.set()
            self.copies.put(None)
            th.join(60)
            self.event(None)
            for j in self.s["jobs"].values():
                if j["status"] == "running":
                    j["status"] = "queued"
            for _ in range(3):
                self.shown = None
                if self.save(state="off", why=why):
                    break
            self.st.set_flag("stop", False)
            self.st.set_flag("now", False)
        return 1 if bad >= GIVE_UP and self.until_empty else 0


def is_busy(others, cfg):
    """others = {program: GPU %}, without our own Blender."""
    return any(v >= cfg["busy_pct"] or (n.lower() in cfg["busy_apps"] and v >= cfg["busy_app_pct"]) for n, v in others.items())


def speed(jobs, j):
    """Measured seconds per frame, Blender starts included: this shot, else the median of the same engine and size, else None."""
    if j.get("timed"):
        return j["wall_s"] / j["timed"]
    v = [o["wall_s"] / o["timed"] for o in jobs if o.get("timed") and ENGINE[o["kind"]] == ENGINE[j["kind"]] and sorted(o["size"]) == sorted(j["size"])]
    return statistics.median(v) if v else None


def copy_shot(job, halt=None):
    """Copy one finished shot and check every file's size + sha256. Returns 'ok' or the problem. A different file is never overwritten (H7):
    the shot then goes into a new folder (-v2, -v3 …)."""
    src = job["src"]
    items = [(p, Path("frames") / p.relative_to(src)) for p in sorted(src.rglob("*")) if p.is_file()] + [(job["clip"], Path(job["clip"].name))]
    sums = {p: R.sha256(p) for p, _ in items}
    for v in range(1, 100):
        to = Path(str(job["to"]) + (f"-v{v}" if v > 1 else ""))
        there = {rel for _, rel in items if (to / rel).exists()}
        if all(R.sha256(to / rel) == sums[p] for p, rel in items if rel in there):
            break
    for p, rel in items:
        if rel in there:
            continue
        if halt is not None and halt.is_set():
            return "not finished, the runner stopped (it goes on at the next start)"
        dst = to / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        part = dst.with_name(dst.name + ".part")
        shutil.copyfile(p, part)
        if part.stat().st_size != p.stat().st_size or R.sha256(part) != sums[p]:
            part.unlink(missing_ok=True)
            return f"{rel.as_posix()}: the copy does not match"
        os.replace(part, dst)
    return "ok"


# ------------------------------------------------------------------------------------------------------------- what the page shows
def view(SH, store, s, cfg, runner=None, at=None):
    """Plain data for --status, the page and the summary. Reads only."""
    t, jobs, order = at or time.time(), list(s["jobs"].values()), runner.order if runner else edit_order(SH)
    by = lambda *st: sorted((j for j in jobs if j["status"] in st), key=lambda j: rank(j, order))  # noqa: E731
    n = dict(s.get("now") or {})
    if not runner and n.get("state") not in (None, "off") and not X.locked(store.base):
        n.update(state="off", why="the runner ended without saying so: a crash or a restart")
    day = t - 86400
    ev = [dict(e, t0=max(e["t0"], day)) for e in store.events(day)]
    if runner and runner.span:
        ev.append({"kind": runner.span[0], "why": runner.span[1], "t0": max(day, runner.span[3]), "t1": t})
    ev.sort(key=lambda e: e["t0"])
    hours, idle = sum(e["t1"] - e["t0"] for e in ev if e["kind"] == "render") / 3600, {}
    for e in ev:
        if e["kind"] != "render":
            idle[e["why"]] = idle.get(e["why"], 0) + (e["t1"] - e["t0"]) / 3600
    gap = sum(max(0, b["t0"] - a["t1"]) for a, b in zip(ev, ev[1:])) / 3600
    if gap > 1 / 60:
        idle["the runner was not running"] = gap
    cuts = []
    for ep, g in sorted({(j["episode"], group_dir(j)) for j in jobs if j["kind"] == "final"}, key=lambda g: (g[0], CUTS.index(g[1].split("-")[0]))):
        mine = [j for j in jobs if (j["episode"], group_dir(j)) == (ep, g)]
        left = [(j["total"] - j["done_frames"], speed(jobs, j)) for j in mine if j["status"] != "done"]
        hrs = sum(k * (sp or GUESS["cycles"]) for k, sp in left) / 3600
        cuts.append({"episode": ep, "cut": mine[0]["cut"], "cam": mine[0]["cam"], "size": mine[0]["size"], "frames_left": sum(k for k, _ in left), "hours": hrs, "nights": hrs / max(0.1, cfg["night_h"]),
                     "guess": any(k and sp is None for k, sp in left), "shots_done": sum(j["status"] == "done" for j in mine), "shots": len(mine),
                     "not_added": len(set(SH.of(ep).shots_of(mine[0]["cut"])) - {j["shot"] for j in jobs if (j["episode"], j["cut"], j["cam"], j["kind"]) == (ep, mine[0]["cut"], mine[0]["cam"], "final")})})
    cur = s["jobs"].get(n.get("job")) if n.get("state") in ("rendering", "finishing") else None
    return {"now": n, "current": cur, "s_per_frame": speed(jobs, cur) if cur else None, "cfg": cfg, "at": t, "next": [j for j in by("queued", "running") if j is not cur], "gate": by("gate"),
            "blocked": by("blocked"), "parked": by("parked"), "done": sorted(by("done"), key=lambda j: j.get("finished_t", 0), reverse=True), "refused": s.get("refused", []),
            "ready": len({(j["episode"], j["cut"], j["shot"]) for j in by("queued", "running") if j["kind"] == "final"}), "hours": hours, "idle": idle, "cuts": cuts,
            "finished_day": [j for j in by("done") if j.get("finished_t", 0) >= day], "fake": bool(runner and runner.X.fake),
            "inbox": len(list(store.inbox.glob("*.json"))) if store.inbox.exists() else 0, "heat_day": store.heat(day)}


def status_text(v):
    n = v["now"]
    out = [f"Render queue: {n.get('state') or 'never started'}" + (f" ({n['why']})" if n.get("why") else "") + (f" · GPU {n['temp']} °C" if n.get("temp") is not None and n.get("state") != "off" else "")]
    cool = n.get("cool") if n.get("state") != "off" else None
    if cool:
        out.append(f"  heat     pause since {cool['since']} · peak {cool['peak_c']} °C · " + ("the range in progress ends first" if cool["rendering"] else
                   f"at least {cool['left_s']} s more and until {cool['resume_c']} °C" if cool["left_s"] else f"waits for {cool['resume_c']} °C"))
    if v.get("heat_day"):
        hd = v["heat_day"]
        waits = [r["wait_s"] for r in hd if not r.get("after_restart")]      # a pause that outlasted a stopped runner is not a wait
        out.append(f"  heat     {len(hd)} heat pause(s) in 24 h · hottest {max(r['peak_c'] for r in hd)} °C" + (f" · longest wait {max(waits):.0f} s" if waits else "") + f" · last ended {hd[-1]['end']}")
    if v["current"]:
        c = v["current"]
        out.append(f"  now      {c['id']} · frame {n.get('frame', c['done_frames'])} of {c['total']}" + (f" · {v['s_per_frame']:.2f} s/frame" if v["s_per_frame"] else ""))
    out.append(f"  ready    {v['ready']} shot(s) with a passed gate" + (f" — WARN under {v['cfg']['ready_warn']}, get more shots through the gate" if v["ready"] < v["cfg"]["ready_warn"] else ""))
    for name in ("next", "gate", "blocked", "parked"):
        for j in v[name][:12]:
            out.append(f"  {name:<8} {j['id']} · {j['done_frames']} of {j['total']}" + (f" · {j['why']}" if j["why"] else ""))
        if len(v[name]) > 12:
            out.append(f"  {name:<8} … and {len(v[name]) - 12} more")
    for j in [j for j in v["done"] if j["kind"] == "still"][:12]:
        out.append(f"  stills   {j['id']} · look {j['look_key'][:8]}")
    out.append(f"  done     {len(v['done'])} job(s)" + (f" · {v['inbox']} file(s) wait in the inbox" if v["inbox"] else ""))
    for c in v["cuts"]:
        out.append(f"  left     {c['episode'] + ' ' if c['episode'] != 'S1E01' else ''}{c['cut']} cam_{c['cam']} {c['size'][0]}x{c['size'][1]}: {c['frames_left']} frames ≈ {c['nights']:.1f} night(s)" + (" (a guess, nothing measured yet)" if c["guess"] else ""))
    return "\n".join(out + [f"  WARN     {w}" for w in n.get("warn") or []])


# ------------------------------------------------------------------------------------------------------------------- commands
def cmd_add(SH, st, a):
    """--add FILE, or --add with --cut/--kind for many shots. Checked here, and again by the runner."""
    raw, ALL = [], SH
    if a.add is not True:
        p = Path(a.add)
        try:
            raw = [json.loads(p.read_text(encoding="utf-8-sig"))]
        except OSError:
            raise Refuse(f"job file not found: {p}")
        except ValueError as e:
            raise Refuse(f"{p} is not valid JSON ({e})")
    else:
        try:
            SH = SH.of(a.episode)
        except (ValueError, OSError) as e:
            raise Refuse(str(e))
        cut = "lesson" if a.cut == "primer" else a.cut
        if cut not in CUTS or not a.kind:
            raise Refuse(f"--add needs a job file, or --cut ({', '.join(CUTS)} or primer) and --kind")
        cam = a.cam or SH.cams_of(cut)[0]
        if cam not in SH.cams_of(cut):
            raise Refuse(f"the {cut} cut has camera {' or '.join(SH.cams_of(cut))}, not {cam!r}")
        size = None
        if a.size:
            if a.size not in SH.RES[cam] and not re.fullmatch(r"\d+x\d+", a.size):
                raise Refuse("--size is 720, 1080 or WIDTHxHEIGHT")
            size = list(SH.RES[cam][a.size]) if a.size in SH.RES[cam] else [int(x) for x in a.size.split("x")]
        for shot in a.shot.split(",") if a.shot else primer_of(SH) if a.cut == "primer" else SH.shots_of(cut):
            j = {"episode": a.episode, "cut": cut, "kind": a.kind, "shot": shot, "cam": cam, "at": a.at, "seed": a.seed, "samples": a.samples, "priority": a.priority, "step": a.step, "size": size,
                 "timings": str(Path(a.timings).resolve()) if a.timings else None, "preview": a.preview and a.kind != "draft"}
            raw.append({k: v for k, v in j.items() if v is not None})
    if a.only:
        raw = [j for j in raw if isinstance(j, dict) and {j.get("shot"), j.get("id")} & set(a.only.split(","))]
    if not raw:
        raise Refuse("no job matches")
    SH = ALL
    jobs = [check_job(SH, j, st.home) for j in raw]
    for j in jobs:
        print(("DRY " if a.dry_run else "") + f"add {j['id']} · {j['size'][0]}x{j['size'][1]} · {len(frames_wanted(SH, j))} frames")
        if not a.dry_run:
            st.drop(j)
    if not a.dry_run and not X.locked(st.base):
        print("The runner is not running: start it with --run.")
    return 0


def cmd_gate(SH, st, a):
    """Record a verdict for the look the reviewer saw: the newest finished gate stills of this shot."""
    if a.by not in GATES or a.verdict not in ("pass", "fail") or a.cut not in CUTS or not (a.log or "").strip() or not re.fullmatch(r"[0-9a-f]{8,64}", a.look or ""):
        raise Refuse(f"--gate SHOT needs --cut ({', '.join(CUTS)}), --by ({' or '.join(GATES)}), --verdict (pass or fail), --look (the look id of the stills that were reviewed: --status or their manifest.json) and --log with the review-log line")
    cam = a.cam or SH.cams_of(a.cut)[0]
    js = [j for j in st.load()["jobs"].values() if (j["episode"], j["kind"], j["cut"], j["shot"], j["cam"]) == (a.episode, "still", a.cut, a.gate, cam) and j["status"] == "done" and not j["preview"]]
    if not js:
        raise Refuse(f"no finished gate stills for {a.episode + ' ' if a.episode != 'S1E01' else ''}{a.gate} ({a.cut}, cam_{cam}): the gate judges Cycles stills (D-117 b)")
    j = max(js, key=lambda j: j["finished_t"])
    small = settings(st.base, True)["gate_min_px"]      # reads only
    if min(j["size"]) < small:
        raise Refuse(f"these stills are only {j['size'][0]}x{j['size'][1]}: a verdict needs at least {small} on the shorter side")
    look = j["look_key"]
    if keys(SH, j)[0] != look:
        raise Refuse(f"the look of {a.gate} changed after its stills were rendered: render new stills first")
    if not look.startswith(a.look):      # stills render again by themselves after an edit: the reviewer may have seen the ones before
        raise Refuse(f"look {a.look} is not the look of the newest stills ({look[:8]}): look at the new stills first")
    row = {"at": now(), "episode": j["episode"], "cut": j["cut"], "shot": j["shot"], "cam": cam, "by": a.by, "verdict": a.verdict, "look_key": look, "stills": j["id"], "log": a.log.strip()}
    print(("DRY " if a.dry_run else "") + f"{a.by} {a.verdict} for {a.gate} ({a.cut}, cam_{cam}), look {look[:12]}")
    if not a.dry_run:
        with open(st.base / "gates.jsonl", "a", encoding="utf-8") as f:
            f.write("\n" + json.dumps(row, ensure_ascii=False) + "\n")      # the first \n closes a line a crash cut short
    return 0


def cmd_run(SH, st, a, sens, blender):
    cfg, only = settings(st.base, bool(sens.fake)), set(a.only.split(",")) if a.only else None
    if a.dry_run:
        r = Runner(SH, st, sens, blender, only)
        r.s = st.load()
        for j in r.look_over():
            fr = frames_wanted(SH, j)
            print(f"DRY {j['id']} · {len(fr)} frames")
            dbg(subprocess.list2cmdline(r.command_for(j, fr, "OUT")))
        print(status_text(view(SH, st, r.s, cfg)))
        return 0
    st.base.mkdir(parents=True, exist_ok=True)
    lock = X.lock(st.base)
    if not lock:
        raise Refuse(f"another runner is already working on {st.base}")
    try:
        for tool in ("ffmpeg", blender[0]):
            if not shutil.which(tool):
                raise Refuse(f"{tool} not found")
        sens.start()
        t, slow, o = sens.temp(), sens.slowdown(), sens.others()
        if t is None:
            raise Refuse("the GPU temperature can't be read (nvidia-smi)")
        if slow:
            say(f"GPU {t} °C · it slows itself down at about {slow} °C")
            if cfg["pause_c"] >= slow:
                raise Refuse(f"pause_c {cfg['pause_c']} is not under the slowdown temperature (about {slow} °C)")
        free = shutil.disk_usage(st.home).free / 1e9
        if free < cfg["min_free_gb"]:
            raise Refuse(f"only {free:.0f} GB free on the Studio home drive (needs {cfg['min_free_gb']})")
        if o and is_busy(o, cfg):
            raise Refuse("another program is using the GPU: " + ", ".join(f"{n} {v:.0f} %" for n, v in sorted(o.items(), key=lambda x: -x[1])[:3]))
        with X.awake():
            return Runner(SH, st, sens, blender, only, a.until_empty, a.live_dir).run()
    finally:
        sens.close()
        lock.close()


def main(argv=None):
    global DEBUG
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    for f in ("run", "status", "pause", "resume", "stop", "selftest"):
        g.add_argument("--" + f, action="store_true")
    g.add_argument("--add", nargs="?", const=True, metavar="JOB.json")
    g.add_argument("--gate", metavar="SHOT")
    g.add_argument("--retry", metavar="ID")
    g.add_argument("--remove", metavar="ID")
    for f in ("until-empty", "now", "dry-run", "debug", "preview"):
        ap.add_argument("--" + f, action="store_true")
    for f in ("cut", "cam", "shot", "timings", "size", "at", "by", "verdict", "log", "look", "only", "home"):
        ap.add_argument("--" + f)
    ap.add_argument("--episode", default="S1E01", help="with --add and --gate: S1E01 (default), S1E03, …")
    ap.add_argument("--kind", choices=KINDS)
    for f in ("step", "samples", "seed", "priority"):
        ap.add_argument("--" + f, type=int)
    ap.add_argument("--blender", help=argparse.SUPPRESS)       # tests: a JSON list, the stand-in renderer
    ap.add_argument("--shots-py", help=argparse.SUPPRESS)      # tests: a copy of tools/look-dev/shots.py beside its own content/
    ap.add_argument("--sensors", help=argparse.SUPPRESS)       # tests: a JSON file with temp + others instead of nvidia-smi
    ap.add_argument("--live-dir", help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    DEBUG = a.debug
    if a.selftest:
        import selftest
        return selftest.main()
    dry = "DRY " if a.dry_run else ""
    try:
        if a.preview and not a.add:
            raise Refuse("--preview goes with --add")
        st = Store(find_home(a.home))
        if a.pause or a.stop:
            on = X.locked(st.base)
            if a.stop and not on:
                print("The runner is not running.")
                return 0
            print(f"{dry}{'pause' if a.pause else 'stop'}: " + ("the queue will start paused" if not on else "at once; the range in progress renders again later" if a.now else "after the range in progress (about 2 minutes)"))
            if not a.dry_run:
                st.set_flag("pause" if a.pause else "stop")
                if a.now and on:
                    st.set_flag("now")
            return 0
        if a.resume:
            print(f"{dry}resume: the queue goes on" + ("" if X.locked(st.base) else " at the next --run"))
            if not a.dry_run:
                st.set_flag("pause", False)
                st.set_flag("now", False)
            return 0
        if a.retry or a.remove:
            jid, what = a.retry or a.remove, "retry" if a.retry else "remove"
            if jid not in st.load()["jobs"]:
                raise Refuse(f"no job {jid!r} (see --status)")
            print(f"{dry}{what} {jid}")
            if not a.dry_run:
                st.drop({what: jid})
            return 0
        SH = K.load_shots(a.shots_py or ROOT / "tools" / "look-dev" / "shots.py")
        if a.status:
            v = view(SH, st, st.load(), settings(st.base, True))      # reads only
            if a.only:
                for k in ("next", "gate", "blocked", "parked", "done"):
                    v[k] = [j for j in v[k] if {j["id"], j["shot"]} & set(a.only.split(","))]
            print(status_text(v))
            return 0
        if a.add:
            return cmd_add(SH, st, a)
        if a.gate:
            return cmd_gate(SH, st, a)
        return cmd_run(SH, st, a, X.Sensors(a.sensors), json.loads(a.blender) if a.blender else [SH.BLENDER])
    except Refuse as e:
        print(f"[rq] REFUSED: {e}", flush=True)
        return 3 if a.run else 2


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):
        _s.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
