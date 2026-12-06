r"""Shadow mode of the `horizon` controller (step 6 of docs/third-model-plan.md): while `designed` drives, a second process runs the
predictive controller on the same telemetry and logs what it would have commanded beside what the driver did. Nothing it computes reaches
the car. The driver streams a small binary state packet down a pipe every 40 ms (a pack and a write, microseconds) and never waits for
the answer; the worker process (`shadow_worker.py`) solves and writes its own log, so the driver's loop period does not depend on the solve.
Standard library only on the driver's side; the worker needs numpy.
"""
import struct
import subprocess
import sys
import time
from pathlib import Path

FIELDS = ("wall", "t", "X", "Y", "psi", "u", "w", "r", "pos_steer", "pos_duty", "pos_brake", "cmd_steer", "cmd_pedal", "lap", "gear")
PACK = struct.Struct("<%dd" % len(FIELDS))
WORKER = Path(__file__).resolve().parent / "shadow_worker.py"


def packet(t, tel, shared):
    """one state packet from the driver's telemetry dict and shared command dict (axes as the game gives them: local x to the left, z
    backwards; the controller's frame has X to the right and Y ahead, heading clockwise)."""
    import math
    pos = shared.get("pos") or (0.0, 0.0, 0.0)
    vx, _, vz = tel["vel"]
    return PACK.pack(time.time(), t, -tel["pos"][0], -tel["pos"][2], math.radians(tel["yaw"]), max(-vz, 1.0), -vx, tel["rot"][1], pos[0], pos[1],
                     pos[2], shared["steer"], shared["duty"] - shared["brake"], float(tel["lap"]), float(tel["gear"]))


def unpack(data):
    return dict(zip(FIELDS, PACK.unpack(data)))


def state(p):
    """the controller's state from a decoded packet."""
    return {"X": p["X"], "Y": p["Y"], "psi": p["psi"], "u": p["u"], "w": p["w"], "r": p["r"],
            "rack": (p["pos_steer"], 0.0, p["pos_duty"], 0.0, p["pos_brake"], 0.0), "steer_goal": p["cmd_steer"], "pedal_goal": p["cmd_pedal"]}


class Shadow:
    def __init__(self, model, path_file, car_key, out_csv, period=0.04, python=None, feed_every=None):
        """period: the controller's solve period (its warm start moves on by this much per solve); feed_every: the least time between packets."""
        self.period, self.last, self.sent, self.dead = period if feed_every is None else feed_every, -1e9, 0, False
        self.proc = subprocess.Popen([python or sys.executable, "-I", str(WORKER), "--model", str(model), "--path", str(path_file), "--car", car_key,
                                      "--out", str(out_csv), "--period", str(period)], stdin=subprocess.PIPE, bufsize=0)

    def feed(self, t, tel, shared):
        if self.dead or t - self.last < self.period:
            return
        self.last = t
        try:
            self.proc.stdin.write(packet(t, tel, shared))
            self.sent += 1
        except (OSError, ValueError) as e:       # a worker that died never stops a drive
            self.dead = True
            print("shadow worker stopped after %d packets (%s: %s)" % (self.sent, type(e).__name__, e), flush=True)

    def close(self):
        try:
            self.proc.stdin.close()
        except (OSError, ValueError):
            pass
        try:
            self.proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            print("shadow worker killed after 15 s", flush=True)
