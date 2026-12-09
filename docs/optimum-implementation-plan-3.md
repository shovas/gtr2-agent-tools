# `optimum`, implementation plan C: the technical specification (2026-12-08)

> **Superseded on 2026-12-09 by plan G** (`docs/optimum-implementation-plan-7.md`), which merges plans A to F and is the plan to execute. This file is kept as the record of how the plan developed; do not execute it.

Status: **plan, nothing built or run.** The third implementation plan for the design in `docs/fourth-model-plan.md` (revision 1, the user's, unchanged).
Plan A (`docs/optimum-implementation-plan.md`) follows the design's steps; plan B (`docs/optimum-implementation-plan-2.md`) is work packages with
stop points. Plan C is the **engineering specification**: the equations and algorithms each module implements, the data each one owns, the test
oracles with expected values, the measurement statistics behind every gate, a runbook for each game session, and the first commits in order.
Where it disagrees with A or B it says so (section 12).

## 1. New measurements for this plan (2026-12-08, offline, read only)

**Road width from the AIW** (`trackmap.Track`, 947 main waypoints, lap 4906 m): total width median 11.5 m, minimum 10.5 m, maximum 37.8 m. Per 100 m in
the slow corners (left half, right half):

| From | Left | Right | Note |
|---|---|---|---|
| 300 m | 5.7 to 6.2 | 4.2 to 4.8 | |
| 1000 m | 5.7 to 7.6 | 4.3 to **12.8** | wide run-off counted as road |
| 1300 m | 5.7 to 5.8 | 4.7 to 4.8 | |
| 2400 m | 5.8 to 6.5 | 4.8 to 5.9 | |
| 2500 m | 4.7 to 6.9 | 5.2 to **12.3** | the `horizon` grass failures were here |
| 2600 m | 5.5 to 8.2 | 4.8 to 7.2 | |
| 3000 m | 4.8 to 5.0 | 5.5 to 5.6 | chicane entry, narrow |
| 3100 m | 4.9 to **30.0** | 4.9 to 13.1 | chicane exit, the boundary is far beyond the paved road |
| 3800 m | 5.4 to 7.2 | 5.2 to 6.1 | |
| 4000 m | 5.7 to 9.9 | 4.7 to 7.7 | |
| 4500 m | 4.9 to **18.6** | 4.0 to 11.9 | the 4500 m cluster |

Consequence: in the very places with the largest time loss, the judge's boundary line lies metres beyond the paved road. **The corridor cannot be the
boundary plus overhang there; it must be cut at the drivable surface.** Plan C makes the surface map the first build item of the corridor, not an
afterthought (section 4.2).

**Room the present line leaves.** `--line-opt-margin` (default 1.2 m) bounds the car's **centre**: `racingline.optimise` limits the offsets to the
road width minus the margin and does not subtract half the car's width, although the option's help text speaks of the car's side (corrected
2026-12-08 from plan D's check; the first version of this paragraph said the centre sits about 2.0 m inside). The legal limit of the centre is
1.015 m *beyond* the line (wheel meshes: the rear track-side tyre is the last to leave). Where the surface allows it, that is about **2.2 m more per
side**: on an 11.5 m road the centre's range grows from about 9.1 m to about 13.5 m. For
a symmetric corner of deflection angle phi taken on a constant arc, the radius grows with the usable width roughly as w / (1 - cos(phi/2)), so this
alone could explain most of the radius ratio of about 2 found against the AI (design section 3.1). This is a geometric estimate, not a lap time.

**Spread of a measured lap time.** From the 2026-12-08 sequences: trial means (laps 2 to 6) 1:57.2 to 1:57.8, standard deviation of a trial mean
about 0.25 s; single laps scatter 0.3 to 0.7 s. Used in section 9.

## 2. Architecture as code

```
scripts/gtr2_driving/optimum/
    __init__.py
    carbook.py        CarBook: game files -> forces, loads, g-g-v, brakes, engine, handling
    surface.py        per-metre surface class beyond each line (meshes + logged ground names)
    corridor.py       Corridor: per-metre centre limits, exact-judge check, margins
    qp.py             banded box-constrained QP (ADMM), numba
    trajectory.py     stage A (two-step), optional stage B; Trajectory
    tracker.py        steering law, numba
    longitudinal.py   pedal and gear law
    envelope.py       stability envelope
    learn.py          event memory of outcomes, re-plan input
    worker.py         solver process (stdin packets, stdout plans), like horizon/shadow_worker.py
    adapter.py        the one object gtr2-drive-lap.py talks to
scripts/gtr2-optimum-audit.py     scripts/gtr2-optimum-plan.py     scripts/gtr2-optimum-check.py     scripts/test_optimum.py
```

Dependencies: numpy and numba (pinned), standard library for the readers. Nothing in the package imports from `horizon` except `planner.py` (stand-in
speed model), `plant.py` (offline plant) and `grip.py` (attribution helpers); `designed` code is not imported.

## 3. Coordinates and units

Lap distance s in metres along the AIW main chain (`Waypoint.dist`). Lateral offset n in metres, positive to the road's right (as `Track.lateral`).
World x east, z north (telemetry); heading as `follower.yaw_of`. All internal arrays sampled every `DS = 1.0` m (4907 samples); trajectories are
periodic (index wraps). Speeds m/s, accelerations m/s^2, angles radians inside the package and degrees only in logs and reports. Steering command
-1..1 full lock, positive right; pedals 0..1.

## 4. Module specifications

### 4.1 `carbook.py`

Inputs: car key; wing, pressure and brake settings read from the setup the session uses (the garage file the launcher installs; if unreadable, the
`.hdc` `*Setting` defaults, said in the log).

- **Readers.** `.hdc`, `.tyr`, `.eng`, `.grb` as bytes, `latin1`, keys by regular expression on `^\s*Key\s*=`; sections by `[NAME]`; per-axle
  compound blocks of the `.tyr` taken in file order (front, then rear). A `*Range=(min, step, count)` with a `*Setting=k` gives `min + step * k`
  (to be confirmed against one garage screen in WP0 of plan B; the audit prints both).
- **Static loads.** m = `Mass` + fuel mass (fuel 0.74 kg/L times the setup's fuel), CG height `CGHeight`, rear share `CGRear`; checked against the
  measured 1274 kg.
- **Aero.** Downforce front and rear and drag as `c * v^2` from the wing, body and diffuser keys at the session's settings, with ride height taken at
  the setup's static value (diffuser height terms ignored in v1; recorded as a known simplification). **Check:** total load against the measured
  12446 + 2.512 v^2 N within 3 percent over 20 to 70 m/s; if it fails, the aero coefficients are scaled to the measurement and the scale is logged.
- **Tyre.** Per axle, normalised curves C_lat(sigma), C_brk(kappa), C_acc(kappa) from the tabulated data; peak friction
  mu(Fz) = DryLatLong times the load sensitivity `LoadSens=(slope, final mult, final load)` (linear from 1 to `final mult` at `final load`, read as
  documented in the design's sources 9 and 10, then fitted: see the check); peak slip from `LatPeak=(at low load, at high load, load)` by linear
  interpolation in load; speed effect from `SpeedEffects`; temperature factor 1 at `Temperatures[0]` (90 C) falling with distance from it (shape
  fitted to logged temperature and force, v1: a quadratic with one parameter). Combined slip by the friction ellipse on normalised slips
  (sigma / sigma_peak, kappa / kappa_peak). Axle force = sum over its two tyres with lateral load transfer
  dFz = m ay h / track (roll stiffness split from the anti-roll bar and spring settings in v2; v1 splits by the static share).
- **Envelope.** g-g-v: for v in 10..85 m/s step 1 and for 72 directions of (ax, ay), the largest acceleration both axles carry at their loads, with
  drive limited by the engine (`cargears.load` torque, gears, rear-wheel drive) and braking by brake torque `BrakeTorque` times pressure and bias.
- **Handling.** The understeer gradient K(v) for the steering feedforward: delta_ss = L kappa + K(v) ay, from the axle cornering stiffnesses
  (slope of the curves at zero slip times load).
- **Check (gate).** On held-out full logs: axle lateral force against the book at the logged slip and load, R^2 rear at least 0.95, front at least 0.90;
  if not, fit a scale and a peak-slip shift per axle (two numbers each) and report the fitted values; if still not, use `horizon/model.py` for the tyres.

### 4.2 `surface.py` and `corridor.py`

- **Surface map (built first).** Two sources: (1) the track meshes' material names along cross-sections every 2 m out to the boundary line on each
  side (`gmt.py`, `mas.py`; classes: road, kerb, paint, run-off paved, grass, gravel, structure); (2) the logged per-wheel ground names
  (`*_surface` columns of the full logs) at their positions. Where the two disagree, the log wins and the place is listed. Output per metre and side:
  the distance from the centre line to the first non-drivable surface (`paved_left`, `paved_right`).
- **Centre limits.** `left(s) = min(boundary_left(s) + O, paved_left(s) - h_side, structure_left(s) - h_side)`, the same on the right, where
  O = 1.015 m (legal overhang, section 1) and h_side = 0.82 m (half the car's width: on a non-drivable surface no tyre may go beyond the paved edge).
  Then subtract the margin m(s).
- **Margin.** m(s) = max(m_min, k * sigma_e(s)), sigma_e the measured lateral-error spread in that 20 m segment in this event; before any
  measurement m = 1.0 m; k = 2.5 (covers a two-sided 99 percent band of a normal error); m_min = 0.3 m. All three are starting values written in
  the log.
- **Exact check.** `Corridor.check(traj)`: for every metre, the four tyre rectangles at the planned heading (`limits.car_wheels`) against
  `limits.Boundaries.side`; any metre with all four beyond is a violation. Every trajectory is checked before use; a violation lowers the
  limit there by the excess and re-solves.

### 4.3 `qp.py`

Problem: offsets n in R^N (periodic), minimise sum_i w_i (kappa_i(n))^2 with kappa linearised about the reference path:
kappa_i ~ kappa_ref_i + (n_{i-1} - 2 n_i + n_{i+1}) / DS^2 + kappa_ref_i^2 n_i, subject to left_i <= n_i <= right_i.
The Hessian is pentadiagonal and periodic. Solver: ADMM with x-update by a cached banded Cholesky (periodic correction by Sherman-Morrison),
z-update by clipping, rho adapted every 25 iterations; stop at primal and dual residuals under 1e-4 m or 2000 iterations. Numba for the inner loop;
the plain numpy version is the reference. Oracle: a dense active-set solve on N = 200 problems agrees within 1e-3 m.

### 4.4 `trajectory.py`

Stage A (Kapania, Subosits, Gerdes; design source 3), per iteration:
1. **Speed profile** on the current path: v_max(s) from the g-g-v at ax = 0 and the path curvature (fixed point in v because downforce grows with v);
   forward pass with the envelope's ax_max(v, ay), backward pass with ax_min(v, ay); periodic (two laps, keep the second).
2. **Path update**: weights w_i = 1 + beta (v_max_i - v_i)^+ / v_max_i, then `qp.min_curvature`, then the exact check.
3. Stop when the lap estimate changes by under 0.02 s or after 8 iterations.
Outputs per metre: n, x, z, heading, kappa, v, ax, ay, beta (sideslip from the handling model), delta_ff, throttle_ff, brake_ff, gear (best gear
by `cargears.best_gear`), and `lap_time`, `section_times(250)`. A per-segment speed scale lambda(s) multiplies v and is applied before the
backward pass (so braking points move with it).
Stage B is not specified here; it is built only if the section analysis after the sequences shows a model-type loss and a solver is available.

### 4.5 `tracker.py`

At each loop (100 Hz) with state (x, z, psi, u, w, r) and the trajectory:
- find s by projecting the position on the path (windowed search from the last s);
- preview distance d_p = u * tau, tau re-fitted in the shadow session (start 0.30 s);
- feedforward wheel angle delta_ff(s + d_p) = L kappa + K(u) ay_plan (Kapania and Gerdes, design source 1);
- lookahead feedback: e_la = e + x_la * (dpsi + beta_plan), x_la = 10 + 0.3 u m (start), delta_fb = -k_p e_la with k_p from a target closed-loop
  bandwidth of 1.2 rad/s (the value `designed` uses) and the steering gain table;
- yaw damping: -k_r (r - u kappa);
- command = (delta_ff + delta_fb) / `follower.steer_gain(u)` - damping, clipped to -1..1; the rack model and the human steering rate (2.22 full lock
  per second, wheel device) shape it downstream as today.
Logged every loop: e, dpsi, delta_ff, delta_fb, feedforward share |delta_ff| / (|delta_ff| + |delta_fb|).

### 4.6 `longitudinal.py`

- target ax from the trajectory at s + u * tau_p (pedal lag, start 0.15 s); throttle_ff from the engine force needed (drag included) in the planned
  gear; brake_ff from the brake torque needed; speed feedback k_v (v_plan - v) added;
- threshold braking: brake pedal rises at the rack model's limit to brake_ff; a front lock guard from wheel rotation against ground speed (the
  `*_rot` columns) releases by the excess slip;
- trail release: brake follows the planned ax as ay grows (the plan's friction ellipse already gives it);
- exit: throttle onset at the plan's point, a rear slip governor at 90 percent of `LongPeak`'s peak slip;
- gears: planned gear; downshift only where the plan's rear force reserve covers the engine braking; blip if auto-blip is off (WP0 of plan B).

### 4.7 `envelope.py`

Sideslip beta and yaw rate r against limits from the handling model: beta_max = atan(rear peak slip angle) + margin, r_max = mu g / u. Outside: steer
by the tracker with feedforward off and the pedals released for 0.3 s; if still outside after 0.5 s, hand back to `designed`'s recovery. Every trip
logged with the cause.

### 4.8 `learn.py`

Per 20 m segment and per lap: grip scale g_s = delivered axle force / book force at the same slip and load (rows with informative slip only, as
`horizon/grip.py`); tracking spread sigma_e; response error (yaw rate against the book's prediction over 0.5 s); braking scale (achieved over
planned deceleration in braking zones). Update by exponential averaging with weight 0.3 per lap, bounded to 0.85..1.10 per lap step. A slide whose
force at the peak matched the book changes the plan (lambda down 0.02 there), not g_s. Memory lives in the process and in the sequence's file
(`runs/optimum_memory.npz`) only while a sequence runs; the explorer deletes it when the sequence ends or is void.

### 4.9 `worker.py` and `adapter.py`

- Worker: started at session start with the car key, the track and the memory file; solves stage A (the first solve during the out lap), writes the
  trajectory as one binary message (arrays, about 4907 x 14 floats, under 600 kB) to stdout; re-solves between laps when `learn.py` changed the
  scales; never blocks the driver.
- Adapter: `feed(t, tel, shared)` (packets as `horizon/shadow.py` does), `ready()`, `steer_at(now)`, `target_speed(s)`, `pedals_at(now)`,
  `hand_back_reason()`. `gtr2-drive-lap.py` calls it at the three hooks (steering dispatch, target speed, the horizon override place), only when
  `--follower optimum` or `--optimum-shadow` is set.

## 5. Command-line options (all new, all prefixed)

| Option | Default | Meaning |
|---|---|---|
| `--follower optimum` | | `optimum` steers on flying laps; `designed` drives the out lap and hand-backs |
| `--optimum-shadow` | off | compute and log only |
| `--optimum-scale X` | 0.85 | global speed scale lambda |
| `--optimum-scale-ladder` | off | raise lambda per segment by the rule in section 8 |
| `--optimum-pedals` | off | the pedal law replaces `designed`'s target-speed pedals |
| `--optimum-margin M` | 1.0 | starting corridor margin, m |
| `--optimum-learn NAME`, `--optimum-trial NAME` | | sequence memory (write, read only) |
| `--optimum-no-numba` | off | the plain reference path (printed at start) |

## 6. Test oracles (`scripts/test_optimum.py`)

| Test | Input | Expected |
|---|---|---|
| reader | MC12 files | `DryLatLong` front (1.872, 1.909), rear (1.966, 2.020); `Mass` 1250; rev limit 7400; lateral curve peak 1.0 at index 11 |
| circle | radius 50 m road, width 10 m | offsets all equal (the circle is already minimum curvature) within 1e-3 m |
| stadium | two 40 m half circles, 200 m straights, width 12 m | the path uses the outside on entry and exit, apex at the inside edge, radius larger than 40 m by at least 5 m |
| chicane | S of two 20 m arcs, offset 6 m, width 14 m | the path is straighter than the centre line; curvature peak at most 0.6 of the centre line's |
| QP | random banded problems N = 200 | agrees with the dense solve within 1e-3 m |
| corridor | logged clean laps (two sessions) | no position outside; logged off-tracks all outside |
| exact check | a synthetic car at 1.00 m and 1.03 m beyond a straight line | legal, then off |
| speed profile | constant-grip circle, no aero | v = sqrt(mu g R) within 0.1 m/s |
| tracker | the plant on a straight with 1 m initial error | error under 0.1 m within 3 s, no overshoot over 0.3 m |
| numba | tracker and QP | compiled and plain agree within 1e-6 |

Modes: quick runs all but the logged-lap corridor test; normal adds it and the closed loop at 0.95; full only on request.

## 7. Session runbook (each in-game session)

1. `git status` clean in both repositories; `Tools\DocumentsGTR2.ps1` drift check.
2. Write the pass rule and the run count in this file **before** the session.
3. Launch through `gtr2-explore.py` (which uses the launcher): e.g.
   `scripts\.venv\Scripts\python.exe -I scripts\gtr2-explore.py --kind none --laps 10 --offtracks 1 --extra="--follower optimum --optimum-scale 0.85" --run`.
4. Watch `gtr2_ui/runs/live_status.json` and `events_live.log` at least once a minute; the stop condition is the first off-track.
5. Afterwards: `git checkout -- UserData ReplayData` in the game folder; record lap times (m:ss.s), off-tracks, hand-backs, loop period, lateral
   error, feedforward share, in this file and `docs/session-handoff.md`, whether pass or fail.

## 8. Speed ladder rule (no per-place constants)

After each clean learning session, per 20 m segment: raise lambda by 0.02 if grip use (combined acceleration over the envelope) was under 0.92 on
every lap and the lateral error stayed under half the margin; hold it otherwise; lower it by 0.02 where a slide or a hand-back happened. Bounds
0.85..1.00. The rule uses only measurements made in the event; the starting value and the step are recorded.

## 9. The statistics behind the gates

With a trial-mean standard deviation of about 0.25 s, comparing two settings of n trials each detects a difference d with 80 percent power at
5 percent two-sided when n >= 2 (1.96 + 0.84)^2 (0.25 / d)^2:

| d (s) | trials per arm |
|---|---|
| 1.0 | 1 |
| 0.5 | 4 |
| 0.3 | 11 |
| 0.1 | 98 |

So the milestone gates (M1 to M4, seconds apart) need one or two sessions each, while the user's sequence rule ("at least 0.1 s under the base") cannot
be shown with three sequences unless the gain is large. Plan C keeps the user's rule as written and adds a note to every such result saying how
large a difference three sequences can resolve (about 0.4 s against a fixed base value, about 0.6 s against a second measured arm). Reliability: with p the per-lap off-track rate, the chance of 10 clean laps in a row
is (1 - p)^10; 10 of 10 clean bounds p under about 0.26 at 95 percent, so reliability claims come from pooled laps across sessions, reported with
their bound.

## 10. Order of commits (the first ten)

1. `improve:` `gtr2-optimum-audit.py` (car keys, settings, aid keys including `Antilock Brakes`, dependency probe) and its README line.
2. `docs:` audit result in this file.
3. `improve:` `optimum/qp.py` with the QP oracle test; `test_optimum.py --mode quick` skeleton.
4. `improve:` `optimum/surface.py` (mesh materials and logged ground names) with its report.
5. `improve:` `optimum/corridor.py` with the exact check and the corridor tests.
6. `improve:` `trajectory.py` stage A on the stand-in speed model (`horizon/planner.py`); `gtr2-optimum-plan.py` with the control path.
7. `docs:` tracer result and the go/stop decision (plan A step T, plan B D1: at least 2.0 s predicted gain over the control).
8. `improve:` `carbook.py` readers and the aero and load check.
9. `improve:` `carbook.py` tyre law and g-g-v with the held-out fit; `gtr2-optimum-check.py --carbook`.
10. `docs:` car book result; trajectory re-run on the book.
Each followed by `changelog:` where the policy requires it; `FEATURES.md`, `CAPABILITIES.md`, `DEPENDENCIES.md` kept in step.

## 11. Failure modes and responses

| Symptom | First diagnosis | Response |
|---|---|---|
| plan not ready at flying lap 1 | worker log, solve time | `designed` drives; optimise the solver; never shorten the plan |
| lateral error grows in one segment every lap | feedforward share there, response error | model correction (handling K), then margin; not a speed zone |
| off-track on a wheel on grass | surface map at that place | surface map fix, re-solve |
| arrives too fast at a braking zone | achieved against planned deceleration | brake model scale (learned), pedal timing |
| spin on exit | rear slip against governor, gear | governor threshold from `LongPeak`, gear plan |
| loop period over 12 ms | profile | compile the hot path, move work to the worker |

## 12. Differences from plans A and B

| Point | A | B | C |
|---|---|---|---|
| Corridor | boundary plus overhang, surface later | the same, surface in WP5 | surface map first: the AIW boundary is 7 to 25 m beyond the paved road at 1000, 2500, 3100 and 4500 m |
| Speed-model test in the game | with the new path | alone on `designed`'s line (`--plan-file`) | as B |
| Gate statistics | not stated | not stated | power table; three sequences resolve about 0.4 s against a fixed base |
| Formulation | described | described | equations, solver, oracles with expected values |
| First commits | listed by step | by package | ten commits in order |

Rules (from `CLAUDE.md`): Simulation mode, no aids; human-like input models unchanged; track limits by geometry only; never the AI's path; no blanket
constants; no stored maps between events; outcome memory only; live logs and stop conditions; m:ss.s and Celsius; commit each completed change;
never push without the user's new request, never ask.
