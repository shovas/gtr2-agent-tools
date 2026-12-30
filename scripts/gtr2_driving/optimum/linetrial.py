"""Plan L K39: trying small line changes in practice, lap by lap, and measuring which are faster.

Purpose: whole-lap lines optimised on a model lost every time they were driven (L.69, L.71, L.76), and the driver repeats its own line to
within 0.06 m, so recorded laps cannot say whether a line 0.2 m away is faster. Here each flying lap shifts the line a little at the entry,
the apex and the exit of every corner of the plan, towards the inside or the outside by a seeded pattern. Laps come in pairs, the second the
mirror of the first, so a shift is compared with its opposite inside one session. scripts/gtr2-line-trial.py reads the effects.
It is an experiment on the reference line, not a driving model: nothing is fed back while driving.
Usage (from gtr2-drive-lap.py --optimum-line-trial SEED): t = LineTrial(s, X, Y, psi, kappa, v, room_l, room_r, seed); X, Y, scale, signs = t.lap(n)."""
import json
from pathlib import Path

import numpy as np

WHERE = (-60.0, 0.0, 50.0)      # m from the corner's lowest speed: entry, apex, exit
SIGMA = 25.0                    # m, length of one shift
ROOM = 0.3                      # m, the edge margin no shift goes under
LAT = 8.0                       # m/s2, a minimum of the plan with less cornering than this is not a corner


def corners(s, kappa, v):
    """Indices of the plan's corner minimums."""
    n, k = len(v), np.abs(kappa)
    return [i for i in range(n) if v[i] == min(v[(i + j) % n] for j in range(-8, 9)) and v[i] ** 2 * max(k[(i + j) % n] for j in range(-3, 4)) > LAT]


def signs(seed, lap, n):
    """The pattern of flying lap `lap` (2, 3, ...): +1 towards the inside, -1 towards the outside; laps 2 and 3, 4 and 5, ... are mirrored."""
    pair, second = divmod(lap - 2, 2)
    return np.random.default_rng((int(seed), int(pair))).choice((-1.0, 1.0), size=n) * (-1.0 if second else 1.0)


def levels(seed, lap, n):
    """The three-level pattern of flying lap `lap` (2, 3, ...): +1, 0 (the line itself) or -1 for each shift. Every three laps from lap 3 give each
    shift each level once, so what changes slowly (fuel, tyres) cancels; lap 2, which a learner in the session may spend learning, stands apart."""
    block, i = divmod(int(lap) - 3, 3)
    rng = np.random.default_rng((int(seed), block + 1000, 11))
    return rng.permuted(np.tile([-1.0, 0.0, 1.0], (n, 1)), axis=1)[:, i]


def save(path, line, use, amp=0.25, speeds=True):
    """speeds=False: measured with the planned speeds left alone (the three-level probe), so the driver leaves them alone too."""
    Path(path).write_text(json.dumps({"line": Path(line).name, "shifts": [float(x) for x in use], "amp": float(amp), "speeds": bool(speeds)}) + "\n", encoding="utf-8")


def load(path, line):
    """(shifts, their size in m, whether the speed factor applies) from a file written by save(); ValueError if measured on another line."""
    m = json.loads(Path(path).read_text(encoding="utf-8"))
    if m["line"] != Path(line).name:
        raise ValueError("the shifts in %s belong to %s, not to %s" % (Path(path).name, m["line"], Path(line).name))
    if not all(abs(x) <= 1.0 for x in m["shifts"]):
        raise ValueError("a shift larger than the one driven in the trials")
    return m["shifts"], float(m.get("amp", 0.25)), bool(m.get("speeds", True))


def combine(old, line, use, amp, speeds=False):
    """The shifts of `old` (a shift file the sessions were driven with) plus `use` at `amp` m, as one set: (shifts, amp) for save().
    speeds: whether the new picks were measured with scaled speeds; both sets must agree."""
    sh, am, sp = load(old, line)
    if sp != bool(speeds):
        raise ValueError("the shifts in %s and the new ones treat the planned speeds differently" % Path(old).name)
    if len(sh) != len(use):
        raise ValueError("%d shifts in %s, %d new ones" % (len(sh), Path(old).name, len(use)))
    total = am + float(amp)
    return [(am * a + float(amp) * float(b)) / total for a, b in zip(sh, use)], total


