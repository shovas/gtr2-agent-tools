r"""Path tracker of the `optimum` model (plan G card 2j; plan C section 4.5; Kapania and Gerdes, design source 1).

Conventions (horizon's plant): X += u sin(psi) + w cos(psi), Y += u cos(psi) - w sin(psi); psi and yaw rate r positive turning right; the path's
kappa = dpsi/ds (positive for right bends); the lateral error e positive when the car is RIGHT of the path; steering command positive right,
road-wheel angle = command x gain(u) (horizon's fitted table).

    path = Path(X, Y)                                  # points of a closed path; psi and kappa computed
    trk = Tracker(path, gain_v, gain)                  # gains: TAU, X_LA, WN, K_R below
    cmd, info = trk.step(X, Y, psi, u, r)              # once per 0.01 s loop; info: e, dpsi, delta_ff, delta_fb, ff_share
Per loop: the nearest path point (windowed search forward from the last), the feedforward wheel angle L kappa at the preview point s + u TAU, the
lookahead feedback -k_p (e + x_la dpsi) with k_p = WN^2 L / u^2 (closed-loop lateral bandwidth WN) and x_la = X_LA0 + X_LA1 u,
yaw damping -K_R (r - u kappa). The core is one plain function (`_core`), compiled with numba when present; both agree (test_optimum).
"""
import math

import numpy as np

from . import _HERE  # noqa: F401

try:
    import numba_import
    numba = numba_import.import_numba()
    NUMBA = True
except Exception:
    numba = None
    NUMBA = False

TAU = 0.30          # preview time for the feedforward, s (plan C start value; re-fitted in the shadow session)
# Gains tuned 2026-12-09 on horizon's plant (card 2j): plan C's start values (x_la = 10 + 0.3 u, bandwidth 1.2 rad/s, yaw damping 0.02) left
# the 1 m step 0.35 m off after 3 s at 20 m/s and 3.8 m at 60 m/s (damping falls with speed as 0.6 x_la / u). Scanned: bandwidth 1.0 to 2.5,
# x_la = (2 or 5) + (0.8 to 1.8) u, yaw damping 0 to 0.05. Chosen: 2.5 rad/s, 2 + 0.9 u, 0.05: after 3 s 0.03, 0.04, 0.08 m at 15, 30,
# 45 m/s, no overshoot over 0.22 m. At 60 m/s a limit cycle of the human-like steering rack (stiction, friction, delays; the user keeps the
# input model unchanged) leaves 0.16 to 0.21 m, which no gain in the scan removed.
X_LA0, X_LA1 = 2.0, 0.9
WN = 2.5            # target closed-loop lateral bandwidth, rad/s
K_R = 0.05          # yaw damping, command per rad/s
WHEELBASE = 2.70


def _core_py(X, Y, psi, u, r, i_last, PX, PY, PPSI, PK, ds, gain_v, gain, tau, xla0, xla1, wn, kr, L):
    n = PX.shape[0]
    best, bi = 1e18, i_last
    for k in range(-5, 40):
        j = (i_last + k) % n
        d = (PX[j] - X) ** 2 + (PY[j] - Y) ** 2
        if d < best:
            best, bi = d, j
    cp, sp = math.cos(PPSI[bi]), math.sin(PPSI[bi])
    e = (X - PX[bi]) * cp - (Y - PY[bi]) * sp
    dpsi = psi - PPSI[bi]
    while dpsi > math.pi:
        dpsi -= 2 * math.pi
    while dpsi < -math.pi:
        dpsi += 2 * math.pi
    uu = max(u, 5.0)
    jp = (bi + int(round(uu * tau / ds))) % n
    delta_ff = L * PK[jp]
    kp = wn * wn * L / (uu * uu)
    xla = xla0 + xla1 * uu
    delta_fb = -kp * (e + xla * dpsi)
    g = np.interp(uu, gain_v, gain)
    cmd = (delta_ff + delta_fb) / g - kr * (r - uu * PK[bi])
    cmd = min(max(cmd, -1.0), 1.0)
    return cmd, bi, e, dpsi, delta_ff, delta_fb


_core = numba.njit(cache=True)(_core_py) if NUMBA else _core_py


def _wrap(a):
    while a > math.pi:
        a -= 2 * math.pi
    while a < -math.pi:
        a += 2 * math.pi
    return a


