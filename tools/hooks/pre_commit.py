#!/usr/bin/env python3
"""Biology Studio — pre-commit checks (PCH, DSK.q-SRC, D-137). Owner doc: studio-docs/build/setup-guide.md §6a.

Why: a DECISIONS edit makes content/E/sources.json stale; pushed like that, CI goes red at Card check (LTT, VPZ: 20-21 Dec 2026).
When DECISIONS.md, a card or steps.json (or sources.json itself) is staged, this runs card-check --write-sources, card-check and the tracker check
(progress map), stages the rebuilt files with the commit, and stops the commit if a check fails. Other commits pass at once.

It checks what is being COMMITTED: the staged files are copied to a temp folder and checked there, so unstaged edits (yours or
another chat's) can neither hide an error nor leak into sources.json. The I11 render guard needs git history: sync.bat and CI run it.

  git config core.hooksPath tools/hooks      turn it on in a clone (sync.bat does this)
  python tools/hooks/pre_commit.py           what git runs
      --dry-run   check the staged files, change nothing       --debug   print each step (or BIO_HOOK_DEBUG=1)
      --selftest  real commits in a throw-away copy of the repo [--only <word in the case name>]
EDIT: what starts the checks = TRIGGERS; the checks = CHECKS; the files the rebuild writes = GENERATED.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DECISIONS = "studio-docs/claude/DECISIONS.md"
STEPS = "studio-docs/build/steps.json"
SOURCES = "content/E/sources.json"
CARD_INDEX = "content/E/cards/index.json"
GENERATED = [SOURCES, "studio-docs/research/source-index.md", CARD_INDEX]   # all are written by --write-sources and compared by card-check
TRIGGERS = re.compile("^(?:" + "|".join([*map(re.escape, [DECISIONS, STEPS, *GENERATED]), r"content/[^/]+/cards/[^/]+\.json"]) + ")$")   # GENERATED: an old copy staged on its own is stale too
CHECKS = [("card-check --write-sources", ["tools/card-check/check.py", "--write-sources"]),
          ("card-check", ["tools/card-check/check.py"]),
          ("progress map (tracker check)", ["tools/tracker/check.py"])]
DEBUG = bool(os.environ.get("BIO_HOOK_DEBUG"))


def say(*a):
    print("[pre-commit]", *a, file=sys.stderr, flush=True)


def dbg(*a):
    if DEBUG:
        say("debug:", *a)


def git(*args, data=None):
    r = subprocess.run(["git", *args], cwd=ROOT, input=data, capture_output=True)
    if r.returncode:
        raise RuntimeError(f"git {args[0]}: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout


def staged_files():
    has_head = subprocess.run(["git", "rev-parse", "-q", "--verify", "HEAD"], cwd=ROOT, capture_output=True).returncode == 0
    base = "HEAD" if has_head else git("hash-object", "-t", "tree", "--stdin", data=b"").decode().strip()
    return [f for f in git("diff", "--cached", "--name-only", "--no-renames", "-z", base).decode("utf-8").split("\0") if f]


def run_checks(snap):
    """Run CHECKS inside the snapshot → True when all pass. git's own variables are removed: they point at the real repo."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(PYTHONUTF8="1", GIT_CEILING_DIRECTORIES=str(snap.parent))
    for name, cmd in CHECKS:
        t = time.time()
        r = subprocess.run([sys.executable, "-X", "utf8", *cmd], cwd=snap, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=300)
        dbg(f"{name}: exit {r.returncode}, {time.time() - t:.1f} s")
        if r.returncode:
            out = r.stdout.decode("utf-8", "replace").splitlines()
            bad = [x for x in out if re.match(r"\s*(?:ERROR|E |E-|✗|FAIL)", x)] or out[-25:]
            print("\n".join(bad[:40]), file=sys.stderr)
            say(f"FAILED: {name}. Nothing was committed. Fix it (or ask a chat), git add, commit again.")
            return False
    return True


