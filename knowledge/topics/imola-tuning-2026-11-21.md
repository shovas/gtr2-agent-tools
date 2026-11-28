# Imola 4 tuning, zones, setup and brake feedforward (2026-11-21), and the re-prioritisation

Source: `docs/analog-driving.md`, lines 441 to 590 of 1065 (read 2026-11-28). Summaries; full text in the sections named.

## Results that were not levers (section "Imola 4, Maserati: `--dyn-grip` ... downward search", 2026-11-20 to 21)
- `--dyn-grip` (rear grip fraction below which the throttle is cut): 0.4 default, 0.3 and 0.1 same lap time; 0.05 loses clean laps. Not a lever.
- `--gm-down` (grip-map loss per slide): 0.02 default, 0.015 and 0.005 same lap time; 0.0025 loses clean laps. Not a lever.
- `--dyn-brake-slip`: 0.09, 0.10, 0.16 no effect on mean clean lap (122.35 s vs baselines 122.20 and 122.39 s).
- Fact: at a fixed push, the lap time is set by the push itself and the planned corner speed; the grip-map, slip and braking-map settings above did not move it.

## Line optimiser with the designed follower, live (sections 2026-11-20 and 2026-11-21)
- Rejected: `--line-opt --follower designed` (0 of 3 clean, 2.7 m rms cross-track error, largest offset 20.9 m). Events repeat at the same places. Needs a follower that tracks to well under a metre.

## Slow zones at the repeat track-limit spots (2026-11-20 to 21)
- Fact: the first prior zones at 440-560, 1040-1140 and 2440-2560 (factor 0.85) gave zero track-limit events in ten laps at push 1.17, costing about 0.4 s.
- Current Imola zones (after three rounds; the Imola entry in `track_params.json` holds them): `380-560 0.72`, `600-740 0.88`, `1040-1140 0.85`, `2080-2200 0.74`, `2440-2560 0.85`, `3760-3860 0.78`, `3880-4040 0.82`, `4440-4560 0.88`.
- Fact: with round-3 zones at push 1.30, clean laps rose from 3 of 12 (no zones) to 8 of 12. Normal live sessions with these zones: 118.20 s and 119.32 s best clean (9 of 10 clean each).
- Remaining events: corner at 2100 m, (-548, -448), kept failing (4 events, 11.6 s) even with the 0.74 zone.

## The push cliff and crashes (2026-11-21)
- Fact: the usable global push at Imola is about 1.26 to 1.30 with these settings. Above that, failures at the hairpin (lap distance 3900 to 4040 m, (556, 490)) and the start corner (about 492 m, (-718, 315)) dominate.
- Fact: a crash on lap 1 (push 1.18 from cold tyres) left the learned maps cautious for the rest of the session. The start push stays at the default (1.0); `--meta-start 1.18` was tried and reverted.

## `--gm-sev` (severity-scaled grip loss, opt-in, default off) (2026-11-21)
- One session at push 1.30 gave 118.62 s clean. A repeat with the step capped at 0.04 gave 123.47 s best. At equal push the severity-scaled loss makes laps 1 to 2 s slower. Stays off. `--meta-step-max` now defaults to 0.04.

## Wheel-slip (`dyn`) statistics (2026-11-21)
- The wheel-slip control cuts the throttle 7.4% of the time and the brake 29.5% (10-lap session).

## Setup experiments (paused by the user on 2026-11-21; findings for the Maserati MC12 with Pirelli GTSET2 at Imola 4 only)
- The game builds the session setup from the car's `.hdc` defaults (`MC12_Pirelli.hdc`), not from `Monza.svm`. Defaults: Medium compound (`FrontTireCompoundSetting=1`, `RearTireCompoundSetting=1`), fuel setting 49 (50 litres), camber 17 (front) and 25 (rear), pressure 50 and 55. Backup: `MC12_Pirelli_hdc_BAK_261121_SETUP`.
- Compound: Soft (setting 0) against Medium gave about the same lap time at a fixed push (mean 122.28 s against 122.36 s). Soft tyres lost their pace after about four laps in two sessions, so Soft is judged on its first 3 or 4 laps.
- Fuel: about 4 litres a lap at this pace. A 25-litre session ran dry on lap 7.
- Pressure (Soft, 30 litres, push 1.30): 40/45 about 0.55 s slower than default; 60/65 about equal to slightly faster on the clean laps. Only 60/65 and 70/75 were queued next. The tyre file gives an optimum flat-patch pressure about 187 kPa at 4000 N.
- Result: Soft tyres with 30 litres at push 1.30 gave 116.91 s best clean (4 of 6 clean), the best clean lap so far at that date. The push limit was unchanged with Soft and lighter fuel: the limit is set corner by corner, not by overall grip.
- Tyre temperature was 69 to 76 C against a 90 C optimum; the setup was not tuned for temperature.

## Racecraft observations (2026-11-21, user watching the car)
- Fact: on a straight, two wheels ran on grass for 50 to 100 m instead of moving across the track to set up the next right-hander (footprint margins 0.7 to 1.8 m beyond the line on the best lap at 118.2 s). Not an unclean lap under the geometric rule.
- Fact: some corners were taken in first gear at minima of 12.6 and 13.0 m/s (3124 m and 4558 m). In 1st gear below about 17 m/s; the cure is the apex speed, not the gear logic.
- Brainstormed (ordered, none done yet): the game's own racing line (`--dry-line`); larger line margin; smaller `--line-pin`; a corner-aware line shape; bisecting each zone factor; brake and throttle controller tuning.
- Rejected: `--dry-line` at push 1.2 with zones (0 of 5 clean, 138 to 165 s). The follower cannot drive that line.

## Brake feedforward (`--brake-ff`, opt-in, default 0) (2026-11-21)
- Fact: the proportional brake (gain 0.45, deadband 0.3) lags along braking ramps: 2 to 3 m/s over the plan while braking, and 31 to 43% of braking samples more than 3 m/s over.
- Tested at push 1.2 (baseline mean 123.82 s): share 0.15 gave 123.78 s (no loss, overspeed down to 11%); 0.3 gave about 2 s slower; 0.5 gave about 4 s slower (over-braking; the planned-speed derivative is noisy).
- At push 1.30 with round-3 zones, share 0.15 cost 1.5 to 2 s per clean lap and cut clean laps from 8 of 12 to 6 of 12. Dropped; default stays 0.
- Next queued: a tighter proportional brake (`--brake-gain` 0.8 and 1.2 with `--brake-deadband` 0.1) at push 1.2.

## Re-prioritisation (2026-11-21, user)
- Ranked: (1) brake control and corner entry; (2) corner mid, exit and throttle, shifts; (3) line and racecraft; (4) steering lag, gains, look-ahead; (5) reaction times and input realism; (6) slow zones and grip map; (7) setup. Setup tuning paused; the car is back on the original defaults.
- Measuring method from then on: fixed push 1.2, 6 laps, mean of clean lap times over laps 2 to 6, plus the entry overspeed against the plan from the signal log.
- Baseline with the current zones at push 1.2: mean 123.82 s, best 121.76 s.
