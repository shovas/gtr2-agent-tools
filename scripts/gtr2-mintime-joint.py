r"""Minimum-time path and speed for one stretch as one constrained problem in squared speed (plan L, Track A, the optimiser review's item 1).

Purpose: gtr2-mintime.py nests a point-mass speed solver (min/max passes) inside a search over a few offset bumps, so the lap time has
kinks and the search stalls. Here the lateral offset n_i and the squared speed b_i = v_i^2 at every point are the variables:
    minimise   sum ds_i (1 - n_i k0_i) * 2 / (sqrt b_i + sqrt b_i+1)              (elapsed time along the offset line)
    subject to (b_i+1 - b_i) / 2 ds_i' and b_i k_i combined in a friction ellipse whose axes are the measured drive or braking and the
               measured lateral limit at that speed; lo_i <= n_i <= hi_i (boundary lines); n and its slope zero at both ends; b_0 = v_0^2
with k_i = k0_i / (1 - n_i k0_i) + n_i'' (the offset line's curvature; checked against the exact geometry to 2e-5 1/m).
Solved by scipy (trust-constr or SLSQP, same start, constraints and budget, both reported), first on the fixed current path (n = 0,
a check against gtr2-mintime.py's point mass) and then jointly. Every answer is re-evaluated with gtr2-mintime.py's own point-mass
evaluator on the exact geometry and scored under several envelope percentiles (robustness).

Usage:   scripts\.venv\Scripts\python.exe -I scripts\gtr2-mintime-joint.py <full_<stamp>.csv> --from 1925 --to 2615 [--pct 97] [--solver both]
Needs numpy and scipy (scripts/requirements.txt). Reads only; --out writes the candidate offsets.
"""
import argparse
import functools
import importlib.util
import time
from pathlib import Path

import numpy as np
from scipy.optimize import Bounds, NonlinearConstraint, minimize

print = functools.partial(print, flush=True)      # noqa: A001 (live progress)
HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("mintime", HERE / "gtr2-mintime.py")
mt = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mt)
DS = 2.0


def build(args, env):
    p = dict(np.load(args.path))
    L = p["s"][-1] + (p["s"][1] - p["s"][0])
    ss = np.arange(args.s0, args.s1 + (L if args.s1 < args.s0 else 0), DS)
    sw = ss % L
    per = lambda a: np.interp(sw, p["s"], a, period=L)
    x, z = per(p["x"]), per(p["z"])
    _, _, k0, _ = mt.line_from_offset(x, z, np.zeros_like(x))
    lo = np.minimum(-(per(p["room_r"]) - args.margin), 0.0)
    hi = np.maximum(per(p["room_l"]) - args.margin, 0.0)
    return dict(x=x, z=z, k0=k0, lo=lo, hi=hi, ss=ss, sw=sw)


