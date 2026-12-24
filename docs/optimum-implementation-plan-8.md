# `optimum`, implementation plan H: from the 1:52.4 plateau to M3 and M4 (2026-12-09)

Status: **Closed 2026-12-13 (user): plan H ends without reaching M4.** M3 reached (B_ff19, 1:50.27 mean, H.98); M4 1:48.5 not reached (1.77 s short). H.99 to H.134 tried every remaining controller lever without a pass; about 1.4 s of the gap is full-throttle drive (gearing and power), outside plan H's no-setup rule. The work continues in plan I (`docs/optimum-implementation-plan-9.md`), from B_ff19 as the frozen driver. Record only from here on. (Earlier: the mission document since 2026-12-09, revision 4, 2026-12-10.) The state is kept in `docs/current-mission.md`.
Plan H continues plan G (`docs/optimum-implementation-plan-7.md`). Plan G's passed gates, models, rules and session ledger stand; plan G's
ledger moved to `docs/optimum-plan-g-ledger.md`. Plan H replaces only plan G's open work after session 5.26.
History: a draft from an outside review of the plateau (written from the repository without the logs); revision 1 checked it against the logs
(section 1.2); revision 2 was a review of revision 1 with more log, code and game-file checks (section 1.4); **revision 3 merges a second
outside review (two review notes and a proposed "plan H+", written from the public repository at commit `aa510e4`), each claim checked
against the code and logs before it was taken (section 1.5); revision 4 is a final review with new log checks: the game does not always
receive the commands the driver computed (section 1.6).**

**The agent carrying this plan out reads section 3 (how to work), section 4 (order), then the card in progress in `docs/current-mission.md`.**

## 0. Where things stand

