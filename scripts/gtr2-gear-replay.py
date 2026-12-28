"""Closed-loop replay of the driver's own gear decisions on recorded sessions (plan 12 section 48). Needs the car's files and full logs, not the game.

The gear block is cut out of gtr2-drive-lap.py and run as it is, with a simulated gearbox, on the recorded speeds, pedals and places. Where the simulated
gear differs from the recorded one the car's speed is integrated from the torque curve. With the options a session was driven with, the recorded gear
sequence comes back (check that first); then change the options and compare. numpy and polars are in requirements.txt.

    scripts/.venv/Scripts/python.exe -I scripts/gtr2-gear-replay.py LOG.csv [...] --options FILE [--extra "--flare-guard 1.5 --optimum-gear-predict 0.005"]
        [--no-clutch] [--scale 0.96] [--jitter 0.03]
FILE holds the driver options of the session (one line). --no-clutch: revs follow the wheels on the out lap too, as with --anti-stall-live.
"""
import argparse, collections, importlib.util, io, math, os, sys, textwrap, types
from pathlib import Path
import numpy as np, polars as pl
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "gtr2_driving"))
import cargears, drivetrain
from optimum import carbook

COLS = ["t", "lap", "gear", "rpm", "speed_field", "pos_duty", "pos_brake", "g_clutch", "rot_lr", "rot_rr", "ax", "az", "opt_s", "opt_vplan"]
ROLL, MASS, LOSS, TOP = 28.7, 1265.0, 2.8, 7433.0      # revs per (m/s x ratio); kg; m/s2 at speed; the recorded limiter (MC12)
src = open(os.path.join(HERE, "gtr2-drive-lap.py"), encoding="utf-8").read().replace("\r\n", "\n")


def cut(a, b):
    i = src.index(a)
    return textwrap.dedent(src[i:src.index(b, i)])


BLOCK = compile(cut("            glat_ = abs(tel[\"accel\"][0])", "            if args.debug_stop and args.debug_stop[0] <= now"), "gear block", "exec")


def options(text):
    ns = {"argparse": argparse, "__doc__": "x", "__file__": os.path.join(HERE, "gtr2-drive-lap.py"), "Path": Path, "os": os, "math": math}
    exec(cut("    ap = argparse.ArgumentParser(", "    args = ap.parse_args()\n"), ns)
    return ns["ap"].parse_known_args(["--aiw", "x", "--gear-opt", "--car-key", "gt/maserati_mc12"] + text.split())[0]


def load(path):
    b = open(path, "rb").read()
    d = pl.read_csv(io.BytesIO(b[b.find(b"t,game_dt"):]), comment_prefix="#", infer_schema_length=0, truncate_ragged_lines=True, columns=COLS).with_columns(pl.all().cast(pl.Float64, strict=False)).drop_nulls(["t", "gear", "rpm"]).fill_null(0.0)
    return {c: np.nan_to_num(d[c].to_numpy()) for c in COLS}


def plan_of(z):
    m = (z["lap"] >= 2) & (z["opt_vplan"] > 5)
    s, v, n = z["opt_s"][m], z["opt_vplan"][m], int(z["opt_s"].max() / 2) + 1
    b = (s / 2).astype(int).clip(0, n - 1)
    c, x = np.bincount(b, minlength=n), np.arange(n) * 2.0 + 1
    return x, np.interp(x, x[c > 0], np.bincount(b, v, n)[c > 0] / c[c > 0]), x[-1] + 1


def planner(args, s, v, length):
    """the part of the driver's pedal planner the gear block reads: the speed plan, the path's curvature on it and the car's drive table"""
    lon = types.SimpleNamespace(s=s, v=v, length=length, ds=2.0, kappa=None, scale=1.0)
    if args.optimum_path:
        with np.load(os.path.join(os.path.dirname(HERE), args.optimum_path)) as p:
            lon.kappa = np.interp(s, p["s"], p["kappa"], period=float(p["s"][-1]))
        g = carbook.CarBook("gt/maserati_mc12").ggv(grip=1.0)
        lon.gv, lon.drive = g["v"], g["ax_drive"]
    return lon


