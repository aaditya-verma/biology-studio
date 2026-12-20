"""V5LF: print the layout-check issues as GitHub error annotations, so a red Layout check says what failed
on the run page and through the public check-runs API (logs and artifacts need a sign-in; annotations don't).
GitHub keeps at most 10 error annotations per step, so issues are grouped by rule + screen and the
biggest groups go first. Never fails the job (exit 0 always). EDIT: MAX, the grouping key.
Local use: python tools/layout-check/ci_annotate.py [report.json]  (--debug prints every issue)."""
import json, sys
from collections import OrderedDict
from pathlib import Path

MAX = 10   # GitHub: 10 error annotations per step


def esc(s):   # workflow-command escaping for the message part
    return str(s).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def esc_prop(s):   # properties (title=) also escape : and ,
    return esc(s).replace(":", "%3A").replace(",", "%2C")


def groups(issues):
    g = OrderedDict()
    for i in issues:
        words = [w for w in str(i.get("at", "")).split() if not (w[0].isdigit() or w in ("light", "dark"))]
        screen = words[0] if words else "(size only)"   # "820x1180 light 150% card" → card; "844x390 100% drill day" → drill; rotate/guide labels are sizes only
        g.setdefault((i.get("kind", "?"), screen), []).append(i)
    return sorted(g.items(), key=lambda kv: -len(kv[1]))


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # Windows consoles are cp1252; never crash (exit 0 always)
    debug = "--debug" in argv
    args = [a for a in argv if not a.startswith("--")]
    p = Path(args[0] if args else "out/layout-check/report.json")
    try:
        issues = json.loads(p.read_text(encoding="utf-8")).get("issues", [])
    except Exception as e:
        print(f"::warning title=layout-check::no report to annotate ({p}: {e})")
        return 0
    gs = groups(issues)
    print(f"{len(issues)} issues in {len(gs)} groups (rule · screen)")
    for n, ((kind, screen), items) in enumerate(gs):
        sizes = ", ".join(OrderedDict.fromkeys(str(i.get("at", "")) for i in items))
        msg = f"{kind} on {screen} ×{len(items)}: {str(items[0].get('what', ''))[:300]} — at {sizes[:400]}"
        print(("::error title=" + esc_prop("layout-check " + kind) + "::" if n < MAX else "  ") + esc(msg))
        if debug:
            for i in items:
                print("    ", i.get("at"), "|", str(i.get("what"))[:200])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
