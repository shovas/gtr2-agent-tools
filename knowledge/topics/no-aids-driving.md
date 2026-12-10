# No-aids driving: Simulation mode with every assist off (2026-11-21 to 2026-11-22)

Source: `docs/analog-driving.md`, lines 591 to 740 of 1065 (read 2026-11-28). Summaries; the full text is in the sections named. Lap times in m:ss.s where given in the source as seconds.

## Constraint and baseline
- Fact (user rule, 2026-11-22): Simulation mode with every driver aid off (Steering Help, Brake Help, Stability Control, Traction Control, Auto Clutch and Invulnerability all 0). Every result from 2026-11-22 on was meant to be a no-aids result.
- Fact (2026-12-09): two aid keys were left at 2 (traction control `Throttle Control`, ABS `Antilock Brakes`; the key `Traction Control` that was set to 0 is a sound volume). Measured the same day: Simulation difficulty overrides both (the Assists page shows them Off, greyed and locked, with the keys at 2), so every result from 2026-11-22 on is a no-aids result. Both keys are 0 since 2026-12-09.
- Fact: with the aids on the best clean lap was 117.3 s (push cliff 1.32 to 1.36). Without them the first baseline was 126.02 s (push cliff about 1.2).
- Fact: the aids were worth about 3 s at equal push. They hid rear slip on exit, spins and front lock-up, which the no-aids car shows.
- Fact: the Soft tyre compound (index 0) was about 0.4 to 1 s faster than Medium with the no-aids car; tyre temperature stayed about 20 C below the 90 C optimum.

## Failure modes found (sections "Second no-aids baseline", "Traction", 2026-11-22)
- Front lock-up under braking into corners: the front grip fraction falls to 0.0 to 0.5 while the pedal stays on, the car understeers wide, and the rear lets go. Brake Help had hidden this.
- Fact: the Maserati's brake balance (`RearBrakeSetting`, 58 by default, about 49% rear) locks the fronts at full pedal. Tested: setting 68 (54% rear) locked the rears at the 440 m corner; setting 63 gave 132.0 and 129.6 s, clearly worse. Setting 58 stays.
- Fact: the late-brake spins are a planning-and-control problem, not a braking-capability one. Measured pure braking p90 is 13.6 to 16.4 m/s² (about 1.5 to 1.75 g) against the planner's 11 m/s² prior. The pedal starts only after the speed is over the plan, then asks for full pedal at the tyre's limit.
- Fact: the car stays in 6th gear down to about 35 m/s (no change under braking).

## Rejected (all measured in game)
- `--trail-circle` (friction-circle brake release) alone and with `--dyn-min-brake 0.0`: sessions ended on the out lap; with lower starting grips, too.
- `--brake-max 0.8`: the first corner was then taken too fast.
- `--brake-rise` (pedal rate limit at 4 per second): the car braked late.
- `--lookahead 5.0 1.0` (135 s, 3 of 10 clean) and `1.35` (125.4 s): 1.2 stays.
- `--center-gain 1.5` (0 of 10 clean) and `0.4` (122.05 s, 7 of 10, lateral error only 2.15 to 1.92 m): not used.
- `--steer-id --steer-live`: 0 of 10 clean. Not used.
- `--throttle-gain 0.8` (117.97 and 119.35 s): no gain.
- `--brake-plan-share 0.7` and `0.9`: no gain.
- `--line-opt` (optimised line) with the pursuit follower: 0 of 10 clean in the no-aids stack. Left off.
- `--follower designed` in the game: 126.65 s on one clean lap, far worse than pure pursuit; the simulator predicted it would be best. Pure pursuit stays.
- `--line-smooth 15` (124.5 and 124.0 s): worse than 25 (122.6 to 123.2 s).
- `--dyn-brake-slip` and `--dyn-slip` with tighter values: same speed; kept only for the session completion rate.

