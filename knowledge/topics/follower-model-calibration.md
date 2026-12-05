# Follower redesign: model calibration, the sideslip mismatch, and the 642 m stall chain (2026-11-25)

Source: `docs/follower-redesign-plan.md`, lines 1 to 110 of about 300 (read 2026-11-28; remaining lines pending in this pass). The plan is a plan: nothing in `scripts/` implements it.

## Why the current follower is the limit (plan, section 1)
- Fact: pursuit tracks the line to 1.95 m rms in the simulator and 1.7 to 1.9 m in the game; at its best gain it is at a plateau (1.76 m offline).
- Fact: any change that widens a slow-corner line, or reduces the steering near a bend, has spun the car or sent it over the edge. Capping the heading error costs more tracking than the spins it prevents (15 degrees: 8.9 m rms, offline).
- Fact: stanley spins on the out lap; designed saturates at full lock when the heading error is large (about 25 degrees at 46 m/s, about 60 degrees at 25 m/s); capping the command moves the failure.
- Planned direction: predict the car over 0.5 to 1.0 s with its own steering lag and choose steering that keeps the four tyres inside the boundary and the lateral acceleration under one grip curve.

## Calibration (offline, from 12 signal logs, 2026-11-25)
- Fact: the game car's lateral acceleration p95 is 15 to 18 m/s² at every speed; maxima to 75 m/s² are spins and kerb strikes. The simulator's grip limit (12 m/s²) is below it, so the simulator understeers where the game does not.
- Fact: a single grip value does not fix the offline fit (grip 14 gives pursuit 1.54 m, below the game's 1.7 to 1.9 m). The simulator also lacks the rear-tyre loss the spin needs.
- Fact: the fitted car balance (`gtr2-model-fit.py`, 13:31 log, laps 1 to 3): front grip 0.80 (at its bound), rear grip 3.44, front stiffness 34.1, rear 40.4. The braking-window fit gives front grip 1.22, rear 2.94, max braking 8.6 m/s² (the game brakes at 12 to 16 m/s²). The cornering-window fit gives front 0.82, rear 2.58. The fits disagree on the front grip: the balance is not identified.
- Fact: adding a downforce term changes on-road behaviour: coefficients 0.0012 to 0.0016 keep the car on the road for 40 s. No coefficient makes the model spin; the game's spin at about 640 m is not reproduced by either controller.
- Fact: the pedal from the signal log fed into the model reproduces the braking and not the spin.

## Sideslip (2026-11-25)
- Fact: straight-line check: on straights the logged sideslip is unbiased (median 0.00, range -0.3 to 0.4 degrees). In turns the sideslip has the opposite sign to the yaw rate in 99.5% of samples (a fixed convention).
- Fact: the model's steady sideslip stays between about -0.4 and +1.2 degrees for every rear stiffness tried; the car shows 4 to 5 degrees. The sideslip-weighted fit did not reach it (rms 1.77 degrees). The single-track model with these tyre curves cannot produce the car's steady sideslip. Decision recorded: step 1 of the plan is not complete.
- Fact: open loop, the cornering balance reproduces the yaw response's amplitude and timing (model -17, -20, -23 against logged -21, -22, -23 deg/s at 1.8 to 2.4 s).

## The 642 m stall: causal chain from the 14:03 log (2026-11-25, designed follower, lap 1)
Source: `signals_20261125_140358.csv`, read sample by sample from 341.0 to 345.2 s.
- 341.0 to 342.1 s: entry at 64 to 67 m/s, full throttle while the planned speed falls from 91 to 73 m/s.
- Yaw builds from 1 to 13 deg/s with steering of only 0.05 to 0.15; front grip use falls from 0.98 to 0.86.
- 342.2 to 343.4 s: braking is gated by the trail limiter (`--trail-circle` 18, scale sqrt(1 - (yaw x speed / 18)^2)). At 65 m/s the scale reaches zero at 15.6 deg/s yaw. The logged brake is 0 to 0.4 where 0.85 to 1.0 was asked; speed falls only 67.6 to 62.0 m/s in 1.2 s.
- 343.4 to 344.1 s: the pedal returns at 0.45 to 0.99 with the car 4 to 8 m/s faster than the plan, already yawing: sideslip swings from -4.9 to +4.9 degrees and yaw reverses to -19.6 deg/s.
- 344.8 to 346.9 s: heading error grows from -13 to -82 degrees while steering goes to full lock. The car stops 24 m off the line.
- Fact: the limiter is a real cut of the brake at this entry and explains the flicker, but it is not the only fault: the brake returned at 0.99 and the car still spun.

## The trail-floor test on the designed follower (2026-11-25)
- Test: `--trail-floor 0.5` (the brake never below half the pedal). Not valid: the run stopped at the pit exit before reaching 639 to 670 m, because the floor acts from 12 m/s on the pit chain. The control with `--trail-floor 0.0` stopped at 663 m, inside the known zone.
- Consequence: the limiter's role in the stall is not shown. Next test: the floor only above the pit speed, then a pair.
- Practical note recorded: the lap check writes its own profile values (Speed Sensitive Steering 0.6, Steer Ratio Speed 25) before every run; a run-changed game folder must be reverted with git before a comparison.

## Designed versus pursuit through the bend (2026-11-25, `docs/follower-redesign-plan.md` lines 111 to 210)
- Fact: matched by position, designed and pursuit runs are the same to about x 454. The designed run carries speed into the sweeping bend at 409 to 504 m; pursuit brakes earlier and enters about 10 m/s slower.
- Fact: earlier braking (`--brake-plan-share 0.85`) let the designed follower pass the 640 m zone (five laps). The 640 m stall is at lap distance about **3936 m** (x 642, z 439), not 640 m as first written.
- Fact: the spin at the 2570 m bend (lap distance about 2570, x -524 to -486, z -31 to -6) is a different problem from the 640 m stall.
- Fact: zone braking (0.6 at 2300 to 2800 m) spun the car at lap 8 in the same bend: braking into the bend is not the lever.
- Fact: the designed follower steers 0.43 with heading error 12.7 degrees at the bend entry (its heading is measured at the nearest waypoint, which lags at a bend entry). Pursuit measures against an aim point 60 m ahead and steers 0.04 to 0.17.
- **Heading measured 8 m ahead** (`--st-head-ahead 8`, earlier-braking base): the bend entry changed as predicted (heading 2 to 3 degrees, steering 0.05 to 0.08), and the car passed the spin bend on every lap (five laps). Laps 129 to 144 s (slower than pursuit's 117 to 120 s). Not a lap-time gain on its own.
- Fact: a lower lateral prior (`--live-lat 13` against 16) made the laps steadier and slower but did not stop the bend spin. Rejected for that bend.
- Fact: every lap has the same turn-in at about x -555, z -110. The spin happens when the front tyres saturate: the front grip falls from about 0.9 to 0.4 to 0.6 in 0.3 s; the rear stays at 0.8 to 0.98 until the snap.
- Fact: the pit-exit stop at x -1015, z -285 (lap 5 of the heading test) is a corner-exit excursion: the live planner's target jumped from 52 to 127 m/s at 731 s while the steering was still full, so the throttle went to full during a corner still curving. A separate problem; the pit-exit stalls at x -992 to -1165 recur in other logs.

## Front-grip steering limit `--fgrip-steer 0.9` (2026-11-25)
- Version 1 (proportional, all steering scaled by front grip over 0.9): spun on lap 1 (the limit cut counter-steer). Rejected.
- Version 2 (directional: only steering that adds to the rotation): one clean eight-lap session, then a spin on lap 3 in the repeat. Then a paired test of eight sessions (four control, four treatment): control 0 of 4 sessions with a bend spin; treatment 2 of 4 (Fisher p about 0.5). **Rejected**; the option stays in the tool, off by default.
- Fact: the spin rate in the bend varies between sessions with the same settings (control peaks 84 to 107 deg/s in one set, 133 deg/s in another): any bend comparison needs at least four sessions per arm.

## Turn-in demand against the front-tyre margin (2026-11-25)
- Fact: at the first turn-in in the 2570 m bend the demand is the same in every log (steering 0.26 to 0.31, heading error 10 to 12 degrees, speed 30 to 38 m/s). The difference is the front grip in the next 0.6 s: 0.35 to 0.41 in sessions that spun or came close, about 0.75 in sessions that held.

## The provoking setting: a test bed for the bend spin (2026-11-25 to 26, lines 211 to 256)
- Fact: the "provoking setting" is braking share 1.0 in 2300 to 2800 m (heading 8 m ahead). It spins the 2570 m bend in three of four sessions (control 0 of 4 at share 0.85). Fisher one-sided p about 0.07. Used as the test bed for later bend fixes.
- Tested on that bed, all not adopted:
  - `--fgrip-steer 0.9` (directional): 3 of 8 treatment sessions with a bend spin, about 7% per bend lap against about 11% for the control (not significant).
  - Heading 16 m ahead (`--st-head-ahead 16`): two bend spins in four sessions, plus an early stall at 640 m. Heading 8 m stays.
  - Zone braking share 0.6 at 2300 to 2800 m: about 17% per bend lap (two spins in four sessions) and two early stalls at 640 m. Lower entry speed does not reduce the turn-in spin.
- Paired run 2 through `gtr2-paired.py` (six sessions): arm A (provoking) 2 spins in 5 sessions with bend logs (34 bend laps); arm B (frozen plan from 181941) 0 in 4 (32 bend laps). Below the eight sessions per arm the decision needs.
- Consequence recorded in the plan: the turn-in front-tyre margin is the mechanism, but a steering-side limit does not remove it reliably; the next lever is the turn-in demand itself, tested on the provoking setting with eight sessions per arm.
- Status at the end of this plan file: "Not started in code" (the step 1 calibration remained open; the step 2 offline MPC prototype was not built).

## Correction (2026-12-05)
- Fact (code): the logged `sideslip` is chord direction from the previous row minus the current heading, so it reads low in turns by about yaw rate x half the row interval. The straight-line check above could not detect it. Part of the 4 to 5 degree gap is therefore measurement (inference).
- Fact (offline, 2026-12-05): per-wheel force and load columns, unused by the earlier fits, give smooth saturating axle curves; not yet a prediction test. See `docs/third-model-plan.md`.
