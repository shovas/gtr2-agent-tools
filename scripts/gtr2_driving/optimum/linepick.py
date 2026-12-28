"""Plan Passport stage 3: keep a new racing line only where driving measures a gain, with no distances of any one track written down.

Purpose: a line from the point-mass optimiser is right in some corners and wrong in others (plan 12, section 39: 0.17 s gained over one stretch,
0.27 s lost at a chicane). This cuts the lap into one section for each corner of the speed plan (from the fastest point before it to the fastest
point after it, so the run out of the corner counts with it), times each section on laps of the old line and of the new one, and names the
sections to take from the new line. gtr2-line-build.py --new calls it.
Usage: sections(s, kappa, v) -> [(from_m, to_m)]; times(t, s, lap, length, cuts) -> {(lap, k): seconds}; pick(old, new, gain) -> [k]."""
import numpy as np

from gtr2_driving.horizon.lappath import curvature
from gtr2_driving.optimum import linetrial

SHORTEST = 150.0      # m; a shorter section (the two halves of a chicane) is one with the section after it
GAIN = 0.02           # s; the least gain of a section's median time that takes it from the new line


def sections(s, kappa, v, shortest=SHORTEST):
    """[(from, to)] in metres round the lap, cut at the fastest point between two corners; the last may cross the start line (from > to)."""
    n = len(v)
    length = s[-1] + (s[1] - s[0])
    corners = linetrial.corners(s, kappa, v)
    if len(corners) < 2:
        return [(0.0, float(length))]
    cuts = []
    for a, b in zip(corners, corners[1:] + [corners[0] + n]):
        between = np.arange(a, b)
        cuts.append(float(s[between[np.argmax(v[between % n])] % n]))
    cuts = sorted(set(cuts))
    i = 0
    while i < len(cuts) and len(cuts) > 1:
        if (cuts[(i + 1) % len(cuts)] - cuts[i]) % length < shortest:
            del cuts[(i + 1) % len(cuts)]
        else:
            i += 1
    return [(a, b) for a, b in zip(cuts, cuts[1:] + cuts[:1])]


def respaced(path, step=5.0):
    """The same line with its points evenly spaced along itself, and s and the curvature measured on the ground.
    A line shifted off another keeps that line's distances, so its curvature reads too gentle where it runs inside and its points bunch up:
    both the speed planner (s, kappa) and the steering (the mean spacing) then misjudge the bend."""
    x, z = path["x"], path["z"]
    far = np.concatenate([[0.0], np.cumsum(np.hypot(np.roll(x, -1) - x, np.roll(z, -1) - z))])
    length = far[-1]
    n = int(round(length / step))
    s = np.arange(n) * length / n
    out = {k: np.interp(s, far, np.append(v, v[0])) for k, v in path.items() if k not in ("s", "kappa")}
    out["s"] = s
    out["kappa"] = curvature(s, out["x"], out["z"])
    return out


def times(t, s, lap, length, cuts):
    """{(lap number, section index): seconds} from a session's samples: clock, path distance, lap number. Sections not driven whole are left out."""
    t, s, lap = (np.asarray(q, float) for q in (t, s, lap))
    far = np.unwrap(s * 2 * np.pi / length) * length / (2 * np.pi)      # metres since the first sample's lap began, the start line counted on
    far = np.maximum.accumulate(far)
    keep = np.r_[True, np.diff(far) > 0]
    far, t, lap = far[keep], t[keep], lap[keep]
    out = {}
    for k, (a, b) in enumerate(cuts):
        span = (b - a) % length or length
        for turn in range(int(far[0] // length), int(far[-1] // length) + 1):
            lo = turn * length + a
            hi = lo + span
            if lo < far[0] or hi > far[-1]:
                continue
            number = int(lap[min(np.searchsorted(far, 0.5 * (lo + hi)), len(lap) - 1)])      # the lap the section's middle belongs to
            out[(number, k)] = float(np.interp(hi, far, t) - np.interp(lo, far, t))
    return out


def pick(old, new, n, gain=GAIN):
    """old, new: one {section: median seconds} per session. -> ([k kept], [per section: new mean minus old mean, or None]).
    Kept: the mean over the new line's sessions is at least `gain` under the old line's, and every new session on its own is under it."""
    keep, diff = [], []
    for k in range(n):
        a = [q[k] for q in old if k in q]
        b = [q[k] for q in new if k in q]
        if not a or not b:
            diff.append(None)
            continue
        base = float(np.mean(a))
        d = float(np.mean(b)) - base
        diff.append(d)
        if d <= -gain and max(b) < base:
            keep.append(k)
    return keep, diff
