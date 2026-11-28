"""Offline tests of gtr2_driving/recovery_model.py (the stuck-car trigger and phases). Fixtures: a stuck car recorded in
docs/designed-follower-640m-stall.md (Donington A3, stationary from about 135 s), a car that stops briefly, a car that stays moving,
repeated stalls inside 90 s (attempt limit), and the reverse-distance and time limits. No game needed.
Run: scripts\\.venv\\Scripts\\python.exe -I scripts\\test_recovery_model.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "gtr2_driving"))
from recovery_model import RecoveryModel  # noqa: E402

failures = []


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        failures.append(name)


def run(model, samples, t0=0.0):
    out = []
    for now, speed, x, z, herr in samples:
        a = model.update(now, speed, x, z, herr, t0=t0)
        if a:
            out.append((round(now, 1), a))
    return out


# 1. the recorded stuck state: stationary from 135 s with the car at x 89, z 191 and heading error 30
m = RecoveryModel()
stuck = [(t / 10.0, 0.0 if t >= 1350 else 8.0, 89.0 if t >= 1350 else 95.0, 191.0, 30.0) for t in range(1300, 1500)]
acts = run(m, stuck)
check("stuck car (A3) triggers a reverse about 2 s after stopping", acts and acts[0][1] == "reverse" and 136.9 <= acts[0][0] <= 137.4)

# 2. a car that stops for only 1.5 s must not trigger
m = RecoveryModel()
brief = [(t / 10.0, 0.0 if 1000 <= t < 1015 else 15.0, 50.0, 50.0, 0.0) for t in range(950, 1300)]     # 1.5 s at zero speed
check("a 1.5 s stop does not trigger", run(m, brief) == [])

# 3. a moving car never triggers
m = RecoveryModel()
moving = [(t / 10.0, 25.0, 50.0 + t, 0.0, 2.0) for t in range(0, 400)]
check("a moving car does not trigger", run(m, moving) == [])

# 4. no recovery in the first 20 s of a run
m = RecoveryModel()
early = [(t / 10.0, 0.0, 10.0, 10.0, 0.0) for t in range(0, 250)]
acts = run(m, early)
check("no recovery before 20 s into the run", acts and acts[0][0] >= 20.0)

# 5. reverse ends at the reverse distance (forward), then moving again ends the trouble (done)
m = RecoveryModel()
samples = [(t / 10.0, 0.0, 89.0, 191.0, 0.0) for t in range(300, 330)]           # stopped; reverse starts at about 303 s
samples += [(t / 10.0, 0.0, 89.0 - (t - 330) * 0.5, 191.0, 0.0) for t in range(330, 360)]   # backs up 0.5 m per 0.1 s
samples += [(t / 10.0, 8.0, 80.0, 191.0, 0.0) for t in range(360, 380)]         # moving again
acts = [a for _, a in run(m, samples)]
check("reverse, then forward once the reverse distance is covered, then done", acts[:3] == ["reverse", "forward", "done"])

# 6. the reverse is abandoned after 9 s even if the car has not moved far
m = RecoveryModel()
samples = [(t / 10.0, 0.0, 89.0, 191.0, 0.0) for t in range(300, 340)]
samples += [(t / 10.0, 0.0, 89.0, 191.0, 0.0) for t in range(340, 420)]
acts = run(m, samples)
check("reverse gives up after 9 s and moves to forward", ("forward" in [a for _, a in acts]))

# 7. repeated stalls inside 90 s reach the attempt limit and give up
m = RecoveryModel(recover_max=3)
cycle = []
t = 300.0                       # tenths of a second in the loop below; each cycle: 3 s stopped, 1 s backing up, 1 s moving on
for _ in range(4):
    start = int(t * 10)
    cycle += [(tt / 10.0, 0.0, 89.0, 191.0, 0.0) for tt in range(start, start + 30)]              # 3 s stopped
    cycle += [(tt / 10.0, 0.0, 89.0 - (tt - start - 30) * 1.0, 191.0, 0.0) for tt in range(start + 30, start + 40)]   # backing up 10 m in 1 s
    cycle += [(tt / 10.0, 8.0, 79.0, 191.0, 0.0) for tt in range(start + 40, start + 50)]         # moving on, 1 s
    t += 10.0
acts = [a for _, a in run(m, cycle)]
check("attempt limit: after recover_max attempts within 90 s the trouble is given up", acts.count("reverse") == 3 and "give_up" in acts)

# 8. the attempt count resets after 90 s without an attempt
m = RecoveryModel(recover_max=2)
first = [(tt / 10.0, 0.0, 89.0, 191.0, 0.0) for tt in range(300, 340)]        # one stall: attempt 1 at about 302 s
run(m, first)
check("one attempt is counted", m.n == 1)
# drive on: back to normal, then 95 s with no attempt
m.update(310.0, 8.0, 79.0, 191.0, 0.0, t0=0.0)     # reverse has timed out: forward phase
m.update(405.0, 8.0, 79.0, 191.0, 0.0, t0=0.0)     # moving again: the trouble ends
m.update(410.0, 8.0, 79.0, 191.0, 0.0, t0=0.0)     # no trouble, more than 90 s since the attempt: the count resets
check("attempt count resets after 90 s without an attempt", m.n == 0)

print("%d failure(s)" % len(failures))
sys.exit(1 if failures else 0)
