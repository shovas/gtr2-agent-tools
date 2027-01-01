r"""Speed control of the `optimum` model: feedforward from the plan's acceleration plus speed feedback (plan G card 2j: the braking part;
plan C section 4.6).

    lon = Longitudinal(s_plan, v_plan, book)            # the plan's speed per metre of path; the car book gives the brake and drive limits
    pedal, info = lon.step(s, u)                         # pedal: positive throttle 0..1, negative brake 0..1 (horizon's plant convention)
At the preview point s + u TAU_P (pedal lag) the plan's acceleration a = (v_next^2 - v^2) / (2 ds); braking: pedal = -a / brake_cap(u), with
brake_cap the book's braking limit at full pedal (scale 1); drive: pedal = (a + drag u^2 / m) / (drive force(u) / m). Speed feedback K_V (v_plan
- u) and its integral (K_I) are added, and the result clipped to -1..1. The brake rises at the rack model's own rate (the input model is unchanged). Not yet: the
front lock guard from wheel rotation, the rear slip governor, the gear choice (in-game work, plan C 4.6).
"""
import math
import numpy as np

from . import _HERE  # noqa: F401

TAU_P = 0.15        # pedal lag, s (plan C start value)
K_V = 0.15          # pedal per m/s of speed error
K_I = 0.10          # pedal per (m/s x s) of integrated speed error: removes the offset between the book's drive model and the car (1.5 m/s on the
                    # plant before it); the integral is frozen while the pedal is saturated (anti-windup)
DT = 0.01
# plan H M1 (D3, 2026-12-10): measured deceleration against the game's brake pedal (g_brake), MC12 at Imola, straight braking (|lateral|
# under 4 m/s2, above 15 m/s), 2.7 million samples of 301 full logs, median d(speed)/dt per 0.1 of pedal. Total deceleration (drag and
# engine braking included, as the plan's own acceleration is). Concave; flat from 0.85 to 1.0 (12.5 then 12.1: the threshold); no lock seen.
BRAKE_MAP_DECEL = (0.0, 2.31, 4.97, 6.27, 8.10, 9.83, 10.40, 11.49, 12.52)
BRAKE_MAP_PEDAL = (0.0, 0.15, 0.25, 0.35, 0.45, 0.55, 0.65, 0.75, 0.85)


def axle_grip(wheels):
    """Plan L K14: the lower of the two axles' grip fractions, each the mean of its wheels weighted by load: a light inner wheel that slides
    counts for the little it carries, a sliding loaded wheel for nearly all. wheels: lf, rf, lr, rr with "grip" and "load". 1.0 with no load."""
    out = 1.0
    for pair in (wheels[:2], wheels[2:4]):
        w = [max(0.0, float(x["load"])) for x in pair]
        if sum(w) > 1.0:
            out = min(out, sum(a * float(x["grip"]) for a, x in zip(w, pair)) / sum(w))
    return out



class BumpHold:
    """Plan L K20: the grip the slip governor reads, with the slides a bump causes held back for a moment. When an axle starts to slide while it
    carries under `dip` of its own recent load (or did within `back` s), the tyres are light, not overpowered: the load, and the grip with it, is back
    before a pedal can act. That axle then counts as gripping for up to `hold` s from the start of the slide; a slide that lasts longer, or
    starts at normal load, is reported as it is. Plan M (2026-12-24): with `slip_max` only while the tail is straighter than that many degrees, and with
    `after` only until the load has been back (0.9 of the recent one) for that many seconds: the first form held a slide that went on under load
    in a turn, and left the track (L.46)."""
    def __init__(self, hold, grip_at, dip=0.7, tau=0.5, back=0.1, slip_max=0.0, after=0.0):
        self.hold, self.grip_at, self.dip, self.tau, self.back = hold, grip_at, dip, tau, back
        self.slip_max, self.after, self.loaded = slip_max, after, [0.0, 0.0]
        self.mean, self.light, self.slide, self.bump = [0.0, 0.0], [9.0, 9.0], [None, None], [False, False]

    def step(self, wheels, dt, slip=0.0):
        """slip: the rear axle's slip angle now, degrees."""
        dt, out = max(0.0, min(dt, 0.1)), 1.0
        for a, pair in enumerate((wheels[:2], wheels[2:4])):
            w = [max(0.0, float(x["load"])) for x in pair]
            n = sum(w)
            g = sum(p * float(x["grip"]) for p, x in zip(w, pair)) / n if n > 1.0 else 1.0
            self.mean[a] = self.mean[a] + (n - self.mean[a]) * min(1.0, dt / self.tau) if self.mean[a] > 0.0 else n
            self.light[a] = 0.0 if n < self.dip * self.mean[a] else self.light[a] + dt
            if g >= self.grip_at:
                self.slide[a] = None
            else:
                if self.slide[a] is None:
                    self.slide[a], self.bump[a], self.loaded[a] = 0.0, self.light[a] <= self.back, 0.0
                else:
                    self.slide[a] += dt
                self.loaded[a] = self.loaded[a] + dt if n >= 0.9 * self.mean[a] else 0.0
                if (self.slip_max > 0.0 and abs(slip) > self.slip_max) or (self.after > 0.0 and self.loaded[a] >= self.after):
                    self.bump[a] = False
                if self.bump[a] and self.slide[a] < self.hold:
                    g = 1.0
            out = min(out, g)
        return out


class ThrottleEase:
    """Plan L K18: how much of the asked throttle to pass on (0 to 1), eased off in proportion instead of cut to zero. The sliding axle's
    grip takes it from 1 to 0 over `band` centred on the governor's threshold, the distance wide over `wide_band` m centred on the wide
    lift's. It falls at once and comes back at `rate` a second, or, with the tail calm, at up to `back` a second as the axle's grip rises
    from the top of the band to 0.2 above it (K22: after a wheel goes light over a bump the grip is back long before the throttle was)."""
    def __init__(self, grip_at, band, wide_at=0.0, wide_band=0.5, rate=4.0, back=0.0, hold=0.0, margin=0.25, repeat=0.0):
        self.grip_at, self.band, self.wide_at, self.wide_band, self.rate = grip_at, band, wide_at, wide_band, rate
        self.back = max(back, rate)
        self.share = 1.0
        # plan M (hold > 0): a cut remembers the share that broke the axle loose; the share comes back fast only to that level less `margin`,
        # and above it at `hold` a second. At 2625-2685 m the ease cut to 0.1 and was back at full in 0.2 s, three times in 2 s (C4).
        self.hold, self.margin, self.ceil = hold, margin, 1.0
        # queue 39: holding back after every cut cost about 1 s a lap (cuts are routine at most exits); only a second cut within
        # `repeat` s, the pendulum, lowers the ceiling
        self.repeat, self.clock, self.last_cut = repeat, 0.0, -99.0

    def step(self, grip, wide, dt, calm=False):
        """grip: axle_grip(); wide: metres wide while still drifting out, else 0; calm: the tail is not swinging."""
        s = 0.5 + (grip - self.grip_at) / self.band
        if self.wide_at > 0.0:
            s = min(s, 0.5 - (wide - self.wide_at) / self.wide_band)
        rate = self.rate
        if calm:
            rate += (self.back - self.rate) * max(0.0, min(1.0, (grip - self.grip_at - self.band / 2) / 0.2))
        dt = max(0.0, min(dt, 0.1))
        s = max(0.0, min(1.0, s))
        if self.hold > 0.0:
            self.clock += dt
            if s < self.share - 0.3:      # a cut: the level held until now was too much for the axle
                if self.repeat <= 0.0 or self.clock - self.last_cut < self.repeat:
                    self.ceil = min(self.ceil, max(0.2, self.share - self.margin))
                self.last_cut = self.clock
            self.ceil = min(1.0, self.ceil + self.hold * dt)
            self.share = min(s, self.share + rate * dt, max(self.ceil, min(self.share, s)))
        else:
            self.share = min(s, self.share + rate * dt)
        return self.share


class UnwindGrip:
    """Plan L K25: the share of the drive throttle (0 to 1) the tyres have left while the car turns, for the unwind gate. The measured tyre
    curve (plan 12 section 27) has its largest side force at a grip fraction of 0.5 to 0.6 on both axles, so 0 at PEAK and 1 at `top`, from
    the worse axle: a sliding front runs wide, a sliding rear spins. Falls at once, rises at RATE a second.
    With `inside` set, that lower level serves as `top` while the car is on or inside its line, rising back to `top` as the car gets
    SPAN metres outside it (measured 2026-12-29: at slow exits, where the car has room, the throttle is free; in fast turns, where it
    already runs wide, it pushes further out and the wide lift takes it back)."""
    PEAK = 0.6
    RATE = 4.0
    SPAN = 0.5
    def __init__(self, top, inside=0.0):
        self.top, self.share = max(top, self.PEAK + 0.05), 0.0
        self.inside = max(inside, self.PEAK + 0.05) if inside > 0.0 else 0.0

    def step(self, front, rear, dt, out=0.0):
        """out: metres outside the line, now or about to be (0 on or inside it)."""
        top = self.top
        if self.inside > 0.0:
            top = self.inside + (self.top - self.inside) * max(0.0, min(1.0, out / self.SPAN))
        s = max(0.0, min(1.0, (min(front, rear) - self.PEAK) / (top - self.PEAK)))
        self.share = min(s, self.share + self.RATE * max(0.0, min(dt, 0.1)))
        return self.share


