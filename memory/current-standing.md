# Current standing (Imola, Maserati MC12, Simulation mode, no aids)

**Passport, 2026-12-31, 17:55 (running next, the goal hook asks to go on):** the speed test as its own session after practice (`stint_screen.sh`, rule in the ledger), Oschersleben, about 3 h.

**Passport, 2026-12-31, 17:50 (standing):** a scan for two-outcome places (`coin_scan.py`) found the downshift case by itself and no second one; no in-bounds change left with evidence for the 0.34 s to 1:23.728. Told the user current plans are done (reboot reminder). Don't start a third line round, long practice, setup work or stages 4 to 6 without the user's word.

**Passport, 2026-12-31, 17:45 (tested):** Oschersleben safety check with `--optimum-gear-lat 18` passed (4 attempts, no off-track, mean best 1:24.20 against 1:24.19): **18 on both tracks** in attempt options from now on. Day's best stays 1:24.07.

**Passport, 2026-12-31, 16:40 (tested):** `--optimum-gear-lat 18` **passes** at Imola (1:48.78 against 1:49.03, 3.1 SE, 2nd at 2,600 m 12/12 against 6/12, all clean): use it in Imola attempts. Next, running: four Oschersleben attempts with it as the safety check (`gear_lat_osch.sh`), rule in the ledger; before that it is not used there.

**Passport, 2026-12-31, 14:28 (superseded):** Imola's two outcomes at 2,600 m explained (observed): the 3rd-to-2nd change is blocked when measured lateral tops `--optimum-gear-lat 15`; costs 0.3 to 0.44 s, and explains the carry attempts' apparent Imola gain. Screen 15 vs 18, `gear_lat_screen.sh`, 12 attempts ABBA, rule in the ledger.

**Passport, 2026-12-31, 14:10 (tested):** corner-time window rule **rejected** (Oschersleben attempts 1:25.42 against 1:24.19; windows joined 16 to 27 s of driving, so a slow moment took speed far away). Both anti-stacking rules are out; baseline stays 1.5 % climb. Nothing running. Next, from records: Imola 2,400-3,000 m, two outcomes from one entry speed.

**Passport, 2026-12-31, 12:10 (running next):** carry screen **rejected** (Oschersleben attempts +0.37 s; Imola passed, -0.27 s). Now `--optimum-approach-window 0.05` (a corner judged whole) with the 2 % climb, script `passport_scripts_20261229/window_screen.sh`, about 12:20 to 14:05; rule in the ledger.

**Passport, 2026-12-31, 11:40 (user guidance "Corners as Dynamically Connected Events"):** order: finish and interpret the approach-carry screen (no retuning first); test whether per-cell certification and export combine speeds never driven together (synthetic case and telemetry, defect not assumed); test whether the harness ranks past interventions rightly; a reachability or demonstrated-continuation prototype only if that supports it; then validate and transfer (learning curve on unseen or reserved tracks).

**Passport, 2026-12-31, 11:50 (tested on records and a made-up corner):** per-cell certification does combine speeds no lap drove together (Oschersleben 2,600 m: entry from late laps, way out from early ones; attempts lost 0.22 s). The carry rule misses it. A corner-time rule (`--optimum-approach-window 0.05`, patch in the session, applied after the running job) replays well; next: a screen. Harness ranks probe corners no better than "faster is quicker". Ledger.

**Passport, 2026-12-31, 10:30 (running next):** 2 % climb screen **rejected** (practice 2.2-2.4 s faster over laps 2-5; attempts spun at Imola, +0.27 s Osch). Cause (observed in records): a braking zone is certified by its own speed while the corner behind it gets slower. Mend `--optimum-approach-carry 0.04` built, tests pass; screen `carry_screen.sh` (2 % + carry), rule in the ledger.

**Passport, 2026-12-31, 08:00 (tested):** line rule on Imola **not adopted**: entry+apex 0.4 m inward, driven as asked (4.0 m shorter), best laps 1:48.94 against 1:48.92 as built (-0.5 SE, 16 clean attempts). The inward step stays a lead on Oschersleben only. Nothing running.
**Passport, 2026-12-31, 05:14 (running next):** line rule on the other track: Imola automatic line, entry+apex 0.4 m inward (`imola_book/shifts_inward_rule.json`); script `imola_inward.sh`, event `imola_inward`, 16 attempts, about 2.5 h; rule in the ledger. After it: judge, record, commit.

**Passport, 2026-12-31, 05:10 (tested):** practice speed test **not adopted**: its test laps cost the approach ceiling its climb (normal practice still climbs at lap 10), so the attempts were 1:24.42 with kept levels, 1:24.68 without, against 1:24.18 after a normal practice. Judge in-practice experiments against a normal practice. Lower-gear forecast crash fixed (0677b7e). The climb rate is the binding limit on a 10-lap practice.

**Passport, 2026-12-31, 02:45 (running next):** `--optimum-speed-test` built (practice tries each corner -/planned/+, `--optimum-speed-trim` applies it); event `osch_stest` (script `speed_test.sh`), 16 attempts, rule in the ledger.

**Passport, 2026-12-31, 02:30 (tested; offline estimate):** speed probe read: room at 445, 1,410, 1,625 m (0.04 to 0.07 s, braking not corner speed), 2,030 m over (0.07 s); ceiling held them and silenced the time learner. Reader's SEs understate (use randomisation). Next: an event-scoped three-level speed test in practice whose kept level applies after the ceiling; rule first, then one event.

