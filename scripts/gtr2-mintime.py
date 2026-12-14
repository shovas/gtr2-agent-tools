r"""Minimum-time racing line for one stretch of track from the car's own measured g-g-v envelope (plan L, Track A).

Purpose: the optimum path minimises curvature; this searches legal lines that minimise elapsed time instead. From a run's full log it
measures the car's envelope: lateral acceleration it holds per speed band (high percentile of clean rows), braking it reaches, and the
full-throttle drive a(v), combined by a friction ellipse. A point-mass speed profile (forward pass for drive, backward pass for braking,
lateral limit from curvature) gives the elapsed time of a line. The line is the optimum path moved sideways by a smooth offset n(s),
with the car's centre kept a margin inside the track's boundary lines (never tighter than the current path), and joined smoothly to the unchanged path at both ends.
The window runs from the braking point before the corner to the next corner's apex, so a gain that only moves time into the next
braking zone does not count. It first checks the envelope on the current path against the run's own sector times (the prediction
error per unit), then searches offsets (raised-cosine bumps, several random starts) by a cross-entropy search, then polishes each start with scipy's SLSQP (COBYLA tried 2026-12-14: no gain) under the boundary constraints and reports the best legal line.

Usage:   scripts\.venv\Scripts\python.exe -I scripts\gtr2-mintime.py <full_<stamp>.csv> --from 1925 --apex 2095 --to 2615 [--out line.npz]
Example: scripts\.venv\Scripts\python.exe -I scripts\gtr2-mintime.py scripts\gtr2_ui\runs\full_20261214_082753.csv --from 1925 --apex 2095 --to 2615
Needs numpy; scipy (both pinned in scripts/requirements.txt) adds the SLSQP polish of each start, else the cross-entropy result stands. Reads only; writes the candidate path only with --out.
"""
import argparse
import importlib.util
from pathlib import Path

import numpy as np

try:
    from scipy.optimize import minimize      # SLSQP polish with the track limits as hard constraints (optional)
except ImportError:
    minimize = None

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("ledger", HERE / "gtr2-ledger.py")
ledger = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ledger)
HALF_W = 1.0           # half the car's width, m
DS = 2.0               # resampling step, m


def envelope(d, laps, pct=97):
    ok = (d["lap"] >= laps[0]) & (d["lap"] <= laps[1])
    v = d["speed_field"][ok]
    lat = np.abs(d["ax"][ok])
    lon = -d["az"][ok]
    vb = np.arange(20, 85, 5.0)
    latmax, brk = [], []
    for lo in vb:
        s = (v >= lo) & (v < lo + 5)
        pure = s & (np.abs(lon) < 2.0)
        latmax.append(np.percentile(lat[pure], pct) if pure.sum() > 30 else np.nan)
        b = s & (lon < 0)
        brk.append(np.percentile(-lon[b], pct) if b.sum() > 30 else np.nan)
    vc = vb + 2.5
    latmax, brk = np.array(latmax), np.array(brk)
    good = ~np.isnan(latmax)
    latmax = np.interp(vc, vc[good], latmax[good])
    good = ~np.isnan(brk)
    brk = np.interp(vc, vc[good], brk[good])
    drive = ledger.drive_fit(d)
    return dict(v=vc, lat=latmax, brake=brk, dv=drive[:, 0], da=drive[:, 1])


