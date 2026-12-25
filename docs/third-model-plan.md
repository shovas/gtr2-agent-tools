# Third driving model: `horizon` (plan, revision 2, 2026-12-05)

Status: **in progress**. Step 0 has run and passes its measured checks; step 1 has run: two of its three gate criteria pass and the
slide replay fails (results below). Steps 2 onward have not started. Revision 2 rewrites revision 1 (commit `4507176`) after the user
supplied a written review of the `designed` architecture (an outside assessment made from a description, not from the source code).
Also used: `docs/session-handoff.md`, `docs/follower-redesign-plan.md`, `docs/racecraft-controller-plan.md`, `docs/driving-theory.md`,
and new offline checks of the signal logs (below).

## Goal

A third model that learns **how the car responds**, then predicts, chooses steering and pedals together, watches the result and
corrects. `designed` mainly learns **how fast each place may be taken** and corrects exceptions with limiters.

| Model | What it is | Role |
|---|---|---|
| `pursuit` (frozen) | aim-point follower | fixed yardstick; not run in the game (user rule) |
| `designed` (base `...sv2gowo-mem-gate`) | follower, planner, limiters and maps in `gtr2-drive-lap.py` | production base and fallback: 1:57.0, 14 of 14 clean 10-lap sessions |
| `horizon` (new) | identified car model, trajectory planner, predictive controller, learning from measured tyre forces | challenger |

## What changed since revision 1

1. **Car identification is back, as step 1.** Revision 1 kept the model to the ordinary range because the offline fit had stalled. That
   fit used only speed, steering, brake, yaw rate and sideslip. The logs since 2026-11-28 also hold per-wheel lateral force and load,
   which it never used.
2. The controller maximises progress inside the track corridor, with a terminal value from the planner, instead of tracking a line.
3. Local grip is learned from measured tyre force against the model, so a slide is attributed before anything is lowered.
4. Targeted manoeuvres in the game fill measured gaps in the data.
5. Evaluation reports control quality and prediction error beside lap time.

## New evidence (offline, 2026-12-05, no game run)

Scratch scripts, not in the repository; step 1 turns them into a committed tool. Filters: Imola, Maserati, flying laps; for the tyre
curves speed over 15 m/s and brake under 0.05.

| Check | Result |
|---|---|
| Logs with wheel force and load columns (all layouts and cars) | 716 files, about 4.5 million rows (about 150 hours at 0.12 s) |
| Sum of the four lateral forces against logged lateral acceleration (8 logs of 2026-12-05, 90,905 rows) | correlation 1.000; slope gives a mass of 1274 kg |
| Total tyre load against speed (same logs) | 12446 + 2.512 v^2 N: downforce is measured directly; front share at low speed 0.42 |
| Rear axle force over load, median, by kinematic slip angle (same logs, slip corrected as below) | 0.43 at 1 to 2 deg, 0.80 at 2 to 3, 1.00 at 3 to 4, 1.34 at 4 to 6, 1.51 at 6 to 9 |
| Front axle, same | 0.63, 1.12, 1.30, 1.43, 1.45 |
| One curve per axle, fitted on 25 sessions of 11-29 to 12-03 (175,451 rows), scored on 8 sessions of 12-05 (86,878 rows) | R2 rear 0.975, front 0.829 |

Limits of these numbers:
- The slip angle formula contains the yaw rate, which also moves with the force, so part of each R2 is built in. With the uncorrected
  sideslip column the scores are higher (0.986 and 0.955), which shows exactly this. **They are not a prediction test**; step 1's gate is.
- The front curve is not identified: the steering-to-wheel-angle table includes understeer, and scaling it by 1.5 raises the front R2
  to 0.918. Some fitted shape values sit at the edge of the search range.
- Slip beyond 9 deg is nearly absent in those 8 logs (54 rear samples, fewer than 50 front).

**A measurement bias found on the way.** The `sideslip` column is the direction of the chord from the previous log row (at least 0.1 s
earlier) minus the heading now (`gtr2-drive-lap.py`, since commit `108255c`). In a turn it reads low by about yaw rate times half the
row interval: about 1.4 deg at 23 deg/s. Adding it back lowers the median |sideslip| in turns from 3.50 to 2.09 deg. The earlier
"the model cannot produce the car's 4 to 5 deg sideslip" finding was made against this column, so part of that gap was measurement
(inference). The straight-line check could not see it, because yaw rate is zero there. The telemetry already reads the car's local
velocity (`telemetry.py`, `vel`), which gives sideslip directly; it is not logged.

**Compute check.** A numpy rollout of a simplified single-track model (steps of 50 ms, one thread, game not running) took 6.2 ms
median (6.3 ms p99) for 256 candidate sequences of 1.5 s, and 12.3 ms (12.9) for 1024. A sampled predictive controller at 20 to 30 Hz
looks feasible without a new dependency. Not measured: the same with the game running.

## The review against this project

| Review point | Verdict | Project evidence | In `horizon` |
|---|---|---|---|
| Learns limits, not dynamics | agree | grip map and braking map; 17 of the 156 bins in the carried map sit at the 0.6 floor | car model plus local grip estimate |
| Steering and pedals separate, joined by limiters | agree | pedal caps in queues 68 to 73 gave no gain or left the road | one controller, one tyre model |
| Rules added per symptom | agree | about 340 driver options | no gear, speed or place rules |
| Racing line too restrictive | partly known already | a time-optimal search exists (`--line-opt`); on 2026-11-23 its slow-corner radii were 18 to 38 m against the AI's 30 to 63 m; a line nearer the edges (margin 0.9 m, not 1.6) was 0.49 s slower | line, speed and what the car can hold are solved together |
| A slide lowering grip blames the car for control errors | agree | a bin run wide could not rise until `--gm-wide-ok` | attribution from measured force (below) |
| Identify the car first | agree, and cheaper than assumed | table above | steps 1 and 2 |
| Predictive control | agree, with a terminal value | braking from 80 to 25 m/s at 13 m/s^2 takes over 4 s, far beyond a 1.5 s horizon | step 5 onward |
| Learn from previous laps (ILC, LMPC) | later | `--ilc` exists (aim point shift only) | step 9 |
| Reinforcement learning | not planned | one game instance in real time | revisit only if the model route fails |
| Do not judge by lap time alone | agree for reporting | adoption rule is the user's | extra metrics reported, rule unchanged |
| Reruns of a failed base bias the comparison | confirmed | `gtr2-paired.py` reruns a failed base up to `base_retries`; a failed candidate is final | promotion uses equal sessions per arm, every failure counted |
| Do not end exploration at the first off-track | needs the user's agreement | off-tracks per lap is the reliability measure | exploration sessions kept apart from evaluation |
| Test other cars and tracks | principle only | current scope is Imola with the Maserati | nothing location-specific in the code |

Corrections to the review: the control loop runs at about 43 Hz (a separate thread writes the axes at 100 Hz), not 100 Hz; line
optimisation, iterative learning, steering identification and friction-circle pedal limits already exist in some form.

## Architecture

```
telemetry -> estimator -> predictive controller (20-30 Hz) -> fast correction (every loop) -> input model -> vJoy
                 |                  ^        ^                                                      |
                 v                  |        |                                                      v
          flags, attribution -> car model <- local grip        planner (trajectory, speed)       the game
                 |                                                     ^
                 +--------- between sessions: refit, input learning, best clean laps ----------------+
guard: outside what the model knows -> hand over to designed's follower and recovery
```

New package `scripts/gtr2_driving/horizon/`; standard library and the pinned numpy.

| Module | Content |
|---|---|
| `estimator.py` | one state per loop: position along and across the track, heading error, longitudinal and lateral velocity (from local velocity), yaw rate, actuator states, per-wheel load, force, grip fraction and slip ratio, gear, rpm; quality flags (cold, kerb, impact, off road, stale) |
| `model.py` | track-coordinate single-track model: load = static + downforce + transfer; one saturating curve per axle; drive from gear, rpm and throttle; braking from pedal and speed; combined-slip coupling; steering and pedal delay and lag; a small linear or binned residual fitted to one-step errors; a coverage table saying where data exist |
| `grip.py` | per 20 m, a friction scale on the tyre curves with a variance; a global scale for tyres and fuel; event attribution |
| `corridor.py` | usable width per metre from the judge's geometry and the car's wheel positions |
| `planner.py` | minimum-time offset and speed over the corridor, using the model's combined acceleration limits and the steering rate and yaw lag, so it cannot plan a path the car cannot follow |
| `controller.py` | sampled sequences of steering, throttle and brake, warm-started, rolled out through the input model and car model; first action applied, then solved again |
| `learn.py` | between sessions: residual refit, a repeatable-error input correction per 10 m, states and times from clean laps for the terminal value |
| `guard.py` | handover to `designed` when slip is beyond the identified range, the car is off road, telemetry is stale, the solve overruns or the prediction error stays high; wheel-slip control remains the last layer |

**Controller objective.** Progress along the track at the end of the horizon, plus a terminal value (the planner's time-to-go and
speed limit there; later also recorded clean laps), minus costs for leaving the corridor, entering slip the data do not cover, and
fast input changes. The corridor margin grows with the model's uncertainty. The planned line is a guide, not a target.

**Attribution (replaces "slid, so lower the grip").** At each slide, wide run or off-track, compare the force each axle delivered with
the model's force at that slip and load:

| Finding | Meaning | Update |
|---|---|---|
| less force than predicted | the place or the tyres have less grip | lower the local scale |
| force as predicted, at the peak | the plan or controller asked too much | fix planner or cost; grip unchanged |
| force as predicted, below the peak, path error | tracking or timing error | model delay or controller |
| kerb, impact or off-road flag | disturbance | sample excluded |

Only samples with enough slip to be informative may raise or lower the peak estimate.

**Human-like inputs.** The existing rack model, steering speed and pedal slew stay, and the controller predicts through them. With the
wheel device the steering speed is 2.22 full-lock units per second (1000 deg/s of the hand over 450 deg to full lock); `--analog-slew`
(3.0) applies to the stick device only. The models now live in `scripts/gtr2_driving/inputs.py` (checked offline against outputs recorded
from the code before the move, and driven in the step 0 session).

## Experiments in the game (only for gaps step 1 shows)

| Likely gap | Manoeuvre |
|---|---|
| road-wheel angle per steering command (check the car files first) | slow, steady steering sweeps |
| steering delay and yaw response | steering steps at three speeds |
| rear slip beyond 9 deg and recovery | progressive provocation in a slow corner |
| throttle and lift mid-corner, by gear | constant radius, pedal steps |
| braking while cornering | straight braking, then braking with fixed lock |

These are exploration sessions with their own stop conditions and live logs; they never count as evaluation.

## Steps and gates

A failed gate stops the work there and is recorded. Numbers marked * are proposals to confirm.

| Step | Work | Game time | Gate |
|---|---|---|---|
| 0 | Full-rate log (every loop): local velocity, accelerations, per-wheel values with rotation; check whether the plugin gives yaw rate and the game's own pedal and steering values; measure loop period and telemetry update rate; `--follower horizon` delegating to `designed`; input models to a module | one session | commands identical offline on a replayed state stream; clean session; loop period unchanged; direct sideslip agrees with the corrected column within 0.5 deg* |
| 1 | `gtr2-vehicle-id.py` on existing logs: load and downforce, axle curves, wheel angle, drive, brake, combined slip, lags; replay harness | none (can start before step 0) | on sessions not used to fit: median position error 1.0 s ahead under 1.0 m*, yaw rate and sideslip clearly better than holding the current yaw rate; on recorded spins the model shows the rear saturating before the yaw runs away |
| 2 | Targeted experiments, refit | one to three exploration sessions* | each chosen gap closes on a held-out repeat |
| 3 | `grip.py` and attribution on the logs | none | local scales stable across sessions; force deficits precede recorded off-tracks more often than elsewhere; the floor bins are explained one way or the other |
| 4 | `planner.py` offline | none | no planned speed over what clean laps delivered by more than 5 percent* without force evidence; slow-corner radii and lap estimate compared with the AI and driven laps |
| 5 | `controller.py` against the identified model with disturbed grip and delay (a test for faults, not a way to find the limit) | none | stays in the corridor with grip 10 percent* off; compute time measured |
| 6 | Shadow mode while `designed` drives, controller in its own process if needed | one to two sessions | 99th percentile solve under 20 ms* with the game running; loop period unchanged; large disagreements explained |
| 7 | Controller steers; `designed` pedals and plan | screening | 10 flying laps, all clean |
| 8 | Controller steers and drives the pedals, `designed` speed plan as terminal value | screening and repeats | clean in 3 of 3* sessions |
| 9 | `horizon` planner and progress objective; then lap-to-lap learning | screening | the user's rule: all clean, mean at least 0.1 s under the same-queue base |
| 10 | Promotion | paired queues | equal sessions per arm, all failures counted: at least as reliable and faster |

Until step 10 passes, `sv2gowo` stays the production base.

## Step 2 preparation (2026-12-05, nothing run)

