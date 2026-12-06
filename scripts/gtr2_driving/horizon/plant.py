r"""A stand-in for the game, for step 5 of docs/third-model-plan.md: the fitted car model run forward at 100 Hz as the "real" car, with the
steering and pedal rack models, actuator delay and a changed grip. Closed loop with `controller.py`. It is the model: it can show that the
controller copes with a different grip, delay or start, not that the model is right (that is steps 1 to 3). Needs numpy.
"""
import numpy as np

from . import model as hm
from .controller import gear_table


class Plant:
    def __init__(self, p, car, X, Y, psi, u, grip=1.0, extra_delay=0.0, grip_front=None):
        gf = grip if grip_front is None else grip_front
        q = dict(p)
        q["front"] = dict(p["front"], D=p["front"]["D"] * gf)
        q["rear"] = dict(p["rear"], D=p["rear"]["D"] * grip)
        self.p, self.car = q, car
        self.X, self.Y, self.psi = X, Y, psi
        self.u, self.w, self.r = u, 0.0, 0.0
        self.gears = gear_table(car)
        self.rack = {k: [0.0, 0.0] for k in ("steer", "duty", "brake")}        # position, speed
        self.nd_s = int(round((p["steer_delay"] + extra_delay) / hm.DT))
        self.nd_p = int(round((p["pedal_delay"] + extra_delay) / hm.DT))
        self.hist = {"steer": [0.0] * (self.nd_s + 1), "duty": [0.0] * (self.nd_p + 1), "brake": [0.0] * (self.nd_p + 1)}
        self.goal = (0.0, 0.0)
        self.beta = 0.0
        self.alpha_r = 0.0

    def state(self):
        s, d, b = self.rack["steer"], self.rack["duty"], self.rack["brake"]
        return {"X": self.X, "Y": self.Y, "psi": self.psi, "u": self.u, "w": self.w, "r": self.r,
                "rack": (s[0], s[1], d[0], d[1], b[0], b[1]), "steer_goal": self.goal[0], "pedal_goal": self.goal[1]}

    def _rack(self, key, goal):
        spec = hm.RACK[key]
        x, v = self.rack[key]
        vmax, inertia, friction, stiction, wn, lo, hi = spec
        wn = wn / np.sqrt(inertia)
        g = min(max(goal, lo), hi)
        drive = wn ** 2 * (g - x) - 2.0 * 0.9 * wn * v
        if abs(v) < 1e-4 and abs(drive) <= stiction:
            vn = 0.0
        else:
            vn = v + drive * hm.DT
            vn = np.sign(vn) * max(abs(vn) - friction * hm.DT, 0.0)
            if vmax > 0:
                vn = min(max(vn, -vmax), vmax)
        xn = min(max(x + vn * hm.DT, lo), hi)
        if xn <= lo or xn >= hi:
            vn = 0.0
        self.rack[key] = [xn, vn]
        return xn

    def advance(self, steer_goal, pedal_goal, seconds):
        self.goal = (steer_goal, pedal_goal)
        for _ in range(int(round(seconds / hm.DT))):
            for key, goal in (("steer", steer_goal), ("duty", min(max(pedal_goal, 0.0), 1.0)), ("brake", min(max(-pedal_goal, 0.0), 1.0))):
                self.hist[key].append(self._rack(key, goal))
            cmd = self.hist["steer"][-1 - self.nd_s]
            duty = self.hist["duty"][-1 - self.nd_p]
            brake = self.hist["brake"][-1 - self.nd_p]
            for key in self.hist:
                del self.hist[key][:-(max(self.nd_s, self.nd_p) + 5)]
            gear = np.array([self.gears[min(int(self.u * 2.0), len(self.gears) - 1)]])
            a = lambda v: np.array([v])
            u, w, r, af, ar = hm.step(self.p, self.car, a(self.u), a(self.w), a(self.r), a(cmd), a(duty), a(brake), gear)
            self.X += hm.DT * (self.u * np.sin(self.psi) + self.w * np.cos(self.psi))
            self.Y += hm.DT * (self.u * np.cos(self.psi) - self.w * np.sin(self.psi))
            self.psi += hm.DT * self.r
            self.u, self.w, self.r = float(u[0]), float(w[0]), float(r[0])
            self.beta = float(np.arctan2(self.w, self.u))
            self.alpha_r = float(ar[0])
