"""Plan L K39: which small line changes were faster, from sessions driven with `gtr2-drive-lap.py --optimum-line-trial SEED`.

Purpose: each flying lap from the second shifted the line at the entry, apex and exit of every corner by a seeded pattern, laps in mirrored
pairs. The difference inside a pair holds twice the effect of the pattern and none of what both laps share; a constant takes the fuel burnt
between them. One least-squares fit a corner (two corners closer than 200 m together). Read-only.
Needs numpy and polars (scripts/.venv). Usage, from the tools repo:
    scripts\\.venv\\Scripts\\python.exe -I scripts\\gtr2-line-trial.py --path optimum_path.npz 1:full_A.csv 2:full_B.csv     (SEED:LOG)
        [--write NEW.npz --min-t 2.0]      builds the line with every shift that was faster by at least this many standard errors
Output: per corner and place the time a 0.25 m shift to the INSIDE costs (+) or saves (-), its standard error and t."""
import argparse
import io
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gtr2_driving.optimum import linetrial as lt

NAMES = ("entry", "apex", "exit")


def groups(at):
    """Corners (s of each) whose shifts act on one another, as lists of indices."""
    g = [[0]]
    for i in range(1, len(at)):
        g[-1].append(i) if at[i] - at[i - 1] < 200.0 else g.append([i])
    return g


def windows(at, g, length):
    """The stretch each group is timed over: from before its first entry shift to before the next group's."""
    a = [at[x[0]] - 110.0 for x in g]
    return [(p, q) for p, q in zip(a, a[1:] + [length - 20.0])]


def fit(diff, pattern):
    """diff: time of a pair's first lap minus its second; pattern: the first lap's signs. Returns effect and standard error per shift."""
    A = np.c_[2.0 * np.asarray(pattern, float), np.ones(len(diff))]
    c, _, rank, _ = np.linalg.lstsq(A, diff, rcond=None)
    dof = len(diff) - rank
    if rank < A.shape[1] or dof < 1:
        return c[:-1], np.full(A.shape[1] - 1, np.inf)
    r = diff - A @ c
    return c[:-1], np.sqrt(np.diag(np.linalg.inv(A.T @ A))[:-1] * (r @ r) / dof)


def lap_times(log, win, last=7):
    import polars as pl
    b = Path(log).read_bytes()
    d = pl.read_csv(io.BytesIO(b[b.find(b"t,game_dt"):b.rfind(b"\n") + 1]), comment_prefix="#", infer_schema_length=0, truncate_ragged_lines=True,
                    columns=["t", "lap", "opt_s", "speed_field"]).with_columns(pl.all().cast(pl.Float64, strict=False)).drop_nulls()
    out = {}
    for n in range(2, last + 1):
        z = d.filter(pl.col("lap") == n)
        if z.height < 1000:
            continue
        s, t, v = (z[c].to_numpy() for c in ("opt_s", "t", "speed_field"))
        i = int(np.argmax(s < 1000.0))
        s, t, v = s[i:], t[i:], v[i:]
        k = s > np.r_[-1.0, np.maximum.accumulate(s)[:-1]]
        s, t, v = s[k], t[k], v[k]
        if len(s) < 1000 or s[-1] < win[-1][1] or v.min() < 15.0:      # not a whole lap, or an excursion
            continue
        out[n] = np.array([np.interp(q, s, t) - np.interp(p, s, t) for p, q in win])
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("sessions", nargs="+", metavar="SEED:LOG")
    ap.add_argument("--path", required=True, help="the line the sessions were driven on (.npz)")
    ap.add_argument("--write", metavar="NEW.npz", help="write the line with the shifts that measured faster, each at the size it was driven with")
    ap.add_argument("--min-t", type=float, default=2.0, help="--write: use a shift only if its effect is at least this many standard errors (2)")
    a = ap.parse_args()
    d = np.load(a.path)
    i_ = lt.corners(d["s"], d["kappa"], d["v"])
    at = [float(d["s"][i]) for i in i_]
    g = groups(at)
    win = windows(at, g, float(d["s"][-1]))
    D, X = [], []
    for x in a.sessions:
        seed, log = x.split(":", 1)
        T = lap_times(log, win)
        for n in (2, 4, 6):
            if n in T and n + 1 in T:
                D.append(T[n] - T[n + 1])
                X.append(lt.signs(int(seed), n, 3 * len(at)))
    if not D:
        raise SystemExit("no mirrored pair of whole laps in these logs")
    D, X = np.array(D), np.array(X)
    print("%d pairs of laps; effect of a shift to the inside, s (+ slower), standard error, t" % len(D))
    use, gain = np.zeros(3 * len(at)), 0.0
    for j, x in enumerate(g):
        cols = [3 * i + w for i in x for w in range(3)]
        c, e = fit(D[:, j], X[:, cols])
        print("%5.0f to %5.0f m: " % win[j] + " | ".join("%d %s %+.3f %.3f t %+.1f" % (at[k // 3], NAMES[k % 3], c_, e_, c_ / e_ if np.isfinite(e_) else 0.0) for k, c_, e_ in zip(cols, c, e)))
        for k, c_, e_ in zip(cols, c, e):
            if np.isfinite(e_) and abs(c_) >= a.min_t * e_:
                use[k], gain = -np.sign(c_), gain + abs(c_)
    if a.write:
        new = moved(d, use)
        np.savez(a.write, **new[0])
        print("%d of %d shifts used, %.3f s a lap if the effects add up; moved by up to %.2f m: %s" % (np.count_nonzero(use), len(use), gain, new[1], a.write))


def moved(d, use):
    """The line file's columns with the shifts `use`, and the largest move in metres."""
    from gtr2_driving.optimum import tracker
    p = tracker.Path(-d["x"], -d["z"])
    t = lt.LineTrial(d["s"], p.X, p.Y, p.psi, d["kappa"], d["v"], d["room_l"], d["room_r"], 0)
    X, Y, f, m = t.shifted(use)
    out = {k: np.array(d[k]) for k in d.files} if hasattr(d, "files") else dict(d)
    q, w = tracker.Path(X, Y), np.exp(-0.5 * (np.arange(-8, 9) / 2.0) ** 2)
    dk = np.convolve(np.r_[(q.kappa - p.kappa)[-8:], q.kappa - p.kappa, (q.kappa - p.kappa)[:8]], w / w.sum(), mode="valid")
    out.update(x=-X, z=-Y, kappa=d["kappa"] + dk, v=d["v"] * f, room_l=d["room_l"] + m, room_r=d["room_r"] - m)
    if "v_lam" in out:
        out["v_lam"] = d["v_lam"] * f
    return out, float(np.abs(m).max())


if __name__ == "__main__":
    main()
