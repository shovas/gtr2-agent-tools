# Horizon, the human-model program (2026-12-06)

One place for what the user asked of the third driving model (`horizon`) on 2026-12-06, what is already known, and the combined investigation. The detailed
plans stay where they were written (`docs/third-model-plan.md`, sections named below); this file is the index, the rules, the experiment register and the
order of work. Written so nothing is forgotten; update the register as experiments run and record failures too.

## 1. What the user asked for (all 2026-12-06 unless dated)

| # | Idea | In the user's words (short) | Recorded in `third-model-plan.md` |
|---|---|---|---|
| U1 | Speed sensitive steering is an aid and stays off | the steering rate against speed belongs in our driving logic | step 7 and 8 result |
| U2 | Judge by boundary lines only; learned grass edges are fine as a driving aid | boundaries are the only determinant of an unclean lap | Step 9 first attempt; memory note on track limits |
| U3 | Sample rate: is 40 ms too slow to catch some driving behaviour? | a human processes faster than 25 times a second; start with doubling and bisect | Sample-rate investigation |
| U4 | Foresight | a human processes ahead and has expectations, so is not "cold" at a corner | Foresight investigation |
| U5 | Much faster refresh rates | 100 Hz outer loop for horizon; configurable rates for every inner loop; start at 100 Hz everywhere; bisect downward | Sample-rate investigation, "layers of rate" (and section 5 here) |
| U6 | No long-term learned data maps | stored memory becomes a fixed script; memory starts at the out lap and builds lap by lap; the out lap is slower | Session memory investigation |
| U7 | Practice sessions are valid for learning | off-tracks in practice are not disqualifying; a short-term, event-scoped memory carries between sessions; practice and timed sessions; both in a private in-game session | Event memory and practice sessions |
| U8 | Investigate everything mentioned, towards `horizon` | experiment with each idea to see what works and what does not | this file |

Earlier standing rules that still apply: simulation mode with no aids; human-like input models kept as they are; no blanket constants (estimate live); no
pursuit runs in the game yet; every in-game test logs live and has a stop condition; temperatures in Celsius; lap times as m:ss.s; bisection preferred for
tuning; private practice session with no other cars; nothing is pushed unless the user asks.

## 2. What is known now (facts, with where they were measured)

- `horizon` (sampling predictive controller, 96 candidates, 1.5 s, 6 knots, fitted car model, learned grass edges) flew **20 of 20 flying laps without an
  off-track** on steering and pedals in two 10-lap sessions at 122 s mean (session 23: 122.1 s; session 24: nine laps 121.2 to 123.2 s and a 142.76 s lap 10
  after a spin). `designed` is about 117.8 s. Step 9's gate (0.1 s under `designed`) failed, step 7 as written failed, step 10 was not started.
- **Cause of the earlier failures of the faster setting:** the left or right wheels on grass at places where the boundary line was wider than the paved road.
  The fitted car model knows nothing about grass. Cutting the corridor at learned grass edges made the setting stable.
- **The lap 10 spin** (2455 to 2490 m): the car turned in harder than predicted (yaw rate 0.42 to 0.48 rad/s against 3 to 4 degrees predicted), went 1.4 m past
  a learned edge of 1.0 m, grass and kerb took the right wheels' grip. Predictions over 25,833 solves have no general bias (correlation 0.79); they are too low in
  the tail (slides of 8 to 12 degrees were predicted at 6.7 on average).
- **Rates, measured and read from code:** physics and telemetry refresh 400 Hz (inferred); the driver's main loop 43 Hz (a `sleep(0.02)` plus 3.3 ms of work);
  the axis thread up to 100 Hz (not measured under load); the `horizon` solve every second loop, **47 ms, not 40**; solve time 11.7 ms median and 13.6 ms at the
  99th percentile; latency state to answer 17 ms; the plan has 6 knots over 1.5 s with a 0.06 s prediction step; the plant stand-in runs at 100 Hz.
- **Not cold-start:** every result so far uses stored data (a stored lap's path, learned grass edges and a fitted model for `horizon`; a per-track grip map,
  zones and tuned options for `designed`). The audit is in "Session memory investigation".
- The fast "reflex" layer of the architecture drawing (correction every loop) is **not built**; the only fast part is the interpolation of the last plan.

## 3. Principles for everything below

1. Judging stays by boundary-line geometry only. Learned grass edges, memory and surprise signals are driving aids, never the judge.
2. No stored track memory loaded from disk, except the event memory of one open event (identity, stamp, lifetime about 72 h, refused when stale or mismatched).
3. Practice sessions learn (off-tracks recorded, not disqualifying, safety stops only); timed sessions score (clean laps only). Both in a private in-game session.
4. Every session starts from the pits with fresh tyres and brakes; the out lap is slower because of live tyre and brake state, not a fixed slowdown.
5. Memory stores outcomes and confidence, never steering or pedal sequences; the plan is recomputed from the game's geometry and the memory.
6. Every rate is a configurable parameter. The default for `horizon` is 100 Hz wherever a rate exists; lower rates are found by bisection, not assumed.
7. Compare within one regime and in pairs (ABBA order), against the spread of the present setting; the continuous measures first (slip tail, response time,
   prediction error), because a slide that happens once in 20 laps cannot be counted.
8. A failed gate is recorded, with the cause, in the plan section it belongs to and in the register below. No silent retries.

## 4. Common measures and baselines

- Measures (one script to be written, `gtr2-horizon-metrics.py`, reads the full log, the shadow log and the events log): lap time (m:ss.s, mean of clean laps and
  best), clean laps of ten (boundary lines), the 95th and 99th percentile of rear slip and the time above 4 degrees per lap, slide response time (from 3 degrees
  of rear slip to the steering turning back), prediction error (largest predicted against largest actual rear slip over the next 0.6 s, correlation and the share
  of more than 8 degree slides predicted above 6), hand-backs per lap, first visit against repeat visit at each 20 m, loop period (median, 99th, max) and the
  solve time, steering rate rms.
- **Baseline B0 (now):** `horizon` at the present defaults in the stored-data regime: sessions 23 and 24 (122.1 s and 121.9 s; the spread of two sessions is the first
  estimate of noise, 0.2 s). **Baseline B1:** the same in the cold regime, from E1's T0 session. Every rate experiment is run against B0 first and repeated
  against B1 when the event memory exists.

## 5. Workstreams

### R. Rates (U3, U5): a 100 Hz outer loop and configurable inner rates

Every rate limit in `horizon` today, the target and the option that will carry it:

