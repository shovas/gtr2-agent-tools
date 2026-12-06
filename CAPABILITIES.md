# Capabilities

What the tools can technically do, with scope, limits and prerequisites. The user-level summary is [FEATURES.md](FEATURES.md); one line per script is in `scripts/README.md`; evidence and history are in `docs/`. Status: **implemented** (tested on the one development machine), **partial**, **experimental**, **untested**.

## Launch, configuration, setup

| Capability | Status | Scope and limits |
|---|---|---|
| Safe launch (`gtr2-launch.ps1`) | implemented | Swaps the game folder's own config into `Documents\GTR2`, runs the game, restores and verifies; lock/state file; `-Reap` and `-Restore` recover after an interrupted run. One game at a time. |
| Window size (`gtr2-set-resolution.ps1`) | implemented | Chooses GTR2Config entries by their text, never by index (the compatibility layer shifts the indexes). Tested 1280x720 and 640x480. |
| Guided setup (`gtr2-setup.py`) | partial | Writes `gtr2-tools.json`, default environment (Simulation mode, all assists off, markers off), venv, game-folder git baseline. Untested without Steam or vJoy, with a non-git game folder, and its venv step. |
| Crash-dump reader (`gtr2-crash-report.py`) | implemented | Reads minidumps, keeps the report only. |

## Menu navigation

- Page recognition from screenshots against reference pictures (1280x720 shipped; other sizes need a one-time learning sweep of about 15 minutes), scancode keyboard and mouse input, and opt-in flags for every step that starts a session, saves, deletes or joins. 84 offline guard tests; a 30-tour suite of about 6 minutes (**implemented**). Online and account pages are never visited.
- Weather forcing for a session (`gtr2-weather.py`): sunny, rainy, stormy (**implemented**).

## Driving

