# Rapid experiments and one-lap qualifying (plan M)

**Status: archived 2026-12-24, 12:10, at the user's word; replaced by `docs/plan-passport.md`. In force from 2026-12-23 to then; kept as a record, and its way of trying a lever is still used.** Where it ended: `docs/plan-m-lever-ledger.md`, "Where plan M stopped". The short form was "Plan now" in `docs/current-mission.md`; this file holds the method, the rules and the reasons. "Now" and "Plan now" in the
tables below mean the plan before it, kept there as a record. Two ideas of the user: (1) find what makes the car faster with the fewest laps, push it until its gain runs out,
then take the next lever; (2) a qualifying time is one lap, not an average.

## In short

1. **Qualifying is judged by its best clean lap.** By that measure **the pole is beaten**: 1:45.417 and 1:45.334 against 1:45.593.
2. **Practice and the race are judged by steadiness** over many laps. That stays as it is.
3. **Finding speed and proving speed become two jobs.** Finding is fast and loose: one 15-minute session per first answer. Proof is paid once, for everything found together.
4. **A lever is judged where it acts**, because the time through the changed part of the track can be up to ten times less noisy than the lap.
5. **A lever that works is pushed** until it stops paying, then kept in a *challenger*; the next lever starts from there.

## What a qualifying time is

A qualifying lap is the best lap of a few attempts, each started fresh: new tyres, little fuel, one warm-up lap, one or two laps flat out. The pole (Ferrari 550, Imola 2004) was one such lap.
"Plan now" asks for something else: the *average* of every counted lap under the pole, in two events in a row (*pole pace*). No real qualifying driver is held to that. That measure was
right for comparing two drivers and wrong as the qualifying target.

| | What counts | How it is judged | Where we stand |
|---|---|---|---|
| **Practice** | steady laps while the tyres last; learning | all laps driven | works; 10 laps |
| **Qualifying** | the best clean lap of a few fresh attempts | (a) our best lap; (b) how often a fresh attempt beats the pole | (a) **1:45.334**, pole beaten by 0.26 s; (b) `optimum-m1` 7 of 21 attempts |
| **Race** | steady, clean laps while the tyres last | average of laps 2 to 10 on 50 L | 1:45.934, faster than the real MC12's best race lap (1:48.202) |

**Restarting is not a trick, and we already do it.** Real drivers return to the pits for new tyres and go again. Every qualifying session here is already a restart with fresh tyres and 18 L. What was wrong is
that the results were averaged instead of taking the best.

**What the 21 fresh attempts of `optimum-m1` show** (seven events, all counted laps clean):
- 7 attempts (33 %) had a lap under the pole. Four events of seven had at least one in their three attempts.
- They come in groups: one event gave three of three, three events gave none in nine attempts. **Events differ more (0.10 s) than attempts inside one (0.065 s), mostly by what practice hands over** (found the same evening, plan 13 "First steps of the rapid plan"): the plan it
  leaves, section factors included, goes with the event's best lap at 0.92 over eleven events, and one practice with a late spin made its whole qualifying 0.65 s slower.
- The best lap was the 2nd, 3rd or 4th flying lap in 1, 9 and 11 attempts. The first flying lap, on tyres still cold, is over a second slower: it is the warm-up lap.
- With the warmth scale 3 of 4 attempts so far were under the pole (two practices: promising, too few to say).

**New qualifying goals:**
1. *Record:* a clean lap under 1:45.334, then 1:45.2, then 1:45.0.
2. *On demand:* an event of three attempts beats the pole nearly every time (nine events in ten), where it now does in four of seven. Calculated from the same events, that takes about **0.10 s** more speed with three fast laps per attempt; with two, **up to 0.25 s**, if the lighter car gives nothing back (0.10 s then gives about 7 in 10). The first steps (below) show where between the two we are. This is what "dependable" should mean in qualifying. It is estimated from the attempts driven anyway (how practices and attempts scatter), never driven for its own sake, and reported as an estimate.

## The qualifying attempt

- **Now:** out lap, warm-up lap, three fast laps, 18 L, 10 minutes. **Agreed for the new plan:** out lap, warm-up lap, two fast laps, 15 L (FuelSetting 14; 14.1 L needed with the reserve), about 8 minutes, then restart.
- **Do not expect much from the fuel alone:** laps 3 and 4 differ by 0.02 s on average although the 4th is 3.4 L lighter, and earlier two-lap runs on 12 L (plan 12, L.54 and L.61) were clean but no quicker than longer ones: the lighter car had cooler tyres. The gain is more attempts an hour.
- **What it costs, to be measured:** the 4th flying lap was the best one in 11 of 21 attempts. Counting only laps 2 and 3 of the same attempts, 5 instead of 7 were under the pole, in 2 events instead of 4. The lighter car should
  give some of that back. So the first steps drive both kinds in turn on one practice, and old and new attempts are never mixed in one comparison. If two fast laps turn out clearly worse, the user hears it before the plan goes on with them.
