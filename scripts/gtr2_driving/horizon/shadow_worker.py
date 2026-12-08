r"""The worker process of shadow mode (docs/third-model-plan.md, step 6): reads state packets from standard input, solves the predictive
controller for each, writes one flushed log row per solve, prints a summary at the end of the stream. Started by `horizon/shadow.py`; can
be run by hand with a recorded stream (`gtr2-shadow-replay.py --pipe`). Needs numpy.
"""
import argparse
import json
import sys
import threading
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cargears  # noqa: E402
from horizon import shadow  # noqa: E402
from horizon.controller import Controller, Path as TrackPath  # noqa: E402

HEAD = "wall,t,lap,s,speed,plan,off,driver_steer,driver_pedal,prop_steer,prop_pedal,solve_ms,latency_ms,gear,pred_ar_03,pred_ar_06,pred_ar_max_deg,pred_u_06"


def load_path(file, half_width=4.0):
    d = np.load(file)
    room = (d["room_l"], d["room_r"]) if "room_l" in d.files else (None, None)
    return TrackPath(d["s"], d["x"], d["z"], d["kappa"], d["v"], half_width, *room)


def read_exact(f, n):
    buf = b""
    while len(buf) < n:
        chunk = f.read(n - len(buf))
        if not chunk:
            return None
        buf += chunk
    return buf


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--path", required=True)
    ap.add_argument("--car", default="gt/maserati_mc12")
    ap.add_argument("--out", required=True)
    ap.add_argument("--period", type=float, default=0.04)
    ap.add_argument("--grips", type=float, nargs="+", default=None, help="the grip scales every candidate is evaluated under (default: the controller's)")
    ap.add_argument("--dt", type=float, default=None, help="the controller's prediction step, s (default 0.06)")
    ap.add_argument("--horizon", type=float, default=None, help="the controller's look-ahead, s (default 1.5)")
    ap.add_argument("--predict-every", type=int, default=1, help="log the predicted slip every this many solves (the extra rollout costs about 5 ms)")
    ap.add_argument("--no-numba", action="store_true", help="use the numpy rollout, not the compiled one (reference and A/B runs only; compiled is the default)")
    ap.add_argument("--slip-cap", type=float, default=None, help="the tyre slip angle, degrees, above which the controller's plans cost extra (default 7)")
    ap.add_argument("--samples", type=int, default=None, help="candidate plans per solve, the best quarter averaged (default 96)")
    ap.add_argument("--settle", type=float, default=None, help="share of the new samples taken into the plan per solve, the rest is the last plan (default 1)")
    ap.add_argument("--learn-file", default=None, help="learning session: the remembered pedals are written here at the end")
    ap.add_argument("--trial-file", default=None, help="trial session: the remembered pedals are read from here and not changed")
    ap.add_argument("--predict-pedal", action="store_true", help="plan the steering with the pedal the driver is expected to use: the last pass over the same place (steering-only control)")
    ap.add_argument("--anchor-pedal", type=int, default=0, metavar="LAP", help="pedals too: remember the pedal until this many laps after the first packet's, then search around it")
    args = ap.parse_args()
    p = json.loads(Path(args.model).read_text())
    path = load_path(args.path)
    ctl = Controller(p, cargears.load(args.car), path, period=args.period, use_numba=not args.no_numba, predict_pedal=args.predict_pedal, anchor_pedal=args.anchor_pedal > 0, **({"grips": tuple(args.grips)} if args.grips else {}), **({"slip_cap": np.radians(args.slip_cap)} if args.slip_cap else {}), **({"k": args.samples, "elite": args.samples // 4} if args.samples else {}), **({"settle": args.settle} if args.settle else {}), **({"dt": args.dt} if args.dt else {}), **({"horizon": args.horizon} if args.horizon else {}))
    print("shadow worker: %s rollout%s" % ("compiled (numba)" if ctl.use_numba else "numpy", "" if ctl.use_numba or args.no_numba else " - numba is NOT available, so this is the slow fallback (docs/setup-and-config.md, VC++ runtime)"), file=sys.stderr, flush=True)
    warm = dict(zip(shadow.FIELDS, [0.0] * 2 + [float(path.X[0]), float(path.Y[0]), float(path.psi[0]), 30.0] + [0.0] * (len(shadow.FIELDS) - 6)))      # one solve to load everything
    ctl.solve(shadow.state(warm))
    ctl.solve_ms.clear()
    ctl.idx = None
    ctl.mean[:] = 0.0
    ctl.mean[1] = 0.4
    ctl.pedal_mem, ctl._mem_bin = None, None      # nothing from the warm-up solve
    kept = shadow.load_memory(args.trial_file, path.length) if args.trial_file else None
    if kept is not None:
        ctl.pedal_mem = kept
        print("shadow worker: pedals of the learning session loaded", file=sys.stderr, flush=True)
    first_lap = None
    best, lap_now, lap_t = None, None, 0.0      # --learn-file: (seconds, memory) of the fastest flying lap
    out = open(args.out, "w", encoding="utf-8", newline="\n")
    out.write(HEAD + "\n")
    last_flush, n = 0.0, 0
    lat = []
    stream = sys.stdin.buffer
    box = {"data": None, "eof": False, "dropped": 0}
    cv = threading.Condition()

    def reader():
        """always the newest state: a packet that arrives while a solve is running replaces an older one that was not taken (a queue would only add latency)."""
        while True:
            d = read_exact(stream, shadow.PACK.size)
            with cv:
                if d is None:
                    box["eof"] = True
                else:
                    if box["data"] is not None:
                        box["dropped"] += 1
                    box["data"] = d
                cv.notify()
            if d is None:
                return
    threading.Thread(target=reader, daemon=True).start()
    nan = float("nan")
    while True:
        with cv:
            while box["data"] is None and not box["eof"]:
                cv.wait()
            data, box["data"] = box["data"], None
        if data is None:
            break
        pk = shadow.unpack(data)
        st = shadow.state(pk)
        first_lap = pk["lap"] if first_lap is None else first_lap
        if pk["lap"] != lap_now:
            if args.learn_file and lap_now is not None and lap_now > first_lap and ctl.pedal_mem is not None and (best is None or pk["t"] - lap_t < best[0]):
                best = (pk["t"] - lap_t, ctl.pedal_mem.copy())
            lap_now, lap_t = pk["lap"], pk["t"]
        if args.anchor_pedal > 0:
            ctl.mem_record = pk["lap"] - first_lap < args.anchor_pedal
        if kept is not None:      # a trial only reads the memory
            ctl.mem_record = False
        steer, pedal = ctl.solve(st)
        if n % max(1, args.predict_every) == 0:
            pr = ctl.predict(st)
            k3, k6 = min(int(round(0.3 / ctl.dt)), len(pr) - 1), min(int(round(0.6 / ctl.dt)), len(pr) - 1)
            pred = (np.degrees(pr[k3, 6]), np.degrees(pr[k6, 6]), np.degrees(np.abs(pr[:, 6]).max()), pr[k6, 3])
        else:
            pred = (nan, nan, nan, nan)
        done = time.time()
        idx, off, _, sp = path.locate(np.array([st["X"]]), np.array([st["Y"]]), np.array([ctl.idx]))
        lat.append(1000.0 * (done - pk["wall"]))
        out.write("%.3f,%.3f,%d,%.1f,%.2f,%.2f,%.2f,%.4f,%.4f,%.4f,%.4f,%.2f,%.1f,%d,%.2f,%.2f,%.2f,%.2f\n" % (
            pk["wall"], pk["t"], pk["lap"], float(sp[0]) % path.length, st["u"], float(path.v_at(sp[0])), float(off[0]), pk["cmd_steer"], pk["cmd_pedal"],
            steer, pedal, ctl.solve_ms[-1], lat[-1], pk["gear"], *pred))
        try:
            sys.stdout.buffer.write(shadow.REPLY.pack(pk["wall"], ctl.solve_ms[-1], float(off[0]), *[float(v) for v in ctl.plan[0]], *[float(v) for v in ctl.plan[1]]))
            sys.stdout.buffer.flush()
        except (OSError, ValueError):
            pass
        n += 1
        if done - last_flush >= 1.0:
            out.flush()
            last_flush = done
    out.close()
    if args.learn_file and best is not None and np.isfinite(best[1][0]).mean() > 0.9:      # most of a lap
        shadow.save_memory(args.learn_file, best[1], path.length)
        print("shadow worker: pedals of the fastest lap (%.1f s) kept for the trial" % best[0], file=sys.stderr, flush=True)
    ms = np.array(ctl.solve_ms) if ctl.solve_ms else np.zeros(1)
    lat = np.array(lat) if lat else np.zeros(1)
    print("shadow: %d solves, %d states dropped (a newer one had arrived); solve median %.1f ms, 99th %.1f ms, max %.1f ms; packet to answer median %.1f ms, 99th %.1f ms, max %.1f ms; log %s"
          % (n, box["dropped"], np.median(ms), np.percentile(ms, 99), ms.max(), np.median(lat), np.percentile(lat, 99), lat.max(), args.out), file=sys.stderr, flush=True)


if __name__ == "__main__":
    main()
