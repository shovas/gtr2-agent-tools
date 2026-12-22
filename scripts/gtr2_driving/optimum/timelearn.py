"""Plan M: learn each corner's planned speed from the time it takes, inside one event.

Purpose: a real driver tries a corner a little faster and a little slower and keeps what is quicker. Laps come in mirrored pairs: every corner
region is driven at its multiplier x (1 + delta) on one lap and x (1 - delta) on the other, the sign drawn at random per corner. After a pair
the multiplier of each corner steps towards the faster side. Nothing is kept beyond the event (eventmem carries it from practice to qualifying).
Usage (from gtr2-drive-lap.py): tick(s, t) every loop; lap_end(k) when trial lap k (0, 1, ...) ends; factor(rid, k, ds) for lap k's plan."""
import numpy as np

from . import linetrial as LT


class CornerTimeLearner:
    def __init__(self, bounds, delta=0.02, step=0.01, lo=0.96, hi=1.04, thresh=0.01, max_diff=0.5, seed=1):
        """bounds: the n region starts and the end of the last region, lap distance in metres, rising."""
        self.bounds = [float(b) for b in bounds]
        self.n = len(self.bounds) - 1
        self.delta, self.step, self.lo, self.hi, self.thresh, self.max_diff, self.seed = float(delta), float(step), float(lo), float(hi), float(thresh), float(max_diff), int(seed)
        self.m = np.ones(self.n)
        self.first = None      # (k, times) of a pair's first lap
        self._reset()

    def _reset(self):
        self.cross, self.prev = [], None

    def tick(self, s, t):
        """Record the time the lap distance passes each boundary, in order. A boundary is taken only if s is just beyond it: at the start of a lap
        the first loops can still read the end of the lap before."""
        i = len(self.cross)
        if i <= self.n:
            b = self.bounds[i]
            if b <= s < b + 100.0 and self.prev is not None and self.prev[0] < b:
                s0, t0 = self.prev
                self.cross.append(t0 + (t - t0) * (b - s0) / (s - s0))
        self.prev = (s, t)

    def times(self):
        """The region times of the lap so far, NaN where not completed."""
        out = np.full(self.n, np.nan)
        d = np.diff(self.cross)
        out[:len(d)] = d
        return out

    def signs(self, k):
        return LT.speed_signs(self.seed, k, self.n)

    def multipliers(self, k=None):
        """Per corner: lap k of the trial (perturbed), or with k None what has been learned (unperturbed)."""
        return self.m.copy() if k is None else self.m * (1.0 + self.delta * self.signs(k))

    def factor(self, rid, k, ds):
        """The factor on the planned speed at each point of the path for multipliers(k)."""
        return LT.speed_shape(rid, self.multipliers(k) - 1.0, 1.0, ds)

    def lap_end(self, k):
        """Trial lap k has ended. After the second lap of a pair: update; returns the per-corner time effect of +delta (s, NaN = not used), else None."""
        T = self.times()
        self._reset()
        if k % 2 == 0:
            self.first = (k, T)
            return None
        if self.first is None or self.first[0] != k - 1:
            return None
        d = self.first[1] - T      # lap a minus lap b
        g = self.signs(k - 1)
        self.first = None
        e = d * g / 2.0      # positive: the faster planned speed cost time
        for j in range(self.n):
            if not np.isfinite(e[j]):
                continue
            if abs(d[j]) > self.max_diff:      # an incident: back off only if it was the faster-planned lap that lost
                if e[j] > 0:
                    self.m[j] -= self.step
                e[j] = np.nan
            elif e[j] < -self.thresh:
                self.m[j] += self.step
            elif e[j] > self.thresh:
                self.m[j] -= self.step
        self.m = np.clip(self.m, self.lo, self.hi)
        return e
