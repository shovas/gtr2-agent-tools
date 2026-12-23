# Draft: rapid experiments for plan M

**Status: a proposal for the user's review (2026-12-23). Not in force.** The plan in force is "Plan now" in `docs/current-mission.md`; nothing there has
been changed for this. The user's idea: find what makes the car faster with the fewest laps; when a change gives a clean faster lap, keep pushing it until
its gain runs out, then take the next lever.

## In short

1. **Finding speed and proving speed become two jobs.** Today one rule does both, so every idea pays the price of a proof. Finding gets fast, loose rules.
   Proof stays as strict as now, but is paid only once in a while, for everything found together.
2. **A lever gets its first answer in one 15-minute session**, with and without it on alternate laps.
3. **It is judged where it acts.** The time through the changed part of the track is up to ten times less noisy than the lap time.
4. **A clean record lap is a signal to follow at once**, confirmed by the next session. Alone it is weak evidence (numbers below).
5. **A lever that works is pushed** (more of it, then more places) until it stops paying, then kept in a *challenger*, and the next lever starts from there.

## Where the idea is right, and one correction

**Right: the present way is slow at finding things.** The four-pair test took 3.4 hours of driving plus 43 minutes of screens, for one lever, and ended
undecided. A real 0.07 s gain would fail the pass rule about nine times in ten even after some 15 hours (paired scatter 0.12 s, from only four pairs).

**Correction: the single-lap target is already beaten.** The pole is 1:45.593. `optimum-m1` has driven 1:45.417, and 1:45.334 with the warmth scale, both
clean on the game's timer. Of its 63 counted qualifying laps in seven matched events 11 (17 %) were under the pole. So "one lap under the pole" would pass an
unchanged driver. The useful target is a lap *faster than our own best*: **1:45.334 now**, then 1:45.2, then 1:45.0.

**What one fast lap tells us.** From those 63 laps (laps inside a session scatter by 0.09 s, events by 0.12 s; a simple model with normal scatter):

| True gain of the change | Chance that one event (9 laps) beats `optimum-m1`'s 1:45.417 | ... beats 1:45.334 |
|---|---|---|
| 0.00 s (useless) | 13 % | 4 % |
| 0.05 s | 23 % | 9 % |
| 0.10 s | 35 % | 16 % |
| 0.20 s | 64 % | 40 % |

Two things follow. After five useless changes the chance that one of them has "set a record" against 1:45.417 is about half. And a good change worth 0.10 s shows no record in
two events of three, so waiting for one would throw good levers away. The answer is not more laps but a better measure.

**The better measure exists already.** In the alternate-lap screen of 2026-12-22 (12 counted laps, 1.04 against 1.03) the lap time said -0.042 s with an error of 0.066: nothing.
The time through the changed corner said **-0.029 s with an error of 0.006**: clear. Same laps. Not every place is that quiet: the sequence from 2950 m had an error of 0.032 in
that screen, and one 7-lap session has half those laps, so errors about 1.4 times as large. Noisy places need the repeat, or a larger dose.

## The loop

**Setting.** One run of the game, one practice (21 minutes), then as many short sessions as wanted, all on that practice's memory. A 4-lap session takes 10
minutes, a 7-lap one about 15 (FuelSetting 27: about ten litres more, so its first laps are a little slower and a record is likelier in a 4-lap session). This keeps the event-scoped memory rule: nothing is carried to another event.

| Step | What is driven | Time | Question |
|---|---|---|---|
| 0 Look | nothing | minutes to an hour | Is there time to win here, and has this form failed before? (the ranked list of "Plan now", item E) |
| 1 Touch | one 7-lap session, lap 1 out of the count, then A B B A B A (next time B first) | 15 min | Does it change what it should, and is its place faster? |
| 2 Push | the next session with twice the amount; then half as much again, or the next place | 15 min each | Where does the gain stop? |
| 3 Stack | the best amount goes into the challenger; one 4-lap session of the challenger | 10 min | Is the whole lap faster, clean, and does it work with the others? |
| 4 Prove | matched events of challenger against `optimum-m1`, under the present pass and race rules | hours | Is it the new driver? |

**Rules for step 1** (loose on purpose; read after each session):
- **Follow** if the intended physical change is there **and** the lever's place, together with the stretch after it, is at least 0.03 s faster and by more than twice the error;
  **or** a clean lap beats our best and the place is not slower.
