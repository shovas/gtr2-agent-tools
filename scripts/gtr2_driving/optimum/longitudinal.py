r"""Speed control of the `optimum` model: feedforward from the plan's acceleration plus speed feedback (plan G card 2j: the braking part;
plan C section 4.6).

    lon = Longitudinal(s_plan, v_plan, book)            # the plan's speed per metre of path; the car book gives the brake and drive limits
    pedal, info = lon.step(s, u)                         # pedal: positive throttle 0..1, negative brake 0..1 (horizon's plant convention)
At the preview point s + u TAU_P (pedal lag) the plan's acceleration a = (v_next^2 - v^2) / (2 ds); braking: pedal = -a / brake_cap(u), with
brake_cap the book's braking limit at full pedal (scale 1); drive: pedal = (a + drag u^2 / m) / (drive force(u) / m). Speed feedback K_V (v_plan
- u) and its integral (K_I) are added, and the result clipped to -1..1. The brake rises at the rack model's own rate (the input model is unchanged). Not yet: the
front lock guard from wheel rotation, the rear slip governor, the gear choice (in-game work, plan C 4.6).
"""
import numpy as np

from . import _HERE  # noqa: F401

TAU_P = 0.15        # pedal lag, s (plan C start value)
K_V = 0.15          # pedal per m/s of speed error
K_I = 0.10          # pedal per (m/s x s) of integrated speed error: removes the offset between the book's drive model and the car (1.5 m/s on the
                    # plant before it); the integral is frozen while the pedal is saturated (anti-windup)
DT = 0.01


class Longitudinal:
    def __init__(self, s_plan, v_plan, book, tau=TAU_P, kv=K_V, ki=K_I):
        self.s = np.asarray(s_plan, float)
        self.v = np.asarray(v_plan, float)
        self.ds = float(np.mean(np.diff(self.s)))
        G = book.ggv(grip=1.0)
        self.gv, self.brake_cap, self.drive = G["v"], -G["ax_brake"], G["ax_drive"]
        self.m = book.mass()
        self.drag = book.aero(0.05)[1]
        self.tau, self.kv, self.ki = tau, kv, ki
        self.integral = 0.0
        self.length = self.s[-1] + self.ds

    def plan_at(self, s):
        return float(np.interp(s % self.length, self.s, self.v, period=self.length))

    def step(self, s, u):
        sp = s + max(u, 0.0) * self.tau
        v0, v1 = self.plan_at(sp), self.plan_at(sp + self.ds)
        a = (v1 * v1 - v0 * v0) / (2.0 * self.ds)
        uu = max(u, 1.0)
        if a < 0:
            ff = a / float(np.interp(uu, self.gv, self.brake_cap))
        else:
            force = float(np.interp(uu, self.gv, self.drive)) + self.drag * uu * uu / self.m     # the drive limit's gross acceleration
            ff = (a + self.drag * uu * uu / self.m) / max(force, 0.5)
        vnow = self.plan_at(s)                     # feedback against the plan HERE (the preview point's speed is for the feedforward only)
        fb = self.kv * (vnow - u) + self.ki * self.integral
        raw = ff + fb
        pedal = float(np.clip(raw, -1.0, 1.0))
        if raw == pedal:
            self.integral += (vnow - u) * DT
        return pedal, {"v_plan": vnow, "a_plan": a, "ff": ff, "fb": fb}
