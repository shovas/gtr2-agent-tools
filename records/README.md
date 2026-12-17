# records/: the driving data worth keeping in git

Written by `scripts/gtr2-records.py` from `scripts/gtr2_ui/runs/`, which stays out of git and is never deleted. One JSON object a line. Do not edit by hand.

| Folder | Content |
|---|---|
| `results/<day>.jsonl` | every lap-check result since 2026-11-11: layout, car, verdict, and time, track limits, impacts and fuel of each lap |
| `runs/<day>.jsonl` | every finished run since 2026-12-17: code version, fuel, laps, outcome; `options` names a set in `runs/options.json` |
| `runs/options.json` | the option sets: the first in full, the others as what differs from their `base` |
| `summaries/` | results of the comparison, screening and tuning experiments, with their source file |
| `events/` | event logs of milestone runs (`135814`: L.86, 1:45.97; `123948`: L.84, 1:46.08) |

- **Verdicts are as judged on the day.** Before 2026-12-17, 14:32, the underbody on a kerb made a lap unclean (`docs/optimum-implementation-plan-12.md` section 56.8).
- **Racing lines and speed plans** that `scripts/driving_models.json` loads are tracked where they are, in `scripts/gtr2_ui/runs/optimum/` (add a new one with `git add -f`).
- **Limits (user, 2026-12-17):** under 5 MB at the start (3.3 MB), under 0.5 MB a day after it. The tool refuses to write past them.
- **Update** at the end of a driving day: `scripts/.venv/Scripts/python.exe -I scripts/gtr2-records.py [--milestone <run id>]`, then commit `records/`.
