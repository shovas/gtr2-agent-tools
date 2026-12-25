# `optimum`, implementation plan G: the merged plan (2026-12-09)

> **2026-12-09, after session 5.26:** the user made plan H (`docs/optimum-implementation-plan-8.md`) the mission. Plan G's open work
> (M3, M4, the tracking RMS gate, the ladder prediction check) continues there; its passed gates, models and rules stand. Plan G's
> ledger, formerly `docs/current-mission.md`, is `docs/optimum-plan-g-ledger.md`. The text below is unchanged.

Status: **plan, nothing of it started** (user, 2026-12-09: "Do not start the plan yet"). The seventh implementation plan for the design
`docs/fourth-model-plan.md` (revision 1, the user's, unchanged). It was made by reviewing the six earlier plans side by side, as the user asked:
keep what they agree on, settle where they differ, add what all of them missed, and combine parts so that one result feeds the next
(section 4). Where an idea comes from an earlier plan, it is credited (A to F, table in section 13); equations, oracles and module interfaces are
not repeated but referenced.

**The agent that carries this plan out reads section 14 first**: it turns the plan into cards with mechanical checks, stop rules and the
repository's known pitfalls.

| Plan | File | Its strongest contribution |
|---|---|---|
| A | `docs/optimum-implementation-plan.md` | module interfaces; the offline tracer bullet with a **control path through the same speed model**; pedals in two stages; the solve hidden in the out lap |
| B | `-2.md` | cheapest falsification first; reuse before writing; one new variable per session; the speed plan tested alone on `designed`'s line (`--plan-file`) |
| C | `-3.md` | the engineering specification (equations, QP, tracker, ladder rule, oracles); **surface map first**; the power table; the session runbook |
| D | `-4.md` | **prove the wider path in the game with existing parts** before the build; the hand-back on the same path; an outcome matrix that sets the build order |
| E | `-5.md` | evidence probes (ABS, wheelbase, aero, cold fronts, tracking 0.78 m); **every gate derived from the lap target** (error budget); width beyond today's planned line is worth little, agility more |
| F | `-6.md` | the regime first (traction control found on too); **a ledger and resume rules** so an interruption costs nothing |

## 1. What has happened since plan F

- Traction control (`Throttle Control`) and ABS (`Antilock Brakes`) are 0 in `gtr2-lap-check.py`, `gtr2-setup.py` and the profile, and both are
  recorded with every result (tools `fba359e`, game folder `adf43d6`). Not yet known: whether Simulation difficulty had overridden them, and how
  the car and the existing drivers behave without them. No session has been run since the change.
- **Settled by card 1b (2026-12-09):** Simulation difficulty locks both aids off (the Assists page shows them Off, greyed and locked, with the keys at 2). No result was aided; the old bases (`designed` 1:57.0 to 1:57.6, `horizon` 1:57.4 to 1:57.6) stand, and by phase 1 item 3 the confirm session and the six base sessions are not needed. S1's model data comes from the existing logs instead.
  the ground the six plans stood on, and it shapes the first phase here.
- The game's AI never goes beyond the lines (its centre stays at least 0.6 m inside, no sample off-track by our judge), **but it uses much more of the road inside them than our car does**: per 100 m its centre sweeps 0.6 to 6.6 m further sideways than our car's centre has been on paved ground in 40 recent sessions, in 32 of the lap's 100 m segments (insight I1, section 4.3; corrected the same day: the first reading, "its speed does not come from width", was wrong).

### 1.1 Audit result (card 1a, 2026-12-09, `gtr2-optimum-audit.py --deps`)

- Wing settings read as range values: front wing (3.0, 1.0, 2) setting 1 = 4, rear wing (11.0, 1.0, 12) setting 9 = 20 (the reading plan E's
  hand calculation used). Steering lock 15 degrees (5.0 + 0.5 x 20); rear brake share 0.49; brake pressure 1.0; ride height 0.065 m front,
  0.075 m rear; fuel 50 L; camber -2.8; pressure 170 kPa; anti-roll bars 130,000 and 20,000.
- Tyres (`Pirelli_GTSET2.tyr`, Soft): front radius 0.325 m, width 0.310 m; rear 0.355 m and 0.345 m (the wheel meshes give 0.306 and 0.380 m:
  the car book takes the tyre file's widths for forces and the meshes' for the judge, which the game's own judge geometry is unknown to; recorded
  as a difference). `LoadSens (-3.10e-6, 0.65, 13200)`, `LatPeak` and `LongPeak (0.075, 0.235, 12500)`, `Temperatures (90, 20)`,
  `AIGripMult` 0.97 and 1.05.
- Engine and gears: rev limit 7400 rpm, peak torque 655 Nm, overall ratios 9.06 to 3.26.
- Profile: every aid 0 (traction control `Throttle Control` and ABS `Antilock Brakes` too); `Speed Sensitive Steering` is 0.1 in the
  committed profile, and `gtr2-lap-check.py` sets it to 0 for each run; no auto-blip key exists in the profile.
- Dependencies: casadi 3.8.2, scipy 1.18.1 and osqp 1.1.3 are on the package index (whether a wheel exists for this Python's version was not
  tested; nothing downloaded). Stage A needs none of them.

## 2. What all six plans agree on (taken as settled)

The design's architecture and its decisions with their defaults (read the car files; use the legal overhang; the session-start trajectory is
geometry, not memory; outcome learning only; setup out of scope; CasADi optional). The package `scripts/gtr2_driving/optimum/` with the modules
of plan C section 2 and the interfaces of plan A section 4. Our own banded QP solved by ADMM in numpy and numba, with a dense solve as its oracle;
stage B only if stage A misses the game by a measured, attributable amount. The legal overhang of 1.015 m (rear track-side tyre leaves last; an
angle only adds room; every path checked by the exact four-tyre judge). Pedals in two stages. Hooks only in `gtr2-drive-lap.py`, through one
adapter; `designed` drives the out lap and every hand-back. The speed ladder from 0.85. The user's sequence rules. Milestones M1 to M4 as the design
sets them. `designed` stays the production base until promotion.

## 3. Where they differ, and the answer taken here

