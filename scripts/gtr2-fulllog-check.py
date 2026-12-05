r"""Read a full-rate log (`gtr2-drive-lap.py --full-log`) and answer step 0 of docs/third-model-plan.md: loop period, how often the
game's telemetry changes, whether the extra telemetry fields are what their offsets claim (speed, rotation rate, the game's own
inputs), and whether the sideslip from local velocity agrees with the corrected column of the signal log of the same session.
No game needed. Needs numpy (pinned in scripts/requirements.txt).

Modes (docs/execution-modes.md): quick (the first 3000 rows), normal and full (every row); each takes a few seconds.

Usage:   scripts\.venv\Scripts\python.exe -I scripts\gtr2-fulllog-check.py [full_log.csv] [--signals signals.csv]
             [--drive-log new.drive.log --baseline-logs old1.drive.log ...] [--mode quick|normal|full]
Without a path it takes the newest full_*.csv and signals_*.csv in scripts/gtr2_ui/runs.
"""
import argparse
import csv
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "gtr2_driving"))
from horizon import logs as hlogs  # noqa: E402

RUNS = HERE / "gtr2_ui" / "runs"
PHYSICS_STEP = 0.0025          # the step the advance times are tested against
BETA_GATE_DEG = 0.5            # the plan's proposal: median difference between the two sideslips
PERIOD_GATE = 0.05             # read here as "unchanged": mean loop period within this share of the baseline sessions'


def read(path, limit=None):
    with open(path, encoding="utf-8", errors="replace") as f:
        f.readline()
        reader = csv.reader(f)
        head = next(reader)
        rows = []
        for r in reader:
            if len(r) == len(head):
                rows.append(r)
            if limit and len(rows) >= limit:
                break
    out = {}
    for i, name in enumerate(head):
        col = [r[i] for r in rows]
        out[name] = np.array(col) if name.startswith("surface") else np.array(col, float)
    return out


def loop_period(drive_log):
    """mean seconds per control loop from a driver log's status lines (one every 60 loops)."""
    t = [float(m.group(1)) for m in re.finditer(r"^t=\s*([\d.]+) (?:main|pit )", Path(drive_log).read_text(encoding="utf-8", errors="replace"), re.M)]
    gaps = np.diff(t)
    gaps = gaps[(gaps > 1.0) & (gaps < 2.5)]
    return (float(gaps.mean()) / 60.0, len(gaps)) if len(gaps) else (None, 0)


def fit(x, y):
    """correlation and least-squares slope of y on x."""
    if x.std() < 1e-9 or y.std() < 1e-9:
        return float("nan"), float("nan")
    return float(np.corrcoef(x, y)[0, 1]), float(np.polyfit(x, y, 1)[0])


