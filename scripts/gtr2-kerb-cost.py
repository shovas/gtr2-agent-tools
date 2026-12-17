"""Does striking a kerb cost lap time, or gain it? Read from the full logs of sessions already driven; nothing is driven.

Purpose (user, 2026-12-17): the underbody on a kerb does not void a lap, but that is no licence: it is fine when the lap is legal and the
contact does not cost time. Legality is the track limit, judged by the driver; this tool judges the time.
How: a strike lasts one or two physics steps (2.5 ms) and the log has a row every 23 ms, so most are missed by the acceleration reading. The
speed they take is not missed: the loss here is the speed lost in one row beyond the trend of the rows around it, summed over a kerb. For each
kerb the time from the start of braking to the next braking point is fitted on that loss, inside each session, with lap number and approach
speed held equal. "same speed and line" also holds the speed and the position on arrival equal: the contact alone. The rest comes from the way
the kerb was approached. Errors are clustered by session. A control row shows the same measure on road without a kerb.
Limits: passes differ by what the driver happened to do, so this ranks causes and is no proof; a place no pass avoids cannot say what
avoiding it would give (that needs a line trial with control laps). Tyre and underbody strikes are not told apart.
Usage: python -I scripts/gtr2-kerb-cost.py scripts/gtr2_ui/runs/full_20261217_*.csv [--per-lap]
Needs numpy and polars (scripts/requirements.txt)."""
import argparse
import glob
import io
import json
import re
import sys
from pathlib import Path

import numpy as np
import polars as pl

KERB = re.compile("RMBL|RMBB|CURB|KERB")
NUM = ["t", "lap", "x", "z", "vx", "vz", "opt_s", "pos_duty", "pos_brake", "gear"]
SURF = ["surface_" + w for w in ("lf", "rf", "lr", "rr")]
STEP = 0.15      # m/s: a smaller loss in one row is noise


def row_loss(t, v):
    """Speed lost in each row beyond the median deceleration of the rows around it (m/s, 0 under STEP)."""
    dt = np.diff(t)
    a = np.diff(v) / np.maximum(dt, 0.005)
    out = np.zeros(len(v))
    if len(a) > 12:
        near = np.stack([a[6 + k:len(a) - 6 + k] for k in (-5, -4, -3, -2, 3, 4, 5)])
        j = -(a[6:-6] - np.median(near, axis=0)) * dt[6:-6]
        out[6:len(a) - 6] = np.where(j > STEP, j, 0.0)
    return out


def within(y, x, group):
    """Least squares inside groups, errors clustered by group: (coefficients, standard errors)."""
    y, x = y.astype(float).copy(), x.astype(float).copy()
    ids = np.unique(group)
    for g in ids:
        m = group == g
        y[m] -= y[m].mean()
        x[m] -= x[m].mean(axis=0)
    b = np.linalg.pinv(x.T @ x)
    c = b @ x.T @ y
    e = y - x @ c
    m = sum(np.outer(x[group == g].T @ e[group == g], x[group == g].T @ e[group == g]) for g in ids)
    return c, np.sqrt(np.maximum(np.diag(b @ m @ b), 0.0)) * np.sqrt(len(ids) / max(1, len(ids) - 1))


def verdict(c, s):
    return "costs time" if c > 2 * s else "gains time" if c < -2 * s else "no effect shown"


def legal_laps(path):
    """{lap: legal} of the session a full log belongs to, from its run record or the drive log started before it; None = not known."""
    stamp = path.stem[5:]
    rec = path.with_name("run_%s.json" % stamp)
    if rec.exists():
        return {x["lap"]: x["track_limits"] == 0 for x in json.loads(rec.read_text(encoding="utf-8"))["laps"]}
    logs = [p for p in sorted(path.parent.glob("explore_*.drive.log")) if p.name[8:23] <= stamp]
    if not logs or logs[-1].name[8:16] != stamp[:8]:
        return None
    return {int(a): int(b) == 0 for a, b in re.findall(r"SESSION lap (\d+): .*?track limits (\d+)", logs[-1].read_text(encoding="utf-8", errors="replace"))}


def load(path):
    raw = path.read_bytes()
    a = raw.find(b"t,game_dt")
    try:
        d = pl.read_csv(io.BytesIO(raw[a:raw.rfind(b"\n") + 1]), infer_schema_length=0, truncate_ragged_lines=True, columns=NUM + SURF)
    except (pl.exceptions.PolarsError, OSError):
        return []
    legal, out = legal_laps(path) or {}, []
    d = d.with_columns([pl.col(c).cast(pl.Float64, strict=False).fill_null(0.0) for c in NUM])
    for lap in range(2, int(d["lap"].max() or 0) + 1):      # the first flying lap is on cold tyres
        q = d.filter((pl.col("lap") == lap) & (pl.col("opt_s") > 0))
        if not legal.get(lap) or q.height < 3000:
            continue
        z = {c: q[c].to_numpy() for c in NUM}
        s = z["opt_s"]
        keep = np.r_[True, s[1:] > np.maximum.accumulate(s)[:-1]]
        z = {c: v[keep] for c, v in z.items()}
        if z["opt_s"][-1] - z["opt_s"][0] < 4600:
            continue
        z["kerb"] = np.any([[bool(KERB.search(x or "")) for x in q[c].to_list()] for c in SURF], axis=0)[keep]
        z["v"] = np.hypot(z["vx"], z["vz"])
        z["loss"] = row_loss(z["t"], z["v"])
        shift = np.convolve(np.r_[0.0, np.abs(np.diff(z["gear"]))] > 0, np.ones(25), "same") > 0      # a gear change also takes speed in one go
        z["loss"][shift] = 0.0
        out.append((path.stem[5:], lap, z))
    return out


