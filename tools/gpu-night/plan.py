#!/usr/bin/env python3
"""The ready list of the GPU runner (GNQ): which GPU-lane steps can render now without a chat, and their render-queue jobs. Owner doc: tools/gpu-night/README.md.
  python tools/gpu-night/plan.py              print the list (writes nothing)      --json   as data      --only S1E08   one episode
  python tools/gpu-night/plan.py --add        also put the new jobs into the render queue's inbox
  --home DIR · --debug · --dry-run (as without --add)
night.py runs this as its own process each time, so it always works with the code and data that are in this folder now.

A step is ready when: it uses the GPU, is not closed, every step it needs is done (or built and waiting for the owner's check, as in tools/tracker/check.py),
no blocking question to the owner is open, and render.json is on main. What it may render:
  V (scenes)            drafts of every shot (Eevee, half size) · with the final voice also the gate stills (QUICK_STILLS: quick ones first)
  R, M (render, Lesson) gate stills and finals at full settings; a final starts only after its G-Art and G-Sci pass (the render queue checks that itself)
Unchanged work is skipped: the render queue's own look id covers render.json, the scene files, the script's timing and the code of that one shot."""
import argparse, contextlib, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools" / "render-queue"))
import lookkey as K      # noqa: E402
import rq as Q           # noqa: E402  the render queue's own rules; used, never changed

STEP = re.compile(r"(S\d+E\d+)([VRM])")
MET = ("done", "owner check")                    # a step others may build on
SHUT = ("done", "dropped", "parked", "idea")     # nothing left to render
QUICK_STILLS = False     # EDIT: True = with the final voice first Cycles stills at 32 samples, half size. Off until G-Art has seen one beside its full still (GNQ)
CUTS = {"V": ("short", "general", "lesson"), "R": ("short", "general"), "M": ("lesson",)}


def rank(doc):
    """Season order = the order of the plan (steps.json `queue`, then the order of the rows)."""
    ids = [s["id"] for s in doc["steps"]]
    first = [i for i in doc.get("queue", []) if isinstance(i, str)]
    return {i: n for n, i in enumerate(dict.fromkeys(first + ids))}


def gpu_chat(doc):
    """The GPU step a chat has open now, or None: then the runner leaves the GPU alone."""
    for s in doc["steps"]:
        if "gpu" in (s.get("uses") or []) and any(r.get("start") and not r.get("end") for r in s.get("runs") or []):
            return s["id"]
    return None


def split_steps(doc, episodes):
    """(ready, needs a chat, waiting) from steps.json alone. episodes = those with a render.json."""
    by, ready, chat, wait, out = {s["id"]: s for s in doc["steps"]}, [], [], [], published(doc)
    order = rank(doc)
    for s in sorted(doc["steps"], key=lambda s: order[s["id"]]):
        m = STEP.fullmatch(s["id"])
        if not m or "gpu" not in (s.get("uses") or []) or s.get("status") in SHUT:
            continue
        if m[2] != "V" and s.get("status") in MET or m[2] == "V" and m[1] in out:      # shipped: its files must not render again by themselves
            continue
        row = {"step": s["id"], "episode": m[1], "kind": m[2], "title": s.get("title", "")}
        unmet = [n for n in s.get("needs", []) if by.get(n, {}).get("status") not in MET]
        ask = [q["id"] for q in s.get("inputs") or [] if q.get("status") == "open" and q.get("blocks")]
        if unmet or ask:
            wait.append({**row, "why": "waits for " + ", ".join(unmet + ask)})
        elif m[1] not in episodes:
            chat.append({**row, "why": "its shots are not built yet (no render.json): a chat has to build them"})
        else:
            ready.append(row)
    return ready, chat, wait


def published(doc):
    """Episodes whose render step is closed: the queue must never take their finished shots back (its `settled` setting)."""
    return sorted({*Q.SETTINGS["settled"], *(m[1] for s in doc["steps"] for m in [STEP.fullmatch(s["id"])] if m and m[2] == "R" and s.get("status") in MET)})


