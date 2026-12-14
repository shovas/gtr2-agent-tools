# `optimum`, implementation plan J: a corner model for the front-limited car (draft, 2026-12-13)

**Status: closed 2026-12-13.** Passed with the grip plan: race pace 1:50.12 (J.7), qualifying median 1:49.57 (J.9 to J.13). Every other card closed without gain; summary at the end of the file.

## 0. Why

Plan I ended with no setup lever adopted. Its findings set this plan's target:

- B_ff19 drives a fixed speed plan times one scale. The light car (16 L) holds 1.08, the full car 1.06; every higher scale goes off in the weakest stretches (1250 to 1750 m, the 1940 m corner).
- On q1's laps the **front axle is at its grip limit at every corner minimum** (remaining grip 0.00 to 0.08) while the rear keeps 0.13 to 0.39. Front wing 2 and a softer front anti-roll bar did not add usable front grip.
- Plan H's envelope plan (one lateral limit per speed band) is 0.5 to 0.7 s behind B_ff19 on both fuel loads.

So the time is in how each front-limited corner is driven (line, entry speed, the point where the front is loaded), not in the setup and not in a global scale.

## 1. Rules carried over

The user's rules bind every card: simulation mode, no aids; human-like inputs; track limits by geometry; **event-scoped memory** (a learning session then a trial session in one GTR 2 run, no stored maps); no blanket constants or zones as the fix (estimate live, plan from the estimate); pass rule 10 clean laps, mean 0.1 s faster (race), median of 5 sessions' best clean laps 0.1 s faster (qualifying); quick sessions, stop when the decision is clear.

## 2. Cards

| Card | Work | Done when |
|---|---|---|
| **J0** corner audit (offline) | for each of the eight corner minima: entry speed, front grip use along the entry, steering against the path's curvature, the line's radius at the minimum, B_ff19 against the plan | a table of where each corner loses time to front saturation (entry too fast, line too tight, steering past the peak) |
| **J1** live front-grip estimate | the front axle's used grip per corner, estimated in the learning session from the car's own load and slip signals (no stored values) | the estimate agrees with the logged grip fraction within 0.05 on q1's laps (replay) |
| **J2** corner speed from the estimate | the plan's minimum per corner set so the front stays just under its peak, from J1's estimate (event-scoped) | replay harness (T7) reproduces B_ff19's laps and the new minimums are reachable |
| **J3** light car trial | J2 on q1's setup (Soft, 16 L), qualifying protocol | median of 5 sessions under 1:49.80 |
| **J4** race car trial | J2 on the race setup (50 L) | 10 clean laps, mean under 1:50.26 |
| **J5** setup re-screen | plan I's front-grip levers (front wing 2, front anti-roll bar 9) with J2 in place | each adopted or rejected by the pass rule |

## 3. Risks

- J1 may need signals the shared memory does not give (tyre load per corner is there; peak slip is not): the game-memory reader (`gtr2_driving/wear.py`) shows other values can be found the same way.
- In-run learning failed twice in plan H (H.110, H.111: sections pinned at the floor). J2 sets a corner's speed from an estimate of grip, not from success or failure counts, which is the difference to test first in replay.

## 4. J0 corner audit (2026-12-13, offline, q1's 15 flying laps)

| Corner minimum (m) | Entry max (m/s) | Minimum (m/s) | Brake ends (m) | Steering at min | Throttle at min | Minimum spread (sd, m/s) |
|---|---|---|---|---|---|---|
| 495 | 68.2 | 33.8 | 495 | 0.10 | 0.82 | 0.59 |
| 1220 | 63.0 | 34.4 | 1185 | 0.10 | 0.54 | 0.76 |
| 1485 | 47.2 | 19.5 | 1470 | 0.43 | 0.52 | 0.39 |
| 2140 | 61.2 | 35.0 | 2105 | 0.13 | 0.47 | 0.34 |
| 2625 | 58.3 | 25.5 | 2605 | 0.07 | 0.64 | 0.78 |
| 3140 | 57.6 | 23.4 | 3135 | 0.14 | 0.17 | 0.40 |
| 3915 | 67.4 | 25.1 | 3865 | 0.18 | 0.44 | 0.57 |
| 4540 | 59.1 | 25.0 | 4540 | 0.14 | 0.56 | 1.07 |

