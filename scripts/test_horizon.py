r"""Offline checks of the `horizon` model code: the input models match the driver's recorded behaviour, the vectorised rack matches the
scalar one, and the car model has the right signs. No game, no logs. Needs numpy (pinned). Quick mode only (under a second); every
check runs in every mode, nothing is random.

Usage:  scripts\.venv\Scripts\python.exe -I scripts\test_horizon.py [--mode quick|normal|full]
"""
import argparse
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent / "gtr2_driving"))
from horizon import model as hm  # noqa: E402
from inputs import Follower, RackModel  # noqa: E402

# outputs of the classes as they stood inside gtr2-drive-lap.py before the move to inputs.py, 100 Hz, at these steps
AT = (4, 10, 30, 59, 75, 100, 139, 150, 180, 219)
GOLDEN = {"steer": [0.0, 0.126691111, 0.569763761, 0.78941896, 0.433863405, -0.121692151, -0.916873309, -0.678348875, -0.011682208, 0.302718923],
          "brake": [0.0, 0.252901147, 0.75955728, 0.796098547, 0.166382285, 0.006540495, 0.003706336, 0.184309826, 0.30149609, 0.306290213],
          "hand": [0.0, 0.042, 0.57, 0.8, 0.53, -0.22, -1.0, -0.868, 0.02, 0.31]}


def goal(i):
    return 0.0 if i < 5 else (0.8 if i < 60 else (-1.0 if i < 140 else (0.3 if i < 170 else 0.31)))


def check_inputs():
    models = {"steer": RackModel(1000 / 450, 1.0, 1.0, 1.5, 14.0), "brake": RackModel(5.0, 1.2, 1.0, 1.5, 18.0, 0.0, 1.0),
              "hand": Follower(3.0, 20.0, -1.0, 1.0)}
    for name, m in models.items():
        out = [m.step(goal(i), 0.01) for i in range(220)]
        assert np.allclose([out[k] for k in AT], GOLDEN[name], atol=1e-8), name


def check_vector_rack():
    for key, spec in hm.RACK.items():
        vmax, inertia, friction, stiction, wn, lo, hi = spec
        goals = np.array([[goal(i) for i in range(220)], [-0.5 * goal(i) for i in range(220)]])
        fast = hm.rack(goals, spec, 0.01)
        for row in range(2):
            m = RackModel(vmax, inertia, friction, stiction, wn, lo, hi)
            m.x = min(max(goals[row, 0], lo), hi)
            slow = [m.step(g, 0.01) for g in goals[row]]
            assert np.allclose(fast[row], slow, atol=1e-12), key


CAR = {"gears": [12.0, 9.0, 7.0, 6.0, 5.0, 4.3], "curve": [(2000.0, 400.0), (6000.0, 650.0), (7500.0, 550.0)], "limit": 7600.0}
TYRE = {"B": 11.0, "C": 1.5, "D": 1.5, "E": 0.0, "ks": 0.2}
P = {"front": TYRE, "rear": TYRE, "kb_f": 0.03, "kb_r": 0.03, "kd_r": 0.08, "iz_scale": 1.0, "gain": [0.2, 0.12, 0.09, 0.07, 0.05, 0.04, 0.05],
     "load_f": [5300.0, 1.0, -160.0], "load_r": [7200.0, 1.5, 130.0], "long": [-0.3, -1.0, 0.9, -0.02, -12.0, -1.0, 0.0],
     "drive_cap": 9.0, "steer_delay": 0.0, "pedal_delay": 0.0}


def run(cmd, duty=0.3, brake=0.0, u=40.0, seconds=1.5):
    n = int(seconds / hm.DT)
    flat = lambda v: np.full((1, n), float(v))
    return hm.rollout(P, CAR, np.array([u]), np.zeros(1), np.zeros(1), flat(cmd), flat(duty), flat(brake), flat(4), 0)


def check_signs():
    straight, right, left, braking = run(0.0), run(0.3), run(-0.3), run(0.0, 0.0, 0.8)
    assert abs(straight["y"][0, -1]) < 1e-9 and abs(straight["r"][0, -1]) < 1e-9
    assert right["r"][0, -1] > 0.1 and right["y"][0, -1] > 1.0, "positive command turns right"
    assert right["w"][0, -1] < 0.0, "at speed the nose points inside the turn: velocity left of the heading"
    assert np.allclose(left["y"], -right["y"]) and np.allclose(left["r"], -right["r"])
    assert braking["u"][0, -1] < 30.0 < 40.0 < run(0.0, 1.0)["u"][0, -1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=("quick", "normal", "full"), default="normal")
    args = ap.parse_args()
    t0, failed = time.time(), 0
    for check in (check_inputs, check_vector_rack, check_signs):
        try:
            check()
            print("ok    %s" % check.__name__)
        except AssertionError as e:
            failed += 1
            print("FAIL  %s %s" % (check.__name__, e))
    print("mode %s, %.1f s: 3 checks, %d failed; nothing skipped" % (args.mode, time.time() - t0, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
