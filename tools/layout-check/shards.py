#!/usr/bin/env python3
"""Biology Studio — layout check in parallel CI jobs (CIS). Owner doc: studio-docs/build/design-plan.md §7.

Why: the full layout check took 105 of the 120 minutes a CI run may last. CI now runs it as SHARDS jobs side by side and joins the results.
A run is a list of units (check.py): one page walk per size × theme × text, always with every screen in the same order (some faults only show
in that order, V5LF), and one per flow. Units are dealt out by how long each took, longest first, so a new size, screen or flow lands in a
shard by itself. A local `check.py` still runs everything in one go.

  python tools/layout-check/check.py --shard 2                     one shard (what each CI job runs; add --dry-run to list it)
  python tools/layout-check/shards.py                              the shard lists with their expected minutes (--only 2: one; --debug: every unit)
  python tools/layout-check/shards.py --merge DIR [--out DIR]      join DIR/layout-shard-*/: fails on any issue, and if a check was skipped or ran twice
  python tools/layout-check/shards.py --write-times REPORT...      refresh shard-times.json from report.json (CI's joined report is best)
  python tools/layout-check/shards.py --selftest                   the lists cover every check once; the join catches each kind of gap; checks.yml agrees
EDIT: SHARDS here + the `shard:` list in .github/workflows/checks.yml (the selftest compares them). MAX_MIN = the longest a shard may be expected to take.
"""
import argparse, ast, contextlib, io, json, re, shutil, sys, tempfile
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check as C

HERE = Path(__file__).resolve().parent
SHARDS = 4      # EDIT: how many jobs
MAX_MIN = 40    # EDIT: the selftest fails above this: add a shard
TIMES = HERE / "shard-times.json"
UNKNOWN = {"page": 45, "flow": 60}   # EDIT: seconds for a unit not measured yet


def all_units():
    return C.page_units() + C.FLOW_UNITS


def times():
    t = json.loads(TIMES.read_text(encoding="utf-8"))["seconds"] if TIMES.exists() else {}
    return {u: t.get(u, UNKNOWN["flow" if u in C.FLOW_UNITS else "page"]) for u in all_units()}


def partition(units=None, secs=None, n=SHARDS):
    """→ n lists of units, each in the order of the full run. Longest first, always to the shard with the least work."""
    units = units or all_units()
    secs = secs or times()
    load, out = [0.0] * n, [set() for _ in range(n)]
    for u in sorted(units, key=lambda u: -secs[u]):   # stable: the same lists in every job
        k = load.index(min(load))
        load[k] += secs[u]
        out[k].add(u)
    return [[u for u in units if u in s] for s in out]


def coverage(reports):
    """{shard: report} → issues: every unit, every screen of every page walk, the in-app tests — exactly once, and no result lost on the way."""
    out = [{"kind": "coverage", "what": f"shard {k}: no report, its checks did not run", "at": "shards"} for k in range(1, SHARDS + 1) if k not in reports]
    lost = {u for k, p in enumerate(partition(), 1) if k not in reports for u in p}   # one line for a missing shard, not thousands
    out += C.units_diff([u for u in all_units() if u not in lost], [u["unit"] for r in reports.values() for u in r["units"]])
    for k, r in reports.items():
        wrote, have = sum(u["n"] for u in r["units"]), sum(len(r[x]) for x in ("runs", "flows", "rotate"))
        if wrote != have:
            out.append({"kind": "coverage", "what": f"shard {k}: its units wrote {wrote} results, the report has {have}", "at": "shards"})
        out += [{"kind": "coverage", "what": f"{u['unit']}: wrote no result", "at": f"shard {k}"} for u in r["units"] if not u["n"] and u["unit"] != "files"]
    want = [f"{u} {s}" for u in C.page_units() if u not in lost for s in C.SCREENS]
    pages = tuple(f"{u} " for u in C.page_units())
    rows = [(k, x["at"]) for k, r in reports.items() for x in r["runs"]]
    got = Counter(at for _, at in rows if at.startswith(pages))
    extra = Counter(at for _, at in {x for x in rows if not x[1].startswith(pages)})   # the drills write screen rows too ("390x844 100% drill day")
    out += [{"kind": "coverage", "what": f"checked in {c} shards", "at": at} for at, c in extra.items() if c > 1]
    out += [{"kind": "coverage", "what": f"screen {'skipped' if not got[w] else f'checked {got[w]} times'}", "at": w} for w in want if got[w] != 1]
    out += [{"kind": "coverage", "what": "screen not in the list", "at": g} for g in got.keys() - set(want)]
    n = sum(bool(r["tests"]) for r in reports.values())
    if n != 1 and not (n == 0 and C.page_units()[0] in lost):
        out.append({"kind": "coverage", "what": f"in-app tests ran in {n} shards, want 1", "at": "?test=1"})
    flows = Counter(f for r in reports.values() for f in {x["flow"] for x in r["flows"]})
    out += [{"kind": "coverage", "what": f"flow ran in {c} shards: {f}", "at": "shards"} for f, c in flows.items() if c > 1]
    return out


