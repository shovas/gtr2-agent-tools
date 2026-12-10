# Real-life and benchmark lap times at Imola (the canonical list)

The one place for the reference times the project compares against. Each time says who set it: car, class, series, year, session. Other docs point here. Last checked 2026-12-10.

Track: Autodromo Enzo e Dino Ferrari, Imola, 1995 to 2006 layout, **about 4.93 km** (the 2005 San Marino Grand Prix ran 62 laps for 305.609 km, 4.929 km a lap; sources give 4.930 or 4.933 km; one mirror says 4.959 km). **4.909 km is the present layout** (reprofiled before Formula 1's 2020 return), not the 2005 one; earlier notes used it by mistake. The game's `4Imol` track is 4920 m. Our car: **Maserati MC12 GT1** (`gt/maserati_mc12`).

## 2005 FIA GT Championship, round 4: Imola Supercar 500 (29 May 2005)

| Time | What | Car, class, entry | Source, confidence |
|---|---|---|---|
| **1:45.835** | overall pole (qualifying) | **Chevrolet Corvette C5-R, GT1**, #6 GLPK-Carsport (Longin / Kumpen / Hezemans; which driver set it is not given) | Wikipedia race page, checked 2026-12-10 |
| about **1:46.227** | best **Maserati MC12** qualifying (pole + 0.392 s, third quickest) | Maserati MC12 GT1 (entry not named in the source) | Pirelli press release (fourth-model-plan.md source 13); the 0.392 s gap, not the entry, is what the source gives |
| **1:47.868** | race fastest lap | **Chevrolet Corvette C5-R, GT1**, #6 GLPK-Carsport | Wikipedia race page, checked 2026-12-10 |
| not found | MC12 race fastest lap | | the "1:47.4 to 1:47.9" race fastest laps in older notes came from a search summary, not checked at the source |
| about **1:52.4** (112.4 s) | race **average** lap of the winner | Chevrolet Corvette C5-R, GT1, #6, 97 laps, average speed 157.95 km/h | computed: 97 laps of about 4.93 km at 157.95 km/h (1:52.36 at 4.930 km, 1:52.43 at 4.933); includes pit stops and driver changes. Corrected 2026-12-10: the first version used 4.909 km and gave 1:51.9 |
| about **1:52.6** (1:52.61 to 1:52.68) | race **average** lap of the **fastest Maserati MC12** | Maserati MC12 GT1, #10 Vitaphone Racing (Babini / Biagi), 3rd, 97 laps, **+24.005 s** behind the winner | the gap from Racing Sports Cars (search summary 2026-12-10); computed as the winner's race time plus 24.005 s over 97 laps at 4.930 to 4.933 km; includes pit stops. An outside figure of 1:52.624 (user, 2026-12-10, from ChatGPT) agrees. Other MC12s: #15 JMB Racing (Bertolini / Wendlinger) 4th, 97 laps; #16 JMB (Peter / Buncombe / Rusinov) 5th, 96 laps; #9 Vitaphone (Bartels / Scheider) retired after 27 laps. Official fiagt.com timing not checked |

## 2004 FIA GT Imola 500 km

| Time | What | Car, class | Source, confidence |
|---|---|---|---|
| 1:45.593 | overall pole | Ferrari 550 Maranello (Gollin), GT | web search summary 2026-11-22, not checked at the source |
| about 1:47.0 | best Maserati MC12 qualifying | Maserati MC12 | same; about 1.4 s off pole |

## Game benchmark (not real life)

| Time | What | Source |
|---|---|---|
| 1:46.9 to 1:48.6 (earlier measurement 1:48.0 to 1:48.6) | the game's own AI driving the Maserati MC12 at `4Imol` | `ai_imola_mc12.csv`; plan H section 0. The AI's physics is simplified, so this is a benchmark, not the car's limit |

## Project targets and where they come from

| Target | Time | Derived from |
|---|---|---|
| M3 (and the older "within 5 s" goal) | 1:50.8 | the **overall** 2005 pole (Corvette, 1:45.835) + 5 s; within 5 s of the best **MC12** qualifying (1:46.2) would be 1:51.2 |
| M4 | 1:48.5 | the game AI's lap with the MC12 (benchmark above), not a real-life time |
| beating real life | 1:46.2 (MC12 qualifying), 1:45.8 (overall pole, Corvette) | above |

Current reliable mean (10 clean flying laps): 1:51.74 (plan H, H.46, 2026-12-10): about 0.9 s under the fastest MC12's 2005 race **average** (about 1:52.6, which includes pit stops and driver changes, so not like for like).
