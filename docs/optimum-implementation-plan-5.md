# `optimum`, implementation plan E: requirements from the lap target (2026-12-09)

> **Superseded on 2026-12-09 by plan G** (`docs/optimum-implementation-plan-7.md`), which merges plans A to F and is the plan to execute. This file is kept as the record of how the plan developed; do not execute it.

Status: **plan, nothing built or run in the game.** The fifth implementation plan for the design in `docs/fourth-model-plan.md` (revision 1, the
user's, unchanged; the attachment of 2026-12-09 is byte-identical to it). It stands on its own; the four earlier plans are A
(`docs/optimum-implementation-plan.md`, the design's steps), B (`-2.md`, work packages), C (`-3.md`, the technical specification with equations and
test oracles) and D (`-4.md`, prove the wider path in the game with existing parts first). Plan E is built on **new offline probes run for it**
(section 1) and on one idea the others lack: **every gate is derived from the lap-time target through an error budget** (section 3), instead of being
chosen in advance. Equations and test oracles are plan C's and are not repeated.

## 1. Evidence dossier (probes of 2026-12-08 and 2026-12-09, offline, read only; nothing was driven)

### 1.1 Found for this plan

| # | Finding | How it was found | What it changes |
|---|---|---|---|
| E1 | **ABS is a separate driving aid the no-aids profile never sets.** The game's Options, Assists page has an "ANTI-LOCK BRAKES" spin box (`APP_SPINBOX_DRIVINGAID_ANTILOCKBRAKES`, page `OPTIONS_ASSISTS` of `UIData/gtr2ui.mnu`, beside "TRACTION CONTROL" and "STEERING HELP"). The profile holds `Antilock Brakes="2"`, unchanged since the game folder's first commit. `gtr2-lap-check.py` sets Steering Help, Brake Help, Stability Control, Traction Control, Auto Clutch and Invulnerability to 0 for every run, but **not `Antilock Brakes`**, and its `MODE_KEYS` do not record it | the menu file, the profile, the game folder's history, `gtr2-lap-check.py` lines 45 to 64 | Unknown whether Simulation difficulty (`Difficulty Type="2"`) overrides it. If it does not, every result since the no-aids rule of 2026-11-22 ran with ABS on, against the user's absolute requirement. It must be settled before any braking work and before any new baseline (step E0) |
| E2 | **The logs cannot settle E1.** In the last trial (6 flying laps), with the brake pedal over 0.5 above 20 m/s (10,626 rows at 100 Hz), front wheel slip had median 0.01, 99th percentile 0.12 to 0.13, maximum 0.50; the longest front lock lasted 0.04 s; the game's own brake input equalled our pedal (median difference 0.000, 5th to 95th percentile within 0.012) | `full_20261208_215055.csv`, wheel rotation against ground speed (radii from the `.tyr`: 0.325 m front, 0.355 m rear) | Our own `--dyn` eases the brake above 0.12 slip (Imola entry of `track_params.json`), which alone explains the cap. A decisive check needs the game's Assists page or an A/B session (E0) |
| E3 | **Wheelbase.** The wheel meshes put the axles 2.80 m apart (`limits.car_wheels`: plus and minus 1.40 m; also the real car's figure). The suspension file `MC12.sp` places the wheel bodies at -1.65 and +1.35 m, but five GT cars (C5R, Viper, 550, Murcielago, MC12) share exactly these numbers despite different real wheelbases, so they are a template, not the physics. `horizon/model.py` uses 2.70 m | the `.sp` files under `GameData/Teams`, `limits.car_wheels` | The car book takes 2.80 m from the meshes and checks it against the yaw response (inference; `AlignWheels=1` in the `.hdc` suggests the physics aligns to the meshes). The kinematic steering term L x kappa of `horizon`'s model is about 4 percent short |
| E4 | **Aero in reach of a white-box model.** From the last trial (14,343 rows of straight running, load transfer as a regression term): total load 11,985 + 2.740 v^2 N (the knowledge base's figure over many logs: 12,446 + 2.512 v^2), aero front share 0.41. A hand calculation from the `.hdc` (wing settings read as range values, front 4 and rear 20; coefficients taken as newtons per (m/s)^2; diffuser at 0.03 to 0.06 m rear ride height) gives about 2.6 to 2.7 newtons per (m/s)^2, which the two measurements (2.51 and 2.74) bracket, and a front share of about 0.44; reading the settings as indexes gives about 2.0 to 2.1, applying a 0.5 rho factor about 1.6 | `scratchpad` probe on the full log; the `.hdc` keys | A first sign that the white box can reproduce the load within about 10 percent; the conventions (setting values or indexes, density factor, ride height) are the first test of the car book. Not a finding until the car book reproduces it |
| E5 | **The front tyres are very cold.** Last trial, flying laps above 20 m/s, median: front left 59 C, front right 62 C, rear left 77 C, rear right 79 C, against the `.tyr` optimum of 90 C | full log `temp_k_*`, converted to Celsius | The front is about 30 C below optimum, the rear about 12 C. The car book's temperature factor matters most at the front, where the turn-in grip is decided |
| E6 | **Today's tracking error.** Distance from `horizon`'s planned path in the last trial, flying laps above 20 m/s: RMS 0.78 m, median 0.29 m, 95th percentile 1.57 m, maximum 4.10 m. Per 250 m the RMS runs from 0.08 m (1500 to 1750 m) to 1.79 m (500 to 750 m); over 1.0 m also at 250 to 500 m (1.13), 3500 to 3750 m (1.15); 0.98 m at 2500 to 2750 m | `shadow_20261208_215055.csv`, column `off` | Mixed steering (the section choice gave some sections to `designed`), so it is a fleet figure, not `horizon`'s alone. It is the baseline every tracking requirement is measured against (section 3) |
| E7 | **Width alone is worth little in the existing optimiser.** `racingline.optimise` with each half width capped at 6.0 m (a stand-in for the paved edge where the AIW counts run-off) and its follower limits (sideways slope 0.12 m per m, radius penalty under 15 m): margin 1.6 m 118.86 s, 1.2 m 118.42 s, 0.6 m 118.31 s, 0.0 m 118.35 s, -0.5 m 118.24 s, -1.0 m 118.19 s. Going from today's 1.2 m to the legal limit gains **0.22 s**. With the slope limit raised to 0.25: 117.92 s at 1.2 m, 117.58 s at -1.0 m; with no slope limit: 117.51 s and 117.31 s. Agility is worth about 0.9 s, width 0.2 to 0.3 s, both together **about 1.1 s** (118.42 to 117.31 s). The knowledge base records that with other planner numbers the same optimiser estimated 107.7 to 108.6 s while choosing radii of 18 to 38 m against the AI's 39 to 63 m (`knowledge/topics/driving-theory-and-model.md`, 2026-11-23) | `scratchpad` probe with the existing optimiser; the estimates are the optimiser's own simple model, not lap times | In this simple model neither width nor agility gives the design's 3 to 5 s; the first job of the new solver (E3) is to say whether a better model and search find more, before anything is built on the 3 to 5 s. What limits the optimiser is how fast the line may move sideways, the limit that was put in because the follower could not track faster moves (`docs/analog-driving.md`, 2026-11-16: unconstrained 121.2 s against 122.5 s constrained, old physics numbers). **The path gain and the tracking ability are one question**, which is why the tracker is on the critical path from the first week (section 4) |

### 1.2 Confirmed earlier (plans A to D) and used here

Legal overhang of the car's centre 1.015 m beyond a line (rear track-side tyre leaves last); today's optimiser bounds the centre, 1.2 to 1.6 m inside;
the AIW boundary lies 7 to 25 m beyond the paved road at 1000, 2500, 3100 and 4500 m; logged ground names (`ROAD;CONC`, `B1ROAD` to `B3ROAD`,
`BRICK;RMBL;RMBB` kerbs, `GRAS;LOGO;FLDGR` grass, `DRAIN`); the `.tyr` holds tabulated slip curves, `DryLatLong` front 1.872 and 1.909, rear 1.966
and 2.020, `AIGripMult` 0.97 front and 1.05 rear; `--plan-file` feeds a speed plan to `designed`'s pedals; `horizon` drives any path file with `s`,
`x`, `z`, `kappa`, `v`, `room_l`, `room_r`; the venv has numpy 2.5.4 and numba 0.68.1, no scipy or CasADi; a trial mean scatters about 0.25 s.

## 2. What the evidence says about the design

1. **Regime first.** If ABS has been on, the like-for-like base (1:57.4 to 1:57.6) and the braking findings (9.6 m/s^2 achieved, braking learned back
   to about 8 m/s^2) are ABS results. The first step settles it; if ABS goes off, the bases are re-measured before any `optimum` comparison.
2. **The gain is in agility more than width, and it may be smaller than the design's budget.** In the existing optimiser, freeing the line's
   sideways slope (the limit that stands for today's tracking) is worth about 0.9 s and the full legal width 0.2 to 0.3 s: about 1.1 s together,
   not 3 to 5 s. Either that simple model (constant grip with a downforce term, constant braking, coarse knots) hides the gain, or the AI's larger
   radii come from something the legal corridor does not allow. E3 decides it before the build goes on (its stop rule).
3. **Margin and tracking trade one for one.** With the margin rule m = k x sigma_e (k = 2.5, plan C), today's tracking spread of about 0.8 m
   would need a 2.0 m margin, more than the extra legal width (about 2.2 m beyond today's line). Every 0.1 m of tracking spread costs 0.25 m of
   corridor on each side.
4. **The front tyres decide turn-in and they are cold.** The temperature effect is a first-order term of the car book, not a refinement.

## 3. The error budget: deriving every gate from the lap target

A milestone time is reached by a combination of how much corridor is used, how close to the grip limit the plan runs and how well the plan is
executed. The trajectory solver (step E3) computes the lap time as a function of these, so the requirements on each module follow from the target
instead of being guessed.

**The table to compute** (offline, with the solver on the car book): predicted lap T(m, lambda, eta_b, sigma_lag) for
margin m in {0.3, 0.5, 0.8, 1.2, 1.6, 2.0} m, speed scale lambda in {0.85, 0.90, 0.95, 1.00}, braking execution eta_b in {0.75, 0.85, 0.95, 1.0}
(achieved over available deceleration) and the steering slew the trajectory may ask for (0.12 m per m today, up to the human limit of 2.22 full
lock per second through the rack model).

**Reading it.** For each milestone pick the cheapest point on the table (the one whose requirements are nearest to today's measured values) and
derive:

| Requirement | Formula | Today's value (section 1) |
|---|---|---|
| tracking spread per 20 m segment | sigma_e <= m / k, k = 2.5 | about 0.8 m RMS (fleet, mixed steering) |
| sideways agility the tracker must deliver | the trajectory's largest lateral slope and its rate of curvature change, with lateral error staying under sigma_e | 0.12 m per m allowed by the optimiser |
| model accuracy | the car book's grip error under 1 - lambda at the 95th percentile of segments (held-out logs) | unknown until step E1 |
| braking execution | achieved deceleration at least eta_b of available, peak pressure within 0.3 s | about 9.6 of 13 m/s^2 (0.74), 3 s to 80 percent pedal |
| loop and lag | the plan's preview covers the measured lag; loop period 99th percentile under the period the tracker was designed for | lag 0.27 to 0.35 s; loop 100 Hz target |

**The rule.** These derived numbers replace the design's starred gates (marked * there) once the table exists, and they are written into this file
**before** the step they gate is run. If no point of the table reaches a milestone with requirements within reach (for example sigma_e under 0.1 m),
the milestone is recorded as out of reach with this design, and the user is told before more work is spent on it.

## 4. Steps

Each step: purpose, work, output, acceptance (pre-registered), game time. "Commit" means one or more commits with the standing prefixes and a
changelog commit where the policy asks for it. Every step ends with its result written here and in `docs/session-handoff.md`, failures included.

### E0. Settle the regime (S; one UI read, at most two short sessions; a user decision)

- Add `Antilock Brakes` to `MODE_KEYS` of `gtr2-lap-check.py` so every result records it (recording only; changes no driving). Commit `fix:`.
- Read the Assists page with the driving profile in place: a navigator tour to `OPTIONS_ASSISTS` (no session, no driving; reference pictures
  without the player name), recording what the page shows for "ANTI-LOCK BRAKES" under Simulation difficulty.
- If the page shows it active or cannot tell: an A/B pair at the main straight's braking zone, `Antilock Brakes` 2 against 0, with `--dyn-brake-slip`
  raised only inside that zone so a lock is possible (an exploration session in the sense of `docs/third-model-plan.md`: needs the user's yes,
  stop at the first off-track). Decision rule (set now): ABS is active if, at pedal over 0.8, front slip stays under 0.2 with ABS 2 and exceeds 0.4
  for more than 0.2 s with ABS 0.
- **User decision:** if ABS is active, set `Antilock Brakes` to 0 in the driving profile (the user's no-aids rule) and re-measure the bases
  (`designed` and `horizon`, three sessions each) before any `optimum` comparison. Output: the regime recorded in `CAPABILITIES.md`,
  `knowledge/topics/no-aids-driving.md` and the session hand-off.

### E1. Car book (L, offline)

Plan C section 4.1, with three changes from the evidence: the wheelbase from the meshes (E3); the aero conventions tested first against the
logged loads (E4: both readings of the settings, with and without the density factor; the one within 3 percent is kept, or a scale is fitted and
reported); the temperature factor fitted at the front and rear separately (E5). Acceptance: the design's step 1 gates (rear R^2 at least 0.95,
front 0.90 on held-out sessions; loads within 3 percent; the logged 99.5th percentile of combined acceleration inside the envelope and the
envelope at most 15 percent above it; full-throttle acceleration within 5 percent). Fallback: the fitted model for the tyres (design section 9).

### E2. Surface map and corridor (M, offline)

Plan D's P1 (surface classes from the logged ground names, mesh names where the car has not been, "unknown" treated as not drivable) and plan C's
section 4.2 (centre limits, exact four-tyre check). Margin: a function of the per-segment tracking spread, starting at today's measured spread
from E6 (not a constant), so the corridor is honest about today's tracking from the first solve. Acceptance: recorded clean positions inside,
recorded off-tracks outside; the width report per 100 m.

### E3. Solver and the budget table (M, offline)

Plan C sections 4.3 and 4.4 (own banded QP with ADMM, numba; two-step stage A), with the path's sideways slope as an explicit, swept constraint.
Output: the table of section 3, the predicted lap at each point, section times per 250 m, minimum radius per 100 m.
Acceptance (set now): the table exists; for M1 to M3 the derived requirements are written into this file. **Stop rule:** if no point of the table
reaches 1:52.0 at lambda 1.0 with sigma_e of at least 0.2 m and eta_b of at most 0.95, the design's budget is wrong; stop and report (design
section 9, row 3).
**Review point for the user:** the budget table and the derived gates.

### E4. Tracker to the requirement (M, offline; starts in week one, beside E1 to E3)

The tracker is on the critical path (section 2), so it is built early against what exists: `horizon/plant.py` as the plant, today's recorded
path as the reference, then the E3 trajectory when it exists. Plan C sections 4.5 to 4.7 (feedforward at the lag-compensating preview, lookahead
feedback with sideslip, yaw damping; pedal law; stability envelope). Acceptance: the sigma_e and agility requirements of the chosen budget point,
offline at lambda 0.95 with grip minus 5 percent and 50 ms more delay; plain and compiled agree.
A second candidate is `horizon`'s controller tracking the E3 trajectory (design section 9); both are scored on the same offline course and the
better goes to the game. No preference is set in advance.

### E5. Shadow session (game, one session)

`--optimum-shadow` beside `designed`: the loop at 100 Hz (median, 99th percentile, maximum), the plan ready inside the out lap, the lag
re-measured, the feedforward against the steering the car needed. Acceptance: loop 99th percentile under 12 ms; plan ready; the lag inside the
range the tracker was designed for.

### E6. First drives and the ladder (game, 4 to 14 sessions)

0.85 first (steering and target speed, `designed`'s pedals), then the pedal law, then the ladder by plan C's section 8 rule. Acceptance per rung:
10 of 10 clean flying laps, sigma_e per segment within the requirement, lap within 0.5 s of the table's prediction for the rung. Milestones M1 and
M2 as in the design. A rung that misses its prediction is attributed (grip, plan, tracking, kerb) before the next rung.

### E7. Sequences and memory (game, three sequences)

`optimum/learn.py` (outcomes per 20 m: grip scale, tracking spread, response error, braking scale) and `gtr2-explore.py --seq-driver`. Acceptance:
the user's rule (all trials clean, mean of laps 2 to 6 at least 0.1 s under the same-queue base, M3), reported with the resolution of three
sequences (about 0.4 s against a fixed base).

### E8. Refinement and promotion (game)

Braking execution towards eta_b of the budget point, exit, tyre temperature (front first, E5); M4. Then paired queues against `designed` and
`horizon`, equal sessions per arm, every failure counted.

## 5. Pre-registration register

Every in-game test, with its pass rule and run count fixed before it runs. Rows marked "from E3" are filled from the budget table before the test.

| Test | Setting | Control | Runs | Pass rule | Stop |
|---|---|---|---|---|---|
| E0-UI | Assists page read | none | 1 | the page shows the ABS state under Simulation | n/a |
| E0-AB | ABS 2 against 0 in one braking zone | each other | 1 + 1 | the decision rule of E0 | first off-track |
| E0-base | `designed`, `horizon` after a regime change | none | 3 + 3 | recorded as the new base | first off-track |
| E5 | shadow | none | 1 | E5 acceptance | first off-track, 3 laps |
| E6-085 | `optimum` at 0.85 | the new base at the same scale | 1 to 2 | 10 of 10 clean; sigma_e from E3; lap within 0.5 s of prediction | first off-track |
| E6-ped | add the pedal law | E6-085 | 1 to 2 | clean; not slower by more than 0.5 s; eta_b from E3 | first off-track |
| E6-ladder | 0.90, 0.95, 1.0 per segment | the previous rung | 6 to 12 | each rung clean; within 0.5 s of prediction | first off-track |
| E7 | learning and trial sequences | same-queue base | 3 sequences | the user's rule | first off-track in a trial |

No test is rerun to get a better number; a failed test is recorded with its cause and the next step is decided from it.

## 6. How the agent carries it out

- **Order and parallel work.** Week one: E0 (needs the user for the decision and any exploration session), and offline E1, E2 and E4 in
  parallel threads of work; E3 when E1 and E2 exist. If the user wants separate sessions, E1, E2 and E4 touch separate files and can run apart;
  E3 and everything after need their results together.
- **Definition of done per step:** the step's tests pass in `--mode quick` (and `normal` before a game session), the result is written in this
  file and the hand-off, `FEATURES.md`, `CAPABILITIES.md` and `DEPENDENCIES.md` are in step, the commit and the changelog are made.
- **Review points (the only times the user is asked):** the ABS decision (E0), the budget table and derived gates (E3), the first drive's result
  (E6 at 0.85), before promotion (E8). Everything else proceeds on this plan's rules.
- **Sessions in the game:** through `scripts\gtr2-launch.ps1` via `gtr2-explore.py`; one GTR2 at a time; live files watched at least once a
  minute; the stop condition set before the batch; `git checkout -- UserData ReplayData` in the game folder afterwards.
- **Compute:** the tracker and the QP are compiled with numba from the start, with the plain version as the reference and a loud fallback; the
  solver runs in its own process.
- **Context:** large logs are read by scripts, never into the conversation; probes kept in the scratchpad are not committed unless they recur.

## 7. Risks

| Risk | Answer |
|---|---|
| ABS was on: every base moves | E0 first; re-measured bases before any comparison |
| The budget shows the milestones need tracking no tracker reaches | E3's stop rule; reported before the build continues |
| The white-box aero or tyre conventions are wrong | E1 tests both readings against the logs; fallback to the fitted model |
| Template values in car files mislead (E3) | every car-book number is checked against a logged quantity before use |
| Cold front tyres make the plan's grip wrong at turn-in | temperature factor fitted per axle; the out lap's own logic kept |
| The surface map has holes beyond where the car has been | "unknown" is not drivable; one exploration session if a hole blocks the plan |
| Lap-to-lap spread hides small gains | gates in seconds for milestones, the resolution stated for sequence results |

## 8. Differences from plans A to D

| Point | A | B | C | D | E |
|---|---|---|---|---|---|
| Where the gates come from | the design's starred values | the same | the same, with a power table | the same | **derived from the lap target through the budget table** |
| ABS | not noticed | suspected | in the audit | first | **shown to be unset by the no-aids profile; decision rule for an A/B** |
| What limits the path gain | width | width | width | width and tracking | **agility and tracking; in the existing optimiser width is worth 0.2 to 0.3 s, agility about 0.9 s, together about 1.1 s** |
| Tracker timing | step 4 | WP7 | spec | after phase P | **week one, beside the car book** |
| Wheelbase | not checked | not checked | not checked | not checked | **2.80 m (meshes); the `.sp` values are a template; model 2.70** |
| Tyre temperature | design's 69 to 76 C | same | same | same | **front 59 to 62 C, rear 77 to 79 C** |

Rules (from `CLAUDE.md` and memory): Simulation mode with no aids; human-like input models unchanged; track limits by geometry only; never the AI's
path as a path; no blanket constants or speed zones; no stored maps between events; outcome memory only; live logs and stop conditions; lap times
m:ss.s, temperatures Celsius; read `docs/editing-files.md` before editing; commit each completed change; never push without the user's new
request, never ask.
