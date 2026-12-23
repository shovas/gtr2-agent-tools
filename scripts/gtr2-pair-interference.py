"""Did each lap pair of the time learner test what it meant to? The other speed changes between its two laps, and what they did to its times.

Purpose: plan M, review of 2026-12-23 (b): a corner's time difference within a mirrored pair is credited to that corner's own speed change. Two other
things change between the laps: the neighbouring corners' speeds (drawn at random too) and the learned section factors (updated at the end of a lap).
Per corner this rebuilds, from the events log alone, the asked change of its own multiplier, of the corner before and after, and of the section
factors in its region, all as planned speed in % (first lap minus second), and fits the logged region time difference to them. Held out by practice:
does a term predict the pairs of a practice it was not fitted on? The signs are random, the factor changes are not (the learner makes them), so the
factor term is an association.
Limits: factors are logged to 0.01; a pair whose corner slid is not judged; the logged cost is turned back into seconds with the logged speeds.

usage: scripts/.venv/Scripts/python.exe -I scripts/gtr2-pair-interference.py <practice run ids> ...
Example: scripts/.venv/Scripts/python.exe -I scripts/gtr2-pair-interference.py 20261222_171316 20261223_091854
Uses numpy. Reads the run records, events logs and path files in scripts/gtr2_ui/runs/ (small files, no telemetry); writes nothing."""
import json
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
RUNS = HERE / "gtr2_ui" / "runs"
sys.path.insert(0, str(HERE))
from gtr2_driving.optimum import linetrial  # noqa: E402


