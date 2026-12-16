# uses only the standard library (ctypes).
"""Tyre wear of the player's car, read from the running game's own memory (read only), because the installed shared-memory plugin
leaves its wear field at 1.0.

Found 2026-12-13 with `scripts/gtr2-wear-hunt.py --scan --dtype f8` over a 10-lap session (MC12, Imola, Soft, plan H's B_ff19):
four doubles in GTR2.exe's `.data` section, 0x500 bytes apart (one per wheel object, FL FR RL RR), starting at GTR2.exe + 0x546C70.
The exe is loaded at a different address after a restart of Windows (0x6D0000 on 2026-12-13, 0x710000 on 2026-12-15), so the module's base is
looked up each time; the fixed address used until 2026-12-15 read zeros from 2026-12-14 on. Each started near 1.0 and fell on every lap, rears about 2.5 times faster than
fronts (lap 2 to 11: FL 0.99914 to 0.99137, FR 0.99885 to 0.98837, RL 0.99648 to 0.97479, RR 0.99628 to 0.97251).
Value 1.0 is a new tyre; Crew Chief and CCGEPMonitor treat 0.6875 as worn out, life = (w - 0.6875) / 0.3125 (confirmed in the exe, docs/reverse-engineering.md).
Fuel (litres, double) sits in the same block at GTR2.exe + 0x546768, found the same way (--lo 1 --hi 101): 3.04 to
3.06 L a lap at B_ff19's pace; a float copy is at grid slot + 17196 (the CurrentFuelLevel offset in the user's memory-tool repo).
Valid for the Steam GTR2.exe with SHA256 0d355d96...550f (the one in the game folder on 2026-12-13); another exe needs a new scan.
"""
import ctypes
import ctypes.wintypes as wt
import struct

BASE, STRIDE, FUEL = 0x546C70, 0x500, 0x546768      # from the module base
EXE_SHA256 = "0d355d96975d1748bdab216c340a7277d69f8faa92f677fbafea0a832f26550f"
WORN = 0.6875

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.OpenProcess.restype = wt.HANDLE
k32.CreateToolhelp32Snapshot.restype = wt.HANDLE
k32.ReadProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]

psapi = ctypes.WinDLL("psapi")
psapi.EnumProcessModulesEx.argtypes = [wt.HANDLE, ctypes.c_void_p, wt.DWORD, ctypes.c_void_p, wt.DWORD]


class _PE(ctypes.Structure):
    _fields_ = [("dwSize", wt.DWORD), ("cntUsage", wt.DWORD), ("th32ProcessID", wt.DWORD), ("th32DefaultHeapID", ctypes.c_void_p),
                ("th32ModuleID", wt.DWORD), ("cntThreads", wt.DWORD), ("th32ParentProcessID", wt.DWORD), ("pcPriClassBase", ctypes.c_long),
                ("dwFlags", wt.DWORD), ("szExeFile", ctypes.c_char * 260)]


def _pid():
    snap = k32.CreateToolhelp32Snapshot(2, 0)
    pe = _PE()
    pe.dwSize = ctypes.sizeof(_PE)
    ok, found = k32.Process32First(snap, ctypes.byref(pe)), None
    while ok:
        if pe.szExeFile.lower() == b"gtr2.exe":
            found = pe.th32ProcessID
        ok = k32.Process32Next(snap, ctypes.byref(pe))
    k32.CloseHandle(snap)
    return found


class Wear:
    def __init__(self):
        self.h = self.base = None

    def open(self):
        pid = _pid()
        if pid:
            self.h = k32.OpenProcess(0x0410, False, pid)
            self.base = self._base() if self.h else None
            if self.base is None:      # still starting: try again at the next read
                self.h = None
        return bool(self.h)

    def _base(self):
        """Where Windows loaded GTR2.exe (its first module), or None."""
        m, n = (ctypes.c_void_p * 1)(), wt.DWORD()
        return m[0] if psapi.EnumProcessModulesEx(self.h, m, ctypes.sizeof(m), ctypes.byref(n), 3) and m[0] else None

    def read(self):
        """[FL, FR, RL, RR] raw wear (1.0 new), or None when the game is not running or the read fails."""
        if not self.h and not self.open():
            return None
        buf = ctypes.create_string_buffer(STRIDE * 3 + 8)
        got = ctypes.c_size_t()
        if not k32.ReadProcessMemory(self.h, ctypes.c_void_p(self.base + BASE), buf, len(buf), ctypes.byref(got)) or got.value < len(buf):
            self.h = None
            return None
        v = [struct.unpack_from("<d", buf.raw, w * STRIDE)[0] for w in range(4)]
        return v if all(0.3 < x <= 1.0 for x in v) else None      # anything else is not a reading

    def fuel(self):
        """Fuel in the tank, litres, or None."""
        if not self.h and not self.open():
            return None
        buf = ctypes.create_string_buffer(8)
        got = ctypes.c_size_t()
        if not k32.ReadProcessMemory(self.h, ctypes.c_void_p(self.base + FUEL), buf, 8, ctypes.byref(got)) or got.value < 8:
            self.h = None
            return None
        v = struct.unpack("<d", buf.raw)[0]
        return v if 0.0 < v <= 101.0 else None      # as above: an empty field is unknown, not an empty tank


def life(w):
    """Fraction of tread life left by Crew Chief's convention (1.0 new, 0.0 at w = 0.6875)."""
    return (w - WORN) / (1 - WORN)


if __name__ == "__main__":
    w_ = Wear()
    v = w_.read()
    print("no game, or no valid reading" if v is None else "wear FL FR RL RR: " + " ".join("%.5f" % x for x in v) + "  fuel %s L" % w_.fuel())
