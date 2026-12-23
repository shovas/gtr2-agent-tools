# Current standing (Imola, Maserati MC12, Simulation mode, no aids)

Updated 2026-12-23, afternoon. Plan and rules: "Plan now" of `docs/current-mission.md`.

- Target: qualifying pole **1:45.593**, clean and repeatable, with race pace kept (mission, plan M).
- **[T]** Qualifying driver: `optimum-m1` (L.86 + learn-high 1.20, gear stay 1.3, per-corner time learner). Three events: mean flying lap 1:45.528,
  1:45.767, 1:45.666 (mean 1:45.653) against 1:45.957 for five controls (4.2 standard errors), all clean.
  Over all seven matched events so far (2026-12-23, one with a lap-1 track limit) the mean is **1:45.731**, standard deviation 0.12 s: 0.14 s short of the pole.
- **[T]** Best lap on the game's timer: **1:45.334** (20261223_024001). Pole pace (two matched events in a row and the mean of all under
  the pole): not reached.
- **[T]** Race driver: `optimum-m1-race` since 2026-12-23 (`optimum-m1` + `--optimum-cold-scale`): 10 laps on 50 L, laps 2 to 10 mean 1:45.934 against
  L.86's 1:46.344 in the same queue, best 1:45.822, no track limit (one run each). Before it, plain `optimum-m1` was 0.31 s faster on a 10-lap race run (1:46.001 against 1:46.313) with one track limit on lap 1.
- **[T]** That breach is a cold-tyre first-lap slide ([time-learner.md](time-learner.md)); L.86 slides as much at 50 L without leaving the track.
- **[T]** (2026-12-23) `--optimum-cold-scale` passed its qualifying event (lap 1 slip 6 degrees, clean, mean 1:45.529, best 1:45.334, unmatched)
  and the race run.
- **[T]** (2026-12-23) Learning histories done (plan 13). Their link between the seed spread and the planned time the multipliers take off (r 0.95, 5 events)
  did not hold on the seven matched events (r 0.2): why events differ is open.
- **[T]** (2026-12-23) The bold step (change a, first form) is not adopted (plan 13). Plain `optimum-m1` had one more lap-1 track limit in qualifying
  (20261223_082027): the cold slide the warmth scale removes.
- **[T]** (2026-12-23) Asked speed: the car's apex speed follows at 470, 660, 3140, 4525 m and not at 1175, 1480, 2095, 3885 m, where time still
  moves (`scripts/gtr2-asked-speed.py`). **[T]** At 1480 and
  3885 m the unwind throttle gate holds the apex 2 m/s under plan: the multiplier there already moves only the approach (plan 13).
- **[T]** (2026-12-23) Four learner pairs instead of three (`--optimum-time-learn-from 2`): not adopted, 0.077 s paired gain at 0.7 standard errors
  (two event pairs: 0.036 s slower, 0.189 s faster), so the test stopped by its rule (plan 13).
- **[T]** (2026-12-23) The learner package (factors held within a pair, 1.5 % probe, two steps on agreement) passed its practice screens but is worth
  only about 0.04 s: options off by default, no matched events.
- **Next:** warmth in qualifying with practices shared by both arms (running since 2026-12-23 14:32), then a measured search for time outside the
  corner-speed multiplier ("Plan now", item E; user's third review of 2026-12-23, method and gates in plan 13): measure first, build the largest item.
- **Draft, not in force:** `docs/plan-m-rapid-experiments-draft.md` (2026-12-23, the user's ideas: find speed fast with few laps, prove only the sum; judge qualifying by the best clean lap
  of fresh attempts, not by an average, so the pole counts as beaten); waits for the user's review.
- Driving records exported through 2026-12-22 (`scripts/gtr2-records.py`); matched events with `scripts/gtr2-event-queue.py`.
