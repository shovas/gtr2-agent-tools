r"""The `horizon` car model: a single-track car with measured loads, one saturating curve per axle, combined-slip coupling, a drive and
brake law and actuator lags. Vectorised: every argument may be an array, so a rollout advances many candidate cars at once.
Needs numpy (pinned in scripts/requirements.txt). Plan: docs/third-model-plan.md.

Conventions: yaw positive turning right; u forward and w rightward velocity; lateral force positive to the right.
    u' = a_fwd + r w          w' = (Fyf + Fyr) / m - r u          r' = (a Fyf - b Fyr) / Iz
    slip angles: front = delta - atan((w + a r) / u), rear = -atan((w - b r) / u)
"""
import numpy as np

MASS, IZ = 1274.0, 1230.0                  # mass measured from force over acceleration; yaw inertia from the car's .hdc
WHEELBASE, REAR_SHARE = 2.70, 0.57         # .hdc CGRearRange setting 0
LF, LR = WHEELBASE * REAR_SHARE, WHEELBASE * (1.0 - REAR_SHARE)      # centre of gravity to the front and the rear axle
RADIUS = 0.322                             # driven wheel radius used by the gear logic, m
# the driver's input models in wheel mode (gtr2-drive-lap.py defaults): vmax, inertia, friction, stiction, wn, lowest, highest
RACK = {"steer": (1000.0 / 450.0, 1.0, 1.0, 1.5, 14.0, -1.0, 1.0), "duty": (5.0, 0.7, 0.5, 0.8, 20.0, 0.0, 1.0),
        "brake": (5.0, 1.2, 1.0, 1.5, 18.0, 0.0, 1.0)}
GAIN_V = np.array([15.0, 25.0, 35.0, 45.0, 55.0, 70.0, 90.0])      # speeds at which the road-wheel angle per steering command is fitted
FZ_REF_F, FZ_REF_R = 6500.0, 9500.0        # reference axle loads for load sensitivity, N
DT = 0.01                                  # integration step, s
U_MIN = 8.0                                # slip angles are not formed below this speed, m/s


def curve(alpha, b, c, e):
    """Magic-formula shape, peak 1."""
    x = b * alpha
    return np.sin(c * np.arctan(x - e * (x - np.arctan(x))))


def axle_mu(alpha, fz, tyre, fz_ref):
    """lateral force over load of one axle at slip angle alpha (rad) and load fz (N)."""
    b, c, d, e, ks = tyre["B"], tyre["C"], tyre["D"], tyre["E"], tyre["ks"]
    return d * (1.0 - ks * (fz / fz_ref - 1.0)) * curve(alpha, b, c, e)


def combined(a_long, k):
    """share of lateral force left while the axle also carries a longitudinal acceleration a_long (m/s^2)."""
    return np.sqrt(np.clip(1.0 - (k * a_long) ** 2, 0.15, 1.0))


def loads(p, u, a_fwd):
    zf, zr = p["load_f"], p["load_r"]
    return (np.maximum(zf[0] + zf[1] * u * u + zf[2] * a_fwd, 800.0),
            np.maximum(zr[0] + zr[1] * u * u + zr[2] * a_fwd, 800.0))


def thrust(car, u, gear):
    """engine force at the wheels over mass (m/s^2, no losses) at speed u in `gear`; zero out of gear and past the rev limit."""
    ratios = np.array([0.0] + list(car["gears"]))
    g = np.clip(gear, 0, len(ratios) - 1).astype(int)
    ratio = ratios[g]
    rpm = u / RADIUS * ratio * 9.5493
    curve_rpm = np.array([c[0] for c in car["curve"]])
    curve_nm = np.array([c[1] for c in car["curve"]])
    nm = np.interp(np.maximum(rpm, 2500.0), curve_rpm, curve_nm)
    return np.where((g > 0) & (rpm < car["limit"]), nm * ratio / RADIUS / MASS, 0.0), ratio


def long_features(car, u, r, duty, brake, gear):
    """features of the linear forward-acceleration law; the last axis is the feature index."""
    push, ratio = thrust(car, u, gear)
    u2 = u * u / 1000.0
    return np.stack([np.ones_like(u), u2, duty * push, (1.0 - duty) * ratio, brake, brake * u2, (r * u / 10.0) ** 2], axis=-1)


def long_accel(p, car, u, r, duty, brake, gear):
    a = long_features(car, u, r, duty, brake, gear) @ np.asarray(p["long"])
    return np.clip(a, -22.0, p["drive_cap"])


def wheel_angle(p, u, cmd):
    return cmd * np.interp(u, GAIN_V, p["gain"])


def drive_demand(p, car, u, duty, gear):
    """forward acceleration the engine is asked for (m/s^2), before any wheelspin."""
    return p["long"][2] * duty * thrust(car, u, gear)[0]


