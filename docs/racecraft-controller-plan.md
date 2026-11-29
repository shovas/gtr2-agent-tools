# Racecraft controller plan: from static maps to state feedback

Written 2026-11-28. This is a plan, not a result. It replaces the zone and cap style of fix (braking share by lap-distance zone, steering caps, speed curves) with a driver that reads its own state and acts on it. The designed follower stays the steering law; this plan is about what decides the speed and the line around it.

## Why the zone fixes keep failing

What the driver does now (`scripts/gtr2-drive-lap.py`, `scripts/gtr2_driving/`):

- **Speed is a feedforward map.** The corner target is `track.speed_limit_live(...)` over a braking window of 25 m plus v² over 2 × 11 m/s², with an assumed lateral grip of 16 m/s² and a downforce term. Nothing measures whether that grip is there.
- **Feedback is slip only.** `--dyn` cuts the throttle on wheel slip and the brake on a locking wheel. It does not know how much of the tyre's grip is in use, so it reacts only when the tyre has already lost it.
- **Learning is per zone.** `--learn-hits`, `--brake-adapt` and the braking share store numbers by lap-distance range. They fit the zone where they were learned, and they break at the next bend.
- **Result:** the 640 m stall sequence (see `docs/designed-follower-640m-stall.md`): the car enters at 67 m/s, the target falls only 150 m before the bend, front grip goes from 0.92 to 0.17 on entry, and the steering reaches full lock within 0.1 s. No signal in the loop warned that the tyres were near their limit before that.

Every zone test has tried to move the same static envelope. None could work, because the envelope is not what changes: the tyre's available grip changes with load, temperature, wear, surface and the car's heading. A zone is a guess at where that happens.

## What racecraft needs the driver to know

1. **Its own grip use, now.** Per tyre, the lateral and longitudinal force as a share of the friction limit. The game reports per-wheel lateral friction, loads and slip (`lat_fl`…`lat_rr`, `load_fl`…`load_rr`, `front_grip`, `rear_grip`, `ax_lat`, `ax_long`, `ay_vert`; see the observability section of the stall note). The friction-ellipse usage is the state the controller should steer by.
2. **Its grip limit, learned, not assumed.** A running estimate of the peak lateral and longitudinal acceleration the car achieves at each speed and load band, updated by the car's own peaks, with decay where it is not reached. This replaces the constant 16 m/s² and the downforce term.
3. **Its braking, measured.** The deceleration the car actually achieves on the brake at this speed, from its own data. This replaces the 11 m/s² constant in every braking window.
4. **Where it is on the track.** Lap distance, curvature ahead and its width (from the AIW and `gtr2_driving/limits.py`), the racing line offset, and the corner phase: approach, brake, turn-in, apex, exit, acceleration straight.
5. **Momentum and direction.** Speed, yaw rate, sideslip, and the rate of change of front grip and heading error. A growing sideslip with falling front grip is a precursor; the controller should respond to the rate, not the value.

## Architecture (four layers, each testable alone)

**Layer 1, state (`gtr2_driving/state.py`, new).** Reads each telemetry tick and produces: per-tyre usage, sideslip, yaw rate, the grip-limit estimate, the braking estimate, and the corner phase. Pure functions of the logged signals, so it can be run offline on every existing signal log. No steering decisions.

**Layer 2, speed governor (`gtr2_driving/speed.py`, new).** Sets the target speed from the state. The braking envelope uses the measured deceleration: `v_allow(d) = sqrt(v_corner² + 2 · a_brake_est · d)`, where `d` is the distance to the corner's entry. The corner's speed comes from the grip estimate and the friction ellipse, not the constant. Throttle is set from the traction usage of the driven wheels, so exit power is limited by the rear's remaining grip, not by a cap.

**Layer 3, steering (`follower`).** The designed law stays, now with a horizon: the steering candidates are scored over about 0.5 to 1 s of the car's predicted path (the calibrated steering lag), with a penalty for front-tyre usage above a margin and for lateral error. This is the MPC step in `docs/follower-redesign-plan.md`, moved from an offline study into the live loop.

**Layer 4, arbitration.** When front usage rises above the margin, the governor reduces speed first, because speed reduces lateral demand faster than steering does. Steering is only reduced when speed reduction cannot keep usage in the margin. This is the feedback loop the stall lacked: the grip collapse is preceded by a rising usage signal, and the response is slowing before the steer.

