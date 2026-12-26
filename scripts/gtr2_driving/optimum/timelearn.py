"""Plan M: learn each corner's planned speed from the time it takes, inside one event.

Purpose: a real driver tries a corner a little faster and a little slower and keeps what is quicker. Laps come in mirrored pairs: every corner
region is driven at its multiplier x (1 + delta) on one lap and x (1 - delta) on the other, the sign drawn at random per corner. After a pair
the multiplier of each corner steps towards the faster side (with `bold`, two steps when the pair's cost is beyond that many seconds; with `agree`, the
noise of a pair's time difference in seconds, two steps when the mean of at least two pairs says the same and is over two errors). The clock is not the only teacher: a probe that makes the car slide in a corner
(sideslip over `slide` degrees there) steps that corner away from that side, and it is not probed on that side again. One exception (measured
2026-12-22: 660 m slid on 12 of 13 laps with 470 m faster and 660 m slower, on 0 of 51 others): a slide on a slower probe where the requested
speed steps down from the corner before (for the first corner: the last corner of the lap before) by more than 1.5 probes comes from that step,
not from the corner, so nothing is closed and only that pair's time is not used. The bounds
lo and hi limit the learned multiplier; a probe may reach delta beyond them. The faster side has an earlier limit, set from the corner itself:
more than `margin` degrees over the median of its peaks on laps that were not faster there, kept between `warn` and `slide`. At the last corner
of Imola every learner session had a faster lap of 8 to 10 degrees before any spin, against about 6.5 on other laps.
Nor is every corner allowed the same rise: the speed asked for there is capped at 1 % above nominal for each `room` degrees between its normal peak
and `slide` (2026-12-22: practices voided where the multiplier climbed in corners with little margin). What follows a spin in the same lap, or a
large time loss in a pair, is its consequence: the corners after it are neither closed, stepped nor timed. Nothing is kept beyond the event (eventmem carries it from practice to qualifying).
Usage (from gtr2-drive-lap.py): tick(s, t, sideslip) every loop; lap_end(k) when trial lap k (0, 1, ...) ends; factor(rid, k, ds) for lap k's plan."""
import numpy as np

from . import linetrial as LT


def warmth(t, cold, ref):
    """How far the tyres at temperature `t` are from the state at practice's start (`cold`, 0) to the coolest state learning was done in (`ref`, 1)."""
    return float(np.clip((t - cold) / (ref - cold), 0.0, 1.0)) if ref > cold else 1.0


def warm_scaled(mult, w):
    """Multipliers with their increases above 1 applied only as far as the warmth `w`; slower corners stay as learned."""
    m = np.asarray(mult, float)
    return np.where(m > 1.0, 1.0 + w * (m - 1.0), m)


def where_faster_paid(rid, mult, ratio):
    """--optimum-brake-keep-learned: a plan change (ratio at each path point) only in the corners where practice did not find that more speed costs time:
    1 in the regions whose learned multiplier is under 1, ratio elsewhere."""
    return np.where(np.asarray(mult, float)[np.asarray(rid)] < 0.999, 1.0, np.asarray(ratio, float))


def pair_fit(hist, learned, up, curve=0.015, noise=0.03, mean=0.01, sd=0.02, hi=0.06):
    """--optimum-pair-fit: each corner's best speed from all of practice's lap pairs together, instead of the sum of their single steps.
    hist: [(multipliers a pair was driven around, its cost of 1 % more speed in s, NaN where not judged)]. The cost rises by about `curve` s for each 1 %
    (28 practices, 2026-12-24: 11 to 37 ms), so one pair says: best speed = its multiplier - cost / curve; pairs are averaged by their `noise` with a
    prior of `mean` more speed than planned, `sd` wide. A corner whose faster side a slide has closed (up False) is not raised over what was learned."""
    learned = np.asarray(learned, float)
    w = np.full(len(learned), 1.0 / sd ** 2)
    a = w * mean
    v = (0.01 * noise / curve) ** 2
    for m, e in hist:
        m, e = np.asarray(m, float), np.asarray(e, float)
        ok = np.isfinite(e)
        a = a + np.where(ok, (m - 1.0 - 0.01 * np.where(ok, e, 0.0) / curve) / v, 0.0)
        w = w + ok / v
    best = 1.0 + np.clip(a / w, -0.04, hi)
    return np.where(np.asarray(up, bool), best, np.minimum(best, learned))


