# `optimum`, implementation plan I: setups for qualifying and best-race-lap targets (2026-12-10)

**Status: started 2026-12-13 (user's go-ahead after plan H closed with M4 open); the current mission. S0 first; its review against the game files is part of S0.** Earlier status: planned, not started. Plan I begins only after plan H (`docs/optimum-implementation-plan-8.md`) is finished (its milestones reached or its cards closed). Until then **no car setup changes** (user, 2026-12-10, confirming the 2026-11-21 pause: driving first, setup later). Before plan I starts, it gets the same review as plan H's revisions (facts checked against the game files and logs of that day).

## 0. Why a second plan

Lap times depend on the car's setup, and setups differ by session:

| Session | Typical setup | Real target it is compared with (2004 Imola, our car #33 AF Corse MC12 GT1) | Can the default setup be the basis? |
|---|---|---|---|
| Practice | race-like, fuel for a run, used tyres | none published | **yes** |
| Race, average lap | race setup, race fuel at the start, pit stops | 1:52.675 (97 laps in 3:02:09.489, pit stops included) | **yes** (with the pit-stop caveat; plan H's V2 estimates the clean race pace) |
| Race, best lap | race setup, light fuel late in a stint, tyres in their window | RL1 **1:48.202** | **no**: race setup but light fuel and peak tyres, not the game's default fuel |
| Qualifying | qualifying setup: minimum fuel, fresh tyres, a setup for one or two laps | RL2 **1:46.975** (#33), RL3 **1:45.593** (overall pole, Ferrari 550) | **no** |

Plan H measures the driver on the **default setup** (`MC12_Pirelli.hdc` in the game folder: Medium compound, `FuelSetting=49`, about 50 litres, pressures 50/55, `RearBrakeSetting=58`, `BrakePressureSetting=20`, the default gears). That is the right basis for the practice and race-average comparisons, and the wrong one for RL1 to RL3: reaching them on the default setup cannot be assumed, and missing them on it does not show the driver is short.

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

## 4. User decisions (2026-12-10)

1. **Qualifying pass rule: agreed.** The best clean flying lap in each of 5 fresh qualifying sessions, judged by the median of the 5 bests; a pass when that median is at least 0.1 s under the previous qualifying base. Race-pace setups keep the user rule (10 clean laps, mean).
2. **The default setup is the starting race setup: yes.**
3. **Soft tyres and minimum fuel for qualifying: yes, if the 2004 FIA GT rules for the MC12 (GT1 bodywork, entered in GT) allowed them.** S0 checks the 2004 FIA GT sporting and technical regulations (tyre allocation and compounds per session, qualifying fuel, minimum weight and ballast) before any qualifying run; what the rules did not allow is not used.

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
