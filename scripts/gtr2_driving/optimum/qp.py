r"""Box-constrained convex QP with a periodic banded Hessian, for the minimum-curvature path update (plan C section 4.3, plan G card 2a).

    minimise 0.5 x'Hx + g'x  subject to  lo <= x <= hi,   H symmetric positive definite, periodic band of half-width p

Band storage: `band[d, i] = H[i, (i + d) mod N]` for d = 0..p (d = 0 is the diagonal). The x-update of ADMM solves (H + rho I) x = r with a
banded Cholesky of the non-periodic part and a Woodbury correction for the wrap-around corners (rank 2p), cached per rho.

API
    solve_box(band, g, lo, hi, rho=None, tol=1e-6, max_iter=4000, use_numba=True) -> (x, info)
    min_curvature(kappa_ref, w, lo, hi, ds, eps=1e-6, use_numba=True) -> (n, info)
        offsets n (positive to the LEFT of travel; kappa positive for LEFT turns) that minimise sum w (kappa_ref + kappa_ref^2 n + n'')^2
        + eps sum n^2, with n'' the periodic second difference over ds. eps keeps H positive definite on straights.
    dense(band) -> the full matrix (tests and the reference solver)
Numba compiles the inner loops (`use_numba=True`, default); the plain numpy path is the reference and is printed by `backend()`.
"""
import numpy as np

from . import _HERE  # noqa: F401  (puts scripts/gtr2_driving on sys.path)

try:
    import numba_import
    numba = numba_import.import_numba()
    NUMBA = True
except Exception:
    numba = None
    NUMBA = False


def backend(use_numba=True):
    return "numba" if (use_numba and NUMBA) else "plain numpy (numba %s)" % ("off" if NUMBA else "unavailable")


# ---------------------------------------------------------------- banded Cholesky of the non-periodic part (plain reference)
def _chol_band_py(band, rho):
    """L as lower band: L[d, i] = L(i, i - d), of the non-periodic matrix B + rho I (entries with i - d < 0 dropped)."""
    p, n = band.shape[0] - 1, band.shape[1]
    L = np.zeros((p + 1, n))
    for i in range(n):
        for d in range(p, 0, -1):
            j = i - d
            if j < 0:
                continue
            s = band[d, j]          # H[j, j + d] = H[i, j]
            for k in range(1, p + 1):
                # sum over m < j of L(i, m) L(j, m): m = i - (d + k) = j - k
                if d + k <= p and j - k >= 0:
                    s -= L[d + k, i] * L[k, j]
            L[d, i] = s / L[0, j]
        s = band[0, i] + rho
        for d in range(1, p + 1):
            if i - d >= 0:
                s -= L[d, i] * L[d, i]
        if s <= 0:
            raise ValueError("matrix not positive definite")
        L[0, i] = np.sqrt(s)
    return L


def _solve_band_py(L, r):
    p, n = L.shape[0] - 1, L.shape[1]
    y = r.copy()
    for i in range(n):
        s = y[i]
        for d in range(1, p + 1):
            if i - d >= 0:
                s -= L[d, i] * y[i - d]
        y[i] = s / L[0, i]
    for i in range(n - 1, -1, -1):
        s = y[i]
        for d in range(1, p + 1):
            if i + d < n:
                s -= L[d, i + d] * y[i + d]
        y[i] = s / L[0, i]
    return y


if NUMBA:
    _chol_band = numba.njit(cache=True)(_chol_band_py)
    _solve_band = numba.njit(cache=True)(_solve_band_py)
else:
    _chol_band, _solve_band = _chol_band_py, _solve_band_py


def dense(band):
    p, n = band.shape[0] - 1, band.shape[1]
    H = np.zeros((n, n))
    for d in range(p + 1):
        for i in range(n):
            j = (i + d) % n
            H[i, j] += band[d, i] if d == 0 else 0.0
            if d:
                H[i, j] += band[d, i]
                H[j, i] += band[d, i]
    return H


