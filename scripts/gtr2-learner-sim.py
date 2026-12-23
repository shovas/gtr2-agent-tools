"""Compare lap-pair schedules, update rules and probe sizes of the time learner on simulated practices.

Purpose: plan M, review of 2026-12-23 (b), choosing what is worth driving. Each simulated practice draws the same kind of evidence the real ones
give: every corner's worth of speed, one pair's noise, the caps, the pull of the corner before, a slide now and then. The numbers below are measured
at Imola with the Maserati (gtr2-learner-budget.py, gtr2-pair-interference.py) and serve the choice of a design only, never the driver.
Reported per design: seconds a lap gained (linear units, measured gains were about 0.7 of them), the tenth percentile, seconds short of the best
speeds under the caps, and the share of clear corners that end on the wrong side of the unchanged plan. The scenarios vary what is not known; a
design is worth driving only if it wins in all of them.
Not modelled: slides that depend on the speed asked for, drift, incidents, the last corner (its worth is biased). So a larger probe looks better here
than it is.

--from ID ...: one scenario more, "these practices": worth at the plan, one fading for all corners, noise and slides fitted to the logged pairs of the
practices named (the caps and the pull of the corner before stay as stored). The fading is fitted within corners; where noise decides which way
a corner steps, that reads as a little more fading than there is.

usage: scripts/.venv/Scripts/python.exe -I scripts/gtr2-learner-sim.py [--n 20000] [--pairs 4] [--from 20261223_130240 ...]
Uses numpy. Reads scripts/gtr2_ui/runs/ with --from; writes nothing."""
import argparse
import json
import re
from pathlib import Path

import numpy as np

SLOPE = np.array([-.052, -.021, .025, -.062, .013, -.040, -.048, -.017, .002])      # seconds per +1 % planned speed, 470 to 4005 m
NOISE = np.array([.019, .025, .053, .025, .037, .087, .043, .017, .028])      # one pair's estimate of it, both sides driven (2 % apart): twice this on the time difference
COMMON = 0.030      # one noise for all corners, about their median
CAP = np.array([2.4, 1.6, 2.6, 3.7, 1.2, 1.4, 3.8, 2.3, 1.8])      # % above the plan
BEFORE = np.array([0, -.006, -.011, -.005, -.007, -.013, .007, -.002, -.008])      # seconds per +1 % at the corner before
HADAMARD = np.array([[1, 1, 1, 1], [1, -1, 1, -1], [1, 1, -1, -1], [1, -1, -1, 1]])      # pair by pattern
CLEAR = np.abs(SLOPE) >= 0.013


def asked(m, g, up, delta):
    """The speeds one lap asks for (%), with the learner's own limits: closed sides, no step down of over 1.5 probes from the corner before, caps."""
    g = np.where((g > 0) & ~up, 0.0, g)
    for j in range(1, g.shape[1]):
        g[:, j] = np.where((g[:, j] < 0) & (m[:, j - 1] + delta * g[:, j - 1] - m[:, j] + delta > 1.5 * delta), 0.0, g[:, j])
    return np.minimum(m + delta * g, CAP)


def logged(ids):
    """From the logged pairs of these practices: worth at the plan (s per +1 %), fading (s per 1 % per 1 %), noise as NOISE, slides per corner and pair."""
    runs = Path(__file__).resolve().parent / "gtr2_ui" / "runs"
    e, span, mid, slides = [], [], [], 0
    for sid in ids:
        run = json.loads((runs / ("run_%s.json" % sid)).read_text(encoding="utf-8"))
        probe = run["options"]["optimum_time_learn"][0] * 100.0
        laps = {}
        for line in (runs / run["files"]["events"]).read_text(encoding="utf-8", errors="replace").splitlines():
            q = re.search(r"time learner: corner (\d+) of \d+ slid", line)
            slides += bool(q) and int(q[1]) <= len(SLOPE)
            q = re.search(r"time learner: lap \d+ k (\d+) speeds \S+ x (.+)$", line)
            if q:
                laps[int(q[1])] = (np.array([float(x) for x in q[2].split()]) - 1.0) * 100.0
            q = re.search(r"time learner: pair (\d+), cost of the faster speed (.+?);", line)
            if q:
                a, b = laps[2 * int(q[1]) - 2], laps[2 * int(q[1]) - 1]
                e.append([np.nan if x == "-" else float(x) / probe for x in q[2].split()])
                span.append(a - b)
                mid.append((a + b) / 2.0)
    e, w, mid = (np.array(x)[:, :len(SLOPE)] for x in (e, np.square(span), mid))
    w = np.where(np.isfinite(e) & (w > 0.16), w, 0.0)
    e = np.nan_to_num(e)
    mean = lambda x: (w * x).sum(0) / w.sum(0)
    worth, at = mean(e), mean(mid)
    noise = np.sqrt((w * (e - worth) ** 2).sum(0) / ((w > 0).sum(0) - 1))
    bend = float(((w * (mid - at) * (e - worth)).sum(0) / noise ** 2).sum() / ((w * (mid - at) ** 2).sum(0) / noise ** 2).sum())
    noise = np.sqrt((w * (e - worth - bend * (mid - at)) ** 2).sum(0) / ((w > 0).sum(0) - 1))
    print("these practices (%d pairs): worth at the plan %s; fading %.4f; noise of a pair's time difference %s; slides %d in %d" % (
        len(e), " ".join("%.3f" % x for x in worth - bend * at), bend, " ".join("%.3f" % x for x in noise), slides, e.size))
    return worth - bend * at, bend, noise / 2.0, slides / e.size


