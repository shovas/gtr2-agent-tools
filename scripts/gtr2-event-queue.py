"""Drive matched practice-and-qualifying events one after another and summarise each (plan M comparisons).

Each option file holds one line of extra driver arguments (one arm of a comparison); the files are driven in the order given, so put
control and candidate in turn. One event = gtr2-explore.py --event: practice (off-tracks allowed, user 2026-12-22; it must drive all its
laps) then qualifying, which must be clean, in one run of the game. After each event a summary of its flying laps (lap 1 of each session left out, the game's own lap times) is printed. Without --run
nothing is started: the commands are printed. It never starts while the game runs, and stops the queue if the game is left open or the
stop file exists (create it to end the queue after the running event, without killing the game).

--practice-only drives the practice alone: the cheap way to measure how often a candidate's practice fails (does not drive all its laps)
before any qualifying is spent on it. --max-voids N stops the queue at the N-th failed practice (the gate has failed).

--alt=OPTIONS --order ABA BAB: an option that acts only in qualifying, compared inside events: the practice and the sessions marked B get it, both arms
load the same practice's memory.

usage: python -I scripts/gtr2-event-queue.py control.txt learner.txt control.txt learner.txt [--mode normal] [--stop-file stop] --run
       python -I scripts/gtr2-event-queue.py --practice-only --max-voids 2 seed5.txt seed6.txt seed7.txt --run
--mode sets the qualifying sessions per event: quick 1, normal 3 (default), full 5 (only when the user asks for it).
Standard library only."""
import argparse
import importlib.util
import json
import statistics
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = HERE / "gtr2_ui" / "runs"
SESSIONS = {"quick": 1, "normal": 3, "full": 5}