class _Factor:
    """(H + rho I)^-1 for a periodic band H: banded Cholesky of the non-periodic part plus a Woodbury correction for the corners."""

    def __init__(self, band, rho, use_numba=True):
        p, n = band.shape[0] - 1, band.shape[1]
        self.nb = use_numba and NUMBA
        chol, self.solve_b = (_chol_band, _solve_band) if self.nb else (_chol_band_py, _solve_band_py)
        self.L = chol(np.ascontiguousarray(band, dtype=float), float(rho))
        # corner entries: H[i, (i + d) mod n] with i + d >= n
        idx = sorted(set(list(range(p)) + list(range(n - p, n))))
        self.idx = np.array(idx)
        pos = {v: k for k, v in enumerate(idx)}
        M = np.zeros((len(idx), len(idx)))
        for d in range(1, p + 1):
            for i in range(n - d, n):
                j = (i + d) % n
                M[pos[i], pos[j]] += band[d, i]
                M[pos[j], pos[i]] += band[d, i]
        self.M = M
        if np.any(M):
            Z = np.empty((n, len(idx)))
            for k, v in enumerate(idx):
                e = np.zeros(n)
                e[v] = 1.0
                Z[:, k] = self.solve_b(self.L, e)
            self.Z = Z
            self.K = np.eye(len(idx)) + M @ Z[self.idx, :]
        else:
            self.Z = None

    def solve(self, r):
        y = self.solve_b(self.L, np.ascontiguousarray(r, dtype=float))
        if self.Z is None:
            return y
        c = np.linalg.solve(self.K, self.M @ y[self.idx])
        return y - self.Z @ c


def _matvec(band, x):
    p = band.shape[0] - 1
    out = band[0] * x
    for d in range(1, p + 1):
        out += band[d] * np.roll(x, -d)               # H[i, i + d] x[i + d]
        out += np.roll(band[d] * x, d)                # H[i, i - d] x[i - d] = band[d, i - d] x[i - d]
    return out


def solve_box(band, g, lo, hi, rho=None, tol=1e-6, max_iter=4000, use_numba=True):
    """ADMM (x = z split, z boxed). Returns (x, info) with x inside the box; info: iterations, residuals, rho, converged, backend."""
    band = np.asarray(band, dtype=float)
    g, lo, hi = (np.asarray(v, dtype=float) for v in (g, lo, hi))
    if np.any(lo > hi):
        raise ValueError("empty box")
    if rho is None:
        rho = max(1e-9, float(np.median(np.abs(band[0]))))
    fac = _Factor(band, rho, use_numba)
    z = np.clip(np.zeros_like(g), lo, hi)
    u = np.zeros_like(g)
    it, rp, rd, conv = 0, np.inf, np.inf, False
    for it in range(1, max_iter + 1):
        x = fac.solve(-g + rho * (z - u))
        z_old = z
        z = np.clip(x + u, lo, hi)
        u = u + x - z
        rp = float(np.max(np.abs(x - z)))
        rd = float(rho * np.max(np.abs(z - z_old)))
        if rp < tol and rd < tol:
            conv = True
            break
        if it % 25 == 0 and (rp > 10 * rd or rd > 10 * rp):
            f = 2.0 if rp > 10 * rd else 0.5
            try:                                   # the non-periodic part plus rho must stay positive definite; else keep rho
                fac, rho, u = _Factor(band, rho * f, use_numba), rho * f, u / f
            except ValueError:
                pass
    return z, {"iterations": it, "primal": rp, "dual": rd, "rho": rho, "converged": conv, "backend": backend(use_numba)}


def dense_box(H, g, lo, hi, max_iter=10000):
    """Reference: a primal active-set method on the dense problem (finite, exact up to round-off). For tests on small N."""
    n = len(g)
    x = np.clip(np.zeros(n), lo, hi)
    at = {}                                            # index -> "l" or "u" (working set)
    for i in range(n):
        if x[i] == lo[i]:
            at[i] = "l"
        elif x[i] == hi[i]:
            at[i] = "u"
    for _ in range(max_iter):
        grad = H @ x + g
        free = np.array([i for i in range(n) if i not in at], dtype=int)
        p = np.zeros(n)
        if len(free):
            p[free] = np.linalg.solve(H[np.ix_(free, free)], -grad[free])
        if np.max(np.abs(p)) < 1e-12:
            worst, wi = 0.0, None
            for i, side in at.items():
                v = grad[i] if side == "l" else -grad[i]        # must be >= 0 at an optimum
                if v < worst:
                    worst, wi = v, i
            if wi is None:
                return x
            del at[wi]
            continue
        alpha, block = 1.0, None
        for i in free:
            if p[i] < 0 and x[i] + p[i] < lo[i]:
                a = (lo[i] - x[i]) / p[i]
                if a < alpha:
                    alpha, block = a, (i, "l")
            elif p[i] > 0 and x[i] + p[i] > hi[i]:
                a = (hi[i] - x[i]) / p[i]
                if a < alpha:
                    alpha, block = a, (i, "u")
        x = x + alpha * p
        if block:
            i, side = block
            x[i] = lo[i] if side == "l" else hi[i]
            at[i] = side
    raise RuntimeError("active set did not finish")