def best_lag(t, cause, effect, mask):
    """the delay (s) at which `cause` explains `effect` best, with the correlation and slope there."""
    best = None
    for lag in np.arange(-0.05, 0.31, 0.01):
        c, s = fit(np.interp(t - lag, t, cause)[mask], effect[mask])
        if np.isfinite(c) and (best is None or abs(c) > abs(best[1])):
            best = (float(lag), c, s)
    return best or (float("nan"),) * 3


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("full_log", nargs="?")
    ap.add_argument("--signals")
    ap.add_argument("--drive-log")
    ap.add_argument("--baseline-logs", nargs="*", default=[])
    ap.add_argument("--mode", choices=("quick", "normal", "full"), default="normal")
    args = ap.parse_args()
    path = Path(args.full_log) if args.full_log else max(RUNS.glob("full_*.csv"), key=lambda p: p.stat().st_mtime)
    sig = Path(args.signals) if args.signals else max(RUNS.glob("signals_2*.csv"), key=lambda p: p.stat().st_mtime)
    d = read(path, 3000 if args.mode == "quick" else None)
    t = d["t"]
    gap = np.diff(t)
    moving = d["speed_field"][1:] > 15.0
    print("%s: %d rows over %.1f s" % (path.name, len(t), t[-1] - t[0]))
    print("loop period while moving: median %.1f ms, mean %.1f, p99 %.1f, max %.1f; rows over 100 ms apart: %d" % (
        1000 * np.median(gap[moving]), 1000 * gap[moving].mean(), 1000 * np.percentile(gap[moving], 99), 1000 * gap[moving].max(), int((gap[moving] > 0.1).sum())))
    same = (np.diff(d["x"]) == 0) & (np.diff(d["z"]) == 0) & (np.diff(d["vz"]) == 0)
    pace = np.hypot(d["vx"], d["vz"])
    step = np.sqrt(np.diff(d["x"]) ** 2 + np.diff(d["y"]) ** 2 + np.diff(d["z"]) ** 2) / np.maximum(0.5 * (pace[1:] + pace[:-1]), 1.0)      # s the car advanced
    fast = np.minimum(pace[1:], pace[:-1]) > 30.0
    ratio = step[fast] / PHYSICS_STEP
    print("telemetry: rows unchanged from the row before while moving: %.1f%%; time the car advanced between rows is within 5%% of a whole number of %.1f ms steps in %.1f%% (chance: 10%%)" % (
        100 * same[moving].mean(), 1000 * PHYSICS_STEP, 100 * (np.abs(ratio - np.round(ratio)) < 0.05).mean()))
    wraps = t[1:][np.diff(d["game_dt"]) < 0]
    if len(wraps) > 1:
        print("the first field (offset 0) is a timer that restarts every %.2f s (up to %.3f s), not the telemetry interval" % (np.median(np.diff(wraps)), d["game_dt"].max()))

    v = np.sqrt(d["vx"] ** 2 + d["vy"] ** 2 + d["vz"] ** 2)
    m = v > 15.0
    print("speed field (offset 236) against the length of local velocity: median difference %.3f m/s" % np.median(np.abs(d["speed_field"][m] - v[m])))
    heading = np.unwrap(np.radians(d["yaw"]))
    n = 5
    rate = np.zeros(len(t))
    rate[n:-n] = (heading[2 * n:] - heading[:-2 * n]) / (t[2 * n:] - t[:-2 * n])
    m2 = (v > 15.0) & (np.abs(rate) < 3.0)
    m2[:n] = m2[-n:] = False
    print("rotation rate against the rate of the heading (over %d loops), by component:" % (2 * n))
    for name in ("rx", "ry", "rz"):
        c, s = fit(d[name][m2], rate[m2])
        print("  %s: correlation %+.3f, slope %+.3f" % (name, c, s))
    print("the game's own inputs against the axis positions sent (best delay):")
    for game, mine in (("g_steer", "pos_steer"), ("g_throttle", "pos_duty"), ("g_brake", "pos_brake")):
        lag, c, s = best_lag(t, d[mine], d[game], v > 15.0)
        print("  %-10s correlation %+.3f, slope %+.3f at %.2f s; game range %.2f to %.2f" % (game, c, s, lag, d[game].min(), d[game].max()))

    beta = np.arctan2(-d["vx"], -d["vz"])      # positive: moving to the right of the heading
    s = hlogs.read_log(sig, hlogs.MOTION)
    gate_beta = None
    if s is None:
        print("signal log %s not usable" % sig.name)
    else:
        k = s["linked"] & s["quiet"] & (s["speed"] > 15.0) & (s["t"] > t[0] + 0.2) & (s["t"] < t[-1] - 0.2)
        direct = np.interp(s["t"][k], t, beta)
        raw = np.radians(_column(sig, "sideslip", s["t"]))[k]
        turn = np.abs(s["r"][k]) > 0.2
        for name, other in (("corrected column", s["beta"][k]), ("logged column", raw)):
            diff = np.degrees(direct - other)
            print("direct sideslip against the %s of %s (n=%d): median |difference| %.2f deg, bias %+.2f; in turns %.2f, bias %+.2f" % (
                name, sig.name, k.sum(), np.median(np.abs(diff)), np.median(diff), np.median(np.abs(diff[turn])), np.median(diff[turn] * np.sign(s["r"][k][turn]))))
            if name == "corrected column":
                gate_beta = float(np.median(np.abs(diff)))
        print("  (turn bias is signed with the yaw direction)")
    if gate_beta is not None:
        print("gate  direct sideslip agrees with the corrected column within %.1f deg (median): %s" % (BETA_GATE_DEG, "PASS" if gate_beta < BETA_GATE_DEG else "FAIL"))
    if args.drive_log and args.baseline_logs:
        new, count = loop_period(args.drive_log)
        old = [p for p in (loop_period(f)[0] for f in args.baseline_logs) if p]
        if new and old:
            ref = float(np.mean(old))
            print("loop period from status lines: this session %.2f ms (%d intervals), %d baseline sessions %.2f ms (%.2f to %.2f)" % (
                1000 * new, count, len(old), 1000 * ref, 1000 * min(old), 1000 * max(old)))
            print("gate  loop period unchanged (within %.0f%% of the baseline): %s" % (100 * PERIOD_GATE, "PASS" if abs(new - ref) <= PERIOD_GATE * ref else "FAIL"))
    print("mode %s; skipped: rows below 15 m/s in the comparisons" % args.mode)
    return 0


def _column(path, name, at):
    """one raw column of a signal log, on the rows read_log kept."""
    with open(path, encoding="utf-8", errors="replace") as f:
        f.readline()
        rows = list(csv.DictReader(f))
    t = np.array([float(r["t"]) for r in rows])
    return np.interp(at, t, np.array([float(r[name]) for r in rows]))


if __name__ == "__main__":
    sys.exit(main())
