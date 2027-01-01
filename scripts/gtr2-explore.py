r"""One exploration session for step 2 of docs/third-model-plan.md: provoke slides in one stretch of a corner, a pedal level per flying
lap (gtr2_driving/horizon/provoke.py), with the full-rate log on. Off-tracks are expected, the session stops after --offtracks of
them, and it never counts as evaluation. The learned grip map and the game folder are put back afterwards.

WITHOUT --run NOTHING IS STARTED: the plan is printed. An exploration session needs the user's agreement first.

Modes (docs/execution-modes.md) set the levels: quick 3 flying laps, normal 5, full 7 (full only on the user's request). A game
session takes minutes in every mode (about 165 s for the out lap and 120 s per flying lap).

Standard library only.

Usage:  scripts\.venv\Scripts\python.exe -I scripts\gtr2-explore.py [--mode quick|normal|full] [--kind power|brake]
            [--stretch FROM TO] [--offtracks N] [--run]
"""
import argparse
import importlib.util
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "gtr2_driving"))
from horizon import provoke  # noqa: E402
import tracks  # noqa: E402

def fuel_check(args, lap=None):
    """Plan 12 section 59: refuse a session the fuel cannot finish (2026-12-17: a 20-lap practice on 50 L ran dry on lap 14)."""
    import re
    import fuelbudget
    sys.path.insert(0, str(HERE / "gtr2_ui"))
    import diag
    hdc = diag.game_root() / "GameData/Teams/GT/Maserati MC12 Teams/MC12_Pirelli.hdc"
    try:
        setting = int(re.search(rb"^FuelSetting=(\d+)", hdc.read_bytes(), re.M).group(1))
    except (OSError, AttributeError):
        print("fuel budget: FuelSetting not read from %s; not checked" % hdc.name, flush=True)
        return
    plan = [("practice" if args.event else "session", setting, args.laps or (args.learn_trial and 10) or 0)]
    if args.event:
        plan += [("qualifying", args.event_fuel if args.event_fuel is not None else setting, args.event)]
    for name, s, laps in plan:
        lap_ = lap or fuelbudget.LAP
        have, can = fuelbudget.litres(s), fuelbudget.laps_possible(fuelbudget.litres(s), lap_)
        print("fuel budget: %s %d laps on %.0f L (FuelSetting %d): %d possible, %.1f L needed" % (name, laps, have, s, can, fuelbudget.needed(laps, lap_)), flush=True)
        if laps > can:
            raise SystemExit("fuel budget: %s of %d laps does not fit %.0f L (%d laps at most); split it into sessions or raise FuelSetting" % (name, laps, have, can))


BASE = "sv2gowo-sss0"      # sv2gowo with speed sensitive steering off (2026-12-06), see driving_models.json
STRETCH = (2600.0, 2690.0)      # Imola, apex and exit of the slow right-hander at about 2624 m (16 m/s)
LEVELS = {"power": {"quick": (0.6, 0.8, 1.0), "normal": (0.5, 0.65, 0.8, 0.9, 1.0), "full": (0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0)},
          "brake": {"quick": (0.0, 0.2, 0.35), "normal": (0.0, 0.1, 0.2, 0.3, 0.4), "full": (0.0, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5)},
          "none": {"quick": (0.0, 0.0), "normal": (0.0, 0.0, 0.0), "full": (0.0,) * 5}}      # "none": no provocation, only flying laps (a check of the setup with the full-rate log); the values are unused
SEQUENCE = "sequence_memory.npz"      # in gtr2_ui/runs: the memory of one learning and trial sequence
EVENT = "optimum_event.json"      # in gtr2_ui/runs: what optimum learned in the practice of one event (--event)


