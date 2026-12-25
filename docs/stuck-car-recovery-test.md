# Stuck-car recovery: test protocol (pre-registered, not run)

Status: the `--stuck-launch` option is committed and has never been verified with a stuck car (`docs/analog-driving.md`, the stuck-car item in the open list). This note sets the test; it does not run it.

## What exists and what is missing

- `scripts/gtr2-drive-lap.py`: `--recover` backs out, `--stuck-launch` holds the engine speed at `--stuck-rpm` (0.55 of the limit) in reverse and slips the clutch for 1.2 s, then lets it out over 0.6 s. `--trap-escape` is the gravel/sand version.
- Missing: a way to put the car in a stuck state on demand. The earlier forced-spin idea (`--debug-stop` plus a forced spin) is listed in `docs/analog-driving.md` as needed but is not built. Without it, a stuck car can only come from a real run, which is rare and not repeatable.

## Question

Does `--stuck-launch` return a stationary car to normal racing from (a) gravel or grass, in reverse or first, and (b) a pit-exit stall, without a second intervention?

## Build needed first (no game time)

1. A harness that places the car at a chosen point (for example the pit exit or a grass verge at a known waypoint) with the engine running and the gear in neutral or reverse. Check whether the game's own save/reset tools can place the car, or whether the harness must drive the car onto the grass by a known steering and throttle sequence. Reading the stuck state from the logged speed and position is already possible.
2. Evidence first: write the signal log before any recovery step, so the state at the stall is preserved (the protocol needs this).

## Arms and sessions (once the harness exists)

- Arm A: `--recover --stuck-launch` (the committed setting).
- Arm B: `--recover` alone (no clutch slip, no held rpm).
- Two stuck positions (gravel in reverse, grass in first). Four sessions per position, alternating arms.

## Measured

- Time from stop to moving again (speed above 2 m/s).
- Whether the car is back on the racing line within 20 s.
- Number of recovery attempts and whether any new stall occurs before the next lap.

## Success and stop rules

- A arm passes when all four sessions per position are moving within 20 s and complete the next lap without a second stall.
- If arm A stalls in the first two sessions at either position, stop and record the failure with its signal log. Do not retry the same setting more than twice.
- A pass is not a claim of general recovery: it covers the two positions tested only.

## Offline recovery-logic test (2026-11-28)

- **Built:** `scripts/gtr2_driving/recovery_model.py`, a replica of the recovery trigger and phases in `scripts/gtr2-drive-lap.py` (stillness timer, reverse, forward, attempt limit, 90 s reset, with the driver's defaults: 2 s stillness, 7 m back-up, 9 s reverse limit, 6 attempts, 90 s window, no trigger before 20 s). Tests: `scripts/test_recovery_model.py`, nine cases, all passing (`python -I scripts\test_recovery_model.py`).
- **Covered:** the stuck state recorded in `docs/designed-follower-640m-stall.md` (Donington A3: stationary from about 135 s) triggers a reverse about 2 s after stopping; a 1.5 s stop does not; a moving car never triggers; nothing before 20 s; reverse ends at the distance, or at 9 s; the attempt limit gives up; the count resets after 90 s.
- **Not covered, and not proved:** the model's forward phase ends when the car is moving at 1 m/s or more. The driver's forward phase ends on its own conditions, which the model does not copy. Any change to the driver's recovery block must be mirrored here. The model does not drive the car, so it proves the logic's conditions only, not that recovery works in game.
- **Still needed:** the in-game test (arms and sessions in this document). The stuck state has to be produced on demand for that, which is still not built.

## Not yet done

- The harness (step 1) is not built.
- No game run has been made for this test.

## Engine restart after a stall (2026-12-22)

- **Fault (observed):** every stuck-car void on file from 2026-12-20 to 12-22 that was checked shows a stalled engine and alternating restart tries.
  The try counter never reset, so a second stall began by pressing Ignition (switching a working ignition off), and the session's "stopped moving"
  check (8 s) ended the run before the next try that would switch it on.
- **Fix:** the counter resets while the engine runs; each stall starts with the Starter alone and every further try presses Ignition first; the
  "stopped moving" check waits for the first four tries.
- **Tested in game** (`--debug-stop 150 10 --debug-stall 153`, the new test hook that switches the engine off): the engine was restarted, stalled
  twice more while reversing and restarted again, and the three laps completed (20261222_232811). Not tested: a car stuck on grass or gravel.
- **On grass, in real use (counted 2026-12-24 from the full logs):** eight stalls after spins in three practices (20261223_003629, 20261223_152339, 20261224_000457), each restarted
  at the first try after 3 to 4.5 s; two of the practices finished their ten laps, the third stopped at its sixth off-track. In gravel there has been none since the fix.
- **At the garage barrier:** nothing restarted the engine in the first 20 s until 2026-12-24, 02:13 (20261224_002712 was lost to it). Since then one stall there: 12 tries in first gear pushed
  the car 4 m along the barrier in 80 s, then it drove a clean attempt (20261224_093541).
