# Draft: rapid experiments and one-lap qualifying for plan M

**Status: a proposal under the user's review (2026-12-23, second version); four points are decided (last section). Not in force until it is moved into "Plan now".** The plan in force is "Plan now" in `docs/current-mission.md`;
nothing there has been changed for this. Two ideas of the user: (1) find what makes the car faster with the fewest laps, push it until its gain runs out,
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
- They come in groups: one practice gave three of three, three practices gave none in nine attempts. **What practice learned decides more than the attempt.**
- The best lap was the 2nd, 3rd or 4th flying lap in 1, 9 and 11 attempts. The first flying lap, on tyres still cold, is over a second slower: it is the warm-up lap.
- With the warmth scale 3 of 4 attempts so far were under the pole (two practices: promising, too few to say).

**New qualifying goals:**
1. *Record:* a clean lap under 1:45.334, then 1:45.2, then 1:45.0.
2. *On demand:* an event of three attempts beats the pole nearly every time (nine events in ten), where it now does in four of seven. This is what "dependable" should mean in qualifying.

## The qualifying attempt

- **Now:** out lap, warm-up lap, three fast laps, 18 L, 10 minutes. **Agreed for the new plan:** out lap, warm-up lap, two fast laps, 15 L (13.5 L needed), about 8 minutes, then restart.
- **Do not expect much from the fuel alone:** laps 3 and 4 differ by 0.02 s on average although the 4th is 3.4 L lighter. The gain is more attempts an hour, and tyres that see their two best laps only.
- **An attempt may be risked** (agreed). Only the best lap counts, so a spoiled attempt costs 8 minutes, not the event. The driver may then use a faster setting for those two laps than for a race: closer to its slide limits, more speed
  where it still pays. Levers were turned down so far for costing steadiness; for one lap some may be worth another look. The counted lap itself must be clean, as now, and
  an attack setting that spoils more than half its attempts is too much.
- **Levers only a one-lap run has:** how hard the warm-up lap works the tyres; how the last corner of that lap is driven, since it sets the speed over the line; the two-lap attack setting; tyre pressures for two laps instead of ten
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

**Setting.** One run of the game, one practice (21 minutes), then as many short sessions as wanted on that practice's memory. This keeps the event-scoped memory rule.

| Step | What is driven | Time | Question |
|---|---|---|---|
| 0 Look | nothing | up to an hour | Is there time to win here, and has this form failed before? (ranked list, "Plan now" item E) |
| 1 Touch | one 7-lap session; lap 1 warms up, then A B B A B A (next time B first) | 15 min | Does it change what it should, and is its place faster? |
| 2 Push | the next session with twice the amount; then half as much again, or the next place | 15 min each | Where does the gain stop? |
| 3 Attack | the best amount goes into the challenger; one or two qualifying attempts with it | 8 min each | Is the lap clean and faster? A new record? |
| 4 Prove | the challenger against `optimum-m1`, see below | about 3 h | Is it the new qualifying driver? |

**Step 1, after each session:**
- **Follow** if the car changed as intended **and** the place, with the stretch after it, is at least 0.03 s faster and by more than twice the error; **or** a clean record lap was set and the place is not slower.
- **Repeat once** if in between. Then follow or drop.
- **Drop** if the car did not change (mend it once, or leave it), if the place is not faster, or if the next corners give the gain back.
- A slide or a lost lap does not drop a lever by itself: it marks the limit of the dose for one lap. For the race the old strictness holds.

**Step 2, until its gains run out:** go on while each step adds at least 0.02 s at its place; stop at the first that adds nothing or spoils more laps than it improves; go back one step. At most four sessions before the next lever gets its turn.

**Step 4, a proof that fits qualifying:** three practices; on each, two attempts of either driver in turn (six against six, about 2 hours 40 minutes). Compare the **best clean lap of each attempt**. The challenger becomes the qualifying
driver if its six best laps average **at least 0.08 s faster** and it beats the pole in at least as many attempts. An attempt without a clean lap is a miss and is driven again for the average; more than two of the challenger's six
missed, and it fails. Behind after two practices, it stops there. Taken up when the challenger's own attempts look 0.1 to 0.15 s faster.

