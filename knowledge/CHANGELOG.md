# Knowledge changelog

- 2026-11-28: created `knowledge/` (index, summary, sources, topics). Corrections recorded: the track-limit guard is active by default (not opt-in); the clamp's out-lap explanation was not supported; the `plan_speed` gaps are not lost time.
- 2026-11-28: merged the AGENTS.md rules into CLAUDE.md (the single instruction file); AGENTS.md is now a redirect.
- 2026-11-28 corrections (each cites its docs entry in `docs/controller-competition.md`):
  - The braking event first logged as "525 m" is at 1156 to 1187 m (the 1150 m stretch). The 500 to 575 m analysis examined the wrong window and is void (ccecf91).
  - `plan_speed` is a lateral speed limit with no acceleration limit, so gaps at corner exits are power-limited, not lost time (26e8449).
  - The track-limit guard is on by default through the `--fast` preset; the earlier "opt-in" statement was wrong (4e557c9).
  - The lap distance from integrating speed is biased (median 4881 m against 4906 m); use nearest-waypoint position (7c325c3).
  - `line_off` is constant zero in every log and carries no information (7c325c3).
  - `lat_err` equals the negative of the geometric offset along `wp_perp` (7c325c3).
  - The clamp "could not bind on the out lap" explanation is not supported: the car is on the racing line at every excursion sample (1ba6d40). The clamp did bind on 187 samples in its final run (9bd5c86).
  - The earlier "the 42% tracking figure is an artefact" concern was tested: the logged aim offset does not explain the shortfall (22b0f96).
- 2026-11-28: full knowledge update: every project doc read (docs/ and the user-facing docs); a topic for each area; summary, index and sources rebuilt; check-knowledge.py added. Corrections: CAPABILITIES Imola figure changed from 121 s to the confirmed 1:52.66 and committed 1:52.98; VIDEOMODE 18 versus 72 explained by the compatibility layer (the mode list shifts by 54).
- 2026-12-05: correction: the logged sideslip is biased in turns (chord against current heading); the sideslip-mismatch findings of 2026-11-25 used it. New topic note in `follower-model-calibration`; plan in `docs/third-model-plan.md`.
- 2026-12-05: correction: queue 80 (`--analog-slew` 4.5 / 6.0) tested nothing, because the wheel device does not read the option; the steering speed in all paired runs is 2.22 units/s, not 3.0. Topic `vehicle-identification` added with the step 1 result of the `horizon` plan (slide gate failed).
- 2026-12-05: step 0 session of the `horizon` plan: the sideslip bias confirmed in the game (1.29 deg in turns); telemetry offsets for rotation rate, speed and the game's inputs verified; offset 0 is not the update interval.
- 2026-12-05: correction: `docs/analog-driving.md` gives Speed Sensitive Steering 0.1 and Steer Ratio Speed 0 for the driving profile; lap-check runs set 0.6 and 25, wheel runs included (recorded in `lap_results.jsonl`).
- 2026-12-06: speed sensitive steering and Steer Ratio Speed are 0 in lap-check runs (user: an aid); `follower.G_TABLE` rescaled from the measured yaw response; new topic text in `docs/third-model-plan.md`.
- 2026-12-06: first slide-provocation session (steering aid off): levels 0.5 and 0.65 recoverable, 0.8 and 0.9 spins; provoker fixed (one use of a lap's level, no provocation below 12 m/s). `docs/third-model-plan.md`.
