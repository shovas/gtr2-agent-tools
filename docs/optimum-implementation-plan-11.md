# `optimum`, implementation plan K: break the plateau (2026-12-14)

**Status: active (user mission, 2026-12-14).** Develop new mechanisms, not parameter sweeps; validate offline before the game.

## 1. Verified baselines (read back from the plan J record and logs, 2026-12-14)

| Item | Value | Source |
|---|---|---|
| Race pace (10 clean flying laps, mean) | **1:50.12** | J.7, `full_20261213_185719.csv` |
| Qualifying (median of 5 sessions' best clean lap) | **1:49.57**, best 1:49.44 | J.9 to J.13 |
| Race best lap (dedicated light-fuel protocol) | 1:49.74 | plan I, I.10 |
| M4 (game AI on this car) | 1:48.5 | plan H |
| Real-world MC12 best race lap / qualifying / overall pole | 1:48.202 / 1:46.975 / 1:45.593 | user, 2026-12-14 |

No newer verified result exists. Accepted models stay reproducible: B_ff19 (plan H), J.7 (`--optimum-grip-plan 0.1 --optimum-grip-target 0.45 --optimum-learn --optimum-learn-laps 4 --optimum-learn-load` on B_ff19), Q-grip (J.7's driver at 27 L).

## 2. Audit of the grip-based planner (K1)

Rebuilt J.7's flying-lap plan offline from `optimum_path.npz` (base `v_lam` x 1.06, braking rebuilt at 10.5 m/s2, ellipse 24): it matches the logged `opt_vplan` to a median 0.09 m/s, so the audit is of the plan the car drove.

| Question | Finding |
|---|---|
| Steps at 250 m boundaries | **Yes, physically impossible.** The stepped plan asks -54.9 m/s2 at 3745 m and +47.9 at 3495 m; boundary steps of -53 (250 m, at 75 m/s on the main straight), -40 (2000 m), +22 (2250 m). The car brakes at about 11. |
| Effect in the car | At 250 m (main straight, car 67.5 m/s) the throttle drops to 0.05 and the brake reaches 0.29 on every flying lap: a lift and brake dab on a straight caused only by the step. At 2000 m and 3750 m the step falls inside a braking zone (the plan drops early: earlier braking than the plan's own curve). |
| Do grip factors overwrite incidents? | Yes: with `--optimum-grip-plan` the up/down incident rule's result is overwritten each learning lap (`opt_["f"]` is reassigned); off-path and slide flags no longer act. Recorded; not changed in K.1. |
| Minimum grip sample | One sample per section per lap (the lowest |lat|>8 row): sensitive to a single kerb or seam row. Open (K3). |
| Front-only estimate | Yes; the rear is not checked (3140 m has the rear at 0.05). Open (K3). |
| Fuel/temperature bias | The factors average learning laps 2 to 4 (fuel 50 to 38 L, fronts warming 55 to 66 C). Open. |
| Grip fraction vs force reserve | Not established: grip fraction is the game's slip-curve position, not the remaining force. Open (K4 model). |
| The base plan itself | Infeasible too: through a closed-lap forward/backward envelope (car book drive, ellipse 24, 10.5) its 104.9 s becomes 106.5 s; the plan is a ceiling the car cannot follow out of corners. The drivers' laps are 110 s, so the plan is about 6 s optimistic. |

**K2 (implemented):** `corner_factors` (a factor per corner, peak to peak of the base plan, from the section holding the minimum) and `feasible` (closed-lap backward braking pass with the ellipse, optional forward pass) in `gtr2_driving/optimum/longitudinal.py`; `--optimum-grip-feasible` applies them on each learning lap. Offline: no deceleration over 10.5 anywhere (was 54.9); the plan lap 104.08 s against J.7's stepped 103.43 s (the factors no longer lift straights the car cannot reach anyway). Only the backward pass is used in the car, so exits stay a ceiling the car drives into at full throttle.

J.23 and J.24 in this light: both changed braking on top of the stepped plan; J.24's rebuild ran `later_braking`, which keeps only zones from local peaks, so the boundary steps survived inside it. Inconclusive as tests of later braking: they were applied to an infeasible plan.

## 3. Results

| Card | Change | Offline | Laps | Result |
|---|---|---|---|---|

## 4. Time-loss ledger, first pass (K3, on J.7's eight flying laps)

- **Lap-to-lap variation is not a lever.** The best 100 m segments across J.7 laps 3 to 10 sum to 1:48.21 against a 1:50.00 mean, but resampling each segment's own spread with no real variation gives an expected gap of 2.37 s: the 1.79 s is noise, not inconsistency the driver could remove. Only the 2100 m segment (0.43 s, one slow lap) stands out.
- **The game AI log is unusable for a ledger:** `ai_imola_mc12.csv` holds a 15 s out-lap fragment and two 3.6 s pieces, no complete lap.
- **A physics envelope through the driver's own corner minima** (car book drive with the ellipse, braking 10.5) gives 99.6 s against the driver's 110.2 s on the same path: the car book's drive acceleration is far above what the car shows (the plan H finding: about 1.4 s of full-throttle deficit). The envelope cannot rank corners until the drive model is fitted to measured acceleration (K4). Open.

## 5. Where the throttle goes (K3, J.7 lap 7 and laps 3 to 10)

Pedal time budget of a 1:49.8 lap: full throttle 49.8 s, brake 37.8 s, **partial throttle 20.3 s**, coast 1.9 s. In 19.8 s of the partial/coast time the car is more than 1 m/s **under** its plan, and the governor (opt_why) accounts for only 3.6 s. With the driver commanding full throttle (cmd_duty > 0.99) the pedal the game receives is under 0.95 for **12.0 s a lap**.

Cause, from the read-check columns: the axis thread reads `shared["duty"]` while the main loop is still writing it (plan H F7). At the low-pedal samples `rc_dduty` (the largest difference between the read and the published command since the last row) is 0.4 to 1.0: the thread picks up an intermediate throttle (the legacy `designed` law's value before optimum overwrites it) and the pedal model then dips toward it. A pedal model fed the logged command matches the received pedal to 0.003 in most rows but differs by more than 0.1 in 21 % of them, the rows where the race fires. The legacy per-gear cap explains at most 1.4 s a lap.

So the accepted driver still runs on the F7 leak. Plan H found that clean publishing (`--publish-once`) went off at the x -537 corner because the leak also adds 0.15 to 0.25 of brake there (H.2, H.51). The leak is a hidden second controller: it costs throttle on every exit and supplies brake in some corners. **K5 (next mechanism):** clean publishing with optimum's own braking made sufficient where the leak used to help, judged first by the read check (rc_* = 0) and the exit throttle, then by lap time.

| Card | Change | Offline | Laps | Result |
|---|---|---|---|---|
| K.1 | K2: `--optimum-grip-feasible` on J.7 (per-corner factors, braking-feasible plan) | no step over 10.5 m/s2 (was 54.9); plan lap 104.08 s against 103.43 | 10 flying, 0 off-tracks (seam impacts laps 3, 9) | 1:51.07, 1:50.64, 1:50.42, 1:50.38, 1:50.55, 1:50.72, 1:50.46, 1:51.10, 1:50.69, 1:50.19: **mean 1:50.62, +0.50: rejected.** Very consistent (spread 0.9 s) but slower everywhere. Learned: the infeasible steps were not costing time; J.7's straights-section factors (1.03 to 1.05) raise the plan where the car is already at full throttle, and the plan's height above the car still matters (speed-error terms push the pedal law and the brake point). A plan is not only a target in this controller; the speed-error law makes its height a gain. This is the conflict of jobs the mission names (section 7 of the brief). |
| K.2 | K5 screen: J.7 + `--publish-once` (no leaked intermediate commands) | read check expected 0 | 2 laps, **3 off-tracks** (lap 2 at x -510 z -14 twice, lap 3), stopped | 1:50.29 (seam), (1:51.46 off). Lap 1 0.55 s faster than J.7's lap 1. The off: into the 2540 m corner optimum's own brake reached only 0.3 (ff -0.6 to -0.75 cancelled by fb +0.3 to +0.4, the speed integral at 5 to 6); in J.7 the leak added brake 0.29 to 0.42 at 2440 to 2460 m with the command at 0. The tracker then lost the path (opt_s frozen at 2535). **Under-braking from the integral bias, not a failure of clean publishing as such.** Plan H's coherent-braking cards (H.107 to H.130: integral out of braking, frozen) were all run with the leak on. |
| K.3 | K5: clean publishing + the integral out of braking and frozen there (H.127's coherent braking, never before run without the leak) | J.7 + `--publish-once --optimum-int-drive-only 1 --optimum-int-freeze-brake 1` | 9 laps, **3 off-tracks** (laps 9 and 10 at x -488 z 11 and x -514 z -19), stopped | 1:53.31, (2:06.60 spin, recovered), 1:52.46, (1:52.43 seam), 1:52.74, 1:53.70, 1:52.83, 1:53.33, (1:57.50 off): **2.4 s a lap slower than J.7** and off at the same 2540 to 2620 m corner as K.2. |

**What K.1 to K.3 show (2026-12-14).** The accepted driver's pace comes from two mechanisms nobody designed: (1) the **speed integral's standing bias** (median 6 to 8 at ki 0.1, about +0.6 to +0.8 pedal everywhere: it overdrives the exits and cancels part of every planned braking), and (2) the **F7 leak** (the axis thread reading `designed`'s intermediate commands in about 23 to 25 s of every lap's rows). Removing either alone costs 0.5 to 2.4 s or puts the car off at 2540 to 2620 m. A clean controller is about 2.4 s behind the accidental one on the same plan. The plan's height (K.1) works through the same speed-error law. **So the next step is not another option on this pedal law but a pedal law built on acceleration** (mission section 7): desired acceleration from the plan's slope plus a bounded speed correction, pedal from the measured drive and brake maps, no standing integral, clean publishing, and exits at full throttle wherever the plan is above the car, which is what the integral bias did by accident. Offline first: the T7 replay harness (`gtr2-optimum-replay.py`) runs the pedal law on logged states.

Note on the read-check columns: with `--publish-once` the `rc_*` columns still count differences between the live shared values and the published set (31 to 37 s a lap in K.3), so they show how often the main loop's values were mid-write, not what the pedals received. Section 5's attribution to the leak rests on the J.7 rows where the pedal model fed the logged command misses the received pedal (21 % of rows), not on rc alone.
| K.4 | K6 first form: acceleration-domain pedal law (`--optimum-accel-law 0.7`, no integral, measured brake map) + clean publishing | point-mass replay | stopped on flying lap 1 | **bug**: in a braking zone the law braked at the plan's slope even 18 m/s under the plan (26 against 44); fixed (speed error in both signs). Not a test of the idea. |
| K.5 | K6 fixed | point-mass loop on J.7's plan: within 0.9 m/s of the plan, 108.6 s | 3 laps, 3 off-tracks at the 1940 m corner | 1:54.96, (1:56.07), (1:56.32): ~5 s slower. Braked wherever the plan's slope fell (51 m/s against a 61 m/s plan at 2405 m), and the wide-lift governor cut exits. |
| K.6 | K6 second form: **brake to reach the coming corner minimums** (demand (u^2 - v_min^2)/2(d - u tau) within 300 m, onset at 0.75 x 12.5 m/s2) | minimums within 0.3 m/s, 104.5 s | off on flying lap 1 (1485 m corner) | coasted 3 to 6 m/s over the plan, then braked only 0.55 into a turn: the straight-line demand ignores the ellipse the plan's curve carries. |
| K.7 | K6 third form: also brake when over the plan's own braking curve (pedal from the larger demand) | 107.0 s, max 1.9 m/s over | 6 laps, 3 off-tracks (1940 m corner on laps 5 and 6, 2540 m on lap 7) | (1:50.94 seam), (1:52.20 seam), **1:50.52, 1:51.09**, (1:52.76 off), (1:52.77 off). **The clean controller now tracks the plan**: into the 1940 m corner within 0.5 m/s of it all through the braking. The offs come at the apex (2140 to 2155 m, front grip 0): the plan's corner speed there is too high, which J.7 never showed because the integral and the leak kept the car under the plan. Clean controller about 2 s faster than K.3's. |
| K.8 | K.7 on a lower plan (base 1.04) | | 10 laps, 2 off-tracks (lap 6, 2540 to 2620 m) | 1:54.43 (cold), **1:50.38, 1:50.59, 1:50.24, 1:50.47**, (2:05.69 off), (1:50.29 seam), 1:51.52, 1:52.83, (1:51.33 seam): mean 1:52.78, fail; laps 2 to 5 average 1:50.42 with the clean controller (J.7 mean 1:50.12). The lap 6 off: braking at 0.45 through the direction change at 2536 to 2545 m in 3rd, the **rear** saturated (load-weighted grip 0.3) and the car spun; lap 5 passed the same point with the rear at 0.4 to 0.8. **K7 (new): `--optimum-brake-rear`**, stability before recovery: the brake eases with the loaded rear grip under a level. At 0.6 it would act 0.8 s of 26 s braking per clean lap. |
| K.9 | K.8 + `--optimum-brake-rear 0.6` | acts 0.8 s a lap | 5 laps, 3 off-tracks (lap 4 at the 1940 m corner, lap 6 near x -521 z -338) | (2:37.55: lap 1 lost about 45 s, cause not yet read), 1:50.80, 1:50.51, (1:52.90 off), 1:51.86: rejected. The rear-brake easing did not stop the 1940 m corner off. |

**State after K.9 (2026-12-14, 02:50).** The clean acceleration-domain controller (K6, `--optimum-accel-law 0.75 --publish-once`) runs single laps at 1:50.2 to 1:50.6, close to J.7's 1:50.12 mean, with no integral and no leaked commands, but it goes off at the 1940 m and 2540 to 2620 m corners within ten laps. It tracks the plan closely, so the plan's corner speeds and their braking-in-turn phases are now the limit, not the pedal law. The accepted J.7 driver stays the base. Next evidence-driven step: the corner-speed plan for those two corners from the loaded-axle grip of the clean controller's own learning laps (the grip plan was tuned with the leaky driver), and the closed-loop corner model (K4) to predict the braking-in-turn limit before the game.
| K.10 | clean controller, plan 1.04, grip target 0.55 | | 2 laps, 3 off-tracks (lap 3 at the 1940 m corner, then x -522 z -338 and x -483 z -6) | (2:37.57: no driver event between 174 s and 295 s while the lap clock ran; K.9's lap 1 shows the same 2:37.5; most likely a pause of the game, for example a focus change, not driving; to check), 1:51.96: rejected. **The 1940 m corner stops the clean controller on every plan tried (1.06, 1.04, target 0.45 and 0.55).** Not another plan variant: the next card is the offline closed-loop model of that corner (K4) on K.7 to K.10's logs, to find why the car loses the front at its apex while tracking the plan's speed. |
