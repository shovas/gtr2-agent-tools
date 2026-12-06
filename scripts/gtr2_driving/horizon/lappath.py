r"""The path of one driven lap from a full-rate log: read the log, resample at equal distance, curvature (steps 4 and 5 of
docs/third-model-plan.md). Needs numpy."""
import csv
from pathlib import Path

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


def layout_of(path):
    """the layout (AIW file) a full-rate log was driven on, from its first line."""
    first = open(path, encoding="utf-8", errors="replace").readline()
    return first.split("layout ", 1)[1].split(" car ", 1)[0].strip()


def rooms(aiw, x, z, structures=True, gap=0.3):
    """the space from each path point (game x, z) to the left and the right boundary line of the track, metres (positive inside): the
    corridor the controller may use. Boundary lines as the judge builds them (gtr2_driving/limits.py: waypoint plus or minus its width).
    With `structures` the space also ends `gap` metres short of any kerb block, bollard or wall of the track's own collision meshes that
    stands inside the road width (gtr2_driving/usable.py, the widths the designed driver's line optimiser keeps to)."""
    import limits
    import trackmap
    track = trackmap.Track(aiw)
    chain = track.main
    bounds = limits.Boundaries(chain)
    ul = ur = None
    if structures:
        import usable
        aiw_path = Path(aiw)
        trk = next((q for q in aiw_path.parent.iterdir() if q.suffix.lower() == ".trk" and q.stem.lower() == aiw_path.stem.lower()), None)
        if trk is not None:
            ul, ur = usable.usable_widths(track, trk, aiw_path.stem, gap=gap, log=lambda m: print(m, flush=True))
    wx = np.array([w.x for w in chain])
    wz = np.array([w.z for w in chain])
    left, right = np.empty(len(x)), np.empty(len(x))
    for i in range(len(x)):
        k = int(np.argmin((wx - x[i]) ** 2 + (wz - z[i]) ** 2))
        a, b = bounds.beyond(k, float(x[i]), float(z[i]))
        left[i], right[i] = -a, -b
        if ul is not None:
            w = chain[k]
            lat = (x[i] - w.x) * -w.hz + (z[i] - w.z) * w.hx          # how far the point is left of the waypoint's centre line
            if ul[k] < w.left - 0.05:
                left[i] = min(left[i], ul[k] - usable.SIDE_MARGIN - lat)
            if ur[k] < w.right - 0.05:
                right[i] = min(right[i], ur[k] - usable.SIDE_MARGIN + lat)
    return left, right


def apply_edges(file, s, room_l, room_r, smear=2, floor=0.5, bin_m=5.0):
    """the room to the left and right (`room_l`, `room_r`, at path distance `s`) cut at the grass edges `gtr2-road-edges.py` learned from the wheels' own surfaces
    (learned/<layout>.road_edges.npz): where a wheel first stood on grass with the car's centre `e` m from the path, the centre has at most `e` m there (not below `floor`),
    for `smear` bins (5 m each) either side of the contact. No file or no contact: the room as it was. -> new (room_l, room_r)."""
    if not Path(file).exists():
        return room_l, room_r
    e = np.load(file)
    out = []
    for room, name in ((room_l, "edge_l"), (room_r, "edge_r")):
        edge = e[name].copy()
        near = edge.copy()
        for k in range(1, smear + 1):
            near[k:] = np.minimum(near[k:], edge[:-k])
            near[:-k] = np.minimum(near[:-k], edge[k:])
        b = np.minimum((np.asarray(s) // bin_m).astype(int), len(near) - 1)
        lim = np.maximum(near[b], floor)
        out.append(np.where(near[b] < 99.0, np.minimum(room, lim), room))
    return out[0], out[1]


def save_path(file, s, x, z, kappa, v, room_l=None, room_r=None):
    """the path of a lap, its planned speeds and the room to the track limits for the shadow worker (horizon/shadow_worker.py)."""
    extra = {} if room_l is None else {"room_l": room_l, "room_r": room_r}
    np.savez(file, s=s, x=x, z=z, kappa=kappa, v=v, **extra)
