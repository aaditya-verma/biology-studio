"""Which render code ONE shot uses (EPT, D-147). Owner doc: tools/render-queue/README.md §Look key.
The look key used to hash the whole of tools/look-dev/{shots,scene,disc}.py, so a new builder for one episode took back the finals of
every other shot (S1E01 lost its finals to D16 that way). This module hashes only what the shot can reach: it starts at shots.py
blender_main(), drops the branches this shot's own data switches off, and follows every name into shots.py, scene.py (`S.x`) and
disc.py (`D.x`); of a class only the methods somebody calls. Comments, docstrings, spacing and line ends do not count.

Branches it can switch off (three-valued: when in doubt the code stays in the key, so a doubt costs a render, never a wrong picture):
  build == "x"          the shot's builder (shots.py build_of)            seg.get("k") / seg["k"]   a segment key
  c.get("k")            a key of the resolved camera                       a.probe / a.debug          never set by the queue
Only where the name still means that: `seg` a parameter or the loop over spec["segs"], `c` set once from cam_of(seg, …), `build` set
once from build_of(…), `a` blender_main's parameter. Any other binding of the name in that function turns the shortcut off for it.
So: NEW LOOK CODE = A NEW TOP-LEVEL FUNCTION BEHIND A `build`, seg OR cam KEY. An edit to blender_main itself, or to code every shot
runs, still changes every key, and it should.
getattr / eval / exec / globals / import tricks, a `S.x` / `D.x` that is not found, or scene.py / disc.py under any other name than S / D
fall back to the whole files. A file of tools/look-dev that is not in MODULES can't be imported by the render code: an error says so.
First only `build` and a.probe / a.debug switch code off; then, if the code left does nothing with seg / c but read them (Trust), their keys do too.
  python tools/render-queue/codescope.py --shot S13 [--cut lesson] [--cam lesson] [--episode S1E01] [--debug]   what one shot uses
EDIT: DATA (names whose result is already in the key, or that never reach the picture)."""
import ast, copy, functools, hashlib, json
from pathlib import Path

ENTRY = "blender_main"
MODULES = {"S": "scene", "D": "disc"}                # how shots.py names them; "" = shots.py itself
OFF_ARGS = {"probe", "debug"}                       # blender_main arguments the queue never passes (rq.py command_for)
# EDIT: not followed. Data readers: their results are in the key (lookkey.parts). The rest is paths, records and checks, never the picture.
DATA = {"shots": {"timeline", "shot_info", "shot_spec", "cam_of", "build_of", "wanted", "size_of", "scene_hash", "code_hash", "text_bytes", "set_episode", "scene_files",
                  "EPISODE", "EP", "SCENES", "REPO", "HERE", "STUDIO_HOME", "TIMINGS", "WORD", "ADULT_BUILDS", "EXTRA_LAYERS", "VERSION", "BLENDER", "OUT", "SAMPLES", "SAMPLES_PREVIEW", "RES"},
        "scene": {"gpu_info", "sha256", "sh", "vram_used", "VramSampler"}, "disc": set()}
TRICKS = {"getattr", "eval", "exec", "globals", "locals", "vars", "__import__", "import_module", "compile"}
UNKNOWN = object()
QUIET = {"lru_cache", "cache", "staticmethod", "classmethod", "property", "contextmanager"}     # decorators that register nothing
READERS = {"dict", "len", "bool", "list", "sorted", "print", "str"}                              # builtins that only read a seg handed to them


class Whole(Exception):
    """Can't be scoped safely: use the whole files."""


# ------------------------------------------------------------------------------------------------------- one text per piece of code
def ser(n):
    """A text of the syntax tree that is the same in every Python version (ast.dump and unparse are not)."""
    if isinstance(n, ast.AST):
        if isinstance(n, ast.Constant):
            return f"C({type(n.value).__name__}:{n.value!r})"
        out = []
        for k, v in ast.iter_fields(n):
            if k in ("ctx", "type_comment", "type_ignores") or v is None or v == []:
                continue
            out.append(f"{k}={ser(v)}")
        return f"{type(n).__name__}({','.join(out)})"
    if isinstance(n, list):
        return "[" + ",".join(ser(x) for x in n) + "]"
    return repr(n)


def no_doc(body):
    return body[1:] if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str) else body


