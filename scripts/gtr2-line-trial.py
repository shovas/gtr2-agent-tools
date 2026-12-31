"""Plan L K39: which small line changes were faster, from sessions driven with `gtr2-drive-lap.py --optimum-line-trial SEED`.

Purpose: each flying lap from the second shifted the line at the entry, apex and exit of every corner by a seeded pattern, laps in mirrored
pairs. The difference inside a pair holds twice the effect of the pattern and none of what both laps share; a constant takes the fuel burnt
between them. One least-squares fit a corner (two corners closer than 200 m together). Read-only.
Needs numpy and polars (scripts/.venv). Usage, from the tools repo:
    scripts\\.venv\\Scripts\\python.exe -I scripts\\gtr2-line-trial.py --path optimum_path.npz 1:full_A.csv 2:full_B.csv     (SEED:LOG)
        [--speed AMP]                      sessions driven with --optimum-speed-probe SEED AMP instead: what each corner's speed is worth
        [--shifts NEW.json --min-t 2.0]    writes every shift that was faster by at least this many standard errors, for --optimum-line-shift
The shifts are applied by the driver, not written into a new line file. A second round drives --optimum-line-shift OLD.json with the trial:
give --on OLD.json (both sets written as one) and --robust (choose by the fit that counts odd slow laps for little).
Limits: a mirrored pair shows only effects that change sign with the shift. The cost of leaving the line either way cancels, so compare the
trial laps with unshifted laps too, and confirm a chosen set by itself: the first one (L.82, L.83) was slower (plan 12 section 51).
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


def huber(A, T, k=1.345, rounds=20):
    """Weights (0..1) of a Huber fit of T on A: a lap far off the others counts for little instead of bending every shift of its stretch."""
    w = np.ones(len(T))
    for _ in range(rounds):
        sw = np.sqrt(w)
        c = np.linalg.lstsq(A * sw[:, None], T * sw, rcond=None)[0]
        r = T - A @ c
        s = 1.4826 * np.median(np.abs(r - np.median(r)))
        w = np.minimum(1.0, k * max(s, 1e-6) / np.maximum(np.abs(r), 1e-9))
    return w


def fit_three(T, levels, session, lap, robust=False):
    """T: one stretch's time per lap; levels: that stretch's shifts per lap (-1, 0, 1); session: an integer per lap, each with its own offset;
    lap: the lap number, for one straight trend (fuel, tyres) common to the sessions.
    Returns, per shift, the time of level +1 and of level -1 against the line itself (laps x 2 columns) and their standard errors."""
    L = np.asarray(levels, float)
    k = L.shape[1]
    ids = np.unique(session)
    A = np.c_[L, L ** 2, np.asarray(lap, float) - np.mean(lap), (np.asarray(session)[:, None] == ids[None, :]).astype(float)]
    if robust:      # the same least squares on weighted rows; the standard errors are then approximate
        sw = np.sqrt(huber(A, T))
        A, T = A * sw[:, None], T * sw
    c, _, rank, _ = np.linalg.lstsq(A, T, rcond=None)
    dof = len(T) - rank
    if rank < A.shape[1] or dof < 1:
        return np.zeros((k, 2)), np.full((k, 2), np.inf)
    r = T - A @ c
    C = np.linalg.inv(A.T @ A) * (r @ r) / dof
    out, se = np.zeros((k, 2)), np.zeros((k, 2))
    for j in range(k):
        for col, sign in enumerate((1.0, -1.0)):
            w = np.zeros(A.shape[1])
            w[j], w[k + j] = sign, 1.0
            out[j, col], se[j, col] = w @ c, np.sqrt(w @ C @ w)
    return out, se


def lap_times(log, win, last=7, minima=False):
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
        if minima:      # and the lowest speed in each stretch, m/s
            out[n] = (out[n], np.array([v[(s >= p) & (s < q)].min() for p, q in win]))
    return out


DRIVEN = ("asked", "driven", "entry", "exit", "brake", "full", "eased")      # what --speed reports of each region, per lap


def lap_detail(log, win, last=40):
    """Per whole flying lap and stretch: the lowest speed asked and driven, the speed going in and out (m/s), and the seconds on the brake,
    at full throttle and with the slide easing taking throttle away. Laps as in lap_times."""
    import polars as pl
    cols = ["t", "lap", "opt_s", "opt_vplan", "speed_field", "g_throttle", "g_brake", "thr_grade", "thr_ease"]
    b = Path(log).read_bytes()
    d = pl.read_csv(io.BytesIO(b[b.find(b"t,game_dt"):b.rfind(b"\n") + 1]), comment_prefix="#", infer_schema_length=0, truncate_ragged_lines=True,
                    columns=cols).with_columns(pl.all().cast(pl.Float64, strict=False)).drop_nulls(["t", "lap", "opt_s", "speed_field"])
    out = {}
    for n in range(2, last + 1):
        z = d.filter(pl.col("lap") == n)
        if z.height < 1000:
            continue
        c = {k: z[k].fill_null(float("nan")).to_numpy() for k in cols if k != "lap"}
        i = int(np.argmax(c["opt_s"] < 1000.0))
        c = {k: v[i:] for k, v in c.items()}
        keep = c["opt_s"] > np.r_[-1.0, np.maximum.accumulate(c["opt_s"])[:-1]]
        c = {k: v[keep] for k, v in c.items()}
        s = c["opt_s"]
        if len(s) < 1000 or s[-1] < win[-1][1] or c["speed_field"].min() < 15.0:
            continue
        dt = np.r_[np.diff(c["t"]), 0.0]
        rows = []
        for p, q in win:
            m = (s >= p) & (s < q)
            eased = (c["thr_ease"] < c["thr_grade"] - 0.02) & m
            rows.append([np.nanmin(c["opt_vplan"][m]), c["speed_field"][m].min(), np.interp(p, s, c["speed_field"]), np.interp(q, s, c["speed_field"]),
                         dt[m & (c["g_brake"] > 0.1)].sum(), dt[m & (c["g_throttle"] > 0.95)].sum(), dt[eased].sum()])
        out[n] = np.array(rows)
    return out


def speed_probe(a, d, i_):
    """Sessions driven with --optimum-speed-probe SEED AMP: per corner, the time of its own and the next region against its speed asked as planned,
    with AMP more and AMP less, and the lowest speed the car reached in the region at each (did it drive what was asked?)."""
    rid, starts = lt.regions(i_, d["v"])
    s0 = [float(d["s"][i]) for i in starts]
    if any(q <= p for p, q in zip(s0, s0[1:])):
        raise SystemExit("the regions of this line do not rise from the start of the lap")
    win = list(zip(s0, s0[1:] + [float(d["s"][-1]) - 20.0]))
    T, V, P, W, ses, num, skip, out_ = [], [], [], [], [], [], set(a.skip), []
    for x in a.sessions:
        seed, log = x.split(":", 1)
        more = lap_detail(log, win)
        whole = lap_times(log, win, last=40, minima=True)
        out_ += ["%s:%d" % (seed, n) for n in range(3, max(whole, default=2) + 1) if n not in whole or "%s:%d" % (seed, n) in skip]
        for n, (t, v) in sorted(whole.items()):
            if n >= 3 and "%s:%d" % (seed, n) not in skip:
                W.append(more[n])
                T.append(t)
                V.append(v)
                P.append(lt.levels(int(seed), n, len(i_)))
                ses.append(int(seed))
                num.append(n)
    T, V, P, W, k = np.array(T), np.array(V), np.array(P), np.array(W), len(i_)
    print("laps left out (not whole, or --skip): %s" % (" ".join(out_) or "none"))
    print("%d laps; the time of a corner's region and the next one against the speed asked as planned, s (- faster), with standard errors;" % len(T))
    print("then the lowest speed the car reached there at -, as planned, +, m/s")
    for j in range(k):
        cols = [c for c in (j - 1, j, j + 1) if 0 <= c < k]
        y = T[:, j] + (T[:, j + 1] if j + 1 < k else 0.0)
        c, e = fit_three(y, P[:, cols], np.array(ses), np.array(num), robust=a.robust)
        at_ = cols.index(j)
        v = [V[P[:, j] == q, j].mean() for q in (-1.0, 0.0, 1.0)]
        print("%5.0f m  +%g %+.3f (%.3f)   -%g %+.3f (%.3f)   speed %.2f %.2f %.2f" % (d["s"][i_[j]], a.speed, c[at_, 0], e[at_, 0], a.speed, c[at_, 1], e[at_, 1], *v))
    print("\nwhat was asked and what was driven, means over the laps at each level (- / as planned / +): laps, then " + ", ".join(DRIVEN))
    print("(speeds m/s; brake, full throttle and easing s in the corner's own region)")
    for j in range(k):
        at_ = [P[:, j] == q for q in (-1.0, 0.0, 1.0)]
        print("%5.0f m  laps %d/%d/%d  " % (d["s"][i_[j]], *[m.sum() for m in at_]) + "  ".join("%s %s" % (name, "/".join("%.2f" % W[m, j, i].mean() for m in at_)) for i, name in enumerate(DRIVEN)))


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("sessions", nargs="+", metavar="SEED:LOG")
    ap.add_argument("--path", required=True, help="the line the sessions were driven on (.npz)")
    ap.add_argument("--shifts", metavar="NEW.json", help="write the shifts that measured faster, each at the size it was driven with")
    ap.add_argument("--min-t", type=float, default=2.0, help="--shifts: use a shift only if its effect is at least this many standard errors (2)")
    ap.add_argument("--three", type=float, default=0.0, metavar="M", help="the sessions were driven with --optimum-line-trial-three M: fit a level of -M, 0 or +M at each place, laps from the third")
    ap.add_argument("--skip", nargs="*", default=[], metavar="SEED:LAP", help="--three and --speed: laps to leave out (off the road, or an incident)")
    ap.add_argument("--speed", type=float, default=0.0, metavar="AMP", help="the sessions were driven with --optimum-speed-probe SEED AMP: what each corner's speed is worth")
    ap.add_argument("--robust", action="store_true", help="--three: choose the shifts by the fit in which laps far off the others count for little")
    ap.add_argument("--on", metavar="OLD.json", help="--three: the sessions were driven with --optimum-line-shift OLD.json; --shifts writes the old and the new moves together")
    a = ap.parse_args()
    d = np.load(a.path)
    i_ = lt.corners(d["s"], d["kappa"], d["v"])
    if a.speed:
        speed_probe(a, d, i_)
        return
    at = [float(d["s"][i]) for i in i_]
    g = groups(at)
    win = windows(at, g, float(d["s"][-1]))
    if a.three:
        rows, pats, ses, num, skip = [], [], [], [], set(a.skip)
        for x in a.sessions:
            seed, log = x.split(":", 1)
            T = lap_times(log, win, last=40)
            for n in sorted(T):
                if n >= 3 and "%s:%d" % (seed, n) not in skip:
                    rows.append(T[n])
                    pats.append(lt.levels(int(seed), n, 3 * len(at)))
                    ses.append(int(seed))
                    num.append(n)
        T, P = np.array(rows), np.array(pats)
        print("%d laps; time of a shift to the inside (+) and to the outside (-) against the line, s (+ slower), with standard errors" % len(T))
        use, gain = np.zeros(3 * len(at)), 0.0
        for j, x in enumerate(g):
            cols = [3 * i + w for i in x for w in range(3)]
            c, e = fit_three(T[:, j], P[:, cols], np.array(ses), np.array(num))
            c2, e2 = fit_three(T[:, j], P[:, cols], np.array(ses), np.array(num), robust=True)
            print("%5.0f to %5.0f m:" % win[j])
            for k, c_, e_, c2_, e2_ in zip(cols, c, e, c2, e2):
                print("      corner %d %-5s in %+.3f (%.3f)  out %+.3f (%.3f)   without the odd laps' pull: in %+.3f (%.3f)  out %+.3f (%.3f)" % (k // 3, NAMES[k % 3], c_[0], e_[0], c_[1], e_[1], c2_[0], e2_[0], c2_[1], e2_[1]))
                pc, pe = (c2_, e2_) if a.robust else (c_, e_)
                best = int(np.argmin(pc))
                if np.isfinite(pe[best]) and pc[best] <= -a.min_t * pe[best]:
                    use[k], gain = (1.0, -1.0)[best], gain - pc[best]
        print("%d of %d places shifted, %.3f s a lap if the effects add up" % (np.count_nonzero(use), len(use), gain))
        if a.shifts:
            if a.on:
                both, amp = lt.combine(a.on, a.path, use, a.three)
                lt.save(a.shifts, a.path, both, amp, speeds=False)
            else:
                lt.save(a.shifts, a.path, use, a.three, speeds=False)
            print("written:", a.shifts)
        return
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
    if a.shifts:
        lt.save(a.shifts, a.path, use)
        print("%d of %d shifts used, %.3f s a lap if the effects add up: %s" % (np.count_nonzero(use), len(use), gain, a.shifts))


if __name__ == "__main__":
    main()
