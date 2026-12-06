r"""Identify the car for the `horizon` model from recorded signal logs, and test whether the fitted model predicts logs it never saw
(step 1 of docs/third-model-plan.md). No game needed. Needs numpy (pinned) for the fits and the vectorised simulation; reads the car's
engine and gear files from the game folder.

Stages: (1) axle loads and (2) forward acceleration by linear least squares; (3) one curve per axle by damped least squares on the
logged wheel forces; (4) refinement on the error of open-loop simulation over 1 s windows. Then the test on held-out sessions: position,
yaw rate and sideslip 0.5 and 1.0 s ahead from the logged inputs, against holding speed, yaw rate and sideslip; and the onsets of
recorded slides, also split by where they began (well inside the boundary lines, or at or beyond them, where the model knows nothing
of the surface).

Modes (docs/execution-modes.md): quick (3 fit + 2 test + 4 slide logs, under a minute), normal (24 + 14 + 40 logs), full (every log of the dates; only on
request). Logs are picked evenly by name, so a run repeats exactly.

Usage:   scripts\.venv\Scripts\python.exe -I scripts\gtr2-vehicle-id.py [--mode quick|normal|full] [--out model.json] [--report out.json]
Example: scripts\.venv\Scripts\python.exe -I scripts\gtr2-vehicle-id.py --mode normal
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "gtr2_driving"))
import cargears  # noqa: E402
import limits  # noqa: E402
import trackmap  # noqa: E402
from horizon import logs as hlogs  # noqa: E402
from horizon import model as hm  # noqa: E402

TRAIN_DATES = ("20261129", "20261130", "20261201", "20261202")
TEST_DATES = ("20261204", "20261205")
SLIDE_DATES = ("20261124", "20261125", "20261126", "20261127", "20261128", "20261203", "20261204", "20261205")      # not fitted on
MODES = {"quick": (3, 2, 40, 600, 6), "normal": (24, 14, None, 2500, 25), "full": (None, None, None, 6000, 40)}      # fit logs, test logs, slide logs, fit windows, refine iterations
LEAD = 50            # input history before a window, steps of model.DT
HORIZON = 150        # window length, steps (1.5 s); the gate is read at 1.0 s
TYRE_KEYS = ("B", "C", "D", "E", "ks")
TYRE_LO = {"B": 3.0, "C": 1.0, "D": 0.8, "E": -3.0, "ks": -0.1}
TYRE_HI = {"B": 30.0, "C": 2.2, "D": 2.4, "E": 1.0, "ks": 0.8}


# ---------------------------------------------------------------- fitting helpers
def levmar(fun, x0, lo, hi, iters, log=None):
    """damped least squares with a numeric Jacobian, bounded; fun(x) -> residual vector (already weighted)."""
    x = np.clip(np.array(x0, float), lo, hi)
    huber = lambda r: np.where(np.abs(r) <= 1.5, r, np.sign(r) * np.sqrt(np.maximum(3.0 * np.abs(r) - 2.25, 0.0)))
    r = huber(fun(x))
    cost, lam = float(r @ r), 1e-2
    for it in range(iters):
        jac = np.empty((len(r), len(x)))
        for k in range(len(x)):
            h = 1e-4 * max(abs(x[k]), 0.1 * (hi[k] - lo[k]))
            h = -h if x[k] + h > hi[k] else h
            xx = x.copy()
            xx[k] += h
            jac[:, k] = (huber(fun(xx)) - r) / h
        g, hess = jac.T @ r, jac.T @ jac
        for _ in range(8):
            dx = -np.linalg.solve(hess + lam * np.diag(np.diag(hess) + 1e-9), g)
            xn = np.clip(x + dx, lo, hi)
            rn = huber(fun(xn))
            cn = float(rn @ rn)
            if cn < cost:
                break
            lam *= 8.0
        else:
            break
        done = (cost - cn) < 2e-4 * cost
        x, r, cost, lam = xn, rn, cn, max(lam / 4.0, 1e-5)
        if log:
            log("    iteration %d: cost %.1f" % (it + 1, cost))
        if done:
            break
    return x


def racked(d, key):
    """the position of the wheel or a pedal after the driver's rack model, rebuilt on a 100 Hz grid from the logged goals; cached."""
    name = "_rack_" + key
    if name not in d:
        t = d["t"] + d["session"] * 1e5
        parts = [np.nonzero(d["session"] == s)[0] for s in np.unique(d["session"])]
        grids = [np.arange(t[m[0]], t[m[-1]] + hm.DT, hm.DT) for m in parts]
        longest = max(len(g) for g in grids)
        goal = np.empty((len(parts), longest))
        for k, (m, g) in enumerate(zip(parts, grids)):
            goal[k, :len(g)] = np.interp(g, t[m], d[key][m])
            goal[k, len(g):] = goal[k, len(g) - 1]
        pos = hm.rack(goal, hm.RACK[key])
        d[name] = (np.concatenate(grids), np.concatenate([pos[k, :len(g)] for k, g in enumerate(grids)]))
    return d[name]