def places(passes, grid, share=0.5, gap=12.0):
    """Kerb stretches where at least `share` of the passes lose speed in a row with a kerb under a wheel: [(from, to)]."""
    hit = np.zeros(len(grid))
    for _, _, z in passes:
        s = z["opt_s"][z["kerb"] & (z["loss"] > 0)]
        near = np.zeros(len(grid), bool)
        for k in np.unique((s // 2).astype(int)):
            near[max(0, k - 3):k + 4] = True
        hit += near
    on, out = grid[hit >= share * len(passes)], []
    for s in on:
        if out and s - out[-1][1] <= gap:
            out[-1][1] = s
        else:
            out.append([s, s])
    return [(a, b + 2.0) for a, b in out]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("logs", nargs="+")
    ap.add_argument("--per-lap", action="store_true", help="also the speed lost at each kerb on every lap")
    args = ap.parse_args()
    files = [Path(g) for a in args.logs for g in sorted(glob.glob(a))]
    passes = [p for f in files for p in load(f)]
    if len(passes) < 30:
        sys.exit("only %d legal flying laps after the first: too few to judge" % len(passes))
    sid, lap = np.array([p[0] for p in passes]), np.array([p[1] for p in passes])
    print("%d legal flying laps of %d sessions" % (len(passes), len(set(sid))))
    grid = np.arange(0.0, max(p[2]["opt_s"][-1] for p in passes), 2.0)
    brake = np.median([np.interp(grid, z["opt_s"], z["pos_brake"]) for _, _, z in passes], axis=0) > 0.05
    onset = grid[np.r_[False, brake[1:] & ~brake[:-1]]]
    road = [z["loss"][~z["kerb"] & (z["pos_brake"] > 0.1)] for _, _, z in passes]
    kerb = [z["loss"][z["kerb"]] for _, _, z in passes]
    print("control, rows with a loss over %.2f m/s: %.1f %% braking on plain road, %.1f %% with a kerb under a wheel" % (
        STEP, 100 * np.mean(np.concatenate(road) > 0), 100 * np.mean(np.concatenate(kerb) > 0)))
    found = places(passes, grid)
    groups = {}
    for a, b in found:
        before = onset[onset < a]
        start = before[-1] - 20.0 if len(before) and a - before[-1] < 350 else a - 60.0
        after = onset[onset > b + 60.0]
        groups.setdefault((max(0.0, start), min(after[0] - 10.0 if len(after) else grid[-1] - 20.0, b + 700.0)), []).append((a, b))
    laps = np.stack([(lap == k) * 1.0 for k in np.unique(lap)[1:]], axis=1)
    at = lambda z, s, c: np.interp(s, z["opt_s"], z[c])
    print("%-14s %-13s %5s %22s %24s  %s" % ("kerb (m)", "timed over", "lost", "way of driving it", "same speed and line", "verdict on the contact"))
    print("%-14s %-13s %5s %22s %24s" % ("", "", "m/s", "s per 0.5 m/s lost", "s per 0.5 m/s lost"))
    for (s0, s1), ks in sorted(groups.items()):
        y = np.array([at(z, s1, "t") - at(z, s0, "t") for _, _, z in passes])
        lost = np.stack([[z["loss"][(z["opt_s"] >= a - 3) & (z["opt_s"] < b + 3)].sum() for _, _, z in passes] for a, b in ks], axis=1)
        v0 = np.array([at(z, s0, "v") for _, _, z in passes])
        arrive = np.array([[f for a, b in ks for f in (at(z, a - 5, "v"), at(z, a - 5, "x"), at(z, a - 5, "z"))] for _, _, z in passes])
        ok = np.abs(y - np.median(y)) < 0.8
        lone = [g for g in np.unique(sid[ok]) if (sid[ok] == g).sum() < 3]
        ok &= ~np.isin(sid, lone)
        base = np.c_[lost[ok] / 0.5, v0[ok], laps[ok]]
        c1, e1 = within(y[ok], base, sid[ok])
        c2, e2 = within(y[ok], np.c_[base, arrive[ok]], sid[ok])
        for k, (a, b) in enumerate(ks):
            print("%5.0f to %4.0f  %5.0f to %4.0f %5.2f %+12.3f +- %.3f %+14.3f +- %.3f  %s" % (a, b, s0, s1, np.median(lost[ok][:, k]), c1[k], e1[k], c2[k], e2[k], verdict(c2[k], e2[k])))
    if args.per_lap:
        for s_, l_, z in passes:
            print(s_, "lap", l_, " ".join("%.0f: %.2f" % (a, z["loss"][(z["opt_s"] >= a - 3) & (z["opt_s"] < b + 3)].sum()) for a, b in found))


if __name__ == "__main__":
    main()
