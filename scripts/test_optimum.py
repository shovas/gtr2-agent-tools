r"""Offline tests of the `optimum` driving model (plan G; oracles from plan C section 6). No game needed unless a test says so.

Usage:   scripts\.venv\Scripts\python.exe -I scripts\test_optimum.py [--mode quick|normal|full]
Example: scripts\.venv\Scripts\python.exe -I scripts\test_optimum.py --mode quick
quick (a few seconds): the QP against a dense active-set solve, numba against plain, the circle and chicane path cases.
normal adds the larger cases; full is the same as normal for now. Every run prints its mode, what ran, what was skipped and the time.
Needs numpy (pinned); numba optional (the numba checks are skipped, loudly, without it).
"""
import argparse
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "gtr2_driving"))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "gtr2_ui"))
from gtr2_driving.optimum import corridor, qp, surface  # noqa: E402

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok)))
    print("%-4s %s%s" % ("ok" if ok else "FAIL", name, (": " + detail) if detail else ""))


def random_band(n, rng, p=2):
    """A random periodic band SPD matrix: B'B-like via a random periodic band A, plus a diagonal."""
    a = rng.normal(size=(p + 1, n))
    H = np.zeros((n, n))
    for i in range(n):
        for d in range(p + 1):
            H[i, (i + d) % n] += a[d, i]
    H = H.T @ H + 0.5 * np.eye(n)
    band = np.zeros((2 * p + 1, n))
    for d in range(2 * p + 1):
        for i in range(n):
            band[d, i] = H[i, (i + d) % n]
    return band, H


def t_qp_dense(rng, n, trials):
    worst = 0.0
    for _ in range(trials):
        band, H = random_band(n, rng)
        assert np.allclose(qp.dense(band), H)
        g = rng.normal(size=n) * 3
        lo, hi = -rng.uniform(0.1, 1.0, n), rng.uniform(0.1, 1.0, n)
        x, info = qp.solve_box(band, g, lo, hi, tol=1e-9, max_iter=20000)
        ref = qp.dense_box(H, g, lo, hi)
        worst = max(worst, float(np.max(np.abs(x - ref))))
    check("QP agrees with the dense active-set solve (N=%d, %d problems)" % (n, trials), worst < 1e-3, "largest difference %.2e" % worst)


def t_numba(rng):
    if not qp.NUMBA:
        print("SKIP numba against plain: numba unavailable")
        return
    band, H = random_band(300, rng)
    g = rng.normal(size=300)
    lo, hi = -np.ones(300), np.ones(300)
    a, _ = qp.solve_box(band, g, lo, hi, tol=1e-10, max_iter=20000, use_numba=True)
    b, _ = qp.solve_box(band, g, lo, hi, tol=1e-10, max_iter=20000, use_numba=False)
    d = float(np.max(np.abs(a - b)))
    check("numba and plain agree", d < 1e-6, "%.2e" % d)


def t_diff(rng):
    band, H = random_band(80, rng)
    g = rng.normal(size=80) * 3
    lo, hi = -np.ones(80), np.ones(80)
    a, _ = qp.solve_box(band, g, lo, hi, tol=1e-9)
    b, _ = qp.solve_box_diff(band, g, lo, hi, -10, 10, tol=1e-9)
    c, info = qp.solve_box_diff(band, g, lo, hi, -0.1, 0.1, tol=1e-8)
    worst = float(np.max(np.abs(np.roll(c, -1) - c)))
    check("slope-constrained QP: loose limits equal the box solve; tight limits hold", np.max(np.abs(a - b)) < 1e-6 and worst < 0.1 + 1e-6 and info["converged"],
          "%.1e, largest difference %.4f" % (np.max(np.abs(a - b)), worst))


def t_circle():
    n, ds, R = 628, 0.5, 50.0                      # a full circle of radius 50 m, sampled every 0.5 m
    kap = np.full(n, 1.0 / R)
    n_off, info = qp.min_curvature(kap, np.ones(n), np.full(n, -5.0), np.full(n, 5.0), ds)
    spread = float(n_off.max() - n_off.min())
    check("circle: offsets all equal", spread < 1e-3, "spread %.2e m, at %.3f m (outside = negative)" % (spread, n_off.mean()))


def t_chicane():
    """An S of two 20 m arcs joined by short straights: the path is straighter than the centre line (curvature peak at most 0.6 of it)."""
    ds = 0.5
    seg = [(0.0, 40.0), (1 / 20.0, 25.0), (0.0, 6.0), (-1 / 20.0, 25.0), (0.0, 40.0)]
    kap = np.concatenate([np.full(int(L / ds), k) for k, L in seg])
    n = len(kap)
    half = 7.0
    # not a closed lap: pin the ends to the centre with a narrow box so the periodic wrap does not matter
    lo, hi = np.full(n, -half), np.full(n, half)
    lo[:20] = hi[:20] = 0.0
    lo[-20:] = hi[-20:] = 0.0
    n_off, info = qp.min_curvature(kap, np.ones(n), lo, hi, ds)
    k_new = kap + kap ** 2 * n_off + (np.roll(n_off, 1) - 2 * n_off + np.roll(n_off, -1)) / ds ** 2
    ratio = float(np.max(np.abs(k_new[25:-25])) / np.max(np.abs(kap)))
    check("chicane: curvature peak at most 0.6 of the centre line's", ratio <= 0.6, "ratio %.2f, %d iterations" % (ratio, info["iterations"]))


def t_classify():
    S = surface
    cases = {"ROAD": S.ROAD, "B1ROAD3": S.ROAD, "LGROAD": S.ROAD, "RMBLX2DRAIN": S.KERB, "GRASSEDGE4": S.GRASS, "SANDO": S.SAND, "CWALL": S.OTHER}
    bad = [m for m, c in cases.items() if S.classify(m) != c]
    check("surface: material classes", not bad, ", ".join(bad))


def t_corridor():
    """A straight 7 m + 6 m wide road on a fake surface map: paved 8 m left, 4 m right (narrower than the right line)."""
    class W:
        pass
    chain = []
    for i in range(40):
        w = W()
        w.x, w.z, w.hx, w.hz, w.left, w.right, w.dist = 0.0, float(i), 0.0, 1.0, 7.0, 6.0, float(i)
        chain.append(w)

    class Map:
        def paved_extent(self, ch, reach):
            n = len(ch)
            return {"left": np.full(n, 8.0), "right": np.full(n, 4.0), "kerb_left": [None] * n, "kerb_right": [None] * n}
    c = corridor.Corridor(chain, Map())
    ok = np.allclose(c.left, min(7 + 1.015, 8 - 0.82) - 1.0) and np.allclose(c.right, 4 - 0.82 - 1.0)
    lo, hi = c.bounds()
    check("corridor: limits are min(boundary + overhang, paved - half width) - margin", ok and np.all(lo < hi), "left %.2f right %.2f" % (c.left[0], c.right[0]))


def t_carbook():
    from gtr2_driving.optimum import carbook
    try:
        b = carbook.CarBook("gt/maserati_mc12")
    except Exception as e:  # no game folder: say so
        print("SKIP car book readers (needs the game folder): %s" % e)
        return
    lat = b.curves["Lateral"][1]
    got = (b.tyre(0, "DryLatLong"), b.tyre(1, "DryLatLong"), b.hdc_value("Mass")[0], b.engine["limit"], max(lat), lat.index(max(lat)))
    want = ([1.872, 1.909], [1.966, 2.020], 1250.0, 7400, 1.0, 11)
    check("car book readers: DryLatLong, Mass, rev limit, lateral curve peak", got == want, str(got))
    G = b.ggv()
    ay = [G["ay_max"][i] / 9.81 for i in (10, 20, 30)]
    check("car book g-g-v at 20, 30, 40 m/s within 6 % of the logged limit 1.79, 1.82, 2.06 g", all(abs(a / w - 1) < 0.06 for a, w in zip(ay, (1.79, 1.82, 2.06))),
          ", ".join("%.2f" % a for a in ay))
    down, drag = b.aero(0.06)
    check("car book aero at 0.06 m rear ride height within 3 % of the logged 2.632 N/(m/s)^2", abs(down / 2.632 - 1) < 0.03, "down %.3f drag %.3f" % (down, drag))


def t_tracker(speeds):
    import json
    from gtr2_driving import cargears
    from gtr2_driving.horizon import plant, model as hm
    from gtr2_driving.optimum import tracker as TK
    f = HERE / "gtr2_driving" / "learned" / "4imol_gt_maserati_mc12.horizon_model_sss0.json"
    try:
        P = json.loads(f.read_text())
        car_ = cargears.load("gt/maserati_mc12")
    except Exception as e:
        print("SKIP tracker oracle (needs the game folder and the fitted horizon model): %s" % e)
        return
    P = P.get("params", P)
    Y = np.arange(0, 2500, 1.0)
    path = TK.Path(np.zeros_like(Y), Y)
    for u0, interp in [(u, i) for u in speeds for i in (False, True)]:
        car = plant.Plant(P, car_, 1.0, 0.0, 0.0, u0)
        trk = TK.Tracker(path, hm.GAIN_V, P["gain"], interp=interp)
        es = []
        for _ in range(500):
            cmd, info = trk.step(car.X, car.Y, car.psi, car.u, car.r)
            car.advance(cmd, 0.5 * (u0 - car.u), 0.01)
            es.append(info["e"])
        es = np.array(es)
        check("tracker%s on the plant at %.0f m/s: a 1 m error under 0.1 m after 3 s, overshoot at most 0.3 m" % (" (F2)" if interp else "", u0),
              np.abs(es[300:]).max() < 0.1 and -es.min() <= 0.3, "%.3f m, overshoot %.3f m" % (np.abs(es[300:]).max(), -es.min()))
    if TK.NUMBA:
        args = (0.3, 100.2, 0.01, 30.0, 0.05, 90, path.X, path.Y, path.psi, path.kappa, path.ds, np.asarray(hm.GAIN_V, float),
                np.asarray(P["gain"], float), TK.TAU, TK.X_LA0, TK.X_LA1, TK.WN, TK.K_R, TK.WHEELBASE)
        a, b = TK._core(*args), TK._core_py(*args)
        check("tracker: numba and plain agree", all(abs(x - y) < 1e-9 for x, y in zip(a, b)), str(a[0]))


def t_tracker_interp():
    """Plan H F2: on a circle sampled every 5 m, the interpolated reference keeps the heading error constant (the nearest-point one steps
    by ds x kappa at each point); numba and plain agree; the interpolated core passes the plant oracle like the old one (in t_tracker)."""
    import math
    from gtr2_driving.optimum import tracker as TK
    R = 56.0
    a = np.linspace(0, 2 * math.pi, int(2 * math.pi * R / 5), endpoint=False)
    path = TK.Path(R * np.sin(a), R * np.cos(a))
    gv, g = np.array([15, 25, 35, 45, 55, 70, 90.0]), np.full(7, 0.17)
    steps = {}
    for interp in (False, True):
        trk = TK.Tracker(path, gv, g, interp=interp, use_numba=False)
        d = []
        for k in range(400):
            th = k * 0.004
            d.append(trk.step(R * math.sin(th), R * math.cos(th), math.atan2(math.cos(th), -math.sin(th)), 25.0, 25.0 / R)[1]["dpsi"])
        steps[interp] = float(np.abs(np.diff(d)).max())
    check("tracker F2: heading-error step on a 5 m circle under 0.002 rad (nearest point: about ds x kappa)", steps[True] < 0.002 and steps[False] > 0.05,
          "interp %.4f, nearest %.4f" % (steps[True], steps[False]))
    if TK.NUMBA:
        args = (10.3, 50.2, 0.2, 25.0, 0.4, 3, path.X, path.Y, path.psi, path.kappa, path.ds, gv, g, TK.TAU, TK.X_LA0, TK.X_LA1, TK.WN, TK.K_R, TK.WHEELBASE)
        x, y = TK._interp_core(*args), TK._interp_core_py(*args)
        check("tracker F2: numba and plain agree", all(abs(p - q) < 1e-9 for p, q in zip(x, y)), str(x[0]))


def t_tracker_invariance():
    """Research portfolio, invariance audit: the command does not depend on where the path starts, where it lies, which way it is turned or
    on its handedness; without `ahead`, hardly on its point spacing (`ahead` reads half a sample on, so it does)."""
    import math
    from gtr2_driving.optimum import tracker as TK
    gv, g = np.array([15, 25, 35, 45, 55, 70, 90.0]), np.full(7, 0.17)

    def shape(n):
        a = np.linspace(0, 2 * math.pi, n, endpoint=False)
        r = 80.0 + 18.0 * np.sin(2 * a) + 7.0 * np.cos(3 * a)
        return r * np.sin(a), r * np.cos(a)
    X, Y = shape(120)
    base = TK.Path(X, Y)
    states = []
    for k in range(0, 120, 3):
        h = base.psi[k]
        e = 0.6 * math.sin(k / 9.0)
        mx, my = 0.6 * X[k] + 0.4 * X[(k + 1) % 120], 0.6 * Y[k] + 0.4 * Y[(k + 1) % 120]      # between points: on a point the two segments tie
        states.append((mx + e * math.cos(h), my - e * math.sin(h), h + 0.03 * math.sin(k / 7.0), 30.0, 30.0 * base.kappa[k]))

    def run(px, py, move=lambda s: s, **kw):
        out = []
        for s in states:
            s = move(s)
            trk = TK.Tracker(TK.Path(px, py), gv, g, interp=True, use_numba=False, **kw)
            trk.i = int(np.argmin((trk.p.X - s[0]) ** 2 + (trk.p.Y - s[1]) ** 2))
            out.append(trk.step(*s)[0])
        return np.array(out)
    for ahead in (False, True):
        a = run(X, Y, ahead=ahead)
        same = {"start": run(np.roll(X, -37), np.roll(Y, -37), ahead=ahead),
                "shift": run(X + 900.0, Y - 400.0, lambda s: (s[0] + 900.0, s[1] - 400.0) + s[2:], ahead=ahead),
                "turn": run(X * math.cos(0.7) + Y * math.sin(0.7), -X * math.sin(0.7) + Y * math.cos(0.7),
                            lambda s: (s[0] * math.cos(0.7) + s[1] * math.sin(0.7), -s[0] * math.sin(0.7) + s[1] * math.cos(0.7), s[2] + 0.7) + s[3:], ahead=ahead),
                "mirror": -run(-X, Y, lambda s: (-s[0], s[1], -s[2], s[3], -s[4]), ahead=ahead)}
        worst = {k: float(np.abs(a - b).max()) for k, b in same.items()}
        check("tracker invariance (ahead %s): start, place, turn and mirror leave the command" % ahead, max(worst.values()) < 2e-3,
              " ".join("%s %.5f" % kv for kv in worst.items()))
    fine = {ahead: float(np.sqrt(np.mean((run(X, Y, ahead=ahead) - run(*shape(240), ahead=ahead)) ** 2))) for ahead in (False, True)}
    check("tracker invariance: half the point spacing moves the command under 0.012 without `ahead`, over twice that with it", fine[False] < 0.012 and fine[True] > 2 * fine[False], "without %.4f with %.4f" % (fine[False], fine[True]))