def lagged(d, key, delay):
    """that position as the car feels it `delay` seconds later, on the log's rows."""
    g, x = racked(d, key)
    return np.interp(d["t"] + d["session"] * 1e5 - delay, g, x)


def rows_mask(d, vmin=15.0):
    return d["linked"] & d["quiet"] & (d["speed"] > vmin) & (np.abs(d["beta"]) < 0.45) & (d["gear"] >= 1)


def fit_loads(d):
    m = rows_mask(d, 8.0)
    a = np.stack([np.ones(m.sum()), d["speed"][m] ** 2, d["a_fwd"][m]], axis=1)
    out = {}
    for name, key in (("load_f", "fz_f"), ("load_r", "fz_r")):
        c = np.linalg.lstsq(a, d[key][m], rcond=None)[0]
        out[name] = [float(v) for v in c]
        out[name + "_rms"] = float(np.sqrt(np.mean((a @ c - d[key][m]) ** 2)))
    return out


def fit_long(d, car, log):
    m = rows_mask(d)
    u = d["speed"] * np.cos(d["beta"])
    best = None
    for delay in (0.0, 0.03, 0.06, 0.10, 0.15):
        f = hm.long_features(car, u[m], d["r"][m], lagged(d, "duty", delay)[m], lagged(d, "brake", delay)[m], d["gear"][m])
        w = np.ones(m.sum())
        for _ in range(5):
            c = np.linalg.lstsq(f * w[:, None], d["a_fwd"][m] * w, rcond=None)[0]
            res = f @ c - d["a_fwd"][m]
            w = np.sqrt(np.minimum(1.0, 1.5 / np.maximum(np.abs(res), 1e-9)))
        err = float(np.median(np.abs(res)))
        if best is None or err < best[0]:
            best = (err, delay, c, float(np.sqrt(np.mean(res ** 2))))
    log("  forward acceleration: median error %.2f, rms %.2f m/s^2 (pedal delay %.2f s after the rack model)" % (best[0], best[3], best[1]))
    cap = float(np.percentile(d["a_fwd"][m], 99.7))
    return {"long": [float(v) for v in best[2]], "pedal_delay": best[1], "drive_cap": cap}


SLIP_WEIGHT = [0.0]      # --slip-weight: the largest weight of a rear force row, by how rare its slip angle is (0 = every row counts once)


def slip_weights(alpha, cap):
    """rows at rare (large) slip angles count more: the weight of a row is the square root of the commonest 2-degree bin's count over its own
    bin's count, at most `cap`. Ordinary driving puts nearly every row under 4 degrees; the limit and beyond is where the slides are."""
    if cap <= 0.0:
        return np.ones_like(alpha)
    b = np.floor(np.abs(np.degrees(alpha)) / 2.0).astype(int)
    count = np.bincount(b)
    return np.minimum(np.sqrt(count.max() / count[b]), cap)


