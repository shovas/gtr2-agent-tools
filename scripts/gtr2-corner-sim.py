r"""Closed-loop screen of a speed plan through one stretch on the fitted `horizon` car (plan L, Track B): does the car stay on the track,
and how long does it take, when it drives a given speed plan along the optimum path?

Purpose: before a game run, reject speed plans the car cannot follow. The plant is the identified single-track car (steering and pedal
racks, delays, tyre curves, combined slip; `gtr2_driving/horizon/plant.py`) at 100 Hz. A simple driver closes the loop: pure-pursuit
steering at a speed-dependent preview with curvature feedforward, and pedals from the speed error to the plan with the plan's own
slope as feedforward. Each plan is first run as the speed plan the car really drove (the base), so the screen is relative: same
driver, same car, only the plan changes. Reports per plan: time over the stretch, minimum speed, the largest distance beyond a
boundary line (positive = the car's centre outside it) and the largest sideslip.

Usage:   scripts\.venv\Scripts\python.exe -I scripts\gtr2-corner-sim.py <full_<stamp>.csv> --from 2950 --to 3300 [--env-laps 2-4] [--pct 97]
Needs numpy; reads the fitted model (gtr2_driving/learned/*.horizon_model_k24.json, from gtr2-vehicle-id.py) and the car's game files.
"""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "gtr2_driving"))
sys.path.insert(0, str(HERE))
import cargears  # noqa: E402
from horizon import model as hm  # noqa: E402
from horizon import plant as hp  # noqa: E402
from horizon import controller as hc  # noqa: E402
from gtr2_driving.optimum import longitudinal as olo  # noqa: E402

_spec = importlib.util.spec_from_file_location("ledger", HERE / "gtr2-ledger.py")
ledger = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ledger)


