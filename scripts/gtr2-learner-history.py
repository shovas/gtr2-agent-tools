"""Learning histories of the time learner: what each practice did per corner, what qualifying then drove, and where the events differ.

Purpose: plan M step 2 (docs/current-mission.md "Plan now"). For every learner practice given: its final multipliers, caps, the steps each corner
took (from the clock: with or against the pooled slope; from a slide), and its qualifying region times against the control events. The difference
between learner events is split into what the multipliers predict (pooled seconds per +1 %, as gtr2-learner-budget.py) and the rest (the car's
learned section factors, the laps as driven, noise: not separable here). Each corner's shortfall from the best the slope supports is split into
too few pairs, steps against the slope, slide steps and undecided pairs. A rough, linear account for choosing the next learner change, never
for the driver.

usage: scripts/.venv/Scripts/python.exe -I scripts/gtr2-learner-history.py --event P:Q1,Q2,Q3 [...] --control Q1,Q2,Q3 [...] --slopes P1,P2,...
--event: a learner practice id and its qualifying ids; --control: the qualifying ids of one control event; --slopes: practices for the slopes.
Uses numpy. Reads scripts/gtr2_ui/runs/; writes nothing."""
import argparse
import contextlib
import csv
import io
import json
import re
import runpy
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
RUNS = HERE / "gtr2_ui" / "runs"
QUALI_LAPS = (2, 3, 4)      # the counted flying laps of the standing qualifying session


def run_of(sid):
    return json.loads((RUNS / ("run_%s.json" % sid)).read_text(encoding="utf-8"))


