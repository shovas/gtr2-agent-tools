# Current mission

**Mission (user, 2026-12-09):** take the fourth driving model `optimum` from its 1:52.4 plateau to M3 (1:50.8) and on towards M4 (1:48.5)
by carrying out **plan H**, `docs/optimum-implementation-plan-8.md` (revision 4, 2026-12-10: a final review; revision 3 merged a second outside review after checks). Plan H is the mission document; this file points to it and records
the state, one row per card and per game session.

- **State: active since 2026-12-10.** The user resumed the work with a goal: work through as many plan H tasks as possible, decide alone,
  review at the end (2026-12-10). Plan H section 3, item 6, lists what always needs the user's yes.
- **Reading order when resuming:** plan H section 3 (how to work), section 4 (order, critical path), then the first open card below (F0).
- **Pass rule (the user's, `docs/session-handoff.md`):** 10 flying laps, all clean, mean at least 0.1 s under the same-queue base; nothing stricter.
- Plan G (`docs/optimum-implementation-plan-7.md`) and its ledger (`docs/optimum-plan-g-ledger.md`, sessions 3.x to 5.26, paired runs 1 to 7)
  are records. Its passed gates and models stand. Plans A to F (`docs/optimum-implementation-plan.md`, `-2.md` to `-6.md`) are records only.
- **Heel-and-toe allowed (user, 2026-12-09):** C1 may blip the throttle while the brake is held on downshifts in braking (plan H
  section 3.6).
- Never push without a new push request from the user.

## Base

| Item | Value |
|---|---|
| Model | `optimum-g160s40` in `scripts/driving_models.json` (B_ref); main loop on the old 20 ms sleep, about 45 Hz |
| Pace | 1:52.5 and 1:52.4 means (5.18, 5.19, game lap times); 40 of 40 clean flying laps on this model (5.18, 5.19, paired run 7); lap noise 0.22 s (std, 5.19 laps 2 to 10) |
| Milestones | M1 1:55.0 lap time met; M2 1:52.6 met; M3 1:50.8 open; M4 1:48.5 open |
| Reference logs | 5.19 `full_20261209_185921.csv`; the AI lap `ai_imola_mc12.csv` (aggregates only) |

## State

| Card | State |
|---|---|
| Pre-checks (plan H 1.2) | done 2026-12-09 (revision 2 corrected the gear mechanism): the shared chooser picks the gear for the speed now and never shifts at 8 m/s^2 or more of **lateral** acceleration, so the car takes the minimums one or two gears high (3000 to 4000 rpm; the AI one or two lower, 1st in three corners) and makes 8.5 downshifts a lap under full throttle, median 1.1 s after the minimum; the game does not blip and the rear wheels slow 15 to 30 percent at braking downshifts; commanded brake never above 0.88, linear; exits 19 % part throttle, mostly not at the plan; fronts 60 to 67 C against rears 80 to 85 C; the plant cannot test gears, lock or wheelspin. H1 (gears) leads |
| Revision 3 checks (plan H 1.2, 1.5) | done 2026-12-09: the 22 ms loop is the old sleep, not the telemetry (`horizon`'s 100 Hz logs have a fresh frame every 10 ms); the tracker's heading error steps 0.09 rad per 5 m path sample in slow corners, a jump as large as the feedforward; the gear chooser and slip governor read `designed`'s pedals; the pedal law's integral uses a fixed 10 ms step; the steering clip and the later-braking drag are wrong but inactive on the base |
| Revision 4 checks (plan H 1.2 P0u, P0v; 1.6) | done 2026-12-10: the pedals and steering reach the game through a thread that can read `designed`'s commands in the middle of a loop; in 5.19, with a final command of full throttle and zero brake, the game got brake for 0.56 s a lap and throttle under 0.95 for 4.7 s a lap; on exits the game received full throttle 50 % of the time against 79 % commanded |
| F0 inventory | done 2026-12-10: HEAD at the start 38094b6; B_ref options = `optimum-g160` + `optimum-g160s40` (passed as `--extra` to `gtr2-explore.py`); track params add `--dyn` and `--steer-scale-low 1.0` (so the steering scale is speed-dependent, and the tracker's gain table was fitted with it) |
| F7 one command set per loop (read check, `--publish-once`) | done 1588215 (option off by default; read check columns `rc_*` in every full log) |
| EF7 F7 on B_cur (game) | H.1 (E0) done; H.2 running |
| F1 per-loop audit for 100 Hz | done 040e588: `--optimum-pedal-dt 0.455` keeps the pedal law's per-second integral of the 22 ms base at any rate (1.0 = design, F4); tracker algebraic, governor release per second, gear timers in seconds, wide lift's sign test stated harmless |
| EF1 `--loop-hz 100 --axis-hz 100` (game) | open; the first game screen |
| F2 tracker reference (projection, interpolation), EF2 | F2 done a93593d (`--optimum-track-interp`; step 0.086 to 0.000 rad on a 5 m circle, plant oracle passes); EF2 **failed** twice (H.13, H.15), parked until its gains are re-tuned offline |
| F3 pedal order (F3a with E1, F3b and EF3), F4 pedal-law timebase and EF4, F5 one clip, F6 drag accounting | open |
| T1 `gtr2-optimum-diag.py`, `laps`, `timing` | done 7d84484 (`laps`, `timing`, `received`; reproduces 5.19's lap times exactly) |
| T2 sector partition | **done** 27173d3: `gtr2-optimum-diag.py sectors` (10 sectors cut at the path's speed maxima, each one braking zone and corner) |
| T3 slip ratio, r_eff per axle | open |
| T4 clock check | open |
| T5 theoretical best | open |
| T6 off-track stop rule | done: `--offtracks 1` passes `--stop-after-offtracks 1`, which stops at the first track-limit event of 0.06 s or more |
| T7 replay harness | open |
| D1 sector ledger (AI, plan, incumbent) | **done** 2026-12-10, see the D1 ledger below |
| D2 gear audit (H1) | open; after D1 |
| D3 brake audit (H2) | **done** 2026-12-10: 301 full logs, 2.7 M straight braking samples; median deceleration per 0.1 of pedal 2.3, 5.0, 6.3, 8.1, 9.8, 10.4, 11.5, **12.5 (0.8 to 0.9)**, 12.1 (0.9 to 1.0); concave, threshold about 0.85; no lock (front wheel/ground 1.005, rear 0.917 at full pedal); speed-flat (11.7 at 15 to 25 m/s, 10.7 at 45 to 65 for 0.6 to 0.9). `optimum` brakes mostly at 0.5 to 0.6 (9.8 m/s2): **H2 confirmed, about 2.5 m/s2 unused** |
| D4 traction audit (H3) | open |
| D5 temperatures (H5) | open |
| D6 tracking audit (H4) | open |
| D7 measured envelope | open |
| D8 repeatability | open |
| D9 input mappings | open |
| D10 coordinates | open |
| D11 timing at 100 Hz (from EF1) | open |
| D12 kerbs | open |
| D13 out lap, lap 1 | open |
| D14 supervisor and exit-throttle audit (H6) | open |
| D15 D-review | open |
| F6 drag accounting (P0t) | **done**: the later-braking callback no longer subtracts drag twice |
| M1 brake map (first version) | **done**: `BRAKE_MAP_*` in `longitudinal.py` from D3; `--optimum-brake-map` maps a braking demand to pedal through it; test `t_brake_map` |
| M0 inventory; M1 to M5; M6a baseline, M6b change prediction (three models, data manifest) | open |
| P1 to P7 plan re-solved, P8 conditional | open (P2's first version from D2 and D4) |
| C2a gear for the corner ahead, C1 blip | **done**: bbdf86a, guards 55428e2 and the lateral window / brake-only fix; E1 PASS in H.11 (-0.15 s), B_safe in H.14 |
| C2b, C3 to C12 controls, C13 conditional | open |
| X1 to X3 calibration sessions | open |
| E0, EF1, EF2, EF4, E1, E1b, E2 to E9 game screens | E0 done (H.1); E1 PASS (H.11); E1b done (offline, the re-fit too slow in H.6, H.7); EF1 failed (H.12), EF2 failed (H.13, H.15); EF7 parked (H.2 to H.5); others open |
| L1 to L4 ladder, ABBA, promotion, learning | open |
| R1 to R7 records | R2 done (this file); R3 done (hand-off "Now"); others open |

## D1 ledger (2026-12-10)

`gtr2-optimum-diag.py sectors`, flying laps 2 to 10 of H.11 (`full_20261210_020913`), H.1 (E0) and the AI lap (`ai_imola_mc12.csv`; its time column is not in seconds, so the AI is compared by each sector's share of the lap, scaled to H.11's lap: shape only). Plan = the path's `v_lam` integrated (111.39 s at 1.0).

| sector (from x, z) | plan s | H.1 s | H.11 s | H.11 against the AI's shape | min speed, gear: AI / H.11 |
|---|---|---|---|---|---|
| 0 (254, 388) | 17.59 | 17.65 | 17.68 | +0.11 | 23.9 1st / 22.9 2nd |
| 1 (-516, 400) | 8.75 | 8.45 | 8.47 | -0.33 | 32.2 2nd / 31.5 2nd |
| 2 (-830, 238) | 6.60 | 6.82 | 6.84 | **+0.52** | 46.7 3rd / 43.9 3rd |
| 3 (-972, -70) | 8.15 | 8.19 | 8.20 | -0.41 | 32.8 2nd / 31.7 3rd |
| 4 (-1106, -381) | 15.19 | 15.09 | 15.24 | +0.05 | 20.6 1st / 19.5 2nd |
| 5 (-753, -458) | 9.62 | 10.09 | 9.97 | -0.05 | 34.3 2nd / 35.3 3rd |
| 6 (-534, -211) | 13.11 | 13.14 | 13.13 | +0.05 | 29.4 2nd / 25.1 2nd |
| 7 (-185, -3) | 15.63 | 15.82 | 15.85 | **+0.68** | 26.2 1st / 20.8 2nd |
| 8 (419, 255) | 7.71 | 7.64 | 7.54 | -0.30 | 27.2 2nd / 25.8 2nd |
| 9 (608, 462) | 9.05 | 9.41 | 9.28 | -0.31 | 29.0 2nd / 29.5 2nd |
| lap | 111.39 | 112.31 | 112.19 | | |

Readings: E1's 0.12 s came from sectors 5, 8 and 9 (-0.11, -0.10, -0.13; the minimum gear went from 5th or 4th to 3rd or 2nd), less sector 4 (+0.14). Against the AI's shape the losses are the chicane (sector 7, minimum 20.8 against 26.2 m/s) and the fast corner at x -889 (sector 2, 43.9 against 46.7). The AI takes the three slowest corners (sectors 0, 4, 7) in 1st gear: at 20.8 m/s 1st turns 5270 rpm against 3730 in 2nd (the AI's 1st runs 3700 to 5900). Next card from this: the corner-ahead gear down to 1st (`--optimum-gear-min 1`).

## Sessions (plan H)

| Session | Card | Model and the one variable | Result |
|---|---|---|---|
| H.1 | E0 | B_ref (`optimum-g160s40`), read check logged, 45 Hz loop | **10 of 10 clean** (6 kerb impacts, no off-track): 1:53.2, 1:52.7, 1:52.5, 1:52.5, 1:52.0, 1:52.1, 1:52.3, 1:52.0, 1:52.5, 1:52.5 (mean 1:52.4, laps 2 to 10 1:52.3, best 1:52.0) (full_20261210_000943). **Read check: 37.5 % of the axis thread's steering reads, 9.2 % of throttle reads and 13.1 % of brake reads differed from the loop's published command, largest differences 0.73, 1.00, 1.00.** Received: brake at a zero command 0.38 s a lap (max 0.24), throttle under 0.95 at a held full command 5.1 s a lap; exits commanded full 80 %, received 50 %. P0u confirmed |
| H.2 | EF7 | B_ref + `--publish-once` | **off on flying lap 1 at x -538 z -428** (the x -537 braking corner; wide lift 1.4 to 2.9 m) (full_20261210_003227). Attribution against H.1 laps 1 and 2: same braking start, but in H.1 the received brake was 0.15 to 0.25 above the command (designed's braking leaked in); without it the pedal law follows the plan and arrives 1 to 1.2 m/s faster at x -597 to -577. The plan factor 1.05 was bisected with that hidden braking. Decision: re-base F7 at the factor 1.025 (optimum-g160's), then bisect upward |
| H.3 | EF7 re-based | B_ref + `--publish-once`, `--optimum-pedals 1.025` | clean to lap 5, **early stop** (laps 2 to 5 1:53.1, 1:52.8, 1:52.8, 1:53.1: 0.53 s over H.1's same laps) (full_20261210_003711). F7 verified: no axis brake at a zero command, no throttle dip at a held full command; exits received full 60 % (H.1 50 %). Slower by the lower factor. Next: bisect 1.0375 |
| H.4 | EF7 bisection | as H.3, `--optimum-pedals 1.0375` | **off on flying lap 1 at x -536 z -425** (wide lift to 2.9 m), the same corner as H.2, fronts 53 C (61 C from lap 2) (full_20261210_005038). C11 built (`--optimum-cold`) |
| H.5 | EF7 + C11 | as H.4 + `--optimum-cold 0.985 50 62` | lap 1 passed x -537; 1:53.4, 1:52.7, 1:52.8, 1:52.5, 1:52.7, then **off on flying lap 6 at x -536 z -425** with warm tyres (full_20261210_005519): the plan's speed at that corner is too high without the leaked braking, at any factor near 1.04 |
| E1b (offline) | C0 re-fit on F7's honest laps (H.3, H.5) | `gtr2-optimum-plan.py --files ... --export scripts/gtr2_ui/runs/optimum_h` | C0 PASS (held-out 1:52.7 predicted 1:52.7); the path is identical (0.00 m); v_lam lower (lap mean 46.1 against 47.4 m/s) and relatively lower at x -537 (minimum 32 against 36 m/s) |
| H.6 | EF7 on the re-fitted plan | `optimum_h/optimum_path.npz`, factor 1.0375, F7, C11 | **early stop** after lap 2: 1:55.4, 1:54.3 (+1.6 s on E0's lap 2) (full_20261210_011054): the re-fit's level is 2.7 % lower |
| H.7 | the re-fit's shape at H.5's level | `optimum_h` plan x 1.067 (= 1.0375 x 47.4 / 46.1), F7, C11 | lap 1 1:54.0; **slide on lap 2 at x -1181** (10 degrees, handed back, recovered on the road; lap 2:39.5), stopped (full_20261210_011828) |
| **F7 decision** | | | **parked (option stays off).** F7 works (the game gets the published command), but the base's speed plan relied on `designed`'s leaked braking: without it x -537 goes off at 1.0375 and above (H.2, H.4, H.5), 1.025 is 0.5 s slower (H.3), and the re-fitted plan's shape costs time or slides elsewhere (H.6, H.7). F7 returns with the braking cards (C3, C7, M1), which set corner entry speeds from measurement. Gears (E1) are screened on B_ref meanwhile, the same leak in both arms |
| H.8 | E1 | B_ref + `--optimum-gear-ahead --optimum-blip 0.2` | minimums now in 2nd at 3550 to 5800 rpm (3rd at x -889), like the AI; 1:52.9, **1:52.1**, 1:52.5, 1:54.1 (slide at x -996, 11 deg), 1:52.3, then **a spin at x -996 on lap 6 and off at x -1034** (full of this session). Cause: downshifts into 2nd at about 39 m/s on the turning approach to x -1004 (lower gear up to 0.92 x limit, no lateral ban): engine braking while braking and turning. Fix: `--optimum-gear-rpm 0.85`, `--optimum-gear-lat 8` |
| H.9 | E1 with the guards | as H.8 (`--optimum-gear-rpm 0.85 --optimum-gear-lat 8`) | clean to lap 5, stopped (decision clear): 1:53.7, 1:52.6, 1:53.0, 1:52.6, 1:52.8 (laps 2 to 5 +0.33 s on H.1) (full_20261210_014021). The guards kept x -1000 in 4th, x -550 in 4th, x 650 in 3rd: the useful downshifts happen at 11 to 18 m/s^2 lateral. H.8's spin: the 3>2 downshift at 18 m/s^2 lateral, then 0 throttle and no brake, so 2nd's engine braking at 6000 rpm held the rear wheels at 0.80 to 0.87 of the ground speed. Next: 0.92 x limit, lateral 16 (4>3 at 11 to 15 allowed, the late 3>2 at 18 not) |
| H.10 | E1, lateral 16 | `--optimum-gear-rpm 0.92 --optimum-gear-lat 16` | 1:53.0, **1:51.8**, 1:52.3, 1:52.5, 1:51.9, 1:52.7 (laps 2 to 6 mean 1:52.2, the best of plan H), then **a spin at x -996 on lap 7, off at x -1043** (full_20261210_015402): the late 3>2 still happens under 16 m/s^2 sometimes. Next: lateral 12 (bisection between 8 and 16) |
| H.11 | E1, lateral 12 | `--optimum-gear-rpm 0.92 --optimum-gear-lat 12` | **PASS (user rule): 10/10 clean**, 1:52.8, 52.3, 52.0, 51.9, 52.2, 52.2, 52.1, 51.8, 53.2, 52.3; **mean 1:52.28 against H.1's 1:52.43 (-0.15 s)**, laps 2 to 10 1:52.2 (full_20261210_020913). **New B_cur = B_ref + `--optimum-gear-ahead --optimum-blip 0.2 --optimum-gear-rpm 0.92 --optimum-gear-lat 12`** |
| H.12 | EF1 on B_cur | B_cur + `--loop-hz 100 --axis-hz 100 --optimum-pedal-dt 0.455` | **fail**: 1:55.6 (slide at x -1001), 1:51.8, then **off at x -539 on lap 3** (full_20261210_023144); the 100 Hz loop changes the braking timing at the x -537 entry, the place that already failed without the leak (H.2, H.4, H.5). EF1 parked with F7 until the braking cards |
| H.13 | EF2 on B_cur | B_cur + `--optimum-track-interp` | **fail: off at x -537 on lap 1** (full_20261210_023943). x -537 is now the single blocker: F7, EF1 and EF2 all fail there; braking analysis next |
| **x -537 analysis** | | | H.12 and H.13 went off after a **corner-ahead 3>2 downshift at x -545 with no brake and no throttle** (a lift), taken when the lateral acceleration dipped for a moment from 18 to 8 m/s^2 between the two parts of the corner; every clean H.11 lap stayed in 3rd there. Fix (options): `--optimum-gear-lat-win 0.5` (the guard sees the peak over 0.5 s) and `--optimum-gear-brake-only` (heel-and-toe downshifts only while braking, never on a lift) |
| H.14 | B_cur + the C2a guard | B_cur + `--optimum-gear-lat-win 0.5 --optimum-gear-brake-only` | **10/10 clean**, 1:52.7, 52.3, 52.7, 52.2, 52.3, 52.1, 52.5, 52.5, 52.4, 52.0; mean 1:52.37 (+0.09 s on H.11, -0.06 on H.1, sd 0.22 against 0.40). Same pace within noise and the lift-only downshift is gone: **B_safe = H.14's options**, the base for re-screening the cards that x -537 blocked |
| H.15 | EF2 on B_safe | B_safe + `--optimum-track-interp` | **fail**: lap 1 1:57.5, **off at x -1181 on lap 2** (full_20261210_030720). With the gear guard in place EF2 still fails, so the interpolated tracker itself changes the steering (its gains were tuned on the stepped heading). **EF2 parked**; re-tune its gains offline before another screen |
| H.16 | C11 on B_safe | B_safe + `--optimum-cold 0.985 50 62` | stopped after lap 2 (decision clear): 1:53.3 (+0.6 on H.14's lap 1), 1:52.4. B_safe already runs lap 1 clean, so the cold scale only costs time: **C11 off** |
| H.17 | 1st gear for the slowest corners | B_safe + `--optimum-gear-min 1` | 10/10 clean, mean 1:52.56 (+0.19 on H.14; laps 2 to 10 1:52.5) (full_20261210_032056). Sectors against H.14: 1st was used only in the chicane, and it cost +0.14 there (minimum 20.4 against 20.6 m/s): the chicane's limit is the corner speed, not the gear. **Rejected; gear-min stays 2** |
| H.18 | plan factor re-bisected after the gears | B_safe with the flying factor 1.0625 (was 1.05) | stopped after lap 5 (decision clear): 1:52.5, 52.8, 52.3, 52.5, 53.0, laps 2 to 5 +0.27 on H.14. Sectors: the chicane gains (-0.19, minimum 21.6 against 20.6) but sectors 1, 4, 5 lose (+0.13, +0.20, +0.08, lower minimums: overdriven). **The plan's shape is wrong per corner, not its level**: next, re-fit C0's per-section grip on the B_safe-era logs (H.11, H.14, H.17) |
| E1c (offline) | C0 re-fit on B_safe-era logs | `gtr2-optimum-plan.py --files <H.11, H.14, H.17 logs> --export scripts/gtr2_ui/runs/optimum_h2` | C0 PASS (held-out 1:52.4 predicted 1:52.7), same path; but at equal lap time the new shape is **slower in the chicane (+0.80 s, minimum 18.2 against 21.2)** and at x -889 (+0.19), faster in sectors 3, 4, 6, 8. The fit describes what the car did, so it keeps the chicane slow where H.18 showed it can go faster: **not screened**. Conclusion: per-corner speed must be learned from outcomes (raise a sector while its minimums hold and no slide follows, lower it when it overdrives), the event-scoped learning of the L cards, not fitted from driven speeds |
| H.19 | E2 first form: measured brake map + later braking | B_safe + `--optimum-brake-map --optimum-brake-decel 11.0` | **off on lap 1 at x -742** (full_20261210_041810): in the zone into x -732 the car was 5 to 7 m/s over H.14's speeds (48.9 against 41.7 m/s at x -680) and slid at x -718; the pedal law followed the later plan with 0.25 to 0.45 where the zone needed the threshold: plan-following feedback cannot execute a later braking point (5.21 again), the reason C3 and C7 exist |
| C7 first version | | | **done**: `--optimum-brake-guard D` in the pedal law: each loop, every plan speed within 300 m after the pedal delay; when any needs more than D the pedal goes to the measured threshold 0.85 (open loop); `optimum_guard_loops` in the result; test `t_brake_guard`. Not yet: the combined limit with lateral demand |
| H.20 | E2 with the guard | H.19 + `--optimum-brake-guard 11.9` | **off on lap 1 at x -986** (full_20261210_042249): the zones into x -732 held this time, but the rebuilt zone into x -1004 braked at 11 m/s2 on a curve already at 17 m/s2 lateral; the guard fired (0.85) inside the corner where the friction ellipse had no room, and the rack delivered 0.46 to 0.6. Straight-line braking numbers are wrong on curved approaches |
| Combined limit | | | **done**: `longitudinal.ellipse()`; `--optimum-lat-max L` makes the rebuilt zones integrate the ellipse's deceleration backwards from each minimum and the guard compare with it. Offline (plan x 1.05, D 11.0): plan lap 106.00 to 101.43 s straight-line (x -1004 zone +6.9 m/s), 104.40 with L 20 (x -1004 at most +0.5 m/s) |
| H.21 | E2 with the combined limit | B_safe + `--optimum-brake-map --optimum-brake-decel 11.0 --optimum-brake-guard 11.9 --optimum-lat-max 20` | stopped after lap 1: **1:58.4 (+5.7 s on H.14)**, slower in every sector: the guard braked far too often (it divided by the ellipse's room at the target point; an apex leaves 15 %). Fixed to the room at the car |
| **Guard replay (offline)** | | | H.14's clean laps replayed through the fixed guard (11.9, ellipse 20) **still fire on 28 % of loops**; with a margin over the plan's speed (`--optimum-brake-guard-margin`) 1.5: 22 %, 2: 18 %, 3: 8 %, and on H.19's and H.20's off laps 25 to 41 % (first at x -560 to -590, the same place as on the clean laps): **no margin separates a clean approach from a failing one**. Cause: on clean laps the car is under the plan on the straights (median -3.6 m/s) but **over the plan's corner minimums** (p90 +1.4, by up to 3 m/s and more), so a guard that enforces the plan's minimums brakes for corners the car takes cleanly. |
| **E2 decision** | | | **parked**, options kept, off by default (`--optimum-brake-map`, `--optimum-brake-decel` with `--optimum-lat-max`, `--optimum-brake-guard` with its margin). The braking gain D3 measured (about 2.5 m/s2 unused) can only be taken once the plan's corner minimums are the car's real limits: later braking aims at the minimums, and the guard enforces them. That is the same finding as D1 and H.18 (the plan's shape is wrong per corner). **Critical path now: measured per-corner limits** (M2 to M4, the measured envelope D7), then E2 again |
| **D7 (first look)** | | | 21 logs of 2026-12-10, complete flying laps: at every corner minimum the car is **below** the plan x 1.05 (median 0.7 to 3.1 m/s, p90 0.3 to 2.2 under), so the plan's minimums are not too low; the guard's 28 % came from **corner exits**, where the car accelerates faster than the plan's drive model and plan points just ahead look like braking demands. This corrects the reading in the replay row above |
| C7 constraints = corner minimums | | | **done**: the guard checks only the plan's corner minimums within 300 m (C7's card: "each speed constraint ahead"). Replay at 11.9, ellipse 20, margin 2: clean H.11 and H.14 laps fire on **1.9 %** of loops (mostly the curved entry to x -1004), the off laps of H.19 and H.20 on **17 to 20 %** (x -700 and x -1000, where they arrived too fast) |
| H.22 | E2 again | B_safe + `--optimum-brake-map --optimum-brake-decel 11.0 --optimum-lat-max 20 --optimum-brake-guard 11.9 --optimum-brake-guard-margin 2` | **off on lap 1 at x -1190** (full_20261210_043811): into x -1182 the measured map commanded 0.13 to 0.41 where H.14's linear law gave 0.33 to 0.59 in the same zone, the car arrived about 3 m/s faster and the guard fired only in the corner (the 2 m/s margin let it through) |
| **E2 state (2026-12-10)** | | | parked again. The linear law over-asks (a 9.8 m/s2 demand gives about 0.9 pedal against the measured 0.55) and the base's plan and feedback were tuned around it, so the map, the later zones and the guard changed too much at once. Order for the next attempt: (1) the map alone at an unchanged plan, with the plan factor re-bisected; (2) then later zones with the ellipse; (3) then the guard on corner minimums. Each a screen of its own |
| H.23 | E2 step 1: the map alone | B_safe + `--optimum-brake-map` | **10/10 clean**, mean 1:52.48 (+0.11 on H.14, within noise; laps 2 to 10 1:52.4, sd 0.33) (full_20261210_044233); sectors within 0.15 of H.14. The map is safe and neutral at an unchanged plan: the base for step 2 |
| H.24 | E2 step 2: later zones with the ellipse | H.23 + `--optimum-brake-decel 11.0 --optimum-lat-max 20` | **off on lap 1 at x -1182** (full_20261210_050509), the straight approach to the slow corner (the ellipse changes nothing there; H.22 went off at the same place). **Settled: a later braking point cannot be executed by plan-following feedback** with the game's brake rise (5.21, H.19, H.22, H.24). Next for E2: C3 proper, an event at the braking point that takes the pedal to the threshold through the map at the rack's rate, released along the plan's trail; then the guard. Base stays B_safe (the map is neutral) |
| H.25 | C3 as the guard's event | H.24 + `--optimum-brake-guard 11.0 --optimum-brake-guard-margin 0` (the guard on corner minimums at the zones' own deceleration: at the braking point the pedal goes to the threshold 0.85, about 12.5 m/s2, a 12 % reserve) | **off on lap 1 at x -1186** (full_20261210_050918). Replay of its approach: the pedal law's feedforward asked 0.70 through the zone but the game got 0.19 to 0.43, because **the speed feedback cancelled the planned braking**: the car was under the plan at the start of the zone (48 against 53 m/s), K_V x 5 = +0.7. The guard fired only at x -1181 |
| Feedback clip in braking zones | | | **done** (with `--optimum-brake-map`): while the feedforward brakes, the feedback may add braking, never cancel it. Replay of H.25's approach: 0.70 to 0.99 through the zone where the game got 0 to 0.44 |
| H.26 | H.25 with the clip | as H.25 | lap 1 **clean but 1:59.0** (+5.8 s on H.23's lap 1): minimums far under the plan (12.8 against 19.5 m/s at x -1182, 11.5 against 19.4 in the chicane): with positive feedback blocked the car kept braking along the zone after it was already under the plan. Stopped. The clip now acts only while the car is at or over the plan's speed at the preview point |
| Envelope guard | | | `--optimum-brake-envelope` (option): in a braking zone, over the rebuilt plan at the preview point (plus the margin) the pedal goes to the threshold. Replay with the ellipse at 20: clean 14 to 16 % of loops, failing approaches 21 to 26 %, poor separation |
| **D7 combined braking envelope** | | | 160 logs (2026-12-08 to 10), 3.3 M braking samples above 15 m/s: deceleration p90 by \|lateral\| 0-3: 11.4, 3-6: 11.9, 6-9: 11.4, 9-12: 10.7, 12-15: 9.6, 15-18: 8.2, 18-21: 8.1 m/s2 (p99 14.7 straight). Relative to straight 0.84 at 13.5 and 0.72 at 16.5 m/s2: **the ellipse's lateral limit fits at about 24 m/s2**, not 20 (20 left 0.44 at 18). With 24 the envelope guard fires as often on clean laps as on the failing lap-1 approaches (8 %): on clean laps the car already brakes later than an 11 m/s2 envelope in places (it reaches 12 to 14), so **the failures are not where the braking points are but how lap 1's braking is executed** (cold brakes and tyres, the rack, the plan-following feedback) |
| **E2 state (end of 2026-12-10)** | | | not converged; all braking options stay off by default. Facts for the next attempt: D3 map (threshold 0.85, 12.5 m/s2), D7 ellipse limit about 24, the feedback-cancels-braking mechanism (H.25), the over-braking with a blanket clip (H.26), lap 1 as the failing lap in H.19 to H.26 (every off-track there was on lap 1). Next: E2 on flying laps 2 onwards only (lap 1 on the base law, as `outlap-failures-are-a-signal` suggests), with the map, zones at 11 with ellipse 24, and the narrowed clip |
| H.27 | E2 from flying lap 2 | B_safe + `--optimum-brake-from-lap 2 --optimum-brake-map --optimum-brake-decel 11.0 --optimum-lat-max 24 --optimum-brake-envelope --optimum-brake-guard-margin 1` (new option `--optimum-brake-from-lap`: lap 1 on the base law and plan) | lap 1 1:52.9 clean on the base law; **off on lap 2 (the first with the braking work) at x -1183** (full of this session). The braking was executed this time (cmd 0.70, game 0.62 to 0.83, the car at or under the new plan), but **the rebuilt plan was 4 to 5 m/s faster inside the corner** (x -1182 to -1190: 28 to 31 against 23 to 27): the zone's braking curve back from the minimum at x -1171 z -502 raised a long curved entry whose speeds were set by cornering grip. So lap 1 was not the cause; the rebuild was |
| Rebuild lateral cap | | | **done**: a rebuilt point is never faster than the old plan's highest lateral level in its zone allows at its curvature. x -1182 corner old/new now 29.8/33.4, 28.5/31.0, 27.3/28.6, 26.2/26.9, then within 0.2; plan lap 106.00 to 104.16 s |
| H.28 | H.27 with the cap | as H.27 | running |