- **An attempt may be risked** (agreed). Only the best lap counts, so a spoiled attempt costs 8 minutes, not the event. The driver may then use a faster setting for those two laps than for a race: closer to its slide limits, more speed
  where it still pays. Levers were turned down so far for costing steadiness; for one lap some may be worth another look. The counted lap itself must be clean, as now, and so must the
  **last corner before it**: a track limit anywhere from braking for that corner to the line voids the lap that starts there, because a wide exit carries extra speed over the line. Any other fault on the warm-up lap does not matter. An attempt ends when the car is stuck or after two off-tracks;
  an attack setting that spoils more than one attempt in three is too much (the proof allows two in six).
- **Levers only a one-lap run has:** how hard the warm-up lap works the tyres (the out lap stays as it is; changing it is the user's decision); how its last corner is driven (inside the limits), since it sets the speed over the line; the two-lap attack setting; tyre pressures for two laps instead of ten
  (+10 kPa was slower before, on an older driver; any setup change is the user's decision).

## Why not simply wait for a record lap

One fast lap answers "what is our time?" fully. It answers "did this change help?" badly, because `optimum-m1` unchanged also gets lucky (63 laps; inside a session they scatter by 0.09 s, events by 0.12 s):

| True gain of the change | Chance that one event (9 laps) beats `optimum-m1`'s 1:45.417 | ... beats 1:45.334 |
|---|---|---|
| 0.00 s (useless) | 13 % | 4 % |
| 0.05 s | 23 % | 9 % |
| 0.10 s | 35 % | 16 % |
| 0.20 s | 64 % | 40 % |

After five useless changes the chance of a false "record" against 1:45.417 is about half, and a good 0.10 s change shows no record two times in three. So **a record lap always counts as our time, and always starts a closer look at the
change; the time at the changed place decides whether the change did it.** In the alternate-lap screen of 2026-12-22 (12 counted laps) the lap time said -0.042 s, error 0.066: nothing. The changed corner said -0.029 s, error 0.006:
clear. (Another place in the same screen had an error of 0.032: noisy places need a repeat or a larger dose.)

## The loop

**A block** is one run of the game, about 3 hours: one practice (21 minutes), then short sessions on that practice's memory: four qualifying attempts and about eight test sessions, enough for about five levers. This keeps the event-scoped memory rule.
**Every block has two attempts of `optimum-m1` on its practice**, one at the start and one at the end. Events differ by 0.10 s, so a challenger's attempt says nothing unless the present driver has driven on the same practice.
**Practice is always driven by plain `optimum-m1`;** the levers act in the sessions after it. If they also changed practice, they would change what is learned, and the comparison with it. Recording something for a lever without driving differently is allowed (the warmth scale needs the tyre temperatures of practice).
**The challenger starts as `optimum-m1`.** Its first candidate is the warmth scale, which was on for the 1:45.334 lap; the running test decides, read by best laps: it goes in if its attempts are on average faster by more than their error (about 0.06 s, three against three on two practices), else it stays out.

| Step | What is driven | Time | Question |
|---|---|---|---|
| 0 Look | nothing | up to an hour | Is there time to win here, and has this form failed before? (the ranked list of "Plan now", next step 2) |
| 1 Touch | one 7-lap session on 28 L; laps 1 and 2 are not counted, laps 3 to 7 are A B A B A (next time B A B A B) | 15 min | Does it change what it should, and is its place faster? |
| 2 Push | A is the amount found so far, B the next one up (twice, then half as much again) | 15 min each | Does the extra step still add time? |
| 3 Attack | what worked goes into the challenger; after the block's levers, two qualifying attempts with it | 8 min each | Clean? A new record? Is the challenger ahead of `optimum-m1` over all blocks so far? |
| 4 Prove | the challenger against `optimum-m1`, see below | about 3 h | Is it the new qualifying driver? |

*Why lap 2 is not counted:* it is on average 0.14 s slower than laps 3 and 4, which are alike. Counted, it would make whichever arm drives it look slow. In A B A B A an even drift cancels. Five laps are few: the error at a place is about
1.6 times that of the 12-lap screen above, so 0.01 s at a quiet place and 0.05 s at a noisy one. The error used in the rules is that of the lever's places added together, measured once from the 63 laps on file; five laps are too few to estimate it afresh.
*Corrected in use (2026-12-23):* for all braking zones together that gives 0.033 s, but 45 ordinary seven-lap sessions of several drivers, read as if they had been A B A B A, scatter by 0.051 s. So a gain between two and three times the printed error is a reason to repeat, not a proof.
*Gears first:* before a session is judged, the gears must be the same on all its laps (the report prints those that differ). One flipped downshift was worth 0.12 to 0.17 s, more than most levers.

*The lever's places are named before the session:* everywhere it acts, each with the stretch after it, added up. Behind the last corner that stretch runs over the line into the next lap and is counted with the corner. Choosing the best-looking corner afterwards would find a "gain" in pure noise, and since a lever is a general rule it usually acts in
several corners. A lever that acts only at a noisy place needs 0.10 s there to show in one session, or about four sessions for 0.05 s: take it later or in a larger dose.

In step 1, A is always the challenger as it stands and B the same with the new lever, so a lever is judged on top of those already in.

**Step 1, after each session:**
- **Follow** if the car changed as intended **and** its places together are at least 0.03 s faster and by more than twice the error; **or** a B lap was a clean record and its places are not slower.
- **Repeat once** if in between, and judge both sessions together by the same rule (the error is then 0.7 times as large). What is still in between is dropped.
- **Drop** if the car did not change (mend it once, or leave it), if its places are not faster, or if the rest of the lap loses more than twice its own error (about 0.17 s). A smaller loss there proves nothing: a harmless lever looks as if it gave 0.05 s back in one session of four. What happens right after a place is already counted with it.
- **A lost lap** (a track limit, also at the last corner before the lap, or a spin) gives no time but is counted. Leaving it out silently would make a risky lever look faster, since the untidy laps disappear. A slide that stays on the track is timed like any other lap: if it costs time, the time shows it.
  One lost B lap in a session marks the limit: the lever is repeated with a smaller amount. Two, and it is dropped.

**Step 2, until its gains run out:** go on while each step adds at least 0.02 s at its places (where they are noisy, judged after a repeat); stop at the first that adds nothing or loses a B lap, and keep the amount before it. At most four sessions before the next lever gets its turn. A lever that is only on or off goes straight to step 3.

**Step 3, how the whole lap is judged:** one attempt against one has an error of 0.09 s, so it can show a record or a spoiled lap, not whether the challenger is faster. The attempts are therefore pooled: each block gives the challenger's average best lap minus `optimum-m1`'s on that practice (two against two; error 0.065 s after one block, 0.046 s after two, 0.038 s after three). An attempt without a clean lap is noted as a miss and driven again, as in step 4. While the challenger grows, the pooled figure lags behind it, on the safe side. Attempts beyond these two are for the record only and stay out of the pool. What follows after two blocks is under "What to expect".
*Added in use (2026-12-23), corner by corner:* a whole lap can be ahead while one corner loses. In block 210321 the challenger was 0.16 s ahead and lost 0.15 s at 1000 to 1420 m; mended, it was 0.45 s ahead. So after its attempts the report compares every corner with `optimum-m1`'s on the same practice, and a corner that loses
over 0.03 s and over twice its error is explained, and mended if it can be by a general rule, before a proof. (With eleven corners in the table, chance alone names one in up to two readings of five, so a cause in the logs is needed, not the number alone.) The mended challenger drives two fresh attempts on that practice; those count for it in the pool.
*Added in use (2026-12-24), levers found on a practice:* a lever pushed to its limit on one practice may be past it on another, because practices hand over corner speeds 1 to 4 % apart. So an amount is set a step inside the edge or given a ceiling, and the attempts on the practice where it was found do not count as one of the two blocks.
*Also:* a lever judged only in its own corner can lose in the next one. The report's "rest of the lap" and the section table decide, not the corner alone.

**Step 4, a proof that fits qualifying:** the next three practices, none left out unless the game or the recording failed; on each, two attempts of either driver, in the orders A B B A, B A A B, A B B A (six against six, about 2 hours 40 minutes). Compare the **best clean lap of each attempt**. The challenger becomes the qualifying
driver if its six best laps average **at least 0.08 s faster** and it beats the pole in at least as many attempts. An attempt without a clean lap is a miss and is driven again for the average; more than two of the challenger's six
missed, and it fails. Behind after two practices, it stops there. Taken up when the pooled attempts of step 3 put the challenger 0.1 to 0.15 s ahead after at least two blocks. Those attempts chose the challenger, so they do not count in the proof.
*Passed:* it becomes the qualifying driver and takes `optimum-m1`'s place as the reference in later blocks and proofs; practice stays `optimum-m1`'s, because the levers do not act there. *Failed:* the same challenger is not proved again, since repeating the test until
it passes would let luck in; it goes on as the working copy and may try again once new levers have put it further ahead.
**First proof, passed 2026-12-24:** 0.348 s (`docs/plan-m-lever-ledger.md`, "The proof"). The qualifying driver and reference became `optimum-q1`.
**Second proof, passed 2026-12-24:** 0.410 s, no miss (the same file, "The second proof"). The qualifying driver and reference is now `optimum-q2`; where this file says `optimum-m1` attempts, read `optimum-q2`.

*Why 0.08 s:* on one practice an attempt's best lap scatters by 0.065 s (seven events of `optimum-m1`), the same when only laps 2 and 3 count, so six against six has an error of 0.038 s; 0.08 s is about twice that. (Added 2026-12-24, from the pairs of attempts in both proofs and two blocks: 0.067 s over 16 pairs, but `optimum-q1` 0.05 s over eight and `optimum-q2` 0.10 s over five. With 0.10 s, six against six has an error of 0.06 s.) How often it passes:

| True gain | 0.00 s | 0.05 s | 0.08 s | 0.10 s | 0.15 s | 0.20 s |
|---|---|---|---|---|---|---|
| Passes | 2 % | 21 % | 50 % | 70 % | 97 % | 100 % |

*What it gives up:* a useless challenger gets through about once in fifty instead of once in several hundred, and three practices are few. *What catches it:* `optimum-m1` stays available, and every later proof measures the
driver again. *Where it does not work:* a change to how practice learns. Both drivers cannot share a practice then, and practices differ by far more than attempts; such a change keeps the present matched events and pass rule.
**The race keeps its present rule**, and the present pass rule stays for anything judged by steadiness. A new qualifying driver changes nothing in the race: `optimum-m1-race` stays until a lever passes the race rule itself.

**What keeps it honest:** gains found this way look larger than they are and do not simply add up, so the whole lap is checked over the blocks (step 3) and then proved with fresh attempts (step 4). One ledger line per try, failures too. Every counted lap clean, on the game's timer.
Unchanged: Simulation mode, no aids, human-like inputs, event-scoped learning, no commands for particular corners (a lever may be tried at one place, but enters the challenger only as a general rule), practices not picked by their luck.

## What it saves

| | Now | Proposed |
|---|---|---|
| First answer on a lever | 0.7 to 4 hours | 15 to 30 minutes |
| Levers tried in 3 hours | about 1 | about 5, pushing included |
| Proof for qualifying | up to about 15 hours, often undecided | about 3 hours, for the whole challenger |

(Estimates from today's session times.)

## Limits

- **Changes to how practice learns do not fit the loop.** They cannot be switched from lap to lap, need a practice of their own each time, and keep the slow pass rule. They wait, unless the search for why events differ points there.
- **A lap can affect the next** (tyre temperature, speed at the line). A lever that heats the tyres is tested by whole attempts in turn instead of by laps.
- **A small gain spread evenly over the lap** (0.03 s) cannot be seen in 15 minutes. It waits, or joins on physical grounds, marked as such.
- **A block has about 13 sessions in one run of the game** (the first one drove 19 without trouble, 2026-12-23; before it the most was four). If the game closes, the practice memory is void (standing rule) and the block ends. The lever tests already driven count; its attempts count in the pool only if both drivers have the same number.

## What has to be built

1. **Lap switch:** changes named driver options at the start line, lap by lap, and logs which arm each lap was. **Built 2026-12-23** (`--optimum-lap-alt 3:ABABA --optimum-alt-arg NAME=VALUE`). An earlier version of this file said a switch existed for one learner lever only; plan H had a general one (`--optimum-brake-alternate`), but it also puts back the plan of the session's start, which would wipe out what practice learned, so the new one changes the named options and nothing else. It works for options the driver reads while driving; one that is fixed when the session starts is compared by whole attempts instead (A B B A, about half an hour), still at its places.
2. **Several arms in one event:** a list of sessions, each with its own options, laps and fuel, where the next is chosen after reading the last, without a new practice (the queue now knows A and B, fixed beforehand, and gives B's options to the practice too, which has to be separable). **Built 2026-12-23:** `scripts/gtr2-block.py` (`start`, `add attempt`, `add touch`, `status`, `stop`), offline tests in `scripts/test_block.py`; not driven yet.
3. **Fast report** right after a session: physical change, local gain with its error, rest of the lap, best clean lap against the record and the pole, verdict. It has to know where on the lap a track limit fell, for the last-corner rule (the lap records only count them; the events log has the place).
4. **Ledger** of tries.

About an hour to build and test offline, then a short check of each part in the game.

## First steps

1. Finish the running warmth test, read it by best laps as well (that a cold first lap stays clean no longer matters in qualifying, only in the race); then offline, without a lap: the ranked list of lost time; the real noise at every place, from the 63 laps on file; and what makes events differ.
2. Build the four parts. One practice; on it one 7-lap session with A and B **identical**, to check that the switch does nothing by itself, and four attempts of `optimum-m1` in turn: 18 L with three fast laps, 15 L with two, 15 L with two, 18 L with three. That is its new starting point and shows what the shorter attempt costs. **Done (block 162240):** the shorter attempt costs nothing that shows (1:45.931 against 1:45.954 on average, two each).
3. The first block: one practice, one attempt of `optimum-m1`, the three highest-ranked levers with one session each, the best one pushed, two attempts with the challenger for a record under 1:45.334, one more attempt of `optimum-m1`.

## What to expect

A rough model of the loop (levers worth 0.03 to 0.10 s at their first amount, each further step half as much, gains adding up to 70 %; ten levers in two blocks, about 6 hours of driving):

| Levers that work | Average gain after ten | Range (1 in 10 below, 1 in 10 above) | Chance of 0.08 s or more |
|---|---|---|---|
| 1 in 10 | 0.05 s | 0.00 to 0.14 s | 31 % |
| 1 in 5 | 0.11 s | 0.00 to 0.23 s | 58 % |

So far in plan M about 3 of some 20 driving changes tried in the game have held (my count), between the two rows. So ten levers may well bring the challenger ahead, but they promise neither goal: *on demand* needs 0.10 to 0.25 s, and with four challenger attempts
in two blocks a record under 1:45.334 comes about one time in ten at 0.05 s and one in five at 0.10 s. Twice the blocks and attempts nearly double that (19 and 36 %).

**After two blocks, about ten levers,** by the pooled attempts:
- *Ahead by 0.1 s or more:* the proof.
- *Ahead by less:* the challenger stays the working copy, unproven, and the larger designs (local optimal control, progress-based trajectories) are built on it.
- *Not ahead:* back to `optimum-m1`. The one lever with the clearest gain gets a block of its own beside the larger designs, because a challenger that is really 0.05 s faster looks no faster one time in seven. The others stay in the ledger.

## What it changed in "Plan now"

- **Milestones:** *pole lap* is reached and is the qualifying target met; *pole pace* (the average) leaves the goals and stays only as a yardstick for comparing drivers; new are *record* and *on demand* as above.
- **Aim:** no longer "0.14 s short of the pole". Qualifying is 0.26 s under it at best; the work is a faster best lap and getting it on demand.
- **Its item E, "then build":** the 0.05 s gate and the shared-practice screen give way to steps 1 to 3; the ranking sets the order.
- **Step 6:** the qualifying proof above replaces matched events for levers that act in qualifying; learner changes keep them. Race rule unchanged.
- **Standing texts to follow:** "qualifying must be clean" becomes "the counted lap and the last corner before it must be clean"; the qualifying protocol becomes 15 L and three flying laps, in the event runner's defaults too; matched events for learner changes keep 18 L and four flying laps (`--quali-laps 4 --fuel 17`), so that they stay comparable with the seven on file. The pass rule's text ("no alternate-lap adoption route") gets one exception, the proof of step 4 for qualifying levers; alternate laps still adopt nothing, they only find.

## Decisions

Decided (user, 2026-12-23): qualifying is the best lap or two of a fresh attempt, not an average; **only the counted lap must be clean**; **15 L per attempt**, with a warm-up lap and two fast laps; **the qualifying proof of step 4** (six best laps against six, 0.08 s) for changes that act in qualifying; **the last corner before the counted lap must be clean too**. The present
pass rule stays for changes to how practice learns, and the race rule stays.
The rest (the loop, the challenger with provisional changes, the goals *record* and *on demand*) was put in force the same day.
