# Imola 4, no aids: progress from 2026-11-22 to 2026-11-23 (autopilot benchmark, learned line, clean sessions)

Source: `docs/analog-driving.md`, lines 741 to 890 of 1065 (read 2026-11-28). Times are m:ss.s where the source gives them in that format; the source's own seconds are kept where it uses them.

## Environment (absolute requirements in the repository)
- Simulation mode, every driver aid off, corner and pit-spot markers off (setup `ENVIRONMENT`, lap-runner profile, game-folder profile). No fixed slow zones in the Imola entry (the user's rule). Human-like steering and pedal inputs unchanged.

## Benchmark: the game's own autopilot (2026-11-23 12:51 and 13:00)
- Fact: `scripts/gtr2-ai-benchmark.py` drives the game's Race Weekend autopilot (3 laps). Result: best lap 1:48.565 (108.57 s) with the Maserati MC12 on Imola 4; a second run 1:48.258. Target is about 1:50.8.
- Fact: `scripts/gtr2-compare-laps.py` compares two laps per 100 m. Our losses are in the slow corners and the braking zones before them (3000 m +1.03 s, 4500 m +0.94 s, 400 m +0.84 s and others, each 0.6 to 1.0 s); fast stretches are equal.
- Fact: the AI corners at p90 16 to 18 m/s², p98 20 m/s² at 20 to 40 m/s; our planner used 13 at that time.
- Fact: the AI takes 1.5 to 2.5 times our path radius on the same AIW line, sweeping -6 m to +6 m across the slow corners (it uses the whole road and kerbs) and holding the line with almost no lag. Our pursuit follower tracks to about 1.8 m rms.

## What raised the planner's grip (2026-11-23 14:10)
- Accepted: `--live-lat 16` with `--meta-start 1.0` on the zoned line: best clean 117.74 s (9 of 10 clean), first lap clean. Unclean laps come once the push passes about 1.1.
- Rejected: `--live-lat 14` (spins), `--dry-line` (5 to 9 track-limit events per lap, 123.6 to 124.7 s), `--line-opt-margin 1.0` (no better), added zones at 300-520 m (1 track-limit event each lap) and 2450-2750 m (no better than the committed zones).
- Rejected: `--follower designed` again (143 to 175 s with 9 to 14 track-limit events a lap, rms 2.97 m), although the calibrated simulator predicted it best. The simulator is not predictive for the designed follower (no kerbs, no aero loading at the fast chicane, speed-dependent steering table). Pure pursuit stays.

## Iterative learning of the line (`--ilc GAIN`, 2026-11-23 16:10)
- Built: after each clean lap the aim point at every 10 m of the lap moves by GAIN times the mean sideways error there (against the unshifted line), clamped to `--ilc-max` and decayed by `--ilc-keep` per lap. Needs `--session-laps`.
- Fact: the first version (cap 3.0 m, no decay) gave 1:56.05 on the best good lap but the shifts sat at the cap in some bins and the car stopped on kerbs in one session. Fixes: cap 2.5 m (`--ilc-max 2.5`), decay 0.85 per lap, and the anti-stall only with the throttle under 0.5.
- Committed entry (`--ilc 0.5 --ilc-max 2.5 --meta-max 1.10 --stall-rpm 2000`): 1:56.6 best clean, 9 of 10 clean. Typical clean lap 1:57.0 to 1:57.5 against 1:58.7 to 1:59.5 without the learning (about 1.5 to 2 s).

## Stalls, spins and the engine (2026-11-23 04:15 to 19:30)
- Fact: the "beached car" was a stalled engine. A spin drops the gears down to 1st with revs under idle, the engine dies, and with Auto Clutch off nothing disengages it. No pedal restarts it.
- Built: `--anti-stall` (the clutch dips when revs fall under `--stall-rpm` (set 2000 in the entry) or on a slide over 30 degrees, `--spin-deg`). Prevention is the only cure found.
- Rejected: restarting the engine with a bound Starter and Ignition (`--restart-engine`): revs stayed at 0 in tests (keys may need holding longer). Option off.
- Built: `--spin-gm 0.04` (after a spin, the grip factor of the 140 m before it drops 4% for the session).
- Fact: the spin at the apex kerb (3126 m) came from the optimised line clipping `Kerbs21` 3.3 to 4.3 m right of centre. Built: `--wall-clear 3.0` (keep the aim point 3 m clear of where an impact happened, for 60 m). No repeat in the following 10 laps.
- Fact: the entry to the 1469 m corner had brake 0.6 to 0.7 and throttle 0.8 to 1.0 together (the throttle follows the speed target, the brake follows the corner ahead). Built: `--no-overlap 0.1` (throttle closed while brake is over 0.1).

## Clean sessions (2026-11-23 19:30)
- Result with `--wall-clear 3.0 --spin-gm 0.04 --no-overlap 0.1` and the rest of the entry, 10 laps: 1:55.9 best; **10 of 10 clean**, no impact, no spin, no recovery. The push stayed at its cap of 1.10. All three options are in the Imola entry.
- `--line-pin 0` (no pinned slow corners): 0 of 10 clean, spins at 2598 and 2644 m. Rejected; `--line-pin 45` stays.

## Comparison in one format (2026-11-23, source's own summary)
- Real pole (2005 FIA GT, overall: Chevrolet Corvette C5-R GT1; best MC12 1:46.2) 1:45.8; target (pole plus 5 s) 1:50.8; the game's autopilot with this car and track 1:48.0 to 1:48.6; our best clean lap at that point 1:56.6 (committed entry, 9 of 10 clean).

## Remaining gap and what it needs (2026-11-23)
- Fact: the AI's lap uses about twice our corner radius and has no follower lag. Our loss is in the corner speeds: the hairpins at 3000 to 3100 m (AI minimum 26 m/s, ours 15 to 17), 4500 m, 2500 to 2600 m, 400 m, 1100 m and 3800 m, each 0.7 to 1.0 s.
- Options listed (not done): a model-predictive or curvature-feed-forward follower on the wide line; longer zone coverage with smaller margins once the follower is better. Using the AI's own path as a reference was not done: it is the game's output, not our own driving logic, and needs the user's word.

## Other settings measured in this period (kept or rejected)
- `--steer-gain 20` (from 25): the best follower change so far; 10 laps 1:56 range, 9 of 10 clean. Kept. 15 is too twitchy; 18 and 22 not run.
- `--damping`: 60 and 130 both worse or equal to 90. Kept at 90.
- `--live-lat 13` with steer-gain 20: 5 laps 120.23 to 120.80 s, all clean (then, at the time, the best no-aids lap). 14 gave a spin and 3 of 5 clean. Kept at 13 for that stage (later 16).
- `--dyn-brake-slip 0.12` (software ABS slip limit): best in one 10-lap session; 0.16 slower.
- `--dyn-slip 0.10` vs 0.06: no change.
- `--analog-steer 0.7`: slower; 0.6 stays. `--lookahead` base 4.0 and 6.5: worse; 5.0 stays.
- Front camber (setting 10 and 24) and lower ride height: no gain; default kept. Tyre temperature stayed near 342 K (about 69 C) whatever the camber. Set-up results are for this car, tyre and track only.
- `--throttle-base 0.65`: about 0.3 s, within noise; adopted with the zoned line.
- `--line-margin 1.4` (from 1.8), `--line-smooth 15`: no gain; 25 and 1.8 stay.
- `--guard-deg 24` (from 18): 118.60 s best lap in one session, within noise otherwise; not adopted.
- `--look-radius 0.5`: the car left the road and could not get back; not used. The long aim distance is needed for stability with the human-like steering lag.
- `--raw-cap 0.1`: 4-lap session, lap 4 went wrong and the session was lost; not in the entry.
- Session losses: short sessions ended at about 570 s with the game window gone. A later baseline did not reproduce it. Rule adopted: after any "no result" run, run `gtr2-recover.py --force --revert` before the next session (a stale launcher lock had caused a false result).
