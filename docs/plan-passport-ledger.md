# Plan Passport: ledger

Record of what was built, changed and driven for `docs/plan-passport.md`. **[T]** = read from a tool's or the game's output, **[I]** = inferred.
Every change to the driver or its inputs carries one of the plan's labels: **input**, **disguise**, **rule** or **local fix** (forbidden).

## 2026-12-25: started

The user said "Execute new plan". Stage 0 (no game) first. The marks and limits stand as the plan proposes them; the user has not changed them.

## Stage 0 (2026-12-25, no game)

| Card | Result |
|---|---|
| 0.1 | Disguises listed below; `scripts/test_tracks.py` fails if a session asked for another track loads an Imola path, plan or place-named setting, or shares Imola's stored map. |
| 0.2 | `--track` on `gtr2-explore.py` and `gtr2-block.py`, table `gtr2_driving/tracks.json`; the report and the driver's fuel check take the track from the run. **[T]** For Imola the explore commands, the block's session arguments and a block report print what they printed before. |
| 0.3 | `track_params.json`: the MC12's entry takes Imola's settings without `--line-opt`, `--line-opt-margin`, `--line-opt-zones` to other tracks; other cars and Imola resolve as before. |
| 0.4 | Line made by `gtr2-optimum-plan.py --book`: from the start line, no point judged off the track, narrowest room for the car's centre 3.2 m before margins at the path 5.9 m; plot looked at. No structure inside the road at Oschersleben. |
| 0.5 | Speed plans at 0.92 and 0.85. **[T]** The driver's aim equals the car book on the path at every corner (both tracks). The plan and path files are tracked (`git add -f`). |
| 0.6 | **[T]** Offline plant, a whole lap inside the corridor at both grips. The turn rule holds in 5 of 11 braking zones at 0.92 (330, 1445, 1845, 1945, 2700 m), two of them only just (20). |
| 0.7 | See "Prediction". The real MC12s there in 2004: qualifying 1:23.728 and 1:23.981, race fastest laps 1:25.683 and 1:25.856 (`knowledge/topics/real-life-reference-times.md`). |

**Gate 0: passed.** **[T]** `test_tracks.py`, `test_block.py`, `test_optimum.py` (184 checks), `test_nav_guards.py`, `test_limits.py`, `test_records.py` pass; Imola's commands are unchanged. The narrow places are read from the track file, and the judge of track limits reads the same lines, so no extra margin was put there; the pavement is 10 m or more at each.

**One setting of the line tool changed from the plan's card 0.4.** The extra margin on the inside of corners first faded out at 126 km/h; the plant then ran 0.24 m past the edge at 1995 m (135 km/h), inside the turn. It now fades out at 162 km/h, because the plant shows the same cutting on Imola's proven line at corners up to 137 km/h. Cost in the car book: the line's lap rose from 1:22.5 to 1:23.0 at grip 1.0.

## Prediction (written 2026-12-25, before the first lap)

- Lap, driven as well as `optimum-q2` drives Imola: the car book says 1:23.0 on the new line at grip 1.0; times 1.018 that is **1:24.5** (the plan had 1:23.9 for a line with less inside margin). The car cuts inside its line, which shortens the lap, so somewhat under 1:24.5 is as likely as not. First event expected between **1:24 and 1:26**, as the plan says; not under the pole (1:23.543).
- Corners expected to fail: the braking into 1445-1625 m and 1945-2040 m (the turn rule holds there, the fastest changes of side load, 31 and 35 m/s3); the narrow places at 184 m (5.2 m between the lines, on the straight) and 1391 m.
- Rules expected to act: the turn rule in 330, 1445 and 1945 m's braking zones; the light-axle and slide rules not more than at Imola (the track is flat).

## Stage 1 (from 2026-12-25)

### 1. Imola baseline without the stored map: passed

Block `20261225_095346` (practice `optimum-m1`, two `optimum-q2` attempts on 15 L). **[T]** Practice: 10 of 10 laps clean, 1:45.8 to 1:48.4. Attempts: best 1:44.747 (`20261225_101527`) and 1:44.818 (`20261225_102341`), both clean and under 1:45.593; mean 1:44.782 (the proof with the map: 1:44.930). Two attempts of one practice: no measurable cost from the missing map.

### 2. Shakedown at Oschersleben: passed on try 2 of 3

`optimum-m1`, aimed grip 0.85, three flying laps.

- **Try 1 (`run_20261225_104248`), cut off by the session tool. [T]** Before moving, the driver computed the track's usable widths for about 10 minutes (first time at a track; then cached), and the session's time limit (890 s) ended it 289 s into the drive. One flying lap before that: 1:29.40, no off-track, no contact. The game was left open with the car rolled into a gravel trap; closed through its menus, game folder restored. No driver change.
- **Try 2 (`run_20261225_105210`), passed. [T]** 1:29.42, 1:27.89, 1:27.93, all clean: no off-track, no contact, no kerb strike. Fuel 2.36 and 2.35 L a lap (four laps on 15 L fit; 2.8 was the limit). Offline plant at 0.85: 1:29.7. The driver's own structure check narrows 52 of 718 waypoints.
- The shakedown left a stored driver map (a plain session keeps it); moved aside to `runs/`, and the event starts empty regardless.
- **To do before stage 5:** the preparation step must compute the driver's usable widths for a new track, so that no session spends its time limit on it (there is no second try at the second track).

### 3. First event: practice stopped at six off-tracks, no attempts (`explore_20261225_110016`, practice `run_20261225_110036`)

| Mark | Result |
|---|---|
| **Arrives** | **missed [T]:** stopped on lap 8 of 10 at the sixth off-track; the block voided, the attempts never ran |
| **Learns** | not measured |
| **Rules carry over** | not measured |

- **Laps [T]:** clean laps 1:27.0 to 1:27.9 (five), the others 1:33.7 to 1:36.3. The prediction (1:24 to 1:26) was for an attempt's best lap and stays untested.
- **Off-tracks [T]:** one on lap 1 near 1380 m (cold tyres, the tracker 4.5 m off the line, fast bend); five from 1930 to 2155 m, at and after the hairpin, one lap ending in the tyre wall.
- **Slides [T]:** braking from about 46 to 34 m/s where the road turns right and then left (near 1970 m), the rear swings out on most passes; the tracker hands back at 10 degrees of sideslip, mid-braking. Off the road when the slide grows into a spin (32 degrees at 33 m/s near 1994 m).
- **What practice learned [T]:** the grip factor's mean fell from 0.93 to 0.87 (each spin takes 4 % off the 140 m before it), not towards 1.0, and too slowly to stop the spins within the off-track limit.
- Both places were predicted before the drive (card 0.6: braking zones at 1445 and 1945 m). Stage 2 starts with safety, not speed.

## Stage 2 (from 2026-12-25)

### The hairpin spins explained [T, `full_20261225_110036.csv` and `_105211.csv`]

