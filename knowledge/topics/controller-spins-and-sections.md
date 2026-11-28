# Controller competition, part 2: the designed follower's failures, the spin precursor, and section tests (2026-11-26 to 27)

Source: `docs/controller-competition.md`, lines 226 to 465 of 1222 (read 2026-11-28). Summaries; full text in the sections named.

## Designed follower, bend entry and the 2570 m bend (2026-11-26)
- Fact: the designed follower's failure at the 2570 m bend exit (x -484, z 16) is a fast entry (51 m/s), a front grip collapse at turn-in, and a late large counter-steer (yaw to 90 deg/s, a spin through about 180 degrees).
- Fact: bend entry speed does not separate the followers: pursuit 50.8 m/s, designed 49.8 m/s at z -160 (the designed follower with preview 54.5 and 51.1).
- Fact: at 700 to 1000 m pursuit runs at 56 m/s, centred, 0.9 m off line, front grip 0.95; the designed follower ran at 37 m/s, steering biased to -0.22, about 4.1 m off line, front grip 0.58 (designed-era laps only).
- Mechanism candidate (measured formula): the designed lateral term `b × lat` with b = w² L / v² falls with speed; a 4 m offset gives a command of only 0.10 to 0.13.

## Yaw damping and lateral gain (2026-11-26)
- Fact: `--st-lat-scale 4` (stronger lateral term) gave a self-sustaining oscillation at 47 to 52 m/s and then full-lock saturation. A larger constant is not the fix.
- Fact: the steering-to-yaw delay measured from the logs is about 0.3 s (correlation peak at 200 to 400 ms, 0.667 against 0.62 at no lag). The designed law's natural frequency 1.2 rad/s therefore has about 21 degrees of phase lag. This is delay-limited stability.
- Fact: yaw damping (`--st-yaw-damp 90`) with the heading preview removed the 640 m stall in 2 of 2 sessions (control 0 of 2); the next stops were at x -521, z -404 and x 7, z -43. The p for 2 of 2 against 0 of 2 is 0.17: too few sessions, but the first setting to clear 640 m reliably.
- Fact: the damped follower has at least two limits after 640 m: steering authority at a 25 degree heading error (lap 1), and a slide at the start-finish line where the turn-in starts while still braking at 43 m/s (lap 5). The start-finish slide is the same braking-into-turn-in mechanism as at the 2570 m bend, at another corner.

## Spin precursor (turn-in windows, 2026-11-26)
- Built as analysis code only: a turn-in window is from the first sample at 25 m/s or more with brake above 0.3 and |steer| above 0.2, to 1.5 s later or until |steer| falls under 0.1. 8,349 windows over 414 logs. A spin is yaw of 120 deg/s or more inside a window.
- Fact: the old whole-lap spin count (54 laps) mostly counted yaw outside any corner. Inside windows only 6 spin windows exist.
- Hand check: each spin window has full counter-lock at or after the spin, so the spin label describes the aftermath. Matched clean windows look much the same (full steering, front grip 0 to 0.3, sideslip 5 to 20 degrees): near misses, not a separate state. The 120 deg/s label is a threshold on a continuum.
- Candidate precursor (chosen after looking; a candidate, not confirmed): steering at 0.95 or more and front grip below 0.3. 115 windows; 4 of them spin (3.5%) against 2 of 8,234 (0.02%); Fisher p about 5e-7. Its lead is 0.0 to 0.9 s (median 0.4 s), the same as non-spin windows that reach it: too short for most corrective action.
- Sideslip separates the groups in size (90th percentile 31 against 6.5 degrees), but not in time: the first 15 degrees comes about 0.7 s before the peak for spins and 0.34 s for non-spins.
- Fact: precursor and sideslip counts correlate with lap time inside each follower era (+0.45 and +0.43 in the pursuit era; +0.31 and +0.36 in the designed era). Correlation, not cause.

## Brake release on sideslip (2026-11-26 to 27)
- Built: `--slide-release DEG` (release the brake to zero while the sideslip is above DEG and the brake is above 0.2). Rule set before the run: a gain of 0.1 s or more in the turn-in windows with no added spins keeps it.
- Replay: over the whole lap the rule fires in 26% of laps (233 of 972 clean laps). Restricted to turn-in windows before the yaw peak it fires in 166 of 8,343 clean windows (2%) and in 4 of 6 spin windows.
- Game test (pursuit, two pairs, eight laps each): session medians 120.04 and 120.20 s (baseline), 118.30 and 121.43 s (release). Mean -0.26 s, but the sessions disagree (-1.74 and +1.23 s). No spins in any session. Verdict: inconclusive. A standard error near 1.3 s with two sessions per arm; about 80 minutes per two pairs gives about 0.6 s.

## Lap-time budget and the section tests (2026-11-26 to 27)
- Fact: a first budget that compared each bin with its fastest single execution (summing 16.5 s) was invalid (the minimum of noisy samples picks outliers). Withdrawn.
- Corrected budget (fastest decile against the rest, split-half check): only 1 of 98 bins reproduces a gap above 0.15 s, the bin at 1100 to 1200 m.
- Fact: at 1100 to 1200 m the fastest decile carries 38.5 m/s against 31.8 m/s, uses less throttle (duty 0.18 against 0.24), more steering, more heading error and more sideslip. The time is in a faster, more sliding line through that section.
- Test of entry speed at 1100 to 1200 m (plan +4 m/s over the section, two pairs of eight laps): no effect (section difference +0.03 s on the lap; section mean 2.879 against 2.835 s; the interval excludes a gain above about 0.1 s). Speed through the section is not the limit.
- Fact: the fastest laps carry more speed into the apex (32 to 36 m/s at 1150 to 1175 m against 26 to 28) and take a flatter arc (0.75 against 1.06 deg/m), with more steering reversals (2.9 against 2.1 per lap) and a larger mean heading error. The slower laps are not over-rotating.
- Apex shift tests (pursuit, fastest-decile plan, wider arc through 1150 to 1200 m):
  - `--apex-shift 1.5` (outward): the apex was 0.078 s faster, the lap 0.12 s slower (unreliable: a stalled session), one driving stall on the exit at 1263 m (not the entry, as first written). Exit speed 1.2 m/s slower and more variable. Rejected.
  - `--apex-shift 0.75` with `--apex-taper` (eases to zero by 1240 m): apex -0.036 s overall (pair 1 -0.079, pair 2 +0.007), so the rule (at least 0.05 s in both pairs) was not met. Lap -0.41 s, session spread about 0.5 s. Not kept.
- Fact: the only lap signal from these tests is noise-sized. Deciding a 0.1 s section effect needs about 8 sessions per arm.

## Status recorded in the source at this point
- The designed follower with yaw damping and the heading preview passes 640 m in most sessions but fails elsewhere; the pursuit follower is the incumbent.
- The lap-time gap to the 1:50.8 target is 1.86 s from 1:52.66; no section test has yet produced a reliable gain.
