r"""Predictive controller of the `horizon` model (step 5 of docs/third-model-plan.md): sampled sequences of steering and pedal, rolled out
through the input model and the fitted car model, scored, the best taken, the first action applied, then solved again from the new state.
Offline only so far: `plant.py` and `gtr2-controller-check.py` close the loop against the same model with disturbed grip and delay.

The method is the cross-entropy method with a warm start: a mean sequence on a few knots over the horizon, candidates drawn around it,
the best few set the next mean, two rounds per solve, the mean shifted by one control period for the next solve. Each candidate is
rolled out under several grip scales at once (`grips`); its cost is a blend of the mean and the worst of them, so a line that only works
at the model's nominal grip is not chosen where it would leave the corridor with a little less. The planned speed profile
(`planner.py`) is the speed reference and the terminal guide: the controller may not exceed it, may fall below it at a lower price, and
leaves it where the corridor or the slip cost says so.

Track frame: X to the right, Y ahead (north), heading psi clockwise from Y, like the model's yaw (positive turning right).
Actions: steering goal in -1..1 (full lock), pedal goal in -1..1 (positive throttle duty, negative brake). Needs numpy.
"""
import numpy as np

import cargears
from . import model as hm
from . import planner
from . import rollout_nb


def wrap(a):
    return (a + np.pi) % (2.0 * np.pi) - np.pi


class Path:
    """a closed path sampled at equal distance: position, heading, curvature, planned speed, half width of the corridor."""
    def __init__(self, s, x_game, z_game, kappa, v_plan, half_width=4.0, room_l=None, room_r=None, judge_l=None, judge_r=None):
        self.ds = float(s[1] - s[0])
        self.n = len(s)
        self.length = self.ds * self.n
        self.s = np.asarray(s, float)
        self.X, self.Y = -np.asarray(x_game, float), -np.asarray(z_game, float)      # game x is the car's left, z points backwards
        hx = np.roll(self.X, -1) - self.X
        hy = np.roll(self.Y, -1) - self.Y
        self.psi = np.arctan2(hx, hy)
        self.kappa = np.asarray(kappa, float)
        self.v_plan = np.asarray(v_plan, float)
        self.half_width = float(half_width)
        # the room from each point to the track's left and right boundary line (positive inside), else the same half width everywhere
        # the track's own boundary lines, for judging a run (the controller's room may end earlier, at a structure inside the road)
        self.raw_l = np.full(self.n, np.inf) if judge_l is None else np.asarray(judge_l, float)
        self.raw_r = np.full(self.n, np.inf) if judge_r is None else np.asarray(judge_r, float)
        # and never more than the half width from the guide path, where the track is wider
        self.room_l = np.full(self.n, self.half_width) if room_l is None else np.minimum(np.asarray(room_l, float), self.half_width)
        self.room_r = np.full(self.n, self.half_width) if room_r is None else np.minimum(np.asarray(room_r, float), self.half_width)

    def nearest(self, X, Y):
        return int(np.argmin((self.X - X) ** 2 + (self.Y - Y) ** 2))

    def locate(self, X, Y, idx):
        """follow the car along the path from index `idx` (unwrapped integer, one per car) -> idx, n (right of the path, m), heading error,
        distance along the path (unwrapped, m)."""
        cand = idx[:, None] + np.arange(-2, 5)
        ci = cand % self.n
        dx = X[:, None] - self.X[ci]
        dy = Y[:, None] - self.Y[ci]
        best = np.argmin(dx * dx + dy * dy, axis=1)
        rows = np.arange(len(idx))
        idx = cand[rows, best]
        ps = self.psi[idx % self.n]
        ddx, ddy = dx[rows, best], dy[rows, best]
        n = ddx * np.cos(ps) - ddy * np.sin(ps)
        along = ddx * np.sin(ps) + ddy * np.cos(ps)
        return idx, n, ps, idx * self.ds + along

    def v_at(self, s):
        return np.interp(np.asarray(s) % self.length, self.s, self.v_plan, period=self.length)