def axle_data(d, axle, p, car, stride):
    """rows for one axle: logged motion, load and force, and the model of force over load as a function of the parameters."""
    m = np.nonzero(rows_mask(d) & (d[("fz_f" if axle == "front" else "fz_r")] > 1500.0))[0][::stride]
    u = d["speed"][m] * np.cos(d["beta"][m])
    w = d["speed"][m] * np.sin(d["beta"][m])
    r = d["r"][m]
    a = d["a_fwd"][m]
    fz = d["fz_f" if axle == "front" else "fz_r"][m]
    fy = d["fy_f" if axle == "front" else "fy_r"][m]
    brk = np.minimum(a, 0.0)
    drv = np.maximum(hm.drive_demand(p, car, u, lagged(d, "duty", p["pedal_delay"])[m], d["gear"][m]), 0.0)

    def model(x, cmd):
        tyre = dict(zip(TYRE_KEYS, x[:5]))
        if axle == "rear":
            alpha = -np.arctan((w - hm.LR * r) / u)
            return hm.axle_mu(alpha, fz, tyre, hm.FZ_REF_R) * hm.combined(brk, x[5]) * hm.combined(drv, x[6])
        alpha = np.interp(u, hm.GAIN_V, x[6:]) * cmd - np.arctan((w + hm.LF * r) / u)
        return hm.axle_mu(alpha, fz, tyre, hm.FZ_REF_F) * hm.combined(brk, x[5])

    model.weights = slip_weights(-np.arctan((w - hm.LR * r) / u), SLIP_WEIGHT[0]) if axle == "rear" else None
    return model, fy / fz, m


def fit_axle(d, axle, p, car, log, stride):
    """curve (and for the front the wheel angle per command) from the logged forces; slip angles from the logged motion."""
    model, target, m = axle_data(d, axle, p, car, stride)
    x0 = [10.0, 1.5, 1.5, 0.0, 0.1, 0.03]
    lo = [TYRE_LO[k] for k in TYRE_KEYS] + [0.0]
    hi = [TYRE_HI[k] for k in TYRE_KEYS] + [0.09]
    if axle == "rear":
        x0, lo, hi = x0 + [0.03], lo + [0.0], hi + [0.16]
        x = levmar(lambda x: (model(x, None) - target) * model.weights / 0.1, x0, lo, hi, 40)
        res = model(x, None) - target
        log("  rear axle: B %.1f C %.2f D %.2f E %.2f ks %.2f; force/load rms %.3f (signal std %.3f)" % (*x[:5], np.sqrt(np.mean(res ** 2)), target.std()))
        return {"rear": dict(zip(TYRE_KEYS, [float(v) for v in x[:5]])), "kb_r": float(x[5]), "kd_r": float(x[6])}
    x0 += [0.19, 0.16, 0.12, 0.09, 0.07, 0.06, 0.055]
    lo += [0.03] * 7
    hi += [0.30] * 7
    best = None
    for delay in (0.0, 0.03, 0.06, 0.10, 0.15):
        cmd = lagged(d, "steer", delay)[m]
        x = levmar(lambda x: (model(x, cmd) - target) / 0.15, x0, lo, hi, 40)
        err = float(np.mean(np.minimum(np.abs(model(x, cmd) - target), 0.6) ** 2))
        if best is None or err < best[0]:
            best = (err, delay, x, float(np.sqrt(np.mean((model(x, cmd) - target) ** 2))))
        x0 = list(x)
    _, delay, x, rms = best
    log("  front axle: B %.1f C %.2f D %.2f E %.2f ks %.2f; force/load rms %.3f (signal std %.3f); steering delay %.2f s after the rack model" % (*x[:5], rms, target.std(), delay))
    log("  wheel angle per unit command at %s m/s: %s rad" % (" ".join("%d" % v for v in hm.GAIN_V), " ".join("%.3f" % v for v in x[6:])))
    return {"front": dict(zip(TYRE_KEYS, [float(v) for v in x[:5]])), "kb_f": float(x[5]), "gain": [float(v) for v in x[6:]],
            "steer_delay": delay}


