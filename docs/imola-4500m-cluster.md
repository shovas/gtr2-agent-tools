# Imola 4500 m first-gear cluster

Offline analysis of the signal logs (2026-11-28). Scripts were run from the session scratchpad and are not committed. Data: six sessions (`signals_20261127_1*.csv`, laps 1 to 8, 48 laps with full coverage of 4548 to 4686 m), plus one lap-by-lap trace (`signals_20261127_111335.csv`).

## Geometry (AIW waypoints 835 to 890, lap distance from the main branch)

- 4337 to 4385 m: a gentle right-hand curve (heading change up to 3°, road width 5.6 to 9.8 m left).
- 4532 to 4620 m: a left-right sequence. Heading change of −15° at 4553 m (centreline radius about 19 m), then +13.6° at 4589 m (radius about 21 m). Total turn about 28°. Centreline radius stays between 19 and 28 m over the stretch; the road width at the centre is 4 to 12 m.
- Grip-limited speed on the centreline at an assumed 1.2 g lateral: 15 to 16 m/s at the two bends. This assumption is mine, not measured.

## Observed maneuver (one lap, `signals_20261127_111335`, lap 1)

| Distance | Speed (m/s) | Gear | Brake | Heading error | Note |
|---|---|---|---|---|---|
| 4374 | 58.8 | 4 | 0 | +5.1° | throttle full |
| 4390 | 57.6 | 4 | 0.39 | +3.0° | brake onset |
| 4439 | 46.2 | 4 | 0.71 | −0.2° | |
| 4502 | 35.6 | 3 | 0.66 | −4.0° | |
| 4533 | 24.5 | 3 | 0.37 | −8.6° | |
| 4563 | 17.0 | 1 | 0.11 | −19.2° | minimum speed, yaw −38°/s |
| 4594 | 21.2 | 1 | 0 | +19.1° | the sequence reverses |
| 4625 | 26.2 | 1 | 0 | +6.8° | |
| 4640 | 28.7 | 2 | 0 | +1.5° | shift to second |

The heading error swings from −19° to +19° in about 30 m. Steering goes −0.47, then +0.21. Sideslip peaks at 2.5°.

## Measured levers (48 laps, 4548 to 4686 m segment)

- Segment time: median 5.44 s, range 5.22 to 5.68 s.
- **Entry speed:** −0.046 s per m/s (r = −0.54). Entry speeds run 17 to 22 m/s, so the explainable spread is about 0.2 s.
- **First gear held at 4563 to 4625 m (11 laps):** median 5.49 s, against 5.44 s for the other 37 laps. The difference is 0.03 to 0.12 s in each entry-speed band. Within lap-to-lap noise and not established.
- **Brake onset:** the first brake sample above 0.3 is at 4369 to 4428 m (median 4401 m). Segment time vs onset: r = −0.05, no measurable effect. Peak brake is 0.72 to 1.00 (median 0.92).

## Interpretation

- The minimum speed (15 to 18 m/s) is close to the geometry-limited speed at an assumed 1.2 g. The low speed looks physically required by the line, not imposed by the controller. The 1.2 g figure is unverified.
- The controller's heading error swings by about 40° in 30 m at the two bends. That is the larger anomaly and is a candidate for controller or yaw-response work, not a measured time loss.
- Gear choice and brake onset are not measurable levers here. Entry speed is the only measured one, worth about 0.05 s per m/s.
- Recoverable time at the cluster from these data: at most a few tenths of a second, with the entry speed as the main lever. This is an estimate, not a confirmed gain.

## Learned speed reference (first draft, 4300 to 4700 m)

Median speed in 25 m bins over the six sessions, using only laps whose lateral error stayed within 4.5 m through 4300 to 4700 m (a rough clean filter, not the full track-limit rule). Scratchpad: `ff_profile.json`.

| Bin | Median speed (m/s) | Bin | Median speed (m/s) |
|---|---|---|---|
| 4300 | 56.3 | 4525 | 19.9 |
| 4325 | 57.6 | 4550 | 18.6 |
| 4350 | 58.8 | 4575 | 19.5 |
| 4375 | 59.7 | 4600 | 22.8 |
| 4400 | 59.2 | 4625 | 29.0 |
| 4425 | 51.9 | 4650 | 34.3 |
| 4450 | 44.7 | 4675 | 38.1 |
| 4475 | 37.8 | 4700 | — |
| 4500 | 27.2 | | |

Not validated: the reference comes from the same six sessions it describes, and it has not been tested against independent sessions or in game. It is a starting table for the learned feedforward profile, not a controller change.

## 1150 m side check

