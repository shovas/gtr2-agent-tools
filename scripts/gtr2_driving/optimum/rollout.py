"""Plan 12 section 59.10 (K48): an exit supervisor that rolls the car forward under a few throttle choices and allows the strongest one whose
predicted line keeps `keep` metres inside the room to the edge.

Model (identified on logged laps, plan 12 section 59.10): a point mass on the path with a path-tracking steering law (natural frequency W rad/s,
damping ZETA), the front axle's side force limited to MU_F times its load (load = a + b u^2 - c accel, measured), the rear's friction circle
limiting the drive, and the drive force at full throttle by speed. Replaying logged throttle on held-out exits at 600 and 2100 m it follows the real
offset to 0.17 to 0.30 m rms over 5 s; it is not valid in braking zones or slow corners (the drive there is rear-limited and trail-braked).
All candidate levels are rolled out together, as arrays, in one loop of STEPS steps.
"""
import math

import numpy as np


class ExitSupervisor:
    M, MU_F, MU_R, SHARE_F, W, ZETA = 1259.0, 1.55, 1.40, 0.45, 2.5, 0.8
    FULL = np.array([[20.0, 9400.0], [27.0, 8900.0], [44.0, 7470.0], [56.0, 6380.0], [65.0, 5620.0], [75.0, 4900.0]])
    LEVELS = np.array([0.25, 0.5, 0.75, 1.0])
    HORIZON, DT, EVERY, RISE = 1.5, 0.05, 0.1, 8.0

    def __init__(self, s, x, z, kappa, room_l, room_r, keep):
        self.s, self.x, self.z, self.k = (np.asarray(a, float) for a in (s, x, z, kappa))
        t = np.c_[np.gradient(self.x), np.gradient(self.z)]
        t /= np.linalg.norm(t, axis=1)[:, None]
        self.n = -np.c_[-t[:, 1], t[:, 0]]      # positive to the right, as e
        self.rl, self.rr, self.keep = np.asarray(room_l, float), np.asarray(room_r, float), keep
        self.length = float(self.s[-1] + self.s[1] - self.s[0])
        self.last_t, self.allowed, self.prev = -1e9, 1.0, None

    def full(self, u):
        return np.interp(u, self.FULL[:, 0], self.FULL[:, 1])

    def margins(self, x, z, vx, vz, u, duty, i0):
        """Worst predicted room margin (m) for each level in LEVELS, ramping from `duty` at RISE per second."""
        n_ = len(self.LEVELS)
        p = np.tile([x, z], (n_, 1)).astype(float)
        v = np.tile([vx, vz], (n_, 1)).astype(float)
        uu = np.full(n_, float(u))
        idx = np.full(n_, int(i0))
        worst = np.full(n_, 9.0)
        N = len(self.s)
        t = 0.0
        for _ in range(int(self.HORIZON / self.DT)):
            j = (idx[:, None] + np.arange(-3, 6)[None, :]) % N
            d2 = (self.x[j] - p[:, :1]) ** 2 + (self.z[j] - p[:, 1:]) ** 2
            idx = j[np.arange(n_), np.argmin(d2, 1)]
            e = ((p[:, 0] - self.x[idx]) * self.n[idx, 0] + (p[:, 1] - self.z[idx]) * self.n[idx, 1])
            sx = v[:, 0] * self.n[idx, 0] + v[:, 1] * self.n[idx, 1]
            k = np.interp((self.s[idx] + 0.11 * uu) % self.length, self.s, self.k)
            kc = k - (self.W * self.W / (uu * uu)) * e - (2.0 * self.ZETA * self.W / uu) * sx
            d = np.minimum(self.LEVELS, duty + t * self.RISE)
            f = self.full(uu)
            fx = d * f - (1.0 - d) * 0.2 * f
            a = (fx - 0.572 * uu * uu - 200.0) / self.M
            ff = 5007.0 + 1.055 * uu * uu - 117.0 * a
            fr = 7140.0 + 1.493 * uu * uu + 95.0 * a
            ay = uu * uu * kc
            ay = np.sign(ay) * np.minimum(np.abs(ay), self.MU_F * ff / (self.M * self.SHARE_F))
            fxm = np.sqrt(np.maximum(0.0, (self.MU_R * fr) ** 2 - ((1.0 - self.SHARE_F) * self.M * ay) ** 2))
            a = np.where(fx > fxm, (fxm - 0.572 * uu * uu - 200.0) / self.M, a)
            nv = -np.c_[-v[:, 1], v[:, 0]]
            v = v + nv * (ay / uu)[:, None] * self.DT
            v /= np.linalg.norm(v, axis=1)[:, None]
            p = p + v * (uu * self.DT)[:, None]
            uu = np.maximum(uu + a * self.DT, 5.0)
            t += self.DT
            room = np.where(e > 0.0, self.rr[idx], self.rl[idx])
            worst = np.minimum(worst, room - np.abs(e))
        return worst

    def step(self, t, x, z, u, duty, i0):
        """The highest throttle allowed now (1.0 when nothing limits); re-evaluated every EVERY seconds."""
        if self.prev is None or not 0.0 < t - self.prev[0] < 0.2:
            self.prev = (t, x, z)
            return self.allowed
        dx, dz = x - self.prev[1], z - self.prev[2]
        if t - self.last_t >= self.EVERY and dx * dx + dz * dz > 1e-4 and u > 10.0:
            h = math.hypot(dx, dz)
            w = self.margins(x, z, dx / h, dz / h, u, duty, i0)
            ok = (w >= self.keep) | (self.LEVELS <= duty)
            bad = np.flatnonzero(~ok)
            self.allowed = float(max(duty, self.LEVELS[bad[0] - 1] if len(bad) and bad[0] > 0 else (duty if len(bad) else 1.0)))
            self.last_t = t
        self.prev = (t, x, z)
        return self.allowed
