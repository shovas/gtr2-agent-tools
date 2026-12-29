"""A car that goes nowhere, told by where it is and not by how fast it reads.

The recovery's first test is the speed under 1 m/s for --recover-after seconds. A car pushing against something in gear jitters around 1 m/s and
never passes it: on 2026-12-29 one sat for 8 minutes, 1 m from where it stopped, never under 1 m/s for more than 0.4 s, until the run timed out."""
import math

RADIUS = 3.0      # m: the car has gone nowhere while it stays this close to one spot...
AFTER = 6.0       # s: ...for this long (0.5 m/s straight ahead, slower than any crawl out of a gravel trap seen)
GAP = 1.0         # s: a longer break between two steps (a recovery under way, a pause) starts again


class StuckWatch:
    def __init__(self, radius=RADIUS, after=AFTER):
        self.radius, self.after = radius, after
        self.spot = self.since = self.last = None

    def step(self, t, x, z):
        """True once the car has stayed within `radius` of one spot for more than `after` seconds."""
        gap = self.last is not None and t - self.last > GAP
        self.last = t
        if gap or self.spot is None or math.hypot(x - self.spot[0], z - self.spot[1]) > self.radius:
            self.spot, self.since = (x, z), t
            return False
        return t - self.since > self.after
