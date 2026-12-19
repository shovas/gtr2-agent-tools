r"""Plan M card M3: one live estimate of what each axle can do, from evidence at its limit (plan 13, "M3 grip replay").

The car's grip in use is mu = m |a| / W (m from the fuel load, |a| the combined acceleration, W the four wheel loads, downforce included). An
axle is AT ITS LIMIT when its more loaded tyre's grip fraction is under `limit` (0.85) while the other axle's is at least `other` (0.9); that
sample's mu is evidence of the axle's capability. A sample with both axles at 0.95 or more under mu > 1.2 shows grip without reaching the
limit: a LOWER BOUND only, never an estimate (replay: it almost never happens; at high demand the car is at its limit).

    cap = AxleCapability()
    cap.step(mu, grip_front, grip_rear, dt)            # every loop
    cap.lap()                                          # at each lap line: the lap's median folds into the running estimate
    cap.front, cap.rear                                # estimates (None = no evidence yet: never 0, never a guess)
    cap.front_n, cap.rear_n, cap.front_floor           # evidence counts, the lower bound

Replay on nine stints (2026-12-18 and 19; plan 13): the running estimate predicts the next lap's front mu with rms 0.0077 (frozen after lap 2:
0.0098); the rear's lap-to-lap noise (rms 0.021) leaves no gain within a stint. Qualifying (18 L) against its practice (39 or 50 L), mass
corrected: front equal (-0.3 to +0.7 %), rear +1.5 to +3.7 % in all nine qualifying sessions. Offline only; not wired into the driver.
"""
import numpy as np


class AxleCapability:
    LIMIT, OTHER, SHOWN, SHOWN_MU = 0.85, 0.9, 0.95, 1.2
    MIN_N = 40          # samples a lap needs before its median counts as evidence
    KEEP = 0.6          # weight of the old estimate per lap (0.4 to the new lap): recent evidence counts more, stale grip fades

    def __init__(self):
        self.front = self.rear = None
        self.front_n = self.rear_n = 0
        self.front_floor = self.rear_floor = None
        self._f, self._r = [], []

    def step(self, mu, grip_front, grip_rear, dt=0.01):
        if not np.isfinite(mu) or mu <= 0.0:
            return
        if grip_front < self.LIMIT and grip_rear >= self.OTHER:
            self._f.append(mu)
        elif grip_rear < self.LIMIT and grip_front >= self.OTHER:
            self._r.append(mu)
        elif grip_front >= self.SHOWN and grip_rear >= self.SHOWN and mu > self.SHOWN_MU:
            self.front_floor = mu if self.front_floor is None else max(self.front_floor, mu)
            self.rear_floor = mu if self.rear_floor is None else max(self.rear_floor, mu)

    def _fold(self, old, samples):
        if len(samples) < self.MIN_N:
            return old, 0      # not enough evidence this lap: the estimate stands, it is not lowered
        m = float(np.median(samples))
        return (m if old is None else self.KEEP * old + (1.0 - self.KEEP) * m), len(samples)

    def lap(self):
        self.front, nf = self._fold(self.front, self._f)
        self.rear, nr = self._fold(self.rear, self._r)
        self.front_n += nf
        self.rear_n += nr
        self._f, self._r = [], []
