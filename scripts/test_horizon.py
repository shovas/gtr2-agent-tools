r"""Offline checks of the `horizon` model code: the input models match the driver's recorded behaviour, the vectorised rack matches the
scalar one, and the car model has the right signs. No game, no logs. Needs numpy (pinned). Quick mode only (a few seconds); every
check runs in every mode, nothing is random (fixed seeds).

Usage:  scripts\.venv\Scripts\python.exe -I scripts\test_horizon.py [--mode quick|normal|full]
"""
import argparse
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent / "gtr2_driving"))
import horizon  # noqa: E402
from horizon import controller, fulllog, grip, planner, plant, provoke, shadow  # noqa: E402
from horizon import model as hm  # noqa: E402
from inputs import Follower, RackModel  # noqa: E402

# outputs of the classes as they stood inside gtr2-drive-lap.py before the move to inputs.py, 100 Hz, at these steps
AT = (4, 10, 30, 59, 75, 100, 139, 150, 180, 219)
GOLDEN = {"steer": [0.0, 0.126691111, 0.569763761, 0.78941896, 0.433863405, -0.121692151, -0.916873309, -0.678348875, -0.011682208, 0.302718923],
          "brake": [0.0, 0.252901147, 0.75955728, 0.796098547, 0.166382285, 0.006540495, 0.003706336, 0.184309826, 0.30149609, 0.306290213],
          "hand": [0.0, 0.042, 0.57, 0.8, 0.53, -0.22, -1.0, -0.868, 0.02, 0.31]}


def goal(i):
    return 0.0 if i < 5 else (0.8 if i < 60 else (-1.0 if i < 140 else (0.3 if i < 170 else 0.31)))


def check_pedal_memory():
    """the foreseen pedal: braking remembered from the last pass shows up ahead of the place, also after two solves in the same 2 m."""
    import numpy as np
    from horizon import controller
    c = controller.Controller.__new__(controller.Controller)
    c.path = type("P", (), {"length": 1000.0})()
    c.horizon, c.knots, c.pedal_mem, c._mem_bin = 1.5, 6, None, None
    for s in np.arange(0.0, 400.0, 0.7):
        c._expected_pedal(float(s), 50.0, -0.8 if 130 < s < 200 else 1.0)
    got = c._expected_pedal(100.0, 50.0, 1.0)
    assert got[0] > 0.9 and got.min() < -0.6, got


def check_event_memory():
    """the pedal memory carried from a learning to a trial session: read back however old, and not of another track."""
    import os
    import tempfile
    import numpy as np
    from horizon import shadow
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, "m.npz")
        shadow.save_memory(f, np.ones((2, 10)), 20.0)
        assert (shadow.load_memory(f, 20.0) == 1.0).all()
        os.utime(f, (0, 0))
        assert shadow.load_memory(f, 20.0) is not None and shadow.load_memory(f, 50.0) is None and shadow.load_memory(f + "x", 20.0) is None


def check_section_choice():
    """each section goes to the steering that was faster there; a section timed under one only goes to horizon."""
    from horizon.choose import SectionChooser
    c, now = SectionChooser(), 0.0
    for lap, by in ((0, False), (1, False), (2, True), (3, True), (4, True)):
        for k in range(2000):
            dist = k * 0.5
            slow = (dist < 250) == by      # horizon slower in the first section, faster elsewhere
            now += 0.012 if slow else 0.010
            c.update(dist, now, by)
    assert not c.use_horizon(300.0 - 250.0) and c.use_horizon(300.0) and c.use_horizon(4000.0), c.summary()
    import os, tempfile
    f = os.path.join(tempfile.mkdtemp(), "t.json")
    c.save(f)
    d = SectionChooser()
    d.load(f)
    assert d.times == c.times and d.slides == c.slides
    c.times = {(1, True): [6.35] * 3, (1, False): [6.22], (2, True): [7.7] * 3, (2, False): [7.3], (3, True): [8.9], (3, False): [8.6]}
    assert c.use_horizon(300.0) and not c.use_horizon(600.0)
    assert c.use_horizon(800.0), "one slow pass of horizon does not take a section from it"
    c.times = {(1, True): [6.30] * 3, (1, False): [6.35], (2, True): [7.0] * 3, (2, False): [7.3]}
    c.slides = {(1, True): [3, 1], (1, False): [2, 0], (2, True): [3, 3], (2, False): [2, 0]}
    assert not c.use_horizon(300.0) and c.use_horizon(600.0), "a slide loses a tie, not a clear gain"
    e = SectionChooser()
    for k in range(1200):
        e.update(k * 0.5, k * 0.01, True, slid=k == 700)
    assert e.slides == {(0, True): [1, 0], (1, True): [1, 1]}, e.slides