def raised(mult, gain, to=0.0):
    """--optimum-corner-gain, --optimum-corner-gain-to: every corner's multiplier `gain` higher, but no corner taken over `to` by it (0: no ceiling) and none lowered by the ceiling."""
    m = np.asarray(mult, float)
    r = m * (1.0 + gain)
    return np.maximum(m, np.minimum(r, to)) if to > 0.0 and gain > 0.0 else r


class WideWatch:
    """--optimum-wide-back: how long the car ran wide (outside its path by more than the wide lift's distance) in each corner region of the warm-up
    lap. Practice learned its speeds on warm tyres; where the car runs wide for long now, they are too high for the tyres it has now: the wide lift
    takes the throttle away in mid-corner, and the corner costs more time than its speed brings."""
    def __init__(self, n, over):
        self.t, self.over, self.back, self.near = np.zeros(n), float(over), None, False

    def step(self, region, out, limit, dt):
        """out: metres outside the path (negative inside). Counts from the first moment the car is within half a metre of its path: until then it is
        still coming to it from the line the other follower drove up to the start line."""
        self.near = self.near or abs(out) < 0.5
        if self.back is None and self.near and out > limit:
            self.t[region] += max(0.0, min(dt, 0.1))

    def close(self):
        """The warm-up lap is over: the corners to take back, fixed for the session."""
        self.back = self.t > self.over
        return self.back

    def factor(self, x):
        """The multiplier of each corner region with the flagged corners `x` slower."""
        return 1.0 - x * self.back if self.back is not None else np.ones(len(self.t))


def note_tyre(state, lap, first, rear, changed):
    """Practice's rear tyre temperatures for warmth(): state["cold"] at the first pass seen on flying lap 1 (the tracker takes over on the start
    line, so no lap change is seen there), state["ref"] the lowest at the start of a learning lap (lap > first). True when a lap has just
    changed and both are known (time to save)."""
    if lap == 1 and "cold" not in state:
        state["cold"] = rear
    if not changed:
        return False
    if lap > first:
        state["ref"] = min(state.get("ref", rear), rear)
    return "cold" in state and "ref" in state


def held_factors(held, learned, cut):
    """--optimum-time-hold: the section factors for the second lap of a pair: those of its first lap, so that the two laps differ only in what is asked
    of the corners, but a cut after an incident applies at once. held: the first lap's; learned: after its lesson; cut: the sections with an incident."""
    return np.where(np.asarray(cut, bool), np.minimum(held, learned), np.asarray(held, float))


