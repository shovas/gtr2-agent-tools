# Fourth driving model: `optimum` (plan, revision 1, 2026-12-08)

Status: **proposal, nothing built or run.** Written from this repository at commit `7c697b4` (the docs, the knowledge base and the
code of `pursuit`, `designed` and `horizon`), the sibling `gtr2-agent-conv` repository, and public sources (listed at the end).
Codename `optimum` is a suggestion (no `--optimum-*` option exists today; `apex` was avoided because `--apex-shift` exists).

## 1. Summary

All three models drive within a few metres of the AIW-derived line and differ mainly in how they follow it. The evidence in this
repository says the largest loss is the **path through the slow corners**, not the grip, the follower gains or the braking number:
the game's AI takes those corners on about twice our radius at about the same lateral acceleration.

`optimum` reverses the order of work. It first decides **where the car should be and how fast** (a minimum-time trajectory over
the full legal and drivable corridor, computed from the game's own car and track files), then **executes it with feedforward plus
feedback** (the inputs the trajectory needs are commanded ahead of the steering and pedal lag, and feedback only corrects the
error), then **learns outcomes inside an event** (local grip, tracking error and response errors, never input sequences) and
re-plans. This is the architecture with which Stanford's autonomous Audi TTS drove a real circuit at the level of a professional
driver (Kapania and Gerdes, sources 1 to 4).

Target ladder (clean laps, Imola `4imol`, Maserati MC12, Simulation mode, no aids):

| Milestone | Lap | Meaning |
|---|---|---|
| M1 | 1:55.0 | the trajectory and tracker work at a reduced speed scale |
| M2 | 1:52.6 | faster than the best clean lap ever recorded here (pursuit, 1:52.66, older regime) |
| M3 | 1:50.8 | the project's own target |
| M4 | 1:48.5 | the game's AI on this car (1:46.9 to 1:48.6) |
| stretch | 1:47.0 | towards the real MC12 (2005 Imola qualifying 1:46.2; overall pole 1:45.8, a Corvette) |

## 2. Where the three models stand

| Model | What it is | Best evidence | What limits it (from the docs) |
|---|---|---|---|
| `pursuit` (frozen) | aim-point follower on the AIW line, four optimiser zones | best clean 1:52.66 (2026-11-25), typical 1:53 to 1:57; older regime: speed sensitive steering on, stored maps | about 2 m RMS tracking; realises about 42 % of a planned offset; a wider line in 2400 to 2750 m gave a track-limit event on every lap of the confirmation |
| `designed` (`sv2gowo`) | follower, planner, limiters, learned grip and braking maps, about 340 options | 1:57.0 over 14 clean 10-lap sessions; 1:57.6 in the 2026-12-07 run | repeatable off-track at 1156 m; grip map cuts after slides; braking learned back to about 8 m/s^2 |
| `horizon` | sampled predictive controller (cross-entropy, 1.5 s, 50 Hz) on a fitted single-track model | steering only, on `designed`'s recorded path and speed plan: 24 trials in a row clean, 1:57.4 to 1:57.6 over six trials | plans with conservative assumed grips (0.75 and 0.6) and a 7 degree slip cap; 1.5 s horizon against braking zones over 4 s; guided by `designed`'s path, so it cannot be much faster than it |

The regime changed between pursuit's best and now (speed sensitive steering off on 2026-12-06; stored maps not loaded in
sequences), so 1:52.66 is not a like-for-like base. The like-for-like base is `designed` at 1:57.6 and `horizon` at 1:57.4 to 1:57.6.

## 3. Diagnosis: what all three share

### 3.1 The path through the slow corners (the main loss)

Facts already in the repository:

- Minimum path radius per 100 m (`knowledge/topics/driving-theory-and-model.md`):

  | Lap distance | 400 | 1100 | 1400 | 2600 | 3100 | 3800 | 4500 m |
  |---|---|---|---|---|---|---|---|
  | AI lap | 63 | 58 | 30 | 56 | 62 | 39 | 41 m |
  | our smoothed file line | 31 | 31 | 31 | 18 | 17 | 21 | 21 m |
  | our optimiser lines | 18 to 38 m | | | | | | |

