# Postmortem: the automated driver at Imola in the Maserati MC12 (November 15 to December 24, 2026)

What it took to go from a first timed lap of 2:32.9 to 1:44.527, 1.07 s under the real 2004 pole, and what to carry to the next track, the next car and the next improvement.
**It is a report, not a plan.** Plans change; this file holds what was learned. The plan that follows it is `docs/plan-passport.md`.

**How to use it.** In a hurry: sections 1 and 2. New track or new car: 9, 11 and 12. Looking for speed: 4 to 7. Running a test: 8 and 10. Wondering whether something was tried: 6, then `memory/what-did-not-work.md`.
**Marks:** **[T]** tested in the game or read back from data, **[O]** observed, not controlled, **[I]** inferred or my judgement. Sources are named by plan file and section; "L.35", "K14" and the like are the labels used there.
**Keep it true:** when a later result overturns a line, correct it here with the date. Do not rewrite the history.

## 1. The report in one page

**Result [T].** Simulation mode, no aids, pedals and wheel limited to the speed of a quick foot and hand (section 4 says what is not human), default setup on soft tyres. Alone on a dry track, in the game's default weather with 20 °C in the air and on the ground, on tyres that start at 20 °C; wear, fuel use and damage at the normal rate.

| | Real life, 2004 | Our driver | |
|---|---|---|---|
| Qualifying | pole 1:45.593 (Ferrari 550); MC12 1:46.975 | 1:44.930 average best lap over six attempts (`optimum-q2`, its best 1:44.767); best ever 1:44.527, by a driver not yet proved (section 13, item 1) | under the pole in 12 of 12 attempts, two of them after a spoilt practice |
| Best race lap | 1:47.399 (Saleen); MC12 1:48.202 | 1:45.822 | 50 L at the start |
| Race pace | winner 1:52.230 (Saleen); MC12 1:52.675, second; pit stops included | 1:45.934 over laps 2 to 10 | one 10-lap run after a practice, alone on the track; no full stint shown |

**The twelve lessons that matter most**

1. **Change the design when tuning stops paying.** Two weeks and about 1,050 sessions of tuning a line follower gained nothing on the best lap. A new design (line first, then a tracker with feedforward) made the ordinary lap 5.2 s faster in one day.
2. **The line comes first.** The new line, with a tracker that could hold it, raised corner speeds by 20 % in that day. All later work together added about 9 %. The cause had been in our notes for 16 days: as much grip used as the game's AI, on half the radius.
3. **The largest single loss after the new line was our own commands, not the tyres.** Pedals that switched, throttle cut to zero over bumps, wrong gears, rules that listened to the old driver's pedals: about 2.5 of the 7.5 s found since.
4. **Ask which signal a rule really reads.** The costliest errors were the unloaded wheel, the wrong column, the old driver's brake, and a counter that depended on the loop rate.
5. **Learn in the event, judged by the clock.** A learner that watches tyre grip stops at the grip target, not at the fastest speed. Small, paired, random speed changes corner by corner found what grip readings could not.
6. **Practice first.** A 10-lap practice before qualifying is worth 0.3 to 0.5 s, because the learned speeds carry over.
7. **More speed is slower where the car runs out of road or grip.** Asking for 1.5 % more at one corner made its lowest speed drop by 0.7 m/s.
8. **A limit is only as closed as its test was good.** The racing line was closed three times and later gave 0.4 s; learning by the clock was called hopeless the day before the trial that led to 0.2 to 0.3 s. Write down which form was tested.
9. **Compare on the same practice, the same day, in turn.** Identical drivers differ by 0.1 to 0.2 s between sessions.
10. **Judge a change where it acts, and in the corner after it.** In quiet places the time through one 250 m section is ten times less noisy than the lap, or more (section 8), but too much speed is often paid for in the next one.
11. **Find fast, prove once.** Short tests on one practice, pushed until they stop paying, then one proof for the whole package: 0.7 s in 18 hours. Earlier in the same plan, three days of about 15 careful single tests had given nothing to adopt; one of them, keeping 2nd gear, paid off later.
12. **Reliability is part of speed, in the car and in the tests.** On December 22, 3.5 of 17 driving hours went on voided runs and tests that could not decide.

## 2. How it went

Best clean lap at the end of each phase, from the recorded results. Effort counts Imola with the MC12 only: about **15,200 flying laps, 490 hours of driving and 75,000 km**. *Clean* means never all four tyres beyond the same boundary line and no hit on a wall or object; kerb strikes have not counted since November 19, the floor touching a kerb not since December 17. An *event* is a practice (10 laps on 50 L) and then qualifying on the speeds it learned. A qualifying *attempt* starts fresh: out lap, a warm-up lap about 1.5 s slower on cold tyres, then two fast laps on 15 L (until December 23 three on 18 L). Its best clean lap counts; from December 23 a lap also needed a clean last corner before it (a wide exit carries extra speed over the line).

