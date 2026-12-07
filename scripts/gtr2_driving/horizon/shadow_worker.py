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
    ap.add_argument("--hold-pedal", action="store_true", help="plan the steering with the driver's current pedal held over the horizon (steering-only control)")
    ap.add_argument("--predict-pedal", action="store_true", help="plan the steering with the pedal the driver is expected to use: the last pass over the same place (steering-only control)")
    ap.add_argument("--anchor-pedal", type=int, default=0, metavar="LAP", help="pedals too: remember the pedal until this many laps after the first packet's, then search around it")
    ap.add_argument("--anchor-move", action="store_true", help="--anchor-pedal: after a lap faster than the reference's, that lap's pedals become the reference")
    args = ap.parse_args()
    p = json.loads(Path(args.model).read_text())
    path = load_path(args.path)
    ctl = Controller(p, cargears.load(args.car), path, period=args.period, use_numba=not args.no_numba, hold_pedal=args.hold_pedal, predict_pedal=args.predict_pedal, anchor_pedal=args.anchor_pedal > 0, **({"grips": tuple(args.grips)} if args.grips else {}), **({"dt": args.dt} if args.dt else {}), **({"horizon": args.horizon} if args.horizon else {}))
    print("shadow worker: %s rollout%s" % ("compiled (numba)" if ctl.use_numba else "numpy", "" if ctl.use_numba or args.no_numba else " - numba is NOT available, so this is the slow fallback (docs/setup-and-config.md, VC++ runtime)"), file=sys.stderr, flush=True)
    warm = dict(zip(shadow.FIELDS, [0.0] * 2 + [float(path.X[0]), float(path.Y[0]), float(path.psi[0]), 30.0] + [0.0] * (len(shadow.FIELDS) - 6)))      # one solve to load everything
    ctl.solve(shadow.state(warm))
    ctl.solve_ms.clear()
    ctl.idx = None
    ctl.mean[:] = 0.0
    ctl.mean[1] = 0.4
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
        if args.anchor_pedal > 0:
            first_lap = pk["lap"] if n == 0 else first_lap
            ctl.mem_record = pk["lap"] - first_lap < args.anchor_pedal
            if args.anchor_move:
                if n == 0:
                    lap_now, lap_t0, best, trace, moves, strayed = pk["lap"], None, float("inf"), [], 0, False
                if pk["lap"] != lap_now:      # a lap ended: a faster one becomes the reference (an off-track ends the session, so laps seen here are clean)
                    took = pk["t"] - lap_t0 if lap_t0 is not None else float("inf")
                    if lap_now - first_lap >= 1 and 60.0 < took < best and not strayed and moves < 2:      # two moves at most: the reference stays near the driver's braking
                        if lap_now - first_lap >= args.anchor_pedal:
                            ctl.set_reference(trace)
                            moves += 1
                        best = took
                        print("anchor: lap %d (%.2f s) is the reference" % (lap_now - first_lap, took), file=sys.stderr, flush=True)
                    lap_now, lap_t0, trace, strayed = pk["lap"], pk["t"], [], False
                trace.append((st["X"], st["Y"], st["pedal_goal"], st["u"]))
        steer, pedal = ctl.solve(st)
        if args.anchor_move and st["u"] > 12.0:      # a lap on which the driver would have had to take over does not become the reference
            away = abs(float(path.locate(np.array([st["X"]]), np.array([st["Y"]]), np.array([ctl.idx]))[1][0]))
            strayed = strayed or away > 4.0 or abs(np.degrees(np.arctan2(st["w"], st["u"]))) > 10.0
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
    ms = np.array(ctl.solve_ms) if ctl.solve_ms else np.zeros(1)
    lat = np.array(lat) if lat else np.zeros(1)
    print("shadow: %d solves, %d states dropped (a newer one had arrived); solve median %.1f ms, 99th %.1f ms, max %.1f ms; packet to answer median %.1f ms, 99th %.1f ms, max %.1f ms; log %s"
          % (n, box["dropped"], np.median(ms), np.percentile(ms, 99), ms.max(), np.median(lat), np.percentile(lat, 99), lat.max(), args.out), file=sys.stderr, flush=True)


if __name__ == "__main__":
    main()