- At 2440 to 2500 m the AI corners at 50 m/s on 128 to 144 m (about 17 to 20 m/s^2); we corner at 36 m/s on about 61 m (about 21 m/s^2).
  We use **more** lateral acceleration and go **slower**. Speed scales with the square root of the radius: twice the radius at the
  same grip is 1.41 times the speed, which is the observed ratio.
- In the 3000 m chicane our minimum is 15.4 to 16.2 m/s on about 22 m; the AI's is about 26 m/s.
- The planner's lateral limit is at the AI's measured level (p90 16 to 18 m/s^2 at 20 to 40 m/s). The repository's own conclusion
  (2026-11-23): "the grip number is not the loss; the radius is".
- Time budget against the AI (lap of 1:54.1 against 1:46.9): the 7.2 s sit in the slow corners (4500 to 4800 m 1.56 s, 2400 to
  2700 m 1.49 s, 3000 to 3200 m 1.07 s, 400 to 600 m 0.84 s, 1100 to 1300 m 0.64 s, 4000 to 4100 m 0.61 s, 2000 to 2200 m 0.50 s);
  straights and fast bends are within 0.1 s per 100 m.

Why no model has fixed it: `pursuit` and `designed` follow the AIW line (smoothed) with optimiser offsets in four zones; the
optimiser (`racingline.py`) keeps the line 1.2 to 1.6 m inside the white lines measured from the AIW widths, limits its sideways
slope to 0.12 ("the follower cannot make faster moves") and scores it with constant braking and a simple grip law; `horizon` steers
around `designed`'s recorded path. Every attempt to widen the line failed **because the follower could not hold it**, not because the
line was wrong.

### 3.2 The corridor has never been measured

- An off-track is all four tyres wholly beyond the same boundary line. So the car's centre may legally be up to about **half the
  track width plus half a tyre width beyond the line, about 1 m** (from the wheel meshes, to be computed exactly), wherever the
  surface there is drivable (kerb, paint, paved run-off). The optimiser keeps the centre 1.2 to 1.6 m **inside**. Where the
  surface allows it, that leaves about 2 m or more per side unused, the most in chicanes.
- The game's boundary has not been checked against the waypoint widths (`knowledge/SUMMARY.md`, "Limits"). In some places the
  boundary is wider than the paved road and the wheels reach grass (`horizon`'s faster setting failed there).

### 3.3 Tracking cannot hold an edge line

- Pursuit: about 2 m RMS; the car realises about 42 % of a planned offset across 3.2 million samples.
- Steering-to-yaw lag fitted at 0.27 to 0.35 s; human-like steering speed 2.22 full-lock units per second (wheel device).
- The followers are mostly feedback: they act on an error that has already happened, through a 0.3 s lag. A wide line near an edge
  needs about 0.5 m.

### 3.4 The speed plan sits below the car

- `horizon` plans with assumed grips of 0.75 and 0.6 (raising them gave off-tracks) and a 7 degree slip cap (5 degrees was only 86
  to 89 percent of the fitted peak).
- `designed`'s grip map is cut after slides and heals slowly (about 1 s a lap by lap 4 when not held); guards cut the target in
  1250 to 1500 m.

### 3.5 Braking is executed slowly

- Achieved approach braking about 9.6 m/s^2 against about 13 available; the speed-error brake takes about 3 s to reach 80 percent
  pedal; the learned braking number returns to about 8 m/s^2 because the car arrives 3 to 8 m/s over its plan.
- Downshifting under braking once spun the car (no rev-matching blip).

### 3.6 The tyres are cold

Soft compound at 69 to 76 C against a 90 C optimum in every measured session.

### 3.7 The car is known only as a black box

The game's own car files describe the tyres (`.tyr`), chassis, aero and brakes (`.hdc`), engine (`.eng`) and gears (`.grb`). Today only
the torque curve, the gear ratios and the wheel meshes are read. The fitted model comes from logs that rarely pass 9 degrees of slip,
so it cannot say where the limit is. GTR2's `.tyr` files hold the ISI tyre parameters (grip coefficients, load sensitivity, peak slip,
temperature and pressure effects; sources 9 to 11), plus `AIGripMult`, a grip multiplier for the AI only (0.97 to 1.17 across the
GTR2 and GTL corpus, `gtr2-agent-conv/simbin_text_tool.py`). Reading the MC12's value also tells us how much of the AI benchmark is extra grip.