def t_fit_to_driver():
    """gtr2-optimum-plan.py --driven-error: the corridor's limits hold for the planned line plus the driver's error."""
    import importlib.util
    from types import SimpleNamespace as NS
    spec = importlib.util.spec_from_file_location("optimum_plan_cli", Path(__file__).resolve().parent / "gtr2-optimum-plan.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    cor = NS(left=np.array([4.0, 4.0, 0.5]), right=np.array([3.0, 3.0, 0.5]))
    err = np.array([1.0, -0.5, 2.0])
    m.fit_to_driver(cor, err)
    lo, hi = -cor.right[:2], cor.left[:2]
    check("fit to driver: at each limit the planned line plus the error is at the old limit",
          np.allclose(hi + err[:2], [4.0, 4.0]) and np.allclose(lo + err[:2], [-3.0, -3.0]), "%s %s" % (lo, hi))
    check("fit to driver: an error moves the band, it does not narrow it", np.allclose(cor.left[:2] + cor.right[:2], 7.0))
    cor = NS(left=np.array([1.0]), right=np.array([-2.0]))
    m.fit_to_driver(cor, np.array([0.0]))
    check("fit to driver: crossed limits collapse to their middle", np.allclose(cor.left, 1.5) and np.allclose(cor.right, -1.5), "%s %s" % (cor.left, cor.right))
    cor = NS(left=np.array([2.0]), right=np.array([2.0]))
    m.fit_to_driver(cor, None)
    check("fit to driver: without an error nothing changes", cor.left[0] == 2.0 and cor.right[0] == 2.0)


def t_low_step():
    """hitgeom.low_faces (gtr2-optimum-plan.py --low-step): which steep faces a car drives over."""
    from gtr2_driving import hitgeom
    road = [((-5.0, 0.0, -5.0), (5.0, 0.0, -5.0), (5.0, 0.0, 5.0)), ((-5.0, 0.0, -5.0), (5.0, 0.0, 5.0), (-5.0, 0.0, 5.0))]
    face = lambda lo, hi, x=0.0: ([(x, 0.0), (x, 1.0), (x, 1.0)], "f", lo, hi)
    low = lambda f, ground=road, h=0.15: len(hitgeom.low_faces([f], ground, h)) == 1
    check("low step: a 0.13 m kerb step on the road is driven over", low(face(0.0, 0.13)))
    check("low step: a wall is not, nor a step above the height", not low(face(0.0, 1.5)) and not low(face(0.0, 0.2)))
    check("low step: the upper strip of a stacked wall stands high over the road", not low(face(1.0, 1.1)))
    check("low step: without ground under it a face stays", not low(face(0.0, 0.13, 20.0)) and not low(face(0.0, 0.13), ground=[]))
    top = [((-1.0, 1.1, -1.0), (1.0, 1.1, -1.0), (1.0, 1.1, 2.0))]
    check("low step: ground only above the foot (the face's own top) does not count", not low(face(1.0, 1.1), ground=top))
    check("low step: height 0 takes nothing", not low(face(0.0, 0.0), h=0.0))


def t_brake_map():
    """Plan H M1: with the measured map the braking feedforward is the table's pedal (11.49 m/s2 at 0.75; beyond the table at most 0.85);
    without it the book's linear cap applies, as before."""
    from gtr2_driving.optimum import carbook as CB, longitudinal as LO
    s = np.arange(0.0, 1000.0, 5.0)
    v = np.full(len(s), 50.0)
    lon = LO.Longitudinal(s, v, CB.CarBook("gt/maserati_mc12"), kv=0.0, ki=0.0)
    lon.v = np.sqrt(np.maximum(50.0 ** 2 - 2.0 * 11.49 * s, 1.0))      # a plan braking at 11.49 m/s2
    lon.brake_map = True
    p1, i1 = lon.step(100.0, float(lon.plan_at(100.0)))
    lon.v = np.sqrt(np.maximum(50.0 ** 2 - 2.0 * 20.0 * s, 1.0))
    p2, _ = lon.step(20.0, float(lon.plan_at(20.0)))
    lon.brake_map = False
    p3, _ = lon.step(20.0, float(lon.plan_at(20.0)))
    check("longitudinal M1: map gives 0.75 at 11.49 m/s2, at most 0.85 beyond the table; the linear cap otherwise", abs(p1 + 0.75) < 0.03 and abs(p2 + 0.85) < 1e-6 and p3 < -0.9,
          "%.3f %.3f %.3f" % (p1, p2, p3))


def t_brake_guard():
    """Plan H C7 (first version): a car 50 m/s with a 30 m/s plan minimum 60 m ahead needs about 15 m/s2 after the pedal delay, so the
    guard (11.9) sets the threshold pedal; at the plan's own speed far from the corner it stays off; off when guard_decel is 0."""
    from gtr2_driving.optimum import carbook as CB, longitudinal as LO
    s = np.arange(0.0, 1000.0, 5.0)
    v = np.where((s > 400) & (s < 460), 30.0, 50.0)
    lon = LO.Longitudinal(s, v, CB.CarBook("gt/maserati_mc12"), kv=0.0, ki=0.0)
    lon.guard_decel = 11.9
    p1, i1 = lon.step(345.0, 50.0)
    p2, _ = lon.step(50.0, 50.0)
    lon.guard_decel = 0.0
    p3, _ = lon.step(345.0, 50.0)
    check("longitudinal C7: guard brakes at the threshold when infeasible, not otherwise", abs(p1 + 0.85) < 1e-9 and "guard" in i1 and p2 > -0.5 and p3 != p1,
          "%.2f %.2f %.2f need %.1f" % (p1, p2, p3, i1.get("guard", 0.0)))


def t_brake_live():
    """Plan L K13: off = the fixed map; a held threshold pedal at 14.6 m/s2 moves the capability there within a lap's braking; light pedal,
    cornering, low speed and impact-sized readings do not; the pedal for a need falls as the capability rises and stays monotone."""
    from gtr2_driving.optimum import carbook as CB, longitudinal as LO
    s = np.arange(0.0, 1000.0, 5.0)
    lon = LO.Longitudinal(s, np.full(len(s), 50.0), CB.CarBook("gt/maserati_mc12"))
    off = lon.brake_top() == 12.52 and abs(lon.brake_pedal(12.52) - 0.85) < 1e-9
    lon.brake_live = 0.97
    for d, p, lat, u in ((14.6, 0.5, 0.0, 50.0), (14.6, 0.85, 9.0, 50.0), (14.6, 0.85, 0.0, 15.0), (80.0, 0.85, 0.0, 50.0)):
        for _ in range(200):
            lon.observe_brake(d, p, lat, u, 0.02)
        lon.observe_brake(0.0, 0.0, 0.0, 50.0, 0.02)
    ignored = lon.brake_meas is None
    for _ in range(400):
        lon.observe_brake(14.6, 0.85, 1.0, 50.0, 0.02)
    grid = [lon.brake_pedal(x) for x in np.linspace(0.0, 15.0, 61)]
    check("longitudinal K13: the brake capability is measured, filtered and used", off and ignored and abs(lon.brake_top() - 14.16) < 0.1
          and lon.brake_pedal(12.52) < 0.80 and all(b >= a for a, b in zip(grid, grid[1:])), "top %.2f, pedal for 12.52: %.2f" % (lon.brake_top(), lon.brake_pedal(12.52)))


def t_axle_grip():
    """Plan L K14: a light inner wheel sliding alone does not count as a slide; a loaded wheel or a whole axle does; no load reads 1."""
    from gtr2_driving.optimum import longitudinal as LO
    w = lambda *a: [{"grip": g, "load": l} for g, l in a]
    inner = LO.axle_grip(w((0.2, 900.0), (0.9, 5000.0), (0.9, 2000.0), (0.95, 5000.0)))
    outer = LO.axle_grip(w((0.9, 900.0), (0.3, 5000.0), (0.9, 2000.0), (0.95, 5000.0)))
    rear = LO.axle_grip(w((0.9, 3000.0), (0.9, 3000.0), (0.3, 4000.0), (0.3, 4000.0)))
    check("slip governor K14: load-weighted axle grip", inner > 0.75 and outer < 0.45 and abs(rear - 0.3) < 1e-9 and LO.axle_grip(w(*[(0.1, 0.0)] * 4)) == 1.0,
          "inner %.2f outer %.2f rear %.2f" % (inner, outer, rear))


def t_unwind_entry():
    """Plan L K15: before the tightest point the gate allows maintenance throttle only (or none), after it the base's 0.15 more; the default
    changes nothing."""
    from gtr2_driving.optimum import carbook as CB, longitudinal as LO
    s = np.arange(0.0, 1000.0, 5.0)
    k = np.interp(s, (0, 400, 500, 620, 1000), (0.0, 0.004, 0.014, 0.009, 0.0))
    out = {}
    for e in (0.15, 0.0, -0.5):
        lon = LO.Longitudinal(s, np.full(len(s), 36.0), CB.CarBook("gt/maserati_mc12"))
        lon.accel_law, lon.kappa, lon.unwind_kappa, lon.unwind_lat, lon.unwind_entry = 0.9, k, 0.006, 8.0, e
        out[e] = [lon.step(x, 34.0)[0] for x in (470.0, 520.0)]
    check("longitudinal K15: less throttle before the tightest point only", abs(out[0.15][0] - out[0.0][0] - 0.15) < 1e-6 and out[-0.5][0] == 0.0
          and out[0.15][1] == out[0.0][1] == out[-0.5][1] > 0.2, str({a: [round(x, 2) for x in b] for a, b in out.items()}))


def t_pedal_blend():
    """Plan L K16: near the plan's braking curve a speed change of 0.05 m/s moves the pedal by no more than the handover
    from maintenance throttle (0.12) to the first brake; the switching law jumps by over 1; far over
    and far under the plan both give the same pedal."""
    from gtr2_driving.optimum import carbook as CB, longitudinal as LO
    s = np.arange(0.0, 1000.0, 5.0)
    v = np.where(s < 300, 60.0, np.maximum(np.sqrt(np.maximum(60.0 ** 2 - 2 * 8.0 * (s - 300), 1.0)), 30.0))
    def sweep(b):
        lon = LO.Longitudinal(s, v, CB.CarBook("gt/maserati_mc12"))
        lon.accel_law, lon.pedal_blend = 0.9, b
        return np.array([lon.step(380.0, u)[0] for u in np.arange(44.0, 56.0, 0.05)])
    old, new = sweep(0.0), sweep(1.0)
    jo, jn = np.abs(np.diff(old)).max(), np.abs(np.diff(new)).max()
    check("longitudinal K16: no pedal step around the plan's braking curve", jo > 0.4 and jn < 0.2 and abs(old[0] - new[0]) < 1e-6 and abs(old[-1] - new[-1]) < 1e-6,
          "largest step %.2f switching, %.2f blended" % (jo, jn))


def t_telemetry_conventions():
    """The errors that spoiled conclusions on 2026-12-15: an unloaded inner wheel read as the axle, and yaw acceleration read as yaw rate."""
    from gtr2_driving import telecheck as TC
    w = [{"grip": 0.0, "load": 300.0}, {"grip": 0.9, "load": 5000.0}, {"grip": 0.9, "load": 2500.0}, {"grip": 0.9, "load": 5000.0}]
    f, r = TC.axle_grips(w)
    check("telemetry: an unloaded sliding wheel does not read as a sliding axle", f > 0.8 and r > 0.85, "front %.2f rear %.2f" % (f, r))
    t = np.arange(0.0, 4.0, 0.01)
    h, rate, acc = 0.4 * np.sin(t), 0.4 * np.cos(t), -0.4 * np.sin(t)
    check("telemetry: yaw rate told from yaw acceleration", TC.is_rate_of(h, rate, t) and not TC.is_rate_of(h, acc, t))
    s = np.arange(0.0, 500.0, 5.0)
    k = np.full(len(s), 0.01)
    check("telemetry: a path whose speeds were made for another line is refused", TC.path_problems(s, k, np.full(len(s), 45.0), np.full(len(s), 45.0), lat_max=26.0) == []
          and TC.path_problems(s, k, np.full(len(s), 60.0), np.full(len(s), 60.0), lat_max=26.0) != [] and TC.path_problems(s, k, np.full(len(s), 45.0), np.full(len(s), 40.0), lat_max=26.0) != [])


def t_gear_stay():
    """K17: the planned time below a speed, from a point, over the lap's end, and with a braking zone first."""
    from gtr2_driving.cargears import planned_stay
    s = [5.0 * i for i in range(200)]
    v = [20.0 + 0.05 * x if x < 800 else 60.0 - 0.2 * (x - 800) for x in s]
    t = planned_stay(s, v, 1000.0, 0.0, 30.0)      # 20 to 30 m/s over 200 m: ln(1.5) / 0.05 = 8.1 s
    w = planned_stay(s[100:] + s[:100], v[100:] + v[:100], 1000.0, 0.0, 30.0)
    check("planned stay in a gear", abs(t - 8.11) < 0.2 and abs(w - t) < 1e-9 and planned_stay(s, v, 1000.0, 600.0, 70.0) == 99.0 and planned_stay(s, v, 1000.0, 400.0, 30.0) == 0.0, "%.2f s" % t)


def t_gear_flat():
    """The corner's slow stretch: a flat one whose lowest point is at its far end also gives the place where it begins."""
    from gtr2_driving.cargears import slow_points
    s = [5.0 * i for i in range(200)]
    v = [60.0 - 0.45 * i if i < 70 else 28.5 - 0.02 * (i - 70) if i <= 90 else 28.1 + 0.5 * (i - 90) for i in range(200)]
    old = slow_points(s, v, 5.0)
    new = slow_points(s, v, 5.0, 1.5)
    at = min((p for p in new if p[1] == v[90]), key=lambda p: p[0])
    check("gear: the lowest point alone without the flat margin", [p for p in old if 300 < p[0] < 500] == [(450.0, v[90])], str(old))
    check("gear: a flat stretch counts from where it begins", set(old) <= set(new) and 340.0 <= at[0] <= 355.0, "%s" % (at,))


def t_throttle_ease():
    """K18: full grip passes everything, the threshold half, a deep slide nothing; it comes back at the rate; wide the same way."""
    from gtr2_driving.optimum.longitudinal import ThrottleEase
    e = ThrottleEase(0.45, 0.2, 1.0)
    a = [e.step(1.0, 0.0, 0.01), e.step(0.45, 0.0, 0.01), e.step(0.3, 0.0, 0.01), e.step(1.0, 0.0, 0.05)]
    f = ThrottleEase(0.45, 0.2, 1.0)
    b = [f.step(1.0, 0.7, 0.01), f.step(1.0, 1.0, 0.01), f.step(1.0, 1.3, 0.01)]
    check("throttle eased in proportion", np.allclose(a, [1.0, 0.5, 0.0, 0.2]) and np.allclose(b, [1.0, 0.5, 0.0]), "%s %s" % (np.round(a, 2), np.round(b, 2)))
    def back(grip, calm, **k):      # K22: the share 0.05 s after a full cut
        g = ThrottleEase(0.45, 0.2, 1.0, **k)
        g.step(0.2, 0.0, 0.01, calm)
        return g.step(grip, 0.0, 0.05, calm)
    c = [back(1.0, True, back=12.0), back(0.70, True, back=12.0), back(0.55, True, back=12.0), back(0.65, False, back=12.0), back(1.0, False, back=12.0), back(1.0, True)]
    check("eased throttle back fast only with grip and a calm tail", np.allclose(c, [0.6, 0.5, 0.2, 0.2, 0.2, 0.2]), str(np.round(c, 2)))


def t_lap_alt():
    """--optimum-lap-alt: named options change lap by lap and come back (docs/plan-m-rapid-experiments.md)."""
    import argparse
    from gtr2_driving.optimum import lapalt as LA
    ns = argparse.Namespace(optimum_wide=1.0, optimum_ff_measured=False, optimum_gear_min=2, optimum_path="x.npz", optimum_ease=0.2)
    alt = LA.LapAlt("3:ABABA", ["optimum-wide=1.5", "--optimum-ff-measured=on", "optimum-gear-min=1"], ns)
    seen = []
    for lap in (0, 0, 1, 2, 3, 3, 4, 5, 6, 7, 8):
        arm = alt.apply(lap, ns)
        seen.append((lap, arm, ns.optimum_wide, ns.optimum_ff_measured, ns.optimum_gear_min))
    on, off = (1.5, True, 1), (1.0, False, 2)
    want = [(0, None) + off, (0, None) + off, (1, None) + off, (2, None) + off, (3, "A") + off, (3, None) + off, (4, "B") + on, (5, "A") + off, (6, "B") + on, (7, "A") + off, (8, None) + off]
    check("lap switch: B laps have the options, A laps and all others the session's own", seen == want, str(seen))
    check("lap switch: nothing else changes", ns.optimum_ease == 0.2 and ns.optimum_path == "x.npz")
    bad = []
    for spec, pairs in (("3:ABC", ["optimum-wide=1"]), ("ABABA", ["optimum-wide=1"]), ("3:AB", []), ("3:AB", ["optimum-nothing=1"]), ("3:AB", ["optimum-path=y"]), ("3:AB", ["optimum-ff-measured=maybe"])):
        try:
            LA.LapAlt(spec, pairs, ns)
            bad.append((spec, pairs))
        except ValueError:
            pass
    check("lap switch: a wrong pattern, an unknown option and one read only at the start are refused", not bad, str(bad))


def t_upset_lap():
    """--optimum-learn-skip-off: what a practice lap with an off-track may teach."""
    from gtr2_driving.optimum import longitudinal as LO
    u = LO.UpsetLap()
    check("upset lap: a clean lap teaches as usual", u.lap_end(20) is None)
    u.trouble(4), u.trouble(9)
    cut = u.lap_end(20)
    check("upset lap: only the section where the trouble began is cut", np.flatnonzero(cut).tolist() == [4])
    u.trouble(7)
    check("upset lap: the lap after an off cuts nothing, even with another off", not u.lap_end(20).any())
    check("upset lap: so does the one after that", not u.lap_end(20).any())
    check("upset lap: then laps teach again", u.lap_end(20) is None)
    g = LO.LearnedGain(3)
    plan = np.array([1.05, 1.05, 1.05])
    g.learn(plan, [False] * 3, lambda b: b * 1.02)
    f = g.learn(plan, [False, True, False], lambda b: b)
    check("upset lap: the other sections keep what they had", np.allclose(f[[0, 2]], 1.05 * 1.02) and f[1] < 1.05, str(np.round(f, 4)))


def t_keep_lat():
    """--optimum-brake-keep-lat: how far a rebuilt braking zone reaches into the turn-in."""
    from gtr2_driving.optimum import longitudinal as LO
    s = np.arange(0.0, 600.0, 5.0)
    k = np.interp(s, [0, 300, 380, 420, 600], [0.0, 0.0, 0.012, 0.012, 0.0])      # a turn-in from 300 m, the corner at 380 to 420 m
    v = np.interp(s, [0, 100, 250, 380, 420, 599], [50.0, 60.0, 50.0, 30.0, 30.0, 45.0])
    plans = [LO.later_braking(s, v, 13.0, lambda u: 4.0, kappa=k, lat_max=22.5, keep_lat=q) for q in (0.5, 0.7, 1.0)]
    check("turn-in braking: the default is the old rule", np.array_equal(plans[0], LO.later_braking(s, v, 13.0, lambda u: 4.0, kappa=k, lat_max=22.5)))
    check("turn-in braking: a higher share is never slower and somewhere faster", all(np.all(b >= a - 1e-9) and np.any(b > a + 0.1) for a, b in zip(plans, plans[1:])))
    lat = lambda p: float((p ** 2 * k)[(s > 100) & (s < 380)].max())
    check("turn-in braking: never over the zone's own lateral level", lat(plans[2]) <= float((v ** 2 * k)[(s >= 100) & (s <= 420)].max()) + 1e-6, "%.2f" % lat(plans[2]))
    f0, f1 = [LO.later_braking(s, v, 13.0, lambda u: 4.0, kappa=k, lat_max=22.5, keep_lat=0.7, fast=q) for q in (13.0, 14.5)]
    check("harder braking when fast: none extra is the plan as it was", np.array_equal(f0, plans[1]))
    check("harder braking when fast: later at high speed, the same under 35 m/s", np.any(f1 > plans[1] + 0.1) and np.all(f1 >= plans[1] - 1e-9) and np.allclose(f1[plans[1] < 34.0], plans[1][plans[1] < 34.0], atol=0.3))
    from gtr2_driving.optimum import timelearn as TL
    r = TL.where_faster_paid([0, 0, 1, 1, 2], [1.02, 0.99, 1.0], [1.1, 1.0, 1.2, 1.0, 1.05])
    check("turn-in braking: with the learned corners only where more speed did not cost time", r.tolist() == [1.1, 1.0, 1.0, 1.0, 1.05], str(r))
    check("turn-in braking: the corner's lowest speed stays", all(abs(p[76] - v[76]) < 1e-9 for p in plans))
    k2 = np.interp(s, [0, 300, 325, 350, 380, 420, 600], [0.0, -0.007, -0.007, 0.007, 0.012, 0.012, 0.0])      # one turn straight into the opposite one at 340 m
    p5, p7, q7, z7 = [LO.later_braking(s, v, 13.0, lambda u: 4.0, kappa=k2, lat_max=22.5, keep_lat=q, turn_rate=t) for q, t in ((0.5, 0.0), (0.7, 0.0), (0.7, 20.0), (0.7, 1e6))]
    r2 = LO.turning_rate(s, v, k2)
    check("turn-in braking: the direction change is where the lateral acceleration changes fastest", 325 <= s[int(np.argmax(r2))] <= 350 and r2.max() > 20.0 > LO.turning_rate(s, v, k)[s < 380].max(), "%.0f at %.0f m" % (r2.max(), s[int(np.argmax(r2))]))
    check("turn-in braking: no deeper in a direction change, as before elsewhere", np.all(q7 >= p5 - 1e-9) and np.all(q7 <= p7 + 1e-9) and np.any(q7 < p7 - 0.1) and np.array_equal(z7, p7))
    check("turn-in braking: the direction-change rule leaves the old rule alone", np.array_equal(p5, LO.later_braking(s, v, 13.0, lambda u: 4.0, kappa=k2, lat_max=22.5, turn_rate=20.0)))


def t_pair_fit():
    """--optimum-pair-fit: the best corner speeds from all pairs together."""
    import tempfile
    from pathlib import Path
    from gtr2_driving.optimum import timelearn as TL, eventmem as EM
    nan = float("nan")
    cost = lambda m, best: 0.015 * (np.asarray(m) - best) / 0.01      # a corner whose cost of 1 % rises by 15 ms for each 1 %
    best = np.array([1.045, 0.99, 1.01, 1.03])
    hist, m = [], np.ones(4)
    for _ in range(3):
        hist.append((m.copy(), cost(m, best)))
        m = m - 0.01 * np.sign(cost(m, best))
    f = TL.pair_fit(hist, m, [True] * 4)
    check("pair fit: near the best speeds, and past the steps where practice could not finish", np.all(np.abs(f - best) < 0.012) and f[0] > m[0] + 0.003, "%s, steps %s" % (np.round(f, 4), m))
    check("pair fit: a side closed by a slide is not opened again", TL.pair_fit(hist, m, [False, True, True, True])[0] <= m[0] + 1e-9)
    check("pair fit: a corner no pair judged gets the prior", abs(TL.pair_fit([(np.ones(1), [nan])], [1.0], [True])[0] - 1.01) < 1e-9)
    r = TL.raised([0.99, 1.02, 1.03], 0.01, 1.025)
    check("corner gain: up to the ceiling, a corner over it stays as learned", np.allclose(r, [0.9999, 1.025, 1.03]) and np.allclose(TL.raised([1.0, 1.03], 0.01), [1.01, 1.0403]) and np.allclose(TL.raised([1.03], -0.01, 1.025), [1.0197]), str(r))
    l = TL.CornerTimeLearner([0.0, 100.0, 200.0], 0.01, 0.01, seed=3)
    for k in range(6):      # drive three pairs: region 1 is faster with speed, region 2 slower
        s = l.multipliers(k)
        t = 0.0
        for a, dt in ((0.0, 5.0 - 3.0 * (s[0] - 1.0)), (100.0, 5.0 + 3.0 * (s[1] - 1.0))):
            l.tick(a + 1.0 - 2.0, t - 0.01) if a == 0.0 else None
            l.tick(a, t)
            t += dt
        l.tick(200.0, t)
        l.lap_end(k)
    ok = len(l.hist) == 3 and np.nanmean([e[0] for _, e in l.hist]) < -0.02 and np.nanmean([e[1] for _, e in l.hist]) > 0.02 and np.allclose(l.hist[0][0], 1.0)
    check("pair fit: the learner keeps what each pair measured, around which speeds", ok, str(l.hist))
    p = Path(tempfile.mkdtemp()) / "m.json"
    EM.save(p, {"k": 1}, [1.0], 10)
    EM.add_time(p, [1.0, 1.01], 3)
    none = EM.load_time_hist(p, 2)
    EM.add_time(p, [1.0, 1.01], 3, [([1.0, 1.0], [nan, -0.05])], [True, False])
    h = EM.load_time_hist(p, 2)
    check("pair fit: saved with the memory and read back", none is None and h[1] == [True, False] and h[0][0][0] == [1.0, 1.0] and h[0][0][1][0] != h[0][0][1][0] and h[0][0][1][1] == -0.05 and EM.load_time(p, 2) == [1.0, 1.01], str(h))


def t_wide_watch():
    from gtr2_driving.optimum import timelearn as TL
    w = TL.WideWatch(3, 0.45)
    check("before the warm-up lap ends nothing is taken back", np.allclose(w.factor(0.02), 1.0))
    for _ in range(100):
        w.step(0, 2.9, 1.0, 0.01)
    check("coming to its path at the start of the lap does not count", w.t[0] == 0.0)
    for _ in range(50):
        w.step(0, 0.3, 1.0, 0.01)
        w.step(1, 1.4, 1.0, 0.01)
        w.step(2, 1.4 if _ < 30 else -1.4, 1.0, 0.01)
    check("only the corner that ran wide for long is flagged", list(w.close()) == [False, True, False])
    v = TL.WideWatch(1, 0.45)
    v.step(0, 0.0, 1.0, 0.01); v.step(0, 1.4, 1.0, 5.0); w.step(2, 1.4, 1.0, 0.1)
    check("later laps change nothing, a long gap counts 0.1 s at most", abs(w.t[2] - 0.3) < 1e-9 and abs(v.t[0] - 0.1) < 1e-9)
    check("the flagged corner is slower by the amount asked", np.allclose(w.factor(0.02), [1.0, 0.98, 1.0]))


def t_time_learner():
    """The per-corner time learner on a made-up track: corner 0 gains from speed, corner 1 loses, corner 2 does not care."""
    from gtr2_driving.optimum import eventmem as EM, timelearn as TL
    L = TL.CornerTimeLearner([100.0, 400.0, 700.0, 990.0], delta=0.02, step=0.01)
    slope = np.array([-3.0, 3.0, 0.0])      # seconds per unit multiplier

    def drive(k, slip=None):
        m = L.multipliers(k)
        T = 5.0 + slope * (m - 1.0)
        if slip is not None:
            T = T + slip
        s, t = 0.0, 0.0
        while s < 999.0:
            j = min(int(max(s - 100.0, 0.0) // 300), 2)
            t += 1.0 * (T[j] / 300.0 if s >= 100.0 else 0.02)
            s += 1.0
            L.tick(s, t)
        return L.lap_end(k)

    L.tick(985.0, -1.0)      # the first loop of a lap still reads the end of the one before
    e0 = drive(0)
    e1 = drive(1)
    check("time learner: a result only after the second lap of a pair", e0 is None and e1 is not None)
    check("time learner: the cost of the faster speed per corner", np.allclose(e1, slope * 0.02, atol=2e-3), str(np.round(e1, 4)))
    check("time learner: steps towards the faster side, an indifferent corner stays", np.allclose(L.m, [1.01, 0.99, 1.0]), str(L.m))
    for p in range(1, 9):
        drive(2 * p), drive(2 * p + 1)
    check("time learner: bounded at 0.96 and 1.04", np.allclose(L.m, [1.04, 0.96, 1.0]), str(L.m))
    g = L.signs(18)
    drive(18)
    drive(19, slip=np.array([3.0 if g[0] < 0 else -3.0, 0.0, 0.0]))      # corner 0: the faster-planned lap was the one that lost 3 s
    check("time learner: an incident on the faster lap backs off", abs(L.m[0] - 1.03) < 1e-9, str(L.m))
    # a slide on a probe lap closes that side, whatever the clock says
    L = TL.CornerTimeLearner([100.0, 400.0, 700.0, 990.0], delta=0.02, step=0.01)
    g = L.signs(0)

    def lap(k, slide_at=None):
        L.reset_lap()
        for s in range(0, 1000):
            L.tick(float(s), s / 100.0, 12.0 if slide_at is not None and 100 + 300 * slide_at <= s < 200 + 300 * slide_at else 2.0)
        return L.lap_end(k)

    lap(0, slide_at=1)
    side = L.up if g[1] > 0 else L.down
    check("time learner: a slide steps the corner away from that side and closes it", not side[1] and abs(L.m[1] - (1.0 - 0.01 * g[1])) < 1e-9 and L.m[0] == 1.0, str(L.m))
    e = lap(1)
    check("time learner: the slid corner's time is not used in that pair", np.isnan(e[1]) and abs(L.m[1] - (1.0 - 0.01 * g[1])) < 1e-9, str(e))
    closed = [k for k in range(2, 40) if L.signs(k)[1] == g[1]][0]
    check("time learner: a closed side is not probed again", L.probe(closed)[1] == 0.0 and L.multipliers(closed)[1] == L.m[1])
    # one side closed: the pair compares one probe with none, and the cost per delta is the same
    L = TL.CornerTimeLearner([100.0, 400.0, 700.0, 990.0], delta=0.02)
    L.up[0] = False

    def lapt(L_, k):
        L_.reset_lap()
        m = L_.multipliers(k)
        T = 5.0 + slope * (m - 1.0)
        s, t = 0.0, 0.0
        while s < 999.0:
            j = min(int(max(s - 100.0, 0.0) // 300), 2)
            t += T[j] / 300.0 if s >= 100.0 else 0.02
            s += 1.0
            L_.tick(s, t)
        return L_.lap_end(k)

    lapt(L, 0)
    e = lapt(L, 1)
    check("time learner: a one-sided pair gives the same cost per delta", abs(e[0] - slope[0] * 0.02) < 2e-3, str(np.round(e, 4)))

    def side(seed, signs):
        return TL.CornerTimeLearner([100.0, 400.0, 700.0, 990.0], seed=seed).signs(0)[:2].tolist() == signs

    def slide1(L_, slip1):
        L_.reset_lap()
        for s in range(0, 1000):
            L_.tick(float(s), s / 100.0, slip1 if 400 <= s < 700 else 2.0)
        L_.lap_end(0)

    L = TL.CornerTimeLearner([100.0, 400.0, 700.0, 990.0], seed=next(i for i in range(1, 500) if side(i, [1.0, -1.0])))
    probed = L.probe(0)
    slide1(L, 12.0)
    check("time learner: a slower probe is not driven straight after a faster corner, so a slide there closes nothing", probed[1] == 0.0 and bool(L.down[1] and L.up[1]) and L.m[1] == 1.0, str(probed))
    L = TL.CornerTimeLearner([100.0, 400.0, 700.0, 990.0], seed=next(i for i in range(1, 500) if side(i, [-1.0, -1.0])))
    slide1(L, 12.0)
    check("time learner: after a slower corner it still closes", not L.down[1] and L.m[1] > 1.0, str(L.m))
    L = TL.CornerTimeLearner([100.0, 400.0, 700.0, 990.0], seed=next(i for i in range(1, 500) if side(i, [1.0, 1.0])))
    for _ in range(3):
        for s in range(0, 1000):
            L.tick(float(s), s / 100.0, 6.4 if 100 <= s < 400 else 3.0 if 400 <= s < 700 else 8.0)
        L.reset_lap()
    check("time learner: each corner's normal laps set its faster-side limit", np.allclose(L.limits(), [7.9, 7.5, 9.0]), str(L.limits()))
    for s in range(0, 1000):
        L.tick(float(s), s / 100.0, 8.3 if 100 <= s < 400 else 7.0 if 400 <= s < 700 else 2.0)
    L.lap_end(0)
    check("time learner: a faster lap over the corner's limit closes the faster side", not L.up[0] and bool(L.up[1] and L.down[0]))
    # the step into the first corner comes from the lap before, and slides do not count as a corner's normal sideslip
    def seedwith(a1, c0):
        for s_ in range(1, 3000):
            L_ = TL.CornerTimeLearner([100.0, 400.0, 700.0, 990.0], seed=s_)
            if L_.signs(0)[2] == c0 and L_.signs(1)[0] == a1:
                return s_

    L = TL.CornerTimeLearner([100.0, 400.0, 700.0, 990.0], seed=seedwith(-1.0, 1.0))
    for k, slip in ((0, 2.0), (1, 12.0)):
        if k == 0:
            L.reset_lap()
        for x in range(1000):
            L.tick(float(x), x / 100.0, slip if 100 <= x < 400 else 2.0)
        L.lap_end(k)
    check("time learner: a faster last corner on the lap before exempts a slower slide in the first corner", bool(L.down[0]) and L.m[0] == 1.0, str(L.m))
    L = TL.CornerTimeLearner([100.0, 400.0, 700.0, 990.0], seed=3)
    for _ in range(3):
        for x in range(1000):
            L.tick(float(x), x / 100.0, 12.0 if 400 <= x < 700 else 5.0)
        L.reset_lap()
    check("time learner: slides do not raise a corner's normal sideslip", L.normal[1] == [] and len(L.normal[0]) == 3)
    # two steps on agreement (--optimum-time-agree): from the second judged pair, where the mean of all of them is clear and says the same
    def paired(L_, cost):
        """One pair in which corner 0 costs `cost` seconds per probe faster; returns the multiplier's change in steps."""
        m0, k = L_.m[0], paired.k
        for q in (k, k + 1):
            L_.reset_lap()
            T = 3.0 + cost * (L_.multipliers(q)[0] / m0 - 1.0) / L_.delta
            t = 0.0
            for x in range(1000):
                t += T / 300.0 if 100 <= x < 400 else 0.01
                L_.tick(float(x), t, 2.0)
            L_.lap_end(q)
        paired.k += 2
        return round((L_.m[0] - m0) / L_.step, 3)

    def moves(costs, **kw):
        L_ = TL.CornerTimeLearner([100.0, 400.0, 700.0, 990.0], delta=0.015, step=0.01, seed=7, **kw)
        paired.k = 0
        return [paired(L_, c) for c in costs]

    check("time learner: without the option one step a pair", moves([-0.07, -0.07]) == [1.0, 1.0])
    check("time learner: two steps from the second clear pair that agrees", moves([-0.07, -0.07], agree=0.06) == [1.0, 2.0], str(moves([-0.07, -0.07], agree=0.06)))
    check("time learner: agreement inside the noise moves one step", moves([-0.02, -0.02], agree=0.06) == [1.0, 1.0])
    check("time learner: a pair against the mean moves one step its own way", moves([-0.07, 0.02], agree=0.06) == [1.0, -1.0])
    # the section factors held within a pair (--optimum-time-hold)
    held = TL.held_factors([1.0, 1.1, 1.05], [1.02, 1.05, 1.0], [False, False, True])
    check("time learner: a pair keeps its first lap's factors, a cut after an incident applies at once", np.allclose(held, [1.0, 1.1, 1.0]), str(held))
    L = TL.CornerTimeLearner([100.0, 400.0, 700.0, 990.0], delta=0.02, seed=3)
    rid = np.array([0, 0, 1, 1, 2, 2])
    lapt(L, 0)
    hit = L.void(rid, np.ones(6), np.array([1.0, 1.0, 1.0, 0.97, 1.0, 1.0]))
    e = lapt(L, 1)
    check("time learner: a corner whose factors were cut within the pair is not timed", hit.tolist() == [1] and np.isnan(e[1]) and np.isfinite(e[0]) and L.m[1] == 1.0, str(e))
    lapt(L, 2)
    check("time learner: and is timed again in the next pair", np.isfinite(lapt(L, 3)[1]))
    # no probed lap steps down far from one corner to the next
    worst = 0.0
    for seed in range(1, 40):
        L = TL.CornerTimeLearner([100.0, 400.0, 700.0, 990.0], delta=0.02, seed=seed)
        for k in range(8):
            a = L.multipliers(k)
            worst = max(worst, float(np.max(a[:-1] - a[1:])))
    check("time learner: no probed lap steps down more than 1.5 probes between neighbouring corners", worst <= 1.5 * 0.02 + 1e-9, "%.4f" % worst)

    # corners with little sideslip room may not be asked for much more speed
    def plain(L_, slips):
        for _ in range(3):
            for x in range(1000):
                L_.tick(float(x), x / 100.0, slips[min(max(x - 100, 0) // 300, 2)] if x >= 100 else 0.0)
            L_.reset_lap()

    L = TL.CornerTimeLearner([100.0, 400.0, 700.0, 990.0], delta=0.01)
    plain(L, (3.0, 7.2, 8.9))
    check("time learner: caps follow each corner's sideslip room", np.allclose(L.caps(), [1.04, 1.012, 1.0006667], atol=1e-6), str(L.caps()))
    L.m[:] = 1.03
    check("time learner: no lap asks for more than the cap", all(np.all(L.multipliers(k) <= L.caps() + 1e-12) for k in range(8)) and np.all(L.multipliers() <= L.caps() + 1e-12))
    L = TL.CornerTimeLearner([100.0, 400.0, 700.0, 990.0], delta=0.02)
    plain(L, (3.0, 7.5, 3.0))
    slope2 = np.array([-3.0, -3.0, 0.0])

    def drive2(k):
        L.reset_lap()
        m = L.multipliers(k)
        T = 5.0 + slope2 * (m - 1.0)
        s, t = 0.0, 0.0
        while s < 999.0:
            j = min(int(max(s - 100.0, 0.0) // 300), 2)
            t += T[j] / 300.0 if s >= 100.0 else 0.02
            s += 1.0
            L.tick(s, t, 3.0)
        return L.lap_end(k)

    drive2(0)
    e = drive2(1)
    check("time learner: a capped pair gives the same cost per delta", np.allclose(e[:2], slope2[:2] * 0.02, atol=3e-3), str(np.round(e, 4)))
    # what follows a spin or a large time loss in a lap is its consequence, not those corners' own
    def lap3(L_, peaks, times=(5.0, 5.0, 5.0)):
        s, t = 0.0, 0.0
        while s < 999.0:
            j = min(int(max(s - 100.0, 0.0) // 300), 2)
            t += times[j] / 300.0 if s >= 100.0 else 0.02
            s += 1.0
            L_.tick(s, t, peaks[j] if s >= 100.0 else 0.0)

    seed = next(x for x in range(1, 500) if all(TL.CornerTimeLearner([100.0, 400.0, 700.0, 990.0], seed=x).signs(0) > 0))
    L = TL.CornerTimeLearner([100.0, 400.0, 700.0, 990.0], seed=seed)
    lap3(L, (40.0, 15.0, 12.0))
    L.lap_end(0)
    check("time learner: after a spin only the spinning corner is closed", not L.up[0] and bool(L.up[1] and L.up[2]) and L.m[1] == 1.0 and L.m[2] == 1.0, str(L.m))
    L = TL.CornerTimeLearner([100.0, 400.0, 700.0, 990.0], seed=seed, delta=0.02)
    lap3(L, (2.0, 2.0, 2.0), (9.0, 5.2, 5.2))
    L.lap_end(0)
    lap3(L, (2.0, 2.0, 2.0))
    e = L.lap_end(1)
    check("time learner: after a large time loss the later corners are not judged", np.isnan(e[1]) and np.isnan(e[2]) and L.m[1] == 1.0 and L.m[2] == 1.0, str(L.m))
    L = TL.CornerTimeLearner([100.0, 400.0, 700.0, 990.0])
    lap3(L, (5.0, 30.0, 7.0))
    L.reset_lap()
    check("time learner: a spin adds no normal sideslip after it", len(L.normal[0]) == 1 and L.normal[1] == [] and L.normal[2] == [])
    import json
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "e.json"
        check("time learner: no memory, nothing written", EM.add_time(p, L.m, 3) is False and not p.exists())
        p.write_text(json.dumps({"factors": [1.0]}), encoding="utf-8")
        EM.add_time(p, L.m, 3)
        check("time learner: multipliers through the event memory", np.allclose(EM.load_time(p, 3), L.m) and EM.load_time(p, 4) is None)


def t_speed_pattern():
    """The fixed pattern of the confirmation run: letters to signs, and a flat plan for all zeros."""
    from gtr2_driving.optimum import linetrial as LT
    g = LT.pattern_signs("ud0", 3)
    check("speed pattern letters", list(g) == [1.0, -1.0, 0.0], str(g))
    check("speed pattern zeros leave the plan flat", np.allclose(LT.speed_shape(np.arange(300) * 3 // 300, 0.0 * g, 0.02, 1.0), 1.0))
    bad = 0
    for text in ("ud", "udx"):
        try:
            LT.pattern_signs(text, 3)
        except ValueError:
            bad += 1
    check("speed pattern refuses a wrong length or letter", bad == 2, str(bad))


def t_speed_trial():
    """Plan M speed trial: regions between the plan's fastest points, mirrored lap pairs, a factor of 1 +- AMP inside each region."""
    from gtr2_driving.optimum import linetrial as LT
    s = np.arange(0.0, 3000.0, 2.0)
    v = 50.0 - 20.0 * np.cos(2.0 * np.pi * s / 1000.0)      # three corners, slowest at 0, 1000, 2000 m, fastest halfway between
    at = [0, 500, 1000]
    rid, starts = LT.regions(at, v)
    check("speed trial: each corner's region runs from the fastest point before it to the one after", starts == [1250, 250, 750] and rid[0] == 0 and rid[500] == 1 and rid[1000] == 2 and rid[249] == 0 and rid[251] == 1, str(starts))
    g = LT.speed_signs(3, 0, 3)
    check("speed trial: laps 0 and 1 mirrored, the same seed the same pattern", np.array_equal(g, -LT.speed_signs(3, 1, 3)) and np.array_equal(g, LT.speed_signs(3, 0, 3)) and set(np.abs(g)) == {1.0})
    f = LT.speed_shape(rid, np.array([1.0, -1.0, 1.0]), 0.02, 2.0)
    check("speed trial: 1 +- AMP inside a region, no step at its edge", abs(f[0] - 1.02) < 1e-9 and abs(f[500] - 0.98) < 1e-9 and np.abs(np.diff(f)).max() < 0.004 and len(f) == len(s), "%.4f" % np.abs(np.diff(f)).max())


def t_speed_probe():
    """Plan Passport: the speed probe's factor lies on the speed asked, after the ceiling, and comes off again."""
    from gtr2_driving.optimum import carbook as CB, longitudinal as LO
    s = np.arange(0.0, 1000.0, 2.0)
    L = LO.Longitudinal(s, np.full(len(s), 30.0), CB.CarBook("gt/maserati_mc12"))
    L.set_ceiling(np.full(len(s), 29.0))
    f = np.where(s < 500.0, 1.02, 0.98)
    L.set_probe(f)
    check("speed probe: the factor multiplies the speed asked after the ceiling", np.allclose(L.v, 29.0 * f) and np.allclose(L.raw, 30.0))
    L.v = np.full(len(s), 25.0)
    check("speed probe: it stays when the plan is set again", np.allclose(L.v, 25.0 * f))
    L.set_probe(None)
    check("speed probe: taken off, the plan and ceiling as before", np.allclose(L.v, 25.0) and abs(L.plan_at(100.0) - 25.0) < 1e-9)


def t_speed_test():
    """Plan Passport: practice's speed test keeps the quicker level of each corner region, and the event memory carries it."""
    import tempfile
    from pathlib import Path
    from gtr2_driving.optimum import speedtest as ST, eventmem as EM
    n = 4
    st = ST.SpeedTest([10.0, 200.0, 400.0, 600.0, 800.0], 0.015, 0.02, 7)
    check("speed test: every region gets each level once in three laps", all(sorted(st.L[b:b + 3, j]) == [-1, 0, 1] for b in (0, 3) for j in range(n)))
    base = np.array([10.0, 8.0, 12.0, 9.0])
    eff = np.zeros((n, 3))      # seconds by region at -, planned, +
    eff[0, 2], eff[2, 0], eff[3, 2] = -0.15, -0.15, 0.2
    lap = np.arange(ST.LAPS, dtype=float)[:, None] * base / base.sum() * -0.3      # fuel and tyres: every lap 0.3 s quicker
    T = base + lap + eff[np.arange(n), st.L + 1]
    keep = ST.judge(T, st.L, 0.02)
    check("speed test: a region quicker asked faster keeps it, one quicker asked slower keeps that, a slower faster level is not kept", keep[0] == 1 and keep[2] == -1 and keep[3] != 1, str(keep))
    check("speed test: a region that left the track on a faster lap may not be asked faster", ST.judge(T, st.L, 0.02, np.array([True, False, False, False]))[0] != 1)
    check("speed test: nothing is kept without timed laps", not ST.judge(np.full((ST.LAPS, n), np.nan), st.L, 0.02).any())
    S = T.copy()
    S[1, 1] += 3.0      # one lap loses 3 s in one region (off the road)
    check("speed test: a spoiled lap is left out, and alone", list(ST.spoiled(S, np.ones(ST.LAPS, bool))) == [False, True, False, False, False, False] and not ST.spoiled(T, np.ones(ST.LAPS, bool)).any())
    S[1] = np.nan
    D = T.copy()
    D[1, 1] += 3.0
    check("speed test: a spoiled lap changes no pick beyond leaving it out", list(ST.judge(D, st.L, 0.02)) == list(ST.judge(S, st.L, 0.02)), str(ST.judge(D, st.L, 0.02)))
    st = ST.SpeedTest([10.0, 200.0, 400.0, 600.0, 800.0], 0.015, 0.02, 7)
    for k in range(ST.LAPS):
        now, s0 = 0.0, 0.0
        times = T[k]
        st.tick(5.0, 0.0)
        for j in range(n):
            a, b = st.bounds[j], st.bounds[j + 1]
            st.tick(a + 0.001, now)
            now += times[j]
            st.tick(b - 0.001, now - 1e-6)
        st.tick(800.001, now)
        st.lap_end(k)
    check("speed test: region times read from the crossings", np.allclose(st.T, T, atol=1e-2), str(np.abs(st.T - T).max()))
    st.bad(0, int(np.flatnonzero(st.L[:, 0] == 1)[0]))
    check("speed test: trim is one factor per region", st.trim()[0] != 1.015 and st.trim()[2] == 0.985)
    b = [10.0, 200.0, 400.0, 600.0, 800.0]
    one, two = ST.SpeedTest(b, 0.015, 0.02, 7), ST.SpeedTest(b, 0.015, 0.02, 7, [1.015, 1.0, 0.985, 1.03])
    check("speed test: without an earlier test the levels are asked around the plan", all(np.allclose(one.shift(k), 0.015 * one.levels_for(k)) for k in range(ST.LAPS)) and not one.shift(-1).any())
    check("speed test: a second round asks around what the first kept", np.allclose(two.shift(0), [0.015, 0.0, -0.015, 0.03] + 0.015 * two.levels_for(0)) and np.allclose(two.shift(ST.LAPS), [0.015, 0.0, -0.015, 0.03]))
    check("speed test: a second round with nothing timed keeps the first's factors", np.allclose(two.trim(), [1.015, 1.0, 0.985, 1.03]))
    two.T = st.T.copy()
    two.L = st.L.copy()
    check("speed test: a second round stays within 3 % of the plan", two.trim().max() <= 1.03 + 1e-9 and two.trim().min() >= 0.97 - 1e-9 and np.isclose(two.trim()[0], 1.03), str(two.trim()))
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "m.json"
        check("speed test: nothing written without a practice memory", not EM.add_trim(p, [1.0] * n) and EM.load_trim(p, n) is None)
        EM.save(p, {"k": 1}, [1.0], 10)
        check("speed test: trim round trip", EM.add_trim(p, [1.015, 1.0, 0.985, 1.0]) and EM.load_trim(p, n) == [1.015, 1.0, 0.985, 1.0] and EM.load_trim(p, 5) is None)


def t_section_factors():
    """K24: off it is the old step; on, it keeps the sections' own values away from the boundaries and has no step."""
    from gtr2_driving.optimum.longitudinal import section_factors
    s, f = np.arange(0.0, 1000.0, 1.0), [1.0, 1.04, 0.98, 1.0]
    a, b = section_factors(s, f), section_factors(s, f, 100.0)
    old = np.asarray(f)[np.minimum((s // 250.0).astype(int), 3)]
    check("section factors joined without a step", np.array_equal(a, old) and np.abs(np.diff(b)).max() < 0.0007 and np.allclose(b[[125, 375, 625, 900]], f) and abs(b[500] - 1.01) < 1e-6, "largest step %.4f" % np.abs(np.diff(b)).max())


def t_unwind_grip():
    """K25: the unwind gate gives the throttle the tyres have left, past the tightest point only, never under its old cap, nothing at 0."""
    from gtr2_driving.optimum import carbook as CB, longitudinal as LO
    g = LO.UnwindGrip(1.0)
    r = [g.step(1.0, 0.8, 0.05) for _ in range(5)] + [g.step(0.7, 0.9, 0.05), g.step(0.5, 1.0, 0.05), g.step(1.0, 1.0, 0.05)]
    check("unwind share from the worse axle, up slowly, down at once", np.allclose(r, [0.2, 0.4, 0.5, 0.5, 0.5, 0.25, 0.0, 0.2]), str(np.round(r, 2)))
    def settled(out, inside=0.75):
        g = LO.UnwindGrip(1.0, inside)
        return [g.step(0.75, 0.9, 0.1, out) for _ in range(6)][-1]
    r = [settled(0.0), settled(0.25), settled(0.5), settled(3.0), settled(0.0, 0.0)]
    check("unwind share: the lower level on the line only, back to the top half a metre outside", np.allclose(r, [1.0, 0.15 / 0.275, 0.375, 0.375, 0.375]), str(np.round(r, 3)))
    x = np.arange(0.0, 1000.0, 5.0)
    k = np.interp(x, (0, 400, 500, 620, 1000), (0.0, 0.004, 0.014, 0.0125, 0.0))
    def pedal(s, share):
        lon = LO.Longitudinal(x, np.full(len(x), 36.0), CB.CarBook("gt/maserati_mc12"))
        lon.accel_law, lon.kappa, lon.unwind_kappa, lon.unwind_lat, lon.unwind_share = 0.9, k, 0.006, 8.0, share
        return lon.step(s, 34.0)[0]
    a, b = [pedal(s, 0.0) for s in (470.0, 520.0)], [pedal(s, 0.5) for s in (470.0, 520.0)]
    check("unwind share acts past the tightest point only", a[0] == b[0] and a[1] < 0.35 and 0.5 < b[1] < 0.7, "%s -> %s" % (np.round(a, 2), np.round(b, 2)))
    def early(u, m):
        lon = LO.Longitudinal(x, np.full(len(x), 36.0), CB.CarBook("gt/maserati_mc12"))
        lon.accel_law, lon.kappa, lon.unwind_kappa, lon.unwind_lat, lon.unwind_share, lon.unwind_ahead = 0.9, k, 0.006, 8.0, 0.5, m
        return lon.step(470.0, u)[0]
    c = [early(32.0, 0.0), early(32.0, 1.0), early(35.5, 1.0)]
    check("K37: before the tightest point only while well under the plan ahead", c[0] < 0.35 and 0.5 < c[1] < 0.7 and c[2] < 0.35, str(np.round(c, 2)))


def t_edge_room():
    """K42: an error off the line matters by the track left beside the car."""
    from gtr2_driving.optimum import longitudinal as LO
    sides = (np.array([1.0, 9.0]), np.array([8.6, 1.0]))
    check("K42: 2 m inside the line with 8.6 m beside it leaves 6.6 m", abs(LO.edge_room(2.0, 0, sides) - 6.6) < 1e-9)
    check("K42: the same 2 m towards the near edge is over it", LO.edge_room(-2.0, 0, sides) < 0.0 and LO.edge_room(2.0, 1, sides) < 0.0)
    check("K42: a path without its edges counts every error", LO.edge_room(2.1, 0, None) == 0.0)


def t_run_record():
    """One record per run: two runs in the same second keep apart, fuel start and end are readings, no user name is written."""
    import json as js
    import tempfile
    sys.path.insert(0, str(Path(__file__).resolve().parent / "gtr2_driving"))
    import runrecord
    with tempfile.TemporaryDirectory() as tmp:
        user = "C:" + "\\Users\\" + "somebody\\x.npz"
        a, b = (runrecord.RunRecord(tmp, {"path": user, "_wd": 1}, stamp="20260101_000000") for _ in range(2))
        for x in (21.4, None, 0.9):
            a.fuel(x)
        a.event("1.00 SHIFT up\n")
        b.event("other\n")
        a.lap({"lap": 1, "time": 106.1})
        a.close("completed")
        b.close()
        text = (Path(tmp) / ("run_%s.json" % a.id)).read_text(encoding="utf-8")
        ja = js.loads(text)
        check("run record: two runs, two ids, each its own events", a.id != b.id and (Path(tmp) / ja["files"]["events"]).read_text(encoding="utf-8") == "1.00 SHIFT up\n")
        check("run record: fuel 21.4 to 0.9, one lap, outcome; no user name", (ja["fuel_start"], ja["fuel_end"], len(ja["laps"]), ja["outcome"]) == (21.4, 0.9, 1, "completed") and "somebody" not in text and "_wd" not in text)


def t_time_alt():
    from gtr2_driving.optimum import timelearn as TL
    L = TL.CornerTimeLearner([100.0, 400.0, 700.0, 990.0], delta=0.01, step=0.01)
    L.m = np.array([1.03, 1.02, 1.04])
    B = L.extended(3, 0.01)
    check("time alt: only the corners at the most three pairs allow go further, not above hi", np.allclose(B, [1.04, 1.02, 1.04]), str(B))
    check("time alt: with no pairs saved every corner at nominal or above moves", np.allclose(L.extended(0, 0.01), [1.04, 1.03, 1.04]), str(L.extended(0, 0.01)))
    rid = np.array([0] * 30 + [1] * 30 + [2] * 30)
    check("time alt: the shape of the learned multipliers is factor()", np.allclose(L.shape(rid, L.multipliers(None), 10.0), L.factor(rid, None, 10.0)), "")


def t_cold_scale():
    import tempfile
    from pathlib import Path
    from gtr2_driving.optimum import timelearn as TL, eventmem as EM
    check("cold scale: none at practice's first lap, all at the coolest learning lap, between in between", TL.warmth(334.0, 334.0, 350.0) == 0.0 and TL.warmth(360.0, 334.0, 350.0) == 1.0 and abs(TL.warmth(342.0, 334.0, 350.0) - 0.5) < 1e-9, "")
    check("cold scale: only increases are scaled; a slower corner stays as learned", np.allclose(TL.warm_scaled([1.04, 0.98, 1.0], 0.25), [1.01, 0.98, 1.0]), str(TL.warm_scaled([1.04, 0.98, 1.0], 0.25)))
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "m.json"
        check("cold scale: no memory, nothing written", not EM.add_tyre(p, 334.0, 350.0) and not p.exists(), "")
        EM.save(p, {"car": "x"}, [1.0, 1.0], 10)
        EM.add_time(p, [1.01], 3)
        EM.add_tyre(p, 334.0, 350.0)
        check("cold scale: the temperatures are kept beside the multipliers", EM.load_tyre(p) == (334.0, 350.0) and EM.load_time(p, 1) == [1.01], str(EM.load_tyre(p)))
        EM.add_tyre(p, 349.0, 350.0)
        check("cold scale: less than 3 K apart is not used", EM.load_tyre(p) is None, "")


def t_note_tyre():
    from gtr2_driving.optimum import timelearn as TL
    S = {}
    TL.note_tyre(S, 0, 4, 330.0, False)
    check("tyre note: nothing taken before flying lap 1", S == {}, str(S))
    TL.note_tyre(S, 1, 4, 331.0, False)      # the tracker takes over on the line: no lap change is seen
    TL.note_tyre(S, 1, 4, 340.0, False)
    check("tyre note: cold is the first pass on lap 1, without a lap change", S == {"cold": 331.0}, str(S))
    saves = [TL.note_tyre(S, n, 4, t, True) for n, t in ((2, 352.0), (3, 358.0), (5, 360.0), (6, 359.0))]
    check("tyre note: the reference is the coolest learning lap start, saved from then on", saves == [False, False, True, True] and S["ref"] == 359.0, str((saves, S)))


def t_time_bold():
    from gtr2_driving.optimum import timelearn as TL

    def pairs(n, gain, **kw):
        L = TL.CornerTimeLearner([100.0, 400.0, 700.0, 990.0], delta=0.01, step=0.01, **kw)
        for k in range(2 * n):      # a car whose region times fall by `gain` seconds per probe of asked speed
            L.cross = [0.0] + list(np.cumsum(10.0 - np.asarray(gain) * (L.multipliers(k) - 1.0) / 0.01))
            L.lap_end(k)
        return L.m
    gain = [0.05, 0.02, -0.05]
    check("bold: off, every clear pair moves one step", np.allclose(pairs(1, gain), [1.01, 1.01, 0.99]), str(pairs(1, gain)))
    m = pairs(1, gain, bold=0.03)
    check("bold: a pair beyond the threshold moves two, either way; a smaller one still one", np.allclose(m, [1.02, 1.01, 0.98]), str(m))
    m = pairs(3, gain, bold=0.03)
    check("bold: still bounded at 0.96 and 1.04", np.allclose(m, [1.04, 1.03, 0.96]), str(m))


def t_slide_timer():
    """K38: one continuous slide of 0.2 s at any loop rate; broken dips and wheelspin on the power are none."""
    from gtr2_driving.optimum import longitudinal as LO
    def longest(dt, front, rear, power=False, braking=False):
        m = LO.SlideTimer()
        return max(m.step(j * dt, 3, front(j * dt), rear(j * dt), power, braking) for j in range(int(round(0.6 / dt))))
    ok_, dip = (lambda t: 0.8), (lambda t: 0.4 if t % 0.15 < 0.1 else 0.8)
    one = lambda t: 0.4 if 0.1 <= t < 0.35 else 0.8
    r = [longest(dt, one, ok_) for dt in (0.01, 0.0225)] + [longest(0.01, ok_, one)]
    n = [longest(0.01, dip, dip), longest(0.01, ok_, one, power=True), longest(0.01, one, one, braking=True)]
    check("slide: one of 0.25 s found at 100 and 44 Hz; dips, wheelspin and braking are none", min(r) >= 0.2 > max(n), "%s %s" % (np.round(r, 2), np.round(n, 2)))


def t_line_trial():
    """K39: mirrored lap pairs, shifts inside the edge margin, and the effects recovered from made-up lap times."""
    import importlib.util
    from gtr2_driving.optimum import linetrial as LT
    spec = importlib.util.spec_from_file_location("lt_read", Path(__file__).resolve().parent / "gtr2-line-trial.py")
    R = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(R)
    check("line trial: laps 2 and 3 mirrored, pairs differ, same seed same pattern", np.array_equal(LT.signs(5, 2, 30), -LT.signs(5, 3, 30)) and not np.array_equal(np.abs(LT.signs(5, 2, 30) - LT.signs(5, 4, 30)).sum(), 0.0) and np.array_equal(LT.signs(5, 4, 30), LT.signs(5, 4, 30)))
    a = np.arange(0.0, 2.0 * np.pi, 0.01)
    s, X, Y = 500.0 * a, 500.0 * np.sin(a), 500.0 * np.cos(a)      # a circle, turning to the right
    v = 70.0 - 5.0 * np.cos((s - 1500.0) / 500.0)
    t = LT.LineTrial(s, X, Y, a + 0.5 * np.pi, np.full(len(a), 0.002), v, np.full(len(a), 9.0), np.full(len(a), 0.4), 5)
    r = [np.hypot(*t.lap(n)[:2]) for n in range(1, 8)]
    check("line trial: lap 1 unshifted, shifts within the margin", len(t.at) == 1 and np.allclose(r[0], 500.0) and 0.1 < max(abs(x - 500.0).max() for x in r[1:]) < 0.6 and min(x.min() for x in r) >= 499.89, "%.2f %.2f" % (min(x.min() for x in r), max(x.max() for x in r)))
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "shift.json"
        LT.save(f, "x/line.npz", [0.0, -1.0, 0.0])
        Xn, Yn, _, m = t.shifted(LT.load(f, "y/line.npz")[0])
        keeps = LT.load(f, "y/line.npz")[2]
        LT.save(Path(tmp) / "three.json", "x/line.npz", [1.0, 0.0, 0.0], 0.4, speeds=False)
        three = LT.load(Path(tmp) / "three.json", "y/line.npz")
        check("line shifts: the file says whether the speed factor applies, and keeps its size", keeps is True and three[2] is False and three[1] == 0.4, str(three))
        try:
            other = bool(LT.load(f, "other.npz"))
        except ValueError:
            other = "refused"
    z = np.hypot(Xn, Yn)
    check("line trial: a faster shift to the outside is driven as such, another line's shifts refused", abs(z.max() - 500.25) < 0.02 and abs(np.abs(m).max() - 0.25) < 0.01 and other == "refused", "%.2f" % z.max())
    rng, true = np.random.default_rng(1), np.array([0.03, -0.02, 0.0])
    P = np.array([LT.signs(k, n, 3) for k in range(6) for n in (2, 4, 6)])
    c, e = R.fit(2.0 * P @ true + 0.05 + rng.normal(0.0, 0.03, len(P)), P)
    check("line trial: effects recovered within three standard errors", (abs(c - true) < 3.0 * e).all() and e.max() < 0.01, "%s +- %s" % (np.round(c, 3), np.round(e, 3)))


def t_line_trial_three():
    """Three-level line probe: balanced levels, the speeds left alone, and a curved effect recovered from made-up lap times."""
    import importlib.util
    from gtr2_driving.optimum import linetrial as LT
    spec = importlib.util.spec_from_file_location("lt_read3", Path(__file__).resolve().parent / "gtr2-line-trial.py")
    R = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(R)
    L = np.array([LT.levels(9, n, 30) for n in range(3, 9)])
    check("line probe: each three laps give each shift each level once", all(sorted(L[k:k + 3, j]) == [-1.0, 0.0, 1.0] for k in (0, 3) for j in range(30)) and not np.array_equal(L[:3], L[3:]))
    a = np.arange(0.0, 2.0 * np.pi, 0.01)
    s, X, Y = 500.0 * a, 500.0 * np.sin(a), 500.0 * np.cos(a)
    v = 70.0 - 5.0 * np.cos((s - 1500.0) / 500.0)
    t = LT.LineTrial(s, X, Y, a + 0.5 * np.pi, np.full(len(a), 0.002), v, np.full(len(a), 9.0), np.full(len(a), 9.0), 9, 0.4, True)
    X3, Y3, f, g = t.lap(3)
    check("line probe: the planned speeds are left alone, the line moves by the level", np.allclose(f, 1.0) and len(g) == 3 and abs(np.abs(np.hypot(X3, Y3) - 500.0).max() - 0.4 * float(np.abs(g).max())) < 0.2)
    rng = np.random.default_rng(2)
    P = np.array([LT.levels(k, n, 3) for k in range(8) for n in range(3, 9)])
    ses = np.repeat(np.arange(8), 6)
    lin, cur = np.array([0.03, 0.0, -0.02]), np.array([0.01, 0.02, 0.0])
    num = np.tile(np.arange(3, 9), 8)
    T = 10.0 + 0.1 * ses - 0.02 * num + P @ lin + (P ** 2) @ cur + rng.normal(0.0, 0.01, len(P))
    c, e = R.fit_three(T, P, ses, num)
    want = np.c_[lin + cur, -lin + cur]
    check("line probe: the time at each level recovered within three standard errors, session offsets and lap trend taken out", (np.abs(c - want) < 3.0 * e).all() and e.max() < 0.01, "%s +- %s" % (np.round(c, 3).tolist(), np.round(e, 3).tolist()))
    T[[5, 17]] += 0.8      # two laps that lost most of a second for reasons of their own
    c1, _ = R.fit_three(T, P, ses, num)
    c2, _ = R.fit_three(T, P, ses, num, robust=True)
    check("line probe: two slow laps of their own bend the plain fit, not the robust one", np.abs(c1 - want).max() > 0.03 and np.abs(c2 - want).max() < 0.015, "plain %.3f robust %.3f" % (np.abs(c1 - want).max(), np.abs(c2 - want).max()))
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "old.json"
        LT.save(f, "x/line.npz", [1.0, -1.0, 0.0], 0.4, speeds=False)
        both, amp = LT.combine(f, "y/line.npz", [1.0, 1.0, 0.0], 0.4)
        try:
            LT.combine(f, "y/line.npz", [0.0, 0.0, 0.0], 0.4, speeds=True)
            mixed = "taken"
        except ValueError:
            mixed = "refused"
    check("line probe: old and new moves written as one set, a set with scaled speeds refused", amp == 0.8 and both == [1.0, 0.0, 0.0] and mixed == "refused", "%s %s %s" % (both, amp, mixed))
    wide = LT.LineTrial(s, X, Y, a + 0.5 * np.pi, np.full(len(a), 0.002), v, np.full(len(a), 0.9), np.full(len(a), 0.9), 9, 0.4, True)
    X1, Y1, _, m1 = wide.shifted([0.0, 1.0, 0.0])
    on = LT.LineTrial(s, X1, Y1, a + 0.5 * np.pi, np.full(len(a), 0.002), v, 0.9 + m1, 0.9 - m1, 9, 0.4, True)
    m2 = on.shifted([0.0, 1.0, 0.0])[3]
    check("line probe: a trial on a shifted line stops at the same edge margin", abs(np.abs(m1).max() - 0.4) < 0.01 and abs(np.abs(m1 + m2).max() - 0.6) < 0.01, "%.3f %.3f" % (np.abs(m1).max(), np.abs(m1 + m2).max()))


def t_early_throttle_below():
    """A blocked region starts as taken back and stays so; the others are tried and can be taken back as before."""
    from gtr2_driving.optimum import longitudinal as LO
    e = LO.EarlyThrottle(3, [False, True, False])
    first = [e.step(j, 0.2, 0.3)[0] for j in (0, 1, 2)]
    again = e.step(0, 0.0, 0.0)[0]
    check("early throttle: a blocked corner gets none from the start, the others until taken back", first == [False, True, False] and again is True and LO.EarlyThrottle(3).revoked == [False] * 3, "%s %s" % (first, again))


def t_event_memory():
    """Q-min: practice's factors come back exactly for the same track, car, path and plan, and are refused for anything else, damaged or gone."""
    import argparse, tempfile
    from gtr2_driving.optimum import eventmem as EM
    a = argparse.Namespace(optimum_path="x/optimum_path.npz", optimum_pedals=1.06, optimum_brake_decel=13.0, optimum_lat_max=22.5, optimum_learn_up=0.02,
                           optimum_grip_plan=0.1, optimum_grip_target=0.45, optimum_factor_blend=0.0)
    def refused(*x):
        try:
            EM.load(*x)
        except ValueError:
            return True
        return False
    with tempfile.TemporaryDirectory() as d:
        p, k, f = Path(d) / "m.json", EM.key("4imol", "gt/maserati_mc12", a), [1.0, 1.0312, 0.988]
        gone = refused(p, k)
        EM.save(p, k, f, 4)
        same = EM.load(p, k, 3) == f
        a.optimum_brake_decel = 14.0
        other = refused(p, EM.key("4imol", "gt/maserati_mc12", a)) and refused(p, EM.key("monza", "gt/maserati_mc12", a)) and refused(p, k, 20)
        EM.save(p, k, [1.0, 2.0, 1.0], 4)
        odd = refused(p, k)
        p.write_text("{", encoding="utf-8")
        check("event memory: same event only", gone and same and other and odd and refused(p, k), str((gone, same, other, odd)))


def t_event_runner():
    """Q-min: the fuel change touches its one line only; practice judged by track limits lets an impact through and nothing else."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("lap_check", Path(__file__).resolve().parent / "gtr2-lap-check.py")
    LC = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(LC)
    data = b"FuelRange=(1.0, 1.0, 100)\r\nFuelSetting=49\r\n// \xe9\r\n"
    new = LC.with_fuel(data, 11)
    try:
        LC.with_fuel(data + data, 11)
        twice = False
    except ValueError:
        twice = True
    lap = lambda clean, lim, hits=0, floor=0: {"clean": clean, "track_limits": lim, "impacts": hits, "floor_hits": floor}
    ok, hit, off = [lap(True, 0)] * 10, [lap(True, 0)] * 9 + [lap(False, 0, 1, 1)], [lap(True, 0)] * 9 + [lap(False, 1)]
    wall = [lap(True, 0)] * 9 + [lap(False, 0, 2, 1)]
    from gtr2_driving.telecheck import hit_kind
    kinds = [hit_kind(*x) for x in (("Kerbs21", 34.9, 0.8, 76.7), ("Kerbs21", 12.0, 2.0, 30.0), ("Barrier30", -0.5, -17.2, 25.3), ("Barrier30", 0.1, 30.0, 5.0), ("Wall01", 0.2, 1.0, -40.0), (None, 40.0, 0.0, 50.0))]
    check("impact kinds: floor, front, side, rear, else unknown", kinds == ["floor", "unknown", "front", "side", "rear", "unknown"], str(kinds))
    E = lambda laps, by: LC.learned_enough({"session_laps": laps}, 10, by)
    from gtr2_driving.telecheck import failing
    f_ = [{"kind": "floor", "pit": False}] * 10
    J = lambda im: LC.judge({"outcome": "completed", "impacts": im, "track_limit_events": 0, "track_limit_list": []})[0]
    check("the underbody on a kerb does not fail a lap; a wall, an unknown hit and an old result do", hit_kind("Kerbs21", 21.7, 1.7, 74.1) == "floor" and J(f_)
          and not J(failing(f_ + [{"kind": "front"}])) and not J([{"kind": "unknown"}]) and not J([{"a": 70.0}]))
    check("event runner: fuel line and practice rule", new == data.replace(b"=49", b"=11") and twice and E(ok, "clean") and not E(hit, "clean") and E(hit, "limits")
          and not E(off, "limits") and not E(wall, "limits") and not E(ok[:9], "limits"))
    check("event practice judged by completion: off-tracks and hits pass, a missing lap does not", E(off, "completed") and E(wall, "completed") and not E(ok[:9], "completed"))


def t_traction():
    """K43, K44: the throttle follows what both axles can carry; a lifted driven wheel slows its rise, never lowers it."""
    from gtr2_driving.optimum.longitudinal import LightWheel, Traction
    W = lambda ff, sf, fr, sr: [{"load": ff / 2, "lat": sf / 2}] * 2 + [{"load": fr / 2, "lat": sr / 2}] * 2
    def cap(w, hz=50, n=100, ease=1.0):
        t = Traction(0.96)
        for _ in range(n):
            c = t.step(w, 2.0, 37.0, 7900.0, 1.0 / hz, ease)
        return c, t.by
    room, sat, light = cap(W(6350, 8600, 9450, 10100)), cap(W(5650, 8600, 9150, 10250)), cap(W(6350, 8600, 6900, 10100))
    a, b = cap(W(5650, 8600, 9150, 10250), 44), cap(W(5650, 8600, 9150, 10250), 100)
    check("traction: room on both axles gives power, a full front or a light rear holds it back, an opening turn frees it", room[0] > 0.9 and sat[0] < 0.6 and sat[1] == "front"
          and light[0] < 0.4 and light[1] == "rear" and cap(W(5650, 8600, 9150, 10250), ease=0.8)[0] > 0.9 and abs(a[0] - b[0]) < 0.01, "%.2f %.2f %.2f" % (room[0], sat[0], light[0]))
    def lift(hz):
        l, out = LightWheel(), []
        for i in range(hz):
            t = i / hz
            out.append(l.step(0.0 if 0.2 <= t < 0.4 else 3000.0, 7000.0, 0.4 if t < 0.2 else 1.0, True, 1.0 / hz))
        return out
    o, q = lift(50), lift(100)
    check("light wheel: the throttle rises slowly while a driven wheel is up, then promptly, at any loop rate", max(o[:20]) < 0.65 and o[-1] == 1.0 and o[32] > 0.9 and abs(o[19] - q[39]) < 0.03
          and LightWheel().step(0.0, 7000.0, 0.0, True, 0.02) == 0.0 and LightWheel().step(0.0, 7000.0, 1.0, False, 0.02) == 1.0, "%.2f %.2f" % (o[19], o[32]))


def t_wide_room():
    """K45: room moves the easing out, drift towards the edge takes it back, no room changes nothing."""
    from gtr2_driving.optimum.longitudinal import ThrottleEase, wide_by_room as w
    E = lambda out, ahead, room: ThrottleEase(0.45, 0.2, 1.0).step(1.0, max(0.0, w(out, ahead, room, 1.0, 0.5)), 1.0)
    check("wide by room: 1.2 m off the path is free with 3 m to the edge, not with 1.5 m, nor when drifting fast", E(1.2, 1.3, 3.0) == 1.0 and E(1.2, 1.3, 1.5) == ThrottleEase(0.45, 0.2, 1.0).step(1.0, 1.2, 1.0) < 0.2
          and E(1.2, 2.9, 3.0) < 0.2 and w(0.4, 0.4, 0.2, 1.0, 0.5) == 0.4)


def t_room_power():
    """K46: an exit with room takes full power, a narrow one only what the front axle can turn, drift lowers it, no loop-rate effect."""
    from gtr2_driving.optimum.longitudinal import RoomPower
    curv = [0.0110 - 0.0005 * j for j in range(10)]
    def allowed(room, drift=0.0, hz=50, out=0.5):
        r = RoomPower(0.0)
        for i in range(hz):
            a = r.step(6000.0, 38.0, out + drift * (i / hz - 1.0), curv, [room] * 10, 1.0 / hz)
        return r, a
    (r, wide), (_, tight), (_, adrift) = allowed(9.0), allowed(1.2), allowed(1.2, 1.5)
    check("room power: full with room, less when narrow, least when drifting out, same at 44 and 100 Hz", wide == r.TOP and adrift < tight < wide and abs(allowed(1.2, 1.5, 44)[1] - allowed(1.2, 1.5, 100)[1]) < 0.5
          and r.pedal(0.0, 38.0, 7900.0) < r.pedal(3.0, 38.0, 7900.0) < 1.0, "%.1f %.1f %.1f" % (wide, tight, adrift))


def t_fuel_budget():
    """Plan 12 section 59: the runs of 2026-12-17 fit, the 20-lap practice on 50 L does not, and the line check ends a lap that cannot finish."""
    import fuelbudget as f
    check("fuel budget: 10 laps on 50 L, 7 on 28 L, 4 on 18 L fit; 20 on 50 L does not; 2.4 L at the line ends the session", f.laps_possible(50) == 13
          and f.laps_possible(28) == 7 and f.laps_possible(18) == 4 and f.needed(20) > 50 and not f.one_more_lap(2.42) and f.one_more_lap(4.18))


def t_traction_room():
    """K47: full extra power with room, none at the edge, drift outward counts half a second ahead."""
    from gtr2_driving.optimum.longitudinal import room_share as r
    check("traction room: room gives all, the edge none, outward drift takes it early", r(0.5, 0.0, 3.0) == 1.0 and r(1.5, 0.0, 1.5) == 0.0
          and r(0.5, 2.0, 2.0) < r(0.5, 0.0, 2.0) and r(0.5, -2.0, 2.0) == r(0.5, 0.0, 2.0))


def t_exit_supervisor():
    """K48: on a straight every level fits; in a tight bend near the edge full throttle predicts less room than holding; step() never limits under the driven throttle."""
    import numpy as np
    from gtr2_driving.optimum.rollout import ExitSupervisor as X
    s = np.arange(0.0, 2000.0, 5.0); r = 200.0; a = s / r
    x, z = r * np.sin(a), r * (1 - np.cos(a))
    k = np.full_like(s, -1.0 / r)
    sup = X(s, x, z, k, np.full_like(s, 2.0), np.full_like(s, 2.0), 0.5)
    w = sup.margins(x[10], z[10], np.cos(a[10]), np.sin(a[10]), 40.0, 0.25, 10)
    st = X(s, s, 0 * s, 0 * s, np.full_like(s, 5.0), np.full_like(s, 5.0), 0.5)
    ws = st.margins(50.0, 0.0, 1.0, 0.0, 40.0, 0.25, 10)
    st.step(0.0, 50.0, 0.0, 40.0, 0.3, 10); al = st.step(0.12, 54.8, 0.0, 40.0, 0.3, 11)
    check("exit supervisor: straight fits at every level, bend loses room with more throttle, never under the driven throttle",
          bool((ws > 4.0).all()) and w[-1] <= w[0] + 1e-6 and al >= 0.3)


def t_kerb_cost():
    """gtr2-kerb-cost.py: one row's extra loss is found, steady braking is not; a known cost comes back from grouped data."""
    import importlib.util
    import numpy as np
    sp = importlib.util.spec_from_file_location("kerb_cost", Path(__file__).resolve().parent / "gtr2-kerb-cost.py")
    K = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(K)
    t = np.arange(60) * 0.023
    v = 40.0 - 12.0 * t
    w = v - 0.4 * (np.arange(60) >= 30)
    r = np.random.default_rng(1)
    g = np.repeat(np.arange(30), 6)
    x = r.normal(1.0, 0.3, (180, 1))
    y = 0.05 * x[:, 0] + g * 0.1 + r.normal(0.0, 0.01, 180)
    c, e = K.within(y, x, g)
    check("kerb cost: a strike's speed loss without the braking, and its time cost", K.row_loss(t, v).sum() == 0.0 and abs(K.row_loss(t, w).sum() - 0.4) < 0.02
          and abs(c[0] - 0.05) < 4 * e[0] and K.verdict(c[0], e[0]) == "costs time" and K.verdict(0.01, 0.01) == "no effect shown", "%.3f +- %.3f" % (c[0], e[0]))


def t_wide_ahead():
    """K26: drifting out at 2 m/s and 0.6 m wide counts as 1.2 m with 0.3 s ahead, in a left and a right turn; drifting back or inside it adds nothing."""
    from gtr2_driving.optimum.longitudinal import WideAhead
    def run(side, rate, start, n=60):
        w, r = WideAhead(0.3), 0.0
        for i in range(n):
            r = w.step(-side * (start + rate * 0.01 * i), 0.1 * side, 0.01)
        return r
    r = [run(1, 2.0, -0.58), run(-1, 2.0, -0.58), run(1, -2.0, 1.78), run(1, 2.0, -3.0)]
    check("wide ahead: now plus the outward drift", np.allclose(r, [1.2, 1.2, 0.6, 0.0], atol=0.02), str(np.round(r, 2)))


def t_gear_top_lat():
    """K28: the lateral where a gear runs out of revs: in the bend, past it, and 0 when braking comes first."""
    from gtr2_driving import cargears
    s = [10.0 * i for i in range(100)]
    v = [30.0 + 0.2 * i if i < 60 else 42.0 - 0.5 * (i - 60) for i in range(100)]
    lat = [12.0 if i < 30 else 2.0 for i in range(100)]
    r = [cargears.planned_top_lateral(s, v, lat, 1000.0, 0.0, x, w) for x, w in ((35.0, 99.0), (39.0, 99.0), (45.0, 99.0), (35.0, 4.0))]
    check("gear top lateral: in the bend, after it, never reached, too far off", r == [12.0, 2.0, 0.0, 0.0], str(r))


def t_shift_point():
    """K29: with the revs rising 900 a second the command comes about 45 rpm early, steady revs wait for the target, and a gear change starts the rate afresh."""
    from gtr2_driving.cargears import ShiftPoint
    sp, at = ShiftPoint(7280.0), None
    for i in range(200):
        if sp.step(i * 0.02, 6000.0 + 18.0 * i, 2):
            at = 6000.0 + 18.0 * i
            break
    st = ShiftPoint(7280.0)
    steady = any(st.step(i * 0.02, 7270.0, 2) for i in range(50))
    jump = st.step(1.02, 7200.0, 3)
    check("shift point: leads the rising revs", 7225.0 <= at <= 7255.0 and not steady and not jump, "at %.0f rpm" % at)


def t_flaring():
    """K33: the recorded false upshift (7433 rpm in 2nd at 10 m/s) is a flare; the same revs with the wheels turning as fast (wheelspin or a real upshift) are not."""
    from gtr2_driving.cargears import flaring
    real = 7280.0 / 6.41 / 9.5493
    r = [flaring(7433.0, 31.0, 6.41, 1.5), flaring(7280.0, real, 6.41, 1.5), flaring(1900.0, 31.0, 6.41, 1.5), flaring(800.0, 0.0, 10.0, 1.5)]
    check("flare: clutch in, real upshift, rolling, idling at rest", r == [True, False, False, False], str(r))


def t_sustained_grip():
    """K32: a kerb strike does not lower the reading, a sustained slide of either axle does, wheelspin on power does not; steps are small and need evidence."""
    from gtr2_driving.optimum.longitudinal import SustainedGrip
    w = lambda f, r: [{"load": 3000.0, "grip": g} for g in (f, f, r, r)]
    s, t = SustainedGrip(5), 0.0
    for sec, f, r, lat, power in ((0, 0.9, 0.9, 14.0, False), (1, 0.5, 0.9, 14.0, False), (2, 0.9, 0.5, 14.0, False), (3, 0.9, 0.5, 14.0, True), (4, 0.9, 0.9, 2.0, False)):
        t += 1.0
        for i in range(100):
            t += 0.01
            s.step(t, sec, w(0.0 if sec == 0 and i in (50, 51) else f, r), lat, power)
    f, low = s.learn(np.ones(5), 0.1, 0.65)
    check("sustained grip: readings", np.allclose(low[[1, 2, 3]], [0.5, 0.5, 0.9]) and 0.8 < low[0] < 0.9 and np.isnan(low[4]), str(np.round(low, 2)))
    for i in range(100):
        s.step(t + 1.0 + 0.01 * i, 0, w(0.9, 0.9), 14.0, False, True)
        s.step(t + 3.0 + 0.01 * i, 1, w(0.7, 0.7), 14.0, False) if i > 98 else None
    g, low = s.learn(np.ones(5), 0.1, 0.78, 0.5)
    check("sustained grip: none under braking", np.isnan(low).all() and np.allclose(g, 1.0))
    for i in range(100):
        s.step(t + 5.0 + 0.01 * i, 1, w(0.7, 0.7), 14.0, False)
    g, low = s.learn(np.ones(5), 0.1, 0.78, 0.5)
    c = SustainedGrip(2, [True, False])
    for i in range(200):
        c.step(0.01 * i, i // 100, w(0.95, 0.95), 14.0, False)
    check("sustained grip: only sections with a corner minimum move", np.allclose(c.learn(np.ones(2), 0.1, 0.78, 0.5)[0], [1.015, 1.0]))
    check("sustained grip: dead band", abs(low[1] - 0.7) < 1e-9 and np.allclose(g, 1.0))
    check("sustained grip: steps, none from the front and a low rear under power", np.allclose(f, [1.015, 0.985, 0.985, 1.0, 1.0]) and np.isnan(s.low).all(), str(np.round(f, 4)))
    ld = lambda f, r, a=3000.0, z=3000.0: [{"load": a, "grip": f}] * 2 + [{"load": z, "grip": r}] * 2
    def one(samples, n=1, drive=False):
        q = SustainedGrip(n, drive=drive)
        for i, (sec, wh, lat, power, brake) in enumerate(samples):
            q.step(0.01 * i, sec, wh, lat, power, brake)
        return q.learn(np.ones(n), 0.1, 0.78, 0.5)
    for name, samples, want in (
            ("rear alone (front wheels without load)", [(0, ld(0.9, 0.9, 0.0), 14.0, False, False)] * 100, 1.0),
            ("both axles spare", [(0, ld(0.9, 0.9), 14.0, False, False)] * 100, 1.012),
            ("one axle saturated, the other not seen", [(0, ld(0.3, 0.9), 14.0, True, False)] * 100, 0.985),
            ("one axle saturated, the other spare", [(0, ld(0.9, 0.3), 14.0, False, False)] * 100, 0.985),
            ("rear spare under power", [(0, ld(0.9, 0.9), 14.0, True, False)] * 100, 1.012),
            ("rear under power above the peak", [(0, ld(0.9, 0.74), 14.0, True, False)] * 100, 1.012),
            ("rear low under power, nothing said", [(0, ld(0.9, 0.5), 14.0, True, False)] * 100, 1.0),
            ("too few readings", [(0, ld(0.9, 0.9), 14.0, False, False)] * 27, 1.0),
            ("trail braking is no evidence", [(0, ld(0.9, 0.9), 14.0, False, i < 80) for i in range(100)], 1.0),
            ("a quick change of direction is no evidence", [(0, ld(0.9, 0.9), 14.0 if i // 20 % 2 else -14.0, False, False) for i in range(100)], 1.0)):
        check("sustained grip: " + name, np.allclose(one(samples)[0], want), str(one(samples)[0]))
    exit_ = [(0, ld(0.9, 0.9), 14.0, False, False)] * 100 + [(0, ld(0.9, 0.55), 14.0, True, False)] * 100
    ok_ = [(0, ld(0.9, 0.9), 14.0, False, False)] * 100 + [(0, ld(0.9, 0.8), 14.0, True, False)] * 100
    slide = [(0, ld(0.3, 0.9), 14.0, False, False)] * 100 + [(0, ld(0.9, 0.55), 14.0, True, False)] * 100
    got = [float(one(q, drive=True)[0][0]) for q in (exit_, ok_, slide)] + [float(one(exit_, drive=False)[0][0])]
    check("sustained grip: K41 raises no corner whose driven rear is at its limit, still lowers a slide; off by default", np.allclose(got, [1.0, 1.012, 0.985, 1.012]), str(got))
    g, low = one([(0, ld(0.9, 0.2, 3000.0, 100.0 if 100 < i < 130 else 3000.0), 14.0, False, False) if 100 < i < 130 else (0, ld(0.9, 0.9), 14.0, False, False) for i in range(200)])
    check("sustained grip: an axle in the air says nothing", abs(low[0] - 0.9) < 1e-6 and np.allclose(g, 1.012), str(low))
    g, low = one([(0, ld(0.3, 0.3), 14.0, False, False)] * 100 + [(1, ld(0.9, 0.9), 14.0, False, False)] * 100, 2)
    check("sustained grip: a window stays in its section", np.allclose(low, [0.3, 0.9]) and np.allclose(g, [0.985, 1.012]), str(low))


def t_turn_preview():
    """K31: the straight-line preview without lateral load, the turn's from half the limit up, the same to both sides."""
    from gtr2_driving.optimum.longitudinal import turn_preview as f
    v = [f(0.11, 0.15, a, 22.0) for a in (0.0, 5.5, -5.5, 11.0, 20.0)]
    check("turn preview: blends with the lateral", np.allclose(v, [0.11, 0.13, 0.13, 0.15, 0.15]), str(np.round(v, 3)))


def t_grip_factors():
    """Plan J factors as before without K30 (no reading: 1.0); with it a section without hard cornering counts as full grip."""
    from gtr2_driving.optimum.longitudinal import grip_factors
    g = [np.nan, 0.45, 0.65, 0.95, 0.0]
    a, b = grip_factors(g, 0.1, 0.45), grip_factors(g, 0.1, 0.45, True)
    check("grip factors: unloaded section", np.allclose(a, [1.0, 1.0, 1.02, 1.05, 0.955]) and np.allclose(b, [1.055, 1.0, 1.02, 1.05, 0.955]), str(np.round(b, 3)))


def t_bump_hold():
    """K20: a short slide on a light axle is held back, a long one and one at normal load are not; off-load wheels do not trip it."""
    from gtr2_driving.optimum.longitudinal import BumpHold
    def run(load, grip, n=40):
        b = BumpHold(0.15, 0.45)
        w = lambda l, g: [{"load": 3000.0, "grip": 1.0}] * 2 + [{"load": l, "grip": g}] * 2
        for _ in range(100):
            b.step(w(4500.0, 1.0), 0.01)
        return [b.step(w(load if i < 6 else 4500.0, grip), 0.01) for i in range(n)]
    bump, plain = run(1500.0, 0.3), run(4500.0, 0.3)
    n = sum(1 for v in bump if v > 0.9)
    check("bump slides held back", 14 <= n <= 16 and abs(bump[-1] - 0.3) < 1e-9 and max(plain) < 0.31, "held %d of 40 steps of 0.01 s" % n)
    def run2(slip, light=6, n=40):
        b = BumpHold(0.15, 0.55, slip_max=4.7, after=0.05)
        w = lambda l, g: [{"load": 3000.0, "grip": 1.0}] * 2 + [{"load": l, "grip": g}] * 2
        for _ in range(100):
            b.step(w(4500.0, 1.0), 0.01)
        return sum(1 for i in range(n) if b.step(w(1500.0 if i < light else 4500.0, 0.3), 0.01, slip) > 0.9)
    a, c, d = run2(2.0), run2(-6.0), run2(2.0, light=30)
    check("bump slides: only nearly straight, and only until the load is back", 10 <= a <= 11 and c == 0 and 14 <= d <= 16, "%d, %d, %d of 40 steps" % (a, c, d))


def t_eventmem_rear():
    """Plan M M3: the practice rear capability rides along with the factors; an old memory without it loads as None."""
    import tempfile
    from gtr2_driving.optimum import eventmem as oem
    d = Path(tempfile.mkdtemp())
    oem.save(d / "a.json", {"k": 1}, [1.0, 1.05], 10, rear={"mu": 1.1, "share": [0.2, 0.7]})
    oem.save(d / "b.json", {"k": 1}, [1.0, 1.05], 10)
    oem.save(d / "g.json", {"k": 1}, [1.0, 1.05, 1.1], 10, grip=[float("nan"), 0.7, 0.88])
    g_ = oem.load_grip(d / "g.json", 3)
    check("event memory: the grip practice left, and the sections it did not finish", g_[0] != g_[0] and g_[1:] == [0.7, 0.88] and oem.unfinished(g_) == [False, False, True] and oem.load_grip(d / "b.json", 2) is None and oem.load_grip(d / "g.json", 2) is None, str(g_))
    a, b_ = oem.load_rear(d / "a.json"), oem.load_rear(d / "b.json")
    check("event memory: rear capability saved and loaded", a == {"mu": 1.1, "share": [0.2, 0.7]} and b_ is None and oem.load(d / "a.json", {"k": 1}, 2) == [1.0, 1.05])


def t_capability():
    """Plan M M3: evidence at an axle's limit moves its estimate; laps without enough evidence leave it alone (no evidence is not low grip)."""
    from gtr2_driving.optimum.capability import AxleCapability
    c = AxleCapability()
    c.lap()
    none_ok = c.front is None and c.rear is None
    for _ in range(100):
        c.step(1.25, 0.7, 0.95)      # front at its limit
        c.step(1.10, 0.95, 0.7)      # rear at its limit
    c.lap()
    first = (c.front, c.rear)
    for _ in range(10):
        c.step(0.5, 0.7, 0.95)      # too few samples: not evidence
    c.lap()
    held = c.front == first[0]
    for _ in range(100):
        c.step(1.35, 0.7, 0.95)
    c.lap()
    check("capability: evidence moves it, no evidence does not", none_ok and abs(first[0] - 1.25) < 1e-9 and abs(first[1] - 1.10) < 1e-9 and held and abs(c.front - (0.6 * 1.25 + 0.4 * 1.35)) < 1e-9,
          "front %.3f rear %.3f" % (c.front, c.rear))


def t_ease_hold():
    """Plan M: with hold, an ease cut brings the throttle share back fast only to the share that broke the axle loose less the margin, then slowly;
    with hold 0 it is back at full as before."""
    from gtr2_driving.optimum import longitudinal as L
    def run(h):
        e, out = L.ThrottleEase(0.45, 0.2, back=12.0, hold=h), []
        for g in [0.9] * 5 + [0.3] * 3 + [0.9] * 6:
            out.append(e.step(g, 0.0, 0.05, calm=True))
        return out
    a, b = run(0.0), run(0.3)
    check("ease hold off: back at full 0.1 s after the grip returns", a[9] == 1.0)
    check("ease hold: share capped near 0.8 after the cut, rising slowly", 0.75 < b[9] < 0.9 and b[13] > b[9] and b[13] < 1.0)
    e, out = L.ThrottleEase(0.45, 0.2, back=12.0, hold=0.3, repeat=1.0), []
    for g in [0.9] * 5 + [0.3] * 3 + [0.9] * 6 + [0.3] * 2 + [0.9] * 6:
        out.append(e.step(g, 0.0, 0.05, calm=True))
    check("ease repeat: a single cut comes back at full, a second within 1 s is held", out[9] == 1.0 and 0.75 < out[17] < 0.9)


def t_drive_stay():
    """Plan M: a gear's stay out of a slow corner, driven with its engine force, is longer than the plan's speeds alone say, and a braking zone
    before the gear runs out of revs means it is kept (99)."""
    import numpy as np
    import cargears, drivetrain
    car = cargears.load("gt/maserati_mc12")
    if car is None:
        check("drive stay (car files missing, skipped)", True)
        return
    roll = 186.0 / car["gears"][1]
    s = np.arange(0, 600, 5.0)
    pv = np.minimum(25.4 + 0.35 * s, 80.0)
    vt = 0.97 * car["limit"] / (roll * car["gears"][1])
    ps = cargears.planned_stay(list(s), list(pv), 600.0, 0.0, vt)
    ds = drivetrain.drive_stay(car, 2, roll, 2.0, (s, pv, 600.0, 0.0), vt)
    check("drive stay longer than the plan's (%.2f against %.2f s)" % (ds, ps), ds > ps + 0.3 and ds < 5.0)
    pb = np.where(s < 40, 25.4 + 0.2 * s, 20.0)
    check("drive stay: braking first keeps the gear", drivetrain.drive_stay(car, 2, roll, 2.0, (s, pb, 600.0, 0.0), vt) == 99.0)


def t_harness():
    """Plan M M2: the accepted tracker and pedal law in closed loop on the offline plant stay on the line and never over the path's own plan (v_lam x 1.06, the qualifying base's pedals) for 30 s of Imola."""
    from gtr2_driving.optimum import harness as oh
    path = Path(__file__).resolve().parent / "gtr2_ui" / "runs" / "optimum" / "optimum_path_l66.npz"
    if not path.exists():
        check("harness (path file missing, skipped)", True)
        return
    P = np.load(path)
    H = oh.Harness(path, P["s"], P["v_lam"] * 1.06)
    r = H.run(s0=600.0, u0=float(np.interp(600.0, P["s"], P["v_lam"])) * 1.06, t_max=30.0, e0=0.5)
    late = r["t"] > 3.0
    du = r["u"][late] - np.interp(r["s"][late], P["s"], P["v_lam"] * 1.06)
    check("harness: closed loop holds the line and the plan", float(np.abs(r["e"][late]).max()) < 2.0 and float(du.max()) < 1.5 and float(np.median(np.abs(du))) < 3.0 and r["s"][-1] > 1800.0,
          "max |e| %.2f m, over the plan at most %.2f m/s, median |u - plan| %.2f m/s, end s %.0f" % (float(np.abs(r["e"][late]).max()), float(du.max()), float(np.median(np.abs(du))), r["s"][-1]))


def t_tail_swing():
    """K21: a growing fishtail is caught at its second reversal and released once calm; one slide, or one left-right change, is not."""
    from gtr2_driving.optimum.longitudinal import TailSwing
    def run(angle, secs=4.0):
        s = TailSwing(5.0)
        return [s.step(i * 0.02, 25.0 * np.tan(np.radians(angle(i * 0.02))), 0.0, 25.0) for i in range(int(secs / 0.02))]
    tail = run(lambda t: 8.0 * np.sin(2 * np.pi * t / 1.2) if t < 2.4 else 0.0)
    slide, change = run(lambda t: 9.0 if t < 1.5 else 0.0), run(lambda t: 7.0 * np.sin(2 * np.pi * t / 1.2) if t < 1.2 else 0.0)
    first = tail.index(True) * 0.02 if True in tail else 99.0
    check("a swinging tail is caught and released", 1.2 < first < 1.5 and not tail[-1] and not any(slide) and not any(change), "caught at %.2f s" % first)
    def yawed(rate, side, late):      # one swing of 8 deg to the left of zero, then the angle through nothing with the car yawing at `rate`
        s = TailSwing(5.0, yaw=side)
        for i in range(25):
            s.step(i * 0.02, 25.0 * np.tan(np.radians(-8.0)), 0.0, 25.0)
        return s.step(0.5 + late, 0.0, rate, 25.0)
    check("a reversing swing is held by its yaw rate, only with the option, only towards the other side, only soon after",
          yawed(0.8, 0.5, 0.2) and not yawed(0.8, 0.0, 0.2) and not yawed(-0.8, 0.5, 0.2) and not yawed(0.3, 0.5, 0.2) and not yawed(0.8, 0.5, 1.5))


def t_track_smooth():
    """K19: on a circle the smooth tracker gives the stepped one's average command without its steps; plain interpolation does not."""
    from gtr2_driving.optimum import tracker as tk
    R, n = 56.0, 70
    a = np.arange(n) * 2 * np.pi / n
    path = tk.Path(R - R * np.cos(a), R * np.sin(a))      # a right-hand circle
    out = []
    for kw in ({}, {"interp": True}, {"interp": True, "ahead": True}):
        t = tk.Tracker(path, [0.0, 80.0], [0.4, 0.4], **kw)
        c = [t.step(R - R * np.cos(b), R * np.sin(b), b, 25.0, 25.0 / R)[0] for b in np.linspace(0.0, 2 * np.pi, 1401)[:-1]]
        out.append((np.mean(c), np.std(c)))
    (m0, s0), (m1, _), (m2, s2) = out
    check("smooth steering keeps the average", abs(m2 - m0) < 0.1 * abs(m1 - m0) and s2 < 0.1 * s0, "mean %.4f stepped, %.4f interpolated, %.4f smooth; ripple %.4f to %.4f" % (m0, m1, m2, s0, s2))
    # plan Passport: the lookahead error taken on the direction of travel. A car on the line, travelling along it in a steady right turn with its
    # nose pointed in (sideslip -s): without the term it reads a heading error and steers, with it the error is zero and only the feedforward steers
    u, k = 45.0, 1.0 / R
    s_ss = k * (1.0 - 0.004 * u * u)
    b = 1.0
    X, Y = R - R * np.cos(b), R * np.sin(b)
    plain = tk.Tracker(path, [0.0, 80.0], [0.4, 0.4], interp=True)
    slip = tk.Tracker(path, [0.0, 80.0], [0.4, 0.4], interp=True, sideslip=(1.0, 0.004))
    i0 = plain.step(X, Y, b - s_ss, u, u / R)[1]
    i1 = slip.step(X, Y, b - s_ss, u, u / R)[1]
    check("sideslip term: the heading error is read on the direction of travel", abs(i1["dpsi"]) < 0.005 and abs(i0["dpsi"] + s_ss) < 0.005 and abs(i1["delta_fb"]) < 0.25 * abs(i0["delta_fb"]) + 1e-4,
          "sideslip %.4f rad: heading error %.4f without, %.4f with; feedback %.5f and %.5f" % (s_ss, i0["dpsi"], i1["dpsi"], i0["delta_fb"], i1["delta_fb"]))
    none = tk.Tracker(path, [0.0, 80.0], [0.4, 0.4], interp=True, sideslip=None)
    check("sideslip term off: the command is unchanged", none.step(X, Y, b, u, u / R)[0] == tk.Tracker(path, [0.0, 80.0], [0.4, 0.4], interp=True).step(X, Y, b, u, u / R)[0])


def t_learned_gain():
    """K32, fifth form: raises and incident cuts per section."""
    from gtr2_driving.optimum.longitudinal import LearnedGain
    same, no = (lambda f: f), np.zeros(2, bool)
    hit = np.array([True, False])
    g = LearnedGain(2)
    a = g.learn([1.0, 1.0], no, lambda f: f * 1.01)
    check("learned gain: a raise goes through", np.allclose(a, 1.01))
    check("learned gain: it stays while nothing happens, and the plan's rise and fall both come through",
          np.allclose(g.learn([1.02, 1.0], no, same), [1.0302, 1.01]) and np.allclose(g.learn([1.0, 1.0], no, same), 1.01))
    g = LearnedGain(2)
    g.learn([1.0, 1.0], no, lambda f: f * 1.01)
    b = g.learn([1.0, 1.0], hit, lambda f: f * 1.01)
    check("learned gain: an incident undoes the latest raise, cuts 3 %, and blocks a raise; the other section is free", np.allclose(b, [0.97, 1.0201]), str(b))
    c = [g.learn([1.0, 1.0], no, same)[0] for _ in range(6)]
    check("learned gain: clean laps give the cut back, steadily", c[0] > 0.98 and all(y >= x for x, y in zip(c, c[1:])) and 0.999 < c[-1] <= 1.0, str(np.round(c, 4)))
    g = LearnedGain(1)
    d = [g.learn([1.0], [True], same)[0] for _ in range(8)]
    check("learned gain: incidents on every lap add up, to a floor of 0.9", abs(d[0] - 0.97) < 1e-9 and d[1] < 0.95 and 0.9 <= d[-1] < 0.91, str(np.round(d, 4)))
    g, rng, f = LearnedGain(1), np.random.default_rng(1), None
    for _ in range(200):
        f = g.learn([1.0 + rng.normal(0, 0.005)], [False], same)
    check("learned gain: a noisy plan does not ratchet the factor down", abs(f[0] - 1.0) < 0.02, "%.4f" % f[0])


def t_slip_warning():
    """Plan M: the sideslip warning on its own (shadow; nothing in the driver uses it yet)."""
    import math
    from gtr2_driving.optimum.stability import SlipWarning

    def run(beta_at, v=30.0, dt=0.02, n=100, sign=1.0):
        w = SlipWarning()
        for i in range(n):
            b = math.radians(sign * beta_at(i * dt))
            if w.update(i * dt, -v * math.sin(b), -v * math.cos(b))[0]:
                return i * dt
        return None
    grow = lambda t: 2.0 + 25.0 * max(0.0, t - 0.5)      # a slide growing 25 degrees/s from 0.5 s: 12 degrees at 0.9 s
    at = run(grow)
    check("slip warning: a growing slide is announced before 12 degrees", at is not None and 0.5 < at < 0.85, str(at))
    check("slip warning: the same to the other side", run(grow, sign=-1.0) == at)
    check("slip warning: a steady 6 degree corner is not a warning", run(lambda t: 6.0) is None)
    check("slip warning: a slide being caught is not a warning", run(lambda t: max(0.0, 11.0 - 30.0 * t)) is None)
    check("slip warning: silent at low speed", run(grow, v=10.0) is None)
    w = SlipWarning()
    w.update(0.0, 0.0, -30.0)
    check("slip warning: a gap in the samples gives no false rate", not w.update(2.0, -30.0 * math.sin(0.15), -30.0 * math.cos(0.15))[0])


def t_off_cap():
    from gtr2_driving.optimum import longitudinal as LO
    f, inf = np.array([1.0, 1.06, 1.08, 1.0]), np.full(4, np.inf)
    a = LO.off_cap(inf, f, 640.0, 0.03)
    b = LO.off_cap(a, np.minimum(f, a), 530.0, 0.03)
    check("off cap: the section of an off is held 3 % below what it went off with; again, and the one before near its start",
          np.isfinite(a).tolist() == [False, False, True, False] and abs(a[2] - 1.08 * 0.97) < 1e-9 and abs(b[2] - 1.08 * 0.97 ** 2) < 1e-9 and abs(b[1] - 1.06 * 0.97) < 1e-9)


def lap_of(app, follow=1.0, raw=None, scale=1.0, cond=None, trouble=None, step=0.7, room=None, grip=None):
    """One lap over app's plan: asked = the learners' plan (raw, default far above) under the ceiling, x scale; the car at follow x asked."""
    raw = app.v0 * 2.0 if raw is None else raw
    asked = np.minimum(raw * scale, app.ceiling())
    for q in np.arange(0.0, app.length + 30.0, step):
        x = q % app.length
        p = float(np.interp(x, app.s, asked, period=app.length))
        f = follow(x) if callable(follow) else follow
        app.sample(float(x), f * p, p, cond, bool(trouble and trouble(x)), room(x) if room else None, grip(x) if grip else None)
    app.at, app.buf = None, []      # the pass under way at the end is dropped, not closed
    return asked


def t_grip_warning():
    """A corner whose grip reading falls while it is driven faster goes a step back and is held; one that reads steady keeps climbing."""
    from gtr2_driving.optimum import approach as AP
    s = np.arange(0.0, 2000.0, 5.0)
    kappa, v0, rid = np.zeros(len(s)), np.full(len(s), 70.0), (s >= 1000.0).astype(int)
    for a_, b_ in ((500.0, 600.0), (1500.0, 1600.0)):
        m = (s >= a_) & (s < b_)
        kappa[m], v0[m] = 0.02, 30.0
    app = AP.Approach(s, v0, kappa, rid, 10.0, 0.93, 0.015, grip=0.15)
    steady = lambda x: 0.8
    for _ in range(4):      # the first flying lap (not read), two reference laps, one judged
        lap_of(app, grip=steady)
    before = app.c.copy()
    lap_of(app, grip=lambda x: 0.6 if 500.0 <= x < 600.0 else 0.7)      # first corner 0.2 down, the second 0.1
    first, second = app.cell[(s >= 525.0) & (s < 550.0)][0], app.cell[(s >= 1525.0) & (s < 1550.0)][0]
    check("grip warning: a 0.2 fall steps the corner back and holds it, a 0.1 fall does not", app.warned[first] and app.held[first] and app.c[first] < before[first]
          and not app.warned[second] and app.c[second] > before[second], "%.3f %.3f, %.3f %.3f" % (before[first], app.c[first], before[second], app.c[second]))
    plain = AP.Approach(s, v0, kappa, rid, 10.0, 0.93, 0.015)
    for g_ in (0.8, 0.8, 0.8, 0.8, 0.3):
        lap_of(plain, grip=lambda x, g=g_: g)
    check("grip warning: off unless asked for", not plain.warned.any() and not plain.held.any())
    low = AP.Approach(s, v0, kappa, rid, 10.0, 0.93, 0.015, grip=0.15, under=0.65)
    for _ in range(4):
        lap_of(low, grip=lambda x: 0.9)
    lap_of(low, grip=lambda x: 0.55 if 500.0 <= x < 600.0 else 0.7)      # both fall by 0.2 or more, one of them to a low reading
    check("grip warning: with a level, a fall that ends well above it does not count", bool(low.warned[first]) and not low.warned[second], "%s %s" % (low.warned[first], low.warned[second]))


def t_carry():
    """A braking zone certified by its own speed while the corner behind it gets slower goes back, with the corner, to the pass that worked."""
    from gtr2_driving.optimum import approach as AP
    s = np.arange(0.0, 2000.0, 5.0)
    kappa, v0, rid = np.zeros(len(s)), np.full(len(s), 70.0), np.zeros(len(s), int)
    m = (s >= 500.0) & (s < 600.0)
    kappa[m], v0[m] = 0.02, 30.0
    app = AP.Approach(s, v0, kappa, rid, 10.0, 0.93, 0.015, carry=0.04)
    plain = AP.Approach(s, v0, kappa, rid, 10.0, 0.93, 0.015)
    for app_ in (app, plain):
        for _ in range(4):
            lap_of(app_)
    cells = [int(app.cell[(s >= x) & (s < x + 25.0)][0]) for x in (500.0, 525.0, 550.0, 575.0)]
    good = app.top.copy()
    check("carry: a corner that holds its speed climbs as before", app.lost is None and np.allclose(app.c, plain.c), str(app.lost))
    for app_ in (app, plain):
        lap_of(app_, follow=lambda x: 0.90 if 550.0 <= x < 600.0 else 1.0)      # asked more than ever, the second half comes out 10 % down
    check("carry: a corner that gets slower sends its way in back to the pass that worked, held", app.lost is not None and all(app.held[c] for c in cells)
          and app.c[cells[0]] <= good[cells[0]] + 1e-9 and plain.c[cells[0]] > app.c[cells[0]] and not plain.held.any(), str([round(float(app.c[c]), 4) for c in cells]))
    before = app.c.copy()
    lap_of(app)
    check("carry: what was held stays held", np.allclose(app.c[cells], before[cells]))


def t_window():
    """A corner judged whole: a quicker way in that costs more on the way out is sent back, although no cell of the corner reads slower."""
    from gtr2_driving.optimum import approach as AP
    s = np.arange(0.0, 2000.0, 5.0)
    kappa, v0, rid = np.zeros(len(s)), np.full(len(s), 70.0), np.zeros(len(s), int)
    m = (s >= 500.0) & (s < 600.0)
    kappa[m], v0[m] = 0.02, 30.0

    def drive(app, slow_exit=1.0):
        asked, t = app.ceiling(), 0.0
        for q in np.arange(0.0, app.length + 30.0, 0.7):
            x = q % app.length
            p = float(min(np.interp(x, app.s, asked, period=app.length), 70.0))
            v = p * (slow_exit if 600.0 <= x < 740.0 else 1.0)      # the straight out of the corner
            t += 0.7 / v
            app.sample(float(x), v, p, t=t)
        app.at, app.buf, app.clock = None, [], None

    app = AP.Approach(s, v0, kappa, rid, 10.0, 0.93, 0.015, window=0.05)
    plain = AP.Approach(s, v0, kappa, rid, 10.0, 0.93, 0.015)
    for a in (app, plain):
        for _ in range(4):
            drive(a)
    check("window: one window for one corner, and a corner that keeps its time climbs as before",
          len(app.windows) == 1 and app.slow is None and np.allclose(app.c, plain.c), str((len(app.windows), app.slow)))
    cells = app.windows[0][2]
    good = app.wbest[0][1].copy()
    for a in (app, plain):
        drive(a, slow_exit=0.90)
    check("window: a slower way out sends what was asked more back to the best pass, certified with it, not yet held",
          app.slow is not None and not app.held.any() and np.all(app.c[cells] <= good + 0.005 + 1e-9) and np.all(app.proven[cells] <= good + 0.005 + 1e-9)
          and np.all(plain.c[cells] > app.c[cells]), str((app.slow, [round(float(x), 4) for x in app.c[cells]], [round(float(x), 4) for x in good])))
    for _ in range(2):      # it climbs again, and is slow again
        drive(app, slow_exit=0.90)
    check("window: slow a second time, held", app.held[cells].all(), str([bool(x) for x in app.held[cells]]))


def t_warning_way_in():
    """A warning also holds the way into its spot, and a later session can be held to what was driven."""
    import json, tempfile, pathlib
    from gtr2_driving.optimum import approach as AP, eventmem as EM
    s = np.arange(0.0, 2000.0, 5.0)
    kappa, v0, rid = np.zeros(len(s)), np.full(len(s), 70.0), np.zeros(len(s), int)
    m = (s >= 500.0) & (s < 600.0)
    kappa[m], v0[m] = 0.02, 30.0
    app = AP.Approach(s, v0, kappa, rid, 10.0, 0.93, 0.015, grip=0.15)
    for _ in range(4):
        lap_of(app, grip=lambda x: 0.8)
    before = app.c.copy()
    lap_of(app, grip=lambda x: 0.55 if 575.0 <= x < 600.0 else 0.8)      # only the corner's end reads low
    cells = [int(app.cell[(s >= x) & (s < x + 25.0)][0]) for x in (500.0, 525.0, 550.0, 575.0)]
    check("grip warning: the way into the spot goes back too", app.warned[cells[3]] and all(app.held[c] and app.c[c] < before[c] + 1e-9 for c in cells), str([round(float(app.c[c]), 3) for c in cells]))
    with tempfile.TemporaryDirectory() as d:
        f = pathlib.Path(d) / "m.json"
        f.write_text(json.dumps({"approach": [1.03, 0.97, 1.05], "demonstrated": [{"ratio": 1.01}, {"ratio": 0.99}, None]}))
        check("event memory: held to what was driven, never raised by it; the ceilings as saved without it", EM.load_approach(f, 3, True) == [1.01, 0.97, 1.05] and EM.load_approach(f, 3) == [1.03, 0.97, 1.05])
        over = EM.load_approach(f, 3, True, 0.007)
        check("event memory: a share over what was driven, never above the saved ceiling", np.allclose(over, [1.01 * 1.007, 0.97, 1.05]) and np.allclose(EM.load_approach(f, 3, True, 0.05), [1.03, 0.97, 1.05]), str(over))


def t_stuck_watch():
    """Stuck by position: a car jittering at 1 m/s against a wall is stuck, a crawling or driving one is not."""
    from gtr2_driving.stuck import StuckWatch
    w = StuckWatch()
    hits = [t for t in np.arange(0.0, 10.0, 0.02) if w.step(t, 0.5 * np.sin(20.0 * t), 0.0)]
    check("stuck: jittering on the spot is told after 6 s", bool(hits) and abs(hits[0] - 6.0) < 0.1, str(hits[:1]))
    w = StuckWatch()
    check("stuck: crawling at 0.6 m/s is not", not any([w.step(t, 0.6 * t, 0.0) for t in np.arange(0.0, 30.0, 0.02)]))
    w = StuckWatch()
    first = [w.step(t, 0.0, 0.0) for t in np.arange(0.0, 5.0, 0.02)]
    after = [w.step(t, 0.0, 0.0) for t in np.arange(20.0, 25.0, 0.02)]
    check("stuck: a break in the watching starts it again", not any(first) and not any(after))


def t_faster():
    """A cell climbs faster only on the evidence of its last pass: line followed, road left, the ask driven, no trouble."""
    from gtr2_driving.optimum import approach as AP
    s = np.arange(0.0, 2000.0, 5.0)
    kappa, v0, rid = np.zeros(len(s)), np.full(len(s), 70.0), np.zeros(len(s), int)
    m = (s >= 500.0) & (s < 600.0)
    kappa[m], v0[m] = 0.02, 30.0

    def drive(app, laps, err=0.3, room=3.0, share=1.0):
        for _ in range(laps):
            cap = app.ceiling()
            for q in np.arange(0.0, app.length + 30.0, 0.7):
                x = q % app.length
                p = float(np.interp(x, app.s, np.minimum(app.v0 * 2.0, cap), period=app.length))
                app.sample(float(x), p * share, p, None, False, room, err=err)
            app.at, app.buf = None, []
        return float(app.c[app.cell[s >= 550.0][0]])

    make = lambda **k: AP.Approach(s, v0, kappa, rid, 10.0, 0.93, 0.015, **k)
    plain, quick = drive(make(), 4), drive(make(faster=0.03), 4)
    check("a followed line with road to spare climbs twice as fast", abs(plain - 0.93 * 1.015 ** 4) < 1e-6 and abs(quick - 0.93 * 1.03 ** 4) < 1e-6, "%.3f %.3f" % (plain, quick))
    check("off the line by over 1 m, short of 1 m of road, or behind the ask: the usual step",
          all(abs(drive(make(faster=0.03), 4, **k) - plain) < 1e-6 for k in ({"err": 1.4}, {"room": 0.8}, {"err": None}, {"room": None})) and drive(make(faster=0.03), 4, share=0.95) <= plain)
    hit = make(faster=0.03)
    drive(hit, 1)
    k = int(hit.cell[s >= 550.0][0])
    hit.troubled[k] = 0
    was = float(hit.c[k])
    check("a cell that was ever in trouble keeps the usual step", abs(drive(hit, 1) - was * 1.015) < 1e-6, "%.3f" % float(hit.c[k]))


def t_recheck():
    """A hold that rests on a path error alone is withdrawn when the error stays the same although the car was slower."""
    from gtr2_driving.optimum import approach as AP
    s = np.arange(0.0, 2000.0, 5.0)
    kappa, v0, rid = np.zeros(len(s)), np.full(len(s), 70.0), np.zeros(len(s), int)
    m = (s >= 500.0) & (s < 600.0)
    kappa[m], v0[m] = 0.02, 30.0

    def drive(app, laps, err, slide=False):
        for _ in range(laps):
            cap = app.ceiling()
            for q in np.arange(0.0, app.length + 30.0, 0.7):
                x = q % app.length
                p = float(np.interp(x, app.s, np.minimum(app.v0 * 2.0, cap), period=app.length))
                e = err(app, x)
                wide = e > 2.0 and 540.0 <= x < 575.0
                app.sample(float(x), p, p, None, wide or slide and wide, err=e, lone=wide and not slide)
            app.at, app.buf = None, []
    bend = lambda app, x: 2.1 if 540.0 <= x < 575.0 else 0.3      # the same error at any speed
    k = lambda app: int(app.cell[(s >= 550.0)][0])

    old = AP.Approach(s, v0, kappa, rid, 10.0, 0.93, 0.015)
    drive(old, 8, bend)
    check("path error, no recheck: two passes hold the spot for good", old.held[k(old)] and old.c[k(old)] < 0.93)
    new = AP.Approach(s, v0, kappa, rid, 10.0, 0.93, 0.015, recheck=True)
    drive(new, 2, bend)
    held = bool(new.held[k(new)])
    drive(new, 8, bend)
    check("path error unchanged on slower passes: the hold is withdrawn and the spot climbs", held and not new.held[k(new)] and new.c[k(new)] > 0.99, "%.3f" % new.c[k(new)])
    fast = AP.Approach(s, v0, kappa, rid, 10.0, 0.93, 0.015, recheck=True)
    grows = lambda app, x: (2.1 + 30.0 * max(app.c[k(app)] - 0.905, 0.0)) if 540.0 <= x < 575.0 else 0.3      # this one is the speed's
    drive(fast, 10, grows)
    check("path error that shrinks as the car slows stays held", fast.held[k(fast)] or fast.c[k(fast)] < 0.93, "%.3f" % fast.c[k(fast)])
    slid = AP.Approach(s, v0, kappa, rid, 10.0, 0.93, 0.015, recheck=True)
    drive(slid, 10, bend, slide=True)
    check("a slide at the spot is never withdrawn", slid.held[k(slid)])


def t_holdback_release():
    """Noted with the plan under the ceiling, a ceiling holds nothing and a plan scale still does."""
    from gtr2_driving.optimum.holdback import Holdback
    s = np.arange(0.0, 2000.0, 5.0)
    kappa, v0, rid = np.where((s >= 500.0) & (s < 600.0), 0.02, 0.0), np.full(len(s), 30.0), np.zeros(len(s))
    def held(learned, asked):
        h = Holdback(s, v0, kappa, rid)
        h.note(550.0, learned, asked, asked)
        return bool(h.take_sections(8).any())
    raw, capped = 30.0, 28.0
    check("holdback release: the ceiling holds in the full count, not when noted under it; a scale holds in both",
          held(raw, capped) and not held(capped, capped) and held(capped, capped * 0.97))


def t_off_line():
    """A path error inside the turn is no excursion when only the outside counts; outside, on a straight, or without the option it is."""
    from gtr2_driving.optimum.longitudinal import off_line
    sides = ([2.0] * 3, [2.0] * 3)      # (room_l, room_r)
    def f(e, turn, outside=True):
        return off_line(e, turn, 1, sides, 2.0, 2.0, outside)
    check("off line: inside the turn not counted when only outside does; outside, straight and without the option counted",
          not f(2.3, 0.05) and not f(-2.3, -0.05) and f(2.3, -0.05) and f(-2.3, 0.05) and f(2.3, 0.0) and f(2.3, 0.05, False) and not f(1.5, -0.05))


def t_room():
    """Short of room is trouble when there was more before; a place always taken close to the edge is not."""
    from gtr2_driving.optimum import approach as AP
    s = np.arange(0.0, 2000.0, 5.0)
    kappa, v0, rid = np.zeros(len(s)), np.full(len(s), 70.0), (s >= 1000.0).astype(int)
    for a_, b_ in ((500.0, 600.0), (1500.0, 1600.0)):
        m = (s >= a_) & (s < b_)
        kappa[m], v0[m] = 0.02, 30.0
    app = AP.Approach(s, v0, kappa, rid, 10.0, 0.93, 0.015, room=(0.5, 0.4))
    far = lambda x: 0.2 if 1500.0 <= x < 1600.0 else 3.0      # the second corner: at the edge from the first pass on
    for left in (0.9, 0.6):
        lap_of(app, room=lambda x, w=left: w if 500.0 <= x < 600.0 else far(x))
    two = app.c.copy()
    check("room: more than half a metre left, and a place always tight, are not trouble", not app.tight.any() and two[app.cell[110]] > 0.945 and two[app.cell[310]] > 0.945,
          "%.3f %.3f" % (two[app.cell[110]], two[app.cell[310]]))
    lap_of(app, room=lambda x: 0.3 if 500.0 <= x < 600.0 else far(x))
    k = app.cell[110]
    check("room: a pass that runs out of the room it had is taken down", app.tight[k] and app.c[k] < two[k] - 1e-9 and not app.tight[app.cell[310]] and app.c[app.cell[310]] > two[app.cell[310]],
          "%.3f from %.3f" % (app.c[k], two[k]))
    plain = AP.Approach(s, v0, kappa, rid, 10.0, 0.93, 0.015)
    for left in (0.9, 0.3):
        lap_of(plain, room=lambda x, w=left: w)
    check("room: without the margin nothing is judged by it", not plain.tight.any() and not (plain.troubled >= 0).any())


def t_approach():
    from gtr2_driving.optimum import approach as AP, longitudinal as LO
    s = np.arange(0.0, 2000.0, 5.0)
    kappa, v0, rid = np.zeros(len(s)), np.full(len(s), 70.0), (s >= 1000.0).astype(int)
    for a_, b_ in ((500.0, 600.0), (1500.0, 1600.0)):
        m = (s >= a_) & (s < b_)
        kappa[m], v0[m] = 0.02, 30.0      # 18 m/s2: two corners, one in each region

    def new(**kw):
        return AP.Approach(s, kw.get("v0", v0), kw.get("kappa", kappa), kw.get("rid", rid), 10.0, 0.93, 0.015)

    a = new()
    cap = a.ceiling()
    k0, k1 = int(a.cell[105]), int(a.cell[110])      # two cells inside the first corner
    check("approach: corners capped at START of the plan, braking into them, the far straight free",
          abs(cap[110] - 0.93 * 30.0) < 1e-9 and cap[95] > cap[99] >= cap[100] and cap[95] <= np.sqrt(cap[100] ** 2 + 2 * 10.0 * 25.0) + 1e-9 and cap[250] > 45.0)
    lap_of(a)
    check("approach: a followed pass raises a cell one step over what was asked; an undriven one stays", abs(a.c[k0] - 0.93 * 1.015) < 1e-9 and a.c[int(a.cell[250])] == 0.93)
    lap_of(a)
    lap_of(a)
    check("approach: one step a lap, sampled between points, whatever is asked above", abs(a.c[k0] - 0.93 * 1.015 ** 3) < 1e-4)

    a = new()
    lap_of(a, follow=0.90)
    check("approach: a car well under the ask certifies only its own speed: no raise, and no fall", a.c[k0] == 0.93 and abs(a.proven[k0] - 0.90 * 1.03 * 0.93) < 1e-4 and abs(a.achieved[k0] - 0.837) < 1e-3)
    a = new()
    lap_of(a, follow=0.98)
    check("approach: the usual tracking deficit (within SLACK) counts as driven", abs(a.c[k0] - 0.93 * 1.015) < 1e-9)
    a = new()
    lap_of(a, follow=lambda x: 0.85 if x < 550.0 else 1.0)
    check("approach: a followed exit certifies its own cells, not the poorly followed entry", a.c[int(a.cell[102])] == 0.93 and abs(a.c[int(a.cell[117])] - 0.93 * 1.015) < 1e-9)

    a = new()
    for lap in range(3):
        lap_of(a)
    before = float(a.proven[k1])
    a.at, a.buf = int(a.cell[105]), [(float(a.c[k0]), 1.0, 105)] * 12
    a.off(550.0)
    check("approach: an off-track takes its corner's cells a step below what was asked and holds them; the other corner is untouched",
          a.held[k1] and abs(a.c[k0] - min(float(a.proven[k0]), 0.93 * 1.015 ** 3 / 1.015)) < 1e-6 and not a.held[int(a.cell[310])])
    was = a.c.copy()
    q = a.state()
    check("approach: the record says which cells are held and why, a value a cell, and changes nothing",
          len(q["c"]) == len(q["held"]) == len(q["cause"]) == len(a.c) and q["held"][k0] == "1" and q["cause"][k0] == "o" and q["held"][int(a.cell[310])] == "0" and (a.c == was).all())
    check("approach: a lowered ceiling is not evidence: what was certified stays on record, marked contradicted", a.proven[k1] == before and a.contradicted[k1])
    c_ = a.c.copy()
    lap_of(a)
    check("approach: a held cell is not raised again", a.c[k1] == c_[k1])

    a = new()
    for lap in range(3):
        lap_of(a)
    top = float(a.c[k0])
    lap_of(a, trouble=lambda x: 540.0 <= x < 550.0)
    check("approach: a slide takes the cells that brought the car there a step below what was asked in them, at once; the rest climb on",
          abs(a.c[k0] - top / 1.015) < 1e-6 and abs(a.c[int(a.cell[100])] - top / 1.015) < 1e-6 and a.c[int(a.cell[117])] > top and not a.contradicted[k0] and not a.held[k0])
    down = float(a.c[k0])
    lap_of(a)
    check("approach: after a slide the cell climbs back one step a clean lap, not to the old value at once", abs(a.c[k0] - down * 1.015) < 1e-6)
    lap_of(a, trouble=lambda x: 540.0 <= x < 550.0)
    down = float(a.c[k0])
    lap_of(a)
    check("approach: a place in trouble on two laps is held a step under what it was asked then", a.held[k0] and a.c[k0] == down)

    spot = lambda x: 540.0 <= x < 550.0
    for retry, clean, held in ((False, 3, True), (True, 3, False), (True, 1, True)):
        a = AP.Approach(s, v0, kappa, rid, 10.0, 0.93, 0.015, retry=retry)
        for lap in range(3):
            lap_of(a)
        lap_of(a, trouble=spot)
        for lap in range(clean):
            lap_of(a)
        lap_of(a, trouble=spot)
        check("approach retry %s, %d clean laps between two troubles: %s" % ("on" if retry else "off", clean, "held" if held else "not held, the speed was made good"),
              bool(a.held[k0]) == held, "%s %s %s" % (a.held[k0], a.c[k0], a.failed[k0]))

    def cut_lap(a, cut):
        """A lap, `cut` s of full throttle taken on the way out of the first corner (none in the other region)."""
        for x in (560.0, 1100.0):      # one loop in each region: the region's total, as the driver adds it up
            a.throttle(x, cut if x < 1000.0 else 0.0)
        lap_of(a)

    for lift, cuts, down, held in ((None, (0.3, 0.3, 0.9), False, False), (0.15, (0.3, 0.3, 0.4), False, False), (0.15, (0.9, 0.3), False, False),
                                   (0.15, (0.3, 0.3, 0.6), True, False), (0.15, (0.3, 0.3, 0.6, 0.3, 0.6), True, True)):
        a = AP.Approach(s, v0, kappa, rid, 10.0, 0.93, 0.015, lift=lift)
        for c_ in cuts[:-1]:
            cut_lap(a, c_)
        before, top = float(a.c[k0]), None
        lowered = a.throttle(560.0, cuts[-1])
        check("approach lift %s, throttle cuts %s: %s" % (lift, " ".join("%g" % c_ for c_ in cuts), ("a step back" + (" and held" if held else "")) if down else "no step"),
              lowered == down and bool(a.held[k0]) == held and (a.c[k0] < before if down else a.c[k0] == before) and not a.held[int(a.cell[310])],
              "%s %s %s %s" % (lowered, a.held[k0], before, a.c[k0]))

    a = new()
    lap_of(a, cond={"rear_c": 60.0})
    a.c[k0] = 0.90
    lap_of(a, cond={"rear_c": 80.0})
    got = a.demonstrated()
    check("approach: what is demonstrated keeps the conditions of the pass that certified it; an undriven cell is unknown",
          got[k0]["rear_c"] == 60.0 and abs(got[k0]["ratio"] - 0.93) < 1e-4 and got[int(a.cell[250])] is None)

    # a braking requirement across the start-finish line
    k2, w0 = np.zeros(len(s)), np.full(len(s), 70.0)
    k2[:10], w0[:10] = 0.02, 30.0
    cap = new(kappa=k2, v0=w0, rid=np.zeros(len(s), int)).ceiling()
    check("approach: the braking for a corner just after the line starts before it", cap[-1] < 70.0 and cap[-1] <= np.sqrt(cap[0] ** 2 + 2 * 10.0 * 5.0) + 1e-9)

    lon = LO.Longitudinal.__new__(LO.Longitudinal)
    lon.ceil, lon.scale = None, 1.0
    lon.v = v0.copy()
    lon.set_ceiling(new().ceiling())
    held = lon.v[110]
    lon.v = v0 * 1.2
    check("approach: the speed plan stays under the ceiling, whatever sets it", abs(held - 27.9) < 1e-9 and abs(lon.v[110] - 27.9) < 1e-9 and lon.v[200] > 70.0)
    lon.scale = 1.10
    up = lon.v[110] * lon.scale
    lon.scale = 0.90
    check("approach: the ceiling is on the speed asked: a plan scale above 1 cannot pass it, one below 1 still lowers", abs(up - 27.9) < 1e-9 and abs(lon.v[110] * lon.scale - 27.9 * 1.0) < 2.8 and lon.v[110] * lon.scale <= 27.9 + 1e-9)


def t_stack():
    """Several learners and a release raising the ask at once, in the driver's order: the ask stays within a step of the last lap's (events 17 to 20)."""
    from gtr2_driving.optimum import approach as AP, longitudinal as LO
    s = np.arange(0.0, 2000.0, 5.0)
    kappa, v0, rid = np.zeros(len(s)), np.full(len(s), 60.0), (s >= 1000.0).astype(int)
    m = (s >= 700.0) & (s < 800.0)
    kappa[m], v0[m] = 0.02, 30.0
    c0 = int(np.flatnonzero(m)[10])
    a = AP.Approach(s, v0, kappa, rid, 10.0, 0.93, 0.015)
    gain = LO.LearnedGain(8)
    asks = []
    for lap in range(12):
        f = gain.learn(np.full(8, 1.0 + (0.055 if lap > 6 else 0.0)), np.arange(8) == 2 if lap in (2, 3, 4) else np.zeros(8, bool), lambda x: x + 0.015)      # grip plan's jump, sustained step, incidents and their return
        mult = 1.0 + (0.02 if lap > 6 else 0.0)      # the corner learner
        fac = LO.section_factors(s, f, 100.0)      # the blend of neighbouring sections
        raw = v0 * mult * fac * (1.01 if lap > 6 else 1.0)      # and a temperature release
        asks.append(float(lap_of(a, raw=raw)[c0] / v0[c0]))
    r = np.array(asks[1:]) / np.array(asks[:-1])
    check("stacked learners: the ask never rises more than one step a lap, whatever composes it", float(r.max()) <= 1.015 + 1e-6 and asks[-1] > asks[0] * 1.03)
    g = LO.LearnedGain(8)
    bad = np.arange(8) == 2
    g.learn(np.ones(8), bad, lambda x: x)
    cut = float(g.keep[2])
    g.learn(np.ones(8), np.zeros(8, bool), lambda x: x, hold=bad)
    held = float(g.keep[2])
    g.learn(np.ones(8), np.zeros(8, bool), lambda x: x)
    check("stacked learners: a section held back gives none of its incident cut back; a lap driven does", abs(held - cut) < 1e-12 and g.keep[2] > held)


def t_holdback():
    """What a lap did not exercise teaches nothing upward: both learners and a limit together, in the driver's order at a lap's end."""
    from gtr2_driving.optimum import approach as AP, holdback as HB, longitudinal as LO, timelearn as TL
    s = np.arange(0.0, 2000.0, 5.0)
    kappa, v0, rid = np.zeros(len(s)), np.full(len(s), 60.0), (s >= 1000.0).astype(int)
    for a_, b_ in ((500.0, 600.0), (1500.0, 1600.0)):
        m = (s >= a_) & (s < b_)
        kappa[m], v0[m] = 0.02, 30.0
    sec = np.minimum((s // 250.0).astype(int), 7)
    c0 = int(np.flatnonzero((s >= 500.0) & (s < 600.0))[10])

    def practice(laps, scale=lambda lap: 1.0, ceiling=False, contract=True):
        h = HB.Holdback(s, v0, kappa, rid)
        app = AP.Approach(s, v0, kappa, rid, 10.0, 0.93, 0.015) if ceiling else None
        gain, tl = LO.LearnedGain(8), TL.CornerTimeLearner([0.0, 1000.0, 1995.0], 0.01, 0.01)
        f, out = np.ones(8), []
        for k in range(laps):
            mult = tl.multipliers(k)
            raw = v0 * mult[rid] * f[sec]
            cap = app.ceiling() if app else None
            asked = (np.minimum(raw, cap) if app else raw) * scale(k)
            for i in range(len(s)):
                h.note(float(s[i]), raw[i], asked[i])
                if app:
                    for q in np.arange(float(s[i]), float(s[i]) + 5.0, 0.7):
                        p = float(np.interp(q, s, asked, period=app.length))
                        app.sample(float(q), p, p)
            out.append((float(raw[c0] / v0[c0]), float(asked[c0] / v0[c0])))
            back_c, back_s = h.take_corners(), h.take_sections(8)
            if not contract:
                back_c, back_s = back_c & False, back_s & False
            dur = [float(np.sum(5.0 / asked[rid == j])) for j in (0, 1)]
            tl.cross = [0.0, dur[0], dur[0] + dur[1]]
            tl.lap_end(k, back_c)
            was = f
            f = gain.learn(np.ones(8), np.zeros(8, bool), lambda x: x * 1.02, hold=back_s)      # a section learner that wants 2 % more every lap
            f = HB.settle(f, was, back_s)
        return np.array(out), f

    held_on = lambda o: float((o[:, 0] / o[:, 1]).max())      # the learners' plan over what was asked: the surplus stored unseen
    o, _ = practice(14, ceiling=True)
    old, _ = practice(14, ceiling=True, contract=False)
    check("holdback: under a climbing ceiling (events 15, 16) no surplus is stored; without the rule it is", held_on(o[2:]) < 1.09 and held_on(old) > 1.12 and float(np.max(o[1:, 1] / o[:-1, 1])) <= 1.031)
    margin = lambda lap: 0.93 if lap < 4 else 1.0
    o, _ = practice(6, scale=margin)
    old, _ = practice(6, scale=margin, contract=False)
    check("holdback: under a plan scale (event 13) nothing is learned upward, and its release brings no jump", abs(o[4, 0] - 1.0) < 0.011 and old[4, 0] > 1.07)
    o, f = practice(4)
    check("holdback: with no limit the learners raise as before", f[2] > 1.05 and o[-1, 0] > o[0, 0] + 0.04)
    h = HB.Holdback(s, v0, kappa, rid)
    check("holdback: a section reaches the corners it counts in", list(h.corners_in(np.arange(8) == 2)) == [True, False] and not h.corners_in(np.arange(8) == 4).any())
    h.note(float(s[c0]), 31.0, 31.0)
    h.note(50.0, 90.0, 30.0)      # a straight says nothing about grip
    h.note(float(s[c0]), 33.0, 31.0, 28.0)      # the car far under the ask: the ask is not what holds it
    check("holdback: a plan asked as learned is not held back, nor is a straight", not h.take_corners().any() and not h.take_sections(8).any())
    res = []
    for noraise in (None, np.array([True, False])):
        tl = TL.CornerTimeLearner([0.0, 1000.0, 1995.0], 0.01, 0.01)
        for k in (0, 1):
            d = 20.0 / tl.multipliers(k)      # faster is quicker in both corners
            tl.cross = [0.0, d[0], d[0] + d[1]]
            tl.lap_end(k, None, noraise)
        res.append((tl.m.copy(), tl.hist[-1][1].copy()))
    check("holdback: a corner under an off cap is not raised, now or by a later fit; the other still is", res[0][0][0] > 1.0 and res[1][0][0] == 1.0 and res[1][0][1] > 1.0 and np.isnan(res[1][1][0]))
    res = []
    for half in (0, 1):      # held on either lap of the mirrored pair only
        tl = TL.CornerTimeLearner([0.0, 1000.0, 1995.0], 0.01, 0.01)
        for k in (0, 1):
            d = 20.0 / tl.multipliers(k)
            tl.cross = [0.0, d[0], d[0] + d[1]]
            tl.lap_end(k, np.array([k == half, False]))
        res.append(tl.m.copy())
    check("holdback: a corner held back on either lap of a pair is not judged by it", all(m[0] == 1.0 and m[1] > 1.0 for m in res))
    tl = TL.CornerTimeLearner([0.0, 1000.0, 1995.0], 0.01, 0.01)
    g = tl.probe(0)
    tl.cross, tl.peak = [0.0, 20.0, 40.0], np.where(g < 0, 20.0, 0.0)      # a slide on whichever side was probed slower
    tl.lap_end(0, None, np.array([True, True]))
    check("holdback: a slide on the slower side does not speed up a corner that may not rise", float(tl.m.max()) <= 1.0)


def t_linepick():
    """Plan Passport stage 3: sections from the plan's corners, their times from a log, and which to take from a new line."""
    from gtr2_driving.optimum import linepick
    s = np.arange(0.0, 2000.0, 5.0)
    u = s / 2000.0 * 2 * np.pi
    v = 50.0 - 20.0 * np.cos(2 * (u - 0.5))      # two corners, two fastest points
    kappa = np.where(v < 40.0, 0.03, 0.0)
    cuts = linepick.sections(s, kappa, v)
    check("linepick: one section for each corner", len(cuts) == 2 and abs((cuts[0][1] - cuts[0][0]) % 2000.0 - 1000.0) <= 10.0, str(cuts))
    t = np.arange(0.0, 260.0, 0.05)      # 20 m/s from 300 m before the line, three laps and a part
    far = 1700.0 + 20.0 * t
    got = linepick.times(t, far % 2000.0, (far // 2000.0).astype(int), 2000.0, cuts)
    first = [v_ for (lap, k), v_ in got.items() if lap == 2]
    check("linepick: a lap's sections add up to the lap, over the start line too", len(first) == 2 and abs(sum(first) - 100.0) < 1e-6, str(first))
    keep, diff = linepick.pick([{0: 50.0, 1: 40.0}, {0: 50.0, 1: 40.0}], [{0: 49.9, 1: 39.9}, {0: 49.95, 1: 40.05}], 2)
    check("linepick: taken only where every new session is faster", keep == [0] and abs(diff[1] + 0.025) < 1e-9, "%s %s" % (keep, diff))
    check("linepick: a small gain is not taken", linepick.pick([{0: 50.0}], [{0: 49.99}], 1)[0] == [])
    # a circle of radius 45 m carrying the distances of the 50 m circle it was shifted off
    a = np.arange(63) * 2 * np.pi / 63
    inner = {"s": a * 50.0, "x": 45.0 * np.cos(a), "z": 45.0 * np.sin(a), "kappa": np.full(63, 1 / 50.0), "v": np.full(63, 20.0)}
    even = linepick.respaced(inner)
    d = np.hypot(np.diff(even["x"]), np.diff(even["z"]))
    check("linepick: a respaced line has distances and curvature of the ground", abs(even["s"][-1] + even["s"][1] - 2 * np.pi * 45.0) < 0.5 and np.ptp(d) < 0.05
          and np.abs(np.abs(even["kappa"]) - 1 / 45.0).max() < 3e-4 and np.abs(even["v"] - 20.0).max() < 1e-9, "length %.1f, kappa %.4f" % (even["s"][-1] + even["s"][1], np.abs(even["kappa"]).mean()))


def t_early_throttle():
    """Early exit throttle stays where it is not taken back."""
    from gtr2_driving.optimum import longitudinal as LO
    e = LO.EarlyThrottle(3)
    def lap():
        said = []
        for region, added, cut in ((0, 0.5, 0.05), (1, 0.4, 0.3), (2, 0.05, 0.5)):
            for _ in range(10):
                gone, new = e.step(region, added / 10.0, cut / 10.0)
                if new:
                    said.append(new[0])
        return said
    a, b, c = lap(), lap(), lap()
    check("early throttle: revoked only where it was added and then taken back", a == [1] and b == [] and c == [] and e.revoked == [False, True, False], "%s %s %s" % (a, b, e.revoked))


def t_line_fix():
    """--optimum-line-fix (linefix.py): a car that settles 1.7 m outside its target in one turn is aimed inside until it runs within the allowance."""
    import json
    import tempfile
    from gtr2_driving.optimum import linefix as LF, eventmem as EM
    n, ds, turn = 800, 5.0, 2.7 / 100.0      # a 100 m turn to the positive side of e
    here = range(200, 240)
    lf = LF.LineFix(n, ds, 0.6, 2.7)

    def lap(err, side=turn):
        sh = lf.points()
        for i in range(n):
            e = (err + sh[i]) if i in here else 0.0      # the car keeps its offset from wherever the target is
            lf.sample(i, e, side if i in here else 0.0)
        return lf.lap()

    lap(-1.7)      # outside: e x turn < 0
    check("line fix: the first wide lap moves the target inward (opposite the error)", lf.sh[lf.bin[220]] > 0.5, "%s" % lf.sh[lf.bin[220]])
    for _ in range(8):
        lap(-1.7)
    true = -1.7 + lf.points()[220]
    check("line fix: over the laps the true error falls to about the allowance", -0.75 < true < -0.45, "%.2f" % true)
    check("line fix: nothing moves where there was no error", lf.points()[100] == 0.0 and lf.points()[600] == 0.0)
    held = lf.sh.copy()
    check("line fix: settled, no further move", not lap(-1.7) or np.abs(lf.sh - held).max() < 0.05)
    for name, e, side in (("inside the turn", 1.7, turn), ("on a straight", -1.7, 2.7 / 2000.0), ("under the allowance", -0.5, turn), ("off the road", -4.0, turn)):
        lf = LF.LineFix(n, ds, 0.6, 2.7)
        lap(e, side)
        check("line fix: %s, no move" % name, not lf.sh.any(), "%s" % np.abs(lf.sh).max())
    lf = LF.LineFix(n, ds, 0.6, 2.7)
    for _ in range(12):
        lap(-2.9)
    check("line fix: the move is capped", abs(np.abs(lf.sh).max() - LF.CAP) < 1e-9, "%s" % np.abs(lf.sh).max())
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "mem.json"
        ok0 = EM.add_line(p, lf.sh)
        p.write_text(json.dumps({"factors": [1.0]}), encoding="utf-8")
        ok1 = EM.add_line(p, lf.sh)
        back = EM.load_line(p, lf.M)
        check("line fix: practice's moves go to the attempts through the event memory; none without one or for another line",
              not ok0 and ok1 and back is not None and np.allclose(back, lf.sh, atol=1e-3) and EM.load_line(p, lf.M + 1) is None)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--mode", choices=("quick", "normal", "full"), default="quick")
    a = ap.parse_args()
    t0 = time.time()
    print("mode %s; QP backend %s" % (a.mode, qp.backend()))
    rng = np.random.default_rng(7)
    t_qp_dense(rng, 60, 3 if a.mode == "quick" else 10)
    if a.mode != "quick":
        t_qp_dense(rng, 200, 3)
    else:
        print("SKIP N=200 dense comparison (normal mode)")
    t_numba(rng)
    t_diff(rng)
    t_circle()
    t_chicane()
    t_classify()
    t_off_cap()
    t_approach()
    t_grip_warning()
    t_carry()
    t_window()
    t_warning_way_in()
    t_recheck()
    t_stuck_watch()
    t_faster()
    t_linepick()
    t_holdback_release()
    t_off_line()
    t_line_fix()
    t_early_throttle()
    t_line_trial_three()
    t_early_throttle_below()
    t_room()
    t_stack()
    t_holdback()
    t_corridor()
    t_carbook()
    t_tracker_interp()
    t_tracker_invariance()
    t_brake_map()
    t_brake_guard()
    t_brake_live()
    t_axle_grip()
    t_unwind_entry()
    t_pedal_blend()
    t_telemetry_conventions()
    t_gear_stay()
    t_gear_flat()
    t_throttle_ease()
    t_track_smooth()
    t_bump_hold()
    t_grip_factors()
    t_turn_preview()
    t_sustained_grip()
    t_slip_warning()
    t_learned_gain()
    t_shift_point()
    t_flaring()
    t_gear_top_lat()
    t_traction()
    t_wide_room()
    t_room_power()
    t_fuel_budget()
    t_traction_room()
    t_exit_supervisor()
    t_harness()
    t_drive_stay()
    t_ease_hold()
    t_capability()
    t_eventmem_rear()
    t_kerb_cost()
    t_wide_ahead()
    t_event_memory()
    t_event_runner()
    t_unwind_grip()
    t_slide_timer()
    t_edge_room()
    t_run_record()
    t_line_trial()
    t_speed_pattern()
    t_lap_alt()
    t_upset_lap()
    t_keep_lat()
    t_pair_fit()
    t_wide_watch()
    t_time_learner()
    t_time_alt()
    t_cold_scale()
    t_time_bold()
    t_note_tyre()
    t_speed_trial()
    t_speed_probe()
    t_speed_test()
    t_section_factors()
    t_tail_swing()
    t_fit_to_driver()
    t_low_step()
    t_tracker((30.0,) if a.mode == "quick" else (15.0, 30.0, 45.0))
    bad = [n for n, ok in RESULTS if not ok]
    print("%d checks, %d failed, %.1f s" % (len(RESULTS), len(bad), time.time() - t0))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
