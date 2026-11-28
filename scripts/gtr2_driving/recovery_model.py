"""Offline model of the stuck-car recovery trigger and phases in gtr2-drive-lap.py (--recover). A replica of the logic at the
driver's recovery block (stillness timer, reverse, forward, attempt limit, 90 s reset), with the same default thresholds, so the
conditions can be tested without the game. It does not drive the car and is not the game code: a change to the driver must be
mirrored here, and the in-game test is still the only proof that recovery works.

Usage in a test: m = RecoveryModel(); action = m.update(now, speed, x, z, herr, gear_reverse=False, t0=0.0)
Actions: None, "reverse" (start backing out), "forward" (reverse done, drive forward), "done" (back to normal), "give_up".
"""
import math


class RecoveryModel:
    def __init__(self, recover_after=2.0, recover_max=6, recover_dist=7.0, start_after=20.0, window=90.0):
        self.recover_after = recover_after
        self.recover_max = recover_max
        self.recover_dist = recover_dist
        self.start_after = start_after          # no recovery in the first 20 s of a run
        self.window = window                    # attempts count within 90 s of each other
        self.still = None                       # time the car first stopped (speed under 1 m/s), or None
        self.phase = None                       # None, "reverse", "forward"
        self.n = 0                              # attempts in the current trouble
        self.t_last = 0.0                       # time of the last attempt
        self.t = 0.0                            # start of the current phase
        self.x = self.z = 0.0                   # position at the start of the reverse phase

    def update(self, now, speed, x, z, herr, gear_reverse=False, t0=0.0):
        if speed < 1.0:
            if self.still is None:
                self.still = now
        else:
            self.still = None
        if self.n and self.phase is None and now - self.t_last > self.window:
            self.n = 0                          # the attempts count within one trouble only
        if self.phase is None:
            stuck_long_enough = self.still is not None and now - self.still > self.recover_after
            if stuck_long_enough and now - t0 > self.start_after and self.n < self.recover_max:
                self.phase = "reverse"
                self.n += 1
                self.t = self.t_last = now
                self.x, self.z = x, z
                return "reverse"
            if self.n >= self.recover_max and self.still is not None and now - self.still > self.recover_after and now - self.t_last <= self.window:
                return "give_up"
            return None
        if self.phase == "reverse":
            moved = math.hypot(x - self.x, z - self.z)
            limit = self.recover_dist * (2.0 if abs(herr) > 100.0 else 1.0)
            if moved > limit or now - self.t > 6.0:
                self.phase = "forward"
                self.t = now
                return "forward"
            if now - self.t > 9.0:              # the driver gives up on the reverse after 9 s
                self.phase = "forward"
                self.t = now
                return "forward"
            return None
        if self.phase == "forward":
            # the driver ends the forward phase when it is moving again, and clears the stillness
            if speed >= 1.0:
                self.phase = None
                self.still = None
                return "done"
            return None
        return None
