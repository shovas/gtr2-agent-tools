r"""Surface map of a track from the game's own files (plan G card 2b; plan C section 4.2; runtime source per plan G gap G12).

Every collision mesh of the track is read with its materials (`gmt.materials`: a mesh record is one material's sub-mesh). Near-flat triangles are
rasterised into a grid (cell `RES` m) of surface classes; where layers overlap the more drivable class wins (road > kerb > sand > grass), so a
grass edge drawn over the road does not hide it. Logged ground names are not read here: earlier events' logs only validate the map (user,
2026-12-09; `validate()` below).

    sm = SurfaceMap(trk_path)                 # seconds; numpy
    sm.cls_at(x, z) -> class code              # ROAD, KERB, SAND, GRASS, OTHER, UNKNOWN (no mesh there)
    paved = sm.paved_extent(chain)             # per waypoint: how far the drivable surface reaches on each side of the centre (m)
    classify(material) -> class code
Sides: "left" is the direction (-hz, hx) from a waypoint, the side of `Waypoint.left` and of `limits.Boundaries.L`.
"""
import math
import re

import numpy as np

from . import _HERE  # noqa: F401
import garage  # noqa: E402
import gmt  # noqa: E402

UNKNOWN, OTHER, GRASS, SAND, KERB, ROAD = 0, 1, 2, 3, 4, 5
NAMES = {UNKNOWN: "unknown", OTHER: "other", GRASS: "grass", SAND: "sand", KERB: "kerb", ROAD: "road"}
DRIVABLE = (ROAD, KERB)
RES = 0.25
STEEP_NY = 0.6          # faces steeper than this (|normal y| below) are walls, not ground


def classify(material):
    m = material.upper()
    if m.startswith("RMBL") or "KERB" in m or "CURB" in m:
        return KERB
    if "GRASS" in m or m.startswith(("GRAS", "FLDGR", "GREEN")) or "TERRA" in m:
        return GRASS
    if m.startswith(("SAND", "GRAVEL", "GRVL")):
        return SAND
    if re.match(r"^(B\dROAD|LGROAD|ROAD|CEMENT|CONC|DRAIN|ASPHALT|TARMAC)", m):
        return ROAD
    return OTHER


def log_class(name):
    """Class of a logged ground name (`?ROAD;CONC`, `BRICK;RMBL;RMBB`, `GRAS;LOGO;FLDGR`, `DRAIN`), for validation."""
    s = name.lstrip("?").upper()
    if "GRAS" in s or "FLDGR" in s:
        return GRASS
    if "RMBL" in s or "BRICK" in s:
        return KERB
    if "SAND" in s or "GRVL" in s or "GRAVEL" in s:
        return SAND
    if "ROAD" in s or "CONC" in s or "DRAIN" in s:
        return ROAD
    return OTHER