**Passport, 2026-12-31, 00:20 (user guidance "Learning More From Every Lap"):** order: finish the speed probe; fix the approach-ceiling / time-learner conflict if it shows room (keep anti-windup; keep apart desired, shown and permitted speed; reference governor); practice as chosen experiments; test on both circuits; grip used against grip available; better automatic line from the two probes; Oschersleben gains only where they transfer. Report learning speed and useful readings. Brno stays untouched; acceptance unchanged.

**Passport, 2026-12-30, 23:42 (tested on logs; running next):** the time learner gets 3 to 4 % of its readings wherever the approach ceiling is on (holds void the pairs): it can lower a corner on a slide but almost never raise one. New `--optimum-speed-probe` to find each corner's room; block `osch_speed` (script `passport_scripts_20261229/probe_speed.sh`, seeds 301 to 307); rule in the ledger.

**Passport, 2026-12-30, 23:36 (tested, adopted):** second-round line (`shifts_round2_20261230.json`) replaces the first set: -0.075 s pooled (3.5 SE), 128 laps clean. The first event's loss at the last corner did not repeat. Best lap still **1:24.07** (target 1:23.728, 0.34 s). Stretch times resolve line changes far sharper than best laps do.

**Passport, 2026-12-30, 20:54 (running next):** line probe round 2, first event: B 0.055 s faster (1.8 SE), 64 laps clean: undecided. Extension block `osch_line_r2b` (same script), about 2.5 h; pooled 3 SE adopts, else drop (no third event).

**Passport, 2026-12-30, 18:12 (done, see above):** second line probe done (56 laps clean): seven places chosen, six at 0.8 m inside, 0.095 s if they add up. Confirming now: block `osch_line_r2` (script `passport_scripts_20261229/confirm_round2.sh`), practice and 16 attempts A B B A (A = shifts_three, B = shifts_round2), about 2.5 h; pass rule; rule in the ledger.

**Passport, 2026-12-30, 16:07 (offline, tested on logs):** yaw rate 0.3 s ahead: a 4-constant physics model carries across tracks; a learned linear residual does not; an online bank adds 1 to 2 %. No driver change from it. Ledger.

**Passport, 2026-12-30, 16:05 (done, see above):** second line probe from the adopted moves, block `osch_probe_r2` (script `passport_scripts_20261229/probe_line_round2.sh`): practice and seeds 201 to 207, about 16:20 to 18:35; choose with `--robust --on`, confirm line+9 against both; rule in the ledger.

**Passport, 2026-12-30, 16:01 (offline, tested on logs):** first practice laps lose their time to the speed asked (6.2 of 6.1 s on lap 1 at Oschersleben), climbing evenly; a cornering envelope from the other track predicts worse than the line's own speeds, so no better-start rule. Faster learning must come from evidence on the laps driven. Ledger, "Why the first practice laps are slow".

**Passport, 2026-12-30, 15:57 (tested, not adopted):** early throttle below 29 m/s at Oschersleben: best lap +0.042 s slower (3.1 SE, all at the 2,030 m exit; cause unknown), second lap -0.08 s, 32 laps clean; Imola was fine. Stays off. Nothing is driving. Next: offline work from the 2026-12-30 guidance (transferable prediction from physical variables).

**Passport, 2026-12-30, 14:19 (running next):** Imola test of early throttle below 29 m/s: second flying lap 0.18 s faster than plain early throttle (1.8 SE, just short of the 0.2 predicted), best lap +0.02, no corner taken back, 36 laps clean. Next block `osch_below` (script `passport_scripts_20261229/osch_below.sh`): early against early-below, four each, line shifts in both; rule in the ledger.

**Passport, 2026-12-30, 12:07 (running next):** Imola test of `--optimum-early-throttle-below 29` (block `imola_below`, script `passport_scripts_20261229/imola_below.sh`): plain m1 practice, q2 attempts off/early/early-below, four each, about 12:18 to 14:40; rule in the ledger. Then Oschersleben, early against early-below.

**Passport, 2026-12-30, 12:04 (tested, adopted):** nine 0.4 m line moves (`shifts_three_20261230.json`) in Passport attempts at Oschersleben: -0.111 s over two events (4.3 SE), 72 laps clean, best **1:24.07** (target 1:23.728). Offline: corner speed separates the corners that take early throttle back; `--optimum-early-throttle-below 29` to build and test, Imola first. Do not label attempts by their position: read each record's options.

**Passport, 2026-12-30, 09:22 (extension running next):** line confirmation undecided: nine shifts -0.114 s (2.0 SE), 40 laps clean, best 1:24.13 (not adopted). Second event `osch_line_confirm2` (script `confirm_line2.sh`, 8 attempts a side), about 09:33 to 12:10; rule in the ledger.

**Passport, 2026-12-30, 07:30 (confirming next):** probe done (40 laps used): 9 places chosen, 0.370 s summed, of it 0.241 the noisy 2030 m exit (inferred inflated by two slow laps). `--optimum-line-shift` also scaled speeds; fixed (shift file says `speeds: false`). Block `osch_line_confirm` (script `passport_scripts_20261229/confirm_line.sh`): line vs shifts, 5 attempts each, starts about 07:45, ends about 09:30; rule in the ledger.

**Passport, 2026-12-30, 05:45:** probe `osch_probe1` drove seeds 101 and 102 (leaving the second session failed in the menus, game left open; closed with `gtr2-nav.py exit`, game folder reverted). Seeds 103 to 107 in `osch_probe2` (`probe_line2.sh`), about 05:57 to 07:30.

