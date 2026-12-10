# Current mission

**Mission (user, 2026-12-09):** take the fourth driving model `optimum` from its 1:52.4 plateau to M3 (1:50.8) and on towards M4 (1:48.5)
by carrying out **plan H**, `docs/optimum-implementation-plan-8.md` (revision 2, reviewed 2026-12-09). Plan H is the mission document; this file points to it and records
the state, one row per card and per game session.

- **State: paused.** The user asked for the plan to be written and work to pause when it was ready (2026-12-09). Start no card and no game
  session until the user resumes the work. The goal of 2026-12-09 ("decide alone, review at the end") applied to plan G and is paused with it;
  when the user resumes, follow their words then. Plan H section 3, item 6, lists what always needs the user's yes.
- **Reading order when resuming:** plan H section 3 (how to work), section 4 (order, critical path), then the first open card below.
- Plan G (`docs/optimum-implementation-plan-7.md`) and its ledger (`docs/optimum-plan-g-ledger.md`, sessions 3.x to 5.26, paired runs 1 to 7)
  are records. Its passed gates and models stand. Plans A to F (`docs/optimum-implementation-plan.md`, `-2.md` to `-6.md`) are records only.
- **Open question for the user before C1:** heel-and-toe (a throttle blip while the brake is held) for downshifts in braking; plan H
  section 12 has the fallback if declined.
- Never push without a new push request from the user.

## Base

| Item | Value |
|---|---|
| Model | `optimum-g160s40` in `scripts/driving_models.json` |
| Pace | 1:52.5 and 1:52.4 means (5.18, 5.19, game lap times); 40 of 40 clean flying laps on this model (5.18, 5.19, paired run 7); lap noise 0.22 s (std, 5.19 laps 2 to 10) |
| Milestones | M1 1:55.0 lap time met; M2 1:52.6 met; M3 1:50.8 open; M4 1:48.5 open |
| Reference logs | 5.19 `full_20261209_185921.csv`; the AI lap `ai_imola_mc12.csv` (aggregates only) |

## State

| Card | State |
|---|---|
| Pre-checks (plan H 1.2) | done 2026-12-09 (revision 2 corrected the gear mechanism): the shared chooser picks the gear for the speed now and never shifts at 8 m/s^2 or more of **lateral** acceleration, so the car takes the minimums one or two gears high (3000 to 4000 rpm; the AI one or two lower, 1st in three corners) and makes 8.5 downshifts a lap under full throttle, median 1.1 s after the minimum; the game does not blip and the rear wheels slow 15 to 30 percent at braking downshifts; commanded brake never above 0.88, linear; exits 19 % part throttle, mostly not at the plan; fronts 60 to 67 C against rears 80 to 85 C; the plant cannot test gears, lock or wheelspin. H1 (gears) leads |
| T1 `gtr2-optimum-diag.py`, `laps` | open (next) |
| T2 corner catalogue | open |
| T3 slip ratio, r_eff per axle | open |
| T4 clock check | open |
| T5 theoretical best | open |
| T6 off-track stop rule | open |
| T7 replay harness | open |
| D1 corner ledger (AI, plan) | open; runs first after T1, T2 |
| D2 gear audit (H1) | open; after D1 |
| D3 brake audit (H2) | open |
| D4 traction audit (H3) | open |
| D5 temperatures (H5) | open |
| D6 tracking audit (H4) | open |
| D7 measured envelope | open |
| D8 repeatability | open |
| D9 input mappings | open |
| D10 coordinates | open |
| D11 loop timing (H7) | open |
| D12 kerbs | open |
| D13 out lap, lap 1 | open |
| D14 supervisor and exit-throttle audit (H6) | open |
| D15 D-review | open |
| M1 to M6 car book from measurements | open |
| P1 to P7 plan re-solved | open (P2's first version from D2 and D4) |
| C2a gear for the corner ahead, C1 blip | open (critical path; C1 needs the user's yes on heel-and-toe) |
| C2b, C3 to C12 controls | open |
| X1 to X3 calibration sessions | open |
| E0, E1, E1b, E2 to E8 game screens | open |
| L1 to L4 ladder, ABBA, promotion, learning | open |
| R1 to R7 records | R2 done (this file); R3 done (hand-off "Now"); others open |

## Sessions (plan H)

| Session | Card | Model and the one variable | Result |
|---|---|---|---|
| (none yet) | | | |
