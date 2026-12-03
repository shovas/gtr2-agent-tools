# Designed follower: 640 m stall, log analysis

## HANDOVER (for compaction): read this first

**Goal (user, 2026-12-01):** one car and track, Imola with the Maserati MC12 (`gt/maserati_mc12`). (1) As reliable as the pursuit follower. (2) Then speed up to pursuit lap times. (3) Then real-life lap times. User rule: short sessions, just enough to decide, then the next step ([[quick-sessions-faster-iteration]]).

**Status**

- **Step 1, reliability: met on the sample.** Production configuration `designed-pvs25rg-mem-gate` (learned maps carried between sessions). Options: `--follower designed --st-head-ahead 8 --dyn --gm-limit 0.16 --gm-down 0.06 --corner-lift-rate 1.0 --throttle-hold 15 --stop-after-offtracks 1 --meta-hold-slide --gm-back-live --gm-undo-raise --ilc 0 --st-preview-slow 0.15 --corner-lift-speed 25 --brake-share-ratio 1.6 2.4 0.7 --gm-max 1.0`. Clean (zero off-tracks, zero impacts) in 11 of 11 sessions: 5 from empty maps (laps 2 to 6 mean 122.7 s), 6 with carried maps (mean 121.95 s, best 121.4 s), two of those eight laps long, flat to lap 8.
- **Step 2, pursuit pace: open.** Gap 0 to 3 s (pursuit 118.5 to 121.7 s, older sessions with other settings; the pursuit follower has not been rerun in the game, per the user's rule).
- **Step 3, real-life pace: open.** Reference notes in memory (`goal-imola-maserati-within-5s`): pole-level about 106 to 107 s.
- **Other tracks and cars: open.** The Donington smoke test was started and stopped at the user's request; it recorded nothing.

**Pace screening result (2026-11-30, `paired_screen1.jsonl`, one session per arm, 4 laps, no memory)**

- All three sessions clean (no track-limit violation, 0 spins). Mean of laps 2 to 4: control `pvs25rg` 2:02.9 (123.8, 122.3, 122.5 s), `pvs30rg` **2:01.6** (122.9, 120.9, 121.0 s; 1 kerb strike), `pvs25rs` 2:02.8 (124.1, 122.2, 122.1 s). Peak bend yaw: 72.0, 72.5 and 82.1 deg/s.
- By the decision rule (clean and at least 0.7 s per lap faster): `pvs30rg` is 1.3 s faster and gets one more session; `pvs25rs` is 0.05 s faster and is dropped. One session per arm, so the 1.3 s may include noise.

**Pace ladder, 2026-11-30 and 2026-12-01 (one session per arm, 4 laps, no memory; `paired_ladder1.jsonl`, `paired_ladder2.jsonl`)**

- Mean of laps 2 to 4 (m:ss.s): `pvs32rg` 2:02.9, `pvs35rg` 2:02.5 (2 kerb strikes), both clean; `pvs30rg` with `--gm-max 1.05` 2:02.9, clean. All within about 1 s of the control (2:02.9), so lift speed 25 to 35 m/s and a grip cap of 1.0 to 1.05 are not pace levers. The 1.3 s of `pvs30rg` is probably noise (about 1 s between sessions).
- `pvs30rg` with `--gm-max 1.10`: **off-track in lap 3** at the 2570 m hairpin (x -514, z -21, 4.9 m beyond the line, front grip 0.21 to 0.29, sideslip -17 degrees at 36 m/s going in); laps 1 and 2 were 2:03.5 and 2:02.7, no faster than the clean arms. Reliability boundary of the grip cap: between 1.05 (clean) and 1.10 (hairpin spin), with no pace gain on either side. Both models stay committed; the cap stays at 1.0.
- **`designed-pvs30rg-mem-gate` (carried maps, two sessions of 8 laps, 2026-12-01, `paired_ladder3.jsonl`): clean, 2 of 2.** Laps 1 to 8: session 1 2:01.2, 2:01.1, 2:01.1, 2:00.8, 2:01.0, 2:01.1, 2:00.9, 2:00.7 (mean 2:01.0); session 2 2:01.6, 2:01.1, 2:00.9, 2:00.9, 2:00.7, 2:00.7, 2:00.9, 2:00.7 (mean 2:00.9). About 1.0 s faster than `pvs25rg-mem` (mean 2:01.95) with a spread of about 0.3 s per lap, much steadier than the no-memory sessions, so carried maps are the low-noise setting for comparing arms. Peak bend yaw 76 and 83 deg/s. Current best clean pace on the production path.
- **`designed-pvs35rg-mem-gate` (carried maps, two sessions of 8 laps, 2026-12-01, `paired_ladder4.jsonl`): clean, 2 of 2, new best.** Session 1 laps: 2:01.3, 2:00.7, 2:00.6, 1:58.6, 1:58.9, 1:58.5, 1:58.2, 1:59.0 (mean 1:59.5); session 2: 2:00.0, 1:59.4, 1:59.5, 1:59.3, 1:58.7, 1:59.5, 1:58.9, 1:59.5 (mean 1:59.6). About 1.4 s faster than `pvs30rg-mem` and 2.4 s faster than `pvs25rg-mem`, inside the pursuit range (1:58.5 to 2:01.7). With carried maps the lift speed does matter, unlike the single no-memory sessions, which were too noisy. Peak bend yaw 88 and 83 deg/s (a little above the 72 to 76 of the slower arms). Largest offset 4.7 and 5.0 m, no events.
- **`designed-pvs35rg-gm105-mem-gate` (pvs35rg-mem with `--gm-max 1.05`, 2026-12-01, `paired_ladder5.jsonl`): fails, 0 of 2. Reliability boundary of the pace ladder.** Session 1: lap 1 2:15.7 (out lap), lap 2 1:59.7, then an off-track in lap 3 at t 321 s (x -516, z -19, 4.8 m beyond the line). Session 2: spin in bend lap 1 at t 205 s (x -508, z -5, sideslip -135 to -178 degrees, 3.4 m beyond), yaw peak 135 deg/s. Both at the 2570 m hairpin. Session 1 trace: 42.9 m/s at x -553, z -72 with front grip 0.45 and rear 0.69, front grip 0.24 and sideslip -14 degrees by x -531, front grip 0.0 at x -516; the corner limit `lvc` shows 150 (no corner) until the car is already sliding, so the planner reacts after the slide has started. Session 2 started from the maps carried out of session 1's failed run, so it is not independent. Lap 2 of session 1 (1:59.7) was no faster than the clean cap-1.0 arm (2:00.0 and 2:00.7 in its lap 2), so the cap 1.05 has no demonstrated pace gain. Clean best stays `designed-pvs35rg-mem-gate`.
- **`designed-pvs35rg-gm105-bs55-mem-gate` (cap 1.05 plus the brake-share floor 0.55, 2026-12-01, `paired_ladder6.jsonl`): 1 of 2, not a fix.** Session 1 went off at t 202 s in lap 1 (x -506, z -10, 4.4 m beyond), the same hairpin. Session 2 ran 8 laps without an event (laps 3 to 9 of the file: 2:00.0, 1:59.6, 2:00.2, 2:00.0, 1:59.4, 1:59.3, 1:59.3; lap 2 was 2:17.0, a slow recovery lap, 1 kerb strike) and then the runner could not leave the session (`CONFIRM_EXIT`, the known cleanup problem; recovered with `gtr2-recover.py --force --revert`). So the floor did not make the cap reliable, and the clean laps (about 1:59.7) were no faster than the cap-1.0 arm (1:59.5), so the grip cap is closed as a pace lever: no gain at 1.05, a spin at 1.10.
- **Mechanism of the failure, session 1 of that batch (columns `brake0` against `brake`):** the car enters the bend before the hairpin (x -556, z -133 to -84) at 49 to 43 m/s with the corner limit `lvc` at 40 to 48 m/s and a plan speed of 45 m/s (up to 5 m/s above the limit), front grip falls from 0.97 to 0.43 in 0.7 s, then 0.2 to 0.0. From z -56 on the planner commands the full brake (`brake0` 1.0, 14 to 15 limiter mask) but the limiters (dyn brake cut, trail circle, corner lift) pass 0.0 to 0.23 of it, because the car is already sliding (sideslip -11 to -27 degrees), so the hairpin at 30 m/s over its speed is lost. The cause is upstream of the hairpin: the bend entry at plan speed above its corner limit. Candidate for the next reliability step: plan speed not above `lvc` at the bend entry (a live margin), not a hairpin-only rule.
- **Replicate of `designed-pvs35rg-mem-gate` (fresh maps, two more sessions of 8 laps, 2026-12-01, `paired_ladder7.jsonl`): clean, so 4 of 4 sessions.** Session 1 laps 1 to 8: 2:00.0, 1:59.9, 1:59.2, 1:59.0, 1:59.2, 1:59.0, 1:59.1, 1:58.9 (mean 1:59.3); session 2: 2:00.1, 1:59.6, 1:59.5, 1:59.1, 1:59.0, 1:58.9, 1:59.4, 1:58.8 (mean 1:59.4). Largest offset 5.0 and 6.0 m, 1 kerb strike, no events, and the runner left the game cleanly. Together with the first two sessions the mean lap is 1:59.5 and the best 1:58.2. This is the new clean baseline for the next faster step.
- **`--overload-cap 0.03` (new option, `designed-pvs35rg-gm105-ovl-mem-gate`, 2026-12-01, `paired_ladder8.jsonl`): 0 of 2, no help.** While front grip is below 0.55 and a local corner limit applies, the target speed is held at that limit plus 3 percent (limiter bit 32). Both sessions went off in lap 1 at t 202 s (x -506, z -16, 4.7 and 5.1 m beyond), the same place. The rule fired (112 of 1,700 rows) but too late: at z -111 the car was only 2 m/s over the local limit (46.2 against 44.4 m/s) and front grip fell from 0.91 to 0.64 to 0.35 within 0.7 s while braking at 0.5 to 0.65, so the cut came after the fronts had gone. The cause is the grip map level at that bend, not the speed error at the moment of the slide. The option stays in the driver, default off.
- **Grip map raise (read from the options, to test next):** the failing configuration fails in lap 1 of a fresh-map session, so it is the out lap that raises the bins at the bend entry to the cap (1.05) without a front-grip check. `--gm-up-grip` (a bin is raised only if the front tyre kept that mean grip fraction, written for the x -550 entry bins) is the live, measured fix; model `designed-pvs35rg-gm105-ug60-mem-gate` uses 0.6.
- **`--gm-up-grip 0.6` (`designed-pvs35rg-gm105-ug60-mem-gate`, 2026-12-01, `paired_ladder9.jsonl`): 0 of 2, same place.** Both sessions went off in lap 1 at t 202 s (4.5 and 3.7 m beyond; one spin, yaw peak 155 deg/s) at the bend before the 2570 m hairpin. So the out lap's raising of the entry bins is not the cause either: with the raise gated on front grip the failure is unchanged. What is left is that the bend has only a few percent of headroom: cap 1.0 passes in 4 of 4 sessions, cap 1.05 fails in 7 of 8 sessions in lap 1 to 3 (one session passed, with the floor 0.55), whatever the margin rule, and the 1.05 laps that did pass were not faster (1:59.7 against 1:59.5).
- **Bisection of the cap at 1.025 (`designed-pvs35rg-gm1025-mem-gate`, `paired_ladder10.jsonl`): 1 of 2, no pace gain.** Session 1 ran six clean laps (2:00.5, 1:59.9, 1:59.5, 1:59.3, 1:59.3, 1:59.1) and went off in lap 7 (t 919 s) at the same bend: front grip 0.42 at x -555, z -86, 0.22 by x -539, off at x -510, z -16 (4.8 m). Session 2 was clean for 8 laps (mean 1:59.6, kerb strike 1). Not faster than the cap 1.0 arm (1:59.5), and one failure in two sessions, so the cap stays at 1.0 and the lever is closed from 1.0 to 1.10.
- **Less early braking: `designed-pvs35rs-mem-gate` (`--brake-share-ratio 1.8 2.4 0.8`, `paired_ladder11.jsonl`): clean, 2 of 2, no pace gain.** Session 1 laps 1 to 8: 2:00.1, 1:59.6, 1:59.2, 1:59.0, 1:58.8, 1:58.8, 1:58.9, 1:59.0 (mean 1:59.2); session 2: 2:00.4, 1:59.5, 1:59.5, 1:59.2, 1:59.5, 1:59.1, 1:58.7, 1:59.2 (mean 1:59.4). Mean 1:59.3 against 1:59.45 for the six `pvs35rg-mem` sessions, 0.15 s, inside the session noise (about 0.3 s per lap). One session had a bend yaw peak of 113 deg/s (the others 82 to 91), a sign of less margin. Not a lever; the control stays `pvs35rg-mem`.
- **Faster map climb: `designed-pvs35rg-gu20-mem-gate` (`--gm-up 0.2`, `paired_ladder12.jsonl`): clean, 2 of 2, about 0.3 s faster.** Session 1 laps 1 to 8: 2:00.0, 1:59.3, 1:59.3, 1:59.5, 1:59.1, 1:59.0, 1:59.2, 1:58.9 (mean 1:59.3); session 2: 1:59.3, 1:59.3, 1:59.3, 1:59.4, 1:58.5, 1:58.6, 1:58.9, 1:58.8 (mean 1:59.0). Mean 1:59.15 against 1:59.45 for `pvs35rg-mem`; the early laps are where it gains (lap 1 1:59.3 in session 2 against 2:00.0 to 2:00.4). Bend yaw peaks 81 and 76 deg/s (lower than the baseline's 84 to 89), largest offset 6.4 and 5.5 m, 2 kerb strikes in one session. Small gain, within about one noise width, so it needs the next step to confirm. Current best clean candidate.
- **`designed-pvs35rg-gu40-mem-gate` (`--gm-up 0.4`, `paired_ladder13.jsonl`): clean, 2 of 2, new best.** Session 1 laps 1 to 8: 1:59.8, 1:59.0, 1:58.7, 1:59.1, 1:59.1, 1:59.2, 1:58.4, 1:58.7 (mean 1:59.0); session 2: 1:59.9, 1:59.2, 1:59.2, 1:58.8, 1:58.6, 1:58.9, 1:58.8, 1:58.7 (mean 1:59.0). 0.15 s better than 0.2, 0.45 s better than the 0.1 baseline; yaw peaks 81 and 86 deg/s, largest offset 5.2 and 5.3 m, no events.
- **`designed-pvs35rg-gu80-mem-gate` (`--gm-up 0.8`, `paired_ladder14.jsonl`): clean, 2 of 2, new best, the climb is saturated.** Session 1 laps 1 to 8: 1:59.6, 1:58.9, 1:59.0, 1:58.8, 1:58.4, 1:58.6, 1:58.4, 1:58.5 (mean 1:58.8); session 2: 1:59.6, 1:59.1, 1:58.7, 1:59.0, 1:58.8, 1:59.1, 1:58.8, 1:59.6 (mean 1:58.8). Another 0.2 s against 0.4; 0.45 + 0.2 = 0.65 s better than the 0.1 baseline in total. Largest offset 5.9 and 5.2 m, yaw peaks 86 and 71 deg/s, no events. A pass already reaches the cap, so a higher value changes nothing; lap 1 (1:59.6) is still 1 s slower than laps 5 to 8, which the out lap (`--outlap-scale 0.97`) is the next suspect for.
- **Out lap at full speed: `designed-pvs35rg-gu80-os100-mem-gate` (`--outlap-scale 1.0`, `paired_ladder15.jsonl`): clean, 2 of 2, no gain.** The out lap itself was 1.4 s faster (2:14.6 and 2:14.5 against 2:15.9 and 2:16.0), but the timed laps were not: means 1:59.2 and 1:59.1 (laps 1 to 8: 1:59.8, 1:59.3, 1:59.3, 1:59.4, 1:59.0, 1:58.9, 1:59.3, 1:58.9 and 1:59.9, 1:59.1, 1:59.4, 1:59.1, 1:58.9, 1:59.0, 1:58.8, 1:58.8) against 1:58.8 for `gu80`, 0.35 s slower, about one noise width. Largest offset 5.2 and 6.5 m, 1 kerb strike. The out lap speed does not carry into lap 1, so the scale stays 0.97 and `designed-pvs35rg-gu80-mem-gate` stays the best.
- **Slide loss halved: `designed-pvs35rg-gu80-gd03-mem-gate` (`--gm-down 0.03`, `paired_ladder16.jsonl`): clean, 2 of 2, no gain.** Means 1:58.8 and 1:58.9 (laps 1 to 8: 1:59.7, 1:59.2, 1:58.7, 1:58.6, 1:58.8, 1:58.9, 1:58.5, 1:58.3 and 1:59.7, 1:59.3, 1:58.9, 1:58.3, 1:58.6, 1:58.6, 1:59.0, 1:58.5) against 1:58.8 for `gu80`. Largest offset 5.6 and 5.1 m, no events. In clean sessions the slide loss rarely acts, so it is not a pace lever (and it is not a risk at 0.03 either); `gu80` stays the best.
- **The S before the 2570 m hairpin, clean laps against failing laps (2026-12-01, `signals_*` of `paired_ladder14` lap 4, `paired_ladder10` lap 7):** a left (lateral acceleration +15 m/s^2 at z -150 to -135) then a right (-17 to -21 m/s^2 from z -117 to -45, 70 m) at 42 to 44 m/s. In the right-hander the front grip sits at 0.42 to 0.49 for the whole 70 m in clean and failing laps alike, the car runs 2.3 to 3.4 m wide of the line (`lat_err` at z -46: 2.9 clean, 3.4 failing) with steering at 0.36 to 0.45 and the throttle at the corner-lift duty of 0.5; then the hairpin entry follows at z -45 to -20 with steering reversing to -0.2 to -0.9. A clean lap has 0.4 to 0.9 brake in the left-hander (z -123 to -101); the failing laps brake less there (0 to 0.27) and enter the right-hander 1 to 2 m/s faster (44.5 against 43.8 m/s). So the right-hander runs at the front-tyre limit in every lap, and the few percent that fails is the entry speed into it.
- **Earlier run-wide guard: `designed-pvs35rg-gu80-gm105-lf10-mem-gate` (`--gm-max 1.05 --lat-free 1.0 --lat-span 6`, `paired_ladder17.jsonl`): 0 of 2, worse.** Both sessions went off in the out lap at t 79.6 s at the same S (x -525, z -31, 4.5 m beyond), at only 38 m/s: with the guard the target at the right-hander exit fell from 35.1 to 31.1 to 28.0 m/s, the car braked at 0.38 with the fronts at 0.23 and the steering went to -1.0 (sideslip -15 degrees). Slowing in the middle of the bend with saturated fronts does harm; the speed has to be shed before the turn-in. Default guard (2.5 m, span 8 m) stays.
- **Raise gated at 0.85 front grip: `designed-pvs35rg-gu80-gm105-ug85-mem-gate` (`--gm-max 1.05 --gm-up-grip 0.85`, `paired_ladder18.jsonl`): clean, 2 of 2, but no pace gain and one near miss.** First time the cap 1.05 completes both sessions without a track-limit event (the bins of the S keep their start value because the out lap passes it at 0.64 to 0.68 front grip, below the 0.85 gate). Session 1 laps 1 to 8: 1:59.7, 1:58.8, 1:58.0, 1:58.9, 1:58.8, 1:58.5, 1:59.3, 1:59.0 (mean 1:58.9, best 1:58.0); session 2: 2:00.1, 1:59.5, 1:59.1, 1:58.9, 1:58.9, 1:58.8, 1:58.8, 1:58.4 (mean 1:58.8). Against 1:58.8 for `gu80` at the cap 1.0, so the cap 1.05 still brings no pace, and session 2 recorded a spin in the bend log (yaw peak 144 deg/s) that the car recovered from inside the limits, largest offset 7.4 m (the others 5 to 6.5 m). It repairs the reliability of the higher cap but there is nothing to gain from it: the faster configuration is not faster. The lap time is set by the front-tyre limit in the S (lateral acceleration 17 to 21 m/s^2 at front grip 0.42 to 0.49), which no map level changes.
- **Brake gain 0.35: `designed-pvs35rg-gu80-bg35-mem-gate` (`--brake-gain 0.35`, `paired_ladder19.jsonl`): 1 of 2, faster early laps, no better later.** Session 1: laps 1 and 2 at 1:58.7 and 1:58.7, then an off-track in lap 3 (t 438.5 s) at the S before the hairpin (x -521, z -23, 3.9 m beyond; front grip 0.43 at z -104, 0.30 and 0.16 by z -48 to -34 while the car braked 0.0 to 0.48 against a commanded 1.0). Session 2 clean, 8 laps: 1:58.6, 1:58.9, 1:59.1, 1:59.3, 1:58.4, 1:59.5, 1:59.4, 1:58.9 (mean 1:59.0, against 1:58.8 for `gu80`; lap 1 about 1 s faster than the 1:59.6 to 2:00.1 of the others, later laps no faster). Same S, same mechanism (the car enters the right-hander at the front limit), so the brake gain moves time into lap 1 but not the equilibrium, and it costs a failure. Not kept.
- **Brake gain 0.30 (`designed-pvs35rg-gu80-bg30-mem-gate`, `paired_ladder20.jsonl`): 0 of 2, both in lap 1.** Both sessions went off at t 201.5 and 201.7 s at the S (4.6 and 3.0 m beyond). Brake gain 0.35 passed lap 1 in both of its sessions and 0.25 in all of its, so the gain does not order the outcomes: the S sits at a threshold where small differences between sessions decide, and the failures at 0.30 and 0.35 look like the same random hit rather than a trend. Brake gain stays 0.25.
- **What this means for the clean counts:** with a per-session failure rate at the S that is not small for any setting that is faster (1.025 cap: 1 of 2; 1.05: 7 of 8 and then 0 of 2 with the gate; gain 0.35: 1 of 2; gain 0.30: 0 of 2) a clean "2 of 2" is weak evidence. Only `pvs35rg-mem` (4 of 4) and its descendants `gu40` (2 of 2) and `gu80` (2 of 2) have more than the minimum. The next step before any further speed step is a longer clean sample of `gu80` (at least four more sessions) to put a number on its reliability at the S.
- **`gu80` reliability sample (`paired_ladder21.jsonl`, four 8-lap sessions): 3 of 4 clean, 5 of 6 with the first two.** Clean sessions: means over laps 1 to 8 of 1:59.1, 1:59.0 and 1:59.3 (best laps 1:58.7, 1:58.1, 1:58.8), slightly slower than the 1:58.8 of the first two sessions. Session 4 went off at t 797.8 s in lap 6 at the S before the 2570 m hairpin (x -517, z -21, 4.8 m beyond, speed 31 m/s, sideslip -18 degrees, brake 0.34 against 0.0 a sample earlier). Same bend, same mechanism as every other failure, so this is the point where speed starts to cost reliability (about 1 session in 6 at 1:59.0; `pvs25rg` at 2:02 was 11 of 11). The loop moves to reliability: the S has to be entered with a plan that accounts for the combined braking and cornering load of the front tyres (friction ellipse), not for each separately.
- **`gu40` reliability sample (`paired_ladder22.jsonl`, four 8-lap sessions): 1 of 4 clean, 3 of 6 with the first two.** Session 1 clean (mean 1:58.9, best 1:58.4); sessions 2, 3 and 4 went off at the S before the hairpin (x -512, z -18) after 4, 6 and 6 timed laps (707, 946 and 947 s), laps before that 1:59.2 to 1:59.3 means. So `gu40` is no more reliable than `gu80` (5 of 6) and its earlier 2 of 2 was luck; the grip-map raise rate (`--gm-up` above the default) is the common factor, since `pvs35rg-mem` without it was 4 of 4 clean (about 1:59.5). The failures arrive after several clean laps, when the map has been raised in the S bins. Next: sample `pvs35rg-mem` further as the clean baseline and try a lower raise rate (`--gm-up 0.2`).
- **`gu20` reliability sample (`paired_ladder23.jsonl`, four 8-lap sessions): 1 of 4 clean, so the raise rate is not the factor.** Session 1 clean (mean 1:59.4, best 1:58.8); sessions 2, 3 and 4 went off at the S (x -511 to -513, z -17 to -19) after 5, 4 and 7 timed laps. Means before the failures 1:59.2 to 1:59.4, the same as `gu40` and `gu80`. All `pvs35rg` variants together: `pvs35rg-mem` 4 of 4, `gu20` 1 of 4, `gu40` 3 of 6, `gu80` 5 of 6, 13 of 20 clean (65 percent), all at 1:59.0 to 1:59.4, against 11 of 11 for the lift speed 25 base `pvs25rg` at 2:01.95. The clean count does not order with the raise rate; the lift above 35 m/s is what costs reliability at the S (about 35 percent of sessions fail for a 3 s gain). `--gm-up` stays 0.8 for pace; the reliability step has to be a change at the bend itself, not another option scan.
- **`pvs30rg-gu80` (lift above 30 m/s, `--gm-up 0.8`, `paired_ladder24.jsonl`): 1 of 4 clean, 1:59.5, so the lift speed is not the factor either.** Session 1 clean (mean 1:59.4, best 1:58.9); sessions 2, 3 and 4 off at the S (x -512 to -513, z -17 to -19) after 5, 3 and 7 timed laps; laps before the failure 1:59.7 on average. Every configuration at 1:59.0 to 1:59.5 fails at the same place in about half of its sessions, whatever the lift speed (30 or 35) or the raise rate (0.2 to 0.8); only the 2:01.95 base `pvs25rg` is clean (11 of 11) and `pvs35rg-mem` (4 of 4, 1:59.5) might be. Failures come after 3 to 7 clean laps, so they depend on the carried map or on tyre wear rather than the first pass. Next: `pvs25rg` with `--gm-up 0.8` (lift 25, fast raise) to split the raise from the lift.
- **`pvs25rg-gu80` (lift above 25 m/s, `--gm-up 0.8`, `paired_ladder25.jsonl`): 0 of 4 clean, about 2:00.6.** All four went off at the S (x -512 to -513, z -18 to -19) after 5, 3, 7 and 6 timed laps (means before the failure 2:00.3 to 2:02.9). The clean base with only the fast raise added fails every time, so the raise rate above the 0.10 default is a cause of the failures, and the lift speed is not what protects it. Counts with `--gm-up` above 0.10: 0.2 1 of 4, 0.4 3 of 6, 0.8 with lift 35 5 of 6, with lift 30 1 of 4, with lift 25 0 of 4. The only configurations clean in four or more sessions are `pvs25rg` (11 of 11, 2:01.95) and `pvs35rg-mem` (4 of 4, the default raise, about 1:59.5). Next: four more sessions of `pvs35rg-mem` to confirm it as the clean faster base.
- **`pvs35rg-mem` confirmation (`paired_ladder26.jsonl`, four 8-lap sessions, default raise): 3 of 4 clean, 7 of 8 with the first four.** Clean sessions: means over laps 1 to 8 of 1:59.4, 1:59.5 and 1:59.3 (best laps 1:58.9, 1:58.9, 1:58.8); session 4 went off at the S (x -512, z -19) in lap 7 at 1:59.3 mean before. At the same pace as the `--gm-up 0.8` variants (1:59.0 to 1:59.4 sessions) with a failure rate of 1 in 8 against 1 in 3 or worse; this is the clean faster base for now (3 s faster than `pvs25rg`). The remaining failures are the same S failure, so a faster step needs the bend fix (a combined load plan or an earlier speed shed) and not another map or lift option.
- **`gu80-ug85` (`designed-pvs35rg-gu80-ug85-mem-gate`, `--gm-up 0.8 --gm-up-grip 0.85`, `paired_ladder27.jsonl`): 3 of 4 clean, means 1:59.1 (1:59.1, 1:59.1, 1:59.2; best laps 1:58.5, 1:58.7, 1:58.6).** Session 1 went off at the S (x -512, z -19) in lap 6 after 1:59.1 mean laps. The same count as `pvs35rg-mem` (3 of 4 here, 7 of 8 in total) at about 0.3 s better pace than it (1:59.4), and a clear improvement on the ungated `gu80` family (5 of 6, 3 of 4 in its last batch, 1:59.0 to 1:59.3) only in that the clean count is not worse. Four sessions cannot separate 3 of 4 from 7 of 8; four more are run to compare the two bases on equal samples.
- **`gu80-ug85` second sample (`paired_ladder28.jsonl`): 3 of 4 clean, 6 of 8 in total, mean about 1:59.1.** Means 1:59.0, 1:59.4 and 1:59.2 for the clean sessions (best lap 1:58.2); session 3 went off at the S (x -510, z -13) in lap 8. Against `pvs35rg-mem`: 6 of 8 clean at 1:59.1 against 7 of 8 at 1:59.4, so the gate buys about 0.3 s and does not cost a measurable amount of reliability, but neither does it remove the failure: every faster configuration so far fails at the S in one session of four to eight even with the gate. `pvs35rg-mem` stays the clean base, `gu80-ug85` the faster candidate; a better reliability step has to act on the bend entry (speed shed or combined load before the turn-in), which the map and lift options cannot do.
- **Bend-entry fix: `designed-pvs35rg-gu80-ug85-eh60-mem-gate` (`--ellipse-hold 60` on the gated `gu80`, `paired_ladder29.jsonl`): 4 of 4 clean, means over laps 1 to 8 of 1:59.5, 1:59.4, 1:59.5 and 1:59.5 (best laps 1:59.1, 1:59.0, 1:58.7, 1:59.0).** Trace behind it (`paired_ladder28.jsonl`, session 3, lap 8): after the right-hand bend (x -556, z -103) the car holds 41 m/s with front grip 0.3 to 0.5 and the plan asks for about 13 m/s^2 over the last 40 m to the hairpin, which saturated fronts cannot give: 30.8 m/s at x -517, z -20 against a plan of 21.4. The ellipse hold lets the bend's cornering load take braking capacity from the stretch after it, so the plan sheds speed earlier. Cost: about 0.35 s per lap against the ungated-hold `gu80-ug85` (1:59.1), the same pace as `pvs35rg-mem` (1:59.4), but with 4 of 4 clean against 6 of 8. First clean run after a reliability fix at the S; four sessions are still a small sample, so the next sessions also test it as the base.
- **Corner lift above 40 m/s on that base (`designed-pvs40rg-gu80-ug85-eh60-mem-gate`, `paired_ladder30.jsonl`): 0 of 4, all in the out lap.** Every session went off at t 185 to 191 s at x -890 to -892, z 167 to 171 (the early bend near x -825 to -863, z 210 to 241 in the open items), before any timed lap. So the ladder ends at 35 m/s: the lift speed above 35 does not reach the S, it fails earlier, at a bend where the lift is needed. Closed. Speed suffered at a different place than the S, so the S fix (`eh60`) stands as the base.
- **Speed ramp, cap 1.05 on the eh60 base (`designed-pvs35rg-gu80-ug85-eh60-gm105-mem-gate`, `paired_ladder32.jsonl`, one pair): 1 of 2, breaks at the S.** Session 1 clean, mean 1:59.1 (best 1:58.8, 0.4 s faster than `eh60`); session 2 went off in lap 3 (x -512, z -18). Trace: lap 2 passed the bend at 36.8 m/s at z -99, lap 3 at 43.4 m/s (plan 38.5 then 42.3) with fronts at 0.40 to 0.50, then sideslip -10 to -13 degrees from z -56; the brake limiters held the pedal at 0 (limiter bits 30, 14, 15) while the car was 4 to 7 m/s over the plan, reaching the hairpin at 28.7 m/s against 10.9 planned. The failure is the entry speed of the bend after the map raise, not the braking after it, so the ellipse hold cannot help. Next ramp step: cap 1.025.
- **Cap 1.025 on the eh60 base (`designed-pvs35rg-gu80-ug85-eh60-gm1025-mem-gate`, `paired_ladder33.jsonl`, one pair): 2 of 2 clean, 1:59.2 and 1:59.05 (best laps 1:58.9, 1:58.7), 0.3 s faster than `eh60` at the cap 1.0.** New best clean step; the cap 1.05 is the break point. Next ramp step: brake gain 0.30 on this base.
- **Brake gain 0.30 on the cap 1.025 eh60 base (`designed-pvs35rg-gu80-ug85-eh60-gm1025-bg30-mem-gate`, `paired_ladder34.jsonl`, one pair): 2 of 2 clean, 1:58.7 and 1:58.7 (best laps 1:58.3, 1:58.4), 0.4 s faster than the brake gain 0.25.** The brake gain failed in lap 1 at the S on the old base; with the ellipse hold it passes. New best clean step. Next ramp step: brake gain 0.35.
- **Brake gain 0.35 on the same base (`paired_ladder35.jsonl`, one pair): 2 of 2 clean, 1:59.3 and 1:58.8, no gain over 0.30 (1:58.7).** Brake gain saturates at 0.30. Next ramp step: corner lift above 38 m/s (35 is clean, 40 failed in the out lap at x -890) on the brake gain 0.30 base.
- **Corner lift above 38 m/s on the brake gain 0.30 base (`designed-pvs38rg-gu80-ug85-eh60-gm1025-bg30-mem-gate`, `paired_ladder36.jsonl`, one pair): 2 of 2 clean, 1:58.5 and 1:58.9 (best lap 1:58.1), about the same mean as 35 (1:58.7).** Little gain, no break. Next ramp step: lift above 40 on this base (it failed in the out lap at x -890 on the earlier base).
- **Corner lift above 40 on the bg30 base (`paired_ladder37.jsonl`, one pair): 0 of 2, both in the out lap at x -891 to -893, z 165 to 170 (t about 156 s of the run, the end of the out lap).** Trace against the lift-38 session: at the bend x -820 to -886 the lift-40 car runs 45 to 46 m/s with the plan at 47.6 m/s (x -848) while the local corner limit (`lvc`) there is 43.7 m/s; fronts fall to 0.55, then 0.00 at x -886 with the steering at -0.96 (understeer off), where the lift-38 car entered at 43 m/s with the fronts at 0.62 and passed. The plan sits about 4 m/s above the local corner limit at this bend (the early-excursion bend of the open items). Next: `--overload-cap 0.03 --overload-grip 0.7` on the lift-40 base, the rule being written to cap the target at the local corner limit when the fronts are loaded (it was only tried at the S).
- **Overload cap on lift 40 (`paired_ladder38.jsonl`, one pair): 0 of 2, the same place (x -891 to -892, z 167 to 168, out lap).** No effect: the rule acts once the fronts are already loaded, too late for the entry at this bend. Closed here too. Next: `--outlap-scale 0.94` on the lift-40 base, since the out lap speed does not carry into the timed laps (the 1.0 test) and the break is in the out lap.
- **Out lap scale 0.94 on lift 40 (`paired_ladder39.jsonl`, one pair): 0 of 2, the same place and time (x -889 to -890, z 171 to 173, t about 185 s).** The out lap speed is not the cause, so lift 40 is closed: the lift ceiling is 38 m/s (clean), 40 fails at the bend x -820 to -890 whatever the overload cap or the out lap scale. Next ramp step: cap 1.0375 on the lift-38 base (1.025 clean, 1.05 breaks the S entry speed).
- **Cap 1.0375 on the lift-38 base (`designed-pvs38rg-gu80-ug85-eh60-gm10375-bg30-mem-gate`, `paired_ladder40.jsonl`, one pair): 2 of 2 clean, 1:58.45 and 1:58.5 (best laps 1:58.15, 1:58.1).** New best, 0.2 s faster than the cap 1.025. Next ramp step: cap 1.05 on this base (the break of the earlier base, which had the brake gain 0.25 and lift 35).
- **Cap 1.05 on the lift-38 / brake gain 0.30 base (`paired_ladder41.jsonl`, one pair): 0 of 2, breaks at the S again** (session 1 in the out lap at t 230 s, x -509, z -12; session 2 in lap 3 after 1:58.6 laps, x -507, z -9). Same trace as before: the bend is taken at 44 to 45.5 m/s with fronts at 0.37 to 0.45 and sideslip -6 to -12 degrees, the brake limiters hold the pedal at 0 (bits 14, 10, 8) while the car is over the plan, and the car reaches the hairpin at 33 m/s against a plan of 26 to 27. The cap ceiling on this car is 1.0375 (clean) to 1.05 (break). Next fix: `--ellipse-hold 90` (60 is on) on the cap 1.05 base.
- **Cap 1.05 with `--ellipse-hold 90` (`designed-pvs38rg-gu80-ug85-eh90-gm105-bg30-mem-gate`, `paired_ladder42.jsonl`, one pair): 1 of 2.** Session 1 clean, mean 1:58.44 (best lap 1:57.94, the first lap under 1:58); session 2 off at the S in lap 5 (x -512, z -17) after laps averaging 1:58.5. Against 0 of 2 with the hold at 60 on the same cap, so a longer hold helps but does not close it. Next: `--ellipse-hold 120`.
- **Cap 1.05 with `--ellipse-hold 120` (`paired_ladder43.jsonl`, one pair): 1 of 2, no better than 90.** Session 1 off at the S in lap 2 (x -510, z -13); session 2 clean at 1:58.74 (best lap 1:58.49), slower than the hold 90 session. The hold length does not close the S at the cap 1.05 (60: 0 of 2, 90: 1 of 2, 120: 1 of 2). The ceiling stays the cap 1.0375 (clean, 1:58.5) with the hold 60; the cap 1.05 needs a change at the bend entry (its speed through the right-hander at the front limit), not a longer hold. Next ramp lever: see the next entry.
- **Session push starting at 1.02 (`--meta-start 1.02`, `paired_ladder44.jsonl`, one pair): 2 of 2 clean, no gain.** Laps 1 to 8: 2:04.7, 1:58.8 to 1:59.2 and 2:04.5, 1:58.5 to 1:59.1 (laps 2 to 8 about 1:58.6, the same as the base; lap 1 of both sessions 5 s slower, 2:04.6, where the base had 1:58.9). The push has no effect on the plateau. Closed. (Correction 2026-12-02: the slow lap 1 was not caused by the push; see the steering look-ahead entry below, every run from this one on has it.) The plateau of this car and track with the designed follower is 1:58.5 (cap 1.0375, lift 38, brake gain 0.30, hold 60, grip raise 0.8 gated at 0.85); every lever tried above it (cap 1.05, lift 40, brake gain 0.35, longer hold, start push) either breaks at the S or the bend x -890 or brings no time.
- **`--gm-low-grip 0.6 --gm-low-back 6` at the cap 1.05 (`designed-pvs38rg-gu80-ug85-eh60-gm105-bg30-ll60-mem-gate`, `paired_ladder45.jsonl`, one pair): 1 of 2.** New option (off by default): a loaded 20 m bin whose outer front grip stays under the threshold takes back this pass's raises of the bins just before it. Session 1 clean, laps 2 to 8 at 1:58.1 to 1:59.1 (mean about 1:58.3, best 1:58.06); session 2 off at the S in lap 5. Speed at z -130 (the braking zone before the right-hander) in session 1 climbs every lap, 45.4, 46.3, 46.4, 47.3, 46.8, 47.2, 47.6 m/s, while the fronts sit at 0.45 in the bend each lap: a learning ratchet with no feedback from the bend. In session 2 the look-back took the speed down to 34 to 41 m/s in laps 3 and 4, then lap 5 came back at 47.9 m/s and failed. The look-back of 120 m is too short, since the raises that feed the bend lie further back in the braking zone. Next: `--gm-low-back 12` (240 m).
- **`--gm-low-grip 0.6 --gm-low-back 12` at the cap 1.05 (`designed-pvs38rg-gu80-ug85-eh60-gm105-bg30-ll60b12-mem-gate`, `paired_ladder46.jsonl`, one pair): 2 of 2 clean, but no time.** Laps 2 to 8 (the steady laps) average 1:58.4 in both sessions (best 1:58.1), the same as the cap 1.0375 base (1:58.3 and 1:58.4 on the same laps); lap 1 is 2:04.5 and 2:05.0 (see the correction in the steering look-ahead entry below: it is not caused by the look-back). So the S can be held at the cap 1.05 (0 of 2, then 1 of 2 twice, now 2 of 2 as the look-back grew from 0 to 60 to 240 m), and the steady lap time stays 1:58.3 to 1:58.4: the cap is not the limit above 1.0375, the front tyres in the bend are. This closes the cap as a lever. The plateau of the designed follower on Imola with the Maserati is 1:58.3 to 1:58.4 per steady lap.
- **Steering look-ahead 10 on the best clean base (`designed-pvs38rg-gu80-ug85-eh60-gm10375-bg30-ha10-mem-gate`, `paired_ladder47.jsonl`, one pair): 2 of 2 clean but slower, steady laps 1:58.8 to 1:59.5 (mean about 1:59.2) against 1:58.3 to 1:58.4.** Closed (the look-ahead 4 was rejected earlier, 8 stays). **Correction on lap 1:** in this pair lap 1 is 2:04.9 and 2:05.0 although no option here touches the first lap. The base pair (`paired_ladder40.jsonl`, run 2026-12-01) had lap 1 at 1:59.5 and 1:59.4; every run since (`paired_ladder44` to `47`, run after midnight on 2026-12-02) has lap 1 at 2:04.5 to 2:05.0 and the steady laps 0.1 to 0.8 s different. So the 5 s on lap 1 is a change of the session or the environment between those batches, not an effect of `--meta-start 1.02` or of the look-back, which the two entries above wrongly credited. Lap 1 and the steady laps of the arms of 44 to 47 are comparable with each other, not with the batches of 2026-12-01 or before; the closed verdicts stand because they rest on the steady laps and on off-tracks. Cause not found (candidates: the game date or time of day in the profile, the carried map file, the tyre state at the start). **Cause found (trace, 2026-12-02):** the 5 s is all in 3200 to 3600 m, the exit of the hairpin near x 28, z -13. In the slow lap 1 the gear column reads 2, 0, 3, 4, 5, 6 at 9 to 15 m/s with the rpm column stuck at 7432 (the rev limit) after the shift; the rev-limiter rule (rpm above 0.97 of the limit under power, one shift per 0.5 s) then upshifts every half second to 6th gear at 15 m/s and the car crawls (18 m/s where the fast lap has 32). Laps 2 and 3 pass the same corner in 2nd gear; lap 3 of the same session shows the same gear-0 glitch but recovers. New option `--limiter-sanity F` (off by default): from 3rd gear up the limiter upshift also needs the rpm implied by the speed and the gear to be above F times the limit. Test: `designed-pvs38rg-gu80-ug85-eh60-gm10375-bg30-ls50-mem-gate` (F 0.5).
- **Lap 1 loss, two tests, cause still open (2026-12-02).** (1) `--limiter-sanity 0.5` (`paired_ladder48.jsonl`, one pair): steady laps 1:58.2 to 1:58.7 as before, lap 1 2:04.6 and 2:04.7, no change; the gear trace shows the cascade is a symptom: at the hairpin (x 8, z -10) the lap 1 plan speed is 5.5 m/s (the fast lap of 2026-12-01 held 16.5 m/s), the car slows to 10 m/s, shifts up at 10 m/s with the rpm at 1700 to 2800 and crawls; the rev-limiter rule is not what shifts there, so the earlier cause above is wrong in its mechanism (the option stays off by default, harmless). (2) The saved grip map (`gtr2_driving/learned/4imol_gt_maserati_mc12.json`, git-ignored, carried across every batch, failed sessions included) moved aside to test whether its penalties at the hairpin bins (2880 to 3140 m at 0.6 to 0.78) slowed lap 1 (`paired_ladder49.jsonl`, the best base, a fresh map): lap 1 2:02.0 and 2:06.4, steady laps about 2:00.0, so a fresh map is 1.6 s slower in the steady laps and lap 1 is not fixed by it either. **The carried map is the asset that gives the 1:58.4 laps** (push 1.094, 133 bins, best time 1:57.89 in the file); the 1:58.3 to 1:58.5 plateau holds with that map, not from a clean start. The map was restored from the backup, a copy of the fresh one is kept next to it (`.fresh-2sessions.bak`). Consequence for the sample counts above: every batch of 2026-12-01 and 2026-12-02 ran on the map as the earlier sessions left it, so the clean counts are conditional on a trained map. Lap 1 stays open: the plan speed at the hairpin on lap 1 (5.5 against 16.5 m/s) is the lead.
- **Lap 1 loss: cause confirmed, the carried map's penalties at the hairpin approach (`paired_ladder50.jsonl`, 2026-12-02).** The restored map had bins 146 to 156 (2920 to 3120 m, the approach to the hairpin at x 28, z -13) at the floor 0.6, where the old file (`.pre-pvs25rg.bak`) had about 1.0. With those bins set to 1.0 (bins 140 to 160 raised to 1.0, nothing else changed) the best base ran lap 1 at 1:58.7 and 1:58.3 and the steady laps at 1:58.1 to 1:58.7: lap 1 5 to 6 s faster, now equal to the steady laps; both sessions clean (8 laps each, 1124 s). Mechanism: a lap 1 that slides at the hairpin approach writes a penalty into the map, the next session's lap 1 plans 5.5 m/s there and crawls (the gear cascade above is a symptom), and the crawl does not heal the bins, so the loss persists from session to session. The penalties came from earlier failing sessions (the batches of 2026-12-01 after the S failures) and went unseen because the steady laps heal. Not yet in the driver: a repair on load (bins below a floor raised, or heal on the first clean pass). The file was patched by hand (git-ignored); a copy of the unpatched file is `4imol_gt_maserati_mc12.json.pre-lap1-test.bak`.
- **`--mem-decay 0.15` (`designed-pvs38rg-gu80-ug85-eh60-gm10375-bg30-md15-mem-gate`, `paired_ladder51.jsonl`, one pair, on the unpatched map): lap 1 repaired, reliability lost, 0 of 2.** New option (off by default): at the start of a session every carried grip factor below 1.0 gains the value. Lap 1 ran 1:58.3 and 1:58.7 from the first session on (the hairpin-approach bins went from 0.6 to 0.75), the steady laps 1:57.8 to 1:59.0 (best lap 1:57.8, the fastest so far); but session 1 went off at the S in lap 5 (x -511, z -16) and session 2 in lap 7 (x -486, z 10). The decay lifts every penalised bin, including the bins of the S whose penalties are real, so the S loses the margin the penalties gave. Not kept. The hand repair of bins 140 to 160 only (`paired_ladder50.jsonl`, 2 of 2 clean) stays the way to fix lap 1. A repair in the driver has to tell a penalty from a crawl from one from a slide at the limit: for example a heal only of bins the car passed without grip use (a bin passed at under the planned speed). The live map is the hand-patched one again (copy: `.patched-lap1.bak`).
- **`--mem-decay 0.05` (`designed-pvs38rg-gu80-ug85-eh60-gm10375-bg30-md05-mem-gate`, `paired_ladder52.jsonl`, one pair, on the hand-repaired map): 0 of 2, closed.** Session 1 off at the S in lap 8 (x -510, z -15) after laps 1:58.3 to 1:59.0; session 2 off in its out lap at x -890, z 172 (t 185 s), the bend that lift 40 broke, after loading the map session 1 saved. Even a decay of a third of the 0.15 loses reliability and the second session inherits the first one's damage, so decaying penalties is not a pace lever here; the map penalties are part of what keeps the S and the bend at x -890 clean. The live map is restored from `.patched-lap1.bak` again.
- **Not to repeat:** `--fgrip-steer` (a front-grip steering limit) was rejected on 2026-11-25 in a paired test (spin in the bend in 2 of 4 treated sessions against 0 of 4 control; `docs/follower-redesign-plan.md`), so it is not a candidate for the S.
- **Plateau:** after the lift speed (to 35 m/s) and the map climb (to 0.8), five parameter levers in a row (grip cap, brake-share ratio, out lap scale, slide loss, overload margin) gave nothing or broke the 2570 m hairpin approach. Pace is now limited by the front tyres at the bend before that hairpin and by the ratchet equilibrium, not by these parameters; the next gain needs a model of the front-tyre limit at that bend.
- **Conclusion of the 2026-12-01 ladder:** clean best `designed-pvs35rg-mem-gate` (4 of 4 clean, mean 1:59.5, best lap 1:58.2). Three levers raised the pace in turn: carried maps (2:01.95 to 2:00.9), the corner lift speed 25 to 30 to 35 m/s (to 1:59.5). Two reliability levers failed to hold a higher grip cap (brake-share floor, front-grip gates), and the cap itself brings no pace, so it is closed. The next step up needs a different kind of change (the front-tyre model at the bend entry, see the mechanism note above), not another cap or margin.
- Next lever: use the `lvc`, `lim`, `brake0` and `brake` columns to find where a lap loses time against pursuit, not another global cap.

**Earlier note (superseded by the result above)**

- Pace screening (4 laps each, no memory): `pvs25rg` control, `designed-lrh-pvs30rg-gate-nomem` (lift above 30 m/s), `designed-lrh-pvs25rs-gate-nomem` (ratio rule 1.8 to 2.4, floor 0.8). Killed at the first session for maintenance; no `paired_screen1.jsonl` exists. Both screening models are committed (`49b9555`) and untested.

**Settled mechanisms (evidence in the sections below)**

- **Chicane cut** at x 47, z 357 (plus or minus 4 m): the feed-forward lead, `preview x speed + 4` m. The short lead at low speed (`--st-preview-slow 0.15`) cut it to about plus or minus 1.5 m (batch 16).
- **2570 m hairpin spin** (x -515, z -23): the plan asks for about 11 m/s² in its last 25 m with front grip near zero. The corner lift above 25 m/s and the ratio-based braking share keep it feasible (batches 22 to 31).
- **Lap-to-lap ratchets:** grip-map raise, session push, braking number. The caps (`--gm-max 1.0`, `--meta-hold-slide`, the ratio rule) hold them; releasing them brings back the x -1000 failures (batch 19).
- **Global braking share:** 0.7 is clean but gives pace back; 0.85 fails at the hairpin (batches 28, 29). The ratio rule is the variant that keeps both.
- **Bend before the hairpin:** exit speed rises 36.7 to 43.5 m/s over six laps in an empty-map session, but is flat at 42.4 m/s with carried maps (batch 32, 33).

**Rejected or not adopted (do not retry without new evidence)**

Lift-off ceiling 0; edge guard; `--ilc 0` alone; `--st-wn 1.6`; `--st-lat-scale 1.5`; `--st-head-ahead 4`; line margin (the line is the road centre); push 0.95 and 0.90; flat preview 0.2 or 0.3 (breaks the 38 m/s corner at x -880); `--gm-up-grip 0.75`; `--gm-back-live` or `--gm-undo-raise` alone; `--brake-kin 11`; `--ellipse` on the 4imol entry (already on there); `--ellipse-hold 30` (1 clean of 3, opt-in only); `--trail-floor 0.6`; push 1.06 to 1.10 (same laps); learned maps from the pursuit era (slower: 126.7 to 131.6 s, batch 20).

**Operational state at the end of the session**

- Nothing is running: no game, no test runner, no monitor. The `Documents\GTR2` config matches its snapshot, with no launcher lock or backup left.
- Game folder: `UserData/LOG/` is the game's own untracked output; the profile and replays are reverted.
- Learned Imola file `scripts/gtr2_driving/learned/4imol_gt_maserati_mc12.json` is the one the pvs25rg test sessions built (push 1.054, braking numbers about 8.2 m/s², best 121.57 s). The pursuit-era file is kept as `4imol_gt_maserati_mc12.json.pre-pvs25rg.bak` (the learned folder is git-ignored).
- Repository: `origin/main` is at `49b9555`. The 17 commits from this session were pushed after the checks passed (84 guard tests, publish scanner 0 blocks and 0 review items, changelog check). The branch is level with the remote.
- Scheduled tasks: none. Hooks: none found in the project or user settings. The old `/goal` was cleared.

**Next, when the user says maintenance is over**

1. Run the pace screening: `designed-lrh-pvs25rg-gate-nomem` (control), `designed-lrh-pvs30rg-gate-nomem`, `designed-lrh-pvs25rs-gate-nomem`, 4 laps each, no memory, `--stop-after-offtracks 1`. Decision rule: an arm that is clean and at least 0.7 s per lap faster over laps 2 to 4 gets one more session; otherwise it is dropped.
2. If nothing beats the control, step 2 needs a new lever. Candidates: the exit speed of the bend before the hairpin, and the hairpin's own braking. Use the `lvc`, `lim`, `brake0` and `brake` columns to see which limiter holds the car.
3. Donington only after Imola step 2, and only if the user asks.

> Superseded: the section "State at the end of 1 Dec" below was accurate on 1 December. This handover replaces it. It is kept for the record, not rewritten.


Offline reading of `scripts/gtr2_ui/runs/signals_20261126_201250.csv` (default designed follower, the stall run recorded in `docs/controller-competition.md`, section "The 640 m stall: mechanism and the first test"). Column meanings as in the log header; `herr` is heading error in degrees, `steer` is the command (−1 to +1), `fgrip` is front grip (0 to 1), `lat` is lateral error in metres.

## Sequence (time in seconds, speed in m/s)

| t | speed | yaw (°/s) | front grip | lat (m) | heading error (°) | steer |
|---|---|---|---|---|---|---|
| 518.2 | 66.8 | 7.0 | 0.98 | 0.6 | +6.6 | +0.14 |
| 519.6 | 65.6 | 19.4 | 0.81 | 2.5 | +3.3 | +0.10 |
| 520.1 | 62.4 | 12.9 | 0.78 | 2.3 | −2.2 | −0.04 |
| 520.5 | 56.5 | −1.8 | 0.88 | 0.7 | −9.2 | −0.19 |
| 521.0 | 49.9 | −18.4 | 0.70 | −1.4 | −14.8 | −0.29 |
| 521.5 | 46.8 | −30.2 | 0.43 | −1.5 | −24.5 | −0.41 |
| 521.9 | 44.5 | −31.5 | 0.24 | −0.7 | −36.2 | −1.00 |
| 522.9 | 37.9 | +7.6 | 0.14 | −10.5 | −56.3 | −1.00 |
| 524.7 | 12.0 | −1.9 | 0.05 | −43.2 | −116.2 | −1.00 |

## What the log shows

1. The car is at about 66 m/s in a fast section. Front grip falls from 0.98 to 0.78 over 2 s while the lateral error grows to 2.5 m.
2. Steering swings from +0.14 to −0.04 and then to −0.19 within about 0.5 s, while yaw is still positive. The command reverses before the yaw has settled.
3. Front grip drops from 0.88 to 0.24 between 520.5 and 521.9 s, as yaw goes to −31°/s. The front tyres saturate during the countersteer.
4. Steering reaches full lock (−1.0) at 521.9 s, when the heading error is −36°. From there the heading error grows without limit (−116° at 524.7 s), so the steering cannot recover the car.
5. Speed falls from 45 to 12 m/s as the car slides. This is the stall.

## Reading

- The first divergence is the front-grip fall at about 520 s, which precedes the countersteer. The reversal of steering at 520.1 s is the controller's response to a heading error that has already grown, not a cause. This is consistent with the front-grip precursor found at 700 m for pursuit (`docs/analog-driving.md`).
- The designed follower commands more steering than the front tyres can carry at 45 to 65 m/s. Full lock is reached once the front grip is at 0.24, so the controller is working against a saturated front axle.
- The preview flag (`--st-head-ahead 8`) reduced the stall but did not remove it: 2 of 4 designed sessions with the flag passed 640 m, and 2 stopped at x 663 to 666, z 441 to 444 (`docs/controller-competition.md`). The flag changes when the heading is measured, not the front-grip limit.

## Not established

- Whether the front-grip fall is caused by the steering reversal, by speed, or by the bend's curvature. The log shows the sequence, not the cause.
- Whether a steering rate limit or a lower steering gain at this speed would avoid the lock. No test has been run.
- Only two stall logs were read in this note (`201250` and `193437`); `193437` was not analysed.

## Next test (pre-registered, not run)

- **Question:** does limiting the steering command above 55 m/s prevent the front-grip collapse and full-lock stall at 640 m, with the heading preview kept on?
- **Arms (corrected 2026-11-28):** the first draft used `--steer-clamp`, which applies only to the pursuit follower, so it could not test the designed follower. The corrected arms: A, `--follower designed --st-head-ahead 8 --dyn` (control). B, the same plus `--fgrip-steer 0.9`, which scales the steering command by measured front grip / 0.9 when grip falls below 0.9 (the mechanism in the log: grip falls before the lock). Nothing else changes. `--dyn` is needed for the grip signal.
- **Sessions:** two pairs (four sessions), alternating arm order, with the same time budget as the earlier runs and a session time (`--total`) of at least 1,500 s so a slow lap is not cut short.
- **Measured:** whether each session passes 640 m; minimum front grip between 630 and 680 m; the maximum |steer| and time at full lock; lap completion.
- **Success:** arm B passes 640 m in all four sessions, and arm A keeps its record (2 of 4 pass). Full-lock time is lower in B.
- **Stop early:** if arm B stalls in the first pair, stop and reject the cap.
- **Not inferred:** a pass is evidence the cap avoids this stall only at 640 m; it says nothing about other sections or lap time.

Run 2026-11-28; result below. Launched through the launcher's usual safety rules.

## Offline simulator check (2026-11-28, `scripts/gtr2-follower-sim.py Imola/4Imol --follower designed --laps 1`)

- At the default grip (12 m/s² lateral limit), the simulated designed follower tracks the line with cross-track rms 0.99 m and max 3.3 m; pursuit gives rms 1.95 m and max 8.4 m. So the simulator favours designed, as the 2026-11-25 notes say.
- The simulator diverges as the grip limit falls: at 11 m/s² max 6.2 m, at 10 max 12.0 m, at 9 max 22.9 m (rms 6.1 m), and at 8 the car leaves the road.
- The game's stall is at 46 m off the line with full lock. The simulator at 9 m/s² reaches 23 m, which is the same kind of divergence, but the simulator does not show where it happens, and it has no front-grip collapse or steering saturation, so it cannot reproduce the sequence above.
- Why: `scripts/gtr2-follower-sim.py` (`simulate`, lines 22 to 79) fixes the speed to the planned profile (`speed = vprof[k]`, line 72), so the car never slows as it would in the game (46 to 9 m/s in the stall). Its only grip effect is a yaw-rate cap at lateral acceleration `--grip` (line 65 to 66). A simulator that matched the stall would need a front-grip state and a speed that responds to slide and braking.
- Speed-loss variant (scratch copy, not committed): speed falls by 0.8 × (lateral acceleration − grip) per second while the car is over the grip limit. Designed max error falls: grip 12 → 2.9 m (was 3.3), grip 10 → 4.9 m (was 12.0), grip 9 → 8.7 m (was 22.9). So a slowdown under slide makes the simulated car track better, the opposite of the game, where the car slows while sliding into the stall. This is a sign the slowdown in the game comes from the front-tyre saturation and the steering lock, not from a simple speed-under-slide rule.
- Front-tyre variant (scratch copy, not committed): the steering angle is limited so the front lateral acceleration, v²·tan(δ)/L, cannot exceed `--grip` (the usual understeer saturation). Results are identical to the unmodified simulator at grip 12, 10 and 9 (max 3.28, 11.97, 22.87 m). The existing yaw-rate cap already gives this effect, so the front-tyre form adds no new behaviour to the simulator. A real front-grip state (falling grip under load, as the log shows: 0.98 to 0.24) is still missing.
- Yaw-rate competitor prototype (scratch, removed from the repo): desired yaw rate = speed × road curvature (8 waypoints ahead) plus a correction of KL × lateral error, converted to a steering angle by atan(L·r/v) and divided by the steer-gain table. It left the road at every setting tried (KL 0.1, 0.3, 0.6; grip 12 and 9) and with pure curvature feedforward (KL 0, grip 30), in both sign conventions. The prototype is not validated: the fault is in its units or heading source, not in the idea. The next step is to check its command against the designed follower's command on the same samples before any tuning.
- Command comparison (same states, grip 12, scratch script removed): at 40 m (38 m/s, bend curvature −0.0054 rad/m) the curvature feedforward asks for a steering angle of 0.0147 rad (command −0.18), while the designed follower commands about −0.006 (0.0005 rad). At 0 m and 40 m the two commands differ by a few hundredths. So the designed follower steers far less than pure curvature feedforward on this section, and its tracking (0.99 m rms) does not come from the curvature term. One of two things is wrong: the simulated yaw does not follow the road curvature the way the car does, or the designed follower's gain table and feedforward are not what I assumed. A single-step unit test of yaw response to a known steering input is the next check.
- Unit check (scratch, removed): the simulator's heading from yaw matches the track's heading at every checked waypoint (dot product 1.000, so the heading convention is right). A steady steering angle of 1.0° at 38 m/s gives a yaw rate of 14.1°/s, a curvature of 0.0065 rad/m. The road at waypoint 80 curves at 0.0051 rad/m, which needs about 0.79° of steering. So the curvature competitor's magnitude (0.0147 rad, 0.84°) is right, and its sign matches the designed follower's command. The designed follower's applied steering at that point is 0.0005 rad (0.03°), about 30 times too small for the bend, yet it tracks at 0.99 m rms. That mismatch is unexplained. It could come from the delay queue in the simulator (`cmd_eff`, line 59), the gain applied, or the samples printed. Resolving it is the next step before any competitor is judged.
- **Resolved (scale artefact):** the mismatch came from my comparison, not the designed follower. The designed follower's feedforward uses the road's heading change over its own look-ahead (about 22 to 34 m, `dff = 0.25 v + 4`), where the curvature at waypoint 80 is −0.0013 rad/m, not the −0.0054 rad/m I took from an 8-waypoint (41 m) chord. The heading change over the 41 m chord is concentrated near its end, so the chord averages it down. At waypoint 80 the designed command is ff −0.0036 + heading +0.0028 + lateral +0.0002, divided by the gain, giving −0.009. The curvature competitor used the 41 m chord, so its feedforward was about four times too large at this point. Its failure is probably the look-ahead scale, not the idea; it needs re-running with the designed follower's look-ahead before any judgement.
- **Re-run with the designed look-ahead (`dff = 0.25 v + 4`), scratch, removed:** the curvature feedforward alone still leaves the road at grip 12 and at grip 9, with the lateral correction at 0 and at 0.5. The designed follower tracks at the same grip. So the difference is the heading feedback term (a × heading error, about 0.0028 at waypoint 80, comparable to the feedforward), not the look-ahead. Feedforward without heading feedback does not hold the car on this line in the simulator. The competitor's failure is therefore the missing feedback term, which is a substantive finding for any yaw-rate design.
- Delay check: the simulator's transport delay is not the cause. With `--delay 0` the designed follower gives rms 0.85 m (max 3.0 m), against 0.99 m (max 3.3 m) at the default 0.15 s. The delay changes tracking slightly but does not explain a 30-fold gap in the commanded steering.
- Reading: the simulator is not a predictor of this stall. A grip setting near 9 to 10 m/s² would be needed to reproduce the divergence at all, and that value has not been fitted to the game data. Use the simulator only as a qualitative check until it is.

## Competitor check with an existing heading-feedback follower (2026-11-28, offline)

The committed Stanley follower (`--follower stanley`, which has a heading term) was run in the simulator at the same grips, one lap, default settings:

| Grip (m/s²) | Designed: rms / p95 / max (m) | Stanley: rms / p95 / max (m) |
|---|---|---|
| 12 | 0.99 / 1.94 / 3.28 | 1.57 / 3.72 / 6.77 |
| 10 | 2.66 / 6.61 / 11.97 | 5.08 / 10.80 / 25.01 |
| 9 | 6.08 / 16.78 / 22.87 | left the road (more than 60 m) |

So the heading feedback alone does not make a follower robust at lower grip in the simulator; designed stays ahead at every grip tested. This is a simulator result only and says nothing about the game stall. The yaw-rate competitor with a heading term is still not built; this check only rules out Stanley as the answer.

## Yaw-rate damping on the designed follower (2026-11-28, offline, `--use-damp`)

The designed follower's existing yaw-rate error term (`--use-damp`: the yaw rate less the rate the line needs, divided by 90) was run at the same grips, one lap:

| Grip (m/s²) | Designed, no yaw damping: rms / p95 / max (m) | Designed with `--use-damp`: rms / p95 / max (m) |
|---|---|---|
| 12 | 0.99 / 1.94 / 3.28 | 1.05 / 2.34 / 3.26 |
| 10 | 2.66 / 6.61 / 11.97 | 1.93 / 2.95 / 12.25 |
| 9 | 6.08 / 16.78 / 22.87 | 3.71 / 6.04 / 22.82 |

At grip 9 the yaw-rate term cuts rms by about 40 % and p95 by about 60 %, but the maximum excursion is unchanged (22.8 m), so a single large excursion remains. At grip 12 it is slightly worse. This is a simulator result on a fixed-speed bicycle model and is not evidence for the game stall; the game's stall involves front-tyre saturation the model does not have. Not yet tested in game.

**Where the 22.8 m excursion is (grip 9, `--use-damp`, scratch run, removed):** the error first passes 10 m at waypoint 295 (speed 25.0 m/s, lateral −10.1 m, yaw rate −20.6°/s). The maximum, −22.8 m, is at waypoint 307 (speed 39.4 m/s, yaw rate −13.1°/s). So the excursion starts in the slow entry at about 25 m/s and grows as the car accelerates onto the next section. This is the same pattern as the game stall: the car is already off the line before the fast part, and the controller cannot pull it back. It does not show the mechanism. **Feasibility check (scratch run, removed):** the planned speed through waypoints 285 to 297 implies a lateral acceleration (v² × curvature) of 9 to 13 m/s². The simulator's grip in this run is 9 m/s², and the planner was set to 11 m/s² (its default `--lat`). So the plan asks for more lateral load than the simulated car can produce over the whole entry, and the car cannot follow it. The simulator still forces the speed to the plan (`speed = vprof[k]`), so the car is faster than its own yaw response allows, and the error builds from waypoint 295. The 22.8 m maximum at 307 comes after the curvature has ended (lateral load under 1.5 m/s²): the car carries its heading off the line out of the bend. Reading: the excursion is largely a planner-versus-grip mismatch in the simulator, not evidence about the controller. A fair test must plan at the same grip the simulator uses.

**Re-run with the planner at the simulator's grip (`--lat` equal to `--grip`), one lap:**

| Grip (m/s²) | Designed: rms / p95 / max (m) | Designed `--use-damp`: rms / p95 / max (m) |
|---|---|---|
| 12 | 1.25 / 2.45 / 6.01 | 1.22 / 2.54 / 5.46 |
| 10 | 1.39 / 3.10 / 6.88 | 1.25 / 2.48 / 5.88 |
| 9 | 1.54 / 3.55 / 7.55 | 1.30 / 2.57 / 6.19 |

Matching the planner removes most of the earlier 6 to 23 m errors at grip 9 (the designed follower's maximum falls from 22.9 m to 7.6 m without damping). The yaw-rate term's gain is small once the plan is feasible (grip 9: maximum 7.6 to 6.2 m, rms 1.54 to 1.30 m). So the earlier apparent controller failure at low grip was largely a planning mismatch in the simulator, not the controller's limit. This matters for the game too, as a hypothesis only: the committed Imola preset (`scripts/gtr2_driving/track_params.json`, key `4imol`) plans with `--live-lat 16`, and its `4imol:fixed` variant with `--lat-accel 11`. Neither is the 9 m/s² grip the car shows near the stall, so a planning mismatch of this kind is possible in the game. The game's grip is not measured here, so this stays a hypothesis.

## Yaw-rate-style controller, first simulator scan (2026-11-28, scratch, removed)

A curvature-command controller was built in a scratch copy: steering = atan(L × κ_des) / steer gain, with κ_des = road curvature (look-ahead as in the designed follower) + KH × heading error + KL × lateral error. Planner at the simulator grip (`--lat` = `--grip`), one lap:

| Grip | KH | KL | Result |
|---|---|---|---|
| 9 | 0.10 | 0.002 | rms 1.16, p95 2.53, max 4.41 m |
| 9 | 0.10 | 0.001 | rms 1.17, p95 2.58, max 4.33 m |
| 9 | 0.08 | 0.002 | rms 1.41, max 5.02 m |
| 9 | 0.12 | 0.002 | rms 1.42, max 5.34 m |
| 9 | 0.10 | 0.003 | rms 3.66, max 18.19 m |
| 9 | 0.10 | 0.005 | left the road |
| 10 | 0.10 | 0.002 | rms 1.54, max 7.08 m |
| 12 | 0.10 | 0.002 | rms 1.82, max 8.82 m |
| 12 | 0.10 | 0.005 | left the road |

Reading: at grip 9 the best setting beats the designed follower with the planner matched (rms 1.16 against 1.54, maximum 4.4 against 7.6 m). But the margin is very narrow: KL 0.003 or 0.005 degrades or leaves the road, and the best setting does worse at grip 10 and 12 than at 9. The gains were chosen by looking at grip 9, so this is fitted to the same data and not validated. It is a simulator result on one lap of one track. Not tested in game. Not a candidate until it holds at several grips and on another layout.

**Second layout (Donington, `4Donington`, same gains, planner matched to grip, one lap):**

| Controller | Grip 9: rms / max (m) | Grip 12: rms / max (m) |
|---|---|---|
| Yaw-rate-style, KH 0.1, KL 0.002 | 1.80 / 7.73 | 1.99 / 6.70 |
| Yaw-rate-style, KH 0.1, KL 0 | 2.37 / 5.57 | not run |
| Yaw-rate-style, KH 0, KL 0 | left the road | not run |
| Designed follower | 1.96 / 10.79 | 1.36 / 6.20 |

On Donington the yaw-rate-style controller beats the designed follower at grip 9 (rms 1.80 against 1.96, maximum 7.7 against 10.8 m) but is worse at grip 12 (rms 1.99 against 1.36 m). The lateral term helps at grip 9 (rms 2.37 to 1.80 m). So the gains that looked good on Imola are not a general improvement: the result depends on the layout and the grip. The controller stays on the road in both layouts with a heading term. Simulator only; not tested in game.

## Game test: planner lateral limit (pre-registered, 2026-11-28, running)

- **Question:** does a lower planner lateral limit (`--live-lat`, which the committed Imola preset sets to 16) reduce the designed follower's 640 m stall in the game?
- **Arms:** A, the designed-follower control used in the earlier 640 m tests (`--follower designed --st-head-ahead 8 --dyn`, with the committed preset's `--live-lat 16`). B, the same with `--live-lat 11`. Nothing else changes.
- **Design:** two pairs, alternating arm order, three laps per session, session timeout 1,500 s. Command: `gtr2-paired.py --pairs 2 --laps 3 --timeout 1500 --a "--follower designed --st-head-ahead 8 --dyn" --b "--follower designed --st-head-ahead 8 --dyn --live-lat 11" --log paired_livelat_640.jsonl`.
- **Measured:** whether each session passes 640 m; lap times; spins and stalls; the speed through 4500 m (the cluster) as a check that arm B is not simply slower everywhere.
- **Success:** arm B passes 640 m in all sessions it reaches, with no more stalls than arm A.
- **Stop early:** if arm B stalls in the first pair, reject the lower limit.
- **Not inferred:** a pass says the lower limit helps at 640 m only; it does not show the stall mechanism.

### Result (2026-11-28, `paired_livelat_640.jsonl`)

| Session | Arm | Outcome | Position or note |
|---|---|---|---|
| A1 | A (`--live-lat 16`) | lap not completed, run ended at 641 s | bend peak yaw 108°/s, no spin; the run's own note says "timeout" although the budget was 1,500 s (unclear, see below) |
| B2 | B (`--live-lat 11`) | stopped moving | x 661, z 448 (stall zone) |
| A3 | A | stopped moving | x 667, z 441 (stall zone) |
| B4 | B | stopped moving | x 671, z 437 (stall zone) |

- **Stop rule:** arm B stalled in the first pair (B2), so the lower planner limit is rejected.
- **Success rule:** not met. Arm B did not pass 640 m in any session it reached.
- **Control:** arm A also stalled (A3), so the control is not clean either. The earlier 2-of-4 pass record for this arm is not reproduced: here 0 of 2 control sessions passed the zone, and A1's timeout is unexplained.
- **A1 timeout explained, and a protocol deviation:** `gtr2-paired.py` sets the drive's own budget, `--total`, to `130 × laps + 200` seconds (590 s for three laps). The 1,500 s value I wrote in the pre-registration is only the outer timeout (`--timeout`). So the sessions had a 590 s drive budget, not the 1,500 s the pre-registration promised. A1 ran out of that budget (641 s including start-up), so it is a budget-limited session, not a stall and not a clean control. The three other sessions stopped moving before their budgets ran out (345 s, 366 s, 573 s). The pre-registered "at least 1,500 s" was not implemented; this run cannot test it as written. A rerun needs a change to `gtr2-paired.py`: it builds the drive string itself and hard-codes `--total` from the lap count, so `--drive-args` cannot override it.
- **Reading:** lowering the planner limit to 11 m/s² does not prevent the 640 m stall, consistent with the earlier rejection of the grip-scaled steering cap. This does not show the planner is correct; it shows that changing the planner's lateral limit alone does not fix this stall.

## Heading guard in the logs (2026-11-28, offline, three logs, scratch script removed)

When the heading error exceeds the guard threshold (12°) above 15 m/s, the guard cuts the target in 38 to 63 % of samples, with a median cut of 0 to 5 % (ratio 0.95 to 1.00). The heading error one second later is lower in the median (−2.5, −5.0 and −8.9°).

Reading: the guard acts often but gently on these logs, so it is not the main speed control at the stall. The fall in heading error may be the car settling on its own, not the guard's doing: these samples are not matched to a no-guard run, and a large heading error tends to shrink without intervention. This is consistent with the earlier guard replications (heading error higher with the guard on at 1150 m), but it does not explain them. Not established.

## Donington baseline with default settings (2026-11-28, `paired_donington_base.jsonl`)

- **Setup:** `gtr2-paired.py --layout Donington4Donington` with no driver flags in either arm (the committed defaults, not the designed follower), two pairs, three laps. Both arms identical, so this is a baseline, not a comparison.
- **Results:** A1 completed three bend laps (peak yaw 69 °/s, no spin). B2 stopped moving at x −508, z −189. A3 stopped at x −503, z −189. B4 stopped at x −496, z −188. The three stops are within about 12 m of each other, on lap 2.
- **Reading:** on Donington the default settings stall at one location in three of four sessions. That is the same kind of failure as the Imola 640 m stall, at a different point, and it means Donington cannot yet be used for a plan or a planner comparison. The next step is to test the designed follower with the Imola settings (`--follower designed --st-head-ahead 8 --dyn`) on Donington, as a baseline, before any plan. Run below.

### Designed follower with Imola settings on Donington (`paired_donington_designed.jsonl`)

- **Setup:** `--follower designed --st-head-ahead 8 --dyn` in both arms (a baseline, not a comparison), two pairs, three laps.
- **Results:** A1 (489 s) and B2 (491 s) and B4 (489 s) completed three bend laps with no spin (peak yaw 35 to 37 °/s). A3 stopped moving at 169 s, at x 90, z 192, on the first lap.
- **Reading:** three of four sessions completed, against one of four with the default settings (and three stalls at one spot). The designed follower with the Imola settings does better on Donington. The one stall (A3) is at a different spot from the default stalls and occurred early, so it is not the same failure. Four sessions is a small sample; this is a baseline, not a result on the controller. A plan for Donington can now be built from the completed clean laps, but the A3 stall needs its signal log read first.

### Donington speed plan (2026-11-28, built from clean laps)

- **Plan:** `scripts/gtr2_ui/runs/plan_donington_clean.json` (git-ignored): 159 points over a 3,986 m lap; per 25 m bin, the 75th percentile of the median speed over 15 clean whole laps. Clean means: at least 60 % coverage, peak |lateral error| under 8 m, no speed under 5 m/s. Speed range 12.2 to 65.9 m/s.
- **Sources:** the eight Donington sessions so far. Their controllers differ (the default settings in both arms of the baseline, and the designed follower with Imola settings in the second run), so the plan is built from mixed controllers. This is a limit.
- **Pre-registered test (not yet run):** designed follower with Imola settings in both arms; arm B adds `--plan-file` with the absolute path of the plan. Two pairs, three laps. Success: arm B completes all sessions and its clean-lap median is at least 1 s faster than arm A. Stop: any stall in arm B's first pair. Not inferred: a Donington result says nothing about Imola or the 640 m stall.

### Result: Donington plan test (`paired_donington_plan.jsonl`, 2026-11-28)

- **Arm A (designed, Imola settings, no plan):** A1 stopped at 457 s, at x −17, z 207. A3 stopped at 434 s, at x −502, z −190 (the same spot as the default-settings stalls). No arm A session completed a lap.
- **Arm B (designed, Imola settings, with the Donington plan):** B2 and B4 both stopped at 117 s, at the same point, x −683, z 98, with no bend laps. Both sessions failed within the first two minutes.
- **Stop rule:** arm B stalled in its first pair, so the plan is rejected as pre-registered.
- **Reading:** the plan made the early failure worse in both sessions, at a point the designed control did not reach (the control stalled at other spots, later). The control also stalled in both of its sessions, so this batch shows no completed lap for either arm. The mixed-controller plan is probably the cause: its speeds were taken from laps driven by controllers that were themselves stalling. The plan is not to be used. Not established for Imola.
- **Designed follower with Imola settings on Donington, no plan, all sessions to date:** 3 completed of 6 (the earlier baseline pair gave 3 of 4; this batch's control arm gave 0 of 2). The earlier completions do not reproduce, so the baseline is unstable on this layout.

**A3 signal log read (`signals_20261128_153811.csv`, 2026-11-28):**
- At about 123 s the car is at 11 to 15 m/s near x 101, z 181 (a slow section, not a fast one). Front grip falls from 0.31 to 0.00, heading error reaches 56°, yaw rate −90°/s, with steering at full lock (+1.0) and the target speed dropping to 4.7 m/s. So the collapse happens at low speed, unlike the Imola stall (45 to 65 m/s).
- Steering reverses to full lock the other way (−1.0) at about 129 s; the car slows to 0 by about 135 s.
- From about 135 s to the end of the log (140 s) the car is stationary at x 89, z 191, with lateral error −9.5 m, heading error 30°, steering at full lock (−1.0), and throttle at 0.6. It does not move. The controller keeps asking for throttle and lock, and nothing changes.
- **Reading:** this is a stuck state (stationary, full throttle, full lock, a large off-line error), the same condition the stuck-car recovery protocol is meant to test. It is a real, naturally occurring example, which the harness can be checked against. The grip collapse still precedes the lock, as on Imola, but at low speed, so the cause may be the controller's response to a large heading error at low speed rather than tyre saturation alone. Not established.

## Yaw-rate-style gain grid, both layouts (2026-11-28, offline, scratch script removed)

Curvature-command controller (κ_des = road curvature + KH × heading error + KL × lateral error), planner matched to grip, one lap. RMS and maximum cross-track error in metres. "Left the road" means more than 60 m off the line.

| Layout | Grip | KH 0.05, KL 0.001 | KH 0.10, KL 0.001 | KH 0.05, KL 0.002 | KH 0.15, KL 0.002 | Designed follower (matched) |
|---|---|---|---|---|---|---|
| Imola | 9 | 0.94 / 3.77 | 1.17 / 4.33 | left the road | 1.86 / 7.48 | 1.54 / 7.55 |
| Imola | 10 | 0.94 / 3.64 | 1.18 / 4.51 | 7.36 / 23.38 | 1.84 / 7.29 | not run |
| Imola | 12 | 0.98 / 3.55 | 1.23 / 5.15 | 3.32 / 9.78 | 1.85 / 7.59 | 1.25 / 6.01 |
| Donington | 9 | 1.42 / 6.45 | 1.54 / 6.50 | 18.19 / 57.26 | 2.97 / 12.68 | 1.96 / 10.79 |
| Donington | 10 | 1.31 / 5.92 | 1.49 / 5.88 | 2.45 / 7.04 | 3.37 / 14.36 | 1.61 / 8.37 |
| Donington | 12 | 1.18 / 5.28 | 1.41 / 5.52 | 2.01 / 8.33 | 3.00 / 13.69 | 1.36 / 6.20 |

Reading (simulator only, not game):
- **KL 0.001 is the stable setting on both layouts.** KL 0.002 is unstable at KH 0.05 (it leaves the road on Imola at grip 9 and reaches 18 m rms on Donington at grip 9). So the narrow stable range seen earlier is a property of the lateral gain, not of one layout.
- **KH 0.05 with KL 0.001 beats the matched designed follower at every grip on both layouts,** in rms and in maximum error. On Imola it is roughly 0.3 to 0.6 m lower rms, and on Donington about 0.2 to 0.5 m lower rms. The Donington margin is modest and shrinks at higher grip.
- **Grip dependence is weak at KL 0.001** (rms changes by 0.3 m from grip 9 to 12), against a strong dependence for the designed follower on Donington.
- **Limits:** one lap per cell, no delay or noise changes, and the gains were chosen from this same grid, so this is a development result, not a validated one. Game validation is still needed.

## Game test: yaw-rate follower on Imola (pre-registered, 2026-11-28)

- **Question:** does the yaw-rate follower (`--follower yawrate`, gains KH 0.05, KL 0.001, the stable setting from the grid) complete laps on Imola where the designed follower with the Imola settings stalls at about 640 m?
- **Arms:** A, designed with the Imola settings (`--follower designed --st-head-ahead 8 --dyn`). B, `--follower yawrate` with its default gains. Nothing else changes; the committed Imola preset is the lap check's default for both.
- **Design:** two pairs, alternating arm order, three laps per session, runner defaults (the drive budget is 130 × laps + 200 s, 590 s for three laps).
- **Measured:** stalls and stops, their positions (the 640 m point is x about 663 to 671, z about 437 to 448); completed laps and their times; peak lateral error per lap.
- **Success:** arm B completes all four sessions' laps past 640 m with no stop there, and its clean-lap median is no slower than arm A's.
- **Stop early:** arm B stops at the 640 m point in its first pair, which rejects it.
- **Not inferred:** a pass shows only that the controller clears this point on this layout; it says nothing about Donington (the simulator's Donington result is not a game result), grip, or the stall mechanism. The grid's gains were chosen on the same simulator, so this is the first real test of them.

### Result: yaw-rate versus designed on Imola (`paired_yawrate_imola.jsonl`, 2026-11-28)

- **Arm A (designed, Imola settings):** A1 stopped at 213 s, at x 634, z 444 (just short of the 640 m point). A3 stopped at 339 s, at x 669, z 439 (at the point).
- **Arm B (yaw-rate, default gains):** B2 stopped at 470 s, at x 663, z 444 (the 640 m point). B4 stopped at 114 s, at x −1,048, z −353, far from the racing line and early in the lap. B4 is a different kind of failure, not the 640 m stall (its log is read below).
- **Laps:** no session in either arm completed a lap. Bend peak yaw was 0 to 84 °/s.
- **Stop rule:** arm B stopped at the 640 m point in its first pair (B2), so the yaw-rate follower is rejected as pre-registered.
- **Reading:** the yaw-rate follower reached the same stall point as the designed follower and did not clear it, which is what the simulator could not predict. The simulator grid does not carry over to the game as tested here.

**B4 log (`signals_20261128_162707.csv`, out-lap, 2026-11-28):**
- From the start to about 20 s the car follows the line closely (lateral error under 0.5 m) and speeds up to 51 m/s at about x −573, z 391.
- At 23.8 s it brakes hard (brake 0.99) at 44 m/s, at x −665, z 372, with steering near zero. Yaw rate then goes to −39 °/s, front grip falls from 0.97 to 0.24 within about 2 s, and the heading error reaches −25°.
- The car then slides off the line (lateral error up to 17.6 m) and keeps moving through the infield at 20 to 50 m/s for about 20 s, with front grip oscillating between 0.2 and 0.98. It stops at x −1,048, z −353 with the heading error at 98° and steering and throttle held at full, a stuck state.
- **Reading:** this failure begins with heavy braking at high speed, which the controller did not cause (its steering is near zero before the slide). It is the same pattern as the stall: a front-grip collapse under braking into a corner, followed by a slide the controller cannot recover from. It is not the 640 m stall.

**Planner target through the braking (`target_v`, same log):** the target is 121 m/s at x −579 (22.0 s) and drops to 52 m/s by x −633 (23.1 s), with the car at 51 m/s. The planner's braking demand therefore appears only about 50 m before the corner, and the car brakes at full pedal from 51 to 35 m/s within about 1.5 s (roughly 1 g of deceleration). So the brake was requested late, at the point the planner first sees the corner, not through a planned braking ramp. This is a planner look-ahead problem, not a follower problem, and it is consistent with the earlier finding that the planner's targets exceed what the car can hold. Not established: whether the corner was in the planner's map at that distance.

**Designed follower versus pursuit: braking onsets on Donington (2026-11-28, four sessions each, scratch script removed).** A hard-brake onset is the first sample where brake reaches 0.9 above 35 m/s.

| Controller (Donington) | Onsets | Median speed | Median target | Median speed minus target |
|---|---|---|---|---|
| Pursuit (default settings) | 46 | 51.1 m/s | 46.3 m/s | 5.1 m/s |
| Designed (Imola settings) | 62 | 52.9 m/s | 46.8 m/s | 4.6 m/s |

Reading: both controllers begin hard braking about 5 m/s above the planner's target, so the late brake in the yaw-rate B4 log is not specific to the yaw-rate follower or to the designed follower. It is a property of the planner's braking request, which both share. The designed follower braked at a similar surplus.

**Does the braking surplus predict a slide? (eight Donington logs, 108 hard-brake onsets above 35 m/s, scratch script removed).** A slide is front grip below 0.5 or |yaw rate| above 20 °/s within 2 s of the onset.

| Surplus over target at onset | Onsets | Slide within 2 s |
|---|---|---|
| 3 m/s or less | 0 | — |
| 3 to 6 m/s | 81 | 61 (75 %) |
| More than 6 m/s | 27 | 9 (33 %) |

Reading: 70 of 108 onsets (65 %) are followed by a slide, so hard braking at these speeds usually slides. But the relation to surplus is not monotonic: larger surplus slides less often. So surplus is not the cause, at least in this form. Likely explanations, not tested: the large-surplus onsets are where the target has just fallen (the car was already slowing, so the front tyres had less load to work with), and the slide criterion also fires on turn-in yaw that is not caused by braking. Not established; the surplus analysis is not evidence that the planner's braking request causes the slides.

## Observability: what the game already reports (2026-11-28)

`scripts/gtr2_driving/telemetry.py` decodes, from the game's shared memory, more than the signal log recorded:
- **Body acceleration:** `accel`, three values in m/s² (lateral, vertical, longitudinal), at byte 164. The vertical value's gravity content is not yet checked.
- **Per wheel:** `lat` (lateral force, documented as newtons), `load` (tyre load, newtons), `grip` (a fraction), rotation, suspension deflection and ride height, at 67-byte spacing from byte 319. The layout was inferred from the terrain-name offsets and is marked "verify live" in the code.

Until 2026-11-28 the signal log recorded only the grip fraction (as `front_grip`, the minimum of the two front wheels). Lateral force and load were decoded but never written. So the measured lateral friction (lateral force over load) per tyre was available to the driver and absent from every log.

**Change (`be521a7`):** the signal log now writes `lat_fl, lat_fr, lat_rl, lat_rr` (lateral force), `load_fl, load_fr, load_rl, load_rr` (tyre load) and `ax_lat, ax_long, ay_vert` (body acceleration). Units and the wheel layout are unverified until a run writes them; the next step is a short session and a check that loads are of the order of thousands of newtons and forces are of the same order with lateral friction below about 2.

### Units check (`paired_observability_check.jsonl`, two one-lap sessions, 2026-11-28)

- **Loads:** 853 to 6,679 N per tyre, so newtons. ✓
- **Lateral forces:** −1,096 to −5,837 N per tyre. The sum of the four is about −12,600 N against `ax_lat` of −11.4 m/s² (about 1.16 g). That implies a mass of about 1,100 kg, which is plausible for this car, so the forces are newtons and the acceleration is in m/s². ✓ (one sample; to be checked over the whole log)
- **Lateral friction, force over load, at the sampled instant:** front left −1.16, front right −1.29, rear left −0.87, rear right −0.72. Lateral friction of about 1.2 on the front axle is consistent with the grip assumptions in the planner, but this is one sample.
- **Vertical acceleration:** `ay_vert` is near zero (−0.37), so the vertical value excludes gravity.
- **Wheel order (checked, 2026-11-28, two one-lap sessions):** in a turn the outer wheels carry the extra load. The yaw-rate sign convention is set in `scripts/gtr2_driving/telemetry.py` ("turning left makes it smaller"), so a positive yaw rate is a right turn. Over every sample above 15 m/s with lateral acceleration beyond 4 m/s² in the turn direction:
  - Right turns (`ax_lat` below −4 m/s², yaw about +13°/s, n about 400 per session): front left minus front right +2,232 and +2,212 N; rear left minus rear right +1,907 and +1,959 N.
  - Left turns (`ax_lat` above +4 m/s², yaw about −14°/s, n about 730 and 740): front left minus front right −2,366 and −2,298 N; rear −1,888 and −1,886 N.
  
  In both directions the outer wheels (left in a right turn, right in a left turn) carry the extra load, as they should. So the labels front left, front right, rear left, rear right are correct, and the earlier 3,450 N single-sample gap is a load-transfer effect in a turn, not a wrong order. Load transfer estimated at 1.16 g (mass about 1,100 kg, height about 0.4 m, track about 1.5 m) is about 2,900 N per axle, the same order as the observed 2,200 N, so the magnitude also fits.
- **Consequence:** per-wheel lateral friction (force over load) is usable from these logs.

### Per-wheel lateral friction over the whole check logs (two one-lap sessions, samples above 15 m/s, loads above 1,000 N)

| Wheel | Median | 90th percentile | 99th percentile |
|---|---|---|---|
| Front left | 0.30 to 0.31 | 1.06 to 1.11 | 1.49 to 1.51 |
| Front right | 0.38 | 1.15 to 1.19 | 1.57 to 1.58 |
| Rear left | 0.26 to 0.27 | 0.92 | 1.31 to 1.36 |
| Rear right | 0.35 | 0.98 to 1.00 | 1.39 to 1.40 |

The median is low because most samples are on straights; the 99th percentile (about 1.3 to 1.6 on each tyre) is the measured peak lateral friction the tyres reached in these laps. This is a measured game grip, per tyre, from one lap's worth of data.

**An inconsistency to resolve (not yet explained):** the body lateral acceleration (`ax_lat`) peaks at 19.7 to 22.2 m/s² (2.0 to 2.3 g) and its 99th percentile is 16.4 to 17.0 m/s². Four tyres at a peak friction of about 1.5 cannot sum to 2.3 g at a single instant, because the total lateral force is at most the total grip. So either the body acceleration includes spikes (kerb strikes, impacts; `docs/telemetry-anomalies.md`), or the per-wheel lateral forces are not all taken in the same frame at the same instant. The 99th-percentile wheel friction is the safer number until this is checked; the body acceleration peaks should not be used as grip without a check that they are steady, not spikes.

**Resolved (2026-11-28, offline, check logs):**
- **Not spikes:** only 4 of 400 samples above 10 m/s² are isolated single-sample spikes; the 2 g readings are sustained. The median jump between samples is 0.5 m/s².
- **Body and wheels agree:** the sum of the four lateral forces divided by (1,100 kg × `ax_lat`) is 1.16 to 1.19 across 585 high-lateral samples, a tight constant. So the forces and the body acceleration describe the same force; the implied mass is about 1,290 kg, not 1,100 kg (the 1,100 kg figure was an estimate).
- **The load includes downforce:** the sum of the four tyre loads is about 13.3 kN below 20 m/s, 20.7 kN above 50 m/s, and 15.4 kN in the high-lateral samples (median speed 31 m/s). The static weight is about 10.8 kN (1,100 kg) or about 12.7 kN at 1,290 kg. So at speed the tyres carry about 1.4 to 1.9 times the weight, which is aerodynamic downforce.
- **Why the friction stays near 1.5:** lateral force over (weight plus downforce) load is about 1.4 at 17 m/s² with a 15.4 kN load (1,290 kg × 17 / 15.4 kN). So the per-tyre friction ceiling (about 1.5) and the body reading of about 2 g are not in conflict once downforce is counted. Downforce is what lets the car reach 2 g with tyres at about 1.5 friction.
- **Consequence:** the planner's lateral limit should be a function of speed (it rises with downforce), not a constant. That is the speed dependence the mission asked for.

**Consequence for the planner:** the planner's live lateral limit (16 m/s², about 1.6 g) is above the per-tyre peak friction measured here (about 1.5). The per-tyre figure is a lower bound on the car's usable grip if the tyres were not saturated at every sampled peak, so the measured value is not a tight limit. Not established.

## The 640 m zone with per-tyre friction (2026-11-28, check session `signals_20261128_163524`, one lap, which did not stall)

Both one-lap check sessions pass through the zone (x 600 to 640, z 395 to 415) with the same sequence, so it is repeatable in this setup. Session 163524, lap 1 (the same pattern in 164021):

| t (s) | x, z | v (m/s) | target (m/s) | brake | throttle | steer | heading err (°) | yaw (°/s) | lateral err (m) | μ front left | μ front right |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 108.8 | 563, 347 | 41.3 | 37.7 | 0.98 | 0 | −0.05 | −2.0 | −4.7 | 0.40 | 0.06 | 0.25 |
| 109.5 | 586, 357 | 31.2 | 31.9 | 0.70 | 0 | −0.07 | −3.6 | −8.8 | 1.13 | 0.27 | 0.55 |
| 110.2 | 602, 367 | 23.0 | 21.8 | 0.31 | 0 | −0.07 | −2.7 | −5.5 | 2.50 | 0.02 | 0.32 |
| 110.9 | 613, 375 | 17.6 | 16.8 | 0.19 | 0 | −0.26 | −8.4 | −15.9 | 3.15 | 0.63 | 0.70 |
| 111.2 | 617, 379 | 16.6 | 16.6 | 0 | 0.54 | −0.28 | −10.9 | −23.5 | 3.30 | 0.85 | 0.86 |
| 111.6 | 621, 384 | 18.1 | 18.7 | 0 | 0.50 | −0.43 | −16.0 | −39.1 | 3.36 | 1.30 | 1.31 |
| 111.9 | 624, 390 | 20.0 | 26.1 | 0 | 0.50 | −0.58 | −18.8 | −44.7 | 3.21 | 1.43 | 1.47 |
| 112.3 | 626, 397 | 22.0 | 42.9 | 0 | 0.71 | −0.40 | −16.0 | −30.2 | 1.83 | 1.48 | 1.40 |

Reading (the ordering is what matters, from one lap):
1. **The lateral error starts during the heavy braking,** before any steering demand: 0.4 m at 41 m/s grows to 2.5 m at 23 m/s with the brake at 0.3 to 0.98 and steering near zero. The car is already off the line while it brakes.
2. **Yaw grows during the brake.** Yaw rate reaches −13 to −16 °/s at 17 to 23 m/s, while the brake is still on. Braking while the car is turning in, with the front tyres loaded and the steering unbalanced, is the first sign of trouble.
3. **Throttle comes back on a sideways car.** At 111.2 s the brake is released and the throttle goes to 0.5 at a heading error of −11° and yaw of −24 °/s. Power on while the car is rotating adds to the slide.
4. **Front tyres reach their friction limit** (μ 1.3 to 1.5) at 17 to 20 m/s, exactly where the car is most rotated. The lateral force is not the cause of the slide, but the car is at the limit there.
5. **The planner's target jumps** from 26 to 43 m/s within 0.4 s at 112 s, so the planner is asking for acceleration while the car is sideways.

**What this changes:** the earliest divergence is the braking phase, not the steering reversal and not the speed at 640 m. The stall is a combination of braking while off-line and re-applying throttle while rotated. This matches the mission's question about combined braking and cornering demands. The session did not stall, so this is a precursor and not proof of the stall mechanism. The test that follows from it is a throttle hold: keep the throttle off while the heading error and yaw are above a threshold, in a pre-registered pair. Not run.

## Game test: throttle hold at 640 m (pre-registered, 2026-11-28)

- **Question:** does holding the throttle off while the car is rotated (heading error above 8° and yaw rate above 20 °/s) get the designed follower past the 640 m zone, where it stalls?
- **Arms:** A, designed with the Imola settings (`--follower designed --st-head-ahead 8 --dyn`), the control that stalls at about 640 m. B, the same plus `--throttle-hold 8 --throttle-hold-yaw 20`. Nothing else changes.
- **Design:** two pairs, alternating arm order, three laps per session, runner defaults (drive budget 590 s).
- **Measured:** whether each session passes the zone (x 600 to 680, z 395 to 460) without a stop; the time the throttle is held; the minimum front grip and the peak lateral error in the zone; lap completion.
- **Success:** arm B passes the zone in all four sessions, and arm A keeps its record (it stalls in the zone in at least one session, as in the earlier controls).
- **Stop early:** arm B stops in the zone in its first pair, which rejects the hold.
- **Not inferred:** a pass shows only that the hold avoids this stall on this layout. The hold is a precursor-based guess (the throttle comes back on while the car is rotated), not a confirmed cause, and it can cost speed on the exit of a bend the car would otherwise take.

### Result: throttle hold (`paired_throttlehold.jsonl`, 2026-11-28)

- **Arm A (designed control):** A1 stopped at 389 s, at x 673, z 435 (in the zone). A3 stopped at 378 s, at x 670, z 438 (in the zone); the game was then left open on the exit menu (`CONFIRM_EXIT`), so the session's cleanup did not finish. The stop itself is a zone stall.
- **Arm B (throttle hold):** B2 stopped at 194 s, at x 669, z 439 (in the zone, in its first pair). B4 stopped at 523 s, at x 668, z 440 (in the zone).
- **Stop rule:** arm B stopped in the zone in its first pair, so the throttle hold is rejected as pre-registered.
- **Reading:** all four sessions stopped in the same zone, at the same place. The hold did not clear it, and it did not change where the car stops. Holding the throttle is not the fix. The earliest precursor (lateral error during braking, then rotation) was not removed by withholding power at the rotated stage, so the failure is earlier in the sequence or does not depend on throttle alone. Not established.
- **Side note:** A3 left the game on an exit menu after its stall, which the runner reports as "the game is left open: stopping". That is a runner cleanup issue, separate from the controller result. It should be looked at before the next batch.

## Two precursors reach the same zone (2026-11-28, offline, log `signals_20261126_201250`)

The earlier 26 November designed-follower stall (the full-lock sequence above) has no braking before it:
- From 510 to 518 s the brake is at 0 and the throttle at 1.0. The speed rises from 35 to 67 m/s, with the planner's target at 150 m/s (the cap) for most of that window.
- The heading error grows only from about 512 s (−4° to +7° at 518 s), with yaw up to −10 °/s, and the front grip stays near 0.98 until about 519 s, when the collapse starts.
- So this stall is a high-speed run into the zone with the planner asking for full power, not a braking-phase failure.

Comparing the two:
- **26 November (high speed, no braking):** a full-throttle run to about 66 m/s, a heading error that grows after the speed is high, then the grip collapse and full lock.
- **28 November, one-lap check (low speed after braking):** heavy braking from 41 to 17 m/s, lateral error from braking, throttle back on while rotated, front tyres at the limit at 17 to 20 m/s.

So the 640 m zone is reached in at least two ways, at different speeds, with different precursors. A single cause (braking, or throttle on a rotated car) would not explain both, and the throttle-hold result fits that: holding power did not stop a run that was already at speed. The fix may need to address the speed the car carries into the zone (the planner's target of 150 m/s on that stretch) rather than one control action. Not established: which of the two is the common cause.

### Planner speed into the zone, 26 November run (offline, scratch script removed)

For each logged sample (508 to 520 s), the maximum curvature over the next 60 waypoints of the Imola racing line gives the speed the upcoming bend allows (sqrt(grip / curvature), at grip 9 and at grip 16):

| t (s) | Car x, z | Speed (m/s) | Planner target (m/s) | Bend limit ahead, grip 9 / grip 16 (m/s) |
|---|---|---|---|---|
| 510.9 | 109, 17 | 39.8 | 150 | 60 / 80 |
| 513.6 | 227, 72 | 52.8 | 150 | 54 / 73 |
| 514.6 | 268, 103 | 56.3 | 150 | 42 / 56 |
| 516.4 | 348, 179 | 62.2 | 150 | 42 / 56 |
| 516.9 | 368, 200 | 63.6 | 150 | 19 / 26 |
| 517.9 | 409, 245 | 65.9 | 150 | 15 / 20 |
| 518.3 | 430, 268 | 67.1 | 88 | 15 / 20 |
| 519.2 | 479, 308 | 67.2 | 75 | 15 / 20 |

**Correction (same day, after checking the bend distance and the planner's own function):** the table above used the bend's curvature without its distance. Measured along the line, the sharp bend (curvature above 0.02 1/m) starts 307 m ahead at 516.9 s, 250 m ahead at 517.9 s and 218 m ahead at 518.3 s. At 150 m/s the target is feasible until the bend is within the planner's look-ahead, which is about 217 m at 65 m/s (25 m plus v² over 2 × 11 m/s²). So the planner's target was not infeasible when it was set. The earlier reading below, that the target was infeasible from 514 s, is withdrawn.

What the log does show, with the distances:
- The bend enters the planner's look-ahead at about 218 m. From there, stopping from 67 m/s to 20 m/s needs about 9 m/s², which is within the planner's 11 m/s² assumption, so the plan was just feasible.
- The brake pedal stays at 0 until about 519.7 s (roughly 150 m from the bend), and the target falls from 150 to 67 m/s only over 518.3 to 519.7 s. The braking the planner asked for at the look-ahead edge was not applied at the edge. That lag, not the target, is the mismatch: the pedal waits for the speed to exceed the target (the proportional brake term is zero while speed is below target), and the kinematic term is gated on the envelope speed.

Reading (superseded for the first two bullets, kept for the record):
- From about 514 s, the planner's cap of 150 m/s (`--speed 150`) stays in place while a bend ahead allows 42 m/s at grip 9 and 56 at grip 16. By 517 s it allows 15 to 26 m/s. (These limits are correct for the bend, but the bend was 250 to 307 m away, so they did not yet bind.)
- The target does fall, to 88 at 518.3 s and 75 at 519.2 s, but the car is still at 67 m/s. Deceleration from 65 to about 20 m/s over the roughly 150 m to that bend needs about 12.6 m/s², which is at the car's braking limit. A tracking lag or a late start makes it infeasible in practice.
- So the planner is not blind to the bend. It starts braking too late for the deceleration it assumes, because its brake window is short at high speed (25 m plus v²/2a for the planner's assumed a, which is about 180 m at 65 m/s). The fix candidate is a planner that starts braking earlier when the speed is high and the bend limit is far below it. Not yet tested.
- Caveat: the bend limit here uses the raw curvature and the grip given, not the planner's own lateral model (which uses the live estimate and the push factor). The limit is 20 m/s at grip 16 as well, so the conclusion does not depend on that choice.
- This is the speed-into-the-zone precursor, consistent with the 26 November high-speed stall and with the planner's targets being high (the earlier target versus curvature analysis).

## Game test: earlier braking plan (pre-registered, 2026-11-28)

- **Mechanism tested:** the planner's latest-braking envelope assumes the full 11 m/s² deceleration, so the braking point is set with no margin; the pedal then lags and the car arrives over the planned speed. `--brake-plan-share` (default 1.0) is the existing share of the map's deceleration the planner uses; below 1 it brakes earlier.
- **Question:** does a braking plan with 70 % of the mapped deceleration (`--brake-plan-share 0.7`) stop the designed follower stalling at about 640 m?
- **Arms:** A, designed with the Imola settings (`--follower designed --st-head-ahead 8 --dyn`), the control. B, the same plus `--brake-plan-share 0.7`. Nothing else changes.
- **Design:** two pairs, alternating arm order, three laps per session, runner defaults.
- **Measured:** whether each session passes the zone (x 600 to 680, z 395 to 460) without a stop; the speed at the bend entry (the first corner after the zone, about 220 m past 640 m); the time at which the brake first exceeds 0.5 relative to the bend; lap completion.
- **Success:** arm B passes the zone in all four sessions, and its entry speed is lower than arm A's.
- **Stop early:** arm B stops in the zone in its first pair, which rejects the plan share.
- **Not inferred:** a pass shows only that earlier braking avoids this stall on this layout; it is a planner margin, not the car's real braking capability, and the lap time may get slower.

### Result: earlier braking plan (`paired_brakeplan.jsonl`, 2026-11-28)

- **Arm A (designed control):** A1 stopped in the zone at 360 s (x 636, z 444). A3 timed out at 621 s, no stop.
- **Arm B (`--brake-plan-share 0.7`):** B2 timed out at 621 s, no stop, so it is not a zone stop and the stop rule did not trigger. B4 completed its session at 578 s without a stop.
- **Excursions (`gtr2-excursions.py`, off the line by more than 8 m):** A1 6, A3 7; B2 7, B4 5. The first excursion in all four sessions is at 32.5 to 32.9 s, before any braking region.
- **Reading:** the braking share does not change the early excursion, which happens before the braking it targets. The mixed stop outcome is not a clean result: two timeouts and one stop, with no arm passing all four. This does not show the braking plan helps. It is a weak result either way, and the early excursion is the failure to address first.

### Result: pursuit versus designed, same batch (`paired_pursuit_vs_designed.jsonl`, 2026-11-28)

- **Pursuit (arm A):** A1 and A3 completed their sessions (536 s and 538 s) with no stop. Max lateral error 12.8 to 12.9 m. Excursions over 8 m: 3 in each, brief, reaching 8 to 13 m.
- **Designed (arm B):** B2 timed out at 621 s, with no stop in the zone. B4 stopped at 473 s after the game was left on its exit menu. Max lateral error 30 to 43 m. Excursions over 8 m: 10 and 7, with impacts in B2.
- **Prediction check:** the designed arm has many more and far larger excursions, as predicted. The pursuit arm did not have zero excursions over 8 m: each had three brief ones. So the prediction holds for the size of the excursions but not for the count.
- **First excursion:** all four sessions have a deviation over 8 m at 32.3 to 33.0 s. In pursuit it is brief (the car recovers within about 13 m); in the designed arm the same moment is where its excursions start and then grow. So the early event is common to both followers and is a layout or start effect, and the designed follower's failure is what turns it into a run off the road.
- **Reading:** this supports the designed follower as the source of the large off-road excursions on this layout, in this batch, in both sessions. It does not show why, and the designed follower's 640 m stall is one of these excursions.

**The 32 s event, both followers (same batch, x −790 to −910, z 260 to 150):**
- Pursuit (A1, `signals_20261128_175731`): front grip falls from 0.94 to 0.44 at 31 s under steady steering (−0.40), the heading error reaches −14°, and at 32.5 s the steering reaches full lock (−1.0) with the lateral error at −9.3 m. Pursuit then recovers and stays within about 13 m.
- Designed (B2, `signals_20261128_180752`): front grip falls from 0.98 to 0.35 at 31.5 to 32 s under the same steering (−0.52 to −0.54), the heading error reaches −17°, and it also reaches full lock at 33 s with the front grip at 0.00. It does not recover; the lateral error grows to −14 m.
- **Correction to the earlier reading:** the early event is not the designed follower's alone. Both followers get the same front-grip collapse into the same bend at about 45 to 50 m/s. The difference is recovery. The designed follower's sustained full lock, with the front grip at zero, is what turns it into a run off the road.
- **Planner at the same spot:** the target is 145 m/s at 31.5 s (pursuit) and 73 m/s at 32 s (designed), again well above the speed the bend allows. So the bend entry is again reached at speed with the planner's target above the car's speed, the same planner pattern as the 26 November stall.
- **The bend (raw Imola racing line, `4Imol.AIW`):** the car at x −825 to −863 (z 210 to 241) is 10 to 30 m from a bend of about 78 to 87 m radius (curvature 0.011 to 0.013 1/m). The limit there is 27 to 28 m/s at grip 9 and 35 to 37 m/s at grip 16. The car is at 45 to 49 m/s: about 30 m/s² of lateral demand at a 78 m radius, more than the tyres can give. So the entry speed is well beyond the bend, in both arms.
- **Why the planner did not brake for it:** the planner's brake window at 45 m/s (25 m plus v² over 2 × 11 m/s²) is about 117 m, which should have shown the bend long before the car reached it. Its target at the time was 65 to 145 m/s. So either the bend is not on the planner's line at this spot (the planner's racing line differs from the raw AIW line here, which I have not checked), or the planner's curvature for this bend is smoothed out. The raw map says the bend is there; the planner's line says otherwise. This is the next check, and the one most likely to be the real cause.
- **Checked (same day):** the planner's own line (smoothed as the driver does) keeps the bend, with curvature 0.011 to 0.012 1/m against 0.013 to 0.015 on the raw map. Its speed limit there, from `track.speed_limit_live` with the preset's settings (live lateral grip 16 m/s², downforce 1.8 × 10⁻⁴, braking 11 m/s², span 20), is 46 to 55 m/s at the car's entry positions, for any window from 60 to 117 m. So the planner sees the bend. It does not avoid it because its assumed lateral grip at that speed is about 16 × (1 + 1.8 × 10⁻⁴ × v²), roughly 22 m/s² at 46 m/s. The measured peak friction per tyre (about 1.5, see above) gives a usable lateral acceleration near 15 to 17 m/s² at these loads. The planner's limit is therefore about 35 to 45 % too high for this bend. This is the grip mismatch from 28 November, now located at a specific bend and entry speed.
- **The 145 m/s target is post-apex, not an entry error (resolved):** the bend's apex is at waypoint 131 (x −863, z 210). At 31.5 s the car is at waypoint 136 (x −877, z 192), already past the apex, and the planner's limit there is the 150 m/s cap, because the road ahead is straight. So the cap is correct for the exit, and the sequence is: the car enters the bend (waypoints 121 to 131) at 45 to 49 m/s, above the 46 to 55 m/s the planner allows and well above the 27 to 37 m/s the tyres can hold; the front grip collapses near the apex; then on the exit the planner releases the throttle to the cap while the car is still sideways. The throttle returns on a car that is rotated, which is the pattern found in the 28 November one-lap analysis.
- **Not established:** why the front grip falls at 31 s in both arms. The candidates are the bend's curvature and the entry speed (both followers entered at about 45 m/s). The recovery difference is measured; the trigger is not.

## Game test: half the downforce term in the planner (pre-registered, 2026-11-28)

- **Question:** does halving the planner's downforce term (`--live-k`, default 1.8 × 10⁻⁴, the term that raises the assumed lateral grip with speed) reduce the early over-speed entries and the off-road excursions with the designed follower?
- **Arms:** A, designed with the Imola settings (`--follower designed --st-head-ahead 8 --dyn`), the control (live-k at its default). B, the same with `--live-k 0.9e-4`.
- **Design:** two pairs, alternating arm order, three laps, runner defaults.
- **Measured:** the excursion table (`scripts/gtr2-excursions.py`: excursions over 8 m, max lateral error, first off-road time), stops, lap completion, and the entry speed at the bend near x −825 to −863 (the 32 s bend).
- **Prediction (could fail):** arm B has fewer excursions over 8 m and a lower maximum lateral error than arm A, and a lower entry speed into the bend at 32 s.
- **Success:** arm B has fewer excursions and a lower maximum lateral error in both pairs, with no new stop.
- **Stop early:** arm B stops in its first pair with a larger excursion than arm A, which rejects the change.
- **Not inferred:** the downforce term also sets the planner's speed on fast sections, so a lower value may cost lap time; a pass shows the bend entry improves, not that the lap is faster.

### Pre-registered: pursuit versus designed, same batch (2026-11-28)

- **Question:** do the designed follower's early excursions (the first off-road event at about 32 to 43 s) appear in pursuit sessions run in the same batch?
- **Arms:** A, pursuit (the committed preset, no extra flags). B, designed with the Imola settings (`--follower designed --st-head-ahead 8 --dyn`).
- **Design:** two pairs, alternating arm order, three laps, runner defaults.
- **Measured:** the excursion table from `scripts/gtr2-excursions.py` (excursions over 8 m, first off-road time), stops, and lap completion.
- **Prediction (could fail):** if the excursion is caused by the designed follower, arm A has no excursions over 8 m and arm B has several. If both arms excursion-prone, the cause is the layout or conditions, not the follower.
- **Not inferred:** a difference shows the follower matters for excursions in this batch; it does not show why.

### Off-road excursions in the stall batches (2026-11-28, `scripts/gtr2-excursions.py`)

Every stall batch was reviewed for excursions off the racing line (lateral error over 8 m, the clean-lap filter), not only for stops. The batches are listed with the excursion count per session:

| Batch | Session | Stop | Excursions over 8 m | Max lateral error (m) | First excursion (t, lateral m) |
|---|---|---|---|---|---|
| Yaw-rate Imola | A1 | yes | 2 | 34 | 36.3 s, 8.4 |
| Yaw-rate Imola | B2 | yes | 8 | 46 | 53.1 s, 8.4 |
| Yaw-rate Imola | A3 | yes | 5 | 50 | 32.7 s, 8.2 |
| Yaw-rate Imola | B4 | yes | 1 | 18 | 45.1 s, 8.1 |
| Throttle hold | A1 | yes | 7 | 52 | 32.7 s, 8.5 |
| Throttle hold | B2 | yes | 2 | 49 | 42.7 s, 9.2 |
| Throttle hold | A3 | yes | 4 | 51 | 43.2 s, 8.3 |
| Throttle hold | B4 | yes | 6 | 49 | 42.7 s, 8.3 |
| Feedforward plan (14:xx) | A1, B2, A3, B4 | no | 4, 1, 1, 2 | 12 to 14 | 32.3 s |

The first excursion in the stalled sessions is not at the 640 m zone. In session `signals_20261128_171751` the car leaves the line at 32.9 s at x −886, z 186, at 43 m/s, with no braking: the front grip falls from 0.96 to 0.33 under steady steering (−0.32 to −0.57), the heading error grows to −18°, the steering reaches full lock, and the car runs off. In session `signals_20261128_165855` the first excursion is at 43 s, at x −1,000, z −295, after a hard brake: the heading error grows to +33° while the front grip falls to 0.22 and the steering reaches full lock.

Reading:
- The first excursion has the same signature as the 640 m stall: front grip falls, the steering is held and the heading error grows, then full lock. It happens earlier in the lap and at a different place, so the 640 m stall is one instance of a failure that starts elsewhere.
- In session 171751 the trigger is not braking, so the braking-lag hypothesis does not cover it. Steady steering at 40 m/s with the front grip falling is the common factor.
- **The feedforward-plan batch (14:xx) used the default follower, pursuit, in both arms** (its arms were `""`, the committed preset). That batch stayed within about 14 m. Every excursion-prone batch above (yaw-rate, throttle hold, braking plan) used the designed follower in both arms. So the difference is the follower, not drift in the game or the code. This agrees with the earlier record that the designed follower stalls where pursuit does not. The feedforward batch is therefore not a counter-example to the designed follower's excursions. Not tested: whether the pursuit runs in the stall batches would have been excursion-free in the same conditions. A direct check needs a pursuit arm in the same batch.

**Policy from now on:** every stall batch reports excursions with this table, and a result is not counted as a pass unless the car stayed on the road through the zone.

## Corner feasibility of the logged targets (2026-11-28, offline, scratch script removed)

Each logged sample within 15 m of the Imola racing line (matched by nearest waypoint) and above 15 m/s was joined to the local curvature from the waypoint headings (±3 waypoints). Only corners with curvature above 0.02 1/m (radius under 50 m) were counted. The limit at grip g is sqrt(g / curvature). The question: is the logged `target_v` above the limit at that point?

| Log | Corner samples | Grip 9: above limit (median excess) | Grip 11 | Grip 16 |
|---|---|---|---|---|
| 2026-11-26 `201250` (stall) | 299 | 256 (6.6 m/s) | 242 (4.8 m/s) | 173 (1.1 m/s) |
| 2026-11-28 `113908` | 1072 | 959 (5.2 m/s) | 878 (3.5 m/s) | 523 (−0.1 m/s) |

Reading, with the limits stated:
- At grip 9 the planner's target at the car's own position is above the curvature limit in 86 to 89 % of tight-corner samples. At grip 16 about half are above it. So the planner's own lateral limit, not only the simulator's, is high enough to make most corner targets infeasible at the grip the car shows near the stall.
- **Checked in code (`scripts/gtr2-drive-lap.py`, lines 1331 to 1346):** the corner target is `track.speed_limit_live(...)` over a braking window ahead of the car, so it is already a minimum over the upcoming corners, using the live lateral estimate `live["a_lat"]` (preset `--live-lat 16`) and the curvature span `--curv-span 20`. It is then multiplied by `meta["push"]` in session-laps mode. So the comparison above is not against the planner's own limit: the planner uses the live estimate (16 in the preset) and a push factor, not 9 or 11. The grip-16 row (about half above, median near zero) is the comparable one.
- Consequence: the planner's targets are above the 9 m/s² limit because the planner assumes about 16 m/s² and a push factor. That is a grip assumption, consistent with the mismatch hypothesis, but the grip actually available in the game is still unmeasured.
- The looser threshold (radius under 200 m) gave larger excesses, but it counts gentle bends where the limit is not the binding constraint. It is not used here.
- The game's coordinates are assumed to match the waypoint frame; that was not checked sample by sample.

## Planned versus achieved speed in the logs (2026-11-28, offline, four logs)

Column meanings, checked in `scripts/gtr2-drive-lap.py`: `plan_speed` is the planner's target before the guards (`sig["tv"]`, line 1353); `target_v` is the target after the guards and the plan table (`sig["tvg"]`, line 1371). The throttle and brake use `target_v` (lines 1374 to 1375), so `target_v` is the real demand. `plan_speed` is not.

| Log | Samples above 15 m/s | `target_v` / speed median | `target_v` more than 1.5× speed | `target_v` at 149 m/s or more |
|---|---|---|---|---|
| 2026-11-26 `201250` (stall) | 2975 | 2.02 | 58 % | 665 |
| 2026-11-28 `104759` | 6597 | 1.72 | 54 % | 1435 |
| 2026-11-28 `105425` | 1987 | 1.96 | 57 % | 290 |
| 2026-11-28 `113908` | 9411 | 1.67 | 53 % | 1691 |

In the stall log, 508 to 514 s: `target_v` runs 47 to 150 m/s while the car does 23 to 54 m/s, and the throttle is at 0.94 on average. The mean lateral estimate (speed × yaw rate) is small there, so this window is not a bend.

Reading, with the limits stated:
- Over half the samples carry a target about twice the speed. Much of this is probably the planner asking for acceleration on straights and exits, which is not infeasible. The earlier infeasibility finding (planned speed through 285 to 297 at 9 to 13 m/s²) comes from the offline planner profile, not from these logged targets, so it has not yet been shown in the game.
- Whether the target is infeasible **in corners** needs the curvature at each logged sample. The logs do not carry it, so the check is not done. The next step is to join each sample to its waypoint curvature (by `x`, `z` or lap distance) and compare `target_v` with the speed the curvature allows, in corners only.
- Nothing here shows the stall cause. It establishes the column semantics, which the earlier analysis got wrong (it used `plan_speed`).

## Attempt to measure the game's lateral ceiling from the logs (scratch, 2026-11-28): the 99th percentile of |speed × yaw rate| above 15 m/s over 479 signal logs has a median of 19.8 m/s² and a maximum of 50.3 m/s². That is above both planner settings and is not usable as a grip ceiling: the yaw-rate spikes known from `docs/telemetry-anomalies.md` dominate the tail. Removing yaw-rate jumps above 5° per sample leaves a median of 17.2 m/s² (maximum 41.1). So the spikes are not the whole story: |speed × yaw rate| is not the lateral acceleration when the car is sliding, because the true value is v × (yaw rate + sideslip rate), and the logs do not carry sideslip rate. The metric is not usable as a grip ceiling as it stands. Not established; the grip hypothesis above remains untested. Simulator only; nothing run in game.

## Result: pair 1 (2026-11-28, `paired_fgrip_steer.jsonl`)

- **Arm A (control), session A1 (`signals_20261128_104759.csv`):** the session ran out of its 1,292 s budget (lap not completed, timeout). Five bend laps, no spin, no stop. The record labels the outcome "stall", but the run message says timeout; the car did not stop.
- **Arm B (`--fgrip-steer 0.9`), session B2 (`signals_20261128_105425.csv`):** the car stopped moving at x = 656, z = 442 after 384 s, one bend lap, peak yaw 67.6°/s. This is the same stall zone as before (the stall point is x 663 to 667).
- **Arm A passed the stall zone:** its log has 43 samples within 30 m of the stall point (x 665, z 442), and it ran laps 1 to 6 at speed (39.5 m/s on the last sample). So the control got through 640 m in this session, which is in line with the earlier 2-of-4 pass record for the heading preview, not a fix.
- **Pre-registered stop rule:** arm B stalled in the first pair, so the cap is rejected. One pair (n = 1 per arm) is not enough to say the heading preview alone works; the earlier record (2 of 4 passed) still stands.
- **Reading:** scaling the steering by front grip did not remove the stall. The front-grip signal is still a precursor, but a command limit based on it does not prevent the lock.

## Repeat of the designed stall with signal logs (2026-11-28, paired runner, two sessions, six laps, `paired_designed_repeat.jsonl`)

Two sessions with the same designed settings (`--follower designed --st-head-ahead 8 --dyn`) both stalled in the zone: A1 at x 668, z 439 after 744 s (`signals_20261128_205927`), and B2 at x 634, z 434 after 620 s (`signals_20261128_210947`). Both logs are complete through the stall.

Sequence (same in both, first session shown at 0.3 s resolution where it matters):

1. **Low-speed wobble before the stall zone (both runs).** At x about −11 to 7, z −10 to 3, at 15 to 20 m/s, the steering alternates (+0.5 then −0.3 in about 1.4 s) and yaw swings to ±35 to 40°/s, with front grip down to 0.68 to 0.75. The car recovers in about 2 s. Not fatal on its own, but it happens in both runs at the same place.
2. **Late braking into the bend at x 480 to 620.** The car is on the straight at 62 to 68 m/s. The planner's target stays at its 150 m/s cap until about 672 s (A1) or 519 s (B2). It falls to 98, then 69, then 45, and then 8 m/s only about 150 m before the corner. The brake first exceeds 0.5 only at x 562 (A1) or x 571 (B2). This is a deceleration of about 14.5 m/s² (67 m/s down to 8 m/s over about 153 m), against 11 m/s² in the planner.
3. **Front grip collapses on entry.** Front grip falls from 0.92 to 0.17 (A1) and from 0.85 to 0.21 (B2) at 45 m/s, while the steering is still at about −0.3 and the heading error is −14 to −45°.
4. **Full lock and stall.** Steering reaches −1.00 within 0.1 s of the grip collapse, the heading error grows past −85°, and the car stops in the gravel at x 633 to 668.

The planner arithmetic at the braking point: `25 + v^2 / (2 × 11)` gives a window of about 223 m at 66 m/s, and the bend lies about 245 m ahead at x 412, z 249 (the point where the target first drops). So the window is about 25 m short for this bend. The `--brake-plan-share 0.7` test (above) was run on the 32 s excursion and does not test this window.

Confidence: established from the two logs (the sequence, the target values, the grip values). Not yet established: that a longer braking window, or a planner deceleration of about 14.5 m/s², is what keeps the car out of the grip collapse, and that the low-speed wobble in step 1 has no part in it.

### Pre-registered next test: zone braking in the stall zone (2026-11-28)

- **Question:** does braking earlier only in the stall zone (the braking horizon inside lap distance 600 to 680 m) keep the designed follower out of the front-grip collapse at x 620 to 640?
- **Arms:** A, designed with the Imola settings (control). B, the same plus `--brake-plan-zones 600 680 --brake-plan-zone-share 0.6`. Nothing else changes.
- **Design:** two pairs, alternating arm order, six laps per session, runner defaults.
- **Measured:** whether each session passes x 600 to 680, z 395 to 460 without a stop; the planner target at x 480 to 520 and the brake at x 540 to 580; the minimum front grip between x 600 and 660; the time at full lock; lap completion; the excursion count (`gtr2-excursions.py`).
- **Success:** arm B passes the zone in all four sessions, its front grip stays above 0.5 through the bend, and its time at full lock is lower than arm A's.
- **Stop early:** arm B stops in the zone in its first pair, which rejects the zone share.
- **Not inferred:** a pass shows only that earlier braking in this zone avoids this stall; it costs lap time, and it says nothing about the wobble in step 1 or about other bends.
- **Open:** the lap distance of the stall zone must be confirmed from the waypoints before reading the zone numbers; the stall doc's "640 m" is assumed to be lap distance.

### Result: zone braking, 600 to 680 at share 0.6 (`paired_zonebrake_stall.jsonl`, 2026-11-28, rejected)

- **Arm A (control):** A1 timed out at 1010 s (lap not completed, no stop; `signals_20261128_212722`). A3 stopped at x 663, z 444 after 803 s (`signals_20261128_214728`).
- **Arm B (`--brake-plan-zones 600 680 --brake-plan-zone-share 0.6`):** B2 stopped at x 667, z 440 after 402 s (`signals_20261128_213406`). B4 stopped at x 667, z 441 after 355 s (`signals_20261128_215324`).
- **Stop rule:** arm B stopped in the zone in its first pair, so the zone share is rejected. The arm B records are also worse than arm A's: both stopped before the lap finished, and both earlier.
- **Reading:** braking earlier inside the zone does not keep the front tyres in grip. Every session, both arms, ends at the same point (x 663 to 668, z 439 to 444). The brake is not the limiting factor on this stall; the entry speed and the grip collapse are. This also weakens the earlier "braking window" explanation (step 2 above): earlier braking alone does not prevent the stall.
- **Not established:** whether the low-speed wobble before the zone (step 1) is the trigger. That is the next thing to test, not the braking.

## Pre-registered: yaw-rate damping of the designed law against the low-speed wobble (2026-11-28)

- **Question:** does damping the designed law's yaw rate (`--st-yaw-damp 90`, the pursuit's damping value) remove the low-speed wobble at x −11 to 7, z −10 to 3, and so keep the car out of the stall at x 620 to 668?
- **Why this lever:** `--st-yaw-damp` is the designed law's own yaw-rate term (degrees per second per unit of steering, 0 = off). It has been tested offline only. The full yaw-rate follower (`--follower yawrate`, a different law) was rejected in the game, but that test did not change the designed law's own damping term.
- **Arms:** A, designed with the Imola settings (control, same as the zone test). B, the same plus `--st-yaw-damp 90`. Nothing else changes.
- **Design:** two pairs, alternating arm order, six laps per session, runner defaults.
- **Measured:** the bend-entry wobble (peak |yaw rate| and steering reversals at x −11 to 7, z −10 to 3); whether each session passes x 600 to 680, z 395 to 460 without a stop; the minimum front grip between x 600 and 660; time at full lock; lap completion.
- **Success:** arm B passes the zone in all four sessions and its wobble peak is lower than arm A's in every session.
- **Stop early:** arm B stops in the zone in its first pair, which rejects the damping.
- **Not inferred:** a pass shows only that damping the wobble avoids this stall on this layout. It says nothing about lap time, and the wobble may be a symptom and not the trigger.

### Result: yaw-rate damping of the designed law (`paired_yawdamp_stall.jsonl`, 2026-11-28, inconclusive, not adopted)

- **Arm A (control, no damping):** A1 stopped in the zone on lap 1 at x 673, z 435 (`signals_20261128_220033`, front grip 0.00 in the zone). A3 stopped in the zone on lap 3 at x 642, z 436 (`signals_20261128_222229`, front grip 0.00 in the zone). Both arm A sessions stalled in the zone.
- **Arm B (`--st-yaw-damp 90`):** B2 passed the zone on lap 1 (front grip down to 0.23 there), then stopped on lap 2 far from the zone at x −949, z 17 (`signals_20261128_220626`). B4 reached lap 6 and timed out at 980 s (`signals_20261128_223920`), with front grip reaching 0.00 in the zone on some laps but no stop there.
- **Stop rule:** not triggered. Arm B's first pair stopped at x −949, not in the zone.
- **Success criteria as written do not hold:** the pre-registration said arm B passes the zone in "all four sessions". The design was two pairs, so arm B had two sessions, not four. Taken on its own terms, arm B had no zone stall (0 of 2) against two zone stalls for arm A. But the wobble criterion failed: bend peak yaw was 56 and 176 °/s in arm B against 54 and 113 in arm A, so damping did not lower the wobble in every session.
- **Reading:** a weak sign that damping helps the 640 m point, on n = 2 per arm. Not adopted. It produced a new failure (B2 leaving the road at x −949) that the arm A sessions did not show, so it is not a clean fix.
- **Next:** the offline grip-usage check in `docs/racecraft-controller-plan.md` (Step A), which does not need the game, before any further game test on this lever.

## Regression: the designed follower got less reliable with the 28 Nov driver changes (2026-11-29, `paired_regression.jsonl` and the sessions since the gear fixes)

**Measured (sessions per model, Imola, three laps, Maserati):**

| model (driver) | sessions | ended in the 640 m zone | ended early near x −1000 (84 to 100 s) | finished with no stall |
|---|---|---|---|---|
| `designed-frozen` (frozen driver, 4f564e4) | 3 | 1 | 0 | 2 (126 to 130 s timed laps; one session ended by a kerb impact) |
| `designed` (live driver, lift on) | 3 | 2 | 1 | 0 |
| `designed-nolift` (live driver, lift off) | 3 | 3 | 0 | 0 |

Across all sessions since the corner-lift commit (the live driver, 12 sessions of `designed` and `designed-nolift`, plus the trail-circle batch): 0 finished a session without a stall except one 620 s timeout; 5 of 9 sessions with the lift on ended near x −1000 within 100 s, against 0 of 6 without the lift. Before the gear fixes (28 Nov 17:00 to 23:00, the live driver of that time): 2 of 30 designed sessions ended near x −1000.

**Reading (n is small; these are not significance tests):**
- The designed follower on the frozen driver finished two of three three-lap sessions. On the live driver it finished none of nine, with the lift or without it. The follower is the same; the driver around it changed. So the 28 Nov driver changes made the designed follower worse, most likely the gear changes, because those were the largest edits to behaviour (one chooser, a 1.5 s hold, wider hysteresis, the fallback removed, a corner downshift under braking, first gear held off the road, the limiter upshift).
- The corner lift is not the cause of the lost reliability (`designed-nolift` is no better), but the five early stalls near x −1000 all had it on, so it stays suspect for that second failure.
- **Logs:** two early-stall sessions show the front tyres losing grip at 53 to 61 m/s ahead of the bend at x −1000, z −170 (coasting or on a light brake); in one of them a downshift under heavy braking (brake 1.00, steering 0.55) followed 1.6 s later and the car spun. The downshift was not the first loss of grip.
- **A stuck-car failure shows in every early stall:** the car ends in reverse gear with the engine at about 0 rpm and the throttle at 1.0 for 20 s or more (the engine has stalled and nothing restarts it). That is a separate defect from why the car lost grip.

**Method note:** the paired runner did not find the frozen driver's signal logs (it writes them under its own folder), so the three `designed-frozen` records are marked as infrastructure failures in `paired_regression.jsonl`. They are analysed here from the logs directly. `gtr2-pursuit-ref.py link-runs` now points the frozen folder's `runs` at the live one, so later frozen sessions are recorded normally.

**Next (bisect):** the driver commits between the frozen reference and now, each run as the designed follower: `7f81a0f` (command-line override only), `a6c5b31` (the gear chooser and the fallback removal), `832f7f0` (plus the off-road hold and the corner downshift) and `0a768c2` (plus the pit-exit and review fixes). The first commit at which the designed follower stops finishing sessions is where the regression enters. Models `designed-7f81a0f` and the three that follow, each on its own worktree.

## Bisection result (29 Nov, `paired_bisect.jsonl`, all with `--no-memory`)

Six models, two rounds, three laps each: designed on the frozen driver, on the live driver, and on the driver at `7f81a0f`, `a6c5b31`, `832f7f0` and `0a768c2`.
**All 12 sessions failed, 11 of them in the 640 m zone** (x 621 to 671, z 436 to 455); the twelfth (`7f81a0f`, second round) timed out. Seconds before the failure: 157 to 874.

| Model | Session 1 | Session 2 |
|---|---|---|
| designed-frozen-nomem | 640 zone, 283 s | 640 zone, 279 s |
| designed-nomem (live) | 640 zone, 296 s | 640 zone, 445 s |
| designed-7f81a0f | 640 zone, 562 s | timeout, 620 s |
| designed-a6c5b31 | 640 zone, 566 s | 640 zone, 290 s |
| designed-832f7f0 | 640 zone, 857 s | 640 zone, 174 s |
| designed-0a768c2 | 640 zone, 874 s | 640 zone, 157 s |

**Conclusion.** No driver commit introduced the failure: the frozen driver fails the same way once the learned maps are ignored. The earlier "2 of 3 finished
on the frozen driver" was probably carried by the learned state of this machine, not by the frozen code. The designed follower has no reliable lap on Imola
without learned maps, and the 640 m turn-in is the cause. The regression question is closed; the work is the 640 m stall itself (approach speed, front-grip
limit at turn-in) and the stalled-engine state that follows it.

## Engine restart in live mode (29 Nov, `paired_restart.jsonl`)

`--restart-engine` is now part of the live systems. In one of four sessions the restart ran (starter at t=399 s, rpm 173; ignition then starter at 403 s; starter at 407 s)
after the car had been reversed out of a spin at x -512, z -404 on lap 2 (22 m off the line, heading error 125 degrees); the session ended at 407 s, so whether the engine
came back is **not verified**. Results of the four sessions (designed and frozen, no learned maps): none finished; two stopped in the 640 m zone, one timed out, one
completed lap 1 (2:15.1) and stopped on lap 2 at x -512, z -404, a third failure spot besides 640 m and x -1000.

## Trail-braking limiter off, clean re-run (29 Nov, `paired_notrail2.jsonl`, `--no-memory`, 4 rounds of 3 laps)

| Model | Sessions | Finished | Failure spots |
|---|---|---|---|
| designed-nomem (limiter on) | 4 | **1** (569 s) | 640 zone three times (x 644-667, z 440-451; 283 to 447 s) |
| designed-notrail-nomem (limiter off) | 4 | 0 | x -985 z -288 at 85 s and 253 s; x -507 z 3 at 388 s; x -523 z -9 at 274 s |

Result: switching the limiter off does not help the 640 m bend (it never got that far in three of four sessions; the car stopped earlier, at the x -1000 spot and
around x -510, z 0) and it is clearly worse overall. The limiter stays on; the "approach brake is cut by the trail circle" hypothesis is rejected as a fix.
The first designed session without learned maps that finished three laps (`designed-nomem_4`) shows it is possible: the 640 m failure is a probability per lap, not a certainty.
Next: compare the approach speed at the 640 m turn-in in the finished session against the three failures (signal logs) to see what separates them.

## Trail limiter floor 0.8 (29 Nov, `paired_floor.jsonl`, `--no-memory`, 4 rounds of 3 laps)

Signals of the 640 m approach (`signals_*`, all sessions): the car is 7 to 9 m/s above the planned speed from x 540 to 620 (for example 40.6 against 33.7 m/s at x 586) while the pedal sits at 0.6 to 0.8; front grip collapses at about x 616, z 376 in finished and failed passes alike, with the speed at x 620 no lower in the finished passes (28 to 31 m/s) than in the failed ones (27 to 29 m/s). Hypothesis: the limiter holds the pedal back.

| Model | Sessions | Finished | Failure spots |
|---|---|---|---|
| designed-nomem | 4 | **2** (540, 550 s) | 640 zone twice (x 620-645, z 454-455) |
| designed-floor-nomem (`--trail-floor 0.8`) | 4 | 0 | x -977..-987, z -280..-292 at 84 to 220 s three times; one timeout |

Rejected: braking harder on the approach does not remove the 640 m failure, it moves it to the x -985 bend (the same place the limiter-off model failed). Both "more brake" variants fail there early; the limiter protects that bend.
Across the three no-memory batches the live designed follower finished 3 of 8 sessions (all laps clean enough to count); the 640 m bend is a coin flip per session, not a certainty.
The overspeed is real but not the discriminator; the next look is the turn-in itself (steering command and heading error in the 1.5 s before front grip collapses) in finished against failed passes, and the x -985 bend under hard braking.

## Second pass fails, first pass passes (29 Nov, `paired_hold.jsonl`, `paired_lap2.jsonl`, `--no-memory`)

Throttle hold 15 degrees (`designed-hold-nomem`): 1 of 4 finished, as many as `designed-nomem` (1 of 4); no effect. The 640 m failures happen on the second pass through the bend (about 245 s into the log), not the first.
In one session the first pass reached x 598 at 37 m/s against a plan of 30 (7 above) with the pedal at 0.64; the second arrived at 44.7 m/s against 32 (13 above), the pedal began 25 m later and was cut to 0 at x 584 to 598 (trail limiter, heading error 16 degrees).
Ablation of the lap-to-lap adaptations (2 rounds of 3 laps): designed-nomem 1 of 2 finished; `--live-off brake_adapt` 0 of 2, `--live-off brake_margin` 0 of 2, `--live-off grip_map` 0 of 2. None of the three is the cause; switching them off made the sessions end earlier (x -769 at 77 s; x 622 at 159 s, a first pass).
Next suspect: the session push factor (`--meta-*`), which rises by 0.02 to 0.04 after each clean lap and scales the planned corner speeds, and the iterative line learning (`--ilc 0.5`). Models `designed-nopush-nomem` (`--meta-max 1.0`) and `designed-noilc-nomem` (`--ilc 0`).

## Push factor and line learning (29 Nov, `paired_push.jsonl`, `--no-memory`, 3 rounds of 3 laps)

designed-nomem 2 of 3 finished; `--meta-max 1.0` (push fixed) 2 of 3; `--ilc 0` 2 of 3. No separation at this sample size. All no-memory results so far for `designed-nomem`: **7 of 21 sessions finished (33 percent)**; the variants that brake harder or switch learning off scored 0 of 4, 0 of 4, 0 of 6 (floor, notrail, the three adaptations), and the frozen driver 0 of 4.
The two new variants sit at 2 of 3 each, which is inside the noise of a 33 percent baseline; the next run combines them (`designed-calm-nomem`: push fixed and no line learning), the configuration a reliability gate wants anyway because nothing changes from lap to lap.

## Calm configuration (29 Nov, `paired_calm.jsonl`, `--no-memory`, 5 rounds of 3 laps)

designed-nomem 3 of 5 finished; **designed-calm-nomem (push fixed, no line learning) 0 of 5**, three of them in the 640 m zone at 291 to 577 s and one at x -525, z -409. So nothing that changes from lap to lap is the cause, and removing it does not help.
`designed-nomem` overall without learned maps: 10 of 26 finished (38 percent). The failure is a per-pass probability at the 640 m bend of roughly one in three to one in two, with arrival overspeed (7 to 13 m/s over the plan at x 598) the one measured difference.
Next: the planner's braking assumption (`--decel`, 12 m/s^2 in live mode) against the 9.6 m/s^2 the approach achieves: models `designed-decel9-nomem`, `designed-decel10-nomem`.

## Correction: the reliability number is off-tracks, not finished sessions (29 Nov)

Definition (user, restated): an off-track is all four tyres wholly beyond the same boundary line (geometry only); a clean lap has no off-track and no impact (`clean_ = d_imp == 0 and d_lim == 0` in the driver).
Every "finished" figure above counted sessions that did not stall. Counted by off-tracks (`scripts/gtr2-offtrack-map.py`, track-limit events from the signal log headers), **none of the 31 designed-nomem sessions was clean: 216 off-tracks, 7.0 per session, 1260 s off the road**, including the sessions that finished (4 to 12 off-tracks each).
Where (100 m cells of x, z, designed-nomem): (-900, 200) 79 events; (-1000, -300) 61; (600, 400) the 640 m bend 35 events (659 s off, the stalls); (-500, -400) 18; (-500, 0) 16.
So the 640 m stall is the costliest single place in seconds, but the corners at x -900 and x -1000 produce most events. The decel result (4 of 4 finished) must be re-read as off-tracks before it counts. Every batch is judged by off-tracks per lap from now on.

### The x -883, z 188 fast corner repeats on every lap (29 Nov)

In a 3-lap session the same off-track happens at x -883, z 188 on the out lap and every timed lap: 44 to 45 m/s, plan 46.5 / 47.4 / 46.1 m/s on laps 1 to 3, front grip 0.45 to 0.65 at x -850, steering to full lock, 2.3 to 2.8 s beyond the line each time. The plan does not come down after the first off-track because `--gm-limit` (the grip map's response to a track-limit event) has defaulted to 0 since 20 Nov, a lap-time decision made under the pursuit follower (docs/analog-driving.md, "Live push with the grip-map response to track limits switched off"). The corner-lift rule fires (duty 0.5 at t 155.4) but too late: the front grip is already at 0.45.
Test (diagnostic): `designed-learn-nomem` (`--gm-limit 0.16 --gm-down 0.06`) against `designed-nomem`, judged by off-tracks per session (`gtr2-offtrack-map.py`). If it removes the repeats, the shipped fix is a live one that uses the slide cue before the event (front-grip usage), not a constant.

## --brake-achieved result (29 Nov), judged by off-tracks

Five pairs of three laps (`paired_achieved.jsonl`). designed-nomem (with `--brake-achieved`): 24 off-tracks in 5 sessions (4.8 per session), 0 clean sessions, 5 finished. designed-noachieved-nomem: 29 off-tracks (5.8 per session), 0 clean, 2 finished. Learning the delivered braking helps session completion but does not remove off-tracks: they are not mainly a braking-plan problem. Next: designed-learn-nomem against designed-nomem (the repeated x -883 corner).

### Lead time before an off-track at x -900, z 200 (offline, all signal logs, 29 Nov)

Median state before the start of an off-track there: front grip 0.91 at 3 s, 0.98 at 2 s, 0.50 at 1 s, 0.48 at 0.5 s; |sideslip| 2.6, 0.9, 4.8, 4.8 (units of the log). Front grip collapses inside the last second, so a reaction to the collapse itself comes too late; a live fix has to act on the rate of change of front-grip usage or on the speed against the grip the car is using on the way in. (The over-plan column mixes units and is not used. The event list includes every logged model, so the count is not independent.) Source: ad hoc script, not kept.

### Design of the next live fix (not built; driver frozen during the learn batch)

The corner lift (`gtr2-drive-lap.py`, near the `--corner-lift` block) triggers on the lowest wheel grip falling below 0.6, which the logs show happens inside the last second, after steering is already at full lock. The cue to use instead is the fall of front grip itself: a smoothed rate of grip loss per second (and the yaw rate the steering is demanding against the lateral acceleration the front tyres are delivering), so the throttle comes off and the line opens while grip is still above 0.8. This uses only the car's own measured state, with no location or constant speed. Test: a model with the rate trigger against designed-nomem, judged by off-tracks per session at x -900 z 200 first.

## designed-learn-nomem result (29 Nov, judged by off-tracks)

Nine valid sessions (one pair lost to an infrastructure error I caused by running a second paired runner). designed-learn-nomem: 11 off-tracks in 5 sessions (2.2 per session), 0 clean sessions, 5 finished. designed-nomem: 14 in 4 sessions (3.5 per session), 0 clean, 4 finished. Learning from off-tracks and slides lowers the count on small samples but does not clear any session. The learn arm also had 5 impacts (designed-nomem none), all at x -4 to -1, z -1 to 0, speed 17 to 20 m/s, three of them at the end of lap 3 (about 467 s) and two in laps 1 and 2: the start/finish and pit-lane area, not a racing corner. Unexplained; to be checked in the signal log before reading learning as the cause. Remaining off-track cells in the learn arm: (-900, 200) 5, (-500, -400) 4, (-500, 0) 2.

Start/finish impacts (read-only look, signals 122049, lap 3): from 463 s the car brakes from 43 m/s to 15 m/s over 5 s with the pedal and throttle switching every half second, passes x -1, z -2 at 16 m/s (the impact) and then accelerates again at 468 s. The slow-down is not a corner: it is the same place in every learn session. Whether it is the pit-lane entry rule of the driver or the line-crossing logic is open; check before reading the impacts as an effect of grip learning (designed-nomem had none in four sessions).

## Off-track depth (user, 29 Nov): farther beyond the line is worse

Judging runs by count alone hides how far the car leaves. The driver now records, for every track-limit event, the farthest tyre footprint beyond the white line in metres (`depth`, from `limits.wheels_beyond`, `gap_min` negative beyond the line), appended to the signal log header as `depths [...]`; `gtr2-offtrack-map.py` shows seconds per event, mean and maximum depth next to the count. Sessions logged before this change have no depth (shown as "-"); seconds per event (2.3 to 2.4 s in the learn batch) is the proxy for them. Compare models by count, then by mean depth. The depth is the farthest tyre, not the innermost one, so it is an upper bound on how far all four are out.

## --corner-lift-rate 1.0 result (29 Nov, five pairs of three laps, `paired_rate3.jsonl`, depth logged)

designed-nomem: 24 off-tracks in 5 sessions (4.8 per session), 0 clean, 1 impact, mean depth beyond the line 6.50 m, maximum 14.72 m. designed-rate-nomem: 24 off-tracks (4.8 per session), 0 clean, 0 impacts, mean depth 5.13 m, maximum 7.31 m. The count does not move; the excursions are shallower (mean 21 percent less, maximum half). One batch of five, so the depth difference is a hint, not a result. The rate trigger acts only in throttle-on corners, so it cannot be expected to remove the braking-entry off-tracks at x -500 and x -1000. Next: the off-road governor (--offroad-slip) on the Monza 4 trap harness, then the learn model with depth logged.

## Combined grip learning and rate lift (29 Nov, paired_lr.jsonl)

`designed-lr-nomem` (`--gm-limit 0.16 --gm-down 0.06 --corner-lift-rate 1.0`) against `designed-nomem`, 5 pairs of 3 laps, all sessions finished:

| model | off-tracks / session | clean sessions | impacts | mean depth | max depth |
|---|---|---|---|---|---|
| designed-lr-nomem | 2.4 (12 in 5) | 0 | 2 | 5.31 m | 8.19 m |
| designed-nomem | 6.0 (30 in 5) | 0 | 3 | 6.55 m | 15.42 m |

The two changes combine: fewer off-tracks (as grip learning alone) and shallower excursions (as the rate lift alone). Still no clean session, so the reliability gate is not met. Next: look at where the remaining 12 events cluster (`gtr2-offtrack-map.py --model designed-lr-nomem --log paired_lr.jsonl`).

## Throttle hold on top of the combined model: zero off-tracks (29 Nov, paired_lrh.jsonl)

`designed-lrh-nomem` (`--gm-limit 0.16 --gm-down 0.06 --corner-lift-rate 1.0 --throttle-hold 15`) against `designed-lr-nomem`, 5 pairs of 3 laps, all finished:

| model | off-tracks / session | clean sessions | impacts | mean / max depth |
|---|---|---|---|---|
| designed-lrh-nomem | 0.0 (0 in 5) | 5 | 6 | - |
| designed-lr-nomem | 2.0 (10 in 5) | 0 | 4 | 5.6 / 6.5 m |

Cause that led here (signals, 5 lr sessions, all lap 1): at x -586 to -540, z -474 to -430 the front grip sits at 0.45 for 1.5 s, the plan speed jumps to 80 to 99 m/s (no corner ahead), the throttle returns to 0.5 while the heading error is -20 deg and the steering is at -1.0, and the lateral error grows to -8 m. The throttle hold (heading error above 15 deg with yaw above 20 deg/s) removes that push. It is the existing live trigger, not a zone.

All 6 impacts are `Kerbs21` at x -4, z -1 (the start/finish chicane kerb, 61 to 85 m/s^2). Under the 19 Nov rule (kerbs are fine; only walls and cars are impacts) all 5 sessions are clean. The same kerb is hit by the pursuit arms (94 of 146 older sessions with an impact at the line), so it is shared and not a designed-follower defect; the car arrives at 20 to 22 m/s with front grip gone and 13 m/s^2 lateral, 3 m wide of the line. `gtr2-offtrack-map.py` still counts kerb impacts as impacts (the signal header carries no object name): read its impact column as kerb plus others.

Next: the reliability gate, five consecutive six-lap sessions with zero off-tracks on this frozen commit.

**Impact classification (user, 29 Nov):** some impacts while on track are geometry seams in the collision mesh (see "Seam bumps" in `docs/analog-driving.md`), not real contact. Judge an impact as a failure only when it is a wall, barrier or car with a lasting speed loss or heading change; a single spike with no speed change afterwards, and kerbs, do not count. The `Kerbs21` hits at the start/finish chicane (x -4, z -1) fall in that class. TODO for the offtrack tool: classify impacts by speed loss in the 1 s after the spike (from the signal log) and report seams and kerbs apart from real hits.

## Gate batch, partial read (29 Nov, paired_gate.jsonl, 7 of 10 sessions, 6 laps)

The zero off-tracks of the 3-lap batch does not hold over six laps. designed-lrh-nomem: 3 off-tracks in 3 sessions (1.0 per session, 0 clean of 3), designed-lr-nomem: 12 in 4 sessions (3.0 per session). The lrh events come on laps 4 to 6 (560 s, 687 s, 783 s), never in laps 1 to 3:
- x -550, z -450 (laps 4 and 5): throttle already 0 under the hold, but the car arrives faster than in lap 1 (39 to 41 m/s at x -600, against 34) with the plan at 45 to 50 m/s, front grip 0.38 for the whole approach and heading error -26 deg; steering saturates and the lateral error reaches -7 m. The hold cannot save a car that enters this fast: the later-lap speed (session push factor) outruns the grip that lap 1 already showed at 0.45.
- x -1000, z -295 (lap 6, 16 s off, depth 23 m, session ended early): braking 52 to 36 m/s with heading error up to +31 deg and steering 1.0.
Next: the corner plan must lower itself from the front grip the car measures on the way in (grip 0.4 for a second means the plan speed is too high), live, not by a zone; the push factor rising per lap is what exposes this. The signal logs and event lists are written when a session ends, so a session in progress cannot be read.

**Impact classifier (done, 29 Nov):** `gtr2-offtrack-map.py` now splits impacts into real hits and seams or kerbs by the speed lost beyond the braking trend (`--hit-loss`, default 4 m/s, over the second after the spike). The Kerbs21 hits at the start/finish chicane all read as seams; only a hit with lasting speed loss counts as an impact. Over the 3-lap lrh batch: 0 real hits, 6 seams; over the first gate batch: 1 real hit (the session that went 23 m off), the rest seams. Judgement of the default threshold: unverified against a known wall hit.

## The ratchet before the first off-track (gate batch 2, 29 Nov)

In the five gate sessions that ended at an off-track, the laps before it were clean and each raised both the session push factor (1.00, 1.02, 1.06, ...) and the mean grip-map factor (1.04 to 1.14; the map may climb to 1.6) while lap times fell from about 125 s to 121 s. The first off-track follows in lap 4 or 5, in two corners where front grip was already about 0.4 on lap 1 (x -550, x -1000). So the ramp is exploring until it fails: a clean lap with the front grip at 0.4 is a lap with no margin, but the ramp counts it as headroom. Live fix to try after the control: raise the push and the map only when the lap's tightest front grip stayed above a margin the car measured (signal-driven), and lower them when it did not. Control: `designed-lrh-calm-gate-nomem` (`--meta-max 1.0 --gm-max 1.0`, a diagnostic, not a fix).

## Gate batches 3 and 4 (29 to 30 Nov): first clean six-lap session, and the braking-distance cause

Gate batch 3 (`paired_gate3.jsonl`), designed-lrh with the push and grip factor capped at 1.0 (`calm`) against `--meta-hold-slide` (`hold`), sessions end at the first counted off-track:
- calm: 1 session, all six laps, one 0.07 s touch at x 47, z 358 (2.4 m deep, 19 to 21 m/s, front grip 0 on the exit); a second brief touch at the same place stayed under the 0.06 s threshold.
- hold: 2 sessions, each ended by a 0.07 s touch of 2.4 to 2.5 m (x 47, z 358 in lap 5; x -540, z -426 in lap 5).
All three are tiny against the earlier 3 to 23 m excursions. Gate batch 4 (`paired_gate4.jsonl`) first session, calm: 922 s, zero off-tracks, 2 kerb impacts only: the first clean six-lap session of the designed follower (one session, not a result).

Cause of the lap-5 failure of the hold arm at x -550: the car enters at 44.5 m/s against about 35 m/s in lap 1. A slide cuts the grip map bins `b-2 .. b` (60 m) by `--gm-down`, but the speed must be shed over the braking distance (44 to 36 m/s at 1.2 g takes about 130 m), so the entry bins keep rising by `--gm-up` (+0.10 per clean pass near the limit) while only the bins at the slide are cut. `--gm-back-live` (new, opt-in) walks back along the car's own bin entry speeds to where it was last no faster than at the slide (at most 10 bins) and cuts those too. Test: model `designed-lrh-back-gate-nomem` against the calm control (batch 4).

Operating note: a gate session ends at the first off-track of at least 0.06 s; events under that threshold (0.07 s is the shortest counted) show in `events_live.log` as OFFTRACK lines but do not stop the run, so read the count from `live_status.json` (`offtracks`).

**The x 47, z 357 touch (batch 4, back arm session 3, lap 3; same spot in calm and hold arms):** an S-chicane in 2nd gear at 19 to 21 m/s with plan speed 19 to 22 m/s. Lateral acceleration reaches 14 m/s^2, front grip 0.35 at the peak, lateral error swings from +4.3 m to -4.1 m, and at 504.6 s the throttle is 1.0 (plan above the speed) with front grip 0.35; the lift (duty 0) comes 0.2 s later. Touch: 0.07 s, 2.25 m. The corner is the next common failure now that the x -550 and x -1000 failures are gone in the capped and back arms. Candidates: lift the throttle on the rate of front grip loss earlier than now (`--corner-lift-rate` already fires at 1.0/s below 0.9 grip); cut the plan by the slide severity (`--gm-sev`); use the touch itself (`--gm-limit`) to cut the bins before it.

**Chicane geometry and the lap-to-lap suspicion (30 Nov):** the x 47, z 357 touch is the 4532 to 4620 m left-right at the 4500 m cluster (`docs/imola-4500m-cluster.md`: radius about 19 to 21 m, geometry-limited speed about 15 to 16 m/s at an assumed 1.2 g; road 5 to 6 m each side of the centre). The car takes it at 19 to 21 m/s at 1.3 g and runs 4 m wide on the outside of both turns, even on the out lap at 16.7 m/s (a touch under the 0.06 s threshold). In batches 4 to 7 every chicane touch came in laps 3 to 6 after clean laps, never lap 1: so something that changes from lap to lap pushes it over. Candidates: the grip-map raise (`--gm-undo-raise` now covers it), the push (`--meta-hold-slide`), the iterative line learning (model `designed-lrh-noilc-gate-nomem` tests `--ilc 0`). The lift ceiling test (`--corner-lift-duty 0`) is in batch 7.

## Failed: corner lift ceiling 0 (batch 7, 30 Nov)

`designed-lrh-liftoff-gate-nomem` (undolow plus `--corner-lift-duty 0.0`, the lift takes the throttle fully off) ended both of its sessions on the OUT lap at the x 47, z 357 chicane (169 s and 170 s, 0.07 s, 2.35 and 2.41 m, at 15.8 and 16.7 m/s), where the two undolow sessions had passed the out lap. Taking all the throttle off in the chicane is worse than the 0.5 ceiling (likely the weight transfer on lift unsettles the car). Rejected. The undolow control itself touched the chicane in laps 4 and 6.

Geometry at the touch (`limits.Boundaries`): the car centre is 0.68 m beyond the right boundary at x 47, z 357 and within 0.4 to 1.1 m of the left boundary at x 72 to 79, z 378 to 384: the line runs kerb to kerb, so the margin is smaller than the car's 4 m lateral swing and any understeer is a touch. Next arms: `designed-lrh-noilc-gate-nomem` (`--ilc 0`) and `designed-lrh-edge-gate-nomem` (`--edge-guard 6 --edge-room 1.5`).

## The ratchet is the grip-map raise; the margin shows in the front grip (batch 8, 30 Nov)

Learned grip maps of the gate sessions that ended at x -540: at track distance 2040 to 2140 m (the x -640 to -540 approach) the bins sit at 1.2 to 1.4 (maximum 1.6; the raise is +0.10 per clean pass), while the bins where the car slid (1960 to 2020 m) sit at 0.8 to 0.9. The capped control (grip factor at most 1.0) did not fail there. The mean front grip over the approach (x -640 to -570) falls lap after lap as the car gets faster: 0.79 (out lap), 0.73, 0.71, 0.67, 0.63, 0.64: the margin is visible long before the slide, but the raise rule only asks "no slide below 0.5 while loaded". In the chicane the mean is 0.55 to 0.75 (with 0.0 spikes). New rule `--gm-up-grip 0.75` (model `designed-lrh-grip-gate-nomem`): a bin is raised only if the outer front tyre's mean grip over it stayed at or above 0.75. Counts of batch 8: undolow 1 session (touch lap 6), noilc 2 (clean; touch at x -540 in lap 5), edge 1 (chicane touch lap 3, 2 touches by lap 3). The edge guard looks worse than the control; no clear gain from `--ilc 0`.

Batch 9 (`paired_gate9.jsonl`, stopped after 5 sessions): noilc control 2 sessions, touches at x -515, z -20 (lap 3, 4.7 m) and at the chicane (lap 4, 2.4 m); `--gm-up-grip 0.75` 3 sessions, touches at the chicane (lap 4), x -545 (lap 6) and the chicane (lap 4), all 2.3 to 2.6 m. The grip rule shows no clear gain: the chicane is touched in nearly every session whatever the arm (calm, back, lowlift, undolow, noilc, grip, edge), in laps 3 to 6. Next: the control against a faster steering loop (`--st-wn 1.6`) and against the line clamped inside the road edges (`--line-smooth 1 --line-margin 2.5`).

## Chicane: the line is the road centre, the plan has no lateral margin (batch 10, 30 Nov)

Offline check with the track code: the AIW waypoints the designed follower drives are the road centre (room 4 to 7 m on each side along 4507 to 4614 m); one smoothing pass with a 2.5 m margin moves them by at most 0.46 m. So `--line-smooth 1 --line-margin 2.5` (`designed-lrh-margin-gate-nomem`) is a no-op, and the earlier "kerb to kerb" reading of the line was wrong: it is the car, swinging 4 m either side of the centreline, that reaches the white line. The planner takes a corner at `sqrt(a_lat / curvature)` over 12 m of line with `a_lat` the car's own live limit: here 26 m radius at 18 to 19 m/s needs 13.4 to 13.9 m/s^2 against 14 measured, so there is no lateral margin and any understeer is a touch. The faster steering loop (`--st-wn 1.6`, `wn`) and the margin arm did not stop the touches either (batch 10: noilc control touches at x -515, z -23 in lap 4 and, in batch 9, at the chicane; wn at the chicane in lap 4; margin at the chicane in lap 2). Next: a sensitivity run with the plan held at 0.95 and 0.90 of the live limit (`p95`, `p90`, diagnostics only).

## Batch 11: speed is not the cause of the chicane touch (30 Nov)

`p95` (plan at 0.95: planned speeds 4 to 5 percent lower, speeds 19.2 to 20.5 m/s against 19.9 to 21.4) touched the x 47, z 358 chicane in lap 2 at 19.3 m/s with the same 2.35 m depth as every other arm; the out-lap touches came at 15.8 to 16.7 m/s. Touch depth is 2.2 to 2.6 m in every arm, lap and speed. Car-centre room to the boundaries (lap 1, control session, `limits.Boundaries.beyond`): left room 0.9 to 1.4 m at x 70 to 77 (lat error +3.8 to +4.0 m), right room -0.6 to 0.25 m at x 42 to 49 (lat error -3.1 to -3.5 m): the car swings kerb to kerb and overshoots the exit by about 0.6 m; the road there is only about 3.7 m (right) and 4.9 m (left) from the centreline. A path that does not depend on speed points to the steering geometry (the designed follower measures the heading error to the line 8 m ahead and so cuts and overshoots a 26 m radius left-right). Control `noilc` also failed at x -1011, z -309 (lap 4, 2.9 m). Next: `--st-head-ahead 4` (`ha4`) and `--st-lat-scale 1.5` (`lat15`) against the control.

## Batch 12 (30 Nov): lat15 rejected; the braking number is a third ratchet

`designed-lrh-lat15-gate-nomem` (`--st-lat-scale 1.5`) ended both sessions in lap 1 at the chicane (2.33 and 2.35 m): rejected. `ha4` (`--st-head-ahead 4`): x -518, z -28 in lap 4 (4.6 m) and the chicane in lap 5 (2.5 m): no gain. Control `noilc`: x -539 in lap 5 (2.6 m, the fourth lap-5 touch there) and a full spin in lap 3 at x -550 to -500 (yaw 74 to 82 deg/s, sideslip -19 deg): the car arrives 2 to 8 m/s over the plan with the brake at 0 (the trail-circle limiter cuts the pedal while front grip is 0.3 to 0.4) and the brake comes on at 0.17 to 0.71 when the yaw is already 25 to 38 deg/s. The learned mean braking number rises across clean laps in the same sessions (8.2, 10.5, 12.4 m/s^2): a third lap-to-lap ratchet (grip map, push, braking number). Test: `designed-lrh-noadapt-gate-nomem` (`--live-off brake_adapt`) against the control.

## Rejected: braking-number adaptation off; back to the caps (batch 13, 30 Nov)

`designed-lrh-noadapt-gate-nomem` (`--live-off brake_adapt`) ended both sessions on the OUT lap at x -742, z 327 (54 s, 3.7 m, 26 to 27 m/s): without the adaptation the first braking zone is taken with the unadapted braking number; rejected. The control touched x 632, z 422 in lap 1 (3.3 m).

Step back: counting every gate session since batch 3, the calm arm (`--meta-max 1.0 --gm-max 1.0` on lrh) has 2 clean six-lap sessions in 4 (the others a 0.07 s chicane touch in lap 6 and, in batch 3, lap 6), while every arm built on top of it (back, lowlift, undolow, liftoff, noilc, edge, grip, wn, margin, p95, ha4, lat15, noadapt) has 0 clean in about 25 sessions. The grip map ceiling (default 1.6) is the difference to isolate: `designed-lrh-gmcap-gate-nomem` (`--gm-max 1.0` on the noilc lineage), `designed-lrh-gm115-gate-nomem` (1.15) against `calm`.

## Batch 14 and the feed-forward lead (30 Nov)

Batch 14 (calm, gmcap, gm115; stopped after 6 sessions): calm 2 sessions (clean; touch at the chicane at the very end of lap 6, 0.06 to 0.07 s), gmcap 2 (chicane touches in laps 5 and 6, 0.06 to 0.07 s), gm115 2 (clean; chicane touch in lap 3). The learned grip bins at the chicane are already at 0.6 to 0.8 in every arm, many at the floor `--gm-min 0.6`, so speed is not the lever there. Position of the car at the touch: on the inside of each turn (3.4 to 4 m off the centreline, right-turn apex room 0.25 m), the game's AI keeps 1.4 to 2.3 m to the edge (`docs/ai-cornering-4500m.md`).

Mechanism suspected: `follower.designed` reads the road curvature for its feed-forward `preview x speed + 4` metres ahead (13 m at 20 m/s, 0.45 s default), measured from the line heading `--st-head-ahead` (8 m) ahead: the steering leads the road by 8 to 21 m, 0.4 to 1.0 s at 20 m/s. In a chicane whose turns last about 2 s that is a large phase error: early turn-in, cutting the inside, overshoot into the next turn. `--st-preview` has never been varied for the designed follower. Test: `designed-lrh-pv2-gate-nomem` (0.2) and `designed-lrh-pv3-gate-nomem` (0.3) against `gm115`.

## Batch 15: a short preview breaks the 38 m/s out-lap corner (30 Nov)

`--st-preview 0.2` (`pv2`) and `0.3` (`pv3`) ended every session on the out lap at x -880, z 190 to 198 (37.9 to 39.0 m/s, 3.2 m, 0.07 s): the feed-forward lead is needed at that speed. The `gm115` control touched the chicane in lap 4. New: `--st-preview-slow 0.15` blends the preview from 0.15 s at 20 m/s and below up to the default 0.45 s at 30 m/s and above (`follower.designed(preview_slow, slow_v0, slow_v1)`); model `designed-lrh-pvs-gate-nomem` against `gm115`. Untested.

## The chicane cut equals the feed-forward lead; the first `pvs` run was a control (30 Nov)

Offline on a clean control pass (`signals` of batch 16 session 1, lap 2, x 40 to 115): the lateral error follows `-kappa x dff^2 / 2` (kappa the feed-forward curvature, `dff = preview x speed + 4` the lead distance) with a lag of about one lead: the "cut" is -4.7 m at x 80 (left turn) and the car reaches lat +4.3 m at x 69; the cut is +4.2 m at x 59 and the car reaches lat -3.65 m at x 48. 164 chicane passes (batches 8 to 16): the centre is beyond the right white line in 97 percent of them by 0.64 m on average (sd 0.34 m); all four tyres are out only when it is beyond by about 1.1 m or more (about one pass in ten, the observed counted touches). Lateral amplitude in the chicane is +4.0 to +4.5 / -3.3 to -4.1 m in every lap of both batch-16 sessions.

Bug: the `--st-preview-slow` patch first landed in `follower.stanley` (the first match) and not in `follower.designed`, so batch 16 session 2 (`pvs`: chicane touch in lap 6 with the same amplitude as the control) was a control run, not a test, and the Stanley follower would have raised a NameError. Moved into `designed` (commit "fix: --st-preview-slow ..."); sessions started after that commit test it. Disregard `pvs` session 2.

## Result: the feed-forward lead was the chicane cut (batch 16, 30 Nov)

Valid `designed-lrh-pvs-gate-nomem` sessions (`--st-preview-slow 0.15`, `gm115` base, started after the fix): lateral amplitude in the x 40 to 115, z 345 to 395 chicane is +1.3 to +1.9 / -1.3 to -1.8 m on every lap, against +3.6 to +4.5 / -3.3 to -4.5 m in all 164 earlier passes (control sessions 4, 5 and 8 of the same batch: same +4 / -4 m). Session 7: six laps, 937 s, zero off-tracks and zero impacts (no Kerbs21 hit either, in any lap). Session 6 ended in lap 1 at x 634, z 412 (28 m/s, 4.2 m, 0.07 s) in the braking zone before the x 630 corner: at x 598 the car is at 40 m/s against a plan of 28, front grip 0.14 to 0.37, heading error -37 deg, steering -1.0; the same corner ended a batch 13 control session (x 632, z 422, lap 1, 3.3 m). Control `gm115` sessions in this batch: clean, chicane lap 4, lap 5, clean, lap 6 (x 47, z 358).

Cause established: the feed-forward curvature is read `preview x speed + 4` metres ahead and applied now, so the steering leads the road by 8 to 21 m; in the 26 m radius left-right at 20 m/s this cut the inside of each turn by 3.5 to 4 m (about `kappa dff^2 / 2`). A shorter lead at low speed (0.15 s up to 20 m/s, blended to the default 0.45 s at 30 m/s) removes it without touching the 38 m/s out-lap corner at x -880, which needs the lead (flat 0.2 and 0.3 failed there).

Open: the lap-1 braking zone before x 630 (plan 28 m/s, car 40; the trail-circle limiter cuts the pedal as front grip falls), the x -550 corner in lap 5, and the x -1000 cluster; sample sizes are small (two valid `pvs` sessions).

**Late braking before the x 630, z 400 corner (30 Nov, 2 of 195 passes):** in the two failing passes the car is at 38 to 40 m/s at x 598 (normal passes 22 to 26 m/s), 11 to 12 m/s over the plan, with front grip 0 and a lateral error of 8 m. Approach of the failing pass (signals 093513, lap 2): 61.4 m/s at x 517 with the pedal at 0.58; the normal pass (034222, lap 3) is at 49.7 m/s at x 525, so it started braking about 80 m earlier. The brake marker (`--brake-margin`) cannot explain it (it only moves braking earlier); candidates: the learned braking number (`padec`, `--brake-achieved`) rising on clean laps, and the brake-onset lag of the pedal ramp. Rate about 1 percent of passes (6 percent of sessions): after the pvs gate base is chosen.

Batch 16 final (valid `pvs` sessions 6, 7, 10; sessions 2 and 3 ran before the fix): session 6 ended in the lap-1 braking zone before x 630 (28 m/s, 4.2 m); sessions 7 and 10 clean six laps with zero off-tracks and zero impacts, chicane amplitude +-1.0 to +-1.9 m. `gm115` controls: sessions 1, 5, 9 clean (the first two with 2 and 0 kerb impacts), sessions 4 and 8 chicane touches (laps 5 and 6). Next batch (`paired_gate17.jsonl`): `pvs` against `gm115`, five pairs, to measure the clean rate.

## Gate: five clean six-lap sessions in a row (batch 17, 30 Nov)

`paired_gate17.jsonl`, six laps, `--stop-after-offtracks 1`, no memory, Imola 4 / Maserati MC12:

| arm | sessions | clean (zero off-tracks) | zero impacts of any kind |
|---|---|---|---|
| `designed-lrh-pvs-gate-nomem` | 5 | 5 | 5 |
| `designed-lrh-gm115-gate-nomem` (control) | 5 | 2 | 2 |

`pvs` = the `gm115` base (grip-map ceiling 1.15, push held, grip learning from off-tracks and slides, rate lift, throttle hold, no ILC) plus `--st-preview-slow 0.15` (the feed-forward preview 0.15 s up to 20 m/s, blended to the default 0.45 s at 30 m/s). The driver code did not change between the first and the last of these sessions (only models and docs); the five `pvs` sessions are therefore five consecutive clean six-lap sessions of one configuration on one commit: the reliability gate (docs/open-items) is met on this sample. Counting every valid `pvs` session since the fix: 9 clean of 10 (the one failure: the lap-1 braking zone before x 630, z 400, 28 m/s, 4.2 m).

Caveats: sessions are no-memory (`--no-memory`, learned maps ignored); the gate session stops at the first counted off-track, so a session with brief uncounted touches (under 0.06 s) is counted clean; five sessions cannot show a clean rate near 85 percent (the 95 percent lower bound of 5 of 5 is about 55 percent). Confirmation batch: `paired_gate18.jsonl`, pvs against its alias, ten sessions.

Confirmation batch 18 (`paired_gate18.jsonl`, stopped after 6 of 10 sessions at the user's request: the decision was already clear): `pvs` and its alias, 6 sessions of six laps, all clean (zero off-tracks, zero impacts). With batch 17: 11 consecutive clean six-lap sessions of one configuration, against 2 clean of 5 for the `gm115` control; the controls' failures were the chicane touch in laps 4 to 6. The confirmation does not need more sessions: further ones would only move the 95 percent lower bound of the clean rate from about 74 to 80 percent.

## Speed: where `pvs` loses time to the pursuit reference (offline, 1 Dec)

Per-lap times: `pvs` 125.0 to 128.5 s (mean of laps 2 to 6: 126.4 s), `gm115` control 126.5 s; the pursuit reference session (`signals_20261127_201026`, 8 laps) 118.5 to 121.7 s. Per-50 m time (lap 4, distance by nearest waypoint): the loss is thin and everywhere, 0.2 to 0.35 s in almost every stretch (largest 2650 m +0.35, 300 m +0.35, 2600 m +0.24, 1550 m +0.24, 1050 m +0.24), no single corner: a global pace limit. The caps that made the sessions clean (push held at 1.0 by `--meta-hold-slide`, grip map ceiling 1.15, the shortened learning) are the likely cause. Next: `designed-lrh-pvsfree-gate-nomem` (no hold, ceiling 1.6) and `designed-lrh-pvsfree13-gate-nomem` (ceiling 1.3) with the gate stop at the first off-track: does the chicane fix make the ratchets safe, and how much of the 4 to 7 s do they give back.

Batch 19 (`pvsfree`: no push hold, ceiling 1.6; `pvsfree13`: ceiling 1.3): both sessions failed at x -1000, z -305 (lap 5: 3.0 m; lap 6: 3.9 m, 0.07 s). Laps: 127.9, 127.3, 125.4, 125.7 s and 127.6, 126.6, 125.3, 127.2, 126.2 s: the same pace as the capped `pvs` (125 to 128 s). So the reliability caps (push held, ceiling 1.15) cost no measurable pace and the released ratchets bring the x -1000 failures back: keep the caps. The 4 to 7 s gap to the pursuit reference is therefore not the ratchets; the pursuit sessions ran WITH learned maps (`gtr2_driving/learned/4imol_gt_maserati_mc12.json`: push 1.116, braking numbers 14.1 to 17.3 m/s^2, grip bins 0.6 to 1.6), all gate sessions without (`--no-memory`). Next: `designed-lrh-pvsmem-gate` (pvs with the maps loaded and saved).

Batch 20 (`designed-lrh-pvsmem-gate`, the learned maps loaded: push 1.116, braking numbers 14 to 17 m/s^2): one valid session, clean, six laps, but SLOWER: 130.2, 131.6, 128.8, 130.3, 127.0, 126.7 s (against 125 to 128 s without the maps); the memory file was not rewritten. So the learned maps are not the 4 to 7 s the pursuit reference has either. Stopped after one valid session (the first was an infrastructure failure at 76 s). Remaining difference to the pursuit sessions: the follower (`--follower pursuit` against `designed`), the `--dyn` wheel-slip control and the pursuit's own throttle and brake handling.

## Speed: the gap is a global 4 percent in the 30 to 55+ m/s stretches (1 Dec, offline)

Per-50 m time by the pursuit reference's speed class (lap 4, `signals_20261127_201026` against the first batch 18 `pvs` session): under 30 m/s (20 bins) pvs is 0.6 s FASTER; 30 to 45 m/s (25 bins) +1.3 s, 45 to 55 m/s (25 bins) +1.1 s, over 55 m/s (29 bins) +1.1 s; mean speed gaps -1.2, -1.9 and -2.4 m/s (about 4 percent). Not the slow corners, not the reliability caps, not the learned maps: the planner's session push (1.0 held, against about 1.1 in the pursuit sessions). Test by bisection: `designed-lrh-p106-gate-nomem` (`--meta-start 1.06 --meta-min 1.0`), then 1.10.

Batch 21 (`p106`, push starting at 1.06): one session, clean, six laps; the push went 1.06, 1.06, 1.06, 1.06, 1.10, 1.10 (corner speeds planned 6 to 10 percent higher) and the laps stayed at 126.9, 127.4, 126.1, 125.6, 125.3, 126.4 s. So the planned corner speed does not set the lap time: the car does not reach the planned speeds (the grip-map bins cut to 0.6 to 0.9 by slides, the follower tracking, the brake and throttle limiters decide). The 4 percent speed gap to the pursuit reference in the 30 to 55+ m/s stretches is therefore NOT the push. Open (speed work, reliability gate met first): which limiter holds the car below the plan in those stretches (compare `plan_speed` against `speed` per 50 m in the same pvs logs: if the car sits at the plan, the plan is low (bins, braking numbers); if it sits below, a limiter holds it).

Plan against speed (offline, batch 21 session 1, laps 3 to 5): inconclusive. The signal columns `plan_speed` and `target_v` are the look-ahead target (the minimum over the distance ahead of the corner speeds plus braking distance) and read 90 to 95 m/s wherever no corner is ahead, so a per-100 m average gap says nothing about a limiter. To find what holds the car below the pursuit pace the log needs a LOCAL corner limit (the planned speed at the car's own position, before the look-ahead minimum) and the throttle/brake limiter states (dyn cut, trail circle, corner lift) as columns. TODO (logging, no behaviour change): add `local_v` and the limiter flags to the `--sig-log` columns, then repeat the per-bin comparison against the pursuit session.

## New signal columns and what they show (1 Dec)

`--sig-log` rows (and `signals_live.csv`) now end with `lvc` (the local corner speed at the car's waypoint before the push and the look-ahead, 150 on a straight), `ld` (always 0 on the live non-ellipse path, kept for the ellipse planner), `duty0` and `brake0` (the pedal commands before the limiters) and `lim` (bit mask of the limiters that acted: 1 throttle hold, 2 dyn throttle cut, 4 dyn brake cut, 8 trail circle, 16 corner lift). First read (lap 1 of a short pvs session, 441 main-track rows with a corner limit under 100 m/s): car above the limit by more than 3 m/s in none, within 3 m/s in 107, 3 to 10 m/s below in 96, more than 10 below in 238. While below by more than 3 m/s (334 rows) the mean throttle command is 0.72 and 0.42 after the limiters; limiters active there: corner lift 125 rows, trail circle 68, throttle hold 39, dyn brake cut 18, dyn throttle cut 13. The corner lift (ceiling 0.5 above `--corner-lift-speed`, 12 m/s in the pvs lineage since `lowlift`) is the largest cost of pace. Test: `designed-lrh-pvs35-gate-nomem` (lift speed back at 35).

## The corner lift trades 4 s of pace for the x -515 corner (batch 22, 1 Dec)

`designed-lrh-pvs35-gate-nomem` (`pvs` with `--corner-lift-speed 35`, the default): session 1 touched x -514, z -21 in lap 1 (3.7 m, 0.07 s, 28 m/s); session 2 (alias) ran laps of 122.8, 121.7, 122.0, 121.9 s (against 126.4 s mean for `pvs`, 118.5 to 121.7 s for the pursuit reference) and touched x -515, z -23 in lap 5 (4.7 m, 0.06 s, 29 m/s). So the low-speed lift (12 m/s) costs about 4 s and protects the x -515 corner; the chicane, which first needed it, was fixed by the preview. Bisection: `designed-lrh-pvs25-gate-nomem` (lift above 25 m/s).

## The x -515 failure is the 2570 m hairpin after a bend (batch 23, 1 Dec)

`pvs25` (lift above 25 m/s): laps 123.9 and 123.1 s (about 3 s faster than `pvs`), then a touch at x -516, z -23 in lap 3 (4.6 m). Cause from the new columns: the corner is the 2570 m hairpin (waypoints 501 to 505, dist 2593 to 2613 m, 41 to 44 degrees of turn in 12 m, radius about 20 m, corner speed about 17 m/s), 90 m after a right-hand bend at 2510 m (radius 81 m, planned local corner speed 41 m/s, where the car sits at 42 m/s). The plan is feasible on paper (8 m/s^2 for 80 m) but the braking has to start while the car is still leaving the bend: front grip 0.5 to 0.3, and the limiters (lim bits 2, 4, 8: dyn throttle cut, dyn brake cut, trail circle) remove the pedal: `brake0` 1.0 becomes `brake` 0.0, 0.17, 0.0, 0.24, 0.0 from 449.3 s while the car is 5 to 10 m/s over the corner speed; the car reaches the hairpin at 30 m/s (17 needed), herr -34 deg, yaw swinging. Test: `--ellipse` (the planner's friction-ellipse braking envelope, off by default): `designed-lrh-pvs25e-gate-nomem` against `pvs25`.

`--ellipse` (batch 24, `pvs25e`): the approach to the 2570 m hairpin is the same as without it (42.9 m/s at the bend exit x -556, z -105 in both, the same limiter bits 8, then 24, 14, 15 zeroing the pedal for about 2 s) and the touch came in lap 1 (4.9 m): no effect, rejected. First limiter to act is the trail circle (`--trail-circle` from the live preset, `--trail-floor` 0.0): `designed-lrh-pvs25tf-gate-nomem` (`--trail-floor 0.6`) against `pvs25`.

`--trail-floor 0.6` (batch 25, `pvs25tf`): session 1 touched the hairpin again in lap 2 (4.35 m, 24.2 m/s). The trace shows a spin, not understeer: after the bend (x -556, z -101, 40 m/s) the brake command rises to 0.66 and 1.0 but the pedal stays at 0.55, 0.19, 0.18, 0.22 (lim 14 and 15: dyn throttle cut, dyn brake cut, trail circle); the heading error goes -6.7, -28.3, -54.5 deg in about 1 s (the car rotates into the hairpin while braking hard), front grip 0.21 to 0. This is the braking-into-turn-in grip collapse at the 2570 m bend of `docs/controller-competition.md` (26 Nov). Not solved: the floor, `--ellipse` and the push do not remove it. Candidates for the next session: release the brake before the turn-in (the existing `--slide-release`, `--no-downshift-zone` and `--lift-zone` tests are recorded in docs/controller-competition.md), brake earlier in the bend (the kinematic braking `--brake-kin`), or keep the lift at 12 m/s (pvs: no failure there in 11 sessions, laps 4 s slower).

## State at the end of 1 Dec (superseded by the handover above)

Reliable and clean (11 of 11 sessions): `designed-lrh-pvs-gate-nomem`, laps 125 to 128 s. Faster (121.7 to 124 s) but the 2570 m hairpin spin returns in lap 1 to 5: `pvs35` (lift at 35 m/s), `pvs25`, `pvs25e`, `pvs25tf`. The corner lift above 12 m/s is what holds the hairpin and costs about 4 s: the lap time is traded for the spin. New columns in `--sig-log` (`lvc`, `duty0`, `brake0`, `lim`) show which limiter acts. Next speed lever: a rule that keeps the lift where the car arrives at a corner faster than it can brake for, instead of everywhere above a speed.

Correction (1 Dec): the `4imol` entry of `track_params.json` already applies `--ellipse --brake-kin 16 --live-brake 16 --trail-circle 18 --trail-floor 0.0 --line-smooth 25 --line-pin 45 --line-opt` (zones) `--aim-comp 1.0 ... --meta-max 1.15` and more, so the batch 24 `--ellipse` arm repeated the control (identical approach). Lead: `--brake-kin 16` assumes the car delivers 16 m/s^2 at a full pedal, the sessions achieve 8 to 12 (`brake_mean`), the hairpin approach delivers 6.4 m/s^2 at pedals of 0.45 to 0.57; the pedal is about 30 percent short. Test `designed-lrh-pvs25k11-gate-nomem` (`--brake-kin 11`) against `pvs25`.

`--brake-kin 11` (batch 26, `pvs25k11`): session 1 touched the hairpin again in lap 1 (4.7 m, 27.8 m/s); the approach trace is the same (42.7 m/s at the bend exit, pedal 0.45 to 0.66). New: `--ellipse-hold M` (`trackmap.speed_limit_live(ehold=M)`, opt-in): in the friction-ellipse backward pass the cornering use of the points up to M metres behind a point still takes braking capacity there, so the planned speed in a bend followed by a hard braking zone is lower (a car leaving a bend has front grip 0.3 to 0.5). Model `designed-lrh-pvs25eh-gate-nomem` (30 m) against `pvs25`. Offline check with simplified planner inputs (no downforce growth, no zone scaling) is not informative: at the bend exit the hairpin already caps the speed at 28.7 m/s with or without the hold, the live run reads 41.

## Batch 27: the hairpin plan needs braking the car cannot deliver (1 Dec)

`pvs25eh` (`--ellipse-hold 30`): sessions 1 clean (six laps, 123.8, 123.8, 123.6, 122.1, 122.1, 119.9 s), 2 touched the hairpin in lap 1 (4.8 m), 3 touched x -514, z -19 in lap 4 (2.8 m): 1 clean of 3. Read of session 3 (the new columns): the plan does see the hairpin early and follows a smooth envelope, `plan_speed` 53.9 (x -540, z -182), 49.6, 46.0, 41.9 (bend exit), 41.9, 41.0, 38.2, 33.2, 28.8, 25.3 and 17.9 after the guards at the turn-in; the car is 1 to 4 m/s over the plan most of the way and 11 m/s over (29.2 against 17.9) 15 m before the hairpin. The envelope needs about 7 m/s^2 over the first 150 m and about 11 m/s^2 in the last 25 m, which the car cannot deliver there (front grip 0.28 to 0, limiter bits 2, 4, 8, `brake0` 1.0 against `brake` 0.0). The planner is too optimistic about late braking: `--brake-plan-share` (default 1.0) plans with part of the braking map. Test: `designed-lrh-pvs25s7-gate-nomem` (0.7) against pvs25.

## Batch 28: braking with 70 percent of the map is clean but gives the pace back (1 Dec)

`designed-lrh-pvs25s7-gate-nomem` (`pvs25` plus `--brake-plan-share 0.7`): 5 of 5 sessions clean (six laps, zero off-tracks, zero impacts), lap times (laps 2 to 6) 124.3 to 127.0 s, mean 126.05 s, against 126.4 s for `pvs` (lift above 12 m/s) and 122 to 124 s for the unprotected `pvs25` and `pvs35`, which fail at the 2570 m hairpin. So the plan share buys the hairpin and costs the pace the lift-speed change had gained: reliability and pace are traded along one curve, not both gained. Reliable bases now: `pvs` (11 of 11, 126.4 s) and `pvs25s7` (5 of 5, 126.05 s). Next point on the curve: share 0.85 (bisection), or a rule that brakes earlier only before a corner the car cannot reach by braking (the hairpin's last 25 m need 11 m/s^2 at front grip 0).

Batch 29 (`pvs25s85`, `--brake-plan-share 0.85`): two sessions, both failed at the 2570 m hairpin approach (lap 4: x -516, z -24, 3.7 m, laps 125.1, 124.8, 124.6 s before it; out lap: x -514, z -19, 2.5 m): the protection is lost between share 0.7 (5 of 5 clean) and 0.85 (0 of 2), so the curve is steep and the pace gain between the two is about 1.3 s at most. Share 0.7 stays the faster of the reliable bases only by 0.35 s over `pvs`; the remaining gap to the pursuit reference (4 to 7 s) is not reachable by this global parameter. A rule that brakes earlier only before a corner the car cannot reach by braking (the hairpin's last 25 m need 11 m/s^2 at front grip 0) is the open lever; the sig-log columns `lvc`, `lim`, `brake0` and `brake` are in place to build it from the car's own state.

Batch 30 (`pvs25r`, `--brake-share-ratio 1.6 2.4 0.7`): session 1 touched the hairpin approach in lap 3 (x -512, z -18, 4.9 m, 28.5 m/s). The rule engaged (the speed at the bend exit x -556, z -105 was 36.9 m/s in lap 1, against the usual 42) but the bend speed grew lap by lap: 36.9, 39.4, 44.3 m/s in laps 1, 2, 3 (+20 percent): the same lap-to-lap ratchet, now seen directly at the bend before the hairpin (grip bins up to the 1.15 ceiling, the live lateral estimate). Next: `designed-lrh-pvs25rg-gate-nomem` (the rule plus `--gm-max 1.0`).

## Result: reliable and faster, `pvs25rg` (batch 31, 1 Dec)

`designed-lrh-pvs25rg-gate-nomem` = the `pvs` base with the corner lift above 25 m/s (`--corner-lift-speed 25`), `--brake-share-ratio 1.6 2.4 0.7` (the braking plan share falls from 1.0 to 0.7 as the speed to shed grows from 1.6 to 2.4 times the slowest planned speed ahead) and `--gm-max 1.0`. Five sessions of six laps, no memory, Imola 4 / Maserati MC12: five clean (zero off-tracks, zero impacts), 909 to 915 s; laps 2 to 6: 120.3 to 124.1 s, mean 122.7 s (best 120.3 s); `pvs` (11 of 11 clean) averaged 126.4 s and `pvs25s7` (5 of 5 clean) 126.05 s; the pursuit reference ran 118.5 to 121.7 s. The 2570 m hairpin approach, which every less protected variant lost in laps 1 to 5, was passed 30 times. Remaining differences: the bend before the hairpin still speeds up from 36.7 to 43.5 m/s over six laps (the ratio rule keeps the braking feasible), the first laps are 124 s and the last 120 to 123 s. Caveats as for the first gate: no-memory sessions, a touch under 0.06 s counts as clean, one track and car, a small sample (5 of 5: 95 percent lower bound of the clean rate about 55 percent).

## The production path with the learned maps carried across sessions (batch 32, 1 Dec)

`designed-pvs25rg-mem-gate` (`pvs25rg` without `--no-memory`; the learned file `gtr2_driving/learned/4imol_gt_maserati_mc12.json` moved aside so the first session started empty; each following session loaded what the one before saved): four sessions of six laps, all clean (zero off-tracks, zero impacts), 908 to 910 s; laps 123.8, 123.5, 121.7, 121.8, 122.3, 121.4 / 121.8, 121.9, 122.2, 121.8, 122.1, 121.7 / 122.1, 121.9, 121.8, 122.0, 121.9, 121.6 / 121.8, 122.1, 121.8, 122.2, 121.8, 121.6 s: mean of laps 2 to 6 121.95 s, best 121.4 s, no drift as the memory fills. The memory after the first session never changed (push 1.054, best time 121.57 s, braking numbers 8.2 to 8.6 m/s^2, grip bins 0.78 to 1.0): the sessions learn what they need in one session and then hold it. The old pursuit-era file (push 1.116, braking numbers 14 to 17 m/s^2, best time 115.23 s) made the designed driver slower (126.7 to 131.6 s in batch 20); it is kept next to the new one as `4imol_gt_maserati_mc12.json.pre-pvs25rg.bak` (the folder is not tracked by git).

State: `pvs25rg` is clean in 9 of 9 sessions (5 without memory, 4 with it), mean lap 121.95 s with memory and 122.7 s without, against 118.5 to 121.7 s for the pursuit reference (older sessions, different settings and push). Not done: other tracks and cars, longer sessions (8 or more laps), a pursuit baseline in off-track terms (on hold by the user), the bend before the 2570 m hairpin (still speeds up 36.7 to 43.5 m/s over six laps).

Eight-lap sessions (batch 33, `paired_gate33.jsonl`, production path with the learned maps): two sessions, both clean (1154 and 1153 s; zero off-tracks, zero impacts); laps 121.9, 121.9, 122.0, 121.8, 122.0, 121.8, 121.5, 121.5 s and 122.2, 121.8, 121.9, 121.9, 122.1, 121.8, 121.9, 121.5 s: flat to the last lap (the 50 L of fuel lasts about 12 laps; tyre and fuel changes show as a slight gain, not a loss, over eight). With batch 32: `pvs25rg` is clean in 11 of 11 sessions (5 without memory, 6 with it).

Bend before the 2570 m hairpin, speed at the exit (x -556, z -105) by lap, from the logs: without memory (batch 31, five sessions) it grows 36.7, 39.4, 38.0, 41.7, 43.5, 43.5 m/s (and 36.7 to 42.3, 39.8 to 40.8, ...) over the session; with the maps carried over (batches 32 and 33, six sessions) it is flat from the first lap: 42.6, 42.3, 42.3, 42.4, 42.4, 42.2 / 42.3, 40.7, 42.2, ... / 42.4 (24 laps, 8-lap sessions 42.1 to 42.5). So the growth is the one-time learning of the plan in the first session (the first memory session: 36.9, 39.5, 41.8, 41.7, 41.6, 42.5, then saved), not a creeping ratchet: the converged speed is 42.4 m/s and the hairpin was passed cleanly at it in all six memory sessions. The caveat "the bend still speeds up over the session" applies to sessions that start from empty maps only.

- **2026-12-02, reliability sample of the best base** (`designed-pvs38rg-gu80-ug85-eh60-gm10375-bg30-mem-gate`, four 8-lap sessions on the hand-repaired map, `paired_ladder53.jsonl`): **2 of 4 clean.** The two `memb` sessions were clean (the first two laps are not a clean pair: the map was carried between them). Session 1 failed in lap 2 and session 4 in lap 8, both at the S before the 2570 m hairpin (x -488 and x -517 m, z -19 and -21 m), at 24 to 40 m/s with the brake limiters on. Reliability has started to suffer at this step: the S is the place to fix, not the pace. The earlier "2 of 2 clean" was a weak sample.

- **2026-12-02, braking share 0.6 on the best base** (`...-bg30-sr60-mem-gate`, `--brake-share-ratio 1.6 2.4 0.6`, `paired_ladder54.jsonl`, one pair): **1 of 2.** Session 1 clean (laps 2 to 8: 1:59.5, 1:58.6, 1:58.6, 1:58.6, 1:58.0, 1:58.6, 1:59.1; mean 1:58.7). Session 2 went off in lap 8 at the same place (x -514, z -18, 2.9 m, 28.5 m/s against a plan of 22.4). The braking share does not fix it: the car arrives over the plan because the bend before it is taken too fast in the late laps (the lap-to-lap grip ratchet). Closed as a lever. Next: bisect the grip cap between 1.025 (clean) and 1.0375 (2 of 4), at 1.03.

- **2026-12-02, grip cap 1.03 on the best base** (`...-bg30-g103-mem-gate`, `paired_ladder55.jsonl`, one pair): **2 of 2 clean.** Laps 2 to 8: session 1 1:58.6 to 1:59.4 (mean 1:59.2), session 2 1:58.1 to 1:59.4 (mean 1:58.7); lap 1 is the out lap (135 s, pit start). Reliability is restored by the bisection (1.0375 was 2 of 4, 1.025 clean), at about 0.2 s per lap slower than 1.0375. New clean base: `g103`. A 2-of-2 is weak evidence; the next faster step on it will show whether it holds.

- **2026-12-02, lift above 39 on the cap 1.03 base** (`...-g103l39-mem-gate`, `paired_ladder56.jsonl`, one pair): **1 of 2, breaks at the S.** Session 1 clean, laps 2 to 8 at 1:58.7, 1:58.3, 1:58.1, 1:58.1, 1:57.8, 1:58.5, 1:58.2 (mean 1:58.3, about 0.5 s faster than the lift-38 base at cap 1.03). Session 2 went off in lap 7 at x -496, z 12 (the hairpin approach, after six laps at 1:58.0 to 1:58.5). Reliability suffers at lift 39 as it did at 40 and at cap 1.0375, always at the same S. Next fix: `--gm-low-grip 0.6 --gm-low-back 12` (the look-back that made cap 1.05 clean 2 of 2) on this base.

- **2026-12-02, look-back on lift 39** (`...-g103l39ll-mem-gate`, `--gm-low-grip 0.6 --gm-low-back 12`, `paired_ladder57.jsonl`, one pair): **1 of 2.** Session 1 clean, laps 2 to 8 at 1:58.1 to 1:59.1 (mean 1:58.3); session 2 went off in lap 4 at x -505, z 11 (the S before the hairpin again). The look-back does not protect the lift-39 base. Standing clean base stays `g103` (lift 38, cap 1.03, 2 of 2, mean about 1:58.9). Across this segment every step faster than it (lift 39 and 40, cap 1.0375 and 1.05, braking share 0.6) breaks at that S in about half of its sessions: the S needs a change in the driver (the bend speed ratchet in late laps), not another parameter step.

- **2026-12-02, driver change `--gm-up-ahead 8 0.5` on lift 39** (`...-g103l39ua-mem-gate`, `paired_ladder58.jsonl`, one pair): **1 of 2.** The option (new, off by default): a bin gets no grip raise while any of the next 8 bins ahead was passed with outer-front grip below 0.5 earlier in the session. Session 1 clean (laps 2 to 8 at 1:57.6 to 1:58.8 after a 147.8 s out lap, mean 1:58.2); session 2 went off in lap 7 at x -510, z -13, the S again, after six laps at 1:57.6 to 1:58.5. So stopping the raises ahead of the bend does not remove the failure: the late-lap overspeed at the S is not fed only by raises in the bins before it (the carried map or the live lateral estimate also move it). Failure rate at the S on the lift 39 base: 3 of 6 sessions across `l39`, `l39ll`, `l39ua`. `--gm-up-ahead` stays in the driver, off. The next probe should read the planned speed at the S bins lap by lap in a failing session (the `plan_speed` and `lvc` columns) to see what grows.

- **2026-12-02, trace of the S failure and `--gm-up-slow 0.1` on lift 39** (`...-g103l39us-mem-gate`, `paired_ladder59.jsonl`, one pair). **Trace first** (failing session of `paired_ladder58`, laps 2 to 7, car and plan speed at z -190, -130, -105 on the approach to the S): the planned speed swings between laps, 53.7 and 56.7 m/s at z -190 and 40 to 42 and 45.4 to 46.4 m/s at z -130 (laps 3 and 7 high, the others low), the car follows it, and front grip at the S bins is 0.40 to 0.50 in the high laps against 0.9 or more in the others. Lap 7 broke. Reading: the fast raise (`gu80`) restores a cut bin in one clean pass, so the map goes cut, restored, cut every few laps. **Result:** session 1 failed in the out lap at x -895, z 159 (the known lift 39 and 40 out-lap bend, not the S); session 2 clean, laps 2 to 8 at 1:58.2 to 1:59.6 with no swings (mean 1:58.7). So `--gm-up-slow` removes the lap-to-lap swing at the S (one session, not a proven fix) but gives no pace on lift 39, and lift 39 fails in the out lap here (lift 40 did the same). Lift above 38 is closed unless the out lap is fixed. Next: use the slow recovery on lift 38 with the higher cap 1.0375 (the S failed 2 of 4 there).

- **2026-12-02, slow recovery on the lift 38, cap 1.0375 base** (`...-bg30-us-mem-gate`, `--gm-up-slow 0.1`, `paired_ladder60.jsonl`, one pair): **2 of 2 clean** (the same base without it: 2 of 4, both failures at the S). Laps 2 to 8: session 1 1:58.4 to 1:59.4 (mean 1:58.8), session 2 1:58.6 to 1:59.9 (mean 1:58.9). The lap-to-lap swings are gone, but the mean is 0.3 s above the 1:58.5 of the unprotected 2-of-2, so the slow recovery buys the reliability at the S with a little pace. New clean base: `us` (cap 1.0375). A 2-of-2 is weak evidence. Next faster step: cap 1.05 with the slow recovery (it broke at the S without it).

- **2026-12-02, cap 1.05 with the slow recovery** (`...-bg30-us105-mem-gate`, `paired_ladder61.jsonl`, one pair): **2 of 2 clean** (without the slow recovery cap 1.05 was 0 of 2 at the S). Laps 2 to 8: session 1 1:58.3 to 1:59.4 (mean 1:58.7), session 2 1:58.3 to 1:59.4 (mean 1:58.6). No pace gain over cap 1.0375 with the slow recovery (1:58.8 to 1:58.9): the cap is not a pace lever, as before; the slow recovery is what makes the higher cap survivable. Standing clean base: `us105`. Faster than this needs a lever that is not the cap or the lift (both closed on this car at this step).

- **2026-12-02, lift 39 on the slow-recovery cap 1.05 base, out lap at 0.94** (`...-us105l39-mem-gate`, `paired_ladder62.jsonl`, one pair): **0 of 2.** Session 1 went off in lap 7 at the S (x -509, z -12) after six laps at 1:57.5 to 1:58.8 (mean 1:58.1, 0.5 s faster than `us105`); session 2 went off in the out lap at x -532, z -372 (a new place, the out lap at 0.94 of the plan). Lift above 38 is faster by about 0.5 s but fails in 5 of 8 sessions over four variants; closed on this car until the S failure is fixed at its cause. Standing clean base: `us105` (2 of 2, 1:58.6 to 1:58.7).

- **2026-12-02, session push capped at 1.0 on lift 39** (`...-us105l39m10-mem-gate`, `--meta-max 1.0 --outlap-scale 0.97`, `paired_ladder63.jsonl`, one pair): **2 of 2 clean but 3 s slower.** Laps 2 to 8: session 1 2:06.7 (lap 2), then 2:02.3 to 2:01.6; session 2 2:02.7, then 2:02.1 to 2:01.6 (steady mean 2:01.8). Flat laps: no lap-to-lap swing. So the session push is both the swing and the pace: the carried learned map holds push 1.094 for the 1:58.5 laps, 1.0 costs about 3.5 s. The failure is the push gallop (up after clean laps, back after a slow one), not the corner lift. Next: fix the push at a high value (no gallop) with `--meta-start 1.09 --meta-step 0 --meta-step-max 0 --meta-max 1.1`.

## Faster iteration: screening and the queue (2026-12-02, user request)

- **One session, not two (`gtr2-paired.py --screen`).** The first model is the base, the rest are candidates; one session each. The gate is the user's rule of 2026-12-02: the mean of the flying laps (laps 2 onwards, the out lap left out) at least 0.1 s under the base, all sessions clean. `--confirm` runs a second session only for a candidate that passed. A first-session failure counts and shows. This halves the game time spent on candidates that lose or break at once. The noise is about 0.15 s on 14 laps, so a 0.1 s pass is a lead, not a result: `--confirm` is the guard.
- **Unattended queue (`--queue FILE`).** The same run from a JSON file (`base`, `candidates`, `laps`, `min_gain`, `confirm`, `stop_after_failures`, `log`), stopped after three failed candidate sessions in a row, so the game runs back to back while nobody is watching. Check helper: `flying_laps()` reproduces the lap list of a session from its signals file (checked on `paired_ladder61`: 118.69 and 118.66 s, `paired_ladder63`: 122.5 and 121.94 s, the values of this day's tables).
- **Offline simulator for pace screening: not built, not useful for these levers.** `gtr2-follower-sim.py` simulates a path follower (cross-track error) at the planner speed with a bicycle model; it has no grip map, session push, corner lift, brake limiters or front-tyre state, which are exactly what the 0.1 to 0.5 s differences of this day came from (push 1.0 to 1.094 alone is 3.5 s). A model that predicts them would be a copy of the driver's planner with a calibrated tyre, far more than the gain it would screen. Left out; the game stays the screen.

- **2026-12-02, push held at 1.09 on lift 39** (`...-us105l39p109-mem-gate`, `--meta-start 1.09 --meta-step 0 --meta-step-max 0 --meta-max 1.1`, `paired_ladder64.jsonl`, one pair): **1 of 2, and the first faster clean session of the day.** Session 1 clean, laps 2 to 9 (8 flying laps, new counting) 1:57.98 to 1:58.75, mean 1:58.24, flat, no S failure: 0.44 s faster than `us105` (1:58.69 and 1:58.66 on the same counting). Session 2 went off in the out lap at x -890, z 171 (the out-lap bend that also broke lift 40 and the lift 39 variants). So holding the push removes the lap-to-lap swing at the S; what is left is the out lap. New option `--outlap-lift-speed` (the lift speed during the out lap only, off by default); model `p109o38` keeps the out-lap lift at 38. Next: the first screening queue (`--queue`), `us105` against `p109o38`.

- **2026-12-02, first screening queue** (`gtr2-paired.py --queue`, `screen1.jsonl`; base `us105`, candidate `p109o38` twice): **both candidate sessions clean and faster.** Flying means (8 laps each, counting laps 2 to 9): base 1:58.72, `p109o38` 1:58.19 and 1:58.25, a gain of 0.53 s and 0.47 s. The 0.1 s gate passes with both sessions clean. `p109o38` (lift above 39 m/s, the session push held at 1.09 with no gallop, the out lap kept at lift 38, on the slow-recovery cap 1.05 base) is the new clean base: 3 of 4 sessions clean in total with the earlier `p109` session (the one failure was the out lap, which `o38` addresses), mean about 1:58.2. This is the first steady-lap gain of the day: 0.5 s over the base of midnight (1:58.5 to 1:58.7). The cause of the S failures at lift 39 was the push gallop; holding the push at 1.09 and lifting the out lap's lift fixes both places seen.

- **2026-12-02, second screening queue** (`screen2.jsonl`; base `p109o38`, candidates lift 40 and held push 1.11): base re-measured clean at 1:58.31 (the fourth clean session of `p109o38` out of the five run), **lift 40 clean at 1:58.33 and push 1.11 clean at 1:58.30: no gain (-0.02 s and +0.01 s), so neither is kept.** Both are clean: the base is reliable with these two steps. The push and lift axes are exhausted at 1:58.3 on this car. Next queue: other levers (brake gain 0.35, braking share 0.8, grip raise gate 0.8, steering preview).

- **2026-12-02, third screening queue** (`screen3.jsonl`; base `p109o38`, four levers): base re-measured clean at 1:58.48 (the base varies 1:58.2 to 1:58.5 between sessions, so a gain is judged against the base of the same queue). **`s8` (braking share ratio 1.8 2.4 0.8, instead of 1.6 2.4 0.7) is clean in both sessions at 1:58.31 and 1:58.16, a mean gain of 0.25 s: faster by the 0.1 s rule, kept as the new base.** Brake gain 0.35: clean at 1:58.73, no gain (-0.25 s). Grip raise gate 0.8 (`ug80`) and steering preview 0.10 (`sp10`) both failed with one off-track in the first session and are closed. Next queue: `s8` with share 0.7 (separates the ratio from the share), lift 40 and push 1.11 on the new base.

- **2026-12-02, fourth screening queue** (`screen4.jsonl`; base `s8`, three levers): base re-measured clean at 1:58.25 (third clean session of `s8`, 1:58.16 to 1:58.31). **No gain, all clean:** braking share 0.7 (`s7`) 1:58.27 (-0.02 s), so the gain of `s8` came from the ratio 1.8, not the share; lift 40 1:58.34 (-0.09 s); push 1.11 1:58.18 (+0.07 s, under the 0.1 s gate). The pace is a plateau at about 1:58.2. Next queue: ratio 2.0 with share 0.9, push 1.13, brake gain 0.25 (0.35 was 0.25 s slower, so the other direction is untested).

- **2026-12-02, fifth screening queue** (`screen5.jsonl`; base `s8`, three levers): the base ran slow this time (clean, 1:58.53; its four clean sessions are 1:58.16 to 1:58.53, mean 1:58.31). **`r9` (braking share ratio 2.0 2.4 0.9) is clean in both sessions at 1:58.24 and 1:58.17**: 0.33 s under this queue's base, but only about 0.10 s under the pooled `s8` mean, so the gain is at the edge of the rule and of the noise. Kept as the base (it passes the rule and costs nothing), with the caveat noted. Push 1.13: clean but 1:59.48, 0.95 s slower (the push is past its pace limit). Brake gain 0.25: failed with one off-track in the first session (closed; 0.30 stays). Next queue: ratio 2.2 with share 1.0 and push 1.11, both on `r9`.

- **2026-12-02, sixth screening queue** (`screen6.jsonl`; base `r9`): base clean at 1:58.22 (third clean `r9` session, 1:58.17 to 1:58.24, so `r9` is a reliable base). **Both candidates failed: ratio 2.2 with share 1.0 (`r11`) and push 1.11 (`k111`) each broke in the out lap at x -890, z 165, the same bend where lift 40 broke earlier.** Reliability suffers at this step, so the cycle turns to reliability: the out lap is the weak place, and its scale (0.97 since `p109`) is the lever left. Next queue: both candidates with `--outlap-scale 0.94`.

- **2026-12-02, seventh queue (stopped at the base)** (`screen7.jsonl`): the base `r9` **failed in lap 8 at the S before the hairpin** (x -486, z 10, depth 2.7 m): `r9` is 3 of 4 clean, so the out-lap test of `r11` and `k111` did not run. Trace: the plan speed at x -537 rose over the session (54.9 m/s in lap 5, 56.6 in lap 6, 58.0 in lap 7, 57.5 in lap 8) and the car entered the S at 49 m/s instead of 46 to 47; front grip at the S was 0.34 and the car was 10 m/s over the plan at the hairpin approach. Same signature as the earlier S failures: the late-session plan swing. The grip cap is not a pace lever (cap 1.05 and 1.0375 gave the same lap time), so the next step is to lower it: `r9g1037` (cap 1.0375) as the base and `r9g1025` (1.025) as the candidate.

- **2026-12-02, eighth queue (reliability, `screen8.jsonl`; base `r9g1037`, candidate `r9g1025`):** cap 1.0375 clean at 1:58.49 (a slow draw); **cap 1.025 clean in both sessions at 1:58.22 and 1:58.28**, the same pace as `r9` (1:58.17 to 1:58.24), so the lower cap costs no time and is the fix for the late-session plan swing at the S: `r9g1025` is the new base (2 of 2 clean; reliability still a small sample). The `r9` failure at lap 8 is not repeated. Next queue: the two faster steps that failed in the out lap (ratio 2.2 share 1.0, push 1.11) on the `g1025` base, with the out lap scale at 0.94.

- **2026-12-02, ninth queue** (`screen9.jsonl`; base `r9g1025`): base clean at 1:58.36, so `r9g1025` is 3 of 3 clean (1:58.22, 1:58.28, 1:58.36; mean 1:58.29) and is the clean base. **Ratio 2.2 with share 1.0 on it broke the out lap again at x -893, z 163 even with the out lap scale at 0.94** (the scale is not the cause: the braking ratio itself reaches the out lap), so the ratio stops at 2.0 and `r11` is closed. Push 1.11 with out lap scale 0.94: clean at 1:58.39 (-0.03 s), no gain. Next queue, three untried levers on `r9g1025`: ellipse hold 45, head-ahead 10, throttle hold 10.

- **2026-12-02, out lap as a special case (user rule):** the out lap has cold tyres and cold brakes, so an off-track there is not judged like an unclean flying lap and does not close a lever; it is the signal to give the out lap its own logic. The out lap already has its own scale (`--outlap-scale`) and lift (`--outlap-lift-speed`); new: `--outlap-brake-share-ratio R0 R1 SMIN` (the braking ratio for the out lap only, default off). The ratio 2.2 / share 1.0 step (`r11`), which broke the out lap at x -890, z 165, is therefore not closed: queue 11 tests `r9g1025r11ob` (timed laps at 2.2 / 1.0, out lap at 2.0 / 0.9). Push 1.11 does not reach the out lap (it has its own scale), so its no-gain result stands on pace.

- **2026-12-02, tenth queue** (`screen10.jsonl`; base `r9g1025`, three untried levers): base clean at 1:58.50 (the fourth clean `r9g1025` session: 1:58.22 to 1:58.50, mean 1:58.34). **No gain, all clean:** ellipse hold 45 1:58.35 then 1:58.56 (the second session, run because the first passed the gate, gave 0.05 s: noise); head-ahead 10 1:59.24 (-0.74 s); throttle hold 10 1:60.59, that is 2:00.59 (-2.09 s). Both of the last two are closed in these directions. Next: queue 11, ratio 2.2 / share 1.0 with the out lap kept at 2.0 / 0.9 (`r11ob`).

- **2026-12-03, eleventh queue** (`screen11.jsonl`; base `r9g1025`, candidate `r11ob`: timed laps at ratio 2.2 / share 1.0, out lap at 2.0 / 0.9): base clean at 1:58.43 (fifth clean `r9g1025` session, 1:58.22 to 1:58.50). **The out lap special case works: the out lap passed in both candidate sessions, where `r11` broke it at x -890, z 165 in every session.** Session 1 clean at 1:58.30 (gain 0.13 s); **session 2 failed in lap 8 at the S before the hairpin** (x -486, z 11), the late-session plan swing again. So the ratio 2.2 / 1.0 is not reliable for the timed laps (1 of 2) and its gain is at the noise limit: `r11` stays closed, now on flying-lap grounds, with the out lap handled. Next queue: held push 1.10, corner lift rate 1.5 and grip map limit 0.20 on `r9g1025`.

- **2026-12-03, twelfth queue** (`screen12.jsonl`; base `r9g1025`, three levers): base clean at 1:58.28 (sixth clean `r9g1025` session, 1:58.22 to 1:58.50, mean 1:58.34). **Held push 1.10 (`k110`) failed in lap 4 at the hairpin approach (x -510, z -13): a flying-lap failure, closed (push stays at 1.09).** **Corner lift rate 1.5 (`lr15`) failed in the out lap at x -894, z 161: by the out lap rule this is not a verdict on the lever;** new `--outlap-corner-lift-rate` keeps the out lap at its own rate, and queue 13 tests `lr15ob` (timed laps 1.5, out lap 1.0). Grip map limit 0.20 clean at 1:58.41 (-0.13 s): no gain.

- **2026-12-03, thirteenth queue (stopped at the base) and the out lap slip logic:** the base `r9g1025` failed in the **out lap** at x -895, z 159, its first out-lap failure in seven sessions. Trace of that out lap: it slid at x -707 to -721 (rear grip 0.13, front 0.29, yaw -40 deg/s), slid again at x -846 to -865 (front grip 0.61 then 0.42), and reached the bend at x -880 to -891 at 44 m/s with front grip 0.0 and a line error of 6.7 m. The planned speed is not lowered after the first slide: the out lap learns only from the maps. Per the out lap rule this is not a verdict on the base or on the lever; new logic: `--outlap-slip-scale F` multiplies the out lap's planned corner speeds by F each time a tyre's grip falls below 0.5 (at most once in 2 s), so an out lap that shows less grip than planned slows down for the rest of the lap. Queue 14: base `g1025os` (F = 0.96) and `g1025oslr15ob` (corner lift rate 1.5 for the timed laps, the out lap 1.0).

- **2026-12-03, fourteenth queue (stopped at the base) and what the out lap does at x -890:** the base `g1025os` (slip scale 0.96) also broke the out lap at x -894, z 162. The out laps of three sessions (`g1025` twice, `g1025os`) are almost the same: slide at x -723 (front grip 0.2 to 0.27, speed 25 m/s), then 44 m/s at x -826 and 43 m/s at x -865 with front grip 0.41 to 0.56, and 42 m/s at x -890 with front grip 0.0 (failed) or 0.52 (survived). **The timed laps pass the same bend at the same speed (42 to 43 m/s, plan 46 to 49 m/s at x -828) with front grip 0.5 to 0.9: the margin is thin in every lap and the cold front tyres tip the out lap.** The slip scale at 0.96 does not bind (the car is already under the plan: 43.9 against 48.9 m/s), so it is too small to matter; the next test is 0.85 (the first slide at x -704 to -723 then takes the plan at x -828 down to about 35 to 41 m/s). Queue 15: base `g1025os85`, candidate `g1025os85lr15ob`.

- **2026-12-03, fifteenth queue (stopped at the base):** `g1025os85` (slip scale 0.85) **timed out in lap 4** (the lap count was 3 laps behind the clock at 1271 s): the out lap crawled at 8 to 17 m/s from x 575 to x 47 with plan speeds of 8 to 12 m/s, which is the signature of the factor compounding. Cause: the slip test used the minimum over all four tyres, so rear-grip dips on kerbs (0.1 to 0.5) fired it again and again. The plan column at the S bend did not drop at 0.85 either (54.3 m/s at x -806, as before), so the logic is not yet shown to act where it was meant to. Fix: front tyres only, never below 0.8 of the plan, and a printed line at each event (`out lap slip: ...`) to see when it fires. Queue 16: base `g1025os90` (factor 0.9) and `g1025os90lr15ob`.

- **2026-12-03, sixteenth queue** (`screen16.jsonl`; base `g1025os90`, candidate `os90lr15ob`): **the out lap passed in both sessions** with the slip logic (factor 0.9, front tyres only, floor 0.8); `lap_drive.log` shows it firing three times in an out lap (front grip below 0.5 at x -704, -754 and -996, the plan factor 0.87, 0.79, 0.78). Flying means: base 1:58.57 (clean), `lr15ob` 1:58.66 (clean, -0.09 s): **corner lift rate 1.5 gives no gain** with the out lap handled, so the lever is closed on pace, not on reliability. `g1025os90` is the base (out lap handled; 1 of 1 clean, the earlier `g1025` flying record 6 of 6). Next queue: steering preview 0.20 (0.10 failed) and grip map back-off 0.04, both on `os90`.

- **2026-12-03, seventeenth queue** (`screen17.jsonl`; base `os90`, two levers, all five sessions clean, so the out lap slip logic is 4 of 4 clean out laps in the last two queues): base 1:58.37 (with the earlier 1:58.57: `os90` mean 1:58.47). **Grip map back-off 0.04 (`gd04`): 1:58.19 and 1:58.31, mean 1:58.25, a gain of 0.12 s against this queue's base and 0.22 s against the `os90` mean: faster by the 0.1 s rule, kept as the new base.** Steering preview 0.20 (`sp20`): 1:57.58 then 1:59.38, mean 1:58.48 (-0.11 s): the first session is the fastest flying mean of the project (0.8 s under the base) and the second 1.0 s slower than it, so the lever has large session-to-session swings; not kept, but worth a look at what the 1:57.58 session did right. Next queue: back-off 0.02 and preview 0.18, both on `gd04`.

- **2026-12-03, eighteenth queue** (`screen18.jsonl`; base `gd04`, two levers): **a step in pace.** Base `gd04` clean at 1:57.88 (the earlier two sessions were 1:58.19 and 1:58.31; its laps run 1:58.2 for the first four and 1:57.2 to 1:57.8 for the last four, the grip maps carried over from the earlier sessions). **Steering preview 0.18 (`sp18`): clean in both sessions at 1:57.41 and 1:57.63 (mean 1:57.52), 0.36 s under this queue's base and about 0.7 s under the `r9g1025` mean (1:58.3): faster by the 0.1 s rule, kept as the new base;** its late laps are 1:57.0 to 1:57.3 (best flying lap 1:57.0). Back-off 0.02 (`gd02`) failed in lap 7 at the S before the hairpin (x -512, z -18): a flying-lap failure, closed (the back-off stays at 0.04). Out lap: 3 of 3 clean again with the slip logic. Next queue: preview 0.21 and 0.24 on `sp18`.

- **2026-12-03, nineteenth queue** (`screen19.jsonl`; base `sp18`, two levers): base clean at 1:57.69 (third clean `sp18` session, 1:57.41 to 1:57.69, mean 1:57.58). **Steering preview 0.21 (`sp21`): clean in both sessions at 1:57.45 and 1:57.39 (mean 1:57.42), 0.27 s under this queue's base and 0.16 s under the pooled `sp18` mean: faster by the 0.1 s rule, kept as the new base;** its late laps reach 1:56.9 to 1:57.2 (best flying lap 1:56.9). Preview 0.24 (`sp24`) **broke the out lap** at x -888, z 177: by the out lap rule not a verdict on the lever. New `--outlap-st-preview-slow` keeps the out lap at its own preview; queue 20 tests preview 0.24 and 0.27 for the timed laps with the out lap kept at 0.21.

- **2026-12-03, twentieth queue** (`screen20.jsonl`; base `sp21`, preview 0.24 and 0.27 for the timed laps with the out lap kept at 0.21): base clean at 1:57.42 (third clean `sp21` session: 1:57.39, 1:57.45, 1:57.42). **The out lap passed in both candidate sessions**, so the out lap's own preview works. Both candidates clean but slower: preview 0.24 1:57.77 (-0.35 s), preview 0.27 1:57.72 (-0.30 s): **the preview peaks at 0.21** and the lever is closed there. Next queue: the steering loop itself, natural frequency 1.4 (default 1.2) and damping 0.9 (default 0.8), on `sp21`.

- **2026-12-03, twenty-first queue** (`screen21.jsonl`; base `sp21`, steering loop): base clean at 1:57.76 (slower than its earlier 1:57.42: session noise 0.3 s). Natural frequency 1.4 (`wn14`): clean in both sessions at 1:57.58 and 1:57.81 (mean 1:57.70), only 0.07 s under the base, below the 0.1 s rule: closed. Damping 0.9 (`z09`): first session clean at 1:57.54 (0.22 s under), the confirm session failed in lap 7 at the S before the 2570 m hairpin (x -552, z -71): a flying-lap failure, so the lever is closed (out lap passed). Next: another lever on `sp21`.

- **2026-12-03, twenty-second queue** (`screen22.jsonl`; base `sp21`, reliability step for the damping failure): base clean at 1:57.54 (fourth clean `sp21` session; pooled mean about 1:57.5). Damping 0.9 with the low-grip back-off (`z09lb`): clean at 1:57.98, 0.44 s slower, no gain. Natural frequency 1.4 with damping 0.9 (`wz`): failed in lap 7 at the S before the hairpin (x -543 to -509, z -50 to 9), the same place as `z09`. Damping 0.9 fails at that S in two of two confirm-type sessions, so it is closed; the steering loop (1.2 / 0.8) stays. Next: another lever on `sp21`.

- **2026-12-03, twenty-third queue** (`screen23.jsonl`; base `sp21`, grip map): base clean at 1:57.72 (fifth clean `sp21` session). Back-off 0.03 (`gd03`): clean at 1:57.65, 0.07 s under, below the 0.1 s gate: closed. Grip cap 1.03 (`g1030`): failed with one off-track at the bend x -894, z 160 to 174 in lap 3 (a flying lap, 15 s after the line, not the out lap); the cap stays at 1.025. The `sp21` base has now held five clean sessions at 1:57.4 to 1:57.8 and no lever of the last four queues beat it by 0.1 s: the plateau is about 1:57.5. Next: a lever on a different part of the lap.

- **2026-12-03, twenty-fourth queue** (`screen24.jsonl`; base `sp21`, steering look-ahead 5 m + N s of speed): base clean at 1:57.61 (sixth clean `sp21` session). N 1.1 (`la11`): failed with one off-track (the failure place was not kept: the paired output has no trace and the next session overwrote `lap_drive.log`; a later run should copy the log before the next session). N 1.3 (`la13`): clean at 1:57.97, 0.36 s slower. Look-ahead 1.2 stays; the lever is closed in both directions.

- **2026-12-03, twenty-fifth and twenty-sixth queues** (`screen25.out`, `screen26.jsonl`): **the `sp21` base failed for the first time** (queue 25 base, lap 2, off-track at x -888, z 177, the bend near 700 m; trace saved as `lap_drive_sp21_fail_q25.log`), so that queue stopped. Analysis of a clean session (`signals_20261203_103657.csv`, `gtr2-compare-laps.py` of its best lap against its other laps): the lap-to-lap spread is almost all at this bend (600 to 1000 m): laps 1 to 3, 7 and 8 lose 0.5 to 0.8 s, front grip falls to 0.00 there, and the plan speed is the highest (45 to 48 m/s); the fast laps 4 to 6 keep front grip at about 0.35 with the lowest plan (45.3 to 46.6). Queue 26 (base `bz85`, braking share 0.85 in the 450 to 700 m zone; candidate `bz70`, share 0.7): `bz85` clean at 1:58.10 (0.6 s slower than the `sp21` pool of 1:57.5), `bz70` failed with an off-track. Earlier braking in that zone costs more than it gives and does not make the bend safe: closed. The bend near x -888 is the weak point (out lap, cap 1.03, look-ahead 1.1 and this base failure all happen there); the open question is the plan speed at the bend after front grip is lost, not the braking before it. Work paused at the user's request (2026-12-03, 'not now').

- **2026-12-03, twenty-seventh queue** (`screen27.out`, `screen27b.jsonl`; base `sp21`, grip map back-off 0.06 and 0.08): the first run's base failed (lap 2, x -883, z 187; the second base failure in a row, so `sp21` is 2 failures in 9 sessions), and the queue stopped; this is the first trace kept by the new per-session `paired_*.drive.log`. Both failures were the first flying lap at the same bend. The learned map was last written at 06:28 and held bins 130 and 131 (the exit of the bend, waypoints 121 to 131) at the 0.6 floor and bin 116 at 0.602; **I set 130 and 131 to 0.947 by hand (backup `4imol_gt_maserati_mc12.json.pre-bend-repair.bak`, git-ignored) and re-ran: base clean at 1:57.33** (the best base mean so far, 0.2 s under the pooled 1:57.5; one session, a lead and not a proof). Back-off 0.06 (`gd06`) failed at the same bend (x -888, z 177, first flying lap), back-off 0.08 (`gd08`) clean at 1:57.76 (0.43 s slower): both closed. Open: a driver repair of floor-stuck bins (a bin at 0.6 for a long stretch that no loss re-confirms) and a bend-local plan response from the live front grip.

- **2026-12-03, twenty-eighth queue** (`screen28.jsonl`; base `sp21` on the repaired map, back-off 0.03 as a second sample): base clean at 1:57.31, **the second clean base session in a row on the repaired map (1:57.33, 1:57.31): the best base mean so far, and 0 failures in 2 against 2 in 2 before the repair.** `gd03` failed at the same bend (x -886, z 180, first flying lap), the third back-off variant to fail there (0.03, 0.06 and the base itself before the repair): the bend is marginal and the first flying lap decides it. The map still holds floor bins at 0.6 elsewhere (bins 146 to 153, 155, 156, 188 to 191, 34, 36); they are the next candidates for the same hand repair and for a driver option that lifts a floor-stuck bin to its neighbours' mean. Next: repair those, then a driver option, then the first-flying-lap cold-tyre margin at the bend.

- **2026-12-03, where the lap is lost against the AI benchmark** (`gtr2-compare-laps.py scripts/gtr2_ui/runs/ai_imola_mc12.csv` against the best lap of `signals_20261203_103657.csv`, 200 m stretches; AI physics are simplified, so only the shape counts; a pursuit run was not made, by the standing rule). The loss is +8.6 s over the compared stretches, and two stretches hold 3.6 s of it: **2600 m (+1.62 s: minimum 14.5 against 29.4 m/s) and 3000 m (+1.99 s: minimum 14.5 against 26.4 m/s)**. Next are 400 m (+0.63), 4000 m (+0.63), 2400 m (+0.58) and 600 m (+0.47). In the 3000 m hairpin (about 3080 to 3120 m of lap distance, laps 3 to 5) the plan speed there is 22 m/s while the car is at 14.4 to 14.9 m/s with front grip 0.0 (a full front slide): the car is below its own plan, so the plan is not what limits it; the front tyres scrub through the corner already at 34 m/s in the bins before it (front grip 0.7 to 0.9, then 0.2 to 0.4). The entry speed, not the plan at the minimum, is what costs the time: slower in (about 31 m/s at 3040 m), a front that keeps grip, and a faster exit should beat a long slide at 14.5 m/s. Candidates: a lower grip-map floor (`--gm-min 0.5` and 0.45, the floor 0.6 holds the plan too high where the front slides at the plan speed), and entry braking for that corner only.

- **2026-12-03, queues 29 and 31** (`screen29.out`, `screen31.out`; base `sp21` on the repaired map; new option `--lap1-slip-scale`): queue 29's base failed at the same bend (x -887, z 180), so on the repaired map the base is 2 clean and 1 failed (1:57.33, 1:57.31, fail), and all failures since the repair sit at this bend. `--lap1-slip-scale 0.93` (`l193`, the first flying lap's twin of the out lap slip logic: front grip below 0.5 lowers the lap's plan, floor 0.85) fired three times in lap 1 (x -699, -754, -849; plan 0.93, 0.86, 0.85) and lap 1 passed, but the car went off track in lap 2 at the same bend (x -888, z 177), so the failure is not tied to the first flying lap: the bend is a lottery in any lap (front grip falls to 0.0 there in about 5 of 8 laps of a clean session). The grip map answers each loss with a fixed 0.04 (`--gm-down`) and heals 0.04 per clean pass, so it oscillates. `--gm-sev` (default 0) scales the loss by how far the grip fell: next test, sev 2 and 4. `--lap1-slip-scale` stays as an option, off by default.

- **2026-12-03, queue 32** (`screen32.jsonl`; `sp21` with the grip map loss scaled by how far the grip fell, `--gm-sev`): `--gm-sev 2` (`sv2`) clean at 1:57.27, `--gm-sev 4` (`sv4`) clean at 1:57.43 (0.16 s slower than `sv2`). Both clean at the x -888 bend, where the base had failed in 4 of its last 6 sessions. `sv2` is the best mean so far (0.2 s under the pooled `sp21` 1:57.5), one session: a lead; a repeat comes next (queue 33).

- **2026-12-03, queue 33** (`screen33.jsonl`; repeat of queue 32): `sv2` clean again at 1:57.26 (**two of two clean, 1:57.27 and 1:57.26, 0.24 s under the pooled `sp21` mean of 1:57.5 and past the 0.1 s rule: `sv2` is the new base**), `sv4` failed at the same bend (x -886, z 182), so `--gm-sev 4` is closed and `--gm-sev 2` kept. The next levers run on `sv2`.

- **2026-12-03, queue 34** (`screen34.jsonl`; base `sv2`, grip map floor): base `sv2` clean at 1:57.75 (**third clean `sv2` session: 1:57.27, 1:57.26, 1:57.75, mean 1:57.43: 3 of 3 clean, but only 0.07 s under the `sp21` pool of 1:57.5, so `sv2` is a reliability gain at the x -888 bend, not yet a proven pace gain; the earlier note of 0.24 s was two lucky sessions**). Floor 0.5 (`gm50`): clean at 1:57.77, no gain (-0.02 s). Floor 0.45 (`gm45`): failed with an off-track: closed. The 3000 m hairpin loss is not recovered by a lower floor; it needs an entry-speed change for that corner (the entry is 31 to 34 m/s with the front already sliding).
