r"""The compiled loops of the `horizon` controller's rollout (the vehicle step loop, the three input racks and the cost along the road), compiled with numba (P2 of docs/horizon-human-model-program.md). The numpy version in
`controller.py` (`_rollout_cost`) is the reference and the fallback: this file must give the same numbers (checked by `gtr2-solve-profile.py --check`
and by `test_horizon.py`), and the controller uses it only when numba imports (`AVAILABLE`). numba adds: a JIT compiler for this loop, so one rollout
of 192 candidates is three compiled calls instead of about 1,500 small numpy calls (a solve of 2.7 ms instead of 11 ms). It needs the x64 Microsoft Visual C++ runtime on Windows.
"""
import math
import os
import sys

import numpy as np


def _import_numba():
    """numba imports the third-party `coverage` package; the repository has its own `scripts/gtr2_ui/coverage.py` (a report script that prints on import),
    which shadows it whenever gtr2_ui is on sys.path (it is, in the driver and the worker). Import with every directory that holds a `coverage.py` taken off
    the path, and put things back."""
    saved_path, saved_mod = list(sys.path), sys.modules.get("coverage")
    sys.path[:] = [e for e in sys.path if not os.path.exists(os.path.join(e or ".", "coverage.py"))]
    if saved_mod is not None and not hasattr(saved_mod, "types"):
        del sys.modules["coverage"]
    try:
        import numba
        return numba
    finally:
        sys.path[:] = saved_path
        if saved_mod is not None and "coverage" in sys.modules and not hasattr(sys.modules["coverage"], "types"):
            sys.modules["coverage"] = saved_mod


try:
    numba = _import_numba()
    AVAILABLE = True
except Exception:       # not installed, or its runtime is missing: the controller keeps using numpy
    numba = None
    AVAILABLE = False

