# Ledger of tries (plan M, rapid experiments)

One line per try, failures too, newest last (`docs/plan-m-rapid-experiments.md`). *Gain*: seconds at the lever's places, B against A, plus = faster. Attempts: best clean lap.

| Date, block | Lever and amount | Places (m) | Counted laps | Gain and error (s) | Rest of the lap (s) | Best clean lap | Verdict |
|---|---|---|---|---|---|---|---|
| 2026-12-23, warmth test (events 143228, 152339) | warmth scale on, whole sessions | the lap | 9 and 9 | best laps +0.012 (0.056) | - | 1:45.729 | **out:** not faster by more than its error; it is for the race's cold first lap |
| 2026-12-23, block 162240 | nothing (A and B the same), check of the lap switch | all braking zones | 5 | -0.102 (0.033) | -0.142 (0.055) | 1:45.556 on 28 L | the switch does nothing by itself; 2nd instead of 3rd gear at 3885 m on two of the A laps made the difference (0.12 s a lap) |
| the same | brake preview 0.11 to 0.08 s | all braking zones | 5 | +0.040 (0.033) | -0.019 (0.055) | 1:45.848 | in between: repeat |
| the same | turn-in braking 0.5 to 0.6 | all braking zones | 5 | +0.051 (0.033) | -0.113 (0.055) | 1:45.958 | by the rule: drop (the rest of the lap, 3000 m in 3rd gear on lap 7). Repeated once all the same, on top of the mended gears, because at its main place, 2500 to 2750 m, it won 0.09 s on two laps of three |
| the same | gear stay driven, not read | whole attempts, 3000 to 3500 m and the lap | 4 and 4 fast laps | best laps **+0.414** (0.065) | - | **1:45.459** | **follow: into the challenger** |
| the same | downshift gain asked 0.012 to 0.008 s, on top of the gear stay | whole attempts, 3650 to 4350 m and the lap | 2 and 4 fast laps | best laps +0.439 (0.065) against `optimum-m1`, +0.025 (0.065) against the gear stay alone | - | 1:45.491 | **follow:** 2nd at 3885 m on every lap, as intended; the first challenger already took it on most |
| the same | turn-in braking 0.5 to 0.6, repeated on top of both gears | all braking zones | 5, with the first session 10 | +0.191; both sessions **+0.121 (0.023)** | -0.019; both -0.066 (0.039) | **1:45.329, a new record** (28 L session, 11 L left) | **follow.** By zone, both sessions: 2400-2700 +0.088, 4350-4750 +0.026, 1350-1560 +0.019, 290-560 +0.011; 2970-3250 **-0.029** |
| the same | brake preview 0.11 to 0.08 s, repeated on top of both gears | all braking zones | 5, with the first session 10 | +0.034; both sessions +0.037 (0.023) | +0.040; both +0.011 (0.039) | 1:45.525 | **drop:** still in between after the repeat |
| the same | turn-in braking 0.6, whole attempts, on top of both gears | the lap | 2 and 4 fast laps on 15 L | best laps +0.603 (0.065) against `optimum-m1`, +0.164 (0.065) against both gears without it | - | **1:45.316, a new record** (15 L) | in the challenger |
| the same | turn-in braking 0.6 to 0.7 | all braking zones | 5 | +0.228 (0.033); a slide at 3140 m on one A lap gave about half of it, without that lap +0.11 | +0.035 (0.055) | 1:45.359 | **follow**, but not everywhere: 2400-2700 +0.096, 3140 +0.104 (the slide), 4350-4750 +0.050, 1000-1250 **-0.051** on both B laps |
| the same | turn-in braking 0.7 only where practice did not find speed costly, whole attempts, on top of both gears | the lap | 2 and 4 fast laps on 15 L, 3 on 18 L | best laps +0.780 (0.065) against `optimum-m1`, +0.178 (0.065) against 0.6 everywhere | - | **1:45.134, a new record** (15 L) | **in the challenger.** All seven counted laps of its three attempts between 1:45.13 and 1:45.27 |
| the same | turn-in braking 0.7 to 0.8 (where learned) | all braking zones | 5 | -0.150 (0.033) | -0.322 (0.055) | 1:45.266 (an A lap) | **drop, the gain has run out:** 290-560 -0.032, 2400-2700 -0.058 with a slide of half a second after it. 0.7 stays |
| 2026-12-23, block 210321 | braking onset 0.9 to 0.95 (`--optimum-accel-law`) | all braking zones | 5 | -0.041 (0.033) | -0.053 (0.055) | 1:45.390 (an A lap) | **drop:** not faster |
| the same | no deeper braking into a turn that follows straight on an opposite one (`--optimum-brake-keep-turn 20`), whole attempts | 1000-1420, 2950-3500 and the lap | 4 fast laps, against 10 of the challenger without it | 1000-1420 **+0.177 (0.025)**, 3110-3500 **+0.097 (0.021)**, 2950-3110 -0.008; best laps +0.285 (0.065) against the challenger without it, **+0.445 (0.065)** against `optimum-m1` | the other sections within 0.025 | **1:45.049, a new record** (15 L) | **in the challenger.** Both places had been named before; the lowest speed at 1220 m is back |

