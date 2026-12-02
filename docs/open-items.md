# Open items

Read this before choosing the next task. Moved verbatim from `CLAUDE.md`.

- **Documentation:** `CHANGES.md` entries carry only the day, not a time (`YYYY-MM-DD HH:MM:SS +/-HHMM` wanted). The test and sweep scripts (`test_*.py`, `gtr2-nav-suite.py`, `gtr2-lap-campaign.py`) have no `--mode` option yet (suite is about 330 s, so Normal needs a subset of tours).
- **Reminder: full sweep of every car at every track (pit-lane exit and full lap, `--input wheel`) is still to do.** After an interrupted run use `gtr2-recover.py --force --revert` (stale nav servers and an orphaned game make every later run fail).
- Make the nav server optional/simpler (startup under 1 s is acceptable; see `docs/ui-navigation.md`).
- Driving: layouts and cars beyond Imola/Murcielago are untuned (every layout runs clean with defaults); pit-lane exit from the track's `XPITOUT` object was verified only on Imola and Anderstorp S (wheel garage-exit check passed 2026-11-14 at Magny-Cours 4, Hockenheim GP and Zhuhai 4 with 3 cars each; Estoril 3, Dubai 4, Donington 3 still to re-run; `--box-yaw-bias auto` (default) reads the garage walls from the track's own collision meshes, `gtr2-garage-map.py`, `gtr2_driving/{mas,gmt,garage,boxplan}.py`; all 34 layouts pass with the Maserati, see docs/analog-driving.md); Anderstorp S crawled in 1st gear on the pit chain (fix partly in); delay between entering the cockpit and the car moving not measured; wet Driving School levels 4 to 7 unsolved.
- Setup script untested on a machine without Steam/vJoy, with a non-git game folder, and its venv step.
- First-run bootstrap tested with the real game once; `Documents\GTR2` weather.txt drift (`only in snapshot`) is the known harmless drift.

## Imola driving, open since 2026-11-28 (see `knowledge/topics/planner-grip-and-excursions-2026-11-28.md`)

- **Early excursion at the bend near x -825 to -863, z 210 to 241 (waypoint 121 to 131, radius 78 to 87 m):** both followers lose front grip at about 31 s at 45 to 49 m/s; the planner's grip there is 35 to 45 percent above the measured per-tyre peak. The designed follower does not recover from full lock; pursuit does. Open: the trigger, and a pursuit-based test of a bend-entry margin.
- **The 640 m stall fix:** not found. The stall is downstream of the bend excursion. The only pre-registered candidates tested so far (grip-scaled steering cap, lower planner lateral limit, yaw-rate follower, throttle hold, braking share, Donington plan) were rejected or inconclusive.
- **Stuck-car harness:** the recovery logic is replicated offline (`scripts/gtr2_driving/recovery_model.py`, nine tests); no on-demand stuck car in game.
- **Runner:** after a stall the game can be left on its exit menu (`CONFIRM_EXIT`); the cleanup does not finish.
- **Donington:** pursuit has not been run there in a matched batch; the designed follower is not a reliable baseline there either.
- **Simulator:** no front-tyre state and no excursion; it cannot predict the failures above.

## Imola, one car and track (roadmap set 2026-12-01): see the handover in `docs/designed-follower-640m-stall.md`

- **Done:** reliability on Imola with the Maserati (`designed-pvs25rg-mem-gate`, 11 of 11 clean sessions; mean lap 121.95 s with carried maps). **Pace ladder 2026-12-01:** `designed-pvs35rg-gu80-mem-gate` (lift above 35 m/s, `--gm-up 0.8`) is the clean best, 1:58.8 mean over 8 laps (1:58.4 best lap; 2 of 2 clean, its `gu40` parent 2 of 2, `pvs35rg-mem` 4 of 4). Grip cap above 1.0 fails at the bend before the 2570 m hairpin (closed); details in `docs/designed-follower-640m-stall.md`.
- **Reliability cycle 2026-12-01:** the fast grip raise (`--gm-up` above 0.10) fails at the S before the hairpin in about half of its sessions (`gu20` 1 of 4, `gu40` 3 of 6, `gu80` 5 of 6, `pvs30rg-gu80` 1 of 4, `pvs25rg-gu80` 0 of 4). `designed-pvs35rg-mem-gate` (default raise, lift above 35 m/s) is the clean faster base: 7 of 8 sessions, mean about 1:59.4 (`pvs25rg`: 11 of 11 at 2:01.95). Next faster step needs a change at that bend. Gating the raise at 0.85 front grip (`designed-pvs35rg-gu80-ug85-mem-gate`) is 6 of 8 clean at 1:59.1, the faster candidate; the clean base stays `pvs35rg-mem` (7 of 8 at 1:59.4). Bend-entry fix (`--ellipse-hold 60`, `designed-pvs35rg-gu80-ug85-eh60-mem-gate`): 4 of 4 clean at 1:59.5, the new clean base candidate. Corner lift above 40 m/s on it fails in the out lap at x -890, z 170 (0 of 4, closed). **Best clean (2026-12-02):** `designed-pvs38rg-gu80-ug85-eh60-gm10375-bg30-mem-gate` (lift above 38, grip cap 1.0375, brake gain 0.30, ellipse hold 60): 2 of 2 clean at 1:58.5. Closed levers on it: lift 40 (breaks at x -890 in the out lap), cap 1.05 (breaks at the S, 0 of 2 with hold 60, 1 of 2 with 90 and with 120), brake gain 0.35 (no gain). Session push start 1.02 (no gain, lap 1 5 s slower). Plateau 1:58.5.
- **Next:** confirm `pvs30rg` with one more session (screened 2026-11-30: 2:01.6 against 2:02.9 for the control, clean; `pvs25rs` dropped), then the pursuit-pace gap (0 to 3 s), then real-life pace.
- **Not started:** other tracks and cars (Donington smoke test stopped at the user's request).