class EarlyThrottle:
    """Early exit throttle, kept only where it is not taken back (2026-12-29). Every corner region starts with the lower UnwindGrip level;
    when a pass in which that level added more than ADDED full-throttle seconds also had more than CUT seconds taken back by the throttle
    easing, the region goes back to the usual level for the rest of the session. Measured before building: the regions where early throttle
    gains (slow exits) have no easing at all; where it loses (a turn the car leaves wide) the easing takes 0.3 to 0.8 s of the same pass.
    The caller starts it on the second flying lap: cold tyres are eased on the first whatever the throttle level.
    blocked: regions that start as taken back (--optimum-early-throttle-below), one flag a region."""
    ADDED = 0.1
    CUT = 0.2
    def __init__(self, n, blocked=()):
        self.revoked, self.region, self.added, self.cut = [bool(x) for x in blocked] or [False] * n, None, 0.0, 0.0

    def step(self, region, added, cut):
        """region: the corner region the car is in; added, cut: this loop's seconds. Returns (this region is revoked, what was just revoked:
        (region, added, cut) or None)."""
        new = None
        if region != self.region:
            r = self.region
            if r is not None and not self.revoked[r] and self.added > self.ADDED and self.cut > self.CUT:
                self.revoked[r], new = True, (r, self.added, self.cut)
            self.region, self.added, self.cut = region, 0.0, 0.0
        self.added += added
        self.cut += cut
        return self.revoked[region], new


class Traction:
    """Plan L K43: the throttle both axles can take now, from forces instead of grip thresholds. The rear axle carries its side force and the drive
    within one friction circle; driving harder also takes load off the front axle, which must still carry its own side force, or the car runs
    wide. Loads and side forces are the wheels' own, measured live (an unloaded rear axle lowers the cap at once, its return raises it at
    RATE); the side force is scaled by `ease`, the share of the turn left once the pedal acts. Measured on 66 laps (plan 12 section 57):
    peak force over load 1.60 front, 1.55 rear; `margin` is the share of it to use. SHIFT: load moved per drive force (150 N per m/s2)."""
    MU_F, MU_R, SHIFT, DRAG, ROLL, TAU, RATE = 1.60, 1.55, 0.119, 0.572, 200.0, 0.04, 6.0

    def __init__(self, margin, mass=1259.0):
        self.margin, self.mass, self.cap, self.x, self.by = margin, mass, 0.0, None, ""

    @staticmethod
    def full_force(torque, ratio):
        """Drive force at full throttle (N), fitted on 96,716 samples (plan 12 section 56.5)."""
        return 2.217 * torque * ratio + 726.0

    def drive_room(self, load_f, side_f, load_r, side_r, now):
        """(largest drive force N, the axle that sets it); now: the drive force now."""
        rear = math.sqrt(max(0.0, (self.margin * self.MU_R * load_r) ** 2 - side_r ** 2))
        front = now + (load_f - side_f / (self.margin * self.MU_F)) / self.SHIFT
        return (rear, "rear") if rear < front else (front, "front")

    def step(self, wheels, accel, u, full, dt, ease=1.0):
        """wheels: lf, rf, lr, rr with load and lat (N); accel: forward m/s2; full: the engine's force at the wheels at full throttle (N)."""
        dt = max(0.0, min(dt, 0.1))
        w = [(max(0.0, float(x["load"])), float(x["lat"])) for x in wheels[:4]]
        y = [w[0][0] + w[1][0], abs(w[0][1] + w[1][1]), w[2][0] + w[3][0], abs(w[2][1] + w[3][1]), self.mass * accel + self.DRAG * u * u + self.ROLL]
        k = dt / (self.TAU + dt)
        self.x = y if self.x is None else [a + k * (b - a) for a, b in zip(self.x, y)]
        f, self.by = self.drive_room(self.x[0], ease * self.x[1], min(self.x[2], y[2]), ease * self.x[3], self.x[4])
        idle = -0.2 * full      # the engine brakes with about a fifth of its drive at a closed throttle; in between nearly linear
        c = max(0.0, min(1.0, (f - idle) / max(1.0, full - idle)))
        self.cap = min(c, self.cap + self.RATE * dt)
        return self.cap


class RoomPower:
    """Plan L K46: the hardest acceleration with which the car still fits on the track. Speed gained at an exit needs more side force at once
    (speed squared times curvature) while the drive takes load off the front axle; what the axle cannot give becomes drift to the outside.
    Over HORIZON s ahead: offset = now + drift * t + the side acceleration missing, integrated twice, and it must stay `keep` metres short of
    the edge. Where the exit is wide it limits nothing. Drift prediction checked on logged laps: correlation 0.84 at 0.5 s (plan 12 section 57)."""
    HORIZON, STEPS, TOP, TAU, STEER, BACK = 1.0, 10, 12.0, 0.05, 3.0, 1.0

    def __init__(self, keep, mass=1259.0, share_f=0.45):
        self.keep, self.mass, self.share_f, self.load_f, self.w, self.prev = keep, mass, share_f, None, 0.0, None

    def pedal(self, a, u, full):
        """The throttle that gives acceleration a (full: the engine's force at the wheels at full throttle, N)."""
        idle = -0.2 * full
        return max(0.0, min(1.0, (self.mass * a + Traction.DRAG * u * u + Traction.ROLL - idle) / max(1.0, full - idle)))

    def widest(self, a, u, out, curv, room, mu):
        """Least distance to spare (m) over the horizon with acceleration a; curv, room: at equal times ahead at the present speed."""
        h, y, w, spare = self.HORIZON / self.STEPS, out, self.w, 99.0
        cap = mu * max(0.0, self.load_f - 150.0 * a) / (self.mass * self.share_f)
        for j in range(self.STEPS):
            v = u + a * h * (j + 0.5)
            short = v * v * curv[j] - cap
            w = w + h * short if short > 0.0 else max(min(w, -self.BACK), w - h * min(self.STEER, -short))      # side force left over steers it back
            y += h * w
            spare = min(spare, room[j] - self.keep - y)
        return spare

    def step(self, load_f, u, out, curv, room, dt, mu=0.96 * 1.6):
        """out: metres off the path to the outside (negative inside). Returns the acceleration allowed, 0 to TOP m/s2."""
        k = dt / (self.TAU + dt) if dt > 0.0 else 0.0
        self.load_f = load_f if self.load_f is None else self.load_f + k * (load_f - self.load_f)
        if self.prev is not None and dt > 0.0:
            self.w += k * ((out - self.prev) / dt - self.w)
        self.prev = out
        if self.widest(self.TOP, u, out, curv, room, mu) >= 0.0:
            return self.TOP
        lo, hi = 0.0, self.TOP
        for _ in range(5):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if self.widest(mid, u, out, curv, room, mu) >= 0.0 else (lo, mid)
        return lo


def room_share(out, drift, room, horizon=0.5, band=0.8, keep=0.0):
    """Plan 12 section 59.3 (K47): the share of extra exit power allowed by the room predicted `horizon` s ahead. out: metres off the path to the
    outside now; drift: m/s outward; room: path to the edge on the outside. Offset plus drift predicts 0.5 s ahead with 0.32 m rms and 0.83 m at the
    99th percentile (98 laps of L.86, 2026-12-18), 1 s ahead only with 0.9 m: so half a second, and a band of the 99th percentile. 1 with `band` m to
    spare, 0 at the edge less `keep`."""
    spare = room - keep - (out + max(0.0, drift) * horizon)
    return max(0.0, min(1.0, spare / band))