**Passport, 2026-12-30, 04:46 (running next):** line probe `osch_probe1` (script `passport_scripts_20261229/probe_line.sh`): practice and 7 sessions of 8 laps, `--optimum-line-trial 101..107 --optimum-line-trial-three 0.4`; starts about 04:58, ends about 07:00. Fit: `gtr2-line-trial.py --three 0.4 --path line_kept2.npz --min-t 2.5 SEED:LOG ...`; design and prediction in the ledger.

**Passport, 2026-12-30, 04:37 (current plans finished):** no untried, evidence-backed change left for the 0.66 s to 1:23.728 (ledger, "What is left after the early-throttle learner"). Stages 4 to 6 on hold; nothing pushed. Scripts of the night's judging are in `scripts/gtr2_ui/runs/passport_scripts_20261229/`.

**Passport, 2026-12-30, 04:35 (adopted):** `--optimum-early-throttle 0.75` is in the Passport attempt settings (`docs/plan-passport.md`). Imola check passed by 0.004 s: +0.076 s on the best lap, +0.51 s on the first fast lap (learning cost), all clean; not used by the Imola drivers. Best lap under settings in force 1:24.39 (target 1:23.728). Open idea: the learner sees only eased throttle, so it misses losses under 0.2 s a pass and losses that show in speed only.

**Passport, 2026-12-30, 02:55 (early throttle confirmed; Imola check next):** `--optimum-early-throttle 0.75` confirmed at Oschersleben: -0.205 s (6.5 SE) and -0.299 s (8.8 SE), 20 attempts all clean. Not in the settings until the Imola check (rule 4): block `imola_early` (script `passport_scripts_20261229/check_early.sh`), q2 with and without, A B B A B A A B; rule in the ledger. Note: each practice draws its own random speed trials, so attempt times differ 0.25 s between events; compare only inside one event.

**Passport, 2026-12-30, 01:05 (screen tested; confirming run starting):** `--optimum-early-throttle 0.75` passed its screen: attempt bests -0.205 s, 6.5 SE, all 10 clean (block 20261229_231634); revokes corner regions 2, 5, 8 on the second flying lap, as replayed. Caveat: this event's arm without it was 0.15-0.25 s slower than earlier events'. Confirming block `osch_early2` (script `screen_early2.sh`, order reversed) starts about 01:17, ends about 03:00; adopt only if it agrees (>=0.03 s, 3 SE, all clean).

**Passport, 2026-12-29, 23:05 (running, untested):** block `osch_early1` (script `passport_scripts_20261229/screen_early.sh`): ten attempts, five each with and without `--optimum-early-throttle 0.75` (per-corner learner, learns in the attempt) on one practice; starts about 23:17, ends about 01:00; rule in the ledger.

**Passport, 2026-12-29, 23:00 (tested):** `--optimum-unwind-grip-inside 0.75` did not pass (-0.06 s at 1.1 SE; flying laps -0.09 s, all clean). Slow exits gained every lap, 2,030 m lost it back (drifts out after the early throttle). New best lap **1:24.30** (with the rule). Lesson: which corner takes early throttle shows in stretch times, not in the car's present state.

**Passport, 2026-12-29, 21:25 (running, untested):** block `osch_ugin1` (script `passport_scripts_20261229/screen_ugin.sh`): ten attempts, five each with and without `--optimum-unwind-grip-inside 0.75` on one practice; starts about 21:20, ends about 23:10; rule in the ledger.

**Passport, 2026-12-29, 21:05 (tested):** `--optimum-unwind-grip` 0.85 / 0.75 passed nothing (-0.17 s at 1.4 SE, -0.05 s): faster out of slow corners (every lap), slower in fast turns where the car already runs 1-2 m wide. Best stays **1:24.43**.

**Passport, 2026-12-29, 19:50 (running, untested):** block `osch_ug1` (script `passport_scripts_20261229/screen_ug.sh`): attempts with `--optimum-unwind-grip` 1.0, 0.85, 0.75, 0.75, 0.85, 1.0 on one practice; starts about 20:00, ends about 21:10; rule in the ledger. The unwind gate takes 4.4 s of full throttle a lap (easing 1.2).

**Passport, 2026-12-29, 19:30 (tested):** `--optimum-line-fix` REJECTED: 1:25.08 against 1:24.45 (all clean). Aiming inside where the car runs wide halved the error at ~1,410 m but doubled the slide-eased throttle; do not steer the exit offset away. Remaining events cancelled. Best stays **1:24.43**.

**Passport, 2026-12-29, 18:42 (superseded):** three events started (`--optimum-line-fix 0.6`, control, option; `osch_line1`, `osch_ctl7`, `osch_line2`, script `passport_scripts_20261229/linev.sh`), end about 21:15; prediction and rule in the ledger ("Aiming inside where the car runs wide"). Cause (measured offline): tracker leaves a sideslip offset, 1.5-1.8 m outside at ~1,410 and ~3,040 m, so the wide lift fires.

**Passport, 2026-12-29, 18:25 (offline, inferred):** today's plan items are finished. Per-stretch bests of 560 clean laps add to 84.10, so 1:23.728 needs new speed, not steadier laps. Untried candidates to pick from: less-used front grip mid-corner (reading mostly 0.8-0.9), braking capability probe at Oschersleben, slide-easing shape. Event scripts copied to `scripts/gtr2_ui/runs/passport_scripts_20261229/` (untracked).