def curvature_band(kappa_ref, w, ds, eps=1e-6):
    """(band, g) of sum w (kappa_ref + A n)^2 + eps n^2 with A n = kappa_ref^2 n + (n[i-1] - 2 n[i] + n[i+1]) / ds^2 (periodic).

    The objective is 0.5 n'Hn + g'n + const with H = 2 (A'WA + eps I), g = 2 A'W kappa_ref."""
    k = np.asarray(kappa_ref, dtype=float)
    w = np.asarray(w, dtype=float)
    n = len(k)
    c = 1.0 / (ds * ds)
    # A as a periodic band of half-width 1 (not symmetric in general: diagonal a0, off-diagonals c)
    a0 = k * k - 2.0 * c
    # H = 2 A'WA: entries H[i, i + d] = 2 sum_m A[m, i] w[m] A[m, i + d], A[m, j] nonzero for j in m-1..m+1
    band = np.zeros((3, n))

    # vectorised: rows m contribute to pairs (i, j) among m-1, m, m+1
    for d in range(3):
        acc = np.zeros(n)
        for off in (-1, 0, 1):                         # i = m + off
            for off2 in (-1, 0, 1):                    # j = m + off2, need off2 - off = d
                if off2 - off != d:
                    continue
                m = np.arange(n)
                i = (m + off) % n
                a_mi = np.where(off == 0, a0[m], c)
                a_mj = np.where(off2 == 0, a0[m], c)
                np.add.at(acc, i, a_mi * w[m] * a_mj)
        band[d] = 2.0 * acc
    band[0] += 2.0 * eps
    # g = 2 A' W kappa_ref: g[i] = 2 sum_m A[m, i] w[m] k[m]
    wk = w * k
    g = 2.0 * (a0 * wk + c * np.roll(wk, 1) + c * np.roll(wk, -1))
    return band, g


def min_curvature(kappa_ref, w, lo, hi, ds, eps=1e-6, use_numba=True, tol=1e-7, max_iter=20000):
    band, g = curvature_band(kappa_ref, w, ds, eps)
    return solve_box(band, g, lo, hi, tol=tol, max_iter=max_iter, use_numba=use_numba)


def objective(band, g, x):
    return 0.5 * float(x @ _matvec(band, x)) + float(g @ x)


def solve_box_diff(band, g, lo, hi, dlo, dhi, rho=None, tol=1e-6, max_iter=20000, use_numba=True):
    """As solve_box, plus dlo <= x[i+1] - x[i] <= dhi (periodic): the slope limit as a hard constraint. ADMM on A = [I; D]; the x-update matrix
    H + rho (I + D'D) is again a periodic band (D'D: 2 on the diagonal, -1 beside it). Returns (x, info); x is feasible for the box, and the
    differences of x are within the limits up to the primal residual."""
    band = np.asarray(band, dtype=float)
    g, lo, hi, dlo, dhi = (np.broadcast_to(np.asarray(v, dtype=float), (band.shape[1],)).copy() for v in (g, lo, hi, dlo, dhi))
    if rho is None:
        rho = max(1e-9, float(np.median(np.abs(band[0]))))

    def factor(r):
        bb = band.copy()
        bb[0] += r * 3.0
        bb[1] -= r
        return _Factor(bb, 0.0, use_numba)

    def D(x):
        return np.roll(x, -1) - x

    def Dt(v):
        return np.roll(v, 1) - v

    fac = factor(rho)
    n = len(g)
    z1, z2 = np.clip(np.zeros(n), lo, hi), np.clip(np.zeros(n), dlo, dhi)
    u1, u2 = np.zeros(n), np.zeros(n)
    it, rp, rd, conv = 0, np.inf, np.inf, False
    x = z1
    for it in range(1, max_iter + 1):
        x = fac.solve(-g + rho * ((z1 - u1) + Dt(z2 - u2)))
        dx = D(x)
        z1o, z2o = z1, z2
        z1, z2 = np.clip(x + u1, lo, hi), np.clip(dx + u2, dlo, dhi)
        u1, u2 = u1 + x - z1, u2 + dx - z2
        rp = float(max(np.max(np.abs(x - z1)), np.max(np.abs(dx - z2))))
        rd = float(rho * max(np.max(np.abs(z1 - z1o)), np.max(np.abs(Dt(z2 - z2o)))))
        if rp < tol and rd < tol:
            conv = True
            break
        if it % 25 == 0 and (rp > 10 * rd or rd > 10 * rp):
            f = 2.0 if rp > 10 * rd else 0.5
            rho, u1, u2 = rho * f, u1 / f, u2 / f
            fac = factor(rho)
    return np.clip(x, lo, hi), {"iterations": it, "primal": rp, "dual": rd, "rho": rho, "converged": conv, "backend": backend(use_numba)}


