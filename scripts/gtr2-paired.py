#!/usr/bin/env python3
"""Paired lap sessions for a comparison of driving models, with a per-session record and a per-model summary.

A model is a codename from scripts/driving_models.json (for example `pursuit`, `designed`): a driver script (the live one or a frozen
copy) plus driver options. Each round runs every model once through `gtr2-lap-check.py`, in an order that rotates by one every round so
each model goes first in turn; reverts the game folder's run-generated files
before each session (the lap check refuses to start with them), and reads the session's signal log (`--sig-log` is added). For each
session it records whether the car spun in the 2570 m bend (yaw rate of 120 deg/s or more inside the box x -560..-470, z -200..10),
the laps through the bend and the worst yaw rate, and appends one JSON line per session to `gtr2_ui/runs/paired.jsonl`. The summary
per arm is the number of sessions with a bend spin and the spin rate per bend lap; a difference needs enough sessions per arm
(eight is the working minimum, see docs/follower-redesign-plan.md).

Usage:
  python -I scripts\\gtr2-paired.py --models pursuit designed --pairs 4 --laps 8
  python -I scripts\\gtr2-paired.py --list                    (the models and what each one is)
  python -I scripts\\gtr2-paired.py ... --dry-run     (prints the planned runs, runs nothing)

Adds only the model's driver options; the layout, car and input are the lap check's defaults for Imola 4Imol with the wheel.
Standard library only.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RUNS = HERE / "gtr2_ui" / "runs"
LAYOUT = "Imola4Imol"      # the lap check's layout (venue + stem); set by --layout, default Imola
GAME = Path(ROOT.parent / "gtr2-agent-tools-game")
PY = HERE / ".venv" / "Scripts" / "python.exe"
BEND = (-560.0, -470.0, -200.0, 10.0)      # x0, x1, z0, z1 of the 2570 m bend box (lap distance about 2400 to 2650 m)
SPIN_DEG_S = 120.0


def bend_metrics(path: Path) -> dict:
    rows = []
    with path.open(encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(line for line in f if not line.startswith("#"))]
    bend = [r for r in rows if BEND[0] <= float(r["x"]) <= BEND[1] and BEND[2] <= float(r["z"]) <= BEND[3]
            and float(r["speed"]) > 5.0 and r["lap"] != "0"]
    laps = sorted(set(r["lap"] for r in bend))
    spin = [r for r in bend if abs(float(r["yawrate"])) >= SPIN_DEG_S]
    return {
        "bend_laps": len(laps),
        "spin": bool(spin),
        "spin_lap": min((r["lap"] for r in spin), default=None),
        "bend_peak_yaw": round(max((abs(float(r["yawrate"])) for r in bend), default=0.0), 1),
        "max_yaw": round(max((abs(float(r["yawrate"])) for r in rows), default=0.0), 1),
    }


def revert_game() -> None:
    subprocess.run(["git", "-C", str(GAME), "checkout", "--", "UserData", "ReplayData"], check=False)
    subprocess.run(["git", "-C", str(GAME), "clean", "-fdq", "--", "UserData", "ReplayData"], check=False)


REFUSALS = ("GTR2 is already running", "uncommitted changes", "nothing was started")


def game_running() -> bool:
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq GTR2.exe", "/NH"], capture_output=True, text=True, check=False).stdout
    return "GTR2.exe" in out


def wait_game_closed(seconds: int = 90) -> bool:
    end = time.time() + seconds
    while game_running():
        if time.time() > end:
            return False
        time.sleep(3)
    return True


MODELS_FILE = HERE / "driving_models.json"


def load_models() -> dict:
    return json.loads(MODELS_FILE.read_text(encoding="utf-8"))["models"]


def resolve(name: str, models: dict, seen: tuple = ()) -> dict:
    """The options and driver of a model, following `extends` (the base's options first, the model's after)."""
    if name in seen:
        raise ValueError("models extend each other in a loop: %s" % " -> ".join(seen + (name,)))
    m = models[name]
    base = resolve(m["extends"], models, seen + (name,)) if m.get("extends") else {"options": "", "driver": "live"}
    return {"options": (base["options"] + " " + m.get("options", "")).strip(), "driver": m.get("driver", base["driver"])}


def driver_path(spec: str) -> str:
    """The driver script for a model's driver spec: "live" is the current scripts/gtr2-drive-lap.py (returned as ""), "frozen:<tag>" is
    the frozen copy, which is verified first (gtr2-pursuit-ref.py check), anything else is a path relative to the repository."""
    if spec in ("", "live"):
        return ""
    if spec.startswith("frozen:"):
        ref = HERE / "gtr2-pursuit-ref.py"
        chk = subprocess.run([sys.executable, "-I", str(ref), "check"], capture_output=True, text=True, check=False)
        if chk.returncode:
            print("the frozen driver failed its check, no session started:\n" + chk.stdout + chk.stderr, file=sys.stderr)
            return ""
        out = subprocess.run([sys.executable, "-I", str(ref), "driver"], capture_output=True, text=True, check=False).stdout.strip()
        return out if Path(out).is_file() else ""
    if spec.startswith("at:"):
        out = subprocess.run([sys.executable, "-I", str(HERE / "gtr2-pursuit-ref.py"), "at", spec[3:]], capture_output=True, text=True, check=False)
        path = out.stdout.strip().splitlines()[-1] if out.stdout.strip() else ""
        if out.returncode or not Path(path).is_file():
            print("no driver for %s: %s" % (spec, out.stderr.strip()), file=sys.stderr)
            return ""
        return path
    p = (ROOT / spec).resolve()
    if not p.is_file():
        print("driver script not found: %s" % p, file=sys.stderr)
        return ""
    return str(p)


def run_session(arm: str, options: str, laps: int, timeout_s: int, n: int = 0, driver: str = "") -> dict:
    sid = "%s_%d_%s" % (arm, n, time.strftime("%Y%m%d%H%M%S"))     # unique id: a result can be traced to its own check output
    rec = {"arm": arm, "options": options, "sid": sid, "n": n, "laps": laps}
    if driver:
        rec["driver"] = driver      # a frozen driver (scripts/gtr2-pursuit-ref.py): the lap check takes it from GTR2_DRIVER_SCRIPT
    closed = wait_game_closed(30)
    if not closed:      # a stalled session can leave the game open: close it with the documented recovery, then check again
        subprocess.run([str(PY), "-I", str(HERE / "gtr2-recover.py"), "--force", "--revert"], cwd=str(ROOT), check=False,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300)
        closed = wait_game_closed(60)
    if not closed:
        rec.update(seconds=0, error="infrastructure: GTR2 still running 90 s after the previous session; session not started", infra=True)
        return rec
    revert_game()
    drive = "--session-laps %d --total %d %s --sig-log" % (laps, 130 * laps + 200, options)
    before = set(RUNS.glob("signals_*.csv"))
    out_path = RUNS / ("paired_%s.out" % sid)
    t0 = time.time()
    with out_path.open("w", encoding="utf-8") as out:
        subprocess.run([str(PY), "-I", str(HERE / "gtr2-lap-check.py"), LAYOUT, "--car", "gt/maserati_mc12", "--input", "wheel",
                        "--timeout", str(timeout_s), "--drive-args=" + drive], cwd=str(ROOT), check=False,
                       stdout=out, stderr=subprocess.STDOUT, env=({**os.environ, "GTR2_DRIVER_SCRIPT": driver} if driver else None))
    rec.update(seconds=round(time.time() - t0), check_output=out_path.name)
    drive_log = RUNS / "lap_drive.log"      # the next session overwrites it: keep this session's copy so a failure keeps its trace and place
    if drive_log.exists():
        try:
            (RUNS / ("paired_%s.drive.log" % sid)).write_bytes(drive_log.read_bytes())
            rec["drive_log"] = "paired_%s.drive.log" % sid
        except OSError:
            pass
    text = out_path.read_text(encoding="utf-8", errors="replace")
    refusal = next((ln for ln in text.splitlines() if any(r in ln for r in REFUSALS)), None)
    new = sorted(set(RUNS.glob("signals_*.csv")) - before, key=lambda p: p.stat().st_mtime)
    stall = next((ln.strip() for ln in text.splitlines() if "stopped moving" in ln or "lap not completed" in ln), None)
    driver_exc = next((ln.strip() for ln in text.splitlines() if re.search(r"(Traceback|AttributeError|NameError|TypeError|KeyError|ValueError|IndexError|ZeroDivisionError)", ln)), None)
    if driver_exc:      # a Python exception in the driver is our bug, not the controller: infrastructure, not a driving stall
        rec.update(error="infrastructure: driver exception: " + driver_exc[:200], infra=True)
        stall = None
    if stall:
        rec["outcome"] = "stall"      # a driving failure (the car stopped), not an infrastructure failure: it counts against the controller
        rec["stall"] = stall
    if refusal:
        rec.update(error="infrastructure: lap check refused to start: " + refusal.strip(), infra=True)
    elif new:
        rec.update(bend_metrics(new[-1]))
        rec["signals"] = new[-1].name
    else:
        rec.update(error="no signal log written (the session did not reach the driver's end; see check_output)", infra=True)
    return rec


def flying_laps(signals: str) -> list[float]:
    """Durations of the flying laps of a session (the out lap and a last partial lap left out), from its signal log."""
    rows = [r for r in csv.reader(l for l in (RUNS / signals).open(encoding="utf-8", errors="replace") if not l.startswith("#"))]
    if len(rows) < 2:
        return []
    h = rows[0]
    ti, li = h.index("t"), h.index("lap")
    first: dict[int, float] = {}
    for r in rows[1:]:
        try:
            first.setdefault(int(r[li]), float(r[ti]))
        except (ValueError, IndexError):
            continue
    ks = sorted(first)
    return [round(first[b] - first[a], 2) for a, b in zip(ks[1:], ks[2:])]      # lap 1 is the out lap; the last lap has no end stamp


def screen(a, models: dict, res: dict, paths: dict, log: Path) -> int:
    """One session per candidate against one session of the base (the first model), then a second session only for a candidate that is clean
    and faster by --min-gain on the mean of its flying laps (--confirm). A queue of candidates runs unattended; --stop-after-failures
    consecutive driving failures end it early. The gate is on pace only: reliability is read from the session itself (clean or not)."""
    base, cands = a.models[0], a.models[1:]
    rows, fails = [], 0
    # Every session rewrites the learned grip map, so a later session of the queue would start from a map the earlier ones changed (a bias
    # against every candidate that runs after the base). Screening restores the map to its state at the start of the queue before each session.
    map_file = HERE / "gtr2_driving" / "learned" / "4imol_gt_maserati_mc12.json"
    map_snap = map_file.read_bytes() if (map_file.exists() and not a.no_map_restore) else None
    def one(m: str, n: int) -> dict:
        if map_snap is not None:
            map_file.write_bytes(map_snap)
        rec = run_session(m, res[m]["options"], a.laps, a.timeout, n, paths.get(res[m]["driver"], ""))
        rec["model"] = m
        laps = flying_laps(rec["signals"]) if rec.get("signals") else []
        rec["flying"] = laps
        rec["clean"] = bool(laps) and not rec.get("stall") and not rec.get("infra")
        rec["mean"] = round(sum(laps) / len(laps), 2) if rec["clean"] and laps else None
        with log.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
        print("%d %s: %s" % (n, m, ("clean, flying mean %.2f s over %d laps" % (rec["mean"], len(laps))) if rec["clean"] else ("FAILED: %s" % (rec.get("stall") or rec.get("error") or "no laps"))), flush=True)
        return rec
    ref = one(base, 1)
    tries = 0
    while not ref["clean"] and tries < a.base_retries and not ref.get("infra"):
        # the x -888 bend fails in the first flying lap in about 1 of 4 sessions even for the base (2026-12-03): a failed base is rerun
        # (each failure ends its session at the first off-track, a few minutes) instead of ending the queue
        tries += 1
        print("the base session failed at an off-track: rerunning it (%d of %d)" % (tries, a.base_retries), flush=True)
        ref = one(base, 1)
    if not ref["clean"]:
        print("the base session was not clean: screening against it is meaningless; stopping", flush=True)
        return 1
    n = 1
    for m in cands:
        n += 1
        r = one(m, n)
        fails = 0 if r["clean"] else fails + 1
        gain = round(ref["mean"] - r["mean"], 2) if r["clean"] else None
        verdict = "failed" if not r["clean"] else ("faster by %.2f s" % gain if gain >= a.min_gain else "no gain (%.2f s)" % gain)
        if r["clean"] and gain >= a.min_gain and a.confirm:
            n += 1
            r2 = one(m, n)
            if r2["clean"]:
                both = round(ref["mean"] - (r["mean"] + r2["mean"]) / 2.0, 2)
                verdict = "confirmed, faster by %.2f s over two clean sessions" % both if both >= a.min_gain else "confirm session gain only %.2f s" % both
            else:
                verdict = "second session FAILED: not reliable"
        rows.append((m, verdict))
        if fails >= a.stop_after_failures:
            print("%d failures in a row: queue stopped" % fails, flush=True)
            break
    print("\nbase %s: flying mean %.2f s\n%s" % (base, ref["mean"], "\n".join("  %-60s %s" % row for row in rows)), flush=True)
    return 0


def summarise(recs: list[dict]) -> str:
    out = []
    for arm in sorted(set(r["arm"] for r in recs)):
        rs = [r for r in recs if r["arm"] == arm and "bend_laps" in r]
        spins = sum(1 for r in rs if r["spin"])
        laps = sum(r["bend_laps"] for r in rs)
        infra = sum(1 for r in recs if r["arm"] == arm and r.get("infra"))
        out.append("arm %s: %d sessions with a bend log, %d spins, %d bend laps, spin rate per bend lap %s; %d infrastructure failures (not counted)"
                   % (arm, len(rs), spins, laps, ("%.0f%%" % (100.0 * spins / laps)) if laps else "n/a", infra))
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description="Paired lap sessions of named driving models with bend-spin records.")
    ap.add_argument("--models", nargs="+", help="model codenames to compare, from scripts/driving_models.json (two or more)")
    ap.add_argument("--list", action="store_true", help="list the models and exit")
    ap.add_argument("--pairs", type=int, default=4, help="number of rounds; each round runs every model once (default 4)")
    ap.add_argument("--laps", type=int, default=10, help="timed (flying) laps per session (default 10, the acceptance gate: one session of 10 flying laps, all clean)")
    ap.add_argument("--timeout", type=int, default=1600, help="seconds allowed per session (default 1600: the out lap about 165 s plus 10 flying laps of about 120 s)")
    ap.add_argument("--dry-run", action="store_true", help="print the planned sessions and do nothing else")
    ap.add_argument("--log", default="paired.jsonl", help="records file in gtr2_ui/runs (default paired.jsonl; smoke tests use their own file so they never mix into the comparison)")
    ap.add_argument("--layout", default="Imola4Imol", help="layout for the lap check, venue plus stem (default Imola4Imol; e.g. Donington4Donington)")
    ap.add_argument("--screen", action="store_true", help="screening mode: the first model is the base, the others are candidates; one session each (the gate, user rule 2026-12-03: one session of 10 flying laps, all clean, mean at least --min-gain under the base; no confirmation session unless --confirm is given). Reads the flying-lap mean from the signal log")
    ap.add_argument("--min-gain", type=float, default=0.1, help="--screen: the mean flying-lap gain over the base that counts as faster, seconds (default 0.1, user rule 2026-12-02)")
    ap.add_argument("--no-map-restore", action="store_true", help="--screen: do NOT restore the learned grip map before each session (by default every session starts from the map as it was at the start of the queue, so the order of the sessions does not bias the comparison)")
    ap.add_argument("--confirm", action="store_true", help="--screen: opt-in only (off by default since 2026-12-03): run a second session of a candidate that passed the gate")
    ap.add_argument("--base-retries", type=int, default=2, help="--screen: rerun a base session that went off track up to this many times before the queue stops (default 2: the x -888 bend fails about 1 session in 4 even for the base)")
    ap.add_argument("--stop-after-failures", type=int, default=3, help="--screen: stop the queue after this many failed candidate sessions in a row")
    ap.add_argument("--queue", help="a JSON file with the screening run so it can be left unattended: {\"base\": model, \"candidates\": [models], \"laps\": 10, \"min_gain\": 0.1, \"confirm\": false, \"stop_after_failures\": 3, \"log\": file}")
    a = ap.parse_args()
    global LAYOUT
    LAYOUT = a.layout
    if a.queue:
        q = json.loads(Path(a.queue).read_text(encoding="utf-8"))
        a.screen = True
        a.models = [q["base"]] + list(q["candidates"])
        a.laps = q.get("laps", a.laps)
        a.min_gain = q.get("min_gain", a.min_gain)
        a.confirm = q.get("confirm", a.confirm)
        a.stop_after_failures = q.get("stop_after_failures", a.stop_after_failures)
        a.base_retries = q.get("base_retries", a.base_retries)
        a.log = q.get("log", a.log)
    models = load_models()
    if a.list:
        for name in models:
            r = resolve(name, models)
            print("%-16s driver %-40s options %s\n%-16s %s" % (name, r["driver"], r["options"] or "(none)", "", models[name].get("note", "")))
        return 0
    if not a.models or len(a.models) < 2:
        print("give two or more models with --models (see --list)", file=sys.stderr)
        return 1
    unknown = [m for m in a.models if m not in models]
    if unknown:
        print("unknown model(s): %s (see --list)" % ", ".join(unknown), file=sys.stderr)
        return 1
    res = {m: resolve(m, models) for m in a.models}
    if a.screen:
        if a.dry_run:
            for n, m in enumerate(a.models, 1):
                print("%d %s %s: --session-laps %d %s --sig-log" % (n, "base" if n == 1 else "candidate", m, a.laps, res[m]["options"]))
            print("one session each; a candidate with a clean mean at least %.2f s under the base%s" % (a.min_gain, " gets a second session" if a.confirm else ""))
            return 0
        if not PY.exists():
            print("scripts\\.venv is missing: run gtr2-setup.py first", file=sys.stderr)
            return 1
        RUNS.mkdir(parents=True, exist_ok=True)
        paths = {d: driver_path(d) for d in {res[m]["driver"] for m in a.models} if d not in ("", "live")}
        if not all(paths.values()):
            return 1
        return screen(a, models, res, paths, RUNS / a.log)
    plan = []
    for i in range(a.pairs):
        k = i % len(a.models)
        for m in a.models[k:] + a.models[:k]:
            plan.append((m, res[m]["options"], res[m]["driver"]))
    if a.dry_run:
        for n, (arm, opts, drv) in enumerate(plan, 1):
            print("%d %s: --session-laps %d %s --sig-log%s" % (n, arm, a.laps, opts, ("  [driver %s]" % drv) if drv else ""))
        print("%d sessions; each reverts the game folder first" % len(plan))
        return 0
    if not PY.exists():
        print("scripts\\.venv is missing: run gtr2-setup.py first", file=sys.stderr)
        return 1
    log = RUNS / a.log
    RUNS.mkdir(parents=True, exist_ok=True)
    recs = []
    paths = {}
    for drv in {d for _, _, d in plan if d not in ("", "live")}:
        paths[drv] = driver_path(drv)
        if not paths[drv]:
            return 1
    for n, (arm, opts, drv) in enumerate(plan, 1):
        rec = run_session(arm, opts, a.laps, a.timeout, n, paths.get(drv, ""))
        rec["model"] = arm
        recs.append(rec)
        with log.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
        print("%d %s: %s" % (n, arm, ("spin in lap %s" % rec.get("spin_lap")) if rec.get("spin") else
                                     ("no spin" if "bend_laps" in rec else rec.get("error", ""))), flush=True)
    print(summarise(recs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
