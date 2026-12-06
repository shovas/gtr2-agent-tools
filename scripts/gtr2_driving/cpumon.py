r"""CPU usage of a driving run, once a second, with the standard library only (ctypes, Windows). The 100 Hz `horizon` loop, its solver processes, the
game and everything else compete for the same cores: a loop that is starved shows up as a longer loop period before it shows up in the lap times, so the
driver writes this beside its other live logs (`runs/cpu_<time>.csv`, one flushed row per second) and puts the totals in `live_status.json`.

Columns: seconds into the run, whole machine busy percent (all cores, 100 = every core), the driver process, the solver processes together and the game,
each in percent of ONE core (so 100 = one core fully busy, and a number can exceed 100), and the driver's loop period over the second (median, 99th
percentile, longest, in ms). See docs/horizon-human-model-program.md, section 12.
"""
import ctypes
import os
import subprocess
import time
from ctypes import wintypes as wt

HEAD = "t,total_pct,driver_core_pct,solvers_core_pct,game_core_pct,loop_ms_median,loop_ms_p99,loop_ms_max,loops"


class _FT(ctypes.Structure):
    _fields_ = [("lo", wt.DWORD), ("hi", wt.DWORD)]


def _sec(ft):
    return ((ft.hi << 32) | ft.lo) * 1e-7


def _system():
    """(busy seconds, total seconds) summed over all cores since boot."""
    idle, kern, user = _FT(), _FT(), _FT()
    if not ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kern), ctypes.byref(user)):
        return None
    total = _sec(kern) + _sec(user)                 # the kernel time includes the idle time
    return total - _sec(idle), total


def _process(pid):
    """cpu seconds (kernel + user) of a process, or None when it cannot be opened."""
    k32 = ctypes.windll.kernel32
    k32.OpenProcess.restype = wt.HANDLE
    h = k32.OpenProcess(0x1000, False, pid)         # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return None
    try:
        c, e, k, u = _FT(), _FT(), _FT(), _FT()
        if not k32.GetProcessTimes(h, ctypes.byref(c), ctypes.byref(e), ctypes.byref(k), ctypes.byref(u)):
            return None
        return _sec(k) + _sec(u)
    finally:
        k32.CloseHandle(h)


class _PE(ctypes.Structure):
    _fields_ = [("size", wt.DWORD), ("usage", wt.DWORD), ("pid", wt.DWORD), ("heap", ctypes.c_size_t), ("module", wt.DWORD), ("threads", wt.DWORD),
                ("parent", wt.DWORD), ("pri", ctypes.c_long), ("flags", wt.DWORD), ("exe", ctypes.c_wchar * 260)]


def with_children(pids):
    """the pids and all their descendants. A venv's python.exe is a launcher that starts the real interpreter as a child and sits idle itself, so the
    cpu of a worker started through it is the child's."""
    k32 = ctypes.windll.kernel32
    k32.CreateToolhelp32Snapshot.restype = wt.HANDLE
    snap = k32.CreateToolhelp32Snapshot(0x2, 0)               # TH32CS_SNAPPROCESS
    if not snap or snap == wt.HANDLE(-1).value:
        return list(pids)
    parent = {}
    try:
        pe = _PE()
        pe.size = ctypes.sizeof(_PE)
        ok = k32.Process32FirstW(snap, ctypes.byref(pe))
        while ok:
            parent[pe.pid] = pe.parent
            ok = k32.Process32NextW(snap, ctypes.byref(pe))
    finally:
        k32.CloseHandle(snap)
    out, todo = [], list(pids)
    while todo:
        p = todo.pop()
        if p in out:
            continue
        out.append(p)
        todo += [c for c, pp in parent.items() if pp == p and c not in out and c != pp]
    return out


def find_pid(image):
    """the pid of the first process with this image name (tasklist), or 0."""
    try:
        out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq %s" % image, "/FO", "CSV", "/NH"], capture_output=True, text=True, timeout=10).stdout
        for line in out.splitlines():
            parts = [p.strip('"') for p in line.split('","')]
            if len(parts) > 1 and parts[0].strip('"').lower() == image.lower():
                return int(parts[1].strip('"'))
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return 0


