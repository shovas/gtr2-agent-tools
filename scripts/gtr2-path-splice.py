r"""Splice Track A line candidates (gtr2-mintime.py --out) into optimum's path (plan L, whole-lap line candidate).

Purpose: gtr2-mintime.py searches one window at a time and writes the window's sideways offset n(s) from the optimum path. This
moves the path's points by those offsets (n positive to the left, the same normal as gtr2-mintime.py), recomputes the curvature with
horizon's closed-path curvature (the sign and span optimum's tracker already uses), and shifts the rooms to the boundary lines by the
same offset, so the result is a drop-in optimum_path.npz for --optimum-path. The speed columns (v, v_lam) are kept: the speed plan
file and the event-scoped learning stay as they were, so a game screen tests the line alone. Offsets vanish at each window's ends, so
the splice is smooth; overlapping windows are refused.

Usage:   scripts\.venv\Scripts\python.exe -I scripts\gtr2-path-splice.py <window.npz> [<window.npz> ...] --out <new_path.npz> [--path optimum_path.npz]
Example: scripts\.venv\Scripts\python.exe -I scripts\gtr2-path-splice.py w1.npz w2.npz --out scripts\gtr2_ui\runs\optimum\optimum_path_l2.npz
Needs numpy (pinned in scripts/requirements.txt). Reads the windows and the path; writes only --out.
"""
import argparse
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from gtr2_driving.horizon.lappath import curvature      # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("windows", nargs="+")
    ap.add_argument("--path", default=str(HERE / "gtr2_ui" / "runs" / "optimum" / "optimum_path.npz"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--margin", type=float, default=0.5, help="the car's centre stays this far inside the boundary lines, m (as gtr2-mintime.py)")
    args = ap.parse_args()
    p = dict(np.load(args.path))
    s, x, z = p["s"], p["x"], p["z"]
    L = s[-1] + (s[1] - s[0])
    n = np.zeros_like(s)
    used = np.zeros(len(s), bool)
    for w in args.windows:
        d = np.load(w)
        ws, wn = d["s"], d["n"]
        unw = np.unwrap(ws, period=L)
        m = ((s - unw[0]) % L) <= (unw[-1] - unw[0])
        if np.any(used & m & (np.abs(np.interp((s - unw[0]) % L + unw[0], unw, wn)) > 1e-6)):
            sys.exit("windows overlap: %s" % w)
        n[m] = np.interp((s[m] - unw[0]) % L + unw[0], unw, wn)
        used |= m
        print("%s: %.0f to %.0f m, offset %+.2f to %+.2f m" % (w, ws[0], ws[-1], wn.min(), wn.max()))
    # gtr2-mintime.py checks its margin at every third point only: hold the margin everywhere, never tighter than the current path
    n = np.clip(n, np.minimum(-(p["room_r"] - args.margin), 0.0), np.maximum(p["room_l"] - args.margin, 0.0))
    tx, tz = np.gradient(x), np.gradient(z)
    tn = np.hypot(tx, tz)
    X, Z = x + n * (-tz / tn), z + n * (tx / tn)
    seg = np.hypot(np.diff(X, append=X[:1]), np.diff(Z, append=Z[:1]))
    S = np.concatenate([[0.0], np.cumsum(seg)[:-1]])
    out = dict(p)
    out.update(x=X, z=Z, room_l=p["room_l"] - n, room_r=p["room_r"] + n)
    k_old = curvature(s, x, z)
    out["kappa"] = p["kappa"] + (curvature(s, X, Z) - k_old)      # keep the stored curvature's own smoothing, add the change
    np.savez(args.out, **out)
    print("lap %.1f m (was %.1f); max |kappa change| %.4f 1/m; min room L %.2f R %.2f -> %s"
          % (S[-1] + seg[-1], L, np.abs(out["kappa"] - p["kappa"]).max(), out["room_l"].min(), out["room_r"].min(), args.out))


if __name__ == "__main__":
    main()