**Passport, 2026-12-29, 18:20 (tested):** best lap now **1:24.43** (control event, unchanged settings). `--optimum-approach-lift 0.15` REJECTED: 84.73 and 84.63 against 84.45, all clean. It did cut the eased throttle (1.37 to 1.17 s a lap) and laps got slower, so eased seconds are NOT recoverable time; corner ceilings at control level are on the flat part, and 3,215 m is sensitive (-2.6 % cost 0.12 s). Do not build more step-back rules on eased throttle.

**Passport, 2026-12-29, 16:00 (tested):** `--optimum-sustained-target 0.68` REJECTED (84.61, 84.52 against 84.50). The section-factor explanation of the 0.95 loss was WRONG. Cause (observed, both repeats): higher corner ceilings at 2,030 and 2,655 m, then rear slides on the exits that the throttle easing cut; the learner does not count rear slides under power. Attempt lap time goes with seconds of throttle cut (r 0.96, 108 laps). Testing `--optimum-approach-lift 0.15` (option, control, option).

**Passport, 2026-12-29, 13:15 (tested):** `--optimum-approach-retry` REJECTED: attempts 84.57 and 84.52 against 84.52 (five control events), all laps clean. Holds are not what costs time at ten laps. Running: `--optimum-sustained-target 0.68` (option, control, option).

**Passport, 2026-12-29, 11:30 (observed, replayed):** why 0.95 lost: the 250 m section factors froze lower (same six sections in both events), because the section learner stops raising at a grip reading of 0.72 and a faster start reaches it sooner; no way back. Running: `--optimum-approach-retry` events. Next candidate: `--optimum-sustained-target` below 0.72 in practice.

**Passport, 2026-12-29, 10:25 (tested):** practice starting at 0.95 of the plan REJECTED: attempts 0.4 to 0.6 s slower in both events (all laps clean). Keep 0.93. Best stays **1:24.47**.

**Passport, 2026-12-29, 07:55 (tested):** best now **1:24.47**; `--optimum-wide 1.5` in attempts 0.07 s slower (dropped); 3-lap light-fuel run refused by the fuel guard at 11 L (not measured). Testing practice start 0.95.

**Passport, 2026-12-29, 06:55 (tested):** the low-reading warning does NOT carry over to the automatic Imola line (1:49.07, 1:48.97 vs control 1:48.91, all clean): keep it at Oschersleben only.

**Passport, 2026-12-29, 04:05 (tested):** `--optimum-approach-grip-under 0.65` ADOPTED in Oschersleben practice (with `--optimum-approach-grip 0.15`): two events 0.20 s faster than five controls (5 SE), all clean, best **1:24.50** (quali rung 1:23.728, pole 1:23.543). Next levers: the learner not counting a lift for a sliding rear (matters for longer practice); downshift guard at Imola's automatic-line chicane.

**Passport, 2026-12-29, 01:30 (tested):** after the 0.007 step-over: 15-lap practice 0.5 s slower (slides at 2050/2650 m the learner does not count), room-aware wide lift no gain, `--optimum-approach-grip 0.25` rejected (second practice spun, warnings earn their keep; a warning that also needs a low absolute reading is the untested refinement). Recovery now also triggers on position (car stuck 8 min jittering at 1 m/s). Best 1:24.61.

**Passport, 2026-12-28, 19:30 (tested):** `--optimum-approach-driven-over 0.007` adopted in Oschersleben attempts: 0.11 s faster over two events (4.8 SE, 40 laps clean), best **1:24.61** (quali rung 1:23.728). 0.015 gives less. A third line round measured nothing faster. On the automatic Imola line no gain (+0.05 s over two events): the raised speed tips one chicane from 2nd to 3rd (downshift lateral guard, 15 m/s2; replay agrees on 16/16 laps). Next: does a 15-lap practice give faster attempts (ceilings still rising on lap 10).

**Research, 2026-12-28, 15:45 (tested):** `--low-step 0.2` (a step under 0.2 m is not a wall) on the automatic Imola line: chicane 0.76 s faster, lap only 0.06 s (1:48.76 against 1:48.83; this practice learned less elsewhere), all laps clean, one event. Off by default. Under the user's /goal (work autonomously, no decision questions) the work goes on to Oschersleben: parked qualifying options, then a third line round.

**Research, 2026-12-28, 13:30 (tested):** automatic Imola line fitted to the driver's measured error (`--driven-error`, margin 0.7): attempts 1:48.95 / 1:49.43 against 1:48.83 mean, one practice off at 2595 m: not adopted; the error does not carry over where the line changes. Untested lead: the builder treats the chicane's apex kerb block as a wall (2.1 s of the 4.3 s gap to the champion is there). `docs/research-portfolio.md`.

**Passport, 2026-12-28, noon (tested):** sideslip steering (`--optimum-track-sideslip`, ff 1.6) follows the line better (0.65 m against 0.94) and is 0.5 s slower: rejected; `line_kept2` is co-adapted to the old steering. Current settings unchanged. Research portfolio and next steps: `docs/research-portfolio.md`.

**Passport, 2026-12-28, later:** the user reinstated change 14 (`--optimum-gear-to-brake 0.012`) in ATTEMPTS only (full settings in `docs/plan-passport.md`). Protocol best at Oschersleben now **1:24.81** (1.08 s from the quali rung, 1:23.728).