## 4. Lap-time budget (hypotheses, each to be measured)

| Lever | Evidence | Estimate | Checked by |
|---|---|---|---|
| Full-width minimum-time path in the slow corners | 3.1, 3.2 | 3 to 5 s | step 3 prediction, steps 6 and 7 section times |
| Speed plan at the identified envelope, learned per segment | 3.4 | 1 to 2 s | step 7 |
| Threshold braking executed (fast peak, slip-limited, trail release) | 3.5 | 1 to 2 s | achieved deceleration per zone |
| Exit: throttle at the planned point, slip-limited | power-limited exits, 3.1 | 0.5 to 1 s | throttle onset after the minimum-speed point |
| Tyre temperature | 3.6 | 0 to 1 s (unknown until the `.tyr` is read) | grip factor at 70 against 90 C from the car book |
| Setup (optional, separate decision) | only compound, pressure, camber and ride height were scanned | 0.5 to 1.5 s | not in scope unless the user says so |

The levers overlap and are not additive. From 1:57.4 the range is about 1:47 to 1:51. These are estimates, not findings.

## 5. Design principles

1. **Plan the whole lap, then drive it.** A braking zone lasts over 4 s; a 1.5 s horizon cannot choose a line through a corner
   sequence. The trajectory is solved for the whole closed lap.
2. **White box first.** The car model comes from the game's own files, checked against the logged forces; the logs correct its shape
   where needed (grey box), they do not replace it.
3. **Corridor from geometry and surface,** never from the AI's path. Margins come from measured tracking error, not constants.
4. **Feedforward does the work, feedback corrects.** The inputs the trajectory needs are commanded early enough to arrive through the
   human-like input models and the measured lag.
5. **Learn outcomes, not inputs** (`docs/horizon-human-model-program.md`, principle 5): local grip, tracking error and response error
   per segment; the trajectory and inputs are recomputed from them.
6. **Build speed like a driver:** the same trajectory at 85, 90, 95 and 100 percent of its speed, segment by segment.

## 6. Architecture

```
game files (.hdc .tyr .eng .grb, AIW, GMT) --> car book --> g-g-v envelope --+
                                         \--> corridor (judge + surface + walls + margins) --+--> trajectory solver (whole lap)
event memory (learning session) --------------------------------------------------------------+        |
                                                                                                        v
telemetry 100 Hz --> estimator --> steering: feedforward(preview) + lookahead feedback + yaw damping --> human input models --> vJoy
                              \--> pedals: feedforward(a_x) + speed feedback + slip governors + gear/blip plan --/
                              \--> stability envelope (sideslip, yaw rate) --> override / hand back to designed's recovery
between laps: attribution of slides, per-segment grip, tracking error, response error --> re-solve the trajectory
```

New package `scripts/gtr2_driving/optimum/`, follower plug-in `--follower optimum` in `gtr2-drive-lap.py`, codenames in
`scripts/driving_models.json`.