| Point | The plans | Taken here, and why |
|---|---|---|
| First evidence | A offline tracer; B the existing optimiser, then the tracer; D an in-game test with existing parts; E offline budget; F regime | **Regime, then a calibrated offline model, then D's in-game test.** The regime must come first (section 1). D's test is the cheapest answer to the design's main risk (tracking), but its outcome can only be read against a model that predicts today's laps |
| Go / stop on the path | A, B: 2.0 s predicted gain; B WP1, D: 1.5 s; design: predicted lap under 1:52.0; E: the existing optimiser finds about 1.1 s | **Two rules.** (1) Proceed to the in-game proof if the predicted gain over the control (same model) is at least 1.0 s at scale 0.85: the smallest gain one trial per arm resolves (plan C's power table), and the in-game test is cheap. (2) The build continues past the solver only if the full-scale prediction is under 1:52.0 (the design's rule). Rule 1 is about whether to test, rule 2 about whether the model is worth building |
| Where the gates come from | A to D: the design's starred values; E: derived from the lap target | **Both:** the design's values are the defaults; E's budget table may only tighten them, and it is computed before the gate it changes is used |
| Tracker | A to C: build new; D: `horizon` first, new only if needed; E, F: new from week one | **Both, as competitors.** The new tracker is built offline from week one (it is on the critical path if `horizon` fails), and `horizon` tracks in the in-game proof. Phase 3's outcome decides which one drives (section 6) |
| Corridor | A, B: boundary plus overhang, surface later; C, D, F: surface first | **Surface first** (the AIW boundary lies 7 to 25 m beyond the paved road where most time is lost), with a kerb class (section 5, gap G5) |
| Margin | A, B: 1.0 m; C: k sigma with k 2.5, minimum 0.3; D: 0.8 m; E: from today's 0.78 m spread | **C's rule as the floor, priced by risk (I3):** m = max(0.3, 2.5 sigma_e) per 20 m segment, sigma_e measured **in this event** for the driver that drives the path; 1.0 m on the first visit (the design, section 6.2), so nothing per place carries over between events (G12); widened further where the solver shows a metre of width is worth little |
| Session estimate | A 40 to 60; B 26 to 45; F 26 to 40 | about 30 to 50 (section 10): the regime adds 8, the in-game proof 4 to 8 |

## 4. What the plans missed, and what is gained by combining them

### 4.1 Gaps (none of the six plans covers these fully)

| # | Gap | Answer in this plan |
|---|---|---|
| G1 | **The speed model was never required to predict today's lap.** Every go / stop rule compares predictions, but none first checks that the model predicts a driven lap. (The existing optimiser estimates 1:58.4 for today's line settings against 1:57.0 to 1:57.6 driven: close, but by coincidence of its simple grip numbers, which at the AI's lateral level estimate 1:47.7 to 1:48.6) | **Calibration gate C0** (phase 2): the model must predict the control path's driven lap, post-regime, within 0.5 s, and its section times within 0.2 s per 250 m on the slow sections, before any predicted gain is believed |
| G2 | The aids change the car: existing logs are mixed evidence | Braking and traction limits in the car book come only from post-regime logs; steady cornering, aero and straight-line acceleration below the aids' slip may use the older logs (plan F) |
| G3 | `designed` and `horizon` were tuned with the aids possibly on; their own slip governors (`--dyn`) are now the only ABS and traction control | The base sessions report slip tails and lock and spin events; retuning them is their own work, recorded apart from `optimum`; `optimum`'s pedal law includes its own governors from the start (plan C 4.6) |
| G4 | The game's own lap invalidation for cutting is unknown (design, open) | Read in the first in-game proof session: the game's result file and lap list against our judge, for laps with the overhang used |
| G5 | Kerbs: plan C counts them drivable, but the Imola chicane kerb was hit hard on every line that rode it; the user accepts kerb strikes but not walls or cars | A kerb class in the surface map, with a cost in the path update (a weight, not a ban) set from the logged vertical shock and speed loss per kerb (impacts with no speed loss are geometry seams, memory rule); kerb contacts counted separately, as now |
| G6 | Steering-lock mismatch: `.hdc` `SteerLockRange=(5.0, 0.5, 37)` with setting 20 reads as 15 degrees, while `follower.G_TABLE` measures 0.17 rad (9.7 degrees) per full command at low speed | The car book reports both, and the feedforward uses the **measured** command-to-wheel table until the difference is explained (compliance, ratio or the range reading) |
| G7 | Cold tyres: fronts at 59 to 62 C against 90 C; the out lap and first flying lap run colder still (one flying lap per session; tyres peak at laps 2 to 3) | The car book's temperature factor per axle feeds the speed scale per lap (lap 1 of a session plans with the measured temperatures, not the optimum); lap-time gates use laps 2 to 6 as the user's rule does |
| G8 | The production driver can profit before `optimum` drives: D's shared corridor line makes `designed --line-opt` run a wider, legal line | Recorded as a **dividend** candidate (section 4.2, S3), screened like any `designed` change, never mixed into `optimum`'s gates |
| G9 | Computing load: the worker solving during the out lap competes with the game (one machine, focus-sensitive) | The worker runs at below-normal priority; the shadow session measures the game's frame time and our loop period with and without a solve |
| G10 | Fuel: mass falls by about 30 kg over a 10-lap session (50 L lasts about 12 laps, 0.74 kg per litre) | The car book takes mass per lap from the fuel used (logged); the plan is re-solved between laps anyway |
| G11 | No single source of truth for gates: each plan restates them, some differently | One gate table (section 7) and one register and ledger (section 8); other files point to it |
| G12 | **Per-place data from earlier events could become a stored map** (user rule of 2026-12-06: no long-term maps; memory lives inside one learning-and-trial event). Plans C and D build the margin from measured tracking and the surface map from logged ground names over many sessions | Split by kind. **Runtime, per place:** the margin and the grip and response scales start from defaults each event and learn only inside it; the surface map at runtime comes from the game's own track files (mesh materials), plus this event's own logged ground names. **Development, not per place:** logs from earlier events may calibrate car-level physics (the car book) and validate the corridor offline, as the design does (section 6.1). The design's section 6.2 also names logged ground names as a surface source; **the user decided on 2026-12-09: earlier events' names are for offline validation only**, never an input to the runtime map |