- **Repeat once** if in between. Then follow or drop.
- **Drop** if the car did not change (then the lever did not act: mend it once or leave it), if the place is not faster, or if B slides or breaks a track limit more than A.
- The rest of the lap is checked for a loss that pays for the gain: a lever that wins 0.05 s here and loses it at the next corner is dropped.

**Rules for step 2, "until its gains run out":** go on while each step adds at least 0.02 s at its place. Stop at the first step that adds nothing, or at a slide, a spin or a
track limit; go back one step and keep that. No more than four sessions a lever before the next one gets its turn.

**When to prove (step 4).** When the challenger's own sessions show about 0.15 s or more over `optimum-m1`, or it has a mean under the pole in one event.
With 0.15 s a proof succeeds about three times in four within the lap cap; with 0.20 s nearly always. Until then the challenger is a *working copy*: called "provisional" everywhere,
never the accepted driver, and `optimum-m1` stays the fixed point it is measured against.

**What keeps it honest:**
- Gains found this way look bigger than they are, because the lucky ones are kept, and they do not simply add up. Step 3 checks the whole after every addition; if two in a row fail to show, stop and find which one does not hold.
- One line per try in a ledger, failures too: lever, amount, laps, local gain and error, best lap, verdict.
- Every counted lap is clean and on the game's timer. A record lap with a track limit is not a record.
- Unchanged: Simulation mode, no aids, human-like inputs, no commands for particular corners, event-scoped learning. A lever may be *tried* at one place, but it enters the challenger only as a
  general rule on the car's state.

## What it saves

| | Now | Proposed |
|---|---|---|
| First answer on a lever | 0.7 to 4 hours | 15 to 30 minutes |
| Levers tried in a 5-hour block | 1 or 2 | about 6 to 10, pushing included |
| Counted laps for a first answer | 18 to 36 | 6 to 12 |
| Proof | for each lever | once for the whole challenger |

(Estimates from today's session times: 21 minutes of practice, then up to 18 sessions of 15 minutes.)

## Limits

- **It suits levers that act while qualifying.** A change to how practice learns cannot be switched from lap to lap; it still needs its own practice, 21 minutes each. That is one more reason to look outside the learner first.
- **A lap can affect the next** (tyre temperature, speed at the line). The balanced order cancels an even drift, not every carry-over; a lever that heats the tyres is tested by whole sessions (A B A) instead.
- **Small whole-lap effects stay invisible.** A lever that gives 0.03 s spread evenly over the lap cannot be seen in 15 minutes. It waits, or goes in as part of the stack on physical grounds, marked as such.

## What has to be built

1. **Lap switch:** an option that changes named driver options at the start line, lap by lap, in a balanced order, and logs which arm each lap was. The time learner's alternate-lap trial does this for one lever; it has to work for any option the driver reads live.
2. **Several arms in one event:** the event queue now knows A and B; it needs a list of sessions, each with its own options, and the possibility to decide the next session after reading the last, without a new practice.
3. **Fast report:** right after a session: physical change, local gain with error, rest of the lap, best lap, slides, verdict by the rules above. Mostly there (`gtr2-screen-report.py`), limited to the learner's lever now.
4. **Ledger file** for the tries.

About one working block, tests included. Each part gets a short check in the game first.

## First block, if accepted

1. Finish the running warmth test; make the ranked list of lost time (offline, no laps).
2. Build the four parts; one 7-lap session with A and B **identical** to see the real noise of the local measure and to check that the switch does nothing by itself.
3. One practice, then the three highest-ranked levers, one session each. Push the best one; the other two wait or go.
4. End of the block: one challenger session, the ledger, and the best clean lap against 1:45.334.

**When to give up on the approach:** if ten levers have been tried without one that holds in the stack, the remaining time is not in small driver changes; then the larger designs (local
optimal control, progress-based trajectories) get the time instead.

## What would change in "Plan now"

- Item E, "then build": the 0.05 s gate and the shared-practice screen are replaced by steps 1 to 3; the ranking stays the order of tries.
- Step 6: matched events only for the challenger. The pass rule and the race rule stay word for word.
- New milestone, *record lap*: a clean lap under 1:45.334, reported as found, not as proof.

## For the user to decide

1. Is a fast lap **plus** a faster place (or a repeat) the right trigger, or should a single clean record lap be enough to start pushing? The draft does start pushing on a record lap, unless the place itself got slower.
2. May the challenger carry provisional changes that have not passed the pass rule, as long as it is never called the accepted driver? The draft needs this.
3. Is 0.15 s the right moment for the proof, or should it come earlier (more often undecided) or later (more at stake at once)?
