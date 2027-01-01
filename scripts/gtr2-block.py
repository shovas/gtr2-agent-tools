r"""Drive a block of plan M's rapid experiments: one practice, then short sessions added one at a time while the game runs.

Purpose: docs/plan-m-rapid-experiments.md, "The loop". A block is one run of the game: a 10-lap practice by the plain base driver, then qualifying attempts
and test sessions that all load what that practice learned. The next session can be chosen after reading the last one, without a new practice.
  start  drives the practice, then waits for sessions (run it in the background; it ends at "stop", after an hour without a new session, or when the game closes)
  add    adds one session to the running block
           attempt    out lap, warm-up lap, two fast laps on 15 L (--laps 4 --fuel 17: the older form)
           touch      7 laps on 28 L; from lap 3 the options of --alt change lap by lap (--pattern ABABA: B = with them)
  stop   ends the block after the sessions already added
  status what has been added and what has been driven
The base driver's options come from one option file, as for gtr2-event-queue.py; --options adds to them for one session (the challenger, a lever). Practice gets
--practice-options only for what records without driving differently (--optimum-cold-scale saves the tyre temperatures).
There is no --mode: every session is added by hand, one at a time. Starts the game only with "start ... --run".

usage: python -I scripts/gtr2-block.py start base.txt --run
       python -I scripts/gtr2-block.py add attempt --name m1-1 --driver m1
       python -I scripts/gtr2-block.py add touch --name wide15 --alt optimum-wide=1.5 --places 2050-2400 3800-4300 [--pattern BABAB]
       python -I scripts/gtr2-block.py status | stop
Standard library only. Files: scripts/gtr2_ui/runs/block_<time>.jsonl (the sessions), .done (what was driven).
Read the sessions with gtr2-block-report.py."""
import argparse
import importlib.util
import json
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = HERE / "gtr2_ui" / "runs"
CURRENT = RUNS / "block_current.json"
KINDS = {"attempt": (3, 14), "touch": (7, 27)}      # flying laps, FuelSetting (litres - 1)
sys.path.insert(0, str(HERE / "gtr2_driving"))
import fuelbudget  # noqa: E402
import tracks  # noqa: E402


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), HERE / ("%s.py" % name))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def session_args(base, kind, laps, options="", alt=(), pattern="ABABA", offtracks=2, memory="", own=""):
    """The driver's arguments of one session after practice, as gtr2-explore.py --event makes them, with the lap switch for a touch session."""
    explore = load("gtr2-explore")
    paired = explore.load_paired()
    args = explore.drive_args(paired.resolve(explore.BASE, paired.load_models())["options"], explore.STRETCH, "none", (0.0,) * laps, offtracks)
    args += " " + base + (" " + own if own else "") + (" " + options if options else "") + " --optimum-event-load " + (memory or explore.EVENT)
    if kind == "touch":
        args += " --optimum-lap-alt %d:%s" % (laps - len(pattern) + 1, pattern) + "".join(" --optimum-alt-arg " + a for a in alt)
    return args.split()