| Module | Content |
|---|---|
| `carbook.py` | reads `.hdc`, `.tyr`, `.eng`, `.grb` (CRLF, byte-preserving reads per `docs/editing-files.md`); tyre force law; aero lift and drag at the session's wing settings; brake torque and bias; engine and gearing; g-g-v diagram per speed |
| `corridor.py` | per metre: left and right limit for the car's centre (judge line plus legal overhang where the surface is drivable, else the paved edge; walls from `hitgeom.py`); margin per segment from measured tracking error |
| `trajectory.py` | stage A: two-step (speed profile, then convex path update) on the g-g-v envelope; stage B: minimum-time optimal control on a single-track model with load transfer and input-rate limits |
| `tracker.py` | steering law at 100 Hz |
| `longitudinal.py` | pedal law, threshold braking, traction and lock governors, gear and blip plan |
| `envelope.py` | sideslip and yaw-rate envelope; hand back to `designed`'s recovery |
| `learn.py` | per-segment outcomes, attribution, between-lap re-plan in a separate process |
| `scripts/gtr2-optimum-plan.py` | builds and reports the trajectory offline (lap estimate, radii, section times, sensitivity) |
| `scripts/gtr2-optimum-check.py` | offline closed loop against the car book and against `horizon/plant.py`, with grip and delay disturbed |

### 6.1 Car book (white box)

- Mass, centre of gravity, wheelbase, track widths, yaw inertia (`.hdc`; cross-checked with the measured 1274 kg).
- Aero: lift and drag at the setup's wing settings; checked against the measured total load 12446 + 2.512 v^2 N.
- Tyres: the parameters in the MC12's `.tyr` (confirm the keys first). The ISI tyre law is not published as code, so the documented
  parameters set the shape and scale and the per-wheel force and load columns in the logs (716 files, about 4.5 million rows) fit
  what is missing. Temperature and pressure factors come from the file and are checked against logged tyre temperatures.
- Brakes: torque, bias and the resulting deceleration limit per speed (downforce raises it).
- Engine: torque curve, rev limit, gearing (the existing `cargears.py`), drag; full-throttle acceleration per speed and gear.
- Output: the g-g-v diagram (combined acceleration limit per speed), per axle and per load, plus the handling diagram for the
  steering feedforward.

### 6.2 Corridor

- Judge lines from `limits.py`; legal overhang from the wheel meshes (`*WHEELS.GTR`); surface type beyond the line from the track's
  GMT surface materials and from the logged per-wheel ground names; walls and barriers from the collision meshes.
- Margin per segment = k x the measured lateral-error spread there, starting at 1.0 m on the first visit and shrinking with
  evidence inside the event (principle 3).
- Open: whether the game itself marks a lap invalid for cutting in a private practice session (not known; check once).

### 6.3 Trajectory

- **Stage A, fast:** the two-step method (forward-backward speed profile on the g-g-v envelope, then a convex update of the path
  that lowers curvature inside the corridor; repeat 4 to 5 times). In the published work each iteration over a 4.5 km circuit took
  about 30 s on a laptop (source 3). Numpy plus a small convex solver.
- **Stage B, faithful:** minimum-time optimal control over lap distance on a single-track model with load transfer, combined slip,
  and the human-like input rates (2.22 full-lock units per second on the wheel device; pedal rates from the rack models), so the
  plan cannot ask for inputs a hand could not give. CasADi with IPOPT (pinned in `requirements.txt`, optional import), as in the
  TUM tools (sources 5 and 6).
- Output per metre: lateral offset, curvature, speed, longitudinal and lateral acceleration, sideslip, steering and pedal
  feedforward, planned gear.
- A speed scale per segment (0.85 to 1.0) for the speed ladder.
- Recomputed at each session start from the game's geometry, the car book and the event memory (principle 5): nothing is loaded
  from an earlier event.

### 6.4 Steering

- Feedforward: the steering for the planned lateral acceleration and sideslip from the car book's handling diagram, read at a
  preview distance v x tau, with tau the identified steering-to-yaw lag (0.27 to 0.35 s fitted earlier; re-measured in step 5).
- Feedback: the lateral error projected to a lookahead point (lateral error plus lookahead x heading error) with sideslip in the
  heading term at the limit, as in Kapania and Gerdes (source 1), plus yaw-rate damping; gains scheduled by speed.
- Through the existing `RackModel` and steering speed: the human-like input rules are unchanged.

### 6.5 Pedals and gears

