r"""Stage A of the trajectory: alternate a speed profile on the current path and a weighted minimum-curvature path update (plan G card 2h;
plan C section 4.4; Kapania, Subosits and Gerdes, design source 3).

    res = stage_a(c0, r0, lo, hi, physics)       # c0 (n, 2) centre points x, z; r0 (n, 2) unit vectors of positive offset; lo <= offset <= hi
    res["offsets"], res["lap_time"], res["history"]

The offset o moves a point along r0 (the side `trackmap.lateral` counts positive, `limits` calls L). Curvature is signed positive when the path
turns towards r0, so moving towards the inside of a bend raises it: kappa(o + d) ~ kappa(o) + kappa(o)^2 d + d'' (qp.curvature_band).
`physics` gives two functions: profile(points) -> (v, v_corner) per point and lap_time(points) -> seconds. `OldPhysics` wraps
`racingline.lap_time` (the S5 regression: the same physics and corridor as `racingline.optimise`); the car book's physics comes in card 2i.

S5, measured 2026-12-09 on Imola (racingline.Physics, margin 1.2 m, 947 points): racingline.optimise 1:58.4 by its own estimate; stage A with
the 0.12 slope limit as a hard constraint 1:56.7 (1.75 s better) in 14 s; without the slope limit 1:47.7. The speed-gap weights of plan C
(w = 1 + beta (v_corner - v) / v_corner) made it worse (beta 4: 2:00.4 with the slope), so beta defaults to 0 (pure minimum curvature).
"""
import math

import numpy as np

from . import _HERE  # noqa: F401
from . import qp
import racingline  # noqa: E402


def signed_curvature(points):
    """Per point: the turn from the incoming to the outgoing segment over the mean of their lengths, positive counter-clockwise in (x, z)."""
    a = points - np.roll(points, 1, axis=0)
    b = np.roll(points, -1, axis=0) - points
    la, lb = np.hypot(*a.T), np.hypot(*b.T)
    ang = np.arctan2(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0], (a * b).sum(axis=1))
    return ang / np.maximum(0.5 * (la + lb), 1e-6)


class OldPhysics:
    """racingline's point-mass physics (S5): the corner speed from its curvature law, the lap time from its own estimator."""

    def __init__(self, ph=None):
        self.ph = ph or racingline.Physics()

    def lap_time(self, points):
        return racingline.lap_time(points, self.ph)

    def profile(self, points):
        t, v, ds = racingline.lap_time(points, self.ph, with_profile=True)
        k = np.abs(signed_curvature(points))
        den = k - self.ph.lat * self.ph.kk
        vc = np.where(den > 1e-6, np.sqrt(self.ph.lat / np.where(den > 1e-6, den, 1.0)), self.ph.vmax)
        return v, np.minimum(vc, self.ph.vmax)


def slope_limit(o, ds, slope, lo, hi):
    """racingline's limit on the sideways change per metre (both directions round the lap), then the box."""
    n = len(o)
    o = o.copy()
    lim = slope * ds
    for _ in range(2):
        for i in range(1, 2 * n):
            a_, b_ = (i - 1) % n, i % n
            o[b_] = min(max(o[b_], o[a_] - lim[a_]), o[a_] + lim[a_])
        for i in range(2 * n - 2, -1, -1):
            a_, b_ = (i + 1) % n, i % n
            o[b_] = min(max(o[b_], o[a_] - lim[b_]), o[a_] + lim[b_])
    return np.minimum(np.maximum(o, lo), hi)


