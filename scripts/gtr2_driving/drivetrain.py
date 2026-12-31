"""Clutch and gear decisions from the state of the car (plan 12 section 48): no track knowledge except the speed plan ahead, no timers as rules.

PedalOwner   one writer at a time on the clutch pedal; a later taker wins and the earlier one's writes are ignored.
LiveClutch   anti-stall: pedal position from wheel speed, gear, brake and spin (K34).
change_gain  seconds a gear change gains over keeping the gear, by driving both forward against the plan's next braking (K35).
"""
import math

import numpy as np

try:
    import cargears      # the driver has this folder on its path
except ImportError:
    from . import cargears

RPM = 9.5493


class PedalOwner:
    def __init__(self, write):
        self.write, self.token, self.name = write, 0, None

    def take(self, name):
        self.token += 1
        self.name = name
        return self.token

    def put(self, token, v):
        """-> False when somebody else has the pedal now (nothing is written)."""
        if token != self.token:
            return False
        self.write(v)
        return True

    def done(self, token):
        if token == self.token:
            self.name = None


LOOP = 0.0225      # s, the loop these shares were tuned at


def share(a, dt):
    """The share of a new reading a filter takes in dt seconds, for one tuned as `a` per LOOP: the same time constant at any loop rate."""
    return 1.0 - (1.0 - a) ** (max(0.0, min(dt, 0.2)) / LOOP)


class LiveClutch:
    """Pedal 0 (out) to 1 (in). In: the revs the driven wheels impose are about to fall under `safe` within LEAD s, or a spin. Out: they are HYST
    above it with the brake off and no spin. Wheels too slow for the gear: a lower gear is asked for; in 1st the car is launched on a slipping
    clutch once the engine has revs. It never lets the clutch out on wheels that would stall the engine, however long that takes."""
    LEAD, TAU, HYST, RAMP, LAUNCH = 0.25, 0.06, 1.1, 0.25, 1.0

    def __init__(self, safe):
        self.safe, self.state, self.pedal, self.why = safe, "out", 0.0, ""
        self.w, self.t, self.rate, self.since, self.asked = None, None, 0.0, 0.0, -9.0

    def _go(self, t, state, why=""):
        self.state, self.since, self.why = state, t, why

    def step(self, t, wheel, gear, ratios, rpm, limit, brake, duty, spin, speed, hold=False):
        """wheel: driven wheels rad/s; hold: the stuck-car recovery runs -> (pedal, a lower gear is wanted)"""
        dt = 0.0 if self.t is None else t - self.t
        if self.t is None or dt > 0.2:
            self.rate = 0.0
        elif dt > 0:      # the wheels' own deceleration: the revs' would jump at every gear change
            self.rate += ((wheel - self.w) / dt - self.rate) * min(1.0, dt / self.TAU)
        self.t, self.w = t, wheel
        if hold and gear >= 0 or gear == 0:      # between gears, or the recovery is changing down to reverse: leave the pedal where it is
            return self.pedal, False
        ratio = ratios[gear - 1] if gear >= 1 else ratios[0]
        now, ahead = wheel * ratio * RPM, max(0.0, wheel + self.LEAD * min(self.rate, 0.0)) * ratio * RPM
        low = ahead < self.safe and speed < 20.0
        down = False
        if self.state in ("out", "release"):
            if spin or low and (speed > 3.0 or self.state == "release"):
                self._go(t, "in", "a spin" if spin else "wheels about to pull the engine under %.0f" % self.safe)
        if self.state == "in":
            self.pedal = 1.0
            if t - self.since >= 0.08 and brake < 0.1 and not spin:
                if min(now, ahead) >= self.HYST * self.safe:
                    self._go(t, "release", self.why)
                elif gear > 1 and now * ratios[gear - 2] / ratio < 0.6 * limit and t - self.asked > 0.4 and t - self.since > 0.2:
                    self.asked, down = t, True
                elif abs(gear) == 1 and duty > 0.3 and rpm > 2500.0:
                    self._go(t, "launch", self.why)
        if self.state == "release":
            self.pedal = max(0.0, min(self.pedal, 1.0 - (t - self.since) / self.RAMP))
        elif self.state == "launch":
            if brake > 0.1 or rpm < 1500.0 and now < self.safe:      # a driver dips it again when the revs sag
                self._go(t, "in", self.why)
                self.pedal = 1.0
            else:      # bite at 0.75, then out; not past 0.35 before the wheels can carry the engine
                want = 0.75 - 0.75 * (t - self.since) / self.LAUNCH
                self.pedal = max(want, 0.0 if now >= self.HYST * self.safe else 0.35)
        if self.pedal <= 0.0 and self.state != "out":
            self._go(t, "out")
        return self.pedal, down


