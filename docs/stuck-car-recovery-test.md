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

## Not yet done

- The harness (step 1) is not built.
- No game run has been made for this test.