| Rate | Now | Start at | Option (to be added) | What stands in the way |
|---|---|---|---|---|
| Main loop (telemetry read, estimator, command interpolation, logging) | 43 Hz, `sleep(0.02)` + 3.3 ms | 100 Hz | `--loop-hz` | the sleep; Python work of 3.3 ms; timer jitter (pace by a deadline with a short spin) |
| Axis writer thread (input model, vJoy write) | up to 100 Hz | 100 Hz, also 200 | `--axis-hz` | the achieved rate under load is not measured; the vJoy call cost |
| `horizon` solve | every 2nd loop, 47 ms | every loop, 100 Hz | `--horizon-hz` | solve is 11.7 ms median, 13.6 ms at the 99th percentile: **it does not fit in 10 ms** |
| State packet to the worker | every 40 ms gate (47 ms) | every loop, latest state only | worker reads the newest packet and drops the rest | a queue would grow latency |
| Answer age guard | 0.15 s | scaled to the interval plus latency | `--horizon-max-age` | none |
| Prediction step of the plan | 0.06 s, 6 knots over 1.5 s | 0.03 s and 0.02 s | `--horizon-dt` | more steps cost solve time linearly |
| Offline plant stand-in | 100 Hz | 100 and 200 Hz | `--plant-hz` | none |
| Logging | each loop; signal log 10 Hz | each loop at the new rate | existing | file size |

How to reach 100 Hz solving (to be decided by R0): (a) cheaper solve: profile it, cut the candidate count or the horizon steps, a smaller dtype; (b) two or
three worker processes staggered so a fresh answer arrives every 10 ms from solves that still take 12 ms (latency stays at about 17 ms, rate 100 Hz);
(c) the plan updated at a lower rate (for example 50 Hz) while a fast layer corrects at 100 Hz (this is also the reflex layer of workstream F).

Experiments:
- **R0, measurements (no driving, minutes):** profile the solve by part; Windows timer jitter at 100 Hz with a deadline and a short spin; vJoy write cost per call;
  the real axis thread rate under load; how fast the game follows the axes (the full log has the game's own steering input `g_steer` next to our `pos_steer`; at
  100 Hz the delay can be resolved to 10 ms; at 43 Hz it was "0 at the loop's resolution"). If the game samples inputs once per frame (about 60 Hz), a faster
  loop buys little: R0 decides that.
- **R1, offline (the plant, free):** the controller at solve intervals of 10, 14, 23, 47, 94 ms with the answer latency modelled (12 ms solve), latest-state
  semantics; the failure sections and a whole lap, plant grips 0.75 and 0.7, three seeds; the warm-start shift corrected to the measured interval (a fault found:
  it shifts 40 ms while 47 ms passes).
- **R2, implement:** the options above with `horizon` defaults of 100 Hz, nothing else changed; offline tests (period handling, latest-state drop, a worker that
  cannot keep up falls back without growing latency); one short in-game check (`--quick`, stop condition), loop period and jitter logged.
- **R3, the game, 100 Hz against present:** ABBA 10-lap sessions on steering and pedals, stop condition `--offtracks 1`, live log; measures of section 4.
  Gate: not worse on any measure and better on at least one outside the spread; the loop period at 100 Hz must hold (median 10 ms, 99th under 12 ms).
- **R4, bisection of each rate separately** (loop, axis, solve, prediction step), each between 100 Hz and the present value, to find the lowest rate that is not
  worse (or the highest that helps); then the combination. Also the question the user asked first: **is 40 ms (47 ms) too low to catch some behaviour?**
  answered by whether R3 shows a difference in the slip tail, response time or prediction error.