def run(P, car, path, s0, s1, v0, vplan, kp=1.0):
    i0 = int(np.argmin(np.abs(path.s - s0)))
    pl = hp.Plant(P, car, path.X[i0], path.Y[i0], path.psi[i0], v0)
    idx = np.array([i0])
    t, worst, vmin, beta = 0.0, -99.0, 99.0, 0.0
    ds = path.ds
    while True:
        idx, n, ps, sa = path.locate(np.array([pl.X]), np.array([pl.Y]), idx)
        s = float(sa[0])
        if s >= s1 + (path.length if s1 < s0 else 0.0) or t > 60.0:
            break
        i = int(idx[0]) % path.n
        u = pl.u
        # boundary: n is metres right of the path; room_r/room_l are distances to the lines
        out = max(float(n[0]) - path.raw_r[i], -float(n[0]) - path.raw_l[i])
        worst = max(worst, out)
        vmin = min(vmin, u)
        beta = max(beta, abs(pl.beta))
        if out > 3.0:
            return dict(time=float("nan"), off=out, vmin=vmin, beta=np.degrees(beta), s=s)
        # pure pursuit on the path
        look = max(6.0, 0.45 * u)
        j = (i + int(look / ds)) % path.n
        dx, dy = path.X[j] - pl.X, path.Y[j] - pl.Y
        ang = np.arctan2(dx, dy) - pl.psi
        ang = (ang + np.pi) % (2 * np.pi) - np.pi
        delta = np.arctan2(2.0 * hm.WHEELBASE * np.sin(ang), max(np.hypot(dx, dy), 1.0))
        steer = float(np.clip(delta / np.interp(u, hm.GAIN_V, P["gain"]), -1.0, 1.0))
        vt = float(np.interp(s % path.length, path.s, vplan, period=path.length))
        vt2 = float(np.interp((s + max(u, 5.0) * 0.3) % path.length, path.s, vplan, period=path.length))
        a_ff = (vt2 * vt2 - vt * vt) / (2.0 * max(u, 5.0) * 0.3)
        a_cmd = a_ff + kp * 2.0 * (vt - u)
        pedal = float(np.clip(a_cmd / 6.0, -1.0, 1.0)) if a_cmd >= 0 else float(np.clip(a_cmd / 15.0, -1.0, 0.0))
        pl.advance(steer, pedal, 0.02)
        t += 0.02
    return dict(time=t, off=worst, vmin=vmin, beta=np.degrees(beta), s=s)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("log")
    ap.add_argument("--from", dest="s0", type=float, required=True)
    ap.add_argument("--to", dest="s1", type=float, required=True)
    ap.add_argument("--env-laps", default="2-4")
    ap.add_argument("--trial-laps", default="5-10")
    ap.add_argument("--pct", type=float, nargs="+", default=[90.0, 95.0, 97.0])
    ap.add_argument("--model", default=str(HERE / "gtr2_driving" / "learned" / "4imol_gt_maserati_mc12.horizon_model_k24.json"))
    ap.add_argument("--path", default=str(HERE / "gtr2_ui" / "runs" / "optimum" / "optimum_path.npz"))
    args = ap.parse_args()
    P = json.loads(Path(args.model).read_text())
    car = cargears.load("gt/maserati_mc12")
    p = dict(np.load(args.path))
    path = hc.Path(p["s"], p["x"], p["z"], p["kappa"], p["v"], 6.0, judge_l=p["room_l"], judge_r=p["room_r"])
    d = ledger.read_log(args.log)
    a, b = map(int, args.trial_laps.split("-"))
    k = (d["lap"] >= a) & (d["lap"] <= b)
    S, VP, V = d["opt_s"][k], d["opt_vplan"][k], d["speed_field"][k]
    idx = np.searchsorted(p["s"], S) % len(p["s"])
    old = np.array([np.median(VP[idx == i]) if (idx == i).any() else np.nan for i in range(len(p["s"]))])
    old = np.interp(np.arange(len(old)), np.where(~np.isnan(old))[0], old[~np.isnan(old)])
    near = np.abs(((S - args.s0) + 2000) % path.length - 2000) < 5
    v0 = float(np.median(V[near]))
    obs = []
    for lap in range(a, b + 1):
        m = d["lap"] == lap
        r = (d["opt_s"][m] - args.s0) % path.length
        w = np.where(r < (args.s1 - args.s0) % path.length)[0]
        if len(w) > 10:
            brk = np.where(np.diff(w) > 5)[0]
            if len(brk):
                w = max(np.split(w, brk + 1), key=len)
            obs.append(d["t"][m][w[-1]] - d["t"][m][w[0]])
    print("stretch %.0f to %.0f m, entry %.1f m/s; the car in the game: median %.2f s" % (args.s0, args.s1, v0, float(np.median(obs))))
    plans = {"driven plan": old}
    ea, eb = map(int, args.env_laps.split("-"))
    ok = (d["lap"] >= ea) & (d["lap"] <= eb) & (d["speed_field"] > 15)
    v, al, lat, br = d["speed_field"][ok], -d["az"][ok], np.abs(d["ax"][ok]), d["g_brake"][ok]
    bn = (v // 5).astype(int)
    ev = np.arange(2.5, 100, 5.0)
    for pc in args.pct:
        def pct(mask, val):
            ks = [k_ for k_ in sorted(set(bn[mask])) if (mask & (bn == k_)).sum() >= 30]
            return np.array([5 * k_ + 2.5 for k_ in ks]), np.array([np.percentile(val[mask & (bn == k_)], pc) for k_ in ks])
        lv, la = pct(np.abs(al) < 2, lat)
        bv, ba = pct((al < -2) & (br > 0.3), -al)
        plans["envelope p%g" % pc] = olo.env_plan(p["s"], p["kappa"], ev, np.interp(ev, lv, la), np.interp(ev, bv, ba))
    for name, vp in plans.items():
        r = run(P, car, path, args.s0, args.s1, v0, vp)
        print("  %-16s time %6.2f s  min speed %5.1f  worst beyond a line %+5.2f m  max sideslip %4.1f deg%s"
              % (name, r["time"], r["vmin"], r["off"], r["beta"], "" if r["time"] == r["time"] else "  OFF at %.0f m" % r["s"]))


if __name__ == "__main__":
    main()