**Passport, 2026-12-28 09:00 (tested):** Imola check of change 14 done (14 attempts a version): +0.05 s by the stated rule (passes), +0.12 on clean attempts only; same gears on timed laps. Two change-14 attempts ended on cold laps, so "every attempt clean" read strictly fails it. **Waiting for the user: in or out.** Out meanwhile. Next possible work: the out-lap's late braking at Imola's first corner (6 of 28 attempts lost).

**Passport, 2026-12-28 morning (tested):** the user's OK given ("Run all three"). Mended line: 0.27 s slower, not adopted. Second line round: **adopted, `line_kept2.npz`, attempts 1:25.09 / 1:25.16** (two candidate off-tracks on inside-cuts, 900 and 2,725 m, not foreseen by the tracking model). Change 14 on that line: -0.25 s over two events (best 1:24.81); Imola check running (6 then up to 14 attempts a version).

**Passport, 2026-12-28 later (offline):** change 14's rejection is inconclusive (identical-settings SD 0.083 s at Imola, 0.058 s Oschersleben; event C commands equal). The accepted line has a curvature defect (old distances; up to 17 %); `--respace` mends it, not driven. Speed-plan export: no case. Tracking-error model flagged the candidate's one off place (n=1). Waiting for the user's OK: drive the respaced line, screen a second line round, settle change 14 (`docs/plan-passport.md`, "The achievable trajectory").

**Passport, 2026-12-28 (tested):** stage 3 done: Oschersleben's line is now `line_kept.npz` (new line in 5 of 10 sections, picked from measured section times by `gtr2-line-build.py --new`): 1.13 s a lap, attempts clean at 1:25.42, 50 L practice lap 1:25.50; rung 2 (1:25.683) reached, next 1:23.728. Lessons: a line from the car book alone, never optimised against the measured car, has far more to give than Imola's had; a session's learned factors belong to one path, so each line needs its own practice. Stages 4-6 held.

**Passport, 2026-12-27 night (tested):** change 14 (`--optimum-gear-to-brake`) WITHDRAWN from the protocol: the rule-4 Imola check did not clear it (amended set +0.15 s over two events; 14 alone +0.09 s against a 0.08 limit, though it changed no gear on the timed laps of that event). Cold scaling alone passed (-0.24 s). User may reinstate (costs 0.6 s at Oschersleben). Stage 3 (the line) opened by the user, to start after this check.

