# `optimum`, implementation plan H: from the 1:52.4 plateau to M3 and M4 (2026-12-09)

Status: **the mission document since 2026-12-09 (user). Only the pre-checks of section 1.2 have run; every card is open; work is paused
until the user resumes it.** The state is kept in `docs/current-mission.md`.
Plan H continues plan G (`docs/optimum-implementation-plan-7.md`). Plan G's passed gates, models, rules and session ledger stand; plan G's
ledger moved to `docs/optimum-plan-g-ledger.md`. Plan H replaces only plan G's open work after session 5.26. It started from an outside review
of the plateau (a draft plan H, written from the repository without the logs), which this document revises with the logs read (section 1).

**The agent carrying this plan out reads section 3 (how to work), section 4 (order), then the card in progress in `docs/current-mission.md`.**

## 0. Where things stand

| Item | State |
|---|---|
| Best model | `optimum-g160s40` (`scripts/driving_models.json`): own path, tracker (ff 1.6, bandwidth 2.5), pedal law on `v_lam` x 1.05, wide lift 1.0, slip governor 0.40, no in-run learning |
| Its pace | 1:52.5 and 1:52.4 means (sessions 5.18, 5.19; game lap times), 1:52.5 and 1:52.4 in paired run 7 (driver's lap-change clock), 1:52.5 in 5.25; 50 of 50 clean flying laps |
| Milestones | M1 1:55.0 met on lap time (tracking gate not met); **M2 1:52.6 met**; **M3 1:50.8 open**; **M4 1:48.5 open** (the game's AI 1:46.9 to 1:48.6 on this car) |
| Promotion | passed against `designed` (paired runs 4, 7) and `horizon` (paired run 6, with `optimum-g100w`) |
| Open plan G gates | tracking RMS 0.4 m* (0.50 m, spread over seven corners); ladder prediction within 0.5 s* (the plan predicts 6 to 8 s faster than driven: FAIL) |
| Since 5.19, no gain | 1.0625 and 1.075 global factor: off at x -537 on lap 1; later braking from the book (5.21): off at x -1004; two-way and part-throttle learning (5.14, 5.23): clean, slower; ff 1.75 (5.24) no gain; wide 0.7 (5.25) no change; tracker bandwidth 3.2 (5.26) oscillates, off at lap 9 |

**Why the plateau, in one line:** the speed plan (`v_lam`, one fitted scalar per 250 m of the book's grip) is not a model of the car, so the
work since 5.19 has bisected global knobs, each stopped by the single worst corner, and none of them touched the drivetrain, the brake pedal
the pedal law actually uses, or the tyres' temperature.

## 1. Review of the draft, and the pre-checks run while writing this plan

### 1.1 Kept from the draft

The order (tools, offline diagnostics, a measured car model, a re-solved plan, new controls off by default, one-variable game screens, ladder,
promotion), the stop list on global knobs and in-run learning, the corner catalogue as a reporting frame only, the measured model C1 that
replaces C0's per-section scalar, the braking-feasibility guard for the x -537 failure type, the gate rules, and the setup memo for the user.

### 1.2 Pre-checks on session 5.19 (flying laps 1 to 10, `full_20261209_185921.csv`, read 2026-12-09)

| Check | Result | Consequence |
|---|---|---|
| P0a gear at the speed minima (lap 3) | (minimum m/s, gear, rpm): (32, 3, 4457), (44, 3, 6193), (34, 4, 3890), (20, 2, 3631), (34, 4, 3906), (26, 3, 3606), (20, 2, 3597), **(26, 4, 2969)**, (30, 2, 5309), (22, 2, 3954) | exits start at 3000 to 4000 rpm in many corners |
| P0b engine and gearing | torque (Nm) 470 at 3000 rpm, 576 at 3600, 612 at 3900, 640 at 4500, 650 at 5000, 655 at 5500, 648 at 6000, 605 at 7000; ratios with final drive 9.06, 6.41, 4.99, 4.13, 3.59, 3.26; limit 7400. At 26 m/s torque x ratio: 4th 1922, 3rd 2867 (+49 %), 2nd 4113 (+114 %) | **H1 is the strongest lever; it leads** |
| P0c why | `--gear-opt` is on (the driver's log says so). Its braking downshift needs `abs(accel) < 8` m/s^2 and the lower gear's rpm at most 0.85 x 7400 = 6290, so hard braking never downshifts; the accelerating chooser waits `--gear-cooldown` 1.5 s and needs 1.25 x thrust (`--gear-down-hyst`) | the cause is in the shift rules (gtr2-drive-lap.py, the `--gear-opt` branch), shared with `designed` and `horizon` |
| P0d brake command | commanded brake (`cmd_brake`) never above 0.88 (p99 0.77); the game's own value (`g_brake`) follows it with the rack lag (cmd 0.1 to 0.3 gives 0.32, 0.3 to 0.5 gives 0.54, 0.5 to 0.7 gives 0.67, 0.7 to 0.9 gives 0.79); `pos_brake` = `g_brake` | the pedal mapping is linear (the draft's case "pedal mapping" is unlikely); **optimum's logs never reach full pedal, so its braking limit is unmeasured in them** |
| P0e throttle | `g_throttle` / `cmd_duty` median 1.00 | linear |
| P0f tyre temperatures (median per lap, Celsius, laps 0 to 10) | LF 36 54 60 61 61 62 62 62 62 62 64; RF 39 57 64 66 66 67 67 67 67 67 68; LR 47 70 76 78 79 80 80 80 81 81 82; RR 48 71 80 82 83 83 84 84 84 85 85 | fronts 20 C under the rears all session: H5 plausible |
| P0g wheel rotation | `rot_lr` is negative forwards; abs(rot) x 0.355 m is about 1.07 x the speed at 30 m/s | T3 fits the effective radius per axle on cruising samples, not the tyre file's value |
| P0h rev limiter | rpm over 7300 on 1.2 % of flying-lap time | upshift timing is not the main loss |
| P0i AI lap | `scripts/gtr2_ui/runs/ai_imola_mc12.csv` exists | D1 can compare per corner (aggregates only) |
| P0j stop rule | `gtr2-explore.py` help: the session stops after `--offtracks` off-tracks; 5.16 ran on to lap 10 after its one off-track at lap 2 | T6 checks the rule before the first screen |

### 1.3 Changes against the draft

| Draft | Plan H as written here | Why |
|---|---|---|
| H1 to H5 of equal standing, D-phase decides | **H1 leads**: D2 runs first and E1 is the first game screen | P0a to P0c |
| H2: the brakes lock at full pedal, or the pedal mapping is non-linear | H2 reworded: **the pedal law asks for 0.6 to 0.8 pedal and never more than 0.88; the car's real braking limit is unmeasured in optimum's logs**. D3 adds case (d) "unmeasured", sourced from older logs at full pedal and, if none, from a guarded threshold ladder in the game (E2) | P0d |
| the draft's lambda reading: the book is too high at low speed | the book's drive acceleration against the measured (5.19, full throttle, per 10 m/s band) is **too high below 40 m/s (10.1 against 6.6 at 20 to 30, 6.6 against 6.0 at 30 to 40) and too low above 40 (4.4 against 4.9, 3.0 against 3.5, 1.4 against 2.6 m/s^2 at 40 to 70)**: the low end is gear choice and traction, the high end drag or the torque curve; M2 fits both | plan G row "Later braking, offline check" |
| none | **H6: the supervisors cost time** (slip governor, wide lift, hand-backs, the designed driver's throttle hold and dyn cuts underneath). New card D14 | slip governor 0.6 to 0.40 was worth 1.7 s (5.12 to 5.18); nothing has measured what is left |
| D11 loop timing as a check | **H7: the controllers are tuned for 100 Hz and run at about 45 Hz**; D11 runs before any feedback change | 5.26: bandwidth 3.2 swung full lock to full lock |
| T1 script | T1 also replaces the scratch lap-time script (`laps` subcommand: game lap times per flying lap from a full log) | lap times of every plan G session came from a script outside the repository |
| none | **T6**: confirm the off-track stop rule offline | P0j |
| one variable, 10 laps, stop at the first off-track | adds an **early stop when the decision is clear**: after flying lap 5, stop if laps 2 to 5 average 0.5 s or more slower than the day's base (user rule: no more laps than a decision needs) | memory rules "stop tests when the decision is clear", "quick sessions" |
| C1/C2 change the shared gear logic | **every gear and blip change is an `--optimum-*` option, off by default, inside the `optimum` branch**; `designed` and `horizon` untouched (a later dividend card R6 offers it to them) | plan G rule; the shared logic is the base of every other model |
| results in the plan | D-phase tables go into section 14 of this file; session rows into `docs/current-mission.md` | one place for the state |

## 2. Hypotheses (each with a check before any build)

| # | Hypothesis | Evidence | Check | Estimated gain if true |
|---|---|---|---|---|
| H1 | **Exits are gear-limited**: hard braking never downshifts, so slow corners are taken one or two gears high at 3000 to 4000 rpm | P0a to P0c; lowest-lambda sections are full-throttle exits (3, 6, 13) | D2 | 0.8 to 2.0 s |
| H2 | **Braking is short of the car's limit**: the pedal law follows a plan that brakes at 9 to 10 m/s^2 with 0.6 to 0.8 pedal, and late braking cannot be executed by plan-following feedback (5.21) | P0d; "Braking at x -537 (analysis)"; 5.21 | D3 | 0.5 to 1.5 s, and room above 1.05 |
| H3 | **Rear wheelspin on exits** wastes traction (no traction control; the slip governor watches lateral grip only). Becomes likelier once H1 puts lower gears in | none yet | D4 | 0.2 to 0.8 s |
| H4 | **The steering feedforward lacks the understeer term**: one multiplier (1.6) on L x curvature; RMS 0.50 m with a one-sided bias of 0.4 to 0.5 m at 1000 to 1750 m | 5.24, 5.25 | D6 | 0.3 to 0.8 s and line room |
| H5 | **Cold fronts** (60 to 67 C against the rears' 80 to 85 C) cost front grip and add understeer | P0f; plan G G7 | D5 | 0 to 1 s |
| H6 | **Supervisors cost time** at specific corners (slip governor caps, wide lifts, hand-backs to `designed`, the base driver's throttle hold and dyn cuts) | 5.12 to 5.18 | D14 | 0.2 to 1 s |
| H7 | **Loop rate**: tracker and pedal law tuned at 100 Hz run at about 45 Hz with jitter | 5.26 | D11 | enables H4's gain; prevents oscillation |

The estimates overlap and are not additive. H1 and H2 together, if both hold, are the path to M3.

## 3. How to work (plan G section 14 applies; additions here)

1. **Diagnose before building.** Phase D runs on existing logs first. Each D card ends with a decision that says which build cards go ahead, in
   which order, and which are dropped; the decision is written in the card's row in `docs/current-mission.md` and its table in section 14.
2. **One variable per game screen** against the same day's base `optimum-g160s40` (card E0). 10 flying laps, `--offtracks 1` (stop at the first
   off-track once T6 has confirmed the rule), **early stop** when laps 2 to 5 average 0.5 s or more slower than the base. A screen passes by the
   user's rule: 10 of 10 clean and a mean at least 0.1 s under the day's base. A pass is repeated once, then confirmed in an ABBA block, before it
   joins the model.
3. **Stop list (until card M6 passes):** no global speed-factor bisection, no scalar tuning of `--optimum-ff`, `--optimum-slip`, `--optimum-wide`
   or `--optimum-wn`, no in-run learning. These made the plateau.
4. **Never read a log into the conversation.** Every D card is a subcommand of `scripts/gtr2-optimum-diag.py` (T1) printing at most about 60 lines.
5. **Rules unchanged:** Simulation mode, aids off; human-like input models unchanged (rates and lags of steering and pedals); track limits by
   geometry; the AI's path never used (its lap only as aggregates per corner); no per-place constants, speed zones or stored maps between events;
   lap times m:ss.s and game lap times for every comparison; temperatures in Celsius; CRLF care in `gtr2-drive-lap.py` (edit bytewise);
   `python -I`; commit each card with its changelog; **never push without a new push request from the user**.
6. **Ask the user before:** any change to the game's controller or graphics settings, the car setup, the fuel load, or the out-lap routine;
   heel-and-toe (brake and throttle at once) if the pedal model would need a change; anything that changes `designed` or `horizon` by default.
7. **Two tries, then blocked:** a card that fails twice is marked blocked with its evidence; the next card in priority continues.
8. **Session procedure** (each game session):
   1. register the row in `docs/current-mission.md` (session H.n, card, model, the one variable);
   2. run through `gtr2-explore.py --kind none --laps 10 --offtracks 1 --extra="..." --run` (the launcher is used inside; never `GTR2.exe`);
   3. one monitor per session that ends with the session (it stops its own tail); none left over from earlier sessions;
   4. after the session: `git checkout -- UserData ReplayData` in the game folder;
   5. lap times with `gtr2-optimum-diag.py laps`, the corner ledger with `ledger` (card R1);
   6. record pass or fail, the decision and the log names; commit `docs:` and the changelog.

## 4. Order

```
T1 T2 T3 T4 T6 ──> D2 (H1) ─┬─> M2 ─> P2 ─> C2 + C1 ─> E1 (gears)  ─┐
T5               D3 (H2) ───┼─> M1 ─────────> C3 + C7 ─> E2 (braking) ┤
                 D1 D7 D8   │                                         ├─> M6 ─> P1, P3 ─> E5, E7 ─> L1 ─> L2 ─> L3
                 D4 (H3) ───┼────────────────> C4 ─────> E3           │
                 D6 D11(H4,H7)─> M5 ─────────> C5 (C6, C10) ─> E4 ────┤
                 D5 D13 (H5) ─> M4 ─────────> C8 (ask) ─> E6          │
                 D14 (H6) ──────────────────> C12 ─────> E8 ──────────┘
                 D9 D10 D12 (checks; fixes before any E card)
```

- **Critical path to M3:** T1, T2, T4, T6, D2, D3, M2, P2, C2, C1, E1, then M1, C3, C7, E2. E1 and E2 do not need M6: they run on `v_lam` x 1.05.
- **First working day (offline):** T1 to T6, D2, D3, D10, D14. **Second:** D1, D4, D6, D7, D11, M2, P2. **Third:** C1, C2 with replay, E0, E1.
- E cards are ordered by P7's sensitivity table once it exists; until then by the order above.

## 5. Phase T: tools (offline)

| Card | Do | Done when | Commit |
|---|---|---|---|
| T1 | `scripts/gtr2-optimum-diag.py`: one read-only script; subcommands per D card plus `laps` (game lap times per flying lap from a full log: the method of plan G's sessions, now in the repository); reads full, signal and optimum logs by name or `--latest N`; `--laps 2-10`; fixed-width tables of at most about 60 lines; `--csv FILE` writes the same table. Shared helpers: lap split, projection onto `optimum_path.npz` (distance s), corner catalogue (T2), slip ratio (T3), the AI lap reader (aggregates) | `--help` lists the subcommands; `laps` reproduces plan G's recorded lap times of 5.18 and 5.19 exactly; each subcommand runs on 5.19 in under 30 s; a unit test on a synthetic three-lap log | `improve:` |
| T2 | **Corner catalogue** (reporting only, never a control input): corners from the speed minima of `v_lam` x 1.05 on `optimum_path.npz` (a minimum 5 m/s or more under both neighbouring maxima); per corner the braking start (the plan's peak before), the minimum, the exit end (next peak or +250 m); named by the minimum's distance (C0475, C1175 ...) and printed with x, z. The known clusters x -537 z -428, x -897 z 155 and x -1004 z -303 are tagged | 9 to 14 corners on Imola; the same IDs from two exports | `improve:` |
| T3 | **Slip ratio:** kappa = (abs(rot) x r_eff - u_wheel) / max(u_wheel, 5), u_wheel the wheel's longitudinal ground speed from body velocity and yaw rate; r_eff per axle fitted on cruising samples (throttle 0.2 to 0.6, brake 0, steering small, 25 to 60 m/s) so the median kappa there is 0 | the fit prints r_eff per axle; median kappa on held-out cruising samples within 0.01; sign convention in the docstring | `improve:` |
| T4 | **Clock check:** game lap times (T1 `laps`) against the driver's lap-change clock (`RESULT` line of the drive log) for 5.18, 5.19 and paired run 7's sessions | the offset and its spread printed and recorded; game lap times are the comparison in plan H | `docs:` |
| T5 | **Theoretical best:** sum of the best per-corner times (T2 segments) over a session's flying laps, against its best and mean lap | prints for 5.18, 5.19, 5.25 | `improve:` |
| T6 | **Off-track stop rule:** read how `gtr2-explore.py` and `gtr2-lap-check.py` count off-tracks against `--offtracks` (5.16 ran on after one); if `--offtracks 1` allows one, find the value that stops at the first one | the rule written in `docs/lap-session-monitoring.md`; the session template in section 3.8 uses the right value | `docs:` (or `fix:` if the code disagrees with its help) |

## 6. Phase D: diagnostics (offline; sessions 5.15, 5.17, 5.18, 5.19, 5.25, plus `ai_imola_mc12.csv` and older full-pedal logs where named)

### D1 Corner ledger against the AI and the plan

- Per corner (T2): time from braking start to exit end; braking start; peak and mean deceleration; minimum speed and where; throttle-on point
  (first sample after the minimum with throttle over 0.9); exit speed; gear and rpm at the minimum and at throttle-on; lateral sweep of the car
  centre across the road (plan G I1).
- Three columns: `optimum` (median of 5.18 and 5.19 flying laps), the AI (aggregates), the plan (`v_lam` x 1.05).
- **Decision:** the five corners losing most to the AI are the targets of every later card; print which phase (braking, minimum, exit) carries
  most of each loss. Exit-heavy: H1 and H3 lead. Braking-heavy: H2 leads. Minimum-heavy: P3 and P4 (path and margins) lead.

### D2 Gear audit (H1): runs first

- Per corner: gear and rpm at the minimum and at throttle-on; torque x ratio of the gear in use against the best gear at that speed (from
  `cargears.py`; best = most torque x ratio with the rpm at most 0.95 x limit); seconds from the minimum to the first shift; downshifts per lap and
  where they happen (braking or accelerating); every downshift blocked by the rules (deceleration over 8 m/s^2, rpm over 0.85 x limit, the
  1.5 s cooldown, the 1.25 thrust margin); time on the limiter per lap.
- The same for the AI lap if it carries gear and rpm (aggregates).
- **Decision:** H1 holds if two or more target corners run their exit for more than 1 s in a gear giving 15 percent or more less torque x ratio
  than the best gear. Then M2, P2, C2, C1 and E1 go ahead first. If not, C1 and C2 are dropped with the table as the reason.

### D3 Brake audit (H2)

- Every braking zone: commanded pedal, `g_brake`, deceleration (body acceleration with the book's drag removed), front and rear slip ratio (T3),
  brake temperatures if logged (Celsius).
- Tables: deceleration against `g_brake` in 0.1 bins and 10 m/s bands; the share of samples with a front or rear slip ratio under -0.15 per bin;
  the pedal the pedal law asked for against the plan's deceleration demand per zone.
- Sources: optimum's sessions (pedal up to 0.88) **and** logs that reached full pedal: `designed` sessions and the logs behind plan G's brake
  calibration (`carbook.BRAKE_SCALE` note); name them in the card's row.
- **Decision** (write which case holds):
  - (a) **lock:** deceleration peaks below `g_brake` 1.0 and flattens or falls above it with slip past the tyre's peak: the threshold pedal per
    band is the result; M1, P1, C3, C7, E2 with high priority.
  - (b) **pedal mapping:** `g_brake` not linear in the command: ask the user before any controller-file change (P0d makes this unlikely).
  - (c) **torque limit:** deceleration linear to about 11.1 m/s^2 at 1.0: `BRAKE_SCALE` stands; C3 keeps the fast application and C7 the guard;
    expected gain 0.3 to 0.8 s.
  - (d) **unmeasured above 0.88:** no log reaches full pedal on this car in a straight line: M1 uses the linear part measured and marks the top as
    unknown; E2 then runs a **threshold ladder** (C3's threshold pedal 0.8, 0.9, 1.0 with C7 and the lock guard on), one rung per screen.

### D4 Traction audit (H3)

- On exits (throttle over 0.9 after a minimum): rear slip ratio median, p90, p99 per corner and gear; share of exit time past the rear tyre's
  longitudinal peak slip (`LongPeak` at the wheel's load, from the car book) by 0.05 or more; acceleration against slip ratio.
- Also a **projection for H1:** at each exit, the rear axle's longitudinal grip at the logged load and lateral acceleration (friction ellipse)
  against the drive force the best gear would give: where the lower gear would exceed the grip, C4 is a precondition of C2 there.
- **Decision:** H3 holds if a target corner spends over 20 percent of its exit past peak slip by 0.05 now, or the projection says the best gear
  would exceed the grip at two or more target corners. Then C4 before or with E1. Otherwise C4 waits for E1's logs (re-run D4 on them).

### D5 Tyre and brake temperatures (H5)

- Per lap and tyre: median temperature (Celsius), out lap and flying laps 1 to 10, sessions 5.18 and 5.19; brakes if logged.
- The book's grip factor at those temperatures from the `.tyr` temperature parameters (plan G G7 open item; write the formula used).
- **Decision:** H5 holds if the fronts stay 15 C or more under the tyre's optimum on laps 2 to 6 and the book's factor there costs 2 percent or
  more of front grip. Then M4, C8 (ask the user first), E6. A front that never warms in a session is also a setup memo item (R7: pressures,
  camber, brake ducts; the user decides).

### D6 Tracking audit (H4)

- Lateral error per corner and phase (entry: braking start to turn-in; mid: turn-in to minimum + 20 m; exit): bias signed to the inside or
  outside of the turn, RMS, p95; feedforward share of the steering; wide-lift events per corner.
- Steady-state samples (curvature change under 0.002 per 10 m, speed change under 1 m/s per 10 m): road-wheel angle (command x
  `follower.G_TABLE`) minus L x curvature against lateral acceleration, per 10 m/s band: the understeer gradient per band for M5.
- **Decision:** H4 holds if the outside bias exceeds 0.3 m in the mid phase of two or more target corners, or the understeer slope differs by more
  than 30 percent between the slowest and fastest bands. Then M5, C5, E4 (after D11).

### D7 Measured envelope (feeds M2, M3, M6)

- From optimum's flying laps: upper envelope (p99.5) of lateral acceleration per 5 m/s band; braking deceleration per band (by D3's case); drive
  acceleration per band **and gear**; the combined (ax, ay) envelope in four speed bands. The same from the AI lap (aggregates).
- **Output:** the measured g-g-v table and where it sits under or over the book.

### D8 Repeatability

- Per corner: lap-to-lap spread (std) of corner time in 5.18 and 5.19; the slow laps and where they lost (5.12's 1:57.0 and 1:55.5, 5.17's
  1:53.7, 5.18's 1:53.1); T5's theoretical best minus the mean.
- **Decision:** if the theoretical best is 0.6 s or more under the mean, C9 (the cause of each slow lap) goes ahead after E1 to E4.

### D9 Input mappings

- Steering: the game's steering value against the command across the range (plan G G6: the `.hdc` lock reads 15 degrees, the measured gain 9.7
  degrees per full command); whether any corner needs more than the reachable angle (D6's slow-corner peaks). Throttle and brake: P0d, P0e.
- Read the controller file's steering range and sensitivity keys (read only).
- **Decision:** a non-linear mapping or an unreached range is taken to the user; no change without them.

### D10 Coordinates

- Every plan lookup in `optimum` mode must use the optimum path's own distance: the pedal law, the slip governor's release, the wide lift, the
  learning sections, and `--plan-file` (indexed by AIW distance in `designed` mode; plan G 4.7 left the mapping on a path up to 7.7 m off the AIW
  line open). Print the largest difference between the two distances over a lap and where.
- **Decision:** any lookup on the wrong coordinate is fixed (`fix:`) before any E card.

### D11 Loop timing (H7)

- The driver's loop runs at the telemetry rate (median 22 ms, p99 28 ms), not the 100 Hz the tracker and pedal law were tuned for. Re-run the
  plant's tracker and braking oracles (plan G 2j) at 22 ms steps with 28 ms jitter and with the measured input delays.
- **Decision:** if an oracle degrades by more than 50 percent, C10 (retune for 45 Hz) comes before C5 and C6. Record whether the shared-memory
  rate follows the game's frame rate (if so, a higher frame rate is a control-rate lever: a graphics change, ask the user).

### D12 Kerbs and surfaces

- Every kerb strike: speed lost, lateral error after it, time cost per lap.
- **Decision:** a strike costing over 0.1 s a lap gets a kerb cost in the path solver (P5); kerb contact stays allowed (user rule).

### D13 Out lap and first flying lap

- Tyre temperatures at the start of flying lap 1; lap 1 against laps 2 to 6 per corner.
- **Decision:** feeds C8 and C11; comparisons use laps 2 to 10 when lap 1 is cold-limited (state it per screen).

### D14 Supervisor audit (H6)

- Per corner and lap: slip governor caps (time with the cap under the speed), wide lifts, hand-backs to `designed` and their duration, the base
  driver's throttle hold and dyn cuts (`lim` bit mask in the signal log), and the speed lost in each (speed against the same corner's best lap).
- **Decision:** a supervisor costing 0.1 s or more a lap at a target corner gets its cause found (C12): a slide that is real is the plan's speed
  there (H2, M6); a false trigger is the trigger's measure. Never a raised threshold as the fix (stop list).

## 7. Phase M: the car book from measurements

| Card | Do | Unlocked by | Done when | Commit |
|---|---|---|---|---|
| M1 | **Brake model:** deceleration against `g_brake` and speed from D3; the threshold pedal per band (case a), or the measured linear part with the top marked unknown (case d); lock slip per axle; `carbook.brake_map()`; the g-g-v `ax_brake` from it. `BRAKE_SCALE` kept behind a flag for comparison | D3 | the map reproduces D3's bins within 0.5 m/s^2; old plans still build | `improve:` |
| M2 | **Drive model per gear:** wheel force = torque(rpm) x ratio x efficiency / r_eff (efficiency fitted, start 0.82), capped by the rear tyres' longitudinal grip less the lateral use (friction ellipse, rear axle share), drag fitted from coasting and full-throttle straights (fixes the book's low value above 50 m/s), shift loss per upshift (speed lost, from the logs) | D2, D4, D7 | full-throttle acceleration per band and gear within 10 percent of D7 on held-out laps, at every band 20 to 70 m/s | `improve:` |
| M3 | **Lateral envelope per band** from D7 where the logs reach the limit; above that the book, stated | D7 | within 5 percent of D7's p99.5 where reached | `improve:` |
| M4 | **Temperature factor per axle** from the `.tyr` (D5's formula), fed the logged temperatures per lap | D5 (H5) | grip factor per axle per lap printed for 5.19 | `improve:` |
| M5 | **Handling model:** `carbook.steer_ff(v, kappa, ay)` = L kappa + K(v) ay (+ a rear slip term if D6 shows it) | D6 (H4) | on held-out steady-state samples, RMS error of the predicted road-wheel angle under half that of 1.6 x L kappa | `improve:` |
| M6 | **Calibration C1 (replaces C0's lambda):** the plan from M1 to M3 (M4, M5 if unlocked), no per-section scalar, predicts optimum's driven laps. Train on 5.15 and 5.17, test on 5.18 and 5.19 (and on E1's sessions once they exist, since gears change the exits) | M1 to M3 | lap within 0.5 s and every target corner within 0.2 s on the held-out sessions, or the largest corner errors listed and the card blocked | `improve:`, `docs:` |

If M6 passes, the plan is a model of the car; the ladder-prediction gate (plan G section 7) is re-run on it (R5, L1).

## 8. Phase P: the plan re-solved

| Card | Do | Unlocked by | Done when | Commit |
|---|---|---|---|---|
| P1 | **Speed profile on the M6 model** for the current path: braking at M1's threshold, drive per planned gear (P2), lateral per band (M3); export `optimum_plan_c1.json` and `v_c1` in the npz beside `v_lam` | M6 | predicted lap and per-corner times printed against D1's driven times | `improve:` |
| P2 | **Gear plan:** per metre, the gear with most torque x ratio at the planned speed with rpm at most 0.95 x 7400; hysteresis by distance, not time; downshift points inside the braking zone where the target gear's rpm at the current speed is at most 0.95 x limit and the rear axle's braking margin covers the engine braking (M1); upshift at the torque crossover; blip length from the engine inertia (`.eng`) or 0.15 s. Works on `v_lam` x 1.05 before M6 exists | M2 (first version: D2 alone) | the plan prints gear per corner; no downshift after a minimum; no planned rpm over 7030 | `improve:` |
| P3 | **Path re-optimised on the M6 model** (stage A with the curvature-rate limit, plan G I2): predicted lap against the current path on the same model; per-corner differences against the AI aggregates. Retests C0's "the path is not the lever", which rested on lambda | M6 | both predictions printed; a new path 0.3 s or more faster is exported as `optimum_path_c1.npz` for E7 | `improve:`, `docs:` |
| P4 | **Margin by risk** (plan G I3): per corner, corridor margin from D6's error spread (2 sigma, floor 0.3 m), narrower only where dT/dm is large | D6, P3 | margins per corner with dT/dm | `improve:` |
| P5 | **Kerb cost** where D12 flagged (a weight, not a ban) | D12 | the kerb's use and predicted cost printed | `improve:` |
| P6 | **Mass per lap** from the fuel burn (about 30 kg over 10 laps, plan G G10) | M6 | lap 1 against lap 10 prediction printed | `improve:` |
| P7 | **Sensitivity table** (plan G I4): seconds per 1 percent of lateral grip, per 1 m/s^2 of braking, per 1 m/s^2 of exit acceleration, per corner; orders the E cards | M6 (a first version from `v_lam` after D7) | table printed | `docs:` |

## 9. Phase C: controls (each off by default, an `--optimum-*` option acting in `optimum` mode only, tested on the plant or by replay first)

| Card | Option | Do | Unlocked by | Done when (offline) |
|---|---|---|---|---|
| C1 | `--optimum-blip S` | **Rev-matched downshift:** at a planned downshift, the clutch as the driver already does it, a throttle stab to the rpm the lower gear needs at the current speed (length S, default from P2), brake held; input rates unchanged (ask the user if heel-and-toe would need a pedal-model change) | D2, P2 | on the plant: engine-braking torque at engagement under 30 percent of the rear axle's braking margin; no rear slip ratio under -0.15 |
| C2 | `--optimum-gears` | **Planned shifting:** follow P2's gear plan by path distance; guards: no downshift if the lower gear's rpm would exceed 0.97 x limit; the limiter upshift kept; the driver's own logic on hand-back and on the out lap | P2 | replay on 5.19: the planned gear differs from the driven gear where D2 said, and nowhere else |
| C3 | `--optimum-brake2` | **Threshold braking:** a braking-point event from M1's map at the measured speed; the pedal goes to the threshold at the rack model's rate; front-lock guard (front slip past peak by 0.05 releases 0.05 to 0.1 pedal, re-applies); the release follows the plan's trail; speed feedback trims only the last 30 percent of the zone. Replaces plan-following feedback in braking (5.21's failure) | D3, M1 | plant: stops from 70 to 25 m/s end within +0.5 m/s at the threshold deceleration; a forced lock released within 0.1 s |
| C4 | `--optimum-traction K` | **Traction governor:** throttle reduced while the rear slip ratio exceeds the tyre's peak by K (default 0.05), restored at the pedal model's rate; flying laps only | D4 | plant with a low-grip patch: slip within peak + 0.08; acceleration not lower on normal grip |
| C5 | `--optimum-ff-model` | **Steering feedforward from M5** in place of 1.6 x L kappa; `--optimum-ff` then multiplies the model (default 1.0) | M5, D11 | replay: command against steering slope 0.95 to 1.05 across all speed bands |
| C6 | `--optimum-fb-phase` | feedback gains and lookahead per corner phase if D6 shows a phase-specific bias | D6, D11 | plant oracles pass at 22 ms; bias halves on replay |
| C7 | `--optimum-brake-guard` | **Braking-feasibility guard:** on every approach, the distance needed to reach the next corner's planned minimum at M1's threshold (5 percent reserve) against the distance left; brake now when it is not enough. The live protection the x -537 off-tracks lacked (5.13, 5.20) | M1 (first version: the measured linear part) | replay of 5.13 and 5.20 fires at least 0.5 s before the off-track; on 5.18 and 5.19 fires on no lap |
| C8 | `--optimum-warmup` (**ask the user first**) | out-lap warm-up: hard braking zones and weaving on the straights within the limits; flying laps unchanged | D5, D13 | out lap only; front temperature at the start of flying lap 1 reported |
| C9 | none (analysis) | consistency: each slow lap's cause (D8) fixed at its cause | D8 | a cause per slow lap written |
| C10 | gains | tracker and pedal-law gains retuned for the 22 ms loop | D11 | plant oracles pass at 22 ms with 28 ms jitter |
| C11 | `--optimum-temp` | first-flying-lap speed scale from the measured tyre temperatures (M4), not a constant | M4 | lap-1 plan printed against lap-2 plan |
| C12 | per finding | the cause of each costly supervisor action (D14) | D14 | replay shows the action no longer fires where it cost time, and still fires on 5.13, 5.20, 5.26's off-track laps |

Each C card adds its model codename candidate to `scripts/driving_models.json` (unused until its E card passes) and its line to `FEATURES.md`,
`CAPABILITIES.md` and `CHANGES.md`.

## 10. Phase E and L: game screens (one variable each; the same day's base first)

**Each game day starts with the base E0:** `optimum-g160s40`, 10 flying laps. All screens that day compare with it.

| Card | Screen | Against | Pass | Then |
|---|---|---|---|---|
| E0 | base (each game day) | 5.19 | clean; mean within 0.4 s of 1:52.4 (otherwise record the day's conditions and continue) | n/a |
| E1 | C2 + C1 (planned gears with blip) | E0 | 10 of 10 clean, mean 0.1 s or more under E0; D2's exit table on it shows the planned gears. If D4's projection flagged traction, E1 runs with C4 | repeat; joins the model as `optimum-h1` |
| E2 | C3 + C7 (threshold braking with the guard); in case (d) a threshold ladder 0.8, 0.9, 1.0, one rung a screen | the model after E1 | as E1; D3's zone table: achieved deceleration at least 90 percent of M1's threshold | repeat |
| E3 | C4 (traction), if not already in E1 | after E2 | as E1 | repeat |
| E4 | C5 (+ C6, C10 if unlocked) | after E3 | as E1, and lateral RMS on flying laps under 0.4 m (plan G's tracking gate) | repeat |
| E5 | P1's plan in place of `v_lam` x 1.05, with every passed C card | after E4 | as E1, and the lap within 0.5 s of P1's prediction (the ladder-prediction gate on the new model) | repeat |
| E6 | C8 warm-up (if unlocked and allowed) | after E5 | flying lap 1 faster, laps 2 to 6 not slower | repeat |
| E7 | P3's path if exported | after E5 or E6 | as E5 | repeat |
| E8 | C12 fixes (one per screen) | the model at that point | as E1 | repeat |
| L1 | **speed ladder on the C1 plan** (grip scale 1.00, 1.025, 1.05 ...), bisection after the first failure, guarded by C7 | the best model | each rung 10 of 10 clean and within 0.5 s of prediction | M3 at 1:50.8, then towards M4 |
| L2 | ABBA block: best model against `optimum-g160s40` | | same sign in both pairs, every session clean | model saved (`optimum-h<n>`) |
| L3 | paired promotion against `designed` and `horizon` (`gtr2-paired.py --pairs 2 --laps 10`) | | as plan G | promotion recorded |
| L4 | learning revisited (optional): an in-run margin from the car book (slip angle over the tyre's peak at the measured load) instead of grip readings; upward only where the margin is over 15 percent and the section is not at full throttle | after L1 | learning then trial beats the flat model by 0.1 s | or stays off |

After every screen: card R1 (the corner ledger against E0) so each change's effect per corner is on record.

## 11. Phase R: records (continuous)

| Card | Do |
|---|---|
| R1 | after every session: `gtr2-optimum-diag.py ledger` on it; per-corner deltas against the day's E0 into section 14 |
| R2 | `docs/current-mission.md`: one row per card and per session (H.n) |
| R3 | `docs/session-handoff.md` "Now": the card in progress and the next one |
| R4 | `knowledge/topics/optimum-plateau.md`: D-phase findings as facts with sources; summary line in `knowledge/SUMMARY.md` |
| R5 | plan G section 7 gate table: the ladder-prediction gate redefined on the C1 model; the tracking gate kept at 0.4 m |
| R6 | dividends: if C1/C2 (gears) or C3 (braking) pass, a separate card offers them to `designed`, screened on its own |
| R7 | setup memo (no changes): brake bias from D3's lock axle, gearing from D2 (ratios that put the slow exits in the torque band), front tyre warm-up from D5 (pressures, camber, ducts), wing from D7's high-speed margin, fuel load; each with P7's predicted effect, for the user to decide |

## 12. Kill and redirect

| Finding | Then |
|---|---|
| D2 shows the exits are already in the best gear | drop C1, C2, E1; H2 leads |
| D1 puts the loss to the AI at the corner minimums | P3 and P4 lead; H1 to H3 cards deferred |
| None of H1 to H7 holds | stop after phase D; write the tables and ask the user for direction |
| M6 fails twice | keep `v_lam`; run E1 to E4 on `v_lam` x 1.05 (they do not need M6) and report |
| A C card fails its offline check twice | blocked; the next card in priority continues |
| An E screen goes off at a new place | attribution first (D3, D4, D6, D14 tables on that lap), then one fix; never a speed zone |
| Two E screens in a row fail at x -537, x -897 or x -1004 | C7 must pass on replay of those laps before any further screen |
| E1 passes but exits spin | C4 joins before the repeat |
| The day's E0 is off 5.19 by more than 0.4 s twice | record the conditions (temperatures, fuel, time of day in the game); compare only within days |

## 13. Expected path and budget (estimates; each replaced by a measured number)

| Step | Expected lap (if the hypotheses hold) | Game sessions |
|---|---|---|
| now | 1:52.4 | |
| E1 gears (H1) | 1:51.0 to 1:51.8 | 2 to 4 |
| E2 braking and guard (H2) | 1:50.3 to 1:51.0 (M3 within reach) | 2 to 5 |
| E3 traction, E4 steering | 1:50.0 to 1:50.8 (M3) | 4 to 8 |
| E5 to E7 the C1 plan, path | 1:49.0 to 1:50.0 | 4 to 8 |
| L1 ladder | 1:48.5 to 1:49.5 (towards M4) | 4 to 10 |

A 10-lap session takes about 22 minutes; an early stop saves about half. Offline: about two working days for T, D and the first M and P
cards; one to two days for C1, C2, C3, C7.

## 14. Results (filled in as cards complete)

### 14.1 Pre-checks (2026-12-09)

Section 1.2.

### 14.2 D tables

(empty)

### 14.3 Per-corner effects of each screen (R1)

(empty)

## 15. Sources

The draft plan H (outside review of commit `8e26766`, 2026-12-09, not committed; its content is merged here). Repository: `docs/current-mission.md`
and `docs/optimum-plan-g-ledger.md` (plan G rows); `docs/optimum-implementation-plan-7.md` (sections 1, 4, 7, 9, 14, 15);
`docs/fourth-model-plan.md` (milestones); `scripts/gtr2_driving/optimum/carbook.py` (`BRAKE_SCALE`, `GGV_GRIP`, `_ggv`), `longitudinal.py`,
`tracker.py`; `scripts/gtr2_driving/cargears.py` (torque curve, ratios); `scripts/gtr2-drive-lap.py` (the `--gear-opt` branch, gear options);
logs `full_20261209_185921.csv` (5.19) and `ai_imola_mc12.csv`.
