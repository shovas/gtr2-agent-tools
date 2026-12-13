# `optimum` under plan H, part 2 (2026-12-10 to 2026-12-11)

Sources: `docs/current-mission.md` (H.51 to H.86, each with its log name), `docs/optimum-implementation-plan-8.md` sections 1.10 and 1.11 (revisions 8 and 9). Part 1: `knowledge/topics/optimum-plan-h.md`.

### Reference ladder (each a pass under the user rule)

| Model | Adds | Mean (10 clean) | Session |
|---|---|---|---|
| B_f89 | B_g14 + `--optimum-gear-own-brake --optimum-s-cont` | 1:51.40 | H.50, H.63 |
| B_sl20 | + `--optimum-slip-load 0.2` (the slip governor reads only wheels at 20 percent or more of the mean load) | 1:50.83 (-0.57) | H.68; 1:50.89 H.72 |
| B_z105 | + `--optimum-brake-decel 10.5 --optimum-lat-max 24` (rebuilt braking zones, after the H.78 fix) | 1:50.70 (-0.13) | H.81 |
| B_p106 | the plan scale (second `--optimum-pedals`) 1.06 (was 1.05) | 1:50.53 (-0.17); M3 reached; first lap under 1:50 (109.99 s) | H.84 |
| **B_ff19** | steering feedforward 1.9 (was 1.8; 1.9 had failed on B_safe, safe after the slip-load filter and the zones) | **1:50.27 (-0.26)**; best 1:49.79; A/B -0.61 (H.96) | H.98 (H.97 off at the 1940 m corner) |

B_p106's full `--extra`: `--optimum-path scripts/gtr2_ui/runs/optimum/optimum_path.npz --optimum-steer --optimum-ff 1.8 --optimum-slip 0.6 --optimum-pedals 1.025 --optimum-pedals-lam --optimum-wide 1.0 --plan-file scripts/gtr2_ui/runs/optimum/optimum_plan_lam.json --plan-file-flying --optimum-pedals 1.06 --optimum-slip 0.40 --optimum-gear-ahead --optimum-blip 0.2 --optimum-gear-rpm 0.92 --optimum-gear-lat 14 --optimum-gear-lat-win 0.5 --optimum-gear-brake-only --optimum-gear-own-brake --optimum-s-cont --optimum-slip-load 0.2 --optimum-brake-decel 10.5 --optimum-lat-max 24` (run through `gtr2-explore.py --kind none --laps 10 --offtracks 1 --extra="..." --run`).

### Findings

- **The `later_braking` step bug (H.78)**: the H.30 rule kept a point cornering at more than half the zone's lateral level at its old speed while the points before it were raised: an impossible 92 m/s2 step at s 3065 to 3070. H.65 and H.78 left the road there at 7 to 9 m/s. Fixed with a backward feasibility pass; **H.65's rejection of the rebuilt zones was the bug**. Lesson: check every rebuilt plan offline (`validate_plan`, revision 9) before a game session.
- **The base `v_lam` plan is itself infeasible at two points** (`validate_plan`): 14.1 m/s2 braking at s 260 (measured 13.4 at pedal 0.8+) and 10.0 m/s2 drive at s 4540 (measured about 6). Phase P card P0.
- **The 1940 m corner (x -530 to -540, z -410 to -430) is the recurring limit**: 9+ sessions left there. Diagnostic (failed against clean passes, path s 3840 to 4080): approach and braking identical; the first separation is mid-corner at s 3980: clean throttle 0.29, failed 0.52 to 0.86 at more steer; then the front lets go (front grip 0.14 to 0.39) and the car runs wide: **power-on understeer**. The front grip there is at the governor's 0.40 trigger. Every change that lifts less or brakes less there fails at once (governor 0.30, wide lift 1.5 m, B_clean, B_clean + slip-load).
- **Withheld throttle per lap on B_sl20** (H.72, `opt_why` column): pedal still rising 2.43 s, slip governor 1.68 s, wide lift 0.82 s (intervention time, not recoverable time).
- **The optimistic plan works as a throttle demand**: exits capped at the measured drive (H.74, plan lap 106.0 to 108.4 s) were +0.26 s. Lowering the plan lowers the feedback's push. Planner and controller must change together (phase P).
- **Measured drive is below the book** everywhere (full throttle on the straight, 22 133 samples): book +51 percent at 25 to 30 m/s, +10 to 20 percent at 30 to 55 m/s. The feedforward still uses the book.
- **Measured braking on B_sl20**: the pedal median is 0.53 (p99 0.83); 40 to 50 m/s gives 9.0 / 11.6 / 13.4 m/s2 at pedal 0.3 to 0.6 / 0.6 to 0.8 / 0.8+.
- **Unloaded wheels drove the governor** (D14): 76 percent of its 3.5 s a lap came from a wheel at under 20 percent of the mean load; filtering them gave the -0.57 s.
- **Superseded 2026-12-13: wear is read from GTR2.exe memory** (`scripts/gtr2_driving/wear.py`, docs/optimum-implementation-plan-9.md S0). Earlier: **Tyre wear cannot be read**: the profile has wear on (multiplier 1), our decode matches the rFactor 1 wheel struct, and the value is exactly 1.00000 everywhere: the installed `rFactorSharedMemoryMap.dll` does not fill it for GTR 2. The CrewChief GTR 2 plugin's `$GTR2CrewChief_Extended$` mapping has it (life = (w - 0.6875) / 0.3125, per CCGEPMonitor and Crew Chief); the user declined installing it for now (2026-12-11). Pressure and brake temperature do read.
- **A/B base arm** (revision 9): the from-lap switch restored the plan before the zone rebuild on the "off" laps; for any `--optimum-alt-arg` test on a model with rebuilt zones use `--optimum-ab-keep-plan`. Boolean alt-args were parsed with `bool(text)` (always true), fixed.
- **First lap**: with the from-lap option set, earlier sessions showed a slow lap 1 (1:52.9 to 1:54.2), not explained; later sessions did not (1:51.1 to 1:51.6).

