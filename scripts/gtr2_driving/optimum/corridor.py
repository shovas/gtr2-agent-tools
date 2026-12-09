r"""Corridor: how far the car's centre may move from the centre line on each side (plan G card 2c; plan C section 4.2; insight I1).

    left(k)  = min(boundary_left(k) + O, paved_left(k) - h_side) - m(k)        (the same on the right)
O = 1.015 m legal overhang (all four tyres beyond the line is off; the overhang is a SAFETY BUFFER, not a target: the solver's cost never rewards
it, I1), h_side = 0.82 m half the car's width (no tyre beyond the drivable edge: road or kerb), m(k) the margin: 1.0 m before any measurement
in this event, later max(m_min, k sigma_e) per 20 m segment (G12: learnt inside the event only).

    cor = Corridor(chain, surface_map)                  # chain = trackmap.Track(aiw).main, before any waypoint is moved
    cor.left, cor.right                                 # arrays: allowed centre offset, metres, positive values (left = (-hz, hx) side)
    cor.set_margin(m)                                   # scalar or per-waypoint array
    cor.check(xs, zs, hx, hz, wheels) -> [k, ...]       # exact check: waypoints where all four tyres are beyond the same line
    cor.width_report(step=100) -> [(metres, usable width, boundary width, paved width), ...]
"""
import numpy as np

from . import _HERE  # noqa: F401
import limits  # noqa: E402

OVERHANG = 1.015
H_SIDE = 0.82
MARGIN0 = 1.0
M_MIN, K_SIGMA = 0.3, 2.5


class Corridor:
    def __init__(self, chain, surface_map, overhang=OVERHANG, h_side=H_SIDE, margin=MARGIN0):
        self.chain = chain
        self.n = len(chain)
        self.b_left = np.array([w.left for w in chain], dtype=float)
        self.b_right = np.array([w.right for w in chain], dtype=float)
        pav = surface_map.paved_extent(chain, reach=float(max(self.b_left.max(), self.b_right.max()) + 5.0))
        self.p_left, self.p_right = pav["left"], pav["right"]
        self.kerb_left, self.kerb_right = pav["kerb_left"], pav["kerb_right"]
        self.raw_left = np.minimum(self.b_left + overhang, self.p_left - h_side)
        self.raw_right = np.minimum(self.b_right + overhang, self.p_right - h_side)
        self.dist = np.array([w.dist for w in chain], dtype=float)
        self.set_margin(margin)

    def set_margin(self, m):
        self.margin = np.broadcast_to(np.asarray(m, dtype=float), (self.n,)).copy()
        self.left = self.raw_left - self.margin
        self.right = self.raw_right - self.margin
        # never an empty corridor: where both sides cross, collapse to the midpoint of the raw corridor
        bad = self.left + self.right < 0
        mid = 0.5 * (self.raw_left[bad] - self.raw_right[bad])
        self.left[bad], self.right[bad] = mid, -mid
        return self

    @staticmethod
    def margin_from_errors(sigma, k=K_SIGMA, m_min=M_MIN):
        return np.maximum(m_min, k * np.asarray(sigma, dtype=float))

    def bounds(self):
        """(lo, hi) for qp.min_curvature, n positive to the left."""
        return -self.right, self.left

    def check(self, xs, zs, hx, hz, wheels=None, bounds=None):
        """Waypoint indices where all four tyres are wholly beyond the same boundary line (the judge's rule)."""
        wheels = wheels or limits.default_wheels()
        bounds = bounds or limits.Boundaries(self.chain)
        out = []
        for k in range(len(xs)):
            flags, _ = limits.wheels_beyond(bounds, k % self.n, xs[k], zs[k], hx[k], hz[k], wheels)
            if limits.all_four_beyond(flags):
                out.append(k)
        return out

    def width_report(self, step=100.0):
        rows = []
        for s0 in np.arange(0.0, self.dist.max() + 1e-9, step):
            sel = (self.dist >= s0) & (self.dist < s0 + step)
            if not sel.any():
                continue
            rows.append((s0, float(np.min(self.left[sel] + self.right[sel])), float(np.min(self.b_left[sel] + self.b_right[sel])),
                         float(np.min(self.p_left[sel] + self.p_right[sel]))))
        return rows
