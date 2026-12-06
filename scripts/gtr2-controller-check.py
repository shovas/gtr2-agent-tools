r"""Step 5 of docs/third-model-plan.md, offline: the predictive controller (gtr2_driving/horizon/controller.py) drives the fitted car model
(horizon/plant.py) round a driven lap's own path with the grip changed and the actuator delay raised. A test for faults, not a way to
find the limit: the model is the car, so this says nothing about the real one. Gate: stays in the corridor with grip 10 percent off; the
compute time per solve is measured. No game needed. Needs numpy.

Modes (docs/execution-modes.md): quick (one section of 700 m at grip 0.90), normal (the whole lap at grip 0.90, then the section after a
300 m run-in at 0.90 with 60 ms more delay, and at 1.05), full (whole laps at grips 1.00, 0.90, 0.85 and 1.05, each with 0 and 60 ms more
delay; reserved). --grip and --delay choose runs by hand. Seeds are fixed (--seed).

Usage:  scripts\.venv\Scripts\python.exe -I scripts\gtr2-controller-check.py [--mode quick|normal|full] [--grip G ...] [--delay S]
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "gtr2_driving"))
import cargears  # noqa: E402
from horizon.controller import Controller, Path as TrackPath, wrap  # noqa: E402
from horizon.lappath import apply_edges, curvature, layout_of, read_full, resample, rooms  # noqa: E402

EDGES = HERE / "gtr2_driving" / "learned" / "4imol_gt_maserati_mc12.road_edges.npz"
from horizon.plant import Plant  # noqa: E402
from horizon import planner  # noqa: E402

JUDGE = 1.0            # the car's centre this far beyond a boundary line puts all four tyres beyond it (half track 0.85 m and half a tyre): an off-track
HALF_WIDTH = 4.0        # corridor half width about the driven line, m: the test's own proxy for the track's
PERIOD = 0.04           # control period, s


def build_path(args, p, car):
    d = read_full(args.full_log)
    m = d["lap"] == args.path_lap
    s, x, z = resample(np.append(d["x"][m], d["x"][m][0]), np.append(d["z"][m], d["z"][m][0]))
    kap = curvature(s, x, z)
    v = planner.profile(p, car, s, kap, args.use)
    room = (None, None, None, None)
    if not args.no_limits:
        try:
            room = rooms(layout_of(args.full_log), x, z) + rooms(layout_of(args.full_log), x, z, structures=False)
            if not args.no_edges:
                room = apply_edges(EDGES, s, room[0], room[1]) + room[2:]
        except Exception as e:      # no game files here: the proxy corridor
            print("track limits not available (%s: %s): the corridor is +-%.1f m about the path" % (type(e).__name__, e, HALF_WIDTH))
    return TrackPath(s, x, z, kap, v, HALF_WIDTH, *room)


def run(p, car, path, start_m, length_m, grip, delay, args, lead=0.0):
    """drive `length_m` metres of path from `start_m`, after a run-in of `lead` metres that is driven but not judged; -> dict of results."""
    start_m -= lead
    length_m += lead
    i0 = int(max(start_m, 0.0) / path.ds)
    X, Y, psi = path.X[i0], path.Y[i0], path.psi[i0]
    plant = Plant(p, car, X, Y, psi, float(path.v_plan[i0]) * 0.97, grip=grip, extra_delay=delay)
    ctl = Controller(p, car, path, seed=args.seed, period=PERIOD, k=args.k, elite=args.elite, sigma=tuple(args.sigma), grips=tuple(args.model_grips), horizon=args.horizon, dt=args.dt, iterations=args.iterations,
                     extra_delay=delay if args.known_delay else 0.0, **dict(args.w))
    idx = i0
    off_max, off_time, guide_time, spin, t, s_done = 0.0, 0.0, 0.0, False, 0.0, 0.0
    ratio, slips = [], []
    offs, trace, outs = [], [], []
    while s_done < length_m:
        st = plant.state()
        steer, pedal = ctl.solve(st)
        plant.advance(steer, pedal, PERIOD)
        t += PERIOD
        i_, off, ps, s = path.locate(np.array([plant.X]), np.array([plant.Y]), np.array([idx]))
        idx = int(i_[0])
        off = float(off[0])
        s_done = float(s[0]) - start_m
        offs.append(off)
        trace.append((t, float(s[0]), plant.u, float(path.v_at(s[0])), off, steer, pedal, np.degrees(plant.alpha_r), np.degrees(plant.beta), plant.r))
        if s_done >= lead:
            off_max = max(off_max, abs(off))
        ic = idx % path.n
        if s_done >= lead and (off > path.room_r[ic] or -off > path.room_l[ic]):
            guide_time += PERIOD
        if s_done >= lead and (off > path.raw_r[ic] + JUDGE or -off > path.raw_l[ic] + JUDGE or abs(off) > 2.0 * HALF_WIDTH):
            off_time += PERIOD
            outs.append((round(s_done - lead), round(float(path.v_at(s[0])), 1), round(plant.u, 1), round(off, 2), round(float(path.room_r[idx % path.n]), 2), round(float(path.room_l[idx % path.n]), 2)))
        ratio.append(plant.u / float(path.v_at(s[0])))
        slips.append(abs(plant.alpha_r))
        if abs(plant.beta) > np.radians(25.0) or plant.u < 3.0:
            spin = True
            break
    return {"time": t, "metres": s_done - lead, "off_max": off_max, "off_time": off_time, "guide_time": guide_time, "spin": spin, "speed_ratio": float(np.mean(ratio)),
            "slip_max": float(np.degrees(max(slips))), "solve_ms": np.array(ctl.solve_ms), "mean_speed": s_done / t, "offs": np.array(offs), "trace": trace, "outs": outs, "rate": float(np.mean(np.abs(np.diff([row[5] for row in trace])) / PERIOD)) if len(trace) > 2 else 0.0}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", choices=("quick", "normal", "full"), default="normal")
    ap.add_argument("--full-log", default=str(HERE / "gtr2_ui" / "runs" / "full_20261206_012713.csv"))
    ap.add_argument("--model", default=str(HERE / "gtr2_driving" / "learned" / "4imol_gt_maserati_mc12.horizon_model_sss0all.json"))
    ap.add_argument("--path-lap", type=int, default=4)
    ap.add_argument("--no-edges", action="store_true", help="the corridor without the grass edges learned from the logs (gtr2-road-edges.py)")
    ap.add_argument("--no-limits", action="store_true", help="the corridor is +-4 m about the path instead of the track's own boundary lines")
    ap.add_argument("--use", type=float, default=1.0, help="share of the model's peak lateral capacity the speed reference may use")
    ap.add_argument("--grip", type=float, nargs="+", default=None, help="the plant's grip scales (default by mode)")
    ap.add_argument("--delay", type=float, nargs="+", default=None, help="extra actuator delay in the plant, s (default by mode)")
    ap.add_argument("--model-grips", type=float, nargs="+", default=[0.75, 0.6], help="grip scales the controller evaluates every candidate under")
    ap.add_argument("--section", type=float, nargs=2, default=None, metavar=("FROM", "LENGTH"), help="metres of path to drive")
    ap.add_argument("--known-delay", action="store_true", help="tell the controller the plant's extra delay (default: it does not know)")
    ap.add_argument("--w", nargs="*", default=[], metavar="NAME=VALUE", help="cost weights of the controller to change (controller.py)")
    ap.add_argument("--lead", type=float, default=300.0, help="metres driven before a section starts, not judged (the whole lap has none)")
    ap.add_argument("--iterations", type=int, default=1, help="sampling rounds per solve")
    ap.add_argument("--k", type=int, default=96, help="candidates per round")
    ap.add_argument("--elite", type=int, default=24)
    ap.add_argument("--sigma", type=float, nargs=2, default=[0.1, 0.25], help="spread of the sampled steering and pedal knots")
    ap.add_argument("--horizon", type=float, default=1.5)
    ap.add_argument("--dt", type=float, default=0.06, help="prediction step, s")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--save-trace", help="write the first run's trace (t, s, u, planned speed, offset, steer, pedal, rear slip, beta, yaw rate per solve) to this .npy file")
    ap.add_argument("--trace", type=float, default=0.0, help="print the run every this many seconds (0: off)")
    args = ap.parse_args()
    args.w = [(a.split("=")[0], float(a.split("=")[1])) for a in args.w]
    p = json.loads(Path(args.model).read_text())
    car = cargears.load("gt/maserati_mc12")
    path = build_path(args, p, car)
    lap = (0.0, path.length - 80.0)
    section = tuple(args.section) if args.section else (2450.0, 700.0)         # the 2624 m corner and the chicane
    if args.grip or args.delay:
        runs = [(g, d, tuple(args.section) if args.section else lap) for g in (args.grip or [0.90]) for d in (args.delay or [0.0])]
    elif args.mode == "quick":
        runs = [(0.90, 0.0, section)]
    elif args.mode == "normal":
        runs = [(0.90, 0.0, lap), (0.90, 0.06, section), (1.05, 0.0, section)]
    else:
        runs = [(g, d, lap) for g in (1.0, 0.9, 0.85, 1.05) for d in (0.0, 0.06)]
    t0 = time.time()
    print("path: %.0f m, corridor +-%.1f m about it; controller: %d candidates, horizon %.1f s, period %.0f ms, evaluated at grips %s; seed %d"
          % (path.length, HALF_WIDTH, args.k, args.horizon, 1000 * PERIOD, args.model_grips, args.seed))
    failed = 0
    for grip, delay, (start, length) in runs:
        r = run(p, car, path, start, length, grip, delay, args, lead=0.0 if length > 3000.0 else args.lead)
        ms = r["solve_ms"]
        if args.save_trace:
            np.save(args.save_trace, np.array(r["trace"]))
        if args.trace:
            print("   t      s     u  planned   off   steer pedal  rear  beta   yaw")
            last = -1e9
            for row in r["trace"]:
                if row[0] - last >= args.trace:
                    last = row[0]
                    print("  %5.1f %6.0f %5.1f %5.1f  %5.2f  %5.2f %5.2f  %5.1f %5.1f %5.2f" % row)
        if r["outs"]:
            print("  beyond the track limits by more than a metre (metres into the section, planned speed, speed, offset right, room right, room left): %s" % r["outs"][:12])
        ok = (not r["spin"]) and r["off_time"] == 0.0 and r["metres"] >= length
        failed += not ok
        print("grip %.2f delay +%2.0f ms, %4.0f-%4.0f m: %s  %.0f m in %.1f s (%.1f m/s, %.2f of planned), furthest from the line %.2f m, outside the track limits %.1f s (outside the guide corridor %.1f s), "
              "rear slip up to %.1f deg; steering rate %.2f per s; solve median %.0f ms, 99th %.0f ms, max %.0f ms"
              % (grip, 1000 * delay, start, start + length, "CLEAN " if ok else ("SPIN  " if r["spin"] else "OUT   "), r["metres"], r["time"],
                 r["mean_speed"], r["speed_ratio"], r["off_max"], r["off_time"], r["guide_time"], r["slip_max"], r["rate"], np.median(ms), np.percentile(ms, 99), ms.max()))
    print("mode %s, %.0f s: %d runs, %d not clean" % (args.mode, time.time() - t0, len(runs), failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