Track-limit events near 1,150 m fall on both sides of the road: 1,174 m on the left (offset +6.1 m against a 6.3 m left edge) and 1,215 to 1,246 m on the right (offset −8.5 to −9.5 m against a 5.4 to 5.8 m right edge). The guard-on heading error at 1,100 to 1,200 m (13 to 14° higher, two pairs) is a heading difference, not an edge result, so the side check does not settle its cause.

## Steering-to-yaw lag (system identification, 8 logs)

Cross-correlation of steering with yaw rate at speed above 40 m/s, scanning lags up to 40 samples. The best lag is 0.24 s in every log (median correlation 0.71). This is close to the 0.3 s in the notes. The scan step is coarse, so the 0.24 s is a lower-resolution estimate, not a precise delay.

## Held-out check of the speed reference (2026-11-28, scratch script removed)

- **Build:** per 25 m bin, the 75th percentile of the median speed across clean laps (no sample under 5 m/s and lateral error within 3 m) from the logs dated 2026-11-20 to 2026-11-25: 107 laps.
- **Test:** the 96 clean laps from 2026-11-26 to 2026-11-28, which the reference never saw.
- **Result:** 1,528 bins. Test speed minus reference: median −0.5 m/s, mean absolute 1.0 m/s. Only 3 % of bins were more than 3 m/s below the reference, and no bin was more than 3 m/s above it.

Reading: the reference generalises across sessions on this section, and a car on a clean lap does not exceed it. Limits: one car and setup; the reference is a percentile of what the car achieved, not a proof of what the grip allows; the target is the 75th percentile, so the car sits at or below it most of the time. It is not yet a feedforward speed profile for the planner. Next: test the reference as a feedforward input (speed target) in a session, with the feedback loop on, against the current planner.

## Game test: whole-lap speed plan as feedforward (pre-registered, 2026-11-28)

- **Plan:** `scripts/gtr2_ui/runs/plan_ff_train.json` (git-ignored, per machine): 197 points, lap length 4,918 m. Per 25 m bin, the 75th percentile of the median speed across 387 whole clean laps from 2026-11-20 to 2026-11-25. Clean means: at least 60 % of the lap covered, 95th-percentile lateral error under 3 m, no speed under 5 m/s.
- **Question:** does replacing the live speed target with this plan (`--plan-file`) reduce lap time or the number of stalls, with the committed preset unchanged?
- **Arms:** A, the committed preset (no extra flags). B, the same with `--plan-file scripts/gtr2_ui/runs/plan_ff_train.json`.
- **Design:** two pairs, alternating arm order, three laps per session, runner defaults (drive budget 590 s).
- **Measured:** stalls and stops; lap times of completed laps; track-limit events per lap; speed through 4500 m.
- **Success:** arm B completes its laps with no more stalls than A, and its median lap time is at least 1 s faster.
- **Stop early:** if arm B stalls in the first pair, reject the plan.
- **Not inferred:** the plan is built from the same car and setup. It is not a test of the 640 m stall mechanism, and a pass says nothing about other layouts. The validation of this plan on held-out sessions (the 4300–4700 m check above) is partial: only the 4300–4700 m section was checked.

### Attempt 1 (2026-11-28, `paired_planff.jsonl`): infrastructure failure, not counted

- Arm A sessions A1 (557 s) and A3 (540 s) completed three bend laps each, no spin, no stall.
- Both arm B sessions (B2, B4) failed before the driver started: `--plan-file` was given a relative path, and the driver resolved it from another working folder (`FileNotFoundError`). Under the runner's rules these are infrastructure failures and do not count.
- Rerun with the plan file's absolute path, same design, as attempt 2 (`paired_planff2.jsonl`). The attempt-1 arm A sessions are kept as records but are not part of the attempt-2 comparison.

### Attempt 2 result (2026-11-28, `paired_planff2.jsonl`)

