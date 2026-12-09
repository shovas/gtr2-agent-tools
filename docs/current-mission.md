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
| 2i car book stage A, C0, rules | in progress. **C0 first attempt: failed.** Car book point mass (`trajectory.BookPhysics`, g-g-v, drive efficiency 0.82 and drag 0.451 fitted from 369,985 full-throttle samples, gradient from the path's elevation) on 12 driven `designed` flying laps of 2026-12-08 (1:56.4 to 1:58.8): at full grip it predicts about 1:47 on the driven path; one grip scale fitted per lap (0.71 to 0.80, rising through a session as fuel burns and tyres warm) matches the total by construction, but only 9 to 13 of 19 sections per 250 m are within 0.2 s; mean section errors are systematic (+0.53 s at 3750 m, +0.37 at 0 m, -0.32 at 3000 m), spread across laps mostly under 0.2 s. Reading: the control driver is not at a uniform fraction of the limit (its own speed planner shapes the profile), so a uniform-scale limit model cannot reproduce it section by section. Next: calibrate the model per corner type from the logs, or redefine C0's comparison on the sections where the driver is at the limit; decision recorded in the hand-off |
