# Sources and reading depth (updated 2026-11-28)

Depth: `full` = every line read; `full (YYYY-MM-DD)` = every line read on that date and summarised in a topic (the date replaces the old wording "this session", which named no fixed time); `sections` = parts read, the rest named; `analysed` = data processed by script, not read line by line.

| Path | Subject | Authority | Depth | Topic |
|---|---|---|---|---|
| `CLAUDE.md` | agent rules and the read-before table | authoritative | full | `INDEX.md` |
| `AGENTS.md` | redirect | redirect | full | n/a |
| `docs/agent-rules-detail.md`, `docs/fresh-clone.md`, `docs/script-conventions.md`, `docs/execution-modes.md`, `docs/editing-files.md`, `docs/open-items.md`, `docs/changelog-policy.md` | rules moved out of CLAUDE.md | authoritative | full | n/a |
| `docs/publishing.md` | publishing rules | authoritative | full | n/a |
| `docs/analog-driving.md` (1,065 lines) | driving history, tuning, every Imola experiment | project record | full (2026-11-28) | `analog-driving-setup`, `live-driving`, `live-driving-experiments`, `imola-tuning-2026-11-21`, `no-aids-driving`, `imola-no-aids-progress`, `imola-final-analog-2026-11` |
| `docs/controller-competition.md` (1,222 lines) | competition, paired runs, 2026-11-27 and 2026-11-28 analyses | project record | full (2026-11-28) to line 942; lines 943 to 1222 are this session's own entries, read as written and carried by the topics below | `controller-competition`, `controller-spins-and-sections`, `gear-shifting-and-excursions`, `baseline-discrepancy-and-tests`, `follower-model-calibration`, `imola-bend-2400-2900`, `excursions`, `steering-and-guard`, `tracking-and-plan`, `signal-logs`, `imola-lap-gap` |
| `docs/follower-redesign-plan.md` (256 lines) | follower redesign plan and tests | project record | full (2026-11-28) | `follower-model-calibration` |
| `docs/imola-slow-corner-2400-2900.md` (149 lines) | bend investigation | project record | full (2026-11-28) | `imola-bend-2400-2900` |
| `docs/driving-theory.md` (146 lines) | theory, reference books, parked model | project record | full (2026-11-28) | `driving-theory-and-model` |
| `docs/ui-navigation.md` (155 lines) | navigator, tours, suite, guards | project record | full (2026-11-28) | `ui-navigation` |
| `docs/launcher-and-config.md` (151 lines) | launcher, config, VIDEOMODE | project record | full (2026-11-28) | `launcher-and-video-mode` |
| `docs/driving-and-driving-school.md` (90 lines) | hands-free driving, Driving School | project record | full (2026-11-28) | `hands-free-and-driving-school` |
| `docs/setup-and-config.md`, `docs/game-install.md`, `docs/crash-and-compat-layer.md` | setup, install, crash | project record | full (2026-11-28) | `game-install-setup-and-crash` |
| `docs/lap-session-monitoring.md`, `docs/telemetry-anomalies.md`, `docs/external-conv-review.md` | monitoring, yaw spikes, sibling repository | project record | full (2026-11-28) | `tools-monitoring-telemetry-and-references` |
| `CAPABILITIES.md`, `FEATURES.md`, `DEPENDENCIES.md` | user-facing inventories | project record | full (2026-11-28); corrected 2026-11-28 | n/a |
| `CHANGES.md` | generated changelog | generated | not summarised (generated from git) | n/a |
| `scripts/gtr2-drive-lap.py`, `scripts/gtr2_driving/*`, `track_params.json` | driver and config | code | sections (steering, guard, fast preset, chain, sig-log) | `steering-and-guard`, `signal-logs` |
| `GameData/Locations/Imola/4Imol.AIW` (game folder) | waypoints, widths, planned offsets | game data | sections (4400 to 4700 m; parsing) | `tracking-and-plan` |
| `scripts/gtr2_ui/runs/signals_*.csv` (476 or more logs) | per-sample signal logs | data | analysed by script | `signal-logs` and every topic with numbers |
| `scripts/gtr2_ui/runs/lap_results.jsonl`, `paired*.jsonl` | lap and paired records | data | analysed by script (in part) | `baseline-discrepancy-and-tests`, `controller-competition` |
| `..\gtr2-agent-tools-reference` (three books) | driving theory | reference | sections as cited in `driving-theory.md`; not copied | `driving-theory-and-model` |
| `docs/designed-follower-640m-stall.md` (main record, written 2026-11-28) | 640 m stall, excursions, planner grip, braking lag, pre-registered game tests | project record | full (2026-11-28; written and reviewed in full) | `planner-grip-and-excursions-2026-11-28` |
| `docs/imola-4500m-cluster.md`, `docs/ai-cornering-4500m.md` (started before 2026-11-28; extended 2026-11-28) | 4500 m cluster, AI cornering, apex shift, speed reference, feedforward plan tests | project record | full (2026-11-28) | `planner-grip-and-excursions-2026-11-28` (feedforward and apex results), `controller-competition` |
| `docs/stuck-car-recovery-test.md` (started before 2026-11-28; extended 2026-11-28) | stuck-car protocol and offline recovery logic | project record | full (2026-11-28) | `planner-grip-and-excursions-2026-11-28` |
| `scripts/gtr2_ui/runs/paired_*.jsonl` (2026-11-28 batches) | paired records for stall, excursion and plan tests | data | analysed by script and by hand (records and the named signal logs) | `planner-grip-and-excursions-2026-11-28` |
| `scripts/gtr2-excursions.py`, `scripts/gtr2_driving/recovery_model.py`, `scripts/test_recovery_model.py` (new 2026-11-28) | excursion report, offline recovery replica and its nine tests | code | full (2026-11-28) | `planner-grip-and-excursions-2026-11-28` |
| `scripts/gtr2-paired.py`, `scripts/gtr2_driving/follower.py` (yawrate), `scripts/gtr2-drive-lap.py` (new options and log columns), `scripts/gtr2_driving/telemetry.py` | runner, followers, driver options, telemetry decoding | code | sections (the options added or changed on 2026-11-28; the telemetry decode of body acceleration and per-wheel values) | `planner-grip-and-excursions-2026-11-28`, `signal-logs` |
| `docs/third-model-plan.md` (revision 2, 2026-12-05) | plan for the `horizon` model, outside review, offline wheel-force checks; its last table lists the external papers and reading depth | project plan | full (2026-12-05) | `follower-model-calibration` |
| `scripts/gtr2-vehicle-id.py`, `scripts/gtr2-fulllog-check.py`, `scripts/gtr2-explore.py`, `scripts/gtr2-grip-attrib.py`, `scripts/gtr2-plan-check.py`, `scripts/gtr2-controller-check.py`, `scripts/gtr2_driving/horizon/` (2026-12-05 and 06) | car identification, its held-out test, the full-rate log, slide provocation | own code | full (written 2026-12-05) | `vehicle-identification` |
| `docs/racecraft-controller-plan.md` (2026-11-28) | state-feedback plan, tyre-usage warning checks, approach brake, corner lift | project record | full (2026-12-05) | not summarised in a topic; used by `docs/third-model-plan.md` |
- https://wassimulator.com/blog/programming-vehicles-in-games (blog, 2025-07-25): **text complete** (two fetches, 2026-12-10); figures and demos not seen. Authority: a sound primer drawing on Milliken, Clark and Pacejka, not a simulation-tier authority. Topic `source-programming-vehicles-in-games`.