def solve_box_lin(band, g, lo, hi, C, clo, chi, rho=None, tol=1e-6, max_iter=20000, use_numba=True):
    """As solve_box, plus clo <= C x <= chi for a periodic banded operator C given as {offset k: coefficient array c_k}, (C x)_i =
    sum_k c_k[i] x[(i + k) mod n] (the curvature-rate limit of insight I2). ADMM on A = [I; C]; H + rho (I + C'C) is again a periodic band."""
    band = np.asarray(band, dtype=float)
    n = band.shape[1]
    g, lo, hi, clo, chi = (np.broadcast_to(np.asarray(v, dtype=float), (n,)).copy() for v in (g, lo, hi, clo, chi))
    C = {int(k): np.broadcast_to(np.asarray(c, dtype=float), (n,)) for k, c in C.items()}
    span = max(C) - min(C)
    # C'C as a periodic band: (C'C)[a, b] = sum_i C[i, a] C[i, b], C[i, (i + k) mod n] = c_k[i]
    ctc = np.zeros((span + 1, n))
    for k1, c1 in C.items():
        for k2, c2 in C.items():
            d = k2 - k1
            if d < 0:
                continue
            a = (np.arange(n) + k1) % n
            np.add.at(ctc[d], a, c1 * c2)
    p = max(band.shape[0] - 1, span)

    def factor(r):
        bb = np.zeros((p + 1, n))
        bb[:band.shape[0]] += band
        bb[0] += r
        bb[:span + 1] += r * ctc
        return _Factor(bb, 0.0, use_numba)

    def Cx(x):
        return sum(c * np.roll(x, -k) for k, c in C.items())

    def Ct(y):
        return sum(np.roll(c * y, k) for k, c in C.items())

    if rho is None:
        rho = max(1e-9, float(np.median(np.abs(band[0]))))
    fac = factor(rho)
    z1, z2 = np.clip(np.zeros(n), lo, hi), np.clip(np.zeros(n), clo, chi)
    u1, u2 = np.zeros(n), np.zeros(n)
    it, rp, rd, conv = 0, np.inf, np.inf, False
    x = z1
    for it in range(1, max_iter + 1):
        x = fac.solve(-g + rho * ((z1 - u1) + Ct(z2 - u2)))
        cx = Cx(x)
        z1o, z2o = z1, z2
        z1, z2 = np.clip(x + u1, lo, hi), np.clip(cx + u2, clo, chi)
        u1, u2 = u1 + x - z1, u2 + cx - z2
        rp = float(max(np.max(np.abs(x - z1)), np.max(np.abs(cx - z2))))
        rd = float(rho * max(np.max(np.abs(z1 - z1o)), np.max(np.abs(Ct(z2 - z2o)))))
        if rp < tol and rd < tol:
            conv = True
            break
        if it % 25 == 0 and (rp > 10 * rd or rd > 10 * rp):
            f = 2.0 if rp > 10 * rd else 0.5
            rho, u1, u2 = rho * f, u1 / f, u2 / f
            fac = factor(rho)
    return np.clip(x, lo, hi), {"iterations": it, "primal": rp, "dual": rd, "rho": rho, "converged": conv, "backend": backend(use_numba)}
