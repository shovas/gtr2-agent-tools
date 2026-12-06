r"""Signal logs (runs/signals_*.csv) as arrays for the `horizon` model. Needs numpy (pinned in scripts/requirements.txt).

Conventions (the model's): yaw positive turning right, lateral velocity and lateral force positive to the car's right, sideslip =
direction of travel minus heading. The logged `sideslip` is the chord from the previous row minus the heading now, so it reads low in
turns by about yaw rate x half the row interval; `beta` here removes that and centres the value on the row's own time
(docs/third-model-plan.md). `ax_long` in the log is negative forward, `ax_lat` and the wheel forces positive to the left.
"""
import ast
import csv
import re
from pathlib import Path

import numpy as np

NEEDED = ("t", "speed", "sideslip", "yawrate", "front_grip", "rear_grip", "lap", "x", "z", "gear", "rpm", "duty", "brake", "steer",
          "lat_fl", "lat_fr", "lat_rl", "lat_rr", "load_fl", "load_fr", "load_rl", "load_rr", "ax_long", "ax_lat")
MOTION = NEEDED[:NEEDED.index("lat_fl")]      # enough to replay a window; older logs lack the wheel forces
MIN_DT, MAX_DT = 0.05, 0.20      # a gap outside this breaks the row sequence (stuck car, pause, new session)


def header_events(line):
    """impact and track-limit times from the log's first comment line."""
    out = {"impacts": [], "limits": []}
    m = re.search(r"events: track limits (\[.*?\]) impacts (\[.*?\]) depths", line)
    if m:
        for key, text in zip(("limits", "impacts"), m.groups()):
            try:
                out[key] = [float(v[0]) for v in ast.literal_eval(text)]
            except (ValueError, SyntaxError, TypeError):
                pass
    return out


def read_log(path, need=NEEDED):
    """-> dict of arrays for one log, or None when it lacks the columns or is another layout or car."""
    with Path(path).open(encoding="utf-8", errors="replace") as f:
        first = f.readline()
        if not first.startswith("#") or "4Imol.AIW" not in first or "maserati" not in first:
            return None
        reader = csv.reader(f)
        head = next(reader, None)
        if not head or any(k not in head for k in need):
            return None
        idx = [head.index(k) for k in need]
        rows = []
        for r in reader:
            try:
                rows.append([float(r[i]) for i in idx])
            except (ValueError, IndexError):
                continue
    if len(rows) < 200:
        return None
    a = np.array(rows)
    d = {k: a[:, i] for i, k in enumerate(need)}
    n = len(a)
    dt_prev = np.concatenate([[np.inf], np.diff(d["t"])])
    good_prev = (dt_prev > MIN_DT) & (dt_prev < MAX_DT)
    chord = np.radians(d["sideslip"]) + np.radians(d["yawrate"]) * np.where(good_prev, dt_prev, 0.0) / 2.0      # sideslip at t - dt/2
    nxt = np.concatenate([chord[1:], chord[-1:]])
    good_next = np.concatenate([good_prev[1:], [False]])
    d["beta"] = np.where(good_prev & good_next, 0.5 * (chord + nxt), chord)      # centred on the row's own time
    d["beta_past"] = chord      # uses nothing after the row's own time
    d["r"] = np.radians(d["yawrate"])
    if "lat_fl" in d:
        d["a_fwd"] = -d["ax_long"]
        d["fy_f"] = -(d["lat_fl"] + d["lat_fr"])      # to the right
        d["fy_r"] = -(d["lat_rl"] + d["lat_rr"])
        d["fz_f"] = d["load_fl"] + d["load_fr"]
        d["fz_r"] = d["load_rl"] + d["load_rr"]
    d["linked"] = good_next.copy()      # row i connects to row i + 1
    ev = header_events(first)
    quiet = np.ones(n, bool)
    for t in ev["impacts"]:
        quiet &= np.abs(d["t"] - t) > 1.0
    d["quiet"] = quiet
    d["n_events"] = (len(ev["limits"]), len(ev["impacts"]))
    return d


def concat(logs):
    """Join logs; `linked` never crosses a file boundary, `session` numbers the files."""
    keys = [k for k in logs[0] if k != "n_events"]
    out = {k: np.concatenate([q[k] for q in logs]) for k in keys}
    out["session"] = np.concatenate([np.full(len(q["t"]), i) for i, q in enumerate(logs)])
    return out


def select(runs, dates, count=None, min_bytes=400_000):
    """Paths of the Imola Maserati logs of the given dates (YYYYMMDD, or longer: YYYYMMDD_HH picks the logs started in that hour), evenly spaced down to `count`; deterministic."""
    files = [p for p in sorted(Path(runs).glob("signals_*.csv")) if any(p.name[8:].startswith(d) for d in dates) and p.stat().st_size > min_bytes]
    if count and len(files) > count:
        files = [files[int(i * len(files) / count)] for i in range(count)]
    return files


def load(paths, need=NEEDED):
    logs = [q for q in (read_log(p, need) for p in paths) if q is not None]
    if not logs:
        raise SystemExit("no usable signal log among %d files" % len(paths))
    return concat(logs), len(logs)
