"""Offline model of engine, clutch and rear wheels at a slow corner: what the anti-stall and the gear choice do (plan 12 section 47).

Starts from a recorded signal log at a time just before the clutch goes in, and drives on with the car's own torque curve, engine inertia and
gears, for four versions of the logic:
  old      anti-stall under 2000 rpm, clutch in for 1 s and out over 0.5 s, changes up on any revs
  guard    old + --flare-guard
  live     --anti-stall-live: clutch in only when the revs the wheels give are about to pass the stall limit, out as soon as they are safe
  both     live + guard
The driver asks for the speed it asked for in the recording, as a function of distance. `old` against the recording is the check of the model.
Adds nothing to the dependencies: numpy and polars are in requirements.txt. Game not needed, except for the car's files.

    scripts/.venv/Scripts/python.exe -I scripts/gtr2-clutch-sim.py LOG.csv --at 89.0 [--at 108.5] [--seconds 4.5]
"""
import argparse, io, os, sys
import numpy as np, polars as pl
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gtr2_driving import cargears, drivetrain

MASS, INERTIA, CLUTCH, RADIUS = 1265.0, 0.315, 1400.0, 0.322      # kg with about 20 L; kg m2 engine + clutch; N m (all from the car's files); m
K_DUTY = 0.45      # throttle per m/s under the wanted speed: read from the recording
TAU_PEDAL = 0.08
RAD = 9.5493


def load(path):
    b = open(path, "rb").read()
    c = ["t", "gear", "rpm", "speed_field", "pos_duty", "pos_brake", "rot_lr", "rot_rr", "g_clutch", "vx", "vz"]
    return pl.read_csv(io.BytesIO(b[b.find(b"t,game_dt"):]), comment_prefix="#", infer_schema_length=0, truncate_ragged_lines=True, columns=c).with_columns(pl.all().cast(pl.Float64, strict=False)).drop_nulls()


