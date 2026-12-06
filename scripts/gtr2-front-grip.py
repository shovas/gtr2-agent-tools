r"""Step 9 of docs/third-model-plan.md, offline: the front axle's lateral force the car delivered against what the fitted car model gives
at the same slip angle and load, per 100 m of lap. The rear axle's version is gtr2-grip-attrib.py (grip.py); the front needs the wheel
angle, which comes from the steering rack position divided by the driver's steering scale (0.74 in these sessions) and the model's gain
table, so it is good to about 10 percent. Per-wheel loads and lateral forces come from the full-rate log (`full_*.csv`, step 0).
Rows count when the front slip is over 3 degrees (2 when braking), the speed over 15 m/s, and the sign of the measured force agrees with the model's.
No game needed. Needs numpy.

Modes (docs/execution-modes.md): quick (one log), normal (two logs: the 10-lap log and the shadow session), full (every full log named).

Usage:  scripts\.venv\Scripts\python.exe -I scripts\gtr2-front-grip.py [--mode quick|normal|full] [--braking] [--scale 0.74] [--logs full_x.csv ...]
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "gtr2_driving"))
from horizon import model as hm  # noqa: E402
from horizon.lappath import read_full  # noqa: E402

LOGS = ["full_20261206_012713.csv", "full_20261206_041254.csv"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", choices=("quick", "normal", "full"), default="normal")
    ap.add_argument("--logs", nargs="+")
    ap.add_argument("--braking", action="store_true", help="rows under braking (forward acceleration under -4 m/s^2) instead of steady rows (under 4 in size)")
    ap.add_argument("--scale", type=float, default=0.74, help="the driver's steering scale in the logged sessions")
    ap.add_argument("--model", default=str(HERE / "gtr2_driving" / "learned" / "4imol_gt_maserati_mc12.horizon_model_sss0all.json"))
    ap.add_argument("--path", default=str(HERE / "gtr2_driving" / "learned" / "4imol_gt_maserati_mc12.horizon_path.npz"))
    args = ap.parse_args()
    names = args.logs or (LOGS[:1] if args.mode == "quick" else LOGS)
    p = json.loads(Path(args.model).read_text())
    P = np.load(args.path)
    ps, px, pz = P["s"], P["x"], P["z"]
    rows = []
    for name in names:
        d = read_full(str(HERE / "gtr2_ui" / "runs" / name))
        u = np.maximum(-d["vz"], 1.0)
        w, r = -d["vx"], d["ry"]
        fzf = d["load_lf"] + d["load_rf"]
        mu_meas = -(d["lat_lf"] + d["lat_rf"]) / np.maximum(fzf, 1.0)
        alpha = hm.wheel_angle(p, u, d["pos_steer"] / args.scale) - np.arctan((w + hm.LF * r) / np.maximum(u, hm.U_MIN))
        mu_model = hm.axle_mu(alpha, fzf, p["front"], hm.FZ_REF_F)
        a = np.gradient(u, d["t"])
        want = (a < -4.0) & (np.abs(alpha) > np.radians(2.0)) if args.braking else (np.abs(a) < 4.0) & (np.abs(alpha) > np.radians(3.0))
        ok = want & (u > 15) & (fzf > 2000) & (np.abs(mu_model) > 0.5) & (np.sign(mu_meas) == np.sign(mu_model)) & (d["lap"] >= 1)
        idx = np.nonzero(ok)[0]
        k = np.array([np.argmin(np.hypot(px - d["x"][i], pz - d["z"][i])) for i in idx])
        rows.append(np.c_[ps[k], mu_meas[idx] / mu_model[idx], np.degrees(np.abs(alpha[idx])), u[idx]])
    a = np.vstack(rows)
    print("%d logs, %s rows: %d, front force ratio (measured over model): median %.2f, 10th percentile %.2f, 90th %.2f"
          % (len(names), "braking" if args.braking else "steady", len(a), np.median(a[:, 1]), np.percentile(a[:, 1], 10), np.percentile(a[:, 1], 90)))
    print("per 100 m with at least 8 rows: rows, median ratio, mean slip (deg), mean speed (m/s)")
    for lo in range(0, int(ps[-1]), 100):
        m = (a[:, 0] >= lo) & (a[:, 0] < lo + 100)
        if m.sum() >= 8:
            print("  %4d  n=%4d  ratio %.2f  slip %.1f  v %.0f%s" % (lo, m.sum(), np.median(a[m, 1]), a[m, 2].mean(), a[m, 3].mean(), "   <-- under 0.95" if np.median(a[m, 1]) < 0.95 else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