# ------------------------------------------------------------------------------------------------------------------- the shot's facts
class Facts:
    """What is known about this shot: its builder and its segments (each with `_cam`, the resolved camera)."""

    def __init__(self, build, segs):
        self.build, self.segs, self.unsure = build, segs, {"cam_lesson", "cam_short", "_cam"}      # not in segs as Blender sees them


def bindings(fn, name):
    """Every way `name` is bound inside fn, nested functions and comprehensions included."""
    out = [("param", None) for a in ast.walk(fn) if isinstance(a, ast.arg) and a.arg == name]
    for n in ast.walk(fn):
        if isinstance(n, ast.Assign) and any(isinstance(x, ast.Name) and x.id == name and isinstance(x.ctx, ast.Store) for t in n.targets for x in ast.walk(t)):
            out.append(("assign", n.value if len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) else None))
        elif isinstance(n, (ast.For, ast.comprehension)) and any(isinstance(x, ast.Name) and x.id == name for x in ast.walk(n.target)):
            out.append(("for", n.iter))
        elif isinstance(n, (ast.AugAssign, ast.AnnAssign, ast.NamedExpr, ast.Delete)) and any(isinstance(x, ast.Name) and x.id == name for t in (n.targets if isinstance(n, ast.Delete) else [n.target]) for x in ast.walk(t)):
            out.append(("other", None))
        elif isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n is not fn and n.name == name:
            out.append(("other", None))
        elif isinstance(n, (ast.Global, ast.Nonlocal)) and name in n.names:
            out.append(("other", None))
        elif isinstance(n, ast.withitem) and n.optional_vars is not None and any(isinstance(x, ast.Name) and x.id == name for x in ast.walk(n.optional_vars)):
            out.append(("other", None))
        elif isinstance(n, ast.ExceptHandler) and n.name == name:
            out.append(("other", None))
        elif isinstance(n, (ast.Import, ast.ImportFrom)) and any((a.asname or a.name) == name for a in n.names):
            out.append(("other", None))
        elif isinstance(n, ast.Subscript) and isinstance(n.ctx, (ast.Store, ast.Del)) and isinstance(n.value, ast.Name) and n.value.id == name:
            out.append(("other", None))      # seg["k"] = … : the data is no longer the shot's
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name) and n.func.value.id == name and n.func.attr in ("update", "pop", "setdefault", "clear", "popitem"):
            out.append(("other", None))
        elif type(n).__name__ in ("MatchAs", "MatchStar", "MatchMapping") and name in (getattr(n, "name", None), getattr(n, "rest", None)):
            out.append(("other", None))
    return out


def is_call(v, fn):
    return isinstance(v, ast.Call) and isinstance(v.func, ast.Name) and v.func.id == fn


def params(fn):
    return [a.arg for a in fn.args.posonlyargs + fn.args.args]


def is_mod_import(n):
    return isinstance(n, (ast.Import, ast.ImportFrom))


def imports(tree):
    """(module, name it gets, is it `from`) of every import in a piece of code."""
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            yield from ((a.name.split(".")[0], a.asname or a.name, False) for a in n.names)
        elif isinstance(n, ast.ImportFrom):
            yield (n.module or "").split(".")[0], None, True
            if not n.module:
                yield from ((a.name, None, True) for a in n.names)


def check_imports(tree, me):
    for mod, name, frm in imports(tree):
        if mod in MODULES.values() and (frm or MODULES.get(name) != mod):
            raise Whole(f"{me}: {mod}.py imported in another way than `import {mod} as {[k for k, v in MODULES.items() if v == mod][0]}`")


MUTATE = {"append", "extend", "insert", "update", "pop", "clear", "setdefault", "popitem", "sort", "reverse", "remove"}