def stage_a(c0, r0, lo, hi, physics, beta=0.0, iters=8, tol=0.02, step=1.0, slope=None, log=print, eps=1e-7, kappa_rate=None):
    """-> {"offsets", "lap_time", "history": [(iteration, lap time), ...]}. Keeps the best path found (the estimate can rise in an iteration)."""
    n = len(c0)
    ds_c = np.hypot(*(np.roll(c0, -1, axis=0) - c0).T)
    ds = float(ds_c.mean())
    o = np.clip(np.zeros(n), lo, hi)
    pts = c0 + o[:, None] * r0
    best_t = physics.lap_time(pts)
    best_o, hist = o.copy(), [(0, best_t)]
    log("stage A: start (centre line) %.2f s, %d points, ds %.2f m" % (best_t, n, ds))
    for it in range(1, iters + 1):
        v, vc = physics.profile(pts)
        w = 1.0 + beta * np.maximum(vc - v, 0.0) / np.maximum(vc, 1.0)
        kap = signed_curvature(pts)
        # the offset step d about the current path: minimise sum w (kap + kap^2 d + d'')^2 over lo - o <= d <= hi - o
        band, g = qp.curvature_band(kap, w, ds, eps)
        if kappa_rate is not None:             # I2: |kappa[i+1] - kappa[i]| <= kappa_rate(v) ds, linearised about the current path
            c = 1.0 / (ds * ds)
            k2 = kap * kap
            C = {-1: -c, 0: 3.0 * c - k2, 1: -3.0 * c + np.roll(k2, -1), 2: c}
            dk = np.roll(kap, -1) - kap
            lim = kappa_rate(np.maximum(v, 5.0)) * ds
            # the bound is on the new path; the current path may already exceed it (keep that much, never more)
            lim = np.maximum(lim, np.abs(dk))
            d, info = qp.solve_box_lin(band, g, lo - o, hi - o, C, -lim - dk, lim - dk, tol=1e-6, max_iter=20000)
        elif slope:                              # the slope limit as a hard constraint on the new offsets' differences: |(o + d)'| <= slope ds
            do = np.roll(o, -1) - o
            d, info = qp.solve_box_diff(band, g, lo - o, hi - o, -slope * ds_c - do, slope * ds_c - do, tol=1e-6, max_iter=20000)
        else:
            d, info = qp.solve_box(band, g, lo - o, hi - o, tol=1e-6, max_iter=20000)
        o_new = o + step * d
        if slope:
            o_new = slope_limit(o_new, ds_c, slope, lo, hi)      # removes the residual (ADMM tolerance)
        pts_new = c0 + o_new[:, None] * r0
        t = physics.lap_time(pts_new)
        hist.append((it, t))
        log("stage A: iteration %d: %.2f s (QP %d iterations, %s)" % (it, t, info["iterations"], "converged" if info["converged"] else "NOT converged"))
        if t < best_t:
            improvement = best_t - t
            best_t, best_o = t, o_new.copy()
        else:
            improvement = 0.0
        o, pts = o_new, pts_new
        if it > 1 and improvement < tol:
            break
    return {"offsets": best_o, "lap_time": best_t, "history": hist}


def old_corridor(track, margin=1.2):
    """racingline.optimise's own centre line, offset direction and box (S5: the same corridor)."""
    c0, r0, left, right = racingline.geometry(track)
    lo = np.minimum(-(right - margin), 0.0)
    hi = np.maximum(left - margin, 0.0)
    return c0, r0, lo, hi


