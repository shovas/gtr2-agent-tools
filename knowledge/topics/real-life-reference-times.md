# Real-life and benchmark lap times (the canonical list): Imola, and other tracks at the end

The one place for the reference times the project compares against. Each time says who set it: car, class, series, year, session. Other docs point here. Last checked 2026-12-10.

Track: Autodromo Enzo e Dino Ferrari, Imola, 1995 to 2006 layout, **about 4.93 km** (the 2005 San Marino Grand Prix ran 62 laps for 305.609 km, 4.929 km a lap; sources give 4.930 or 4.933 km; one mirror says 4.959 km). **4.909 km is the present layout** (reprofiled before Formula 1's 2020 return), not the 2005 one; earlier notes used it by mistake. The game's `4Imol` track is 4920 m. Our car: **Maserati MC12 GT1** (`gt/maserati_mc12`).

## 2005 FIA GT Championship, round 4: Imola Supercar 500 (29 May 2005) — context only (a year after the game's season; the MC12 ran under different rules)

| Time | What | Car, class, entry | Source, confidence |
|---|---|---|---|
| **1:45.835** | overall pole (qualifying) | **Chevrolet Corvette C5-R, GT1**, #6 GLPK-Carsport (Longin / Kumpen / Hezemans; which driver set it is not given) | Wikipedia race page, checked 2026-12-10 |
| about **1:46.227** | best **Maserati MC12** qualifying (pole + 0.392 s, third quickest) | Maserati MC12 GT1 (entry not named in the source) | Pirelli press release (fourth-model-plan.md source 13); the 0.392 s gap, not the entry, is what the source gives |
| **1:47.868** | race fastest lap | **Chevrolet Corvette C5-R, GT1**, #6 GLPK-Carsport | Wikipedia race page, checked 2026-12-10 |
| not found | MC12 race fastest lap | | the "1:47.4 to 1:47.9" race fastest laps in older notes came from a search summary, not checked at the source |
| about **1:52.4** (112.4 s) | race **average** lap of the winner | Chevrolet Corvette C5-R, GT1, #6, 97 laps, average speed 157.95 km/h | computed: 97 laps of about 4.93 km at 157.95 km/h (1:52.36 at 4.930 km, 1:52.43 at 4.933); includes pit stops and driver changes. Corrected 2026-12-10: the first version used 4.909 km and gave 1:51.9 |
| about **1:52.6** (1:52.61 to 1:52.68) | race **average** lap of the **fastest Maserati MC12** | Maserati MC12 GT1, #10 Vitaphone Racing (Babini / Biagi), 3rd, 97 laps, **+24.005 s** behind the winner | the gap from Racing Sports Cars (search summary 2026-12-10); computed as the winner's race time plus 24.005 s over 97 laps at 4.930 to 4.933 km; includes pit stops. An outside figure of 1:52.624 (user, 2026-12-10, from ChatGPT) agrees. Other MC12s: #15 JMB Racing (Bertolini / Wendlinger) 4th, 97 laps; #16 JMB (Peter / Buncombe / Rusinov) 5th, 96 laps; #9 Vitaphone (Bartels / Scheider) retired after 27 laps. Official fiagt.com timing not checked |

## The game's season is 2004 (checked in the game files 2026-12-10)

`GameData/Locations/Imola/4Imol.gdb`: "Imola, 2004 FIA GT Championship Round 8", **Length 4.933 km**, race 102 laps, track record "Fabrizio Gollin, 1:45.593, #002 Ferrari 550 Maranello". Our car `gt/maserati_mc12` is the **2004 AF Corse Maserati MC12, #33 (Mika Salo / Andrea Bertolini)** (`04033_GT_MC12.car`, classes include `2004, GT_2004, IMOLA`; sister car #34). **So the like-for-like real references are the 2004 Imola race, not 2005.** The game track (4920 m by our path) is within 0.3 % of 4.933 km: no length scaling.

## 2004 FIA GT Championship: Imola 500 km (5 September 2004) — the game's event

| Time | What | Car, class, entry | Source, confidence |
|---|---|---|---|
| **1:45.593** | overall pole | **Ferrari 550 Maranello, GT**, #2 BMS Scuderia Italia (Gollin / Cappellari) | Wikipedia race page, checked 2026-12-10; the same time is the game's track record |
| **1:46.975** | **#33's qualifying** (8th on the grid; best MC12) | Maserati MC12 GT1, #33 AF Corse (Bertolini / Salo) | Racing Sports Cars qualifying results (search snippet 2026-12-10); about 1.4 s off pole, as Autosport reported |
| **1:47.399** | race fastest lap | **Saleen S7-R, GT**, #5 Vitaphone Racing / Konrad Motorsport (Bartels / Alzen), the winner | Wikipedia race page, checked 2026-12-10 |
| **1:52.230** | race **average** lap of the winner | Saleen S7-R #5, 97 laps in **3:01:26.346**, 158.150 km/h | Racing Sports Cars race results, checked 2026-12-10; includes pit stops |
| **1:48.202** | **#33's best race lap** | Maserati MC12 GT1, #33 AF Corse | Racing Sports Cars race results ("FL Time" column; lap number not given), checked 2026-12-10. An outside summary credited it to a Pirelli release, but that release covers the 2005 race and has no such time |
| **1:52.675** | race **average** lap of **our car**, #33 AF Corse Maserati MC12 (Bertolini / Salo), **2nd**, 97 laps in **3:02:09.489** (157.530 km/h, +43.143 s) | Maserati MC12 GT1 (entered in GT, revised bodywork, narrower rear wing, no championship points) | Racing Sports Cars race results, checked 2026-12-10; includes pit stops and driver changes; #34 AF Corse MC12 (de Simone / Herbert) 3rd, 97 laps |

## Game benchmark (not real life)

| Time | What | Source |
|---|---|---|
| 1:48.0 to 1:48.6 | the game's own AI driving the Maserati MC12 at `4Imol` | the game's results file (1:48.258 and 1:48.565) and `ai_imola_mc12.csv` (two laps, 1:48.0 and 1:48.2 by distance over speed). Corrected 2026-12-24: the "1:46.9" in this table and in older documents is the same recording summed by `gtr2-corner-budget.py` over whole 100 m stretches, 4,800 of 4,865 m. The AI's physics is simplified, so this is a benchmark, not the car's limit |

## Project targets and where they come from

| Target | Time | Derived from |
|---|---|---|
| within 5 s of our car's real qualifying | 1:51.975 | #33's 1:46.975 + 5 s: **met** by the 1:51.74 mean (H.46) |
| M3 (and the older "within 5 s" goal) | 1:50.8 (plan H revision 6: 1:50.6) | first derived from the **2005** overall pole (Corvette, 1:45.835) + 5 s, the wrong year for the game; the game's own 2004 overall pole (Ferrari 550, 1:45.593) + 5 s is **1:50.6** |
| M4 | 1:48.5 | the game AI's lap with the MC12 (benchmark above), not a real-life time |
| real-life marks | 1:48.202 (#33 best race lap), 1:46.975 (#33 qualifying), 1:45.593 (2004 overall pole, Ferrari 550) | above; 2005 context: MC12 1:46.2, Corvette 1:45.835 |

Current reliable mean (10 clean flying laps): 1:51.74 (plan H, H.46, 2026-12-10): **+4.765 s on #33's qualifying (1:46.975), +3.538 s on its best race lap (1:48.202), +6.147 s on the overall pole (1:45.593)**, and 0.935 s under #33's 2004 race **average** (1:52.675) and 0.9 s under the fastest MC12's 2005 average (about 1:52.6); race averages include pit stops and driver changes, so neither is like for like.

## Other tracks (plan Passport, `docs/plan-passport.md`)

All from the 2004 season, checked 2026-12-24. **Confidence: web search summaries and the game's own files; no page was read.**

| Track | Fact | Source |
|---|---|---|
| Oschersleben, 19 September 2004 | overall pole **1:23.543**, #4 Konrad Motorsport Saleen S7-R | `4Oschersleben.gdb` "Track Record"; the same time in a web search of the qualifying result and of [Wikipedia's race page](https://en.wikipedia.org/wiki/2004_FIA_GT_Oschersleben_500km) |
| Oschersleben | the AF Corse MC12's first win, one round after its debut at Imola | the same Wikipedia page and [Pirelli's release](https://press.pirelli.com/fia-gt-2004-pirelli-gains-an-historical-victory-with-maserati/), search summary |
| Oschersleben | AF Corse MC12s: qualifying **1:23.728** (#33, 4th on the grid) and 1:23.981 (#34, 6th); fastest race laps **1:25.683** (#33) and 1:25.856 (#34); #33 won, 118 laps in 3:00:27.405 | read 2026-12-25 from racingsportscars.com ([grid times](https://www.racingsportscars.com/photo/Oschersleben-2004-09-19.html), [race results](https://www.racingsportscars.com/results/Oschersleben-2004-09-19.html)); one site only. Wikipedia's table lists the #4 car as a Lamborghini; that site and the game's file say Saleen S7-R |
| Oschersleben | race **average** lap of the winner, our car #33: **1:31.758** | computed: 3:00:27.405 over 118 laps (row above); includes pit stops and whatever slowed the field |
| Oschersleben | overall fastest race lap **1:24.701**, car #5 Vitaphone Racing | [Wikipedia's race page](https://en.wikipedia.org/wiki/2004_FIA_GT_Oschersleben_500km), statistics, read 2026-12-27; its results table is unclear on the car's model; not checked elsewhere |
| Brno | the track file's record is **1:56.654**, Matteo Bobbi, Ferrari 550; taken to be the 2004 pole, as at Imola and Oschersleben, not checked outside the game | `4Brno.gdb` |
| Dubai | the track file's record is a copy of Brno's: no target | `4Dubai.gdb` |