def gear_table(car, vmax=100.0, step=0.5, cap=0.95, first_max=8.0):
    """the gear at each speed (index = speed / step) the driver's own rule picks (`cargears.best_gear`, the --gear-opt rule of gtr2-drive-lap.py):
    the gear with the most wheel thrust that stays under `cap` of the rev limit, and first gear only below `first_max` m/s. (The lowest gear
    under the rev limit gave first gear up to 28 m/s and a plant that accelerated out of the hairpins twice as hard as the game does.)"""
    v = np.arange(0.0, vmax + step, step)
    gear = np.full(v.shape, len(car["gears"]), dtype=int)
    for i, speed in enumerate(v):
        best, best_f = len(car["gears"]), -1.0
        for g in range(1, len(car["gears"]) + 1):
            if g == 1 and speed > first_max:
                continue
            rpm = speed / hm.RADIUS * car["gears"][g - 1] * 9.5493
            if rpm > cap * car["limit"] and g < len(car["gears"]):
                continue
            f = cargears.torque(car, rpm) * car["gears"][g - 1]
            if f > best_f:
                best, best_f = g, f
        gear[i] = best
    return gear


class Controller:
    def __init__(self, p, car, path, k=96, elite=24, dt=0.06, horizon=1.5, knots=6, period=0.04, grips=(0.75, 0.6), sigma=(0.1, 0.25),
                 iterations=1, seed=1, extra_delay=0.0, use_numba=True, hold_pedal=False, predict_pedal=False, anchor_pedal=False, anchor_shift=0.15, anchor_sigma=0.1, **weights):
        self.p, self.car, self.path = p, car, path
        self.k, self.elite, self.dt, self.knots, self.period, self.iterations = k, elite, dt, knots, period, iterations
        self.steps = int(round(horizon / dt))
        self.horizon = self.steps * dt
        self.grips = np.asarray(grips, float)
        self.sigma = np.asarray(sigma, float)
        self.wide = float(weights.pop("wide", 3.0))
        self.rng = np.random.default_rng(seed)
        self.gears = gear_table(car)
        # linear interpolation of the knots onto the step grid
        t = (np.arange(self.steps) + 1) * dt
        kt = np.linspace(0.0, self.horizon, knots)
        self.interp = np.stack([np.interp(t, kt, np.eye(knots)[j]) for j in range(knots)], axis=1)      # steps x knots
        self.w = dict(corridor=60.0, line=0.3, heading=0.6, yaw=0.0, slip=30000.0, over=1.0, under=0.25, rate=1.0, blend=0.5, margin=0.9,
                      slip_cap=np.radians(5.0), terminal=2.0)
        self.w.update(weights)
        self.nd_s = int(round((p["steer_delay"] + extra_delay) / dt))
        self.nd_p = int(round((p["pedal_delay"] + extra_delay) / dt))
        self.mean = np.zeros((2, knots))
        self.mean[1] = 0.4
        self.idx = None
        self.solve_ms = []
        self.plan = None
        self.hold_pedal = hold_pedal      # steering only: plan with the driver's current pedal held over the horizon, not with a pedal of its own
        self.predict_pedal = predict_pedal      # steering only: plan with the pedal the driver is expected to use (`_expected_pedal`)
        self.pedal_mem = None                   # (pedal, speed) the car last had in each 2 m of the lap, this session only, in memory
        self._mem_bin = None
        self.anchor_pedal, self.anchor_shift, self.anchor_sigma = anchor_pedal, anchor_shift, anchor_sigma      # pedals too: search around the remembered pedal
        self.mem_record = True                  # the worker stops the recording when the controller takes over, so the reference cannot creep lap by lap
        self.use_numba = bool(rollout_nb.AVAILABLE and use_numba)
        self._tables()

    # --- one prediction ------------------------------------------------------------------------------------------------------------
    def _params(self, g):
        q = dict(self.p)
        q["front"] = dict(self.p["front"], D=self.p["front"]["D"] * g)
        q["rear"] = dict(self.p["rear"], D=self.p["rear"]["D"] * g)
        return q

    def _reference_cost(self, st, steer_k, pedal_k, g, idx0):
        """the plain version of `_rollout_cost` (the model's own functions, step by step): slow, kept to check the fast one against."""
        n, T, dt, w = len(steer_k), self.steps, self.dt, self.w
        q = self._params(g)
        sg = steer_k @ self.interp.T
        pg = pedal_k @ self.interp.T
        cmd = hm.rack(sg, hm.RACK["steer"], dt, np.full(n, st["rack"][0]), np.full(n, st["rack"][1]))
        duty = hm.rack(np.clip(pg, 0.0, 1.0), hm.RACK["duty"], dt, np.full(n, st["rack"][2]), np.full(n, st["rack"][3]))
        brake = hm.rack(np.clip(-pg, 0.0, 1.0), hm.RACK["brake"], dt, np.full(n, st["rack"][4]), np.full(n, st["rack"][5]))
        if self.nd_s:
            cmd = np.concatenate([np.repeat(cmd[:, :1], self.nd_s, 1), cmd], 1)[:, :T]
        if self.nd_p:
            duty = np.concatenate([np.repeat(duty[:, :1], self.nd_p, 1), duty], 1)[:, :T]
            brake = np.concatenate([np.repeat(brake[:, :1], self.nd_p, 1), brake], 1)[:, :T]
        u, ww, r = np.full(n, st["u"]), np.full(n, st["w"]), np.full(n, st["r"])
        X, Y, psi = np.full(n, st["X"]), np.full(n, st["Y"]), np.full(n, st["psi"])
        idx = np.full(n, idx0)
        cost = np.zeros(n)
        prev_s, prev_p = np.full(n, st["steer_goal"]), np.full(n, st["pedal_goal"])
        for i in range(T):
            gear = self.gears[np.minimum((u * 2.0).astype(int), len(self.gears) - 1)]
            u, ww, r, af, ar = hm.step(q, self.car, u, ww, r, cmd[:, i], duty[:, i], brake[:, i], gear, dt)
            X = X + dt * (u * np.sin(psi) + ww * np.cos(psi))
            Y = Y + dt * (u * np.cos(psi) - ww * np.sin(psi))
            psi = psi + dt * r
            idx, off, ps, s = self.path.locate(X, Y, idx)
            vref = self.path.v_at(s)
            ic = idx % self.path.n
            viol = np.maximum(off - (self.path.room_r[ic] - w["margin"]), 0.0) + np.maximum(-off - (self.path.room_l[ic] - w["margin"]), 0.0)
            slip = np.maximum(np.maximum(np.abs(ar), np.abs(af)) - w["slip_cap"], 0.0)
            c = (w["corridor"] * viol ** 2 + w["line"] * off ** 2 + w["heading"] * wrap(psi - ps) ** 2 + w["yaw"] * (r - u * self.path.kappa[idx % self.path.n]) ** 2 + w["slip"] * slip ** 2
                 + w["over"] * np.maximum(u - vref, 0.0) ** 2 + w["under"] * np.maximum(vref - u, 0.0) ** 2)
            if i == T - 1:
                c = c + w["terminal"] * T * (w["over"] * np.maximum(u - vref, 0.0) ** 2 + w["under"] * np.maximum(vref - u, 0.0) ** 2)
            cost += c * dt
        # input activity over the knots
        act = np.diff(np.concatenate([np.stack([prev_s, prev_p], 1)[:, :, None], np.stack([steer_k, pedal_k], 1)], 2), axis=2)
        cost += w["rate"] * np.sum(act ** 2, axis=(1, 2))
        return cost

    # --- the fast prediction: the same model with the speed-only parts tabulated and the path lookup done once for the whole rollout ----
    def _tables(self, step=0.25, vmax=100.0):
        p, car = self.p, self.car
        v = np.arange(0.0, vmax + step, step)
        gear = gear_table(car, vmax, step)
        push, ratio = hm.thrust(car, v, gear)
        c = p["long"]
        u2 = v * v / 1000.0
        self.tab_step = step
        self.tab = np.stack([c[0] + c[1] * u2 + c[3] * ratio,            # forward acceleration at zero pedals
                             c[2] * push - c[3] * ratio,                 # per unit of throttle duty
                             c[4] + c[5] * u2,                           # per unit of brake
                             c[2] * push,                                # engine demand per unit of duty
                             p["load_f"][0] + p["load_f"][1] * v * v,    # front load before the pitch term
                             p["load_r"][0] + p["load_r"][1] * v * v,
                             np.interp(v, hm.GAIN_V, p["gain"])])        # road-wheel angle per unit of steering
        self.c6 = c[6] / 100.0

    def _racks(self, steer_g, duty_g, brake_g, st):
        """the three input racks for every candidate in one loop: goals (candidates x steps) -> positions."""
        k, steps = steer_g.shape
        specs = [hm.RACK["steer"], hm.RACK["duty"], hm.RACK["brake"]]
        col = lambda j: np.repeat(np.array([sp[j] for sp in specs]), k)
        vmax, inertia, friction, stiction, wn, lo, hi = (col(j) for j in range(7))
        wn = wn / np.sqrt(inertia)
        if self.use_numba:
            out = np.empty((3 * k, steps))
            rollout_nb.racks_loop(np.concatenate([steer_g, duty_g, brake_g]), np.repeat(np.array([st["rack"][0], st["rack"][2], st["rack"][4]]), k),
                                  np.repeat(np.array([st["rack"][1], st["rack"][3], st["rack"][5]]), k), vmax, friction, stiction, wn * wn, 2.0 * 0.9 * wn, lo, hi, self.dt, out)
            return out[:k], out[k:2 * k], out[2 * k:]
        goal = np.clip(np.concatenate([steer_g, duty_g, brake_g]), lo[:, None], hi[:, None])
        x = np.repeat(np.array([st["rack"][0], st["rack"][2], st["rack"][4]]), k)
        v = np.repeat(np.array([st["rack"][1], st["rack"][3], st["rack"][5]]), k)
        out = np.empty_like(goal)
        w2, w9 = wn * wn, 2.0 * 0.9 * wn
        for i in range(steps):
            drive = w2 * (goal[:, i] - x) - w9 * v
            stuck = (np.abs(v) < 1e-4) & (np.abs(drive) <= stiction)
            vn = v + drive * self.dt
            vn = np.sign(vn) * np.maximum(np.abs(vn) - friction * self.dt, 0.0)
            vn = np.clip(vn, -vmax, vmax)
            v = np.where(stuck, 0.0, vn)
            x = np.clip(x + v * self.dt, lo, hi)
            v = np.where((x <= lo) | (x >= hi), 0.0, v)
            out[:, i] = x
        return out[:k], out[k:2 * k], out[2 * k:]

    def _rollout_cost(self, st, steer_k, pedal_k, g, idx0):
        """cost of every candidate (rows of steer_k, pedal_k: candidates x knots) under the grip scales `g` (array, one per row)."""
        n, T, dt, w, p = len(steer_k), self.steps, self.dt, self.w, self.p
        # the inputs do not depend on the grip: solve the racks once per candidate, then repeat for each scale
        ns = len(self.grips)
        k = n // ns
        sg = steer_k[:k] @ self.interp.T
        pg = pedal_k[:k] @ self.interp.T
        cmd, duty, brake = self._racks(sg, np.clip(pg, 0.0, 1.0), np.clip(-pg, 0.0, 1.0), st)
        if self.nd_s:
            cmd = np.concatenate([np.repeat(cmd[:, :1], self.nd_s, 1), cmd], 1)[:, :T]
        if self.nd_p:
            duty = np.concatenate([np.repeat(duty[:, :1], self.nd_p, 1), duty], 1)[:, :T]
            brake = np.concatenate([np.repeat(brake[:, :1], self.nd_p, 1), brake], 1)[:, :T]
        cmd, duty, brake = (np.tile(a, (ns, 1)).T.copy() for a in (cmd, duty, brake))          # steps x rows
        if self.use_numba:
            gf, gr = p["front"], p["rear"]
            rec = np.empty((T, 8, n))
            ones = np.ones(n)
            rollout_nb.step_loop(cmd, duty, brake, self.tab, 1.0 / self.tab_step, self.tab.shape[1] - 1,
                                 gf["D"] * g * (1.0 + gf["ks"]) * ones, gf["D"] * g * gf["ks"] / hm.FZ_REF_F * ones,
                                 gr["D"] * g * (1.0 + gr["ks"]) * ones, gr["D"] * g * gr["ks"] / hm.FZ_REF_R * ones,
                                 np.full(n, st["u"]), np.full(n, st["w"]), np.full(n, st["r"]), np.full(n, st["X"]), np.full(n, st["Y"]), np.full(n, st["psi"]),
                                 dt, self.c6, p["drive_cap"], hm.U_MIN, hm.LF, hm.LR, hm.MASS, 1.0 / (hm.IZ * p["iz_scale"]),
                                 gf["B"], gf["C"], gf["E"], gr["B"], gr["C"], gr["E"], p["load_f"][2], p["load_r"][2], p["kb_f"], p["kb_r"], p["kd_r"], rec)
        else:
            gf, gr = p["front"], p["rear"]
            kf1, kf2 = gf["D"] * g * (1.0 + gf["ks"]), gf["D"] * g * gf["ks"] / hm.FZ_REF_F
            kr1, kr2 = gr["D"] * g * (1.0 + gr["ks"]), gr["D"] * g * gr["ks"] / hm.FZ_REF_R
            bf, cf, ef = gf["B"], gf["C"], gf["E"]
            br, cr, er = gr["B"], gr["C"], gr["E"]
            zf2, zr2 = p["load_f"][2], p["load_r"][2]
            kbf, kbr, kdr = p["kb_f"], p["kb_r"], p["kd_r"]
            cap, c6 = p["drive_cap"], self.c6
            inv_iz = 1.0 / (hm.IZ * p["iz_scale"])
            tab, ts, top = self.tab, 1.0 / self.tab_step, self.tab.shape[1] - 1
            u, ww, r = np.full(n, st["u"]), np.full(n, st["w"]), np.full(n, st["r"])
            X, Y, psi = np.full(n, st["X"]), np.full(n, st["Y"]), np.full(n, st["psi"])
            rec = np.empty((T, 8, n))
            for i in range(T):
                sin_psi, cos_psi = np.sin(psi), np.cos(psi)
                t = tab[:, np.minimum((u * ts).astype(int), top)]
                a = np.minimum(np.maximum(t[0] + duty[i] * t[1] + brake[i] * t[2] + c6 * (r * u) ** 2, -22.0), cap)
                us = np.maximum(u, hm.U_MIN)
                alpha_f = cmd[i] * t[6] - np.arctan((ww + hm.LF * r) / us)
                alpha_r = -np.arctan((ww - hm.LR * r) / us)
                fz_f = np.maximum(t[4] + zf2 * a, 800.0)
                fz_r = np.maximum(t[5] + zr2 * a, 800.0)
                ap = np.minimum(a, 0.0)
                xf = bf * alpha_f
                xr = br * alpha_r
                sf = np.sin(cf * np.arctan(xf - ef * (xf - np.arctan(xf))))
                sr = np.sin(cr * np.arctan(xr - er * (xr - np.arctan(xr))))
                dem = duty[i] * t[3]
                fy_f = fz_f * (kf1 - kf2 * fz_f) * sf * np.sqrt(np.maximum(1.0 - (kbf * ap) ** 2, 0.15))
                fy_r = (fz_r * (kr1 - kr2 * fz_r) * sr * np.sqrt(np.maximum(1.0 - (kbr * ap) ** 2, 0.15))
                        * np.sqrt(np.maximum(1.0 - (kdr * dem) ** 2, 0.15)))
                du = a + r * ww
                dw = (fy_f + fy_r) / hm.MASS - r * u
                dr = (hm.LF * fy_f - hm.LR * fy_r) * inv_iz
                u = np.maximum(u + dt * du, 1.0)
                ww = np.minimum(np.maximum(ww + dt * dw, -60.0), 60.0)
                r = np.minimum(np.maximum(r + dt * dr, -6.0), 6.0)
                X = X + dt * (u * sin_psi + ww * cos_psi)
                Y = Y + dt * (u * cos_psi - ww * sin_psi)
                psi = psi + dt * r
                rec[i] = (X, Y, psi, u, r, alpha_f, alpha_r, ww)
        self._rec = rec
        # the path lookups and the costs for every step at once; the car is looked for around where its arc length says it is
        path = self.path
        if self.use_numba:
            cost = np.empty(n)
            rollout_nb.path_cost(rec, float(idx0), dt, path.ds, path.length, path.n, path.X, path.Y, path.psi, path.kappa, path.s, path.v_plan, path.room_l, path.room_r,
                                 w["corridor"], w["line"], w["heading"], w["yaw"], w["slip"], w["over"], w["under"], w["margin"], w["slip_cap"], w["terminal"], cost)
        else:
            X, Y, psi, u, r, af, ar, _ = (rec[:, j].T for j in range(8))             # rows x steps
            arc = idx0 * path.ds + np.cumsum(u * dt, axis=1)
            near = np.rint(arc / path.ds).astype(int)[..., None] + np.arange(-4, 5)
            ci = near % path.n
            dx, dy = X[..., None] - path.X[ci], Y[..., None] - path.Y[ci]
            best = np.argmin(dx * dx + dy * dy, axis=2)[..., None]
            ix = np.take_along_axis(ci, best, 2)[..., 0]
            ddx, ddy = np.take_along_axis(dx, best, 2)[..., 0], np.take_along_axis(dy, best, 2)[..., 0]
            ps = path.psi[ix]
            off = ddx * np.cos(ps) - ddy * np.sin(ps)
            s_path = np.take_along_axis(near, best, 2)[..., 0] * path.ds + ddx * np.sin(ps) + ddy * np.cos(ps)
            vref = path.v_at(s_path)
            viol = np.maximum(off - (path.room_r[ix] - w["margin"]), 0.0) + np.maximum(-off - (path.room_l[ix] - w["margin"]), 0.0)
            slip = np.maximum(np.maximum(np.abs(ar), np.abs(af)) - w["slip_cap"], 0.0)
            speed = w["over"] * np.maximum(u - vref, 0.0) ** 2 + w["under"] * np.maximum(vref - u, 0.0) ** 2
            c = (w["corridor"] * viol ** 2 + w["line"] * off ** 2 + w["heading"] * wrap(psi - ps) ** 2
                 + w["yaw"] * (r - u * path.kappa[ix]) ** 2 + w["slip"] * slip ** 2 + speed)
            c[:, -1] += w["terminal"] * T * speed[:, -1]
            cost = c.sum(1) * dt
        prev = np.stack([np.full(n, st["steer_goal"]), np.full(n, st["pedal_goal"])], 1)[:, :, None]
        act = np.diff(np.concatenate([prev, np.stack([steer_k, pedal_k], 1)], 2), axis=2)
        return cost + w["rate"] * np.sum(act ** 2, axis=(1, 2))

    def predict(self, st):
        """the plan the last solve left (`self.plan`), rolled out once at the model's own grip: rows of (X, Y, psi, u, r, front slip, rear slip, sideways speed) per prediction step, for logging."""
        saved, self.grips = self.grips, np.array([1.0])
        try:
            self._rollout_cost(st, self.plan[0][None], self.plan[1][None], np.array([1.0]), self.idx)
        finally:
            self.grips = saved
        return self._rec[:, :, 0]

    def _score(self, st, steer_k, pedal_k, idx0):
        """candidates x scenarios -> blended cost per candidate."""
        k, s = len(steer_k), len(self.grips)
        g = np.repeat(self.grips, k)
        j = self._rollout_cost(st, np.tile(steer_k, (s, 1)), np.tile(pedal_k, (s, 1)), g, idx0).reshape(s, k)
        b = self.w["blend"]
        return (1.0 - b) * j.mean(0) + b * j.max(0)

    # --- the driver's braking, foreseen -------------------------------------------------------------------------------------------
    def _expected_pedal(self, s, u, pedal, fade=0.4):
        """the pedal the driver is expected to hold at each knot: what was done at that place on the last pass (a lap ago), plus the present difference
        from it fading over `fade` s; the place is reached at the remembered speed. Records the present pedal and speed. Nothing remembered: held."""
        size, n = 2.0, int(np.ceil(self.path.length / 2.0))
        if self.pedal_mem is None:
            self.pedal_mem = np.full((2, n), np.nan)
        here = int(s % self.path.length / size) % n
        mp, mv = self.pedal_mem[0], self.pedal_mem[1]
        dt, steps = 0.02, int(round(self.horizon / 0.02))
        base = mp[here] if np.isfinite(mp[here]) else pedal
        out, pos = np.empty(steps + 1), float(s)
        for i in range(steps + 1):
            b = int(pos % self.path.length / size) % n
            out[i] = mp[b] + (pedal - base) * np.exp(-i * dt / fade) if np.isfinite(mp[b]) else pedal
            pos += dt * max(mv[b] if np.isfinite(mv[b]) else u, 3.0)
        out[0] = pedal
        self._fine = out if np.isfinite(mp[here]) else None      # 0.02 s steps; None: nothing remembered here
        if not getattr(self, "mem_record", True):
            self._mem_bin = here
            return np.clip(np.interp(np.linspace(0.0, self.horizon, self.knots), np.arange(steps + 1) * dt, out), -1.0, 1.0)
        moved = 0 if self._mem_bin is None else (here - self._mem_bin) % n
        for j in range(moved if 0 < moved <= 20 else 1):      # the bins passed since the last solve (a jump or a step back: only the present one)
            mp[(here - j) % n], mv[(here - j) % n] = pedal, u
        self._mem_bin = here
        return np.clip(np.interp(np.linspace(0.0, self.horizon, self.knots), np.arange(steps + 1) * dt, out), -1.0, 1.0)

    def set_reference(self, trace):
        """a lap's (X, Y, pedal, speed) samples become the remembered pedal and speed."""
        if self.pedal_mem is None or len(trace) < 1000:
            return
        n = self.pedal_mem.shape[1]
        a = np.asarray(trace, float)                                     # vectorised: a loop over 12,000 samples stalled the solver for the start of the next lap
        near = np.argmin((a[:, :1] - self.path.X[None]) ** 2 + (a[:, 1:2] - self.path.Y[None]) ** 2, axis=1)
        bins = (self.path.s[near] % self.path.length / 2.0).astype(int) % n
        self.pedal_mem[0, bins], self.pedal_mem[1, bins] = a[:, 2], a[:, 3]

    # --- one solve -----------------------------------------------------------------------------------------------------------------
    def solve(self, st):
        """st: X, Y, psi, u, w, r, rack (steer x, v, duty x, v, brake x, v), steer_goal, pedal_goal -> (steering goal, pedal goal)."""
        import time
        t0 = time.perf_counter()
        if self.idx is None:
            self.idx = self.path.nearest(st["X"], st["Y"])
        idx, _, _, s_now = self.path.locate(np.array([st["X"]]), np.array([st["Y"]]), np.array([self.idx]))
        self.idx = int(idx[0])
        foreseen = self._expected_pedal(float(s_now[0]), st["u"], st["pedal_goal"]) if self.predict_pedal else None
        anchor = None
        if self.anchor_pedal:
            self._expected_pedal(float(s_now[0]), st["u"], st["pedal_goal"], fade=1e-3)      # the remembered pedal itself, no correction from the present one
            if self._fine is not None and not self.mem_record:
                anchor = self._fine
        for _ in range(self.iterations):
            noise = self.rng.standard_normal((self.k, 2, self.knots))
            spread = np.where(np.arange(self.k) < self.k * 5 // 8, 1.0, self.wide)         # most candidates close to the warm start, some far
            cand = self.mean[None] + noise * self.sigma[None, :, None] * spread[:, None, None]
            cand[0] = self.mean
            cand = np.clip(cand, -1.0, 1.0)
            if self.hold_pedal:
                cand[:, 1] = max(-1.0, min(1.0, st["pedal_goal"]))
            if foreseen is not None:
                cand[:, 1] = foreseen
            if anchor is not None:      # the remembered pedal, taken a little earlier or later, plus a little more or less of it
                kt, ft = np.linspace(0.0, self.horizon, self.knots), np.arange(len(anchor)) * 0.02
                shift = self.rng.uniform(-self.anchor_shift, self.anchor_shift, self.k)
                shift[0] = 0.0
                more = noise[:, 1] * self.anchor_sigma
                more[0] = 0.0
                cand[:, 1] = np.interp(kt[None] - shift[:, None], ft, anchor) + more      # not clipped at full pedal: clipped candidates would average below it (the inputs clip)
            cost = self._score(st, cand[:, 0], cand[:, 1], self.idx)
            best = np.argsort(cost)[:self.elite]
            self.mean = cand[best].mean(0)
            if anchor is not None:
                best_shift, best_more = float(shift[best].mean()), float(more[best].mean(0)[0])
        self.plan = self.mean.copy()            # the whole sequence, knot 0 now, knots `horizon / (knots - 1)` apart
        a = self.mean[:, 0].copy()              # first knot: steering and pedal goals for the next period
        if anchor is not None:      # the remembered pedal at full resolution (0.02 s), moved and raised by what the search chose: knots and averaging flatten braking peaks
            a[1] = max(-1.0, min(1.0, float(np.interp(max(self.period - best_shift, 0.02), np.arange(len(anchor)) * 0.02, anchor)) + best_more))
        el, t_now = self.period, st.get("t")             # the warm start moves on by the time that really passed between the last two solves (the next one is expected the same), the nominal period only before there are two
        if t_now is not None:
            last = getattr(self, "_t_last", None)
            if last is not None and 0.0 < t_now - last < 0.5:
                el = t_now - last
            self._t_last = t_now
        shift = el / self.horizon * (self.knots - 1)           # knots to move on by the next solve
        pos = np.minimum(np.arange(self.knots) + shift, self.knots - 1.0)
        self.mean = np.stack([np.interp(pos, np.arange(self.knots), row) for row in self.mean])
        self.solve_ms.append(1000.0 * (time.perf_counter() - t0))
        return float(a[0]), float(a[1])