- **Sessions:** A1 (`signals_20261128_133143`), B2 (`_134027`), A3 (`_134925`), B4 (`_135810`). Three bend laps each; no spin, no stall, no infrastructure failure.
- **Stop rule:** not triggered (no stall in arm B's first pair).
- **Lap times (laps 2 to 4, start to start, from the lap counter):** arm A 121.5, 122.4, 120.3 s (A1) and 120.2, 122.4, 121.8 s (A3), mean 121.4 s. Arm B 119.0, 117.9, 118.3 s (B2) and 117.4, 119.0, 118.0 s (B4), mean 118.3 s. Arm B is about 3.1 s faster on the mean, and faster in both pairs.
- **Success rule:** met on the pre-registered measure (no more stalls than A, and at least 1 s faster on median lap time).
- **Caveats:** two pairs only (n = 2 per arm, six timed laps each). The plan was built from the training days and tested on this car, so the test is not held out from the same setup. The gain is not yet replicated.

### Follow-up checks on attempt 2 (2026-11-28, offline)

- **Track-limit events** (from the session headers; the event at about 32 s is the start in every session and is excluded from the timed-lap count): arm A 4 and 4 in the timed laps (A1, A3), arm B 3 and 3 (B2, B4). Impacts in the headers: arm A 0 and 2 (A3), arm B 0 and 0. So arm B is not dirtier, and it has fewer events.
- **Cluster minimum speed, 4520 to 4600 m** (integrated distance, four laps per session): arm A 18.5 m/s in both sessions (A1 median 18.5, A3 median 18.5). Arm B 22.2 m/s in both (B2 22.2, B4 22.2). A gain of about 3.7 m/s at the cluster, which is well above the 1 m/s the apex test needed. The earlier apex test (arm A 18.1 to 18.2) used the live planner; this plan is what raises the cluster speed.
- **Reading and limits:** the plan keeps more speed through the cluster than the live planner, and the events do not rise. Four laps per session is still a small sample, and the lap-time gain and the cluster gain both come from one pair of sessions per arm. A further pair, and the same comparison on Donington, are needed before the gain is trusted.

### Replication pair (2026-11-28, `paired_planff3.jsonl`, one pair)

- **Sessions:** A1 (`signals_20261128_140754`), B2 (`_141702`). Three bend laps each, no spin, no stall.
- **Lap times (start to start, laps 2 to 4):** arm A 121.2, 121.2, 121.1 s (median 121.2). Arm B 118.4, 118.7, 140.0 s (median 118.7). B's median is 2.5 s faster, which matches attempt 2.
- **The slow lap is explained:** B's 140.0 s lap (373 to 513 s) peaked at 17.6 m off the line, an excursion; the 383.5 s track-limit event falls in it. The earlier 140.0 s figure in this pair is an excursion lap, not a pace difference.
- **Clean laps only (peak |lateral error| under 8 m), all six sessions:** arm A has one clean timed lap (121.1 s), because most of its laps peaked at 8 to 11 m off the line. Arm B has seven clean timed laps (117.4 to 119.0 s, median 118.4 s). Arm B is about 2.7 s faster on clean laps, and its laps stay nearer the line (peak about 6 m against about 10 m for arm A).
- **Reading:** the plan's gain holds on clean laps, and it also keeps the car closer to the line. Arm A's laps were mostly outside the clean filter, so the arm A median (121.2 s) is partly an excursion median. The clean-lap comparison rests on one arm A lap, so the result is a direction, not a measured size. Not tested on Donington.

### Two further pairs (2026-11-28, `paired_planff4.jsonl`)

- **Sessions:** A1 (`signals_20261128_142702`), B2 (`_143545`), A3 (`_144441`), B4 (`_145327`). Three bend laps each; no spin, no stall, no infrastructure failure.
- **All timed laps (laps 2 to 4 of each session):** arm A median 121.2 s (n = 6). Arm B median 118.0 s (n = 6). About 3.2 s faster.
- **Clean timed laps (peak |lateral error| under 8 m):** arm A median 121.3 s (n = 3). Arm B median 117.7 s (n = 5). About 3.6 s faster on clean laps.
- **Lateral behaviour:** arm A's laps peaked at 5.4 to 11.5 m off the line; arm B's at 5.9 to 9.2 m, most at 6 to 7 m. Arm B's peaks are lower in every session except one lap at 9.2 m.
- **Combined with the earlier pairs:** arm B is faster in every pair (about 2.5 to 3.6 s on the median). Clean-lap counts are still small for arm A (four in total across the batches), so the size of the gain has a wide uncertainty; the direction has held in four pairs. Not yet tested on Donington.
- **Correction (2026-12-24, found while reviewing `docs/postmortem-imola-mc12.md`):** arm A ran on learned maps stored by earlier sessions, which cost this driver about 4 s a lap (`docs/controller-competition.md`, "Memory test result"). Without them the live planner had lapped in 1:55.0 two days before, faster than arm B's 1:58.0. The plan won back part of that loss; it is not shown to beat the live planner.

## Not yet done

- Lateral grip of the car was not measured; the 1.2 g figure needs an envelope check (`docs/analog-driving.md`, envelope tool).
- The left-hand bend at 4553 m and the right-hand bend at 4589 m were not separated; the heading reversal is one event in the logs.
- The 4548 m track-limit event (offset −7.46 m against a 7.1 m right edge) is consistent with the boundary, but the cause of the heading swing has not been isolated.
- No in-game test has been run on this cluster.
