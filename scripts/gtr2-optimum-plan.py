r"""Offline prediction for the `optimum` model (plan G card 2i): C0 calibration, the stage A path on the corridor, rules 1 and 2.

Usage:   scripts\.venv\Scripts\python.exe -I scripts\gtr2-optimum-plan.py [--mode quick|normal|full] [--logs N] [--margin 1.0]
Example: scripts\.venv\Scripts\python.exe -I scripts\gtr2-optimum-plan.py --mode quick
What it does (only reads; writes nothing unless --out is given):
  1. C0 (G1): splits the last N full logs of the control (`designed`, Imola, MC12) into training and held-out sessions; fits a grip scale
     lambda per 250 m section (plan C 4.4) of the car book's point mass on the training laps' own paths; predicts the held-out laps.
     Pass: held-out mean lap within 0.5 s and the median section error within 0.2 s on every slow section (driven 6 s or more).
     Earlier events' logs are used here OFFLINE only (G12): lambda is never a runtime input.
  2. The stage A path on the corridor (surface map from the track meshes, margin --margin), the I2 curvature-rate limit from the steering rate.
  3. Rule 1: predicted gain of the new path over the control, same model (lambda(s)), and at a uniform 0.85; at least 1.0 s.
     Rule 2: full-grip (lambda 1) prediction of the new path under 1:52.0.
  4. With --export DIR (default off; phase 3 uses gtr2_ui/runs/optimum, git-ignored, rebuilt per event): optimum_line.json (offsets per
     waypoint, for gtr2-drive-lap.py --line-corridor), optimum_path.npz (horizon's path format with room_l and room_r: the room to the
     corridor's raw edge, boundary plus overhang or paved edge minus half width, margin 0), and speed plans for --plan-file at 0.85 and 0.90:
     optimum_plan_085.json on the new path, control_plan_085.json on the control's own driven line (session 3.1).
Modes: quick uses 6 logs and 4 stage A iterations; normal 12 logs, 8 iterations; full 20 logs, 8 iterations. Prints its mode and time.
Needs numpy and numba (pinned); the game folder for the track and car files.
"""
import argparse
import glob
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
for p in (HERE, HERE / "gtr2_ui", HERE / "gtr2_driving"):
    sys.path.insert(0, str(p))
import diag  # noqa: E402
import trackmap  # noqa: E402
from gtr2_driving.optimum import carbook, corridor, surface, trajectory as T  # noqa: E402

SEC = 250.0
FMT = T.lap_seconds_str


