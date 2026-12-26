r"""What a lap did not exercise teaches nothing upward (plan Passport, review of 2026-12-26, R1).

Speed learners raise a corner's planned speed from what practice shows. When anything between their plan and the speed finally asked of the car is
lower - an approach ceiling, a plan scale such as a cold-tyre margin - the car has not driven what they planned, and a car held slow reads as spare
grip. In control terms this is integrator wind-up: the surplus builds up unseen and arrives at once when the limit lifts (change 5, event 13;
change 6, events 15 and 16).

    h = Holdback(s, v0, kappa, rid)
    h.note(s_now, lon.raw[i], lon.v[i] * lon.scale, speed)   # every loop: the learners' plan, what is asked and the car, at i = h.index(s_now)
    held_corners = h.take_corners()                        # when the corner learner judges a lap
    held_sections = h.take_sections(n)                     # when the section learner does
    f = settle(f_new, f_driven, held_sections)             # nothing raised where held

One comparison covers every limit, whatever set it. Where the car was well under even the limited ask (approach.SLACK), the ask is not what holds it, and
nothing is counted: the limit there may stall for good (it rises only where followed), and would keep the whole section from learning. The off cap is a limit on a section factor itself: corners_in() gives the corner regions it
reaches, so that the corner learner does not raise them around it. Nothing here names a track, and nothing outlives the event.
"""
import numpy as np

from gtr2_driving.optimum.approach import LAT, SLACK

HOLD = 1.001      # the learners' plan over what is asked by more than this: held back
REACH = 50.0      # m: a section's factor counts this far into the next (--optimum-factor-blend 100)


def settle(new, driven, held):
    """The section factors to keep: `new` from the learners, but none above the one the lap was driven with where it was held back."""
    new, driven = np.asarray(new, float), np.asarray(driven, float)
    return np.where(np.asarray(held, bool), np.minimum(new, driven), new)


class Holdback:
    def __init__(self, s, v0, kappa, rid):
        self.s = np.asarray(s, float)
        self.rid = np.asarray(rid, int)
        self.corner = np.asarray(v0, float) ** 2 * np.abs(np.asarray(kappa, float)) > LAT      # only cornering points say anything about grip
        self.length = float(self.s[-1] - self.s[0] + np.mean(np.diff(self.s)))
        self.back_corner = np.zeros(int(self.rid.max()) + 1, bool)
        self.back_at = set()

    def index(self, s_now):
        return max(0, int(np.searchsorted(self.s, (s_now - self.s[0]) % self.length + self.s[0], "right")) - 1)

    def note(self, s_now, learned, asked, speed=None):
        """learned: the learners' plan at index(s_now); asked: the speed finally asked of the car there; speed: the car's."""
        i = self.index(s_now)
        if self.corner[i] and learned > asked * HOLD and (speed is None or speed >= asked * (1.0 - SLACK)):
            self.back_corner[int(self.rid[i])] = True
            self.back_at.add(float(self.s[i]))

    def take_corners(self):
        """The corner regions held back since the last call."""
        out = self.back_corner.copy()
        self.back_corner[:] = False
        return out

    def _sections(self, x, n, sec_len):
        return [min(max(int(q // sec_len), 0), n - 1) for q in (x - REACH, x, x + REACH)]

    def take_sections(self, n, sec_len=250.0):
        """The n sections whose factor counted where the plan was held back since the last call."""
        out = np.zeros(n, bool)
        for x in self.back_at:
            out[self._sections(x, n, sec_len)] = True
        self.back_at.clear()
        return out

    def corners_in(self, sections, sec_len=250.0):
        """The corner regions with a cornering point where the factor of one of `sections` (bool per section) counts."""
        sections = np.asarray(sections, bool)
        out = np.zeros(len(self.back_corner), bool)
        for i in np.flatnonzero(self.corner):
            if sections[self._sections(float(self.s[i]), len(sections), sec_len)].any():
                out[int(self.rid[i])] = True
        return out
