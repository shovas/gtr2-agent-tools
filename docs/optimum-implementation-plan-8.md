# `optimum`, implementation plan H: from the 1:52.4 plateau to M3 and M4 (2026-12-09)

Status: **the mission document since 2026-12-09 (user), revision 2. Only the pre-checks of section 1.2 have run; every card is open; work is
paused until the user resumes it.** The state is kept in `docs/current-mission.md`.
Plan H continues plan G (`docs/optimum-implementation-plan-7.md`). Plan G's passed gates, models, rules and session ledger stand; plan G's
ledger moved to `docs/optimum-plan-g-ledger.md`. Plan H replaces only plan G's open work after session 5.26. It started from an outside review
of the plateau (a draft written from the repository without the logs). Revision 1 checked the draft against the logs (section 1.2);
revision 2 is a review of revision 1 with more log, code and game-file checks (section 1.4).

**The agent carrying this plan out reads section 3 (how to work), section 4 (order), then the card in progress in `docs/current-mission.md`.**

## 0. Where things stand

| Item | State |
|---|---|
| Best model | `optimum-g160s40` (`scripts/driving_models.json`): own path, tracker (ff 1.6, bandwidth 2.5), pedal law on `v_lam` x 1.05, wide lift 1.0, slip governor 0.40, no in-run learning; the shared driver's gear chooser (`--gear-opt`) |
| Its pace | means 1:52.5 and 1:52.4 (sessions 5.18, 5.19; game lap times), 1:52.5 and 1:52.4 in paired run 7 (the driver's lap-change clock); 40 of 40 clean flying laps on this model (variants 5.24 and 5.25 also clean) |
| Lap noise | 5.19 laps 2 to 10: standard deviation 0.22 s, so a 9-lap mean carries about 0.07 s of noise and a difference of two sessions about 0.10 s; the means of 5.18 and 5.19 differ by 0.03 s |
| Milestones | M1 1:55.0 met on lap time (tracking gate not met); **M2 1:52.6 met**; **M3 1:50.8 open**; **M4 1:48.5 open** (the game's AI 1:46.9 to 1:48.6 on this car) |
| Promotion | passed against `designed` (paired runs 4, 7) and `horizon` (paired run 6, with `optimum-g100w`) |
| Open plan G gates | tracking RMS 0.4 m* (0.50 m, spread over seven corners); ladder prediction within 0.5 s* (the plan predicts 6 to 8 s faster than driven: FAIL) |
| Since 5.19, no gain | 1.0625 and 1.075 global factor: off at x -537 on lap 1; later braking from the book (5.21): off at x -1004 on a turning approach; two-way and part-throttle learning (5.14, 5.23): clean, slower; ff 1.75 (5.24) no gain; wide 0.7 (5.25) no change; tracker bandwidth 3.2 (5.26) oscillates, off at lap 9 |

**Why the plateau, in one line:** the speed plan (`v_lam`, one fitted scalar per 250 m of the book's grip) is not a model of the car, so the
work since 5.19 has bisected global knobs, each stopped by the single worst corner, and none of them touched the gearbox, the brake pedal the
pedal law actually uses, or the tyres' temperature.

## 1. Review of the draft and of revision 1

### 1.1 Kept from the draft

The order (tools, offline diagnostics, a measured car model, a re-solved plan, new controls off by default, one-mechanism game screens, ladder,
promotion), the stop list on global knobs and in-run learning, the corner catalogue as a reporting frame only, the measured model C1 that
replaces C0's per-section scalar, the braking-feasibility guard for the x -537 failure type, the gate rules, and the setup memo for the user.

### 1.2 Pre-checks (session 5.19, flying laps 1 to 10, `full_20261209_185921.csv`; game files; code; read 2026-12-09)

| Check | Result | Consequence |
|---|---|---|
| P0a gear at the speed minima | 5.19 lap 3 (minimum m/s, gear, rpm, x): (32, 3, 4457, -733), (44, 3, 6193, -884), (34, **4**, 3890, -1021), (20, 2, 3631, -1182), (34, **4**, 3906, -536), (26, 3, 3606, -488), (20, 2, 3597, 24), (26, **4**, 2969, 627), (30, 2, 5309, 558), (22, 2, 3954, 60) | exits start at 3000 to 4000 rpm in most corners |
| P0b the AI at the same corners | `ai_imola_mc12.csv` carries gear and rpm. AI laps 1 and 2 (m/s, gear, rpm, x): (32, 2, 5700, -725), (33, 2, 5900, -1000), (21, **1**, 5190, -1182), (34, 2, 6100, -593), (29, 2, 5180, -480), (26, **1**, 6500 to 6700, 24), (27, 2, 4800, 627), (29, 2, 5080, 588), (24, **1**, 5880, 72). The AI is one or two gears lower at every minimum, at 4800 to 6700 rpm, and uses 1st in three corners. Caveat: the AI's physics is simplified (its metrics are not comparable), but gear choice per corner is a fair aggregate | **H1 confirmed in kind** |
| P0c engine and gearing | torque (Nm) 470 at 3000 rpm, 576 at 3600, 612 at 3900, 640 at 4500, 650 at 5000, 655 at 5500, 648 at 6000, 605 at 7000; ratios with final drive 9.06, 6.41, 4.99, 4.13, 3.59, 3.26; limit 7400. At 26 m/s torque x ratio: 4th 1922, 3rd 2867 (+49 %), 2nd 4113 (+114 %), 1st 5615 (+192 %, 6500 rpm) | the exits use half or less of the drive the gearbox offers (traction cap unchecked) |
| P0d the chooser (`--gear-opt`, `gtr2-drive-lap.py`) | it picks the best gear **for the speed now**, not for the corner ahead; **no shift at all while the lateral acceleration is 8 m/s^2 or more** (`abs(accel[0])`, local x = lateral); while braking it downshifts only when the lower gear's rpm is at most 0.85 x 7400 = 6290 and 0.5 s after the last shift; while accelerating it waits `--gear-cooldown` 1.5 s and needs 1.25 x thrust (`--gear-down-hyst`); never into 1st above 8 m/s (`--gear-first-max`) | the cause is in shared code; plan H fixes it inside `optimum` only |
| P0e what the car does (5.19, 10 laps) | 157 upshifts and 157 downshifts (31 shifts a lap). 72 downshifts with the brake on, **85 (8.5 a lap) at full throttle** (median duty 1.00), median 1.1 s after the corner minimum, mostly 4>3 (34) and 3>2 (41), at a median 31 m/s and lateral 7.5 m/s^2 (the moment the lateral drops under 8). The car brakes in a high gear, holds it through the corner, and changes down during the exit, under full throttle | **H1's mechanism:** a wrong gear through the minimum plus a shift gap in the exit |
| P0f shift cost and the blip | the gear reads 0 for 0.11 s on every shift (median, both directions); the `.hdc`: `SemiAutomatic=0` (the player works throttle and clutch), `UpshiftDelay` and `DownshiftDelay` 0.10, `DownshiftClutchTime` 0.20, `DownshiftBlipThrottle` 0.50 (used only when the game blips). In 5.19's braking downshifts the game's throttle stays 0 (no blip) and the clutch 0; the rear wheels slow to 0.76 to 0.93 x the ground speed against 1.07 when cruising (a rear slip of about -0.15 to -0.3) | downshifts in braking need a blip (C1); an automatic blip is an aid (the profile's "Force Physics" list names auto-blip) and stays off |
| P0g brake command | commanded brake never above 0.88 (p99 0.77); the game's value follows it with the rack lag (0.1 to 0.3: 0.32; 0.3 to 0.5: 0.54; 0.5 to 0.7: 0.67; 0.7 to 0.9: 0.79); `pos_brake` = `g_brake`. Brake pressure in the `.hdc` default: setting 20 of (0.80, 0.01) = 1.00, the maximum | the mapping is linear; **optimum's logs never reach full pedal**; 9.6 to 9.9 m/s^2 at 0.60 to 0.63 pedal and 61 m/s is consistent with a linear brake plus drag (D3 separates them) |
| P0h throttle | `g_throttle` / `cmd_duty` median 1.00 | linear |
| P0i exits against the plan | 0 to 4 s after each minimum (laps 2 to 10): full throttle 80 % of the time; the plan (`v_lam` x 1.05) is above the speed by a median 3.9 m/s (p10 1.3); **part throttle 19 % of the exit time, only 23 % of it within 1 m/s of the plan** | faster exits will meet the plan in places (E1b); most exit part throttle is not the plan: a supervisor or the pedal law's feedback (H6, D14) |
| P0j tyre temperatures (median per lap, Celsius, laps 0 to 10) | LF 36 54 60 61 61 62 62 62 62 62 64; RF 39 57 64 66 66 67 67 67 67 67 68; LR 47 70 76 78 79 80 80 80 81 81 82; RR 48 71 80 82 83 83 84 84 84 85 85 | fronts 20 C under the rears all session: H5 plausible |
| P0k wheel rotation | `rot_lr` is negative forwards; abs(rot) x 0.355 m is about 1.07 x the speed when cruising at 30 m/s | T3 fits the effective radius per axle, not the tyre file's value |
| P0l rev limiter | rpm over 7300 on 1.2 % of flying-lap time, but the rpm read during a shift's neutral flares to 7431 | D2 measures limiter time without the neutral reads |
| P0m the plant | `horizon`'s plant (`horizon/plant.py`) picks a gear from the speed, has no shifts and no wheel rotation: it cannot test a blip, a wheel lock or wheelspin | the offline checks of C1, C3, C4 use a replay harness (T7) and short calibration sessions (X cards), not the plant |
| P0n stop rule | `--stop-after-offtracks N` stops after N track-limit events of 0.06 s or more; 5.16 ran on after its one off-track ("one off-track allowed") | T6 finds the value that stops at the first one |
| P0o setup defaults (`.hdc`) | rear brake setting 58; differential power setting 8 (0.40), coast 10 (0.50), preload setting 1; the session's own setup file may differ | R7 reads the setup in use (read only) |

### 1.3 Changes against the draft

| Draft | Plan H | Why |
|---|---|---|
| H1 to H5 of equal standing, phase D decides | **H1 leads**: the gear cards are the critical path and E1 the first game screen | P0a to P0f |
| H1: the chooser never downshifts under braking | the mechanism: the chooser picks the gear for the speed now and never shifts while the lateral acceleration is 8 m/s^2 or more, so the car brakes and turns in a high gear and downshifts on the exit under full throttle, 8.5 times a lap | P0d, P0e |
| H2: the brakes lock at full pedal, or the pedal mapping is non-linear | **the pedal law asks for 0.6 to 0.8 and never more than 0.88; the car's braking limit is unmeasured in optimum's logs**; D3 adds case (d) "unmeasured", answered by older full-pedal logs and, if none, a calibration session (X2) | P0g |
| the book is too high at low speed | the book's drive acceleration against the measured (5.19, full throttle, per 10 m/s band) is **too high below 40 m/s (10.1 against 6.6 at 20 to 30, 6.6 against 6.0 at 30 to 40) and too low above 40 (4.4 against 4.9, 3.0 against 3.5, 1.4 against 2.6 m/s^2 at 40 to 70)**: the low end is gear choice and traction, the high end drag or the torque curve; M2 fits both | plan G ledger, "Later braking, offline check" |
| plant oracles for the blip, threshold braking and traction | replay harness (T7) plus short calibration sessions (X1 to X3) | P0m |
| none | **H6** supervisors and the pedal law's feedback cost time on exits (D14); **H7** loop rate (D11); **H8** corner minimums at the chicanes (D1) | P0i; 5.26; P0b |
| "the user's rule: 10 of 10 clean, mean 0.1 s under the base" | the user's rule of 10 clean laps in a row belongs to learning-and-trial events; plan H's screen rule is its own, with the noise stated (section 3.2) | plan G section 7; P0 lap noise |
| E1 = C1 + C2, E2 = C3 + C7 under "one variable" | "**one mechanism per screen**": a planned downshift needs its blip; threshold braking needs its guard | the parts are not useful alone |
| C1 and C2 change the shared gear logic | every gear and blip change is an `--optimum-*` option, off by default, inside the `optimum` branch; `designed` and `horizon` untouched (R6 offers them later) | plan G rule |

### 1.4 Revision 2: the review of revision 1 (2026-12-09)

**Fixes (revision 1 was wrong or inconsistent):**

1. The gear mechanism: revision 1 said hard braking is blocked above 8 m/s^2 of deceleration. The 8 m/s^2 test is on the **lateral**
   acceleration (`telemetry.py`: local x is lateral). Braking downshifts do happen (72 of 157); the loss is the gear chosen for the speed now
   and the ban on shifting in a corner (P0d, P0e).
2. D2's decision rule used D1's target corners, but the order ran D2 before D1. D1 now runs first (it is cheap); both are day-one cards.
3. Base pace: "50 of 50 clean" counted 5.25, a variant. It is 40 of 40 on the base model.
4. The pass rule was attributed to the user; it is plan H's own and now states its noise and an inconclusive band (section 3.2).
5. C1, C3 and C4 were to pass "on the plant"; the plant has no gears, shifts or wheel rotation (P0m). Their offline checks are replays (T7);
   what a replay cannot show is calibrated in short sessions that never count as evaluation (X1 to X3).
6. T6: the stop counts events of 0.06 s or more, and 5.16 ran on by design ("one off-track allowed"); T6 finds the value that stops at the first.
7. E1 and E2 each combine two cards: the rule is now "one mechanism per screen", stated with its reason.

**Gaps closed:**

1. The blip: the game does not blip (`SemiAutomatic=0`, game throttle 0 during braking downshifts), and the rear wheels slow by 15 to 30 percent
   at each braking downshift (P0f). C1 starts from the `.hdc`'s own 0.50 blip throttle and is calibrated in X1. A blip while braking is
   heel-and-toe: brake and throttle at once. The pedal law today never commands both (`duty, brake = max(0, u), max(0, -u)`); C1 adds the
   blip as a separate throttle command during the shift. **The user allowed heel-and-toe on 2026-12-09.**
2. 1st gear: the AI uses 1st in three corners at 21 to 26 m/s; `--gear-first-max 8` forbids it. P2 and C2 consider 1st, with the traction
   check of D4 and the governor C4.
3. Shift count and timing: 31 shifts a lap at about 0.11 s neutral each, plus 0.2 s clutch time on downshifts. A gear plan minimises shifts
   in the exits (no downshift after a minimum) as well as choosing the gear.
4. **The gear for the corner ahead** (new card C2a) needs no M2 or P2: in braking, the target is the best gear at the plan's next minimum,
   reached one gear at a time as soon as the lower gear's rpm allows. This shortens the critical path to E1 by the M2 and P2 cards; P2's full
   gear plan (C2b) refines it later.
5. The plan caps exits once they are faster: today the plan is 3.9 m/s above the exit speed (median, p10 1.3). After E1, `v_lam` (whose low
   exit-section values partly encode the gear deficit) will hold the car back in places. New card E1b: re-fit C0 on E1's logs with the existing
   `gtr2-optimum-plan.py --files` and screen it, as an interim before M6. (Per-section lambda is plan G's development calibration (plan G G12);
   M6 removes it.)
6. Exit part throttle: 19 percent of exit time, mostly not at the plan (P0i). D14 attributes it per supervisor; that is H6's evidence.
7. Braking while turning: 5.21 failed on a turning approach. C3's threshold and C7's guard use the combined (friction-ellipse) limit along the
   approach's curvature, not the straight-line deceleration.
8. Attribution: a screen's gain must appear in the corners its mechanism acts on (R1's per-corner ledger); a gain elsewhere is noise or another
   cause, and the screen is "inconclusive" until a repeat shows it.
9. A **D-review** checkpoint (card D15) after phase D: one table of findings, the lever per target corner with its estimated gain, the build order.
10. Session budget: ABBA once per block of passed screens (after E2, after E4) on the cumulative model, not after every screen.
11. Tests: each new module (gear-ahead chooser, blip, brake guard, traction governor) gets an offline unit test on synthetic data and a replay
    check on logged laps; `test_nav_guards.py` must still pass (shared driver file).

**New ideas adopted:**

1. C2a, the gear for the corner ahead (gap 4).
2. T7, a replay harness: the new decision functions run on a logged lap's telemetry, offline, and report where they would act (shift, blip,
   guard, traction cut) against what the car did. One tool for every C card's offline check.
3. X cards: short calibration sessions with a stop condition (blip rpm match, lock onset per speed, rear peak slip), run as exploration
   (`gtr2-explore.py`), never evaluation.
4. The AI's gear per corner as P2's sanity check: the plan agrees with the AI's gear at each minimum within one gear, or prints why.
5. H8: the AI's minimums at x 24, x -480 and x 72 are 2 to 6 m/s faster than ours (26 against 19.9, 29 against 25.5, 24 against 22.1),
   with the simplified-physics caveat; D1 decides whether minimum speed (path, margins, lambda) is a lever there.
6. Setup memo items now concrete (R7): gearing for the slow exits, rear brake setting, differential power, coast and preload, front tyre
   warm-up; brake pressure is already at its maximum. The user decides; the agent changes no setup.

**Considered and not adopted:**

- A quick screen with the existing gear options (`--gear-cooldown 0.5`, a lower `--gear-down-hyst`): the main block is the lateral ban and
  the choice for the speed now, neither of which those options change; the hunting that made the cooldown 1.5 s (28 Nov) would return.
- Raising the shared chooser's lateral limit: it changes `designed` and `horizon`, and a downshift in a corner without a blip locks the rear
  (the code comment records a spin at (-512, -401)).
- The game's automatic blip: an aid (rule: Simulation mode, no aids).

## 2. Hypotheses (each with a check before any build)

| # | Hypothesis | Evidence | Check | Estimated gain if true |
|---|---|---|---|---|
| H1 | **Exits are gear-limited**: the chooser picks the gear for the speed now and does not shift in a corner, so the car takes the minimum one or two gears high (3000 to 4000 rpm) and downshifts in the exit under full throttle, 8.5 times a lap | P0a to P0f | D2 | 0.8 to 1.5 s |
| H2 | **Braking is short of the car's limit**: the pedal law follows a plan that brakes at 9 to 10 m/s^2 with 0.6 to 0.8 pedal, and a later, harder stop cannot be executed by plan-following feedback (5.21) | P0g; plan G ledger "Braking at x -537"; 5.21 | D3 | 0.5 to 1.5 s, and room above 1.05 |
| H3 | **Rear wheelspin on exits** wastes traction (no traction control; the slip governor watches lateral grip only); likelier once H1 puts lower gears and 1st in | none yet | D4 | 0.2 to 0.8 s |
| H4 | **The steering feedforward lacks the understeer term**: one multiplier (1.6) on L x curvature; RMS 0.50 m with a one-sided bias of 0.4 to 0.5 m at 1000 to 1750 m | 5.24, 5.25 | D6 | 0.3 to 0.8 s and line room |
| H5 | **Cold fronts** (60 to 67 C against the rears' 80 to 85 C) cost front grip and add understeer | P0j; plan G G7 | D5 | 0 to 1 s |
| H6 | **Supervisors and the pedal law's feedback cost time on exits**: 19 % of exit time at part throttle, mostly not at the plan | P0i; 5.12 to 5.18 (slip governor 0.6 to 0.40 was worth 1.7 s) | D14 | 0.2 to 1 s |
| H7 | **Loop rate**: tracker and pedal law tuned at 100 Hz run at about 45 Hz with jitter | 5.26 | D11 | enables H4's gain; prevents oscillation |
| H8 | **Corner minimums at the chicanes are low**: the AI is 2 to 6 m/s faster at three minimums | P0b (simplified-physics caveat) | D1 | 0.3 to 1 s |

The estimates overlap and are not additive. H1 and H2 together, if both hold, are the path to M3.

## 3. How to work (plan G section 14 applies; additions here)

1. **Diagnose before building.** Phase D runs on existing logs first. Each D card ends with a decision that says which build cards go ahead, in
   which order, and which are dropped; the decision is written in the card's row in `docs/current-mission.md` and its table in section 14.
   D15 (the D-review) closes the phase.
2. **One mechanism per game screen** against the same day's base `optimum-g160s40` (E0). 10 flying laps; stop at the first off-track (T6's
   value); **early stop** when laps 2 to 5 average 0.5 s or more slower than the base. **Judged on laps 2 to 10** (lap 1 must be clean, its
   time is reported apart). **Pass:** every lap clean, the mean at least 0.1 s under the base **and** the difference at least twice its
   standard error (from both sessions' lap spreads, about 0.10 s today), **and** the gain shows in the corners the mechanism acts on (R1).
   **Inconclusive** (faster, but under two standard errors or not where the mechanism acts): one repeat decides on the pooled 18 laps.
   **Fail:** an off-track, or not faster. A pass is repeated once; passed screens are confirmed together by an ABBA block at the end of each
   block (after E2, after E4) before they join the saved model.
3. **Stop list (until card M6 passes):** no global speed-factor bisection, no scalar tuning of `--optimum-ff`, `--optimum-slip`, `--optimum-wide`
   or `--optimum-wn`, no in-run learning. These made the plateau. (If M6 is blocked, section 12 allows a guarded ladder after E2.)
4. **Never read a log into the conversation.** Every D card is a subcommand of `scripts/gtr2-optimum-diag.py` (T1) printing at most about 60 lines.
5. **Rules unchanged:** Simulation mode, aids off (the game's automatic blip included); human-like input models unchanged (rates and lags of
   steering and pedals); track limits by geometry; the AI's path never used (its lap only as aggregates per corner: times, speeds, gears);
   no per-place constants, speed zones or stored maps between events; lap times m:ss.s and game lap times for every comparison; temperatures
   in Celsius; CRLF care in `gtr2-drive-lap.py` (edit bytewise); `python -I`; commit each card with its changelog; **never push without a new
   push request from the user**.
6. **Ask the user before** any change to the game's controller
   or graphics settings, the car setup, the fuel load, or the out-lap routine; anything that changes `designed` or `horizon` by default.
   **Answered:** heel-and-toe (brake and throttle at once, for C1's blip while braking) is allowed (user, 2026-12-09).
7. **Two tries, then blocked:** a card that fails twice is marked blocked with its evidence; the next card in priority continues.
8. **Session procedure** (each game session, evaluation or calibration):
   1. register the row in `docs/current-mission.md` (session H.n or X.n, card, model, the one mechanism);
   2. run through `gtr2-explore.py --kind none --laps 10 --offtracks <T6 value> --extra="..." --run` (the launcher is used inside; never
      `GTR2.exe`); X sessions use the exploration kinds with their own stop condition;
   3. one monitor per session that ends with the session; none left over from earlier sessions;
   4. after the session: `git checkout -- UserData ReplayData` in the game folder;
   5. lap times with `gtr2-optimum-diag.py laps`, the corner ledger with `ledger` (R1), the mechanism check of the card (did the planned gear,
      the blip, the threshold, the guard happen);
   6. record pass, inconclusive or fail, the decision and the log names; commit `docs:` and the changelog.
9. **X sessions** (calibration) never count as evaluation, use the shortest run that measures the quantity, and stop on their own condition.

## 4. Order

```
T1 T2 T3 T6 T7 ──> D1 ──> D2 (H1) ──> C2a + C1 ──────────────────────> X1 (blip) ──> E0, E1 ──> E1b (C0 re-fit)
                   D3 (H2) ──> M1 ──> C3 + C7 ──> X2 (lock onset) ──> E2 ──> ABBA block 1
                   D4 (H3, on E1's logs) ──> C4 ──> X3 ──> E3
                   D6, D11 (H4, H7) ──> M5 ──> C5 (C6, C10) ──> E4 ──> ABBA block 2
                   D5, D13 (H5) ──> M4 ──> C8 (ask) ──> E6
                   D14 (H6) ──> C12 ──> E8
                   D7, D8, D9, D10, D12 ──> D15 (D-review)
                   M2, M3 ──> M6 ──> P1, P2 (C2b), P3, P7 ──> E5, E7 ──> L1 ──> L2 ──> L3
```

- **Critical path to M3:** T1, T2, T7, D1, D2, C2a, C1, X1, E0, E1, E1b; then D3, M1, C3, C7, X2,
  E2. Neither E1 nor E2 needs M6: they run on `v_lam` x 1.05 (E1b re-fitted).
- **Day one (offline):** T1, T2, T3, T6, T7, D1, D2, D10, D14. **Day two:** C2a, C1 with unit tests and replay; D3; D15 draft. **Day three
  (game):** X1, E0, E1 (and its repeat).
- E cards are ordered by D15's table until P7 exists, then by P7.

## 5. Phase T: tools (offline)

| Card | Do | Done when | Commit |
|---|---|---|---|
| T1 | `scripts/gtr2-optimum-diag.py`: one read-only script; subcommands per D card plus `laps` (game lap times per flying lap from a full log, the method of plan G's sessions, now in the repository); reads full, signal and optimum logs by name or `--latest N`; `--laps 2-10`; fixed-width tables of at most about 60 lines; `--csv FILE`. Shared helpers: lap split, projection onto `optimum_path.npz` (distance s), corner catalogue (T2), slip ratio (T3), shift events (gear 0 reads joined into one shift), the AI lap reader (aggregates) | `--help` lists the subcommands; `laps` reproduces plan G's recorded lap times of 5.18 and 5.19 exactly; each subcommand runs on 5.19 in under 30 s; a unit test on a synthetic three-lap log | `improve:` |
| T2 | **Corner catalogue** (reporting only, never a control input): corners from the speed minima of `v_lam` x 1.05 on `optimum_path.npz` (a minimum 5 m/s or more under both neighbouring maxima); per corner the braking start (the plan's peak before), the minimum, the exit end (next peak or +250 m); named by the minimum's distance (C0475, C1175 ...) and printed with x, z. The known clusters x -537 z -428, x -897 z 155 and x -1004 z -303 are tagged; chicanes keep both minimums | 9 to 14 corners on Imola; the same IDs from two exports | `improve:` |
| T3 | **Slip ratio:** kappa = (abs(rot) x r_eff - u_wheel) / max(u_wheel, 5), u_wheel the wheel's longitudinal ground speed from body velocity and yaw rate; r_eff per axle fitted on cruising samples (throttle 0.2 to 0.6, brake 0, steering small, 25 to 60 m/s) so the median kappa there is 0 | the fit prints r_eff per axle; median kappa on held-out cruising samples within 0.01; sign convention in the docstring | `improve:` |
| T4 | **Clock check:** game lap times (`laps`) against the driver's lap-change clock (`RESULT` line of the drive log) for 5.18, 5.19 and paired run 7's sessions | offset and spread recorded; game lap times are plan H's comparison | `docs:` |
| T5 | **Theoretical best:** sum of the best per-corner times (T2 segments) over a session's flying laps, against its best and mean lap | prints for 5.18, 5.19, 5.25 | `improve:` |
| T6 | **Off-track stop rule:** how `gtr2-explore.py` passes `--offtracks` to `--stop-after-offtracks` (events of 0.06 s or more) and why 5.16 ran on after one; the value that stops at the first | the rule written in `docs/lap-session-monitoring.md`; section 3.8 uses that value | `docs:` (or `fix:` if code and help disagree) |
| T7 | **Replay harness:** the decision functions of the C cards (gear ahead, blip timing, brake point and guard, traction cut) written as pure functions of the telemetry and the plan, run over a logged lap; prints per corner where each would act against what the car did | on 5.19 the harness reproduces the logged gear at 95 percent of samples when fed the current chooser's rule (a self-check), and runs a lap in under 10 s | `improve:` |

## 6. Phase D: diagnostics (offline; sessions 5.15, 5.17, 5.18, 5.19, 5.25, `ai_imola_mc12.csv`, older full-pedal logs where named)

### D1 Corner ledger against the AI and the plan (runs first)

- Per corner (T2): time from braking start to exit end; braking start; peak and mean deceleration; minimum speed and where; throttle-on point
  (first sample after the minimum with throttle over 0.9); exit speed; gear and rpm at the minimum and at throttle-on; lateral sweep of the car
  centre across the road (plan G I1).
- Three columns: `optimum` (median of 5.18 and 5.19 flying laps), the AI (aggregates: time, speeds, gear, rpm), the plan (`v_lam` x 1.05).
- **Decision:** the five corners losing most to the AI are the targets of every later card; print which phase (braking, minimum, exit) carries
  most of each loss. Exit-heavy: H1 and H3 lead. Braking-heavy: H2 leads. Minimum-heavy (H8): P3, P4 and the lambda of those sections lead.

### D2 Gear audit (H1)

- Per corner: gear and rpm at the minimum and at throttle-on; torque x ratio of the gear in use against the best gear at that speed (from
  `cargears.py`; best = most torque x ratio with rpm at most 0.95 x limit, 1st included); the AI's gear there; every shift classified
  (braking, coasting, full throttle; up or down) with the time from the minimum; time spent in a gear 15 percent or more short of the best;
  the rule that held each late downshift (lateral 8 m/s^2, 0.85 x limit, cooldown, thrust margin, `--gear-first-max`); limiter time without the
  neutral reads; an estimate of the time each corner loses to the gear (the measured acceleration in the gear used against the best gear's,
  capped by D4's traction estimate, integrated to the exit end).
- **Decision:** H1 holds if two or more target corners run their exit for more than 1 s in a gear giving 15 percent or more less torque x
  ratio than the best gear, or the full-throttle downshifts exceed 4 a lap. Then C2a, C1, X1, E1 lead. If not, C1 and C2 are dropped with the
  table as the reason and H2 leads.

### D3 Brake audit (H2)

- Every braking zone: commanded pedal, `g_brake`, deceleration (body acceleration with the book's drag removed), front and rear slip ratio (T3),
  lateral acceleration (braking while turning), brake temperatures if logged (Celsius).
- Tables: deceleration against `g_brake` in 0.1 bins and 10 m/s bands, straight and turning approaches apart; the share of samples with a front
  or rear slip ratio under -0.15 per bin; the pedal the pedal law asked for against the plan's demand per zone; the downshift-induced rear slip
  of P0f per zone.
- Sources: optimum's sessions (pedal up to 0.88) **and** logs that reached full pedal (`designed` sessions and the logs behind plan G's
  `carbook.BRAKE_SCALE` calibration, which measured 11.1 m/s^2 at full pedal); name them in the card's row.
- **Decision** (write which case holds):
  - (a) **lock:** deceleration peaks below `g_brake` 1.0 and flattens or falls above it with slip past the tyre's peak: the threshold pedal per
    band; M1, C3, C7, X2 confirm, E2 with high priority.
  - (b) **pedal mapping:** `g_brake` not linear in the command: ask the user before any controller-file change (P0g makes this unlikely).
  - (c) **torque limit:** deceleration linear to about 11.1 m/s^2 at 1.0 with no lock: the threshold is full pedal; C3 keeps the fast
    application and C7 the guard; expected gain 0.3 to 0.8 s.
  - (d) **unmeasured above 0.88:** no log reaches full pedal on this car in a straight line: M1 uses the linear part and marks the top unknown;
    X2 measures it.

### D4 Traction audit (H3)

- On exits (throttle over 0.9 after a minimum): rear slip ratio median, p90, p99 per corner and gear; share of exit time past the rear tyre's
  longitudinal peak slip (`LongPeak` at the wheel's load, from the car book) by 0.05 or more; acceleration against slip ratio.
- **Projection for H1:** at each exit, the rear axle's longitudinal grip at the logged load and lateral acceleration (friction ellipse) against
  the drive force of the best gear (1st included): where the lower gear would exceed the grip, C4 comes with C2a there.
- **Decision:** H3 holds if a target corner spends over 20 percent of its exit past peak slip by 0.05 now, or the projection says the best gear
  exceeds the grip at two or more target corners. Then C4 with or before E1 (C2a may cap the gear at those corners until C4 passes). Otherwise
  D4 is re-run on E1's logs.

### D5 Tyre and brake temperatures (H5)

- Per lap and tyre: median temperature (Celsius), out lap and flying laps 1 to 10, sessions 5.18 and 5.19; brakes if logged.
- The book's grip factor at those temperatures from the `.tyr` temperature parameters (plan G G7 open item; write the formula used).
- **Decision:** H5 holds if the fronts stay 15 C or more under the tyre's optimum on laps 2 to 6 and the book's factor there costs 2 percent or
  more of front grip. Then M4, C8 (ask the user first), E6. A front that never warms is also a setup memo item (R7).

### D6 Tracking audit (H4)

- Lateral error per corner and phase (entry: braking start to turn-in; mid: turn-in to minimum + 20 m; exit): bias signed to the inside or
  outside, RMS, p95; feedforward share of the steering; wide-lift events per corner.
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
  degrees per full command); whether any corner needs more than the reachable angle (D6's slow-corner peaks). Throttle and brake: P0g, P0h.
- Read the controller file's steering range and sensitivity keys (read only).
- **Decision:** a non-linear mapping or an unreached range is taken to the user; no change without them.

### D10 Coordinates

- Every plan lookup in `optimum` mode must use the optimum path's own distance: the pedal law, the slip governor's release, the wide lift, the
  learning sections, `--plan-file` (indexed by AIW distance in `designed` mode; plan G 4.7 left the mapping on a path up to 7.7 m off the AIW
  line open), and C2a's "next minimum". Print the largest difference between the two distances over a lap and where.
- **Decision:** any lookup on the wrong coordinate is fixed (`fix:`) before any E card.

### D11 Loop timing (H7)

- The driver's loop runs at the telemetry rate (median 22 ms, p99 28 ms), not the 100 Hz the tracker and pedal law were tuned for. Re-run the
  plant's tracker and braking oracles (plan G 2j) at 22 ms steps with 28 ms jitter and the measured input delays.
- **Decision:** if an oracle degrades by more than 50 percent, C10 (retune for 45 Hz) comes before C5 and C6. Record whether the shared-memory
  rate follows the game's frame rate (if so, a higher frame rate is a control-rate lever: a graphics change, ask the user).

### D12 Kerbs and surfaces

- Every kerb strike: speed lost, lateral error after it, time cost per lap.
- **Decision:** a strike costing over 0.1 s a lap gets a kerb cost in the path solver (P5); kerb contact stays allowed (user rule).

### D13 Out lap and first flying lap

- Tyre temperatures at the start of flying lap 1; lap 1 against laps 2 to 6 per corner.
- **Decision:** feeds C8 and C11; screens are judged on laps 2 to 10 (section 3.2).

### D14 Supervisor and exit-throttle audit (H6)

- First establish which supervisors act in `optimum-g160s40` mode (read the code path: slip governor, wide lift, hand-backs to `designed`, the
  base driver's throttle hold and dyn cuts, the pedal law's own feedback and rack rate).
- Per corner and lap: the exit part-throttle time (P0i: 19 percent of exit time) split by cause; slip governor caps; wide lifts; hand-backs
  and their duration; speed lost in each against the same corner's best lap.
- **Decision:** a cause costing 0.1 s or more a lap at a target corner gets C12: a slide that is real is the plan's speed there (H2, M6); a
  false trigger is the trigger's measure. Never a raised threshold as the fix (stop list).

### D15 D-review (closes phase D)

- One table: per target corner, the hypotheses that hold there, the estimated gain of each lever (from D2, D3, D4, D14 and D1's phase split),
  the build order, the dropped cards and why. Written into section 14.2 and summarised in the mission row.
- If the user's working mode at the time asks for a review point, show it to the user; otherwise continue by the table.

## 7. Phase M: the car book from measurements

| Card | Do | Unlocked by | Done when | Commit |
|---|---|---|---|---|
| M1 | **Brake model:** deceleration against `g_brake` and speed from D3 (and X2); the threshold pedal per band (case a), or full pedal (case c), or the linear part with the top unknown (case d); lock slip per axle; the combined limit while turning; `carbook.brake_map()`; the g-g-v `ax_brake` from it. `BRAKE_SCALE` kept behind a flag for comparison | D3 | the map reproduces D3's bins within 0.5 m/s^2; old plans still build | `improve:` |
| M2 | **Drive model per gear:** wheel force = torque(rpm) x ratio x efficiency / r_eff (efficiency fitted, start 0.82), capped by the rear tyres' longitudinal grip less the lateral use (friction ellipse, rear axle share), drag fitted from coasting and full-throttle straights (fixes the book's low value above 40 m/s), shift loss per shift (0.11 s neutral, 0.2 s downshift clutch time, speed lost, from the logs) | D2, D4, D7 | full-throttle acceleration per band and gear within 10 percent of D7 on held-out laps, at every band 20 to 70 m/s | `improve:` |
| M3 | **Lateral envelope per band** from D7 where the logs reach the limit; above that the book, stated | D7 | within 5 percent of D7's p99.5 where reached | `improve:` |
| M4 | **Temperature factor per axle** from the `.tyr` (D5's formula), fed the logged temperatures per lap | D5 (H5) | grip factor per axle per lap printed for 5.19 | `improve:` |
| M5 | **Handling model:** `carbook.steer_ff(v, kappa, ay)` = L kappa + K(v) ay (+ a rear slip term if D6 shows it) | D6 (H4) | on held-out steady-state samples, RMS error of the predicted road-wheel angle under half that of 1.6 x L kappa | `improve:` |
| M6 | **Calibration C1 (replaces C0's lambda):** the plan from M1 to M3 (M4, M5 if unlocked), no per-section scalar, predicts optimum's driven laps. Train on the sessions of the gearbox in use (5.15 and 5.17 before E1; E1's sessions after it), test on held-out sessions of the same gearbox | M1 to M3 | lap within 0.5 s and every target corner within 0.2 s on held-out sessions, or the largest corner errors listed and the card blocked | `improve:`, `docs:` |

If M6 passes, the plan is a model of the car; the ladder-prediction gate (plan G section 7) is re-run on it (R5, L1). M6 also removes the
per-section scalar, which brings the model closer to the rule against per-place data (plan G G12).

## 8. Phase P: the plan re-solved

| Card | Do | Unlocked by | Done when | Commit |
|---|---|---|---|---|
| P1 | **Speed profile on the M6 model** for the current path: braking at M1's threshold (combined limit while turning), drive per planned gear (P2), lateral per band (M3); export `optimum_plan_c1.json` and `v_c1` in the npz beside `v_lam` | M6 | predicted lap and per-corner times printed against D1's driven times | `improve:` |
| P2 | **Gear plan** (for C2b): per metre, the gear with most torque x ratio at the planned speed with rpm at most 0.95 x 7400, 1st included where D4's traction estimate allows; hysteresis by distance, not time; downshift points inside the braking zone where the target gear's rpm is at most 0.95 x limit and the rear axle's braking margin covers the engine braking after the blip (M1, X1); no downshift after a minimum; upshift at the torque crossover; the fewest shifts that keep within 3 percent of the best force. Checked against the AI's gear per corner (within one gear, or the reason printed) | M2 (first version: D2, D4) | the plan prints gear per corner; no downshift after a minimum; no planned rpm over 7030 | `improve:` |
| P3 | **Path re-optimised on the M6 model** (stage A with the curvature-rate limit, plan G I2): predicted lap against the current path on the same model; per-corner differences against the AI aggregates. Retests C0's "the path is not the lever", which rested on lambda | M6 (or D1 = minimum-heavy) | both predictions printed; a new path 0.3 s or more faster is exported as `optimum_path_c1.npz` for E7 | `improve:`, `docs:` |
| P4 | **Margin by risk** (plan G I3): per corner, corridor margin from D6's error spread (2 sigma, floor 0.3 m), narrower only where dT/dm is large | D6, P3 | margins per corner with dT/dm | `improve:` |
| P5 | **Kerb cost** where D12 flagged (a weight, not a ban) | D12 | the kerb's use and predicted cost printed | `improve:` |
| P6 | **Mass per lap** from the fuel burn (about 30 kg over 10 laps, plan G G10) | M6 | lap 1 against lap 10 prediction printed | `improve:` |
| P7 | **Sensitivity table** (plan G I4): seconds per 1 percent of lateral grip, per 1 m/s^2 of braking, per 1 m/s^2 of exit acceleration, per corner; orders the E cards | M6 (a first version from `v_lam` after D7) | table printed | `docs:` |

## 9. Phase C: controls (each off by default, an `--optimum-*` option acting in `optimum` mode only; unit test, then replay (T7), then X calibration where the replay cannot show it)

| Card | Option | Do | Unlocked by | Done when (offline) |
|---|---|---|---|---|
| C2a | `--optimum-gear-ahead` | **The gear for the corner ahead:** from the braking start of each corner (the plan's peak before its minimum), the target is the best gear at the plan's next minimum speed (`cargears.best_gear` at that speed, 1st allowed where D4 says the grip holds); downshift one gear at a time as soon as the lower gear's rpm at the current speed is at most 0.92 x limit (each with C1's blip); no shift while the lateral acceleration is over 8 m/s^2 **after** the target is reached; no downshift after the minimum unless the gear is 2 or more short; upshifts by the existing limiter rule; the shared chooser stays in charge on hand-back, in the pit lane and on the out lap | D2 | unit test on synthetic approaches; replay on 5.19: the target gear reached before turn-in at 90 percent of corners where the rpm allows, and the full-throttle downshifts fall from 8.5 to under 1 a lap (replayed) |
| C1 | `--optimum-blip S` (heel-and-toe allowed by the user, 2026-12-09) | **Rev-matched downshift:** at each C2a downshift, a throttle stab while the brake is held, to the rpm the lower gear needs at the current speed: level from the `.hdc`'s `DownshiftBlipThrottle` 0.50, length S (start 0.12 s, about the neutral read), calibrated in X1; input rates unchanged | D2 | unit test of the timing; X1: rpm within 10 percent of the lower gear's at engagement, rear wheel speed not under 0.95 x the cruise ratio (P0f's 0.76 to 0.93 is the before) |
| C2b | `--optimum-gears FILE` | **Planned shifting:** follow P2's gear plan by path distance; guards: no downshift if the lower gear's rpm would exceed 0.97 x limit; the limiter upshift kept; the shared chooser on hand-back | P2 | replay: the planned gear differs from C2a's where P2 says, and nowhere else |
| C3 | `--optimum-brake2` | **Threshold braking:** a braking-point event from M1's map at the measured speed and the approach's curvature (combined limit); until the point the pedal law may not brake for the plan's earlier zone; the pedal goes to the threshold at the rack model's rate; front-lock guard (front slip past peak by 0.05 releases 0.05 to 0.1 pedal, re-applies); the release follows the plan's trail; speed feedback trims only the last 30 percent of the zone. Replaces plan-following feedback in braking (5.21's failure) | D3, M1 | replay: the braking points of 5.19's zones and of 5.21's x -1004 approach; X2: stops from 60 to 25 m/s end within +0.5 m/s at the threshold; a forced lock released within 0.1 s |
| C4 | `--optimum-traction K` | **Traction governor:** throttle reduced while the rear slip ratio exceeds the tyre's peak by K (default 0.05), restored at the pedal model's rate; flying laps only | D4 | replay: where it would cut on 5.19 and E1's logs; X3: slip within peak + 0.08 on a hard exit, acceleration not lower on normal grip |
| C5 | `--optimum-ff-model` | **Steering feedforward from M5** in place of 1.6 x L kappa; `--optimum-ff` then multiplies the model (default 1.0) | M5, D11 | replay: command against steering slope 0.95 to 1.05 across all speed bands |
| C6 | `--optimum-fb-phase` | feedback gains and lookahead per corner phase if D6 shows a phase-specific bias | D6, D11 | plant oracles pass at 22 ms (the plant serves the lateral loop); bias halves on replay |
| C7 | `--optimum-brake-guard` | **Braking-feasibility guard:** on every approach, the distance needed to reach the next corner's planned minimum at M1's threshold under the combined limit (5 percent reserve) against the distance left; brake now when it is not enough. The live protection the x -537 and x -1004 off-tracks lacked (5.13, 5.20, 5.21) | M1 (first version: the measured linear part) | replay of 5.13, 5.20 and 5.21 fires at least 0.5 s before the off-track; on 5.18 and 5.19 fires on no lap |
| C8 | `--optimum-warmup` (**ask the user first**) | out-lap warm-up: hard braking zones and weaving on the straights within the limits; flying laps unchanged | D5, D13 | out lap only; front temperature at the start of flying lap 1 reported |
| C9 | none (analysis) | consistency: each slow lap's cause (D8) fixed at its cause | D8 | a cause per slow lap written |
| C10 | gains | tracker and pedal-law gains retuned for the 22 ms loop | D11 | plant oracles pass at 22 ms with 28 ms jitter |
| C11 | `--optimum-temp` | first-flying-lap speed scale from the measured tyre temperatures (M4), not a constant | M4 | lap-1 plan printed against lap-2 plan |
| C12 | per finding | the cause of each costly supervisor or exit part-throttle action (D14) | D14 | replay shows the action no longer fires where it cost time, and still fires on 5.13, 5.20, 5.26's off-track laps |

Each C card adds its model codename candidate to `scripts/driving_models.json` (unused until its E card passes), its unit test, and its line to
`FEATURES.md`, `CAPABILITIES.md` and `CHANGES.md`; `test_nav_guards.py` still passes after any edit of `gtr2-drive-lap.py`.

## 10. Phase X, E and L: game sessions

### 10.1 X: calibration sessions (never evaluation; shortest run that measures the quantity)

| Card | Measures | How | Stop |
|---|---|---|---|
| X1 | blip: rpm at engagement against the lower gear's, rear wheel speed, for blip lengths 0.08, 0.12, 0.16 s | `optimum-g160s40` with C2a and C1 on, 3 flying laps per length (one session, length changed per lap only if the tool allows; else three short sessions) | a rear slip under -0.3 or a spin |
| X2 | brake threshold: deceleration and slip ratio per pedal level 0.8, 0.9, 1.0, straight approaches only, by speed band | C3 with a capped threshold per session, the guard C7 on | any front slip past peak by 0.1 for 0.2 s, or an off-track |
| X3 | rear peak slip on exits in low gears | C4 in observe mode (logs where it would cut, does not cut), with C2a | a spin or an off-track |

### 10.2 E and L: evaluation screens (one mechanism each; the same day's base first)

**Each game day starts with the base E0:** `optimum-g160s40`, 10 flying laps; all screens that day compare with it.

| Card | Screen | Against | Pass | Then |
|---|---|---|---|---|
| E0 | base (each game day, and after any change to the game folder or setup) | 5.19 | clean; mean of laps 2 to 10 within 0.4 s of 1:52.4 (otherwise record the day's conditions and continue) | n/a |
| E1 | C2a + C1 (gear for the corner ahead with its blip; with C4 if D4 asked for it) | E0 | section 3.2; the mechanism check: full-throttle downshifts under 1 a lap, the target gear at 90 percent of minimums | repeat; becomes `optimum-h1` after ABBA block 1 |
| E1b | C0 re-fitted on E1's logs (`gtr2-optimum-plan.py --files`) in place of 5.19's `v_lam` | E1's model | section 3.2 | repeat |
| E2 | C3 + C7 (threshold braking with its guard), the threshold from D3 and X2 | the model after E1b | section 3.2; achieved deceleration at least 90 percent of M1's threshold in the main zones | repeat; ABBA block 1 (E1, E1b, E2 cumulative against E0) |
| E3 | C4 (traction), if not already in E1 | after E2 | section 3.2 | repeat |
| E4 | C5 (+ C6, C10 if unlocked) | after E3 | section 3.2, and lateral RMS on flying laps under 0.4 m (plan G's tracking gate) | repeat; ABBA block 2 |
| E5 | P1's plan in place of `v_lam` with every passed C card | after E4 | section 3.2, and the lap within 0.5 s of P1's prediction (the ladder-prediction gate on the new model) | repeat |
| E6 | C8 warm-up (if unlocked and allowed) | after E5 | flying lap 1 faster, laps 2 to 6 not slower | repeat |
| E7 | P3's path if exported | after E5 or E6 | as E5 | repeat |
| E8 | C12 fixes (one per screen) | the model at that point | section 3.2 | repeat |
| L1 | **speed ladder on the C1 plan** (grip scale 1.00, 1.025, 1.05 ...), bisection after the first failure, guarded by C7 | the best model | each rung clean and within 0.5 s of prediction | M3 at 1:50.8, then towards M4 |
| L2 | ABBA block: best model against `optimum-g160s40` | | same sign in both pairs, every session clean | model saved (`optimum-h<n>`) |
| L3 | paired promotion against `designed` and `horizon` (`gtr2-paired.py --pairs 2 --laps 10`) | | as plan G | promotion recorded |
| L4 | learning revisited (optional): an in-run margin from the car book (slip angle over the tyre's peak at the measured load) instead of grip readings; upward only where the margin is over 15 percent and the section is not at full throttle | after L1 | learning then trial beats the flat model by 0.1 s | or stays off |

After every screen: R1 (the corner ledger against E0) so each change's effect per corner is on record.

## 11. Phase R: records (continuous)

| Card | Do |
|---|---|
| R1 | after every session: `gtr2-optimum-diag.py ledger` on it; per-corner deltas against the day's E0 into section 14.3 |
| R2 | `docs/current-mission.md`: one row per card and per session (H.n, X.n) |
| R3 | `docs/session-handoff.md` "Now": the card in progress and the next one |
| R4 | `knowledge/topics/optimum-plateau.md`: D-phase findings as facts with sources; summary line in `knowledge/SUMMARY.md` |
| R5 | plan G section 7 gate table: the ladder-prediction gate redefined on the C1 model; the tracking gate kept at 0.4 m |
| R6 | dividends: if C2a/C1 (gears) or C3/C7 (braking) pass, a separate card offers them to `designed`, screened on its own |
| R7 | setup memo (no changes; read the setup file in use, read only): gearing that puts the slow exits in the torque band (D2), rear brake setting from D3's lock axle, differential power, coast and preload from D4, front tyre warm-up from D5 (pressures, camber, ducts), wing from D7's high-speed margin, fuel load; each with P7's (or D15's) predicted effect, for the user to decide. Brake pressure is at its maximum already (P0g) |

## 12. Kill and redirect

| Finding | Then |
|---|---|
| D2 shows the exits are already in the best gear | drop C1, C2a, C2b, X1, E1; H2 leads |
| X1 shows the blip cannot be made safe | C2a without C1: downshifts only where the engine-braking margin allows without a blip (lower gear rpm at most 0.80 x limit, rear braking margin from D3), the rest before the braking zone ends with the brake eased; X1 checks the rear slip; expected gain about half |
| X1 cannot match the rpm within 10 percent | blip length per gear pair from X1's table; if still not, the fallback above |
| D1 puts the loss to the AI at the corner minimums | P3, P4 and those sections' lambda lead; H1 to H3 cards deferred |
| None of H1 to H8 holds | stop after phase D; write D15 and ask the user for direction |
| M6 fails twice | keep `v_lam` (re-fitted per E1b); run E1 to E4 on it; after E2 a guarded ladder on `v_lam` (C7 on) is allowed in place of L1 |
| A C card fails its offline check twice | blocked; the next card in priority continues |
| An E screen goes off at a new place | attribution first (D3, D4, D6, D14 tables on that lap), then one fix; never a speed zone |
| Two E screens in a row fail at x -537, x -897 or x -1004 | C7 must pass on replay of those laps before any further screen |
| E1 passes but exits spin | C4 joins before the repeat |
| The day's E0 is off 5.19 by more than 0.4 s twice | record the conditions (temperatures, fuel, time of day in the game); compare only within days |

## 13. Expected path and budget (estimates; each replaced by a measured number)

| Step | Expected lap (if the hypotheses hold) | Game sessions |
|---|---|---|
| now | 1:52.4 | |
| X1, E1 gears with blip (H1), E1b re-fit | 1:51.0 to 1:51.6 | 4 to 6 |
| X2, E2 braking and guard (H2), ABBA block 1 | 1:50.3 to 1:51.0 (M3 within reach) | 6 to 8 |
| E3 traction, E4 steering, ABBA block 2 | 1:50.0 to 1:50.8 (M3) | 6 to 10 |
| E5 to E7 the C1 plan, path | 1:49.0 to 1:50.0 | 4 to 8 |
| L1 ladder | 1:48.5 to 1:49.5 (towards M4) | 4 to 10 |

A 10-lap session takes about 22 minutes; an early stop saves about half; an X session 5 to 15 minutes. Offline: about two working days to
E1 (T, D1, D2, C2a, C1, T7); one more for D3, M1, C3, C7.

## 14. Results (filled in as cards complete)

### 14.1 Pre-checks (2026-12-09)

Section 1.2.

### 14.2 D tables and the D-review (D15)

(empty)

### 14.3 Per-corner effects of each screen (R1)

(empty)

## 15. Sources

The draft plan H (outside review of commit `8e26766`, 2026-12-09, not committed; its content is merged here). Repository: `docs/current-mission.md`
and `docs/optimum-plan-g-ledger.md` (plan G rows); `docs/optimum-implementation-plan-7.md` (sections 1, 4, 7, 9, 14, 15, G7, G12);
`docs/fourth-model-plan.md` (milestones); `scripts/gtr2_driving/optimum/carbook.py` (`BRAKE_SCALE`, `GGV_GRIP`, `_ggv`), `longitudinal.py`,
`tracker.py`; `scripts/gtr2_driving/cargears.py` (torque curve, ratios); `scripts/gtr2_driving/telemetry.py` (axes of the local acceleration);
`scripts/gtr2_driving/horizon/plant.py` (its gear table); `scripts/gtr2-drive-lap.py` (the `--gear-opt` branch and gear options).
Game files (read only): the MC12's `.hdc` (driveline, brake pressure, differential), the profile's `.PLR` (shift and clutch options).
Logs: `full_20261209_185921.csv` (5.19) and `ai_imola_mc12.csv`.
