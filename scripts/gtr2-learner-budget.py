"""What the time learner leaves on the table: seconds per +1 % planned speed at each corner, and how far each practice ended from its caps.

Purpose: plan M step 2 (docs/current-mission.md "Plan now"): choose the learner change that recovers the most. The slopes pool the logged lap pairs
of all the practices given; they are for this budget only and never go into the driver, which learns from scratch in every event.
Limits: linear; practice fuel; a pair whose corner slid is not judged, so the slope of a corner that slides often is biased towards its good
laps (the last corner: use the randomised trial in memory/imola-mc12-corners.md). Measured gains were about 0.7 of what these slopes predict.

usage: scripts/.venv/Scripts/python.exe -I scripts/gtr2-learner-budget.py [--from-id 20261222_171316] <practice run ids> ...
--from-id: slopes from every id given, the "left" table only for completed practices from this id on (those driven with
the current rules).
Uses numpy. Replays the practices through gtr2-learner-replay.py; writes nothing."""
import argparse
import contextlib
import io
import json
import re
import runpy
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
RUNS = HERE / "gtr2_ui" / "runs"


def pairs(sid):
    """The logged cost of the faster speed of each lap pair, per +1 % (NaN where a corner was not judged)."""
    run = json.loads((RUNS / ("run_%s.json" % sid)).read_text(encoding="utf-8"))
    probe = run["options"]["optimum_time_learn"][0] / 0.01
    text = (RUNS / run["files"]["events"]).read_text(encoding="utf-8", errors="replace")
    return [[np.nan if x == "-" else float(x) / probe for x in m.split()] for m in re.findall(r"pair \d+, cost of the faster speed (.+?);", text)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="+")
    ap.add_argument("--from-id", default="")
    a = ap.parse_args()
    e = np.array([p for sid in a.ids for p in pairs(sid)])
    n = np.sum(np.isfinite(e), 0)
    slope, sd = np.nanmean(e, 0), np.nanstd(e, 0, ddof=1)
    se = sd / np.sqrt(n)
    tool = runpy.run_path(str(HERE / "gtr2-learner-replay.py"), run_name="replay")
    timelearn, made = tool["timelearn"], []

    class Kept(timelearn.CornerTimeLearner):
        def __init__(self, *args, **kw):
            super().__init__(*args, **kw)
            made.append(self)

    timelearn.CornerTimeLearner = Kept
    rows, names = [], None
    for sid in a.ids:
        if sid < a.from_id or json.loads((RUNS / ("run_%s.json" % sid)).read_text(encoding="utf-8")).get("outcome") != "completed":
            continue
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            tool["replay"](sid, None)
        names = re.findall(r"(\d+):[\d.]+", out.getvalue().split("learned at the end", 1)[1].split("\n")[0])
        ended, cap = made[-1].multipliers(), made[-1].caps()
        rows.append((sid, ended, cap, np.where(slope < -2.0 * se, slope * 100.0 * (cap - ended), 0.0)))      # only where faster clearly pays
    line = lambda label, v, f: print("%-18s" % label + " ".join(f % x for x in v))
    line("corner (m)", [int(x) for x in names], "%7d")
    line("s per +1 %", slope, "%+7.3f")
    line("standard error", se, "%7.3f")
    line("one pair's noise", sd, "%7.3f")
    line("pairs judged", n, "%7d")
    print("pairs in all: %d; below: seconds left to the caps where the slope is clear (unscaled)" % len(e))
    for sid, ended, cap, left in rows:
        line(sid, left, "%+7.3f")
        print("%-18ssum %+.3f, without the last corner %+.3f" % ("", left.sum(), left[:-1].sum()))
    line("mean", np.mean([r[3] for r in rows], 0), "%+7.3f")


if __name__ == "__main__":
    main()