def paired():
    spec = importlib.util.spec_from_file_location("paired", HERE / "gtr2-paired.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def command(options, a, n=0):
    if a.practice_only:
        return [str(HERE / ".venv" / "Scripts" / "python.exe"), "-I", str(HERE / "gtr2-explore.py"), "--kind", "none", "--laps", str(a.laps),
                "--offtracks", "6", "--extra=" + options, "--run"]
    return [sys.executable if "venv" in sys.executable.lower() else str(HERE / ".venv" / "Scripts" / "python.exe"), "-I", str(HERE / "gtr2-explore.py"),
            "--kind", "none", "--laps", str(a.laps), "--offtracks", str(a.offtracks), "--event", str(a.quali_laps),
            "--event-sessions", str(SESSIONS[a.mode]), "--event-fuel", str(a.fuel), "--extra=" + options, "--run"] + (["--event-alt=" + a.alt, "--event-order", a.order[n % len(a.order)]] if a.alt else [])


def failed(new):
    """A practice fails when it stopped before its laps were driven (stuck, too many off-tracks) or left no record."""
    for p in new:
        try:
            r = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return True
        o = str(r.get("outcome", ""))
        if "off-track" in o or "stopped" in o:
            return True
    return not new


def game_changed(game):
    """Files of the game's own data left modified (the qualifying fuel setting, after a killed run)."""
    r = subprocess.run(["git", "-C", str(game.GAME), "status", "--porcelain", "--", "GameData"], capture_output=True, text=True, check=False)
    return r.stdout.strip()


def summary(new):
    """The event's runs: the practice (most fuel) and the flying laps of its qualifying sessions, on the game's own clock."""
    runs = []
    for p in sorted(new):
        try:
            runs.append(json.loads(p.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            pass
    if not runs:
        return "no run record"
    practice, quali = runs[0], runs[1:]
    times = [l.get("game_time") or l["time"] for r in quali for l in r.get("laps", [])[1:]]
    count = lambda rs: sum(l.get("track_limits", 0) for r in rs for l in r.get("laps", []))      # apart: only qualifying must be clean
    head = "practice %s: %d laps, %s, track limits %d" % (practice.get("id"), len(practice.get("laps", [])), practice.get("outcome"), count([practice]))
    if not times:
        return head + " | no qualifying laps (void)"
    return head + " | qualifying %d flying laps, mean %.3f, best %.3f, track limits %d" % (len(times), statistics.mean(times), min(times), count(quali))


def arms(new, order):
    """--alt: each qualifying session's letter and its flying laps from lap 2, on the game's own clock."""
    out = []
    for letter, p in zip(order, sorted(new)[1:]):
        try:
            r = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        laps = r.get("laps", [])
        out.append("%s %s: %s, track limits %d" % (letter, r.get("id"), " ".join("%.3f" % (l.get("game_time") or l["time"]) for l in laps[1:]), sum(l.get("track_limits", 0) for l in laps)))
    return " | ".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("options", nargs="+", type=Path, help="option files, driven in this order")
    ap.add_argument("--mode", choices=tuple(SESSIONS), default="normal")
    ap.add_argument("--laps", type=int, default=10, help="practice flying laps")
    ap.add_argument("--quali-laps", type=int, default=3, help="flying laps per qualifying session, the warm-up lap included (matched events for learner changes: 4)")
    ap.add_argument("--fuel", type=int, default=14, help="FuelSetting of qualifying, litres - 1 (matched events for learner changes: 17)")
    ap.add_argument("--offtracks", type=int, default=3, help="a session stops after this many off-tracks")
    ap.add_argument("--practice-only", action="store_true", help="drive practices only; a failure is one that did not drive all its laps")
    ap.add_argument("--max-voids", type=int, default=0, help="--practice-only: stop the queue at this many failed practices (0 = no limit)")
    ap.add_argument("--alt", default="", metavar="OPTIONS", help="driver options for the practice and for the qualifying sessions marked B in --order, so that both arms load one practice's memory")
    ap.add_argument("--order", nargs="+", default=[], metavar="ABA", help="--alt: per event one letter for each qualifying session, taken in turn (ABA BAB)")
    ap.add_argument("--stop-file", type=Path, default=None, help="when this file exists, no further event is started")
    ap.add_argument("--run", action="store_true", help="start the game (only with the user's agreement)")
    a = ap.parse_args()
    try:
        texts = [" ".join(p.read_text(encoding="utf-8").split()) for p in a.options]
    except OSError as e:
        raise SystemExit("option file not read: %s" % e)
    if not all("--optimum-learn-laps" in t for t in texts):
        raise SystemExit("every option file needs --optimum-learn-laps (an event learns in practice)")
    if bool(a.alt) != bool(a.order) or a.alt and (a.practice_only or any(len(o) != SESSIONS[a.mode] or set(o) - set("AB") for o in a.order)):
        raise SystemExit("--alt goes with --order: A and B, one letter for each of the %d qualifying sessions, not with --practice-only" % SESSIONS[a.mode])
    if a.practice_only:
        print("practice screen: %d practices of %d laps, each ending early only when stuck or at 6 off-tracks%s" % (len(texts), a.laps, "; queue ends at %d failures" % a.max_voids if a.max_voids else ""), flush=True)
    else:
        print("event queue (mode %s): %d events, practice %d laps, %d qualifying sessions of %d laps" % (a.mode, len(texts), a.laps, SESSIONS[a.mode], a.quali_laps), flush=True)
    if not a.run:
        for i, (p, t) in enumerate(zip(a.options, texts)):
            print("%s: %s" % (p.name, subprocess.list2cmdline(command(t, a, i))), flush=True)
        print("nothing started (give --run, after the user's agreement)")
        return 0
    game = paired()
    voids = done = 0
    for n, (p, t) in enumerate(zip(a.options, texts), 1):
        if a.stop_file and a.stop_file.exists():
            print("stop file found: queue ended before event %d" % n, flush=True)
            break
        dirty = game_changed(game)
        if dirty:
            print("the game's data files are modified (%s): queue stopped before event %d; restore them first" % (dirty.splitlines()[0].strip(), n), flush=True)
            return 1
        if game.game_running():
            print("GTR2 is running: queue stopped before event %d" % n, flush=True)
            return 1
        before = set(RUNS.glob("run_2*.json"))
        print("event %d %s: started %s" % (n, p.name, time.strftime("%H:%M:%S")), flush=True)
        code = subprocess.run(command(t, a, n - 1), cwd=str(HERE.parent), capture_output=True, text=True, errors="replace", check=False)
        print("event %d %s: ended %s, exit %d" % (n, p.name, time.strftime("%H:%M:%S"), code.returncode), flush=True)
        new = set(RUNS.glob("run_2*.json")) - before
        if a.practice_only:
            bad = failed(new)
            voids, done = voids + bad, done + 1
            print("  %s | practices so far: %d, failed %d" % (summary(new).split(" | ")[0], done, voids), flush=True)
            if a.max_voids and voids >= a.max_voids:
                print("gate failed: %d failed practices; queue ended" % voids, flush=True)
                break
        else:
            print("  " + summary(new), flush=True)
            if a.alt:
                print("  " + arms(new, a.order[(n - 1) % len(a.order)]), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