- Throttle feedforward from the planned forward acceleration (engine map, planned gear, drag); brake feedforward from the planned
  deceleration (brake torque, bias). Speed feedback corrects.
- Braking: the pedal reaches its target as fast as the pedal model allows (about 0.2 s at 5 units per second), a front lock guard
  from the wheel rotation acts instead of the speed-error build-up, and the release follows the planned trail.
- Gears: planned from the trajectory; downshifts placed where the rear can take the engine braking, with a throttle blip if the
  profile's auto-blip is off (check the profile first).
- Exit: throttle starts at the planned point after the minimum speed; a rear slip governor near the tyre's longitudinal peak.

### 6.6 Stability envelope and fallback

- A sideslip and yaw-rate envelope from the car book (the stable-handling envelope of Beal and Gerdes, source 7). Outside it the
  steering stabilises first and the pedals release; the event is logged and attributed.
- Off road, stale telemetry or an overrunning solve: hand back to `designed`'s recovery (as `horizon` does).
- The best clean lap's trajectory of the event is kept as a safe fallback (the safe-set idea of learning MPC, source 8).

### 6.7 Learning inside an event (learning session, then trial session)

Outcomes only, per 20 m segment:

| Measured | How | Updates |
|---|---|---|
| local grip | delivered force against the car book at the same slip and load (the attribution table of `third-model-plan.md`) | grip scale up or down |
| tracking error | lateral-error spread | corridor margin |
| steering response | yaw response against the car book's prediction | a correction of the model, not of the inputs |
| braking | achieved against planned deceleration per zone | brake model scale |

The trajectory is re-solved between laps in a separate process. The trial session only reads the memory. A slide where the force was
as predicted at the peak changes the plan (it asked too much), not the grip.

### 6.8 Rates and compute

The inner loop runs at 100 Hz on each new telemetry frame; feedforward lookup plus feedback costs microseconds (compiled per
`docs/script-conventions.md`, "Compile hot code"). This is far below `horizon`'s 10 to 12 ms solve, so the CPU and fan load should drop.
The solver runs only between laps, in its own process.

## 7. Steps and gates

A failed gate stops the work at that step and is recorded with its cause. Numbers marked * are proposals for the user to confirm.

| Step | Work | Game time | Gate |
|---|---|---|---|
| 0 | Decisions (section 10); audit the car files (keys present in the MC12 `.hdc`, `.tyr`, `.eng`; `AIGripMult`); audit of the profile (auto-blip, auto-clutch) | none | decisions recorded |
| 1 | Car book | none | on held-out sessions: axle force against slip and load R^2 at least 0.95 rear and 0.90 front* (the fitted model: 0.975 and 0.829); load against speed within 3 percent*; the logged 99.5th percentile of combined acceleration per speed band inside the envelope and the envelope not more than 15 percent* above where the logs reach the limit; full-throttle acceleration within 5 percent* of logged exits |
| 2 | Corridor | none, plus one exploration session if the surface map has gaps | every logged clean-lap position inside; every logged grass or off-track event at or beyond the limit; width per 100 m reported against the optimiser's corridor and the AIW widths; the AI's minimum radii fit inside it (a consistency check on aggregates only, the AI path is never used) |
| 3 | Trajectory, stages A then B | none | lap estimate, radii and section times reported; with a 5 percent* lower grip and 50 ms* more delay the offline closed loop leaves no corridor; if the predicted lap is not under 1:52 at full scale, the budget in section 4 is wrong: stop and re-diagnose |
| 4 | Steering and pedal laws, offline closed loop | none | at speed scale 0.95: lateral error RMS at most 0.3 m* and maximum 0.8 m*; feedforward at least 70 percent* of the steering; achieved deceleration at least 90 percent* of planned |
| 5 | Shadow session (`designed` drives, `optimum` computes) | one session | loop period steady at 100 Hz; steering lag re-measured; feedforward steering against what the car needed explained |
| 6 | First drive, speed scale 0.85, learning session (practice rules, stop at the first off-track, live logs) | one or two sessions | 10 of 10 flying laps clean; lateral error RMS at most 0.4 m*; realised-offset slope at least 0.9* (pursuit 0.42); M1 if under 1:55.0 |
| 7 | Speed ladder 0.90, 0.95, 1.0, segment by segment, only where grip use and tracking allow | screening | each rung clean; lap time moves within 0.5 s* of the prediction; M2 |
| 8 | Learning and trial sequences (memory policy of 2026-12-07) | three sequences | the user's rule: all clean, mean at least 0.1 s under the same-queue base; M3 |
| 9 | Braking, exit and tyre temperature refinement | screening | per-zone achieved deceleration, throttle onset, tyre temperature towards 90 C; M4 |
| 10 | Promotion | paired queues, equal sessions per arm, every failure counted | as reliable as `designed` and `horizon`, and faster |