def simulate(car, rec, t0, seconds, mode, safe=1400.0, trace=None):
    d = rec.filter(pl.col("t").is_between(t0, t0 + seconds + 2.0))
    a = {c: d[c].to_numpy() for c in d.columns}
    a["t"] = a["t"] - t0
    dist = np.concatenate([[0.0], np.cumsum(np.diff(a["t"]) * a["speed_field"][:-1])])
    brk = a["pos_brake"]
    # the speed the driver wants, by distance: read off the throttle where it is neither shut nor flat out; flat out only says "at least"
    part = (a["pos_duty"] > 0.02) & (a["pos_duty"] < 0.97) & (brk < 0.2)
    want = np.interp(dist, dist[part], (a["speed_field"] + a["pos_duty"] / K_DUTY)[part])
    want = np.where(a["pos_duty"] >= 0.97, np.maximum(want, a["speed_field"] + 1.0 / K_DUTY), want)
    slow = -np.gradient(np.convolve(np.pad(a["speed_field"], 4, mode="edge"), np.ones(9) / 9, "valid"), a["t"])      # recorded deceleration, used while the brake is on
    rot = (abs(a["rot_lr"]) + abs(a["rot_rr"])) / 2.0
    radius = float(np.median((a["speed_field"] / np.maximum(rot, 1.0))[a["g_clutch"] > 0.95])) if (a["g_clutch"] > 0.95).any() else RADIUS      # speed over wheel speed while the wheels only roll (above the tyre's radius in a corner: the car slides a little)
    # the rolling and cornering drag: from the recording with the clutch fully in and the brake off
    inn = (a["g_clutch"] > 0.95) & (brk < 0.01)
    v_in, t_in = a["speed_field"][inn], a["t"][inn]
    near = t_in < t_in[0] + 0.9 if len(t_in) else []
    drag = -np.polyfit(t_in[near], v_in[near], 1)[0] if len(t_in) > 10 else 1.8
    v, n, gear, t, s = float(a["speed_field"][0]), float(a["rpm"][0]), int(a["gear"][0]), 0.0, 0.0
    duty, cl, cl_t, kind, last, shifting, pending = float(a["pos_duty"][0]), 0.0, -9.0, None, -9.0, -1.0, None
    live = drivetrain.LiveClutch(safe) if mode in ("live", "both") else None
    grip = np.where(brk > 0.05, np.clip(rot * radius / np.maximum(a["speed_field"], 1.0), 0.0, 1.0), 1.0)      # share of rolling speed the driven wheels turned at under the brake: one was locking in the recording
    sp = cargears.ShiftPoint(7300.0)
    dt, out, presses, shifts, limiter = 0.001, [], 0, [], 0.0
    ctl = 0.0
    while t < seconds:
        g = car["gears"][gear - 1]
        w = v / radius
        implied = w * g * RAD
        brake = float(np.interp(s, dist, brk))
        if t >= ctl:      # the control loop, 50 a second
            ctl += 0.02
            target = float(np.interp(s, dist, want))
            dem = min(1.0, max(0.0, K_DUTY * (target - v))) if brake < 0.2 else 0.0
            duty += (dem - duty) * min(1.0, 0.02 / TAU_PEDAL)
            if live is None:
                if n < 2000.0 and t - cl_t > 1.5:
                    cl_t, kind, presses = t, "fixed", presses + 1
            else:
                was = live.state
                cl, down = live.step(t, w * float(np.interp(s, dist, grip)), 0 if shifting > t else gear, car["gears"], n, car["limit"], brake, duty, False, v)
                presses += live.state == "in" and was != "in"
                if down and t - last > 0.4:
                    last, pending = t, gear - 1
            fl = mode in ("guard", "both") and cargears.flaring(n, w, g, 1.5)
            if shifting < t and pending is None and t - last > 0.5:
                up = sp.step(t, n, gear)
                if gear < 5 and up and duty > 0.5 and not fl and (gear < 3 or v / RADIUS * g * RAD > 0.5 * car["limit"]):      # --limiter-sanity 0.5
                    last, pending = t, gear + 1
                elif brake < 0.05 and not fl and not (gear >= 3 and n > 1.5 * v / RADIUS * g * RAD) and cargears.best_gear(car, n, gear, 1.0, 0.95, hysteresis=1.04, down_hysteresis=1.1) == gear - 1 and gear > 2:
                    last, pending = t, gear - 1
            if pending is not None:
                shifts.append("%d-%d at %.2f" % (gear, pending, t))
                shifting, gear, pending = last + 0.12, pending, None
        if kind == "fixed":
            q = t - cl_t
            cl = 1.0 if q < 1.0 else max(0.0, 1.0 - (q - 1.0) / 0.5)
        g = car["gears"][gear - 1]
        nw = v / radius * float(np.interp(s, dist, grip)) * g * RAD
        te = duty * cargears.torque(car, n) - (1.0 - duty) * 60.0 if n < car["limit"] else 0.0
        if n < 1250.0:
            te = max(te, 80.0)      # the idle governor
        cap = 0.0 if shifting > t else CLUTCH * (1.0 - cl)      # linear: the recorded pull against pedal position fits 1400 N m x (1 - pedal) within about 10 %
        slip = n - nw
        need = te - INERTIA * (-slip / RAD) / 0.02      # torque that closes the slip in 20 ms
        tc = max(-cap, min(cap, need))
        tc = max(-9000.0 * RADIUS / g, min(9000.0 * RADIUS / g, tc))      # the rear tyres' limit in the corner
        n = max(0.0, min(car["limit"] + 5.0, n + (te - tc) / INERTIA * RAD * dt))
        v = max(0.0, v + (tc * g / RADIUS / MASS - max(drag, float(np.interp(s, dist, slow)) if brake > 0.05 else 0.0)) * dt)
        s += v * dt; t += dt
        limiter += dt if n > car["limit"] - 60.0 else 0.0
        out.append((t, v, n, gear, cl, duty, s))
    return np.array(out), dict(presses=presses, shifts=shifts, limiter=limiter, drag=drag, radius=radius), a, dist


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--trace", action="store_true", help="also print the old logic beside the recording");
    ap.add_argument("log"); ap.add_argument("--at", type=float, action="append", required=True); ap.add_argument("--seconds", type=float, default=4.5); ap.add_argument("--car", default="gt/maserati_mc12")
    args = ap.parse_args()
    from gtr2_driving import cargears as cg
    car = cg.load(args.car)
    rec = load(args.log)
    for t0 in args.at:
        print("== from t %.1f" % t0)
        base = None
        for mode in ("old", "guard", "live", "both"):
            o, r, a, dist = simulate(car, rec, t0, args.seconds, mode)
            if base is None:
                ok = a["t"] <= args.seconds
                vm, nm = np.interp(a["t"][ok], o[:, 0], o[:, 1]), np.interp(a["t"][ok], o[:, 0], o[:, 2])
                print("   model against recording: speed rms %.2f m/s, revs rms %.0f, lowest speed %.1f (recorded %.1f), drag %.1f m/s2, rolling radius %.3f m" % (np.sqrt(np.mean((vm - a["speed_field"][ok]) ** 2)), np.sqrt(np.mean((nm - a["rpm"][ok]) ** 2)), vm.min(), a["speed_field"][ok].min(), r["drag"], r["radius"]))
                base = o[-1, 6]
                print("   recorded: %.2f s on the limiter, time to %.0f m %.2f s" % (np.gradient(a["t"][ok])[a["rpm"][ok] > car["limit"] - 60].sum(), base * 0.95, np.interp(base * 0.95, dist, a["t"])))
                if args.trace:
                    for q in np.arange(0.0, args.seconds, 0.2):
                        f = lambda k: np.interp(q, o[:, 0], o[:, k]); h = lambda k: np.interp(q, a["t"], a[k])
                        print("      %.1f s  speed %.1f (%.1f)  revs %.0f (%.0f)  gear %.0f (%.0f)  clutch %.1f (%.1f)  throttle %.2f (%.2f)" % (q, f(1), h("speed_field"), f(2), h("rpm"), f(3), h("gear"), f(4), h("g_clutch"), f(5), h("pos_duty")))
            print("   %-6s clutch presses %d, changes %s, on the limiter %.2f s, lowest speed %.1f, time to %.0f m %.2f s, speed there %.1f" % (mode, r["presses"], r["shifts"], r["limiter"], o[:, 1].min(), base * 0.95, np.interp(base * 0.95, o[:, 6], o[:, 0]), np.interp(base * 0.95, o[:, 6], o[:, 1])))


if __name__ == "__main__":
    main()