### 4.2 Synergies: one result feeding the next

| # | Combination | What it gives that no plan alone had |
|---|---|---|
| S1 | **Base sessions as model data.** The six post-regime base sessions (F) are recorded with full logs and serve as the car book's held-out set (A, C) and as the calibration data for C0 (G1) | the regime check, the new bases, the model validation and the calibration cost the same 6 sessions |
| S2 | **Calibration ladder.** Model predicts the driven control lap (G1) → the model's speed on `designed`'s own line in the game (B's WP3) → the new path with `horizon` (D) → `optimum`'s own tracker (A, C). One new variable per step (B); each step's prediction error is attributed with E's budget terms | a failure always points at one thing: the model, the speed plan, the path or the tracker |
| S3 | **One corridor, two users.** The corridor drives both `optimum`'s solver and `designed`'s `--line-opt` hand-back line (D5) | hand-backs stay on the same path, and `designed` gets a candidate improvement (G8) |
| S4 | **Measured tracking closes the budget loop.** The in-game proof measures sigma_e per segment for the driver on the new path; it sets the margin (C), which re-solves the path, which updates the predicted lap in E's table | the margin and the lap target meet in numbers, not guesses; it also tells whether the new tracker is needed. The per-segment values inform design decisions only; in a later event the margin is learned again (G12) |
| S5 | **The existing optimiser as the solver's regression oracle.** Given the old simple physics and the same corridor, stage A must reproduce `racingline.optimise`'s result within 0.3 s; then the car book is switched in, and the difference is the car book's contribution | separates "a better solver" from "a better car model" in the predicted gain (E found 1.1 s with the old model) |
| S6 | **Register and ledger in one table.** E's pre-registration register and F's ledger merged: each test row holds its pass rule (written before), its state and its result | resuming after an interruption, and checking that no gate was moved after the fact, are the same read |

### 4.3 Insights added after the review (2026-12-09)

| # | Insight | Evidence | What it changes |
|---|---|---|---|
| I1 | **The AI's edge is the width inside the lines that our car does not realise, not the room beyond them.** Over two AI laps its centre stays at least 0.6 m inside the lines (mostly 1 to 3 m; no sample off-track by our judge), yet it sweeps 0.6 to 6.6 m further sideways than our car's centre has been on paved ground (largest at 4600 m 6.6 m, 2600 m 4.5, 3200 m 4.4, 4100 m 4.3, 1200 and 4000 m 3.7). The existing optimiser already plans inside that space (file line 2:04.5 against its line 1:58.4 by its own estimate); the car does not drive it (pursuit realised about 42 percent of a planned offset) | offline checks of `ai_imola_mc12.csv`: `limits.wheels_beyond` against the judge; lateral offset per 100 m against our centre's range with all four wheels on paved or kerb in the last 40 full logs (recorded in `knowledge/topics/driving-theory-and-model.md`) | The design's "full-width path" is right in spirit but the width that matters is **inside the lines**: the target is a line that uses it and a tracker that realises it. The legal overhang becomes a **safety buffer, not a target**: the corridor keeps it, the solver's cost does not reward using it. A new base metric, the **realised sweep** per 100 m (our centre's lateral range on paved ground) against the plan's, is measured from phase 1 on |
| I2 | **Agility is limited by the steering lag, not by the hands.** At 40 m/s the human steering speed (2.22 full lock per second) with the measured gain (0.14 rad per unit) changes the path curvature by about 0.0028 per m^2: a 60 m radius is reached in about 6 m. The 0.3 s lag is 12 m of travel at that speed | arithmetic on `follower.G_TABLE`, the wheel rate and the fitted lag | The optimiser's fixed sideways-slope limit (0.12) is replaced by a **curvature-rate limit derived from the input rates** (a physical bound, not a constant), and the lag is the tracker's job: the feedforward tracker is what unlocks the agility (plan E: about 0.9 s), so thread T is on the critical path |
| I3 | **Price the margin by risk.** The expected time of a segment is T(m) + P_off(m, sigma_e) x C_off; with width beyond today's planned line worth about 0.1 s per metre (plan E; the width inside the lines that the plan already uses is what I1 is about) and an off-track costing a session (the user's zero-off-track rule), the best margin is wide almost everywhere | plan E's width sensitivity; the reliability rule | The margin rule's floor stays C's; the solver widens it where dT/dm is small and narrows only where a metre is worth a lot (chicanes). dT/dm per segment comes from the QP's multipliers for free |
| I4 | **The solver says where effort pays.** dT/d(grip) per segment from the same multipliers | the QP formulation (plan C 4.3) | The speed ladder and the learning session spend their exploration where the sensitivity is largest, not evenly (plan C's ladder rule gets a priority order, its steps unchanged) |
| I5 | **A cheap check of where the AI's edge lies.** Solve with only the width the AI uses (aggregate per 100 m, never its path) and its measured lateral level (90th percentile 16 to 18 m/s^2) | the AI aggregates already recorded | If the prediction is about 1:48, the model is sound and the AI's edge is grip or simplified physics (its tyre file gives the rear 5 percent more grip); if much slower, the edge is the line's shape. A diagnostic in phase 2, not a gate |
| I6 | **With the aids off, braking is ours, and may be the quickest real gain.** Today the brake takes about 3 s to 80 percent pedal against about 0.2 s for a fast foot; the design budgets 1 to 2 s to braking | design section 3.5; the pedal model's rate | The braking part of the pedal law (fast build to the planned deceleration, release on a locking front from wheel rotation, trail release) is built first in thread T and can be screened on `designed`'s own line straight after phase 1 (one variable: the braking law), before any new path. If it wins, it is offered as a `designed` improvement as well |
| I7 | **Cold fronts may be a driving fix.** Fronts run about 30 C under their 90 C optimum | plan E's temperatures | Phase 5 tries driving levers before any setup: brake load, trail braking and an out-lap warm-up (weaving and hard braking zones, allowed in practice) |

### 4.4 Three more additions (2026-12-09)

| # | Addition | Why | Where it acts |
|---|---|---|---|
| A1 | **Input-realism audit before the braking work.** Check the pedal and steering rate limits of the human-like input models against human figures (a fast foot reaches full brake in about 0.2 s; steering 2.22 full lock per second on the wheel device) and record the result | I6's braking gain and I2's agility limit both rest on these rates; the audit is an open to-do in the agent's memory. Too slow a model hides the gain; too fast a one makes it unrealistic and against the rule of human-like inputs | phase 2, thread T, before the braking law is screened; the input models themselves stay unchanged unless the audit shows them wrong, and any change is the user's decision |
| A2 | **A note for the design's owner.** The design's section 3.2 credits the path gain to the room beyond the lines; I1 shows the AI stays inside them and that the gap is width inside the lines our car does not realise | the design is the user's and is not edited here; until it is revised, this plan's I1 takes precedence where the two disagree | a suggestion only: a revision 2 of `docs/fourth-model-plan.md`, or a note at its top, by the user |
| A3 | **Redirect rule.** If phase 3's in-game proof shows a slow-corner gain under 1.0 s in sum (or the path is not held even after the S4 margins), the effort goes to braking (I6) and to `designed`'s own use of the width inside the lines (G8), and the remaining `optimum` build (phase 4) waits for a review | the cheap proof answers whether the line pays; building the full model on a small proven gain would spend weeks where a known lever (braking, 1 to 2 s by the design's budget) is waiting | phase 3 exit; listed in the gate table |

## 5. Open questions and how each closes

| Question | Closed by |
|---|---|
| Did Simulation difficulty override the two aids before 2026-12-09? | phase 1: the Assists page read, and the first post-change session against the last pre-change one (slip signatures, plan F step F0) |
| Is the new regime slower, and by how much, for `designed` and `horizon`? | phase 1 bases |
| Which aero convention does the `.hdc` use? | phase 2 car book against S1 data |
| What is the real wheelbase (2.80 m meshes, 3.00 m template, 2.70 m fitted)? | car book against the yaw response in S1 data |
| How does a steering command map to wheel angle (G6)? | car book against `G_TABLE` |
| Does the game invalidate laps that use the overhang (G4)? | phase 3, first session |
| Auto-blip and shift settings | the audit script (plans A, B) |
| Loop jitter at 100 Hz and the worker's load on the game (G9) | the shadow session |
| Is the AI's edge the line's shape or its grip and physics (I5)? | phase 2, the AI-width solve |
| Are the input models' pedal and steering rates human (A1)? | phase 2, the input-realism audit |
| May ground names logged in earlier events feed the runtime surface map, or only offline validation (G12)? | **decided by the user, 2026-12-09: offline validation only** |

## 6. Phases

### Phase 1. Regime and bases (game: 7 to 8 sessions; the user's go needed to start)

1. **Audit script** `scripts/gtr2-optimum-audit.py --mode quick` (plans A, B, C): car keys and `*Range` readings, the profile's aid and shift keys
   (now including `Throttle Control` and `Antilock Brakes`), the dependency probe (nothing installed).
2. **Assists page read** (plan F, F0 item 2): no session, no driving.
3. **Confirm session** (one `designed` session): slip signatures of the aids' absence (rear slip at full throttle in 2nd gear past 0.15 where the
   governor allows; front slip past 0.2 under hard braking). If neither appears and the page showed them greyed out, the aids were never acting:
   the old bases stand and phase 1 ends here.
4. **Bases** (S1): `designed` and `horizon`, three sessions each, 10 flying laps, same queue, full logs kept for the model. Report: lap (laps 2 to
   6), off-tracks, slip tails, lock and spin events, tracking spread per 20 m, and the realised sweep per 100 m (I1).
**Exit:** the regime recorded in `CAPABILITIES.md`, `knowledge/topics/no-aids-driving.md` and the hand-off; the new base numbers.

### Phase 2. Offline truth (no game; three threads that run in parallel)

- **Thread M (model):** `carbook.py` (plan C 4.1) with E's checks (aero convention, wheelbase, temperature per axle) and G2, G6, G10. Gate: the
  design's step 1 values (section 7), on S1 held-out data.
- **Thread C (corridor):** `surface.py` and `corridor.py` (plan C 4.2, plan D P1) with the kerb class (G5); the width report per 100 m. Gate:
  logged clean positions inside, logged off-tracks outside.
- **Thread T (tracker):** `tracker.py`, `longitudinal.py`, `envelope.py` (plan C 4.5 to 4.7) on `horizon/plant.py` and today's recorded path,
  then on stage A's output. Gate later (phase 4).
- **Then the solver:** `qp.py` and `trajectory.py` stage A (plan C 4.3, 4.4) with the curvature-rate limit from the input rates (I2) and no
  reward for using the overhang (I1); S5 regression first; then the calibration gate **C0** (G1); then the prediction for the new path, section
  times, E's budget table, dT/dm and dT/d(grip) per segment (I3, I4) and the AI-width diagnostic (I5).
- **Braking law first in thread T (I6):** after the input-realism audit (A1), and once phase 1 has the new bases, the braking part of `longitudinal.py` may be screened on `designed`'s
  own line (one session, one variable), before any new path.
**Exit (review point for the user):** C0 passed; predicted gain at 0.85 and at full scale; where it comes from (width, agility, speed plan); the
budget's requirements. Rules 1 and 2 of section 3 decide: rule 1 fails → stop before the game; rule 2 fails → run phase 3 anyway only if rule 1
passed (the in-game proof is cheap and its result may show the model is too cautious), then stop and re-diagnose.

### Phase 3. Prove in the game with existing parts (4 to 8 sessions; plan D's phase P, after the calibration)

Files: the stage A path in `horizon`'s format with `room_l` and `room_r` (`optimum_path.npz`), the speed as a `--plan-file`, the corridor for
`designed`'s hand-back line (`--line-corridor`, a small new option, with `--line-opt-margin` accepting 0); all written per event to
`gtr2_ui/runs/` (git-ignored, geometry, rebuilt each time).

| Session | Setting | Pass (set now) |
|---|---|---|
| 3.1 | `designed`, its own line, the model's speed at 0.85 (B's WP3; S2 step 2) | clean; lap within 1.0 s of the prediction |
| 3.2 | `horizon` on the new path, `designed` pedals with the plan at 0.85, hand-back on the same line (S3) | clean; realised-offset slope at least 0.8 in the slow corners; sigma_e per segment recorded (S4); the game's lap validity read (G4) |
| 3.3 | as 3.2 at 0.90 | clean; slow-corner sections at least 0.5 s faster in sum than 3.1 |
| 3.4 | repeat of the better of 3.2 and 3.3, and of 3.1, in ABBA order | the slow-corner gain repeats with the same sign |