class Trust:
    """Is the segment (and the camera) in the code this shot runs still what render.json says? An allow-list: a name that holds it may only
    be read (`.get`, `[…]`), compared, copied with `**`, or handed to a function that does no more. Anything else and nothing is switched
    off by a segment key. fns: {name: node} of the shots.py functions the shot reaches, rest: its other pieces."""

    def __init__(self, fns, rest):
        self.fns, self.par, self.memo = fns, {}, {}
        for top in [*fns.values(), *rest]:
            for n in ast.walk(top):
                self.par.update((id(c), n) for c in ast.iter_child_nodes(n))
        self.ok, self.loops = {k for k, f in fns.items() if "seg" in params(f) and self.reads(f, "seg")}, set()
        self.good = all(self.reads(f, "seg") for f in self.ok and [fns[k] for k in self.ok]) and all(self.spec(f) for f in fns.values())
        for top in rest:      # methods and top-level statements: not followed; a function named there (a table of builders) can be called with anything
            self.ok -= {n.id for n in ast.walk(top) if isinstance(n, ast.Name)}
            self.good &= not any(isinstance(n, ast.Name) and n.id in ("seg", "spec", "shot_spec") for n in ast.walk(top))
        if self.good:
            self.callers()

    def up(self, n):
        return self.par.get(id(n))

    def result(self, n):
        """What is done with a value read out of the segment: not stored into, not changed in place."""
        p = self.up(n)
        if isinstance(p, ast.Subscript) and p.value is n:
            return isinstance(p.ctx, ast.Load) and self.result(p)
        return not (isinstance(p, ast.Attribute) and (p.attr in MUTATE or p.attr.startswith("__")))

    def use(self, u):
        p = self.up(u)
        if isinstance(p, ast.Attribute):
            g = self.up(p)
            return p.attr == "get" and isinstance(g, ast.Call) and g.func is p and self.result(g)
        if isinstance(p, ast.Subscript):
            return p.value is u and isinstance(p.ctx, ast.Load) and self.result(p)
        if isinstance(p, ast.Dict):
            return any(k is None and v is u for k, v in zip(p.keys, p.values))
        if isinstance(p, ast.keyword):
            c = self.up(p)
            return isinstance(c, ast.Call) and p.arg is not None and self.handed(c, p.arg)
        if isinstance(p, ast.Call) and p.func is not u:
            return not any(isinstance(x, ast.Starred) for x in p.args) and self.handed(p, p.args.index(u))
        return isinstance(p, ast.Compare)

    def handed(self, call, at):
        name = call.func.id if isinstance(call.func, ast.Name) else ast.unparse(call.func)
        if name in READERS or name == "json.dumps" or name in DATA["shots"]:
            return True
        f = self.fns.get(name)
        if f is None:
            return False
        p = params(f)
        q = at if isinstance(at, str) else p[at] if at < len(p) else None
        return q in p and self.reads(f, q)

    def reads(self, f, name):
        """`name` is bound once in f and every use of it only reads."""
        k = (id(f), name)
        if k not in self.memo:
            self.memo[k] = True      # a function that calls itself
            self.memo[k] = len(bindings(f, name)) == 1 and all(self.use(n) for n in ast.walk(f) if isinstance(n, ast.Name) and n.id == name and isinstance(n.ctx, ast.Load))
        return self.memo[k]

    def spec(self, f):
        """`spec = shot_spec(…)`: read by key, and its "segs" only looped over by a name that is read, too."""
        for c in ast.walk(f):
            if isinstance(c, ast.Name) and c.id == "shot_spec":
                p = self.up(self.up(c))
                if not (isinstance(self.up(c), ast.Call) and isinstance(p, ast.Assign) and len(p.targets) == 1 and isinstance(p.targets[0], ast.Name) and p.targets[0].id == "spec" and len(bindings(f, "spec")) == 1):
                    return False
        for u in ast.walk(f):
            if isinstance(u, ast.Name) and u.id == "spec" and isinstance(u.ctx, ast.Load):
                p = self.up(u)
                if isinstance(p, ast.Subscript) and p.value is u and isinstance(p.slice, ast.Constant) and p.slice.value == "segs" and isinstance(p.ctx, ast.Load):
                    loop, num = self.up(p), False
                    if is_call(loop, "enumerate") and loop.args == [p]:
                        p, loop, num = loop, self.up(loop), True
                    t = loop.target if isinstance(loop, (ast.For, ast.comprehension)) and loop.iter is p else None
                    if num:
                        t = t.elts[1] if isinstance(t, ast.Tuple) and len(t.elts) == 2 else None
                    if not isinstance(t, ast.Name) or not self.reads(f, t.id):
                        return False
                    if t.id == "seg":
                        self.loops.add(f.name)
                elif not (isinstance(p, ast.Compare) or isinstance(p, ast.Call) and u in p.args and isinstance(p.func, ast.Name) and p.func.id in DATA["shots"]
                          or isinstance(p, ast.Attribute) and p.attr == "get" and isinstance(self.up(p), ast.Call) and self.up(p).args and isinstance(self.up(p).args[0], ast.Constant) and self.up(p).args[0].value != "segs" and self.result(self.up(p))):
                    return False
        return True

    def callers(self):
        """Keep in self.ok only functions whose `seg` is, at every call, the caller's own trusted segment."""
        home = {id(n): k for k, f in self.fns.items() for n in ast.walk(f)}
        while True:
            was = set(self.ok)
            for k, f in self.fns.items():
                for n in ast.walk(f):
                    if isinstance(n, ast.Name) and n.id in self.ok and isinstance(n.ctx, ast.Load):
                        c = self.up(n); at = params(self.fns[n.id]).index("seg")
                        got = None
                        if isinstance(c, ast.Call) and c.func is n and not any(isinstance(x, ast.Starred) for x in c.args):
                            got = c.args[at] if at < len(c.args) else next((x.value for x in c.keywords if x.arg == "seg"), None)
                        if not (isinstance(got, ast.Name) and got.id == "seg" and (home[id(n)] in self.ok or home[id(n)] in self.loops)):
                            self.ok.discard(n.id)
            if was == self.ok:
                return