# ---------------------------------------------------------------- windows
class Windows:
    """1.5 s windows of linked rows: the inputs on the model's time grid and the logged motion to compare with."""

    def __init__(self, d, count=None, vmin=15.0, starts=None, causal=False):
        t = d["t"] + d["session"] * 1e5
        n = len(t)
        broken = np.concatenate([[0], np.cumsum(~d["linked"])])
        before = np.searchsorted(t, t - (LEAD * hm.DT + 0.05))
        after = np.searchsorted(t, t + HORIZON * hm.DT)
        if starts is None:
            i = np.arange(n)
            ok = (after < n - 1) & (before >= 0)
            i, b, e = i[ok], before[ok], after[ok]
            ok = (broken[e] - broken[b] == 0) & (d["lap"][i] >= 1) & d["quiet"][i] & d["quiet"][np.minimum(e, n - 1)]
            i, e = i[ok], e[ok]
            slow = np.concatenate([[0], np.cumsum((d["speed"] <= vmin) | (d["gear"] < 1))])
            i = i[slow[e + 1] - slow[i] == 0]
            if count and len(i) > count:
                i = i[(np.arange(count) * len(i) / count).astype(int)]
        else:
            i = np.array(starts, int)
        self.i = i
        self.t0 = t[i]
        grid = self.t0[:, None] + (np.arange(LEAD + HORIZON) - LEAD)[None, :] * hm.DT
        self.cmd, self.duty, self.brake = (hm.rack(np.interp(grid, t, d[k]), hm.RACK[k]) for k in ("steer", "duty", "brake"))
        self.gear = d["gear"][np.clip(np.searchsorted(t, grid, side="right") - 1, 0, n - 1)]
        v, beta, r = d["speed"], d["beta"], d["r"]
        self.v0, self.beta0 = v[i], (d["beta_past"] if causal else beta)[i]      # causal: a start state with no look into the next row
        self.u0, self.w0, self.r0 = v[i] * np.cos(self.beta0), v[i] * np.sin(self.beta0), r[i]
        # the logged motion, rebuilt from speed, yaw rate and sideslip (the logged x and z are whole metres, too coarse)
        step = np.diff(t, prepend=t[0])
        step[step > hlogs.MAX_DT] = 0.0
        psi = np.cumsum(step * 0.5 * (r + np.concatenate([r[:1], r[:-1]])))
        course = psi + beta
        vx, vy = v * np.cos(course), v * np.sin(course)
        xs = np.cumsum(step * 0.5 * (vx + np.concatenate([vx[:1], vx[:-1]])))
        ys = np.cumsum(step * 0.5 * (vy + np.concatenate([vy[:1], vy[:-1]])))
        times = self.t0[:, None] + np.arange(HORIZON + 1)[None, :] * hm.DT
        px = np.interp(times, t, xs) - np.interp(self.t0, t, xs)[:, None]
        py = np.interp(times, t, ys) - np.interp(self.t0, t, ys)[:, None]
        p0 = np.interp(self.t0, t, psi)[:, None]
        self.x = px * np.cos(p0) + py * np.sin(p0)
        self.y = -px * np.sin(p0) + py * np.cos(p0)
        self.r, self.beta, self.v = (np.interp(times, t, q) for q in (r, beta, v))
        # cross-check of the rebuilt distance against the logged whole-metre positions, over each window
        j = np.searchsorted(t, self.t0 + HORIZON * hm.DT)
        chord = np.hypot(d["x"][j] - d["x"][i], d["z"][j] - d["z"][i])
        mine = np.hypot(np.interp(t[j], t, xs) - xs[i], np.interp(t[j], t, ys) - ys[i])
        self.chord_error = float(np.median(np.abs(chord - mine))) if len(i) else float("nan")

    def run(self, p, car):
        return hm.rollout(p, car, self.u0, self.w0, self.r0, self.cmd, self.duty, self.brake, self.gear, LEAD)

    def hold(self):
        """the baseline: speed, yaw rate and sideslip stay as at the start."""
        tt = np.arange(HORIZON + 1)[None, :] * hm.DT
        course = self.beta0[:, None] + self.r0[:, None] * tt
        vx, vy = self.v0[:, None] * np.cos(course), self.v0[:, None] * np.sin(course)
        x = np.cumsum(np.concatenate([np.zeros((len(self.i), 1)), hm.DT * 0.5 * (vx[:, 1:] + vx[:, :-1])], axis=1), axis=1)
        y = np.cumsum(np.concatenate([np.zeros((len(self.i), 1)), hm.DT * 0.5 * (vy[:, 1:] + vy[:, :-1])], axis=1), axis=1)
        one = np.ones_like(x)
        return {"x": x, "y": y, "r": self.r0[:, None] * one, "beta": self.beta0[:, None] * one, "v": self.v0[:, None] * one}


