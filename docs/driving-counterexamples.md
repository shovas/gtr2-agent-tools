# Counterexamples: where the driver's understanding failed

Lightweight aid (user's guidance, 2026-12-26): for each failure that matters, the assumption that failed, the evidence, the revised principle, and a different situation where the principle predicts a gain. Add a row when a circuit or a test contradicts the driver; keep it short. State: **held** (at one circuit only, unless said), **in test**, **open**.

| Assumption that failed | Evidence | Revised principle | Where else it predicts a gain | State |
|---|---|---|---|---|
| Testing braking distance to a corner's lowest point finds every downshift | Oschersleben 440 to 700 m taken in 5th, about 1 s (event 21): the lowest point of a flat stretch moved | A slow stretch counts from where it begins | Long constant-radius corners, any circuit | held (`--optimum-gear-flat`) |
| More than 2 m off the line is the danger | Barrier after the 1,380 m bend with only 1.5 to 2.2 m of road there | The danger is the road left, against what was had there before | Narrow exits protected; corners with wide margins not penalised | held (`--optimum-approach-room`) |
| Any path error means too fast | 3,200 m: 2.3 m inside on slow laps too; less speed turns tighter, so two rules ran each other down | Ask which way a signal points before lowering speed on it | Slow corners where the follower cuts (hairpins, chicanes) | held (`--optimum-learn-err-outside`) |
| What the learner asks is what the car drives | Spins after learners raised under a margin or ceiling (events 13, 15, 16) | Credit only what was exercised; a proposed speed is not a driven one | Any new limit (fuel, weather, damage margins) | held by R1, at the price below |
| A section held anywhere may not learn anywhere | 11 to 13 of 15 sections held on most laps; events differ by 0.5 s on what got raised | Tried: ceiling bounds the ask, proposals free. Failed: the ceiling only limits the rate, and grip read at a held speed stays spare. Next: a proposal at most one step above what was certified | Faster learning at every new circuit | open (change 10 failed) |
| The follower holds any line the car has grip for | 1,300 to 1,330 m: the car turns 12 to 16 % less than the line, drifts out in the fast tightening bend with front grip 0.73 to 0.87 | Open. Candidates: curvature anticipation, or speed given up when the predicted error meets the road edge | Any bend that tightens above 40 m/s | open |
| A speed once demonstrated stays good | Cold and worn tyres change it; cold margins were added by hand | A demonstrated speed carries its conditions | Race stints, weather, fuel | partial (`--optimum-cold-scale`) |
| After a disturbance another driver can take over | Events ending at the barrier after an off | Open. Recovery is part of driving | Every circuit | open |
| A rate limit with trouble detection is enough to raise speed safely | The front grip reading fell lap by lap before 7 of 8 practice off-tracks, median 4 laps ahead, and nothing read it | Watch grip against what the same place read before, and back off a step when it has fallen (0.15 in the replay) | A new circuit's first practice: the limit is approached with a warning, not found by leaving the road | open (replay only) |

The high-speed limit of the car book is neither confirmed nor refuted above 40 m/s: nothing has slid there (`plan-passport.md`, "The high-speed envelope").