class Skip(Exception):
    """a check that cannot run on this machine (reported, not a failure)."""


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


def check_delegate():
    from argparse import Namespace
    a = Namespace(follower="horizon", full_log=False, steer_gain=20.0)
    assert horizon.delegate(a) and vars(a) == {"follower": "designed", "full_log": True, "steer_gain": 20.0}
    for name in ("designed", "pursuit"):
        a = Namespace(follower=name, full_log=False, steer_gain=20.0)
        assert not horizon.delegate(a) and vars(a) == {"follower": name, "full_log": False, "steer_gain": 20.0}


def check_full_log():
    wheel = {"rot": -100.0, "defl": 0.01, "ride": 0.05, "load": 4000.0, "lat": -1000.0, "grip": 0.5, "temps": (350.0, 351.0, 352.0)}
    tel = {"game_dt": 0.011, "lap": 1, "pos": (1.0, 2.0, 3.0), "vel": (0.5, 0.0, -40.0), "accel": (1.0, 0.0, -2.0), "yaw": 12.0,
           "rot": (0.0, 0.2, 0.0), "rotacc": (0.0, 0.0, 0.0), "speed_field": 40.0, "gear": 4, "rpm": 6000.0, "inputs": (1.0, 0.0, 0.1, 0.0),
           "arm": 3.0, "wheels": [wheel] * 4, "surfaces": ["ROAD,CONC"] * 4}
    row = fulllog.format_row(1.0, tel, {"steer": 0.1, "duty": 1.0, "brake": 0.0}).split(",")
    assert len(row) == len(fulllog.COLUMNS), (len(row), len(fulllog.COLUMNS))
    assert row[fulllog.COLUMNS.index("vz")] == "-40.0000" and row[fulllog.COLUMNS.index("surface_rr")] == "ROAD;CONC"


def check_provoke():
    p = provoke.Provoker(2600.0, 2690.0, "power", [0.6, 1.0], abort_deg=18.0)
    go = lambda lap, dist, beta=2.0, yaw=40.0, speed=18.0, impacts=0: p.update(lap, dist, speed, yaw, beta, impacts, 0.3, 0.1)
    same = (0.3, 0.1)
    assert go(0, 2620) == same, "never on the out lap"
    assert go(1, 2500) == same and go(1, 2620, yaw=5.0) == same and go(1, 2620, speed=45.0) == same
    assert go(1, 2620, speed=8.0) == same, "not below the minimum speed"
    assert go(1, 2620) == (0.6, 0.0) and go(1, 2640, beta=19.0) == same and go(1, 2660, beta=4.0) == same, "released for the rest of the pass"
    assert go(1, 2700) == same and any("released at the limit" in e for e in p.take_events())
    assert go(1, 2620) == same, "a lap's level is used once: no second visit in the same lap"
    assert go(2, 2620) == (1.0, 0.0) and go(2, 2700) == same and go(3, 2620) == same, "no level past the last"
    q = provoke.Provoker(2600.0, 2690.0, "brake", [0.0, 0.4])
    assert q.update(2, 2620, 18.0, -40.0, -3.0, 0, 0.5, 0.1) == (0.0, 0.4)
    assert q.update(2, 2630, 18.0, -40.0, -3.0, 1, 0.5, 0.1) == (0.5, 0.1), "an impact ends it"
    assert q.update(2, 2640, 18.0, -40.0, -3.0, 1, 0.5, 0.1) == (0.5, 0.1)
    for bad in (dict(start=5.0, end=1.0, kind="power", levels=[0.5]), dict(start=1.0, end=5.0, kind="spin", levels=[0.5]),
                dict(start=1.0, end=5.0, kind="power", levels=[1.5])):
        try:
            provoke.Provoker(**bad)
        except ValueError:
            continue
        raise AssertionError("accepted %s" % bad)