def predicted(out):
    out["v"] = np.hypot(out["u"], out["w"])
    out["beta"] = np.arctan2(out["w"], out["u"])
    return out


def errors(win, pred, at, mask=None):
    k = int(round(at / hm.DT))
    m = np.ones(len(win.i), bool) if mask is None else mask
    pos = np.hypot(pred["x"][m, k] - win.x[m, k], pred["y"][m, k] - win.y[m, k])
    return {"windows": int(m.sum()), "pos_median": float(np.median(pos)), "pos_p95": float(np.percentile(pos, 95)),
            "yaw_median_deg_s": float(np.degrees(np.median(np.abs(pred["r"][m, k] - win.r[m, k])))),
            "yaw_rms_deg_s": float(np.degrees(np.sqrt(np.mean((pred["r"][m, k] - win.r[m, k]) ** 2)))),
            "beta_median_deg": float(np.degrees(np.median(np.abs(pred["beta"][m, k] - win.beta[m, k])))),
            "speed_median": float(np.median(np.abs(pred["v"][m, k] - win.v[m, k])))}


REFINE = (("front", "B"), ("front", "D"), ("front", "E"), ("front", "ks"), ("rear", "B"), ("rear", "C"), ("rear", "D"), ("rear", "E"), ("rear", "ks"),
          ("kb_f",), ("kb_r",), ("kd_r",), ("iz_scale",), ("steer_delay",), ("pedal_delay",)) + tuple(("gain", k) for k in range(7))


def bounds(path):
    if len(path) == 2 and path[0] in ("front", "rear"):
        return TYRE_LO[path[1]], TYRE_HI[path[1]]
    return {"kb_f": (0.0, 0.09), "kb_r": (0.0, 0.09), "kd_r": (0.0, 0.16), "iz_scale": (0.5, 2.0), "steer_delay": (0.0, 0.3), "pedal_delay": (0.0, 0.3),
            "gain": (0.03, 0.30)}[path[0]]


def get(p, path):
    return p[path[0]] if len(path) == 1 else p[path[0]][path[1]]


def put(p, x):
    q = json.loads(json.dumps(p))
    for path, v in zip(REFINE, x):
        if len(path) == 1:
            q[path[0]] = float(v)
        else:
            q[path[0]][path[1]] = float(v)
    return q


def refine(p, d, car, win, iters, log):
    """fit on simulation error and logged force together: the force rows keep the tyre curves where the windows have few slides."""
    marks = [25, 50, 75, 100]
    stride = max(1, int(rows_mask(d).sum() / 8000))
    rear = axle_data(d, "rear", p, car, stride)
    front = axle_data(d, "front", p, car, stride)

    def fun(x):
        out = predicted(win.run(put(p, x), car))
        res = [(out[k][:, marks] - getattr(win, k)[:, marks]) / s for k, s in (("r", 0.045), ("beta", 0.015), ("v", 0.8))]
        res.append((out["y"][:, marks] - win.y[:, marks]) / 0.6)
        q = put(p, x)
        model, target, _ = rear
        res.append((model([q["rear"][k] for k in TYRE_KEYS] + [q["kb_r"], q["kd_r"]], None) - target) * model.weights / 0.1)
        model, target, m = front
        res.append((model([q["front"][k] for k in TYRE_KEYS] + [q["kb_f"]] + q["gain"], lagged(d, "steer", q["steer_delay"])[m]) - target) / 0.1)
        return np.concatenate([v.ravel() for v in res])

    x0 = [get(p, path) for path in REFINE]
    lo, hi = zip(*(bounds(path) for path in REFINE))
    return put(p, levmar(fun, x0, np.array(lo), np.array(hi), iters, log))


