r"""Step 3 of docs/third-model-plan.md, offline: local grip from measured rear axle force, and what it says about the learned grip map.
No game needed. Needs numpy (pinned). Reads signal logs of the given date-time prefixes, the car model written by gtr2-vehicle-id.py and the
learned grip map; prints three checks: (a) are the local force ratios stable from session to session, (b) do force deficits come before
the recorded off-tracks more often than elsewhere, (c) what do the 17 bins sitting at the map's 0.6 floor look like in measured force.

Modes (docs/execution-modes.md): quick (the 10-lap log and two slide logs), normal (every log of the prefixes), full (the same; reserved).

Usage:  scripts\.venv\Scripts\python.exe -I scripts\gtr2-grip-attrib.py [--mode quick|normal|full]
            [--logs 20261206_0148 20261206_0108 ...] [--model FILE] [--out report.json]
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "gtr2_driving"))
import trackmap  # noqa: E402
from horizon import grip  # noqa: E402
from horizon import logs as hlogs  # noqa: E402

DEFAULT_LOGS = ["20261206_0148", "20261206_0108", "20261206_0200", "20261206_0221", "20261206_0236", "20261206_0054"]
QUICK_LOGS = ["20261206_0148", "20261206_0108", "20261206_0200"]
SD_GATE = 0.10       # *proposal: bins whose per-session medians differ by less than this (standard deviation of the ratio)
FLOOR = 0.61         # learned map value at or under this = a floor bin


def lap_distance(d, track):
    k, out = None, np.empty(len(d["x"]))
    for i in range(len(out)):
        k = track.nearest(track.main, d["x"][i], d["z"][i], near=k)
        out[i] = track.main[k].dist
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", choices=("quick", "normal", "full"), default="normal")
    ap.add_argument("--runs", default=str(HERE / "gtr2_ui" / "runs"))
    ap.add_argument("--logs", nargs="+")
    ap.add_argument("--model", default=str(HERE / "gtr2_driving" / "learned" / "4imol_gt_maserati_mc12.horizon_model_sss0all.json"))
    ap.add_argument("--map", default=str(HERE / "gtr2_driving" / "learned" / "4imol_gt_maserati_mc12.json"))
    ap.add_argument("--amin", type=float, default=4.0, help="smallest rear slip angle, degrees, a row needs (4 = near and past the force peak; 1.5 reads the stiffness part of the curve)")
    ap.add_argument("--aiw", default=str(trackmap.ROOT / "GameData/Locations/Imola/4Imol.AIW"))
    ap.add_argument("--out")
    args = ap.parse_args()
    grip.A_MIN = np.radians(args.amin)
    prefixes = args.logs or (QUICK_LOGS if args.mode == "quick" else DEFAULT_LOGS)
    p = json.loads(Path(args.model).read_text())
    gm = {int(k): float(v) for k, v in json.loads(Path(args.map).read_text())["gm"].items()}
    track = trackmap.Track(args.aiw)
    print("track: %d main waypoints, lap length %.0f m" % (len(track.main), track.main[-1].dist))
    paths = hlogs.select(args.runs, prefixes, None, min_bytes=100_000)
    print("%d logs of %s; model %s; rows from %.1f deg of rear slip" % (len(paths), " ".join(prefixes), Path(args.model).name, args.amin))
    per_log, ev_at, ev_els, all_rows = [], [], [], []
    for path in paths:
        d = hlogs.read_log(path)
        if d is None:
            continue
        d["dist"] = lap_distance(d, track)
        ratio, ok = grip.rear_ratio(d, p)
        ratio[d["lap"] < 1] = np.nan
        first = Path(path).open(encoding="utf-8", errors="replace").readline()
        events = hlogs.header_events(first)["limits"]
        bins = grip.bin_medians(d["dist"], ratio)
        per_log.append({"name": Path(path).name, "bins": bins, "rows": int(np.sum(~np.isnan(ratio))), "lap": d["lap"], "dist": d["dist"], "ratio": ratio})
        a, e = grip.event_windows(d["t"], ratio, events) if events else (np.array([]), grip.event_windows(d["t"], ratio, [d["t"][0] - 999.0])[1])
        ev_at += list(a)
        ev_els += list(e)
        all_rows.append((d["dist"], ratio))
        print("  %-28s rows %6d informative %5d bins %3d off-track events %d" % (Path(path).name, len(d["t"]), per_log[-1]["rows"], len(bins), len(events)))
    # (a) stability of the bin medians from log to log, and between odd and even laps of the long log
    sets = [l["bins"] for l in per_log]
    big = max(per_log, key=lambda l: len(l["lap"]))
    for parity in (0, 1):
        m = (big["lap"] % 2 == parity) & (big["lap"] >= 1)
        sets.append(grip.bin_medians(big["dist"], np.where(m, big["ratio"], np.nan)))
    sds, pairs = [], []
    for k in sorted(set().union(*[s.keys() for s in sets])):
        v = [s[k][0] for s in sets if k in s]
        if len(v) >= 3:
            sds.append(float(np.std(v)))
    odd, even = sets[-1], sets[-2]
    both = sorted(set(odd) & set(even))
    corr = float(np.corrcoef([odd[k][0] for k in both], [even[k][0] for k in both])[0, 1]) if len(both) > 5 else float("nan")
    print("\n(a) stability: %d bins with at least 3 sets; standard deviation of a bin's ratio across the sets: median %.3f, share under %.2f: %.0f%%;"
          % (len(sds), np.median(sds) if sds else float("nan"), SD_GATE, 100.0 * np.mean(np.array(sds) < SD_GATE) if sds else float("nan")))
    print("    odd against even laps of %s: %d bins in both, correlation of the bin medians %.2f" % (big["name"], len(both), corr))
    # (b) deficits before the recorded off-tracks against elsewhere
    at, els = np.array(ev_at), np.array(ev_els)
    def share(a, lim):
        a = a[~np.isnan(a)]
        return (float(np.mean(a < lim)) if len(a) else float("nan")), len(a)
    print("(b) lowest rear force ratio in the 3 s before an off-track against any 3 s window elsewhere:")
    for lim in (0.85, 0.75):
        (sa, na), (se, ne) = share(at, lim), share(els, lim)
        print("    ratio under %.2f: before off-tracks %.0f%% of %d windows with data; elsewhere %.0f%% of %d" % (lim, 100 * sa, na, 100 * se, ne))
    # (c) the floor bins of the learned map
    floor = {k for k, v in gm.items() if v <= FLOOR}
    rows_floor, rows_other = [], []
    for dist, ratio in all_rows:
        b = np.floor(dist / grip.BIN_M).astype(int)
        f = np.isin(b, list(floor)) & ~np.isnan(ratio)
        rows_floor += list(ratio[f])
        rows_other += list(ratio[~f & ~np.isnan(ratio)])
    print("(c) %d floor bins in the learned map (value up to %.2f): %s" % (len(floor), FLOOR, " ".join(str(k) for k in sorted(floor))))
    def q(v):
        v = np.array(v)
        return "median %.2f, p10 %.2f, share under 0.85: %.0f%%, rows %d" % (np.median(v), np.percentile(v, 10), 100 * np.mean(v < 0.85), len(v)) if len(v) else "no rows"
    print("    rear force ratio inside the floor bins: %s" % q(rows_floor))
    print("    rear force ratio elsewhere:             %s" % q(rows_other))
    per_floor = {}
    for k in sorted(floor):
        v = [s[k][0] for s in sets if k in s]
        per_floor[k] = (round(float(np.median(v)), 2), len(v)) if v else None
    print("    per floor bin (median of the sets' medians, sets with data): %s" % " ".join("%d:%s" % (k * 20, v) for k, v in per_floor.items()))
    if args.out:
        Path(args.out).write_text(json.dumps({"stability_sd": sds, "odd_even_corr": corr, "floor": per_floor}))
    print("\nskipped: front axle, out laps, rows under 4 deg of rear slip, 15 m/s, or with heavy braking or driving")


if __name__ == "__main__":
    main()