def axle_forces(p, u, w, r, cmd, a_fwd, demand):
    us = np.maximum(u, U_MIN)
    delta = wheel_angle(p, us, cmd)
    alpha_f = delta - np.arctan((w + LF * r) / us)
    alpha_r = -np.arctan((w - LR * r) / us)
    fz_f, fz_r = loads(p, u, a_fwd)
    brake_part = np.minimum(a_fwd, 0.0)
    drive_part = np.maximum(demand, 0.0)      # the engine's demand, not the acceleration reached: a spinning tyre loses side grip
    fy_f = fz_f * axle_mu(alpha_f, fz_f, p["front"], FZ_REF_F) * combined(brake_part, p["kb_f"])
    fy_r = fz_r * axle_mu(alpha_r, fz_r, p["rear"], FZ_REF_R) * combined(brake_part, p["kb_r"]) * combined(drive_part, p["kd_r"])
    return fy_f, fy_r, alpha_f, alpha_r


def step(p, car, u, w, r, cmd, duty, brake, gear, dt=DT):
    """one integration step of the velocities; returns u, w, r and the slip angles used."""
    a = long_accel(p, car, u, r, duty, brake, gear)
    fy_f, fy_r, alpha_f, alpha_r = axle_forces(p, u, w, r, cmd, a, drive_demand(p, car, u, duty, gear))
    du = a + r * w
    dw = (fy_f + fy_r) / MASS - r * u
    dr = (LF * fy_f - LR * fy_r) / (IZ * p["iz_scale"])
    u = np.maximum(u + dt * du, 1.0)
    w = np.clip(w + dt * dw, -60.0, 60.0)
    r = np.clip(r + dt * dr, -6.0, 6.0)
    return u, w, r, alpha_f, alpha_r


def rack(goal, spec, dt=DT, x0=None, v0=None):
    """inputs.RackModel for many cars at once: goal (cars x time) -> position, starting at rest on the first goal
    (or from the position x0 and speed v0, one per car, when a live state is known)."""
    vmax, inertia, friction, stiction, wn, lo, hi = spec
    wn = wn / np.sqrt(inertia)
    goal = np.clip(goal, lo, hi)
    x = goal[:, 0].copy() if x0 is None else np.array(x0, float)
    v = np.zeros(len(goal)) if v0 is None else np.array(v0, float)
    out = np.empty_like(goal)
    for i in range(goal.shape[1]):
        drive = wn ** 2 * (goal[:, i] - x) - 2.0 * 0.9 * wn * v
        stuck = (np.abs(v) < 1e-4) & (np.abs(drive) <= stiction)
        vn = v + drive * dt
        vn = np.sign(vn) * np.maximum(np.abs(vn) - friction * dt, 0.0)
        if vmax > 0:
            vn = np.clip(vn, -vmax, vmax)
        v = np.where(stuck, 0.0, vn)
        x = np.clip(x + v * dt, lo, hi)
        v = np.where((x <= lo) | (x >= hi), 0.0, v)
        out[:, i] = x
    return out


def delayed(series, delay, dt=DT):
    """a series (cars x time) seen `delay` seconds later."""
    n = series.shape[1]
    pos = np.clip(np.arange(n) - delay / dt, 0.0, n - 1.0)
    lo = np.floor(pos).astype(int)
    hi = np.minimum(lo + 1, n - 1)
    f = pos - lo
    return series[:, lo] * (1.0 - f) + series[:, hi] * f


def rollout(p, car, u0, w0, r0, cmd, duty, brake, gear, lead):
    """simulate many windows open loop from the logged inputs.

    cmd, duty, brake: the positions of the wheel and pedals after the rack model (rack()), gear: all (windows x steps) on the DT grid,
    starting `lead` steps before the window so the delays have history.
    -> dict of (windows x steps-after-lead+1) arrays: u, w, r, x (forward), y (right), psi, alpha_f, alpha_r in the start frame."""
    cmd_a = delayed(cmd, p["steer_delay"])
    duty_a = delayed(duty, p["pedal_delay"])
    brake_a = delayed(brake, p["pedal_delay"])
    n, total = cmd.shape
    steps = total - lead
    out = {k: np.zeros((n, steps + 1)) for k in ("u", "w", "r", "x", "y", "psi", "alpha_f", "alpha_r")}
    u, w, r = u0.copy(), w0.copy(), r0.copy()
    x, y, psi = np.zeros(n), np.zeros(n), np.zeros(n)
    out["u"][:, 0], out["w"][:, 0], out["r"][:, 0] = u, w, r
    for i in range(steps):
        j = lead + i
        c, s = np.cos(psi), np.sin(psi)
        x = x + DT * (u * c - w * s)
        y = y + DT * (u * s + w * c)
        psi = psi + DT * r
        u, w, r, af, ar = step(p, car, u, w, r, cmd_a[:, j], duty_a[:, j], brake_a[:, j], gear[:, j])
        for key, v in (("u", u), ("w", w), ("r", r), ("x", x), ("y", y), ("psi", psi), ("alpha_f", af), ("alpha_r", ar)):
            out[key][:, i + 1] = v
    return out
