"""Replay logged learner practices through the time learner as it is now: would it have asked for the speed that failed?

Purpose: check a change to gtr2_driving/optimum/timelearn.py against the failures already on file before any game time is spent on it.
Prints what each corner ends at, and for every lap with an off-track the corner, what was asked of the car then and what the current rules would ask. The learner is fed
the logged lap distance, time and sideslip in order; the laps were driven under the older rules, so this is a screen, not a prediction:
a failure it would still allow will probably happen again, one it would not allow is only possibly prevented.

usage: scripts/.venv/Scripts/python.exe -I scripts/gtr2-learner-replay.py 20261222_154116 20261222_160000 [--delta 0.01] [--bold 0.03] [--agree 0.06]
--delta: the probe size the candidate would use (default: the size the run used). --bold: the double-step threshold (--optimum-time-bold).
--agree: the pair noise of the two steps on agreement (--optimum-time-agree).
Uses numpy. Reads scripts/gtr2_ui/runs/run_<id>.json and the files it names; writes nothing."""
import csv
import json
import math
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from gtr2_driving.optimum import linetrial, timelearn  # noqa: E402

RUNS = HERE / "gtr2_ui" / "runs"


def replay(sid, delta=None, bold=None, agree=None):
    run = json.loads((RUNS / ("run_%s.json" % sid)).read_text(encoding="utf-8"))
    o = run["options"]
    if not o.get("optimum_time_learn"):
        return print("%s: no time learner in this run" % sid)
    path = np.load(RUNS / "optimum" / Path(str(o["optimum_path"]).replace("\\", "/")).name)
    at = linetrial.corners(path["s"], path["kappa"], path["v"])
    _, starts = linetrial.regions(at, path["v"])
    bounds = [float(path["s"][i]) for i in starts] + [float(path["s"][-1]) - 5.0]
    learner = timelearn.CornerTimeLearner(bounds, delta or o["optimum_time_learn"][0], o["optimum_time_learn"][1], seed=o.get("optimum_time_seed") or 1,
                                          bold=o.get("optimum_time_bold", 0.0) if bold is None else bold, agree=o.get("optimum_time_agree", 0.0) if agree is None else agree)
    first = o.get("optimum_time_learn_from") or o["optimum_learn_laps"]
    events = (RUNS / run["files"]["events"]).read_text(encoding="utf-8", errors="replace").splitlines()
    # what was driven then: the logged multipliers, or (older logs) the last learned ones times the probe
    driven, m = {}, np.ones(learner.n)
    for line in events:
        q = re.search(r"time learner: corner (\d+) of \d+ slid.*multiplier (\S+)", line)
        if q:
            m[int(q[1]) - 1] = float(q[2])
        q = re.search(r"time learner: pair \d+,.*multipliers (.+)$", line)
        if q:
            m = np.array([float(x) for x in q[1].split()])
        q = re.search(r"time learner: lap (\d+) k \d+ speeds (\S+)(?: x (.+))?$", line)
        if q:
            sign = np.array([{"+": 1, "-": -1, "0": 0}[c] for c in q[2]])
            driven[int(q[1])] = np.array([float(x) for x in q[3].split()]) if q[3] else m * (1.0 + o["optimum_time_learn"][0] * sign)
    off = {}
    for line in events:
        q = re.search(r"OFFTRACK x=(\S+) z=(\S+) v=\S+ lap=(\d+)", line)
        if q:
            off.setdefault(int(q[3]), (float(q[1]), float(q[2])))
    rows = list(csv.reader((RUNS / run["files"]["full"]).open(encoding="utf-8", errors="replace")))[1:]
    head, rows = rows[0], rows[1:]
    c = {k: i for i, k in enumerate(head)}
    data = [r for r in rows if len(r) == len(head)]
    out_lap = min(int(float(r[c["lap"]])) for r in data)
    now, lap, where = {}, None, {}
    for r in data:
        if not r[c["opt_s"]]:
            continue
        n = int(float(r[c["lap"]])) - out_lap
        s, t = float(r[c["opt_s"]]), float(r[c["t"]])
        if n != lap:
            if lap is not None:
                if n > first:
                    k = n - first - 1
                    if k > 0:
                        learner.lap_end(k - 1)
                    else:
                        learner.reset_lap()
                    now[n] = learner.multipliers(k)
                else:
                    learner.reset_lap()
            lap = n
        vx, vz = float(r[c["vx"]]), float(r[c["vz"]])
        learner.tick(s, t, math.degrees(math.atan2(vx, -vz)) if math.hypot(vx, vz) > 10.0 else 0.0)
        if n in off and n not in where and math.hypot(float(r[c["x"]]) - off[n][0], float(r[c["z"]]) - off[n][1]) < 8.0:
            where[n] = s
    names = [int(path["s"][i]) for i in at]
    print("%s: learned at the end " % sid + " ".join("%d:%.3f" % (n_, m_) for n_, m_ in zip(names, learner.multipliers())))
    print("%s: %d laps with an off-track" % (sid, len(off)))
    for n in sorted(off):
        if n not in where:
            print("  lap %d: place not found in the full log" % n)
            continue
        j = (int(np.searchsorted(bounds[:-1], where[n], side="right")) - 1) % learner.n
        then, new = driven.get(n), now.get(n)
        print("  lap %d at %.0f m (corner %d m): asked then %s, now %s; corner before: then %s, now %s" % (
            n, where[n], names[j], "%.3f" % then[j] if then is not None else "plain",
            "%.3f" % new[j] if new is not None else "plain",
            "%.3f" % then[j - 1] if then is not None else "plain", "%.3f" % new[j - 1] if new is not None else "plain"))


if __name__ == "__main__":
    args = sys.argv[1:]
    d = None
    if "--delta" in args:
        i = args.index("--delta")
        d, args = float(args[i + 1]), args[:i] + args[i + 2:]
    b = None
    if "--bold" in args:
        i = args.index("--bold")
        b, args = float(args[i + 1]), args[:i] + args[i + 2:]
    g = None
    if "--agree" in args:
        i = args.index("--agree")
        g, args = float(args[i + 1]), args[:i] + args[i + 2:]
    if not args:
        raise SystemExit(__doc__)
    for run_id in args:
        replay(run_id, d, b, g)
