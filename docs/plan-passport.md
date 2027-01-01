# Plan Passport: does the driver travel?

**Status: stage 2 closed 2026-12-25 (user: "Close stage 2"): the driver does not yet travel to a new track. Stages 3 to 6 were put on hold; stage 3 was opened on 2026-12-27 (to start after the Imola check), 4 to 6 stay held. The next step below ("After stage 2") failed, was fixed and retested: 2 of 3 practices completed, so its test is still failed (2026-12-26). The review proposals R1 to R5 are done. Change 7 (one limit on the speed asked) failed at the 1380 m bend in its first event; change 8 (short of room is trouble) then passed its test, three clean ten-lap practices (events 22 to 24, 2026-12-26).** Written 2026-12-24; executed from 2026-12-25; record in the ledger.
It replaces plan M and its rapid experiments (archived the same day: `docs/plan-m-rapid-experiments.md`, `docs/optimum-implementation-plan-13.md`). Record of what was built and tried: `docs/plan-passport-ledger.md`.
**Read first: `docs/postmortem-imola-mc12.md`,** the lessons of the Imola work. This plan leans on its sections 7 (the car in numbers), 8 (how to measure), 10 (our mistakes and their guards), 11 (which settings belong to the car, to Imola or to neither) and 12 (order of work on a new track or car).

## In short

1. **Question:** is the driver fast because it understands the car, or because its numbers were chosen on Imola's ten corners?
2. **First test:** the same car (Maserati MC12) on a new track, Oschersleben 2004, with the driver frozen. A new car comes later.
3. **What may be new for a new track:** its line and speed plan, made from the game's own track and car files by a general tool, and its fuel per lap. Nothing tuned by hand.
4. **What counts:** clean laps at once, within 2 % of the real pole in the first event, then the pole (1:23.543) beaten dependably.
5. **What keeps it honest:** a prediction written down before the first lap, every change sorted by kind, each amended rule checked again at Imola, and a second track that nobody touches until the end.

## Why the same car on a new track first

- **Cleaner test.** On a new track nothing about the driving should need to change, so a failure points at an Imola number in disguise. A new car must be measured first (steering response, brake map, drive, braking and side-force limits were all measured on the MC12), and a failure there could be a bad measurement.
- **Biggest doubt first.** `optimum-m1` sets about 40 numbers of its own and `optimum-q2` adds or changes seven more, all settled at Imola. A new track tests them on corners they have never seen; a new car at Imola meets the same ten corners.
- **Why Oschersleben:** the real MC12 raced there in 2004 (its first win); the 2004 pole is in the game's track file (1:23.543, Saleen S7-R; a web search gave the same pole time; sources in `knowledge/topics/real-life-reference-times.md`); 3.66 km, so a practice is a quarter shorter than at Imola; about as many slow corners as Imola on the shorter lap, and more quick changes of direction. It is flat (7 m of height; by the track file's heights no 25 m stretch changes the wheel load by more than 12 %, where Imola has nine that do), so hills are left for the second track.

## What we know already (read-only checks, 2026-12-24 and 25)

**[T]** = read from the tool's output, **[I]** = inferred.

- **[T] The track readers work there as they are:** centre line, surfaces, legal corridor and the automatic line (`trajectory.stage_a`) all run on `4Oschersleben`.
- **[T] One grip number carries the corner speeds.** Imola's ten corners, as planned after practice (one practice of 2026-12-24, five attempts of `optimum-q2` and the third challenger), equal the car book (`BookPhysics`, from the car's own files) at a grip scale of 1.01 on average, spread 0.05, with no trend with corner speed (correlation -0.06). As driven: 0.94, spread 0.05, and hardly a trend (0.17). A spread of 0.05 in grip is
  2.5 % in corner speed, inside what practice can correct. So a new track's first speed plan needs no recorded laps, which had looked like the weak point.