# ---------------------------------------------------------------- slides
def slide_onsets(d, vmin=20.0):
    """start rows for slides: 0.3 s before the sideslip leaves the calm range (under 6 degrees for at least 1.5 s) on its way past 10."""
    t = d["t"] + d["session"] * 1e5
    slip = np.abs(np.degrees(d["beta"]))
    out, calm_from, left = [], None, None
    for i in range(len(t)):
        if slip[i] <= 6.0:
            if calm_from is None:
                calm_from = t[i]
            left = None
            continue
        if calm_from is not None:      # leaving the calm range
            left = i if t[i] - calm_from >= 1.5 else None
            calm_from = None
        if left is not None and slip[i] > 10.0 and d["speed"][i] > vmin:
            j = np.searchsorted(t, t[left] - 0.3)
            b = np.searchsorted(t, t[j] - 0.55)
            e = np.searchsorted(t, t[j] + HORIZON * hm.DT)
            if e < len(t) and np.all(d["linked"][b:e]) and np.all(d["gear"][j:e] >= 1) and np.all(d["speed"][j:e] > 12.0):
                out.append(j)
            left = None
    return out


def well_inside(d, starts, track, margin=1.0):
    """for each onset: did the car's centre stay more than `margin` m inside both boundary lines from about 1.4 s before to 0.5 s after
    the start row? Elsewhere a slide may come from the surface (kerb, grass, gravel), which the model does not know."""
    bd = limits.Boundaries(track.main)
    out = []
    for j in starts:
        worst = max(max(bd.beyond(track.nearest(track.main, d["x"][i], d["z"][i]), d["x"][i], d["z"][i]))
                    for i in range(max(j - 12, 0), min(j + 5, len(d["t"]))))
        out.append(worst < -margin)
    return np.array(out)


def slide_report(d, p, car, track=None):
    starts = slide_onsets(d)
    if not starts:
        return {"slides": 0}
    win = Windows(d, starts=starts)
    out = predicted(win.run(p, car))
    slip = np.degrees(np.abs(win.beta))
    runaway = np.argmax(slip > 10.0, axis=1)      # first step past 10 degrees in the log
    has = slip.max(axis=1) > 10.0
    peak = np.radians(np.linspace(1, 20, 400))
    rear_peak = peak[np.argmax(hm.axle_mu(peak, hm.FZ_REF_R, p["rear"], hm.FZ_REF_R))]
    past = np.abs(out["alpha_r"]) > rear_peak
    first = np.where(past.any(axis=1), np.argmax(past, axis=1), 10 ** 6)
    saturates = has & (first <= runaway + 10)      # no later than 0.1 s after the log passes 10 degrees
    k = int(round(1.0 / hm.DT))
    base = win.hold()
    split = {}
    if track is not None:
        inside = well_inside(d, starts, track)
        for name, m in (("well inside the lines", has & inside), ("at or beyond a line", has & ~inside)):
            split[name] = {"slides": int(m.sum()), "model_rear_saturates_in_time": int(saturates[m].sum())}
    return {"split": split, "slides": int(has.sum()), "rear_peak_slip_deg": float(np.degrees(rear_peak)), "logged_peak_beta_median": float(np.median(slip[has, :k + 1].max(axis=1))),
            "model_peak_beta_median": float(np.median(np.degrees(np.abs(out["beta"][has, :k + 1])).max(axis=1))),
            "model_over_8_deg": int((np.degrees(np.abs(out["beta"][has])).max(axis=1) > 8.0).sum()), "model_rear_saturates_in_time": int(saturates.sum()),
            "model@0.5": errors(win, out, 0.5, has), "hold@0.5": errors(win, base, 0.5, has),
            "model@1.0": errors(win, out, 1.0, has), "hold@1.0": errors(win, base, 1.0, has)}


def false_alarm(d, win, p, car):
    out = predicted(win.run(p, car))
    calm = np.degrees(np.abs(win.beta)).max(axis=1) < 6.0
    return {"calm_windows": int(calm.sum()), "model_over_10_deg": int((np.degrees(np.abs(out["beta"][calm])).max(axis=1) > 10.0).sum()) if calm.any() else 0}


