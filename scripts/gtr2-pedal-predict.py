r"""How well can the driver's pedal be predicted up to 1.5 s ahead? Offline, from full-rate logs of laps the `designed` driver pedalled (the braking
prediction for steering-only `horizon` control, docs/horizon-human-model-program.md, section 15). Needs numpy.

Predictors, all causal (only the past of the same session): `hold` (the pedal now, held), `memory` (the previous lap's pedal at the same lap distance),
`blend` (memory plus the present difference from memory, fading over --fade seconds). The future lap distance is taken from the log (the controller has
its own predicted distance). Pedal = throttle duty minus brake, -1..1. Reported per lap kind: mean absolute error over the horizon, the same in the
windows that contain braking, and the error in the time braking starts.

Usage:  scripts\.venv\Scripts\python.exe -I scripts\gtr2-pedal-predict.py FULL_LOG.csv [...] [--fade 0.4]
"""
import argparse
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "gtr2_driving"))
from horizon.lappath import read_full  # noqa: E402

PATH = HERE / "gtr2_driving" / "learned" / "4imol_gt_maserati_mc12.horizon_path.npz"
AHEAD = np.arange(1, 26) * 0.06


def lap_distance(path, x, z):
    px, pz = path["x"], path["z"]
    out = np.empty(len(x))
    for i in range(0, len(x), 2000):
        d = (x[i:i + 2000, None] - px[None]) ** 2 + (z[i:i + 2000, None] - pz[None]) ** 2
        out[i:i + 2000] = path["s"][np.argmin(d, 1)]
    return out


def evaluate(d, path, fade):
    t, lap = d["t"], d["lap"]
    pedal = np.clip(d["cmd_duty"], 0, 1) - np.clip(d["cmd_brake"], 0, 1)
    s = lap_distance(path, d["x"], d["z"])
    length = float(path["s"][-1])
    laps = sorted(set(lap.astype(int)))
    res = []
    for n in laps[1:]:
        cur, prev = np.nonzero(lap == n)[0], np.nonzero(lap == n - 1)[0]
        if len(cur) < 3000 or len(prev) < 3000 or t[cur][-1] - t[cur][0] < 90:
            continue
        o = np.argsort(s[prev])
        ms, mp = s[prev][o], pedal[prev][o]
        mem = lambda q: np.interp(q % length, ms, mp)
        err = {k: [] for k in ("hold", "memory", "blend")}
        braking = {k: [] for k in err}
        onset = {k: [] for k in err}
        for i in cur[::10]:
            future = t[i] + AHEAD
            if future[-1] > t[-1]:
                break
            truth = np.interp(future, t, pedal)
            fs = np.interp(future, t, np.unwrap(s, period=length))
            m = mem(fs)
            pred = {"hold": np.full(len(AHEAD), pedal[i]), "memory": m, "blend": np.clip(m + (pedal[i] - mem(s[i])) * np.exp(-AHEAD / fade), -1, 1)}
            has_brake = (truth < -0.2).any()
            for k, p in pred.items():
                e = np.abs(p - truth).mean()
                err[k].append(e)
                if has_brake:
                    braking[k].append(e)
                if pedal[i] > -0.05 and has_brake:      # braking has not begun: when does the prediction say it will?
                    true_on = AHEAD[np.argmax(truth < -0.2)]
                    pred_on = AHEAD[np.argmax(p < -0.2)] if (p < -0.2).any() else AHEAD[-1] + 0.06
                    onset[k].append(abs(pred_on - true_on))
        res.append((n, {k: (np.mean(err[k]), np.mean(braking[k]), np.median(onset[k]) if onset[k] else float("nan")) for k in err}))
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("logs", nargs="+")
    ap.add_argument("--fade", type=float, default=0.4)
    args = ap.parse_args()
    path = np.load(PATH)
    total = {}
    for f in args.logs:
        res = evaluate(read_full(f), path, args.fade)
        first = res[0][0] if res else None
        for n, r in res:
            kind = "first flying lap (memory = out lap)" if n == 1 else "later laps (memory = a flying lap)"
            for k, v in r.items():
                total.setdefault(kind, {}).setdefault(k, []).append(v)
        print("%s: laps %s" % (Path(f).name, ", ".join(str(n) for n, _ in res) if first is not None else "none"))
    for kind, r in total.items():
        print("%s, %d lap(s):  predictor  error / error where braking / braking-start error (s)" % (kind, len(next(iter(r.values())))))
        for k, v in r.items():
            a = np.array(v)
            print("    %-7s %.3f / %.3f / %.2f" % (k, a[:, 0].mean(), a[:, 1].mean(), np.nanmean(a[:, 2])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