def to_folder(f, blob, was):
    """Put a rebuilt file in the folder. The card index is also edited by hand: with unstaged edits there, only fp + changed are brought in (PRI)."""
    p, data = ROOT / f, git("cat-file", "blob", blob)
    if f == CARD_INDEX and p.exists():
        mine = p.read_bytes().replace(b"\r\n", b"\n")
        if git("hash-object", "--stdin", data=mine).decode().strip() != was:
            try:
                fresh, idx = {r["id"]: r for r in json.loads(data)["cards"]}, json.loads(mine)
                for r in idx["cards"]:
                    r.update({k: fresh[r["id"]][k] for k in ("fp", "changed") if r["id"] in fresh and k in fresh[r["id"]]})
            except (ValueError, KeyError, TypeError) as ex:
                say(f"your unstaged edits in {f} are left as they are ({type(ex).__name__}: not readable as the card index)")
                return
            data = (json.dumps(idx, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
            say(f"kept your unstaged edits in {f}; only the text fingerprints were brought up to date")
    p.write_bytes(data)


def hook(dry=False):
    hit = [f for f in staged_files() if TRIGGERS.match(f)]
    dbg("staged files that need the checks:", hit or "none")
    if not hit:
        return 0
    say(f"checking the staged files ({', '.join(hit[:3])}{' …' if len(hit) > 3 else ''}) ...")
    tmp = Path(tempfile.mkdtemp(prefix="bio-pre-commit-"))
    try:
        snap = tmp / "repo"
        git("checkout-index", "-a", "--ignore-skip-worktree-bits", f"--prefix={snap.as_posix()}/")
        if not run_checks(snap):
            return 1
        new, was = {}, {}
        for f in GENERATED:   # compare and stage with LF, as git stores them
            data = (snap / f).read_bytes().replace(b"\r\n", b"\n")
            blob = git("hash-object", "-w", "--stdin", data=data).decode().strip()
            old = git("ls-files", "-s", "--", f).decode().split()
            if old[1:2] != [blob]:
                new[f], was[f] = blob, (old[1:2] or [None])[0]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if not new:
        say("passed.")
        return 0
    if dry:
        say("passed; would rebuild and stage:", ", ".join(new))
        return 0
    # `git commit -- <paths>` commits from a temporary index: what a hook stages there never reaches the real one, which would
    # then hold the old sources.json as a staged change. So stop, leave the rebuilt files in the folder, and say what to add.
    if Path(os.environ.get("GIT_INDEX_FILE", "")).name.startswith("next-index-"):
        for f, blob in new.items():
            to_folder(f, blob, was[f])
        say("STOPPED: this commit makes", ", ".join(new), "out of date. Rebuilt in your folder, nothing committed.")
        say("Add to the same commit line:", " ".join(new))
        return 1
    for f, blob in new.items():
        git("update-index", "--add", "--cacheinfo", f"100644,{blob},{f}")
    for f, blob in new.items():   # the folder copy too
        to_folder(f, blob, was[f])
    subprocess.run(["git", "update-index", "-q", "--refresh"], cwd=ROOT, capture_output=True)
    say("passed; rebuilt and added to the commit:", ", ".join(new))
    return 0


# ---- selftest: real commits, in a copy of the repo (path with a space, Windows line-ending setting on) ----
def selftest(only=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_") and k != "BIO_HOOK_DEBUG"}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0")
    tmp = Path(tempfile.mkdtemp(prefix="bio-hook-test-"))
    src, w = tmp / "source", tmp / "bio clone"
    res = []

    def g(*a, cwd=None, ok=True):
        r = subprocess.run(["git", *a], cwd=cwd or w, env=env, capture_output=True)
        out = (r.stdout + r.stderr).decode("utf-8", "replace")
        if ok and r.returncode:
            raise RuntimeError(f"git {' '.join(a)}: {out}")
        return out.strip() if ok else (r.returncode, out)

    def ident(d):
        for k, v in (("user.name", "Selftest"), ("user.email", "selftest@example.invalid"), ("core.autocrlf", "true"), ("core.safecrlf", "false")):
            g("config", k, v, cwd=d)

    def commit(*a):
        return g("commit", "-m", "test", *a, ok=False)

    def edit(f, fn):
        p = w / f
        p.write_text(fn(p.read_text(encoding="utf-8")), encoding="utf-8")

    def decide(n):   # a new D-row = sources.json is stale
        edit(DECISIONS, lambda t: t.rstrip("\n") + f"\n| D-{n} | 1 Jan 2027 | selftest | – |\n")

    def committed(f):
        return g("show", f"HEAD:{f}")

    has = lambda n: f"D-{n}" in json.loads(committed(SOURCES))["decisions"]
    head = lambda: g("rev-parse", "HEAD")
    clean = lambda: g("status", "--porcelain") == ""
    card = "content/E/cards/E05.01.01.json"

    def t_unrelated():
        edit("README.md", lambda t: t + "\nx\n"); g("add", "README.md")
        c, o = commit()
        return c == 0 and "[pre-commit]" not in o, o

    def t_decisions():
        decide(998); g("add", DECISIONS)
        c, o = commit()
        return c == 0 and has(998) and clean(), o

    def t_half():
        decide(998); g("add", DECISIONS); decide(999)
        c, o = commit()
        return (c == 0 and has(998) and not has(999) and "D-999" in (w / DECISIONS).read_text(encoding="utf-8")
                and g("status", "--porcelain") == f"M {DECISIONS}"), o   # git's leading space is stripped by g()

    def t_hidden_error():   # the folder copy is fine, the staged one is broken: must still stop
        good = (w / STEPS).read_bytes()
        edit(STEPS, lambda t: t.replace('"status": "done"', '"status": "finnished"', 1)); g("add", STEPS)
        (w / STEPS).write_bytes(good)
        h = head(); c, o = commit()
        return c != 0 and head() == h and "finnished" in o, o

    def t_bad_card():
        edit(card, lambda t: t.replace('"mark": "', '"mark": "x', 1)); g("add", card)
        h, tree = head(), g("write-tree"); c, o = commit()
        return c != 0 and head() == h and g("write-tree") == tree and "E-mark" in o, o

    def t_bad_steps():
        edit(STEPS, lambda t: t[:-20]); g("add", STEPS)
        h = head(); c, o = commit()
        return c != 0 and head() == h and "progress map" in o, o

    def t_good_steps():
        edit(STEPS, lambda t: t.replace('"updated": "', '"updated": "1 Jan 2027 · selftest. Before: ', 1)); g("add", STEPS)
        c, o = commit()
        return c == 0 and "passed" in o and clean(), o

    def t_deleted_card():   # a card gone, the index not updated
        g("rm", "-q", card)
        h = head(); c, o = commit()
        return c != 0 and head() == h and "E-index" in o, o

    def t_commit_a():
        decide(998)
        c, o = commit("-a")
        return c == 0 and has(998) and clean(), o

    def t_commit_paths():   # stops with the line to add; that line then works
        decide(998)
        h = head(); c, o = commit("--", DECISIONS)
        m = re.search(r"Add to the same commit line: (.+)", o)
        if not (c != 0 and head() == h and m):
            return False, o
        c, o2 = commit("--", DECISIONS, *m.group(1).split())
        return c == 0 and has(998) and clean(), o + o2

    def t_pinned():   # R1b's render clone keeps its own disc.py with a skip-worktree pin: used as committed, left as it is
        pin = "tools/look-dev/disc.py"
        g("update-index", "--skip-worktree", pin); (w / pin).write_text("# pinned\n", encoding="utf-8"); decide(998); g("add", DECISIONS)
        try:
            c, o = commit()
            return (c == 0 and has(998) and g("ls-files", "-v", pin).startswith("S") and (w / pin).read_text(encoding="utf-8") == "# pinned\n"
                    and committed(pin) == g("show", f"{base}:{pin}")), o
        finally:
            g("update-index", "--no-skip-worktree", pin)

    def t_no_checker():   # a check that can't run stops the commit, it never waves it through
        g("rm", "-q", "tools/tracker/check.py"); decide(998); g("add", DECISIONS)
        h = head(); c, o = commit()
        return c != 0 and head() == h, o

    def t_dry():
        decide(998); g("add", DECISIONS); tree = g("write-tree")
        r = subprocess.run([sys.executable, "-X", "utf8", "tools/hooks/pre_commit.py", "--dry-run"], cwd=w, env=env, capture_output=True)
        o = r.stderr.decode("utf-8", "replace")
        return r.returncode == 0 and "would rebuild" in o and g("write-tree") == tree and "D-998" not in (w / SOURCES).read_text(encoding="utf-8"), o

    def t_lf():
        b = (w / "tools/hooks/pre-commit").read_bytes()
        return b.startswith(b"#!/bin/sh\n") and b"\r" not in b, repr(b[:40])

    def t_stale_alone():   # an old sources.json committed on its own must not get through (G-Eng S1)
        edit(SOURCES, lambda t: t.replace('"D-001",', "", 1))
        c, o = commit("-a")
        return not has(998) and has("001") and clean(), o

    def t_card_fp():   # PRI: a reworded card gets its new text fingerprint in the same commit; a new cite does not move it
        fp = lambda: next(r for r in json.loads(committed(CARD_INDEX))["cards"] if r["id"] == "E05.01.01")
        a = fp(); edit(card, lambda t: t.replace('"why": "', '"why": "So: ', 1)); g("add", card)
        c, o = commit(); b = fp()
        edit(card, lambda t: t.replace('"ev": "', '"ev": "x ', 1)); g("add", card)
        c2, o2 = commit()
        return c == 0 and c2 == 0 and a["fp"] != b["fp"] and b["changed"] > a["changed"] and fp() == b and clean(), o + o2

    def t_index_edit():   # PRI G-Eng: an unstaged hand edit in the card index survives a commit that rebuilds it
        edit(card, lambda t: t.replace('"why": "', '"why": "So: ', 1)); g("add", card)
        edit(CARD_INDEX, lambda t: t.replace('"title": "', '"title": "MINE ', 1))
        c, o = commit(); a = json.loads((w / CARD_INDEX).read_text(encoding="utf-8")); b = json.loads(committed(CARD_INDEX))
        row = lambda d: next(r for r in d["cards"] if r["id"] == "E05.01.01")
        return c == 0 and "MINE " in json.dumps(a) and "MINE " not in json.dumps(b) and row(a)["fp"] == row(b)["fp"], o

    def t_exec():   # Linux ignores a hook that is not executable; the copy above sets the bit itself, so look at the repo (G-Eng S2)
        m = git("ls-files", "-s", "--", "tools/hooks/pre-commit").decode()
        return m.startswith("100755"), f"file mode in git: {m or 'not added yet'} - run: git update-index --chmod=+x tools/hooks/pre-commit"

    def t_sync():
        t = (ROOT / "sync.bat").read_text(encoding="utf-8")
        return t.count("call :hooks") >= 2 and "git config core.hooksPath tools/hooks" in t, "sync.bat does not turn the hook on"

    cases = [("unrelated file: passes, no checks run", t_unrelated), ("DECISIONS staged: sources.json rebuilt into the commit", t_decisions),
             ("half-staged DECISIONS: only the staged part counts", t_half), ("staged error hidden by a good folder copy: blocked", t_hidden_error),
             ("bad card: blocked, staged files untouched", t_bad_card), ("broken steps.json: blocked", t_bad_steps),
             ("good steps.json: passes", t_good_steps), ("deleted card, index not updated: blocked", t_deleted_card),
             ("git commit -a: rebuilt into the commit", t_commit_a), ("git commit -- path: stops, says what to add", t_commit_paths),
             ("file pinned with skip-worktree: left alone", t_pinned), ("checker missing: blocked", t_no_checker), ("--dry-run changes nothing", t_dry),
             ("stale sources.json committed alone: put right", t_stale_alone), ("reworded card: new text fingerprint in the commit, a log line leaves it", t_card_fp), ("unstaged edit in the card index: kept", t_index_edit), ("hook is executable in git", t_exec), ("hook keeps LF line endings", t_lf), ("sync.bat turns the hook on", t_sync)]
    try:
        for f in git("ls-files", "-z", "-c", "-o", "--exclude-standard").decode("utf-8").split("\0"):
            if f and (ROOT / f).is_file():
                (src / f).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / f, src / f)
        g("init", "-q", "-b", "main", cwd=src); ident(src)
        subprocess.run([sys.executable, "-X", "utf8", "tools/card-check/check.py", "--write-sources"], cwd=src, env=env, check=True, capture_output=True)
        g("add", "-A", cwd=src); g("update-index", "--chmod=+x", "tools/hooks/pre-commit", cwd=src)
        g("commit", "-q", "-m", "base", cwd=src)
        g("clone", "-q", "-c", "core.autocrlf=true", str(src), str(w), cwd=tmp); ident(w)
        g("config", "core.hooksPath", "tools/hooks")
        base = head()
        if not run_checks(w):   # the cases start from the repo as it is: say so when that is the problem (G-Eng N5)
            print("FAIL: the repo itself fails the check above; fix that first, the hook was not tested")
            return 1
        for name, fn in cases:
            if only and only.lower() not in name.lower():
                continue
            g("reset", "-q", "--hard", base); g("clean", "-qfd")
            try:
                ok, out = fn()
            except Exception as ex:   # noqa: BLE001 — a crashed case is a failed case
                ok, out = False, f"{type(ex).__name__}: {ex}"
            res.append(ok)
            print(("PASS " if ok else "FAIL ") + name + ("" if ok else "\n" + out))
            if DEBUG and ok:
                print(out)
    finally:
        def unlock(fn, p, _):   # git marks its object files read-only on Windows
            os.chmod(p, 0o700); fn(p)
        shutil.rmtree(tmp, onerror=unlock)
    good = bool(res) and all(res)
    print(f"{'PASS' if good else 'FAIL'}: pre-commit selftest {sum(res)}/{len(res)}")
    return 0 if good else 1


def main():
    global DEBUG
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--debug", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--only", help="with --selftest: cases whose name holds this text")
    a = ap.parse_args()
    DEBUG = DEBUG or a.debug
    if a.selftest:
        return selftest(a.only)
    try:
        return hook(a.dry_run)
    except Exception as ex:   # noqa: BLE001 — anything unexpected stops the commit with one clear line
        say(f"STOPPED: the checks could not run ({type(ex).__name__}: {ex}). Nothing was committed.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
