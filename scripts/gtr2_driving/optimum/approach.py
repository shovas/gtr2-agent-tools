r"""Practice works up from below (--optimum-approach START STEP, plan Passport change 6 and the review of 2026-12-26): one limit on the speed finally
asked of the car, for a plan that has never been driven. Whatever raises the plan (grip learner, corner learner, a section cut given back, blending,
a released scale), the ask stays within STEP of what was last driven at that place.

    a = Approach(s, v0, kappa, rid, decel, start=0.93, step=0.015)
    lon.set_ceiling(a.ceiling())                     # START of the plan in the corners, before anything is driven
    changed = a.sample(s_now, speed, lon.plan_at(s_now))      # every loop of a flying lap; trouble=True while the car slides or is off its path
    a.off(s_off)                                     # an off-track at lap distance s_off

v0 is the plan before anything learned. The lap is cut into cells of CELL metres; a cell's ratio c (asked speed / v0) starts at START. A pass of a cell
certifies what was asked there, but no more than SLACK over what the car did (a car well under the plan proves only its own speed), and c may then be
STEP over that; c never falls because the car was slow. Trouble (a slide or an excursion) is caused by the speed brought to it: the cells from BACK
metres before it are taken a step below what was asked there, at once, no lower than two steps under START, and those passes certify nothing; a cell in
trouble on two passes is held there. After an off-track the cells of its corner (and the one before, near its start) go a step below what was
asked there and stay. Only cornering points are capped; the braking into them follows at `decel`.

With `room` = (R, L), lack of room is trouble too: a cell passed with under R metres of track beside the car, L metres or more less than the most
it kept on an earlier pass. The distance from the planned line says nothing about this where the line itself runs near the edge. A place the line
always takes close to the edge is not flagged, having never had more.

With `grip` = DROP, a falling front grip reading is a warning before trouble (change 11): a cell's reading is the median load-weighted front grip off
the brake; the mean of its second and third flying passes is its reference; a later pass with the car at least FASTER over the reference speed and a
reading DROP under the reference takes the cell, and the cornering cells from BACK metres before it (the way into it), a step below what was
asked in them, and holds them (change 12). With `under` = U the fall counts only where the reading is also below U: a front tyre that
still reads well over the grip curve's peak has lost some margin, not the corner.

A cell in trouble twice is held for good, however many clean laps lie between. With `retry` = True a clean pass that certifies the speed that
failed (within RETRY) wipes that trouble: it was not the place's limit, so a hold needs a failure that comes back before the speed is made good.
An off-track and a grip warning still hold at once.

With `recheck` = True a hold that rests on the path error alone is looked at again (change 13): where the car later passed the same spot slower and
was off its line by the same amount, the speed was not the cause. Two such passes and the cells that error took down get their ceiling back, and only
a larger error counts there again. A slide, a shortage of room, a grip warning or an off-track on a cell keeps its hold for good.

With `faster` = STEP2 a cell climbs by the evidence (change 15): where the pass just certified kept within CLOSE metres of its line, left more than
MARGIN metres of road beside the car, followed what was asked (within SLACK), read no front grip fallen by half of DROP, and the cell has never been
in trouble, the next ceiling is STEP2 over it instead of STEP. Anything less, or not measured, gives the usual step.

A pass certifies a cell by that cell's own speed, so a braking zone can be certified faster and faster while the corner behind it gets slower. With
`carry` = X a cell the car gets X less out of than it once did, although asked at least as much, says the way into it is too fast: the cornering cells
from BACK metres before it go back to what was asked in them on that best pass, and are held.

Cells are certified one at a time, from whichever lap gave each most, so they can add up to a corner no lap ever drove: entry from one lap, a way
out that only a slower entry allowed. With `window` = X a corner is also judged whole, by its time from BACK metres before its first cornering point
to AFTER metres past its last (corners closer than that are one window). A pass X seconds or more slower than the best, with cells asked more than
on that best pass, sends those cells (they, not the rest, are what changed) back to what the best pass was asked, and takes back what was certified
over it. They may climb again; the same window slow a second time holds them.

Kept apart per cell: the operational ceiling (`c`), what was certified (`proven`, the highest so far, NaN: never), what the car did (`achieved`, the
highest share of v0), the conditions of the certifying pass, and whether a later incident speaks against it (`contradicted`). A lowered ceiling is not
evidence: `proven` only ever comes from a pass. Nothing here names a track or a corner, and nothing is kept beyond the event.
"""
import math
import numpy as np

