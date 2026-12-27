# Current standing (Imola, Maserati MC12, Simulation mode, no aids)

**Passport after stage 2 (2026-12-26, afternoon; tested):** change 7 (one limit on the speed finally asked) went off at the 1380 m bend in event 21; change 8 (`--optimum-approach-room 0.5 0.4`: less than 0.5 m of room, 0.4 m less than before, is trouble) passed events 22 to 24, three clean ten-lap practices and twelve clean attempts, best 1:27.17 (mark 1:25.2). Attempts need `--optimum-gear-flat 1.5` (without it 5th stayed in through a slow corner, about 1 s). Unwind option (`--optimum-unwind-ahead 1.0`) about 0.1 s a lap faster over six screens, Imola check passed: adopted for Passport attempts. Imola after today's changes: 10 clean practice laps, q2 on 28 L best 1:45.01. Change 9 (`--optimum-learn-err-outside`, in practice and attempts) passed events 25 to 27: best attempts 1:26.54, 1:26.76, 1:26.97 (mark 1:25.2); adopted for Passport. Change 10 (`--optimum-holdback-release`, event 28) FAILED: released section factors ran to 1.19, offs in practice (460 m) and attempt (2055 m); R1 stays. Change 11 (grip warning, event 29, with change 10): practice clean, best 1:26.28; attempts went off asking one ceiling step over what practice drove. Not adopted. **Changes 10 to 12 together passed events 30 to 32** (2026-12-27): best attempts 1:26.36, 1:26.48, 1:26.44, adopted for Passport (practice: `--optimum-holdback-release --optimum-approach-grip 0.15` with the earlier ones; attempts add `--optimum-approach-driven`). 2026-12-27 audit of events 28 to 32: section proposals 10 to 13 % over anything asked (idle learner); no stitched-lap fault; "demonstrated" = asked within 3 % (car 1.4 % under median). Imola old-vs-new on a fresh line done 2026-12-27: new safer (no failed run; old stuck on the pre-fix 18.1 m/s cap) but 0.44 s (q2) and 1.0 s (m1) slower; causes: ceiling from 0.93 too slow in 10 laps, chicane region held, gear forecast under threshold. The high-speed limit above 40 m/s is unobserved; the 1380 m shortfall is path following, not grip (plan Passport).

**Passport stage 2 (2026-12-25, evening; tested):** Oschersleben attempts clean, best 1:26.65 (mark 1:25.2); practice finished in 4 of 13 events, mostly stuck at the barrier after the 1380 m bend. All five rule changes used; the fifth (cold-tyre margin in practice) failed in event 13 and is not adopted, the first four passed the Imola check. Stage 2 is CLOSED (user, 2026-12-25): the driver does not yet travel. Stages 3 to 6 on hold; "practice works up from below" (`--optimum-approach`) was built and FAILED its test (events 15, 16: learners raised a corner while the ceiling held it; spin on lap 10). Update 2026-12-26 (tested): that fix (6b) was agreed and retested, 2 of 3 practices completed (events 17 to 19), then event 20 completed with R1 merged; all four went off at the 1380 m bend on lap 9 or 10 because a returned slide cut and a raise stack in one lap (section factor +3.5 to +9 %). R1 to R5 of the review are done (R3: no warning signal is reliable; R4: Imola never tested grip above 47 m/s; unwind-ahead screened 0.12 to 0.17 s faster in two sessions, not adopted). Open, not agreed: a limit on the rise per lap. No driving or rule change without the user's OK. Details: `docs/plan-passport-ledger.md`, "Where stage 2 stands".

Updated 2026-12-24, 12:30. **The plan is now Passport (`docs/plan-passport.md`: other tracks, then other cars), in execution since 2026-12-25 (user: "Execute new plan"); record in `docs/plan-passport-ledger.md`.** Plan M is archived; its lessons are in `docs/postmortem-imola-mc12.md`; what follows is where it left Imola
(`docs/plan-m-lever-ledger.md`, "Where plan M stopped").

- Goals of plan M: a record qualifying lap under **1:44.527**, and the pole (1:45.593) on demand, with race pace kept. **Qualifying is judged by the best clean lap of a fresh
  attempt (user), so the pole is beaten** (1:45.417 and 1:45.334).
- **[T]** **Qualifying driver since 2026-12-24, 09:44: `optimum-q2`** (practice plain `optimum-m1`, then its options in qualifying). Proof on three practices, best laps of six attempts each on 15 L:
  1:44.930 against 1:45.340 for `optimum-q1`, every attempt of both under the pole, none missed.
