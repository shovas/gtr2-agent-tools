# Driving matched events

Claims dated 2026-12-22; options checked against the named models 2026-12-23.

## Command

Several events in turn (one line of options per file; `--run` only with the user's agreement):

```
python -I scripts/gtr2-event-queue.py control.txt learner.txt control.txt learner.txt --run
```

One event = practice and qualifying in one run of the game (start it only with the user's agreement, as for any driving):

```
python -I scripts/gtr2-explore.py --kind none --laps 10 --offtracks 3 --event 4 --event-sessions 3 --event-fuel 17 --extra="<options>" --run
```

**Since 2026-12-23 evening** a qualifying attempt is 3 flying laps on 15 L (`--event 3 --event-fuel 14`), the event queue's default; matched events for learner changes keep the older
form shown here (event queue: `--quali-laps 4 --fuel 17`): 10 practice laps on 50 L, then three qualifying sessions of 4 laps on 18 L (FuelSetting 17). Practice may leave the track (user,
2026-12-22) but must drive all its laps (it stops at 6 off-tracks); in qualifying only the counted lap and the last corner before it must be clean. The tool restores the game folder when the game has closed;
if it prints "NOT reverted": close the game, then `git -C <game folder> checkout -- UserData ReplayData`. Candidate and control events alternate. Lap 1 of each session is left out of the mean.

## Options (2026-12-23)

**[T]** Since 2026-12-24 qualifying is `optimum-q2`: a practice of plain `optimum-m1`, then sessions that add its options (`scripts/driving_models.json`); with `scripts/gtr2-block.py` (`start` with the
`optimum-m1` line, `add attempt --options="..."`). The control for a change to how practice learns is `optimum-m1`: the line below plus `--optimum-time-learn 0.01 0.01 --optimum-time-learn-from 4`. The tools
take an option line, not a model name. The line alone (no learner) was the control of the 2026-12-22 comparisons.

```
--optimum-path scripts/gtr2_ui/runs/optimum/optimum_path_l66.npz --optimum-steer --optimum-ff 1.9 --optimum-slip 0.6 --optimum-pedals 1.025 --optimum-pedals-lam --optimum-wide 1.0 --plan-file scripts/gtr2_ui/runs/optimum/optimum_plan_lam.json --plan-file-flying --optimum-pedals 1.06 --optimum-slip 0.40 --optimum-gear-ahead --optimum-blip 0.2 --optimum-gear-rpm 0.92 --optimum-gear-lat 15 --optimum-gear-lat-win 0.5 --optimum-gear-brake-only --optimum-gear-own-brake --optimum-s-cont --optimum-slip-load 0.2 --optimum-brake-decel 13.0 --optimum-lat-max 22.5 --optimum-learn --optimum-learn-laps 10 --optimum-learn-load --optimum-grip-plan 0.1 --optimum-grip-target 0.45 --publish-once --optimum-accel-law 0.9 --optimum-overlap-kappa 0.004 --optimum-unwind-kappa 0.006 --optimum-unwind-lat 12 --optimum-trail-rate 2 --optimum-slip-axle 0.45 --optimum-ease 0.2 --optimum-gear-stay 1.3 --optimum-pedal-blend 1.0 --optimum-track-smooth --optimum-settle 5 --optimum-ease-back 12 --optimum-learn-light 0.5 --optimum-unwind-grip 1.0 --optimum-gear-own-power --optimum-gear-shift-rpm 7300 --optimum-learn-unloaded --optimum-tau 0.11 --optimum-learn-sustained 0.3 --optimum-sustained-target 0.72 --optimum-factor-blend 100 --flare-guard 1.5 --anti-stall-live 1400 --optimum-gear-predict 0.005 --optimum-gear-corner-predict 0.012 --optimum-slide-time 0.2 --optimum-gear-calm-down --optimum-sustained-drive --optimum-learn-err-room 2.0 --optimum-learn-high 1.20
```

**[T]** Race control: the base without `--optimum-learn-high 1.20` and with `--optimum-gear-stay 1.5`: that is the race model L.86.

The seed is drawn per run and recorded. For a package against `optimum-m1` give both events of a pair the same `--optimum-time-seed N`, N drawn at
random ("Plan now", step 6).

**[T]** The path and plan files the options name are tracked (committed 2026-12-17, `a74e6d9`), although the rest of `scripts/gtr2_ui/runs/` is not.

## Screening reliability and replaying failures

- **[I]** `scripts/gtr2-event-queue.py --practice-only --max-voids 2 ...`: practices only; one fails when it does not drive all its laps
  (stuck, or 6 off-tracks). Dry-run checked; not yet run in the game.
- **[T]** `scripts/gtr2-learner-replay.py <id> ... --delta 0.01`: what the present learner would ask at each past failure (a screen, not a
  prediction: the laps were driven under older rules).

## Traps when queueing

- **[T]** Each new session imports `scripts/gtr2-drive-lap.py` and `scripts/gtr2_driving/**`, so an edit made while a queue runs changes the runs still
  queued. Changes were prepared on a copy and applied with no session running; docs and `memory/` are not imported.
- **[I]** Offline analysis beside a timed session can disturb the driver's loop; it was run at low CPU priority (`nice -n 19`).
- **[T]** A queue can be ended after the running event, without killing the game, if its script tests for a stop file before each event.
- **[O]** Writing up a finished queue before starting the next one left the game idle for long stretches.

## Alternating plans inside one qualifying session (2026-12-22)

- **[T]** `--optimum-time-alt 0.01` (with the event memory) plans half the flying laps 1 % faster in the corners that hit the three-pair ceiling (driven
  once, on every second lap; the ABBA order since then has not been driven); the
  events log names the arm of each lap (`time alt: lap n arm A|B`). Cheaper than matched events for differences under 0.1 s. Queue call:
  `--quali-laps 5 --fuel 22`. Judge it with `scripts/gtr2-screen-report.py <qualifying run ids>`.
- **[T]** (2026-12-22) Stuck-car voids were engine stalls the restart handled badly (ignition toggled off, watchdog too short); fixed and tested with
  `--debug-stall`. A spin in practice should now more often end in a completed practice. (2026-12-24, counted: eight stalls on grass since, all restarted at the first try, two of the three
  practices completed. In the first 20 s, at the garage barrier, the restart works since 02:13 that day: one attempt lost before, one since freed after 80 s and counted.)
- **[T]** (2026-12-23) Heavy disk work while a session drives stalls the control loop: copying the runs folder caused gaps up to 0.66 s, a spin and a
  void practice (20261223_003629). Never copy, archive or scan `scripts/gtr2_ui/runs` during a session; copy only source files for scratch tests.
- **[T]** (2026-12-23) The optimum tracker takes over on the start line, so code waiting for the lap change into flying lap 1 never runs
  (`--optimum-cold-scale` lost its cold temperature that way). Check in a short session what a practice saves before a queue depends on it: save
  under another name, since `gtr2-explore.py` deletes `optimum_event.json` before and after every session.