| Phase | Dates | Sessions, laps, hours | Best clean lap | What happened |
|---|---|---|---|---|
| First live driving, aids on | Nov 15 to 21 | 309, 1,503, 53 | 1:56.88 | pursuit follower on the track file's line. First timed lap 2:32.9 on Nov 16, 2:05.9 that evening: throttle caps lifted, more cornering, shift points from the car's files, a smoother line, wheel-slip control. Track limits by geometry (Nov 20) |
| Aids off | Nov 22 to 25 | 317, 1,915, 66 | 1:52.66 | Simulation mode from Nov 22 (first baseline 2:06.0 against 1:57.3; at the same pace setting the aids were worth about 3 s, and without them that setting could not be pushed as high); braking plan, trail braking, optimised line in zones, the aim point corrected after each clean lap by the car's own sideways error (1.5 to 2 s). The 1:52.66 session sped up as it learned: its last four laps ran 1:52.66 to 1:53.02, all clean. The same setting then had no clean lap in 12 and was taken back. Three more sessions had a best lap of 1:52.7 to 1:53.0; 1:55 to 1:56 was the usual lap in the good ones |
| Second driver, `designed` | Nov 26 to Dec 5 | 876, 4,279, 145 | 1:56.08 | reliability work (its first sessions were on the afternoon of Nov 25): sessions with no off-track after the out lap went from 2 % (to Nov 29) to 48 % (Nov 30), 66 % (Dec 1 to 4) and 97 % (Dec 5), ordinary laps from 2:10 down to 1:56.8. Never beat the old best lap (the faster laps of the first days were the first driver's, run as the control) |
| Third driver, `horizon` | Dec 6 to 8 | 180, 757, 25 | 1:55.90 | predictive controller on a fitted car model. Nearly always clean on its last day, 1:57.4 to 1:58, tied to `designed`'s line |
| **Fourth driver, `optimum`, plan G** | **Dec 9** | 87, 432, 14 | **1:52.06** | own line, own tracker, own pedals: from `designed`'s 1:57.6 to 1:52.4 in one day |
| Plan H | Dec 10 to 12 | 134, 914, 28 | 1:49.79 | screens inside one session; governor, gears, steering feedforward: 10-lap mean 1:50.27 |
| Plans I and J | Dec 13 | 69, 355, 11 | 1:49.44 | setups: nothing gained. First learning from the loaded front tyre: 1:50.12 |
| Plans K and L | Dec 14 to 18 | 322, 2,270, 68 | 1:45.74 | new pedal law; then one mechanism after another. Real race lap beaten Dec 15, real MC12 qualifying Dec 16. 10-lap mean 1:46.65 |
| Plan M, first part | Dec 18 to 21 | 193, 1,197, 35 | none better | the plateau: about 15 changes and measurements, none adopted at the time, but the diagnosis that led on |
| Learning by the clock | Dec 21 to 23 | 174, 1,087, 32 | 1:45.334 | per-corner speed trial, then `optimum-m1`; pole beaten Dec 22 |
| **Rapid experiments** | **Dec 23 to 24** | 100, 477, 14 | **1:44.527** | `optimum-q1`, then `optimum-q2` (best 1:44.767); the 1:44.527 is the third challenger's |

(Before the MC12 came the tools: the first hands-free lap of Imola was on Nov 10, in a Murcielago steered by key presses, 2:51.6. Sessions are lap-check results to December 16 and single runs of the driver after it, where one event holds several. Laps are counted from the lists of lap times, which begin on November 17: about 115 completed drives before that count as sessions, not as laps. From December 13 on, the best laps were driven on 28 to 15 L, which is worth up to 0.35 s against the 50 L before. Best laps are judged by the rule of their day. By today's, which lets the floor touch a kerb, the first driver had one of 1:51.94 (November 25), plan G one of 1:51.96, plans I and J one of 1:49.36. So on its first day `optimum` only equalled the first driver's best lap; what it gained was the ordinary lap, 1:52.4 against 1:55 for the first driver at its best and 1:57 to 1:58 for the two after it. Until December 5 every run still had speed-sensitive steering, an aid hidden in the controller settings, and many used maps stored by earlier sessions: 1:52.66 and 1:56.08 are not quite like for like with what follows. The PC's only disk failed slowly from December 12; Windows crashed on the 16th, and apart from one short try driving stopped for nine hours until a new disk was in.)

**How often it left the road, and where [T, counted for this report from 2,484 signal logs; out laps left out].** Tests are included, risky ones too. A session counts if it reached a flying lap. Of the sessions that left the road, nine in ten ended there from November 30 to December 13; later about half drove on for another lap or more. The places count the first off-track of each lap.

| Driver | Flying laps with an off-track | Sessions with none | Where most of them happened |
|---|---|---|---|
| first driver, no aids, Nov 22 to 25 | 24 % | 30 % | 900 to 1300 m (28 %), 235 to 900 m (26 %) |
| the same as control and in tests, Nov 26 to 28, nearly always on maps stored by earlier sessions (section 10) | 66 % | 3 % | 700 to 900 m (69 %), 900 to 1300 m (30 %) |
| `designed`, Nov 25 to 29 | 89 % | 2 % | 235 to 900 m (90 %) |
| `designed`, Nov 30 | 11 % | 48 % | 4400 to 4800 m (48 %), 2400 to 2800 m (28 %) |
| `designed`, Dec 1 to 5 | 5 % | 69 % | 700 to 900 m (56 %), 2400 to 2800 m (42 %) |
| `designed` without the steering aid, Dec 6 to 9 | 9 % | 55 % | 1150 to 1210 m (16 of 17) |
| `horizon` | 5 % | 74 % | 1300 to 1700 m and 1900 to 2300 m (29 % each), 2400 to 2800 m (19 %) |
| `optimum`, plans G to J | 7 % | 59 % | 1900 to 2300 m (34 %), 2400 to 2800 m (22 %) |
| Plans K and L, Dec 14 to 18 | 3 % | 87 % | 2400 to 2800 m (54 %), 1900 to 2300 m (20 %) |
| Plan M, Dec 18 to 24 | 2 % | 89 % | 2400 to 2800 m (61 %), 4400 to 4800 m (17 %) |

**The worst corner of November is not in that table:** the bend at 3920 m. Until November 29 `designed` spent half of its time off the road there, and a third of its sessions had their last off-track there, most of them stopping for good. It had nearly always been off earlier in the same lap (98 %), so the table counts those laps elsewhere. The first driver, November 22 to 25, spent 30 % of its time off the road there. Section 5 says what cured it.

**`designed` was reliable only with the steering aid [O].** On December 5, with speed-sensitive steering, 97 % of its sessions had no off-track. Without it and at its own pace (1:57 to 1:58), 9 of the 11 sessions of five laps or more on December 6 to 9 went off, every one at 1150 to 1190 m, braking from 61 m/s for a slow corner. This was never mended; today `designed` drives only the out lap and the recoveries. So count reliability anew after any change to the game's settings.

**One stretch has troubled nearly every driver since December, 2400 to 2800 m:** a bend that tightens all the way, where the car brakes from 60 to 27 m/s while already turning, then opens the throttle over bumps. Look for its like on a new track.

**Decisions of the user that changed the course**

| Date | Decision | Effect |
|---|---|---|
| Nov 20 | track limits by geometry only, all four tyres | one honest judge for every later result, and speed at once: the old rule, by road surface, had called kerbs off-track, and the driver slowed for these false events. The same setting went from 2:02.4 to 2:00.7 within the hour; at the higher pace that now stayed clean, the best lap of a ten-lap session went from 2:04.1 to 1:58.2 that evening |
| Nov 22 | no driver aids, human-like inputs, no fixed slow zones | the real problem became visible: lock-ups, spins, exits. The nine zones had cost 3 to 4 s at every setting |
| Nov 29 | count off-tracks, not finished sessions; no blanket fixes: estimate live, plan from the estimate | the first honest count: not one clean session in 31. Causes were looked for in the logs before caps and floors; a day later half the sessions had no off-track |
| Dec 1, 2 | one car on one track: first reliable, then as fast as the first driver, then real lap times. Short sessions, only as long as the decision needs | all driving since has been at Imola in the MC12, so `optimum` has never seen another track; quicker turns |
| Dec 6 | no maps kept between events; practice may learn and go off; speed-sensitive steering is an aid and stays off | the driver has to learn a track in one event: the root of practice, then qualifying |
| Dec 8 | go on to a fourth, different design | the 5.2 s |
| Dec 14 | adaptive driving, not lap scripting | learning and live rules instead of corner fixes |
| Dec 15 | noticed the gearbox hunting 2-3-2-3 | a whole family of gear faults found |
| Dec 16 | practice, then qualifying, in one event; qualify on as little fuel as possible | 0.3 to 0.5 s from the practice, about 0.1 s from the fuel (27 L until then, 15 L by December 23) |
| Dec 18 | gains of hundredths count (0.03 s and 3 standard errors) | real gains no longer thrown away |
| Dec 21 | asked whether the plateau is the car's limit or the way it is commanded | ideas closed too widely were reopened; the corner trial came the same night |
| Dec 23 | qualifying is one lap; find fast, prove once | 0.7 s in 18 hours |

## 3. Where the time came from

### By place [T, from the full logs, all measured on today's line]

Median section times of each milestone driver (race fuel laps 3 to 8; the last two columns one qualifying lap on 15 L, which alone is worth about 0.35 s). `designed` drove these laps on a speed plan from the car model; on its own plan it lapped in 1:57.6, no section more than 0.4 s apart.

| Metres | `designed` | G, Dec 9 | H, Dec 11 | K.24, Dec 14 | L.60, Dec 16 | L.86, Dec 17 | `m1-race`, Dec 23 | `q2`, 15 L | record lap (third challenger) |
|---|---|---|---|---|---|---|---|---|---|
| 0 to 235 | 3.74 | 3.72 | 3.71 | 3.70 | 3.68 | 3.66 | 3.67 | 3.65 | 3.65 |
| 235 to 630 | 10.11 | 8.82 | 8.70 | 8.67 | 8.52 | 8.35 | 8.25 | 8.18 | 8.19 |
| 630 to 970 | 6.78 | 6.69 | 6.52 | 6.36 | 6.32 | 6.32 | 6.31 | 6.26 | 6.27 |
| 970 to 1335 | 8.77 | 8.18 | 7.84 | 8.06 | 7.89 | 7.78 | 7.78 | 7.87 | 7.74 |
| 1335 to 1925 | 14.72 | 15.15 | 15.00 | 14.72 | 14.55 | 14.26 | 14.04 | 13.99 | 13.98 |
| 1925 to 2395 | 10.68 | 10.33 | 10.18 | 9.97 | 9.80 | 9.77 | 9.79 | 9.74 | 9.73 |
| 2395 to 2950 | 14.87 | 13.25 | 12.99 | 13.12 | 12.93 | 12.85 | 12.86 | 12.40 | 12.39 |
| 2950 to 3640 | 16.23 | 15.58 | 15.26 | 15.38 | 14.77 | 14.50 | 14.23 | 14.07 | 14.03 |
| 3640 to 3955 | 8.10 | 7.53 | 7.43 | 7.42 | 7.24 | 7.17 | 7.14 | 7.12 | 7.11 |
| 3955 to 4335 | 9.62 | 9.18 | 8.96 | 8.78 | 8.66 | 8.57 | 8.57 | 8.53 | 8.53 |
| 4335 to 4885 | 14.43 | 13.79 | 13.53 | 13.50 | 13.20 | 13.10 | 13.18 | 12.91 | 12.87 |
| **Lap** | **1:58.07** | **1:52.28** | **1:50.12** | **1:49.72** | **1:47.64** | **1:46.35** | **1:45.92** | **1:44.77** | **1:44.53** |
| Mean of ten lowest corner speeds, m/s | 23.9 | 28.7 | 29.7 | 29.7 | 30.4 | 30.7 | 30.8 | 31.1 | 31.3 |
| Full throttle, s | 58.3 | 50.6 | 48.0 | 61.2 | 61.3 | 61.5 | 61.6 | 62.5 | 60.8 |
| Braking, s | 37.8 | 34.7 | 36.9 | 31.1 | 29.2 | 28.5 | 28.2 | 26.4 | 26.8 |
| Part throttle or coasting, s | 21.9 | 26.6 | 25.1 | 17.4 | 17.2 | 16.4 | 16.1 | 15.9 | 16.9 |

What it says:
- **The gain is spread over the whole lap.** No section gave more than a fifth of it. The chicane at 2950 to 3640 m gave most (1.5 s since plan G), then 1335 to 1925 m (1.2 s).
- **The car now brakes 8 s less a lap and is at full throttle 12 s more** than on December 9, with corners about 9 % faster.
- **K.24 looks small (0.3 s on its 10-lap mean) and was not.** It cut part throttle by 8 s in one step. Everything after it stands on that pedal law.

### By kind of change [I: my grouping of gains measured in the game]

From the 1:52.4 of plan G to the 1:44.9 of `optimum-q2`. The parts add to about 8.2 s against 7.5 s found, so take each as rough.

| Kind | About | The main ones |
|---|---|---|
| Our own command faults: governor, pedals, gears | 2.5 s | governor ignores unloaded wheels 0.57; weighs the axle by load 0.25 to 0.31; easing instead of cutting, blended pedals 0.29; faster throttle return 0.21; upshift just under the limiter 0.19; gear guard 0.34; gears read their own brake 0.34; the gear for the corner ahead 0.15; 2nd gear kept at 3140 m 0.17 where the old rule took 3rd (a quarter of the sessions with the learner by grip, 9 of 12 with the one by the clock; 0.41 on the one practice of 22 that tipped the mended rule again) |
| Learning corner speeds in the event | 2.1 s | grip plan 0.24; readings of a light axle left out 0.16; "no reading" means full grip 0.19; sustained grip 0.3; bolder steps 0.1; no raises for a rear axle at its limit and no cuts for harmless path errors 0.13 together; practice before qualifying 0.32; learning by the clock 0.30 in its proof (three events against five), 0.23 over all seven events (the other four on the next day, without a control); on the light car 1 % more in every corner, and 10 % more where the grip plan is still rising when practice ends (3000 to 3250 m), 0.41 together (some 0.07 of it from braking into more of the turns) |
| Braking later and harder | 1.2 s | zones at 10.5, then up to 13.0 m/s² 0.7; a later, firmer start 0.12; carrying it into the turn 0.35 (all that `optimum-q1` gained in its proof, where the gears were the same on both sides) |
| Steering feedforward 1.6 to 1.9 | 0.55 s | |
| Pedal law and throttle after the apex | 0.5 s | K.24 0.29; throttle by the grip that is left 0.22 |
| Racing line, second version | 0.4 s | L.66 |
| Speed plan scale, brake preview | 0.4 s | |
| Fuel that lasts the session | 0.15 s | |
| A lighter car: 50 L in plan G, 15 L now | 0.35 s | no gain of the driver |
| **Car setup** | **0** | about 15 setups tried |

## 4. The driver as it stands

**What it is:** a Python program beside the game, made of written rules and a few numbers it learns in practice; no neural network. It reads the car's state from shared memory that a plugin publishes (`rFactorSharedMemoryMap.dll` in the game's `Plugins` folder, there in our install from the start), knows the track from the game's own files, and moves a virtual wheel, pedals and shift buttons (vJoy). It does not look at the screen, and the game's physics are untouched.

`optimum-m1` drives practice, `optimum-q2` qualifies, `optimum-m1-race` races (`scripts/driving_models.json`). `optimum-q1`, named in some results, qualified for one night between the first two: `optimum-m1` with the rules that keep 2nd gear and brake into the turns. One control loop runs at about 44 Hz (23 ms); the limit is a fixed 20 ms pause of our own, not the game.

1. **Before the session:** a line for the whole lap with a speed at every 5 m (`optimum_path_l66.npz`), made offline in two steps. First the smoothest path inside the paved road (least curvature, 1 m from the edge, turning in no quicker than the hands can steer), from the track's own files. Then a line from a point-mass model with the car's measured limits, kept only where it drove faster: 970 to 1930 m, and 3270 m over the start line to 620 m. Braking zones are rebuilt at 13 m/s² under a 22.5 m/s² friction ellipse.
2. **Out lap:** the older `designed` driver. `optimum` takes over on the start line. **One stored map is still in use:** `gtr2-explore.py --event` never cleared `designed`'s grip map, so all 126 practices since December 17 began with Imola's map of December 14 [T], against the rule of December 6. `optimum` takes nothing from it (read in the code). It slows the out lap: 2:39 from the start of the drive against 2:31 in four sessions without a map (December 7) [O]. A new track starts without one.
3. **Steering:** feedforward from the line's curvature 0.30 s ahead (times 1.9), plus feedback on offset and heading, plus yaw damping. The driven line follows the asked one almost one to one and repeats to 0.07 m, but not on top of it: 0.4 m off on average, about 1 to 2 m near the slow corners, mostly to the inside (outside on the exits at 1175 and 2095 m). By the car model the cutting costs no time [I]. In 7 of 10 corners the car already uses the road to its edge or a little over. The older `designed` driver takes the steering back past 10° of sideslip, 4.5 m from the line or under 12 m/s.
4. **Pedals:** brake when the coming corner needs more than 11.3 m/s² (0.9 of the 12.5 in the driver's own brake table; the car really gives 14.6, and correcting the table bought nothing), or when the car is 0.3 m/s over the plan's own braking curve; otherwise full throttle while under the plan. Between them a smooth blend, a little throttle under the brake in turns, and at least 0.12 of throttle through the corner.
5. **Limits on the throttle, in order:** how far the turn has opened and how much grip the worse axle has left; easing in proportion when an axle slides (the governor) or the car drifts over 1 m wide of its line (the wide lift); a hold when the tail swings from side to side.
6. **Gears:** chosen for the corner ahead by the time each gear would save; upshift at 7,300 rpm of 7,400; throttle blip on downshifts; down only on the brake, and not where side acceleration passed 15 m/s² in the last half second.
7. **Learning in practice:** 20 sections of 250 m move with the tyres' sustained grip (the grip plan); from lap 5 ten corners also try 1 % faster and slower in mirrored lap pairs and step to the quicker side. A try that makes the car slide in a corner closes that side there, and corners that already slide more may rise less. Two things here are not as designed: the section speeds were meant to stand still within a pair and do not (one moved by up to 3 % within the first pair; `optimum-m1` was adopted that way, and `--optimum-time-hold`, which mends it, is off), and the tries change what the grip plan sees (in two pairs of events of December 22 the sections at 1500 and 3000 m ended 2 to 3 % lower with them than without [O]).
8. **Handing over:** the learned speeds are saved for this event only, loaded by qualifying, and deleted.
9. **Judging:** track limits by the four tyres against the boundary line; hits told apart by their direction (wall, kerb, floor).

**Known weaknesses**
- 2400 to 2800 m, where over half of its off-tracks happen (section 2), some by a weave at 2625 to 2685 m late in practice.
- The last corner, 4570 to 4590 m, in practice, since the driver tries speeds by the clock. A faster try there looks normal until the exit kerbs, where the rear lets go; nothing gives it away until about 15 m before [O]. On laps 6 to 8 the car slides past 8° there on 15 to 20 % of laps, against 0 to 2 % without the trials.
- Practice leaves the road about twice as often with these trials. Of 51 ten-lap runs on 50 L with them (December 22 to 24, all versions) 13 had an off-track, 7 of these first at the last corner; of 85 without them (from December 17) 10 had one, 8 of these first at 2590 to 2720 m. On December 22 and 23, when both kinds were driven, it was 11 of 44 against 0 of 15. With the settings of `optimum-m1` (in six runs plus the race driver's `--optimum-cold-scale`) it was 6 of 25, four of them on lap 10 [T, counted for this report].
- Two slides in qualifying, mostly on the warm-up lap: 9 to 13° in the chicane at 470 m (16 of 18 warm-up laps with the speeds of `optimum-q2`, nearly always caught, section 5; the other two drove on speeds that a spin in practice had cut there), and on the exit of 3140 m (about one lap in five in `optimum-q2`, from the 10 % more it asks there: on December 24, slides over 7° in 10 of 52 laps with that raise, in none of 62 without it).
- Slides over 10°, where it hands the steering back to the older driver. Of 211 such hand-backs from December 17 to 24, 55 were followed by an off-track within 4 s: 40 of the 52 at 2400 to 2950 m, 15 of the 159 elsewhere [T, counted for this report]. The older driver often turned the countersteer the wrong way (44 of 82). Whether that sends the car off is open: at 2400 to 2950 m and under 30 m/s it went off 10 times in 13 when it did and 3 in 7 when it did not; over 35 m/s 18 times in 21, nearly always with the countersteer kept [O]. Another 7 hand-backs were for straying 4.5 m from the line, and 6 of those went off.
- Clumsy recovery after a spin.
- Throttle still held back by the "turn has opened" rule and by the easing (as if the pedal were shut for 3.6 and 2.0 s a lap; pedal time, not lap time).
- Asking for more speed does not always raise the lowest speed [T, 42 mirrored lap pairs, December 23]. It follows at 470, 660, 3140 and 4525 m, about half at 2615 and 4005 m, and not at all at 1175, 1480, 2095 and 3885 m. At 1480 and 3885 m the "turn has opened" rule holds the car about 2 m/s under the plan at the slowest point, so what more speed gains there, it gains on the way in. Where that rule binds, the wheel is turned about 70 % more for the same curve than at full throttle (measured December 20). The reading then was that the front tyres are past their best and the plan asks more than the car has there, not that grip lies unused [I]. A cap on the lock had been tried and was slower (section 6); one set from the car's measured response was designed and not built.

**Disturbances, tried only on earlier versions, few runs each [O]:** 0.2 or 0.35 of brake forced on in mid-corner at 2600 m put none of L.35, L.40, L.49 and L.51 off the road (sideslip 3 to 8°). Throttle forced open there: L.60 caught a slide of 21° that grew at 1.1 rad/s and spun at 1.5. The qualifying base of December 20 caught 16° four times out of four at half throttle, spun three times out of three at 0.65 held until 18°, and stayed on the road ten times out of ten when the throttle was let go at 7°: a slide must be cut early. Today's drivers have shown only that they cope with 50 down to 15 L of fuel and with tyres up to ten laps old.

**How human the inputs are.** Their speed is limited: the wheel turns at most 1,000° a second and a pedal takes at least 0.2 s to the floor. Both are our own figures for a quick hand and foot, never held against measurements of a real driver. What else is known about them:
- *No reaction time:* the driver reads the exact state of the car and of each wheel 44 times a second and answers in the same loop.
- *A restless right foot:* the throttle changes direction by more than 15 % of its travel about 95 times a lap: 31 times in the blips for downshifts, 13 under braking and about 50 off the brake, where one lift and one return for each of the 12 or 13 braking zones would make about 25. The brake is calm by now, 32 changes [T, 59 runs of December 24]. On December 15 it was 115 and 57, and the review of that day found single movements at human speed but not their pattern.
- *Gear changes without the clutch pedal.* The game takes them: the next gear is in after about 0.1 s in neutral, a time set in the car's file. The clutch read zero in all but 8 of 19,717 changes [T, 97 logs of December 17 to 24], and the game's own clutch aid has been off since November 22. The driver uses the pedal only to pull away and to keep the engine alive in a spin.

So the lap times say what this car can do in the game, not what a person could do with it [I]. The user asked for an audit on November 16. The speeds were looked at on December 9 and the pattern on December 15; reaction time and real figures to compare with are open.

## 5. What worked, and why

- **Line, then tracker, then speed.** Comparing speed, radius and sideways acceleration together showed the fault: at seven slow corners the game's AI turned on 30 to 63 m, we on 17 to 31 m, with as much grip used or more. The follower era tried to widen the line: four short stretches at the slow corners gained about 1 s, every wider attempt failed "because the follower could not hold it". Feedforward made the line drivable; the line made the speed possible. Added to the first driver's steering on November 25, feedforward had only made it worse (4 clean laps of 12), probably because that driver's aim corrections already did its work [I]: it needed a tracker built around it. The design came from published work: the tracker from Kapania and Gerdes, the first line's method from Kapania, Subosits and Gerdes. The estimate before building was 1:47 to 1:51 (`docs/fourth-model-plan.md`, sections 3, 4 and 14).
- **How the second driver became reliable** (Nov 29 to Dec 1: from off the road in nearly every session to 11 of 11 clean, at 2:02). Four causes, each read from the logs. Into the bend at 3920 m the plan counted on 12 m/s² of braking; the car gave 9.6 there, because a limiter held the pedal back, and came in 7 to 13 m/s too fast. Steering caps, a lower cornering limit and a throttle hold had not helped; yaw damping, or taking the limiter away, only moved the failure to other bends. Planning with 9 helped (off there in 0 of 4 sessions, against 4 of 4), and a plan that learned from each stop what the car had delivered kept it so: 3 of about 560 sessions since, 52 % before. Learned numbers that only rise after a clean lap (overall push, grip map, braking) climbed until the car went off in lap 4 to 6; holding them down cost no pace. The steering looked too far ahead at low speed and swung 4 m to each side in the chicane at 4530 to 4620 m, on all 164 passes checked; a shorter look there cured it, a slower plan had not. Full throttle came back while the car was still turned; a hold on heading error and yaw rate stopped that.
- **How it stayed reliable when faster** (Dec 1 to 5). Faster settings failed in a third to a half of the sessions, at two places. Before the hairpin at 2570 m the car braked while still turning, and its front tyres let go within 0.7 s: rules that cut the speed once the grip fell came too late. The speed had to be gone before the turn-in, so the plan now counted the bend's cornering load in the braking after it, and stopped asking for more after each clean lap (Dec 1 and 2). At the bend at 626 to 744 m the slow out lap had grip to spare, and the grip map read that as room (Dec 4). With no raises in the out lap, 27 of 27 ten-lap sessions were clean at 1:57; before, 13 of 26.
- **Proportional instead of on and off.** Governor, wide lift, pedals and steering reference all improved when a switch became a ramp. The car needs about 0.15 s to answer, so a switch is always late, usually at the moment the grip has come back: when the governor of L.35 cut the throttle, the axle gripped again by the time the throttle was at its lowest in 8 cuts of 10 [T, two race logs of December 15].
- **Weigh by load.** A light wheel slides and means nothing. Every grip rule got better when it read the axle by load, ignored an axle in the air, and used a 0.3 s mean instead of the lowest sample.
- **Let the tyres decide the throttle, not a clock or a place.** Five forms of "more throttle after the apex" failed. The next one read the grip left on the worse axle and gained 0.22 s, because it closes by itself.
- **Raise only on evidence from both axles; treat a missing reading as missing.** It is neither "at the limit" nor "plenty".
- **Incidents must be real.** Most of the learner's speed cuts were false: a counter of loops, or 2 m off the line with 6 m of road left. Removing them was worth as much as a new idea.
- **Trials by the clock, with the right design.** Mirrored lap pairs, random signs, each corner timed on its own: the lap with the pattern was faster than the flat plan in 16 of 16 pairs, by 0.4 to 0.5 s. The price is practice reliability (section 4). Changes from corner to corner must blend (150 m now): a step down after a faster corner made the car slide on the *slower* try (660 m: 12 of 13 such laps, 0 of 51 others).
- **Learned speeds belong to warm tyres.** Used from the first flying lap, the speeds learned by the clock made the car slide over 8° in the chicane at 470 m in 123 of 144 qualifying sessions (two of those laps had an off-track), against 0 of 36 with only the speeds learned from grip. Letting the raises grow with the warmth of the rear tyres (`--optimum-cold-scale`) cut the slide to about 6° in all seven sessions driven with it (six in qualifying, one race run). The race driver has it; in qualifying the warm-up lap does not count and it brought nothing, so `optimum-q2` goes without.
- **One number for the whole lap stops at the weakest corner.** Five tests of plan H raised all corners at once (plan scale twice, a higher envelope twice, a smoother curvature): one was 0.20 s slower, the other four went off, all in the bend at about 2160 m. Speeds learned section by section went on from there.
- **Qualifying is not a race.** The car on 15 L with fresh tyres carries 1 % more in most corners than practice dares. Two per cent more loses it all at the exits.
- **Settings interact.** Steering feedforward 1.9 went off the road on one driver and was the best change on the next. The rule that keeps 2nd gear gained 0.02 s in its first test and 0.41 s on the first practice fast enough to tip the old rule; on the four practices after that one both chose the same gears.

## 6. What did not work, and how firmly it is closed

| Idea | Result | Closed how firmly |
|---|---|---|
| Car setup: wings, anti-roll bars, differential, pressures, camber, ride height, medium tyres (gearing only by calculation: 0.03 s at most) | none faster; medium about 0.5 s a lap slower over ten laps than soft on the same day, with half the wear | for the drivers of December 13 and 16. First on a fixed speed plan that could not use extra grip; then five again with the first learner (front wing, pressures up and down, camber: 0.07 to 0.5 s slower, laps off the road left out; softer front bar: off the road) and ride height on L.60. The first driver's trials in November had found soft tyres 0.4 to 1 s faster than medium, and nothing in pressures, camber or ride height. Not tried since the driver learns by the clock |
| Moving limits on a follower: slow zones, steering and throttle caps, front-grip steering limits, delay compensation, look-ahead, grip-map rates | seconds slower, or the failure moved to the next corner | firm for a follower on the track file's line (`docs/analog-driving.md`, `docs/designed-follower-640m-stall.md`) |
| Harder planned braking than 13 m/s² | five forms. The first, 14 everywhere on the driver of December 14, was 0.07 s a lap faster and not taken (the rule then asked for 0.1); the four since lost 0.11 to 0.25 s: approaches 0.03 s faster, the turns after them slower | firm for the faster drivers since. The brakes have more (14.6), the turn that follows does not |
| More throttle where the "turn has opened" rule holds it | about ten forms; faster, then wide or sideways | firm. Random throttle changes showed that the rule trades speed for margin fairly |
| Whole-lap lines from a car model (CasADi, two lines) | the first 0.4 to 1.5 s slower in three sessions, the second off the road on its first flying lap | these models. They pick quick swings that only the model can drive, and know nothing of kerbs |
| Line shifts of 0.25 m from lap pairs | 0.4 s slower | the design was at fault: a mirrored pair hides the cost of leaving the line at all |
| Line and speed changed together, in case each only fails alone (2095 m, Dec 21: line 0.25 m further in at the entry and out at the apex; 1.5 % slower in, 1.5 % faster out) | line 0.07 s slower, speed 0.09 s, both 0.17 s: the losses simply add | for these two changes at one corner. Neither made the car turn in earlier, so whether that would pay is open. In the logs, laps that had turned further by the brake release were slower, but they mixed several drivers [O] |
| Speed plan made strictly feasible | 0.5 s slower | firm for this pedal law: the plan's height is also what pushes the car |
| Early warning of slides (three detectors; tyre use in November) | The best, slide angle plus 0.2 s of its growth, announced 148 of 165 slides past 12° at least 0.15 s ahead in the logs of December 17 to 24, made after it [T, computed for this report]. Its other alarms, 9 in 100 laps, were mostly slides past 8° that were caught. The other two came 0.06 s ahead, too late for steering that needs 0.11 s, or missed two slides in three; tyre use warns 1 s ahead, but also about once in every clean lap | firm for the last three. The first was judged too late on two slides and never tried in the driver: open |
| One law for steering and speed together: slow down when wide of the line (Laurense and Gerdes) | only parts were tried. More speed while the error shrinks: 0.6 s slower. No more lock on a full front: 0.11 to 0.25 s slower. A quarter less throttle at lock: 0.5 m/s slower, the car no nearer to its line | the joint law was never built; its parts give little hope |
| Steering lead under braking, lock limits, brake release shapes | slower, or cancelled by the path feedback | as built |
| Predictive control (`horizon`, MPC) | clean once its plans were steady, never fast. Each plan averaged a few random samples and the noise came back through the car; four times the samples and 70 % of the last plan kept cut the steering movement to a third (3 of 7 trials clean before, 33 in a row after). Its steering equalled `designed` once it knew the pedals to come; its own pedals cost 2 to 6 s (an average of candidates never reaches full pedal) until they copied `designed`'s | for lack of a model of the car at its limit: 0.3 m off after 1 s in ordinary driving, but it saw none of 74 slides coming; with provoked slides in the fit it saw 5 of 8 in time, and far too small (5 to 8° for a logged 25°); the car in its offline tests lapped 7 s faster than the game's |
| Reinforcement learning | never tried, by choice: its known success (Gran Turismo Sophy) trained on over a thousand consoles; here one game runs in real time | open, only if the present way stops paying |
| Tyre warming on the out lap | no lasting heat | firm for weaving and brake pulses |
| Faster control loop (60, 100 Hz) | no gain | with filters tuned at 44 Hz |
| Taking every lap pair at its word | gained 0.06 to 0.08 s in the corners it raised, lost 0.2 to 0.3 s in the next ones: 0.31 s slower | firm. A pair times a corner only as far as the next one |
| Two steps for one clear pair; four pairs instead of three | 0.06 and 0.08 s faster, neither proven; in one event a single noisy pair pushed a corner down to 4 % under the plan | open, small |
| Longer practice (12, 13 laps); practice on 39 L; section speeds frozen at lap 4 | 12 laps: no gain. 13 laps: two practices of three spoilt by late off-tracks. 39 L: the same speeds learned. Frozen: the gain given back | one to three events each; practice stays at 10 laps on 50 L |
| Following the car's own mean line; tighter tracking by a shorter steering preview | 1.5 and 0.9 s slower | firm. Tracking error is not lap time: over 90 laps of `optimum-m1`, straying from the usual path, sideways movement, steering corrections and throttle taken back cost 0.01 to 0.04 s a lap each |

**Before calling something impossible,** check: did the change reach the car? Was the rest of the driver the same as today? Did a side rule punish it? Several "failures" were tests of something else (section 10).

## 7. What we know about the car (MC12, soft Pirelli, default setup)

| Quantity | Value | How sure |
|---|---|---|
| Mass with driver | 1,250 kg without fuel (the file); the logs agree: 1,261 to 1,274 kg with the fuel aboard, 0.74 kg a litre | [T] |
| Wheel load by axle, N (v in m/s) | front 5,007 + 1.055 v² − 117 a, rear 7,140 + 1.493 v² + 95 a (a = forward acceleration, m/s²) | [T], second fit, used by the offline model; the first fit without a is within 6 %. Fitted again on 20 logs (December 14, 15 and 24), the terms in a are −163 and +130, and on 12 other logs they hold: at full braking the front carries 7 % more than the offline model says, the rear 5 to 6 % less |
| Braking at full pedal | 13 to 15 m/s² (median 14.6 on December 15, 14.4 on December 23 and 24), nearly flat from 35 to 70 m/s, no lock-up on a straight; 8.3 at 0.45 of pedal. Stamped on late and carried into a turn it locks the fronts; a brake balance further back (63 or 68 instead of 58) was slower and let the rear go | [T] |
| Drive at full throttle | 6.4 m/s² at 30 m/s, 5.2 at 42, 3.7 at 52, 2.3 at 67; the car file promises 10 to 50 % more. In a turn the engine is the limit up to about 7 m/s² of side acceleration, the tyres above 12 | [T] |
| Cornering | 16 to 18 m/s² held for 0.3 s at 20 to 50 m/s (the highest 1 % of driving), 19 on average over 0.3 s in the two hardest corners on nearly level road (660 and 2100 m); combined peak 19 to 21. Clearly more only in the dip at 2600 m: 23 in qualifying (section 9) | [T] |
| Tyres | side force peaks at a grip reading of 0.5 to 0.7, about 1.5 times the load; 0.8 leaves 10 to 15 %. In provoked slides under power the rear's side force stops rising at about 5.5° of slip and stays at 1.2 to 1.3 times the load up to 30°: it does not collapse, it stops growing | [T] |
| Balance | at the slowest point the front is nearer its limit (8 of 10 corners), under drive the rear (7 of 10), which then lets go; lift-off oversteer without a little throttle | [T] |
| Tyre temperature | fronts 62 to 73 °C, rears 81 to 93 °C over laps 2 to 10 of the practices of December 24, the right side 4 °C hotter; about the same with every setup tried; optimum 90. Rear 61 to 63 °C at the first corner of flying lap 1, 80 on lap 2 | [T] |
| Wear | rear 2.3 times the front: 1.0 and 0.4 % of the tyre's life a lap, on the game's own scale. Up to lap 13 the car gets slower at one place only, the exit at 2615 to 2950 m (section 13, item 2); the fuel burnt meanwhile may hide up to 0.1 s elsewhere [I] | [T] |
| Fuel | 3.42 L a lap (0.70 L a kilometre) plus 3.3 L, but 3.05 L a lap on December 13, the day before the new pedal law. It follows throttle times engine speed (12 % more of it with that law, at the same lap time), not pace: the 4 s found since cost no fuel. Less fuel is worth about 0.01 s a litre: 0.2 s for 22 L, 0.35 s for 32 L (same driver, December 17 to 23; the drivers of December 13 and 14 got 0 to 0.2 s from 23 to 34 L) | [T] |
| Gears | limiter 7,400 rpm; about 0.115 s without drive a change; an upshift loses what 0.07 to 0.10 s of full throttle would give; 30 to 36 changes a lap (about 65 in November, when the gearbox hunted); 6th never used; 1st, which the game's AI takes in the three slowest corners, was used only in the chicane when allowed and lost 0.14 s there | [T] |
| Delays | brake 5 m/s² after 0.075 s and 10 m/s² after 0.155 s from the command; steering to yaw 0.1 to 0.15 s. Part of it is the limit we set to keep the inputs human: a pedal is 90 % down in 0.20 to 0.23 s, the steering is 90 % of the way from centre to full lock in 0.42 s and all but there in 0.64 s | [T] |
| Car book | one grip number (1.01, spread 0.05) turns the car's own files into the corner speeds that `optimum` plans at Imola after practice; the speeds it really drives fit 0.94 | [T] |

**What pays, by calculation [I]:** 3 % more cornering grip is worth 0.9 s a lap, nearly all of it under 40 m/s; 5 % more braking 0.2 s; 2 % more drive 0.26 s. It says where grip would pay, not that there is any left. One m/s more is worth most, about 0.07 s, just after the corners at 1500, 2600, 3200 and 4600 m, and nothing where a braking zone follows at once.

Imola's corners one by one: `memory/imola-mc12-corners.md`. They are knowledge about places, not something to copy to another track.

## 8. How to measure

**How large the noise is [T]**

| Compared | Scatter (standard deviation) |
|---|---|
| two laps of one qualifying session | 0.065 to 0.09 s |
| the same driver in two sessions | 0.1 to 0.2 s, in the early days 0.5 to 1.0 |
| means of two events (practice and three sessions) | 0.09 s; 0.12 with the learner. Two identical drivers came out 0.087 s apart over two events each. Two sources: rare big losses at 3000 to 3500 m (4 % of laps; without them 0.05 s), and what practice learned: the lap time of the plan it hands over has a correlation of 0.92 with the event's best lap (eleven events [O]) |
| best lap of an attempt on one practice | 0.065 s; six against six 0.038 s. By driver, from pairs of attempts: `optimum-q1` 0.05 s (eight pairs), `optimum-q2` 0.10 s (five) [O]: a proof against `optimum-q2` may need more attempts |
| one 250 m section | 0.002 to 0.006 s in quiet places (most of the lap), 0.011 to 0.016 s at 500, 1250, 4000 and 4500 m, 0.014 to 0.025 s from 2500 to 3500 m |
| the driver's own lap clock | 0.014 s; use the game's time for small margins |

Correcting section times for the state at the section's entry (speed, gear, yaw, slide, tyre temperature) does not lower this noise in sessions it was not fitted on, except where the gear differs [T, Dec 20].

**The test forms, in the order we learned them**
1. *Between sessions:* cannot see 0.1 to 0.3 s. Nineteen braking sessions decided nothing.
2. *Alternate laps inside one session (A B B A):* found the first real levers in a day. Whole-lap gains under 0.3 s often failed in the longer run: with five laps a side the noise alone was 0.15 to 0.2 s then. Something can also carry over from one lap to the next: twice an error sum wound up on the changed lap and sent the following, unchanged lap off the road.
3. *Control in the same queue, order reversed on the repeat:* the standard of plan L. Every adopted step of plan L that was repeated held.
4. *Matched events:* honest and slow, 0.7 to 4 hours a question; needed for changes to how practice learns.
5. *Blocks (since December 23):* one practice, then many short sessions on its memory. A 7-lap session with the change on alternate laps gives a first answer in 15 minutes; whole attempts in turn confirm; one proof on three new practices adopts the package. **Start with this one.** Method: `docs/plan-m-rapid-experiments.md`.

**Rules that saved us**
- Write the places, the expected size, and what stops the test **before** driving. The best-looking corner afterwards is noise.
- **Check that the change reached the car** before reading the clock: speed asked and driven, gear, pedal. Of 1 % asked, sometimes 0.1 % was driven.
- Look at the **gears first**. One flipped downshift is worth more than most changes.
- Count failures beside times, and how far beyond the line they went: a deep off-track is worse than a shallow one (the user, November 29; `gtr2-offtrack-map.py` prints the metres). A clean-lap average hides a risky driver.
- For one number, search between sensible limits (the user's method, November 18 and 19): double the step up from the low end until it fails, halve the gap, stop at steps of 1 % (`gtr2-bisect.py`). It works only while pass and fail stand clear of the noise: with "8 of 10 laps clean" as the pass, the last steps of the first driver's cornering limit turned on one lap (7 against 8), which chance alone can do [I].
- Two clean sessions prove little: a driver that fails once in four sessions passes two of them more often than not. One `designed` setting was the new best on 2 of 2 and then managed 1 of 4.
- A rare failure takes many sessions to judge: make it frequent first, on both sides of the comparison (more speed into the place, or a forced input), and check that the forced failure is like the natural one (section 13, item 2).
- **Expect a win to shrink.** The run that sets a record is usually one of its driver's better ones: L.35 came back 0.22 s slower the same morning. A change 0.12 s ahead in its first pair of runs was 0.07 s behind in the second. Compare with the old driver in the same queue, never with its record.
- Predict, then drive. Eleven of thirteen signs from the offline model were right, but only a quarter of the size.
- An offline car that cannot slide is no judge of a driver. November's simulator had `designed` hold the line closer than the first driver (0.93 m off against 1.69 m); in the game it was far worse in all three tries.

**Traps in the analysis,** each of which cost a wrong conclusion
- Joining the best sections of many laps into an "ideal lap": all 0.5 s of it was noise.
- Learning from ordinary laps what a change would do. The driver used full throttle only where it was harmless, so full throttle looked harmless. Only random changes answer that.
- Windows that start at the slowest point: the point jumps by 20 to 30 m.
- Treating the 44 samples a second as independent; count laps or sessions.
- Averages over events that differ in gear, seed or fuel. The opposite too: the same random seed in every event is one experiment repeated.
- Timing a corner only to its end. The price of too much speed is often paid in the next one.
- Sorting laps by something the change itself alters.
- Comparing two groups without splitting them by what else differs: hand-backs with the countersteer turned the wrong way and with it kept looked alike until split by speed (section 4).
- Numbering the laps of a log after dropping its rows without a path position: a first-lap event looked like a second-lap one, and the wrong cause was reported.
- A counting window that takes in a gear change: a faster car shifts earlier, and the throttle coming back after the upshift was counted as a weave.
- Lap distance added up from speed: it is usually 20 to 30 m off, and can be 60 m or more off after a trip off the road, so place events by position. And sums over whole 100 m stretches, which leave out the last piece: the game AI's 1:48.0 stood in our notes as 1:46.9 for a month.
- Naming a place by a coordinate. November's "640 m stall" is the bend at 3920 m; 640 is its x. The test of earlier braking there (Nov 28) acted from 600 to 680 m of the lap, 3.3 km away, so it changed nothing, and was read as "braking is not the limit here". The next day's tests showed that it was. Name places by lap distance, and check that the option acted there.
- Counting off-tracks from the lap records. They leave out the lap that ended a session: for December 1 to 5 they show none, the signal logs 125 in about 2,700 laps. Use `gtr2-offtrack-map.py`.

## 9. What the game gives, and what it hides

- **Telemetry:** physics runs at 400 Hz, the shared memory renews about 320 times a second. Full logs hold every loop. Column traps: `vx`, `vz` belong to the car (their angle is the slide, not the heading); forward `vz` is negative; `ry` is yaw rate (radians a second, while `yaw`, the heading, is in degrees) and `rry` is not; `opt_ff` and `opt_fb` are the pedal's; `game_dt` is a counter that wraps at half a second, not a time step (use `t`); the file name can be a second off the run's name (67 of 583 from December 17), so take it from the run's record. In the older signal logs `sideslip` is about 1.3 degrees off in turns. In signal logs `yawrate` is the driver's own figure from two reads, with rare lone spikes that are probably false [I] (in 382 logs five such lone samples of 150°/s or more, `docs/telemetry-anomalies.md`); `optimum` steers on the game's `ry`.
- **Grip reading per wheel:** 1.0 grips fully, about 0.9 in ordinary cornering, 0.6 is the limit, about 0.1 a locked or spinning wheel. Always weigh it by the wheel's load.
- **Revs are not road speed.** The rear wheels turn about 4 % slow under braking (10 % at times) and 3 % fast under power. Gear rules that worked speed out of the revs hunted between 3rd and 2nd near 1150 m and expected the limiter later than it came; the two rules now learn the ratio live (plan 12, sections 12 and 48).
- **Fuel and tyre wear** come from the game's memory; the address moves when the computer restarts (`docs/reverse-engineering.md`). A wrong address reads zero, which looks like a value.
- **Car files** can be trusted for weight, wings, gears and limits, not for drive and braking (both too optimistic). **Track files** give line, widths, surfaces, kerbs and pit exits; all 34 layouts can be read.
- **The track's `.gdb` file names the season and the real record.** Imola's is the 2004 round, 1:45.593; until December 10 our target was built on the 2005 pole (1:45.835, another car). Check it against a second source: Dubai's record is a copy of Brno's. Compare the length too: Imola's is 4.933 km there and in real life, 4,920 m along the track file's centre line and about 4,880 m along our racing line, which cuts the bends. The layout is the same, so the times need no scaling.
- **Legal is not the same as paved.** In places the boundary line lies out on the grass. A planned line must stay inside both; `optimum`'s corridor does, `horizon` ran off until it did.
- **Nor is the declared width always free.** At Imola a kerb block, bollard or wall stands inside it at 36 of 947 track points; the kerb at the 3120 m apex takes one side from 7.0 to 4.1 m. The first driver's line ran into it until it read the collision meshes (`--line-obstacles`, Nov 23: then 10 of 10 laps clean). `optimum`'s corridor counts kerbs as road and does **not** look for such structures. Check a new line with `rooms()` in `scripts/gtr2_driving/horizon/lappath.py`, which does.
- **Kerbs:** some have steps of up to 13 cm that hit the floor on every lap. The log catches only 11 to 40 % of the strikes, so counting them is a lottery. They cost little: about 0.03 s a lap at most. Kerbs and bumps also lift a rear wheel, and most slides under throttle start there: just before 81 % of 494 slides past 8° a rear wheel was all but off the ground, against 24 % in ordinary exits [T]. Seams in the road mesh look like hits for one sample (17 to 95 m/s², seen at Donington and Spa).
- **Dips and crests change the grip.** Averaged over 25 m of road, the wheel load at Imola is 1.27 times its flat-road value in the dip at 1700 m, 1.17 (qualifying 1.25) in the one at 2600 m, and 0.80 to 0.88 over the crests at 1650, 1825, 2250 and 2725 m, nearly the same on every lap. For a tenth of a second the swing is larger: 1.8 at 2600 m, 0.66 at 2250 m. Through the dip at 2600 m the car turns at 23 m/s² for 0.35 s in qualifying, at 27 m/s and with 1.6 times the flat-road load on average over that time; in practice at 17 [T]. The heights in the track file alone show these places (correlation 0.82 with the measured load). Our plans count slopes at most, never this load; practice makes up for part of it, section by section [I]. Of the ten slowest points only the one at 2600 m is not nearly level; a check in plan H called hills no factor in corner speed and did not notice that one. Crests did not explain the early lifts of the throttle at 1150 and 3850 m.
- **The game's own AI** laps in 1:48.0 to 1:48.6 with simpler physics. It was a useful pointer (it takes slow corners on twice the radius, by using up to 6.6 m more of the road's width than we did, never beyond the lines) and is never a source of lines or commands.
- **Simulation mode** switches every aid off, whatever the profile says. ABS and traction control were still set in ours until December 9; the game showed both off and locked, so no result since November 22 had their help. In the profile, traction control is `Throttle Control`; the key named `Traction Control` is a sound volume, and until then our tools had set only that one. Speed-sensitive steering is an aid that hides in the controller settings.
- **The game stops when its window loses focus,** and a car leaving the garage can stall. A driver stopped by force left vJoy's shift-down button pressed, and 16 sessions sat in the garage in reverse (Nov 24; all buttons are now released at start and end). None of these is a driving fault. A stalled engine ended 11 of the 13 sessions that had one from December 20 to 22. Since then it restarts by itself: all eight stalls on grass after spins (three practices, two of which finished their ten laps), none yet in gravel. At the garage barrier it does so only since December 24: one attempt was lost before that, and one since got away after 80 s of tries [T].

## 10. What went wrong in our work, and the guard against it

| Mistake | What it cost | Guard |
|---|---|---|
| Read the lower of two wheels: the unloaded one | a whole plan built on "the front is at its limit"; the first learner failed for it | weigh by load; check a new signal in a corner where the answer is known |
| New rules read the **old** driver's pedals (at least five times) | gears, easing and shift points wrong for days; one spin | each driver keeps its own last commands; name the source in the code |
| The accepted driver lived on two accidents: an error sum that never emptied, and commands of the old driver leaking through a second thread | cleaning up made it 0.5 to 2.4 s slower until the pedal law was rebuilt | when a fix makes it slower, find out what the fault was doing for you |
| A change judged by a broken version (a step in the braking plan; a line driven at the old line's speeds; a warm-tyre option that never switched on; section speeds "held" that were not) | good ideas rejected until someone re-read the code | a short session that proves the option acts, and a check of every rebuilt plan offline |
| An incident counter in loops, not seconds | sections cut on nearly every lap; the 100 Hz test unfair | time in seconds everywhere |
| Settings nobody re-read: soft tyres, kept on November 22 because they were faster, then forgotten (three weeks later plans still took medium for the default); loop thought to run at 100 Hz | wrong statements about both | read back car file, loop rate and fuel at the start of a plan |
| Fuel for six laps in a seven-lap session; 20 practice laps on 13 laps of fuel | about 0.15 s on the qualifying results of several days; a void event | `fuelbudget.py` refuses it |
| Copied tens of gigabytes while the car was driving | a spin and a void practice | no heavy disk work during a session; `git archive` for trial copies |
| Edited driver code while a queue was running | runs of mixed versions | edit only between sessions |
| Full events started on code that had never run | sessions that crashed at the hand-over, tests whose option never acted | four-lap check first |
| Wrote facts down and did not act on them: the radius (found Nov 23, driven Dec 9); full braking of 13.6 to 16.4 m/s² (measured Nov 22; the first driver planned at 15 to 16 from Nov 24, `optimum` began again at 10.5 or less and stayed there until Dec 14) | two weeks of tuning a follower; 0.6 s of braking found late | before tuning, list the measured facts the present plan contradicts; take the old driver's measurements into a new design |
| Closed ideas too widely ("the line lever is closed", "learning is information-limited", "0.10 s at most") | days | write the form tested and what would reopen it |
| Ran the first driver as the yardstick on maps stored by earlier sessions (Nov 26 to 28). Its plan was then 8 to 26 % slower in the slow corners and 20 to 50 % faster in the fast bend at 620 to 760 m | about 4 s a lap: in the one side-by-side test, a median of 1:59.0 with the maps against 1:55.0 without (no off-track in those 8 laps). The 57 paired sessions that ran on them had a median of 2:00.6 and an off-track in 62 % of their laps. Three wrong readings: `designed` judged against this slowed yardstick, the 1:52.66 build written off as no faster, a fixed speed plan (1:58.0) taken for a gain of 3 s. The slowing had been seen on Nov 24; the test without maps was read for another question. It came back on December 9 [T]: from 09:54 on, the control sessions of `designed` loaded a map that an `optimum` session had just written to the same file, and lapped in 2:01.5, later 2:09.5, instead of 1:57.6. The records of that day give `optimum` a lead of 4 s when it was no faster yet, and 17 s for the next step instead of 5 | a control slower than its own past is a fault to find first; say which memory each side starts from. A stored map suits only the driver and settings that made it: with its own, `designed` was 0.7 s faster and steadier (Dec 1) |
| Blamed new code for lost reliability: the older version had been carried by maps stored from earlier sessions | a bisection over six versions; without the maps all 12 sessions failed | start both sides of a comparison from the same memory |
| Called a driver reliable because its sessions finished | until Nov 29 the tests asked the wrong question: the 31 sessions of the setting under test held 216 off-tracks, 21 minutes off the road, 4 to 12 in each one that finished | judge by off-tracks a lap, target zero |
| Stopped while the mission was open: each finding ended the turn, a finished list was taken for the goal, and a disk watcher that never ended made idle time look like waiting | on several days, idle game time between short offline checks, until the user asked (December 21) | queue the next run before writing up the last; the goal is the lap time, not the list |
| Believed two clean runs | a spin or off-track showed up later | state the odds, keep counting after adoption |

**What made us fast:** everything logged live with stop conditions; every run's options, version and fuel kept; new driving behaviour mostly behind an option that is off by default, and each driver a named set of options (`scripts/driving_models.json`), so the old one could run beside the new (a change to shared code outside an option still reaches both: `docs/pursuit-reference.md`); negative results written down with their reason; one ledger line per try; tools that ask one question each; hot code compiled (the track-limit test took 61 % of the loop until it ran 86 times faster); reviews by the user and from outside that read the code and not only the results: they found the wrong brake signal, the test switch that undid the plan, and most closures that went too far.
**What made us slow:** tuning a design past its end; long confirmation runs of single small changes; building models more exact than the decision needed; documents that restated plans instead of results.

## 11. What carries over, setting by setting

For a new track or car, sort before driving. "Keep" does not mean proven elsewhere: **`optimum` has never been driven on another track or in another car** (the first driver has lapped all 34 layouts).

| Group | Settings of `optimum-q2` | New track | New car |
|---|---|---|---|
| **Belongs to the car** | steering table and `--optimum-ff 1.9`; brake map, `--optimum-brake-decel 13.0`, `--optimum-accel-law 0.9`; `--optimum-lat-max 22.5`; `--optimum-gear-shift-rpm 7300`, `--optimum-gear-rpm 0.92`, `--optimum-gear-lat 15` over 0.5 s (`--optimum-gear-lat-win`), `--optimum-blip 0.2`; `--anti-stall-live 1400`; litres per kilometre (on a new track a first guess: use follows the throttle, section 7); tyre and body measurements | keep | **measure again** |
| **Belongs to the inputs** (hand, pedals, delay) | `--optimum-tau 0.11`, preview 0.30 s, `--optimum-trail-rate 2`, `--optimum-ease-back 12`, `--optimum-pedal-blend 1.0` | keep | check |
| **Reads the tyres** | `--optimum-slip 0.40` (only switches the governor on; the next value decides), `--optimum-slip-axle 0.45`, `--optimum-ease 0.2`, `--optimum-slip-load 0.2`, `--optimum-unwind-grip 1.0`, `--optimum-grip-plan 0.1`, `--optimum-grip-target 0.45`, `--optimum-learn-sustained 0.3` with `--optimum-sustained-target 0.72`, `--optimum-learn-light 0.5`, `--optimum-settle 5` (degrees of rear slide) | keep | check against the new tyre's curve; another brand may peak elsewhere |
| **General logic** | `--optimum-steer`, `--publish-once`, `--optimum-s-cont`, `--optimum-track-smooth`, own-pedal rules (`--optimum-gear-brake-only`, `--optimum-gear-own-brake`, `--optimum-gear-own-power`), `--optimum-gear-ahead`, `--optimum-gear-stay-drive`, `--optimum-learn`, `--optimum-learn-load`, `--optimum-learn-laps 10`, `--optimum-slide-time 0.2`, `--optimum-learn-err-room 2.0`, `--optimum-factor-blend 100`, `--optimum-learn-unloaded`, `--optimum-sustained-drive`, `--optimum-gear-calm-down`, `--flare-guard 1.5`, `--optimum-gear-predict 0.005`, `--optimum-time-learn 0.01 0.01` after 4 laps (`--optimum-time-learn-from`) | keep | keep |
| **Looks general, was chosen on Imola's ten corners** | `--optimum-unwind-kappa 0.006`, `--optimum-unwind-lat 12`, `--optimum-overlap-kappa 0.004`, `--optimum-wide 1.0`, `--optimum-gear-stay 1.3`, `--optimum-gear-corner-predict 0.008`, `--optimum-brake-keep-lat 0.7`, `--optimum-brake-keep-turn 20`, `--optimum-finish 0.10`, `--optimum-corner-gain 0.01` up to 1.025 (`--optimum-corner-gain-to`), `--optimum-learn-high 1.20`, sections of 250 m | **suspect first** | suspect |
| **Is Imola** | the line file (`--optimum-path`), the speed plan and its scale (`--optimum-pedals 1.06`, `--optimum-pedals-lam`), the corner notes | make new | keep the line as a start |

(The grouping is my reading [I]; the values are read from the model file. `optimum-q2` is practice's `optimum-m1` plus seven settings for qualifying only: `--optimum-gear-stay-drive`, `--optimum-gear-corner-predict`, `--optimum-brake-keep-lat 0.7`, `--optimum-brake-keep-turn`, `--optimum-finish` and the two `--optimum-corner-gain`. The race driver has none of them; it is `optimum-m1` plus `--optimum-cold-scale`: general logic, keep; the two temperatures it works between are measured in each practice. About 34 further options belong to the older `designed` driver under it, which drives the out lap and the recovery; they were tuned at Imola too and have not been sorted. The tools' Imola habits are listed in `docs/plan-passport.md`, "Disguises".)

## 12. If we did it again

**A new track, same car.** The first driver lapped all 34 layouts in November, and the MC12 has at least one clean run on each of them (slow, and mostly by the looser rules of that time), so garages, pit exits, limits and hit detection are known to work. Its pace did not travel: at Spa 2:46 at best, nearly half its laps with an off-track or a hit, the wall at La Source in 4 of 7 runs. `designed`, with its Imola settings and before it was reliable even there, finished three of six three-lap sessions at Donington, the first driver one of four (Nov 28).

1. Line from the track file with the general code (`trajectory.stage_a` in `scripts/gtr2_driving/optimum/`; the command around it, `gtr2-optimum-plan.py`, still has Imola built in), path starting at the start line, checked for structures inside the road (section 9) and with 1 to 2 m to spare on the inside of slow corners, which the car cuts. Do not polish it before it has been driven.
2. First speeds from the car book at one grip number, a little under Imola's; let practice raise them.
3. Three slow laps to prove the plumbing: garage, pits, hand-over, limits, fuel, logs.
4. One practice and attempts. Then, before any tuning, look in this order: gears at every slow corner; places where the car runs wide and lifts; braking zones that lead straight into an opposite turn or lie in a bend that tightens; crests, bumps and kerbs that lift the rear; sections still rising when practice ends.
5. Mend by general rule only. If a corner needs its own number, the rule is wrong. Drive a changed rule at Imola again: one made for Monza's late braking cost 4 s a lap here until it was limited to stops from above 45 m/s (Nov 18).
6. Only then the line: optimise from the driven path, keep only the stretches that measure faster.

**A new car, known track**
1. Read weight, gears, limiter, idle, wheel sizes, tyre brand and fuel from its files.
2. Measure, in this order: steering angle against speed; full-pedal braking against speed; full-throttle drive by gear; time without drive in a shift; side force against the grip reading; litres per lap. One or two sessions; section 7 is the form to fill in.
3. Refit the car book's grip number on its first laps and rebuild the plan.
4. Expect the balance rules to need the most care: this driver was shaped by a mid-engined car that is front-limited, then snaps.

**A new idea for more speed**
1. Is the time there, by place, in today's laps? (`gtr2-block-report.py`, `gtr2-ledger.py`)
2. Was it tried, in which form? (section 6, `memory/what-did-not-work.md`, the lever ledger)
3. Ceiling by a quick estimate; then one 15-minute session on a block. Push it until it stops paying, then take one step back.
4. Prove the package, not the parts.

## 13. Unfinished, roughly by promise

1. **Third challenger** (unproved; `optimum-q2` with options that are off by default): slower again where the warm-up lap ran wide (`--optimum-wide-back 0.01`), no extra speed on that lap at 3000 to 3250 m (`--optimum-finish-from 2`), throttle kept on over bumps (`--optimum-bump-hold 0.15 --optimum-bump-slip 4.7 --optimum-bump-after 0.05`; 0.17 s a lap over ten alternate laps, much of it from two slides it avoided). 0.23 s ahead on one practice with the first of its three rules, the 1:44.527 among those laps.
2. **Slides on the exit of 3140 m** and the **late-practice weave at 2625 to 2685 m:** both start with a light rear axle. The weave is a loop: full throttle, the rear lets go, the easing cuts, full throttle is back 0.2 s later, the tail swings to the other side. It comes late. In ten-lap runs on 50 L without the trials by the clock it was there on at most 7 % of laps 1 to 9 and on 60 % of tenth laps; with them on 2 to 4 % of laps 1 to 6, 8 to 11 % of laps 7 to 9 and 37 % of tenth laps [T, counted for this report]. The fuel is not the cause: on 39 L it also came on lap 10 and not before (two runs [O]). The rear tyres are then a tenth worn and at 90 to 92 °C, while plan and pedals still ask the same [I]. From lap 11 it is there on nearly every lap: that exit, 2615 to 2950 m, takes 8.27 s instead of 7.77, and the rest of the lap hardly changes (seven practices of 12 and 13 laps, December 17 to 22 [T]). Holding the throttle down after a cut calmed it but starved every exit (0.6 to 1.7 s slower). Not tried: letting the throttle go on the slide alarm of section 6. Still open: a smooth hand-back that keeps the countersteer (`--optimum-handback-blend`, December 20, off). Its two tests never produced the slide it is for, and this stretch is where hand-backs end off the road; the logs speak for it only under 30 m/s, on 20 cases (section 4).
3. **What practice should learn from a lap with an incident.** About one practice in four has one (section 4). One spin can cut five sections at once and cost 0.65 s in qualifying; whether such a lap should teach only where it went wrong (`--optimum-learn-skip-off`, off) is undecided (one attempt each way: 0.165 s in favour).
4. **The gear prediction looks at one corner only.** For 3885 m it calls 2nd gear worth 0.01 s; it is worth 0.16. In that corner the prediction is about right (0.02 s measured). The other 0.14 s comes on the way out of the next one, 4005 m, which the car leaves in the same gear [T, 115 laps of December 23]. For that corner the driver predicts no gain either: its calculation ends after 3 s and lets neither gear go faster than the speed plan, which the real car does not reach there. Without this ceiling, and carried on to 4350 m, it gives 0.10 to 0.14 s. To try: predict that way, over both corners.
5. **A full race stint** on one tank, with worn tyres (the weave of item 2 would cost about 0.5 s a lap from lap 11); then traffic and pit stops, never tried. The race driver lacks the seven settings that made qualifying 0.7 s faster (section 11). On 50 L only the 2nd-gear rule has been driven (seven clean ten-lap practices, December 19 and 20, on the driver before); the others are untested there, not rejected.
6. **Setups with today's driver.** The earlier no (section 6) was for drivers 2 to 5 s slower. The fronts stayed far below their 90 °C optimum with every setup tried (62 to 73 °C, section 7). Never changed on this car at all, by the setup file's history: springs, dampers, packers, toe, caster, the differential's coast and preload, brake ducts and radiator; rake was not tried on its own.
7. **A car model good at the limit** through a whole braking zone, and kerbs in the line optimiser. Without both, optimised lines stay a gamble. The fit needs provoked slides: ordinary laps have under 1 % of their samples beyond 6° of rear slip, and a model fitted on them gave the rear 30 % too much grip there.
8. **Learning in a few laps** instead of ten.
9. **Getting going after a spin:** six off-tracks in 80 s on December 24. **Out of gravel** is unsolved: first gear held at 0.8 of the rev limit took 15.5 s against 28 s (Monza, Nov 18), and on November 29 a throttle governed by wheel spin (the user's idea) did as well in one run (15.9 s); changes to the anti-stall assist later that day broke both. A launch from a standstill in sand needs a controlled clutch release; the recovery option that has one (`--stuck-launch`, off) has never been tested on a stuck car.

## 14. Where the details are

| Topic | File |
|---|---|
| Design of the driver, first day | `docs/fourth-model-plan.md`, `docs/optimum-plan-g-ledger.md` |
| Plans H, I, J, K | `docs/optimum-implementation-plan-8.md` to `-11.md`; `knowledge/topics/optimum-plan-h.md`, `-h-2.md` |
| The long climb, 1:49.8 to 1:45.9 | `docs/optimum-implementation-plan-12.md` (mechanisms K9 to K49, with their tests) |
| Plateau, learning by the clock, papers read | `docs/optimum-implementation-plan-13.md` |
| Rapid method, every try since December 23 | `docs/plan-m-rapid-experiments.md`, `docs/plan-m-lever-ledger.md` |
| Learner, corners, pitfalls, failures, running events | `memory/` (start at `INDEX.md`) |
| Earlier drivers | `docs/analog-driving.md`, `docs/controller-competition.md`, `docs/designed-follower-640m-stall.md`, `docs/imola-slow-corner-2400-2900.md`, `docs/follower-redesign-plan.md`, `docs/third-model-plan.md`, `docs/horizon-human-model-program.md`; short forms in `knowledge/topics/` |
| Real reference times | `knowledge/topics/real-life-reference-times.md` |
| Driving and tyre theory, books read | `docs/driving-theory.md` |
| Watching a session live, stalls, restart, getting going again | `docs/lap-session-monitoring.md`, `docs/stuck-car-recovery-test.md` |
| Principles | `WISDOM.md` |
| The evidence itself | `records/`, kept in git: the result of every test drive since November 11, with its lap times since November 17; the runs with their options since December 17; a few event logs. It is complete to the last run of December 24; `scripts/gtr2-records.py` adds later ones. The full logs, about 45 GB in `scripts/gtr2_ui/runs/`, are not in git but only on the PC that drove, and are never deleted (user, December 17). Much of what this report counts can be recounted only from them |

**Names used twice:** `optimum-q1` and `optimum-q2` in plans I and J are drivers of December 13 (1:49.90 and 1:49.57), not today's.

**Tools worth knowing first:** `gtr2-block.py` and `gtr2-block-report.py` (tests on one practice), `gtr2-explore.py --event` (one event), `gtr2-optimum-plan.py` and `gtr2-line-build.py` (line and speeds), `gtr2-ledger.py` (where time goes), `gtr2-gear-replay.py` (gear rules offline), `gtr2-learner-replay.py` and `gtr2-learner-sim.py` (learning rules offline), `gtr2-vehicle-id.py` (car model), `gtr2-records.py` (what to keep). All are indexed in `scripts/README.md`.

## 15. How this report was made, and its limits

- **Read in full or nearly so:** plans A to G with plan G's ledger, plans H to M with their lever ledger and method, the memory notes, `WISDOM.md`, the topics on plan H, the no-aids era and driving theory, the design of `optimum`, the plan and program of `horizon`, and the three long records of the earlier drivers.
- **Reviewed more than twenty times against the sources (December 24 and 25).** What older copies had wrong, in case one is quoted:
  - *Results and dates:* the first timed lap (2:32.9, not 2:04); whose lap the record is; the length of plan M's plateau (three days, not 3.5); that the 1:52.66 stood alone and that its build's ordinary lap was 1:57 to 2:02 (it was 1:55 to 1:56); that the game's AI had lapped in 1:46.9 (that sum left out the last 65 m).
  - *Off-tracks:* `designed`'s share of clean sessions (65 to 100 % is true only from December 2) and its November rows (90 sessions of the first driver had been counted as its own: to November 29 it had 2 % clean sessions, not 8 %, and an off-track in 89 % of its laps, not 61 %); the rows of `horizon` and of plans G to J (they held `designed`'s control sessions).
  - *Gains:* braking zones (0.7 s, not 0.6); the share of our own commands (a third, not most); the 0.13 s in section 3 (credited to half of its cause); the first driver's wider line (four short stretches did gain); a fixed speed plan (it did not gain 2.5 to 3 s, it undid part of the harm of stored maps); `optimum`'s first day (5.2 s, not 5.7: the yardstick had driven on a slower plan); fuel (0.35 s for 32 L less, not 0.1 to 0.2; and the lighter car was missing from the list in section 3); learning by the clock (0.30 s is its proof alone); the rule that keeps 2nd gear (0.41 s on one practice of 22, not on every fast one) and with it braking into the turn (0.35 s, not 0.3).
  - *Driver and car:* the length of our line (about 4,880 m, not 4,920); how far the car runs from it (0.4 m is only the average); when the driver starts to brake; its rule for changing down (not "never in mid-corner"); the steering limit (0.42 s is to 90 % of full lock, not to the stop); what fuel use follows (throttle and engine speed, not pace); tyre temperatures; "human-speed inputs" (true of the speed only, and by our own figures); that laps after the tenth slow all round the lap (they lose at one exit); the weave on 66 % of tenth laps (that count took in upshifts); the warm-up slides at 470 m (16 of 18, not 17); why the car was on soft tyres.
  - *Failed ideas:* medium tyres (0.57 s was against a run two days older); tyre pressures; three model lines (two); gearing (calculated, never driven); harder braking (its first form was faster); that no slide alarm comes in time (one does).

  The source files behind the errors about the 1:52.66, the stored maps (November and December 9), the AI's lap, the slide alarm, fuel, the weave, learning by the clock and the 2nd-gear rule carry a dated note.
- **Computed for it:** effort and best laps from `records/results/` and the run records; section times, corner speeds and pedal use from nine full logs (December 9 to 24) on one line; held cornering from three logs and the balance from the twelve latest; the throttle held back from nine attempts of `optimum-q2`; the off-tracks by driver from the headers of the signal logs, placed on today's line, the driver taken from the log's own mark or the test's record (51 sessions of November 25 to 27 have neither: judged by the plan of those days and their pace), from December 6 to 13 from the driver's own output (four sessions of `designed` with provoked slides left out); the effect of the stored maps from the planned speeds in the logs of 125 sessions of the first driver, November 24 to 28; the two qualifying proofs and the race run from the laps' game times; fuel against throttle from 20 full logs, December 9 to 24; what a litre is worth from 24 sessions without practice and four race runs after one, December 17 to 23; the slide alarm from 624 full logs, December 17 to 24, the lifted rear wheel before slides from all 633 of those days; the hand-backs from the event logs of the same days, sessions with provoked slides left out, the steering in them from the full logs; the off-tracks, slides and weaves in practice from 136 ten-lap runs of the same days; the slides at 470 m from 180 qualifying sessions, December 22 to 24; the loss after the tenth lap from seven long practices; full braking from 14 logs of December 23 and 24, weight and wheel loads from 20 of December 14, 15 and 24, dips and crests from 30 of December 19 to 24 (their short peaks and the two hardest corners from 26 of December 24) and the heights in the track file; tyre temperatures from six practices of December 24, wear from 69 runs of December 22 to 24; engine stalls from all full logs of December 20 to 24; how often the pedals turn back from 59 runs of December 24 and one of December 15; the clutch from 97 logs, every sixth run of December 17 to 24; the gear at 3140 m from 394 sessions on 30 L or less, December 17 to 24, the one at 3885 m from the first block of December 23; the settings from the model file.
- **Recomputed from the stored laps** and matching their plans, apart from the corrections above: every gain in the second table of section 3, through the ten-lap means of 23 steps from plan H's first safe driver to L.86, the paired race runs from L.35 to L.60, the qualifying medians from L.61 to L.86, the gain from practice (0.32 s, both sides on 18 L) and from learning by the clock, the first test of the 2nd-gear rule (0.02 s), what a spin in practice cost (0.65 s); from the drivers before it the lap times quoted for November 20 to 25, the sessions at Spa and Donington and the trials of `horizon`; and of the losses in section 6 the setups of December 13, the feasible plan, the steps to 14 m/s², the car's own mean line, the shorter preview, the learner's variants, the throttle hold, the lock limits and more speed while the error shrinks; and every test and attempt of the eleven blocks of December 23 and 24.
- **Not recomputed:** the rest, above all the other gains and losses of the drivers before `optimum` and what offline models predicted. Each was traced to the record in its plan or notes, with corrections found there taken in. Lap times before November 17 are in the notes only.
- **One car, one track, one setup, one weather (dry, 20 °C).** Everything about other tracks and cars here is expectation. `docs/plan-passport.md` is the first test of it.
