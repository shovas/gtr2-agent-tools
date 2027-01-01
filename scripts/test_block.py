"""Offline tests of the block runner (gtr2-block.py) and of the session list the lap check reads (fed_sessions). No game is started.

usage: scripts/.venv/Scripts/python.exe -I scripts/test_block.py
Needs a configured game folder (gtr2-tools.json), as the lap check does when it is loaded. Writes only to a temporary folder."""
import importlib.util
import json
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "gtr2_ui"))
FAILED = []


def check(name, ok, detail=""):
    print("%s %s%s" % ("ok  " if ok else "FAIL", name, ": " + str(detail) if detail and not ok else ""))
    if not ok:
        FAILED.append(name)


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), HERE / (name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def report():
    """The corner-by-corner comparison of the report: a driver that loses one corner for certain is named even when it wins the lap."""
    import contextlib
    import io
    rep = load("gtr2-block-report")
    a = [[10.0, 20.0, 30.0], [10.02, 20.02, 30.02], [9.98, 19.98, 29.98]]
    b = [[10.10, 19.70, 30.01], [10.12, 19.72, 30.03], [10.08, 19.68, 29.99]]
    with contextlib.redirect_stdout(io.StringIO()) as text:
        d = rep.sections({"m1": a, "challenger": b, "one lap only": a[:1]}, [0.0, 100.0, 200.0, 300.0])
    check("sections: difference by region", list(d) == ["challenger"] and [round(float(x), 2) for x in d["challenger"][0]] == [0.10, -0.30, 0.01], text.getvalue())
    check("sections: names only the region that is lost for certain", "LOSES at 0-100 m:" in text.getvalue(), text.getvalue())


def main():
    report()
    lap = load("gtr2-lap-check")
    with tempfile.TemporaryDirectory() as d:
        feed, drove = Path(d) / "block.jsonl", []

        def drive(args, fuel):
            drove.append((args, fuel))
            if len(drove) == 1:      # a session added while one drives is taken next
                with feed.open("a", encoding="utf-8") as f:
                    f.write(json.dumps({"name": "two", "args": ["b"], "fuel": 27}) + "\n")
            return {"outcome": "completed", "session_laps": [{"time": 105.5, "clean": True}]}, ""

        feed.write_text(json.dumps({"name": "one", "args": ["a"], "fuel": 14}) + "\n", encoding="utf-8")

        def later():      # ... and one added while the block waits
            time.sleep(0.3)
            with feed.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"name": "three", "args": ["c"], "fuel": 14}) + "\n" + json.dumps({"stop": True}) + "\n" + json.dumps({"name": "never", "args": ["x"], "fuel": 14}) + "\n")
        threading.Thread(target=later).start()
        result, message = lap.fed_sessions(feed, drive, lambda: True, {"outcome": "practice"}, wait=5.0, sleep=0.02)
        check("sessions are driven in order, also those added meanwhile, until the stop line", drove == [(["a"], 14), (["b"], 27), (["c"], 14)], drove)
        check("the last session's result comes back", result["outcome"] == "completed" and message == "")
        rows = [json.loads(x) for x in (Path(d) / "block.jsonl.done").read_text(encoding="utf-8").splitlines()]
        check("one line per finished session", [(r["n"], r["name"], r["laps"]) for r in rows] == [(1, "one", [[105.5, True]]), (2, "two", [[105.5, True]]), (3, "three", [[105.5, True]])], rows)
        feed.write_text("", encoding="utf-8")
        t = time.time()
        r = lap.fed_sessions(feed, drive, lambda: True, {"outcome": "practice"}, wait=0.2, sleep=0.02)
        check("without a new session the block ends by itself", r == ({"outcome": "practice"}, "") and time.time() - t < 2.0, r)
        r = lap.fed_sessions(feed, drive, lambda: False, {"outcome": "practice"}, wait=5.0, sleep=0.02)
        check("a closed game ends the block with a message", r[0] is None and "closed" in r[1], r)
        feed.write_text(json.dumps({"name": "bad", "args": [], "fuel": 14}) + "\n" + json.dumps({"name": "after", "args": [], "fuel": 14}) + "\n", encoding="utf-8")
        n = []
        r = lap.fed_sessions(feed, lambda a, f: (n.append(1), (None, "could not get into the car"))[1], lambda: True, {}, wait=1.0, sleep=0.02)
        check("a session that never started stops the block", len(n) == 1 and r[1] == "could not get into the car", r)
    block = load("gtr2-block")
    base = "--optimum-learn-laps 10 --optimum-wide 1.0"
    last = lambda args, name: args[len(args) - args[::-1].index(name)]      # the later of two equal options wins
    a = block.session_args(base, "attempt", 3)
    check("an attempt: its laps, the base options, the practice memory, no lap switch", last(a, "--session-laps") == "3" and last(a, "--stop-after-offtracks") == "2" and a[-2] == "--optimum-event-load" and "--optimum-lap-alt" not in a, a[-8:])
    a = block.session_args(base, "touch", 7, alt=["optimum-wide=1.5"], pattern="BABAB")
    check("a touch session: the pattern on its last laps, the option on B", a[a.index("--optimum-lap-alt") + 1] == "3:BABAB" and a[a.index("--optimum-alt-arg") + 1] == "optimum-wide=1.5" and "--optimum-event-load" in a, a[-8:])
    check("both kinds fit their fuel", all(laps <= block.fuelbudget.laps_possible(block.fuelbudget.litres(fuel)) for laps, fuel in block.KINDS.values()))
    def dry(script, *a):      # neither script starts anything without --run
        r = subprocess.run([sys.executable, "-I", str(HERE / script), *a], capture_output=True, text=True, cwd=str(HERE.parent))
        return r.returncode, r.stdout + r.stderr

    event = ("--kind", "none", "--event", "3", "--laps", "5")
    code, out = dry("gtr2-explore.py", *event, "--extra=--optimum-learn-laps 10")
    check("an event's practice is at least 10 laps", code != 0 and "at least 10 flying laps" in out, out[-300:])
    code, out = dry("gtr2-explore.py", *event, "--extra=--optimum-learn-laps 10", "--short-practice")
    check("a short practice needs the learning to end with it", code != 0 and "must end on the same number" in out, out[-300:])
    code, out = dry("gtr2-explore.py", *event, "--extra=--optimum-learn-laps 10 --optimum-learn-laps 5", "--short-practice")
    check("a short practice on request", code == 0 and "nothing started" in out, out[-300:])
    with tempfile.TemporaryDirectory() as d:
        base = Path(d) / "base.txt"
        base.write_text("--optimum-learn-laps 10", encoding="utf-8")
        code, out = dry("gtr2-block.py", "start", str(base), "--laps", "5", "--short-practice")
    check("the block passes a short practice on", code == 0 and "--short-practice" in out and "--optimum-learn-laps 10 --optimum-learn-laps 5" in out and "nothing started" in out, out[-400:])
    print("%d failed" % len(FAILED))
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
