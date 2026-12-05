# Third driving model: `horizon` (plan, 2026-12-05)

Status: **planned**. Nothing below is implemented. Source: a text the user supplied on 2026-12-05 describing the current tooling as a
closed loop (launch and menus; sense, plan, act; learning maps; judging; experiments), with the request to make a third driving model
incorporating those ideas. Also read: `docs/session-handoff.md`, `docs/follower-redesign-plan.md`, `docs/driving-theory.md`.

## What "third" means

| Model | What it is | Role |
|---|---|---|
| `pursuit` (frozen reference) | aim-point follower | fixed yardstick; not run in the game (user rule) |
| `designed` (working base `...sv2gowo...`) | follower plus planner plus many limiters and maps, inside `gtr2-drive-lap.py` (about 340 options) | production baseline: 1:57.0, 14 of 14 clean 10-lap sessions |
| **`horizon` (new)** | one estimator, one grip budget, a short-horizon controller for steering and pedals together | the challenger |

The interpretation that the third model keeps the loop of the supplied text and rebuilds its driving core is mine.

## The ideas of the text, and what `horizon` does with each

| Stage | Today (`designed`) | `horizon` |
|---|---|---|
| Launch and menus | launcher, navigator, tours | **reused unchanged** |
| Sensing | telemetry read inside the loop; grip, sideslip, heading error | `estimator`: one state record per cycle (pose, speed, yaw rate, sideslip, per-wheel load and grip, accelerations), logged at full loop rate |
| Track model | AIW waypoints, smoothed and optimised line, one sideways offset | `corridor`: left and right usable limits per metre from the same geometry as the judge; the line is a result of planning, not an input |
| Planner | curvature and learned grip to a speed limit, backward braking pass | `planner`: speed and sideways offset together over the corridor, with the car's curvature-rate limit (steering slew and yaw lag) inside the optimisation, so it never plans a line the controller cannot hold |
| Follower and pedals | steering law with preview; pedals from speed error, then ABS, traction control, trail circle, throttle circle, corner lift | `controller`: over a 1.0 to 1.5 s horizon, choose steering and pedal sequences together; one friction budget replaces the stacked cornering/braking limiters; software wheel-slip control stays as the last layer |
| Learning | grip multiplier per 20 m bin (raise, back off), braking map per speed band, session push | `envelope`: per 20 m bin and speed band, an **estimate with uncertainty** of lateral, braking and drive capacity actually delivered; no raise/lower ratchet, no global push multiplier; plus lap-to-lap correction of the offset (iterative learning) |
| Judging | geometry track limits, impacts, live files, stop conditions | **reused unchanged** |
| Experiments | model registry, paired queue, 0.1 s gate | **reused unchanged**; `horizon` gets its own model names and learned-map file |

## Lessons the design must answer (measured on `designed`)

1. An aim offset in the second chicane bend changed the heading error by 5 to 6 degrees and hardly changed steering or path: a
   one-point aim law has little authority there. `horizon` commands a path over time instead.
2. The line optimiser knows nothing of what the follower can hold; a wider optimiser margin was 0.49 s slower. Line and tracking
   limits must be solved together.
3. Many limiters act on the same grip separately, and several tested caps gave nothing or left the road. One budget, one place.
4. The grip map needed special rules (no raise in the out lap; allow a raise when wide): both were adopted. The new estimator must
   carry these from the start: out-lap samples are marked cold, and "wide" is judged with load and remaining grip.
5. Offline tyre-model fitting stalled: yaw rate was explained at about 89 to 92 percent, sideslip and the rear limit were not, and
   the simulator never reproduced the game's spin. **`horizon` must not depend on a simulator to find the limit.** Its model covers
   only the ordinary range; the limit comes from measured capacity and live wheel signals.
6. Signal logs are about 8 rows a second (median 0.12 s) while the loop runs faster: too coarse for response fitting.

## Architecture

New package `scripts/gtr2_driving/horizon/`, standard library plus the pinned numpy:

- `estimator.py`: telemetry to state; filtered yaw rate, sideslip, slip signals; sample quality flags (cold, kerb, impact, off road).
- `corridor.py`: usable width per metre (reuses `trackmap`, `limits`, `usable`).
- `response.py`: yaw rate per steering command by speed, and steering and pedal lag, identified live; an uncertainty per speed band.
- `envelope.py`: capacity estimates; priors from the logs; updated per sample, trusted in proportion to the evidence.
- `planner.py`: speed profile and offset over the next several hundred metres; replanned a few times a second.
- `controller.py`: receding-horizon search (sampled sequences, numpy) with cost on progress, corridor margin, budget use and input change.
- `guard.py`: when the state leaves the model's range (slide, off road, stale telemetry), hand over to the existing recovery logic.

The driver loop talks to it through one call: `state in, (steer, throttle, brake, gear request, log fields) out`, behind
`--follower horizon`. Existing `pursuit` and `designed` paths are not changed; a parity test proves it.

## Rules it inherits

Simulation mode with no game assists; track limits by geometry; human-like inputs (the same steering rack model, slew and pedal
slew); no constants, floors or zones as a fix (priors must be replaced by live estimates, and the log says which is in use); live
logging every second and `--stop-after-offtracks`; times as m:ss.s.

## Steps and gates

Each step ends in a measured result. A failed gate stops the work there and is recorded. The numbers marked * are proposals to confirm.

| Step | Work | Game time | Gate |
|---|---|---|---|
| 0 | Interface, `--follower horizon` delegating to `designed`; full-rate state logging | one parity session | commands identical offline on a replayed state stream; clean session; loop period unchanged |
| 1 | `response.py` and a replay harness: predict position 0.5 and 1.0 s ahead from logged inputs, on sessions not used to fit | none after step 0's logs | median position error at 1.0 s under 1.0 m*, and clearly better than holding the current yaw rate |
| 2 | `envelope.py` offline on the logs | none | its capacity estimate is stable across sessions, and is low before the recorded slides and off-tracks more often than elsewhere |
| 3 | `planner.py` in shadow: plans while `designed` drives | one session | replan within its time budget; planned speeds do not exceed what clean laps delivered by more than 5 percent* without evidence |
| 4 | `controller.py` in shadow | one to two sessions | compute time 99th percentile under 10 ms*; no effect on the loop; large disagreements with `designed` explained |
| 5 | Controller steers, `designed` pedals and plan | screening | 10 flying laps, all clean |
| 6 | Controller steers and drives the pedals | screening plus repeats | clean in 3 of 3* sessions |
| 7 | Joint line and speed planning switched on (chicane first as the test case, not as a special rule) | screening | the user's rule: all clean and at least 0.1 s under the same-queue base |
| 8 | Envelope learning across sessions; promotion decision | paired queues | at least as reliable as the base over an equal number of sessions, and faster |

Until step 8 passes, `sv2gowo` stays the production base.

## Risks

- Python timing in the control loop (step 4 measures it before anything depends on it).
- The response model is only valid below the limit; a controller can steer confidently into the region it does not know. The corridor
  margin must grow with the model's uncertainty.
- Learning with uncertainty may need more laps than the ratchet maps to reach the same pace.
- The gain is not known in advance. Today's gap to the real pole (1:45.8) is about 11 s; nothing here proves how much of it a better
  controller recovers.

## Decisions for the user (defaults used if none are given)

1. Name `horizon` (default).
2. Human-like input limits stay as they are (default: yes).
3. New runtime dependency beyond numpy, for a faster solver (default: none).

## Corrections to the supplied text

It is a summary written earlier in this project and is partly dated or simplified: the grip map is per 20 m of lap distance, not per
waypoint; the braking map is per speed band; pedals are set in the driver loop, not by the follower module; its "today's example"
(throttle circle, `--yaw-rise-cut`) is old work, see `docs/session-handoff.md` for the current state.