def known_names(fn, honest=None):
    """The names of fn that surely mean seg / c / build / a here."""
    out = {}
    b = bindings(fn, "seg")
    if honest and honest.good and len(b) == 1 and (b[0][0] == "param" and fn.name in honest.ok or fn.name in honest.loops and b[0][0] == "for" and '"segs"' in ast.unparse(b[0][1]).replace("'", '"')):
        out["seg"] = "seg"
        b = bindings(fn, "c")
        if len(b) == 1 and b[0][0] == "assign" and is_call(b[0][1], "cam_of") and b[0][1].args and isinstance(b[0][1].args[0], ast.Name) and b[0][1].args[0].id == "seg" and honest.reads(honest.fns[fn.name], "c"):
            out["c"] = "cam"
    b = bindings(fn, "build")
    if len(b) == 1 and b[0][0] == "assign" and is_call(b[0][1], "build_of"):
        out["build"] = "build"
    b = bindings(fn, "a")
    if fn.name == ENTRY and [k for k, _ in b] == ["param"] and not any(isinstance(n, ast.Attribute) and isinstance(n.ctx, ast.Store) and isinstance(n.value, ast.Name) and n.value.id == "a" for n in ast.walk(fn)):
        out["a"] = "args"
    return out


def truth(e, names, facts, seg):
    """Is the test e true for this segment: True, False or UNKNOWN. An unknown operand may be decided by a later one, unless it calls something."""
    if isinstance(e, ast.UnaryOp) and isinstance(e.op, ast.Not):
        v = truth(e.operand, names, facts, seg)
        return UNKNOWN if v is UNKNOWN else not v
    if isinstance(e, ast.BoolOp):
        stop, doubt = isinstance(e.op, ast.Or), False
        for x in e.values:
            v = truth(x, names, facts, seg)
            if v is UNKNOWN:
                if any(isinstance(y, (ast.Call, ast.NamedExpr, ast.Await, ast.Yield)) for y in ast.walk(x)):
                    return UNKNOWN
                doubt = True
            elif v == stop:
                return stop
        return UNKNOWN if doubt else not stop
    v = value(e, names, facts, seg)
    return UNKNOWN if v is UNKNOWN else bool(v)


