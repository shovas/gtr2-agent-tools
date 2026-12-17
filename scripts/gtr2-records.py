"""Keep the small, valuable part of the driving data in git: records/ is written from scripts/gtr2_ui/runs/ (about 28 GB, not tracked).

Purpose (user, 2026-12-17): the results and what made them must not depend on one disk. The telemetry itself stays out of git and is never
deleted; this tool only reads it. Written, one JSON object a line:
    records/results/<day>.jsonl      every lap-check result: layout, car, verdict, and time, track limits, impacts and fuel of each lap
    records/runs/<day>.jsonl         every finished run record (run_<id>.json, since 2026-12-17), its options as the name of an option set
    records/runs/options.json        the option sets: the first in full, the others as what differs from it
    records/summaries/<name>.jsonl   results of the comparison, screening and tuning experiments, each line with its source file
    records/events/events_<id>.log   the event log of milestone runs, chosen by hand with --milestone
The files the driving models load (racing lines, speed plans) are tracked where they are (git add -f); they count in the total.
Absolute paths are cut to the file name. Nothing is written when the first export would pass 5 MB, or a later one grows records/ by more than
0.5 MB a day since its last commit (the user's limits); --allow-growth is for use after the user agrees.
Usage: python -I scripts/gtr2-records.py [--milestone ID ...] [--dry-run]       then commit records/
Only the standard library."""
import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS, OUT = ROOT / "scripts" / "gtr2_ui" / "runs", ROOT / "records"
TOTAL, DAILY = 5_000_000, 500_000
LAP = ("lap", "time", "clean", "impacts", "floor_hits", "track_limits", "kerbs", "fuel")
GROUPS = {"paired": "paired*.jsonl", "screen": "screen*.jsonl", "tune": "tune_*.json*", "bisect": "bisect.jsonl", "explore": "explore.jsonl", "outlap": "outlap_sweep.jsonl"}
PATH = re.compile(r"(?:[A-Za-z]:[\\/]|/(?:c/)?(?:Users|home)/)(?:<user>|[^\s\"'<>|,;])*")


def clean(x):
    """The value with every absolute path cut to its last part."""
    if isinstance(x, str):
        return PATH.sub(lambda m: "<path>/" + re.split(r"[\\/]+", m.group(0).rstrip("\\/"))[-1], x)
    if isinstance(x, dict):
        return {clean(k): clean(v) for k, v in x.items()}
    return [clean(v) for v in x] if isinstance(x, list) else x


def line(x):
    return json.dumps(clean(x), ensure_ascii=False, separators=(",", ":")) + "\n"


def results(text):
    """{day: lines} of lap_results.jsonl, without the large diagnostic fields."""
    out = {}
    for raw in text.splitlines():
        try:
            d = json.loads(raw)
        except ValueError:      # a line cut off by a crash
            continue
        r = d.get("result") or {}
        row = {k: d[k] for k in ("time", "layout", "car", "mode", "input", "clean", "why") if d.get(k) is not None}
        row["outcome"], row["track_limits"] = r.get("outcome"), r.get("track_limit_events")
        row["laps"] = [{k: x[k] for k in LAP if x.get(k) is not None} for x in r.get("session_laps") or []]
        out.setdefault(str(d.get("time", "unknown"))[:10], []).append(line({k: v for k, v in row.items() if v not in (None, [])}))
    return out


def runs(records, sets):
    """({day: lines}, option sets). An option set: the first in full, later ones {"base": name, "changed": ..., "removed": [...]}."""
    sets, out = dict(sets), {}
    base = next(iter(sets), None)
    full = lambda s: {k: v for k, v in {**sets[base]["options"], **s["changed"]}.items() if k not in s["removed"]} if "base" in s else s["options"]
    for d in records:
        if d.get("outcome") == "running":
            continue
        o = clean(d["options"])
        name = next((n for n, s in sets.items() if full(s) == o), None)
        if name is None:
            name = "o%03d" % (len(sets) + 1)
            if base is None:
                base, sets[name] = name, {"options": o}
            else:
                b = sets[base]["options"]
                sets[name] = {"base": base, "changed": {k: v for k, v in o.items() if k not in b or b[k] != v}, "removed": [k for k in b if k not in o]}
        out.setdefault(d["id"][:8], []).append(line({**d, "options": name}))
    return out, sets