if AVAILABLE:
    @numba.njit(cache=True, fastmath=False)
    def step_loop(cmd, duty, brake, tab, ts, top, k1f, k2f, k1r, k2r, g_u, g_w, g_r, g_X, g_Y, g_psi, dt, c6, cap, u_min, lf, lr, mass, inv_iz,
                  bf, cf, ef, br, cr, er, zf2, zr2, kbf, kbr, kdr, rec):
        """cmd, duty, brake: steps x rows; k1f..k2r: per-row tyre constants (rows); g_*: start state (rows); rec: out, steps x 8 x rows."""
        T, n = cmd.shape
        for j in range(n):
            u, ww, r = g_u[j], g_w[j], g_r[j]
            X, Y, psi = g_X[j], g_Y[j], g_psi[j]
            for i in range(T):
                sin_psi, cos_psi = math.sin(psi), math.cos(psi)
                ix = int(u * ts)
                if ix > top:
                    ix = top
                a = tab[0, ix] + duty[i, j] * tab[1, ix] + brake[i, j] * tab[2, ix] + c6 * (r * u) ** 2
                a = min(max(a, -22.0), cap)
                us = max(u, u_min)
                alpha_f = cmd[i, j] * tab[6, ix] - math.atan((ww + lf * r) / us)
                alpha_r = -math.atan((ww - lr * r) / us)
                fz_f = max(tab[4, ix] + zf2 * a, 800.0)
                fz_r = max(tab[5, ix] + zr2 * a, 800.0)
                ap = min(a, 0.0)
                xf = bf * alpha_f
                xr = br * alpha_r
                sf = math.sin(cf * math.atan(xf - ef * (xf - math.atan(xf))))
                sr = math.sin(cr * math.atan(xr - er * (xr - math.atan(xr))))
                dem = duty[i, j] * tab[3, ix]
                fy_f = fz_f * (k1f[j] - k2f[j] * fz_f) * sf * math.sqrt(max(1.0 - (kbf * ap) ** 2, 0.15))
                fy_r = (fz_r * (k1r[j] - k2r[j] * fz_r) * sr * math.sqrt(max(1.0 - (kbr * ap) ** 2, 0.15))
                        * math.sqrt(max(1.0 - (kdr * dem) ** 2, 0.15)))
                du = a + r * ww
                dw = (fy_f + fy_r) / mass - r * u
                dr = (lf * fy_f - lr * fy_r) * inv_iz
                u = max(u + dt * du, 1.0)
                ww = min(max(ww + dt * dw, -60.0), 60.0)
                r = min(max(r + dt * dr, -6.0), 6.0)
                X = X + dt * (u * sin_psi + ww * cos_psi)
                Y = Y + dt * (u * cos_psi - ww * sin_psi)
                psi = psi + dt * r
                rec[i, 0, j] = X
                rec[i, 1, j] = Y
                rec[i, 2, j] = psi
                rec[i, 3, j] = u
                rec[i, 4, j] = r
                rec[i, 5, j] = alpha_f
                rec[i, 6, j] = alpha_r
                rec[i, 7, j] = ww

    @numba.njit(cache=True, fastmath=False)
    def racks_loop(goal, x0, v0, vmax, friction, stiction, w2, w9, lo, hi, dt, out):
        """the three input racks (steering, throttle, brake) for every candidate: goals (rows x steps) -> positions (rows x steps)."""
        rows, steps = goal.shape
        for j in range(rows):
            x, v = x0[j], v0[j]
            for i in range(steps):
                g = min(max(goal[j, i], lo[j]), hi[j])
                drive = w2[j] * (g - x) - w9[j] * v
                stuck = abs(v) < 1e-4 and abs(drive) <= stiction[j]
                vn = v + drive * dt
                s = 1.0 if vn > 0.0 else (-1.0 if vn < 0.0 else 0.0)
                vn = s * max(abs(vn) - friction[j] * dt, 0.0)
                vn = min(max(vn, -vmax[j]), vmax[j])
                v = 0.0 if stuck else vn
                x = min(max(x + v * dt, lo[j]), hi[j])
                if x <= lo[j] or x >= hi[j]:
                    v = 0.0
                out[j, i] = x

    @numba.njit(cache=True, fastmath=False)
    def path_cost(rec, idx0, dt, ds, plen, n_path, pX, pY, ppsi, pkappa, ps_grid, pv, room_l, room_r,
                  w_corridor, w_line, w_heading, w_yaw, w_slip, w_over, w_under, margin, slip_cap, terminal, cost):
        """the cost of every candidate along the road: corridor, line, heading, yaw rate, slip and speed terms summed over the steps (the input-rate term is added by the caller)."""
        T, _, n = rec.shape
        two_pi = 2.0 * math.pi
        for j in range(n):
            arc = idx0 * ds
            total = 0.0
            last_speed = 0.0
            for i in range(T):
                X, Y, psi, u, r = rec[i, 0, j], rec[i, 1, j], rec[i, 2, j], rec[i, 3, j], rec[i, 4, j]
                af, ar = rec[i, 5, j], rec[i, 6, j]
                arc += u * dt
                centre = int(np.rint(arc / ds))
                best_d, best_k = 1e300, 0
                for k in range(-4, 5):
                    c = (centre + k) % n_path
                    dx, dy = X - pX[c], Y - pY[c]
                    d = dx * dx + dy * dy
                    if d < best_d:
                        best_d, best_k = d, k
                ix = (centre + best_k) % n_path
                ddx, ddy = X - pX[ix], Y - pY[ix]
                ps = ppsi[ix]
                off = ddx * math.cos(ps) - ddy * math.sin(ps)
                s_path = (centre + best_k) * ds + ddx * math.sin(ps) + ddy * math.cos(ps)
                sm = s_path % plen                      # periodic linear interpolation of the planned speed, as numpy's interp(period=)
                k0 = int(math.floor((sm - ps_grid[0]) / ds))
                if k0 < 0:
                    k0 = 0
                if k0 > n_path - 1:
                    k0 = n_path - 1
                k1 = k0 + 1
                s1 = ps_grid[k1] if k1 < n_path else ps_grid[0] + plen
                v1 = pv[k1] if k1 < n_path else pv[0]
                vref = pv[k0] + (v1 - pv[k0]) * (sm - ps_grid[k0]) / (s1 - ps_grid[k0])
                viol = max(off - (room_r[ix] - margin), 0.0) + max(-off - (room_l[ix] - margin), 0.0)
                slip = max(max(abs(ar), abs(af)) - slip_cap, 0.0)
                speed = w_over * max(u - vref, 0.0) ** 2 + w_under * max(vref - u, 0.0) ** 2
                h = (psi - ps + math.pi) % two_pi - math.pi
                c_ = (w_corridor * viol ** 2 + w_line * off ** 2 + w_heading * h ** 2 + w_yaw * (r - u * pkappa[ix]) ** 2
                      + w_slip * slip ** 2 + speed)
                total += c_
                last_speed = speed
            total += terminal * T * last_speed
            cost[j] = total * dt