def voice(home, SH, cut, jobs):
    """The final voice timings of a cut: those a chat used in the queue or out/render/<episode>/timings.json, the newest file. Never a scratch voice."""
    seen = {str(Path(p).resolve()) for p in [*(j["timings"] for j in jobs if j["episode"] == SH.EPISODE and j["cut"] == cut and j.get("timings")), home / "out" / "render" / SH.EPISODE / "timings.json"]}
    good = [p for p in seen if "scratch" not in p.lower() and Path(p).is_file() and not K.final_voice_problem(SH, cut, p)]
    return max(good, key=lambda p: (Path(p).stat().st_mtime, p), default=None)


def builders(SH):
    """The kinds of shot tools/look-dev/shots.py can build today."""
    return {"embryo", *re.findall(r'build [!=]= "(\w+)"', SH.HERE.read_text(encoding="utf-8"))}


def wanted(kind, timings):
    """The jobs one shot of a step gets, quick ones first."""
    if kind == "V":
        out = [{"kind": "draft"}]
        return out + ([*([{"kind": "still", "preview": True}] if QUICK_STILLS else []), {"kind": "still"}] if timings else [])
    return [{"kind": "still"}, {"kind": "final"}] if timings else []


def jobs_of(step, SH0, st, state, prio, settled=()):
    """[{id, kind, cut, shot, frames, state, why}]: state = todo · new (todo, its job file must go in first) · done · gate · stuck"""
    ep, out = step["episode"], []
    locked = {*Q.SETTINGS["settled"], *settled}
    SH, have, rows = SH0.of(ep), state["jobs"], Q.gate_rows(st.base)
    can, errs = builders(SH0), {}
    for cut in CUTS[step["kind"]]:
        if cut not in SH.cuts():
            continue
        tim = voice(st.home, SH, cut, have.values())
        for shot in SH.shots_of(cut):
            build = SH.build_of(shot, SH.shot_spec(cut, shot))
            for w in wanted(step["kind"], tim):
                raw = {"episode": ep, "cut": cut, "shot": shot, "priority": prio, **w, **({"timings": tim} if tim else {})}
                row = {"cut": cut, "shot": shot, "kind": w["kind"] + (" (quick)" if w.get("preview") else "")}
                if build not in can:
                    out.append({**row, "state": "stuck", "why": f"tools/look-dev has no builder “{build}” yet"})
                    continue
                try:
                    j = Q.check_job(SH0, raw, st.home)
                    old = have.get(j["id"]) or next((o for o in have.values() if (o["episode"], o["shot"], Q.group_dir(o)) == (ep, shot, Q.group_dir(j))), None)      # also under a chat's own id
                    if old:      # what a chat chose for this job (size, frames …) stays; only the voice may be newer
                        raw = {**{k: v for k, v in old.items() if k in j and k not in Q.RUN_KEYS}, "timings": j["timings"] or old.get("timings")}
                        j = Q.check_job(SH0, raw, st.home)
                    if tim not in errs:
                        errs[tim] = K.all_errors(SH, tim)
                    bad = K.data_errors(errs[tim], cut, shot)
                    look, fkey = Q.keys(SH0, j)
                except Exception as e:  # noqa: BLE001 — one odd shot must not hide the others
                    out.append({**row, "state": "stuck", "why": f"{e}"[:200]})
                    continue
                row.update(id=j["id"], frames=len(Q.frames_wanted(SH0, j)), job=raw, look=look[:8])
                same = bool(old) and old.get("frame_key") == fkey
                if bad:
                    row.update(state="stuck", why="shots.py --check: " + "; ".join(bad)[:160])
                elif old and old["status"] == "parked" and old.get("timings") == j["timings"]:
                    row.update(state="stuck", why="failed twice: " + (old.get("why") or "")[:160])
                elif old and old["status"] == "done" and same:
                    row.update(state="done", why="")
                elif w["kind"] == "final" and Q.gate_missing(rows, j, look):
                    row.update(state="gate", why="waits for " + " + ".join(Q.gate_missing(rows, j, look)), put=not old or old.get("timings") != j["timings"])
                else:
                    # the queue never looks again at a finished shot of a locked episode, nor for a newer voice: put the job in again
                    again = not old or old.get("timings") != j["timings"] or old["status"] == "done" and ep in locked
                    row.update(state="new" if again else "todo", why="")
                sp = Q.speed(have.values(), old or j)
                row["hours"] = round((row["frames"] - (old or {}).get("done_frames", 0) if same else row["frames"]) * (sp or Q.GUESS[Q.ENGINE[j["kind"]]]) / 3600, 3) if row["state"] in ("todo", "new", "gate") else 0
                out.append(row)
    return out


