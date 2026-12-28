# Research portfolio (user briefs of 2026-12-28)

Two briefs: "wider view" (acquired driving expertise, 17 items) and "outside the obvious progression" (17 items). A portfolio to choose
from, not a task list. Champions, permissions, the pass rule and the closed track (Brno) stay as they are. This page records, per idea,
what the project already had, what was measured, and what is next. Marks: **[T]** tested, **[O]** observed in logs, **[I]** inferred.

## Corrections to the briefs' premises

- **The `optimum` driver runs at about 44 Hz, not 100 Hz [T]** (median loop 22.6 ms). 100 Hz was built and compared on 2026-12-17/18:
  steadier, not faster (plan 12, section 57). Kept deliberately.
- **Elevation was checked at Imola [T]** and did not explain the mis-shaped corner minimums. It had not been checked at Oschersleben.

## Wave 1, run offline on 2026-12-28

### Age of information [O] (Oschersleben attempts)

| Link | Time |
|---|---|
| Steering command to the game's steering input (the human-hand limit, deliberate) | 150 ms |
| Game steering input to yaw rate (the car) | 120 to 130 ms |
| Transport: command thread to game | within one 22 ms row |
| Telemetry read twice unchanged | 0.0 % of rows |
| Steering feedforward preview | 0.30 s (covers the 0.27 s) |

Communication delay is small beside the hand and the car. The feedforward is compensated; **the path feedback predicts nothing** and acts
on an error that will take 0.27 s to be answered (16 m at 60 m/s). Open, testable in the harness.

### Repeatable tracking error [O] (line error in corners, laps 2 on)

| Track | Line error, rms | Left after removing each place's mean from the other events | Lap-to-lap sd at a place |
|---|---|---|---|
| Oschersleben (12 laps, 4 events) | 0.93 m | 0.13 m | 0.11 m |
| Imola (28 laps, 14 events) | 0.77 m | 0.13 m | 0.12 m |

97 to 98 % of the squared error repeats. A linear model of road shape (curvature around the car, its rate, speed, acceleration) fitted on
one track removes 29 to 35 % of the squared error on the other (correlation 0.57 to 0.58): part is the steering's, not the place's. A
line error is not by itself lost time.

### Price of each limit, and whether the model is right [O]/[I]

The car book's point mass on the kept line, against the car's own logs (9 runs):

| Limit | Model against measured | +1 % is worth |
|---|---|---|
| Cornering | 25 to 31 m/s2 above 52 m/s is never asked for, so untested there | 0.30 s a lap |
| Drive | 40 % above measured at 20 to 28 m/s, 11 % at 36 to 44, within 5 % above | 0.08 s |
| Braking | 8 to 20 % **below** the measured median | 0.04 s |

- The corner limit binds on only 6 % of the lap's time and is still worth four times the drive limit.
- **The model's lap moves 0.6 s with the curvature smoothing span** (5 m: +0.21 s, 20 m: -0.38 s against 10 m). A representation choice
  moves the predicted lap by more than the gains being chased.
- The car loses 0.2 m/s on each of 14 upshifts a lap; the point mass has no shift interruption.
- **Timing line (Oschersleben):** 1 m/s more at the line is worth 0.026 s on the next lap, 3 m/s 0.08 s (braking begins 130 m later).
  The lap's end points are a small lever here. Imola not computed.

### Invariance audit [T]

- The tracker's command does not change when the track is renumbered, shifted, turned or mirrored.
- **It changes with point spacing when `ahead` is on:** the half-sample heading is counted in points (rms command change 0.034 at 10 m,
  against 0.065 command rms; without `ahead` 0.009). Test 4 turns `ahead` off. Both now in `test_optimum.py`.
- **The practice learner depends on where its 25 m cells start:** replaying four practices with the cells moved 6, 12 or 19 m changes its
  ceiling by more than 0.02 over 28 to 45 % of the cornering length, at single spots by 0.15 (held at the floor or climbed to 1.079). The
  lap mean stays within 0.006. A replay of the same driving: it shows sensitivity, not what another learner would have driven.

### Road height and wheel load [O] (Oschersleben, 66 laps)

- Total wheel load against a flat road's at that speed: 0.76 to 1.06 across corners (5th to 95th percentile of places), repeating lap to
  lap. The height profile alone predicts 0.88 to 1.11 and correlates 0.72 with it in corners.
- Local dips to 0.43 and peaks to 1.32 sit a few metres apart (kerbs near some); height does not explain those.
- The planned speeds use gradient at most, never vertical load.

### A live result that bears on several ideas [T]

The sideslip steering change (test 4, `docs/plan-passport.md`) cut the line error from 0.94 to 0.65 m and lost 0.5 s a lap. **Following the reference better is not the objective:** the present line was fitted by driving with the old steering and is co-adapted to it. So the repeatable-error correction below must be judged by lap time on a line refitted with it, never by line error.

## Learning curve (idea A1): Oschersleben so far [T]

162 runs, 828 laps, 31 laps beyond the limits.

| Milestone | Reached |
|---|---|
| First flying lap, no track learning | 1:29.40 (run 1; 107 % of the pole) |
| Clean lap within 105 % of the pole | 1:27.49, lap 6 |
| within 103 % | 1:25.96, lap 572 |
| within 101.5 % | 1:24.80, lap 793 |
| Ten-lap practice, best lap: first / latest before today | 1:27.00 (with offs) / 1:25.23 (clean) |
| First practice lap: first day / latest | about 1:29.8 throughout |

The first lap has not improved; what ten laps reach has, mostly through development work (changes 1 to 15 and three line rounds). Learned
by the driver itself within an event: about 4 s from lap 1 to lap 10. The pre-Oschersleben driver is kept as commit `3817fa0`
(2026-12-24) with the frozen Imola `optimum-q2`, for a later transfer comparison (idea A14).

## The other ideas

| Idea | State |
|---|---|
| Natural experiments, failures, short-history prediction (A2, A3, A6) | not started; partly done before (rotation at brake release, warnings before an off-track: little warning) |
| Iterative learning (A4) | only an aim-point shift exists (`--ilc`); the repeatability above makes it the leading candidate |
| Capability probes, corner-state value, geometry families, offline lab (A5, A7 to A10) | the harness is a first offline lab (line error correlation 0.83 to 0.94); the rest not started |
| Recovery, adversarial search, replanning (A11, B8, B14) | not started |
| Quality-diversity archive, sampling or optimal-control challenger (B2, B9) | not started |
| Gears (B12) | change 14 and the gear rules; whole-sequence search not done |
| Setup (B11) | plan I: no setup adopted; setup stays fixed |
| Objectives, control effort, qualifying strategy, contextual optimization (B10, B13, A12, A13) | not started |

## Next, in order

1. **Learner cells:** two grids offset by half a cell, replayed offline, then driven; keeps one arbitrary boundary from holding a corner.
   First because it is a plain defect, shows on every practice, and needs no new line.
2. **Repeatable-error correction** learned in the event's own practice (no stored map): harness first; judged by lap time with the line
   fitted to the same driver, since test 4 showed that a better-followed line can be slower.
3. **Vertical load from track height** in the planned speed: transferable to every track; backtest against where the car has held more or
   less than planned before driving.
4. Natural experiments on the existing logs, matched by entry state.

Cornering is worth the most and is the least tested, so a bounded capability probe (idea A5) comes next once these have shown what they
give.
