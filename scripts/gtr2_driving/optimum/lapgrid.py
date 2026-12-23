"""Flying laps of a full log on the path's stations: when the car passed each, how fast, how far off the path. For comparing places on the track.

Purpose: plan M's rapid experiments judge a change by the time through the places it acts on (docs/plan-m-rapid-experiments.md). The car is projected on the
path from its own position, because the driver's logged lap distance stands still while another driver has the wheel. Lap times from the grid agree with
the game's to a few milliseconds.
Usage: g = laps(full_csv, path_npz, columns); g[2]["T"][i] is the time flying lap 2 passed station i (0 to n, n = the line again); g[2]["v"], ["e"], ...
between(g[2], 430, 900): seconds from 430 to 900 m; a range may run over the line (4450, 5300) when the next lap is on file. Uses numpy."""
import csv

import numpy as np


def project(x, z, X, Z):
    """Path distance in stations (fraction included) and signed offset (m, + = right of the path) of each position."""
    n = len(X)
    TX, TZ = np.roll(X, -1) - X, np.roll(Z, -1) - Z
    L2 = TX ** 2 + TZ ** 2
    s, e = np.empty(len(x)), np.empty(len(x))
    for a in range(0, len(x), 4000):
        px, pz = x[a:a + 4000], z[a:a + 4000]
        near = np.argmin((px[:, None] - X) ** 2 + (pz[:, None] - Z) ** 2, 1)
        best = np.full(len(px), np.inf)
        for q in ((near - 1) % n, near):
            u = np.clip(((px - X[q]) * TX[q] + (pz - Z[q]) * TZ[q]) / L2[q], 0.0, 1.0)
            ex, ez = px - X[q] - u * TX[q], pz - Z[q] - u * TZ[q]
            d = np.hypot(ex, ez)
            m = d < best
            best = np.where(m, d, best)
            s[a:a + 4000] = np.where(m, (q + u) % n, s[a:a + 4000])
            e[a:a + 4000] = np.where(m, (ex * TZ[q] - ez * TX[q]) / np.sqrt(L2[q]), e[a:a + 4000])
    return s, e


def read(path, columns):
    with open(path, encoding="utf-8", errors="replace") as f:
        rows = csv.reader(l for l in f if not l.startswith("#"))
        head = next(rows)
        at = [head.index(c) for c in columns]
        out = []
        for r in rows:
            if len(r) == len(head):
                try:
                    out.append([float(r[i]) if r[i] else np.nan for i in at])
                except ValueError:
                    pass
    a = np.array(out)
    return {c: a[:, i] for i, c in enumerate(columns)}


def laps(full, path, columns=()):
    """{flying lap: {"T", "D" (m driven), "v" (m/s), "e" (m), "slip" (degrees), every name in columns: value at stations 0..n}} of the complete flying laps."""
    X, Z = np.asarray(path["x"], float), np.asarray(path["z"], float)
    n = len(X)
    base = ["t", "lap", "x", "y", "z", "vx", "vy", "vz"]
    d = read(full, base + [c for c in columns if c not in base])
    new = np.r_[True, (np.diff(d["x"]) != 0) | (np.diff(d["z"]) != 0)]      # one row per position: the driver's loop can read one twice
    d = {k: v[new] for k, v in d.items()}
    s, e = project(d["x"], d["z"], X, Z)
    jump = np.diff(s)
    u = s + n * np.cumsum(np.r_[0, (jump < -n / 2).astype(int) - (jump > n / 2).astype(int)])
    u = np.maximum.accumulate(u)
    ok = np.r_[True, np.diff(u) > 0]
    speed = np.sqrt(d["vx"] ** 2 + d["vy"] ** 2 + d["vz"] ** 2)
    far = np.r_[0, np.cumsum(np.sqrt(np.diff(d["x"]) ** 2 + np.diff(d["y"]) ** 2 + np.diff(d["z"]) ** 2))]
    slip = np.degrees(np.arctan2(d["vx"], -d["vz"]))
    number, out = d["lap"] - d["lap"][0], {}
    for lap in range(1, int(number.max()) + 1):
        k = round(u[int(np.argmax(number >= lap))] / n)      # the crossing of station 0 nearest the game's lap change
        at = k * n + np.arange(n + 1)
        if at[-1] > u[-1]:
            continue
        f = lambda y: np.interp(at, u[ok], y[ok])
        out[lap] = dict({"T": f(d["t"]), "D": f(far), "v": f(speed), "e": f(e), "slip": f(slip)}, **{c: f(d[c]) for c in columns})
    return out


def between(g, lap, a, b, ds):
    """Seconds of flying lap `lap` from a to b metres; past the path's end it runs into the next lap. NaN when that lap is not on file."""
    n = len(g[lap]["T"]) - 1
    at = np.arange(n + 1) * ds

    def when(m):
        k, m = divmod(m, n * ds)
        return float(np.interp(m, at, g[lap + int(k)]["T"])) if lap + int(k) in g else float("nan")
    return when(b) - when(a) if lap in g else float("nan")