LAT = 8.0         # m/s2: a point of the plan with less cornering than this is not capped (as linetrial.LAT)
CELL = 25.0       # m: the length of lap over which speed is certified and limited
NEED = 3          # cornering samples that make a pass of a cell, and they must come from at least half its cornering points
SLACK = 0.03      # a pass certifies at most this over the car's own speed (in corners the car runs at 0.99 of the ask, events 17 to 20)
AFTER = 150.0     # window: m past a corner's last cornering point over which it is timed
BACK = 100.0      # m: an off-track this close after a corner region's start is also the region before it; trouble reaches this far back
FASTER = 1.005    # a grip warning needs the car this much faster there than on the reference passes
GRIPS = 3         # grip readings that make a pass's reading
SLOWER = 0.01     # recheck: a later pass this much slower at the spot has tried the step down
SAME = 0.1        # recheck: m the path error may be smaller and still be the same error
GROWN = 0.2       # recheck: m it may be larger; past this it is a new trouble
AGAIN = 2         # recheck: such passes before a hold is withdrawn
RETRY = 0.005     # retry: a pass certifying this close under the speed that failed has made it good
USUAL = 2         # lift: passes of a corner region before its usual throttle cut is known
CLOSE = 1.0       # faster: m of path error, either side, under which the line was followed
MARGIN = 1.0      # faster: m of road beside the car over which there was room


