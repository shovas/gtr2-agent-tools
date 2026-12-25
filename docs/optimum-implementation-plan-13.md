# Plan M: adaptive driving, not lap scripting (the mission since 2026-12-18)

**Status: archived 2026-12-24, 12:10, at the user's word; the mission from 2026-12-18 to then. The plan now is `docs/plan-passport.md` (other tracks and cars; the user lifted the limit to Imola and the MC12 below that day).** What follows is **the
plan as scheduled on 2026-12-14,** amended by the review in section 1b (M1 and a small M2 baseline may run alongside plan L). The rest of plan M starts when plan L (`docs/optimum-implementation-plan-12.md`) and any plan running then are exhausted. Until then the principle below already applies to plan L work (plan L section 2c, `docs/current-mission.md`), and plan L's small cards L11 (learning ablation), L12 (robustness baseline) and L13 (continuous adaptation) are its first steps. Whatever they finish is not repeated here.

## 1. My review: what I changed and why

- **Targets unchanged.** The real race and qualifying lap times (M4 1:48.500, 1:48.202, 1:46.975, pole 1:45.593) and the acceptance protocols stand. Robustness is reported beside lap time, and it does not replace it.
- **Order.** The audit and ablation (M1) come first, because they are cheap and size the problem. Robustness tests (M2) start in the offline plant, then move to small in-game forms. Continuous adaptation (M3) follows, as it needs M1's numbers. Local replanning (M4-adapt) comes only with evidence, because it is large.
- **Scope: Imola and the Maserati MC12 only (user, 2026-12-14).** Items that move to another track or car are scrapped: the former M5, and the mission text's "validation on unfamiliar tracks and different cars". Generality is judged within this combination: disturbances, fuel, tyre state, conditions and altered lines.
- **Constraints carried over:** simulation mode, no aids; human-like inputs (in-game disturbances at human rates); geometry-only track limits; event-scoped learning, no stored maps; no hardcoded per-corner fixes; downloads need the user's yes; never push unasked.
- **Two limits:**
  - In-game disturbances can only be injected through the driver's own inputs. The game's state (position, speed) cannot be set, so position and heading tests are offline-first.
  - (Scrapped with M5: the note on another track or car.)

## 1b. Amendments (outside review, 2026-12-14), adopted; these override section 2 where they differ

1. **Track learning is not vehicle adaptation.** M1 compares four configurations, each over 7 flying laps: no event learning; 4 learning laps then frozen (the current model); continuous section learning (`--optimum-learn-laps 0`); and 4 learning laps then continuous vehicle-state adaptation. The last one is the intended direction and needs M3, so M1 runs the first three now and the fourth when M3 exists. Location-dependent track knowledge (the per-section factors) is kept apart from the car's changing capability (a car-wide estimate).
2. **The harness must test the real controller.** Checked: `gtr2-corner-sim.py` uses pure-pursuit steering and a simple speed-error pedal, and the Horizon plant takes one signed pedal, simple gearing and zero initial yaw rate and lateral velocity. M2 therefore reuses optimum's own tracker, acceleration-law pedals and gear logic where practical. It adds separate brake and throttle, actuator delays, realistic initial states and the geometry track-limit rule (all four tyres beyond the line). Every result says whether it ran the real controller or a substitute. Time-boxed: no open-ended simulator work.
3. **Reuse the disturbance infrastructure:** extend `gtr2_driving/horizon/provoke.py` and the explore options. Randomised, repeatable, human-rate disturbances, with schedules hidden from the controller, held-out seeds, and the applied inputs verified from the log. Start small.
4. **One coherent vehicle-state estimate.** Checked: four adaptations write the same `lon.scale` (`gtr2-drive-lap.py` lines 2412, 2471, 2480 and 2488: learn scale, cold tyres, grip, fuel) and can overwrite each other. M3 replaces them with one estimator:
   - front and rear capability estimated separately, from tyre demand, load, temperature, wear and fuel, with an uncertainty;
   - recent evidence weighted more heavily when capability changes, with no endless averaging of stale grip;
   - "not enough evidence of grip" kept apart from "evidence of not enough grip".
   Braking, corner speed, brake release, throttle and steering are driven from that estimate.
5. **Transfer within Imola:** held-out corner tests. Estimate capability from a subset of corners, validate on the excluded ones, and rotate the exclusions. The per-section speed learning must not see the held-out corners. This tests whether the driver learns the car rather than corner speeds.
6. **Robustness acceptance reports:**
   - clean completion rate;
   - median and worst disturbance time loss;
   - recovery time and distance;
   - maximum sideslip and yaw error;
   - track clearance;
   - steering oscillation and reversals;
   - undisturbed lap time.

   Comparisons are made at similar approach speeds and pace, so a driver is not rewarded for slowing down. Tests are paired, with matching seeds; promising candidates then run held-out seeds. The formal lap-time protocols are unchanged.
7. **Progressive degradation:**
   - Offline: gradual and sudden front and rear grip changes, independently.
   - In the game: the natural change of wear, temperature and fuel over a stint.

   The test is whether the driver adjusts before persistent sliding or track-limit failures. The aim is maximum sustainable pace under the current conditions, not equal lap times.
8. **Adaptive local trajectories, incrementally (M4-adapt):** first several short-horizon legal continuations from the actual state (a different apex, brake release or exit when returning to the line would cost stability or speed), reusing Horizon and keeping the human-like actuator limits. A full predictive-controller rewrite comes only after that.
9. **Focus:** plan L lap-time work continues. The adaptive work does not wait for every lap-time lever to be exhausted: M1 (ablation) and a small M2 baseline may run between plan L screens. Performance, adaptability and reliability are developed together.

## 1c. Further points from the same review (2026-12-14), adopted

- **Naming:** the trajectory card is **M4-adapt**, so it is not confused with the M4 race milestone (1:48.500).
- **The four learning configurations, named:**

  | Configuration | Track learning | Vehicle adaptation |
  |---|---|---|
  | A, unlearned | off | off |
  | B, the accepted model | 4 laps, then frozen | the existing feedback |
  | C, continuous track learner | the whole stint | the existing feedback |
  | D, adaptive driver | 4 laps, then frozen | continuous vehicle-state estimate (M3) |

  D is the objective. C is only an experiment: the review reads the section learner as averaging all past grip observations with no recency weight, so it would grow less responsive as the tyres wear. M1 checks that in the code before running C.
- **Harness, the concrete fix:** extract the accepted controller (tracker, acceleration-law pedals, gear choice) into functions that run against either the game's telemetry or the offline plant. That serves plan L as well. The offline track-limit check moves from the car's centre to the four-tyre rule. Separate brake and throttle are needed for the deliberate overlap the accepted model uses.
- **The capability model:** keep "where the car is" (track knowledge: geometry, surface, line) apart from "what the car can do now" (the vehicle condition: wear, temperature, fuel, grip, balance, uncertainty). Available grip per axle is conceptually the surface grip times a vehicle-condition factor, with load sensitivity, aero and combined slip in the real form. Grip lost at one corner then lowers the expectation at the next ones.
- **Local continuations (M4-adapt), the first candidates:** when the car is off the line, compare (a) a gradual return to the line, (b) a later apex, (c) less entry speed to protect the exit, and (d) holding the wider line until the car settles. Choose the fastest feasible one under the vehicle model's uncertainty.
- **Reporting:** robustness is reported separately for nominal driving, disturbed driving and changing vehicle condition, with one fixed metric set (section 1b item 6); that set is the "M2 score" that M3 refers to. Seven laps are a screen only: promising comparisons are repeated as paired sessions with the same disturbance seeds.
- **M4-adapt and pace:** any trade-off against nominal pace is reported explicitly. The lap-time rules are never relaxed silently.
- **Scope wording:** robustness shown here is within-car, within-track generalisation (Imola and the MC12), and is described as such.

## 2. Cards

| Card | Content | Done when |
|---|---|---|
| M1 | Audit and ablation. Finish plan L section 2c's audit table with numbers: learning off, learning frozen after 4 laps, learning never frozen, each over 7 flying laps. Audit every tuned constant and stored artefact for Imola-specific assumptions (list and classify). | Dependence on learning measured; constants classified as physical, geometric, or Imola-tuned |
| M2 | Robustness regression suite. Offline (`gtr2-corner-sim.py` and the Horizon plant): randomised entry position, heading, speed, steering, braking, throttle and grip disturbances, with held-out seeds. In-game: brief human-rate throttle or steering disturbances at random places, plus fuel (27 and 50 L) and tyre states (fresh against end of stint). Measures: clean completion, stability, recovery time, time lost, resumption. Closed-loop only; replayed telemetry does not count. | A repeatable suite with a baseline for the accepted model, re-run per candidate |
| M3 | Continuous vehicle adaptation. Live estimates of front and rear available grip (demand-aware, not the raw grip fraction), tyre wear and temperature, fuel mass and balance, understeer and oversteer, combined tyre demand, and measured braking and drive capability. Feed them into braking points, entry speeds, steering demand, brake release and throttle, through the whole run. | A candidate that keeps or improves pace and improves the M2 score, especially late in the stint |
| M4-adapt | Adaptive trajectory execution, with evidence. Horizon's local predictive model over optimum's global plan: alter the immediate trajectory when grip, position, heading or speed differ, preferring stable, fast, legal driving over tracking error. | Better M2 recovery and time lost, no loss of nominal pace |
| ~~M5~~ | Scrapped (user, 2026-12-14): no other track or car yet. | |

## 3. Mission text (user, 2026-12-14, as given)

> Driving model principle: adaptive driving, not lap scripting
>
> Continue pursuing the established real-world race and qualifying lap-time targets. However, ensure that performance improvements develop a genuinely capable automated racing driver rather than an increasingly specialized lap-execution script.
>
> Human racing drivers learn circuits, braking points, racing lines and vehicle behavior. Nevertheless, they remain in control throughout the lap and continuously adapt to the actual state of the car. Our driving model should exhibit the same essential capabilities.
>
> Design principles: 1. Treat the precomputed minimum-time trajectory as a preferred reference, not an immutable instruction. 2. Preserve genuine closed-loop steering, braking, throttle and gear decisions based on current vehicle state. 3. Distinguish learning track geometry from learning vehicle capability and memorizing location-specific solutions. 4. Do not introduce hardcoded corner-specific commands, predetermined pedal sequences or solutions dependent on repeating an identical lap. 5. Prefer general physical relationships, state-dependent controllers and geometry-derived decisions over empirically tuned location-specific exceptions. 6. Exploratory learning may end after a prescribed number of laps, but adaptation to changing vehicle conditions should continue throughout the event. 7. A driver that deviates from the intended trajectory should determine the best feasible continuation from its actual state. It should not blindly attempt to return to the original line when doing so compromises stability or performance.
>
> Audit the current driving model: identify which parts of the accepted Optimum implementation are precomputed from track geometry, derived from vehicle physics, learned during the event, frozen after the learning phase, recomputed from live telemetry, or dependent on historical Imola-specific tuning. Quantify dependence on learned speed profiles through controlled ablation tests. Audit inherited model parameters and stored trajectory artifacts for implicit track-specific assumptions.
>
> Continuous vehicle adaptation: investigate how to use available telemetry to continuously estimate front and rear available grip, tyre wear and temperature, fuel-dependent mass and balance, understeer and oversteer, combined longitudinal and lateral tyre demand, and actual braking and acceleration capability. Do not treat a low grip-fraction reading as a direct measurement of physical grip loss without accounting for tyre demand and vehicle state. Use these estimates to adapt braking points, corner-entry speeds, steering demand, brake release and throttle application. The goal is to maximize performance under current conditions rather than react only after the planned trajectory becomes infeasible. Preserve the existing event-scoped learning restrictions.
>
> Robustness regression tests: establish a repeatable regression suite that evaluates the driver's response to small unexpected changes in position and heading, corner-entry speed, steering, braking, throttle, available grip, fuel load, tyre condition and intended racing trajectory. Begin with the existing offline plant and extend to appropriate GTR2 tests. Randomize disturbances and keep selected test cases held out from controller development. Measure clean-lap completion, stability, recovery time, time lost following disturbances and the ability to resume competitive driving. Include validation on unfamiliar tracks and different cars without manually retuning the general controller for each circuit. Distinguish genuine closed-loop tests from replaying historical telemetry, which cannot establish the consequences of changed commands.
>
> Adaptive trajectory execution: where justified by the evidence, investigate combining Optimum's global minimum-time planning with Horizon's local predictive vehicle model. Allow the local controller to alter its immediate trajectory when grip, position, heading or speed differs from expectations. Prioritize stable, fast, legal driving rather than minimizing racing-line tracking error at all costs.
>
> Development priorities: do not turn this requirement into another large infrastructure detour. Continue productive Plan L experiments and preserve all existing acceptance protocols. Initially, audit the current model and establish a small robustness baseline. Expand it progressively as new driving capabilities are implemented. Report robustness alongside nominal lap-time performance. A faster driver that only works under narrowly repeated conditions is not necessarily a better driver. The ultimate objective is a fast, reliable, generalizable automated racing driver capable of learning and adapting as a skilled human driver would.

## Results

**M1 A, learning off on L.14 (50 L, 10 laps, 2026-12-14 21:07):** all ten laps clean, no impacts at all (not even the seam), kerb strikes 1 to 5 a lap. Mean **1:49.68** (109.678); laps 5 to 10 mean 1:49.63; spread 109.48 to 109.88 s (0.40 s). Against L.14 with learning (1:49.13) the event-scoped learner is worth about 0.55 s, and the learning-off driver is slower but steadier: no seam strike means it runs a slightly more conservative line through x 14.4. The learner is real adaptation, not noise.

**M1 C, learn throughout (`--optimum-learn-laps 0`) on L.14 (50 L, 10 laps, 2026-12-14 21:28):** all ten laps clean (4 seam impacts at x 14.4 to 14.5, in the window). Mean **1:49.09** (109.085), -0.04 s against L.14's 1:49.13: not a pass by the 0.1 s rule. Laps 5 to 10 mean 1:49.07 with a spread of only 0.11 s (109.02 to 109.13), against L.14's frozen-after-4 trial laps. Learning that never freezes did not drift or degrade over ten laps; it is at least as good as the frozen learner and is the more adaptive policy (it can follow tyre and fuel change). **Decision:** keep the race base as L.14 by the 0.1 s rule, but prefer C as the plan M default for M2 onward, since it is equal on pace and closer to the adaptive principle.

M1 summary: off 1:49.68 / frozen after 4 laps 1:49.13 / throughout 1:49.09.