def lap_seconds_str(t):
    return "%d:%04.1f" % (int(t // 60), t - 60 * int(t // 60)) if math.isfinite(t) else "-"


class BookPhysics:
    """The car book's g-g-v as a point mass on the path (plan C 4.4 step 1): the corner speed from v^2 kappa = scale ay_max(v); forward and
    backward passes on two laps with the friction ellipse between the lateral use and the longitudinal limits. `scale` multiplies the grip limits
    (lateral and braking); the engine's drive limit is not scaled. kappa is smoothed over `span` metres (a driven path is noisy)."""

    def __init__(self, book, scale=1.0, span=10.0, vmax=90.0, elevation=None, between=False):
        self.G = book.ggv()
        self.scale, self.span, self.vmax = scale, span, vmax
        self.between = between                # corner speeds between the table's 1 m/s steps (a bend then has one slowest point, not a flat stretch)
        self.elevation = elevation            # per point (m), same order as the points: adds the gradient g dy/ds to both passes

    def _kappa(self, points):
        k = np.abs(signed_curvature(points))
        ds = np.hypot(*(np.roll(points, -1, axis=0) - points).T)
        m = max(1, int(round(self.span / max(ds.mean(), 0.1))))
        if m > 1:
            kern = np.ones(m) / m
            k = np.convolve(np.concatenate([k[-m:], k, k[:m]]), kern, mode="same")[m:-m]
        return k, ds

    def _profile(self, points):
        G = self.G
        k, ds = self._kappa(points)
        s = np.broadcast_to(np.asarray(self.scale, dtype=float), (len(points),))      # a scalar, or lambda(s) per point (plan C 4.4)
        v_tab = G["v"]
        ok = v_tab ** 2 * k[:, None] <= s[:, None] * G["ay_max"][None, :]
        idx = np.where(ok.all(axis=1), len(v_tab) - 1, np.argmin(ok, axis=1) - 1)
        vc = np.where(idx >= 0, v_tab[np.maximum(idx, 0)], v_tab[0])
        if self.between:
            over = v_tab ** 2 * k[:, None] - s[:, None] * G["ay_max"][None, :]      # over the limit where positive
            a = np.clip(idx, 0, len(v_tab) - 2)
            y0, y1 = over[np.arange(len(a)), a], over[np.arange(len(a)), a + 1]
            part = np.clip(-y0 / np.where(y1 - y0 > 1e-9, y1 - y0, 1.0), 0.0, 1.0)
            vc = np.where(idx >= 0, v_tab[a] + part * (v_tab[a + 1] - v_tab[a]), vc)
        vc = np.where(ok.all(axis=1), self.vmax, vc)
        n = len(points)
        if self.elevation is not None:
            grade = 9.81 * (np.roll(self.elevation, -1) - self.elevation) / np.maximum(ds, 0.1)      # deceleration from climbing, m/s^2
        else:
            grade = np.zeros(n)

        def lim(v, key):
            return np.interp(v, v_tab, G[key])

        def ellipse(v, kk, sc):
            r = (v * v * kk) / np.maximum(sc * lim(v, "ay_max"), 1e-6)
            return np.sqrt(np.clip(1.0 - r * r, 0.0, 1.0))
        vb = np.empty(n)                      # backward pass (braking), two laps
        cur = vc[0]
        for lap in range(2):
            for i in range(n - 1, -1, -1):
                j = (i + 1) % n
                a = -s[i] * lim(cur, "ax_brake") * ellipse(cur, k[j], s[j]) - grade[i]
                cur = min(vc[i], math.sqrt(max(cur * cur + 2.0 * a * ds[i], 1.0)))
                vb[i] = cur
        v = np.empty(n)
        cur = vb[0]
        for lap in range(2):
            for i in range(n):
                v[i] = cur = min(vb[i], cur)
                a = max(lim(cur, "ax_drive") * ellipse(cur, k[i], s[i]), 0.0) - grade[i]
                cur = math.sqrt(max(cur * cur + 2.0 * a * ds[i], 1.0))
        return v, vc, ds

    def profile(self, points):
        v, vc, _ = self._profile(points)
        return v, vc

    def lap_time(self, points, with_profile=False):
        v, vc, ds = self._profile(points)
        t = float((ds / np.maximum(0.5 * (v + np.roll(v, -1)), 1.0)).sum())
        return (t, v, ds) if with_profile else t


def steering_rate_limit(gain_v, gain, lock_rate=2.22, wheelbase=2.70):
    """I2: the largest dkappa/ds (1/m^2) the hands can make at speed v: lock_rate (lock per second, A1) x road-wheel angle per unit of
    steering at v (horizon's fitted gain table) / (wheelbase v)."""
    gv, gg = np.asarray(gain_v, float), np.asarray(gain, float)
    return lambda v: lock_rate * np.interp(v, gv, gg) / (wheelbase * np.asarray(v, float))