**Slide provocation, built and not yet run.** `gtr2-explore.py` starts nothing without `--run`; the first session needs the user's
agreement. It overrides the pedals only (`gtr2_driving/horizon/provoke.py`, driver option `--provoke`): from 2600 to 2690 m of lap
distance (apex and exit of the slow right-hander at about 2624 m, 16 m/s) a level per flying lap, either throttle at least the level
(`--kind power`: 0.5, 0.65, 0.8, 0.9, 1.0 in normal mode) or throttle off and brake at least the level (`--kind brake`: from a plain
lift to 0.4). The pedals go back to the driver at 18 deg of sideslip, above 30 m/s or below 15 deg/s of yaw; nothing happens on the
out lap or after any impact; the session stops after 3 off-tracks; the learned map and game folder are put back. A rough check of the
track's structures found none within 30 m outside that corner (unverified in the game). Checked offline only (`test_horizon.py`, dry
run). Not built: the steering sweeps and steps of the experiments table.

**Road-wheel angle: the car files were checked, as the experiments table asks.** The car file's default steering lock is 15 deg
(`SteerLockRange` 5.0 + 0.5 x setting 20). The fitted effective angle at full command is:

| Speed, m/s | 15 | 25 | 35 | 45 | 55 | 70 |
|---|---|---|---|---|---|---|
| Fitted road-wheel angle, deg | 16.4 | 8.6 | 6.4 | 4.8 | 3.6 | 2.8 |

- Fact: the lap check writes `Speed Sensitive Steering="0.6"` and `Steer Ratio Speed="25"` for every run, wheel runs included
  (`DRIVING_PROFILE` in `gtr2-lap-check.py`, written for the keyboard; recorded in `lap_results.jsonl` for the 2026-12-05 session). The
  profile as committed holds 0.1. `docs/analog-driving.md` still says 0.1 and 0 for this profile: not true of lap-check runs.
- Inference: this setting is the main reason the angle falls with speed; the fit cannot separate it from compliance or tyre effects.
- Answered by the user on 2026-12-06: speed-sensitive steering **is a driving aid and stays off**; the steering movement against speed is
  the automated driver's own job. Done: see "Speed sensitive steering off" below.

## Speed sensitive steering off (2026-12-06)

**Decision (user, 2026-12-06):** speed sensitive steering is a driving aid and is disabled; steering rate against speed matters in real
driving but belongs in the automated driving logic.

- **Done.** `DRIVING_PROFILE` in `gtr2-lap-check.py` sets `Speed Sensitive Steering` 0 and `Steer Ratio Speed` 0 (was 0.6 and 25), for
  every input device. The committed profile still holds 0.1 and 0; it is changed only for a run, as before.
- **The driver's logic for it already existed:** `follower.G_TABLE` is the wheel angle per unit of command by speed, and the designed
  follower commands angle over that gain (`--st-learn` can adapt it). It held the values measured with the aid on. A flat table (the
  standstill value 0.17 at every speed) was tried first: the out lap left the track at 49 m/s, so the car does not keep a constant angle
  per command at speed even without the aid (it understeers). The new table is the old one times the identified yaw response ratio
  (driver `--steer-id`, out lap, one session): 1.46 (20 to 29 m/s), 1.63 (30 to 39), 1.48 (40 to 49).
- **Measured with the aid off (second check, two flying laps, `--steer-id` yaw rate per command per m/s, k x 2.7 m = gain):**
  10 to 19 m/s 0.080 (0.216), 20 to 29 0.057 (0.153), 30 to 39 0.051 (0.139), 40 to 49 0.032 (0.087), 50 to 59 0.031 (0.084, n = 132),
  60 to 69 0.025 (0.068, n = 32). The table agrees within 0.01 from 25 to 45 m/s and 65 m/s; it holds 0.070 at 55 m/s (measured 0.084) and
  0.17 at 15 m/s (measured 0.216): not changed, because the two clean laps ran with it. Fact: those are the numbers; inference: the
  fall with speed is mostly the car's own response (tyres, understeer), not the aid.
- **The low speed lock override went too.** `Steer Ratio Speed` 25 had given the car more lock at pit speeds: the garage exit turned
  about a third slower without it (yaw rate about 25 deg/s against 37 at 5 m/s) and touched the pit wall at 4.6 m/s. The new model
  `sv2gowo-sss0` (driving_models.json) starts that turn 2 m earlier (`--box-margin 2.7`): the exit is clean (no pit impact).
- **Check result (model `sv2gowo-sss0`, `gtr2-explore.py --kind none --mode quick`, 2026-12-06):** two clean flying laps, 1:58.7
  and 1:58.0, no impacts, no track limits, one kerb strike. Not a baseline: two laps; sv2gowo scored 1:57.0 on average over ten with the
  aid on (its laps 2 and 3 in the step 0 session: 1:56.9 and 1:56.6).
- **What this invalidates.** Every earlier result of sv2gowo and the other models was with the aid on: the 14 of 14 clean sessions, the
  tuned limits and the lap times need a new baseline before they are compared with anything new. The step 1 car model was fitted on
  logs made with the aid on (its fitted full-command angle fall with speed is largely the aid): it must be refitted on logs from
  2026-12-06 on. The offline simulator `gtr2-follower-sim.py` takes its steering gain from `follower.steer_gain` and moves with the table.
  Old tables: `follower.G_TABLE_SSS06`.
- **Not done:** a new 10-lap baseline session (added 2026-12-24: the first five control sessions of December 9 serve as one: 1:57.6, none clean, all off at 1150 to 1190 m); the 55 m/s and 15 m/s table values; the slide provocation session at the new setting
  (next; it was stopped before driving when the aid was named, so no data of it was taken with the aid on).

## Step 2 first slide session (2026-12-06, steering aid off, `gtr2-explore.py --mode normal`)

Model `sv2gowo-sss0`, power provocation at 2600 to 2690 m of lap distance (the apex and exit of the right-hander at x -500, z 3, about
20 m/s, second gear), one level per flying lap, stop after 3 off-tracks. Files: `full_20261206_005622.csv`, `signals_20261206_010836.csv`,
`explore_20261206_005604.*`. The session ended on its stop condition; the learned map and the game folder were put back.

| Flying lap | Throttle at least | Peak steering | Peak sideslip | What happened |
|---|---|---|---|---|
| 1 | 0.50 | 0.69 | 5.9 deg | a small slide, the driver unwound the steering, clean lap 1:58.0 |
| 2 | 0.65 | 0.67 | 10.7 deg | a larger slide held for about 1.5 s; the driver counter-steered to -0.39 and kept the car on track, clean lap 1:57.5 |
| 3 | 0.80 | 0.67 | 18.6 deg at release | sideslip -6, -15, -29, -44 deg at 0.3 s steps: a spin, off the track, stopped at 457 s |
| 4 | 0.90 | 0.62 | 18.5 deg at release | -13, -30, -51, -76 deg at 0.3 s steps: a spin, off the track |

- Facts (read from the full log): the slide starts at the apex (steering 0.6 to 0.7, rear lateral force 11 to 12 kN on 8.4 to 9.2 kN of
  rear load, so about 1.3 of load) and grows with the throttle level; between 0.65 and 0.8 it stops being recoverable by the driver's
  counter-steer. Once past 15 deg the sideslip grows by about 30 to 40 deg per 0.3 s. Rear wheels turned only 15 to 19 percent faster
  than the ground speed when the slide began (0.8 and 0.9 levels): this is lateral breakaway, not wheelspin. The steering reversal took
  0.6 s at the human rate (2.2 per second), which is the same time the car needed to go from 6 to 29 deg.
- Inference: a model that is to catch this must see the onset (the first 5 to 10 deg) and act within about 0.2 s; reading the slide
  at 15 deg is too late. Not tested: whether the step 1 model (fitted with the aid on) predicts these passes; the refit and the held-out
  repeat the step 2 gate asks for are not done, so **the gate is open**, not failed.
- A flaw found: the third level was applied again when the car, after leaving the track, drove through the stretch a second time in
  the same lap, at 9.6 m/s, and spun (179.6 deg peak sideslip). That pass is not slide data. Fixed in `provoke.py` (a lap's level is used
  once; no provocation below 12 m/s); the table above leaves it out.
- Stop condition worked: 3 off-tracks (the two after lap 3's slide and one after lap 4's). About 15 minutes of game time.

## Data session and refit at the new setting (2026-12-06)

`gtr2-explore.py --kind none --laps 10` (model `sv2gowo-sss0`, steering aid off, map and game folder put back; `full_20261206_012713.csv`,
`signals_20261206_014817.csv`). **This is a data session, not a baseline:** one session.
- Flying laps 1 to 7 clean: 1:58.8, 1:57.7, 1:57.4, 1:57.3, 1:57.3, 1:57.8, 1:58.2 (mean 1:57.8; the aid-on sv2gowo mean was 1:57.0 over
  14 sessions). Laps 8 to 10: three off-tracks, all at 1156 to 1171 m of lap distance (x -1003 to -985, z -248 to -265, braking from
  61 m/s for the 1187 m corner), and the session stopped. Unknown whether the aid-off setting makes that entry less reliable (the aid-on
  runs were 14 of 14 clean) or whether one session is chance: it needs more sessions.
- Steering identification with the aid off, 10 laps (k, yaw rate per command per m/s): 0.098 (0 to 9 m/s), 0.075, 0.053, 0.053, 0.031,
  0.032, 0.024 (60 to 69 m/s): the same as the two-lap check within 10 percent, so the table of "Speed sensitive steering off" holds.
- **Step 1 refit** on that one log (`gtr2-vehicle-id.py --train 20261206_0148 --test 20261206_0054 20261206_0108 --slides 20261206_0108`;
  log selection now takes a time prefix after the date): position 1.0 s ahead 0.31 m median (hold 2.49), yaw 1.00 deg/s (hold 6.68),
  sideslip 0.14 deg (0.86): the position and yaw/sideslip gates PASS. The **slide gate FAILS** as before: of 2 recorded onsets (the
  first slide session) the model sees none (logged peak sideslip 25 deg, model 4 deg). Fitted wheel angle per command by speed bin:
  0.278, 0.19, 0.162, 0.15, 0.125, 0.113, 0.055 (the table in `follower.G_TABLE` is a yaw-response gain, a different quantity).
- Fact: the fit has about 1000 rows near the limit from ordinary driving and none from slides; the slides are only in the test.
  Inference: the rear curve past its peak is unknown to the model. Next: fit on the ordinary log together with the first slide session
  and test the slides on a repeat session (the step 2 gate), after which the refined model is judged again.

## Step 2 gate result (2026-12-06): FAILED, the work stops here

**Held-out repeat.** The slide session was repeated (`explore_20261206_015101.*`, `full_20261206_015119.csv`, `signals_20261206_020008.csv`,
provoker fixed) and the model refitted on the ordinary 10-lap log **plus** the first slide session, then tested on the repeat only
(`gtr2-vehicle-id.py --train 20261206_0148 20261206_0108 --test 20261206_0200 --slides 20261206_0200`).
- The slide is **repeatable**: peak sideslip at levels 0.50 and 0.65 was 5.9 and 11.7 deg in the first session, 5.7 and 12.4 deg in the
  repeat; level 0.8 passed 18 deg in both (-18.6 and -18.0) and ended in a spin. Fact. (The repeat's lap 3 spin left the car stopped at
  x -496, z -6, one track-limit event, the session ended there; laps 1 and 2 clean, 1:58.0 and 1:58.3.)
- Ordinary driving on the held-out repeat: position 1.0 s ahead 0.30 m median (holding speed: 2.40), yaw rate 1.00 deg/s (6.94),
  sideslip 0.15 deg (0.90): the position and the yaw/sideslip gates PASS again.
- **Slide gate: FAIL, 0 of 2 recorded onsets.** Logged peak sideslip within 1 s of the onset 24.4 deg (median), the model 6.1 deg; the
  rear never passes its peak (10.5 deg) in time. Fitting on the slide session did not change that (before: model 4.0 deg, 0 of 2).
  Calm windows where the model slides anyway: 0 of 1496 (so it is not simply too eager).
- Result under the plan's rule ("a failed gate stops the work there and is recorded"): **steps 3 to 10 do not start.** The model that
  exists is good for ordinary driving (position, yaw rate, sideslip about 1 s ahead) and does not know the breakaway.
- Inference, not tested: the single-track model with one tyre curve per axle and the combined-slip terms fitted so far does not
  reproduce this breakaway; the slides begin at the apex under 0.8 throttle with 0.6 to 0.7 steering and the rear force saturates at
  1.3 of load (see the table above). Candidate causes to test, in this order: (1) the driven rear tyre's combined slip (traction force
  taking the lateral share) is too weak in the model; (2) the load transfer from the throttle and steering on the rear axle; (3) tyre
  temperature or wear changing the peak between the fit logs and the slide laps (the slide laps are laps 1 to 3 of a session, the
  fit log is a 10-lap session). Each is a change of the model, to be judged on the same held-out repeat.
