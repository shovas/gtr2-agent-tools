r"""Step 6 of docs/third-model-plan.md, offline half: the predictive controller shadows a recorded drive. For every 40 ms of a driven lap
the state is built from the full-rate log the way the game's telemetry would give it, the controller solves, and its steering and pedal
goals are put beside what the driver (`designed`) commanded at that moment. Nothing is applied: the recorded car does what it did. This
checks the estimator's mapping (heading, local velocity, yaw rate, input positions), the solve time on the logged states, and where the
controller wants something different from the driver and why. No game needed. Needs numpy.

Modes (docs/execution-modes.md): quick (the first 20 s after a flying lap starts), normal (one whole flying lap), full (every clean
flying lap of the log; reserved).

Usage:  scripts\.venv\Scripts\python.exe -I scripts\gtr2-shadow-replay.py [--mode quick|normal|full] [--lap 5] [--path-lap 4]
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "gtr2_driving"))
import cargears  # noqa: E402
from horizon import planner, shadow  # noqa: E402
from horizon.controller import Controller, Path as TrackPath  # noqa: E402
from horizon.lappath import curvature, read_full, resample  # noqa: E402

PERIOD = 0.04
CLEAN_LAPS = (2, 3, 4, 5, 6, 7)


def state_from_log(d, i):
    """the controller's state at log row i, from what the game's telemetry holds (docs/third-model-plan.md, step 6)."""
    return {"X": -d["x"][i], "Y": -d["z"][i], "psi": np.radians(d["yaw"][i]), "u": max(-d["vz"][i], 1.0), "w": -d["vx"][i], "r": d["ry"][i],
            "rack": (d["pos_steer"][i], 0.0, d["pos_duty"][i], 0.0, d["pos_brake"][i], 0.0),
            "steer_goal": d["cmd_steer"][i], "pedal_goal": d["cmd_duty"][i] - d["cmd_brake"][i]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", choices=("quick", "normal", "full"), default="normal")
    ap.add_argument("--full-log", default=str(HERE / "gtr2_ui" / "runs" / "full_20261206_012713.csv"))
    ap.add_argument("--model", default=str(HERE / "gtr2_driving" / "learned" / "4imol_gt_maserati_mc12.horizon_model_sss0all.json"))
    ap.add_argument("--path-lap", type=int, default=4, help="the flying lap whose path the controller follows")
    ap.add_argument("--lap", type=int, default=5, help="the flying lap that is shadowed")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--pipe", action="store_true", help="also stream the same rows through the shadow worker process (horizon/shadow.py), the way the driver does, and compare its answers")
    args = ap.parse_args()
    p = json.loads(Path(args.model).read_text())
    car = cargears.load("gt/maserati_mc12")
    d = read_full(args.full_log)
    m = d["lap"] == args.path_lap
    s, x, z = resample(np.append(d["x"][m], d["x"][m][0]), np.append(d["z"][m], d["z"][m][0]))
    kap = curvature(s, x, z)
    path = TrackPath(s, x, z, kap, planner.profile(p, car, s, kap), 4.0)
    laps = [args.lap] if args.mode != "full" else list(CLEAN_LAPS)
    ctl = Controller(p, car, path, seed=args.seed, period=PERIOD)
    print("shadow of flying lap(s) %s on the path of lap %d; controller %d candidates, %d round(s), step %.2f s, solve every %.0f ms"
          % (laps, args.path_lap, ctl.k, ctl.iterations, ctl.dt, 1000 * PERIOD))
    rows = []
    for lap in laps:
        idx = np.nonzero(d["lap"] == lap)[0]
        t = d["t"][idx]
        t_end = t[0] + (20.0 if args.mode == "quick" else 1e9)
        pick = [idx[int(np.argmin(np.abs(t - tt)))] for tt in np.arange(t[0], min(t[-1], t_end), PERIOD)]
        ctl.idx = None
        for i in pick:
            st = state_from_log(d, i)
            steer, pedal = ctl.solve(st)
            idx_p, off, _, sp = path.locate(np.array([st["X"]]), np.array([st["Y"]]), np.array([ctl.idx]))
            rows.append((lap, float(d["t"][i]), float(sp[0]) % path.length, st["u"], float(path.v_at(sp[0])), float(off[0]),
                         st["steer_goal"], steer, st["pedal_goal"], pedal))
    a = np.array(rows)
    ms = np.array(ctl.solve_ms)
    ds, dp = a[:, 7] - a[:, 6], a[:, 9] - a[:, 8]
    print("\n%d solves; solve time median %.1f ms, 99th %.1f ms, max %.1f ms" % (len(a), np.median(ms), np.percentile(ms, 99), ms.max()))
    print("steering goal, controller against driver: correlation %.2f, rms difference %.3f of full lock (driver rms %.3f)"
          % (np.corrcoef(a[:, 6], a[:, 7])[0, 1], np.sqrt(np.mean(ds ** 2)), np.sqrt(np.mean(a[:, 6] ** 2))))
    print("pedal goal (throttle +, brake -):          correlation %.2f, rms difference %.3f (driver rms %.3f)"
          % (np.corrcoef(a[:, 8], a[:, 9])[0, 1], np.sqrt(np.mean(dp ** 2)), np.sqrt(np.mean(a[:, 8] ** 2))))
    print("the driver's distance from the path: median %.2f m, largest %.2f m; driver speed against the plan: median %.2f"
          % (np.median(np.abs(a[:, 5])), np.abs(a[:, 5]).max(), np.median(a[:, 3] / a[:, 4])))
    print("\nper 250 m: driver speed / plan, mean |steering difference|, mean |pedal difference|, share with the pedal on opposite sides (|goal| > 0.3)")
    for lo in range(0, int(path.length), 250):
        k = (a[:, 2] >= lo) & (a[:, 2] < lo + 250)
        if k.any():
            opp = np.mean((a[k, 8] * a[k, 9] < 0) & (np.abs(a[k, 8]) > 0.3) & (np.abs(a[k, 9]) > 0.3))
            print("  %4d-%4d   %.2f   %.3f   %.3f   %3.0f%%" % (lo, lo + 250, np.mean(a[k, 3] / a[k, 4]), np.mean(np.abs(ds[k])), np.mean(np.abs(dp[k])), 100 * opp))
    big = np.nonzero(np.abs(ds) > 0.4)[0]
    print("\nsteering goals more than 0.4 of full lock apart: %d of %d solves (%.1f%%)" % (len(big), len(a), 100 * len(big) / len(a)))
    last = -1e9
    shown = 0
    for i in big:
        if a[i, 1] - last > 1.0 and shown < 12:
            print("  lap %d t %.1f s at %4.0f m: speed %.1f (plan %.1f), %+.2f m from the path, steering driver %+.2f controller %+.2f, pedal driver %+.2f controller %+.2f"
                  % (a[i, 0], a[i, 1], a[i, 2], a[i, 3], a[i, 4], a[i, 5], a[i, 6], a[i, 7], a[i, 8], a[i, 9]))
            shown += 1
        last = a[i, 1]
    if args.pipe:
        out = HERE / "gtr2_ui" / "runs" / "shadow_replay_test.csv"
        path_file = HERE / "gtr2_driving" / "learned" / "4imol_gt_maserati_mc12.horizon_path.npz"
        sh = shadow.Shadow(args.model, path_file, "gt/maserati_mc12", out, period=PERIOD, feed_every=0.0)
        lap = laps[0]
        idx = np.nonzero(d["lap"] == lap)[0]
        t = d["t"][idx]
        t_end = t[0] + (20.0 if args.mode == "quick" else 1e9)
        for tt in np.arange(t[0], min(t[-1], t_end), PERIOD):
            i = idx[int(np.argmin(np.abs(t - tt)))]
            tel = {"pos": (d["x"][i], d["y"][i], d["z"][i]), "vel": (d["vx"][i], d["vy"][i], d["vz"][i]), "yaw": d["yaw"][i],
                   "rot": (d["rx"][i], d["ry"][i], d["rz"][i]), "lap": d["lap"][i], "gear": d["gear"][i]}
            shared = {"steer": d["cmd_steer"][i], "duty": d["cmd_duty"][i], "brake": d["cmd_brake"][i], "pos": (d["pos_steer"][i], d["pos_duty"][i], d["pos_brake"][i])}
            sh.feed(float(d["t"][i]), tel, shared)
        sh.close()
        w = np.genfromtxt(out, delimiter=",", names=True)
        n = min(len(w), int((a[:, 0] == lap).sum()))
        print("\nworker process: %d rows; steering answers against the in-process ones: mean |difference| %.3f, pedal %.3f"
              % (len(w), np.mean(np.abs(w["prop_steer"][:n] - a[:n, 7])), np.mean(np.abs(w["prop_pedal"][:n] - a[:n, 9]))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
