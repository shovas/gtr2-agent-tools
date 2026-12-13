r"""Offline gearing sensitivity (plan I, S2): what other gear ratios or rev limits would do on a logged lap's full-throttle stretches.

From a full log (`gtr2_ui/runs/full_*.csv`) it takes the car's own engine curve, ratios and rev limit (the .hdc, .eng and .grb in the
game folder), fits the measured full-throttle acceleration to  a = k * torque(rpm) * ratio * final - c2 * v^2 - c0  (in-gear samples,
throttle >= 0.97, no brake), cuts the laps into full-throttle stretches (start speed, distance) and times each stretch under a candidate
gearing: start in the right gear, upshift at the best point (capped at the shift rpm the log shows), coast for the logged neutral time per
upshift. The current gearing is checked against the logged stretch times first. Then a coordinate search over gears 2 to 6 (1st kept)
and the rev-limit setting reports the best combination and each single change, in seconds per lap.

Limits (stated in every report): only full-throttle stretches are timed; a different speed at the braking point is not carried into the
braking zone; part-throttle exits and corner gears are not modelled. A gain here is a lead to screen in the game (S5), not a result.

Needs numpy (array fits and integration over thousands of samples). Reads files only.

    scripts\.venv\Scripts\python.exe -I scripts\gtr2-gearing-sim.py scripts\gtr2_ui\runs\full_20261211_060510.csv --laps 2-10
"""
import argparse
import csv
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent / "gtr2_ui"))
import diag  # noqa: E402

DEFAULT_HDC = "GameData/Teams/GT/Maserati MC12 Teams/MC12_Pirelli.hdc"


def num(text):
    return [float(v) for v in re.findall(r"[-+]?\d+\.?\d*(?:e[-+]?\d+)?", text, re.I)]


def car_files(hdc):
    txt = hdc.read_bytes().decode("latin1")
    get = lambda name: re.search(r"^\s*%s\s*=\s*([^\r\n/]*)" % name, txt, re.M | re.I)
    eng = next(hdc.parent.glob("*.eng"))
    grb = hdc.parent / get("GearFile").group(1).strip()
    etxt = eng.read_bytes().decode("latin1")
    curve = np.array(sorted((num(m)[0], num(m)[2]) for m in re.findall(r"^RPMTorque=\(([^)]*)\)", etxt, re.M)))
    lim = num(re.search(r"^RevLimitRange=\(([^)]*)\)", etxt, re.M).group(1))
    lim_set = int(num(re.search(r"^RevLimitSetting=(\S+)", etxt, re.M).group(1))[0])
    g = grb.read_bytes().decode("latin1")
    ratios = [b / a for a, b in (num(m)[:2] for m in re.findall(r"^Ratio=\(([^)]*)\)", g.split("[FINAL_DRIVE]")[0], re.M | re.I))]
    fin = [num(m) for m in re.findall(r"^ratio=\(([^)]*)\)", g.split("[FINAL_DRIVE]")[1], re.M | re.I)]
    final = fin[0][1] / fin[0][0]
    nfwd = int(num(get("ForwardGears").group(1))[0])
    idx = [int(num(get("Gear%dSetting" % i).group(1))[0]) for i in range(1, nfwd + 1)]
    return curve, (lim[0], lim[1], int(lim[2])), lim_set, ratios, final, idx, len(fin)