class LightWheel:
    """Plan L K44: how fast the throttle may rise. With a driven wheel off the ground (under LIGHT of its axle's load) the other one carries the
    whole axle's side force and most of the drive, and the load comes back with a jolt. From then until both have carried at least FIRM of it
    for CALM s the throttle grows by SLOW a second only, after that by BACK a second until it is where the driver wants it. It never lowers
    the throttle."""
    LIGHT, FIRM, CALM, SLOW, BACK = 0.06, 0.25, 0.05, 1.0, 5.0

    def __init__(self):
        self.left, self.out, self.on = 0.0, 0.0, False

    def step(self, load_l, load_r, want, turning, dt):
        dt, n, low = max(0.0, min(dt, 0.1)), max(0.0, load_l) + max(0.0, load_r), min(load_l, load_r)
        if turning and (n < 100.0 or low < self.LIGHT * n):
            self.left, self.on = self.CALM, True
        elif self.left > 0.0 and n >= 100.0 and low >= self.FIRM * n or not turning:
            self.left = max(0.0, self.left - dt)
        self.out = min(want, max(0.0, self.out) + (self.SLOW if self.left > 0.0 else self.BACK) * dt) if self.on else want
        self.on = self.on and (self.left > 0.0 or self.out < want)
        return self.out


def wide_by_room(out, ahead, room, limit, keep):
    """Plan L K45: the metres wide the throttle easing should act on when the track has room. out: metres off the path to the outside; ahead: the
    same a moment from now with the present drift; room: path to the track's edge on that side, the least over the next half second; keep:
    what must stay between the car's centre and the edge. The easing starts near `limit` metres: where the edge is farther away than limit +
    keep it starts that much later, elsewhere as before. The path is a reference, the edge is the limit."""
    return min(out, max(out, ahead) - max(0.0, room - keep - limit))


class WideAhead:
    """Plan L K26: how far outside the path the car will be `ahead` seconds from now if it keeps drifting as it does (the drift smoothed over
    TAU s). The wide easing then starts while the car is still inside its limit, with a small cut, not after it, with a full one."""
    TAU = 0.1
    def __init__(self, ahead):
        self.ahead, self.out, self.turn, self.drift = ahead, None, 0, 0.0

    def step(self, e, turn, dt):
        """e: metres off the path; turn: the steering feedforward (its sign is the turn's). Returns the metres wide to act on: now plus the coming drift, 0 inside the path."""
        side = 1 if turn > 0.0 else -1
        out = -e * side
        if self.out is None or side != self.turn or dt > 0.2:
            self.drift = 0.0
        elif dt > 0.0:
            self.drift += ((out - self.out) / dt - self.drift) * min(1.0, dt / self.TAU)
        self.out, self.turn = out, side
        return max(0.0, out + self.ahead * max(0.0, self.drift)) if out > 0.0 else 0.0


def grip_factors(grip, gain, target, unloaded=False):
    """Plan J: section factors from the mean lowest front grip of each section (nan: the car never cornered hard there). Factor 1 + gain x
    (grip - target), 0.95 to 1.06. `unloaded` (plan L K30): a section without hard cornering has its grip to spare and counts as grip 1, not as
    factor 1; its plan speed only matters where the car brakes there."""
    g = np.asarray(grip, float)
    f = np.clip(1.0 + gain * (np.nan_to_num(g, nan=1.0 if unloaded else target) - target), 0.95, 1.06)
    return f