class SurfaceMap:
    def __init__(self, trk, res=RES, log=None):
        self.res = res
        arcs = [garage._mas(p) for p in garage.archives(trk)]
        tris, classes, skipped = [], [], []
        for inst, mesh in garage.collision_meshes(trk):
            key = mesh.upper()
            data = next((a.read(key) for a in arcs if key in a.entries), None)
            if data is None:
                continue
            try:
                meshes = gmt.parse(data)
                mats = gmt.materials(data)
            except gmt.GmtError as e:
                skipped.append("%s (%s)" % (inst, e))
                continue
            for m, mat in zip(meshes, mats):
                c = classify(mat)
                if c == OTHER:
                    continue
                v = np.array(m["vertices"], dtype=float)
                t = np.array(m["triangles"], dtype=int)
                if not len(t):
                    continue
                p0, p1, p2 = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
                nrm = np.cross(p1 - p0, p2 - p0)
                ny = np.abs(nrm[:, 1]) / np.maximum(np.linalg.norm(nrm, axis=1), 1e-12)
                keep = ny >= STEEP_NY
                for a_, b_, c_ in zip(p0[keep], p1[keep], p2[keep]):
                    tris.append((a_[0], a_[2], b_[0], b_[2], c_[0], c_[2]))
                    classes.append(c)
        self.skipped = skipped
        if log and skipped:
            log("surface map: skipped %d meshes: %s" % (len(skipped), "; ".join(skipped[:5])))
        T = np.array(tris, dtype=float)
        C = np.array(classes, dtype=np.uint8)
        xs, zs = T[:, 0::2], T[:, 1::2]
        self.x0, self.z0 = xs.min() - 1.0, zs.min() - 1.0
        nx = int((xs.max() + 1.0 - self.x0) / res) + 1
        nz = int((zs.max() + 1.0 - self.z0) / res) + 1
        grid = np.zeros((nx, nz), dtype=np.uint8)
        order = np.argsort(C, kind="stable")          # paint the most drivable last: it wins where layers overlap
        for k in order:
            x1, z1, x2, z2, x3, z3 = T[k]
            i0 = max(int((min(x1, x2, x3) - self.x0) / res), 0)
            i1 = min(int((max(x1, x2, x3) - self.x0) / res) + 1, nx - 1)
            j0 = max(int((min(z1, z2, z3) - self.z0) / res), 0)
            j1 = min(int((max(z1, z2, z3) - self.z0) / res) + 1, nz - 1)
            if i1 < i0 or j1 < j0:
                continue
            gx = self.x0 + (np.arange(i0, i1 + 1) + 0.5) * res
            gz = self.z0 + (np.arange(j0, j1 + 1) + 0.5) * res
            X, Z = np.meshgrid(gx, gz, indexing="ij")
            d = (z2 - z3) * (x1 - x3) + (x3 - x2) * (z1 - z3)
            if abs(d) < 1e-12:
                continue
            a = ((z2 - z3) * (X - x3) + (x3 - x2) * (Z - z3)) / d
            b = ((z3 - z1) * (X - x3) + (x1 - x3) * (Z - z3)) / d
            inside = (a >= -1e-9) & (b >= -1e-9) & (a + b <= 1 + 1e-9)
            sub = grid[i0:i1 + 1, j0:j1 + 1]
            sub[inside] = np.maximum(sub[inside], C[k])
        self.grid = grid
        self.triangles = len(T)

    def cls_at(self, x, z):
        i, j = int((x - self.x0) / self.res), int((z - self.z0) / self.res)
        if 0 <= i < self.grid.shape[0] and 0 <= j < self.grid.shape[1]:
            return int(self.grid[i, j])
        return UNKNOWN

    def cls_many(self, x, z):
        i = ((np.asarray(x) - self.x0) / self.res).astype(int)
        j = ((np.asarray(z) - self.z0) / self.res).astype(int)
        ok = (i >= 0) & (i < self.grid.shape[0]) & (j >= 0) & (j < self.grid.shape[1])
        out = np.zeros(i.shape, dtype=np.uint8)
        out[ok] = self.grid[i[ok], j[ok]]
        return out

    def paved_extent(self, chain, reach=40.0, step=0.25, gap=0.5):
        """{"left", "right", "kerb_left", "kerb_right"} per waypoint: the distance from the centre to the last drivable cell before the first
        non-drivable run of at least `gap` m (so a painted line or a seam does not end the road); kerb_*: the distance where kerb starts
        on that side (None if none before the edge)."""
        d = np.arange(0.0, reach + step, step)
        need = max(1, int(round(gap / step)))
        out = {"left": [], "right": [], "kerb_left": [], "kerb_right": []}
        for w in chain:
            for side, sgn in (("left", 1.0), ("right", -1.0)):
                px = w.x + sgn * (-w.hz) * d
                pz = w.z + sgn * w.hx * d
                c = self.cls_many(px, pz)
                drv = np.isin(c, DRIVABLE)
                edge, run = 0.0, 0
                kerb = None
                for k in range(len(d)):
                    if drv[k]:
                        edge, run = d[k], 0
                        if kerb is None and c[k] == KERB:
                            kerb = d[k]
                    else:
                        run += 1
                        if run >= need and k > 0:
                            break
                out[side].append(edge)
                out["kerb_" + side].append(kerb)
        out["left"] = np.array(out["left"])
        out["right"] = np.array(out["right"])
        return out


def validate(sm, rows):
    """rows: iterable of (x, z, logged ground name). -> {(logged class, map class): count}: how the map agrees with where wheels were."""
    tab = {}
    for x, z, name in rows:
        key = (log_class(name), sm.cls_at(x, z))
        tab[key] = tab.get(key, 0) + 1
    return tab
