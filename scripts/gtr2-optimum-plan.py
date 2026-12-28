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
  --book GRIP [GRIP...] (plan Passport, cards 0.4 and 0.5): a line and speed plans for any track of tracks.json with no recorded laps.
     The line: stage A on the corridor at the first grip, margin --margin, up to --inside more on the inside of corners the car cuts, ending at structures inside the road (usable.py; with --low-step, steps lower than that are driven over), starting at the start line. For each grip: path_<grip>.npz, whose v_lam is the
     car book's speed at that grip divided by --aim (the driver aims at v_lam times 1.06), and plan_<grip>.json with the same speeds for
     --plan-file. Also line.png, the line between its limits, and a dry run on the offline plant (card 0.6). Imola only into a named --out: its own files are not remade.
Modes: quick uses 6 logs and 4 stage A iterations; normal 12 logs, 8 iterations; full 20 logs, 8 iterations. Prints its mode and time.
Needs numpy and numba (pinned), matplotlib for line.png; the game folder for the track and car files.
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
import tracks  # noqa: E402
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


AIM = 1.06      # --optimum-pedals 1.06 of the driving models
CAR = "gt/maserati_mc12"


def steering_rate(P_file=HERE / "gtr2_driving" / "learned" / "4imol_gt_maserati_mc12.horizon_model_sss0.json"):
    """The curvature-rate limit from the car's measured steering table (car data, whatever the file's name says)."""
    import horizon.model as hm
    P = json.loads(P_file.read_text())
    P = P.get("params", P)
    return T.steering_rate_limit(hm.GAIN_V, P["gain"])


def turns_left(pts, span=3):
    """True where the path turns toward its left (the side of positive offsets, (-hz, hx))."""
    d = np.roll(pts, -span, axis=0) - pts
    e = pts - np.roll(pts, span, axis=0)
    return e[:, 0] * d[:, 1] - e[:, 1] * d[:, 0] > 0


def inside_margin(v, kappa, dist, most, reach=15.0):
    """Extra margin (m) for the inside of corners the car cuts: full below 35 m/s and under 100 m radius, none above 45 m/s or over 200 m.
    (On Imola's proven line the offline plant runs inside the path by up to 0.6 m at corners up to 38 m/s; so does the car.)"""
    extra = most * np.clip((45.0 - v) / 10.0, 0.0, 1.0) * np.clip((np.abs(kappa) - 1.0 / 200.0) * 200.0, 0.0, 1.0)
    wide = np.array([extra[np.abs(dist - d) <= reach].max() for d in dist])
    return np.array([wide[np.abs(dist - d) <= reach].mean() for d in dist])