*Why 0.08 s:* on one practice an attempt's best lap scatters by 0.065 s (seven events of `optimum-m1`), so six against six has an error of 0.038 s; 0.08 s is about twice that. How often it passes:

| True gain | 0.00 s | 0.05 s | 0.08 s | 0.10 s | 0.15 s | 0.20 s |
|---|---|---|---|---|---|---|
| Passes | 2 % | 21 % | 50 % | 70 % | 97 % | 100 % |

*What it gives up:* a useless challenger gets through about once in fifty instead of once in several hundred, and three practices are few. *What catches it:* `optimum-m1` stays available, and every later proof measures the
driver again. *Where it does not work:* a change to how practice learns. Both drivers cannot share a practice then, and practices differ by far more than attempts; such a change keeps the present matched events and pass rule.
**The race keeps its present rule**, and the present pass rule stays for anything judged by steadiness.

**What keeps it honest:** gains found this way look larger than they are and do not simply add up, so step 3 checks the whole lap after every addition. One ledger line per try, failures too. Every counted lap clean, on the game's timer.
Unchanged: Simulation mode, no aids, human-like inputs, event-scoped learning, no commands for particular corners (a lever may be tried at one place, but enters the challenger only as a general rule), practices not picked by their luck.

## What it saves

| | Now | Proposed |
|---|---|---|
| First answer on a lever | 0.7 to 4 hours | 15 to 30 minutes |
| Levers tried in a 5-hour block | 1 or 2 | about 6 to 10, pushing included |
| Proof for qualifying | up to about 15 hours, often undecided | about 3 hours, for the whole challenger |

(Estimates from today's session times.)

## Limits

- **Practice decides much of the result** (above), and a change to how practice learns cannot be switched from lap to lap: it needs a practice of its own each time, 21 minutes.
- **A lap can affect the next** (tyre temperature, speed at the line). A lever that heats the tyres is tested by whole attempts in turn instead of by laps.
- **A small gain spread evenly over the lap** (0.03 s) cannot be seen in 15 minutes. It waits, or joins on physical grounds, marked as such.

## What has to be built

1. **Lap switch:** changes named driver options at the start line, lap by lap, and logs which arm each lap was (exists for one learner lever only).
2. **Several arms in one event:** a list of sessions, each with its own options, laps and fuel, where the next is chosen after reading the last, without a new practice (the queue now knows A and B, fixed beforehand).
3. **Fast report** right after a session: physical change, local gain with its error, rest of the lap, best clean lap against the record and the pole, verdict.
4. **Ledger** of tries.

About one working block with tests. Each part gets a short check in the game first.

## First block, if accepted

1. Finish the running warmth test, read it by best laps as well; make the ranked list of lost time (offline).
2. Build the four parts; one 7-lap session with A and B **identical**, to see the real noise and that the switch does nothing by itself.
3. One practice, then the three highest-ranked levers, one session each. Push the best.
4. Two or three attempts with the challenger for a record under 1:45.334.

**When to give up on the approach:** ten levers tried and none holds in the challenger. Then the larger designs (local optimal control, progress-based trajectories) get the time.

## What would change in "Plan now"

- **Milestones:** *pole lap* is reached and is the qualifying target met; *pole pace* (the average) leaves the goals and stays only as a yardstick for comparing drivers; new are *record* and *on demand* as above.
- **Aim:** no longer "0.14 s short of the pole". Qualifying is 0.26 s under it at best; the work is a faster best lap and getting it on demand.
- **Item E, "then build":** the 0.05 s gate and the shared-practice screen give way to steps 1 to 3; the ranking sets the order.
- **Step 6:** the qualifying proof above replaces matched events for qualifying. Race rule unchanged.

## For the user to decide

Decided (user, 2026-12-23): qualifying is the best lap or two of a fresh attempt, not an average; **only the counted lap must be clean**; **15 L per attempt**, with a warm-up lap and two fast laps; **the qualifying proof of step 4** (six best laps against six, 0.08 s) for changes that act in qualifying. The present
pass rule stays for changes to how practice learns, and the race rule stays.

Open: the rest of the draft (the loop, the challenger with provisional changes, the goals *record* and *on demand*), and with it the move of all this into "Plan now".