def read(sid):
    """(corner names, rows): one row per pair, arrays per corner: dt (s, first minus second lap), own and factor change and the corner before's (%), pair number."""
    run = json.loads((RUNS / ("run_%s.json" % sid)).read_text(encoding="utf-8"))
    o = run["options"]
    path = np.load(RUNS / "optimum" / Path(o["optimum_path"].replace("\\", "/")).name)
    s, v = path["s"], path["v"]
    at = linetrial.corners(s, path["kappa"], v)
    rid, _ = linetrial.regions(at, v)
    sec, n = np.minimum((s // 250.0).astype(int), 10 ** 6), len(at)
    delta = o["optimum_time_learn"][0]
    asked, factors, rows, lap, pend = {}, {}, [], None, None
    for line in (RUNS / run["files"]["events"]).read_text(encoding="utf-8", errors="replace").splitlines():
        q = re.search(r"time learner: pair (\d+), cost of the faster speed (.+?);", line)
        if q and lap is not None:      # logs before 2026-12-22 16:00 do not hold the speeds asked for
            pend = (int(q[1]), np.array([np.nan if x == "-" else float(x) for x in q[2].split()]), lap)
            a, b = lap - 1, lap
            if a in asked and b in asked and a in factors and b in factors:
                own = asked[a] - asked[b]
                w = lambda f: np.log(np.asarray(f)[np.minimum(sec, len(f) - 1)])
                df, dt_plan = w(factors[a]) - w(factors[b]), 1.0 / v      # weighted by the time spent at each point
                fac = np.array([np.sum((df * dt_plan)[rid == j]) / np.sum(dt_plan[rid == j]) for j in range(n)])
                bef = np.roll(own, 1)
                bef[0] = asked.get(a - 1, np.ones(n))[-1] - asked[a][-1]      # the first corner follows the last corner of the lap before
                rows.append((pend[0], pend[1] * own / delta, 100.0 * own, 100.0 * fac, 100.0 * bef))
        q = re.search(r"time learner: lap (\d+) k \d+ speeds \S+ x (.+)$", line)
        if q:
            lap = int(q[1])
            asked[lap] = np.array([float(x) for x in q[2].split()])
        q = re.search(r"learned factors (.+)$", line)
        if q:
            now = np.array([float(x) for x in q[1].split()])
            if lap is not None and lap not in factors:      # printed just after the lap's speeds: what the lap was driven on
                factors[lap] = now
    return [int(s[i]) for i in at], rows


def fit(X, y):
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    r = y - X @ b
    dof = max(len(y) - X.shape[1], 1)
    return b, np.sqrt(np.diag(np.linalg.pinv(X.T @ X)) * (r @ r) / dof)


def heldout(X, y, group):
    """Sum of squared errors on each practice, predicted from the others."""
    e = 0.0
    for g in np.unique(group):
        t = group != g
        e += np.sum((y[~t] - X[~t] @ np.linalg.lstsq(X[t], y[t], rcond=None)[0]) ** 2)
    return e


def main():
    if len(sys.argv) < 2 or sys.argv[1].startswith("-"):
        raise SystemExit(__doc__)
    names, data = None, []
    for sid in sys.argv[1:]:
        names, rows = read(sid)
        if not rows:
            print("%s: no usable pairs (the log does not hold the asked speeds)" % sid)
        data += [(sid,) + r for r in rows]
    n = len(names)
    G = np.array([d[0] for d in data])
    P = np.array([d[1] for d in data])
    D, X, F, B = (np.array([d[i] for d in data]) for i in (2, 3, 4, 5))
    D[np.abs(D) > 0.5] = np.nan      # an incident
    print("%d practices, %d pairs" % (len(set(G)), len(G)))
    for p in sorted(set(P)):
        i = P == p
        print("pair %d (%d): own change, rms %.2f %%; section factors, rms %.2f %%, mean %+.2f; corners where the factors changed by over half the own change: %.0f %%" % (
            p, i.sum(), np.sqrt(np.mean(X[i] ** 2)), np.sqrt(np.mean(F[i] ** 2)), F[i].mean(), 100.0 * np.mean(np.abs(F[i]) > 0.5 * np.abs(X[i]))))
    A = np.roll(X, -1, axis=1)
    print("\nseconds per +1 % planned speed (standard error); held out: squared error with the term over that without it (under 1: it helps)")
    print("corner    n   own            before         after          factors        | held out: before  after  factors")
    tot = {k: [0.0, 0.0] for k in ("before", "after", "factors")}
    pooled = []
    for j in range(n):
        ok = np.isfinite(D[:, j])
        y, g, one = D[ok, j], G[ok], np.ones(ok.sum())
        own, bef, aft, fac = X[ok, j], B[ok, j], A[ok, j], F[ok, j]
        b, se = fit(np.c_[one, own, bef, aft, fac], y)
        base = heldout(np.c_[one, own], y, g)
        line = []
        for k, t in (("before", bef), ("after", aft), ("factors", fac)):
            e = heldout(np.c_[one, own, t], y, g)
            tot[k][0] += e / np.var(y)
            tot[k][1] += base / np.var(y)
            line.append("%.2f" % (e / base))
        print("%5d  %3d   " % (names[j], ok.sum()) + "  ".join("%+.3f (%.3f)" % x for x in zip(b[1:], se[1:])) + "  |  " + "   ".join(line))
        res = y - np.c_[one, own] @ fit(np.c_[one, own], y)[0]
        pooled.append((own, fac - fac.mean(), bef, aft, b[1], y - y.mean(), res.std(ddof=2)))
    print("all corners, scaled by each corner's variance: " + ", ".join("%s %.3f" % (k, v[0] / v[1]) for k, v in tot.items()))
    # one number: how much a factor change counts, as a share of the same change of the multiplier
    a = np.concatenate([p[1] * p[4] / p[6] for p in pooled])
    r = np.concatenate([(p[5] - p[4] * (p[0] - p[0].mean())) / p[6] for p in pooled])
    print("a factor change counts %.2f (%.2f) of the same multiplier change, all corners" % ((a @ r) / (a @ a), np.sqrt(((r - a * (a @ r) / (a @ a)) ** 2).sum() / (len(a) - 1) / (a @ a))))
    wrong = [(np.sign(D[:, j]) != np.sign(D[:, j] - pooled[j][4] * F[:, j]))[np.isfinite(D[:, j])] for j in range(n)]
    print("judged corners whose sign turns when the factor change is taken out at the corner's own slope: %.0f %%" % (100.0 * np.mean(np.concatenate(wrong))))


if __name__ == "__main__":
    main()