def check_grip():
    n = 200
    beta = np.linspace(0.02, 0.2, n)                 # growing sideslip: rear slip from about 1 to 12 degrees
    speed = np.full(n, 30.0)
    r = np.zeros(n)
    u, w = speed * np.cos(beta), speed * np.sin(beta)
    alpha = -np.arctan((w - hm.LR * r) / u)
    fz = np.full(n, 9000.0)
    mu = hm.axle_mu(alpha, fz, P["rear"], hm.FZ_REF_R)
    d = {"speed": speed, "beta": beta, "r": r, "fz_r": fz, "fy_r": 0.8 * mu * fz, "a_fwd": np.zeros(n), "gear": np.full(n, 4.0),
         "quiet": np.ones(n, bool)}
    ratio, ok = grip.rear_ratio(d, P)
    assert ok.sum() > 50 and np.allclose(ratio[ok], 0.8), "a rear axle at 80 percent of the model's force reads 0.8"
    d["a_fwd"] = np.full(n, 5.0)
    assert not grip.rear_ratio(d, P)[1].any(), "hard driving is not informative"
    dist = np.full(n, 130.0)
    assert grip.bin_medians(dist, ratio) == {6: (0.8, int(ok.sum()))}, "bins are 20 m wide"


def check_planner():
    n = 126
    s = np.arange(n) * 5.0
    kap = np.full(n, 1.0 / 100.0)                 # a circle of 100 m radius, closed
    v = planner.profile(P, CAR, s, kap)
    assert np.allclose(v, v[0], rtol=1e-6) and 25.0 < v[0] < 60.0, "a steady circle is driven at its cornering limit all round"
    assert abs(planner.lap_time(s, v) - n * 5.0 / v[0]) < 1e-6
    assert planner.curvature_limit(P, np.array([0.02]))[0] < planner.curvature_limit(P, np.array([0.01]))[0], "tighter is slower"
    kap2 = np.zeros(n)
    kap2[60:66] = 1.0 / 20.0                      # one tight bend on a straight: braking before it and driving out of it
    v2 = planner.profile(P, CAR, s, kap2)
    assert v2[60:66].max() < 25.0 and v2[40] > v2[55] > v2[62] - 1e-9 and v2[80] > v2[67], "slow in the bend, braking in, accelerating out"


def circle(radius=150.0, n=188):
    """a closed circle driven clockwise seen from above (turning right), in the game's x and z (x to the car's left, z backwards)."""
    a = np.arange(n) * 2.0 * np.pi / n
    ds = 2.0 * np.pi * radius / n
    X, Y = radius * (1.0 - np.cos(a)), radius * np.sin(a)          # start at the origin heading +Y, turning towards +X (right)
    return np.arange(n) * ds, -X, -Y, np.full(n, 1.0 / radius)


def check_path():
    s, x, z, kap = circle()
    path = controller.Path(s, x, z, kap, np.full(len(s), 30.0))
    assert abs(path.psi[0]) < 0.05 and np.all(np.diff(np.unwrap(path.psi)) > 0), "heading grows turning right"
    i, off, ps, along = path.locate(np.array([path.X[10] + 1.0 * np.cos(path.psi[10])]), np.array([path.Y[10] - 1.0 * np.sin(path.psi[10])]), np.array([9]))
    assert int(i[0]) == 10 and abs(off[0] - 1.0) < 1e-6, "a point 1 m to the right of the path is at +1"
    assert abs(path.v_at(s[5] + path.length) - 30.0) < 1e-9
    gears = controller.gear_table(CAR)
    assert gears[0] == 1 and gears[-1] == 6 and np.all(np.diff(gears) >= 0)
    x0 = hm.rack(np.full((1, 40), 0.5), hm.RACK["steer"], 0.01, np.array([0.0]), np.array([0.0]))
    xs = hm.rack(np.full((1, 40), 0.5), hm.RACK["steer"], 0.01, x0[:, 19], np.array([0.0]))
    assert x0[0, -1] > 0.0 and abs(xs[0, 0] - x0[0, 20]) < 0.2, "the rack starts from a given state"


