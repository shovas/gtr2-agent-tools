# AI cornering at the 4500 m cluster (offline comparison, 2026-11-28)

Scratch analysis, not committed. Data: the recorded AI lap `scripts/gtr2_ui/runs/ai_imola_mc12.csv` (lap 2, 759 samples, columns speed and `ax_lat`), mapped to lap distance by nearest waypoint on the same AIW line used for our logs. Our lateral acceleration is estimated as speed × yaw rate (`yawrate` in degrees per second) from `signals_20261127_111335.csv`, lap 1, and is an estimate: it includes sideslip effects.

## AI, lap 2 (4400 to 4660 m, 20 m bins)

| Bin (m) | Speed (m/s, mean / min) | Peak |ay| (m/s²) | Gear |
|---|---|---|---|
| 4400 | 61.4 / 61.3 | 7.1 | 4 |
| 4440 | 53.2 / 53.2 | 0.7 | 4 |
| 4500 | 28.8 / 25.6 | 5.5 | 0, 2 |
| 4520 | 24.6 / 24.3 | **15.3** | 1 |
| 4540 | 24.0 / 23.9 | **19.9** | 1 |
| 4560 | 26.1 / 24.5 | 11.3 | 1, 2 |
| 4580 | 28.2 / 27.9 | **20.4** | 2 |
| 4600 | 29.5 / 27.9 | 19.5 | 2 |
| 4620 | 33.3 / 32.5 | 12.6 | 2 |

The AI's minimum is about 24 m/s and it sustains 15 to 20 m/s² (1.5 to 2.1 g) through both bends, in second gear by 4580 m.

## Us, lap 1 (same section, estimated from yaw rate)

- At 4548 m: 20.1 m/s, yaw −16°/s, estimated lateral about 5.7 m/s² (0.6 g).
- At 4553 to 4563 m: 17.0 to 19.9 m/s, yaw up to −38°/s, estimated lateral about 11 m/s² (1.15 g).
- At 4579 to 4594 m: 18.8 to 21.2 m/s, yaw +19°/s, estimated lateral about 4 m/s² (0.4 g), and the heading swings.

## What this changes

1. **The 1.2 g grip figure in `imola-4500m-cluster.md` was too low.** The AI sustains 1.5 to 2.1 g on this section, so grip is not the limit at 17 to 24 m/s. The grip-limited speed on the centreline (15 to 16 m/s at 1.2 g) is revised to about 18 to 22 m/s at 1.5 g on a 19 to 22 m radius.
2. **The AI carries more speed on a wider arc, not a tighter one.** Its radius at 24 m/s and 20 m/s² is about 29 m, against the 19 to 22 m centreline radius. Its lateral load is high, its radius is larger. So the "twice our radius" statement (section 7 of the brief) is not what the data show for this cluster.
3. **Our car runs about half the AI's lateral load in the bends** (estimated 11 m/s² against 15 to 20 m/s² at the same place). The gap is in how much lateral load the car uses, not in grip.
4. **Entry is the shortfall:** we enter the cluster 4 to 6 m/s faster than the AI and then shed speed to 17 to 19 m/s, where the AI sheds to 24 m/s.

## Not established

- The AI is a different physics model (`docs/driving-theory.md`); its load does not prove the car can hold 2 g. It shows the game permits it on this line for the AI.
- The lateral estimate for our car uses yaw rate, not the accelerometer, and is rough.
- One AI lap and one of our laps. Both need more samples before a number is used in a plan.

## Our lateral load across laps (measured, 2026-11-28)

Scratch script, not committed: per-lap peak of |speed × yaw rate| through 4520 to 4600 m over the 12 most recent signal logs (55 laps with enough samples).

- **Peak lateral load per lap:** median 16.7 m/s² (range 12.7 to 27.5). The single-lap figure of 11 m/s² above was a low lap, not typical.
- **Minimum speed per lap:** median 17.4 m/s (range 15.3 to 18.5). The AI's minimum is about 24 m/s.
- **Same load, different radius:** our minimum-speed point implies a radius of about v²/a = 17.4² / 16.7 ≈ 18 m. The AI's implies about 24² / 20 ≈ 29 m. Both cars use about the same lateral load; the AI runs a wider arc at higher speed, and we run a tighter arc at lower speed.
- **Bias:** a per-lap maximum of noisy yaw-based samples is biased upward, so the peak lateral values are upper estimates. The radius comparison is more reliable than the absolute load.

