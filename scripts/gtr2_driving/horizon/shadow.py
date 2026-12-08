r"""Shadow mode of the `horizon` controller (step 6 of docs/third-model-plan.md): while `designed` drives, a second process runs the
predictive controller on the same telemetry and logs what it would have commanded beside what the driver did. Nothing it computes reaches
the car. The driver streams a small binary state packet down a pipe every 40 ms (a pack and a write, microseconds) and never waits for
the answer; the worker process (`shadow_worker.py`) solves and writes its own log, so the driver's loop period does not depend on the solve.
Standard library only on the driver's side; the worker needs numpy.
"""
import os
import struct
import subprocess
import sys
import threading
import time
from pathlib import Path

FIELDS = ("wall", "t", "X", "Y", "psi", "u", "w", "r", "pos_steer", "pos_duty", "pos_brake", "cmd_steer", "cmd_pedal", "lap", "gear", "scale")
PACK = struct.Struct("<%dd" % len(FIELDS))
KNOTS = 6
REPLY = struct.Struct("<ddd%dd%dd" % (KNOTS, KNOTS))          # state time, solve ms, distance from the path, steering knots, pedal knots
KNOT_DT = 0.3                                                   # seconds between knots (1.5 s over 6 knots, controller.py)
WORKER = Path(__file__).resolve().parent / "shadow_worker.py"


def packet(t, tel, shared):
    """one state packet from the driver's telemetry dict and shared command dict (axes as the game gives them: local x to the left, z
    backwards; the controller's frame has X to the right and Y ahead, heading clockwise)."""
    import math
    pos = shared.get("pos") or (0.0, 0.0, 0.0)
    vx, _, vz = tel["vel"]
    return PACK.pack(time.time(), t, -tel["pos"][0], -tel["pos"][2], math.radians(tel["yaw"]), max(-vz, 1.0), -vx, tel["rot"][1], pos[0], pos[1],
                     pos[2], shared["steer"], shared["duty"] - shared["brake"], float(tel["lap"]), float(tel["gear"]), shared.get("scale", 1.0))


def unpack(data):
    return dict(zip(FIELDS, PACK.unpack(data)))


def state(p):
    """the controller's state from a decoded packet."""
    return {"t": p["t"], "X": p["X"], "Y": p["Y"], "psi": p["psi"], "u": p["u"], "w": p["w"], "r": p["r"],
            "rack": (p["pos_steer"] / max(p["scale"], 0.05) if p["scale"] else p["pos_steer"], 0.0, p["pos_duty"], 0.0, p["pos_brake"], 0.0), "steer_goal": p["cmd_steer"], "pedal_goal": p["cmd_pedal"]}


def load_memory(path, length):
    """-> the (pedal, speed) memory kept in `path`, or None: missing, unreadable or of another path."""
    import numpy as np
    try:
        with np.load(path) as d:
            return d["mem"].copy() if abs(float(d["length"]) - length) < 1.0 else None
    except (OSError, KeyError, ValueError):
        return None


def save_memory(path, mem, length):
    import numpy as np
    tmp = str(path) + ".tmp.npz"
    np.savez(tmp, mem=mem, length=length)
    os.replace(tmp, path)


class Shadow:
    def __init__(self, model, path_file, car_key, out_csv, period=0.04, python=None, feed_every=None, grips=None, workers=1, predict_every=1, dt=None, horizon=None, numba=True, predict_pedal=False, anchor_pedal=0, learn_file=None, trial_file=None, slip_cap=None, samples=None, settle=None):
        """period: the controller's solve period (its warm start moves on by this much per solve until it has measured the real one); feed_every: the
        least time between packets; workers: solver processes fed in turn (each solve takes longer than a 100 Hz period, so several run staggered and the
        driver steers by the freshest answer); predict_every: a worker logs its predicted slip every this many solves (the extra rollout costs 4.8 ms)."""
        self.period, self.last, self.sent, self.dead = period if feed_every is None else feed_every, -1e9, 0, False
        self.procs = []
        out_csv = Path(out_csv)
        for k in range(max(1, workers)):
            out = out_csv if k == 0 else out_csv.with_name("%s_w%d%s" % (out_csv.stem, k, out_csv.suffix))
            self.procs.append(subprocess.Popen([python or sys.executable, "-I", str(WORKER), "--model", str(model), "--path", str(path_file), "--car", car_key,
                                                "--out", str(out), "--period", str(period * max(1, workers)), "--predict-every", str(predict_every)]
                                               + ([] if numba else ["--no-numba"]) + (["--predict-pedal"] if predict_pedal else []) + (["--learn-file", str(learn_file)] if learn_file else []) + (["--trial-file", str(trial_file)] if trial_file else []) + (["--anchor-pedal", str(anchor_pedal)] if anchor_pedal else []) + (["--slip-cap", str(slip_cap)] if slip_cap else []) + (["--samples", str(samples)] if samples else []) + (["--settle", str(settle)] if settle else []) + (["--dt", str(dt)] if dt else []) + (["--horizon", str(horizon)] if horizon else [])
                                               + (["--grips"] + [str(g) for g in grips] if grips else []), stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=0))
        self.proc = self.procs[0]
        self.knot_dt = (horizon or 1.5) / (KNOTS - 1)           # seconds between the plan's knots
        self.plan = None            # the freshest answer: (time of the state, solve ms, distance from the path, steering knots, pedal knots)
        self.answers = 0
        for pr in self.procs:
            threading.Thread(target=self._read, args=(pr,), daemon=True).start()

    def _read(self, proc):
        """a worker's answers; read always, so the pipe never fills, whether or not anything steers by them. The plan kept is the one made from the newest state."""
        while True:
            data = b""
            while len(data) < REPLY.size:
                chunk = proc.stdout.read(REPLY.size - len(data))
                if not chunk:
                    return
                data += chunk
            v = REPLY.unpack(data)
            if self.plan is None or v[0] > self.plan[0]:
                self.plan = (v[0], v[1], v[2], v[3:3 + KNOTS], v[3 + KNOTS:])
            self.answers += 1

    def steer_at(self, now, max_age=0.15):
        """the planned steering goal (the driver's units) at wall time `now`, or None when there is no answer or it is older than `max_age`;
        -> (goal, age, distance from the path, pedal goal: throttle positive, brake negative)"""
        p = self.plan
        if p is None:
            return None
        age = now - p[0]
        if age > max_age or age < -0.01:
            return None
        x = max(age, 0.0) / self.knot_dt
        i = min(int(x), KNOTS - 2)
        f = min(x - i, 1.0)
        return p[3][i] * (1.0 - f) + p[3][i + 1] * f, age, p[2], p[4][i] * (1.0 - f) + p[4][i + 1] * f

    def feed(self, t, tel, shared):
        if self.dead or t - self.last < 0.85 * self.period:         # a little under the period, so the jitter of a loop paced at the same rate does not skip every other packet
            return
        self.last = t
        try:
            self.procs[self.sent % len(self.procs)].stdin.write(packet(t, tel, shared))
            self.sent += 1
        except (OSError, ValueError) as e:       # a worker that died never stops a drive
            self.dead = True
            print("shadow worker stopped after %d packets (%s: %s)" % (self.sent, type(e).__name__, e), flush=True)

    def close(self):
        for pr in self.procs:
            try:
                pr.stdin.close()
            except (OSError, ValueError):
                pass
        for pr in self.procs:
            try:
                pr.wait(timeout=15)
            except subprocess.TimeoutExpired:
                pr.kill()
                print("shadow worker killed after 15 s", flush=True)
