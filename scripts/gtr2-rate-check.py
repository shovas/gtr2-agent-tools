r"""R0/R1 of docs/horizon-human-model-program.md, offline: can the `horizon` controller be fed and answered at a given rate? A recorded lap's
states are streamed in real time through the same pipe and worker processes the driver uses (`horizon/shadow.py`), at --hz, with --workers solver
processes fed in turn; nothing is applied. It reports what matters to the driver: how old the freshest answer is when the driver looks at it (every
packet), how many answers per second arrive, the solve time and how many states a busy worker dropped. No game needed. Needs numpy.

Modes (docs/execution-modes.md): quick (6 s of one lap at one setting), normal (the same 10 s at the table of settings: hz 25, 50, 100 with 1, 2 and 3
workers), full (10 s at more settings, reserved). --hz and --workers choose one by hand.

Usage:  scripts\.venv\Scripts\python.exe -I scripts\gtr2-rate-check.py [--mode quick|normal|full] [--hz 100 --workers 2 --predict-every 4]
"""
import argparse
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "gtr2_driving"))
from horizon import shadow  # noqa: E402
from horizon.lappath import read_full  # noqa: E402

LOG = HERE / "gtr2_ui" / "runs" / "full_20261206_092252.csv"
MODEL = HERE / "gtr2_driving" / "learned" / "4imol_gt_maserati_mc12.horizon_model_sss0all.json"
PATH = HERE / "gtr2_driving" / "learned" / "4imol_gt_maserati_mc12.horizon_path.npz"


def run(d, hz, workers, predict_every, seconds, lap, dt=None, horizon=None):
    idx = np.nonzero(d["lap"] == lap)[0]
    t = d["t"][idx]
    out = HERE / "gtr2_ui" / "runs" / "rate_check.csv"
    sh = shadow.Shadow(MODEL, PATH, "gt/maserati_mc12", out, period=1.0 / hz, workers=workers, predict_every=predict_every, dt=dt, horizon=horizon)
    # the pipe and the workers need a moment to load; the first answers are not counted
    t0_log, wall0 = t[0] + 5.0, time.perf_counter()
    nxt = wall0
    ages, sent = [], 0
    end = wall0 + seconds
    warm = wall0 + 3.0
    while nxt < end:
        i = idx[int(np.argmin(np.abs(t - (t0_log + (nxt - wall0)))))]
        tel = {"pos": (d["x"][i], d["y"][i], d["z"][i]), "vel": (d["vx"][i], d["vy"][i], d["vz"][i]), "yaw": d["yaw"][i],
               "rot": (d["rx"][i], d["ry"][i], d["rz"][i]), "lap": d["lap"][i], "gear": d["gear"][i]}
        shared = {"steer": d["cmd_steer"][i], "duty": d["cmd_duty"][i], "brake": d["cmd_brake"][i], "pos": (d["pos_steer"][i], d["pos_duty"][i], d["pos_brake"][i])}
        sh.feed(time.time(), tel, shared)
        sent += 1
        if time.perf_counter() > warm and sh.plan is not None:
            ages.append(time.time() - sh.plan[0])
        nxt += 1.0 / hz
        time.sleep(max(0.0, nxt - time.perf_counter()))
    answers = sh.answers
    sh.close()
    return sent, answers, np.array(ages)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", choices=("quick", "normal", "full"), default="normal")
    ap.add_argument("--hz", type=float, nargs="+", default=None)
    ap.add_argument("--workers", type=int, nargs="+", default=None)
    ap.add_argument("--predict-every", type=int, default=4)
    ap.add_argument("--dt", type=float, default=None, help="the controller's prediction step, s")
    ap.add_argument("--horizon", type=float, default=None, help="the controller's look-ahead, s")
    ap.add_argument("--lap", type=int, default=5)
    ap.add_argument("--full-log", default=str(LOG))
    args = ap.parse_args()
    d = read_full(args.full_log)
    if args.hz or args.workers:
        table = [(h, w) for h in (args.hz or [100.0]) for w in (args.workers or [1])]
        seconds = 10.0
    elif args.mode == "quick":
        table, seconds = [(100.0, 2)], 6.0
    else:
        table, seconds = [(25.0, 1), (50.0, 1), (100.0, 1), (100.0, 2), (100.0, 3)], 10.0
    print("hz   workers  packets  answers/s  freshest answer age when looked at: median / 95th / max (ms)")
    for hz, w in table:
        sent, answers, ages = run(d, hz, w, args.predict_every, seconds, args.lap, args.dt, args.horizon)
        ms = 1000.0 * ages if len(ages) else np.zeros(1)
        print("%4.0f %5d %9d %9.1f   %6.1f / %6.1f / %6.1f" % (hz, w, sent, answers / seconds, np.median(ms), np.percentile(ms, 95), ms.max()), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