| Capability | Status | Scope and limits |
|---|---|---|
| Hands-free lap from the pits through a vJoy wheel | implemented | Needs vJoy device 1 and a profile bound to it. Pure pursuit on the track's AIW line, live speed planning from track curvature, a friction-ellipse braking plan, software ABS and traction control, spin recovery. Human-like steering rate and pedal slew. |
| Track limits and contacts | implemented | Judged by geometry only: all four tyres beyond the same boundary line. Kerb strikes have no limit; walls and cars fail a lap. |
| Pit-lane exit and garage exit | partial | Verified on Imola and several layouts with three cars; some layouts still to re-run. |
| All 34 layouts, Maserati MC12 | implemented | Every layout runs clean with defaults. Other cars untested. |
| Imola 4 with the Maserati MC12 (tuned) | partial | Best confirmed clean lap 1:52.66 (an earlier build; the committed setup's best clean lap in two sessions is 1:52.98; typical clean laps about 2:00; target about 1:50.8: **goal not met**). Corner speeds are planned from geometry and measured grip; no fixed slow zones. Remaining weak spots: the 1100 m chicane, the 3900 m hairpin, recovery after some spins. |
| Driving analysis tools | implemented | Session reports, vehicle envelope (measured braking, cornering, acceleration per speed), follower simulation, lap estimate, tuning by bisection. |
| Per-wheel and body force logging | implemented | Signal log records per-wheel lateral force and tyre load and the body accelerations (`lat_fl` to `load_rr`, `ax_lat`, `ax_long`, `ay_vert`). Units checked on two one-lap sessions: newtons, consistent with the body acceleration at about 1,290 kg. Wheel order confirmed. Older logs lack these columns. |
| Excursion report (`gtr2-excursions.py`) | implemented | For a paired records file: per session, track-limit events, impacts, first off-road time, excursions over a lateral limit (default 8 m), and whether the car stopped. Reads the signal logs the records name. |
| Off-track map (`gtr2-offtrack-map.py`) | implemented | Per model: off-tracks per session, sessions with none, impacts, finished sessions, seconds per event, mean and maximum depth beyond the line in metres (from the `depths` header of the signal logs); `--model` lists 100 m cells, `--log` restricts to one batch. |
| `--gm-limit`, `--gm-down` | experimental | Grip map loses grip after an off-track or slide (model `designed-learn-nomem`: 2.2 off-tracks per session against 3.5). |
| `--corner-lift-rate` | experimental | Corner lift also on a fast fall of smoothed front grip (shallower excursions: mean 5.1 m against 6.5 m). Combined with the above: 2.4 against 6.0 per session, none clean. |
| `--offroad-slip`, `--offslip-*` | experimental, unproven | Off-road throttle governed by driven-wheel spin and slide; `--offslip-clutch` meters the clutch (analog RY axis on the wheel device, on-off Q pulses on the stick). The Monza trap escape test still fails. |
| `--anti-stall-assist`, `--sig-low` | experimental | Keeps the clutch in with raised throttle while the revs are low (wheel device); `--sig-low` also logs signal rows below 8 m/s. |
| Live logs (`live_status.json`, `signals_live.csv`, `events_live.log`) | implemented | The driver writes the status once a second (lap, speed, position, off-track count, off-track now, impacts, deepest excursion), each signal row as it is made (`--sig-log`) and one line per off-track start and impact, all flushed, so a test can be watched and stopped while it runs. |
| `--stop-after-offtracks N` | implemented | Ends the session through the normal cleanup when the Nth track-limit event (an open one counts) happens; for gate sessions, where one off-track already fails the run. |
| `--meta-hold-slide` | experimental, untested | The session push is not raised after a clean lap in which the car slid in any 20 m bin (no grip margin is not headroom). |
| Impact classes in `gtr2-offtrack-map.py` | implemented | Impacts split into real hits and seams or kerbs by the speed lost after the spike beyond the braking trend (`--hit-loss`, default 4 m/s; threshold not checked against a known wall hit). |
| `--st-preview-slow S` (with `--st-slow-v0`, `--st-slow-v1`) | implemented, gate-tested | Designed follower: the feed-forward preview (seconds of travel) is S at or below 20 m/s and blends up to `--st-preview` (0.45) at 30 m/s. Removes the inside cut of the Imola x 47, z 357 chicane (lateral swing 4 m to 1.5 m); 5 of 5 clean six-lap sessions in batch 17 against 2 of 5 without it. A flat shorter preview (0.2, 0.3) breaks the 38 m/s corner at x -880.
| `--gm-back-live`, `--gm-undo-raise`, `--gm-up-grip G` | experimental, no clear gain | Grip-map learning variants: cut back along the braking distance after a slide; cut from the pre-raise value; raise a bin only if the mean front grip stayed at or above G. Tested in gate batches 5 to 9: none separated from the control.
| `--brake-share-ratio R0 R1 SMIN` | implemented, gate-tested | The planner uses a smaller share of the braking map the more speed it has to shed: none below R0 times the slowest planned speed ahead, linear down to SMIN at R1 times. With `1.6 2.4 0.7` (plus lift above 25 m/s and `--gm-max 1.0`) the Imola/Maserati driver completed 5 of 5 six-lap sessions clean at a mean lap of 122.7 s, against 126.4 s for the earlier reliable base. A flat share of 0.7 is clean but gives the pace back; 0.85 fails at the 2570 m hairpin.
| `--ellipse-hold M` | experimental, no gain | The friction-ellipse braking envelope carries the cornering use of the points up to M metres behind. 1 clean session of 3 in the one batch it was tested in.
| `sig-log` columns `lvc`, `ld`, `duty0`, `brake0`, `lim` | implemented | Local corner speed at the car's waypoint, distance of the limiting point (0 on the live path), the throttle and brake commands before the limiters, and the limiter mask (1 throttle hold, 2 dyn throttle cut, 4 dyn brake cut, 8 trail circle, 16 corner lift).
| Paired runner `--layout` | implemented | Runs the matched design on a named layout (default Imola4Imol). Layout-specific presets are not applied to other layouts, so comparisons across layouts must state the flags used. |
| Yaw-rate follower (`--follower yawrate`) | experimental | Curvature-command follower, off by default. Simulator grid stable at the default gains on two layouts; rejected in one game batch (stopped at the 640 m point). |
| Throttle hold (`--throttle-hold`) | experimental | Holds the throttle while heading error and yaw are high; off by default. Rejected in one game batch (all four sessions stopped in the zone). |
| Stuck-car recovery logic (offline) | experimental | `scripts/gtr2_driving/recovery_model.py` replicates the driver's trigger and phases; nine tests in `scripts/test_recovery_model.py`. Not the game code; no on-demand stuck car in game yet. |
| `--gm-up-outlap-off` | implemented, gate-tested | The out lap raises no grip-map bin. Imola: 13 of 13 clean 10-lap sessions at 1:57.2 mean where the model without it failed in 13 of 26; flying lap 1 about 0.5 s slower. |
| `--gm-wide-ok` | implemented, gate-tested | A bin run wide of the line may still rise when load carried and grip left allow. Imola: 14 of 14 clean at 1:57.0 mean (0.2 s under the base without it on the pools, 0.16 s over four same-queue pairs). |
| `--gm-trace`, `--gm-up-outlap-cap`, `--accel-ellipse` (`--accel-near`, `--accel-final`), `--push-gm` | experimental | Diagnosis (`--gm-trace`) or levers that gave no gain or left the road; off by default. |
| Third driving model `horizon` (identified car model, trajectory planner, predictive steering and pedals, grip learned from measured tyre force) | planned | No controller of its own yet: `--follower horizon` drives exactly as `designed`. The car identification and full-rate log exist (rows below): `docs/third-model-plan.md`. |
| Car identification from signal logs (`gtr2-vehicle-id.py`, Imola with the Maserati) | experimental | 1.0 s ahead on unfitted sessions: median position error 0.27 m, yaw rate 0.72 deg/s. Does **not** foresee slides (0 of 74 recorded onsets). No game run needed; the driver does not use it. |
| Full-rate telemetry log (`--full-log`, `gtr2-fulllog-check.py`): local velocity, acceleration, rotation rate, the game's own inputs, commands, wheels, every control loop | implemented | One 3-lap session on 2026-12-05: 43 rows a second, loop period unchanged (23.3 ms), sideslip from local velocity within 0.04 deg of the corrected signal-log value. |
| Slide-provocation exploration session (`gtr2-explore.py`, `--provoke`) | experimental | Checked offline; run once in the game on 2026-12-06 (levels 0.5 to 0.9, two slides recovered by the driver, two spins); `--kind none`: plain laps. Pedal overrides in one stretch, released at 18 deg of sideslip; needs the user's agreement. |
| Local grip attribution (`gtr2-grip-attrib.py`) | experimental | Offline, rear axle only: rear force against the fitted car model per 20 m. Stable across sessions; the off-track link and the chicane floor bins are not established. Not used by the driver. |
| Offline speed profile of the fitted car model (`gtr2-plan-check.py`, `horizon/planner.py`) | experimental | Quasi-steady forward-backward profile along a given path; gives 1.01 to 1.14 times the best driven speed per 250 m, no gain claimed. Not used by the driver. |
| Predictive controller against the fitted car model (`gtr2-controller-check.py`, `horizon/controller.py`) | experimental | Offline only: sampling control, robust over two grip scales; clean whole laps at plant grip 0.90 (4 of 4). 68 ms a solve, over the 20 ms needed for the game. Never drove the game. |
| Shadow mode of the predictive controller (`--shadow`, `gtr2-shadow-replay.py`, `horizon/shadow.py`) | experimental | A second process solves the controller on the telemetry and logs its proposals beside the driver's commands; nothing reaches the car. Ran in the game for three clean flying laps (solve 11 ms median, 14.5 ms 99th; loop period unchanged). |
| Controller steering and pedals in the game (`--control`, `--pedals` of `gtr2-explore.py`) | experimental | The predictive controller drives the flying laps with the driver as fallback. 16 clean flying laps in 3 game sessions (10 laps mean 124.9 s, about 7 s slower than `designed`) with conservative planning grips; steering alone (driver on the pedals) is not reliable. Not used by any driver mode. |
| Adaptive meta-controller, learned grip map | experimental | Raises or lowers the planned corner speed per lap; results vary between sessions. |

Driving conditions are fixed: Simulation mode, all assists off, corner and pit-spot markers off. The driver never reads on-screen indicators.

## Publishing safety

- `publish-check.py` scans the files and history for private data and lists what would be published (**implemented**); the procedure is in `docs/publishing.md`. A tracked `pre-push` git hook enforces it: no deletes, tags or force pushes, an optional single-use user approval (off by default), passing offline tests, scanner and changelog check (**implemented**; install with `gtr2-install-hooks.py`).