def change_gain(car, gear, to, speed, roll, loss, plan=None, mass=1265.0, cap=None, neutral=0.09, horizon=3.0, dt=0.05, inertia=0.315, limiter_cost=0.0):
    """Seconds gained at the end of the look-ahead by changing from `gear` to `to` now over staying in `gear`, both at full throttle.

    roll: revs per (m/s x ratio) with the wheels rolling; loss: deceleration without drive, m/s2 (measured live, so fuel, drag, slope and tyres are
    in it); cap: the most the tyres can add now, m/s2 (None: not limited); plan: (distances, speeds, lap length, distance now).
    The engine gives the energy of its falling revs to the car on a change up and takes it on a change down (inertia, kg m2). Where the plan
    brakes, both cars are held to its speed there, so a change made just before the brake shows only what it gained until then. After a change
    down the gear goes up again at the limiter, which costs its own interruption. limiter_cost: seconds a second on the limiter counts as: a driver with time before the brake takes the next
    gear rather than sit on the limiter, even when the clock hardly tells the two apart."""
    peak = None
    if plan is not None:
        ps, pv, length, s0 = plan
        n, step = len(pv), length / len(pv)
        i0 = int((s0 % length) / step)
    out = []
    for first in (gear, to):
        on = 0.0      # seconds on the limiter
        g, v, s, t, off, top, came = first, speed, 0.0, 0.0, neutral if first != gear else 0.0, 0.0, gear
        while t < horizon:
            r = roll * v * car["gears"][g - 1]
            if off > 0.0:
                a = -loss
                off -= dt
                if off <= 1e-9:
                    w0, w1 = (roll * v * car["gears"][k - 1] / RPM for k in (came, g))
                    v += 0.5 * inertia * (min(w0, car["limit"] / RPM) ** 2 - w1 * w1) / (mass * max(v, 5.0))
                if off < 0.0:      # the rest of this step drives
                    a = -loss + (cargears.torque(car, r) * car["gears"][g - 1] * roll / RPM / mass) * min(1.0, -off / dt) if r < car["limit"] else -loss
            elif r >= car["limit"]:
                a = -loss
                if to < gear and g < len(car["gears"]):
                    came, g, off = g, g + 1, neutral
            else:
                a = cargears.torque(car, r) * car["gears"][g - 1] * roll / RPM / mass
                a = (a if cap is None else min(a, cap)) - loss
            v1 = v + a * dt
            on += dt if off <= 0.0 and r >= 0.99 * car["limit"] and (plan is None or pv[(i0 + int(s / step)) % n] >= top - 1.0 or v1 < pv[(i0 + int(s / step)) % n]) else 0.0
            if r < car["limit"] <= roll * v1 * car["gears"][g - 1]:
                v1 = car["limit"] / (roll * car["gears"][g - 1]) + 1e-3
            if plan is not None:
                p = pv[(i0 + int((s + v * dt) / step)) % n]
                top = max(top, p)
                if p < top - 1.0:      # the plan is braking here
                    v1 = min(v1, p)
            s += 0.5 * (v + v1) * dt
            v, t = v1, t + dt
        out.append((s, v, on))
    return limiter_cost * (out[0][2] - out[1][2]) + (out[1][0] - out[0][0]) / max(out[0][1], 5.0) + (0.0 if plan is not None and abs(out[1][1] - out[0][1]) < 0.3 else (out[1][1] - out[0][1]) / max(out[0][1], 5.0) * 0.5)


def corner_gain(car, high, low, roll, loss, plan, neutral=0.09, horizon=3.0, dt=0.05, mass=1265.0):
    """Seconds gained by leaving a corner in gear `low` instead of `high`, both chosen under the brake before its slowest point (plan L K36).

    plan: (distances, speeds, lap length, the slowest point's distance). Neither car goes faster than the plan, so a lower gear gains only where
    the higher one is too weak to follow it. Each change up on the way costs its interruption."""
    ps, pv, length, s0 = plan
    n, step = len(pv), length / len(pv)
    i0 = int((s0 % length) / step)
    out = []
    for g in (high, low):
        v, s, t, off = pv[i0 % n], 0.0, 0.0, 0.0
        while t < horizon:
            r = roll * v * car["gears"][g - 1]
            if off > 0.0:
                a, off = -loss, off - dt
            elif r >= 0.985 * car["limit"] and g < len(car["gears"]):
                a, g, off = -loss, g + 1, neutral - dt
            else:
                a = cargears.torque(car, r) * car["gears"][g - 1] * roll / RPM / mass
                a -= loss
            v1 = min(v + a * dt, pv[(i0 + int((s + v * dt) / step)) % n])
            s, v, t = s + 0.5 * (v + v1) * dt, v1, t + dt
        out.append((s, v))
    return (out[1][0] - out[0][0]) / max(out[0][1], 5.0)

