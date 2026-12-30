"""How fast the driver becomes competent: lap times by lap number from the run records, not the best it ends at.

Purpose: the user's brief of 2026-12-30 (learning speed as a measure beside lap time). Reads scripts/gtr2_ui/runs/run_*.json and splits
the sessions of one track into practices (start fuel 40 L or more) and attempts (20 L or less). Per group: the time of each flying lap
(median, fastest, slowest, share clean), the first clean lap, the best of the first three, and the first lap within 2 % and 1 % of a
reference. A practice lap N is the Nth flying lap of an event that started with nothing learned; an attempt follows its event's practice.
Practice carries more fuel, so compare practice with practice. Records of different settings are pooled unless --since/--until/--path
narrow them: this describes what was driven, it is no controlled comparison.

usage: scripts/.venv/Scripts/python.exe -I scripts/gtr2-learning-curve.py --track Oschersleben [--path line_kept2.npz] [--since 20261227]
       [--until 20261230] [--reference SECONDS]
Standard library only. Read-only."""
import argparse
import json
from pathlib import Path
from statistics import median

RUNS = Path(__file__).resolve().parent / "gtr2_ui" / "runs"


def name(p):
    return str(p or "").replace("\\", "/").split("/")[-1]


def load(track, path, since, until):
    """[(session id, 'practice' or 'attempt', laps)] of the track's recorded sessions that drove at least one flying lap."""
    out = []
    for f in sorted(RUNS.glob("run_2*.json")):
        sid = f.stem[4:]
        if sid[:8] < since or sid[:8] > until:
            continue
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            continue
        o, laps, fuel = d.get("options", {}), d.get("laps") or [], d.get("fuel_start")
        if not laps or fuel is None or track.lower() not in name(o.get("aiw")).lower() or (path and name(o.get("optimum_path")) != path):
            continue
        if not all(x.get("game_time") or x.get("time") for x in laps):
            continue
        role = "practice" if fuel >= 40.0 else "attempt" if fuel <= 20.0 else None
        if role:
            out.append((sid, role, laps))
    return out


def lap_time(x):
    return x.get("game_time") or x["time"]


def report(role, runs, reference):
    print("\n%s: %d sessions, %d flying laps" % (role, len(runs), sum(len(r) for r in runs)))
    print("  lap  sessions  median     fastest   slowest   clean")
    for n in range(max(len(r) for r in runs)):
        xs = [r[n] for r in runs if len(r) > n]
        clean = [lap_time(x) for x in xs if x.get("clean")]
        if len(xs) < 3 or not clean:
            continue
        print("  %3d  %8d  %8.3f  %8.3f  %8.3f   %3.0f %%" % (n + 1, len(xs), median(clean), min(clean), max(clean), 100.0 * len(clean) / len(xs)))
    first, three, within = [], [], {0.02: [], 0.01: []}
    for r in runs:
        clean = [lap_time(x) for x in r if x.get("clean")]
        if clean:
            first.append(clean[0])
        head = [lap_time(x) for x in r[:3] if x.get("clean")]
        if head:
            three.append(min(head))
        for share, got in within.items():
            got.append(next((n + 1 for n, x in enumerate(r) if x.get("clean") and lap_time(x) <= reference * (1.0 + share)), None))
    print("  first clean lap, median: %.3f s (%+.3f against %.3f)" % (median(first), median(first) - reference, reference))
    print("  best of the first three, median: %.3f s (%+.3f)" % (median(three), median(three) - reference))
    for share, got in within.items():
        hit = [n for n in got if n]
        print("  within %g %% of the reference: %d of %d sessions, median lap %s" % (100 * share, len(hit), len(got), median(hit) if hit else "-"))


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--track", required=True, help="part of the .AIW file name, e.g. Oschersleben or Imola")
    ap.add_argument("--path", default="", help="only sessions on this line file (name of --optimum-path)")
    ap.add_argument("--since", default="00000000")
    ap.add_argument("--until", default="99999999")
    ap.add_argument("--reference", type=float, default=0.0, help="lap time to measure against (default: the fastest clean lap selected)")
    a = ap.parse_args()
    runs = load(a.track, a.path, a.since, a.until)
    if not runs:
        raise SystemExit("no sessions selected")
    ref = a.reference or min(lap_time(x) for _, _, laps in runs for x in laps if x.get("clean"))
    print("%s: reference %.3f s" % (a.track, ref))
    for role in ("practice", "attempt"):
        got = [laps for _, r, laps in runs if r == role]
        if got:
            report(role, got, ref)


if __name__ == "__main__":
    main()
