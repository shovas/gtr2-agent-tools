r"""Practice works up from below (--optimum-approach START STEP, plan Passport change 6): a ceiling on the speed plan, per corner region, for a plan
that has never been driven.

    a = Approach(s, v0, kappa, rid, decel, start=0.93, step=0.015)
    lon.set_ceiling(a.ceiling())                     # START of the plan in the corners, before anything is driven
    changed = a.sample(s_now, speed, lon.plan_at(s_now))      # every loop of a flying lap
    a.off(s_off)                                     # an off-track at lap distance s_off

v0 is the plan before anything learned, rid the corner region of each plan point (linetrial.regions: speed peak to speed peak). A region's ratio
r (plan / v0) starts at START, and after a pass without an off-track becomes (the highest ratio the car was asked there and followed) x (1 + STEP).
After an off-track it goes STEP below what was asked there, and stays. Only cornering points are capped; the braking into them follows at
`decel`. What the ceiling holds back teaches the speed learners nothing upward
(holdback.py).

Three things are kept apart per region: demonstrated (`proven`, the highest ratio driven cleanly, with the conditions it was driven in), estimated (the
learners' plan) and unknown (`proven` NaN: never followed through there). Nothing here names a track or a corner, and nothing is kept beyond the event.
"""
import math
import numpy as np

LAT = 8.0         # m/s2: a point of the plan with less cornering than this is not capped (as linetrial.LAT)
HALF = 50.0       # m: the ratio changes evenly over this much either side of a region boundary
NEED = 10         # followed cornering samples that make a pass
FOLLOW = 0.9      # the car followed the plan: its speed at least this share of it (not a crawl after a mistake)
BACK = 100.0      # m: an off-track this close after a region's start is also the region before it


class Approach:
    def __init__(self, s, v0, kappa, rid, decel, start, step):
        self.s, self.v0 = np.asarray(s, float), np.asarray(v0, float)
        self.rid = np.asarray(rid, int)
        self.corner = self.v0 ** 2 * np.abs(np.asarray(kappa, float)) > LAT
        self.length = float(self.s[-1] - self.s[0] + np.mean(np.diff(self.s)))
        self.ds = np.append(np.diff(self.s), self.length - (self.s[-1] - self.s[0]))
        self.decel, self.step = float(decel), float(step)
        n = int(self.rid.max()) + 1
        self.r = np.full(n, float(start))
        self.proven = np.full(n, np.nan)      # the highest ratio driven cleanly
        self.top = np.full(n, np.nan)         # the highest ratio asked on the latest pass
        self.when = [None] * n                # the conditions of the pass that proved `proven`
        self.held = np.zeros(n, bool)
        self.reg, self.count, self.asked, self.spoilt = None, 0, 0.0, False

    def index(self, s_now):
        return max(0, int(np.searchsorted(self.s, (s_now - self.s[0]) % self.length + self.s[0], "right")) - 1)

    def ratio(self):
        """r at each plan point, changing evenly across each region boundary."""
        out = self.r[self.rid]
        for b in np.flatnonzero(self.rid != np.roll(self.rid, 1)):
            d = (self.s - self.s[b] + self.length / 2.0) % self.length - self.length / 2.0
            m = np.abs(d) < HALF
            w = (d[m] + HALF) / (2.0 * HALF)
            out[m] = self.r[self.rid[b - 1]] * (1.0 - w) + self.r[self.rid[b]] * w
        return out

    def ceiling(self):
        """The most the plan may be, at each point: v0 x r in the corners, the braking into them at `decel`, no limit elsewhere."""
        cap = np.where(self.corner, self.v0 * self.ratio(), np.inf)
        n = len(cap)
        for k in range(2 * n - 1, -1, -1):      # twice round: the braking for a corner just after the line starts before it
            i, j = k % n, (k + 1) % n
            cap[i] = min(cap[i], math.sqrt(cap[j] ** 2 + 2.0 * self.decel * self.ds[i]))
        return cap

    def _close(self, cond=None):
        j = self.reg
        if j is None or self.spoilt or self.count < NEED:
            return False
        if not self.asked <= self.proven[j]:      # a faster ratio than any before (or the first)
            self.when[j] = cond() if callable(cond) else cond
        self.proven[j] = np.fmax(self.proven[j], self.asked)
        if self.held[j]:
            return False
        new = self.proven[j] * (1.0 + self.step)
        changed = abs(new - self.r[j]) > 1e-9
        self.r[j] = new
        return changed

    def demonstrated(self):
        """Per region: {"ratio", and the conditions given for that pass}, or None where nothing has been driven."""
        return [None if not np.isfinite(p) else dict(self.when[j] or {}, ratio=round(float(p), 4)) for j, p in enumerate(self.proven)]

    def sample(self, s_now, speed, plan, cond=None):
        """One loop at lap distance s_now: the car's speed and the plan it was asked for. True when the ceiling changed.
        cond: the conditions now (a dict, or a function giving one), kept with a ratio this pass proves."""
        i = self.index(s_now)
        j, changed = int(self.rid[i]), False
        if j != self.reg:
            changed = self._close(cond)
            self.reg, self.count, self.asked, self.spoilt = j, 0, 0.0, False
            self.top[j] = np.nan
        if self.corner[i] and self.corner[(i + 1) % len(self.s)]:      # between two capped points: towards an uncapped one the plan rises to the full speed
            q = plan / float(np.interp(s_now % self.length, self.s, self.v0, period=self.length))      # v0 at the same place, as plan_at reads the plan
            self.top[j] = np.fmax(self.top[j], q)
            if speed >= FOLLOW * plan:
                self.asked = max(self.asked, min(q, float(self.r[j])))      # never past its own ceiling: a raised neighbour's blend is not this corner's
                self.count += 1
        return changed

    def off(self, s_off):
        """An off-track: its region (and the one before, near the start) goes a step below what was asked there, and is held. True when lowered."""
        lowered = False
        for j in {int(self.rid[self.index(s_off)]), int(self.rid[self.index(s_off - BACK)])}:
            top = self.top[j] if np.isfinite(self.top[j]) else self.r[j]
            new = float(np.fmin(np.fmin(self.proven[j], top / (1.0 + self.step)), self.r[j]))
            lowered = lowered or new < self.r[j] - 1e-9
            self.r[j] = self.proven[j] = new
            self.held[j] = True
            if j == self.reg:
                self.spoilt = True
        return lowered
