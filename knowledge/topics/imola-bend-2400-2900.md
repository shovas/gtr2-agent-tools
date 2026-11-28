# Imola 2400 to 2900 m: the bend investigation (2026-11-25 to 26)

Source: `docs/imola-slow-corner-2400-2900.md`, all 149 lines (read 2026-11-28). The file is the "do not repeat" list for this section. Evidence levels: most results are one or two sessions; differences of 0.3 to 0.5 s are within session noise.

## Reference numbers
- Confirmed baseline (committed entry) at the time: best clean 1:52.98 (two sessions); control on 2026-11-25 best clean 1:54.07, 2400 to 2900 m loss 2.04 s.
- AI lap at the time: 1:46.9 to 1:48.6 (its corner speeds are a pointer, not a limit).

## The causal chain in the control log (lap 12)
- Fact: brake drops to 0.00 and throttle to 1.00 in one sample at 2467 m, 36 m/s, mid-bend (target 41.6 m/s). The yaw rate rises to 16 to 41 deg/s and sideslip to -2.5 to -4.7 deg; the rear steps out.
- Fact: the planned rise after the apex (41 to 59 m/s, falling back at 2529 m) is the corner window looking past the apex, not an error.
- Fact: a downshift 3 to 2 at 2538 to 2597 m, braking again at 2552 m, minimum 17.4 m/s with lateral error -4.6 m. The largest single 100 m loss (0.85 s) is at 2600 m.
- Fact: the throttle law is `duty = throttle-base + throttle-gain × (target − speed)`, clipped. With base 0.65 and gain 0.5, a 2 m/s deficit is full throttle.

## Experiments (sessions, result, verdict)
| # | Change | Result | Verdict |
|---|---|---|---|
| 1 | Throttle cap `--throttle-circle 12` | stalled on lap 1 at 1165 m in two of two runs | rejected (option off) |
| 2 | Curvature window 20 to 30 m | laps 114.5 to 116.4; section 2.04 to 1.86 s; 4500 to 4800 m rose to 1.59 s | rejected |
| 3 | Throttle gain 0.5 to 0.25 | best clean 1:52.73 to 1:54.53 (mean 1:53.38); section 1.71 to 1.94 s | not adopted (later a candidate, see the competition topic) |
| 4 | Throttle base 0.65 to 0.5 | 8 of 12 clean, best 1:53.40 | rejected |
| 5 | Yaw-rise drive cut `--yaw-rise-cut 1.0` | best 1:58.08; section 3.52 s | rejected |

## What this says (from the source)
- The throttle is not the whole story: each throttle-side change either stalled the car at 1165 m or moved the section by less than the session noise.
- The loss is spread across the brake release, the rotation at 2470 to 2500 m, the downshift and re-brake at 2552 m, and the lateral error (to -4.6 m).
- The first-lap stall at about 1165 m is a known first-lap event (8 of 14 earlier sessions). It is a first-lap effect, not evidence about the section.

## Follower alternatives (tested before; do not repeat without a new reason)
- Stanley spun on the out lap (430 m) and at 1150 and 1171 m. Designed had 9 to 14 track-limit events and 2.97 m rms in one run.

## The designed follower's full-lock saturation (2026-11-25)
- Fact (arithmetic at the logged state, 46 m/s, heading error −23 degrees): the designed command is `a·ψ/g + b·lat/g` with a = 0.127, b = 0.0018 and g = steer_gain(46 m/s) = 0.058. The heading term alone is −0.88: the wheel saturates at a heading error of about 25 degrees at speed. The lateral error is not what drives it.
- Tested, not adopted: `--designed-cap 0.4` above 35 m/s (removed the full-lock step, but the car lost grip at 650 to 670 m; laps 1 and 2 far slower); the cap at all speeds (worse: stopped on the out lap); `--designed-curve 1.0` (the speed-curve limit: no effect at 1.0, a crash at start-up fixed first, and the car stalled at 642 m).
- Offline: a heading-error cap on pursuit costs far more tracking (cap 15 degrees: 8.9 m rms against 1.95). Delay-compensated aim (TAU 0.1 to 0.3 s): worse at every delay (the aim point already leads the car).
- Offline sweep of look-ahead and steering gain: the best is look-ahead 1.2 with a gain scale 1.25 to 1.3 (cross-track rms 1.76 m; default 1.95). The entry already sits on that plateau.

## Bend spin: what separates the spin laps (paired records, 2026-11-26)
- Not the grip drop: front grip falls to 0.4 to 0.5 and yaw rises to about 30 deg/s in spin and non-spin laps alike.
- Entry speed is a risk factor only: of 13 bend laps at 50 m/s or more, 2 spun; of 53 below 50 m/s, none did. Several non-spin laps were also fast.
- After the trigger the spin is a grip failure: the spin lap holds about 45 m/s through the bend with the front grip near 0.4.
- Brake release point: spin laps release at z −116 at 44.8 m/s; clean laps at z −109 at 40.5 m/s. Split at 44 m/s (chosen after looking): 3 spins in 31 laps above, 2 in 126 below, one-sided p 0.053. Correlated with entry speed; not separated.

## Entry-speed tests (frozen plan, four pairs, 2026-11-26)
- +5 m/s over 2390 to 2440 m: arm A 0 of 32 bend laps spun; arm B 1 of 32. Not a difference.
- +8 m/s: arm A 0 of 30 bend laps; arm B 2 of 32 (6% per bend lap), at entries of 52.4 and 53.9 m/s, where the faster laps of the same session did not spin. One-sided Fisher p about 0.26: not significant.
- Conclusion: entry speed raises the odds at most modestly; the decisive factor is something else in the lap (braking profile or steering at turn-in).

## Brake-release test (mid-bend target 4 m/s lower over 2440 to 2475 m, 2026-11-26)
- The cut binds (achieved speed at z −130: 43.8 against 39.5 m/s). Lap times 130.04 and 130.09 s in the first pair; 129.93 and 130.12 s in the second (difference 0.19 s, under the 0.2 s rule). No spin in four sessions. Stopped by its rule; sessions 5 to 8 not run. No effect at lap-time resolution, which is not proof of no effect on spins.

## Caveats the source states
- Two spins in 13 fast laps is not a statistic; the bend spin rate is under 10% per bend lap in every arm tested, so separating 5% from 15% needs about 60 bend laps per arm.
- Lap-time comparisons are only within the same plan family (the frozen-plan family ran about 130 s, slower than the 125 to 127 s of other designed sessions).
