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
