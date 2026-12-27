# Driving theory, the reference books, and the parked single-track model (2026-11-23 to 24)

Source: `docs/driving-theory.md`, all 146 lines (read 2026-11-28). Paraphrased; the book files are in the reference folder `..\gtr2-agent-tools-reference` and are never copied into the repository.

## Sources (what each gives)
- Public sources read: Wikipedia (racing line, trail braking, Pacejka pages, Magic Formula); Kapania and Gerdes (ILC for path tracking, arXiv 1902.00611); Becker et al. (model- and acceleration-based pursuit, arXiv 2209.04346); Heilmeier et al. (minimum-curvature planning, abstract only); tyre temperature articles (qualitative).
- Not readable: a Bentley PDF (no text layer); Beckman (403); the Pacejka book was read from the user's supplied copy.
- Reference books (user-supplied, 2026-11-23): Korf, *You Suck at Racing* (`ysar.pdf`); IRDC HPDE Driver Training Manual 2018 (`2018-IRDC-Driving-Manualr1-1.pdf`); Pacejka, *Tyre and Vehicle Dynamics*, 2nd edition (`epdf.pub_tyre-and-vehicle-dynamics-second-edition.pdf`). Read with `scripts/gtr2-pdf-text.py` (standard library; output to a scratch folder).

Read 2026-12-27 (what each gives the plan: `docs/plan-passport.md`, "The four papers"): Sui et al., Stagewise Safe Bayesian Optimization with Gaussian Processes (PMLR v80, full text); Benciolini et al., Active Exploration in Iterative Gaussian Process Regression for Uncertainty Modeling in Autonomous Racing (arXiv 2311.01993, method in full, results in part by summary); Duhr et al., Time-optimal gearshift and energy management strategies for a hybrid electric race car (doi 10.1016/j.apenergy.2020.115980, ETH open copy, full text); Wischnewski, Betz and Lohmann, A Model-Free Algorithm to Safely Approach the Handling Limit of an Autonomous Racecar (ICCVE 2019, **abstract only**: IEEE and mediatum refuse automated access).

## Principles extracted (paraphrased)
- Korf, apex: the optimal line has a late apex; the more power, the later; "when in doubt, drive a late apex". Corner speed is sqrt(grip × radius).
- Korf, braking: threshold braking (peak quickly, then a gradual release); trail braking is release while turning in, done at the end of the zone; braking mid-corner is "fail-braking"; entry speed sets mid-corner speed and exit speed.
- Korf, corner types: type 1 (slow in, fast out): late apex; type 2 (fast in, slow out): early apex; chicanes: straighten, emphasise the exit; decreasing-radius corners need trail braking or type-2 treatment.
- Korf, the nadir: before the minimum-speed point the car only slows; after it, only speeds up; "if you have to release the throttle or add steering, you messed up".
- Korf, oversteer and understeer sources: mid-corner braking loads the front (straighten the car while braking); lift in a slide; power-on; clutch-pop; over-braking, steering lock past the optimal slip angle.
- Korf, grip: the friction coefficient falls as load rises; grip against slip falls faster below the peak than above it.
- IRDC: a tyre splits its grip between braking, cornering and accelerating (the circle of traction); a locked wheel loses about 30% of its grip; efficient slip angle 6 to 8 degrees.
- Pacejka 1.3.4: longitudinal force moves load to the front under braking, reducing the understeer gradient and the peak side force; at the limit the car can be brought to attitude by a brief rear slip.
- Pacejka 3.2 (brush model), 4.3 (Magic Formula), 5, 7, 8, 9 (transient tyre response, relaxation length).

## Plan items (ranked, from the book's principles; the status is in the source)
1. Friction circle on the pedal: `--brake-circle F` (written; tested later; a version of it is `--trail-circle` in the driver).
2. Open the wheel at the limit (`--open-wheel`, not built).
3. Brake pedal shape: quick peak then taper (not built as such; `--brake-kin` is the kinematic version).
4. Downshift policy: no gear change while the lateral load is over half the limit (not built as a policy).
5. Nadir rule: throttle never below a maintenance value after the minimum speed; steering never increases after it (not built).
6. Corner types and apex placement, offline against the AI lap (done offline, see below).
7. Grip model with load sensitivity (checked offline).
8. More slip angle for tyre temperature (the front grip fraction near 0.85 to 0.95 mid-corner): not tested.
9. ILC refinements (low-pass the error, neighbour-difference term, stop rule): partly.
10. Slip-aware steering map (Becker): not built; `--steer-live` was a weaker version and did not help.
11. Pacejka equations for a model: parked (see below).

