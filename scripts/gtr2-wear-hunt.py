r"""Find tyre wear in the running game's memory (read only), since the installed shared-memory plugin leaves its wear field at 1.0.

Method: the plugin copies each wheel's three tyre temperatures (K) from the game's own wheel object, so those three floats appear
side by side in GTR2.exe's private memory. The tool reads them from "$rFactorShared$", finds every place in the game's committed
read-write memory (not the shared map itself) where the three values sit next to each other, and then samples a window around each
hit while the car drives. Tyre wear should be a float that starts near 1.0 and only falls, the same field at the same offset in the
four wheel objects. Candidates are ranked by that test and written to a JSON report; a live line is printed every sample.

Only reads (PROCESS_VM_READ). Run while a driving session is on track (start it with gtr2-lap-check.py); stop with Ctrl+C or --duration.
Needs numpy (vector search over hundreds of MB of memory).

    scripts\.venv\Scripts\python.exe -I scripts\gtr2-wear-hunt.py --duration 600 --out scripts\gtr2_ui\runs\wear_hunt.json
    scripts\.venv\Scripts\python.exe -I scripts\gtr2-wear-hunt.py --read 0x1234abcd --stride 0x2c8     # read a found address (and 3 more wheels)
    scripts\.venv\Scripts\python.exe -I scripts\gtr2-wear-hunt.py --slot --duration 300                 # grid-slot lead (below)
    scripts\.venv\Scripts\python.exe -I scripts\gtr2-wear-hunt.py --scan --duration 1200                # unknown-value scan (below)

Scan mode (no units assumed): snapshot every aligned float in 0.3..1.05 in the game's writable memory, then at each new lap keep only
those that went down since the last lap and never went up; what survives several laps is listed with its four-wheel neighbours.

Slot lead (the user's gtr2-memory-operations-tool-wpf, Models/Gtr2GridVehicleSlot.cs and Gtr2ProgMemOps.cs, unverified there): each car
has a 22624-byte slot; the driver name is at slot + 21576; a wheel block at slot + 16164 to 17172 with commented-out fields TyreWear_FL
just before tyr_FL_AIWear (16344), so the player wear floats would be at 16340, 16592, 16844, 17096. `--slot` finds the slot whose
name field holds the profile's driver name and samples those floats and the whole wheel block.
"""
import argparse
import ctypes
import ctypes.wintypes as wt
import json
import struct
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent / "gtr2_driving"))
from telemetry import Telemetry  # noqa: E402

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
PROCESS_QUERY_INFORMATION, PROCESS_VM_READ = 0x0400, 0x0010
MEM_COMMIT, MEM_PRIVATE, MEM_IMAGE = 0x1000, 0x20000, 0x1000000
RW = {0x04, 0x40}          # PAGE_READWRITE, PAGE_EXECUTE_READWRITE


class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p), ("AllocationProtect", wt.DWORD),
                ("PartitionId", wt.WORD), ("RegionSize", ctypes.c_size_t), ("State", wt.DWORD), ("Protect", wt.DWORD), ("Type", wt.DWORD)]


class PE(ctypes.Structure):
    _fields_ = [("dwSize", wt.DWORD), ("cntUsage", wt.DWORD), ("th32ProcessID", wt.DWORD), ("th32DefaultHeapID", ctypes.c_void_p),
                ("th32ModuleID", wt.DWORD), ("cntThreads", wt.DWORD), ("th32ParentProcessID", wt.DWORD), ("pcPriClassBase", ctypes.c_long),
                ("dwFlags", wt.DWORD), ("szExeFile", ctypes.c_char * 260)]


k32.OpenProcess.restype = wt.HANDLE
k32.CreateToolhelp32Snapshot.restype = wt.HANDLE
k32.VirtualQueryEx.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]
k32.ReadProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]


def find_pid(name=b"gtr2.exe"):
    snap = k32.CreateToolhelp32Snapshot(2, 0)
    pe = PE()
    pe.dwSize = ctypes.sizeof(PE)
    ok = k32.Process32First(snap, ctypes.byref(pe))
    pids = []
    while ok:
        if pe.szExeFile.lower() == name:
            pids.append(pe.th32ProcessID)
        ok = k32.Process32Next(snap, ctypes.byref(pe))
    k32.CloseHandle(snap)
    return pids


def read(h, addr, n):
    buf = ctypes.create_string_buffer(n)
    got = ctypes.c_size_t()
    if not k32.ReadProcessMemory(h, ctypes.c_void_p(addr), buf, n, ctypes.byref(got)):
        return None
    return buf.raw[:got.value]


