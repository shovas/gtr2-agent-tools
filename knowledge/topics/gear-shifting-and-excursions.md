# Gear shifting, the rpm rule, and the paired-record reconciliation (2026-11-27)

Source: `docs/controller-competition.md`, lines 465 to 705 of 1222 (read 2026-11-28). Summaries; full text in the sections named.

## Throttle and the lap (2026-11-27)
- Fact: fastest-decile laps against the rest (98 bins, split-half check): no broad throttle or coasting source. One reproducible difference: 1050 m (fast laps use more throttle), just before the 1100 to 1200 m section.

## Gear shifting: what was measured (2026-11-27)
- Fact (after a correction): the logged `gear` field is the real gearbox; each shift passes through neutral (gear 0), so one commanded shift shows as two changes. The driver makes about **65 commanded shifts per lap** on pursuit (523 in eight laps; 264 up, 259 down). Time in neutral above 5 m/s is about 5.3 s per lap.
- Fact (corrected analysis): a neutral sample is about 0.1 s; command to neutral about 0.04 s. Each neutral sample costs about 0.29 m/s of speed. Estimated lap cost 2 to 4 s (model, not measured).
- Fact: 77% of commands are followed by a gear change within 1.5 s. Most of the rest are cancelled reversals (opposite command within 0.6 s).
- Fact: the close-spaced shifts come from a second caller: the rpm-threshold fallback runs when braking, with its own 0.35 s debounce. The model path runs only when not braking, not hard accelerating, on the main chain.

## Gear hypotheses tested (all rejected or set aside)
- Cooldown 1.5 s (`--gear-cooldown`): neutral -0.27 s per lap. Rejected.
- Up-shift margin 1.2 (`--gear-up-hyst`): neutral -0.25 s. Rejected.
- Throttle-duty crossings: not the cause (11% against a 16% base rate). Rejected.
- Torque-curve shape at low rpm (scaled 0.9 and 0.8 in replay): changed no recommendation. Rejected.
- Hybrid (model only at duty 0.9 and above, `--gear-model-duty 0.9`): reversals rose (0.62 to 1.00 per lap). Rejected.
- Gear ratios: the model's ratios match the logged rpm per speed within about 1% (gears 2 to 6): the rpm prediction after a shift is not mis-scaled.

## The rpm rule and the band (2026-11-27)
- Four pairs, eight laps each (`--live-off gear_opt`, the rpm-threshold rule): neutral 3.63 s against 5.38 s; shifts 44 against 64 per lap; lap -1.10 s (three of four pairs favoured it). Verdict: a strong lap candidate with a marginal neutral criterion. The baseline stayed on the model.
- Band-limited thrust choice (`--gear-band 2800 6800`): reversals gone, shifts -17%, neutral -0.9 s per lap, lap -0.07 s (two pairs). Rejected as a lap candidate. Finding: the neutral time costs much less than the 2 to 4 s estimate.
- Bend-exit confirmation for the rpm rule (two pairs): bend section 2500 to 2800 m -0.18 s (rule needed -0.2 s), whole lap **+0.81 s** against the model. Rejected. The earlier four-pair -1.10 s is contradicted by this confirmation.
- Verdict recorded: the rpm rule cannot be adopted on the existing evidence; the model stays the default. Its lap-time effect is undecided and needs a larger pre-registered test.
- Replay facts (logged rpm sequences): the model's thrust hysteresis (1.04 to 1.30) is a narrow band on this car's flat torque curve, so the best gear keeps flipping. The objective has no shift cost and no band.

## Designed follower and gears (2026-11-27)
- Fact: the designed follower shifts about ten times more than pursuit (564 commanded shifts in 225 s). The rpm rule cut this to 54. Lap times were not comparable, because both arms stalled at the 640 m point.

## Reconciliation of the bend-exit records (2026-11-27)
- Source: `scripts/gtr2_ui/runs/paired_exit.jsonl` (four sessions: A1, B2, A3, B4; two pairs). The "four paired comparisons" in the brief are these four sessions.
- Confirmed: whole-lap pair differences +1.29 s and +0.33 s (mean +0.81 s); bend-exit differences -0.57 s and +0.22 s (mean -0.18 s); no spin in any session.
- Not supported as stated: the whole-lap means include laps with impacts or track-limit events. B4 had a track-limit event on 8 of 9 logged laps. The clean-only comparison (A1 120.33 s, B2 121.34 s) rests on one pair and two B laps.
- Why the paired laps are about 120 s and not 1:52.66: the paired runner adds `--session-laps 8` and the Imola entry. Checking the push-ramp explanation (the push ramp does run in the paired sessions). The cause of the 120 s laps is open at this point.

## Track-limit events in the paired records (2026-11-27)
- Measured (`scripts/gtr2-paired-events.py`): pursuit control arm, 151 of 216 laps (70%) carry at least one track-limit event; every one of 15 files shows events. The strict clean rule leaves about 30% of baseline laps.
- Fact: the events in the four exit-test sessions fall at the same lap positions every time (about 32 s, 154 s, 276 s), and at each event the lateral error is -6 to -7 m. The planned line offset (`line_off`) is about 0 throughout. So the excursion is at fixed points on the lap: a repeatable driver or line-following error, not random geometry (hypothesis; to confirm by the heading before each event).
- Consequence: the strict clean rule removes a real, repeatable excursion from the comparison. A per-lap penalty (time with the excursion) is an option to test.
