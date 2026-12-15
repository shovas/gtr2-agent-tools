r"""Slide provocation for the exploration sessions of step 2 (docs/third-model-plan.md): in one stretch of one corner the pedals are
overridden, a step harder each flying lap, until the rear slides; past a sideslip limit the driver gets its pedals back. Steering
is never touched. Exploration sessions are not evaluation and need the user's agreement. Standard library only.

kind "power": the throttle is at least the lap's level and the brake is off (power oversteer).
kind "brake": the throttle is off and the brake is at least the lap's level (trail braking; level 0 = a lift).
Nothing is overridden on the out lap, outside the stretch, above `vmax` or below `vmin`, while the car is hardly turning, after the pass
reached `abort_deg` of sideslip, past the last level, after any impact in the session, or on a second visit of the stretch in the same lap
(a lap's level is used once: the first session of 2026-12-06 spun the car at 9.6 m/s on a second visit, after it had left the track).
"""


class Provoker:
    def __init__(self, start, end, kind, levels, abort_deg=18.0, vmax=30.0, yaw_min=15.0, vmin=12.0):
        if kind not in ("power", "brake"):
            raise ValueError("kind is power or brake, not %r" % kind)
        if not 0.0 <= start < end:
            raise ValueError("the stretch needs 0 <= FROM < TO, got %s %s" % (start, end))
        if not levels or any(not 0.0 <= v <= 1.0 for v in levels):
            raise ValueError("levels are pedal positions from 0 to 1")
        self.start, self.end, self.kind, self.levels = start, end, kind, list(levels)
        self.abort_deg, self.vmax, self.yaw_min, self.vmin = abort_deg, vmax, yaw_min, vmin
        self.spent = set()       # laps whose level has been used
        self.now = None          # the pass in progress
        self.ignore_impacts = False      # --provoke-ignore-impacts: a known harmless seam strike does not end the provocation
        self.off = False         # set by an impact, for the rest of the session
        self.passes = []         # finished passes
        self._events = []

    def take_events(self):
        out, self._events = self._events, []
        return out

    def _finish(self):
        p, self.now = self.now, None
        if p is not None:
            self.passes.append(p)
            self.spent.add(p["lap"])
            self._events.append("lap %d level %.2f: overridden in %d loops, peak sideslip %.1f deg%s" % (
                p["lap"], p["level"], p["loops"], p["peak"], ", released at the limit" if p["aborted"] else ""))

    def update(self, lap, dist, speed, yawrate, beta, impacts, duty, brake):
        """lap: flying lap number (0 = out lap); yawrate deg/s; beta: sideslip deg. -> the (duty, brake) to use."""
        if impacts > 0 and not self.off and not self.ignore_impacts:
            self.off = True
            self._events.append("off for the rest of the session: impact")
        if not self.start <= dist <= self.end or (self.now is not None and lap != self.now["lap"]):
            self._finish()
        if not self.start <= dist <= self.end or self.off or not 1 <= lap <= len(self.levels) or lap in self.spent:
            return duty, brake
        if self.now is None:
            self.now = {"lap": lap, "level": self.levels[lap - 1], "loops": 0, "peak": 0.0, "aborted": False}
        p = self.now
        p["peak"] = max(p["peak"], abs(beta))
        if abs(beta) >= self.abort_deg and not p["aborted"]:
            p["aborted"] = True
            self._events.append("lap %d: sideslip %.1f deg, pedals handed back" % (lap, beta))
        if p["aborted"] or not self.vmin <= speed <= self.vmax or abs(yawrate) < self.yaw_min:
            return duty, brake
        p["loops"] += 1
        if self.kind == "power":
            return max(duty, p["level"]), 0.0
        return 0.0, max(brake, p["level"])