class Approach:
    def __init__(self, s, v0, kappa, rid, decel, start, step, room=None, grip=None, recheck=False, faster=None, under=None, retry=False, lift=None, carry=None, window=None):
        self.s, self.v0 = np.asarray(s, float), np.asarray(v0, float)
        self.rid = np.asarray(rid, int)
        self.corner = self.v0 ** 2 * np.abs(np.asarray(kappa, float)) > LAT
        self.length = float(self.s[-1] - self.s[0] + np.mean(np.diff(self.s)))
        self.ds = np.append(np.diff(self.s), self.length - (self.s[-1] - self.s[0]))
        self.decel, self.step, self.start = float(decel), float(step), float(start)
        self.cell = np.minimum(((self.s - self.s[0]) // CELL).astype(int), self.cells(self.s) - 1)
        n = self.cells(self.s)
        pair = self.corner & np.roll(self.corner, -1)      # where a pass is sampled: between two cornering points
        self.pairs = np.bincount(self.cell[pair], minlength=n)
        for i in np.flatnonzero(self.corner & (self.pairs[self.cell] == 0)):      # a corner's end reaching into the next cell: limited and certified with its neighbour
            near = [int(self.cell[(i + d) % len(self.s)]) for d in (-1, -2, -3, -4, -5, 1, 2) if pair[(i + d) % len(self.s)]]
            if near:
                self.cell[i] = near[0]
            else:
                self.corner[i] = False      # a lone point: no cornering to certify
        self.c = np.full(n, float(start))
        self.proven = np.full(n, np.nan)      # the highest ratio certified by a pass
        self.achieved = np.full(n, np.nan)    # the highest share of v0 the car itself drove
        self.top = np.full(n, np.nan)         # the ratio asked on the latest pass
        self.when = [None] * n                # the conditions of the pass that certified `proven`
        self.held = np.zeros(n, bool)
        self.contradicted = np.zeros(n, bool)
        self.npass = np.zeros(n, int)         # passes of each cell so far
        self.troubled = np.full(n, -1)        # the pass of its last trouble
        self.retry = bool(retry)
        self.failed = np.full(n, np.nan)      # retry: the ratio asked on that pass
        self.redeemed = 0                     # retry: troubles wiped by a later clean pass, for the log
        self.lift = None if not lift else float(lift)      # s of full throttle
        self.region, self.cut, self.fired = None, 0.0, False      # lift, the region under way: throttle cut so far, stepped back
        self.cuts = [[] for _ in range(int(self.rid.max()) + 1)]      # lift: what each earlier pass of a region lost
        self.closed = set()                   # lift: the cells already passed in this region
        self.lifted = 0                       # lift: passes stepped back, for the log
        self.at, self.buf = None, []
        self.room = None if room is None else (float(room[0]), float(room[1]))
        self.roomy = np.full(n, np.nan)       # the most track an earlier pass kept beside the car at its tightest, m
        self.low = np.inf                     # the same on the pass under way
        self.tight = np.zeros(n, bool)        # cells once short of room
        self.drop = None if grip is None else float(grip)
        self.under = None if not under else float(under)
        self.gbuf = []                        # (front grip, share of v0) on the pass under way
        self.greads = [[] for _ in range(n)]  # the reference readings of each cell
        self.warned = np.zeros(n, bool)       # cells a falling grip reading stepped back
        self.warning = None                   # the latest: (cell, reference reading, reading)
        self.recheck = bool(recheck)
        self.cause = [None] * n               # why a cell was taken down: "path" (the path error alone) or "other"
        self.before = np.full(n, np.nan)      # its ceiling before the first step down from a path error
        self.source = np.full(n, -1)          # the cell where that path error was
        self.spot = {}                        # by that cell: the error and the car's share of v0 on its first pass, and the passes that agree
        self.tol = np.zeros(n)                # m of path error a place is known to have (0: none)
        self.peak, self.pace = 0.0, []        # the pass under way: its largest path error, the car's share of v0
        self.released = []                    # cells whose error was found not to be the speed's, for the log
        self.faster = None if not faster else float(faster)
        self.kept, self.measured = np.inf, False      # faster, on the pass under way: the least road beside the car, was the path error read
        self.bigger = 0                       # passes that earned the larger step, for the log
        self.carry = None if not carry else float(carry)
        self.best = np.full(n, np.nan)        # carry: the most the car has got out of each cell (share of v0)
        self.best_ask = np.full(n, np.nan)    # carry: what was asked on that pass
        self.into = [[] for _ in range(n)]    # carry: and what was asked on the way into the cell then, by cell
        self.lost = None                      # carry, the latest step back: (cell, best share, share now)
        self.window = None if not window else float(window)
        self.windows = self._windows() if self.window else []      # (from, to, cornering cells)
        self.entered = [None] * len(self.windows)                  # window: when the pass under way came in
        self.wbest = [None] * len(self.windows)                    # window: (seconds, asked by cell) of the best pass
        self.wpass = [0] * len(self.windows)
        self.wfail = [0] * len(self.windows)                       # window: slow passes that sent something back
        self.clock = None
        self.slow = None                      # window, the latest step back: (from, seconds now, best seconds)

    def _windows(self):
        out = []
        for i in np.flatnonzero(self.corner):
            x, k = float(self.s[i]), int(self.cell[i])
            if out and x - out[-1][1] <= AFTER:
                out[-1][1] = x
                out[-1][2].add(k)
            else:
                out.append([x, x, {k}])
        return [(a - BACK, b + AFTER, np.array(sorted(c))) for a, b, c in out]

    def _timed(self, s_now, t):
        """Times the pass of each window from the loop's clock. True when a ceiling was lowered."""
        lowered = False
        broken = self.clock is None or not 0.0 <= t - self.clock < 1.0      # a gap in the laps sampled: nothing under way can be timed
        self.clock = t
        for i, (a, b, _) in enumerate(self.windows):
            d = (s_now - a) % self.length
            if broken:
                self.entered[i] = None
            if d < b - a:
                if self.entered[i] is None and d < CELL:
                    self.entered[i] = t
            elif self.entered[i] is not None:
                if d - (b - a) < CELL:
                    lowered = self._whole(i, t - self.entered[i]) or lowered
                self.entered[i] = None
        return lowered

    def _whole(self, i, seconds):
        """A window just passed in `seconds`: keep it as the best, or send back what was asked more than on the best (held the second time).
        True when a ceiling was lowered."""
        a, _, cells = self.windows[i]
        asked = self.top[cells]
        self.wpass[i] += 1
        best = self.wbest[i]
        if best is None or seconds < best[0]:
            self.wbest[i] = (seconds, asked.copy())
            return False
        if self.wpass[i] < 3 or seconds < best[0] + self.window:      # (under 3: the first flying laps, still warming)
            return False
        more = np.isfinite(asked) & np.isfinite(best[1]) & (asked > best[1] + RETRY)
        lowered = False
        if not more.any():
            return False
        self.wfail[i] += 1
        for j, was in zip(cells[more], best[1][more]):
            if self.proven[j] > was + 1e-6:      # certified cell by cell, not borne out by the corner
                self.proven[j], self.contradicted[j] = float(was), True
            if self.c[j] > was + 1e-9:
                self.c[j], lowered = float(was), True
            if self.wfail[i] >= 2:
                self.held[j], self.cause[j] = True, "other"
        if lowered:
            self.slow = (float(a), float(seconds), float(best[0]))
        return lowered

    @staticmethod
    def cells(s):
        """The number of cells of a plan with these points."""
        s = np.asarray(s, float)
        return max(1, int(math.ceil((s[-1] - s[0] + float(np.mean(np.diff(s)))) / CELL - 1e-9)))

    @property
    def r(self):
        """The ceiling ratio by corner region (mean over its cornering cells), for the log."""
        out = np.full(int(self.rid.max()) + 1, self.start)
        for j in range(len(out)):
            m = self.corner & (self.rid == j)
            if m.any():
                out[j] = float(self.c[self.cell[m]].mean())
        return out

    def load(self, c):
        """The ceilings an earlier session of the event saved, by cell."""
        self.c = np.array(c, float)

    def index(self, s_now):
        return max(0, int(np.searchsorted(self.s, (s_now - self.s[0]) % self.length + self.s[0], "right")) - 1)

    def ratio(self):
        """The ceiling ratio at each plan point."""
        return self.c[self.cell]

    def ceiling(self):
        """The most the asked speed may be, at each point: v0 x c in the corners, the braking into them at `decel`, no limit elsewhere."""
        cap = np.where(self.corner, self.v0 * self.ratio(), np.inf)
        n = len(cap)
        for k in range(2 * n - 1, -1, -1):      # twice round: the braking for a corner just after the line starts before it
            i, j = k % n, (k + 1) % n
            cap[i] = min(cap[i], math.sqrt(cap[j] ** 2 + 2.0 * self.decel * self.ds[i]))
        return cap

    def _close(self, cond=None):
        """A pass of the cell just left: certify it, unless it was in trouble. True when its ceiling changed."""
        k, b = self.at, self.buf
        if k is None or len(b) < NEED or len({x[2] for x in b}) < 0.5 * self.pairs[k]:
            return False
        q, a = np.array(b, float).T[:2]
        self.top[k] = float(np.median(q))
        self.closed.add(k)
        trouble = self.troubled[k] == self.npass[k]
        self.npass[k] += 1
        if self.carry is not None and self._lost(k, float(self.top[k]), float(np.median(a))):
            return True
        if self.drop is not None and not self.held[k] and self._warns(k):
            return True
        if self.held[k] or trouble:
            return False
        was = self.c[k]
        cert = float(np.median(np.minimum(q, a * (1.0 + SLACK))))
        if not cert <= self.proven[k]:      # more than any pass before (or the first)
            self.proven[k], self.when[k] = cert, cond() if callable(cond) else cond
            self.contradicted[k] = False
        self.achieved[k] = np.fmax(self.achieved[k], float(np.median(a)))
        if self.retry and self.troubled[k] >= 0 and cert >= self.failed[k] * (1.0 - RETRY):
            self.troubled[k], self.redeemed = -1, self.redeemed + 1
        step = self.step
        if self.faster is not None and self._clear(k, q, a):
            step, self.bigger = self.faster, self.bigger + 1
        self.c[k] = max(was, cert * (1.0 + step))
        return abs(self.c[k] - was) > 1e-9

    def _clear(self, k, q, a):
        """The pass just certified showed room to spare: line followed, road left, the ask driven, grip as before, never any trouble here."""
        if not (self.measured and self.peak < CLOSE and MARGIN < self.kept < np.inf) or self.troubled[k] >= 0 or self.contradicted[k]:
            return False
        if float(np.median(a)) * (1.0 + SLACK) < float(np.median(q)):
            return False
        if self.drop is not None and len(self.greads[k]) == 2 and len(self.gbuf) >= GRIPS:
            if float(np.median(np.array(self.gbuf, float)[:, 0])) < float(np.mean(np.array(self.greads[k], float)[:, 0])) - 0.5 * self.drop:
                return False
        return True

    def _lost(self, k, q, a):
        """carry: the pass just left, asked q, got a out of the cell. Far less than the best pass got, asked as much: the way in goes back to what that
        pass was asked, and is held. True when a ceiling was lowered."""
        if not a <= self.best[k]:      # the best yet (or the first): keep how the way in was asked
            self.best[k], self.best_ask[k] = a, q
            self.into[k] = [(j, float(self.top[j])) for j in self._back(float(self.s[0]) + CELL * k) if np.isfinite(self.top[j])]
            return False
        if self.npass[k] < 3 or a >= self.best[k] * (1.0 - self.carry) or q < self.best_ask[k] * (1.0 - RETRY):
            return False      # (npass under 3: the first flying laps, still warming)
        lowered = False
        for j, was in self.into[k]:
            if self.c[j] > was + 1e-9:
                self.contradicted[j] = self.contradicted[j] or bool(self.proven[j] > was + 1e-6)
                self.c[j], lowered = was, True
            self.held[j], self.cause[j] = True, "other"
        if lowered:
            self.lost = (int(k), float(self.best[k]), float(a))
        return lowered

    def _warns(self, k):
        """The grip reading of the pass just left, kept or judged. True when it stepped the cell back."""
        if len(self.gbuf) < GRIPS or self.npass[k] < 2:      # the first flying pass says nothing: cold
            return False
        g, a = np.array(self.gbuf, float).T
        g, a = float(np.median(g)), float(np.mean(a))
        if len(self.greads[k]) < 2:
            self.greads[k].append((g, a))
            return False
        ref, at = np.mean(np.array(self.greads[k], float), axis=0)
        if a < at * FASTER or ref - g <= self.drop or self.under is not None and g >= self.under:
            return False
        top = self.top[k]
        new = float(min(self.c[k], max(top / (1.0 + self.step), self.start / (1.0 + self.step) ** 2)))
        self.contradicted[k] = self.contradicted[k] or bool(self.proven[k] >= top - 1e-6)
        lowered = new < self.c[k] - 1e-9
        self.c[k], self.held[k], self.warned[k], self.cause[k] = new, True, True, "other"
        self.warning = (int(k), float(ref), g)
        for j in self._back(float(self.s[0]) + CELL * k):      # the way into it: the car must arrive slower too
            if j == k or self.held[j]:
                continue
            was = self.top[j] if np.isfinite(self.top[j]) else self.c[j]
            less = float(min(self.c[j], max(was / (1.0 + self.step), self.start / (1.0 + self.step) ** 2)))
            self.contradicted[j] = self.contradicted[j] or bool(self.proven[j] >= was - 1e-6)
            lowered = lowered or less < self.c[j] - 1e-9
            self.c[j], self.held[j], self.cause[j] = less, True, "other"
        return lowered

    def _current(self):
        """The ratio asked so far on the pass under way (NaN: none)."""
        return float(np.median(np.array(self.buf, float)[:, 0])) if self.buf else np.nan

    def _back(self, s_now):
        """The cornering cells from BACK metres before lap distance s_now up to it."""
        d = (s_now - self.s + self.length / 2.0) % self.length - self.length / 2.0
        return sorted({int(k) for k in self.cell[self.corner & (d >= 0.0) & (d <= BACK)]})

    def throttle(self, s_now, seconds):
        """lift: `seconds` of full throttle the slide easing took in this loop at lap distance s_now. A pass of a corner region that loses `lift`
        more than that region usually does was completed by the throttle controller, not by the speed: its cornering cells count as trouble.
        True when a ceiling was lowered."""
        if self.lift is None:
            return False
        r = int(self.rid[self.index(s_now)])
        if r != self.region:
            if self.region is not None:
                self.cuts[self.region].append(self.cut)
            self.region, self.cut, self.fired, self.closed = r, 0.0, False, set()
        self.cut += float(seconds)
        if self.fired or len(self.cuts[r]) < USUAL or self.cut - float(np.median(self.cuts[r])) <= self.lift:
            return False
        self.fired, self.lifted = True, self.lifted + 1
        return self._take_down(s_now, cells=sorted({int(k) for k in self.cell[self.corner & (self.rid == r)]}))

    def _take_down(self, s_now, at=None, cells=None):
        """Trouble at s_now: the cells that brought the car there go a step below what was asked in them. True when a ceiling was lowered.
        at: the cell of a path error that is the only trouble (recheck), else None. cells: these cells instead of the ones just behind (lift)."""
        lowered = False
        if at is not None and at not in self.spot:
            self.spot[at] = {"err": None, "pace": None, "ok": 0, "done": False}
        for k in self._back(s_now) if cells is None else cells:
            if at is None:
                self.cause[k] = "other"      # a slide or a shortage of room here: nothing gives this back
            elif self.cause[k] is None:
                self.cause[k], self.before[k], self.source[k] = "path", self.c[k], at
            now = self.npass[k] - (1 if cells is not None and k in self.closed else 0)      # the pass of this cell that is in trouble
            if self.troubled[k] == now or self.held[k]:
                continue      # once a pass
            top = self._current() if k == self.at else self.top[k]
            top = top if np.isfinite(top) else self.c[k]
            if self.troubled[k] >= 0:
                self.held[k] = True      # twice: this place is at its limit
            self.troubled[k], self.failed[k] = now, top
            new = min(self.c[k], max(top / (1.0 + self.step), self.start / (1.0 + self.step) ** 2))
            lowered = lowered or new < self.c[k] - 1e-9
            self.contradicted[k] = self.contradicted[k] or bool(self.proven[k] >= top - 1e-6)      # a certified speed has now failed
            self.c[k] = new
        return lowered

    def _again(self, k):
        """The path error's spot, just passed: still there although the car was slower? Then give back what it took."""
        rec = self.spot.get(k)
        if rec is None or rec["done"] or not self.pace:
            return False
        pace = float(np.median(self.pace))
        if rec["err"] is None:      # the pass of the first flag
            rec["err"], rec["pace"] = self.peak, pace
            return False
        if not rec["err"] - SAME <= self.peak <= rec["err"] + GROWN:
            rec["ok"] = 0
        elif pace <= rec["pace"] * (1.0 - SLOWER):
            rec["ok"] += 1
        if rec["ok"] < AGAIN:
            return False
        rec["done"] = True
        for j in (k - 1, k, k + 1):
            self.tol[j % len(self.c)] = rec["err"] + GROWN
        back = [int(j) for j in np.flatnonzero(self.source == k) if self.cause[j] == "path"]
        for j in back:
            self.c[j], self.held[j] = max(self.c[j], self.before[j]), False
        self.released = back
        return bool(back)

    def sample(self, s_now, speed, plan, cond=None, trouble=False, room=None, grip=None, err=None, lone=False, t=None):
        """One loop at lap distance s_now: the car's speed and the speed asked of it. True when the ceiling changed.
        cond: the conditions now (a dict, or a function giving one), kept with a ratio this pass certifies. room: metres of track beside the car.
        grip: the load-weighted front grip reading, off the brake (None: braking, or not read).
        err: the path error, m, either side. lone: the path error is the only trouble now (`trouble` then comes from it).
        t: the loop's clock, s (window)."""
        i = self.index(s_now)
        k, changed = int(self.cell[i]), False
        if k != self.at:
            if self.recheck and self.at is not None:
                changed = self._again(self.at)
            changed = self._close(cond) or changed
            self.peak, self.pace = 0.0, []
            self.kept, self.measured = np.inf, False
            if self.at is not None and np.isfinite(self.low):
                self.roomy[self.at] = np.fmax(self.roomy[self.at], self.low)
            self.at, self.buf, self.low, self.gbuf = k, [], np.inf, []
        if self.corner[i] and self.corner[(i + 1) % len(self.s)]:      # between two capped points: towards an uncapped one the plan rises to the full speed
            base = float(np.interp(s_now % self.length, self.s, self.v0, period=self.length))      # v0 at the same place, as plan_at reads the plan
            self.buf.append((min(plan / base, float(self.c[k])), speed / base, i))      # never past the cell's own ceiling
        if self.drop is not None and grip is not None:
            self.gbuf.append((float(grip), speed / float(np.interp(s_now % self.length, self.s, self.v0, period=self.length))))
        if self.recheck:
            self.pace.append(speed / float(np.interp(s_now % self.length, self.s, self.v0, period=self.length)))
        if (self.recheck or self.faster is not None) and err is not None:
            self.peak, self.measured = max(self.peak, float(err)), True
            if lone and err <= self.tol[k]:      # the error this place is known to have (recheck; else 0): not the speed's
                trouble = False
        if self.faster is not None and room is not None:
            self.kept = min(self.kept, float(room))
        if self.room is not None and room is not None:
            self.low = min(self.low, float(room))
            if self.pairs[k] and room < self.room[0] and self.roomy[k] - room > self.room[1]:      # (NaN on a first pass: never)
                self.tight[k] = trouble = True
                lone = False
        if trouble:
            changed = self._take_down(s_now % self.length, k if lone and self.recheck else None) or changed
        if self.windows and t is not None:      # after the cell just left is closed: its ask is on record
            changed = self._timed(s_now % self.length, float(t)) or changed
        return changed

    def off(self, s_off):
        """An off-track: the cells of its corner region (and of the one before, near the start) go a step below what was asked there, and are held.
        True when a ceiling was lowered."""
        lowered = False
        regions = {int(self.rid[self.index(s_off)]), int(self.rid[self.index(s_off - BACK)])}
        now = self._current()
        for k in sorted({int(x) for x in self.cell[self.corner & np.isin(self.rid, list(regions))]}):
            top = now if k == self.at and np.isfinite(now) else self.top[k]
            top = top if np.isfinite(top) else self.c[k]
            new = float(min(self.c[k], top / (1.0 + self.step)))
            if np.isfinite(self.proven[k]):
                new = min(new, float(self.proven[k]))
                self.contradicted[k] = self.contradicted[k] or bool(self.proven[k] >= top - 1e-6)
            lowered = lowered or new < self.c[k] - 1e-9
            self.c[k], self.held[k], self.cause[k] = new, True, "other"
        if self.at is not None and self.held[self.at]:
            self.buf = []
        return lowered

    def state(self):
        """Why each cell's ceiling stands where it does, for the record (nothing drives by it): the ceiling, what was certified, asked last and
        driven, the passes, and a digit a cell for held, grip warning, shortage of room, trouble and a certified speed since spoken against; cause:
        p = taken down for the path error alone, o = for something else, . = never taken down. Cell k starts at s0 + k * cell."""
        flags = lambda a: "".join("1" if q else "0" for q in a)
        nums = lambda a: [round(float(q), 4) if np.isfinite(q) else None for q in a]
        return {"s0": float(self.s[0]), "cell": CELL, "c": nums(self.c), "proven": nums(self.proven), "asked": nums(self.top), "achieved": nums(self.achieved),
                "passes": [int(q) for q in self.npass], "corner": flags(self.pairs > 0), "held": flags(self.held), "warned": flags(self.warned),
                "tight": flags(self.tight), "troubled": flags(self.troubled >= 0), "contradicted": flags(self.contradicted),
                "cause": "".join({"path": "p", "other": "o"}.get(q, ".") for q in self.cause)}

    def demonstrated(self):
        """Per cell: None where no pass has certified anything, else the certified ratio, what the car did, the conditions of that pass and whether an
        incident has since spoken against it."""
        return [None if not np.isfinite(p) else dict(self.when[k] or {}, ratio=round(float(p), 4), achieved=round(float(self.achieved[k]), 4),
                                                       contradicted=bool(self.contradicted[k])) for k, p in enumerate(self.proven)]