(Logged lap distance from the lap line; means over the laps.)

**Finding:** at seven of the eight minima the car is **already at 0.44 to 0.82 throttle** while the front axle is at its grip limit (the 3140 m corner, at 0.17, is the exception). The brake ends 0 to 50 m before the minimum. On a rear-driven car, drive at the minimum takes load off the front, so the early throttle is one cause of the front saturation plan I found, and the minimum speed varies most where it comes soonest (4540 m sd 1.07, 2625 m 0.78, 1220 m 0.76). **J1 and J2 add a lead:** the drive pick-up point per corner (throttle held until the front's used grip falls from its peak, estimated live) is the first corner-model lever to replay, ahead of corner speeds.

## 5. Results

| # | Card | Change from q1 (Soft, 16 L, B_ff19 at 1.08) | Laps | Result |
|---|---|---|---|---|
| J.1 | J2 first form, an existing lever: throttle graded by the front axle's remaining grip | `--optimum-front-grade 0.6` (full throttle above 0.6 front grip, none at the governor's 0.40) | 2 x 3 flying, 0 off-tracks (single-spike impacts) | 1:50.84, (1:50.05 impact), **1:50.06**; 1:50.24, (1:50.91 impact), 1:50.67. The grade acted on 257 rows (opt_why 4, about 1 % of the run). Bests 0.16 and 0.34 s over q1's median: **rejected.** Cutting drive by the front's grip costs exit speed more than it gives back at the minimum; the pick-up has to come from a model of the corner (where the front unloads), not a grip threshold. Logs full_20261213_170814, 171659. |

