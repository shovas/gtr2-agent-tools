# `optimum` under plan H (2026-12-09 to 2026-12-11): what was learned

Sources: `docs/optimum-implementation-plan-8.md` (plan H, revisions 1 to 7), `docs/current-mission.md` (every session H.1 to H.50 with its log name), `docs/optimum-implementation-plan-9.md` (plan I), `knowledge/topics/real-life-reference-times.md`. Car `gt/maserati_mc12` (2004 AF Corse #33), track `4Imol` (2004 FIA GT round 8, 4.933 km), default setup, Simulation mode, no aids.

## Reference models and passes (user rule: 10 clean flying laps, mean at least 0.1 s under the same-day base)

| Model | What it adds | Mean (10 clean) | Session |
|---|---|---|---|
| B_ref `optimum-g160s40` | the plan G incumbent | 1:52.43 (E0, H.1) | H.1 |
| E1 | gear for the corner ahead + throttle blip (`--optimum-gear-ahead --optimum-blip 0.2 --optimum-gear-rpm 0.92 --optimum-gear-lat 12`) | 1:52.28, **pass** | H.11 |
| B_safe | E1 + lateral window 0.5 s + downshifts only while braking (`--optimum-gear-lat-win 0.5 --optimum-gear-brake-only`) | 1:52.37 | H.14 |
| B_ff18 | B_safe with steering feedforward 1.8 (was 1.6) | 1:52.08, **pass** (-0.29) | H.42 |
| **B_g14** | B_ff18 with the downshift guard's lateral limit 14 (was 12) | **1:51.74, pass** (-0.34); best lap of plan H in a pass session 1:51.3 | H.46 |
| candidate | B_g14 + F8 (`--optimum-gear-own-brake`) + F9 (`--optimum-s-cont`) | -0.32 s by ABBA (H.49); pass session H.50 | H.49, H.50 |

Best single lap of plan H: 1:50.7 (H.47, lateral 16 laps; that setting failed its pass session).

## Method findings (settled)

- **Session drift is 0.5 to 1.0 s** on identical driving: lap 1 on the same law ranged 1:52.0 to 1:53.1 across sessions. Between-session comparison cannot resolve 0.1 to 0.3 s effects.
- **Within-session A/B** removes most of it: `--optimum-brake-from-lap 2 --optimum-brake-alternate` with `--optimum-alt-arg NAME=VALUE` (any argument), or `--optimum-ab-pattern BAAB` for counterbalanced ABBA blocks (outside review: alternating single laps carries over temperatures and controller state). The switch is logged as "braking work on/off" events. Every lap stays in the result unless an independent cause is found (a slow lap is not one).
- The A/B screens found what 19 between-session braking sessions could not: H.41 (ff 1.8, -0.38 s) and H.45 (gear lateral 14, -0.74 s, all five pairs) both then passed their 10-lap sessions.
- **Three-failure rule** (revision 5): at most three failed game sessions per hypothesis, then offline work (diagnostic, model or replay) before the next session on it.

## Levers tried (kept or rejected, with the reason)

| Lever | Result |
|---|---|
| Steering feedforward 1.8 | kept (pass) |
| Feedforward 1.9, 2.0 | rejected: both off at x -735 to -744, z 288 to 314, the first corner to fail when steering is raised |
| Downshift guard lateral 14 | kept (pass) |
| Lateral 16 | rejected: off on flying lap 2 at x -528 z -360 (H.48) though A/B -0.12 s |
| Slip governor 0.30 / 0.50 (base 0.40) | rejected: +0.38 / +0.50 s by A/B; 0.40 is a local optimum |
| Plan speed x 1.012 | rejected: safe from lap 2 but not faster (A/B +0.1 s) |
| Braking work E2 (brake map, zones rebuilt with the friction ellipse, guards, lap-2 start) | **parked** after H.19 to H.37: made safe (four 10/10 sessions) but never faster; gains in the chicane (up to -0.47 s) and sector 2, losses in sectors 3, 6, 8, 9. Re-screen only as a 2 x 2 (map on/off x zones on/off) by A/B, because the map acts on every braking demand |
| 100 Hz loop (EF1), interpolated tracker (EF2), one command set per loop (EF7) | failed or parked: off-tracks; `optimum` still depends on `designed`'s brake leaking into the game (B_clean track in revision 5) |
| Cold-tyre plan scale (C11), first gear minimum, factor 1.0625 | rejected |

## Mechanisms found (with where)

- Threshold braking keeps the measured lateral high, so a measured-lateral gear guard blocks the early downshift and the late shifts come mid-corner (x -490 slides, H.28); a plan-lateral guard lets two downshifts through mid-slide (H.29 lap 5); the guard at 14 measured is the working compromise.
- A braking-zone rebuild that raises curved entries makes the car arrive too fast (x -1182, H.27; the kink at x -553, H.30): rebuilt zones may raise only the straight part.
- Speed feedback cancelled planned braking whenever the car was under the plan (H.25); a blanket clip over-braked (H.26).
- Measured braking: deceleration about 12.5 m/s2 at 0.85 pedal, the driver brakes at 0.5 to 0.6 (9.8) (D3, 301 logs); combined envelope: the friction ellipse's lateral limit fits at about 24 m/s2 (D7, 3.3 M samples).

## Verified code facts (outside review, revision 5)

- `--optimum-gear-brake-only` read `designed`'s brake (`shared["brake"]`): F8 adds `--optimum-gear-own-brake`.
- The pedal law, gear planner and sector logic used the tracker's integer waypoint index (5 m steps) and the tracker the mean spacing: F9 adds `--optimum-s-cont` (continuous arc length; the path's `s` matches its segment lengths within 0.012 m).
- The brake map applies to every braking demand when on.

## Targets (revisions 6 and 7)

The game is the 2004 season; the reference car is the real #33. On the **default setup** the car is not expected to beat the real race average (1:52.675, pit stops included); B_g14 already does. M3 1:50.6 (2004 pole + 5 s) and RL1 1:48.202 / RL2 1:46.975 / RL3 1:45.593 are stretch marks on the default setup; setups belong to plan I, which follows plan H. No setup change in plan H.

## Open (next in plan H)

H.50 result; B_clean (`--publish-once` base); E2 2 x 2; D6 tracking audit on the chicane (our minimum 74.9 km/h against the AI's 94.3); D14 governor attribution; V2 (#33's clean race pace), V3 (does the game's MC12 carry the 2004 restricted bodywork); then M and P phases.

Continued (H.51 to H.86, B_sl20 to B_p106, revisions 8 and 9): `knowledge/topics/optimum-plan-h-2.md`.
