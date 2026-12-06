r"""Step 9 of docs/third-model-plan.md, offline: where the paved road ends, learned from the wheels' own surfaces. The track's boundary lines (the judge's)
and its collision meshes say nothing about grass lying inside the boundary line, and the horizon controller drove its left wheels onto grass 3 m from the path at
1067 m (lost the grip of two wheels, the car slid): this tool reads the full-rate logs (`full_*.csv`, per-wheel surface strings), and for every 5 m of the path takes
the smallest sideways distance of the car's centre at which a left (right) wheel was on grass. That distance is a limit for the centre of the car: the edge of the
road is no further out than the wheel that stood on grass. Bins with no grass contact keep no limit (99 m). `horizon.lappath.apply_edges` puts the limit into
the controller's corridor. Only where a lap has been, so it knows the places the cars strayed to, not the whole road.

Modes (docs/execution-modes.md): quick (the 10-lap controller log), normal (every full log of 2026-12-06 over 1 MB), full (the same; reserved).
Writes learned/<layout>.road_edges.npz (git-ignored). Needs numpy.

Usage:  scripts\.venv\Scripts\python.exe -I scripts\gtr2-road-edges.py [--mode quick|normal|full]
"""
import argparse
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "gtr2_driving"))
from horizon.lappath import read_full  # noqa: E402

BIN = 5.0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", choices=("quick", "normal", "full"), default="normal")
    ap.add_argument("--path", default=str(HERE / "gtr2_driving" / "learned" / "4imol_gt_maserati_mc12.horizon_path.npz"))
    ap.add_argument("--out", default=str(HERE / "gtr2_driving" / "learned" / "4imol_gt_maserati_mc12.road_edges.npz"))
    ap.add_argument("--logs", nargs="+")
    args = ap.parse_args()
    runs = HERE / "gtr2_ui" / "runs"
    if args.logs:
        logs = [runs / n for n in args.logs]
    elif args.mode == "quick":
        logs = [runs / "full_20261206_074941.csv"] if (runs / "full_20261206_074941.csv").exists() else sorted(runs.glob("full_20261206_*.csv"))[-1:]
    else:
        logs = [p for p in sorted(runs.glob("full_20261206_*.csv")) if p.stat().st_size > 1_000_000]
    P = np.load(args.path)
    ps, px, pz = P["s"], P["x"], P["z"]
    dx, dz = np.gradient(px), np.gradient(pz)
    nx, nz = dz, -dx
    nn = np.hypot(nx, nz)
    nx, nz = nx / nn, nz / nn
    nbin = int(np.ceil(ps[-1] / BIN)) + 1
    edge_l, edge_r = np.full(nbin, 99.0), np.full(nbin, 99.0)
    cnt_l, cnt_r = np.zeros(nbin, int), np.zeros(nbin, int)
    import csv
    for path in logs:
        rows = [r for r in csv.DictReader(l for l in open(path, encoding="utf-8", errors="replace") if not l.startswith("#"))]
        n, last_grass = 0, -1e9
        for r in rows:
            if int(float(r["lap"])) < 1:
                continue
            lg = r["surface_lf"].startswith("?GRAS") or r["surface_lr"].startswith("?GRAS")
            rg = r["surface_rf"].startswith("?GRAS") or r["surface_rr"].startswith("?GRAS")
            tt = float(r["t"])
            first = tt - last_grass > 0.5          # the first contact of an excursion: what comes after is a car already out of control
            if lg or rg:
                last_grass = tt
            if not ((lg or rg) and first):
                continue
            x, z = float(r["x"]), float(r["z"])
            k = int(np.argmin((px - x) ** 2 + (pz - z) ** 2))
            off = (x - px[k]) * nx[k] + (z - pz[k]) * nz[k]
            b = int(ps[k] // BIN)
            if lg and off < 0:
                edge_l[b] = min(edge_l[b], -off)
                cnt_l[b] += 1
                n += 1
            if rg and off > 0:
                edge_r[b] = min(edge_r[b], off)
                cnt_r[b] += 1
                n += 1
        print("%-28s %6d rows, %5d grass contacts used" % (path.name, len(rows), n))
    np.savez(args.out, s=np.arange(nbin) * BIN, edge_l=edge_l, edge_r=edge_r, cnt_l=cnt_l, cnt_r=cnt_r)
    print("%d bins of %.0f m: left grass limit in %d, right in %d; written %s" % (nbin, BIN, int((edge_l < 99).sum()), int((edge_r < 99).sum()), Path(args.out).name))
    for name, e in (("left", edge_l), ("right", edge_r)):
        idx = np.nonzero(e < 99)[0]
        if len(idx):
            print("  %s limits (m from the path, at lap distance):  %s" % (name, "  ".join("%d:%.1f" % (i * BIN, e[i]) for i in idx[:40])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
