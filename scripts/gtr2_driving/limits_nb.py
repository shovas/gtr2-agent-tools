r"""The compiled track-limit test: the same arithmetic as `limits.Boundaries._signed` and `limits.wheels_beyond`, compiled with numba. The plain Python
version in limits.py is the reference and the fallback; this file must give the same numbers (checked by `scripts/test_limits.py`). numba adds: a JIT
compiler for the loop that measures 16 tyre-footprint corners against 13 segments of each of two boundary lines, 416 point-to-segment distances per
call, which took about 1.8 ms in Python in the driver's 100 Hz loop (60 percent of the loop's work, measured with `--loop-profile`) and takes a few
microseconds compiled. It needs numpy and the x64 Microsoft Visual C++ runtime on Windows; without them `AVAILABLE` is False and limits.py keeps its Python path.
"""
import math

try:
    import numpy as np
    import numba_import      # scripts/gtr2_driving is on sys.path (limits.py puts it there)
    numba = numba_import.import_numba()
    AVAILABLE = True
except Exception:
    np = numba = None
    AVAILABLE = False

if AVAILABLE:
    @numba.njit(cache=True)
    def _signed(poly, i0, i1, x, z, n):
        """Signed distance from (x, z) to the polyline segments i0..i1 (indices modulo n): positive on the LEFT of the travel direction (limits.Boundaries._signed)."""
        best_d, best_s = 1e18, 0.0
        for i in range(i0, i1 + 1):
            ia, ib = i % n, (i + 1) % n
            ax, az = poly[ia, 0], poly[ia, 1]
            dx, dz = poly[ib, 0] - ax, poly[ib, 1] - az
            ll = dx * dx + dz * dz
            if ll < 1e-12:
                continue
            t = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / ll))
            d = math.hypot(x - (ax + t * dx), z - (az + t * dz))
            cross = dx * (z - az) - dz * (x - ax)
            if d < best_d - 1e-9 or (abs(d - best_d) <= 1e-9 and abs(cross) > abs(best_s)):
                best_d = d
                best_s = d if cross >= 0 else -d
        return best_s

    @numba.njit(cache=True)
    def wheels_beyond(L, R, n, k, x, z, fx, fz, w_fwd, w_left, w_width, patch, span, flags):
        """limits.wheels_beyond: flags[i] = 1 (beyond the left line), 2 (beyond the right line) or 0 for tyre i; returns the least margin."""
        lx, lz = -fz, fx
        margin = 99.0
        for w in range(w_fwd.shape[0]):
            cx, cz = x + w_fwd[w] * fx + w_left[w] * lx, z + w_fwd[w] * fz + w_left[w] * lz
            min_l, max_l, min_r, max_r = 1e18, -1e18, 1e18, -1e18
            for ia in range(2):
                a = patch / 2 if ia == 0 else -patch / 2
                for ib in range(2):
                    b = w_width[w] / 2 if ib == 0 else -w_width[w] / 2
                    px, pz = cx + a * fx + b * lx, cz + a * fz + b * lz
                    sl = _signed(L, k - span, k + span, px, pz, n)
                    sr = -_signed(R, k - span, k + span, px, pz, n)
                    min_l, max_l = min(min_l, sl), max(max_l, sl)
                    min_r, max_r = min(min_r, sr), max(max_r, sr)
            margin = min(margin, -max(max_l, max_r))
            flags[w] = 1 if min_l > 0 else (2 if min_r > 0 else 0)
        return margin