def load_paired():
    spec = importlib.util.spec_from_file_location("paired", HERE / "gtr2-paired.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def drive_args(options, stretch, kind, levels, offtracks, shadow=False, control=False, pedals=False, grips=None):
    """the driver's arguments; the later --follower and --stop-after-offtracks replace the base model's."""
    laps = len(levels)
    if kind == "none":
        return ("--session-laps %d --total %d %s --follower horizon --stop-after-offtracks %d --sig-log%s"
                % (laps, 130 * laps + 200, options, offtracks, ((" --horizon-steer --horizon-pedals" if pedals else " --horizon-steer") if control else (" --shadow" if shadow else "")) + ((" --horizon-grips " + " ".join(str(g) for g in grips)) if grips and (control or shadow) else "")))
    return ("--session-laps %d --total %d %s --follower horizon --stop-after-offtracks %d --provoke %g %g --provoke-kind %s --provoke-levels %s --sig-log"
            % (laps, 130 * laps + 200, options, offtracks, stretch[0], stretch[1], kind, " ".join("%g" % v for v in levels)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", choices=("quick", "normal", "full"), default="normal")
    ap.add_argument("--kind", choices=("power", "brake", "none"), default="power", help="none: flying laps only, no provocation")
    ap.add_argument("--stretch", type=float, nargs=2, default=list(STRETCH), metavar=("FROM", "TO"), help="lap distance, metres")
    ap.add_argument("--offtracks", type=int, default=3, help="the session stops after this many off-tracks")
    ap.add_argument("--laps", type=int, default=0, help="--kind none: the number of flying laps instead of the mode's (a data session of ordinary driving)")
    ap.add_argument("--shadow", action="store_true", help="--kind none: also run the horizon controller in shadow mode (step 6 of docs/third-model-plan.md): its own process, nothing reaches the car")
    ap.add_argument("--control", action="store_true", help="--kind none: step 7 of docs/third-model-plan.md: the horizon controller steers the flying laps (the driver keeps the pedals and takes the steering back when it must); a stop condition (--offtracks) is mandatory as always")
    ap.add_argument("--grips", type=float, nargs="+", default=None, help="--control: the grip scales the controller plans under (default 0.85 0.7)")
    ap.add_argument("--pedals", action="store_true", help="--control: the controller also drives the throttle and the brake (step 8)")
    ap.add_argument("--learn-trial", type=int, default=0, metavar="LAPS", help="--control: one learning and trial sequence (docs/session-handoff.md 0a): a learning session of --laps (10) flying laps, back to the main menu, a trial session of LAPS flying laps with the learned memory; the memory is removed at the end whatever happens")
    ap.add_argument("--event", type=int, default=0, metavar="LAPS", help="--kind none, for optimum (plan L, Q-min): one event in one run of the game: practice of --laps (10) flying laps (it may leave the track, user 2026-12-22, but must drive them all), then --event-sessions qualifying sessions of LAPS flying laps that start with what practice learned; the memory is removed at the end whatever happens")
    ap.add_argument("--event-practice-offtracks", type=int, default=6, help="--event: the practice stops after this many off-tracks; fewer never void it (user 2026-12-22: only qualifying must be clean)")
    ap.add_argument("--event-sessions", type=int, default=5, help="--event: the number of qualifying sessions")
    ap.add_argument("--event-fuel", type=int, default=None, metavar="SETTING", help="--event: FuelSetting (litres - 1) of the qualifying sessions; default: as in practice")
    ap.add_argument("--event-feed", default="", metavar="FILE", help="--event: a block; after practice the sessions are the lines of this file, read as they are added (written by gtr2-block.py) instead of --event-sessions equal ones")
    ap.add_argument("--short-practice", action="store_true", help="--event, research only (the maturity experiment), not the protocol: a practice of 3 to 9 flying laps; --extra must end the driver's learning on the same lap (--optimum-learn-laps), or nothing would be saved")
    ap.add_argument("--event-alt", default="", metavar="OPTIONS", help="--event: driver options the practice also gets and, of the qualifying sessions, only those marked B in --event-order: both arms load one practice's memory")
    ap.add_argument("--event-order", default="", metavar="ABA", help="--event-alt: one letter for each qualifying session, A without the options, B with them")
    ap.add_argument("--extra", default="", help="more driver arguments, appended last so they win (the rate options of docs/horizon-human-model-program.md, e.g. \"--loop-hz 0 --axis-hz 0 --horizon-hz 25\" for the old 43 Hz loop; every session with --follower horizon now defaults to 100 Hz)")
    ap.add_argument("--track", choices=tracks.names(), default=tracks.DEFAULT, help="the track (gtr2_driving/tracks.json)")
    ap.add_argument("--grip", type=float, default=None, help="a track with its own speed plans: the aimed grip of the one to drive (default: the table's)")
    ap.add_argument("--run-timeout", type=int, default=0, help="seconds one driver run may take (default: 130 a flying lap of --laps, plus 500)")
    ap.add_argument("--run", action="store_true", help="start the game session (only with the user's agreement)")
    args = ap.parse_args()
    levels = LEVELS[args.kind][args.mode]
    if args.learn_trial:
        if args.kind != "none" or not args.control or args.pedals or args.offtracks != 1:
            raise SystemExit("--learn-trial goes with --kind none --control --offtracks 1, without --pedals")
        args.laps = args.laps or 10
        if args.laps < 10:
            raise SystemExit("a learning session is at least 10 clean flying laps in a row")
    if args.event:
        if args.kind != "none" or args.control or args.shadow or args.learn_trial or "--optimum-learn-laps" not in args.extra:
            raise SystemExit("--event goes with --kind none and an --extra that has --optimum-learn-laps, without --control, --shadow or --learn-trial")
        args.laps = args.laps or 10
        words = args.extra.split()
        learn = [words[i + 1] for i, w in enumerate(words[:-1]) if w == "--optimum-learn-laps"]      # the last one wins in the driver
        if args.short_practice and (not 3 <= args.laps < 10 or not learn or learn[-1] != str(args.laps)):
            raise SystemExit("--short-practice: 3 to 9 flying laps, and --optimum-learn-laps in --extra must end on the same number")
        if (args.laps < 10 and not args.short_practice) or args.event < 1 or args.event_sessions < 1 or (args.event_fuel is not None and not 1 <= args.event_fuel <= 99):
            raise SystemExit("--event: practice is at least 10 flying laps in a row, at least one qualifying session of one lap, FuelSetting 1 to 99")
    if args.short_practice and not args.event:
        raise SystemExit("--short-practice goes with --event")
    if bool(args.event_alt) != bool(args.event_order) or args.event_order and (not args.event or len(args.event_order) != args.event_sessions or set(args.event_order) - set("AB")):
        raise SystemExit("--event-alt goes with --event and an --event-order of A and B, one letter for each qualifying session")
    track = tracks.get(args.track)
    own = tracks.driver_options(track, args.grip)      # "" at Imola
    if own and args.kind != "none" and tuple(args.stretch) == STRETCH:
        raise SystemExit("--stretch is in Imola's metres: give this track's")
    if own and (args.control or args.shadow):
        raise SystemExit("--control and --shadow use Imola's fitted path: not at another track")
    fuel_check(args, track["lap_litres"])
    if args.laps:
        if args.kind != "none":
            raise SystemExit("--laps goes with --kind none")
        levels = (0.0,) * args.laps
    if args.kind != "none":
        provoke.Provoker(args.stretch[0], args.stretch[1], args.kind, levels)      # refuses a bad plan before anything else
    if args.offtracks < 1:
        raise SystemExit("--offtracks must be at least 1: every exploration session needs a stop condition")
    paired = load_paired()
    drive = drive_args(paired.resolve(BASE, paired.load_models())["options"], args.stretch, args.kind, levels, args.event_practice_offtracks if args.event else args.offtracks, args.shadow and args.kind == "none", args.control and args.kind == "none", args.pedals, args.grips)
    trial = ""
    if args.learn_trial:
        trial = drive_args(paired.resolve(BASE, paired.load_models())["options"], args.stretch, args.kind, (0.0,) * args.learn_trial, args.offtracks, False, True, False, args.grips) + " --horizon-predict-pedal --horizon-choose --gm-wide-outside --horizon-trial" + SEQUENCE
        drive += " --horizon-predict-pedal --horizon-choose --gm-wide-outside --horizon-learn" + SEQUENCE
    if args.extra:
        drive += " " + args.extra
        trial += (" " + args.extra) if trial else ""
    if own:      # after the model's options, which name Imola's files
        drive += " " + own
        trial += (" " + own) if trial else ""
    if args.event:
        trial = drive_args(paired.resolve(BASE, paired.load_models())["options"], args.stretch, args.kind, (0.0,) * args.event, args.offtracks) + " " + args.extra + ((" " + own) if own else "") + " --optimum-event-load " + EVENT
        drive += (" " + args.event_alt if args.event_alt else "") + " --optimum-event-save " + EVENT
    if args.kind == "none":
        print("plain session (mode %s): %d flying laps, no provocation; stops after %d off-track(s) or the end" % (args.mode, len(levels), args.offtracks))
    else:
        print("exploration (mode %s): %s provocation at %g to %g m, levels %s over %d flying laps; stops after %d off-track(s) or the end"
              % (args.mode, args.kind, args.stretch[0], args.stretch[1], " ".join("%g" % v for v in levels), len(levels), args.offtracks))
    if not args.run:
        print("driver arguments: %s" % drive)
        if trial:
            print("trial arguments: %s" % trial)
        if args.event_alt:
            print("qualifying sessions %s, B with: %s" % (args.event_order, args.event_alt))
        print("nothing started (give --run, after the user's agreement)")
        return 0
    if paired.game_running():
        raise SystemExit("GTR2 is already running: nothing started")
    dirty = subprocess.run(["git", "-C", str(paired.GAME), "status", "--porcelain", "--", "UserData", "ReplayData"], capture_output=True, text=True, check=True).stdout
    if dirty.strip():
        raise SystemExit("the game folder has uncommitted UserData or ReplayData changes: nothing started")
    stamp = time.strftime("%Y%m%d_%H%M%S")
    learned = tracks.memory_file(track)
    keep = learned.with_name(learned.name + ".explore_%s.bak" % stamp)
    had = learned.exists()
    if had:
        shutil.copyfile(learned, keep)
    runs = HERE / "gtr2_ui" / "runs"
    before = set(runs.glob("signals_*.csv")) | set(runs.glob("full_*.csv"))
    out = runs / ("explore_%s.out" % stamp)
    laps = len(levels)
    for name in (SEQUENCE, SEQUENCE + ".choose.json", EVENT):
        (runs / name).unlink(missing_ok=True)      # nothing of an earlier sequence
    for old in list(runs.glob("lap_drive_trial*.log")) + [runs / "lap_drive_learning.log"]:
        old.unlink(missing_ok=True)
    if args.learn_trial or args.event:
        learned.unlink(missing_ok=True)      # nor the driver's stored grip map: it starts empty, the trial loads what this learning session wrote, and the stored file is put back below
    try:
        print("starting; live output in %s" % out.name, flush=True)
        with out.open("w", encoding="utf-8") as f:
            code = subprocess.run([str(paired.PY), "-I", str(HERE / "gtr2-lap-check.py"), paired.LAYOUT if not own else track["layout"], "--car", "gt/maserati_mc12", "--input", "wheel",
                                   "--timeout", str(args.run_timeout or 130 * laps + 500), "--drive-args=" + drive] + (["--trial-args=" + trial, "--learn-laps", str(laps)] if trial else []) + (["--learn-judge", "completed", "--trials", str(args.event_sessions)] + (["--trial-fuel", str(args.event_fuel)] if args.event_fuel is not None else []) + (["--trial-alt=" + args.event_alt, "--trial-order", args.event_order] if args.event_alt else []) + (["--trial-feed", args.event_feed] if args.event_feed else []) if args.event else []), cwd=str(HERE.parent), stdout=f, stderr=subprocess.STDOUT, check=False).returncode
    finally:
        for name in (SEQUENCE, SEQUENCE + ".choose.json", EVENT):
            (runs / name).unlink(missing_ok=True)      # the sequence is over or void: its memory ends with it
        if args.learn_trial and learned.exists():
            shutil.copyfile(learned, runs / "sequence_driver_map.json")      # what the sequence learned, for reading only: nothing loads it
        if args.learn_trial or args.event:
            learned.unlink(missing_ok=True)
        if had:
            shutil.copyfile(keep, learned)
        closed = paired.wait_game_closed(60)
        if closed:
            paired.revert_game()
        print("learned map put back; game folder %s" % ("reverted" if closed else "NOT reverted: GTR2 is still running"), flush=True)
    new = sorted(p.name for p in (set(runs.glob("signals_*.csv")) | set(runs.glob("full_*.csv"))) - before)
    drive_log = runs / "lap_drive.log"
    events = []
    if drive_log.exists():
        shutil.copyfile(drive_log, runs / ("explore_%s.drive.log" % stamp))
        events = [ln for ln in drive_log.read_text(encoding="utf-8", errors="replace").splitlines() if ln.startswith("PROVOKE")]
    if trial:      # the practice and each trial session keep their own log
        for src in [runs / "lap_drive_learning.log"] + sorted(runs.glob("lap_drive_trial*.log")):
            if src.exists():
                shutil.copyfile(src, runs / ("explore_%s.%s.log" % (stamp, src.stem[len("lap_drive_"):])))
    with (runs / "explore.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({**({"track": args.track} if own else {}), "stamp": stamp, "mode": args.mode, "kind": args.kind, "stretch": args.stretch, "levels": levels,
                            "lap_check": code, "logs": new, "events": events}) + "\n")
    print("\n".join(events) or "no provocation events")
    print("logs: %s; lap check returned %d (off-tracks are expected and do not count)" % (", ".join(new) or "none", code))
    return 0 if new else 1


if __name__ == "__main__":
    sys.exit(main())