class LineTrial:
    def __init__(self, s, X, Y, psi, kappa, v, room_l, room_r, seed, amp=0.25, three=False):
        self.s, self.X, self.Y, self.psi, self.k, self.seed = [np.asarray(a, float) for a in (s, X, Y, psi, kappa)] + [seed]
        self.three = bool(three)      # levels() instead of mirrored signs(), and the planned speeds are left as they are
        self.rl, self.rr = np.asarray(room_l, float), np.asarray(room_r, float)
        self.at = corners(self.s, self.k, np.asarray(v, float))
        self.length = self.s[-1] + (self.s[1] - self.s[0])
        rows = []
        for i in self.at:
            turn = np.sign(self.k[i])
            for w in WHERE:
                d = (self.s - self.s[i] - w + 0.5 * self.length) % self.length - 0.5 * self.length
                rows.append(amp * turn * np.exp(-0.5 * (d / SIGMA) ** 2))
        self.rows = np.array(rows)

    def lap(self, n):
        """Flying lap n: the shifted line, the speed factor that keeps its cornering as planned, and the pattern. Lap 1 is the line itself."""
        if n < 2:
            return self.X, self.Y, np.ones(len(self.s)), np.zeros(len(self.rows))
        g = (levels if self.three else signs)(self.seed, n, len(self.rows))
        X, Y, f, _ = self.shifted(g)
        return X, Y, np.ones(len(self.s)) if self.three else f, g

    def shifted(self, g):
        """The line with each shift g (1 = its full size to the inside), the speed factor, and the metres moved (+ = more room on the left)."""
        m = np.asarray(g, float) @ self.rows
        m = np.minimum(np.maximum(m, -np.maximum(self.rl - ROOM, 0.0)), np.maximum(self.rr - ROOM, 0.0))
        X, Y = self.X + m * np.cos(self.psi), self.Y - m * np.sin(self.psi)
        k0, k1 = self._k(self.X, self.Y), self._k(X, Y)
        f = np.where(k0 > 0.004, np.clip(np.sqrt(k0 / np.maximum(k1, 1e-4)), 0.98, 1.02), 1.0)
        return X, Y, f, m

    @staticmethod
    def _k(X, Y):
        psi = np.arctan2(np.roll(X, -1) - X, np.roll(Y, -1) - Y)
        d = np.angle(np.exp(1j * (np.roll(psi, -1) - psi))) / np.hypot(np.roll(X, -1) - X, np.roll(Y, -1) - Y)
        w = np.exp(-0.5 * (np.arange(-8, 9) / 3.0) ** 2)
        return np.abs(np.convolve(np.r_[d[-8:], d, d[:8]], w / w.sum(), mode="valid"))

ORDER = "ABCDDCBA"      # plan M factorial (brief 2026-12-21 day): counterbalanced cells, from the first lap after the factors are frozen


def factorial_cell(lap, learn_laps):
    """The cell of flying lap `lap`: '' while the learner runs, else A (base), B (line), C (speed), D (both)."""
    k = lap - learn_laps - 1
    return "" if k < 0 else ORDER[k % len(ORDER)]


def factorial(trial, s, v, near, amp, dv):
    """The B and D line and the C speed shape at the corner minimum nearest s=near: entry (-60 m) to the inside, apex to the outside,
    by amp m (no curvature speed factor: the speeds stay the plan's); the speed shape is 1-dv on the entry (-110..-20 m), 1+dv from -20 to +60 m.
    Returns (X, Y, m, shape, s_min)."""
    i = min(range(len(trial.at)), key=lambda j: abs(trial.s[trial.at[j]] - near))
    g = np.zeros(len(trial.rows))
    g[3 * i], g[3 * i + 1] = amp / 0.25, -amp / 0.25
    X, Y, _, m = trial.shifted(g)
    s0 = trial.s[trial.at[i]]
    d = (np.asarray(s, float) - s0 + 0.5 * trial.length) % trial.length - 0.5 * trial.length
    shape = np.where((d >= -110.0) & (d < -20.0), 1.0 - dv, np.where((d >= -20.0) & (d < 60.0), 1.0 + dv, 1.0))
    return X, Y, m, shape, s0


def regions(at, v):
    """The corner regions of the plan: the region of each plan point, from the fastest point before a corner minimum in `at` to the fastest
    point after it (plan M speed trial). Returns (region of each point, the first point of each region)."""
    v, n = np.asarray(v, float), len(v)
    starts = []
    for j, i in enumerate(at):
        p = at[j - 1]
        span = np.arange(p, i + 1 if i > p else i + n + 1) % n
        starts.append(int(span[np.argmax(v[span])]))
    rid = np.zeros(n, int)
    for j, a in enumerate(starts):
        z = starts[(j + 1) % len(starts)]
        rid[np.arange(a, z if z > a else z + n) % n] = j
    return rid, starts


def speed_signs(seed, k, n):
    """The pattern of trial lap `k` (0, 1, ...): +1 faster, -1 slower for each corner; laps 0 and 1, 2 and 3, ... are mirrored."""
    pair, second = divmod(int(k), 2)
    return np.random.default_rng((int(seed), pair, 7)).choice((-1.0, 1.0), size=n) * (-1.0 if second else 1.0)


def pattern_signs(text, n):
    """A fixed pattern for the confirmation run: one letter per corner, u (+1, faster), d (-1, slower) or 0 (as planned)."""
    if len(text) != n or set(text) - set("ud0"):
        raise ValueError("speed pattern needs %d letters of u, d or 0, got %r" % (n, text))
    return np.array([{"u": 1.0, "d": -1.0, "0": 0.0}[c] for c in text])


def speed_shape(rid, signs, amp, ds, width=50.0):
    """The factor on the planned speed at each point: 1 + amp * sign of its region, the steps spread over `width` m."""
    f = 1.0 + float(amp) * np.asarray(signs, float)[rid]
    m = max(1, int(round(width / ds)) | 1)
    h = m // 2
    return np.convolve(np.r_[f[-h:], f, f[:h]] if h else f, np.ones(m) / m, mode="valid")
