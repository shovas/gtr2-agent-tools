r"""Speed along a path from the fitted car model (step 4 of docs/third-model-plan.md): the quasi-steady minimum-time speed profile, offline.

Cornering limit: the speed at which the two axles' peak forces at that speed's loads (downforce included) just carry v^2 x curvature.
Longitudinal limits: the model's own forward-acceleration law at full throttle in the best gear and at full brake, each reduced by the
friction ellipse for the lateral acceleration in use. One forward and one backward pass. The path is the caller's; this does not choose a
line. Needs numpy.
"""
import numpy as np

from . import model as hm

G = 9.81


def axle_peak(p, v, a_fwd=0.0):
    """largest lateral force of both axles together at speed v (m/s), at the loads that speed gives (N)."""
    fz_f, fz_r = hm.loads(p, v, a_fwd)
    out = 0.0
    for key, fz, ref in (("front", fz_f, hm.FZ_REF_F), ("rear", fz_r, hm.FZ_REF_R)):
        t = p[key]
        out = out + fz * t["D"] * (1.0 - t["ks"] * (fz / ref - 1.0))
    return out


def lat_capacity(p, v, use=1.0):
    """lateral acceleration the car can carry at speed v, m/s^2."""
    return use * axle_peak(p, v) / hm.MASS


def curvature_limit(p, kappa, use=1.0, vmax=95.0):
    """cornering speed for each |curvature| (1/m): the fixed point of v^2 k = capacity(v)."""
    k = np.maximum(np.abs(kappa), 1e-5)
    v = np.minimum(np.sqrt(lat_capacity(p, 30.0, use) / k), vmax)
    for _ in range(12):
        v = np.minimum(np.sqrt(lat_capacity(p, v, use) / k), vmax)
    return v


def best_gear_accel(p, car, v):
    """forward acceleration at full throttle in the gear that gives most, m/s^2 (the model's law)."""
    best = np.full_like(v, -99.0)
    for g in range(1, len(car["gears"]) + 1):
        a = hm.long_accel(p, car, v, np.zeros_like(v), np.ones_like(v), np.zeros_like(v), np.full(v.shape, g))
        best = np.maximum(best, a)
    return best


def profile(p, car, s, kappa, use=1.0, v_start=None):
    """-> planned speed at every point of the path (s: distance along it, metres, increasing; closed lap: the end meets the start)."""
    ds = np.diff(s, append=s[-1] + (s[-1] - s[-2]))
    vc = curvature_limit(p, kappa, use)
    v = vc.copy()
    n = len(s)
    for _ in range(2):                         # two laps round so the start and the end agree
        for i in range(n * 2):
            j, k = i % n, (i + 1) % n
            ay = np.minimum(v[j] ** 2 * abs(kappa[j]), lat_capacity(p, v[j], use))
            ell = np.sqrt(max(0.0, 1.0 - (ay / lat_capacity(p, v[j], use)) ** 2))
            a = float(best_gear_accel(p, car, np.array([v[j]]))[0]) * ell
            v[k] = min(vc[k], np.sqrt(v[j] ** 2 + 2.0 * max(a, 0.0) * ds[j]))
        for i in range(n * 2):
            j, k = (-i - 1) % n, (-i) % n      # backwards: from point k to the one before it
            ay = np.minimum(v[k] ** 2 * abs(kappa[k]), lat_capacity(p, v[k], use))
            ell = np.sqrt(max(0.0, 1.0 - (ay / lat_capacity(p, v[k], use)) ** 2))
            b = -float(hm.long_accel(p, car, np.array([v[k]]), np.zeros(1), np.zeros(1), np.ones(1), np.array([3]))[0]) * ell
            v[j] = min(v[j], np.sqrt(v[k] ** 2 + 2.0 * max(b, 0.0) * ds[j]))
    return v


def lap_time(s, v):
    ds = np.diff(s, append=s[-1] + (s[-1] - s[-2]))
    return float(np.sum(ds / np.maximum(v, 1.0)))