def check_controller():
    s, x, z, kap = circle()
    v = planner.profile(P, CAR, s, kap)
    path = controller.Path(s, x, z, kap, v, 4.0)
    ctl = controller.Controller(P, CAR, path, k=48, seed=3, period=0.04, dt=0.04)
    u0 = 0.7 * float(v[0])
    car = plant.Plant(P, CAR, path.X[0], path.Y[0], path.psi[0], u0, grip=0.9)
    car.r = u0 * kap[0]                                               # start in the steady turn, not from a straight
    cmd0 = hm.WHEELBASE * kap[0] / float(np.interp(u0, hm.GAIN_V, P["gain"]))
    car.rack["steer"], car.hist["steer"] = [cmd0, 0.0], [cmd0] * len(car.hist["steer"])
    idx, worst = 0, 0.0
    for _ in range(40):                                               # 1.6 s round a bend with 10 percent less grip than the model
        steer, pedal = ctl.solve(car.state())
        car.advance(steer, pedal, 0.04)
        idx, off, _, _ = path.locate(np.array([car.X]), np.array([car.Y]), np.array([idx]))
        idx = int(idx[0])
        worst = max(worst, abs(float(off[0])))
    assert worst < 2.0 and abs(car.beta) < np.radians(10.0) and car.u > 0.6 * v[0], (worst, car.beta, car.u)
    assert len(ctl.solve_ms) == 40


def check_shadow():
    tel = {"pos": (-5.0, 1.0, 20.0), "vel": (-0.5, 0.0, -40.0), "yaw": 90.0, "rot": (0.0, 0.2, 0.0), "lap": 3, "gear": 4}
    shared = {"steer": 0.1, "duty": 0.7, "brake": 0.0, "pos": (0.08, 0.6, 0.0)}
    pk = shadow.unpack(shadow.packet(12.5, tel, shared))
    assert pk["t"] == 12.5 and pk["X"] == 5.0 and pk["Y"] == -20.0 and abs(pk["psi"] - np.pi / 2) < 1e-12, "the game's x is the car's left, z points back"
    assert pk["u"] == 40.0 and pk["w"] == 0.5 and pk["r"] == 0.2 and pk["lap"] == 3.0, "rightward velocity is minus the local x"
    st = shadow.state(pk)
    assert st["rack"] == (0.08, 0.0, 0.6, 0.0, 0.0, 0.0) and st["steer_goal"] == 0.1 and abs(st["pedal_goal"] - 0.7) < 1e-12
    tel["vel"] = (0.0, 0.0, 0.2)
    assert shadow.unpack(shadow.packet(0.0, tel, shared))["u"] == 1.0, "no division by a standstill"
    assert len(shadow.packet(0.0, tel, shared)) == 8 * len(shadow.FIELDS)
    sh = object.__new__(shadow.Shadow)
    sh.knot_dt = 0.3
    sh.plan = (100.0, 11.0, 0.5, (0.0, 0.6, 0.6, 0.0, -0.6, -0.6), (1.0, 0.4, 0.4, 0.0, -1.0, -1.0))
    goal, age, off, pedal = sh.steer_at(100.1)
    assert abs(goal - 0.2) < 1e-9 and abs(age - 0.1) < 1e-9 and off == 0.5 and abs(pedal - 0.8) < 1e-9, "interpolated between the first two knots"
    assert abs(sh.steer_at(100.45, 1.0)[0] - 0.6) < 1e-9 and sh.steer_at(100.2) is None, "an answer older than 0.15 s is not used"
    assert sh.steer_at(99.0) is None and sh.steer_at(100.14) is not None
    r = shadow.REPLY.unpack(shadow.REPLY.pack(1.0, 2.0, 3.0, *range(6), *range(10, 16)))
    assert r[:3] == (1.0, 2.0, 3.0) and r[3:9] == tuple(float(i) for i in range(6)) and len(r) == 15


def check_numba():
    """the compiled rollout (horizon/rollout_nb.py, P2) gives the numpy rollout's costs; skipped when numba does not import."""
    from horizon import rollout_nb
    if not rollout_nb.AVAILABLE:
        raise Skip("numba not importable (needs numba and the x64 Visual C++ runtime): the controller uses numpy")
    s, x, z, kap = circle()
    v = planner.profile(P, CAR, s, kap)
    path = controller.Path(s, x, z, kap, v, 4.0)
    car = plant.Plant(P, CAR, path.X[0], path.Y[0], path.psi[0], 0.7 * float(v[0]), grip=0.9)
    st = car.state()
    rng = np.random.default_rng(5)
    cand = np.clip(rng.standard_normal((24, 2, 6)) * 0.3, -1, 1)
    out = []
    for use in (False, True):
        ctl = controller.Controller(P, CAR, path, k=24, seed=3, dt=0.04, use_numba=use)
        out.append(ctl._score(st, cand[:, 0], cand[:, 1], 0))
    err = float(np.max(np.abs(out[0] - out[1]) / (np.abs(out[0]) + 1e-9)))
    assert err < 1e-6, "compiled and numpy costs differ by %.2e" % err
    return "max relative difference %.1e" % err