- **[T]** Before it, for one night: `optimum-q1`. Proof on three practices, best laps of six attempts each on 15 L:
  1:45.282 against 1:45.630 for `optimum-m1`, the pole beaten 6 of 6 (one more attempt stalled in the garage) against 2 of 6.
- **[T]** Before it, and still the driver of every practice: `optimum-m1` (L.86 + learn-high 1.20, gear stay 1.3, per-corner time learner). Three events: mean flying lap 1:45.528,
  1:45.767, 1:45.666 (mean 1:45.653) against 1:45.957 for five controls (4.2 standard errors), all clean.
  Over all seven matched events so far (2026-12-23, one with a lap-1 track limit) the mean is **1:45.731**, standard deviation 0.12 s: 0.14 s short of the pole.
- **[T]** Best lap on the game's timer: **1:44.527** (20261224_095334 lap 3, the third challenger on 15 L). The old milestone *pole pace* (the average under the pole) is dropped.
- **[T]** Race driver: `optimum-m1-race` since 2026-12-23 (`optimum-m1` + `--optimum-cold-scale`): 10 laps on 50 L, laps 2 to 10 mean 1:45.934 against
  L.86's 1:46.344 in the same queue, best 1:45.822, no track limit (one run each). Before it, plain `optimum-m1` was 0.31 s faster on a 10-lap race run (1:46.001 against 1:46.313) with one track limit on lap 1.
- **[T]** That breach is a cold-tyre first-lap slide ([time-learner.md](time-learner.md)); L.86 slides as much at 50 L without leaving the track.
- **[T]** (2026-12-23) `--optimum-cold-scale` passed its qualifying event (lap 1 slip 6 degrees, clean, mean 1:45.529, best 1:45.334, unmatched)
  and the race run.
- **[T]** (2026-12-23) Learning histories done (plan 13). Their link between the seed spread and the planned time the multipliers take off (r 0.95, 5 events)
  did not hold on the seven matched events (r 0.2). With the section factors included it is 0.92 with the best lap over eleven events: events differ by what practice
  hands over, and a late practice incident costs up to 0.65 s (plan 13, "First steps of the rapid plan").
- **[T]** (2026-12-23) The bold step (change a, first form) is not adopted (plan 13). Plain `optimum-m1` had one more lap-1 track limit in qualifying
  (20261223_082027): the cold slide the warmth scale removes.
- **[T]** (2026-12-23) Asked speed: the car's apex speed follows at 470, 660, 3140, 4525 m and not at 1175, 1480, 2095, 3885 m, where time still
  moves (`scripts/gtr2-asked-speed.py`). **[T]** At 1480 and
  3885 m the unwind throttle gate holds the apex 2 m/s under plan: the multiplier there already moves only the approach (plan 13).
- **[T]** (2026-12-23) Four learner pairs instead of three (`--optimum-time-learn-from 2`): not adopted, 0.077 s paired gain at 0.7 standard errors
  (two event pairs: 0.036 s slower, 0.189 s faster), so the test stopped by its rule (plan 13).
- **[T]** (2026-12-23) The learner package (factors held within a pair, 1.5 % probe, two steps on agreement) passed its practice screens but is worth
  only about 0.04 s: options off by default, no matched events.
- **[T]** (2026-12-23, two practices) **Challenger, now `optimum-q1`** = `optimum-m1` + `--optimum-gear-stay-drive --optimum-gear-corner-predict 0.008 --optimum-brake-keep-lat 0.7
  --optimum-brake-keep-learned --optimum-brake-keep-turn 20` in qualifying. First practice (without the last option) 1:45.167 and 1:45.134 against 1:46.034 and
  1:45.828; second 1:45.049 and 1:45.188 against 1:45.704 and 1:45.424 (1:45.357, 1:45.452 without the last option).
- **[T]** (2026-12-24, one practice) **Third challenger** = `optimum-q2` + `--optimum-wide-back 0.01`: 1:44.731 and 1:44.527 against 1:44.948 and 1:44.773. `--optimum-finish-from 2` is added to it against the slides at the 3140 m exit.
- **Stopped by the user (2026-12-24, 12:10), open:** the third challenger's two practices and proof; the lesson of a practice incident (one attempt each: 1:45.358 with the rule, 1:45.523 without, undecided). Done earlier: judge the warmth test by best laps; rank lost time and measure the noise at each place from laps on file; build the lap switch, session list, report and
  ledger; then the first block ("Plan now").
- Driving records exported through 2026-12-24, 12:01, the last run (`scripts/gtr2-records.py`); matched events with `scripts/gtr2-event-queue.py`.
