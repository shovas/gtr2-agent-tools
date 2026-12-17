r"""How often the game writes new telemetry: reads the shared memory as fast as asked for a few seconds while a car is driving, and reports the
steps of the game's physics, the time between changes, and how old the data is when a reader looks. Read only; presses nothing.

    scripts\.venv\Scripts\python.exe -I scripts\gtr2-telemetry-rate.py [--seconds 20] [--wait 0]

Mode: one fixed-length measurement (recurring use: before a control-loop rate test, plan L section 57). Standard library only."""
import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "gtr2_driving"))
import telemetry  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seconds", type=float, default=20.0, help="length of the measurement")
    ap.add_argument("--wait", type=float, default=0.0, help="wait up to this many seconds for a car over 20 m/s")
    a = ap.parse_args()
    tm = telemetry.Telemetry()
    end = time.perf_counter() + a.wait
    while True:
        d = tm.read()
        if d is not None and d["speed"] > 20.0:
            break
        if time.perf_counter() > end:
            print("no moving car found")
            return 1
        time.sleep(0.5)
    seen, reads, last, prev = [], 0, None, None
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < a.seconds:
        d = tm.read()
        t = time.perf_counter()
        reads += 1
        if d is not None and d["speed"] > 20.0:
            if prev is not None and d["pos"] != prev["pos"]:
                step = sum((p - q) ** 2 for p, q in zip(d["pos"], prev["pos"])) ** 0.5 / d["speed"]
                if last is not None and step < 0.2:
                    seen.append((1000.0 * (t - last), 1000.0 * step))
                last = t
            prev = d
        time.sleep(0)      # let the game have the core
    if len(seen) < 20:
        print("only %d changes seen" % len(seen))
        return 1
    q = lambda v, p: sorted(v)[min(len(v) - 1, int(p * len(v)))]
    gaps, steps = [s[0] for s in seen], [s[1] for s in seen]
    mean = sum(gaps) / len(gaps)
    print("reader: %.0f looks a second; %d changes in %.0f s = %.0f a second" % (reads / a.seconds, len(seen), a.seconds, 1000.0 / mean))
    print("time between changes, ms: median %.2f, 5 %% %.2f, 95 %% %.2f, 99 %% %.2f, longest %.1f" % (q(gaps, 0.5), q(gaps, 0.05), q(gaps, 0.95), q(gaps, 0.99), max(gaps)))
    print("driven between changes, as ms of game time: median %.2f, 5 %% %.2f, 95 %% %.2f" % (q(steps, 0.5), q(steps, 0.05), q(steps, 0.95)))
    print("age of the data for a reader at a random moment: mean %.2f ms" % (sum(g * g for g in gaps) / (2.0 * sum(gaps))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