Outcome matrix (plan D): held and faster → build the car book's last parts and the solver first, `horizon` may stay the tracker; held, not
faster → the speed plan or pedals limit: the pedal law first; not held → tracking limits: the new tracker first, shown in shadow before it
drives; grass at a corridor edge → fix the surface map, repeat that session only.
**Exit (review point):** the outcome, sigma_e per segment, the re-solved path with S4's margins and its new prediction. The redirect rule
(A3) applies here: a slow-corner gain under 1.0 s in sum, or a path not held, sends the effort to braking and to `designed`'s own width use
before phase 4 is built.

### Phase 4. Build out and drive (offline, then 5 to 15 sessions)

Order set by phase 3's outcome. Adapter and worker (plan C 4.9); a shadow session (loop jitter, frame time with and without a solve, lag
re-measured, feedforward explained: G9); first drives at 0.85, steering with `designed`'s pedals, then the pedal law (plan A 6a, 6b); the tracker
competition against `horizon` on the same trajectory if `horizon` held the path in phase 3 (paired, equal sessions); the speed ladder by plan C's
section 8 rule. M1 and M2 are checked here.

### Phase 5. Race (game: about 12 to 22 sessions)

`learn.py` (plan C 4.8), `gtr2-explore.py --seq-driver`, three learning and trial sequences under the user's rules (M3); braking, exit and tyre
temperature (M4); paired promotion against `designed` and `horizon` with `gtr2-paired.py`. The dividend (G8, S3): `designed` on the corridor line
screened as its own candidate when phase 3 has shown the line holds.

