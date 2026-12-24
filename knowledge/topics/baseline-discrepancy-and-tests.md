# The 1:52.66 baseline discrepancy: excursion maps, the zone test, and the old-build reproduction (2026-11-27)

Source: `docs/controller-competition.md`, lines 705 to 942 of 1222 (read 2026-11-28). Summaries; full text in the sections named.

## Where the first track-limit events fall (lap-check records, 127 first events) (2026-11-27)
- Fact: first events cluster at 450 to 749 m (60 of 127), at 2100 to 2149 m (17), 3900 to 3949 m (9), 1150 to 1199 m (8).
- Fact (from signal logs, four exit-test sessions): **700 to 749 m** (127 events): lateral error about -7 m, heading -4 to -10 degrees, steering -0.25 to -0.35 two seconds before. **1150 to 1199 m** (81 events): lateral error -6 m, heading +12 to +21 degrees, steering small. The excursion covers about 1100 to 1250 m.
- Fact (traced in time): at 700 m there is no braking. The car is at 47 to 51 m/s at full throttle with a sustained heading error of -13 to -15 degrees; the throttle lifts from 1.0 to 0.3 and the steering spikes to -0.7 to -0.96 at the edge crossing. Full lock comes after the excursion starts (an earlier reading had it before; corrected).
- Fact (traced in controls, 1150 m): 3.3 s before the crossing the car is at 48 m/s, full throttle, gear 3, steering -0.44 to -0.52. About 2.2 s before: throttle to 0.3, steering to full lock, gear 0 (neutral) during a downshift 3 to 2 or 3 to 4. About 1.1 s before: 11 m off the line, 38 m/s, yaw swinging. The speed loss (48 to 35 m/s) is larger than a shift or a lift explains.

## Controlled tests of the 1150 m excursion (2026-11-27)
- Downshift association (offline, 28 sessions): 65% of downshifts at 1100 to 1250 m are followed within 2 s by an excursion, against 25% of sampled non-shift points. But it runs both ways (197 of the excursions began before the shift), and entry speed is a confound.
- **No-downshift screen** (`--no-downshift-zone 1100 1200`, two pairs, pre-registered; first attempt failed by a float-versus-track-point bug, excluded and kept as `bugged_nodown_attempt1.jsonl`): excursion laps 7 against 2. **Rejected by its rule.** Blocking the downshift did not remove the excursion and added excursions.
- **Lift-rate screen** (`--lift-zone 1100 1250 --lift-rate 0.5`, two pairs, pre-registered): excursion laps 5 against 1; clean laps about 1.3 s slower. **Rejected by its rule.**
- Heading onset (incumbent, six sessions): 93 onsets of heading crossing -10 degrees at speed over 30 m/s; steering -0.34 median. Ordinary turn-in, not a distinct trigger.
- Heading-window predictor (heading -13 degrees or less, steering within 0.5, speed over 30 m/s): 38% of windows end in an excursion. Weak, not a usable trigger.

## The 1:52.66 lap against a typical lap of the same configuration (2026-11-27)
- Fact (distance-aligned cumulative time, the best clean lap against a paired A1 lap): the gap grows in steps: +0.5 s by 1000 m, +1.5 s from 1000 to 1500 m, +1.1 s from 2000 to 2500 m, about +2.2 s from 3000 to 4500 m (total +5.83 s at 4500 m). The steps line up with the 2400 to 2750 m zone and the excursions, but this is one lap against one lap.
- Fact: the typical lap of the committed configuration is about 7 s slower than the 1:52.66 best. So some of the gap is selection (a best-of-many lap).
- Fact: the committed Imola entry at HEAD does not contain the 2400 to 2750 m zone. Commit `c9982e5` added it and recorded 1:52.66; commit `8698c04` reverted it after a confirmation with 0 of 12 clean laps.

## Qualification: the 2400 to 2750 m zone restored (2026-11-27, one pair, pre-registered)
- Time at 2750 m: committed 67.38 s, with the zone 68.61 s. The zone is 1.23 s slower at the end of its range, with no track-limit laps in either arm. **Rejected by its rule.**
- Consequence: restoring that option alone does not reproduce the 1:52.66 advantage in the current build.

## Old-build reproduction (2026-11-27, pre-registered rule)
- Worktree `gtr2-agent-tools-c9982` at commit `c9982e5` (the 1:52.66 build), arm A options, direct lap-check call (the paired runner did not exist at that commit).
- Rule: mean at or below 116.0 s means a code regression; at or above 119.0 s means the code is not the cause; between is inconclusive.
- Session 1: laps 117.11, 158.75 (slow lap), 120.04, 117.30, 116.38, 116.92 s; mean of normal laps 117.55 s; lap 7 not completed (lap-check timeout, a setup problem). Inconclusive by the rule.
- Session 2: laps 122.13, 121.92, 122.35, 122.37, 123.07, 123.08 s (also a timeout in lap 7). Mean 122.5 s.
- Combined: session means 117.6 and 122.5 s (a five-second spread within one build), overall about 120 s, the same as the HEAD paired sessions (119.6 to 121.8 s). Rule outcome: the code is not the cause.
- Conclusion (observation, two sessions per build): the 1:52.66 build's ordinary lap is about 120 s, like HEAD. **The 1:52.66 lap is a single tail lap, not a typical lap.** The target 1:50.8 is about 2 s below the best lap of that build and about 9 s below its typical lap. It needs a change in the distribution.
- **Correction (2026-12-24):** session 2 and HEAD's paired sessions ran on learned maps stored by earlier sessions, which cost about 4 s a lap. Without them the ordinary lap was 1:55 to 1:56 (`docs/controller-competition.md`, "Memory test result"). Nor was the 1:52.66 a single tail lap: the last four laps of its session ran 1:52.66 to 1:53.02, all clean.
- Session-to-session spread (about 5 s) is larger than the build difference (about 2 s). One- or two-second single-session comparisons are not interpretable.