**Passport, 2026-12-27 evening (tested):** changes 13 (`--optimum-approach-recheck`, practice) and 14 (`--optimum-gear-to-brake 0.012`, practice and attempts) adopted for Passport after six clean events. Oschersleben best attempts 1:25.81 (was 1:26.36), practice on 50 L 1:26.32; `q2` mean 1:25.86, `m1` 1:25.95. Imola fresh line `q2` 1:48.83, `m1` 1:49.27. Next rung 1:25.683 (race best lap of #33). Imola's mature champion not driven with them. Change 15 (bigger approach step where the last pass had room, `--optimum-approach-faster`) REJECTED: off-track on lap 3 of its first practice; the offline screen had looked only at the same cell, not at where the speed goes. C3: the old driver with the stuck-speed mend is still 0.16 to 0.25 s faster on the fresh Imola line, clean. Change 14's first form (threshold 0.08, braking from a 1 m/s dip) failed one event: a threshold chosen offline must be checked against the gears the driver takes now.

**Passport after stage 2 (2026-12-26, afternoon; tested):** change 7 (one limit on the speed finally asked) went off at the 1380 m bend in event 21; change 8 (`--optimum-approach-room 0.5 0.4`: less than 0.5 m of room, 0.4 m less than before, is trouble) passed events 22 to 24, three clean ten-lap practices and twelve clean attempts, best 1:27.17 (mark 1:25.2). Attempts need `--optimum-gear-flat 1.5` (without it 5th stayed in through a slow corner, about 1 s). Unwind option (`--optimum-unwind-ahead 1.0`) about 0.1 s a lap faster over six screens, Imola check passed: adopted for Passport attempts. Imola after today's changes: 10 clean practice laps, q2 on 28 L best 1:45.01. Change 9 (`--optimum-learn-err-outside`, in practice and attempts) passed events 25 to 27: best attempts 1:26.54, 1:26.76, 1:26.97 (mark 1:25.2); adopted for Passport. Change 10 (`--optimum-holdback-release`, event 28) FAILED: released section factors ran to 1.19, offs in practice (460 m) and attempt (2055 m); R1 stays. Change 11 (grip warning, event 29, with change 10): practice clean, best 1:26.28; attempts went off asking one ceiling step over what practice drove. Not adopted. **Changes 10 to 12 together passed events 30 to 32** (2026-12-27): best attempts 1:26.36, 1:26.48, 1:26.44, adopted for Passport (practice: `--optimum-holdback-release --optimum-approach-grip 0.15` with the earlier ones; attempts add `--optimum-approach-driven`). 2026-12-27 audit of events 28 to 32: section proposals 10 to 13 % over anything asked (idle learner); no stitched-lap fault; "demonstrated" = asked within 3 % (car 1.4 % under median). Imola old-vs-new on a fresh line done 2026-12-27: new safer (no failed run; old stuck on the pre-fix 18.1 m/s cap) but 0.44 s (q2) and 1.0 s (m1) slower; causes: ceiling from 0.93 too slow in 10 laps, chicane region held, gear forecast under threshold. Same day, offline (nothing built): the chicane is held by a 2.1 m path error that slowing did not change; 36 to 49 % of corner cells end practice held, the rest mostly run out of passes; the gear forecast is capped by a plan saved on the first flying lap (the "0.5 s at two corners" is withdrawn: 0.28 s at one). Candidates await the user's OK (plan Passport, "Generalizing without giving up pace"). The high-speed limit above 40 m/s is unobserved; the 1380 m shortfall is path following, not grip (plan Passport).

**Passport stage 2 (2026-12-25, evening; tested):** Oschersleben attempts clean, best 1:26.65 (mark 1:25.2); practice finished in 4 of 13 events, mostly stuck at the barrier after the 1380 m bend. All five rule changes used; the fifth (cold-tyre margin in practice) failed in event 13 and is not adopted, the first four passed the Imola check. Stage 2 is CLOSED (user, 2026-12-25): the driver does not yet travel. Stages 3 to 6 on hold; "practice works up from below" (`--optimum-approach`) was built and FAILED its test (events 15, 16: learners raised a corner while the ceiling held it; spin on lap 10). Update 2026-12-26 (tested): that fix (6b) was agreed and retested, 2 of 3 practices completed (events 17 to 19), then event 20 completed with R1 merged; all four went off at the 1380 m bend on lap 9 or 10 because a returned slide cut and a raise stack in one lap (section factor +3.5 to +9 %). R1 to R5 of the review are done (R3: no warning signal is reliable; R4: Imola never tested grip above 47 m/s; unwind-ahead screened 0.12 to 0.17 s faster in two sessions, not adopted). Open, not agreed: a limit on the rise per lap. No driving or rule change without the user's OK. Details: `docs/plan-passport-ledger.md`, "Where stage 2 stands".

Updated 2026-12-24, 12:30. **The plan is now Passport (`docs/plan-passport.md`: other tracks, then other cars), in execution since 2026-12-25 (user: "Execute new plan"); record in `docs/plan-passport-ledger.md`.** Plan M is archived; its lessons are in `docs/postmortem-imola-mc12.md`; what follows is where it left Imola
(`docs/plan-m-lever-ledger.md`, "Where plan M stopped").

- Goals of plan M: a record qualifying lap under **1:44.527**, and the pole (1:45.593) on demand, with race pace kept. **Qualifying is judged by the best clean lap of a fresh
  attempt (user), so the pole is beaten** (1:45.417 and 1:45.334).
- **[T]** **Qualifying driver since 2026-12-24, 09:44: `optimum-q2`** (practice plain `optimum-m1`, then its options in qualifying). Proof on three practices, best laps of six attempts each on 15 L:
  1:44.930 against 1:45.340 for `optimum-q1`, every attempt of both under the pole, none missed.
- **[T]** Before it, for one night: `optimum-q1`. Proof on three practices, best laps of six attempts each on 15 L:
  1:45.282 against 1:45.630 for `optimum-m1`, the pole beaten 6 of 6 (one more attempt stalled in the garage) against 2 of 6.
- **[T]** Before it, and still the driver of every practice: `optimum-m1` (L.86 + learn-high 1.20, gear stay 1.3, per-corner time learner). Three events: mean flying lap 1:45.528,
  1:45.767, 1:45.666 (mean 1:45.653) against 1:45.957 for five controls (4.2 standard errors), all clean.
  Over all seven matched events so far (2026-12-23, one with a lap-1 track limit) the mean is **1:45.731**, standard deviation 0.12 s: 0.14 s short of the pole.
- **[T]** Best lap on the game's timer: **1:44.527** (20261224_095334 lap 3, the third challenger on 15 L). The old milestone *pole pace* (the average under the pole) is dropped.
- **[T]** Race driver: `optimum-m1-race` since 2026-12-23 (`optimum-m1` + `--optimum-cold-scale`): 10 laps on 50 L, laps 2 to 10 mean 1:45.934 against
  L.86's 1:46.344 in the same queue, best 1:45.822, no track limit (one run each). Before it, plain `optimum-m1` was 0.31 s faster on a 10-lap race run (1:46.001 against 1:46.313) with one track limit on lap 1.
- **[T]** That breach is a cold-tyre first-lap slide ([time-learner.md](time-learner.md)); L.86 slides as much at 50 L without leaving the track.
- **[T]** (2026-12-23) `--optimum-cold-scale` passed its qualifying event (lap 1 slip 6 degrees, clean, mean 1:45.529, best 1:45.334, unmatched)
  and the race run.
- **[T]** (2026-12-23) Learning histories done (plan 13). Their link between the seed spread and the planned time the multipliers take off (r 0.95, 5 events)
  did not hold on the seven matched events (r 0.2). With the section factors included it is 0.92 with the best lap over eleven events: events differ by what practice
  hands over, and a late practice incident costs up to 0.65 s (plan 13, "First steps of the rapid plan").
- **[T]** (2026-12-23) The bold step (change a, first form) is not adopted (plan 13). Plain `optimum-m1` had one more lap-1 track limit in qualifying
  (20261223_082027): the cold slide the warmth scale removes.
- **[T]** (2026-12-23) Asked speed: the car's apex speed follows at 470, 660, 3140, 4525 m and not at 1175, 1480, 2095, 3885 m, where time still
  moves (`scripts/gtr2-asked-speed.py`). **[T]** At 1480 and
  3885 m the unwind throttle gate holds the apex 2 m/s under plan: the multiplier there already moves only the approach (plan 13).
- **[T]** (2026-12-23) Four learner pairs instead of three (`--optimum-time-learn-from 2`): not adopted, 0.077 s paired gain at 0.7 standard errors
  (two event pairs: 0.036 s slower, 0.189 s faster), so the test stopped by its rule (plan 13).
- **[T]** (2026-12-23) The learner package (factors held within a pair, 1.5 % probe, two steps on agreement) passed its practice screens but is worth
  only about 0.04 s: options off by default, no matched events.
- **[T]** (2026-12-23, two practices) **Challenger, now `optimum-q1`** = `optimum-m1` + `--optimum-gear-stay-drive --optimum-gear-corner-predict 0.008 --optimum-brake-keep-lat 0.7
  --optimum-brake-keep-learned --optimum-brake-keep-turn 20` in qualifying. First practice (without the last option) 1:45.167 and 1:45.134 against 1:46.034 and
  1:45.828; second 1:45.049 and 1:45.188 against 1:45.704 and 1:45.424 (1:45.357, 1:45.452 without the last option).
- **[T]** (2026-12-24, one practice) **Third challenger** = `optimum-q2` + `--optimum-wide-back 0.01`: 1:44.731 and 1:44.527 against 1:44.948 and 1:44.773. `--optimum-finish-from 2` is added to it against the slides at the 3140 m exit.
- **Stopped by the user (2026-12-24, 12:10), open:** the third challenger's two practices and proof; the lesson of a practice incident (one attempt each: 1:45.358 with the rule, 1:45.523 without, undecided). Done earlier: judge the warmth test by best laps; rank lost time and measure the noise at each place from laps on file; build the lap switch, session list, report and
  ledger; then the first block ("Plan now").
- Driving records exported through 2026-12-24, 12:01, the last run (`scripts/gtr2-records.py`); matched events with `scripts/gtr2-event-queue.py`.

- 2026-12-31, 20:53 [tested] Speed test as its own session, first event at Oschersleben: attempts with kept levels 0.49 s faster (20 SE), 64 laps clean, best 1:23.87 (after a test session beyond practice; not protocol). Second event running next with a third arm, a blanket --optimum-speed-margin 0.015 (stint_screen2.sh, about 3.3 h).

- 2027-01-01, 00:10 [tested] Speed test second event: B passes (pooled 0.35 s, 8.3 SE; not protocol, costs a session). C = --optimum-speed-margin 0.015 (no test) 0.23 s faster than A (2.6 SE), test choices add nothing over it; lap 1:23.672 (under #33's 1:23.728, in an event that also held a test session). Running next: plain_c.sh (practice + A C C A x4), about 2.5 h; rule in the ledger. Then the Imola check if adopted.
- 2027-01-01, 00:46 [tested/inferred] Guidance "predictive competence" done offline (ledger, last two sections): margin pays at 445 and 1615 m, slides at 3230 m; practice holds 275/425/1600/3200 m on grip warnings every time; per-phase factors beat one factor held out, tyre temperature adds nothing; wear channel reads 1.0. Candidate not built: margin with take-back after the plain event. Next: judge plain_c, Imola check.

- 2027-01-01, 02:57 [tested] Plain margin event: C 0.19 s faster; pooled with the earlier C event 0.213 s, 3.2 SE, no off-track: --optimum-speed-margin 0.015 ADOPTED in Oschersleben attempts. Laps 1:23.683 and 1:23.699 beat #33 qualifying 1:23.728 under protocol conditions. Best-lap gain only (laps 2-4 not faster). Running next: Imola check check_margin.sh (ledger has the rule; fail = withdraw).

- 2027-01-01, 04:30 [tested] Margin FAILED the Imola check (C +0.195 s, SE 0.076; 4/4 C attempts off on first flying lap at ~510 m) and is WITHDRAWN. Margin = unfinished learning, not driver skill; do not retry variants that only tune it. 1:23.683 counts only as with a non-protocol setting; protocol best stays 1:24.07. Next: check_trim.sh (speed test at Imola, rule in ledger).

- 2027-01-01, 06:08 [tested] Speed test PASSES Imola (kept levels -0.156 s, 2.1 SE, all clean; margin had lost +0.195 s): choosing by measurement travels, blanket speed does not. Not in protocol: needs the user's word that an 8-lap test session counts as preparation. Open decisions for the user: that, and stage 5 (closed track). Nothing running.

- 2027-01-01, 06:12 [untested] Running: third line probe at Oschersleben (probe_line_round3.sh, seeds 301-307, on shifts_round2); rule in the ledger ("Third line probe"). Stages 4-6 stay on hold; latest user brief sequence is done.

- 2027-01-01, 08:06 [untested] Third line probe chose 8 moves (0.092 s if additive), shifts_round3_20270101.json; confirmation confirm_round3.sh running (A = adopted round2, B = round3; rule in ledger).

- 2027-01-01, 08:20 [tested/inferred] Speed tests as teacher (ledger): corner effects repeat at Oschersleben (r 0.53), Imola single session near noise; no context model beats the training mean held out, none beats doing nothing across tracks; circuit and learner type are confounded. Next after confirm_round3: maturity.sh (I M M I at Imola, rule in ledger). No fourth line-probe round.
- 2027-01-01, 09:26 [decision] User: proceed with recommendations (driver frozen, speed test optional outside protocol, no more line rounds; reserved track not released) and drive the context learner. After the line confirmation (~10:40): context_and_maturity.sh (M1 with context attempts, then I1, I2, M2; ~5 h). Rules in ledger.
- 2027-01-01, 10:40 [tested] Round 3 line moves adopted (B - A = -0.161 s, 5.0 SE, 64 laps clean); best 1:24.01; driver frozen with them. Practice now logs `approach state:` (why each cell's ceiling stands). context_and_maturity.sh running (block mat_M1 first; ~4 h).
- 2027-01-01, 12:40 [tested] Context learner's first drive (mat_M1): chose 660 and 4005 m slower, applied; B - A = -0.39 s, 1.0 SE (-0.02 without a spoiled A attempt): no detectable effect; predictions on M1 probes no better than "no effect" (0.081 vs 0.072 +1.5 %). Final after mat_M2. Maturity events I1, I2, M2 running (~14:45). Gotcha: `add attempt` without `--laps` gives 3 laps.
- 2027-01-01, 12:41 [observed] mat_I1/I2 drove NOTHING (event mode refuses practice < 10 laps). M2 running; then add an opt-in for short practice in gtr2-explore.py/gtr2-block.py (not while a job runs) and drive I1, I2. Order M M I I.
- 2027-01-01, 13:36 [untested] Running: maturity_short.sh (I1 seeds 401 402, I2 403 404; 5-lap practice with --short-practice). M1, M2 done. Then maturity_judge.py and context_score.py mat_M1 mat_M2 per the ledger.
- 2027-01-01, 15:08 [tested] Maturity experiment: by the rule refuted, narrowly (immature +1.5 % -0.003 s, mature -0.043, 1.5 SE apart); context learner worse than "no effect" in prediction, no lap effect. Recommendation in the ledger: stay frozen, keep 10-lap practice, go to Brno (stage 5) without stage 4 ONLY on the user's word. Nothing running.
- 2027-01-01, 15:22 [untested] Brno stays closed (own decision under the goal). Built --optimum-settle-yaw (off by default; replay 18/50 spins vs 9). Running: settle_yaw_screen.sh (Imola A/B cost screen, rule in ledger).
- 2027-01-01, 16:45 [tested] --optimum-settle-yaw 0.5 live cost screen passes (B - A = -0.01 s, SE 0.04, B 9/9 laps clean; y-2-B lost its out-lap before the guard ever acted). Off by default; adoption is the user's call. Spin prevention untested. Brno unseen. Nothing running.
- 2027-01-01, 16:47 [untested] Running: passport_scripts_20261229/pole_attempt.sh (frozen driver + optional speed test on the round 3 line, Oschersleben; 16 attempts, rule in ledger), ~3 h. Judge from pole_attempt.out -> block_*.jsonl.done.
- 2027-01-01, 19:35 [tested] pole_attempt.sh done: B (speed test levels) 1:23.873 mean, best 1:23.821 (outside protocol), -0.39 s vs A (SE 0.05), 64 laps clean. Next: a second test round around the kept levels (off by default), then an event for it.
- 2027-01-01, 19:35 [untested] Running: passport_scripts_20261229/pole_round2.sh (speed test twice, ~3 h; rule in ledger). CHECK test2 printed 'second round: around ...'. Output pole_round2.out -> block_*.jsonl.done.
- 2027-01-01, 22:35 [tested] Second speed-test round: B - A = -0.23 s (SE 0.11), best 1:23.862, no new best (stays 1:23.821 outside protocol). More test rounds unlikely to reach 1:23.543. Nothing running. Beware: `grep ... $(empty list)` hangs on stdin.
- 2027-01-01, 22:37 [untested] Running: pole_events.sh (three events, own practice + speed test + 6 attempts; ~4.5 h). Outputs pole_event1-3.out -> block_*.jsonl.done. Rule in ledger.
- 2027-01-02, 00:55 [tested on records] Research guidance done offline (ledger, "From optimal references to adaptive driving"): moves pay by path length, speed part decides; car cuts inside its line at apexes; response ~1:1 so no response model or controller-informed planner; per-corner intermediates not predictable; rear slip + rate is the best spin warning on replay. Brno recommendation and predictions written. Keep CPU light while driving (corpus replay raised late control samples 0.2 -> 0.8 %).
- 2027-01-02, 02:45 [tested] pole_events.sh done: best 1:23.795 of 18 attempts (outside protocol; not 1:23.728). Events differ mostly by speed-test picks (observational), practice speeds agree within 0.3 %. Nothing running. Brno waits for the user.
- 2027-01-02, 02:55 [tested on records] More speed-test laps not supported (left-out session score flat, weak check); fixed a spoiled-lap defect in speedtest.judge; out-lap spins 8/8 warned by rear slip+rate. Nothing running; Brno waits for the user.
- 2027-01-02, 02:56 [untested] Running: passport_scripts_20261229/pole_two_rounds.sh (up to 3 two-round speed-test events, ~2 h each; rule in ledger). Outputs pole_two1-3.out -> block_*.jsonl.done. Keep CPU light.
- 2027-01-02, 06:59 [tested] pole_two_rounds.sh done after 2 events: 1:23.630 at Oschersleben (outside protocol; qualifying 1:23.728 reached, pole 1:23.543 not). Second test round replicates (-0.13 s, SE 0.02).
- 2027-01-02, 06:59 [untested] Running: passport_scripts_20261229/pole_three_rounds.sh (up to 3 three-round events for the pole, ~2.3 h each; rule in ledger). Outputs pole_three1-3.out -> block_*.jsonl.done.