**Premise check after J.1 (2026-12-13):** J1's live estimate exists already (the shared memory's per-wheel grip fraction, logged as `grip_*`). But J0 shows the front at its limit at **every** corner minimum, so J2 as written (raise a corner's speed while the front has spare grip) has nothing to raise: this is also why plan H's in-run learner pinned the corner sections at its floor (H.110, H.111). With the front saturated, a corner gets faster only through a **larger radius** (the line: entry point, apex, use of the track width) or **more front load** (setup, which plan I found spent at the current line). So J2 is re-scoped to the line: the path the tracker follows (`optimum_path.npz`, plan G's offline corridor QP) checked against the track edges corner by corner, and the J0 corners where the car does not use the full width are the first candidates. J1 is closed as already available.

**J2 line check (2026-12-13, offline):**

- **Track width used by q1** (5 sessions, lateral offset from the AIW centre line, + left; half-widths L/R): entries sit near the middle, e.g. 460 m entry -0.8 of R 4.5, 2100 m -1.4 of R 4.2; the 1490 m corner (19 m/s, the slowest) enters, apexes and exits on the same side (-2.6, -1.8, -3.2), so its radius is small.
- **The path itself** (`optimum_path.npz`) is wider than the car but not to the edge: 460 m entry -1.7, apex +4.4; 2100 m -2.1, +4.4; 3880 m -3.2, +3.8. The car runs about 0.7 m shallower than the path at entry (and up to 0.7 m at the apex): with the front saturated it cannot follow the path's radius.
- **Corridor margin:** a path rebuilt at 0.5 m margin (`gtr2-optimum-plan.py --until 20261209 --margin 0.5`, exported to `runs/optimum_m05`) predicts 1:50.2 at grip 0.85 against 1:50.3 at 1.0 m: the margin is not what keeps the line narrow (0.1 s, under the 0.05 s-a-lap working cut only just above it). Not driven.
- **Conclusion for J2:** the line the car can hold is set by the saturated front, not by the path or its margin. The remaining driver-side lever is the entry: braking that leaves the front loaded into the turn-in (trail braking) so the car reaches the path's apex. Plan H's coherent braking (H.109 to H.128) tried the braking side with the plan's speeds and lost 0.5 s; a trail-braking entry aimed at the path's apex (not at the plan's speed) is untested and is J2's next form.

| J.2 | J2 entry: trail release (plan H's H.54 option; its lap-8 off does not apply to a 3-lap qualifying run) | `--optimum-trail-rate 0.4` | 2 x 3 flying, 0 off-tracks | 1:50.57, **1:50.01**, (1:50.14 impact); (1:52.32, 1:49.90, 1:49.96, each with a single-spike impact). Best clean 1:50.01, even with q1's 1:49.90 (1:49.90 if the spikes are seams): **no gain, rejected.** Logs explore_20261213_173214, 174119. |

**State after J.2 (2026-12-13):** the corner audit (J0), the line check and four driver screens (J.1 front-grade throttle, J.2 trail release; plan I's S6 re-screens) show the light car at the same limit by every route tried: the front saturates at every minimum and the car runs 0.7 m inside the path. q1 1:49.90 stands. What is left in plan J is new code, not options: a turn-in model that reaches the path's apex with the front loaded (J2's next form), built and checked in the T7 replay harness before any session.

## 6. Blocker (2026-12-13)

J2's next form, a turn-in model that keeps the front loaded to the path's apex, cannot be checked offline with the tools at hand: the T7 replay harness is open loop (it replays the pedal law on logged states, so a change that alters the car's speed or line is only seen at its first step), and plan H's vehicle model fits the driven corner speeds at rms 3.8 m/s (the envelope fit 1.0), too coarse to rank a turn-in change worth 0.1 to 0.3 s. Without an offline check the form can only be tuned by in-game trial and error, which plan H's three-failure rule and the user's "no blanket fixes" rule both argue against. **Needed first: a closed-loop lateral model of the car** (steering to yaw to path error with the front's saturation), fitted on q1's logs, good enough to reproduce the 0.7 m inside-the-path offset at the J0 corners. That model is J2's real first card.

## 7. Correction: the car is not front-limited everywhere (2026-12-13)

The "front at its limit at every corner minimum" finding (plan I's grip-use check, J0, the premise check) took the **minimum of the two front wheels**, which is the unloaded inner wheel; its grip fraction is near 0 in every corner. With the **loaded outer wheel** (q1's 15 laps), the front's grip fraction at the corner minima is 0.58 (495 m), 0.55 (1220), 0.38 (1485), 0.55 (2140), 0.53 (2625), **0.13 (3140)**, **0.12 (3915)**, 0.64 (4540): only two corners are at the front's limit (3140 m, where the rear is too at 0.05, and 3915 m). A steady-state yaw fit (yaw = v x steer / (16.3 - 0.0012 v^2), rms 0.12 rad/s) agrees: at the "saturated" samples the yaw follows the steering, which a saturated front would not.

Consequences: (1) plan I's "front-grip setup levers are spent" and plan J's re-scope to the line rested on the wrong wheel and are withdrawn; J2's first form (corner speed from the front's spare grip) stands. (2) **Plan H's in-run learner used the same kind of reading**: an axle slide was the plain mean of its two wheels under 0.5, so the inner wheel pulled every corner under it (on q1's laps 7.6 % of the driving time counted as a slide; load-weighted, 3.7 %). That explains H.110's corner sections pinned at the floor. New option `--optimum-learn-load` weights the axle grip by wheel load. J.3 retries the learner with it.

| J.3 | learner with load-weighted slides (race pace, 50 L) | B_ff19 + `--optimum-learn --optimum-learn-laps 5 --optimum-learn-load` | 5 laps, **3 off-tracks** (laps 2, 5, 6), stopped | 1:51.35, (1:52.94 off), 1:50.45, 1:50.34, (1:51.84 off). **The learner now separates the sections** (after 4 laps most at 1.04 to 1.08, sections 10, 15 and 18 down to 0.90 to 0.94; H.110 pinned all corner sections at the floor), but +2 % a lap overshoots: the offs came as the factors passed about 1.04. J.4: half the rise. Log full_20261213_175241.csv. |
| J.4 | as J.3 at half the rise | + `--optimum-learn-up 0.01` | 5 laps, **3 off-tracks** (laps 1, 5), stopped | (1:51.50), 1:50.83, 1:51.11, 1:50.99, (1:57.18 off): slower than I.3 and off again near factors 1.04 (sections 6, 7, 16, 19 at 0.90 to 0.91). The factors multiply a plan already at the 50 L edge (1.06). J.5 (third try): base 1.02, so the learned spread sits around the edge instead of above it. |
| J.5 | learner on a lower base (third try) | base `--optimum-pedals 1.02`, learn 6 laps, +1 % | 10 laps, 0 off-tracks | 1:52.43, 1:52.06, 1:52.35, 1:52.97, 1:53.39, 1:53.87, 1:53.93, 1:54.19, 1:53.87, 1:54.01: **slower every lap**, trial laps 1:54.0 (+3.6 s against I.3). Final factors 1.05 on the straights' sections, 0.90 (floor) on sections 6, 7, 13, 19: the corner sections still fall to the floor, and a lost corner costs more than a raised straight gains. **Third failure: the per-section learner is closed** (three-failure rule). Its slide test is now right (load-weighted), but the up-on-settled, down-on-slide rule ranks sections by incidents, not by spare grip. Log full_20261213_181956.csv. |

**State after J.5 (2026-12-13):** plan J's option and learner forms are spent (J.1, J.2, J.3 to J.5); q1 1:49.90 and race pace 1:50.36 stand. The correction in section 7 reopens J2 in its first form: a corner's speed set **from the loaded front wheel's spare grip** (0.38 to 0.64 at six of eight corners), not from incident counts. That needs new code in the plan builder (a per-corner speed from measured grip use, event-scoped), the next card.
| J.6 | J2 first form: **section factors from the loaded front's spare grip** (new `--optimum-grip-plan 0.1`, target 0.3, 4 learning laps), race pace 50 L, base 1.06 | 5 laps, **3 off-tracks** (laps 2, 5, 6), stopped | 1:50.70, (1:52.04 off), 1:50.51, **1:49.63**, (1:49.81 impact): **1:49.63 is the fastest 50 L lap so far** (I.3 best 1:49.90). Measured spare front grip per section 0.33 to 0.98, so at target 0.3 every factor was 1.00 to 1.06: nothing was slowed. J.7: target 0.45 (sections under it slow down). Log full_20261213_184251.csv. |
| J.7 | grip plan at **target 0.45** (gain 0.1, 4 learning laps), race pace R1, 50 L, base 1.06 | 10 flying, **0 off-tracks**; one impact per lap on laps 3, 5 to 8, all at the same point (x 13.8 z -8.0, 24 m/s, a longitudinal spike: a kerb or geometry seam crossed each lap, no speed loss on those laps) | 1:50.84, 1:50.15, 1:49.81, 1:49.89, 1:49.82, 1:49.82, 1:49.80, 1:49.83, 1:51.23, 1:49.96: **mean 1:50.12, -0.24 s against I.3 (1:50.36, same day, same setup): PASS** (user rule: 10 clean laps, mean 0.1 s under the same-queue base; the repeated single-spike impact at one point counted as a seam, per the impacts rule). Fixed factors 0.99 to 1.05 (lowest at sections 15 and 18). **Race pace base is now J.7, optimum-r1 = B_ff19 + `--optimum-learn --optimum-learn-laps 4 --optimum-learn-load --optimum-grip-plan 0.1 --optimum-grip-target 0.45`.** Log full_20261213_185719.csv. |
| J.8 | grip plan on qualifying, base **1.08**, 27 L (4 learning laps, then trial on the light tank) | 6 laps, **3 off-tracks** (lap 6), stopped | 1:51.39, 1:50.17, (1:50.05 impact), 1:53.12, 1:50.81, (2:02.39 off): factors up to 1.06 on top of 1.08 overdrive. J.9: base 1.06 (J.7's). |
| J.9 | grip plan on qualifying, **base 1.06**, 27 L (4 learning laps, trial laps 5 to 7 on 11 to 5 L) | 7 flying, no off-track in a flying lap (single-spike impact lap 3) | 1:50.84, 1:50.04, (1:50.53), 1:49.96, **1:49.57**, 1:50.03, 1:50.44: best clean 1:49.57 (trial lap, about 11 L), 0.33 s under q1's median. Protocol **Q-grip**: 27 L, learn 4, best clean lap; J.10 to J.13 complete five sessions. |
| J.10 to J.13 | Q-grip sessions 2 to 5 | as J.9 | 4 x 7 flying; track-limit laps only in J.10 lap 3, J.12 lap 3, J.13 lap 7 | best clean laps J.10 1:49.97, J.11 1:49.53, J.12 1:49.79, J.13 **1:49.44** (the fastest lap of any model). **Five-session median 1:49.57 against q1's 1:49.90: -0.33 s, PASS** (user's qualifying rule, 0.1 s). **Qualifying base is now optimum-q2 = J.7's driver (grip plan, base 1.06), Soft, 27 L, 4 learning laps, best clean lap.** Gaps: RL2 1:46.975 +2.60 s, RL3 1:45.593 +3.98 s. |

**State after J.13 (2026-12-13):** both protocols passed with the grip plan. Race pace **1:50.12** (J.7, from 1:50.36), qualifying **1:49.57** median (from 1:49.90), best lap 1:49.44. Next: J5, the setup levers again with the grip plan in place (front wing 2 first: extra front grip now turns into section speed), and the grip plan's gain and target by bisection.
| J.14 | J5: **front wing 2** with the grip plan, race pace | J.7's command, front wing 2 | 10 flying, 0 off-tracks (single-spike impacts laps 1 and 6, the seam at x 14 z -8 and one at x -3 z -2) | 1:50.97, 1:50.14, 1:49.73, 1:49.86, 1:50.40, 1:49.86, 1:49.55, 1:49.71, 1:50.76, 1:52.09: **mean 1:50.31, +0.19 against J.7: rejected.** Faster middle laps (1:49.55) but a slow end. |
| J.15 | grip plan **gain 0.15** (target 0.45), race pace | J.7 with `--optimum-grip-plan 0.15` | 2 laps, **3 off-tracks** (laps 2 and 3, still learning), stopped | 1:51.17, (1:51.22 off): rejected; gain 0.1 stays. |
| J.16 | grip plan **gain 0.125** (bisection between 0.1 pass and 0.15 fail) | J.7 with `--optimum-grip-plan 0.125` | 7 laps, **3 off-tracks** (lap 4 twice, lap 8), stopped | 1:50.97, (1:50.10 seam), (1:50.53 seam), (2:01.73 off), 1:50.14, 1:51.03, (1:50.32): slower than J.7 and off: rejected. **Gain 0.1 is the edge; the grip plan's gain is closed.** |
| J.17 | grip plan **target 0.40** (gain 0.1) | J.7 with `--optimum-grip-target 0.40` | 10 laps, 1 track-limit lap (lap 9) | 1:51.22, 1:51.63, 1:50.02, 1:50.63, 1:49.36, 1:50.94, 1:50.00, 1:49.60, (1:50.61 off), 1:51.01: **mean 1:50.50, +0.38 against J.7: rejected.** Gain 0.1 and target 0.45 stay; the grip plan's settings are closed. |

**State after J.17 (2026-12-13):** race pace 1:50.12 (J.7), qualifying median 1:49.57, best lap 1:49.44. Closed: learner (J.3 to J.5), grip-plan gain (J.15, J.16) and target (J.17), front wing 2 with the grip plan (J.14). Open: the remaining J5 setup cards with the grip plan (anti-roll bars, pressures), each a 10-lap race-pace session against J.7.

## 8. Setup method from real-life practice (user tip, 2026-12-13)

The user pointed out that higher tyre pressure has a purpose, but going faster is not usually it, and asked for setup work grounded in real practice. Prior art:
- **Our own (knowledge/topics/imola-tuning-2026-11-21.md):** tyres ran at 69 to 76 C against a 90 C optimum; the tyre file's optimum flat-patch pressure is about 187 kPa at 4000 N; 40/45 cost about 0.55 s and 60/65 was about equal. Pressure changes so far were blind: no tread-temperature reading guided them.
- **Real practice (pyrometer method; sources: HP Academy webinar 356 on tyre pressure and camber, the VBOX Motorsport e-book chapter 15, the Ford GT GT3 setup manual, iRacing and Coach Dave tyre guides):** read the inner, middle and outer tread temperatures at the end of a hard lap. **Camber** balances inner against outer: inner hotter by about 5 to 10 C is the usual target, more than that means too much negative camber, and outer hotter means too little. **Pressure** sets the middle against the edges: a hot middle means over-inflated, a cool middle means under-inflated. The average temperature tells you whether the tyre is in its working window. Tyres are set **last**, after the balance (wings, anti-roll bars) is settled. Sources disagree on how strongly pressure moves the middle, so check it on this car.
- **Consequence for plan J:** pressure and camber are tuned **to tyre temperatures**, not by lap-time screens. New: the full log now records the three tread temperatures per wheel (`tread0..2_<wheel>`, K, in the game's order). The next card reads them on a J.7-type run, settles which end is inner from the left/right symmetry, then sets camber per axle to about a 7 C inner-over-outer spread and pressure for an even middle, both directions (up and down), and only then screens lap time.

**Tyre warming (user tip, 2026-12-13):** real drivers weave and do hard accelerate/brake bursts on the formation lap to heat tyres and brakes. Prior art here: `--warmup` (an out-lap weave, follower model; docs/analog-driving.md, 2026-11) was tried twice (1.2 m and 3.0 m amplitude): the tyres reached the same 346 K (73 C) from about lap 6 whatever the out lap did, and the strong weave cost 0.4 s on the mean. So the tyres are not cold because of the out lap: **the steady-state temperature on flying laps is 17 C under the window**, which out-lap warming cannot fix. Warming matters only for the first flying laps; in the Q-grip protocol those are learning laps anyway. Order: (1) bring the steady state into the window with pressure (lower pressure works the carcass harder and runs hotter) and camber, read from the tread temperatures; (2) then an out-lap warming card for the optimum model (weave plus accelerate/brake bursts, which `--warmup` lacks) if the first flying lap still starts cold.

**Deferred card J-warm (user, 2026-12-13): run after the current plan is exhausted, not mixed into it.** Make the first flying lap a warm-up lap (weave plus hard accelerate/brake bursts to heat brakes and tyres), timed laps from the second flying lap. Kept out of the current cards so they change one thing at a time.

| J.18 | J5: **front anti-roll bar 9** (was 12) with the grip plan, race pace | J.7, front ARB 9 | 8 laps, **3 off-tracks** (laps 5, 6), stopped | 1:50.93, (1:50.17 seam), (1:49.86 seam), 1:50.57, (1:50.46 off), (1:57.36 off), 1:51.27, 1:50.27: rejected. |
| J.19 | J5: **pressures +10** (60/65) with the grip plan, race pace; first run with tread temperatures | J.7, pressures 60/60/65/65 | 10 laps, 1 track-limit lap (lap 4) | 1:51.10, (1:51.30 seam), 1:50.13, (1:53.33 off), 1:50.67, (1:49.91), (1:51.18), (1:49.66), 1:51.43, 1:50.12: **mean 1:50.88, +0.76: rejected.** |

**Tread temperatures, J.19 (laps 3 to 10, C, the game's order 0/1/2; the left/right mirror shows 0 is the car's left edge):**

| wheel | outer | middle | inner | pressure kPa |
|---|---|---|---|---|
| LF | 61.6 | 63.3 | 65.7 | 207 |
| RF | 66.4 | 68.0 | 70.6 | 210 |
| LR | 79.8 | 83.4 | 84.2 | 224 |
| RR | 83.2 | 87.0 | 87.6 | 227 |

Reading (section 8 method): **camber**: inner over outer is 4 C on every wheel, a little under the 5 to 10 C target: camber is close, front could take slightly more. **Pressure** at +10: the middle sits between the edges (even), so +10 is about right for the tread shape. **Window**: the rears run 82 to 87 C, near the 90 C optimum; **the fronts run 62 to 70 C, 20 to 25 C cold**. The fronts are the under-worked axle, consistent with the outer-front grip spare in section 7. Next cards, one change each, read by tread temperatures first: J.20 front pressures down to 40 (more carcass work, hotter front; rears default), J.21 more front camber if the inner-outer spread stays under 5 C.
| J.20 | **front pressures 40** (rears default 55) with the grip plan, race pace | J.7, pressures 40/40/55/55 | 10 laps, 0 off-tracks (single-spike seam impacts laps 5, 7, 8, 10) | 1:50.79, 1:50.07, 1:50.64, 1:49.56, 1:49.56, 1:49.77, 1:50.05, 1:50.66, 1:51.10, 1:49.70: **mean 1:50.19, +0.07 against J.7: not faster** (inside the noise, no worse). Tread C (outer/middle/inner): LF 64.0/63.1/68.2, RF 69.8/68.1/74.1 (186 kPa), rears 81 to 90. The front middle now runs under the edges (the under-inflated signature) and the fronts warmed only 1 to 3 C: **pressure does not bring the fronts into the window**; they are cold because the car does not load them (a rear-weighted mid-engine car; the outer-front grip is spare, section 7). Front camber spread now 4 to 4.5 C. J.21: front camber -3.3 deg (setting 12, was 17 = -2.8 deg). |
| J.21 | **front camber -3.3 deg** (setting 12, was -2.8) with the grip plan, race pace | J.7, front camber 12 | 10 laps, 2 track-limit laps (5, 10) | 1:51.31, 1:50.91, (1:50.25 seam), 1:49.79, (1:50.62 off), 1:50.11, 1:50.15, 1:50.41, (1:50.41 seam), (1:50.46 off): **mean 1:50.44, +0.32: rejected.** Tread C: LF 62.5/63.1/67.3, RF 67.9/68.3/73.0: the inner-outer spread rose to 5 C (now on target) but the fronts stayed 63 to 73 C. |

**State after J.21 (2026-12-13):** the tyre cards read by temperature are done. Camber reaches its spread target and pressure its even middle, but **neither brings the fronts into their window**: they run 20 C cold whatever the setting, because this rear-weighted car does not load them. The pressure and camber levers do not gain lap time (J.19 +0.76, J.20 +0.07, J.21 +0.32). Race pace 1:50.12 (J.7) and qualifying 1:49.57 stand. Current plan's setup cards exhausted; next is the deferred card **J-warm** (user, 2026-12-13).

| J.22 | **J-warm** (user card): `--warm-laps 2` (new: out lap and first flying lap weave 0.04 every 1.2 s plus a 0.8 brake pulse of 0.35 s every 5 s on straights), learn 5 laps so the warm lap is not learned from | J.7 + `--warm-laps 2 --optimum-learn-laps 5` | 10 laps, **3 off-tracks** (lap 6 twice, lap 11), stopped | warm lap (1:52.34), then 1:50.11, 1:50.00, (1:50.22 seam), 1:50.24, (1:51.32 off), 1:50.24, 1:50.82, 1:50.18, 1:50.35: rejected. **Tyre temperature per lap matches J.7 to 1 C** (front 55/63/65/66 C on laps 1 to 4 against J.7's 55/64/66/66; rear 70/80/83/84 against 70/81/83/84): the weave and brake pulses add no heat that lasts, as the 2026-11 `--warmup` runs found. Option stays off. |

**Plan J closed (2026-12-13).** Passed: the grip plan, race pace **1:50.12** (J.7, from 1:50.36) and qualifying **1:49.57** median (from 1:49.90), best lap 1:49.44. Closed without gain: J1 front-grade throttle, J2 trail rate, the per-section learner (J.3 to J.5), the grip plan's gain and target (J.15 to J.17), the J5 setup re-screen with the grip plan (front wing 2, front anti-roll bar 9, pressures +10, front pressures 40, front camber -3.3) and J-warm. Finding for the next plan: **the front tyres run 20 C under their window whatever the setup or warm-up**, the rears near it; the car is rear-loaded and the fronts keep spare grip at six of eight corners. The next lever is where that spare front grip goes: later braking into the corners whose front grip stays spare (the brake point and the entry speed, not the mid-corner plan), which the grip plan does not move.

| J.23 | the closing lead, first form: **later braking everywhere** (`--optimum-brake-decel 11.0`, was 10.5) on J.7 | J.7 + brake-decel 11.0 | **stuck on the first flying lap** (x 598 z 464, the end of the first heavy braking zone; two reverse attempts, then stopped) | rejected: a later brake point at every corner overshoots the heaviest zone. The lead needs the per-corner form (a later brake point only into corners whose loaded front keeps spare grip), which is new code for the next plan. |
