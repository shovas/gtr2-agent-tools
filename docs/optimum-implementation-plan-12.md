# `optimum`, implementation plan L: exploit K.24, reach the real-world times (2026-12-14)

**Status: scheduled (user mission, 2026-12-14). Starts when plan K's current work ends**, which is when the K.24 qualifying run (K.25 to K.29) is recorded. Plan K (`docs/optimum-implementation-plan-11.md`) is then a record.

The user's mission text is summarised in section 7. Sections 1 to 6 are the working plan: the mission with my review changes, the cards in order, and how each card is judged.

## 1. Accepted baseline and targets

| Item | Value | Source |
|---|---|---|
| Race pace (10 clean flying laps, learning laps included) | **1:47.77** (L.60, 2026-12-16, mean of 20 laps in two runs, section 34; L.59 1:47.91, section 33; L.54 1:48.09, section 30; L.51 1:48.28, sections 25 and 26; L.50 1:48.53, section 23; L.49 1:48.64, sections 20 and 21; L.35 1:48.88, L.14 1:49.13, L.13 1:49.36, L.12 1:49.52, L.1 1:49.71, K.24 1:49.83) | L.35: L.14 + `--optimum-slip-axle 0.45` (model `optimum-l35`); its repeat the same day was 1:49.10, mean of the two 1:48.99 |
| Best trial run | 9 laps, mean 1:49.64 | K.23 (not a protocol result) |
| Best single lap | 1:49.40 | K.15 (learn-scale 0.97, went off in trial; not a protocol result) |
| Qualifying (median of 5 sessions' best clean lap, 27 L) | **1:46.75** (L.66, 2026-12-16, section 42; L.61 1:47.14, section 38; L.51 1:47.97, section 28; L.49 1:48.27, L.35 1:48.54, L.14 1:48.81, L.1 1:49.28, Q-grip 1:49.57, K.24 1:49.53) | plan J, plan K, plan L |
| Race best lap (light-fuel protocol) | **1:47.96** (L.51, 2026-12-15, section 26; L.49 1:48.35, L.35 1:48.51, L.14 1:48.83, K.24 1:49.30, plan I 1:49.74) | 34 L start, trial laps at 15 to 6 L |
| M4 race mean | **1:48.500** | plan H |
| Real MC12 best race lap / qualifying / overall pole | **1:48.202 / 1:46.975 / 1:45.593** | user |

The targets are fixed. They are not relaxed or redefined.

**K.24, the full configuration to register (card L0):**
- Car: Maserati MC12, default setup, Soft tyres, 50 L (`FuelSetting=49`).
- Simulation mode with no aids. Speed-sensitive steering is 0/0.
- Track: Imola, with the weather and time of day the plan K runs used.
- Learning: 4 learning laps, then the plan is frozen. Event-scoped only, nothing stored.
- The command line, the git commit and the path and plan files, with their hashes.

## 2. Review of the mission: what I changed and why

1. **The qualifying run is already done (mission step 3.1).** K.24 ran five sessions at 27 L (K.25 to K.29). Best clean laps: 1:49.57, 1:49.50, 1:49.26, 1:49.53, plus the fifth. Every impact that marked a lap unclean was at the seam at x 14.4, z -8.2. L1 records the result and goes straight on to the race-best-lap protocol.
2. **Straight-line drive is a known limit candidate; L2 must test it, not assume it.**
   - Plan H's time-loss map put about 1.4 s in full-throttle sections, where the car book's drive overstates the car.
   - Plan I found no gearing or wing change that beat the default setup.
   - The mission warns that a slow straight may come from the corner exit before it. L2 therefore measures exit speed and carries its effect down each straight, before any time is booked as "power".
   - If the drive gap survives that check, it is a candidate physical limit for section 13.10. It would need a validated acceleration model (L4) to show it.
3. **Human reference telemetry: none to be had offline.**
   - The game's own replays (`ReplayData`) of AI laps are the practical source of full AI laps. L3 drives AI laps through the existing tools and records the aggregate channels only.
   - Public human telemetry for this car and track is unlikely to exist. One short search, then the item is closed with the result written down.
   - Neither source is ever used as the driving model's path or commands.
4. **The modelling budget is capped.** L4 has a stop condition: if the short-horizon model cannot predict the *sign* of two known changes it was not fitted on (K.16 against K.22 at the 2540 to 2620 m corner, and K.11 at 1940 m) within two working blocks, the model is narrowed, not grown.
5. **Order changes.** The prior-art scan (mission section 11) moves before the path optimisation (L5): Stage B should reuse a proven method, such as TUMFTM's minimum-time optimiser or a collocation formulation, rather than one invented here. Each source's licence is checked before any code is adapted. The repo's own code remains the base.
6. **Kept as in plan K:**
   - The 2 to 3 failure rule per mechanism.
   - The pre-registration paragraph before each game run (mechanism, region, expected gain, failure modes, offline evidence).
   - Short screening runs before 10-lap sessions.
7. **Cut:** a full setup sweep. Setup cards (L8) need a model-predicted interaction first.

## 2b. Amendments (user review, 2026-12-14), these override sections 2 and 3 where they differ

1. **Two tracks in parallel.**
   - **Track A:** practical minimum-time trajectories from the measured acceleration envelopes (L2's a(v), the measured lateral and braking limits), point-mass dynamics, materially different legal lines and feasible speed profiles. It screens candidates now.
   - **Track B:** Horizon-based dynamic modelling (L4), validated step by step, which refines the predictions over time.
   - A failed calibration never stops trajectory work.
2. **L4 validation, with a budget of about 60 to 90 minutes before reassessing.**
   - What to predict: position, speed, yaw response, minimum and exit speed, and sector time.
   - Validation cases come from the modelled corner, or transfer to it is shown.
   - One unseen intervention is held back for a prospective test.
   - If the model falls short, narrow it to one measurable question and carry on with Track A.
3. **L5 optimises elapsed time directly.**
   - It accounts for the entry and exit state, the following straight and its braking, the footprint, actuator limits and tracking uncertainty.
   - A local gain is rejected if it moves an equal or larger loss into a neighbouring sector.
   - Observed lap noise is reported apart from the model's prediction uncertainty.
   - The 0.2 s minimum per corner is **removed**: smaller gains count when the mechanism generalises across the lap.
   - Several materially different legal lines are evaluated; Stage A is not assumed near-optimal.
4. **The offline parts of L6 and L7 come before L5:** bypassed braking guards, acceleration and braking discontinuities, grip learning overwriting incident reductions, rear-axle limits missing from the front-grip estimates, unrealistic speed targets used to make throttle demand. K.24 stays as it is; no unrelated runtime changes are bundled into one experiment.
5. **New card L10, qualifying optimisation.**
   - Question: why K.24 improved race pace (-0.29 s) but not qualifying (-0.04 s).
   - Work: a separate qualifying ledger (27 L, 7 laps, 5 sessions), optimised for peak performance: low-fuel handling, peak grip, preparation efficiency, trajectory and setup interactions.
   - The race policy is not assumed optimal for qualifying, and the qualifying rules are unchanged.
6. **No early limit claims.**
   - A limit of a subsystem, controller, model or method does not show that a target is unreachable. Before any such claim: alternative lines, combined capability, setup interactions and comparability with the 2004 car are checked, and the open uncertainty is stated.
   - An exhausted approach leads to a new evidence-driven one.
   - L2's "exits are front-limited, so the plan's exit is an upper bound" describes the current line and controller only.
7. **Throughput.**
   - Prior-art research moves before L4 and L5, and missing reference telemetry blocks nothing.
   - The 2 to 3 failure rule applies to single hypotheses, not to whole promising architectures.
   - **Each block produces and evaluates at least one genuine minimum-time trajectory candidate.**

**Revised order:** L0, L1, L2 (done or running) -> L4b prior art (short) -> L6/L7 offline audit -> **Track A (L5a) and Track B (L4) in parallel** -> game tests -> L9 full lap -> L10 qualifying, alongside where it reuses the same tools.

## 2c. Principle: adaptive driving, not lap scripting (user review, 2026-12-14; input, not orders)

The lap-time targets stand. Gains must come from a driver that reacts to the car, not from a lap that works only when repeated identically. These principles join the standing constraints (no hardcoded per-corner fixes, event-scoped learning, human-like inputs):
1. The precomputed minimum-time path and plan are a preferred reference, not an instruction. When the car is off its plan, the driver should find the best feasible continuation from where it actually is.
2. Gains should be general physical relationships (braking from the measured deceleration, the friction ellipse, curvature), not location-specific exceptions. L.1, L.12 and L.13 are of this kind: one braking-law gain and one plan deceleration for the whole lap.
3. Exploratory learning may end after a fixed number of laps. Adaptation to the car's changing state (tyre wear and temperature, fuel, grip) should continue throughout the run.
4. A grip-fraction reading is not a grip loss by itself: weigh it against tyre demand and the car's state.
5. Report robustness alongside lap time. A faster driver that works only under narrowly repeated conditions is not a better driver.

**First audit of the accepted model (L.13), from the code (qualitative; to be quantified by L11 and L12):**

| Part | Source | Live? |
|---|---|---|
| Path (x, z, curvature, room to the lines) | precomputed from track geometry (`optimum_path.npz`) | fixed for the run |
| Speed plan | precomputed (`optimum_plan_lam.json`), braking zones rebuilt at a physical deceleration | event-learned factor per 250 m section over 4 flying laps, then **frozen** |
| Braking | the plan's deceleration plus a gain on the speed excess at the preview point, through the measured brake map | recomputed every loop from the actual speed and distance |
| Steering | tracker on the path: position, heading, speed, yaw rate | every loop |
| Throttle | full while under the plan; unwind and overlap gates by curvature and lateral demand | every loop |
| Gears | look-ahead from geometry, rpm and lateral load | every loop |
| Slip governor | general thresholds on live wheel grip and load | every loop |
| Tyre wear, temperature, fuel | read (wear from game memory) but **not used** by L.13's plan | indirect only, through the governor and the tracker |
| Tuned constants (ff 1.9, slip 0.4, gear-lat 14, unwind 0.006 and 12, ...) | developed at Imola in the MC12 only | generality **not established** |

Existing evidence: the same L.1 driver ran at 27 L (qualifying) and 50 L (race) without retuning; L.7 to L.9 drove three different legal lines without retuning, all clean. Neither is a disturbance test.

**New cards (small, run alongside the lap-time work; they do not block it):**
- **L11, learning ablation** (superseded by plan M section 1b item 1: four configurations, the fourth after M3): L.13 with learning off (`--optimum-learn` removed), and with learning that never freezes (`--optimum-learn-laps 0`), each over 7 flying laps against L.13. This measures how much the lap depends on the event-learned speed profile, and whether continuous adaptation costs or gains anything.
- **L12, robustness baseline:** in the offline plant first (`gtr2-corner-sim.py`): randomised entry offset (±0.25 to 0.5 m), entry speed (±2 to 5 %) and heading (±1 to 3 degrees), with held-out cases. Measure staying on track, recovery distance and time lost. Then a small in-game form by a brief, human-rate throttle or steering disturbance at random places. Fuel and tyre condition come from the existing 27 L and 50 L sessions and from the last laps of a stint.
- **L13, continuous vehicle-state adaptation:** feed measured tyre wear, temperature and fuel into the plan's speed factors during the trial, gated by demand-aware grip estimates (principle 4).
- **Later, with evidence:** local replanning from the actual state (Horizon's predictive model over optimum's global plan, Track B). (A check on another track or car is scrapped: user, 2026-12-14, Imola and the MC12 only for now.)

## 3. Cards, in order

| Card | Work | Done when |
|---|---|---|
| **L0** | Verify and register K.24: replay the configuration from the commit; re-read the K.24 laps from the log; write the registration (section 1) to `scripts/driving_models.json` as `optimum-k24` | The model name reproduces the command; the lap times match the log |
| **L1** | Baselines on K.24: record the qualifying run (K.25 to K.29) against Q-grip; run the light-fuel race-best-lap protocol | Both results recorded separately from race pace |
| **L2** | K.24 time-loss ledger: per corner and following straight, every quantity in mission section 4, with exit-speed carry-over; a ranked list with uncertainties (lap-to-lap std) | A ranked table in this doc; the top item picks L4's corner |
| **L3** | Reference laps: complete timed AI laps (aggregates only); one search for human telemetry | AI aggregates beside L2; the human-telemetry result written down |
| **L4** | Closed-loop short-horizon model of the top corner and the straight after it. Reuse Horizon's plant, tyre, actuator and identification code. Fit on K.24; validate closed-loop on held-out laps and on changed controller inputs (K.11, K.16, K.22) | Predicts the direction and rough size of held-out changes; stop rule in section 2.4 |
| **L4b** | Prior-art scan, mechanisms only, with licences: TUMFTM, Stanford DDL, ETH MPCC, Berkeley LMPC, F1TENTH | A table of the methods to adopt, with code links and licences |
| **L5** | Minimum-time optimisation of that corner and straight. Start from Stage A; apply boundary, footprint, steering-rate and pedal-rate limits; regenerate every dependent quantity (mission section 6). Not K.19's mean-path shift | An offline elapsed-time gain over the corner and the following straight with no loss moved next door, a legal path, prediction uncertainty stated; then a game screening run |
| **L6** | Controller separation (mission section 7): the K.24 guard audit first (which guards run after the acceleration-law early returns); then a feasible speed trajectory, usable acceleration with gear torque and overlap, braking feasibility, stability | The audit in this doc; one game test of the coherent law |
| **L7** | Event-scoped learning fixes (mission section 8): keep incident-based reductions, per-axle capability, artifact rejection, feasible boundaries | Offline: plans with no impossible boundary demands; then the race protocol |
| **L8** | Hybrid Optimum/Horizon local optimiser, only if L2 or L5 shows tracking is the limit; setup cards only where L4 predicts an interaction | Pre-registered tests |
| **L9** | Expand successful mechanisms to the full lap; repeat until the targets are met or a physical limit is shown with a validated model | |

**Minimum for each development block:** at least one implementation or game experiment on trajectory optimisation or predictive control (L4 to L6), not only documents.

## 4. Acceptance (unchanged, the user's rules)

- **Race:** ten clean flying laps, learning laps included; mean at least 0.1 s under the current accepted race base (the latest in section 1's table; L.14, 1:49.13, at 2026-12-14; K.24's 1:49.83 at plan start).
- **Qualifying:** median of five fresh sessions' best clean lap at 27 L.
- **Race best lap:** the light-fuel protocol.
- **Clean laps:** seam impacts with no speed loss count as clean. Off-tracks are judged by geometry, all four tyres beyond the line.
- **Productivity:** measured by accepted lap-time gains, credible recoverable time found, validated model gains, blockers resolved and reliability. Not by cards closed, commits or command-line options.

## 5. Constraints (unchanged)

- Simulation mode, no aids, human-like inputs.
- Geometry-based track limits.
- The game AI's line and recorded commands are never a reference.
- Event-scoped learning only, no stored maps.
- No hardcoded per-corner fixes.
- No game-physics edits.
- No unauthorised changes or pushes.

## 6. State

| Card | State |
|---|---|
| L0 | **done**: `optimum-k24` in `scripts/driving_models.json` (extends optimum-g160 on base sv2gowo-sss0; resolved options checked equal to the K.24 command, only the shared base differs, which explore adds too); K.24 laps re-read from `full_20261214_082753.csv` (mean 1:49.83). K.25 to K.29 recorded: qualifying median 1:49.53, not a pass against Q-grip 1:49.57 |
| L1 | **done**: K.24 race best lap, 2 sessions at 34 L (learning laps 1 to 4 heavier, trial laps 5 to 7 at about 15 to 6 L; 20 L runs dry before the first trial lap at 3.4 L a lap), 14 flying laps, 0 off-tracks, seam impacts only. Best clean laps 1:49.45 and **1:49.30** (lap 6 of session 2): **race best lap 1:49.30, -0.44 s against plan I's 1:49.74**; RL1 1:48.202 is 1.10 s away. Fuel reverted to 49. |
| L2 | **done**: section 6b; ranked by exit deficit; the exits are front-limited, so L4 starts on unit 4 |
| L4 (Track B) | started: Horizon model refitted on 2026-12-13 logs, tested on 2026-12-14 (K.24 era): position 1 s ahead median 0.47 m (cornering 0.69 m), yaw and sideslip more than twice as good as holding; slide onsets still missed. `horizon_model_k24.json` |
| L5a (Track A) | first candidates: section 6c; legal lines -0.11 to -0.19 s per window (point mass); execution gaps 0.5 to 0.9 s on units 5 and 6 |
| L5a in the game | **open**: L.7, L.8, L.9 and L.18 gave no gain, all at the old line's speeds (the matched plan never reached the pedals); L.31 (speeds fixed) went off twice; L.30 (480 to 960 m) -0.09 s against its control, not a pass, kept to combine |
| L6 (pedals) | **productive**: L.1 (acceleration-law gain 0.9, 1:49.71), then the braking-zone series L.12 (11.0), L.13 (12.0) and L.14 (13.0 m/s^2, **1:49.13**, the race base); L.10 (unwind 15) and L.11 (gain 0.95) were not passes |
| L10 | qualifying on L.1: median 1:49.28 (pass against Q-grip 1:49.57); on L.14: **median 1:48.81, PASS (-0.47 s)**; one session lost to a gravel run-off at 3925 m |
| L4b | **done**: section L4b entry; candidate from it: front slip-angle cap at the measured peak |
| L3, L7, L8, L9 | open; the adaptive-driving cards (L11 to L13) are now plan M section 1b, and M1 with a small M2 baseline may run alongside |

## 6d. Self-review of plans L and M (2026-12-14, evening): fixes, gaps and next steps

1. **Session drift is not controlled.** Every pass since L.1 is compared with the previous base's laps from an earlier session, not run in the same queue. Session-to-session drift has been about 0.2 s, and four consecutive passes all point the same way. **Fix:** once the braking series tops out, run one control session of an earlier base (L.12) back to back with the incumbent. If the gap is much smaller than the logged gains, the chain of passes is partly drift, and the incumbent stands but the record says so.
2. **Records measured on older bases are stale.** Qualifying (1:49.28) and the race best lap (1:49.30) were measured on L.1 and K.24. **Next:** after the braking series, re-run the qualifying protocol and the race best lap on the incumbent. Harder braking at 27 L, with less mass, may gain more or may lock wheels: that is itself a robustness datum.
3. **Interactions are untested.** L.11 (gain 0.95) and L.10 (unwind 15) were judged on the 10.5 m/s^2 plan. With harder braking zones the best gain and gate may move. **Next:** one screen of the gain 0.95 on the incumbent (cheap, one option).
4. **The line lever was closed too early.** L.7 to L.9 ran at 10.5 m/s^2. A line that lets the car carry more speed matters more once braking is later and harder. **Next:** reopen L.8 (window 1925 to 2615) on the incumbent after the braking series.
5. **Margin is shrinking without a measure.** Each braking step takes more of the tyre. The seam impacts stay at the same place and speed, but there is no record of lock-ups, ABS-free wheel slip or distance to the limit in the braking zones. **Fix:** for each braking-series run, log the peak longitudinal slip and the minimum track clearance in the zones (the plan M section 1b item 6 metrics, applied now). This is the first, small piece of the robustness baseline the review asked for.
6. **The braking value is one global number.** That fits principle 2 (a general physical law), but the car's real capability varies with speed (aero) and with fuel and wear. The natural end of the series is not "the best constant" but braking zones from the measured envelope per speed band. This is the M3 capability estimate applied to braking. The env-plan attempt (rejected) did that with the p97 lateral envelope too, which was the part that went off. **Next, after the series:** braking-only envelope zones, lateral unchanged.
7. **Stint length limits degradation tests.** At 50 L a run is about 12 laps (`more laps via sessions, not fuel`), so natural tyre wear inside one session is small. Plan M item 7 (progressive degradation in the game) needs either consecutive sessions on the same tyres, if the game allows it without a pit stop reset, or the offline plant only. **Gap recorded; to check in M2.**
8. **Plan M's learning configuration B is "frozen after 4 laps", but the race protocol counts the learning laps.** Configurations A and C change the learning laps' own times, so the comparison must be by laps 5 to 10 as well as all ten. Noted for M1.
9. **Docs:** the state table above was stale (L.1 to L.14 missing); updated. Section 1's baseline table carries the incumbent; plan L section 4 now names the current base.

## 6e. Final review (2026-12-14, evening): additions to section 6d

1. **The seam window widened silently (a mistake to correct).**
   - Section 6d's seam rule says x 14.4 to 15.0, but L.14's lap-10 impact at x 13.9, z -8.0 was counted as clean without saying so. Same speed (23.3 m/s) and the same z band, so it is very likely the same seam.
   - **Fix:** the record now says so (here). From now on, any impact outside the stated window needs a speed-loss check from the full log (`impacts may be geometry seams`) before it counts as clean.
2. **Pass arithmetic:** means are compared unrounded. L.12 was 109.515 s, written as 1:49.52. Each record also keeps the unrounded mean, so a borderline pass cannot be decided by rounding.
3. **"Bisection" has been steps of 1.0 m/s^2.** That is fine while every step passes. At the first failing step, the next value is the midpoint between the last pass and the failure. Steps below 0.25 m/s^2 are not tested, because session noise (about 0.2 s) swamps them.
4. **A free robustness metric already exists:** kerb strikes per lap are in every SESSION line. L.1 to L.14 average about 2 to 3. If harder braking raises it, the car is running out of room at the entries. This is reported beside each braking step from now on, at no extra cost.
5. **Plan M can start without a new game slot.** M1's configurations A and C need only one option each (`--optimum-learn` removed; `--optimum-learn-laps 0`). They can take the next free game slots after the braking series. The offline parts of M2 (controller extraction, four-tyre limit) can be built while the game runs.
6. **The real qualifying target (1:46.975) is 2.3 s below the best qualifying median.** The race-pace levers will not close that alone. Plan I (setups) closed with no lever adopted at an older, softer braking. **Gap:** once braking settles, retest the plan I candidates that were nearly passes. A harder-braking driver may use a setup differently. This is a note only, not new work now.

## 6b. L2: the K.24 time-loss ledger (2026-12-14, `scripts/gtr2-ledger.py`, K.24 laps 1 to 10)

Units run from the plan's braking point to the next one, so each corner is booked with the straight it feeds. The car's lap is 110.3 s on these medians, the plan's 103.7 s.

| Unit (braking, apex, end, m) | Before apex | Apex to full throttle | Full throttle reached | Exit deficit carried down the straight | Straight-line drive and plan shape |
|---|---|---|---|---|---|
| 7: 3640, 3885, 4335 | +0.17 s | +0.17 s | 45 m after apex, 4.8 m/s under the plan | **+1.01 s** | -0.34 s |
| 4: 1925, 2095, 2395 (the 1940 m corner) | +0.09 s | +0.19 s | 70 m after, 7.2 m/s under | **+0.61 s** | -0.04 s |
| 6: 2950, 3140, 3640 | +0.08 s | +0.06 s | 20 m after, 3.2 m/s under | +0.61 s | +0.15 s |
| 8: 4335, 4525, 235 | +0.15 s | +0.10 s | 95 m after, 2.4 m/s under | +0.42 s | +0.48 s |
| 5: 2395, 2615, 2950 (the tightening left) | +0.07 s | +0.04 s | 20 m after, 2.0 m/s under | +0.33 s | +0.26 s |
| 2: 970, 1175, 1335 | +0.07 s | +0.08 s | 35 m after, 4.6 m/s under | +0.30 s | +0.02 s |
| 1, 0, 3 | +0.26 s | +0.13 s | | +0.26 s | +0.83 s |
| **Lap** | **0.9 s** | **0.8 s** | | **3.5 s** | **1.4 s** |

**Findings:**
- **Consistency is not a lever.** Median minus best unit time sums to 0.68 s, at the noise level K3 measured. The exit carry-over at the run's own best exit speeds sums to 0.27 s.
- **The time against the plan is made at the corner exits, not on the straights.**
  - From the apex the car holds about 0.27 throttle for 20 to 95 m: the lateral-demand unwind gate, the maintenance floor and the slip governor (10 to 27 % of rows).
  - It reaches full throttle 2 to 7 m/s under the plan and keeps that gap down the whole straight. Where the gap stays constant at full throttle (units 4 and 7), the car's drive matches the plan's.
- **The exits are front-limited, so the plan's exit is optimistic.**
  - At those exits the front tyres slide over 50 to 60 % of the patch at 15 to 17 m/s^2 of lateral load. The plan's combined ellipse is 22.5 m/s^2.
  - Earlier throttle on this rear-drive car takes load off the front, which is what K.7 (offs at 2140 to 2155 m with no front grip) and K.13 to K.14 (exit offs without the gate) showed.
  - **The 3.5 s carried down the straights is an upper bound, not recoverable time.**
- **The path is geometrically sound.** It uses the full width (car about 1 m from the inside edge at the apexes, the outside kerb at the exits) and the car tracks it within about 1 m (lap-to-lap sd 0.1 to 0.3 m).
  - The credible gain is a **different corner shape for a front-limited car**: a later apex and tighter entry that straighten the exit, so full throttle comes sooner and the car runs less lateral load on exit.
  - That is a minimum-time question (L5) that needs a front-limit model (L4), not a throttle lever.
- **Measured full-throttle acceleration** (K.24, near-straight rows): 6.7 m/s^2 at 26 to 34 m/s, 5.5 at 39, 4.5 at 49, 3.1 at 59, 2.0 at 69. Straight-line drive and plan shape cost 1.4 s against the plan, mostly in units 3 and 8.

**Ranking for L4 and L5:**
1. Unit 7, the double-apex corner from 3640 m. The largest exit deficit and the largest apex-to-full-throttle loss.
2. Unit 4, the 1940 m corner. A regression case, with the most exit time lost after the apex.
3. Then units 6, 8 and 5.

**Uncertainty:** each unit's lap-to-lap sd is 0.03 to 0.07 s; the plan-relative figures are upper bounds. **L4 starts on unit 4** (1925 to 2395 m). It has a shorter span than unit 7, is a single apex with known off-track cases (K.7, K.9, K.10) and successful traversals, and is a mission-named regression corner. Unit 7 follows once the model predicts unit 4.

## 6c. Track A, first minimum-time candidates (L5a, 2026-12-14, `scripts/gtr2-mintime.py`)

**The measured envelope** (K.24 laps 1 to 10, 97th percentile of clean rows):
- Lateral: 17 to 20 m/s^2 at 22 to 52 m/s, falling to about 13 above 60 m/s. Above 60 m/s the car rarely corners at the limit, so these bins understate it.
- Braking: 10 to 16 m/s^2.
- Drive: L2's a(v).

**Point-mass check of the envelope, current path, per ledger unit:**

| Unit (m) | 0: 235-630 | 1: 630-970 | 2: 970-1335 | 3: 1335-1925 | 4: 1925-2395 | 5: 2395-2950 | 6: 2950-3640 | 7: 3640-4335 |
|---|---|---|---|---|---|---|---|---|
| Car minus point mass (s) | -0.04 | -0.31 | -0.26 | +0.34 | +0.12 | **+0.64** | **+0.73** | -0.05 |

- Whole lap: 108.3 s with the 97th-percentile envelope, 111.8 s with the 90th.
- The per-unit model error is about ±0.3 s, as units 1 and 2 show, where the car beats the point mass. These are counterfactual model uncertainty, not the observed lap noise (unit sd 0.03 to 0.07 s).
- **This ranking replaces section 6b's plan-relative one for choosing work.** Unit 7, first against the plan, is at par with the car's own envelope. Units 5 and 6 (the tightening left and the corner after it) are where the car loses most against itself, then unit 3.

**Line search** (raised-cosine offset bumps, cross-entropy search, the car's centre at least 0.5 m inside the boundary lines and never tighter than the current path; each window runs to the next apex, so a gain cannot hide in the next braking zone):

| Window (m) | Observed median (sd) | Point mass, current path | Best legal line | Starts' spread |
|---|---|---|---|---|
| 1925 to 2615 (unit 4 into 5) | 15.10 s (0.04) | 14.87 s | **-0.107 s**, mostly at 2400 to 2525 m (into unit 5); the 1940 m corner itself is within 0.03 s of its optimum | 0.05 s |
| 2395 to 3140 (unit 5 into 6) | 18.01 s (0.07) | 17.14 s | **-0.185 s** | 0.05 s |
| 2950 to 3885 (unit 6 into 7) | 20.44 s (0.07) | 19.93 s | **-0.164 s** | 0.08 s |

**Reading:**
- The current path is not optimal: legal lines save 0.1 to 0.2 s per window in point-mass terms, with the search not yet converged (0.05 to 0.08 s between starts).
- The larger lever on the same windows is execution: the car is 0.2 to 0.9 s behind the point mass on its own path, at the exits.
- So Track A goes two ways:
  - (a) a whole-lap line optimisation with the regenerated plan, gearing and braking, screened in the game;
  - (b) a speed plan built from the measured envelope instead of the optimistic plan. This is the "unrealistic speed targets" audit item, and K.1's feasible planner revisited under the acceleration law.
- Neither is a claimed limit.

**Where units 5 and 6 lose against the point mass (car median of laps 1 to 10 against the point mass on the same path, measured envelope):**

| Unit | Loss | Where it is lost | Cause |
|---|---|---|---|
| 5, the tightening left | 0.63 s | 0.29 s by the apex (2520 to 2620 m), then 0.34 s down the straight | The apex speed is 26.1 against a feasible 28.6 m/s. The car corners at only 13.5 m/s^2 there (envelope 17 to 19), braking at 0.38 with overlap throttle through the whole turn. The car's own drive matches the point mass on the straight, so the straight only carries the apex deficit. The plan's minimum (26.2) is below the envelope: the plan is conservative here, not optimistic. |
| 6 | 0.45 s | almost all in the braking zone (2970 to 3095 m) | Braking peaks at 13.8 m/s^2 for one sample, then 9.8 to 7.6 at pedal 0.5 to 0.6. The envelope holds 14.5 to 15. Braking starts when the demand reaches 0.75 x 12.5 = 9.4 m/s^2 and is modulated by the straight-line map within a 300 m lookahead, so the car brakes early and light. |

**L6 audit (offline, longitudinal.py):**
- The envelope and braking-feasibility guards sit after the acceleration law's returns, so they never run in K.24. K.24 does not switch them on, so this changes nothing today. They are not re-enabled blindly.
- The law demands full throttle whenever the car is 0.3 m/s under the plan, and the binary unwind gate caps it at maintenance + 0.15 (about 0.27) while the plan's curvature is high. That is the 0.27 plateau at the 1940 m and 3880 m exits.
- An offline replay of a friction-ellipse exit cap (lateral envelope learned on laps 1 to 4, applied to laps 5 to 10):
  - It would raise exit throttle at 2085 to 2165 m (0.27 to 0.41-0.57) and at 3880 m (0.43 to 0.57-0.68), but the fronts already slide over half the patch there.
  - It would trim throttle at exits now at full.
  - The point mass puts unit 4's whole gap at 0.12 s, so its expected gain is small. **Not the first game test.**

**Next mechanism (pre-registration, Track A b): a speed plan from the car's measured envelope, with braking at the measured deceleration.**
- What it changes: the point-mass profile of section 6c replaces the plan's corner minimums and braking curves, built from the learning laps only (event-scoped).
- Where it should help: unit 6's braking (up to 0.45 s), unit 5's apex (up to 0.29 s plus the straight it feeds), unit 3.
- Expected: 0.3 to 0.8 s a lap if the car can track it, with ±0.3 s per unit of model uncertainty.
- How it could fail:
  - The 97th-percentile lateral is too high at the apexes (offs).
  - Later, harder braking unsettles the car into the tightening left (the K.8 spin case).
  - The acceleration law's onset rule still brakes early whatever the plan says.
- Offline check before the game: a closed-loop replay on the Horizon plant (Track B) of unit 5 and unit 6 with the new plan, and the law's braking onset against the measured envelope.

**Envelope speed plan: built, screened on the fitted car, rejected before the game (2026-12-14).**
- **Built:** `--optimum-env-plan PCT` (off by default) collects the lateral acceleration in pure cornering and the braking deceleration per 5 m/s band in flying learning laps 2 on. At the freeze it rebuilds the plan from them (`longitudinal.env_plan`: cornering limit and ellipse-reduced braking, no drive pass). Event-scoped, nothing stored.
- **Offline, from K.24's laps 2 to 4:** the plan raises the corner minimums at 465 m (33.4 to 35.1), 1470 (22.1 to 24.0), 2610 (26.2 to 31.0), **3140 (21.9 to 32.0)** and 4515 (24.7 to 28.6) m/s.
- **Screened on `scripts/gtr2-corner-sim.py`:** the fitted Horizon car (`horizon_model_k24.json`) driven closed-loop by pure-pursuit steering and speed-error pedals, base plan first.

| Stretch | Driven plan on the model car | Envelope p90, p95, p97 |
|---|---|---|
| 2950-3300 m | on track, 9.74 s (game 9.53 s) | **off at 3153 to 3156 m** (the S, curvature changes sign at 3110 m) |
| 2395-2750 m | on track, 9.36 s (game 9.19 s) | **off at 2628 to 2632 m** (the tightening left) |
| 1925-2300 m and 4335-4700 m | off: the simple model driver fails where the game car does not | screen not valid here |

- **Reading:**
  - Where the screen is valid (the base plan stays on track, time within 2 %), raising the corner speeds to the point-mass envelope puts the car off. A point mass ignores the yaw transient of a direction change and the tightening radius.
  - The envelope plan is **not taken to the game**.
  - The point-mass gaps of section 6c at units 5 and 6 are therefore not all available as corner speed. The braking-zone share is a separate question (next).
- **Track B status:**
  - The model car with a simple driver reproduces the game's time within 2 % on two stretches and fails on two. The driver, not the fitted car, is the weak part: the plant's open-loop prediction is 0.5 to 0.7 m at 1 s.
  - Next for B: give the model car optimum's own steering (the tracker) instead of pure pursuit, so the screen covers the whole lap.

**Next game test (pre-registration): later, harder braking from the law's onset.**
- Mechanism: in K.24 braking starts when the demand to reach the coming minimum reaches 0.75 x 12.5 = 9.4 m/s^2. The pedal follows that demand, so the car brakes early at 8 to 10 m/s^2 while it shows 14.5 to 15 (unit 6, 2970 to 3095 m, about 0.45 s against the point mass). With the onset at 0.9 (11.25 m/s^2) braking starts later and the demand, hence the pedal, is higher. The corner minimums are unchanged.
- Expected: 0.1 to 0.3 s a lap from units 6, 5, 8 and 3's braking zones.
- How it could fail: arriving hot into the tightening left (the K.8 rear-saturation spin), or front lock-ups.
- Base: K.24 at 50 L. Screen: 7 flying laps (4 learning + 3 trial, K.24's trial laps 5 to 7 median 1:49.70); a full 10-lap race protocol only if the screen gains.

**L10, first finding: why K.24 did not improve qualifying (2026-12-14).** Trial laps (5 to 7, after the freeze) of K.24 at 50 L and at 27 L (K.25, K.27, K.28):

| Run | Lap | Partial throttle | ...at or over the plan | ...under the plan | Lateral p90 in partial | Front slide, lateral > 12 |
|---|---|---|---|---|---|---|
| K.24 race, 50 L | 109.7 s | 18.7 s | 3.0 s | 15.7 s | 17.5 | 0.48 |
| qualifying, 27 L | 109.5 to 109.7 s | 18.5 to 20.0 s | 2.4 to 3.4 s | 15.7 to 16.8 s | 17.4 to 17.8 | 0.48 |

- **The hypothesis "K.24 is capped by its plan, so a lighter car gains nothing" is rejected.** Only about 3 s a lap of partial throttle is at the plan; the rest is under it (exit gate, governor).
- At 27 L the car corners at the same lateral acceleration with the same front slide, and its trial pace is unchanged. 23 L is about 17 kg, a little under 1.5 % of the mass, worth about 0.1 to 0.2 s in drive and braking.
- **Measured since (added 2026-12-24, from the run records):** about 0.01 s a litre. Without practice, laps 2 to 7: 28 L against 50 L 0.14, 0.20 and 0.20 s faster in three groups of identical drivers (12 sessions a side); 39 against 50 L 0.09 s (2 against 4). After practice, laps 2 to 4: 18 L about 0.35 s faster than 50 L, for L.86 (2 runs on 50 L) and for `optimum-m1` (2 runs) alike.
- K.24's qualifying medians differ from its race pace mostly by the best-of-seven selection. J.7's larger light-fuel gain (0.55 s) probably went through its speed integral, which K.24 removed.
- **So qualifying improves through the same exit and braking mechanisms as the race; there is no qualifying-only lever in the current controller.** Still open for L10: a plan raised for the light car (plan I used a 1.08 scale on B_ff19), tyre preparation (first flying lap 0.6 to 0.8 s slower) and setup interactions.

**Optimiser review (user-supplied outside review, 2026-12-14), adopted in part.**

- **Correction:**
  - The SLSQP and COBYLA results show that *this formulation* stalls: raised-cosine offsets around a nested speed solver whose min/max switching puts kinks in the lap time. They do not show that no faster line exists.
  - The spread between starts (0.05 to 0.1 s) says there are several local optima, not that the search is done.
- **Adopted, in this order (time-boxed; the aim is faster measured laps, not a solver benchmark):**
  1. **Explicit squared-speed formulation.**
     - Variables: the lateral offset n_i and b_i = v_i^2 at every point.
     - Objective: elapsed time sum 2 ds / (v_i + v_i+1).
     - Constraints: track bounds on n; lateral b_i kappa_i(n) within the lateral limit; braking and drive (b_i+1 - b_i) / 2ds within their limits; a combined-grip ellipse.
     - Solver: scipy `trust-constr` with sparse Jacobians, compared with SLSQP from the same start, budget and constraints.
     - First case: fixed-path speed optimisation, where the problem is near-convex, as a check against the point-mass solver. Then joint path and speed.
  2. **Robustness across envelopes:** score each candidate under the p90, p95 and p97 envelopes. Prefer lines that gain under all three for the race protocol; qualifying may weight p97.
  3. **Independent validation:** the original point-mass evaluator, footprint and track-limit checks, continuous arc length and braking feasibility, then the closed-loop screen (`gtr2-corner-sim.py`) before any game run.
  4. **Richer path shapes:** a periodic B-spline (coarse to fine) instead of raised-cosine bumps, and `differential_evolution` (Sobol start) to explore materially different corner shapes before local refinement. COBYQA as one more derivative-free check.
  5. **Track B identification:** `scipy.optimize.least_squares` with bounds and a robust loss (soft_l1) for the Horizon fits (drive, brake response, steering-to-yaw, delays).
- **Considered, needs the user's go-ahead (a download):** CasADi + IPOPT, the method of TUMFTM's global_racetrajectory_optimization (direct collocation, automatic differentiation). Investigate if the scipy formulation in item 1 stalls on the whole lap. CVXPY and OSQP: later, only if needed.
- Numba stays the fast evaluator and the runtime path. Offline optimisers never enter the driving loop.

**Review item 1, first attempt (`scripts/gtr2-mintime-joint.py`, 2026-12-14, time-boxed): not usable yet.** Window 1925 to 2615 m, 5 m grid, p97 envelope:

| Formulation | Solver | Time | Result |
|---|---|---|---|
| Fixed path, speed only | SLSQP | 0.1 s | converged, 14.31 s |
| Fixed path, speed only | trust-constr | 166 s | converged, 14.11 s |
| Exact point-mass evaluator on the same path (2 m) | | | 14.73 s |
| Joint path and speed | SLSQP | 26 s | iteration limit, constraint violation 0.5; its line is **0.70 to 0.85 s slower** on the exact evaluator |

- **Two faults:**
  - On the same fixed path the formulation is 0.4 to 0.6 s more optimistic than the exact evaluator. The 5 m grid smooths the curvature peaks, so the apex speeds come out too high, and the combined constraint is applied on segment averages.
  - Finite-difference derivatives in scipy are too slow at the 2 m grid the evaluator needs (2.5 times more variables). trust-constr took 166 s on the fixed path alone.
- **Next for this item:** either analytic sparse Jacobians written by hand (the constraints are local, three-point stencils), or CasADi + IPOPT, which differentiates the same formulation automatically and is what TUMFTM uses. CasADi is a new download and waits for the user's go-ahead. Until then the cross-entropy and SLSQP-polished offset search (`gtr2-mintime.py`) stays the Track A tool.

**Braking onset 0.9 (pre-registered above), game screen 2026-12-14:** 7 flying laps at 50 L, 0 off-tracks: 1:50.33, 1:49.66, 1:49.43, 1:49.23, 1:49.48, 1:49.37, 1:49.40.
- Laps 1 to 7 average 1:49.56 against K.24's first seven at 1:49.90 (**-0.35 s**); trial laps 5 to 7 average 1:49.42 against K.24's 1:49.81 (-0.39 s).
- The impacts on laps 4 and 6 are at s 3108 to 3130 m, the kerb into the S where the known seam is (x 14.6 to 15.0, z -8.4 to -8.8, and x -5.9, z -0.8). Speed falls smoothly there under braking, so the laps count as clean.
- Full log `full_20261214_104746.csv`. **The 10-lap race protocol is running (L.1).**

**L.1, race protocol, braking onset 0.9 (K.24 + `--optimum-accel-law 0.9`, nothing else), 50 L, 10 flying laps, 0 off-tracks (2026-12-14):**
- Laps: 1:50.35, 1:49.80, 1:49.40, 1:49.44, 1:49.90, 1:49.89, 1:49.67, 1:49.52, 1:49.60, 1:49.54.
- **Mean 1:49.71, -0.12 s against K.24's 1:49.83: PASS** (user rule, at least 0.1 s faster over ten clean flying laps).
- Impacts on laps 2, 3, 4 and 9 are all at the known seam (x 14.4 to 14.5, z -8.1 to -8.3, 22.7 to 23.0 m/s), counted clean as in K.24 and J.7.
- **L.1 replaces K.24 as the race base** (model `optimum-l1`).
- The pass is narrower than the 7-lap screen (-0.35 s): laps 5 and 6 (1:49.90, 1:49.89) were slower than the screen's trial laps. Session drift remains about 0.2 s.
- Logs `explore_20261214_110515.drive.log` and the matching full log.

**L.1, qualifying protocol (27 L, 7 flying laps, 5 sessions, sessions L.2 to L.6, 2026-12-14):**
- Best clean laps: 1:49.27, 1:49.37, 1:49.28, 1:49.18, 1:49.37. **Median 1:49.28, -0.29 s against Q-grip's 1:49.57: PASS.** (K.24 had 1:49.53, not a pass.)

**L.14, qualifying protocol (27 L, 7 laps, 5 sessions, 2026-12-14 19:19 to 20:33):**
- Best clean laps: Q1 none, Q2 1:48.81 (seam impact x 14.4), Q3 1:48.96, Q4 1:48.80, Q5 **1:48.49**. **Median 1:48.81, -0.47 s against L.1's 1:49.28: PASS** (well above the 0.2 s confirmation threshold). New qualifying record; the best lap, 1:48.49, is still 0.29 s slower than the real best race lap (1:48.202). (Corrected 2026-12-15: this line had said it was faster.)
- Robustness: Q1 ran off at about 3925 m (Rivazza exit, gravel, 1.7 s beyond the line) on its first flying lap, recovered, ran off again at 3910 m and stopped in the gravel. One session in five lost: harder braking at low fuel has less margin there. Seam impacts on 5 laps (x 14.4 to 14.9) and one at x 13.9 (counted unclean, per 6e). Kerb strikes 0 to 6 a lap.
- Game repo: FuelSetting reverted to 49 (revert commit), status clean.

**L.14, race best lap (34 L, 2 sessions x 7 laps, 2026-12-14 20:34 to 21:06):**
- Best laps: R1 1:48.89 (three times), R2 **1:48.83** (seam impact x 14.4, counts clean). **Race best lap 1:48.83, -0.47 s against the L.1/K.24 record 1:49.30.** Real MC12 best race lap 1:48.202 is 0.63 s away.
- All 14 laps finished, no track-limit events; 6 seam impacts, all at x 14.4 to 14.9 (in the window). Laps 2 to 7 within 108.83 to 109.84 s. Game repo reverted to FuelSetting 49.
- Three laps with one impact were set aside, none of them a session best. Sessions Q4 and Q5 ran 6 laps. 0 off-tracks.
- Best single clean lap so far: 1:49.18. The game's fuel setting was restored to 49 (game commit 74a7cfc).
- Logs `explore_20261214_112722`, `_114329`, `_115931`, `_121537`, `_123148` (`.drive.log`).

**Whole-lap line candidate L.7 (Track A windows 1925 to 2615 and 2950 to 3885 m spliced into the path by `scripts/gtr2-path-splice.py`, the speed plan unchanged; point mass -0.20 s on L.1's envelope), 7-lap screen, 50 L (2026-12-14): rejected.**
- Laps: 1:50.66, 1:49.50, 1:49.93, 1:50.08, 1:49.33, 1:49.50, 1:49.89. Mean 1:49.84, against 1:49.78 for L.1's race first seven and 1:49.70 for its screen: no gain, +0.06 to +0.14 s.
- 0 off-tracks, but three laps hit the kerb into the S (x -4.6 to -5.8, z -2.2 to -2.5, 30 to 32 m/s, 93 to 122 m/s^2): a new, harder strike, faster than the known seam at the same place.
- Reading: the line moves the car on to the kerb at 3100 m, and the unchanged plan and learning do not use the line's higher feasible speed. A line candidate needs its own speed plan and a kerb-aware margin at the S. Kept as a tool, not as a base.
- Log `explore_20261214_125322.drive.log`.

**L.8, window 1925 to 2615 m alone (clear of the S kerb), 7-lap screen, 50 L (2026-12-14): rejected.**
- Laps: 1:50.46, 1:49.95, 1:49.78, 1:49.83, 1:49.80, 1:49.55, 1:49.60. Mean 1:49.85, against 1:49.78 for L.1's first seven: no gain.
- 0 off-tracks; the three impacts are all at the known seam (x 14.4 to 14.9, z -8.1 to -8.3, 23 m/s), so they count as clean.
- **Reading, L.7 and L.8 together:** a line that the point mass calls 0.1 to 0.2 s faster gains nothing when the speed plan and the learning stay the same. The line search's gain is mostly the higher speed that the line permits, and the car does not take it. The next line test must come with its own speed plan (Track A item (b)), or the line lever is closed for this plan.
- Log `explore_20261214_142916.drive.log`.

**L.9, the L.8 line with its own speed plan (corner speeds scaled by the square root of the curvature ratio, -3 to +4 %, in 1925 to 2615 m only; `optimum_plan_l9.json`), 7-lap screen, 50 L (2026-12-14): no gain.**
- Laps: 1:50.54, 1:49.61, 1:49.72, 1:49.55, 1:49.68, 1:49.77, 1:49.70. Mean 1:49.80, against 1:49.78 for L.1. 0 off-tracks; one seam impact (counted clean).
- **The line lever is closed for plan L:** the line alone (L.7, L.8) and the line with a matched plan (L.9) are within the noise of L.1. The point mass's 0.1 to 0.2 s per window is not available to this driver; its loss is execution at the exits (section 6c), not the line.
- Log `explore_20261214_144615.drive.log`.

**L.10, the unwind gate only where the lateral demand is at least 15 m/s^2 (L.1 has 12; the 1940 m apex needs 17.5, so it stays gated), 7-lap screen, 50 L (2026-12-14): rejected.**
- Laps: 2:37.45 (a slow first lap with no off-track and no impact recorded), 1:50.49, 1:50.61, 1:50.69, 1:49.36, 1:49.74, 1:50.53. Laps 2 to 7 average 1:50.24, against about 1:49.7 for L.1: +0.5 s.
- 0 off-tracks; three seam impacts.
- Opening the throttle at the medium exits costs time: the gate at 12 is protecting those exits, not capping them. Bisection between 12 and 15 is not worth a run, given this size of loss. The exit lever has to come from the throttle law itself, not the gate threshold.
- Log `explore_20261214_150247.drive.log`.

**L.11, acceleration-law gain 0.95 (L.1 has 0.9), 2026-12-14: race protocol not passed.**
- Screen (7 laps): 1:50.38, 1:49.98, 1:49.41, 1:49.54, 1:49.57, 1:49.56, 1:49.26; mean 1:49.67.
- Race protocol (10 flying laps, 50 L, 0 off-tracks, one seam impact): 1:50.38, 1:49.61, 1:49.82, 1:49.58, 1:49.64, 1:49.54, 1:49.54, 1:49.67, 1:49.56, 1:49.39. **Mean 1:49.67, -0.04 s against L.1's 1:49.71: not a pass** (user rule 0.1 s). L.1 stays the base.
- The two sessions agree (1:49.67 each), so the gain from 0.9 to 0.95 is real but small, and the braking-gain lever is near its top. Logs `explore_20261214_152006` and `_153619`.

**L.12, the plan's braking zones rebuilt at 11.0 m/s^2 (L.1 has 10.5; section 6b: the car shows 14.5 to 15 m/s^2 at unit 6 and brakes early and light), 2026-12-14: race protocol PASS.**
- Screen (7 laps, all clean): 1:50.35, 1:49.52, 1:49.59, 1:49.49, 1:49.46, 1:49.43, 1:49.34; mean 1:49.60.
- Race protocol (10 flying laps, 50 L, 0 off-tracks, one seam impact): 1:50.24, 1:49.45, 1:49.66, 1:49.34, 1:49.54, 1:49.61, 1:49.37, 1:49.39, 1:49.39, 1:49.16. **Mean 1:49.52, -0.19 s against L.1's 1:49.71: PASS.**
- **L.12 replaces L.1 as the race base** (model `optimum-l12`). Under the acceleration law, 11.0 is clean; in plan H, under the speed-error law, it spun (H.19 to H.24, H.65). Next by bisection: 12.0.
- Logs `explore_20261214_155821` and `_161431`.

**L.13, braking zones rebuilt at 12.0 m/s^2 (bisection step after L.12), 2026-12-14: race protocol PASS.**
- Screen (7 laps, all clean): 1:50.09, 1:49.28, 1:49.31, 1:49.34, 1:49.54, 1:49.33, 1:49.26; mean 1:49.45.
- Race protocol (10 flying laps, 50 L, 0 off-tracks, two seam impacts): 1:50.03, 1:49.27, 1:49.46, 1:49.36, 1:49.21, 1:49.16, 1:49.42, 1:49.35, **1:48.95**, 1:49.39. **Mean 1:49.36, -0.16 s against L.12's 1:49.52: PASS.** The first lap under 1:49.
- **L.13 replaces L.12 as the race base** (model `optimum-l13`). Next: 13.0, toward the 14.5 to 15 the car shows.
- Logs `explore_20261214_163642` and `_165254`.

**L.14, braking zones rebuilt at 13.0 m/s^2, 2026-12-14: race protocol PASS.**
- Screen (7 laps, all clean): 1:49.77, 1:49.33, 1:49.13, 1:49.04, 1:49.37, 1:49.26, 1:49.18; mean 1:49.30.
- Race protocol (10 flying laps, 50 L, 0 off-tracks, three seam impacts at x 13.9 to 14.9, z -8.0 to -8.3, 23 m/s): 1:50.07, 1:49.01, 1:49.08, **1:48.82**, 1:49.12, 1:49.05, 1:48.96, 1:49.15, 1:49.02, 1:49.00. **Mean 1:49.13, -0.23 s against L.13's 1:49.36: PASS.**
- **L.14 replaces L.13 as the race base** (model `optimum-l14`); best lap 1:48.82. M4 1:48.500 is 0.63 s away. Next: 14.0.
- This is a general physical gain (one deceleration for every braking zone), in line with section 2c.
- Logs `explore_20261214_171446` and `_173106`.

**L.15, braking zones rebuilt at 14.0 m/s^2, 2026-12-14: race protocol not passed.**
- Screen (7 laps, 0 off-tracks, two seam impacts): 1:49.71, 1:49.14, 1:49.05, 1:48.85, 1:48.86, **1:48.79**, 1:49.02; mean 109.060 s (1:49.06); kerb strikes 2.0 a lap.
- Race protocol (10 flying laps, 50 L, 0 off-tracks): 1:49.59, 1:49.26, 1:48.96, 1:49.04, 1:49.11, 1:48.98, 1:48.96, 1:48.78, 1:48.92, 1:48.95. **Mean 109.055 s (1:49.06), -0.073 s against L.14's 109.128 s: not a pass.** Kerb strikes 1.8 a lap, no higher than at 13.0.
- Impacts: five in the seam window (x 14.3 to 14.5), two at x 13.8, z -7.9 to -8.0 (same speed, just outside the stated window: section 6e item 1, unverified, and irrelevant here since the run did not pass), and one at the known S kerb (x -6.2, z -1.0, 29 m/s).
- First failure of the series: per section 6e item 3, the next step is the midpoint, 13.5 m/s^2. The gain flattens above 13: the braking lever is nearly spent.
- Logs `explore_20261214_175255` and `_180903`.

**L.17, acceleration-law gain 0.95 on L.14 (section 6d item 3, the interaction retest), 7-lap screen, 2026-12-14: rejected.**
- Laps: 1:49.79, 1:49.62, 1:49.05, 1:49.08, 1:48.87, 1:49.03, 1:48.99; mean 109.204 s, against 109.159 s for L.14's first seven: +0.05 s. 0 off-tracks, one impact at the S kerb (x -6.1, z -1.0, 29 m/s). The gain stays at 0.9.
- (L.16, braking at 13.5 m/s^2, was skipped: 14.0 gained only 0.073 s, so a half step cannot be expected to clear 0.1 s.)
- Log `explore_20261214_183050.drive.log`.

**L.18, the L.9 line and matched plan (window 1925 to 2615 m) on L.14 (section 6d item 4, the line reopened under harder braking), 7-lap screen, 2026-12-14: rejected.**
- Laps: 1:49.95, 1:49.01, 1:49.15, 1:49.11, 1:48.99, 1:49.39, 1:48.95; mean 109.221 s against L.14's 109.159 s: +0.06 s. 0 off-tracks, two seam impacts.
- The line lever stays closed: no gain at 10.5 or at 13.0 m/s^2.
- Log `explore_20261214_184702.drive.log`.

**Drift control (section 6d item 1): L.12 re-run late in the day, 7 laps, 2026-12-14 19:03.**
- Laps: 1:50.21, 1:49.42, 1:49.45, 1:49.23, 1:49.30, 1:49.38, 1:49.31; mean 109.471 s. 0 off-tracks, one seam impact.
- L.12's first seven earlier in the day: 109.597 s (screen) and 109.601 s (race protocol). **Drift: about 0.13 s faster later in the day.**
- L.12 now (109.471) against L.14's first seven (109.159): 0.31 s. The logged L.12 to L.14 gain was 0.39 s (10-lap means). So **most of the braking series' gain is real; about 0.1 s of the chain is drift.** L.14 stands as the base, and its 1:49.13 is a slightly optimistic number against L.12.
- **Consequence for the method:** from now on, a candidate that passes by less than about 0.2 s gets a same-queue confirmation (the base run directly before or after it) before it is adopted.
- Log `explore_20261214_190315.drive.log`.

## 7. Mission text (user, 2026-12-14, as given)

The user's file "Mission: Exploit the K.24 breakthrough and achieve real-world lap times", sections 1 to 13, is the authority where this plan and the mission differ. Summary of its sections:

1. Recognise K.24, K.23, K.15; preserve and register K.24; verify against the repo and logs; the targets above, not relaxed.
2. Change strategy: no more overnight tuning of release rates, overlap thresholds, speed factors, curvature thresholds or maintenance throttle without a measured mechanism. Favour gains of several tenths.
3. Establish K.24's qualifying and race-best-lap potential first; keep the three protocols separate.
4. Refresh the time-loss ledger on K.24, including exit-speed carry-over and governor time. Get complete AI reference laps; look for human telemetry. Rank recoverable losses.
5. Closed-loop modelling: reuse Horizon, start with one corner, validate closed-loop on held-out data, predict the direction of changes; not an open-ended simulator project.
6. Minimum elapsed time, not minimum curvature: start at the top ledger corner; Stage B or collocation; account for dynamics, limits and uncertainty; regenerate every dependent quantity; not K.19's method.
7. Separate trajectory planning from acceleration demand. Audit the guards K.24 bypasses. Build a coherent law with gear torque, engine braking and overlap. Retest K.1's feasible planner.
8. Event-scoped learning: keep incident data, per-axle limits, artifact rejection, fuel, temperature and wear, real force use, feasible output.
9. New architecture if tracking limits: a hybrid Optimum/Horizon short-horizon optimiser, NMPC, MPCC, ILC. Revisit 100 Hz, interpolated steering and nonlinear feedforward on K.24.
10. Setup only where justified by telemetry and the model; check comparability with the real references; no physics edits.
11. Prior art with working code: Stanford DDL, TUMFTM, ETH, Berkeley LMPC, F1TENTH. Extract mechanisms, respect licences.
12. Pre-register each game experiment; 2 to 3 failures per mechanism then new evidence; offline rejection; short screens.
13. Order: verify K.24, baselines, ledger, reference laps, largest opportunity, validated model, optimise a corner and straight, test, expand, continue until targets or a demonstrated limit.

**L.19, learn throughout + `--optimum-learn-up 0.03` on L.14 (50 L, 10 laps, 2026-12-14 21:50):** all clean (2 seam impacts at x 14.4). Mean 1:49.16 (109.161), +0.03 s against L.14 and +0.08 s against M1 C (learn-up 0.02). Rejected: a larger upward step does not find more speed; the learned factors are near their limit already.

**L.20, `--optimum-lat-max 23.5` on L.14 (screen, 7 laps, 2026-12-14 22:12):** all clean (1 seam impact). Mean 109.210 s, +0.05 s against L.14's first seven (109.159). Rejected; the lateral cap is not binding at 22.5.

**L.21, `--optimum-trail-rate 3` on L.14 (screen, 7 laps, 2026-12-14 22:28):** mean 109.269 s, +0.11 s against L.14's first seven (109.159). Rejected. One impact at x 13.9 (outside the seam window; lap 4 left unclean, decision unaffected). Kerb strikes fell to 1 to 2 a lap.

**L.22, `--optimum-trail-rate 1.5` on L.14 (screen, 7 laps, 2026-12-14 22:44):** all clean (1 seam impact). Mean 109.183 s, +0.02 s against L.14's first seven. Neutral, rejected. With L.21 (3: +0.11 s) the trail rate is bracketed; 2 stays. Kerb strikes 1 to 3 a lap.


## 7. User mission for the next 12 hours (2026-12-14, late)

User brief, integrated: continue plans L and M, reach M4 and advance adaptive qualifying. Stop global constant sweeps.

- **State (verified):** race base optimum-l14 109.128 s; race best lap on L.14 **1:48.83** (34 L protocol done 2026-12-14, supersedes K.24's 1:49.30; the brief's 1:49.30 predates it); qualifying median 1:48.81; learning off 109.678, frozen after 4 laps 109.128, throughout 109.085. Targets unchanged.
- **Closed unless a new mechanism justifies them:** global brake-decel above 13.0, accel-law 0.95, lat-max raise, learn-up step, fixed trail rate (1.5 and 3 bracket 2), the tested alternative line. L.23 (overlap-kappa 0.003) was already running when the brief arrived and is the last global sweep.
- **Block 1 (0-2 h):** ledger on L.14 race and qualifying logs; three largest losses each, split into braking/approach, minimum speed, exit and carry-over, gears, interventions, model error. Measure braking capability (speed, pedal, gear, lateral demand, load, slip, fuel, tyres, overlap) and reconcile the 13.0 planner, the 12.52 brake-map saturation and the 11.27 accel-law onset. Sustained, not peak, deceleration.
- **Block 2 (2-5 h):** braking-only envelope planner, lateral profile unchanged. Variants A incumbent, B speed-dependent planner, C runtime capability model, D both. Screen offline, game-test the best. Feeds M3 (capability from fuel, tyres, live evidence).
- **Block 3 (5-8 h):** exit execution from the ledger: state-dependent acceleration limit (actual lateral and yaw, axle use, unwind, sideslip, boundary clearance) instead of the planned-curvature unwind gate; check steering feedforward scrub. General relationships only. Line optimisation only with new evidence.
- **Block 4 (8-11 h):** qualifying ledger (low-fuel braking, peak grip, balance, tyre preparation, learning speed, line); selective plan I setup retest. Plan M D: first vehicle-state estimate separated from track knowledge, single writer of the speed scale; small robustness comparison.
- **Block 5 (11-12 h):** formal protocols with same-queue controls; report per section 7 of the brief.
- **Rule:** a mechanism that fails two or three times without new information is dropped for a materially different one.

**Block 1, refreshed ledger on L.14 (race `full_20261214_165313`, laps 2-10; qualifying Q5 `full_20261214_201758`):**
- Race and qualifying ledgers are almost identical unit by unit: the light car runs the same corner minimums (within 0.5 m/s) and the same braking points. **Qualifying is not using the lighter car**; the plan and the learner do not scale with fuel.
- **Loss 1, minimum speed under plan:** the car's corner minimum is under the plan's in every corner: unit 4 (Piratella, 1925-2395 m) 2.9 m/s, unit 1 2.0, unit 2 1.8, unit 7 (Rivazza, 3640-4335 m) 1.8, unit 3 1.2, unit 5 1.0. Front-tyre use at the apex is only 0.4 to 0.6 in units 1, 2, 4, 7 and the room at the apex is 1.5 to 6 m: the car is not at the grip or boundary limit there.
- **Loss 2, exit traction:** the slip governor (opt_why 1) cuts throttle 0.4 to 1.0 s per corner, about 5 s a lap in total; partial throttle another 1 to 3.5 s per corner. Rivazza (unit 7) has 23 to 25 steering reversals.
- **Loss 3, braking:** braking is not early. The car meets the plan's braking curve 4 to 9 m/s below the plan's straight-line peak (the plan is unreachable on the straights, power-limited), so onset is 13 to 57 m after the plan's. Deceleration achieved at pedal over 0.3 is 12.0 to 13.1 m/s2 on the straight-entry zones but 8.7 to 10.8 m/s2 on the curved entries (970, 2395, 2950 m), with median pedal 0.38 to 0.49 there. Braking costs about 0.35 s a lap against the plan, spread over all zones; the curved-entry zones are the braking opportunity, which is a combined-demand question, not a deceleration constant.
- **Reconciliation:** 13.0 m/s2 is achieved on straight entries (12.9 to 13.1 measured), so the planner constant matches straight-line capability; the 12.52 brake-map saturation is a pedal-to-deceleration map, exceeded at speed by aero load. The gap is on curved entries, where neither number applies.
- **Order:** loss 1 first (largest, and the tyres have margin), then loss 2 (block 3), then the curved-entry braking (block 2, via combined demand, not a new constant).

**L.23, `--optimum-overlap-kappa 0.003` on L.14 (screen, 7 laps, 2026-12-14 23:00; running when the brief arrived):** mean 109.329 s, +0.17 s against 109.159. Rejected. The last global sweep.

**Block 1 diagnosis, the minimum-speed loss is a throttle clamp (L.14 race, laps 2-10):** the car's corner minimum falls 15 to 45 m after the plan's and 1 to 3 m/s under it, with **no brake** (pedal 0.00 to 0.06) and the car under the plan's minimum for 0.75 to 1.8 s per corner (1925 m: 1.8 s). In those stretches the pedal law asks for full throttle (ff 0.48 to 0.66 plus fb 0.27 to 0.69; the law's own rule is full throttle under the plan), the slip governor is mostly not acting (opt_why 0 in 85 to 95 % of samples), yet the pedal sent is **0.27**: the K9 unwind gate's cap, maintenance + 0.15, applied while the *planned* curvature is over 0.006 and the turn has not opened ahead. The gate does not know the car is slower than the plan, so its lateral demand is lower than the plan's. Front use 0.4 to 0.6 there.
- **Mechanism K9c (new option `--optimum-unwind-ellipse L`):** keep the gate's region and its floor, but cap the pedal at maintenance + (1 - maintenance) x sqrt(1 - (a_lat / L)^2), a_lat the car's measured lateral acceleration, never under the K9 cap. At or over L the gate is K9 unchanged; with spare lateral grip it allows more throttle. General over the lap, no per-corner terms. Offline tests 17/17 pass. First screen L.24 at L = 20 (more conservative than lat-max 22.5).

**K9c/K9d screens on L.14 (7 laps each, 2026-12-14 23:18 to 2026-12-15 00:06):**
| Run | Change | Result |
|---|---|---|
| L.24 | `--optimum-unwind-ellipse 20` | 3 offs (3915 m Rivazza exit lap 1, 2598 and 2654 m Acque Minerali exit), stopped after 5 laps. Rejected |
| L.25 | ellipse 17 | 7 laps; laps 4 to 6 109.03, 108.83, 109.10; lap 7 off at 2593 m (Acque Minerali exit, 1.1 s). Rejected |
| L.26 | ellipse 20 + `--optimum-unwind-room 1.5` (K9d: extra throttle scaled by the predicted room to the outside edge over 1 s) | all clean, **no offs**; mean 109.543 (+0.38 s; laps 1 and 6 at 110.3 and 110.2). Rejected |

- **What this established:** the K9 clamp is real (pedal 0.27 against a full-throttle demand), and releasing it by lateral grip gains on some laps but runs the car out of road at the two exits where the path's room is smallest (Acque Minerali, Rivazza). With the room check the extra is mostly suppressed (pedal at 1925 m still 0.27) and the car is no faster. The minimum still falls 35 to 40 m after the plan's and 2 to 4 m/s under it even where the extra was allowed: part of the minimum-speed deficit is the plan's minimum being placed earlier and higher than the car can follow on its own line, not only the clamp.
- **Three attempts without a gain: K9c/K9d stops here (section 7 rule).** Options kept for later work (off by default). Next: a materially different mechanism, the qualifying ledger (block 4).

**L.27, ellipse 20 + `--optimum-unwind-under 0.5` (K9e: extra throttle only while under the plan) on L.14 (screen, 7 laps, 2026-12-15 00:40):** off at 2593 m again (Acque Minerali exit, 1.3 s, 8.4 m deep) on lap 3; mean 109.654 s (+0.50 s). Rejected. Fourth unwind-release variant without a gain: **the unwind-release mechanism is closed.** The Acque Minerali exit fails whenever the throttle rises in that gate, even when the car is under the plan, so the plan's own exit there is at the edge of the line's room; the minimum-speed deficit is better attacked by where the plan puts the minimum (next), not by throttle inside the gate.

**L.28, `--optimum-min-learn 0.3` (K12: event-scoped brake-target learner per plan minimum) on L.14 (screen, 7 laps, 2026-12-15 00:57):** all seven laps clean, no impacts at all, no track-limit events; mean 109.209 s (+0.05 s), laps 5 to 7 108.92, 108.99, 109.06. Not a pass. **The car's corner minimums did not move** (1925 m: 34.4 against plan 38.5; 3640 m: 24.5 against 28.6), although the brake targets rose: the car's minimum is set after the brake, in the coast under the K9 gate, not by where braking ends. Together with L.24 to L.27 this establishes that the plan's corner minimums at 630, 970, 1925 and 3640 m are not reachable on the car's own line at the K9 throttle, and the ledger's 'minimum under plan' is largely a plan artefact, not recoverable time. The minimum-speed loss is withdrawn as the top opportunity; the ledger's exit and curved-entry braking items remain.

**Open measurement question (2026-12-15):** at the car's own corner minimums in L.28 the lower of the two wheels' `grip_*` columns reads front 0.33 to 0.66, rear 0.50 to 0.81 (630, 970, 1925, 3640 m), which reads as spare grip; plan I's grip-use check on q1 read the front at 0.00 to 0.08 remaining at every corner minimum (front-limited). The two readings use different aggregations (min of two wheels against load-weighted) and possibly different meanings of the column. Until the meaning of `grip_*` is pinned down against a known saturation event (a slide or lock), neither 'front-limited' nor 'spare grip' is a fact; the K9c/K9d/K9e failures at the exits favour front-limited.

**Resolved (2026-12-15):** `grip_*` is the rFactor TelemWheel grip fraction (`telemetry.py`; validated in `docs/analog-driving.md`): 1.0 = full adhesion, about 0.9 in ordinary loaded cornering, under 0.7 = sliding, 0.08 to 0.11 = a locked or spinning wheel. So front 0.33 to 0.66 at the car's minimums means **the front tyres are sliding there: the car is front-limited at its corner minimums**, as plan I found. The ledger's `use_front` (1 - grip fraction, a median over the unit) understated it. This closes the minimum-speed question: the plan's minimums are above what the front tyres give on this line, the K9 gate's 0.27 throttle is not the limiter, and releasing throttle pushes a sliding front wide (L.24, L.25, L.27). The lever is front grip at the minimum (entry speed placement, line, balance), which plan I's setup levers did not unlock.

**L.29, `--optimum-ff 1.7` on L.14 (screen, 7 laps, 2026-12-15 01:16):** no track-limit events; mean 109.613 s (+0.45 s). Rejected. Front grip fraction at the corner minimums is unchanged (630 m 0.63 against 0.66, 970 m 0.46 against 0.51, 1925 m 0.47 against 0.51, 3640 m 0.39 against 0.33): **the front slide at the minimum is not steering scrub from the feedforward**; less feedforward only tracks the line worse. One strike at the known S kerb (x -5.3, z -1.0).

**L4b, prior-art scan (2026-12-15; search results only, licences from third-party listings and unverified; no code copied):**

| Work | Mechanism | Licence (unverified) | Use here |
|---|---|---|---|
| TUMFTM `laptime-simulation`, `global_racetrajectory_optimization` | quasi-steady-state speed profile from a raceline within lateral and longitudinal acceleration limits; minimum-curvature line | LGPL-3.0 | same idea as our plan; nothing new |
| ETH Zurich MPCC (`alexliniger/MPCC`, Liniger et al. 2015) | model predictive contouring control, 50 Hz on embedded hardware | Apache-2.0 | a joint line and speed optimiser (L8), if a validated model exists |
| UC Berkeley LMPC (Rosolia and Borrelli 2019; Xue, Zhu, Borrelli 2023; `MPC-Berkeley/Racing-LMPC-ROS2`) | each lap is an iteration: past laps give the prediction model and a safe set; a physics model plus a local data-driven error correction copes with scarce data | LGPL-2.1 | closest to the event-scoped learner; the error-dynamics correction is a candidate for plan M |
| Stanford DDL (Kapania thesis 2016; Laurense, Goh and Gerdes 2017) | g-g feedforward for trail braking and throttle on exit, slip-circle pedal feedback; at the limit, steer to hold the front tyres at the **slip angle of peak force** instead of tracking curvature; friction must be known to about 2 % | thesis and papers | **directly relevant: L.14 is front-limited at its minimums.** Steering by a peak-slip target instead of 1.9 x curvature feedforward is a candidate mechanism |

- **Adopt for a next test (not implemented):** near the corner minimum, cap the front slip angle at the measured peak of the front tyre's force (event-scoped, from the car's own data) instead of adding curvature feedforward and feedback past it; excess steering past the peak gives less front force. Check first in the logs whether the front slip angle passes its peak at 630, 970, 1925 and 3640 m.

**Front slip check for the L4b candidate (L.14 race log, offline, 2026-12-15; inconclusive on the slip angle):** the front axle's lateral force over load at the car's corner minimums is 1.16 to 1.43, against a 90th percentile of 1.41 to 1.58 over all loaded cornering: the front makes 80 to 95 % of the most force it shows anywhere, so it is **grip-limited at the minimums**, which agrees with the grip fraction. The front slip angle could not be calibrated from the log (steering-to-yaw correlation only 0.26 at low lateral load, residual 4 degrees), so whether the front is steered past its force peak is **not known**; the slip-angle cap is not implemented on this evidence. Needs a calibrated road-wheel angle (the game's steering ratio against the logged command) first.

**Correction (2026-12-15): the 'Resolved: front-limited at the minimums' entry and the slip check above are wrong in part.** Two mistakes: (1) the grip reading took the lower of the two front wheels, which is the unloaded inner one; (2) the slip check used `rry` (yaw acceleration) as the yaw rate, the column is `ry`. Redone on the L.14 race log (laps 2 to 10), with the steering calibrated from the log (correlation 0.86, residual 0.5 degrees, 0.173 rad per unit of steering):
- **At the car's minimum** the loaded (outer) front wheel's grip fraction is 0.82 to 0.96 in all nine units, slip 1.1 to 3.8 degrees: not sliding.
- **Force against slip:** the front axle's lateral force over load rises to about 5 to 6 degrees (median 1.41) and no clear fall is seen beyond (70 samples at 6 to 7). The driver is not steered past the peak in normal running, so **the L4b slip-angle cap is dropped**: it would not act.
- **Where the front is near its limit:** 8 to 49 m *before* the minimum, off the brake on about 0.26 throttle: outer front 0.66 to 0.73, slip 4.4 to 5.5 degrees in units 235, 970, 1335, 1925 and 3640. Under 0.7 for 0 to 8 % of those 100 m (2950 m: 14 %, next to the kerb and seam, not a clean reading).
- **After the minimum** the outer front is back at 0.71 to 0.91 in most units, so the exits have front grip to spare; the K9c to K9e offs at 2593 and 3915 m are then a matter of line and room, or of the 2395 m unit's own exit (0.66 at +3 m), not of a front already sliding everywhere.
- **What this changes:** the speed the front tyres allow is decided in the coast between brake release and the minimum, not at the minimum. L.28's and L.29's lap times stand; their explanations ("plan artefact", "front slide at the minimum") are withdrawn, and the minimum-under-plan loss is open again.

**Coast phase, 10 to 50 m before the car's minimum, brake off (L.14 race laps 2 to 10 against L.29 ff 1.7, offline, 2026-12-15):**
- **The line already asks for what the front gives.** At the car's actual speed the path needs 16.2 to 17.9 m/s2 in units 235, 630, 970, 1925 and 3640; the car makes 12.8 to 17.0, with the loaded front near its limit (entry above). The car is 0.5 to 1.8 m/s under the plan there. So on this line little corner speed is left in those units; more needs less peak curvature in the turn-in and coast, or more front load there.
- **Offset to the path:** L.14 runs 0.7 to 1.9 m inside its path in the coast in 8 of 9 units (1925 m: on it). Sign checked at the Rivazza run-offs, which come out 5.7 and 6.4 m to the outside. With ff 1.7 (L.29) the car sits 0.3 to 1.0 m further out and is slower, so the inside offset is not the loss.
- **Correction, the Acque Minerali offs** (L.24, L.25, L.27; 2593 to 2598 m) were described above as that corner's exit. The position is 7.3 m to the *inside* of the 2595 m corner, before its minimum at 2619 m: the car runs wide out of the bend before it. The extra throttle that caused them was applied in that earlier bend. Rivazza (3900 to 3915 m) is an exit run-off as described.
- **Next mechanism supported by this:** a line with lower peak curvature between brake release and the minimum, judged by that peak and not by point-mass time (L.7 to L.9 and L.18 were chosen by point-mass time). One session each, so these are observations, not yet a tested gain.

**Line lever reopened (2026-12-15).**
- **L.9 and L.18 were not matched-plan tests.** The optimum pedals read their speeds from the path file's `v_lam` column (`--optimum-pedals-lam`); `--plan-file` only feeds the designed driver. `optimum_path_l8.npz` carries the old line's `v_lam` unchanged, and the logged `opt_vplan` of L.18 differs from L.14's only by the learner's section factors. Both drove the new line at the old line's speeds, so the closure of the line lever "with a matched plan" does not hold. Their lap times stand as tests of the line alone.
- **"Choose the line by its peak curvature" is not supported:** lines with a 5 to 30 % lower peak are 0.1 to 1.9 s slower in a point-mass check in 7 of 8 units (the secondary objective was total curvature, not time, so this does not cover every line). The exception was the bend at 630 m (-0.16 to -0.23 s).
- **New window 480 to 960 m** (`gtr2-mintime.py`, L.14 envelope): -0.44 s point mass, the largest so far, never tested. The model understates the car here (car 10.03 s, point mass on the current path 10.29 s), so the real gain should be smaller. The line is blended in over 45 m at each end, curvature smoothed, speeds matched in `v_lam` with no more lateral demand than the old plan; plan time -0.135 s.
- **Queued, same queue, 7 laps each:** L.14 as the control, **L.30** (the 480 to 960 m line), **L.31** (the L.8 line, 1925 to 2615 m, with speeds that reach the pedals).

**L.30 and L.31 screens, same queue (7 laps each, 2026-12-15 02:34 to 03:24):**

| Run | Change | Mean of 7 | Track limits | Outcome |
|---|---|---|---|---|
| control | L.14 | 109.254 | 0 | 0.10 s slower than L.14's first seven on 2026-12-14 (109.159) |
| L.30 | line 480 to 960 m, speeds in `v_lam` | **109.063 (-0.19)** | 0 | to the race protocol, with a same-queue control |
| L.31 | L.8's line 1925 to 2615 m, speeds in `v_lam` | not computed (two off laps, 115.65 and 110.69) | 2, both at 2598 m | rejected |

- **Where L.30 gains (median of laps 2 to 7, against the control):** 630 to 970 m -0.063 s, 970 to 1335 m -0.056 s, so about -0.12 s can come from the change. The largest other difference, 2950 to 3640 m at -0.12 s, is outside the changed window and counts as chance.
- All four L.30 impacts are at the seam (x 14.5, z -8.2 to -8.3).
- The first attempt at this queue drove only the control: the game stuck on its exit confirmation and stayed open, the next launches were refused, and the queue script printed the control's log under the other names. The game was closed through the navigator; the queue now reports a run that did not start.

**L.30, race protocol with a same-queue control (10 flying laps each, 50 L, 2026-12-15 03:24 to 04:08): not a pass.**
- L.30: ten laps, no track-limit events, one impact (seam, x 14.9): mean **109.103 s**, best 108.74. L.14 control straight after: ten laps, no track-limit events, three impacts (seam, x 14.4 to 14.9): mean 109.195 s, best 108.98.
- -0.025 s against L.14's record (109.128), **-0.092 s against the control**. The rule is 0.1 s, so L.14 stays the race base.
- Sections (median of laps 2 to 10, against the control): 630 to 970 m -0.043 s (screen -0.063), 235 to 630 m **+0.048 s** (screen -0.007), 970 to 1335 m -0.009 s (screen -0.056). The gain after the 655 m apex repeats at about 0.05 s; in this run the changed approach (480 to 630 m) gave it back. The screen's -0.19 s was mostly chance.
- The line is probably a little faster (it led its control in both queues, by 0.19 and 0.09 s), but not by the margin the rules ask. Kept as a candidate to combine with another gain, not adopted: `optimum_path_l30v.npz` (local run file, rebuilt from `gtr2-mintime.py --from 480 --apex 655 --to 960` on `full_20261214_165313.csv`, blended over 45 m, speeds scaled with the curvature, at most +6 %).
- **L.14's drift:** 109.128 (2026-12-14), 109.254 (7 laps) and 109.195 (2026-12-15). Session to session it moves by about 0.1 s, the size of the acceptance threshold, so a same-queue control stays necessary.

**Block 2, measured braking capability (2026-12-15, two L.14 race logs, laps 2 to 10):** pedal held at 0.80 or more for about a quarter second, |lateral| under 4 m/s2:

| Speed (m/s) | 35-40 | 40-45 | 45-50 | 50-55 | 55-60 | 60-65 | 65-70 |
|---|---|---|---|---|---|---|---|
| Deceleration, median (10th percentile) | 14.6 (13.5) | 15.2 (14.9) | 14.6 (13.6) | 14.6 (13.7) | 13.8 (13.0) | 14.7 (14.0) | 14.7 (14.4) |

- **The controller's brake map is 17 % low at the threshold pedal** (12.52 against a measured 14.6); at 0.45 pedal it agrees (8.1 against 8.3, 23 samples only). Grip fraction at full pedal 0.86 to 0.97: no locking. With more than 6 m/s2 of lateral the car still makes 13.7 to 15.1.
- Nearly flat with speed, so a speed-dependent planner (variant B) has little to use. It rises as fuel burns off: 14.5 to 14.7 and 14.7 to 14.9 over laps 2 to 10 of the two runs.
- Consequence: braking starts when the need reaches 0.9 x 12.52 = 11.3 m/s2, 77 % of what the car does, and the map then asks for more pedal than the need.
- **K13 `--optimum-brake-live M`:** the threshold deceleration is measured during the run (running mean over about 2 s of threshold braking, nearly straight, impacts filtered), x M, within 11 to 15 m/s2, and replaces 12.52 in the map and the onset. One writer, this run only, separate from the section learner: plan M's first vehicle-state estimate. Replay: 14.1 after flying lap 1, 14.4 after lap 2, 14.7 at the end; a 27 L run 14.3 to 14.8. 18 offline checks pass.
- **Queued, 7 laps each:** L.32 (variant C: K13 at 0.97, zones kept at 13.0), L.33 (variant D: K13 and zones at 14.0), L.14 control.

**K13 live braking, screens (7 laps each, one queue, 2026-12-15 04:10 to 04:58): no gain.**

| Run | Change | Mean of 7 | Against the control | Track limits | Kerb strikes (7 laps) |
|---|---|---|---|---|---|
| L.32 | K13 0.97, zones 13.0 (variant C) | 109.317 | +0.18 s; lap 2 was 110.22, without lap 2 in both runs the means are equal (109.167) | 0 | 10 |
| L.33 | K13 0.97, zones 14.0 (variant D) | 109.324 | +0.18 s | 0 | 12 |
| control | L.14 | 109.140 | | 0 | 14 |

- The estimator worked in the game as in the replay: 12.5 to 14.1 m/s2 during flying lap 1, 14.3 to 14.6 from lap 2 or 3 on. Impacts are at the seam (x 13.9 to 14.5).
- L.33 by section (median of laps 2 to 7): 235 to 630 m -0.06 s and 1335 to 1925 m -0.08 s, but 1925 to 2395 m +0.08, 2950 to 3640 m +0.08 and 3640 to 4335 m **+0.17 s**. Later braking helps two units and costs more in three. L.32 is within 0.05 s of the control in every section.
- **Reading:** the brake map error is real, but correcting it does not buy time on this line. Why L.33 loses at 1925 and 3640 m was not examined; both are units where the front reaches its limit in the coast before the minimum, so arriving faster there may simply ask more of it.
- **Decision:** not adopted for pace; the option stays, off by default. Block 2's variants: A is the base, B has nothing to use (capability flat with speed), C and D no gain. K13 stays as plan M's first state estimate, to be judged on robustness (fuel, tyres, disturbances), which has not been tested.

**Block 3, the slip governor's lifts (2026-12-15, two L.14 race logs, laps 2 to 10):** The governor is opt_why bit 1, a lift to zero throttle.

| Run | Lifts per lap | Lift time per lap | Lifts with no axle really low | Acceleration not gained, all lifts | in lifts with no axle low |
|---|---|---|---|---|---|
| 2026-12-14 16:53 | 43.6 | 4.42 s | 24.8 | 10.9 m/s per lap | 3.3 m/s per lap |
| 2026-12-15 03:46 | 41.2 | 5.01 s | 20.9 | 11.7 m/s per lap | 2.8 m/s per lap |

- "Really low": the load-weighted grip of an axle under 0.55 from just before the lift to its end. "Not gained": (requested pedal - actual throttle) x full-throttle acceleration, summed; an estimate, since more throttle could itself cause a slide.
- In the 03:46 run the triggering wheel of the lifts away from gear changes carried a median 0.36 of the mean load. The load filter in the base is 0.2; 0.35 went off at once in plan H (H.66, an older base) and is not repeated.
- **K14 `--optimum-slip-axle T`:** the governor reads the load-weighted grip per axle (the form plan H named after H.66; no test of it was found). Replay: under 0.55 for 1.0 to 1.4 s a lap, against 1.4 to 2.0 s for the present trigger. 19 offline checks pass.
- Expected gain: at most about 0.2 s (inferred from the 3 m/s, not measured).
- **Queued, 7 laps each:** L.34 (T 0.55), L.35 (T 0.45), L.14 control.

**K14 axle slip governor, screens (7 laps each, one queue, 2026-12-15 05:00 to 05:49):**

| Run | Change | Mean of 7 | Against the control | Track limits | Kerb strikes (7 laps) |
|---|---|---|---|---|---|
| L.34 | K14 at 0.55 | 109.229 | +0.02 s | 0 | 16 |
| L.35 | K14 at 0.45 | **109.010** | **-0.20 s** | 0 | 22 |
| control | L.14 | 109.213 | | 0 | 16 |

- All impacts are at the seam (x 14.3 to 14.9).
- **L.35 by section (median of laps 2 to 7):** 4335 m over the line to 235 m -0.12 s (17.03 against 17.15 s), 2395 to 2950 m -0.06, 2950 to 3640 m -0.04; 1335 to 1925 m +0.04 and 1925 to 2395 m +0.05 s. The last corner is where the replay put the largest loss to needless lifts.
- Lifts fell from 36.1 to 10.6 a lap and lift time from 4.1 to 1.4 s.
- **L.35 goes to the race protocol.** In the same queue L.36 (L.35 with the L.30 line, the candidate kept to combine) and an L.14 control, 10 laps each.

**L.35, race protocol with a same-queue control (10 flying laps each, 50 L, 2026-12-15 05:49 to 06:54): PASS.**

| Run | Change | Mean of 10 | Best lap | Track limits | Impacts | Kerb strikes |
|---|---|---|---|---|---|---|
| **L.35** | K14 at 0.45 | **108.878 (1:48.88)** | 108.57 | 0 | 0 | 28 |
| L.36 | L.35 + L.30's line | 109.878 | 108.94 | **1, at 4624 m, 3.0 m, lap 2** | 1 (S kerb, x -6.1) | 23 |
| control | L.14 | 109.185 | 108.96 | 0 | 3 (seam) | 23 |

- **L.35: -0.250 s against L.14's record (109.128), -0.307 s against the control.** All ten laps clean, the slowest flying lap after the first 108.96. It replaces L.14 as the race base (model `optimum-l35`). **M4 (1:48.500) is 0.38 s away.**
- Sections against the control (median of laps 2 to 10): 4335 m over the line to 235 m -0.11 s (screen -0.12), 3640 to 4335 m -0.06, 235 to 630 m -0.06, 2950 to 3640 m -0.05; **1925 to 2395 m +0.07 s** (screen +0.05), the one repeated loss.
- **L.36 rejected.** The off is at the last corner, not in the changed line (480 to 960 m), and it has the same governor as L.35. So K14 may have less margin at 4600 m. L.35 itself has 17 flying laps without an off. Laps 3 to 10 of L.36 average 109.185, no faster than the control: the L.30 line does not add to K14 and is closed.
- **Next:** L.35 in the qualifying protocol (27 L, 5 sessions), also the robustness check at low fuel.

**L.35, qualifying protocol (27 L, 7 laps, 5 sessions, 2026-12-15 06:54 to 08:14): PASS.**
- Best clean laps: 1:48.54, 1:48.46, 1:48.82, 1:48.64, **1:48.42**. **Median 1:48.54, -0.27 s against L.14's 1:48.81.** Best single lap 1:48.42 (L.14 1:48.49).
- **No track-limit events in any session** (L.14 lost one session in five in the gravel at 3925 m). Nine impacts: eight at the seam, one at x 13.8, z -7.9 after the sixth lap of Q4, outside the window and on no counted lap.
- Every session has six timed laps, not seven: the car stopped at about the same place on the seventh (near 4190 m in Q5). The four complete L.14 qualifying sessions also have six. Running out of the 27 L is the likely reason; the log has no fuel column, so this is inferred.
- Real qualifying 1:46.975 is 1.57 s away. No same-queue control was run; the gain is above the 0.2 s confirmation level.

**The loss of L.35 at 1925 to 2395 m, traced (Piratella; race logs of L.35 and its control, medians of laps 2 to 10):**

| Distance | Control (L.14): speed, throttle, governor share | L.35: speed, throttle, governor share |
|---|---|---|
| 2080 m | 37.6 m/s, 0.05, 0.82 | 38.0 m/s, 0.26, 0 |
| 2100 m | 35.6, 0.15, 0.33 | 37.1, 0.25, 0 |
| 2120 m | 34.7, 0.49, 0 | 35.7, 0.12, 0 |
| 2140 m | 36.6, 0.99 | 35.5, 0.81 |
| 2220 m | 46.5, 1.00 | 45.6, 1.00 |

- Both cars ask for 0.27 throttle (maintenance 0.12 + 0.15, the K9 gate) before the tightest point (2090 m). The old governor cut it there; K14 lets it through. L.35 is 0.04 s ahead at 2120 m, then reaches its minimum and full throttle 10 to 20 m later, leaves about 1 m/s slower and is 0.07 s behind by 2360 m.
- **K15 `--optimum-unwind-entry X`:** while the path's curvature has not peaked within the next half second, the gate allows maintenance + X; after the peak 0.15 as before. Applies at every corner. 20 offline checks pass; the default changes nothing.
- **To screen, 7 laps each:** L.37 (L.35 + X 0: maintenance only), L.38 (L.35 + X -0.3: no throttle; K.10 found lift-off oversteer at 1940 m without maintenance throttle), L.35 control.

**L.35, race best lap (34 L, 2 sessions x 7 laps, 2026-12-15 08:15 to 08:47):**
- R1 1:48.76, R2 **1:48.51**. **Race best lap 1:48.51, -0.32 s against L.14's 1:48.83**; the real MC12's 1:48.202 is 0.31 s away. All 14 laps finished, no track-limit events, 5 impacts (four at the seam, one at the known S kerb, x -6.2).
- The K15 code was committed during R1; its default is the base behaviour (checked offline), so R2 counts as L.35.
- **A weakness: R1's laps 5, 6 and 7 were slow (109.89, 109.17, 110.33).** Against laps 2 to 4 they lost 0.94, 0.28 and 1.43 s, nearly all from 2550 to 2850 m, the exit of Acque Minerali: the governor acted on 31 to 64 % of rows at 2610 to 2640 m and the speed at 2640 to 2670 m was 22.7 (lap 5) and 23.6 m/s (lap 7) against 32.2 on lap 2. They already arrived 1 to 2 m/s slower at 2490 m. No such laps in the race protocol (50 L) or in R2; the cause of the slide was not found. The learning writes its factors on laps 1 to 4, so the laps after it run on frozen values; whether that matters here is not checked.

**The slides in R1 of the race best lap, closer (laps 5 and 7 against lap 2, 2560 to 2680 m):** the rear steps out and the driver swings through opposite lock: steering to -0.39, yaw rate changing sign, the car up to 6.2 m from its path on lap 5. On lap 7 the swing is already there at 2560 m, under braking with 0.12 throttle, so the drive did not start that one. Cause still open.

**K15 entry throttle, screens (7 laps each, one queue, 2026-12-15 08:47 to 09:35): rejected.**

| Run | Change | Mean of 7 | Against the control | Track limits | Kerb strikes (7 laps) |
|---|---|---|---|---|---|
| L.37 | L.35 + K15 at 0 (maintenance only) | 109.114 | +0.37 s | 0 | 16 |
| L.38 | L.35 + K15 at -0.3 (no throttle) | 109.110 | +0.36 s | 0 | 14 |
| control | L.35 | **108.747** | | 0 | 20 |

- 1925 to 2395 m, the section it was made for, did not change (0.00 and +0.01 s). Losses are spread, the largest at 2950 to 3640 m (+0.16 and +0.17 s). **So the maintenance + 0.15 before the tightest point is not what costs time at Piratella; the trace above describes the loss, not its cause.**
- The throttle rules around the minimum have now failed in every form tried (K9c, K9d, K9e, K12, K15): that family is closed unless something new is measured.
- L.35 repeats: 108.747 over 7 laps here, 108.878 over 10, 109.010 in its first screen. Its lap 4, **1:48.38**, is the fastest clean lap so far (50 L, a screen, not a protocol result).
- **Next:** L.39, L.35 with learning throughout (`--optimum-learn-laps 0`, plan M's configuration C), race protocol with an L.35 control.

**L.39 (L.35 + learning throughout), race protocol with an L.35 control (10 flying laps each, 50 L, 2026-12-15 09:35 to 10:18): meets the user's rule, confirmation pending.** (Corrected 2026-12-15: first recorded as "not a pass" against L.35's record run. The user's rule compares with the same-queue base, so -0.117 s over ten clean laps is a pass; a pass under about 0.2 s gets one same-queue repeat before adoption, section 6d.)

| Run | Mean of 10 | Best lap | Track limits | Impacts | Kerb strikes |
|---|---|---|---|---|---|
| L.39 | 108.985 | 108.69 | 0 | 3 (seam) | 27 |
| control, L.35 | 109.102 | 108.81 | 0 | 1 (seam) | 28 |

- -0.12 s against its control, +0.11 s against L.35's record (108.878). No slide like R1's in either run, so it says nothing about that weakness.
- **L.35 repeated 0.22 s slower than its record run.** A record picked as a pass is likely to be one of its own better runs.

## 8. Report on the 12-hour mission (2026-12-14 23:05 to 2026-12-15 about 10:30)

**Result: M4 not reached. One mechanism, the axle slip governor (K14), gave a new base, L.35, in all three protocols.** Race, race best lap and qualifying are kept apart below.

| Measure | L.14 (start) | L.35 (now) | Target | Still to find |
|---|---|---|---|---|
| Race mean, protocol run | 1:49.128 | **1:48.878** | 1:48.500 (M4) | 0.38 s |
| Race mean, all 10-lap runs | 1:49.169 (3 runs: 109.128, 109.195, 109.185) | **1:48.990** (2 runs: 108.878, 109.102) | 1:48.500 | 0.49 s |
| Race best lap, 34 L | 1:48.83 | **1:48.51** | 1:48.202 | 0.31 s |
| Qualifying median, 27 L | 1:48.81 | **1:48.54** | 1:46.975 (pole 1:45.593) | 1.57 s |

- **The protocol pass is valid, but the second row is the better estimate of the gain: about 0.18 s, not 0.25.**
- **Fastest clean lap:** 1:48.38 (L.35, 50 L, lap 4 of the K15 control; a screen, not a protocol result). Fastest in a protocol: 1:48.42 (qualifying, Q5).
- **Clean laps and robustness:** L.35 ran 78 timed laps in 11 sessions with no track-limit event; L.14 lost one qualifying session in five. Against that: one best-lap session ended with slides at the Acque Minerali exit (109.89, 109.17, 110.33), and L.36 (the same governor on another line) went off at 4624 m. L.35 has not been through the disturbance probe. Impacts at the seam counted as clean under the rule of section 6d; no lap was left out of a mean.

**What each mechanism did** (screens: mean of 7 laps against a same-queue control, unless noted)

| Mechanism | Result | What it established |
|---|---|---|
| **K14 axle slip governor** | -0.20 screen, -0.31 race | About half the governor's lifts came with no axle really sliding |
| L.30 line, 480 to 960 m | -0.19 screen, -0.09 race | About 0.05 s real; adds nothing to K14 (L.36) |
| L.31 line, 1925 to 2615 m | two offs at 2598 m | That line asks too much at Acque Minerali |
| K13 live braking | +0.18, +0.18 | The car brakes at 14.6 m/s2, the map says 12.5; correcting it buys nothing on this line. Works as a live estimate |
| Throttle around the minimum (K9c, K9d, K9e, K12, K15) | none passed; two with offs | The family is closed |
| Learn-up, lat-max, trail rate, overlap, steering feedforward (L.19 to L.23, L.29) | none passed | These constants are at or near their best |
| Learning throughout (C, L.39) | -0.04 on L.14 (no control), -0.12 on L.35 against its control | Small; L.39 meets the 0.1 s rule, repeat pending (corrected) |

**The brief, block by block**

- Block 1 (ledger, braking capability): done.
- Block 2 (adaptive braking): variants C and D built and screened, no gain. B not built, because the measured capability is nearly flat with speed.
- Block 3 (corner and exit execution): K14 came from here; the rest failed. The steering feedforward was screened (L.29).
- Block 4: **partly done.** Qualifying improved through L.35; no qualifying-specific mechanism and no setup interaction was tested. The vehicle-state estimate exists for braking only (K13). Plan M's harness (M2) is not started; the only robustness comparison is the one-session probe on L.14.
- Block 5: all three protocols run. The race had a same-queue control; qualifying and best lap did not.

**Open:** cards L3, L7, L8, L9; plan M M2 to M4-adapt; the cause of the Acque Minerali slides.

**Reading:** session to session the same driver moves by 0.1 to 0.2 s, so a 0.1 s rule needs a control each time, and gains under 0.1 s cannot be seen in one pair of runs. The remaining race gap is 0.4 to 0.5 s and no tested lever is left that size.

**Next action:** find the trigger of the Acque Minerali slides in `full_20261215_081523.csv` (laps 5 and 7, from 2450 m on, against laps 2 to 4), since it is both a robustness fault and time on every lap that does it; then L.35 through the disturbance probe of plan M.

## 9. After the report

**The Acque Minerali slides, traced over all L.35 logs (83 laps of 11 sessions, 2026-12-15):** 12 laps have a swing between 2530 and 2680 m (yaw rate reversing past -0.25 rad/s). They cost 0.12 s at the median from 2400 to 2780 m and over 1 s in the worst two.

- **Seven start at 2557 to 2571 m, on the entry; five at 2635 to 2646 m, on the exit.** The entry ones, against the 71 laps without a swing (medians): brake 0.68 against 0.51 at 2490 m; steering 0.12 against 0.07 at 2510 m; at 2530 m, braking at 0.41 with 18 m/s2 of lateral, yaw rate 0.73 against 0.49 and rear grip 0.59 / 0.31 against 0.71 / 0.45; opposite lock from 2540 m.
- The late last downshift (2573 m or later on all seven, 2561 to 2573 m on most others) follows the swing; it is not its cause.
- Load-weighted rear-axle grip while braking, 2490 to 2550 m: 0.31 to 0.39 on the seven, median 0.46 on the others (5 % of them under 0.36). So the rear saturates under braking and turning together. Why the brake goes on harder at 2490 m on those laps is not found.
- **L.40:** L.35 + `--optimum-brake-rear 0.45` (plan K's K7: the brake scaled down by the load-weighted rear grip under this level). K7 was closed at 0.6, where it acted 0.8 s a lap and brought back an off at 1940 m. On these logs the rear is under 0.5 for 0.29 s a lap and under 0.4 for 0.07 s, two thirds or more of it near 3800 m, so it may also change Rivazza.
- **Queued:** the disturbance probe of plan M (2560 to 2640 m) on L.35 and L.40, then 10 laps of each.

## 10. The user's brief of 2026-12-15 (from about 10:40, about 12 hours; allocations flexible)

Continue plans L and M; no new plan, no parameter sweeps. Targets unchanged: race mean 108.500 (M4), race best lap 108.202, qualifying 106.975, pole 105.593. In order:

1. **Acque Minerali instability (first priority):** evaluate L.40; trace good and bad passes from well before the swing; find the signal that diverges first and why the brake request differs; keep entry and exit events apart. The fix must be general, not for one corner.
2. **Coordinated braking and steering:** a combined-demand controller (front and rear force available, brake release and balance, later braking feasibility), not another threshold constant.
3. **Integrity checks:** axle grip by load, yaw rate against yaw acceleration, path with its own speeds, run and log matched. Small, not a project.
4. **Qualifying as its own objective:** ledger of L.35 qualifying against race; confirm why the seventh lap is not timed; low-fuel line and control from measured capability; selected plan I setup interactions. The protocol does not change without the user's approval.
5. **Plan M, configuration D:** one vehicle-state estimate with uncertainty, apart from the section factors, tested on held-out corners.
6. **Robustness:** probes for L.35 and the best candidate, hidden and matched schedules, real controller kept apart from any substitute.
7. **Local trajectories and the line** stay open: a short-horizon selector of feasible continuations; joint path, speed and execution. L.9, L.18, L.30 and L.31 are not repeated without new evidence.
8. **Measurement:** same-queue, counterbalanced controls; report the accepted result and the representative one; two or three failures of one mechanism end it unless there is new evidence.

All constraints of section 5 stay. End of the day: validation against the incumbent and a report.

**Acque Minerali, root cause found (2026-12-15): the pedal law switches on and off.** All logged signals of 83 L.35 laps on one 5 m distance grid (forces, loads, temperatures, wear, inputs, controller terms, offset), swing laps against the others by rank, with a shuffle test for the chance level (0.44 of 0.50 on the entry scan, 0.50 on the exit scan, which has only three events on the grid and stays a hint).

- **Entry (6 events on the grid):** no signal separates the laps before 2485 m. The first that does is the **pedal law's own output at 2485 m: -0.85 on the swing laps, +0.30 on the others**; then the applied brake (2485 to 2495 m), wheel speeds and yaw rate (2495 m), speed (2500 m), front axle grip (2505 m), rear grip (2515 m). The approach is the same, so fuel, wear, temperatures, learning factors and the previous exit are not the cause.
- **Exit (3 events):** the same kind of flip at 2585 m, +1.0 against -0.32.
- **The mechanism:** the law brakes when the car is 0.3 m/s over the plan's braking curve or the need passes the onset, and asks full throttle when it is 0.3 m/s under the plan, even inside a braking zone. The car rides on that edge. In one L.35 session: 35 brake applications a lap, 23 releases shorter than 0.6 s (median 0.14 s), 16 of them with over 8 m/s2 of lateral; median pedal before a release -0.48, after it +1.00. It happens at every braking zone.
- Plan K saw the chatter (K.17, K.22) and answered with hysteresis (K10), which braked longer everywhere and was slower.
- **K16 `--optimum-pedal-blend W`:** the same demand, multiplied by a share that rises smoothly over W m/s centred on the old switching point; in braking zones the throttle fades in from where the brake has faded out. Point-mass simulation on the real plan: brake applications 460 to about 33, lap time -0.07 s at W 1 and -0.15 s at W 2, corner minimum speeds within 0.08 m/s. (The simulated switching law chatters far more than the real one, so only the direction is meaningful.) Off = the old law exactly (20000 random states). 24 offline checks pass.
- **Queued after L.40, L.35 and L.39:** L.41 (W 1.0), L.42 (W 2.0), 7 laps each, L.35 control.

**Integrity checks (`scripts/gtr2_driving/telecheck.py`):** axle grip by load, yaw rate told from yaw acceleration, and a path driven only with its own speeds; each has an offline test. Every drive log now names its line and options and the plan it built (`RUNCHECK`). **First finding: L.31's line asks 30.9 m/s2 of lateral at 1910 m**, a kink where it was joined to the base line (so does L.8's). L.31's rejection was therefore partly a test of a faulty line; its two offs were at 2598 m.

**Qualifying against race on L.35 (2026-12-15; 25 laps of 5 qualifying sessions, 10 laps of 2 race runs, laps 2 to 6):**

- **The seventh lap is fuel exhaustion (confirmed on two of the five sessions, from the car's behaviour; the fuel reading is missing):** the engine dies with the car in gear at full throttle from about 4000 to 4060 m of lap 7, and all five stop between 4148 and 4222 m. 27 L covers the out-lap and about 6.85 laps. The protocol is unchanged.
- **The light car is hardly lighter:** the summed wheel loads differ by 1.0 % (18432 against 18621 N). At full throttle it gains 1 to 2 % of acceleration in most units; tyre temperatures (65 to 87 C) and braking (within 0.3 m/s2) are the same; corner minimums differ by -0.3 to +0.3 m/s with no direction. The speed plan is the same (median difference 0.001 m/s).
- So the fuel alone is worth about 0.1 to 0.2 s a lap here (200 to 4700 m: -0.21, -0.20, +0.05, -0.13, -0.10 s on laps 2 to 6), and a low-fuel line or speed plan cannot hold the 1.57 s. The qualifying gap is mostly the same deficit as the race's, plus tyre use on the one lap that counts.

**Fuel and tyre wear readings were lost on 2026-12-14** (fuel from the morning, wear from the afternoon): the reader returned zeros and they were logged as values. The game program is unchanged (same hash); the cause is not found. The reader now returns "unknown" for an impossible value.

## 11. Review of the driver's inputs for switching behaviour (user request, 2026-12-15)

Measured on one L.35 race log (`full_20261215_054934.csv`, laps 2 to 10, per lap), and every rule between the command and the pedal read in the code. The log has about 44 rows a second, so anything faster is not seen.

| Input | What the driver commands | What the car gets | Verdict |
|---|---|---|---|
| **Brake** | 35 applications (another session), steps of over 0.15 in one row | 59 turning points over 0.15: **21 from brake/throttle switching**, 22 by downshifts, 6 by the governor or wide lift, 10 other | **switching; reaches the car** |
| **Throttle** | often full or nothing | 116 turning points: 48 by downshifts (mostly the blips), 20 by the governor or wide lift, **17 from brake/throttle switching**, 4 by upshifts, 28 other | **switching; reaches the car** |
| **Steering** | a zigzag **every 5.0 m at every speed** (0.09 s on straights, 0.18 s in slow corners), rms 0.03, 427 turning points over 0.05 | 40 turning points; ripple rms 0.007 | **stepped command; the rack model hides most of it** |
| **Gears** | 30 to 36 shifts a lap | the same | **corrected:** first recorded as "none back and forth" from one lap; back and forth between neighbouring corners in nearly every lap (section 12) |
| **Clutch** | not used: logged 0.00 throughout | | checked 2026-12-24: the game's Auto Clutch is off and the gear goes in without the pedal, after about 0.1 s in neutral |

The car's pedal speed is limited by the input model: 99 % of throttle movement is under 5.2 and of brake movement under 4.5 full strokes a second. So single movements are at human speed; the pattern is not human. The earlier realism audit looked only at speeds.

**Rules that switch**

| Rule | What it does | A driver would | State |
|---|---|---|---|
| Pedal law | brake at 0.3 m/s over the plan, full throttle at 0.3 m/s under it; braking onset from nothing to about 0.7 | squeeze on, trail off | **K16 built**, L.41 and L.42 queued |
| Slip governor | throttle to zero at an axle grip of 0.45, then back to what was asked (median full); 13 times, 1.8 s a lap | ease off in proportion, feed it back in | to do |
| Wide lift | throttle to zero when over 1.0 m wide and drifting; 9 times, 0.6 s a lap | ease off in proportion | to do |
| Throttle gate in turns (K9) | a fixed cap that is on or off with the path's curvature | open with the steering | four softer forms failed on pace; leave |
| Steering reference | heading and curvature from the nearest 5 m point of the line | a smooth curve | a smooth version exists (`--optimum-track-interp`, plan H F2); it went off in both its tests (H.13, H.15) on a much older base, most likely because the gains were tuned on the stepped signal; parked for a re-tune that was not done. **Cause found, and K19 built: section 14** |
| Brake release | at most 2 strokes a second while the throttle is low | the same | fine, already gradual |

**Order of work:** (1) K16; (2) the governor and the wide lift in proportion, one change; (3) the smooth steering reference, its gains matched offline to the present average command first. Each is judged on lap time, track limits and the number of turning points that reach the car.

## 12. Gear changes back and forth (user observation, 2026-12-15)

The user saw 2-3-2-3 shifting. Counted over 55 overnight sessions (483 laps with the out-laps), chains of four or more gears alternating between the same two, under 8 s apart: 828. In flying laps: 4-3-4-3 near 2000 to 2480 m (369) and **3-2-3-2-3 near 1150 to 1600 m (234)**; the rest (217) on out-laps. Most single changes are normal (change down, use the gear for 2.4 to 5.7 s, change up at the limiter). Two are not:

1. **About 1150 to 1240 m: 2nd for 2.4 s, at the limiter 0.9 s after the slowest point.** Cause: the corner-gear rule turns engine revs into road speed, and under braking the rear wheels slip (revs per road speed 0.889 against 0.926 rolling, 4 % low; the 5th percentile is 10 % low). 2nd is allowed up to 97 % of the limit 6 m/s over the corner's minimum; at this corner it is refused with rolling revs and allowed with slipping ones, so it changes from lap to lap. The rule also never asked how long the gear would last.
2. **About 500 m, 0.23 a lap: 3rd to 2nd at 34 m/s with full throttle and no brake**, from the older shared gear rule.

One upshift takes 0.09 s without drive, and the car loses about 0.5 m/s against staying in gear; 2nd gives 1.16 to 1.2 times the force of 3rd at 35 to 38 m/s.

**K17 `--optimum-gear-stay S`:** (a) road speed from the revs corrected by a live estimate of revs per road speed with the wheels rolling; (b) a lower gear is taken for a corner only if the plan keeps it for S seconds from the slowest point to the next upshift; (c) no downshift off the brake at the plan's pace (over 0.8 of the planned speed). Predicted on the plan with S 1.5: only the corner at 1175 m changes, 2nd (1.3 s) to 3rd (3.4 s). H.33, which forced higher gears everywhere by a force share, was 0.62 s slower; this rule leaves the slow corners in 2nd.

**Not covered:** out-laps (the corner rule starts on the first flying lap), and 5th gear held 1.2 to 2.2 s before the braking zones near 900 and 1900 m, which is right at 60 m/s since 4th is at its limit.

**Queued:** L.43 = L.35 + `--optimum-gear-stay 1.5`, 7 laps, ahead of L.41 and L.42, with the L.35 control.

## 13. L.40 and the first disturbance probe (2026-12-15)

**L.40** (L.35 + `--optimum-brake-rear 0.45`), 10 laps: **109.067**, no track limits, 2 impacts at the known seam. Control L.35 in the same queue: **109.143**, no track limits, 4 impacts (3 at the seam, 1 at x 13.9, borderline). Difference -0.077 s: **not a pass** (the rule is 0.1 s). The section it was built for, 2395 to 2950 m, has a median 0.18 s *slower*. Rejected.

**Disturbance probe** (2560 to 2640 m, one lap per level, one session each, so a first look only):

| Model | Disturbance | Time 2395 to 2945 m | Speed at 2640 m | Peak slip | Steering reversals |
|---|---|---|---|---|---|
| L.35 | lift | 13.10 s | 27.4 m/s | 6.5 deg | 0 |
| L.35 | brake 0.20 | 13.62 s | 21.7 | 5.6 | 0 |
| L.35 | brake 0.35 | 13.51 s | 23.0 | 6.0 | 1 |
| L.40 | lift | 13.01 s | 27.5 | 4.7 | 1 |
| L.40 | brake 0.20 | 13.59 s | 22.4 | 7.8 | 1 |
| L.40 | brake 0.35 | 13.65 s | 22.1 | 6.7 | 3 |

No track limit in any of them; no clear winner.

## 14. Throttle easing and smooth steering (2026-12-15)

**K18 `--optimum-ease 0.2`.** In L.35 (`full_20261215_110059.csv`) the slip governor acts 11.6 times a lap for a median 0.15 s; the sliding axle's grip falls to a median of 0.42 and is back at 0.91 when the throttle returns. The full cut costs 1.65 s of asked throttle a lap; easing in proportion over a band of 0.2 around the same threshold (0.45) would take 0.80 s. The wide lift eases the same way over 0.5 m around its 1.0 m. The share falls at once and comes back at 4 a second. Logged as `opt_why` 16.

**K19 `--optimum-track-smooth`: why the smooth steering went off in H.13 and H.15.** Not the gains. The stepped tracker takes the heading of the segment that *follows* the nearest point, so on average it reads the heading 2.5 m ahead of the car. Plain interpolation reads it at the car and loses that look-ahead. Replayed on four L.35 laps, the mean steering into the turn:

| Speed | Stepped (driving today) | Interpolated (H.13, H.15) | Smooth (K19) |
|---|---|---|---|
| 18 to 28 m/s | 0.348 | **0.198** | 0.348 |
| 28 to 38 | 0.258 | 0.182 | 0.261 |
| 38 to 50 | 0.144 | 0.112 | 0.145 |
| 50 to 70 | 0.058 | 0.045 | 0.059 |

Ripple (faster than about 0.1 s): stepped 0.0360, smooth 0.0063. K19 is the interpolated tracker with the heading read half a sample ahead. A unit test on a circle holds the average and the ripple.

**Queued, 7 laps each, after the L.35 control:** L.44 = L.35 + K18, L.45 = L.35 + K19.

**Fuel and wear logging repaired (2026-12-15).** The reader used a fixed address. Windows loads the game at another address after a restart (0x6D0000 on December 13, 0x710000 on December 15), so from December 14 it read zeros. It now looks up the address and adds the offset (0x546C70 wear, 0x546768 fuel). Read back from the running session: 46.42 L, wear 0.99984, 0.99978, 0.99851, 0.99844. Sessions started before the fix have no fuel or wear in their logs.

## 15. L.39's repeat (2026-12-15)

**L.39** (learning throughout), 10 laps, all clean, no impacts: **109.214**. Control L.35 in the run before: 109.143. Difference **+0.071 s**; the first pair was -0.117 s. Mean of the two pairs -0.02 s: the first pass **did not repeat**. Not adopted, L.35 stays the race base. No more runs of this option alone.

## 16. Gear rule and blended pedals: 7-lap screens (2026-12-15)

Same queue, all with no track limits; impacts are the seam only (L.42's is at x 13.8, borderline).

| Run | Change | Mean of 7 flying laps | Against L.35 |
|---|---|---|---|
| L.43 | K17, `--optimum-gear-stay 1.5` | 108.934 | -0.06 s |
| L.41 | K16, `--optimum-pedal-blend 1.0` | 108.934 | -0.06 s |
| L.42 | K16, `--optimum-pedal-blend 2.0` | 109.059 | +0.06 s |
| L.35 | control | 108.997 | |

These are screens: every difference is inside the 0.1 to 0.2 s session variation, so none is shown to be faster.

**What the changes did to the inputs (measured):**

- **Gears:** the 3-2-3-2-3 chain near 1200 m happened 5 times in the control's 7 laps and **0 times** with K17. The other chain, 4-3-4-3 near 2000 to 2500 m (7 of 7 laps in both), stays: each visit to 3rd lasts about 6 s and ends at the limiter, so it is ordinary gear use for two corners. The short alternations on the out-lap also stay; K17 is not active there.
- **Not attributable to the gears:** 970 to 1335 m was 0.074 s faster with K17, but also 0.079 and 0.053 s faster in L.41 and L.42, which keep the old gear rule. The control was slow there.
- **Pedals, per lap (L.35, then W = 1.0, then W = 2.0):** brake turning points 52, 35, 26; throttle 98, 74, 73; direct jumps between brake and full throttle 35, 2, 3; both pedals over 0.2 for 7.0, 3.8, 3.5 s.

**Decision:** K17 at 1.5 and K16 at 1.0 go into a combined 10-lap race test, with a same-queue L.35. W = 2.0 is dropped: little smoother than 1.0, and the slower of the two.

## 17. What sets the lap-to-lap spread: slides over bumps, and a throttle cut out of step with them (2026-12-15)

Data: 51 flying laps (laps 2 to 10) of seven sessions of the L.35 family, all from 2026-12-15.

- **Where the spread is.** The largest is at Acque Minerali: section time sd 0.11 s, against 0.02 to 0.06 s elsewhere. The slowest quarter of laps loses 0.21 of its 0.28 s from 2650 m on, after the apex. The throttle is cut for 0.59 s there, against 0.23 s on the fastest quarter; entry line and entry speed are nearly the same.
- **Over the lap** the slip governor cuts 1.2 to 1.6 s. Across laps, each second of cut goes with 0.36 s of lap time (correlation 0.62); at Acque Minerali with 0.72 s (correlation 0.93). These are correlations: a lap that slides more is slower for that reason too.
- **What starts the slides.** 80 % of the governor's 362 actions begin with the rear axle carrying under 6000 N (median at onset about 4100, normally about 9300): the car goes light over a bump or kerb. The load is usually back within about 0.05 to 0.1 s. The throttle reaches its lowest 0.15 to 0.2 s after the onset, often when the load is at its highest.
- **The same bumps without a cut** (full throttle held, lowest grip 0.45 to 0.60, 184 cases): grip back over 0.75 after a median of 0.05 to 0.09 s, 0.15 s at the 90th percentile. Deeper slides were always cut, so there is no such evidence for them.
- **A cap from the combined demand was checked and dropped.** Asked drive and measured side force over rear load predicts slides well (2 to 6 % chance within 0.3 s below 1.6, 49 to 64 % above 2.0), but crosses only 0.04 to 0.09 s before the slide. The pedal cannot act in that time.

**K20 `--optimum-bump-hold S`:** a slide that starts while that axle carries under 0.7 of its own recent load reaches the governor (or K18's easing) only if it lasts longer than S. It uses the live load only: no places, no maps. Replayed on four logs, 0.15 s leaves 2.5 of 10.6 governor actions a lap. The replay cannot show what the car does when the throttle stays on, so the game decides. Queued: **L.46** = L.35 + `--optimum-bump-hold 0.15`, 7 laps.

## 18. Smooth steering and throttle easing: 7-lap screens (2026-12-15)

Run straight after the L.35 control of section 16 (108.997). No track limits; impacts are the seam only.

| Run | Change | Mean of 7 flying laps | Laps 4 to 7 | Against L.35 |
|---|---|---|---|---|
| L.44 | K18, `--optimum-ease 0.2` | **108.700** | 108.49 | **-0.30 s** |
| L.45 | K19, `--optimum-track-smooth` | 108.901 | 108.79 | -0.10 s |

- **L.44** gains 0.22 s at Acque Minerali (2395 to 2950 m) and 0.19 s from 2950 to 3640 m. It loses 0.09 s from 1925 to 2395 m, where the wide lift now starts easing 0.25 m earlier than it used to cut. The throttle is eased for longer (3.6 s a lap against 1.8 s of cuts) but not fully, and the lost time no longer follows the cut time.
- **L.45** turns the 5 m zigzag off: steering command turning points 369 to 60 a lap, ripple in turns 0.0084 to 0.0061, with no loss of line. The wide lift acts 3.4 times a lap against 8.4.

Screens are not acceptance. **Queued, 10 laps each in one queue:** L.47 = L.35 + K16 (1.0) + K17 (1.5) + K18 + K19; L.35 as control; L.44.

**L.46 (K20, 0.15 s): rejected, off the track on its first flying lap (2026-12-15).** At 2625 m (Acque Minerali, 26 m/s, full throttle) the rear went light and slid. The load was back within about 0.05 s, but the grip stayed near 0.4: full drive with side force kept the slide going. The governor acted about 0.15 s after the slide began; sideways speed had grown from 2 to 3.7 m/s and reached 5.2. The car swung back, slid again, and went 5.25 m beyond the line at 2711 m; it could not free itself from the gravel, so the session has no flying lap. The 184 uncut bumps of section 17 were shallower slides (grip 0.45 or more), and they do not carry over to deeper ones in a turn. The option stays in the code, off. Easing in proportion (K18) is the better answer to the same slides: it acts at once but does not close the throttle. No second hold time is tried without new evidence.

## 19. Easing race tests: faster, but off the track; one bug and one missing rule (2026-12-15)

10 laps each, one queue. The means leave out the lap with the excursion, so they show pace, not acceptance.

| Run | Pace, flying laps | Off the track |
|---|---|---|
| L.47 = L.35 + K16 (1.0) + K17 (1.5) + K18 + K19 | 108.48 (8 laps) | 1: lap 2, 2827 m, 9.7 m beyond the line |
| L.35, control | 108.92 (9 laps) | none |
| L.44 = L.35 + K18 | 108.50 (6 laps) | 2: lap 7, 3201 m, and lap 9, 3237 m; stuck, session ended |

**Neither is accepted.** The speed is real but the runs are not clean.

- **A bug in K18 (fixed).** The easing ignores grip read under braking, but it tested `shared["brake"]` after the base driver had written its own command there. Whenever the base driver would have been braking, the easing read full grip and passed full throttle. L.44, lap 7: at 881.99 to 882.38 s (3140 to 3150 m, after the Variante Alta kerb) the throttle stayed at 0.8 to 1.0 with rear grip 0.1 to 0.5 and no easing logged; it began at 882.40, as the base driver's braking phase ended, and the car spun. In the easing runs 1.3 to 3.8 s a session were masked like this, mostly at 3100 to 3200 m. The slip governor is not affected: it runs earlier, where the value is still this model's own last command. K18 now uses that too. **The L.44 and L.47 times include the bug**, so part of their gain from 2950 to 3640 m may be due to it.
- **A growing fishtail (K21 added).** L.47, lap 2: a slide at Acque Minerali became about seven seconds of left-right swings (rear slip over 8 degrees, 11 reversals) before the car left the track. Each time the tail passed through straight the grip read well, and the easing fed 0.6 to 1.0 of throttle back in. L.46 went off the same way.

**K21 `--optimum-settle DEG`:** when the rear axle's slip angle passes DEG on alternate sides twice, each within 1 s, the throttle is held to 0.3 at most until the decaying peak is under 3 degrees. It uses the car's motion only, no places. Replayed on the full logs of 14 and 15 December it fires about once in 50 laps, mostly at Acque Minerali; in L.47 it fires 4 s before the car left the track. A replay cannot show what the car does next.

**Queued, 10 laps each:** L.49 = L.47 + K21 (5), L.35 control, L.48 = L.44 + K21 (5), both with the K18 fix.

## 20. Fixed easing with the tail rule: L.49 meets the rule (2026-12-15)

10 laps each, one queue, mean of all 10 flying laps:

| Run | Mean | Against L.35 | Track limits |
|---|---|---|---|
| **L.49** = L.35 + K16 (1.0) + K17 (1.5) + K18 (0.2) + K19 + K21 (5) | **108.708** (best 108.46, laps 2 to 10 within 0.34 s) | **-0.376 s** | none |
| L.35, control | 109.084 | | none |
| L.48 = L.35 + K18 (0.2) + K21 (5) | 108.819 | -0.265 s | none |

- **Where L.49 gains:** 0.18 s from 2950 to 3640 m, 0.09 s from 1335 to 1925 m, 0.07 s from 970 to 1335 m, 0.06 s from 1925 to 2395 m. It is 0.03 s slower at Acque Minerali. So the K18 bug fixed in section 19 explains only part of the earlier gain.
- **K21 never fired** in either run, so there is still no in-game evidence that it saves a slide.
- **Impacts:** the seam of the usual rule, and one on L.49's last lap at x -3.2, z -2.2 (122.8 m/s2). That spot is outside the rule's area. The car lost about 0.5 m/s there, its normal rate of slowing, and earlier sessions show the same single spike at the same place. It is counted as clean; that is a judgement, and one reason for a repeat.

**K17 corrected after this run:** its calibration of revs against road speed left out braking by looking at the base driver's pedals. This model's own braking could get in, and reads about 5 % low. It now uses this model's own last pedals.

**Queued:** L.35, then L.49 with the corrected K17, 10 laps each; then the brake disturbance probe on both. If L.49 is again clean and at least 0.1 s faster, it is the race base.

## 21. L.49 confirmed: the new race base (2026-12-15)

Repeat with the corrected K17, control first, 10 laps each:

| Run | Mean | Best | Against L.35 | Track limits |
|---|---|---|---|---|
| L.35, control | 108.773 | 108.56 | | none |
| **L.49** | **108.579** | 108.32 | **-0.194 s** | none |

- **Both runs meet the rule, so L.49 is the race base (model `optimum-l49`).** Over both queues: 20 laps at a mean of **108.644**, against 108.929 for L.35 (**-0.285 s**). That is the better estimate of the gain. M4 (108.500) is 0.08 s away in the second run and 0.14 s on the mean of both.
- **Impacts:** two at x -3.2, z -2.2 on laps 8 and 9 (about 121 m/s2), the same place as in section 20. Those were the two fastest laps. The spot is a fixed single spike, as at the seam, with no loss of speed seen; counted as clean, again as a judgement.
- **Disturbance probe** (brake provoked at 2560 to 2640 m at levels 0, 0.2 and 0.35; one lap each): neither driver left the track. Peak sideslip 5.6, 4.7 and 5.8 degrees for L.35; 5.7, 5.1 and 3.0 for L.49. Lap means 109.46 and 109.47. One lap per level is too little to rank them; it shows only that L.49 is no worse here.
- **Open:** K21 did not fire in the 23 laps, so it is untested in the game.

**Next:** L.49 in the qualifying protocol (27 L, 7 laps, 5 sessions), then the race-best-lap protocol (34 L).

## 22. L.49 in the race-best-lap and qualifying protocols (2026-12-15)

Run back to back without an L.35 control, so the comparison is with L.35's results from earlier the same day. The fuel was put back to 49 afterwards.

| Protocol | L.49 | L.35 | Change | Target | Still missing |
|---|---|---|---|---|---|
| Race best lap (34 L, 2 sessions of 7 laps) | **1:48.35** (other session 1:48.41) | 1:48.51 | -0.16 s | 1:48.202 | 0.15 s |
| Qualifying (27 L, 5 sessions, median of the best laps) | **1:48.27** (1:48.24, 1:48.38, 1:48.21, 1:48.42, 1:48.27) | 1:48.54 | -0.27 s | 1:46.975 | 1.30 s |

- **No track limit in 49 flying laps**, and K21 did not act in any of them.
- **Impacts on nine laps:** five at the seam of the usual rule, two at x -3.2, z -2.2 and two at x -6.8, z -0.9. The last two spots are outside the rule and are fixed single spikes seen before. No session best depends on them: the bests come from laps with no impact or one at the seam. With only impact-free laps the session bests are 1:48.24, 1:48.38, 1:48.21, 1:48.43 and 1:48.27: the same median.
- **The seventh qualifying lap is now completed in all five sessions.** L.35 ran out of fuel on it. L.49 eases the throttle where L.35 cut it and changes gear less, so lower fuel use is the likely reason. The session logs show 3.34 to 3.37 L a lap for L.49, with about 0.3 L left at the end, against 3.40 to 3.44 L a lap in the qualifying sessions of 14 December. L.35's own sessions have no fuel reading, so for L.35 itself it stays an inference. The protocol was not changed. On the first six laps alone the median is 1:48.28, so the extra lap is not where the gain comes from.
- **Consistency is nearly used up:** over laps 3 to 7 of all seven sessions (35 laps, 240 to 4400 m) the mean is 89.63 s, the best 89.45 s and the sum of each section's best quarter 89.35 s. The largest spread by far is at 3120 to 3280 m (standard deviation 0.057 s; 0.67 s of easing a lap; correlation of section time with easing time 0.94).

## 23. Faster throttle return: L.50 is the race base (2026-12-15)

**What cost time at 3120 to 3280 m.** 51 passes of L.49 were ranked by section time. After the kerb the rear wheels go light for about 0.1 s, the axle reads little grip and the easing cuts the throttle, as it should. The grip is back (0.98) within about 0.1 s of the cut starting, but the easing came back at 4 a second and the pedal has its own lag, so the throttle took about 0.3 s more. This happened on about half the laps and cost about 0.1 s each time.

**K22 `--optimum-ease-back RATE`:** with the tail calm (K21's decaying slip-angle peak under its limit) and no braking, the eased throttle comes back at 4 a second at the top of the easing band, rising to RATE as the axle's grip reaches 0.2 above it. No places; the cut itself is unchanged.

10 laps each, order reversed in the second queue:

| Queue | L.50 = L.49 + K22 (12) | L.49, control | Change | Track limits |
|---|---|---|---|---|
| 1 (L.50 first) | 108.543 (best 108.29) | 108.736 | -0.193 s | none |
| 2 (L.49 first) | 108.523 (best 108.36) | 108.740 | -0.217 s | none |
| Both | **108.533** | 108.738 | **-0.205 s** | none |

- **L.50 is the race base (model `optimum-l50`).** M4 (108.500) is 0.03 s away.
- **The gain is where it was expected:** 0.18 and 0.19 s of it from 2950 to 3640 m, nothing over 0.03 s elsewhere.
- **A caveat on the cause:** in both queues L.50 also learned a faster plan for that section (25.9 against 25.5 m/s at 3150 m). L.49 has learned anything from 25.3 to 26.2 there, and the relation over the 51 passes puts the difference at about 0.04 s. It may be chance or an effect of K22; either way it is a minor part of the gain.
- **Impacts** on L.50: two laps of the second run only at x -6.8, z -0.9 or x -3.2, z -2.2 (outside the usual rule, the fixed spikes of sections 20 to 22), the rest at the seam; lap 9 had one of each. Counted as clean, as before.

**K23 `--optimum-learn-light SHARE` (queued).** The grip plan sets each 250 m section from the lowest front-grip reading of the learning laps. Readings taken while the front axle is light over a kerb are part of that and say nothing about the corner. They are why the factor at 3000 to 3250 m differs from session to session (1.003 to 1.029 in a replay of 11 sessions). K23 counts a reading only while the axle carries at least SHARE of its own recent load. In the replay, 0.5 raises that section to 1.013 to 1.032 and the Acque Minerali one from about 0.988 to 1.003. Acque Minerali is where the car has slid before, so the race test decides: L.51 = L.50 + K23 (0.5), with L.50 as the control.

## 24. Mid-plan review integrated (user, 2026-12-15, about 21:10)

The user's review asks for priorities set by the latest evidence, causes before symptoms, coordinated control, and race and qualifying judged apart. Targets, protocols and constraints do not change. Order of work until the end of the block is set here; section 10 stays the list of open topics.

**Accepted today (race, 50 L):** L.35, then L.49 (-0.29 s against L.35 in the same queues), then L.50 (-0.21 s against L.49).

**What was learned about the car and the driver:**
- Most of today's gains came from the driver's own commands, not from grip: pedals switching at the plan's edge (K16), gear changes back and forth (K17), throttle cut to zero or returned late (K18, K22).
- The car is at full throttle for 62 of about 108 s a lap. The driver has nothing to gain there except exit speed.
- Deceleration is flat from 0.85 to 1.0 of pedal, so the pedal cap is not a loss.

**The Acque Minerali sequence, traced on L.50's off-track (lap 2, third queue):**

| Stage | What happened |
|---|---|
| Initiating cause | The learned factor changes in one step at 2500 m: the plan falls 5.6 m/s from 2492 to 2505 m on lap 2 (3.1 on later laps; 1.4 with no factors) |
| Controller | 0.77 of brake at turn-in (0.31 with no factors) |
| Car | Front grip down to 0.47 while turning, then the rear slides from about 2534 m, still on the brake |
| Loss of stability | Swings from side to side; throttle fed back in between them, K22 making it quicker; K21 acted for the first time, the swings died within about 0.5 s, but the car crossed the line as it acted |
| Time | About 1.3 s on that lap. On ordinary laps about 0.15 s in this stretch against L.51 |

L.51 halves the step (2.2 m/s, 0.39 to 0.43 of brake). One session each way, so the link is strong but not proven; L.52 tests it directly.

**An assumption reopened:** later braking (L.33, zones at 14.0 with K13) was rejected for losing at 1925 to 2395 m and 3640 to 4335 m. Both stretches contain a factor step in a braking zone (2000 and 3750 m). That test may have measured the step, not the braking. It is worth one retest on a step-free plan.

**Ranked:**

| # | Mechanism | Credible gain | Confidence | Cost |
|---|---|---|---|---|
| 1 | Factors joined without a step (K24), with K22 waiting 1.5 s after a slide (L.52) | 0.05 to 0.2 s, and fewer slides | good: cause traced | 1 queue |
| 2 | Later braking from the car's own measured deceleration (K13 at 0.97, zones 14.0) on the step-free plan (L.53) | 0.1 s | fair: lost once, for a reason now in doubt | 1 queue |
| 3 | Qualifying: the same driver at 27 L, then its own plan from the light car's measured braking and corner speeds | 1.3 s missing; no single cause known | low | 80 min a protocol |
| 4 | Entry controller that trades brake against front grip while turning | depends on what is left after 1 | not sized | new code; only if 1 leaves slides |

**Not continued:** more values of the easing, release, slip or pedal thresholds; lines L.9, L.18, L.30 and L.31; solver work without a driving use.

**Qualifying** is not saturated and not close: fuel alone is worth 0.1 to 0.2 s a lap (section 10), so most of the 1.3 s is pace the race car lacks too. The gains above are therefore the first step for it as well. Its own line and plan come after them.

## 25. L.51 reaches M4 (2026-12-15)

L.51 = L.50 + K23 `--optimum-learn-light 0.5`. 10 laps each, order reversed in the second queue:

| Queue | L.51 | L.50, control | Change | Track limits |
|---|---|---|---|---|
| 1 (L.51 first) | 108.228 (best 108.00) | 108.733 | -0.505 s (-0.44 s over laps 3 to 10) | L.51 none, **L.50 one** (lap 2, 2669 m, section 24) |
| 2 (L.50 first) | 108.336 (best 108.08) | 108.492 | -0.156 s | none |
| Both | **108.282** | 108.613 | -0.331 s | |

- **L.51 is the race base (model `optimum-l51`) and the first car under M4: 1:48.28 over 20 laps against 1:48.50.** Both runs are under it on their own.
- **The second queue's 0.16 s is the safer estimate of the gain.** The first includes the control's incident.
- **Where:** 0.17 s from 2395 to 2950 m (Acque Minerali) in the second queue, nothing over 0.03 s elsewhere; 0.22 s there in the first. The plan's step at 2500 m falls from about 2.8 to 1.9 m/s in the second queue and the brake peak from about 0.65 to 0.31 (laps 4 to 10); on lap 2 it was still 0.71.
- **L.50 over its four runs (40 laps): mean 108.573, one track limit.** It replaced L.49 on two clean runs; the later incident shows that 20 clean laps do not prove an off-track rate near zero. The same caution applies to L.51's 20.
- **Impacts on L.51:** four of 20 laps have one at x -6.8, z -0.9 or x -3.2, z -2.2 (outside the usual rule), three at the seam. Counted as clean, as before.

**Run next:** L.52, the disturbance probe and the race-best-lap protocol, all in section 26.

## 26. L.52 rejected; the real MC12's best race lap is beaten (2026-12-15)

**L.52 = L.51 + K24 (`--optimum-factor-blend 100`) + `--optimum-ease-calm 1.5`**, one queue, 10 laps each, L.52 first:

| | L.52 | L.51, control |
|---|---|---|
| Mean of 10 laps | 108.351 (best 108.04) | **108.275** (best 107.97) |
| Track limits | none | none |
| Plan drop 2492 to 2505 m, lap 2 / later | 1.6 / 1.6 m/s | 2.8 / 2.1 m/s |
| Brake peak at 2485 to 2530 m, lap 2 / later | 0.40 / 0.32 to 0.42 | 0.69 / 0.34 to 0.46 |
| Peak slip angle at 2440 to 2680 m | 7.6 to 10.0 deg | 7.8 to 8.5 deg |

- **Not adopted.** 0.08 s slower in one queue (inside session variation), so no gain is shown. L.51 stays the race base.
- **The mechanism works as built:** the step is smaller and the brake peak at turn-in on lap 2 falls from 0.69 to 0.40. Acque Minerali gains 0.03 s.
- **It did not make the car calmer there:** the slip angle still reached 9.4 and 10.0 degrees on laps 8 and 9. So the step explains the hard braking on lap 2, not every slide. Section 24's claim is narrowed to that.
- **Where it lost:** 0.07 s from 2950 to 3640 m and 0.03 s from 1335 to 1925 m. Two options changed together, so which one costs time at the Variante Alta is not known.
- **L.51 over three runs (30 laps): mean 108.280**, no track limit.

**Disturbance probe on L.51** (as in section 13, one lap per level): no track limit, peak sideslip 5.6, 4.8 and 4.6 degrees at levels 0, 0.2 and 0.35; lap mean 109.01 (L.35 109.46, L.49 109.47, other queues). A first look only.

**Race best lap on L.51** (34 L, two sessions of 7 laps, no control):

| Session | Laps 5 to 7 | Best |
|---|---|---|
| R1 | 108.08, 108.10, 108.09 | 108.08 |
| R2 | 108.06, 107.96, 108.06 | **107.96** |

- **Race best lap 1:47.96 (L.49 1:48.35). The real MC12's best race lap, 1:48.202, is beaten by 0.24 s.** The record lap had no impact of any kind and no track limit.
- It does not rest on one lap: all three trial laps of both sessions are under 1:48.202, and L.51 also drove 1:47.97 with 50 L in the queue above.
- Less fuel gave little: laps 2 to 7 average 108.08 here against 108.15 for laps 2 to 10 at 50 L the same evening.

**Running:** qualifying on L.51 (27 L, five sessions). **Next:** L.53 (later braking on the joined factors), with L.51 as control.

## 27. Overnight brief integrated, and where the time is now (user, 2026-12-15, about 23:15)

The brief asks to finish the race milestones, then give qualifying at least half of the effort, through driving mechanisms and not a larger speed factor. Targets, protocols and constraints do not change. It was written from the published state of L.50; since then:

| Brief | State |
|---|---|
| Finish L.51, M4, race best lap (sections 1, 2) | done: 1:48.28 over 30 laps, 1:47.96 (sections 25, 26) |
| Load filter K23 (6) | done, in the race base |
| Qualifying on the accepted race model (2) | running on L.51 |
| New ledger (3), impact spikes (11) | below |
| Capability identification (5), coordinated throttle (7, 8) | K25, below |
| K21 under larger rear disturbances (9) | open; the probes so far peaked at 5.8 degrees and did not set it off |
| Qualifying's own plan, a setup retest, lines (4, 10) | open, after K25: each needs a named reason why the result should now differ |

**Ledger, L.51 at 50 L (laps 4 to 10) and its first qualifying session (laps 3 to 7 or 4 to 7):**

- Per race lap: full throttle 62.2 s, hard braking 19.1, light braking 9.6, part throttle 6.5, coasting 10.6.
- The car is 5.1 s over its own plan (4.8 in qualifying). Most of it is on straights, where the plan's speed is 5 to 8 m/s too high for the engine: a model error, not time to be found.
- **Light against heavy:** the qualifying session is faster by 0.02 to 0.07 s in each section up to 2395 m and slower by 0.02 to 0.03 s in each one after it. Corner minimums differ by 0.3 m/s at most. As in section 10, fuel alone does not separate the two; they share the same losses.
- Straight braking above 40 m/s at about 0.85 pedal: 13.6 to 14.5 m/s2 with front and rear grip still at 0.85 to 0.97. The plan uses 13.0, so L.53 (14.0) has support.

**The tyre curve (L.51, coasting or light throttle, side force over load against the load-weighted axle grip):**

| Axle, load | 0.5 to 0.6 | 0.6 to 0.7 | 0.7 to 0.8 | 0.8 to 0.9 | 0.9 to 0.97 |
|---|---|---|---|---|---|
| Front, middle third | 1.48 | 1.50 | 1.42 | 1.25 | 0.99 |
| Rear, middle third | few | 1.49 | 1.44 | 1.30 | 1.09 |

The side force peaks at a grip of about 0.5 to 0.7 and falls with load. **This settles the open question of section 7 on what `grip_*` means for an axle: 0.6 is the limit, 0.8 leaves 10 to 15 % of side force.**

**Largest loss found: the throttle cap after the apex.** For 7.4 s a lap the car is under its plan and the K9 unwind gate holds the throttle at 0.27; it slows by about 0.5 m/s2 while full throttle would give 5 to 7. At 1180 to 1200 m, 2110 to 2130 m and 4000 to 4020 m the axles are at 0.75 to 0.9.

**Why this is opened again** (L.24 to L.27 closed it, section 7): those four released the throttle by lateral acceleration, room or speed, none of which shows a saturated front. Three of them went off, mostly at the Acque Minerali exit, where two causes of instability have since been found and reduced (pedal switching, K16; the factor step, K23). And the tyre limit is now measured. One more attempt, with the rule that a failure closes it.

**K25 `--optimum-unwind-grip TOP`:** past the turn's tightest point, the gate also allows the share of drive throttle the worse axle has left: none at 0.6, all at TOP. It falls at once, rises at 4 a second, and is never under the old cap. No places and no stored values. More throttle moves load off the front, its grip falls and the share with it. Replay over L.51: the cap would be 0.35 to 0.75 in most of these stretches and unchanged where the tyres are at the limit (2050 m).

**Impact spikes, audited from the wheel signals (L.51, 50 L):**

| Place | At the spike | Reading |
|---|---|---|
| x -6.8, z -0.9 | front right ride height -17 to -26 mm, vertical 28 to 32 m/s2, speed -0.3 to -0.5 m/s | the floor touches the kerb |
| x 15.0, z -8.7 (seam) | front left -8 mm, vertical 35 m/s2, speed -0.4 m/s | the same |
| x -3.2, z -2.2 | vertical 49 m/s2, speed -0.2 to -0.4 m/s; rear right 24 to 39 mm the sample before | probably the same, not shown |

They are real contacts with the ground or kerb, not walls and not telemetry faults; no later lap shows damage in its time. The seam exception is **not** widened. On the strict rule (seam only) L.51's three race runs have 6 laps of 30 with another spike; results keep being reported with that stated, for the user to decide.

**Order:** qualifying on L.51; K25 (L.54 = L.51 + TOP 1.0) with L.51 as control; L.53; the winner through qualifying; K21 under larger rear disturbances; then qualifying's own plan. Final hour: validation and report.

## 28. Qualifying on L.51: 1:47.97 (2026-12-15, 22:50 to 00:10)

Protocol unchanged (27 L, five sessions of 7 laps), no control:

| Session | Best clean lap |
|---|---|
| Q1 | 107.97 (seam impact; 107.99 without one) |
| Q2 | 107.99 |
| Q3 | 107.99 |
| Q4 | **107.91** |
| Q5 | 107.97 |

- **Median 1:47.97 (L.49 1:48.27, -0.30 s); best lap 1:47.91.** 35 laps without a track limit. The median is the same on the strict impact rule (seam only).
- **The real qualifying time, 1:46.975, is 1.00 s away.**
- The sessions agree within 0.08 s, so the driver repeats itself; more attempts will not find the second. It needs a faster way round.
- Race best lap (1:47.96) and qualifying (1:47.97) are the same pace: the lighter car still gives nothing, as section 27 found.

**Minimum fuel (user, 2026-12-16):** real qualifying laps are driven on the least fuel possible, even for 0.1 s or less, so this is not to be discounted. The protocol above does not do it: at about 3.4 L a lap, lap 2 starts with roughly 20 L, and by the time the car is light (laps 6 and 7) its tyres are past their best laps (2 to 3). **Card Q-min:** a short run, out-lap, one lap and one or two flying laps, on about 11 to 14 L, against L.51 on 27 L in the same queue. Expected about 0.1 s (estimate from mass alone). L.51 already drives 1:47.9 to 1:48.1 on lap 2, so the short run does not depend on the later learning laps. Reported beside the standard protocol, which stays as it is until the user changes it.

**Short sessions and practice first (user, 2026-12-16), part of card Q-min:**

- **Why seven laps in a row are wrong for qualifying:** the average over the five sessions is nearly flat by lap (laps 2 to 7: 108.04, 108.05, 108.08, 107.98, 108.07, 108.07). Measured fuel at the start of those laps: 20.4, 17.0, 13.7, 10.3, 7.0, 3.6 L. Less fuel and worn tyres seem to cancel, and lap 5 is the first after learning ends; the three are not separated yet. (So "past their best" for laps 6 and 7 above is not shown by the times.)
- **Short sessions:** out-lap and two flying laps on about 12 L, fresh tyres each time, eight to ten sessions, compared by the median of the session bests.
- **Practice, then qualifying, in one event:** a practice session learns; the qualifying sessions start with what it learned and drive fast from the first flying lap. The existing rule holds: one run of the game, at least 10 clean practice laps, no stored map, the memory removed when the sequence ends or is interrupted.
- **What is carried:** the 20 section speed factors the driver sets in laps 1 to 4. They are references, like a driver's knowledge of the corners; the live reactions (grip, slides, fuel, brakes) stay live. Cold tyres are not learned knowledge: the driver must still judge them on the day.
- **What exists:** `gtr2-explore.py --learn-trial` and `gtr2-lap-check.py --trial-args` already run a learning and a trial session in one run of the game, for `horizon`. **Built (2026-12-16, offline tests only, not yet run in the game):** `gtr2-explore.py --event LAPS --event-sessions N --event-fuel SETTING`: practice of 10 flying laps, then N qualifying sessions of LAPS flying laps in the same run of the game, starting with practice's factors and learning nothing more (`--optimum-event-save`, `--optimum-event-load`). The memory is refused for another track, car, path or plan, and deleted at the end or on any interruption.
- **To check in the game first:** the runner changes `FuelSetting` in the car file between practice and qualifying and puts it back afterwards; whether the running game reads it again for a new session is not known. The fuel reading after the first qualifying lap shows it.
- **Practice is judged by track limits and by what was hit, not by the strict clean rule** (user, 2026-12-16): the floor contacts of section 27 fall on about one lap in five, so ten strictly clean laps in a row would be rare. A floor contact on a kerb is let through; a front, side or rear hit on a barrier, or any impact of unknown kind, voids the practice. Every impact now carries its kind (`telecheck.hit_kind`). In all logs so far, 728 kerb hits had at least 25 m/s2 of vertical, the 10 barrier hits (one place, about 5 m/s) had 0.4 to 0.5, and 34 kerb hits lay between and count as unknown. Qualifying and race laps are judged as always.
- **Steps:** (a) short sessions without memory, L.51 control on 27 L; (b) the same with practice. The difference between (a) and (b) is what the memory is worth.

## 29. Card RH: ride height against floor contact (user, 2026-12-16; to do)

**Aim (user):** as real race cars: as low as possible, but not so low that the floor's contact slows the car.

**Theory.** Lower means a lower centre of gravity, less load transfer and more downforce from the floor, until the floor touches: then it carries load the tyres lose, drags, and the diffuser can stall. The fastest height is therefore the lowest one that touches rarely and briefly. Spring rate, packers and bump stops set how low that is; front and rear height apart set the rake, which moves the aero balance.

**In this car (game file, read only):**
- Front 65 mm (50 to 85 in 5 mm steps, setting 3 of 0 to 7), rear 80 mm (60 to 95, setting 4). Rake 15 mm.
- The underbody has its own contact points, a spring of 262,500 N/m and a **friction coefficient of 4.0**, so each contact brakes the car hard: 0.3 to 0.5 m/s lost per spike (section 27).
- The diffuser has an optimum rake, starts to stall at 10 mm at the rear, and body drag grows with height.

**Measured (L.51 and L.54, laps 2 to 10, lowest corner of the floor):** under 0 mm for 0.25 s a lap, under 5 mm for 0.5 s, under 20 mm for 5.2 s. Mostly at 2600 to 2650 m (compression at the Acque Minerali exit), then 3600, 3100 and 2850 m. Above 60 m/s the car runs at about 45 mm at every corner, so it is **not** touching on the straights: contact is from kerbs and compressions, and there is room to go lower as well as higher.

**What to test, one change at a time, race fuel, same-queue control, order reversed on the repeat:**
1. Both ends +5 mm: does less contact gain time, or does the lost downforce cost more?
2. Both ends -5 mm: the other side of the optimum.
3. Only if one of them shows a direction: rake (rear alone), or packers and springs to hold a low car off the ground.

**Measure beside lap time:** seconds under 0 and 5 mm by place, speed lost per contact, corner speeds, front and rear grip, top speed. **Pass:** the usual rule (10 clean laps, at least 0.1 s). Bisect between the sides if the optimum lies inside.

**Rules:** allowed setup values only, the file's own ranges; physics values such as the friction are not touched. The change is committed in the game folder and reverted, as the fuel is. **When:** after K25 and L.53 are settled, so that the driver is fixed during the test, and before the final qualifying runs.

## 30. L.54: the throttle the tyres have left after the apex (K25), race base (2026-12-16)

L.54 = L.51 + `--optimum-unwind-grip 1.0` (section 27). 10 laps each, order reversed in the second queue:

| Queue | L.54 | L.51, control | Change | Track limits |
|---|---|---|---|---|
| 1 (L.54 first) | 108.150 (best 107.77) | 108.275 (best 108.01) | -0.125 s | none |
| 2 (L.51 first) | 108.037 (best **107.75**) | 108.348 (best 108.10) | -0.311 s | none |
| Both | **108.094** | 108.312 | **-0.218 s** | none |

- **L.54 is the race base (model `optimum-l54`).** 1:48.09 over 20 laps, 1:47.75 best at 50 L. Impacts on L.54: two laps of 20, both at the seam.
- **Where:** 0.09 to 0.11 s from 3640 to 4335 m (Rivazza) and 0.05 to 0.08 s from 970 to 1335 m in both queues; 0.11 s from 2950 to 3640 m in the second only.
- **What it does:** in the first run the time held at the old cap while under the plan fell from 7.4 to 3.5 s a lap. The minimum speed did not have to rise for the gain: the car leaves the corner earlier.
- **Why it works where L.24 to L.27 failed:** the share comes from the worse axle's own grip, so it closes when the front saturates; and the car no longer arrives at the Acque Minerali exit unsettled. The second part is inference: the old variants were not run again.
- **What it still loses:** in the first queue 0.08 s from 630 to 970 m. On seven of nine laps the car ran up to 1.2 to 1.4 m wide after 680 m and the wide easing then cut the throttle to nearly nothing; on the laps that stayed within about 1 m the lap was 107.77 to 107.87.

**K26 `--optimum-wide-ahead SEC`:** the wide easing acts on where the car will be SEC seconds ahead at its present outward drift. A cut that starts while the car is still inside its limit can be smaller. Replay on L.54: at 0.3 s it starts about 15 m earlier at 680 m and acts in few other places; total throttle cut on the recorded path rises from 0.7 to 1.5 s a lap, which only pays if the car then drifts less. The race test decides.

**Running:** L.55 (L.54 + K26 at 0.3), L.54 as control, then L.56 (later braking: zones at 14.0, K13 at 0.97, joined factors K24, on L.54; it replaces L.53, which was built on the rejected L.52).

## 31. K26 and later braking: both rejected (2026-12-16)

10 laps each, one queue, control L.54 between the two:

| Option file | Mean | Best | Track limits | Against L.54 |
|---|---|---|---|---|
| L.55 = L.54 + K26 at 0.3 s | 108.301 | 108.06 | none | **+0.18 s, rejected** |
| L.54, control | 108.122 | 107.91 | none | |
| L.56 = L.54 + zones at 14.0, K13 at 0.97, joined factors (K24) | 108.347 | 107.78 | 1 (lap 10, 2593 m) | **+0.23 s, rejected** |

- **K26** loses 0.16 s from 630 to 970 m, the section it was made for. Cutting earlier costs more than the drift it avoids. The option stays in the code, off.
- **Later braking** gains about 0.1 s from 2395 to 2950 m on its good laps and loses 0.11 s from 3640 to 4335 m. At 2520 m, braking while turning in, the rear axle has 0.57 of its grip left on the good lap read, against 0.70 on L.54; laps 7 and 9 lost 0.7 and 0.3 s at the exit of that corner and lap 10 spun off at its entry. With L.52 this is the second failure of harder braking, so it needs new evidence before another try: the straight part of the zone has spare grip, the turn-in has not.
- L.54 now has 30 race laps in three runs, no track limit, mean **1:48.10**. Two laps of the control had the spike at x -3.2, z -2.2 (section 27; outside the seam rule, probably the floor).

## 32. First practice-then-qualifying event, and time on the rev limiter (K28) (2026-12-16)

**Event run** (`--event 2 --event-sessions 3 --event-fuel 11`, L.54; one run of the game, 42 min): 10 practice laps at 50 L, then three sessions of two flying laps at 12 L.

| | Flying lap 1 | Flying lap 2 |
|---|---|---|
| Practice (50 L) | 109.28 | 108.30 |
| Session 1 | 108.11 | 107.92 |
| Session 2 | 108.11 | **107.78** |
| Session 3 | 108.05 | 108.09 (seam impact) |

- **The mechanism works:** the running game takes the new fuel (5.4 L after the first flying lap, 2.0 L after the second), the practice memory is loaded, the first flying lap is 1.2 s faster than the first lap of practice, no track limit in any lap.
- **It does not yet give a qualifying time.** The best, 107.78, is no better than the race best lap (107.75 at 50 L). About 28 kg less (2 %) shows as 0.2 to 0.3 m/s on the straights. So the remaining 0.8 s has to come from the driving, not from the fuel.

**A loss found on the way.** From 630 to 970 m the laps fall into two groups, 6.33 to 6.36 s and 6.41 to 6.56 s, in every run of L.54. They part at 560 m, before the car runs wide: on the slow laps the driver takes 2nd for the corner at 460 m and then sits on the rev limiter at full throttle for 0.7 s, mid-corner; on the fast laps it stays in 3rd. This, and not only the throttle of K25, is behind the loss described in section 30.

**Over the whole lap:** about 1.2 to 1.6 s on the limiter in gear (over 7300 of 7400 rpm, over half throttle): 4050 m 0.42 s, 550 m 0.3 to 0.4 s, 1550 to 1600 m 0.25 s, 4650 m 0.2 s, 750 m 0.2 s. At 570 m the car gains 2 to 3 m/s2 there against 5 in the next gear. An upshift itself costs about 0.01 s. Cause: the upshift rules read `shared["duty"]` and `shared["brake"]`, which at that point hold the base driver's pedals; where that one lifts, the limiter rule waits. K17 had found the same for another rule.

**K28, two options:**
- `--optimum-gear-own-power`: the upshift rules read the pedals this model sent last.
- `--optimum-gear-top-lat A`: no lower gear for a corner if it runs out of revs within 4 s while the plan still corners harder than A. At 11 it changes one choice on the recorded plans, 2nd to 3rd at 460 m; no places in the rule.

**Result, 10 laps each, no track limits:**

| Option file | Mean | Best | Limiter in gear, s a lap |
|---|---|---|---|
| L.58 = L.54 + both parts | 108.105 | 107.79 | about 0 |
| L.54, control | 108.096 | 107.82 | 1.4 |
| L.57 = L.54 + own power only | 108.039 | 107.79 | about 0 |

**Not enough alone (-0.06 s, rule 0.1 s).** It gains 0.05 s from 630 to 970 m and loses 0.04 s from 1335 to 1925 m: freed from the limiter, the thrust model now changes up at 0.95 of the limit, near 7000 rpm, and that is too early. From the engine file, the next gear pulls less than the present one at every speed up to the limiter (2nd to 3rd 0.84 at 7000 and 0.87 at 7300; 3rd to 4th 0.89 and 0.92; 4th to 5th 0.93 and 0.94). Measured at full throttle in 2nd: 6.1 m/s2 up to 7300 rpm, 5.2 just above it, 3.0 at the limiter. So the best change is at about 7300, and nearly every change so far came before it or after it. `--optimum-gear-top-lat` is not kept in the candidate: no gain.

**K29 `--optimum-gear-shift-rpm RPM`:** change up only when the revs, by their present rise, reach RPM within 0.05 s (measured: 25 ms from command to neutral, plus a control loop). L.59 = L.57 + K29 at 7300, running against L.54.

## 33. L.59: change up just under the limiter (K29), race base (2026-12-16)

L.59 = L.54 + `--optimum-gear-own-power --optimum-gear-shift-rpm 7300` (section 32). 10 laps each, order reversed in the second queue:

| Queue | L.59 | L.54, control | Change | Track limits |
|---|---|---|---|---|
| 1 (L.59 first) | **107.878** (best **107.66**) | 108.135 (best 107.91) | -0.257 s | none |
| 2 (L.54 first) | 107.948 (best 107.80) | 108.061 (best 107.81) | -0.113 s | none |
| Both | **107.913** | 108.098 | **-0.185 s** | none |

- **L.59 is the race base (model `optimum-l59`).** Laps 2 to 10 lie within 0.26 s in the first run and 0.11 s in the second. Upshift commands now come at 7265 to 7286 rpm (7044 with K28 alone).
- **Impacts on L.59, 20 laps:** 4 at the seam, 3 at x -3.2, z -2.2 (two laps of the first run, one of the second). Counted clean as before; for the review.
- **Where:** 0.03 to 0.06 s in most sections, in both queues. **It loses 0.11 to 0.13 s from 1925 to 2395 m** in both.

**Cause of that loss, and K30.** The section factors (plan J) come from the lowest front grip measured while the car corners at over 8 m/s2. From 1750 to 2000 m the lateral is just about 8; L.54 passed it and got a factor of about 1.05, L.59 stayed under it, got no reading and so a factor of exactly 1.00. The plan at 1960 m is 64.8 instead of 68.2 m/s and the braking starts about 12 m earlier for the whole run. No hard cornering means that the grip is all there, not that it is unknown. **`--optimum-learn-unloaded` (K30):** such a section counts as grip 1 (factor 1.055). It matters only where the car brakes in such a section. **Running:** L.60 = L.59 + K30, then L.59.

**Next, L.61 = L.60 + `--optimum-tau 0.11`.** Measured on L.59 (102 brake applications above 45 m/s): 75 ms from the brake command to 5 m/s2, 155 ms to 10 m/s2; the command itself needs 30 ms from 0.3 to 0.6. That is a delay of about 0.1 s. The pedal law previews 0.15 s, so it brakes a little early and the car runs 0.3 to 1.5 m/s under its plan in 11 of 13 braking stretches (over it by 0.5 at 3700 m). Unlike L.56 this does not ask for more deceleration than the plan; but L.56's lesson stands: watch the rear grip at turn-in at 2520 m.

**K30, first queue (10 laps each, no track limits):** L.60 **107.774** (best **107.49**, laps 3 to 10 within 0.16 s), then L.59 107.941 (best 107.70): **-0.167 s**. Where: 0.126 s from 1925 to 2395 m, as predicted, and 0.094 s from 2950 to 3640 m: the braking zone before 3140 m starts in a section without a reading too (plan at 2920 m 65.3 instead of 61.9 m/s). Impacts: L.60 two, both at the seam; L.59 three, all at x -3.2, z -2.2. **Running:** L.59, L.60 (repeat), L.61 (tau 0.11).

## 34. L.60 is the race base (K30); brake preview 0.11 s rejected as it is (L.61) (2026-12-16)

10 laps each:

| Queue | L.60 | L.59, control | Change | L.61 (tau 0.11) |
|---|---|---|---|---|
| 1 (L.60 first) | **107.774** (best **107.49**) | 107.941 (best 107.70) | -0.167 s | |
| 2 (L.59 first) | **107.760** (best 107.54) | 107.969 (best 107.73) | -0.209 s | 107.857 (best **107.29**), 1 track limit |
| Both | **107.767** | 107.955 | **-0.188 s** | |

- **L.60 is the race base (model `optimum-l60`).** No track limit in 20 laps; two seam impacts in the first run, none in the second. The gain is at 1925 to 2395 m again (0.12 s) and 2950 to 3640 m (0.07 s).
- **L.61 fails:** a track limit on lap 9 (2675 m, 110.40). Its other nine laps average 107.57, 0.2 s under L.60, with gains mostly from 2950 to 4335 m.
- **Where L.61 goes wrong:** at 2520 m, braking while turning in, the rear axle has 0.57 and 0.54 of its grip left on laps 9 and 10, against 0.65 to 0.69 on L.60 laps 7 and 9. This is the same place as L.52 and L.56, so the third failure there. At 2480 m L.61 and L.60 are equally fast; the extra 0.3 to 0.4 m/s comes only after turn-in.
- **Checked offline and dropped: learning from the rear axle too.** The rear tyres wear 2.5 times as fast as the front (0.972 and 0.989 left after 10 laps), and the learning reads the front only and stops after lap 4. But from 2500 to 2750 m the lowest front and rear grip are the same (about 0.52), lap after lap, so it would not have changed the plan.

**Next, K31 / L.62:** the short preview in a straight line only. As the car takes on lateral acceleration, the preview goes back to 0.15 s (full at half the lateral limit). No place in the rule.

## 35. Card RH, first screen: the standard ride height stays (2026-12-16)

L.60, 50 L, 6 laps each in one queue, both ends moved together, reverted after. Laps 2 to 6:

| Ride height | Mean, laps 2 to 6 | Best | Floor under 0 / 5 / 20 mm, s a lap | Impacts | Track limits |
|---|---|---|---|---|---|
| Standard (65 front, 80 rear) | **107.602** | 107.50 | 0.27 / 0.54 / 5.3 | 1 | 0 |
| 5 mm lower | 107.622 | **107.49** | 0.46 / 1.03 / 10.1 | 5 | 0 |
| 5 mm higher | 107.692 | 107.59 | 0.16 / 0.29 / 2.6 | 1 | 0 |

- **Lower is not faster (+0.02 s) and touches the floor about twice as long;** higher is 0.09 s slower. The optimum is at or just under the standard height, and no step here can give 0.1 s. One run each, so differences of a few hundredths are not settled.
- Section by section the lower car gains about 0.035 s at 1925 to 2395 and 3640 to 4335 m and gives it back from 2950 to 3640 m. Top speed is the same at all three heights (69.6 m/s).
- **Not tested:** rake (one end alone), and packers or springs to hold a lower car off the ground (step 3 of section 29). The plan and the driver were tuned at the standard height, so this compares the heights for this driver, not for one re-tuned to each.
- Impacts of the lower car: three at the seam, two at x -6.8, z -0.8 (outside the seam rule; laps 2 and 3). Standard: one at x -3.2, z -2.2 (lap 3).

**K31 `--optimum-tau-turn SEC`** (section 34) is built; 41 offline checks pass. **Running:** L.62 = L.61 + `--optimum-tau-turn 0.15` against L.60, 10 laps each.

## 36. L.62 rejected, preview closed for the race; provoked slides at larger angles (2026-12-16)

**K31 / L.62 against L.60**, 10 laps each, one queue:

| Option file | Mean | Best | Track limits |
|---|---|---|---|
| L.62 = L.61 + `--optimum-tau-turn 0.15` | 107.935 | **107.48** | 1 (lap 10, 2675 m, 109.65) |
| L.60, control | **107.763** | 107.51 | none |

- **Rejected.** On its nine clean laps L.62 is only 0.02 s under the control (107.744), and it goes off at the same corner as L.61. The cornering preview lowered the turn-in speed by only 0.2 m/s; the rear grip there still falls from lap to lap (0.63, 0.61, 0.60, 0.57 on laps 7 to 10). `--optimum-tau-turn` stays in the code, off.
- **The shorter preview is closed for the race** until there is fresh evidence. Both failures came on laps 9 and 10, with the rear tyres most worn. **Qualifying is different:** L.61 laps 3 to 7 were 107.29 to 107.52. So L.61 is the qualifying candidate, and only for short runs on fresh tyres.
- **L.60 has now 36 race laps in four runs without a track limit**; the three 10-lap runs average 107.774, 107.760 and 107.763. Impacts outside the seam rule: one at x -3.2, z -2.2 on lap 8 (and lap 3 of the ride height control).

**Larger rear disturbances (section 27, K21).** L.60, throttle forced from 2600 m, pedals handed back at 18.5 degrees of sideslip; the driver does not know the schedule.

| Forced throttle | Yaw rate at hand-back | Result |
|---|---|---|
| 0.60 | about 1.1 rad/s | Peak 21 degrees, one swing to the other side, caught in about 2.5 s; lap 110.88, no track limit |
| 0.80 | about 1.5 rad/s | Spun: throttle closed within 0.3 s and steering turned against it, but full lock came only 1.2 s later, as the car was already round |
| 1.00 | | Not reached |

- **The driver can catch a slide of about 20 degrees when it grows at 1.1 rad/s, not at 1.5.** One run of each level, so this shows where the limit roughly is, not how often it holds.
- **K21 acted in neither:** it needs two swings, the first slide had one and the second none. It is still without an in-game rescue. A spin of this kind needs an earlier cut, before the angle grows, not K21.
- **After the spin the car did not get going again:** over 80 s of stalls and reversing attempts with the steering on full lock at a standstill. That is a separate fault of the recovery, not looked into.

**Running:** L.61 in qualifying: the event (practice at 50 L, three sessions of two flying laps at 12 L), then the standard protocol (27 L, five sessions of 7 laps).

## 37. Mission update: qualifying first (user, 2026-12-16, about 10:35)

Plans L and M continue; no new plan. **Objective: the real MC12 qualifying time, 1:46.975, then the overall pole, 1:45.593.** Both race targets are beaten and stay recorded; race work does not take over the day. All constraints and acceptance rules stand. Min-fuel results are reported beside the standard protocol. After two or three failures a hypothesis needs new evidence. Adaptive driving is advanced through the same work; no memorised corner controls.

| Update, section | Where it goes |
|---|---|
| 1, 2 verify results, baseline, Q-min | below; L.61 standard protocol running |
| 3 ledger | below |
| 4 grip identification | **K32**, below |
| 5 drivetrain | measured worth first: 2 % more drive is 0.25 s; upshifts are done (K29), gear choice in corners open |
| 6 preview by state | K31 was the first form, rejected for the race; next form needs actuator state |
| 7 lines | L.64, below |
| 8 sensitivity | below |
| 9 plan M | K32 is also its first track-capability estimate; a disturbance test on the winner |

**Verified from the local logs:** L.60 1:47.77 over 20 laps (36 laps without a track limit), best 1:47.49; L.62 rejected; L.61 one track limit in its 10 race laps on lap 9, then 10 clean practice laps at 50 L (1:47.59 mean).

**Q-min on L.61 (event, 10 practice laps, then three sessions of two flying laps, FuelSetting 11):** 107.65, **107.15**; 107.68, 107.19; 107.93, 107.31. No impact, no track limit. Fuel 5.3 L at the start of the second flying lap, 1.9 L at its end; 3.41 L a lap. Tyres 74 C on that lap, against 76 C on the best laps of the standard protocol, so the light laps are driven on cooler tyres.

**Lap 7 of the standard protocol runs out of fuel:** it starts with 3.29 L, less than the 3.41 L a lap takes, and loses power from about 4060 m (0.3 to 0.6 s). It never was a measure of the driver. The protocol is unchanged; its best laps are laps 4 to 6.

**Ledger, qualifying laps of L.61 (a lap):** full throttle 61.6 s, part throttle 15.7, braking 28.8, coasting 0.9. Light against heavy: corner minimums equal within 0.5 m/s, straights 0.1 to 0.2 m/s faster. Loaded front tyres at the corner minimums 0.76 to 0.81 of grip, rear 0.80 to 0.87; the side force peaks near 0.6.

**Sensitivity (point mass on the optimum path, the car's own envelope from laps 3 to 6, whole lap; curvature smoothed over about 20 m):**

| Change | Same line | Line re-optimised |
|---|---|---|
| Cornering +3 % | **-0.95 s** | -0.94 s |
| Braking +5 % | -0.24 s | -0.24 s |
| Drive +2 % | -0.26 s | -0.26 s |
| Line, same edge margin (1.0 m) | | -0.21 s |
| Line, 0.5 m margin | | -0.73 s |

- **Cornering speed is worth four times as much as anything else.** The present line is close to the best for its margin; what is left in lines is mainly using more of the track. (A first run claimed over 1 s for the line; most of that was ripple in the path's curvature and too low a cornering limit above 50 m/s.)
- Observed against the point mass: +0.7 s at 2395 to 2950 m and +1.0 s at 2950 to 3640 m; within 0.2 s elsewhere. A point mass ignores direction changes, so not all of it is there to be had.

**Why: the learner cannot see sustained grip.** It takes the single lowest front reading in each 250 m. Where a wheel leaves the ground over a kerb that is near zero. Against the lowest 0.3 s mean of each axle:

| Section | Lowest reading | Sustained front, rear |
|---|---|---|
| 1000 m | 0.59 | 0.72, 0.77 |
| 2000 m | 0.49 | 0.56, 0.65 |
| 2250 m | 0.59 | 0.84, 0.89 |
| 2500 m | 0.37 | 0.67, 0.58 |
| 3000 m | 0.58 | 0.81, 0.75 |
| 3750 m | 0.44 | 0.55, 0.58 |

At the 3140 m chicane the plan asks for 8 to 9 m/s2 of cornering where the car holds 16 elsewhere.

**K32 `--optimum-learn-sustained GAIN`:** after each learning lap a section's factor moves by GAIN x (sustained grip of the worse axle - 0.65), at most 1.5 % a lap, within 0.95 to 1.12. Up only where both axles showed more, down where one is past the target, unchanged without sustained cornering (no evidence). The rear counts only off the power. No places in the rule; this event only.

**Queue (27 L, 6 laps each, straight after L.61's protocol, whose sessions are the control):** L.63 = L.61 + K32 (gain 0.1, 10 learning laps, factors joined over 100 m); L.64 = L.61 on a re-optimised whole-lap line with a 0.5 m margin and its speeds matched; L.65 = both.

## 38. Qualifying on L.61: 1:47.14 (2026-12-16, 10:01 to 11:20)

Standard protocol unchanged (27 L, five sessions of 7 laps):

| Session | Best clean lap |
|---|---|
| Q1 | 107.13 |
| Q2 | **107.10** |
| Q3 | 107.22 |
| Q4 | 107.16 (seam impact; 107.17 without one) |
| Q5 | 107.14 |

- **Median 1:47.14 (L.51 1:47.97, -0.83 s); best lap 1:47.10.** 35 laps without a track limit. The median is the same on the strict impact rule.
- **The real qualifying time, 1:46.975, is 0.17 s from the median and 0.13 s from the best lap.**
- **L.61 is the qualifying driver (model `optimum-l61`), for short runs only.** L.60 did not run the protocol, so how much of the gain is L.61's preview and how much came with L.54 to L.60 is not separated.
- One spike outside the seam rule: Q4 lap 7, x -3.2, z -2.2; that lap does not count for anything.

## 39. First lap under the real qualifying time; K32 and the new line, first screens (2026-12-16)

27 L, 6 laps each, in one queue directly after L.61's protocol (its sessions are the control: laps 2 to 6 average 107.27, bests 107.10 to 107.22):

| Option file | Laps | Best | Track limits |
|---|---|---|---|
| L.63 = L.61 + K32 | 108.46, 107.10, 107.21, off | 107.10 (spike at x -6.8) | 1 (lap 4, 4624 m), stopped |
| **L.64 = L.61 + whole-lap line, 0.5 m margin** | 108.25, 107.13, 107.05, **106.91**, 107.20, 107.19 | **106.91, no impact** | none |
| L.65 = both | 108.23, 107.75, 107.28, 109.64 | 107.28 | 1 (lap 4, 2598 m), stopped |

- **L.64 lap 4, 1:46.91, is the first lap under the real MC12's 1:46.975.** One lap in a screen, not a protocol result.
- **The line by section (median against L.61):** 1335 to 1925 m **-0.165 s**, 3640 to 4335 m -0.07, 970 to 1335 m -0.05, 235 to 630 m -0.02; 630 to 970 m +0.03; 1925 to 2950 m none; **2950 to 3640 m +0.27 s** with new kerb hits at x -3.5 to -6.2, z -1.7 to -2.7 (three laps of five): the smaller margin does not work at the chicane. These places are near the two spots of section 27, but the hits come from the new line and are not counted as clean.
- **K32 by section (L.63):** gains 0.09 s at 235 to 630 m and 0.07 s at 2950 to 3640 m, loses 0.10 at 630 to 970 m and 0.25 at 2395 to 2950 m. Two faults of the rule: it counted grip left while braking as room for a faster corner (2250 to 2500 m rose by 9 %, the car came too fast into the 2520 m corner), and it kept raising corners already at 0.72 to 0.78.

**Second forms, running (27 L, 6 laps each: L.66, L.67, L.66):**
- **L.66:** L.64's line only where it measured a gain (3270 m over the start line to 620 m, and 970 to 1930 m), eased over 60 m; the old path elsewhere. This picks the reference line by measured section time; the controls are the same everywhere.
- **L.67 = L.66 + K32 corrected:** no reading while the brake is on; up only above 0.78 of sustained grip, down only under 0.5 (`--optimum-sustained-low`), unchanged between.

## 40. L.66: laps under the real qualifying time, repeated (2026-12-16)

27 L, 6 laps each, one queue:

| Option file | Laps 2 to 6 | Best | Impacts | Track limits |
|---|---|---|---|---|
| **L.66** | 106.95, 106.84, 106.85, **106.70**, 106.71 | 106.70 | none | none |
| L.67 = L.66 + K32, second form | 106.73, 106.69, 106.71, 107.08, (106.46) | 106.69 clean; 106.46 with a spike at x -3.2, outside the seam rule | 1 | none |
| **L.66, repeat** | 106.98, 106.73, 106.75, 106.69 (seam), 106.81 | 106.69 | 1 (seam) | none |

- **L.66 is 0.46 s under L.61 at its laps 2 to 6** (average 106.80 against 107.27), and nine of its ten laps are under 1:46.975. The gains are where they were measured on L.64: 1335 to 1925 m -0.165 s in both runs, 970 to 1335 m -0.06, 3640 to 4335 m -0.05 to -0.06, 235 to 630 m -0.04 to -0.07.
- **So the line was worth more than the earlier closures said** (L.7 to L.9, L.18, L.36). What is different: the whole lap in one optimisation, the speeds matched in the column the pedals read, a smaller margin to the edge, the measured sections picked, and a driver that follows its path better.
- **L.67:** K32 gains 0.12 s at 2950 to 3640 m and 0.06 s more at 1335 to 1925 m, and loses 0.17 s at 2395 to 2950 m. The factor of the section from 2250 m rose to 1.11: it has sustained cornering on the throttle and spare grip there, but no corner minimum, so its speed only decides how fast the car arrives at the next corner.

**Next:** the standard protocol on L.66 (running). Then L.68 = L.66 + K32 third form: only a section that holds one of the plan's corner minimums may move.

## 41. User briefs of 2026-12-16 on CasADi and the other libraries: what is taken up, first CasADi result

Two user briefs (minimum-time optimal control with CasADi; scikit-learn, Polars, CMA-ES, Matplotlib). The rule taken from both: a library earns its place through a faster accepted lap, a better prediction, more robustness or less experiment time. Offline only; nothing new enters the 100 Hz loop.

**Prior work read:** TUMFTM `opt_mintime` (source: distance as the free variable, states speed, sideslip, yaw rate, offset and heading, Gauss-Legendre collocation, load-dependent Magic Formula, friction circle per wheel, actuator rates; LGPL-3.0, no code copied). Of the MPCC repository only the text (its equations are pictures), of arXiv 1711.07300 only the abstract; acados and the CasADi manual not read yet.

**Checked here:** CasADi 3.8.2 with Ipopt (MUMPS); also fatrop, OSQP, qpOASES, HPIPM.

**Built (scratch scripts, not in the repository until a line passes in the game):** whole-lap minimum time in distance, trapezoidal collocation at 2.5 m, periodic. First a point mass, then a single-track car with Horizon's K.24 axle fit, steering and acceleration rates as controls.

| Finding | Evidence |
|---|---|
| It converges reliably | point mass about 1 s at 5 m; the same 98.905 s from four starts. Single track 3 to 8 s at 2.5 m |
| First answers were wrong, and why | 5 s of gain came from a reference whose smoothing cut the 3140 m chicane's curvature from about 0.026 to 0.016 1/m. The older optimiser (section 37) smooths over a similar length, a probable part of why L.64 lost time there |
| A point mass is not enough at the chicane | 34 m/s against 22 driven |
| **The single-track model predicts measured line gains** | L.66 against the old path, predicted / measured (two runs): 235 to 630 m -0.08 / -0.07, -0.04; 970 to 1335 m -0.08 / -0.06, -0.06; 1335 to 1925 m -0.19 / -0.16, -0.17; 3640 to 4335 m -0.06 / -0.06, -0.05 |
| Where it fails | kerbs are not in the model: L.64 at the chicane, predicted -0.08, measured +0.27 |
| **What limits the chicane: the kerb** (too strong: L.68 gained 0.18 s there with more corner speed, section 43) | at 3110 to 3130 m the rear axle load falls to zero and lands at up to 9 kN on one wheel, in every lap; sampled every 10 m on one lap, the front grip fraction stays at 0.74 or more; the rear falls to 0.46 under braking at 3070 m and to 0.64 at 3160 m, so the front has room and the rear at times does not |
| Absolute lap time is optimistic | 101.1 s on L.66's line against 106.7 driven: use differences between lines only |

**Limits of this evidence:** the sections used for the check are the ones L.66 was built from after L.64's run, so they are measured places, not blind ones. L.69 is the first blind test.

**L.69 (queued):** the single-track optimum at 0.75 m margin. It stays on L.66's line where an axle is unloaded (under 3 % of its median load) in three laps or more: 1520, 2600, 3100 and 4520 m, 580 m in all. This rule comes from measured wheel loads, not from a list of corners. Predicted against L.66: **-0.60 s** over 235 to 4335 m (every section faster, largest at 630 to 970 m -0.13 and 3640 to 4335 m -0.12); the existing numba evaluator, independent of the solver, says -0.74 s for the lap. The advantage holds with 5 % less grip and with 10 % less braking. Smallest room to the edge 0.57 m (L.66: 0.44).

**Order of the further applications:**
1. L.69 in the game, then predicted against measured by section. If it holds, the tool goes into `scripts/` with a test, and the full protocol follows.
2. Kerbs: the height of the kerbs along the line (the corridor and surface tools have the geometry) as a limit in the problem, so the chicane can be optimised.
3. Counterfactual: from the car's real state before the section with the largest loss, the model's best continuation against what the driver did; the aim is a general mechanism, never a command sequence.
4. Polars: the full logs to parquet with run, commit and options; then the same section ledger by a lazy query, timed against `gtr2-ledger.py`. Matplotlib: one fixed candidate-against-incumbent page (time difference, speed, line, loads). PyArrow is not added: Polars writes parquet itself.
5. scikit-learn: the residual of the single-track model (yaw rate and lateral acceleration), held out by session and by corner.
6. CMA-ES: only for a controller problem with interacting settings that the plant can rank.
7. Moving-horizon estimation and predictive control in shadow mode belong to plan M; they start after the qualifying target.

## 42. Qualifying on L.66: 1:46.75, under the real MC12's 1:46.975 (2026-12-16, 12:41 to 13:59)

Standard protocol unchanged (27 L, five sessions of 7 laps):

| Session | Best lap, strict impact rule (seam only excepted) |
|---|---|
| Q1 | 106.76 |
| Q2 | 106.75 |
| Q3 | 106.71 |
| Q4 | **106.69** |
| Q5 | 106.81 (a 106.74 lap has a spike at x -6.8, z -0.9, outside the seam rule, and does not count here) |

- **Median 1:46.75, best lap 1:46.69; L.61 1:47.14 (-0.39 s).** The median is 0.22 s under the real time, and each of the five session bests is under it. 35 laps without a track limit.
- Every best lap above is free of any impact, the seam included.
- **Spikes outside the seam rule, for the user's review:** Q3 lap 3 (x -3.2, z -2.2), Q5 lap 3 (x -3.2, z -2.2) and lap 5 (x -6.8, z -0.9). None is used in the result. Impacts at the seam: Q1 lap 2, Q2 lap 3, Q3 laps 3 and 7, Q4 lap 4.
- The last lap of each session loses 0.3 to 0.8 s: the fuel runs out (section 38). The protocol is not changed.
- **The line was picked by section from measured gains on this track** (windows 3270 to 620 m and 970 to 1930 m, section 39). The driver has no rule for a place; the reference line has. L.69's line replaces this hand choice by one optimisation and one rule on measured wheel loads.
- **Model `optimum-l66`, short runs only**; no race-distance run. The path is local (`scripts/gtr2_ui/runs/optimum/l66_qualifying/`, with the scripts that made it; sha256 starts b60ddfc918daf2ca).
- **Open target: the pole, 1:45.593**, 1.16 s from the median.

## 43. L.69 fails, and why; L.68 gains 0.45 s; K32's evidence corrected (2026-12-16, afternoon)

User brief of 14:15: the pole (1:45.593) is the target; complete L.69 and L.68, correct K32's evidence, kerbs and numerical checks for the optimiser, sensitivity with the dynamic model, the new libraries where they help, Q-min, plan M.

27 L, 6 laps each, straight after L.66's protocol (its sessions are the control):

| Option file | Laps 2 to 6 | Track limits |
|---|---|---|
| L.69 (line from the single-track optimum) | 107.56 (spike at x -3.2, z -2.2), off | 1 (lap 3, 4573 m), stopped |
| **L.68 = L.66 + K32, third form** | 106.80, 106.54, 106.59, 106.45, **106.30**, no impact | none |

**L.69, predicted against measured (lap 2 against L.66's lap 2):**

| Section | Predicted | Measured |
|---|---|---|
| 235 to 630 | -0.09 | -0.03 |
| 630 to 970 | -0.13 | **+0.09** |
| 970 to 1335 | -0.06 | **+0.14** |
| 1335 to 1925 | -0.05 | +0.04 |
| 1925 to 2395 | -0.07 | -0.05 |
| 2395 to 2950 | -0.07 | -0.06 |
| 2950 to 3640 | -0.01 | -0.05 |
| 3640 to 4335 | -0.12 | **+0.22** |

- Three sections hold; four have the wrong sign or lose. The line was followed as well as L.66's, so it is not tracking.
- **Mechanism:** the losses are on the exits of corners where the line swings back quickly. At 540 m the car corners at 17.7 m/s2 instead of 14.8 and the driver has 0.44 of throttle instead of 0.94; it leaves 2 m/s slower. With the measured cornering cap in the model, L.69's line swings its cornering at 68 m/s3 (99th percentile) against L.66's 56.
- A first explanation, too much drive allowed while cornering, was checked and is wrong: the driven laps do better than the ellipse used (0.67 to 0.92 of full drive at the cornering limit).
- The optimum is flat: lines up to 2 m apart cost almost nothing in the model, so it picks swings that only the model can drive.

**Numerical checks:** sections at 5, 2.5 and 1.25 m mesh: 2.5 m is within 0.04 s of 1.25 m everywhere; 5 m is 0.17 s off at the chicane. The line itself differs by 0.29 m rms (2.0 m at most) between 2.5 and 1.25 m. The numba evaluator gets its curvature from the path file, smoothed over about 35 m, so it shares part of the error of section 41: it is not a full second opinion at the chicane. Not done: adaptive mesh, wheel footprint (the axles swing at most 0.39 m at the largest heading angle).

**L.71's line (queued):** the same problem with the measured cornering cap, a cost for quick swings of cornering and for leaving L.66's line. Predicted -0.69 s over 235 to 4335 m (L.69 with the same model -0.59), 0.29 m rms from L.66's line, swings 44 m/s3, calmer than L.66. Corner speeds at most 2 % up; the rest is left to the learner.

**Sensitivity, single track, measured cornering cap, line re-optimised (lap time):**

| Change | Time |
|---|---|
| cornering cap +3 % / -3 % | -0.38 / +0.47 s |
| front tyre +5 % | -0.46 s |
| rear tyre +5 % | -0.17 s |
| drive +2 % | -0.26 s |
| braking +5 % | -0.15 s |
| margin 0.1 m less | -0.33 s |
| cornering swings at half the cost | -0.12 s |
| combined-slip cost -10 % | -0.01 s |
| pedal or steering rate +-25 % | 0.00 s |

So front grip and track width carry the remaining time; faster pedals and steering do not, for the ideal line. What the driver itself could recover is a separate question.

**K32, what was wrong (the user's review):** `np.fmin` let one axle alone raise a section. L.68's gain came through exactly that: it raised only 3000 to 3250 m, by 1.5 % a lap to 1.085, and won 0.18 s there, and in that section the rear was never read, because the driver is on the throttle.

**K32, fourth form (in the queue; 55 offline checks):**
- up only with both axles observed (five readings each); down when either is under the low limit; a missing axle is no evidence;
- under power the rear's reading is a lower bound (drive only takes side grip away): above 0.70 it proves spare grip, below it says nothing. Side force peaks near 0.6. In L.68's log the chicane's rear reads 0.71 to 0.76 under power, so it still qualifies, now on evidence from both axles;
- a window stays inside one section and one direction of cornering, off the brakes (commanded or still applied), with the axle on the ground;
- the corner mask is taken from the plan the lap was driven on; an incident (-3 %) or a falling grip plan now also lowers the learned factor, which it used to overwrite.

**Queue:** L.70 (= L.68 with the fourth form) and L.71 (= L.70 on the new line), one session of 7 laps each at 27 L, then the standard protocol on the faster clean one, in new sessions.

**Polars, first use:** 136 full logs (970 laps since 2026-12-15) to one lap table in 21 s, 84 kB of parquet. In 676 legal laps no run's median beats L.68 by more than 0.05 s in any section, nor together with the next section. Older runs hold no repeatable faster section to learn from; new time has to come from lines or cornering speed not driven yet.

## 44. L.66's line can be rebuilt; kerb loads not yet predictable (2026-12-16, 14:45)

**L.69, second session (27 L):** 108.76, 107.55, 107.62, 108.95, then 118.93 with two track limits. No impact. Slower than L.66 on every lap again, so the line is rejected; the mechanism is in section 43.

**K32, fourth form:** installed in the live driver; 58 offline checks, 0 failed (commit 38a64de). L.70 is its first game test.

**Reproducible line:** `scripts/gtr2-line-build.py` replaces the two scratch scripts. From `optimum_path.npz` and `full_20261216_101738.csv` it gives L.64's line, and with `--keep 3270-620 970-1930` L.66's; the largest difference in any column is 0. Limits:
- both inputs are local run files; a fresh clone does not have them;
- the stretches were chosen from measured section times, so the choice is still a manual step.

**Kerb geometry, first attempt: not usable yet.** The collision meshes of road, kerb, grass and sand give a height under all four wheels everywhere on the lap (28,555 triangles). A quarter-car model over those heights was compared with the logged wheel loads of one L.66 lap, slow load changes removed:

| Version | Best correlation per wheel |
|---|---|
| heights at the log's samples | 0.14 to 0.24 |
| wheel position scanned on a grid | 0.21 to 0.26 |
| 1 ms steps between samples | 0.14 to 0.24 |

The log has about one sample per metre, and at the chicane the load goes from 0 to 15 kN between samples, so single samples are a poor target. Not shown: whether the heights, the wheel positions or the suspension values are wrong. No kerb constraint is built on this. The places where the car is measured to unload stay the only kerb information the line optimiser has.

## 45. L.70 and L.71 slower; an incident's cut is now temporary; tracking error found; stopped by a disk fault (2026-12-16, 15:20)

27 L, 7 laps planned each:

| Option file | Result |
|---|---|
| L.70 (= L.68 with K32, fourth form) | laps 2 to 7: 106.74, 107.01, 106.99, 107.08, 106.90, 107.63; all clean |
| L.71 (= L.70 on the smooth CasADi line) | slid on the exit at 1240 m on the first flying lap, off at 1326 m, stuck; no flying lap |

- **L.70, cause:** the new evidence rule still gave the chicane's gain (-0.18 s at 2950 to 3640 m). The loss (+0.22 s at 3640 to 4335 m, +0.09 s at 2395 to 2950 m) came from the incident cut, which was never given back: 3 % at 3750 m after one lap, 6 % at 2500 m after two.
- **K32, fifth form** (commit bfca14d; 70 offline checks, 0 failed; **not yet driven**): the learned gain is kept relative to the grip plan; an incident undoes the latest raise and cuts 3 %; each clean lap gives back half of the cut; incidents lap after lap add up. L.72 = L.70's options with it. Its first session was cut off on lap 1 or 2 by the computer's crash: no result.
- **L.71** and L.69 both failed on a corner exit, under throttle. The model does not represent that limit, so its line gains are not to be trusted.

**The car does not drive the planned line (L.68, laps 3 to 6):** it cuts corners by 1 to 1.5 m at 1500, 2500, 2600, 3100 and 4000 m, the same within about 0.05 m on every lap. The tracker feeds back heading, so the nose-in angle of cornering (2 to 4 degrees) counts as an error; the feedforward of 1.9 L kappa, about twice the angle the car needs, works against it, and the two cancel only on average. The fitted car model with the tracker reproduces the pattern (correlation 0.83, 0.33 m rms). A correction for the cornering sideslip was planned as cards M5 and C5 (plan 8) and never built. In the model, a half share of it, capped at 13 m/s2, lowers the error from 0.60 to 0.48 m rms; the full correction runs off the road. Whether cutting costs time is not known.

**Where L.68's best lap loses against the model on the same planned line:** 2.0 s in all, of which about 1.2 s between 2450 and 2750 m and 3000 and 3250 m. Braking 0.88 s, driving out 0.87 s, cornering at the limit 0.22 s. Part of it is the line difference above.

**Stopped:** the computer's only disk logged write errors from 14:58 and Windows crashed at about 15:05 (a "write protect" failure is in its log, also on 2026-12-13). No more sessions until the disk is dealt with: a session writes large logs. Next after that: L.72, one session, then the protocol if it is clean and under 1:46.60.

**Addition (15:20, offline): the corner cutting is not a loss.** The single-track model's best lap on the path L.68 really drove is 102.69 s, 1.25 s less over 235 to 4335 m than on the planned line (per section: -0.21, -0.08, -0.26, -0.03, -0.03, +0.04, -0.60, -0.08). Half of it is at the 3000 m chicane, where the path's smoothing flatters the result; without that section it is still 0.65 s. So:
- making the tracker follow L.66's line exactly (cards M5 and C5) would probably cost time; not to be built for that purpose alone;
- new lines should be optimised from the driven path, and the tracker's cutting counted in, which L.69 and L.71 did not do. A possible part of why both failed; not shown;
- the driver's own loss against the model on the path it drives is larger than the 2.0 s above, about 3 s. The model has no limit for throttle on a corner exit, so this is not all reachable.

**Line optimised from the driven path (15:25, offline, not driven):** shifts of at most 0.3 m promise 0.10 s over 235 to 4335 m, at most 0.6 m promise 0.32 s; L.71 had promised 0.69 s. A check of the extra cornering a line asks for on corner exits flags L.69 at 550 m, where it did lose its throttle, but not L.71 at 1240 m, where it slid: it is not a sufficient test. At the 0.6 m size it flags 600, 2150 and 2700 m. No option file was made. Order once the game can run: L.72 first (learning on the proven line), a small line change after it.

## 46. Repeated gear changes on the out lap; L.72 stopped by the disk again (2026-12-16, 17:00)

The user heard an a-b-a-b gear pattern during L.72's out lap. Searched: 140 logs of 15 and 16 December, about 1,274 laps.

- **No quick a-b-a-b** (each stay after the first under 1.5 s) in any of them.
- **A false 2-3-2 at two slow corners of the out lap**, at x -505 z 0 and x 10 z -10, in all three sessions examined (L.72 and two earlier ones). At 10 to 11 m/s the revs stand at the limiter (7433) while the rear wheels imply about 1,900: the clutch is in and the throttle open. The driver changed up to 3rd on those revs, the engine flared to the limiter a second time in 3rd, and 2nd came back after 2.5 s. L.72's own log (`lap_drive.log`) confirms the cause: the anti-stall put the clutch in at 89.6 s (1990 rpm, 11.6 m/s), the false change up followed at 90.2 s, and in 3rd the revs fell again and the clutch went in a second time at 91.2 s. The same at 108.9, 109.4 and 110.4 s.
- **On flying laps** 4th is taken for about 0.4 s before the braking at 1100 to 1200 m, and 5th for about 1.2 s after 1700 m. These are single changes up just before braking, not hunting. What they cost is not measured.

**K33 `--flare-guard RATIO`** (off by default): no limiter upshift and no change by the thrust model while the revs are above RATIO times what the rear wheels imply in the engaged gear. In two sessions with flying laps all 222 flying upshifts had a ratio of 1.0; the six false ones had 3.8 to 4.0. Tested offline only; **not driven**. It prevents the false change; the clutch and the first flare remain.

**L.72** was stopped on its out lap by the disk alarm (`docs/disk-errors-2026-12.md`): no result.

## 47. The guard reviewed: the anti-stall was the real fault (2026-12-16, evening; offline only)

**Review of K33.** The guard stops the false change up, but the clutch is still pressed for a second at full throttle: the car coasts and the engine sits on the limiter. The cause is the anti-stall rule: clutch in under 2,000 rpm, held a fixed second, let out over 0.5 s.

- The engine idles at 1,200 to 1,300 rpm (car file), and 14 sessions of 16 December hold thousands of samples under 2,000 rpm with the clutch out and the engine alive. Both real stalls were in the 14:54 crash session, with the clutch being let out or partly in and the revs collapsing: the fixed second ended while the wheels were nearly stopped.
- The 2,000 was set in November as an early warning of spins.

**K34 `--anti-stall-live RPM`** (off by default; 1400 checked): above 3 m/s the clutch goes in only when the revs the rear wheels impose are about to fall under RPM within 0.25 s, or in a spin. It comes out once they are safe, the brake is off and the car no longer slides (3 s at most), and leaves the pedal to the stuck-car recovery when that starts. Below 3 m/s the old rule stands.

**Model `scripts/gtr2-clutch-sim.py`:** torque curve, inertia, gears and clutch torque from the car's files; the wanted speed, the drag and the rolling radius from the recording. Both corners, three sessions:

| Version | Clutch presses per corner | On the limiter | Time over about 50 m |
|---|---|---|---|
| Recorded | 2 | 1.22 to 1.33 s | 3.98 to 4.03 s |
| Model, old logic | 1 or 2 | 0.7 to 1.2 s | 3.84 to 3.85 s |
| Model, K33 alone | 1 | 0.9 to 1.2 s | 3.76 to 3.80 s |
| Model, K34 (with or without K33) | 0 | 0 s | 3.72 to 3.75 s |

- **About 0.10 to 0.13 s a corner against the modelled old logic**, two corners, out lap only. K33 alone gives roughly half. **No gain is expected on a clean flying lap**, where the clutch was not pressed.
- **Limits:** the old logic is reproduced well for about 1.2 s (speed within 0.3 m/s); later the second press comes at another moment (speed rms 1.4 to 1.6 m/s over 4 s), and the model is 0.15 s faster than the recording. Use it to rank the versions, not for exact times.
- With K34, K33 changes nothing in the model; it stays as a second line of defence where the clutch is rightly in.

**The driver's own code** (block and pedal thread, cut out and run in real time on recorded signals with a stand-in joystick): no press at the first corner; at the second, under hard braking, one of 0.32 s instead of about 1.5 s (the model shows none there); held while the wheels are too slow; gives way to the recovery. **Not driven in the game.** To watch on the first drive: a stall, or a press on a flying lap.

## 48. Gear and clutch decisions rebuilt; a-b-a-b resolved offline (2026-12-16, evening; offline only, user's review followed)

**Correction to section 46:** "no quick a-b-a-b" came from a 1.5 s limit on each stay. With 4 s, 126 sessions (1,118 laps, 14 to 16 December) hold 455 chains: **2-3-2-3 on 119 out laps** (what the user heard; each stay 2.5 to 3.3 s) and 3-2-3-2 near 1150 m on 326 flying laps, the last on 15 December, cured by K17. Besides, 4th was taken for 0.4 s just before the brake at 1350 m on 244 of 264 flying laps.

**The user's hypotheses on K33 and K34** (K34 rebuilt as `gtr2_driving/drivetrain.py`, `LiveClutch` and `PedalOwner`):

| Hypothesis | Result |
|---|---|
| Gear changes fake a fall of the revs | Real: the rate included the gear ratio. Now from the wheels' own deceleration |
| The 3 s timeout can stall the engine | Real. No timeout: the clutch stays in until the wheels carry the engine; else a lower gear, and in 1st a launch on a slipping clutch |
| Pedal ownership | Real, twice: recovery could collide with the release ramp, and one that starts without the clutch left the pedal in. One owner for all five writers |
| Hysteresis | Missing. Out at 10 % above the threshold for in |
| K33 blocks a needed change | No: it acts only when the wheels imply under 67 % of the limit |
| Spin lesson lost | Real regression: the grip factor was not lowered after a spin. Restored |
| (found besides) | K34 read the base driver's brake on flying laps; now this model's own |
| 0 presses in the model, 0.32 s in the real code | A rear wheel was locking in the recording; the model assumed rolling wheels. With it the model also shows one press |

**K35 `--optimum-gear-predict S`** (off by default; 0.005 checked) separates "can change" from "pays". Both choices are driven forward up to 3 s against the plan ahead: torque in each gear, 0.09 s without drive, the energy of the engine's falling revs, the limiter, the next braking, a live loss (drag, fuel, slope) and the live traction limit when the rear wheels spin. A held gear stays held unless the change becomes clearly better. A first version with a fixed hold time before the brake was dropped. Only plan knowledge is used, no places. Not used on the out lap (no plan) or under 0.8 of the plan's speed.

Predicted against recorded gain of 194 changes up at five places: 0.029 and 0.027 s; 0.000 and -0.001; 0.006 and 0.003; -0.001 and -0.001; -0.002 and -0.001. Changes that matter gain 0.06 s or more.

**Replay** (`scripts/gtr2-gear-replay.py`, the driver's own gear block in closed loop; the old options give back the recorded sequence, 29 of 29 laps in the last check): 39 sessions of 16 December, 300 flying laps and their out laps.

| | Given back within 0.8 s | a-b-a-b | Changes a flying lap |
|---|---|---|---|
| Recorded | 253 | 36 | 30.4 |
| K33 + K34 + K35 | **0** | **0** | 25.1 |

- The out-lap chain is gone with K33 even when the clutch is in as recorded. K33 alone leaves the changes before the brake; K35 alone leaves the out-lap chain. Both are needed.
- Altered conditions (7 sessions or fewer each): speed -6 %: 0; control loop irregular by up to 80 ms: 0; speed +3 %: 6 left against 104. Laps with incidents: 3 chains become 0. Gears at the slow points are unchanged (29 of 2,120 differ; the old logic's replay differs in 19).
- **Price:** up to 1.1 s on the limiter in 4th before one braking zone (1900 m), where 5th would gain 0.003 to 0.006 s.

**Causes over 22 sessions** (`scripts/gtr2-shift-events.py`, Polars; plots with Matplotlib): flare 44, before the brake 142; no change up from wheelspin, so a short shift for traction has no case yet. Every gear command now has its reason in `shifts_*.csv` and the live event log.

**Tests:** `scripts/test_drivetrain.py` (26 checks on an engine, clutch and car model): steady slow corner, five gear changes, locking, braking to a stop, wrong gear, spin, hovering at the threshold, loop of 10 to 80 ms, recovery taking the pedal. In the crash session of 14:54 the rebuilt clutch is in at the first real stall, where the old one was letting it out.

**Not shown:** nothing here was driven. The replay uses recorded speeds and pedals, so it cannot show effects on grip, line or a stall in the game. **When driving is allowed again:** base, K33 alone, K34 alone, K33 + K34, then K35 on top; compare false changes, clutch presses, stalls, limiter time, corner exit, lap time, incidents. A lap-time gain is not required for a proven out-lap fix; a loss is not accepted.

### 48.1 Second review: no long wait on the limiter (2026-12-16, evening, offline)

The "price" above (up to 1.1 s on the limiter in 4th) was not what a driver would do. Two changes to K35; the figures here replace the K33 + K34 + K35 figures of section 48:

- **Error found:** the prediction used the rolling ratio of revs to road speed. Under power the tyres slip and the ratio is about 3 % higher (28.5 to 28.7 against 27.8), so the limiter comes sooner than predicted. The ratio under power is now learned live. At 900 m 5th is now predicted to gain 0.034 s and is taken; the recorded gain was 0.027 s.
- **`--optimum-gear-limiter-cost S`** (default 0.01, used only with K35): a second on the limiter counts as S seconds of lap time. This is a preference, not physics, and it decides near ties only. No place and no timer is involved.

Replay of 38 sessions, 340 laps with their out laps (the old options give the recorded sequence on 333):

| | Given back within 0.8 s | a-b-a-b | Changes | Longest stay on the limiter in a session, median / worst |
|---|---|---|---|---|
| Recorded | 257 | 38 | 10270 | not compared |
| K33 + K34 + K35, cost 0.008 | 5 | **0** | 9372 | 0.37 / 0.72 s |
| K33 + K34 + K35, cost 0.010 (chosen) | 2 | **0** | 9500 | 0.16 / 0.44 s |

The 2 left are 5th for 0.74 and 0.76 s at 1937 m on a first flying lap. Altered conditions on 4 sessions, two with incidents: loop irregular by 30 or 80 ms 0; speed -6 % 0; -3 % 1; +3 % 10 (recorded, unaltered: 17); no a-b-a-b in any. With the clutch pressed as recorded on the out lap: 0 and 0. Not driven; the limits named in section 48 still hold.

## 49. Live validation night (2026-12-17, from 00:15; new SSD)

**Preflight.** Both repositories pass `git fsck --full`, the game folder is clean, `pip check` is clean, inputs and the log period are as on 16 December, no disk error. **Correction:** `optimum` has been running at about **44 Hz** (22.5 ms median loop), not at 100 Hz as assumed in some notes.

All sessions: 27 L class (FuelSetting 26), 7 laps unless stated, L.66 path. Impact spikes (seam, x -3.2, x -6.9) are not marked here.

| Session | Laps 2 to 7 | Track limits | Reading |
|---|---|---|---|
| L.72 (K32 fifth form; the same options as L.68) | 1:46.89, 1:46.96, 1:46.60, 1:46.47, **1:46.40**, off | 3 (lap 7, stopped) | fast, but not clean: no protocol |
| L.72 + K33 (3 laps) | 1:46.69, 1:46.75 | 0 | |
| L.72 + K34 (3 laps) | 1:46.77, 1:46.90 | 0 | |
| L.72 + K33 + K34 (3 laps) | 1:46.81, 1:46.61 | 0 | |
| L.72 + K33 + K34 + K35 | none: the driver program stopped after lap 1 (1:48.13) | 0 | **software fault**, below |
| **L.73** = all of those + K36 | 1:46.73, 1:46.62, 1:46.54, **1:46.47**, 1:46.54, 1:47.12 (low fuel) | 0 | keeps the pace, no a-b-a-b |
| L.74 = L.73 + `--optimum-unwind-grip 0.85` | 1:46.97, 1:47.08, 1:47.09, 1:47.15, 1:47.18, 1:47.37 | 0 | **rejected** |
| L.75 = L.73 at 100 Hz | 1:47.10, 1:46.80, 1:47.07, 1:47.30, 1:47.68, 1:47.76 | 0 | slower, but **not a fair test** (K38) |

L.74 and L.75 also have K36's threshold at 0.012 instead of 0.005 (3rd at 470 m on every lap; same speed there).

**L.72's off.** At 435 m it took 2nd for the 460 m corner; full throttle in 2nd broke the rear at 515 m. Over 221 laps 2nd and 3rd are equally fast there (4.476 s), with a lowest rear grip of 0.48 in 2nd and 0.76 in 3rd. **K36 `--optimum-gear-corner-predict S`:** the lower of two gears only where driving both out of the corner along the plan gains S seconds. Its signs agree with the recordings at all corners compared. The live value at 460 m is 0.007 s, so the threshold is 0.012.

**Gear and clutch in the game:**

| | a-b-a-b | Upshifts from a flare | Clutch presses (out lap) | Limiter (out lap) |
|---|---|---|---|---|
| L.72 | 1 chain | 2 | 4, 4.11 s | 3.32 s |
| K33 | 0 | 0 | 2, 2.07 s | 2.02 s |
| K34 | 0 | 0 | 0 | 1.19 s |
| K33 + K34 | 0 | 0 | 0 | 1.16 s |
| L.73 (all) | 0, and none on 7 flying laps | 0 | 0 | 1.21 s; longest stay 0.10 s |

- No stall. Time without drive in a change up: median 0.115 s, 90 % under 0.121 s.
- Without K35, 5th or 4th is still given back quickly two or three times a session; with K35 never.
- **K35's 3 s predictions** (227 changes up, 2.5 s and 9.5 m/s on average): median speed error -0.11 m/s, 10 to 90 % -1.09 to +0.25. With 4 to 8 m/s2 of cornering +0.18. The one real weakness is **into 3rd: -1.0 m/s** (-1.9 at 2700 m), where the car gains more than predicted, most likely because the live loss was measured in 2nd with the tyres slipping. It does not change a decision we know of. No change up happened with more than 8 m/s2, so that case is untested.
- **The fault:** K35 stored its prediction under a name K32 used for its learner; the driver stopped at the end of flying lap 1. Not a driving failure. Renamed, and `test_drivetrain.py` now checks that the gear code shares no stored value with the rest.

**K38, incidents by slide time.** The learner's incident was "axle grip under 0.5 for 10 control loops", added up over a 250 m section. Replayed on five sessions: it cuts 3000 to 3250 m on **nearly every lap** (0.23 to 0.33 s in total, more than half of it rear wheelspin on the power), and at 100 Hz ten loops are only 0.1 s, so L.75 was cut in up to five sections a lap. With one continuous slide of 0.2 s, the rear counted only off the power, those cuts go; L.72's real slide and the later laps of L.74 at 2500 m stay. `--optimum-slide-time 0.2`.

**K37, why the smooth lines lost.** The exit-traction limit does **not** explain L.69: predicted -0.20 s against L.66, driven +0.40 s. Part of the cause is in the driver. The unwind gate (K9) holds the throttle near 0.3 until the path has opened by a quarter, and K25 lifts it only past the tightest point, to 2 %. L.69's arcs have nearly constant radius, so between 235 and 970 m the gate held it for 0.67 s a lap (L.66: 0.28 s) with 0.9 of grip left and the car 3.5 m/s under its plan. `--optimum-unwind-ahead 1.0` lifts the gate there (0.44 s a lap on L.69, nothing on L.66). It does not explain the loss at 3640 to 4335 m, where L.69 is 2.7 m/s slower at the hairpin.

**Early warning on new laps:** no false alarm on about 16 clean flying laps of L.72 and the gear arms, none on L.73, one on L.68 and one on L.74. It announced L.72's slide 0.18 s before 12 degrees, when the throttle was already at 0.12: it detects, but could not have prevented this one.

## 50. L.78 qualifies in 1:46.45 (2026-12-17, 01:58 to 03:17)

**L.76** (L.69's line with K37, L.73's other options): 1:51.26 with a track limit, 1:48.27, 1:48.26, then off at the end of lap 4. K37 did its work (throttle 0.62 to 0.85 where the gate had held 0.3 to 0.4) and the line is still 1.5 s slower. So the gate was **not** the reason L.69 lost, and section 49's partial explanation is closed. Third whole-lap line that fails in the game (L.69, L.71, L.76): its arcs lie up to 2.8 m from L.66's. No further line is taken from this model.

**Standard protocol, L.78** = L.73 + K36 at 0.012 + K38 at 0.2 (27 L, five sessions of 7 laps):

| Session | Best lap, accepted rule (seam excepted) | Best lap without any impact |
|---|---|---|
| Q1 | 106.45 | 106.45 |
| Q2 | 106.52 | 106.52 |
| Q3 | 106.43 (seam) | 106.60 |
| Q4 | 106.47 (seam) | 106.60 |
| Q5 | **106.42** (seam) | 106.63 |

- **Median 1:46.45, best 1:46.42** (L.66: 1:46.75, 1:46.69): -0.30 s. Every session best is under L.66's best. 35 laps without a track limit, no a-b-a-b, no stall, no slide over 12 degrees in the session checked. Without any impact the median is 1:46.60 (L.66: 1:46.75, its best laps were all free of impacts): -0.15 s.
- **Spikes outside the seam rule, for the user's review:** x -3.2, z -2.2 on Q1 lap 6 (a 1:46.32 lap), Q2 lap 2 and Q4 lap 2. None is used.
- The gap to the pole is 0.86 s.
- L.78 is the new qualifying driver: model `optimum-l78`, short runs only.

**Where L.78 still loses a known 0.3 s: 3rd instead of 2nd at 2615 m,** on 4 of 24 laps checked, always from lap 6 on. The gate that forbids a downshift until the cornering has been under 14 m/s2 for 0.5 s leaves about 0.3 s between the left and the right there, for two changes. `gtr2-gear-replay.py` gives back the recorded gears (2nd on 20 laps, 3rd on 4) and, with the gate at 15, 2nd on all 24 with fewer downshifts above 14 m/s2 (2.5 a lap against 2.8). Next candidate, **L.80** = L.78 + `--optimum-gear-lat 15`.
- **K36 undervalues this corner** (0.018 s predicted, about 0.3 s measured), for a reason not found; its choice was right. Counting the gain to the next braking point instead of 3 s changes no decision.

**Spare grip per corner** (lowest 0.3 s mean, L.78, front axle; side force peaks near 0.6): 0.57 to 0.60 at 1250 and 2000 m, 0.64 to 0.73 at 250, 500, 3750 m, 0.73 to 0.75 at 1000 and 4000 m, 0.80 to 0.83 at 4500 m. So most corners are at the front tyres' limit and only three have something left. K32 moves 4500 m by 0.3 % a lap. **L.79** = L.80 with gain 0.3 and target 0.72.

**K39, line trials.** 86 laps on L.66's line differ by 0.06 m (median standard deviation), so old laps cannot rank a 0.25 m change. `--optimum-line-trial SEED` shifts entry, apex and exit of all ten corners by a seeded pattern, laps in mirrored pairs; four sessions give 12 pairs and should resolve about 0.01 s a shift. Queued on L.80.

## 51. Bolder learner, and a line from measured shifts (2026-12-17, from 03:17)

| Session (27 L class, 7 laps) | Laps 2 to 7 | Track limits |
|---|---|---|
| **L.79** = L.78 + `--optimum-gear-lat 15` + K32 gain 0.3, target 0.72 | 106.72, 106.51, 106.32 (impact), 106.22 (impact), **106.15**, 106.32 | 0 |
| L.81 = L.79 with gain 0.4, target 0.67 | 106.64, 106.51, 106.35, 106.33, 106.61, 106.48 | 0 |

- **L.79:** 0.24 s faster than L.78's first session (median of laps 3 to 6, section sums). 0.15 s of it is from 235 to 630 m: the 470 m corner's minimum rises from 33.1 to 34.2 m/s, where the front still had 0.75 of its grip. 2nd at 2615 m on every lap: the gate change works as replayed. No slide over 12 degrees.
- **L.81 is rejected:** the 470 m corner gains another 0.03 s, 1175 m loses 0.09 s (over the tyre) and lap 6 loses 0.3 s at 2615 m. The learner's target is bracketed: 0.78 too shy, 0.67 too bold.

**K39 line trials** (seeds 1 to 4; seed 1 on L.80, seeds 2 to 4 on L.79; 28 L setting; 10 usable pairs). Laps 106.5 to 107.1 with the shifts on. Seeds 1 and 4 left the road on lap 7 after 1175 m, both with the entry shifted to the inside and the exit to the outside there. Effect of 0.25 m to the **inside**, + = slower:

| Corner | Entry | Apex | Exit |
|---|---|---|---|
| 470 m | +0.004 | **-0.021** (t 2.5) | +0.006 |
| 660 m | +0.011 | **-0.044** (7.2) | -0.001 |
| 1175 m | +0.010 | -0.011 | -0.017 |
| 1480 m | -0.006 | +0.010 (2.2) | **-0.033** (5.9) |
| 2095 m | -0.007 | -0.006 | -0.001 |
| 2615 m | -0.049 | +0.119 | **+0.171** (3.0), noisy: standard error 0.06 |
| 3140 m | +0.012 (2.1) | **+0.039** (6.7) | -0.010 |
| 3885 m | +0.013 | **-0.019** (6.4) | +0.006 |
| 4005 m | +0.007 | -0.001 | +0.005 |
| 4525 m | -0.004 | **-0.023** (6.1) | +0.007 (2.1) |

With 30 effects and 2 to 6 degrees of freedom each, one or two of those near t 2 are expected by chance, and effects picked for being large are overestimated. Outside 2615 m the used shifts add up to about 0.2 s.

**L.82** = L.79 on the line with the ten shifts of t 2 or more, each at the size it was driven with (`gtr2-line-trial.py --write`; at most 0.27 m, edge margins at least 0.3 m). Its first session is its screen, the next four the rest of the protocol.

**L.82, first session:** 106.97, 106.80, 106.77, 106.61, 106.65, 106.60; no track limit, but 0.4 s slower than L.79. It gains 0.04 s at 1335 to 1925 m and 0.02 s at 630 to 970 m as the trials said, and loses 0.15 s at 235 to 630 m, 0.20 s at 2950 to 3640 m and 0.15 s at 3640 to 4335 m. **Reason: the file was not what the trials had driven.** The trials moved the line under the finished speed plan; from a new file the driver rebuilds the braking zones, and entry speeds (46.2 against 48.2 m/s at 400 m), the 3140 m minimum (22.8 against 24.1 planned) and the gear at 3885 m (3rd instead of 2nd) changed with it. `--optimum-line-shift` now applies chosen shifts by the same code as the trials. **L.83** = L.79 + the same ten shifts applied that way; it takes over from the third session of this queue on.

**Correction (05:50): the reason given above for L.82 is refuted.** L.83 = L.79 + the same ten shifts by `--optimum-line-shift`, so with the old braking zones, and it loses in the same three places (against L.79: +0.14 s at 235 to 630 m, +0.23 s at 2950 to 3640 m, +0.16 s at 3640 to 4335 m; the comparison is 50 L against 27 L, but every other section is within 0.04 s). The 3140 m minimum stays at 22.4 m/s (L.79: 24.1) and the car takes 3rd at 3885 m as in L.82. The rebuilt file was therefore not the cause; the shifts are.
- **What the trial design hid:** a mirrored pair measures only the part of an effect that changes sign with the shift. The trial laps were 0.3 to 0.5 s slower than L.79 on average, in both directions, so leaving the line costs time by itself; that common cost cancels in the pair and the reader did not show it. Combinations of neighbouring shifts were not tested either, and the errors came from 2 to 6 degrees of freedom. The large t values were not evidence that the chosen set is faster.
- **Decision: the shifts are rejected** (L.82, L.83). L.66's line stays. Any further trial must drive the unshifted line between shifted laps and confirm a chosen set against it before use.
- L.82 ran two sessions (second: 106.95, 106.85, 106.80, 106.63 (impact), 106.74, 106.81). The sessions planned for L.83 at 27 L first failed to start: the shifts file was looked up in the wrong folder (software fault, fixed); no driving result was lost.

**L.83 at 50 L, 10 laps:** 108.41, 107.22, 107.07, 107.01, 106.83, 106.72, 106.82, 107.18, 106.67, 106.72; mean 1:47.07, no track limits, against 1:47.77 for the race base L.60 on 2026-12-16. Not a race result yet: L.60 was not in the same queue. Next: five qualifying sessions on L.79, then L.60 and L.79 over 10 laps at 50 L in one queue.

**K40, a downshift in mid-corner (06:00).** On lap 8 of the 50 L run the car took 2nd at 462 m, at 13 to 16 m/s2, the rear at half its grip; it slid to 10 degrees and lost 0.3 s. The shift came from the general "braking" rule, which asks only whether the current sample of lateral acceleration is under 8 m/s2; the corner-ahead rule has used the 0.5 s peak since plan H for this very reason. On flying laps of tonight's 22 sessions the general rules changed gear 7 times; 4 times with a peak over 8, 3 of them over 17. The other two were on lap 7 of the line trials 1 and 4, the laps that left the road (in trial 1 0.13 s before the off was logged, in trial 4 14 s before); whether the shift caused them is not established. `--optimum-gear-calm-down` gives those rules the same peak on flying laps. On the out lap it would block about 3 shifts a session without need, so the old rule stays there.
- **L.84** = L.79 + K40, the model for the five qualifying sessions.
- **L.83 at 27 L** (the fuel of L.79): 108.14, 106.96 (impact), 106.75, 106.65, 106.55 (impact), 106.53, 106.68; no track limits. 0.34 s slower than L.79 (median of laps 3 to 6): +0.14 s at 235 to 630 m, +0.23 s at 2950 to 3640 m, +0.12 s at 3640 to 4335 m. The rejection holds at equal fuel.

## 52. Time-loss ledger and early warning (2026-12-17)

**Time behind the driver's own speed plan, s a lap (laps 3 to 6):**

| Model | Braking | Part throttle, grip spare | Part throttle, at the limit | Full throttle |
|---|---|---|---|---|
| L.78 | 0.25 | 0.39 | 0.14 | 5.25 |
| L.79 | 0.25 | 0.41 | 0.16 | 5.40 |

The plan itself rises with the learner, so these are distances to a moving target, not lap times: L.79 is the faster car. The full-throttle row is the plan asking for more acceleration than the car has; it is not recoverable by driving and only says that the plan is optimistic on the straights.

| Opportunity | Evidence tonight | Size | Status |
|---|---|---|---|
| Corner speed where the front tyres have grip left | K32 with a bolder target: L.79 against L.78's first session | 0.24 s measured | in L.79, protocol running with K40 |
| Right gear at 2615 m | 3rd instead of 2nd on 4 of 24 laps | 0.3 s on those laps | fixed by the 15 m/s2 gate (L.79: 2nd on every lap) |
| Mid-corner downshift | one slide on L.83, 0.3 s | rare | K40 |
| Consistency | best sections of one night against the best lap | about 0.2 s | open |
| Part throttle with grip spare | ledger | at most 0.4 s; L.74 opened the throttle earlier and lost 0.5 s | no working lever known |
| Braking | ledger | at most 0.25 s; later braking failed in L.33, L.56, L.61 | no working lever known |
| Racing line | whole-lap lines L.69, L.71, L.76 and measured shifts L.82, L.83 all slower | unknown | closed in both present forms |

**Early warning (sideslip and its rate).** On the clean laps of L.72, L.73, L.78, L.79 and L.82 it raised nothing, so it does tell a kerb from a slide; L.68, L.74 and L.81 had one warning each. But it comes late: 0.18 s before the slide of L.72, with the throttle already at 0.12, and on L.83 lap 8 only at 10 degrees, half a second after the downshift that started it. **Verdict: useful to classify and to find causes, as it did for K40; no gain shown as a live control input, so it stays out of the driver.**

**The seventh lap has been running out of fuel (found 06:35).** FuelSetting 26 gives 20.4 L after the first flying lap, at 3.4 L a lap; of the 12 full sessions of this night at that setting 11 ended lap 7 with 0.00 to 0.08 L and one with 0.23 L. On the last lap of L.84's first session the car accelerates at 3.4 to 4 m/s2 at full throttle out of the last corner, where the lap before had 6.6, and loses 0.56 s; its other sections equal its best lap. So the standard protocol, L.78's included, has had six usable laps a session, not seven. The running protocol keeps its fuel, for comparison with L.66 and L.78. After it, five sessions of L.84 at FuelSetting 27 (about 0.013 s a lap for the litre, from L.83 at 27 and 50 L), reported as their own result.

## 53. L.84 qualifies in 1:46.34 (2026-12-17, 06:02 to 07:20)

Standard protocol, L.84 = L.79 + K40 (27 L, five sessions of 7 laps):

| Session | Laps 2 to 7 | Best, accepted rule (seam excepted) | Best without any impact |
|---|---|---|---|
| Q1 | 106.67, 106.51, 106.34, 106.26, 106.20, 106.72 | 106.20 | 106.20 |
| Q2 | 106.78, 106.50, 106.34, 106.71, 106.38, 106.36 | 106.34 | 106.34 |
| Q3 | 106.68, 106.43, 106.28, 106.16, 106.10, 106.44 | **106.10** | 106.10 |
| Q4 | 106.61, 106.62, 106.34, 106.30, 106.53, 106.63 | 106.34 | 106.34 |
| Q5 | 106.71, 106.56, 106.47, 106.48, 106.53, 106.66 | 106.47 (seam) | 106.48 |

- **Median 1:46.34, best 1:46.10**, under both rules. L.78: 1:46.45 and 1:46.42 by the accepted rule (-0.11 s in the median), 1:46.60 without any impact (-0.26 s). 35 laps without a track limit.
- Not counted: Q2 lap 7 and Q4 lap 5 (106.36, 106.30), spikes at x -6.9, z -1.0, outside the seam rule; in Q4 counting it would have given 106.30.
- Gap to the pole: 0.75 s in the median, 0.51 s for the best lap.
- Q2 lap 5 slid to 10 degrees in the last corner (4534 to 4556 m), 0.4 s lost. Lap 7 ran out of fuel as described in section 52.
- L.84 is the new qualifying driver: model `optimum-l84`.

**K41: the last corner is raised without gain (07:30).** L.79 and the five L.84 sessions, medians by flying lap 2 to 6:

| Corner section | Time, s | Plan minimum, m/s | Correlation of the two, laps 3 to 6 |
|---|---|---|---|
| 470 m | 8.432, 8.388, 8.375, 8.364, 8.346 | 33.78 to 34.30 | -0.99 |
| 1175 m | 7.810, 7.786, 7.778, 7.767, 7.761 | 36.37 to 36.72 | -0.76 |
| 3140 m | 14.675, 14.620, 14.543, 14.457, 14.397 | 23.07 to 24.34 | -0.96 |
| 2615 m | 12.799, 12.797, 12.840, 12.867, 12.881 | 26.89 to 26.34 | -0.72 |
| **4525 m** | 12.071, 12.072, 12.047, 12.089, **12.151** | 24.97 to 25.26 | +0.22 |

At 4525 m the front keeps 0.81 to 0.84 of its grip, so the learner raises the speed every lap; the rear, with 0.95 left off the power, has only 0.49 to 0.66 under it, about the peak of side force. The car steps out by 7 to 10 degrees at 4535 m on laps 5 and 6. `SustainedGrip` says that a reading under 0.70 under power proves nothing about spare grip, but still let the raise through when the rear had been seen off the power. With `--optimum-sustained-drive` such a section is not raised; lowering after a slide is unchanged. On these laps it would have held 4525 and 2615 m (and 3885 m, where the front stops the raise anyway) and left 470, 1175 and 3140 m free on nearly all laps. **L.85** = L.84 + K41, to be driven at FuelSetting 27.

**Race fuel: L.84 against the race base, same queue (07:20 to 08:02), 50 L, 10 laps, no track limit in either:**

| Model | Laps 1 to 10 | Mean |
|---|---|---|
| L.60 | 108.98, 107.75, 107.74, 107.71, 107.63, 107.69, 107.58, 107.45, 107.43, 107.57 | 1:47.75 |
| **L.84** | 108.31, 106.87, 106.70, 106.52, 106.54, 106.47, 106.34, 106.40, 106.75, 106.66 | **1:46.76** |

-1.00 s a lap. L.60 repeats its record (1:47.77), so the day is comparable. On lap 9 L.84 slid to 12 degrees in the last corner, the fault K41 is for. L.60 was adopted on two such runs; the second for L.84 is queued, so this is a race candidate, not yet the race base.

## 54. L.85: steadier last corner, no faster lap for lap (2026-12-17, 08:03 to 09:21)

L.85 = L.84 + K41, five sessions of 7 laps at **FuelSetting 27** (28 L, one litre more than the standard protocol, so that lap 7 has fuel; about 0.94 L left at the end):

| Session | Laps 2 to 7 | Best, accepted rule (seam excepted) | Best without any impact |
|---|---|---|---|
| 1 | 106.76, 106.52, 106.33, 106.31, 106.46, 106.15 | 106.15 | 106.15 |
| 2 | 106.69, 106.52, 106.37, 106.31, 106.35, 106.05 | **106.05** | 106.05 |
| 3 | 106.64, 106.53, 106.37, 106.35, 106.19, 106.10 | 106.10 | 106.10 |
| 4 | 106.63, 106.48, 106.41, 106.31, 106.25, 106.23 | 106.23 (seam) | 106.25 |
| 5 | 106.79, 106.55, 106.34, 106.45, 106.76, 106.46 | 106.34 | 106.34 |

Median **1:46.15**, best **1:46.05**, no track limit in 35 laps. It is not a standard-protocol result, and the 0.19 s over L.84's median is not K41's:

- **Laps 2 to 6, where both had fuel, are equal:** +0.003 s a lap (25 laps each). Best of laps 1 to 6, median of five sessions, all laps counted: L.84 1:46.30, L.85 1:46.31.
- **The gain is lap 7**, mean 1:46.20 against 1:46.56, 0.33 s of it after 4335 m, where L.84 ran dry.
- **The last corner is steadier.** From 4335 m on, laps 2 to 6: 0.05 s faster in the mean, standard deviation 0.036 s against 0.108 s. Over 10 degrees of sideslip on laps 2 to 7: none in 30 laps, L.84 two in 30 (10 and 13 degrees). Two against none in 30 laps is weak evidence by itself.
- **The same time is lost from 2395 to 2950 m:** 0.056 s on laps 2 to 6. The plan speed there falls by 2 to 4 % after lap 4 or 5 in most sessions; session 5 went from 27.2 to 24.9 m/s at 2615 m and lost up to 0.45 s a lap. K41 can only hold a factor, not lower it, and L.84 had the same drop in its first session. In session 5 the rear read under 0.5 for 0.18 to 0.29 s at about 2630 m, at 0.35 to 0.45 throttle, which `SlideTimer` takes as off the power (its limit is 0.5). The cause of the drops is in section 55.

## 55. The 2575 m corner was cut for being off the line, with 6 m of track left: K42 (2026-12-17, 09:22 to 10:05)

**Race fuel, second run (50 L, 10 laps, no track limit in either):**

| Model | Laps 1 to 10 | Mean |
|---|---|---|
| L.84 | 108.33, 107.02, 106.76, 106.49, 106.43, 106.54, 106.38, 106.26, 106.61, 106.54 | **1:46.74** |
| L.85 | 108.40, 106.93, 106.66, 106.52, 106.46, 106.29, 106.32, 106.23, 106.38, 106.52 | **1:46.67** |

L.84 repeats its first run (1:46.76): 1:46.75 over 20 laps, 1.0 s under L.60. Both its impacts in this run were at the seam; the first run had one spike outside it, so that run is not ten clean laps by the rule, and this one had no L.60 beside it. The race base stays L.60 until one queue gives both.

**Why the car slows from 2395 to 2950 m.** The event logs of these two runs were kept. Each drop follows an "incident cut" of 3 % in section 2500, for a path error over 2.0 m (`--optimum-learn-err`): the laps that reached 2.0 m were cut, those that stayed under it were not. The error is at 2565 to 2580 m, towards the **inside**: the car turns in a little early and has about 6 m of track left there. As the learner raises the approach over the laps the error creeps from 1.6 to 2.0 m, the corner is cut, and it starts again.

In the logs of the whole night (30 sessions with an error over 2 m) 57 section-laps passed the threshold. Six had under 1 m of track left and two more, slides in the last corner, 1.6 and 1.8 m. The others had 2.8 m or more, nearly all at 2575 m. Every full session was cut there at least once.

**K42, `--optimum-learn-err-room 2.0`:** a path error counts as an incident only where less than 2 m of track are left on that side. It only removes cuts; slides, real runs wide and the track-limit rule are as before. This is the mission's point that exact line tracking is no objective in itself. The sustained-grip learner does not run away with the freed corner: its front reads 0.71 to 0.75 against a target of 0.72, and K41 blocks raises there because the rear is at its limit under power.

**L.86** = L.85 + K42. Expected gain: about 0.05 s a lap, up to 0.4 s on the laps after repeated cuts. Queued: the standard protocol (27 L, five sessions of 7 laps), then 10 laps at 50 L on L.60 and on L.86.

## 56. Brief of 2026-12-17, 11:45: closing the gap to the pole

Eight work items from the user: (1) finish L.86 and K42, and check the room calculation; (2) fuel that lasts the whole protocol, L.84 rebaselined on it, actual fuel recorded, evidence kept per run; (3) loop frequency: audit, measure, profile, compare 44, 60 and 100 Hz; (4) a reachable speed plan from measured acceleration, checked on held-out sessions, without lowering the ambition; (5) why grip is left unused; (6) line trials only with unshifted control laps; (7) physical state estimates and weighted learning instead of on and off classes; (8) promotion against the fastest validated baseline.

### 56.1 L.86 (K42), standard protocol, 27 L, 10:07 to 11:26

| Session | Laps 2 to 7 | Best, accepted rule | Best without any impact |
|---|---|---|---|
| 1 | 106.74, 106.53, 106.31, 106.24, 106.15, 106.52 | 106.15 | 106.15 |
| 2 | 106.62, 106.58, 106.38, 106.29, 106.22, **109.10 off** | 106.22 (seam) | 106.29 |
| 3 | 106.69, 106.56, 106.33, 106.29, 106.04, 106.43 | **106.04** | 106.04 |
| 4 | 106.83, 106.49, 106.33, 106.29, 106.17, 106.66 | 106.17 | 106.17 |
| 5 | 106.58, 106.35, 106.33, 106.22, 106.25, 106.50 | 106.22 (seam) | 106.33 |

Median **1:46.17**, best **1:46.04**, the same median on both rules; L.84 1:46.34 and 1:46.10. **One track limit** (session 2, lap 7, 2675 m); L.84 had none. Not promoted.

**The departure.** The minimum speed at 2615 m was as on the lap before (26.0 m/s). At 2617 m the inside rear wheel was in the air and the throttle went from 0.40 to 0.93 in about 0.2 s; the outside rear, at 14.5 m/s2, fell from 0.82 to 0.43 of its grip and the tail went to 10 degrees. So the cause is power on an unloaded rear axle, which happened here before K42 (L.46, L.68, the line trials). Whether K42 makes it more likely is open: one in 35 laps against none in 70 of L.84 and L.85 does not decide it.

**K42's room, checked on 1,907 section-laps with a path error over 1.2 m (6 real departures):**

| Rule | Departures caught | False alarms |
|---|---|---|
| Error over 2 m (old) | 6 | 67 (63 at 2500 to 2750 m) |
| **K42: over 2 m and under 2 m of room** | 6 | **3** |
| Footprint, heading and drift 0.5 s ahead: all four wheels over the line | 6 | 473 |

The prediction sees real departures 0.2 to 0.4 s ahead, but the car drives over kerbs on purpose, so it cannot tell them apart. K42 only feeds the learner after the lap, where the simple rule is better. Slides and track limits are detected separately, unchanged.

### 56.2 Evidence and fuel

(From the session of 12:08 on; the runs before it, L.86's included, have no such record.) `runs/run_<id>.json` and `runs/events_<id>.log` now keep every run's options, code version, events, laps and fuel (start, each lap, end). **FuelSetting 27** (28 L) is the qualifying fuel from here on: all five L.85 sessions ended with 0.94 to 0.95 L and drove lap 7 at full power. Queued: L.84 and L.86 in turn, five sessions each.

### 56.3 Earlier rejections that were not fair

The false cuts of sections 49 and 55 also fell on rejected candidates:

| Session | Lost against L.73 | Of it where the learner had cut the plan |
|---|---|---|
| L.74, throttle earlier (`--optimum-unwind-grip 0.85`) | 0.68 s | 0.42 s at 2395 to 2950 m (plan minimum 28.7 down to 24.4 m/s) |
| L.75, 100 Hz | 0.73 s | 0.59 s at 2395 to 2950 m and 3640 to 4335 m |

Elsewhere both are within about 0.1 s a section of L.73. Both are to be driven again with K38 and K42 (**L.87** = L.86 + `--optimum-unwind-grip 0.85`).

### 56.4 Loop frequency: measured so far

- Physics steps of 2.5 ms (400 Hz). The shared memory changes about 320 times a second (median 3.2 ms, 99 % under 4.4 ms) and is 1.6 ms old on average when read (`scripts/gtr2-telemetry-rate.py`).
- The control loop: median 22.9 ms, 5 to 95 % 22.0 to 23.7, 99 % 29.4 ms. No loop reads the same sample twice.
- Audit: the pedal law, throttle easing, grip share, slide timers, tail swing and shift point use measured time. Three filters of the gear prediction took a fixed share per loop; they now keep their time constant. The old 10-loop incident count is off with K38.

### 56.5 A reachable speed plan

**Model:** full-throttle acceleration = (engine torque from the car's file x gear ratio x k1 - k2 v2 - k3 x lateral + k4) / (mass with fuel) - gravity x gradient (heights from the logs). Fitted on 96,716 samples of six sessions at 27, 28 and 50 L; residual 0.145 m/s2.

**Held out (four sessions):** median error 0.000 to +0.007 m/s2, at most 0.01 in any gear. The mass itself cannot be told apart from the fit; the fuel's effect is assumed from its weight and leaves no bias between 27 and 50 L.

**Power or traction:** up to about 7 m/s2 lateral the car reaches the engine's limit at all speeds from 15 to 34 m/s; above 12 m/s2 the tyres limit it (4 to 5 m/s2 at 12 to 18 m/s2 lateral under 27 m/s).

**Result on lap 6 of 13 sessions** (forward pass with those limits and 0.1 s per upshift, corner minimums and braking of the driver's plan kept):

| | s a lap |
|---|---|
| Plan to reachable plan: never available | 5.0 |
| Reachable plan to driven | 1.4 |
| of it braking | 0.23 |
| of it part throttle (580 m a lap) | 0.58 |
| of it full throttle (mostly speed already missing at the exit) | 0.58 |

The 1.4 s is an upper bound: at 2095 m the plan asks 39 m/s where both axles are at their side-force peak at 37.

**Does the optimistic plan hurt decisions?** Braking uses the car's own speed and the corner minimums ahead, the learner only corner sections, and the gear prediction is limited by its own measured pull; none of them reads the unreachable part. The plan therefore stays as it is for control, and the reachable plan is the yardstick for losses.

**Where the time is:** after the apex at 1175 to 1210, 2110 to 2150, 3880 to 3900 and 4010 to 4025 m, where the throttle stays at 0.4 to 0.65 while the front has about 0.75 and the rear 0.86 of their grip. The limit there is the driver's own remaining-grip rule (K25 with `--optimum-unwind-grip 1.0`), the rule L.74 relaxed.

### 56.6 Race, 50 L, ten flying laps, L.60 and L.86 in one queue (11:25 to 12:07)

| | Laps 1 to 10 | Mean | Track limits | Laps with an impact |
|---|---|---|---|---|
| L.60 | 109.01, 107.81, 107.70, 107.56, 107.67, 107.54, 107.60, 107.59, 107.60, 107.59 | 1:47.77 | 0 | 1 (lap 1, the known seam) |
| L.86 | 108.31, 106.90, 106.69, 106.51, 106.46, 106.26, 106.30, 106.23, 106.36, 106.43 | **1:46.65** | 0 | 3 (laps 4, 7, 8) |

1.12 s a lap faster than the race base. **Not a pass of the race rule as it stands (10 clean laps):** lap 7's impact is at the accepted seam (15.1, -8.8), but those of lap 4 (-3.2, -2.2) and lap 8 (-6.9, -1.0) are at the two places whose nature is still open. One run each; L.85 (1:46.67, section 55) is as fast, so this race shows no gain from K42. L.60 stays the race base until the impacts are settled.

### 56.7 The impact spikes at the start/finish chicane: kerb contact, not seams

Asked by the user: what are the spikes at (-3.2, -2.2) and (-6.9, -0.9)? Read from the track's own collision meshes and from every logged pass of 16 and 17 December (755 laps). Offline only.

| Place | Spikes over 55 m/s2 | Object | Vertical part |
|---|---|---|---|
| (-3.2, -2.2) | 51 | `Kerbs21` | about 50 m/s2 |
| (-6.9, -0.9) | 165 | `Kerbs21` | 30 to 41 m/s2 |
| (15.0, -8.7), accepted so far as "the seam" | 266 (the whole kerb, x 12 to 18) | `Kerbs21` | 20 to 41 m/s2 |

- **The geometry.** `Kerbs21` is a sawtooth kerb: ramps of 0.7 to 0.9 m, each ending in an upright step of up to 13 cm across the kerb. At all three places the steps lie under the middle and rear of the car at the moment of the spike (the kerb is within 0.22 to 0.28 m of the car's reference height there, the road 0.30 to 0.38 m), and no other structure is near. So the rear underbody strikes the steps. This is inferred from position and height; the game does not say which part touched.
- **Correction:** the place at (15.0, -8.7) is **not a seam in the mesh** either, as the documents have called it since plan J. It is the same kerb and the same kind of contact. The three belong together: either all count or none.
- **Cost (superseded by 56.8: it compared strikes seen with strikes missed).** At the first two places a pass with a spike is 0.23 +- 0.02 m/s slower one second later than one without, at the same entry speed. At the third the comparison is not usable (it comes out 0.9 m/s faster, so the passes differ in more than the contact). No slide or departure follows.
- **The rules.** The user's kerb rule (2026-11-19) calls a lap unclean for a wall, a car or track limits, not for a kerb. The practice rule (2026-12-16) lets floor contact on a kerb through. The lap judge still counts these spikes as impacts in qualifying and race laps, with an exception for one place only. **Decided since: section 56.8.** `telecheck.hit_kind` already tells the kinds apart (floor: kerb and 25 m/s2 or more of vertical); all 223 spikes at the first two places pass that limit, 29 of the 266 at the third do not and would read "unknown".

### 56.8 Kerb contact: the rule, and what it costs

**Decision (user, 2026-12-17):** underbody contact with a kerb does not disqualify a lap. It is not thereby "fine": it is acceptable when the lap is legal (track limits) and the contact does not cost lap time. So two separate judgements:

1. **Validity** (`telecheck.failing`): an impact classed "floor" no longer makes a lap unclean, in the driver, the lap check, the out-lap sweep and the leaderboard. Walls, cars, unknown hits and track limits still do. The vertical limit for "floor" goes from 25 to 15 m/s2: all 835 logged kerb hits had 21 or more, the barrier hits 0.4 to 0.5. The stored list of impacts (10 at most) now names the failing ones first, so kerb contacts cannot crowd out a wall.
2. **Lap time** (`scripts/gtr2-kerb-cost.py`, from logs already driven).

**The old count was a lottery.** A strike lasts one or two physics steps of 2.5 ms, the log has a row every 23 ms. Measured by the speed that disappears in one row, the car strikes the chicane's kerb on **every** lap; a spike over 55 m/s2 was recorded for only 11 to 21 % of the losses at the first kerb and about 40 % at the second. Corrects 56.7: its 0.23 m/s compared laps where the strike was seen with laps where it was missed, and is not the cost of a strike.

**Cost, 319 legal flying laps of 53 sessions of 17 December** (same session, lap number and approach speed; errors clustered by session):

| Kerb | Speed taken, median | Harder contact by 0.5 m/s, as driven | The contact alone (same speed and line on arrival) |
|---|---|---|---|
| 2600 to 2616 m | 0.41 m/s | -0.024 +- 0.020 s | 0.000 +- 0.013 s |
| 3102 to 3140 m (start/finish chicane) | 2.07 m/s | +0.016 +- 0.006 s | +0.008 +- 0.004 s |

Control: 0.3 % of rows braking on plain road show such a loss.

- **At the chicane, harder contact goes with slightly slower laps**, never with faster ones. The contact alone is at the edge of what the data can show. Extended to all of the 2.07 m/s it would be about 0.03 s a lap (an extrapolation: no pass is free of contact). The car is braking there, so part of the speed would have gone anyway.
- **At 2600 m no effect is shown** either way.
- **Not known:** whether a line that clears the steps would be faster. Speed on arrival is worth far more (0.13 s per 1 m/s at 3100 m), so a line that gives up speed to spare the floor would lose. That is a line trial with control laps (item 6), judged by this measure; no driver change from this.

**Results under the rule.** L.86's race run (56.6) is ten clean laps, mean 1:46.65, 1.12 s under L.60 in the same queue: **it passes the race rule**, as one run. Qualifying: L.86's one track limit stays a track limit; its median is 1:46.17 as before.

### 56.9 L.84 and L.86 on enough fuel, in turn (12:08 to 14:45): L.86 is the qualifying driver

FuelSetting 27: 27.99 L at the start, 0.74 to 0.81 L at the end of every session; tyres 77 to 78 C at the end.

| | Session bests | Median | Best | Mean of laps 5 to 7 | Track limits |
|---|---|---|---|---|---|
| L.84 | 106.24, 106.08, 106.22, 106.18, 106.19 | 1:46.19 | 1:46.08 | 1:46.26 | 0 in 35 laps |
| **L.86** | 106.02, 106.08, 106.19, 105.97, 106.06 | **1:46.06** | **1:45.97** | 1:46.17 | 0 in 35 laps |

- **L.86 is 0.13 s faster by the median** (0.12 by the mean of the bests; one-sided permutation test p = 0.03) and no slower in any of the five pairs. First lap under 1:46.
- **Where:** on lap 7 0.05 +- 0.02 s of it at 2395 to 2950 m, the stretch whose plan the old path-error rule kept cutting, and 0.02 +- 0.01 s at 2950 to 3640 m; elsewhere nothing over 0.01 s. That is what K42 was built for.
- **Enough fuel alone gave L.84 0.15 s** (median 1:46.34 to 1:46.19). Results at FuelSetting 26 are not to be compared with these.
- **Reliability:** L.86 has one track limit in 70 qualifying laps (56.1, power on an unloaded rear axle), L.84 none. K42 is not shown to be the cause, nor cleared.
- **Adopted for qualifying** as model `optimum-l86`; candidates are compared with it on 28 L. To the pole: 0.47 s from the median, 0.38 s from the best lap.

## 57. Loop rate, and what limits the throttle at corner exits (2026-12-17 afternoon)

### 57.1 Loop rate: 44 Hz stays

L.86, 28 L, 7 laps a session, two sessions each in turn; no track limits. Times are laps 2 to 7.

| Rate | Session means | Session bests | Period median / 99 % / longest | Steering travel a lap |
|---|---|---|---|---|
| 44 Hz | 1:46.30, 1:46.39 | 1:46.08, 1:46.17 | 23.0 / 29 to 30 / 38 ms | 10.3 to 10.4 |
| 60 Hz | 1:46.37, 1:46.45 | 1:46.05, 1:46.25 | 16.7 / 17.5 / 18 ms | 9.6 to 9.9 |
| 100 Hz | 1:46.48, 1:46.46 | 1:46.22, 1:46.18 | 10.0 / 10.8 / 37 ms | 9.4 to 9.5 |

Higher rates are steadier in time and steer 4 to 9 % less; throttle and brake travel do not change. None is faster: 60 Hz is level within the spread,
100 Hz about 0.1 s slower. Telemetry is fresh at every rate (the same sample twice in under 0.1 % of loops). **Inference, not tested:** the driver's filters
and gains were tuned at 44 Hz. The work per loop (2.0 to 2.2 ms) limits none of them.

### 57.2 Why earlier throttle alone fails (L.87, L.91)

- **L.87** (K25 with the top at 0.85, one 28 L session): +0.21 s a lap over laps 2 to 7, best 1:46.08. At 2140 m it is 1.0 m/s faster than L.86, then
  over 1 m off the path, the throttle is eased, and it is 1.1 m/s slower at 2170 m.
- **Tyre forces (66 laps):** peak side force over load is about 1.60 front, 1.55 rear. At most exits the rear axle could carry two to three times the
  drive used; the front axle is what is full. K25 uses the worse axle's grip share, so front grip limits rear drive without knowing the forces.
- **K43** (`--optimum-traction`): the throttle both axles can carry now, from the wheels' loads and side forces. **K44** (`--optimum-light-wheel`): with
  a driven wheel off the ground the throttle only rises slowly. **K45** (`--optimum-wide-room`): the easing for running wide judged by the room left.
- **L.91** = L.86 + K43 + K44 + K45, one session: best 1:45.96, five of six flying laps 0.10 to 0.21 s slower than L.86's mean, one lap with a slide at 3990 m
  (+2.3 s, cause not found). It gains 0.13 to 0.19 s at the last corner on laps 3 to 7 (11 m of room) and loses up to 0.30 s at 1925 to 2395 m, where the
  faster car has no room left. What the tyres carry now is not enough to know; the car must also fit a second later.

### 57.3 K46: will the car still fit (`--optimum-room-power M`)

Over the next second: offset now, its drift, and the side acceleration the front axle cannot give at the speed reached, against the room to the edge; the
hardest acceleration that stays inside limits K43. L.86's law stays the floor. A simpler form of the prediction, checked on logged laps: correlation with the
real change of offset 0.84 at 0.5 s and 0.72 at 0.8 s, no bias. Replay at 2130 m: 6.8 m/s2 allowed in L.86's state, 1.3 in L.91's; the last corner free.
**L.92** = L.86 + K43 + K44 + K46 (without K45): queued in turn with L.86.

**L.92 result (two 28 L sessions, in turn with one L.86):** laps 2 to 7 mean 1:46.54 and 1:46.55, against 1:46.35 for L.86, which ran in between; bests 1:46.07 and
1:46.21. No track limits. Over 12 laps against 42 of L.86 it is 0.18 s slower at 1925 to 2395 m and 0.12 s faster at the last corner. It still runs wide at
2140 m. **Why K46 did not prevent it:** at 2115 m it allowed 6 to 7 m/s2, more than full throttle gives in third gear, so it limited nothing until the car was
already off the path. Replayed with the front grip measured at these loads (1.45 instead of 1.54) it allows 4.5 m/s2 at 2115 m, still about what was driven.
The path's curvature falls through the exit, so the side force it needs falls too; what makes the car run wide is not on the path. **Open:** predict from the
car's own heading and yaw rate, not from the path, before trying K46 again.

### 57.4 Race base: L.86 replaces L.60; practice before qualifying

**Race (50 L, 10 laps, in turn):** L.86 1:46.65 mean (best 1:46.21), L.60 1:47.77 (best 1:47.55), no track limits, the same gap as the first run. Two
independent runs pass the 0.1 s rule: **L.86 is the race base.**

**Practice then qualifying (one event):** practice at 50 L, 10 laps, best 1:46.15; then three sessions at 18 L: bests 1:45.97, 1:45.93, 1:45.93 (median
1:45.93), no track limits in 22 laps. The out laps were about 1 s faster than usual (1:47.06 against 1:48.1 to 1:48.3). Not yet evidence that practice helps:
18 L is 10 L lighter than the 28 L protocol. **Control (same 18 L, same driver, no practice):** session laps 1:48.03, 1:46.59, 1:46.42, 1:46.22 / 1:48.05, 1:46.70, 1:46.50, 1:46.25 / 1:48.08,
1:46.58, 1:46.50, 1:46.46; bests 1:46.22, 1:46.25, 1:46.46, median **1:46.25**, no track limits. **Practice gains 0.32 s on the median** and about 0.5 s on
every flying lap 2 (1:46.02 to 1:46.10 against 1:46.58 to 1:46.70), on new tyres each session (wear 0.998 after the out lap). **Inference:** the speed
factors practice learned (1.004 to 1.120 per 250 m section, carried into qualifying) do what the control has to learn lap by lap; a still-running game
(track state) is not excluded. **Repeat (second event):** practice best 1:46.23; qualifying 1:47.20, 1:45.99, 1:45.96, 1:45.89 / 1:47.20, 1:46.05, 1:45.94, 1:45.95 / 1:47.13, 1:45.94,
1:45.92, 1:45.98; bests 1:45.89, 1:45.94, 1:45.92, median **1:45.92**, no track limits. Reproduced: **qualifying is run after a practice in the same event
from now on** (`gtr2-explore.py --event 4 --event-sessions 3 --event-fuel 17`); the pole 1:45.593 is 0.33 s away.

## 58. Evening brief (2026-12-17): one throttle constraint system, L.92's lessons, K43 to K46 singly, practice to qualifying

Brief: coordinate the throttle limits (requested acceleration, each limit's allowance, the limiter, physical need, downstream cost); learn why L.92 failed,
with predicted trajectories checked at 0.2, 0.5 and 1.0 s; test K43 to K46 singly and combined; practice to qualifying as a workflow; faster controller and
process; time-loss ledger on L.86; adaptive driving throughout. Saved in `docs/current-mission.md`.

### 58.1 Logging what each throttle stage allows

The full log has six new columns: `thr_law` (the pedal law's request), `thr_unwind` (the K9 family's cap), `thr_traction` (K43's allowance, 0 when
off), `thr_grade` (after the slip governor and the front grade), `thr_ease` (after the easing for running wide), `thr_final` (after tail swing, wide
lift, K44 and the rear brake easing; before the overlap and heel-and-toe).

### 58.2 Why L.92 failed: offset to the path predicted against the real one

On 7 L.86 sessions and one L.92 session, laps 2 to 7, on the throttle in turns (1,335 points):

| Horizon | P: offset + drift (K46) | Y: speed, acceleration and yaw rate held | C: yaw rate following the path's curvature |
|---|---|---|---|
| 0.2 s | rms 0.10 m, correlation 0.89 | 0.05 m, 0.98 | 0.04 m, 0.98 |
| 0.5 s | 0.37 m, 0.74 | 0.38 m, 0.81 | 0.30 m, 0.92 |
| 1.0 s | 0.95 m, 0.52 | 2.30 m, 0.17 | 1.57 m, 0.70 |

At 2100 to 2200 m the same. **Finding:** open-loop predictions hold for half a second and fail at one; the error at 1 s is as large as the running wide
(about 1 to 1.4 m). At 2115 to 2120 m the throttle is decided 0.6 to 1.0 s before the car runs wide at 2140 to 2160 m. K46 looked 1 s ahead with a
model that cannot see that far, and added a grip figure that was too generous (57.4). **Of the brief's five causes:** inaccurate prediction (yes, at 1 s),
steering assumption (yes: none of the models steers), late intervention (yes, a consequence), overconfident grip (yes, 1.54 against 1.45 to 1.50
measured), throttle-only recovery (not tested). **What would be fundamentally better:** a prediction with the tracker's steering in the loop and the
front axle's measured capacity, checked to 1 s against these numbers before it drives.

### 58.3 Where the practice gain comes from

Qualifying at 18 L after practice (6 sessions, 18 laps) against the same without practice (3 sessions, 9 laps), laps 2 to 4: **0.48 s a lap faster**,
of it 0.28 s at 2950 to 3640 m, 0.10 s at 1335 to 1925 m, 0.08 s at 235 to 630 m; little elsewhere. The plan's mean speed over the lap:

| | Lap 1 | Lap 2 | Lap 3 | Lap 4 |
|---|---|---|---|---|
| Without practice | 49.09 m/s | 50.80 | 50.87 | 50.95 |
| After practice | 51.18 to 51.22 | 51.18 to 51.23 | the same | the same |

**Finding:** the gain is the learned speed factors (per 250 m section, 1.003 to 1.120; largest at 1500 to 1750 m and 3000 to 3250 m, where the gain is),
carried from practice: persistent track and car knowledge, not tyre state (new tyres each session, the same 18 L in both). Without practice the driver
learns too slowly to reach the practice level in four laps: after three laps it still plans 0.27 m/s slower on average. Learned at 50 L, the factors
transfer to 18 L without a track limit. **Next questions:** how quickly the factors can be learned (fewer laps, the user's aim of learning in a few laps),
and whether factors learned at one fuel or tyre state hurt another (adaptation when conditions change).

### 58.4 K43 and K44 singly; the throttle ledger of L.86

28 L, 7 laps, in turn (2026-12-17 21:55 to 23:29), laps 2 to 7, no track limits:

| | Session means | Bests |
|---|---|---|
| L.86 | 1:46.38, 1:46.35, 1:46.43 | 1:46.18, 1:46.07, 1:46.20 |
| K43 alone (traction 0.96) | 1:46.49 | 1:46.07 |
| K44 alone (light wheel) | 1:46.54, 1:46.69 | 1:46.34, 1:46.37 |

Throttle-seconds a lap that each stage takes from the pedal law's request (off the brake; `thr_*` columns):

| | K9 unwind cap | Governor and front grade | Easing (wide, grip) | Swing, wide lift, K44 |
|---|---|---|---|---|
| L.86 (3 sessions) | 2.86 to 2.89 (2000 m 0.80, 1250 m 0.60, 3750 m 0.46, 1000 m 0.42, 4000 m 0.37) | 0.00 | 1.10 to 1.27 | 0.00 |
| K43 | 1.68 (2000 m 0.33) | 0.00 | 2.16 (2000 m 0.66) | 0.00 |
| K44 | 2.96 to 2.99 | 0.00 | 0.89 to 0.98 | 0.40 to 0.43 (2500, 4500, 250 m) |

**Findings.** (1) The slip governor and the front grade never bind off the brake in these laps: they are redundant now. (2) The limits conflict: K43
frees 1.2 throttle-seconds from the unwind cap and the easing takes 1.0 back, at the same places (2000 m: 0.80 becomes 0.33 + 0.66), so the car is
faster into the exit, runs wide, and is slower after it. The net is 0.1 s a lap slower. (3) K44 binds where the rear axle is light (2500, 4500,
250 m) and costs about 0.2 s a lap; it holds the throttle back after the wheel has landed. **Rejected: K44 as built; K43 alone.** (4) The question is
not which limit, but how much throttle the exit can take without needing the easing afterwards: one decision with a model good to the moment of the
running wide (58.2), instead of an allowance followed by a correction.

### 58.5 Twenty practice laps: void, the fuel ran out

Practice planned at 20 laps on the event's 50 L: laps 1:48.37, 1:46.93, 1:46.73, 1:46.54, 1:46.45, 1:46.60, 1:46.41, 1:46.18, 1:46.23, 1:46.37, 1:46.61,
1:46.77, 1:46.76, then a spin at 3864 m on lap 14 with 2.4 L left and the engine stalled; qualifying did not run. **Not a driving-model result:** 50 L
lasts about 13 laps (memory rule: more laps by sessions, not fuel); my set-up error. Also seen: from lap 10 the laps slow by 0.4 s with rear wear at
0.96 (front 0.98), so factors learned late in a long practice meet worn tyres. **To do:** practice as several sessions with fuel and tyres renewed,
carrying the memory between them, before a longer practice is tested again.

## 59. Brief of 2026-12-18: one acceleration decision, closed-loop prediction, faster learning, fuel budget

Brief (saved in `docs/current-mission.md`): a coordinated acceleration decision as a reference governor before the pedal law, keeping every protection;
closed-loop trajectory prediction with the steering controller, validated offline (recorded inputs) and in new runs (counterfactual), worst case near the
edge; unloaded-wheel recovery from renewed load, wheel-speed sync and rear traction; faster, confidence-weighted learning; a fuel budget before every
session; profiling with behaviour-preserving and behaviour-changing changes kept apart; the ledger on the practice-to-qualifying baseline.

### 59.1 Fuel budget (done)

`scripts/gtr2_driving/fuelbudget.py`: 3.3 L besides the laps and 3.42 L a lap, from the run records of 2026-12-17 (50 L, 10 laps, 12.5 L left;
28 L, 7 laps, 0.8 L; 18 L, 4 laps, 1.0 L), 0.5 L reserve. `gtr2-explore.py` reads FuelSetting from the car's .hdc and refuses a session or event the fuel
cannot finish (the 20-lap practice: 13 laps at most on 50 L, 72 L needed); the driver ends a session at the line when the tank holds less than one lap
plus the reserve (`--no-fuel-guard` turns it off). The protocols fit: 10 laps on 50 L, 7 on 28 L, 4 on 18 L.

### 59.3 Performance budget, and K47 (extra exit power by the room predicted 0.5 s ahead)

**Budget.** 18 qualifying laps after practice (2026-12-17): each corner sequence varies by 0.01 to 0.03 s; the sum of the best sequences is 1:45.79,
of the second best 1:45.82. L.86's own spread cannot reach 1:45.593. Against L.86's 72 laps at 28 L, variants already showed per sequence: the last
corner (4335 to 4850 m) -0.12 to -0.145 s (K43 with K44: L.91, L.92), 630 to 970 m -0.04 to -0.05 s (every K43 variant); and lost 0.13 to 0.16 s at
1925 to 2395 m (running wide at 2140 m) and 0.10 to 0.13 s at 2950 to 3640 m (variants with K44).

**K47** (`--optimum-traction-room 0.8`): K43's extra power scaled by the room left between the offset predicted 0.5 s ahead (offset plus outward
drift: rms 0.32 m, 99th percentile 0.83 m on 98 laps) and the narrowest room over that half second. Replayed: it cuts at 1220 and 2130 m, not at 670 m
or the last corner. **Driven** (28 L, 7 laps, two sessions each, in turn, no track limits): L.86 1:46.33, 1:46.34; K47 1:46.63, 1:46.45 (best lap
**1:45.87**, the fastest at 28 L); K47 with K44 1:46.48, 1:46.71. K47 against L.86 by sequence: 630 m -0.04 s, but 1925 m +0.14 (lap 2 +0.38, lap 7
+0.00), 2395 m +0.08, 3640 m +0.05. **Why:** the first K47 session had an incident at 2000 m on lap 1 that cut that section's factor; and with the extra
power the learner raises fewer sections (1000 m 1.01 against 1.03 to 1.04, 4000 m 1.02 against 1.04 to 1.05): K41 counts a rear axle at its limit
under power as no evidence of spare grip. The extra exit power is paid for with lower learned corner speeds. **Not adopted.** Open: power and corner
speed share the rear tyre, so one decision must weigh them (where a faster exit is worth a slower corner), not two learners.

### 59.4 Higher learning ceiling (`--optimum-learn-high 1.20 --optimum-learn-step 0.03`), driven

Events in turn (practice 10 laps at 50 L, then three qualifying sessions at 18 L, laps 2 to 4, nine laps each), no track limits. Without the ceiling
change sections 1500 and 3000 m stop at the 1.12 cap; with it they settle by themselves at 1.16 to 1.19 (limited by grip, not by the cap). Qualifying
medians: higher ceiling 1:45.97 and 1:45.96 (best lap **1:45.74**, the fastest so far, 0.15 s off the pole 1:45.593); default 1:46.05 between them,
1:46.01 earlier tonight, 1:45.92/1:45.93 on 2026-12-17. Gain about 0.05 s on the median, inside the spread between default events; the best laps move
more than the median. Kept as an option, not yet the default: one more matched pair decides.

### 59.5 Learning ceiling and step separated (matched, six events in turn, 2026-12-18 09:47 to 14:24)

Qualifying medians (laps 2 to 4 of three 18 L sessions after a 10-lap practice): **ceiling 1.20 alone** (`--optimum-learn-high 1.20`) 1:45.93, best
1:45.83 (its first event stopped after practice: a track-limit lap at the end of practice voids the event); **default** 1:46.00, 1:46.01; **ceiling with
step 0.03** 1:46.02, 1:46.11 (one 1:48.25 lap with a slide). All four ceiling-with-step events today: 1:45.97, 1:45.96, 1:46.02, 1:46.11 (mean 1:46.02),
against default 1:46.05, 1:46.00, 1:46.01: **the larger step gains nothing**; with step 0.015 the sections still reach 1.17 to 1.19 within the 10-lap
practice. The ceiling alone is 0.07 s ahead on one event: inside the spread, so a second ceiling-alone pair decides. K47 analysis for item 1 of the
brief: at 2110 m K47 opens 0.6 to 0.7 of throttle where L.86 holds 0.3; by 2150 m the car is 1.4 to 1.6 m wide, both rear wheels unload and the throttle
falls to 0.0 to 0.5 (exit 58.6 against 60.1 m/s); on the lap it held 0.36 it was 0.1 s faster than L.86. The loss is power that must be taken back, not
the learned speeds. Offline: a linear predictor with throttle, steering rate and curvature ahead does not improve the 0.5 s prediction near the edge
(rms 0.38 m either way); measured front grip (1.42) instead of 1.60 lowers K43's allowance by about 0.45 everywhere (a blanket cut, not used).

### 59.6 Grant-then-lift on exits (brief 2026-12-18 afternoon, item 1)

Counted on laps 2 to 7 of two sessions each of L.86, K47 and K47 with K44: throttle at 0.5 or more, then down by 0.35 or more within 1 s without the
brake. Where every model lifts (500, 600, 1350, 3650, 3950, 4350 m) it is gear changes. **Lifts only the K47 variants make:** 2100 m (12 of 12 laps;
speed 150 m later 47.3 against 49.0 m/s), 2200 m (13 of 24; 55.7 against 57.1), 700 m (7; 57.7 against 58.3), 1150 to 1200 m (29; about -0.3 m/s),
4000 m (19; no speed lost). The 2100 m case in detail: K43's allowance flickers between 0.17 and 1.0 within 0.1 s while the car is still turning;
one high reading at 2114 m opens the K9 cap to 1.0, full throttle 2117 to 2127 m, the car runs 1.4 to 1.6 m wide, and from 2138 m the allowance
falls to 0 for 0.3 s as the rear unloads; the throttle follows to 0. On lap 7 the same opening came 0.2 s later and the lift was shallow (0.56 to 0.83):
0.1 s gained. **Tried offline:** holding the allowance to its minimum over the last 0.15 or 0.3 s cuts it by 16 to 40 percent at every exit alike,
not selectively at 2100 m: a blanket cut, not driven. What separates the good from the bad grant is what happens 0.6 to 1 s later (running wide over
the unloading point), so the decision needs a rollout of the candidate throttle policies, not a filter on the allowance.

### 59.7 Ceiling 1.20 alone: the matched result

Second pair, in turn (14:25 to 17:50), qualifying laps 2 to 4: ceiling alone 1:45.93, 1:45.93; default 1:46.02, 1:46.02; no track limits. With
section 59.5: **ceiling alone 27 laps, three events, mean 1:45.93, median 1:45.93, best 1:45.82; default 36 laps, four events, mean 1:46.01, median
1:46.01, best 1:45.87.** Every ceiling event beat every default event, by 0.08 s on the mean: consistent, but under the user's 0.1 s rule for
"faster", so it is not adopted as the base. Sections 1500 and 3000 m settle at 1.17 and 1.11 to 1.12 with it, by grip, not by the cap; downward
adaptation is unchanged (the low limit and the step are the same). Kept as `--optimum-learn-high 1.20` for qualifying candidates.

### 59.8 Why K43's allowance flickers (brief 2026-12-18 evening, item 1)

Replayed sample by sample at 2085 to 2145 m (K47, lap 3; telemetry every 23 ms, at most 30 ms: no gaps, no sampling artifact). **Physical part:** the
wheel loads oscillate with a period of about 0.1 s (outer rear 3,000 to 9,200 N and back within four samples), and the rear ride heights move with them
(0.041 to 0.126 m): the car pitches and heaves over the surface, and the inner front wheel is off the ground for several samples (load 0). These are
real load changes, but each lasts less than the time any pedal change takes to act. **Amplifying part (the formula):** the front axle's limit is the
drive force now plus the front's spare grip divided by SHIFT (0.119): the spare, a difference of two large forces (load minus side force over the
friction coefficient), hovers between 0 and 1,200 N through this exit, so a 500 N swing of one wheel moves the allowance by about 4,200 N, half the
full throttle. The cap then falls at once and rises at 6 per second: one long-enough peak (2112 to 2127 m) opens it fully. **Genuine trend:** from
2128 to 2142 m the front's spare stays under 500 N and the rear loads fall from about 10,000 to 5,000 N: the front axle is at its limit through the
exit, and the extra drive takes load off it, so the car runs wide. **Inference:** the quantity that predicts a lift is not the allowance at an instant
but the front axle's spare grip over a suspension cycle and its trend while the turn tightens or opens; the allowance's 0.1 s swings are the car's
heave seen through an 8-fold gain, not a change of usable traction.

**Checked (223 grants, the K9 cap jumping from under 0.6 to 0.9 or more with K43 on, four K47 sessions, laps 2 to 7):** the front's spare grip
averaged over 0.12 s does not separate grants followed by a lift within 1 s (spare under 500 N: 30 of 55 lift; 500 N or more: 83 of 168), nor does its
trend over 0.3 s (falling: 50 of 114; rising: 63 of 109). **The inference above is rejected as a predictor.** Where the grant is made separates them:
2100 m 23 of 25 lift, 3850 m 22 of 25, 1150 m 17 of 24, against 500 m 0 of 24 and 650 m 4 of 24. What follows the grant at those places (the rear
unloading at 2138 m, the front at its limit) is a property of the track ahead, which the car's state at the grant does not show. Next: whether the
load relief ahead (crests, kerbs, camber) is visible in practice telemetry and repeatable from lap to lap, as track knowledge learned in the event.

**Load relief (crests), measured:** the sum of the wheel loads over weight plus a fitted downforce term, per 25 m, laps 2 to 7 of four sessions:
the lightest places repeat to within 0.00 to 0.03 from lap to lap (2250 m 0.81, 1825 m 0.81, 2725 m 0.82, 1650 m 0.87, 3300 m 0.88). After the 2100 m
grant the car crosses one: 2150 m 0.95, 2175 m 0.90, 2225 m 0.87, 2250 m 0.81. After 1150 m (0.98 to 1.04) and 3850 m (0.96 to 1.07) there is none.
**So a crest explains the 2100 m lifts in part and the 1150 m and 3850 m lifts not at all;** crests are repeatable enough to be learned in practice,
but they are not the general cause of forced lifts.
(Added 2026-12-24, 30 full logs of December 19 to 24: the same places again, and the dips, per 25 m: 1700 m 1.27, 2425 m 1.17, 2600 m 1.17 in practice and 1.25 with
the speeds of `optimum-q2`. Over 0.1 s the extremes are 1.8 at 2600 m and 0.66 at 2250 m. The heights in the track file predict the load per 25 m from v² times the vertical curvature with a correlation of 0.82, rms error 0.034.)

### 59.9 New pass rule; the 1.20 ceiling becomes the qualifying base (user, 2026-12-18)

Real qualifying is decided by hundredths (F1 0.002 s, Formula E 0.001 s, Indy 500 0.003 s pole margins); a fixed 0.1 s gate rejects real gains at this
level. Measured on 63 qualifying laps: 0.065 s scatter per lap in both variants, event medians of one variant agree to about 0.01 s, the standard error of
a 27 against 36 lap comparison 0.017 s. **New rule** (`docs/current-mission.md`): gain at least 0.03 s and at least 3 standard errors, every candidate
event under the control's mean, sequential 2 + 2 events. Under it the ceiling (0.079 s, 4.8 standard errors) passes: **qualifying base = L.86 +
`--optimum-learn-high 1.20`**.

### 59.10 A what-if model for exits, and K48 (`--optimum-traction-sup M`)

**Model:** a point mass on the path steered by a path-tracking law (natural frequency 2.5 rad/s, damping 0.8, 0.11 s preview), the front axle's
side force limited to 1.55 times its load, loads fitted on 3 sessions (front 5,007 + 1.055 u^2 - 117 a N, rear 7,140 + 1.493 u^2 + 95 a N), the rear
friction circle limiting the drive, full-throttle drive force by speed (8,900 N at 27 m/s to 5,620 N at 65 m/s). **Replaying the logged pedals**
from each lap's state: at 2080 to 2320 m offsets within 0.19 to 0.30 m rms over 5.5 s on four held-out sessions (open-loop prediction: 0.89 m at 1 s),
time ranking of six laps 1.00 correlated, exit speed within 0.4 m/s; 600 to 800 m 0.17 to 0.27 m. **Not valid** in braking zones and slow corners
(1130, 3830, 4450 m: 0.7 to 3.7 m) until braking and trail braking are modelled. (Added 2026-12-24: part of it may be the loads. Fitted again on
20 logs, the terms in a are -163 and +130 N, not -117 and +95: at full braking the front carries about 600 N more than this model says, the rear 500 N less; checked on 12 other logs.
`harness.py` and `rollout.py` still use the old terms.) Crest loads (section 59.8) change nothing at 2100 m.
**Policies at 2110 m** (from L.86's lap 3 state): logged 5.26 s, full now 5.02 s (but 1.7 m past the room), delay 0.4 s then full 5.11 s and 0.29 m past.
**Decision test:** a supervisor allowing the highest level whose 1.5 s rollout keeps 0.5 m inside the room caps K47's lap 3 at 0.5 to 0.75 at 2095 to
2112 m and allows full on lap 7 from 2104 m, the direction reality rewarded, though not a sharp separation. **K48** puts it in the driver: K43's
extra power is capped at that level, re-evaluated every 0.1 s, all four levels rolled out together (about 11 ms per evaluation, 1 ms a loop on
average; the loop has 22.7 ms). Queued: L.86 against L.86 + K43 + K48 (0.5 m), 28 L, two sessions each, in turn.

### 59.11 Race check of the 1.20 ceiling (50 L, 10 laps, in turn, 18:00 to 19:24)

L.86 laps 2 to 10: 1:46.39, 1:46.47 (no track limits). With `--optimum-learn-high 1.20`: 1:46.47 over laps 2 to 9 of the first session, then a spin on
lap 10 at 2716 m (30 degrees sideways at 22 m/s in second gear, one track-limit lap, 1:56.96); the second session 1:46.48, clean. Pace the same within
the error; the spin is in a section the ceiling did not raise (2500 to 2750 m, factor 1.01), so not shown to be the ceiling's, but it is a failure the
guardrail counts. **The 1.20 ceiling stays the qualifying base only; L.86 stays the race base.** The 2716 m spin goes to the unloaded-rear work
(the K44 lifts are at 2600 m).

**The 2716 m spin, sample by sample** (`full_20261218_182120.csv`, laps 9 and 10, 2600 to 2725 m): on both laps the inner rear wheel goes light at
2616 to 2622 m (load 0 to 214 N, the kerb). On lap 9 the throttle falls from 0.57 to 0.19 at once and returns at 2628 m with the wheel back: clean.
On lap 10 it rises to 0.93 while the wheel is still in the air; when it lands the rear grip is 0.4 and 0.2, the tail swings, and the counter-steer
grows (+0.33, -0.44, +0.38, -0.52) until the car is 30 degrees sideways. **A concrete unloaded-wheel case:** power applied during the unloading,
then a growing oscillation, not a lack of grip in the section. The light-wheel brake on the throttle (K44) is off in L.86.
Throttle stages at 2610 to 2630 m: on lap 9 the last stage (tail swing, wide lift, rear brake easing) cut the throttle to 0 at 2616 m while the wheel
was in the air; on lap 10 the wheel still had 1,342 N at 2616 m, so nothing cut until 2620 m, after the landing, while the pedal law asked 0.96.
**Candidate (K49, not built):** never raise the throttle while a rear wheel is unloaded (hold, rather than K44's cut, which cost 0.4 throttle-s a
lap). One spin in 20 race laps, none in qualifying: queued behind K48.

**K48 driven (0.5 m, 28 L, in turn with L.86, 19:25 to 20:27, no track limits):** L.86 1:46.36, 1:46.40; K48 1:46.37, 1:46.44; bests 1:46.02,
1:46.09 against 1:45.98, 1:45.91. By sequence (12 laps each): 630 m -0.037 s, 2950 m -0.035, 3640 m -0.034, but 1925 m +0.076 and 2395 m +0.052:
the 2110 m grant is smaller (0.52 against K47's 0.6 to 0.7) and still taken back at 2140 m (0.23). Total +0.023 s: **not adopted** (new rule).
Offline at 1.0 m the supervisor gives nearly nothing extra at 2090 to 2200 m and still allows it at 3120 to 3260 m: queued as K48b.
**K48b (1.0 m), 20:30 to 21:32:** L.86 1:46.33, 1:46.32; K48b 1:46.33, 1:46.35; no track limits. By sequence: 1925 m -0.005, 2395 m +0.015, 630 m
-0.015, 2950 and 3640 m +0.00: the loss at 2110 m is gone and so are the gains. Total +0.018 s, **not adopted.** **Closing the exit-power family
(K43 to K48):** every variant so far either keeps the gains and loses at 2110 m, or loses both. The what-if model cannot separate them sharply enough
(section 59.10), and the remaining gain these variants showed is about 0.1 s a lap at best. Moving to the learning and practice items.
**K49 checked offline, not built:** holding the throttle while a rear wheel carries under 300 N (800 N) holds it on 820 to 1,550 samples a session,
about 0.66 to 0.78 throttle-s a lap, mostly at 2600, 3100, 4500 and 400 m: the inner rear leaves the ground over kerbs every lap. K44 cost 0.4
throttle-s and lost time; one spin in 20 race laps does not pay for this. **Rejected.**

### 59.12 Where every open step stands (2026-12-18, 21:40)

| Step | State | Why |
|---|---|---|
| Pass rule and qualifying base | done | 59.9: 0.03 s and 3 standard errors; L.86 + `--optimum-learn-high 1.20` (qualifying mean 1:45.93, best 1:45.82) |
| Race check of the 1.20 ceiling | done | 59.11: pace equal, one spin (kerb, power while a rear wheel was in the air); L.86 stays the race base |
| Learning step | closed | 59.5: 0.03 gains nothing over 0.015 |
| Confidence-dependent ceiling | not needed now | with 1.20 no section reaches the cap (they settle at 1.11 to 1.19 by grip); a confidence rule would change nothing measurable |
| More practice (fuel and tyres renewed) | not needed now | the factors stop moving by practice lap 8 (59.4, 59.7); a second practice has nothing left to learn |
| Traction allowance flicker | explained | 59.8: real 0.1 s heave through an 8-fold gain; neither spare grip nor its trend predicts a lift |
| What-if exit model | built, partly valid | 59.10: 0.2 to 0.3 m over 5 s on medium exits, not in braking zones or slow corners |
| Exit supervisor K48, K48b | driven, not adopted | 59.10: level with L.86 at both margins; the gains and the 2110 m loss go together |
| Exit-power family K43 to K48 | closed for now | six variants, none faster; about 0.1 s a lap at stake |
| Unloaded rear K44, K49 | closed | K44 lost time; K49 would hold 0.7 throttle-s a lap (above) |
| CasADi corner optimizer | deferred | needs the what-if model valid in braking and slow corners first (trail braking, rear-limited drive); the medium exits it covers are the ones K48 already tried |
| Numba speed-up | deferred | 44, 60 and 100 Hz gave the same lap times (57.1); worth it only if a rollout controller like K48 is adopted (11 ms per evaluation) |
| Robustness suite, adaptive driving | plan M | `docs/optimum-implementation-plan-13.md`, scheduled after plan L |

**State:** the pole 1:45.593 is 0.34 s from the qualifying base's mean and 0.23 s from its best lap. Plan 12's steps are done, closed or deferred
with a reason; what is left needs either a model valid in braking and slow corners or plan M.
