# Ledger of tries (plan M, rapid experiments)

One line per try, failures too, newest last (`docs/plan-m-rapid-experiments.md`). *Gain*: seconds at the lever's places, B against A, plus = faster. Attempts: best clean lap.

| Date, block | Lever and amount | Places (m) | Counted laps | Gain and error (s) | Rest of the lap (s) | Best clean lap | Verdict |
|---|---|---|---|---|---|---|---|
| 2026-12-23, warmth test (events 143228, 152339) | warmth scale on, whole sessions | the lap | 9 and 9 | best laps +0.012 (0.056) | - | 1:45.729 | **out:** not faster by more than its error; it is for the race's cold first lap |

## Planned before driving

| Lever | Why (measured offline 2026-12-23) | Amounts | Places (m) |
|---|---|---|---|
| Brake preview `--optimum-tau` 0.11 s | the car runs 0.3 to 0.9 m/s under its own plan in 9 of 10 braking zones, 0.27 s a lap | 0.08, then 0.05 | every braking zone: 290-560 1000-1250 1350-1560 1950-2200 2400-2700 2970-3250 3680-4060 4350-4750 |
| Turn-in braking `--optimum-brake-keep-lat` 0.5 | the plan keeps the old, slower speeds wherever the car already corners a little; at the last corner that makes it brake twice (0.66, 0.16, 0.85 of brake at 4380, 4400, 4440 m), 2.2 m/s under plan in between | 0.6 (0.23 s on paper), then 0.7 | the same |
| Gear stay driven, not read `--optimum-gear-stay-drive` (added 17:18, during block 162240) | the best practice so far plans 26.1 m/s at the 3140 m corner; there the 1.3 s rule tips, and `optimum-m1` took 3rd in two of three sessions (never in 33 sessions at 24.7 to 25.7 m/s). 3rd costs about 0.2 s a lap | on | whole attempts: 3000-3500 and the lap |

Looked at and dropped without driving: the wide lift judged by the room left (`--optimum-wide-room`): where it lifts with grip to spare (720, 1225 m) the edge is 0.4 to 1 m away.

## Attempts by block (best clean lap of each)

| Block | `optimum-m1` | Challenger | Challenger minus m1 |
|---|---|---|---|