def episode_hours(state):
    """Measured hours of finals per whole published episode at 720p (General + Short)."""
    tot = {}
    for j in state["jobs"].values():
        if j["kind"] == "final" and j["status"] == "done" and j.get("wall_s") and min(j["size"]) == 720:
            tot[j["episode"]] = tot.get(j["episode"], 0) + j["wall_s"] / 3600
    return round(sum(tot.values()) / len(tot), 1) if tot else None


def make(home, add=False, only=None, root=ROOT, shots_py=None, doc=None):
    """doc: a plan other than the repo's own steps.json (the selftest pins one, so no chat's row can turn it red)."""
    doc = doc or json.loads((root / "studio-docs/build/steps.json").read_text(encoding="utf-8"))
    st = Q.Store(home)
    state = st.load()
    eps = {p.parent.name for p in (root / "content/E/episodes").glob("*/render.json")}
    ready, chat, wait = split_steps(doc, eps)
    SH, busy = K.load_shots(shots_py or root / "tools/look-dev/shots.py"), gpu_chat(doc)
    seen, order = set(), rank(doc)
    for s in ready:
        s["jobs"] = [] if only and s["episode"] != only else [j for j in jobs_of(s, SH, st, state, min(999, 100 + order[s["step"]]), published(doc)) if j.get("id") not in seen]
        seen |= {j["id"] for j in s["jobs"] if j.get("id")}
    if add and not busy:
        there = []      # put in earlier, not read yet
        for f in st.inbox.glob("*.json"):
            with contextlib.suppress(OSError, ValueError):
                there.append(Q.jread(f))
        for s in ready:
            for j in s["jobs"]:
                # a final goes in with its stills and waits at the gate there; the page of the queue then shows it
                if (j["state"] == "new" or j.get("put")) and j["job"] not in there:
                    st.drop(j["job"])
    J = [j for s in ready for j in s["jobs"]]
    todo = [j for j in J if j["state"] in ("todo", "new")]
    return {"gpu_chat": busy, "settled": published(doc), "ready": ready, "needs_chat": chat, "waiting": wait, "ids": [j["id"] for j in J if j.get("id")], "todo": [j["id"] for j in todo],
            "hours": round(sum(j["hours"] for j in todo), 2), "gate_hours": round(sum(j["hours"] for j in J if j["state"] == "gate"), 2), "gate": [j["id"] for j in J if j["state"] == "gate"],
            "episode_hours": episode_hours(state)}


def text(p):
    out = [f"A chat has the GPU ({p['gpu_chat']}): the runner waits."] if p["gpu_chat"] else []
    out.append(f"To render now: {len(p['todo'])} job(s), about {p['hours']} h" + (f" · {len(p['gate'])} final(s) wait for a review ({p['gate_hours']} h)" if p["gate"] else ""))
    for s in p["ready"]:
        n = {}
        for j in s["jobs"]:
            k = (j["state"], j["kind"], j["why"])
            n.setdefault(k, []).append(f"{j['cut']} {j['shot']}")
        out.append(f"  {s['step']}  {s['title']}")
        out += [f"      {st:<5} {kind}: {', '.join(v)}" + (f"  ({why})" if why else "") for (st, kind, why), v in n.items()] or ["      nothing to render without the final voice"]
    out += [f"  {s['step']}  needs a chat: {s['why']}" for s in p["needs_chat"]]
    out.append(f"  waiting: {len(p['waiting'])} step(s)" + "".join(f"\n      {s['step']} {s['why']}" for s in p["waiting"][:4]))
    out.append(f"  finished episodes the queue never touches: {', '.join(p['settled'])}")
    return "\n".join(out)


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("add", "json", "debug", "dry-run", "preview"):
        a.add_argument("--" + k, action="store_true")
    for k in ("home", "only", "root", "shots-py"):
        a.add_argument("--" + k)
    a = a.parse_args(argv)
    p = make(Q.find_home(a.home), a.add and not a.dry_run, a.only, Path(a.root) if a.root else ROOT, a.shots_py)
    print(json.dumps(p, ensure_ascii=False) if a.json else text(p))
    if a.debug:
        print(json.dumps([j for s in p["ready"] for j in s["jobs"]], ensure_ascii=False, indent=1), file=sys.stderr)
    return 0


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):
        _s.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