def drive_stay(car, gear, roll, loss, plan, v_top, dt=0.05, horizon=8.0, mass=1265.0):
    """Plan M: seconds gear `gear` is kept from a corner's slowest point until the car reaches `v_top` (where it runs out of revs), driving
    at full throttle with this gear's engine force, never faster than the plan. planned_stay reads the plan's speeds alone, which rise faster
    than the car can accelerate out of a slow corner, so it calls a gear used up that the car would hold for over twice as long.
    plan: (distances, speeds, lap length, the slowest point's distance). A braking zone before v_top returns 99 (no upshift follows)."""
    ps, pv, length, s0 = plan
    n, step = len(pv), length / len(pv)
    i0 = int((s0 % length) / step)
    v, s, t, top = pv[i0 % n], 0.0, 0.0, pv[i0 % n]
    while t < horizon:
        if v >= v_top:
            return t
        cap = pv[(i0 + int((s + v * dt) / step)) % n]
        if cap < top - 1.0:
            return 99.0
        a = cargears.torque(car, roll * v * car["gears"][gear - 1]) * car["gears"][gear - 1] * roll / RPM / mass - loss
        v1 = min(v + a * dt, cap)
        top = max(top, v1)
        s, v, t = s + 0.5 * (v + v1) * dt, v1, t + dt
    return 99.0


def exit_gain(car, high, low, roll, loss, path, drive, lat_max=24.0, decel=13.0, neutral=0.09, dt=0.02, mass=1265.0, reach=900.0, braking=6.0):
    """Seconds gained by leaving a corner in gear `low` instead of `high`, over the whole run to the next braking point.

    corner_gain holds both cars at the speed plan, which was saved early (under --optimum-approach's ceiling) and rises no faster than it was
    asked to, and it stops after 3 s and drops the speed gained. At Imola it gave 0.04 s for a 2nd that measured 0.24 to 0.42 s better. Here
    the plan says only where the run ends and what must not be exceeded there; the cars accelerate as their gear and the grip left allow.

    A forecast car that falls under half its starting speed is not believed, and corner_gain answers instead.

    path: (distances, speeds, curvature, lap length, the slowest point's distance, or one shortly before it). drive: (speeds, the car's largest
    forward acceleration at them). The run ends where the plan first falls `braking` m/s under its own maximum (at most `reach` m; a small dip in a curve is
    not braking: at 1 m/s one run ended after 25 m, before a straight of 650); within it the plan's
    speed, a corner's lateral limit (the slowest point's own lateral acceleration) and the braking into the end are the most either car may do."""
    ps, pv, kap, length, s0 = path
    n, step = len(pv), length / len(pv)
    i0 = int((s0 % length) / step)
    j = i0
    while (j - i0) * step <= 100.0 and pv[j % n] <= pv[i0 % n] + 1.0:      # a flat stretch is named by where it begins: its lowest point, before the speed rises again
        j += 1
    i0 = min(range(i0, j), key=lambda i: pv[i % n]) % n
    top, m = pv[i0], 1
    while m * step < reach and pv[(i0 + m) % n] >= top - braking:
        top = max(top, pv[(i0 + m) % n])
        m += 1
    lat = max(pv[i0] ** 2 * abs(kap[i0]), 8.0)
    while m > 1 and pv[(i0 + m - 1) % n] < top - 1.0:      # the run ends where the braking began, not where it had taken `braking` off
        m -= 1
    cap = [max(pv[(i0 + i) % n], math.sqrt(lat / max(abs(kap[(i0 + i) % n]), 1e-6))) for i in range(m)]
    cap[-1] = pv[(i0 + m - 1) % n]
    for i in range(m - 2, -1, -1):
        cap[i] = min(cap[i], math.sqrt(cap[i + 1] ** 2 + 2.0 * decel * step))
    end, times = (m - 1) * step, []
    for g in (high, low):
        v, s, t, off = pv[i0], 0.0, 0.0, 0.0
        while s < end and t < 30.0:
            r = roll * v * car["gears"][g - 1]
            i = min(int(s / step), m - 1)
            if off > 0.0:
                a, off = -loss, off - dt
            elif r >= 0.985 * car["limit"] and g < len(car["gears"]):
                a, g, off = -loss, g + 1, neutral - dt
            else:
                used = v * v * abs(kap[(i0 + i) % n]) / lat_max
                grip = float(np.interp(v, drive[0], drive[1])) * math.sqrt(max(1.0 - used * used, 0.09))      # a low gear cannot use more than the tyres have left
                a = min(cargears.torque(car, r) * car["gears"][g - 1] * roll / RPM / mass - loss, grip)
            v1 = min(v + a * dt, cap[min(int((s + v * dt) / step), m - 1)])
            if v1 < 0.5 * pv[i0]:      # no car at full throttle out of a corner slows to half: the loss (measured at speed, drag in it) is too much for this gear here
                return corner_gain(car, high, low, roll, loss, (ps, pv, length, path[4]), neutral=neutral, mass=mass)
            s, v, t = s + 0.5 * (v + v1) * dt, v1, t + dt
        times.append(t - (s - end) / max(v, 5.0))      # both timed to the same place
    return times[0] - times[1]
