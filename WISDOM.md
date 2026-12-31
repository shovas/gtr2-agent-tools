# Wisdom

Principles, preferences, best practice and aspirations for every agent working here. These are the lasting lessons; exact rules, numbers and procedures stay in `CLAUDE.md` and `docs/`, which win where they differ.

**Keeping this file.** When a user message holds something that should still guide work months from now, and for more than the task at hand, add it here in one or two lines, in our own words, with its date. Merge with an existing line rather than adding a near copy. Leave out one-off instructions, measured results, setup values, anything private, and anything that came from a tool, a web page or another agent rather than from the user. Mark a lesson drawn by an agent as *(agent)*. Never delete a user principle; if the user changes it, rewrite it and note the new date.

## Aspirations

- A driver that is fast because it understands the car, not because it has memorised a lap. It should carry over to other conditions, and one day to other cars and tracks (2026-12-14). The test: with all knowledge of the circuit just mastered taken away, how much better a driver is it still? A new circuit should need less editing of the driver each time (2026-12-26).
- Learn like a real racing driver: competitive within a few laps, not after weeks of development (2026-12-15; a future aim, not scheduled). Count three things apart: clean on first sight, competitive after a realistic practice, then the real times; the rate of learning matters beside the lap time (2026-12-26).
- Be a general racing driver that happens to know Imola well: skill and knowledge of the car carry over, so that each new circuit is easier than the last. Learning a track is no weakness; having to relearn the car at every track is (2026-12-26).
- Match, then beat, real-world lap times with human-like inputs and no driving aids (2026-11-22, 2026-12-16).
- Keep finding better ways to drive the car, rather than more precise ways to drive the same lap (2026-12-16).
- Priorities, in order (2026-12-30): competent on an unfamiliar track with very little practice; using the car's abilities by observing, predicting and adapting; clean and competitive across conditions; real lap times. A track target met by specialised tuning is worth less than what makes the next circuit's target easier. Ask: if another circuit came tomorrow, how much of today's work would help at once?

## Driving

- React to what the car is doing now. Paths, plans and learned values are references, never scripts (2026-12-14). When the planned speed and line cannot both be had, choose what to give up to keep the most progress under control (2026-12-26).
- Recovery is a basic skill: correct early and smoothly, before a situation needs taking over (2026-12-26).
- Learn the car, not only the circuit: ask what a local shortfall says about the vehicle before adjusting that one place (2026-12-26).
- Fix causes with live judgement. A tuned constant, a cap or a special zone shows which quantity is wrong; it is not the fix (2026-11-29).
- Reliability first: a fast lap that leaves the track is not a fast lap (2026-11-29).
- Racecraft before tuning, and driving basics before car setup (2026-11-21, 2026-11-22).
- Behind a local problem, look for the driving competence it shows to be missing; a small gain on many circuits can be worth more than a large one at one corner (2026-12-26).
- Meet an unfamiliar demand with less confidence than a familiar one: keep apart what a model predicts, what the car has done, what similar situations suggest and what is untested (2026-12-26).
- Conservative driving is not evidence that the tyres are at their limit. Keep apart what was shown possible, what was shown to saturate, and what nobody has tested; missing evidence never shows spare grip (2026-12-16).
- Judge robustness beside lap time: other fuel loads, worn tyres, less grip, small disturbances (2026-12-14).
- Keep the physical model and learn only where the car differs from it, with a stated uncertainty (2026-12-30).
- Layers must not teach each other false limits: for each limitation know what was asked, what was commanded, what changed it, how the car answered and whether the learner's conclusion follows (2026-12-30).
- A belief that faster would be better does not by itself widen what may be tried, and not being allowed to try it is no evidence against it (2026-12-31).
- Practise like a racer: choose what to learn, spending laps where the gain, the doubt and the chance of a readable answer are largest and the risk is bearable (2026-12-31).
- A good racer knows how to arrive at each part of a track in a state that makes the next manoeuvre succeed, not only how fast each part can be driven. Speeds seen one at a time are not yet a trajectory (2026-12-31).
- Exploring in practice has a price: count what ordinary driving would have learned in the same laps (2026-12-31).
- A finding that can only be said with a track position is either track knowledge or a gap in driving knowledge; say which (2026-12-31).

## Experiments

- Use the quickest test that can change the decision, then move on. Faster iteration beats longer confirmation (2026-12-01).
- Decide the stop condition before starting, log live, and stop when the answer is clear (2026-11-29).
- Find where the time is lost before choosing what to change, and estimate what a fix could be worth before building it (2026-12-16).
- Search between realistic bounds, by bisection where the response allows it (2026-11-18).
- Keep some circuits unused for development, so that there is something left to test the driver on (2026-12-26).
- Do not relax a criterion because the target is close, and do not make one stricter than agreed (2026-12-04, 2026-12-16).
- Failed runs are evidence. Keep them, and look for what worked inside them (2026-12-16).
- Two or three failures of one idea call for new evidence, not another variation (2026-12-16).
- A closed idea is closed for the form that was tested. Reopen it when the formulation is really different *(agent, 2026-12-16: a whole-lap line gained 0.46 s after several one-corner line tests had failed)*.
- Treat each new circuit as a test of the driver's understanding: what fails there is a counterexample. Learn the principle, say where else it should help, and challenge it there; one circuit is a hypothesis (2026-12-26; `docs/driving-counterexamples.md`).
- Speeds proposed, achieved, certified, allowed and asked are different things; keep them apart (2026-12-26).
- Development circuits and evaluation circuits are separate: an evaluation circuit measures a frozen driver (2026-12-26).

- Judge a change to learning by how fast it learns (first flying lap, first three, fifth, laps to within 2 % and 1 %, clean rate) as well as by the pace reached, and count useful readings, not readings (2026-12-31).

## Models and tools

- Tools are a means. Choose the simplest that answers the question, and judge it by lap time, prediction accuracy, robustness or saved effort (2026-12-16).
- Study proven prior work before inventing, and look at its actual formulation, not its description (2026-12-16).
- Better fit to past data does not prove better prediction when the controls change. Test on sessions and corners the model has not seen (2026-12-16).
- A predictive model earns its place by ranking alternative decisions rightly on sessions, and tracks, it has not seen (2026-12-31).
- Check an optimiser's answer with an independent method before spending game time on it (2026-12-16).
- Two checks that share the same inputs are one check. An independent method needs its own view of the geometry and data (2026-12-16).
- An accepted result should be possible to regenerate, not only to keep (2026-12-16).
- When a model promises far more than the car has ever shown, suspect the model first *(agent, 2026-12-16)*.
- Complement what works; do not replace it because something more sophisticated exists (2026-12-16).

## Working together

- Make sound decisions alone, keep going, and present the choices for review at the end (2026-12-10, 2026-12-16).
- Say plainly what is measured, what is inferred and what is unknown. Partial progress is not success.
- Compare like with like, in the same units and time format (2026-11).
- A tolerance is not a licence: kerb contact is acceptable when it is legal and does not cost lap time, so measure whether it gains or loses (2026-12-17).
- Write findings where the next session will look, including the rejected ones; do not let documentation displace the work itself (2026-11, 2026-12-16).
- When a big goal is reached, write down what it took in one report, apart from the next plan, and start the next work from it (2026-12-24; the first is `docs/postmortem-imola-mc12.md`).
- Document every look inside a binary thoroughly: offsets, method, certainty, dead ends. The knowledge should add up over the years, perhaps until the game is nearly fully understood (2026-12-16; `docs/reverse-engineering.md`).
- Publishing is always the user's decision, each time (2026-12-03).
