r"""Plan M card M2 (first slice): optimum's own controller in closed loop on an offline plant, so a change can be judged without game time.

The controller parts are the accepted ones, imported, not copied: `tracker.Tracker` (steering) and `longitudinal.Longitudinal` (the
acceleration-law pedals, plan K K6, with the qualifying base's settings). Not yet included: the feedback stages of gtr2-drive-lap.py (slip
governor, ThrottleEase, Traction K43, SustainedGrip learning), gear choice (the drive table is by speed, gears implied) and the steering rack.

The plant is the point mass validated in plan 13 ("The what-if model in braking and slow corners"): it moves along its velocity at speed u,
turned by the commanded path curvature (road-wheel angle from the shadow model's gain, understeer K u^2), limited by the front and rear axle
side forces (loads a + b u^2 - c a, mu 1.55 front, 1.40 rear, 45 % front share), the measured brake map (deceleration net of drag, 0.1 s late),
the full-throttle force by speed, a rear friction circle on the drive, drag 0.572 u^2 and rolling 200 N.

    H = Harness(path_npz, v_plan_s, v_plan)       # the plan speed by path distance (e.g. a run's logged opt_vplan)
    r = H.run(s0=200.0, u0=50.0, t_max=110.0)     # dict: t, s, e, u, pedal, cmd arrays; lap time when s wraps
Coordinates: the path's game x, z; the tracker sees (-x, -z) as gtr2-drive-lap.py gives it. Validation: test_optimum t_harness and plan 13.
"""
import json
import math
from pathlib import Path

import numpy as np

from . import _HERE  # noqa: F401
from . import tracker as otk
from . import longitudinal as olo
from . import carbook as ocb
try:
    from horizon import model as _hm      # the fitted single-track car (gtr2_driving/horizon)
except Exception:
    _hm = None

M, MU_F, MU_R, SH_F = 1259.0, 1.55, 1.40, 0.45
FULL = np.array([[20, 9400], [27.5, 8835], [32.5, 8810], [37.5, 8906], [42.5, 7812], [47.5, 7463], [52.5, 6453], [57.5, 6361], [62.5, 5816],
                 [67.5, 5588], [75, 4900]], float)      # N at full throttle by m/s between shifts (six qualifying sessions, 2026-12-18; plan 13)
SHIFTS = ((39.3, 0.074), (50.7, 0.083), (61.5, 0.098))      # upshift speed (m/s) and the drive time each costs (s), measured (plan 13)
BRAKE_PEDAL = np.array([0.0, 0.03, 0.2, 0.4, 0.6, 0.78, 1.0])
BRAKE_DECEL = np.array([0.0, 2.0, 6.3, 9.3, 10.9, 13.3, 14.0])      # m/s2 net of drag, pedal 0.1 s earlier (plan 13)
K_US = 1.0e-4      # understeer, s2/m2 (plan 13 fit)
LOAD_SENS = 0.0      # mu x (load / load at 40 m/s) ^ -LOAD_SENS per axle (tyre load sensitivity; 0 = off)
YAW_A, YAW_B = 1.59, 1.11      # CG to front and rear axle, m (static loads 5007 and 7140 N over the 2.70 m wheelbase)
YAW_IZ = 2220.0      # yaw inertia, kg m2 (m a b)
YAW_CF, YAW_CR = 19.0, 20.0      # cornering stiffness per unit load, 1/rad: 1/cf - 1/cr = g K_US L gives the fitted understeer
YAW_MU_F, YAW_MU_R = MU_F * 0.41 / SH_F, MU_R * 0.59 / (1 - SH_F)      # the point mass's axle capacities under the single-track's geometric split (b/L, a/L)
YAW_TRACTION = 0.96      # the traction stage's margin in the yaw model
SCRUB = 0.035      # cornering drag: this share of the side force acts against the motion (slip-angle drag); fitted to one lap's time, held-out lap within 0.02 s (plan 13)
WHEELBASE = 2.70
SHADOW = Path(__file__).resolve().parent.parent / "learned" / "4imol_gt_maserati_mc12.horizon_model_sss0all.json"
GAIN_V = (15.0, 25.0, 35.0, 45.0, 55.0, 70.0, 90.0)      # horizon.model.GAIN_V


def qualifying_lon(lon, kappa):
    """The qualifying base's Longitudinal settings (the options of plan 12's qbase that reach this class)."""
    lon.accel_law, lon.overlap_kappa, lon.unwind_kappa, lon.unwind_lat = 0.9, 0.004, 0.006, 12.0
    lon.pedal_blend, lon.tau, lon.kappa = 1.0, 0.11, np.asarray(kappa, float)
    return lon


