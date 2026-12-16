r"""Look into GTR2.exe without running it (read only): layout, code at an offset, and every place that refers to an address.

For the notes in docs/reverse-engineering.md; all addresses are offsets from the module base (RVA), which stay valid when Windows loads the exe
elsewhere. Adds to the standard library: pefile and capstone (pinned in requirements.txt).

Usage:   scripts\.venv\Scripts\python.exe -I scripts\gtr2-exe-look.py info
         ... gtr2-exe-look.py code 0x19D450 [--bytes 0x60]       disassemble from an offset
         ... gtr2-exe-look.py refs 0x546768 [--context 2]        code holding this address (by relocation), or calling it, with the function's start
Game folder: GTR2_ROOT, else gtr2-tools.json, as in the other tools. The function start is a guess: the byte after the last int3 padding.
"""
import argparse
import hashlib
import re
import struct
import sys
import time
from pathlib import Path

import capstone
import pefile

sys.path.insert(0, str(Path(__file__).resolve().parent / "gtr2_ui"))
import diag  # noqa: E402


class Exe:
    def __init__(self, path):
        self.raw = Path(path).read_bytes()
        self.pe = pefile.PE(data=self.raw)
        self.base = self.pe.OPTIONAL_HEADER.ImageBase
        self.text = self.pe.sections[0]
        self.t0 = self.text.VirtualAddress
        self.code = self.text.get_data()[:self.text.Misc_VirtualSize]
        self.cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

    def lines(self, rva, size):
        return ["%06X  %-20s %s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str) for i in self.cs.disasm(self.pe.get_data(rva, size), rva)]

    def start(self, rva):
        k = self.code.rfind(b"\xcc\xcc", 0, rva - self.t0)
        return self.t0 + k + 2 if k >= 0 else self.t0

    def refs(self, rva):
        """(kind, offset of the 4-byte field or of the call) for every reference from the code section."""
        out, want = [], struct.pack("<I", self.base + rva)
        for m in re.finditer(re.escape(want), self.code):
            out.append(("address", self.t0 + m.start()))
        for op, kind in ((0xE8, "call"), (0xE9, "jump")):
            for m in re.finditer(bytes([op]), self.code):
                k = m.start()
                if k + 5 <= len(self.code) and self.t0 + k + 5 + struct.unpack_from("<i", self.code, k + 1)[0] == rva:
                    out.append((kind, self.t0 + k))
        return sorted(out, key=lambda r: r[1])

    def around(self, field, start):
        """The instruction that contains the given offset, decoded from the function's start."""
        for i in self.cs.disasm(self.pe.get_data(start, field - start + 16), start):
            if i.address <= field < i.address + i.size:
                return "%06X  %s %s" % (i.address, i.mnemonic, i.op_str)
        return "(not decoded from the guessed start)"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("info", "code", "refs"))
    ap.add_argument("rva", nargs="?", type=lambda v: int(v, 16))
    ap.add_argument("--bytes", type=lambda v: int(v, 16), default=0x60)
    ap.add_argument("--exe", help="another exe; default GTR2.exe in the game folder")
    args = ap.parse_args()
    if args.what != "info" and args.rva is None:
        ap.error("give an offset")
    exe = Exe(args.exe or diag.game_root() / "GTR2.exe")
    if args.what == "info":
        o = exe.pe.OPTIONAL_HEADER
        print("sha256 %s, %d bytes" % (hashlib.sha256(exe.raw).hexdigest(), len(exe.raw)))
        print("preferred base %#x, entry %#x, linker %d.%d, built %s, relocatable %s" % (exe.base, o.AddressOfEntryPoint, o.MajorLinkerVersion, o.MinorLinkerVersion,
              time.strftime("%Y-%m-%d", time.gmtime(exe.pe.FILE_HEADER.TimeDateStamp)), bool(o.DllCharacteristics & 0x40)))
        for s in exe.pe.sections:
            print("%-8s %#9x size %#x (in file %#x)" % (s.Name.rstrip(b"\0").decode(), s.VirtualAddress, s.Misc_VirtualSize, s.SizeOfRawData))
    elif args.what == "code":
        print("\n".join(exe.lines(args.rva, args.bytes)))
    else:
        found = exe.refs(args.rva)
        print("%d references to %#x" % (len(found), args.rva))
        for kind, at in found:
            st = exe.start(at)
            print("%-8s in function %#x: %s" % (kind, st, exe.around(at, st)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
