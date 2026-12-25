# The per-corner time learner

Claims dated 2026-12-22. Code `scripts/gtr2_driving/optimum/timelearn.py`; record: plan 13 from "Per-corner speed trial" on. Event-scoped, no stored map.

## Why it worked

- **[T]** The grip learner optimised how much of the tyres was used, not lap time. A randomised trial found six of ten corners faster with
  +2 % planned speed; the pattern lap beat the flat lap in 16 of 16 pairs (median 0.38 s; 20261221_234033 to 20261222_010001).
- **[T]** The gain is in braking and up to the minimum, often with no higher minimum speed; 1175, 2095 and 4525 m lose on the exit.

- **[T]** (2026-12-24) It stops short. Averaged over 28 practices, its own pairs still measure a gain for 1 % more speed where they end: 25 to 47 ms at 470 and 1480 m (x1.02 to 1.03), 33 to
  43 ms at 3140 m, 10 to 24 ms at 3885 m; 1175 and 2095 m are best near x0.995. In qualifying every corner 1 % faster gave 0.32 s a lap (block 20261224_011730), only 2095 m lost. Two
  per cent lost the exits (-1.1 s), so 1 % is the limit, with a ceiling of 1.025 for practices that learned more (`--optimum-corner-gain 0.01 --optimum-corner-gain-to 1.025`).
- **[T]** (2026-12-24) A pair times a corner only to the start of the next corner's region. Taking every pair at its word (`--optimum-pair-fit`: 470 m to x1.04, 2615 m to x1.043) gained 0.06 to 0.08 s
  in those regions and lost 0.2 to 0.3 s in the next ones. Rejected; a simulation without that carry-over had promised 0.06 s.
- **[T]** (2026-12-24) The *section* factor at 3000 m is unfinished too: 4, 8 and 12 % more in qualifying each gained about 0.07 to 0.10 s on the approach (`--optimum-finish`).

## Lessons from its failures

- **[T]** Freezing the section (grip) factors early gave back the gain: learn factors to lap 10, run the pairs beside them.
- **[T]** A spin at the last corner can end a practice (stuck car) and costs laps. Faster laps there ran at 8 to 10 degrees of sideslip before any spin, normal laps about 6.5:
  the faster side now closes at the corner's own normal peak + 1.5 degrees.
- **[T]** (counted 2026-12-24, ten-lap runs on 50 L) With the learner 13 of 51 runs had an off-track, 7 of these first at the last corner (4570 to 4590 m);
  without it 10 of 85, 8 of these first at 2590 to 2720 m. With `optimum-m1`'s settings 6 of 25. The rule above lowers the risk, it does not remove it.
- **[T]** A slide on a *slower* probe came from the step down after a faster previous corner, not from the corner (660 m: 12 of 13 such laps,
  0 of 51 others). Corner changes now blend over 150 m, and such a slide closes nothing.
- **[T]** A one-sided pair (one side closed) must be divided by the probes actually driven.
- **[O]** Its probes make the grip learner end 2 to 3 % lower at 1500 and 3000 m.
- **[T]** (2026-12-23) The section factors were meant to be held within a pair since `a5c974e` and are not: the end-of-lap learner overwrites the hold in
  the same loop (logged plan of six pairs). `optimum-m1` was adopted that way. Effect small: 0.4 % rms against 1.7 % asked.
  A repair must let the cut after an incident through at once (8 of 31 practices had one).
- **[T]** (2026-12-23, 57 pairs) The corner before pulls a corner's time by at most 0.013 s per 1 %, the corner after by nothing that shows.
- **[I]** (2026-12-23, simulation) Orthogonal pair patterns gain nothing over random signs; a 1.5 % probe with the 1 % step does, and so
  do two steps where the last pair and the mean of all pairs agree. Stepping by the mean alone overshoots where the worth of speed fades. **[O]** 1.5 % practices slid as often as 1 % ones, pair noise in seconds no larger.
- **[T]** All first-version events used seed 1: one exploration history only. Vary `--optimum-time-seed`.

- **[O]** (old practice rule, before 2026-12-22 evening) A smaller probe (1 %) did not stop practices voiding: the learned multipliers still climb in corners with little sideslip room
  (20261222_160000). Next: cap each corner's requested speed from its own normal sideslip.

## Checked and not worth building (2026-12-22, about 590 laps of logs)

- **[T]** Credit to neighbouring regions: same signs as own-region credit where resolved, 2 to 4 times noisier. 470 m is overstated by about 40 %.
- **[O]** Exit speed as a value of the exit state: explains little of the next region's time (pooled laps, held out by session).
- **[I]** (calculated from the plan) A velocity-squared feasibility pass: with the 150 m blend a 3 % step adds at most 1 m/s2 of braking demand.
- **[O]** Only 4 spun laps against 16 that got through: at the last corner no approach signal separated them until about 15 m before the slide,
  and the existing `SlipWarning` also fired on 11 of the 16.
