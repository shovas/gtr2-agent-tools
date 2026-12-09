# Current mission

**Mission (user, 2026-12-09):** build the fourth driving model `optimum` by carrying out **plan G**,
`docs/optimum-implementation-plan-7.md`, until it is complete. Plan G is the mission document; this file only points to it and
records the state.

- Read plan G section 14 (execution guide) first, then the card in progress below.
- The user set this as a goal on 2026-12-09: decide alone by plan G's rules and best judgement, review at the end. Plan G's
  "stop and ask" points (section 14.2) become "decide, record the decision and its reasons in plan G and the hand-off, continue";
  game sessions are allowed under the session rules (section 9). Never push without a new push request.
- Superseded plans A to F (`docs/optimum-implementation-plan.md`, `-2.md` to `-6.md`) are records only.

## State

| Card | State |
|---|---|
| 1a audit script | passed (plan G section 1.1) |
| 1b Assists page, confirm session, bases | passed: Simulation locks both aids off; old bases stand; confirm and bases not needed |
| 2a `qp.py` | passed: dense agreement 1.7e-9 (N=200), numba = plain, circle and chicane oracles (ratio 0.52); the chicane needs about 19,000 ADMM iterations (slow but within limits) |
| 2b `surface.py` | passed: materials read from the meshes (`gmt.materials`); Imola map 3.6 s; against 6 earlier runs' logged wheel grounds (validation only) road/road 96.1 %, kerb or road confused 2.3 % (edge cells, wheel-position estimate), grass 0.4 % |
| 2c `corridor.py` | passed: Imola gate against 6 earlier runs (validation only), margin 0: all 1240 off-track samples outside, 99.86 % of clean on-paved samples inside (misses: pit exit at 43 m by 1.2 m on the out-lap, 1079 m by 0.7 m); median width usable 8.6 m (no margin), boundary 10.5, paved 10.2. Side convention: "left" = (-hz, hx) = the side `trackmap.lateral` counts positive and `limits` calls L |
| 2d `carbook.py` readers | passed: DryLatLong front (1.872, 1.909), rear (1.966, 2.020); Mass 1250; rev limit 7400; lateral curve peak 1.0 at index 11 |
| 2e aero | passed: settings read as values (front wing 4, rear 20), coefficient times v^2 in newtons (no 0.5 rho): 2.558 N/(m/s)^2 at the logged rear ride height against 2.632 fitted from 135,830 straight samples of 10 logs (2.8 % low, median load error -0.8 %) and 2.512 in the knowledge base; indexes give -8 %, 0.5 rho -12.5 %. Front aero share 0.43 from the logs |
| 2f tyre law, g-g-v | passed by the fallback: the .tyr as read gives held-out R2 rear 0.908, front 0.845 (gate 0.95, 0.90 not met); a scale and a peak-slip multiplier per axle fitted on 20 logs (front 0.773, 1.00; rear 0.844, 1.10) give held-out R2 0.984 and 0.926 on 10 others. At the limit the book was 10 to 18 % below the logged axle force over mass at 20 to 40 m/s, so the envelope carries GGV_GRIP 1.13 (book 1.72, 1.88, 2.09 g against logged 1.79, 1.82, 2.06 g). Above 40 m/s the logs never reach the limit: unchecked, C0 decides. Braking is brake-torque limited, 1.64 to 1.80 g |
| 2g input-realism audit | passed: plan G section 15.1; steering 2.22 lock/s, throttle and brake 90 % in 0.20 and 0.23 s: human-fast, no change |
| 2h stage A, S5 regression | passed (stage A is better, not just within 0.3 s): same physics and corridor as `racingline.optimise` (1:58.4), stage A with the 0.12 slope as a hard constraint (new `qp.solve_box_diff`) 1:56.7; without the slope 1:47.7. Plan C's speed-gap weights hurt (beta 4: 2:00.4), so beta = 0. ADMM needs up to 20,000 iterations on the early passes (offline, seconds) |
| 2i car book stage A, C0, rules | passed (plan G 15.2): C0 passes with lambda(s) per 250 m (held-out mean -0.07 s, slow sections within 0.17 s); new path legal; predicted gain 6.3 s (lambda), 6.5 s (0.85); full grip 1:41.5. Rules 1 and 2 pass. Budget table, I3 to I5 deferred until the tracker shows what is realisable. Review point: decided to continue (user's standing instruction) |
| 2j tracker and braking | passed: `tracker.py` (feedforward L kappa at a 0.3 s preview, lookahead feedback, yaw damping) on horizon's plant: 1 m step under 0.1 m after 3 s at 15, 30, 45 m/s (0.035, 0.045, 0.076 m), overshoot at most 0.07 m; numba = plain. Plan C's start gains failed (0.35 to 3.8 m); retuned to bandwidth 2.5 rad/s, x_la 2 + 0.9 u, yaw damping 0.05. At 60 m/s the steering rack's limit cycle leaves 0.16 to 0.21 m (input model kept as is). `longitudinal.py` braking: feedforward from the plan's deceleration over the book's brake limit, speed feedback and integral against the plan here; on the plant planned 10 and 13 m/s^2 stops end within +0.4 and +1.0 m/s; 15 m/s^2 saturates the brake (+3.5 m/s): the plant brakes less than the book's 16 to 18 m/s^2, a question for the braking screen (2k). Lock guard, slip governor and gears not yet |
| 2k braking screen (game, optional) | deferred: optional; the plant suggested the book's braking limit (16 to 18 m/s^2) may be optimistic, so it is screened inside the phase 3 sessions' logs first |
| 3a exporter, `--line-corridor` | passed: `gtr2-optimum-plan.py --export scripts/gtr2_ui/runs/optimum` writes optimum_line.json, optimum_path.npz (loads in horizon's `shadow_worker.load_path`; room to the corridor's raw edge, 0.92 m inside the boundary-line room in the median), optimum_plan_085/090.json and control_plan_085/090.json; `gtr2-drive-lap.py --line-corridor FILE` (off by default; `--line-opt-margin` already accepts 0); test_horizon, test_limits, test_nav_guards, test_optimum green |
| 3b sessions 3.1 to 3.4 (game) | next |
