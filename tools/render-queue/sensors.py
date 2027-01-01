"""What the render queue reads from and does to the computer (RQ): GPU temperature, which other programs use the GPU, the one-runner lock,
keeping Windows awake, and a Blender that always ends with the runner. Owner doc: tools/render-queue/README.md.
Standard library only. Windows parts use nvidia-smi, typeperf and the Win32 API; on Linux (CI) the same calls work with a sensor file.
  python tools/render-queue/sensors.py        print one reading"""
import contextlib, csv, ctypes, io, json, os, re, shutil, signal, subprocess, sys, threading, time
from pathlib import Path

WIN = os.name == "nt"
TEMP_EVERY, OTHERS_EVERY, OLD = 3, 15, 25      # EDIT: seconds between readings; a temperature older than OLD counts as unknown
QUIET = {"creationflags": subprocess.CREATE_NO_WINDOW} if WIN else {}
# Readings and short helper commands: normal Windows priority, also when a low-priority task started us (GNR: under load readings then took seconds, the planner minutes). Never for Blender.
BRISK = {"creationflags": subprocess.CREATE_NO_WINDOW | subprocess.NORMAL_PRIORITY_CLASS} if WIN else {}


def out_of(cmd, timeout=15):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, **BRISK)
        return r.stdout if r.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


class Hung(Exception):
    """A helper command did not end in time; it was ended, with everything it started that could be tied to it."""


def helper(name, cmd, timeout):
    """Run a helper command at normal priority. In time: its CompletedProcess. Too late: it is ended with everything it started (where that could be tied to it; if not, the text says so), and Hung names it.
    Never for a render. (On Windows what a helper leaves behind ends with it, also when it ended in time.)"""
    job = _job_object() if WIN else None
    kw = {"creationflags": BRISK["creationflags"] | (0x4 if job else 0)} if WIN else {"start_new_session": True}      # 0x4 = CREATE_SUSPENDED: in the job before it can start anything
    p, tied = None, not WIN

    def end():
        nonlocal job
        if job:
            job[0].CloseHandle(job[1])      # = ends what is still in it
            job = None
        if p and p.returncode is None:      # not read yet, so its number still is this helper's (Linux: its group, also when only a child is left)
            with contextlib.suppress(OSError):
                p.kill() if WIN else os.killpg(p.pid, signal.SIGKILL)
    try:
        p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", **kw)
        if job:
            tied = bool(job[0].AssignProcessToJobObject(job[1], int(p._handle)))
            if ctypes.WinDLL("ntdll").NtResumeProcess(ctypes.c_void_p(int(p._handle))):
                raise OSError(f"{name} could not be started")
        out, err = p.communicate(timeout=timeout)
        return subprocess.CompletedProcess(cmd, p.returncode, out, err)
    except subprocess.TimeoutExpired:
        end()
        with contextlib.suppress(subprocess.TimeoutExpired):
            p.communicate(timeout=5)
        raise Hung(f"{name} did not end within {timeout:g} s and was cut off" + ("" if tied else " (what it started could not be tied to it and may still run)")) from None
    finally:
        end()


# ------------------------------------------------------------------------------------------------------------------- one runner
class Lock:
    """The operating system holds the lock, so it is gone the moment the runner ends — also after a crash."""

    def __init__(self, f):
        self.f = f

    def close(self):
        if self.f:
            self.f.close()
            self.f = None


def lock(base):
    """A Lock, or None when another runner has it."""
    f = open(Path(base) / "runner.lock", "a+b")
    for _ in range(5):      # --status tests the lock for a moment; a real runner keeps it
        try:
            if WIN:
                import msvcrt
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return Lock(f)
        except OSError:
            time.sleep(0.2)
    f.close()
    return None


def locked(base):
    """Is a runner working here? Writes nothing."""
    p = Path(base) / "runner.lock"
    if not p.exists():
        return False
    try:
        with open(p, "r+b") as f:
            if WIN:
                import msvcrt
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return False
    except OSError:
        return True


@contextlib.contextmanager
def awake():
    """Windows must not go to sleep while the queue runs (the screen may)."""
    if WIN:
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)      # ES_CONTINUOUS | ES_SYSTEM_REQUIRED
    try:
        yield
    finally:
        if WIN:
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)