## Accepted (kept in the Imola entry)
- `--curv-span 20` (planner curvature over 20 m): 124.95 s and 121.97 s against 126.2 and 126.4 s with span 12. Span 28 was mixed (122.99 s, 127.6 s). 20 is the value.
- `--recover` with a per-session attempt limit (`--recover-max` 10 in the entry) and a longer reverse when the car faces backwards.
- `--meta-clean-climb`: after a clean lap the next push climbs from the push just driven. Without it a fast first lap blocked the climb.
- `--stuck-launch` (reverse with held engine speed and slipped clutch): built for a car stuck on grass in reverse or first. Not yet verified with a stuck car.
- `--ellipse --brake-kin 14` with a feedforward brake from the envelope slope: best clean 124.60 and 123.91 s, all sessions completed, plan ideal 111.6 s. The pedal is now close to the plan; the execution loss is 13 s.
- `--live-lat 12 --live-brake 14` (higher starting grip priors): 122.62 s, 123.17 s and 123.14 s, about 1 s better than the defaults.
- `--steer-scale-low 1.0`: full lock below 15 m/s (no gain, kept).

## Slow zones (zone-free is the rule from 2026-11-22)
- Fact: the nine fixed Imola slow zones cost 3 to 4 s at every push. The user's requirement: zones must go, the logic must take the corners itself.
- Fact: one zone-free session ran laps of 163 to 204 s with a 6th-gear lugging problem. A repeat did not reproduce it and ran 120.84 s, the lowest no-aids lap so far, so the cause is not proven (a leftover process from a stopped chain is the likeliest).

## Speed cuts that were guards on the planned speed (section "Artificial speed cuts", 2026-11-22)
- Fact: three guards cut the target after the planner: the heading-error guard (`--guard-deg 18`, `--guard-span 50`, `--guard-floor 0.3`), the lateral guard (`--lat-guard`), and the edge guard. The brake was on while the car was more than 3 m/s under plan for 16% of the lap.
- Tested: guards off (`--guard-deg 90 --live-off lat_guard`): best clean 124.21 s, failures started at push 1.12 to 1.16. Heading guard off only: 125.80 s. Guards on: about 124 s at push 1.27. The lap time was about 124 s in every case; the guards trade speed for safety.
- Fact: the remaining loss at a push of 1.14 was 5.5 s on full-throttle exits below the achievable acceleration, 1.2 s braking, and 1.1 s lifting.

## Envelope and performance numbers (`gtr2-vehicle-envelope.py`, 326,000 samples, 2026-11-22)
- Braking, pure: p90 13.6 to 16.4 m/s², p98 14.5 to 17.3 m/s² (10 to 60 m/s).
- Cornering, pure: p98 10 to 14.7 m/s², p90 only 7 to 12: the driver uses full grip in few samples.
- Full-throttle acceleration (p90): 7.5 to 8.2 m/s² up to 40 m/s, 5.5 at 40 to 50, 4.5 at 50 to 60, 3.6 at 60 to 70.
- Combined braking and cornering: the median sample uses 0.74 of the friction ellipse built from the car's own maxima.

## Real-world reference times (web search, 2026-11-22; not verified at source; superseded by `real-life-reference-times.md`, checked 2026-12-10)
- 2004 FIA GT Imola 500 km pole 1:45.593 (Ferrari 550). The MC12's best qualifying was about 1:47.0.
- 2005 pole 1:45.835 (Corvette). The best MC12 was third, 0.392 s off, about 1:46.2.
- The working target of 1:50.8 (110.8 s) is stricter than "within 5 s of the MC12's real-life lap", which would be about 111.2 to 112.0 s.
- Literature noted: forward-backward speed planning with the friction circle or g-g-v limits (Piazza et al., 2026; Heilmeier and others).

## Mission brief order of work (2026-11-22)
1. Kinematic braking and friction ellipse (`--brake-kin`, `--ellipse`): built and partly tested.
2. Exit throttle on the ellipse: not started.
3. Telemetry diagnosis by distance (per corner entry, apex and exit): `gtr2-session-report.py` extended, not complete.
4. Iterative learning of per-distance speed targets: not started.
5. Line and follower (wide entry, late apex, kerb avoidance): not solved; the follower cannot track the optimised line to under about 1 m.
6. Chicanes as one problem: not started.
7. Stuck-car recovery (`--stuck-launch`): built, not verified.
8. Research: trail braking and friction circle; autonomous-racing papers; Imola corner notes checked against the game's layout: not done.
9. Faster experiments (several tests per launch; offline simulator): not done.