class CornerTimeLearner:
    def __init__(self, bounds, delta=0.02, step=0.01, lo=0.96, hi=1.04, thresh=0.01, max_diff=0.5, seed=1, slide=9.0, width=150.0, warn=7.5, margin=1.5, room=1.5, bold=0.0, agree=0.0):
        """bounds: the n region starts and the end of the last region, lap distance in metres, rising."""
        self.bounds = [float(b) for b in bounds]
        self.n = len(self.bounds) - 1
        self.delta, self.step, self.lo, self.hi, self.thresh, self.max_diff, self.seed = float(delta), float(step), float(lo), float(hi), float(thresh), float(max_diff), int(seed)
        self.slide, self.width, self.warn, self.margin, self.room = float(slide), float(width), float(warn), float(margin), float(room)
        self.bold = float(bold)      # a pair whose cost is beyond this moves two steps; 0 = never
        self.agree = float(agree)      # the noise of a pair's time difference, s, for two steps on agreement; 0 = never
        self.sum, self.weight, self.judged = np.zeros(self.n), np.zeros(self.n), np.zeros(self.n, int)      # per corner, over its judged pairs: cost x span^2, span^2, how many
        self.m = np.ones(self.n)
        self.up, self.down = np.ones(self.n, bool), np.ones(self.n, bool)      # which sides may still be probed and stepped to
        self.slid = np.zeros(self.n, bool)      # a slide in this pair: its time says nothing
        self.first = None      # (k, times) of a pair's first lap
        self.hist = []      # per judged pair: the multipliers it was driven around and its cost of delta more speed (pair_fit)
        self.around = np.ones(self.n)      # the multipliers at the first lap of the pair
        self.before = None      # the multipliers of the lap before this one, for the step into the first corner
        self.normal = [[] for _ in range(self.n)]      # per corner: the peak sideslip of complete laps that were not faster there
        self._reset()

    def _reset(self):
        self.cross, self.prev = [], None
        self.peak = np.zeros(self.n)      # the largest sideslip in each region this lap, degrees

    def reset_lap(self):
        """A lap that is not a trial lap has ended: keep only its peaks, as this corner's normal sideslip (not those of the out lap, which is slow)."""
        if len(self.cross) > self.n:
            after = self._after_spin(self.peak)
            for j in range(self.n):
                if self.peak[j] <= self.slide and not after[j]:      # a slide is not this corner's normal
                    self.normal[j].append(float(self.peak[j]))
        self.before = None
        self._reset()

    def _after_spin(self, peak):
        """The regions that follow a spin (sideslip over twice the slide limit) in the same lap."""
        spin = np.flatnonzero(peak > 2.0 * self.slide)
        return np.arange(self.n) > (spin[0] if len(spin) else self.n)

    def tick(self, s, t, slip=0.0):
        """Record the time the lap distance passes each boundary, in order. A boundary is taken only if s is just beyond it: at the start of a lap
        the first loops can still read the end of the lap before."""
        i = len(self.cross)
        if i <= self.n:
            b = self.bounds[i]
            if b <= s < b + 100.0 and self.prev is not None and self.prev[0] < b:
                s0, t0 = self.prev
                self.cross.append(t0 + (t - t0) * (b - s0) / (s - s0))
        self.prev = (s, t)
        if self.cross:
            j = min(len(self.cross) - 1, self.n - 1)
            self.peak[j] = max(self.peak[j], abs(slip))

    def times(self):
        """The region times of the lap so far, NaN where not completed."""
        out = np.full(self.n, np.nan)
        d = np.diff(self.cross)
        out[:len(d)] = d
        return out

    def signs(self, k):
        return LT.speed_signs(self.seed, k, self.n)

    def limits(self):
        """Per corner: the sideslip above which a faster probe counts as a slide."""
        return np.array([min(self.slide, max(self.warn, float(np.median(x)) + self.margin)) if x else self.slide for x in self.normal])

    def caps(self):
        """Per corner: the most the planned speed may be multiplied by, probe included, from the sideslip room of its normal laps."""
        return np.array([min(self.hi, max(1.0, 1.0 + 0.01 * (self.slide - float(np.median(x))) / self.room)) if x else self.hi for x in self.normal])

    def probe(self, k):
        """The signs lap k is driven with: those of signs(k), without the sides a slide has closed."""
        g = self.signs(k)
        g[((g > 0) & ~self.up) | ((g < 0) & ~self.down)] = 0.0
        for j in range(1, self.n):      # never ask for a step down of more than 1.5 probes from the corner before: it made the car slide (2026-12-22: 4 of 9 such laps at one place, 1.5 % otherwise)
            if g[j] < 0 and self.m[j - 1] * (1.0 + self.delta * g[j - 1]) - self.m[j] * (1.0 - self.delta) > 1.5 * self.delta:
                g[j] = 0.0
        return g

    def multipliers(self, k=None):
        """Per corner: lap k of the trial (perturbed), or with k None what has been learned (unperturbed)."""
        if k is None:
            return np.minimum(self.m, self.caps())
        return np.minimum(self.m * (1.0 + self.delta * self.probe(k)), self.caps())

    def extended(self, pairs, add):
        """The learned multipliers with `add` more on the corners that stepped towards faster at every one of `pairs` pairs (the most they allow),
        not above hi. For --optimum-time-alt: were the pairs too few there?"""
        return np.where(self.m >= 1.0 + pairs * self.step - 1e-4, np.minimum(self.m + add, self.hi), self.m)

    def shape(self, rid, mult, ds):
        """factor() for any multipliers."""
        return LT.speed_shape(rid, np.asarray(mult, float) - 1.0, 1.0, ds, self.width)

    def factor(self, rid, k, ds):
        """The factor on the planned speed at each point of the path for multipliers(k). The change between two corners is spread over `width`
        metres: a step over 50 m made the driver brake hard where a slower corner followed a faster one."""
        return LT.speed_shape(rid, self.multipliers(k) - 1.0, 1.0, ds, self.width)

    def void(self, rid, before, after):
        """The plan changed between the two laps of this pair for a reason of its own (a cut after an incident): the corners it touches are not timed.
        before, after: the section factors at each point of the path. Returns the corners."""
        hit = np.unique(np.asarray(rid)[np.abs(np.asarray(after, float) / np.asarray(before, float) - 1.0) > 1e-3])
        self.slid[hit] = True
        return hit

    def steps(self, j, e, span):
        """How many steps this judged pair moves corner j (e: cost of one probe faster, s; span: the difference asked, in probes)."""
        self.sum[j] += e * span ** 2
        self.weight[j] += span ** 2
        self.judged[j] += 1
        if self.bold and abs(e) > self.bold:
            return 2.0
        mean = self.sum[j] / self.weight[j]
        return 2.0 if self.agree and self.judged[j] > 1 and mean * e > 0.0 and abs(mean) > 2.0 * self.agree / np.sqrt(self.weight[j]) else 1.0

    def lap_end(self, k, held=None, noraise=None):
        """Trial lap k has ended. After the second lap of a pair: update; returns the per-corner time effect of +delta (s, NaN = not used), else None.
        held: corners whose plan was held back this lap (holdback.py): not driven as asked, so the pair says nothing about them.
        noraise: corners a limit does not allow up (the off cap's sections): they may still be lowered."""
        T, g_k, peak = self.times(), self.probe(k), self.peak
        stop = np.zeros(self.n, bool) if noraise is None else np.asarray(noraise, bool).copy()      # corners not raised by any route
        if held is not None:
            stop |= np.asarray(held, bool)
        applied = self.multipliers(k)
        prev = np.roll(applied, 1)      # the speed requested just before each corner
        prev[0] = self.before[-1] if self.before is not None else applied[0]
        self.before = applied
        self._reset()
        if k % 2 == 0:
            self.slid[:] = False
        after = self._after_spin(peak)
        over = np.where(g_k > 0, peak > self.limits(), peak > self.slide) & ~after
        self.slid |= after
        if held is not None:
            self.slid |= np.asarray(held, bool)
        for j in np.flatnonzero((g_k <= 0) & (peak <= self.slide) & ~after):
            self.normal[j].append(float(peak[j]))
        for j in np.flatnonzero(over & (g_k != 0)):      # this side made the car slide: step away from it and close it
            self.slid[j] = True
            if g_k[j] < 0 and prev[j] - applied[j] > 1.5 * self.delta:      # the step down from the corner before did it, not this corner
                continue
            (self.up if g_k[j] > 0 else self.down)[j] = False
            if not (g_k[j] < 0 and stop[j]):      # a slide on the slower side steps faster: not in a corner that may not rise
                self.m[j] = float(np.clip(self.m[j] - self.step * g_k[j], self.lo, self.hi))
        if k % 2 == 0:
            self.around = np.array(self.m)
            self.first = (k, T, g_k, applied)
            return None
        if self.first is None or self.first[0] != k - 1:
            return None
        d = self.first[1] - T      # lap a minus lap b
        span = (self.first[3] - applied) / self.delta      # the speeds actually asked for, a minus b, in probes: 2 with both sides open, less where one is closed or capped
        self.first = None
        use = np.abs(span) > 0.4
        e = np.where(use, d / np.where(use, span, 1.0), np.nan)      # positive: a delta faster planned speed cost time
        e[self.slid] = np.nan      # already answered by the slide
        big = np.flatnonzero(np.abs(np.nan_to_num(d)) > self.max_diff)
        if len(big):      # an incident: what follows it in the lap is its consequence
            e[big[0] + 1:] = np.nan
        kept = np.where(np.abs(np.nan_to_num(d)) > self.max_diff, np.nan, e)
        kept[stop & (np.nan_to_num(kept) < 0.0)] = np.nan      # no later fit raises them either
        self.hist.append((self.around.copy(), kept * 0.01 / self.delta))
        for j in range(self.n):
            if not np.isfinite(e[j]):
                continue
            if abs(d[j]) > self.max_diff:      # an incident: back off only if it was the faster-planned lap that lost
                if e[j] > 0 and self.down[j]:
                    self.m[j] -= self.step
                e[j] = np.nan
                continue
            size = self.step * self.steps(j, e[j], span[j])
            if e[j] < -self.thresh and self.up[j] and not stop[j]:
                self.m[j] += size
            elif e[j] > self.thresh and self.down[j]:
                self.m[j] -= size
        self.m = np.clip(self.m, self.lo, np.minimum(self.hi, self.caps()))
        return e