## Planned before driving

| Lever | Why (measured offline 2026-12-23) | Amounts | Places (m) |
|---|---|---|---|
| Brake preview `--optimum-tau` 0.11 s | the car runs 0.3 to 0.9 m/s under its own plan in 9 of 10 braking zones, 0.27 s a lap | 0.08, then 0.05 | every braking zone: 290-560 1000-1250 1350-1560 1950-2200 2400-2700 2970-3250 3680-4060 4350-4750 |
| Turn-in braking `--optimum-brake-keep-lat` 0.5 | the plan keeps the old, slower speeds wherever the car already corners a little; at the last corner that makes it brake twice (0.66, 0.16, 0.85 of brake at 4380, 4400, 4440 m), 2.2 m/s under plan in between | 0.6 (0.23 s on paper), then 0.7 | the same |
| Gear stay driven, not read `--optimum-gear-stay-drive` (added 17:18, during block 162240) | the best practice so far plans 26.1 m/s at the 3140 m corner; there the 1.3 s rule tips, and `optimum-m1` took 3rd in two of three sessions (never in 33 sessions at 24.7 to 25.7 m/s). 3rd costs about 0.2 s a lap | on | whole attempts: 3000-3500 and the lap |
| Downshift gain asked `--optimum-gear-corner-predict` 0.012 s (added 18:36) | the driver predicts 0.010 to 0.018 s for 2nd at the 3885 m corner; measured 0.166 s (error 0.003, two sessions with both gears; 0.12 s in the check session). Predicted gain falls as practice learns more speed, so it drops 2nd just when practice was good | 0.008 | whole attempts: 3650-4350 and the lap |
| Braking onset `--optimum-accel-law` 0.9 (for block 2) | the challenger still brakes under its plan: 0.37 s a lap, most at 4375 to 4525 m (0.08) and 3110 to 3145 m (0.08). Rejected in plan 12 for the race on worn tyres; one or two laps are another matter | 0.95 | the braking zones |
| Turn-in braking only where practice did not find speed costly `--optimum-brake-keep-learned` (added 20:19) | at 0.7 the 1175 m corner lost on both laps; there, at 2095 and 4005 m, this practice had learned multipliers under 1: more speed costs time. A rule from the event's own learning, not a list of corners | with 0.7, then 0.8 | whole attempts; the braking zones |
| No deeper turn-in braking where the car goes from one turn straight into the opposite one `--optimum-brake-keep-turn` (added 22:20, during block 210321) | on the second practice the challenger lost 0.17 s (error 0.02) at 1125 to 1375 m against `optimum-m1` on the same practice (lowest speed 33.3 against 35.8 m/s): this practice found no corner where speed was costly, so the deeper braking acted at 1175 m too, arrived 1 m/s faster at the change of direction at 1130 m and ran wide. The plan's lateral acceleration changes there at 33 m/s3, at 3115 m at 25, in every other braking zone at 18 or less | 20 m/s3 | whole attempts: 1000-1420, 2950-3500 and the lap |

Looked at and dropped without driving: the wide lift judged by the room left (`--optimum-wide-room`): where it lifts with grip to spare (720, 1225 m) the edge is 0.4 to 1 m away.

## Attempts by block (best clean lap of each)

| Block | `optimum-m1` | Challenger | Challenger minus m1 |
|---|---|---|---|
| 162240 | 15 L: 1:46.034, 1:45.828; 18 L: 1:45.950, 1:45.959 (3rd gear at 3140 m in all four) | gear stay driven, 15 L: 1:45.459, 1:45.574; 18 L: 1:45.639. Both gears, 15 L: 1:45.493, 1:45.491; 18 L: 1:45.448. Both gears and turn-in 0.6, 15 L: **1:45.316**, 1:45.341; 18 L: 1:45.339. Both gears and turn-in 0.7 where learned, 15 L: 1:45.167, **1:45.134**; 18 L: 1:45.221 | -0.414, -0.439, -0.603 and **-0.780 s** on 15 L |
| 210321 | 15 L: 1:45.704, 1:45.424 (right gears on every lap) | as in the row above: 1:45.357, 1:45.452. With `--optimum-brake-keep-turn 20`: **1:45.049**, 1:45.188 | -0.160 and **-0.445 s** |
