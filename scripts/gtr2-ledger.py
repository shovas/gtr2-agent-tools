r"""Time-loss ledger of an optimum run, per corner unit (braking, corner and the straight after it): where the seconds are, and how many are credible to win.

Purpose: plan L card L2. A unit runs from the point where the plan starts to slow for a corner to the same point of the next corner, so a slow corner exit and the straight
it spoils are booked together, never as "power". For every unit and every complete lap of a run's full log (full_*.csv, with opt_s and opt_vplan) it measures time, entry,
minimum and exit speed, braking onset, peak and release, gear changes, throttle use and governor time (opt_why), steering reversals, front and rear tyre use (1 - grip,
load weighted), the lateral offset from the path and the track width left at the apex. It fits the car's own full-throttle acceleration a(v) from the same log, and from it
estimates the time a unit would win if its exit speed matched the run's best exit there (carried down the straight). It ranks units by the credible recoverable time:
median minus best-lap unit time (lap-to-lap spread, the consistency share) and the exit carry-over, each with its lap-to-lap standard deviation.

Usage:   scripts\.venv\Scripts\python.exe -I scripts\gtr2-ledger.py <full_<stamp>.csv> [--laps 1-10] [--path scripts\gtr2_ui\runs\optimum\optimum_path.npz] [--json out.json]
Example: scripts\.venv\Scripts\python.exe -I scripts\gtr2-ledger.py scripts\gtr2_ui\runs\full_20261214_082753.csv
Needs numpy (scripts/requirements.txt). Reads only; writes the JSON only when asked.
"""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
COLS = ("t", "lap", "x", "z", "speed_field", "gear", "g_throttle", "g_brake", "g_steer", "opt_s", "opt_vplan", "opt_why",
        "ax", "az", "load_lf", "load_rf", "load_lr", "load_rr", "grip_lf", "grip_rf", "grip_lr", "grip_rr")


def read_log(path):
    with open(path, newline="") as f:
        rows = [r for r in csv.reader(f) if r and not r[0].startswith("#")]
    h = rows[0]
    idx = {c: h.index(c) for c in COLS if c in h}
    data = {c: [] for c in idx}
    for r in rows[1:]:
        try:
            vals = {c: float(r[i]) for c, i in idx.items()}
        except (ValueError, IndexError):
            continue
        for c, v in vals.items():
            data[c].append(v)
    return {c: np.array(v) for c, v in data.items()}


def units_from_path(p):
    """Corner units: start where the plan's speed has a local maximum before a corner (the braking point), end at the next one."""
    s, v, k = p["s"], p["v"], np.abs(p["kappa"])
    L = s[-1] + (s[1] - s[0])
    n = len(s)
    ks = np.convolve(np.r_[k[-5:], k, k[:5]], np.ones(11) / 11, "valid")
    corner = ks > 0.004
    # corner apexes: the plan's speed minimum inside each corner run
    starts = []
    i = 0
    while i < n:
        if corner[i] and not corner[i - 1]:
            j = i
            while corner[j % n] and j < i + n:
                j += 1
            seg = np.arange(i, j) % n
            apex = seg[np.argmin(v[seg])]
            # walk back from the apex to the plan speed's local maximum
            b = apex
            for _ in range(n):
                if v[(b - 1) % n] >= v[b % n]:
                    b -= 1
                else:
                    break
            starts.append((b % n, apex))
            i = j
        else:
            i += 1
    starts = sorted(set(starts))
    merged = []
    for b, a in starts:            # two apexes with one braking point = one unit (a tightening turn)
        if merged and merged[-1][0] == b:
            continue
        merged.append((b, a))
    return [(s[b], s[a], s[merged[(m + 1) % len(merged)][0]]) for m, (b, a) in enumerate(merged)], L


def lateral(p, x, z, si):
    """Signed offset from the path (left +) at path index si, and the room on that side."""
    px, pz = p["x"][si], p["z"][si]
    nxt = (si + 1) % len(p["s"])
    tx, tz = p["x"][nxt] - px, p["z"][nxt] - pz
    tn = math.hypot(tx, tz) or 1.0
    off = (-(x - px) * tz + (z - pz) * tx) / tn
    return off