def region_times(sid, bounds, timelearn):
    """Seconds per corner region, mean over the counted flying laps of one qualifying run: as driven, and as planned (the distance over the planned
    speed: section factors and multipliers together)."""
    run = run_of(sid)
    with (RUNS / run["files"]["full"]).open(newline="", encoding="utf-8", errors="replace") as f:
        next(f)
        rd = csv.reader(f)
        head = next(rd)
        c = {k: i for i, k in enumerate(head)}
        rows = [r for r in rd if len(r) == len(head)]
    out_lap = min(int(float(r[c["lap"]])) for r in rows)
    laps = {}
    for r in rows:
        n = int(float(r[c["lap"]])) - out_lap
        if r[c["opt_s"]]:
            laps.setdefault(n, []).append((float(r[c["opt_s"]]), float(r[c["t"]]), float(r[c["opt_vplan"]])))
    got, plan = [], []
    for n in QUALI_LAPS:
        if n not in laps or n + 1 not in laps:
            continue
        timer = timelearn.CornerTimeLearner(bounds)
        planned = np.zeros(len(bounds) - 1)
        for (s0, _, v0), (s1, _, _) in zip(laps[n], laps[n][1:]):
            if 0.0 < s1 - s0 < 50.0 and v0 > 5.0:
                planned[min(max(int(np.searchsorted(bounds, s0, side="right")) - 1, 0), len(planned) - 1)] += (s1 - s0) / v0
        plan.append(planned)
        for s, t in [x[:2] for x in laps[n]] + [(s + bounds[-1] + 5.0, t) for s, t, _ in laps[n + 1][:400] if s < 300.0]:
            timer.tick(s if s < bounds[-1] + 5.0 else bounds[-1], t)
        got.append(timer.times())
    return np.array([np.nanmean(got, 0), np.mean(plan, 0)])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--event", action="append", required=True, metavar="P:Q,Q,Q")
    ap.add_argument("--control", action="append", required=True, metavar="Q,Q,Q")
    ap.add_argument("--slopes", required=True, metavar="P,P,...")
    a = ap.parse_args()
    budget = runpy.run_path(str(HERE / "gtr2-learner-budget.py"), run_name="budget")
    tool = runpy.run_path(str(HERE / "gtr2-learner-replay.py"), run_name="replay")
    timelearn, made = tool["timelearn"], []
    base = timelearn.CornerTimeLearner

    class Kept(base):
        def __init__(self, *args, **kw):
            super().__init__(*args, **kw)
            made.append(self)

    e = np.array([p for sid in a.slopes.split(",") for p in budget["pairs"](sid)])
    n = np.sum(np.isfinite(e), 0)
    slope = np.nanmean(e, 0)      # seconds per +1 %; negative: faster pays
    clear = np.abs(slope) > 2.0 * np.nanstd(e, 0, ddof=1) / np.sqrt(n)
    clear[-1] = False      # the last corner's pair slope is biased (slid pairs are not judged): the randomised trial found no gain there

    events, names, bounds = [], None, None
    for spec in a.event:
        practice, quali = spec.split(":")
        timelearn.CornerTimeLearner, out = Kept, io.StringIO()
        with contextlib.redirect_stdout(out):
            tool["replay"](practice, None)
        timelearn.CornerTimeLearner = base
        learner = made[-1]
        names = re.findall(r"(\d+):[\d.]+", out.getvalue().split("learned at the end", 1)[1].split("\n")[0])
        bounds = learner.bounds
        run = run_of(practice)
        text = (RUNS / run["files"]["events"]).read_text(encoding="utf-8", errors="replace")
        m, size = np.ones(len(names)), run["options"]["optimum_time_learn"][1]
        ahead, against, slid, still, pairs = (np.zeros(len(names)) for _ in range(5))
        for line in text.splitlines():
            q = re.search(r"time learner: corner (\d+) of \d+ slid.*multiplier (\S+)", line)
            if q:
                j = int(q[1]) - 1
                slid[j] += float(q[2]) != round(m[j], 2)
                m[j] = float(q[2])
                continue
            q = re.search(r"time learner: pair \d+,.*multipliers (.+)$", line)
            if q:
                new = np.array([float(x) for x in q[1].split()])
                step = np.round((new - m) / size)
                toward = np.where(slope < 0, 1.0, -1.0)
                ahead += step * toward > 0
                against += step * toward < 0
                still += step == 0
                pairs += 1
                m = new
        cap = learner.caps()
        final = np.minimum(m, cap)
        times, planned = np.nanmean([region_times(q_, bounds, timelearn) for q_ in quali.split(",")], 0)
        target = np.where(clear & (slope < 0), cap, np.where(clear, 0.96, 1.0))
        short = np.where(clear, np.maximum(target - final, 0.0), 0.0)
        few = np.minimum(np.maximum(target - (1.0 + pairs * size), 0.0), short)
        weight = np.array([2.0 * against, 2.0 * slid, still])      # a wrong step also has to be taken back
        parts = np.where(weight.sum(0) > 0, (short - few) * weight / np.maximum(weight.sum(0), 1e-9), 0.0)
        worth = np.where(clear, -slope * 100.0, 0.0)
        events.append({"id": practice, "seed": run["options"].get("optimum_time_seed"), "m": final, "cap": cap, "times": times, "planned": planned, "ahead": ahead,
                       "against": against, "slid": slid, "pairs": pairs, "lost": {"too few pairs": few * worth, "steps against the slope": parts[0] * worth,
                                                                                 "slide steps": parts[1] * worth, "undecided pairs": parts[2] * worth}})

    control, control_plan = np.array([np.nanmean([region_times(q_, bounds, timelearn) for q_ in spec.split(",")], 0) for spec in a.control]).transpose(1, 0, 2)
    line = lambda label, v, f: print("%-26s" % label + " ".join(f % x for x in v))
    line("corner (m)", [int(x) for x in names], "%7d")
    line("s per +1 %", slope, "%+7.3f")
    line("clear", clear.astype(int), "%7d")
    line("control spread (sd, s)", np.std(control, 0, ddof=1), "%7.3f")
    cm, pm = control.mean(0), control_plan.mean(0)
    diffs, preds, plans = [], [], []
    for ev in events:
        print("\n%s seed %s: %d pairs" % (ev["id"], ev["seed"], int(ev["pairs"].max())))
        line("final multiplier", ev["m"], "%7.3f")
        line("cap", ev["cap"], "%7.3f")
        line("steps towards the slope", ev["ahead"].astype(int), "%7d")
        line("steps against it", ev["against"].astype(int), "%7d")
        line("slide steps", ev["slid"].astype(int), "%7d")
        d, p = ev["times"] - cm, slope * 100.0 * (ev["m"] - 1.0)
        line("time against controls", d, "%+7.3f")
        line("multipliers predict", p, "%+7.3f")
        q = ev["planned"] - pm
        line("planned time", q, "%+7.3f")
        plans.append(q)
        print("lap: %+.3f s measured, %+.3f predicted" % (d.sum(), p.sum()))
        diffs.append(d)
        preds.append(p)
    diffs, preds, plans = np.array(diffs), np.array(preds), np.array(plans)
    print("\nbetween the %d learner events, per corner (sd, s):" % len(events))
    line("measured", diffs.std(0, ddof=1), "%7.3f")
    line("multipliers predict", preds.std(0, ddof=1), "%7.3f")
    line("rest", (diffs - preds).std(0, ddof=1), "%7.3f")
    line("planned time", plans.std(0, ddof=1), "%7.3f")
    line("driven less planned", (diffs - plans).std(0, ddof=1), "%7.3f")
    total, got = diffs.sum(1), preds.sum(1)
    cov = np.cov(total, got)
    print("lap: measured sd %.3f s, predicted sd %.3f, rest sd %.3f; share of the lap variance that goes with the multipliers %.0f %%" % (
        total.std(ddof=1), got.std(ddof=1), (total - got).std(ddof=1), 100.0 * cov[0, 1] / cov[0, 0]))
    planned = plans.sum(1)
    print("lap: planned time sd %.3f s, driven less planned sd %.3f; share of the lap variance that goes with the planned time %.0f %%" % (
        planned.std(ddof=1), (total - planned).std(ddof=1), 100.0 * np.cov(total, planned)[0, 1] / cov[0, 0]))
    print("lap totals, event: measured / planned / multipliers predict: " + "; ".join("%+.3f / %+.3f / %+.3f" % x for x in zip(total, planned, got)))
    own = np.array([-(ev["m"] - 1.0) * pm for ev in events])      # what the multipliers alone take off the planned time
    for label, v in (("multipliers", own), ("section factors and the rest", plans - own)):
        print("planned time from %s, per event: " % label + " ".join("%+.3f" % x for x in v.sum(1)) + "; sd %.3f, correlation with the measured lap %+.2f" % (
            v.sum(1).std(ddof=1), np.corrcoef(v.sum(1), total)[0, 1]))
    print("planned time against measured lap: correlation %+.2f, %.2f s driven per planned second between events" % (
        np.corrcoef(planned, total)[0, 1], np.polyfit(planned, total, 1)[0]))
    dm = lambda v: v - v.mean(0)
    for label, x in (("multiplier prediction", preds), ("planned time", plans)):
        print("within corners, seconds driven per second of %s: %.2f (correlation %.2f)" % (
            label, (dm(x) * dm(diffs)).sum() / (dm(x) ** 2).sum(), np.corrcoef(dm(x).ravel(), dm(diffs).ravel())[0, 1]))
    print("\nshortfall from the slope's best, seconds a lap (mean over events; sd between them):")
    for k in events[0]["lost"]:
        v = np.array([ev["lost"][k].sum() for ev in events])
        print("  %-24s %.3f  sd %.3f" % (k, v.mean(), v.std(ddof=1)))


if __name__ == "__main__":
    main()