- **R5, the reflex layer:** split into a slower planner and a fast correction every loop (feedback on yaw rate and rear slip against the plan's expectation); only
  if R3 shows the solve rate is the limit, or R1 shows a fast layer helps where a faster solve is too costly.

### M. Memory and practice (U6, U7)

E0 to E7 of "Event memory and practice sessions", with S0 to S6 of "Session memory investigation" folded in: the event machinery and its tests (E0); the chain of
practice sessions with snapshots and timed sessions on each, giving the cold baseline B1 and what practice is worth (E1); how to practise (E2); which part of the
memory carries the gain (E3); expiry and change of setup (E4); `horizon` on the event memory, the stored path and edges withdrawn, a cold plan from the game's
own geometry (E5, S2); a second track (E6); migration of `designed` and `pursuit` off the stored files (E7); and the out lap as a warm-up from live tyre and brake
state (S3).

### F. Foresight (U4)

F0 to F4 of "Foresight investigation": the oracle test (how much is a known grip dip worth), preview length by bisection (1.5, 2.5, 4 s), the live surprise
signal replayed over session 24, the residual map as event memory, and the reflex layer; with the five hypotheses (preview, previous-lap expectation, surprise,
trajectory memory, tyre state).

## 6. Experiment register (update as results come in; failures stay in)

| ID | Idea | Test | Cost | Gate | Status |
|---|---|---|---|---|---|
| R0 | rates are measurable | solve profile, timer jitter, vJoy cost, axis thread rate, game input lag | minutes, no game for most | numbers recorded; decides the route to 100 Hz solving | planned |
| P1 | the solve and the driver loop are cheaper with no new language | cProfile by part, vectorise, smaller dtype, fewer copies; equivalence test on recorded states | minutes, no game | solve ms and loop ms down, output unchanged | done 2026-12-06 (section 14): the loop's track-limit test was the cost (61 percent), compiled; driver 26 to 9 percent of a core |
| P2 | a compiled core (numba, then C or Rust) | the rollout compiled, numpy kept as reference and fallback | hours, needs the runtime or a compiler | solve about 1 ms; the same output | (a) done 2026-12-06: numba, solve 2.6 ms, track-limit test 22 us; (b), (c) C or Rust not needed so far |
| R1 | solve interval and latency in the plant | intervals 10 to 94 ms | minutes | ranking, no clearance | planned |
| R2 | options and 100 Hz defaults | tests plus one short game check | hours of work | loop period holds; tests pass | planned |
| R3 | 100 Hz against present | ABBA 10-lap sessions | about 2 h | not worse on all, better on one | planned |
| R4 | bisect each rate | sessions per bracket | hours | lowest rate not worse | first bracket done 2026-12-06 (section 14): controller solve rate 100, 50, 25 Hz; 50 Hz is the lowest with no hand-backs; loop and axis thread at 50 Hz tried: both stay at 100 Hz |
| R5 | reflex layer | offline then game | hours | only if R1 or R3 asks for it | planned |
| E0 to E7 | event memory, practice | see its section | E1 about 3 h | E1: timed after practice beats cold beyond spread | planned |
| S3 | out lap from live tyre and brake state | log analysis then a rule | hours | out lap slower than lap 2, lap 2 to 3 fastest | planned |
| F0 | oracle: value of known grip dip | plant | minutes | decides F3 | planned |
| F1 | preview length 1.5, 2.5, 4 s | plant by bisection | minutes | solve time fits | planned |
| F2 | surprise signal | replay of session 24 | minutes | leads the lap 10 spin, few false alarms | planned |
| F3 | residual map in event memory | plant learning curve | hours | learns the dip in 2 to 3 laps, stable | planned |
| A | assembled `horizon-h2`: 100 Hz + event memory + foresight | each idea on and off against B1, then all together | days | beats B1, not worse on clean share | planned |

## 7. Order of work

1. **Now (offline, no game):** R0 measurements and the solve profile; the metrics script; F0 and F1 on the plant; E0 machinery and tests.
2. **First game experiment: R3** in the present regime (labelled stored-data, B0), because it is the user's priority and the cheapest; repeat on B1 later.
3. **E1** (the practice chain) in parallel with analysis; it supplies B1.
4. **F2, F3, S3, R4, E2, E3** as the data allows; each against B1.
5. **A, the assembled model,** only for what survived; ablations one at a time; the sums reported honestly, including what did not help.
6. Document every result in the plan sections and here; no push.

Budget guide: a 10-lap session is about 25 minutes; R3 about 2 hours, E1 about 3 hours, R4 and E3 about 2 hours each, assembly about 4 hours. Stop conditions
before every batch; the machine must be left alone during sessions.

## 8. Open questions for the user

1. The game's own track layout, boundary lines, meshes and car files as given (proposed: yes).
2. The fitted car model as knowledge of the car (proposed: allowed; refit on another track later; online identification in the first laps as later work).
3. The event lifetime (proposed: about 72 hours after the last write) and whether an event may also span a change of car setup (proposed: yes, with lowered confidence).
4. Whether the hand-written `track_params.json` and `analog_tuned.json` zones are to be retired for `designed` (proposed: list them as scripts, decide later).
5. How aggressive practice may be (the bound on how far past the limit a probe may go, in metres and in time lost).

## 9. Log of the user's prompts of 2026-12-06 and where each is recorded (audit written from the session transcript, not from memory)

The first version of this file was written from recollection; this table was made afterwards by reading every prompt. Gaps found are marked and closed here.

| Time | The user asked | Recorded in | Gap found |
|---|---|---|---|
| 2026-12-05 evening | review an outside review of the automated driving, plan a third driving model from it | `docs/third-model-plan.md` (whole), `knowledge/` | none |
| `/goal` 2026-12-05 | continue with the new driving model plan | steps 0 to 9 results in the plan | the goal was cleared by the user at 15:49 on 2026-12-06 |
| earlier 2026-12-06 | slide-provoking exploration: "Yes, run it"; speed sensitive steering is an aid and stays off, the steering rate against speed belongs in the driving logic | plan, "Step 1 refit"; U1 | none |
| 15:53 | confirm that off-tracks are still judged by boundary geometry only, and that watching surface again would not make a lap unclean | U2; memory note on track limits | none |
| 16:04 | (1) learned grass edges for faster laps are fine, boundaries stay the only determinant of unclean laps; (2) explain the recommendation to close the plan | U2; the explanation was given in chat only | **the step 9 direction (close, earlier hand-back, slide-tail change) was never chosen.** The user's later prompts ask for investigations towards `horizon`, so the plan is not closed; step 9's gate stays recorded as failed and the program below is the direction. To be confirmed by the user. |
| 16:22 | "Don't we have 3 models: pursuit, designed and this new one? Does 'controller' mean automated driving 'model'?" | answered in chat only | **not documented before.** Added as section 10 (glossary). |
| 16:25 | 40 ms is 25 samples a second; a human processes at least that fast; optimise the rate with bisection starting with the doubling (80 ms against 40 ms); is the rate too low to catch some driving behaviour? | "Sample-rate investigation"; R-series | the measured interval is 47 ms, not 40, so "doubling" is 94 ms in the game's whole loops (recorded) |
| 16:26 | a human processes ahead and has expectations; plan how to factor this in | "Foresight investigation"; F-series | none |
| 16:29 | is the sampling rate the overall refresh rate, or are there sub-sampling rates; was there a 100 Hz model in the past and what did it mean; are we far off how fast a human processes information; "let's really consider that" | "layers of rate" table and R-series | **the user's belief was recorded only as a request.** My claim that a human's whole loop delay (0.15 to 0.25 s) is longer than ours (about 0.1 s) is an inference, not a measurement: the 0.1 to 0.2 s in `docs/analog-driving.md` is the car's yaw response to steering, and our end-to-end latency (command to the game's own input to the car's response) was never measured. R0 measures it; until then the argument for faster rates stands on its own merits (finer control, less lag in the loop), and the experiments decide. |
| 16:33 | no long-term learned data maps; memory from the out lap; slower out lap while tyres and brakes warm up; session memory is fine; plan a to-do | "Session memory investigation" (audit of what is loaded); memory note | none |
| 16:38 | practice sessions are valid for learning the track, off-tracks not disqualifying; practice and timed sessions, both in a private in-game session; a short-term learned track memory carried between practice sessions | "Event memory and practice sessions" (E0 to E7); memory note | none |
| 16:42 (1) | thoroughly review and document; plan one investigation that brings all ideas together, experiment with everything | this file, sections 1 to 8 | the review was not checked against the prompts until this section |
| 16:42 (2) | **a 100 Hz `horizon` outer loop; configurable refresh rates for every inner loop; start at 100 Hz everywhere a rate limit exists; bisect lower rates afterwards** | R2 to R4 in section 5 | **not acted on at first: the file only planned it and asked whether to start.** Started afterwards (section 11). |
| mid-turn 16:5x | "Git push next"; "did you actually thoroughly review and document our recent prompts?" | push done (127 commits); this audit | the second was a fair challenge: see the first row of gaps above |

## 10. Glossary (answers the question of 16:22)

- **Driving model, or follower** (`--follower`): how the car is driven. Three exist: `pursuit` (the original aim-point follower, kept as a reference, no runs in the game),
  `designed` (the working driver, about 117.8 s at Imola with the Maserati) and `horizon` (the third model, planned from an outside review, about 122 s).
- **Controller:** the part of `horizon` that chooses steering and pedals (the sampling predictive controller, `horizon/controller.py`). In earlier messages "the controller"
  often meant `horizon` as a whole; here, use "`horizon`" for the driving model and "the controller" for that part.
- **Planner:** the part of `horizon` that sets the speed profile around the lap (`horizon/planner.py`).
- **Car model:** a fitted physical model of the car (tyres, loads, delays, `horizon_model_*.json`). Not a driving model; the word "model" is overloaded in this repository.
- **Driver (`gtr2-drive-lap.py`):** the program that reads the game, runs the chosen driving model, applies the input model and writes the vJoy axes.
- **Guard (hand-back):** the driver returns control to `designed` when the controller's answer is stale, the car is more than 4.5 m from the path or the sideslip exceeds 10 degrees.
- **Session, event, practice, timed:** see "Event memory and practice sessions".

## 11. The 100 Hz work (section 5, R-series): inventory, what is built, results

**Every rate in the `horizon` run, with its option and its default now** (default 100 Hz wherever a rate exists, for `--horizon-steer` or `--follower horizon`; the old
values are `--loop-hz 0 --axis-hz 0 --horizon-hz 25`, and `gtr2-explore.py --extra "..."` passes them):
| Rate | Old | Option | Default for `horizon` | Status |
|---|---|---|---|---|
| Main loop of the driver (telemetry read, `designed`'s pedals and guards, estimator, command interpolation, full log) | 43 Hz (`sleep(0.02)` + 3.3 ms work) | `--loop-hz` (0 = old sleep) | 100, paced by a deadline | built; the spike test's 12-sample window made a window in time so impact judging does not change with the loop rate |
| Axis thread (input model, vJoy write) | `sleep(0.01)` + work (not measured under load) | `--axis-hz` (0 = old) | 100, deadline | built |
| State packets to the controller | every 2nd loop, 47 ms | `--horizon-hz` | the loop rate | built; gate at 0.85 of the period against jitter |
| Controller solvers | 1 process, 11 ms a solve | `--horizon-workers` | 1 (use 2 for 100 Hz) | built; answers kept by the newest state |
| Worker input | every packet queued | (always) | newest state only, older dropped | built |
| Warm start shift | nominal 40 ms | (always) | the measured time between solves | built (the old shift lagged 7 ms a solve) |
| Prediction log (extra rollout 4.8 ms) | every solve | `--predict-every` | 1 (4 for 100 Hz runs) | built |
| Prediction step of the plan | 0.06 s | `--horizon-dt` | 0.06 | built as an option; 0.01 s (100 Hz) is six times the rollout cost, to be measured, not yet run |
| Look-ahead | 1.5 s | `--horizon-len` | 1.5 | built as an option |
| Plan knots | 6 over the look-ahead | (fixed `KNOTS = 6`, the reply format) | 6 | not configurable yet |
| Offline plant | 100 Hz | `--plant-hz` | 100 | not built |
| Signal log (`--sig-log`) | 10 Hz | none | 10 | a log, not a driving loop; not changed |
| Answer age guard | 0.15 s | none | 0.15 | not a rate |
The main loop's other logic (the `designed` pedals, the guards, the clean-lap judging) runs in that same loop, so it also runs at 100 Hz now; its time constants were already in
seconds (`dt` measured, windows in time) apart from the one sample window changed above. R3 compares the judging counts (impacts, kerb strikes, track limits) at 100 Hz and at the old rate.

**R0, results so far (offline, no game):** the solve is 10.7 ms median (11.4 ms at the 99th percentile) at 96 candidates, mostly fixed per-step overhead (64, 48, 32 candidates:
8.9, 7.3, 6.4 ms); the extra rollout for the prediction log costs 4.8 ms. `scripts/gtr2-rate-check.py` streams a recorded lap in real time through the driver's own pipe and worker
processes (10 s each, prediction logged every 4th solve). **Age of the freshest answer when the driver looks at it**, which is what the car feels:
| packets Hz | workers | answers per s | age median / 95th / max, ms |
|---|---|---|---|
| 25 | 1 | 24.5 | 39.9 / 40.4 / 40.5 |
| 50 | 1 | 48.8 | 20.2 / 20.2 / 20.5 |
| 100 | 1 | 79.7 (203 of 1001 states dropped) | 20.3 / 30.1 / 30.6 |
| 100 | 2 | 97.6 | 19.9 / 20.3 / 30.0 |
| 100 | 3 | 97.6 | 19.9 / 20.3 / 30.5 |
So 100 Hz answers need **two** workers (one gives 80 a second), a third adds nothing; the answer's age halves from about 40 ms (the old 25 Hz setting) to about 20 ms. No new dependency was needed.
A compiled rollout (numba, available for this Python, **not installed**: a new dependency and a download need the user's decision) would cut a solve to about 1 ms and make 200 to 400 Hz possible.

**R3, first game session (2026-12-06, 3 flying laps, loop, axis thread and packets at 100 Hz, two workers, steering and pedals, stop at the first off-track):** all three laps clean
(123.49, 120.95, 120.76 s; no impacts, no track-limit violations, one kerb strike a lap), no off-track. The driver's loop held 10.0 ms median (full log). The controller steered 36,584 loops
and was handed back for 177 loops of sideslip over 10 degrees: that is three events of about 0.6 s at x -580, z -468 (one a lap); the counter counts loops, so the 46 of session 24 (at 23 ms)
and the 177 (at 10 ms) are both about 1 to 2 seconds of hand-back. Two workers made 52,594 solves (about 100 a second together), 74 states dropped; **the solve slowed under the load of the whole run:
median 12.2 ms (10.7 offline), 99th percentile 21 ms, longest 90 to 100 ms** (the game, the driver at 100 Hz and two solvers share the cores). Laps 2 and 3 were about 1 s faster than session 24's
(121.9 s); three laps are not a comparison. The CPU of this run was not logged (the monitor of section 12 came after); the user heard the machine's fan at maximum during it.
Not yet done: the paired A/B (old rates against 100 Hz), the 10-lap session with the CPU log, the bisection of lower rates.

## 12. CPU load and the fan (user, 2026-12-06)

The user heard the CPU fan at maximum during the 100 Hz session and asked whether the change is the likely cause, and to record a note and log the CPU. Answer: **probably yes, not yet measured.**
The 100 Hz run roughly doubles the work: the driver's loop runs 2.3 times as often with 3.3 ms of work each (about a third of a core, plus the 100 Hz axis thread), two solver processes
each solve about 50 times a second at 11 to 12 ms (about 0.6 of a core each), and the game itself is heavy. Total demand is around 2 to 2.5 cores on top of the game's, on an 8 core
machine; the earlier runs had one solver at 21 solves a second (0.25 of a core). It is accepted for now (user), with these watches:
- **The driver now logs the CPU once a second** (`gtr2_driving/cpumon.py`, `runs/cpu_<time>.csv`, standard library only): the whole machine busy percent, the driver, the solvers and the game in percent of one core, and the driver's loop period
  (median, 99th percentile, longest) over the same second; `live_status.json` carries the totals, and a summary line is printed at the end of each run.
- **What would be harm:** the loop period at 100 Hz rising above 12 ms at the 99th percentile (starved), the solve time above the interval it must meet, the game's frame rate or the
  game's own physics falling behind (the game's core percentage flat at its limit while the machine is saturated), thermal throttling (not measured: temperature sensors are not read; if
  the loop period shows slow seconds while the machine is not saturated, look at throttling).
- **How to read it:** a loop period that stays at 10 ms with the machine under about 80 percent busy is healthy; solvers above 100 percent of a core in total is the cost of 100 Hz answers; a lower setting
  (`--horizon-workers 1`, `--horizon-hz 50`, `--loop-hz 50`) is the remedy and the bisection of section 5 finds the cheapest rate that is not worse. A compiled rollout (numba) cuts the solver
  load to a fraction (the user said yes to installing it on 2026-12-06; see below).

**First measurements (the 2-lap 100 Hz session of 2026-12-06, `runs/cpu_20261206_121419.csv`, 2 solver workers, `--predict-every 4`):** whole machine busy 35 percent on average (70 at most) of 8 cores; the game 92 percent of one core (it saturates its main thread, 100 at most); the driver process 28 percent of a core (42 at most); the two solvers together 129 percent of a core (150 at most), i.e. about 0.65 a core each. Total demand is about 2.8 cores, so the fan is the sum of the game, the solvers and the driver, not a saturated machine. The loop period median is 10.0 ms, the 99th percentile 11.1 ms on average, so the loop is not starved; the **longest period in a second reached 65 to 84 ms** in both sessions (a stall, cause not known: garbage collection, the game, or the scheduler), worth a look in R0 (timer jitter). Verdict: accepted, with P1 and P2 (section 14) as the way down. (The first session's solver column read 0 because the venv `python.exe` is a launcher and the work runs in its child; `cpumon.py` now adds up the child processes.)

## 13. Gear hunting on the out lap (user, 2026-12-06)

The user saw the driver shift 4-5-6-5-4 (or 5-6-5-6) repeatedly on a straight and recalled earlier work. Found in the full logs of session 24 (43 Hz) and of the 100 Hz session: **it is not new and not from the loop rate**; it happens on the
out lap at the pit-exit straight at x 28 to 130, z -12 to 27, speed 13 to 24 m/s: after a shift the clutch is in (`g_clutch` 1.0) with the throttle at 100 percent, the engine flares to the limiter (7433 rpm), and the
rev-limiter rule (`rpm` above 0.97 of the limit, duty above 0.5, 0.5 s after the last shift) upshifts again, 4 to 5 to 6, at 13 to 18 m/s where the speed implies only 1,300 to 1,500 rpm; the optimiser then shifts back down
(6 to 5 to 4) when the revs fall. The earlier work: the `--limiter-sanity` option (2026-12-02) is exactly this guard (from 3rd gear the rpm the speed and gear imply must be above a share of the limit), and it was left **off by default** after
a pair of sessions showed no lap time gain (then a lap 1 loss was found to come from the carried grip map). **Changed now: `--limiter-sanity` defaults to 0.5.** Verified offline only so far (the logged rpm against the rpm implied by speed and gear); the next game session shows the out lap's gear trace.

**Result of the first fix, and the second fix (same day).** The first 100 Hz session with the default 0.5 still climbed 4-5-6-5-4 on the out lap: the guard stopped the limiter rule, but the next branch (the gear model, `best_gear`) read the flared 7,433 rpm as revs to shift away from and upshifted. Every shift kept the clutch in about 1.5 s longer, so the cycle ran 4 to 5 to 6 and back (13 to 24 m/s, rpm 7,433 while the speed implied about 2,000). **Second fix:** while the engine rpm is more than 1.5 times the rpm the speed and gear imply (gear 3 and up, `--limiter-sanity` on), the model holds the gear. **Verified in the game** (2 laps plus the out lap, 100 Hz): the out lap now has no 6th gear and no flare; the only 4 to 5 shifts are at 59 m/s with the clutch out and the only 5 to 4 are under braking at 46 m/s (full log `full_20261206_121419.csv`). Lower-gear hunting in the slow section (2-3-2-3, 3-4-3) is still there in both sessions and is a separate question (hysteresis 1.10 and 1.25, cooldown 1.5 s).

## 14. To-do: reach 100 Hz at the least CPU cost (user, 2026-12-06)

The user: the driving scripts are Python; C or Rust would probably be more efficient; and the code itself should be searched for optimisations, because 100 Hz "should be very doable" for the processing needed. Two to-dos, in this order (the cheap one first, because it also tells whether the second is needed):

- **P1. Optimise the existing code (no new language).** Profile one solve by part (`cProfile` on `controller.solve` with a recorded state; the rollout cost, the candidate sampling, the corridor lookups, the plan packing, the pipe), then work down the list: fewer Python-level loops per candidate (vectorise over all 96 candidates and the time steps together, which `_rollout_cost` may already do only partly), float32 where the fit allows, no array copies per call, lookups of the road by a precomputed index instead of a search, fewer candidates when the answer does not change (checked on the plant), reuse of the previous solution's cost terms. Also the **driver side**: the 3.3 ms of work in each loop (the telemetry read, the spike test, the logging rows) and the axis thread; the cost per loop is paid 100 times a second now. Measure with `gtr2-rate-check.py` (answers per second and age) and with the CPU log (`cpu_*.csv`), accept a change only when the controller's output is unchanged on the offline equivalence test. Status: planned.
- **P2. A compiled core (numba, C or Rust).** Candidates in order of effort: (a) **numba** (the user approved installing it; it is installed and pinned but does not import until the x64 Microsoft Visual C++ runtime, `MSVCP140.dll`, is present), expected about 1 ms a solve instead of 11 ms; (b) a **C or Rust library** called from Python (`ctypes` or `cffi`; Rust with `pyo3` or a plain `extern "C"` function) for the rollout and the candidate costs only, the rest staying Python; (c) the **whole controller and the 100 Hz loop in Rust or C** later, only if the profile shows the Python loop itself (telemetry read, vJoy writes, logging) to be the cost, since the solve is not the only load. **This machine has no C or Rust compiler** (`gcc`, `cl`, `clang`, `cargo`, `rustc` and `zig` are all absent, checked 2026-12-06), so (b) and (c) need an install that is the user's decision (Visual Studio Build Tools for C, `rustup` for Rust) and would also add a build step to a repository that so far needs only Python and its pinned packages. Keep the numpy rollout as the reference: any compiled version must match it on a recorded set of states (the same equivalence test as P1) and must stay optional (fall back to numpy when the library is missing). Status: planned, blocked on the runtime or compiler.
- **P1 result so far (first pass, 2026-12-06, `gtr2-solve-profile.py`):** a solve is 10.7 to 11.5 ms median (192 rows: 96 candidates under two grips, 25 steps of 0.06 s). About 7.8 ms is the step loop and the path costs inside `_rollout_cost`, 1.7 ms the input racks, the rest sampling and interpolation. The time scales with the rows (48 rows 6.5 ms, 192 rows 11.4 ms, 768 rows 27 ms), so about 5 ms is call overhead and the rest arithmetic; there is **no cheap numpy win**: stacking the front and rear axle maths into one array (kept equal to the reference to 4e-14) gave 11.5 ms against 11.5 ms and was dropped, and float32 saves only about a third on the transcendental calls at this array size. Reaching about 1 ms needs a compiled loop (P2); numpy alone stays near 10 ms, so 100 Hz solving costs two workers at about 0.65 core each. Cheaper in numpy only by asking less: fewer candidates (48 rows 6.5 ms), a coarser step (`--horizon-dt`), or fewer solves than loops (`--horizon-hz`). Not yet profiled: the driver's own 3.3 ms of work per loop and the axis thread, and the 65 to 84 ms stall seen once or twice per session.
- **P2(a) result (numba, 2026-12-06, after the x64 Visual C++ runtime was installed):** the three loops of the rollout (the vehicle step loop, the three input racks, the cost along the road) are compiled in `horizon/rollout_nb.py`; `controller.py` uses them when numba imports and keeps the numpy code as reference and fallback (`use_numba=False`). **A solve is 2.6 ms instead of 10.7 to 11.5 ms (4.2 times faster)**, and the candidate costs equal the frozen numpy reference to 1e-15 on 200 places along the lap (`gtr2-solve-profile.py --check`, and `test_horizon.py` check_numba). Offline rate check at 100 Hz: **one worker now gives about 90 to 100 answers a second with the freshest answer 10 ms old**, where two numpy workers were needed before; the first start compiles the loops (cached afterwards in `__pycache__`, so the first worker of a fresh checkout is slow to start, about 268 ms on its first solve once cached). Half of the remaining 2.6 ms is the compiled rollout itself (single thread); `parallel=True` over the rows is possible but would spend more cores, which is the thing to avoid. One trap found on the way: `scripts/gtr2_ui/coverage.py` shadows the third-party `coverage` package that numba imports, so `rollout_nb` imports numba with directories holding a `coverage.py` off `sys.path`. **Game-session CPU with one compiled worker (2026-12-06, `runs/cpu_20261206_140050.csv`, 631 s, 100 Hz loop, `designed` steering, the controller in shadow mode, 4 flying laps 1:59.0, 1:57.9, 1:57.6, 1:57.9, no off-tracks):** whole machine busy 22 percent on average (34 at most) against 35 (70) with two numpy workers; solvers 30 percent of a core (81 at most, at start) against 129; driver 26 percent of a core (42 at most); game 92 percent of a core; loop period median 10.0 ms, 99th percentile 12.0 ms on average. Two seconds of 631 had a loop above 30 ms (639 ms at 1 s and 103 ms at 4 s, both loading the compiled code); none mid-lap, so the 65 to 84 ms stalls of the numpy sessions did not recur. The game and the driver are now most of the load; the driver's own loop work is the next profile. Not shown by this run: the controller steering (the `--control` run still fails at the slow corner).
- **P1 result, the driver's own loop (2026-12-06, new option `--loop-profile`: 19 timing marks across the main loop, a table of ms per loop at the end of the run, `cpumon.SectionTimer`).** With the compiled solver the loop did 3.0 ms of work (the other 7 ms of the 10 ms period is the pacing sleep). **61 percent of it, 1.84 ms, was the geometric track-limit test** (`limits.wheels_beyond`: 4 tyres x 4 footprint corners x 2 boundary lines x 13 segments = 416 point-to-segment distances per loop, in pure Python); the pedal section was 0.48 ms (16 percent) and everything else (telemetry read, log rows, events, target, follower, gears, status) 0.02 to 0.08 ms each. Compiled with numba (`gtr2_driving/limits_nb.py`, the Python path kept as the reference and the fallback, `Boundaries(..., use_numba=False)`): **22 us per call instead of 1.9 ms (86 times faster), flags equal and margins equal to 9e-16 on 3,000 poses** (`test_limits.py`, 1,210 of them with a tyre beyond a line). Same 2-lap 100 Hz session again (`cpu_*` of 2026-12-06 16:30): **work per loop 1.2 ms, the driver 9 percent of a core (max 19) instead of 26 (37), the whole machine 19 percent busy (max 26) instead of 22 (36)**, solvers 31, game 92, loop median 10.0 ms; laps 1:58.8 and 1:57.9, no track-limit events. What is left in the driver: the pedals (0.47 ms, 39 percent of the 1.2 ms), the telemetry read (0.08), the full-log row (0.06); not worth compiling now (about 5 percent of a core for the pedals). The loop's only slow iterations are at startup (588 ms in the first packet to the worker, 103 ms in the lap-start events). The 65 to 84 ms mid-lap stalls of the numpy sessions did not recur in either profiled session.
- **The controller driving at 100 Hz with the compiled worker (2026-12-06, `gtr2-explore.py --kind none --laps 3 --offtracks 1 --control --pedals`, loop, axis and solves at 100 Hz, one worker, `--loop-profile`):** steering and pedals by the controller for 3 flying laps, **36,690 loops steered, 0 hand-backs, all three laps clean (no off-track, no track-limit event): 2:04.6, 2:02.1, 2:00.3** (step 8 with two numpy workers at 40 Hz of the loop: mean 2:04.9 over 10 laps; `designed` 1:57.8). CPU: machine 19 percent busy (max 34), driver 8 percent of a core, solver 30, game 92, loop median 10.0 ms. So the "controller fails at the slow corner" of the steering-only mode (step 7, section "Step 7 and 8 result" of `docs/third-model-plan.md`) is not what the pedals-too arrangement does; the open question is pace (2.5 to 6.8 s behind `designed`, falling lap by lap: tyres warming, or the controller's own memory), not reliability.
- **Rate bracket, the controller's solve rate (R4, 2026-12-06, one session each of `gtr2-explore.py --kind none --laps 3 --offtracks 1 --control --pedals`, loop and axis thread 100 Hz, one compiled worker):**

| Controller solves per second | Flying laps | Hand-backs to the driver | Solver CPU (core) | Machine busy |
|---|---|---|---|---|
| 100 | 2:04.6, 2:02.1, 2:00.3 | 0 of 36,690 loops | 30% | 19% |
| 50 | 2:00.9, 2:01.5, 2:00.9 | 0 of 36,718 | 15% | 17% |
| 25 | 2:01.5, 2:01.3, 2:00.7 | 337 of 36,406 (sideslip over 10 degrees 161, over 4 m from the path 176) | 8% | 16% |

  All nine laps are clean (no off-track, no track-limit event). **Reading, with the limit that it is one session per rate (the lap-to-lap spread of one session is about 1 to 2 s, so the differences in lap time are not significant): 100 Hz buys no pace over 50 Hz; 25 Hz still finishes clean laps with the same times but the driver has to take over 337 times, so the controller is nearer its limit there; 50 Hz is the lowest rate with no hand-backs and costs half the solver of 100 Hz.** Not decided, the user's call: whether the default of `--horizon-hz` stays equal to the loop rate (100) or becomes 50. The loop rate, the axis thread and a repeat of 50 Hz follow.
- **Rate bracket, second part (same day, same session type, solves at 50 Hz):**

| Session | Loop / axis thread | Flying laps | Hand-backs | Driver / solver CPU (core) |
|---|---|---|---|---|
| repeat of the 50 Hz row | 100 / 100 | 2:01.1, 2:02.0, 2:00.3 | 0 of 36,736 | 7% / 15% |
| loop at 50 Hz | 50 / 100 | 2:02.1, 2:01.5, 2:00.9 | 18 of 18,406 (sideslip over 10 degrees) | 5% / 15% |
| axis thread at 50 Hz | 100 / 50 | 2:03.4, 2:00.6, 2:00.5 | 0 of 36,706 | 7% / 15% |

  All nine laps clean, machine 17 percent busy in all three. **Reading:** the repeat agrees with the first 50 Hz session (0 hand-backs; mean 2:01.1 and 2:01.1). Lap times do not separate any of the settings. Halving the loop rate saves about 2 percent of a core and brings back a few hand-backs, so **the loop stays at 100 Hz**. The axis thread at 50 Hz showed no difference and no measurable saving, so **it stays at 100 Hz**. The only setting worth changing for CPU is the solve rate (100 to 50 Hz); that choice is the user's. Limit: one session each for the loop and axis rows.
- **Steering-only re-run with the compiled worker (2026-12-06, `--control` without `--pedals`, 100 Hz loop, 50 Hz solves): still fails.** Off-track on flying lap 1 at x -549, z -450 (the corner at about 2100 m), after hand-backs for more than 4 m from the path at the slow corner x -1191, z -484 (about 1460 m): the same two places as sessions 2, 6, 7 and 8 of step 7. The faster solve does not help, which fits the explanation recorded in `docs/third-model-plan.md` (the controller plans its steering against its own braking, the `designed` pedals differ). Not fixed. Steering and pedals together is the arrangement that drives clean laps; making steering-only work would need the controller to predict the driver's pedals, a design change that is not planned.
- **Steering-only with the driver's pedal held (experiment, same day, `--horizon-hold-pedal`, off by default; one session):** the controller plans its steering with the driver's current pedal held over the horizon. The slow corner at 1460 m passed with no hand-back (0 of 5,184 loops, against 76 without it), but the car still went off on flying lap 1 at x -537, z -426 (about 2100 m). Partial: a held pedal does not foresee the driver braking later. Steering-only is still not usable.
- **Second sessions of the 50 Hz loop and axis rows (same day):** loop at 50 Hz 2:03.4, 2:03.0, 2:01.6 with 22 hand-backs for sideslip (again some, as in the first); axis thread at 50 Hz 2:01.1, 2:02.0, 1:59.7 with 0. Both clean. The reading holds: loop and axis stay at 100 Hz.
- **Axis thread at 25 Hz (lower end of its bracket, one session, controller on steering and pedals):** off-track on flying lap 1 shortly after the controller took over (39 hand-backs for more than 4 m from the path). So the axis thread may be 50 Hz but not 25; it stays at 100 by default. The loop needs no lower run: 50 Hz was already worse than 100 (hand-backs in both sessions).
- **Decision (user, 2026-12-06): the controller's solve rate defaults to 50 Hz**; the overall loop rate (`--loop-hz`), the vJoy axis thread (`--axis-hz`) and the solve rate (`--horizon-hz`) stay open to any value.
- **Decision (user, 2026-12-06): the compiled path is the default** and any Python that runs at high CPU is compiled (numba first) before it is used for real: the rule is in `docs/script-conventions.md`, "Compile hot code". The shadow worker prints which path it runs at start and takes `--no-numba` (the numpy reference, for A/B runs); `Shadow(..., numba=False)` passes it on.
- **What decides it:** the profile (P1) and the CPU log. If one solve falls to a few ms in plain numpy, 100 Hz needs one worker and little load, and P2 is only for headroom (250 or 400 Hz). If it stays near 10 ms, P2(a) is the first thing to do when the runtime exists. P2(c) is for when the loop and logging, not the solve, are the load.
- Register entries: P1 and P2 are in the experiment register of section 6.

## 15. Braking prediction for steering-only control (user, 2026-12-06)

The user: design it; it might show something new for faster lap times.

**Problem.** In steering-only control the `horizon` controller planned its steering against braking of its own, while the `designed` driver braked at other places and strengths. It went off at about 2100 m.

**Design (`Controller._expected_pedal`, option `--horizon-predict-pedal`, off by default).** The expected pedal at each point of the 1.5 s horizon is what the car did at that place on the last pass (a lap ago), plus the present difference from it fading over 0.4 s; the place is reached at the remembered speed. Memory: one pedal and speed per 2 m of lap, filled continuously, in the worker process only (nothing stored, per the no-stored-maps rule). Nothing remembered: the present pedal is held. `--horizon-from-lap 2` lets the controller take over only once the memory holds a flying lap.

**Offline (`gtr2-pedal-predict.py`, `designed` laps, error of the pedal over 1.5 s / in windows with braking / time braking starts):** with a flying lap remembered (5 laps) hold 0.287 / 0.474 / 0.98 s; last pass 0.089 / 0.154 / 0.05 s; with the fading correction 0.093 / 0.161 / 0.05 s. With only the out lap remembered (3 laps): hold 0.285 / 0.475 / 0.96; last pass 0.338 / 0.509 / 0.62; corrected 0.309 / 0.448 / 0.52.

**In the game (steering by the controller, pedals by `designed`, 100 Hz loop, 50 Hz solves):**

| Variant | Result |
|---|---|
| no prediction | off on flying lap 1 at about 2100 m |
| present pedal held (`--horizon-hold-pedal`) | off on flying lap 1 at about 2100 m, the 1460 m corner passed |
| prediction, from flying lap 1 (memory = out lap) | past 2100 m, off at about 2540 m |
| prediction, from flying lap 2 | controller laps 1:58.0, 1:58.6; 0 hand-backs; clean |
| the same, repeated | controller laps 1:57.1, 1:58.3, 1:58.6; 36 hand-backs (sideslip, 2100 m); clean |

(One run of the prediction had a memory bug that overwrote the whole lap; it is not in the table. `test_horizon.py` check_pedal_memory covers it.)

**Reading.** Steering-only control works once the pedals are foreseen. Its five controlled laps average 1:58.1, against about 1:57.8 for `designed` alone and 2:00 to 2:04 for the controller on steering and pedals. So **most of the controller's lost time is in its pedals, not its steering**; that is the lead for faster laps. Limits: two sessions; not a paired comparison with `designed`.

**Next ideas, not started.** (1) Take over from lap 1 using the driver's own planned target speed ahead instead of the memory. (2) Give the pedals-too mode the same memory as its starting guess, then let the controller improve on the remembered braking point, a lap-by-lap search within the session.

## 16. Controller pedals anchored to the remembered braking (user goal, 2026-12-06)

**Idea.** The controller on steering and pedals was 2 to 6 s a lap behind `designed` while steering-only was level, so its pedals lose the time. `--horizon-anchor-pedal` (off by default; with `--horizon-from-lap 2`): until it takes over, the worker remembers the pedal used at each 2 m of lap; then every candidate pedal is that memory taken up to 0.15 s earlier or later, plus a little more or less (sigma 0.1). The memory is frozen at takeover, so braking cannot creep later lap by lap.

**First try:** clean but 2:03.0, 2:01.8 (full throttle 38 percent of the lap against 56 for `designed`): candidates were clipped at full pedal, so the average of the best ones was always below it. **Fixed** by clipping in the inputs only: 1:57.7, 1:57.9.

**Alternating sessions (3 laps, the controller takes laps 2 and 3, all clean, no hand-backs):**

| Order | Driver of laps 2 and 3 | Laps 2, 3 |
|---|---|---|
| 1 | `designed` | 1:57.8, 1:57.5 |
| 2 | controller, anchored | 1:58.2, 1:57.8 |
| 3 | `designed` | 1:57.7, 1:57.7 |

With the earlier anchored session the controller averages 1:57.9 over 4 laps, `designed` 1:57.7 over 4. **Level, not faster** (0.2 s, within the spread of a session or so). The controller's pedals are no longer the loss, but they are close copies of `designed`'s: the search is only 0.15 s wide. The largest remaining loss is the slow corner at about 1400 to 1500 m (0.6 s in the one compared lap pair). Next, not started: move the reference lap by lap toward the best clean lap with a bounded step, and widen the search only where there is grip margin.

**Moving reference (`--horizon-anchor-move`, same day, 6-lap sessions).** A lap faster than the reference's becomes the reference, so each step stays inside the 0.15 s search. Session 1: controller lap 2 at 1:57.9, then off on lap 3; the reference update looped over about 12,000 samples and stalled the solver ("no fresh answer"), now vectorised. Session 2: controller laps **1:57.6, 1:56.5, 1:57.3**, then off-track on flying lap 5 at x -544, z -42 (about 2550 m) after 176 hand-backs for being over 4 m from the path. 1:56.5 is the fastest lap of the day (best `designed` 1:57.5). One session: promising, not reliable. Next: take a lap as reference only when it had no hand-back, and limit the drift from the original reference.

**Guarded moving reference (same day).** A lap becomes the reference only if the car never strayed (over 4 m from the path or over 10 degrees of sideslip, above 12 m/s), and at most twice. One 6-lap session: **all clean**, `designed` lap 1 1:59.0, controller laps 2 to 6: 1:59.1, 1:58.4, 1:59.0, 1:58.8, 1:56.8 (84 hand-back loops for sideslip). Lap 5 became the reference; lap 6 followed at 1:56.8. Mean of the five 1:58.4, against 1:57.9 with the fixed reference: no reliability problem in this session, but the early controller laps were slower than in other sessions, so one session cannot say whether the moving reference is faster on average. Needs alternating sessions against the fixed reference before it is a default; it stays off.

**Alternating 6-lap sessions, fixed against guarded moving reference (same day; controller on laps 2 to 6):**

| Order | Reference | Controller laps | End |
|---|---|---|---|
| 1 | fixed | 1:57.5, 1:57.7 | off-track |
| 2 | moving | 1:57.9 | spun and stopped at x -495, z 5 |
| 3 | fixed | 1:58.2 | off-track |
| 4 | moving | 1:57.9, 1:58.1, 1:58.8, 1:59.4, 1:57.9 | completed, clean |

**Reading.** The moving reference is not faster (mean of its completed controller laps 1:58.3, fixed 1:57.8) and it stays off. More important: **the anchored controller is not reliable over a longer run, with either reference: 3 of these 4 sessions failed**, against clean `designed` sessions the same day. The earlier "level with `designed`" holds for two-lap stints only. Open: where and why it fails (about 2500 to 2700 m in the located cases).

**Where the three failed sessions failed (from their logs; corrects "about 2500 to 2700 m" above):** order 1 off-track at lap distance 3180 m, order 2 spun at about 2600 m, order 3 off-track at 2157 m. Three different corners. Around 2400 to 2750 m the controller laps braked where `designed` did (2400 against 2405 m) with nearly the same speeds, but ran 3 to 5.6 m from the guide path against 2.5 m for `designed`. **Inference, not proven:** the failures come from the controller holding its line less tightly (one conservative-grip car model, 4 m take-over limit), not from its braking points. Test next: anchored pedals with `designed` steering, which no option does yet.

**Pedals only (`--horizon-pedals-only`, anchored pedals with `designed` steering, one 6-lap session):** off-track on the controller's first lap at 3190 m, the same place as the first fixed-reference failure (3180 m). **The inference above is wrong, at least for this corner: the failure happens with the controller's pedals and `designed`'s steering.** One session. So the anchored pedals are not as close to `designed`'s as their braking point and speeds near 2400 m suggested; the chicane near 3180 m is the place to compare pedal traces next.

**The chicane compared (pedals-only session, lap 1 `designed` against lap 2 controller pedals).** From 2960 to 3060 m the controller brakes less (0.40 to 0.51 against 0.57) and arrives faster: 38.6 against 37.1 m/s at 3040 m, 21.5 against 17.7 at 3100 m, 18.9 against 15.7 at 3120 m. The car then drifts wide (2.6 m from the path at 3160 m, 7.6 at 3180, `designed` 1.2) with the throttle nearly closed. **So the cause here is too little braking, about 15 to 25 percent, giving about 3 m/s too much at the apex.** Likely reason, not tested: the pedal is carried as 6 knots 0.3 s apart and averaged over the best candidates with different time shifts, both of which flatten braking peaks. Fix to try: more pedal knots or apply the remembered pedal directly with the controller choosing only the shift and a scale.

**Remembered pedal applied directly (fix for the flattened braking; part of `--horizon-anchor-pedal`).** The command is now the remembered pedal at 0.02 s resolution, moved and raised by what the search chose, instead of the average of 6-knot candidates. One 6-lap session: **all clean**, controller laps 1:58.5, 1:57.9, 1:59.8, 1:58.5, 1:59.4 (mean 1:58.8; `designed` about 1:57.7), 334 hand-back loops (sideslip 242, over 4 m from the path 92). The chicane failure did not happen. Slower than before the fix and than `designed`, and one session does not show the reliability; it stays off by default.

**Takeover lap by default (same day).** With `--horizon-predict-pedal` or `--horizon-anchor-pedal` the controller now takes over from flying lap 2 unless `--horizon-from-lap` says otherwise: before that its memory holds no flying lap. Checked in the game with steering-only prediction and no lap option: `designed` lap 1 1:59.1, controller laps 1:57.7, 1:58.6, 0 hand-backs, clean. This avoids the first-lap failure; it does not make the controller able to steer lap 1 (that would need another source for the braking ahead).

