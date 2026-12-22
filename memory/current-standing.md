# Current standing (Imola, Maserati MC12, Simulation mode, no aids)

Updated 2026-12-22, afternoon.

- Target: qualifying pole **1:45.593**, clean and repeatable, while keeping race pace (mission, plan M).
- **[T]** Best lap on the game's timer: **1:45.617** (session 20261222_143927), 0.024 s off. One lap, not a pace.
- **[T]** Best event: revised time learner on the gear-stay 1.3 base, mean flying lap **1:45.68** (141923, 142925, 143927) against 1:45.93 for
  that base (132811, 133813, 134814). One event a side: not yet decided under the pass rule.
- **[T]** First version of the learner: 0.19 s faster than control over matched events (4.6 standard errors from event means, 3.7 matched
  pairs) but **not adopted**: one practice in four voided on a spin.
- **[T]** Accepted qualifying base before this work: model L.86 with `--optimum-learn-high 1.20`, median about 1:45.9.
- **Running since about 13:00:** four events in turn: base, learner seed 2, base, learner seed 3 (options: [running-events.md](running-events.md),
  revised learner `a5c974e`). Judged by the pass rule of `docs/current-mission.md` on flying laps 2 to 4, `game_time`; a voided practice counts
  against its arm. Results land in `scripts/gtr2_ui/runs/run_<id>.json`.
- Not measured: race pace at 50 L with the learner.
- After that: apply three audit fixes (first corner reads the previous lap's last corner, slides kept out of the normal sideslip, applied
  multipliers logged; not yet in the repository), then race pace.
- To do when driving stops: `scripts/gtr2-records.py` (not run since 2026-12-17, `docs/lap-session-monitoring.md`); move the event queue runner
  from the temporary folder into `scripts/`.
