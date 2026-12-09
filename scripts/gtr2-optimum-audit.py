r"""Audit for the `optimum` driving model (plan G, card 1a): print what the car book will read, read only.

Prints, for a car (default the Maserati MC12):
  - every `*Range=(min, step, count)` of the handling file with its `*Setting=k` and the value min + step * k;
  - the handling keys the car book uses (mass, CG, inertia, aero, brakes, steering lock, tyre brand);
  - the tyre file's per-compound, per-axle keys (Soft = the first compound; first block front, second rear);
  - the engine's rev limit and the gearbox via `gtr2_driving.cargears`;
  - the player profile's driving-aid and shift keys;
  - with --deps: whether casadi, scipy and osqp are published for this Python (`pip index versions`, a query only, nothing installed).
Nothing is written.

Usage:   scripts\.venv\Scripts\python.exe -I scripts\gtr2-optimum-audit.py [--car gt/maserati_mc12] [--mode quick|normal|full] [--deps]
Example: scripts\.venv\Scripts\python.exe -I scripts\gtr2-optimum-audit.py --deps
Standard library only.
"""
import argparse
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "gtr2_ui"))
import diag  # noqa: E402
from gtr2_driving import cargears  # noqa: E402

HDC_KEYS = ["Mass", "Inertia", "FuelTankPos", "CGHeight", "CGRightRange", "CGRearRange", "TireBrand", "FWDragParams", "FWLiftParams",
            "FWLiftHeight", "RWDragParams", "RWLiftParams", "BodyDragBase", "BodyDragHeightAvg", "BodyLiftBase", "DiffuserBase",
            "DiffuserLimits", "DiffuserCenter", "BrakeTorque", "SteerLockRange", "FrontWheelTrack", "RearWheelTrack", "AlignWheels",
            "RearBrakeRange", "BrakePressureRange", "FWRange", "RWRange"]
TYR_KEYS = ["DryLatLong", "Radius", "Width", "LoadSens", "LatPeak", "LongPeak", "SpeedEffects", "CamberLatLong", "Temperatures",
            "AIGripMult"]
PROFILE_KEYS = ["Difficulty Type", "Steering Help", "Throttle Control", "Brake Help", "Antilock Brakes", "Stability Control",
                "Spin Recovery", "Opposite Lock", "Auto Clutch", "Shift Mode", "Auto Reverse", "Auto Blip", "Autoblip",
                "Speed Sensitive Steering", "Steer Ratio Speed", "Invulnerability"]


def nums(text):
    return [float(v) for v in re.findall(r"[-+]?\d+\.?\d*(?:[eE][-+]?\d+)?", text)]


def first(txt, key):
    m = re.search(r"^\s*%s\s*=\s*([^\r\n]*?)\s*(?://.*)?$" % re.escape(key), txt, re.M)
    return m.group(1).strip() if m else None


def ranges(txt):
    out = []
    for m in re.finditer(r"^\s*(\w+)Range\s*=\s*\(([^)]*)\)", txt, re.M):
        name, r = m.group(1), nums(m.group(2))
        s = first(txt, name + "Setting")
        if s is None or len(r) < 2:
            out.append((name, r, None, None))
            continue
        k = nums(s)[0]
        out.append((name, r, k, r[0] + r[1] * k))
    return out


def tyre_blocks(txt):
    """[(compound name, [block text, ...])]: a compound's [COMPOUND] section split into its per-axle blocks (front first)."""
    out = []
    for sec in re.split(r"^\s*\[COMPOUND\]\s*$", txt, flags=re.M)[1:]:
        name = first(sec, "Name") or "?"
        parts = re.split(r"^\s*(?=DryLatLong\s*=)", sec, flags=re.M)
        out.append((name, [p for p in parts if p.lstrip().startswith("DryLatLong")]))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--car", default="gt/maserati_mc12")
    ap.add_argument("--mode", choices=("quick", "normal", "full"), default="quick", help="every mode prints the same (it is fast)")
    ap.add_argument("--deps", action="store_true", help="query the package index for casadi, scipy, osqp (network, nothing installed)")
    a = ap.parse_args()
    t0 = time.time()
    root = diag.game_root()
    hdc = cargears.find_hdc(a.car)
    txt = hdc.read_bytes().decode("latin1")
    print("mode %s; car %s; handling file %s" % (a.mode, a.car, hdc.relative_to(root)))
    print("\n[handling keys]")
    for k in HDC_KEYS:
        v = first(txt, k)
        print("  %-20s %s" % (k, v if v is not None else "MISSING"))
    print("\n[ranges: name, (min, step, count), setting k, value min + step k]")
    for name, r, k, v in ranges(txt):
        print("  %-24s %-28s k=%-5s -> %s" % (name, tuple(r), "-" if k is None else "%g" % k, "-" if v is None else "%g" % v))
    brand = first(txt, "TireBrand")
    tyr = next((p for p in (root / "GameData" / "Teams").rglob("*.tyr") if brand and p.stem.lower() == brand.lower()), None)
    print("\n[tyres] %s" % (tyr.relative_to(root) if tyr else "MISSING for brand %r" % brand))
    if tyr:
        ttxt = tyr.read_bytes().decode("latin1")
        for name, blocks in tyre_blocks(ttxt)[:1]:
            for i, b in enumerate(blocks[:2]):
                print("  compound %s, %s block:" % (name, ("front", "rear")[i]))
                for k in TYR_KEYS:
                    print("    %-14s %s" % (k, first(b, k) or "MISSING"))
        lat = re.search(r"^\s*Lateral\s*=\s*\(([^)]*)\)", ttxt, re.M)
        if lat:
            curve = nums(lat.group(1))
            print("  Lateral curve: %d entries, peak %.3f at index %d" % (len(curve), max(curve), curve.index(max(curve))))
    car = cargears.load(a.car)
    print("\n[engine and gears] rev limit %g rpm; peak torque %g Nm; overall ratios %s" % (
        car["limit"], max(t for _, t in car["curve"]), ", ".join("%.2f" % g for g in car["gears"])))
    plr = diag.plr_path(root)
    ptxt = plr.read_bytes().decode("latin1")
    print("\n[profile] %s" % plr.name)
    for k in PROFILE_KEYS:
        m = re.search(r'^%s="([^"]*)"' % re.escape(k), ptxt, re.M)
        if m:
            print('  %-26s "%s"' % (k, m.group(1)))
    if a.deps:
        print("\n[dependencies for this Python, package index only]")
        for name in ("casadi", "scipy", "osqp"):
            r = subprocess.run([sys.executable, "-m", "pip", "index", "versions", name], capture_output=True, text=True, timeout=60)
            line = (r.stdout.strip().splitlines() or [r.stderr.strip().splitlines()[-1] if r.stderr.strip() else "no answer"])[0]
            print("  %-8s %s" % (name, line))
    print("\ndone in %.1f s" % (time.time() - t0))


if __name__ == "__main__":
    main()