def check_rates():
    """the rate options (docs/horizon-human-model-program.md): the warm start moves on by the time that really passed between solves, a worker keeps only
    the newest state, several workers keep the plan made from the newest state, the driver's options exist."""
    s, x, z, kap = circle()
    v = planner.profile(P, CAR, s, kap)
    path = controller.Path(s, x, z, kap, v, 4.0)
    def shifted(dt_real):
        ctl = controller.Controller(P, CAR, path, k=24, seed=3, period=0.04, dt=0.04)
        car = plant.Plant(P, CAR, path.X[0], path.Y[0], path.psi[0], 0.7 * float(v[0]), grip=0.9)
        st = car.state()
        st["t"] = 10.0
        ctl.solve(st)
        st["t"] = 10.0 + dt_real
        ctl.mean[:] = 0.0
        ctl.mean[0, :] = 0.0
        ctl.mean[:, 3] = 0.5                                              # a plan with a feature at knot 3
        ctl.mean[:, 4:] = 0.0
        ctl.iterations = 0                                                # no sampling: only the shift of the warm start is tested
        ctl.solve(st)
        return ctl.mean[0].copy()
    slow, fast = shifted(0.1), shifted(0.01)
    assert slow[2] > fast[2] + 0.05, "a longer time between solves moves the plan on further (%s against %s)" % (slow, fast)
    import io, subprocess
    src = (Path(__file__).resolve().parent / "gtr2_driving" / "horizon" / "shadow_worker.py").read_text()
    assert "box[\"dropped\"]" in src and "predict-every" in src, "the worker takes the newest state and logs the prediction only every n-th solve"
    sh = object.__new__(shadow.Shadow)
    sh.plan, sh.procs = None, []
    class Pipe:
        def __init__(self, items):
            self.buf = b"".join(shadow.REPLY.pack(*it, *range(6), *range(6)) for it in items)
        def read(self, n):
            out, self.buf = self.buf[:n], self.buf[n:]
            return out
    class Proc:
        def __init__(self, items):
            self.stdout = Pipe(items)
    sh.answers = 0
    sh._read(Proc([(5.0, 1.0, 0.0), (7.0, 1.0, 0.0)]))
    sh._read(Proc([(6.0, 1.0, 0.0)]))
    assert sh.plan[0] == 7.0 and sh.answers == 3, "the plan kept is the one made from the newest state, whichever worker answered last"
    import cpumon
    mon = cpumon.CpuMonitor(None)
    mon.sample([10.0])
    row = mon.sample([10.0, 11.0, 30.0])
    assert row is not None and 0.0 <= row[1] <= 100.0 and row[2] >= 0.0 and row[5] == 11.0 and row[7] == 30.0, row
    assert "loop period median" in mon.summary()
    help_ = subprocess.run([sys.executable, "-I", str(Path(__file__).resolve().parent / "gtr2-drive-lap.py"), "--help"], capture_output=True, text=True).stdout
    for opt in ("--loop-hz", "--axis-hz", "--horizon-hz", "--horizon-workers", "--horizon-dt", "--horizon-len", "--predict-every"):
        assert opt in help_, opt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=("quick", "normal", "full"), default="normal")
    args = ap.parse_args()
    t0, failed, skipped = time.time(), 0, []
    checks = (check_inputs, check_vector_rack, check_signs, check_delegate, check_full_log, check_provoke, check_grip, check_planner, check_path, check_controller, check_shadow, check_rates, check_pedal_memory, check_event_memory, check_section_choice, check_numba)
    for check in checks:
        try:
            check()
            print("ok    %s" % check.__name__)
        except Skip as e:
            skipped.append(check.__name__)
            print("skip  %s %s" % (check.__name__, e))
        except AssertionError as e:
            failed += 1
            print("FAIL  %s %s" % (check.__name__, e))
    print("mode %s, %.1f s: %d checks, %d failed; %s" % (args.mode, time.time() - t0, len(checks), failed, ("skipped: " + ", ".join(skipped)) if skipped else "nothing skipped"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