def merge(src, out, debug=False):
    reports, dirs = {}, {}
    for d in sorted(Path(src).glob("layout-shard-*")):
        k = int(d.name.rsplit("-", 1)[1])
        if (d / "report.json").exists():
            reports[k], dirs[k] = json.loads((d / "report.json").read_text(encoding="utf-8")), d
    gaps = coverage(reports)
    R = {"started": min((r["started"] for r in reports.values()), default="no shard reported"), "tests": None, "tests3d": 0, "shards": {}}
    for key in ("runs", "issues", "colours", "rotate", "flows", "units"):
        R[key] = [x for k in sorted(reports) for x in reports[k][key]]
    R["issues"] = gaps + R["issues"]
    for k, r in sorted(reports.items()):
        R["shards"][k] = round(sum(u["s"] for u in r["units"]) / 60, 1)
        if r["tests"]:
            R["tests"], R["tests3d"] = r["tests"], r.get("tests3d", 0)
    out.mkdir(parents=True, exist_ok=True)
    size = {f"{w}×{h}": i for i, (_, w, h, *_) in reversed(list(enumerate(C.full_plan())))}
    shots = {}
    for part in ("pages", "flows"):   # contact sheets in the full run's order: sizes in turn, then the flows' pictures
        items = [(cls, label, dirs[k] / "shots" / name) for k in sorted(reports) for cls, label, name in reports[k].get("shots", {}).get(part, [])]
        for cls, label, p in sorted(items, key=lambda x: size.get(x[1].split(" ")[0], 999) if part == "pages" else 0):
            if p.exists():
                shots.setdefault(cls, []).append((label, p))
            else:
                R["issues"].append({"kind": "coverage", "what": f"picture missing: {p.name}", "at": label})
    C.contact(shots, out)
    for d in dirs.values():
        if (d / "shots").is_dir():
            shutil.copytree(d / "shots", out / "shots", dirs_exist_ok=True)
    (out / "report.json").write_text(json.dumps(R, indent=1, ensure_ascii=False), encoding="utf-8")
    C.write_md(R, out, len(C.viewports(False)), ["light", "dark"], [100, 125], C.SCREENS)
    if debug:
        for u in sorted(R["units"], key=lambda u: -u["s"]):
            print(f"  {u['s']:7.1f} s  {u['unit']}")
    print((out / "report.md").read_text(encoding="utf-8")[:3000])
    for g in gaps[:9]:
        print(f"::error title=layout-check coverage::{g['what']} — {g['at']}".replace("%", "%25"))
    n = len(R["issues"])
    mins = ", ".join(f"{k}: {m} min" for k, m in R["shards"].items())
    print(f"::notice title=layout-check shards::{len(R['units'])} of {len(all_units())} units, {len(R['runs'])} screen checks, {n} issues. Checking time per shard {mins}")
    print(f"{'FAIL' if n else 'PASS'}: {n} issues ({len(gaps)} coverage) · report {out}/report.md")
    return 1 if n else 0