| Item | State |
|---|---|
| Best model (B_ref) | `optimum-g160s40` (`scripts/driving_models.json`): own path, tracker (ff 1.6, bandwidth 2.5), pedal law on `v_lam` x 1.05, wide lift 1.0, slip governor 0.40, no in-run learning; the shared driver's gear chooser (`--gear-opt`); **main loop on the old 20 ms sleep (about 45 Hz)**; **pedals and steering sent by a free-running thread that can read `designed`'s commands in the middle of a loop (P0u)** |
| Its pace | means 1:52.5 and 1:52.4 (sessions 5.18, 5.19; game lap times), 1:52.5 and 1:52.4 in paired run 7 (the driver's lap-change clock); 40 of 40 clean flying laps on this model (variants 5.24 and 5.25 also clean). With independent laps, 0 failures in 40 bounds the per-lap failure rate under about 7 % (one-sided 95 %): clean so far, not proven safe |
| Lap noise | 5.19 laps 2 to 10: standard deviation 0.22 s, so a 9-lap mean carries about 0.07 s of noise and a difference of two sessions about 0.10 s; the means of 5.18 and 5.19 differ by 0.03 s |
| Milestones | M1 1:55.0 met on lap time (tracking gate not met); **M2 1:52.6 met**; **M3 1:50.6 open** (revision 6; was 1:50.8); **M4 1:48.5 open** (the game's AI 1:46.9 to 1:48.6 on this car; a game benchmark, not a real-life time); real-life marks (2004, our car #33 AF Corse MC12; revision 6): **RL1 1:48.202** best race lap, **RL2 1:46.975** qualifying, **RL3 1:45.593** overall pole (Ferrari 550); within 5 s of #33's qualifying (1:51.975) met by H.46's 1:51.74. ( M3 1:50.8 is the 2005 FIA GT overall pole, a Chevrolet Corvette C5-R GT1, plus 5 s; real-life times with car, class and year: `knowledge/topics/real-life-reference-times.md`). The gaps (1.6 s, 3.9 s) are arithmetic, not a forecast |
| Promotion | passed against `designed` (paired runs 4, 7) and `horizon` (paired run 6, with `optimum-g100w`) |
| Open plan G gates | tracking RMS 0.4 m* (0.50 m, spread over seven corners); ladder prediction within 0.5 s* (the plan predicts 6 to 8 s faster than driven: FAIL) |
| Since 5.19, no gain | 1.0625 and 1.075 global factor: off at x -537 on lap 1; later braking from the book (5.21): off at x -1004 on a turning approach; two-way and part-throttle learning (5.14, 5.23): clean, slower; ff 1.75 (5.24) no gain; wide 0.7 (5.25) no change; tracker bandwidth 3.2 (5.26) oscillates, off at lap 9 |

**Why the plateau, in one line:** the speed plan (`v_lam`, one fitted scalar per 250 m of the book's grip) is not a model of the car, so the
work since 5.19 bisected global knobs, each stopped by the single worst corner; and none of it touched the commands the game actually receives,
the loop rate, the tracker's reference, the gearbox, the brake pedal the pedal law actually uses, or the tyres' temperature. This is a working explanation, not a proven single cause.

## 1. Reviews and pre-checks

### 1.1 Kept from the draft

The order (tools, offline diagnostics, a measured car model, a re-solved plan, new controls off by default, one-mechanism game screens, ladder,
promotion), the stop list on global knobs and in-run learning, the corner catalogue as a reporting frame only, the measured model that replaces
C0's per-section scalar, the braking-feasibility guard for the x -537 failure type, and the setup memo for the user.

### 1.2 Pre-checks (session 5.19, flying laps 1 to 10, `full_20261209_185921.csv`; game files; code; read 2026-12-09)

The full log writes each row before the loop computes that tick's commands, so a row's `cmd_*` values are the previous tick's (22 ms); the
shift counts below are not affected.

| Check | Result | Consequence |
|---|---|---|
| P0a gear at the speed minima | 5.19 lap 3 (minimum m/s, gear, rpm, x): (32, 3, 4457, -733), (44, 3, 6193, -884), (34, **4**, 3890, -1021), (20, 2, 3631, -1182), (34, **4**, 3906, -536), (26, 3, 3606, -488), (20, 2, 3597, 24), (26, **4**, 2969, 627), (30, 2, 5309, 558), (22, 2, 3954, 60) | exits start at 3000 to 4000 rpm in most corners |
| P0b the AI at the same corners | `ai_imola_mc12.csv` carries gear and rpm. AI laps 1 and 2 (m/s, gear, rpm, x): (32, 2, 5700, -725), (33, 2, 5900, -1000), (21, **1**, 5190, -1182), (34, 2, 6100, -593), (29, 2, 5180, -480), (26, **1**, 6500 to 6700, 24), (27, 2, 4800, 627), (29, 2, 5080, 588), (24, **1**, 5880, 72). The AI is one or two gears lower at every minimum, at 4800 to 6700 rpm, and uses 1st in three corners. Caveat: the AI's physics is simplified, but gear choice per corner is a fair aggregate | **H1 confirmed in kind** |
| P0c engine and gearing | torque (Nm) 470 at 3000 rpm, 576 at 3600, 612 at 3900, 640 at 4500, 650 at 5000, 655 at 5500, 648 at 6000, 605 at 7000; ratios with final drive 9.06, 6.41, 4.99, 4.13, 3.59, 3.26; limit 7400. At 26 m/s torque x ratio: 4th 1922, 3rd 2867 (+49 %), 2nd 4113 (+114 %), 1st 5615 (+192 %, 6500 rpm) | the exits use half or less of the drive the gearbox offers (traction and shift costs unchecked) |
| P0d the chooser (`--gear-opt`, `gtr2-drive-lap.py`) | it picks the best gear **for the speed now**, not for the corner ahead; **no shift at all while the lateral acceleration is 8 m/s^2 or more** (`abs(accel[0])`, local x = lateral); while braking it downshifts only when the lower gear's rpm is at most 0.85 x 7400 = 6290 and 0.5 s after the last shift; while accelerating it waits `--gear-cooldown` 1.5 s and needs 1.25 x thrust (`--gear-down-hyst`); never into 1st above 8 m/s (`--gear-first-max`). **It runs before `optimum` sets its pedals, so its "braking" and "throttle" tests read `designed`'s pedal commands of that tick** (section 1.5, F3) | the cause is in shared code; plan H fixes it inside `optimum` only |
| P0e what the car does (5.19, 10 laps) | 157 upshifts and 157 downshifts (31 shifts a lap). 72 downshifts with the brake on, **85 (8.5 a lap) at full throttle** (median duty 1.00), median 1.1 s after the corner minimum, mostly 4>3 (34) and 3>2 (41), at a median 31 m/s and lateral 7.5 m/s^2 (the moment the lateral drops under 8). The car brakes in a high gear, holds it through the corner, and changes down during the exit, under full throttle | **H1's mechanism:** a wrong gear through the minimum plus a shift gap in the exit |
| P0f shift cost and the blip | the gear reads 0 for 0.11 s on every shift (median, both directions); the `.hdc`: `SemiAutomatic=0` (the player works throttle and clutch), `UpshiftDelay` and `DownshiftDelay` 0.10, `DownshiftClutchTime` 0.20, `DownshiftBlipThrottle` 0.50 (used only when the game blips). In 5.19's braking downshifts the game's throttle stays 0 (no blip) and the clutch 0; the rear wheels slow to 0.76 to 0.93 x the ground speed against 1.07 when cruising (a rear slip of about -0.15 to -0.3) | downshifts in braking need a blip (C1, heel-and-toe allowed by the user); an automatic blip is an aid and stays off |
| P0g brake command | commanded brake never above 0.88 (p99 0.77); the game's value follows it with the rack lag (0.1 to 0.3: 0.32; 0.3 to 0.5: 0.54; 0.5 to 0.7: 0.67; 0.7 to 0.9: 0.79); `pos_brake` = `g_brake`. Brake pressure in the `.hdc` default: setting 20 of (0.80, 0.01) = 1.00, the maximum | the mapping looks linear; **optimum's logs never reach full pedal**; 9.6 to 9.9 m/s^2 at 0.60 to 0.63 pedal and 61 m/s is consistent with a linear brake plus drag (D3 separates them under matched conditions) |
| P0h throttle | `g_throttle` / `cmd_duty` median 1.00 | linear |
| P0i exits against the plan | 0 to 4 s after each minimum (laps 2 to 10): full throttle 80 % of the time; the plan (`v_lam` x 1.05) is above the speed by a median 3.9 m/s (p10 1.3); **part throttle 19 % of the exit time, only 23 % of it within 1 m/s of the plan** | faster exits will meet the plan in places (E1b); these figures are the **commanded** throttle: the game received full throttle only half of the exit time (P0v, rev. 4) |
| P0j tyre temperatures (median per lap, Celsius, laps 0 to 10) | LF 36 54 60 61 61 62 62 62 62 62 64; RF 39 57 64 66 66 67 67 67 67 67 68; LR 47 70 76 78 79 80 80 80 81 81 82; RR 48 71 80 82 83 83 84 84 84 85 85 | fronts 20 C under the rears all session: H5 plausible (cause or effect, D5) |
| P0k wheel rotation | `rot_lr` is negative forwards; abs(rot) x 0.355 m is about 1.07 x the speed when cruising at 30 m/s | T3 fits the effective radius per axle, not the tyre file's value |
| P0l rev limiter | rpm over 7300 on 1.2 % of flying-lap time, but the rpm read during a shift's neutral flares to 7431 | D2 measures limiter time without the neutral reads |
| P0m the plant | `horizon`'s plant (`horizon/plant.py`) has the fitted car model with the human-like racks and delays and a drive force from a speed-to-gear table, but no shift events and no wheel rotation: it cannot test a blip, a wheel lock or wheelspin; it can test steering, the braking-feasibility guard's closed loop (without lock) and timing | C1, C3's lock guard and C4 use the replay harness (T7) and calibration sessions (X cards); C5, C6, C7 and timing use the plant |
| P0n stop rule | `--stop-after-offtracks N` stops after N track-limit events of 0.06 s or more; 5.16 ran on after its one off-track ("one off-track allowed") | T6 finds the value that stops at the first one |
| P0o setup defaults (`.hdc`) | rear brake setting 58; differential power setting 8 (0.40), coast 10 (0.50), preload setting 1; the session's own setup file may differ | R7 reads the setup in use (read only) |
| **P0p loop rate** (rev. 3) | `gtr2-drive-lap.py`: `--loop-hz` and `--axis-hz` default to 100 only for `horizon` (`horizon_run`); otherwise the loop ends with `time.sleep(0.02)`. `optimum`'s models set neither, so 5.19 ran at a 22 ms median loop (p99 30). `horizon`'s full logs of 2026-12-08 (`full_20261208_211324`, `_212815`, `_215055`) ran at 10.0 ms (p99 10.9) with a new telemetry frame on 99.9 to 100 % of loops. **The game's telemetry is fresh at 100 Hz; the 22 ms period is the old sleep.** Plan G's ledger row "the driver's loop period is its telemetry rate" was wrong (corrected there) | the tracker and the pedal law, tuned at 100 Hz on the plant, have run at 45 Hz. **The first game screen is the existing `--loop-hz 100 --axis-hz 100`** (EF1) |
| **P0q tracker reference** (rev. 3) | `optimum_path.npz` is sampled every 5.00 m; `tracker.py` takes the nearest sample's heading and curvature (no projection onto the segment) and a rounded preview index. In 5.19's slow corners (18 to 32 m/s, radius about 56 m) the heading error `dpsi` steps by 0.09 rad on 10.6 % of loops (one per 5 m sample; predicted 5 m x curvature = 0.090), and the feedback's road-wheel term changes by up to 0.046 rad in one loop (p95), as much as the whole feedforward there (median 0.047 rad) | **a sawtooth of about 5 Hz in the steering demand in slow corners**, filtered only by the steering rack; a candidate cause of the 0.50 m RMS and of 5.26's oscillation at a higher bandwidth (F2, EF2) |
| **P0r steering clip** (rev. 3) | the tracker clips its command to -1..1, then `gtr2-drive-lap.py` adds `(ff - 1) x delta_ff` and clips again | in 5.19 the command never exceeds 0.81 in magnitude: no effect on the base; a correctness fix (F5) |
| **P0s pedal-law timebase** (rev. 3) | `longitudinal.py`: `DT = 0.01` in the integral, not the measured step; the integral freezes only at the law's own saturation, not when the slip governor or the wide lift overrides the pedal to 0 | at 45 Hz the integral ran at 0.45 x its design rate; at 100 Hz nearly right; windup under overrides remains (F4) |
| **P0t later-braking accounting** (rev. 3) | `carbook._ggv`'s `ax_drive` is already net of drag; `--optimum-brake-decel`'s callback subtracts drag again | only the optional 5.21 option; fix before C3 reuses it (F6) |
| **P0u commands read in the middle of a loop** (rev. 4) | `gtr2-drive-lap.py`: steering and pedals reach vJoy through `analog_loop`, a thread on its own clock (`sleep(0.01)`) that reads `shared["steer"]`, `["duty"]` and `["brake"]` whenever it wakes. In `optimum` mode the main loop writes them twice a loop: `designed`'s values first (steering about line 1533, pedals 1662 to 1906), `optimum`'s later (2186, 2225); between the two the thread can send `designed`'s command. 5.19, flying laps 2 to 10, with the loop's final command full throttle and zero brake held for over 0.5 s: **the game's brake was over 0.01 for 0.56 s a lap (up to 0.12), and the throttle under 0.95 for 4.7 s a lap** in jagged dips (median 0.20 s, up to 1.1 s, down to 0.31). The per-gear throttle caps match 11 % of the dips (and are off on the racing line with `--dyn`); the pedal model's stiction is a 0.0014 dead band; `optimum` hands back on 0.3 % of loops. Likely mechanism (inference): the two loops' periods are close to 2:1 (about 10.4 and 20.8 ms), so the read drifts slowly through the window and the reads come in bursts; at 100 Hz with both paced at 10 ms the phase can lock, inside the window (every loop) or outside it | **the base drives partly on `designed`'s commands**, and every model that writes after `designed` (`horizon` too) can. F7 publishes one command set per loop, **before EF1** (100 Hz could make this worse or lock it) |
| **P0v exit throttle as received** (rev. 4) | 5.19, 0 to 4 s after each speed minimum (35 s a lap): commanded full 79 %, part 11 %; **received (axis and game) full 50 %, part 48 %**. Of the 10.2 s a lap with a full command and the axis under 0.95: 4.8 s in the 0.3 s after the command rises (the human-like pedal reaches 0.95 in about 0.25 s; 1.8 pedal-seconds a lap) and 5.4 s with the command held longer (median 0.81; 1.2 pedal-seconds a lap on exits, 1.4 over the lap) | 1.4 pedal-seconds at a drive acceleration of about 6 m/s^2 is about 8 m/s of speed not gained per lap: a guess of 0.3 to 1.3 s a lap if the rear tyres can take it (some exits are traction-limited, D4). The rise stays (human-like) but can be anticipated (C12) |

### 1.3 Changes against the draft (revision 1)

| Draft | Plan H | Why |
|---|---|---|
| H1 to H5 of equal standing, phase D decides | **H1 leads** among the hypotheses: the gear cards are the critical path to M3 (after the correctness fixes of phase F, revision 3) | P0a to P0f |
| H1: the chooser never downshifts under braking | the mechanism: the chooser picks the gear for the speed now and never shifts while the lateral acceleration is 8 m/s^2 or more, so the car brakes and turns in a high gear and downshifts on the exit under full throttle, 8.5 times a lap | P0d, P0e |
| H2: the brakes lock at full pedal, or the pedal mapping is non-linear | **the pedal law asks for 0.6 to 0.8 and never more than 0.88; the car's braking limit is unmeasured in optimum's logs**; D3 adds case (d) "unmeasured", answered by older full-pedal logs and, if none, a calibration session (X2) | P0g |
| the book is too high at low speed | the book's drive acceleration against the measured (5.19, full throttle, per 10 m/s band) is **too high below 40 m/s (10.1 against 6.6 at 20 to 30, 6.6 against 6.0 at 30 to 40) and too low above 40 (4.4 against 4.9, 3.0 against 3.5, 1.4 against 2.6 m/s^2 at 40 to 70)**: the low end is gear choice and traction, the high end drag or the torque curve; M2 fits both | plan G ledger, "Later braking, offline check" |
| plant oracles for the blip, threshold braking and traction | replay harness (T7) plus short calibration sessions (X1 to X3) | P0m |
| none | **H6** supervisors and the pedal law's feedback cost time on exits (D14); **H8** corner minimums at the chicanes (D1) | P0i; P0b |
| E1 = C1 + C2, E2 = C3 + C7 under "one variable" | "**one mechanism per screen**": a planned downshift needs its blip; threshold braking needs its guard | the parts are not useful alone |
| C1 and C2 change the shared gear logic | every gear and blip change is an `--optimum-*` option, off by default, inside the `optimum` branch; `designed` and `horizon` untouched (R6 offers them later) | plan G rule |

### 1.4 Revision 2: the review of revision 1 (2026-12-09)

**Fixes (revision 1 was wrong or inconsistent):**

1. The gear mechanism: revision 1 said hard braking is blocked above 8 m/s^2 of deceleration. The 8 m/s^2 test is on the **lateral**
   acceleration (`telemetry.py`: local x is lateral). Braking downshifts do happen (72 of 157); the loss is the gear chosen for the speed now
   and the ban on shifting in a corner (P0d, P0e).
2. D2's decision rule used D1's target corners, but the order ran D2 before D1. D1 now runs first.
3. Base pace: "50 of 50 clean" counted 5.25, a variant. It is 40 of 40 on the base model.
4. The pass rule was said not to be the user's and was made stricter. **This was wrong; revision 3 restores the user's rule (section 1.5, item 1).**
5. C1, C3 and C4 were to pass "on the plant"; the plant has no shifts or wheel rotation (P0m). Their offline checks are replays (T7); what a
   replay cannot show is calibrated in short sessions that never count as evaluation (X1 to X3).
6. T6: the stop counts events of 0.06 s or more, and 5.16 ran on by design; T6 finds the value that stops at the first.
7. E1 and E2 each combine two cards: the rule is "one mechanism per screen", stated with its reason.

**Gaps closed:** the blip (the game does not blip; heel-and-toe, allowed by the user on 2026-12-09); 1st gear where the AI uses it; shift count
and timing; **the gear for the corner ahead** (C2a, no car-model work needed); the plan capping faster exits (E1b re-fit); exit part throttle
(D14); braking while turning (combined limit in C3, C7); per-corner attribution; a D-review (D15); ABBA once per block; unit and replay tests.

**Considered and not adopted:** a quick screen with the existing gear options (the lateral ban and the choice for the speed now are the block;
hunting would return); raising the shared chooser's lateral limit (changes `designed` and `horizon`; a downshift in a corner without a blip
spun the car at (-512, -401)); the game's automatic blip (an aid).

### 1.5 Revision 3: the second outside review, checked (2026-12-09)

The review was written from the public repository at `aa510e4` (plan G's ledger, the code, the draft plan H); it had no logs and could not run
code, and it did not see revisions 1 and 2. Each claim below was checked before it was taken.

**Corrections to revision 2 (it was wrong):**

1. **The pass rule is the user's.** `docs/session-handoff.md`, "Scope and user rules in force": "Faster" means one session of 10 flying laps,
   all clean, mean at least 0.1 s under the same-queue base; the user declined a stricter gate on 2026-12-04. Revision 2 added a two-standard-
   error condition and an attribution condition: both removed as gates. The noise and the per-corner attribution are reported, never used to fail
   a screen that meets the user's rule (section 3.2).
2. **The loop rate** (P0p): plan G and revisions 1 and 2 took the 22 ms loop to be the telemetry rate. It is the old 20 ms sleep; the game's
   data is fresh at 100 Hz. Revision 2's H7 ("retune for 45 Hz") is replaced by H0 and the existing 100 Hz option (EF1).
3. P0m: the plant has a gear-dependent drive (from a speed table) and the input racks; it lacks only shift events and wheel rotation.

**Verified and adopted (the reviewer's claim, then what the code or logs showed):**

| # | Claim | Checked | Adopted as |
|---|---|---|---|
| A1 | `optimum` inherits the legacy 20 ms sleep; 100 Hz was built for `horizon` | true (P0p); `horizon`'s 100 Hz logs show fresh frames on every loop | H0; F1 audit of per-loop constants; **EF1 the first game screen** |
| A2 | the tracker's reference is quantized (nearest sample, rounded preview, mean spacing) | true and large in slow corners (P0q): the heading error steps 0.09 rad per 5 m sample | H9; F2 (projection on the segment, interpolated heading, curvature and preview by arc length); EF2 |
| A3 | the gear chooser and the slip governor read `designed`'s pedals, not `optimum`'s | true: `designed` writes `shared["duty"]`/`["brake"]` (lines about 1661 to 1906), the governor (about 1646 to 1657) and the gear branches (about 2018 to 2056) read them, and `optimum` overwrites them only at about 2213 | F3: in `optimum` mode both read `optimum`'s pedals; F3a goes with E1, F3b (governor) is screened on its own |
| A4 | the pedal law's integral uses a fixed 10 ms step and ignores external overrides | true (P0s) | F4: measured step (clamped), anti-windup on the applied pedal; EF4 |
| A5 | steering feedforward is added after the tracker's clip | true, no effect on the base (P0r) | F5: compose, then clip once; replay must show identical commands on 5.19 |
| A6 | the later-braking callback subtracts drag twice | true (P0t), optional option only | F6 before C3 reuses `later_braking` |
| A7 | the slip governor acts on the lowest single-wheel grip | true (`min` over wheels) | D14 classifies each intervention (unloaded wheel, kerb, understeer, oversteer, wheelspin, normal limit) |
| A8 | a fitted envelope from the current driver is not the car's limit | accepted: D7's p99.5 is a lower bound on capability | section 8: three models (physical capability, closed-loop execution, uncertainty) |
| A9 | reproducing the baseline is not predicting a change | accepted: C0 already reproduced 1:52.4 and failed the ladder prediction | M6a (baseline) and **M6b (intervention prediction**, past experiments retrospectively, new ones with locked predictions) |
| A10 | M6's held-out sessions are contaminated if D cards fit on them | accepted | a data manifest before any fit (section 8) |
| A11 | best instantaneous force is not the fastest gear over the next seconds | accepted | C2a chooses by speed gained over the next 2 s including the shift loss; P2 a dynamic-programming gear schedule; D2 judged by cumulative time lost |
| A12 | the corner catalogue overlaps and omits straights | accepted | T2: a complete partition into sectors (straights included) with interpolated crossing times; T5 labelled optimistic |
| A13 | the braking guard must cover every upcoming constraint and prove prevention, not just fire early | accepted | C7: continuous feasibility envelope with input lag and the combined limit; closed-loop plant test |
| A14 | margins from 2 sigma ignore bias and direction | accepted | P4: directional margins (bias, tails, lateral velocity, heading, delay); P3 and P4 iterate |
| A15 | reuse `horizon`'s fitted dynamics (nonlinear tyres, combined slip, delays) | accepted, to be inventoried | M0 inventory before M1 to M5; M5 may use a sideslip-aware feedforward (Kapania and Gerdes) |
| A16 | brake, steering and throttle transitions matter, not each alone | accepted | D14 audits the brake-release, turn-in and throttle-on transitions; C12 coordinates them |
| A17 | separate the reference, the same-day base and the incumbent | accepted | B_ref, E0 and B_cur (section 3.2) |
| A18 | cheap early rejection | accepted within the user's rule | early-stop checkpoints after flying laps 3 and 5 (section 3.2); short X sessions |
| A19 | a time-loss ledger per session | accepted | R1 with mechanism columns and an unexplained residual (section 14.3) |
| A20 | cold fronts may be effect, not cause | accepted | D5 wording |
| A21 | Stage B (minimum-time path) and local receding-horizon adaptation | accepted as conditional, last | P8 and C13, only if residuals after E7 justify them |
| A22 | dependency contradictions (P1/P2, P3/P4, C2's "nowhere else", C7 replay, C11 screen, D12 causality) | accepted | fixed in the cards below |

**Not adopted, with reasons:**

- **Validation on other cars and tracks:** the user's roadmap is one car and track (Imola, MC12) until reliability, pursuit pace and real-life
  pace are reached; plan H keeps no place constants, so it stays portable, but tests elsewhere wait for the user.
- **A separate 2 to 3 lap screening session** before the 10-lap screen: the early-stop checkpoints give the same rejection inside the formal
  session with no extra out lap.
- **Stricter statistics as pass gates:** the user's rule stands (correction 1); statistics are reported.
- **A new vehicle model or CPU work:** not needed (`horizon`'s model and the 100 Hz loop exist).
- **The draft's per-hypothesis gains as forecasts:** the estimates in sections 2 and 14 are kept as planning guesses and labelled so.

### 1.6 Revision 4: final review (2026-12-10)

New checks of 5.19's full log and of the driver's threads (P0u, P0v).

**Fixes:**

1. **F7 first.** The game receives commands the base did not compute (P0u): every screen before F7 measures a mix of `optimum` and
   `designed`, and EF1 would change the mix as well as the rate. Order: F7, the day's E0 with F7's read check, EF7, then EF1.
2. **EF1 changes the sampling only.** The pedal law's integral advances 10 ms per loop (P0s): at 45 Hz it ran at 0.45 of its design rate, at
   100 Hz it would run at the full rate, two changes in one screen. F1 converts every per-loop quantity to seconds at the base's effective
   value (the integral at 0.45 x); EF4 then restores the design rate and the anti-windup as its own mechanism.
3. **P0i** measured the commanded throttle. The game received full throttle half of the exit time (P0v); H6 is restated: the race and the
   pedal's rise come before the supervisors.
4. **Early stops** compare with the same laps of the day's E0, not its mean: the tyres warm until lap 3.
5. **X1's blip lengths** (0.08 to 0.16 s) were shorter than the pedal's rise (about 0.25 s to 0.95): now 0.15, 0.2 and 0.25 s, commanded so
   the throttle is up while the gearbox is in neutral (0.11 s).
6. Cross-references to renumbered sections corrected (phase M is section 8, the kill rules section 13, the budget section 14).

**Gaps closed:**

- **What the game receives** is checked in every session (F7's read check: the share of axis reads that differ from the loop's final
  command, per input) and is the "received" column of D2, D3, D4 and D14.
- **Anticipation** of the pedal's rise (C12): a driver starts the throttle before the plan's throttle-on point by the time the pedal takes to
  rise; the input model's rates unchanged.
- **Upshift timing** in D2: each upshift's rpm against the crossover of the two gears' thrust curves, less the 0.11 s neutral.
- **The game's CPU core** in the timing checks (D11, EF1): the cpu log (`cpu_*.csv`) has the game's core at about 90 percent; the driver at
  100 Hz must not take time from it.
- **A side effect of F7:** `designed`'s lifts that leaked into the throttle acted as an accidental traction control; without them low-gear
  exits may spin. EF7 watches the rear slip; a spin goes to D4 and C4 (section 13).
- **Dividend:** `horizon` also writes after `designed`, with both loops at 10 ms (R6).

**Considered and not adopted:**

- Skipping `designed`'s pipeline in `optimum` mode: it also runs the hand-back, the out lap and the pit lane; publishing once is smaller and
  covers every model.
- A faster pedal: the input model stays human-like (user rule).

### 1.7 Revision 5: third outside review, after H.40 (2026-12-10)

An outside review of the record up to H.40 (it saw H.41 starting, not H.42's pass). Its code claims were checked against the source; its advice is weighed, not followed as orders.

| Review point | Checked | Change to the plan |
|---|---|---|
| R5.1 the `--optimum-gear-brake-only` condition accepts `shared["brake"]`, which can still be `designed`'s brake, while the blip needs optimum's published brake | **true** (`gtr2-drive-lap.py`, the C2a shift branch) | **F8**: the guard reads optimum's own published brake only; offline check, then an A/B screen |
| R5.2 the pedal law, gear planner and sector logic take the position from the tracker's integer waypoint index; the tracker uses the mean spacing | **true** (`opt_["s"][oi_["i"]]`; `tracker.py` `self.ds` mean) | **F9**: a continuous arc length from the tracker (fraction along the segment, per-segment length) used by speed, braking preview, gear planning and the governors |
| R5.3 the pedal law's integral winds up while governors cut its output; no reset when the A/B switch changes the plan | plausible (integral updated from the law's own unsaturated output) | **F4** gains the A/B reset; log the integral term against the applied pedal before deciding more |
| R5.4 the brake map acts everywhere whenever on, so H.36's "chicane only" also changed the pedal elsewhere | **true** | E2 is re-screened only as the 2 x 2 (map on/off x zones on/off), by within-session A/B |
| R5.5 `optimum` still depends on the F7 leak (`designed`'s brake reaching the game); timing changes move the leak | accepted (P0u, H.2 to H.5) | **B_clean** track: B_ff18 + `--publish-once` with a conservative plan, accepted slower, as the base for 100 Hz, F9 and later work; B_ff18 kept as the comparison |
| R5.6 the blip is a timed pulse, not rev matching | true | C1b (later): measure rpm mismatch and rear-wheel deceleration per shift first (D2 extension) |
| R5.7 alternating single laps carry over temperatures, integral state and slides | accepted | A/B screens use ABBA blocks of laps where the session allows; every lap's start conditions logged; no lap excluded without an independent cause (H.38's 1:54.7 stays in) |
| R5.8 the chicane minimum is 26 % under the AI's (74.9 against 94.3 km/h, 2nd against 1st) | from D1 | D6 is done first on the chicane: driven radius against the plan, track-width use, steering saturation, entry yaw, brake release |
| R5.9 the diagnostics and models (D4, D6, D7 full, D10, D14, M2 to M6, P, X) are being skipped for in-game tuning | accepted | **at most three failed game sessions per hypothesis**, then offline work (D, M or a replay) before the next session on it |
| R5.10 a hybrid with `horizon`'s predictive plant | noted | not now; M0 inventories `horizon`'s plant (already planned) |

Not taken: stopping the lap-time work altogether. H.41 and H.42 (after the review's cut-off) found a passing change by within-session A/B (steering feedforward 1.8, 1:52.08), so cheap A/B screens continue alongside the fixes, under the three-failure rule.

Order from here: F8 (low), F9 (medium), B_clean (one session), the E2 2 x 2 re-screen, D6 on the chicane, D14, then M and P as planned.

### 1.8 Revision 6: the real-life reference is the wrong year and the wrong car (2026-12-10)

**Findings.**

| # | Finding | Evidence |
|---|---|---|
| R6.1 | **The game models the 2004 season.** `4Imol.gdb`: "Imola, 2004 FIA GT Championship Round 8", 4.933 km, track record 1:45.593 (Gollin, Ferrari 550). Our car is the **2004 AF Corse Maserati MC12 #33 (Salo / Bertolini)**, `04033_GT_MC12.car`, classes `2004, GT_2004, IMOLA` | game files, read 2026-12-10 |
| R6.2 | **M3 was derived from the wrong year and car**: 1:50.8 = the **2005** overall pole (1:45.835, a Chevrolet Corvette C5-R) + 5 s. The game's own 2004 overall pole (1:45.593, Ferrari 550, BMS Scuderia Italia) + 5 s is **1:50.6** | `knowledge/topics/real-life-reference-times.md` |
| R6.3 | **No length correction is needed**: the 2004 layout is 4.933 km, our path 4920 m (0.3 %) (corrected 2026-12-24: 4920 m is the track file's centre line; our racing line is about 4880 m, shorter because it cuts the bends; the conclusion stands). The 4.909 km in older notes is the present layout | gdb; the 2005 F1 race distance (4.929 km a lap) |
| R6.4 | **Our own car has a real race result at the game's event**: #33 AF Corse MC12 2nd, 97 laps on the winner's lap, at Imola 2004; winner's average lap about 1:52.3 (Saleen S7-R, 158.150 km/h), so #33 averaged about 1:52.3 to 1:53.4 including pit stops. Race fastest lap 1:47.399 (the Saleen) | Wikipedia 2004 race page, checked 2026-12-10 |
| R6.5 | **The MC12's own 2004 qualifying time is unverified** (about 1:47.0 from a 2026-11-22 search summary); it is the most car-specific real target and the one missing | |
| R6.6 | The real 2004 MC12 ran with revised bodywork and a narrower rear wing, without points; whether the game's MC12 models that specification is not checked | Wikipedia 2004 race page intro |

**What does not change.** The technical plan (phases F, T, D, M, P, C, X, E, L) is about executing the car's capability in the game; none of its cards depends on the real-life figure. The pass rule (10 clean flying laps, mean 0.1 s under the same-day base) is unchanged. M4 (1:48.5, the game AI with this car) is unchanged and remains the most like-for-like benchmark, because it is the same car, track, physics and setup.

**Amendments.**

| # | Change |
|---|---|
| A6.1 | **M3 becomes 1:50.6** (2004 overall pole + 5 s), 0.2 s stricter than 1:50.8; its derivation is written next to it. Milestones in order: M3 1:50.6 (2004 pole + 5 s), M4 1:48.5 (game AI), then the real-life marks **RL1 1:48.202** (#33's best race lap, 2004), **RL2 1:46.975** (#33's qualifying, 2004) and **RL3 1:45.593** (the 2004 overall pole, the game's track record); named RL, not M, because M5 and M6 are model cards in phase M. V1 done 2026-12-10 (Racing Sports Cars): #33 qualifying 1:46.975, best race lap 1:48.202, race 97 laps in 3:02:09.489 (average 1:52.675, pit stops included). Within 5 s of our car's qualifying (1:51.975) is already met by the 1:51.74 mean |
| A6.2 | **V1 (research, offline)**: **done** 2026-12-10 (Racing Sports Cars race and qualifying results): #33 qualifying 1:46.975 (8th), best race lap 1:48.202, race 97 laps in 3:02:09.489 (2nd, +43.143 s; average 1:52.675 with pit stops); winner Saleen #5 3:01:26.346, fastest lap 1:47.399. #34's figures not recorded |
| A6.3 | **V2 (research, offline, open)**: lap-by-lap timing for #33 if any archive has it (FIA GT timing PDFs); otherwise the 2004 race's clean racing-lap pace of #33: race time minus pit-stop and driver-change loss (number of stops and their duration, if the sources give them), so the race average becomes a comparable flying-lap figure; an estimate with its range, never a single number without one |
| A6.4 | **V3 (game files, offline)**: does the game's MC12 carry the 2004 restricted specification (rear wing, weight, restrictor in the `.hdv`/`.car` against the 2004 rules)? Only a note on comparability; no change to the car |
| A6.5 | **Comparison hygiene**: every report names the car, class, series, year and session of a real time; 2004 is the reference set, 2005 only context; race averages are never compared with our flying laps without the "includes pit stops" caveat |
| A6.6 | Section 0's milestone line, section 14.0's expected path (M3 rows) and `docs/current-mission.md` carry 1:50.6; the old 1:50.8 stays in history rows as it was recorded |

V1 to V3 are offline and short; they run between game sessions and do not displace the current order (F8, F9, B_clean, the E2 2 x 2, D6, D14, then M and P).

### 1.9 Revision 7: what the default setup can be expected to do (user, 2026-12-10)

1. **Expectation.** Plan H drives the game's **default setup** (`MC12_Pirelli.hdc`: Medium compound, about 50 litres, the default gears, brakes and balance). On that setup the car **cannot be expected to beat the real-life average race lap** of our car (#33 AF Corse MC12, Imola 2004: 1:52.675 over 97 laps, pit stops included). Beating it is welcome but not assumed; H.46's 1:51.74 mean already does. **M3 (1:50.6, the 2004 pole + 5 s) and the real-life marks RL1 to RL3 are qualifying or light-fuel times** and are stretch marks on the default setup, not expectations; missing them on the default setup says nothing about the driver.
2. **Plan H still runs to its end.** Every card and idea in this plan is tried and then kept or discarded with its evidence (the three-failure rule of revision 5 and the user's pass rule unchanged); a missed stretch mark does not end the plan early, and reaching the race average does not end it either.
3. **A subsequent plan covers setups.** Plan I (`docs/optimum-implementation-plan-9.md`) follows plan H: setups per session type (race pace, race best lap, qualifying), Soft tyres and minimum fuel only as far as the 2004 FIA GT rules for the MC12 allowed, the qualifying pass rule the user agreed (median of the best clean laps of 5 fresh sessions).
4. **No setup change in plan H.** No card in this plan modifies the car setup (`.hdc` values, fuel, tyre compound or pressures, wings, gearing, brake bias, differential, suspension). Driver options that act like a setup (the brake map, the gear choice) change only the driver's inputs, never the car file. Any card that would need a setup change is moved to plan I.

### 1.10 Revision 8: second outside review (2026-12-10, after H.65)

Read and checked against the code; adopted where it held.

| Point | Checked | Decision |
|---|---|---|
| B_clean was closed as an architecture though only hypotheses failed; it showed about 1:50.4 pace three times (H.54 laps 2 to 7 sd 0.05 s, H.55, H.61 nine clean laps) | true: the three-failure rule retires hypotheses, not a model | **Reopened as the experimental development model** next to **B_f89 (1:51.40), the accepted reference**. New B_clean hypotheses each get their own three failures |
| Front grip fraction measures sliding, not capability or wear; competing causes (wear, fuel, temperature, pressure, steering corrections, brake balance, damage, controller state) | true | **Matched-corner lap-by-lap diagnostic** (comparable speed, curvature and steering) before any further remedy; grip fraction alone is not proof of wear |
| `telemetry.py` decodes wear, pressure and brake temperature but the full log drops them | true (`"wear": f[11]`) | **Done**: the full log carries `wear_*`, `press_*`, `btemp_*` from H.68 on; the wear value's meaning to verify against the game. Fuel is not decoded (rFactor's vehicle block, offset to find) |
| Hand-back at 10 deg heading error may turn recoverable slides into failures; line-following is not recovery | plausible (H.61 lap 8: hand-back, `opt_s` frozen, spin) | New card **R1**: three states (racing, stability, recovery) with a stability criterion from sideslip, yaw rate, lateral velocity and track room, reusing `horizon`'s dynamics |
| Every session with the from-lap A/B option had a slow lap 1 (H.49 1:52.9, H.62 1:54.2, H.64 1:53.1, H.65 1:53.0) against H.63's 1:52.3 | true, unexplained | **Placebo A/B session first** (the switch on, A = B); until explained, the brake map and rebuilt-zone rejections (H.64, H.65) are **provisional**: those implementations were poor, the mechanisms not disproved |
| `--optimum-brake-map` also switches the feedback clip (`longitudinal.py`, the `fb > 0` rule tests `self.brake_map`) | true | **Done**: `--optimum-fb-clip on/off` sets the clip alone (default unchanged); a later test moves the feedback into the acceleration domain before the pedal map, p = f^-1(a_plan + a_fb), so the map is a true actuator model |
| Slip governor: 76 % unloaded-wheel triggers (D14) | already found; H.66 (filter 0.35) went off at once | Next forms: load-weighted axle grip, front against rear classification, hysteresis, measured acceleration lost per intervention |
| One trail-release rate cannot serve every corner | true (H.57 to H.59) | Trail release by state (speed error, axle loads, steering and its rate, yaw rate against demand, combined force left, curvature ahead): with R1 and M, not another constant sweep |
| Average race lap includes stops and traffic; the default setup is not shown to be the limit | agreed | Section 1.9 wording stands; the gap to RL1 to RL3 is not attributed to setup without evidence |
| Plan I S5's within-session A/B is not possible for setup changes (garage or restart) | true | Plan I S5 amended: setup changes alternate between sessions (ABBA over sessions), each with its same-day base |
| Offline replay (T7) and a failure regression corpus would save game time | agreed | **T7 promoted** with a corpus of H.51 to H.61, H.62 to H.67 failures; each controller change replayed against it before a session |

**Order from here (revision 8):** H.67 result; the placebo A/B; the matched-corner diagnostic with the new wear columns; B_clean hypotheses (R1 recovery, state-dependent trail); T7 replay and corpus; then M and P. Global sweeps (speed factor, steering gain, release rate) are deferred.

## 1.11 Revision 9 (2026-12-11): third outside review after M3

An outside review of H.69 to H.84 (B_p106, 1:50.53; M3 reached). Each point checked against the source before adoption.

| Point | Checked | Decision |
|---|---|---|
| A/B "off" arm restores `v_plain` (the plan before the zone rebuild) | **True** (`gtr2-drive-lap.py`, the from-lap switch). H.70 to H.77 unaffected (no rebuild set, `v_brk` = `v_plain`); H.80, H.82, H.83 tested the zones themselves, as intended. Every future `--optimum-alt-arg` test on B_z105 or B_p106 would have lost the zones on its base laps | **Fixed**: `--optimum-ab-keep-plan` keeps the accepted plan and braking settings on both arms; required for every alt-arg test from now on |
| `type(x)("False")` is True for booleans | **True** | **Fixed**: booleans parsed by text |
| Options cached at start do not alternate | Partly: `optimum_slip`, `optimum_slip_load`, `optimum_slip_release`, `optimum_tau_throttle`, `optimum_wide` are read each loop; the plan scale is not (hence pass sessions for 1.06, 1.07) | Kept; an alt-arg on a cached option must be checked first |
| The step fix keeps infeasible base points (outer `max`) | **True**: `validate_plan` finds the base `v_lam` plan itself asks 14.1 m/s2 braking at s 260 (measured 13.4 at pedal 0.8+) and 10.0 m/s2 drive at s 4540 (measured about 6) | **Adopted**: `validate_plan` (deceleration, acceleration, lateral, periodic) runs on every rebuilt plan and prints a warning; correcting the base plan's two points is a P-phase card (P0), A/B tested |
| The speed plan doubles as a throttle demand (H.74) | Agreed: the measured-exits loss showed it | Adopted as the direction for phase P: a feasible trajectory plus an acceleration-domain demand; H.74 reopens after it |
| The feedforward uses the book's drive, not the measured one | **True** (`longitudinal.py` drive feedforward) | Joins M2's per-gear fit; the measured table goes into both planner and feedforward together, not one alone (H.74 lesson) |
| 1940 m corner: compare successful and failed traversals 150 to 200 m before | Agreed; matched-corner work was planned in revision 8 | Next offline diagnostic, using H.51 to H.73's failures against B_p106's clean passes; no corner-specific code |
| A graded slip governor instead of a binary cut | New | Card added after the corner diagnostic |
| Refresh the sector ledger on B_p106 | Agreed | Done with the corner diagnostic |
| Continue the speed ladder while it gains, validating each plan | Agreed | H.85 (1.07) running |

New order: H.85 result; the 1940 m corner diagnostic and B_p106 sector ledger; T7 replay and failure corpus; M2 per gear into planner and feedforward together; P0 base-plan feasibility; the acceleration-domain demand (P1 reopened); graded governor; R1; B_clean as a longer-term objective.

## 2. Hypotheses and verified defects

**Verified defects** (correctness; each fixed as its own card, screened where it changes behaviour; lap-time effect unknown until screened):

| # | Defect | Evidence | Card | Screen |
|---|---|---|---|---|
| F7 | the axis thread sends `designed`'s intermediate commands during part of each loop: brake touches and throttle dips at full command | P0u, P0v | F7 | EF7 (first) |
| H0 | the main loop runs at about 45 Hz (old sleep); controllers designed for 100 Hz | P0p | F1 | EF1 |
| H9 | the tracker's heading and curvature are quantized per 5 m sample: a 5 Hz sawtooth in the steering demand in slow corners | P0q | F2 | EF2 |
| F3 | gear chooser and slip governor read `designed`'s pedals | A3 | F3 | with E1 (gears), EF3 (governor) |
| F4 | pedal-law integral: fixed step, windup under overrides | P0s | F4 | EF4 |
| F5, F6 | double clip; drag subtracted twice | P0r, P0t | F5, F6 | none (no change on the base) |

**Hypotheses** (each with a check before any build):

| # | Hypothesis | Evidence | Check | Guess if true |
|---|---|---|---|---|
| H1 | **Exits are gear-limited**: the chooser picks the gear for the speed now and does not shift in a corner, so the car takes the minimum one or two gears high (3000 to 4000 rpm) and downshifts in the exit under full throttle, 8.5 times a lap | P0a to P0f | D2 | 0.8 to 1.5 s |
| H2 | **Braking is short of the car's limit**: the pedal law follows a plan that brakes at 9 to 10 m/s^2 with 0.6 to 0.8 pedal, and a later, harder stop cannot be executed by plan-following feedback (5.21) | P0g; 5.21 | D3 | 0.5 to 1.5 s, and room above 1.05 |
| H3 | **Rear wheelspin on exits** wastes traction; likelier once H1 puts lower gears and 1st in | none yet | D4 | 0.2 to 0.8 s |
| H4 | **The steering feedforward lacks the understeer and sideslip terms**: one multiplier (1.6) on L x curvature; RMS 0.50 m, one-sided bias 0.4 to 0.5 m at 1000 to 1750 m (part may be H0 and H9) | 5.24, 5.25 | D6 after EF1, EF2 | 0.3 to 0.8 s and line room |
| H5 | **Cold fronts** (60 to 67 C against the rears' 80 to 85 C) cost front grip, or are a symptom of low front use | P0j; plan G G7 | D5 | 0 to 1 s |
| H6 | **Supervisors and the pedal law's feedback cost time on exits** once F7 has removed the race (the received throttle was part 48 % of the exit time, mostly the race and the pedal's rise); the governor acts on one wheel's grip | P0i, P0v, A7 | D14 on EF7's logs | 0.2 to 1 s |
| H8 | **Corner minimums at the chicanes are low**: the AI is 2 to 6 m/s faster at three minimums | P0b (simplified-physics caveat) | D1 | 0.3 to 1 s |

The guesses overlap, are not additive and are not forecasts; each is replaced by a measured number. F7, H0 and H9 may change H3, H4, H6
and the tracking gate on their own, so D4, D6 and D14 run on logs taken after EF7 and EF1.

## 3. How to work (plan G section 14 applies; additions here)

1. **Diagnose before building.** Phase D runs on existing logs first, and again on the new incumbent's logs after EF7, EF1 and EF2. Each D card ends
   with a decision; D15 closes the phase.
2. **Screens and comparisons.**
   - **References:** B_ref = `optimum-g160s40` as recorded (5.18, 5.19); **B_cur** = the current incumbent (B_ref until a change is
     confirmed); **E0** = B_cur run at the start of each game day (the user's "same-queue base"). Each screen compares with that day's E0;
     cumulative progress is tracked against B_ref.
   - **One mechanism per screen** against E0. 10 flying laps; stop at the first off-track (T6's value).
   - **Pass = the user's rule:** 10 of 10 clean flying laps and a mean at least 0.1 s under the same-queue base (`docs/session-handoff.md`).
     Nothing stricter. **Reported, not gates:** the mean of laps 2 to 10 and lap 1 apart, the standard error of the difference (about 0.10 s
     today), median, the per-corner ledger (R1), the mechanism check (did the planned gear, blip, threshold or guard happen).
   - **Early stops** (the decision is clear): after flying lap 3, stop if laps 2 and 3 average 0.6 s or more slower than the same laps of E0; after lap 5,
     stop if laps 2 to 5 average 0.4 s or more slower than E0's laps 2 to 5 (the tyres warm until lap 3).
   - **Confirmation** (plan G practice): a pass is repeated once; passed screens are confirmed together by an ABBA block against B_ref at the
     end of each block (after E2, after E4) before they join a saved model. A correctness fix that is not faster but not slower by over 0.1 s
     may join as a fix (recorded as such, not as a speed gain).
   - **Reliability** is reported apart from speed: clean laps in a row on the incumbent and the per-lap failure bound.
3. **Stop list (until M6b passes):** no global speed-factor bisection, no scalar tuning of `--optimum-ff`, `--optimum-slip`, `--optimum-wide`
   or `--optimum-wn`, no in-run learning. The command and loop-rate screens (EF7, EF1) are infrastructure corrections, not tuning. (If M6 is blocked, section
   13 allows a guarded ladder after E2.)
4. **Never read a log into the conversation.** Every D card is a subcommand of `scripts/gtr2-optimum-diag.py` (T1) printing at most about 60 lines.
5. **Rules unchanged:** Simulation mode, aids off (the game's automatic blip included); human-like input models unchanged (rates and lags of
   steering and pedals); track limits by geometry; the AI's path never used (its lap only as aggregates per sector: times, speeds, gears);
   no per-place constants, speed zones or stored maps between events; lap times m:ss.s and game lap times for every comparison; temperatures
   in Celsius; CRLF care in `gtr2-drive-lap.py` (edit bytewise); `python -I`; commit each card with its changelog; **never push without a new
   push request from the user**.
6. **Ask the user before** any change to the game's controller or graphics settings, the car setup, the fuel load, or the out-lap routine;
   anything that changes `designed` or `horizon` by default; tests on another car or track.
   **Answered:** heel-and-toe (brake and throttle at once, for C1's blip while braking) is allowed (user, 2026-12-09).
7. **Two tries, then blocked:** a card that fails twice is marked blocked with its evidence; the next card in priority continues.
8. **Session procedure** (each game session, evaluation or calibration):
   1. register the row in `docs/current-mission.md` (session H.n or X.n, card, model, the one mechanism, commit, resolved loop and axis rates, F7's option);
   2. run through `gtr2-explore.py --kind none --laps 10 --offtracks <T6 value> --extra="..." --run` (the launcher is used inside; never
      `GTR2.exe`); X sessions use the exploration kinds with their own stop condition;
   3. one monitor per session that ends with the session; none left over from earlier sessions;
   4. after the session: `git checkout -- UserData ReplayData` in the game folder;
   5. lap times with `gtr2-optimum-diag.py laps`, the sector ledger with `ledger` (R1), the timing summary (loop and axis periods, fresh-frame
      share, F7's read check, the game core's CPU share), the mechanism check;
   6. record pass, fail or early stop, the decision and the log names; commit `docs:` and the changelog.
9. **X sessions** (calibration) never count as evaluation, use the shortest run that measures the quantity, and stop on their own condition.
10. **Data manifest** (before any model fit, section 8): every session is labelled exploration, training, development or test; test sessions
    are never used to fit or to choose parameters; predictions for a new screen are written down before it runs.

## 4. Order

```
F0 F7 (one command set per loop) F1 (audit) ──> E0 (read check) + EF7 ──> EF1 (100 Hz) ──> F2 ──> EF2 (tracker) ──> new B_cur
T1 T6 (laps, stop rule) ─┘                                                  F4 ──> EF4 (pedal-law timebase)    F5, F6 (no screen)
T2 T3 T4 T5 T7 ──> D1 ──> D2 (H1) ──> F3a + C2a + C1 ──> X1 (blip) ──> E1 ──> E1b (C0 re-fit)
                   D3 (H2) ──> M1 ──> C3 + C7 ──> X2 (lock onset) ──> E2 ──> ABBA block 1
                   D4 (H3, on EF7's and E1's logs) ──> C4 ──> X3 ──> E3
                   D6, D11 (H4, on 100 Hz logs) ──> M5 ──> C5 (C6, C10) ──> E4 ──> ABBA block 2
                   D5, D13 (H5) ──> M4 ──> C8 (ask) ──> E6a; C11 ──> E6b
                   D14 (H6) ──> F3b, C12 ──> EF3, E8
                   D7, D8, D9, D10, D12 ──> D15 (D-review)
M0 ──> M1..M5 ──> M6a, M6b ──> P2 <──> P1, P4 <──> P3, P7 ──> E5, E7 ──> L1 ──> L2 ──> L3; then P8, C13 only if justified
```

- **Critical path to M3:** F0, F7, F1, T1, T6, E0, EF7, EF1, F2, EF2; then T2, T7, D1, D2, F3a, C2a, C1, X1, E1, E1b; then D3, M1, C3, C7, X2, E2.
  None of these needs M6: they run on `v_lam` x 1.05 (E1b re-fitted).
- **Day one:** F0, F7, F1, T1, T6 offline, then the game: E0 (with F7's read check, no fix) and EF7 (and its repeat if it passes). **Day two:**
  F2 with unit tests and replay, F4, F5, F6; T2, T3, T4, T7; game: E0, EF1 (and its repeat), EF2. **Day three:** D1, D2, F3a, C2a, C1 with unit tests and replay; D3; D15 draft. **Day four (game):**
  X1, E0, E1.
- E cards are ordered by D15's table until P7 exists, then by P7.

## 5. Phase F: verified correctness fixes (revisions 3 and 4)

Each fix is an option or a change inside the `optimum` branch only; `designed` and `horizon` unchanged by default; `test_nav_guards.py` passes
after any edit of `gtr2-drive-lap.py`.

| Card | Do | Done when | Commit |
|---|---|---|---|
| F0 | **Inventory:** current HEAD; the resolved options of `optimum-g160s40` (print them with the paired tool's dry run); the logs available per session; for each item of section 1.5's table, status confirmed / already fixed / not applicable | a table in section 14.1 | `docs:` |
| F1 | **Per-loop audit for 100 Hz:** every quantity in the `optimum` branch and in the shared code it still uses that counts loops or assumes a period (the learning's "10 loops", the slip governor's recovery, the wide lift's previous-error test, the gear branches' timers, the pedal law's `DT`, any filter coefficient per loop); state which are per loop and which per second, and what changes at 100 Hz. `horizon` already ran this shared code at 100 Hz (2026-12-06 to 2026-12-08). **Each per-loop quantity is converted to seconds at the base's effective value at 45 Hz** (the pedal law's integral at 0.45 x its design rate, P0s), so EF1 changes the sampling only | the list written; every per-loop quantity converted (`fix:`; a replay at 45 Hz unchanged within 1e-6) or stated harmless | `docs:` or `fix:` |
| F2 | **Tracker reference:** project the car onto the path segment (not the nearest sample); interpolate distance, heading (unwrapped) and curvature; preview by arc length (interpolated); the search window kept with a progress guard; the closed-lap seam handled | unit tests: a circle sampled at 5 m gives a constant heading error and curvature while the car moves along it (no step over 0.002 rad); a chicane and the seam; non-uniform spacing. Replay on 5.19: per-loop `dpsi` steps in slow corners fall from p95 0.085 rad to under 0.01; the plant's 2j oracles still pass | `fix:` |
| F3 | **Pedal order in `optimum` mode:** the gear chooser (F3a) and the slip governor (F3b) read `optimum`'s pedal command (computed before them, or the last applied one), never `designed`'s | replay: on 5.19 the branch each would take with `optimum`'s pedals, printed against what it took; unit test of the order | `fix:` (behind `--optimum-pedal-order`, off by default until screened) |
| F4 | **Pedal-law timebase:** the integral at its design rate (F1 kept the base's 0.45 x), with the measured step (clamped to 5 to 50 ms); the integral freezes whenever the applied pedal differs from the law's output (governor, wide lift, hand-back) and resets on a hand-back | unit tests; replay: no windup after governor lifts in 5.19 | `fix:` (behind `--optimum-pedal-dt`, off by default until screened) |
| F5 | **One clip:** compose feedforward scaling, feedback and yaw damping inside the tracker, clip once | replay on 5.19: commands identical within 1e-6 (no saturation there); unit test with opposing terms at saturation | `fix:` |
| F6 | **Drag accounting** in the later-braking callback (net drive acceleration used once); write the convention (tyre force, drag, grade, net acceleration) in `carbook.py` | analytical tests: straight acceleration, coasting, braking; the 5.21 offline estimate recomputed and recorded | `fix:` |
| F7 | **One command set per loop:** the main loop publishes steering, throttle, brake and the axis thread's other inputs (scale, gear, `dyn_free`, clutch) once, as one tuple, at the end of every loop (every path, pit lane and hand-backs included, before the sleep); the axis thread reads only that tuple. **Read check** (logging only, always on): the axis thread counts its reads whose values differ from the last published tuple, per input; the full log carries the share per second and the largest difference | unit test with a fake loop that writes an intermediate value and waits inside the window: never read with the option, read without it; replay of the write order in `optimum` mode; `test_nav_guards.py` | `fix:` (behind `--publish-once`, off by default until EF7 passes; `designed` and `horizon` keep the old path until R6) |

## 6. Phase T: tools (offline)

| Card | Do | Done when | Commit |
|---|---|---|---|
| T1 | `scripts/gtr2-optimum-diag.py`: one read-only script; subcommands per D card plus `laps` (game lap times per flying lap from a full log) and `timing` (loop and axis periods, fresh-frame share); reads full, signal and optimum logs by name or `--latest N`; `--laps 2-10`; fixed-width tables of at most about 60 lines; `--csv FILE`; fails clearly on a missing column. Shared helpers: lap split, causal alignment (a row's commands belong to the previous loop), projection onto `optimum_path.npz` (distance s), sector partition (T2), slip ratio (T3), shift events (gear 0 reads joined into one shift), the AI lap reader (aggregates) | `--help` lists the subcommands; `laps` reproduces plan G's recorded lap times of 5.18 and 5.19 exactly; each subcommand runs on 5.19 in under 30 s; a unit test on a synthetic three-lap log | `improve:` |
| T2 | **Sector partition** (reporting only, never a control input): the lap divided into consecutive, non-overlapping sectors on the path's own distance, boundaries at the plan's speed maxima (so each sector is a corner with the straight before it); inside each, phase marks (braking start, turn-in, minimum, throttle-on, exit) and finer subsegments; crossing times interpolated; IDs by the minimum's distance (C0475 ...), printed with x, z; the known clusters x -537, x -897, x -1004 tagged; chicanes keep both minimums | every metre of the lap in exactly one sector; the sector times of a lap sum to its lap time within one sample; the same IDs from two exports | `improve:` |
| T3 | **Slip ratio:** kappa = (abs(rot) x r_eff - u_wheel) / max(u_wheel, 5), u_wheel the wheel's longitudinal ground speed from body velocity and yaw rate, along the wheel's heading (front wheels: with the road-wheel angle); r_eff per axle fitted on cruising samples (throttle 0.2 to 0.6, brake 0, steering small, 25 to 60 m/s); samples flagged on kerbs, at low load, during shifts | the fit prints r_eff per axle; median kappa on held-out cruising samples within 0.01; synthetic braking, drive and steered-wheel tests; sign convention in the docstring | `improve:` |
| T4 | **Clocks:** game lap times against the driver's lap-change clock for 5.18, 5.19 and paired run 7; the row-to-command alignment of the full log; flying-lap numbering | offsets recorded; game lap times are plan H's comparison | `docs:` |
| T5 | **Theoretical best:** sum of the best sector times (T2) over a session's flying laps, with each sector's entry and exit speeds, against its best and mean lap; labelled optimistic (the best sectors need not join) | prints for 5.18, 5.19, 5.25 | `improve:` |
| T6 | **Off-track stop rule:** how `gtr2-explore.py` passes `--offtracks` to `--stop-after-offtracks` (events of 0.06 s or more) and why 5.16 ran on after one; the value that stops at the first | the rule written in `docs/lap-session-monitoring.md`; section 3.8 uses that value | `docs:` (or `fix:` if code and help disagree) |
| T7 | **Replay harness:** the decision functions of the F and C cards (projection, gear ahead, blip timing, brake point and guard, traction cut, pedal order) written as pure functions of the telemetry and the plan, run over a logged lap; prints per sector where each would act against what the car did. Replay shows decisions, not closed-loop outcomes | on 5.19 the harness reproduces the logged gear at 95 percent of samples when fed the current chooser's rule (a self-check), and runs a lap in under 10 s | `improve:` |

## 7. Phase D: diagnostics (offline; sessions 5.15, 5.17, 5.18, 5.19, 5.25, 5.26, `ai_imola_mc12.csv`, older full-pedal logs where named, and the 100 Hz incumbent's logs after EF1 and EF2)

Each card records the data used, the evidence, a confidence, a time-loss estimate or "unquantified", the decision and the next card.

### D1 Sector ledger against the AI, the plan and the incumbent (runs first)

- Per sector and phase (T2): time; entry, minimum and exit speed and where; braking start and release; peak and mean deceleration; throttle-on
  (first meaningful application and first over 0.9); gear and rpm; lateral sweep of the car across the road (plan G I1); tracking error; time
  under each limiter (D14).
- Columns: `optimum` (median of 5.18 and 5.19 flying laps; later the incumbent), the AI (aggregates), the plan (`v_lam` x 1.05).
- **Decision:** the five sectors losing most to the AI are the targets of every later card; print which phase (braking, minimum, exit,
  downstream straight) carries most of each loss, with an unexplained residual. Exit-heavy: H1 and H3 lead. Braking-heavy: H2 leads.
  Minimum-heavy (H8): P3, P4 and those sections' lambda lead.

### D2 Gear audit (H1)

- Per sector: gear and rpm at the minimum and at throttle-on; torque x ratio of the gear in use against the best gear at that speed (1st
  included); the AI's gear there; every shift classified (braking, coasting, full throttle; up or down) with the time from the minimum and the
  pedal command it saw (F3); the rule that held each late downshift (lateral 8 m/s^2, 0.85 x limit, cooldown, thrust margin,
  `--gear-first-max`); limiter time without the neutral reads; **the time each sector loses to gearing**: the measured acceleration in the gear
  used against the gear C2a would choose (speed gained over the next 2 s including the 0.11 s neutral and 0.2 s clutch time), capped by D4's
  traction estimate, integrated to the sector's end.
- Upshifts: each full-throttle upshift's rpm against the crossover of the two gears' thrust curves, less the 0.11 s neutral. Every figure uses
  the throttle the game received (axis and game columns, F7's read check), not the command.
- **Decision:** H1 holds if the cumulative gearing loss over the lap is 0.3 s or more (any number of sectors), or the full-throttle downshifts
  exceed 4 a lap. Then F3a, C2a, C1, X1, E1 lead. If not, C1 and C2 are dropped with the table as the reason and H2 leads.

### D3 Brake audit (H2)

- Every braking zone: commanded pedal, `g_brake`, deceleration (body acceleration with drag removed by F6's convention, and grade), front and
  rear slip ratio (T3), lateral acceleration, gear and engine braking, the downshift-induced rear slip of P0f, brake temperatures if logged.
- Tables under matched conditions: deceleration against `g_brake` in 0.1 bins and 10 m/s bands, straight and turning approaches apart; the
  share of samples with a slip ratio under -0.15 per axle and bin; the command-to-`g_brake` mapping and its lag (the inverse mapping M1 needs);
  onset, rise and release times; the pedal the pedal law asked for against the plan's demand per zone.
- Sources: optimum's sessions (pedal up to 0.88) **and** logs that reached full pedal (`designed` sessions and the logs behind plan G's
  `carbook.BRAKE_SCALE` calibration, 11.1 m/s^2 at full pedal); name them in the card's row.
- **Decision** (write which case holds):
  - (a) **lock:** deceleration peaks below `g_brake` 1.0 and flattens or falls above it with slip past the tyre's peak: the threshold pedal per
    band and axle; M1, C3, C7, X2 confirm, E2 with high priority.
  - (b) **pedal mapping:** `g_brake` not linear in the command: the inverse mapping goes into M1 and C3; no controller-file change without the user.
  - (c) **torque limit:** deceleration linear to about 11.1 m/s^2 at 1.0 with no lock: the threshold is full pedal; C3 keeps the fast
    application and C7 the guard.
  - (d) **unmeasured or confounded:** no matched full-pedal data on this car: M1 uses the linear part and marks the top unknown; X2 measures it.
    Never "torque-limited" by default.

### D4 Traction audit (H3)

- On exits (throttle over 0.9 after a minimum): rear slip ratio median, p90, p99 per sector and gear (T3's flags excluded); share of exit time
  past the rear tyre's longitudinal peak slip at the wheel's load by 0.05 or more; acceleration against slip ratio; full throttle limited by
  power against limited by traction.
- **Projection for H1:** at each exit, the rear axle's longitudinal grip at the logged load and lateral acceleration (friction ellipse) against
  the drive force of the gear C2a would choose (1st included): where it would exceed the grip, C4 comes with C2a there, or C2a picks the next
  gear up at that sector until C4 passes.
- **Decision:** H3 holds if a target sector spends over 20 percent of its exit past peak slip by 0.05 now, or the projection says the chosen gear
  exceeds the grip at two or more target sectors. Then C4 with or before E1. Otherwise D4 is re-run on EF7's logs (the leaked lifts gone) and on E1's.

### D5 Tyre and brake temperatures (H5)

- Per lap and tyre: median temperature (Celsius; confirm which temperature the log holds and its unit), out lap and flying laps 1 to 10,
  sessions 5.18 and 5.19; brakes if logged; pressures and wear if logged.
- The book's grip factor at those temperatures from the `.tyr` temperature parameters (plan G G7 open item; write the formula used).
- Cause or effect: compare front temperature with front lateral force use per lap and per sector (a front that is worked little stays cold).
- **Decision:** H5 holds if the fronts stay 15 C or more under the tyre's optimum on laps 2 to 6, the book's factor there costs 2 percent or
  more of front grip, and the fronts are not simply under-used. Then M4, C8 (ask the user first), E6a. A front that never warms is also a setup
  memo item (R7).

### D6 Tracking audit (H4) (on the 100 Hz incumbent's logs after EF1 and EF2, and on 5.19 and 5.26 for contrast)

- Lateral error per sector and phase (entry, mid, exit): bias signed to the inside or outside, RMS, p95, p99; feedforward share; heading against
  course (sideslip); yaw rate; oscillation; preview curvature; wide-lift events.
- Steady-state samples (curvature change under 0.002 per 10 m, speed change under 1 m/s per 10 m): road-wheel angle (command x
  `follower.G_TABLE`) minus L x curvature against lateral acceleration, per 10 m/s band: the understeer gradient; the rear slip angle (sideslip)
  against lateral acceleration.
- **Decision:** H4 holds if, after EF1 and EF2, the outside bias exceeds 0.3 m in the mid phase of two or more target sectors, or the
  understeer slope differs by more than 30 percent between the slowest and fastest bands. Then M5, C5, E4.

### D7 Demonstrated envelope (feeds M2, M3, M6; a lower bound on capability, not the limit)

- From optimum's flying laps: p99.5 of lateral acceleration per 5 m/s band with sample counts; braking deceleration per band (by D3's case);
  drive acceleration per band **and gear**; the combined (ax, ay) envelope in four speed bands; which samples show saturation (slip, force or
  pedal at its limit) and which only high acceleration. The same from the AI lap (aggregates).
- **Output:** the demonstrated g-g-v table, where it is under or over the book, and where it is unexcited.

### D8 Repeatability

- Per sector: lap-to-lap spread in 5.18 and 5.19; the slow laps and where they lost (5.12's 1:57.0 and 1:55.5, 5.17's 1:53.7, 5.18's 1:53.1);
  T5's theoretical best minus the mean; lap-order effects.
- **Decision:** if the theoretical best is 0.6 s or more under the mean, C9 (the cause of each recurring slow lap) goes ahead after E1 to E4.

### D9 Input mappings and latency

- Steering: the game's steering value against the command across the range (plan G G6: the `.hdc` lock reads 15 degrees, the measured gain 9.7
  degrees per full command); whether any corner needs more than the reachable angle. Throttle and brake: P0g, P0h.
- Command to game input to response, per input: the transport delay apart from the car's own response (the November steering-to-yaw 0.3 s is
  the sum); reuse the earlier measurements and the full log's game-input columns.
- Read the controller file's steering range and sensitivity keys (read only).
- **Decision:** a non-linear mapping or an unreached range is taken to the user; no change without them. Measured delays go to C7 and M5.

### D10 Coordinates

- Every plan lookup in `optimum` mode must use the optimum path's own distance (after F2: the interpolated distance): the pedal law, the slip
  governor's release, the wide lift, the learning sections, `--plan-file` (indexed by AIW distance in `designed` mode; plan G 4.7 left the mapping
  on a path up to 7.7 m off the AIW line open), and C2a's "next minimum". Print the largest difference between the two distances over a lap.
- **Decision:** any lookup on the wrong coordinate is fixed (`fix:`) before any E card that uses it.

### D11 Timing at 100 Hz

- From EF1's logs (`timing`): loop and axis periods (median, p95, p99, max), fresh-frame share, missed deadlines, F7's read check, the cpu
  log's game and driver core shares; the plant's tracker and
  braking oracles (plan G 2j) at the measured periods and jitter.
- **Decision:** C10 (retune) only if an oracle still degrades by more than 50 percent at the measured timing; otherwise none.

### D12 Kerbs and surfaces

- Every kerb strike: speed lost, lateral error after it, time cost per lap, estimated by matched laps (the same sector with and without the
  strike) or the model, not by association alone; camber and grade where the track files give them.
- **Decision:** a strike costing over 0.1 s a lap gets a kerb cost in the path solver (P5); kerb contact stays allowed (user rule).

### D13 Out lap and first flying lap

- Tyre temperatures at the start of flying lap 1; lap 1 against laps 2 to 6 per sector; fuel mass.
- **Decision:** feeds C8 and C11; lap 1 is always reported apart (section 3.2).

### D14 Limiters, supervisors and transitions (H6)

- First establish which supervisors act in `optimum-g160s40` mode (read the code path: slip governor, wide lift, hand-backs to `designed`, the
  base driver's throttle hold and dyn cuts, the pedal law's own feedback and rack rate); before any of them, what the game received against the loop's final command (F7's read
  check, the axis columns) and the pedal's rise (P0v).
- Per loop, the reason throttle or brake is below what the plan asks: planned speed, braking feasibility ahead, traction, tracking, the slip
  governor, the wide lift, a legacy override, a shift, a read of `designed`'s command (before F7), the input rack, unknown. For each slip-governor intervention, its class: unloaded or
  airborne wheel, kerb, front slide (understeer), rear slide (oversteer), wheelspin, normal running near the peak; one wheel's grip against the
  axle mean (A7).
- Transitions per corner: brake release to turn-in, turn-in to minimum, minimum to throttle-on, throttle build to full: gaps and overlaps
  against the AI's aggregates.
- **Decision:** a cause costing 0.1 s or more a lap at a target sector gets C12 or F3b: a slide that is real is the plan's speed there (H2, M6);
  a false trigger is the trigger's measure. Never a raised threshold as the fix (stop list).

### D15 D-review (closes phase D)

- One table (the time-loss ledger, section 14.3): per target sector, the defects and hypotheses that hold there, the estimated loss of each
  lever (overlaps marked, not added), the build order, the dropped cards and why. Written into section 14.2 and summarised in the mission row.
- If the user's working mode at the time asks for a review point, show it to the user; otherwise continue by the table.

## 8. Phase M: three models, from measurements

**Three models, kept apart:** the **physical capability model** (what the car can do: the book's physics with `horizon`'s fitted tyre and
actuator models as priors, calibrated only on samples that show saturation and on X sessions), the **closed-loop execution model** (what this
driver does: the capability model with the controllers, input racks, delays, supervisors and tracking error in the loop), and the
**uncertainty** (where neither is tested: unexcited bands, extrapolation). The demonstrated envelope (D7) is a lower bound for the first and a
target for the second; no grip scalar fitted to the current driver stands in for a physical limit.

**Data manifest first:** before any fit, every session is labelled exploration, training, development or test (section 3.10). 5.18 and 5.19
have been used for discovery; they are development, not test. Test sets are new sessions (E screens after the manifest is written) or blocks
not yet read.

| Card | Do | Unlocked by | Done when | Commit |
|---|---|---|---|---|
| M0 | **Inventory and interfaces:** what `horizon/model.py`, `plant.py`, `grip.py` and `optimum/carbook.py`, `trajectory.py`, `longitudinal.py` already model (tyre curves, combined slip, load, aero, grade, drive per gear, racks, delays) and their fitted parameters; one convention for forces and net acceleration (F6); shared adapters, no second dynamics book | F6, D7, D9 | the reuse map written; adapters with unit tests | `improve:`, `docs:` |
| M1 | **Brake model:** deceleration against `g_brake`, speed and lateral demand from D3 (and X2); the threshold pedal per band and axle (case a), or full pedal (case c), or the linear part with the top unknown (case d); the inverse command mapping with the rack lag; engine braking per gear; `carbook.brake_map()`. `BRAKE_SCALE` kept behind a flag for comparison | D3, M0 | the map reproduces D3's matched bins within 0.5 m/s^2 on development data; unexcited regions labelled | `improve:` |
| M2 | **Drive model per gear:** wheel force from torque, ratio and efficiency (fitted, start 0.82) over the effective radius, capped by the rear tyres' longitudinal grip less the lateral use (combined slip from `horizon`'s model), drag and grade by F6's convention, shift loss (0.11 s neutral, 0.2 s downshift clutch time) | D2, D4, D7, M0 | full-throttle net acceleration per band and gear within 10 percent on development laps where sampled; uncertainty elsewhere | `improve:` |
| M3 | **Lateral and combined capability** from `horizon`'s tyre model and the measured aero, calibrated on saturated samples; D7's p99.5 reported as utilisation | D6, D7, M0 | force predictions with uncertainty; the gap between capability and utilisation per band printed | `improve:` |
| M4 | **Temperature factor per axle** from the `.tyr` (D5's formula), fed the logged temperatures per lap | D5 (H5) | grip factor per axle per lap printed for 5.19, or "insufficient evidence" | `improve:` |
| M5 | **Steering feedforward model:** L kappa + K(v) ay, and if D6 shows it, a sideslip-aware term from `horizon`'s bicycle model (front and rear slip angles, the planned sideslip; Kapania and Gerdes) | D6, D9, M0 (H4) | on development steady-state samples, RMS error of the predicted road-wheel angle under half that of 1.6 x L kappa; the plant's transient oracles pass | `improve:` |
| M6a | **Execution model reproduces the incumbent:** the plan from M1 to M3 (M4, M5 if unlocked) run through the execution model, no per-section scalar | M1 to M3 | on test sessions: lap within 0.5 s, every target sector within 0.2 s; other sector errors listed | `improve:`, `docs:` |
| M6b | **Execution model predicts changes:** (1) retrospectively, without fitting to their outcomes, the deltas of past experiments (5.11 and 5.12 speed factors, 5.15 and 5.18 slip governor, 5.8 and 5.9 feedforward 1.3 and 1.6, 5.24, 5.25, 5.26, EF1, EF2), labelled non-blind; (2) prospectively, predictions locked and committed before at least two new screens | M6a | direction right for every effect over 0.2 s; lap delta within 0.5 s and target sectors within 0.2 s where claimed; failures and abstentions scored | `docs:` |

If M6a and M6b pass, the plan is a model of the car and of the driver; the ladder-prediction gate (plan G section 7) is re-run on it (R5, L1).
M6 also removes the per-section scalar (plan G G12). If M6 fails twice: section 12.

## 9. Phase P: the plan re-solved

| Card | Do | Unlocked by | Done when | Commit |
|---|---|---|---|---|
| P1 | **Speed profile** for the current path on the capability model, with the execution model's limits (input rates, delays, tracking margin): braking by M1 with continuous backward feasibility and the combined limit, drive by P2's gears, lateral by M3; both "physical" and "executable" profiles printed; export `optimum_plan_c1.json` and `v_c1` beside `v_lam` | M6a, M6b, P2 | predicted lap and sector times against D1's driven times, with uncertainty | `improve:` |
| P2 | **Gear schedule by dynamic programming:** state (distance, gear), cost the elapsed time over the speed profile including shift losses and the traction cap, constraints rpm at most 0.95 x 7400 (verify the car), downshifts in braking zones only where the engine braking after the blip fits the rear axle's margin (M1, X1), no needless shifts; iterate with P1 (speed, then gears, then speed) until stable, at most five rounds. Checked against the AI's gear per sector (within one gear, or the reason printed) | M2 (first version: D2, D4 on `v_lam`) | gear per sector printed; no downshift after a minimum unless the schedule shows it faster; no planned rpm over 7030 | `improve:` |
| P3 | **Path re-optimised** on the capability model (stage A with the curvature-rate limit, plan G I2), with P4's margins; iterate P3 and P4 (margins from the current path, re-solve, re-check) twice at most; compare with the current path on the same model and margins; per-sector differences against the AI aggregates. Retests C0's "the path is not the lever" | M6a, M6b (or D1 = minimum-heavy) | a new path exported (`optimum_path_c1.npz`) only if its predicted gain exceeds the model's uncertainty and 0.3 s | `improve:`, `docs:` |
| P4 | **Directional margins:** per sector, from D6's signed bias and error tails (p95 to p99, not 2 sigma), the lateral velocity and heading toward the boundary, the input delay, the wheels' footprint and the model's uncertainty; narrower only where the time gain per metre is large; floor 0.3 m | D6, D10, then with P3 | margins per sector printed with the time gain per metre; the plant keeps the wheels inside under the measured error | `improve:` |
| P5 | **Kerb cost** where D12 flagged (a weight by surface class, not a ban, not a place) | D12, M0 | the kerb's use and predicted cost printed | `improve:` |
| P6 | **Mass per lap** from the logged fuel (about 30 kg over 10 laps, plan G G10; verify) | M6a, D13 | lap 1 against lap 10 prediction printed | `improve:` |
| P7 | **Sensitivity table:** seconds per 1 percent of lateral grip, per 1 m/s^2 of braking, per 1 m/s^2 of exit acceleration, per shift, per 0.1 m of margin, per sector, by finite differences on the execution model; orders the E cards | M6b (a first version after D7 from `v_lam`, labelled rough) | table printed; no overlapping gains added | `docs:` |
| P8 | **Conditional: stage B minimum-time refinement** of stage A (elapsed time as the objective, with the capability model's dynamics, gears, input rates and margins), seeded by the P3 path | residual loss after E7 at minimums or line, M6b | offline gain over stage A beyond the uncertainty; else deferred | `improve:` |

## 10. Phase C: controls (each off by default, an `--optimum-*` option acting in `optimum` mode only; unit test, then replay (T7), then the plant where it models the mechanism, then X calibration where neither can show it)

| Card | Option | Do | Unlocked by | Done when (offline) |
|---|---|---|---|---|
| C2a | `--optimum-gear-ahead` | **The gear for the corner ahead:** from the braking start of each corner (the plan's peak before its minimum), the target is the gear that gains most speed over the 2 s after the plan's next minimum, including the shift loss of any upshift needed in that time (`cargears` with the measured shift times; 1st allowed where D4 says the grip holds); downshift one gear at a time as soon as the lower gear's rpm at the current speed is at most 0.92 x limit (each with C1's blip); no shift while the lateral acceleration is over 8 m/s^2 **after** the target is reached; no downshift after the minimum unless the gear is 2 or more short; upshifts by the existing limiter rule; the shared chooser stays in charge on hand-back, in the pit lane and on the out lap; reads `optimum`'s pedals (F3a) | D2, F3 | unit test on synthetic approaches; replay on 5.19: the target gear reached before turn-in at 90 percent of corners where the rpm allows, and the full-throttle downshifts fall from 8.5 to under 1 a lap (replayed) |
| C1 | `--optimum-blip S` (heel-and-toe allowed by the user, 2026-12-09) | **Rev-matched downshift:** at each C2a downshift, a throttle stab while the brake is held, to the rpm the lower gear needs at the current speed: level from the `.hdc`'s `DownshiftBlipThrottle` 0.50, length S (start 0.2 s; the pedal needs about 0.25 s to reach 0.95, P0v), commanded so the throttle is up while the gearbox is in neutral, ended early when the rpm reaches the target, calibrated in X1; input rates unchanged | D2 | unit test of the timing; X1: rpm within 10 percent of the lower gear's at engagement, rear wheel speed not under 0.95 x the cruise ratio (P0f's 0.76 to 0.93 is the before) |
| C2b | `--optimum-gears FILE` | **Planned shifting:** follow P2's schedule by path distance; guards: no downshift if the lower gear's rpm would exceed 0.97 x limit; the limiter upshift kept; the shared chooser on hand-back | P2 | replay: the schedule followed within one sample of distance; its predicted time gain against C2a printed |
| C3 | `--optimum-brake2` | **Threshold braking:** a braking-point event from M1's map at the measured speed and the approach's curvature (combined limit, trail braking into the turn); until the point, the pedal law may not brake for the plan's earlier zone; the pedal goes to the threshold through M1's inverse mapping at the rack model's rate; front- and rear-lock guard (slip past peak by 0.05 releases 0.05 to 0.1 pedal, re-applies); the release follows the plan's trail; speed feedback trims only near the end of the zone | D3, M1, C7 | replay: the braking points of 5.19's zones and of 5.21's x -1004 approach; plant: stops from 60 to 25 m/s end within +0.5 m/s with the human-like rack; X2: a forced lock released within the measured latency |
| C4 | `--optimum-traction K` | **Traction governor:** throttle reduced smoothly while the rear slip ratio exceeds the tyre's peak at the wheel's load by K (default 0.05), restored at the pedal model's rate; unloaded wheels, kerbs and shifts ignored (T3's flags); flying laps only | D4, M2 | replay: where it would cut on 5.19 and E1's logs, and no cut in normal running; X3: slip within peak + 0.08 on a hard exit |
| C5 | `--optimum-ff-model` | **Steering feedforward from M5** in place of 1.6 x L kappa, composed before the one clip (F5); `--optimum-ff` then multiplies the model (default 1.0) | M5, F2, F5 | replay: command against steering slope 0.95 to 1.05 across all speed bands; plant oracles pass at 100 Hz with the measured jitter |
| C6 | `--optimum-fb-phase` | feedback gains and lookahead per corner phase if D6 shows a phase-specific bias after EF1, EF2 | D6, D11 | plant oracles pass; bias halves on the plant with the fitted model |
| C7 | `--optimum-brake-guard` | **Braking-feasibility envelope:** every loop, for each speed constraint ahead within the stopping range (not only the next minimum), the distance needed at M1's threshold under the combined limit, with the input delay and pedal rise (D9) and a 5 percent reserve, against the distance left; brake now when any becomes infeasible | M1 (first version: the measured linear part), D9 | replay of 5.13, 5.20 and 5.21 fires at least 0.5 s before the off-track and on 5.18 and 5.19 on no lap; **plant:** an approach 2 m/s too fast is brought to the minimum within +0.5 m/s with the guard and not without it |
| C8 | `--optimum-warmup` (**ask the user first**) | out-lap warm-up: hard braking zones and weaving on the straights within the limits; flying laps unchanged | D5, D13 | out lap only; front temperature at the start of flying lap 1 reported |
| C9 | none (analysis) | consistency: each recurring slow lap's cause (D8) fixed at its cause | D8 | a cause per slow lap written |
| C10 | gains | tracker and pedal-law gains retuned at the measured timing, only if D11 says so | D11 | plant oracles pass at the measured period and jitter |
| C11 | `--optimum-temp` | state-dependent margin from the measured tyre temperatures (M4) for lap 1, not a constant | M4 | lap-1 plan printed against lap-2 plan |
| C12 | per finding | the cause of each costly supervisor action, and the coordination of brake release, turn-in and throttle build against the front and rear grip in use (D14); **anticipation:** the throttle-on command leads the plan's throttle-on point by the pedal's measured rise (about 0.1 to 0.2 s), as a driver anticipates, the input model's rates unchanged; one mechanism per screen | D14, F3b | replay shows the action no longer fires where it cost time, and still fires on 5.13, 5.20, 5.26's off-track laps |
| C13 | conditional | local receding-horizon adaptation with `horizon`'s solver around `optimum`'s path and speed (the next seconds re-planned from the actual pose, speed and sideslip); human-like inputs; bounded compute and a fallback | P7 residuals, M6b, C7 | plant: better tracking and no worse safety than the fixed tracker; else deferred |

Each C card adds its model codename candidate to `scripts/driving_models.json` (unused until its E card passes), its unit test, and its line to
`FEATURES.md`, `CAPABILITIES.md` and `CHANGES.md`; `test_nav_guards.py` still passes after any edit of `gtr2-drive-lap.py`.

## 11. Phase X, E and L: game sessions

### 11.1 X: calibration sessions (never evaluation; shortest run that measures the quantity)

| Card | Measures | How | Stop |
|---|---|---|---|
| X1 | blip: rpm at engagement against the lower gear's, rear wheel speed, for blip lengths 0.15, 0.2, 0.25 s (the pedal's rise is about 0.25 s) | B_cur with C2a and C1 on, 3 flying laps per length | a rear slip under -0.3 or a spin |
| X2 | brake threshold: deceleration and slip ratio per pedal level 0.8, 0.9, 1.0, straight approaches only, by speed band | C3 with a capped threshold per session, C7 on | any slip past peak by 0.1 for 0.2 s, or an off-track |
| X3 | rear peak slip on exits in low gears | C4 in observe mode (logs where it would cut, does not cut), with C2a | a spin or an off-track |

### 11.2 E and L: evaluation screens (one mechanism each; the same day's E0 first; pass by the user's rule, section 3.2)

| Card | Screen | Mechanism check (reported) | Then |
|---|---|---|---|
| E0 | B_cur, each game day and after any change to the game folder or setup | mean within 0.4 s of B_cur's record (otherwise record the conditions and continue); F7's read check logged (until EF7 passes it measures the race on the base) | n/a |
| EF7 | F7 (`--publish-once`) on B_cur at the old loop rate | the read check shows no read of an intermediate command; the received throttle against the command on exits (P0v); no brake at the axis with a zero command; rear slip on low-gear exits (T3 if ready, else rear wheel speed against ground speed) | repeat; becomes B_cur on a pass, or as a fix if not slower by over 0.1 s; an exit spin goes to D4 and C4 (section 13) |
| EF1 | `--loop-hz 100 --axis-hz 100` on B_cur after EF7 (existing options; F1's conversions done, the base's per-second behaviour kept) | loop 10 ms, fresh frames on nearly every loop, the read check clean, the game core's CPU share not raised, tracking RMS and steering activity against E0 | repeat; becomes B_cur on a pass, or as a fix if not slower by over 0.1 s |
| EF2 | F2 (tracker reference) | `dpsi` steps gone, steering-rate RMS and lateral RMS in slow corners against E0 | repeat |
| EF4 | F4 (pedal-law timebase and anti-windup) | no overshoot after governor lifts | repeat |
| E1 | F3a + C2a + C1 (the gear for the corner ahead, its inputs and its blip; with C4 if D4 asked for it) | full-throttle downshifts under 1 a lap, the target gear at 90 percent of minimums, the blip's rpm match | repeat; becomes `optimum-h1` after ABBA block 1 |
| E1b | C0 re-fitted on E1's logs (`gtr2-optimum-plan.py --files`) in place of 5.19's `v_lam` | the plan's exit speeds against E1's | repeat |
| E2 | C3 + C7 (threshold braking with its guard), the threshold from D3 and X2 | achieved deceleration against M1's threshold in the main zones; C7's interventions counted | repeat; ABBA block 1 (EF, E1, E1b, E2 cumulative against B_ref) |
| E3 | C4 (traction), if not already in E1 | slip held near the peak, no cut in normal running | repeat |
| E4 | C5 (+ C6, C10 if unlocked) | lateral RMS on flying laps against plan G's 0.4 m gate | repeat; ABBA block 2 |
| E5 | P1's plan in place of `v_lam` with every passed card | the lap against P1's prediction (the ladder-prediction gate on the new model) | repeat |
| E6a | C8 warm-up (if unlocked and allowed) | flying lap 1 faster, laps 2 to 6 not slower | repeat |
| E6b | C11 (state-dependent lap-1 margin) | lap 1 against the prediction | repeat |
| E7 | P3's path if exported (with P4's margins fixed for the screen) | the lap against the prediction | repeat |
| E8 | C12 and F3b fixes (one per screen) | the cause no longer fires where it cost time | repeat |
| E9 | P8 or C13 (conditional) | prediction and safety | repeat |
| L1 | **ladder on the C1 plan** (the capability model's speed toward the executable limit in steps of 2.5 percent), bisection after the first failure, guarded by C7; never a hand-placed zone | each rung within 0.5 s of prediction | M3 at 1:50.8, then towards M4 |
| L2 | ABBA block: best model against B_ref | same sign in both pairs, every session clean | model saved (`optimum-h<n>`) |
| L3 | paired promotion against `designed` and `horizon` (`gtr2-paired.py --pairs 2 --laps 10`); then an extended reliability run (30 or more clean laps in a row) before calling it reliable | as plan G | promotion recorded |
| L4 | learning revisited (optional): an in-run margin from the capability model (slip angle over the tyre's peak at the measured load) instead of grip readings; upward only where the margin is over 15 percent and the section is not at full throttle; no memory between events | after L1 | learning then trial beats the flat model by the user's rule | or stays off |

After every session: R1 (the sector ledger against E0 and B_ref) so each change's effect per sector is on record.

## 12. Phase R: records (continuous)

| Card | Do |
|---|---|
| R1 | after every session, failed and stopped ones included: `gtr2-optimum-diag.py ledger` on it; per-sector deltas against the day's E0 and B_ref, with mechanism and residual, into section 14.3 |
| R2 | `docs/current-mission.md`: one row per card and per session (H.n, X.n), with commit and resolved rates |
| R3 | `docs/session-handoff.md` "Now": the card in progress, the next one, the incumbent |
| R4 | `knowledge/topics/optimum-plateau.md`: D-phase and F-phase findings as facts with sources, hypotheses marked as such; summary line in `knowledge/SUMMARY.md` |
| R5 | plan G section 7 gate table: the ladder-prediction gate redefined as M6a and M6b; the tracking gate kept at 0.4 m |
| R6 | dividends: if EF7, EF1, F2 (commands, timing, tracker), C2a/C1 (gears) or C3/C7 (braking) pass, a separate card offers them to `designed` or `horizon`, screened on its own; F7 first, since `horizon` also writes after `designed` and runs both loops at 10 ms, where the read window can lock in phase |
| R7 | setup memo (no changes; read the setup file in use, read only): gearing that puts the slow exits in the torque band (D2), rear brake setting from D3's lock axle, differential power, coast and preload from D4, front tyre warm-up from D5 (pressures, camber, ducts), wing from D7's high-speed margin, fuel load; each with P7's (or D15's) predicted effect, for the user to decide. Brake pressure is at its maximum already (P0g) |
| R8 | budget: game time per card and per passed change, the information each session gave, reasons for each rejection; reconsidered after each phase |

## 13. Kill and redirect

| Finding | Then |
|---|---|
| EF7 is not faster | keep it as a fix if not slower by over 0.1 s (the game should receive what the driver computed); continue with EF1 |
| EF7 spins or goes off on an exit | D4 on its logs (rear slip on low-gear exits), then C4 screened with F7 before EF1: `designed`'s leaked lifts were acting as a traction control |
| EF1 is not faster | keep the 100 Hz loop as a fix if not slower by over 0.1 s (the controllers were designed for it), record it; continue with F2 |
| EF1 or EF2 oscillates | the plant oracles at the measured timing (D11), then C10; never a blind gain change |
| D2 shows the exits are already in the right gear | drop C1, C2a, C2b, X1, E1; H2 leads |
| X1 shows the blip cannot be made safe | C2a without C1: downshifts only where the engine-braking margin allows without a blip (lower gear rpm at most 0.80 x limit, rear braking margin from D3), the rest before the braking zone ends with the brake eased; expected gain about half |
| D1 puts the loss to the AI at the corner minimums | P3, P4 and those sections' lambda lead; H1 to H3 cards deferred |
| None of the defects or hypotheses holds | stop after phase D; write D15 and ask the user for direction |
| M6a or M6b fails twice | keep `v_lam` (re-fitted per E1b); run the F, E1 to E4 cards on it; after E2 a guarded ladder on `v_lam` (C7 on) is allowed in place of L1 |
| A C card fails its offline check twice | blocked; the next card in priority continues |
| An E screen goes off at a new place | attribution first (D3, D4, D6, D14 tables on that lap), then one fix; never a speed zone |
| Two E screens in a row fail at x -537, x -897 or x -1004 | C7 must pass its plant test and the replay of those laps before any further screen |
| E1 passes but exits spin | C4 joins before the repeat |
| The day's E0 is off its record by more than 0.4 s twice | record the conditions (temperatures, fuel, time of day in the game); compare only within days |
| M3 met | confirm by the repeat and L2, then reassess the loss to M4 (D1 on the new incumbent) before any complex card (P8, C13) |

## 14. Expected path, budget and results

### 14.0 Expected path and budget (planning guesses; each replaced by a measured number)

| Step | Lap (guess, if the defects and hypotheses hold) | Game sessions |
|---|---|---|
| now | 1:52.4 | |
| EF7, EF1, EF2, EF4 (commands, timing, tracker, pedal law) | unknown (0 to 1.5 s); tracking RMS toward 0.4 m | 4 to 8 |
| X1, E1 gears with blip (H1), E1b re-fit | 1:51.0 to 1:51.6 | 4 to 6 |
| X2, E2 braking and guard (H2), ABBA block 1 | 1:50.3 to 1:51.0 (M3 within reach) | 6 to 8 |
| E3 traction, E4 steering, ABBA block 2 | 1:50.0 to 1:50.8 (M3) | 6 to 10 |
| E5 to E7 the C1 plan, path | 1:49.0 to 1:50.0 | 4 to 8 |
| L1 ladder | 1:48.5 to 1:49.5 (towards M4) | 4 to 10 |

A 10-lap session takes about 22 minutes (18 m 44 s of flying laps at 1:52.4); an early stop saves a third to two thirds; an X session 5 to 15
minutes. Offline: about one day to EF7, two more to E1.

### 14.1 Pre-checks and inventory

Section 1.2; F0's table when it runs.

### 14.2 D tables and the D-review (D15)

(empty)

### 14.3 Time-loss ledger and per-sector effects of each session (R1)

| Session / sector | Mechanism | Evidence | Estimated recoverable s | Confidence | Measured delta s | Next / decision |
|---|---|---|---|---|---|---|
| (none yet) | early braking, low deceleration, gear, late throttle, avoidable limiter, tracking, line, kerb, unexplained | | | | | |

Sign: a positive loss is recoverable time; a negative delta is faster. Per session: the measured lap delta, the sum over sectors, and the
residual. Overlapping estimates are never added.

## 15. Sources

Reviews (not committed; their content is merged here after checks): the draft plan H (outside review of commit `8e26766`); the second outside
review (two notes and a proposed "plan H+", written from the public repository at `aa510e4`). Repository: `docs/current-mission.md` and
`docs/optimum-plan-g-ledger.md` (plan G rows, "Shadow timing gate"); `docs/session-handoff.md` ("Scope and user rules in force");
`docs/optimum-implementation-plan-7.md` (sections 1, 4, 7, 9, 14, 15, G7, G12); `docs/fourth-model-plan.md` (milestones);
`scripts/gtr2_driving/optimum/carbook.py` (`BRAKE_SCALE`, `GGV_GRIP`, `_ggv`), `longitudinal.py` (`DT`, the integral), `tracker.py` (nearest
sample, preview, clip); `scripts/gtr2_driving/cargears.py`; `scripts/gtr2_driving/telemetry.py` (axes); `scripts/gtr2_driving/horizon/plant.py`,
`fulllog.py` (row before control); `scripts/gtr2_driving/inputs.py` (`RackModel`); `scripts/gtr2-drive-lap.py` (`analog_loop` and `drive_analog`, `--loop-hz`, `--axis-hz`, the 20 ms sleep, the pedal writes, the slip governor,
the `--gear-opt` branch, the `optimum` block, the later-braking callback). Game files (read only): the MC12's `.hdc`, the profile's `.PLR`.
Logs: `full_20261209_185921.csv`, `optimum_20261209_185921.csv` and `cpu_20261209_185922.csv` (5.19); `full_20261208_211324.csv`, `_212815.csv`, `_215055.csv` (`horizon`
at 100 Hz); `ai_imola_mc12.csv`. Engineering references for M5, P3 and P8: Kapania and Gerdes (feedback-feedforward steering at the limits);
Kapania, Subosits and Gerdes (two-step racing trajectories); TUM's global race trajectory optimisation and lap-time simulation (to study, not
dependencies).