def value(e, names, facts, seg):
    """The value of expression e for one segment, or UNKNOWN."""
    ev = lambda x: value(x, names, facts, seg)  # noqa: E731
    if isinstance(e, ast.Constant):
        return e.value
    if isinstance(e, (ast.Tuple, ast.List, ast.Set)):
        v = [ev(x) for x in e.elts]
        return UNKNOWN if any(x is UNKNOWN for x in v) else tuple(v) if isinstance(e, ast.Tuple) else v
    if isinstance(e, ast.Name) and names.get(e.id) == "build":
        return facts.build
    if isinstance(e, ast.Attribute) and isinstance(e.value, ast.Name) and names.get(e.value.id) == "args" and e.attr in OFF_ARGS:
        return False
    box = lambda x: {"seg": seg, "cam": seg.get("_cam", {})}.get(names.get(x.id)) if isinstance(x, ast.Name) else None  # noqa: E731
    if isinstance(e, ast.Call) and isinstance(e.func, ast.Attribute) and e.func.attr == "get" and box(e.func.value) is not None and 1 <= len(e.args) <= 2 and not e.keywords and isinstance(e.args[0], ast.Constant):
        d = box(e.func.value)
        if e.args[0].value in facts.unsure:
            return UNKNOWN
        return d[e.args[0].value] if e.args[0].value in d else ev(e.args[1]) if len(e.args) == 2 else None
    if isinstance(e, ast.Subscript) and box(e.value) is not None and isinstance(e.slice, ast.Constant):
        return UNKNOWN if e.slice.value in facts.unsure else box(e.value).get(e.slice.value, UNKNOWN)
    if isinstance(e, ast.UnaryOp) and isinstance(e.op, ast.Not):
        v = truth(e.operand, names, facts, seg)
        return UNKNOWN if v is UNKNOWN else not v
    if isinstance(e, ast.BoolOp):            # as Python: the operand itself, not True / False
        for x in e.values:
            v = ev(x)
            if v is UNKNOWN or bool(v) == isinstance(e.op, ast.Or):
                return v
        return v
    if isinstance(e, ast.Compare) and len(e.ops) == 1:
        x, y, op = ev(e.left), ev(e.comparators[0]), e.ops[0]
        if x is UNKNOWN or y is UNKNOWN or isinstance(op, (ast.Is, ast.IsNot)) and not any(z is None or isinstance(z, bool) for z in (x, y)):
            return UNKNOWN
        try:
            return {ast.Eq: lambda: x == y, ast.NotEq: lambda: x != y, ast.Is: lambda: x is y, ast.IsNot: lambda: x is not y, ast.In: lambda: x in y, ast.NotIn: lambda: x not in y}[type(op)]()
        except (KeyError, TypeError):
            return UNKNOWN
    return UNKNOWN


class Prune(ast.NodeTransformer):
    """Drops the branches that are off in every segment of the shot (and keeps only the branch that is on in all of them)."""

    def __init__(self, names, facts):
        self.names, self.facts = names, facts

    def on(self, test):
        v = [truth(test, self.names, self.facts, s) for s in self.facts.segs]
        if not v or any(x is UNKNOWN for x in v) or len({bool(x) for x in v}) != 1:
            return None
        return bool(v[0])

    def visit_If(self, n):
        on = self.on(n.test)
        if on is None:
            return self.generic_visit(n)
        out = []
        for x in n.body if on else n.orelse:
            y = self.visit(x)
            out += y if isinstance(y, list) else [y] if y is not None else []
        return out or ast.Pass()

    def visit_IfExp(self, n):
        on = self.on(n.test)
        return self.generic_visit(n) if on is None else self.visit(n.body if on else n.orelse)


# ----------------------------------------------------------------------------------------------------------------- following the names
class Mod:
    """One file's top level: name → its statements; `always` = statements that can change others (they stay in the key once the file is used)."""

    def __init__(self, src):
        self.defs, self.always = {}, []
        for n in no_doc(ast.parse(src).body):
            if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
                self.defs.setdefault(n.name, []).append(n)
                if any({x.id if isinstance(x, ast.Name) else x.attr for x in ast.walk(d) if isinstance(x, (ast.Name, ast.Attribute))}.isdisjoint(QUIET) for d in n.decorator_list):
                    self.always.append(n)      # a decorator can put it in a table: `@reg def extra`
            elif isinstance(n, ast.Assign) and all(isinstance(x, (ast.Name, ast.Tuple)) for x in n.targets) and all(isinstance(x, ast.Name) for t in n.targets if isinstance(t, ast.Tuple) for x in t.elts):
                for x in (x for t in n.targets for x in ast.walk(t) if isinstance(x, ast.Name)):
                    self.defs.setdefault(x.id, []).append(n)
            elif isinstance(n, (ast.Import, ast.ImportFrom)) or isinstance(n, ast.If) and "__main__" in ast.unparse(n.test):
                continue
            else:
                self.always.append(n)


