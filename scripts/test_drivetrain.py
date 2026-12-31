"""Offline tests of gtr2_driving/drivetrain.py (plan 12 section 48) on a small engine, clutch and car model. No game needed; numbers are the MC12's.

    scripts/.venv/Scripts/python.exe -I scripts/test_drivetrain.py [-v]
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "gtr2_driving"))
import drivetrain as dt
from drivetrain import LiveClutch, PedalOwner, change_gain, RPM

CAR = {"gears": [9.06, 6.41, 4.99, 4.13, 3.59, 3.26], "limit": 7400.0, "curve": [(0.0, -58.0), (1000.0, 280.0), (2000.0, 330.0), (3000.0, 470.0), (4000.0, 620.0), (5000.0, 650.0), (6000.0, 648.0), (7000.0, 605.0), (8000.0, 450.0)]}
RAD, MASS, J, STALL = 0.345, 1265.0, 0.315, 600.0
bad = []


def check(name, ok, info=""):
    print(("ok   " if ok else "FAIL ") + name + (": " + info if info else ""))
    if not ok:
        bad.append(name)


def drive(v, gear, seconds, pedals, lock=None, spin=None, hold=None, shifts=(), rpm=None, safe=1400.0, old=False, loop=0.023):
    """pedals(t, v) -> (throttle, brake); lock(t): share of rolling speed the driven wheels turn at. Engine dies under STALL with the clutch biting.
    old: the fixed second of the old anti-stall -> dict"""
    c, t, n, ped, log, nxt, shifts = LiveClutch(safe), 0.0, rpm or v / RAD * CAR["gears"][gear - 1] * RPM, 0.0, [], 0.0, list(shifts)
    neutral, last, presses, asked, was, dead, t_old = 0.0, gear, 0, 0, "out", False, -9.0
    while t < seconds:
        k = lock(t) if lock else 1.0
        duty, brake = pedals(t, v)
        if t >= nxt:
            nxt += loop
            if shifts and t >= shifts[0][0]:
                last, neutral = shifts.pop(0)[1], t + 0.09
            wheel = v / RAD * k
            g = 0 if t < neutral else last
            if old:
                if n < 2000.0 and t - t_old > 1.5 and g:
                    t_old, presses = t, presses + 1
                ped = 1.0 if t - t_old < 1.0 else max(0.0, 1.0 - (t - t_old - 1.0) / 0.5)
            else:
                ped, down = c.step(t, wheel, g, CAR["gears"], n, CAR["limit"], brake, duty, bool(spin and spin(t)), v, hold=bool(hold and hold(t)))
                if c.state == "in" and was != "in":
                    presses += 1
                was = c.state
                if down:
                    asked, last, neutral = asked + 1, last - 1, t + 0.09
            log.append((t, v, n, last, ped, c.state))
        h = 0.001
        ratio = CAR["gears"][last - 1]
        w_rpm = v / RAD * k * ratio * RPM
        cap = 0.0 if t < neutral else 1400.0 * (1.0 - ped)
        te = 0.0 if dead or n >= CAR["limit"] else duty * dt.cargears.torque(CAR, n) - (1.0 - duty) * 40.0
        if not dead and n < 1250.0:
            te = max(te, 90.0)
        tc = max(-cap, min(cap, te + J * (n - w_rpm) / RPM / 0.01))
        n = max(0.0, n + (te - tc) / J * RPM * h)
        dead = dead or n < STALL
        v = max(0.0, v + (tc * ratio / RAD / MASS * (1.0 if k > 0.9 else 0.0) - (1.0 if v > 0.1 else 0.0) - 12.0 * brake) * h)
        t += h
    return {"presses": presses, "asked": asked, "dead": dead, "log": log, "v": v, "rpm": n, "gear": last, "pedal": ped, "state": c.state, "in_s": sum(loop for x in log if x[4] > 0.95)}


def t_clutch():
    r = drive(11.5, 2, 3.0, lambda t, v: (0.3, 0.0))
    check("steady slow corner at about 2000 rpm: no press", r["presses"] == 0 and not r["dead"], "presses %d" % r["presses"])
    for a, b, v in ((1, 2, 14.0), (2, 3, 16.0), (3, 2, 14.5), (2, 1, 10.0), (3, 4, 19.0)):
        r = drive(v, a, 1.5, lambda t, v: (0.4, 0.0), shifts=[(0.5, b)])
        check("gear change %d to %d at %.0f m/s: no press" % (a, b, v), r["presses"] == 0 and not r["dead"])
    r = drive(17.0, 2, 3.0, lambda t, v: (0.0, 0.8) if t < 0.5 else (0.8, 0.0), lock=lambda t: 0.35 if 0.2 < t < 0.5 else 1.0)
    check("driven wheels locking under the brake: one short press", r["presses"] == 1 and r["in_s"] < 0.7 and not r["dead"], "%d, in for %.2f s" % (r["presses"], r["in_s"]))
    r = drive(17.0, 2, 4.0, lambda t, v: (0.0, 0.5), lock=lambda t: 0.9)
    check("braking to a stop: clutch in, engine alive, held for as long as it takes", r["pedal"] == 1.0 and not r["dead"] and r["v"] < 0.5, "v %.1f" % r["v"])
    r = drive(5.0, 3, 8.0, lambda t, v: (0.0, 0.0) if t < 0.5 else (0.7, 0.0))
    check("5 m/s in 3rd: asks for lower gears, pulls away, engine alive", not r["dead"] and r["asked"] >= 1 and r["v"] > 8.0 and r["pedal"] == 0.0, "asked %d, gear %d, v %.1f" % (r["asked"], r["gear"], r["v"]))
    r = drive(4.0, 1, 6.0, lambda t, v: (0.0, 0.0) if t < 4.5 else (0.0, 0.0))
    check("4 m/s in 1st off the throttle for 6 s: the clutch is not let out on slow wheels", not r["dead"] and r["pedal"] == 1.0)
    r = drive(15.0, 2, 5.0, lambda t, v: (0.0, 0.3) if t < 1.0 else (0.6, 0.0), spin=lambda t: 0.1 < t < 1.5, lock=lambda t: 0.1 if t < 1.5 else 1.0)
    check("spin, then rolling: in during it, out after it", r["presses"] == 1 and not r["dead"] and r["pedal"] == 0.0, "in for %.2f s" % r["in_s"])
    old = drive(4.0, 2, 4.0, lambda t, v: (0.0, 0.0), old=True)
    new = drive(4.0, 2, 4.0, lambda t, v: (0.0, 0.0))
    check("4 m/s in 2nd, no throttle: the old fixed second stalls the engine, this does not", old["dead"] and not new["dead"])
    import math
    worst = max(drive(7.9 * 1.05, 2, 5.0, lambda t, v, a=a, f=f: (min(1.0, max(0.0, 0.35 + a * math.sin(2 * math.pi * f * t) + (8.2 - v))), 0.0))["presses"] for a in (0.1, 0.3) for f in (0.5, 2.0))
    check("hovering at the threshold with a moving throttle: no flutter", worst <= 2, "at most %d presses in 5 s" % worst)
    for lp in (0.01, 0.04, 0.08):
        r = drive(17.0, 2, 3.0, lambda t, v: (0.0, 0.8) if t < 0.5 else (0.8, 0.0), lock=lambda t: 0.35 if 0.2 < t < 0.5 else 1.0, loop=lp)
        check("the lock-up again with a %.0f ms loop" % (1000 * lp), r["presses"] <= 2 and not r["dead"])


def t_owner():
    seen = []
    o = PedalOwner(seen.append)
    a = o.take("live"); o.put(a, 1.0)
    b = o.take("launch"); late = o.put(a, 0.4); o.put(b, 0.55); o.done(a); held = o.name; o.put(b, 0.0); o.done(b)
    check("recovery takes the pedal in the middle of a release: the old writer is shut out", not late and seen == [1.0, 0.55, 0.0] and held == "launch" and o.name is None, str(seen))
    c = LiveClutch(1400.0)
    for i in range(30):
        p = c.step(i * 0.02, 5.0, 2, CAR["gears"], 1250.0, 7400.0, 0.0, 0.0, False, 4.0)[0]
    q = [c.step(0.6 + i * 0.02, 0.0, g, CAR["gears"], 1250.0, 7400.0, 0.0, 0.0, False, 0.5, hold=True)[0] for i, g in enumerate([2, 0, 1, 0])]
    check("recovery changes down to reverse: pedal stays in", p == 1.0 and q == [1.0] * 4)
    r = [c.step(0.7 + i * 0.02, 0.0, -1, CAR["gears"], 3000.0, 7400.0, 0.0, 0.6, False, 0.5, hold=True)[0] for i in range(60)]
    check("in reverse with revs: the clutch slips instead of staying in", 0.3 <= r[-1] < 0.5, "pedal %.2f" % r[-1])


def plan(peak_at, peak=70.0, low=40.0, dec=12.0):
    n, out, v = 500, [], 0.0
    for i in range(n):
        s = i * 4.0
        out.append(min(peak, 50.0 + 0.1 * s) if s <= peak_at else max(low, (max(min(peak, 50.0 + 0.1 * peak_at) ** 2 - 2 * dec * (s - peak_at), low * low)) ** 0.5))
    return [i * 4.0 for i in range(n)], out, 2000.0


def t_gain():
    g = lambda gear, to, v, d, **k: change_gain(CAR, gear, to, v, 28.7, 2.6, (*plan(400.0, peak=v + 1.5), 400.0 - d), **k)      # the plan tops out just above the car's speed, so it brakes d metres ahead
    v3, v4 = 7300.0 / 28.7 / 4.99, 7300.0 / 28.7 / 4.13
    r = [g(3, 4, v3, d) for d in (10.0, 20.0, 60.0, 120.0)]
    check("3rd at the limiter: the change pays more the further the brake is", r[0] < 0.005 and r[0] <= r[1] + 1e-3 < r[2] < r[3] and r[3] > 0.02, " ".join("%.3f" % x for x in r))
    near = change_gain(CAR, 4, 5, v4, 28.7, 2.6, (*plan(400.0), 395.0))
    check("4th at the limiter just before the brake: held", near < 0.005, "%.3f" % near)
    check("no plan (out lap): the change at the limiter pays", change_gain(CAR, 2, 3, 7300.0 / 28.7 / 6.41, 28.7, 2.0) > 0.05)
    up_early = change_gain(CAR, 2, 3, 4500.0 / 28.7 / 6.41, 28.7, 2.0)
    check("2nd at 4500 rpm with grip: no short shift", up_early < 0.0, "%.3f" % up_early)
    spun = change_gain(CAR, 2, 3, 4500.0 / 28.7 / 6.41, 28.7, 2.0, cap=4.0, horizon=1.5)
    check("the same with the tyres spinning: the change costs little or nothing", spun > up_early, "%.3f" % spun)
    d = change_gain(CAR, 3, 2, 0.96 * 7400.0 / 28.7 / 6.41, 28.7, 2.0)
    check("3rd to 2nd that is used up at once: not worth it", d < 0.02, "%.3f" % d)
    lim = lambda d, c: change_gain(CAR, 4, 5, v4, 28.7, 2.8, (*plan(400.0, peak=v4 + 1.5), 400.0 - d), limiter_cost=c)
    r = [lim(d, 0.01) for d in (15.0, 25.0, 75.0, 100.0)]
    check("limiter cost: 4th is held for a moment before the brake, not for a second", r[0] < 0.005 and r[1] < 0.005 and r[2] > 0.005 and r[3] > 0.005, " ".join("%.4f" % x for x in r))
    check("limiter cost changes near ties only", abs(lim(75.0, 0.01) - lim(75.0, 0.0)) < 0.02)
    from drivetrain import corner_gain
    pv = [min(60.0, (33.6 ** 2 + 2 * 3.5 * 2.0 * i) ** 0.5) for i in range(400)]
    pw = [min(60.0, (24.0 ** 2 + 2 * 7.0 * 2.0 * i) ** 0.5) for i in range(400)]
    ds = [2.0 * i for i in range(400)]
    a, b = corner_gain(CAR, 3, 2, 28.5, 2.0, (ds, pv, 800.0, 0.0)), corner_gain(CAR, 3, 2, 28.5, 2.0, (ds, pw, 800.0, 0.0))
    check("corner gear: 2nd gains nothing where 3rd follows the plan, and gains out of a slow corner", a < 0.005 < b, "%.3f %.3f" % (a, b))
    from drivetrain import exit_gain
    n, step = 400, 2.0
    d = [step * i for i in range(n)]
    kap = [0.03 if i < 20 else 0.0 for i in range(n)]
    def run(brake_at):      # out of a 22 m/s corner; a plan that rises slowly, then braking at brake_at m
        return [22.0 if i == 0 else (min(60.0, (22.0 ** 2 + 2 * 3.0 * step * i) ** 0.5) if step * i < brake_at else 15.0) for i in range(n)]
    drv = ([0.0, 100.0], [10.0, 10.0])
    far, short = [exit_gain(CAR, 3, 2, 28.5, 2.0, (d, run(x), kap, 800.0, 0.0), drv) for x in (350.0, 16.0)]
    held = corner_gain(CAR, 3, 2, 28.5, 2.0, (d, run(350.0), 800.0, 0.0))
    check("corner gear to the next braking: the early plan no longer hides 2nd's pull; nothing to gain where braking follows at once", far > 0.15 > held and short < 0.05, "%.3f against %.3f, %.3f" % (far, held, short))
    check("the same where the tyres have nothing left to give: no gain", exit_gain(CAR, 3, 2, 28.5, 2.0, (d, run(350.0), kap, 800.0, 0.0), ([0.0, 100.0], [2.0, 2.0])) < 0.01)
    # a loss measured at speed holds the drag of that speed; applied out of a slow corner it can stall the forecast car (2026-12-31: two
    # attempts ended with a traceback on their first forecast, the car rolled backwards off the start of the run)
    stalled = exit_gain(CAR, 3, 2, 28.5, 20.0, (d, run(350.0), kap, 800.0, 0.0), drv)
    check("a forecast car that would stall is not believed: the older forecast, held to the plan, answers", stalled == corner_gain(CAR, 3, 2, 28.5, 20.0, (d, run(350.0), 800.0, 0.0)), "%.3f" % stalled)
    import time
    t0 = time.perf_counter()
    for _ in range(10):
        exit_gain(CAR, 3, 2, 28.5, 2.0, (d, run(700.0), kap, 800.0, 0.0), drv)
    ms = (time.perf_counter() - t0) * 100.0
    check("cost of one forecast to the next braking (once a corner a lap)", ms < 20.0, "%.1f ms" % ms)
    import re
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "gtr2-drive-lap.py"), encoding="utf-8").read()
    gear, rest = [set(re.findall(r'opt_\["(\w+)"\] = ', x)) for x in (lambda i, j: (src[i:j], src[:i] + src[j:]))(src.index("gat_ = None      # plan H C2a"), src.index("if args.debug_stop and args.debug_stop[0] <= now"))]
    check("the gear code shares no stored value with the rest of the driver (K35 once overwrote K32's learner)", not (gear & rest) - {"mins"}, str(sorted(gear & rest)))      # mins: the cache is emptied on purpose after a factor update (plan M item 7)
    import time
    t0 = time.perf_counter()
    for _ in range(50):
        g(3, 4, v3, 60.0)
    ms = (time.perf_counter() - t0) * 20.0
    check("cost of one comparison", ms < 3.0, "%.2f ms" % ms)


def t_share():
    import drivetrain as D
    def run(hz, a=0.05):
        y = 0.0
        for _ in range(int(round(0.9 * hz))):
            y += D.share(a, 1.0 / hz) * (1.0 - y)
        return y
    v = [run(h) for h in (1.0 / D.LOOP, 60.0, 100.0)]
    check("filters reach the same value in 0.9 s at 44, 60 and 100 Hz", max(v) - min(v) < 0.002 and abs(D.share(0.05, D.LOOP) - 0.05) < 1e-12, "%.4f %.4f %.4f" % tuple(v))


if __name__ == "__main__":
    for f in (t_clutch, t_owner, t_gain, t_share):
        f()
    print("%d failed" % len(bad))
    sys.exit(1 if bad else 0)