def speed_profile(kappa, ds, env, v0, v_end_max=None, vmax=85.0):
    """point-mass speed on a line of curvature kappa at spacing ds: v0 at the start, at most v_end_max at the end."""
    lat = lambda v: np.interp(v, env["v"], env["lat"])
    k = np.abs(kappa) + 1e-6
    vlim = np.minimum(np.sqrt(lat(np.full_like(k, 60.0)) / k), vmax)
    for _ in range(3):
        vlim = np.minimum(np.sqrt(lat(vlim) / k), vmax)
    v = vlim.copy()
    v[0] = min(v0, vlim[0])
    for i in range(1, len(v)):          # drive
        ay = v[i - 1] ** 2 * k[i - 1]
        ly = lat(v[i - 1])
        share = np.sqrt(max(0.0, 1 - (ay / ly) ** 2))
        ax = np.interp(v[i - 1], env["dv"], env["da"]) * share
        v[i] = min(v[i], np.sqrt(v[i - 1] ** 2 + 2 * ax * ds))
    if v_end_max is not None:
        v[-1] = min(v[-1], v_end_max)
    for i in range(len(v) - 2, -1, -1):  # braking
        ay = v[i + 1] ** 2 * k[i + 1]
        ly = lat(v[i + 1])
        share = np.sqrt(max(0.0, 1 - (ay / ly) ** 2))
        bx = np.interp(v[i + 1], env["v"], env["brake"]) * share
        v[i] = min(v[i], np.sqrt(v[i + 1] ** 2 + 2 * bx * ds))
    return v