- At about 1915 to 1945 m the line has the left wheels on the outside kerb, on a fairly straight approach at 43 to 47 m/s. The car goes light (some or all wheel loads zero from 1935 to 1955 m), is already some 8 degrees sideways before any braking, and then brakes hard while the road turns the other way. The ground rises evenly there: the kerb, not a crest.
- The shakedown (grip 0.85, about 2 m/s slower there) was light at the same place and never slid. The first practice (0.92) had the tail swing on most passes.
- **Line kept off all kerbs: rejected [I, car book].** A trial option of the line tool: 1:28.1 against 1:26.1 at grip 0.92, too dear; not kept.
- **Change tried, label input (speed plan):** the event starts from grip 0.85 (`--grip 0.85`), as the shakedown did (its laps: 1:27.9, no slower than the first practice's 1:27.0 to 1:27.9). No driver rule changes, so no Imola check.

### Event 2, from grip 0.85: stopped at six off-tracks again (block `20261225_112633`, practice `run_20261225_112714`)

**[T]** Four clean laps (1:28.0 to 1:29.4), then off at the same kink (about 1930 m) and on through the hairpin, on laps 5 and 8. Practice had learned its way back to 45 m/s there. The lower start did not help.

**Why [T]:** the line's centre ran right on the boundary line there (half the car beyond it, on the kerb), so 0.8 m of error to the left put all four wheels out; the car strays 0.2 to 1.0 m there on good passes and 1.1 to 1.5 m on the off ones.

**Change, label input (line):** the line tool keeps 1.5 m instead of 1.0 m where the car is faster than 45 m/s (growing from 35 m/s), at every such place, no track positions. A 1.5 m margin everywhere cost 0.9 s in the car book, this 0.5 s (1:26.6 at 0.92). The starting grip stays 0.85 (now the table's value: no off-track on lap 1 at 0.85, one at 0.92). No driver rule changes, so no Imola check.

### Event 3, with the wider fast margin: practice passes, all four attempts fail (block `20261225_114923`)

**[T]** Practice: 10 of 10 laps clean, 1:28.0 to 1:29.8. Attempts (q2, m1, m1, q2): all off or stopped on the first flying lap (two off-tracks, one car stopped after one).

**Why [T]:** the attempts apply the speed increases practice learned on warm tyres (front mean about 76 C by lap 10) to the first lap on 52 C tyres: at 820 m they arrive at 40 to 42 m/s where the cold first practice lap did 35.

**Change 1 of the budget of five, label rule:** the attempt drivers add `--optimum-cold-scale` (learned increases only as far as the rear tyres have warmed, from practice's temperatures; general, built at Imola for the same slide, and in the race driver `optimum-m1-race` since 2026-12-23). Practice gets the option too, where it only records the temperatures. The Imola check follows if the event passes.

### Event 4, with cold-scale: practice stops on lap 9, the car stuck (block `20261225_122643`, practice `run_20261225_122703`)

**[T]** Eight clean laps (1:27.9 to 1:29.8), then off at the second corner (about 870 m), into the barrier, and the recovery could not get it out. The attempts, and so the cold-scale rule, were not tested.

**Why [T]:** practice raised the speed into that corner lap by lap (42 to 46 m/s at 800 m). On lap 9 the inside front wheel locked almost solid under braking while turning, and the car ploughed wide with full lock. Front wheels lock about as often on Imola's practice (7 a lap on the baseline, at 70 % of the fastest wheel's speed), so easing the brake for it is no quick mend: it would reshape Imola's braking.

**Next:** the same event again, unchanged, to test the rule and to see how often practice fails.

### Event 5, the same setup again (block `20261225_124520`, practice `run_20261225_124541`)

**[T]** Practice: 10 laps, one off and recovered (lap 8). Attempts: `optimum-m1` with cold-scale both clean, best 1:28.9 and 1:28.9; `optimum-q2` with cold-scale missed both, off at the second corner on the first flying lap (and lap 2 in the first).

**Why [T]:** cold-scale scales only the time gains (0 to 3 %). The grip practice learned by section (3 to 8 % here) applies in full on cold tyres: the attempts reached 800 m at 45 to 46 m/s, the cold first practice lap at 41. The faster of the two, `q2`, spins.

**Change 2 of five, label rule:** `--optimum-cold-factors` (with cold-scale): the learned section factors, too, apply only as far as the rear tyres have warmed. Imola's race driver does not get the option and is unchanged.

**Input, taken back:** the event starts from grip 0.92 again (the planned value): the hairpin spins it was lowered for were the line, now mended, and from 0.85 practice learned too little to make up the difference (1:28.0 to 1:28.5 throughout; planned speeds up 1 % by lap 10, Imola's 2.7 %). **The marks so far are not met.** The prediction (1:24 to 1:26) assumed learning that raises speeds about 4 %; it does not here.

### Event 6, from grip 0.92 with cold-factors (block `20261225_133249`)

**[T]** Practice stopped at six off-tracks (lap 10), all at the fast bend at 1380 to 1405 m, on every other lap; the four clean laps in between 1:26.9 to 1:27.4. No attempts.

**Why [T]:** planned speed at 1390 m on the laps that went off 47.3 to 49.3 m/s, on the clean laps after them 44.5 to 46.2. The learner cut the section after an off, then gave half back and raised it again on the next clean lap, and off it went.

**Change 3 of five, label rule:** `--optimum-learn-off-cap 0.03`: a section where the car went off is held 3 % below the factor it went off with for the rest of the event, and is not raised as unfinished for the attempts. It holds anywhere: a place that has put the car off is at its limit. With no off-track in practice the driver is unchanged.

### Event 7, with the off cap (block `20261225_135318`)

**[T]** Practice: offs on laps 1 and 2 at 1380 to 1445 m, section 1250 m held at 0.94; laps 3 to 10 clean, 1:26.7 to 1:27.3. All four attempts clean, best laps: `q2` 1:27.26 and 1:27.17, `m1` 1:27.19 and 1:27.14 (each with cold-scale and cold-factors).

| Mark | Result |
|---|---|
| Arrives | **met** |
| Learns (best `q2` lap 1:25.2) | missed: 1:27.17 |
| Rules carry over (`q2` at least as fast as `m1`) | missed by little: mean of best laps 1:27.22 against 1:27.16 |

**[T]** Slower than 1:26, so the prediction (1:24 to 1:26) was wrong. Rule changes used: three of five.

### Where the time goes, and change 4

**[T]** Best attempt lap of event 7 (87.14 s on the game's samples) against the car book at grip 1.0 on the same line (83.0 s), by 200 m: 400 to 600 m +0.84 s, 1600 to 1800 +0.42, 3000 to 3200 +0.38, then six stretches of 0.3 to 0.35. (Loss against the driver's own plan is no measure: at full throttle the plan is out of reach at Imola too, 8 s a lap.)

**[T]** 400 to 600 m: a turn of nearly constant radius (50 to 60 m), the car at 27 m/s against a plan of 31 with the throttle held near a quarter by the unwind gate (K9) until the path opens; 4th gear (the 2nd-gear choice gains 0.003 s by the model; 3rd is refused while turning).

**Change 4 of five, label rule:** `--optimum-unwind-ahead 1.0` (K37, built at Imola for the same cause on a line that was not adopted; on Imola's line it does nothing): the gate lets go while the plan stays 1 m/s over the car for the next half second. Attempts only; practice unchanged.

**Prediction:** 0.3 to 0.6 s a lap, mostly at 400 to 750 m and 900 to 1100 m. Places named before driving: 400-750, 900-1100, 1400-1600, 1650-1850, 2000-2200 m.

### Event 8 (block `20261225_145022`)

**[T]** Practice ended on lap 1: off at 1380 m at 48.8 m/s on cold tyres, the engine stalled where the car came to rest, and the recovery could not restart it (ignition and starter, seven times). No sessions driven. The same event is driven again unchanged.

**[I]** The first flying lap meets the bend at 1380 m at the starting grip's full speed on cold tyres; the off cap acts only after an off there.

### Event 9, the same as event 8 again (block `20261225_145457`)

**[T]** Practice: 10 laps (the first 3:07 with a recovery, then nine clean, 1:26.9 to 1:27.4). Alternating session (`gate37`): laps 1 to 3 clean; lap 4 (option on) off at 900 m after a front wheel locked under braking while turning, where the option does not act; then the car was held at 19 m/s for three laps. No result for the option. The four attempts with the option, all clean, best laps: `q2` 1:26.73 and 1:26.65, `m1` 1:26.68 and 1:26.80 (event 7 without it: 1:27.26, 1:27.17, 1:27.19, 1:27.14). Different practices, so the 0.4 to 0.5 s is an observation, not the test.

| Mark | Result |
|---|---|
| Arrives | **met** (with the option) |
| Learns (1:25.2) | missed: 1:26.65 |
| Rules carry over | **met** (with the option): mean of best laps `q2` 1:26.69, `m1` 1:26.74 |

**Change 4 of five, label rule (a defect):** the slip governor's speed cap was released only while the car was over 20 m/s, so a cap set just under that held the car there for the rest of the session. It now rises at its usual rate under 20 m/s too. The unwind option (above, so far a candidate) would be change 5 if it is kept.

### Event 10 (block `20261225_160810`)

**[T]** Practice ended on lap 1 like event 8: off at the 1380 m bend, the engine stalled where the car came to rest, restart failed. Offs on the first flying lap at that bend: events 7, 8, 9 and 10.

**[T]** The first speed plan asks for up to 21.8 m/s2 sideways there (54.7 m/s at 1320 m); the car's best in that bend is 18.3, and no crest explains it. Elsewhere the car book was right at Imola; this bend is beyond it, for a reason not known. **[I]** It is the largest cause of failed practices.

### Event 11 (block `20261225_161302`)

**[T]** Practice ended on lap 1 the same way (off at the 1380 m bend, stalled, no restart): the third time in four practices.

### Event 12 (block `20261225_161717`)

**[T]** Stuck on lap 1 the same way. Oschersleben testing stopped here.

### Imola check of changes 1 to 4 (block `20261225_162132`)

**[T]** One practice with the new practice options (cold-scale, off cap): 10 clean laps, the off cap never acted, so old and new practised identically and one practice serves both. Attempts A B B A, old = `optimum-q2`, new = `q2` with cold-scale, cold-factors and the unwind option (the speed-cap fix is in the code for both):

| Attempt | Best lap | Track limit |
|---|---|---|
| old 1 | 1:45.204 | warm-up lap only |
| new 1 | 1:45.327 | none |
| new 2 | 1:45.152 | none |
| old 2 | 1:45.235 | warm-up lap only |

**Pass:** new 0.02 s slower on average (limit 0.08), both under 1:45.593 and clean. The changes stay.

### Where stage 2 stands (2026-12-25, evening)

| Mark | Best event (9) | Met? |
|---|---|---|
| Arrives | 10 practice laps, both `q2` attempts clean | in that event; **not dependably** (practice finished in 4 of 12 events, 1 of the last 4) |
| Learns (1:25.2) | 1:26.65 | no, by 1.45 s |
| Rules carry over | `q2` 1:26.69 against `m1` 1:26.74 | yes (in event 7 no, by 0.06) |

Rule changes: four of five (cold-scale, cold-factors, off cap, speed-cap release). The unwind option (`--optimum-unwind-ahead 1.0`) is **not adopted**: its lap-by-lap test never ran to the end. In event 9 the attempts with it were about 0.5 s faster than event 7's without (different practices: an observation).

**Causes still open, largest first:**
1. **[T] Lap 1 at the 1380 m bend:** the first speed plan asks more than the bend gives on cold tyres; the car runs off, sometimes stalls where it stops, and the restart fails. It ends the practice.
2. **[T] The line is the automatic one.** At Imola the worked-out line was worth about 0.9 s by the car book.
3. **[T] A long turn of nearly constant radius** holds the throttle near a quarter (the unwind option's case).
4. **[I] Gears:** a second change down is refused while turning, leaving 4th gear in a 97 km/h turn.

### Change 5: a cold-tyre margin in practice (2026-12-25)

**[T]** On the 0.92 line, flying lap 1 left the road at the 1380 m bend in 7 of 7 practices (planned 54.9 m/s at 1320 m, front tyres 49 °C, rear 61 °C). Where the car ended against the barrier (events 8, 10, 11, 12) it stayed there; the restarts were not the cause.

**[T]** Temperature alone is not the cause: in event 6, warm laps (rear 74 to 85 °C) planned at 53.2 m/s or more at 1320 m also left the road; in events 7 and 9, warm laps planned at 52.7 or less stayed on. Those warm offs were survivable.

**Change 5 of five, label rule:** `--optimum-cold 0.93 50 65` (built in plan H, unused since) in practice: the plan's speed times 0.93 while the front tyres are at or under 50 °C, rising to 1.0 at 65 °C. It holds anywhere: the first plan on a new track has not been driven, and the tyres are cold. **The three numbers were chosen knowing this data**, so this event is not an independent test of them. The attempts are unchanged. A warm lap that runs wide is left to the off cap.

**Prediction (before the event):** flying lap 1 planned about 51 m/s at 1320 m and stays on the road; no practice ends at the barrier; at most 2 off-tracks at the bend on later laps, held by the off cap; 10 laps completed. Attempts about as event 9 without the unwind option (1:27.0 to 1:27.5). "Learns" stays missed.

### Event 13, with change 5 (block `20261225_211739`, practice `run_20261225_211820`)

**[T]** Practice ended on lap 3, the car against the barrier after the 1380 m bend; no attempts.

| Flying lap | Front tyres at 1250 m | Planned at 1320 m | At the bend | Lap time |
|---|---|---|---|---|
| 1 | 46 °C | 51.0 m/s | stayed on | 1:32.4 |
| 2 | 56 °C | 53.9 m/s | off, recovered; off cap held the section at 0.992 | 1:31.9 |
| 3 | 65 °C | 53.8 m/s | off into the barrier; ten tries to get out failed | |

**Prediction:** right for lap 1, wrong for the rest.

**Why [T]:** learning raised the factors while the margin hid the speed (the bend's section 1.00 to 1.02 after lap 1), so lap 2 planned nearly the full speed. After the off, the learner and the cap brought it to 0.98, still above what the warm car holds there (52.7 m/s or less at 1320 m, from events 7 and 9). The margin also cost about 4 to 5 s a lap on laps 1 and 2.

**Change 5 is not adopted.** It was a run option only, so nothing in the code changes, and no Imola check is owed. A warm off at this bend can end at the barrier too, so the earlier reading that only the cold lap does was wrong.

### Stage 2 closed (2026-12-25, user: "Close stage 2")

**Answer to the plan's question: the driver does not yet travel.** At Oschersleben it can drive clean laps (best 1:26.65, mark 1:25.2), but practice does not dependably survive: 4 of 13 events finished it. The main cause is that practice learns a corner's limit only by leaving the road, and there a first try can end at a barrier. Rule changes 1 to 4 stay (Imola check passed); change 5 is not adopted. Stages 3 to 6 are on hold. A proposed next step is in the plan, "After stage 2".

### Change 6: practice works up from below (2026-12-25, user: "Build and test it")

`--optimum-approach 0.93 0.015` in practice (`gtr2_driving/optimum/approach.py`; the rule is in the plan, "After stage 2"). Label: rule. It is past the budget of five, on the user's word. The proposed stop on a front-grip reading was dropped before building (the plan says why). Offline: unit tests; on the Oschersleben line the ceiling lets a plan at 1.04 climb to the full value in about six clean laps.

**Prediction (before the events):** all three practices complete 10 laps and none ends at a barrier. In each, the 1380 m bend has its first off-track between flying laps 4 and 7, then holds; one or two off-tracks a practice. Attempts clean, best `q2` lap 1:26.5 to 1:28; "Learns" stays missed.

### Event 14 (block `20261225_223117`): void, a fault in the new rule's code

**[T]** After one lap the ceilings stood at 0.98 to 1.04 instead of 0.944: a corner's proof was read from plan points that rise toward the uncapped straight, between plan points. Stopped by a stop request on lap 2 (by then off at the 1380 m bend, as that speed would). The unit tests sampled only on plan points. Fixed: proof only between two capped points, against the first plan at the same place, and never past the corner's own ceiling (a raised neighbour's blend was leaking in); two tests added. A simulated 10 laps on the line climbs exactly 1.5 % a lap. The prediction stands for the next event.

### Events 15 and 16, change 6 as fixed (blocks `20261225_223841`, `20261225_225814`)

**[T]** Both practices drove nine clean-enough flying laps and stopped on lap 10 at six off-tracks: the rear let go at the slow corner at 455 m, at the same spot and speed (x 546, 23 m/s) in both; the recovery then left the road again and again. The 1380 m bend: no off in event 15, one in event 16 (lap 7, recovered, held). No attempts. **The test failed** (all three practices had to complete); the third was not run, as it could not change that.

**Why [T]:** the section factor of 250 to 500 m rose 1.05, 1.06, 1.07, 1.08 over laps 1 to 4, where events 7 and 9 stayed at 1.02: the learners saw spare grip on laps the ceiling held slow and kept raising. When the ceiling reached the factor, the corner was planned at 29.6 to 30.1 m/s against 28.7 to 29.0 in earlier practices. The same fault as change 5: a learner raising while something else holds the speed down.

**Prediction:** wrong. The bend held as expected; a corner not expected failed.

### Change 6b: the learners do not raise where the ceiling holds (2026-12-25, user: "Fix and retest")

**The fix [T offline]:** at a cornering point where the learners' plan is more than 0.1 % over the ceiling, the region and the sections whose factor counts there are marked for that lap. At the lap's end a marked section's factor is not raised, its grip reading is not kept as evidence and its sustained-grip gain does not grow; the corner time learner does not judge a marked corner. Lowering is untouched. Against a plan learned without a ceiling, 7 of 330 cornering points would be marked at ratio 1.00, 1 at 1.015, none from 1.03 (braking zones). Label: **Rule** (part of change 6). Recovery after a spin is unchanged.

**Prediction (before the events):** the learners start about flying lap 6, when the ceiling passes the first plan; the factor at 250 to 500 m ends near 1.02 and the 455 m corner does not stop a practice. All three practices complete 10 laps, none ends at a barrier, one or two off-tracks a practice. With less time to learn, best `q2` lap 1:26.5 to 1:28.5; "Learns" stays missed.

### Review proposals, offline results (2026-12-26, user's goal "continue plans until all steps finished or blocked", taken as the go-ahead for R1 to R5)

**R3, warnings before an off-track [T].** 1768 clean and 32 failed corner passes of 23 Oschersleben runs; eleven signals, each alone, as an excess over the session's earlier clean passes of the same corner, and all together (fitted with the scored session left out). With 1 s or more of warning and 5 % of clean passes firing, the best catch is 10 of 32 (sideslip), 9 of 20 (steering used, as an excess) and 7 of 20 (all together). The clean pass *before* an off shows nothing reliable either: the best is total acceleration, 11 of 22 against a base of 10 %. **No signal warns reliably**; none is used. **[I]** Many of the failures are a first lap planned too fast, which no earlier pass can foretell.

**R4, the 1380 m bend [T].** The first plan asks 21.3 to 21.8 m/s2 from 1300 to 1340 m; clean passes reach 18.0 to 18.2 there (90th percentile), turning 0.88 to 0.94 as tightly as the path and then 1.05 at 1380 m (turn-in late, caught up after). Steering is at 0.1 to 0.2 of full, the grip readings are as at the slow corners. At Imola's flying laps the car never passed about 16 m/s2 above 47 m/s, with the tyres reading well spare. **So the car book's speed-dependent (downforce) grip was never tested there**; "right at Imola" holds only below about 47 m/s. **Unknown:** whether the book or the tracking is at fault; a long fast bend driven at rising speed would tell.

**R5, the stale gear cache [T].** Gear at each corner's slowest point, event 17: practice laps 8 to 10 (cache from the capped first lap) against the three attempts that had a cache from the learned plan: the same within the lap-to-lap mix except 300 m (3rd in two practice laps, 4th in every attempt). Not worth a run of its own. The unwind option is compared lap by lap inside events 18 and 19.

### Retest of change 6b: events 17 to 19 (2026-12-26)

**[T] Practice:** events 17 and 18 completed 10 laps with one off each (lap 10, the 1380 m bend, recovered). Event 19 went off there on lap 10, stuck after the recovery and was void: no attempts, no unwind comparison. Flying lap 1 1:31.2, lap 9 1:27.5 to 1:27.6. The 455 m corner stopped nothing; the factor at 250 to 500 m ended at 1.02.

**[T] Attempts** (events 17 and 18, eight, none off the track): best `q2` 1:27.0 to 1:27.2, best `m1` 1:27.2 to 1:27.3.

**Against the prediction:** held for the factor, the 455 m corner and the lap times; **missed** for "all three practices complete 10 laps, none ends at a barrier" (2 of 3).

**[T] Why lap 10, three times of three.** The section factor of 1250 to 1500 m was cut by incidents (laps 5 to 7). A cut is given back by half each clean lap and the learner's own raise comes on top: for lap 10 the factor went from 0.975 to 1.009 to 1.011, and the speed asked at 1300 to 1340 m rose 1.3 to 2.0 m/s over laps 8 and 9 (53.4 to 54.0 m/s at 1340 m against 53.1 on lap 6, the fastest driven before). R1 does not cover it (the section was not held on lap 9). The approach ceiling did not bound it: it is one ratio for a whole corner region, proven by the region's best-followed point, not by the braking point.

**[T] Unwind gate, first comparison (event 18, `--optimum-unwind-ahead 1.0`, laps A B A B A):** A 1:27.34 to 1:27.38, B 1:27.18, 1:27.18. The difference at 400 to 650 m is 0.03 s; 0.14 s is elsewhere (the option acts on the whole lap). One session, two B laps, one order: no verdict.

### Event 20: R1's one practice and the second unwind comparison (2026-12-26)

**[T] Practice with R1 and R2:** 10 laps, one off (lap 9, the 1380 m bend, recovered). The same stacking, as expected, since that section was not held: its factor went from 0.927 to 1.014 in one lap (end of lap 8). R2's demonstrated record was written each lap. **R1 showed no harm and no help here**: this event cannot tell what it changes.

**[T] Attempts:** `q2` 1:27.1, `m1` 1:27.4, both clean; slower than events 17 and 18 by 0.1 to 0.2 s, one attempt each and the bend held lower after the off.

**[T] Unwind gate, second comparison (laps B A B A B):** A 1:27.46 to 1:27.49, B 1:27.31 to 1:27.43. Both orders favour `--optimum-unwind-ahead 1.0`: 0.17 s (event 18) and 0.12 s (event 20) a lap; at 400 to 650 m every B lap's place time is under every A lap's, by 0.03 to 0.04 s; off-path distance there 0.33 m less; no off-track. **A screen that passed, not a proof:** no scatter file for this track, so the pass rule was not applied. Not adopted.

### Change 7: the speed finally asked is limited by cell (2026-12-26, offline; no game)

**[T] Event 20's jump** (log of `run_20261226_021212`): section 1250 m, 0.9266 to 1.0136. Parts: the held factor was 4.8 % under the learner's own state (the incident cut given back while held), grip plan +0.6 %, sustained step +1.5 %, keep recovery +2.3 %.

**[T] The car follows the ask closely in corners** (events 17 to 20, 2461 passes of 25 m): achieved/asked median 0.990, 25 % 0.968, 5 % 0.911. 11 of 73 cells follow under 0.95 (450 to 550 m, 1425 to 1475 m, 1650 m).

**[T] Replay of events 17 to 20 through the new rule** (open loop). A limit on the rise alone would have allowed the asks that went off (laps 4 and 5 had certified about the same speed). With trouble reaching 100 m back: at 1340 m laps 7 to 10 at most 50.5 m/s against 53.3 to 53.6 driven on the off laps.

**Faults found on the way:** cells with one or two cornering points never reached the sample count (now sampled with their neighbour, and coverage is counted by plan points); the off log line paired cells with corner numbers.

**Tests:** `test_optimum.py` 211 checks, 0 failed, including stacked learners (the ask never rises over one step a lap), a released scale, partial following, an entry not followed before a followed exit, a braking zone over the start line, a corner held on one lap of a mirrored pair. `test_block.py`, `test_tracks.py` pass.

### Event 21, the downshift fault and change 8 (2026-12-26)

- **Event 21** (block 20261226_110430, change 7): practice 10 laps, one off on lap 8 at 1395 m, recovered.
- **Downshift fault.** The first q2 and m1 attempts stayed in 5th from about 150 to 800 m (q2 best 1:28.28, about 1 s slow). The gear rule tests the braking distance to the plan's lowest point; on the flat stretch at 395 to 455 m (27.2 to 27.7 m/s) the saved ceilings moved that point from 405 to 450 m, and the test was then true for 11 m only. A second rule (no downshift off the brake near the plan's pace) kept 5th. Fixed with `--optimum-gear-flat 1.5` (off by default): the stretch counts from where it begins. Confirmed in game: 3rd at 440 and 600 m.
- **Unwind screen** (touch ABABA 400 to 650 m, B minus A): there -0.035 s, rest of the lap -0.048 s; no scatter file, no verdict. Third screen with the whole lap faster with the option (-0.17, -0.12, -0.08 s).
- **Change 8**: see the plan. 216 offline checks, 0 failed.

**[T] Unwind gate, four screens pooled (2026-12-26; events 18, 20, 21, 22; two in each order), B minus A in s:**

| Screen | 400 to 650 m | Whole lap |
|---|---|---|
| Event 18 (ABABA) | -0.033 | -0.169 |
| Event 20 (BABAB) | -0.042 | -0.121 |
| Event 21 (ABABA) | -0.035 | -0.083 |
| Event 22 (BABAB) | -0.032 | -0.043 |
| Mean, standard error between screens | -0.036, 0.002 | -0.104, 0.027 |

This gives the track its own noise figure (between screens; within one arm the stretch's times differ by about 0.003 s). Both measures clear 0.03 s and 3 standard errors; the stretch more surely than the lap, whose rest includes the drift of a run. Arms alternate within a session with the same gears and full-throttle time (+0.02 s), so neither explains it. **Supported at Oschersleben; the Imola regression check is next, not yet run.** Not yet in the driver.

### Change 8's test, events 22 to 24 (2026-12-26)

| Event | Practice, 10 laps: best | q2 attempts, best | m1 attempts, best | Off-tracks |
|---|---|---|---|---|
| 22 | 1:27.51 | 1:27.18, 1:27.17 | 1:27.36, 1:27.38 | 0 |
| 23 | 1:27.83 | 1:27.29, 1:27.27 | 1:27.53, 1:27.54 | 0 |
| 24 | 1:27.81 | 1:27.55, 1:27.55 | 1:27.77, 1:27.72 | 0 |

- Blocks 20261226_122945, _133455, _144006. No off-track in any session; the game closed cleanly.
- Room at 1340 to 1420 m, lowest by lap, much the same in each: 0.9 0.8 0.7 0.4 0.7 0.7 0.3 0.9 0.9 1.0 (event 23). Flags: the bend at laps 4 and 7, its exit and 2075 m later.
- Unwind screens in events 23 and 24: at 400 to 650 m -0.032 and -0.031 s, whole lap -0.070 and -0.103 s. Over six screens: stretch -0.034 s, whole lap -0.098 s (standard error 0.018 s).

### Imola check of the unwind option (written before it was run, 2026-12-26)

One Imola practice of plain `optimum-m1`, then two touches of seven laps with `optimum-q2`, the option off (A) and on (B) over the whole lap, A B A B A and B A B A B. **Pass:** B minus A, both together, no more than +0.03 s, and no off-track in a B lap that the A laps do not have. It was built at Imola and did nothing on Imola's line then, so about nothing is expected.

**Result (block 20261226_154611): passed.** Practice 10 laps, all clean (1:45.96 best). Whole lap, B minus A: -0.111 s (A B A B A) and +0.080 s (B A B A B), error 0.080 each; together -0.016 s (error about 0.057). One off-track, on lap 1 of the second session, before the option switches on (cold tyres). Best laps of the sessions on 28 L: 1:45.10 and 1:45.01, under the 1:45.593 pole. So the check can rule out a loss of about 0.1 s, not of 0.03. **Adopted for Passport attempts** (`--optimum-unwind-ahead 1.0`; practice as before). At Imola it changes nothing that can be measured, so it is not added to the Imola drivers.

### Change 9's test, events 25 to 27 (2026-12-26)

| Event | Practice, 10 laps: best | q2 attempts, best | m1 attempts, best | q2, 2,950 to 3,450 m | Off-tracks |
|---|---|---|---|---|---|
| 22 to 24, without it | 1:27.51 to 1:27.83 | 1:27.17 to 1:27.55 | 1:27.36 to 1:27.77 | 13.24 to 13.30 s | 0 |
| 25 | 1:26.95 | 1:26.54, 1:26.56 | 1:26.73, 1:26.76 | 12.79, 12.78 s | 0 |
| 26 | 1:27.37 | 1:26.80, 1:26.76 | 1:26.89, 1:26.89 | 12.65, 12.61 s | 0 |
| 27 | 1:27.31 | 1:26.99, 1:27.00 | 1:27.13, 1:27.10 | 12.82, 12.83 s | 0 |

- Blocks 20261226_164249, _173515, _182716. No incident cut in the 3,000 m section in event 25's practice (factor 1.0 at the end; 0.95 in event 22). The longest slide there had been 0.11 s in events 22 to 24.

### Changes 10 to 12, events 28 to 32 (2026-12-26 and 27)

- Event 28 (change 10 alone): failed, off in practice and attempt. Event 29 (10 and 11): practice clean, attempts off asking one ceiling step over practice.

| Event | Practice, 10 laps: best | Warnings | q2 attempts, best | m1 attempts, best | Off-tracks |
|---|---|---|---|---|---|
| 25 to 27, before | 1:26.95 to 1:27.37 | - | 1:26.54 to 1:27.00 | 1:26.73 to 1:27.13 | 0 |
| 30 | 1:26.72 | 8 | 1:26.41, 1:26.36 | 1:26.47, 1:26.49 | 0 |
| 31 | 1:26.81 | 6 | 1:26.48, 1:26.50 | 1:26.59, 1:26.59 | 0 |
| 32 | 1:26.74 | 6 | 1:26.44, 1:26.50 | 1:26.60, 1:26.54 | 0 |

- Blocks 20261226_220503, _225716, _234904.

### Imola, old against new on a fresh line (2026-12-27)

| | Old, pair 1 | New, pair 1 | New, pair 2 | Old, pair 2 |
|---|---|---|---|---|
| Practice: clean laps, best | 10, 1:49.49 (one off on the out lap) | 10, 1:49.78 | 10, 1:49.88 | 10, 1:49.27 |
| First flying lap | 1:51.13 | 1:55.04 | 1:54.97 | 1:50.98 |
| `q2` best laps | 1:49.02, 1:49.00 | 1:49.21, 1:49.26 | 1:49.66, 1:49.66 | **both stuck near 19 m/s from lap 2** |
| `m1` best laps | 1:49.17, 1:49.21 | 1:49.82, 1:49.97 | 1:49.94, 1:50.01 | 1:48.56, 1:48.69 |

- New: blocks 20261227_020947, _030551. Old (commit 89bd068, logs copied to runs/compare_old_89bd068): blocks 20261227_011425, _040123. Three earlier starts of the old copy drove nothing (game folder path, missing local model files).

### What holds the limits, read offline (2026-12-27, the user's guidance on generalizing)

No driving. Method: `optimum/approach.py` fed from the full logs of five practices (events 30 to 32: runs 20261226_220543, 225736, 234925; Imola: 20261227_021007, 030611) with each run's own options and plan; it matched the logged ceilings by corner to 0.003 on average (worst 0.022). Results and tables: plan, "Generalizing without giving up pace". In short: chicane held by a 2.1 m path error that speed does not change; 1,250 to 1,450 m at Oschersleben held by scattered passes under 0.5 m of road; 36 to 49 % of cornering cells end held; the gear forecast is capped by a plan saved on the first flying lap. Nothing built.

### Changes 13 and 14 driven (2026-12-27)

Both are **Rule** changes by the plan's labels (general, off unless asked for). Six events, all clean. Imola fresh line: event 1 (block 20261227_113515, first form of change 14) failed its prediction; events 2 and 3 (blocks 123202, 132736) met it, `q2` 1:48.83 and `m1` 1:49.27 against 1:49.45 and 1:49.94. Oschersleben (blocks 142308, 151427, 160544): `q2` 1:25.86, `m1` 1:25.95 against 1:26.45 and 1:26.55. Adopted for Passport; plan, "Changes 13 and 14".

### Change 15 driven and rejected (2026-12-27)

A **Rule** change, off unless asked for: a larger approach step on the evidence of a cell's last pass (`--optimum-approach-faster 0.03`). Oschersleben, event passport15_osch1: off-track on lap 3 of the practice at the 1,380 m bend; the replay shows the larger step put 3 % more speed on the way in. Plan, "B2 and B3 studied, and change 15".

### Learning rate of the 2026-12-27 events (the measures the plan reports with every event)

| Practice | Clean laps | First flying lap | Tenth | Best | Within 1 s of best from lap | Best attempt (15 L) against the real pole |
|---|---|---|---|---|---|---|
| Oschersleben, events 30 to 32 (before) | 30 of 30 | 1:31.05 to 1:31.16 | 1:26.74 to 1:26.81 | 1:26.72 to 1:26.81 | 6 or 7 | 1:26.36, +2.82 s |
| Oschersleben, changes 13 and 14 (3 events) | 30 of 30 | 1:30.96 to 1:30.97 | 1:26.34 to 1:26.41 | 1:26.32 to 1:26.34 | 6 | 1:25.81, **+2.27 s** |
| Oschersleben, with change 15 (1 event) | 9 of 10 | 1:30.91 | 1:26.91 | 1:26.58 | 6 | 1:26.40, +2.86 s |
| Imola fresh line, newer driver before (2) | 20 of 20 | 1:54.97 to 1:55.04 | 1:49.95 to 1:50.01 | 1:49.78 to 1:49.88 | 7 | - |
| Imola fresh line, changes 13 and 14 (2 and 3) | 20 of 20 | 1:54.65 to 1:54.69 | 1:49.58 to 1:49.62 | 1:49.52 to 1:49.55 | 7 | 1:48.73, +3.14 s |

- **Learning rate barely moved:** the gain is in the level (about 0.4 s in practice at Oschersleben), not in how soon practice gets there. Change 15 was the attempt to speed the climb and failed.
- **Attempts finished** (the guidance's completion measure): 20 of 20 in the five events with changes 13 and 14 in their second form, 4 of 4 in the first form, 4 of 4 after change 15's off.
- **Rules changed so far:** changes 1 to 15, plus the unwind option and the downshift fix; 5 and 15 not adopted, 6 failed as first built and serves in its later form (7 and 8). Exceptions for a place: none.
- **Imola check:** changes 1 to 4 and the unwind option passed it; 9, the downshift fix and 14 are under it now (below); 6 to 8 and 10 to 13 work on a never-driven plan only and are off at Imola.

### Imola check of the amendments since the last one (written before it was run, 2026-12-27)

Rule 4 was not yet applied to change 14, which was adopted on the fresh Imola line only, nor to change 9 and the downshift fix. Mature Imola line, plain `optimum-m1` practice (cold-scale records temperatures) and `optimum-q2` attempts.

- **Event A, old practice. Event B, amended practice** (adds `--optimum-learn-off-cap 0.03 --optimum-learn-err-outside --optimum-gear-to-brake 0.012`; the approach rules need a never-driven plan and stay off at Imola).
- **Attempts:** old = `q2` as frozen; new = `q2` with every Passport attempt amendment (cold-scale, cold-factors, gear-flat 1.5, unwind-ahead 1.0, learn-err-outside, approach-driven, gear-to-brake 0.012). Event A: old, new, new, old. Event B: new, old, old, new.
- **Pass:** new at most 0.08 s slower than old on the mean best lap over both events, every attempt clean and under 1:45.593, and both practices clean.
- **Prediction:** passes; the gear rule may move a few corners to another gear on this line, for under 0.1 s either way.
- **If it fails:** change 14 is withdrawn from Passport's protocol unless the logs show another amendment is the cause, which is then tried alone.

**Event A (old practice), 2026-12-27: the check fails on it.** `q2` old 1:45.34 and 1:45.37, new 1:45.50 and 1:45.79 (+0.29 s on the mean; one new attempt over 1:45.593); the practice left the road once, on lap 9, with no amendment on. The new attempts ask 0.1 to 0.5 m/s less at every corner and their logs show practice's learned gains applied at 0.74 to 1.00 of full during the timed lap (cold-tyre scaling, change 1); change 14 moved one corner (475 m, 3rd to 2nd). The suspect is therefore change 1, not 14 (inferred, not yet tried alone). Change 14 stays provisional until event B and a test of it alone.

**Event B (amended practice): passes on its own, the check as a whole does not.** Practice 10 of 10 clean; `q2` old 1:45.09 (its warm-up lap left the road) and 1:44.83, new 1:45.01 and 1:44.92 (+0.005 s). Over both events new is **0.15 s slower** (limit 0.08) and one new attempt missed 1:45.593. In B both drivers used 3rd at 475 m, the one corner where event A's new driver had taken 2nd; the new driver still asked a little less at every corner.

**Event C, the suspects alone (written before driving).** Old practice; `q2` attempts in the order old, cold, gear, gear, cold, old, where *cold* adds `--optimum-cold-scale --optimum-cold-factors` and *gear* adds `--optimum-gear-to-brake 0.012`. An arm passes if it is at most 0.08 s slower than old on the mean best lap, clean and under 1:45.593. Change 14 stays in Passport's protocol if *gear* passes.

**Result of event C (block 20261227_213825): change 14 does not pass, and is withdrawn from Passport's protocol.** Practice 10 of 10 clean, all six attempts clean and under the pole. Best laps: old 1:45.04 and 1:45.04; cold 1:44.82 and 1:44.78 (**-0.24 s**, passes: the suspicion of the cold scaling was wrong here); gear 1:45.10 and 1:45.16 (**+0.09 s**, over 0.08 by 0.01). The logs show that in events B and C change 14 altered **no gear on any corner or lap** (corrected 2026-12-28: none on the timed laps 2 and 3 of event C; on lap 1 both old attempts stayed in 3rd at 2,620 m where both change-14 attempts, and both cold ones, took 2nd), so event C's 0.09 s is not its doing (it sits at 3,140 m, a slower pass for the same ask); in event A, where the whole set failed, it did take 2nd at 475 m instead of 3rd. Not cleared at Imola, so it comes out. The option stays in the code, off. **For the user:** withdrawing it costs about 0.6 s a lap at Oschersleben; the 0.08 s limit was proposed, never agreed, and reinstating it is their call.

## Disguises removed (the count is a result)

1. The session tools start Imola (`gtr2-explore.py`, `gtr2-block.py`).
2. The event kept the driver's stored map (every practice since 2026-12-17 began with Imola's). Now removed before an event and put back after it, on every track.
3. Fuel per lap was Imola's 3.42 L, in the start check and in the driver's "one more lap" check.
4. The car's settings were filed under Imola.
5. The block report judged against Imola's pole and record, and used Imola's lap-to-lap scatter file.
6. The plan tool was built for Imola (track, files, lap-time window); the new mode takes a track and needs no recorded laps. Its old mode stays Imola's.

Left as it is, not place-named: the steering table's file has Imola in its name and is car data; `optimum` takes the track's sections, corners and regions from the path it is given.

## Rules amended (the count is a result)

1. `--optimum-cold-scale`: the speeds practice learned are applied only as far as the tyres are warm.
2. `--optimum-cold-factors`: the same for the section factors.
3. `--optimum-learn-off-cap 0.03`: a section where the car left the road is held below the speed it left with.
4. The slip governor's speed cap is also released under 20 m/s (a defect).
5. `--optimum-cold 0.93 50 65` in practice: a speed margin while the front tyres are cold. **Tried and not adopted** (event 13).
6. `--optimum-approach 0.93 0.015` in practice: corner speeds work up from below. **Failed its test** (events 15, 16); off unless asked for.

**The budget of five is used (2026-12-25).** "Arrives" is met in some events but not dependably and "Learns" is missed, so the plan returns to the user with the causes above (plan, stage 2).

## Stage 3: the screen of a new line (2026-12-27 night)

Events 20261227_225438 (current line: practice 10/10 clean; attempts 1:26.55 and 1:26.59) and 20261227_233118 (candidate line: practice 9 of 10 clean, best 1:25.55; attempts 1:25.73 and 1:25.31, each off the road on its first lap).

| Section | New line minus current | Offset up to | Taken |
|---|---|---|---|
| 85 to 330 m | -0.055 s | 1.5 m | no (one session not under) |
| 330 to 725 m | -0.444 s | 5.4 m | yes |
| 725 to 1,240 m | -0.195 s | 6.1 m | yes |
| 1,240 to 1,460 m | -0.099 s | 1.0 m | yes |
| 1,460 to 1,830 m | -0.341 s | 4.2 m | yes |
| 1,830 to 2,450 m | -0.144 s | 1.8 m | no: left the road here (about 1,935 m) |
| 2,450 to 2,695 m | +0.071 s | 1.6 m | no |
| 2,695 to 2,915 m | -0.127 s | 1.6 m | no (one session not under) |
| 2,915 to 3,095 m | -0.087 s | 0.9 m | yes |
| 3,095 to 85 m | +0.151 s | 1.6 m | no |

**Against the predictions.** Sections taken: 5 (predicted 2 to 5). Their gain: about 1.2 s (predicted 0.1 to 0.4: far too low). Whole candidate: about 1.2 s faster (predicted between 0.5 faster and 0.3 slower: wrong). An off-track was predicted likely, and came, but at 1,935 m, not between 725 and 1,240 m. Why the gain is larger than Imola's (inference): the Oschersleben line came from the car book alone and had never been optimised against the measured car.

**Kept line** (`line_kept.npz`): the candidate from 330 to 1,830 m and from 2,915 to 3,095 m, the current line elsewhere. Its proof is one event of its own, terms in the plan.

**Proof (events 20261228_0006xx): passed.** Practice on the kept line 10 of 10 clean (last lap 1:25.50 on race fuel); attempts 1:26.18, 1:25.46, 1:25.42, 1:25.44 and 1:26.06, 1:25.54, 1:25.45, 1:25.48, all clean. Mean best 1:25.44 against 1:26.57: -1.13 s (the terms asked at least -0.1 s). The kept line is adopted.

## The three live tests (2026-12-28, 01:15 to 09:00)

| Test | Events | Result |
|---|---|---|
| Mended line (true curvature) | 011517 | 0.27 s slower, all at 440 m; not adopted |
| Second-round line, raw | 015117 | spun on the second lap at 900 m (inside cut, 0.6 m of room) |
| Same, that section put back | 015911 | off on the fourth lap of both attempts at 2,725 m |
| Four sections kept from it | 023336 | 1:25.09, 1:25.16, all clean: adopted as `line_kept2.npz` |
| Change 14, Oschersleben | 030841, 035948 | -0.25 s (best 1:24.81) |
| Change 14, Imola | 045159, 063430 | +0.05 s by the stated rule, +0.12 on clean attempts; same gears on timed laps |

**2026-12-28: change 14 reinstated in Passport's attempt settings on the user's word** ("add change 14"), after the morning's tests: -0.25 s at Oschersleben, +0.05 s by the stated rule at Imola (thin: +0.12 on clean attempts only; same gears on timed laps). Settings in the plan.

## Test 4: steering on the direction of travel (2026-12-28, event `steer1`)

Block `20261228_105421`, practice `run_20261228_105502`, attempts `_111219`, `_112041`, `_112907`, `_113732`; options `--optimum-track-sideslip 1.0 0.004 --optimum-track-no-ahead --optimum-ff 1.6`. **[T] Rejected:** all clean, line error 0.65 m against 0.94, best laps 1:25.34 to 1:25.40 (mean 1:25.38) against a mean of 1:24.87. Practice best 1:25.75 against 1:25.23. Details and the confound (the line was fitted with the old steering) in `docs/plan-passport.md`.

## Parked qualifying options at Oschersleben (2026-12-28, 16:00, under the user's /goal)

Block `20261228_154328`: practice `run_20261228_154348` (10 of 10 clean, best 1:25.35), attempts current, options, options, current
(`_160103`, `_160926`, `_161748`, `_162612`). Options: the third challenger of plan M, parked unproved there (0.23 s ahead on the practice it was
built on at Imola): `--optimum-wide-back 0.01 --optimum-finish-from 2 --optimum-bump-hold 0.15 --optimum-bump-slip 4.7 --optimum-bump-after 0.05`.
All 16 attempt laps clean. Best laps 1:24.86 and 1:24.85 current, 1:24.88 and 1:24.82 with them (mean -0.008 s; laps 2 to 4: -0.03 s). Both
rules acted (throttle held over bumps 13 to 18 loops a lap; corners 3 and 9 taken 1 % slower). **Dropped for this track.**

## Third line round at Oschersleben (2026-12-28, 16:35 to 17:23): nothing measured faster

Built with `gtr2-line-build.py` from the practice of block `20261228_154328` on `line_kept2.npz` (point mass 1.0 s, at least 0.36 m of room).

| Screen | Block | Result |
|---|---|---|
| The candidate (`line_round3.npz`) | 163619 | practice stopped at 6 off-tracks by lap 3, five of them at 955 to 985 m (the inside cut that failed in round 2), one at 2,770 m |
| Current line at 715 to 1,220 and 2,695 to 2,915 m, candidate elsewhere (`line_round3b.npz`) | 165027 | practice off on lap 10 at 2,705 m; both attempts off twice at 2,700 to 2,735 m; clean laps 1:25.9 to 1:26.8 against 1:24.85 |
| Sections picked by measurement (`--new`) | - | no section measured faster; `line_kept2.npz` stays |

The candidate asks 0.5 to 0.7 m/s more between 1,500 and 3,000 m, and its practices learned less than usual (87.2 s on lap 8 against 85.4).
**The line-building procedure has given what it can here** (1.13 s, 0.31 s, nothing).

## Asking a little over what practice drove (2026-12-28, 17:25 to 19:24): adopted for Oschersleben attempts

`--optimum-approach-driven` holds an attempt to the speed factor practice asked and drove cleanly in each cell. The new
`--optimum-approach-driven-over X` asks up to X over that, never above the ceiling practice saved (so a held place stays held). Attempts on one
practice, current settings against the raised ones, orders c o o c and c o w w o c (o: 0.007, w: 0.015). All 40 laps clean.

| Block | Current: best laps | 0.007: best laps | 0.015: best laps | Laps 2 to 4, mean: current / 0.007 / 0.015 |
|---|---|---|---|---|
| 172519 | 1:24.74, 1:24.75 | **1:24.61**, 1:24.66 | - | 84.79 / 84.71 / - |
| 181632 | 1:24.92, 1:24.94 | 1:24.81, 1:24.82 | 1:24.85, 1:24.92 | 85.03 / 84.89 / 84.95 |

**0.007: 0.11 s faster** on laps 2 to 4 (four paired attempts, 4.8 standard errors; every raised attempt beat its event's current mean) and on the
best lap. The plan asked 0.06 to 0.08 m/s more over the lap and the car drove it. 0.015 asked twice that and drove less of it: not taken.
**In Passport's attempt settings from here.** Best Oschersleben lap **1:24.61**, 0.88 s from #33's qualifying 1:23.728, 1.07 s from pole 1:23.543.

## The same on the automatic Imola line (2026-12-28, 19:26 to 21:16): no gain, because of one gear

Two events, four attempts each, orders c o o c and o c c o, all laps clean.

| Event | Current: best laps | 0.007: best laps | Laps 2 and 3, mean: current / 0.007 |
|---|---|---|---|
| 192602 | 1:49.17, 1:49.12 | 1:48.91, 1:49.14 | 1:49.24 / 1:49.12 |
| 202124 | 1:49.10, 1:49.05 | 1:49.24, 1:49.26 | 1:49.11 / 1:49.32 |

**Mean +0.05 s (slower): not adopted at Imola.** The loss is one place, 2,500 to 3,000 m: the raised runs take the chicane in 3rd, the current ones in 2nd.
- **Mechanism [T].** A corner-ahead downshift needs the peak sideways acceleration of the last 0.5 s under 15 m/s2 (`--optimum-gear-lat`). Braking into this corner is
  done while turning (11 to 20 m/s2), so 4th to 3rd happens late and 3rd to 2nd can follow only 0.35 s later, just at turn-in. The raised speed adds 1 to 2 m/s2 there.
- A replay of that rule over the 16 laps agrees with the game on all 16. 2nd is worth 0.17 s there and was reached on 9.
- Replayed: raising the limit to 19 or cutting the wait alone would not give 2nd on every raised lap; 17 with a 0.2 s wait would. **Not built:** the limit holds at every
  corner (16 went off on an older driver, plan H, H.48), and no corner at Oschersleben changes gear from lap to lap (18 laps checked).

## A longer practice (written before driving, 2026-12-28, 21:25)

The practice ceilings rose on every one of the ten laps (0.942 to about 1.01 to 1.07) and attempts ask only what was driven. One event with a
15-lap practice (50 L, about 36 L used), four attempts with the current settings. Set against today's four attempts at the same settings after
10-lap practices: best laps 1:24.61, 24.66, 24.81, 24.82 (mean 84.725), laps 2 to 4 mean 84.80. **Under 0.1 s faster: dropped.** Faster than that:
two events of each length in turn before anything is said.

**Result (21:20 to 22:19): dropped.** Practice 15 of 15 clean; the four attempts 1:25.08 to 1:25.28 best, laps 2 to 4 mean 85.29: **0.49 s slower**.
- **What happened [T].** From practice lap 11 the car's rear slides at about 2,050 and 2,650 m and the throttle easing takes it away (up to 1.1 s a
  lap at 2,600 m; none there on laps 2 to 10), and the practice itself got slower (29.3 against 37 m/s at 2,680 m). The approach learner kept the
  raised ceilings: its "trouble" is the path error, the front grip off the brake and off-tracks. **A lift for a sliding rear is none of them**
  (a slide reaches it only with `--optimum-slide-time`, which these settings do not use). Attempts then ask the raised speeds and slide on lap 2.
- The learner defect stands whether or not practice is long; no rule for it is built yet.

## Lifting for "wide" where the road goes on (written before driving, 2026-12-28, 22:35)

Every attempt lap cuts the throttle for 0.5 to 1.0 s around 1,385 to 1,440 m and near 3,050 m because the car is over 1 m outside its line, with
up to 4 m of road still outside it. `--optimum-wide-room 1.5` (K45: start the easing later where the edge is farther, keeping 1.5 m) in attempts
only, current / option / option / current after one practice. **Kept for a second event if** both option attempts are clean and their laps 2 to 4
are at least 0.05 s faster than the current ones; dropped at once on an off-track there.

**Result (22:39 to 23:11): dropped.** All 16 laps clean. Laps 2 to 4, mean: current 1:24.82, with the option 1:24.86 (+0.04 s); best laps 1:24.75 and
1:24.70 against 1:24.71 and 1:24.75. It acted: the cut at 1,300 to 1,440 m went from about 0.9 to 0.35 s a lap, which saved 0.02 s there. **Those
lifts cost almost nothing;** they are not where the missing time is.

## Fewer front-grip warnings in practice (written before driving, 2026-12-28, 23:15)

By practice lap 10, 38 of 73 cornering cells are held, mostly by the front-grip warning (a reading 0.15 under the cell's reference steps it
back and freezes it), at readings of 0.52 to 0.76. One event with `--optimum-approach-grip 0.25` in practice, four attempts at the current
settings, against today's three events at 0.15 (attempts' best laps by event: 84.635, 84.815, 84.725, mean 84.725). **A second event only if** the
four best laps average under 84.65, no attempt leaves the road and practice stays valid.

**First event (23:13 to 00:04): goes on.** Practice 10 of 10 clean, 16 attempt laps clean. Best laps 1:24.63, 24.66, 24.66, 24.62 (mean 84.643,
against 84.725); laps 2 to 4 mean 84.73 against 84.81. 21 cells held at the end of practice, not 38. Inside the spread between events, so: a second
event at 0.25, then a control event at 0.15, before anything is said.

**Result (2026-12-29, 01:21): rejected.** The second event at 0.25 never reached its attempts: the car spun at the exit of the last corner on
practice lap 10 and stayed stuck until the time limit. That corner's ceiling had climbed to 1.036; at 0.15 a warning holds it near 1.016 (reading
0.52 from 0.75, which 0.25 lets through). The control event at 0.15: best laps 1:24.72, 24.75, 24.75, 24.72 (mean 84.735), as before. **The warning
rule earns its keep;** the first event's 0.09 s is not worth a spin.

**The stuck car (8 minutes, never recovered).** It pushed against something in 1st, its speed jittering around 1 m/s and never under it for more
than 0.4 s, so the recovery's test (under 1 m/s for 2 s) never held. `--recover` now also acts when the car stays within 3 m of a spot for 6 s
(`gtr2_driving/stuck.py`). Replayed over 263 logged runs: it flags only real stops. **Not yet seen live.**

## A warning only where the reading is low (written before driving, 2026-12-29, 01:55)

`--optimum-approach-grip-under 0.65`: the warning's fall counts only where the reading is also under 0.65 (the tyre curve peaks near 0.6). The
reading before the spin was 0.52; most warnings elsewhere read 0.69 to 0.76. Replayed on 40 past practices (23 places where one left the road): the
rule as it is warned ahead of 5 and held 3.9 cells a practice; under 0.70, 5 and 2.5; under 0.65, 4 and 1.2.
Three events: 0.65, control, 0.65, each 10 practice laps and four attempts. Against the controls (best laps by event 84.635, 84.815, 84.725, 84.735,
and the new one). **Adopted if** both 0.65 events' best laps average under the control mean, by at least 0.03 s and 3 standard errors together, every
practice stays valid and no attempt leaves the road. Stopped at a spin.

**Result (2026-12-29, 04:05): passed, adopted.**

| Event | Practice, 10 laps | Cells warned | Attempts, best laps | Mean best |
|---|---|---|---|---|
| 0.65, first (012927) | clean, best 1:25.20 | 5 | 84.53, 84.51, 84.55, 84.50 | 84.52 |
| control (022044) | clean, best 1:25.39 | 12 | 84.81, 84.78, 84.81, 84.81 | 84.80 |
| 0.65, second (031220) | clean, best 1:25.18 | 6 | 84.57, 84.56, 84.57, 84.56 | 84.56 |

Against the five controls (mean 84.743) the two 0.65 events (mean 84.544) are **0.20 s faster, 5 standard errors**, every attempt lap clean.
New best **1:24.50**: 0.77 s from #33's qualifying lap, 0.96 s from pole. **Limits:** one track and car; 0.65 was chosen from readings seen at
this track; two practices are not proof that the kept warnings catch every spin, though the 3,200 m one (reading 0.50 and 0.55) still fired.

## The low-reading warning on the automatic Imola line (written before driving, 2026-12-29, 04:30)

0.65 was chosen on Oschersleben readings; Imola is where it was not. Replayed on 9 past Imola practices: cells warned per practice fall from 4.4
to 0.4; the one place a practice left the road was warned by neither form. Three events on the automatic line (`imola_book`): 0.65, control, 0.65,
each a 10-lap practice and four attempts with the current Imola settings (no step-over). **Carries over if** both 0.65 events' mean best laps are
under the control's, every attempt stays on the road and no practice stops. **Otherwise** the setting stays an Oschersleben setting. One control
event is thin against about 0.1 s of noise between events; yesterday's control on this line (1:49.17) is reported beside it, not pooled.

**Result (2026-12-29, 06:55): does not carry over.** Practices 10 of 10 laps and all 36 attempt laps clean. Mean best lap: 0.65 events 1:49.07
and 1:48.97, the control between them 1:48.91 (yesterday's control on this line: 1:49.17). Cells warned 2 and 2 against 5. Second gear at the
2,612 m chicane was no rarer with 0.65, so it is not the gear fault of the step-over check. Within about 0.1 s of noise between events, **no gain
and no harm at Imola**; 0.65 stays an Oschersleben setting.

## Screen: a later wide lift, and less fuel, in attempts (written before driving, 2026-12-29, 07:00)

One Oschersleben event (practice with the 0.65 setting), then attempts in turn: standard, `--optimum-wide 1.5` (lift for running wide from 1.5 m,
not 1.0), and lighter fuel (11 L, 3 laps with the warm-up, against 15 L and 4), twice each. Attempts within one practice differ by about 0.03 s,
so this screens cheaply. **Wide** goes to a confirming event only if both its attempts stay on the road and their mean best is 0.05 s under the
standard's; else dropped. **Fuel** is a measurement reported beside the standard protocol, which does not change; it is compared lap by lap on
laps 2 and 3, the light runs having no lap 4.

**Result (2026-12-29, 07:45).** Practice clean (the third with 0.65; 5 cells warned). Standard attempts best 1:24.49 and **1:24.47** (new best:
0.74 s from #33's qualifying lap). **Wide at 1.5 m: dropped**, 1:24.56 and 1:24.55, 0.07 s slower, all laps on the road. **Fuel: not measured**:
the fuel guard refused 3 laps on 11 L; 12 L would save only 3 L, about 0.03 s, less than these four attempts could tell apart, so no event was
spent on it.

## Practice starting at 0.95 of the plan (written before driving, 2026-12-29, 07:55)

`--optimum-approach 0.95 0.015` in practice instead of 0.93: the same step, so the ceilings reach in ten laps what took eleven or twelve. Harder
braking is not the next lever (five forms lost at Imola). Three events: 0.95, control, 0.95, four attempts each. Controls are the 0.65 events (mean
best by event 84.52, 84.56, 84.48, and the new one). **Adopted if** both 0.95 events average under the control mean, by at least 0.03 s and 3
standard errors, with no attempt leaving the road and no practice stopping. An off-track in practice does not alone reject it.

**Result (2026-12-29, 10:25): rejected.** All three practices ran ten clean laps and all twelve attempt laps were clean. Mean best attempt lap by
event: 0.95 **84.93** and **85.13**, control **84.48**, so 0.95 is 0.4 to 0.6 s slower. Practice bests were level (85.09, 85.21 against 85.17) and
the grip warning marked a few more cells (6 and 7 against 5). Why the attempts lose so much was not examined. Practice stays at 0.93.

## A hold only for a failure that comes back (written before driving, 2026-12-29)

**Seen in the logs of the three 0.95 events and their control.** The attempts of the 0.95 events were slower in a few places (600 to 800 m, 1300 m,
2100 to 2400 m on planned speed; 2600 m and 3200 m on driven speed), not everywhere. Held cells grow through practice, mostly from lap 6 on, to
26 (control) and 37 and 32 (0.95) of the cornering cells after lap 10 (the control practice had 2 held after lap 5). A cell is held after any two
troubles, however many clean laps lie between, so every further lap at the limit adds holds. That is a likely part of why 0.95 and the 15-lap
practice were slower (inference; the cells were not saved, so which holds cost the time is unknown). A first idea, forgiving troubles in the
opening laps, was dropped before building: holds mostly come late.

**Change.** `--optimum-approach-retry`: a clean pass that certifies the speed that failed (within 0.5 %) wipes that trouble. A hold then needs the
failure to come back before the speed is made good. Off-tracks and grip warnings still hold at once.

**Test.** Three events at the standard settings: retry, control, retry; four attempts each. Controls: the new one and the four earlier events of the
same settings (84.52, 84.56, 84.48, 84.48). **Adopted if** both retry events average under the control mean, by at least 0.03 s and 3 standard
errors, with no attempt leaving the road and no practice stopping.

**Result (2026-12-29, 13:15): rejected.** All three practices ran ten clean laps and all twelve attempt laps were clean. Mean best attempt lap by
event: retry **84.57** and **84.52**, control **84.57** (84.52 over the five control events), so no gain. The change did act: 6 and 4 troubles were
made good and 23 cells ended held in both, against 26 in the control. Practice bests 85.35 and 85.15 against 85.21. So at ten laps the holds are not
what costs time, which agrees with the section-factor analysis below. Easing near 2,050 and 2,650 m was about the same in all three practices. Which
cells were forgiven, and whether the throttle controller had completed any of those passes, was not examined. Off by default.

## Why the 0.95 start was slower (analysis, 2026-12-29, from the logs of the three events) - WRONG, see the correction below

**What qualifying inherits.** Practice hands over two things: the ceiling by 25 m cell (the approach learner) and a speed factor by 250 m section (the
section learner). The ceilings by corner ended level. The section factors did not: both 0.95 practices ended lower in the same six sections, almost
to the third decimal (the control one step or more higher):

| Section from (m) | 250 | 500 | 750 | 2000 | 2500 | 3000 |
|---|---|---|---|---|---|---|
| 0.95, first | 1.086 | 1.037 | 1.128 | 1.076 | 1.145 | 1.040 |
| 0.95, second | 1.086 | 1.037 | 1.129 | 1.075 | 1.136 | 1.040 |
| control (0.93) | 1.105 | 1.055 | 1.153 | 1.097 | 1.167 | 1.055 |

The attempts lost their time mostly in those places (600 to 800, 2100 to 2400, 3200 m); 1300 m is also slower and these factors do not explain it.

**How it happens (replayed from the logged grip readings).** A section's factor rises while the lowest 0.3 s grip reading of the worse axle stays
above 0.72, by 0.3 x the excess; there is no way back up once it stops. A faster start takes corners faster in the first laps, the reading is about
0.02 lower, so it reaches 0.72 one or two laps sooner and the factor stays there for the rest of practice. Section 500 had one early front reading of
0.82 in the single-value grip plan, kept in its mean for the whole practice.

**So** the section factor depends on how fast another learner (the ceiling) happened to make the car go in the early laps: path dependence, not a
difference in what the car can do (practice bests were level). The next test follows from this.

## Corrected passes, and a correction (2026-12-29)

**Correction** to the 15-lap entry above: `--optimum-slide-time 0.2` IS in the base settings. It does not count those lifts because it takes the
rear only off the power (under half throttle), and the rear slides at 2,050 and 2,650 m are under power.

**Measured [O].** Full-throttle time removed by the slide easing, by 100 m: at 2,600 m none until lap 7 in any practice, then 0.05 to 0.42 s on laps
8 and 9 of the ten-lap practices, and 0.22 rising to 1.04 s a lap from lap 10 of the 15-lap one; at 2,000 m 0.1 to 0.36 s on laps 5 to 7 in several.
So a pass can be certified that the throttle controller completed. The candidate rule, not built yet: a pass that needed much more easing than that
cell's own earlier passes certifies nothing (and steps back if it repeats). No places in the rule.

## A lower grip target for the section factors (written before driving, 2026-12-29)

`--optimum-sustained-target 0.68` in practice instead of 0.72 (the tyres' side force peaks near 0.6; 0.72 was set at Imola). The control practice's
readings say the sections at 250, 750, 2,500 m and others would get one or two more raises; the corners stay under the ceiling, which is evidence-
based and steps back. **Predicted:** factors 0.01 to 0.02 higher in those sections, attempts 0.1 to 0.3 s faster. **Could fail by:** a practice
spin or off at a section exit (the rear-under-power rule at 0.70 still blocks raises there). Three events after the retry test: option, control,
option; **adopted** under the same rule as above; an off-track in an attempt drops it at once.

**Result of the 0.68 test (2026-12-29, 15:35): rejected.** All three practices ran ten clean laps and all attempt laps were clean. Mean best attempt
lap: option **84.61** and **84.52**, control **84.50** (84.52 over six control events). The option did act: the attempts inherited factors 0.02 to
0.03 higher in the sections at 750 and 2,000 m. They were no faster: the corners there sit under the ceiling, and the plan rose only where the car
was already flat out. 0.72 stays.

## Correction: why the 0.95 start was slower (2026-12-29, 16:00, from the logs)

The section factors were not the cause, and the sentence "the ceilings by corner ended level" was wrong.

**Measured [O].** Both 0.95 practices handed attempts a ceiling 1.5 % higher at the corner at 2,030 m (1.035 against 1.020 in the control) and 1.2 %
higher at 2,655 m (1.075 against 1.063); the other corners agree within about 1 %. In both, the attempts then lost about 0.5 s of full throttle at
each of those two places to the slide easing (0.43 and 0.56 s against 0.11 and 0.10), and the lowest speed at 2,630 m was 1.3 m/s lower, not
higher. Over all 108 attempt laps of the day, lap time goes with the full-throttle seconds the easing took (correlation 0.96; 0.94 without the 0.95
events; also within events; about 0.6 s of lap per second). Part of that is by construction, less throttle is slower; the evidence for the cause is
that the higher ceiling and the cuts are at the same two places in both repeats.

**So [I].** A corner speed was certified that the car only got through because the throttle controller cut the power on the way out. The learner
counts a rear slide only off the power, so it could not see this.

## A step back for a corner the throttle controller completed (written before driving, 2026-12-29)

**Change.** `--optimum-approach-lift 0.15` in practice: per corner region and lap, add up the full-throttle time the slide easing takes. A pass that
loses 0.15 s more than the region's median so far counts as trouble: its cornering cells go a step below what was asked, and are held if it happens
twice. No place or corner is named; the same places are cut on every lap (about 1,375, 1,900, 3,045, 3,210 m), so only the excess counts.

**Replayed on today's nine practices [O].** It fires 2 to 6 times a practice: at 2,030 m and 2,655 m earlier and more often in the 0.95 ones, and in
all the others at 2,030 and 2,745 m once and usually at 3,215 m twice (which holds it). What that does to speed cannot be replayed.

**Predicted.** Attempts cut less throttle than the control's 1.4 to 1.6 s a lap and are 0.0 to 0.15 s faster. **Could fail by:** the holds at
3,215 m costing more corner speed than the cleaner exit returns. Three events: option, control, option; **adopted** under the same rule as above
(both option events under the control mean by 0.03 s and 3 standard errors, attempts clean).

**Result (2026-12-29, 18:20): rejected.** Every practice and attempt lap clean.

| Event | Mean of attempt bests | Throttle eased, s a lap | Step-backs in practice |
|---|---|---|---|
| Lift 0.15, first | 84.73 | 1.17 | 5 |
| Control, same day | 84.45 | 1.37 | - |
| Lift 0.15, second | 84.63 | 1.18 | 4 |

**The first half of the prediction held, the second failed [O].** Easing fell (at 2,050 m 0.10 to 0.00 s, at 2,630 m 0.07 to 0.02 s), and laps
were 0.18 and 0.27 s **slower**. By stretch, median of 12 flying laps against the control: 3,120 to 3,400 m **+0.12 s** in both (ceiling at
3,215 m 1.013 to 0.987); 1,960 to 2,200 m +0.03 s and 2,200 to 2,500 m -0.02 to -0.03 s (slower corner, faster exit, nothing net).

**What this changes.** Lap time goes with seconds of throttle eased (r 0.87 over 144 attempt laps), but that is **not a budget of time to be
had**: easing forced down by 0.2 s a lap made laps slower. For the 0.95 events the 16:00 correction holds for **where** the time went (+0.35 and
+0.31 s from 1,960 to 2,900 m, where their ceilings were higher; one also +0.29 s at 3,215 m), not for the remedy of counting power slides as
trouble. At 2,030 m a ceiling of 1.008 and of 1.020 give the same time and 1.035 is worse: the control already sits on the flat part.

**Best lap.** The control's fourth attempt did **1:24.43** (84.426, game time, clean). Same settings as before, so this is variation, not a gain.
The qualifying rung 1:23.728 is 0.70 s away.

## Where the remaining time is (2026-12-29, evening; offline, from the day's logs)

**Gap.** Best lap 1:24.43; next rung 1:23.728 (0.70 s), pole 1:23.543 (0.89 s).

**Not in consistency alone [measured].** The best time seen on each of 12 stretches, over 560 clean laps of 28 and 29 December on `line_kept2`
(mixed settings), adds to **84.10** (0.32 s under the best lap; with each stretch's 1st percentile, 84.28). Best-of-stretches can borrow from a
neighbouring stretch, so it flatters. The next rung is **0.38 s under even that**: it needs speed no lap has shown, so a new mechanism, not more
attempts or steadier ones.

**What the front grip reading goes with [observed, 667,000 cornering samples off the brake].** Cornering force per front load rises as the reading
falls: 1.09 at 0.90-0.98, 1.31 at 0.80-0.90, 1.44 at 0.72-0.80, 1.50 at 0.65-0.72, 1.56 at 0.55-0.65, 1.59-1.61 below. It is a gauge of how far up
the tyre curve the front is, not of grip lost: under 0.65 there is about 3 % more force to be had, which fits ignoring a fall that ends **above**
0.65. Caveats: it rests on what was asked of the car (entries and exits mixed in), and load sensitivity and speed are not separated.

**Settings by where they come from** (Passport as it stands).

| Class | What | Moving to a new track |
|---|---|---|
| Car | steering and pedal gains, tyre delay, shift rpm, braking and lateral capability, slide easing | carried unchanged |
| Generated from the track | plan speeds, corner and section layout | built by tool |
| Developed on the track | the line (`line_kept2.npz`: sections kept where driving measured them faster) | **costs events**; the largest per-track work |
| Learned in the event | section factors, corner ceilings, holds and warnings, gear times | learned again, never carried |
| Conditional | `--optimum-approach-grip-under 0.65` (helped here, level on the automatic Imola line); approach start 0.93 (0.95 tried here only) | check before carrying |

No corner or place is named in any option.

## Aiming inside where the car runs wide (written before driving, 2026-12-29, 18:40)

**Cause [measured offline].** In fast turns the car settles outside its line with the front tyres under their peak: 1.8 m at about 1,410 m and
1.5 m at about 3,040 m (front reading 0.7 to 0.9, little steering). The tracker reads its lookahead error from the body's heading, so sideslip times
a lookahead that grows with speed leaves a steady offset. The wide lift then takes the throttle: of about 1.3 s of full throttle eased a lap in
the control attempts, 0.8 s is this lift (1,300 to 1,500 m 0.26, 2,000 to 2,100 m 0.14, 3,000 to 3,100 m 0.37). Correcting the heading
everywhere was tried (`--optimum-track-sideslip`) and lost: it also took away the inside cuts in slow turns.

**Change.** `--optimum-line-fix 0.6` (`linefix.py`): after each practice lap, a 10 m stretch whose mean error outside the line in a turn was over
0.6 m has the tracker's target moved inward by 0.7 of the excess (at most 1.5 m, smoothed over 50 m). Only the target moves; heading, curvature,
speed plan, the wide lift and the learners still judge the intended line. Attempts load practice's moves. No place is named.

**Replayed [O]** on the day's control practice: it acts at 1,345 to 1,480 m (up to about 1 m), 3,010 to 3,085 m (up to 0.5 m), once at 2,060 m.

**Predicted.** Eased throttle in attempts falls from about 1.4 to about 0.9 s a lap; attempts 0.10 to 0.30 s faster than the same-day control.
**Could fail by:** the tighter path costing corner speed, or practice's lower ceiling at 1,410 m (0.972) staying in the plan. Three events: option,
control, option; **adopted** if both option events are under the control mean by 0.03 s and 3 standard errors, attempts clean.

**Result (2026-12-29, 19:30): rejected.** Attempts **1:25.08** (85.115, 85.064, 85.094, 85.047) against 1:24.45 in the same day's control: **0.63 s
slower** in all four, every practice and attempt lap clean. The second option event was cancelled and the second control stopped after its
practice: a gap this size in every attempt decides it (the written rule asked for both option events under the control).

**What happened [measured].** The target moved 1.50 m (the cap) at 1,325 to 1,480 m, 1.43 m at 3,000 to 3,095 m, and 0.3 to 0.5 m on either side
of the 2,030 m corner. The car did run less wide (at about 1,410 m, mean 0.97 to 0.46 m outside), so the first turn's lowest speed rose (37.7 to
38.9 m/s). But full throttle eased for slides rose from 0.46 to 0.98 s a lap, and the laps lost 0.19 s from 1,960 to 2,200 m, 0.10 s on the
straight after, and 0.23 s from 3,120 m to the line. The wide lift still cost 0.76 s (0.81 without).

**What it teaches.** Running wide on the way out is how this car keeps its rear: asking for more lock there, on the throttle, trades a lift for a
slide. The offset is not free error to be steered away. And the response is weak where the front is busy braking and turning. The option stays
off.

## More throttle out of slow corners where the tyres have it spare (written before driving, 2026-12-29, 19:50)

**Measured offline** over the day's 40 control attempt laps, full-throttle seconds a lap taken by each limit: **the unwind gate 4.39**, the slide
easing 1.24, the governor 0.24. At the slow exits it holds 0.27 to 0.75 throttle with the front reading 0.7 to 0.86 and the rear 0.8 to 0.93,
and the car runs about 1 m/s under its plan there. Its allowance for spare grip (`--optimum-unwind-grip`, K25) is none at a reading of 0.6
and all at **1.0**, a value set at Imola, where adding the allowance was worth 0.22 s. A reading of 0.85 already leaves the tyre well short of
its peak (cornering force per load 1.31 of 1.6).

**Change.** `--optimum-unwind-grip 0.85`, and 0.75 as the second point, in attempts only: the same practice for all.

**Predicted.** 0.85 is 0.05 to 0.20 s faster than 1.0; 0.75 is faster still or shows the limit (slides, the slide easing taking it back, or a
wide lift). **Could fail by:** the extra throttle unloading the front and running wide, or rear slides that the easing then cuts. One block: one
practice, six attempts (1.0, 0.85, 0.75, 0.75, 0.85, 1.0). A value goes to a **confirming block** if its two attempts average at least 0.03 s
and 3 standard errors under the two at 1.0 with every lap clean; adopted only if the confirmation says the same.

**Result (block 20261229_195541, 21:05): no value passes.** Attempt bests: 1.0 84.737 and 84.507 (mean **84.622**), 0.85 84.408 and 84.493
(**84.451**, -0.17 s, 1.4 standard errors), 0.75 84.525 and 84.627 (**84.576**, -0.05 s, 0.4). All practice and attempt laps clean, no wall touch.
Neither value goes to a confirming block.

**By stretch [measured]** (6 flying attempt laps a setting): the gain is real where it was predicted and is given back elsewhere.

- Slow exits: from 300 to 650 m and from 1,550 to 1,800 m every 0.85 and 0.75 lap is faster than every 1.0 lap (-0.07 and -0.08 s at 0.85,
  -0.11 and -0.10 s at 0.75). The car is on or inside its line there, and no throttle is eased.
- Fast turns: at about 2,030 and 3,050 m (37 and 45 m/s) the car is already 1 to 2 m outside its line; more throttle takes it further out
  (most outside 1.00 to 1.30 m and 1.50 to 1.93 m, 1.0 to 0.75), and the easing takes the throttle back (eased 0.09 to 0.36 s and 0.46 to
  0.77 s a lap).

### The lower level only while the car is on its line (written before driving, 2026-12-29, 21:20)

**Change.** `--optimum-unwind-grip-inside 0.75`, with `--optimum-unwind-grip` left at 1.0: all the spare throttle is allowed at a grip reading
of 0.75 while the car is on or inside its line, rising back to 1.0 as it is, or in half a second would be, 0.5 m outside it. A rule on the car's
own state; no place and no speed is named. Attempts only.

**Replayed [O]** on 16 logged control laps (mean share of the spare throttle while the gate binds, 1.0 alone against the new rule): 400 m 0.38 to
0.74, 900 m 0.51 to 0.85, 1,600 m 0.52 to 0.91; 1,300 to 1,400 m 0.35 to 0.44 and 0.59 to 0.65; 3,000 m 0.42 both. About 2,000 m it also rises
(0.42 to 0.79), where the reduced levels lost: the car starts inside there and drifts out.

**Predicted.** 0.10 to 0.20 s faster than without it. **Could fail by:** 2,030 m running wide before the rule reacts, or a throttle drop when
the car crosses its line. One block: one practice, ten attempts, five each, in the order off on on off off on on off off on. The spread between
two attempts of one setting was about 0.11 s in the screen, so five each can show a gain of about 0.2 s, not less. **Confirming block** if the
five with it average at least 0.03 s and 3 standard errors under the five without, every lap clean; adopted only if the confirmation agrees.

**Result (block 20261229_211849, 23:00): does not pass.** Attempt bests: without 84.506, 84.511, 84.544, 84.539, 84.540 (mean **84.528**);
with it 84.458, 84.549, 84.588, **84.300**, 84.459 (**84.471**): -0.06 s at 1.1 standard errors. Every lap clean. Over all flying laps (15 a
side) 84.677 against 84.584. The 84.30 is the best lap of the mission so far (20261229_222657 lap 4, with the rule).

**Why [measured].** The slow exits gained as predicted (300 to 650 m -0.06 s, 1,550 to 1,800 m -0.10 s, every lap) and 3,050 m was left alone,
but the failure written down happened: at about 2,030 m the car is inside its line when the throttle comes, drifts out, and the easing takes it
back (0.12 to 0.40 s a lap), so 1,960 to 2,500 m lost 0.13 s. There the gate's cap is the better throttle. What the car does now does not say
which corner takes early throttle; the stretch times do, and clearly (a slow exit's six laps at one setting do not overlap the six at the other).

### Early exit throttle, kept only where the car does not take it back (written before driving, 2026-12-29, 23:05)

**Change.** `--optimum-early-throttle 0.75` (`EarlyThrottle`): from the second flying lap every corner region starts with all the spare exit
throttle already at a grip reading of 0.75. After a pass of a region in which this added more than 0.1 full-throttle seconds and the easing
took back more than 0.2, the region returns to the usual level (1.0) for the rest of the session. Regions come from the plan's corners; no
place, speed or track value is named. It learns in the attempt itself, so practice is unchanged. It replaces the on-line rule above (not used).

**Replayed [O]** on nine logged runs driven with a lower level: from lap 2 it returns the same three regions in every run (about 1,400, 2,030
and 3,050 m, the three fast turns, on lap 2) and never a slow corner. (Judged from the warm-up lap it also returned the first region, where
cold tyres are eased anyway.)

**Predicted.** 0.10 to 0.20 s faster than without it on the best lap (the slow-exit gain, -0.17 to -0.21 s by stretch in the runs above; the
three fast turns cost once, on the second flying lap, and nothing after). **Could fail by:** the gain at a slow exit turning into a slide on a
later lap that the learner does not see in time, or region returns that differ from the replay in the car. One block: one practice, ten
attempts, five each, in the order off on on off off on on off off on. **Confirming block** if the five with it average at least 0.03 s and 3
standard errors under the five without, every lap clean; adopted only if the confirmation agrees.

**Result [M]** (block 20261229_231634, all ten attempts completed, every lap clean, no impacts, no track-limit counts). Best laps without:
1:24.778, 1:24.799, 1:24.797, 1:24.742, 1:24.784 (mean 1:24.780). With: 1:24.506, 1:24.586, 1:24.636, 1:24.641, 1:24.504 (mean 1:24.575).
**-0.205 s, standard error 0.032 (6.5 SE): the screen passes.** In all five attempts with it the car returned the three regions of the replay
(about 1,400, 2,030 and 3,050 m), on the second flying lap, and no other. Gain by stretch over flying laps 2-4: 300-650 m -0.12 s, 1550-1800 m
-0.11 s; 3120-3400 m still +0.07 s (the easing there stays 0.09 s a lap higher than without).

**Read with care.** The arm without it was 0.15 to 0.25 s slower in this event than in the two earlier events of the same day (1:24.53,
1:24.62), so the arm with it (1:24.58) is level with those events' arm without. The code path without the option is unchanged; the difference
is between events. The comparison inside the block is the one that counts, and the confirming block repeats it in a new event.

**Confirming block (written before driving, 2026-12-30, about 01:05).** Same options, a new practice, ten attempts, order reversed (with first).
Adopted only if the five with it again average at least 0.03 s and 3 standard errors under the five without, every lap clean. **Predicted:**
-0.10 to -0.20 s. **Could fail by:** this event's slow baseline having made the gain look larger than it is.

**Confirming block [M]** (20261230_011003, new practice, order reversed; all ten completed, every lap clean, no impacts, no track-limit
counts). Without: 1:24.751, 1:24.798, 1:24.764, 1:24.781, 1:24.785 (mean 1:24.776). With: 1:24.422, 1:24.499, 1:24.393, 1:24.581, 1:24.488
(mean 1:24.477). **-0.299 s, standard error 0.034 (8.8 SE): confirmed.** The car returned regions 1,400 and 3,050 m in all five and the
2,700 m region in four; **not the 2,030 m one**, which this practice's speeds did not send wide (no easing there). So the learner followed
the car, not the replay's list.

**The slower arm without it, explained as far as it can be.** Its code path is unchanged apart from a flag being stored. Each practice draws
its own random speed trials, so the learned factors differ between events (here two sections ended 0.01 to 0.03 higher than in the two
earlier events); the arm without it lost a few hundredths in several stretches against the on-line block's. Within an event the comparison
holds (0.20 and 0.30 s); across events the arm with it (1:24.58, 1:24.48) is only 0.05 to 0.15 s under the best earlier arms without it
(1:24.53, 1:24.62).

### Imola check of the early-throttle learner (written before driving, 2026-12-30, 02:55)

Rule 4: the change stays in the settings only if it also holds at Imola. One practice of plain `optimum-m1` (the change does not act in
practice), then `optimum-q2` attempts, old (A) and old plus `--optimum-early-throttle 0.75` (B), four each in the order A B B A B A A B (the
rule asks two of each; four narrow the judgement). **Pass:** B's mean best lap at most 0.08 s slower than A's, every B attempt clean and
under 1:45.593. **Predicted:** -0.15 to 0.00 s. **Could fail by:** `--optimum-unwind-grip 0.85` everywhere (L.74) lost 0.5 s at Imola, mostly
in one slow corner; if the loss there does not show as eased throttle, the learner will not take that corner back.

**Result [M]** (block 20261230_030456, 03:05 to 04:32; all eight completed, every lap clean, no track-limit counts; impacts counted in both
arms). Best laps (game time) without: 1:44.916, 1:44.831, 1:44.833, 1:44.984 (mean 1:44.891). With: 1:44.958, 1:44.991, 1:44.977, 1:44.942
(mean 1:44.967). **+0.076 s, standard error 0.038: passes the rule (limit 0.08), by 0.004 s**, so within the limit and not shown to be within
it. The prediction (-0.15 to 0.00) missed. **The learning costs on the first fast lap:** 1:45.624 against 1:45.115 (+0.51 s); in every attempt
the car returned four corner regions on that lap, after the easing had taken back 0.2 to 0.7 s in each (1.5 s in one). The second fast lap
still loses 0.09 s between 3,000 and 3,500 m and 0.03 s between 500 and 1,000 m, where less is taken back than the 0.2 s that returns a region.

**Adopted for Passport attempts** (rule 4): `--optimum-early-throttle 0.75` joins the attempt settings in the plan; practice unchanged. **Not
added to the Imola drivers,** where it costs. Best Oschersleben lap driven with it: **1:24.39** (20261230_020136), 0.67 s from #33's qualifying
1:23.728. It is not general evidence of speed: one track gains 0.2 to 0.3 s, the other loses 0.08.

## What is left after the early-throttle learner (2026-12-30, 04:37; offline, 30 flying laps with it)

- **Braking is not idle [measured].** The brake is on 21.2 s of a 84.6 s lap, but the speed falls with it (3.4 m/s2 at a light pedal to 12.9 at
  a full one); only 0.7 s a lap has the brake on with the speed falling by under 3 m/s2.
- **Neither pedal, 2.8 s a lap [measured]:** at 1,300 to 1,500 and 3,000 to 3,100 m the running-wide lift holds the throttle at zero while the
  car is under its planned speed. Known; aiming inside (0.63 s slower) and a later lift (0.07 s slower) did not turn it into time.
- **Gate still binding:** about 400 m (0.5 s a lap of full throttle, front grip reading 0.67) and 900 m. A lower level would gain little here and
  probably fail the Imola check, which 0.75 passed by 0.004 s.
- **Line:** the third line round measured nothing faster. **Braking limit:** above 13.0 m/s2 was rejected three times at Imola.

**So:** no untried change with evidence behind it that could close the 0.66 s to #33's 1:23.728. Closing it needs a new mechanism, not a setting.

## Line probe with three levels (written before driving, 2026-12-30, 04:46)

**Why.** The line at Oschersleben came from the car model and from swapping whole sections; no one has asked whether a corner's entry, apex or
exit would be faster 0.4 m to one side. The Imola trials (K39) drove only mirrored shifts, inward or outward, could not see what leaving the
line costs, and their chosen set was 0.3 s slower. This probe drives three levels, the line itself among them, so each place's time is fitted as
a curve; and a chosen set is driven against the line before anything is believed.

**Design.** One practice (current settings), then seven sessions of 8 flying laps with the adopted attempt settings and `--optimum-line-trial
101..107 --optimum-line-trial-three 0.4`: ten corners, three places each, every three laps each level once, laps 3 to 8 used (42), laps with an
off-track left out. A place is shifted only if a level is faster than the line by at least 2.5 standard errors (60 such tests: under one false
pick expected). **Then, if any is chosen:** a block with the line and the line with the chosen shifts (`--optimum-line-shift`), five attempts
each; the shifted line is kept only if at least 0.03 s and 3 standard errors faster, every lap clean.

**Predicted.** None to three places chosen; the chosen set 0.00 to 0.10 s faster; most likely nothing. **Could fail by:** an off-track where a
shift meets the inside of a corner (about 955 m gave trouble with other lines), or shifts that pay alone and not together.

**Run note (05:45).** The first event (block 20261230_045529) drove the practice and seeds 101 and 102, every lap counted clean; leaving the
second session failed in the menus (the step to the main menu was not recognised), so the runner stopped with the game open. The game was
closed by the navigator's own exit and the game folder restored. Seeds 103 to 107 follow in a second event; each session has its own offset in
the fit, so the split costs nothing but the second practice.

**Result (07:30).** Seeds 103 to 107 driven (block 20261230_055607). 40 laps in the fit: laps 3 to 8 of seven sessions, without the two laps
that left the road (seeds 103 and 105, lap 8; the first ended its session). Nine places chosen, summed 0.370 s if the effects add up:

| Corner (about, m) | Place and side | Against the line, s (standard error) |
|---|---|---|
| 905 | entry inside, apex inside | -0.011 (0.002), -0.014 (0.002) |
| 1410 | entry inside, apex inside, exit outside | -0.008 (0.002), -0.011 (0.001), -0.007 (0.002) |
| 1625 | entry inside, apex inside | -0.020 (0.007), -0.029 (0.007) |
| 2030 | exit inside | -0.241 (0.080) |
| 3000 | apex inside | -0.028 (0.007) |

The prediction (none to three places) was wrong in the number. The 2030 m exit is not believable at its size: the 1780 to 2545 m stretch has
slow outliers (two last laps, both on the line's own level there, 0.4 and 0.7 s slow), which inflate both of its sides against the line; inside
against outside differs by about 0.06 s. Without it the other eight sum to 0.128 s. The set is confirmed or refused whole, as written.

**A fault found before the confirmation:** `--optimum-line-shift` also scaled the planned speeds by the shifted line's curvature, which the
probe never did. The shift file now records that its speeds are left alone (commit 2390866).

**Confirmation (written before driving, 07:30).** One practice, then ten attempts of 4 laps, line (A) and nine shifts (B) in the order
A B B A A B B A A B, adopted attempt settings, `--optimum-line-shift shifts_three_20261230.json` for B. Judged on each attempt's best clean
lap: B is kept only if at least 0.03 s and 3 standard errors faster and every B lap is clean. **Predicted:** B 0.05 to 0.20 s faster, under the
0.370 s of the fit (places chosen because they measured fast overstate). **Could fail by:** an off-track (the probe had two in 49 trial laps),
or shifts that pay alone and not together.

**Confirmation, first event (09:22; block 20261230_073929).** All 40 laps clean. Best clean lap of each attempt:

| Arm | Attempts, s | Mean |
|---|---|---|
| A, the line | 84.308, 84.283, 84.535, 84.254, 84.324 | 84.341 |
| B, nine shifts | 84.201, 84.249, 84.280, 84.130, 84.275 | 84.227 |

B is 0.114 s faster, standard error 0.057 (2.0): more than 0.03 s, short of 3 standard errors. Every B attempt beat A's mean, and B's 84.130 is
the fastest lap driven at this track so far (1:24.13; 0.40 s from the 1:23.728 target), under settings not adopted.

**Extension (written before driving).** The pass rule of 2026-12-18 calls 1 to 3 standard errors undecided: add pairs. A second event, eight
attempts each, A B B A four times. Judged on both events together, each event's own mean taken out, since two practices differ: B is adopted if
the pooled difference is at least 0.03 s and 3 standard errors and every B lap of both events is clean; rejected under 1 standard error.
**Predicted:** pooled 0.05 to 0.12 s. **Could fail by:** the first event having flattered B, or an off-track.

## How fast the driver learns, from the records (2026-12-30, 11:02; offline)

`scripts/gtr2-learning-curve.py` (new): lap time by lap number, practices (50 L, ten laps) apart from attempts (15 L, after that practice).
Settings are pooled as driven, so this describes and compares nothing exactly. Medians, seconds:

| Line | Practice lap 1 | lap 3 | lap 5 | lap 10 | Attempt lap 1 | lap 2 | lap 3 |
|---|---|---|---|---|---|---|---|
| Oschersleben, line_kept2 (37 practices, 164 attempts) | 89.87 | 88.31 | 86.77 | 85.21 | 85.70 | 84.85 | 84.71 |
| Oschersleben, automatic line as first brought (29, 81) | 91.08 | 89.50 | 88.31 | 86.91 | 87.55 | 87.08 | 86.94 |
| Imola, automatic line with the approach ceiling (12, 44) | 114.99 | 113.15 | 111.68 | 110.04 | 109.82 | 109.22 | 109.22 |
| Imola, the built line, no ceiling (88, 211) | 108.33 | 106.67 | 106.47 | 106.20 | 106.91 | 105.67 | 105.54 |

- **On a line never driven, the first practice lap is 3.5 to 5 s slower than the first lap of an attempt after practice, and ten laps do not
  finish the climb.** With a known plan (the last row) the same gap is about 1.4 s, so that much is fuel and cold tyres, and gone by lap 3; the
  rest is the approach ceiling (every corner starts at 0.93 of the plan and climbs 1.5 % a clean lap). Learning speed on an unfamiliar track is
  mostly the ceiling's caution (inferred: no practice without the ceiling was compared here).
- Earlier attempts to hurry it failed for their own reasons (start 0.95: the section factors froze lower; a larger step on one pass's
  evidence, change 15: off at 1,380 m). What neither had is a reason to believe a corner has margin before driving it faster.

## Which corners take early throttle: a rule tried across tracks (2026-12-30, 11:02; offline)

From 28 attempts (20 at Oschersleben, 8 at Imola, half with `--optimum-early-throttle 0.75`): each corner's state on the laps without it,
against whether the learner took it back on the laps with it. 18 corners; no track name, distance or learned factor among the measures.

- **Corner speed and gear separate them on both tracks** (rank correlation with the share of attempts that revoked: speed +0.82 and +0.68,
  gear +0.85 and +0.75). Grip readings, sideslip, steering unwind and the curvature ahead do not.
- At Oschersleben the gain sits in two slow corners (445 and 1,625 m, planned 26 and 25 m/s, 0.12 s each); the corners that took it back
  gained nothing. At Imola three corners take it back (planned 44, 33 and 35 m/s), costing 0.07, 0.07 and 0.16 s on the first pass with it.
- **Rule chosen on Oschersleben alone:** no early throttle in a corner whose planned minimum is 29 m/s or more (between the fastest corner
  that gained, 26.1, and the slowest that took it back, 30.1). Applied unchanged to Imola it blocks all three revoked corners above, and
  gives up one corner that gained 0.02 s. It misses one Imola corner (the last, 23 m/s, revoked), and the 3,140 m chicane loses 0.12 s with
  early throttle without being revoked, by this rule or the learner.
- **Limits.** One car, two tracks, 18 corners; both tracks were looked at before the threshold was written down, so the Imola figures are not
  an independent test. Why speed matters is not shown (inferred: at speed the exit is front-limited and the car runs wide).

**Test (written before the option is built).** `--optimum-early-throttle-below 29`: corners with a planned minimum of 29 m/s or more start as
taken back; the learner acts on the rest as now. Imola first, plain m1 practice, q2 attempts off (A), early throttle (B), early throttle
below 29 (C), four of each. **Predicted:** C's first early lap (the second flying lap) 0.2 s or more faster than B's and within 0.1 s of A's;
best laps of C within 0.05 s of B's. Then Oschersleben, B against C: same best lap, fewer revocations. **Adopted** as the attempts' setting
if C is not slower than B on the best lap by more than 0.03 s and its second lap is faster; all laps clean.

## What the line probe's picks have in common (2026-12-30, 11:02; offline)

- Eight of the nine moves are towards the inside at a corner's entry or apex, with the speeds unchanged: a shorter path at the same speed. A
  0.4 m move through a slow corner saves about 0.6 m of road, 0.02 s, which is the size measured. So the builder left road unused where the
  car was not at its limit; it says nothing yet about a tighter line at higher speeds.
- The reader now also fits each stretch with laps far off the rest counted for little (`gtr2-line-trial.py`, printed beside the plain fit).
  The 2,030 m exit falls from -0.241 (0.080) to -0.127 (0.056), under the 2.5 standard errors a pick needs; the other eight picks do not
  change. The confirmation under way keeps the nine as written; the robust reading is the one to use next time.

## Line shifts adopted (2026-12-30, 12:04)

The extension (block 20261230_093151): 16 attempts, all 64 laps clean.

| Best clean lap, s | Line (A) | Nine shifts (B) | B - A | standard errors |
|---|---|---|---|---|
| First event, 5 attempts a side | 84.341 | 84.227 | -0.114 | 2.0 |
| Second event, 8 attempts a side | 84.275 | 84.167 | -0.109 | 4.4 |
| Both, each event's own mean taken out | | | **-0.111** | **4.3** (error 0.026) |

Passes the rule written before driving (at least 0.03 s, 3 standard errors, every B lap clean): **adopted** for Passport attempts on
Oschersleben. Predicted 0.05 to 0.12 pooled. All 8 B attempts of the second event were under the A mean. Fastest lap **1:24.07** (84.072), 0.34 s
from the 1:23.728 target and 0.53 s from pole. Which of the nine moves earn the time is not measured: the set was tested whole, and the
2,030 m exit is doubtful on the robust fit.

## Early throttle below 29 m/s: the Imola test (2026-12-30, 14:19; tested)

Block 20261230_121626: one plain m1 practice, 12 q2 attempts of 3 flying laps, four per arm, all 36 attempt laps clean.

| Imola | Off (A) | Early throttle (B) | Early below 29 (C) |
|---|---|---|---|
| Best lap, mean of 4 | 1:44.99 | 1:44.95 | 1:44.97 |
| Second flying lap (first with early throttle) | 1:45.83 (1:45.22 without one slide) | 1:45.41 | 1:45.23 |
| Corners taken back | - | regions 1, 2 and 4, in all four | none |

- C against B: best lap +0.017 s (error 0.054); second lap -0.179 s (error 0.098, 1.8 standard errors).
- Predictions: second lap 0.2 s faster than B's, **just missed** (0.18); within 0.1 s of A's, held (0.02 without the slide lap); best lap within
  0.05 s of B's, held.
- The rule's blocked corners are the three the learner took back, so nothing was left to take back.
- Early throttle itself showed no gain or loss on the best lap at Imola here (B against A -0.03 s, 0.3 standard errors).
- One A lap (run 132716, lap 2) slid at the 3,140 m chicane and lost 2.8 s; early throttle was not on in that arm.

**Next, written before driving:** Oschersleben, B against C, four each, order B C C B C B B C, the adopted line shifts in both arms.
Predicted: best laps within 0.03 s; C takes back fewer corners; C's second lap not slower. Adopted by the rule above.

## Early throttle below 29 m/s: Oschersleben, and not adopted (2026-12-30, 15:57; tested)

Block 20261230_142951: one m1 practice, 8 attempts of 4 flying laps, four per arm, the line shifts in both; all 32 attempt laps clean.

| Oschersleben | Early throttle (B) | Early below 29 (C) |
|---|---|---|
| Best lap, mean of 4 | 1:24.28 | 1:24.32 |
| Second flying lap (first with early throttle) | 1:24.55 | 1:24.47 |
| Corners taken back | regions 2, 5 and 8, in all four | none |

- C against B: best lap **+0.042 s slower** (error 0.013, 3.1 standard errors); second lap -0.079 s (error 0.056, 1.4).
- Predictions: best laps within 0.03 s, **missed**; fewer corners taken back, held; second lap not slower, held.
- **Not adopted** (the rule allowed 0.03 s on the best lap). The option stays off and experimental.
- All of the best-lap difference is between 1,960 and 2,350 m, the 2,030 m corner and its exit. Both arms ask the same speeds there and both
  end up without early throttle, yet on later laps B opens the throttle a little sooner (0.84 against 0.80 at 2,060 m) and carries 0.3 m/s more
  down the straight. Why is not established: it follows from B having tried early throttle there on its second lap, or from something this
  event's learners took from that try.
- The corners the rule gives up that B kept (regions 4, 6 and 7) showed no time difference either way.
- What stays: corner speed predicts which corners take early throttle back (three of three at each track), but refusing them beforehand saves
  only part of one lap (0.08 to 0.18 s) and can cost on the best lap.

## Why the first practice laps are slow, and whether another track's limits can help (2026-12-30, 16:01; offline)

Question (from the user's 2026-12-30 guidance): learning speed on an unfamiliar track. Method: per lap, time lost to the event's best attempt
lap, split by running a simple forward simulation (the car's drive fitted on that attempt lap) on the speeds the plan asked on each lap.
Scripts: `passport_scripts_20261229/gap_split.py` and `env_fit.py` (not published). Oschersleben: 8 events on `line_kept2`; Imola: 4 events on
the built line. Medians, seconds:

| Practice lap | Oschersleben: gap | of it, lower speeds asked | Imola: gap | of it, lower speeds asked |
|---|---|---|---|---|
| 1 | 6.1 | 6.2 | 3.6 | 4.0 |
| 3 | 4.5 | 4.2 | 2.0 | 2.4 |
| 5 | 2.7 | 2.6 | 1.6 | 1.8 |
| 10 | 1.0 | -0.1 | 1.5 | 1.5 |

- **The first laps' loss is the speed asked**, not the drive or the car's following of it (no longer only inferred). At Oschersleben every
  corner starts at 0.87 to 0.94 of what attempts later ask (one fast bend at 1.04) and climbs evenly by about the 1.5 % step; all are within
  2.3 % by lap 10. What is left at lap 10 is not asked speed (practice carries more fuel).
- At Imola the built line starts nearer (0.94 to 0.99) except two corners (1,480 m 0.91; the 3,140 m chicane 0.80, held all practice).
- The simulation is faster than the car (0.6 s a lap at Oschersleben, 2.9 s at Imola), so only differences between laps are used.

**Can limits measured on the other track give a better start?** A cornering envelope, lateral acceleration = a + b x speed squared, fitted on one
track's ten corners and applied to the other's line curvature:

- It is right on average (predicted over demonstrated 1.02 and 0.97) but scatters more than the line file's own speeds (0.069 and 0.066
  against 0.044 and 0.055), and overshoots badly where the limit is not cornering (1.22 at 1,410 m, 1.15 at the 3,140 m chicane).
- Start rules tried offline: raising a corner towards that envelope changes little at Oschersleben and nothing at Imola; raising every corner's
  start to 0.95 puts two Imola corners over what was ever driven, 0.97 puts six.
- **No rule to build.** How far a corner can climb differs by track (about 9 % at Oschersleben, 4 % at Imola) and neither the line nor another
  track's envelope says it beforehand. Faster learning has to come from better evidence on the laps being driven, not a higher start.
- Limits: ten corners a track, one car, curvature from the line rather than the driven path, no grade or camber.

## Second line probe, from the adopted moves (written before driving, 2026-12-30, 16:05)

**Why.** The one change of the day that made laps faster was the line probe (0.11 s). Eight of its nine picks moved inwards by the probe's whole
step, so those places may have room left, and the other 21 places were probed once with 40 laps. 0.34 s is left to 1:23.728.

**Design.** As the first probe (one practice, seven sessions of 8 flying laps, seeds 201 to 207, `--optimum-line-trial-three 0.4`), with the
adopted `--optimum-line-shift` in the sessions, so every level is taken from the adopted line. A place already moved 0.4 m can reach 0.8 m; the
0.3 m edge margin holds. Laps with an off-track left out. **A place is chosen from the robust fit** (`--robust`) at 2.5 standard errors or more
(the reading the first probe said to use next time). Fit: `gtr2-line-trial.py --path line_kept2.npz --three 0.4 --min-t 2.5 --robust --on
shifts_three_20261230.json --shifts shifts_round2_20261230.json`. **Then, if any is chosen:** the adopted line (A) against both sets together
(B), judged as the first confirmation (B at least 0.03 s and 3 standard errors faster, every lap clean; 1 to 3 standard errors: add pairs).

**Predicted.** One to five places; most of the first nine show no further gain. The confirmed set 0.00 to 0.08 s faster. **Could fail by:** an
off-track where 0.8 m inside meets a kerb (about 905 to 955 m, 1,625 m), or nothing left to find.

## Does a model of the car's steering response carry from one track to the other? (2026-12-30, 16:07; offline)

From the user's guidance (a model bank or residual prediction, offline first). Target: yaw rate 0.3 s ahead, from the state now and the steering
over those 0.3 s. Data: today's attempt laps, 36 at Imola and 32 at Oschersleben. Script `passport_scripts_20261229/resp_model.py` (not
published). A four-constant physics model (steering gain, understeer, grip limit, lag); a linear residual on 15 measured quantities; a bank of
27 variants of the physics model weighted by their recent error.

| Root-mean-square error, rad/s | Imola to Oschersleben | Oschersleben to Imola | Same track, other laps (Osch / Imola) |
|---|---|---|---|
| Hold the present rate | 0.138 | 0.154 | 0.137 / 0.156 |
| Physics model | 0.074 | 0.085 | 0.074 / 0.085 |
| with learned residual | 0.075 | 0.088 | 0.069 / 0.083 |
| Model bank | 0.073 | 0.083 | 0.072 / 0.085 |
| Bank with residual | 0.072 | 0.087 | 0.069 / 0.083 |

- **The plain physics model carries over completely**: trained on the other track it is as good as on its own.
- **The learned residual does not**: it helps 3 to 7 % on its own track and is nil or harmful (up to 4 % worse) on the other.
- **The bank adds 1 to 2 %** on the other track. Near the limit (cornering hard with the front grip reading low) errors are 0.09 to 0.14 rad/s and
  the bank helps as little.
- **Nothing to build into the driver from this.** A better prediction needs better inputs or a better physical term, not more learning on these.
- Limits: one car, linear residual, yaw rate only (not path error or speed), steering of the next 0.3 s taken as known.

## Do some practices teach the driver limits that others do not? (2026-12-30, 16:09; offline)

The last lap of each of the 8 latest Oschersleben practices, corner by corner: the lowest speed asked is within 1 % between practices almost
everywhere (worst single case 3 %, at 2,655 m in today's last practice). Over a lap the asked speeds differ by 0.14 to 0.42 s on a simple
forward simulation (`passport_scripts_20261229/holds.py`). That goes with the attempts' times (correlation 0.8), but settings were changed
between those events, so it is not evidence of cause. **So** no sign that one practice's chance teaches a false corner speed that another
avoids. A limit every practice shares cannot be seen this way; only driving faster there can show it.

## Second line probe: the result, and its confirmation (written before driving, 2026-12-30, 18:12)

**Result** (block 20261230_161523). Practice and seeds 201 to 207 driven; all 56 flying laps of the probe clean; 42 laps in the fit (laps 3 to 8),
none left out. Seven places chosen, 0.095 s a lap if the effects add up:

| Corner (about, m) | Place and side | Against the adopted line, s (standard error) | With the move, m inside |
|---|---|---|---|
| 445 | exit inside | -0.018 (0.004) | 0.4 (new) |
| 905 | entry inside, apex inside | -0.013 (0.002), -0.012 (0.002) | 0.8 |
| 1410 | entry inside | -0.009 (0.001) | 0.8 |
| 1625 | entry inside, apex inside | -0.012 (0.003), -0.016 (0.003) | 0.8 |
| 3000 | apex inside | -0.015 (0.005) | 0.8 |

The prediction (one to five places, most of the first nine with nothing more) was wrong: seven places, six of them places already moved once, so
those were not yet at their best. The 2,030 m exit, adopted on a doubtful reading, showed nothing more either way (its stretch is still too noisy
to read).

**Confirmation.** One practice, then sixteen attempts of 4 laps, the adopted line (A, `shifts_three_20261230.json`) against both probes together
(B, `shifts_round2_20261230.json`), A B B A four times, adopted attempt settings. Script `passport_scripts_20261229/confirm_round2.sh`. Judged on
each attempt's best clean lap: B is adopted if at least 0.03 s and 3 standard errors faster and every B lap is clean; 1 to 3 standard errors:
add pairs; under 1: rejected. **Predicted:** B 0.02 to 0.08 s faster. **Could fail by:** shifts that pay alone and not together, or an off-track
where 0.8 m inside meets a kerb (the probe drove each of these places there, singly and in mixtures, without one).

**Confirmation, first event (20:54; block 20261230_182235).** All 64 laps of the 16 attempts clean.

| Best clean lap, s | Adopted line (A) | Both probes (B) | B - A | standard errors |
|---|---|---|---|---|
| Mean of 8 attempts a side | 84.334 | 84.279 | -0.055 (error 0.031) | 1.8 |

Undecided: more than 0.03 s, short of 3 standard errors. B's fastest lap 84.218, A's 84.274; neither beat the day's 84.072.

**Extension (written before driving).** As after the first confirmation: a second event of the same design, A B B A four times, judged on both
events together with each event's own mean taken out; B is adopted if the pooled difference is at least 0.03 s and 3 standard errors and every B
lap of both events is clean; rejected under 1 standard error. Between 1 and 3 after this: **not adopted**, and no third event, since a gain that
32 attempts cannot show is too small to matter beside 0.34 s. **Predicted:** pooled 0.02 to 0.07 s; more likely than not left undecided.

**Where the first event's difference lies** (flying laps 2 to 4, B - A by stretch, noted before the extension ran). The five stretches that hold
a changed place gain 0.080 s together, each by 4 standard errors or more: 335-795 m -0.012, 795-1300 -0.021, 1300-1515 -0.007, 1515-1780 -0.028,
2890-3105 -0.012. The last stretch, unchanged, loses 0.050 (error 0.025), nearly all at 3200-3350 m, the exit of the last slow corner; B arrives
0.45 m/s faster at 3105 m and leaves that corner 0.2 m/s slower. So the lap-time verdict is noisy mostly because of one corner, and the deeper
3000 m apex may cost there (the probe's laps cannot tell: ±0.06 s). The rule above is unchanged. **If the loss at 3200-3350 m repeats** in the
extension (B slower there by 0.02 s or more), the next thing tested is B without the 3000 m apex move.

## Line shifts, second round, adopted (23:36; tested)

The extension (block 20261230_210437): 16 attempts, all 64 laps clean.

| Best clean lap, s | Adopted line (A) | Both probes (B) | B - A | standard errors |
|---|---|---|---|---|
| First event, 8 attempts a side | 84.334 | 84.279 | -0.055 | 1.8 |
| Second event, 8 attempts a side | 84.283 | 84.189 | -0.094 | 3.0 |
| Both, each event's own mean taken out | | | **-0.075** | **3.5** (error 0.021) |

Passes the rule written before driving (at least 0.03 s, 3 standard errors, every B lap of both events clean): **adopted** for Passport attempts
on Oschersleben (`shifts_round2_20261230.json`). Predicted 0.02 to 0.07 pooled and more likely undecided: wrong on both counts, by a little.

- **The loss at the last slow corner did not repeat** (3200-3350 m: B -0.009 in the extension, +0.038 in the first event), so the 3000 m apex move
  stays and the test noted for it is not run. The changed stretches gain 0.076 s in the extension, 0.080 in the first event; B again arrives
  faster at 3105 m (+0.26 m/s).
- Fastest lap of these two events 1:24.12; the day's best stays 1:24.07.
- **The stretch times show a line change far more sharply than the best lap does**: each changed stretch was clear at 4 standard errors or more
  after eight attempts a side, the whole lap not after sixteen, because the last slow corner alone varies by 0.02 s (standard error of the
  difference). The pass rule stays on the lap; the stretches are for choosing what to test.

## The time learner is silent wherever the approach ceiling is on (2026-12-30, 23:42; offline, all logged practices)

| Practices with the time learner | Corner readings got | Step-backs for a slide |
|---|---|---|
| Oschersleben, approach ceiling (70) | 71 of 2,218 (3 %) | 138 |
| Imola, approach ceiling (12) | 13 of 360 (4 %) | 8 |
| Oschersleben, no ceiling (8) | 174 of 225 (77 %) | 16 |
| Imola, no ceiling (62) | 1,596 of 1,790 (89 %) | 97 |

- **Cause [inferred from the code and these counts]:** a corner whose plan the ceiling holds back is "not driven as asked", so its pair is not
  timed (`holdback.py`); the faster lap of a pair is by construction over what was last driven. A slide in such a corner still steps it down and
  closes its faster side.
- **So on a new track the one learner that judges by time almost never raises a corner**, and attempts ask at most 0.7 % over what practice
  drove. The speed left in each corner is therefore not known from anything recorded: a limit every practice shares cannot be seen in practices.
- The step-backs' effect on attempts is likely small (the ceiling binds there, not the multiplier: inferred). Not changed.

## Speed probe: what is each corner's speed worth? (written before driving, 2026-12-30, 23:42)

**Why.** 0.34 s to the 1:23.728 target, and line moves are giving less (0.11, then 0.075 s). Attempts are capped at what practice drove.

**Design.** `--optimum-speed-probe SEED 0.015`: from the third flying lap each of the ten corner regions is asked 1.5 % less, as planned, or
1.5 % more, after every ceiling; every three laps each level once, drawn from the seed. One practice (current settings), seven sessions of 8 flying
laps, seeds 301 to 307, the adopted attempt settings and line (`shifts_round2_20261230.json`). Read with `gtr2-line-trial.py --speed 0.015
--robust`: per corner, its own region's time and the next one's, and the lowest speed the car reached at each level.

**Rule.** A corner **has room** if +1.5 % is faster by 2.5 standard errors or more and the car did go faster there; it is **over** if -1.5 % is.
This is a diagnosis: no per-corner speed factors are stored or adopted (no stored speed maps). For a corner with room, the practice logs are then
read for which learner held it, and any change is a general, event-scoped rule with its own test.

**Predicted.** Two to four corners with room, among those whose practice ceiling ended low (445, 1,410 and 3,215 m); in several corners the car
will not drive what is asked. **Could fail by:** off-tracks at +1.5 % (those laps are left out; a session ends at three), or stretches too noisy
to read (1,890 to 2,450 m was, in the line probes).

## Does physics predict what the line probes measured? (2026-12-31, 00:25; offline)

The user's question (guidance, section 9). For each of the 30 places, the time of a 0.4 m move inward minus outward, halved: measured by each
probe (robust fit), against path length alone at the speed the car held. 42 of the 60 readings are read to better than 0.012 s.
Script `passport_scripts_20261229/geom_line.py`, `geom_line2.py` (not published).

- **The two probes agree** place by place (e.g. 905 m entry -0.0108 and -0.0101; 1,410 m exit +0.0054 and +0.0037).
- **Path length gets the direction right at 26 of 29** places measured beyond two standard errors (correlation 0.50; the measured value is 0.8 of
  the geometric one). Adding the change in cornering demand, on the throttle or off it, does not improve a fit that leaves one corner out.
- **Apexes:** every apex reading is faster inward (14 of 14, -0.007 to -0.033 s). **Exits** gain less than their path length says (905 m: -0.002
  against -0.012; 1,410 m: a loss).
- **The line leaves road unused inside:** at the slowest point the inside room is 0.9 to 7 m on the Oschersleben line (7 m at 445 m, 5.5 m at
  1,625 m), against 0.5 to 2 m at eight of the ten corners of Imola's line.
- **So [inferred, not tested]:** an automatic line could be improved before anyone drives it by moving each corner's entry and apex about 0.4 m
  inward where there is room. That is a rule learned on one track from data taken there; **it is not evidence until it is driven on another
  one** (Imola's automatic line), with a rule written first. Whole-lap model lines have lost on the road before (L.69, L.71, L.76), so the move
  stays small.

**Run note (00:42).** The first event (block 20261230_235254) drove the practice and seeds 301 and 302, all 16 flying laps clean; leaving
the second session failed in the menus (stopped at the confirmation back to the main menu, as in the first line probe), so the runner stopped with
the game open. Closed by the navigator's own exit, game folder restored. The lap check now tries that one step again. Seeds 303 to 307 follow in a
second event; each session has its own offset in the fit.

## The simulator's prediction of the speed probe (written 2026-12-31, 00:44, before any probe data were read)

The closed-loop harness (`yaw="horizon"`, feedforward 1.9, the line with both probes' shifts, the speed asked in a current attempt), each corner
region asked 1.5 % more or less, one flying lap. It does not hold the driver's gates, easing or gears, and its car model is Imola's. A test of
whether it can serve as a reference governor (admit a faster request when the predicted path error does not grow).

| Corner (m) | +1.5 %: own and next region, s | -1.5 %, s | lowest speed +/-, m/s | +1.5 %: change of largest path error, m |
|---|---|---|---|---|
| 445 | -0.080 | +0.090 | +0.02 / -0.12 | +0.02 |
| 905 | -0.030 | +0.030 | -0.05 / +0.01 | +0.66 |
| 1410 | -0.020 | +0.040 | +0.37 / -0.42 | +1.02 |
| 1625 | -0.060 | +0.070 | +0.07 / -0.13 | +0.00 |
| 1890 | -0.030 | +0.040 | +0.59 / -0.51 | +0.04 |
| 2030 | -0.050 | +0.070 | +0.48 / -0.45 | +0.48 |
| 2655 | -0.070 | +0.060 | +0.53 / -0.48 | -0.08 |
| 2745 | -0.050 | +0.050 | +0.48 / -0.49 | -0.03 |
| 3000 | -0.030 | +0.040 | +0.59 / -0.57 | +0.48 |
| 3215 | -0.070 | +0.080 | +0.41 / -0.22 | -0.03 |

- **Time:** every corner is predicted faster at +1.5 % (0.02 to 0.08 s) and slower at -1.5 %.
- **Path:** running clearly wider at +1.5 % is predicted at 905, 1,410, 2,030 and 3,000 m (+0.5 to +1.0 m); elsewhere none. **So the governor
  would admit 445, 1,625, 1,890, 2,655, 2,745 and 3,215 m** and refuse the other four.
- **Judged against the probe:** sign and size of the time per corner; whether the four refused corners show wide running, easing or off-tracks
  at +1.5 %.

## Speed probe: result (read 2026-12-31, 02:30; tested in attempts)

**Runs.** Seeds 301 to 307 (two events; the first stopped on a menu failure after 302). 41 whole flying laps in the fit. One incident: seed 305,
lap 8, two off-tracks at the 445 m corner with that corner asked +1.5 %; the run stopped there and that lap is left out. Every other lap clean.

**Errors of the reader.** Patterns that were never driven exceed 2.5 of its standard errors 6 % of the time (nominal 1.2 %), and several "far"
effects are causally impossible (a later corner on an earlier region). So the judgement below uses a randomisation test as the probe was drawn
(one corner's two labels swapped by chance within each three-lap block; `speed_rand.py`). No carry from the last corner into the next lap
(+0.002 and +0.008 s, se 0.007).

| Corner (m) | +1.5 %: own and next region, s (p) | -1.5 %, s (p) | lowest speed -/planned/+, m/s | asked at planned, m/s |
|---|---|---|---|---|
| 445 | **-0.064** (0.003) | +0.175 (0.001) | 25.99 / 26.02 / 25.77 | 26.62 |
| 905 | -0.009 (0.53) | +0.115 (0.002) | 25.36 / 25.45 / 24.07 | 26.12 |
| 1410 | **-0.041** (0.002) | +0.046 (0.004) | 42.81 / 43.18 / 43.24 | 43.71 |
| 1625 | **-0.068** (0.003) | +0.105 (0.001) | 25.00 / 25.31 / 25.33 | 25.77 |
| 1890 | +0.004 (0.85) | +0.141 (0.002) | 39.83 / 40.36 / 40.88 | 40.70 |
| 2030 | +0.057 (0.011) | **-0.074** (0.003) | 35.18 / 35.69 / 36.15 | 36.42 |
| 2655 | +0.008 (0.18) | +0.042 (0.004) | 33.39 / 34.08 / 33.80 | 34.57 |
| 2745 | -0.010 (0.23) | +0.013 (0.029) | 31.38 / 31.84 / 32.17 | 32.48 |
| 3000 | -0.018 (0.73) | +0.028 (0.64) | 44.60 / 44.07 / 43.64 | 46.10 |
| 3215 | -0.081 (0.29) | +0.017 (0.53) | 23.42 / 23.46 / 23.51 | 24.93 |

**By the rule.**

- **Room (time):** 445, 1,410 and 1,625 m. **The second condition ("the car did go faster there") is weak or not met:** the lowest speed did not
  rise at 445 (-0.25 m/s) and rose little at 1,410 (+0.06) and 1,625 (+0.02). The time comes from braking less or later (brake time -0.05 to
  -0.28 s), not from a faster corner.
- **Over:** 2,030 m. Asked 1.5 % less it is 0.074 s faster (exit +0.26 m/s): a slower way in, a faster way out.
- **The car does not drive what is asked** at the slowest points: 0.4 to 1.5 m/s under. At 905 and 2,655 m, +1.5 % ran it wide and the throttle
  easing took the gain back (eased 1.27 and 0.91 s).

**Predictions.** Two to four corners with room: three; 445 and 1,410 named, 1,625 not. The car not driving what is asked: yes. **The simulator
is not yet usable as a reference governor:** it predicted a gain at 2,030 m (measured a loss), would have refused 1,410 m (a clean gain) and
admitted 2,655 m (ran wide).

**Which learner held them.** The two practices' ceilings agree within 0.007 at every corner. The three corners with room are among the four
lowest (1,410: 0.974; 445: 1.013; 1,625: 1.015; 3,215: 1.016). 445 and 1,625 m hold grip warnings; what holds 1,410 m is not logged. 2,030 m was
held by the ceiling, and a held corner gives the time learner no reading in either direction, so nothing could lower it.

**What a practice could make of this (offline estimate, `speed_value.py`).** Each corner tried at -1.5 %, planned and +1.5 % on 2 or 3 laps
each, keeping the faster level if it beats planned by 0.02 s: about -0.23 to -0.25 s a lap with the next corner's interference, hardly ever
worse than now. **Optimistic:** the "truth" is taken from the same laps, and the 3,215 m value is noise. It does say the laps of one practice can
carry such a test.

## Practice speed test (built and written before driving, 2026-12-31, 02:45)

**Change (driver).** `--optimum-speed-test 0.015 5 0.02` (practice): flying laps 5 to 10 ask each corner region 1.5 % less, as planned or 1.5 % more,
after every ceiling, each level once in three laps. A region keeps a level that was quicker than as planned by more than 0.02 s over its own
stretch and the next, the lap's trend taken out; the faster level is refused where one of its laps slid (over 9 degrees) or left the track.
`--optimum-speed-trim` (attempts) applies what practice kept. The time learner takes nothing from test laps. Nothing names a track or a corner and
nothing outlives the event.

**Back-test (`backtest_test.py`, 11 real practices, the probe's effects added to their stretch times).** -0.20 s a lap if the effects are as
measured, -0.06 s if half (worse than now in 10 %). Fitting the neighbours' levels too gives the same. **The truth used is the probe's, so this is
optimistic.** (A first back-test drew a new pattern each lap and read a third of this; fixed.)

**Cost.** The time learner has only lap 4 before the test starts; at Oschersleben it was almost silent anyway (holds), elsewhere it is not.

**Event.** One practice with the test, then 16 attempts A B B A four times, 4 laps, 15 L: A = the adopted settings and line, B = the same with
`--optimum-speed-trim`. Both arms load the same practice, so the difference is the kept levels.

**Rule.** Judged on each attempt's best clean lap (game time). B faster than A by 0.03 s and 1 standard error or more: a second event with its own
practice, then pooled; adopt at 0.03 s and 3 standard errors with B no more off-tracks than A plus one. Under 1 standard error: not adopted, and
the levels kept are recorded to see why. B with two or more off-tracks above A: stop and reject. **Predicted:** practice keeps a level at four to
seven corners, 2,030 m slower among them in most events; B about 0.1 s faster.

## Practice speed test: result, not adopted (read 2026-12-31, 05:10)

Event `osch_stest` (block 20261231_024734). The test kept a level at eight corners (+1.5 % at 445, 905, 1625, 2655, 2745, 3000 and 3215 m, -1.5 % at
2030 m), no off-tracks in practice or attempts. Attempts 1 (A) and 14 (B) crashed in the lower-gear forecast on their first flying lap (fixed, commit
0677b7e), which leaves seven a side.

| Arm (best clean lap, game time) | mean | attempts |
|---|---|---|
| A, after the test practice, kept levels not applied | 1:24.68 | 7 |
| B, after the test practice, kept levels applied | 1:24.42 | 7 |
| The same driver after a normal practice (block 20261230_210437, arm B) | 1:24.18 | 8 |

B against A is 0.26 s and about 8 standard errors, which the written rule would send to a second event. **That comparison was the wrong one, and the
rule is mine:** A carries the test practice's cost. The test is not adopted and the second event is not run, since it would repeat the same
comparison. Rejecting needs no further proof; adopting would have.

**Why the practice is worse.** The approach ceiling certifies only what was driven, so on a lap where a corner is asked 1.5 % less it cannot rise. A
normal practice is still raising ceilings on its last lap (to 1.072 at one corner), so those laps are lost steps: final ceilings ended up to 0.03
under the three practices before it, which agree within 0.003. Arm A was asked 1.75 % less speed on average than the attempts of the last normal
practice. The kept levels give most of it back and no more.

**Kept from it.** In a ten-lap practice every lap the learner spends on something else costs a ceiling step: judge an experiment made during practice
against a normal practice, not only against itself. The test may still fit a long practice, where the ceilings have converged (untested).
**Predicted:** levels at four to seven corners and B about 0.1 s faster than A; got eight and 0.26 s, and did not foresee the cost.

## A line rule carried to the other track: entry and apex inward (written before driving, 2026-12-31, 05:14)

**Why.** Two line probes on Oschersleben agreed: every apex measured was faster 0.4 m further inside, and path length alone got the direction right
at 26 of 29 places. That came from one track's data, so it is only a guess until it holds on another.

**Change (line).** Every corner's entry and apex 0.4 m towards the inside, clipped where less than 0.3 m of room is left, on Imola's automatic line
(`imola_book`). No speed is changed and nothing names a corner. Offline: 4.0 m shorter, 0.14 s at the planned speeds, no corner's peak curvature
up by more than 0.5 %.

**Event.** One practice on the line as built (10 laps, settings of the last automatic-line events), then 16 attempts A B B A four times, driver q2,
3 laps, 14 L: A = the line as built, B = the same line moved. Script `passport_scripts_20261229/imola_inward.sh`.

**Rule.** Judged on each attempt's best clean lap (game time). Adopted as a step of line building if B is faster by at least 0.03 s and 3 standard
errors with no more off-tracks than A; between 1 and 3 standard errors, a second event, pooled; under 1, not adopted. B with two or more
off-tracks above A: stop and reject. **Predicted:** B 0.05 to 0.12 s faster. **Could fail by:** the car already at its limit where the line
tightens, so it runs wide or lifts at the entry.

## Line rule on Imola: result, not adopted (read 2026-12-31, 08:00)

Block `block_20261231_052510`. Practice 10 clean laps, lap for lap the previous automatic-line practice. 16 attempts, all clean, no off-tracks.

| | best clean lap, mean of 8 attempts |
|---|---|
| A, line as built | 1:48.92 (sd 0.10) |
| B, entry and apex 0.4 m inward | 1:48.94 (sd 0.04) |

B is 0.02 s slower, 0.5 standard errors. Under 1: **not adopted.** **Predicted** B 0.05 to 0.12 s faster; wrong.

**The line was driven** (x/z of 24 flying laps per arm against the line file): B ran 0.2 to 0.5 m inside A at most entries and apexes (least at the
2,610 m apex, 0.13 m) and 4.0 m less per lap, as computed. So the change reached the car; it did not turn into a quicker best lap.

**Seen afterwards, not part of the rule.** Mean of all flying laps in the telemetry: B 0.04 s ahead. By lap: lap 2 A ahead 0.06 s, lap 3 B ahead
0.15 s. The signs differ, so this is no ground for a second look. The first attempt's 1:49.11 (A) is high; without it B is further behind.

**What it says.** The inward step that two Oschersleben probes agreed on does not carry to Imola as a blanket rule at this size. It remains a lead on
Oschersleben. It does not show that no line change helps Imola, only that this one, with no speeds changed, is worth less than the event can see.

## Grip used on an early lap does not say how much faster a corner gets (read 2026-12-31, 08:10; existing records)

**Question.** The ceiling climbs 1.5 % a clean lap everywhere. Could an early reading of grip used against grip available size the step by corner?
**Data.** 8 Oschersleben and 6 Imola ten-lap practices, 70 cornering cells of 25 m on each track. Gain = speed on laps 9-10 over speed on lap 2
(median 1.067 and 1.086; some cells are still climbing at lap 10, so the top is cut off).

| lap-2 reading against the gain (correlation) | Oschersleben | Imola |
|---|---|---|
| front lateral force over load | -0.20 | +0.12 |
| combined acceleration against the car's envelope at that speed | -0.15 | +0.20 |
| throttle | -0.36 | -0.65 |
| brake | +0.46 | +0.49 |

A linear fit of all readings on one track predicts the other with r 0.52 to 0.57, error 0.038 against 0.041 for a constant.

**Says.** Used grip, early on, is not a margin estimate: it has no stable sign. What little carries over is the phase (cells taken on the brake gain
more, cells on power less), not enough to size a step, and nothing here says where a larger step would fail. Tested on records; not a claim that no
margin estimate exists. Scripts `passport_scripts_20261229/grip_early.py`, `grip_early_env.py`.

## Climb step 2 % a lap: a screen (written before driving, 2026-12-31, 08:10)

**Why.** Learning speed is the aim, and in ten laps the ceiling is what limits it: most corner cells end 6 to 11 % over lap 2, which at 1.5 % a lap
takes until lap 6 to 10. A larger step only on evidence (change 15) went off at 1,380 m; a higher start (0.95) certified too much. A plain 2 % has
not been driven.

**Event.** `--optimum-approach 0.93 0.02`, nothing else changed. One ten-lap practice and 4 attempts on Oschersleben (`over`), then the same on Imola
(`q2`). Controls, same options at 1.5 %: the practices of 2026-12-30 and -31 (Oschersleben lap sums 869.6 to 870.1 s; Imola `block_20261231_052510`)
and their attempts (Oschersleben 1:24.18, Imola 1:48.92). Script `passport_scripts_20261229/step_screen.sh`.

**Rule (a screen, not an adoption).** It goes on to a matched confirmation only if on both tracks: no off-track in practice, practice laps 2 to 5
at least 0.5 s faster in total, the best practice lap and the attempts' mean best no more than 0.1 s slower. An off-track in either practice:
rejected. **Predicted:** laps 3 to 6 each 0.2 to 0.5 s faster, attempts within 0.05 s. **Could fail by:** a cell certified above what the car holds.

## Climb step 2 %: the screen, rejected; and why (read 2026-12-31, 10:05 to 10:30)

| | practice, 10 laps (laps 2 to 5) | best practice lap | attempts, mean best |
|---|---|---|---|
| Oschersleben 1.5 % (controls) | 869.6 s (351.6) | 1:25.20 | 1:24.18 |
| Oschersleben 2 % | 866.3 s (349.2) | 1:25.22 | **1:24.46** |
| Imola 1.5 % | 1,118.5 s (451.3) | 1:49.98 | 1:48.92 |
| Imola 2 % | 1,114.8 s (449.1) | 1:49.81 | **all four off on lap 2** (first laps 1.0 s slow) |

No off-track in either practice. **Rejected** by the attempts. **Predicted** practice laps faster (yes, 2.2 to 2.4 s over laps 2 to 5) and attempts
within 0.05 s (no).

**Why: a braking zone is certified by its own speed.** Imola, the slow corner at 2,575 to 2,700 m: from lap 6 the entry kept climbing and being
certified while the car came out of the cells behind it slower each lap (30.8 m/s to 25.9 at 2,625 m). The attempts took the certified entry and
spun. Oschersleben, 2,600 m: the same, and 0.21 of the 0.27 s the attempts lost is there. The normal 1.5 % practice does it too, more weakly (Imola
2,625 m loses 5 % by lap 9), and the 0.95 start, rejected earlier, lost 9 to 39 % at Oschersleben's 2,700 to 2,975 m.

## A braking zone answers for the corner behind it (written before driving, 2026-12-31, 10:30)

**Change (rule, general, `--optimum-approach-carry 0.04`).** A 25 m cell the car gets 4 % less out of than it once did, though asked at least as
much, sends the cornering cells of the 100 m before it back to what was asked in them on that better pass, and holds them. No place is named. The
4 % was chosen from the records above (at 3 % normal practices fire often on small drops, at 5 % the Imola case is late), so only a new event can
judge it.

**Event.** The screen again, `--optimum-approach 0.93 0.02` with the rule: one ten-lap practice and 4 attempts on each track. Controls as before.
Script `passport_scripts_20261229/carry_screen.sh`.

**Rule (a screen).** Goes on to a matched confirmation only if on both tracks: no off-track in the practice or the attempts, practice laps 2 to 5 at
least 0.5 s faster than the controls, best practice lap and the attempts' mean best no more than 0.1 s slower. **Predicted:** laps 2 to 5 as in the
2 % screen (about 2 s faster), Imola attempts complete, both attempt means within 0.1 s of controls. **Could fail by:** the rule firing after the
damage (it needs one lost pass), or the Oschersleben loss having a second cause.

## Are speeds certified cell by cell ever driven together? (read 2026-12-31, 11:40 to 11:50; existing records and a made-up corner)

**Question (the user's guidance).** The ceiling learner keeps the best of each 25 m cell from whichever lap gave it. Can attempts then be asked
a corner that no lap drove?

**Made-up corner, real learner** (`passport_scripts_20261229/stack_synth.py`): the exit gets 4 % slower for each 1 % the entry is over 1.02 of the
plan. Without the carry rule the learner keeps entry 1.071 (from late laps) with exit 1.039 (from early laps); an attempt on them loses 0.23 s
against the best practice lap (0.68 s at a 2 % step). The carry rule removes it there, because the loss is next to the entry and shows as speed.
**So the defect exists in the method.** Whether it costs anything on the road depends on corners that trade entry against exit.

**Telemetry** (`stack_check.py`; per corner, the most an attempt was asked and no lap drove, taking any lap for each cell, against one lap for all):

| 2,575 to 2,800 m, Oschersleben | one lap for all | any lap per cell | attempts, corner time against the best practice lap |
|---|---|---|---|
| 1.5 % practice | 0.0 % | 0.0 % | +0.01 s |
| 2 % | 3.1 % | 0.0 % | +0.23 s |
| 2 % with the carry rule | 2.6 % | 0.0 % | +0.22 s |

In the 2 % practices the entry cells climbed to lap 10 (2,600 m: 40.7 to 42.5 m/s asked from lap 8) while the car came out slower (2,675 m: 38.8 to
32.3 m/s). Attempts asked 49.2, 42.7 and 38.3 m/s at 2,575 to 2,625 m and left the corner at 31 to 35; after the 1.5 % practice they asked 47.5,
40.9 and 36.7 and left it at 38. **Each cell's speed had been driven; the corner had not.** Elsewhere the two columns agree within 1 %.

**Why the carry rule missed it** (observed in the records): (1) the downstream cells had since been asked less (a step taken off for trouble), so
"asked at least as much" failed; (2) it restores what was asked on the lap with the fastest *cell*, which there was already past the edge (lap 8);
(3) it looks 100 m back, the entry is 125 m or more before the loss; (4) exit cells with little cornering are not watched.

**A rule that judges a corner by its time (replayed on records, not driven; `window_replay.py`).** A window is a corner from 100 m before its
first cornering cell to 150 m after its last. A lap that is 0.05 s or more slower through it than the best lap so far, though asked as much, says
the speeds are not compatible: the window goes back to what the best lap was asked. It fires 1 to 3 times in each 1.5 % practice, 3 and 8 times in
the two 2 % Oschersleben practices, 1 and 7 on Imola's (1.5 %, 2 %). In the failed cases it would have kept about the control level (Oschersleben
2,600 m 40.7 m/s against 40.9; Imola 2,575 m 29.8 against 30.3). This is a prediction from replay, not a result.

**A second finding, open.** Imola's attempts after the 1.5 % practice take 2,400 to 3,000 m in either 13.34 to 13.37 s or 13.66 to 13.72 s from the
same entry speed (42.3 m/s at 2,550 m): 26.3 or 27.6 m/s at 2,625 m, 33.6 or 36.0 at 2,675. 0.3 s on about half the laps; cause found the same day, below.

## Does the harness rank two speed requests rightly? (2026-12-31, 11:45; the speed probe as test set)

The closed-loop harness's prediction of the probe (written before the data were read) against what was measured, ten corners:

| asked | sign right | rank correlation | error, rms | error of predicting the mean |
|---|---|---|---|---|
| +1.5 % | 7 of 10 | 0.27 (p 0.46) | 0.047 s | 0.040 s |
| -1.5 % | 9 of 10 | -0.13 (p 0.72) | 0.072 s | 0.070 s |

The signs are exactly those of the rule "faster is quicker" (7 and 9 right). **It does not discriminate between corners.** Ten corners and one
intervention set; its car model is Imola's; models with delays, gear state or a learned residual are untested.

## A braking zone answers for the corner behind it: the screen, rejected (read 2026-12-31, 12:02)

| 2 % climb with the carry rule | practice laps 2 to 5 (control) | best practice lap (control) | attempts, mean best (control) | off-tracks |
|---|---|---|---|---|
| Oschersleben | 349.2 s (351.6) | 1:25.30 (1:25.21) | **1:24.56** (1:24.19) | none |
| Imola | 449.0 s (451.3) | 1:49.87 (1:49.98) | 1:48.65 (1:48.92) | none |

**Rejected** by Oschersleben's attempts, 0.37 s slower. **Predicted** right for Imola (attempts complete) and wrong for Oschersleben. Why it missed
there is in the section above on speeds certified cell by cell.

**Seen at Imola, not part of the rule:** its four attempts (sd 0.03) were 0.27 s faster than the eight after a 1.5 % practice (sd 0.10). One event
each way; without the rule the same 2 % climb spun. It says the faster climb has something to give there if it can be made safe.

## A corner judged whole: screen (written before driving, 2026-12-31, 12:10)

**Change (rule, general, `--optimum-approach-window 0.05`).** A corner, from 100 m before its first cornering point to 150 m past its last (corners
closer than that are one), is timed every pass. A pass 0.05 s or more slower than the best, from the third pass on, with cells asked more than on the
best pass, sends those cells back to what that pass was asked and takes back what was certified over it; the second such pass holds them. No place
is named, nothing outlives the event. The 0.05 s was chosen from replays of past practices, so only a new event can judge it. In the replay it
also fires on lap 3 at one Oschersleben corner (one step of climb lost there).

**Event.** `--optimum-approach 0.93 0.02` with the rule and without the carry rule: one ten-lap practice and 4 attempts on each track, as the two
screens before it, against the same controls. Script `passport_scripts_20261229/window_screen.sh`.

**Rule (a screen).** Goes on to a matched confirmation only if on both tracks: no off-track in the practice or the attempts (out-laps aside),
practice laps 2 to 5 at least 0.5 s faster than the controls (351.6 s and 451.3 s), best practice lap no more than 0.1 s slower (1:25.21, 1:49.98),
attempts' mean best no more than 0.1 s slower (1:24.19, 1:48.92). **Mechanism check:** the rule fires, and the attempts take Oschersleben's 2,450 to
3,000 m no more than 0.05 s slower than the control attempts did. If the laptimes pass without that, the pass is not credited to the rule.

**Predicted.** Laps 2 to 5 about 2 s faster; Oschersleben attempts 1:24.15 to 1:24.35 (the upper part fails); Imola attempts complete, 1:48.6 to
1:48.9. **Could fail by:** the rule seeing the loss only after the cells have been certified over it on two or three laps; windows that hold several
corners sending back the wrong cells; a slow pass from an unrelated slide taking speed from a good corner.

## A corner judged whole: the screen, rejected (read 2026-12-31, 14:10)

| 2 % climb with the window rule | practice laps 2 to 5 (control) | best practice lap (control) | attempts, mean best (control) | off-tracks |
|---|---|---|---|---|
| Oschersleben | 350.2 s (351.6) | **1:26.16** (1:25.21) | **1:25.42** (1:24.19) | none |
| Imola | 449.2 s (451.3) | 1:49.59 (1:49.98) | 1:49.00 (1:48.92) | none |

**Rejected** by Oschersleben: best practice lap 0.95 s slower, attempts 1.23 s slower (predicted 1:24.15 to 1:24.35). Imola passes its own limits.
**Mechanism check failed too:** 2,450 to 3,000 m took 12.34 s in flying laps 2 to 4 against 12.25 s (limit +0.05 s). The attempts lost 0.74 s at
125 to 750 m and 0.31 s at 3,000 to 3,450 m, with a lower planned speed there.

**Why (observed in the practice's events).** The "corners" were not corners. Joining cornering points closer than 150 m gave stretches of
**16, 23 and 27 s** of driving. Over such a stretch 0.05 s is ordinary lap-to-lap variation, and a slow moment anywhere took speed from every part
asked more since the best pass. Two stretches fired twice and were held. **My fault in the design:** the replays counted firings, and I did not
look at how long the stretches were. No retuning from this result; the option stays off.

**Where the two rules leave the question.** The stacking is real at a 2 % climb (section above), and neither rule that acts during practice mends
it: one missed it, one took far more than it should. The generalized baseline stays the 1.5 % climb. No reachability or downstream-value
integration is justified yet: the harness does not rank requests, and no rule here predicted its own result on Oschersleben.

## The two outcomes at Imola 2,400 to 3,000 m: the 3rd-to-2nd change (from records, 2026-12-31, 14:20)

**Observed.** Over 170 passes of 29 to 31 December, the 97 that took 2nd through 2,600 to 2,680 m needed a median 13.23 s and the 73 that stayed
in 3rd 13.66 s. In a slow and a fast lap of one run (20261231_135501, laps 2 and 3) the braking is the same to the metre and only the change
differs. The gear forecast wants 2nd on both (it predicts +0.10 to +0.15 s; the measured difference is 0.3 to 0.44 s).

**Cause (read in the code, matched in the records).** A downshift toward the corner's gear is allowed only while the measured lateral acceleration,
its peak over 0.5 s, is under 15 m/s² (`--optimum-gear-lat`). This braking zone is a curve, and its lateral is 14 to 17 m/s² just where the change
is due. A small difference decides it, and once the brake is off, the change is never made. Today's carry attempts took 2nd on every pass and
window attempts mostly did not: that, not the rules, is why the carry attempts looked 0.27 s faster at Imola.

**What this does to measurements.** Imola is the second-track check of every screen, and this coin toss is its largest spread between attempts.

**Elsewhere.** No missed change at Oschersleben in 16 attempts. A first count reported many there and at Imola; it was wrong twice over (it
stopped before the corner, then stopped at the first of two speed dips), and only the case confirmed by gear and time stands.

### Screen: the lateral limit 18 against 15 (written before driving, 2026-12-31, 14:25)

**Change.** `--optimum-gear-lat 18` against 15, an option only, no code. One Imola event: the normal 1.5 % practice, then 12 attempts A B B A A B B A
A B B A (A as now, B with 18), `q2`, 3 laps, 14 L. Script `passport_scripts_20261229/gear_lat_screen.sh`.

**Rule.** Measure: each attempt's mean of its two flying laps. B passes if it is at least 0.03 s faster at 3 standard errors or more, with no
off-track or spin in a B attempt, and B's flying passes take 2nd at 2,600 m nine times in ten or more (mechanism). From 1 to 3 standard errors: a
second event. Under 1, or any off-track or spin in B: rejected. Before it is adopted anywhere else, four Oschersleben attempts without an off-track.

**Predicted.** A stays in 3rd on 30 to 75 % of passes, B takes 2nd on nine in ten or more, B is 0.05 to 0.25 s a lap faster, no off-track.
**Could fail by:** a slide or spin from engine braking while turning harder, here or at another corner the higher limit now lets through (the limit
was raised from 8 to 15 on Imola, step by step, against spins).

### Result: the limit of 18 passes at Imola (read 2026-12-31, 16:40)

| 12 attempts, A B B A order, two flying laps each | A (15) | B (18) |
|---|---|---|
| Mean of the attempts' flying laps | 1:49.03 | 1:48.78 |
| 2nd gear at 2,600 m, flying passes | 6 of 12 | 12 of 12 |
| Stretch 2,400 to 3,000 m, median | 13.49 s | 13.33 s |
| Peak sideslip of a lap, median (highest) | 7.4 deg (7.6) | 6.8 deg (7.5) |
| Off-tracks, spins | none | none |

B is 0.254 s a lap faster, standard error 0.082: 3.1 standard errors, just over the bar of 3. Every point of the rule is met, so the limit is
**18 at Imola** from now on (an option of the attempts; the driver's default is unchanged). Block 20261231_143647.

**Where the time is.** 0.16 s between 2,520 and 3,020 m, the rest in small pieces where the limit also lets a change through earlier (1,020 to
1,520 m and after 3,770 m); no stretch of the lap lost more than 0.005 s. Three A attempts touched the pit-lane barrier at 4.7 m/s leaving the pits.

**Predictions.** All held: 3rd on 6 of 12 A passes, 2nd on all of B's, no off-track; the gain, 0.25 s, is at the top of the range given.

**What it does not show.** A's cost depends on how often the coin falls on 3rd, so 0.25 s is this event's figure, not a general one. It is one
event at one corner. Before the higher limit is used anywhere else: four Oschersleben attempts without an off-track or a spin (no gain is
expected there, since no change is missed there today).

### The Oschersleben safety check: passed (read 2026-12-31, 17:45)

Four `over` attempts with the limit at 18 after one normal practice (block 20261231_165106): 26 laps with the practice, **no off-track, no spin**,
peak sideslip 8.2 to 8.4 deg. Best laps 1:24.28, 1:24.12, 1:24.34 and 1:24.08 (game time), mean 1:24.20 against 1:24.19 for the latest attempts
at 15: no gain and no cost, as expected where no change was being missed. **The limit of 18 is used on both tracks from now on.** The day's best
stays 1:24.07.

## A scan for places where laps split in two (from records, 2026-12-31, 17:50)

**Method** (`passport_scripts_20261229/coin_scan.py`): each flying lap's time over every 200 m stretch, against its own event's median; the
stretches with the widest spread; then which signal (speed, gear, brake, throttle, sideways offset) differs first between the fastest and the
slowest quarter. It needs no knowledge of the track. 138 laps at Oschersleben, 115 at Imola, current lines.

**It finds the known case by itself:** Imola 2,615 to 2,815 m, two groups 0.27 s apart, the gear differing from 2,595 m (the downshift limit).

**The other splits are not blocked actions.**

| Place | Gap between the groups | What differs | Slow laps |
|---|---|---|---|
| Oschersleben 2,070 m | 0.12 s | throttle lifted almost fully on the exit | 25 of 34 are the first flying lap |
| Imola 700 m | 0.08 s | the same | 21 of 29 are the first flying lap |
| Oschersleben 3,230 m | 0.20 s | planned braking speed about 1 % lower, 0.6 m/s less at the slowest point | no lap number stands out |

**The lift at the first two is the running-wide rule, not grip.** Rear grip reads 0.75 to 0.95 at every one of 208 cuts (the grip term takes
throttle only under 0.55), so the other term, more than about 0.75 m outside the line and drifting out, sets it off. Raw samples show the wheel
load dipping over bumps at Imola with grip unaffected. At Imola the edge is 1.6 to 2.4 m from the line there; at Oschersleben the road narrows
from 5 m to 1.5 m over the next 30 m. Judging this lift by the road left (`--optimum-wide-room`) was tried at Oschersleben on 2026-12-28 and
saved 0.02 s, so it is not screened again. The bump-hold option does not apply: no cut came with a lost grip reading.

**Read.** No second case like the downshift was found. The splits that remain are mostly the first flying lap, on colder tyres, arriving wider.

## The speed test as its own session, after a normal practice (written before driving, 2026-12-31, 17:55)

**Why.** The practice speed test (above) failed because its laps were taken from practice, whose ceilings then stopped short; the levels it kept
were worth 0.26 s within that event. Run after a full practice it costs practice nothing. No other tested general change is left for the 0.34 s to
1:23.728.

**Change.** `--optimum-speed-test` now also runs in a session after practice (with `--optimum-event-load`) and adds what it keeps to the event's
memory. No other behaviour changes; offline tests 299, 0 failed.

**Event** (Oschersleben; script `passport_scripts_20261229/stint_screen.sh`). The normal 1.5 % practice; then one test session of 8 flying laps with
the attempt settings and `--optimum-speed-test 0.015 3 0.02` (32 L; laps 3 to 8 ask each corner 1.5 % less, as planned or 1.5 % more); then 16
attempts A B B A four times, 4 laps, 15 L: A = the attempt settings as they are (downshift limit 18), B = the same with `--optimum-speed-trim`.

**Rule.** Judged on each attempt's best clean lap (game time). B faster than A by 0.03 s and 1 standard error or more: a second event with its own
practice and test, then pooled; adopt at 0.03 s and 3 standard errors with B no more off-tracks than A plus one. Under 1 standard error: not
adopted. B with two or more off-tracks above A: stop and reject. A clean lap under 1:23.728 is reported as reaching the qualifying time, and as set
**after a test session beyond the ten-lap practice**, which is not Passport's protocol; making it one needs the user's word.

**Predicted.** The test keeps a level at four to seven corners, 2,030 m slower among them; B 0.03 to 0.15 s faster, no more off-tracks than A, best
B lap not under 1:23.73. **Could fail by:** six test laps too noisy to judge levels, or 1.5 % over what practice drove running wide in attempts.

### First event: B 0.49 s faster; a second event follows, with a control arm (2026-12-31, 20:52)

Block `20261231_180459`. Practice 10 clean laps (1:29.97 to 1:25.55). The test session: 8 clean laps; it kept, over ten corner regions,
+1.5 % in seven, as planned in two and -1.5 % in one (the region from about 2,000 to 2,400 m). 16 attempts, all 64 laps clean.

| | Best clean laps, mean | Fastest | Peak sideslip |
|---|---|---|---|
| A, the attempt settings | 1:24.44 | 1:24.36 | 8.5 degrees |
| B, with the kept levels | 1:23.95 | 1:23.87 | 9.7 degrees |

**B - A = -0.487 s, standard error 0.024 (20 standard errors), no off-track in either.** The full logs show B's planned speed is A's times the
kept levels, region by region. **1:23.87 is the best lap yet at Oschersleben** (before: 1:24.07), 0.14 s from #33's 1:23.728, set **after a test
session beyond the ten-lap practice**, which is not Passport's protocol.

Against the prediction: eight corner regions took a level, not four to seven (the one slower was where expected); the gain was 0.49 s, not 0.03
to 0.15; off-tracks and the best lap above 1:23.73 as predicted. This event's practice was slower than the safety check's (1:25.55 against
1:25.19 on the last lap, A 1:24.44 against 1:24.20 for the same settings), so part of the gain may belong to this practice.

### Second event (written before driving, 2026-12-31, 20:53)

**Question added.** Is it the test's choices that are worth the time, or only asking more than practice drove? New option
`--optimum-speed-margin X` (attempts): 1+X on the planned speed everywhere, after every ceiling, with no test. It needs no session beyond
practice, so it would be inside the protocol.

**Event** (`stint_screen2.sh`). As the first (own 1.5 % practice, own test session), then 18 attempts A B C C B A three times: C = A with
`--optimum-speed-margin 0.015`.

**Rule.** B: as written above, both events pooled. C against A, this event's best clean laps: 0.03 s and 3 standard errors faster with C no
more off-tracks than A plus one makes it a candidate, to be adopted only after a second event of its own; under 1 standard error it is not
adopted; two or more off-tracks above A: rejected. C against B is reported, no decision. A blanket margin is a measuring tool here: if C does
as well as B, the better form is the approach learner finding that margin itself (its ceilings still rose on lap 10), not a constant.

**Predicted.** B 0.2 to 0.5 s faster than A. C 0.2 to 0.4 s faster than A and 0 to 0.2 s behind B, sliding about as much as B, perhaps with
an off-track in the region the test slowed. **Could fail by:** that region running wide under C.

### Second event: both raised arms faster; one lap under the qualifying time (2027-01-01, 00:09)

Block `20261231_210631` (started 21:06 after maintenance stopped the ten-minute wait, before the game had started). Practice 10 clean laps
(1:29.96 to 1:25.10). Test session 8 clean laps; kept +1.5 % in five regions, as planned in four, -1.5 % in one. 18 attempts, all 72 laps clean.

| | Best clean laps, mean | Fastest | Against A, this event | Peak sideslip |
|---|---|---|---|---|
| A, the attempt settings | 1:24.19 | 1:24.08 | | 9.0 degrees |
| B, with the kept levels | 1:24.02 | 1:23.91 | -0.164 s (3.8 standard errors) | 9.2 degrees |
| C, 1.5 % more everywhere, no test | 1:23.96 | **1:23.67** | -0.229 s (2.6 standard errors) | 11.4 degrees |

**B passes its rule.** Both events pooled as written: -0.349 s (8.3 standard errors), no off-tracks. Pooling each event's own difference instead:
-0.411 s. The gain is not steady: 0.49 s after a slow practice (last lap 1:25.55), 0.16 s after a good one (1:25.10). The levels kept also
differ between the events in three of ten regions. B stays available and is **not in Passport's protocol**, because its test session is one more
session than the protocol has; putting it there needs the user's word.

**C is not yet decided.** 2.6 standard errors in one event; the rule written above did not say what between 1 and 3 means, so the standing pass
rule applies: a second event. C against B: -0.07 s (0.7 standard errors): **the test's choices added nothing measurable over simply asking
more.** C pays with slides: two of its six attempts lost 1.2 and 1.3 s on lap 4 in one exit slide at about 3,240 m (peak 8 degrees there, the
slide easing closed the throttle). The judge's pooled line had compared C (one event) with A over two; it now pools each event's difference.

**1:23.672** (`run_20261231_234332`, C, lap 4, game time, clean, 15 L) and 1:23.734 (`run_20261231_225328`, C). The first is under #33's
qualifying 1:23.728. C used nothing from the test session (that session writes only the kept levels, which C does not load), but the event did
hold a session beyond practice, so it is not yet counted as reached under the protocol. The plain event below settles that.

Against the prediction: C 0.2 to 0.4 s faster than A held; B 0.2 to 0.5 s faster than A, narrowly not (0.16); C behind B, no (0.07 ahead,
within noise); C sliding about as much as B, no (more); an off-track where the test slowed, no off-track anywhere. "three attempts ended with a
fuel message" in the run was the ordinary end: every attempt ended with about 3 L.

### C's second event, without a test session (written before driving, 2027-01-01, 00:10)

**Event** (`plain_c.sh`). The normal 1.5 % practice, then 16 attempts A C C A four times, 4 laps, 15 L. Nothing else: Passport's protocol
exactly, with C's one extra option.

**Rule.** Each event's difference of mean best laps, pooled with weights 1/SE2 over C's two events: 0.03 s and 3 standard errors faster, with C
no more off-tracks than A plus one, adopts `--optimum-speed-margin 0.015` into the Oschersleben attempt settings; it then owes the Imola check
before it is called general. Otherwise it is not adopted. Two or more off-tracks above A: rejected. A clean C lap under 1:23.728 here is
reported as reaching the qualifying time under protocol conditions, with the setting named and whether it was adopted.

**Predicted.** C 0.1 to 0.3 s faster than A, no off-track, one to four of C's laps more than 1 s slow from an exit slide, fastest C lap under
1:23.80. **Could fail by:** a practice that got further leaving less to take, or the exit slide becoming an off-track.

## From demonstrated performance to predictive competence (user's guidance, 2027-01-01; offline work, 00:45)

Taken as research guidance: no acceptance rule, reserved track or held stage changes. Done from records while the plain event drove, at low
priority. Scripts: `passport_scripts_20261229/` (`transfer_audit.py`, `segment_gain.py`, `where_gain.py`, `capability_test.py`,
`qual_risk.py`). **[T]** = read from output, **[I]** = inferred.

### Why asking 1.5 % more was worth time after a full practice

**Where (second event, laps 2 to 4; time against A, s; share of the stretch with the slide or wide easing acting).** [T]

| Corner at | B - A | C - A | Easing, A to C | B - A, first event |
|---|---|---|---|---|
| 445 m | -0.103 | -0.115 | 0 to 1 % | -0.103 |
| 910 m | +0.003 | -0.004 | 1 to 7 % | +0.001 |
| 1,615 m | -0.111 | -0.114 | 7 to 7 % | -0.109 |
| 2,060 m | -0.046 | -0.012 | 6 to 7 % | -0.091 |
| 2,740 m | +0.004 | +0.013 | 7 to 9 % | -0.066 |
| 3,230 m | +0.107 | +0.285 | 10 to 14 % | -0.097 |

Two corners give 0.11 s each in both events, in the braking and through the corner, with no more easing. At 3,230 m the extra speed brings an
exit slide (the two slow laps). **Correction to how C was reported:** its 0.23 s is on each attempt's best lap; summed over laps 2 to 4 it was
0.05 s *slower* than A. It is a best-lap strategy, not a faster way to drive every lap.

**The three explanations.**
- **The car had changed (B): not it.** [T] Tyres in attempts were 2 to 3 C cooler than in practice laps 8 to 10 (A 68/84 C front/rear against
  70/87), pressures within 2 kPa. Attempts carry less fuel; that effect was not measured and should be small for corner speed. [I]
- **The attempt driver is more capable (C): true, and already used.** [T] At the three slow corners late practice drove 0.7 to 0.9 m/s under what
  it asked and took 3rd; attempts drove 0.4 to 0.5 under and took 2nd.
- **Practice stopped short (A): the likeliest part.** [T] On lap 10 of the last 20 Oschersleben practices, on average 4 of 10 regions were still
  rising (5 in the last four), and **every one of the last three practices took the same places down on a front-grip warning and held them:
  about 275, 425, 1,600 and 3,200 m.** [I] Two of those are the corners where the margin pays with no slide (the warning too cautious there, or
  no longer true), one is where it slides (the warning right). Four places cannot fit a rule that tells them apart; it is a lead, not a result.

### What the margin overrides (code audit)

The speed asked is `min(plan x section factor x cold scale, ceiling) x margin`. So the margin exceeds **every** learned restriction by 1.5 %:
cells still climbing (untested capacity), warning holds (condition or early judgement), off-track holds and caps (demonstrated), and holds for
lack of room (geometric). Still acting: what works on the pedals while driving (slide and wide easing, slip governor, rear-brake, tail and
light-wheel rules). The gear forecast reads a copy of the plan taken on the first flying lap. The guidance's four kinds of restriction are not
recorded apart today: the event memory keeps the ceiling and what was demonstrated, not why a cell is held.

### A capability per phase, against one factor, on held-out events [T]

Driven speed predicted from asked speed, fitted on one event and read on another (root mean square error, m/s):

| | One factor | Braking, cornering, exit | Plus tyre temperature |
|---|---|---|---|
| Oschersleben, event 1 to 2 | 0.83 | 0.71 | 0.71 |
| Oschersleben, event 2 to 1 | 0.86 | 0.74 | 0.74 |
| Oschersleben, A to C (asked 1.5 % more) | 1.33 | 1.17 | 1.17 |
| Imola, two events, both ways | 1.00, 2.07 | 0.94, 1.89 | 0.94, 1.89 |

Three factors help a little on both tracks (Oschersleben: braking 1.00, cornering 0.99, exit 0.99 of the asked speed). Asked 1.5 % more, the car
delivered about half to two thirds of it at exits and in corners. **Tyre temperature adds nothing** within what these events vary. All events were
driven in one weather setting, so whether a certificate normalised for conditions would travel between conditions **cannot be tested on these
records**; none of it is a measure of the limit, since almost no pass is at the limit.

### Qualifying as a controlled risk (attempts of the three events with downshift limit 18) [T]

| | Attempts | Best lap, median (SD) | Fastest | Attempts under 1:23.728 | Flying laps over 0.8 s off their best | Off-tracks |
|---|---|---|---|---|---|---|
| A, attempt settings | 18 | 1:24.31 (0.14) | 1:24.08 | 0 | 0 of 54 | 0 |
| B, test's levels | 14 | 1:23.97 (0.08) | 1:23.87 | 0 | 0 of 42 | 0 |
| C, 1.5 % more | 6 | 1:24.02 (0.21) | 1:23.67 | 1 | 3 of 18 | 0 |

Events differ, so read the rows as shapes, not as a comparison: **C widens the outcome** (the only lap under the target, and the only spoiled
laps), B narrows it. Each attempt has three timed laps. No stochastic controller is built on this.

**Candidate, not built: the margin with take-back.** Ask 1+X from the start, and give it up for the session in a corner where a pass brought
clearly more easing than that corner usually has: the pattern the early-throttle rule already uses, read live, naming no place. It answers the
3,230 m case without a multiplier by corner. To be built only if the plain event confirms the margin, and tested against the plain margin.

### Certification, discrete decisions and the gear limit

- The compatible-transition idea (certify what was driven through together, from braking onset to the next acceleration) is not built. Both
  rejected rules failed on how far back they looked and on what they grouped, so a fixed distance is not to be tried again.
- Both results above are **discrete decisions** a smooth speed model cannot see: a downshift refused (0.25 s), the easing closing the throttle
  (+0.3 s at 3,230 m). A better harness would carry those switches as states. The speed-probe results stay its held-out test. Nothing built.
- The downshift limit of 18 m/s2 stays. Design lesson kept: a fixed threshold is a stand-in for whether the car can take the disturbance now.

### Tyres and fuel

The wear channel reads 1.00000 through a 15-lap, 37 L stint (`run_20261228_212101`): wear is off in this setup or the channel is not wear, so
**wear cannot be studied from these records.** Temperature: see above. Race stints stay under stage 4, on hold.

### Papers

Lew et al. (arXiv 2410.17183, full text): tyre parameters are sampled, not learned; the track bound is held on the average of the worst cases;
the value shown is finishing a wet patch that the nominal controller spins on, not a faster dry lap. West and Limebeer (2022, abstract and
conclusion): grip depends on tyre temperature and accumulated wear, the slow carcass temperature being the hard one to manage over many laps.
Wischnewski et al.: still abstract only (publisher and university refuse automated access).

## Assessment before the next unfamiliar track (user's guidance, point 11; 2027-01-01, 00:46)

**First arrival (2026-12-25) [T].** Shakedown: three clean laps, 1:29.42 to 1:27.89. First event: practice stopped on lap 8 at six off-tracks
(clean laps 1:27.0 to 1:27.9) and no attempt ran. After stage 2: best 1:26.65, practice finished in 4 of 13 events. The driver did not travel.

**Needed general changes.** Practice working up from below (a ceiling of 0.93, climbing 1.5 % a clean lap), trouble read without leaving the road
(short of room, a falling front grip, a slide), limits handed to the attempts by event memory, and gear rules (a downshift not refused while
braking into a turn). These are written without any track in them.

**Needed preparation for this track.** The line: two line steps (1.13 s and 0.31 s) and two sets of line shifts (0.11 s and 0.075 s), about
1.6 s in all. The tools are general, but the shifts took sessions of their own beyond a practice.

**Two measures, kept apart.**

| | Gap to the track's record | Source |
|---|---|---|
| Cold transfer: automatic line, one practice | about 4 % at Oschersleben (attempts 1:26.9), 3.4 % at Imola (1:49.2) | "How fast the driver learns" (medians over settings driven before 2026-12-30) |
| Developed: Oschersleben after the line work and rule screens | 0.6 % (1:24.07 under the protocol) | this ledger |

**Transfers at once:** what was measured of the car (brakes, gearing, drive, tyres, steering response), the rules, the protocol and the tools.
**Takes laps again:** the ceiling's climb (still rising on lap 10), the section factors, the early-throttle learner. **Not shown to carry:**
the settings adopted on Oschersleben alone (unwind, early throttle 0.75, the grip limits on the approach, the margin if adopted).

**Will it learn faster on the next circuit? Not shown.** It should be safer (recent practices finish), but the speed of learning is set by the
ceiling's start and step, which have not changed, and the one fresh-line comparison at Imola found it safer, not faster. [I] On a first event at
the closed track, expect the practice to finish and the best attempt lap to be 3 to 4 % from the record: **stage 1's mark of 2 % would probably
be missed.**

**Recommendation to the user.** Freeze the driver once the margin is decided and Imola-checked, and take that frozen driver to the closed track
next, although stage 4 (the pole beaten in five of six attempts) is not met and today would fail. Waiting for it puts off the only test of
generalisation for tenths on one track. This changes the plan's order, so it is the user's decision; until then stages 4 to 6 stay on hold.
**Preparation note:** `gtr2-optimum-plan.py` computes the usable widths the driver reads (same cache key while `--low-step` is left at 0), which
covers stage 1's lesson about a session spending its time on that. Nothing has been read or run for the closed track.

### Result: the margin passes its rule at Oschersleben (read 2027-01-01, 02:55)

Block 20270101_002057: practice 10 laps clean (1:29.86 to 1:25.12), then 16 attempts, all clean, no off-track (game time).

| Best lap per attempt, mean | A | C (`--optimum-speed-margin 0.015`) | C - A |
|---|---|---|---|
| Second speed-test event (6 each) | 1:24.187 | 1:23.957 | -0.229 s, SE 0.090 |
| Plain event (8 each) | 1:24.196 | 1:24.003 | -0.193 s, SE 0.099 |
| **Pooled by the rule** | | | **-0.213 s, SE 0.066: 3.2 SE**, off-tracks 0 and 0 |

**Adopted** into the Oschersleben attempt settings. It owes the Imola check (below) before it is called general.

**The qualifying time, under protocol conditions.** The plain event was the protocol's practice and attempts with C's one extra option, and two C
attempts beat #33's 1:23.728: **1:23.683** and **1:23.699**. With 1:23.672 of the event before (which also held a test session), 3 of 14 C
attempts were under it and none under the pole's 1:23.543. The setting was a candidate when those laps were driven and is adopted now.

**What it is.** A gain on the best lap only. Over laps 2 to 4 C's mean is not faster than A's (1:24.307 against 1:24.252, then 1:24.272 against
1:24.271): the extra speed that makes the fastest laps also costs others in the exit slide.

**Predictions.** Held: 0.19 s in the event (0.1 to 0.3), no off-track, fastest under 1:23.80. Missed: one to four C laps more than 1 s slow; there
were none (the slowest was 0.85 s over its attempt's best).

### Imola check of the speed margin (written before driving, 2027-01-01, 02:57)

Rule 4, in the form of the early-throttle check: one practice of plain `optimum-m1` on the mature Imola line, then `optimum-q2` attempts, without
(A) and with `--optimum-speed-margin 0.015` (C), four each in the order A C C A C A A C. Script `passport_scripts_20261229/check_margin.sh`.

**Pass:** C's mean best lap at most 0.08 s slower than A's, every C attempt clean and under 1:45.593 (an out-lap off-track does not count).
**Fail:** the margin is withdrawn from the Oschersleben settings as rule 4 says, and stays an option.

**Predicted.** -0.15 to +0.10 s: the Imola practice learns each corner by time and to a higher level than Oschersleben's 1.5 %, so less should be
left. **Could fail by:** a corner already at its limit, where 1.5 % more runs wide or slides; that would also say the margin is a fact about a
practice that stopped short, not about the driver.

### Result: the margin fails its Imola check and is withdrawn (read 2027-01-01, 04:25)

Block 20270101_025428: practice 10 laps clean (1:48.34 to 1:46.17), 8 attempts, game time.

| | A | C (margin 0.015) |
|---|---|---|
| Best lap per attempt | 1:45.054, 1:44.961, 1:44.960, 1:44.852 | 1:45.187, 1:45.002, 1:45.307, 1:45.112 |
| Mean best lap | 1:44.957 | 1:45.152 |
| Laps 2 and 3, mean | 1:45.049 | 1:45.451 |
| Attempts with a timed lap off the road | 0 of 4 | 4 of 4 |

**C is 0.195 s slower (standard error 0.076), limit 0.08; and all four C attempts left the road on the first flying lap** (the corner at about
510 m, on tyres not yet warm). Fails on both counts. **Withdrawn from the Oschersleben attempt settings** (rule 4); it stays an option.

**Predicted** -0.15 to +0.10 s: missed on the slow side. The stated way to fail happened. **[T]** On laps 2 and 3 C loses 0.41 s, most of it
between 500 and 1,000 m (+0.25 s, easing there from 12 to 21 % of the stretch) and 1,250 to 1,500 m (+0.10 s, 16 to 22 %); stretches with no
easing gain nothing either. **[I]** The Imola practice learns each corner by time to a higher level, so there is no unused speed for a blanket
margin to take. The margin is worth time only where practice stopped short: it measures unfinished learning and is not a better driver.

**The qualifying time.** 1:23.683 and 1:23.699 were driven with this option, which did not then hold at Imola. They count as the qualifying
time reached in an event at Oschersleben with a named setting that is not in the protocol. **Best lap under the settings in force: 1:24.07.**

### Imola check of the speed test (written before driving, 2027-01-01, 04:30)

The limited, risk-aware form of the same idea (the user's guidance of 2027-01-01, fourth step): not more speed everywhere, but in each corner
only what a measurement found quicker. It exists (`--optimum-speed-test`, `--optimum-speed-trim`) and passed its rule at Oschersleben (0.35 s).
Whether it can be told apart from the blanket margin was not shown there, where both gained alike. Imola is where they should differ.

**Event** (`check_trim.sh`): the same practice of plain `optimum-m1`, one speed-test session of 8 flying laps (`0.015 3 0.02`, 40 L), then
A B B A B A A B: A = the q2 settings, B = the same with `--optimum-speed-trim`.

**Pass** (rule 4's form): B's mean best lap at most 0.08 s slower than A's and every B attempt clean on its timed laps and under 1:45.593.
**What a pass does not do:** the test session is driving beyond the ten-lap practice, so it stays out of the protocol unless the user counts it.
**Predicted.** -0.10 to +0.10 s; the corner at 510 m is not raised; fewer than 2 of the 4 B attempts leave the road. **Could fail by:** eight laps
being too few to tell 1.5 % apart, so that corners are raised by chance, as the Oschersleben choices (no better than a blanket margin) allow.

### Result: the speed test passes at Imola (read 2027-01-01, 06:08)

Block 20270101_042328: practice 10 laps, the test session (8 flying laps, one of them off the road), 8 attempts, all clean (game time).

| | A | B (`--optimum-speed-trim`) |
|---|---|---|
| Best lap per attempt | 1:45.023, 1:44.969, 1:44.807, 1:44.910 | 1:44.789, 1:44.691, 1:44.928, 1:44.676 |
| Mean best lap | 1:44.927 | 1:44.771 |
| Laps 2 and 3, mean | 1:45.005 | 1:44.847 |
| Attempts with a timed lap off the road | 0 of 4 | 0 of 4 |

**Passes:** B is 0.156 s faster (standard error 0.074: 2.1 standard errors; the rule asked only that it not lose more than 0.08 s). Kept levels,
corner by corner: 1.000 1.000 0.985 1.000 1.015 1.000 0.985 1.000 1.000 1.015: two corners raised, two lowered, six left, and the first (about
470 m, where the margin ran off) not raised. **Predicted** -0.10 to +0.10 s: missed on the fast side; the other two predictions held.

**What it shows.** Choosing by measurement carries to a second track; adding speed everywhere does not (+0.195 s in the event before, against
-0.156 s here; two separate events, so the comparison between them is indirect). This is the form of the idea that separates unfinished learning
from a limit: a corner gets more only if more was quicker there, and gets less if it was not. **Limits.** One event at Imola, under 3 standard
errors; the test session is eight flying laps beyond the ten-lap practice and left the road once itself. **Not in Passport's protocol:** whether
that session counts as preparation is the user's to say. Nothing was changed in the settings.

**The assessment before the next track, updated.** The margin is decided (not adopted), so nothing is left to freeze on but the user's answer on
the test session. If it counts, it belongs in the frozen driver: it is the only one of the late gains shown on both development tracks.

## Third line probe, from the sixteen adopted moves (written before driving, 2027-01-01, 06:12)

**Why.** The line probe has paid twice (0.11 and 0.075 s, each confirmed over 32 attempts), and six of the second round's seven picks were places
already moved once, so some may have room left. 0.34 s is left to #33's 1:23.728. It stays inside the user's limits: the development track, the
established method, no acceptance rule or held stage touched.

**Design.** As round two: one practice, seven sessions of 8 flying laps, seeds 301 to 307, `--optimum-line-trial-three 0.4`, on the adopted set
(`shifts_round2_20261230.json`) and the attempt settings in force (with `--optimum-gear-lat 18`). The 0.3 m edge margin holds; laps off the road
are left out. A place is chosen from the robust fit at 2.5 standard errors or more (`--robust --min-t 2.5`).

**Then, if any place is chosen:** the adopted set (A) against it with the new moves (B), 16 attempts A B B A four times. **Rule, as round two:** B
is adopted if at least 0.03 s and 3 standard errors faster on the best clean lap, every B lap clean; 1 to 3 standard errors: a second event and
the pooled figure decides (no third); under 1: rejected.

**Predicted.** One to four places; the confirmed set 0.00 to 0.06 s faster, more likely than not left undecided after the first event.
**Could fail by:** nothing left to find, or a move to 1.2 m inside that catches a kerb.

## Third line probe: the result, and its confirmation (written before driving, 2027-01-01, 08:06)

**Result** (block 20270101_061202). Practice and seeds 301 to 307 driven; 40 laps in the fit (lap 7 of seed 301, off the road, left out; that
session ended there). The user-requested push ran its checks at low priority during seed 306 (07:43); no session was stopped or restarted for it.
**Eight places chosen, 0.092 s a lap if the effects add up**, all further than the adopted line:

| Corner (about, m) | New move of 0.4 m | With it, m inside |
|---|---|---|
| 445 | entry, apex, exit: inside | 0.4, 0.4, 0.8 |
| 905 | entry, apex: inside | 1.2, 1.2 |
| 1410 | entry: inside | 1.2 |
| 3000 (second bend) | apex: inside; exit: outside | 0.4, -0.4 |

**Confirmation.** As written before the probe: one practice, 16 attempts of 4 laps, the adopted set (A, `shifts_round2_20261230.json`) against
`shifts_round3_20270101.json` (B), A B B A four times. B adopted if at least 0.03 s and 3 standard errors faster on the best clean lap with every
B lap clean; 1 to 3: a second event and the pooled figure decides; under 1: rejected. Script `passport_scripts_20261229/confirm_round3.sh`.
**Predicted** (unchanged): 0.00 to 0.06 s. **Could fail by:** the kerb at 1.2 m inside near 905 m.

## The speed tests as a teacher: what the records say (user's guidance, 2027-01-01, 08:30; offline)

Taken as research guidance; no rule, reserved track or held stage changes. **[T]** = read from output, **[I]** = inferred.

### The dataset

Every randomized speed intervention to date: the speed probe (seven sessions), the test inside practice (one) and the three test sessions after
practice (two Oschersleben, one Imola). The level of each corner region on each lap is read from the driver's event log; 790 lap-region records
and 60 session-region records with what was known before (corner shape from the plan; undershoot, easing, sideslip, front grip and temperature on
as-planned laps; how far and how fast the practice had climbed) and what followed (time over own and next region, speeds, easing, sideslip). No
corner number, distance or track is a feature. The asked speed in the logs matches the read levels exactly (0.985, 1.000, 1.015). Scripts
`passport_scripts_20261229/intervention_data.py`, `intervention_model.py` (not published).

### Does a corner's effect repeat? Yes at Oschersleben, unknown at Imola [T]

| Corner at (Oschersleben) | 445 | 905 | 1410 | 1625 | 1890 | 2030 | 2655 | 2745 | 3000 | 3215 m |
|---|---|---|---|---|---|---|---|---|---|---|
| s gained by +1.5 % | +0.078 | +0.019 | +0.123 | +0.065 | +0.086 | +0.010 | +0.014 | +0.006 | -0.004 | -0.036 |
| s gained by -1.5 % | -0.232 | -0.103 | -0.001 | -0.120 | -0.048 | +0.109 | -0.024 | -0.015 | -0.003 | -0.039 |
| standard error | 0.032 | 0.017 | 0.022 | 0.014 | 0.023 | 0.025 | 0.015 | 0.011 | 0.043 | 0.037 |

The probe and the two tests, separate events, agree corner by corner with correlation 0.53 (either direction of change; same sign 6 and 8 of
10). Events differ more than their noise (chi-squared 57 and 49 on 30 degrees of freedom), so some of a corner's effect belongs to the day. At
Imola there is one session, with standard errors of 0.05 to 0.28 s a corner: **its per-corner choices are close to noise**. The kept levels there
summed to +0.31 s in the session that chose them and gave 0.16 s in the attempts (the winner's share of chance).

### Can it be told in advance? Not from anything tried [T]

Error of the predicted gain of +1.5 % (root mean square, weighted, s), held out:

| | never change | mean of the training data | context features | practice readings only |
|---|---|---|---|---|
| One event left out (same corners) | 0.075 | 0.066 | 0.069 | 0.063 |
| A corner and its neighbours left out | 0.075 | 0.068 | 0.080 | 0.077 |
| Trained at Oschersleben, asked at Imola | 0.086 | 0.106 | 0.097 | 0.086 |
| Trained at Imola, asked at Oschersleben | 0.073 | 0.089 | 0.098 | 0.119 |

The same holds for -1.5 %. **No model does better than the training mean for a corner it has not seen, and across tracks none does better than
changing nothing.** "Always ask more", the mean's advice at Oschersleben, would have been harmful in 15 of 50 cases there and 7 of 10 at Imola.
Limits: two circuits, one Imola session, ten corners each, ridge regression only. This shows no support for a context-informed learner; it does not
show that none can exist.

### Why the two tracks answer differently: not settled, and confounded [T], [I]

- The Imola practice is the mature line under the time learner; Oschersleben's is a new line under the approach ceiling. Circuit, line and **kind
  of learner** change together in every comparison so far.
- Measured against its own plan, the Imola practice ended 10 % over and had all but stopped (0.5 % climb over its last three laps); Oschersleben
  ended 5 % over and was still climbing (1.8 %). The plans differ, so the two levels are not the same quantity. [I]
- Within a circuit neither reading goes with a corner's gain (correlations -0.27 to +0.12).
- A grip-warning hold does not mark a corner without gain: the four held corners gain 0.030 s on average, the other six 0.040 s.
- At Oschersleben the test inside practice (immature) read +0.051 s a corner for +1.5 %, the tests after practice +0.029: one session against
  three events, no conclusion.

**What the learner knows and does not record.** It tells apart internally: certified, still climbing, held for a grip warning, shortage of room,
an off-track or trouble twice. The event memory keeps only ceilings and certified ratios; the reasons are only partly in the events log.

## Is it how far practice got, or the circuit? (written before driving, 2027-01-01, 08:20)

The user's falsification experiment, on the circuit where asking more does not pay. Same line, plan and learner; only the length of practice
differs. **Arms:** I (immature) = practice of 5 flying laps, M (mature) = 10; plain `optimum-m1` at Imola. **Measured by** the speed probe with
the attempt settings (`q2`): two sessions of 8 flying laps after each practice, random levels of -1.5 %, 0, +1.5 % per corner from flying lap 3.
**Order** I M M I (four events); the first I and M use seeds 401 and 402, the second pair 403 and 404, so each arm meets the same patterns.
Script `passport_scripts_20261229/maturity.sh`.

**Measure.** Per arm, the mean over corners of the time gained by +1.5 % (own and next region, lap trend removed), and the same for -1.5 %.
**Rule.** "How far practice got explains it" is supported if the immature arm's gain of +1.5 % is above the mature arm's by 2 standard errors or
more **and** is itself positive; refuted if the immature arm's gain is not above the mature one's by 1 standard error, or is negative; otherwise
undecided. Nothing is adopted either way. **Predicted:** immature +0.03 to +0.08 s a corner, mature -0.05 to +0.01. **Could fail by:** Imola's
mature line leaving the immature car held by the line or the gears and not by speed; or the practice still short after 10 laps, both arms alike.

## The context learner: how little the offline test shows, and a first drive (written before driving, 2027-01-01, 09:26)

**The user's decisions.** "Proceed with the recommendations you mentioned but also can we run a quick real test of the context learner?"

**Limits of the held-out test above.** 20 corners (10 a circuit), 15 readings a corner. Root mean square noise of a measured +1.5 % effect:
Oschersleben 0.042 s against effects of 0.074 s, Imola 0.076 s against 0.087 s. So at Oschersleben something predictable may remain above the
noise, and the two across-track rows, which rest on one Imola session, decide little. It shows no support for a context learner, not that one
cannot work.

**The model driven.** `context_learner.py` (untracked, `passport_scripts_20261229/`): the same ridge fit and keep rule (0.02 s) as offline,
trained on the 40 Oschersleben cases only, frozen before driving (`context_model.json`, SHA-256 starts ea1ad850696baa16). Inputs: the corner's shape and the
event's practice; no speed test at Imola, no place or track. Preview on the earlier Imola practice (20270101_042349): nine corners as planned,
one (660 m) slower. Imola's practice readings lie outside Oschersleben's range (another kind of learner), so this is a hard transfer.

**Drive.** In the first mature event of the maturity experiment (so the order becomes M I I M; seeds as before): after the two probe sessions,
attempts of 4 laps with the choice (B) and without (A), A B B A B A A B, `q2` settings. Script `context_and_maturity.sh`.
**Lap-time rule** (best clean lap of each attempt): helps if B is faster by 2 standard errors or more with every B lap clean; hurts if slower
by 2 or more, or B leaves the road where A does not; otherwise no detectable effect. **Predicted:** no detectable effect (one corner or few
change, and four attempts a side see about 0.15 s).
**Prediction rule** (`context_score.py`, the two mature events' probes, and the immature ones reported beside them): predicted against measured
gain per corner, root mean square error; the model is promising only if it beats both "no effect" and the Oschersleben average for +1.5 % and
for -1.5 % on the mature events. **Predicted:** it does not for +1.5 %. Nothing is adopted either way.

## Third line probe: the confirmation passes, and the moves are adopted (read 10:40)

Block 20270101_080640: practice of 10 laps, 16 attempts of 4 laps, A B B A four times, every lap clean. Best clean lap of each attempt:

- **A** (`shifts_round2_20261230.json`): mean 1:24.211 (standard deviation 0.089 s), best 1:24.102.
- **B** (`shifts_round3_20270101.json`): mean 1:24.049 (0.020 s), best **1:24.013**.

**B - A = -0.161 s, standard error 0.032 s (5.0 SE), every B lap clean: passes the rule; round 3's moves are adopted.** Predicted 0.00 to 0.06 s,
so the gain was well underestimated. Best lap under the settings in force is now **1:24.01**, 0.29 s from #33's qualifying 1:23.728. No further line
round is run (the user's word); the driver stays frozen with this set. The file is for Oschersleben only, so there is no Imola check.

## The context learner's first drive: no detectable effect (read 12:40)

Event mat_M1 (block 20270101_103905): practice of 10 laps, probes 401 and 402, then the eight attempts. From the practice alone the learner chose
**two corners slower by 1.5 %** (660 m and 4005 m) and eight as planned. The choice was applied: B asked 0.986 and 0.985 of A's speed at those two
corners and 1.000 to 1.003 of it at the others. **Deviation from the rule:** the attempts drove 3 flying laps, not 4 (the script did not set the
count), in both arms alike.

- **A** (frozen driver): best clean laps 1:44.95, 1:45.05, 1:46.42, 1:44.83; mean 1:45.31 (standard deviation 0.75 s). The 1:46.42 is an attempt
  that left the road twice on its second flying lap, at about 3.2 km, and had one clean lap.
- **B** (with the choice): 1:44.99, 1:44.91, 1:44.88, 1:44.94; mean 1:44.93 (0.05 s), no off-track.

**B - A = -0.39 s, standard error 0.37 s (1.0 SE): no detectable effect**, as predicted. Without the spoiled attempt it is -0.02 s.

**Predictions against this event's probes** (10 corners, two sessions of 8 laps; root mean square error, s):

| | context learner | no effect | Oschersleben average |
|---|---|---|---|
| +1.5 % | 0.081 | 0.072 | 0.089 |
| -1.5 % | 0.100 | 0.098 | 0.114 |

So far the learner **does not beat changing nothing** in either direction. Of its two choices, the probes measured 660 m slower as 0.18 s quicker
(predicted 0.10) and 4005 m slower as 0.07 s slower (predicted 0.03 quicker). The rule is read on both mature events, after mat_M2. Nothing is
adopted.

## The maturity experiment's short practices were refused (written 12:41, before they are driven)

mat_I1 and mat_I2 drove nothing: the event mode refuses a practice under 10 flying laps, and the script asked for 5 without checking. mat_M2 (10
laps) started at 12:40 and is driven as planned. I1 and I2 follow it, with an explicit research opt-in for a short practice. The protocol's
10-lap practice and the driver are unchanged. **Order becomes M M I I** (planned M I I M), so a drift over the day is no longer balanced. Seeds,
measure, rule and predictions are as written at 08:20.

## The context learner: final reading of the prediction rule (read 13:36)

On both full-practice events (mat_M1 and mat_M2; 20 corner cases, two probe sessions each), root mean square error in seconds:

| | context learner | no effect | Oschersleben average |
|---|---|---|---|
| +1.5 % | 0.126 | 0.121 | 0.141 |
| -1.5 % | 0.098 | 0.089 | 0.102 |

**The context learner is not promising by the rule: it beats neither "no effect" in either direction.** With the drive's "no detectable effect",
nothing here supports putting it in the driver. This is one form (ridge, these inputs), trained on another circuit under another learner; it does
not show that no context learner can work.

## How far practice got does not explain Imola: the maturity experiment's result (read 15:08)

Gain from asking a corner 1.5 % more or less, mean over ten corners, s a corner (two events an arm, two probe sessions an event):

| | +1.5 % | -1.5 % | events alone, +1.5 % |
|---|---|---|---|
| Immature (5-lap practice) | -0.003 (SE 0.020) | -0.041 (0.021) | -0.019, +0.013 |
| Mature (10-lap practice) | -0.043 (0.018) | +0.005 (0.018) | -0.012, -0.075 |

**By the written rule: refuted**, because the immature arm's gain from asking more is not positive. It is a narrow call: the immature arm is above
the mature one by 0.040 s, 1.5 standard errors (support needed 2 and a positive gain), and the sign that decides is on a value indistinguishable
from zero. Predicted: immature +0.03 to +0.08 (**wrong**), mature -0.05 to +0.01 (right).

- **Off the road:** both immature events had one probe session stop with two off-tracks on its last lap, about 2.7 to 2.8 km, with the 2615 m corner
  asked 1.5 % more (one also at 3.17 km, asked more). The mature probe laps had none there; their one off-track was on an out lap at 509 m, as
  planned. Laps that left the road are left out of the measure, which favours the immature arm's +1.5 %.
- **After the fact, not a test [I]:** +1.5 % minus -1.5 % differs between the arms by 0.09 s a corner (about 2.2 standard
  errors). A short practice may leave the car where asking less costs, a long one where asking more costs. Neither arm gains by asking more.
- **Deviations:** order M M I I (planned M I I M), so a drift over the day is not balanced; the short events needed a research option
  (`--short-practice`) after the first try was refused.

Circuit, line and kind of practice learner are still confounded as the reason Oschersleben answers a speed test and Imola hardly does.

## Recommendation after these tests (15:08; decisions are the user's)

1. **Keep the driver frozen** as it is: `optimum-m1` with the adopted line moves. Best Oschersleben lap 1:24.01.
2. **Do not build the context learner in.** It did not beat changing nothing on Imola.
3. **Keep the ten-lap practice.** A five-lap practice did not leave more to gain, and its probes left the road more.
4. **The speed test stays an optional longer preparation, outside the protocol.**
5. **Next: the unfamiliar-track assessment (stage 5, Brno 2004), with the frozen driver**, predictions written first, attempts on 16 L. Stage 4's
   bar (the pole in five of six attempts at Oschersleben) is out of the frozen driver's reach (1:24.01 against 1:23.543), and the user asked for no
   more local line rounds by default, so the recommendation is to go to stage 5 without it. That changes the plan, and a track can be
   unseen only once: both need the user's word.

## The frozen driver's lost lap: a weave fed by the throttle (read 15:22)

**Brno stays closed** (my decision under the standing goal: the hold on stages 4 to 6 and the reserved track is the user's, and a first drive
cannot be taken back). Work goes on within it.

The one attempt that left the road today (c-6-A, frozen driver, Imola, about 3.14 km, flying lap 2) [T]:

- The inside kerb unloaded the rear axle and started a slide of 13 degrees. The same kerb gave about 10 degrees on three other second flying laps.
- As the sideslip came back through nothing the throttle easing released fully, while the car was yawing at 0.8 to 1.0 rad/s towards the other
  side: full throttle, and the next swing (+7 degrees), then full throttle again, and the third swing spun it.
- The tail-swing guard (`--optimum-settle`, K21) acts from the second reversal, so on the third swing: too late.

**Replayed** on 3,703 recorded laps with 50 spins (`swing_replay.py`; nothing driven; a guard "acting" is not proof it would have saved the car):

| Guard | spins acted on before 12 degrees | with 0.5 s or more to spare | throttle-seconds removed a lap |
|---|---|---|---|
| As driven (second reversal) | 9 of 50 | 3 | 0.001 |
| From the first reversal | 18 of 50 | 13 | 0.066 |
| Also while a reversal is under way, by yaw rate over 0.5 rad/s | 18 of 50 | 16 | 0.018 |

The 32 others are mostly single snaps at a few repeated places, which no weave guard addresses. The third row is built as
`--optimum-settle-yaw 0.5`, **off by default; the frozen driver is unchanged**. One value, not scanned.

**Live cost screen (written before driving).** Imola: one practice of 10 laps, then attempts A B B A B A A B, B = `--optimum-settle-yaw 0.5`.
**Passes** if B's mean best lap is not more than 0.08 s slower than A's and every B lap is clean. Spins are too rare for this to show that it
prevents any; it shows only whether it costs. **Predicted:** passes. Adopting it is the user's decision whatever it shows.

**Result (block 20270101_152245, judged 16:45): passes on the counted laps. Not adopted; that is the user's decision.**

| Arm | best lap of each attempt | mean | counted laps clean |
|---|---|---|---|
| A, as driven | 1:45.07, 1:44.98, 1:45.09, 1:45.04 | 1:45.05 | 12 of 12 |
| B, `--optimum-settle-yaw 0.5` | 1:44.99, 1:45.09, 1:45.03 | 1:45.03 | 9 of 9 |

B - A = -0.01 s (standard error 0.04): no detectable cost. One B attempt (y-2-B) drove no counted lap: it went off twice on the out-lap at
x 183 z 378. The guard had not acted in that session, so it drove as A would have; 12 earlier sessions since 2026-12-23 logged an out-lap
off-track in the same area. I read "every B lap" as the counted laps and did not replace the attempt. The guard acted 15 to 18 times in each
B session with laps and the existing guard never in the A sessions: it is active, and at this rate it cost nothing measurable. Whether it
prevents a spin is still untested.

## The frozen driver plus the optional speed test, on the current line (written before driving, 2027-01-01, 16:47)

**Why.** The pole (1:23.543) is 0.47 s under the best lap (1:24.01). The frozen driver may not change. The speed test as its own session is
optional outside the protocol (user, 2027-01-01), was worth 0.35 s over two events on the round 2 line, and has not been driven on the round 3
line. No new option and no code change.

**Event** (Oschersleben; script `passport_scripts_20261229/pole_attempt.sh`). The normal 1.5 % practice; one test session of 8 flying laps with
`--optimum-speed-test 0.015 3 0.02`; then 16 attempts of 4 laps on 15 L: A (attempts 1, 6, 11, 16) the frozen settings, B (the other twelve) the
same with `--optimum-speed-trim`.

**Rule.** Judged on each attempt's best clean lap (game time). The kept levels are said to pay on this line if B's mean is at least 0.03 s and
1 standard error under A's; nothing is adopted either way. A clean lap under 1:23.728 or 1:23.543 is reported as reaching that time **after a
test session beyond the ten-lap practice**, not under Passport's protocol. B with two or more off-tracks above A: stop.

**Predicted.** B 0.05 to 0.40 s faster than A; best B lap 1:23.65 to 1:23.90; the pole not reached.

**Result (block 20270101_164718, read 19:35): the kept levels pay; best lap 1:23.821, outside the protocol.** 10 practice laps, one test session
of 8 laps, 16 attempts, all 64 attempt laps clean, no off-track.

| Arm (best clean lap, game time) | mean | fastest | attempts |
|---|---|---|---|
| A, the frozen settings | 1:24.262 | 1:24.121 | 4 |
| B, with the kept levels | 1:23.873 | **1:23.821** | 12 |

B - A = -0.389 s (standard error 0.051: 7.6 standard errors). The fastest lap beats the previous best (1:24.013) by 0.19 s and stands 0.09 s
above #33's qualifying 1:23.728 and 0.28 s above the pole; it was set after a test session beyond the ten-lap practice. The B attempts agree
within 0.11 s (standard deviation 0.035 s), so more attempts of this event would not have reached either time. Predictions held: B 0.05 to
0.40 s faster, best lap 1:23.65 to 1:23.90, pole not reached.

## A second round of the speed test (written before driving, 2027-01-01, 19:35)

**Why.** The first round's levels are worth about 0.4 s (three events), but the best lap, 1:23.821, is 0.09 s above #33's qualifying time and
0.28 s above the pole, and the attempts of one event agree within 0.11 s. A second round asks each level around what the first kept, so a corner
that gained at +1.5 % can be tried at +3 %. Off unless asked; the frozen driver is unchanged. **Outside the protocol twice over** (two test
sessions).

**Event** (`passport_scripts_20261229/pole_round2.sh`). The normal practice; test session 1; attempts 1 to 4 (A, round 1 levels); test session 2
(`--optimum-speed-test` with `--optimum-speed-trim`); attempts 5 to 16 (B, round 2 levels). The second round overwrites the first's levels, so the
arms run one after the other, not in turn; the last event's four A attempts showed no trend over the three hours.

**Rule.** Best clean lap of each attempt (game time). The second round is said to pay in this event if B's mean is at least 0.03 s and 1 standard
error under A's; nothing is adopted either way. B with two or more off-tracks more than A: the second round is rejected. The new code path has not
run in the game: if test session 2 does not print the levels it tests around, the B attempts say nothing about it.

**Predicted.** B 0.00 to 0.20 s faster than A; best B lap 1:23.60 to 1:23.85; zero to three off-tracks in B; the pole not reached.

**Result (block 20270101_193530, read 22:35): passes narrowly within the event; no faster lap.** Test 1 kept +1.5 % in five regions and -1.5 % in
one; test 2, testing around that, raised two regions to +3 %, dropped two of the +1.5 % and added a second -1.5 %. The planned speeds in the B
logs differ from A's by those factors, so the new path ran. One off-track in test session 2, none in 16 attempts (64 laps clean).

| Arm (best clean lap, game time) | mean | fastest | attempts |
|---|---|---|---|
| A, round 1 levels | 1:24.156 | 1:23.832 | 4 |
| B, round 2 levels | 1:23.925 | 1:23.862 | 12 |

B - A = -0.231 s (standard error 0.11: 2.1 standard errors). By the rule written before driving the second round pays in this event. It is weak
evidence: the arms ran one after the other, and A's spread is one fast attempt (1:23.832) among three of about 1:24.26. The B mean is no better
than round 1 levels managed in the event before (1:23.873), and the best lap stays **1:23.821**. Predicted: B 0.00 to 0.20 s faster (got 0.23),
best B lap 1:23.60 to 1:23.85 (got 1:23.862, missed), pole not reached (held). Not adopted; the second round stays an option.

## Three more independent events for the qualifying time (written before driving, 2027-01-01, 22:37)

**Why.** The best lap with the speed test, 1:23.821, is 0.09 s above #33's qualifying 1:23.728. Attempts of one event agree within 0.11 s, while
events differ by more (fastest lap per event so far: 1:23.87, 1:23.91, 1:23.82, 1:23.86), so the chance lies in new practices, not in more
attempts. No new option and no code change.

**Event** (`passport_scripts_20261229/pole_events.sh`), three times: the normal practice, one speed-test session, 6 attempts with the kept levels.

**Rule.** The best clean lap of all 18 attempts is reported with the number of events it was the best of. Under 1:23.728 or 1:23.543: reached
**outside the protocol** (test session), best of seven events with a speed test on this track; not a measure of the driver's usual pace. Nothing
is adopted. A crash or a code fault stops the series.

**Predicted.** Best lap 1:23.74 to 1:23.90; about one chance in four of passing 1:23.728; the pole not reached.

## From optimal references to adaptive driving (user's guidance, 2027-01-02; offline work)

Research guidance: the driver stays frozen, the reserved track stays closed, no acceptance rule changes. Done from records at low priority while
the three qualifying events drove. Scripts (not published): `passport_scripts_20261229/resp_data.py`, `resp_why.py`, `resp_fit.py`,
`resp_curv.py`, `intermediate_model.py`, `spin_signals.py`, `event_compare.py`. **[T]** = read from output, **[I]** = inferred.

### Why the line moves paid [T]

Each confirmation's two arms on one common line, flying laps 2 to 4, whole lap to 60 m before the line; the time difference split into the part
from driven length and the part from speed held (standard errors over sessions).

| Set, B against A | Time, s | From driven length | From speed held | Metres driven | Easing, s a lap |
|---|---|---|---|---|---|
| Oschersleben moves, round 1 | -0.122 (0.015) | -0.075 | -0.047 (0.015) | -2.27 | -0.27 |
| round 2 | -0.058 (0.019) | -0.073 | +0.015 (0.019) | -2.24 | -0.08 |
| round 3 | -0.172 (0.029) | -0.074 | -0.098 (0.029) | -2.20 | -0.27 |
| Imola, the line rule (not adopted) | -0.032 (0.034) | -0.122 | +0.090 (0.035) | -3.68 | +0.34 |

- **The shorter path is worth what geometry says, every time** (0.07 to 0.12 s). **The speed part decides whether a set pays**, and it differs in
  sign. At Imola the path shortened as asked and the speed lost nearly all of it.
- By place (122 probe laps, a 0.4 m step inward): apex moves gain through both (mean -0.016 s = -0.009 length, -0.007 speed); entry moves
  (-0.0015 = -0.0066 + 0.0049) and exit moves (-0.0007 = -0.0055 + 0.0047) gain length and give most of it back in speed. The largest speed
  gains (apexes at 2,745 and 3,000 m) come with less easing.
- **The moves did not make up for running wide.** The car already runs inside the line it is given at apexes: by 0.41 m on average at
  Oschersleben and 1.05 m at Imola (corner to corner 0.7 to 1.0 m spread), and about on it at exits.
- What sets the speed part at a place is **not established**: correlation +0.34 with the car's own inside offset there and +0.47 with the room left
  beside it (the wrong way round for a kerb explanation), on 21 places.

### Does the driven line follow the given one? [T]

Fitted on the Oschersleben probe laps only (143): one gain 0.93; or a 10 m delay with gain 0.96; or a short filter. Judged on what it never saw,
root mean square error of the change in the car's offset from the common line, m, where the given line moved:

| B - A of | No change | Perfect following | Gain and delay | Filter | Closed-loop harness |
|---|---|---|---|---|---|
| round 1 | 0.354 | 0.168 | 0.163 | 0.153 | 0.195 |
| round 2 | 0.284 | 0.105 | 0.105 | 0.094 | 0.086 |
| round 3 | 0.270 | 0.095 | 0.082 | 0.084 | 0.064 |
| Imola line rule (other track) | 0.334 | 0.150 | 0.147 | 0.143 | 0.131 |

- **Moves carry through almost one to one.** A fitted response model adds little over assuming it (0.01 m or so), so there is nothing to build: a
  planner can take a small change of its line as driven. The change of driven length is predicted within 0.4 m by every form.
- **What is not ideal is the car's own offset from its line** (root mean square 0.64 m at Oschersleben, 0.53 m at Imola). The harness predicts its
  shape (correlation 0.82 and 0.84) but cuts more than the car does (measured = 0.52 and 0.63 of it; 0.36 and 0.29 m left).
- **Planning on the driven path does not explain corner speeds better.** One lateral-acceleration envelope fitted on one track's ten corners and
  read on the other's, predicted over demonstrated speed, spread: given line 0.144 and 0.040; driven path 0.177 and 0.054; harness path 0.181 and
  0.071 (Oschersleben to Imola, Imola to Oschersleben). Coarse (ten corners a track), but the first check fails, so nothing is built on it.

### Are intermediate quantities more predictable than time? [T]

The randomized speed interventions (50 corner cases with everything known beforehand), a ridge model on the practice's context and the line's
geometry against no effect and the training mean; held out by corner, by event and by circuit.

- **The average consequence carries over, the corner does not.** Asking 1.5 % more adds easing (+0.04 of the stretch) and slide (+0.6 degrees), and
  the training mean of each predicts that on the other track (easing error 0.043 against 0.058 for "nothing"). Ridge is about as good as the mean.
- Of 1.5 % more asked, the slowest point gets a median quarter.
- Time is predicted by nothing (0.093 to 0.129 against 0.094 s for "no effect").
- Two events agree on a corner's consequences of asking more hardly at all (time -0.05, easing +0.01, slide +0.08, lowest speed +0.35), and on
  asking less somewhat (time +0.52, speed +0.46).
- **Kept as diagnostics; nothing goes into the driver.** 50 cases, one penalty not tuned.

### How much freedom is there in the line? [T]

- Clean laps repeat within 0.06 to 0.09 m, so recorded laps cannot show what another line would give. Only deliberate moves can.
- Of 21 places read by the probes, 2 are flat (the 905 and 2,655 m exits: 0.4 m either way within 0.006 s), 7 are flat one way, and **at none is
  the line itself the best of the three**. The median larger effect is 0.016 s.
- **[I]** The Oschersleben line is still on a slope, mostly path length, not at the bottom of a valley with a band of equal lines around it. A
  family of acceptable lines has nothing to stand on yet. The CasADi family is not built: the point-mass model does not predict the speed part of
  a move, which is the part that decides.

### What the research offers here

- **Schwehn et al. (full text):** the signed gap between planned and driven line, on a 1 m grid, shifts the planner's bounds lap by lap; 116.7 to
  114.9 s in five laps, simulation only. Their planner's line is the better one and the tracker's error spoils it. **Here that is not so:** inward
  moves past the planned line still pay, and an earlier steering change that followed better was slower. Taken over unchanged, it would push the
  line outward at apexes to undo the cutting. **[I] Not built.**
- **Multiple-model robustness (not read):** the harness does not rank speed requests rightly, so an ensemble of it would be agreement between
  inaccurate models. Of the narrower quantities asked for first, tracking error passes (above); the harness has no easing or saturation states.
- **Phase portraits (abstracts only):** the stable envelope there is bounded by the greatest rear slip angle and the yaw rate the road can hold;
  both are tried as warnings below.

### Which signal warns of a spin? [T]

1,386 recorded sessions; thresholds and the usual yaw rate from the earlier half, judged on the later half (3,243 clean laps, 30 spins: 19 single
snaps, 11 weaves). Spin: an off-track with sideslip over 12 degrees just before. The table: spins warned at least 0.2 s / 0.5 s before 12 degrees,
at a threshold set for 0.2 false alarms a clean lap on the earlier half.

| Signal | False alarms a lap (later half) | Seconds on a lap | Single snaps, of 19 | Weaves, of 11 |
|---|---|---|---|---|
| Sideslip | 0.38 | 0.096 | 16 / 9 | 10 / 9 |
| Sideslip led by 0.3 s of its rate | 0.19 | 0.025 | 17 / 10 | 10 / 8 |
| Rear slip angle | 0.40 | 0.086 | 18 / 10 | 10 / 9 |
| **Rear slip angle led by its rate** | **0.16** | **0.023** | **19 / 10** | **10 / 9** |
| Yaw rate away from the usual there | 0.18 | 0.033 | 8 / 5 | 9 / 8 |
| Sideslip plus that | 0.06 | 0.007 | 11 / 9 | 10 / 8 |
| Yaw rate times speed (the road's limit) | 0.10 | 0.012 | 10 / 7 | 8 / 6 |

- **Rear slip angle led by its rate** warns of 29 of 30 spins by 0.2 s and 19 by 0.5 s, on 0.16 false alarms a lap: single snaps too, which the
  weave guard never saw (as driven it acts on 9 of 50 spins).
- Where very few false alarms are wanted, sideslip plus the yaw rate away from the usual is the cleanest (0.06 a lap, 21 of 30 by 0.2 s).
- **Limits.** A spin is defined by sideslip, which favours signals built on it. 0.2 s is about what the pedals need to move. **A warning is not a
  saving:** nothing shows that any response at that moment would keep the car on the road. Only emerging instability is tested; recovery under way,
  the zero crossing and completion are not. No guard is changed. A live test would have to count spins prevented, which at about one spin in a
  hundred or more laps needs far more laps than a cost screen.
- The earlier cost screen's missing B attempt (an out-lap off-track, the guard never having acted there) does not show that the guard caused it,
  and it does limit what that screen says about reliability.

### Recommendation and predictions for the next unfamiliar track (written 2027-01-02, about 00:55; nothing of that track read or driven)

**Recommendation (the decision is the user's):** authorise stage 5 with the frozen driver as it stands, without waiting for stage 4's bar (the
pole in five of six attempts), which the frozen driver does not reach. Stages 4 to 6 stay on hold until then; this document changes no plan.

**Kept apart in the report, never mixed:** (1) the line and speeds the tools make by themselves; (2) after the protocol's one practice; (3) the
unchanged qualifying driver's best clean attempt lap, which is the figure the plan's marks judge; (4) anything from longer preparation (speed
test, line moves), only if authorised separately. The marks are as agreed ("Arrives"; "Learns": within 2 % of the record, 1:56.654, which is
1:58.99). The 16 L its attempts need is still to be agreed (rule 7).

**Predictions, from the two development tracks:**
- Practice finishes its ten laps and both attempts are clean on their counted laps. More likely than not, not certain.
- The best attempt lap is 3 to 4.5 % from the record (about 2:00.2 to 2:01.9): **"Learns" is missed.**
- The car runs inside the line it is given at apexes, by 0.4 to 1.0 m on average.
- The harness, run on the automatic line, follows that offset with a correlation of 0.7 or more, and overstates its size.
- A failure will be read by part: speed asked against demonstrated (planner), offset from the line (tracker), the ceiling's climb (learning),
  easing and slides (stability).

### The three more events: result and comparison (block stamps 20270101_223713, 235837, 20270102_012004; read 02:45)

**Best lap of the 18 attempts: 1:23.795** (event 3, fourth attempt), **0.067 s above #33's qualifying 1:23.728** and 0.25 s above the pole.
Neither reached. It is the best of seven events with a speed test on this track, set **outside the protocol**, and not the driver's usual pace.
(Lower times, 1:23.67 to 1:23.70, were driven earlier with the speed margin, which failed its Imola check and is withdrawn.) Nothing is adopted.
All laps clean: 72 attempt laps, 24 test laps, 30 practice laps. Predicted: best 1:23.74 to 1:23.90 (held), one in four under 1:23.728 (did not
happen), pole not reached (held).

**Disturbance.** While event 2 drove, replaying the corpus raised control samples later than 30 ms from about 0.2 % to 0.5-0.8 % (median
unchanged). No lap-time effect is visible (its best is 1:23.821), but event 2 was not driven on an idle computer.

**Section 9 of the guidance: what differs between independent events** [T] (five events on the round 3 line; `event_compare.py`, `event_levels.py`).

| Event | Speed test kept, % at the ten corners | Best lap | Median of attempt bests (SD) | Best on attempt |
|---|---|---|---|---|
| 20270101_164718 | +1.5 0 +1.5 +1.5 0 -1.5 0 +1.5 +1.5 -1.5 | 1:23.821 | 83.879 (0.033), B | 8 of 16 |
| 20270101_193530, test 2 | 0 +1.5 +1.5 +3 +3 0 0 0 -1.5 -1.5 | 1:23.832 (A, test 1's levels) | 83.920 (0.039), B | 3 of 16 |
| 20270101_223713 | 0 +1.5 +1.5 +1.5 0 -1.5 0 0 0 0 | 1:23.901 | 83.970 (0.041) | 6 of 6 |
| 20270101_235837 | +1.5 +1.5 +1.5 +1.5 0 -1.5 0 0 +1.5 0 | 1:23.821 | 83.856 (0.030) | 2 of 6 |
| 20270102_012004 | 0 0 0 +1.5 +1.5 -1.5 0 -1.5 0 +1.5 | 1:23.795 | 83.847 (0.085) | 4 of 6 |

- **Practice is not where they differ.** The speed asked at each corner on the last practice lap agrees between the five events within 0.3 %.
- **The speed test's picks are.** Each event's best laps differ from the events' mean mostly at the first corner (445 m: -0.08 to +0.08 s) and the
  last (3215 m: -0.11 to +0.12 s); elsewhere within 0.05 s. Over 50 attempts, a corner's own stretch and the next took less time where +1.5 %
  was asked at 445, 1410, 1625, 1890 and 3215 m (0.04 to 0.15 s), no less at 905 m, and more at 3000 m (+0.05 s); -1.5 % cost time at 3000 m
  (+0.13 s) and 3215 m (+0.04 s). Some groups compared are only 4 to 12 attempts. Two events kept
  -1.5 % at the last corner and lost about 0.1 s there. The test has about two laps per level and corner, and its picks disagree between events
  at most corners. [I] Its picks are noisy.
- **Limits.** Observational: a handful of level sets, each tied to an event or an arm, and looked at after the fact. It is no basis for combining
  picks, which would also be a per-corner speed map carried between events, against the rules. A test with more laps per level is untried; it
  would be more preparation outside the protocol.
- **Execution** is the rest: attempts of one event spread 0.03 to 0.09 s (standard deviation), and the events' best laps span 0.11 s.

### Would more test laps choose better? Not shown; and a spoiled lap fixed (read 02:55; offline) [T]

The section above took the speed test's disagreement for too few laps. Checked on the six test sessions on this line before building anything
(`speedtest_reliability.py`: picks made from k sessions pooled, scored on a session left out, summed over the ten corners).

| Sessions pooled for the pick (6 test laps each) | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Time saved on the left-out session, s (standard error about 0.1) | -0.02 | +0.03 | +0.02 | +0.02 | +0.03 |

- **No support for a longer test**, so none is built or driven. The check is weak (its error is as large as the gain sought), so it does not show
  that more laps cannot help, and it pools across events: if a corner's answer belongs to the event, it asks the wrong question.
- All six sessions pooled: 1.5 % slower lost time at most corners; 1.5 % faster gained 0.07 to 0.08 s at 1410 and 1625 m and about nothing
  elsewhere. **Unexplained:** those add to under 0.2 s, while kept levels measured 0.23 to 0.39 s within events.
- **Defect found and fixed.** One off-track lap among the six (the second test of 20270101_193530) set two of its picks. `speedtest.judge` now
  leaves out a lap more than 1.5 % of a lap slower than the test's own trend. On the six recorded sessions only that one changes: its 1625 m is asked
  +1.5 % instead of +3 %, and 2745 m keeps its +1.5 % instead of losing it. Offline checks 307, none failed; not
  driven, and it acts only when a test lap is spoiled.

### The spin signal on out-laps (the guidance asked for them separately; `spin_outlaps.py`) [T]

The table above judged flying laps only. Same signal and threshold (set on flying laps), lap 0 of the recorded sessions:

| | Out-laps | Off the road | Of those, spins | Spins warned 0.2 s / 0.5 s ahead | False alarms a clean out-lap |
|---|---|---|---|---|---|
| Earlier half | 704 | 7 | 4 | 4 / 0 | 0.004 |
| Later half | 712 | 6 | 4 | 4 / 2 | 0.006 |

The six later out-lap offs each cost the whole session (no flying lap followed). As above, a warning is not a save, and nothing is changed.

## Up to three two-round speed-test events for the qualifying time (written before driving, 2027-01-02, 02:56)

**Why.** The best lap, 1:23.795, is 0.067 s above #33's qualifying 1:23.728. The second test round can ask up to 3 % faster where the first kept
1.5 %; it has been driven in one event only (B - A -0.23 s, SE 0.11, weak), with a spoiled lap in its second test that is now left out. These
events are more draws at the target and a replication of the second round. No new option; the driver is frozen.

**Event** (`passport_scripts_20261229/pole_two_rounds.sh`): the normal practice; test round 1; attempts 1 to 3 (A, round 1 levels); test round 2;
attempts 4 to 9 (B, round 2 levels). Arms run one after the other (the second round overwrites the first's levels).

**Rule.** Best clean attempt lap (game time, both arms), reported with the number of events. The series stops after an event with one under
1:23.728, after three events, or on a block that does not end cleanly. Under 1:23.728 or 1:23.543 is reached **outside the protocol**, as extended
preparation. The second round is said to replicate if B's best-lap mean, pooled over the events with equal weight, is at least 0.03 s and 1
standard error under A's. B with two or more off-tracks more than A: rejected. Nothing is adopted.

**Predicted.** Best lap of the series 1:23.74 to 1:23.86; about one chance in four that some event passes 1:23.728; the pole not reached.
B - A between -0.2 and 0 s.

**Result (blocks 20270102_025710 and 045800, read 06:59): the qualifying time is reached, outside the protocol.** The series stopped after
the second event. **Best lap 1:23.630** (event 2, eighth of nine attempts, round 2 levels), **0.098 s under #33's 1:23.728** and 0.087 s above
the pole, which is not reached. Eight laps in five of that event's six B attempts were under 1:23.728. It is the best of nine events with a
speed test on this track, after two test sessions beyond the ten-lap practice: extended preparation, not Passport's protocol, whose best stays
1:24.01. Nothing is adopted.

| Event | A, round 1 levels: mean of attempt bests / fastest | B, round 2 levels: mean / fastest | B - A, s (SE) |
|---|---|---|---|
| 20270102_025710 | 1:23.932 / 1:23.910 | 1:23.792 / 1:23.771 | -0.140 (0.015) |
| 20270102_045800 | 1:23.813 / 1:23.792 | 1:23.685 / 1:23.630 | -0.128 (0.028) |

- **The second round replicates:** -0.134 s pooled (SE 0.016); -0.23 s in the one event before.
- Every lap clean, no off-track event: 72 attempt laps, 32 test laps, 20 practice laps.
- **Checked:** the fastest attempt's settings are those of the other events' fast attempts but for the random seed; same fuel load; the same
  distance driven (3619 m); no impact or track-limit event; control samples later than 30 ms 0.19 %.
- Predicted: best 1:23.74 to 1:23.86 (missed, faster), one in four for the qualifying time (happened), pole not reached (held), B - A -0.2 to 0
  (held).

## Up to three three-round speed-test events for the pole (written before driving, 2027-01-02, 06:59)

**Why.** The best lap, 1:23.630, is 0.087 s above the pole. A third test round asks around what the second kept, by the same code and options
(a second round loads whatever the event memory holds); levels stay within 3 % of the plan. Off-protocol preparation, three sessions of it.

**Event** (`passport_scripts_20261229/pole_three_rounds.sh`): the normal practice; test rounds 1 and 2; attempts 1 to 3 (A, round 2 levels);
test round 3; attempts 4 to 9 (B, round 3 levels).

**Rule.** Best clean attempt lap (game time), reported with the number of events. The series stops after an event with one under 1:23.543, after
three events, or on a block that does not end cleanly. The third round is said to pay if B's best-lap mean, pooled over the events, is at least
0.03 s and 1 standard error under A's. B with two or more off-tracks more than A: the third round is rejected. Nothing is adopted; the driver is
unchanged.

**Predicted.** Best lap of the series 1:23.58 to 1:23.75; about one chance in ten of passing 1:23.543; B - A between -0.1 and +0.05 s; some
off-tracks in the third test round or in B are possible, as corners get asked up to 4.5 % faster while testing.

**First start aborted (07:31), restarted 07:34 under the same rule.** After test round 1 of the first event (8 laps, all clean) the navigator
could not leave the session (stopped at the exit confirmation) and left the game open; no attempt lap was driven, so no result is affected. The
game was closed with the navigator and the game folder restored. The series script now also stops if the game is left open.