- **[I]** (synthetic track) A pooled estimate of each corner's slope beats the fixed step by about 0.04 s with fewer wrong steps: bundle it with
  the next change that needs a game test.
- **[U]** Probe designs matter little while each corner is judged on its own region; approach and exit multipliers would double the unknowns for
  three pairs.

- **[T]** (2026-12-23) Four pairs instead of three (`--optimum-time-learn-from 2`): 0.077 s paired gain at 0.7 SE after two event pairs, stopped by
  its rule. Not shown to be worthless: the events are too noisy for a change this size.

- **[O]** (2026-12-23, 76 pairs) More speed pays less the more is already asked: each 1 % lowers a corner's worth by about 0.015 s per 1 %. Simulate a learner
  with that fading, or its gain comes out more than twice too large (package: 0.11 s expected, 0.04 s with it).
- **[T]** (2026-12-23) Learner package (`--optimum-time-hold`, probe 1.5 %, `--optimum-time-agree 0.06`): four practices complete without a track limit, but
  worth only about 0.04 s, so no matched events. **[I]** Any learner of these multipliers can add about 0.10 s at most: look elsewhere for the pole.

- **[T]** (2026-12-23) "Events differ by how much planned time their multipliers take off" (r 0.95, five events) did **not** hold on the seven matched
  `optimum-m1` events (r 0.2 with the mean lap, 0.4 with the best). **[O]** (same evening) With the section factors included, the plan a practice hands over goes with the event's best lap at 0.92 (eleven events). A practice
  incident can cut five sections at once and slow all of qualifying by 0.65 s (20261223_152339): laps with an off-track should not teach.

## Where the events differ (2026-12-22, seeds 4 and 5 against four controls)

- **[T]** Control time per corner region repeats to 0.002 to 0.02 s between events, so a region comparison shows a learner's effect far more sharply
  than the lap time does (boundary crossings of `opt_s` in the full log).
- **[O]** Both seeds gained alike at 470 m (-0.12 to -0.14 s) and 1480 m (-0.08 s), and at 3140 m (-0.12, -0.08 s). Seed 5 lost mainly where a slide
  had stepped a corner *below* nominal (2095 m +0.05 s at 0.98, 2615 m +0.03 s at 0.99).
- **[O]** The 2095 m trigger was marginal: 8.8 degrees at about nominal speed, late in practice, on a lap with more sideslip in several corners. The
  base driver exceeds 7.5 degrees there on 25 % of 88 laps and 8.5 on none. **[I]** Peaks drift up through a practice, while the corner's limit comes
  from the whole session's median, so late laps trip it.
- **[T]** (replay, 2026-12-22) Taking the corner's normal from its last three normal laps, or raising the limit by what the lap's other corners ran
  over theirs, asks the same as now on all six failed practices, and leaves 2095 and 2615 m one step higher on seed 5 (seed 4 unchanged).
- **[I]** (2026-12-23) The simpler one (last three) helps one practice of six, by about 0.02 s: last in the plan's order, only together with another
  change ("Plan now", step 3).
- **[T]** (2026-12-23) Learned speeds are learned on warm tyres. Applied from the start of qualifying, the chicane at 470 m slides on the cold first
  lap (25 of 28 sessions, 0 of 36 without the learner; counted again 2026-12-24 over December 22 to 24: 123 of 144 qualifying sessions, two of those
  laps with an off-track). This was the race breach. **[O]** What separates them completely is the planned speed at 431 m,
  section factor times multiplier: 41.7 m/s and up slid, 41.4 and down did not.
- **[T]** (2026-12-23) `--optimum-cold-scale` (increases in proportion to rear tyre warmth) passed: lap 1 slid 6 degrees in three qualifying sessions
  and in one 10-lap race run on 50 L, where laps 2 to 10 were 0.41 s faster than L.86's. Race model `optimum-m1-race`.
- **[O]** (2026-12-23) With one seed, three events ended within 0.01 on every multiplier and scattered by 0.05 s; different seeds by 0.12 s.
- **[T]** (2026-12-23, alternate-lap screen) 1.04 instead of 1.03 at 1480 m is 0.03 s faster: three pairs stop short where all agree. 3140 m not
  resolved.
- **[T]** (2026-12-23) The car drives only 0.1 to 0.2 % faster when 1 % more is asked, with the minimum speed unchanged: judge a change by what was
  driven (`opt_vplan` against speed in the full log), not by the multiplier.
- **[I]** (2026-12-23, 47 practice pairs) The learner ends about 0.13 s short of its own caps outside the last corner (`scripts/gtr2-learner-budget.py`), mostly at 3140 and 1480 m: the
  1 % step is small beside what one pair already shows. Table in plan 13, "What the learner leaves".