def replay(z, args, car, no_clutch=False, scale=1.0, jitter=0.0, start=60.0):
    g_, rng, why, cmd = car["gears"], np.random.default_rng(0), [], []
    s, v, length = plan_of(z)
    shared, opt = {"duty": 0, "brake": 0, "out": None}, {"lon": planner(args, s, v, length), "s_now": None}
    ns = dict(args=args, gearcar=car, cargears=cargears, drivetrain=drivetrain, np_=np, collections=collections, math=math, opt_=opt, shared=shared, rec={"phase": None}, kerb_until=0, track=types.SimpleNamespace(main=1, pit=2), chain=1,
              in_lane=False, off4=False, start_lap=0, last_shift=-9.0, t0=0.0, x=0.0, z=0.0, live_event=lambda *a: None, w=types.SimpleNamespace(dist=0.0), shift=lambda up, r="?": cmd.append((up, r)), threading=None)
    t, rg, wheel = z["t"], z["gear"].astype(int), (abs(z["rot_lr"]) + abs(z["rot_rr"])) / 2
    i0 = int(np.searchsorted(t, start))
    gear, pend, out, last_r, nxt, dv, tl = max(rg[i0], 1), None, [], 2000.0, 0.0, 0.0, float(t[i0])
    pull = lambda g, sp, free: 0.0 if free or ROLL * sp * g_[g - 1] >= TOP else cargears.torque(car, ROLL * sp * g_[g - 1]) * g_[g - 1] * ROLL / 9.5493 / MASS
    for i in range(i0, len(t)):
        if t[i] < nxt:
            continue
        nxt, now = t[i] + jitter * rng.random(), float(t[i])
        dt, tl, neutral, az, vr = min(now - tl, 0.1), now, False, float(z["az"][i]), float(z["speed_field"][i]) * scale
        sp, lap, r0 = max(1.0, vr + dv), int(z["lap"][i]), max(rg[i], 0)
        if pend:
            if now - pend[0] >= 0.12:
                gear, pend = max(1, min(len(g_), gear + (1 if pend[1] else -1))), None
            elif now - pend[0] >= 0.025:
                neutral = True
        if z["pos_brake"][i] > 0.1:
            dv *= max(0.0, 1 - dt / 0.15)      # both cars brake to the plan
        elif z["pos_duty"][i] > 0.95 and vr > 25 and (neutral != (r0 == 0) or r0 and r0 != gear):
            q = pull(gear, sp, neutral) - pull(r0 or gear, sp, r0 == 0)
            dv += q * dt; az -= q
        else:
            dv *= max(0.0, 1 - dt / 2.0)
        ws = float(wheel[i]) * sp / max(vr / scale, 0.1)
        clutch = z["g_clutch"][i] > 0.9 and sp < 20 and not no_clutch
        r = last_r = min(TOP, last_r if neutral else float(z["rpm"][i]) if clutch else max(ws * g_[gear - 1] * 9.5493, 1200.0))
        d, b = float(z["pos_duty"][i]), float(z["pos_brake"][i])
        shared.update(duty=d, brake=b, out=(0, d, b) if lap >= 1 else None)
        opt["s_now"] = float(z["opt_s"][i]) if lap >= 1 else None
        ns.update(now=now, dt=dt, speed=sp, tel=dict(gear=0 if neutral else gear, rpm=r, lap=lap, accel=[float(z["ax"][i]), 0, az], wheels=[{"rot": 0}, {"rot": 0}, {"rot": ws}, {"rot": ws}]))
        exec(BLOCK, ns)
        if cmd:
            if pend is None:
                pend = (now, cmd[0][0]); why.append((lap, cmd[0][1].rstrip("0123456789 ")))
            cmd.clear()
        out.append((now, gear, r, sp, lap, float(z["opt_s"][i])))
    return np.array(out), why


def changes(o):
    g = o[:, 1].astype(int)
    return [(int(g[j]), o[j, 0], int(o[j, 4]), o[j, 5]) for j in np.r_[0, np.where(np.diff(g) != 0)[0] + 1]]


def tally(o):
    c, n = changes(o), collections.Counter()
    for q in range(1, len(c) - 1):
        part, stay = "out" if c[q][2] == 0 else "flying", c[q + 1][1] - c[q][1]
        if c[q + 1][0] == c[q - 1][0] and stay < 0.8:
            n["given back within 0.8 s, " + part] += 1
        if q + 2 < len(c) and c[q + 1][0] == c[q - 1][0] and c[q + 2][0] == c[q][0] and stay < 4 and c[q + 2][1] - c[q + 1][1] < 4:
            n["a-b-a-b, " + part] += 1
    fly = np.isin(o[:, 4], [l for l in np.unique(o[:, 4]) if l > 0 and o[o[:, 4] == l, 3].min() > 15])
    hit, worst, run = (o[:, 2] > 7400) & fly, 0.0, 0.0
    for h, d in zip(hit, np.diff(o[:, 0], prepend=o[0, 0])):
        run = run + d if h and d < 0.2 else 0.0
        worst = max(worst, run)
    return c, n, worst


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("logs", nargs="+"); ap.add_argument("--options", required=True); ap.add_argument("--extra", default=""); ap.add_argument("--no-clutch", action="store_true"); ap.add_argument("--scale", type=float, default=1.0); ap.add_argument("--jitter", type=float, default=0.0)
    a = ap.parse_args()
    car, base, total = cargears.load("gt/maserati_mc12"), open(a.options).read(), collections.defaultdict(collections.Counter)
    for f in a.logs:
        z = load(f)
        if z["lap"].max() < 3:
            print(os.path.basename(f), "skipped: no plan recorded on two flying laps"); continue
        m = (z["gear"] >= 1) & (z["t"] > 60)
        rec = np.c_[z["t"][m], z["gear"][m], z["rpm"][m], z["speed_field"][m], z["lap"][m], z["opt_s"][m]]
        rows = [("recorded", rec, [])]
        for name, text, nc in [("replayed", "", False)] + ([("with extra", a.extra, a.no_clutch)] if a.extra else []):
            rows.append((name, *replay(z, options(base + " " + text), car, nc, a.scale if nc or text else 1.0, a.jitter if text else 0.0)))
        seq = {}
        for name, o, why in rows:
            c, n, worst = tally(o)
            seq[name] = ["-".join(str(x[0]) for x in c if x[2] == l) for l in sorted({x[2] for x in c})]
            total[name].update(n); total[name]["changes"] += len(c)
            print("%s %-10s changes %d, longest on the limiter %.2f s, %s %s" % (os.path.basename(f)[5:20], name, len(c), worst, dict(n), dict(collections.Counter(w[1] for w in why)) if name == "with extra" else ""))
        print("   laps with the recorded sequence: %d of %d" % (sum(x == y for x, y in zip(seq["recorded"], seq["replayed"])), len(seq["recorded"])))
    for k, v in total.items():
        print("total %-10s %s" % (k, dict(v)))


if __name__ == "__main__":
    main()