**M1 C in qualifying (27 L, 2 sessions x 7 laps, 2026-12-15 00:07 to 00:39):** best clean laps 1:48.85 and 1:48.87 (seam impacts in the window counted clean; Q2's lap 7 went 3.6 m beyond the line at 4543 m, Variante Bassa, and is not counted). Against L.14's qualifying sessions (1:48.49, 1:48.80, 1:48.81, 1:48.96): the same. Learning throughout does not find extra pace in the light car; consistent with the ledger finding that qualifying runs the race's corner minimums. Game repo reverted to FuelSetting 49.

**First robustness probe on optimum (2026-12-15, 3 flying laps each, 50 L):** mid-corner pedal disturbance at Acque Minerali (2560 to 2640 m, `gtr2-explore.py --mode quick --kind brake --stretch 2560 2640`, levels lift, 0.2 and 0.35 brake, `--provoke-ignore-impacts`). Two earlier attempts were invalid and are not counted: the car was over the provoker's 30 m/s limit at 2080 m, and at Acque Minerali the optimum pedal law overwrote the disturbance (fixed: it is now applied last). Undisturbed, the 2395 to 2950 m unit takes 13.06 to 13.17 s.

| Level | L.14 (frozen after 4 laps): speed at 2640 m, unit time | C (learning throughout): speed, unit time |
|---|---|---|
| lift | 27.5 m/s, 13.10 s (the lift hardly showed) | 25.7 m/s, 13.26 s |
| brake 0.2 | 23.4 m/s, 13.44 s | 23.9 m/s, 13.50 s |
| brake 0.35 | 23.4 m/s, 13.49 s | 21.6 m/s, 13.85 s |

- Both recover without leaving the track: no track-limit events, peak sideslip 4 to 8 degrees, no spins, the only impact the known seam. A hard mid-corner brake costs about 0.3 to 0.8 s in the corner.
- One session of three laps per configuration: the difference at 0.35 brake (C 0.36 s slower) is a hint, not a result. This is the baseline the plan M state estimate must beat or match.

**Sizing configuration D on the accepted model (2026-12-15, 51 flying laps of seven L.35-family sessions, 50 L):** held-out corner test. For each of seven corner units, the lap's deviation in used axle grip (side force over load, 97th percentile), lowest speed and time was compared with the mean deviation of the other six. Mean correlation: front grip 0.07, rear grip -0.09, lowest speed -0.09, time -0.10. **After lap 2 there is no car-wide change to track in a 7 to 10 lap run:** used grip stays within about 2 %, tyre temperature within 2 to 4 C. Lap 1 is different: tyres 10 to 15 C cooler, grip 1 to 3 % lower. So a car-wide estimate cannot make the nominal race run faster; its value is in warm-up, long stints, fuel change and disturbances, and it has to be tested there. The lap-to-lap spread is local (plan L section 17).

### Early warning of a loss of control, offline (2026-12-16)

`scripts/gtr2_driving/optimum/stability.py` (`SlipWarning`): warns when the sideslip plus 0.2 s of its smoothed rate passes 12 degrees while the slide grows, above 15 m/s. It knows nothing of track position. Not wired into the driver yet; shadow mode comes first.

Measured on 211 full logs since 2026-12-14 (about 1,800 lap lengths). Event: sideslip past 12 degrees for at least 0.1 s. 95 events, 29 of them went past 25 degrees. "Warned" means at least 0.15 s ahead:

| Day | Events per 100 laps | Sideslip over 8 degrees: warned, false alarms per 100 laps | This signal: warned, false alarms per 100 laps |
|---|---|---|---|
| 14 Dec | 10.0 | 57 of 66, 30 | 53 of 66, 15 |
| 15 Dec | 1.8 | 13 of 13, 17 | 13 of 13, 9 |
| 16 Dec | 3.7 | 14 of 16, 12 | **16 of 16, 5**, median 0.44 s ahead |

- The form was picked from 14 candidates on all three days together, so the table by day shows consistency, not a held-out test. New runs are the held-out test.
- **Held-out test (added 2026-12-24, offline, 624 full logs of December 17 to 24, about 4,480 lap lengths, provoked slides included):** 165 slides past 12 degrees; 148 warned at least 0.15 s ahead (any warning in the 2 s before; median 0.34 s), 91 of them by a warning that stayed on until the slide (median 0.17 s). 9.2 other alarms per 100 laps, 6.9 of them slides past 8 degrees that were caught. The same count on December 14 to 16 gives 59 of 72, 13 of 13 and 19 of 19 (to 14:48), close to the table. So the signal holds up on new laps; it has still never acted in the driver.
- Nearly all events happen off the throttle or on light braking while turning, few under power.
- Warnings also rank the lines by how hard they are to drive: L.66 none in 6 laps, L.68 one, L.69 nine in 6 laps. To be reported beside lap time from now on.

Next: log it in the driver (shadow), then a response that eases the pedals, tested offline before any lap.

## Plan M started (user, 2026-12-18 night): plan L is exhausted (plan 12 section 59.12)

Brief: extend the what-if model into braking and slow corners; look for time at braking and entry; compare whole feasible alternatives by elapsed
time (K48's lesson); M1 and M2 quickly; M3's unified capability estimator as a performance lever; adaptive local continuations; a new opportunity
budget on the qualifying base; event-level uncertainty beside lap statistics. Saved in `docs/current-mission.md`.

### Where the lap's time goes, qualifying base (18 qualifying laps, laps 2 to 4 of six sessions)

Per corner sequence, seconds per lap in braking (brake over 0.05), partial throttle and full throttle: braking 28.2 s, partial 18.6 s, full 60.0 s.
The tyres' combined use, as |a| over 1.5 times the total wheel load (downforce included) divided by the mass, has its median at 0.71 to 0.81 while
braking and 0.59 to 0.95 on partial throttle. **That ratio overstates the room left:** at 2400 to 2560 m, where it says braking uses half the
capacity, the car is trail-braking through a long left (lateral 12 to 24 m/s2, outer front grip 0.3 to 0.5) and follows the plan to 0.5 m/s. The
braking zones are combined-grip limited, not under-braked; a fair budget needs the capacity under the actual lateral demand from the what-if model,
not from a fixed coefficient. Global braking deceleration above 13.0 stays closed (plan 12).

### M3 audit: the four `lon.scale` writers

The four adaptations that write `lon.scale` (learning scale, cold tyres, grip scale, fuel scale) are all **off** in the qualifying and race bases: the
weakness is latent, not costing time now. What the bases adapt is the per-section speed learning (SustainedGrip, frozen through qualifying) and the
feedback stages. **First M3 question, being driven:** practice learns at 50 L and qualifying runs at 18 L, about 32 kg lighter. Practice at 38 L (the
least that carries 10 flying laps), qualifying unchanged, against practice at 50 L: two events each, in turn.

### The what-if model in braking and slow corners (brief item 1)

Added to the exit model of plan 12 section 59.10: the measured brake map (deceleration net of drag against pedal, 0.1 s late: 0.2 6.3, 0.4 9.3,
0.6 10.9, 0.78 13.3 m/s2; the pedal never goes past about 0.85), combined braking and side force on both axles (60/40 split), and the logged brake
replayed. Offset to the real line, replaying logged pedals from each lap's state, held-out L.86 session, rms over the window:

| Window | Exit model (59.10) | + braking | + optimum's own tracker, understeer 1e-4 s2/m2 |
|---|---|---|---|
| 600 to 800 m | 0.17 | 0.18 | 0.34 |
| 1130 to 1330 m | 4.21 | 0.31 | 0.71 |
| 2080 to 2320 m | 0.23 | 0.26 | 0.55 |
| 2400 to 2600 m (trail braking) | - | 1.08 | 0.77 |
| 3830 to 4080 m | 23.2 | 0.64 | 0.51 |
| 4450 to 4700 m | 15.7 | 0.97 | 0.29 |

Lower front grip under braking makes it worse (1.3: 1.1 to 2.0 m), so the 1 to 1.7 m the car runs wide at 2450 to 2575 m (the same on every lap,
spread 0.07 to 0.31 m) is the tracker's own line (0.3 s preview, kinematic feedforward), which the second model reproduces. **State:** about 0.5 m
everywhere; the path-tracking law is better on exits, the real tracker in slow corners. Enough to compare whole entry choices by time, not yet to
judge a 0.5 m margin to the edge.

### Braking and entry offline (brief item 2): no technique lever in the lap-to-lap evidence

- **Peak force:** the pedal peaks at 0.80 to 0.85 in every zone (the map's top, 12.5 m/s2; the car makes 13.3 to 14.6). Using it was K13 and the
  later zones of L.33 and L.56: rejected three times (plan 12). Not reopened.
- **Onset and release, 18 qualifying laps:** brake onset varies 0.4 to 0.8 m (sd) per zone, release 0.3 to 0.4 m, and onset does not predict the
  time from 150 m before the zone to 400 m after it (|corr| 0.02 to 0.49, slopes under 0.03 s per metre), except at 1350 m (corr 0.87): there **later
  is slower**. The what-if model gives 0.1 s for braking 0.1 s later at 4350 m, but with the outside margin 0.08 m smaller, the kind of trade that
  K48 showed costs time later on. Release 0.1 s earlier: -0.08 s, the same margin. Neither is a measured gain.
- **Where the scatter really is:** on all 54 laps (race and qualifying) the 2950 to 3350 m stretch has sd 0.126 s, five times any other. Its 15
  slowest laps are all from 50 L race sessions, where the plan's own target is 2 to 3 m/s lower through 3010 to 3130 m. **The plan's learned speed
  and the fuel load decide this, not the braking.** That is the practice-fuel test now running (M3 section).
- **Trail braking at 2400 to 2560 m:** the car follows the plan to 0.5 m/s while the outer front tyre is at grip 0.3 to 0.5. It is grip-limited,
  and the 1 to 1.7 m wide line is the tracker's own (the model reproduces it).

Next: the practice-fuel result. If lighter practice lifts the learned plan, M3's estimator has a measured target (the plan should follow the
car's mass and grip, not the practice session's). Then the CasADi corner sequence at 2950 to 3350 m and 1350 m, with the model as it is (about
0.5 m), judged on time to 400 m after the corner.

### M2 harness, first slice (2026-12-18 night, written while the game ran)

`scripts/gtr2_driving/optimum/harness.py`: the accepted `Tracker` and `Longitudinal` (acceleration-law pedals with the qualifying base's settings),
imported unchanged, in closed loop on the validated point-mass plant (braking map, axle side-force limits, rear friction circle, understeer 1e-4,
human-rate pedals at 8 per second, the brake 0.1 s late). Optional disturbance hook `disturb(t, s) -> (d_cmd, d_pedal)` for the robustness suite.

**Validation, one whole lap** fed the plan logged on qualifying lap 3 of full_20261218_163905: **1:45.1 against the real 1:45.85** (0.74 s
fast), speeds within 0.3 to 1.3 m/s at 12 checkpoints, lateral error rms 0.59 m (largest at 2100 m, -1.0 m, and 4500 m, -0.9 m), 6 s of compute
a lap. The 0.74 s is mostly what is still missing: the feedback stages of gtr2-drive-lap.py (slip governor, ThrottleEase, Traction, the K47
lifts), gears and the steering rack. Offline test `t_harness` (test_optimum, 93 checks).

**Not yet:** the feedback stages and gear logic extracted (plan 13 1c "harness, the concrete fix"), four-tyre track limits (only the path's
room to the centre), the disturbance suite and the M2 score. Not usable to accept anything until the 0.74 s gap is explained stage by stage.

### M3 first question answered: lighter practice learns the same plan (2026-12-19 night)

Practice at FuelSetting 38 (39 L, 10 flying laps) against 49 (50 L), qualifying unchanged (18 L, three 4-lap sessions, laps 2 to 4 timed), events
alternated 38, 49, 38, 49 on the qualifying base. The game folder's fuel commit was reverted after each 38 event (game repo clean, FuelSetting 49).

| Event | Practice | Qualifying laps 2-4, mean (9 laps) | Event SE |
|---|---|---|---|
| 38 a | 39 L, clean | 1:46.02 | 0.007 |
| 50 a | 50 L, **one track-limit failure on its last lap (1:51.7)**, so no qualifying (the protocol) | - | - |
| 38 b | 39 L, clean | 1:45.97 | 0.023 |
| 50 b | 50 L, clean | 1:46.07 | 0.018 |

Against the 50 L control over all its events (27 laps on 2026-12-18 afternoon at 1:45.93 plus 50 b): 1:45.97, so the 38 L practice is **+0.03 s,
slower**. Against 50 b alone it is -0.07 s, but 50 b is the slowest control event so far, and candidate event 38 a does not beat the control mean.
Under the pass rule this is a **reject, under 1 SE**. The learned factors agree to 0.02 everywhere except section 12 (1.15 at 50 L, 1.12 and 1.10 at
39 L, lower when lighter). **Conclusion:** practice fuel does not limit what is learned, so M3 gets no fuel target from it. The 0.14 s spread of
event means across the two nights (1:45.93 to 1:46.07) is now the dominant uncertainty. Every comparison must alternate its events, as this one did.

### M2 harness: where its 0.74 s comes from (2026-12-19)

Per corner sequence, harness minus real, the same plan (qualifying lap 3 of full_20261218_163905): 235 m -0.03, 630 m -0.14, 970 m -0.17,
1335 m 0.00, 1925 m -0.15, 2395 m -0.19, 2950 m 0.00, 3640 m -0.03, 4335 m +0.06 s.

- **Separate brake and throttle with K8's overlap** (the pedal law's `overlap`, added as `Harness(overlap=True)`): braking time per zone closer
  to the real one (970 m 2.80 against 3.04 s, was 2.72), lap 1:45.03. Not the gap.
- **Acceleration on full throttle** matches within the noise at equal speed, upshifts included (630 to 970 m), so the drive table is not it.
- **The logged stage ceiling replayed by distance** (`run(ceiling=...)`): 1:45.47, but it adds out-of-phase losses at 2950 and 4335 m (+0.18,
  +0.17). A distance replay cannot stand in for the stages; they have to be modelled.
- **What is missing, first case found:** after the 630 m corner the real car **brakes briefly (pedal -0.18 at 640 to 648 m)** and then holds
  0.3 throttle until 672 m (the unwind stage). The brake comes from a stage after the unwind in the chain (logged in `thr_grade`, opt_why 0),
  not from the pedal law. The harness does neither, and that is its 630 m gain. The other three gains (970, 1925, 2395 m) are to be traced the
  same way, stage by stage, before any harness result counts.

### M2 harness: the gap is the plant, not missing stages; cornering drag added (2026-12-19)

- **The pedal law matches the car.** Fed the real lap's states (s, u) in open loop, the harness's `Longitudinal` brakes on the same samples as the
  logged one 99.3 % of the time (1216 real, 1204 harness). The 640 m brake is the law reacting to the real car's state. Its settings in
  `qualifying_lon` are right, and the per-loop assignments in gtr2-drive-lap.py change nothing that matters on this lap.
- **The missing physics was cornering drag.** A point mass loses no speed to the side force. Added `SCRUB`, the share of the side force that
  acts against the motion (slip-angle drag). Fitted to the lap total: 0.035 gives **1:45.85, real 1:45.85**. Held out (qualifying lap 3 of
  full_20261219_010654, real 1:45.92): **1:45.90**.
- **Per-segment error stays at about 0.11 s rms** (0.10 without the drag), the same pattern in both sessions: the harness is fast at 970 m and
  2395 m (-0.12, -0.15 s) and slow at 2950 to 4335 m (+0.14 to +0.20 s). It is systematic, so a paired comparison (two controllers in the same
  plant) cancels most of it. Absolute segment predictions are not yet trustworthy; per-corner grip (a higher-speed and a lower-speed mu) is the
  next fit.
- **Use now:** paired controller comparisons and disturbance tests over a whole lap (6 s of compute a lap), judged on lap totals. Not yet
  corner-level acceptance.
- **Tyre load sensitivity does not explain the pattern:** mu x (load / load at 40 m/s)^-n per axle (`LOAD_SENS`, default 0) at n 0.1 and 0.2,
  scrub 0.035 and 0.045: segment rms 0.097 to 0.129 s on both sessions, no better than without. The bias is not grip against load; the next
  candidates are the line itself (the real car runs 1 to 1.7 m wide at 2450 to 2575 m, the harness's own line differs) and gear-limited drive
  in the slow corners (2950 to 4335 m).

### M2 harness: drive by gear and shift gaps measured; the segment bias stays (2026-12-19 morning)

- **Corner minimums:** the harness carries more speed at the apex of every slow corner, by 0.3 to 1.5 m/s (most at 1458, 2081 and 2603 m,
  the same in both sessions).
- **Exit drive was under-modelled:** on full throttle in 2nd gear the real car accelerates at 6.1 to 7.1 m/s2 at 30 to 40 m/s, against the
  harness's 5.5 to 5.8. Refitted from six qualifying sessions (full throttle, nearly straight, shift gaps excluded): 8835 to 8906 N at 27 to
  40 m/s, 5 to 9 % above the old table at 30 to 45 m/s.
- **Upshifts measured:** each costs this much full-drive time: 2-3 at 39.3 m/s 0.074 s (n 67, quartiles 0.067 to 0.083), 3-4 at 50.7 m/s
  0.083 s (n 108), 4-5 at 61.5 m/s 0.098 s (n 72). Now in the harness (`SHIFTS`, firing once and re-armed 3 m/s below; without the re-arm the
  speed hovered at a shift point and the lap took 2:06).
- **Result at scrub 0.035:** 1:45.79 and 1:45.82 against the real 1:45.85 and 1:45.92. **Segment rms 0.098 and 0.112 s, unchanged.** The
  harness is still fast at 2395 to 2950 m (-0.15 s) and slow at 2950 to 4335 m (+0.10 to +0.18 s), in both sessions.
- **Conclusion:** four physical refinements (cornering drag, separate throttle, load sensitivity, drive by gear and shifts) moved the lap total
  but not the segment shape. The bias is likely what a point mass cannot hold: yaw and transient balance at turn-in, and the real car's
  higher-than-modelled apex grip loss (it is 0.3 to 1.5 m/s slower at every apex). **The harness stands as a whole-lap, paired-comparison tool
  only.** Corner-level work goes to the what-if model on logged states (0.5 m) and, for optimisation, CasADi with a yaw model.

### M3 grip replay: one axle-capability estimate, tested on nine stints (2026-12-19)

**Estimator** (`scripts/gtr2_driving/optimum/capability.py`, offline, not wired in). The grip in use is mu = m |a| / W, with m from each lap's
fuel (0.74 kg/L) and W the four wheel loads. An axle is at its limit when its more loaded tyre's grip fraction is under 0.85 while the other
axle's is at least 0.9: that sample is evidence. Each lap's median folds in at weight 0.4. A lap with under 40 samples leaves the estimate
alone, and so does no evidence at all: **no evidence is never read as low grip.** Both axles at 0.95 or more under mu > 1.2 gives a lower bound
only. Replay: that almost never happens (0 to 3 samples a lap), because when demand is high the car is at a limit. Evidence is plentiful: 150
to 240 samples per axle per lap.

**Within a stint** (5 race stints of 7 laps, 4 practice stints of 10, laps 2 on, 57 predictions per axle), predicting the next lap's at-limit
mu, rms:

| | frozen after lap 2 | last lap | running (0.6 / 0.4) |
|---|---|---|---|
| front | 0.0098 (bias +0.004) | 0.0088 | **0.0077** |
| rear | 0.0208 | 0.0234 | 0.0206 |

The front rises slowly through a stint (about +0.4 % after lap 2) and a running estimate tracks it, cutting the error by a fifth. The rear's
lap-to-lap noise hides any trend. **Without the mass correction the front appeared to rise 1.4 %; most of that was the fuel burning off.**

**Qualifying against its own practice** (three events: practice laps 2 to 10, qualifying laps 2 to 4, mass corrected): front -0.3 to +0.7 %
(the uncorrected +0.8 to +1.8 % was the lighter car); **rear +1.5 to +3.7 %, in all nine qualifying sessions.** The learned plan is fixed from
practice, so in qualifying the rear-limited parts of the lap run on a capability about 2.4 % below the car's.

**Where:** rear-limited 3.7 s a lap (front-limited 4.4 to 5.2 s), at 2500 to 3250 m and 3750 to 4750 m, the slow-corner exits. These are also
where the harness is slow, consistent with the point mass missing the rear's limit there.

**What it could be worth:** +2.4 % rear mu is about +1.2 % speed over 3.7 s, about 0.045 s directly. With the exit speed carried down the
following straights, about 0.1 to 0.15 s at most: at the pass rule's scale, not beyond it. **A candidate, not a result.** It is exit power
in rear-limited corners, the family closed in plan 12 (K43 to K48), but it rests on evidence plan L never had: a measured, consistent rear-
capability gap between practice and qualifying. Proposed form, not yet run: in qualifying, raise the frozen plan only in sections whose
practice evidence is rear-limited, by the square root of the live rear estimate over practice's, capped by the 1.20 ceiling.

### Yaw model in the harness: three variants, all worse than the point mass in closed loop (2026-12-19)

`Harness(yaw=...)` replaces the point mass with a single-track model (yaw rate, side slip, axle forces that saturate at the friction ellipse
left after the longitudinal force; the measured drive, brake map and shift gaps unchanged). It adds a traction stage in K43's form: drive only
as far as the rear's ellipse leaves after the side force the turn needs, margin 0.96. Closed-loop lap on the logged plan, both validation
sessions (real 1:45.85 and 1:45.92):

| Variant | Lap | Segment rms | Time > 2.5 m off the line | Max side slip |
|---|---|---|---|---|
| point mass (reference) | 1:45.79, 1:45.82 | 0.098, 0.112 s | - | - |
| generic (CG 59 % rear, stiffness 19 and 20 per unit load, the point mass's axle capacities) | 1:47.55, 1:47.63 | 0.26, 0.27 s | 10.5 to 10.9 s | 8.4 deg |
| `yaw="horizon"`: the fitted horizon tyres, loads, combined slip, geometry and inertia (2026-12-06 fit) | 1:46.86, 1:46.92 | 0.17, 0.18 s | 6.1 to 6.5 s | 5.4 deg |
| horizon + the driver's steering rack (`rack=True`) | 1:47.33, 1:47.34 | 0.23 s | 8.0 to 8.8 s | 10.8 deg |

Found on the way: (1) with no traction stage the model spins on the first power exit (465 m); the real car's stages prevent exactly that.
(2) The point mass's mu (1.55 front, 1.40 rear) assumes a 45/55 force split. Under the single-track's geometric split (41/59) the same mu
oversteers on trail-braking entries, and the real car is front-limited more often than rear-limited (plan 13, M3). (3) The rack makes the
excursions worse, not better.

**Reading:** in closed loop the yaw models drift 1 to 2.5 m wide at corner exits (495, 575, 680, 1095, 1195, 2120 m). The real car does not,
because of the feedback stages not modelled here (ThrottleEase, slip governor, the learned per-section speeds tuned on the real car's own
dynamics). A yaw model cannot be judged in closed loop before those stages exist, and it needs its own open-loop validation against logged
inputs first (horizon's fit was on 2026-12-06 logs, before plan L's line and setup changes). **Decision:** the point mass stays the
harness's default for whole-lap comparisons. The yaw options stay in the module, off. Corner-level optimisation (CasADi) needs a refit of
the horizon car on current logs (open loop, the same windows as its 2026-12-06 fit) before it can rely on yaw dynamics.

### Harness backtest on past experiments with known in-game outcomes (user brief 2026-12-19, item 1)

13 alternating comparisons from the 2026-12-17 and 18 queues (L.84/L.86, the f0/f60/f100 fuel screens with L.87, L.92, L.60, K43, K44,
K47a/b, K48, K48b, the 1.20 race check), 96 clean laps, none from the session the harness was fitted on. Each harness lap replays that lap's
own logged plan (opt_vplan, laps 3 and 5) through the point-mass harness. So it sees what a change did to the learned plan, **not the
controller stages themselves** (none of K43 to K48 is modelled).

| Measure | Result |
|---|---|
| per lap, predicted against real | corr 0.41 (28 L: 0.29, n 81; 50 L: 0.92, n 12); harness 0.20 s fast, sd 0.31 |
| sign of the candidate-minus-control difference | **11 of 13**; **8 of 9 where the real difference exceeded 0.1 s** |
| magnitude | corr 0.55, slope 0.27: predicted differences are about a quarter of the real ones |

| Comparison | Real | Harness |
|---|---|---|
| L.86 - L.84 | +0.064 | +0.136 |
| L.60 - L.86 | +1.065 | +0.535 |
| K43 - L.86 | +0.222 | +0.325 |
| K44 - L.86 | +0.239 | +0.050 |
| K47a / K47b - L.86 | +0.190 / +0.347 | +0.270 / +0.135 |
| K48 - L.86 | +0.008 | **+0.233** |
| K48b - L.86 | -0.008 | +0.048 |
| f60 - f0 | **+0.645** | -0.030 |
| L.86 - L.92 | -0.206 | -0.021 |
| r120 - L.86 (50 L) | +0.050 | +0.022 |

**What the harness can judge:** the direction of a change's effect on the learned plan, when that effect is large (over about 0.1 s).
**What it cannot:** magnitude (a quarter of the real one), anything under 0.1 s (the pass rule's scale is 0.03 s), and stage or controller
changes. K48's +0.233 against a real +0.008 shows that a stage change also changes what is learned, in ways the plan replay misreads. It
also cannot see lap incidents (f60's +0.645). **Consequence:** it can screen out plan or learning changes predicted to lose more than 0.1 s,
nothing more. It cannot accept or rank candidates at the scale the qualifying gap needs. Per the brief: the modelling refinements did not
make intervention predictions good enough, so the approach changes. Candidates are judged in the game, the harness only screens, and model
work goes into short-horizon open-loop prediction from measured states (the brief's item 2), where errors can be isolated.

### Short-horizon prediction by phase: the horizon car refitted on current logs (user brief 2026-12-19, item 2)

`gtr2-vehicle-id.py --mode quick --train 20261217 --test 20261218 --slides 20261219` (written to a scratch file; the driver's model is
unchanged). Simulated from measured states with the logged inputs, held-out windows, median and p95 position error, yaw-rate error, and the
baseline of holding speed, yaw rate and side slip:

| Phase | 0.5 s ahead | 1.0 s ahead | Holding, 1.0 s |
|---|---|---|---|
| all (n 1200) | 0.09 / 0.27 m, 1.4 deg/s | 0.35 / 1.10 m, 1.3 deg/s | 2.36 / 6.09 m |
| cornering, yaw over 12 deg/s (n 549) | 0.13 / 0.34 m | 0.52 / 1.27 m, 3.1 deg/s | 2.99 m |
| near the limit, side slip over 4 deg (n 357) | 0.14 / 0.33 m | 0.54 / 1.34 m, 3.9 deg/s | 3.17 m |
| braking (n 174) | 0.10 / 0.26 m | 0.46 / 1.14 m, 4.0 deg/s | 4.50 m |

Gates: position at 1.0 s under 1 m PASS, yaw and side slip twice as good as holding PASS, rear saturation in time on recorded slides FAIL
(the one slide in the test dates: logged peak side slip 10.4 deg, model 3.4). Fitted: yaw inertia x 2.00, steering delay 0.03 s, rear drive
coupling kd_r 0.16 (old fit 0.059).

**Reading:** open loop, the yaw dynamics are predictive in every phase, braking and the limit included, to about 0.5 m at 1 s. The
closed-loop failures of the yaw harness (above) come from the missing controller stages, not the car model. With this quick refit the
closed-loop harness spins in the first braking zone, so it stays off. The refit is a 3-log quick fit and is not adopted; a normal-mode fit
(24 logs) is for when it is needed.
**Use now:** this open-loop model judges short corner decisions from a measured state (1 to 1.5 s): the M4-adapt continuations (item 5)
and braking-sequence alternatives (item 4), compared by time and end state. That is the K48 lesson: whole alternatives, not one throttle.

### A compensating pair in the harness, and the steering preview (user brief 2026-12-19, items 1 and 3)

The driver scales the tracker's steering feedforward by 1.9 (`--optimum-ff 1.9`; plan H 4.1h: the tracker steered 25 % less than designed on
turn-in). The harness ran the tracker at 1.0, with its understeer constant fitted to make that track. Lateral error profile along the lap
against the real car's (qualifying lap 3, 5 m grid):

| Harness | Lap | e rms (real 0.54) | sim - real rms, corr | Mean e at 2450 to 2575 m (real +1.18) | Segment rms |
|---|---|---|---|---|---|
| ff 1.0, understeer 1e-4 (as fitted) | 1:45.79 | 0.50 | 0.48, 0.56 | +0.52 | 0.101 |
| ff 1.9, 1e-4 | 1:44.98 | 1.43 | 1.15, 0.66 | +2.36 | 0.126 |
| ff 1.9, 3e-4 | 1:45.16 | 1.14 | 0.88, 0.66 | +1.56 | 0.113 |
| ff 1.9, 5e-4 | 1:45.32 | 1.03 | 0.87, 0.54 | +0.76 | 0.102 |

With the real feedforward the point mass tracks 2 to 3 times worse than the car at any understeer. The real car needs 1.9 because its yaw
response lags, and a point mass has no lag. The fitted pair (1.0, 1e-4) therefore compensates one error with another, as the brief suspected.
It holds the lap and the line, but it cannot judge steering changes. Harness option `ff` added, default 1.0, documented as such.

**Steering preview:** the feedforward's preview (`tracker.TAU` 0.30 s) is plan C's start value and was never varied (K31 was the pedal law's
preview). The car runs 1.2 m wide through the decelerating left at 2450 to 2575 m, the same on every lap. A preview tied to speed and
curvature is a candidate for the game, since neither harness can judge it. The option waits until the rear-capability queue ends: the
driver must not change while a queue runs.

### M3 in the game: `--optimum-rear-cap 0.03`, stopped after one event (2026-12-19)

Built (7b70043): practice feeds `AxleCapability` from lap 2 and counts rear- and front-limited samples per 250 m section over its learning
laps. At its freeze it saves the rear estimate and each section's rear-limited share with the factors. Qualifying measures the rear live
from its timed lap 1, and at each lap line raises the sections whose share is 0.5 or more by sqrt(qualifying rear / practice rear), at most
x1.03, within the 1.20 ceiling. Queue: candidate and control alternating, 2+2.

**First event, read from the log:** practice saved rear 1.142 with 7 rear-limited sections. Qualifying measured 1.145, 1.151, 1.154 over its
laps and raised them by **x1.0015, x1.0038, x1.0052**. The replay's 2.4 % does not survive the live estimate. Practice's running estimate is
weighted to its last laps, which are lighter and warmer, and against that baseline qualifying's rear is only 0.3 to 1 % higher. A 0.15 to
0.5 % speed raise in 7 sections is worth about 0.01 s, under what the pass rule can resolve within its cap (about 85 laps a side for 0.03 s).
**Stopped after this event** (the queue's stop file, after the event's own cleanup), not judged on lap times, which cannot decide it.
**Lesson:** the replay compared qualifying with practice's median over laps 2 to 10. The live mechanism, correctly, compares with practice's
recent state. The gap was mostly practice's early laps. Measure a candidate's mechanism in the form it would run, before a queue.

**The stopped event's laps, recorded (not judged):** practice 50 L clean. Qualifying laps 2 to 4: 1:45.90, 1:45.78, 1:45.99 / 1:45.87,
1:45.80, **1:45.74** / 1:46.09, 1:46.02, 1:46.07. Mean 1:45.92, best 1:45.74 (the best lap so far; previous 1:45.82). One event against event
means that spread 0.14 s, with a mechanism worth about 0.01 s: not evidence of a gain. It goes into the combined queue below as the first
candidate event, without changing the rule.

### Queue 34: control, steering preview 0.20 s, rear-cap, alternated (2026-12-19 from 11:20)

Order C, T, R, C, T, R (C the qualifying base `evc`; T + `--optimum-steer-tau 0.20` (83b69a2); R + `--optimum-rear-cap 0.03`). Each
candidate is judged against the contemporaneous controls under the pass rule, event-level means and SE beside the lap statistics. T is
physically motivated: the measured steering lag is about 0.1 to 0.15 s, the preview is 0.30. From measured states the horizon car is 0.4 m
tighter at 2460 to 2500 m with 0.20 (narrower in the model than the real car's 1.5 m, as expected from its yaw-lag gap), and 0.37 m wider with
0.40.

### Braking alternatives from measured states: beyond the model's horizon (2026-12-19, brief item 4)

Tried: from the measured state 30 m before the zones at 1335, 2380 and 4330 m (6 laps), the horizon car with the real tracker in the loop,
logged pedals or modified ones (release 1.3x faster or 0.75x slower, onset 0.05 or 0.1 s later with a steeper rise), scored by time to
250 m on, speed there and worst room. **Not usable:** on the logged pedals themselves the model leaves the road (worst room -1.2 and
-1.5 m), the 1335 m sequence does not arrive within 6 s, and the per-lap results are identical (sd 0.000, a sign of something wrong in the
replay, not chased further). A braking sequence lasts 4 to 6 s. The model is validated to 1 to 1.5 s (0.35 m at 1 s, 0.74 m at 1.5 s, more
after). Braking-technique alternatives therefore go to the game, as controlled, physically motivated changes. The open-loop model is kept for
decisions that resolve within about 1.5 s (turn-in, release, M4-adapt continuations).

### Gear and coasting details in the harness (brief item 6): checked, not pursued

- Shift gaps count down in 10 ms steps: 0.074 s becomes 0.08 s, about 6 ms a shift. Negligible.
- Coasting: none exists. The pedal law never goes under its 0.12 maintenance floor (no samples with throttle under 0.03 and no brake, four
  qualifying sessions). Part throttle without the brake occurs only in short transitions (77 and 49 samples at 0.30 to 0.60), where pedal lag
  spoils the force reading. The harness's part-throttle mapping (throttle x full - (1 - throttle) x 0.2 x full) therefore cannot be checked
  from these logs. It matters only in transitions. Per the brief, not pursued until a prediction needs it.

**Queue 34, results so far.** Control event 1 (C): practice clean; qualifying laps 2 to 4: 1:45.97, 1:45.94, 1:45.94 / 1:45.89, 1:46.03,
1:45.93 / 1:45.88, 1:45.88, 1:45.86, **mean 1:45.92**.

**Steering preview 0.20 s (T): rejected, grossly.** Its practice (50 L) ran 1:47.03 to 1:47.62 on laps 2 to 8, against the control
practice's 1:46.18 to 1:46.84, **about 0.9 s a lap slower**. On lap 9, at x -458 z -1 (28 m/s), the tail swung, the tracker took back control
2.2 m off the line at 11 deg, then came an off-track at x -403 and a side impact at x -397; the car stuck there ("stopped moving"). No
qualifying. The line did tighten where the model said it would (practice laps 2 to 8, mean lateral error 2450 to 2500 m +1.27 -> +0.75 m;
2550 to 2600 m +1.60 -> +1.15; 430 to 520 m rms 0.99 -> 0.53), but it got wider at 2100 to 2150 m (+0.45 -> +1.14), and the car lost time and
stability. **Lesson:** the 1.2 m wide line at 2450 m is not a fault to remove: the 0.30 s preview is part of what keeps the car stable
(the reactive short preview excites the yaw dynamics). The open-loop model got the line's direction right and could not see the lap time
or the instability, as its backtest scope says. The second T event is dropped from the queue (the stop file at an event boundary).

**Rear-cap (R): rejected.** Event 2: practice clean; qualifying 1:45.83, 1:45.85, 1:45.79 / 1:46.17, 1:45.88, 1:46.36 / 1:45.97, 1:45.91,
1:45.86, mean 1:45.95. With event 1 (1:45.92): R 1:45.93 against the contemporaneous control 1:45.92, **+0.01 s, under 1 SE: reject** (the
pass rule's early stop). It matches the measured size of its mechanism (raises of x1.0015 to x1.005, about 0.01 s). The option stays, off.
Queue 34 ended at the event boundary after R2. GTR2 closed, the game folder clean.

### Pooled event ledger, 19 complete events (2026-12-18 to 19)

Qualifying means (laps 2 to 4, three sessions) spread **sd 0.090 s** between events. Practice pace correlates only weakly with them (-0.29).
Learned section factors that differ between events: 1750 m (1.05 to 1.08) and 3000 m (1.10 to 1.19) go with slower events (corr +0.60,
+0.52). Both are high in the learn-high events, so the correlation is confounded with that candidate, not a causal finding. It is a lead:
a high learned factor at those two sections may cost time, not gain it. Control events (`evc`, 7) average 1:45.95; best event 1:45.92.
The pole 1:45.593 is 0.33 s, about 3.7 event sd, away. No lever tried on 2026-12-19 (practice fuel, rear-cap, steering preview) moved it.

## Brief 2026-12-19 b: how the driver turns capability into elapsed time

Data: qualifying laps 2 to 4 of the 19 complete events (171 laps), timed per 250 m section from the logged path distance (the path is 4887 m;
lap times from this timing are within about 0.1 s of the game's, so they are used only for comparisons).

### Is the learner overdriving? At 3000 m, yes, beyond a factor of about 1.15; at 1500 m, no

Event means against the learned factor, the seven laps with big losses at 3000 m removed:

| Section | Factor | Own time | Next section | Exit speed |
|---|---|---|---|---|
| 3000 to 3250 m | 1.10 to 1.13 (14 events) | 6.71 s | 4.63 s | 43.8 m/s |
| | 1.15 to 1.19 (5 events) | 6.70 s | 4.70 s | 42.5 m/s |
| 1500 to 1750 m | 1.12 (6) | 6.39 s | 4.22 s | 53.5 m/s |
| | 1.17 (9) | 6.30 s | 4.21 s | 53.7 m/s |

At 3000 m a higher target buys about 0.01 s in the corner and costs 1.3 m/s on the exit and **0.07 s on the following straight**. All
seven large losses there (+0.10 to +1.55 s) happened at high factors, six of them in one learn-high event that had learned 1.19. At 1500 m the
higher factor is a real 0.09 s gain. So the overdriving is real, but it is local and starts at a threshold. It is a property of the learn-high
candidate, already rejected: the qualifying base ends at 1.10 to 1.14 at 3000 m, below the point where the cost appears.

**A general mechanism, built and screened, off:** `--optimum-learn-time SEC`. In practice, when the lap after a raise takes more than SEC
longer over the raised section and the next one than the lap before, the raise is undone and the section is held. **Replay screen** on the 22
recorded practices (threshold 0.02 s): it would have held 3000 m in 6 practices, but only one of the over-raised learn-high ones. The raises
come in steps of 1 to 2 %, and each step's cost is inside lap noise; the damage adds up over several steps. For the base, the plausible gain is
about 0.01 s, below what the game can resolve. **Not queued.** A sharper form would compare exit speeds, which reacts more than time does.

### What makes events differ (sd 0.090 s)

Section shares of the between-event variance: **3000 m 56 %, 3250 m 30 %, 3500 m 7 %**. That is the seven large losses (4 % of laps).
**Without them the event sd is 0.049 s**, and the rest is the learned factors at 1500 m (39 %) and 250 m (25 %; 1.02 -> 5.05 s,
1.05 -> 4.96 s). Session and lap order: qualifying sessions 1, 2, 3 average 1:45.89, 1:45.90, 1:45.94; laps 2, 3, 4 1:45.98, 1:45.88, 1:45.88.
**For the tests:** the spread between events is mostly rare 0.3 s losses at 3000 m and differences in what practice learned. A screen that
flags laps with a big loss at 3000 m, and reports event means with and without them, roughly halves the noise without changing the pass rule.
The rule itself stays as it is.

### Opportunity budget, the 1:45.593 gap (about 0.30 s from the base's mean)

Without the overdriven event (162 laps; mean 1:45.89, timed as above):
- **Consistency** (each section's mean against its 10th percentile, at matched entry speed): 3000 m 0.043, 250 m 0.024, 4500 m 0.024,
  2500 m 0.022, 1500 m 0.013, 0 and 1000 m 0.010 each, the rest under 0.01; **sum 0.205 s**. That is an upper bound, partly noise and not
  additive.
- **Plan** (each section's best event mean): sum 0.239 s, reachable only if one plan does it everywhere at once.
- **The 1:45.74 lap** (fastest by this timing, the rear-cap event) gained mainly at 3000 to 3250 m (-0.13 s together), 1250 to 1500 m
  (-0.07) and 250 m (-0.03), all near the variable sections, not one new technique.

**Reading:** no single mechanism holds the 0.30 s. The biggest recoverable items are the 3000 to 3500 m sequence (execution consistency:
corner exit and the straight after it), then the learned plan at 250 and 1500 m (a higher factor is faster there; the learner does not always
reach it). Next: what separates good from bad passes at 3000 m, at matched entry state (brake release, rotation, throttle timing).

### Good and slow passes at 3000 to 3500 m (162 normal passes, entry speed matched)

Time over the two sections: sd 0.060 s. Entry speed (59.3 m/s, sd 0.09) explains nothing. Fastest quarter against slowest:

| | Fast | Slow | corr with time |
|---|---|---|---|
| Exit speed at 3480 m | 61.47 | 60.88 m/s | -0.85 |
| Largest lateral error, and where | 1.44 m at 3109 m | 1.31 m at 3113 m | -0.59, +0.35 |
| Slowest point | 3138.5 m, 24.57 m/s | 3139.5 m, 24.71 m/s | +0.35 |
| Full throttle from | 3144.1 m | 3144.9 m | +0.23 |
| Brake onset | 2991.1 m | 2991.7 m | +0.24 |
| Steering travel | 1.21 | 1.14 | -0.24 |

The fast passes deviate further from the line, 4 m earlier, reach their slowest point 1 m earlier and slightly slower, and go to full throttle
earlier. **The time is in the exit**, not in the corner speed: a slightly earlier, deeper rotation gives an earlier throttle and 0.6 m/s
more down the straight. This is the opposite of "track the reference more closely", and it agrees with the overdriving finding (a higher
corner target loses the exit). Lead for brief items 4 and 6, within a general rule: at the slowest point, rotation and throttle timing
against corner speed, decided live from the car's state (for example a short-horizon choice between holding the line and opening the
exit), not a corner-specific change. Worth about 0.03 to 0.05 s here if the slow passes moved to the fast ones' pattern.

### The 3000 m corner's gear: 3rd costs 0.09 to 0.17 s, and a plan-based filter picks it

Gear at the slowest point (3138 m, 24.6 m/s), the 162 normal passes: **2nd in 120, time over 3000 to 3500 m 11.339 s; 3rd in 42,
11.427 s (+0.088)**. Within the rear-cap events, which used both, 3rd cost **+0.17 s**. In 3rd the engine turns about 3,550 rpm out of
the corner against 4,260 in 2nd; the exit speed falls 0.6 m/s. The gear is decided once per session: the "corner ahead wants N" choice is
the same on every lap. Every learn-high event chose 3rd, as did one rear-cap session and one control event. **This is how the higher
corner targets lost their time** (the overdriving section above): a little more corner speed tipped the gear rule to 3rd.

**Why:** the corner prediction (K36, `corner_gain`) never got to compare 2nd. In the 2nd-gear session it predicted 2nd over 3rd as
+0.196 s; in the 3rd-gear session it compared only 3rd against 4th. The rev check does not explain it (2nd at corner speed + 6 m/s is
about 5,850 rpm, limit 7,400). That leaves the K17 stay filter (`--optimum-gear-stay 1.5`): it reads how long a gear lasts from the plan's
speeds, which rise out of a slow corner faster than the car can accelerate. On a sample plan it says 1.12 s where the car's own engine force
gives 1.85 s; the logs show the car holding 2nd for about 2.8 s there. A small raise in the plan near the corner tips it under 1.5 s.

**Fix, general:** `--optimum-gear-stay-drive` (16a248c). The stay is driven with the gear's engine force at full throttle under the plan
(`drivetrain.drive_stay`, the same model K36 uses); 2 offline checks (97 in total). **Queue 35:** G (qualifying base + the option) against
C, alternating G, C, G, C, from 2026-12-19 afternoon. Screen in the first practice: the "corner ahead wants" choice at 3000 m, and any new
2nd-gear corners elsewhere (K17 originally kept 2nd out of corners where it spun the car).

**Queue 35 so far (laps 2 to 4 of three qualifying sessions per event):**

| Event | Practice | Sessions | Mean | Gear at 3000 m by session |
|---|---|---|---|---|
| G1 | clean | 1:45.87 1:45.83 1:45.89 / 1:45.93 1:45.92 1:45.86 / 1:45.93 1:45.83 1:45.83 | **1:45.88** | 2, 2, 2 |
| C1 | clean | 1:45.95 1:45.99 1:45.82 / 1:45.92 1:45.86 1:45.89 / 1:46.15 1:46.04 1:46.14 | **1:45.97** | 2, 2, **3** |

C1's third session picked 3rd ("gear 3 instead of 4 gains 0.286 s"; 2nd never compared) and ran about 0.2 s a lap slower than its first two.
The mechanism is confirmed live: the plan-based stay filter drops 2nd in some sessions, and the option keeps it. G1's practice also chose 2nd
at the 33 m/s corner at x -463 (the base takes 3rd there) with no visible cost or instability. Pending: G2, C2, then the pass rule.
| G2 | clean | 1:45.95 1:45.96 1:45.93 / 1:45.97 1:45.95 1:45.89 / 1:46.05 1:45.95 1:45.96 | **1:45.96** | 2, 2, 2 |
| C2 | clean | 1:45.89 1:45.91 1:46.04 / 1:46.12 1:45.85 1:45.86 / 1:46.03 1:45.99 1:45.90 | **1:45.95** | 2, 2, 2 |

**After 2+2:** G 1:45.92 against C 1:45.96, **gain 0.046 s = 1.1 SE** (event level). Both G events beat the control mean. Above
the 0.03 s size bar, below 3 SE, above the 1 SE rejection line: by the sequential rule the next 2+2 runs (queue 36, order C, G, C, G).
As expected, the option helps only in sessions where the base would drop 2nd (one control session in six this afternoon, every learn-high
session), worth about 0.2 s a lap there. All 12 sessions clean.

Queue 36 (C, G, C, G), the second 2+2. Both control events produced no qualifying result: C3's practice ended with a track-limits lap on lap 10 (1:49.03), so ev2 skipped its qualifying; C4's practice stopped moving at x -346 z 8 after 9 laps with 14.2 L left (not fuel). G3 1:45.934 and G4 1:45.907, all six sessions clean and in 2nd gear at 3000 m. Over all events: G 1:45.877, 1:45.957, 1:45.934, 1:45.907 (mean 1:45.919); C 1:45.973, 1:45.954 (mean 1:45.964). Gain 0.045 s, about 2.3 SE with two controls; every G event beats the control mean. Still between 1 and 3 SE: queue 37 adds controls (order C, G, C, C). The two lost control practices are noted as a reliability signal of the base, not of the candidate. C4's stall, from its events log: on lap 10 the optimum controller handed back at x -428 z -8 (1.0 m, 10 deg off the line, 31 m/s), the car went off at x -394 z -4 and the stuck-car recovery (reverse, forward, reverse) did not free it at x -346 z 8. This is a base-model off-track plus a failed recovery, not a fuel or storage fault.

## Brief c (2026-12-19 evening): first offline results

**drive_stay review (item 1).** Mass is fixed at 1265 kg: 18 L against 50 L of fuel moves acceleration by about 2 %, which changes the stay by about 0.03 s, far from the 1.5 s line at 3000 m (1.85 against 1.12 s on the sample plan). Lateral demand enters only through the plan's speed cap; the stay starts at the corner's minimum, where the car runs at the plan's speed, so this matters only when the exit is grip-limited, which the cap already models. No shift cost: the filter is still a hold time, not a time benefit. The plan grid is uniform (lon.ds), so step = length / n is correct. Cache: `stays` is filled once with `mins` and never cleared when practice learning rewrites lon.v (line 2609), so during practice the stays use lap 1's plan. Qualifying sessions start with the fixed factors already applied (line 1267), so their stays match their plan, and the queue 35-37 comparisons are unaffected. Not fixed now (the candidate stays unchanged while queue 37 runs).

**Hand-back failures (item 6).** (Added 2026-12-24: "last corner" here and in "The last-corner weave" below means the exit at 2630 to 2690 m of the lap, not the lap's last corner at 4525 m.) Since 17 Dec there were 23 hand-backs (all at sideslip 10 deg, --horizon-beta, with e only 0-2.7 m); 12 were followed by an off-track within 4 s. Every cluster at x -480 to -425, z about 0 (26-31 m/s, the exit of the last corner) ended off the track (6 of 6 events, including C3's lap-10 limits failure 20261219_171450 and C4's stall 20261219_182705). Hand-backs elsewhere (x 53 z 358, x 26 z -11, x 598 z 363) recovered. The optimum log of C4 shows the cause before the hand-back: on the exit the tracker's steering oscillates with growing amplitude, cmd +0.57, -0.56, +0.33 over about 1.5 s, the path error e swinging 0.9, 2.1, -0.4, 1.0 m: a weave under throttle. At the hand-back the tracker was turning the steering back the right way (cmd 0.33 and rising); the base driver's steering took over at 0.11 and the car left the track. So two things combine: a steering oscillation in the tracker at this exit (the controller-model gap of item 5), and a hand-back rule that takes the countersteer away mid-slide. Next: (a) why this exit weaves (yaw rate against command phase, throttle, rear grip); (b) offline, which hand-back rule keeps the countersteer; then a game screen. Failure rates are reported apart from qualifying times, and these events stay in the record.

**The last-corner weave (C4, full_20261219_182705, t 1172.5-1176.5).** In 2nd gear at 26-31 m/s the throttle runs in pulses (0.12, 0.87, 0.10, 1.00, 0.26, 1.00, 0.12) in step with the yaw rate, which swings +0.8, -0.9, +0.9, -1.1 rad/s. Every pulse to full throttle is followed within 0.2-0.3 s by a rear-grip collapse (grip_rr 0.14-0.30, grip_lr 0.11-0.40) and a yaw reversal; the tracker countersteers (steer +0.32 to -0.42), the rear recovers, the throttle law sees grip again and goes back to full. The loop grows: a power-oversteer pendulum, throttle and steering coupled through the rear axle. The throttle decision treats the rear as able to take full drive on the planned exit (item 2: planned against actual capability), and the traction terms release only after the collapse. The candidate's 2nd-gear stay at 3000 m is a different corner, but more 2nd-gear exits means more torque at the rear, so its failure rate must be watched separately. Next, offline: find this pattern (throttle reversals 0.1-1.0 within 0.5 s with |yaw rate| > 0.6) in all logs, count it per location, and check whether its rate differs between G and C events.

**How common the pendulum is (scratch an2/weave.py, weave3.py).** An episode = throttle below 0.3, then above 0.9, then below 0.3 within 0.6 s either side, with |yaw rate| > 0.6 rad/s and the lower rear grip under 0.4. Sessions since 15:00 on 19 Dec hold 0-9 episodes each (median 5). They cluster at two exits: around x 100 z 400 (69) and x 0 z 0 (38); the last-corner exit (x -500 z 0) has only 3, though that is where they end off the track. Qualifying laps 2-4 of queues 35-37 (26 sessions, 78 laps): with no episode 1:45.907 (29 laps), with one 1:45.939 (35), with two 1:45.952 (14). About 0.03 s for each episode, and on average about 0.025 s a lap over the laps without one. This is a consistency loss of the size of the pass bar plus the off-track risk, and it fits item 2: on the exit the throttle goes back to full before the rear has the grip for it. Candidate mechanism (to build once queue 37 is done, without changing the running candidate): limit how fast the throttle rises from its last value while the rear axle's measured grip use is high and the yaw rate is moving away from the plan's, so it climbs back as the rear recovers, rather than stepping to full and releasing after the collapse. Screen it offline on these episodes first, then in game against the current base, reporting failure rate and qualifying time separately.

**Which stage pulses (C4, thr_* columns).** Correction to the place: the weave runs at opt_s 2625-2685 m (x -480 to -400, z about 0), not the last corner. Through it the pedal law asks for full throttle the whole time (thr_law 1.0): the plan's speed rises 28 to 38 m/s while the car makes 26 to 31, so the law is always behind the plan and never eases by itself. The only stage that acts is the K18 ThrottleEase (opt_why 16): it cuts to 0.0-0.2 when the rear axle's grip falls under the band (slip-axle 0.45, band 0.2), then returns at 4 a second, and up to 12 (--optimum-ease-back) with the tail calm, so it reaches full again in about 0.2 s (0.11 at 1174.11, 0.91 at 1174.31, 1.0 at 1174.33). It cuts again 0.3-0.6 s later. A bang-bang loop: the pedal law's target comes from the plan (full), the ease is the only feedback, and it has no memory of the level that broke the rear loose. The candidate (built after queue 37): after an ease cut, the share comes back fast only to the throttle level held when the collapse began, minus a margin, and above that rises slowly; that is how a driver feeds the throttle back in. Measured on the existing episodes before any game run.

**3000-3500 m passes in 2nd gear only (item 3; scratch an2/c3000g2.py, the budget events, 2nd gear at the corner's minimum).** 126 passes; the section pair's sd falls from 0.09 to 0.060 s. No technique variable separates the fast quarter from the slow one after matching entry speed: largest path deviation 1.44 against 1.43 m, steering travel 1.22 against 1.20, full throttle at 3144.2 against 3144.0 m, minimum at 3138.8 against 3139.0 m. Only a slightly higher minimum (24.53 against 24.39 m/s, r -0.27) and a slightly earlier brake (r -0.25) go with a faster pass, and these are small (0.14 m/s). The earlier rotation and line-deviation signal was the gear: 3rd-gear passes both rotate differently and run slower. Item 3 closes here: no separate cornering technique to build at 3000 m; the remaining spread is consistency-sized (0.06 s) with no mechanism found.

**Queue 37 (C, G, C, C).** C5 1:45.926, G5 1:45.824, C6 1:45.877, C7 1:45.947; all sessions clean, all in 2nd gear at 3000 m except C7 session 2 in 3rd (laps 2-4 1:46.06, 1:46.09, 1:46.04, against 1:45.84-1:45.92 in its 2nd-gear sessions). Over all events: G 1:45.877, 1:45.957, 1:45.934, 1:45.907, 1:45.824 (mean 1:45.900); C 1:45.973, 1:45.954, 1:45.926, 1:45.877, 1:45.947 (mean 1:45.935). Gain 0.035 s = 1.25 SE; 4 of 5 G events beat the control mean (G2 does not). Still between 1 and 3 SE: queue 38 (G, C, G, C) continues within the cap. Per session the mechanism is clear: both control sessions that picked 3rd at 3000 m (C1 session 3, C7 session 2) were the slow ones, and with 2nd chosen the control runs as fast as the candidate. The event-level rule stays the test.

`--optimum-ease-hold RATE` (off by default; identical with 0, checked) added for the weave, for a screen after the gear comparison.

**Queue 38 (G, C, G, C) and the decision.** G6 1:45.901, C8 1:45.943, G7 1:46.006, C9 1:45.928; all sessions clean, and all twelve in 2nd gear at 3000 m in both arms. Over seven events a side: G mean 1:45.915, C mean 1:45.935, gain 0.020 s = 0.82 SE, 5 of 7 G events beat the control mean. Under 1 SE: **rejected by the pass rule** (not adopted, the base unchanged). What the record shows: the mechanism is real per session (the two control sessions in 3rd ran 0.1-0.2 s a lap slower), but the control picks 3rd in only 2 of its 21 qualifying sessions, so the event-level gain is about 0.02 s, below the 0.03 s bar. Not reopened without new evidence (for example a track or fuel state where the plan-based filter takes 2nd away more often).

Next: the ease-hold screen (queue 39, C and H = base + --optimum-ease-hold 0.3), failure rate and weave count reported apart from qualifying time.

**Queue 39: --optimum-ease-hold 0.3 (H) against the base (C).** H1 1:46.95, C10 1:45.93, H2 1:46.78, C11 1:45.88 (qualifying laps 2-4); all clean. H is 0.9 s a lap slower, practice too (1:46.6-1:48.6 against 1:46.0-1:46.5): **rejected**. Weave episodes fell (H 2-3 a session, C 3-8), but the ease cuts at almost every exit, and holding the ceiling down after each one starved every exit of throttle. The pendulum is the repeated cut, so `--optimum-ease-repeat SEC` (off by default) lowers the ceiling only on a second cut within SEC of the last; a single cut comes back as before. Queue 40 screens hold 0.3 with repeat 1.0 against the base (one 2+2).

**Queue 40: hold 0.3 with repeat 1.0 (J) against the base.** J1 1:46.53, C12 1:45.94, J2 1:47.62, C13 1:45.93 (laps 2-4); all clean. **Rejected**: 0.6 to 1.7 s a lap slower, practice too. So the ease cuts come in repeated bursts at ordinary exits as well, and any memory that holds the throttle below full after them starves the exits; the cut-and-return is part of how the base driver gets its drive, not only the weave's cause. The ceiling line is closed. What remains of the weave finding: the pendulum costs about 0.03 s an episode and causes the 2625-2685 m off-tracks, and a fix must act on the cause at that exit (the plan's full-throttle target beyond what the car makes), not on the ease's return. Not pursued further now; a narrower check (the plan's speed against the reachable speed at the exit) belongs to the plan-vs-actual audit.

**Practice convergence (item 5).** The practice log's learned factors per lap (C13, events_20261220_083241): the 1500 m section rises 1.06, 1.07, 1.09, 1.10, 1.11, 1.13, 1.14, 1.15, 1.17 and is fixed at 1.17 for qualifying, still rising by about 0.015 a lap; 3000 m rises to 1.12 and flattens on the last laps. Over the 18 base-like events of queues 35-40 the 1500 m factor ends at 1.16-1.17 every time: the learning is not converged, it is stopped by the lap count. Event means against the final factor: 250 m 1.03 / 1.04 / 1.05 give 1:45.974 (2) / 1:45.926 (11) / 1:45.902 (5); 3000 m 1.10 to 1.14 give 1:45.956 to 1:45.901 (in the normal range, higher is faster; the overdriving at 3000 m was at 1.15 and over with learn-high). Candidate (no new code, same learning rules, same learn-high cap): 12 practice laps instead of 10 (fuel: 12 x 3.4 L + the out lap, about 44 of 50 L). Queue 41 (L, C, L, C).

**Queue 41, first pair (L = 12 practice laps).** L1 1:45.948 (practice clean, 12 laps, fuel ample), C14 1:46.037 (all three sessions in 3rd gear at 3000 m: the 3rd-gear loss again, this time over a whole event). Learning per lap in L1: the 1500 m factor goes 1.06 ... 1.17, 1.18 on lap 10, then back to 1.17 on laps 11 and 12; 3000 m 1.13 then 1.12. So with two more laps the learner brackets and steps back: at 1500 m it was within one step of its own limit at lap 10, not far from it. The extra laps added about 0.01 to the final factors, below what the event-level times can resolve. First reading (brief 2026-12-20, item 2A): practice learning at the current rules is close to converged by lap 10; the open question is information and the learner's rule, not duration. Queue continues to its end under its protocol.

**What the base learner optimises (code reading, drive-lap 2715-2780).** With --optimum-grip-plan and --optimum-learn-sustained the factors come from the measured spare front grip and the sustained grip of both axles (LearnedGain), in small steps per lap, cut 3 % after an incident; learn-high 1.20 caps them. Nothing in it measures elapsed time (the --optimum-learn-time check is off in the base). So the learner converges to a grip target, not to the fastest usable factor. Event-level evidence that the two differ: at 250 m and 3000 m the events whose learner stopped higher were faster (above). The more promising redesign is therefore not a longer or faster learner but one whose step is judged by time and stability: bounded, pre-assigned trials per section complex within one lap (raise, hold as control, refine), kept only where the complex and the next one gained, with the grip measures as the safety constraint (SafeOpt's idea, without a GP to start). Design after queue 41.

**Queue 41 result.** L2's practice stopped on lap 11 and C15's practice had a track-limits lap on lap 10. Both failures came at the 2625-2685 m weave (hand-backs at x -485 and x -460, sideslip 10 deg, then off at x -447 / -414), so neither event reached qualifying. Pairs: L1 1:45.948 against C14 1:46.037 (C14 in 3rd gear at 3000 m in all its sessions). One valid pair, confounded by the gear: **inconclusive; 12 laps not adopted** (no measured gain, and two more laps add exposure to the late-practice weave). The learning question is answered well enough: the learner brackets by lap 10.

**The weave now ranks first by frequency.** Practice failures at 2625-2685 m since 19 Dec: C3, C4, L2, C15, all on laps 10-11 (tyres worn, fuel low); 4 of the 22 events of queues 36-41 lost, about 18 %. Each lost event wastes about an hour of game time and biases the comparisons toward events that did not fail. Next: the stability question of brief 2026-12-20 item 5, offline first: separate, from the logged states, the episodes that diverge from the many that recover (yaw rate against sideslip and their rates, steering reversals, rear grip, throttle, track margin).

**Why the weave comes late (scratch an2/weave5.py, 1,782 passes of 2590-2720 m since 17 Dec).** (Added 2026-12-24: these shares mix qualifying with practice, and the window takes in the upshift near 2690 to 2706 m, whose throttle blip counts as a rise. Counted only up to the upshift, in ten-lap runs on 50 L: 0-7 % of laps 1-9 and 60 % of lap 10; with the time learner 2-4 % of laps 1-6, 8-11 % of laps 7-9, 37 % of lap 10. Both runs on 39 L also began on lap 10, so the fuel is not the cause.) By the lap of the session: three or more throttle rises in the passage on 2-6 % of laps 1-5, 9-16 % on laps 6-9, 66 % on lap 10; sideslip over 8 deg on 0-4 % of laps 1-7 and 34 % on lap 10; all 7 failures on laps 7-11. Per lap in three practices: the rear tyres warm from 73 C (lap 1) to 88 C (lap 4) and 90-92 C (laps 9-12); the K18 ease cuts in 13-18 % of the loops there on laps 1-9, then 22-44 % on laps 10-11, while the plan stays at 32.1-32.6 m/s and the car makes 30.2-30.5 (28.7 when it weaves). So the rear's capability at this exit falls late in practice and nothing in the driver adapts: the plan and the pedal law ask for the same exit, and the learner never sees the ease cuts (it lowers a section only after a large path error or a governor lift). That is the adaptive-driving gap.

Candidate `--optimum-learn-ease R` (off by default): from practice lap 5 a section whose ease-cut share exceeds R times its share on laps 2-4 (and 0.25 of the loops) counts as unsettled, so the learner lowers it as after an incident. Queue 42: E (base + R 1.5) against C, 2+2; outcome practice failures and qualifying time, reported apart.

### Queue 42 (2026-12-20): learn-ease 1.5 against the base, 2+2 — the trigger never fired

- Practice: all four 10-lap practices clean (0 limits laps, no stall, no weave ending). No "ease cuts above the early laps" line in either E practice: the late-practice weave did not occur, so the option never acted. Final factors agree to 0.01-0.02 (the 3000 m section 1.12 / 1.11 against 1.10 / 1.12).
- Qualifying event means (laps 2-4 of 3 sessions): E 1:45.951, 1:45.909; C 1:45.988, 1:46.046. Gear at 3000 m: 2nd in all 47 passes.
- Verdict: not attributable. E and C drove the same factors, so the 0.087 s gap (about 2.4 SE) is event-to-event noise between identical drivers. This is a useful calibration: at 2+2 events two equal drivers can differ by almost 0.09 s, which supports keeping the 3 SE rule and the "every event beats the control" check.
- learn-ease stays off by default; it only matters in an event where the rear goes off late in practice (4 of 22 earlier events). Testing it needs either those events or a practice long enough to bring them on (12 laps). Not re-queued now: the weave frequency is too low to test efficiently, and the brief's next item (a sample-efficient learner) comes first.

### Design: time-judged per-complex trial learner (2026-12-20, offline first, not implemented)

Sources: SafeOpt (Berkenkamp et al., arXiv 1602.04450): read at abstract level only. Its ideas are to start from a known-safe set, test only candidates that are safe with high probability, keep the safety constraints apart from the objective, and grow the safe set step by step. Wischnewski et al. ICCVE 2019: **not read** (the IEEE page returned no content); no claim here rests on it.

Why: the base learner converges to a grip target and never measures elapsed time (queue 41: near converged by lap 10). Queue 42 showed identical drivers 0.087 s apart over 2+2 events, so any gain from the learner must come from many small, locally judged trials, not from whole-event comparisons.

Design (SafeOpt reduced to simple bracketing; no GP until the data supports one):
1. Complexes: the 20 plan sections grouped into independent corner complexes. A complex is judged by its own segment time, from braking point to the next straight's speed trap, so that complexes do not interact within a lap.
2. Safe set: the factor the base learner reaches by lap 4 is the known-safe point, with one bracket [lo, hi] per complex, where hi starts at that factor + 0.02 and lo at that factor.
3. Trials: each lap, up to 3 non-adjacent complexes take a pre-assigned trial step (the others hold), on a fixed schedule, so the trials are frequency-weighted and never stacked.
4. Judgment per trial: the segment time against that complex's running mean on held laps, with exit speed as a covariate for the next segment. A trial is a gain only if it beats the mean by 2 SE of the segment noise (measured on laps 2-4).
5. Safety constraint, kept apart from time: path error, sideslip and the K18 ease cut share against the early-lap level. A breach means step back and shrink hi; this tells "no grip" (breach) apart from "no evidence" (no time gain, no breach), where the step is repeated once before the bracket closes.
6. Steps halve near a breach (bracketing); the bracket closes at width 0.01.
7. Event-scoped: everything is thrown away at the end of the event; qualifying takes the bracket midpoint, as fixed factors.

Offline check before any game run: replay queues 35-42 practice logs to measure the segment-time noise per complex. If 2 SE exceeds the expected gain of a 0.02 factor step (from the factor-against-time table above: about 0.02-0.05 s a lap over the whole lap), the learner cannot resolve it in 10 laps and the design stops here.

#### Offline noise check (2026-12-20): the time-judged learner cannot resolve its own trials in 10 laps — design stopped

Segment times in 500 m bins of opt_s, practice laps 5-10 (warm tyres), 18 practices from queues 36-42 (scratch script an2/segnoise.py). Per-bin lap-to-lap SD, median across practices:
- Quiet bins (0-500, 500-1000, 1000-1500, 2000-2500, 3500-4000, 4000-4500 m): 0.005-0.016 s.
- 1500-2000 m: a steady 0.06-0.07 s in every practice (part of it is the factor still rising there, about 0.015 a lap).
- 2500-3000 and 3000-3500 m (the weave and the 3000 m gear choice): 0.03-0.38 s, 1.0 s once.

The expected gain of a 0.02 factor step is 0.02-0.05 s over the whole lap (factor-against-time table above), so about 0.005-0.01 s per complex. Judging one trial at 2 SE with a segment SD of 0.01 s takes about (2 · 0.01 / 0.007)² ≈ 8 laps per trial, on the quietest bins only. A 10-lap practice gives at most one judged step per complex, and none at the complexes that matter (2500-3500 m).

Verdict: practice learning is **information-limited** (brief item 9's question), not duration- or dynamics-limited. Elapsed time is too noisy to steer a small step within one event. The base learner's grip-target route stays. A time-judged learner would need more laps than one event's practice, which conflicts with event-scoped learning, so the design is stopped and not built. The remaining practice-learning lever is better information per lap (a sharper grip or capability signal), not more trials.

### Item 7: practice gear cache staleness (2026-12-20)

Confirmed in the code: `opt_["mins"]` (the plan's speed minima for gear-ahead), `opt_["plan_s"/"plan_v"]` (the plan copy that `planned_stay`, `drive_stay`, `corner_gain` and `change_gain` read) and the `stays` cache are filled once, from the plan on lap 1, and never refilled when the practice learner rewrites `lon.v` at each lap end. In practice, gear decisions on laps 2-10 therefore see a plan with factors near 1.0 rather than the learned 1.01-1.17 (1500 m: 17 % faster). Qualifying sessions start with fixed factors, so they were never affected; the error is confined to practice, and only matters through what practice learns.

Fix: `--optimum-gear-cache-refresh` (off by default) clears `mins` after each factor update, so all of them are refilled from the new plan. Queue 43: R (base + refresh) against C, 2+2; outcome practice failures, learned factors and qualifying time, reported apart.

### Item 4: curvature-transition audit (2026-12-20, offline)

The planned lateral jerk d(ay)/dt = 2·v·ax·κ + v³·dκ/ds along optimum_path_l66 with v_lam, against the measured jerk (d(v·yaw rate)/dt, 0.2 s smoothing, 95th percentile), from a queue-42 qualifying session, laps 2-4, in 100 m bins (scratch script an2/jerk.py):
- The plan's peak is 30 m/s³ or less everywhere (highest 29-30 at 500, 1100 and 4500 m). The measured 95th percentile is higher in every bin, typically 2-5 times the plan's peak.
- The largest excess is at 2100 m (plan 5.5, car 67), 2500 m (7, 69: the run-in to the 2625 m weave), 3700-4000 m (10-15, 50-56) and 4500 m (29, 87).

Reading: no section of the planned line asks for a curvature transition the car cannot make; the line is dynamically achievable in the lateral-jerk sense. The car's extra jerk is made by the controller's corrections and kerbs, not asked for by the plan, so smoothing the line would not help (as the brief warned). This points the 2500-2700 m problem at the closed loop (steering and throttle corrections), which is item 5, not at the trajectory. No CasADi corner optimisation is needed on this evidence.

### Item 5, first step: sideslip phase-plane detector, offline shadow test (2026-12-20)

A detector that fires when |β| > β0 and β is still growing (β·dβ/dt > 0, |dβ/dt| > r0), judged against excursions past |β| = 8° within the next 2 s. Data: the 11 sessions since 12-18 with a hand-back, plus 4 clean control sessions; sideslip from the driver's own formula atan2(−vx, −vz) on the local velocity, 5-sample smoothing (scratch script an2/phase.py).

| β0, r0 | hits | false alarms | missed | median lead |
|---|---|---|---|---|
| 3°, 10°/s | 36 | 1179 | 0 | 0.37 s |
| 4°, 15°/s | 30 | 394 | 7 | 0.12 s |
| 5°, 20°/s | 21 | 63 | 18 | 0.07 s |
| 6°, 30°/s | 12 | 1 | 31 | 0.06 s |

Verdict: a sideslip phase-plane boundary gives no usable warning. At a false-alarm rate a driver could live with, the lead time (0.06-0.07 s) is shorter than the steering actuator lag (τ = 0.11 s); a 0.37 s lead costs over a thousand false alarms. The weave grows too fast in β to be caught in β. This agrees with the mechanism found earlier (the throttle ease cuts to 0.1 and returns in 0.2 s, and the yaw rate swings ±0.9 rad/s): the precursor sits in the throttle-yaw coupling, before sideslip builds. The next detector to test in shadow mode is the throttle-rise episode itself (a K18 cut followed by a full return inside 0.3 s while |yaw rate| > 0.5 rad/s), whose frequency per lap is already known (2-16 % of passes on laps 1-9, 66 % on lap 10). Not wired into the driver.

Throttle-rise precursor, same data (scratch script an2/phase2.py): fire when the throttle position returns above 0.9 within 0.3 s of being under a threshold, with |yaw rate| over a limit. It warns earlier (median lead 0.25-0.52 s) but catches only 10-11 of the 34-39 excursions past 8°, with 98-496 false alarms. Neither detector separates the dangerous episodes from the ordinary ones: most throttle returns at yaw are harmless. Conclusion for item 5: there is no cheap, reliable early signal to arm a coupled recovery on, so a reference-governor recovery cannot be armed selectively from these signals. The weave stays a known, low-frequency loss (4 of 22 events, all in late practice), and item 5 is parked with this evidence.

## Brief 2026-12-20 b (user, after 4f6a011): beyond the plateau

Closed in their current form: longer practice, naive time-judged learning, throttle ceilings, the 3000 m rotation, sideslip and throttle-rise predictors, curvature smoothing, global steering preview. The primary objective stays the qualifying gap of about 0.34 s. Order of work: finish queue 43; screen variance reduction (CUPED-style, pre-treatment covariates only, held-out events, A/A checks); audit control authority (marginal steering, brake and throttle effect, separate from available grip); short-horizon response models x' = A·x + B·u, judged on predicting changes; a bumpless, state-aware hand-back as a reliability item; redo the jerk audit with the normal acceleration v·(yaw rate + sideslip rate); a systematic-loss budget shared by all laps (dt ≈ −∫dv/v² ds, frequency × gain). Every candidate needs a hypothesis, an intermediate effect, an activation frequency, an aggregate estimate, a falsification test and abandon criteria, with activation checked before long game runs (the queue 42 lesson).

### Item 6 (brief b): jerk audit redone with the true normal acceleration (2026-12-20)

The earlier audit used d(v·yaw rate)/dt, which is not the acceleration normal to the motion while the car carries sideslip. Redone with the measured local acceleration projected normal to the local velocity, a_n = (ax·vz − az·vx)/|v|, 0.2 s smoothing, in three queue-42 qualifying sessions, laps 2-4 (scratch script an2/jerk2.py):
- a_n follows the plan's v²κ closely (correlation 0.965; v·yaw rate gave 0.937, so the old proxy carried about twice the unexplained variance).
- Against the requirement at the car's own speed, v²·κ(path) at the car's position, the per-100 m mean shortfall or excess is within ±1.4 m/s² everywhere except 700 m (+2.1) and 1200 m (+2.3), and its sign is mixed. That is the car's line differing a little from the path, not a corner where it cannot make the curvature asked of it.
- The peak jerk the car makes is still above the plan's in most bins, but it is now 1.0-2.5 times the plan's rather than 2-5 times; the largest excesses remain at 2500 m (7 against 46), 3700 m (10 against 39) and 4500 m (29 against 68), where the controller corrects and kerbs are struck.

Verdict, unchanged but now on a sound measure: there is no specific unmet dynamic requirement in the planned line. Curvature smoothing and CasADi stay closed. The 2500 m excess belongs to the closed loop (the weave run-in), which is where the hand-back work (item 5 of brief b) applies.

### Item 2 (brief b): variance reduction screen, CUPED-style (2026-12-20, offline) — closed

Per 500 m segment, a linear expected-time model fitted on the even-numbered sessions (12-18 to 12-20) and tested on the odd ones, held out. It uses covariates taken at the segment's entry only, before any trial input could act: entry speed, entry gear, rear tyre temperature, |yaw rate|, |sideslip| and lap number (fuel and tyre state). The worst 2 % of times are trimmed from both halves. The measure is the within-session SD, which is what a trial inside one event would see (scratch script an2/cuped.py).

Warm laps only (lap 4 on, 77 sessions):

| segment | raw SD | adjusted SD | ratio |
|---|---|---|---|
| 0-500 | 0.027 | 0.018 | 0.68 |
| 500-1000 | 0.008 | 0.011 | 1.38 |
| 1000-1500 | 0.020 | 0.013 | 0.67 |
| 1500-2000 | 0.075 | 0.013 | 0.17 |
| 2000-2500 | 0.012 | 0.014 | 1.09 |
| 2500-3000 | 0.096 | 0.092 | 0.95 |
| 3000-3500 | 0.111 | 0.050 | 0.45 |
| 3500-4000 | 0.010 | (one outlier dominates) | – |
| 4000-4500 | 0.015 | 0.017 | 1.18 |

Reading:
- The two large reductions remove structure already known: 1500-2000 m is the learning trend (lap number), and 3000-3500 m is the entry gear. Neither is noise a trial could exploit; at 3000 m the gear is itself a decision the trials would change.
- In the quiet segments the adjustment gains nothing on held-out data (ratios 0.67-1.38). The residual is execution noise of about 0.011-0.018 s, which by the earlier arithmetic needs about (2·0.013/0.007)² ≈ 14 laps per judged 0.02 factor step: worse, not better, than the favourable 8-lap figure.
- The segments that matter (2500-3000 m) are dominated by rare large events (the weave), which no entry-state covariate predicts. This agrees with the precursor result.

Verdict: entry-state adjustment does not materially improve sensitivity. The variance-reduction branch is closed; practice learning stays information-limited at the level of elapsed time. Brief b's next step is the control-authority audit (item 3).

### Item 3 (brief b): control-authority audit, part 1 — steering (2026-12-20, offline)

Nine queue-42/43 qualifying sessions, laps 2-4. The normal acceleration is a_n = (ax·vz − az·vx)/|v| on the local frame; the steering is the measured position (pos_steer); 5-sample smoothing (scratch script an2/authority.py and inline fits).
- Raw a_n against steer looks saturated in slow corners (25-40 m/s: 14.0 m/s² at 0.15, 0.19 and 0.24 steer). That is a speed and curvature mix: the high-lock samples are at lower speed and tighter curvature. Normalised, steer = 14.25·κ − 0.0004·a_n (fit on a_n < 9 m/s²); the excess over this kinematic need stays within ±0.01 (median) up to a_n = 16 m/s², and over 30 % excess occurs in 9 % of the samples with a_n > 12 m/s² (mostly 500, 1000 and 2000 m).
- So the car steers with no understeer build-up right to its peak lateral levels. Front steering authority is not exhausted in the ordinary corners, and "more steering, no more force" is not a common state. Brief b item 3C (trading steering for longitudinal demand when the front is used up) has no common case to act on.
- The peak combined acceleration is 19-21 m/s² (p99) in every speed band, against the plan's lat_max of 22.5. The car is driven at its speed plan, or below it on the fast stretches (power-limited); the spare front grip at the combined-acceleration peaks reads about 0.45, the learner's grip target, and the rear has more.

Reading: the binding limit in the corners is the learner's grip target, not the controller's ability to turn steering into force. Whether the spare grip at the target is genuinely usable is the learner's open question (the 3 % "bad" cuts on path error decide it now). The audit does not separate (1) the tyre's physical capability from (2) the part already used well enough to claim unused grip: the grip column is the game's spare-grip reading, not a measured force. Part 2, longitudinal authority (does more throttle on exits give useful acceleration or cost rear lateral capability), is next.

### Item 3 part 2 and item 7: throttle authority and a systematic loss shared by all laps (2026-12-20, offline)

Same nine sessions. On exits (no brake, 20-45 m/s, gear 3 or lower), the throttle buys useful longitudinal acceleration at every lateral level: at a_n 12-16 m/s², duty 0.8-0.95 gives +4.2 m/s² and full throttle +5.7 m/s², and the rear's spare grip stays about 0.90. Throttle authority is not exhausted on average either.

**Systematic loss.** For 11.3 s a lap the car corners (a_n > 8 m/s²) off the brake at partial throttle (pos_duty < 0.8), and for 8.4 s of that it is more than 0.5 m/s below its own speed plan. So in those samples the plan is not what holds the car back. Which throttle stage takes the pedal down (columns thr_law → thr_unwind (K9 cap) → thr_grade (governor and grade) → thr_ease (K18); thr_traction is K43's allowance, 0 when off, not a ceiling):

| stage that cuts | s a lap | where (250 m bins) |
|---|---|---|
| K9 unwind cap | 4.55 | 2000, 1250, 3750, 1000 |
| K18 ease | 1.80 | 2500, 4500, 3750, 2000 |
| pedal law itself partial | 1.36 | 3750, 500, 2500, 1250 |
| governor / grade | 0.25 | 500, 4500 |

This is the frequency-times-gain kind of mechanism the brief asked for: it acts in at least four corner complexes on every lap, the fastest included. Upper-bound size, by dt ≈ Σ dt·Δv/v: 4.55 s × (2.2 m/s / 33 m/s) ≈ 0.3 s a lap if the whole speed shortfall were recovered. That is an opportunity estimate, not an achievable gain.

**State when K9 binds** (2169 samples at a_n 8-16, 25-45 m/s), against comparable full-throttle cornering (6991 samples):
- Loaded-rear spare grip 0.70 against 0.66; a_n 14.5 against 11.2 m/s²; speed 2.2 against 1.9 m/s under the plan.
- Sideslip 2.6° and still growing (+0.31° over the next 0.5 s at the median, +2.8° at p95), against shrinking (−0.77°) at full throttle.
- Steering +0.048 above the kinematic need (14.25·κ), about 28 % more lock (|steer| 0.22), and the body rotates faster than the velocity turns (+0.041 rad/s). At full throttle the steering is −0.039 under the need and the rotation is −0.018 rad/s.

Reading (inference, not yet a fact): K9 binds where the car is carrying more lock than the path needs and the body is over-rotating, so the cap is reacting to a real growing sideslip, not to a shortage of rear grip. Earlier K9 releases (K25 in the base; K37, K43 and K47 rejected in plan 12) all raised the throttle into that state, which is why they failed. This is the first measurement that puts the cause upstream, in the steering: the extra lock creates the rotation that the cap then has to hold. A steering-side change (less lock where the car already over-rotates, so the cap can lift) is a coordination change, not another throttle ceiling.

Open, before any implementation:
1. Is the extra lock feedforward (the path's curvature at the tracker's preview) or feedback (path-error correction)? The logged opt_ff and opt_fb are in tracker units with their own sign, not decoded here.
2. Falsification test: if the extra lock is feedback correcting an outward error, the lateral error at those moments is outward and grows before the lock rises. If it is feedforward, the path's own curvature ahead is higher than the car's present path rate. If neither holds, the hypothesis is dropped.
3. Activation estimate: K9 binds in at least four complexes on every lap (4.55 s), so a steering-side candidate would activate often enough for the standard 2+2 protocol. Abandon if the state cannot be reproduced in a controlled test, or if less lock raises the path error beyond the hand-back limit.

**Falsification test 2 (same day).** Joined with the tracker's own log (optimum_*.csv: cmd, e, dpsi, ff, fb), signs taken along the tracker's command direction:

| state | \|cmd\| | ff | fb (p25 … p75) | e | e change over 0.3 s |
|---|---|---|---|---|---|
| K9 binds | 0.373 | +0.030 | +0.004 (−0.001 … +0.012) | +0.29 m | −0.29 m |
| full throttle | 0.120 | +0.016 | −0.004 (−0.017 … +0.003) | +0.29 m | −0.13 m |

The feedback is small in both states and the lateral error is shrinking, not growing, so "feedback correcting an outward error" is **falsified**. The extra lock is feedforward: where K9 binds, the path's own curvature at the tracker's preview is about twice that of the full-throttle states, while the car's velocity turns less than that (the kinematic excess of +0.048). The car is in the tight parts of the corners (1000, 1250, 2000 and 3750 m), steering for the path's curvature, rotating its body towards it, and its velocity lagging, which is sideslip growth at a_n of only about 14.5 m/s², well under the 19-21 m/s² it reaches elsewhere.

Reading, still an inference: in these tight sections the tracker's feedforward (path curvature × `--optimum-ff 1.9`) asks for more yaw than the car can turn into path curvature at that speed. The body rotates, K9 holds the throttle, and the car runs 2 m/s under its plan. Two candidate explanations remain, each with its own check:
1. The ff gain of 1.9 (set in plan H against a tracker that steered 25 % short on turn-in) overdrives the tight, slow sections, where the needed lock is large. Check: the kinematic excess against ff gain would be section-dependent, largest where κ is largest; a replay of cmd with ff scaled to 1.6 in the tight sections only would show it. A live change would be a curvature-dependent ff, measured from the car's own steer-per-curvature (14.25), not a corner list.
2. The path is tighter than the car's line in those sections (the car follows a wider arc and the feedforward keeps asking for the tighter one). Check: the car's driven radius against the path's radius through the same samples.
Whichever holds, the change sits in steering-throttle coordination, which brief b ranks first. Not implemented yet: the two checks come first (next session), and the activation is known (4.55 s a lap).

**Check 2 and a speed-matched steering test (same day).**
- Path against driven curvature where K9 binds: 0.0124 against 0.0112 (ratio 0.97; 1000 m 0.88, 2000 m 1.00, 3750 m 0.98). The car follows the path; explanation 2 (a wider driven line) is dropped.
- Steer per unit driven curvature: 18.5 where K9 binds against 10.8 at full throttle. The front needs 70 % more lock for the same curvature, so its slip angle is far larger there.
- Speed-matched a_n against measured steer (last 30 sessions, laps 2+, off the brake): the response flattens from about 0.13-0.15 steer. At 28-31 m/s: 12.3 m/s² (median) at 0.12-0.15, 13.7 at 0.15-0.18, 13.6 at 0.18-0.21, 12.6 at 0.21-0.25, then 14.7-15.6 at 0.25-0.40. At 34-37 m/s: 16.0 at 0.12-0.15, then 15.4, 14.7, 15.5. About half of the 28-31 m/s cornering samples sit past 0.18.

Reading: in the slow, tight sections the front tyres are driven past the steer level where more lock still adds lateral acceleration, which is exactly the "steering demand rises but useful force does not" state of brief b item 3B. The extra slip makes the body rotate (the sideslip growth), K9 then caps the throttle, and the car runs about 2 m/s under its plan. The average audit (part 1) missed it because the fast corners dominate the sample and stay linear.

Candidate (design only, not implemented; no game run while queue 43 runs):
- **Mechanism.** A live front-authority limit in the tracker. Each event, the controller estimates from its own samples (speed band × steer bin, event-scoped) the steer beyond which a_n stops rising. It then holds the commanded lock within a small margin of that point, while path error stays inside a bound. The peak is measured, not a constant or a corner list; it moves with tyre wear and temperature. This is the slip-angle idea of Laurense and Gerdes (papers not yet read) in a measured, model-free form.
- **Intermediate effect.** In K9-bound states: lock down from about 0.22, sideslip growth near zero, the K9 cap lifting, speed closer to plan.
- **Activation.** The K9-bound state lasts 4.55 s a lap in at least four complexes, so it activates on every lap.
- **Aggregate estimate.** At most about 0.3 s a lap (upper bound, above). A realistic share is unknown.
- **Falsification and abandon.** A replay first: in the logs, look for moments where the lock happened to be lower in the same speed band and section, and check whether sideslip grew less and K9 lifted. Abandon if not. In the game: abandon if the path error grows beyond the hand-back limit, or if new track-limit failures appear in the tight sections.
- **History.** Plans 10-13 have no front-slip steering limit for optimum. The follower-era `--fgrip-steer` scaled steering by a grip reading, not by a measured response peak, and is not the same mechanism.

### Queue 43 result (2026-12-20): gear-cache refresh rejected

Qualifying event means (laps 2-4, 3 sessions): R 1:46.079, 1:45.898 (mean 1:45.989); C 1:46.042, 1:45.937 (mean 1:45.990). The gain is 0.001 s, under 1 SE, so R is rejected under the sequential rule. All four practices were clean (0 limits laps, no stall, no weave ending), and the learned factors matched C to 0.01-0.02. The refresh is a correctness fix with no measurable effect: the gear decisions it corrects in practice do not change what practice learns. The option stays in the code, off by default.

**Replay check for the front-authority candidate (same evening): not supported by passive data.** The last 40 sessions, off the brake, 27-38 m/s, a_n over 10 m/s². In each 250 m section, samples with low lock (0.12-0.18) are compared against high lock (0.21-0.40):
- With lower lock the sideslip shrinks over the next 0.5 s in 4 of the 5 sections (−0.5° to −1.7°, against −0.0° to +0.9° with high lock). This agrees with the hypothesis.
- But the K9 cap is not consistently higher with low lock: 1000 m 1.00 against 0.46, while 2000 m gives 0.35 against 0.55 and 3750 m 0.38 against 0.42. The speed gain over 0.5 s is no better with low lock at 2000 m (+0.30 against +0.35) or 3750 m (+0.37 against +0.90). With high lock the cap is back at 1.00 within 0.5 s everywhere.
- a_n is the same in both groups (13.6-16.1 m/s²).

The passive comparison is confounded by corner phase: high lock is the apex and low lock is the entry or the exit, and K9 releases after the apex by design. The falsification test asked for "lower lock in the same situation releases K9 and gains speed", and it fails at 2000 and 3750 m. So the candidate is **not promoted** on passive evidence. It can only be decided with an experiment that assigns the lock independently of the phase. That is brief b item 4B: a bounded, human-rate steering perturbation (for example −0.02 to −0.04 of lock for 0.3 s, randomised on and off, at the apex of the slow sections), logged apart from the controller's response, judged on sideslip growth, the K9 cap and the speed 0.5-1.0 s later. This is the next piece of work. It needs a small perturbation hook in the driver (next session; it is a system-identification run, not a lap-time trial).

**Front-authority candidate closed by prior evidence (same evening).** Plan H already ran the action this candidate proposes. H.113 (`--optimum-lock-grip 0.55`, no more lock once the front grip falls under 0.55) was +0.25 s with an off-track in a slow corner. H.114 (0.43, deep saturation only) was +0.11 s, and the lock limit was closed: "holding the lock below the needed steering costs line" (docs/current-mission.md, H.113-H.114). The signal here would differ (a measured response peak instead of the grip reading), but the action is the same, and the brief excludes reviving a rejected steering approach under another name without a different mechanism. The perturbation experiment is not built.

What stays from the audit is a diagnosis, not a lever. In the slow, tight sections the car is at a genuine combined limit at about 14-16 m/s² (low speed, little downforce): the front is past its response peak, the rear rotates, and K9 holds it. So the 2 m/s shortfall to the plan there is the plan asking for more than the car has (brief b 7C: "the planner requests an incompatible state"), not unused grip. The opportunity of up to 0.3 s a lap estimated above is therefore mostly **not available** to the controller. One planner-side consequence is checkable offline at no risk: the plan's constant lat_max of 22.5 m/s² overstates the low-speed capability (measured p99 18.7 m/s² at 20-35 m/s, 20.7 at 35-50). A plan that asks for less speed there would change only what the pedal law requests in states where K9 already caps it, which predicts little lap-time change. That makes it low priority and is recorded as such.

### Item 5 (brief b): bumpless hand-back (2026-12-20)

Measured at the 23 hand-backs since 12-18 (events against the full log): 18 came while the tracker was countersteering. The steering command jumped by a median of 0.34 (p75 0.51, max 0.58) within two samples, and in 10 of the 18 the incoming driver's command reversed the countersteer's sign. 12 of the 23 were followed by an off-track within 4 s. (Added 2026-12-24: over December 17 to 24, provoked slides left out, 55 of 211: 40 of the 52 at 2400 to 2950 m, 15 of the 159 elsewhere.) This is a controller-transition defect: the incoming driver takes the correction away in mid-slide.

`--optimum-handback-blend SEC` (off by default): for SEC seconds after a hand-back, the steering moves linearly from the command the tracker last applied to the incoming driver's. While the sideslip is over 6°, an opposite-sign incoming command may fade the countersteer to zero but may not reverse it. The independent fallback (the base driver and its recovery stages) keeps control otherwise.

- Hypothesis: the off-tracks after a hand-back are partly caused by the steering discontinuity. (Added 2026-12-24, from the 211 hand-backs of December 17 to 24: still open. At 2400 to 2950 m and under 30 m/s the car left the track after 10 of 13 with the countersteer reversed and after 3 of 7 with it kept; over 35 m/s after 2 of 2 and 16 of 19. Do not pool the speeds: 12 of 15 against 21 of 28 looks like no difference.)
- Intermediate effect: no sign reversal and no jump over about 0.1 at the transition; sideslip falling within 1 s.
- Activation: natural hand-backs are rare (23 in three days), so the test provokes them. `gtr2-explore.py --kind power --stretch 2590 2700` forces power at levels 0.5-1.0 over 5 flying laps in the weave's stretch; this is a reliability experiment, not a lap-time trial.
- Report: off-tracks per provoked pass, hand-backs, recovery time, and the speed 2 s later.
- Abandon: if off-tracks per provoked pass are not lower, or if the held correction makes the car spin the other way (a slide reversing within 1 s).

Queue HB1: B (base + blend 0.5 s) against C, two pairs, alternating.

**Queue HB1 result (2026-12-20 19:44-20:16): uninformative, the blend is not adopted.** Each session ended after 2 provoked passes:
- Lap 1, level 0.50: all four sessions recovered (peak sideslip 15.6-16.3°).
- Lap 2, level 0.65: in B1, B2 and C2 the sideslip reached 18° and the pedals were handed back. The car spun (sideslip 20-22° within 0.6 s) and left the track at 4-7 m/s, two off-track records each, at almost the same point. C1 stopped provoking after an impact on lap 1.
- At the hand-back on lap 2, the blend did act in B: the steering moved smoothly (+0.14 → +0.03 → +0.09 → 0). In C2 the command jumped from +0.08 to +0.44. The outcome was the same: the forced power drives the slide past recovery whatever the steering does in the first 0.5 s.

So the power provocation tests a different failure from the natural one. In natural hand-backs the tracker held a large countersteer (−0.45 to −0.52) that the incoming driver reversed. Here the countersteer at hand-back is small (+0.12 to +0.18) and the throttle keeps the slide going. The test cannot separate the arms: it shows neither a benefit nor a harm. To test the blend, the experiment must produce the natural state: a slide that the tracker is already catching with a large countersteer at the 10° hand-back, with the pedals back under the driver's control. A pulse of power (for example 0.3 s at 0.65, then the driver's own pedals) rather than holding power across the whole stretch would come closer. That needs a pulse option in provoke.py; noted as the next step, not built tonight. `--optimum-handback-blend` stays in the code, off.

## Brief 2026-12-20 c (user, after 437a67e): beyond the controller tuning plateau

The question is no longer whether more grip exists, but whether a different sequence of vehicle states lets the existing grip make more forward progress. Order of work:
1. Longitudinal control of lateral path tracking (Laurense and Gerdes 2018), as a shadow-mode speed correction compared against the present longitudinal controller. Stop if the two are equivalent.
2. An empirical g-g-v envelope (braking and drive kept separate), and a finite-difference lap-time sensitivity per constraint from the planner.
3. A downstream terminal-state value.
4. A learner signal that predicts what a factor change will do.
5. HB2 redesigned around the natural hand-back state.

Every candidate records its hypothesis, its difference from rejected work, its intermediate effect, its activation, its aggregate estimate, its falsification test and its result.

### Brief c item 1: Laurense and Gerdes speed control, read and run in shadow mode (2026-12-20)

**Read** (full PDF, AVEC 2018; extracted with gtr2-pdf-text.py, kept out of the repo):
- With the front axle saturated, steering loses control of the path-tracking states, and the error dynamics become "ballistic".
- Speed is used as the input instead. The error is taken at the centre of percussion, e_cop = e + x_cop·sin Δψ, and path dynamics with ωn = 1 rad/s and ζ = 0.4 are imposed through a speed correction ΔUx, added to the precomputed speed profile. The commands are filtered with kf = 1.5 rad/s and ku = 2.5 rad/s, and the force command is Fx = m·ku·(Ux_P + ΔUx_f − Ux) + m·(dUx_P/dt + dΔUx_f/dt) + Fd.
- The car speeds up when it is inside the line and slows down when it is outside.
- Steering is a slip-angle feedforward from the profile's lateral force. The steering feedback is ramped out in the turns above 70 % of the maximum lateral acceleration, at no more than 45°/s at the hand wheel.
- The authors' assumption: a limit-understeering car, front saturating before the rear.

**Shadow mode on the logs** (nine queue 42/43 qualifying sessions; x_cop 1.3 m assumed). The linearised law is ΔUx ≈ −(ωn²·e_cop + 2ζωn·de_cop/dt)/(2·U·κ), clipped to ±5 m/s, with the sign set so that positive e_cop means the car is outside the line:

| state | n | e_cop | de_cop/dt | ΔUx asked (p25 / p50 / p75) | actual v − plan | share asking to speed up |
|---|---|---|---|---|---|---|
| K9 binds | 2169 | +0.26 m | −1.05 m/s | +0.16 / +1.06 / +1.65 | −2.16 | 0.71 |
| full-throttle cornering | 6657 | +0.30 | −0.46 | −1.01 / +0.16 / +1.39 | −1.97 | 0.47 |

Where K9 binds, the car is slightly outside the line but converging fast. The speed law would ask for about +1 m/s (71 % of samples ask for more speed), while the present controller holds it 2.2 m/s under the plan. The two are **materially different, in opposite directions**: K9 reacts to the body's rotation, the speed law to the path's error dynamics, which say the car is already coming back to its line.

Risk check, from passive data with phase confounding acknowledged (40 sessions; converging states where the law asks for more than 0.6 throttle and the speed law for more than +0.5 m/s, n = 49,933). Sorted by the throttle the car actually had:
- duty 0.4-0.7: sideslip change over 0.5 s p90 +0.86°, e_cop 0.5 s later p90 +0.86 m, speed gain over 1 s +2.9 m/s.
- duty 0.95-1.0: sideslip change p90 +0.26°, e_cop 0.5 s later p90 +0.74 m, speed gain +5.1 m/s.

Full throttle in these states does not show more sideslip growth than partial throttle. It does let the car cross back outside the line by about 0.15-0.24 m (median).

**Candidate C1, path-dynamics drive allowance (design; not built while HB2 runs).**
- Mechanism: while the tracker steers, the error at the centre of percussion is converging and the speed law asks for more speed, the throttle may rise toward the law's request by the speed law's ΔUx (through the same ku force law), above the K9 cap. It stops as soon as e_cop stops converging or turns outward. Outside that state, K9 is unchanged.
- Difference from rejected work: K25, K37, K43 and K47 raised the throttle from grip or traction readings. C1 is gated by the path-tracking error dynamics, the quantity that decides whether the car will hold its line. It is not a global K9 relaxation, a steering limit, a gain change or a preview change.
- Predicted intermediate effect: less time under K9 (from 4.55 s a lap), higher speed on the K9-bound exits, e_cop overshoot under 1 m, and no rise in hand-backs.
- Activation: about 71 % of the 4.55 s a lap, in at least four complexes.
- Aggregate: at most about 0.3 s a lap (upper bound). The share of the 2.2 m/s shortfall the car can take without the rotation growing is unknown.
- Falsification and abandon: in the game, abandon if hand-backs or off-tracks rise in the K9 sections, or if K9 time does not fall. Judge lap time only by the standard 2+2 protocol.

**Queue HB2 result (2026-12-20 20:17-21:05, pedals released at 7° sideslip).** 4 sessions and 10 hand-backs after provocation (B 6, C 4). Provoking stopped early in three sessions after a single impact at x −3 / x 15, the known geometry seam. 0 off-tracks in either arm.
- Intermediate effect confirmed: across the transition, the largest steering-command step was 0.01-0.04 with the blend, against 0.35-0.38 without.
- State not matched: the command at hand-back was +0.01 to +0.21, a small countersteer, against −0.45 to −0.52 in the natural events. So, as the brief warns, these hand-backs are **unmatched provocations**. They are not evidence for or against the blend's effect on recovery; recovery (sideslip at +1.5 s, speed at +2 s) was alike in both arms.
- One B pass at level 1.0 reached 35° of sideslip without leaving the track.

Matched provocations: 0 of 10. Releasing the throttle at 7° lets the tracker catch the slide early with little lock, which is again not the natural state. The natural hand-backs come late in practice on warm, worn rear tyres, the 2625 m weave. Reproducing them would need that tyre state (laps 10-12), not a stronger disturbance. HB testing is paused; the blend stays off, and brief c ranks pace candidate C1 above it.

### Queue 44: C1 path-drive allowance (2026-12-20): rejected

Order P, C, P, C (`--optimum-path-drive 1.0` vs base), 10 practice laps at 50 L, then qualifying only after 10 clean practice laps.

- Activation: confirmed, 1646 and 1684 loops in the two P practices.
- P practices: laps 2-10 at about 1:47.1 (107.04-107.43 s on the clean laps), with 1 and 2 off-tracks and 6 and 7 hand-backs. Both sequences were void, so neither P event reached qualifying.
- C practices: 1:46.1-1:46.9 (about 0.6 s a lap faster); first event 0 off-tracks and 0 hand-backs, qualifying laps 2-4 at 1:45.84-1:46.06. The second C practice stopped at 3 off-tracks on lap 10 (the late-practice warm-tyre failure seen before), so this is not a C1-only effect, but P was slower on every comparable lap.
- Falsification test (plan above: abandon if hand-backs or off-tracks rise, or K9 time does not buy lap time): failed on lap time and on hand-backs. Extra throttle in the K9 states, even while path error is converging, costs time. The car runs 2.2 m/s under plan there because the speed it can carry is limited, not because K9 is too cautious. The Laurense speed law assumes a limit-understeering car; this car over-rotates in those states (see the systematic-loss findings).
- Decision: C1 rejected, flag stays off. Brief c item 1 is closed: the longitudinal-feedback idea gives no gain over K9 on this car.

## Brief 2026-12-21: overnight research program (baseline 4d8c6c6)

The user's brief, folded in. Order of work:

1. **Dual role of the speed plan.** The plan is `v = f(s)·v0(s)`, so its implied acceleration is `f²·a0 + f·v0²·df/ds` and its lateral demand scales with `f²`. Audit this on the current qualifying base: impossible drive, braking or lateral demand, and demand created at factor transitions, relative to K9/K18 and to what the pedals actually did. Then run a shadow comparison of a feasible reference plus a separate acceleration feedforward, judged by the pedal commands the law would give. This is not `--optimum-grip-feasible` again (K.1 cost 0.50 s). Reference: FBGA (Piazza et al. 2025). Exit if the audit finds no actionable problem.
2. **Yaw-moment capability.** An empirical diagram of lateral acceleration against yaw acceleration, split by phase. The rotational budget is `ṙ_ref ≈ a_t·κ + v²·dκ/ds`: can drive, lateral and yaw demand be met at the same time? Look at combinations of incoming state, not at lock or throttle on their own.
3. **Three envelopes** (observed, physical, reachable), not a repeat of L's env-plan, then lap-time sensitivity per constraint.
4. **Multi-model robust trajectories** (Aggarwal & Gerdes 2025), only if 1-3 justify a change of line.
5. **State-compatible opportunity graph** (LMPC sampled set): a shortest chain over compatible segment transitions, compared with the best whole laps and with independently selected best segments.
6. **C1 causal audit** from the queue 44 intervention data.
7. HB: paused; shadow logging only.

Each candidate records: the loss, the mechanism, how it differs from earlier work, the intermediate effect, its frequency, its expected size, and the falsification test.

### Brief 2026-12-21 item 1: speed-plan feasibility audit (closed, no actionable defect)

Data: the 3 base qualifying sessions of queue 44 (laps 2-4). The plan's implied acceleration `v·dv/ds` was compared with p97 envelopes binned by speed (drive with duty > 0.95, braking with brake > 0.5, |a_n| overall), on a 5 m grid.

- **Drive excess** (plan asks for more acceleration than the car has made): 10.6 % of the distance. The pedal was already full in 95 % of it, so the excess changes nothing.
- **Braking excess**: 0.1 % of the distance (one spot at 1960 m). The car tracks the braking plan to within about 0.5 m/s (1030-1160 m trace).
- **Lateral excess** (`v_p²·κ` above the |a_n| envelope): 3.9 % of the distance, at 470-710, 1045-1225, 2075-2115 and 2505-2535 m, with the plan 2.4 m/s over the actual speed there. In the 1030-1240 m trace this sits after the apex. The apex plan of 37.0 m/s is met (36.2-36.7), then the plan rises while K9 (0.27-0.58) and later K18 hold the car at about 36 m/s, a gap of 3.9 m/s by 1201 m. This is the known K9-section exit loss, not a separate defect of the reference.
- Conclusion (exit criterion): an infeasible reference does not by itself make the controller worse. A feasible reference would only lower the law's request where K9 already caps it, and it would not change the braking, which is already feasible. So the separate feasible-reference-plus-feedforward design is not pursued. FBGA is not needed for this problem.

### Apex-rotation lead (closed: measurement artifact)

The exit time over 100 m from the minimum-speed point correlated -0.85 with the apex rotation excess `r - a_n/v` at 1170, 2050 and 3750 m. An apparent "fast-entry regime" at 1100 m was 0.35 s faster over 550 m. Both were artifacts: the minimum-speed point sits on a flat plateau and jumps between 1182 and 1205 m (2113 and 2147 m), which moves the window. On a fixed window the laps with either apex point are ordinary (12.64-12.72 s, trending with practice). Part of the correlation was also shared arithmetic, because K9c uses the measured a_lat. Lesson: never anchor corner windows to a minimum-speed point; use fixed distance windows.

### C1 causal audit (queue 44 intervention data)

On fixed 250 m sections, P - C in practice laps 2-10 (15 P laps, 17 C laps) is +0.25 s at 2000-2500 m, +0.18 s at 3750-4000 m and +0.05 s at 4000-4250 m. The rest is within ±0.03 s.

The chain, per zone (P vs C):
- The mean K9 cap is unchanged (0.76-0.88 in both). The front-grade stage cut below the cap 57-80 % of the time in both, so most of the allowance was swallowed.
- Where it got through, K18 ease interventions went up 2-6 times: 1950 m 0.08 → 0.16, 2150 m 0.03 → 0.11, 3900 m 0.06 → 0.24-0.37.
- The 90th-percentile sideslip after 3900 m rose from 4.4° to 7-22°, and the speed fell: 2150-2500 m 50.6 → 48.6 m/s, 3900-4250 m 39.4 → 30.6-36.4 m/s.
- So extra drive while the path error converges spends the rear tyres' lateral reserve, and the rear lets go a moment later, when the slip governor and K18 cut far more than the extra throttle gained.

The passive evidence (full throttle in converging states looked harmless) was a selection effect: the base controller chose full throttle only in the converging states where it was harmless. This supports the rear-limited (yaw-moment) reading. At the K9 exits the car is short of rear lateral capacity under drive, not of willingness to accelerate. Any further candidate must change the state the car arrives in (less rear demand when the drive starts), not the pedal at the exit.

### Axle utilisation at the K9 exits (item 2, first part)

Base qualifying and practice, laps 2-10. Lateral force / load per axle and the game's spare-grip channel:

| Zone | State | Duty | Util front | Util rear | Spare front | Spare rear |
|---|---|---|---|---|---|---|
| 1170 exit | K9 binds | 0.37 | 1.41 | 1.27 | 0.56 | 0.77 |
| 1170 exit | free | 0.80 | 1.01 | 0.86 | 0.76 | 0.81 |
| 2110 exit | K9 binds | 0.46 | 1.40 | 1.19 | 0.65 | 0.81 |
| 2110 exit | free | 0.91 | 0.85 | 0.67 | 0.84 | 0.83 |
| 1450 | K9 binds | 0.26 | 1.58 | 1.40 | 0.50 | 0.73 |

Where K9 binds, the front axle is nearer its limit (front spare 0.50-0.65 against rear 0.73-0.81), consistent with the 28 % extra lock found earlier. Together with the C1 audit this is a push-then-snap pattern. The steady state is front-limited. Added drive takes load off the front and uses the rear's combined budget, and the rear then lets go (K18, sideslip). An arrival state that helps must lower the front's lateral demand at the point where drive starts. Lock limits on their own were already rejected (H.113/H.114).

### State-compatible opportunity graph (brief item 6): no hidden opportunity

The data are 156 clean qualifying laps (laps 2-4, 18 L) from 53 base-like sessions on 2026-12-20, cut into 200 m sections from 50 to 4850 m. Transitions are allowed when the entry speed and yaw rate match within a tolerance (edge-speed SD across laps is 0.06 m/s):

| Over the 50-4850 m span | Time |
|---|---|
| Best actual lap | 104.280 s |
| Mean lap | 104.494 s |
| Sum of independent best sections | 103.993 s |
| Compatible chain, \|dv\| < 0.1 m/s and \|dr\| < 0.02 rad/s | 104.035 s |
| Compatible chain, 0.2 / 0.03 | 104.016 s |
| Compatible chain, 0.4 / 0.05 | 103.996 s |

Noise test: with the measured per-section SD (median 0.006 s), pure noise would give a sum-of-bests gain of 0.613 ± 0.024 s over the mean lap. The observed gain is 0.501 s. Section times hardly repeat within a session (lap 3 against lap 4, median r 0.19; 6 of 24 sections above 0.5). The SD of session means (0.060 s) is about the within-session lap SD (0.051 s).

Conclusion: the apparent 0.25-0.46 s is selection noise. The base driver has not reached the states of a 1:45.5 lap even piecewise, so the gap is not coordination or consistency of states already found. Reaching the pole needs genuinely different trajectories or states, which points to brief items 3-5 (reachable envelope, line, arrival state), not to better use of the existing states.

### Lap-time sensitivity per constraint (brief item 4)

Point-mass planner (`BookPhysics` algorithm, the same result: 107.353 s), on the base line `optimum_path_l66.npz`, grip scale 0.888, each limit +3 % with the line fixed:

| Change | Lap time |
|---|---|
| Lateral grip below 40 m/s | **-0.86 s** |
| Lateral grip at 40 m/s and above | -0.12 s |
| Drive force | -0.36 s |
| Combined drive and cornering (ellipse exponent 2 → 2.2) | -0.36 s |
| Combined braking and cornering (2 → 2.2) | -0.32 s |
| Braking | -0.23 s |
| Line curvature -3 % (indicative only, not a feasible line) | -1.01 s |

This repeats plan 12's finding ("cornering speed is worth four times as much as anything else"), and narrows it: the slow corners carry the value. The line itself was optimised in plan L (L.64 at 0.5 m margin, L.66 the base, L.69 lost +0.40 s against a predicted -0.20 s through K9). No new line work is warranted from this alone.

### Observed lateral envelope against the slow apexes

Base qualifying, |a_n| smoothed over 0.3 s, p97 by speed: 17.0 (20-25 m/s), 16.4 (25-30), 17.0 (30-35), 17.1 (35-40), 16.5 (40-45), 17.5 m/s² (45-50). The book's g-g-v at scale 0.888 gives 15.3-17.7 m/s² at 20-40 m/s, so the car exceeds the plan's scale in slow corners. The learned factors carry it there.

The apexes of the K9 corners run at a_n 15.5-15.8 m/s², about 92 % of the smoothed envelope at their speed. The 35-40 m/s peak is reached in the 2110 m corner itself, at 2081-2107 m, under braking before the apex. So the car corners about 8 % harder on a braking entry (front loaded) than at the apex with the brake off. This fits the front-limited K9 state in the axle table. Hypothesis for the next candidate (not yet tested): the slow-corner apex is limited by front load after the brake release, so how the brake is released to the apex (the trail-brake taper), not the throttle at the exit, decides the apex speed and the front demand at the start of the drive. Before any game run it needs:
- (a) a check of what the current release does in these corners (K8 overlap, trail rate 2);
- (b) passive evidence on fixed windows, with the earlier artifacts avoided, that a slower release goes with a higher apex a_n at equal entry;
- (c) its difference from rejected braking work (K16, the brake-release items of 2026-12-19 b).

### Brake-release candidate: checks a-c (2026-12-21)

**(a) What the release does (2110 m corner, base qualifying lap 3).** The brake falls from 0.85 at 2040 m to 0.13 at 2080 m and is off at 2088 m. That is about 0.6 s, slower than the trail-rate cap of 2 units/s, so the cap does not bind. The car's minimum (36.6 m/s) is at 2112 m. In the 25 m between them, with the brake off and throttle 0.17-0.40:
- speed falls 38.1 → 36.6 m/s;
- the front axle's share of the load falls 0.49 → 0.38-0.41;
- steering rises 0.134 → 0.218 while the smoothed lateral acceleration falls.

This is understeer in the coast. It agrees with plan 12 (2026-12-15): "the speed the front tyres allow is decided in the coast between brake release and the minimum".

**(b) Passive test, fixed windows.** All base practice laps of 2026-12-20 (223 laps, laps 3-10, 50 L). Speed at the fixed release point 2085 m: SD 0.08 m/s. The base driver does almost the same thing every lap, so passive data cannot test a different release. Wherever entry speed does vary (1160, 2480 and 3730 m), every slope says faster in is faster through the window: no passive support for a slower, braked arrival. Inconclusive.

**(c) Difference from rejected work.** Trail rates 1.5, 2 and 3 (L.21, L.22, K.23) change how fast the brake can come off. Here it does not bind, so they did not test front load in the coast. K16 (pedal blend) acts on the throttle in braking zones. Less peak curvature in the coast was rejected by point-mass time in 7 of 8 units (plan 12). Holding the brake into the coast (more front load, the speed lost under braking instead of by scrub) has not been tried.

**Decision.** The hypothesis stands, but has no positive evidence yet. The next informative step is system identification, not a lap-time trial:
- a seeded, per-lap, human-rate perturbation of the brake release in practice (for example the release point moved ±10 m, or the last 0.15 of pedal held 0.2 s longer), built like K39's line trials, mirrored in pairs;
- measured by front load share, steering, coast speed loss and fixed-window time.

It runs only if the perturbation shows a positive sign in fixed-window time (falsification: no gain or a loss at ±10 m in mirrored pairs over a 10-lap practice).

### Release trial, session 1 (2026-12-21 01:03, `--optimum-release-trial 0.5`, 10 laps at 50 L)

The session was clean: 0 off-tracks, lap check 0. The slow release was active in 1208 loops. Hold laps 4, 5, 8, 9 against normal laps 2, 3, 6, 7, 10 (lap 1 excluded):

- **Intermediate effect not reached.** In the 2110 m coast (2085-2112 m) the mean brake was 0.013 against 0.007, the front load share 0.443 against 0.442, and steering 0.135 against 0.140. The coast speed loss was 1.96 against 1.89 m/s (± 0.10).
- Fixed windows, hold minus normal: every one within its error (1000-1350 m -0.010 ± 0.017 s, 1950-2300 m -0.002 ± 0.008, 3600-4000 m +0.014 ± 0.005, the rest ± 0.02).
- Why it was so weak: the hold acts only while the throttle is under 0.2. In these coasts the base's maintenance and overlap throttle (K8, K.10 hold) rises to 0.17-0.40 as the brake comes off. So the trail logic hands over to the throttle, and the residual brake is gone in a few loops whatever HOLD is.

Decision: this form cannot move the coast state, so it gives no information. Raising HOLD would not change that. A version that holds front load against the rising maintenance throttle would conflict with K8 and K.10, which exist to stop lift-off oversteer at the apex (the 1940 m offs). That is a coordinated-braking design question (plan 12 item 2), not a constant. The release trial is paused; the flag stays in for later system identification.

### Release trial, session 2 (01:25, hold also against throttle under 0.45): falsified, closed

The session was clean: laps 1:46.31-1:46.80 after lap 1, 0 off-tracks, the slow release active in 1326 loops. Hold laps 4, 5, 8, 9 against 2, 3, 6, 7, 10:

- **The intermediate effect now appears, and is small.** In the 2110 m coast: brake 0.015 against 0.007, front load share +0.007 ± 0.003, steering -0.014 ± 0.005 (less lock, as the hypothesis predicted). But the coast speed loss is +0.23 ± 0.04 m/s: the held brake costs speed.
- **No time gained.** Hold minus normal: 1950-2300 m +0.004 ± 0.006 s, 3600-4000 m **+0.015 ± 0.004** (the same in session 1: +0.014 ± 0.005), 1000-1350 m -0.012 ± 0.017 (-0.010 in session 1, within error), 400-800 m +0.016 ± 0.011.
- **Falsification met:** holding front load into the coast lowers the steering slightly. It does not raise the minimum or improve the exit, and the speed lost under the brake is not won back. Brake-release shaping is closed in this form. The flag stays in, off by default.
- What this leaves: the slow-corner loss is not a release-timing problem either. Across this brief (speed plan, C1, apex state, opportunity graph, release), the remaining lever is the line and the arrival state chosen together, which is the multi-model trajectory item. That is a larger design and is next only with a concrete mechanism.

### Backtest: coast curvature against L.69's measured section losses (offline)

L.69 (single-track optimum) against L.66, plan 12 section 48. Measured lap-2 losses by section against curvature smoothed over 35 m, in the 50 m before each L.66 plan minimum:

| Section | Measured | Coast \|κ\| L.69/L.66 | Peak ratio | Swing ratio |
|---|---|---|---|---|
| 235-630 | -0.03 | 0.971 | 0.92 | 1.03 |
| 630-970 | **+0.09** | **1.059** | 0.87 | 0.68 |
| 970-1335 | **+0.14** | **1.059** | 0.91 | 1.18 |
| 1335-1925 | +0.04 | 0.990 | 1.02 | 0.91 |
| 1925-2395 | -0.05 | 1.019 | 0.94 | 1.24 |
| 2395-2950 | -0.06 | 1.000 | 1.00 | 1.05 |
| 2950-3640 | -0.05 | 1.000 | 1.00 | 1.00 |
| 3640-4335 | **+0.22** | 1.015 | 1.01 | 1.09 |

- Noise floor: at 2395-3640 m the two lines are identical, yet the measured gap is -0.05 to -0.06 s. Single-lap section gaps carry about ±0.05 s, so only the three bold losses are clearly real.
- Two of those three are the only sections where L.69 raised coast curvature by about 6 %, while its peak curvature there was lower (0.87-0.91). The point-mass model scores a lower peak as faster, but the car loses in the coast, where the front limits it. The third (3640-4335 m) has +1.5 % coast curvature and is not explained, as plan 12 also found at the hairpin.
- Swing rate does not separate them: 0.68 at a loss, 1.24 at a gain.
- Reading: weak support (2 of 3 real losses, one comparison) for the front-limited coast as the reason model-optimal lines lose. It is consistent with the axle table and the release trials (more front load lowers the lock). Rule for any future line: do not trade coast curvature for peak curvature. A planner change would cap lateral demand in the coast (brake off, before the minimum) at the measured coast capacity, about 92 % of the envelope. That is a model change to backtest on L.69, L.71 and L.76 before it drives anything (falsification: it must rank all three below L.66 by section where they lost).

### Coast-capped planner: fits L.69, fails out of sample (closed)

Point-mass profile (book g-g-v, scale 0.888) with lateral grip capped at c in each line's own 50 m coast zones before the corner-speed minima.

- **In sample, L.69 against L.66.** With c = 1.00 the model predicts -1.08 s in total and gets 0 of 3 real losses right. With c = 0.95 it predicts +0.31 s against +0.30 measured, and 2 of 3 real losses (+0.26 / +0.14, +0.25 / +0.22). With c = 0.88 it gets 3 of 3 but much too large. c was chosen from four values on this one comparison.
- **Out of sample, lines that gained in the game against the old line** (section medians from plan 12): L.64 rms error 0.065 s at c = 1.00 against 0.092 at c = 0.95; L.66 0.022 against 0.075. The cap makes both predictions worse, mostly at 1335-1925 m (-0.28 predicted against -0.17 measured).
- **Falsified:** a fixed coast cap does not generalise. The front-limited coast describes how L.69 lost, but not as a uniform capability reduction. The plain point-mass model ranks the lines that gained well (L.66 rms 0.02 s) and fails on lines that swing far from the driven one. That agrees with plan 12's conclusion that the model "picks swings that only the model can drive". Line design stays closed. A model that can predict line changes needs measured responses to line changes (K39-style trials at larger amplitude) rather than a new capability parameter.

### Brief 2026-12-21: status after the first night block (02:00)

| Item | Result | State |
|---|---|---|
| 2.1-2.3 speed plan, two roles | Drive excess harmless (pedal full), braking feasible and tracked, lateral excess is the known K9 exit loss | closed |
| 3 yaw moment / rotation | Apex-rotation lead was a window artifact; K9 exits are front-limited (spare grip F 0.50-0.65 against R 0.73-0.81) | finding kept |
| 4 envelopes and sensitivity | Slow-corner lateral grip -0.86 s per 3 %, the rest at most 0.36 s; apexes at 92 % of the smoothed envelope, the peak reached on the braking entry | finding kept |
| 5 trajectories | A coast cap explains L.69's losses but fails out of sample (L.64, L.66). Larger line trials not run: K39 showed that leaving L.66's line costs 0.3-0.5 s in itself, which mirrored pairs hide | closed for now |
| 6 state-compatible graph | Best compatible chain is selection noise (0.50 s against 0.61 s for pure noise) | closed |
| 7 C1 causal audit | Extra drive → rear slip → 2-6 times more K18 cuts; the passive evidence was a selection effect | closed |
| Brake release (new) | Coast understeer confirmed; holding the brake into the coast lowers the lock but costs 0.23 m/s, no gain (two sessions) | closed |
| 8 hand-back | paused (shadow only) | paused |

Overall reading: within the present controller every local lever examined since plan L is at its optimum or falsified. The car on L.66 is front-limited in the slow corners' coasts, and the controller, the learned factors and the line are co-adapted. A line change alone costs 0.3-0.5 s until the controller re-adapts. The remaining 0.3-0.4 s to the pole most likely needs a joint change of line, entry speed and controller adaptation, tested as one candidate with its own practice learning. That is a bigger design than the brief's "no large rewrite without a mechanism" allows on present evidence. It needs a mechanism-level prediction first, and the backtests above show the planner cannot yet supply one for line changes.

## Brief 2026-12-21 day: the co-adapted local optimum

User brief, on b712f28. Its working hypothesis: the line, steering, entry speed, brake-to-throttle transition, axle loads, learned factors and controller stages are adapted to one another. Changing one of them alone loses time, while a change made jointly may gain. Items, in the brief's order:
1. A 2x2 factorial test of the line and a related strategy at a slow corner. The interaction is I = T_D - T_B - T_C + T_A.
2. A model of how the driven path responds to the reference path.
3. Load-aware cornering.
4. Modifier adaptation of the offline model.
5. Separate error corrections for the planner and the dynamics.
6. 3D track geometry.
7. Corridor continuations, in shadow mode.
8. Tyre-scrub energy.

### Item 2: the driven path follows the reference line almost one to one (2026-12-21, offline)

Method: laps 2 onward were projected onto L.66's line, with the lateral offset taken every 5 m. The data: 27 laps on L.66 (16 Dec, the same afternoon), 14 on L.69 and 11 on L.64 (scratch script an4/drvresp.py). Only bins where the reference moved more than 0.15 m from L.66 count.
- On L.66 the car drives 0.37 m from its own reference on average, repeatably: the lap-to-lap SD is 0.07 m.
- L.64: the reference moved 0.72 m rms and the driven path 0.73 m. Gain 0.99, correlation 0.98.
- L.69: 1.00 m and 1.00 m. Gain 0.97, correlation 0.98. By 500 m section the gain is 0.92-0.99 everywhere except 1000-1500 m (0.79) and 1500-2000 m (0.87).
- Held out, the gain fitted on one line predicts the other's driven change with an rms error of 0.20 m (L.69) and 0.14 m (L.64). The plain assumption that the car follows the line exactly (gain 1) does just as well.

Reading: the closed loop carries a change in the reference line almost unchanged into the driven path. The difference between driven and reference path is a nearly constant offset, not a response to the change. So the optimiser does not misjudge the lines through the path it predicts; it misjudges them through the speed and state each path allows. A response model of the driven path adds nothing, and item 2 closes in its positional form. What remains of it belongs to the speed and state side: items 1, 3 and 4.

### Item 1: factorial test at the 2095 m corner (designed 2026-12-21)

The seven points:
1. Why time is lost there: the slow-corner coast is front-limited (axle table), and slow-corner grip carries most of the value (−0.86 s for +3 %).
2. Mechanism: more of the heading change while braking, when the front is loaded, and a wider radius through the slowest point. Cell B moves the line's entry 0.25 m to the inside and its apex 0.25 m to the outside. Cell C is the related speed shape: 1.5 % less speed from 110 to 20 m before the slowest point, 1.5 % more from there to 60 m after it. The wider minimum radius is what should make room for the extra speed, and the earlier turn-in is what needs the lower entry speed.
3. Difference from earlier work: K39 mirrored its shifts, so the common cost of leaving the line cancelled, and it never changed speed jointly with the line. The coast cap was a uniform capability cut. Brake holding changed time, not geometry.
4. Intermediate effect: speed at the slowest point, the K9 cap and the ease cut on the exit, and the speed at 2300 m.
5. Frequency: one corner a lap.
6. Size: worth testing only if I ≤ −0.03 s.
7. Falsification: I ≥ 0, or |I| under 2 SE of the window-time noise.

Protocol: `--optimum-factorial 2095 0.25 0.015` with `--optimum-learn-laps 4`. Learning runs on laps 1-4, and the factors are then fixed. Laps 5-12 run ABCDDCBA, so a linear fuel trend cancels. Two 12-lap practices at 50 L. The measure is the time over a fixed window, 1900-2600 m of opt_s. This is a diagnostic test of the interaction, not a lap-time trial. A candidate built from it would get its own practice learning and the formal pass rule.

### The direct version of the brief, checked against this plan (2026-12-21)

The user's direct version adds nothing new in substance. These are the gaps between it and the work so far:
- **Item 3 is only half done.** The positional response is measured (gain about 1). The brief's other causes of the line failures are still open: controller compensation (the steering-correction rate), a speed profile that doesn't suit the new line, tyre load and transient balance, and errors that compound. Next, on the same L.64, L.66 and L.69 laps: speed, steering-correction rate and axle grip, compared bin by bin with where the line moved.
- **Carry-over bias in the factorial test.** Laps 1-4 learn their factors on the base line, so cells B and D drive with factors tuned for A. That biases the test against the line change, the same common cost K39 hid. The interaction I is still informative, because every cell carries the same bias in the factors, but B and D read slower than they would after their own learning. A promising D gets its own practice event before any formal comparison.
- **The measures must include the velocity heading.** The factorial analysis reads the window times, the minimum speed and the speed at 2300 m. Still to add: heading change of the velocity vector before and after the slowest point, steering corrections and the K9 and ease activity per cell.
- **No corner-specific command.** The 2095 m setting is a diagnostic. A candidate built from it must be a rule for every front-limited coast, decided from the car's state, never a fixed shape at one corner.
- **The sensitivity is not available grip.** The −0.86 s figure says where grip would pay off, not that the grip is there. It ranks the corner and justifies nothing more.
- **Not read yet:** arXiv 2608.14448 (control-informed constraint adaptation), 2305.07740 (DIGPR), the papers on modifier adaptation, curved-ribbon tracks and MPCC. No claim here rests on them.

### Item 3, the causes beyond position (2026-12-21, offline)

On the same laps, per 250 m bin, compared with the L.66 median: time, mean speed, and the steering-rate activity (mean |d steer/dt|, which shows how much the controller corrects). Scratch script an4/statediff.py.
- **L.69** (+0.30 s in the game) loses in 18 of 20 bins, most at 750 m (+0.10 s), 1250 m (+0.15 s), 3750 m (+0.18 s) and 4250 m (+0.07 s). Its steering activity rises in most bins, by +105 %, +28 %, +34 % and +166 % in those four, and +76 to +106 % at 1750, 2250 and 2750 m. Across bins, time lost and the steering-activity change correlate only weakly (r = 0.18). Some bins lose with no extra steering (500 m), and some steer much more at almost no cost (2250 m).
- **L.64** (a gain in the game) loses where its own speed drops: 3000 m (+0.155 s, −0.56 m/s, no change in steering) and 750 m (+0.085 s, steering +52 %). It wins on the rest.

Reading: a line failure has two separable causes, with different signatures.
1. The controller compensates for the new curvature: steering activity doubles, and in the worst bins speed falls with it. This is L.69's main failure: it raises the correction rate across the whole lap, so its predicted gain goes into corrections.
2. The planned speed doesn't suit the new line in one corner, with no compensation signature (L.64 at 3000 m, the gear and plan stretch).
Implication for the factorial test and any joint candidate: report the steering activity of every cell beside its time. A line change is only worth more learning if the controller does not compensate for it, meaning its steering activity stays within about 20 % of the base. A predictor of line cost that ignores the steering activity cannot rank lines. This is the measurable form of the co-adaptation in the brief.

### The cited papers: what they say and what they mean for plan M (2026-12-21)

Reading depth: control-informed constraint adaptation, the body read in full; DIGPR, verbatim to section IV-D and the rest from a summary; MPCC, verbatim to the start of the HRHC part and the rest from a summary; the curved ribbon, the PDF text read in full; modifier adaptation with GPs (del Rio-Chanona et al. 2021), verbatim sections 1-2.2 and the rest from a summary; Bottari 2024 (J. Process Control), abstract and repository record only (full text restricted); NIST 5.3.3.6 (response-surface designs), read in full.

| Paper | What it found | What it means here |
|---|---|---|
| Schwehn et al. 2026, control-informed constraint adaptation (arXiv 2608.14448, simulation, Yas Marina) | A per-lap, per-metre map moves the planner's safety margin by the measured driven deviation. 1.8 s on a 116.7 s lap in five laps, lateral rms to the line 0.86 to 0.41 m. It assumes the deviation is deterministic and depends on position. | Its assumption holds here: the driven offset is a near-constant 0.37 m with a lap SD of 0.07 m. Its gain came from margins wider than the tracking needed. **Checked on L.66 (driven laps of 16 Dec): the car already runs to the raw edge or past it in 7 of 10 corners** (driven minimum room −0.83 to +0.14 m against 0.5-1.0 m planned). Margins were already narrowed (L.64 0.5 m, L.69 0.75 m). So there is no unused margin to take back, and the idea is closed here. Kept: the map form (per metre, per lap, inside the event) suits event-scoped learning. |
| Su et al. 2023, double-iterative GP (arXiv 2305.07740, Gran Turismo Sport) | Separate GP corrections for the planner (yaw and lateral acceleration residuals) and the MPC. Inputs [v_y, yaw rate, steer]; 10 plan-drive-refit laps, 10 000 points. Double correction 0.83 s faster (79.78 to 78.95 s); planned-against-driven time gap 0.95 to 0.38 s; the controller correction alone gave 0.67 s. No held-out validation. | The planner side matches what the section-factor learner already does (planned speed corrected from measured grip). The controller side has no equivalent here: the tracker's short-horizon prediction is never corrected. Their largest gain came from that side. Our gap between planned and driven speed is largest where the controller compensates (L.69: steering activity doubles). This is the one mechanism these papers offer that is new to us. Next step: offline, a residual model for the tracker's one-step yaw and lateral response on [v_y, yaw rate, steer], validated on whole held-out sessions. Wire it in only if it predicts the held-out line laps better. |
| Liniger et al. 2015, MPCC (arXiv 1711.07300, 1:43 RC cars) | Progress maximised within the track corridor, horizon 0.8 s, one SQP iteration per step. Laps 6 % faster than the hierarchical planner. Weak points: re-linearisation after skids, optimistic long horizons when the model is wrong. | It needs a model that predicts the car's response, which we don't have (the item above). It stays behind that model: shadow mode only after the residual model passes. |
| Lovato, Massaro, Limebeer 2021, curved ribbon (Meccanica 56) | Darlington, camber varying by up to 10° across the track: the lines move 5-7 m outward, **yet the lap changes by 0.001 s** (27.449 against 27.448 s). The slope effect stays under 0.003 s. | Even large camber changes move the line, not the lap time. Imola's road is far flatter across. Item 6 (3D geometry) **closes by this evidence** without its own study. |
| del Rio-Chanona et al. 2021 and Bottari 2024, modifier adaptation | A GP or a quadratic on the model-plant mismatch, inside a trust region. 7-11 plant runs on a small case study, 25-40 on the photobioreactor. Without the nominal model it does much worse. | One plant run per iteration is a whole event here (about an hour, noise 0.03-0.09 s), so 10-40 runs at that level are out of reach. It is affordable only with a corner-window time as the plant measure, several within one session, as in the factorial design. So modifier adaptation and the factorial test become one programme: the factorial cells are the plant runs, and the harness supplies the model. |
| NIST 5.3.3.6, response-surface designs | Quadratic models are enough in practice. A 2-level design with centre points detects curvature but cannot estimate it. Central composite and Box-Behnken designs fit quadratics. | The 2x2 test is right as a first step. If D gains, the next design adds a centre point (half the shift, half the speed shape) before any larger search. |

Decision. The factorial test continues as designed. The one new mechanism from the papers is the controller-side correction (DIGPR's MPC residual), and it goes next, offline, validated on whole held-out sessions. Margin adaptation and 3D geometry close. MPCC waits for a predictive model.

### Controller-side residual (DIGPR's MPC side), first test: no smooth correction to find (2026-12-21, offline)

The tracker's feedforward is kinematic: wheel angle = wheelbase × path curvature, with one global scale (`--optimum-ff 1.9`) and the gain table. Method: model the steering the car needed (pos_steer, 0.11 s ahead of the response) from the curvature actually driven (a_n/v²), for |a_n| > 3 m/s² and v > 12 m/s, laps 2 onward (scratch script an4/ffres.py). Two models:
- kinematic + speed: [κ, κv, κv²];
- phase model: the same, plus a_n, longitudinal acceleration, brake, throttle and front load share.

Trained on three base sessions of 19 Dec. Tested on whole held-out sessions: L.66 (16 Dec), L.69 (16 Dec, the failed line) and today's factorial session 1.

| Held-out session | rms, kinematic | rms, phase model | Coast rms | Coast mean (turn direction) |
|---|---|---|---|---|
| L.66, 16 Dec | 0.0377 | 0.0358 (−5 %) | 0.056 | −0.013 |
| L.69, 16 Dec | 0.1259 | 0.1255 (0 %) | **0.345** | **−0.104** |
| factorial 1, 21 Dec | 0.0523 | 0.0510 (−2 %) | 0.120 | −0.018 |

- The phase model only removes a small braking bias: −0.017 to −0.024 of lock, the car turning a little more on the brakes than the kinematic law expects. Under power and in smooth coasts the kinematic law is right to within the noise.
- On L.69 the coast residual is six times L.66's and fixed in sign: less steering than the curvature needs, meaning countersteer, the car rotating faster than its steering, i.e. slides. No smooth function of the state removes it (0 %).

Reading: the controller's model of the car is adequate wherever the car is not sliding. L.69's failure is not a feedforward that misjudges the car but repeated slide-and-catch in the coasts: the front-limited coast tipping into rotation. A DIGPR-style smooth correction has nothing to learn here, so the controller side closes in that form. What would help is not predicting the steering better but not entering the slide. That points to the arrival state again: the factorial test's question, and the shared limit of the line and the speed shape.

### Factorial result at 2095 m: additive, no interaction; falsified (2026-12-21)

Two 12-lap practices at 50 L (20261221_111234 and _113657), the learner on laps 1-4, then ABCDDCBA. All laps were clean except session 1's lap 12 (an A cell), which left the track at the last-corner exit (x −396: hand-back, then the known weave) and stopped. That gives 3 A, 4 B, 4 C and 4 D laps. Lap times: 1:46.50-1:47.21.

| Measure (means; B, C and D against A) | A | B line | C speed shape | D both | Interaction I ± SE |
|---|---|---|---|---|---|
| 1900-2600 m, s | 14.735 | +0.065 | +0.093 | +0.165 | **+0.007 ± 0.034** |
| 1900-2095 m (entry), s | 3.671 | −0.003 | −0.004 | −0.003 | +0.004 ± 0.007 |
| 2095-2300 m (apex to exit), s | 4.832 | +0.064 | +0.082 | +0.140 | −0.006 ± 0.032 |
| 2300-2600 m (drive), s | 6.232 | +0.004 | +0.014 | +0.027 | +0.008 ± 0.012 |
| minimum speed, m/s | 36.25 | −0.73 | −0.67 | −1.27 | +0.13 ± 0.66 |
| speed at 2300 m, m/s | 53.18 | −0.29 | −0.63 | −1.03 | −0.11 ± 0.17 |
| velocity heading change to the minimum, deg | 28.5 | −0.1 | −0.3 | −0.8 | −0.4 ± 0.5 |
| steering activity | 0.091 | −0.010 | −0.010 | −0.007 | +0.014 ± 0.005 |

Every B, C and D lap was slower over the window than the mean of the A laps. The effects add: D is B plus C. The falsification condition (I ≥ 0, or |I| under 2 SE) holds, so the coordinated-change hypothesis is **rejected at this corner**.

What the test shows:
1. **The loss is from the apex to the exit, not at the entry.** Each change lowered the minimum speed by about 0.7 m/s, and the losses add. That includes the speed shape, which planned 1.5 % more speed at the apex. Asking this corner for more apex speed makes the car slower through it, as the speed-plan audit found.
2. **A 0.25 m shift does not move the turning into the braking.** The heading change before the minimum stayed at 28.5° ± 0.3° in every cell. So the earlier turn-in that load-aware cornering needs did not happen. A geometric shift of this size cannot produce it, because the controller and the car's state, not the line, decide when the car rotates.
3. **No compensation signature.** Steering activity fell slightly in B, C and D (−0.01), unlike L.69. The loss is a lower apex speed, not corrections.

Reading: at 2095 m the base driver sits at a sharp local optimum in the line and in the speed shape. The two directions tested cost time, alone and together. The co-adaptation here behaves additively, not as a coupled optimum, at least for changes of this size and direction. The mirrored directions (entry outward, apex inward; entry faster, apex slower) are what K39's mirrored pairs already sampled, without a gain. Not continued with larger amplitudes or other corners: two adding costs give no reason to expect an interaction elsewhere. Item 3's real question, getting the turn done earlier under braking, needs a change in when the controller rotates the car, not in the line. That is the open lever, and earlier work (trail-brake hold, front-lock limits) tested parts of it without a gain.

`--optimum-factorial` stays in the code, off by default, for a later interaction test.

### Item 8, tyre-scrub energy: the logs cannot separate it (2026-12-21)

Attempt: model the extra deceleration in pedal-free coasts beyond aero and rolling drag (scratch script an4/scrub.py). It fails on the data:
- The driver never coasts on a straight, so there are no straight-line coast samples to fit the drag with (n = 0).
- Cornering coasts are rare. At 2000-2130 m there are 4 and 9 samples in today's sessions. The session means (3.9-7.4 m/s²) swing with the mix of residual brake and grade.
- The log has no wheel slip velocities, and the lat_* columns are not verified as forces.

A scrub metric would need a drag model from the car file, or a coast-down run, plus slip velocities from the game's wheel data, which the reader does not decode. Neither is justified while every slow-corner lever measured so far has been additive and costly. Closed for lack of data, not falsified.

### Status after the day brief (2026-12-21)

| Item | Result | State |
|---|---|---|
| 1 factorial (line × speed shape, 2095 m) | additive, I = +0.007 ± 0.034 s; each change lowers the apex speed | falsified at this corner |
| 2 driven-path response | the driven path follows the line 1:1 (gain 0.97-0.99) | closed: errors are in speed and state, not position |
| 3 causes of line failures | L.69: slides in the coasts (steering residual rms 0.35); L.64: speed-plan mismatch at 3000 m | recorded |
| 4/5 model corrections | the planner side is already the learner; the controller side has no smooth residual (0-5 %) | closed in that form |
| 6 3D geometry | the curved-ribbon paper: 0.001 s at 10° camber | closed by the literature |
| 7 MPCC | needs a predictive model the residual test did not give | waits |
| 8 scrub energy | not measurable from the logs | closed for lack of data |
| margin adaptation (from the CICA paper) | the car already runs to or past the raw edge in 7 of 10 corners | closed |

What the day adds: the base is a sharp local optimum, and the changes near it add rather than couple. The one physical lever still open is when the controller rotates the car relative to the brake release. The line can't move it (the heading change stays at 28.5° whatever the line), and the brake-hold tests did not move it either.


## Rotation timing at brake release (offline, 2026-12-21)

Observational check of the last open lever: the fraction of each corner's heading change completed when the brake is released, against corner time (partial on entry speed), over 1471 full laps from 18-21 Dec (`rot.py`, scratch). Results at the corners where the heading window is clean (fraction between 0 and 1): 1480 m +0.113 s, 2095 m +0.233 s, 2615 m +0.250 s, 3885 m +0.030 s per extra 0.1 of rotation at release; apex speed falls with it (r -0.42 to -0.58). Laps that rotate more before releasing are slower, not faster: the data give no support for earlier rotation. Caveats: the laps pool several model variants (confounded), and at 470, 1175, 3140 and 4005 m the fixed heading window spans a neighbouring turn (fractions outside 0-1), so those rows are void. No live trial is justified on this evidence; a trial would need a model-matched sample first.

## Review 2026-12-21 evening (user, after ccd5ff0): control architecture, not parameters

The user's review asks whether the plateau is the car's limit or the limit of how the driver commands it. Folded in:

**Corrections to the record.**
- Factorial at 2095 m (e91c58e): the line and speed changes did not change the velocity heading before the apex (28.5° in every cell). It is a **failed manipulation** of early rotation, not a falsification of it. It does falsify those two specific changes.
- Controller residual (7ed3e5c): `ffres.py` fitted the inverse map (driven response to steer). Su et al. (DIGPR, section IV-D, eq. 17-19) learn the error of the forward state transition (state + applied input to next state). The inverse map is ill-conditioned near saturation, so that result does not close the forward-model direction. Reopened.
- Laurense and Gerdes, recorded honestly: plan 12 read it (Kapania/Laurense line), brief c item 1 read it in full and tested its speed half as C1 (`--optimum-path-drive`, speed-up only above K9; rejected, queue 44), and plan H tested a steering-side lock limit (H.113/H.114, rejected). The **coupled** allocation (steering holds front slip while bounded speed corrections act on the centre-of-percussion error in both directions, handing back when authority returns) has not been tested.

**Order of work.**
1. Steering authority per phase (braking, release, initial rotation, coast, maintenance, exit): does more applied steer give more velocity-heading change, yaw rate or a_n over 100-500 ms; where does the gain collapse.
2. Forward short-horizon model: nominal response plus a ridge residual; held out by whole session; judged by whether it ranks alternative actions, not only by rms. Closed-loop identification (Forssell and Ljung 1999; Gilson and Van den Hof 2005): use an external, independently randomised steering perturbation as the instrument, measured after rate limits.
3. Coupled steering-speed controller prototype (shadow first, then in game), only where (1) shows the steering gain collapsing.
4. Direct steering-phase intervention at 2095 m with a manipulation check: velocity heading at fixed gates and aligned to brake release. Decision tree: cancelled by another stage → controller interaction; reaches the car but no heading change → lost authority; heading changes but exit worse → reject; exit better → general state-based implementation.
5. Trace why +1.5 % apex request lowered vmin by 0.7 m/s (cell C), through the control chain.
6. Opportunity budget from qualifying laps with compatible adjoining states.
7. CasADi local manoeuvre optimisation only on a validated forward model.
8. Qualifying-specific (18 L) screens for promising mechanisms; formal acceptance unchanged.

Rules kept: no corner-specific accepted commands, event-scoped learning, human-like inputs, pass rule unchanged.

### Evening item 1 (steering authority), passive pass: closed-loop confounded (2026-12-21)

A forward ridge model of velocity-heading change over 0.1/0.25/0.5 s per phase (105 sessions from 20-21 Dec, last 3 held out; `fwd.py`, scratch) beats persistence by 26-63 % at 0.25-0.5 s, but its steering gain is 0.002-0.008 against a kinematic value near 0.1, and turns negative in the release and coast phases. The steer-heading correlation is only -0.19. Passive logs cannot say what extra lock does: the steering is mostly a reaction to the turn already under way (Forssell and Ljung's closed-loop bias). The instrument has to be an external randomised steering perturbation (`--optimum-steer-dither`, next).

### Evening item 5: why +1.5 % apex request gave a lower minimum speed (2026-12-21)

Control chain, cell C against A (factorial logs, mean over cells, gates in metres):
- 2070 m: brake 0.11 against 0.29 (earlier release); 2095 m: speed 38.42 against 37.66 m/s. The request **was** met at the apex.
- 2120-2150 m: the tracker's feedback steer grows to 1.14 against 0.86 (the car drifting outward); the ease stage (K18 wide lift) cuts its share to 0.22/0.17/0.58 against 0.36/0.55/0.99, while the unwind stage would allow 0.46-0.64. Duty 0.09-0.38 against 0.42-0.94.
- 2150 m: 35.66 against 36.95 m/s, the minimum moved later and lower; the grip readings are alike in the two cells (front 0.45-0.86, rear 0.58-0.95).

So the driver fights itself in three stages: the speed plan asks for apex speed the front cannot hold on this line, steering authority runs out and the car drifts wide, and the wide lift pays for the drift with a late, hard throttle cut that comes back at 4 a second. The cut is a crude, late form of Laurense's "slow down when outside the line". This is the concrete target for the coupled controller (item 3): trim speed **before** the apex from the predicted centre-of-percussion error and the measured front authority, instead of lifting after the drift. It is distinct from C1 (speed-up only, rejected) and from the H.113 lock limit.

### Evening item 6: qualifying opportunity budget from repeatable executions (2026-12-21)

552 flying laps of 18 L sessions on the qualifying base (learn-high 1.20, 18-21 Dec; `budget.py`, scratch), 11 fixed segments (0-4700 m).
- Pooled, segment times correlate +0.5 to +0.9 with each other: a lap-level factor (event, tyre state, variant) dominates, so pooled "best sectors" would be fiction.
- With session means removed, the median-to-p10 gap per segment sums to **0.213 s** (largest: 2900-3500 m 0.052, 2400-2900 m 0.032, 900-1330 m 0.029, 0-560 m 0.030). Adjacent residuals are positively correlated or uncorrelated (no segment buys its time from the next), so the p10 executions are compatible, but the early segments move together (+0.84 to +0.95, the tyres warming along the lap).
- Reading: driving every segment at its own repeatable p10 would take the median lap to about 1:45.8, not to 1:45.593. Consistency alone does not reach the pole; at least 0.2 s must come from a mechanism that moves the distribution, most usefully at 2400-3500 m (the 2625 m weave and the 3140 m chicane), which also hold the largest ease withholding (0.51-0.54 throttle-s a lap) and steering feedback (|fb| about 1.0).

### Evening item 1, causal pass: steering authority by phase from a random perturbation (2026-12-21)

`--optimum-steer-dither 0.015` (2e7984a): a random -0.015/0/+0.015 offset held 0.15-0.40 s on the tracker's command, two 13-lap practices at 50 L (20261221_170154, _172232; both stopped at 3 off-tracks after 9 and 8 laps, 5 of the 6 at x -510, and laps 4-7 0.1-0.4 s slower than the base: the perturbation costs safety and is for identification only). Since the offset is independent of the car's state, its regression coefficient is the closed-loop causal effect of that steering change (`dith.py`, scratch). Velocity-heading change 0.25 s later, per unit steer (magnitudes, rad):

| phase | lock < 0.10 | 0.10-0.18 | > 0.18 |
|---|---|---|---|
| braking | 0.157 ± 0.013 | 0.147 ± 0.028 | 0.118 ± 0.032 |
| first 0.4 s after brake release | 0.405 ± 0.088 | 0.027 ± 0.067 | 0.044 ± 0.049 |
| maintenance throttle (0.1-0.6) | 0.443 ± 0.076 | 0.175 ± 0.072 | 0.148 ± 0.027 |
| exit (throttle > 0.6) | 0.120 ± 0.004 | 0.034 ± 0.022 | 0.081 ± 0.027 |

- Under braking the loaded front keeps about 75 % of its turning effect at high lock.
- Just after the release, with lock on, extra steering produces almost no heading change: the front-authority collapse the review predicted. At part throttle with lock it keeps a third.
- Caveats: phases differ in speed (braking is faster, which raises its kinematic gain), lock bins mix corner types, and 17 laps is a small sample; the release-phase collapse (about tenfold) is larger than speed explains.

Consequence: moving useful lock into the braking phase is physically plausible on this car, and the steering added after the release is mostly wasted (it is where the tracker's feedback grows during the drift in item 5). Next: `--optimum-brake-lead` (2615871), a feedforward lead active only while the driver's own brake is on, tested on alternate laps after 4 learning laps with a manipulation check first (heading at fixed gates before the release).

### Correction to the causal authority pass (2026-12-21, after the strategic perspective)

The table above and its consequence are **withdrawn**. Two faults in `dith.py`: each 100 Hz sample was counted as independent (standard errors several times too small), and the lock bins used the applied steering, which contains the random offset (selection by the treatment). Redone (`dithb.py`, scratch): bins on the steering minus the offset, errors from resampling 21 whole laps. Heading change 0.25 s later per unit steer:

| phase | lock < 0.10 | 0.10-0.18 | > 0.18 |
|---|---|---|---|
| braking | 0.218 ± 0.050 | 0.063 ± 0.087 | 0.004 ± 0.084 |
| after release | 0.437 ± 0.226 | 0.054 ± 0.156 | 0.050 ± 0.128 |
| maintenance | 0.396 ± 0.390 | 0.288 ± 0.133 | 0.126 ± 0.082 |
| exit | 0.124 ± 0.014 | 0.063 ± 0.058 | -0.031 ± 0.061 |

- Resolved: extra steering turns the car at low lock while braking and on the exit.
- Not resolved: any difference between phases at higher lock (release minus braking, lock > 0.18: +0.046 ± 0.144). "Braking keeps 75 %, release near none" does not hold. The result is sensitive to the binning (braking high lock 0.118 before, 0.004 now; the offset reaches the wheel with a lag, so neither binning is exact).
- Cost of resolving it this way: a difference of 0.1 at 3 SE needs about nine times the data, with off-tracks. A cheaper design would offset only when lock is above 0.10, with a larger amplitude there.
- `--optimum-brake-lead` (queued) loses this premise. It stays as a direct intervention on early rotation, judged only by its own manipulation check and corner times.

## Strategic perspective (user, 2026-12-21 evening): how broad are the closures?

Not a plan; read as a check on method. First use, the recent closures by what the evidence supports:

| direction | what the evidence supports |
|---|---|
| Factorial line x speed shape, 2095 m | those two changes cost time and add; early rotation **not manipulated** |
| Inverse steering residual (`ffres.py`) | **wrong formulation**; forward model untested |
| Laurense-Gerdes speed-up only (C1) | that half rejected as built; coupled allocation **untested** |
| Lock limit H.113/H.114 | rejected as built (steering half only, fixed grip levels) |
| K26 earlier wide lift | rejected at 0.3 s as tested |
| Passive front-authority replay; passive rotation timing | **measurement insufficient** (phase and variant confounding) |
| Hand-back blend HB1/HB2 | **not manipulated** (provocations unmatched) |
| Scrub energy | **measurement insufficient** |
| Perturbation authority by phase | **measurement insufficient** (above) |
| Gear-cache refresh (queue 43) | no effect at the screen used |
| Curved-ribbon geometry | exhausted for lap time (0.001 s) |

Of these, the untested ones with a mechanism are the coupled steering-speed allocation and a forward response model. Both need causal data on what steering and pedals do near the limit, so the perturbation design is the step they share.

### Brake lead result: rejected, cancelled by the path feedback (2026-12-21)

`--optimum-brake-lead 0.15` (2615871), alternate laps after 4 learning laps, 2 practices at 50 L (20261221_174234, _180909; 9 off-laps, 7 on-laps). Every corner time was slower on the lead laps (+0.01 to +0.36 s where resolved, one corner void), laps 106.9-109.3 s against 106.4-106.9 s (one incident lap apart). Manipulation check (`path.py`, scratch; the optimum log's path error): 10-50 m before the apex the car ran 0.3-0.9 m further **inside** the line at 470, 1175, 2095 and 3885 m, the path feedback steered back out (command -0.04 to -0.10), and heading change before the apex did not increase. The lead reached the car and was undone by the tracker.

Reading: while the tracker holds a line closely, velocity heading against distance is the line's heading. Lock that turns the velocity earlier moves the car off the line, and the feedback removes it. So "earlier useful rotation" in velocity heading is a property of the reference line (or of a phase where the feedback is deliberately relaxed), not of steering timing on a fixed line. What steering timing can still change on a fixed line is the body's yaw against the velocity (sideslip).

### Two corrections to the evening entries (2026-12-21)

- `opt_ff`/`opt_fb` in the full log are the **pedal** controller's feedforward and feedback (from `optlog`), not the steering's.
- Item 5 (apex paradox): "feedback steer grows to 1.14 against 0.86" was the speed controller seeing the car under plan. Checked with the path error from the optimum log: cell C ran 0.44 and 0.36 m wider than A at 25 and 55 m past the corner point (A 0.81 m outside at 55 m, C 1.17 m, past the 1.0 m wide lift). The chain (drift wide, wide-lift cut) holds; the steering numbers did not.
- Item 6 (budget): "steering feedback |fb| about 1.0" at 2400-3500 m is the pedal feedback, a speed deficit, not steering effort. The segment budget itself does not use it.

### Throttle trims at lock: no path gain, a clear speed cost (2026-12-21, randomised)

Four sessions (183638, 190308, 192942, 195541; 52 flying laps), `--optimum-throttle-dither 0.25`: while the steering command was over 0.10 and the car was on the throttle, half of the random 0.3-0.6 s holds took 25 % off the throttle. 1097 control and 1139 trimmed holds, state read at the hold's start; errors by whole-lap resampling.

- Manipulation check: the throttle moved as asked (duty -0.134 ± 0.009 against control).
- Speed: -0.48 ± 0.05 m/s after 0.5 s, -0.39 ± 0.09 after 1.0 s.
- Distance outward from the line: -0.01 ± 0.02 m after 0.5 s, +0.02 ± 0.04 m after 1.0 s. No gain at high lock (0.00 ± 0.02), while drifting outward (+0.015 ± 0.02), or both (0.00 ± 0.02).
- Outside the line by more than 0.3 m at the start: -0.05 ± 0.07 m (330 holds, not resolved).

Reading: within this closed loop a 25 % trim at lock is not a way to bring the car back to the line; it only costs speed. Not tested: a full lift, trail braking, and states well outside the line (too few). So a coupled controller whose action is a moderate throttle trim is not built. The reverse question is open and is where lap time could be: if this much throttle does not change the path, more throttle at lock may be free. Next instrument: the same random holds adding 0.20 of throttle (`--optimum-throttle-dither -0.20`), judged on path, rear grip, yaw and speed. At lock the pedal law asks 0.92 of full throttle on average and the car gets 0.69 (the K9 cap, the slip governor and the K18 ease take the rest).

### Correction: several evening analyses read sideslip as heading (2026-12-21, late)

The full log's `vx`, `vz` are **car-local** velocities (the driver uses their angle as the sideslip). `fwd.py`, `dith.py`, `dithb.py` and `leadana.py` took `atan2(vx, vz)` as the velocity heading over the track, so they measured sideslip change. World heading has to come from `x`, `z` (or yaw plus sideslip). Redone (`fwd3.py`, `dithc.py`, `leadana2.py`, scratch; heading rate against yaw rate 0.94-0.95):

- **Passive pass (evening item 1): withdrawn and redone.** "Steering gain 0.002-0.008, negative after release, about 20 times too small" was the wrong variable, and the closed-loop explanation of it falls with it. A forward model of heading change with the next steering, throttle and brake as inputs, fitted on 107 passive sessions, beats persistence on 8 held-out sessions by 17 % at 0.1 s, 30 % at 0.25 s and 43 % at 0.5 s.
- **Its action effect against the randomised offsets** (0.25 s, per unit of steering that actually reached the wheel; the tracker takes back 60-70 % of an offset at low lock): exit at low lock, model 0.28, randomised 0.30 (± 0.2); braking at low lock 0.33 against 0.12 (± 0.36). At lock above 0.1 the model gives 0.11-0.16 where the offsets give 0.32-0.46 (± 0.2-0.35): the model may understate authority at lock (its saturation terms), not resolved. So it is not yet a model to choose actions with near the limit.
- **Perturbation authority by phase:** with world heading, per unit offset 0.25 s later only low lock is resolved (braking 0.41 ± 0.11, exit 0.233 ± 0.034); at higher lock errors are 0.35-0.8. "Measurement insufficient" stands, more so.
- **Brake lead:** the check holds with world heading. Heading turned from 100 to 20 m before the apex, off / on: 470 m 23.5 / 23.7 deg, 1175 m 8.9 / 6.0, 2095 m 18.3 / 18.5, 3885 m 26.0 / 24.6. No earlier turning.
- Not affected: the throttle-trim result (path error, speed, duty), the segment budget, the apex chain, the rotation-timing pass (it used `x`, `z`).

Added after the correction above (world heading, plus rear measures): the trim does act, on the rear. Over 0.5 s the lower rear grip reading rose 0.068 ± 0.006 (control change -0.026), and over 1 s the largest sideslip fell 0.37 ± 0.06 deg and the share of holds passing 6 deg fell 2.6 ± 0.9 points (from 7.3 %). Path heading turned did not change (-0.002 ± 0.002 rad of 0.18). So at lock the throttle trades speed against rear slide, not against the path. For the addition sessions the measure to watch is therefore sideslip and incidents.

### Throttle added at lock: speed, at the price of path and rear (2026-12-21, randomised)

Four sessions (202833, 205503, 210000, 212628; 40 flying laps), `--optimum-throttle-dither -0.20` (0.20 added, capped at full). Session 205503 spun on its first flying lap (3885 m exit, 2nd gear, high lock: a boost hold with the duty going 0.42 to 1.00 in under a second, then 35 deg of sideslip).

- Where a limiter held the throttle more than 0.1 under the pedal law: +0.45 ± 0.12 m/s at 0.5 s, 0.14 ± 0.09 m farther out at 1 s, share of holds passing 6 deg of sideslip +6.0 ± 2.8 points (from 14 %). Where none did, the addition changed nothing (there was little to add).
- Held by the **K9 unwind cap**: +0.53 ± 0.12 m/s, but 0.23 ± 0.07 m farther out (gear 3+: 0.35 ± 0.10 m, on top of a 0.85 m drift already running) and the slide share +8 ± 3 points (gear 2: max sideslip +0.4 ± 0.2 deg).
- Held by the K18 ease: +0.26 ± 0.17 m/s, nothing else resolved (105 holds).

Reading: the throttle the limiters keep back at lock is not free. The K9 cap is doing work: more throttle there pushes the car out in the higher gears and slides it in 2nd. With the trim result this is a trade of speed against margin on both sides, and no sign that the present level is far from a good one. No limiter change is made. Instrumented laps (106.5-108 s on 50 L) are not lap-time evidence.

### Per-corner speed trial: design (2026-12-21, night)

Question: is the learned speed level right, corner by corner? The learner raises a section's factor on grip and error signals, not on time. `--optimum-speed-trial SEED 0.02` (c1046ba): after 5 learning laps the factors are frozen and each of the ten corners of the plan (470, 660, 1175, 1480, 2095, 2615, 3140, 3885, 4005, 4525 m; regions from the fastest point before to the fastest point after) is driven at its planned speed times 1.02 or 0.98, drawn at random, with the next lap mirrored. Four sessions of 13 laps at 50 L, seeds 1 to 4: up to 16 pairs. Judged within pairs (`spana.py`, scratch): own region time, the next region's time (downstream cost), and the minimum speed as the manipulation check. Instrumented laps are not lap-time evidence.

Decision rule, set before the data: a corner is a candidate for a change only if own + next region moves by more than 3 SE; an online time-based learner is worth building only if at least one corner does. A screen that resolves none says the level is within about ±2 % of flat for time, to the precision stated.

### Per-corner speed trial: result (four 13-lap sessions, 2026-12-21)

Sessions 20261221_215644, 222314, 224711, 231250 (50 L, factors fixed after lap 5, amplitude 0.02), 15 mirrored lap pairs. Effect of +2 % planned speed in one corner region, regression on own, previous and next region signs, seconds, ± 1 SE:

| Corner (m) | pairs | minimum speed (m/s) | own region | own + next region |
|---|---|---|---|---|
| 470 | 15 | +0.56 | −0.119 ± 0.004 | −0.081 ± 0.018 |
| 660 | 13 | +1.35 | −0.078 ± 0.016 | −0.065 ± 0.016 |
| 1175 | 13 | −0.02 | +0.027 ± 0.007 | +0.034 ± 0.009 |
| 1480 | 14 | +0.07 | −0.131 ± 0.002 | −0.144 ± 0.006 |
| 2095 | 14 | −0.30 | +0.023 ± 0.006 | +0.006 ± 0.018 |
| 2615 | 9 | +0.22 | −0.094 ± 0.018 | −0.095 ± 0.023 |
| 3140 | 13 | +0.52 | −0.104 ± 0.007 | −0.104 ± 0.008 |
| 3885 | 13 | −0.03 | −0.062 ± 0.003 | −0.058 ± 0.006 |
| 4005 | 13 | +0.48 | −0.001 ± 0.004 | −0.037 ± 0.073 |
| 4525 | 10 | −0.01 | +0.126 ± 0.067 | +0.180 ± 0.075 |

- **Decision rule met:** six corners gain and one loses by more than 3 SE, so the level of the planned speed is not within ±2 % of flat. The unchanged learner (front grip and sustained grip per 250 m) leaves this on the table.
- **Where (10 m bins):** the gain is in braking and up to the minimum (about +1 m/s in the braking zones). At 1175, 2095 and 4525 the faster entry is paid back on the exit (−0.4 to −1.3 m/s after the minimum, less duty), which is why the sign differs by corner.
- **Limits.** Lap pairs with a region time more than 0.8 s from the median were left out, so the numbers are for laps without an incident. Most section factors had stopped moving at lap 5; the sections at 1500 and 3000 m were still rising. The sum of the separate effects (about 0.57 s) assumes they add, which is not shown.
- **Risk.** Every off-track in the trial laps (six events at 2520–2545 m, two at 727–845 m) came on a lap with its own region 2 % *slower*; three sessions stopped on three off-tracks, against none in the first five laps of each. Slower is not safer at these two places; the mechanism is not identified.

**Next (stated before the run): do the effects add?** `--optimum-speed-pattern uudu0uuu00 0.02 FIRST`: after lap 5, alternate between the measured pattern (470, 660, 1480, 2615, 3140, 3885 faster; 1175 slower; 2095, 4005, 4525 unchanged) and the flat plan, four sessions with the starting lap alternated. This is a diagnostic: the pattern is not a stored setting of the driver. An online per-corner time learner is built if the paired lap-time gain is at least 0.2 s with at least 3 SE and the pattern laps are not off the track more often than the flat ones.

### Speed pattern check: the effects add (four 13-lap sessions, 2026-12-21/22)

Sessions 20261221_234033, 20261222_000652, 003327, 010001, pattern `uudu0uuu00` 0.02 against the flat plan on alternate laps after lap 5.

- **Lap time:** the pattern lap was faster than the neighbouring flat lap in 16 of 16 pairs, median 0.38 s. The 14 pairs without an incident: 0.51 ± 0.08 s. The two other pairs had an incident on the flat lap (−9.4 and −15.8 s).
- **Off-tracks:** none in 16 pattern laps, 2 in 16 flat laps.
- **By region (s, pattern minus flat):** 470 −0.110, 660 −0.034, 1175 **+0.066**, 1480 −0.129, 2095 −0.010, 2615 −0.178, 3140 −0.092, 3885 −0.024, 4005 −0.004, 4525 +0.006; sum −0.51, against 0.57 predicted.
- **Curvature at 1175:** +2 % cost time in the trial and −2 % costs time here, so the response there has its best near the unchanged plan. A fixed up/down setting is the wrong shape; a learner has to step and measure again.

Both stated conditions are met, so the learner is built.

### Per-corner time learner (design)

`--optimum-time-learn DELTA STEP`, event-scoped, no stored map. After `--optimum-learn-laps` the learned section factors are fixed and the laps come in mirrored pairs: every corner region is driven at its multiplier × (1 ± DELTA). After a pair, a corner whose own region was faster with the higher speed by more than 0.01 s steps its multiplier up by STEP, slower steps it down; bounds 0.96–1.04. A difference over 0.5 s is an incident: the corner steps down if the faster-planned lap was the slow one, and is left alone otherwise. The multipliers go into the event memory and qualifying starts with them, without the perturbation.

Replayed on the trial data, six pairs settle the sign of about 6.5 of the 7 corners that matter; 13 practice laps on 50 L hold 5 factor laps and 4 pairs.

**First event pair (2026-12-22), protocol corrected.** A 13-lap practice (5 factor laps, 4 pairs) voided both first events, control (20261222_012928) and learner (015500), on three off-tracks from lap 10 on; the standing protocol is a 10-lap practice. Most of the off-tracks are the exit at about 2660 m, where the base driver weaves under throttle. The comparison therefore uses the 10-lap practice in both arms; the learner freezes the section factors after lap 4 and takes three pairs. Its first two pairs moved the multipliers in the directions the trial had found.

**Learner events so far (2026-12-22).** Control: 20261222_021815 (13-lap practice) and 033656 (10-lap) qualified clean, median flying lap after the first 1:46.0 and 1:45.9. Learner: 031459 took three pairs without an off-track, but its qualifying sessions crashed on a bug of mine (section factors used before they exist; fixed, da9470e), so it gives no lap time. 042836 left the track at the exit of the 4525 m corner on lap 6, with that corner 2 % faster, and the recovery then failed to get the car moving; the first learner event (13 laps) left the track at the same place, also on a faster lap. The upward probe at 4525 m costs reliability; this counts against the learner in the guardrail.

**Slide rule added (2026-12-22).** The second learner retry (20261222_053402) stopped at the same place. On every lap with the 4525 m corner 2 % faster, the rear let go under trail braking and the car snapped to 6–41° of sideslip at the exit (12 sessions, 24 laps: median 11.6°, 88 % over 7°). On normal laps each corner's peak stays near or under 8° (90th percentile; 61–81 laps per corner). The same signal is high on *slower* laps at 660 and 2615 m, where the trial's off-tracks were. So the learner now reads it: a probe lap with more than 9° in a corner steps that corner 0.01 away from that side and does not probe that side again. The probe is also reduced to 1.5 %. The first probe at a fragile corner still happens, so the risk is reduced, not removed. 20261222_015500, 042836 and 053402 count against the learner.

**First qualified learner event (20261222_055230, 3 pairs, 1.5 % probe).** Practice was clean; the slide rule closed the slower side at 660 m and the faster side at the 4525 m corner. Multipliers 1.03 1.02 1.01 1.03 0.99 1.03 1.03 1.03 1.00 1.01. First qualifying session: 1:45.9, 1:45.9, 1:45.9, the same as the controls. **Design fault:** the learner froze the section factors after lap 4, while the control's kept learning to lap 10 (the 1500 m section 1.08 against 1.17, 3000 m 1.05 against 1.12), which gave back what the multipliers gained. Where the plan was higher than the control's, the car was faster (470 m: −0.09 s); at 3140 m the plan minimum was 0.8 m/s lower. Next: factors learn for the full 10 laps as in the control, and the time learner runs beside them from lap 5 (`--optimum-time-learn-from`). The factor drift adds noise to a pair, not a direction, because the signs are random.

**That learner event, all three sessions (2026-12-22).** Flying laps after the first, driver's clock: 1:45.9 1:45.9 1:45.9 / 1:45.9 1:45.7 **1:45.58** / 1:45.9 1:45.8 **1:45.63**; no track-limit breaches. Event mean 1:45.81, against control events of 1:46.03, 1:45.90 and 1:45.93. It is one event, so it decides nothing under the pass rule.

**The 1:45.58 lap is not shown to beat the pole (1:45.593).** The 0.013 s margin is inside the resolution of the driver's clock (a sample about every 0.023 s). Summing the game's time steps also ranks it as the fastest lap, but cannot settle a margin that small. Every lap time recorded so far is the driver's clock. From now on each lap record also holds `game_time`, the difference of the lap-start times the game publishes (telemetry offset 8).

**Next design (stated before the run):** section factors learn for 10 laps as in the control; the time learner's pairs start after lap 4 (`--optimum-time-learn-from 4`, three pairs, 1.5 % probe). Two matched events a side, then the pass rule.

**Improved design, first event (20261222_064530, 2026-12-22).** Practice clean over 10 laps; three pairs; the slide rule closed the faster side at the 4525 m corner and the slower side at 660 m. Multipliers 1.03 1.01 1.00 1.03 0.99 1.03 1.03 1.03 1.00 1.00. Qualifying, game time, flying laps after the first: 1:45.82 1:45.71 **1:45.66** / 1:45.83 1:45.75 1:45.74 / 1:45.85 1:45.70 1:45.75. Event mean **1:45.76** (first written here as 1:45.67, an adding error), against about 1:45.9 for the control events; no track-limit breaches. One event; the pass rule needs matched events.

**Matched events, first 2+2 (2026-12-22).** Learner (L) and control (C) in turn, 10-lap practice, three qualifying sessions of four laps on 18 L; game time, flying laps after the first (nine an event).

| Event | Sessions | Mean | Best |
|---|---|---|---|
| L1 | 070622, 071625, 072627 | 1:45.76 | 1:45.66 |
| C2 | 075737, 080738, 081740 | 1:46.01 | 1:45.84 |
| L2 | 084847, 085850, 090854 | 1:45.86 | 1:45.76 |
| C3 | 094002, 095003, 100006 | 1:45.97 | 1:45.76 |

No track-limit breaches, no unclean lap; both learner practices ran 10 laps without an off-track. Gain 0.18 s (L mean 1:45.81, C mean 1:45.99); both learner events beat the control mean. Standard errors from event means: **3.3** with the two controls (the method used for earlier queues), **2.6** taking the events as matched pairs, **2.8** against all five control events of the day, 2.1 with the historic event spread of 0.09 s. Two events a side give a weak error estimate, so this is **not yet adopted**: two more matched pairs run, with the candidate unchanged. Race pace at 50 L is not yet measured.

## Review of 2026-12-22: exploiting the time learner (integration)

Accepted as the order of work: finish the running comparison with the candidate unchanged; then race pace; then the learner's own faults; then where else the gain can come from; architecture (governor, contextual models, CasADi) only when the learner is used up. A clean lap under 1:45.593, pole pace over a session and acceptance of the driver are three separate statements. Offline results from the logs, taken while the comparison ran:

- **Downstream credit** (31 randomised lap pairs, 10 sessions; effect of +1 % at one corner on its own region, the braking region before it and the regions after). Where an effect is resolved, the own-region credit has the sign of the total. 470 m is overstated (−0.056 own, −0.034 ± 0.015 with neighbours); 4005 m may carry a gain into the next corner that the learner does not see (−0.034 ± 0.031, not resolved). The neighbour-inclusive total is 2–4 times noisier, too noisy for three pairs. **No change to the learner's objective now.**
- **Seed:** every learner event used seed 1, so all of them drove the same sign sequence, and the resampled fit cannot separate some neighbours. The 2+2 result covers one exploration history. To add: a seed option, different seeds and pair orders between events.
- **Clock:** within a lap the driver's clock follows the game's timer to 0.002 s (residual standard deviation in 8 s windows; `game_dt` wraps at 0.502 s). Region timing noise is far below the 0.01 s threshold. **No change.**
- **One-sided probe (fault, confirmed in the code):** after a slide closes one side, a pair compares the unchanged speed with one probe, but `lap_end` still divides by the two-sided distance, so the effect is counted at half. To fix: divide by the difference of the two probes actually driven.
- **Probe bounds:** 0.96–1.04 bounds the learned multiplier only; a probe can reach 1.056. Qualifying drives the learned value, so at most 1.04. Intended; to be said in the code.
- **Factor learner beside it:** the section factors rise about 1 % a lap in two sections during the pairs. With random signs that is noise; with the fixed seed it is a bias (two of three pairs have 1480 m's first lap faster). To fix: hold the applied factors within a pair and let the learner's update take effect at the next pair.
- **Slower probes and slides (answered):** the slide on a slower probe follows a faster previous corner. At 660 m: over 9° on 12 of 13 laps with 470 m faster and 660 m slower, on 0 of 51 other laps. At 2615 m: 57 % against 8–14 %. The requested speed steps down between the two regions and the driver brakes hard on arrival. At 4525 m the slide follows the corner's own faster speed. So slower is not safer, and the slide rule closes the slower side of the wrong corner. To try: spread the change between corner multipliers over about 150 m instead of 50 m, and do not close a slower side when the corner before was faster.
- **Where the gain is:** braking and up to the minimum; 1175, 2095 and 4525 m lose on the exit. Separate approach and exit multipliers would double the unknowns for three pairs, so they wait until there is a way to get more pairs.

**Gear at 3140 m: a knife-edge worth 0.17 s (2026-12-22).** The driver takes a lower gear for a corner only if the plan would stay in it at least 1.5 s (`--optimum-gear-stay`). At 3140 m the planned stay in 2nd is 1.53–1.58 s, and the choice is made once a session from the lap-1 plan, so small differences in the plan decide it. Same control driver, 2950–3560 m: **2nd gear 13.01–13.14 s (4 sessions), 3rd gear 13.22–13.39 s (5 sessions)**. All six sessions of the two improved-learner events took 3rd (its faster plan shortens the stay), as did one whole control event (1:46.07). So the running comparison understates the learner and adds noise to the controls. The driver's own estimate of 2nd's gain (0.196 s) agrees with the measurement; the stay rule overrides it. No other corner is near the cut-off (the next planned stay is 2.16 s). Next: `--optimum-gear-stay 1.3` in both arms, as a new base.

Also from the same traces: over two learner events against two controls, 470 m −0.135 s, 1480 m −0.111, 2615 m −0.086, 3885 m −0.052, 3140 m +0.104 (the gear); and the section factors at 1500 and 3000 m ended 2–3 % lower in learner events (1.15 and 1.10 against 1.17 and 1.13 in both pairs): the time learner's probes change what the factor learner sees.

**Third matched pair (2026-12-22): the learner's practice voided.** 20261222_110215: the last corner spun again on lap 10, with a faster probe there (lap 11 line in the log), and the lap took 134 s with a track limit; no qualifying. The improved learner now has two usable practices in three, the 10-lap control practices all. This counts against the candidate under the guardrail, so **the candidate as run is not adopted**, whatever the lap times.

The warning was in the data: at the last corner sideslip peaks at about 6–7.5° on laps that are not faster there, and every learner session had a faster lap at 8.2–9.7° before any spin, below the 9° limit. **Next version (tested on a scratch copy, applied when no session runs):** the faster side closes at the corner's own normal peak + 1.5° (between 7.5° and 9°); a slide on a slower probe after a faster corner closes nothing; the pair effect is divided by the probes actually driven; corner multipliers blend over 150 m; the section factors are held within a pair; `--optimum-time-seed`. The base for both arms gets `--optimum-gear-stay 1.3`.

**Verdict on the learner as first built (version 2, 2026-12-22).** Game time, flying laps after the first:

| Event | Mean | Best | Gear at 3140 m |
|---|---|---|---|
| L1 070622–072627 | 1:45.76 | 1:45.66 | 3rd |
| C2 075737–081740 | 1:46.01 | 1:45.84 | 2nd, 2nd, 3rd |
| L2 084847–090854 | 1:45.86 | 1:45.76 | 3rd |
| C3 094002–100006 | 1:45.97 | 1:45.76 | 2nd, 3rd, 2nd |
| C4 103152–105157 | 1:46.07 | 1:46.00 | 3rd |
| C5 114437–120441 | 1:45.94 | 1:45.86 | 2nd |
| L3 123550–125556 | 1:45.81 | **1:45.645** | 3rd |

Learner 1:45.81, control 1:46.00: **0.19 s**, 4.6 standard errors from event means unpaired, 3.7 over the three matched pairs; every learner event beats the control mean, with no track-limit breach in qualifying. **Not adopted:** one of the four learner practices voided on a spin at the last corner (110215), so the reliability guardrail fails. The learner always had 3rd gear at 3140 m, so its gain at equal gear is larger than the table shows. No lap is under 1:45.593; the closest is 0.05 s off.

**Learning rules on a synthetic track (offline, 2026-12-22).** Per-corner slopes and pair noise from the 31 randomised pairs, an assumed curvature, 6 % outlier laps, 3000 trials. Three pairs: current fixed step 0.40 s; pooled posterior of each corner's slope with a step capped at 2 % 0.44 s, with wrong-way steps 7 % against 10 %; a smaller probe (1 %) 0.38 s. Six pairs: 0.46 against 0.47 s. The pooled rule is slightly better and safer, by less than a few events can resolve. **Not adopted now**; it goes with the next bundle that needs a game test. The synthetic gains are larger than the game's, as expected from its assumed curvature and additivity.

## Second review of 2026-12-22 (through 58a944a): integration

Order accepted: finish the revised learner against the gear-stay 1.3 base; confirm the gear effect in play; then safety, transitions, probe design and exit-state value only where the events ask for them. Failed practices keep counting against reliability.

- **Gear in play (first events):** every session of both arms took 2nd at 3140 m with the 1.3 s cut-off; the control's 2950–3560 m is 13.07–13.17 s (3rd gear before: 13.19–13.39). The manipulation works.
- **Economic gear choice:** agreed in principle. The driver already estimates the lower gear's time gain (`corner_gain`, 0.196 s at 3140 m, measured about 0.17 s); the 1.5 s stay rule pre-empts it. A later change would let that estimate decide inside a band of planned stays, keeping the hysteresis. No other corner of the current plans is in such a band, so it is not urgent.
- **Predictive safety at the last corner:** spun and passed faster laps are alike until about 4540 m (same speed, braking, rear grip, sideslip), about 15 m before the slide; then the spun laps take a harder rear load hit on the exit kerbs (16.5 against 14.2 kN). Every lap uses those kerbs. There is no upstream state to act on, and the existing `SlipWarning` also fired on 11 of 16 faster laps that got through. So the guard stays on the probe side: do not ask for more speed where the corner already runs near its sideslip limit.
- **Feasible transitions:** a 3 % step between neighbouring corners adds at most 1.0 m/s² of deceleration with the 150 m blend (2.7 at 50 m), against about 13 m/s² of braking. No w = v² pass now.
- **Learner audit, found and fixed on a scratch copy (tests pass):** the step-down exemption read this lap's last corner for the first corner instead of the previous lap's (now the previous lap's multipliers, and the requested speed step, not the sign, decides); slides entered each corner's normal sideslip (excluded); the applied multipliers are now logged per lap. Mid-pair changes: the slid corner's time is already unused, and neighbours only share the blended edges. To apply when no session runs.
- **Probe design:** the own-region estimate hardly depends on the other corners, so balanced or sparse designs add little for it; their one use (keeping coupled corners from opposite signs) is covered by the blend. Revisit if pairs increase.
- **Exit-state value:** exit speed at a region boundary explains little of the next region's time (residual sd −12 % at best, −0.045 s per m/s; about 590 laps, held out by session). Not worth building.
- **50 L to 18 L transfer:** in qualifying the first learner gained where its multipliers raised the plan (470, 1480, 2615, 3885 m); the exceptions were the gear. No separate practice-fuel test.

**Revised learner against the gear-stay 1.3 base (2026-12-22, 13:00 to 15:55).**

| Event | Mean (flying laps 2–4, game time) | Best | Practice |
|---|---|---|---|
| Control 132811–134814 | 1:45.93 | 1:45.85 | clean |
| Learner seed 2, 141923–143927 | **1:45.68** | **1:45.617** | clean |
| Control 151037–153046 | 1:45.91 | 1:45.80 | clean |
| Learner seed 3, 154116 | — | — | voided, lap 7 |

The seed-3 practice voided on a rear slide under braking at about 2547 m (sideslip 3° growing to 19°, 3rd gear) on a slower probe (2615 m and 2095 m both slower, so no step down); the other off-track was in the recovery. This is where the speed trial's six off-tracks on slower laps were, so it is that corner's own slower side, not only the step. **Not adopted:** one practice of two voided. The audit fixes are applied (`edeed5a`). Next: two learner events with a 1 % probe (seeds 4 and 5) in turn with controls.

**Smaller probe (1 %, seed 4, 20261222_160000): voided too.** The exit weave near 2660 m on lap 10, on a faster probe with the 2615 m multiplier at 1.03. Two of the last three learner practices have voided, against none of the 10-lap controls. The smaller probe does not remove the risk: the multipliers keep climbing in corners with little sideslip room. The queue was ended after the running control event.

**Braking slide near 2547 m (708 laps).** Over 12° after 2450 m: 1.5 % of laps with the plain plan, 9 % with 2095 and 2615 m both slower, 44 % (4 of 9) with 2095 faster and 2615 slower, 0 of 44 with the other combinations. A base weakness that a step down between two corners makes much worse.

**Next version (tested on a copy):** no probed lap steps down more than 1.5 probes between neighbouring corners; each corner's requested speed is capped, probe included, at 1 % above nominal for each 1.5° between its normal sideslip peak and 9° (about +1.3 % at 2615 m, +1.9 % at 4525 m, +3.7 % at 1480 m); the pair effect is divided by the speeds actually asked for.

## Plan review (2026-12-22, user request)

**What was lost.** About 3.5 of 17 driving hours went on voided or confounded runs. Learner practices failed 5 of 12 (10-lap); control practices 0 of 9.

| Mistake | Cost | Check that would have caught it |
|---|---|---|
| Practice lengthened to 13 laps, against the standing 10 | 2 events voided | keep the protocol unless data says why |
| Learner's qualifying path never run before a queue | 3 qualifying sessions crashed | short session first |
| Section factors frozen at lap 4 | 1 event confounded | the factor curve was in the logs |
| Gear choice at 3140 m not looked at | 8 events partly confounded | the gear column was in the logs |
| Learner built although the speed trial had stopped 3 of 4 sessions on off-tracks | reliability became the blocker late | count failures of the experiment behind a design |
| Each new safety rule judged by one or two events | 5 versions, none decided | with about 4 failures in 10, one clean event says almost nothing |
| New rules started without replaying past failures | a queue started that would still allow 2 of 6 | `gtr2-learner-replay.py` |
| Full events while the question was practice reliability | qualifying and control time spent on a learner not yet viable | practice-only screen |

**Replay of the six voided practices with the current rules at a 1 % probe:** four would now be asked at or below the plain plan, two at about 1 % above it. 154116 (braking slide at 2547 m) happened at essentially the plain speed: the base driver's own weakness. The replay feeds laps driven under older rules, so it screens rather than predicts.

**Capped learner, matched events (2026-12-22, 16:00 to 19:47).** Flying laps 2 to 4, game time.

| Event | Mean | Best |
|---|---|---|
| Control 182602–184605 | 1:45.968 | 1:45.917 |
| Seed 4, 173407–175410 | **1:45.528** | **1:45.417** |
| Seed 5, 191714–193719 | 1:45.767 | 1:45.631 |

Against four counted controls (mean 1:45.941): gain 0.29 s at 2.4 standard errors (separate variances), undecided; a third pair runs. All learner
practices here drove their laps. The event-to-event spread of the learner (0.24 s between seeds 4 and 5) is large beside the control's (0.06 s
range): what one practice learns depends on its exploration.

**Where seeds 4 and 5 differ (offline, the same evening).** Per corner region, controls repeat to 0.002 to 0.02 s. Both seeds gained at 470, 1480 and
3140 m; seed 5 lost its margin mainly at 2095 m (+0.05 s) and 2615 m (+0.03 s), where a slide had stepped the multiplier below nominal. The 2095 m
slide was marginal (8.8 degrees at about nominal speed, a lap with raised sideslip in several corners; the base driver is over 7.5 degrees there on
25 % of 88 laps, over 8.5 on none). Left unchanged until the comparison is decided. Replayed on a scratch copy: a normal taken from the last three
normal laps (or a limit raised by the lap's other corners) asks the same at all six failed practices and keeps seed 5's 2095 and 2615 m one step
higher; for the next learner version.

**Third pair and verdict (2026-12-22, 19:48 to 21:30).** Control 200923–202928 1:46.022; seed 6, 210035–212039, 1:45.666 (best 1:45.538, a second
clean lap under the pole). Three learner events against five controls: 0.30 s at 4.2 standard errors, every learner event under the control mean: the
pass rule is met. Race pace next.

**Race run and adoption (2026-12-22, 21:31 to 22:54).** One event each, 10 laps on 50 L after practice. Laps 2 to 10: L.86 1:46.313, candidate (seed
7) 1:46.001, but one candidate track limit on lap 1 (470 m chicane exit: 40.1 against 39.4 m/s planned). Adopted for **qualifying only** as
`optimum-m1`; the race keeps L.86. The learner's seed is now drawn per run and recorded.

**What limits the learner next.** Several corners end practice at 1.03, the most three lap pairs of 1 % steps can reach, while the last pair still
finds the faster side quicker. Candidates, one at a time: more reach (pairs or step), the recent-laps sideslip normal, the caps.

**Screen: were three lap pairs too few? (2026-12-22, about 23:00, decided before the run).** 1480 and 3140 m ended at 1.03, the most three pairs
allow, in three of four learner practices or nearly, with the last pair still finding faster quicker; their caps allow about 1.037. A difference of
about 0.05 s cannot be settled between events (seed spread 0.12 s), so it is measured inside one: `--optimum-time-alt 0.01` plans every second
qualifying lap 1 % faster in the corners that reached the most the pairs allow. One event (`optimum-m1`, three sessions of 5 laps on 23 L).
Measure: B minus A over adjacent lap pairs (laps 2 and 3, 4 and 5) in the regions 1335 to 2395 m and 2950 to 3955 m, lap time beside it. Worth
pursuing (more pairs, or a longer reach) when B is at least 0.03 s faster there at 3 standard errors with no track limit on a B lap; dropped when
under 1 standard error or slower. Not an adoption by itself.

**Screen, first run (2026-12-22, 23:06): void.** The practice stopped on lap 8: a spin at the last corner (planned 2 % faster, a learner probe;
about 1 % more speed there than other laps), then an engine stall the recovery could not clear. The recovery fault is general and is fixed
(`docs/stuck-car-recovery-test.md`, "Engine restart after a stall"). The screen is run again under the same rule.

## Review of 2026-12-23 (user, through `24cf2da`): integration

The order is in `docs/current-mission.md`, "Plan now". What was checked first:

**The screen (20261222_233735 practice, 235826 to 002208 qualifying).** 12 flying laps, mean 1:45.753, clean, 2nd gear at 3000 m on every lap. B
asked 1.04 at 1480 and 3140 m against A's 1.03; this practice's caps there were 1.038, so B went 0.2 % past them (`extended()` is bounded by 1.04,
not by the sideslip caps: a qualifying session has no normal peaks). Session starts were A, B, B by chance. With session effects and a per-lap drift
(-0.06 s a lap): 1335 to 2395 m -0.029 s (se 0.006), 2950 to 3955 m -0.018 (0.032), both -0.047 (0.029), lap -0.042 (0.066). Undecided by the rule;
the 1480 m part is solid. Asked against driven, B minus A: 1335 to 1925 m +0.97 % planned, +0.20 % driven; 2950 to 3640 m +0.96 % and +0.11 %; minimum
speeds -0.08 and +0.11 m/s. The car realizes a fraction of the extra request, on the approach.

**The race breach.** First laps through 470 m, 100 sessions of 2026-12-22 and 23: rear tyres 61 C (lap 2: 79), slide over 8 degrees on 24 first
laps and on no second lap. By group: learned speeds in qualifying 22 of 25 (exit 6.4 m/s under plan), no learner 0 of 36 (1.7 under), race sessions
1 of 1 each for L.86 and the candidate, practices (nothing learned applied yet) 0 of 37. So corrections learned on warm tyres are applied to
cold ones: the learner's multipliers in qualifying, and at 50 L already the section factors (L.86's equal slide). All 36 sessions without the learner
had `learn-high 1.20` and practice's section factors, 15 of them gear stay 1.3 too, and none slid: none of those causes it alone at 18 L. Lap 1 also arrives fast (+1.3 m/s over plan at 431 m with the
learner, +0.9 without, -0.6 on lap 2): cold braking is part of it.

**Grip factors at the chicane** (checked before the warmth test is repeated): after 14 learner and 13 plain practices with `learn-high 1.20` the factors of
250 to 500 m (median 1.04, 1.02 to 1.05) and 500 to 750 m (1.02) are alike, so on average the learner's multipliers are the difference on lap 1.

**What decides the slide: the planned approach speed** (64 short-fuel first laps with a practice memory, 2026-12-22 and 23). One learner event did not
slide on any first lap (123550 to 125556, 5.2 to 5.7 degrees) with the chicane multiplier at its full 1.03: its section factor was 1.02, not 1.04 to
1.05. Over all of them the planned speed at 431 m separates completely: 41.7 to 42.5 m/s slid (25), 40.2 to 41.4 did not (39); the planned speed at
551 m does not (40.5 to 40.9 against 39.5 to 40.8). So it is the approach, factor times multiplier, on tyres at about 61 C. The gap is found after the
fact on one car, fuel load and track: an observation to test, not a setting.

**What the option would have planned** (29 short-fuel learner first laps, warmth 0.12 to 0.15 at 431 m): 40.2 to 41.5 m/s, median 41.2, against 41.2 to
42.5 as driven; the 50 L race lap 41.1 against 42.1.

**Pole pace tightened.** Two single events under the pole say little: with mean 1:45.653 and scatter 0.12 s each `optimum-m1` event has a 0.31 chance,
so two of nine come by luck with 0.82. The milestone now needs two in a row and the mean of all matched events.

**What the learner leaves (step 2, first result).** Seconds per +1 % planned speed from all 47 practice pairs of 2026-12-22 and 23 (standard errors 0.002
to 0.007): 470 m -0.052, 660 -0.015, 1175 +0.016, 1480 -0.057, 2095 +0.008, 2615 -0.039, 3140 -0.051, 3885 -0.019, 4005 +0.002, 4525 -0.041. Applied to
the final multipliers of the six practices with the current rules this predicts gains of 0.52, 0.41 and 0.38 s for seeds 4, 5 and 6 against 0.43, 0.19
and 0.29 measured (ratio 0.7), so the amounts below are multiplied by 0.7. Short of the caps where the slope is clear: 0.21 s, of which the last corner
0.08 (`scripts/gtr2-learner-budget.py`). Replayed final multipliers: recent-laps normal 0.003 s on average (one practice of six), one step more after three agreeing pairs 0.04 s, both
0.04 s. Limits: linear, practice at 50 L, pairs from several learner versions, caps taken as safe. The last
corner's slope is biased (judged only in the 25 of 47 pairs that did not slide): the randomised trial gives +0.005 s per 1 % (error 0.016) there, so its
0.08 s is not counted. The other corners agree with that trial (`memory/imola-mc12-corners.md`). An estimate for choosing work, not a gain to claim.

**Scatter with the seed held** (events 064530, 082758 and 121457, first learner, all seed 1, all in 3rd gear at 3140 m): means 1:45.757, 1:45.861,
1:45.813, standard deviation 0.05 s, final multipliers within 0.01 of each other. Different seeds scatter by 0.12 s (another learner version), so the
exploration drawn looks like a large part of the seed spread; three events a side cannot prove it. A paired difference would scatter by about 0.07 s.

**The warmth rule corrected before a valid run** (rear tyre temperatures on four events): learning laps run at 87 to 92 C all round, qualifying
passes the chicane at 62, 82 and 87 C on laps 1 to 3. With the reference at the coolest learning lap start (87 C) the factor cannot reach 1.00 on
lap 2, so the first wording would have failed a working option. The sideslip, track-limit and lap-time conditions are unchanged. The explore tool
deletes `optimum_event.json` around every session, so the 4-lap check saves under another name.

**Seed spread** (region time against five controls; controls repeat to 0.001 to 0.026 s): seeds 4, 5, 6 gained alike at 470 m (-0.12 to -0.14) and
1480 m (-0.08). 3140 m: -0.13, -0.09, -0.07 as the multiplier ended 1.03, 1.02, 1.00 (seed 6's first pair read +0.023 s and sent it down). 2095 and
2615 m lost 0.02 to 0.05 s in seeds 5 and 6. 4525 m: -0.03, -0.015, +0.04 (seed 6 ended 0.99 after a slide). Seed 5 against seed 4 (0.24 s): 3885 m +0.05, 2095 +0.05, 3140 +0.04, 2615
+0.03, 660 +0.02, 4525 +0.02, 470 +0.02; the two slides explain about a third. Of the seven causes, slide penalties (2095, 2615, 4525 m), noisy
first pairs (3140 m seed 6) and too little reach (1480, 3140 m) are seen; the exploration drawn is suggested by the same-seed events above; car
capability and the learners' interaction are not yet examined.

**Research read** (`knowledge/SOURCES.md`): modifier adaptation (filtered steps, a trust region that grows only when the measured gain supports the
predicted one, no data carried across conditions); contextual controller tuning (abstract only: treat the condition as context); NIST drift-cancelling
orders (ABBA). Not read, both blocked: the Gaussian-process trust-region paper (ifacol.2019.06.036) and the tyre-management paper
(00423114.2020.1802047).

**Tyre-warmth test, first run (2026-12-23, 00:36): void, infrastructure.** I copied the `scripts` folder, telemetry included, while it drove; the
control loop stalled up to 0.66 s (none in the neighbouring runs), one stall at turn-in for the last corner, and the practice ended on off-tracks. Not
a driver or model failure. Run again.

**Second review of the integration (2026-12-23, offline).** The pass rule cannot resolve the changes being queued: the learner's event means have a
standard deviation of 0.12 s (1:45.528, 1:45.767, 1:45.666), so the standard error of a difference is 0.12 x sqrt(2/n) and three errors are 0.29 s at
three events a side and 0.17 s at nine. Hence the package and common-seed design in "Plan now". Also: learner changes reordered (poor outcomes
first; later the same night by measured loss, "What the learner leaves"), a lap-1 condition added to the race rule before any run under it, and the outcome of a failed warmth test stated. The warmth test's lap
measure (peak sideslip, 420 to 640 m, flying lap 1) was fixed before any of its results were read.

**Warmth test, second run (2026-12-23, 00:48): not a test of the scaling.** The practice saved the multipliers but no tyre temperatures: the cold
reading waited for the lap change into flying lap 1, and the tracker starts on that line, so no change is seen. The option was inert, so the event is
a plain `optimum-m1` event (unmatched: for the seed spread and the learning histories, not the pole-pace milestone; stated before its results). My
earlier check of this path was a reading of the code, not a run: the pre-test checklist's short session would have caught it.

**Result of the second run's event (20261223_004850 to 013000).** Practice completed; nine flying laps, mean 1:45.684, best 1:45.623, no track
limit. Unmatched plain `optimum-m1` (seed 4413682). The first laps slid as expected (9.5 and 10.1 degrees at 41.9 and 41.7 m/s planned).

**Temperature fix (`66a44da`) and save check (20261223_014023):** the memory holds both, cold 57.5 C and reference 77.9 C (a 4-lap session).

**Warmth test, third run (2026-12-23, 01:58 to 02:50): passed.** Practice completed, no track limit anywhere. Qualifying 021958, 023000, 024001: flying
lap 1 slid 6.0, 6.1, 6.3 degrees (8.7 to 10.3 in the `optimum-m1` events), planned 41.1 to 41.2 m/s at 431 m as calculated beforehand; the logged
warmth was 0.22 at the chicane on lap 1, 0.86 during lap 2 and 1.00 from early lap 3. Laps 1 to 4 averaged 106.92, 105.66, 105.43, 105.49 s; nine flying
laps 1:45.529, best 1:45.334. One unmatched event: the race run decides adoption, and nothing is claimed for pole pace.

**Race run with the warmth scale (2026-12-23, 02:50 to 04:14): passed.** Same queue, L.86 then `optimum-m1` with `--optimum-cold-scale`, 10-lap
practice and 10 laps on 50 L each (practices 20261223_025103 and 033258: no track limit, spin or void). Races 031155 and 035351: laps 2 to 10 averaged
106.344 and 105.934 s, best 106.202 and 105.822; flying lap 1 107.63 and 107.45, sliding 7.8 and 6.2 degrees; no track limit. By the race rule the
candidate becomes the named race model `optimum-m1-race`; qualifying stays `optimum-m1`. One run a side: the rule's margin, not a measured rate.

**Learning histories and the seed spread (step 2, 2026-12-23; `scripts/gtr2-learner-history.py`).** Five learner events under the current rules (seeds
4, 5, 6, 4413682, 9321511; the last with the warmth scale) against five control events, laps 2 to 4. Measured against the controls: -0.426, -0.189,
-0.293, -0.277, -0.428 s (standard deviation 0.104 s). Per corner (final multiplier, cap, steps, slides, region time) from the tool. Two summaries of
the final multipliers disagree, so the attribution is weaker than it first looks:

| Summary of each event's final multipliers | Correlation with the measured lap | With one event left out |
|---|---|---|
| Planned time they alone take off (every corner, weighted by its duration) | +0.95 | +0.91 to +0.99 |
| Gain predicted from the pooled pair slopes (clear corners weigh by their slope) | +0.06 | -0.48 to +0.40 |
| Planned time from the section factors and the rest | +0.20 | not computed |

| Cause the plan named | What can be said (seconds a lap, linear slope units; measured gains were about 0.7 of them) |
|---|---|
| Too little reach (too few pairs) | mean 0.086 short of the slope's best, sd 0.005 between events: a steady loss, no part of the spread |
| Exploration drawn and timing noise (steps against the slope) | mean 0.071, sd 0.053: the largest part that varies; the two cannot be separated |
| Undecided or unjudged pairs (within 0.01 s, side closed, capped) | mean 0.064, sd 0.025 |
| Slide penalties and early closure, last corner left out | mean 0.007, sd 0.017 |
| Car capability (section factors and the rest) | no measurable share (sd 0.08 s of planned time, correlation +0.20) |
| The two learners interacting | not estimable from these events |

*Later the same day, checked on the seven matched `optimum-m1` events (three of them among these five): the +0.95 does not hold (+0.2 with the mean lap, +0.4 with the best
lap: the right sign, a weak link). The reading below is withdrawn; why events differ is open.*

Reading (**inferred**, five events): the spread is more likely in how far each corner's multiplier got than in the car or the section factors, and the
pooled slopes miss part of it (corners with no clear slope, 2095 and 4005 m, weigh in planned time only). The same-seed events (0.05 s against 0.12 s)
point the same way. It does not change the order of step 3: the losses are too few pairs, steps against the slope and undecided pairs, which change a
(step size from the event's own evidence) addresses; a must size by agreement, or a larger step on one noisy pair would add wrong steps. The last corner
is left out: its pair slope is biased.

**Change a, first form: the bold step (2026-12-23; `--optimum-time-bold 0.03`, off by default).** A lap pair that puts a corner's faster or slower speed
ahead by more than 0.03 s per probe moves it two steps, still under its cap. Chosen offline by simulating three pairs with each corner's pooled slope
and pair noise (design-time use only; the driver reads nothing of it). Gain in linear units, mean / tenth percentile: current rule 0.518 / 0.407; one
step more after three agreeing pairs (change c) 0.587 / 0.452; doubled from the second agreeing pair 0.607 / 0.465; **bold 0.627 / 0.484**; running mean
of all pairs 0.653 / 0.481 (not built: it replaces the step rule). With half the slopes: 0.179, 0.196, 0.212, 0.226, 0.238. Against the current rule that
is about 0.07 s of measured gain at 0.7 of linear (**inferred**). Replayed on the ten logged practices it asks the same at the two failed places within
0.004, ends 1480 and 3140 m higher (to their caps) and pushes 1175 and 2095 m further down. Screen: two practice-only runs for completion, then, with
the package rule of step 6, matched events.

*Practice screen (20261223_042308, 044418):* both completed their 10 laps, 2 and 0 track limits (the 2 on lap 10 near 2600 m, a place earlier practices
left the track too). Multipliers after three pairs: 1.02 1.02 1.00 1.04 0.98 1.01 1.04 1.02 1.01 0.99 and 1.02 1.01 0.99 1.04 0.99 1.01 1.03 1.01 0.99
1.00; 1480 m reaches 1.04.

*Matched events (fixed before the run, 2026-12-23 05:15):* `optimum-m1` against `optimum-m1` with `--optimum-time-bold 0.03`, no warmth scale in either.
Each pair shares a seed drawn at random (12601431 and 1853366
); order control, candidate, candidate, control. Three qualifying sessions of 4 flying laps, the event's value
the mean of laps 2 to 4. Pass rule of 2026-12-18 with the standard error of the paired differences; two pairs first, more while undecided, stop below one
standard error. A voided event is rerun once with its seed; qualifying track limits count against the arm.

**Result (20261223_050546 to 082027): not adopted.** Mean flying lap, control and candidate: pair 1 105.938 and 105.850, pair 2 105.688 and 105.650;
paired gain 0.063 s, standard error 0.025 (2.5 errors, short of 3), and the first candidate event does not beat the control mean (105.813), which two
more controls would have to lift by 0.04 s: stopped there, about a 3 % chance left on the control's scatter. Every practice completed with no track
limit; the candidates' qualifying was clean, the second control had one limit on flying lap 1 (the cold-tyre slide, plain `optimum-m1`). The fault
foreseen happened: in the first candidate event one noisy pair moved 3140 m two steps down and the corner ended at 0.96, the lowest allowed, though
faster pays there; in the second it ended 1.04 and that event was 0.2 s faster. The option stays off. A next form must size by agreement (simulated:
doubled from the second agreeing pair 0.607 against 0.627 bold and 0.518 current, about 0.06 s), under the 0.07 s a matched test can resolve, so it
waits for a package.

**What the car does with the asked speed (2026-12-23; `scripts/gtr2-asked-speed.py`, 14 learner practices, 42 mirrored pairs, each corner's sign
random).** Share of the asked difference: the plan's lowest speed moved as asked (0.87 to 1.16). The car's lowest speed followed at 470, 660, 3140 and
4525 m (0.84 to 1.13), about half at 2615 and 4005 m (0.51, 0.58), and **not at all at 1175, 1480, 2095 and 3885 m** (-0.69 to -0.33, standard errors
0.03 to 0.21). Exit speed hardly moves anywhere (-0.16 to 0.16) but 470 m (0.39) and 1175 m (-1.29). Seconds per +1 %: 1480 m -0.055 and 3885 m
-0.019 although the apex speed does not rise there, so the gain is made on the way in; 1175 and 2095 m lose with more (+0.026, +0.010). By the level
the learner had reached (not randomised): the worth of 1 % shrinks or turns at 660 m (-0.040 to -0.016), 1175, 2095 (+0.040 above 1.005), 2615
(-0.080 to +0.007), 3885 (-0.034 to -0.008) and 4005 m; 1480 and 3140 m still pay at 1.02 (-0.048, -0.044). Reading (**inferred**): the multiplier is
nearly used up outside 1480 and 3140 m, so more reach is worth little, and where the apex speed does not follow (1480, 3885 m first) the next degree
of freedom is the approach: brake point and release apart from the apex speed (step 5 of "Plan now").

**Traces by distance correct the reading above (2026-12-23, same pairs).** At 1480 and 3885 m the faster-asked lap brakes later and arrives faster, and at
the apex runs about 2 m/s **under** the plan in both arms, the throttle capped at about 0.27 to 0.5 by the unwind gate (K9) while the lateral
acceleration is 15 to 17 m/s². So the multiplier there already is an approach knob, and the apex speed is held by the throttle gate; throttle trims and
additions at lock were tried (faster, wider, more slides, one spin) and are not reopened. No second approach parameter is needed at these corners.

**Four pairs inside the 10-lap practice (screen, 2026-12-23).** `--optimum-time-learn-from 2` gives pairs on flying laps 3 to 10, one more than now,
the section factors learning beside them as before. Offline simulation (the rule simulation above): current rule 0.518 / tenth percentile 0.407 at three
pairs, 0.612 / 0.495 at four (about 0.066 s at 0.7 of linear, fewer poor outcomes, no rule change); with half the slopes 0.179 to 0.217. Decided before
the run: two practice-only sessions must complete (at most 6 off-tracks each); then seed-matched event pairs against `optimum-m1`.

*Practice screen (20261223_083636, 085739):* both completed their 10 laps with four pairs and no track limit; 1480 m reached 1.04 in both.

*Matched events (fixed before the run, 2026-12-23 09:20):* `optimum-m1` against it with `--optimum-time-learn-from 2`, no warmth scale in either; shared
seed per pair (9998929 and 14902311
); order control, candidate, candidate, control; three qualifying sessions of 4 laps, mean of laps 2 to 4; pass rule with the paired
standard error; more pairs while undecided, stop below one standard error. The simulated 0.066 s is just under the 0.07 s a matched test resolves
well; it is run because it needs no new rule, not as a package.

*Result (2026-12-23, events 091854, 101010, 110126, 115237; all practices complete, all 36 qualifying laps clean): not adopted.*

| Seed | `optimum-m1` (three pairs) | Four pairs | Four pairs slower by |
|---|---|---|---|
| 9998929 | 1:45.768 (best 1:45.660) | 1:45.804 (best 1:45.563) | +0.036 s |
| 14902311 | 1:45.759 (best 1:45.657) | 1:45.570 (best 1:45.464) | -0.189 s |

Mean gain 0.077 s with a paired standard error of 0.112 s: 0.7 standard errors, under the one at which the rule stops. One candidate event was also slower than
the control mean. This does not show that a fourth pair is worthless: two pairs of events cannot tell the simulated 0.066 s from nothing, and by the rule fixed
before the run no more laps go into it. The fourth pair did what it was meant to at 1480 m (1.04 in both, 1.03 in both controls). The shared
seed did not make the pairs alike: the paired differences scattered by 0.16 s (0.04 s in the bold-step test), not the 0.07 s guessed in "Plan now", step 6.

## Second review of 2026-12-23 (user, through `959404a`): integration

The review's point: the limit may now be what each practice lap teaches, not the planner or the controller. Capability (can the car do it),
learning (does practice find it) and execution (does qualifying keep it) are kept apart; the first is shown, the other two are not. Both a faster mean
and a narrower spread are wanted (the review reckons from 1:45.653, the first three events; over all six matched
events `optimum-m1` stands at 1:45.726, so 0.13 s is missing, against events that differ by 0.14 s; about
1:45.54 with a spread of 0.05 s would be real headroom: a direction, not a criterion). Checked the same day from the events logs, before any design.

**A defect found: the section factors were never held within a pair (tested, `scripts/gtr2-drive-lap.py`).** Since `a5c974e` (2026-12-22) the code
sets a pair's two laps to the same section factors, and the end-of-lap learner overwrites that in the same loop on every lap up to lap 10, which is
where all the pairs are. The logged plan of two practices (20261223_091854, 20261222_203944) fits the updated factors in all six pairs (rms error of the
speed ratio 0.0010 to 0.0027 against 0.0030 to 0.0085 for held ones); on the first pair a section moved by up to 3 %. Every statement here that the factors
are held within a pair is wrong, and `optimum-m1` was measured and adopted with the overwrite. It stays as it is; holding them is an option,
`--optimum-time-hold` (2026-12-23), and in the game they then hold: rms error 0.0002 and 0.0003 on the two pairs of 20261223_125013.

**Interference (review 3a and 4; `scripts/gtr2-pair-interference.py`, 19 practices, 57 pairs).**

| Cause | Size | Predicts practices left out |
|---|---|---|
| A corner's own speed | 0.02 to 0.05 s per 1 % where it pays | (the reference) |
| The corner before (drawn at random) | up to 0.013 s per 1 %, median 0.007 | 2.6 % less squared error over all corners; 8 to 9 % at 660 and 2095 m |
| The corner after | up to 0.010 s | none (0.2 %) |
| Section factors changing within the pair | 0.25 to 0.39 % rms on pairs 1 to 3, against 1.4 to 1.7 % asked | 3.4 % less; 17 % at 3140 m, 12 % at 1480 m, 10 % at 4005 m, 9 % at 1175 m |

From the last corner over the line to the first: -0.006 s per 1 % (error 0.003), as small as elsewhere. The factor term is an association (the
learner makes those changes). At 6 to 8 % of the corners the factors changed by over half of what was asked; taking the change out turns the sign
of 1 % of the judged corners, so the contrast stays identifiable. Both effects exist, neither explains the wrong first steps; most of a pair's scatter is
something else. Not measured: the state (speed, heading, sideslip, tyres) handed from one corner to the next within a pair; it belongs to the offline pass below. The asked-speed
table above already shows the exit speed hardly moving except at 470 and 1175 m.

**Structured schedules (3b): closed.** Simulated practices with the measured worth, noise, caps, pull of the corner before and slides
(`scripts/gtr2-learner-sim.py`, six scenarios, 3 and 4 pairs): four orthogonal patterns, neighbours on different ones, gain 0.00 s over random
signs, and at most 0.01 s with the pull three times as strong. The reason: every corner is judged on its own time, and the pull is small beside the
noise. Reopen only if a learner pools corners or the pull is found much larger.

**Probe size and step size apart (5), and agreement between pairs (7): the promising change.** Seconds a lap in linear units (measured gains were about
0.7 of them), mean / tenth percentile. The simulated learner has the real one's limits, among them no slower probe right after a faster corner. One
noise value serves all corners (0.060 s on a pair's time difference, 0.030 s per 1 % with both sides of a 1 % probe driven); nothing is stored per corner.

| Design (step 1 %) | 3 pairs | 4 pairs | 4 pairs, worth halved | 4 pairs, worth fading with speed |
|---|---|---|---|---|
| Now: 1 % probe, step by the last pair | 0.410 / 0.249 | 0.485 / 0.310 | 0.160 / 0.056 | 0.275 / 0.138 |
| 1 %, two steps from the second agreeing pair | 0.488 / 0.291 | 0.526 / 0.332 | 0.180 / 0.056 | 0.265 / 0.094 |
| 1 %, step by the mean of all pairs, two where it is over two errors | 0.516 / 0.298 | 0.560 / 0.345 | 0.192 / 0.050 | 0.263 / 0.058 |
| 1.5 % probe, step by the last pair | 0.480 / 0.338 | 0.568 / 0.416 | 0.209 / 0.114 | 0.336 / 0.226 |
| 1.5 %, step by the mean, two from the second pair where over two errors | 0.602 / 0.422 | 0.645 / 0.474 | 0.248 / 0.128 | 0.339 / 0.164 |
| **1.5 %, step by the last pair, two where the mean of at least two pairs agrees and is over two errors** | **0.569 / 0.406** | **0.607 / 0.457** | **0.225 / 0.124** | **0.350 / 0.229** |

The larger probe alone lifts mean and tenth percentile in all six scenarios and gives fewer wrong signs (9.4 against 14.7 % at four pairs). Stepping by the mean gains
most where a corner's worth is constant, but overshoots where it fades (old pairs, taken at lower speed, outvote the last one), and fading was measured at several corners. The last
row is better than the larger probe alone in every scenario, mean and tenth percentile, for about one more wrong sign in a hundred, so it is the one to build. The logs agree on the noise (**observed**, other learner versions and mostly one seed): a
pair's scatter in seconds per probe is no larger with 1.5 % (19 pairs, median 0.024 s) than with 1 % (62 pairs, 0.034), so the signal against it is 1.3 to 4.8 times as large at the
corners that pay most (470, 1480, 2615, 3140, 3885 m), and slides per practice are equal (1.6). At least two practices of the 1.5 % and 2 % versions stopped on off-tracks and one on a
stuck car, under the old practice rule and without the sideslip caps; the 1 % probe alone did not cure that. Since the caps and the new practice
rule (same day, not separable) one of 19 ten-lap learner practices ended early, on a stuck car. The simulation does not
know that a larger probe can slide more: the practice screen decides that. The caps stay, probe included, so a corner near its cap is
probed on one side less; the learner already divides by the difference actually asked and drops a pair under 0.4 probe, so a clipped probe is not read
as "no benefit".

**The package after its screens (2026-12-23): not taken to matched events.** Fitted to what the four screen practices themselves show, its gain over `optimum-m1` is about 0.04 s, not
the 0.11 s of the table (three pairs, at 0.7 of linear): the worth of speed fades by 0.015 to 0.016 s per 1 % for every 1 % already added, more than the "fading" column assumed. That fit leans a little towards fading
where noise decides a corner's steps, but 470 and 1480 m, which step up every time, show the same (0.010 to 0.019). Its tenth percentile rises by 0.04 to 0.06 s, so it is still the better learner on
paper. What is left for any learner of these multipliers is about 0.10 s. Details in "Plan now", step 3.

**Variance reduction (6): closed before in a simpler form.** "Item 2 (brief b)" above fitted segment times on entry speed, gear, tyre temperature,
yaw, sideslip and lap number and tested held out: no gain in the quiet segments, and the two large reductions were the learning trend and the gear. New here are only the differences
within a *pair* and earlier control disturbances. One offline pass over the logged pairs (fuel, tyres, speed, heading and offset at the line before each lap; at a region's entry only as a
diagnostic, because the speeds asked upstream have already changed it), held out by practice, once no session drives; if the error does not fall by a tenth at the paying corners it stays closed.
Qualifying is always judged on raw lap times.

**Stopping settled corners (7).** With the pull this small, stopping a corner's probe frees nothing for the others. The last pair as a
confirmation is what the agreement rule already makes of it. Not built separately. Designs are compared by the final multipliers' expected lap time and its
tenth percentile, not by the number of steps taken.

**Feasibility and performance apart (8)** is step 3b of "Plan now", now with the cause kept beside each slide; the last corner's withdrawn gain stays withdrawn, and any new claim there has to
count its failed passes.

**Beyond the multiplier (10):** "Plan now", item E. 1480 and 3885 m get no second approach parameter.

**Warmth in qualifying (9): a cheap separate test.** The option acts only where the learned speeds are loaded, so one practice can serve both arms:
no learner scatter between them. Design in "Plan now", step 4. The unmatched 1:45.529 is not credited to it.

**Sources named by the review:** the two NIST pages, Bhatnagar et al., More and Wild, Shi et al., the CUPED page and Karnin et al. are **not read**: the
measurements above answered the schedule question without them, and the probe size goes to a practice screen. Read More and Wild before tuning the probe size further.

## Third review of 2026-12-23 (user, through `af09167`): beyond the corner-speed multiplier, integration

The review accepts that the multiplier is close to used up and asks where else time can come from. Agreed, with its figures: `optimum-m1` stands at
1:45.731, 0.138 s short; the learner package is worth about 0.04 s, any learner of these multipliers about 0.10 s. No more multiplier work unless new evidence moves
that budget. Wanted: 0.2 to 0.3 s of plausible opportunity, since not all of it will survive testing. Much of what it lists has a history here, so each
item was first held against the record:

| Review item | What the record already says | What is new, and what decides it |
|---|---|---|
| 2 Distance | Never split off. The racing line was optimised for time, which includes its length (plan L). The driven path follows a changed line almost one to one, sits 0.37 m from its own line on average and repeats to 0.07 m from lap to lap, so lap-to-lap distance can hardly explain lap-to-lap time | Driven length against the line's; time split exactly into distance and speed at fixed gates (`mean time per metre x change in length` + `mean length x change in time per metre`), with position, heading and steering corrections beside it; sideways movement on straights and in direction changes on its own, since that is distance the controller adds and not the line. **Close it** if distance explains under 0.02 s of the spread and what the car adds to its line costs under 0.03 s |
| 3 Sensitivity map | Per physical limit (+3 % of each, 2026-12-21) and exit speed carried down the straight (`gtr2-ledger.py`); nothing by place | The value of a small speed or acceleration gain at every place, carried on until braking absorbs it (`d(v^2)/ds = 2a`). Later acceleration, needless slowing, gear gaps, extra metres and time spent settling are all priced with it. It ranks the rest; it says nothing on whether the gain can be had |
| 4 Progress instead of tracking (MPCC, small M4 step) | MPCC read 2026-12-21; the full form waits for a model good past 1 to 1.5 s, which is enough for the small step (the `horizon` car was kept for it). Tighter tracking (steering preview 0.20 s) cost 0.9 s a lap | First the size, in two parts: laps that stray from the usual path (rare: they repeat to 0.07 m), and what **every** lap does alike, running up to a metre or more wide of its line and steering back to it. Progress is judged by the velocity along the track, sideslip included. If it is worth 0.05 s: from the state the car is in, compare going back at once, going back gradually, keeping the offset to the next transition, and another legal way to the next braking point, by progress, distance, steering, room and stability, crediting only a compatible end state (place, heading, speed, stability). No global change of steering gains or preview |
| 5 Acceleration between corners, gears | Full pedal already in 95 % of the places the plan asks for more. Corner exits at part throttle: 11.3 s a lap, up to 0.3 s on paper, but no further release of that throttle made a lap faster (K25 raised, K37, K43 to K48, C1, additions at lock) | Acceleration against what the *same car* reached at the same speed, gear, side load, slope and mass, each deficit put down to engine, traction, preparing to brake, gear, a throttle stage, or pedal delay, and priced by row 3; seconds lost per gear change; whether the gear rule still picks right at `optimum-m1`'s speeds. A gear program (offline, state-dependent, no gears by place) only if gears show 0.03 s |
| 6 Controllers undoing each other | One chain traced: the plan asks for apex speed the front cannot hold, the car drifts, the wide lift cuts the throttle late and hard. The coupled steering and speed law was never tested | In `optimum-m1`'s own laps, in net seconds: steering corrections that call for the opposite one, throttle given and then lifted, braking that goes on once the speed is reached, throttle held back after its reason has gone, protection that acts only after another stage started the trouble. Also check whether any integrator or delay goes on acting after a veto (assumed neither way). A conflict is mended by coordinating the stages, not by another threshold; no protection is switched off to show a gain |
| 7 Adapting to the car's state (M3) | Learning laps are not driven at 50 L: laps 5 to 10 carry 33 to 13 L, qualifying laps 2 to 4 carry 11 to 1 L. The car is about 1 % lighter, not 2.5 %. A 39 L practice learned the same plan (no gain); scaling by live rear grip was worth 0.01 s (rejected) | What a 1 % lighter car on fresher tyres could carry in corners by physics: **inferred**, about 0.3 % more speed where grip comes partly from downforce, about 0.06 s. Raised only as far as the live estimate and its certainty support, never as a blanket increase. A candidate only as part of a package |
| 8 Road in three dimensions | Closed: 10 degrees of camber moves a line, not a lap (0.001 s). Crests repeat but did not explain exit power | Reopen only if the acceleration check (5) leaves an error that slope does not remove |
| 9 Optimal control (CasADi) | Point-mass and scipy versions exist and were too optimistic. Of the car models, `horizon` is good for 1 to 1.5 s but not through a whole braking zone; the what-if model with braking ("The what-if model in braking and slow corners") holds a 200 m window to 0.2 to 1.1 m, enough to compare whole corner entries by time, not margins to the edge | For discovery, on one maneuver chosen by the ranking, timed through what follows it, and only with a model checked on held-out interventions there; a gain counts if it survives several plausible models. The driver then gets a simple rule that does the same, not the solver |
| 10 One practice for both arms | Built today (`--alt`, `--order`), first used by the warmth test | The standard screen for anything that acts only in qualifying: several practices, balanced order, the event as the unit. What it resolves comes out of the running test. A candidate that also changes practice is judged on its own practices in the end |

*Since the evening of 2026-12-23 the plan in force is `docs/plan-m-rapid-experiments.md`: what to measure (this table) stays; the 0.05 s gate, the shared-practice screen and the matched events for qualifying levers are replaced by its steps 1 to 4.*

**Two cautions kept from the record.** A place where more grip would pay is not a place where grip is left. And comparing good with bad passes has misled this plan three times (a moving corner window, the
base controller's own selection, pooled "best sections" that were noise): fixed gates, compatible entry states, errors by lap and session, held-out sessions.

**Method, fixed before looking.** `optimum-m1` qualifying sessions only (18 L, laps 2 to 4). Gates by the car's own projection on the path, checked against the game's lap time. Output: one
table, seconds a lap, with evidence, whether the driver can influence it, uncertainty and overlap with the other rows; nothing that uses the same grip twice is added up. **Gate for game time:** the largest
item that is worth at least 0.05 s after its overlap, has a mechanism, and is not one of the rejected forms above. Its first run is a check that it changes the physical
quantity it is meant to change, then a shared-practice screen. Adoption is unchanged: matched events (expected gain 0.07 s or more, "Plan now", step 6), the pass rule, then the race rule. If no item reaches 0.05 s, say so, and group complementary ones into a package screened part by part.

**Sources named by the review.** Read before: MPCC (Liniger et al., in part) and Laurense and Gerdes 2018 (in full); Laurense, Goh and Gerdes 2017, the paper named here, only in plan 12's scan of earlier work, depth not recorded. Not read: the others,
listed in `knowledge/SOURCES.md`; each is read when the item it serves passes its gate.

## First steps of the rapid plan (2026-12-23, evening)

**Warmth scale in qualifying (practices 143228 and 152339, sessions A B A and B A B): not into the challenger.** Best laps without 1:45.711, 1:45.742 and 1:46.409; with 1:45.729, 1:46.385 and 1:46.380: on average 0.012 s
faster with an error of 0.056. It did what it is for: the first lap slid 5 to 6 degrees with it and up to 9.3 without. That matters in the race, not in qualifying.

**Why events differ: what practice hands over, incidents included (offline).** The second event was 0.65 s slower in all three sessions. Its practice spun at the last corner on lap 8, needed 90 s to get going and left the track again on lap 9; after
that lap the section learner cut **five** sections (500, 1000, 1250, 2000, 2500 m) by 3 to 4 % at once, lap 10 gave little back, and qualifying loaded the cuts. The car was upset for one lap (dirt, hot tyres); the corners were not too fast.
- For every `optimum-m1` practice the lap time of the plan it hands over (section factors times corner multipliers) was computed. Over the eleven other events it goes with the event's **best** lap at 0.92 (95 %: 0.70 to 0.98; the seven matched ones alone 0.90), with
  the average of the three sessions' best laps at 0.81 and with the mean lap at 0.65. Earlier today the multipliers alone gave 0.2 and the cause was called unknown: the section factors were missing. Several summaries were tried, so read it as a strong lead, not a law.
- *Consequence:* a practice lap with an off-track or a recovery should teach nothing about the corners except the one where it began. That is a change to practice learning; it changes nothing in a clean practice.

**Noise by place (66 laps, flying laps 3 and 4 of 33 sessions; `gtr2-block-report.py --noise`).** One lap's scatter per 250 m is 2 to 6 ms at most places, 11 to 16 ms at 500, 1250, 4000 and 4500 m, and 14 to 25 ms from 2500 to 3500 m; the whole lap 88 ms. All eight braking zones
together: 36 ms a lap, 33 ms on an A B A B A session. The report tool gives the known answer on the alternate-lap screen (1335 to 2395 m -0.028 s, error 0.006; before: -0.029, 0.006). Its lap times agree with the game's to 3 ms.

**Where the lap time goes (90 laps of `optimum-m1`, laps 2 to 4).** Paper values are ceilings, most of them not reachable, and they overlap.

| Item (row of the third review) | Measured | Verdict |
|---|---|---|
| Distance (2) | driven 4869 m, sd 0.9 m; explains 6 % of lap-to-lap time inside a session; sideways movement against the line 0.9 m, 0.03 s a lap | **closed** (both under the limits set before) |
| Straying from the usual path (4) | over 0.3 m 1.8 times a lap, 0.02 s a lap; never over 1 m | **closed** for qualifying; no M4 step |
| Under its own plan while braking (new) | 0.3 to 0.9 m/s in nine of ten zones, 0.27 s a lap net; worst at 4365 to 4525 m (0.07 s), where the plan has a step and the car brakes twice | **first levers** |
| Part throttle against what the car has shown at the same speed, side load and gear (5) | 1.1 s on paper, almost all at 2600, 4500, 2100, 4000, 500 and 1400 m | the known corner exits; every direct release failed. Only by arriving differently |
| Full throttle against the same (5) | 0.04 s | closed |
| Upshifts (5) | 16.8 a lap at 10 ms, 0.16 s; the one at 3200 m 31 ms | under 0.03 s to win; the gear program stays shut |
| Throttle given and taken back (6) | 2.7 times a lap, 0.04 s; no integrator acts (it is always 0) | small; at 700 m the lift is justified, the edge is near |
| Steering corrected and reversed (6) | 7.9 times a lap, 0.01 s | closed |

**What a little more speed is worth (3):** +1 m/s is worth most just after 1500 (74 ms), 2600 (72), 4600 (74) and 3200 m (70), and nothing where a braking zone follows at once.

## First block (20261223_162240, evening): two gear rules punish good practices

One practice (10 clean laps, best 1:45.81), then sessions added while the game ran (`docs/plan-m-lever-ledger.md`). This practice handed over the fastest plan so far, and `optimum-m1` could not use it:

- **3140 m corner.** With 26.1 m/s planned there (33 earlier sessions: 24.7 to 25.7) the rule "2nd only if the plan stays in it 1.3 s" tips over. `optimum-m1` took 3rd in all four of its attempts and in two of three test sessions. Best laps 1:45.83 to 1:46.03.
  With `--optimum-gear-stay-drive` (the stay driven with the engine's force instead of read from the plan) it took 2nd every time: 1:45.459, 1:45.574 on 15 L, 1:45.639 on 18 L. **0.41 s faster on the same practice** (two attempts against two, error 0.065 s). The option was
  rejected on 2026-12-20 for a gain of 0.02 s, because then the rule tipped in one session of six; with the time learner it tips just when practice was good.
- **3885 m corner.** 2nd is taken if the driver predicts a gain of 0.012 s. It predicts 0.010 to 0.018; measured, 2nd is **0.166 s** faster from 3650 to 4350 m (two sessions with both gears, error 0.003; 0.12 s again in the check session below). In 99 earlier laps it
  was in 3rd on 7, in this block's first nine sessions on most. The predicted gain falls as the planned speed rises. Why the prediction is ten times too small is not known yet. *Found 2026-12-24 (115 laps of this block):* it is right for the 3885 m corner itself (0.02 s); the other 0.14 s comes on the exit of 4005 m, which the car leaves in the same gear. `corner_gain` ends after 3 s, and at 4005 m it predicts -0.004 s because neither gear may pass the plan; without that ceiling, and carried on to 4350 m, it gives 0.10 to 0.14 s.
- **The check of the lap switch** (A and B the same) came out 0.24 s apart. The cause is the second rule: 2nd gear on two of the three A laps. The report now shows gears that differ between laps.
- **15 L with two fast laps against 18 L with three:** best laps 1:45.931 and 1:45.954 on average (two each, error 0.065): no cost to be seen.

*Consequence for "why events differ":* part of what a faster plan should bring was lost at these two thresholds. A choice of gear must not hang on a prediction closer to its threshold than its own error.

## Second block (20261223_210321, late evening): where braking deeper into the turn is wrong

A new practice, this one with the right gears on every lap of `optimum-m1`. Best laps on 15 L: `optimum-m1` 1:45.704 and 1:45.424, the challenger of the first block 1:45.357 and 1:45.452: ahead by 0.16 s (error 0.065). Section by section (4 and 10 fast laps):

| Metres | Challenger against `optimum-m1` | Error |
|---|---|---|
| 2400 to 2950 | 0.232 s faster | 0.006 |
| 4350 to 4895 | 0.096 s faster | 0.033 |
| 0 to 1000 | 0.080 s faster | 0.035 |
| **1000 to 1420** | **0.145 s slower** | 0.020 |
| **3110 to 3500** | **0.089 s slower** | 0.032 |
| 2000 to 2400, 3500 to 4350 | 0.04 s slower each | 0.02, 0.01 |

- **What went wrong.** At 1130 and at 3115 m the car goes from one turn straight into the opposite one, and the planned lateral acceleration changes at 33 and 25 m/s3; in every other braking zone at 18 or less. With turn-in braking 0.7 the car came to the change of direction 1 m/s faster,
  still on the brake, ran wide, and the wide lift took the throttle away: lowest speed 33.3 instead of 35.8 m/s at 1220 m, and slower all the way to 1370 m.
- **Why the first block did not show it.** That practice had learned a multiplier under 1 at 1175 m, so `--optimum-brake-keep-learned` left the corner alone. This practice had none under 1 anywhere, so the deeper braking acted everywhere. What practice learned about a corner's *speed* says little about how it bears deeper *braking*.
- **The mend.** `--optimum-brake-keep-turn 20`: in a braking zone whose lateral acceleration changes faster than 20 m/s3, the old rule holds from there to the corner. The limit was chosen from the plan, between 18 and 25, knowing which two zones had lost; other tracks have not tested it.
- **Result** (two attempts on the same practice, places named before): 1000 to 1420 m 0.177 s (error 0.025) and 3110 to 3500 m 0.097 s (0.021) faster than without it, nothing elsewhere; best laps **1:45.049**, a new record, and 1:45.188.
- `--optimum-accel-law 0.95` (braking starts earlier under the plan): not faster, dropped.
- The two practices still differ: 2950 to 3110 m is 0.09 s faster on the first (planned speed 4 % higher there), 4350 to 4895 m 0.075 s faster on the second.

## The proof (night of 2026-12-24): `optimum-q1` is the qualifying driver

Three new practices (blocks 20261223_223625, 20261224_000437, 20261224_011730), two attempts of either driver on each, 15 L. `optimum-q1` 0.396, 0.404 and 0.245 s faster, on average **0.348 s (error 0.038)**: 1:45.282 against 1:45.630; under the pole in all six
completed attempts, `optimum-m1` in two of six. One more `optimum-q1` attempt stalled at the garage barrier and never reached the track (counted as a miss). Asked were 0.08 s and at most two misses. Every table, and the levers tried on the same practices afterwards, are in `docs/plan-m-lever-ledger.md`.

- **Where the time is:** 2395 to 2950 m brings 0.27 to 0.34 s on each of the three. The last corner brings 0.05 to 0.07 s more only where practice had no multiplier under 1 there: the learned exception, made for the 1175 m corner, now costs time (next challenger).
- **Harder planned braking is closed** (14 m/s2 on the straight part, and 14.5 only at speed): approaches 0.02 to 0.03 s faster, the turns after them up to 0.18 s slower. The brakes have more to give, the turn that follows does not.
- **The garage stall:** the engine could be restarted only after 20 s, and a session ends after 8 s without movement. Now a car that has already moved may restart it at once.

## Practice stops short of the best corner speeds (2026-12-24, block 20261224_011730)

- **The section learner does not finish at 3000 to 3250 m.** It raises a section about 1 % a lap while the tyres keep more than 0.72 of sustained grip; there practice ends at 0.86 to 0.88, in every practice looked at. 4, 8 and 12 % more in qualifying (`--optimum-finish`) took the approach (2950 to 3140 m) from 4.23 s to 4.13, 4.05 and 3.98 s. With 1 % more on top of the 12 the car slid.
- **The corner learner stops short too.** 28 practices of controlled pairs, cost of 1 % more speed at the multiplier it had reached: 470 m -39 ms at 1.02 and -25 at 1.03; 1480 m -47 and -37; 3140 m -33 and -43; 3885 m -24 at 1.02; 1175 and 2095 m about zero at 0.995. Across 17 practices the corners planned faster were also driven faster.
- **In qualifying, every corner 1 % faster gains 0.32 s** (three laps against two in turn, all but 2095 m); 2 % loses 1.26 s through the exits. The room fits the car's state: qualifying carries 11 L or less on tyres one lap old, practice learned with 13 to 33 L (**inferred**, not tested apart).
- **Taking each pair at its word fails** (`--optimum-pair-fit`), because a corner's region ends where the next begins and the price of too much speed is paid there. This also limits what practice's learner can find by itself.
- **Result:** 1:44.689 and 1:44.741 on 15 L (second challenger) against 1:45.452 and 1:45.451 (`optimum-q1`) on the same practice.

## The second proof (morning of 2026-12-24): `optimum-q2` is the qualifying driver

Three new practices (blocks 20261224_061246, 072307, 084942), two attempts of either driver on each, 15 L. The second challenger 0.413, 0.599 and 0.217 s faster than `optimum-q1`, on average **0.410 s (error 0.038)**: 1:44.930 against 1:45.340, all twelve
attempts under the pole, none missed. Tables in `docs/plan-m-lever-ledger.md`.

- **More speed is not faster where the car runs out of road.** At 1175 and 2095 m the 1 % made the car drift 1.1 to 1.6 m outside its path, and the wide lift took the throttle away in mid-corner. Taken back there (`--optimum-wide-back 0.01`: a corner that ran wide for more than 1 s on the
  warm-up lap is driven 1 % slower from the next lap on), the car carries 1.2 and 1.5 m/s *more* through both and wins 0.16 and 0.09 s on 28 L, 0.09 and 0.03 s on 15 L. The learner cannot see this in practice, where the car hardly ever ran wide there.
- **Record 1:44.527** (20261224_095334 lap 3), the third challenger's second attempt.
- **The price of 10 % more at 3000 to 3250 m** is a slide at its exit on one lap in five (none in 62 laps without it), mostly on the cold warm-up lap. `--optimum-finish-from 2` leaves that lap out.
