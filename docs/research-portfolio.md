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

## The open-ended brief of 2026-12-28 (18 items): first investigations

Its own programme: rediscover the champion; planned against driven curvature; needless corrections; whether past changes reached the car;
artificial manoeuvre combinations; then the best demonstrated opportunity. Official benchmarks, champions and held stages are unchanged.

### 1. Why the automatic Imola line is slower than the champion's [T offline]

Champion `optimum-q2` on `optimum_path_l66.npz` against the line builder's `imola_book/path_092.npz`, 34 and 8 clean laps.

- **Where (position, speed and time only):** 4.34 s of place differences; eight stretches hold 4.04 s, the chicane (2,985 to 3,275 m) 2.14 s
  (lowest speed 26.3 against 18.0 m/s; tightest radius of the line 45 against 25 m).
- **Representation is not the limit:** offsets at the track file's waypoints reproduce the champion's line to 0.01 m (median), 0.18 m at most.
- **Evaluation is not the limit:** the car book already puts the champion's line 3.7 s ahead of the builder's.
- **Search is not the limit:** seven different starts (centre, champion's line, four random) give the same book time within 0.1 s.
- **The corridor is:** the champion's line lies outside the builder's corridor over 26 % of the lap (up to 3.3 m), outside the unmargined
  edges over 1 % (at the chicane: 1.3 m past a structure cut, where the champion's underbody strikes the apex kerb most laps). Book time of the
  builder's optimiser at margin 1.0 (with its extras) 106.5 s, at 1.0 flat 104.5, at 0.5 103.1, at 0 101.4 (champion's line 102.9).
- **What the margin covers is measurable.** The driver on the automatic line stays 0.19 m (median) off it, 2.1 m at most, and repeats its own
  path to 0.05 m (median sd; 99th percentile 0.22 m). The margin is mostly paying for a repeatable error.

**Built:** `--driven-error` holds the margins for the planned line plus the driver's measured error (off by default). No champion information
is used. Its own offline check refused the fitted line at 2,610 m at every margin tried (0.5 to 1.3 m).

**Game result: slower, not adopted [T].** Margin 0.7 m, one practice and two `q2` attempts (event 124212), against four `q2` attempts on the
builder's line (27 December):

- Practice 9 of 10 laps clean; lap 10 left the road at 2,595 m, where the offline check had warned.
- Attempts all clean, bests 1:48.95 and 1:49.43 (mean 1:49.19) against 1:48.73 to 1:48.97 (mean 1:48.83): about 0.36 s slower; the car model had
  expected 0.6 s quicker.
- Gained 0.24 s at 400 to 600 m, lost 0.5 s at 4,600 to 4,800 m (lowest speed 21.5 to 23.9 m/s against 26.9) on every lap.
- **Why:** the error measured on one line does not carry over where the line changes. At 4,625 m the car ran 1.6 m right of the new line against
  0.6 assumed, at 2,619 m 0.8 against none; the simulator foresaw neither. Refitting from the new line's own laps might converge, at an event a
  round; not done.

**The chicane, where 2.1 s of the gap lies, did not move.** Offline, the builder's line without its cuts for structures inside the road goes there
from a 25 m to a 41 m tightest radius (margin 1.0 flat: 29 to 55; the champion's line 46) and 1.3 s quicker a lap in the car book. The structure
at the chicane is the apex kerb block, which the champion's underbody strikes on most laps and stays clean. The builder treats it as a wall.
Telling a low kerb from a wall by height would be a general rule; untested, and ignoring every structure would not be safe.

**The height rule, built and driven (2026-12-28, user: "Build and test") [T].** `--low-step M`: a steep face is no wall when it has ground at its
foot and its top is under M above the ground. At Imola the structures inside the road separate cleanly: the chicane kerb's steps 0.13 to 0.17 m,
the barriers and pit walls 0.9 to 1.5 m. Built at M = 0.2; one face of 0.17 m, which neither driver had ever crossed, decides whether the chicane
is 37 or 46 m in radius. Offline: chicane 28 to 46 m, lap 1.1 s shorter.

One practice (10 of 10 clean, no impact) and two `q2` attempts (all clean, event 150319), against the same four `q2` attempts as above:

- **The chicane (3,000 to 3,200 m): 0.76 s faster**, lowest speed 21.9 against 18.0 m/s, and 0.09 s more in the 200 m after it. The line changes
  only there (up to 2.5 m; 1.2 m just before the start line).
- **The lap: only 0.06 s faster** (mean best 1:48.76 against 1:48.83). About 0.65 s was lost where the line is identical, at 1,500, 2,700,
  3,900 and 4,500 to 4,700 m: this practice learned lower speeds there. Practices of one driver have differed by 0.4 s before.
- One underbody strike on the start/finish kerb (lap 1 of an attempt), the usual one; none at the changed chicane.

So the rule does what it was built for, at the place it acts; one event does not show what it is worth on the lap. Off by default.

### 2. Which curvature tells what the car will drive [T on logs]

63 Oschersleben and 54 Imola laps. Error of the lateral acceleration predicted in bends, m/s2:

| Predictor, 0.6 s ahead | Oschersleben | Imola |
|---|---|---|
| The path's own curvature | 2.51 | 3.43 |
| The steering request held as an offset | 8.8 | 16.7 |
| Path plus a fit on the car's present error and heading, trained on the other track | 1.96 | 2.48 |

The request is a steering signal, not a path. The present state explains about half of the departure 0.3 to 0.6 s ahead and carries over between
the tracks, but 6 to 21 % at 1 to 1.5 s, which is too short notice for braking. **Not built:** it could only trim mid-corner or exit speed, and is
wrong in 30 to 40 % of its calls.

### 3. Corrections that were not needed [T on logs]

Nearly none. Offset and direction errors do not cancel by themselves across laps (spread of natural against re-paired values: ratio 1.00).
Corrections made while the car was already closing on the path, or pushing away from where it was heading to miss, are 2 to 4 % of corrective
lateral demand each. **Not pursued.** (Using the direction of travel in the controller was already tried live: better on the line, 0.5 s slower.)

### 4. Whether a change reached the car [O]

`gtr2-gear-replay.py` no longer ran on the current driver; mended. It reproduces an older session (6 of 6 laps) but not the newest (8 of 32 at
Oschersleben), so its difference between rule on and off is not evidence there. The recorded-event comparison stays the proof; a driver that logs
the other rule's would-be decision while driving is the clean way, not built.

### The other items of that brief

Not started: unfamiliar manoeuvre combinations (to use the line builder's geometry; Brno untouched), practice-to-qualifying transfer,
information-seeking practice, a comparison model for choosing changes, frequency response, tyre forces from conservation laws, future tyre
condition, learning from the project's own experiment records, and the search for unknown limits.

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
