# Hands-free driving, Time Trial laps and Driving School challenges (2026-11-10)

Source: `docs/driving-and-driving-school.md`, all 90 lines (read 2026-11-28). Summary; the sections are named.

## First hands-free lap and Time Trial save (2026-11-10)
- Fact: a Time Trial lap was driven by script (Imola GP 2004, Murcielago, 2:51.604) and saved. The file landed inside the game folder; `Documents\GTR2` was untouched.
- Built: `scripts/gtr2-drive-lap.py`, a rewrite of the earlier harness's control loop (pure pursuit on the AIW line; corner speeds from the bends ahead; duty cycles; gears from rpm). Standard library only.
- Fact: Open Practice validated the port: Imola, laps clean (no off-road samples, max offset 5.0 m), 171.4 s lap (the earlier harness 172 to 176 s).
- Fact: key pulses need the same timing as the earlier harness (a hold after key-up as well as key-down); a release at once overshoots the garage turn by 70 degrees.
- Fact: Time Trial starts the car on the main straight, already rolling at about 13 m/s, heading for the pit entry, then parks it in its box within about 15 s. The driver starts on the nearer route (racing line) and skips the first-gear step when the car is moving.
- Fact: the Time Trial pause menu has no Autopilot row; the `I` key (Toggle AI Control) does nothing there. Lap timing starts at the first start/finish crossing after DRIVE; the second completes the lap.

## Driving School, Acceleration lessons (2026-11-10)
- Fact: Level 1 passed with gold (0:13.914); Levels 2 and 3 gold. Level 4 to 7 (wet, less grip): not passed. Pass rule: beat the instructor's time, from a 15 s limit (the timer starts about 4.0 s after ATTEMPT).
- Fact: progress is stored inside the game folder: `stats.stc` (challenge progress), `Career.blt` (a track stat block), the profile's `DrivingSchool` lesson record. Written on game exit. With the relative-path config, Driving School progress stays in the install.
- Fact: a launch too early fails the challenge at once; the script now waits 3.8 s after its own start.
- Fact: the racing line steering (pure pursuit on the AIW line) keeps the car within 0.7 m of the line on dry Level 1 and wet levels up to 46 m/s.
- Fact (wet levels, unsolved): the car is reset by the challenge at a fixed point near x 31 to 42, z 139 to 140, about 10 s after the start, at about 45 m/s, in four fast runs (wet levels 4, 5, 6). A slow run (Level 7) reset at x 36 after 28 s. Level 6 at a lower duty went past without reset but was a time miss.
- Tested and not solved: pulsed throttle at duty 0.55 to 0.8 (too slow or spun or reset); a telemetry traction limiter (failed for every setting); removing the track-collision limit (`MaxTrackCollisionImpulse` 0; the reset still happened, so it is not a collision rule).
- Fact: the instructor's line is in `GameData\DrivingSchool\Anderstorp\A1_Level 4.dsi` (gzip, 281 records of 63 bytes at 20 Hz, 14 s). The AIW line is 4 to 5 m from it around x 40. Steering on the instructor's line (`--ghost`) keeps the car within 0.35 m there, but the reset still happened: distance from the instructor line is not the trigger.
- Untested working hypothesis: the reset follows the shift into 4th gear at high speed in the wet (test: `--max-gear 3`).
- Fact: the challenge passes need time within the instructor's time; the screen shows FAILED without a visible margin.

## Other facts
- Fact: the OBSERVE button opens the instructor's cockpit view on the second click.
- Fact: the `_DocumentsGTR2/` snapshot is kept because `CLAUDE.md` depends on it for the drift check.
- Not tested: other machines; Driving School progress on a second machine; Time Trial lap save with an Autopilot.
