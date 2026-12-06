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
| R1 | solve interval and latency in the plant | intervals 10 to 94 ms | minutes | ranking, no clearance | planned |
| R2 | options and 100 Hz defaults | tests plus one short game check | hours of work | loop period holds; tests pass | planned |
| R3 | 100 Hz against present | ABBA 10-lap sessions | about 2 h | not worse on all, better on one | planned |
| R4 | bisect each rate | sessions per bracket | hours | lowest rate not worse | planned |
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

## 11. Status of the 100 Hz work (section 5, R-series)

Started 2026-12-06 after the prompt of 16:48. Findings from R0 so far (offline, no game): the solve costs 10.7 ms median (11.4 ms at the 99th percentile) at 96 candidates and
the extra rollout the worker does for the prediction log costs 4.8 ms, so one packet costs about 15.5 ms and **one worker cannot keep up with a 10 ms interval**. The cost is
mostly the fixed per-step overhead of 25 numpy steps: 64, 48 and 32 candidates take 8.9, 7.3 and 6.4 ms. Ways to 100 Hz without a new dependency: fold the prediction log into the same batched rollout
(saves 4.8 ms), more than one worker staggered, a shorter plan (fewer steps) as a bisection variable. A compiled rollout (numba, a new dependency, not installed) would reach
about 1 ms but needs the user's decision on the dependency. Details and results follow in this section as they come.