def problem(g, env, v0, joint):
    N = len(g["k0"])
    k0 = g["k0"]
    lat = lambda v: np.interp(v, env["v"], env["lat"])
    drv = lambda v: np.maximum(np.interp(v, env["dv"], env["da"]), 0.3)
    brk = lambda v: np.interp(v, env["v"], env["brake"])

    def split(xv):
        if joint:
            return xv[:N], xv[N:]
        return np.zeros(N), xv

    def time_(xv):
        n, b = split(xv)
        v = np.sqrt(np.maximum(b, 1.0))
        ds = DS * (1.0 - n * k0)
        return float(np.sum(ds[:-1] * 2.0 / (v[1:] + v[:-1])))

    def cons(xv):
        n, b = split(xv)
        v = np.sqrt(np.maximum(b, 1.0))
        nn = np.zeros(N)
        nn[1:-1] = (n[2:] - 2 * n[1:-1] + n[:-2]) / DS ** 2
        k = k0 / (1.0 - n * k0) + nn
        ay = b * k
        ds = DS * (1.0 - n * k0)
        ax = (b[1:] - b[:-1]) / (2.0 * ds[:-1])
        vm = 0.5 * (v[1:] + v[:-1])
        r2 = (0.5 * (ay[1:] + ay[:-1]) / lat(vm)) ** 2
        up = 1.0 - (np.maximum(ax, 0.0) / drv(vm)) ** 2 - r2
        dn = 1.0 - (np.minimum(ax, 0.0) / brk(vm)) ** 2 - r2
        latc = 1.0 - (ay / lat(v)) ** 2
        out = [up, dn, latc]
        if joint:
            out.append(np.array([n[0], n[1] - n[0], n[-1], n[-1] - n[-2]]) * 10.0)
        return np.concatenate(out)

    lb_extra = 4 if joint else 0
    ncon = (N - 1) * 2 + N + lb_extra
    lb = np.zeros(ncon)
    ub = np.full(ncon, np.inf)
    if joint:
        lb[-4:], ub[-4:] = 0.0, 0.0
    bl = np.r_[g["lo"] if joint else [], np.full(N, 25.0)]
    bu = np.r_[g["hi"] if joint else [], np.full(N, 95.0 ** 2)]
    bl[(N if joint else 0)] = bu[(N if joint else 0)] = v0 * v0       # the entry speed is given
    return time_, NonlinearConstraint(cons, lb, ub), Bounds(bl, bu), split


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("log")
    ap.add_argument("--path", default=str(HERE / "gtr2_ui" / "runs" / "optimum" / "optimum_path.npz"))
    ap.add_argument("--laps", default="1-10")
    ap.add_argument("--from", dest="s0", type=float, required=True)
    ap.add_argument("--to", dest="s1", type=float, required=True)
    ap.add_argument("--pct", type=float, default=97.0)
    ap.add_argument("--robust", type=float, nargs="*", default=[90.0, 95.0, 97.0])
    ap.add_argument("--margin", type=float, default=0.5)
    ap.add_argument("--solver", choices=("slsqp", "trust-constr", "both"), default="both")
    ap.add_argument("--maxiter", type=int, default=300)
    ap.add_argument("--ds", type=float, default=5.0, help="grid step, m (the point-mass evaluator still checks on 2 m)")
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    global DS
    DS = args.ds
    laps = tuple(map(int, args.laps.split("-")))
    d = mt.ledger.read_log(args.log)
    envs = {pc: mt.envelope(d, laps, pc) for pc in sorted(set(args.robust + [args.pct]))}
    env = envs[args.pct]
    g = build(args, env)
    ok = (d["lap"] >= laps[0]) & (d["lap"] <= laps[1])
    S, V = d["opt_s"][ok], d["speed_field"][ok]
    near = np.abs(((S - args.s0) + 2000) % 4890 - 2000) < 4
    v0 = float(np.median(V[near]))

    s2 = np.arange(g["ss"][0], g["ss"][-1], 2.0)
    x2, z2 = np.interp(s2, g["ss"], g["x"]), np.interp(s2, g["ss"], g["z"])

    def evaluate(n, e):
        _, _, k, seg = mt.line_from_offset(x2, z2, np.interp(s2, g["ss"], n))
        v = mt.speed_profile(k, 2.0, e, v0)
        return float(np.sum(seg / (0.5 * (v[1:] + v[:-1]))))

    base = {pc: evaluate(np.zeros(len(g["k0"])), e) for pc, e in envs.items()}
    print("window %.0f to %.0f m, %d points, entry %.1f m/s; point mass on the current path: %s"
          % (args.s0, args.s1, len(g["k0"]), v0, ", ".join("p%g %.3f s" % (pc, t) for pc, t in base.items())))
    vb = mt.speed_profile(g["k0"], DS, env, v0)
    solvers = ("SLSQP", "trust-constr") if args.solver == "both" else (("SLSQP",) if args.solver == "slsqp" else ("trust-constr",))
    results = {}
    for joint in (False, True):
        f, con, bnd, split = problem(g, env, v0, joint)
        x0 = np.r_[np.zeros(len(g["k0"])) if joint else [], np.minimum(vb, 95.0) ** 2 * 0.98]
        x0[(len(g["k0"]) if joint else 0)] = v0 * v0
        for sv in solvers:
            t0 = time.time()
            opts = dict(maxiter=args.maxiter) if sv == "SLSQP" else dict(maxiter=args.maxiter * 10, verbose=0)
            r = minimize(f, x0, method=sv, constraints=[con], bounds=bnd, options=opts)
            n, b = split(r.x)
            viol = float(np.maximum(-np.minimum(con.fun(r.x) - con.lb, 0), 0).max())
            ev = {pc: evaluate(n, e) - base[pc] for pc, e in envs.items()}
            tag = "joint path+speed" if joint else "fixed path, speed"
            print("  %-18s %-12s objective %.3f s, %5.1f s, %s, max violation %.2e; exact evaluator: %s; |n| max %.2f m"
                  % (tag, sv, r.fun, time.time() - t0, "converged" if r.success else "stopped: " + str(r.message)[:40], viol,
                     ", ".join("p%g %+.3f" % (pc, dv) for pc, dv in ev.items()), float(np.abs(n).max())))
            results[(joint, sv)] = (n, b, ev)
    best = min((k for k in results if k[0]), key=lambda k: max(results[k][2].values()))
    n, b, ev = results[best]
    print("most robust joint line (%s): worst-case gain %+.3f s over the envelopes" % (best[1], max(ev.values())))
    if args.out:
        np.savez(args.out, s=g["sw"], n=n, v=np.sqrt(b))


if __name__ == "__main__":
    main()