def read_laps(path, layout="4Imol.AIW", car="maserati"):
    with open(path, encoding="utf-8", errors="replace") as f:
        head = f.readline()
        if layout not in head or car not in head:
            return []
        rows = []
        for line in f:
            if line[0] in "#t":
                continue
            p = line.split(",")
            try:
                rows.append((float(p[0]), int(float(p[2])), float(p[3]), float(p[5]), float(p[4])))
            except (ValueError, IndexError):
                pass
    if not rows:
        return []
    a = np.array(rows)
    out = []
    for lap in np.unique(a[:, 1])[1:-1]:
        s, nxt = a[a[:, 1] == lap], a[a[:, 1] == lap + 1]
        if len(s) < 500 or not len(nxt) or lap < 2:
            continue
        t = nxt[0, 0] - s[0, 0]
        if 110 < t < 125:
            d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(s[:, 2:4], axis=0).T))])
            q = np.arange(0, d[-1], 5.0)
            tl = s[:, 0] - s[0, 0]
            out.append({"t": t, "q": q, "pts": np.c_[np.interp(q, d, s[:, 2]), np.interp(q, d, s[:, 3])], "el": np.interp(q, d, s[:, 4]),
                        "secs": np.array([np.interp((j + 1) * SEC, d, tl) - np.interp(j * SEC, d, tl) for j in range(int(d[-1] // SEC))])})
    return out


def predict(book, pts, el, q, lam):
    scale = lam[np.minimum((q // SEC).astype(int), len(lam) - 1)] if np.ndim(lam) else lam
    tp, v, ds = T.BookPhysics(book, scale, elevation=el).lap_time(pts, with_profile=True)
    tt = np.concatenate([[0], np.cumsum(ds / np.maximum(0.5 * (v + np.roll(v, -1)), 1.0))])
    qq = np.concatenate([q, [q[-1] + ds[-1]]])
    return tp, tt, qq, v


def sections(tt, qq, nsec):
    return np.array([np.interp((j + 1) * SEC, qq, tt) - np.interp(j * SEC, qq, tt) for j in range(nsec)])


def c0(book, files, log):
    sessions = [s for s in (read_laps(f) for f in files) if len(s) >= 3]
    if len(sessions) < 2:
        raise SystemExit("C0 needs at least two control sessions with three flying laps each; found %d" % len(sessions))
    half = len(sessions) // 2
    train = [lap for s in sessions[:half] for lap in s]
    test = [lap for s in sessions[half:] for lap in s]
    nsec = min(len(lap["secs"]) for lap in train + test)
    lam = np.full(nsec + 1, 0.75)
    for it in range(10):
        ratio = np.zeros(nsec)
        sub = train[::2] or train
        for L in sub:
            tp, tt, qq, _ = predict(book, L["pts"], L["el"], L["q"], lam)
            ratio += sections(tt, qq, nsec) / L["secs"][:nsec]
        ratio /= len(sub)
        lam[:nsec] = np.clip(lam[:nsec] * ratio ** 1.6, 0.4, 1.2)
        lam[nsec] = lam[nsec - 1]
    el, es = [], []
    for L in test:
        tp, tt, qq, _ = predict(book, L["pts"], L["el"], L["q"], lam)
        el.append(tp - L["t"])
        es.append(sections(tt, qq, nsec) - L["secs"][:nsec])
    el, es = np.array(el), np.median(np.array(es), axis=0)
    driven = np.mean([L["t"] for L in test])
    slow = np.mean([L["secs"][:nsec] for L in test], axis=0) >= 6.0
    ok = abs(el.mean()) <= 0.5 and np.all(np.abs(es[slow]) <= 0.2)
    log("C0: %d training laps (%d sessions), %d held-out laps (%d sessions); held-out driven mean %s, predicted %s (%+.2f s); "
        "median section error on slow sections at most %.2f s (all sections %.2f) -> %s" % (
            len(train), half, len(test), len(sessions) - half, FMT(driven), FMT(driven + el.mean()), el.mean(),
            np.abs(es[slow]).max(), np.abs(es).max(), "PASS" if ok else "FAIL"))
    log("lambda per 250 m: " + " ".join("%.2f" % x for x in lam))
    return ok, lam, test, driven + el.mean()


def export(folder, book, ch, cor, c0p, r0, el, dist, offsets, control_laps, tr, lam=None, extra=()):
    from horizon.lappath import curvature, resample
    folder.mkdir(parents=True, exist_ok=True)
    o = np.asarray(offsets, float)
    (folder / "optimum_line.json").write_text(json.dumps({"offsets": [round(float(x), 3) for x in o]}))
    pts = c0p + o[:, None] * r0
    scales = (0.85, 0.90) + tuple(extra) + (("lam",) if lam is not None else ())      # lam: the C0 grip per 250 m section (plan G 4.1g: a flat 0.85 is over the measured grip in places)
    vs_ = {}
    for scale in scales:
        sc_ = lam[np.minimum((np.asarray(dist) // SEC).astype(int), len(lam) - 1)] if scale == "lam" else scale
        tp, v, ds = T.BookPhysics(book, sc_, elevation=el).lap_time(pts, with_profile=True)
        tag = scale if scale == "lam" else ("%03d" % round(scale * 100) if abs(scale * 100 - round(scale * 100)) < 1e-6 else "%04d" % round(scale * 1000))
        (folder / ("optimum_plan_%s.json" % tag)).write_text(json.dumps({"dist": [round(float(d), 2) for d in dist], "v": [round(float(x), 2) for x in v]}))
        if scale == 0.85:
            s_, x_, z_ = resample(np.append(pts[:, 0], pts[0, 0]), np.append(pts[:, 1], pts[0, 1]))
            cum = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.vstack([pts, pts[:1]]), axis=0).T))])
            v_ = np.interp(s_, cum, np.append(v, v[0]))
            o_ = np.interp(s_, cum, np.append(o, o[0]))
            raw_l = np.interp(s_, cum, np.append(cor.raw_left, cor.raw_left[0])) - o_      # room to the corridor's raw left edge (margin 0)
            raw_r = np.interp(s_, cum, np.append(cor.raw_right, cor.raw_right[0])) + o_
            path_time = tp
        vs_[scale] = v
    extra_v = {"v_lam": np.interp(s_, cum, np.append(vs_["lam"], vs_["lam"][0]))} if "lam" in vs_ else {}      # the C0-grip plan for --optimum-pedals
    np.savez(folder / "optimum_path.npz", s=s_, x=x_, z=z_, kappa=curvature(s_, x_, z_), v=v_, room_l=raw_l, room_r=raw_r, **extra_v)
    # the control's own line: the book's speed at 0.85 on each held-out driven lap, by the AIW lap distance, median per waypoint
    wx, wz = np.array([w.x for w in ch]), np.array([w.z for w in ch])
    for scale in scales:
        acc = [[] for _ in ch]
        for L in control_laps:
            sc_ = lam[np.minimum((L["q"] // SEC).astype(int), len(lam) - 1)] if scale == "lam" else scale
            tp, v, ds = T.BookPhysics(book, sc_, elevation=L["el"]).lap_time(L["pts"], with_profile=True)
            k = 0
            for (x, z), vv in zip(L["pts"], v):
                k = tr.nearest(ch, x, z, k)
                acc[k].append(vv)
        vk = np.array([np.median(a) if a else np.nan for a in acc])
        good = ~np.isnan(vk)
        vk = np.interp(np.arange(len(ch)), np.flatnonzero(good), vk[good])
        tag = scale if scale == "lam" else ("%03d" % round(scale * 100) if abs(scale * 100 - round(scale * 100)) < 1e-6 else "%04d" % round(scale * 1000))
        (folder / ("control_plan_%s.json" % tag)).write_text(json.dumps({"dist": [round(float(d), 2) for d in dist], "v": [round(float(x), 2) for x in vk]}))
    print("exported to %s: optimum_line.json, optimum_path.npz (%.0f m, predicted %s at 0.85), optimum_plan_085/090.json, control_plan_085/090.json" % (
        folder, float(s_[-1]), FMT(path_time)))


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--mode", choices=("quick", "normal", "full"), default="quick")
    ap.add_argument("--logs", type=int, default=None, help="number of recent control full logs (default by mode: 6, 12, 20)")
    ap.add_argument("--plan-scales", type=float, nargs="*", default=[], help="--export: more uniform grip scales to export besides 0.85 and 0.90 (e.g. 0.875 -> optimum_plan_0875.json)")
    ap.add_argument("--until", default="", help="only control logs older than this stamp (e.g. 20261209: the sessions of plan G phases 3 and 4 are not control sessions)")
    ap.add_argument("--files", nargs="*", default=None, help="calibrate C0 on these full logs instead of the recent control logs (e.g. optimum's own sessions, to calibrate the plan on the laps it drives)")
    ap.add_argument("--margin", type=float, default=corridor.MARGIN0, help="corridor margin, m (default 1.0: G12's start value)")
    ap.add_argument("--out", default=None, help="write the result as JSON here")
    ap.add_argument("--export", default=None, help="write the phase 3 files into this folder (e.g. scripts/gtr2_ui/runs/optimum)")
    a = ap.parse_args()
    t0 = time.time()
    nlogs = a.logs or {"quick": 6, "normal": 12, "full": 20}[a.mode]
    iters = 4 if a.mode == "quick" else 8
    print("mode %s: %d logs, %d stage A iterations, margin %.2f m" % (a.mode, nlogs, iters, a.margin))
    root = diag.game_root()
    loc = root / "GameData" / "Locations" / "Imola"
    files = sorted(f for f in glob.glob(str(HERE / "gtr2_ui" / "runs" / "full_*.csv")) if not a.until or Path(f).name < "full_" + a.until)[-nlogs:]
    if a.files:
        files = [str(Path(f)) for f in a.files]
    book = carbook.CarBook("gt/maserati_mc12", root)
    ok, lam, test, control_pred = c0(book, files, print)
    # the corridor and the new path
    tr = trackmap.Track(loc / "4Imol.AIW")
    ch = tr.main
    sm = surface.SurfaceMap(loc / "4Imol.trk")
    cor = corridor.Corridor(ch, sm, margin=a.margin)
    c0p = np.array([[w.x, w.z] for w in ch])
    r0 = np.array([[-w.hz, w.hx] for w in ch])
    el = np.array([w.y for w in ch])
    dist = np.array([w.dist for w in ch])
    lo, hi = cor.bounds()
    gain_file = HERE / "gtr2_driving" / "learned" / "4imol_gt_maserati_mc12.horizon_model_sss0.json"
    P = json.loads(gain_file.read_text())
    P = P.get("params", P)
    import horizon.model as hm
    rate = T.steering_rate_limit(hm.GAIN_V, P["gain"])
    j = np.minimum((dist // SEC).astype(int), len(lam) - 1)
    out = {"c0": bool(ok), "lambda": [round(float(x), 3) for x in lam], "control_predicted": float(control_pred)}
    for name, scale in (("lambda", lam[j]), ("0.85", 0.85), ("1.0", 1.0)):
        ph = T.BookPhysics(book, scale, elevation=el)
        res = T.stage_a(c0p, r0, lo, hi, ph, iters=iters, kappa_rate=rate, log=lambda s: None)
        out["path_" + name] = res["lap_time"]
        if name == "lambda":
            out["offsets"] = res["offsets"]
        print("stage A on the corridor, grip %s: %s" % (name, FMT(res["lap_time"])))
    # the control at the same uniform scales, on its own driven paths
    ctl = {}
    for name, scale in (("0.85", 0.85), ("1.0", 1.0)):
        ctl[name] = float(np.mean([predict(book, L["pts"], L["el"], L["q"], scale)[0] for L in test]))
    gain_lam = control_pred - out["path_lambda"]
    gain_85 = ctl["0.85"] - out["path_0.85"]
    print("control predicted: lambda(s) %s, uniform 0.85 %s, full grip %s" % (FMT(control_pred), FMT(ctl["0.85"]), FMT(ctl["1.0"])))
    print("rule 1: predicted gain %.2f s with lambda(s), %.2f s at uniform 0.85 (need 1.0) -> %s" % (gain_lam, gain_85, "PASS" if min(gain_lam, gain_85) >= 1.0 else "FAIL"))
    print("rule 2: full-grip prediction of the new path %s (need under 1:52.0) -> %s" % (FMT(out["path_1.0"]), "PASS" if out["path_1.0"] < 112.0 else "FAIL"))
    if a.export:
        export(Path(a.export), book, ch, cor, c0p, r0, el, dist, out["offsets"], test, tr, lam, a.plan_scales)
    if a.out:
        out["offsets"] = [round(float(x), 3) for x in out["offsets"]]
        Path(a.out).write_text(json.dumps(out, indent=1))
    print("done in %.1f s" % (time.time() - t0))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