def drive_fit(d):
    """Measured full-throttle acceleration a(v) on near-straight rows: the car's own, not the car book's."""
    m = (d["g_throttle"] > 0.98) & (d["g_brake"] < 0.02) & (np.abs(d["g_steer"]) < 0.08) & (d["speed_field"] > 15)
    v, t = d["speed_field"], d["t"]
    a = np.gradient(v, t)
    vb = np.arange(15, 85, 2.5)
    out = []
    for lo in vb:
        sel = m & (v >= lo) & (v < lo + 2.5)
        if sel.sum() > 20:
            out.append((lo + 1.25, float(np.median(a[sel]))))
    return np.array(out)


def straight_time(v0, dist, fit, vcap):
    """Time to cover dist from v0 at measured full-throttle acceleration, capped at vcap."""
    if len(fit) < 3:
        return dist / max(v0, 1.0)
    t, v, x = 0.0, v0, 0.0
    while x < dist:
        a = float(np.interp(v, fit[:, 0], fit[:, 1]))
        dv = 0.0 if v >= vcap else max(a, 0.0) * 0.01
        v = min(v + dv, vcap)
        x += v * 0.01
        t += 0.01
    return t


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("log")
    ap.add_argument("--laps", default="", help="lap range a-b of the log's lap column (default: every complete lap after the first)")
    ap.add_argument("--path", default=str(HERE / "gtr2_ui" / "runs" / "optimum" / "optimum_path.npz"))
    ap.add_argument("--json", default="")
    args = ap.parse_args()
    d = read_log(args.log)
    p = dict(np.load(args.path))
    units, L = units_from_path(p)
    laps = sorted(set(d["lap"].astype(int)))
    if args.laps:
        a, b = map(int, args.laps.split("-"))
        laps = [l for l in laps if a <= l <= b]
    fit = drive_fit(d)
    res = {u: [] for u in range(len(units))}
    laptimes = {}
    for lap in laps:
        m = d["lap"].astype(int) == lap
        s = d["opt_s"][m]
        if len(s) < 100 or np.nanmax(s) - np.nanmin(s) < 0.95 * L:
            continue
        t = d["t"][m]
        laptimes[lap] = t[-1] - t[0]
        # unwrap: s may start a little before the line; work on rows in order
        for ui, (sb, sa, se) in enumerate(units):
            span = (se - sb) % L
            rel = (s - sb) % L
            sel = np.where(rel < span)[0]
            if len(sel) < 10:
                continue
            # one contiguous run (the lap's, not a wrap fragment)
            brk = np.where(np.diff(sel) > 5)[0]
            if len(brk):
                runs = np.split(sel, brk + 1)
                sel = max(runs, key=len)
            g = {c: d[c][m][sel] for c in d}
            rr = rel[sel]
            v = g["speed_field"]
            tt = g["t"]
            ia = int(np.argmin(np.abs(rr - (sa - sb) % L)))
            imin = int(np.argmin(v))
            br = g["g_brake"] > 0.05
            onset = float(rr[np.argmax(br)]) if br.any() else float("nan")
            release = float(rr[len(br) - 1 - np.argmax(br[::-1])]) if br.any() else float("nan")
            wf = g["load_lf"] + g["load_rf"]
            wr = g["load_lr"] + g["load_rr"]
            uf = 1 - (g["grip_lf"] * g["load_lf"] + g["grip_rf"] * g["load_rf"]) / np.where(wf > 0, wf, 1)
            ur = 1 - (g["grip_lr"] * g["load_lr"] + g["grip_rr"] * g["load_rr"]) / np.where(wr > 0, wr, 1)
            si = np.searchsorted(p["s"], g["opt_s"][imin] % L) % len(p["s"])
            off = lateral(p, g["x"][imin], g["z"][imin], si)
            room = p["room_l"][si] - off if off >= 0 else p["room_r"][si] + off
            st = np.sign(np.diff(g["g_steer"]))
            rev = int(np.sum((st[1:] * st[:-1]) < 0) / 2)
            dt = np.diff(tt, append=tt[-1])
            res[ui].append(dict(
                lap=lap, time=float(tt[-1] - tt[0]), v_in=float(v[0]), v_min=float(v[imin]), s_min=float(sb + rr[imin]),
                v_plan_min=float(np.min(g["opt_vplan"])), v_exit=float(v[-1]), v_apex=float(v[ia]),
                brake_onset=float(sb + onset), brake_release=float(sb + release), brake_peak=float(g["g_brake"].max()),
                brake_time=float(dt[br].sum()), full_time=float(dt[g["g_throttle"] > 0.98].sum()),
                part_time=float(dt[(g["g_throttle"] > 0.02) & (g["g_throttle"] <= 0.98) & ~br].sum()),
                gov_time=float(dt[g["opt_why"] > 0].sum()), shifts=int(np.sum(np.diff(g["gear"]) != 0)),
                steer_rev=rev, use_front=float(np.nanmax(uf)), use_rear=float(np.nanmax(ur)),
                off_apex=float(off), room_apex=float(room), span=float(span),
                v_after=float(v[min(len(v) - 1, imin + int(np.argmax(rr[imin:] - rr[imin] > 0.6 * (span - rr[imin]))))])))
    table = []
    for ui, rows in res.items():
        if len(rows) < 3:
            continue
        times = np.array([r["time"] for r in rows])
        med = float(np.median(times))
        best = float(times.min())
        sb, sa, se = units[ui]
        vmins = np.array([r["v_min"] for r in rows])
        # exit carry-over: the median lap's minimum speed raised to the best lap's, accelerated down the rest of the unit at the measured drive
        imed = int(np.argsort(times)[len(times) // 2])
        r0 = rows[imed]
        dist = (se - r0["s_min"]) % L
        vcap = max(r["v_exit"] for r in rows) + 5
        carry = straight_time(r0["v_min"], dist, fit, vcap) - straight_time(float(vmins.max()), dist, fit, vcap)
        def mstat(k):
            a_ = np.array([r[k] for r in rows], float)
            return float(np.nanmedian(a_))
        table.append(dict(unit=ui, s_brake=round(sb, 0), s_apex=round(sa, 0), s_end=round(se, 0), n=len(rows),
                          t_median=round(med, 3), t_best=round(best, 3), t_std=round(float(times.std(ddof=1)), 3),
                          consistency=round(med - best, 3), exit_carry=round(max(carry, 0.0), 3),
                          v_in=round(mstat("v_in"), 1), v_min=round(mstat("v_min"), 1), v_min_best=round(float(vmins.max()), 1),
                          v_plan_min=round(mstat("v_plan_min"), 1), v_exit=round(mstat("v_exit"), 1),
                          brake_onset=round(mstat("brake_onset"), 0), brake_release=round(mstat("brake_release"), 0),
                          brake_peak=round(mstat("brake_peak"), 2), brake_s=round(mstat("brake_time"), 2),
                          full_s=round(mstat("full_time"), 2), part_s=round(mstat("part_time"), 2), gov_s=round(mstat("gov_time"), 2),
                          shifts=mstat("shifts"), steer_rev=mstat("steer_rev"), use_front=round(mstat("use_front"), 2),
                          use_rear=round(mstat("use_rear"), 2), off_apex=round(mstat("off_apex"), 2), room_apex=round(mstat("room_apex"), 2)))
    table.sort(key=lambda r: -(r["consistency"] + r["exit_carry"]))
    keys = ["unit", "s_brake", "s_apex", "s_end", "t_median", "t_std", "consistency", "exit_carry", "v_in", "v_min", "v_min_best", "v_plan_min",
            "v_exit", "brake_onset", "brake_release", "brake_peak", "part_s", "gov_s", "shifts", "steer_rev", "use_front", "use_rear", "room_apex"]
    print("laps", sorted(laptimes), "lap times", [round(v, 2) for v in laptimes.values()])
    print("measured full-throttle a(v):", " ".join("%.0f:%.1f" % (v, a) for v, a in fit))
    print(" ".join("%11s" % k[:11] for k in keys))
    for r in table:
        print(" ".join("%11s" % (r[k],) for k in keys))
    print("sum consistency %.2f s, sum exit carry %.2f s (overlapping estimates, not additive with each other)"
          % (sum(r["consistency"] for r in table), sum(r["exit_carry"] for r in table)))
    if args.json:
        Path(args.json).write_text(json.dumps(dict(log=Path(args.log).name, laps=laptimes, fit=fit.tolist(), units=table), indent=1))


if __name__ == "__main__":
    main()