def current():
    try:
        return json.loads(CURRENT.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise SystemExit("no block on file: start one first")


def lines(path):
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()] if path.exists() else []


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("start")
    p.add_argument("base", type=Path, help="option file of the base driver")
    p.add_argument("--laps", type=int, default=10, help="practice flying laps")
    p.add_argument("--track", choices=tracks.names(), default=tracks.DEFAULT, help="the track (gtr2_driving/tracks.json)")
    p.add_argument("--grip", type=float, default=None, help="a track with its own speed plans: the aimed grip of the one to drive")
    p.add_argument("--path", default="", metavar="FILE", help="drive this path file instead of the track's own, in practice and every session (a new line on trial): a session's memory is of one path")
    p.add_argument("--plan", default="", metavar="FILE", help="with --path: the speed plan that belongs to that path (gtr2-optimum-plan.py writes plan_*.json beside path_*.npz); without it the track's own plan is kept")
    p.add_argument("--run-timeout", type=int, default=0, help="seconds one driver run may take (default: the practice's; raise it for a race stint)")
    p.add_argument("--practice-options", default="", help="for the practice only; must not change the driving (except to provoke an incident on purpose, when what practice learns from one is the question)")
    p.add_argument("--short-practice", action="store_true", help="research only, not the protocol: --laps of 3 to 9, the driver's learning ending on the last of them")
    p.add_argument("--run", action="store_true", help="start the game")
    p = sub.add_parser("add")
    p.add_argument("kind", choices=tuple(KINDS))
    p.add_argument("--name", required=True, help="a short name, for the report and the ledger")
    p.add_argument("--options", default="", help="driver options added to the base for this session")
    p.add_argument("--alt", action="append", default=[], metavar="NAME=VALUE", help="touch: a driver option that changes on the B laps (repeatable)")
    p.add_argument("--places", nargs="+", default=[], metavar="FROM-TO", help="touch: where the lever acts, in metres of the path, each with the stretch after it (past the lap's end when it runs over the line); named before the session, since the best-looking place afterwards proves nothing")
    p.add_argument("--driver", default="", help="attempt: whose attempt it is (m1, challenger), for the report; default: --name")
    p.add_argument("--pattern", default="ABABA", help="touch: the arms of the counted laps, the last ones of the session")
    p.add_argument("--memory", default="", metavar="FILE", help="attempt, touch: load this memory in runs/ instead of the practice's own file: another lesson drawn from the same practice, never one of another event")
    p.add_argument("--laps", type=int, default=0, help="flying laps, the warm-up lap included")
    p.add_argument("--fuel", type=int, default=0, help="FuelSetting, litres - 1")
    sub.add_parser("stop")
    sub.add_parser("status")
    a = ap.parse_args()
    if a.cmd == "start":
        base = " ".join(a.base.read_text(encoding="utf-8").split())
        if "--optimum-learn-laps" not in base:
            raise SystemExit("the option file needs --optimum-learn-laps (a block learns in practice)")
        stamp = time.strftime("%Y%m%d_%H%M%S")
        feed = RUNS / ("block_%s.jsonl" % stamp)
        if a.short_practice:      # the learning ends with the practice, so its memory is saved; sessions after it are as always
            a.practice_options = (a.practice_options + " --optimum-learn-laps %d" % a.laps).strip()
        cmd = [str(HERE / ".venv" / "Scripts" / "python.exe"), "-I", str(HERE / "gtr2-explore.py"), "--kind", "none", "--laps", str(a.laps), "--event", "3", "--event-sessions", "1",
               "--event-feed", str(feed), "--extra=" + (base + " " + a.practice_options).strip(), "--run"]
        own = tracks.driver_options(tracks.get(a.track), a.grip)      # "" at Imola
        if own:
            cmd[-1:-1] = ["--track", a.track] + (["--grip", "%g" % a.grip] if a.grip else [])
        if a.short_practice:
            cmd[-1:-1] = ["--short-practice"]
        if a.plan and not a.path:
            raise SystemExit("--plan goes with --path")
        if a.path:
            if not (HERE.parent / a.path).exists():
                raise SystemExit("--path: no file %s" % a.path)
            put = "--optimum-path " + Path(a.path).as_posix()
            if a.plan:
                if not (HERE.parent / a.plan).exists():
                    raise SystemExit("--plan: no file %s" % a.plan)
                put += " --plan-file " + Path(a.plan).as_posix()
            cmd[-1:-1] = ["--event-alt=" + put, "--event-order", "B"]      # explore adds it to the practice after the track's own path
            own = (own + " " + put).strip()
        if a.run_timeout:
            cmd[-1:-1] = ["--run-timeout", str(a.run_timeout)]
        if not a.run:
            print(subprocess.list2cmdline(cmd))
            print("nothing started (give --run)")
            return 0
        feed.write_text("", encoding="utf-8")
        CURRENT.write_text(json.dumps({"stamp": stamp, "feed": feed.name, "base": base, **({"track": a.track, "own": own} if own else {})}), encoding="utf-8")
        print("block %s: practice of %d laps, then the sessions added with \"add\"" % (stamp, a.laps), flush=True)
        r = subprocess.run(cmd, cwd=str(HERE.parent), check=False)
        CURRENT.unlink(missing_ok=True)
        for q in RUNS.glob("optimum_event_*.json"):      # a second lesson (--memory) ends with its practice, like the first
            q.unlink()
        print("block %s ended, exit %d: %d sessions driven" % (stamp, r.returncode, len(lines(feed.with_name(feed.name + ".done")))), flush=True)
        return r.returncode
    c = current()
    feed = RUNS / c["feed"]
    if a.cmd == "status":
        done = {r["n"]: r for r in lines(feed.with_name(feed.name + ".done"))}
        for n, item in enumerate(lines(feed), 1):
            r = done.get(n)
            print("%2d %-24s %s" % (n, item.get("name", "stop"), "waiting" if r is None else "%s %s %s" % (r["run"], r["outcome"], " ".join("%.2f%s" % (t, "" if ok else "!") for t, ok in r["laps"]))))
        return 0
    if any(x.get("stop") for x in lines(feed)):
        raise SystemExit("this block has been told to stop: nothing added")
    if a.cmd == "stop":
        row = {"stop": True}
    else:
        track = tracks.get(c.get("track", tracks.DEFAULT))
        laps, fuel = a.laps or (track["attempt_laps"] if a.kind == "attempt" else KINDS[a.kind][0]), a.fuel or KINDS[a.kind][1]
        if laps > fuelbudget.laps_possible(fuelbudget.litres(fuel), track["lap_litres"]):
            raise SystemExit("%d laps do not fit %.0f L" % (laps, fuelbudget.litres(fuel)))
        if a.kind == "touch" and (not re.fullmatch("[AB]+", a.pattern) or len(a.pattern) > laps - 1):
            raise SystemExit("--pattern: letters A and B, at most one for each lap after the warm-up lap")
        if a.kind != "touch" and a.alt:
            raise SystemExit("--alt goes with touch")
        if a.kind == "touch" and (not a.places or not a.alt):
            raise SystemExit("touch needs --alt and --places")
        if not all(re.fullmatch(r"\d+(\.\d+)?-\d+(\.\d+)?", q) for q in a.places):
            raise SystemExit("--places: FROM-TO in metres")
        if a.memory and not ((RUNS / a.memory).exists() and (RUNS / a.memory).stat().st_mtime > time.mktime(time.strptime(c["stamp"], "%Y%m%d_%H%M%S"))):
            raise SystemExit("--memory: no file of this block in runs/")
        row = {"name": a.name, "driver": a.driver or a.name, "places": a.places, "kind": a.kind, "options": a.options, "alt": a.alt, "pattern": a.pattern if a.kind == "touch" else "", "laps": laps, "fuel": fuel,
               "args": session_args(c["base"], a.kind, laps, a.options, a.alt, a.pattern, memory=a.memory, own=c.get("own", ""))}
    with feed.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")
    print("added to block %s as session %d: %s" % (c["stamp"], len(lines(feed)), row.get("name", "stop")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
