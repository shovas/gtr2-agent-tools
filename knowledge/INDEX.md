# Knowledge index

Start here. For a substantive task: read this file, then the matching topic (its findings and sources), then the source files it names. Never rely on memory when a source exists. Summary: `SUMMARY.md`. Sources and how deeply each was read: `SOURCES.md`. Corrections: `CHANGELOG.md`.

Principles, preferences and aspirations that guide all work: `../WISDOM.md`.

The whole Imola + MC12 project in one report (what worked, what failed, car facts, what to carry to other tracks and cars): `../docs/postmortem-imola-mc12.md`.

Inside the game's binaries (functions, data offsets, structures, crash cases): `../docs/reverse-engineering.md`.

## Topics by question

| Question | Terms and synonyms | Topic |
|---|---|---|
| Why is the best lap not repeatable? Gap to 1:52.66, selection, tail lap, old build | baseline, c9982e5, 1:52.98, 1:52.66, tail lap, paired laps | `topics/baseline-discrepancy-and-tests.md`, `topics/imola-lap-gap.md` |
| Where does the car leave the road (700 m, 1150 m, 4500 m, the 525 m mislabel) | track limits, excursion, heading error, lateral error, 1156 m | `topics/excursions.md` |
| Steering clamp, track-limit guard, front axle, out-lap explanation | steer clamp, limit guard, live-off, front-axle hypothesis | `topics/steering-and-guard.md` |
| Planned line, tracking error, aim offset, sign conventions | wp_path, planned offset, tracking shortfall, aim, pursuit, plan_speed | `topics/tracking-and-plan.md` |
| Signal logs: columns, tags, definitions, pitfalls | signals CSV, lat_err, line_off, br tag, distance axis, clean-lap rule | `topics/signal-logs.md` |
| Driver architecture for lap driving (live mode, maps, gears, hits) | live mode, grip map, braking map, gear choice, steer-id, hit geometry | `topics/live-driving.md` |
| Live experiments and bisections (push, lat, brake, dyn) | bisect, gallop, push, meta, lookahead, sessions | `topics/live-driving-experiments.md` |
| Analog driving setup, garage and pit exit, wheel, axes | vJoy, rack model, box plan, XPITOUT, Anderstorp, garage wall | `topics/analog-driving-setup.md` |
| Imola settings in late 2026 (zones, push cliff, setup, brake feedforward) | zones, push 1.26, setup, tyre, compound, fuel, brake feedforward | `topics/imola-tuning-2026-11-21.md` |
| Outside source: vehicle simulation for games (tyre slip, Pacejka, combined slip, drivetrain, trail braking on the grip boundary) and its relevance | wassimulator, programming vehicles, Pacejka, slip ratio, slip angle, friction circle, load sensitivity | `topics/source-programming-vehicles-in-games.md` |
| `optimum` plan H: reference models and passes, within-session A/B, session drift, levers kept and rejected, braking work, gear guard | optimum, B_safe, B_ff18, B_g14, A/B, ABBA, drift, feedforward, gear-lat, brake map, F8, F9, H.1 to H.50 | `topics/optimum-plan-h.md` |
| `optimum` plan H part 2: B_sl20, B_z105, B_p106 (M3), the later_braking step bug, the 1940 m corner (power-on understeer), withheld throttle, measured drive and braking, tyre wear not readable, A/B keep-plan | slip-load, governor, rebuilt zones, validate_plan, plan scale, opt_why, wear, CCGEP, H.51 to H.86 | `topics/optimum-plan-h-2.md` |
| Real-life lap times at Imola: who set each (car, class, series, year), race average, game AI benchmark, where the targets come from; Oschersleben, Brno and Dubai for plan Passport | pole, qualifying, race average, fastest lap, Corvette C5-R, MC12, FIA GT 2004 2005, M3, M4, 1:45.835, 1:51.9 | `topics/real-life-reference-times.md` |
| No driver aids (Simulation mode): what changed, envelope numbers | no aids, Simulation mode, assist, envelope, guards, ellipse, brake-kin | `topics/no-aids-driving.md` |
| No-aids Imola progress: autopilot benchmark, learned line, stalls | autopilot, AI benchmark, ILC, anti-stall, wall-clear, no-overlap, steer-gain | `topics/imola-no-aids-progress.md` |
| Final Imola analog settings and best clean laps (late November) | committed entry, trail circle, trail floor, line-obstacles, rejections | `topics/imola-final-analog-2026-11.md` |
| Controller competition: framework, frozen plan, paired runs | competition, leaderboard, paired, plan file, kill test | `topics/controller-competition.md` |
| Designed follower stalls, spin precursor, section and apex tests | designed, 640 m, 2570 m bend, precursor, sideslip, slide release, apex shift | `topics/controller-spins-and-sections.md` |
| Gears, rpm rule, bend exit, paired-record reconciliation, track-limit maps | gear hunting, neutral, rpm rule, band optimiser, first track-limit events | `topics/gear-shifting-and-excursions.md` |
| Follower simulator and car model; sideslip; the provoking setting; the `horizon` plan (`docs/third-model-plan.md`) | simulator, model fit, rear grip, sideslip mismatch, wheel forces, predictive control, horizon, fgrip, head-ahead, yaw damping | `topics/follower-model-calibration.md` |
| Car identification: what the fitted model predicts, why it misses slides, queue 80 null test | vehicle-id, system identification, horizon step 1, axle curve, analog-slew, wheel device, full-rate log, local velocity, physics step, speed sensitive steering, provoke, grip attribution, slip weight, speed profile planner, predictive controller | `topics/vehicle-identification.md` |
| Imola 2400 to 2900 m bend: what failed | throttle cap, curvature window, throttle gain, yaw-rise cut, bend | `topics/imola-bend-2400-2900.md` |
| Driving theory, reference books, radius comparison, parked model | Korf, IRDC, Pacejka, racing line, trail braking, friction circle, MPC | `topics/driving-theory-and-model.md` |
| UI navigation, tours, guards, suite, start-up delay, recognition, weather | navigator, page recognition, tours, suite, guards, display sleep, weather | `topics/ui-navigation.md` |
| Launcher, config, VIDEOMODE, layer, resolution tool | launcher, Documents\GTR2, relative paths, VIDEOMODE 18 or 72, layer, resolution | `topics/launcher-and-video-mode.md` |
| Game install, setup script, default environment, start-up crash | install layout, setup, ENVIRONMENT, crash, minidump, compatibility layer | `topics/game-install-setup-and-crash.md` |
| Hands-free Time Trial, Driving School challenges, wet levels | Time Trial, Driving School, lessons, Acceleration, wet levels, ghost | `topics/hands-free-and-driving-school.md` |
| Live monitoring, stop requests, telemetry yaw spikes, sibling repository | stall watcher, stop request, yaw window, dt, sibling conv repo | `topics/tools-monitoring-telemetry-and-references.md` |
| Planner grip, off-road excursions, the 32 s bend, 640 m stall (2026-11-28) | excursion, gravel, track limit, planner grip, downforce, braking lag, 640 m, 32 s bend, per-tyre friction | `topics/planner-grip-and-excursions-2026-11-28.md` |

## Use cases
- "Why is a lap slow?" Read `topics/no-aids-driving.md` (where the time goes in corners and the follower), then `topics/imola-no-aids-progress.md` (the autopilot benchmark).
- "Did we already test X?" Search the topic that owns X (table above). Each entry carries a verdict and its date.
- "What is known about the car's limits?" Read `topics/no-aids-driving.md` (envelope) and `topics/driving-theory-and-model.md` (the model, parked).
- "How do I run the game safely?" Read `topics/launcher-and-video-mode.md` and `topics/game-install-setup-and-crash.md`.

## Source documents (the full list, with reading depth, is in `SOURCES.md`)
`docs/controller-competition.md`, `docs/analog-driving.md`, `docs/follower-redesign-plan.md`, `docs/imola-slow-corner-2400-2900.md`, `docs/driving-theory.md`, `docs/ui-navigation.md`, `docs/launcher-and-config.md`, `docs/driving-and-driving-school.md`, `docs/setup-and-config.md`, `docs/game-install.md`, `docs/crash-and-compat-layer.md`, `docs/lap-session-monitoring.md`, `docs/telemetry-anomalies.md`, `docs/external-conv-review.md`, `docs/publishing.md`.
