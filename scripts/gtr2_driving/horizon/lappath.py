r"""The path of one driven lap from a full-rate log: read the log, resample at equal distance, curvature (steps 4 and 5 of
docs/third-model-plan.md). Needs numpy."""
import csv

import numpy as np

STEP = 5.0           # metres between path points


def read_full(path):
    rows = [r for r in csv.reader(l for l in open(path, encoding="utf-8", errors="replace") if not l.startswith("#"))]
    head = rows[0]
    def f(x):
        try:
            return float(x)
        except ValueError:
            return float("nan")
    a = np.array([[f(x) for x in r] for r in rows[1:]])
    return {k: a[:, i] for i, k in enumerate(head)}


def resample(x, z, step=STEP):
    """points along the path at equal distance: -> s, x, z"""
    d = np.hypot(np.diff(x), np.diff(z))
    s = np.concatenate([[0.0], np.cumsum(d)])
    grid = np.arange(0.0, s[-1], step)
    return grid, np.interp(grid, s, x), np.interp(grid, s, z)


def curvature(s, x, z, span=15.0):
    """signed curvature (1/m; positive turning right as the model's yaw) of a closed path: heading change over `span` metres."""
    n = len(s)
    k = max(1, int(round(span / (s[1] - s[0]) / 2)))
    hx = np.roll(x, -k) - np.roll(x, k)
    hz = np.roll(z, -k) - np.roll(z, k)
    th = np.unwrap(np.arctan2(-hx, -hz))
    th = np.concatenate([th, th[:1] + 2.0 * np.pi * np.round((th[-1] - th[0]) / (2.0 * np.pi))])      # a closed lap turns through whole circles
    ds = np.diff(s, append=s[-1] + (s[1] - s[0]))
    return np.diff(th) / ds / 1.0


def save_path(file, s, x, z, kappa, v):
    """the path of a lap and its planned speeds for the shadow worker (horizon/shadow_worker.py)."""
    np.savez(file, s=s, x=x, z=z, kappa=kappa, v=v)
