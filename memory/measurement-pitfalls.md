# Measurement and analysis pitfalls (each one has cost a wrong conclusion or nearly)

Claims dated 2026-12-22 or earlier.

- **[T]** In the full log `vx`, `vz` are car-local (forward = -vz): their angle is sideslip, not heading. Track heading comes from x, z.
- **[T]** Run records' `time` is the driver's clock (a sample about every 0.023 s). Margins under 0.05 s need `game_time` (since 2026-12-22).
  Within a lap the two clocks agree to 0.002 s; `game_dt` is a timer wrapping at 0.502 s, not a time step.
- **[T]** The samples of a full log (about 44 a second) are not independent: take errors from whole laps, sessions or events.
- **[T]** Never bin on a variable the treatment changes (for example applied steering that contains the random offset).
- **[T]** A filter that drops outlier laps also drops incidents: report incident rates beside the clean-lap effect.
- **[T]** Check what a learned value comes from: an identical seed in every event means one experiment repeated.
- **[O]** Discrete decisions near a threshold (gear choice) look like random event-to-event spread; look for them when two equal drivers differ.
- **[T]** A run's full log can be a second off its run id: take the file name from `run_<id>.json` (`files.full`). It is so for 67 of the 583 runs from December 17: a count that pairs by name loses one in nine without a word.
- **[T]** Add the lap times with a tool, never by hand (one event mean was reported 0.09 s wrong).
- **[I]** A failure rate near 4 in 10 cannot be judged from one or two runs: screen practices alone, many of them, before full events.
- **[O]** Event means differ by about 0.09 s between equal drivers: two events a side give a weak error estimate (pass rule: `docs/current-mission.md`).
- **[T]** (2026-12-24) Sort logs by the driver that drove, not by date: 90 pursuit control and test sessions of November 26 to 28 were counted as `designed`. The
  signal log's `br` column names the driver from November 28 on; before that the `paired_*.jsonl` records do, by log file name.
- **[T]** (2026-12-24) A control that is slower than its own past is a fault, not a baseline: from November 26 to 28 the first driver ran on maps stored by
  earlier sessions and lost about 4 s a lap, and three conclusions were drawn against it. Say which learned memory each side of a comparison starts from. It came back on December 9: `designed`'s controls loaded a map that
  `optimum` had just written to the same file and lost 4 to 12 s a lap. Drivers must not share a memory file.
- **[T]** (2026-12-23) Number the laps of a full log from all its rows, then filter: numbering after dropping rows without a path position made a
  first-lap event look like a second-lap one, and the wrong cause was reported.
- **[I]** (2026-12-23) The learner's event means scatter by about 0.12 s with its seed: the event pass rule resolves only about 0.17 s at nine events
  a side. Do not queue matched events for a change worth a few hundredths; screen it inside an event, or pair the seeds. **[O]** Sharing the
  seed helps less than hoped: paired differences scattered by 0.04 s in one test and 0.16 s in another (two pairs each).

- **[O]** (2026-12-24) Never copy `scripts/` as a folder: `gtr2_ui/runs` inside it holds tens of GB of telemetry, and the copy ran two minutes while the car was driving.
  For a trial copy use `git archive HEAD scripts` (77 MB).
- **[O]** (2026-12-23) A scratch table with the column headings in another order than the values read as "the car follows 1:1". Print a manipulation
  check beside the outcome and compare it with the expected value before believing either.
- **[T]** (2026-12-24) Compare on the same fuel: a litre is worth about 0.01 s a lap (22 L less 0.2 s, 32 L less 0.35 s, same driver). The report's list of
  gains had left out 0.35 s because it ran from laps on 50 L to a lap on 15 L.
- **[T]** (2026-12-24) Split by speed and by day before calling two groups equal: over all hand-backs at 2400 to 2950 m the car went off as often
  with the countersteer reversed (12 of 15) as with it kept (21 of 28), but the kept ones were mostly at 38 m/s, lost either way. Under 30 m/s: 10 of 13 against 3 of 7.
- **[T]** (2026-12-24) A gain is largest in the test that adopted it: the time learner gave 0.30 s over its three proof events and 0.23 s over all seven. Quote the later figure too.
- **[T]** (2026-12-24) A counting window must not take in a gear change: a faster car shifts earlier, and the shift's throttle blip was counted as an exit weave (1 to 3 % of qualifying laps a day to December 22 became 73 % on December 24; with the window closed before the shift 26 %).
