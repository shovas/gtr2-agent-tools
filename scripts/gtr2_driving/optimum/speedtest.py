"""Plan Passport: practice tries each corner slower, as planned and faster, and keeps what was quicker (--optimum-speed-test).

Purpose: speeds under the approach ceiling rise only as far as practice drove them, and a corner held there gives the time learner nothing, in
either direction. A probe in attempts (2026-12-31) found corners that were quicker asked 1.5 % faster and one quicker asked 1.5 % slower. This is
the same question asked inside one practice: for `LAPS` flying laps every corner region is asked (1 - amp), 1 or (1 + amp) times the speed, after
every ceiling; in each three laps every region gets each level once. A region keeps the level whose laps were quicker than as-planned by more
than `tau` seconds, over its own stretch and the next. The faster level is refused where one of its laps slid or left the track. The result is
one factor per corner region, kept for the event and nothing longer; nothing here names a track or a corner. The test laps are practice's own, or those
of a test session after practice, which costs practice no laps (the factors are then added to the memory the attempts load).

Usage (from gtr2-drive-lap.py): t = SpeedTest(bounds, amp, tau, seed); t.tick(s, time) every loop; t.levels_for(k) for test lap k (0, 1, ...);
t.bad(region) when a lap slid or left the track there; t.lap_end(k) when it ends; t.trim() after the last."""
import numpy as np

from . import linetrial as LT

LAPS = 6          # two of the three-lap blocks
LEAST = 2         # laps a level and as-planned both need, to be compared
SPOILED = 0.015   # share of a lap: a lap this much slower than the test's own trend is left out


def spoiled(T, whole):
    """The timed laps that lost far more than any asked speed can (off the road, a spin, traffic): slower than the laps' own
    trend by more than SPOILED of a lap. The trend is the median of the slopes between laps, which one bad lap does not move."""
    out = np.zeros(len(T), bool)
    x = np.flatnonzero(whole)
    if len(x) < 3:
        return out
    tot = T[x].sum(axis=1)
    slope = np.median([(tot[b] - tot[a]) / (x[b] - x[a]) for a in range(len(x)) for b in range(a + 1, len(x))])
    res = tot - slope * x
    out[x] = res - np.median(res) > SPOILED * np.median(tot)
    return out


def judge(T, L, tau, refuse=None):
    """T: laps x regions, stretch times, s (NaN: not timed). L: laps x regions, the level driven, -1, 0 or 1. refuse: regions that may not go
    faster. Returns the level to keep per region. What a whole lap shares (fuel, tyres, grip) is taken out first, by each stretch's share of the lap."""
    T, L = np.array(T, float), np.asarray(L, int)
    laps, n = T.shape
    keep = np.zeros(n, int)
    whole = np.isfinite(T).all(axis=1)
    whole &= ~spoiled(T, whole)
    if whole.sum() < 2:
        return keep
    mean = T[whole].mean(axis=0)
    g = np.where(whole, np.nan_to_num(T).sum(axis=1) - mean.sum(), 0.0)
    x = np.arange(laps, dtype=float)
    g = np.where(whole, np.polyval(np.polyfit(x[whole], g[whole], 1), x), 0.0)      # the lap's trend only: a lap's own total holds the levels' effects
    D = T - mean - np.outer(g, mean / mean.sum())
    for j in range(n):
        y = D[:, j] + (D[:, j + 1] if j + 1 < n else 0.0)
        ok = whole & np.isfinite(y)
        at = {q: y[ok & (L[:, j] == q)] for q in (-1, 0, 1)}
        if len(at[0]) < LEAST:
            continue
        gain = {q: at[0].mean() - at[q].mean() for q in (-1, 1) if len(at[q]) >= LEAST and not (q > 0 and refuse is not None and refuse[j])}
        if gain:
            q = max(gain, key=gain.get)
            if gain[q] > tau:
                keep[j] = q
    return keep


class SpeedTest:
    def __init__(self, bounds, amp=0.015, tau=0.02, seed=1, base=None):
        """bounds: the n region starts and the end of the last region, lap distance in metres, rising. base: the
        factors an earlier test kept, by region; this test tries each level around them (a second round)."""
        self.bounds = [float(b) for b in bounds]
        self.n = len(self.bounds) - 1
        self.based = base is not None
        self.base = np.asarray(base, float) - 1.0 if self.based else np.zeros(self.n)
        self.amp, self.tau, self.seed = float(amp), float(tau), int(seed)
        self.T = np.full((LAPS, self.n), np.nan)
        self.L = np.array([self.levels_for(k) for k in range(LAPS)], int)
        self.refuse = np.zeros(self.n, bool)
        self.done = 0
        self._reset()

    def _reset(self):
        self.cross, self.prev = [], None

    def levels_for(self, k):
        """The level of each region on test lap k."""
        return LT.levels(self.seed, 3 + k, self.n).astype(int)

    def shift(self, k):
        """The share on top of the planned speed asked of each region on test lap k; on any other lap, the earlier test's alone."""
        return self.base + (self.amp * self.levels_for(k) if 0 <= k < LAPS else 0.0)

    def tick(self, s, t):
        """The time the lap distance passes each boundary, in order. A boundary is taken only if s is just beyond it: at the start of a lap the
        first loops can still read the end of the lap before."""
        i = len(self.cross)
        if i <= self.n:
            b = self.bounds[i]
            if b <= s < b + 100.0 and self.prev is not None and self.prev[0] < b:
                s0, t0 = self.prev
                self.cross.append(t0 + (t - t0) * (b - s0) / (s - s0))
        self.prev = (s, t)

    def bad(self, region, k):
        """Test lap k slid or left the track in `region`: it may not be asked faster, if this lap was a faster one there."""
        if 0 <= k < LAPS and self.L[k, region] > 0:
            self.refuse[region] = True

    def lap_end(self, k):
        """Test lap k has ended."""
        d = np.diff(self.cross)
        if 0 <= k < LAPS:
            self.T[k, :len(d)] = d
            self.done = max(self.done, k + 1)
        self._reset()

    def lap_drop(self):
        """A lap that is not a test lap has ended."""
        self._reset()

    def keep(self):
        return judge(self.T, self.L, self.tau, self.refuse)

    def trim(self):
        """The factor on the asked speed of each region; a second round stays within 3 % of the plan."""
        f = 1.0 + self.base + self.amp * self.keep()
        return np.clip(f, 0.97, 1.03) if self.based else f