# --------------------------------------------------------------------------------------------------- Blender ends with the runner
def _job_object():
    """A Windows job that kills what is in it when its last handle closes (= when the runner ends, however it ends)."""
    from ctypes import wintypes as W

    class Basic(ctypes.Structure):
        _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64), ("LimitFlags", W.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                    ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", W.DWORD), ("Affinity", ctypes.c_size_t), ("PriorityClass", W.DWORD), ("SchedulingClass", W.DWORD)]

    class Ext(ctypes.Structure):
        _fields_ = [("Basic", Basic), ("Io", ctypes.c_uint64 * 6), ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                    ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.restype = W.HANDLE
    k.CreateJobObjectW.argtypes = [ctypes.c_void_p, W.LPCWSTR]
    k.SetInformationJobObject.argtypes = [W.HANDLE, ctypes.c_int, ctypes.c_void_p, W.DWORD]
    k.AssignProcessToJobObject.argtypes = [W.HANDLE, W.HANDLE]
    k.CloseHandle.argtypes = [W.HANDLE]
    h = k.CreateJobObjectW(None, None)
    e = Ext()
    e.Basic.LimitFlags = 0x2000      # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    if not h or not k.SetInformationJobObject(h, 9, ctypes.byref(e), ctypes.sizeof(e)):
        return None
    return k, h


def _die_with_parent():
    ctypes.CDLL(None).prctl(1, signal.SIGKILL)      # Linux: PR_SET_PDEATHSIG


def unthrottle(pid):
    """Windows gives a program without a window its slow power mode (EcoQoS): Blender then renders 2–3 times slower (measured in R1b, RS1).
    This switches it off for one process: PROCESS_POWER_THROTTLING_STATE {version 1, control = speed + timer, state = off}. The picture is
    the same, pixel for pixel. True when Windows says yes; True and nothing done on other systems."""
    if not WIN:
        return True
    from ctypes import wintypes as W

    class State(ctypes.Structure):
        _fields_ = [("version", W.ULONG), ("control", W.ULONG), ("state", W.ULONG)]
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.OpenProcess.restype = W.HANDLE
    k.OpenProcess.argtypes = [W.DWORD, W.BOOL, W.DWORD]
    k.CloseHandle.argtypes = [W.HANDLE]
    k.SetProcessInformation.argtypes = [W.HANDLE, ctypes.c_int, ctypes.c_void_p, W.DWORD]
    h = k.OpenProcess(0x1200, False, pid)      # SET_INFORMATION + QUERY_LIMITED_INFORMATION
    if not h:
        return False
    try:
        return bool(k.SetProcessInformation(h, 4, ctypes.byref(State(1, 5, 0)), ctypes.sizeof(State)))      # 4 = ProcessPowerThrottling
    finally:
        k.CloseHandle(h)


class Sensors:
    def __init__(self, fake=None):
        self.fake, self.own, self._t, self._o, self._slow = fake, set(), (None, 0.0), None, None
        self.full_speed = True      # rq.py `unthrottle`
        self._off, self._ths, self._job = threading.Event(), [], None

    # ---- readings
    def start(self):
        if self.fake:
            return
        self._read_temp()
        self._o = gpu_others(self.own)
        self._slow = slowdown_c()
        for fn, every in ((self._read_temp, TEMP_EVERY), (self._read_others, OTHERS_EVERY)):
            th = threading.Thread(target=self._loop, args=(fn, every), daemon=True)
            th.start()
            self._ths.append(th)

    def _loop(self, fn, every):
        while not self._off.wait(every):
            with contextlib.suppress(Exception):      # a reading that fails ages out; it never ends the thread
                fn()

    def _read_temp(self):
        s = out_of(["nvidia-smi", "--query-gpu=temperature.gpu", "--format=csv,noheader,nounits"]).strip().splitlines()
        if s and s[0].strip().isdigit():
            self._t = (int(s[0]), time.time())

    def _read_others(self):
        self._o = gpu_others(self.own)

    def _file(self):
        for _ in range(10):
            try:
                return json.loads(Path(self.fake).read_text(encoding="utf-8"))
            except (OSError, ValueError):
                time.sleep(0.02)
        return {}

    def temp(self):
        """GPU temperature in °C, or None when there is no fresh reading."""
        if self.fake:
            return self._file().get("temp")
        return self._t[0] if time.time() - self._t[1] < OLD else None

    def others(self):
        """{program: GPU %} without our own Blender, or None when Windows does not say."""
        return self._file().get("others", {}) if self.fake else self._o

    def slowdown(self):
        return self._file().get("slowdown") if self.fake else self._slow

    # ---- the renderer process
    def child(self, cmd):
        env = dict(os.environ, PYTHONUTF8="1", PYTHONUNBUFFERED="1")
        kw = dict(QUIET) if WIN else {"preexec_fn": _die_with_parent}
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace", env=env, **kw)
        self.own.add(p.pid)
        if WIN and self.full_speed and not unthrottle(p.pid):
            print("WARN Windows may slow this Blender down in the background (EcoQoS could not be switched off)", flush=True)
        if WIN:
            self._job = self._job or _job_object()
            if not self._job or not self._job[0].AssignProcessToJobObject(self._job[1], int(p._handle)):
                print("WARN Blender could not be tied to the runner: after a crash of the runner, close Blender by hand", flush=True)
        return p

    def kill(self, p):
        with contextlib.suppress(OSError):
            p.kill()
        with contextlib.suppress(subprocess.TimeoutExpired):
            p.wait(20)

    def close(self):
        self._off.set()


def slowdown_c():
    """The temperature where the GPU slows itself down. Newer drivers give only a margin: limit = temperature now + margin now."""
    q = out_of(["nvidia-smi", "-q", "-d", "TEMPERATURE"])
    num = lambda name: (lambda m: int(m[1]) if m else None)(re.search(re.escape(name) + r"\s*:\s*(-?\d+) C", q))  # noqa: E731
    if num("GPU Slowdown Temp") is not None:
        return num("GPU Slowdown Temp")
    cur, margin, slow = num("GPU Current Temp"), num("GPU Current T.Limit Temp"), num("GPU Slowdown T.Limit Temp Specification")
    return None if None in (cur, margin, slow) else cur + margin - slow


def nvidia_luids():
    """Windows' ids of the NVIDIA adapter (a laptop's built-in Intel/AMD graphics must not count). Empty = unknown."""
    import winreg
    found = []
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\DirectX") as k:
            for i in range(winreg.QueryInfoKey(k)[0]):
                with contextlib.suppress(OSError), winreg.OpenKey(k, winreg.EnumKey(k, i)) as s:
                    if "nvidia" in str(winreg.QueryValueEx(s, "Description")[0]).lower():
                        found.append((winreg.QueryValueEx(s, "LastSeen")[0], int(winreg.QueryValueEx(s, "AdapterLuid")[0])))
    except OSError:
        return set()
    return {max(found)[1]} if found else set()


def gpu_others(own=()):
    """{program: GPU %} from Windows' own counters, our processes left out; None when they can't be read."""
    if not WIN or not shutil.which("typeperf"):
        return None
    rows = [r for r in csv.reader(io.StringIO(out_of(["typeperf", r"\GPU Engine(*)\Utilization Percentage", "-sc", "1"], 30))) if len(r) > 1]
    if len(rows) < 2 or len(rows[0]) != len(rows[1]):
        return None
    luids, use = nvidia_luids(), {}
    for name, v in zip(rows[0][1:], rows[1][1:]):
        m = re.search(r"pid_(\d+)_luid_0x([0-9A-Fa-f]+)_0x([0-9A-Fa-f]+)_.*engtype_([^)]*)\)", name)
        try:
            v = float(v)
        except ValueError:
            continue
        if not m or v <= 0 or int(m[1]) in own or (luids and (int(m[2], 16) << 32 | int(m[3], 16)) not in luids):
            continue
        use[int(m[1]), m[4]] = use.get((int(m[1]), m[4]), 0) + v
    names = {}
    for r in csv.reader(io.StringIO(out_of(["tasklist", "/fo", "csv", "/nh"]))):
        if len(r) > 1 and r[1].isdigit():
            names[int(r[1])] = r[0]
    out = {}
    for (pid, _), v in use.items():
        n = names.get(pid, f"program {pid}")
        out[n] = max(out.get(n, 0), round(min(v, 100), 1))
    return out


if __name__ == "__main__":
    s = Sensors()
    s.start()
    print(f"GPU {s.temp()} °C · slows down at about {s.slowdown()} °C · others: {s.others()}" + (f" · NVIDIA id {nvidia_luids()}" if WIN else ""))
    s.close()
    sys.exit(0 if s.temp() is not None else 1)
