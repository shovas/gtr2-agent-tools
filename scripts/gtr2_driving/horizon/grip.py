r"""Local grip from measured force (step 3 of docs/third-model-plan.md): how much rear axle force the car delivered against what the
fitted car model gives at the same slip angle and load, per 20 m of lap, and what that says about the learned grip map's bins.

Only rows that carry information count: rear slip at or above `A_MIN` (near and past the force peak), no heavy braking or driving
(the combined-slip terms stay near 1), above 15 m/s, no impact within a second. Rear axle only: its slip angle comes from the logged
motion alone, the front's also needs the steering model. Conventions are the model's (positive to the right). Needs numpy.
"""
import numpy as np

from . import model as hm

A_MIN = np.radians(4.0)      # the rear force peaks at about 5 to 8 degrees of slip: below this the ratio says little
BIN_M = 20.0                 # the learned map's bin width, m
ACC_MAX = 3.0                # |forward acceleration| above this makes the combined-slip terms matter, m/s^2


def rear_ratio(d, p):
    """-> (ratio, informative): measured over model rear force per row (nan where not informative) and the row mask."""
    u = np.maximum(d["speed"] * np.cos(d["beta"]), 1.0)
    w = d["speed"] * np.sin(d["beta"])
    alpha = -np.arctan((w - hm.LR * d["r"]) / np.maximum(u, hm.U_MIN))
    mu_model = hm.axle_mu(alpha, d["fz_r"], p["rear"], hm.FZ_REF_R)
    mu_meas = d["fy_r"] / np.maximum(d["fz_r"], 1.0)
    ok = (d["quiet"] & (d["speed"] > 15.0) & (np.abs(alpha) >= A_MIN) & (np.abs(d["a_fwd"]) < ACC_MAX) & (d["gear"] >= 1)
          & (d["fz_r"] > 2000.0) & (np.abs(mu_model) > 0.5) & (np.sign(mu_meas) == np.sign(mu_model)))
    ratio = np.full(len(u), np.nan)
    ratio[ok] = mu_meas[ok] / mu_model[ok]
    return ratio, ok


def bin_medians(dist, ratio, min_rows=4):
    """{bin index: (median ratio, rows)} for the bins with at least `min_rows` informative rows."""
    out = {}
    b = np.floor(dist / BIN_M).astype(int)
    for k in np.unique(b[~np.isnan(ratio)]):
        v = ratio[(b == k) & ~np.isnan(ratio)]
        if len(v) >= min_rows:
            out[int(k)] = (float(np.median(v)), int(len(v)))
    return out


def event_windows(t, ratio, events, before=3.0, deficit=0.85):
    """for each event time: the lowest ratio in the `before` seconds ahead of it (nan when none), and the same for every second of the log
    that is not within 5 s of an event: -> (event minima, elsewhere minima). A deficit is a minimum under `deficit`."""
    ev = np.array(events, float)
    near = np.zeros(len(t), bool)
    for e in ev:
        near |= np.abs(t - e) < 5.0
    def low(a, b):
        v = ratio[(t >= a) & (t < b)]
        v = v[~np.isnan(v)]
        return float(v.min()) if len(v) >= 2 else np.nan
    at = np.array([low(e - before, e) for e in ev])
    starts = np.arange(t[0] + before, t[-1], 1.0)
    els = np.array([low(s - before, s) for s in starts if not near[np.searchsorted(t, s) - 1]])
    return at, els
