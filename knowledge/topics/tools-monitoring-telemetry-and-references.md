# Lap-session monitoring, telemetry anomalies, and the sibling conversion repository (2026-11-25 to 26)

Sources: `docs/lap-session-monitoring.md`, `docs/telemetry-anomalies.md`, `docs/external-conv-review.md` (all read 2026-11-28).

## Live monitoring and stop requests (`docs/lap-session-monitoring.md`, 2026-11-25)
- Built: the driver writes `runs/live_status.json` once a second; `scripts/gtr2-watch.py` prints alerts (still, recovering, attempts, lap, stale) and, with `--stop-on attempts` (the default), writes a stop request the driver obeys; the campaign runs the watcher per session and stops after a stop request.
- Fact (live test, 2026-11-25, one 12-lap session with a manually written stop request at about 240 s): the driver ended the run with the outcome `stop requested` within 3 s; the watcher reported a stale status 3 s after the last write; the campaign started no second session and exited with code 0. vJoy button release was checked separately (game closed).
- Caveats: "still" (4 s) has false alarms for deliberate stops; "lap" (150 s) can trip on a slow first lap; the watcher cannot tell a frozen driver from a stalled car; three recovery attempts may end a session that would have recovered.
- Failures seen on 2026-11-25 after 17:00 (infrastructure): a timed-out run left the game open on a non-menu screen; the lap check's timeout hid the driver's output; a leftover recovery process held the vJoy device once; `gtr2-recover.py --force --revert` once hung for more than 10 minutes.
- Rule: after any hung run, stop the runner and recovery processes, close the game, revert the game folder with git, confirm the vJoy device, run a control with committed settings, then the test.

## Telemetry anomalies: the yaw rate (`docs/telemetry-anomalies.md`, 2026-11-26)
- Fact (a spike): at 898.27 s on one lap the logged yaw rate jumped 38, 356, −179 and −28 deg/s over three samples, with front grip reading 0.0. The position track (about 4 m per sample, whole metres) is too coarse to confirm or disprove a 356 deg/s rotation.
- Fact (the cause, in the driver): the yaw rate was `wrap(yaw − prev_yaw) / dt` with `dt` the wall-clock time between two telemetry reads, with no lower bound on `dt`. Two reads close together turn a small yaw step into a large rate. Offline (steady 30 deg/s, reads 1 to 120 ms apart): the one-read estimator reaches about 100 deg/s at worst; a change over at least 0.05 s stays within 32.
- Fact: of 382 logs, 319 samples have |yaw rate| of at least 150 deg/s; 309 of them are in sustained runs (real spins). Only 5 are isolated spikes.
- Built: `--yaw-window SECONDS` (default 0 = old behaviour). The steering law reads the same yaw rate, so any experiment with it must be a new arm, not a replacement of the baseline.
- Open: log the read gap `dt` per sample; measure whether the isolated spikes move the steering command; decide the default only after a paired comparison.
- Frozen plan outliers (2026-11-26): the 38 m/s maximum in the plan-acceptance test came from comparing `target_v` with `plan_speed`, which the frozen plan does not replace; large `plan_speed` values sit where the live planner has no limit (start of lap 1 and the main straight), and most of the largest differences are in the pit-exit chain, which the plan does not cover. The acceptance check should compare `target_v` between two plan-applied sessions and exclude the pit chain.

## The sibling conversion repository (`docs/external-conv-review.md`, 2026-11-25)
- Read-only review at the user's request; nothing copied, nothing changed.
- Fact (heading convention): the replay and ghost heading in the sibling is `atan2(dx, dz)`, which is 180 degrees from our `atan2(−dx, −dz)`. The offset is constant, so heading error and sideslip are unaffected; it matters only if a logged heading is compared with the game's replay heading.
- Use: the game's replay of our runs gives an independent position and heading record that could check our coordinates, heading convention and sideslip sign. It has no velocity, wheel load or sideslip.
- Weak: a steering channel in the ghost frames correlates with the steering input (median |r| 0.50 across 12 ghosts) but units and sign are unknown. A recorded time-trial ghost can inform how steering relates to yaw; it must never become the controller's path (the rule against using the game's AI path).
- Not relevant to driving: archive, mesh, texture and media conversion.
- Ideas (not started): compare our sideslip sign against the game's replay heading on straights and in the bend; read a recorded ghost only as a steering reference.