Until step 10 passes, `designed` (`sv2gowo`) stays the production base and `horizon` the challenger.

**Early cheap check (between steps 3 and 6).** Feed the stage A path and its speed plan at scale 0.85 to `horizon`, which already
drives a corridor on a given path. If `horizon` holds it clean and gains, the path hypothesis is confirmed before the new tracker
exists. A failure here says little about `optimum` (horizon was built around `designed`'s path) and does not stop the plan.

## 8. Measures (added to the existing ones)

Per lap and per 100 m: lap and section time against the plan; lateral error (RMS, maximum) and realised-offset slope; grip use
(combined acceleration over the envelope); share of steering from feedforward; brake time to peak and achieved deceleration per zone;
throttle onset after the minimum-speed point; slip tail (95th and 99th percentile front and rear); tyre temperatures; hand-backs;
loop period and jitter. Section times are compared against the AI lap only as a pointer.

## 9. Kill and redirect rules

| Finding | Then |
|---|---|
| Step 1 cannot match the logged forces (R^2 under 0.9 on either axle) | use the fitted model from `gtr2-vehicle-id.py` with the car book only for aero, brakes and engine; record why |
| Step 2 finds the corridor no wider than the optimiser's | the path hypothesis is weakened: re-budget section 4 before step 3 |
| Step 3 predicts no gain over 1:52 | stop; the loss is elsewhere |
| Step 6 cannot hold 0.4 m at scale 0.85 | tracking is the limit: try `horizon`'s controller as the tracker on the new trajectory before changing the plan |
| Off-tracks cluster at one place | attribution first (grip, plan, tracking, kerb), then a change to the model or the corridor; never a speed zone for that place |

## 10. Decisions for the user (defaults if none are given)

1. Reading the car's `.tyr`, `.hdc` and `.eng` to build the model: **default yes** (the torque curve, gears and wheel meshes are read already;
   nothing is written).
2. Using the legal overhang beyond the boundary line where the surface is drivable: **default yes**, judged exactly as today.
3. A trajectory computed at session start from the game's files counts as geometry, not stored memory: **default yes**; nothing is
   carried between events.
4. Input-level learning (iterative learning of the steering feedforward per metre, source 4): **default no** (principle 5); outcome
   learning only.
5. Setup work (wings, gearing, brake bias, differential): **default out of scope**; a separate plan if wanted.
6. New dependency CasADi for stage B: **default yes, optional import**; stage A works without it.

## 11. Fit with the rules

Simulation mode, all aids off; human-like input models unchanged; track limits by geometry only; never the game's AI line as a path
(the corridor comes from judge lines, surface and walls); no blanket constants (margins and grip scales from measurements); no stored
maps between events; real-time logs and a stop condition for every session; the out lap keeps its own logic; lap times as m:ss.s and
temperatures in Celsius.

## 12. Risks

- The ISI tyre law is reconstructed from documented parameters; where the reconstruction is wrong the grey-box fit must catch it
  (step 1 gate).