class SectionTimer:
    """where the driver's loop spends its time: `mark(name)` ends a section that began at the previous mark (perf_counter, a read costs about 0.1 us);
    `summary()` is a table of ms per loop, the sections in the order first seen. The mark named `sleep` is the pacing sleep, the idle part."""

    def __init__(self):
        self.t = time.perf_counter()
        self.acc = {}

    def mark(self, name):
        t = time.perf_counter()
        self.acc.setdefault(name, []).append(t - self.t)
        self.t = time.perf_counter()

    def summary(self):
        rows = []
        for name, v in self.acc.items():
            v = sorted(v)
            rows.append((name, sum(v) / len(v) * 1e3, v[min(len(v) - 1, int(0.99 * len(v)))] * 1e3, v[-1] * 1e3, sum(v)))
        work = sum(r[4] for r in rows if r[0] != "sleep")
        n = max((len(v) for v in self.acc.values()), default=1)
        out = ["loop sections over %d loops (ms per loop: mean / 99th percentile / worst; share of the work excluding the sleep)" % n]
        for name, mean, p99, worst, tot in rows:
            out.append("  %-15s %7.3f %7.3f %8.2f %5.1f%%" % (name, mean, p99, worst, 100.0 * tot / work if name != "sleep" and work > 0 else 0.0))
        out.append("  work per loop (without the sleep): %.3f ms" % (1e3 * work / n))
        return "\n".join(out)


class CpuMonitor:
    def __init__(self, out_path=None, solver_pids=lambda: [], game_image="GTR2.exe"):
        self.solver_pids, self.game_image = solver_pids, game_image
        self.game_pid = find_pid(game_image)
        self.last = None
        self.t0 = time.time()
        self.cores = os.cpu_count() or 1
        self.rows = []
        self.f = open(out_path, "w", encoding="utf-8", newline="\n") if out_path else None
        if self.f:
            self.f.write(HEAD + "\n")
            self.f.flush()

    def _snap(self):
        sysb = _system()
        drv = _process(os.getpid())
        sol = [_process(p) for p in with_children(self.solver_pids())]
        if not self.game_pid:
            self.game_pid = find_pid(self.game_image)
        game = _process(self.game_pid) if self.game_pid else None
        return time.perf_counter(), sysb, drv, sum(s for s in sol if s is not None), game

    def sample(self, loop_ms):
        """one row from the counters since the last call and the loop periods (ms) seen since then; None the first time."""
        now = self._snap()
        last, self.last = self.last, now
        if last is None or now[1] is None or last[1] is None:
            return None
        dt = max(now[0] - last[0], 1e-3)
        busy = 100.0 * (now[1][0] - last[1][0]) / max(now[1][1] - last[1][1], 1e-6)
        core = lambda a, b: 100.0 * (a - b) / dt if a is not None and b is not None else float("nan")
        ms = sorted(loop_ms) or [0.0]
        row = (time.time() - self.t0, busy, core(now[2], last[2]), core(now[3], last[3]), core(now[4], last[4]),
               ms[len(ms) // 2], ms[min(len(ms) - 1, int(0.99 * len(ms)))], ms[-1], len(ms))
        self.rows.append(row)
        if self.f:
            self.f.write("%.1f,%.1f,%.1f,%.1f,%.1f,%.2f,%.2f,%.2f,%d\n" % row)
            self.f.flush()
        return row

    def summary(self):
        """means and maxima over the run, for the end-of-run line."""
        if not self.rows:
            return "cpu: no samples"
        cols = list(zip(*self.rows))
        mean = lambda c: sum(x for x in c if x == x) / max(1, sum(1 for x in c if x == x))
        return ("cpu over %d s on %d cores: machine busy mean %.0f%% max %.0f%%; driver %.0f%% of a core (max %.0f); solvers %.0f%% (max %.0f); game %.0f%% (max %.0f); "
                "loop period median %.1f ms, worst second's 99th percentile %.1f ms, longest %.1f ms"
                % (len(self.rows), self.cores, mean(cols[1]), max(cols[1]), mean(cols[2]), max(cols[2]), mean(cols[3]), max(cols[3]), mean(cols[4]), max(c for c in cols[4] if c == c) if any(c == c for c in cols[4]) else 0.0,
                   mean(cols[5]), max(cols[6]), max(cols[7])))

    def close(self):
        if self.f:
            self.f.close()