## Build order (each step must pass before the next)

**Step A, offline, no game (cheapest, highest information).** Implement Layer 1 and run it on the existing signal logs (about 20 designed and pursuit logs in `scripts/gtr2_ui/runs/`). Acceptance: the front-usage signal rises at least 0.5 s before the front-grip collapse in the stall logs (`signals_20261126_201250`, `205927`, `210947`), and does not rise above the margin on the clean laps by more than a stated share. If the lead time is not there, the signal is not useful; stop and revise the state definition, do not add a zone.

**Step B, offline, speed governor.** Implement Layer 2 on the logged states and replay the target speed against the logged speed. Acceptance: in the stall logs, the governor's target at the 640 m entry is below the speed at which the logged usage crosses the margin, with a braking distance that the logged car actually achieved.

**Step C, game, one layer at a time.** Layer 2 alone (governor replaces the planner's corner target, follower unchanged). Six-lap sessions, pairs against the current designed setting, early stop on the first off-track or stall, as in the existing loop. Acceptance: no stall in the zone in four sessions, and lap time within 3 s of the current designed clean laps. Only then Layer 4 arbitration.

**Step D, the feedback loop's learning.** Grip and braking estimates update per session; the first two laps of each session are the learning laps (tyres peak at laps 2 to 3). Lap-time measurements remain single flying laps from the pits, as the existing memory rule says.

## What this plan does not do

- It does not fix the low-speed wobble by itself. The wobble may be the steering law's own response at 15 to 20 m/s; Step A should show whether its usage signal leads it.
- It does not model the spin in the simulator. Step 1 of the redesign plan (the rear-slip calibration) is still needed before any simulator result on spins counts.
- It does not replace the pursuit follower in the comparison. Pursuit is the reference, not something to iterate on.

## Stop rules

- If Step A's lead time is below 0.3 s on the stall logs, the usage signal is not the precursor. Record that, and rebuild the state from the per-tyre lateral and longitudinal forces before any game test.
- If Step C fails the stop rule (a stall in the zone in the first pair), revert to the current planner and record which layer failed.
- No new zone, cap or per-lap-distance table is added as a fix. If a zone seems needed, that is the sign the state is missing a signal; find the signal.

## Status

- Not started in code. The zone-braking test (rejected, `docs/designed-follower-640m-stall.md`) and the yaw-damping test (pre-registered, running) stay as they are; they are measurements, not the new architecture.

## Step A result (offline, 2026-11-28): the usage signal leads the collapse, but it also fires on clean laps

Method (scratch script, not committed): usage per tyre = |lateral force| / load (`lat_fl`, `lat_fr` over `load_fl`, `load_fr`, loads above 200 N); the front usage is the larger of the two front tyres. Collapse = first sample in the zone (x 580 to 700, z 390 to 460) above 25 m/s with front grip below 0.3.

**Lead on the six designed stall logs** (`205927`, `210947`, `212722`, `214728`, `220033`, `222229`):
- Usage above 1.0: 3.7 to 4.0 s before the collapse, on every log (one exception: `220626` at 3.7 s).
- Logged front grip below 0.7: 3.2 to 3.5 s before the collapse. The usage signal leads the logged front grip by only about 0.5 s, so it adds little over the front-grip signal the driver already logs.

**False alarm on clean laps** (zone samples above 25 m/s, x 600 to 680, z 380 to 460):
- Pursuit clean runs `175731` and `181650`: usage above 1.0 on 11 and 12 of 58 and 56 samples (about 20 percent), with no collapse.
- Designed stall logs, zone samples: usage above 1.0 on 24 of 52, 15 of 36 and 29 of 61 (about 40 to 48 percent). This comparison is biased: the stall logs' zone samples include the collapse itself, so the percentages are not a fair false-alarm rate.

**Reading:** the lead time criterion passes (3.7 s against the 0.3 s stop line), but the signal is not specific. A usage of 1.0 is common on clean laps, so a governor that slows at usage 1.0 would slow the clean laps too. The front-grip signal is no more specific. Step A is therefore not passed yet. The next offline check needs a false-alarm rate on pre-collapse samples only, at several thresholds (1.2 and 1.4) and with a rate-of-change term, before Step B.

**Confidence:** the lead time is measured on six logs from one bend. The false-alarm numbers are from two clean sessions. Neither is enough to adopt the signal.

### Step A, threshold check (offline, same day)

- Clean zone samples above 25 m/s (pursuit `175731`, `181650`): usage above 1.0 in 20 % (23 of 114), above 1.2 in 6 % (7 of 114), above 1.4 in 1 % (1 of 114).
- Stall logs, the 3 s before the collapse: above 1.0 in 50 % (76 of 152), above 1.2 in 39 % (60 of 152), above 1.4 in 19 % (29 of 152).
- **Reading:** 1.2 is the first threshold where the clean-lap rate falls well below the pre-collapse rate (6 % against 39 %). It is a candidate, not a pass: the first-crossing lead (3.5 to 3.8 s at 1.2) was measured over a longer window than this 3 s check, and the clean rate is per sample, not per event. Step A needs the false-alarm count per clean lap, and the lead time at 1.2 over every stall log, before it can pass.

### Step A, per-event false alarms on one approach gate (offline, same day; supersedes the 3.8 s lead above)

The earlier 3.8 s lead measured the approach before the zone gate. The false-alarm count used the zone gate. Those windows differ, so neither figure was comparable. This check uses one gate for both: x 480 to 660, z 290 to 420, above 25 m/s. Rising edges of usage (lateral force over load, larger front tyre) above each threshold.

| threshold | clean laps, pursuit `175731` and `181650` (3 laps each) | stall logs, last edge before the collapse (s) |
|---|---|---|
| 1.0 | 8 and 11 edges (about 3 per lap) | 0.8 to 1.5 |
| 1.2 | 5 and 3 edges (about 1.3 per lap) | 0.8 to 1.4 |
| 1.4 | 2 and 2 edges (under 1 per lap) | 0.2 to 0.4 |

- **Reading:** on the same gate, usage gives about 1 s of warning before the collapse at 1.2, but it also fires about once or twice per clean lap. At 1.4 it is more specific but gives only about 0.25 s of warning, which is too late for a speed response.
- **So:** the usage signal is not a clean binary alarm. The earlier lead time of 3.8 s came from a different window and does not hold on the same gate. Step A's acceptance (a lead of at least 0.5 s with no alarms on clean laps) is not met at any threshold.
- **Next:** do not use usage as a yes-or-no alarm. Test it as a continuous input to the speed governor: how much speed it removes on clean laps against how much it removes before a collapse. That is Step B, offline on the same logs.

## Step B (offline, 2026-11-28): usage as a continuous governor input, and whether the warning is early enough

Method: the speed cut is `k × clip((usage − u0) / (u1 − u0), 0, 1)` with u1 = 1.5. Cost on clean laps: the speed-weighted mean of the cut over the approach gate, as a share of mean speed (a proxy for lap-time cost, not a lap time). Warning on stall logs: the length of the last continuous run above u0 before the collapse, on the same gate. The car's response to the cut is not simulated, so this is an open-loop check.

| u0 | k | clean-lap speed given up (%) | stall warning lead before collapse (s) |
|---|---|---|---|
| 1.0 | 0.2 | 0.52 and 0.65 | 0.8 to 1.5 |
| 1.2 | 0.2 | 0.23 and 0.24 | 0.8 to 1.4 |
| 1.2 | 0.4 | 0.47 and 0.48 | 0.8 to 1.4 |

**What the warning can buy.** The car is at about 67 m/s when the usage run starts. To shed speed from 67 to a safe entry of about 40 m/s before the collapse takes about 27 m/s of deceleration. At the 14.5 m/s² the stall analysis gives for this bend, that is about 1.9 s, and the braking can not be faster than the brakes allow. The available warning is 0.8 to 1.4 s, so usage feedback alone cannot shed enough speed in time for this entry. The clean-lap cost of the cut is small (under 0.5 percent of speed), so the governor is cheap; it just arrives too late here.

**Reading:** the usage feedback is a useful margin signal for the final second of a corner, but it cannot be the main fix for the 640 m entry. The entry speed itself must be set earlier, by a predictive braking plan that uses the car's measured braking and the grip it has measured, not by a zone. This matches the plan's Layer 2 (speed governor, feedforward from the measured grip and braking) with Layer 4 (usage feedback) as the backstop.

**Limits:** open loop; one bend; two clean sessions. Not a pass or a fail of Step B. It sets what the next test must show: the predictive braking plan must bring the entry speed down before the usage run starts, at a clean-lap cost that stays small.

## Step C (offline, 2026-11-28): the predictive braking plan on the stall logs

Measured braking: the car's own deceleration under hard brake (brake above 0.5, 40 to 70 m/s, clean pursuit logs `175731` and `181650`) has a median of 13.4 m/s² and a 10th percentile of 6.5 m/s² (`ax_long`, 789 samples).

Measured lateral limit at the collapse (six stall logs, the sample when front grip first falls below 0.3 in the zone): the combined acceleration (`ax_lat`, `ax_long`) is 16 to 20 m/s² at 30 to 45 m/s. The car is at its limit there, not well beyond it. The lateral part alone is 15 to 19 m/s².

What the car did on the approach (the same six logs):
- Brake onset (brake above 0.2) at 179 to 194 m before the collapse, at 67 to 68 m/s.
- Brake pedal only 0.35 to 0.5 for most of the approach, so the deceleration was about 9.6 m/s² between 67 and 40 m/s over about 150 m. The car can give about 13 m/s² under hard brake; it did not use that margin.
- Speed at turn-in (steering starts, `steer` about −0.3): 40 to 45 m/s. Brake pedal near 0 by the time full lock is reached.

A lateral limit of about 18.5 m/s² on an 80 m radius (the bend's radius from the stall note) gives a safe entry of about 38 m/s. The car turned in at 40 to 45 m/s, 5 to 15 percent above that, and steered while still near its limit. Combining hard braking with turn-in at that point overloads the front tyres.

**Reading:** the stall is a turn-in speed problem, not an early-warning problem. The approach brake was light (about 9.6 m/s² against 13 m/s² available), so the car arrived at turn-in 5 to 15 percent too fast, and the braking was released at turn-in. The braking plan should end the approach at about 38 m/s, using the measured 13 m/s² and a light pedal early, not a late heavy one.

**Earlier estimate corrected:** Step B's "entry must drop 67 to 40 m/s in about 1 s" was based on the wrong limit. The approach has about 180 m of braking distance, which is enough at 13 m/s².

**Limits:** radius 80 m is the stall note's figure, not measured here. The planner's braking pedal logic (`--brake`, brake shaping) is not yet read, so the cause of the light pedal is not identified. Offline only.

**Next (not yet done):** read the brake pedal's command logic in `scripts/gtr2-drive-lap.py` to find why the approach pedal stays at 0.35 to 0.5. Then test a constant-deceleration approach to 38 m/s, offline on the logs, before any game run.

### Step C, the brake command (code read, 2026-11-28)

- **Pedal = feedback on speed error, plus feedforward.** `scripts/gtr2-drive-lap.py` sets `brake = brake_gain × (speed − target_v − deadband)` (line 1383), so the approach pedal only grows as the car falls behind the target. A feedforward term `slope / brake_kin` (lines 1385 to 1400) adds the braking the envelope needs. The track-parameter entry for the Imola layout (`scripts/gtr2_driving/track_params.json`, key `4imol`) sets `--ellipse --brake-kin 16 --live-brake 16 --trail-circle 18 --trail-floor 0.0` and `--brake-gain 0.45 --brake-deadband 0.3 --brake-max 1.0`. The track params are read by default unless `--no-track-params` is given.
- **Possible mismatch, not yet confirmed.** The feedforward divides the needed deceleration by 16 m/s², but the car's measured hard-brake deceleration is a median of 13.4 m/s². A 9.6 m/s² need therefore asks for a pedal of about 0.6 from the feedforward alone, while the logs show 0.35 to 0.5 at the same speeds. The gap is either the trail-circle limit, the deadband, or the pedal-to-deceleration map. Which one is not yet known.
- **To confirm before any test:** (a) that the stall runs used the track params (the driver prints `track params for 4imol: ...` at the start of each session in its own log, which the paired runner overwrote); (b) the pedal-to-deceleration map from the logs (pedal against measured `ax_long` at 40 to 70 m/s, clean laps); (c) the trail-circle effect on the approach (its term is the yaw rate times speed, so it should be near zero on a straight approach).
- **Not a zone, and not a cap.** The fix, if the mismatch is confirmed, is the brake command's own map: feedforward at the car's measured deceleration instead of an assumed 16, which is a single number from the car, not a lap distance.

### Step C, the approach brake on the same approach (logs, 2026-11-28)

Same approach window for both (x 420 to 600, z 240 to 380, 40 to 70 m/s):

| | pursuit clean (`175731`, `181650`) | designed stall (six logs) |
|---|---|---|
| samples braking (pedal above 0.05) | 67 % | 55 % |
| median pedal when braking | 0.92 | 0.71 |
| median deceleration when braking (`ax_long`) | 14.7 m/s² | 10.7 m/s² |
| median `target_v` − speed | +0.6 m/s | −3.8 m/s (target below the car) |
| median heading error | 3.4° | 7.3° |
| median yaw rate while braking | 6.5 °/s | 12.3 °/s |
| median trail-circle factor (`sqrt(1 − (yaw × v / 18)²)`) | 0.95 | 0.73 |

**Reading (established from the logs):** the designed car is 3.8 m/s below its target on the approach, so the speed-error feedback should brake hard, yet the pedal is light. The trail-circle limiter explains the gap: with twice the yaw rate, it cuts the pedal to about 73 % on median. The designed follower's extra yaw on the approach comes from its heading error (7.3 against 3.4 degrees), so the approach brake is being cut by the steering activity the stall is partly caused by.

**Established from the code:** the track parameters for Imola (`4imol`) set `--trail-circle 18`, and the track parameters override the command line. `parse_args` runs first (`scripts/gtr2-drive-lap.py` line 393), then `parse_known_args` applies the track parameters into the same namespace (line 407). So `--trail-circle 0` on the command line is silently replaced by 18. The earlier note that the track parameters are read by default is confirmed.

**Consequence for testing:** a single-variable test of the trail-circle limiter cannot be run with the current command line. The driver needs one change: re-apply the command-line options after the track parameters, so an explicit flag wins. That is a behaviour change for every run that passes a flag also set in `track_params.json`, so it needs a note in `docs/launcher-and-config.md` or the driver's documentation and a check that the existing Imola runs use the same values.

**Pre-registered next test (not run):**
- **Question:** does the designed follower brake harder on the approach, and enter the bend slower, when the trail-circle limiter is off?
- **Arms:** A, current designed settings (trail-circle 18 from the track parameters). B, the same with `--trail-circle 0`, which needs the override fix first.
- **Measured:** approach pedal and deceleration as above, speed at turn-in, front grip minimum, stalls and lap completion.
- **Prediction (could fail):** B's approach pedal rises above 0.85 on median and its turn-in speed falls below 40 m/s.
- **Stop rule:** if B spins or leaves the road before the bend in its first pair, reject the limiter change and fix the yaw on the approach instead (the steering side, which is the follower's job).
- **Not inferred:** the limiter is a physical limit, not a bug. Removing it trades stopping for stability, so the result only shows whether the approach yaw is what limits the braking.

### Driver fix: the command line now wins over the track and tuned settings (2026-11-28)

- `scripts/gtr2-drive-lap.py` re-applies the command-line options after the track-parameter and tuned-parameter blocks, so an explicit flag is no longer replaced by a stored value. Verified: `--trail-circle 0` with the Imola track parameters prints `command line applied last: trail_circle=0.0` (the stored value was 18), in a `--dry-run` that presses no keys.
- Behaviour change: a run that passes a flag also set in `track_params.json` now gets the command-line value. The Imola runs in this log (`--follower designed --st-head-ahead 8 --dyn`, `--sig-log`, `--session-laps`) set no conflicting value, so their settings are unchanged.
- Not yet done: `CHANGES.md` regeneration and the `FEATURES.md` entry, which the changelog policy requires for a tool behaviour change.
- The pre-registered trail-circle test (above) can now run: arm B `--trail-circle 0`.

## Gear hunting off the road (user report and code read, 2026-11-28)

**User report:** off the road (grass, gravel), the gearbox runs neutral, 1, 2, 3, 2, 1, neutral without the revs rising enough to move the car. What works: first gear, throttle to 50 to 80 percent of the rev limit (wheels spinning but not fully), not 100 percent.

**Established from the code (`scripts/gtr2-drive-lap.py`):**
- The gear-optimisation block (around line 1633) runs only on the road chain (`chain is track.main`) and is skipped during a recovery (`rec["phase"] is not None`).
- The fallback shift block below it (around lines 1649 to 1654) has no such condition. It upshifts when the rpm passes `shift_rpm` (6800 default, 6300 with `--fast`) and downshifts when it falls below `down_rpm` (2800 default, 3000 with `--fast`). Off the road, the driven wheels spin, the rpm climbs to the upshift point, the car gains a gear, the load then pulls the rpm below the downshift point, and the car drops back. That is the 1, 2, 3, 2, 1 sequence the user sees.
- The reverse recovery (around lines 1686 to 1700) shifts down through neutral to reverse (`gear -1`). Its forward counterpart then starts in neutral and climbs. The neutral step comes from that recovery, not from the fallback block.
- `--trap-escape` already holds the engine speed at `--trap-rpm` (default 0.8 of the limit) and the throttle around it. It is off by default (it is in neither `track_params.json` nor the campaign arguments). It also does not select first gear itself: it acts only when the gear is 1 or higher (line 1493).
- Off-road state (`off4`, line 1226) is taken from the tyre surface names. That is for the trap-escape control only; track limits remain geometry-only, as the rule requires.

**Log evidence:** the 25 November session `signals_20261125_153825` shows the stuck pattern (engine rpm 0, gear toggling between -1 and 0 for about 80 s at x −475 to −481, z 0). It shows neutral and reverse, but not the 1 to 3 climb, so it is not the user's exact sequence. No session in the current logs shows the 1, 2, 3, 2, 1 pattern with speed under 8 m/s; the user's case needs a fresh run or a log from their session.

**Planned fix (not yet applied):**
1. Off the road and below 8 m/s, while recovering or with all four tyres off the road, the shift logic selects first gear and does not shift up or down.
2. In first gear the pedal is driven by the engine speed: duty = clip(0.5 + 3 × (target − rpm / limit), 0.15, 1.0), with the target at 0.65 of the rev limit (so the wheels spin, not fully). The target is a parameter, not a zone.
3. The fallback block is skipped in that state, so it cannot upshift on wheelspin.
4. Shifts run only through first gear: the reverse recovery may still use neutral and reverse, as before.

**Not yet applied:** the trail-circle batch is running and reads `scripts/gtr2-drive-lap.py` at the start of each session. Editing the driver now would change the later sessions of that batch. The change waits until the batch has finished and its result is recorded.

### Correction and on-track gear hunting (2026-11-28, user report: hunting after recovering onto the track)

**Correction to the section above:** `--trap-escape` is on by default under `--fast`. The fast settings (`scripts/gtr2-drive-lap.py` around line 431) switch on `gear_opt`, `trap_escape` and `lat_guard`, and `gtr2-lap-check.py` drives with `--fast`. So the trap hold is active on the runs in this log. The off-road problem is therefore not a missing trap hold; it is the shift logic, as below.

**Established (the Imola runs in this log, `--fast` with the track parameters):**
- The shift logic has two choosers. The gear-optimisation block (`gear_opt`) runs only when the car is on the road chain, not braking hard, and not in an acceleration above 8 m/s². The fallback block (rpm thresholds, `shift_rpm` and `down_rpm`) runs whenever the gear-optimisation block does not, including on the road while braking, and during recovery. The two use different rules, so they can disagree.
- The gear-optimisation scale is 1.04 when the throttle is above 0.5 and 1.0 below it. So the same speed and rpm give a different gear choice as the throttle flickers. The hysteresis is 1.04 up and 1.15 down, which is narrow for a car whose throttle moves in that range.
- The shift cooldown is 0.35 s. That is the shortest interval between shifts, so a choice that flips every half second gets through.
- Evidence: session `shifts_20261128_225245` (the newest one, 68 s) shows up and down shifts alternating every 0.35 to 0.7 s, for example up at 29.74 s, down at 30.85 s, up at 31.57 s, down at 32.03 s, up at 33.52 s. Across the batch, 355 of 908 shifts in `shifts_20261128_214728` are direction flips within 2 s. The signal log for that session has no rows in the 29 to 33 s window, so the throttle and rpm behind the flips are not yet checked.

**Planned fix (after the trail-circle batch has finished, because the driver is read at the start of each session):**
1. One chooser per state: when `gear_opt` is on, the fallback block does not shift on the road.
2. Remove the throttle-dependent scale (the 1.04 or 1.0 switch) so the gear choice depends only on speed and rpm, and widen the hysteresis so an upshift and a downshift cannot both win inside one band.
3. A minimum hold between shifts of about 1.5 s on the road, so the choice can settle.
4. Off the road (as in the section above): first gear, held, with the throttle set from the rpm at about 65 percent of the limit.
5. Verify on the logs first: count the flips within 2 s before and after the change, on the same layout, with a paired run.

## Fast corners without braking: the car runs wide under power (user report, 2026-11-28; logs 220033, 222229, 175731)

**Report:** in a fast corner that needs no braking (a throttle modulation, no downshift), the car does not steer enough towards the track and goes off. The user suggests lifting slightly to keep the steering effective.

**What the logs show (the same bend at x −873 to −883, z 182 to 204, lap 1 to 3, speed 45 to 51 m/s at entry):**
1. **Full throttle on entry.** Duty is 1.00 when the car is 0.5 to 1 s from the excursion, the steering is still −0.3 to −0.4.
2. **Rear grip goes first.** Rear grip falls to about 0.0 to 0.5 within 0.5 s, and the driven-wheel slip control then cuts the duty to 0.25 to 0.30 for the rest of the excursion. So the throttle is cut by the slip control, not lifted by the driver.
3. **Front grip also drops to zero within the same 1 s,** while the car is still at 45 to 50 m/s. The steering then saturates at −1.00 for 2 to 3 s (the designed law winds to full lock, as in the 640 m stall).
4. **The heading error grows** from about −10° to −25° and the lateral error grows to −10 to −20 m. The car is pushed wide and does not recover.
5. **The excursion starts with power on, not with a lift.** Each of the five episodes has duty 1.00 at onset.

**What this says (established from the logs, not yet tested):**
- The primary loss is in the rear axle under power (rear grip to zero), which the slip control handles late and crudely. That is the same power-on mechanism the user suspected.
- The front grip also drops at the same time, so the steering cannot pull the car back. Lifting would shift load forward and could restore front grip, which is the user's hypothesis. The logs do not yet show whether the front grip recovers if the throttle is lifted at onset.
- The full-lock steering is a symptom: the designed law commands more steering as the heading error grows, with no grip signal, so it saturates when the front has nothing.

**Pre-registered test to run next (not yet run):** a throttle-lift rule for fast corners. When rear grip falls below 0.6 under power at more than 35 m/s, the duty is lifted to 0.5 for 0.5 s (a lift, not the slip cut). Arm A: current. Arm B: the lift rule. Stop rule: arm B stops or leaves the road in its first pair. Measure: front grip and steering at onset, lateral error, time at full lock.

### The corner-lift option exists (2026-11-28, `--corner-lift`, off by default)

The throttle-lift test pre-registered above is now runnable: `--corner-lift` caps the throttle at `--corner-lift-duty` (0.5) for `--corner-lift-hold` (0.5 s) when the lowest wheel grip falls below `--corner-lift-grip` (0.6) above `--corner-lift-speed` (35 m/s), off the brake. Arm B of the test is the designed Imola settings plus `--corner-lift`. Not yet run in the game; the trigger values are the pre-registration's, not tuned. A trigger on the lowest of all four wheels (not only the rear) was chosen because front and rear grip fall within the same second in the logged episodes.

### Result: the corner lift (`paired_cornerlift.jsonl`, 2026-11-28 to 29, models `designed-nolift` and `designed`, three sessions each, three laps, driver commit `1bb4a20` or later)

- **The fast bend near 32 s (x −880, z 190), lap 1:** the largest lateral error between 28 and 38 s was 14.6, 13.4 and 21.2 m without the lift, and 11.6, 6.0 and 5.3 m with it. The ranges do not overlap, and the lift's worst is below the no-lift best. The mean falls from 16.4 to 7.6 m. Front grip still reached 0.00 in every session, so the lift reduces the excursion but does not keep the front tyres on the road.
- **The 640 m stall is untouched:** five of six sessions ended in the stall zone (x 626 to 668, z 437 to 450), three of three without the lift and two of three with it. The sixth (`designed_2`) stopped at x −1031, z −337 after 96 s, a different place, and is the one with the smallest 32 s excursion. Time to stall: 314, 542, 332 s without the lift; 160, 96, 619 s with it.
- **Reading:** a suggestive effect on the fast-corner excursion (n = 3 per model, non-overlapping ranges, not a significance test), and no effect on the 640 m stall, which is a different mechanism (turn-in speed, see Step C). The lift stays on, as it is the user's reported problem, and the stall is now the first thing to fix: it ended five of six sessions.
- **Not established:** whether the lift acted as designed in those sessions. The duty minimum was 0.25 to 0.30 in five of six, which is the wheel-slip control's floor, so the lift (0.5) cannot be told apart from it in this log. A log column for the lift trigger would settle that.