- Kerbs and the overhang zone may unsettle the car more than the model predicts: margins start wide and shrink only on evidence.
- Lap-to-lap spread (0.3 to 0.7 s) can hide gains under about 0.3 s; the big levers are larger, the refinements may need many sessions.
- Windows timer jitter at 100 Hz: measure in step 5 before relying on it.
- The game's own cut detection, if any, may not match the project's judge.
- An optimiser is very good at finding model errors: a plan that exploits a wrong model fails in the game. The speed ladder and the
  attribution are the guards.

## 13. Relation to `horizon`

`optimum` is a different answer to the same question. `horizon` keeps `designed`'s path and plans locally; `optimum` replaces the path
and executes it with a cheap tracker. They can combine: `horizon`'s controller can track `optimum`'s trajectory (the early check and the
redirect in section 9), and `optimum` reuses `horizon`'s attribution, plant, shadow mode, memory policy and logs.

Reinforcement learning stays out: Gran Turismo Sophy needed over a thousand consoles in the cloud for training (source 12); here one
game instance runs in real time.

## 14. Sources

Repository (read for this plan): `knowledge/SUMMARY.md`; `knowledge/topics/driving-theory-and-model.md`; `knowledge/topics/tracking-and-plan.md`;
`docs/third-model-plan.md`; `docs/horizon-human-model-program.md`; `docs/session-handoff.md`; `docs/analog-driving.md` (time budget against
the AI, 2026-11-24 and 25); `docs/imola-slow-corner-2400-2900.md`; `docs/controller-competition.md` (sections 1 to 6);
`docs/agent-rules-detail.md`; `docs/external-conv-review.md`; `scripts/gtr2_driving/racingline.py`, `follower.py`, `inputs.py`,
`telemetry.py`, `horizon/model.py`, `horizon/controller.py`, `horizon/planner.py`; `gtr2-agent-conv/simbin_text_tool.py` (`.tyr` bounds).

Public:

1. Kapania, Gerdes, "Design of a feedback-feedforward steering controller for accurate path tracking and stability at the limits of
   handling", Vehicle System Dynamics 53(12), 2015. https://ddl.stanford.edu/publications/journal/design-feedback-feedforward-steering-controller-accurate-path-tracking-and
2. Kapania, "Trajectory planning and control for an autonomous race vehicle", PhD thesis, Stanford, 2016. https://purl.stanford.edu/gp933pt4922
3. Kapania, Subosits, Gerdes, "A sequential two-step algorithm for fast generation of vehicle racing trajectories". https://arxiv.org/abs/1902.00606
4. Kapania, Gerdes, "Path tracking of highly dynamic autonomous vehicle trajectories via iterative learning control". https://arxiv.org/abs/1902.00611
5. TUM, global race trajectory optimisation (minimum curvature, minimum time, g-g-v). https://github.com/TUMFTM/global_racetrajectory_optimization
6. Rowold et al., "Online time-optimal trajectory planning on three-dimensional race tracks". https://arxiv.org/abs/2304.10954
7. Beal, Gerdes, "Model predictive control for vehicle stabilization at the limits of handling", IEEE TCST 21(4), 2013. https://digitalcommons.bucknell.edu/fac_journ/690
8. Rosolia, Carvalho, Borrelli, "Autonomous racing using learning model predictive control". https://arxiv.org/abs/1610.06534
9. ISI tyre file parameters explained (Bristow). https://racedepartment.com/threads/tyres-file-explanation-by-bristow.253585/
10. GTR2 `.tyr` example keys. https://overtake.gg/threads/simple-tire-modding-for-gtr-2.113561/page-2
11. `AIGripMult` used to tune GTR2 AI grip. https://overtake.gg/threads/looking-into-improving-ai-driving-vintage-cars-ai-parameters-other-strategies.261692
12. Wurman et al., "Outracing champion Gran Turismo drivers with deep reinforcement learning", Nature 602, 2022; Sony AI blog on training. https://ai.sony/blog/blog-019/
13. 2005 FIA GT Imola qualifying: pole 1:45.835 (Corvette), best MC12 +0.392. https://press.pirelli.com/fia-gt-pirelli-in-pole-position-at-imola-with-the-corvette-c5r-on-pzero-racing/
