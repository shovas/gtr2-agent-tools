"""Judge an alternate-lap screen (--optimum-time-alt) inside one event: arm B against arm A.

Purpose: plan M step 6 (docs/current-mission.md "Plan now"): small speed changes are screened inside an event, where seed and conditions are shared.
For the corners whose planned speed differs between the arms it compares the time of the corner's region plus the one after it, and the whole lap,
with a level per session and an even drift per lap. It also checks that the arms planned and drove the intended difference, and prints what each lap
started with. A screen never adopts anything. Laps in one session are treated as independent: read the standard errors as a lower limit.

usage: scripts/.venv/Scripts/python.exe -I scripts/gtr2-screen-report.py 20261222_235826 20261223_001014 20261223_002208
Give the qualifying runs of one event. Uses numpy. Reads the run records and full logs in scripts/gtr2_ui/runs; writes nothing."""
import csv
import json
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from gtr2_driving.optimum import linetrial  # noqa: E402

RUNS = HERE / "gtr2_ui" / "runs"


def laps(sid):
    """Per flying lap from 2 on: arm, multipliers, region times, mean planned and driven speed per region, lap time, limits, start temperature and fuel."""
    run = json.loads((RUNS / ("run_%s.json" % sid)).read_text(encoding="utf-8"))
    text = (RUNS / run["files"]["events"]).read_text(encoding="utf-8", errors="replace")
    arms = {int(n): (a, np.array([float(x) for x in m.split()])) for n, a, m in re.findall(r"time alt: lap (\d+) arm (\w) x ([\d. ]+)", text)}
    path = np.load(RUNS / "optimum" / Path(str(run["options"]["optimum_path"]).replace("\\", "/")).name)
    at = linetrial.corners(path["s"], path["kappa"], path["v"])
    starts = [float(path["s"][i]) for i in linetrial.regions(at, path["v"])[1]]
    with (RUNS / run["files"]["full"]).open(newline="", encoding="utf-8", errors="replace") as f:
        next(f)
        rd = csv.reader(f)
        head = next(rd)
        c = {k: i for i, k in enumerate(head)}
        rows = [r for r in rd if len(r) == len(head)]
    first = min(int(float(r[c["lap"]])) for r in rows)
    out = []
    for n in range(2, len(run["laps"]) + 1):
        d = np.array([[float(r[c[k]]) for k in ("t", "opt_s", "opt_vplan", "vx", "vz", "temp_k_lr", "temp_k_rr")] for r in rows if int(float(r[c["lap"]])) - first == n and r[c["opt_s"]]])
        if n not in arms or len(d) < 100:
            continue
        cross = []
        for b in starts:
            i = np.flatnonzero((d[:-1, 1] < b) & (d[1:, 1] >= b) & (d[1:, 1] - d[:-1, 1] < 80.0))[0]
            cross.append(d[i, 0] + (d[i + 1, 0] - d[i, 0]) * (b - d[i, 1]) / (d[i + 1, 1] - d[i, 1]))
        region = np.searchsorted(starts, d[:, 1], side="right") - 1
        v = np.hypot(d[:, 3], d[:, 4])
        mean = lambda x: np.array([x[region == j].mean() for j in range(len(starts))])
        out.append({"sid": sid, "lap": n, "arm": arms[n][0], "m": arms[n][1], "t": np.diff(cross), "plan": mean(d[:, 2]), "drove": mean(v), "time": run["laps"][n - 1].get("game_time") or run["laps"][n - 1]["time"],
                    "limits": run["laps"][n - 1].get("track_limits", 0), "rear": (d[0, 5] + d[0, 6]) / 2.0 - 273.15, "fuel": run["laps"][n - 2].get("fuel")})
    return out, [int(path["s"][i]) for i in at]


def effect(data, y):
    """B minus A with a level per session and a drift per lap: (difference, standard error)."""
    sids = sorted({r["sid"] for r in data})
    x = np.array([[float(r["sid"] == s) for s in sids] + [r["lap"], float(r["arm"] == "B")] for r in data])
    b, *_ = np.linalg.lstsq(x, y, rcond=None)
    res = y - x @ b
    return b[-1], np.sqrt(res @ res / (len(y) - x.shape[1]) * np.linalg.inv(x.T @ x)[-1, -1])


def main():
    data = []
    for sid in sys.argv[1:]:
        rows, names = laps(sid)
        data += rows
    if {r["arm"] for r in data} != {"A", "B"}:
        raise SystemExit("no laps of both arms (runs without --optimum-time-alt?)")
    for r in data:
        print("%s lap %d arm %s %8.3f s, rear tyres %3.0f C and fuel %s L at its start, track limits %d" % (r["sid"], r["lap"], r["arm"], r["time"], r["rear"], r["fuel"], r["limits"]))
    a, b = ([r for r in data if r["arm"] == k] for k in "AB")
    raised = [j for j in range(len(a[0]["m"])) if abs(a[0]["m"][j] - b[0]["m"][j]) > 1e-6]
    part = lambda r, j: r["t"][j:j + 2].sum()
    for j in raised:
        change = lambda k: 100.0 * (np.mean([r[k][j] for r in b]) / np.mean([r[k][j] for r in a]) - 1.0)
        d, se = effect(data, np.array([part(r, j) for r in data]))
        print("corner %d m (its region and the next): B asked %+.2f %%, drove %+.2f %%; time B-A %+.3f s, standard error %.3f" % (names[j], change("plan"), change("drove"), d, se))
    for label, y in (("these corners together", [sum(part(r, j) for j in raised) for r in data]), ("whole lap", [r["time"] for r in data])):
        print("%s: time B-A %+.3f s, standard error %.3f" % ((label,) + effect(data, np.array(y, float))))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main()
