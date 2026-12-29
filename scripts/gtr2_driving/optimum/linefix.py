"""--optimum-line-fix: where the car keeps running outside its line in a turn, aim that far inside it.

The tracker reads its lookahead error from the body's heading, so a car cornering with sideslip settles off the line by an amount that grows with
speed: at Oschersleben 1.5 to 1.8 m outside in two fast turns with the front tyres under their peak, and the wide lift then takes the throttle.
This is iterative learning on the tracker's target position only (the line's heading and curvature, the speed plan and every judgement of the
error stay those of the intended line): once a lap, each 10 m of the line whose mean outside error is over OVER moves the target inward by GAIN
times the excess, at most CAP in all. No place is named; nothing is kept past the event.
"""

import numpy as np

BAND = 10.0         # m of line per bin
TURN = 400.0        # "outside" has a meaning under this radius, m (by the tracker's feedforward)
GAIN = 0.7
CAP = 1.5           # the target never moves further than this, m
SMOOTH = 5          # bins
NEAR = 3.0          # a larger error is an excursion, not the tracker's offset, m


class LineFix:
    def __init__(self, n, ds, over, wheelbase):
        self.M = max(SMOOTH, int(round(n * ds / BAND)))
        self.bin = np.arange(n) * self.M // n
        self.over = float(over)
        self.turn = wheelbase / TURN
        self.sh = np.zeros(self.M)          # the target's move by bin, along the sign of the tracker's error
        self.sum, self.cnt = np.zeros(self.M), np.zeros(self.M)
        self.applied = np.zeros(n)          # the move by path point that the tracker's target carries now

    def sample(self, i, e, turn):
        """e: the car's error from the intended line at path point i; turn: the tracker's feedforward there (e x turn > 0: inside)."""
        if abs(turn) <= self.turn or abs(e) > NEAR:
            return
        k = self.bin[i]
        self.cnt[k] += 1
        if e * turn < 0.0:
            self.sum[k] += e

    def lap(self):
        """One lap's samples into the move; True where it changed."""
        mean = self.sum / np.maximum(self.cnt, 1.0)
        excess = np.sign(mean) * np.maximum(np.abs(mean) - self.over, 0.0)
        self.sum[:], self.cnt[:] = 0.0, 0.0
        new = np.clip(self.sh - GAIN * excess, -CAP, CAP)
        changed = bool(np.abs(new - self.sh).max() > 1e-6)
        self.sh = new
        return changed

    def load(self, sh):
        self.sh = np.clip(np.asarray(sh, float), -CAP, CAP)

    def points(self):
        """The move by path point, smoothed around the closed lap; remembered as applied."""
        h = SMOOTH // 2
        m = np.convolve(np.r_[self.sh[-h:], self.sh, self.sh[:h]], np.ones(SMOOTH) / SMOOTH, mode="valid")
        self.applied = m[self.bin]
        return self.applied
