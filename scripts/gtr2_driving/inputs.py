r"""Human-like input models: how the steering wheel and the pedals move toward what the driver asks for. Used by gtr2-drive-lap.py (the
live axes, 100 Hz) and by the `horizon` model, which predicts the car through the same motion. Standard library only.

    Follower(vmax, amax, lo, hi).step(goal, dt)                         a hand with a speed and an acceleration limit
    RackModel(vmax, inertia, friction, stiction, wn, lo, hi).step(...)  a spring toward the goal on an inertia with friction

Full-lock fractions (steering -1..1, pedals 0..1) and seconds. In wheel mode the steering vmax is the hand speed over half the wheel's
range (1000 deg/s over 450 deg = 2.22 per second), not --analog-slew.
"""
import math


class Follower:
    """Moves a value toward a goal like a hand: speeds up (limited acceleration), then slows so it stops on the goal.
    Each tick the wanted speed is the largest one that can still be stopped in the remaining distance, capped at vmax; the
    speed itself changes by at most amax*dt. vmax <= 0 turns the smoothing off (the value follows the goal at once)."""
    def __init__(self, vmax, amax, lo, hi):
        self.vmax, self.amax, self.lo, self.hi, self.x, self.v = vmax, amax, lo, hi, 0.0, 0.0

    def step(self, goal, dt):
        goal = max(self.lo, min(self.hi, goal))
        if self.vmax <= 0:
            self.x = goal
            return goal
        err = goal - self.x
        want = math.copysign(min(self.vmax, math.sqrt(2.0 * self.amax * abs(err))), err)
        dv = self.amax * dt
        self.v += max(-dv, min(dv, want - self.v))
        self.x += self.v * dt
        if abs(goal - self.x) < 1e-3 and abs(self.v) < dv:
            self.x, self.v = goal, 0.0
        self.x = max(self.lo, min(self.hi, self.x))
        return self.x


class RackModel:
    """Steering as a hand driving a rack: a spring toward the goal (natural frequency wn/sqrt(inertia), damping ratio 0.9) acting on
    an inertia, with sliding friction that drains speed and a breakaway (stiction) threshold a push must exceed to start the wheel
    moving from rest. Speed is capped at vmax like the follower. Units are full-lock fractions and seconds."""
    def __init__(self, vmax, inertia, friction, stiction, wn, lo=-1.0, hi=1.0):
        self.vmax, self.fc, self.fs, self.lo, self.hi = vmax, friction, stiction, lo, hi
        self.wn = wn / math.sqrt(inertia)
        self.x = self.v = 0.0

    def step(self, goal, dt):
        goal = max(self.lo, min(self.hi, goal))
        drive = self.wn ** 2 * (goal - self.x) - 2.0 * 0.9 * self.wn * self.v
        if abs(self.v) < 1e-4 and abs(drive) <= self.fs:
            self.v = 0.0                          # stuck: the push does not break the friction away
        else:
            self.v += drive * dt
            drag = self.fc * dt                   # sliding friction opposes the motion and cannot reverse it
            self.v = math.copysign(max(0.0, abs(self.v) - drag), self.v)
            if self.vmax > 0:
                self.v = max(-self.vmax, min(self.vmax, self.v))
        self.x = max(self.lo, min(self.hi, self.x + self.v * dt))
        if self.x <= self.lo or self.x >= self.hi:
            self.v = 0.0
        return self.x
