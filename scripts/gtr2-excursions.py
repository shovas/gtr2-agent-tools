"""Per-session excursion report for paired runs: for each session's signal log, the time and lateral error of the first track-limit
event, the largest lateral error, the count of events, the impacts, and whether the car stopped. Lateral error comes from the signal
log's lat_err column (metres from the racing line); the track-limit events come from the log header. An excursion is a lateral error
over --off metres (default 8, the clean-lap filter used in docs/imola-4500m-cluster.md). Usage:
    scripts\\.venv\\Scripts\\python.exe -I scripts\\gtr2-excursions.py paired_<name>.jsonl [--off 8]
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

RUNS = Path(__file__).resolve().parent / "gtr2_ui" / "runs"


def session_report(signals, off):
    p = RUNS / signals
    text = p.read_text(encoding="utf-8", errors="replace").splitlines()
    hdr = next((l for l in text if l.startswith("# ")), "")
    m = re.search(r"track limits (\[.*?\]) impacts (\[.*?\])", hdr)
    tl = eval(m.group(1)) if m else []
    imp = eval(m.group(2)) if m else []
    max_lat, first_off, n_off = 0.0, None, 0
    prev_in = False
    for x in csv.DictReader([l for l in text if l and not l.startswith("#")]):
        try:
            t = float(x["t"]); lat = abs(float(x["lat_err"]))
        except (ValueError, KeyError):
            continue
        max_lat = max(max_lat, lat)
        inside = lat > off
        if inside and not prev_in:
            n_off += 1
            if first_off is None:
                first_off = (round(t, 1), round(lat, 1))
        prev_in = inside
    return {"events": len(tl), "first_event": tl[0] if tl else None, "impacts": len(imp), "max_lat": round(max_lat, 1),
            "first_off_road": first_off, "excursions_over_%gm" % off: n_off}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("records")
    ap.add_argument("--off", type=float, default=8.0)
    a = ap.parse_args()
    for line in (RUNS / a.records).read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        sig = r.get("signals")
        if not sig or not (RUNS / sig).exists():
            print("%s %s: no signal log" % (r["arm"], r["sid"]))
            continue
        rep = session_report(sig, a.off)
        stop = r.get("outcome") == "stall"
        print("%s %s stop=%s events=%d impacts=%d max_lat=%.1f first_off=%s excursions=%d" % (
            r["arm"], r["sid"], "yes" if stop else "no", rep["events"], rep["impacts"], rep["max_lat"], rep["first_off_road"], rep["excursions_over_%gm" % a.off]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
