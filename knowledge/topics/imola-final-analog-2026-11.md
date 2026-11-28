# Imola 4 analog driving, late November 2026: the final settings, the best clean laps, and what was rejected

Source: `docs/analog-driving.md`, lines 891 to 1065 (the end of the file; read 2026-11-28). Summaries; full text in the sections named. Times are m:ss.s.

## Best clean laps, in order (Maserati MC12, Imola 4, no aids, learned zones off, Simulation mode)
- 1:55.54 (10 laps, the committed entry with 15 m/s² braking) and 1:55.36 (practice session 1).
- 1:54.66 (15 laps, push cap 1.15; 12 of 13 clean). The sessions after 12 timed laps stopped because **the fuel ran out**: about 4 litres a lap, 50 litres lasts the out lap plus about 12 laps.
- 1:54.36 (trail circle 18), 1:53.69 (trail floor 0.0), 1:52.98 (trail floor 0.0 confirmed over two sessions).
- **1:52.66** (session with the 2400-2750 m line-optimiser zone added; 10 of 12 clean). The confirmation with the same zone failed (0 of 12 clean, every lap a track-limit event at 2489 m), so the zone was reverted; the committed setup does not reproduce 1:52.66.

## What fixed the kerb at 3120 m (Kerbs21, the apex kerb)
- Fact: the planned line ran into `Kerbs21`, a structure inside the AIW road width that the line optimiser did not know about.
- Built: `--line-obstacles` (the optimiser and the smoothing use the road edge from the track's own collision meshes, via `hitgeom.WallIndex`; 36 of 947 waypoints affected at Imola; cached per track). With it, 10 of 10 clean, no impact on any lap, the out lap included.
- Tuned: `--obstacle-gap 1.5` (committed; 1.0 gave impacts, 2.2 was 0.8 s slower).
- Limit: one lap in ten still touched the kerb at high push (the lap-1 hit at 3120 m remained in some sessions).

## Braking, trail braking and the friction circle (accepted values)
- `--brake-kin 16 --live-brake 16` with `--trail-circle 18 --trail-floor 0.0` (committed). Earlier steps: 15 m/s² alone (0.8 s better than 14), then 16 with the limiter (about 0.5 s better).
- Fact: `--trail-circle` scales the brake by sqrt(1 - (yaw rate x speed / circle)²). Bisection with floor 0.2: 22 (1:55.3 at the cap), 18 (1:54.9 at push 1.09 or more), 14 (too little brake, fails). With floor 0.0: 16 (5 of 12 clean, worse), 18 (10 of 12 clean, best 1:52.98): 18 kept.
- Fact: `--trail-floor 0.0` (the brake may be released fully when the cornering load asks) gave about 1 s a lap over floor 0.2 across two sessions.
- Rejected: braking 17 with the zero floor (1:53.72 best, mean no better than 16). Rear brake balance 58 is kept (63 and 68 were worse).

## Other accepted settings (committed Imola entry, 2026-11-24 to 25)
- `--live-lat 16` (planner corner grip; 17 gave no gain), `--meta-start 1.00`, `--meta-max 1.15` (the push climbs 0.04 per clean lap; 1.20 and 1.25 did not help; 1.18 spun).
- `--curv-span 20`, `--steer-gain 20`, `--damping 90` (the optimum of the pursuit loop), `--lookahead 5.0 1.2` (0.9 and 1.35 both worse; narrow working window).
- `--throttle-base 0.65`, throttle gain 0.5 (gain 0.25 was faster in section time but not in lap time reliably; not adopted).
- `--line-pin 45`, `--line-margin 1.8`, `--line-smooth 25`.
- Optimised-line zones 1050-1550, 2950-3250, 3750-4100, 4350-4700 m (the committed zones). Zones tested and rejected: 2400-2750 (confirmation 0 of 12), 2500-2750 (4 of 12), 300-520 and 2450-2750 added (no gain).
- `--ilc 0.5 --ilc-max 2.5 --ilc-keep 0.85` (learned aim shifts per 10 m; keep the cap low).
- `--stall-rpm 2000 --anti-stall` (prevention of stalls: a spin drops revs under idle and the engine dies).
- `--no-overlap 0.1` (no throttle while the brake is over 0.1), `--spin-gm 0.04`, `--wall-clear 3.0` (clear the aim 3 m from where a hit occurred).
- `--recover --recover-max 10 --stuck-launch`, `--steer-scale-low 1.0`.

## Rejected in the last stretch (one line each; full text in the source)
- `--brake-circle 1.0` (no gain); `--dyn-slip 0.10` (no gain); `--dyn-grip 0.2` with slip 0.15 (spins); `--throttle-circle 1.0` (1 to 3 s slower); `--line-pin 0`, `25`, `35` (fail); `--line-pin 0 --line-margin 3.0` (0 of 5 clean).
- `--gear-opt` (slower than fixed shifts); `--commit-margin 1.0` (no change to the hit; off); `--aim-comp 1.4` (no change); `--aim-comp-vmax 40` (spin at 1114 m); `--lookahead 5 0.9` (spin); `--ilc-step 0.8` (hits alternate); `--ilc 0.8 --ilc-max 4.0` (no gain); `--ilc 0`; `--yaw-ff` (worse, removed); `--aim-slew` (spins at 1125 to 1181 m, removed); `--curv-centre` (about 1 s slower, removed); `--curv-span 14` and `30` (no gain).
- `--follower designed` (7 to 10 track-limit events a lap, 143 to 199 s); `--follower stanley` (spins); both fail in the game whatever the gains.
- `--obstacle-gap 1.0` at cap 1.15 (0.4 s slower); `--lat-free 2.0` (1.5 s slower; the guard slows the whole lap); `--lat-free 3.0` (no change).
- Curvature feed-forward on the pursuit steering (removed): worse with either sign.
- `--pedal-dwell 0.4` (removed; the second version was slower and less clean).
- `--line-opt` in the current stack with the margin 2.2 (0 of 12 clean).
- The live kerb-clearance reaction `--clear-look 0.5` (no help; removed).
- The live edge guard `--edge-guard 4` (reliable but 0.7 s slower on the best laps; the option for a production lap that must be clean).

## Fuel and session length
- Fact: at about 4 litres a lap, the default 50 litres runs out after the out lap plus about 12 timed laps. Longer sessions need `FuelSetting` raised (more weight).

## Wheel input fault (2026-11-24)
- Fact: a vJoy button (shift down) latched on after a force-stopped driver, so the car stayed in reverse in the garage. Fixed in `gtr2_driving/vjoy.py`: all 32 buttons are released on entry and exit.
- Rule: do not stop a driver process with the game running unless needed; do not run `gtr2-recover.py` while a session is running (it kills the game under the driver).

## Gap to the autopilot and where the time goes (2026-11-24 to 25)
- The game's autopilot lap (Imola, this car) is 1:48.0 to 1:48.6 (benchmark, `gtr2-ai-benchmark.py`). Note from the user: the autopilot uses simplified physics, so its speeds and paths are not a physics reference.
- Fact: our loss is concentrated in slow corners (minimum speed 20 to 23 m/s against the autopilot's 26 to 33 m/s at 4500 to 4800, 2400 to 2700, 3000 to 3200 m); straights and fast bends are within 0.1 s per 100 m.
- Fact: the line at the 3060 to 3200 m chicane: the autopilot's apexes are 8 to 10 m apart and it runs out to the road edge on exit; ours stays inside.
- Research pointers (not yet used): trail braking as a g-g schedule; brake release before the apex; a later apex and exit-first line in slow corners; learning the error of a simple model online.
- Next experiments listed by the source: an explicit rule to finish the brake release before the apex on rising yaw rate; exit-first lines at 4500, 2600 and 3100 m; a follower with a learned error term on the yaw response.