def summaries(folder):
    out = {}
    for name, pattern in GROUPS.items():
        for f in sorted(folder.glob(pattern)):
            text = f.read_text(encoding="utf-8", errors="replace")
            try:
                rows = [json.loads(text)]
            except ValueError:
                rows = []
                for raw in text.splitlines():
                    try:
                        rows.append(json.loads(raw))
                    except ValueError:
                        continue
            out.setdefault(name, []).extend(line({"source": f.name, "row": r}) for r in rows)
    return out


def git(*a):
    return subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip()


def tracked():
    """(bytes of records/ in the last commit, days since that commit or None when there is none)."""
    size = sum(int(x.split()[3]) for x in git("ls-tree", "-r", "-l", "HEAD", "records/").splitlines())
    stamp = git("log", "-1", "--format=%ct", "--", "records/")
    return size, max(1.0, (time.time() - int(stamp)) / 86400.0) if stamp else None


def over(total, before, days):
    """Why the limits forbid this export, or None. The total is judged at the first export only."""
    if days is None and total > TOTAL:
        return "the total would be %.2f MB, the limit is %.1f" % (total / 1e6, TOTAL / 1e6)
    if days is not None and (total - before) / days > DAILY:
        return "it would grow by %.2f MB a day, the limit is %.1f" % ((total - before) / days / 1e6, DAILY / 1e6)
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--milestone", nargs="+", default=[], metavar="ID", help="also keep the event log of these runs")
    ap.add_argument("--dry-run", action="store_true", help="sizes only")
    ap.add_argument("--allow-growth", action="store_true", help="write although a limit is passed (only with the user's agreement)")
    args = ap.parse_args()
    files = {}
    for day, rows in results((RUNS / "lap_results.jsonl").read_text(encoding="utf-8", errors="replace")).items():
        files["results/%s.jsonl" % day] = "".join(rows)
    old = OUT / "runs" / "options.json"
    recs = [json.loads(f.read_text(encoding="utf-8")) for f in sorted(RUNS.glob("run_2*.json"))]
    days, sets = runs(recs, json.loads(old.read_text(encoding="utf-8")) if old.exists() else {})
    for day, rows in days.items():
        files["runs/%s-%s-%s.jsonl" % (day[:4], day[4:6], day[6:])] = "".join(rows)
    if sets:
        files["runs/options.json"] = json.dumps(sets, ensure_ascii=False, indent=0) + "\n"
    for name, rows in summaries(RUNS).items():
        files["summaries/%s.jsonl" % name] = "".join(rows)
    for m in args.milestone:
        src = RUNS / ("events_%s.log" % m)
        if not src.exists():
            sys.exit("no event log of run %s" % m)
        files["events/%s" % src.name] = clean(src.read_text(encoding="utf-8", errors="replace"))
    for p in OUT.rglob("*"):      # what an earlier export kept and the source no longer has stays
        if p.is_file():
            files.setdefault(p.relative_to(OUT).as_posix(), None)
    size = lambda n, t: (OUT / n).stat().st_size if t is None else len(t.encode("utf-8"))
    by = {}
    for n, t in files.items():
        by[n.split("/")[0]] = by.get(n.split("/")[0], 0) + size(n, t)
    models = [ROOT / f for f in git("ls-files", "scripts/gtr2_ui/runs").splitlines()]
    total, extra = sum(by.values()), sum(p.stat().st_size for p in models if p.exists())
    before, age = tracked()
    for k, v in sorted(by.items()):
        print("%-12s %7.1f KB" % (k, v / 1e3))
    print("%-12s %7.1f KB (driving-model files, tracked in place)\ntotal        %7.1f KB, %+.1f KB since the last commit" % ("models", extra / 1e3, (total + extra) / 1e3, (total - before) / 1e3))
    why = over(total + extra, before + extra, age)
    if why and not args.allow_growth:
        sys.exit("nothing written: " + why)
    if args.dry_run:
        return
    for n, t in files.items():
        if t is not None:
            p = OUT / n
            p.parent.mkdir(parents=True, exist_ok=True)
            if not p.exists() or p.read_bytes() != t.encode("utf-8"):
                p.write_bytes(t.encode("utf-8"))


if __name__ == "__main__":
    main()
