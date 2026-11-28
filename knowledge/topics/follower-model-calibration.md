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
