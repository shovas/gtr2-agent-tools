# Current standing (Imola, Maserati MC12, Simulation mode, no aids)

Updated 2026-12-22, afternoon.

- Target: qualifying pole **1:45.593**, clean and repeatable, while keeping race pace (mission, plan M).
- **[T]** Best lap on the game's timer: **1:45.617** (session 20261222_143927), 0.024 s off. One lap, not a pace.
- **[T]** Best event: revised time learner on the gear-stay 1.3 base, mean flying lap **1:45.68** (141923, 142925, 143927) against 1:45.93 for
  that base (132811, 133813, 134814). One event a side: not yet decided under the pass rule.
- **[T]** First version of the learner: 0.19 s faster than control over matched events (4.6 standard errors from event means, 3.7 matched
  pairs) but **not adopted**: one practice in four voided on a spin.
- **[T]** Accepted qualifying base before this work: model L.86 with `--optimum-learn-high 1.20`, median about 1:45.9.
- **[T]** Revised learner (1.5 % probe, `a5c974e`), 13:00 to 15:55: seed 2 event 1:45.68 (clean); seed 3 practice **voided** on lap 7 (rear slide
  under braking at 2547 m on a slower probe, 20261222_154116). Control events 1:45.93 and 1:45.91. Not adopted: reliability.
- **[T]** 1 % probe, seed 4 (20261222_160000): practice voided again (exit weave near 2660 m, faster probe). The control event of that queue was clean
  (164201 to 170205, about 1:45.95).
- **[T]** **User rule, 2026-12-22:** practice off-tracks no longer void an event; qualifying must be clean (`docs/current-mission.md`, "Plan now").
- **[T]** Capped learner, seed 4 (20261222_171316 practice, 173407 to 175410 qualifying): nine flying laps, mean **1:45.528**, best **1:45.417**, no
  track limit: the first event with its mean under the pole 1:45.593. Gain where the learner raised the plan (470, 3140, 1480, 3885 m).
- **[T]** Capped learner, seed 5 (20261222_185622, 191714 to 193719): mean **1:45.767**, clean; its control (182602 to 184605) 1:45.968. Two learner
  events against four controls: 0.29 s at 2.4 standard errors, **undecided**.
- **[T]** Third pair (seed 6): 1:45.666 against 1:46.022. **The learner passes the pass rule for qualifying:** 0.30 s at 4.2 standard errors over three
  learner and five control events. Pole pace not shown (one of three events under the pole).
- **[T]** Race run (20261222_215222 L.86, 223416 candidate): 1:46.313 against 1:46.001 over laps 2 to 10, one candidate track limit on lap 1 (470 m
  exit). **Adopted for qualifying only:** model `optimum-m1` in `scripts/driving_models.json`; the race keeps `optimum-l86`.
- **[T]** (2026-12-23) The race breach was a cold-tyre first-lap slide that learned speeds cause; being fixed first (learned speeds scaled by tyre
  warmth). Order of work: "Plan now" of `docs/current-mission.md`.
- **Also:** qualifying pace is 0.06 s short of the pole on average. Candidates, one at a time: more reach for the learner (corners end at 1.03,
  the most three pairs allow), the recent-laps sideslip normal ([time-learner.md](time-learner.md)).
- Not measured: race pace at 50 L with the learner.
- After that: race pace at 50 L with whatever learner passes; the 2547 m braking slide (same place as the speed trial's six off-tracks on
  slower laps) is being traced.
- To do when driving stops: `scripts/gtr2-records.py` (not run since 2026-12-17, `docs/lap-session-monitoring.md`); use `scripts/gtr2-event-queue.py` for the next queue
  (the queue started 16:00 still runs from the temporary script).
