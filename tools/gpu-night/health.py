"""What the GPU runner reads from the laptop before and while it renders (GNQ). Owner doc: tools/gpu-night/README.md.
Standard library only; reads, never changes anything. Windows only (elsewhere a test file stands in: Fake).
  python tools/gpu-night/health.py        print one reading"""
import ctypes, json, os, re, shutil, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "render-queue"))
import sensors as X      # noqa: E402  nvidia-smi, typeperf helpers of the render queue

WIN = os.name == "nt"
# EDIT: command lines that mean "a chat is running browser checks" (they need the memory and the processor, and their timings must not be disturbed)
CHECKS = re.compile(r"layout-check[\\/]check\.py|card_drills\.py|--page-check|stills[\\/]stills\.py", re.I)
HEADLESS = re.compile(r"^(chrome-headless-shell|headless_shell)", re.I)
BROWSER = re.compile(r"^(chrome|msedge|chromium)\.exe$", re.I)


# ---------------------------------------------------------------------------------------------------------- Windows readings
def memory():
    """(total GB, free GB)"""
    class M(ctypes.Structure):
        _fields_ = [("n", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(k, ctypes.c_ulonglong) for k in ("total", "free", "pt", "pf", "vt", "vf", "ve")]
    m = M(n=ctypes.sizeof(M))
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
        return None
    return round(m.total / 2**30, 1), round(m.free / 2**30, 1)


def on_mains():
    class P(ctypes.Structure):
        _fields_ = [("ac", ctypes.c_ubyte), ("flag", ctypes.c_ubyte), ("pct", ctypes.c_ubyte), ("saver", ctypes.c_ubyte), ("life", ctypes.c_ulong), ("full", ctypes.c_ulong)]
    p = P()
    if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(p)) or p.ac == 255:
        return None
    return p.ac == 1


def idle_s():
    """Seconds since the owner last touched mouse, keyboard or touch pad (this Windows session)."""
    class L(ctypes.Structure):
        _fields_ = [("n", ctypes.c_uint), ("t", ctypes.c_uint)]
    v = L(n=ctypes.sizeof(L))
    if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(v)):
        return None
    return ((ctypes.windll.kernel32.GetTickCount() - v.t) & 0xFFFFFFFF) / 1000


def parent():
    """A function that says whether the program that started this one is still there."""
    if not WIN:
        return lambda: True
    k = ctypes.WinDLL("kernel32")
    k.OpenProcess.restype, k.WaitForSingleObject.argtypes = ctypes.c_void_p, [ctypes.c_void_p, ctypes.c_ulong]
    h = k.OpenProcess(0x100000, False, os.getppid())      # SYNCHRONIZE
    return (lambda: k.WaitForSingleObject(h, 0) != 0) if h else (lambda: True)