- Decision for the user: carry on with a model change (the three candidates above), or stop the `horizon` model at "ordinary driving
  predicted, slides not" and put the effort elsewhere (the new 10-lap baseline of `sv2gowo-sss0`, its reliability at 1156 m).

## Step 2 follow-up: why the model misses the slide, and one fix (2026-12-06, offline)

- **Cause found in the logs (fact).** Rear force over rear load against the rear slip angle, read from the first slide session: 0.93 at
  4 deg, 1.28 at 5.5 deg, then 1.2 to 1.3 flat up to 30 deg and beyond (the force does not fall, it stops rising). The fitted rear
  curve (D 1.54) kept rising to 1.67 by 8 to 10 deg: it was fitted on ordinary driving, where fewer than 1 row in 100 has a rear slip
  above 6 deg, so the far end of the curve was a guess, too grippy by about 30 percent.
- **Fix tried:** `gtr2-vehicle-id.py --slip-weight CAP`: rear force rows at rare slip angles count up to CAP times more (square root of the
  commonest 2-degree bin's count over the row's own bin). Default 0 = off (the step 1 numbers are unchanged).
- **Result, fit on the 10-lap log and the first slide session, tested on the repeat:** the slide gate PASSES, caps 4, 8 and 16 alike: the
  rear passes its peak in time on 2 of 2 onsets (model peak sideslip 7.5 to 14.7 deg, logged 24; before the fix 6.1), no slides in 0 of
  1496 calm windows after refinement, position 0.30 to 0.31 m, yaw 1.0 to 1.05 deg/s, sideslip 0.16 to 0.17 deg (all unchanged).
  Rear curve D 1.44 to 1.45 (was 1.54).
- **But it does not hold when the sessions are swapped:** fit on the 10-lap log and the repeat, tested on the first slide session:
  **0 of 2** (model peak 4.5 deg, logged 25). Fact. So one direction passes (3 caps) and the other fails; each test has only 2 onsets.
  The gate "closes on a held-out repeat" is therefore **not established**: the fix moves the model most of the way and sits at the edge.
- **Reading:** an improvement that is real in size (the peak the model reaches in the first slide went from 6 to 7.5 or more) and
  fragile in outcome, because the test has two events and the pass line (peak past 8.2 to 8.4 deg) lies between the two directions.
  Decision options: (a) more slide sessions to get 8 to 10 onsets in total and judge on all of them, each session about 15 minutes of
  game time; (b) stop the model at "slides roughly predicted" and move on; (c) test the other two candidate causes (load transfer,
  tyre temperature) first. Steps 3 to 10 still wait for the gate.

## Step 2 gate, four slide sessions, leave one session out (2026-12-06)

Two more slide sessions ran (`explore_20261206_020854.*`, `explore_20261206_022146.*`; same pattern: 6.0 and 6.4 deg at level 0.5, 13.6 and
13.7 deg at 0.65, spin at 0.8; the second also at 0.9 and 1.0). Over the four sessions, each in turn left out of the fit (the fit: the
10-lap log plus the other three), the rear passes its peak in time on:

| Left-out session | Onsets | With `--slip-weight 8` | Without |
|---|---|---|---|
| first (0108) | 2 | 0 | 0 |
| repeat (0200) | 2 | 2 | 2 |
| third (0221) | 2 | 1 | 1 |
| fourth (0236) | 2 | 2 | 2 |
| **all** | 8 | **5 of 8** | **5 of 8** |

- **Correction of the section above:** the slip weighting changes nothing here (5 of 8 either way, and the model's peak sideslip within 1 s
  moves by less than 1.5 deg). Its earlier effect, 2 of 2 on the repeat against 0 of 2 without, came from which slide sessions were in the
  fit, not from the weights. What closes the gap is slide data in the fit; the cause named above (a rear curve fitted on ordinary driving
  only) stands, the fix does not.
- **Gate (rear saturates in time on most recorded slides): met, narrowly:** 5 of 8 held-out onsets, no slides in calm windows (0 or 1 of
  about 2000 windows); position and yaw/sideslip gates pass as before. Caveats: the criterion is weak (the rear passes its peak in time,
  the model's peak sideslip within 1 s is 4.5 to 8.4 deg against 25 to 27 logged, so the **size** of the slide is not reproduced, and the
  first session fails 0 of 2 in every variant). Step 2's gate, "each chosen gap closes on a held-out repeat", is taken as passed for the
  rear axle, with these limits.
- Model files: `horizon_model_sss0*.json` in `gtr2_driving/learned/` are test outputs (git-ignored); no model is promoted. Step 3
  (`grip.py` and attribution on the logs, offline) is next.

## Step 3 result (2026-12-06, offline, `gtr2-grip-attrib.py`, `gtr2_driving/horizon/grip.py`)

Rear axle only. Per row: measured rear force over load against the fitted model's at the same slip angle and load, for rows from 1.5 deg
(or 4 deg) of rear slip, above 15 m/s, with the forward acceleration under 3 m/s^2 (so the combined-slip terms stay near 1); medians per
20 m bin of lap distance. The model: the one fitted on all six new-setting logs (`horizon_model_sss0all.json`, git-ignored). Six logs
of 2026-12-06 (the 10-lap log, four slide sessions, one check), flying laps only. The front axle needs the steering model too and is not done.

- **Local scales stable across sessions: PASS.** From 1.5 deg: 43 bins with at least 3 sets (each log, and the odd and the even laps of
  the 10-lap log); the standard deviation of a bin's ratio across the sets has a median 0.011, and every bin is under 0.10* (from 4 deg:
  21 bins, 0.010). Odd against even laps of the 10-lap log: correlation of the bin medians 0.96 (0.90 from 4 deg).
- **Force deficits before off-tracks: not established, too few events.** Of the 12 recorded off-tracks only 3 have rear force data in the 3
  seconds before them (the others come after the rear stopped being informative, or in the provoked spins at low speed). Those 3: a ratio
  under 0.85 in 3 of 3, against 30 percent of 3-second windows elsewhere (1386); under 0.75: 2 of 3 against 3 percent. The direction is
  the one the gate asks for; three events cannot carry it.
- **Floor bins of the learned map (18 bins at 0.6, 0.606): partly explained.** Where there are data (238 rows from 1.5 deg, in 680 to
  720 m and 3100 to 3120 m, plus 320 to 340 m and 4570 to 4900 m) the measured rear force is the model's: median ratio 0.94 inside the
  floor bins, 0.94 elsewhere; per bin 0.91 to 1.10. So those floors do not come from a force deficit that the log shows. **Fact**: the
  chicane bins (2900 to 3060 m) have no informative rows at all (the car passes below 1.5 deg of rear slip, or under hard driving or
  braking), so there the floor is neither confirmed nor refuted by force. **Inference:** the floor values are plan or control limits, not
  grip measurements.
- **Gate (3): partly met.** Stability met; the off-track link and the chicane floor bins are not established. No change to the driver
  follows from it yet: the planner (step 4) and the attribution rules need a front-axle estimate and more off-track events first.
- Offline checks: `test_horizon.py` (`check_grip`, a rear axle at 0.8 of the model's force reads 0.8).

## Step 4 result (2026-12-06, offline, `gtr2-plan-check.py`, `gtr2_driving/horizon/planner.py`)

The planner takes a path and the fitted car model (`horizon_model_sss0all.json`) and returns the quasi-steady minimum-time speed profile:
cornering limit from the two axles' peak forces at the speed's own loads (downforce included), driving and braking from the model's own
longitudinal law, each reduced by the friction ellipse for the lateral acceleration in use, one forward and one backward pass. It does not
choose a line: here the path is flying lap 4 of the 10-lap session of 2026-12-06 (4875 m, 5 m points, closed), the speeds delivered are from
its six clean laps. Offline check: `test_horizon.py` (`check_planner`: a steady circle, tighter is slower, braking into and accelerating
out of a bend).

- Lap estimate on that path with 100 percent of the model's peak lateral capacity: **108.5 s (1:48.5)**; the lap driven 117.3 s (1:57.3);
  the real pole 105.8 s (1:45.8; the 2005 FIA GT overall pole, a Chevrolet Corvette C5-R GT1; best MC12 1:46.2). Correction 2026-12-06 (step 5): the first version of this section gave 117.5 s and 0.60 and 0.68 of
  driven in the first and last 250 m; that was a fault in the curvature of the closed path (the closing step added no whole turn, so one
  point read a curvature of 1.26 per metre), fixed in `horizon/lappath.py`. The numbers here are the corrected ones.
- The plan is 1.01 to 1.14 times the best driven speed per 250 m. Over 1.05 times on **47 percent** of the path, over 1.15 times
  on 6 percent. The largest excess is where the learned map has its floor bins: 2500 to 3250 m (1.12, 1.08, 1.14: the 2624 m corner and
  the chicane), and at 250 to 500 m (1.09); the plan agrees with the driver within 2 percent on the first 250 m, 3250 to 3500 m and
  4000 to 4250 m. The plan is an idealised quasi-steady bound (no lag, no line choice, no front limit): that it sits 2.7 s over the real pole
  is not evidence either way.
- In bends (curvature over 0.004 per metre, 29 percent of the path) the driven laps used a median 63 percent of the model's peak lateral
  capacity: 59 percent where the plan is over 1.05 times the driven, 68 percent in the other bends.
- **Gate (no planned speed over what clean laps delivered by more than 5 percent, without force evidence): not met as written.** 45 percent
  of the path is over; the only evidence for room there is the model's own capacity, which has no support from measured force (the rear
  force ratio is 0.94 where measured and the chicane has no informative rows, step 3). So **no gain is claimed**: the planner shows where
  the driver runs below the model's peak, not that the car can go faster there; only a game session with the pedals or the line changed can
  tell, and that is step 7 onward.
- Consistent with step 3: the floor bins are where the plan is furthest above the driven speed and where the force data show no deficit.
- Not done: the planner does not choose the line (the existing `racingline.py` does), no front-axle limit, no tyre temperature or wear,
  and the comparison against the AI's lap.

## Step 5 result (2026-12-06, offline, `gtr2-controller-check.py`, `gtr2_driving/horizon/controller.py`, `plant.py`)