def used(n, sig={}, follow=True):
    """(plain names, (alias, attribute) pairs on S / D, every attribute name) in a piece of code."""
    names, pairs, attrs = set(), set(), set()
    fine = {id(x.value) for x in ast.walk(n) if isinstance(x, ast.Attribute)}
    for x in ast.walk(n):
        if isinstance(x, ast.Call) and isinstance(x.func, ast.Name):      # f(…, D, …) into a parameter that is also called D
            fine |= {id(y) for i, y in enumerate(x.args) if isinstance(y, ast.Name) and sig.get(x.func.id, [])[i:i + 1] == [y.id]} | {id(k.value) for k in x.keywords if isinstance(k.value, ast.Name) and k.arg == k.value.id}
    check_imports(n, "inside a function")
    for x in ast.walk(n):
        if follow and isinstance(x, ast.Name) and x.id in MODULES and id(x) not in fine:
            raise Whole(f"{x.id} (= {MODULES[x.id]}.py) used under another name or handed on")
        if isinstance(x, ast.Name):
            names.add(x.id)
        elif isinstance(x, ast.Attribute):
            attrs.add(x.attr)
            if isinstance(x.value, ast.Name) and x.value.id in MODULES:
                pairs.add((x.value.id, x.attr))
        elif is_call(x, "hasattr") and len(x.args) == 2 and isinstance(x.args[1], ast.Constant):
            attrs.add(x.args[1].value)
    if names & TRICKS or attrs & {"import_module"}:
        raise Whole(f"uses {', '.join(sorted(names & TRICKS)) or 'import_module'}")
    return names, pairs, attrs


def scope(src, facts):
    """{piece name: its text} of all code the shot reaches. src: {"shots": text, "scene": text, "disc": text}."""
    mods, trees = {k: Mod(v) for k, v in src.items()}, {k: ast.parse(v) for k, v in src.items()}
    for k, t in trees.items():
        for n in t.body:
            for x in [n] if is_mod_import(n) else [y for y in ast.walk(n) if is_mod_import(y)] if isinstance(n, (ast.If, ast.Try)) else []:
                check_imports(x, f"{k}.py")
    sigs = {k: {n.name: params(n) for n in t.body if isinstance(n, ast.FunctionDef)} for k, t in trees.items()}
    if ENTRY not in mods["shots"].defs:
        raise Whole(f"no {ENTRY}()")
    first = {}
    follow_names(mods, sigs, facts, None, first)
    top = mods["shots"].defs
    fns = {n: first[f"shots.{n}"] for n in top if len(top[n]) == 1 and isinstance(first.get(f"shots.{n}"), ast.FunctionDef)}
    out, attrs = follow_names(mods, sigs, facts, Trust(fns, [v for k, v in first.items() if k.startswith("shots") and v not in fns.values()]), {})
    for n in trees["shots"].body:      # how blender_main is started, and the default of every option the code above reads
        if isinstance(n, ast.If) and "__main__" in ast.unparse(n.test):
            out["shots:main"] = ser(n)
        elif isinstance(n, ast.FunctionDef) and n.name == "parse":
            for x in ast.walk(n):
                if isinstance(x, ast.Call) and isinstance(x.func, ast.Attribute) and x.func.attr == "add_argument":
                    dest = next((k.value.value for k in x.keywords if k.arg == "dest" and isinstance(k.value, ast.Constant)), None)
                    flags = {str(c.value).lstrip("-").replace("-", "_") for c in x.args if isinstance(c, ast.Constant)} if dest is None else {dest}
                    if flags & attrs or not x.args or not all(isinstance(c, ast.Constant) for c in x.args):
                        y = copy.deepcopy(x); y.keywords = [k for k in y.keywords if k.arg != "help"]
                        out["shots:option " + ",".join(sorted(flags))] = ser(y)
    return out


