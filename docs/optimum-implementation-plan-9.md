# `optimum`, implementation plan I: setups for qualifying and best-race-lap targets (2026-12-10)

**Status: complete 2026-12-13 (every card S0 to S8 run, I.1 to I.35; see section 7). Bases: qualifying q1 1:49.90 (median of 5), race best lap 1:49.74, race pace 1:50.36; no setup lever and no driver re-screen adopted. Awaiting the user's review; the next work is a per-setup corner-speed model (a new plan).** Started 2026-12-13 (user's go-ahead after plan H closed with M4 open). Earlier status: planned, not started. Plan I begins only after plan H (`docs/optimum-implementation-plan-8.md`) is finished (its milestones reached or its cards closed). Until then **no car setup changes** (user, 2026-12-10, confirming the 2026-11-21 pause: driving first, setup later). Before plan I starts, it gets the same review as plan H's revisions (facts checked against the game files and logs of that day).

## 0. Why a second plan

Lap times depend on the car's setup, and setups differ by session:

| Session | Typical setup | Real target it is compared with (2004 Imola, our car #33 AF Corse MC12 GT1) | Can the default setup be the basis? |
|---|---|---|---|
| Practice | race-like, fuel for a run, used tyres | none published | **yes** |
| Race, average lap | race setup, race fuel at the start, pit stops | 1:52.675 (97 laps in 3:02:09.489, pit stops included) | **yes** (with the pit-stop caveat; plan H's V2 estimates the clean race pace) |
| Race, best lap | race setup, light fuel late in a stint, tyres in their window | RL1 **1:48.202** | **no**: race setup but light fuel and peak tyres, not the game's default fuel |
| Qualifying | qualifying setup: minimum fuel, fresh tyres, a setup for one or two laps | RL2 **1:46.975** (#33), RL3 **1:45.593** (overall pole, Ferrari 550) | **no** |

Plan H measures the driver on the **default setup** (`MC12_Pirelli.hdc` in the game folder: Medium compound (**S0, 2026-12-13: in fact Soft since 2026-11-22, see section 3a**), `FuelSetting=49`, about 50 litres, pressures 50/55, `RearBrakeSetting=58`, `BrakePressureSetting=20`, the default gears). That is the right basis for the practice and race-average comparisons, and the wrong one for RL1 to RL3: reaching them on the default setup cannot be assumed, and missing them on it does not show the driver is short.

## 1. Rules carried over (they bind plan I)

- **One mechanism per screen**, within-session A/B (ABBA where the session allows), then the user rule for a pass (10 clean flying laps, mean at least 0.1 s under the same-day base) for race-pace setups. A different rule for qualifying (section 4) only with the user's agreement.
- **Setup results are car, tyre and track specific** (memory note `setup-findings-are-car-tyre-track-specific`): every result is labelled MC12 / Pirelli compound / `4Imol`, never copied to another combination.
- **No aids, human-like inputs, geometry-only track limits**: unchanged.
- **Setups live in the game folder's git repository**, changed only through files there (never `Documents\GTR2` by hand), one commit per setup tried, reverted with git; the setup in use is logged with every lap (file name and its hash in the full log header).
- **Fuel**: sessions stay short rather than carrying extra fuel (memory note `more-laps-by-sessions-not-fuel`); plan I adds the light-fuel case deliberately and labels it.
- **The driver is frozen while a setup is screened** (plan H's final model and options); after a setup is adopted, the driver's setup-sensitive options are re-screened on it (section 3, S6), because plan H tuned them on the default.

## 2. What a setup changes (to measure, not assume)

| Lever | Expected effect | Applies to | First evidence on file |
|---|---|---|---|
| Fuel load | mass; about 4 litres a lap here; light fuel faster per lap | qualifying, best race lap | none measured as a lap-time slope |
| Tyre compound | Soft about 0.6 s a lap faster but good for 3 to 4 laps (2026-11-21, aided driver) | qualifying (Soft), race (Medium/Hard) | `docs/analog-driving.md`, aided era: to re-measure |
| Tyre pressures | higher slightly faster (2026-11-21, aided driver) | both | same |
| Tyre temperature | peak at laps 2 to 3; fronts run cold (plan H P0j) | qualifying timing (which lap counts) | plan H D5 |
| Aero (wings) | top speed against cornering grip; Imola has long full-throttle sections | both | none |
| Gearing (final drive, ratios) | the gear for each corner (plan H's corner-ahead gear works with the default ratios) | both | plan H D2 |
| Brake bias and pressure | threshold braking (plan H D3: 12.5 m/s2 at 0.85 pedal on the default) | both | plan H D3 |
| Differential, springs, anti-roll bars, ride height, camber | balance, traction on exits, kerbs | both | none |

## 3. Phases (in order)

| Card | Work | Done when |
|---|---|---|
| **S0** inventory | the default setup in full (every `.hdc` value and its legal range in the game), the 2004 real-life session facts that matter (qualifying fuel and tyre rules in the 2004 FIA GT regulations, whether qualifying tyres existed for Pirelli GT1, pit-stop count and fuel in the race), the game's fuel consumption and tyre wear per lap on the default | a table in this file with sources; nothing changed |
| **S1** session definitions | three protocols: **race pace** (default or race setup, race fuel, 10 flying laps, mean), **race best lap** (race setup, the fuel a late stint carries, best clean lap over sessions), **qualifying** (qualifying setup, minimum fuel for out lap + 2 to 3 flying laps + in lap, fresh tyres, best clean lap) | protocols written; `gtr2-explore.py` or the lap check can run each (fuel and tyre set by the setup file only) |
| **S2** offline sensitivity | with plan H's models (M1 to M3, the plant, the plan's speed profile) estimate each lever's lap-time effect: fuel mass, wing levels, final drive, brake bias | a ranked list with ranges; levers under 0.05 s a lap are dropped |
| **S3** fuel | the light-fuel effect measured: the same setup at race fuel and at qualifying fuel, A/B across sessions with the same-day base | a measured seconds-per-litre slope with its range |
| **S4** tyres | compound and pressures re-measured on the plan H driver (the 2026-11-21 results were with aids on): Soft for qualifying (which lap peaks), Medium/Hard for race pace | per-compound best-lap lap number and gain |
| **S5** car setup levers | S2's top levers one at a time (aero, gearing, brake bias, then balance), each alternated between sessions (ABBA over sessions, each with its same-day base), because a setup change needs the garage or a restart (outside review, 2026-12-10) | each lever adopted or rejected with its numbers, per session type |
| **S6** driver re-screen | on each adopted setup, re-screen plan H's setup-sensitive options (steering feedforward, gear guard lateral, slip governor, brake map, plan scale) by A/B | the driver's options per setup recorded |
| **S7** qualifying attempts | the qualifying protocol on the qualifying setup, compared with RL2 (1:46.975) and RL3 (1:45.593) | best clean lap and the gap recorded; a separate model entry (`optimum-q<n>`) |
| **S8** race attempts | the race protocols on the race setup: mean against the race pace estimate (V2), best lap against RL1 (1:48.202) | recorded; the race setup kept separate from the qualifying one |

## 3a. S0 inventory (2026-12-13, read from the game folder; nothing changed)

Source: `GameData/Teams/GT/Maserati MC12 Teams/MC12_Pirelli.hdc`, `MC12.grb`, `GameData/Teams/Pirelli_GTSET2.tyr`. A range is (first value, step, count); a setting is the index into it.

| Group | Default (index -> value) | Range |
|---|---|---|
| Tyres | brand `Pirelli_GTSET2`; compound index 0 front and rear | compounds in file order: Soft, Medium, Hard, Intermediate, Wet, Monsoon. **Index 0 is Soft** (file order; the 2026-11-21 runs used 0 as Soft and saw hotter tyres, `docs/analog-driving.md`). Not yet read back in the garage |
| Pressures | front 50 -> 170 kPa, rear 55 -> 175 kPa | 120 to 225 kPa, 1 kPa steps |
| Fuel | 49 -> 50 L; 3 pit stops planned at 64 L | 1 to 100 L |
| Aero | front wing 1 of 0 to 1 (3.0, 4.0); rear wing 9 of 0 to 11 (11 to 22) | radiator 3 (0 to 3), brake ducts 3 (0 to 4) |
| Brakes | rear bias 58 -> 0.490 rear (0.200 + 58 x 0.005); pressure 20 -> 1.00 | bias 0.200 to 0.800; pressure 0.80 to 1.00 (the default is the maximum) |
| Gearing | one final drive only, 10:31 (3.10); gears by index: 1st 0 (2.92), 2nd 3 (2.07), 3rd 7 (1.61), 4th 12 (1.33), 5th 18 (1.16), 6th 22 (1.05) | 26 ratios from 2.92 to 0.92; **final drive not adjustable: top speed is set by 6th gear alone** |
| Differential | power 8 -> 0.40, coast 10 -> 0.50, preload 1 -> 100 Nm | power and coast 0 to 1.0 in 0.05; preload 80 to 160 Nm |
| Suspension | front anti-roll 12 -> 130 kN/m, rear 3 -> 20 kN/m; springs front 4 -> 320 kN/m, rear 1 -> 280 kN/m (x 0.60 motion); ride height front 3 -> 0.065 m, rear 4 -> 0.080 m | anti-roll front 10 to 250 kN/m, rear 5 to 100 kN/m; springs 11 steps each; ride height 8 steps each |
| Alignment | camber front 17 -> -2.8 deg, rear 25 -> -2.0 deg; toe front 19 -> -0.1, rear 21 -> +0.1; caster 10 -> 2.5 deg | camber -4.5 to +2.0 deg; toe -2.0 to +2.0; caster 0 to 7.0 deg |
| Steering lock | 20 -> 15 deg | 5 to 23 deg (the driver's lock tables depend on it: S6) |
| Driveline | manual shifts, upshift and downshift delay 0.10 s, `DownshiftBlipThrottle` 0.50 | not setup items |

**S0 finding: plans G and H ran on the Soft compound, not Medium.** The original file (`MC12_Pirelli_hdc_BAK_261121_SETUP`) has compound 1 (Medium); game repo commit `4dcc25a` (2026-11-22, a tyre-temperature test) set 0 (Soft) and it was never set back. A diff against the original shows the compound as the **only** difference. So every plan G and plan H lap, B_ff19's 1:50.27 included, is **Soft + 50 L**, and the setup this plan's section 0 calls "the default" (Medium) has not been driven by the current driver. Consequences: (a) B_ff19 is the base for Soft; (b) the race-pace base on the original Medium setup has to be measured (S4's first session) before race comparisons; (c) the 2026-11-21 note that Soft loses pace after about 4 laps (aided driver) did not show in plan H's 10-lap sessions on Soft, which S4 re-checks.

**Fuel and wear (S0):** the profile runs fuel and tyre-wear multipliers at 1 in every session type. **Fuel use measured 2026-12-13 from game memory: 3.04 to 3.06 L a lap** at B_ff19's pace (double at GTR2.exe + 0x816768, `scripts/gtr2_driving/wear.py`; laps 2 to 5: 43.55, 40.51, 37.45, 34.39 L), so 50 L lasts about 16 laps (the 2026-11-21 estimate of 4 L a lap, from running dry at 2:00 pace, was high). A qualifying run (out lap + 3 flying + in lap) needs about 15 L plus a margin. The engine file gives `FuelConsumption=7.00e-005`, `FuelEstimate=0.78` (units not established). **Tyre wear is readable (2026-12-13)** from the game's own memory, read only, no plugin: four doubles at GTR2.exe + 0x816C70 (0x00C16C70), 0x500 apart, FL FR RL RR, 1.0 new (`scripts/gtr2_driving/wear.py`; found with `scripts/gtr2-wear-hunt.py --scan --dtype f8`, checked in a second game process: 0 before the car loads, 1.0 at the pit exit, then falling). Steam exe SHA256 0d355d96...550f only. On Soft at B_ff19's pace the raw value falls per lap about FL 0.0009, FR 0.0012, RL 0.0024, RR 0.0026 (laps 2 to 11, one session): by Crew Chief's convention (0.6875 worn out) about 0.8 % of rear tread life a lap, so wear is small over a 10-lap session.

**S0 is closed** (wear: see above) with two notes kept open: the garage read-back of the compound, and the 2004 rules text (no longer a gate).

**Real-life facts (S0, open):** the 2004 FIA GT sporting regulations (tyre allocation per session, qualifying fuel, minimum weight) were not found in a first search; the MC12 raced Imola 2004 in GT1 with revised bodywork and a narrower rear wing, without points (2004 FIA GT Championship, Wikipedia). Qualifying uses Soft and minimum fuel regardless (user, 2026-12-13, decision 3).

**Leads for S2:** H.134 found the engine at the limiter (7431 rpm) on every lap. If that happens in 6th on the long straights, a longer 6th (index 23 or 24) is the first gearing lever; if it is in the lower gears only, the ratio spacing is. To be read from the B_ff19 logs (gear at limiter by track position) before any game session.

### S2 gearing (2026-12-13, offline, `scripts/gtr2-gearing-sim.py` on B_ff19's H.98 log, laps 2 to 10)

The tool fits the logged full-throttle acceleration to the engine curve (17 437 samples, residual 0.50 m/s2; tyre radius 0.335 m from rpm and speed) and times the 88 full-throttle stretches (10 a lap) under other gearings: the current gearing reproduces the logged stretch times to 0.1 %. Findings:

- The car upshifts at 7040 rpm (median) and spends 0.111 s in neutral per upshift, about 17 upshifts a lap. The 7431 rpm H.134 saw is the engine revving free in neutral, not in gear. Top speed 68.3 m/s in 5th; **6th is never used**.
- Single gear changes: -0.014 to +0.078 s a lap; rev limit settings 7200 to 7800: under 0.003. The best combination found (2nd 2.13, 3rd 1.71, 4th 1.39, 5th 1.21): **-0.03 s a lap**.
- **Gearing is dropped** (under the 0.05 s cut). The full-throttle part of the gap to M4 is not gearing; on a fixed engine and drag it is the speed the car carries onto each straight (exits) and possibly the aero (wing levels, S2 next).

### S2 aero (2026-12-13, offline, B_ff19's H.98 log, laps 2 to 9 of 10)

Wing coefficients from the `.hdc` (`FWDragParams`/`FWLiftParams`, `RWDragParams`/`RWLiftParams`, force = coefficient x 0.5 rho v^2 taken as 0.61 v^2, the same factor for drag and lift so the balance between them holds whatever the true factor). Current: front wing 1 of 0..2, rear wing 9 of 0..11.

- **Straights:** `gtr2-gearing-sim.py --drag-delta` (new option) on the full-throttle stretches: rear wing 9 to 5 -0.031 s a lap, 9 to 11 +0.017; front wing 1 to 0 -0.017, 1 to 2 +0.015. Drag is a small term at this car's speeds.
- **Corners:** the logged total wheel load fits 2.57 v^2 + 12 292 N (the car makes about 4 100 N of downforce at 40 m/s). With grip proportional to load, a lift change dL slows the grip-limited parts by 0.5 dL / load; summed over the 61.5 s a lap below full throttle (an upper bound: not all of it is grip-limited): rear wing 9 to 11 -0.098 s, 9 to 5 +0.197; front wing 1 to 2 -0.195, 1 to 0 +0.195.
- **Net (upper bounds):** **front wing 1 to 2 about -0.18 s a lap**, rear wing 9 to 11 about -0.08 s; less wing loses. More front wing also moves the balance forward, which is the right way for the 1940 m corner's steering-saturated understeer (plan H). Ranked for S5: front wing 2 first, then rear wing 10 to 11 (with front wing 2, to hold the balance).

### S2 brake bias (2026-12-13, from plan H's record)

Rear share 0.49 (`RearBrakeSetting` 58 of 0.200 + 0.005 n), pressure at its maximum 1.00. B_ff19 brakes gently and long (plan H braking-zone audit: pedal 0.2 to 0.56; the plan's 12.5 m/s2 needs 0.85), so no wheel reaches its lock limit and the split between axles does not set the stopping distance: **brake bias is held, not tested**, until a driver change brakes at the threshold (plan H's coherent-braking line). Fuel (S3) and compound (S4) are measured in game; aero goes to S5 first.

### S1 session protocols (2026-12-13)

All three use B_ff19 (plan H's frozen driver, command in `docs/current-mission.md` H.98 and the explore runs of 2026-12-13) through `gtr2-explore.py --kind none --run` (launcher inside; the game folder is reverted after each run). Fuel and compound are set **only in the setup file** (`MC12_Pirelli.hdc`, `FuelSetting` index n = n + 1 litres, `FrontTireCompoundSetting`/`RearTireCompoundSetting`: 0 Soft, 1 Medium), changed by a commit in the game repo before the run and reverted by a second commit after it. Each lap's record (`SESSION` lines, `meta["laps"]`) now carries the tyre wear [FL FR RL RR] and the fuel litres read from game memory (`gtr2_driving/wear.py`), so every protocol records its own wear and fuel.

| Protocol | Setup | Fuel | Laps | Result |
|---|---|---|---|---|
| **R1 race pace** | race setup (Medium unless S4 says otherwise) | 50 L (`FuelSetting=49`) | out lap + 10 flying | mean of the 10 flying laps; pass rule as plan H (10 clean, mean 0.1 s under the same-queue base) |
| **R2 race best lap** | race setup | 20 L (`FuelSetting=19`, a late stint) | out lap + up to 4 flying, best of 2 sessions | best clean lap |
| **Q qualifying** | qualifying setup, **Soft** (user 2026-12-13) | 16 L (`FuelSetting=15`): out lap + 3 flying + in lap at 3.05 L a lap = 15.3 L, the margin covers a slow out lap | out lap + 3 flying | per session: best clean lap and its lap number (tyre peak); **pass rule (user, 2026-12-10): the median of the best clean laps of 5 fresh sessions, 0.1 s under the previous qualifying base**; single sessions are screens only |

Q and R2 stop after their flying laps (`--laps 3` or 4); the in lap is not driven (the tools stop the session), so the fuel margin is for the out lap only.

## 3b. Results (in-game sessions)

| # | Card | Setup (change from the Soft default) | Laps | Result |
|---|---|---|---|---|
| I.1 | S4 race-pace base, protocol R1 | **Medium** (compound 1), 50 L | 10 flying, 0 off-tracks, 2 impacts (laps 2 and 7, single spikes) | **mean 1:50.84** (1:52.17, 1:50.75, 1:50.41, 1:50.85, 1:50.63, 1:50.32, 1:51.23, 1:50.52, 1:50.78, 1:50.69); best 1:50.32; laps 2 to 10 mean 1:50.69. Against Soft's 1:50.27 (H.98): **Medium +0.57 s a lap**, first lap 1.5 s slower (cold). Wear per lap (memory): FL 0.0005, FR 0.0007, RL 0.0012, RR 0.0013, half of Soft's. Fuel 3.04 L a lap (43.76 to 16.44 L). Log full_20261213_104025.csv. Game repo: a678b8b then reverted (deb0501). |
| I.2 | S5 aero, lever 1 | **front wing 2** (was 1), Soft, 50 L | 10 flying, **1 off-track** (lap 5, the 1940 m corner, x -530 z -414, 5 m deep), impacts on laps 2, 3, 4, 10 (single spikes) | 1:50.99, 1:50.97, 1:50.43, 1:50.03, (1:53.08 off), 1:51.15, 1:50.47, 1:50.16, 1:50.23, 1:50.45: the 9 laps without the off **mean 1:50.54**, +0.27 against H.98's Soft 1:50.27 (two days older; same-day base I.3 next). Not a pass: an off-track and no gain. Game repo 2243436, reverted. Log full_20261213_110242.csv. |
| I.3 | same-day base for I.2 | none (Soft, 50 L, front wing 1) | 10 flying, **1 off-track** (lap 3, the 1940 m corner, 2.6 m), single-spike impacts on laps 2, 8, 9, 10 | 1:50.82, 1:50.52, (1:51.71 off), 1:50.38, 1:50.17, 1:50.51, 1:50.55, 1:49.90, 1:50.10, 1:50.33: 9 laps **mean 1:50.36** (H.98 1:50.27). **I.2 front wing 2 is +0.18 s against it: rejected.** Both sessions went off once at the 1940 m corner, so the off is the driver's, not the wing's. Why the offline -0.18 did not show: B_ff19 drives a fixed speed plan (`--plan-file`, scaled by `--optimum-pedals 1.06`), so grip the setup adds is not asked for; only drag and balance changes reach the lap time. **Consequence for S5:** a grip lever is tested together with a raised plan scale (S6's re-screen in the same A/B), and drag levers (less wing) alone. Log full_20261213_112436.csv. |
| I.4 | S7 qualifying protocol Q (first) | Soft, **16 L** (`FuelSetting=15`) | out lap + 3 flying, 0 off-tracks | 1:50.81 (single-spike impact), 1:50.38, **1:50.21** best; fuel 9.77, 6.74, 3.73 L after each lap (3.03 L a lap; 16 L is enough). Against I.3's first laps at 50 L (1:50.82, 1:50.52) about **-0.2 s for 34 L less**: the fixed speed plan caps the gain again (lighter fuel helps only where the car falls short of the plan). I.5: the same at plan scale 1.08. Game repo: fuel commit kept for I.5. Log full_20261213_114639.csv. |
| I.5 | S6 plan scale on Q | Soft, 16 L, **`--optimum-pedals 1.08`** (was 1.06) | out lap + 3 flying, 0 off-tracks | 1:50.48, 1:49.99, **1:49.84** best, all clean: **-0.37 s** on I.4's best, every lap faster. The plan scale that the 50 L car could not hold (plan H) works on light fuel. I.6: 1.10. |
| I.6 | S6 plan scale on Q | Soft, 16 L, `--optimum-pedals 1.10` | **failed on the first flying lap**: a hit at x -1179 z -501, then stopped at x -1149 z -504 (session ended, no lap) | 1.10 too fast; I.7 bisects at 1.09. Log full_20261213_120428.csv. |
| I.7 | S6 plan scale on Q | Soft, 16 L, `--optimum-pedals 1.09` | 3 flying, **1 off-track** (lap 2) | 1:51.02, (1:51.34 off), 1:50.37: slower than 1.08 and an off. **1.08 is the qualifying plan scale**; I.8 repeats it (a screen; the pass rule needs 5 sessions). |
| I.8 | S7 Q, second session (repeat of I.5) | Soft, 16 L, `--optimum-pedals 1.08` | 3 flying, 0 off-tracks | 1:51.31, **1:49.61**, 1:49.64. **Candidate optimum-q1: B_ff19 with `--optimum-pedals 1.08`, Soft, 16 L; best clean laps so far 1:49.84 (I.5) and 1:49.61 (I.8), median of 2 = 1:49.73** (correction 2026-12-13: the agreed qualifying rule is the median of 5 sessions' best clean laps, so three more sessions are due before q1 is a base) (the best lap of any model so far; plan H's best single lap 1:49.79). Against RL2 1:46.975: +2.64 s; RL3 1:45.593: +4.02 s. Game repo fuel commit reverted after this session. |
| I.9 | S8 race best lap R2 | Soft (race setup: Soft wears under 1 % of tread life a lap, Medium is +0.57 s), **20 L**, `--optimum-pedals 1.08` | 4 flying, **2 off-tracks** (laps 3, 4) | 1:53.28, 1:50.12 (single-spike impact), (1:50.57 off), (1:51.80 off): no clean fast lap. 1.08 is at the edge; I.10 at 1.07. |
| I.10 | S8 race best lap R2 | Soft, 20 L, `--optimum-pedals 1.07` | 4 flying, 0 off-tracks (single-spike impacts laps 2, 4) | 1:51.32, 1:50.63, **1:49.74**, 1:50.31. **R2 best clean lap 1:49.74** against RL1 1:48.202: +1.54 s. Next: R1 race pace (50 L, 10 laps) at 1.07 against I.3's 1:50.36. Game repo fuel commits reverted (50 L). |
| I.11 | S8 race pace R1 | Soft, 50 L, `--optimum-pedals 1.07` | 10 flying, **2 off-tracks** (laps 2, 9), impacts laps 1, 6, 7 | 1:50.64, (1:52.10 off), 1:51.29, 1:50.42, 1:51.12, 1:51.29, 1:51.67, 1:51.90, (1:51.72 off), 1:50.05: about 1:51.1, slower than I.3 (1:50.36 at 1.06). **The full car cannot hold the light car's plan.** Next: the plan scale follows the fuel read live from memory (new `--optimum-fuel-scale L_FULL L_LIGHT SCALE_LIGHT`), I.12. |
| I.12 | S8 race pace R1 | Soft, 50 L, 1.06 with **`--optimum-fuel-scale 45 20 1.0142`** (1.06 at 45 L to 1.075 at 20 L; events: 46.8 L 1.0000, 43.7 L 1.0007, ... rising each lap) | 10 flying, **1 off-track** (lap 7) | 1:50.88, 1:50.64, 1:50.69, 1:50.63, 1:50.20, 1:49.82, (1:51.97 off), 1:51.36, 1:51.35, 1:50.31: 9 laps mean 1:50.65, +0.29 against I.3. **Rejected.** The option works (fuel read live each lap) and stays off. Race pace stays B_ff19 at 1.06 (I.3 1:50.36). Session-to-session spread on the same driver is about 0.3 s, and the 1940 m corner costs one off in most 10-lap sessions today. |
| I.13 | S5 aero on Q, grip lever with a raised scale | Soft, 16 L, **rear wing 11** (was 9), `--optimum-pedals 1.09` | **3 off-tracks on the first flying lap** (1:56.29), session stopped | Rejected. More rear downforce moves the balance to understeer, and the car is front-limited at the 1940 m corner (plan H). Wings: front 2 (I.2) and rear 11 both lose; the default wings stay. |
| I.14 | S5 balance on Q | Soft, 16 L, **front anti-roll bar 9** (was 12, softer front for less understeer), 1.08 | 3 flying, 0 off-tracks (single-spike impacts laps 2, 3) | 1:50.22, 1:50.82, 1:50.14: best 0.53 s slower than q1 (1:49.61); first lap the fastest first lap at 1.08 (I.5 1:50.48, I.8 1:51.31). Rejected for qualifying; the warmer-first-lap sign is noted for a later look. |
| I.15 | S4 pressures on Q | Soft, 16 L, **pressures +10 kPa** (180 front, 185 rear; were 170/175), 1.08 | 3 flying, all clean | 1:50.55, 1:50.82, 1:50.06: best 0.45 s slower than q1. Rejected. Note: the two q1 sessions (1:49.84, 1:49.61) may sit at the fast end of a ~0.4 s session spread; a lever needs to beat 1:49.84 in two sessions to replace q1. |
| I.16 to I.18 | S7 q1 sessions 3 to 5 | Soft, 16 L, 1.08 | 3 x 3 flying, 0 off-tracks | I.16 1:50.43, (1:49.86 single-spike impact), 1:50.61; I.17 1:50.56, 1:50.05, **1:49.90**; I.18 1:50.50, 1:50.21, (1:49.97 impact). **q1 established: median of the 5 sessions' best clean laps (1:49.84, 1:49.61, 1:50.43, 1:49.90, 1:50.21) = 1:49.90** (1:49.86 if single-spike impacts are counted as seams). This is the qualifying base: RL2 1:46.975 +2.93 s, RL3 1:45.593 +4.31 s. Logs full_20261213_135822, 140705, 141549. |
| I.19 | S5 balance on Q (screen) | Soft, 16 L, **rear anti-roll bar 6** (was 3), 1.08 | 3 flying, 0 off-tracks | 1:50.20, (1:50.34 impact), 1:50.14: best 0.24 s over q1's median. Rejected as a screen. |
| I.20 | S5 differential on Q (screen) | Soft, 16 L, **diff power 5** (was 8: less lock on power), 1.08 | 3 flying, all clean | 1:50.63, **1:49.74**, 1:50.32: best 0.16 s under q1's median; I.21 to I.24 complete 5 sessions. |
| I.21 to I.24 | S5 differential, sessions 2 to 5 | as I.20 | 4 x 3 flying, **2 off-tracks** (I.21 lap 1, I.22 lap 2) | best clean laps 1:50.18, 1:50.62, 1:49.92, 1:50.13; with I.20's 1:49.74 the **median is 1:50.13**, +0.23 against q1's 1:49.90. **Rejected**: I.20 was the fast end of the spread. |
| I.25 to I.26 | S6 plan scale on Q, bisection | Soft, 16 L, `--optimum-pedals 1.085` | I.25: 3 flying (one single-spike impact), I.26: **3 off-tracks on the first flying lap** (x 590 to 626, z 434 to 476), stopped | I.25 best 1:50.84. **1.08 is the edge**: 1.085, 1.09 and 1.10 all fail. |
| I.27 | next-plan screen: envelope path on the light car | Soft, 16 L, B_ff19 with `--optimum-path optimum_path_env.npz`, 1.06 | **3 off-tracks, no lap**, stopped | As H.118 on 50 L: B_ff19's pedal law (the integral's overshoot) cannot drive the envelope plan at either fuel load. The per-setup plan needs the coherent braking line (H.117, H.127) under it. Log full_20261213_153339.csv. |
| I.28 | next-plan screen: coherent envelope plan (H.127's command) on the light car | Soft, 16 L, `optimum_path_env.npz`, zones 12.5, brake map, integral out of braking and frozen in it, measured exits, scale **1.11** | 3 flying, **1 off-track** (lap 1), impacts lap 3 | (1:52.40 off), **1:50.60**, 1:51.22: 0.7 s behind q1, the same gap as H.127 against B_ff19 on 50 L (+0.52). **The light car does not change the coherent line's deficit**; closed for plan I. Log full_20261213_153848.csv. |
| I.29 to I.31 | S6 driver re-screen on q1 (one option changed each) | Soft, 16 L, 1.08 | 3 x 3 flying | **I.29 `--optimum-ff 2.0`**: 1:50.55, 1:50.27, **1:49.82**, all clean; **I.30 slip governor 0.45**: 1:50.67, 1:49.93, 1:50.19, all clean, even; **I.31 gear guard lateral 16**: one off-track (lap 1), best clean 1:49.97. Only ff 2.0 is under q1's median: I.32 to I.35 complete its five sessions. |
| I.32 to I.35 | S6 ff 2.0, sessions 2 to 5 | as I.29 | 4 x 3 flying, **3 off-tracks** (I.32 lap 2, I.34 lap 1, I.35 lap 1) | best clean laps 1:50.28, 1:49.83, 1:50.70, 1:50.34; with I.29's 1:49.82 the **median is 1:50.28**, +0.38 against q1. **Rejected.** S6 closed: no driver option beats q1 on the light car. |

**State after I.18 (2026-12-13):** qualifying **optimum-q1 1:49.90** (median of 5 sessions; best lap 1:49.61; Soft, 16 L, plan scale 1.08); race best lap **1:49.74** (Soft, 20 L, 1.07); race pace **B_ff19 1:50.36 same-day** (Soft, 50 L, 1.06; Medium +0.57). Rejected: front wing 2, rear wing 11, plan scale 1.07 at 50 L, fuel-scheduled scale, front anti-roll bar 9 (I.14), pressures +10 kPa (I.15), rear anti-roll bar 6 (I.19), diff power 5 (I.20 to I.24, five sessions). Gearing and brake bias dropped or held offline. Open: balance levers (anti-roll bars, springs, differential) aimed at the 1940 m corner's understeer; tyre pressures (S4); a re-built speed plan for the light car instead of a scale.

### Section times: q1 against the race base (2026-12-13, offline)

15 complete flying laps of q1 (I.5, I.8, I.16 to I.18; 16 L, 1.08) against 10 of I.3 (50 L, 1.06), time per 250 m of logged lap distance (distance from the log's lap start, not the plan's s). Lap means 1:50.18 against 1:50.48 (laps with incidents of either kind left in).

- **Gains** (q1 faster): 2000 to 2750 m -0.32 s, 3000 m -0.11, 4250 m -0.15, 250 m -0.05.
- **Losses** (q1 slower): **1250 to 1750 m +0.23 s**, with the q1 spread at 1500 m ten times the base's (sd 0.24 against 0.03): the raised plan is overdriven in that stretch and loses time to corrections; 4000 m +0.05, 4750 m +0.06.
- **Lead for the light-car plan:** the global scale gains about 0.7 s where it works and gives back about 0.35 s in two stretches. A plan re-built for the light car (the plan's own corner speeds from the light car's measured grip, not one scale) is the next driver-side lever; it has to come from a live or session-measured estimate, not a fixed per-section constant (user rule, no blanket fixes).

## 4. User decisions (2026-12-10)

1. **Qualifying pass rule: agreed.** The best clean flying lap in each of 5 fresh qualifying sessions, judged by the median of the 5 bests; a pass when that median is at least 0.1 s under the previous qualifying base. Race-pace setups keep the user rule (10 clean laps, mean).
2. **The default setup is the starting race setup: yes.**
3. **Updated 2026-12-13 (user): qualifying uses Soft tyres and minimum fuel, without waiting on the 2004 rules check** (the check stays a note, not a gate). Earlier wording: Soft tyres and minimum fuel for qualifying: yes, if the 2004 FIA GT rules for the MC12 (GT1 bodywork, entered in GT) allowed them.** S0 checks the 2004 FIA GT sporting and technical regulations (tyre allocation and compounds per session, qualifying fuel, minimum weight and ballast) before any qualifying run; what the rules did not allow is not used.

## 4a. The questions as first asked

- The pass rule for **qualifying** targets: the user rule (10 clean laps, mean) does not fit a one- or two-lap qualifying run. Proposal: the best clean flying lap in each of N fresh qualifying sessions, judged by the median of the N bests (N = 5), and a pass when that median is at least 0.1 s under the previous qualifying base. To be agreed; until then race-pace rules apply.
- Whether the game's default setup is to be treated as the **race** setup (proposal: yes, as the starting point; S5 may change it with the race-pace rule).
- Whether **Soft** tyres and minimum fuel are allowed for qualifying (proposal: yes, labelled; the 2004 rules from S0 decide what is realistic).

## 5. Risks

- Setup gains can hide driver faults (a stiffer car masking a tracking error); S6 re-screens the driver on each setup for that reason.
- Over-fitting a setup to one session's conditions: every adoption needs the same-day base and the within-session A/B.
- The game's MC12 may not carry the 2004 restricted specification (plan H's V3): the real targets may be easier or harder than they look; recorded, not corrected.

## 6. Hand-over from plan H

Plan H's last state (final model, options, measured envelopes, D tables, M models) is the input. If plan H ends with milestones open, plan I starts only with the user's go-ahead, and the first item is S0.

## 7. Assessment after I.26 (2026-12-13)

Plan I's short levers are spent on B_ff19:

- **Setup (S2, S4, S5):** gearing (offline, 0.03 s), front wing 2, rear wing 11, front anti-roll bar 9, rear anti-roll bar 6, diff power 5 (five sessions), pressures +10 kPa, Medium compound: none beat the default; brake bias held (the driver brakes below the lock limit).
- **Fuel and scale (S3, S6):** light fuel lets the fixed plan run at 1.08 (1.085 and up fail); 50 L holds only 1.06; a fuel-scheduled scale lost.
- **Results (S7, S8):** qualifying q1 1:49.90 (median of 5; best 1:49.61), race best lap 1:49.74, race pace 1:50.36 (Soft, default). These are the plan I bases.
- **Why the setup levers do not show:** B_ff19 drives a fixed speed plan; a setup that changes grip or balance needs a plan built for it. Raising the whole plan works only to the edge set by the weakest stretches (1250 to 1750 m and the 1940 m corner).

**What remains is driver work, not setup work:** a speed plan built per setup from that setup's measured grip (the light car first), in a form the user's rules allow (estimated live or in the learning session, no fixed per-zone constants). Plan H's envelope plan (H.117 to H.122) is the nearest tool and was slower than B_ff19 on the 50 L car; on the light car it went off with B_ff19's pedal law (I.27), so it needs plan H's coherent braking (H.127, integral frozen in braking) under it. On the light car (I.28) coherent braking at 1.11 is 0.7 s behind q1, the same deficit as on 50 L, so the per-setup plan needs a new corner-speed model, not the envelope plan as it stands. That is the next plan's first card, and with it S5's levers are re-screened. **Plan I is complete as far as setups go: bases q1 1:49.90, race best lap 1:49.74, race pace 1:50.36; no setup lever adopted.**

**Closing check (2026-12-13):** two ways to a light-car plan inside plan I were checked and are out of its scope. (1) `gtr2-optimum-plan.py --files` on q1's logs: its C0 calibration takes only control-driver laps of 110 to 125 s from lap 2 on and finds none in q1's 3-lap sessions; widening it means a new calibration design. (2) A plan written from q1's logged speeds would be a speed map stored across sessions, which the user's event-scoped memory rule forbids (`no stored maps`). Both belong to the next plan (a per-setup corner-speed model, calibrated in the same GTR 2 run), which needs the user's go-ahead like plans H and I did.

**Grip-use check on q1 (2026-12-13, offline, 15 flying laps):** at every corner minimum (490, 1220, 1480, 2140, 2620, 3140, 3920, 4540 m of logged lap distance) the front axle's remaining grip falls to 0.00 to 0.08 while the rear keeps 0.13 to 0.39: **the light car is front-limited in every corner.** A raised plan needs front grip, so the front-grip levers are re-tested **with** a raised scale (I.3's consequence, which I.2 and I.14 did not follow: front wing 2 ran at 50 L and 1.06, the front anti-roll bar at 1.08). I.36 to I.37: front wing 2 at 16 L and 1.09.

**I.36 to I.37 (front wing 2, 16 L, scale 1.09):** I.36 three off-tracks on the first flying lap (stopped); I.37 three laps, none clean (1:51.29, 1:51.24, 1:50.68, track limits and impacts). **Rejected**: front wing 2's extra front load does not carry a higher plan. With the front anti-roll bar (I.14) and the front wing both tried, the setup's front-grip levers are spent; the front-limited corners need the driver's corner model (line and entry speed per corner), which is the next plan. **Plan I ends here** (I.1 to I.37).

**Correction (2026-12-13, plan J section 7):** the grip-use check above took the unloaded inner front wheel. With the loaded outer wheel only the 3140 m and 3915 m corners are at the front's limit; the others keep 0.38 to 0.64. "Front-limited in every corner" and "front-grip setup levers spent" are withdrawn.