## 7. One gate table

Numbers marked * are the design's proposals; E's budget table may tighten them before the gate is used, never loosen them.

| Gate | Where | Pass | Source |
|---|---|---|---|
| Regime | phase 1 | the aids' state known and recorded; new bases measured | F, G |
| Car book | phase 2 | axle force against slip and load R^2 rear at least 0.95*, front 0.90* on held-out data; load within 3 percent*; envelope covers the logged 99.5th percentile and exceeds it by at most 15 percent*; full-throttle acceleration within 5 percent* | design step 1 |
| Corridor | phase 2 | clean positions inside, off-tracks outside, width report written; if no wider than today's, re-budget | design step 2 |
| S5 regression | phase 2 | stage A with the old physics within 0.3 s of `racingline.optimise` | G |
| C0 calibration | phase 2 | the control path's driven lap (post-regime) predicted within 0.5 s; slow sections within 0.2 s per 250 m | G |
| Rule 1 | phase 2 | predicted gain over the control at 0.85, same model, at least 1.0 s | G (from A, B, D, C's power table) |
| Rule 2 | phase 2 | predicted full-scale lap under 1:52.0 | design step 3 |
| Braking screen | phase 2, optional | `designed` with the braking law on its own line: 10 of 10 clean; achieved approach deceleration up in the main zones; mean of laps 2 to 6 not slower than the new base by over 0.25 s (one session resolves about 1 s: a smaller gain needs the sessions of plan C's power table before it is offered to `designed`) | G (I6) |
| Proof | phase 3 | the session table of phase 3 | D |
| Redirect | phase 3 exit | slow-corner gain at least 1.0 s in sum and the path held, else braking and `designed`'s width use first (A3) | G |
| Tracker offline | phase 4 | at 0.95 with grip minus 5 percent and 50 ms more delay: lateral RMS at most 0.3 m*, maximum 0.8 m*; feedforward at least 70 percent*; deceleration at least 90 percent* of plan | design step 4 |
| Shadow | phase 4 | loop 99th percentile under 12 ms; plan ready in the out lap; the game's frame time not worse by over 10 percent during a solve | design step 5, G9 |
| First drive | phase 4 | 10 of 10 clean; lateral RMS at most 0.4 m*; offset slope at least 0.9*; M1 under 1:55.0 | design step 6 |
| Pedal law | phase 4 | 10 of 10 clean; deceleration at least 90 percent of plan; brake time to peak under 0.3 s; not slower than steering-only by over 0.5 s | A |
| Ladder | phase 4 | each rung clean; lap within 0.5 s* of prediction; M2 under 1:52.6 | design step 7, C |
| Sequences | phase 5 | the user's rule; M3 under 1:50.8; resolution stated (about 0.4 s against a fixed base) | design step 8, C |
| Promotion | phase 5 | as reliable as both bases and faster, paired, every failure counted | design step 10 |

Reliability statements use pooled laps with their bound (10 of 10 clean bounds the per-lap off-track rate under about 0.26 at 95 percent; plan C
section 9).

## 8. Register and ledger (S6)

Every in-game test gets a row here **before** it runs (pass rule, runs, stop condition); its state and result are filled in after. No test is rerun
for a better number. Resuming after any interruption starts by reading this table and `docs/session-handoff.md`.

| Test | Pass (written before) | Runs | Stop | State | Result |
|---|---|---|---|---|---|
| 1.2 Assists page | the state of both aids read | 1 | n/a | passed | keys at 2: TRACTION CONTROL and ANTI-LOCK BRAKES shown Off, greyed and locked under Simulation; aids never acting |
| 1.3 Confirm | slip signatures, phase 1 item 3 | 1 | first off-track | not needed | 1.2 settled it |
| 1.4 Bases | recorded | 3 + 3 | first off-track | not needed | old bases stand |
| 2 braking screen | gate table | 1 (more only for a gain under 1 s) | first off-track | not started | |
| 3.1 to 3.4 | phase 3 table | 4 to 8 | first off-track | not started | |
| 4 shadow | gate table | 1 | first off-track, 3 laps | not started | |
| 4 drives and ladder | gate table | 4 to 14 | first off-track | not started | |
| 5 sequences | the user's rule | 3 | first off-track in a trial | not started | |
| 5 promotion | gate table | equal per arm | n/a | not started | |

Offline steps are tracked the same way in the hand-off (state, commit, result).

## 9. Running it safely and resumably

- **Each session** (plan C runbook, plan F resume rules): both repositories clean; `Tools\DocumentsGTR2.ps1` drift check; the register row
  written; launch through `gtr2-explore.py` (the launcher inside); live files watched at least once a minute; stop at the first off-track;
  afterwards `git checkout -- UserData ReplayData` in the game folder and the result written, pass or fail.
- **After a crash or power cut:** the session is void (a sequence is voided, user rule); `gtr2-crash-report.py --latest --short` if a dump
  exists; the drift check; the session repeated, not resumed.
- **Every offline step ends in a commit**; no result lives only in the scratchpad or the conversation. Derived files carry the hash of their
  inputs, are written to a temporary file and renamed, and are rebuilt when anything is in doubt.
- **Rules:** Simulation mode with every aid off; human-like input models unchanged; track limits by geometry only; the AI's path never used; no
  blanket constants or speed zones; no stored maps between events, outcome memory only; lap times m:ss.s, temperatures Celsius; read
  `docs/editing-files.md` before editing (`gtr2-drive-lap.py` is CRLF); commit each completed change with its changelog; keep `FEATURES.md`,
  `CAPABILITIES.md` and `DEPENDENCIES.md` in step; never push without the user's new request, and never ask.

## 10. Effort

| Phase | Offline | Game sessions | Review point |
|---|---|---|---|
| 1 | a day (audit, recording) | 7 to 8 | the regime and the new bases |
| 2 | three to five weeks (threads in parallel) | 0 to 1 (the braking screen) | C0, rules 1 and 2, the budget |
| 3 | days (exporter, `--line-corridor`) | 4 to 8 | the outcome and the build order |
| 4 | one to three weeks | 5 to 15 | the first own-tracker laps |
| 5 | open | 12 to 22 | before promotion |

About **30 to 50 sessions** if nothing fails. The program can stop at three points before most of the effort is spent: after phase 1 (if the new
bases change the picture), at rule 1 and at phase 3.

## 11. Risks

| Risk | Answer |
|---|---|
| The aids were acting: every base moves and the drivers need retuning | phase 1 first; retuning is the drivers' own work (G3) |
| The model is not calibrated, so predicted gains mislead | C0 before any rule (G1) |
| The path gain is small (E: about 1.1 s from width beyond today's plan with the old model; the AI stays inside the lines but uses width our car does not realise, I1) | rule 1 tests it cheaply; S5 separates the solver's gain from the car book's; I5 shows whether the AI's edge is shape or grip; braking (I6) does not depend on the path |
| Tracking cannot hold the agile line | phase 3 shows it with `horizon`; the new tracker is built in parallel (thread T) |
| Kerbs unsettle the car | the kerb class and its learned cost (G5); kerb strikes counted, walls and cars fail |
| The game invalidates overhang laps | read in session 3.2 (G4); the corridor then drops the overhang |
| An optimiser exploits model errors | the ladder, attribution of every miss, the calibration ladder (S2) |
| Small gains hidden by lap scatter | gates in seconds; resolution stated (plan C) |
| Work lost to an interruption | section 9 |

## 12. First commits (when the user says to start)

1. `improve:` audit script with its README line; `docs:` its result.
2. `docs:` phase 1 register rows, then the sessions and their results as they run.
3. `improve:` `optimum/surface.py`, `corridor.py` with tests (thread C); `improve:` `carbook.py` readers (thread M); `improve:` `tracker.py` on
   `horizon/plant.py` (thread T): each its own commit, in any order.
4. `improve:` `qp.py`, `trajectory.py` stage A, `gtr2-optimum-plan.py` with the S5 regression and the C0 calibration.
5. `docs:` phase 2 result and the decision by rules 1 and 2.

## 13. Where each idea came from

| Idea | From |
|---|---|
| Module interfaces, adapter hooks, out-lap solve, pedals in two stages, audit and dependency probe, constants marked as starting points | A |
| Cheapest falsification first, reuse before writing, one variable per session, speed plan alone on `designed`'s line, decision points | B |
| Equations and oracles, surface map first, centre limit formula, margin rule, ladder rule, power table and reliability bound, runbook, failure-mode table | C |
| In-game proof with existing parts, hand-back on the same path, the outcome matrix, `--line-corridor` | D |
| Evidence dossier, error budget and derived gates, tracker on the critical path, width versus agility | E |
| Traction control finding, the regime first, ledger and resume rules, parallel threads | F |
| Input-realism audit before braking, the note on the design's section 3.2, the redirect rule (A1 to A3) | G, after the review |
| The AI's edge is realised width inside the lines (realised-sweep metric); curvature-rate limit from the input rates; risk-priced margins; sensitivity from the QP multipliers; the AI-width diagnostic; braking first; cold fronts by driving (I1 to I7) | G, after the review |
| Event-scoped runtime data against development calibration (G12); the braking screen's gate | G, final review |
| Calibration gate C0, rules 1 and 2 reconciled, kerb cost, steering-lock check, fuel mass, worker priority, lap validity check, base sessions as model data, calibration ladder, S4 loop, S5 regression, one gate table | G (this plan) |

## 14. Execution guide for the executing agent (written 2026-12-09 for a lower-effort model)

The plan was written at a high reasoning effort and will be carried out at a low one. This section turns judgement into rules, so that
success does not depend on re-deriving what the plan already decided. **Read this section first, then only the parts of the plan the current
card names.**

### 14.1 How to work

1. **One card at a time** (section 14.5). A card names what to read, what to build or run, the check that says it is done, and the commit.
   Finish it, commit it, write its ledger line (section 8 for game tests, `docs/session-handoff.md` for offline cards), then take the next card.
   Never start a second card with the first one uncommitted.
2. **Gates are mechanical.** Compare the measured number with the gate table (section 7) and write pass or fail. Never change a threshold,
   never rerun for a better number, never explain a failure away. A failed gate: record the numbers and the cause if it is known, **stop and
   tell the user**.
3. **Tests before code.** For every new module, write the oracle tests from plan C section 6 first (expected values are given there), see
   them fail, then write the code until they pass. A module is not done while an oracle fails.
4. **Two tries, then stop.** If a card's check still fails after two honest attempts, do not try a third idea: record what was tried and what
   failed, mark the card "blocked" and tell the user (it may need a higher-effort session; cards marked **H** in 14.5 are the likely ones).
5. **No improvising design.** If something is not specified here or in plan C, choose the simplest option that passes the oracle and write
   the choice in the card's ledger line. Never add a per-place constant, a speed zone, a stored map or an assist (section 9, rules).
6. **Verified means read back.** A result is only "done" or "passed" when a tool's own output after the change shows it (test output, the
   session's lap list, `git log`). Quote the numbers.
7. **Keep context small.** Never read a log file into the conversation; write a short script that prints the numbers needed. Read
   `gtr2-drive-lap.py` (about 2100 lines) only around the lines a grep finds, never whole.

### 14.2 Stop and ask the user (do not decide alone)

- before **any** game session (the user said on 2026-12-09 not to start the plan yet; `gtr2-explore.py --run` also needs the user's agreement
  by its own help text);
- a gate fails, or a card is blocked after two tries;
- a change to the human-like input models, the driving profile, the setup, or any shared code path of `designed` or `horizon` beyond an
  off-by-default option;
- a new dependency;
- anything that would use the AI's path, data from earlier events at runtime (G12), or an aid;
- the findings contradict this plan (write the contradiction down first).

### 14.3 Known pitfalls in this repository (each has cost time before)

| Pitfall | Do this |
|---|---|
| CRLF files (`gtr2-drive-lap.py`, others) and game files with a NUL header | read `docs/editing-files.md`; use the Edit tool with single-line `old_string`, or a byte-wise script; then `git diff --stat` (only your lines) and a syntax check |
| Python started without `-I` | always `scripts\.venv\Scripts\python.exe -I ...` |
| `scripts/pre-push-check.py` run by hand hangs (it reads stdin) | never run it; it is the git hook's |
| A foreground `sleep` is blocked | wait with a background command or the monitor tool; check live files instead of sleeping |
| A scratch file named like a standard module (once a `dis.py`) shadows the library | never put the scratchpad on `sys.path`; run scratch scripts by path with `-I` |
| `gtr2-explore.py --offtracks` defaults to 3 | always pass `--offtracks 1` (stop at the first off-track) |
| The game rewrites the profile and replays | after every session: `git checkout -- UserData ReplayData` in the game folder |
| `git add -A` picks up run files | add the named paths only |
| A commit that changes a tool or a user-facing document | then `scripts\.venv\Scripts\python.exe -I scripts\changelog.py --write` and commit `CHANGES.md` as `changelog: ...` |
| Commit subjects | start with `improve:`, `fix:`, `docs:`, `chore:`, `highlight:` or `changelog:`; end the message with the attribution line in use |
| Tyre temperatures in the logs are in kelvin | report Celsius (subtract 273.15) |
| Lap times | always m:ss.s (1:57.4), never seconds |
| Privacy | no names, e-mail addresses or absolute user paths in the repository; grep before committing |
| Pushing | never push and never ask about pushing |

### 14.4 Templates

- **Ledger line (offline card, in `docs/session-handoff.md`):** `- optimum <card>: <passed|failed|blocked> (<date>, commit <hash>): <the
  numbers against the check>; <choices made>; next: <card>.`
- **Register row (section 8), written before a session:** `| <test> | <pass rule from section 7> | <runs> | first off-track | not started | |`;
  after it: state `passed` or `failed`, result `<laps 2 to 6 mean m:ss.s>, <off-tracks>, <the gate's numbers>, <log names>`.
- **Session command** (only after the user's go): `scripts\.venv\Scripts\python.exe -I scripts\gtr2-explore.py --kind none --laps 10
  --offtracks 1 --extra="<driver options>" --run` (the explorer runs `designed`, codename `sv2gowo-sss0`, through the launcher; `--control`
  hands the steering to `horizon`).

### 14.5 Cards (in order; **H** = hard: consider a higher-effort session; game cards need the user's go)

| Card | Do | Done when | Commit |
|---|---|---|---|
| 1a | `scripts/gtr2-optimum-audit.py --mode quick`: print the MC12 keys plan C 4.1 uses, each `*Range` with its setting and `min + step * k`, the profile's aid and shift keys, and whether `casadi`, `scipy`, `osqp` are published for this Python (`pip index versions <name>`: a query only, nothing downloaded or installed; downloading a wheel to test it needs the user's yes) | it runs in under 10 s and prints every key or says it is missing; README line added | `improve:`, then `docs:` with its output in section 1 here |
| 1b (game) | Assists page read, confirm session, six base sessions (phase 1) | register rows filled | `docs:` per session |
| 2a | `optimum/__init__.py`, `qp.py` with plan C 4.3 oracles **H** | random banded problems agree with a dense solve within 1e-3 m; plain and numba agree within 1e-6 | `improve:` |
| 2b | `optimum/surface.py`: classes from the game's mesh materials (runtime); earlier logs only in a validation test (G12) | the report per 100 m prints; validation lists disagreements | `improve:` |
| 2c | `optimum/corridor.py` with plan C 4.2, the exact check, the kerb class | plan C's corridor and exact-check oracles pass | `improve:` |
| 2d | `optimum/carbook.py` readers | plan C's reader oracle values (`DryLatLong` front 1.872 and 1.909, rear 1.966 and 2.020; `Mass` 1250; rev limit 7400; lateral curve peak 1.0 at index 11) | `improve:` |
| 2e | car book loads and aero: both setting readings, with and without 0.5 rho, against the base logs' load regression **H** | one reading within 3 percent, or a fitted scale reported | `improve:`, `docs:` |
| 2f | car book tyre law, temperature per axle, g-g-v, held-out check **H** | the car book gate (section 7), or the fallback recorded | `improve:`, `docs:` |
| 2g | input-realism audit (A1): the input models' pedal and steering rates against the figures in A1 | a table in this file; no model change without the user | `docs:` |
| 2h | `trajectory.py` stage A with the old physics; S5 regression **H** | within 0.3 s of `racingline.optimise` on the same corridor | `improve:` |
| 2i | stage A on the car book with the curvature-rate limit (I2); C0 calibration; rules 1 and 2; budget table; I3, I4, I5 outputs | C0 passes or fails (stop); rule results written | `improve:`, `docs:`, then **stop for the user's review** |
| 2j | `tracker.py` and the braking part of `longitudinal.py` on `horizon/plant.py` **H** | plan C's tracker oracle; plain and numba agree | `improve:` |
| 2k (game, optional) | braking screen on `designed`'s line | the braking-screen gate | `docs:` |
| 3a | exporter (`optimum_path.npz`, plan file) and `--line-corridor` (off by default), margin 0 allowed, tests green (`test_horizon.py`, `test_limits.py`, `test_nav_guards.py`) | the files load in `horizon`'s worker offline; tests pass | `improve:` |
| 3b (game) | sessions 3.1 to 3.4 | the phase 3 table and the redirect rule | `docs:` per session, then **stop for the user's review** |
| 4+ | phases 4 and 5 are carded after the phase 3 review, in the same form | | |

## 15. Card results that belong in this file

### 15.1 Card 2g: input-realism audit (A1), 2026-12-09

Step responses of the wheel-mode input models (`horizon/model.py` `RACK`, which mirrors `gtr2-drive-lap.py`'s defaults and `inputs.RackModel`),
simulated from rest at 0.01 s:

| Input | Step | 90 % | 99 % | Peak rate | Human figure (A1) | Verdict |
|---|---|---|---|---|---|---|
| Steering | full left to full right | 0.81 s | 1.01 s | 2.22 lock/s | 2.22 full lock per second on the wheel device | matches (rate-limited, as set) |
| Steering | centre to full lock | 0.42 s | 0.64 s | 2.22 lock/s | same | matches |
| Steering | centre to 0.2 lock (a correction) | 0.26 s | - | 1.11 lock/s | not in A1 | spring-limited; plausible for a hand, noted |
| Throttle | 0 to full | 0.20 s | 0.31 s | 5.0 /s | about 0.2 s for a fast foot | matches |
| Brake | 0 to full | 0.23 s | 0.40 s | 5.0 /s | about 0.2 s for a fast foot | matches at 90 %; the last 10 % settles more slowly |
| Brake | full to 0 | 0.23 s | 0.40 s | 5.0 /s | same | matches |

Result: the models are neither too slow to hide I6's braking gain nor faster than a human. No change is proposed (any change stays the user's
decision). The memory to-do "input realism audit" is answered by this table.

**Note (2026-12-24):** only in part. The steering's "human figure" is the model's own setting (1000 degrees a second, our estimate), and the 0.2 s for a foot has no
source, so the table shows that the models do what they were set to, not that a person is as quick. Not looked at: reaction time (the driver has none), how
often the pedals move back and forth (counted later: plan 12, section 11, and `docs/postmortem-imola-mc12.md`, section 4), the clutch and the time without a gear (both read later the same day: no clutch, about 0.1 s in neutral, set in the car's file).

### 15.2 Card 2i: C0, the stage A path, rules 1 and 2 (2026-12-09, `gtr2-optimum-plan.py --mode normal`)

- **C0 passed, with a per-section grip scale.** A uniform scale did not: fitted per lap it ran 0.71 to 0.80 and left systematic section errors of up
  to 0.5 s (the control driver is not at a uniform fraction of the limit). With plan C 4.4's lambda(s) per 250 m fitted on 6 control sessions
  (42 flying laps of 2026-12-08) and tested on 6 others (42 laps): held-out mean 1:57.8 driven, 1:57.7 predicted (-0.07 s); median section error
  at most 0.17 s on every slow section (0.22 s on the fast 750 m section). Single laps scatter more (the driver's own lap-to-lap spread).
  The logs are used offline only (G12); lambda is never a runtime input.
- **Model parts fitted on the way:** drive efficiency 0.82 and drag 0.451 N/(m/s)^2 (book 0.450) from 369,985 full-throttle samples; gradient
  from the path's elevation; the g-g-v grip 1.13 (card 2f).
- **The path:** stage A on the corridor (margin 1.0 m), pure minimum curvature (beta 0, S5), the I2 curvature-rate limit
  (2.22 lock/s x horizon's road-wheel gain / (wheelbase v)) as a hard linear constraint (`qp.solve_box_lin`). The exact four-tyre check finds no
  waypoint off; offsets -5.8 to +7.7 m; 7 % of points at a corridor edge.
- **Predictions (same model):** control 1:57.7 with lambda(s), 1:53.6 at 0.85, 1:48.2 at full grip; new path 1:51.4, 1:47.1 and 1:41.5.
- **Rule 1 passes:** gain 6.3 s with lambda(s), 6.5 s at 0.85 (need 1.0). **Rule 2 passes:** 1:41.5 at full grip (need under 1:52.0).
- **How far to believe it:** a point mass with perfect tracking. It assumes the driver realises the new path at the same per-section fraction of
  the limit as on today's path; I1 measured that pursuit realised about 42 % of a planned offset. The gain is therefore the path's potential, and
  the tracker (card 2j) and the phase 3 sessions decide how much of it is real. lambda(s) is mapped from the driven laps' distance to the AIW's,
  both from the start line (an assumption, not checked to better than a few metres).
- **Not yet produced:** E's budget table, I3 and I4 sensitivities, the I5 AI-width diagnostic. Decision (the user's "decide and continue"):
  rules 1 and 2 pass with a wide margin, so the build continues to card 2j; those outputs follow when the tracker can say what is realisable.
