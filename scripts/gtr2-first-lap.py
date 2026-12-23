"""Report a run's first flying lap through the Imola chicane (470 m) beside its second: the cold-tyre check of plan M.

Purpose: learned speeds applied to cold rear tyres made the car slide out of the chicane on flying lap 1 (2026-12-23). This prints, per lap, the
peak sideslip between 420 and 640 m of the path, the planned speed at 431 m (it separated slides from clean laps on short fuel: over 41.5 m/s),
the speed against the planned speed at 431 m (entry) and 551 m (exit), the rear tyre temperature
at 431 m and the lap's track limits. The pass rule of a cold-start change reads lap 1's peak sideslip (8 degrees).

usage: python -I scripts/gtr2-first-lap.py 20261222_223416 20261222_215222
Standard library only. Reads scripts/gtr2_ui/runs/run_<id>.json and the full log it names; writes nothing."""
import csv
import json
import math
import sys
from pathlib import Path

RUNS = Path(__file__).resolve().parent / "gtr2_ui" / "runs"
FROM, TO, ENTRY, EXIT = 420.0, 640.0, 431.0, 551.0


def report(sid):
    run = json.loads((RUNS / ("run_%s.json" % sid)).read_text(encoding="utf-8"))
    with (RUNS / run["files"]["full"]).open(newline="", encoding="utf-8", errors="replace") as f:
        next(f)      # a comment line before the header
        rd = csv.reader(f)
        head = next(rd)
        c = {k: i for i, k in enumerate(head)}
        rows = [r for r in rd if len(r) == len(head)]
    out_lap = min(int(float(r[c["lap"]])) for r in rows)      # numbered from all rows: dropping some first shifts the laps
    for n in (1, 2):
        seg = [r for r in rows if int(float(r[c["lap"]])) - out_lap == n and r[c["opt_s"]] and FROM < float(r[c["opt_s"]]) < TO]
        if not seg:
            print("%s lap %d: not in the log" % (sid, n))
            continue

        def at(s):
            r = min(seg, key=lambda x: abs(float(x[c["opt_s"]]) - s))
            return r, math.hypot(float(r[c["vx"]]), float(r[c["vz"]])) - float(r[c["opt_vplan"]])

        slip = max(abs(math.degrees(math.atan2(float(r[c["vx"]]), -float(r[c["vz"]])))) for r in seg)
        r0, entry = at(ENTRY)
        limits = run["laps"][n - 1].get("track_limits", 0) if n <= len(run.get("laps", [])) else 0
        print("%s lap %d: peak sideslip %4.1f deg, planned %.1f m/s at entry, speed against plan %+.1f entry %+.1f exit m/s, rear tyres %.0f C, track limits %d" % (
            sid, n, slip, float(r0[c["opt_vplan"]]), entry, at(EXIT)[1], (float(r0[c["temp_k_lr"]]) + float(r0[c["temp_k_rr"]])) / 2.0 - 273.15, limits))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    for run_id in sys.argv[1:]:
        report(run_id)