**Built.** `controller.py`: sampled steering and pedal sequences (cross-entropy method: 96 candidates on 6 knots over 1.5 s, two rounds
a solve, warm start shifted by the 40 ms control period), each rolled out through the rack models and the fitted car model, scored for
leaving the corridor, heading, rear and front slip beyond 7 deg, speed over and under the planner's profile, and input activity; the
first action is applied and the solve repeated. Every candidate is rolled out under two grip scales (1.0 and 0.88 of the fitted peak) and
scored by the mean of the two costs and the worse of them (a line that only works at the nominal grip is not chosen). `plant.py` is the
stand-in car: the same model at 100 Hz with the grip scaled, extra actuator delay and the rack models. `lappath.py` holds the path code
shared with `gtr2-plan-check.py` (and the fix of the closing curvature, see step 4). The corridor is a proxy: 4 m either side of the
driven lap-4 line (the judge's own geometry is not used here); the controller plans with 0.9 m less for the car's width.

**Result.**
- Whole lap (4800 m of the 4880 m path, rolling start at the start of the path), plant grip 0.90, controller unaware: **clean in 4 of 4**
  (seeds 1 and 2, with 0 and with 60 ms more actuator delay in the plant, the controller not told): 116.0, 116.0, 117.3 and 116.7 s,
  furthest 2.4 to 3.2 m from the line (limit 4.0), rear slip up to 6.4, 7.9, 15.8 and 9.1 deg. The mean speed is 0.91 to 0.92 of the planner's
  profile (which assumes full grip). Sections of 700 m after a 300 m run-in: clean at grip 1.05 and at 0.90 with 60 ms more delay.
- **Gate (stays in the corridor with grip 10 percent off): met on this path, with these caveats.** The path, the plant's car and
  the model are the same data, the corridor is a proxy, and the weights were tuned on a failing corner of the same path (below). It says
  the controller is not fragile to a grip or delay change; it says nothing about the real car.
- **Faults found and fixed on the way (the point of the step):** (1) the gear logic picked the gear of most thrust, which stuck in
  first gear at the rev limit at 27.5 m/s; now the lowest gear under 96 percent of the limit (an automatic's shift point). (2) with the
  slip weight 40 the seed-2 lap spun at 1136 m (rear slip 27 deg after a 0.7 steering command into the left sweeper at 55 m/s) and
  the lap with 60 ms more delay spun at 2030 m; weight 400 and 4000 both fixed the corner (rear slip up to 10.1 and 8.3 deg), 1000 was
  taken as the middle of the bracket (40, 400, 4000) and then run on the four laps above; a yaw-rate cost (1 and 5) changed nothing and
  stays at 0. (3) Without the second grip scale (candidates scored at the nominal grip only) the same corner at grip 0.90 left the
  corridor by 0.4 m; with it the run was clean (one comparison each, seed 1, no replicate). (4) a section started cold on the straight
  into the braking zone (no run-in) left the corridor with 60 ms more delay, an artefact of the start; sections now have a 300 m run-in.
- **Compute: not at the step 6 gate.** Median solve 68 ms, 99th percentile 69 to 73 ms, the slowest single solve 88 to 123 ms
  (numpy, one thread, 96 candidates times 2 grip scales, 38 steps of 40 ms). Step 6 needs the 99th percentile under 20 ms with the game
  running. Cost is per numpy call, not per candidate (64 candidates took the same time, 192 candidates at 0.075 s steps took 42 ms).
- Not done: the controller does not see the real track corridor (judge geometry), kerbs, traffic, a front-axle limit or the
  recovery hand-over of `guard.py`; the delay is not estimated (a delay told to the controller helped nothing in the one test); the
  start of the lap is a rolling start at 0.97 of the plan, not the garage.

## Step 6 preparation (2026-12-06, offline; the game session is below once run)

- **Solve time.** The controller's rollout was rewritten for speed (`controller.py`, `_rollout_cost`: the speed-only parts of the model
  tabulated at 0.25 m/s, the input racks solved once per candidate for all grip scales, the path lookups and costs done for all steps
  at once after the loop). It agrees with the plain version (`_reference_cost`, the model's own functions): correlation 1.0000 over
  192 random candidates at five places on the lap, median difference 0.1 percent, largest 2.8 percent, the same best candidate. With a
  prediction step of 0.06 s and one sampling round a solve (it was 0.04 s and two) the median solve is **11 ms, 99th percentile
  12 to 14 ms, slowest 17 to 22 ms** over whole laps (one core of this machine, nothing else running). The whole lap against the plant
  stayed clean in 7 of 7 runs with these settings (plant grip 0.85, 0.90, 1.00 and 1.05, extra delay 0 and 60 ms, seeds 1 to 3), furthest
  2.8 to 3.3 m from the line, 112.5 to 115.6 s (the model's speed profile 108.5 s).
- **Estimator mapping, checked against the log.** `yaw` is the heading in degrees, clockwise from north in the frame X = -x, Y = -z
  (it differs from the heading of the motion by the sideslip: 97.7 against 98.0 deg); `ry` is the yaw rate (correlation 0.95 with the rate of the
  heading of the motion); the car's forward speed is minus the local `vz`, its rightward speed minus the local `vx`; the rack positions
  are `pos_steer`, `pos_duty`, `pos_brake`.
- **Shadow replay (`gtr2-shadow-replay.py`)**: the controller shadows flying lap 5 of the 2026-12-06 log, on the path of lap 4, a solve
  every 40 ms from the logged state. Steering goal against the driver's command: correlation 0.87, rms difference 0.14 of full lock (the
  driver's own rms 0.19); pedal goal correlation 0.85, rms difference 0.36. 19 of 2932 solves (0.6 percent) differ by more than 0.4 of
  full lock, mostly at turn-in and at brake release (the driver and the controller are a few tens of milliseconds apart in when to turn),
  at 470, 629, 1096, 2454, 2571 and 4521 to 4560 m; none is at a place where the driver was off its line (it is within 0.9 m of the path
  throughout). Not explained further: the controller's proposals are for a car that follows its plan, the recorded car follows the driver.
- **Shadow worker** (`horizon/shadow.py`, `shadow_worker.py`, driver option `--shadow`): the driver packs a 120-byte state every 40 ms
  and writes it to a pipe; a second process solves and writes `shadow_*.csv` (state, driver command, proposal, solve time, packet
  to answer time) and prints a summary. The driver never waits for the answer. Streaming the recorded rows through the real worker
  gives answers within 0.07 of full lock of the in-process ones (a different random stream).

## Step 6 result (2026-12-06, one game session, `gtr2-explore.py --kind none --laps 3 --shadow`)

`sv2gowo-sss0` drove three flying laps with the shadow worker running beside it (the controller solving on the telemetry, nothing sent
to the car). The laps were 118.93, 117.20 and 117.55 s (1:58.9, 1:57.2, 1:57.6), all clean, no impacts, no track-limit violations.
Logs `full_20261206_041254.csv` (21945 rows) and `shadow_20261206_041254.csv` (10973 solves), both in `gtr2_ui/runs/`.

| Gate (step 6) | Measured | |
|---|---|---|
| 99th percentile solve under 20 ms with the game running | median 11.1 ms, **99th 14.5 ms**, max 22.6 ms | met |
| loop period unchanged | median 23.50 ms in both this session and the step 0 session; 99th 26.0 ms in both; slowest 40 ms against 30 ms (one loop, none over 50 ms) | met |
| large disagreements explained | 13 clusters (33 of 7548 solves, 0.4 percent) where the steering goals differ by more than 0.4 of full lock | partly |

- Disagreements: steering goal against the driver's command, correlation 0.87, rms difference 0.135 of full lock (driver's rms 0.189);
  pedal correlation 0.85, rms difference 0.36. Of the 13 clusters, 5 are a difference in timing (the driver reaches the controller's value
  within half a second: at 472, 1099, 1101, 3102 and 4521 m); in 8 the controller asks for a larger steering angle at the same place and with
  the same sign (507, 645, 1026, 1405, 2452 to 2453, 3072 m) and the driver does not reach it: for example 0.62 against 0.20 at 2453 m, 47 m/s,
  where the controller turns in earlier. Cause not found: the controller's own plan, a wrong model gain at that speed and a late driver are
  all possible; the game session cannot separate them, step 7 can (the controller steers and the result is measured).
- The packet-to-answer time was median 11.2 ms, 99th 15.1 ms; the slowest 272 ms was the first half second after the worker started.
- Not exact: the rack position sent for the steering is the axis position, which the driver's own scale (`shared["scale"]`, about 0.74
  of the command in this session) shrinks against the command the model's rack takes; step 7 divides by it.
- The driver's distance from the lap-4 path: median 0.06 m, largest 2.2 m; speed against the planner's profile median 0.94.
- **Gate result: met** (the third criterion is partly met, and is recorded as such).

## Step 7 and 8 result (2026-12-06, eleven game sessions, `gtr2-explore.py --kind none --control [--pedals]`): step 8 gate met, step 7 as written not

The controller (`horizon/controller.py`) steers the flying laps of `sv2gowo-sss0` through the shadow worker (`--control`, steering only) and, in step 8, also
drives the throttle and brake (`--pedals`). The driver (`designed`) keeps the clutch and gears and takes the steering back when there is no answer fresher than
0.15 s, when the car is over 4.5 m from the path (`--horizon-off`) or when its sideslip is over 10 degrees (`--horizon-beta`). Every session had the stop
condition `--offtracks 1`.

| Session | Controls | Settings | Result |
|---|---|---|---|
| 1 | steering | first corridor | 2 clean flying laps, then stopped |
| 2 | steering | corridor a plain +-4 m proxy | off-track on lap 1 |
| 3, 4 | steering and pedals | pedal plan inconsistent with the steering plan | off-track on lap 1 |
| 5 | steering and pedals | boundary and structure corridor | lap 1 clean (129.66 s), off-track on lap 2 at 2100 m |
| 6 | steering | structure aware corridor | off-track on lap 1 at 2100 m |
| 7 | steering | line weight 0.3 (was 0.02) | off-track on lap 1 at 2100 m |
| 8 | steering | + planning grips 0.85 and 0.7 (were 1.0 and 0.88) | lap 1 clean, off-track on lap 2 at 1460 m |
| 9 | steering and pedals | same as 8 | 3 flying laps, all clean (128.6 s, then 2:08 to 2:14), 0 hand-backs |
| 10 | steering and pedals | same | **10 flying laps, all clean** (121.9 to 132.3 s, mean 124.9 s; 0 impacts, 0 track-limit violations), 2 short hand-backs for sideslip over 10 degrees (50 loops of 52751) |
| 11 | steering and pedals | same | 3 flying laps, all clean (124.05, 122.87, 124.22 s), 0 hand-backs |

- **Step 8 gate (clean in 3 of 3 sessions): met** (sessions 9, 10, 11: 16 flying laps, all clean). Solve time in the game: median 11.6 to 11.8 ms,
  99th percentile 13.5 to 13.7 ms, slowest 22 ms, so the step 6 limit still holds with the controller driving.
- **Step 7 gate as written (steering only, `designed` pedals, 10 clean flying laps): not met.** Its best result was lap 1 clean then an off-track (session 8). The
  10-lap clean run exists only with the controller on the pedals as well, which is what step 8 is. Reason, from session 8 (not proven): with the driver on the pedals the
  controller plans its steering against its own speed plan, and the driver brakes differently (at 1441 m it was braking at 0.4 while the controller had planned
  something else), so the plan and the car disagree.
- **The failures at 2100 m and 1460 m had one pattern:** the controller approached the corner 1 to 3.5 m inside the guide path while braking (the `designed` driver stays
  within 0.4 m), then ran 4 to 5 m wide on the exit. Open-loop, the fitted model matches the logged yaw at the 2100 m entry to within 7 to 14 percent (steering
  command divided by the driver's scale 0.74) but over-predicts the yaw in the mid-corner at 33 m/s by about 25 percent, so the real front has less grip there than
  the model's. An offline plant with 0.7 of the model's grip reproduces the failure at 2100 m. Planning under grips 0.85 and 0.7 instead of 1.0 and 0.88 cleared it
  offline (plant grips 0.7, 0.8, 1.0) and in the game. A larger line weight (0.3) alone did not. This is a conservative grip, not a better model: the cost is the
  pace below.
- **Pace: not competitive yet.** The controller's laps average 124.9 s, 1:57.8 for `designed` at the same setting: about 7 s slower (laps 7 and 8 of session 10 were 132 and 131 s,
  where the controller handed back twice for sideslip over 10 degrees at x -553 z -80 and at 2100 m). The step 9 gate (all clean and at least 0.1 s under the base)
  is therefore far away; step 9 (progress objective, lap learning) and step 10 (paired queues) are not started. Whole laps offline at the new grips were not re-run.
- **Changed for this:** `controller.py` (line weight 0.3, planning grips 0.85 and 0.7), `plant.py` (rack history long enough for a delay of 60 ms: the check crashed
  with a longer delay), the corridor and judge changes of the earlier sessions (`lappath.rooms`, `gtr2-controller-check.py`). `test_horizon.py` passes in quick mode.

## Step 9 first attempt (2026-12-06, one game session, planning grips bisected): no pace gain, gate far away

New option `--grips` (`gtr2-explore.py`, `--horizon-grips` of the driver, `--grips` of the worker): the grip scales the controller plans under.
Session 12 at 0.93 and 0.8 (between 1.0 and 0.88, which went off at 2100 m, and 0.85 and 0.7, which stayed clean): 3 flying laps, all clean
(130.23, 132.28, 122.23 s), 23 hand-backs for sideslip over 10 degrees at 2100 m (x -580, z -466) in laps 1 and 2, the slow laps. Mean 128.2 s against 124.9 s at
0.85 and 0.7: less grip margin gave no speed, the car slid at the corner that failed before. Where the controller loses time against `designed` (laps 1 to 6
of session 10 against the three step 6 laps, per 100 m): about 5 s over the lap, 1.0 s at 3100 to 3200 m (the chicane exit), 0.5 s at 1400 to 1500 m, 0.3 to 0.4 s
at 2600 to 2700, 3200 to 3300 and 3900 to 4000 m, the rest spread. Offline, the grips change a 450 m section by 0.2 s at most, so a lap by about 2 s. The step 9 gate
(all clean and at least 0.1 s under the same-queue base) is not close; what would be needed is a measured front grip per place (grip.py has the rear axle only; the log
has the load and lateral force of every wheel) and a controller that gets the corner entry line right without planning under 0.7. Not started.

Front axle force against the model (`gtr2-front-grip.py`, per-wheel values of the full-rate log, two `designed` logs, wheel angle from the rack position over the driver's scale 0.74, so good to
about 10 percent): the measured front force is the model's nearly everywhere. Steady rows (5728): median ratio 1.04, 10th percentile 0.96; per 100 m 0.99 to 1.12, including 2100 to 2200 m
(1.10) and 1400 to 1500 m (1.02), the two corners where the controller ran wide. Under braking (7922 rows): median 1.02, 10th percentile 0.89; four places under 0.95: 2500 to 2600 m (0.92),
3000 to 3100 m (0.86), 3100 to 3200 m (0.83) and 3700 to 3800 m (0.93). So the front is **not** short of grip at the corners that failed, and a per-place front grip scale learned from
`designed` laps would be 1.0 at those and 0.83 to 0.93 at the chicane and two more places. **Conclusion:** the controller's failures at 2100 m and 1460 m are not a grip-model error; planning under 0.85 and 0.7
there is a patch for the controller's own line (the early inside entry while braking), which is where the work would go (the cost's heading and terminal terms, or the first knots of the plan), and the
front deficit at 3000 to 3200 m is a real, separate finding that the planner's profile (step 4) does not carry.

