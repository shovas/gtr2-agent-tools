# Summary (as of 2026-11-28)

## Goal status
- Objective: a repeatable clean 1:50.8 lap at Imola (4Imol) with the Maserati MC12, in game. **Not met.**
- Best confirmed clean lap: **1:52.66**, from a session that also had an optimised-line zone (2400 to 2750 m) which was later reverted after its confirmation failed. Best clean lap of the committed setup: **1:52.98** (two sessions). Typical clean laps of the committed setup: about 1:53 to 1:57.
- Reference points: real overall pole about 1:45.8 (2005 FIA GT, Chevrolet Corvette C5-R GT1; best Maserati MC12 qualifying 1:46.2; 2005 race average lap of the fastest MC12 about 1:52.6, see `topics/real-life-reference-times.md`); the game's own autopilot on this car and track 1:48.0 to 1:48.6 (a benchmark; its physics is simplified, so its paths are not a reference).

## What drives the car now
- Pure pursuit on the AIW line (the incumbent). Designed and Stanley followers are rejected in game (spins, stalls); the simulator does not predict the game for them.
- Live planning: corner speeds from geometry and learned grip maps; friction-ellipse braking with a kinematic pedal; trail braking (circle 18, floor 0); software ABS and traction control; stall prevention; spin recovery; wall and kerb clearance from the track's own collision meshes.
- Environment: Simulation mode, every assist off, markers off; no fixed slow zones; optimised-line zones remain (1050 to 1550, 2950 to 3250, 3750 to 4100, 4350 to 4700 m).
- Learned aim shifts (`--ilc`); a push factor raised by clean laps, capped at 1.15; per-session memory.

## Findings that are settled (the evidence level is in the topic)
- The gap between 1:52.66 and typical laps is mostly selection, not regression (old-build sessions averaged about 2:00, the same as HEAD). Topic: `baseline-discrepancy-and-tests`.
- The planner's `plan_speed` is a lateral limit with no acceleration limit. Exit gaps are power-limited; they are not lost time. Topic: `tracking-and-plan`.
- The car realises about 42% of the planned lateral offset across the lap; the logged aim offset does not explain it. Topic: `tracking-and-plan`.
- `lat_err` is the negative of the geometric offset; `line_off` is always zero; the distance integral is biased by about 0.5%. Topic: `signal-logs`.
- The track-limit guard is on by default (live mode). Removing it does not stop the 700 m excursion; it shortens off-road time. Topic: `steering-and-guard`.
- The steering clamp at 0.35 above 40 m/s binds, but the 700 m excursion still happens on every timed lap; the simple front-axle version is rejected. Topic: `steering-and-guard`.
- The 1150 m braking event is not explained by braking onset, speed or heading measures. A heading difference between guard-on and guard-off logs (about 22 against 8 degrees at minimum speed) is an observation awaiting a matched test. Topic: `excursions`.
- Gear shifting: the rpm rule removes most shifts, but its lap-time gain did not hold in confirmation (+0.81 s); the band-limited optimiser removes reversals with no lap gain. Topic: `gear-shifting-and-excursions`.
- Fuel: about 4 litres a lap; the default 50 litres lasts about 12 timed laps. Topics: `analog-driving-setup`, `imola-final-analog-2026-11`.
- Setup: the game uses the car's `.hdc` defaults; tyre compound, pressure and camber scans gave no lever once aids were off. Topic: `imola-tuning-2026-11-21`.
- The start-up crash at `VIDEOMODE=72` without the compatibility layer is an out-of-range mode index; the layer shifts the index by 54. Topic: `game-install-setup-and-crash`.

## What did not work (short list; details in the topics)
- Designed and Stanley followers (game spins, stalls); pursuit with the heading error capped (worse tracking); delay-compensated aim (worse); look-ahead changes (0.9, 1.0 and 1.35 all worse); aim-point compensation above 25 m/s (spins).
- Throttle caps, the throttle friction circle, the yaw-rise drive cut, the throttle lift rate, the gear-model hybrid, no-downshift at 1100 to 1250 m.
- The optimised line with the pursuit follower in most zones (the follower cannot hold it within the track limits); the zone at 2400 to 2750 m (reverted after its confirmation failed).
- Trail floor above 0.2, and trail circle 14 or 16 (worse than 18 with floor 0).
- The model-based follower: parked, because the logs do not identify the rear-grip limit.

## Open questions (each needs its own pre-registered test)
- The cause of the 700 m fast-corner excursion. The front-axle hypothesis is rejected in its simple form; power, yaw and line hypotheses remain open.
- The 1150 m excursion (heading and yaw without steering; a guard-on versus guard-off replication is pre-registered).
- The 4500 m low-speed first-gear cluster (not yet mapped to a named corner).
- Exit acceleration against the car's own table; corner entry and apex speeds against the AI (the AI takes about twice our radius on the same line).
- Pit exit and stuck-car recovery (the stuck-launch option is built but not verified with a stuck car).
- Learned feedforward speed, braking and steering profiles (only an offline reference table exists).

## Limits of this knowledge
- Most results come from one or two sessions on one car at one track. Lap-to-lap noise is 0.3 to 0.7 s; session-to-session noise is 1 to 5 s in some eras. Ten-lap means repeat to about 0.2 s; five-lap screens do not.
- The game's own track-limit boundary has not been checked against the waypoint widths. Positive `wp_path` is right by the track-limit events, which is a supported inference, not a measurement.
- The real-life lap references are public figures, not measured here; the 1:50.8 target is the project's own.

## Principles in use
- Evidence before reinvention. Pre-register each test (baseline, arms, pass and stop rule) before running it. Record rejections. Correct claims in place and say so. Never push without the user's explicit go-ahead.
