"""Early warning of a loss of control (plan M, M4-adapt): where the sideslip will be a moment from now, from its value and its rate.

A quantity of the car alone: no track position, no corner, nothing learned. Standard library only, a few additions per call.
Offline on 211 full logs (docs/optimum-implementation-plan-13.md, Results): warns before the sideslip passes 12 degrees. SHADOW USE ONLY so far:
nothing in the driver acts on it.

    sw = SlipWarning()
    warn, predicted = sw.update(t, vx, vz)      # the car-local velocity as the game gives it (vz negative forwards); predicted in degrees
"""
import math


class SlipWarning:
    HORIZON = 0.2       # s ahead
    LIMIT = 12.0        # degrees of predicted sideslip
    TAU = 0.05          # s, smoothing of the rate
    VMIN = 15.0         # m/s: below this the angle is not a useful signal
    GAP = 0.25          # s without a sample: start again
    RATE_MAX = 400.0    # degrees/s

    def __init__(self):
        self.clear()

    def clear(self):
        self.t = self.beta = None
        self.rate = 0.0

    def update(self, t, vx, vz):
        forward = -vz
        if forward < self.VMIN:
            self.clear()
            return False, 0.0
        beta = math.degrees(math.atan2(-vx, forward))
        if self.t is None or not 0.0 <= t - self.t < self.GAP:
            self.t, self.beta, self.rate = t, beta, 0.0
        elif t > self.t:
            raw = max(-self.RATE_MAX, min(self.RATE_MAX, (beta - self.beta) / (t - self.t)))
            self.rate += (1.0 - math.exp(-(t - self.t) / self.TAU)) * (raw - self.rate)
            self.t, self.beta = t, beta
        predicted = beta + self.HORIZON * self.rate
        return beta * self.rate > 0.0 and abs(predicted) > self.LIMIT, predicted      # only while the slide grows
