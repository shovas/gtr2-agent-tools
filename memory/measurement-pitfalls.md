# Measurement and analysis pitfalls (each one has cost a wrong conclusion or nearly)

- **[V]** In the full log `vx`, `vz` are car-local (forward = -vz): their angle is sideslip, not heading. Track heading comes from x, z.
- **[V]** Run records' `time` is the driver's clock (a sample about every 0.023 s). Margins under 0.05 s need `game_time` (since 2026-12-22).
  Within a lap the two clocks agree to 0.002 s; `game_dt` is a timer wrapping at 0.502 s, not a time step.
- **[V]** 100 Hz samples are not independent: take errors from whole laps, sessions or events.
- **[V]** Never bin on a variable the treatment changes (for example applied steering that contains the random offset).
- **[V]** A filter that drops outlier laps also drops incidents: report incident rates beside the clean-lap effect.
- **[V]** Check what a learned value comes from: an identical seed in every event means one experiment repeated.
- **[O]** Discrete decisions near a threshold (gear choice) look like random event-to-event spread; look for them when two equal drivers differ.
- **[V]** A run's full log can be a second off its run id: take the file name from `run_<id>.json` (`files.full`).
- **[V]** Add the lap times with a tool, never by hand (one event mean was reported 0.09 s wrong).
- Event means differ by about 0.09 s between equal drivers: two events a side give a weak error estimate (pass rule: `docs/current-mission.md`).