def _interp_core_py(X, Y, psi, u, r, i_last, PX, PY, PPSI, PK, ds, gain_v, gain, tau, xla0, xla1, wn, kr, L, ahead=False):
    """Plan H F2: the car projected onto the path's segment (not snapped to the nearest point); heading interpolated between the vertex
    headings (each the mean of its two segments), curvature between the vertices, the preview point by arc length. Without it, the heading
    error stepped by ds x kappa at every point (0.09 rad per 5 m in slow corners, 5.19).
    ahead (plan L K19): the heading is read half a sample (2.5 m) ahead, as the stepped version does on average: its point i carries the
    heading of the segment after i. Without it the same gains hold the car about x_la x 2.5 m x kappa wide (H.13 and H.15 went off)."""
    n = PX.shape[0]
    best, bi = 1e18, i_last
    for k in range(-5, 40):
        j = (i_last + k) % n
        d = (PX[j] - X) ** 2 + (PY[j] - Y) ** 2
        if d < best:
            best, bi = d, j
    j = bi
    j1 = (j + 1) % n
    sx, sy = PX[j1] - PX[j], PY[j1] - PY[j]
    f = ((X - PX[j]) * sx + (Y - PY[j]) * sy) / max(sx * sx + sy * sy, 1e-9)
    if f < 0.0:      # behind the nearest point: the segment before it
        j = (bi - 1) % n
        j1 = bi
        sx, sy = PX[j1] - PX[j], PY[j1] - PY[j]
        f = ((X - PX[j]) * sx + (Y - PY[j]) * sy) / max(sx * sx + sy * sy, 1e-9)
    f = min(max(f, 0.0), 1.0)
    cp, sp = math.cos(PPSI[j]), math.sin(PPSI[j])
    e = (X - PX[j]) * cp - (Y - PY[j]) * sp
    h0 = PPSI[j] - 0.5 * _wrap(PPSI[j] - PPSI[(j - 1) % n])      # vertex headings
    h1 = PPSI[j] + 0.5 * _wrap(PPSI[j1] - PPSI[j])
    href = h0 + f * _wrap(h1 - h0)
    if ahead:
        href = PPSI[j] + f * _wrap(PPSI[j1] - PPSI[j])
    dpsi = _wrap(psi - href)
    kcar = PK[j] + f * (PK[j1] - PK[j])
    uu = max(u, 5.0)
    sf = j + f + uu * tau / ds
    jp = int(math.floor(sf))
    fp = sf - jp
    delta_ff = L * (PK[jp % n] + fp * (PK[(jp + 1) % n] - PK[jp % n]))
    kp = wn * wn * L / (uu * uu)
    xla = xla0 + xla1 * uu
    delta_fb = -kp * (e + xla * dpsi)
    g = np.interp(uu, gain_v, gain)
    cmd = (delta_ff + delta_fb) / g - kr * (r - uu * kcar)
    cmd = min(max(cmd, -1.0), 1.0)
    return cmd, bi, e, dpsi, delta_ff, delta_fb


if NUMBA:
    _wrap = numba.njit(cache=True)(_wrap)
_interp_core = numba.njit(cache=True)(_interp_core_py) if NUMBA else _interp_core_py


class Path:
    def __init__(self, X, Y):
        self.X, self.Y = np.asarray(X, float), np.asarray(Y, float)
        dX, dY = np.roll(self.X, -1) - self.X, np.roll(self.Y, -1) - self.Y
        self.ds = float(np.hypot(dX, dY).mean())
        self.psi = np.arctan2(dX, dY)
        dpsi = np.angle(np.exp(1j * (np.roll(self.psi, -1) - self.psi)))
        self.kappa = 0.5 * (dpsi + np.roll(dpsi, 1)) / self.ds


class Tracker:
    def __init__(self, path, gain_v, gain, tau=TAU, wn=WN, kr=K_R, use_numba=True, xla=None, interp=False, ahead=False, sideslip=None):
        self.p = path
        # sideslip (a, c): the car's steady sideslip is path curvature x (a - c u^2), positive = it moves right of where it points
        # (Kapania and Gerdes: the lookahead error belongs to the direction of travel, not to the body's heading)
        self.sideslip = None if sideslip is None else (float(sideslip[0]), float(sideslip[1]))
        self.gv, self.g = np.asarray(gain_v, float), np.asarray(gain, float)
        self.tau, self.wn, self.kr = tau, wn, kr
        if interp:      # plan H F2
            self.core = _interp_core if (use_numba and NUMBA) else _interp_core_py
        else:
            self.core = _core if (use_numba and NUMBA) else _core_py
        self.more = (bool(ahead),) if interp else ()
        self.i = 0
        self.xla = xla or (X_LA0, X_LA1)

    def step(self, X, Y, psi, u, r):
        p = self.p
        if self.sideslip is not None:      # the heading the car will travel on in a steady turn here, in place of the body's
            psi = psi + float(p.kappa[self.i]) * (self.sideslip[0] - self.sideslip[1] * u * u)
        cmd, self.i, e, dpsi, dff, dfb = self.core(X, Y, psi, u, r, self.i, p.X, p.Y, p.psi, p.kappa, p.ds, self.gv, self.g,
                                                   self.tau, self.xla[0], self.xla[1], self.wn, self.kr, WHEELBASE, *self.more)
        share = abs(dff) / max(abs(dff) + abs(dfb), 1e-9)
        return cmd, {"e": e, "dpsi": dpsi, "delta_ff": dff, "delta_fb": dfb, "ff_share": share, "i": self.i}