def write_times(files):
    t = {}
    for f in files:
        t.update({u["unit"]: u["s"] for u in json.loads(Path(f).read_text(encoding="utf-8"))["units"]})
    keep = {u: t[u] for u in all_units() if u in t}
    TIMES.write_text(json.dumps({"purpose": "Seconds per layout-check unit, for balancing the CI shards only. Written by shards.py --write-times; never edit by hand.", "seconds": keep}, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{TIMES.name}: {len(keep)} of {len(all_units())} units")
    return 0


# ---- selftest ----
def ungated(src):
    """Names of the U.start("...") gates in run(), and the lines where run() checks something outside a gate (it would run in every shard, or in none)."""
    run = next(n for n in ast.parse(src).body if isinstance(n, ast.AsyncFunctionDef) and n.name == "run")
    names, loose = [], []
    fine = ("p.chromium.launch(", "browser.close(", "async_playwright(")   # EDIT: what run() may do outside a unit
    summing = ("report['flows']", "report['tests'] or []")   # the loops at the end that turn failed results into issues

    def gate(test):
        """The name given to a bare U.start(...): `x or U.start()` is no gate."""
        ok = isinstance(test, ast.Call) and ast.unparse(test.func) == "U.start"
        return test.args[0] if ok else None

    def visit(node, inside):
        if isinstance(node, ast.If) and gate(node.test) is not None:
            if isinstance(gate(node.test), ast.Constant):
                names.append(gate(node.test).value)
            block(node.body, True)
            return block(node.orelse, inside)
        if isinstance(node, ast.For) and ast.unparse(node.iter) in summing:
            loose.extend(n.lineno for n in ast.walk(node) if isinstance(n, ast.Await))   # they only read results
            return
        if not inside:
            text = ast.unparse(node) if isinstance(node, (ast.AugAssign, ast.Expr)) else ""   # only where it is read: printing every node is slow
            opens = isinstance(node, ast.Await) and not ast.unparse(node.value).startswith(fine)
            opens |= isinstance(node, (ast.AsyncWith, ast.AsyncFor)) and not ast.unparse(node.items[0] if isinstance(node, ast.AsyncWith) else node.iter).startswith(fine)
            writes = isinstance(node, (ast.AugAssign, ast.Expr)) and text.startswith("report['issues']") and "U.done" not in text
            if opens or writes:
                loose.append(node.lineno)
        for _, val in ast.iter_fields(node):
            block(val if isinstance(val, list) else [val], inside)

    def block(items, inside):
        for c in items:
            if isinstance(c, ast.AST):
                visit(c, inside)
                if isinstance(c, ast.If) and isinstance(c.test, ast.UnaryOp) and gate(c.test.operand) is not None and isinstance(c.body[-1], ast.Continue):
                    inside = True   # `if not U.start(unit): continue` gates the rest of the loop
    visit(run, False)
    return names, sorted(set(loose))


def fake(units):
    """A clean shard report in the shape of a real one: page rows; for a flow a flow row, a rotate row and (the drills) screen rows with their own labels."""
    r = {"started": "selftest", "units": [], "issues": [], "colours": [], "rotate": [], "runs": [], "flows": [], "shots": {"pages": [], "flows": []},
         "tests": [{"name": "t", "ok": True}] if C.page_units()[0] in units else None, "tests3d": 1}
    for u in units:
        n = 0
        if u not in C.FLOW_UNITS:
            r["runs"] += [{"at": f"{u} {s}", "class": "dev-p", "issues": 0} for s in C.SCREENS]
            n = len(C.SCREENS)
        elif u != "files":
            r["flows"].append({"flow": f"{u} flow", "ok": True})
            r["rotate"].append({"size": f"844x390 {u}", "ok": True})
            n = 2
        if u == "drill":
            r["runs"] += [{"at": f"390x844 100% {x}", "class": "dev-p", "issues": 0} for x in ("drill day", "trace start")]
            n += 2
        r["units"].append({"unit": u, "s": 1.0, "n": n})
    return r


def selftest():
    res = []

    def ok(name, cond, info=""):
        res.append(bool(cond))
        print(("ok " if cond else "BAD"), name, "" if cond else str(info)[:400])
    units, parts, secs = all_units(), partition(), times()
    ok("unit names are unique", len(set(units)) == len(units), [u for u, c in Counter(units).items() if c > 1])
    ok("the page walks are every size × theme × text of the matrix, the real tablets and big text",
       len(C.page_units()) == len(C.viewports(False)) * 4 + len(C.REAL) * 4 + len(C.BIG) * len(C.BIG_TEXT))
    ok(f"the {SHARDS} shard lists hold every unit exactly once", Counter(u for p in parts for u in p) == Counter(units))
    ok("no shard is empty", all(parts))
    ok("the lists are the same every time", parts == partition())
    known = json.loads(TIMES.read_text(encoding="utf-8"))["seconds"] if TIMES.exists() else {}
    print(f"    ({sum(u in known for u in units)} of {len(units)} units have a measured time)")
    m = [sum(secs[u] for u in p) / 60 for p in parts]
    ok(f"no shard is expected above {MAX_MIN} min", max(m) <= MAX_MIN, m)
    extra = partition(units + ["new"], {**secs, "new": 5})
    ok("a new unit lands in one shard by itself", sum("new" in p for p in extra) == 1)
    names, loose = ungated((HERE / "check.py").read_text(encoding="utf-8"))
    ok("every flow in check.py run() has its unit, once", Counter(names) == Counter(C.FLOW_UNITS), set(names) ^ set(C.FLOW_UNITS))
    ok("nothing in run() opens a page outside a unit", not loose, loose)
    bad = 'async def run(a):\n    if U.start("a"):\n        await x()\n    await y()\n    for u in z:\n        await v()\n        if not U.start(u):\n            continue\n        await w()\n'
    ok("... and that rule catches a loose check", ungated(bad) == (["a"], [4, 6]), ungated(bad))
    for what, line in [("async with", "async with browser.page() as p: pass"), ("a second file check", "report['issues'] += shell_diff()"), ("x or U.start()", "if x or U.start('a'):\n        await y()")]:
        ok(f"... also: {what}", ungated("async def run(a):\n    " + line)[1], line)
    y = (C.ROOT / ".github/workflows/checks.yml").read_text(encoding="utf-8")
    got = re.search(r"^\s+shard: \[([\d, ]+)\]", y, re.M)
    ok("checks.yml runs exactly these shards", got and [int(x) for x in got[1].split(",")] == list(range(1, SHARDS + 1)), got and got[1])
    jobs = re.findall(r"^  (\w[\w-]*):\s*$", y.split("\njobs:")[1], re.M)
    needs = re.search(r"^    needs: \[([^\]]+)\]", y, re.M)
    ok("the summary job `checks` waits for every other job", needs and {x.strip() for x in needs[1].split(",")} == set(jobs) - {"checks"} and "checks" in jobs, jobs)

    def quick(change):   # the join's rules on reports in memory (the whole join, with files, is run for the first and last case)
        reps = {k: fake(p) for k, p in enumerate(parts, 1)}
        change(reps)
        iss = coverage(reps) + [i for r in reps.values() for i in r["issues"]]
        return int(bool(iss)), iss

    def joined(change=None):
        tmp = Path(tempfile.mkdtemp(prefix="bio-shards-"))
        try:
            reps = {k: fake(p) for k, p in enumerate(parts, 1)}
            if change:
                change(reps)
            for k, r in reps.items():
                (tmp / f"layout-shard-{k}").mkdir()
                (tmp / f"layout-shard-{k}" / "report.json").write_text(json.dumps(r), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                code = merge(tmp, tmp / "out")
            return code, json.loads((tmp / "out" / "report.json").read_text(encoding="utf-8"))["issues"]
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    first = next(k for k, p in enumerate(parts, 1) if C.page_units()[0] in p)
    other = first % SHARDS + 1
    flow = next((k, u) for k, p in enumerate(parts, 1) for u in p if u in C.FLOW_UNITS and u != "files")
    drill = next(k for k, p in enumerate(parts, 1) if "drill" in p)
    code, iss = joined()
    ok("join: all shards clean → pass", code == 0 and not iss, iss[:3])
    for name, change, word in [
        ("a shard gave no report", lambda r: r.pop(1), "shard 1: no report"),
        ("a unit was skipped", lambda r: r[2]["units"].pop(), "did not run"),
        ("a flow's results got lost", lambda r: r[flow[0]]["flows"].clear(), "the report has"),
        ("a flow wrote nothing", lambda r: next(u for u in r[flow[0]]["units"] if u["unit"] == flow[1]).update(n=0), "wrote no result"),
        ("a drill ran in two shards", lambda r: r[drill % SHARDS + 1]["runs"].append({"at": "390x844 100% drill day"}), "checked in 2 shards"),
        ("a unit ran twice", lambda r: r[1]["units"].append(r[2]["units"][0]), "ran 2 times"),
        ("an unknown unit ran", lambda r: r[1]["units"].append({"unit": "zzz", "s": 1, "n": 0}), "not in the unit list"),
        ("one screen was skipped", lambda r: r[1]["runs"].pop(0), "screen skipped"),
        ("one screen was checked twice", lambda r: r[2]["runs"].append(r[2]["runs"][0]), "checked 2 times"),
        ("the in-app tests did not run", lambda r: r[first].update(tests=None), "ran in 0 shards"),
        ("the in-app tests ran twice", lambda r: r[other].update(tests=r[first]["tests"]), "ran in 2 shards"),
        ("a flow ran in two shards", lambda r: r[flow[0] % SHARDS + 1]["flows"].append({"flow": f"{flow[1]} flow", "ok": True}), "flow ran in 2 shards"),
        ("a shard found an issue", lambda r: r[2]["issues"].append({"kind": "overlap", "what": "x", "at": "y"}), "x"),
    ]:
        code, iss = (joined if name in ("a shard gave no report", "a shard found an issue") else quick)(change)
        ok(f"join: {name} → fail", code == 1 and any(word in i["what"] for i in iss), iss[:3])
    print(f"{'PASS' if all(res) else 'FAIL'}: shards selftest {sum(res)}/{len(res)}")
    return 0 if all(res) else 1


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--merge", metavar="DIR", help="join the shard reports in DIR/layout-shard-*/")
    ap.add_argument("--out", default=str(C.ROOT / "out" / "layout-check"))
    ap.add_argument("--write-times", nargs="+", metavar="REPORT")
    ap.add_argument("--only", type=int, metavar="K", help="list one shard")
    ap.add_argument("--dry-run", action="store_true", help="list the shards, write nothing (the default)")
    ap.add_argument("--debug", action="store_true", help="also print every unit with its seconds")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.merge and not a.dry_run:
        return merge(a.merge, Path(a.out), a.debug)
    if a.write_times and not a.dry_run:
        return write_times(a.write_times)
    secs = times()
    for k, p in enumerate(partition(), 1):
        if a.only in (None, k):
            pages = sum(u not in C.FLOW_UNITS for u in p)
            print(f"shard {k}: {pages} page walks + {len(p) - pages} flows, about {sum(secs[u] for u in p) / 60:.0f} min")
            if a.debug:
                print("\n".join(f"  {secs[u]:7.1f} s  {u}" for u in p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