- **The integral cancels optimum's braking** (H.98, H.93): in braking the feedforward is -0.77, the feedback +0.55 (integral about 6.1 to 6.5 at K_I 0.10), the command -0.14; the integral grows because the plan (about 106 s) is unreachable for the car (110 s), not from a drive-model error (unchanged with the measured feedforward). Taking it out of braking, alone or with the measured brake map, was +1.4 to +1.9 s and led to an off-track (H.107, H.108). B_ff19 (1:50.27) passed after this: steering feedforward 1.9 (H.98).
- **The plan's corner minimums are mis-shaped** (H.109): with optimum's own braking (zones 12.5, measured brake map, integral out of braking) the car meets the plan's minimums and is 2 s slower; B_ff19 runs 1 to 2 m/s over them in most corners (its integral weakens braking), while at the 1940 m corner the plan is too fast. A global scale cannot fix this; phase M3 (per-corner speeds from the measured grip) can.
- **The 1940 m corner's wide runs are steering-saturated understeer** (420 laps): the path error rises with mid-corner steering (r +0.87) and falls with throttle (r -0.78); the wide laps are slower at the minimum. The off-track points are at optimum s about 2153. Next lever: a lock limit at the front axle's peak.
- **Measured lateral envelope plan** (H.117 to H.126): the book's ay_max replaced by the measured p99.5 per 5 m/s up to 45 m/s fits the corner minimums at rms 1.0 m/s (plan 1.7); on coherent braking it plateaus at 1:50.9 (1.09; exits, zones 13.0, lat-max 30 all even; 1.10 and every overshoot variant go off at the 1940 m corner). Even scaled to 1.02 it plans the 1940 m corner over B_ff19's plan, so it cannot replace B_ff19's plan. Both laws brake gently (game brake 0.2 to 0.56) in curved zones.
- **A/B gains under about 0.3 s are unreliable** (H.88 to H.106): front grade -0.19 / -0.26 by A/B failed three pass sessions; wide 1.25 -0.12 by A/B was +0.28 in its pass; the large A/B gains (slip-load -0.70, ff 1.9 -0.61) passed. Rule adopted: an A/B gain under 0.3 s is screened again before a pass session.

### Levers closed in this stretch (kept value in brackets)

slip-load 0.35 (off) / 0.27 (even) [0.2]; governor 0.30 (off) [0.40]; governor release 15 (+0.16) / 7 (even) [10 m/s2]; wide lift 1.5 m (off) [1.0]; measured exits (+0.26); throttle anticipation 0.35 s (even); zones 11.0 (-0.04 against 10.5's -0.12) [10.5]; zones lat-max 27 (-0.03) [24]; plan scale 1.07 (+0.20) [1.06]; governor 0.45 (+0.60, H.86; its 0.40 arm 1:50.49, keep-plan verified) [0.40]; E2 brake map (+1.3 s, provisional); B_clean trail-rate 0.3 / 0.6, ellipse cap, grip scale, + slip-load (all off; B_clean is a longer-term objective).

### Open (revision 9 order)

B_p106 sector ledger; T7 replay and failure corpus; M2 per gear into planner and feedforward together; P0 base-plan feasibility; acceleration-domain demand (P1, then H.74 reopens); graded front-utilisation throttle limit; R1; B_clean.
