# Live driving: maps, gears, hit detection, learning (Imola and other layouts)

Source: `docs/analog-driving.md`, sections from "Path follower, width bug..." (2026-11-16) to "Live mode on other layouts and the look-ahead slope" (2026-11-18). Read 2026-11-28, lines 141 to 290 of 1065.

## Followers (section "Path follower, width bug, kerb mode, stall recovery, braking control")
- Fact (bug fixed 2026-11-16): the library's lateral sign is the car's physical left, and the waypoint file's left width must go with it. The wrong pairing put lines outside the white lines on the narrow side.
- Fact: the game's steering gives a wheel angle per unit command that falls with speed (0.139 rad at 10 to 20 m/s down to 0.047 at 50 to 60 m/s), with about 0.30 s lag.
- Fact: `gtr2-follower-sim.py` is an offline bicycle model calibrated to the game (0.30 s lag plus 0.15 to 0.2 s transport delay); pure pursuit gives about 2.0 m rms, like the game (1.7 to 1.9 m).
- Measured cross-track error (rms / p95) in the game: smoothed line 1.86 / 3.63 m with pursuit; 1.10 / 2.67 m with the designed follower. Optimised line: 1.71 / 3.25 m pursuit, 1.02 / 2.37 m designed.
- Rejected: plain Stanley (oscillated, 36 to 47 m off in the game); online steering-gain learning `--st-learn` (collapsed). Pure pursuit stays the default.

## Driver options added (off by default unless named)
- `--kerb-mode`, `--recover` (stall recovery: reverse out of a stop, tested), `--brake-ctl`, `--brake-adapt`, `--learn-hits` (a hit slows the planner on the stretch around it), `--slow-zone`.
- Fact: measured planner braking per speed band 11.8 / 10.5 / 11.4 / 13.0 / 14.0 / 12.9 m/s² at 10 to 60 m/s.

## Grip and braking maps (section "Grip limits tried", "Live mode is the default", "Live mode optimisation steps", 2026-11-17)
- Fact: fixed limits at Imola 4 (flying lap, clean): lat 11 / decel 13 gave 125.8 to 126.4 s; lat 12 / decel 14 gave 122.8 s with track-limit events; lat 13 crashed.
- Measured: the car's outer tyres keep grip fraction 0.9 or more in most loaded cornering; they slide only at about 10 to 12 m/s² lateral. So extra speed comes from downforce, braking and exits, not a higher base grip.
- Live mode (`--fast` default since 2026-11-17): `--grip-map` (grip factor per 20 m bin), `--brake-ctl --brake-adapt` (braking number per speed band), `--dyn`, `--learn-hits`, `--recover`. Starts from generic priors. Fixed numbers are a mode (`--fixed`).
- Fact: the braking map learns 12 to 16 m/s² in fast bands and 8 to 9 in slow ones.

## Gear choice (section "Gear choice in slow corners", 2026-11-18)
- Fact: the old thrust-based rule picked 1st gear at 15 m/s from 2nd. Now a downshift needs 15% more wheel thrust (`--gear-down-hyst 1.15`) and no downshift to 1st above 8 m/s (`--gear-first-max 8`). Imola 4, fresh 10-lap sessions: new rule best clean 124.15 s (8 of 10 clean); old rule 126.10 s (7 clean). One session each, so repeat before treating as exact.

## Steering identification and loop gain (2026-11-18)
- Fact: the yaw response per steering command falls with speed (0.057 at 10 m/s, 0.020 at 40 to 60 m/s). The fixed pursuit gain therefore makes the heading loop about twice as fast at speed.
- Rejected: `--steer-live` (scales command by reference over measured response): 128.17 s and 5 of 10 clean, against a 124.15 s baseline the same day.

## Brake feedforward (2026-11-18)
- Rejected: `--brake-ff 0.8`: 130.03 s and 7 of 10 clean. Baseline repeated the same day: 124.81 s (7 clean, one unclean at 123.76 s). Both experiments are real losses.

## Contact and hit detection (sections "Dynamic Imola lap...", 2026-11-17, and "Hits judged by distance to structures", 2026-11-18)
- Fact: vertical acceleration separates kerbs and bumps (vertical 5 and more) from walls (garage wall hits read about 72 m/s² with vertical 0.5).
- Fact: rumble strips (BRICK, RMBL, RMBB) give vertical 5 to 6 at 20 m/s. Jolts of 10 to 14 m/s² on plain road are the driver's own pedals and gear changes.
- Fact: a road-mesh seam (TRACK04 to TRACK05) gives 14 to 15 m/s² jolts with no structure nearby. Judging a hit by acceleration alone cannot tell a seam from a wall.
- Built: `gtr2_driving/hitgeom.py`, `--hit-geometry` (on in live mode, `--hit-gap 0.4`): a jolt is an impact only if a near-vertical collision face is within 0.4 m of the car's outline at its height; otherwise a bump.
- Fact: the hit-geometry index takes 1.4 s on Spa (122,000 faces).

## Live mode on other layouts (section "Live mode on other layouts and the look-ahead slope", 2026-11-18)
- Clean on one live Maserati lap each: Magny-Cours 4, Zhuhai 4, Hockenheim GP, Brno 4, Dubai 4, Estoril 3, Monza 4 (one 14 s excursion on the out lap, and the second run failed on six kerb strikes against a budget of five).
- Failed: Spa 4 at La Source (a wall hit, Wall02, 80 to 120 m/s² lateral), seen in 4 of 7 runs, so repeatable.
- Fact: the Bus Stop chicane shows the weak low-speed tracking: the car swings 5 to 6 m either side of the line with heading errors to 47 degrees.
- Look-ahead slope (Spa 4): the default 1.2 gives the best tracking (rms 1.8 m, largest 6.1 m); 0.6, 0.9, 1.5 and 1.8 are worse.