Under-speed weight (`under`, the cost of running below the planner's speed; 0.05 in the controller, all 16 clean laps above): offline, whole laps at the model grips 0.85 and 0.7 are clean at 0.05, 0.25
and 1.0 and get faster (plant grip 0.85: 118.2, 114.5, 113.3 s; plant grip 1.0: 115.9, 113.1, 110.6 s). In the game, 3 flying laps each: **0.25** lap 1 clean in 120.46 s (4.5 s under the 124.9 s mean), then an off-track on lap 2
at 2100 m, entering at 40 m/s; **0.12** lap 1 clean in 130.32 s with 73 hand-backs (55 sideslip over 10 degrees, 18 over 4 m from the path), then an off-track on lap 2 at x -985, z -265 (about 1150 m, 32 m/s). Both
reverted: 0.05 stays. The offline plant is 7 s a lap faster than the game at the same settings (115 to 118 s against 125 s) and does not predict where the game goes off, so offline sweeps of the weights say little about the
game; the pace question needs a plant that reproduces the game's corners, or game sessions in numbers the project does not have time for (a clean 10-lap session takes 25 minutes).

**Gear table (found by comparing the game's laps with the offline plant, per 100 m):** the controller assumed the lowest gear under the rev limit, which is first gear up to 28 m/s; the driver's own rule
(`cargears.best_gear`, `--gear-first-max 8`) uses first gear only below 8 m/s and second from there to about 38 m/s. At the 2600 m hairpin the plan expected about 8 m/s^2 out of the corner and the game gave 3 to 5.
`controller.gear_table` now follows the driver's rule (the gear with the most wheel thrust under 0.95 of the rev limit, first only below 8 m/s). Offline the lap barely changes (116.5 s against 115.9 s at plant grip 1.0).
Game, 3 flying laps, steering and pedals: **122.06, 120.05, 120.40 s, all clean, 0 hand-backs**, about 4 s faster than the 124.9 s mean before (0.85 and 0.7, under-speed 0.05). The 0.7 minimum speed at the hairpin
exits stays the main difference to the offline plant (14 against 17 m/s at 2600 m).

**10-lap session with the new gear table (session 16):** laps 1 to 3 clean (122.49, 122.75, 121.17 s), then an off-track on lap 4 at 2100 m after 188 hand-backs for sideslip and distance. The slide
starts at 2071 to 2086 m at 36 to 32 m/s: the brake (about 0.45) is released and the controller unwinds its steering (-0.29 to -0.03) while the car is still rotating; sideslip 4, 8, 13, 17, 19 degrees in
0.8 s, then the controller counter-steers (+0.19) and applies 0.5 throttle at 18 degrees, and the car leaves the road at 2180 m. The 2100 m corner is the one place that fails (6 of the 8 off-tracks of this
work, and the source of most hand-backs even in clean sessions). Checked and **not** the cause: the car model's yaw and sideslip in braking corners, tested open loop on 73 windows of 0.8 s of `designed` laps
(model against actual yaw change 0.96, mean absolute error 2.0 degrees; making the combined braking and cornering terms stronger makes it worse: 2 times on the rear gives 1.34 and 7.8 degrees). The rear delivers
0.92 of the model's force under braking (steady rows 0.94), the front 1.0 to 1.1. So the model is right on the states `designed` drives through; the controller takes the corner into states `designed` does not
visit (trail braking released late with the steering unwound), where the model has no data. Next in this direction: a cost or constraint that keeps the brake and the steering released together (no steering
unwinding while the rear carries more than a few degrees of slip), or data from the controller's own laps in the fit.

**Slip cap 5 degrees (session 17, 10 flying laps, steering and pedals): all 10 clean** (124.50, 124.60, 124.52, 124.75, 124.38, 123.44, 124.22, 133.95, 124.92, 124.32 s; mean 125.1 s, 124.4 s without lap 8), 0 impacts, 0 track limit
violations, 167 hand-backs (129 for sideslip over 10 degrees, 38 for more than 4 m from the path), the slowest lap (lap 8, 133.95 s) with the hand-backs at x -554, z -86 (about 600 m, 42 m/s). The controller's slip
cap (the rear and front slip angle above which its cost rises steeply) went from 7 to 5 degrees, under the rear's modelled peak of about 5.5; offline whole lap at plant grip 0.9: clean, 119.4 s. **This is the second clean
10-lap session of the controller on steering and pedals** (the first was session 10, with the older gear table and the 7 degree cap). Pace unchanged: about 6 to 7 s a lap slower than `designed`.

**Under-speed weight 0.25 with the 5 degree cap (session 18):** laps 1 and 2 clean in 120.18 and 120.04 s (about 4.4 s faster than the 124.4 s of session 17), then an off-track on lap 3 at 2100 m (a sideslip hand-back at
x -587, z -469, 35 m/s, the same slide). Reverted to 0.05. So the faster setting costs the 2100 m corner each time: that corner sets the pace the controller can carry on 0.05 and no weight or cap tried so far
moves it (0.12 failed elsewhere, 0.25 fails there). The two clean 10-lap sessions (10 and 17) are the base for the next work.

**Step 7 as written, re-run (session 19: controller steers with the current settings, `designed` on the pedals, 10 laps asked): off-track on lap 1 at 2100 m** (x -545, z -441, 31 m/s), no hand-back first, 0 clean flying
laps. With the same controller settings the controller on both steering and pedals flew 10 of 10 clean (session 17). The difference is the pedals: `designed` brakes and releases where its own plan says, the controller steers for a speed and a
brake release it planned itself, and at 2100 m the two disagree (the slide starts as the brake is released). **Step 7 as written is therefore not met, and not reachable by tuning the steering side**; the steering-only
arrangement is a mismatch, and step 8 (one planner for the pedals and the steering) is the arrangement that works. This is recorded as a failed gate of step 7 with that explanation, not a pass.

**An offline screen that reproduces the 2100 m failure, and its limit (sessions 19 and 20, 2026-12-06):** `gtr2-controller-check.py --grip 0.75 --section 1850 450 --lead 300` on a plant with 0.75 of the model's grip separates the settings
the game separated at that corner: under-speed weight 0.05 is clean (3.7 m from the line), 0.25 and 0.15 go out (6.4 and 4.5 m), as does a heading weight of 1.5, a corridor margin of 1.5, a control rate weight of 4 and a slip cap of 4 degrees.
Planning under 0.75 and 0.6 with the weight at 0.25 was the one candidate clean at plant grips 0.7 and 0.75 on that section (17.2 s against 17.4 s for the baseline), but **game session 20 with it went off-track on lap 1 at x -488, z 0** (about 1000 m, a spin from 17.5 m/s, 40 sideslip
hand-backs): a different corner. A whole lap at plant grips 0.75 and 0.7 (offline) shows the baseline (0.05, 0.85 and 0.7) clean at 0.75 (124.9 s) and spinning at 0.7, the candidate clean at 0.75 (121.4 s) and out at 0.7: neither is robust to 0.7 of the model's grip, and the section
screen alone missed the corner the game failed at. Whole-lap screens at 0.75 and 0.7 are the minimum before a game session. Reverted: the committed settings (0.05, 0.85 and 0.7, 5 degree cap) stay.

**Whole-lap plant at 0.75 of the model's grip, and the repeat of the 0.25 candidate (session 21):** the plant at grip 0.75 matches the game in lap time (baseline 124.9 to 126.3 s offline over seeds 1 to 4, 125.1 s in game session 17) and in where
the faster settings fail. Seeds 1 to 4: baseline (0.05, 0.85 and 0.7) clean in 3 of 4 (one spin at 3186 m), candidate (0.25, 0.75 and 0.6) clean in 4 of 4 at 120.6 to 121.6 s. **Game session 21 (the candidate again, 10 laps asked):** 5 clean laps
(123.57, 121.49, 121.86, 120.63, 122.95 s; mean 122.1 s, 2.3 s under session 17) then an off-track on lap 6 at x -996, z -293 (about 1150 m, 28 m/s, the corner where the designed driver's own 10-lap session also failed three times). With session 20
(lap 1 at x -488, z 0) the candidate is 0 for 2 over ten laps in the game, against 2 for 2 clean 10-lap sessions for the baseline (10 and 17, 20 clean laps). Reverted again. The offline plant calls the candidate clean 4 of 4 and does not see either game failure place, so
**the offline screen does not predict the game's failures away from 2100 m**; what is missing from the plant is not known (the corners at about 1000 and 1150 m, hand-backs for sideslip at 40 m/s in lap 6). Conclusion for step 9: no setting tried is both clean over 10 laps and faster than the baseline;
the best clean pace is the baseline's 124.4 s mean (session 17), 6 to 7 s behind `designed`.

**Where the controller's line differs from the path, and what is not the cause (looking for what the offline plant lacks):** session 21 lap 6 (the 1150 m failure) shows the same sequence as 2100 m: in the braking zone before the corner the controller is 2.9 m off the path
at 1059 m (the `designed` driver is within 0.4 m), the brake is released with 0.25 throttle at 1112 m, sideslip 8 to 11 degrees at 40 m/s in the turn-in (1112 to 1136 m), then the car runs 9 m wide. Over the 10 laps of session 17 the controller's mean offset is under 1 m
almost everywhere (largest -1.7 m at 600 m, -1.35 m at 1000 m, -1.27 m at 2200 m, +1.36 m at 3600 m, against 0.0 to 0.14 m for `designed`), so the 3 m excursions are tails of single laps, not a constant bias. A pull of the car under braking with the wheel straight is
too small to explain them (mean yaw rate -0.013 rad/s braking, -0.007 coasting: about 1.3 m over a 100 m brake zone, which the steering loop removes). What remains unexplained: why the controller sometimes drifts 3 m off the line on the approach, and why the turn-in then
carries 8 to 11 degrees of sideslip although its cost caps the slip at 5 degrees. The next step is a per-solve comparison of the controller's predicted sideslip 0.3 to 0.6 s ahead against what the car did, in the failing laps (the shadow log has the state but not the prediction;
the worker would have to write its predicted trajectory).

**The grass edge (session 23): 10 of 10 flying laps clean with the faster setting.** Cause found for the failures of the faster setting: the wheel surfaces in the full log show that in the 1150 m failure (session 22, lap 3) the left wheels were on grass and kerb from
425.82 s, 2.8 m left of the path, with the load and grip of two wheels at zero and the car sliding from then on; the controller's corridor said 5.8 m of room to the left there (the boundary line), and the fitted car model knows nothing of grass (refitting it with the
controller's own laps changed nothing: the open-loop model still gives -1.7 degrees of rear slip 0.6 s ahead where the car made -10.3). So the controller's corridor was too wide on the left in places the car then strayed to. New: `gtr2-road-edges.py` reads every full-rate log, and for every 5 m of the path
records the smallest sideways distance of the car's centre at which a left (right) wheel first came onto grass (the first contact of an excursion only); `lappath.apply_edges` cuts the corridor there (not below 0.5 m, 10 m either side). It knows only where cars have been (26 left and 52
right bins from 23 logs). Session 23, under-speed weight 0.25, planning grips 0.75 and 0.6, the edges in the corridor, steering and pedals: **10 laps, all clean, 121.15 to 123.60 s, mean 122.1 s**, 0 impacts, 0 track-limit violations, 41 hand-backs for sideslip over 10 degrees (2100 m and 900 m,
two short ones); 2.3 s a lap under the older baseline (124.4 s, session 17), about 4 s behind `designed`. These are now the controller's defaults (`controller.py`: `under` 0.25, grips 0.75 and 0.6). Offline the edges are not an improvement: whole laps at plant grip 0.75 spin at 3186 m with and without them, and a 900 to 1300 m
section pushes the controller to the right of the path (largest right offset 3.0 to 4.2 m with the edges, 1.5 to 2.5 m without), a little slower. The edges file and the path file are per machine (git-ignored): `gtr2-plan-check.py --mode quick --save-path <path file>` then `gtr2-road-edges.py`, then the plan-check again so the saved path carries them.
**Session 24, the repeat (same defaults, edges from the same 23 logs): 10 of 10 flying laps clean again, but the second session is not as tidy as the first.** Laps 123.23, 121.95, 121.89, 121.53, 121.73, 121.20, 121.54, 121.53, 123.15 s (mean of nine 121.9 s), 0 impacts, 0 track-limit violations, 1 to 2 kerb strikes a lap, 46 hand-backs for sideslip over 10 degrees. Lap 10 took 142.76 s: at x -553, z -80 (the car at 39 m/s, hand-back for sideslip) it spun, fell to 5 m/s and crawled at 7 to 17 m/s for about 25 s before the driver had it going again; no wheel crossed a boundary line, so the lap counts as clean by the rule, but it is a slide the controller did not prevent, at a place the learned edges do not cover. So the result repeats (two sessions, 20 of 20 laps without an off-track), mean about 122 s, still about 4 s behind `designed`. The step 9 gate (all clean and 0.1 s under the same-queue base) is not met; step 7 as written stays failed; step 10 is not started. The lap 10 spin, read from the full log and the shadow log: at 2455 to 2490 m (x -555, z -100, a left bend then a right one) the car turned in harder than the controller predicted (yaw rate 0.42 to 0.48 rad/s at 1320.3 s with a steering rack of only 0.1; the predicted rear slip was 3 to 4 degrees, then 4 to 5, and went over 9 degrees only at 1321.3 s, when the slide was under way), ran 1.4 m to the right of the path where the learned right edge is 1.0 m, put the right wheels on kerb and grass (grip 0.00 to 0.45), and then lost front and rear grip (0.1 to 0.4) on the dirty-road surfaces (`?B2ROAD`, `?B3ROAD`) until 1322.8 s; the hand-back for sideslip came at 1321.54 s. So again grass on the side the learned edge already knew, reached because the car was already rotating faster than predicted, not a place the edges missed. The corridor margin (0.9 m) did not hold the car in: the controller only sees the slide after it starts. The offline plant at grips 0.75 and 0.7 drives the section 2200 to 2700 m clean (furthest 2.8 and 4.0 m from the line) and at 0.65 leaves the track limits, so it does not reproduce this one either. The edges file was regenerated from the 12 logs of the day (26 left and 54 right bins; the difference is 2 more right bins); it is per machine. **Record under the plan's rule that a failed gate stops the work there:** step 9 failed its gate (clean, but about 4 s behind `designed`, not 0.1 s under it), step 7 as written failed, step 10 (paired queues against `designed`) was not started because it needs a controller that is not behind. Prediction against what the car did, over the whole of session 24 (25,833 solves above 20 m/s; the largest rear slip the plan predicted for the next 0.6 s against the largest the car showed in that time, from the shadow log and the full log): correlation 0.79, mean predicted 2.2 against actual 1.9 degrees, so there is no general bias and no turn-in gain to correct. The error is in the tail: where the car then slid 8 to 12 degrees the plan had said 6.7 on average (5.8 median), and only 51 percent of the 204 samples with more than 8 degrees had been predicted above 6; the 34 samples above 12 degrees were predicted at 17. A slip cap of 5 degrees in the cost therefore leaves real slides of 6 to 9 degrees at the worst places, and a lower cap would cost speed everywhere to cover a rare event (one lap in 20); not tried, because a 10-lap session cannot show a gain on an event that rare. What would be a different direction, not a parameter change, and needs the user's decision: a turn-in model that matches the faster yaw response at the entries (front force 1.0 to 1.1 of the model, step 3), or a hand-back earlier than 10 degrees of sideslip, or accepting the controller as the safe second driver it now is.

Tried and rejected offline (not in the code): separate grip scales for the two axles, front 0.85 and 0.7 with the rear at 1.0 and 0.9 (the rear
was measured at 0.94 of the model in step 3). The controller spun in all three runs of the 1850 to 2300 m section (plant grips 0.7, 0.8, 1.0; rear slip over 26 degrees),
where the same section with both axles at 0.85 and 0.7 is clean: a cautious front with a nominal rear makes the car oversteer.

## Session memory investigation (planned 2026-12-06, user request; nothing run yet)

**Principle (user, 2026-12-06):** no long-term learned data maps. Human drivers build memory only over a few laps on the few days around an event; for us the memory starts at the out lap of the session. We do not load stored track memory from disk that may be days or weeks old, because it turns the model into a fixed script for the track. A memory that builds lap by lap inside the session is wanted, and the out lap should be slower, as it is for a human, while the tyres and brakes warm up and the driver learns the track. This supersedes the earlier acceptance of the stored grass-edge file for `horizon`: learned grass edges are fine as a driving aid, but they must be learned in the session.

**What the three models load from disk today (audit, 2026-12-06; facts from the code):**
| File | Used by | What it is | Class |
|---|---|---|---|
| `learned/<layout>_<car>.json` (grip bins per 20 m, braking numbers, push, last session's clean share) | `designed`, read by `--grip-map` unless `--no-memory` or `--fresh-memory`; saved at the end of a session | a learned track map carried from session to session | **C: stored learning (not wanted)** |
| `analog_tuned.json` (`--tuned`, `--zones`) and `track_params.json` (per-track options such as slow-zone factors) | `designed`, `pursuit` | zones and numbers found by tuning on this track and written by hand | **C: a script for the track** |
| `learned/4imol_..horizon_path.npz` | `horizon` | the path and planned speeds of one driven lap (lap 4 of a log) | **C: a recorded lap, effectively the script** |
| `learned/4imol_..road_edges.npz` | `horizon` | grass edges from 12 logs of earlier days | **C** |
| `learned/..horizon_model_*.json` | `horizon` | the fitted car model (tyre curves, loads, delays), identified from logs on this track | B: car physics, but fitted on this track's laps |
| `line_cache/*.json`, `usable_*.json` | `designed` | racing line and usable widths computed from the AIW file and the track meshes | A: derived from the game's own geometry, no driving |
| the AIW file, the boundary lines, the track meshes, the car files | all | what the game ships | A: the track layout and car data as given |
Consequence to say plainly: **the results so far are not cold-start results.** `horizon`'s 122 s laps follow a stored lap's path with stored grass edges, and `designed`'s 117.8 s base (and the `sv2gowo` numbers before it) use the stored grip map and zones of earlier sessions. Every lap time in this plan's earlier sections is in that regime, and a new baseline in the new regime is the first job.

**Definitions to settle with the user (my proposal in brackets):**
1. Class A (the game's own track layout, boundary lines, meshes, car files) is allowed as given, like a map and a spec sheet [yes].
2. Class B (a fitted car model) is knowledge of the car, not of the track [allowed if fitted on other tracks or at least not tied to the layout; later an online identification in the first laps]; the Imola model was fitted on Imola laps and counts as borderline until refitted from another track.
3. Class C is not loaded from disk at the start of a session, except the event memory of the same open event (see "Event memory and practice sessions": the user ruled on 2026-12-06 that memory may carry over between practice and timed sessions inside one event, with an identity and a lifetime).
4. A "session" is one launch of the driver, from the out lap; an event is a set of sessions with a shared, expiring memory.

**To-do list (in this order; every step has a stop condition and a gate):**
1. **S0, the cold baselines (the cost of removing the disk).** `designed` with `--no-memory --no-track-params` and without `--tuned`/`--zones` over one 10-lap session from the out lap, lap by lap; then `horizon` with no stored path and no edges (S2 below supplies the path). Record per lap: time, clean or not (boundary lines only), first visit against repeat visit of each place, where it fails. This is the learning curve and the honest base for everything else. `gtr2-lap-check.py --fresh-memory` and the earlier `fresh-2sessions` data may already hold a first cold curve; check before running.
2. **S1, a session memory object (RAM only).** One class, no file input or output, empty at start, written by every lap: per 20 m of lap, the grip the car reached (peak lateral and braking g, the slip at the peak), whether it slid or ran wide there, the speed it carried, grass or kerb contact (the new place of the grass edges), brake temperature and fade. It stores outcomes and uncertainty, not commands; the plan is recomputed each lap from the geometry and the memory. Confidence rises with each pass and decays with time and with surprise. A test fails the build if the module opens a file. The driver prints "memory: empty at start" and the memory's size every lap.
3. **S2, a cold plan from the game's geometry.** `horizon` takes its path from `racingline.py` (class A, from the AIW) and its speed profile from the planner (step 4's `planner.profile`) with a prior grip from the car model and the live grip fraction, not from a stored lap. This removes `horizon_path.npz` and, with S1, `road_edges.npz`. Check that the planner at the geometry's own line is not slower than the stored lap by a margin that decides the plan; the stored lap is a better line than any computed one, which is the point.
4. **S3, the out lap as a warm-up model, with the signals the game gives live:** tyre temperature (three per wheel), brake temperature, the grip fraction per wheel, wear. Hypothesis: the slow out lap should come out of a live grip estimate plus a conservative prior, not a fixed slowdown (`--outlap-lift-speed` is the old fixed form). Measure first, on logs: the grip fraction and temperatures against lap time over the first laps (the Nov-Dec logs have them), then a rule that raises the allowed push as the warming and the observed margin allow, with probing: the push rises at a place only after a pass there stayed inside the margin. Target to compare with: the out lap clearly slower than lap 2, lap 2 to 3 the fastest, as the memory notes say for tyres (one flying lap per session).
5. **S4, first visit against repeat visit as the measure of memory.** For every place: the cost of the first pass (slip tail, excursions, speed under the later laps' speed) against the repeat pass. Gate: the repeat pass is clearly better and the first pass is not worse than the cold baseline; no off-track on the first visit that the live signals could have avoided (this is where the live surprise signal of the foresight plan, F2, belongs).
6. **S5, not a script.** Two checks that session memory has not become a stored script: (a) the same driver and settings at a second layout with no code or file change (Monza, Spa or Donington have old files; ignore them), clean from the out lap on; (b) a perturbation within a session, for example a changed tyre pressure or fuel load after lap 3, that the memory must re-learn (a script would not notice).
7. **S6, migration of the existing code to the new rule.** `--no-memory` and cold start become the default for new drivers; `horizon` stops reading the npz files; the old stored files stay on disk for the older models until the user decides about them (no deletion without the user). `docs/analog-driving.md` and the memory notes on stored maps get a pointer to this section.

**How it fits the other plans:** the foresight plan's F3 (a residual map from the previous lap) becomes part of S1 (session only; the F0 oracle test stays valid). The sample-rate plan is independent but its comparisons must be re-run on the cold baseline of S0. Judging of clean laps stays by boundary-line geometry only; learned grass edges stay a driving aid, built in the session. The user's rules about no blanket constants (2026-11-29), simulation mode with no aids, human-like input models, and live logs with stop conditions apply unchanged.

**Risks:** a cold start may be slower and less clean than the stored-map numbers, which would be the real size of the stored map's contribution, not a failure of this plan; the first visit of a place has no memory, so excursions happen there by design, and they count as events in the first-visit statistics but are still judged by the boundary lines; one lap's memory can be wrong (tyres change), hence the decay and the surprise override; the in-session car identification (class B) is the largest piece of work and is not in this list yet.

## Event memory and practice sessions (planned 2026-12-06, user request; nothing run yet; refines "Session memory investigation")

**Decision (user, 2026-12-06):** a real driver gets many practice laps in which off-track violations are not disqualifying, and uses them to learn the track. So a session may be used to practise and learn, and that is how a model builds enough track memory without long-term storage. We need two kinds of session, both still run as a private practice session in the game for now (no other cars): **practice** (learn) and **timed** (achieve the fastest lap time). We need a **short-term, event-scoped memory** that carries what was learned from one practice session to the next, as a race weekend does, because a single session cannot hold enough laps (tyres fall off after about 10 laps) to investigate and optimise lap times. This answers question 3 of the previous section: **memory may carry over between sessions inside one event, and only there.**

**Concepts (proposed, to be built in this order):**
- **Event.** A named, bounded period for one layout and one car, opened explicitly (`--event NAME`) and given an identity, a creation time, a last-write time and a lifetime (default: expires 72 hours after the last write, to match "a few days around a race event"). The memory file lives in `gtr2_ui/runs/events/<event>/` (git-ignored), **not** in `learned/`. A driver started **without** `--event` starts empty and writes nothing for later. A file is refused when the layout or car differs, when it has expired, or when its format version is not the code's. A closed or expired event stays on disk for analysis and is never loaded by accident.
- **Stamp.** Each memory carries the car setup, the weather and track conditions, and the fuel load it was made under. A change lowers the confidence of the affected parts instead of throwing everything away, as a driver re-learns after a setup change.
- **Session types.** `--session-type practice|timed` (to be added). *Practice*: off-tracks and unclean laps are recorded and are **not disqualifying**; the aim is information (limits found, braking points, edges, grip by tyre state), so laps may probe beyond the present plan with a bounded severity; stop conditions are safety only (stuck, repeated spins, a lap budget), set before the batch, with live logs as always. *Timed*: the memory is used to go as fast as it allows; only clean laps (boundary-line geometry) count; it still updates the memory but a timed session never decides what the event remembers more than a practice does (weights equal per pass). Every session starts from the pits with fresh tyres and brakes, as a run after a tyre change does, so the warm-up of the out lap repeats and what the driver knows about it carries.
- **What the memory stores:** outcomes and confidence per 20 m of lap (the peak lateral and braking g reached, the slip at the peak, slides and runs wide, speed carried, grass and kerb contact with the offset where it began, brake fade), the grip fraction against tyre temperature, the number of passes. It never stores steering or pedal sequences: the plan is recomputed each lap from the game's geometry and the memory (so the memory cannot become a recorded lap). Confidence rises with each pass, decays with time between sessions and with surprise.
- **Existing machinery to build on:** `gtr2-lap-campaign.py` already carries "the driver's learned memory" from session to session with a restart for fresh tyres, and `--fresh-memory` marks a campaign's first session; but the memory file `learned/<layout>_<car>.json` has no identity, lifetime or stamp, so it has lived across weeks and code changes. The event is the campaign with those added; `--no-memory` stays as the switch for none.

**Investigation (each step with a stop condition; session figures from `gtr2-lap-campaign.py`: about 25 minutes per 10-lap session):**
- **E0, the machinery (offline).** `--event`, the event file with identity, lifetime and stamp, `--session-type`; tests that fail the build if memory is loaded without an event, from an expired or mismatched event, or if the old `learned/` loader is reached by default; a snapshot copy of an event for tests (a timed session on a snapshot never writes back).
- **E1, what practice buys (the first game experiment).** One event chain on `designed`: P1, P2, P3 (10 laps each, practice), with a snapshot after each. Timed sessions T0, T1, T2, T3 (10 laps) are run on the empty memory and on each snapshot, never writing back. Measures: the best and the mean of the clean laps, the clean share, the lap-by-lap curve (is lap 1 of the timed session already near the later ones, which is "the memory works"), the out lap against lap 2. Result: the gain against practice laps, so the least practice that gives most of the gain can be found by **bisection on the practice budget** (3, then 1 or 2 sessions; then halving the laps of the one that matters). 7 sessions, about 3 hours, one chain; a second chain with another seed only if the first shows a gain inside the spread. The T0 timed session on an empty memory is the cold baseline S0 of the previous section.
- **E2, how to practise.** Same total practice, different policies: (i) practise as if timed, (ii) a systematic probe: the push at a place rises with each pass until the first slide or run wide, (iii) a mix, with the probe severity bounded (the average distance beyond the line, the existing severity rule, and a time-lost limit). Compare by the timed session that follows each. The user's accepted fact is that practice off-tracks are not penalties; they still have a cost (recoveries, time), which is logged.
- **E3, which part of the memory carries the gain.** On one snapshot, remove one kind at a time (grip bins, braking numbers, edge and kerb contacts, the grip against tyre state, the push) and run a timed session on each: 5 sessions. Keep what matters and drop the rest.
- **E4, expiry and change (offline tests, then one game check).** A setup change lowers confidence where the setup acts; an event older than its lifetime is refused; two events of the same layout do not mix.
- **E5, `horizon` on the same memory.** The foresight plan's residual map (F3) and the grass edges of `horizon` move into the event memory; the stored path file and edge file are withdrawn (S2 and S6 of the previous section). `horizon` and `designed` should share the format; what each reads is separate.
- **E6, not a script.** The whole event protocol at a second layout (Monza, Spa or Donington) with no code or file changes, and a mid-event change of tyre pressure or fuel after P2.
- **E7, migration.** `gtr2-lap-campaign.py` runs as an event; the default of `designed` and `pursuit` for `--grip-map` stops reading `learned/` without `--event`; the hand-written `track_params.json` and `analog_tuned.json` zones are listed as scripts to retire, with the user's decision before any is deleted. Docs and memory notes updated.

**Gates:** E1: the timed session after the practice is faster than the cold one by more than the spread of repeated sessions, with no loss in the clean share; otherwise the practice concept is recorded as not helping this driver and the reason sought in E3. Later steps do not start until E1 has shown what the memory is worth.

**Changes to the previous section:** definitions 3 and 4 there are replaced by the event (memory may be written for a later session of the same event, never otherwise); S1's "RAM only" becomes "in the process, plus the event file at the end of a session when an event is open". The cold baselines S0 are unchanged and are now E1's T0.

**Risks:** an event file is still a stored map for as long as it lives, so the lifetime and the refusal rules are the whole safeguard (test them first, E0); practice laps that probe may damage the car or the session (stuck recovery exists); a model that learns slowly needs more practice than a human gets, which would show as a long curve in E1 and is itself the result; the sample-rate and foresight comparisons must be done on practised snapshots, not on the stored memory of earlier weeks.

## Foresight investigation (planned 2026-12-06, user request; nothing run yet)

**Idea (user):** a human does not only react. They process ahead and carry assumptions and expectations about what is coming, so they meet a corner "warm", not from cold awareness. Find how to put this into the third model (`horizon`).

**What `horizon` already knows ahead (facts, from the code and logs):**
- The path, its curvature and the planned speed over the whole lap; every candidate is rolled out 1.5 s ahead along it, with a terminal cost on the planned speed (weight 2.0). At 40 to 60 m/s that is 60 to 90 m of foresight.
- The corridor, cut at the grass edges learned from earlier laps (`gtr2-road-edges.py`): the one place where the model already uses experience of a position, as a fixed limit.
- Planning grips 0.75 and 0.6: a constant caution, the same everywhere.
What it does **not** have: any memory of how the car behaved at a place on the previous lap, any measure of how far its own prediction is off right now (it solves from the state each time; the warm start only shifts the last plan), and any foresight beyond 1.5 s. The slide that ended lap 10 of session 24 (2455 to 2490 m) is the example: the car turned in harder than predicted (yaw rate 0.42 to 0.48 rad/s against a 3 to 4 degree slip prediction), the same place had slid on earlier laps, and the controller met it cold.

**Hypotheses (each to be tested, none assumed):**
1. **Longer preview.** A human looks 3 to 6 s ahead and sets up the next corner in the last one. Test the horizon at 1.5, 2.5 and 4 s (knots scaled to keep the spacing), solve time permitting (11.7 ms now; the loop gives about 23 ms).
2. **Expectation from the previous lap (a residual map).** Per 5 m of lap, store how the car differed from the controller's prediction: yaw rate ratio, rear slip excess, the tail of the slip (the shadow log already holds the prediction, and the full log the outcome). Feed it back before the place is reached: scale the model's grip or yaw gain for the next lap at that position. This is learning from lap to lap (the plan's step 9 "lap-to-lap learning"; Kapania and Gerdes' rules: low-pass the error along the lap, stop when the error stops falling).
3. **Surprise, live.** An expectation can be checked: compare what the model predicted 0.2 to 0.6 s ago with what the car did (the innovation of yaw rate and rear slip). A large, repeated gap is the signal that grip is below the expected value now, and the planning grips drop at once for a short time. This is warm awareness without a place map and serves the rule "estimate the quantity live, no blanket constant".
4. **Trajectory memory.** Seed the sampler's mean with the knots that worked at this position on the last clean lap (a remembered motor program), instead of only shifting the previous solve.
5. **State of the tyres ahead.** A human expects the tyres to be weaker after three hard corners. Test whether temperature and wear along the lap predict the grip ratio at the next corner (the log has per-wheel temperature, load, grip).
Not in scope: traffic (no other cars in these sessions).

**The ladder (cheapest first; offline needs no game):**
- **F0, the oracle test (offline, free).** Give the plant a known place-dependent grip dip (for example 0.7 around 2480 m, the controller not told) and measure the damage on the first lap; then tell the controller the exact dip and measure again. The difference is the most foresight of kind 2 can be worth. If it is small, hypotheses 2 and 4 are dropped and recorded.
- **F1, preview length (offline).** Hypothesis 1 by bisection on the horizon between 1.5 and 4 s, on the failure sections and a whole lap, three seeds, plant grips 0.75 and 0.7; solve time and loop fit as gates.
- **F2, surprise (offline, then shadow in the game).** Hypothesis 3: build the innovation signal from the shadow log, first replay it over the 25,833 solves of session 24: does it rise before the lap 10 spin (1320.3 s) and before the other hand-backs, and how often does it rise without a slide (false alarms)? Only a signal that leads the slide by more than the loop and solve latency (about 0.04 s) goes into the controller.
- **F3, residual map (offline learning curve).** Hypothesis 2 with the dip of F0 unknown: does the controller learn it by lap 2 or 3, how many laps of damage does it take, and does it stay stable (no oscillation lap to lap)? The map lives in the session only and starts empty (see "Session memory investigation": nothing learned is loaded from disk; the per-machine file named here is withdrawn); it decays slowly, and an incident clears it, as `--ilc` does.
- **F4, the game.** Only what F0 to F3 show to be worth it, in paired ABBA sessions of ten laps (present, candidate, candidate, present), stop condition `--offtracks 1`, live logs as always. Gate as step 9: no more failures than the present setting and a measured gain on at least one of the measures below beyond the spread of the present setting.

**Measures:** the tail of rear slip (95th and 99th percentile, time above 4 degrees) per lap; the first lap against the later laps at the same places (the learning curve, the direct test of "meets it warm"); prediction error (correlation 0.79 and the share of more than 8 degree slides predicted above 6 degrees, from session 24); hand-backs per lap; lap time. Judging of clean laps stays by boundary-line geometry only. The learned grass edges, the residual map and the surprise signal are driving aids, not judges.

**Constraints and risks:** a per-place map must not become a hand-made zone or a blanket constant (the user's rule of 2026-11-29): it is learned from logged outcomes, logged live, and the live surprise signal overrides it. Setup and tyre findings are car, tyre and track specific, so the map is never shared across combinations. One bad lap must not poison the map (an incident clears it; a single event moves it only a fraction). The investigation is independent of the sample-rate investigation and shares its offline harness (`gtr2-controller-check.py` needs the `--horizon`, `--period` and place-dependent grip options); the order is F0 first, because it can end the line of work cheaply.

Index of these four planned investigations (sample rate, foresight, session memory, event memory) and the combined program, with the experiment register: `docs/horizon-human-model-program.md`.

## Sample-rate investigation (planned 2026-12-06, user request; nothing run yet)

**Question (user):** the controller solves 25 times a second on paper (40 ms); a human is taken to process information at least that fast. Is our rate too low to catch some driving behaviour? Start with a doubling (80 ms against 40 ms) and find the best rate by bisection.

**What the rate really is (measured, session 24, 25,833 solves):** the solve interval in the game is **47.0 ms median** (5th to 95th percentile 46.0 to 49.0 ms), not 40 ms. The driver's loop runs every 23.4 ms, and the 40 ms gate in `shadow.py` (`t - last < period`) lets a packet through only on every second loop. So the rate is 21 Hz, and **the game can only be sampled in whole loops**: 1 loop = 23.4 ms (43 Hz), 2 = 46.8, 3 = 70.2, 4 = 93.6, 6 = 140, 8 = 187 ms. "80 ms" is therefore 3 or 4 loops, not a free value. Solve time is 11.7 ms median, 13.6 ms at the 99th percentile, so one solve per loop (23.4 ms) fits. State to answer latency is 16.9 ms median (95th percentile 17.5 ms, with rare spikes up to 283 ms that the 0.15 s guard hands back).
Fault to fix first, because it distorts every comparison: the controller shifts its warm start by `period` (0.04 s) per solve while 0.047 s really passes, so the plan lags 7 ms per solve. The shift should use the measured time since the last solve.

**Correction and the layers of rate (read from the code, 2026-12-06; the loop period is a choice):** the driver's main loop ends in `time.sleep(0.02)` (`gtr2-drive-lap.py`); on this machine a 20 ms sleep takes 20.1 ms, so the loop's 23.4 ms is 20 ms of sleep plus about 3.3 ms of work, and the loop is paced by that sleep, not by the game. "Whole loops" above is therefore a grid of the present setting; the sleep can be shortened. The layers:
| Layer | Rate | Source |
|---|---|---|
| Game physics and telemetry refresh | 400 Hz (2.5 ms steps) | inferred in step 0: the car advances in whole 2.5 ms steps between rows |
| Telemetry read by the driver | once per main loop, 43 Hz | `tm.read()` at the top of the loop; about 9 of every 10 physics states are never seen |
| Main loop: `designed` (and `pursuit`), guards, logging | 43 Hz (20 ms sleep + 3.3 ms work) | `gtr2-drive-lap.py` |
| Axis writer thread (the input model: hand speed and acceleration limits, rack model, vJoy write) | up to 100 Hz (`sleep(0.01)` plus work; the achieved rate while driving is not measured) | `analog_loop` |
| `horizon` solve (separate process) | every second loop, 47 ms | `shadow.feed` gate `t - last < 0.04` |
| `horizon` command applied by the driver | every main loop (43 Hz): the last plan's knots are interpolated at the age of the answer (`steer_at`, answers older than 0.15 s refused) | `shadow.py` |
| `horizon` plan resolution | 6 knots over 1.5 s, prediction step 0.06 s | `controller.py` |
| Offline plant stand-in | 100 Hz | `plant.py` |
| Sub-sampled extras | signal log 10 Hz; some probes every second loop | `--sig-log`, `--clear-look` |
The "100 Hz" of the outside review (step 0) was the axis thread and the offline plant, not a 100 Hz control loop. The architecture drawing has a "fast correction (every loop)" layer between the predictive controller and the input model; it is **not built** (the only fast part is the interpolation of the last plan). So the user's idea of a much faster driving model has two separate readings, both to be bisected: (i) a faster loop (sleep 20 ms down to 5 ms or none; the work of 3.3 ms and the 11.7 ms solve then bound it; the game's own read rate of the vJoy axes is unmeasured), and (ii) a split into a slow planner (20 to 40 Hz solve, the anticipation) and a fast reflex layer (every loop, at the loop's full rate: a feedback on yaw rate and rear slip against the plan's expectation), which is the form a human takes (slow, predictive deliberation and fast, low-latency reflexes). A human's whole loop delay is 0.15 to 0.25 s; ours is about 0.1 s, so the argument for speed is the car's fast transients and phase margin, not that a human is faster.

**What a higher rate can and cannot buy (prior, to be tested):** the slide that ended lap 10 of session 24 grew from a yaw rate of 0.42 rad/s to 0.95 in 1.2 s; the sampling delay averages half an interval (24 ms now, 12 ms at one loop, 47 ms at four), small against the 17 ms latency plus actuator delay (about 0.1 s in all) and against that growth time. The expectation is a small effect near the present rate and a clear loss somewhere between 94 and 190 ms. A human's reaction time (150 to 250 ms) is not the comparison: the driver reacts to a developing slide through continuous feel, so the controller's rate is judged against the car's dynamics, not against reaction time.

**Measures** (continuous ones first, because a rare slide, one lap in 20, cannot be counted in a feasible number of sessions):
1. Rear slip tail: 95th and 99th percentile of |rear slip| and the time above 4 degrees, per lap.
2. Slide response: for every event where |rear slip| passes 3 degrees, the time until the steering command turns back against the slide, and the peak slip reached.
3. Prediction error: predicted against actual largest rear slip over the next 0.6 s (the session 24 analysis), per rate; the correlation (0.79 at 47 ms) and the share of more than 8 degree slides predicted above 6.
4. Lap time (mean of the clean laps), clean laps out of ten (boundary-line geometry only; learned grass edges stay as a planning aid), hand-backs per lap (sideslip over 10 degrees).
5. Cost: the loop period of the driver (gate: unchanged, 23.3 to 23.5 ms median, as in step 6) and the solve time (must stay under one interval).

**Bisection.** The unknown is the largest interval that is not worse than the present one (too slow) and whether a smaller one is better (too fast to need). Candidates are whole loops n, the present one is n = 2. A rate counts as worse when measure 1, 2 or 4 degrades beyond the spread between two seeds or two sessions of the present rate (measured first in step A1, not guessed).
- **A. Offline, the plant at 100 Hz (free, minutes; the offline plant does not predict the game's failure places, so it ranks rates, it does not clear them).** A1: the present rate (n = 2, true 47 ms, warm start corrected) with 3 seeds for the spread, on the failure sections (900 to 1300 m, 2100 m, 2455 to 2500 m, 3186 m) and one whole lap, plant grips 0.75 and 0.7. A2: the user's doubling, n = 4 (94 ms), and n = 1 (23 ms), same runs. A3: bisect: if n = 4 is not worse, try n = 8; if worse, n = 3; if n = 1 is better, the question "too low" is answered yes and the size of the gain is the result. Stop when the bracket is one loop wide. The controller check needs `--period` (it has the constant `PERIOD` only) and the plant's own sample clock set to the loop (23.4 ms), so state arrives in whole loops.
- **B. In the game, only the two rates that offline ranking leaves open (at most four 10-lap sessions, ABBA order: present, candidate, candidate, present; stop condition `--offtracks 1`, live log as always).** The shadow worker gets `--period` per rate and `shadow.py` the loop count to skip; the answer-age guard (0.15 s) scales with the interval for the slow arm (it must stay above one interval plus the latency). Gate: measures 1 to 4 against the present rate's spread, the loop period unchanged, no more hand-backs than the present rate. Failure to beat the spread is a result ("the rate is not the limit"), recorded like any failed gate.
- **C. Decision:** the best whole-loop rate becomes the default only if it is not worse on every measure and better on at least one outside the spread; otherwise the default stays and the finding is recorded here.

**Not in this investigation:** the prediction step (`dt` 0.06 s), the 1.5 s horizon and the 6 knots stay fixed, so the rate is the only variable; the human-input limits stay as they are (the keep-human-like-inputs rule applies to the steering and pedal input model, not to how often the controller solves).

## Step 0 result (2026-12-05, one session of three flying laps)

Model `horizon-step0` (`sv2gowo` with `--follower horizon`), learned map as at the start of a screening queue and put back afterwards.
`gtr2-fulllog-check.py` on `full_20261205_161827.csv` (22,026 rows).

| Gate criterion | Result | Verdict |
|---|---|---|
| commands identical offline on a replayed state stream | no replay was built (the control loop is one block that cannot yet be fed a recorded stream); instead the switch is shown to change only `follower` and `full_log`, so the same code runs (`test_horizon.py`) | met by construction, not by replay |
| clean session | flying laps 1:58.3, 1:56.9, 1:56.6; no off-track, impact or kerb strike | pass |
| loop period unchanged | 23.34 ms against 23.33 ms in five `sv2gowo` sessions (from the status lines); in the full log median 23.4, p99 25.9, max 35.0 ms | pass |
| direct sideslip agrees with the corrected column within 0.5 deg | median difference 0.04 deg (in turns 0.11, bias -0.03) | pass |

What the session established:
- Fact: the logged `sideslip` column is off by 1.29 deg (median, in turns, with the yaw direction) from the sideslip of the local
  velocity; the correction used in step 1 removes it.
- Fact: the plugin gives the yaw rate (local rotation, y: correlation 0.993 with the heading rate, slope 0.980) and the game's own
  steering, throttle and brake inputs, which equal the axis positions sent (correlation and slope 1.000, best delay 0 at the loop's
  resolution).
- Fact: the time the car advances between two rows is a whole number of 2.5 ms steps. Inference: the telemetry is refreshed every
  physics step (400 Hz), far more often than the 43 Hz loop reads it.
- Fact: the field at offset 0 is a timer that restarts about every 0.5 s, not the interval between updates.
- Not measured: filtering or delay inside the game between its input fields and the road wheels.

## Step 1 result (2026-12-05, no game run)

`gtr2-vehicle-id.py --mode normal` (about 130 s): fit on 24 logs (168,736 rows) of 11-29 to 12-02; test on 14 logs (155,508 rows) of
12-04 and 12-05, 5000 windows replayed open loop from the logged inputs through the driver's rack model.

| Held-out windows, 1.0 s ahead | n | Model: position median / p95, yaw rate, sideslip | Holding the start values |
|---|---|---|---|
| all | 5000 | 0.27 / 0.81 m, 0.72 deg/s, 0.13 deg | 2.57 / 5.24 m, 6.65, 0.79 |
| cornering (yaw over 12 deg/s) | 2012 | 0.41 / 0.97 m, 1.66, 0.27 | 3.15 / 5.31 m, 13.70, 1.35 |
| sideslip over 4 deg | 1054 | 0.39 / 0.93 m, 2.17, 0.56 | 3.15 / 5.20 m, 11.60, 2.52 |
| braking | 1106 | 0.31 / 0.81 m, 1.15, 0.23 | 4.18 / 5.79 m, 10.35, 1.22 |

Yaw-rate rms is 2.84 deg/s against 18.36. A start state that uses nothing after the row's own time gives 0.28 / 0.84 m.

| Gate criterion | Verdict |
|---|---|
| position 1.0 s ahead, median under 1.0 m | pass (0.27 m) |
| yaw rate and sideslip clearly better than holding (read here as at most half the median error) | pass |
| on recorded spins the rear saturates before the yaw runs away (read here as: no later than 0.1 s after the log passes 10 deg, in most onsets) | **fail**: 0 of 74 |

The 74 onsets (sideslip leaving 6 deg after 1.5 s of calm and passing 10) come from dates not fitted; logged peak within 1 s has a median
of 12.6 deg, the refined model's 4.8. 28 begin with the car more than 1 m inside both boundary lines, 46 at or beyond a line.

| Variant | Rear in time: inside (28) | At a line (46) | Calm windows that slide anyway (of 4831) | Yaw error 1.0 s, sideslip over 4 deg |
|---|---|---|---|---|
| axle curves fitted to wheel forces only | 12 | 21 | 915 | 13.8 deg/s |
| then refined on simulation error (the tool's result) | 0 | 0 | 0 | 2.2 |
| curves kept from the force fit, yaw damping term added, yaw inertia fixed* | 4 | 6 | 1 | 2.6 |
| the same, with the fit dates' own slides weighted 6 times* | 7 | 16 | 13 | 2.9 |
| everything refined, yaw inertia fixed, damping, slides 6 times* | 0 | 0 | 189 | 4.3 |

\* scratch variants, not in the repository; the damping term was removed again.

- Fact: no variant both finds most slides and stays quiet in calm driving. The force-only fit finds 33 of 74 but also slides in 19 percent
  of calm windows, so its hits are weak evidence.
- Fact: the refinement removes the rear curve's peak (C = 1.0) and raises yaw inertia to 1.72 times the car file's value; with inertia
  fixed, the added damping did not make up for it.
- Fact: the fit dates hold 409 rows with rear slip over 8 deg and 250 over 10, out of 168,736. The 90 m/s wheel angle is not identified
  (higher than at 70 m/s).
- Inference: the model lacks high-slip data, and perhaps a yaw term (differential or aligning moment); most onsets at a line add a surface
  it cannot see. Which of these decides the failure is unknown.

**Consequence.** The model is usable as a predictor in the ordinary range and must not be trusted to foresee a slide. By the rule above,
steps 2 onward do not proceed as if step 1 had passed. The remedy the plan names is step 2's progressive provocation in a slow corner, an
exploration session, which needs the user's agreement first. Step 0 does not depend on this gate; it ran afterwards (above).

## Evaluation

The adoption rule is unchanged. Each session also reports: mean, median, best and spread of flying laps; off-tracks, impacts and depth;
steering reversals and pedal changes per lap; share of the identified tyre force used; smallest boundary margin; prediction error at
0.5 and 1.0 s; share of time handed to the guard. `horizon` has its own learned file, which `gtr2-paired.py` must snapshot and restore
like the `designed` map (today it restores only that one). Every record says which estimates were priors and which were measured.

## Rules it inherits

Simulation mode with no game assists; track limits by geometry; kerb strikes acceptable; human-like inputs; no constants, floors or
zones as a fix; live logging every second and `--stop-after-offtracks`; one car and track; times as m:ss.s.

## Lessons from `designed` the design must answer

1. An aim offset in the second chicane bend moved the heading error 5 to 6 degrees and hardly changed steering or path.
2. The line optimiser knows nothing of what the follower can hold.
3. Many limiters act on the same grip separately.
4. The grip map needed special rules (no raise in the out lap; raise when wide). Cold samples are flagged from the start here.
5. No offline model has yet reproduced the game's spin. Until one does, the limit comes from measured force and live wheel signals.
6. Signal logs are about 8 rows a second: too coarse for delays.
7. A first state-feedback plan (`docs/racecraft-controller-plan.md`, 2026-11-28) found that tyre use alone is not a clean alarm (about
   1.3 crossings a clean lap at the 1.2 threshold) and warns about 1 s ahead, too late to set the entry speed. The state must feed a
   prediction, not a trigger.

## Risks

- The new fits may not survive the multi-step prediction test; the front axle in particular.
- A predictive controller can steer confidently into slip it has no data for; the guard and growing margin are the answer, untested.
- Python timing and thread contention with the game running.
- Learning with uncertainty may take more laps than the ratchet maps to reach the same pace.
- The gain is unknown. The gap to the real qualifying pole (1:45.8, 2005 FIA GT, a Corvette C5-R GT1) is about 11 s; nothing here shows how much of it this recovers.

## Decisions for the user (defaults if none are given)

1. Start steps 1 and 3 offline now? (Step 1 started on 2026-12-05 at the user's request to continue the plan; step 3 waits for step 1.)
2. Exploration sessions where an off-track is allowed and not counted (default: ask before the first).
3. Dependencies: numpy only (default).
4. Name `horizon` and input limits unchanged (default).

## Sources and how far they were read

| Source | Read | Used for |
|---|---|---|
| user-supplied review (2026-12-05) | full | the table above |
| `docs/racecraft-controller-plan.md` | full | earlier state-feedback plan and its offline results |
| [Liniger et al., 1:43 racing](https://arxiv.org/abs/1711.07300) | abstract, implementation, comparison and timing tables | contouring control; its long horizon avoided the badly placed entries of the short one; mean QP solve about 15 ms |
| [Rosolia and Borrelli, LMPC](https://arxiv.org/abs/1901.08184) | abstract, results, conclusion | model and safe set from earlier laps; horizon 12 at 10 Hz, 1:10 car, converged after 29 laps |
| [TUM trajectory optimisation](https://github.com/TUMFTM/global_racetrajectory_optimization) | README and requirements | method reference only: developed on Python 3.7 with old pinned packages, LGPL-3.0 |
| [Kapania and Gerdes, ILC](https://arxiv.org/abs/1902.00611) | abstract here; HTML on 2026-11-23 | input learning from lap to lap |
| Kabzan et al., learning-based MPC (2019) | search summary only | nominal model plus a learned residual |
| Williams et al., sampled predictive control (MPPI) | search summary only | controller by sampling |
| Kritayakirana and Gerdes; Gran Turismo Sophy | not read for this plan | cited by the review |