def off_cap(cap, f, s_off, cut, sec_len=250.0, back=100.0):
    """--optimum-learn-off-cap: an off-track at lap distance `s_off` holds its section (and the one before, if it came within `back` metres of the
    section's start) `cut` below the factor it was driven with, for the rest of the event. Returns the new ceiling per section."""
    cap, f = np.array(cap, float), np.asarray(f, float)
    for i in {min(int(s_off // sec_len), len(f) - 1), min(int((s_off - back) // sec_len), len(f) - 1) % len(f)}:
        cap[i] = min(cap[i], f[i] * (1.0 - cut))
    return cap


class LearnedGain:
    """Plan L K32, fifth form: what the sustained-grip learning adds to the grip plan, per section, kept apart from what an incident takes away.

    The gain is a factor on the grip plan of the moment, so the plan's own rises and falls both come through. An incident in a section undoes
    the section's latest raise and cuts it by CUT; each lap without one gives back BACK of what is still cut, so one noisy lap does not slow
    the rest of the session, while incidents on lap after lap add up."""
    CUT = 0.03
    BACK = 0.5
    FLOOR = 0.9

    def __init__(self, n):
        self.gain = np.ones(n)
        self.before = np.ones(n)        # the gain before the latest raise
        self.keep = np.ones(n)          # what the incidents leave

    def incidents(self, bad, hold=None):
        bad = np.asarray(bad, bool)
        self.gain = np.where(bad, np.minimum(self.gain, self.before), self.gain)
        back = 1.0 - (1.0 - self.keep) * (1.0 - self.BACK)
        if hold is not None:      # a lap held back did not drive the cut speed: it gives nothing back (event 20: the held keep rose unseen, then arrived at once)
            back = np.where(np.asarray(hold, bool), self.keep, back)
        self.keep = np.where(bad, np.maximum(self.keep * (1.0 - self.CUT), self.FLOOR), back)

    def learn(self, plan, bad, step, hold=None):
        """plan: the grip plan's factors now; step(factors) -> the factors after this lap's evidence. Returns the factors to drive.
        hold: sections this lap says nothing upward about (--optimum-approach held them back); no incident, only no raise and no cut given back."""
        plan = np.asarray(plan, float)
        self.incidents(bad, hold)
        base = plan * self.gain
        new = np.asarray(step(base), float)
        new = np.where(np.asarray(bad, bool), np.minimum(new, base), new)      # no raise on a lap with an incident
        if hold is not None:
            new = np.where(np.asarray(hold, bool), np.minimum(new, base), new)
        self.before = self.gain
        self.gain = new / plan
        return new * self.keep


class UpsetLap:
    """Plan M (--optimum-learn-skip-off): is this lap fit to learn from? After an off-track or a stop the car drives on dirty, overheated tyres and slides in
    corners that are not too fast (2026-12-23: a spin on practice lap 8 and an off on lap 9 cut five sections by 3 to 4 %, and qualifying, on new tyres, was
    0.65 s slower for it). A lap with an off, and the lap after one, teach nothing; only the section where the trouble began on a lap that started well is cut."""
    def __init__(self):
        self.off, self.after, self.where = False, False, None

    def trouble(self, sec):
        """An off-track or a recovery has begun in section sec."""
        if not self.off:
            self.off, self.where = True, int(sec)

    def lap_end(self, n):
        """None: the lap teaches as usual. Else the sections (n, bool) to cut, and nothing more is learned from it."""
        cut = None
        if self.off or self.after:
            cut = np.zeros(n, bool)
            if self.off and not self.after:
                cut[min(self.where, n - 1)] = True
        self.after, self.off, self.where = self.off, False, None
        return cut


def edge_room(e, i, sides):
    """Plan L K42: metres of track left beside the car, e metres off path point i (the tracker's sign: + towards the right). sides: the path's
    (room_l, room_r). Without them 0.0: every path error counts, as before. Being off the line is no danger where the track is wide: the
    car turning in 2 m early at 2575 m has 6 m left on that side."""
    if sides is None:
        return 0.0
    return float(sides[1][i] if e > 0.0 else sides[0][i]) - abs(e)


def off_line(e, turn, i, sides, err, err_room, outside_only=False):
    """Does the path error mark an excursion: over `err`, with under `err_room` metres of track left on that side (0: whatever is left). `turn` is
    the path's steering (the tracker's delta_ff, sign as e's: e x turn > 0 is inside the turn). With outside_only an error inside the turn does
    not count: the car is turning more than the line asks, and less speed does not mend that. A slide is judged apart."""
    return abs(e) > err and (err_room <= 0.0 or edge_room(e, i, sides) < err_room) and not (outside_only and e * turn > 0.0)


class SlideTimer:
    """Plan L K38: how long one slide has lasted, s: an axle's load-weighted grip under LOW without a break, off the brake, inside one section.
    The rear counts only off the power: wheelspin at an exit is the throttle's matter, not the corner speed's. It replaces a count of control
    loops added up over the section (10 loops, whatever the loop's rate), which cut the 3140 m corner on every lap with no slide there."""
    LOW = 0.5

    def __init__(self):
        self.t = self.sec = None
        self.held = 0.0

    def step(self, t, sec, front, rear, power, braking):
        on = not braking and (front < self.LOW or (rear < self.LOW and not power))
        self.held = self.held + (t - self.t) if on and self.t is not None and sec == self.sec and 0.0 <= t - self.t < 0.1 else 0.0
        self.t, self.sec = (t if on else None), sec
        return self.held


class SustainedGrip:
    """Plan L K32: the grip each axle keeps for at least SPAN seconds of cornering, per section and lap. One low reading (a wheel off the
    ground over a kerb) says nothing about the corner; the load-weighted mean over SPAN does. The rear counts only off the power: wheelspin
    at an exit is the throttle's matter, not the speed plan's. learn() moves a section's factor a little each lap towards the target grip,
    up only where both axles were observed (NEED readings each) and both showed more than `target`, down where either fell under `low`,
    unchanged otherwise: a missing axle is no evidence of spare grip. A window stays inside one section, one direction of cornering, off the
    brakes throughout, and with both wheels of the axle together on the ground (over AIR of the axle's usual load).
    Under power the rear's reading is a lower bound: the drive only takes
    side grip away. Above UNDER (side force peaks near 0.6) it proves spare grip, below it says nothing; a section without
    sustained cornering off the brakes keeps its factor (no evidence: grip left while braking belongs to the braking, L.63).
    `corner` marks the sections that hold a corner minimum of the plan; only they move: the speed of any other section only sets how fast the
    car arrives at the next corner (L.67).
    `drive` (plan L K41): also no raise where the rear under power went under UNDER. Off the power that axle shows plenty of grip while the
    exit already uses all of it; the last corner of Imola was raised lap after lap that way and got slower (L.84)."""
    SPAN, LAT, STEP, LOW, HIGH, NEED, AIR, UNDER = 0.3, 7.0, 0.015, 0.95, 1.12, 5, 0.25, 0.70
    def __init__(self, n, corner=None, drive=False):
        self.drive = drive
        self.q, self.low, self.count, self.usual = [], np.full((n, 2), np.nan), np.zeros((n, 3), int), None
        self.power = np.full(n, np.nan)
        self.corner = np.ones(n, bool) if corner is None else np.asarray(corner, bool)

    def step(self, t, sec, wheels, lat, power, braking=False):
        """t: s; sec: the section; wheels: telemetry (lf, rf, lr, rr); lat: m/s2; power: the throttle is open past half; braking: the brake is on."""
        w = [max(float(x["load"]), 0.0) for x in wheels]
        g = [a * float(x["grip"]) for a, x in zip(w, wheels)]
        ax = np.array([w[0] + w[1], w[2] + w[3]])
        dt = t - self.q[-1][0] if self.q else 0.0
        self.usual = ax if self.usual is None else self.usual + (ax - self.usual) * min(max(dt, 0.0), 0.1) / 3.0
        if self.q and (not 0.0 <= dt < 0.1 or sec != self.sec or lat * self.q[-1][5] < 0.0):
            self.q = []
        self.sec = sec
        self.q.append((t, g[0] + g[1], ax[0], g[2] + g[3], ax[1], lat, power, braking, ax[0] < self.AIR * self.usual[0], ax[1] < self.AIR * self.usual[1]))
        while t - self.q[0][0] > self.SPAN:
            self.q.pop(0)
        if t - self.q[0][0] < 0.8 * self.SPAN:
            return
        a = np.array(self.q, float).mean(0)
        if abs(a[5]) < self.LAT or a[7] > 0.0:
            return
        if a[2] > 1.0 and a[8] == 0.0:
            self.low[sec, 0] = np.fmin(self.low[sec, 0], a[1] / a[2])
            self.count[sec, 0] += 1
        if a[4] > 1.0 and a[6] == 0.0 and a[9] == 0.0:
            self.low[sec, 1] = np.fmin(self.low[sec, 1], a[3] / a[4])
            self.count[sec, 1] += 1
        elif a[4] > 1.0 and a[9] == 0.0:
            self.power[sec] = np.fmin(self.power[sec], a[3] / a[4])
            self.count[sec, 2] += 1

    def clear(self):
        self.low[:], self.power[:], self.count[:] = np.nan, np.nan, 0

    def learn(self, f, gain, target, low=None):
        """The new factors after a lap, and the readings used (nan: no evidence); starts the next lap's readings."""
        seen = np.where(self.count[:, :2] >= self.NEED, self.low, np.nan)
        spare = np.isnan(seen[:, 1]) & (self.count[:, 2] >= self.NEED) & (self.power > self.UNDER)
        seen[:, 1] = np.where(spare, np.inf, seen[:, 1])
        g = np.fmin(seen[:, 0], seen[:, 1])
        both = ~np.isnan(seen).any(1)
        if self.drive:
            both &= ~((self.count[:, 2] >= self.NEED) & (self.power <= self.UNDER))
        self.clear()
        up, down = np.nan_to_num(np.maximum(g - target, 0.0)), np.nan_to_num(np.minimum(g - (target if low is None else low), 0.0))
        e = self.corner * (up * both + down)
        return np.clip(f + np.clip(gain * e, -self.STEP, self.STEP), self.LOW, self.HIGH), g


def turn_preview(tau, tau_turn, lat, lat_max):
    """Plan L K31: the pedal preview (s), tau in a straight line and tau_turn from half the lateral limit up. The short preview gives back the
    brake's delay; while turning in, the rear axle has no grip left for the later braking (L.61)."""
    return tau + (tau_turn - tau) * min(1.0, abs(lat) / max(0.5 * lat_max, 1.0))


class TailSwing:
    """Plan L K21: a tail that swings from side to side is not settled, however good the grip reads as it passes through straight (L.47 fed
    0.6 to 1.0 of throttle into seven seconds of growing swings). step() is True from the second reversal of the rear slip angle past
    `limit` degrees (each within `gap` s of the last) until its decaying peak is under `calm` degrees.
    With `yaw` > 0 it is also True while a reversal is under way: the last swing past `limit` under `gap` s ago and the car yawing faster than
    `yaw` rad/s towards the other side. There the slip angle passes through nothing and the throttle came back full, feeding the next swing."""
    THROTTLE = 0.3
    REAR = 1.3          # m from the car's origin to the rear axle
    def __init__(self, limit=5.0, gap=1.0, calm=3.0, tau=0.5, yaw=0.0):
        self.limit, self.gap, self.calm, self.tau, self.yaw = limit, gap, calm, tau, yaw
        self.side, self.t_side, self.n, self.peak, self.t, self.on = 0, -1e9, 0, 0.0, None, False

    def step(self, t, v_lat, yawrate, speed):
        """t: s; v_lat: the car's sideways speed, m/s, and yawrate: rad/s, both in the game's signs; speed: m/s."""
        dt = 0.0 if self.t is None else max(0.0, min(t - self.t, 0.1))
        self.t = t
        a = math.degrees(math.atan2(v_lat + self.REAR * yawrate, max(speed, 8.0)))
        self.peak = max(abs(a), self.peak * math.exp(-dt / self.tau))
        if t - self.t_side > self.gap:
            self.n, self.side = 0, 0
        if abs(a) > self.limit and speed > 15.0:
            side = 1 if a > 0.0 else -1
            self.n += self.side != 0 and side != self.side
            self.side, self.t_side = side, t
        if self.n >= 2:
            self.on = True
        if self.on and self.peak < self.calm:
            self.on, self.n = False, 0
        if self.on or not self.yaw:
            return self.on
        return bool(self.side and t - self.t_side <= self.gap and speed > 15.0 and abs(yawrate) > self.yaw and (yawrate > 0.0) == (self.side < 0))


class Longitudinal:
    def __init__(self, s_plan, v_plan, book, tau=TAU_P, kv=K_V, ki=K_I):
        self.s = np.asarray(s_plan, float)
        self.ceil = None      # --optimum-approach: the most the plan may be at each point; whatever sets v, it is held under this
        self.probe = None      # --optimum-speed-probe: a factor on the speed asked at each point, applied after the ceiling
        self.v = np.asarray(v_plan, float)
        self.ds = float(np.mean(np.diff(self.s)))
        G = book.ggv(grip=1.0)
        self.gv, self.brake_cap, self.drive = G["v"], -G["ax_brake"], G["ax_drive"]
        self.m = book.mass()
        self.drag = book.aero(0.05)[1]
        self.tau, self.kv, self.ki = tau, kv, ki
        self.integral = 0.0
        self.guard_lat = 0.0        # plan H: > 0 = the guard uses the friction ellipse with this lateral limit, m/s2 (needs self.kappa)
        self.kappa = None
        self.guard_decel = 0.0      # plan H C7 (first version): > 0 = the braking-feasibility guard's deceleration, m/s2 (0 = off)
        self.guard_n = 0
        self.guard_margin = 0.0
        self.guard_envelope = False  # plan H: the envelope form of the guard (over the rebuilt plan at the preview point, in a zone)     # m/s over the plan's speed the guard allows (the car clean-laps corner minimums above the plan's)            # loops in which the guard set the pedal
        self.tau_thr = 0.0          # plan H H.75: > tau = the throttle side previews this far ahead, s
        self.ff_measured = False    # plan H revision 9: the drive feedforward on the measured full-throttle table (M2), not the book
        self.kv_drive = 0.0  # plan H H.115: the speed gain where the feedforward drives (0 = kv)
        self.int_brake_frac = 0.0  # plan H H.123: with int_drive_only, the share of the integral kept in braking
        self.int_freeze_brake = False  # plan H H.127: with int_drive_only, hold the integral in braking (no windup)
        self.int_drive_only = False  # plan H H.107: the speed integral acts only where the feedforward drives (ff >= 0)
        self.fb_clip = None         # plan H revision 8: the braking feedback clip on its own (None = with brake_map, the old coupling)
        self.brake_map = False      # plan H M1: map a braking demand to pedal through the measured table, not the book's linear cap
        self.maint = 0.12      # plan K K6: maintenance throttle floor of the acceleration law between braking and driving
        self.overlap = 0.0      # plan K K8: throttle held under the brake this step (read by the caller)
        self.overlap_kappa = 0.0      # plan K K8: > 0 = hold the maintenance throttle under braking where |kappa| >= this
        self.unwind_kappa = 0.0      # plan K K9: > 0 = drive throttle limited to maintenance + 0.15 while |kappa| >= this and not falling ahead
        self._braking = False
        self.brake_hold = 1.0      # plan K K10: once braking, keep braking while need >= this x the onset (1.0 = no hysteresis)
        self.unwind_lat = 0.0      # plan K K9b: the unwind gate acts only where u^2 x |kappa| >= this (m/s2)
        self.unwind_ellipse = 0.0      # plan L K9c: > 0 = the unwind gate's cap follows the friction ellipse of the measured lateral acceleration at this limit (m/s2)
        self.a_lat = 0.0      # plan L K9c: the car's measured lateral acceleration (m/s2), set by the caller each step
        self.min_learn = 0.0      # plan L K12: > 0 = event-scoped brake-target learner: after each pass of a plan minimum the brake target there rises by this x (plan minimum - the car's minimum), within 0..min_learn_cap
        self.min_learn_cap = 2.5
        self.min_bias = {}      # plan L K12: plan-minimum index -> m/s added to the brake target (this run only)
        self._mwin = None      # plan L K12: (index, lowest speed so far) while in a minimum's window
        self.brake_live = 0.0      # plan L K13: > 0 = the threshold deceleration is the car's own, measured this run, x this margin (0 = the fixed map)
        self.brake_meas = None      # plan L K13: the measured deceleration at the threshold pedal (m/s2), None until first seen
        self._hard = 0.0      # plan L K13: seconds the pedal has been held at the threshold
        self.pedal_blend = 0.0      # plan L K16: > 0 = the acceleration law blends brake and throttle in and out over this speed band (m/s), no on/off switching
        self.unwind_entry = 0.15      # plan L K15: the gate's throttle over maintenance while the turn still tightens (0.15 = as after its tightest point)
        self.unwind_share = 0.0      # plan L K25: 0..1, the share of the drive throttle over maintenance that the tyres have left (UnwindGrip, set by the caller); after the turn's tightest point only
        self.unwind_ahead = 0.0      # plan L K37: > 0 = the K25 share also applies before the tightest point while the plan stays this far (m/s) over the car's speed for the next half second
        self.unwind_open = False      # K25 applied its share in the last step (past the tightest point, or well under the plan)
        self.unwind_drive = 0.0      # plan L K43: the throttle both axles can take now (Traction, set by the caller); after the turn's tightest point
        self.unwind_under = 0.0      # plan L K9e: > 0 = the K9c extra applies only while the car is this far (m/s) under the plan here
        self.unwind_room = 1.0      # plan L K9d: 0..1, the share of the K9c extra throttle the predicted room to the outside edge allows (set by the caller)
        self.accel_law = 0.0      # plan K K6: > 0 = the acceleration-domain pedal law with this braking gain (1/s); 0 = the speed-error law
        self.scale = 1.0      # plan H C11: the plan's speed multiplied by this (1.0 = the plan)
        self.length = self.s[-1] + self.ds

    def _minima(self):
        """Indices of the plan's corner minimums (the lowest point within +-15 points, about 75 m), cached per plan array."""
        if getattr(self, "_mins_of", None) is not self.v:
            v, n = self.v, len(self.v)
            self._mins = np.array([i for i in range(n) if v[i] == min(v[(i + k) % n] for k in range(-15, 16))], int)
            self._mins_of = self.v
        return self._mins

    def observe_brake(self, decel, pedal, lat, u, dt):
        """K13: the car's own threshold deceleration: a running mean (about 2 s of braking) while the pedal has been held at 0.80 or more for
        0.25 s, nearly straight, above 25 m/s; readings outside 8 to 18 m/s2 (a strike, a slide) are not used. This run only."""
        dt = min(max(dt, 0.0), 0.1)
        self._hard = self._hard + dt if pedal >= 0.80 else 0.0
        if self._hard < 0.25 or abs(lat) > 6.0 or u < 25.0 or not 8.0 <= decel <= 18.0:
            return
        if self.brake_meas is None:
            self.brake_meas = BRAKE_MAP_DECEL[-1]      # start from the map: one short reading cannot move it far
        self.brake_meas += (decel - self.brake_meas) * min(1.0, dt / 2.0)

    def brake_top(self):
        """The threshold deceleration in use: the map's, or K13's measured one x the margin, 11 to 15 m/s2."""
        if self.brake_live <= 0.0 or self.brake_meas is None:
            return BRAKE_MAP_DECEL[-1]
        return min(15.0, max(11.0, self.brake_meas * self.brake_live))

    def brake_pedal(self, need):
        """The pedal for a deceleration. K13 moves the map's last point to brake_top() and the one before it half as far."""
        top = self.brake_top()
        d = BRAKE_MAP_DECEL if top == BRAKE_MAP_DECEL[-1] else BRAKE_MAP_DECEL[:-2] + (BRAKE_MAP_DECEL[-2] + 0.5 * (top - BRAKE_MAP_DECEL[-1]), top)
        return float(np.interp(need, d, BRAKE_MAP_PEDAL))

    def _close_min(self):
        """K12: a minimum's window has ended: raise (or lower) its brake target by the gain x the shortfall of the car's minimum."""
        if self._mwin is None:
            return
        i_, umin_ = self._mwin
        self._mwin = None
        short_ = self.v[i_] * self.scale - umin_      # the plan's minimum minus what the car reached (positive: the car undershot)
        if umin_ > 5.0:
            self.min_bias[i_] = float(np.clip(self.min_bias.get(i_, 0.0) + self.min_learn * short_, 0.0, self.min_learn_cap))

    @property
    def v(self):
        return self._v

    @v.setter
    def v(self, value):
        self._raw = value
        self._v = value if self.ceil is None else np.minimum(value, self.ceil / max(getattr(self, "_scale", 1.0), 1e-3))      # the ceiling is on the speed asked: v x scale
        if getattr(self, "probe", None) is not None:
            self._v = self._v * self.probe

    @property
    def scale(self):
        return self._scale

    @scale.setter
    def scale(self, x):
        changed = abs(x - getattr(self, "_scale", x)) > 1e-9
        self._scale = x
        if changed and getattr(self, "ceil", None) is not None:
            self.v = self._raw

    @property
    def raw(self):
        """The plan as set, before the ceiling."""
        return self._raw

    def set_ceiling(self, ceil):
        self.ceil = ceil
        self.v = self._raw

    def set_probe(self, factor):
        """An experiment (--optimum-speed-probe): the speed asked times factor at each point, after the ceiling; None takes it off."""
        self.probe = None if factor is None else np.asarray(factor, float)
        self.v = self._raw

    def plan_at(self, s):
        return float(np.interp(s % self.length, self.s, self.v, period=self.length)) * self.scale      # scale: plan H C11 (cold tyres)

    def step(self, s, u, dt=None, rate=1.0):
        """dt None: the integral advances DT per call (the base, plan G). dt given (plan H F1, F4): it advances the measured step, clamped
        to 5 to 50 ms, times rate (F1 keeps the base's per-second behaviour at 45 Hz with rate 0.455; F4 is rate 1.0, the design)."""
        sp = s + max(u, 0.0) * self.tau
        v0, v1 = self.plan_at(sp), self.plan_at(sp + self.ds)
        a = (v1 * v1 - v0 * v0) / (2.0 * self.ds)
        if self.tau_thr > self.tau and a >= 0.0:      # plan H H.75: on a rising plan look further ahead (throttle anticipation; the pedal rate is unchanged)
            sp = s + max(u, 0.0) * self.tau_thr
            w0, w1 = self.plan_at(sp), self.plan_at(sp + self.ds)
            a2 = (w1 * w1 - w0 * w0) / (2.0 * self.ds)
            if a2 > a:
                v0, v1, a = w0, w1, a2
        uu = max(u, 1.0)
        if a < 0:
            ff = -float(np.interp(-a, BRAKE_MAP_DECEL, BRAKE_MAP_PEDAL)) if self.brake_map else a / float(np.interp(uu, self.gv, self.brake_cap))
        else:
            net_ = float(np.interp(uu, MEASURED_DRIVE_V, MEASURED_DRIVE_A)) if self.ff_measured else float(np.interp(uu, self.gv, self.drive))      # revision 9 (M2): measured net drive at full throttle
            force = net_ + self.drag * uu * uu / self.m     # the drive limit's gross acceleration
            ff = (a + self.drag * uu * uu / self.m) / max(force, 0.5)
        self.overlap = 0.0
        if self.accel_law > 0.0:
            # plan K K6 (second form, after K.4/K.5): brake to reach the coming corner minimums, not to follow the plan's slope. Demand =
            # the largest (u^2 - v_min^2) / 2(d - u tau) over the plan's minimums within 300 m (d: distance, tau: pedal delay); braking
            # starts when the demand reaches accel_law x the deceleration it implies at the threshold pedal (accel_law = the fraction of
            # the measured 12.5 m/s2 at which braking begins), the pedal from the measured map. Otherwise: full throttle while the car is
            # under the plan here, else the measured-drive feedforward with the speed gain. No integral.
            vnow = self.plan_at(s)
            mins = self._minima()
            if self.min_learn > 0.0:      # K12: the car's lowest speed from 20 m before to 80 m after each plan minimum
                dd_ = (s - self.s[mins] + 0.5 * self.length) % self.length - 0.5 * self.length
                inw_ = np.nonzero((dd_ > -20.0) & (dd_ < 80.0))[0]
                if len(inw_):
                    i_ = int(mins[inw_[0]])
                    if self._mwin is None or self._mwin[0] != i_:
                        self._close_min()
                        self._mwin = (i_, u)
                    else:
                        self._mwin = (i_, min(self._mwin[1], u))
                else:
                    self._close_min()
            d = (self.s[mins] - s) % self.length
            keep = (d < 300.0) & (d > 1.0)
            need = 0.0
            if keep.any():
                room = np.maximum(d[keep] - u * self.tau, 1.0)
                vm = self.v[mins][keep] * self.scale
                if self.min_bias:      # K12: the learned brake-target raise per minimum
                    vm = vm + np.array([self.min_bias.get(int(i_), 0.0) for i_ in mins[keep]])
                need = float(np.max((u * u - vm * vm) / (2.0 * room)))
            over_ = a < 0.0 and u > v0 + 0.3      # K.6: over the plan's own braking curve (which already carries the ellipse) at the preview point
            on_ = self.accel_law * self.brake_top() * (self.brake_hold if self._braking else 1.0)      # K10: hysteresis, no brake gap mid-turn
            self._braking = bool(over_ or need >= on_)
            if self.pedal_blend > 0.0:      # K16: the same demand, times a share (centred on the switching point) that rises smoothly with the speed over the plan's braking curve or with the need
                w_ = self.pedal_blend
                r_ = max(min(1.0, max(0.0, 0.5 + (u - v0 - 0.3) / w_)) if a < 0.0 else 0.0, min(1.0, max(0.0, (need - 0.925 * on_) / (0.15 * on_))))
                need = r_ * max(need, (-a + max(0.0, u - v0)) if a < 0.0 else 0.0)
                self._braking = need > 0.3
            if self._braking:
                if self.pedal_blend <= 0.0:
                    need = max(need, (-a + 1.0 * (u - v0)) if over_ else 0.0)
                pedal = -self.brake_pedal(need)
                k_ = abs(float(np.interp(s % self.length, self.s, self.kappa, period=self.length))) if self.kappa is not None else 0.0
                self.overlap = self.maint if (self.overlap_kappa > 0.0 and k_ >= self.overlap_kappa) else 0.0      # K8: brake with throttle overlap in a turn
                return pedal, {"v_plan": vnow, "a_plan": -need, "ff": pedal, "fb": 0.0}
            # K.10 analysis: off the brake and off the drive a 0 pedal leaves the engine braking the rear wheels at the apex (lift-off
            # oversteer, the 1940 m corner offs); a driver holds maintenance throttle there. Floor: the pedal that cancels drag at this
            # speed (the drive feedforward for a = 0), at least self.maint.
            uu_ = max(u, 1.0)
            force_ = float(np.interp(uu_, MEASURED_DRIVE_V, MEASURED_DRIVE_A)) + self.drag * uu_ * uu_ / self.m
            hold_ = max(self.maint, (self.drag * uu_ * uu_ / self.m) / max(force_, 0.5))
            pedal = 1.0 if u < vnow - 0.3 else (float(np.clip(ff + self.kv * (vnow - u), hold_, 1.0)) if a >= 0.0 else hold_)
            if self.pedal_blend > 0.0 and a < 0.0:      # K16: in the plan's braking zones the throttle grows with the speed under the plan, from where the brake has faded out
                pedal = hold_ + (1.0 - hold_) * min(1.0, max(0.0, (v0 + 0.3 - 0.5 * self.pedal_blend - u) / (2.0 * self.pedal_blend)))
            self.law, self.unwind_cap, self.unwind_open = pedal, 1.0, False      # plan 12 section 58: the pedal law's own request and the K9 family's cap, logged
            if self.unwind_kappa > 0.0 and self.kappa is not None:      # K9: throttle from the steering unwind
                k0_ = abs(float(np.interp(s % self.length, self.s, self.kappa, period=self.length)))
                k1_ = abs(float(np.interp((s + 0.5 * u) % self.length, self.s, self.kappa, period=self.length)))
                if k0_ >= self.unwind_kappa and u * u * k0_ >= self.unwind_lat and k1_ >= 0.75 * k0_:      # K9b: only where the turn takes real lateral grip      # the turn has not opened by a quarter half a second ahead
                    cap_ = hold_ + 0.15
                    tight_ = False
                    if self.unwind_entry < 0.15:      # K15: before the tightest point within half a second ahead
                        sa_ = s + np.linspace(0.0, 0.5 * u, 6)
                        tight_ = float(np.abs(np.interp(sa_ % self.length, self.s, self.kappa, period=self.length)).max()) > 1.02 * k0_
                        if tight_:
                            cap_ = max(0.0, hold_ + self.unwind_entry)
                    if not tight_ and self.unwind_ellipse > 0.0 and (self.unwind_under <= 0.0 or u < vnow - self.unwind_under):      # K9c: the throttle the tyres can take now, from the measured lateral demand, never under the K9 cap
                        cap_ = max(cap_, hold_ + (1.0 - hold_) * self.unwind_room * math.sqrt(max(0.0, 1.0 - (self.a_lat / self.unwind_ellipse) ** 2)))
                    if self.unwind_share > 0.0:      # K25: past the tightest point within half a second ahead, what the tyres have left
                        sa_ = s + np.linspace(0.0, 0.5 * u, 6)
                        if float(np.abs(np.interp(sa_ % self.length, self.s, self.kappa, period=self.length)).max()) <= 1.02 * k0_ or (
                                self.unwind_ahead > 0.0 and u + self.unwind_ahead < self.scale * float(np.interp(sa_ % self.length, self.s, self.v, period=self.length).min())):
                            self.unwind_open = True
                            cap_ = max(cap_, hold_ + (1.0 - hold_) * self.unwind_share, self.unwind_drive)
                    self.unwind_cap = cap_
                    pedal = min(pedal, cap_)
            return pedal, {"v_plan": vnow, "a_plan": a, "ff": ff, "fb": self.kv * (vnow - u)}
        if self.guard_envelope and a < 0.0 and u > v0 + self.guard_margin:
            # plan H C3/C7 (envelope form): the plan's braking zones are the feasible envelope (rebuilt backwards from each minimum with the
            # friction ellipse); over it at the preview point the pedal goes to the threshold
            self.guard_n += 1
            return -BRAKE_MAP_PEDAL[-1], {"v_plan": self.plan_at(s), "a_plan": a, "ff": -BRAKE_MAP_PEDAL[-1], "fb": 0.0, "guard": u - v0}
        if self.guard_decel > 0.0 and u > 5.0:
            # plan H C7: every plan point up to 300 m ahead; after the pedal delay (tau at u) the car must still reach that point's speed
            # at guard_decel; when any point needs more, the pedal goes to the measured threshold (open loop) until none does
            # the constraints are the plan's corner minimums (C7: "each speed constraint ahead"); every plan point (the first version) also
            # caught corner exits, where the car accelerates faster than the plan's drive model, and fired on 28 % of clean loops
            mins = self._minima()
            d = (self.s[mins] - s) % self.length
            keep = d < 300.0
            d, vp = d[keep], self.v[mins][keep] * self.scale + self.guard_margin
            if len(d) == 0:
                d, vp = np.array([300.0]), np.array([u])
            room = d - u * self.tau
            need = (u * u - vp * vp) / (2.0 * np.maximum(room, 1.0))
            if self.guard_lat > 0.0 and self.kappa is not None:
                # the combined limit: the threshold is what the ellipse leaves HERE (the brake acts now, at the car's own curvature and
                # speed); dividing by the room at the target point (an apex leaves 15 %) made H.21 brake everywhere (lap 1 +5.7 s)
                k0 = float(np.interp(s % self.length, self.s, self.kappa, period=self.length))
                need = need * self.guard_decel / float(ellipse(self.guard_decel, u, abs(k0), self.guard_lat))
            need = np.where(room > 0.0, need, np.where(vp < u - 1.0, 99.0, 0.0))      # inside the delay the speed cannot change: only a plan more than 1 m/s under the car counts (any shortfall fired on 28 % of clean loops in replay)
            if float(need.max()) > self.guard_decel:
                self.guard_n += 1
                return -BRAKE_MAP_PEDAL[-1], {"v_plan": self.plan_at(s), "a_plan": a, "ff": -BRAKE_MAP_PEDAL[-1], "fb": 0.0, "guard": float(need.max())}
        vnow = self.plan_at(s)                     # feedback against the plan HERE (the preview point's speed is for the feedforward only)
        fb = (self.kv_drive if (self.kv_drive > 0.0 and ff >= 0.0) else self.kv) * (vnow - u) + ((self.int_brake_frac * self.ki * self.integral) if (self.int_drive_only and ff < 0.0) else self.ki * self.integral)      # H.107: the integral corrects the drive model; with int_drive_only it does not act in braking (about +0.53 pedal there otherwise)
        if (self.brake_map if self.fb_clip is None else self.fb_clip) and ff < 0.0 and fb > 0.0 and u >= v0 - 0.5:      # revision 8: fb_clip None = follows brake_map (as before); True / False set it alone
            # plan H (H.25): in a braking zone the feedback may not cancel the planned braking while the car is at or over the plan's speed at
            # the preview point (H.25: under the plan HERE but over it ahead, fb about +0.7 turned 0.70 into 0.2 to 0.4); once the car is under
            # the plan ahead it is released again (H.26, clipped always: minimums 12.8 against 19.5 m/s, lap 1 +5.8 s)
            fb = 0.0
        raw = ff + fb
        pedal = float(np.clip(raw, -1.0, 1.0))
        if raw == pedal and not (self.int_freeze_brake and self.int_drive_only and ff < 0.0):      # H.127: with int_drive_only the integral is not in braking, so it must not wind up there (217 in H.124)
            self.integral += (vnow - u) * (DT if dt is None else min(0.05, max(0.005, dt)) * rate)
        return pedal, {"v_plan": vnow, "a_plan": a, "ff": ff, "fb": fb}


def ellipse(decel, v, kappa, lat_max):
    """Plan H (combined limit): the deceleration left at speed v on curvature kappa by the friction ellipse, decel x sqrt(1 - (v^2 kappa
    / lat_max)^2), at least 15 percent of decel (a corner taken at its limit still brakes a little through load transfer and drag)."""
    r = np.clip(np.abs(np.asarray(v, float) ** 2 * np.asarray(kappa, float)) / lat_max, 0.0, 1.0)
    return decel * np.maximum(np.sqrt(1.0 - r * r), 0.15)


def turning_rate(s, v, kappa, half=10.0):
    """How fast the plan's lateral acceleration changes at each point (m/s3), over `half` metres before and after it: high where the car goes from one turn
    straight into the opposite one (33 at Imola's 1130 m, 25 at 3115 m, under 18 in every other braking zone)."""
    s, v = np.asarray(s, float), np.asarray(v, float)
    lat = v * v * np.asarray(kappa, float)
    t = np.r_[0.0, np.cumsum(np.diff(s) / np.maximum(v[:-1], 1.0))]
    k = np.arange(len(s))
    n = max(int(round(half / float(np.median(np.diff(s))))), 1)
    a, b = np.maximum(k - n, 0), np.minimum(k + n, len(s) - 1)
    return np.abs(lat[b] - lat[a]) / np.maximum(t[b] - t[a], 1e-6)


def later_braking(s, v, decel, drive_accel, kappa=None, lat_max=0.0, min_gain=0.0, keep_lat=0.5, turn_rate=0.0, fast=0.0):
    """Rebuild each braking zone of a speed plan from a stronger deceleration, keeping every corner minimum (plan G, after 5.20: the
    plan brakes at about 9.9 m/s2 where the car gives 11.1 at full pedal). A zone runs from a local peak p down to the next local
    minimum m; inside it the speed becomes the lower of the braking curve back from m at `decel` and the car still accelerating from p
    (`drive_accel(v)`, m/s2), and never below the old plan. Returns the new speeds. With kappa and lat_max (plan H) the braking curve
    uses the deceleration the friction ellipse leaves at each point (`ellipse`), integrated backwards from the minimum. keep_lat: a point that already
    corners at more than this share of the zone's lateral level keeps its old speed (below, H.30). turn_rate (plan M, over 0): with keep_lat over 0.5,
    a braking zone in which the car changes direction faster than this (turning_rate) gets from there to its corner no more speed than the rule at 0.5
    gives (fast, over 0: the deceleration at 45 m/s and more, falling to `decel` at 35, since downforce brakes too): there the tyres are busy turning the car, and braking further in only made it run wide (Imola 1130 m: 0.15 to 0.2 s lost over the exit)."""
    s = np.asarray(s, float)
    v = np.asarray(v, float)
    out = v.copy()
    n = len(v)
    slow = decel
    decel = (lambda u: slow + max(fast - slow, 0.0) * min(max((u - 35.0) / 10.0, 0.0), 1.0)) if fast > 0.0 else (lambda u: slow)      # downforce: more deceleration when fast
    old, quick = None, np.zeros(n, bool)
    if turn_rate > 0.0 and keep_lat > 0.5 and kappa is not None:
        quick = turning_rate(s, v, kappa) > turn_rate
        old = later_braking(s, v, slow, drive_accel, kappa, lat_max, keep_lat=0.5, fast=fast)
    i = 1
    while i < n - 1:
        if v[i] >= v[i - 1] and v[i + 1] < v[i]:          # a peak: the braking starts here
            p = i
            m = p
            while m + 1 < n and v[m + 1] <= v[m]:
                m += 1
            rise_ = v[p]
            turn_ = p + int(np.argmax(quick[p:m + 1])) if quick[p:m + 1].any() else n      # from here to the corner the old rule holds
            for k in range(p, m + 1):      # the car still accelerating from the peak, step by step at its speed-dependent drive acceleration
                if k > p:
                    rise_ = np.sqrt(rise_ ** 2 + 2.0 * max(float(drive_accel(rise_)), 0.0) * (s[k] - s[k - 1]))
                if kappa is None or lat_max <= 0.0:
                    brake_ = np.sqrt(v[m] ** 2 + 2.0 * decel(v[k]) * (s[m] - s[k]))
                else:
                    brake_ = v[m]
                    for q in range(m, k, -1):      # backwards from the minimum with the ellipse's deceleration at each step
                        brake_ = np.sqrt(brake_ ** 2 + 2.0 * float(ellipse(decel(brake_), brake_, kappa[q], lat_max)) * (s[q] - s[q - 1]))
                cap_ = np.inf
                if kappa is not None and lat_max > 0.0:
                    # plan H (H.27): never faster than the old plan's own lateral level allows at this point's curvature; the zone's braking
                    # curve had raised a long curved entry (x -1182) whose old speeds were set by cornering grip, not by braking
                    lat_cap_ = float(np.max(v[p:m + 1] ** 2 * np.abs(kappa[p:m + 1])))
                    cap_ = np.sqrt(lat_cap_ / max(abs(float(kappa[k])), 1e-6))
                if kappa is not None and lat_max > 0.0 and v[k] ** 2 * abs(float(kappa[k])) > keep_lat * lat_cap_:
                    # plan H (H.30 lap 7): a point already cornering at more than half the zone's lateral level keeps its old speed (the
                    # kink at x -553 to -545 was raised from 43 to 46 to 47 to 49 m/s; the car slid out of it at x -514)
                    cap_ = v[k]
                out[k] = max(v[k], min(brake_, rise_, cap_, old[k] if k >= turn_ else np.inf))
            for k in range(m - 1, p - 1, -1):      # plan H H.78: a point kept at its old speed (the H.30 rule) left raised points before it
                # an impossible step (s 3065 to 3070: 43.4 to 36.6 m/s in 5 m; H.65 and H.78 left the road there): never faster than
                # braking at decel from the next point allows, and never below the old plan
                out[k] = max(v[k], min(out[k], np.sqrt(out[k + 1] ** 2 + 2.0 * decel(out[k + 1]) * (s[k + 1] - s[k]))))
            for k in range(p, m):      # H.109: and the mirror step: a raised point may not rise faster than the car's drive allows from the point before (12.5 left +15.3 m/s2 at s 4385)
                out[k + 1] = max(v[k + 1], min(out[k + 1], np.sqrt(out[k] ** 2 + 2.0 * max(float(drive_accel(out[k])), 0.0) * (s[k + 1] - s[k]))))
            i = m + 1
        else:
            i += 1
    if min_gain > 0.0:
        # plan H (H.31 to H.34): zones whose planned gain is under min_gain seconds keep the old plan; the losing corners were the
        # small-gain zones (0.003 to 0.05 s on paper), where the execution cost more than the plan could give
        v_ = np.asarray(v, float); ds_ = np.diff(np.asarray(s, float)); up_ = out[:-1] > v_[:-1] + 0.05; i_ = 0
        while i_ < len(up_):
            if up_[i_]:
                j_ = i_
                while j_ < len(up_) and up_[j_]:
                    j_ += 1
                if np.sum(ds_[i_:j_] / v_[i_:j_] - ds_[i_:j_] / out[i_:j_]) < min_gain:
                    out[i_:j_ + 1] = np.minimum(out[i_:j_ + 1], v_[i_:j_ + 1])
                i_ = j_
            else:
                i_ += 1
    return out

# plan H M2 (2026-12-10): measured full-throttle acceleration on the straight, median per 5 m/s band (H.68, H.72; 22 133 samples, gear 2+);
# the book's ax_drive is 3 to 51 % higher
MEASURED_DRIVE_V = np.array([27.5, 32.5, 37.5, 42.5, 47.5, 52.5, 57.5, 62.5, 67.5, 85.0])
MEASURED_DRIVE_A = np.array([6.43, 6.38, 5.97, 5.15, 4.70, 3.68, 3.42, 2.90, 2.28, 0.5])


def measured_exits(s, v, kappa, lat_max=24.0, laps=2):
    """plan H P1 (first form): the plan's speed may grow no faster than the measured drive acceleration leaves after the plan's own
    lateral load (friction ellipse with lat_max); braking and corner minimums are kept (only rises are cut). Periodic over the lap."""
    s, v, k = np.asarray(s, float), np.asarray(v, float).copy(), np.abs(np.asarray(kappa, float))
    n = len(v)
    ds = np.diff(s, append=s[-1] + float(np.mean(np.diff(s))))
    for _ in range(laps):
        for j in range(n):
            i, i1 = j, (j + 1) % n
            lat = v[i] * v[i] * k[i]
            share = np.sqrt(max(0.0, 1.0 - (lat / lat_max) ** 2))
            a = float(np.interp(v[i], MEASURED_DRIVE_V, MEASURED_DRIVE_A)) * share
            cap = np.sqrt(v[i] * v[i] + 2.0 * ds[i] * a)
            if v[i1] > cap:
                v[i1] = cap
    return v

def validate_plan(s, v, kappa, decel_max=14.0, accel_max=10.0, lat_max=30.0):
    """plan H revision 9: feasibility check of a speed plan, periodic over the lap (the step H.78 found would have shown here).
    Returns a list of warnings: deceleration or acceleration between neighbours beyond the limits, lateral demand beyond lat_max."""
    s, v, k = np.asarray(s, float), np.asarray(v, float), np.abs(np.asarray(kappa, float))
    ds = np.diff(s, append=s[-1] + float(np.mean(np.diff(s))))
    a = (np.roll(v, -1) ** 2 - v ** 2) / (2.0 * ds)
    out = []
    for name, idx, val in (("deceleration", int(np.argmin(a)), -float(np.min(a))), ("acceleration", int(np.argmax(a)), float(np.max(a))),
                           ("lateral", int(np.argmax(v * v * k)), float(np.max(v * v * k)))):
        lim = {"deceleration": decel_max, "acceleration": accel_max, "lateral": lat_max}[name]
        if val > lim:
            out.append("%s %.1f m/s2 at s %.0f over %.1f" % (name, val, s[idx], lim))
    return out


def section_factors(s, f_sec, blend=0.0, sec_len=250.0):
    """The learned factor at each plan point. With `blend` (K24) it changes evenly over that many metres centred on a section boundary
    instead of in one step: a step of 4 % at 2500 m asked for 0.77 of brake at turn-in and started slides at Acque Minerali."""
    s, f = np.asarray(s, float), np.asarray(f_sec, float)
    i = np.minimum((s // sec_len).astype(int), len(f) - 1)
    if blend <= 0.0 or len(f) < 2:
        return f[i]
    b = sec_len * np.arange(1, len(f))
    h = min(blend, sec_len) / 2.0
    xp = np.ravel(np.column_stack([b - h, b + h]))
    return np.interp(s, xp, np.ravel(np.column_stack([f[:-1], f[1:]])))


def corner_factors(s, v, f_sec, sec_len=250.0):
    """Plan K (K2): a per-section factor turned into a per-corner factor. Each corner region runs from one speed peak of the base plan to
    the next; it takes the factor of the section holding its minimum. The steps then fall at speed peaks, where the feasibility pass
    below can absorb them, never at an arbitrary 250 m boundary in a braking zone or mid-corner (plan J audit: up to -55 and +47 m/s2)."""
    s, v = np.asarray(s, float), np.asarray(v, float)
    n = len(v)
    peaks = [i for i in range(n) if v[i] >= v[i - 1] and v[i] >= v[(i + 1) % n]]
    out = np.ones(n)
    if not peaks:
        return out
    for a_, b_ in zip(peaks, peaks[1:] + [peaks[0] + n]):
        idx = np.arange(a_, b_) % n
        m = idx[int(np.argmin(v[idx]))]
        out[idx] = f_sec[min(int(s[m] // sec_len), len(f_sec) - 1)]
    return out


def feasible(s, v_cap, decel, drive_accel, kappa, lat_max, laps=3, forward=True):
    """Plan K (K2): the fastest speed profile under a ceiling v_cap that the car can follow around the closed lap: a forward pass at the
    drive acceleration drive_accel(v) reduced by the friction ellipse, and a backward pass at the ellipse's braking deceleration (ellipse),
    repeated over `laps` laps so the start/finish wrap is consistent. Never above v_cap."""
    s, cap, k = np.asarray(s, float), np.asarray(v_cap, float), np.abs(np.asarray(kappa, float))
    n = len(cap)
    ds = np.diff(s, append=s[-1] + float(np.mean(np.diff(s))))
    v = cap.copy()
    for _ in range(laps):
        for j in (range(1, 2 * n) if forward else ()):
            i, p = j % n, (j - 1) % n
            r = min(1.0, v[p] * v[p] * k[p] / lat_max)
            a = max(0.0, drive_accel(v[p])) * max(np.sqrt(max(0.0, 1.0 - r * r)), 0.0)
            v[i] = min(v[i], cap[i], np.sqrt(v[p] * v[p] + 2.0 * a * ds[p]))
        for j in range(2 * n - 2, -1, -1):
            i, q = j % n, (j + 1) % n
            d = float(ellipse(decel, v[q], k[q], lat_max))
            v[i] = min(v[i], np.sqrt(v[q] * v[q] + 2.0 * d * ds[i]))
    return v
def env_plan(s, kappa, env_v, env_lat, env_brake, vmax=95.0, laps=3):
    """Plan L (Track A b): the speed plan from the car's own envelope, measured in this session's learning laps: the cornering limit
    sqrt(lat(v) / |kappa|) and a backward braking pass at the measured deceleration reduced by the friction ellipse. No forward drive
    pass: on the straights the plan stays at the braking curve, so the pedal law keeps asking for full throttle there."""
    s, k = np.asarray(s, float), np.abs(np.asarray(kappa, float)) + 1e-6
    n = len(s)
    ds = np.diff(s, append=s[-1] + float(np.mean(np.diff(s))))
    lat = lambda v: np.interp(v, env_v, env_lat)
    v = np.full(n, vmax)
    for _ in range(4):
        v = np.minimum(np.sqrt(lat(v) / k), vmax)
    for _ in range(laps):
        for j in range(2 * n - 1, 0, -1):
            i, q = (j - 1) % n, j % n
            r = min(1.0, v[q] * v[q] * k[q] / max(float(lat(v[q])), 1.0))
            b = float(np.interp(v[q], env_v, env_brake)) * max(np.sqrt(max(0.0, 1.0 - r * r)), 0.15)
            v[i] = min(v[i], np.sqrt(v[q] * v[q] + 2.0 * b * ds[i]))
    return v