def evaluate(d, slides, p, car, count, log, track=None):
    win = Windows(d, count=count)
    out = predicted(win.run(p, car))
    base = win.hold()
    groups = {"all": None, "cornering (yaw over 12 deg/s)": np.abs(win.r0) > 0.2,
              "near the limit (sideslip over 4 deg)": np.degrees(np.abs(win.beta)).max(axis=1) > 4.0,
              "braking": win.brake[:, LEAD:].mean(axis=1) > 0.2}
    report = {"windows": len(win.i), "distance_check_m": win.chord_error, "groups": {}}
    log("  rebuilt distance against the logged whole-metre positions, median difference over 1 s: %.2f m" % win.chord_error)
    log("  %-38s %5s  %-26s %-26s" % ("held-out windows", "ahead", "model: pos med/p95, yaw, beta", "hold: pos med/p95, yaw, beta"))
    for name, mask in groups.items():
        for at in (0.5, 1.0, 1.5):
            a, b = errors(win, out, at, mask), errors(win, base, at, mask)
            report["groups"]["%s @%.1f" % (name, at)] = {"model": a, "hold": b}
            log("  %-38s %4.1fs  %5.2f /%6.2f m %5.2f %5.2f    %5.2f /%6.2f m %5.2f %5.2f   (n=%d)" % (
                name, at, a["pos_median"], a["pos_p95"], a["yaw_median_deg_s"], a["beta_median_deg"],
                b["pos_median"], b["pos_p95"], b["yaw_median_deg_s"], b["beta_median_deg"], a["windows"]))
    early = Windows(d, count=count, causal=True)
    report["causal_start@1.0"] = errors(early, predicted(early.run(p, car)), 1.0)
    log("  start state without the next row, 1.0 s: pos %(pos_median).2f / %(pos_p95).2f m, yaw %(yaw_median_deg_s).2f deg/s (rms %(yaw_rms_deg_s).2f), sideslip %(beta_median_deg).2f deg" % report["causal_start@1.0"])
    log("  yaw-rate rms at 1.0 s: model %.2f, hold %.2f deg/s" % (report["groups"]["all @1.0"]["model"]["yaw_rms_deg_s"], report["groups"]["all @1.0"]["hold"]["yaw_rms_deg_s"]))
    report["slides"] = slide_report(slides, p, car, track)
    report["false_alarm"] = false_alarm(d, win, p, car)
    q = report["slides"]
    if q["slides"]:
        log("  recorded slide onsets (dates not fitted): %d; logged peak sideslip within 1 s median %.1f deg, model %.1f; model passes 8 deg in %d; rear past its peak (%.1f deg) in time in %d" % (
            q["slides"], q["logged_peak_beta_median"], q["model_peak_beta_median"], q["model_over_8_deg"], q["rear_peak_slip_deg"], q["model_rear_saturates_in_time"]))
        for name, part in q["split"].items():
            log("    begun %s: rear in time in %d of %d" % (name, part["model_rear_saturates_in_time"], part["slides"]))
        for at in ("0.5", "1.0"):
            a, b = q["model@" + at], q["hold@" + at]
            log("    %s s after the start (0.3 s before leaving 6 deg): model pos %.2f m, yaw %.1f deg/s, sideslip %.1f deg; hold pos %.2f m, yaw %.1f, sideslip %.1f" % (
                at, a["pos_median"], a["yaw_median_deg_s"], a["beta_median_deg"], b["pos_median"], b["yaw_median_deg_s"], b["beta_median_deg"]))
    log("  calm windows where the model slides anyway: %(model_over_10_deg)d of %(calm_windows)d" % report["false_alarm"])
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", choices=tuple(MODES), default="normal")
    ap.add_argument("--runs", default=str(HERE / "gtr2_ui" / "runs"))
    ap.add_argument("--car", default="gt/maserati_mc12")
    ap.add_argument("--train", nargs="+", default=list(TRAIN_DATES), help="log dates to fit on (YYYYMMDD)")
    ap.add_argument("--test", nargs="+", default=list(TEST_DATES), help="log dates to test on; none may be a fit date")
    ap.add_argument("--slides", nargs="+", default=list(SLIDE_DATES), help="log dates whose slide onsets are replayed; none may be a fit date")
    ap.add_argument("--out", default=str(HERE / "gtr2_driving" / "learned" / "4imol_gt_maserati_mc12.horizon_model.json"))
    ap.add_argument("--report", help="write the test results as JSON")
    ap.add_argument("--slip-weight", type=float, default=0.0, help="rear force rows at rare slip angles count up to this many times more (0 = off, the step 1 behaviour)")
    ap.add_argument("--aiw", default=str(trackmap.ROOT / "GameData/Locations/Imola/4Imol.AIW"), help="track file for the boundary lines in the slide split")
    args = ap.parse_args()
    if set(args.train) & (set(args.test) | set(args.slides)):
        raise SystemExit("a date is both fitted on and tested on")
    SLIP_WEIGHT[0] = args.slip_weight
    n_train, n_test, n_slide, n_win, n_iter = MODES[args.mode]
    t0 = time.time()
    log = lambda s: print(s, flush=True)
    car = cargears.load(args.car)
    track = trackmap.Track(args.aiw) if Path(args.aiw).is_file() else None
    if track is None:
        log("track file not found: recorded slides are not split by road position")
    train, k1 = hlogs.load(hlogs.select(args.runs, args.train, n_train))
    test, k2 = hlogs.load(hlogs.select(args.runs, args.test, n_test))
    slides, _ = hlogs.load(hlogs.select(args.runs, args.slides, n_slide, min_bytes=40_000), hlogs.MOTION)      # a session that spun is often short
    log("mode %s: fit on %d logs (%d rows) of %s; test on %d logs (%d rows) of %s" % (args.mode, k1, len(train["t"]), " ".join(args.train), k2, len(test["t"]), " ".join(args.test)))
    p = {"iz_scale": 1.0}
    p.update(fit_loads(train))
    log("  axle load: front %.0f + %.3f v^2 %+.0f a (rms %.0f N); rear %.0f + %.3f v^2 %+.0f a (rms %.0f N)" % (*p["load_f"], p["load_f_rms"], *p["load_r"], p["load_r_rms"]))
    p.update(fit_long(train, car, log))
    stride = max(1, int(rows_mask(train).sum() / 40000))
    p.update(fit_axle(train, "rear", p, car, log, stride))
    p.update(fit_axle(train, "front", p, car, log, stride))
    fit_win = Windows(train, count=n_win)
    log("test of the direct fit (%.0f s so far)" % (time.time() - t0))
    direct = evaluate(test, slides, p, car, n_win * 2, log, track)
    log("refining on %d simulated windows of the fit logs" % len(fit_win.i))
    p2 = refine(p, train, car, fit_win, n_iter, log)
    log("test after refinement (%.0f s so far)" % (time.time() - t0))
    refined = evaluate(test, slides, p2, car, n_win * 2, log, track)
    for key in ("front", "rear"):
        log("  %s curve: %s" % (key, {k: round(v, 3) for k, v in p2[key].items()}))
    log("  wheel angle per command: %s; delays after the rack models: steering %.2f s, pedals %.2f s; yaw inertia x %.2f; combined kb_f %.3f kb_r %.3f kd_r %.3f" % (
        [round(v, 3) for v in p2["gain"]], p2["steer_delay"], p2["pedal_delay"], p2["iz_scale"], p2["kb_f"], p2["kb_r"], p2["kd_r"]))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    p2["fitted_on"] = {"mode": args.mode, "train": args.train, "logs": k1, "car": args.car}
    out.write_text(json.dumps(p2, indent=1))
    if args.report:
        Path(args.report).write_text(json.dumps({"mode": args.mode, "direct": direct, "refined": refined, "params": p2}, indent=1))
    g = refined["groups"]["all @1.0"]
    q = refined["slides"]
    gates = (("position 1.0 s ahead, median under 1.0 m", g["model"]["pos_median"] < 1.0),
             ("yaw rate and sideslip at least twice as good as holding", g["model"]["yaw_median_deg_s"] * 2 <= g["hold"]["yaw_median_deg_s"] and g["model"]["beta_median_deg"] * 2 <= g["hold"]["beta_median_deg"]),
             ("rear saturates in time on most recorded slides", q["slides"] > 0 and q["model_rear_saturates_in_time"] * 2 > q["slides"]))
    for name, ok in gates:
        log("  gate %-62s %s" % (name, "PASS" if ok else "FAIL"))
    log("model written to %s; mode %s ran %.0f s; skipped: %s" % (out.name, args.mode, time.time() - t0, "other layouts and cars, out laps, windows below 15 m/s"))


if __name__ == "__main__":
    main()