def processes():
    """[(pid, parent pid, name, command line)]; the command line only of the programs we judge. No PowerShell: that took 12 s on a busy laptop."""
    from ctypes import wintypes as W

    class E(ctypes.Structure):
        _fields_ = [("n", W.DWORD), ("use", W.DWORD), ("pid", W.DWORD), ("heap", ctypes.c_size_t), ("mod", W.DWORD), ("th", W.DWORD), ("ppid", W.DWORD), ("pri", ctypes.c_long), ("fl", W.DWORD), ("name", ctypes.c_wchar * 260)]

    class U(ctypes.Structure):
        _fields_ = [("len", ctypes.c_ushort), ("max", ctypes.c_ushort), ("buf", ctypes.c_void_p)]
    k, nt = ctypes.WinDLL("kernel32"), ctypes.WinDLL("ntdll")
    k.CreateToolhelp32Snapshot.restype = W.HANDLE
    k.OpenProcess.restype = W.HANDLE
    k.OpenProcess.argtypes = [W.DWORD, W.BOOL, W.DWORD]
    for f in (k.Process32FirstW, k.Process32NextW):
        f.argtypes = [W.HANDLE, ctypes.c_void_p]
    k.CloseHandle.argtypes = [W.HANDLE]
    nt.NtQueryInformationProcess.argtypes = [W.HANDLE, ctypes.c_int, ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p]

    def cmdline(pid):
        h = k.OpenProcess(0x1000, False, pid)      # QUERY_LIMITED_INFORMATION
        if not h:
            return ""
        try:
            b = ctypes.create_string_buffer(65536 + 64)
            if nt.NtQueryInformationProcess(h, 60, b, len(b), None):      # 60 = ProcessCommandLineInformation
                return ""
            u = U.from_buffer(b)
            return ctypes.wstring_at(u.buf, u.len // 2) if u.buf else ""
        finally:
            k.CloseHandle(h)
    snap = k.CreateToolhelp32Snapshot(2, 0)
    if snap in (None, W.HANDLE(-1).value):
        return None
    out, e = [], E(n=ctypes.sizeof(E))
    try:
        ok = k.Process32FirstW(snap, ctypes.byref(e))
        while ok:
            judge = re.match(r"python|chrome|msedge|chromium|headless|node", e.name, re.I)
            out.append((e.pid, e.ppid, e.name, cmdline(e.pid) if judge else ""))
            ok = k.Process32NextW(snap, ctypes.byref(e))
    finally:
        k.CloseHandle(snap)
    return out or None


def cpu():
    """{load %, limit %}. Windows gives no processor temperature without admin rights on this laptop, so the cap uses what it does give:
    `% Performance Limit` = 100 while the processor may run at full speed, lower as soon as heat (or power) holds it back."""
    t = X.out_of(["typeperf", r"\Processor Information(_Total)\% Performance Limit", r"\Processor Information(_Total)\% Processor Time", "-sc", "2"], 30)
    rows = [re.findall(r'"([^"]*)"', x) for x in t.splitlines() if x.startswith('"')]
    try:
        return {"limit": round(float(rows[-1][1])), "load": round(float(rows[-1][2]))}
    except (IndexError, ValueError):
        return None


def family(procs, root):
    """The pids of `root` and everything it started."""
    own, more = {root}, True
    while more:
        more = {p for p, pp, *_ in procs if pp in own} - own
        own |= more
    return own


def judge_processes(procs, own):
    """(browser checks running, another Blender running): short names, or [] each"""
    checks, blender = [], []
    for pid, _, name, cmd in procs:
        if pid in own:
            continue
        m = CHECKS.search(cmd)
        if m and name.lower().startswith("python"):
            checks.append(m[0].replace("\\", "/").split("/")[-1] if "page" not in m[0] else "page-check")
        elif (HEADLESS.match(name) or BROWSER.match(name) and "--headless" in cmd) and cmd and "--type=" not in cmd:      # --type= : a part of a browser named already; no command line: it is ending
            checks.append(f"headless browser (process {pid})")
        elif name.lower() == "blender.exe":
            blender.append(f"Blender {pid}")
    return sorted(set(checks)), blender


class Laptop:
    """The real readings. fast() is asked every 2 s, full() once a minute."""

    def __init__(self, drive):
        self.drive = drive

    def fast(self):
        return {"idle_s": idle_s()}

    def full(self, own=None):
        mains = on_mains()
        gpu = mains is not False      # on battery: don't wake the GPU or the processor every minute
        t = X.out_of(["nvidia-smi", "--query-gpu=temperature.gpu", "--format=csv,noheader,nounits"]).strip().splitlines() if gpu else []
        mem, procs = memory(), processes()
        checks, blender = judge_processes(procs, family(procs, own or os.getpid())) if procs else (None, None)
        return {"t": time.time(), "gpu_c": int(t[0]) if t and t[0].strip().isdigit() else None, "cpu": cpu() if gpu else None, "ram_total": mem and mem[0], "ram_free": mem and mem[1],
                "disk_free": round(shutil.disk_usage(self.drive).free / 1e9), "mains": mains, "checks": checks, "blender": blender, **self.fast()}


class Fake:
    """Readings from a JSON file (tests)."""

    def __init__(self, path):
        self.path = Path(path)

    def full(self, own=None):
        return {"t": time.time(), "gpu_c": 50, "cpu": {"limit": 100, "load": 10}, "ram_total": 16.0, "ram_free": 9.0, "disk_free": 400, "mains": True, "checks": [], "blender": [], "idle_s": 9999,
                **json.loads(self.path.read_text(encoding="utf-8"))}

    def fast(self):
        return {"idle_s": self.full()["idle_s"]}


if __name__ == "__main__":
    t0 = time.time()
    r = Laptop(HERE).full()
    print(json.dumps(r, indent=1), f"\nread in {time.time() - t0:.1f} s")