So the gap is not grip or peak load. It is the line radius at the apex and the speed carried through it. The matched test is a line and entry change at the cluster (a wider apex radius with the same lateral limit), not a grip or power change.

## Pre-registered matched test (not run)

- **Question:** does a wider apex radius at the 4500 m cluster raise its minimum speed and lap time without new track-limit events?
- **Arms:** A, the current line (the committed Imola configuration, no change). B, the same line with the apex moved toward the AI's line offset where that offset lies inside the road (the AI's line is the reference for position only; the car's own controller does the driving, as the brief requires).
- **Eligibility:** a lap counts if it passes 4520 to 4600 m without a track-limit event and without an impact; the usual clean rule otherwise applies.
- **Design:** two pairs of eight laps (alternating arm order, same session time as the earlier paired runs).
- **Measures:** the cluster's minimum speed; the cluster's peak lateral load (speed × yaw rate, upper bound); clean-lap time; track-limit events.
- **Success:** arm B raises the cluster's median minimum speed by at least 1 m/s over arm A, with no more track-limit events, and the lap time does not get worse.
- **Stop early:** if arm B produces a track-limit event or impact in its first four clean laps, stop and reject it.
- **Not inferred:** a pass shows the apex change helps this cluster only; it does not show the same change helps elsewhere.

Run 2026-11-28; result below. The change is a flag (`--apex-shift`), not a track-parameter edit, so `scripts/gtr2_driving/track_params.json` is unchanged.

**Arm B target (from the AI's lap 2, offsets from the centreline, + = left, scratch script removed):** the first bend (4543 to 4548 m, waypoints 874 to 875) the AI sits at −3.5 to −4.8 m, on the right, inside a right-side edge of 4.9 to 7.1 m. The second bend (4574 to 4609 m, waypoints 880 to 887) it sits at −0.8 to +2.4 m. So the AI does not run wide on the cluster; it sits near the centreline with a 4 to 5 m right-hand offset on the first bend. Arm B should move our first-bend line to about −4 m (the AI's position) and leave the second bend as it is. The change is a single apex offset in the Imola line-opt zone 4350 to 4700 m, which the committed configuration already has; it must not touch the other zones.

**Implemented as flags, not a config edit (checked by dry run):** the existing `--apex-shift` option (positive = left) needs no code change. Arm A is the committed configuration with no extra flags (`--a ""`). Arm B is `--apex-shift -4 --apex-from 4538 --apex-to 4552 --apex-taper 12` (a 4 m shift to the right, from 4538 to 4552 m, easing back over 12 m). Command: `gtr2-paired.py --pairs 2 --laps 8 --a "" --b "--apex-shift -4 --apex-from 4538 --apex-to 4552 --apex-taper 12"`. The dry run shows the planned sessions and no game run has been made.

## Result: cluster apex pair (2026-11-28, `paired_apex_cluster.jsonl`)

Four sessions, eight laps each, alternating arms (A1, B2, A3, B4). Cluster minimum speed per lap (4520 to 4600 m, integrated distance, nine laps with data per session):

| Session | Arm | Median min speed (m/s) | Range (m/s) |
|---|---|---|---|
| A1 | A (committed) | 18.2 | 17.9 to 18.6 |
| B2 | B (apex −4 m) | 17.5 | 17.1 to 18.6 |
| A3 | A (committed) | 18.1 | 17.7 to 18.5 |
| B4 | B (apex −4 m) | 17.6 | 16.5 to 18.7 |

- Arm A median (pooled sessions): 18.1 m/s. Arm B median: 17.5 m/s. Difference: −0.6 m/s, the wrong direction against the success rule (+1 m/s).
- Track-limit events per session (whole-session header counts, not per-lap): A1 9, B2 6, A3 4, B4 9. Impacts 1 in each session. The per-session counts are not restricted to the cluster, so the event rule was not evaluated per lap.
- Lap times: all eight-lap sessions completed (1,135 to 1,152 s budget use); no spins, bend peak yaw 59 to 67°/s in both arms.

**Verdict: rejected.** Arm B does not raise the cluster minimum speed by 1 m/s; it lowers it by about 0.6 m/s. The stop rule for track-limit events in B's first four clean laps was not tripped on a per-lap basis, but the success rule fails, so the apex shift is not kept. The 4500 m cluster's limit is not the first-bend apex position at −4 m.

Not inferred: the result is for this 4 m shift on this cluster with eight laps per arm. A different shift or a different entry speed is untested.
