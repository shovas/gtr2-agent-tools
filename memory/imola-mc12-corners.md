# Imola, Maserati MC12: what each corner does

Knowledge about behaviour, not driving instructions: the driver must not get corner-specific fixes (project rule).
Claims dated 2026-12-22; session ids and tables in plan 13 (`docs/optimum-implementation-plan-13.md`). Distances are along the `optimum_path_l66` path. Slope: region time per +1 % planned speed, **[T]** 31 randomised pairs, +- 1 SE.
Sideslip: peak on unchanged-speed laps, median / 90th percentile, degrees **[O]**.

| Corner (m) | Slope (s) | Sideslip | Notes |
|---|---|---|---|
| 470 | -0.056 +- 0.004 | 5.3 / 6.5 | gains; part of it is paid back next (total -0.034); slides on the cold first lap when planned too fast ([time-learner.md](time-learner.md)) |
| 660 | -0.031 +- 0.007 | 6.6 / 7.6 | slides when 470 is faster and this one slower |
| 1175 | +0.010 +- 0.003 | 5.2 / 5.8 | best near the unchanged plan (both directions cost) |
| 1480 | -0.060 +- 0.003 | 3.4 / 3.6 | gains; section factor keeps rising after lap 5 |
| 2095 | +0.009 +- 0.003 | 7.3 / 7.5 | faster entry costs the exit |
| 2615 | -0.041 +- 0.012 | 7.1 / 8.1 | slides on the step down after 2095; exit weave near 2660 m (off-tracks late in practice; from lap 11 on 16 of 17 laps, 2615 to 2950 m 8.27 s instead of 7.77, rest of the lap unchanged, 7 long practices, **[T]** 2026-12-24) |
| 3140 | -0.051 +- 0.002 | 3.1 / 3.8 | gear decides it, see below |
| 3885 | -0.027 +- 0.002 | 5.5 / 5.9 | gains |
| 4005 | +0.001 +- 0.005 | 6.3 / 7.9 | may gain into the next corner (not resolved) |
| 4525 | +0.005 +- 0.016 | 6.2 / 7.5 | **most dangerous**: faster entry snaps the exit (spins); exit kerbs; car may not recover |

- **[T]** (2026-12-23, block 210321) At 1130 and 3115 m the car goes from one turn straight into the opposite one: braking deeper there costs 0.18 and 0.10 s
  on the exit. At 2400-2700 and 4350-4750 m the same deeper braking gains 0.23 and 0.10 s (`--optimum-brake-keep-lat 0.7 --optimum-brake-keep-turn 20`).
- **[T]** (2026-12-24, blocks 072307 and 084942) 1175 and 2095 m on 15 L: 1 % over the learned speed makes the car drift 1.1 to 1.6 m outside its path at 1225 and 2135 m, the wide lift takes
  the throttle away, and it leaves slower. 1 % less carries 1.2 and 1.5 m/s more through. The other eight corners gain or hold with 1 % more; with 2 % the exits lose.
- **[O]** (2026-12-24) 3140 m exit: over the kerbs at 3120 and 3140 m the rear wheels leave the ground. 0 slides over 7 degrees in 62 laps at the learned speed, 10 in 52 at 10 % more, mostly on the cold warm-up lap.
  Arrival looks the same on laps that slide and laps that do not.
- **[O]** (2026-12-24, 20 laps) Bumps at 478, 2650, 2698 and 4600 m take up to half the load off the rear axle under full throttle; the wheels spin for 0.02 to 0.10 s and grip by themselves. The easing rule answered each
  with a cut that arrived 0.1 s later, when the load was back: 0.52 s of full throttle a lap. **[T]** Left on while the rear slips under 4.7 degrees (`--optimum-bump-hold`): 0.17 s a lap (ten alternate laps); up to 6 degrees: no better, slides.
- **[T]** (2026-12-24) Wheel load against a flat road, averaged over 25 m: dips 1.27 at 1700 m, 1.17 at 2600 m (1.25 in qualifying); crests 0.80 to 0.88 at 1650, 1825, 2250 and 2725 m.
  Over 0.1 s: 1.8 at 2600 m, 0.66 at 2250 m. In the dip at 2600 m the car turns at 23 m/s2 for 0.35 s in qualifying (load 1.6 times flat over that time), at 17 in practice. The track file's heights show the same places.

## Gear at 3140 m

- **[T]** 2nd is about 0.17 s faster than 3rd through 2950 to 3560 m (same driver: 13.01 to 13.14 s against 13.22 to 13.39 s).
- **[T]** The driver takes the lower gear only if the plan stays in it at least `--optimum-gear-stay` seconds; here the planned stay is 1.53 to
  1.58 s, so with 1.5 the choice flipped between sessions with tiny plan differences. 1.3 gives 2nd every time; no other corner is near (next 2.16 s).
- **[T]** (2026-12-23, block 162240) At 26.1 m/s planned the 1.3 s rule tips too: `optimum-m1` took 3rd in all four attempts, `--optimum-gear-stay-drive` 2nd in all
  three, 0.41 s a lap faster on the same practice. Counted 2026-12-24: of 22 practices with the clock learner and the
  1.3 s rule this was the only one that tipped at 3140 m (3rd at 3885 m came on three).
- **[T]** (2026-12-23) 3885 m: 2nd is 0.17 s faster than 3rd (3650 to 4350 m), but the driver predicts only 0.010 to 0.018 s and drops it under 0.012
  (`--optimum-gear-corner-predict`); that happens when practice has learned more speed. **[T]** (2026-12-24) Of this only 0.02 s come in this corner; 0.14 s come on the exit of 4005 m, which the car leaves in the same gear and the prediction does not see.
- **[U]** Better: let the driver's own estimate of the lower gear's time gain (0.196 s at 3140 m) decide near the threshold.