def practice(rng, n, pairs, design, rule, delta, scale, bend, pull, noise, slide, worth0=None, noise0=None):
    """n practices at once; returns the learned multipliers (%) and the seconds gained."""
    c = len(SLOPE)
    s = (SLOPE if worth0 is None else worth0) * scale      # at the plan
    noise_of = NOISE if noise0 is None else noise0
    m, total, count, last = np.zeros((n, c)), np.zeros((n, c)), np.zeros((n, c)), np.zeros((n, c))
    up, seen = np.ones((n, c), bool), np.zeros((n, c))
    for p in range(pairs):
        if design == "random":
            g = rng.choice((-1.0, 1.0), size=(n, c))
        else:      # neighbours get different patterns, the pattern order and signs drawn per practice
            row, turn = rng.permuted(np.tile(np.arange(4), (n, 1)), axis=1) if p == 0 else row, rng.choice((-1.0, 1.0), size=(n, c)) if p == 0 else turn
            g = HADAMARD[row[:, [p % 4]], np.arange(c) % 4] * turn
        a, b = asked(m, g, up, delta), asked(m, -g, up, delta)
        worth = lambda x: s * x + 0.5 * bend * x * x
        d = worth(a) - worth(b) + pull * BEFORE * (np.roll(a, 1, 1) - np.roll(b, 1, 1)) + rng.standard_normal((n, c)) * 2.0 * noise_of * noise
        span = a - b
        use = np.abs(span) > 0.4 * delta
        e = np.where(use, d / np.where(use, span, 1.0), 0.0)      # seconds per +1 %
        slid = rng.random((n, c)) < slide
        w = np.where(use & ~slid, span ** 2, 0.0)
        total += e * w
        count += w
        seen += w > 0
        mean = total / np.maximum(count, 1e-9)
        now = np.where(use & (np.abs(e) * delta > 0.01), -np.sign(e), 0.0)
        if rule == "now":
            step = now
        elif rule == "agree":      # two steps from the second pair in a row that says the same
            step = now * np.where((now == last) & (now != 0), 2.0, 1.0)
        elif rule == "mean":      # one step by the mean of all pairs so far
            step = np.where(use & (np.abs(mean) * delta > 0.01), -np.sign(mean), 0.0)
        elif rule in ("mean2", "later2", "ideal2"):      # the same, two steps where the mean is over two errors: with one noise for all corners, or each corner's own (the driver may not store that); later2: never on a corner's first judged pair
            err = 2.0 * (noise_of * noise if rule == "ideal2" else COMMON) / np.sqrt(np.maximum(count, 1e-9))
            step = np.where(use & (np.abs(mean) * delta > 0.01), -np.sign(mean), 0.0) * np.where((np.abs(mean) > 2.0 * err) & ((seen > 1) | (rule != "later2")), 2.0, 1.0)
        elif rule == "both2":      # one step by the last pair; two where the mean of at least two pairs agrees and is over two errors
            err = 2.0 * COMMON / np.sqrt(np.maximum(count, 1e-9))
            step = now * np.where((np.sign(mean) == -now) & (np.abs(mean) > 2.0 * err) & (seen > 1), 2.0, 1.0)
        last = now
        step = np.where(slid, 0.0, step)
        m = np.clip(m + step, -4.0, CAP)
        m = np.where(slid & up, np.maximum(m - 1.0, -4.0), m)
        up &= ~slid
    gain = -(s * m + 0.5 * bend * m * m)
    grid = np.linspace(-4.0, 1.0, 101)[:, None] * 1.0
    levels = np.where(grid > 0, grid * CAP, grid)
    best = np.max(-(s * levels + 0.5 * bend * levels ** 2), 0).sum()
    wrong = (np.sign(m) == np.sign(s))[:, CLEAR].mean()
    return gain.sum(1), best, wrong


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n", type=int, default=20000)
    ap.add_argument("--pairs", type=int, default=4)
    ap.add_argument("--from", dest="ids", nargs="+", default=[], metavar="ID")
    a = ap.parse_args()
    scenarios = {"as measured": (1.0, 0.0, 1.0, 1.0, 0.04), "worth halves": (0.5, 0.0, 1.0, 1.0, 0.04), "worth fades with speed": (1.0, 0.010, 1.0, 1.0, 0.04),
                 "pull x3": (1.0, 0.0, 3.0, 1.0, 0.04), "noise x1.5": (1.0, 0.0, 1.0, 1.5, 0.04), "slides x3": (1.0, 0.0, 1.0, 1.0, 0.12)}
    if a.ids:
        worth, bend, noise, slide = logged(a.ids)
        scenarios = dict({"these practices": (1.0, bend, 1.0, 1.0, slide, worth, noise), "these, worth x0.7": (0.7, bend, 1.0, 1.0, slide, worth, noise)}, **scenarios)
    designs = [("random", "now", 1.0), ("hadamard", "now", 1.0), ("random", "agree", 1.0), ("random", "mean", 1.0), ("random", "mean2", 1.0), ("random", "ideal2", 1.0), ("hadamard", "mean2", 1.0),
               ("random", "now", 1.5), ("random", "mean2", 1.5), ("random", "later2", 1.5), ("random", "both2", 1.5)]
    for name, sc in scenarios.items():
        print("\n%s, %d pairs" % (name, a.pairs))
        for design, rule, delta in designs:
            rng = np.random.default_rng(1)
            g, best, wrong = practice(rng, a.n, a.pairs, design, rule, delta, *sc)
            print("  %-9s %-6s probe %.1f %%: gain %.3f  p10 %.3f  short of best %.3f  wrong side %4.1f %%" % (
                design, rule, delta, g.mean(), np.percentile(g, 10), best - g.mean(), 100.0 * wrong))


if __name__ == "__main__":
    main()
