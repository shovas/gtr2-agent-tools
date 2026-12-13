r"""Plan H T7 (replay harness, first form): the `optimum` pedal law replayed over a logged session, offline.

The pedal law (gtr2_driving/optimum/longitudinal.py, Longitudinal.step) is a pure function of the plan, the car's position on the
path (the logged opt_s) and its speed; this script feeds it the logged states row by row and compares its pedal with the logged one
(opt_pedal). With the session's own settings it must reproduce the log (the harness check); with other settings it shows, per
sector and per pedal side, what the law would have commanded on the same states. It shows decisions, not closed-loop outcomes: the
car's states are the logged ones, so a change that would alter the speed is only seen at its first step.

Usage:
  scripts\.venv\Scripts\python.exe -I scripts\gtr2-optimum-replay.py FULL_LOG [--path NPZ] [--plan-scale 1.06] [--brake-decel 10.5]
      [--lat-max 24] [--brake-map] [--int-drive-only] [--int-brake-frac F] [--kv-drive K] [--laps 2-10] [--own-integral]
By default the integral is taken from the log on every row, so the replay is the law's decision on the logged state.
A log is a path or a name under scripts\gtr2_ui\runs. Settings default to B_ff19's. Needs numpy (scripts\.venv).
"""
import argparse
import csv
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from gtr2_driving.optimum import carbook, longitudinal as L      # noqa: E402

RUNS = HERE / "gtr2_ui" / "runs"


def rows_of(path):
    p = Path(path)
    if not p.exists():
        p = RUNS / (path if path.endswith(".csv") else path + ".csv")
    with open(p, encoding="utf-8") as f:
        return [r for r in csv.DictReader(line for line in f if not line.startswith("#")) if r.get("opt_s")]


def build(args):
    d = np.load(args.path)
    lon = L.Longitudinal(d["s"], d["v_lam"] * args.plan_scale, carbook.CarBook(args.car))
    if args.brake_decel > 0.0:
        lon.v = L.later_braking(lon.s, lon.v, args.brake_decel, lambda u: float(np.interp(u, lon.gv, lon.drive)),
                                kappa=d["kappa"], lat_max=args.lat_max)
    lon.brake_map = args.brake_map
    lon.int_drive_only = args.int_drive_only
    lon.int_brake_frac = args.int_brake_frac
    lon.kv_drive = args.kv_drive
    lon.int_freeze_brake = args.int_freeze_brake
    return lon


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("log")
    ap.add_argument("--path", default=str(RUNS / "optimum" / "optimum_path.npz"))
    ap.add_argument("--car", default="gt/maserati_mc12")
    ap.add_argument("--plan-scale", type=float, default=1.06)
    ap.add_argument("--brake-decel", type=float, default=10.5)
    ap.add_argument("--lat-max", type=float, default=24.0)
    ap.add_argument("--brake-map", action="store_true")
    ap.add_argument("--int-drive-only", action="store_true")
    ap.add_argument("--int-brake-frac", type=float, default=0.0)
    ap.add_argument("--kv-drive", type=float, default=0.0)
    ap.add_argument("--int-freeze-brake", action="store_true")
    ap.add_argument("--laps", default="2-10")
    ap.add_argument("--own-integral", action="store_true", help="integrate the speed error itself from the first row (drifts: the log is not every loop)")
    args = ap.parse_args()
    lo, hi = (int(x) for x in args.laps.split("-"))
    rows = rows_of(args.log)
    lon = build(args)
    first = True
    out = []
    for r in rows:
        u = max(math.hypot(float(r["vx"]), float(r["vz"])), 1.0)
        if first or not args.own_integral:      # the logged integral each row (default: the law's instantaneous decision); --own-integral runs its own from the first row
            lon.integral = float(r["opt_int"])
            first = False
        p, info = lon.step(float(r["opt_s"]), u)
        out.append((int(r["lap"]), float(r["opt_s"]), float(r["opt_pedal"]), p, float(r["opt_int"]), lon.integral))
    a = np.array(out)
    m = (a[:, 0] >= lo) & (a[:, 0] <= hi)
    a = a[m]
    if not len(a):
        print("no rows in laps %s" % args.laps)
        return 1
    err = a[:, 3] - a[:, 2]
    print("%d rows, laps %s: replayed - logged pedal: median %+.3f, p5 %+.3f, p95 %+.3f; |error| < 0.02 on %.0f %%; integral logged %.2f, replayed %.2f (medians)"
          % (len(a), args.laps, np.median(err), np.percentile(err, 5), np.percentile(err, 95), 100.0 * np.mean(np.abs(err) < 0.02),
             np.median(a[:, 4]), np.median(a[:, 5])))
    for side, sel in (("braking (logged < 0)", a[:, 2] < 0.0), ("driving (logged >= 0)", a[:, 2] >= 0.0)):
        if sel.any():
            print("  %-22s n %6d  logged median %+.2f  replayed median %+.2f" % (side, sel.sum(), np.median(a[sel, 2]), np.median(a[sel, 3])))
    print("  per 500 m: logged / replayed mean pedal")
    for b in range(0, int(a[:, 1].max()) + 500, 500):
        sel = (a[:, 1] >= b) & (a[:, 1] < b + 500)
        if sel.any():
            print("    %4d-%4d  %+.2f / %+.2f" % (b, b + 500, a[sel, 2].mean(), a[sel, 3].mean()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
