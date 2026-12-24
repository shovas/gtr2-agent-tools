# Planner grip, excursions and the 640 m stall (2026-11-28)

Findings and verdicts from one session. Sources: `docs/designed-follower-640m-stall.md` (main record), `docs/imola-4500m-cluster.md`, `docs/ai-cornering-4500m.md`, `docs/stuck-car-recovery-test.md`, the paired records `scripts/gtr2_ui/runs/paired_*.jsonl` (2026-11-28), and the signal logs they name. Verdicts are as of 2026-11-28.

## Question: why do the designed-follower sessions leave the road?

- **Verdict (2026-11-28, game, one batch):** the designed follower, with the Imola settings (`--follower designed --st-head-ahead 8 --dyn`), leaves the road in its sessions on Imola; pursuit (the committed preset, no flags) stayed within about 13 m of the line in the same batch. Max lateral error: designed 30 to 52 m in every batch where it was run; pursuit 13 m.
- **Early event (both followers):** at about 32 to 33 s, in the bend near x -825 to -863, z 210 to 241. Both followers lose front grip (0.94 to 0.35) under steady steering at 45 to 49 m/s. Pursuit recovers; the designed follower goes to full lock with front grip at zero and leaves the road.
- **Bend entry speed:** the bend has a radius of 78 to 87 m. The limit is 27 to 37 m/s at grip 9 to 16. The planner's own limit at the entry is 46 to 55 m/s, from its lateral grip of 16 m/s² plus a downforce term (1.8e-4 × v²). Measured peak friction per tyre is about 1.3 to 1.6, so the planner's assumed grip is 35 to 45 % high at this bend.
- **Exit:** the planner's target goes to the 150 m/s cap once the car is past the apex (waypoint 131; the car at 136). The throttle returns while the car is still rotated.
- **Not established:** why the front grip falls at 31 s in both followers. The trigger is the entry speed, a measured inference, not yet tested.

## The 640 m zone (x 600 to 680, z 395 to 460)

- **Two precursors reach it:** (a) 26 November, high speed with no braking: full throttle from 35 to 67 m/s, the heading error grows after. (b) 28 November one-lap check, low speed after braking: lateral error builds during a hard brake from 41 to 17 m/s, then throttle returns while rotated.
- **Braking lag (offline):** the planner's latest-braking envelope has no margin; the brake pedal stays at zero until the speed exceeds the target. The planner's target was feasible until the bend entered its look-ahead (about 218 m); the mismatch is the braking lag, not an infeasible target.
- **Hard-brake onsets (Donington, eight logs):** 65 % slide within 2 s; the braking surplus over the target does not predict a slide (non-monotonic). Not a cause.

## Rejected in game (pre-registered, stop rule applied)

| Test | Verdict | Reason |
|---|---|---|
| Grip-scaled steering cap (`--fgrip-steer 0.9`) | rejected (earlier) | arm B stalled at 656 m |
| Planner lateral limit 11 instead of 16 m/s² | rejected | arm B stalled in pair 1; all four sessions stopped or timed out in the zone |
| Yaw-rate follower (`--follower yawrate`) | rejected | arm B stopped at the 640 m point in pair 1 |
| Throttle hold while rotated (`--throttle-hold 8 --throttle-hold-yaw 20`) | rejected | arm B stopped in the zone in pair 1; control also stopped |
| Donington speed plan (built from mixed controllers) | rejected | all four sessions stalled; plan arm stopped at one spot in both |
| Earlier braking (`--brake-plan-share 0.7`) | not a fix | mixed: two timeouts, one zone stop, one completed; the early excursion (32 s) is before the braking it targets |

## Accepted results (with limits)

- **Whole-lap speed plan on Imola** (built from 387 clean training laps; a feedforward reference): arm B was faster in every pair (about 3 s on the median, 3.6 s on clean laps), with no added stalls. Sample: 4 pairs, clean arm A laps are few (4). Not tested on Donington. **Withdrawn 2026-12-24:** arm A was slowed about 4 s a lap by stored maps; without them the live planner was faster (1:55.0) than this plan (1:58.0) (`docs/imola-4500m-cluster.md`).
- **Cluster apex shift (4 m right):** rejected. Minimum speed 17.5 to 17.6 m/s against 18.1 to 18.2 m/s for the committed line.

## Measurements added

- **Per-tyre lateral force and load** are now logged (`lat_fl` ... `load_rr`, `ax_lat`, `ax_long`, `ay_vert`). Units checked: newtons; the sum of the four lateral forces matches the body acceleration at a mass of about 1,290 kg. The wheel order (fl, fr, rl, rr) is confirmed: outer wheels carry the extra load in both turn directions.
- **Per-tyre friction** (lateral force over load), 99th percentile over the check logs: about 1.3 to 1.6 per tyre.
- **Body-versus-wheel disagreement, resolved:** the body acceleration peaks are sustained, not spikes; tyre loads include downforce (about 1.4 to 1.9 times the static weight at speed).

## Open

- The trigger at 31 s (front-grip collapse on the entry).
- Whether lowering the planner's grip or entry speed at that bend (not the whole planner) avoids the excursion, with pursuit as the baseline.
- The 640 m stall fix (**found 2026-11-29, noted 2026-12-24:** planning with the braking the car delivers, `docs/designed-follower-640m-stall.md`), and the stuck-car harness (the recovery logic is replicated offline in `scripts/gtr2_driving/recovery_model.py`; no on-demand stuck car in game).
- The runner leaves the game on its exit menu after a stall (`CONFIRM_EXIT`).