def follow_names(mods, sigs, facts, honest, nodes):
    """({piece name: its text}, every attribute name) reached from ENTRY; nodes gets {piece name: its pruned tree}."""
    out, attrs, classes, todo, seen, live = {}, set(), {}, [("shots", ENTRY)], set(), set()

    def take(mod, label, node):
        """Put one piece in and queue what it names."""
        nonlocal attrs
        out[label], nodes[label] = ser(node), node
        names, pairs, at = used(node, sigs[mod], mod == "shots")
        attrs |= at
        todo.extend((mod, x) for x in names if x in mods[mod].defs)
        for al, x in pairs:
            if al in mods[mod].defs:      # this file has a name of its own that looks like the module
                raise Whole(f"{mod}.py defines {al}")
            if mod == MODULES[al]:
                continue
            if x not in mods[MODULES[al]].defs and x not in DATA[MODULES[al]]:
                raise Whole(f"{MODULES[al]}.{x} is not found")
            todo.append((MODULES[al], x))
        if mod not in live:
            live.add(mod)
            for i, n in enumerate(mods[mod].always):
                take(mod, f"{mod}:top{i}", n)
    while True:
        while todo:
            mod, name = todo.pop()
            if (mod, name) in seen or name in DATA[mod]:
                continue
            seen.add((mod, name))
            for i, n in enumerate(mods[mod].defs[name]):
                label = f"{mod}.{name}" + (f"#{i}" if i else "")
                n = copy.deepcopy(n)      # an own copy: pruning changes it
                if isinstance(n, ast.ClassDef):
                    meth = {m.name: m for m in n.body if isinstance(m, ast.FunctionDef)}
                    classes[label] = (mod, meth)
                    n.body = [x for x in no_doc(n.body) if not isinstance(x, ast.FunctionDef)]
                elif isinstance(n, ast.FunctionDef):
                    n = Prune(known_names(n, honest), facts).generic_visit(n) if mod == "shots" else n
                    for f in ast.walk(n):
                        if isinstance(f, ast.FunctionDef):
                            f.body = no_doc(f.body)
                take(mod, label, n)
        for label, (mod, meth) in classes.items():
            for m, n in meth.items():
                if f"{label}.{m}" not in out and (m in attrs or m.startswith("__")):
                    n.body = no_doc(n.body)
                    take(mod, f"{label}.{m}", n)
                    todo.append((mod, m)) if m in mods[mod].defs else None
        if not todo and not any(f"{label}.{m}" not in out and (m in attrs or m.startswith("__")) for label, (_, meth) in classes.items() for m in meth):
            return out, attrs


@functools.lru_cache(maxsize=512)
def _hash(texts, build, segs):
    try:
        out = scope(dict(texts), Facts(build, json.loads(segs)))
    except Whole as e:
        return "whole:" + hashlib.sha256("\0".join(t for _, t in texts).encode("utf-8")).hexdigest(), str(e)
    return hashlib.sha256(json.dumps(out, sort_keys=True).encode("utf-8")).hexdigest(), None


@functools.lru_cache(maxsize=8)
def strangers(texts, folder):
    """Files of tools/look-dev that the render code imports and no key would see."""
    near = {p.stem for p in Path(folder).glob("*.py")} | {p.parent.name for p in Path(folder).glob("*/*.py")}
    return sorted({m for _, t in texts for m, _, _ in imports(ast.parse(t)) if m in near - {"shots", "scene", "disc"}})


def sources(SH):
    d = Path(SH.HERE).parent
    out = tuple((f, SH.text_bytes(d / f"{f}.py").decode("utf-8")) for f in ("shots", "scene", "disc"))
    if strangers(out, str(d)):
        raise ValueError(f"the render code imports {', '.join(strangers(out, str(d)))}.py, which no look id covers: put that code in shots.py, scene.py or disc.py")
    return out


def code_of(SH, build, segs):
    """The hash of the render code a shot with this builder and these segments uses ("whole:…" when it can't be scoped)."""
    return _hash(sources(SH), build, json.dumps(segs, sort_keys=True, default=str))[0]


def main():
    import argparse, sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import lookkey as K
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shot", "--only", dest="shot", required=True); ap.add_argument("--cut", default="lesson"); ap.add_argument("--cam", default="lesson")
    ap.add_argument("--episode", default="S1E01"); ap.add_argument("--timings"); ap.add_argument("--debug", action="store_true", help="also print the names left out")
    a = ap.parse_args()
    SH = K.load_shots(Path(__file__).resolve().parents[1] / "look-dev" / "shots.py", a.episode)
    p = K.parts(SH, a.cut, a.shot, a.cam, 128, 17, a.timings)
    src = dict(sources(SH))
    try:
        got = scope(src, Facts(p["build"], p["segs"]))
    except Whole as e:
        print(f"{a.shot}: the whole files ({e})")
        return
    print(f"{a.shot} · build {p['build']} · {len(got)} pieces · code {p['code'][:12]}\n  " + "\n  ".join(sorted(got)))
    if a.debug:
        rest = [f"{m}.{n}" for m, t in src.items() for n in Mod(t).defs if f"{m}.{n}" not in got]
        print(f"not in the key ({len(rest)}): " + ", ".join(sorted(rest)))


if __name__ == "__main__":
    main()