class Harness:
    def __init__(self, path_npz, v_s, v, dt=0.01, brake_rate=8.0, throttle_rate=8.0, overlap=True, yaw=False, rack=False, ff=1.0, sideslip=None, ahead=True):
        P = np.load(path_npz)
        self.sideslip, self.ahead = sideslip, ahead      # the driver's --optimum-track-sideslip and, inverted, --optimum-track-no-ahead
        self.s, self.x, self.z, self.k = P["s"], P["x"], P["z"], P["kappa"]
        self.room = (P["room_l"], P["room_r"]) if "room_l" in P else None
        self.length = float(self.s[-1] + np.mean(np.diff(self.s)))
        g = json.loads(SHADOW.read_text())
        self.hp = g.get("params", g)
        self.gv, self.g = np.asarray(GAIN_V, float), np.asarray(self.hp["gain"], float)
        self.v_s, self.v = np.asarray(v_s, float), np.asarray(v, float)
        self.dt, self.brake_rate, self.throttle_rate, self.overlap = dt, brake_rate, throttle_rate, overlap
        self.ff = ff      # the driver's --optimum-ff: the tracker's feedforward scaled. Default 1.0, not the base's 1.9: the point mass has no yaw lag, and with 1.9 it tracks 2 to 3 times worse than the real car (plan 13)
        self.rack = rack      # yaw models: steer through the driver's rack model
        self.yaw = yaw      # "horizon": the fitted horizon tyres and yaw inertia; True: the generic single-track model; False: the point mass (yaw rate, side slip, saturating axle forces) in place of the point mass

    def _lon(self):
        vp = np.interp(self.s, self.v_s, self.v, period=self.length)
        return qualifying_lon(olo.Longitudinal(self.s, vp, ocb.CarBook("gt/maserati_mc12")), self.k)

    def run(self, s0, u0, t_max=120.0, e0=0.0, laps=1, disturb=None, ceiling=None):
        """From path distance s0 on the line (offset e0, positive right), speed u0, the path's heading; until laps wraps or t_max.
        disturb(t, s) -> (d_cmd, d_pedal) added to the commands (None: none). ceiling(t, s, u) -> the throttle ceiling of the feedback stages
        not modelled here (None: 1.0); e.g. a logged run's stage ceiling replayed by distance, to measure what those stages cost."""
        i = int(np.searchsorted(self.s, s0 % self.length)) % len(self.s)
        j = (i + 1) % len(self.s)
        h = np.array([self.x[j] - self.x[i], self.z[j] - self.z[i]])
        h /= np.linalg.norm(h)
        nrm = np.array([-h[1], h[0]])      # left of travel in x, z; the tracker's e is positive right: e = -(p - path) . nrm
        p = np.array([self.x[i], self.z[i]]) - e0 * nrm
        vdir, u = h.copy(), float(u0)
        trk = otk.Tracker(otk.Path(-self.x, -self.z), self.gv, self.g, wn=2.5, interp=True, ahead=self.ahead, use_numba=False, sideslip=self.sideslip)
        trk.i = i
        lon = self._lon()
        t, psi_prev, ped, brk_hist, thr_ = 0.0, None, 0.0, [], 0.0
        gap_, u_prev = 0.0, float(u0)
        rk_x, rk_v = None, 0.0      # the steering rack's position and speed (yaw models with rack=True)
        vl, yr = 0.0, 0.0      # yaw model: lateral velocity (right positive) and yaw rate (right positive)
        armed_ = [float(u0) < vs_ for vs_, _ in SHIFTS]      # a shift fires once, re-armed 3 m/s below its speed (a downshift)
        s_prev, lapc, out = None, 0, {k: [] for k in ("t", "s", "e", "u", "pedal", "thr", "cmd", "margin")}
        lap_t = []
        while t < t_max:
            psi = math.atan2(-vdir[0], -vdir[1])      # yaw model: vdir is the body's heading
            r = yr if self.yaw else (0.0 if psi_prev is None else ((psi - psi_prev + math.pi) % (2 * math.pi) - math.pi) / self.dt)
            psi_prev = psi
            cmd, inf = trk.step(-p[0], -p[1], psi, u, r)
            if self.ff != 1.0:      # as gtr2-drive-lap.py applies --optimum-ff
                cmd = max(-1.0, min(1.0, cmd + (self.ff - 1.0) * inf["delta_ff"] / float(np.interp(max(u, 1.0), self.gv, self.g))))
            s = float(self.s[inf["i"]])
            if s_prev is not None and s < s_prev - 0.5 * self.length:
                lapc += 1
                lap_t.append(t)
                if lapc >= laps:
                    break
            s_prev = s
            want, _ = lon.step(s, max(u, 1.0), self.dt)
            dc, dp = disturb(t, s) if disturb else (0.0, 0.0)
            cmd, want = max(-1.0, min(1.0, cmd + dc)), max(-1.0, min(1.0, want + dp))
            if ceiling is not None and want > 0.0:
                want = min(want, max(0.0, float(ceiling(t, s, u))))
            rate = (self.brake_rate if want < ped else self.throttle_rate) * self.dt
            ped += max(-rate, min(rate, want - ped))      # human-rate pedals: the law's signed pedal (brake < 0); the throttle is its own pedal below
            brk_hist.append(max(0.0, -ped))
            bk = brk_hist[-11] if len(brk_hist) > 10 else 0.0      # the brake acts 0.1 s late (the map's fit)
            ov = float(getattr(lon, "overlap", 0.0)) if (self.overlap and ped < 0.0) else 0.0      # K8: throttle held under the brake
            thr_ += max(-self.throttle_rate * self.dt, min(self.throttle_rate * self.dt, (max(0.0, ped) if ped >= 0.0 else ov) - thr_))
            d = thr_
            full_ = np.interp(u, FULL[:, 0], FULL[:, 1])
            for k_, (vs_, gt_) in enumerate(SHIFTS):      # an upshift: no drive for its measured time
                if armed_[k_] and u_prev < vs_ <= u:
                    gap_, armed_[k_] = gt_, False
                elif u < vs_ - 3.0:
                    armed_[k_] = True
            u_prev = u
            if gap_ > 0.0:
                gap_ -= self.dt
                full_ = 0.0
            fx = (d * full_ - (1.0 - d) * 0.2 * full_) if bk < 0.03 else (-M * np.interp(bk, BRAKE_PEDAL, BRAKE_DECEL) + d * full_)
            a = (fx - 0.572 * u * u - 200.0) / M
            ff, fr = 5007 + 1.055 * u * u - 117 * a, 7140 + 1.493 * u * u + 95 * a
            if self.yaw:
                if self.rack and _hm is not None:      # the driver's steering rack (horizon.model.RACK, the wheel-mode input model)
                    vmax_, inr_, fr_, st_, wn_, lo_, hi_ = _hm.RACK["steer"]
                    wn_ = wn_ / math.sqrt(inr_)
                    rk_x = cmd if rk_x is None else rk_x
                    drv_ = wn_ * wn_ * (cmd - rk_x) - 1.8 * wn_ * rk_v
                    if not (abs(rk_v) < 1e-4 and abs(drv_) <= st_):
                        vn_ = rk_v + drv_ * self.dt
                        rk_v = max(-vmax_, min(vmax_, math.copysign(max(abs(vn_) - fr_ * self.dt, 0.0), vn_)))
                    else:
                        rk_v = 0.0
                    rk_x = max(lo_, min(hi_, rk_x + rk_v * self.dt))
                    cmd = rk_x
                p, vdir, u, vl, yr = self._yaw_step(p, vdir, u, vl, yr, cmd, fx, bk)
                t += self.dt
                mg = 9.0
                if self.room is not None:
                    k_ = inf["i"]
                    mg = float((self.room[1][k_] if inf["e"] > 0 else self.room[0][k_]) - abs(inf["e"]))
                for k_, v_ in (("t", t), ("s", s), ("e", inf["e"]), ("u", u), ("pedal", ped), ("thr", d), ("cmd", cmd), ("margin", mg), ("vl", vl), ("yr", yr)):
                    out.setdefault(k_, []).append(v_)
                continue
            kc = cmd * float(np.interp(u, self.gv, self.g)) / (WHEELBASE * (1.0 + K_US * u * u))      # right positive
            ay = u * u * kc
            muf = MU_F * (ff / (5007 + 1.055 * 1600.0)) ** -LOAD_SENS
            mur = MU_R * (fr / (7140 + 1.493 * 1600.0)) ** -LOAD_SENS
            cap = muf * ff / (M * SH_F)
            if fx < 0:
                cap = min(cap, math.sqrt(max(0.0, (muf * ff) ** 2 - (0.6 * fx) ** 2)) / (M * SH_F), math.sqrt(max(0.0, (mur * fr) ** 2 - (0.4 * fx) ** 2)) / (M * (1 - SH_F)))
            ay = math.copysign(min(abs(ay), cap), ay)
            fxm = math.sqrt(max(0.0, (mur * fr) ** 2 - ((1 - SH_F) * M * ay) ** 2))
            if fx > fxm and bk <= 0:
                a = (fxm - 0.572 * u * u - 200.0) / M
            a -= SCRUB * abs(ay)      # slip-angle drag of the side force
            right = np.array([vdir[1], -vdir[0]])      # right of travel in x, z
            vdir = vdir + right * (ay / max(u, 1.0)) * self.dt
            vdir /= np.linalg.norm(vdir)
            p = p + vdir * u * self.dt
            u = max(1.0, u + a * self.dt)
            t += self.dt
            mg = 9.0
            if self.room is not None:
                k_ = inf["i"]
                mg = float((self.room[1][k_] if inf["e"] > 0 else self.room[0][k_]) - abs(inf["e"]))
            for k_, v_ in (("t", t), ("s", s), ("e", inf["e"]), ("u", u), ("pedal", ped), ("thr", d), ("cmd", cmd), ("margin", mg)):
                out[k_].append(v_)
        res = {k: np.asarray(v_) for k, v_ in out.items()}
        res["lap_t"] = lap_t
        return res

    def _yaw_step(self, p, h, u, vl, yr, cmd, fx, bk):
        """One step of the single-track model. Body frame, right positive: u forward, vl lateral, yr yaw rate. Axle side forces saturate at
        the friction ellipse left after the longitudinal force (brake 60/40, drive on the rear): Fy = Fmax tanh(C alpha / Fmax)."""
        dt, a_, b_ = self.dt, YAW_A, YAW_B
        uu = max(u, 3.0)
        delta = cmd * float(np.interp(uu, self.gv, self.g))      # road-wheel angle, right positive
        ax_ = (fx - 0.572 * uu * uu - 200.0) / M
        ff, fr = 5007 + 1.055 * uu * uu - 117 * ax_, 7140 + 1.493 * uu * uu + 95 * ax_
        muf = YAW_MU_F * (ff / (5007 + 1.055 * 1600.0)) ** -LOAD_SENS
        mur = YAW_MU_R * (fr / (7140 + 1.493 * 1600.0)) ** -LOAD_SENS
        fxf, fxr = (0.6 * fx, 0.4 * fx) if fx < 0 else (0.0, fx)
        if fx >= 0:      # the traction stage (K43 in the driver): drive only as far as the rear's ellipse leaves after the side force the turn needs
            need_r = M * uu * abs(yr) * a_ / WHEELBASE
            fxr = min(fxr, YAW_TRACTION * math.sqrt(max(0.0, (mur * fr) ** 2 - need_r * need_r)))
        fmf = math.sqrt(max(1.0, (muf * ff) ** 2 - fxf * fxf))
        fmr = math.sqrt(max(1.0, (mur * fr) ** 2 - fxr * fxr))
        if self.yaw == "horizon":      # the fitted horizon car (2026-12-06 fit): its tyres, loads, combined slip, geometry and yaw inertia
            a_, b_ = _hm.LF, _hm.LR
            fyf, fyr, _, _ = _hm.axle_forces(self.hp, uu, vl, yr, cmd, ax_, max(0.0, fxr) / M)
            fyf, fyr = float(fyf), float(fyr)
        else:
            alf = delta - math.atan2(vl + a_ * yr, uu)
            alr = -math.atan2(vl - b_ * yr, uu)
            fyf = fmf * math.tanh(YAW_CF * ff * alf / fmf)
            fyr = fmr * math.tanh(YAW_CR * fr * alr / fmr)
        du = (fxf * math.cos(delta) + fxr - fyf * math.sin(delta) - 0.572 * uu * uu - 200.0) / M + vl * yr
        dv = (fyf * math.cos(delta) + fxf * math.sin(delta) + fyr) / M - uu * yr
        iz_ = _hm.IZ * self.hp["iz_scale"] if self.yaw == "horizon" else YAW_IZ
        dr = (a_ * (fyf * math.cos(delta) + fxf * math.sin(delta)) - b_ * fyr) / iz_
        u, vl, yr = max(1.0, u + du * dt), vl + dv * dt, yr + dr * dt
        right = np.array([h[1], -h[0]])
        p = p + (h * u + right * vl) * dt
        h = h + right * yr * dt
        return p, h / np.linalg.norm(h), u, vl, yr
