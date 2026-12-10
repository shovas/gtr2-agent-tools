# Live driving experiments (Imola, Spa, Monza) and bisection results

Source: `docs/analog-driving.md`, lines 291 to 440 of 1065 (read 2026-11-28; sections 2026-11-18 to 2026-11-20). Summaries only; the full text is in the source sections named.

## Strategy: what the maps and followers are, and the planned experiments E1 to E8 (section "Signal-driven driving", 2026-11-18)
- Fact: the grip map learns one factor per 20 m; the braking map learns one number per 10 m/s band; the follower and pedal laws learn nothing (fixed gains). The strategy proposes cue-based responses (sideslip, yaw rate, grip fractions) instead.
- Planned experiments (none run as a whole): E1 instrument only; E2 steering clamp at the useful angle; E3 velocity-vector pursuit; E4 online gain and lag identification; E5 per-corner brake-point learner; E6 peak-seeking pedal; E7 trail braking; E8 grip map with confidence. Each would be opt-in and judged by a low-noise metric.
- Status: E1 done (below). E2 was later tested as the front-axle clamp (rejected, see the verdict in `docs/controller-competition.md`).

## Gravel-trap escape (section "Gravel-trap escape", 2026-11-18)
- Fact: a Monza 4 lap lost 40 s in gravel: the wheel-slip control cuts the throttle whenever driven wheels spin, which in gravel is always.
- Built: `--trap-escape` holds engine speed at 0.8 of the rev limit while all four tyres are off the road below 8 m/s; default on in live mode. Escape time: 15.5 s against a 28 s baseline (repeatable).
- Rejected: a steering limit of 0.35 while crawling (52 s).

## Brake marker, lateral guard, cost of additions (sections "Per-corner brake marker", "Which live additions cost pace", 2026-11-18)
- Built: `--brake-margin` (a track-limit event within 4 s of hard braking moves that corner's braking 30 m earlier, healing 8 m per clean lap).
- Fact: the brake marker was the main pace cost at Monza and Imola: with it off, Imola 4 ran 123.86 s, 10 of 10 clean. `--bm-min-speed 45` restricts it to stops above 45 m/s.
- Fact: session-to-session variation is about 1 s; differences under that are not conclusions.

## Braking plan share (section "Braking plan share", 2026-11-18)
- Rejected: `--brake-plan-share 0.9` at Imola (125.62 s against 123.86 s; about 1.8 s slower) and at Monza (no clear gain, still a track-limit event in 3 of 10 laps). Default stays 1.0.

## Imola 4 campaign and its invalid correction (2026-11-18 and 2026-11-19)
- Fact: memory carried across sessions was worth about 3 s at Imola (124.3 to 121.0 s, one session).
- Correction: the 2026-11-19 campaign was invalid after session 1 because `--fresh` also skipped saving the memory. Fixed with `--fresh-memory`. The campaign was rerun; see `docs/analog-driving.md` for its results.

## E1 signals before track-limit events (2026-11-19)
- Fact: sideslip stays small (p99 3.6 to 5.8 degrees) on the Maserati, so a sideslip cue is weak here.
- Fact: the cue "rear grip fraction under 0.5 and yaw rate above 15 deg/s" was present in the 2 s before 11 of 13 track-limit events (85%), against 23% of random 2 s windows at speed over 15 m/s. It was on in 1.6 to 7.5% of all rows.
- Rejected as a control: `--slip-ease 0.8` (Imola: 125.82 s and 9 of 10, against 123.6 to 124.2 s default; no gain). `--slip-ease 0.9` at Spa (170.10 s, 3 of 8 clean; default 166.42 s). The cue leads events, but easing the throttle does not remove them.

## Spa (sessions 2026-11-19)
- Fact: Spa's events cluster at a fast left-hand sweeper (lap distance about 3260 m). Unclean passes carry 10 m/s more speed than clean ones at the same push; the plan itself is too fast through it.
- Tried: `--gm-limit 0.16` (5 of 10 clean, 166.07 s, no better); `--gm-down 0.06` (5 of 10 clean, 168.48 s, no better). The grip map does not move Spa.
- Fact: Spa's default push climbs only to about 1.09; pace is limited by the cautious grip map and braking.
- Spa is about 40 s slower than real lap times in these runs (166 s against roughly 125 s for the best real lap).

## Bisection results, Imola 4, Maserati (2026-11-19 and 2026-11-20). Good = at least 8 of 10 clean.

| Parameter | Tested values (clean laps, best clean) | Result |
|---|---|---|
| Global push, fixed | 1.25 (0 of 6); 1.125 (9, 125.28 s); 1.1875 (6); 1.1562 (8, 124.03 s); 1.1719 (8, 123.71 s) | highest good push about 1.17; saturates near 124 s |
| `--live-brake` prior | 13.5 to 15.84 (8 to 9 clean, 126.2 to 126.7 s); retest 12 to 26 (9 clean, 126.6 to 127.6 s) | no effect; the learned map overrides the prior |
| `--live-lat` prior | 11 (8 clean, 124.58 s, good); 11.25 and 11.125 and 11.0625 (7 clean); 11.5, 12, 13 (fail) | highest good 11 (about 1.12 g) |
| Line margin, smoothed line | margins 1.5 to 0.11 m (8 to 9 clean, 126.3 to 126.7 s) | no effect; smoothing pins corners under 45 m |
| `--dyn-slip` (wheelspin tolerance) | 0.15, 0.25, 0.45, 0.85 (9 to 10 clean, 126.2 to 126.5 s) | no effect; the grip-fraction rule did the work |

- Conclusion (the sessions' own): one global push saturates near 124 s, about 18 s over the real 2005 overall pole (105.8 s, a Corvette C5-R GT1). More speed needs per-corner limits, where the car has margin, not a bigger push.

## Kerb rule (2026-11-19, the user's rule)
- Fact: a timed lap is clean with no impacts and no track-limit event. Kerb strikes are logged but do not make a lap unclean.