def regions(h):
    addr, mbi = 0, MBI()
    while addr < 0x100000000 and k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
        size = mbi.RegionSize
        if mbi.State == MEM_COMMIT and mbi.Type in (MEM_PRIVATE, MEM_IMAGE) and (mbi.Protect & 0xff) in RW:
            yield addr, size
        addr += size


def anchors(h, temps, tol):
    """Addresses of the first of three consecutive floats equal to one wheel's three temperatures (either order)."""
    hits = []
    for base, size in regions(h):
        raw = read(h, base, size)
        if not raw or len(raw) < 12:
            continue
        f = np.frombuffer(raw[: len(raw) // 4 * 4], dtype="<f4")
        for w, t in enumerate(temps):
            for order in (t, t[::-1]):
                m = (np.abs(f[:-2] - order[0]) < tol) & (np.abs(f[1:-1] - order[1]) < tol) & (np.abs(f[2:] - order[2]) < tol)
                for i in np.nonzero(m)[0]:
                    hits.append((base + 4 * int(i), w))
    return sorted(set(hits))


SLOT_NAME, WHEEL_LO, WHEEL_HI, WEAR_OFFS = 21576, 16164, 17172, (16340, 16592, 16844, 17096)


def slot_mode(h, tel, a):
    name = a.name
    if not name:
        sys.path.insert(0, str(Path(__file__).resolve().parent / "gtr2_ui"))
        import diag
        name = diag.profile_name()
    if not name:
        sys.exit("give --name (the driver name in the game)")
    pat = name.encode("cp1252") + b"\0"
    slots = []
    for base, size in regions(h):
        raw = read(h, base, size)
        if not raw:
            continue
        i = raw.find(pat)
        while i >= 0:
            if i == 0 or raw[i - 1] == 0:
                slots.append(base + i - SLOT_NAME)
            i = raw.find(pat, i + 1)
    print("slot candidates: %d %s" % (len(slots), ["0x%08x" % x for x in slots[:10]]), flush=True)
    if not slots:
        sys.exit("driver name not found in memory")
    t0, rows = time.time(), []
    end = t0 + a.duration
    try:
        while time.time() < end:
            st = tel.read() or {}
            line = []
            for sl in slots:
                blk = read(h, sl + WHEEL_LO, WHEEL_HI - WHEEL_LO)
                if blk is None:
                    line.append(None)
                    continue
                line.append(np.frombuffer(blk, dtype="<f4").copy())
            rows.append((time.time() - t0, st.get("lap"), line))
            show = []
            for sl, blk in zip(slots, line):
                if blk is not None:
                    show.append("0x%08x %s" % (sl, " ".join("%.5f" % blk[(o - WHEEL_LO) // 4] for o in WEAR_OFFS)))
            print("t %5.0f s lap %s | %s" % (rows[-1][0], st.get("lap"), " | ".join(show)), flush=True)
            time.sleep(a.every)
    except KeyboardInterrupt:
        pass
    out = []
    for k, sl in enumerate(slots):
        ser = [r[2][k] for r in rows if r[2][k] is not None]
        if len(ser) < 3:
            continue
        m = np.vstack(ser)
        d = np.diff(m, axis=0)
        falling = [int(WHEEL_LO + 4 * i) for i in np.nonzero((m[0] > 0.5) & (m[0] <= 1.05) & (m[-1] < m[0] - 1e-5) & np.all(d <= 1e-6, axis=0))[0]]
        out.append({"slot": "0x%08x" % sl, "lead_offsets": {str(o): [float(m[0][(o - WHEEL_LO) // 4]), float(m[-1][(o - WHEEL_LO) // 4])] for o in WEAR_OFFS},
                    "falling_offsets": falling})
    Path(a.out).write_text(json.dumps({"mode": "slot", "samples": len(rows), "slots": out}, indent=1))
    for o in out:
        print(o["slot"], "lead first/last", o["lead_offsets"], "falling offsets", o["falling_offsets"][:20])
    print("report:", a.out)


DT = {"f4": ("<f4", 4), "f8": ("<f8", 8)}


def snapshot(h, dtype="f4", lo=0.3, hi=1.05):
    code, size_ = DT[dtype]
    addrs, vals = [], []
    for base, size in regions(h):
        raw = read(h, base, size)
        if not raw:
            continue
        for shift in ((0,) if size_ == 4 else (0, 4)):
            body = raw[shift:]
            f = np.frombuffer(body[: len(body) // size_ * size_], dtype=code)
            with np.errstate(invalid="ignore"):
                i = np.nonzero((f >= lo) & (f <= hi))[0]
            addrs.append(base + shift + size_ * i.astype(np.int64))
            vals.append(f[i].astype(np.float64))
    return np.concatenate(addrs), np.concatenate(vals)


def reread(h, addrs, dtype="f4"):
    code, size_ = DT[dtype]
    out = np.full(len(addrs), np.nan, dtype=np.float64)
    if not len(addrs):
        return out
    order = np.argsort(addrs)
    a = addrs[order]
    start = 0
    while start < len(a):
        lo = a[start]
        end = np.searchsorted(a, lo + (1 << 20), side="left")
        raw = read(h, int(lo), int(a[end - 1] - lo + size_))
        if raw:
            buf = np.frombuffer(raw, dtype=np.uint8)
            offs = (a[start:end] - lo).astype(np.int64)
            ok = offs + size_ <= len(buf)
            idx = offs[ok][:, None] + np.arange(size_)
            out[order[start:end][ok]] = buf[idx].copy().view(code).ravel()
        start = end
    return out


def scan_mode(h, tel, a):
    t0 = time.time()
    addrs, vals = snapshot(h, a.dtype, a.lo, a.hi)
    first = vals.copy()
    st = tel.read() or {}
    lap = st.get("lap")
    print("scan (%s): %d values in %g..%g at lap %s (%.1f s)" % (a.dtype, len(addrs), a.lo, a.hi, lap, time.time() - t0), flush=True)
    end, falls = time.time() + a.duration, 0
    try:
        while time.time() < end and len(addrs):
            time.sleep(a.every)
            new = reread(h, addrs, a.dtype)
            keep = np.isfinite(new) & (new <= vals + 1e-7) & (new >= a.lo)         # never up, still in range
            addrs, vals, first, new = addrs[keep], vals[keep], first[keep], new[keep]
            vals = new
            st = tel.read() or {}
            if st.get("lap") != lap:
                if st.get("lap") is None or lap is None or st.get("lap") < lap:
                    print("lap counter went from %s to %s: session over, stopping" % (lap, st.get("lap")), flush=True)
                    break
                lap = st.get("lap")
                down = vals < first - 1e-6
                falls += 1
                if falls >= 2:
                    addrs, vals, first = addrs[down], vals[down], first[down]
                first = vals.copy() if falls >= 2 else first
                print("lap %s: %d left" % (lap, len(addrs)), flush=True)
                if len(addrs) < 5000:
                    Path(a.out).with_suffix(".lap%02d.json" % lap).write_text(json.dumps({"mode": "scan", "lap": lap, "left": int(len(addrs)), "candidates":
                        [{"addr": "0x%08x" % int(x), "value": float(v), "start": float(f0)} for x, v, f0 in zip(addrs, vals, first)]}, indent=1))
    except KeyboardInterrupt:
        pass
    res = [{"addr": "0x%08x" % int(x), "value": float(v)} for x, v in zip(addrs[:500], vals[:500])]
    if not res:
        print("nothing left at the end; the per-lap files (%s) hold the last candidates" % Path(a.out).with_suffix(".lapNN.json").name)
        return
    Path(a.out).write_text(json.dumps({"mode": "scan", "left": int(len(addrs)), "candidates": res}, indent=1))
    for r in res[:40]:
        print(r["addr"], "%.6f" % r["value"])
    print("left %d; report: %s" % (len(addrs), a.out))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--duration", type=float, default=600, help="seconds to sample (default 600)")
    ap.add_argument("--every", type=float, default=2.0, help="seconds between samples")
    ap.add_argument("--window", type=int, default=2048, help="bytes either side of each anchor to watch")
    ap.add_argument("--tol", type=float, default=0.05, help="temperature match tolerance, K")
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent / "gtr2_ui" / "runs" / "wear_hunt.json"))
    ap.add_argument("--read", help="read a float at this address (hex) instead of hunting; with --stride, also the next 3 wheels")
    ap.add_argument("--stride", default="0", help="bytes between wheel objects (hex) for --read")
    ap.add_argument("--lo", type=float, default=0.3, help="--scan lowest value kept (default 0.3; fuel: 1)")
    ap.add_argument("--hi", type=float, default=1.05, help="--scan highest value kept (default 1.05; fuel: 101)")
    ap.add_argument("--dtype", choices=("f4", "f8"), default="f4", help="--scan value type: float (f4) or double (f8)")
    ap.add_argument("--scan", action="store_true", help="unknown-value scan: keep floats in 0.3..1.05 that fall every lap")
    ap.add_argument("--slot", action="store_true", help="follow the grid-slot lead instead of the temperature anchors")
    ap.add_argument("--name", help="driver name in the slot (default: the profile folder name from the game's settings)")
    a = ap.parse_args()

    pids = find_pid()
    if len(pids) != 1:
        sys.exit("need exactly one GTR2.exe running, found %d" % len(pids))
    h = k32.OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, False, pids[0])
    if not h:
        sys.exit("cannot open GTR2.exe for reading (error %d)" % ctypes.get_last_error())

    if a.read:
        addr, stride = int(a.read, 16), int(a.stride, 16)
        vals = [struct.unpack("<f", read(h, addr + w * stride, 4) or b"\0\0\0\0")[0] for w in range(4 if stride else 1)]
        print(" ".join("%.6f" % v for v in vals))
        return

    tel = Telemetry()
    if a.slot:
        return slot_mode(h, tel, a)
    if a.scan:
        return scan_mode(h, tel, a)
    s = tel.read()
    if s is None:
        sys.exit("no telemetry: is the game on track with the shared-memory plugin?")
    temps = [tuple(w["temps"]) for w in s["wheels"]]
    t0 = time.time()
    hits = anchors(h, temps, a.tol)
    print("anchors: %d (temperatures %s) in %.1f s" % (len(hits), [tuple(round(x, 2) for x in t) for t in temps], time.time() - t0), flush=True)
    if not hits:
        sys.exit("no anchor found: the game may store temperatures differently (try a larger --tol)")
    wins = sorted({(addr - a.window) & ~3 for addr, _ in hits})
    # merge overlapping windows
    merged = []
    for lo in wins:
        hi = lo + 2 * a.window
        if merged and lo <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], hi)
        else:
            merged.append([lo, hi])
    samples, laps = [], []
    end = time.time() + a.duration
    try:
        while time.time() < end:
            snap = []
            for lo, hi in merged:
                raw = read(h, lo, hi - lo)
                snap.append(np.frombuffer(raw, dtype="<f4").copy() if raw and len(raw) == hi - lo else None)
            samples.append(snap)
            st = tel.read() or {}
            laps.append(st.get("lap"))
            print("t %5.0f s  lap %s  windows %d  shared wear %s" % (time.time() - t0, st.get("lap"), len(merged),
                  [round(w["wear"], 4) for w in st.get("wheels", [])]), flush=True)
            time.sleep(a.every)
    except KeyboardInterrupt:
        pass

    np.savez_compressed(str(Path(a.out).with_suffix(".npz")), lo=np.array([m_[0] for m_ in merged]),
                        **{"w%d" % k: np.vstack([s_[k] for s_ in samples if s_[k] is not None]) for k in range(len(merged))
                           if sum(s_[k] is not None for s_ in samples) > 1})
    cands = []
    for k, (lo, hi) in enumerate(merged):
        series = [s_[k] for s_ in samples if s_[k] is not None]
        if len(series) < 5:
            continue
        m = np.vstack(series)
        first, last = m[0], m[-1]
        d = np.diff(m, axis=0)
        ok = (first > 0.5) & (first <= 1.05) & (last < first - 1e-5) & (np.all(d <= 1e-6, axis=0)) & np.all(np.isfinite(m), axis=0)
        for i in np.nonzero(ok)[0]:
            cands.append({"addr": "0x%08x" % (lo + 4 * int(i)), "first": float(first[i]), "last": float(last[i]), "drop": float(first[i] - last[i]),
                          "steps": int(np.sum(d[:, i] < -1e-7))})
    cands.sort(key=lambda c: -c["steps"])
    anchors_out = [{"addr": "0x%08x" % ad, "wheel": w} for ad, w in hits]
    Path(a.out).write_text(json.dumps({"pid": pids[0], "samples": len(samples), "laps": [laps[0], laps[-1]] if laps else None,
                                       "anchors": anchors_out, "candidates": cands[:200]}, indent=1))
    print("candidates (monotonic falling from 0.5..1.05): %d; top:" % len(cands))
    for c in cands[:20]:
        print("  %s  %.5f -> %.5f  (%d falling steps)" % (c["addr"], c["first"], c["last"], c["steps"]))
    print("report:", a.out)


if __name__ == "__main__":
    main()