## Offline radius comparison (2026-11-23 evening)
- Fact: the minimum path radius per 100 m on the AI lap is 63 m at 400 m, 58 at 1100, 30 at 1400, 56 at 2600, 62 at 3100, 39 at 3800 and 41 at 4500 m. Our smoothed file line is 31, 31, 31, 18, 17, 21 and 21 m at the same points; the optimiser lines are 18 to 38 m.
- Fact: the optimiser's own lap estimate (107.7 to 108.6 s) matches the AI lap (108.0 to 108.6 s) on paper, yet its slow-corner radii are 18 to 38 m against the AI's 39 to 63 m. Either the AI takes a geometrically different path (it uses the full road and kerbs), or the optimiser's estimate is too generous in slow corners. The game is the test.
- Fact (2026-12-09, offline): the game's AI lap never uses the room near or beyond the boundary lines. Two flying laps of `gtr2_ui/runs/ai_imola_mc12.csv` (Maserati, Imola 4; 1,506 samples, about 4 m apart) checked with our judge (`limits.Boundaries` on the AIW main chain, `limits.wheels_beyond` with the MC12 wheels, heading from consecutive samples): no sample has all four tyres beyond a line, and the AI's centre never comes closer than 0.6 m to a line (2600 m); per 100 m its closest approach is 1.0 to 3.0 m inside in most places, 4.5 to 5.0 m near the finish. Today's optimiser line keeps the centre 1.2 m inside, so the AI uses no room beyond what our optimiser already plans with.
- Fact (2026-12-09, same day, correcting a first reading that "the AI's speed does not come from width"): inside the lines the AI uses far more of the road than our car drives. Its centre's lateral range per 100 m (offset from the AIW centre line) exceeds our centre's range with all four wheels on paved or kerb (every 10th row of the last 40 full logs) by 0.6 to 6.6 m in 32 segments; largest at 4600 m (6.6 m), 2600 m (4.5), 3200 m (4.4), 4100 m (4.3), 1200 and 4000 m (3.7). Inference: the gap to the AI is mainly width inside the lines that our line does not plan or our car does not realise, not the overhang beyond them (plan E: going beyond today's 1.2 m margin is worth 0.2 to 0.3 s). Unknown: whether our car can reach those offsets on paved ground in every segment (it has not been there). Aggregates only; the AI path is not used as a path (`docs/optimum-implementation-plan-7.md`, insight I1).
- Fact: the planner's lateral limit (`a_lat (1 + k v²)` with `--live-lat 16`) is 17.1 m/s² at 20 m/s and 20.6 at 40 m/s, at the AI's measured level (p90 16 to 18 m/s² at 20 to 40 m/s). So the grip number is not the loss; the radius is.

## Model-based follower proposal (2026-11-24, not started; parked)
- Motivation: the best clean Imola lap was 1:54.66, about 3.9 s over the target; every pursuit option that widens a slow-corner line spun or left the road. The ideal lap on the plan was 1:45.4 against 1:56.8 driven.
- Steps: (1) fit a single-track model to the logs; (2) check it reproduces the logged spins; (3) design a receding-horizon follower; (4) game test. Stop rule: if step 1 or 2 fails, stop and record why.
- Step 1 result (fitted by simulation error, `scripts/gtr2-model-fit.py`): explains 89% of the yaw rate on one session (rms 5.0 deg/s; signal std 14.9) and 92% on a second. Fitted steering gain 0.52 to 0.59 rad per unit at low speed, falling with speed; steering lag 0.27 to 0.35 s; front grip 1.1 to 1.3.
- Step 2 failed twice: the model follows the yaw until the rear tyres let go (the logged spin at 1470 m), but never spins. The rear grip is fitted at its upper bound (3.0 to 3.5). Brake force from the logged pedal did not change it.
- Third attempt (all 47 logs together): 83% of yaw rate explained; rear grip still high (2.8). Limit-run data (one deliberately high-push session, 196 samples above 6 degrees of sideslip): no rear limit identified (grip 3.3).
- Cross-check against the game's own `rear_grip` fraction: 11% of samples above 15 m/s have it under 0.4; 63% of those have yaw rate above 25 deg/s, 57% are coasting or on partial throttle, 33% are within 0.4 s of a gear change. So the logged grip fraction is low often in ordinary cornering, not only at the peak.
- Parked: the model explains the steering response and the lag, not the limit. A model that can judge spin margins needs data recorded for the purpose (deliberate limit runs at rising speed), which the user has not asked for.

## Status of the theory work (end of 2026-11-24)
- The theory has been used offline for corner classification, the grip model check and the radius comparison. The planned game tests in the list above were not run in this document's period; the ones that were run are recorded in the controller and analog topics.
