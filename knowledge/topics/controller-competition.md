# Controller competition: framework, frozen plan, paired runs, and the designed follower's stall

Source: `docs/controller-competition.md`, lines 1 to 225 of 1222 (read 2026-11-28). Summaries; full text in the sections named.

## The competition plan (sections 1 to 6, 2026-11-25)
- Fact: the brief (a user attachment) is advice, checked against our measurements. Score by in-game clean laps, repeatability and corner metrics; offline tracking error is not the score.
- Fact: a comparison is only valid with the speed plan held fixed (same learned memory, same plan file). Before 2026-11-26 the sessions had different plans.
- Fact: the failures start at the entry: the designed stall began with rotation in a bend that pursuit enters about 10 m/s slower.
- Framework: a common interface per follower, a frozen plan for controlled competitions, paired sessions (A B A B), a generated leaderboard, and kill tests for each competitor. Competitors listed with one-line hypotheses: P1 adaptive look-ahead; P2 velocity-vector aim; D1 designed with entry-speed coupling; D2 bounded heading correction; L1 LQR on the lateral model; M1 kinematic MPC; E1 empirical steering-to-yaw table; G1 yaw cascade; H1 joint trajectory and speed; I1 switching ensemble (only after two single-follower winners). Status of each: see the source's to-do list (section 5).

## Frozen speed plan (to-do 3, 2026-11-26)
- Built: `--plan-file` loads a saved speed plan and switches every adaptation off. Acceptance test: two sessions with the same plan file gave target speeds that agree (median difference 0.00 m/s; 90th percentile 0.75 m/s; a few outliers of up to 38 m/s not explained).
- Fact: the plan is shared for the main chain. The outliers (pit or start rows, probably) are open.

## Follower plug-in refactor (to-do 4, 2026-11-26)
- Done: the designed follower's post-call limits moved into one function (`designed_limits_`); the pursuit steering law moved to `follower.pursuit_steer` (200,000 random cases identical to the old inline formula). Target selection stays in the driver by design.
- Game checks: a 3-lap designed session and a 3-lap pursuit session ran without a traceback (pursuit 125.8 and 125.3 s, lap 2 clean). These are smoke tests, not comparisons.

## Paired runs and the leaderboard (2026-11-26)
- Built: `gtr2-paired.py` (paired arms), `gtr2-leaderboard.py` (markdown and JSON from the raw records; spins with a 95% Wilson interval; infrastructure failures counted apart; status provisional below eight sessions per arm).
- Fact: the first paired runs (run 1 two pairs, run 2 three pairs): arm A (provoking planner, braking share 1.0 at 2300 to 2800 m) 2 spins in 5 sessions with bend logs (34 bend laps, about 6% per bend lap); arm B (frozen plan) 0 spins in 4 sessions (32 bend laps). Below the eight sessions per arm the decision needs: a hint, not a result.
- Correction to the clean-lap rule: a session flag cannot decide one lap. The rule is per lap: clean flags (no track-limit event, no impact), time 60 to 400 s.
- Fact: under that rule the best Imola clean lap is **1:52.66** (2026-11-25 00:17, lap 11), checked against its signal log (112.5 s against 112.66 s in the lap check). The earlier confirmed baseline of 1:52.98 (2026-11-24 23:49, lap 9, signal log 112.9 s against 112.98 s) is also a real clean lap.
- Fact: the median clean lap across all sessions is about 2:03; it includes sessions not running the pace setup.

## Where the fast and slow laps differ (2026-11-26)
- Fact: lap distance rebuilt from logged positions (median lap 4882 m, 706 laps). Fastest fifth (111.5 to 115.9 s) against slowest fifth (130.4 to 139.6 s): the largest speed difference is **700 to 950 m** (fast laps 56 m/s average, slow 36 m/s). Elsewhere the groups match within about 2 m/s.
- Fact: per-session medians split sharply: sessions to about 13:00 on 2026-11-25 run 112 to 117 s; from about 14:00 on 2026-11-25 (all of 2026-11-26) about 130 s.
- Rejected explanation: the saved memory. Pursuit with memory 119.0 s (session 1), `--no-memory` 115.0 s (session 2): fresh memory is not slower, so the memory does not explain the 130 s era.
- Reading (not measured alone): the 130 s era is the designed follower (all paired sessions from 14:00 on 2026-11-25). The 700 to 950 m loss (designed minus pursuit, +0.27 to +0.71 s per 50 m, total about +2.9 s over 300 m) is where that follower loses time. The era gap as a whole is about 15 s.

## Pursuit against designed at default settings (2026-11-26)
- Pursuit: 2 of 2 sessions completed eight laps, no spin, medians about 120.5 s.
- Designed (default): **0 of 2 sessions completed the lap**. Both stopped moving at x 663 to 667, z 440 to 444 (the 640 m point) on lap 3. Repeatable.
- Mechanism (both stalls): steering at full lock from about 521.8 s, heading error from -30 to -118 degrees, the car 46 m off the line, speed 46 to 9 m/s, front grip 0 to 0.3. The gain table limits the command: at 45 m/s full lock is reached at a heading error of about 26 degrees.
- Cause (measured in the code): the designed follower measures the heading of the nearest waypoint, which lags at a bend entry.
- Fix tested: `--st-head-ahead 8` (measure the heading 8 m ahead). It removed the 640 m stall in 2 of 2 sessions. Session 1 completed six laps then ran out of session time (not a stall). Session 2 stopped at the 2570 m bend exit (x -485, z 16) on lap 3 instead. The preview is necessary for the 640 m point but not sufficient.
- Status at this point: the designed follower's pace is still the problem; its laps are slower than pursuit's.