- **[T] The driver aims at the path file's `v_lam` times 1.06** (`--optimum-pedals 1.06 --optimum-pedals-lam`). So a plan from the car book has to be written divided by 1.06: handed over as it is, a 0.92 plan would be aimed at about 1.02. Imola's practice starts at 0.91 on average over the ten corners (0.70 to 1.04), and the practice of 2026-12-24 ended with section factors of 1.00 to 1.13, median 1.04.
- **[T] The pole is about as hard there as at Imola.** Pole divided by the car book's time on the automatic line at grip 1.0: 1.015 at Imola (1:45.593 / 1:44.0), 1.014 at Oschersleben (1:23.543 / 1:22.4).
- **[T] The map starts in the wrong place.** Oschersleben's waypoint file begins 219 m before the start line (Imola's 7 m). The driver's path must begin at the line: section factors, corner regions and the reports take the path's start for the line.
- **[T] The boundary lines close in in places:** to 5.2 m apart at 184 m of the lap, 6.2 m at 1330 to 1390 m and 5.3 m at 1847 to 1883 m, on pavement 10 m wide or more (Imola's lines are never under 10.4 m apart). The room left for the car's centre (the corridor, margin 1.0 m) falls to 3.2 m; at Imola it is never under 6.3 m.
- **[T] One rule will act in more places.** "No deeper braking into a turn that follows straight on the opposite one" (`--optimum-brake-keep-turn 20`, a limit on how fast the side load swings from one side to the other, in m/s³) was set between two groups of Imola corners (18 and under, 25 and over). On the automatic line at Oschersleben four of eleven braking zones are over 20 (22, 31, 34, 39; on Imola's, two of nine) and two sit just under it (18 and 19), so small changes of the line can flip it.
- **[I] Fuel:** 3.42 L a lap at Imola is 0.70 L a kilometre, so about 2.5 L a lap here.

### Prediction, written down before the first lap

| | Lap | How |
|---|---|---|
| Automatic line, driven as well as `optimum-q2` drives Imola | **1:23.9** | car book 1:22.4 at grip 1.0, times 1.018 (Imola: 1:44.93 driven, 1:43.1 by the book on the driven line) |
| First event, rules still unsettled | **1:24 to 1:26** | judgement |
| With a line as well worked out as Imola's | **1:23.2 to 1:23.4** | the book rates Imola's final line 0.9 s a lap faster than its automatic one; half to three quarters of that, as a judgement |

So the first event is **not** expected to beat the pole (1:23.543). If it does, or if it is slower than 1:26, the prediction was wrong and that is worth understanding first.
Even a finished line leaves only 0.1 to 0.3 s under the pole, where Imola has 0.66 s, so "dependably" will be harder to reach here.

## Rules of the plan

1. **Frozen driver.** Practice drives `optimum-m1`, attempts `optimum-q2`, exactly as at Imola, from one named commit. Only what belongs to the track differs: the new path and plan files (added after the driver's options, which name Imola's) and the fuel per lap; the settings that name places at Imola stay behind (card 0.3). The third challenger is parked: its rules were not proved (ledger of plan M, "The third challenger"); they may be tried here later as levers.
2. **Every change gets one of four labels** in the ledger:
   - **Input:** line, speed plan, lap length, fuel per lap. Allowed; made by a tool that takes the track as an argument.
   - **Disguise:** an Imola number or file written into the code. Removed, and counted. At Imola the driver must behave as before (the stored map apart, card 0.2); if it does not, this is a rule change.
   - **Rule:** a general rule that turns out wrong and is amended for a reason that holds anywhere. Allowed from stage 2 on, one at a time, with the Imola check (rule 4).
   - **Local fix:** anything that names a corner or a distance of this track. **Forbidden.**
   *The number of rules amended is itself a result:* it says how much of the driver was Imola.
3. **Predictions first.** Lap time, the corners expected to fail and which rules will act are written down before a first event on any track.
4. **Imola check.** An amended rule drives one Imola practice with two attempts of the old and two of the new driver (A B B A). It stays only if the new one is not more than 0.08 s slower on average, still beats 1:45.593 in both attempts and stays clean. *Old* is the driver frozen for stage 1, not the last amendment's, so the 0.08 s covers all amendments together. A change that also reaches practice's driving gets a practice for each of the two versions.
5. **The second track stays closed.** No lap, no line and no tuning there before stage 5. Proposed: Brno 2004, of which only the record time, length, width, height (with how much its dips and crests change the wheel load) and a rough count of corners have been read (2026-12-24).
6. **Unchanged:** Simulation mode, no aids, human-like inputs, track limits by geometry, event-scoped learning (no stored maps from earlier events), no game-physics changes, no AI line or commands, the same car setup (the car file's default, soft tyres) and weather setting, only the counted lap and the corner before it must be clean, infrastructure failures are not driving failures, telemetry is kept.
7. **Protocol, the same as at Imola:** one practice of 10 flying laps on 50 L, then attempts on 15 L. At this track 15 L gives four flying laps (one warm-up, three fast) for the same distance as Imola's three (one warm-up, two fast); the best clean lap counts. Four laps on 15 L work only if the car uses at most 2.8 L a lap, which the shakedown measures; if it uses more, the user decides between more fuel and three laps. A longer track gets the litres three flying laps need (Brno: 16 L).

## Stages

### Stage 0: prepare (about one to two hours; no game)

| Card | What | Done when |
|---|---|---|
| 0.1 | **Find the disguises.** Search the driver, session, planning and report tools for Imola's name, distances, times and files. Known so far: the list below | each entry has a label and an owner card; a test fails if a session asked for another track loads an Imola path, plan, map or place-named setting |
| 0.2 | **Track as an argument** in `gtr2-optimum-plan.py` (which must also run with no recorded laps), `gtr2-explore.py`, `gtr2-block.py`, `gtr2-block-report.py`; **fuel per lap by track** in `fuelbudget.py`; an event starts with **no stored driver map** on any track (at Imola that changes only the out lap and recoveries); a run's time limit can be raised to fit a full race stint (in a block it is 30 minutes now, and the stint takes about 28). Imola stays the default | with no argument every tool gives byte for byte what it gives today (the stored map apart); tests pass |
| 0.3 | **Split the Imola entry of `track_params.json`:** what names a place stays with Imola (`--line-opt-zones`, and `--line-opt` with it: without zones the older driver would reshape the whole line); everything else (brakes, shift speeds, anti-stall, recovery among them) goes with the car to every track | Imola resolves to the same options as before; Oschersleben gets the car part only |
| 0.4 | **Line** from the track file: path starts at the line; margin 1.0 m, up to 2 m on the inside of slow corners (the car cuts them); checked for structures inside the road (`usable.py`); where the boundary lines close in, checked against the road mesh, with a wider margin where the reading is doubtful | whole path inside the corridor for the car's width; a plot of the line between its limits looked at |
| 0.5 | **Speed plan** from the car book at one grip scale, as the driver reads it: the path file's `v_lam` = book at the aimed grip ÷ 1.06, and the same plan as `--plan-file`. Aimed grip **0.92** for the event (about where Imola's practice starts; a median rise of 4 % in speed brings it to about 1.0), 0.85 for the shakedown | on Imola the driver's aim (`v_lam` × 1.06) is the book at the grip asked for at all ten corners; at Oschersleben it is nowhere over the book at 1.0; the path file holds `s`, `x`, `z`, `kappa`, `v`, `v_lam`, `room_l`, `room_r` (without the last two, rules switch off silently); path and plan are tracked in git, added with `git add -f` as Imola's are (`runs/` is ignored) |
| 0.6 | **Dry run** on the offline plant (`harness.py`), which has only the tracker and the pedal law (no governor, learners, gears or braking rebuild) | the path is followed for a whole lap without leaving the corridor; where the path-and-plan rules act (braking into an opposite turn, for one) is listed from the plan |
| 0.7 | **Prediction** completed: corners expected to fail, rules expected to act. The MC12's real 2004 times there looked up | committed before stage 1 |

**Which settings to suspect first:** the postmortem's section 11, group "Looks general, was chosen on Imola's ten corners". Card 0.1 checks that list too, and the `designed` driver's options under it, which nobody has sorted.

**Disguises known so far** (reading only, 2026-12-24):
- `gtr2-optimum-plan.py`: track, car, a lap-time window of 110 to 125 s, recorded laps needed for the grip scale, pass limits in Imola seconds.
- `gtr2-explore.py`: always starts Imola; `--event` does not clear the stored driver map (only `--learn-trial` does, and only Imola's). So every practice since December 17 began with Imola's map of December 14, which only `designed` reads (out lap and recoveries), and a second event at another track would start with a stored one (against the rules).
- `fuelbudget.py`: litres per *lap*; also used live to decide whether one more lap fits. With Imola's 3.42 L, `gtr2-explore.py` and `gtr2-block.py` would refuse four flying laps on 15 L here.
- `track_params.json`: car settings filed under Imola; a new track would start without them.
- `gtr2-block-report.py`: pole and record times.
- Path and plan files are named in the driver's option line; the steering table has Imola in its file name but is car data.
- Not a disguise but at risk: section length 250 m, corner regions, "unfinished" limit 0.84, turning-rate limit 20, ceiling 1.025, all chosen at Imola.

**Gate 0:** all cards done, Imola unchanged (the stored map apart). Else no driving.

### Stage 1: first contact (three runs of the game if the shakedown passes at once, about 1 hour 40 minutes)

1. **Imola baseline.** The frozen driver has never been driven without the stored map (card 0.2), so first: one Imola practice and two attempts of `optimum-q2`. Both must be clean and beat 1:45.593 (proof average with the map: 1:44.930); if not, the cause is found before Oschersleben.
2. **Shakedown,** `optimum-m1`, 3 flying laps at aimed grip 0.85: leaving the garage and the pits, the hand-over at the line, track limits, lap times, fuel per lap, logs. Stop at the second off-track (an option does it) or the first wall contact (no option does: a stop request is written when the live log shows one, `docs/lap-session-monitoring.md`). Repairs of kind *input* or *disguise* only. Three tries at most; then the user hears why it does not get round.
3. **The event,** driver frozen: practice of 10 laps, two attempts of `optimum-q2`, and with the same practice two of `optimum-m1` (order q2, m1, m1, q2) to see whether the qualifying rules carry over as a set. Run it with `gtr2-block.py`: `gtr2-explore.py --event-alt` would give the practice the other driver's options too. Practice stops at six off-tracks, an attempt at two.

| Mark | Asked | If missed |
|---|---|---|
| **Arrives** | all 10 practice laps driven, a clean fast lap in both `optimum-q2` attempts | stage 2 starts with safety, not speed |
| **Learns** | the best clean lap of the two `optimum-q2` attempts within 2 % of the pole: **1:25.2** | stage 2 looks for the largest losses first |
| **Rules carry over** | `optimum-q2` at least as fast as `optimum-m1` on the same practice | its rules are taken apart one by one in stage 2 |

Reported whatever the result: lap against prediction, off-tracks, slides, what practice learned (does the grip scale again end near 1.0?), and which rules acted where.

### Stage 2: explain, then mend

- Look first where Imola's time was found: gears, places where the car runs wide and lifts, braking into an opposite turn or a tightening bend, light rear axle over bumps, sections still rising when practice ends (postmortem, section 12). Before calling an idea dead, its section 6 checks.
- Rank the losses corner by corner: driven against planned, planned against the car book, attempts against each other. The largest unexplained loss comes first.
- For each: what happened, in the raw log; is it line, speed plan, or a rule? Then its label. Only then a change.
- Changes of driving are tried the way that worked at Imola (a 7-lap session with and without it on alternate laps, places named beforehand; followed up if those places gain at least 0.03 s and more than twice the error), and pass the Imola check before they stay.
- **Done** when a new event, as in stage 1, meets its three marks.
- **Budget:** at most five amended rules or two days, whichever comes first. If a mark is still missed then, the plan returns to the user with the list of causes; if it is "Arrives" or "Learns", the honest answer is that the driver does not travel yet.

## After stage 2: practice works up from below (agreed 2026-12-25: "Build and test it"; change 6)

**Why.** At the 1380 m bend the first speed plan is too fast, and practice had no way to find that out short of leaving the road: its learners raised the speeds 2 to 5 % in one lap, also after a lap driven slower than planned. The barrier then ended the practice.

**The rule** (`--optimum-approach 0.93 0.015`, for a speed plan made from the car book and never driven):
1. **Start low.** A corner (speed peak to speed peak) is planned at most at 0.93 of the first plan.
2. **Climb from what was driven.** After a pass without an off-track, the corner may be planned up to 1.5 % faster than the fastest it was asked there and followed.
3. **After leaving the road,** that corner goes 1.5 % below what was asked there and stays there.

The ceilings reached in practice also hold in its later sessions. It names no track, corner or distance, and keeps nothing between events.

**Dropped before building: a stop on a front-grip warning.** The reading that fell with speed at the 1380 m bend was the lower front wheel's, and at 11 of 12 corners it normally lies under the 0.45 proposed, so the climb would have stopped almost everywhere. A load-weighted reading never warns there. Measured against each corner's own first slow lap, it falls so far at normal speeds that the climb would stall near 0.95. So the rule's safety rests on small steps: a corner's first off should come from at most 1.5 % over a speed already driven.

**What it does not show.**
- 0.93 and 1.5 % were chosen knowing the 1380 m bend's data. Only a track not yet driven can judge them (stage 5's closed track).
- Imola's plan is not a never-driven book plan, so Imola's practice does not change (the option is off there), and an Imola check cannot vouch for the rule.
- A 1.5 % step can still take the car off, and an off can end at a barrier.

**Result (2026-12-25): failed.** Two practices ran; both stopped on lap 10 at a slow corner, after the learners had raised its speed while the ceiling held the car back (ledger, events 15 and 16). The bend itself held in both.

**Fixed and under retest (2026-12-25, user: "Fix and retest"):** no learner raises a section or corner on a lap where the ceiling held it back (ledger, change 6b). Same test.

**Retest (2026-12-26, events 17 to 19): failed.** Practices 1 and 2 completed, practice 3 went off on lap 10 and stuck. All three went off at the 1380 m bend on lap 10: the section learner gives back a slide cut and adds its raise in the same lap. Ledger. R1, R2 were then merged and R1 given its one practice (event 20: completed, same off on lap 9). **Open, not agreed:** a limit on how fast a section factor may rise above what was last driven; it needs a new test, and none of R1 to R5 covers it.

**Test (as set):** an offline test of the rule; then three practices at Oschersleben, each with two `optimum-q2` and two `optimum-m1` attempts. **Pass:** all three practices complete their 10 laps and none ends at a barrier; then stage 2's marks are read again.

## Review of 2026-12-26: a learning system that transfers (user's review; R1 to R5 done 2026-12-26)

The user's review was written against `86dc98e`. Its central point holds: changes 5 and 6 failed the same way, a learner raising what another limit kept from being driven (in control terms, integrator wind-up). Its "do not credit what was not exercised" is change 6b, built before the review arrived and in retest now. Nothing else below is agreed.

**The past events replayed (learner state from their logs).** Section factor of 250 to 500 m: 1.016 to 1.018 in events 6, 7 and 9; 1.046 in event 13 (cold margin, lap 1); 1.046 rising to 1.083 in events 15 and 16 (ceiling); flat at 1.000 while held in event 17 (change 6b), then 1.02. Section of the 1380 m bend: 0.94 to 0.99 in events 6, 7 and 9, 1.02 on lap 1 of event 13 and laps 1 to 3 of events 15 and 16, where the limit hid that it was too fast. The corner time learner showed no steady drift in any of them (its multipliers wander within 0.97 to 1.02).

**The interactions the review asks about (read in the code):**

| Pair | Finding |
|---|---|
| Section and corner learners under the approach ceiling | Covered by 6b |
| Either learner under a plan **scale** (cold margin, fuel scale, grip scale) | **Not covered:** 6b looks only at the ceiling. No current run sets a scale |
| Corner multipliers under the off cap | **Gap:** the off cap holds the section factor only, so a corner multiplier can still rise where practice went off. The approach ceiling covers the product when it is on |
| Qualifying's unfinished-section raise | No reading is kept for off-capped or held sections, so it does not raise them. The corner raise of +1 % does not ask the off cap |
| A surplus learned before the limit bound | Not pulled back; no more is added, and the ceiling releases it 1.5 % a lap. A first free lap can still ask 3 to 5 % more at once (event 17, lap 7) |
| Braking zones | The ceiling's backward pass covers them. A section cut is only blended over 100 m, the braking before it is not rebuilt |
| Gear plan | **Stale:** the gear predictor's speed minima and copy of the plan are made once, from the first flying lap, which under the ceiling is the capped plan (`--optimum-gear-cache-refresh` exists and is off) |

**The central question: can it find a corner's speed without failing there first?** Not yet. The ceiling only bounds the size of the failure (one step of 1.5 % over a clean pass). Finding the limit beforehand needs a warning that has been measured, and both tried so far fail: front grip reads low on normal laps at 11 of 12 corners, and grip use gave 3.7 s of lead at Imola but was not specific (`racecraft-controller-plan.md`).

**Sources, and how far each was read:** anti-windup (MathWorks; full page): stop or unwind the accumulator while the output is clipped. Reference governors ([survey](https://merl.com/publications/docs/TR2016-102.pdf); introduction and scalar form): an add-on that leaves the controller alone and moves its target only as far as a forward prediction says the limits allow; ours is a ceiling with no prediction. SafeOpt and learning MPC for racing (abstracts): widen outward from demonstrated points. Road-friction review (partly): grip is not observable without excitation. Laurense and Gerdes (abstract): at the limit, hold the tyre's slip angle rather than guess the grip. Kapania and Subosits (abstract): speed profile and path in turns. Not read: the tyre-excitation paper and the tube-MPC paper (both refused the fetch).

**Proposed order (each needs your word; no held stage is opened):**

| | Work | Game time | Why here |
|---|---|---|---|
| R1 | One contract in one place: learners see "held" wherever the speed finally asked is under theirs (ceiling, scale, off cap), with tests that replay events 13, 15 and 16 through both learners and a ceiling together | none, then one practice | Closes the two gaps above for every limit, not pair by pair |
| R2 | Demonstrated, estimated and unknown kept apart per corner, with tyre temperature and fuel beside the demonstrated ratio | none to build | The ceiling already is a crude "demonstrated"; cold attempts take warm ratios today |
| R3 | Warning indicators scored on events 6 to 17 (lead time, false alarms), several together | none | Only this answers the central question; stop if none warns in time |
| R4 | Why the 1380 m bend gives 18.3 of 21.8 m/s2, compared at the same place and state | none | A prediction fault here would recur on every track |
| R5 | Gear cache refreshed when the plan changes; the unwind gate in a matched pair | two events | Both are built; each is one controlled comparison |

Not taken up now: a Gaussian process or MPC (no evidence yet that a simple rule cannot do it), a corner correction table (forbidden), the line work (Stage 3, held), Brno (closed). Measures to report with every event, as the review asks: laps completed, first and last lap time, deficit to the real time, rules changed, exceptions (none), and whether an Imola check exercised the rule or only showed it does nothing there.

## Change 7: one limit on the speed finally asked (user's second review of 2026-12-26, Phases A and B)

**What event 20 did (from its log).** The factor of 1250 to 1500 m went from 0.927 to 1.014 in one update (9.4 %). While the holdback rule held the factor, the incident cut was still being given back inside the learner (4.8 % stored unseen); on the first free lap that came out together with half the cut (2.3 %), a sustained-grip step (1.5 %) and a change of the grip plan (0.6 %). So the holdback rule (R1) had a hole of its own.

**But the jump was not the whole cause.** In events 17 to 20 the car left its path or slid between 1360 and 1450 m from lap 4 or 5 on, at speeds it went on to certify, and two of the offs came within one 1.5 % step of a speed driven cleanly before. A limit on the rise alone, replayed, still allowed them. What it needs is for that trouble to take speed off where it is set, upstream.

**The rule** (the same option, `--optimum-approach 0.93 0.015`; it replaces change 6's one ceiling per corner):
1. The lap in 25 m cells. The speed **finally asked** in a cell is at most the first plan times the cell's ratio, 0.93 at first. Grip learner, corner learner, a cut given back, blending and a released scale all pass through this one limit.
2. A clean pass certifies what was asked, but at most 3 % over what the car did; the ratio may then be 1.5 % over that. A slow car never lowers it.
3. Trouble (the learners' own measures: a slide of 0.2 s, or off the path near an edge) takes the cells from 100 m before it 1.5 % under what was asked there, at once; on a second pass in trouble a cell is held.
4. After leaving the road: as before (the corner's cells go 1.5 % under and stay).
5. In the learners: an incident cut is not given back on a lap that was held back; a point where the car was over 3 % under even the limited ask does not count as held.

Kept per cell, apart: the limit, what a pass certified, what the car itself did, that pass's tyre temperature and fuel, and whether trouble has since spoken against it.

**Replay of events 17 to 20** (what the rule would have allowed, not what would then have happened): at 1340 m on laps 7 to 10 at most 50.5 m/s, where the asks that went off were 53.3 and 53.6; on the car's own speeds it costs about 0.25 to 0.3 s a lap, the same on lap 10 as on lap 1; 11 to 13 of 70 cornering cells end held.

**What it does not show.** 25 m, 3 %, 100 m and "twice" were chosen knowing these events: only a track not yet driven judges them. **Imola:** not run; the option is off there and nothing is held there, so its learners are as before (offline test).

**Prediction (written before the first lap):** all three practices complete 10 laps and none ends at a barrier; no off-track at the 1380 m bend and at most one elsewhere in a practice; from lap 6 the speed asked at 1340 m is 52 m/s or less; attempts clean, best laps 1:27.1 to 1:27.9, no faster than events 17 and 18 (the qualifying driver's extra raises now stop one step over what practice drove); "Learns" (1:25.2) stays missed.

**Test (as for change 6):** three practices, each with two `optimum-q2` and two `optimum-m1` attempts. **Pass:** all three complete their 10 laps and none ends at a barrier.

**The rest of that review, in its order:** validating the unwind option, the high-speed envelope (speed, sideways, braking and drive accelerations actually used against the car book), a check before a corner that the request is justified, and spending practice laps where they tell most come after this test. Stage 3 and Brno stay held and closed.

## A general driver (the user's strategic guidance, 2026-12-26)

The guidance: judge the work by whether it makes the next circuit easier, not only by this one's lap time. Held stages and Brno stay as they are.

| Idea | Where the project stands |
|---|---|
| Driving, car, track, conditions and experience kept apart | Largely so: car book, path and speed plan, event memory. Knowledge that carries over is of driving and the car; what is learned about a track stays within the event (rule 6, unchanged) |
| A local problem stands for a competence | The 1380 m bend is high speed with high sideways demand, which Imola never exercised. Lowering the limit there mends this event; correcting the car book's high-speed grip would carry to every track |
| Predicted, demonstrated, inferred, untested | Demonstrated and predicted are apart since change 7, by place. By physical regime (speed, sideways, braking and drive acceleration) is the envelope study still to do |
| Learning rate, not only the best lap | Recorded but not reported. From now each event reports the first and tenth practice lap, the laps to within 1 s of its best, attempts against the real pole, rules changed so far, and whether Imola was checked |
| Preparation is not intelligence | Part of Oschersleben's gap is its automatic line: at Imola the worked-out line was worth about 0.9 s by the car book |
| Several development circuits | Each needs the user's word. Oschersleben is now one; Brno alone is unseen |

**One proposal from it, to be checked offline before anything is built:** start the limit by regime instead of a flat 0.93 everywhere. Where speed and sideways demand lie inside what the car has demonstrated on any track (a property of the car, not a map of a track), start near the car book, which would save the laps spent climbing; where they lie outside it, start lower and climb as now. **Check:** do the cells that had trouble or an off at Oschersleben lie outside the demonstrated envelope more than the others? If not, the proposal is dropped. It uses the same data as the envelope study.

Not read: the five research sources named with the guidance.

### Added the same day: learn the car, not the circuit

A second piece of guidance, with one question to steer by: with all knowledge of the circuit just mastered removed, how much better a driver are we still? It asks for a driver that needs less editing at each new circuit, while still chasing the real times.

| Idea | Where the project stands, and what follows |
|---|---|
| Learn vehicle behaviour, not local speed settings | The event learning adjusts speeds by place. The envelope study above is the first step the other way: predicted against achieved sideways, braking and drive acceleration from the logs, offline, before anything in the driver changes. A correction goes into the car book only if it predicts sessions and corners it was not fitted on |
| Interacting rules | The driver's option file holds 58 options. Two faults of this day were rules that happened to work at Imola: a limit counting trouble only beyond 2 m, where the road gives 1.5 m, and a downshift test hanging on where the lowest point of a flat slow stretch falls, with a second rule then holding the high gear. When a rule fails on a new circuit, first see whether it can be derived from what it stands for (room, the stretch, the car's pull) rather than given another threshold |
| Speed and line are intent, not duty | The speed law and the path follower decide apart. A governor that gives up speed to hold the line when both cannot be had is a candidate, after the car book predicts high speed |
| Predictive control again | Horizon was limited by its line and car model, both much better since. Not before the envelope study shows the model is good enough to predict with |
| Informative experiments | Targeted practice laps (the review's item 7) and, at Imola or Oschersleben, deliberate tests of the regimes the envelope lacks. Each needs a stated question |
| Recovery | Not a current work item; off-tracks and how they were recovered are logged and can be studied |
| Generalization within familiar circuits | Same driver, other line, fuel, tyre state or a small disturbance: not yet tried as a test of understanding |
| Control timing | Measured in event 21's practice: loop interval median 23.0 ms, 95th 24.0, 99th 30.0, longest 127, 0.03 % over 50 ms. That is the loop's period, not the delay from command to car |

**Added measure, reported with each new circuit:** driver changes it needed before it could be driven. Oschersleben so far: the seven changes, and the downshift fix.

Not read: the five research sources named with this second guidance.

**Scheduled for later (user, 2026-12-26):** a 1 to 1.5 h practice with pit visits for tyres, fuel and setup, carried on to qualifying and the race (`docs/open-items.md`, "Long practice with pit visits"). It is its own protocol; this plan's 10-lap practice and pass criteria stay.

## Change 8: short of room is trouble (2026-12-26, after event 21)

**What failed.** Event 21 (change 7) went off on lap 8 at 1395 m, so the first point of its prediction failed. The car had been running wide at the bend's exit for laps, but the limit counted trouble only beyond 2 m from the line, where the road gives 1.5 to 2.2 m. Lowest room beside the car's centre at 1340 to 1420 m on laps 1 to 5: 0.9, 0.9, 0.6, 0.3, 0.3 m, nearly the same in events 17 to 20: it shrank with each raise.

**Rule** (`--optimum-approach-room 0.5 0.4`): a pass of a cell with under 0.5 m of room, 0.4 m or more less than the most any earlier pass of it kept, counts as trouble, with what change 7 does about trouble. A place the line always takes close to the edge (3200 m) is not flagged.

**Replay** of the practices of events 17 to 21: the bend is flagged on lap 4 in all five (first offs on laps 10, 10, 10, 9, 8); 1.8 cells a clean lap flagged elsewhere or there, nearly all the bend and its exit. **The two numbers were chosen on these same five practices, all off at the same bend: not proof.**

**Also in this retest:** the attempts run with the downshift fix (`--optimum-gear-flat 1.5`); event 21's repeated attempts with it were 1:27.34 and 1:27.35 (q2) and 1:27.62 and 1:27.61 (m1) at best, all clean.

**Prediction, before events 22 to 24:** all three practices complete 10 laps and none ends at a barrier; no off at 1340 to 1420 m; the bend is first flagged on lap 3, 4 or 5; at most one off per practice elsewhere; attempts clean, q2 best 1:27.2 to 1:27.7.

**Test:** as before, three practices each with two q2 and two m1 attempts; all three complete 10 laps and none ends at a barrier. Event 21 does not count: it drove change 7 alone. The retest of change 7 stops at one event, since its rule had already failed at the bend.

## Change 9: inside the turn is not too fast (2026-12-26)

**Found in the logs.** The largest gap between today's driver and the best lap before the retest is 3,000 to 3,400 m. At 3,200 m the car is 2.3 m **inside** its line, the same on a slow second practice lap as at speed, so the distance-off-line test (over 2 m with under 2 m of room) fired every lap: the approach limit held those cells and the learner cut the 3,000 m section (factor down to 0.95). No slide there lasts 0.2 s. Less speed makes the car turn more, so the two rules drove each other down.

**Rule (`--optimum-learn-err-outside`, off unless asked):** a path error marks an excursion only when the car is not inside the turn. Outside, and on straights, as before; slides, lack of room (change 8) and off-tracks are unchanged. It names no track or corner.

**Test, written before driving.** One event first (practice with the option, two `optimum-q2` and two `m1` attempts). Today's `q2` best laps take 13.24 to 13.30 s from 2,950 to 3,450 m (six attempts, events 22 to 24). **Screen passes** if the practice completes ten laps, nothing goes off at 2,950 to 3,450 m, and the `q2` stretch is at least 0.2 s quicker. Then two more events, for the same reliability rule as before (all complete, none ends at a barrier). **It fails** on an off-track there or a gain under 0.2 s.

**Result (2026-12-26): passed.** Screen and both reliability events: every practice completed ten laps, no off-track anywhere, and all twelve attempts were clean. **Adopted** for Passport practice and attempts.

| Event | Practice, 10 laps: best | q2 attempts, best | m1 attempts, best | q2, 2,950 to 3,450 m | Off-tracks |
|---|---|---|---|---|---|
| 22 to 24, without it | 1:27.51 to 1:27.83 | 1:27.17 to 1:27.55 | 1:27.36 to 1:27.77 | 13.24 to 13.30 s | 0 |
| 25 | 1:26.95 | 1:26.54, 1:26.56 | 1:26.73, 1:26.76 | 12.79, 12.78 s | 0 |
| 26 | 1:27.37 | 1:26.80, 1:26.76 | 1:26.89, 1:26.89 | 12.65, 12.61 s | 0 |
| 27 | 1:27.31 | 1:26.99, 1:27.00 | 1:27.13, 1:27.10 | 12.82, 12.83 s | 0 |

The stretch is 0.5 s quicker in all three. Best attempts differ by 0.4 s between events (1:26.54 to 1:26.97), more than between attempts in one event: what practice learned still decides the pace. These attempts also carry the unwind option (about 0.1 s). Still short of the 1:25.2 mark by 1.3 s at best. Not used at Imola.

## What limits the pace now (2026-12-26, after events 25 to 27)

- In the three practices the section learner was held back in most of the lap on almost every lap (about 11 to 13 of 15 sections): one corner point under its ceiling holds its whole 250 m section (R1). The learner therefore rarely raises anything in ten laps.
- The three events' best attempts differ by 0.48 s (1:26.54 to 1:26.97). In event 25 the sections at 750 and 1,750 m were raised to 1.045; in the other two they stayed at 1.0. Those two places hold 0.36 s of the difference.
- **Candidates, neither built nor agreed:** (a) let the section learner raise a held section now that the ceiling bounds the speed finally asked (change 7), which reverses R1 and needs its own test, since events 15 and 16 spun after learners raised under an older ceiling; (b) a longer practice, which changes the ten-lap objective; (c) narrower sections for the hold.

## Change 10: the learner may raise under the ceiling (2026-12-26, agreed: "Test it")

**Rule (`--optimum-holdback-release`, practice only, Oschersleben only):** a section the approach ceiling holds is no longer barred from rising; the ceiling bounds the speed finally asked by itself (change 7) and still climbs at most 1.5 % a certified pass. A section held by a plan scale (cold tyres) still may not rise (the failure of event 13). Off-track cuts, incident cuts, the corner learner's hold and the ceiling itself are unchanged. This reverses part of R1.

**Risk.** Events 15 and 16 spun on lap 10 after learners raised under an older ceiling that did not bound the speed finally asked. A factor that rose unseen also meets the speed where the ceiling later climbs, and at points with no ceiling (under 8 m/s2 of cornering).

**Test, written before driving.** Events as 25 to 27 (same practice options plus this one; attempts unchanged). **Screen (one event):** the practice completes ten laps with no off-track, the attempts are clean, and the mean `q2` best is under 1:26.55 (events 25 to 27: 1:26.55, 1:26.78, 1:26.99; mean 1:26.77). **Then two more. Pass:** all three practices complete ten laps, none ends at a barrier, at most one off-track in the three, all attempts clean, and the mean of the three `q2` means is at least 0.2 s under 1:26.77. **Fail** otherwise; an off-track that ends a practice stops the test there.

**Result (2026-12-26): failed; not adopted.** Event 28 (block 20261226_200032): the practice went off on lap 10 at 460 m, and its first qualifying attempt went off twice at 2,055 m, which ended the test (the other three attempts were cancelled, the decision being clear).

- **How far proposals ran ahead** (the check added above): section factors climbed every lap, to 1.19 at 1,750 m and 1.14 to 1.17 in four others, against ceilings of 1.0 to 1.08 by corner.
- **Why the ceiling did not hold it:** it is a rate limit, not a limit. With proposals far above it, it rose 1.5 % on every clean pass, with nothing that judges grip; and the learner judged grip from a speed the ceiling held, so it kept reading spare grip. That is R1's wind-up again.
- **The time is there:** before the second off, the attempt's lap 2 was 1:26.25, against 1:26.54 for the best clean lap before (a single lap, from a session that failed).
- **Next form, not built:** a proposal never more than one step above what its section has certified. It bounds the run-ahead; it does not by itself say when the climb should stop, which needs evidence taken at the speed driven.

## Falling grip as a warning, replayed (2026-12-26, offline; nothing built)

The user's question after change 10: are speeds raised in steps without noticing grip fall with each step? The ceiling is: it reads no grip. Replayed over every Oschersleben practice on record (8 that went off, 6 clean; 64 cornering cells of 25 m): the load-weighted front grip reading, off the brake, median by cell and lap, against the mean of that cell's first two readings in the same practice, counted only once the speed there is up 0.5 %.

| Drop that warns | Off-tracks warned (of 8) | Warning ahead, median | Clean practices: cells warned, cost of holding them |
|---|---|---|---|
| 0.05 | 8 | 5 laps | 18, 0.21 s a lap |
| 0.10 | 7 | 4 laps | 7, 0.03 s |
| 0.15 | 7 | 4 laps | 1, 0.00 s |
| 0.20 | 7 | 4 laps | 0, 0.00 s |

A fixed reading does not work: under 0.6 it warns of 5, under 0.5 of 3 (front).

- **Stopping the climb is not enough.** At the 1,380 m bend the warning came on lap 5 with the speed already what it was on the lap before the off (46.8 to 47.5 m/s; clean practices 46.2). The rule would have to step back about one step (1.5 %) as well. At 460 m the earliest warning at 0.15 came at 28.1 m/s, against 28.4 before the off and 27.5 in clean practices.
- **Missed:** event 21's off (1,395 m, lap 8).
- **What this is not:** the threshold was chosen on these same logs (0.10 to 0.20 give the same seven); one track and car; the grip reading is the game's; tyre temperature is mixed into it; a replay cannot show what the car would do after backing off.

## Change 11: a falling grip reading steps back (2026-12-26, agreed: "Build and test")

**Rule (`--optimum-approach-grip 0.15`, practice):** each 25 m cell's front grip reading (load-weighted, off the brake, median of a pass) on its second and third flying passes is its reference. A later pass with the car at least 0.5 % faster there and a reading 0.15 lower takes the cell's ceiling a step below what was asked, and holds it. It names no track or corner.

**Replay of the built code over the 14 practices:** the same as the analysis: 7 of 8 off-tracks warned at the same places and laps, clean practices warned in 0 to 2 cells, on laps 9 and 10.

**What the test must show.** Alone, on today's adopted setup, the rule would almost never act (clean practices stay under it), so it could show no benefit. It is tested where it is needed: **with change 10 on** (`--optimum-holdback-release`), the setup that went off in event 28.

**Test, written before driving.** Events as 25 to 27 with both options in practice; attempts unchanged. **Screen (one event):** ten practice laps with no off-track, attempts clean, mean `q2` best under 1:26.55. **Then two more. Pass:** all three practices complete ten laps, at most one off-track in the three, all attempts clean, mean of the three `q2` means at least 0.2 s under 1:26.77. **Fail** otherwise. **Expected:** warnings at 375 to 425 m around lap 8 and at the 1,380 m bend; the practice more likely than not to stay on; the attempts at risk, since the released factors reach them and the rule does not act there (event 28's attempt went off at 2,055 m, which no warning in practice would have covered).

**Result (2026-12-26, event 29, block 20261226_212958): the screen failed in the attempts; the practice passed.**

- **Practice: ten laps, no off-track, best 1:26.28**, with change 10 on (which went off in event 28). Seven warnings, from lap 9 on: 425, 3,200, 400, 875, 1,600, 2,625 and 2,650 m. Factors still ran to 1.19.
- **Attempts: both went off** on lap 2 at 430 m and again on lap 3 (q2 and m1, so the qualifying extras are not the cause). Before the off they asked 1.5 to 3 % more than practice ever asked there (360 m: 35.6 against 35.1 m/s). The saved ceiling stands one step above the last clean pass, and attempts ask that step, which was never driven. The warning had lowered the cells at 400 and 425 m, not the approach to them.
- **So:** with proposals high, the ceiling is what sets the speed, and attempts must ask no more than practice asked. This is the certified-against-demonstrated gap of the guidance. Under R1 the plan's factors kept the step out of reach.

**Next form, not built:** attempts load what practice last asked and drove cleanly, not one step over it; and a warning holds the cells before it too (as trouble does, 100 m).

## Change 12: attempts ask only what was driven; a warning holds the way in (2026-12-26, agreed: "Build and retest")

**Rules.** (a) `--optimum-approach-driven` (attempts): in any 25 m cell no more than practice asked there and drove cleanly (`proven`: the ask, where the car came within 3 % of it), not the step over it that the saved ceiling allows. (b) With `--optimum-approach-grip`, a warning also steps back and holds the cornering cells from 100 m before the warned cell.

**Test, written before driving.** As change 11's: practice with changes 10 and 11 on (with (b)), attempts unchanged but for (a). **Screen (one event):** ten practice laps with no off-track, attempts clean, mean `q2` best under 1:26.55. **Then two more. Pass:** all three practices complete ten laps, at most one off-track in the three, all attempts clean, mean of the three `q2` means at least 0.2 s under 1:26.77. **Fail** otherwise.

**Result (2026-12-27): passed.** All three practices completed ten laps with no off-track and all twelve attempts were clean; the mean of the three `q2` means is 1:26.45, 0.32 s under the 1:26.77 of events 25 to 27. **Adopted** for Passport: practice with changes 10, 11 and 12, attempts held to what was driven.

| Event | Practice, 10 laps: best | Warnings | q2 attempts, best | m1 attempts, best | Off-tracks |
|---|---|---|---|---|---|
| 25 to 27, before | 1:26.95 to 1:27.37 | - | 1:26.54 to 1:27.00 | 1:26.73 to 1:27.13 | 0 |
| 30 | 1:26.72 | 8 | 1:26.41, 1:26.36 | 1:26.47, 1:26.49 | 0 |
| 31 | 1:26.81 | 6 | 1:26.48, 1:26.50 | 1:26.59, 1:26.59 | 0 |
| 32 | 1:26.74 | 6 | 1:26.44, 1:26.50 | 1:26.60, 1:26.54 | 0 |

The events also agree better: their `q2` means lie within 0.11 s, against 0.44 s before. The released block still lets section factors run to 1.19; what holds the car is the ceiling, the warning and, in attempts, the driven limit. One track and car; the numbers 0.15, 100 m and the rest were chosen on Oschersleben logs, so this is a prospective test there, not transfer. Still 1.16 s short of the 1:25.2 mark at best. Not used at Imola.

## Learning to drive, not track speeds (the user's guidance, 2026-12-27)

**Baseline kept:** practice with changes 10 to 12, attempts held as in events 30 to 32. **Order taken:** (1) offline audit of events 28 to 32, (2) the Imola comparison below, (3) a predictive check or anti-windup only for a weakness shown, (4) where the Oschersleben time is. Held stages and Brno are unchanged; a learned-trajectory method (LMPC), a reference governor and regime models are ideas for later, none built. The linked works were not read for this.

**The audit (events 28 to 32, logs only; cornering points = more than 8 m/s2 of the first plan).**

| Question | Finding |
|---|---|
| Do proposals pile up unasked? | **Yes.** The section learner proposed about 13 % (median) more than was asked on laps 3 to 7 and 10 % on lap 10, on almost every point; factors reach 1.19. The ceiling alone set the speeds: the learner's part is idle. Harm so far: none seen; it could surge where no ceiling stands |
| Do pieces from different laps fit together? | **No fault found at this stage.** Twelve fast attempt laps of an event differ by under 0.3 m/s at the corners; the best speed of each place joined is 0.15 s under the best lap and brakes nowhere harder than a driven lap. Way in against way out: the spread is too small to say |
| What does "demonstrated" mean? | **A correction.** The certificate is the asked speed where the car came within 3 % of it. Attempts held to it ask what practice *asked*, not what the car did: the car runs a median 1.4 % under the ask, over 3 % under on a fifth of cornering points. The words in change 12, "what practice drove", claim more than the rule does |
| Where is the time? (car book on this line at grip 1.0 against the q2 bests, same integration; approximate) | Of 3.5 s: cornering 1.9, full power (mostly slower exits carried on) 1.2, braking 0.45 |

The gap to the real pole at the best validated lap is **2.8 s** (1:26.36 against 1:23.543).

**Candidate from the audit, not built (a driving rule; needs the user's word):** anti-windup: a section's factor may not stand more than one step above what was last asked there. No lap-time gain expected; it keeps the learner's state true.

## Imola comparison on a fresh line (written before driving, 2026-12-27)

**Arms.** *Old:* the code of commit `89bd068` (before any change made from Oschersleben driving), in `.reference/at-89bd068`, with the Imola practice options (`optimum-m1`), attempts `q2` and `m1` as they were at Imola. *New:* today's code with Passport's practice options and attempt options. **Both:** the same line and speed plan made by `gtr2-optimum-plan.py --track imola-book --book 0.92` (the tool used for Oschersleben; nothing from Imola's mature line), an empty event memory, one practice of 10 flying laps on 50 L, then `q2`, `q2`, `m1`, `m1` of three laps on 15 L. Old first. A second pair in the opposite order if the attempt means differ by under 0.3 s or a practice ends early.

**Reported for each:** laps to the first off-track, off-tracks, first flying lap, rate of improvement, best practice lap, attempt bests and means, grip warnings.

**Prediction.** Old: at least one off-track (at Oschersleben practice finished in 4 of 15 events at first). New: a practice without one; slower first laps (it starts 7 % under the plan); attempts not slower than the old driver's by more than 0.3 s. **The claim of a generally better driver stands** if the new one has fewer off-tracks and is within 0.3 s on the `q2` mean, or is 0.3 s quicker with no more off-tracks. Imola is familiar to the project: a controlled transfer and regression check, not an unseen track.

### Result (2026-12-27): safer, not faster

| | Old, pair 1 | New, pair 1 | New, pair 2 | Old, pair 2 |
|---|---|---|---|---|
| Practice: clean laps, best | 10, 1:49.49 (one off on the out lap) | 10, 1:49.78 | 10, 1:49.88 | 10, 1:49.27 |
| First flying lap | 1:51.13 | 1:55.04 | 1:54.97 | 1:50.98 |
| `q2` best laps | 1:49.02, 1:49.00 | 1:49.21, 1:49.26 | 1:49.66, 1:49.66 | **both stuck near 19 m/s from lap 2** |
| `m1` best laps | 1:49.17, 1:49.21 | 1:49.82, 1:49.97 | 1:49.94, 1:50.01 | 1:48.56, 1:48.69 |

**Verdict: the claim of a generally better driver does not stand.** On the attempts that finished, the new driver is 0.44 s slower on `q2` (1:49.45 against 1:49.01) and about 1.0 s slower on `m1`. It never failed: no off-track on any timed lap and no stuck run, where the old one stalled both `q2` attempts of pair 2 and went off once on an out lap. The prediction held for practice and the first laps, and was wrong on pace; the rule did not foresee a failure that is not an off-track.

**What the comparison shows** (times by the speed logs, means of the fast laps):

- **The old driver's failure is one already mended.** Its speed target stayed at 18.1 m/s for 91 s while the plan asked 38: the slip governor's cap set just under 20 m/s, fixed 2026-12-25 from an Oschersleben run. A fix that travelled.
- **The ceiling costs pace in ten laps.** It starts at 0.93 of the plan and climbs 1.5 % a clean pass: the first flying lap is 4 s slower, and at corners the new driver ends asked 1.033 of the plan against the old one's 1.040 to 1.048.
- **One corner region never rose** (0.955 while the others reached 1.00 to 1.07); at the chicane, 3,000 to 3,200 m, the new `q2` is asked 2 to 4 m/s less and loses about 0.6 s. Which rule holds it is not yet read.
- **A gear rule's forecast was wrong by far.** In `m1` it gave 0.010 s for 2nd in two slow corners, under its 0.012 threshold, so the car stayed in 3rd and lost about 0.5 s. The flat-stretch mend of change 8 lowers the corner speed the forecast sees (21.9 against 23.9 m/s), so it falls under the threshold.
- **Read since (same day):** the holds and the gear forecast are traced under "Generalizing without giving up pace"; the 0.5 s above is withdrawn there.
- **Practices differ.** The new driver's `q2` moved 0.4 s between its two, the old one's `m1` 0.6 s, on the same line: one event is not a measure.

## Lap-time targets at Oschersleben: a ladder (the user, 2026-12-27)

As at Imola: our car's own real times (the #33 AF Corse MC12, winner of the 2004 race) and then the overall pole, taken one rung at a time. Sources: `knowledge/topics/real-life-reference-times.md`.

| Rung | Time | What | Ours on 2026-12-28, with the kept line (stage 3) | To go |
|---|---|---|---|---|
| 1 | 1:31.758 | race average lap of #33 (3:00:27.405 over 118 laps, pit stops included) | every lap but the first of a 50 L practice is under it (about 1:27 to 1:30); no race stint with a stop driven here | not like for like yet |
| 2 | 1:25.683 | #33's best race lap | **reached:** 1:25.50, a clean practice lap on race fuel (50 L) | done |
| 3 | 1:23.728 | #33's qualifying | 1:25.42, best clean attempt on 15 L | 1.69 s |
| 4 | 1:23.543 | overall pole (#4 Saleen S7-R; the game's track record) | the same 1:25.42 | 1.88 s |

Race rungs are judged on race fuel, qualifying rungs by the best clean lap of the attempts (the user, 2026-12-23). The overall fastest race lap, 1:24.701 (car #5), is noted and is no rung, as at Imola. The plan's own mark of 1:25.2 (within 2 % of the pole, "Learns") and its stage criteria stay as agreed.

## Generalizing without giving up pace (the user's guidance, 2026-12-27)

Guidance to weigh, not a list to carry out. It reads the Imola comparison as the next counterexample: the old driver is fast, it is not dependable when the line or the circumstances change, and the synthesis keeps Passport's dependability while winning the pace back and then going past it. No going back to the old driver, and no compromise made per circuit. The lap-time ladder, the stage gates and Brno are unchanged, and nothing in the guidance conflicts with them.

**Taken into the plan**, in this order:

| Order | Item | State |
|---|---|---|
| A1 | Why the Imola chicane stays held | read from the logs (below); candidate not built |
| A2 | The gear decision that stayed in 3rd | read from the logs (below); candidate not built |
| A3 | What keeps practice from converging in ten laps | counted (below) |
| B1 | Holds that are looked at again when their evidence changes | candidate from A1 |
| B2 | A rise per pass that follows the evidence (line followed, road left, grip healthy) rather than a fixed 1.5 %; no warning seen is not evidence of grip in hand | studied, built as change 15, tested and rejected (below) |
| B3 | What is learned in one corner predicting another (speed, curvature, combined demand, road width, tyres): leave whole corners and events out, never random rows | done offline 2026-12-27: no transfer between the two tracks; not built (below) |
| B4 | A gear decision judged over the corner, its exit and the run to the next braking | part of A2 |
| C1 | Screen offline on both circuits, then drive targeted tests; keep the mature Imola champion and the change-12 baseline; Brno unseen | standing |
| C2 | Report completion (how often an attempt finishes) beside pace given completion; never drop failed runs | for every comparison from now |
| C3 | A common baseline, the old driver with the stuck-speed mend only, to price the new learning and supervision by themselves | done 2026-12-27: ours 0.16 (`q2`) and 0.25 s (`m1`) slower on the fresh Imola line, both clean (below) |
| C4 | Attribute time lost on the straights to the exit, gear or throttle that caused it | done offline 2026-12-27: 0.56 of 0.74 s is inherited from the speed the stretch starts with (below) |

Stitching laps together gets no more work (the audit found no fault), and anti-windup waits until piled-up requests are seen to cost something.

### A1: what holds the chicane (tested: the limit replayed over both practices, matching the logged ceilings)

The two cells at 3,075 and 3,100 m end practice at 0.903 of the plan. On flying laps 1 and 2 the car was 2.04 to 2.07 m off its line at 3,109 m, just over the 2.0 m that counts as trouble with little road left, and two flags hold a cell for good. On laps 3 to 10 the error was 2.07 to 2.10 m again, with the speed down from 20.6 to 19.8 m/s and the front tyres up from 54 to 66 °C. The old `m1`, at 20.4 m/s there, had the same 2.10 m. **The step down did not change the symptom, so speed was not its cause, and no rule reads that.** The 3,100 m cell never certified any speed.

What it costs is less certain than first said: from 2,975 to 3,200 m the new attempts took 7.63 to 7.67 s, the old `m1` 7.50 s and the old `q2` 6.99 s (4 laps). So 0.1 to 0.7 s, depending on which old run is the measure.

Oschersleben has a hold that looks like it and is not the same. 1,250 to 1,450 m ends at 0.90 to 0.97 in all three practices of events 30 to 32. Read lap by lap in one of them, the flags are single passes with 0.29 to 0.44 m of road left, where the most any earlier pass kept was about 0.85 m; other passes, many at the same or higher speed, kept 0.6 to 1.2 m. So it is scatter near the 0.5 m line, measured against the best pass so far, which only rises: the more laps, the likelier a flag. **That same rule is what stopped the offs at the 1,380 m bend (change 8), so it is not to be loosened without off-tracks as the first test.**

### A2: the gear (tested on logs; the forecast rerun is not exact)

At 1,480 m `m1` stayed in 3rd and took 7.82 s to 300 m past the corner, `q2` in 2nd 7.54 s: **0.28 s**, not isolated (the two drivers differ in other options; the old driver used 2nd there and took 7.40 to 7.44 s). At 2,605 m the earlier claim does not hold up: `q2`'s own laps give 2nd 0.30 s, `m1`'s show none (one lap in 2nd). **So the "about 0.5 s at two corners" written above is withdrawn.**

The forecast said 0.010 s. Two things make it small (rerun from the logs: 0.04 s as coded, so the rerun is not the game's own number):

- **It forbids the car to go faster than a plan saved on the first flying lap**, under the 0.93 ceiling, and never refreshed. Both gears run into it, and come out equal. Without that cap the same 3 s gives 0.31 s.
- **It stops after 3 s and drops the speed it has gained.** Carried to the next braking point it gives 0.14 s even under the saved plan.

One part of the driver's own restraint is read as the car's ability.

### A3: what stops ten laps (tested: replay of five practices, events 30 to 32 and the two new Imola ones)

Ten clean passes from 0.93 at 1.5 % a pass could reach 1.079.

| Where each cornering cell ends | Oschersleben (204) | Imola fresh line (152) |
|---|---|---|
| Never held, still climbing when practice ended | 51 %, at 1.025 (median) | 64 %, at 1.039 |
| Held on the way into a grip warning | 24 %, at 1.017 | 22 %, at 1.032 |
| Held by a grip warning itself | 10 %, at 1.032 | 8 %, at 1.032 |
| Held after trouble twice | 15 %, at 0.93 to 0.96 | 6 %, at 0.90 to 1.02 |

Of all passes, 64 and 75 % gave a full step; 22 and 17 % gave less because the car was more than 3 % under what was asked; the rest were held or in trouble. **Both halves of the guidance's suspicion are true:** most corners simply run out of passes, and the lowest corners are held by two flags. In the plan's own lap time (arithmetic on the plan, not measured in the game), raising the trouble holds to 1.032 gives back 0.43 s at Oschersleben and 0.30 s at Imola, the warning holds 0.18 and 0.06 s, the still-climbing cells 0.53 and 0.35 s. Every corner at 1.079 would be 2.1 and 1.5 s; nobody has shown the car can drive that.

### The four papers (read 2026-12-27, the user's goal)

| Paper | Read | What it says | What the plan takes |
|---|---|---|---|
| Wischnewski, Betz and Lohmann 2019, approaching the handling limit | abstract only (publisher and university repository refuse automated access) | One scale factor on the planner's largest accelerations is adapted on line; the limit found belongs to the planner and controller together, not to the tyre | Our ratios are that idea per 25 m of lap. A vehicle-wide ratio that informs cells not yet proven is part of B3 |
| Sui and others 2018, StageOpt | full text | Safety and gain are separate functions; the safe set is grown from a safe seed through confidence bounds that only narrow; points near the edge of the set are probed where least certain | Keeps our signals (slide, room, path error) apart from lap time. **Their bounds only narrow because their world does not change; ours does (cold tyres, fuel, a cell judged on two laps), so a hold must be open to later evidence** (candidate 1) |
| Benciolini and others 2023, exploring in iterative Gaussian process regression | full text of the method, results in part by summary | The learned residual takes sideslip, yaw rate and steering, not a place on the track; exploration is weighted to where the model is uncertain, early, then switched off | Inputs for B3 free of place; no evidence that it transfers, so B3 stays an experiment with whole corners held out |
| Duhr and others 2021, time-optimal gearshift | full text | The best gear depends on what the speed is worth down the whole straight, not on a rule at one point; a tuned engine-speed threshold comes close, but 2 % off it costs about 50 ms | Candidate 2 as planned: judge the gear by the time to the next braking point |

### Candidates (driving-rule changes: built on the user's goal of 2026-12-27)

1. **A step down that changes nothing is withdrawn.** If the symptom is still there, no smaller, at the lower speed, lift the hold and count it again only if it grows. Predicts: the chicane climbs like its neighbours with the same 2.1 m error. Refuted if the error grows with the speed. The room rule is left as it is.
2. **The gear forecast judges the run to the next braking point,** on the plan as it now stands and not as a ceiling on the car's acceleration. Predicts: 2nd at 1,480 m, about 0.3 s. Refuted if it then takes a 2nd that only spins the rear (what the rule was built to stop). First replayed on every close corner of both circuits.

### C4: where the time lost on straights starts (2026-12-27, offline)

The seven full-power stretches of Oschersleben, 18 `q2` attempt laps with changes 13 and 14, against the car book. Each stretch's loss is split in three: what follows from the speed it starts with (the car's own measured acceleration, run from the book's start speed and from ours), what the lap did against that acceleration, and how far the car's acceleration is below the book's.

| Stretch | From the starting speed | Own acceleration | Car below book | Starts at (book) |
|---|---|---|---|---|
| 570 to 735 m | +0.11 s | +0.02 | 0.00 | 36.0 (38.3) m/s |
| 2095 to 2475 m | **+0.25 s** | +0.03 | +0.04 | 38.7 (42.5) |
| 3260 to 3605 m | +0.09 s | -0.03 | +0.06 | 30.3 (31.5) |
| Four others | +0.11 s | +0.03 | +0.03 | |
| **All** | **+0.56 s** | +0.05 | +0.13 | |

So the loss on the straights is mostly **inherited from the corner before them**, not made by throttle or gear on the straight: the exit onto 2095 m alone is a quarter of a second. It is credited there, to the corner's exit speed. Limits: the book is a model (its start speed may not be reachable), and only full-power stretches are counted.

## Changes 13 and 14: a hold looked at again, a gear judged to the next braking (2026-12-27, built on the user's goal)

**Change 13 (`--optimum-approach-recheck`).** Candidate 1. A hold that rests on the path error alone is withdrawn when two later passes, at least 1 % slower at the spot, are off the line by the same amount (within 0.1 m smaller, 0.2 m larger); only a larger error counts there again. Holds from a slide, a shortage of room, a grip warning or an off-track stay. Replayed on the five practices: the two chicane cells are given back on lap 4 or 5 in both Imola ones, nothing at Oschersleben.

**Change 14 (`--optimum-gear-to-brake 0.08`).** Candidate 2. The lower gear is judged by the time to the next braking point, on the plan as it now stands, limited by the corner's lateral limit and the grip it leaves. Checked against every logged lap first: at equal corner speed 2nd measured 0.27, 0.42 and 0.24 s better at Imola's 460, 1,455 and 2,605 m and no different at Oschersleben's 2,735 m; the old forecast said 0.00 to 0.02, the new one 0.00 to 0.04, 0.12 to 0.25, 0.11 to 0.22 and 0.00 to 0.04. It misses 460 m. Its near-zero values scatter by about 0.07, hence the 0.08: a threshold chosen on these logs, so Oschersleben in the game is the transfer test.

**Event 1 on Imola (2026-12-27, first form: braking from a 1 m/s dip, threshold 0.08): clean, prediction failed.** Practice 10 clean laps, best 1:50.10; the chicane cells were given back in practice (region 0.979, stuck at 0.955 before). Attempts: `q2` 1:49.49 and 1:49.53, `m1` 1:49.96 and 1:49.86, against 1:49.45 and 1:49.94. By corner: the chicane gained 0.22 s in `q2` and 2nd at 1,480 m gained 0.35 s in `m1`, but the car now stayed in 3rd at 465, 3,880 and 4,525 m where it had used 2nd, losing about as much. The forecast's run ended at a 1 m/s dip in the plan (after 25 m before a 620 m straight at 4,525 m), and 0.08 refused small real gains.

**Second form, before event 2:** braking is a drop of 6 m/s, and the threshold is the driver's own 0.012 s. Forecasts now: 2nd at 1,455, 2,605, 3,135, 3,870 and 4,525 m on Imola and at 3,215 m on Oschersleben. Predictions unchanged.

**Imola with the second form, events 2 and 3 (2026-12-27): both predictions met.**

| Fresh line, mean best lap (four laps each) | New driver before (events 020947, 030551) | With changes 13 and 14 (events 2 and 3) | Old driver |
|---|---|---|---|
| `q2` | 1:49.45 | **1:48.83** (-0.62 s) | 1:49.01 |
| `m1` | 1:49.94 | **1:49.27** (-0.67 s) | 1:48.91 |

Both practices 10 of 10 laps clean (best 1:49.55 and 1:49.52), all eight attempts clean, the chicane cells given back in practice, 2nd used at 1,480, 2,605, 3,875 and 4,525 m. By corner against the earlier new-driver attempts: about 0.35 s at 1,480 m in `m1`, 0.2 at the chicane in `q2`, 0.1 to 0.2 around 2,500 to 2,750 m; 3rd at 460 m, where the old forecast took 2nd, cost nothing measurable. The newer driver is now faster than the older one with `q2` on this line, still slower with `m1`.

**Oschersleben, three events (2026-12-27): the prediction was met. Change 13 is adopted for Passport; change 14 was, and was withdrawn the same day: the Imola check did not clear it (ledger).**

| Mean best clean lap (six attempts each) | Events 30 to 32 | With changes 13 and 14 |
|---|---|---|
| `q2` | 1:26.45 | **1:25.86** (-0.59 s; 1:25.81 to 1:25.90) |
| `m1` | 1:26.55 | **1:25.95** (-0.60 s; 1:25.90 to 1:25.99) |

All three practices 10 of 10 laps clean (best 1:26.32 to 1:26.34, before 1:26.72 to 1:26.81), all twelve attempts clean. The whole gain is between 500 and 1,750 m, where the car now takes 2nd at 450, 905 and 1,625 m (before: hardly ever). That is change 14; the offline forecast on the saved line had not named those three corners, so the gain there was not predicted corner by corner. Change 13 has nothing to withdraw on this track.

**Passport's protocol from here:** practice adds `--optimum-approach-recheck`; `--optimum-gear-to-brake` is out (Imola check, ledger) unless the user puts it back. Both stay off by default. The mature Imola champion does not use them and has not been driven with them.

**Predictions, written before driving.** Both options in practice and attempts, everything else as events 30 to 32.

| Where | Prediction | Refuted if |
|---|---|---|
| Imola fresh line, 2 events | practice clean; chicane cells given back by lap 6 and climbing past 0.95; 2nd used at 1,455 and 2,605 m; `q2` best laps at least 0.2 s under the 1:49.45 mean of the two new-driver events, `m1` 0.3 s under 1:49.94 | an off-track at the chicane or where 2nd is newly taken, or laps no faster |
| Oschersleben, 3 events | practice and attempts clean as in events 30 to 32; `q2` mean within 0.1 s of 1:26.45 or faster | any off-track the earlier events did not have, or a slower mean |

Adopted for Passport only if both rows hold. If one change can be blamed from the logs, the other is retried alone.

### C3: the common baseline (2026-12-27, two events)

The old driver (`89bd068`) with only the stuck-speed mend (`0126c18`), same fresh Imola line, same protocol: blocks 20261227_170357 and 175919. Both practices 10 of 10 clean (best 1:49.38 and 1:49.45, first flying lap 1:50.92), all eight attempts clean: `q2` 1:48.63, 1:48.58, 1:48.81, 1:48.66 (mean **1:48.67**), `m1` 1:48.75, 1:48.82, 1:49.26, 1:49.25 (mean **1:49.02**).

Against ours with changes 13 and 14 (1:48.83 and 1:49.27): **ours is still 0.16 and 0.25 s slower here.** On this familiar track the old driver, mended, was also safe: eight of eight attempts finished, so the price of the new learning and supervision shows and its benefit does not. Its benefit so far rests on Oschersleben, where the old driver's practices mostly did not finish. Where ours loses: it starts 7 % under the plan (first flying lap about 1:54.6 against 1:50.9) and many corners are still climbing when practice ends, which change 15 aims at.

## B2 and B3 studied, and change 15 (2026-12-27)

**B2, offline (tested on five practices' logs).** A cell pass that kept within 1 m of the line, left over 1 m of road and had no slide was followed by a faster pass with trouble signs (error over 2 m with little room, a slide, under 0.5 m of road) **0 times in 999**; after weaker passes, 13.5 % of 1,432. The faster passes were 1.5 % steps, so this says nothing measured about a larger step, only that the evidence separates safe from unsafe places.

**B3, offline (tested): no transfer.** A corner's ability (90th percentile of its slowest driven speed over the plan's, over clean laps) predicted from the other corners' speed, curvature, tightening and width: mean error 0.019 (ridge) against 0.025 (the mean) on the same track, one corner held out; **0.023 against 0.023 across the two tracks.** Not built. The quantity is also confounded by what the limits of the day allowed to be driven.

**Change 15 (`--optimum-approach-faster 0.03`, built, off by default).** A cell climbs 3 % over what was driven instead of 1.5 % when its last pass showed the B2 evidence, followed what was asked (within 3 %), read no front grip fallen by half the warning's drop, and the cell was never in trouble. The same warnings and holds apply as before; attempts still ask only what practice drove.

**Predictions, written before driving.** Practice adds the option; everything else is the adopted protocol.

| Where | Prediction | Refuted if |
|---|---|---|
| Oschersleben, 3 events (against events with changes 13 and 14: practice best 1:26.32 to 1:26.34, `q2` 1:25.86, `m1` 1:25.95) | practice and attempts clean; practice best at least 0.1 s faster; attempts no slower | any off-track, or a `q2` mean over 1:25.91 |
| Imola fresh line, 2 events, only if the first holds (practice best 1:49.52 and 1:49.55, `q2` 1:48.83, `m1` 1:49.27) | clean; attempts at least as fast | any off-track, or a `q2` mean over 1:48.93 |

Adopted only if clean everywhere and at least 0.1 s faster in practice or attempts on one track. A grip warning that fires is not an off-track, but more of them with no gain would count against it.

**Result (2026-12-27): refuted in the first Oschersleben practice, and not adopted.** An off-track on lap 3 at the 1,380 m bend. Replay of that practice's log with and without the option (tested): on the way into the bend (1,225 to 1,350 m) lap 3 asked 0.987 of the plan in three cells, against 0.958 without it; the three events with changes 13 and 14 did not leave the road there. **Why the offline screen missed it:** B2 looked at the next pass of the *same* 25 m. A cell can have room to spare and still be the approach to a place that has none; the larger step raises the speed brought there. Evidence for a bigger step would have to come from the whole run down to the next braking, and on lap 2 the bend's own cells still looked clean. No second form was tried: tuning it on this one bend would be a fix for a corner. The event finished: practice 9 of 10 laps clean, all four attempts clean but slower, `q2` 1:26.41 and 1:26.40, `m1` 1:26.65 and 1:26.56, about 0.55 s behind the events without it, because the off-track leaves the bend held low for the rest of the event.

## Contradiction and synthesis (the user's guidance, 2026-12-26)

**Taken up.** A new circuit is a test of the driver's understanding: what fails there is a counterexample, and the work is to learn the principle behind it, not to patch the place. The counterexamples and what they should predict elsewhere are kept in `docs/driving-counterexamples.md`. A change is challenged in a different situation before it counts as general; on one circuit it stays a hypothesis, which is where changes 8 and 9 stand. Held stages and Brno are unchanged.

**The five speeds, as the code has them now.**

| Speed | Where it is | What it is not |
|---|---|---|
| Proposed by the learners | plan x section and corner factors (`lon.raw`) | driven; it may stand above everything below |
| Achieved | car speed / first plan, by 25 m cell (`achieved`) | a limit of the car |
| Certified | min(asked, achieved x 1.03), by cell (`proven`) | demonstrated: up to 3 % of it was never driven |
| Allowed (the ceiling) | certified x 1.015, lowered by trouble | demonstrated: attempts may ask about 4.5 % over what the car did in a cell |
| Asked | the lower of proposed and allowed, then any scale | what the car then does |

**What this says about change 10.** R1 was needed because a proposal grew unseen while something held the car (wind-up). Since change 7 the asked speed is bounded cell by cell, so such a proposal cannot be driven at once where a ceiling stands; it still can at points with no ceiling (under 8 m/s2 of cornering). Change 10's screen goes on, as agreed. **Added before its result was seen:** before any reliability event, check in event 28's practice how far the section factors ran ahead of the certified ratios, and whether an uncapped point was asked faster than driven before. If the proposals ran far ahead, the next form is not the old hold but a bound: a proposal may rise, never more than one step above what its section has certified (tracking anti-windup). Not built.

**What the fixed numbers stand for** (kept unless a counterexample says otherwise):

| Number | Meaning | Transfers? |
|---|---|---|
| 25 m cell | sampling length: 0.4 s at 65 m/s, 1.1 s at 23 m/s | likely; only needs a few samples |
| 100 m reach back from trouble | where the speed could still be decided; braking 70 to 40 m/s takes about 127 m, 45 to 25 m/s about 54 m | doubtful across speeds: the braking distance would be the general form |
| 250 m section | none; arbitrary | no: it joins unrelated corners |
| 0.5 m room left, 0.4 m less than before | lateral margin of the car's scale | partly: time to the edge at the present drift would be the general form |
| +1.5 % a pass, +2 % a learner step, 3 % certificate slack | learning gain; 1.5 % of speed is about 3 % of sideways acceleration at any speed | the relative form does; the sizes are choices |

**Evidence of transfer, so far.**

| Driver | Imola (MC12) | Oschersleben practices | Best attempt there | Changes made for it (failed ones included) |
|---|---|---|---|---|
| Up to event 21 (changes 1 to 7) | the reference | 4 of 15, then 3 of 4, with offs | 1:26.66 | - |
| With changes 7 and 8, downshift fix (22 to 24) | not exercised (rules off) | 3 of 3, no offs | 1:27.17 | 9 |
| With change 9 and unwind (25 to 27) | unwind only: no measurable change | 3 of 3, no offs | 1:26.54 | 11 |
| With changes 10 to 12 (30 to 32) | not exercised (rules off) | 3 of 3, no offs | 1:26.36 | 14 |

**Proposed next, after change 10 (not run yet):** the stronger comparison. A fresh, automatically made line and speed plan for Imola, none of its own preparation, then the same practice as at Oschersleben, with the frozen Imola driver and with today's. It exercises the approach limit and the new rules where the Imola regression cannot, and it says how much of each gain is the driver and how much the preparation. About two hours of driving; the Imola driver itself is not touched. It is not an unseen-track test.

Not read for this: the six works linked with the guidance.

## The high-speed envelope, from logs (user's review items 4 and 5; 2026-12-26, offline)

Data: 14 long sessions at Imola (2026-12-24 and 25) and 14 at Oschersleben (today). Measured by the game's own channels; "sliding" means an axle's grip reading under 0.6.

**Downforce: the book holds.** Total wheel load with little cornering matches weight plus the book's downforce within about 4 % from 40 to 60 m/s on both tracks (65 to 70 m/s: 6 % short at Oschersleben, 3 % at Imola).

**Load transfer: the book is wrong, but it hardly matters.** The front axle takes 53 to 55 % of the sideways load transfer on both tracks at every speed, the total 6 to 10 % over the book's; the book assumes 43 % front. With the measured values the book's own limit moves by under 1 %, its tyres losing little friction with load. Not changed.

**Cornering by speed (longitudinal under 3 m/s2):**

| m/s | Book sideways limit, m/s2 | Imola: 99th percentile, share sliding in the top tenth | Oschersleben: the same |
|---|---|---|---|
| 30-35 | 18.9 | 18.8, 28 % | 17.4, 3 % |
| 35-40 | 19.9 | 20.1, 32 % | 19.4, 18 % |
| 40-45 | 21.1 | 19.0, 2 % | 20.5, 2 % |
| 45-50 | 22.5 | 20.5, 6 % | 19.3, 7 % |
| 50-55 | 23.9 | not driven | 19.3, 0 % |

Up to 40 m/s the car has slid at about the book's figure. **Above 40 m/s the limit is unobserved, neither confirmed nor refuted:** hardly any sliding, so the largest value seen is only the largest asked.

**The 1380 m bend is not short of grip on the evidence.** Sideways acceleration from the logged channel agrees with that of the path driven (within 0.6 m/s2); wheel loads are normal (no crest or camber); the front grip reading is 0.73 to 0.87, not sliding. What happens (57 clean laps, medians): from 1300 to 1330 m, braking lightly, the car turns 12 to 16 % less than the line, having turned in a little inside it (up to 0.7 m, events 21 and earlier); from 1350 m it turns more than the line and still drifts out as the curve tightens, where the road leaves 1.5 to 2.2 m. The driven curvature trails the planned one by at most 0.08 s at the other turn-ins, so no general steering delay. **So the shortfall is in following the path through this long, tightening bend, not in the vehicle model.**

**What follows.** No change to the car book. Two candidates, neither built: the path follower's correction through a fast tightening bend (general; would need a replay or a paired screen, and an Imola check), and, to learn the high-speed limit, progressive practice probes where the room is wide. The proposal to start the limit by regime has nothing to stand on yet above 40 m/s.

**Result (2026-12-26): passed.** All three practices completed ten laps with no off-track anywhere, and all twelve attempts were clean.

| Event | Practice, 10 laps: best | q2 attempts, best | m1 attempts, best | Off-tracks |
|---|---|---|---|---|
| 22 | 1:27.51 | 1:27.18, 1:27.17 | 1:27.36, 1:27.38 | 0 |
| 23 | 1:27.83 | 1:27.29, 1:27.27 | 1:27.53, 1:27.54 | 0 |
| 24 | 1:27.81 | 1:27.55, 1:27.55 | 1:27.77, 1:27.72 | 0 |

The prediction held: the bend was flagged first on lap 4 in all three, its room recovering each time (0.4 m, then 0.7; 0.3 m on lap 7, then 0.9). One miss in its favour: event 22's q2 attempt (1:27.17) was 0.03 s under the predicted range. **What it does not show:** the margin numbers were chosen at this same bend, so this is no proof for another circuit; and the pace is still short of the 1:25.2 mark.

**Unwind option (2026-12-26):** about 0.1 s a lap at Oschersleben over six screens, nothing measurable at Imola (-0.016 s, error 0.057): adopted for Passport attempts.

### Stage 3: the line

**Opened by the user on 2026-12-27** ("Yes, start stage 3 after the Imola check"). Stages 4 to 6 stay on hold. It starts once the Imola check of changes 1 to 14 is settled.

Imola's line came from a model optimum used only where driving measured a gain (plan 12, section 39). The same procedure, written as a tool without Imola distances, is run here once. If all attempts of the last event are already under the pole, stage 4 comes first, and stage 3 only if its proof fails.

**The procedure as a tool (2026-12-27).** `gtr2-line-build.py` builds a line from the track's current path and one practice log (the car's measured envelope, 0.5 m margin, as at Imola). Its new `--new` mode cuts the lap into one section for each corner of the speed plan, times each on laps of both lines, and takes a section from the new line only if it is at least 0.02 s faster and every new-line session is faster there on its own (`gtr2_driving/optimum/linepick.py`). No distance of any track is typed in. Its label under rule 2 is *input*.

**Predictions, written before the screen.** The candidate (`line_candidate.npz`, from practice 20261227_160605, laps 5 to 9) moves up to 6 m from the current line (between 725 and 1,240 m); the point mass says 1.9 s a lap, which is not believed (Imola's screens gave a small part of such figures). Screen: one practice on the current line, then `optimum-q2` attempts in the order current, candidate, candidate, current. Expected: the whole candidate between 0.5 s faster and 0.3 s slower; 2 to 5 of the 10 sections taken, worth 0.1 to 0.4 s together; an off-track on the candidate is likely enough (0.5 m margin at fast corners), most likely between 725 and 1,240 m.

**Screen, first part (2026-12-27 night).** Practice on the current line 10 of 10 clean; current-line attempts 1:26.55 and 1:26.59. The two candidate attempts never drove: the driver refuses corner factors learned on another line, as it should. So each line gets its own practice: a second event practises on the candidate (`gtr2-block.py start --path`) with two attempts. The predictions above are unchanged.

**Proof, fixed before the screen's second part.** A second event with practice on the kept line and two attempts, set against the current line's event of the same night. The kept line is adopted only if its mean best lap is at least 0.1 s faster than the current line's mean, every kept-line attempt is clean and its practice has no track limit.

**Result (2026-12-28, 00:45): proved and adopted.** The kept line (the new line in 5 of 10 sections) in its own event: practice 10 of 10 clean, both attempts clean on all eight laps, best 1:25.42 and 1:25.45, mean 1:25.44 against the current line's 1:26.57: **1.13 s faster**. It is Oschersleben's line from here (`tracks.json`: `"line": "line_kept.npz"`). No distance of the track was typed in anywhere. Stage 3 has run once, as the plan says; stages 4 to 6 stay on hold.

**Where the plan stands (2026-12-28).** Complete: the four papers (one by its abstract only), both candidate fixes (change 13 adopted, change 14 withdrawn), items A1 to C4 of the review, and stage 3. **A second round of the line step is not run:** the plan runs it once, and a second would be a change of strategy, which is the user's to decide. **Blocked:** stages 4 to 6 are on hold by the user (2026-12-25); stage 4 would also not pass today, as it asks for the pole (1:23.543) in five of six attempts and the best is 1:25.42.

### Stage 4: prove it at Oschersleben

- Driver frozen again. Three new practices, two attempts each. **Pass: the pole beaten in at least five of six attempts.** After a failed proof, one more is run only with a new change behind it.
- **Race:** `optimum-m1-race` drives a full 50 L stint (about 18 laps) twice. Pass (proposed): no track limit, and after lap 1 no lap more than 1 s slower than the stint's median. This also answers the open question of how it lasts on worn tyres. A lap-time target for the race is set after the qualifying result (the real MC12s' fastest race laps there: 1:25.683 and 1:25.856).

### Stage 5: the closed track

One event at the second track, with the driver as stage 4 left it and stage 0's tools. The shakedown may change only *input* and *disguise*; there is no second try. **Its result, against the prediction, is the measure of the plan.** Same marks: "Arrives" and "Learns".
*Why Brno:* the opposite of Oschersleben (5.4 km, 73 m of height, 16 m wide, mostly medium and fast corners), its track file has a record to aim at (1:56.654; at Imola and Oschersleben that record is the 2004 pole), and 10 practice laps fit in 50 L (about 41 L). Spa would be the harder test, but its 7 km need about 52 L for 10 laps.

### Stage 6: a new car (outline only; its own plan when stage 5 is done)

1. Saleen S7-R on Pirelli at Imola: same tyres, mass and centre of gravity height as the MC12 in the game's files, similar downforce. The easy step: are the car numbers really read from files and measured live?
2. Ferrari 550 (BMS) at Imola: other tyres (Michelin), 70 kg lighter, much less downforce from the floor. It set the real pole, so the comparison is exact.
3. A new car on a new track, driver frozen.

A tool that measures a car's steering, brakes and drive in a few laps is needed first; it is the main work of this stage.

## The achievable trajectory (the user's guidance, 2026-12-28; offline)

Baseline kept unchanged: `line_kept.npz` at commit dbdc362, best attempt 1:25.42. Nothing below was driven.

### Change 14: withdrawn under rule 4, not shown to be harmful

- **In event C it did nothing different.** Old against change 14, the asked speeds differ by 0.007 m/s and speed, pedals, gear and shift places on the timed laps no more than between two runs of the same settings (gear differs on 2.0 % of samples both ways, for the pair without a slow lap). The gear taken at every corner of those laps was the same; on lap 1 both old attempts stayed in 3rd at 2,620 m where both change-14 attempts (and both cold-scaling ones) took 2nd.
- **The variation alone is as large as the limit.** Attempts with identical settings in one event (our A/A runs): pooled standard deviation of the best lap 0.083 s at Imola (48 degrees of freedom), 0.058 s at Oschersleben (40). Two attempts against two then has a standard error of 0.083 s; the 90 % interval of event C's +0.09 s is about -0.05 to +0.23 s. Neither "worse" nor "no more than 0.08 s worse" is established (Lakens' undetermined case).
- **What it would take:** about 14 attempts for each version at Imola (90 % one-sided, 80 % power, limit 0.08), about 7 at Oschersleben. The limit is not changed here.
- **It would act on the new line:** there the present rule finds the lower gear worth under its 0.008 s threshold at five places, which change 14 may judge otherwise. What that is worth is unknown; the 0.6 s measured on the old line is not carried over.

### The accepted line: one real defect, and no case for a new speed plan

- **Curvature and distances are wrong where the line was moved.** The line tool kept the old line's distances. Stored curvature against the same measure on the ground, in bends: median 3 %, 95th percentile 11 %, at most **17 % too gentle** (885 m); the old line 0.5 %, 2 %, 5 %. The speed planner reads this curvature; the steering takes the mean point spacing, which is off by 14 % locally. Imola's `optimum-l66` line carries the same construction (95th percentile 9 % against 6 % for its base). `gtr2-line-build.py --respace` now mends it; the accepted line is not rebuilt, as that changes what the car is asked and needs driving.
- **The speed plan:** a fresh point-mass solve on the exact geometry is 0.2 s or 1.4 s a lap faster than the exported plan, depending on which log the envelope comes from, and the old line shows the same gap. The envelope's own uncertainty is larger than anything the export loses. The clip of the speed ratio bound on 6 % of the lap (worth perhaps 0.05 s); more solver passes change nothing; recomputed room is at least 0.42 m (stored values within 0.12 m).

### Where the remaining time is (six clean attempt laps)

Against the car book at full grip on the accepted line (a bound the real cars did not reach by 1.0 s, so read as shares): 3.4 s, of which 2.2 where the book accelerates, mostly inherited from the speed the straight starts with.

| Section | Lost | What the logs show |
|---|---|---|
| 330 to 715 m | 0.65 s | corner 2 m/s under the book |
| 1,425 to 1,800 m | 0.57 s | corner 1.6 m/s under |
| 1,800 to 2,415 m | 0.57 s | corner 2 m/s under, then the long straight |
| 1,220 to 1,425 m | 0.41 s | **driven 42.5 m/s where the plan says 49**: the old 1,380 m bend, still held; path error 2.0 m (95th percentile) |
| 2,885 to 3,060 m | 0.34 s | driven as planned, the plan itself 4 m/s under the book |
| 3,060 to 85 m | 0.38 s | corner 2 m/s under |

The driver does not brake early: at the five clear braking points it starts 5 to 25 m after the book.

### Can the driver follow it? (screens, not rules)

- A linear model of the distance off the line (sideways demand, how fast it changes, braking or drive in the bend; here, 20 and 40 m back), fitted on the current and accepted lines, was applied to the first candidate, which it had not seen (correlation 0.59). Its **smallest predicted room is at 1,901 m, the one place the candidate left the road** (1,935 m). One case only.
- Moving the accepted line 0.75 m round one corner changes the model lap by 0.02 to 0.07 s. Most at 2,965, 2,625, 2,715 and 2,000 m, least at 440, 885 and 1,390 m. Each corner still has a side that gains in the model.
- **A second round candidate** (built from the accepted line's own practice, respaced) moves 0.6 m at the median and 2.4 m at most; point mass 1.3 s (the first round's point mass said 1.9 and gave about 1.2). The tracking model finds no room to spare at 2,610 and 1,285 m. Not driven.

### Taken from the other points

- **Downstream consequences (change 15):** a faster step is judged over everything it feeds up to the next braking that can still absorb it. Subosits and Gerdes keep a speed profile computed backwards, the fastest from which the rest can still be driven, and put a price on the speed at the end of the horizon; both fit our planner without a new controller. Not built.
- **Cross-corner learning (B3):** the target was a speed that the learner's own holds had shaped. The next try predicts things the car shows directly (yaw response, path error, acceleration, braking), with speeds below the limit read as lower bounds. Not built.
- **A corridor of lines** rather than one: the compliance probe above is the first step.

### Sources for this section

| Source | Read | Taken |
|---|---|---|
| Lakens 2017, equivalence tests | most of the full text | three outcomes, not two; sample size from the margin |
| Kapania, Subosits, Gerdes, two-step trajectories | most of the text | path and speed solved in turn, repeated while the gain exceeds 0.1 s; four or five rounds |
| Nam et al. 2026, track-centric iterative learning | about half | drive, update the vehicle model, re-optimise the line; low-dimensional changes to the path |
| Xue et al., error-dynamics regression | about three quarters | learn the model's error, not the outcome |
| Subosits and Gerdes, replanning | full text extracted, method passages read | backward-safe speed profile, price on end speed |
| Aggarwal and Gerdes, lateral compliance | search summary only (publisher error) | the idea of a tube of near-equal lines |
| Heilmeier et al., minimum curvature | not read (the fetch was refused by this session's permission check) | nothing |

### For the user to authorize (in this order)

1. **Drive the respaced accepted line** (one event): the mend changes what the planner is asked.
2. **Screen the second-round line** (one event, then its proof if it gains).
3. **Settle change 14** on the accepted line: two events, practice without and with it, the attempt order reversed between them. At Imola the 0.08 s limit needs about 28 attempts, or a rule that equal commands count as equal drivers; the second is a change of rule 4 and is the user's to make.

### The three live tests (the user: "Run all three", 2026-12-28): predictions and rules, written before driving

1. **The mended accepted line** (`line_kept_even.npz`): one event, two attempts. Expected: all clean, lap between 0.1 s faster and 0.3 s slower, with earlier braking or less throttle near 885 m. **It replaces the accepted line** if practice has no track limit, both attempts are clean and their mean best is at most 1:25.52 (0.08 s over the accepted line's 1:25.44).
2. **A second round of the line step** from the practice of test 1, same procedure (0.5 m margin, sections picked by measurement, a section with an off-track rejected). Screen: practice on the candidate, two attempts. Proof: the kept line's own event, two attempts. Expected: 0.1 to 0.6 s gained on the kept sections; an off-track on the raw candidate is likely (the tracking model finds least room near 2,610 and 1,285 m on the offline candidate). **Adopted** if the mean best is at least 0.1 s under the line of test 1, every attempt clean and practice without a track limit.
3. **Change 14 on the accepted line:** two events, practice without it (attempts old, new, new, old) and with it (attempts new, old, old, new). Expected: it takes 2nd at some of the five places and gains 0 to 0.4 s. It **gains** if the mean best over both events is at least 0.1 s faster with it, with every attempt clean. Only then is the Imola check of rule 4 run again, with more attempts, because two against two cannot resolve 0.08 s there.

**Test 1, the mended line: failed, the accepted line stays.** Practice 10 of 10 clean, both attempts clean, best 1:25.70 and 1:25.72: **0.27 s slower** (within the predicted -0.1 to +0.3). All of it is at the 440 m corner (+0.35 s, the rest within 0.06): with its true curvature the plan asks 24.6 m/s where it asked 26.6, the car drives exactly that, and ten laps of learning did not win it back. So the understated curvature had raised a speed the car can in fact carry. The geometry is right and the plan there is too careful; mending one without the other loses time.

**Test 2 candidate** (`line_round2.npz`, built from test 1's practice on the accepted line): moves 0.6 m at the median, 2.4 m at most; point mass 1.3 s. The tracking model finds least room at 1,890 m (-0.14 m), 1,285 m (-0.11 m) and 2,950 m (-0.06 m): off-tracks are predicted there first.

**Test 2, first screen: the raw candidate left the road on the practice's second lap** (event 015117): at 850 to 950 m it runs up to 2.3 m tighter to the inside than the accepted line (0.6 m of room at 900 m), the car ran up to 0.7 m past that room, a front wheel came off the load and it spun on the throttle; it stuck against the barrier and the run ended itself. The tracking model did **not** predict this place. By the procedure's rule the section 715 to 1,220 m is rejected: `line_round2b.npz` is the accepted line there and the candidate elsewhere, and is screened again.

**Test 2, second screen** (`line_round2b.npz`, event 015911): practice 10 of 10 clean; each attempt clean for three laps (best 1:25.69 and 1:25.47, against 1:25.42 and 1:25.45 on the accepted line) and off on the fourth at the 2,725 m corner. Against the accepted line's two attempts, section by section, four sections measured faster and are kept in `line_round2c.npz` (85 to 330, 1,450 to 1,830, 2,915 to 3,090, 3,090 to 85 m: -0.24 s together); 2,695 to 2,915 m is rejected (left the road).

**Proof rule, stated before driving:** since test 1 failed, the line to beat is the accepted one (mean best 1:25.44, the stricter reading of "the line of test 1"): adopted only with a mean best of 1:25.34 or better, every attempt clean and practice without a track limit.

**Test 2 result: adopted** (event 023336). Practice 10 of 10 clean; all 8 attempt laps clean; best 1:25.09 and 1:25.16, mean **1:25.13, 0.31 s under the accepted line** (the rule asked 0.10). By section it gains from 1,425 to 2,665 m and 2,885 to 3,060 m. Prediction was 0.1 to 0.6 s on the kept sections; the two off-track places (850 to 950 m, 2,725 m) were not the ones the tracking model named, so it is not fit to screen lines yet. `tracks.json` now uses `line_kept2.npz`; `line_kept.npz` stays for rollback. New best attempt lap **1:25.09**: 1.36 s from the MC12's real qualifying lap, 1.55 s from pole.

**Test 3 result: change 14 gains on the accepted line** (events 030841 and 035948; every lap and both practices clean). Without it 1:25.03, 1:25.03 and 1:25.18, 1:25.22; with it 1:24.89, 1:24.81 and 1:24.90, 1:24.86: **-0.18 s with practice without it, -0.32 s with practice with it, -0.25 s overall** (predicted 0 to 0.4). It takes 2nd instead of 3rd from 335 to 580 m and 800 to 1,010 m. Best lap with it **1:24.81**; without it 1:25.03.

**The Imola check, stated before driving.** Event C's two arms (frozen `q2`, and `q2` with change 14 alone), one practice per event with cold scaling, attempts in the order old, gear, gear, old, gear, old, old, gear, old, gear, gear, old. Rule 4 is not changed: the mean best lap with change 14 may be at most 0.08 s slower, every one of its attempts clean and under 1:45.593. What changes is the number of attempts: 6 a version, then up to 14. It stops at 6 only if the 98 % interval of the difference lies wholly on one side of +0.08 (standard deviation taken as no less than the A/A 0.083 s), or a change-14 attempt fails to be clean. At 14 the rule is applied to the mean, and the interval is reported with it, so that "passed" and "shown to be within 0.08 s" are not confused.

**Imola check, first stage** (event 045159, 12 attempts): measured attempts 4 a version, difference -0.03 s (98 % interval -0.50 to +0.44; +0.14 without the current driver's attempt that left the road on a flying lap): unsettled, so the second stage of 8 a version is driven. Five attempts left the road: both of change 14's (gear-3, gear-8) and two of the current driver's (old-4, old-9) on the cold laps only, and one of the current driver's (old-7) on a flying lap. The cold-lap cause is in neither version: on the out-lap the first corner's braking starts at 224 to 245 (the track's x) in some runs against 260 in most, about 2 m/s fast on 43 C tyres. By the user's standing rule (an out-lap off-track does not disqualify a change), and as the earlier check treated a warm-up lap, these do not fail change 14; this corrects the wording above, "every one of its attempts clean", for the two cold laps.

**Imola check result** (events 045159 and 063430, 14 attempts a version, 2026-12-28 morning). Measured attempts 11 of the current driver and 12 of change 14.

- **By the rule as stated before driving: mean best lap +0.05 s (limit 0.08), so it passes**, 90 % interval -0.07 to +0.18: within the limit, not shown to be within it. Every measured change-14 attempt was clean on its timed laps and under 1:45.593.
- **It is thin.** One current-driver attempt left the road on a timed lap and its remaining best (1:45.63) holds the old mean up; counting only attempts clean on every timed lap, change 14 is +0.12 s. The median difference of whole laps is +0.07 s.
- **No mechanism for a difference:** the two differ in one setting and a random seed, and on timed laps took the same gear at every place (at the one extra decision logged, both took 2nd on every lap). So the spread is run-to-run variation.
- **One wording was changed after seeing data.** "Every one of its attempts clean" was written before driving; two change-14 attempts (and three of the current driver's) ended on their cold laps. By the user's standing rule an out-lap off-track does not disqualify, and the earlier check counted a warm-up lap the same way. **Read strictly as written that morning, change 14 fails.** Which reading holds is the user's to say; until then change 14 stays out of the protocol.
- **Cold laps, a fault of neither version:** 6 of 28 attempts ended on the out-lap or warm-up lap. In some runs the first corner's braking starts late on the out-lap (at 224 to 245 along the track's x, against 260), about 2 m/s fast on 43 C tyres. Yesterday's event C had none.

**Where the plan stands (2026-12-28, morning).** The three tests are done. Oschersleben's line is the second-round line (`line_kept2.npz`); the protocol's best attempt on it is **1:25.03** (1:24.81 with change 14), against #33's real qualifying 1:23.728 and pole 1:23.543. Stages 4 to 6 stay on hold.

**Change 14 is back in, on the user's word (2026-12-28: "add change 14"), in attempts only.** That is the form tested on the accepted line and at Imola that morning; on 27 December it had also been in practice, and with it in practice the Oschersleben attempts were no different (1:24.88 against 1:24.85). The settings from here, so that they stand somewhere other than a session's scripts (`q2` through `gtr2-block.py`, base `passport_m1.txt`):

```
practice:  --optimum-cold-scale --optimum-learn-off-cap 0.03 --optimum-approach 0.93 0.015 --optimum-approach-room 0.5 0.4
           --optimum-learn-err-outside --optimum-holdback-release --optimum-approach-grip 0.15 --optimum-approach-grip-under 0.65 --optimum-approach-recheck
attempts:  --optimum-gear-stay-drive --optimum-gear-corner-predict 0.008 --optimum-brake-keep-lat 0.7 --optimum-brake-keep-turn 20
           --optimum-finish 0.10 --optimum-corner-gain 0.01 --optimum-corner-gain-to 1.025 --optimum-cold-scale --optimum-cold-factors
           --optimum-gear-flat 1.5 --optimum-unwind-ahead 1.0 --optimum-learn-err-outside --optimum-approach-driven
           --optimum-gear-to-brake 0.012 --optimum-approach-driven-over 0.007 --optimum-early-throttle 0.75
           --optimum-line-shift scripts/gtr2_ui/runs/optimum/oschersleben/shifts_round3_20270101.json     (Oschersleben only)
           --optimum-gear-lat 18                       (2026-12-31, both tracks)
```

`--optimum-approach-driven-over 0.007` was added on the evening of 2026-12-28 (0.11 s faster over two events, all clean; ledger). Best attempt with it:
**1:24.61**, 0.88 s from #33's qualifying lap and 1.07 s from pole (before it: 1:24.81, event 030841). The mature Imola champion (`optimum-q2`) is unchanged and does not use it.

`--optimum-speed-margin 0.015` was adopted on 2027-01-01 and **withdrawn the same morning**: 0.21 s faster on the best lap at Oschersleben (3.2
standard errors, laps 1:23.683 and 1:23.699), but at Imola 0.20 s slower and off the road in all four attempts (rule 4; ledger).

`--optimum-early-throttle 0.75` was added on 2026-12-30 (attempts): every corner starts with all the spare exit throttle early, and a corner
where the easing takes it back returns to the usual level for the attempt. 0.20 and 0.30 s faster at Oschersleben in two events, all clean; at
Imola 0.08 s slower on the best lap and 0.5 s on the first fast lap (passes rule 4 by 0.004 s; not used by the Imola drivers). Best Oschersleben
lap with it **1:24.39**.

`--optimum-line-shift` was added on 2026-12-30 (attempts, Oschersleben): the three-level line probe's nine moves of 0.4 m, speeds unchanged:
entry and apex to the inside at about 905, 1,410 and 1,625 m, the exit at 1,410 m to the outside, the exit at 2,030 m and the apex at 3,000 m
to the inside. 0.11 s faster over two events (4.3 standard errors), 72 laps clean. Best Oschersleben lap with it **1:24.07**.

A second probe from those moves (later on 2026-12-30) added seven of 0.4 m, all to the inside: the exit at about 445 m, entry and apex at 905 m,
the entry at 1,410 m, entry and apex at 1,625 m and the apex at 3,000 m (the last six then 0.8 m from the line). 0.075 s faster again over two
events (3.5 standard errors), 128 laps clean. That set (`shifts_round2_20261230.json`) is the one in force. The files are per machine (under
`runs/`); to make them again, run `gtr2-line-trial.py --three 0.4 --min-t 2.5 --shifts` on seven probe sessions, then for the second round the
same with `--robust --on` on seven sessions driven with the first set, or write these moves.

`--optimum-approach-grip-under 0.65` was added on 2026-12-29 (practice): a falling front grip reading counts only where it also ends under 0.65, which halves the cells held (5 and 6 against 12). Two events, 0.20 s faster than the five before them (5 SE), all clean. Best attempt **1:24.47** (1:24.50 in the two test events, 1:24.47 in the next), 0.74 s from #33's qualifying lap and 0.93 s from pole. One track; the level was chosen from its own readings. On the automatic Imola line the same setting gave no gain (mean best 1:49.07 and 1:48.97 against a control's 1:48.91, all clean), so it is not used there.

## What the driver misjudged (the user's guidance "exploiting the vehicle's capabilities", 2026-12-28)

**The 440 m contradiction was the practice learner, not the curvature.** The planner's cornering speeds come from the line file's measured speeds (`v_lam` x 1.06), not from its curvature, and both lines started the corner at the same ratio. On the mended line the car left the corner 0.43 to 0.44 m from the **inside** edge; the room rule (`--optimum-approach-room 0.5 0.4`) took that for a shortage, lowered the 425 to 525 m cells to their floor and held them, by about 1 cm of margin. Driving slower did not change the room (0.14 m on the later laps). A replay of the rule on the practice's own log reproduces the live ceilings with the threshold set 2 cm lower (0.38 for 0.40), and none with the threshold as set (the replay's own reading of the room differs by that much).

**The held bends are a steering fault.** At 1,375 to 1,450 m (and, less, near 3,000 m) the car runs wide and the running-wide easing cuts all throttle; the learner has held the 1,380 m bend at its floor on every practice. There the feedforward asks about twice the lock the car needs (`--optimum-ff 1.9` on wheelbase x curvature), the front tyres are at or past their peak, and the feedback does not correct: the tracker compares the **body's** heading with the path, and at 47 m/s the MC12 moves about 3 to 4 degrees outward of where it points. The sideslip fits path curvature x (1.0 - 0.004 x speed squared), at Oschersleben and Imola alike (R2 0.84, 0.015 rad left over). Three things stood in for the missing term: the large feedforward, the heading read half a sample ahead (`--optimum-track-smooth`, added against "wide" running), and the learner's caution.

**An offline check that agrees with the game.** The closed-loop harness with the fitted single-track car (`yaw="horizon"`) reproduces the game's line error: correlation 0.83 by 100 m at Oschersleben, 0.94 at Imola. It also shows what history showed (less feedforward alone runs wider and slower). Compared lap-wide against the accepted line it flags both places where second-round candidates left the road (about 880 m and 2,725 m), one place where nothing happened (300 m), and nothing on the clean kept line. Retrospective: a screen for the next line round, not yet a tested predictor. Wheel unloading alone does **not** separate the 880 m spin from clean passes (a front wheel reads 0 N there on clean laps too).

**Where the time is now** (12 attempt laps with change 14 on `line_kept2`): 3.3 s to the car book on grip 1.0 (a bound, read as shares). The plan asks less than the book mainly at 1,220 to 1,425 m (0.35 s) and 2,880 to 3,055 m (0.26 s), the two steering-fault bends, and at 85 to 715 m (0.27 s). 2.5 s is lost at full throttle below the asked speed (the car's drive against the book, and slower exits carried down the straights), 0.6 s at part throttle (unwind gate 0.24 s).

**The design had the term.** Plan G section 6.4 asked for "sideslip in the heading term at the limit, as in Kapania and Gerdes"; the built tracker compares the body's heading only. Their paper puts the predicted steady-turn sideslip into the feedforward, because feeding back the measured one loses stability margin; test 4 does the former.

**The cold lap (Imola, the 28 attempts of the change-14 check).** The out lap is driven by the base driver, not by `optimum`. Its braking for the first corner is a pulsed command, and the first real pulse came 16 to 36 m late in 7 of 28 attempts (from x 224 to 248 against x 258 to 263), from the same entry speed and tyre temperature (41 C); the base driver was on the throttle (0.4 to 0.5) where the others braked. 4 of those 7 left the road on the cold laps, against 1 of the other 21. So the trigger is the base driver's timing, with no margin for cold tyres in the braking point (its out-lap speed scale of 0.97 is a corner speed). Not changed: the out-lap routine is the protocol's, and changing it needs the user's word.

### Test 4: the steering change (written before driving)

`--optimum-track-sideslip 1.0 0.004 --optimum-track-no-ahead --optimum-ff 1.6`, in practice and attempts, on `line_kept2`, otherwise the current settings. One event: practice, four attempts. Baseline: the four attempts with change 14 (mean 1:24.87, RMS line error in corners 0.95 m). Offline: line error 36 % less, lap 0.2 s slower (the offline car has no throttle easing, which is where the game loses).

- Line error in corners on attempt laps: 0.80 m RMS or less.
- 1,375 to 1,450 m: no running-wide throttle cut on most practice laps, and the ceiling there above its floor.
- Lap: mean of the four 1:24.5 to 1:24.9. Practice 10 laps; the places to watch for an off-track are 2,700 m and 1,300 to 1,450 m.
- **Adopted** for Passport if all four are clean, their mean is at least 0.1 s faster than 1:24.87 and the line error holds; within 0.1 s either way, a second event decides; slower, or an off-track, rejected. Before it goes into the settings it needs the Imola check (rule 4). `line_kept2` and the current settings stay as they are meanwhile.

**Research portfolio (user briefs of 2026-12-28):** ideas, what was measured offline and the order of next steps are in `docs/research-portfolio.md`.

**Test 4, result (2026-12-28, event `steer1`): rejected.** All four attempts and the practice were clean.

| | Before (4 attempts) | With the change | Predicted |
|---|---|---|---|
| Line error in corners, attempts | 0.94 m rms | 0.65 to 0.66 m | 0.80 m or less |
| Best lap per attempt, mean | 1:24.87 | **1:25.38** | 1:24.5 to 1:24.9 |
| Laps 2 on, mean | 1:24.91 | 1:25.39 | |
| Throttle cut at 1,375 to 1,450 m | every lap | attempts: fading, none from lap 5; practice: returned as the ceilings climbed | gone on most practice laps |

The car follows the line better and laps 0.5 s slower. Where the time went (laps 2 on): about 6 m more driven a lap (3,621 to 3,627 m: the car no longer cuts inside), and lower speeds asked at 1,750 to 2,000 and 2,750 to 3,250 m, where this practice learned less. **Confounded:** `line_kept2` was fitted by driving with the old steering, so the line carries that steering's habits. Shown: the sideslip term and the smaller feedforward follow a line much better. Not shown: that a line refitted with them is as fast. `line_kept2` and the settings stay.


## Time (estimates from the sessions of 2026-12-24)

| Stage | Driving |
|---|---|
| 0 | none |
| 1 | about 1 hour 40 minutes |
| 2 | open; one lever about 15 minutes, one Imola check about 55 (about 1 hour 20 minutes with two practices) |
| 3 | about two hours |
| 4 | about 1 hour 45 minutes for the proof, 1 hour 30 minutes for two race stints, each after its practice |
| 5 | about 45 minutes |

## Risks

| Risk | Sign | Answer |
|---|---|---|
| Tyres colder: the shorter lap gives 7.3 km before the first fast lap instead of 9.8 | slides on flying lap 2, best lap on lap 4 | already covered by the third fast lap; no change to the out lap (the user's decision) |
| The close boundary lines are read wrongly | off-tracks, or time lost beside spare pavement, at 184, 1330 to 1390, 1847 to 1883 m | card 0.4 checks the mesh; larger margin there by the reading, not by hand |
| The direction-change rule takes away braking in four of eleven zones or more | the car brakes early, `optimum-q2` no faster than `optimum-m1` | expected; first candidate for an amended rule, mended by cause (why the car cannot take the braking there), not by a new limit fitted to this track |
| "250 m" sections span two corners more often where corners come close together | one corner slides while its neighbour is slow | compare with corner regions, which the time learner already uses |
| Fitting Oschersleben as Imola was fitted | many small tuned numbers | the labels, the budget of five, the closed track |
| Practice cannot reach the speed in 10 laps | sections still rising on lap 10 | report it; the protocol has one practice of 10 laps (rule 7), so a longer or a second one is the user's call |

## Open points for the user

1. ~~**The word to start.**~~ Given 2026-12-25.
2. **The marks and limits:** within 2 % at the first event, pole in five of six for the proof, the race stint's 1 s, the Imola check's 0.08 s (a coarse test: two attempts of one driver after one practice have differed by 0.2 s), stage 2's budget. Proposed, not agreed.
3. **The second track:** Brno proposed.
4. **Fuel:** 50 L and 15 L stay as agreed here. An attempt at Brno would need 16 L (rule 7): to be agreed before stage 5.

The real MC12s at Oschersleben in 2004 (looked up 2026-12-25, one results site): qualifying 1:23.728 and 1:23.981, fastest race laps 1:25.683 and 1:25.856; car #33 won. Dubai's record in the game file is a copy of Brno's, so it is no target.

**Driver frozen, 2027-01-01, on the user's word** ("proceed with the recommendations"): the settings above stay as the generalized driver; the
third line probe's moves join them only if their running confirmation passes its written rule, and no further line round is run. The speed test
(`--optimum-speed-test`) is an optional longer preparation, **outside the protocol**. Research on a context learner and on the practice learner
runs beside the driver and enters it only on the user's word; records that change no driving are allowed. The unfamiliar-track assessment and
stages 4 to 6 are still not released.

A third line probe (2027-01-01) added eight moves of 0.4 m (`shifts_round3_20270101.json`, which holds the earlier ones too): 0.16 s faster on the
best lap over 16 attempts (5.0 standard errors), 64 laps clean; adopted. Best Oschersleben lap with it **1:24.01**. No further line round is run.