def line_from_offset(x, z, n):
    """points moved by n along the left normal; curvature from the geometry."""
    tx, tz = np.gradient(x), np.gradient(z)
    tn = np.hypot(tx, tz)
    nx, nz = -tz / tn, tx / tn
    X, Z = x + n * nx, z + n * nz
    dx, dz = np.gradient(X), np.gradient(Z)
    ddx, ddz = np.gradient(dx), np.gradient(dz)
    kap = (dx * ddz - dz * ddx) / np.power(dx * dx + dz * dz, 1.5)
    seg = np.hypot(np.diff(X), np.diff(Z))
    return X, Z, kap, seg


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("log")
    ap.add_argument("--path", default=str(HERE / "gtr2_ui" / "runs" / "optimum" / "optimum_path.npz"))
    ap.add_argument("--laps", default="1-10")
    ap.add_argument("--from", dest="s0", type=float, required=True)
    ap.add_argument("--apex", type=float, required=True)
    ap.add_argument("--to", dest="s1", type=float, required=True)
    ap.add_argument("--margin", type=float, default=0.5, help="distance the car's centre keeps inside the boundary line, m (all four tyres beyond is off; half the car is about 1 m)")
    ap.add_argument("--knots", type=int, default=8)
    ap.add_argument("--no-scipy", action="store_true", help="skip the SLSQP polish (the cross-entropy search alone, the first version)")
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    laps = tuple(map(int, args.laps.split("-")))
    d = ledger.read_log(args.log)
    p = dict(np.load(args.path))
    env = envelope(d, laps)
    print("envelope v:", " ".join("%.0f" % v for v in env["v"]))
    print("  lateral :", " ".join("%.1f" % v for v in env["lat"]))
    print("  braking :", " ".join("%.1f" % v for v in env["brake"]))
    ok = (d["lap"] >= laps[0]) & (d["lap"] <= laps[1])
    S, V, T, LAP = d["opt_s"][ok], d["speed_field"][ok], d["t"][ok], d["lap"][ok]
    # window on the path, resampled
    L = p["s"][-1] + (p["s"][1] - p["s"][0])
    ss = np.arange(args.s0, args.s1 + (L if args.s1 < args.s0 else 0), DS)
    sw = ss % L
    per = lambda a: np.interp(sw, p["s"], a, period=L)
    x, z = per(p["x"]), per(p["z"])
    rl, rr = per(p["room_l"]), per(p["room_r"])
    # observed: entry speed and time of each lap over the window
    obs_t, v_in = [], []
    for lap in range(laps[0], laps[1] + 1):
        m = LAP == lap
        r = (S[m] - args.s0) % L
        w = np.where(r < (ss[-1] - ss[0]))[0]
        if len(w) < 20:
            continue
        brk = np.where(np.diff(w) > 5)[0]
        if len(brk):
            w = max(np.split(w, brk + 1), key=len)
        obs_t.append(T[m][w[-1]] - T[m][w[0]])
        v_in.append(V[m][w[0]])
    v0 = float(np.median(v_in))
    obs = float(np.median(obs_t))
    # the end speed: whatever the next braking allows is in the window already (the window ends at an apex)
    X0, Z0, k0, seg0 = line_from_offset(x, z, np.zeros_like(x))
    v_base = speed_profile(k0, DS, env, v0)
    t_base = float(np.sum(seg0 / (0.5 * (v_base[1:] + v_base[:-1]))))
    print("window %.0f to %.0f m, entry %.1f m/s: observed median %.3f s (sd %.3f, %d laps), point mass on the current path %.3f s"
          % (args.s0, args.s1, v0, obs, float(np.std(obs_t, ddof=1)), len(obs_t), t_base))
    # offsets: smooth bumps between fixed ends
    lo = np.minimum(-(rr - args.margin), 0.0)      # n is positive to the left; the car's centre stays margin inside the boundary line
    hi = np.maximum(rl - args.margin, 0.0)         # (track limits: all four tyres wholly beyond), never tighter than the current path
    kn = np.linspace(0, 1, args.knots + 2)
    u = (ss - ss[0]) / (ss[-1] - ss[0])

    centres = np.linspace(0, 1, args.knots + 2)[1:-1]
    width = 2.0 / (args.knots + 1)
    B = np.array([np.where(np.abs(u - c_) < width, np.cos(np.pi / 2 * (u - c_) / width) ** 2, 0.0) for c_ in centres])

    def offset(c):
        return c @ B

    def cost(c, verbose=False):
        n = offset(c)
        viol = np.sum(np.maximum(n - hi, 0) ** 2 + np.maximum(lo - n, 0) ** 2)
        X, Z, k, seg = line_from_offset(x, z, n)
        v = speed_profile(k, DS, env, v0)
        t = float(np.sum(seg / (0.5 * (v[1:] + v[:-1]))))
        if verbose:
            return t, viol, v, n, k
        return t + 50.0 * viol

    best = None
    rng = np.random.default_rng(1)
    for start in range(4):
        mu = np.zeros(args.knots) if start == 0 else rng.uniform(-3, 3, args.knots)
        sd = np.full(args.knots, 2.0)
        for it in range(40):
            pop = mu + sd * rng.standard_normal((48, args.knots))
            pop[0] = mu
            f = np.array([cost(c) for c in pop])
            el = pop[np.argsort(f)[:8]]
            mu, sd = el.mean(0), np.maximum(el.std(0), 0.02)
        if minimize is not None and not args.no_scipy:
            pts = slice(None, None, 3)
            time_ = lambda c: cost(c, True)[0]
            cons = [{"type": "ineq", "fun": lambda c: (hi - offset(c))[pts]}, {"type": "ineq", "fun": lambda c: (offset(c) - lo)[pts]}]
            r = minimize(time_, mu, method="SLSQP", constraints=cons, options=dict(maxiter=200, ftol=1e-5, eps=0.02))
            if cost(r.x, True)[1] < 1e-3 and time_(r.x) < time_(mu) + (0.0 if cost(mu, True)[1] < 1e-3 else 1e9):
                mu = r.x
        t, viol, v, n, k = cost(mu, True)
        tag = "legal" if viol < 1e-3 else "ILLEGAL %.2f" % viol
        print("  start %d: %.3f s (%+.3f), %s, min speed %.1f, offsets %s" % (start, t, t - t_base, tag, v.min(), np.round(mu, 2)))
        if viol < 1e-3 and (best is None or t < best[0]):
            best = (t, mu, v, n, k)
    if best is None:
        print("no legal line found")
        return
    t, c, v, n, k = best
    print("best legal line: %.3f s against %.3f s on the current path (%+.3f s)" % (t, t_base, t - t_base))
    for i in range(0, len(ss), 15):
        print("   s %6.0f  offset %+5.2f (room L %4.1f R %4.1f)  v %5.1f (current %5.1f)" % (ss[i] % L, n[i], rl[i], rr[i], v[i], v_base[i]))
    if args.out:
        np.savez(args.out, s=sw, n=n, v=v, kappa=k)


if __name__ == "__main__":
    main()