def draw(file, ch, cor, pts, r0, narrow):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    c = np.array([[w.x, w.z] for w in ch])
    edges = [(c + cor.b_left[:, None] * r0, "k"), (c - cor.b_right[:, None] * r0, "k"), (c + cor.p_left[:, None] * r0, "0.7"),
             (c - cor.p_right[:, None] * r0, "0.7")]
    zooms = narrow[:6]
    fig = plt.figure(figsize=(16, 9 + 4 * ((len(zooms) + 2) // 3)))
    grid = fig.add_gridspec(2 + (len(zooms) + 2) // 3, 3)
    axes = [fig.add_subplot(grid[0:2, :])] + [fig.add_subplot(grid[2 + i // 3, i % 3]) for i in range(len(zooms))]
    for n, ax in enumerate(axes):
        for e, colour in edges:
            ax.plot(*np.vstack([e, e[:1]]).T, color=colour, lw=0.7)
        ax.plot(*np.vstack([pts, pts[:1]]).T, color="C3", lw=1.0)
        ax.set_aspect("equal")
        if n:
            k = zooms[n - 1]
            ax.set_xlim(c[k, 0] - 60, c[k, 0] + 60)
            ax.set_ylim(c[k, 1] - 60, c[k, 1] + 60)
            ax.set_title("boundary lines close in at %.0f m" % ch[k].dist)
        else:
            for k in range(0, len(ch)):
                if int(ch[k].dist // 250) != int(ch[k - 1].dist // 250):
                    ax.annotate("%.0f" % ch[k].dist, c[k], fontsize=7)
            ax.plot(*c[0], "go")
            ax.set_title("line (red), boundary lines (black), pavement (grey); green: the start line")
    fig.tight_layout()
    fig.savefig(file, dpi=110)
    plt.close(fig)


def dry_run(path_file, aim=AIM, log=print):
    """Card 0.6: the braking zones as the qualifying driver rebuilds them (13 m/s2, 22.5 m/s2, keep 0.7, turn rate 20), where its turn rule
    holds back, and one lap on the offline plant (harness.py: the tracker and the pedal law only)."""
    from gtr2_driving.optimum import harness, longitudinal as olo
    d = np.load(path_file)
    s, v, k = d["s"], d["v_lam"] * aim, d["kappa"]
    book = carbook.CarBook(CAR, diag.game_root())
    g = book.ggv()
    drive = lambda u: float(np.interp(u, g["v"], g["ax_drive"]))
    plan = olo.later_braking(s, v, 13.0, drive, kappa=k, lat_max=22.5, keep_lat=0.7, turn_rate=20.0)
    rate = olo.turning_rate(s, v, k)
    zones, i = [], 1
    while i < len(v) - 1:
        if v[i] >= v[i - 1] and v[i + 1] < v[i]:
            m = i
            while m + 1 < len(v) and v[m + 1] <= v[m]:
                m += 1
            if v[i] - v[m] > 3.0:
                zones.append((float(s[i]), float(s[m]), float(v[i]), float(v[m]), float(rate[i:m + 1].max())))
            i = m + 1
        else:
            i += 1
    log("  braking zones (from, to, km/h, fastest change of side load m/s3; over 20 the turn rule holds): " + "; ".join(
        "%.0f-%.0f m %.0f-%.0f %.0f%s" % (a, z, 3.6 * p, 3.6 * q, r, " HOLDS" if r > 20 else "") for a, z, p, q, r in zones))
    h = harness.Harness(path_file, s, plan)
    res = h.run(0.0, float(plan[0]))
    worst = int(np.argmin(res["margin"]))
    done = bool(res["lap_t"])
    log("  offline lap (tracker and pedals only): %s; path error at most %.2f m, median %.2f m; least room left %.2f m at %.0f m -> %s" % (
        FMT(res["lap_t"][0]) if done else "NOT completed", np.abs(res["e"]).max(), np.median(np.abs(res["e"])), res["margin"][worst], res["s"][worst],
        "stays in the corridor" if done and res["margin"][worst] >= 0.0 else "LEAVES THE CORRIDOR"))
    return done and float(res["margin"][worst]) >= 0.0


def fit_to_driver(cor, err):
    """--driven-error: the corridor's limits then hold for where the car goes (planned line plus `err`, m, left positive) instead of for the planned
    line. Where the two sides cross, the middle. The room the path file records stays the planned line's own, so the driver's room is unchanged."""
    if err is None:
        return
    cor.left, cor.right = cor.left - err, cor.right + err
    bad = cor.left + cor.right < 0
    mid = 0.5 * (cor.left[bad] - cor.right[bad])
    cor.left[bad], cor.right[bad] = mid, -mid


def book_mode(a):
    """Cards 0.4 and 0.5: line and speed plans from the game's track and car files alone."""
    track = tracks.get(a.track)
    if not a.out_dir and not track.get("plan_dir"):
        raise SystemExit("--book at %s: give --out-dir (its own files are tracked and are not remade here)" % track["name"])
    out = Path(a.out_dir) if a.out_dir else HERE.parent / track["plan_dir"]
    root = diag.game_root()
    loc = root / "GameData" / "Locations" / track["venue"]
    book = carbook.CarBook(CAR, root)
    tr = trackmap.Track(loc / (track["stem"] + ".AIW"))
    start = int(np.argmin([w.dist for w in tr.main]))
    ch = tr.main[start:] + tr.main[:start]      # from the start line: the driver and the reports take the path's start for the line
    dist = np.array([w.dist for w in ch])
    if np.any(np.diff(dist) <= 0):
        raise SystemExit("the waypoints' lap distance does not rise from the start line: check the track file")
    c0p = np.array([[w.x, w.z] for w in ch])
    r0 = np.array([[-w.hz, w.hx] for w in ch])
    el = np.array([w.y for w in ch])
    sm = surface.SurfaceMap(loc / (track["stem"] + ".trk"))
    cor = corridor.Corridor(ch, sm, margin=a.margin)
    import usable
    ul, ur = usable.usable_widths(tr, loc / (track["stem"] + ".trk"), track["stem"], low=a.low_step)
    ul, ur = (np.array(u[start:] + u[:start]) for u in (ul, ur))
    # a free width at the probe's full reach is no structure, and one of nearly nothing is a thing over the road (a gantry, a bridge), not in it
    real = lambda free: (free > usable.STEP) & (free < usable.REACH - usable.STEP)
    cut = [np.where((u < w - 0.05) & real(u - usable.SIDE_MARGIN), u - usable.SIDE_MARGIN, np.inf) for u, w in ((ul, cor.b_left), (ur, cor.b_right))]
    cut = [np.where(c < raw, c, np.inf) for c, raw in zip(cut, (cor.raw_left, cor.raw_right))]
    cor.raw_left, cor.raw_right = np.minimum(cor.raw_left, cut[0]), np.minimum(cor.raw_right, cut[1])
    cor.set_margin(a.margin)
    err = None
    if a.driven_error:
        d = json.loads(Path(a.driven_error).read_text(encoding="utf-8"))
        err = np.interp(dist, d["dist"], d["error"], period=tr.lap_length)
        fit_to_driver(cor, err)
    grip, rate = a.book[0], steering_rate()
    ph = T.BookPhysics(book, grip, elevation=el)
    lo, hi = cor.bounds()
    res = T.stage_a(c0p, r0, lo, hi, ph, iters=8, kappa_rate=rate, log=lambda s: None)
    pts = c0p + res["offsets"][:, None] * r0
    v = ph.lap_time(pts, with_profile=True)[1]
    more = inside_margin(v, T.signed_curvature(pts), dist, a.inside)
    left = turns_left(pts)
    # --fast-margin: the margin grows from --margin at 35 m/s to this at 45 m/s, on both sides (a fast car strays further and is upset more)
    base = a.margin + (a.fast_margin - a.margin) * np.clip((v - 35.0) / 10.0, 0.0, 1.0)
    cor.set_margin(base)
    cor.left, cor.right = cor.left - np.where(left, more, 0.0), cor.right - np.where(left, 0.0, more)
    bad = cor.left + cor.right < 0
    mid = 0.5 * (cor.raw_left[bad] - cor.raw_right[bad])
    cor.left[bad], cor.right[bad] = mid, -mid
    fit_to_driver(cor, err)
    lo, hi = cor.bounds()
    res = T.stage_a(c0p, r0, lo, hi, ph, iters=8, kappa_rate=rate, log=lambda s: None)
    o = np.clip(res["offsets"], lo, hi)
    pts = c0p + o[:, None] * r0
    width_b, width_p = cor.b_left + cor.b_right, cor.p_left + cor.p_right
    narrow = []
    for k in np.argsort(width_b):
        if width_b[k] < 0.75 * np.median(width_b) and all(abs(dist[k] - dist[q]) > 100 for q in narrow):
            narrow.append(int(k))
    print("track %s: %d waypoints from the start line, lap %.0f m; structures inside the road at %d left and %d right" % (
        track["name"], len(ch), tr.lap_length, np.isfinite(cut[0]).sum(), np.isfinite(cut[1]).sum()))
    print("corridor width for the car's centre: at least %.1f m; extra inside margin up to %.2f m over %.0f m of the lap" % (
        (lo * -1 + hi).min(), more.max(), np.diff(dist, append=tr.lap_length)[more > 0.05].sum()))
    for k in sorted(narrow):
        print("  boundary lines %.1f m apart at %.0f m, pavement there %.1f m, corridor %.1f m" % (width_b[k], dist[k], width_p[k], hi[k] - lo[k]))
    from horizon.lappath import curvature, resample
    s_, x_, z_ = resample(np.append(pts[:, 0], pts[0, 0]), np.append(pts[:, 1], pts[0, 1]))
    cum = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.vstack([pts, pts[:1]]), axis=0).T))])
    on = lambda q: np.interp(s_, cum, np.append(q, q[0]))
    path_pts, path_el = np.c_[x_, z_], on(el)
    # the speeds are the book's on the line the car drives (every 5 m), not on the waypoints' points; the plan file takes them back by place
    speed = lambda g: T.BookPhysics(book, g, elevation=path_el).lap_time(path_pts, with_profile=True)
    t1, v1, _ = speed(1.0)
    # "v" is read for finding the corners (linetrial.corners): there the speeds between the book's steps, so that a bend is one corner
    v085 = T.BookPhysics(book, 0.85, elevation=path_el, between=True).lap_time(path_pts, with_profile=True)[1]
    out.mkdir(parents=True, exist_ok=True)
    print("car book on this line: %s at grip 1.0" % FMT(t1))
    for g in a.book:
        t, vg, _ = speed(g)
        aim = vg / a.aim
        tag = "%03d" % round(100 * g)
        np.savez(out / ("path_%s.npz" % tag), s=s_, x=x_, z=z_, kappa=curvature(s_, x_, z_), v=v085, v_lam=aim, room_l=on(cor.raw_left) - on(o), room_r=on(cor.raw_right) + on(o))
        (out / ("plan_%s.json" % tag)).write_text(json.dumps({"dist": [round(float(d), 2) for d in dist], "v": [round(float(q), 2) for q in np.interp(cum[:-1], s_, aim)]}))
        print("grip %.2f: book lap %s; the driver aims %.2f to %.2f m/s, over the book at 1.0 by at most %.2f m/s" % (g, FMT(t), (aim * a.aim).min(), (aim * a.aim).max(), (aim * a.aim - v1).max()))
    (out / "line.json").write_text(json.dumps({"offsets": [round(float(q), 3) for q in o]}))
    draw(out / "line.png", ch, cor, pts, r0, sorted(narrow))
    print("written to %s" % out)
    ok = True
    for g in a.book:
        print("dry run at grip %.2f:" % g)
        ok = dry_run(out / ("path_%03d.npz" % round(100 * g)), a.aim) and ok
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--mode", choices=("quick", "normal", "full"), default="quick")
    ap.add_argument("--logs", type=int, default=None, help="number of recent control full logs (default by mode: 6, 12, 20)")
    ap.add_argument("--plan-scales", type=float, nargs="*", default=[], help="--export: more uniform grip scales to export besides 0.85 and 0.90 (e.g. 0.875 -> optimum_plan_0875.json)")
    ap.add_argument("--until", default="", help="only control logs older than this stamp (e.g. 20261209: the sessions of plan G phases 3 and 4 are not control sessions)")
    ap.add_argument("--files", nargs="*", default=None, help="calibrate C0 on these full logs instead of the recent control logs (e.g. optimum's own sessions, to calibrate the plan on the laps it drives)")
    ap.add_argument("--margin", type=float, default=corridor.MARGIN0, help="corridor margin, m (default 1.0: G12's start value)")
    ap.add_argument("--out", default=None, help="write the result as JSON here")
    ap.add_argument("--track", choices=tracks.names(), default=tracks.DEFAULT, help="--book: the track (gtr2_driving/tracks.json)")
    ap.add_argument("--book", type=float, nargs="+", default=None, metavar="GRIP", help="line and speed plans from the car book alone, at these grip scales (the line is made at the first)")
    ap.add_argument("--out-dir", default=None, help="--book: where to write (default: the track's plan_dir)")
    ap.add_argument("--inside", type=float, default=1.0, help="--book: the most extra margin on the inside of corners the car cuts, m")
    ap.add_argument("--fast-margin", type=float, default=1.5, metavar="M", help="--book: the margin where the car is fast (from --margin at 35 m/s to M at 45 m/s; default 1.5)")
    ap.add_argument("--driven-error", default=None, metavar="JSON", help="--book: fit the line to the driver: {\"dist\": [lap metres], \"error\": [m the car runs left of the line it is given]}; the margins then hold for line plus error")
    ap.add_argument("--low-step", type=float, default=0.0, metavar="M", help="--book: a step of the track's collision meshes whose top is less than M above the ground is driven over, not a wall (a low apex kerb; track limits still apply; default 0: every near-vertical face is a wall)")
    ap.add_argument("--aim", type=float, default=AIM, help="--book: what the driver multiplies v_lam by (--optimum-pedals)")
    ap.add_argument("--export", default=None, help="write the phase 3 files into this folder (e.g. scripts/gtr2_ui/runs/optimum)")
    a = ap.parse_args()
    if a.book:
        return book_mode(a)
    if a.track != tracks.DEFAULT:
        raise SystemExit("at another track only --book: the rest uses Imola's recorded laps and limits")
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
