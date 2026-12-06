# Vehicle identification for the `horizon` model (2026-12-05)

Sources: `docs/third-model-plan.md` ("Step 1 result"), `scripts/gtr2-vehicle-id.py`, `scripts/gtr2_driving/horizon/`. Offline, from signal
logs of Imola with the Maserati; no game run.

## What the fitted model does
- Fact: single-track model, one curve per axle, measured loads, fitted on 24 logs and tested on 14 later ones: 1.0 s ahead the median
  position error is 0.27 m (p95 0.81), yaw rate 0.72 deg/s, sideslip 0.13 deg; holding the start values gives 2.57 m, 6.65, 0.79.
- Fact: logged total lateral wheel force over lateral acceleration gives a mass of 1274 kg (R2 0.975).
- Fact: axle load: front 5283 + 1.014 v^2 N, rear 7254 + 1.476 v^2 N, with a small term in forward acceleration (rms 1.4 and 1.7 kN).

## What it does not do
- Fact: it does not foresee slides: 0 of 74 recorded onsets after refinement. The force-only fit finds 33 but also slides in 915 of 4831
  calm windows. Scratch variants (inertia fixed, a yaw damping term, weighted slide windows) found at most 23 of 74.
- Fact: 46 of the 74 onsets begin at or beyond a boundary line. Fit dates hold only 250 rows with rear slip over 10 deg.
- Unknown: whether more high-slip data, a differential or aligning-moment term, or surface knowledge is what is missing.

## The full-rate log (step 0, one 3-lap session, clean, 2026-12-05)
- Fact: `--follower horizon` drives as `designed` and writes one row per loop (23.4 ms median); loop period unchanged.
- Fact: sideslip from local velocity agrees with the corrected column to 0.04 deg; the logged column is 1.29 deg off in turns.
- Fact: plugin fields verified live: rotation rate y is the yaw rate (offset 212), the game's steering, throttle and brake inputs
  (offset 260) equal the axes sent, speed (236). Offset 0 is a 0.5 s timer. Advance between reads is a multiple of 2.5 ms.

## Steering angle and step 2 preparation (2026-12-05)
- Fact: car file lock 15 deg (default setting); fitted full-command angle 16.4 deg at 15 m/s falling to 2.8 at 70.
- Fact: lap-check runs until 2026-12-05, wheel included, set Speed Sensitive Steering 0.6 and Steer Ratio Speed 25; the profile holds 0.1.
- Decision (user, 2026-12-06): the setting is a driving aid and is off (both 0 from then on). This model was fitted on logs with it on: refit on logs from 2026-12-06 (`docs/third-model-plan.md`, "Speed sensitive steering off").
- Fact: `gtr2-explore.py` (slide provocation) is built and checked offline; never run.

## Pitfalls
- The `sideslip` column is biased in turns (chord against current heading); `horizon/logs.py` corrects it.
- Fitting only to simulation error flattens the rear tyre curve and inflates yaw inertia: good ordinary prediction, no slides.
- With the wheel device `--analog-slew` is not read: queue 80 tested nothing (correction in `docs/designed-follower-640m-stall.md`).
