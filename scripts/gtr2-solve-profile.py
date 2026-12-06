r"""P1/P2 of docs/horizon-human-model-program.md, offline: where does one `horizon` controller solve spend its time, and does a faster version give the same
costs? States are taken along the stored lap path (position, heading and the planned speed at 200 places), so no game and no recorded log are needed. Needs numpy.

  --profile   cProfile of the solves, by function (default)
  --parts     wall time of the main parts of a solve by hand (the racks, the step loop, the path costs, the sampling), median of many solves
  --save F    write the cost of fixed candidates at those states to F (a frozen reference), --check F compares the current code against it
Usage:  scripts\.venv\Scripts\python.exe -I scripts\gtr2-solve-profile.py [--parts] [--n 200] [--save ref.npz | --check ref.npz]
"""
import argparse
import cProfile
import json
import pstats
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "gtr2_driving"))
import cargears  # noqa: E402
from horizon.controller import Controller  # noqa: E402
from horizon.shadow_worker import load_path  # noqa: E402

MODEL = HERE / "gtr2_driving" / "learned" / "4imol_gt_maserati_mc12.horizon_model_sss0all.json"
PATH = HERE / "gtr2_driving" / "learned" / "4imol_gt_maserati_mc12.horizon_path.npz"


def build(**kw):
    p = json.loads(MODEL.read_text())
    path = load_path(str(PATH))
    return Controller(p, cargears.load("gt/maserati_mc12"), path, period=0.01, **kw), path


def states(path, n):
    idx = np.linspace(0, path.n - 1, n).astype(int)
    out = []
    for i in idx:
        u = float(max(path.v_at(np.array([i * path.ds]))[0], 8.0))
        out.append({"t": 0.0, "X": float(path.X[i]), "Y": float(path.Y[i]), "psi": float(path.psi[i]), "u": u, "w": 0.0, "r": float(u * path.kappa[i]),
                    "rack": (0.0, 0.0, 0.4, 0.0, 0.0, 0.0), "steer_goal": 0.0, "pedal_goal": 0.4})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--parts", action="store_true")
    ap.add_argument("--save")
    ap.add_argument("--check")
    args = ap.parse_args()
    ctl, path = build()
    sts = states(path, args.n)
    ctl.solve(sts[0])
    ctl.solve_ms.clear()
    if args.save or args.check:
        rng = np.random.default_rng(7)
        cand = np.clip(rng.standard_normal((96, 2, ctl.knots)) * 0.3, -1, 1)
        cost = np.stack([ctl._score(s, cand[:, 0], cand[:, 1], int(path.nearest(s["X"], s["Y"]))) for s in sts])
        if args.save:
            np.savez(args.save, cost=cost)
            print("saved", cost.shape)
            return 0
        ref = np.load(args.check)["cost"]
        err = float(np.max(np.abs(cost - ref) / (np.abs(ref) + 1e-9)))
        print("max relative difference to the reference: %.2e  %s" % (err, "OK" if err < 1e-6 else "DIFFERENT"))
        return 0 if err < 1e-6 else 1
    if args.parts:
        def wrap_timed(fn, store):
            def timed(*a, **k):
                t = time.perf_counter()
                r = fn(*a, **k)
                store.append(time.perf_counter() - t)
                return r
            return timed
        for name in ("_racks", "_rollout_cost", "_score"):
            setattr(ctl, "_t_" + name, [])
            setattr(ctl, name, wrap_timed(getattr(ctl, name), getattr(ctl, "_t_" + name)))
    pr = cProfile.Profile()
    t0 = time.perf_counter()
    if not args.parts:
        pr.enable()
    for s in sts:
        ctl.solve(s)
    if not args.parts:
        pr.disable()
    wall = (time.perf_counter() - t0) / len(sts) * 1000
    ms = np.array(ctl.solve_ms)
    print("solve: median %.2f ms, 95th %.2f, mean wall %.2f ms over %d solves" % (np.median(ms), np.percentile(ms, 95), wall, len(sts)))
    if args.parts:
        for name in ("_racks", "_rollout_cost", "_score"):
            t = np.array(getattr(ctl, "_t_" + name)) * 1000
            print("  %-14s median %.2f ms per call, %d calls" % (name, np.median(t), len(t)))
    else:
        pstats.Stats(pr).sort_stats("tottime").print_stats(14)
    return 0


if __name__ == "__main__":
    sys.exit(main())