def read_log(paths, laps):
    cols = ("t", "lap", "gear", "rpm", "speed_field", "g_throttle", "g_brake")
    rows = []
    for p in paths:
        with open(p, newline="") as f:
            f.readline()
            for r in csv.DictReader(f):
                try:
                    rows.append([float(r[c]) for c in cols])
                except (KeyError, ValueError, TypeError):
                    pass
        rows.append([np.nan] * len(cols))      # file break
    a = np.array(rows)
    keep = np.isnan(a[:, 1]) | ((a[:, 1] >= laps[0]) & (a[:, 1] <= laps[1]))
    return a[keep]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("logs", nargs="+", help="full_*.csv logs of one model and setup")
    ap.add_argument("--laps", default="2-10", help="flying laps to use, first-last (default 2-10)")
    ap.add_argument("--drag-delta", default="", help="comma list of added drag per unit mass, 1/m (added to the fitted c2): prints the full-throttle time change per lap for each (plan I S2 aero: a wing step changes drag by its DragParams delta x 0.5 rho / mass)")
    ap.add_argument("--hdc", help="car .hdc (default: the MC12 Pirelli file in the game folder)")
    a = ap.parse_args()
    lo, hi = (int(x) for x in a.laps.split("-"))
    hdc = Path(a.hdc) if a.hdc else diag.game_root() / DEFAULT_HDC
    if not hdc.exists():
        sys.exit("no .hdc at %s" % hdc)
    curve, lim_rng, lim_set, ratios, final, idx, nfinal = car_files(hdc)
    torque = lambda rpm: np.interp(rpm, curve[:, 0], curve[:, 1])
    d = read_log(a.logs, (lo, hi))
    t, lap, gear, rpm, v, thr, brk = d.T

    # tyre radius from rpm against speed in gear
    G = np.array([ratios[idx[int(g) - 1]] if g >= 1 else np.nan for g in np.nan_to_num(gear)]) * final
    ok = (gear >= 1) & (v > 15) & (rpm > 2500)
    radius = float(np.median(v[ok] * G[ok] * 60 / (2 * np.pi * rpm[ok])))

    # acceleration from speed, central difference over about 0.1 s
    acc = np.full_like(v, np.nan)
    for i in range(3, len(v) - 3):
        dt = t[i + 3] - t[i - 3]
        if 0.05 < dt < 0.3:
            acc[i] = (v[i + 3] - v[i - 3]) / dt
    full = (thr >= 0.97) & (brk < 0.02)
    steady = full & ok & ~np.isnan(acc)
    for k in (1, 2, 3):
        steady &= np.roll(gear, k) == gear
        steady &= np.roll(gear, -k) == gear
    A = np.column_stack([torque(rpm[steady]) * G[steady], -v[steady] ** 2, -np.ones(steady.sum())])
    (kf, c2, c0), *_ = np.linalg.lstsq(A, acc[steady], rcond=None)
    resid = acc[steady] - A @ np.array([kf, c2, c0])

    # logged upshift rpm and neutral time
    shift_rpm, neutral = [], []
    i = 0
    while i < len(gear) - 1:
        if gear[i] >= 1 and gear[i + 1] == 0:
            j = i + 1
            while j < len(gear) and gear[j] == 0:
                j += 1
            if j < len(gear) and gear[j] > gear[i] and thr[i] > 0.9:
                shift_rpm.append(rpm[i])
                neutral.append(t[j] - t[i])
            i = j
            continue
        i += 1
    s_rpm = float(np.median(shift_rpm)) if shift_rpm else 7000.0
    s_neu = float(np.median(neutral)) if neutral else 0.1

    # full-throttle stretches (gear 0 inside a stretch is a shift)
    segs = []
    i = 0
    while i < len(v):
        if full[i] and not np.isnan(v[i]):
            j = i
            while j + 1 < len(v) and full[j + 1] and not np.isnan(v[j + 1]) and t[j + 1] > t[j]:
                j += 1
            if t[j] - t[i] >= 1.5 and v[i] > 10:
                dist = float(np.sum(0.5 * (v[i + 1:j + 1] + v[i:j]) * np.diff(t[i:j + 1])))
                segs.append((float(v[i]), dist, float(t[j] - t[i]), float(v[j])))
            i = j + 1
        else:
            i += 1
    if not segs:
        sys.exit("no full-throttle stretches in the laps given")
    laps_n = (hi - lo + 1) * len(a.logs)

    c2_fit = c2

    def run(gi, limit, seg):
        g = [ratios[k] * final for k in gi]
        rpm_of = lambda vv, n: vv * g[n] * 60 / (2 * np.pi * radius)
        cap = min(s_rpm, 0.97 * limit) if limit is not None else s_rpm
        best = []
        for n in range(len(g) - 1):
            r_best = cap
            for r in np.arange(3000.0, cap, 25.0):
                if torque(r) * g[n] <= torque(r * g[n + 1] / g[n]) * g[n + 1]:
                    r_best = r
                    break
            best.append(r_best)
        v0, dist, _, _ = seg
        n = next((k for k in range(1, len(g)) if rpm_of(v0, k) <= (best[k] if k < len(best) else cap)), len(g) - 1)
        x, vv, tt, coast, dt = 0.0, v0, 0.0, 0.0, 0.005
        while x < dist:
            if coast > 0:
                aa = -c2 * vv * vv - c0
                coast -= dt
            else:
                r = rpm_of(vv, n)
                if n < len(g) - 1 and r >= best[n]:
                    n += 1
                    coast = s_neu
                    continue
                aa = kf * torque(min(r, limit or 1e9)) * g[n] - c2 * vv * vv - c0 if r < (limit or 1e9) else -c2 * vv * vv - c0
            vv += aa * dt
            x += vv * dt
            tt += dt
        return tt

    limit_now = lim_rng[0] + lim_rng[1] * lim_set
    total = lambda gi, lim: sum(run(gi, lim, s) for s in segs)
    base = total(idx, limit_now)
    logged = sum(s[2] for s in segs)
    print("car %s; final drive %.3f (%d choice%s); gears %s (ratios %s)" % (hdc.name, final, nfinal, "" if nfinal == 1 else "s",
          idx, ", ".join("%.2f" % ratios[k] for k in idx)))
    print("rev limit %.0f (setting %d of 0..%d); tyre radius %.3f m from rpm/speed" % (limit_now, lim_set, lim_rng[2] - 1, radius))
    print("fit on %d in-gear full-throttle samples: k %.5f, c2 %.6f, c0 %.3f; residual rms %.2f m/s2" % (steady.sum(), kf, c2, c0, float(np.sqrt(np.mean(resid ** 2)))))
    print("logged upshift rpm median %.0f, neutral %.3f s; %d stretches over %d laps" % (s_rpm, s_neu, len(segs), laps_n))
    print("check: modelled %.2f s against logged %.2f s on the stretches (%.1f %%)" % (base, logged, 100 * (base - logged) / logged))
    per = lambda x: (x - base) / laps_n
    for d_ in [float(x_) for x_ in a.drag_delta.split(",") if x_.strip()]:
        c2 = c2_fit + d_
        print("drag delta %+.2e (c2 %.6f): %+.4f s per lap on the full-throttle stretches" % (d_, c2, per(total(idx, limit_now))))
        c2 = c2_fit

    print("\nsingle changes (s per lap, negative = faster):")
    for gnum in range(2, len(idx) + 1):
        for step in (-2, -1, 1, 2):
            gi = list(idx)
            gi[gnum - 1] += step
            if not 0 <= gi[gnum - 1] < len(ratios) or any(gi[k] >= gi[k + 1] for k in range(len(gi) - 1)):
                continue
            print("  gear %d index %d -> %d (%.2f): %+.3f" % (gnum, idx[gnum - 1], gi[gnum - 1], ratios[gi[gnum - 1]], per(total(gi, limit_now))))
    for s in range(lim_rng[2]):
        if s != lim_set:
            print("  rev limit setting %d (%.0f rpm): %+.3f" % (s, lim_rng[0] + lim_rng[1] * s, per(total(idx, lim_rng[0] + lim_rng[1] * s))))

    gi, lim = list(idx), limit_now
    cur = base
    for _ in range(12):
        improved = False
        for gnum in range(1, len(idx)):
            for step in (-1, 1):
                cand = list(gi)
                cand[gnum] += step
                if not 0 <= cand[gnum] < len(ratios) or any(cand[k] >= cand[k + 1] for k in range(len(cand) - 1)):
                    continue
                tt = total(cand, lim)
                if tt < cur - 1e-3:
                    gi, cur, improved = cand, tt, True
        for s in range(lim_rng[2]):
            ll = lim_rng[0] + lim_rng[1] * s
            tt = total(gi, ll)
            if tt < cur - 1e-3:
                lim, cur, improved = ll, tt, True
        if not improved:
            break
    print("\ncoordinate search: gears %s (ratios %s), rev limit %.0f: %+.3f s per lap" % (gi, ", ".join("%.2f" % ratios[k] for k in gi), lim, per(cur)))
    print("limits: full-throttle stretches only; braking-point speed and part-throttle exits not modelled; screen in the game (S5)")


if __name__ == "__main__":
    main()
