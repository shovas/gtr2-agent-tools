# Features

What the tools offer, most interesting first. Technical detail is in [CAPABILITIES.md](CAPABILITIES.md), requirements in [DEPENDENCIES.md](DEPENDENCIES.md), the history in [CHANGES.md](CHANGES.md). Status is marked where a feature is not fully proven.

## Drive the game hands-free

- **Automatic laps with a virtual wheel** (needs vJoy): the car drives a full lap from the pits on the track's racing line, with human-like steering and pedal inputs, and reports lap time, track-limit and contact checks. Imola with the Maserati MC12 is tuned (best confirmed clean lap 1:52.66 from an earlier build; the committed setup's best clean lap in a 10-lap session is 1:59.9, and typical clean laps are about 2:00; the real-life target of about 1:50.8 is **not yet met**); every other layout is driven with defaults (all 34 layouts tested clean with the Maserati; other cars untested).
- **Honest driving conditions:** the driver runs in Simulation mode with every driving aid off, corner and pit-spot markers hidden, and never reads on-screen hints.
- **Self-improving driver** (experimental): it learns grip and corner speeds as it drives, recovers from spins and a stuck car, and tools measure the car's real braking, cornering and acceleration limits.
- **Gear and throttle handling** (experimental): one gear chooser on the road with a steady hold between shifts, first gear held off the road in sand and gravel, upshifts at the rev limiter in fast corners, rev-limited downshifts under braking, and a short throttle lift when the wheels lose grip under power at speed.
- **Third driving model `horizon`** (experimental): plans steering and pedals about 1.5 s ahead in a second process, on top of the main driver, which takes over when the car strays. It can drive from the pedals remembered on an earlier lap of the same session. In steering-only mode it finished three 6-lap sessions without leaving the track, about 1 s a lap slower than the main driver; its pedal mode is not reliable (Imola, Maserati).
- **Fourth driving model `optimum`** (partial, experimental; driven in the game since 2026-12-09: with `--optimum-path`, `--optimum-steer --optimum-ff 1.3 --optimum-slip 0.6` and its 0.875 speed plan it ran 1:56.5 against `designed`'s 1:58.2 in ABBA order with no off-track; pedals are still `designed`'s, phase 5 not started): a whole-lap minimum-time path through the full legal corridor, built from the game's car and track files and driven by feedforward steering and pedals. Built (plan G phase 2): the box and slope- or curvature-rate-constrained QP, the surface map from the track meshes' materials, the corridor, the car book (readers, aero, tyre law, g-g-v), stage A, the tracker and the braking speed law (tested on `horizon`'s plant), `gtr2-optimum-plan.py` (C0 calibration, rules 1 and 2, `--export` of the phase 3 files) and `gtr2-drive-lap.py --line-corridor` (experimental). Predicted offline: 6 s gain over the control at the same grip use, not yet proven. Design and plans: `docs/fourth-model-plan.md`, `docs/optimum-implementation-plan-7.md` (plan G, record; ledger `docs/optimum-plan-g-ledger.md`), `docs/optimum-implementation-plan-8.md` (plan H, the mission since 2026-12-09: first the verified defects (commands read by the pedal thread in the middle of a loop, the 45 Hz loop sleep, the tracker's per-sample heading steps, pedal order and timebase), then diagnose the 1:52.4 plateau from the logs, a measured car model, planned gears with rev-matched downshifts, threshold braking with a braking-feasibility guard, traction and steering models, each screened in the game one variable at a time; planned, not started), `docs/current-mission.md`.
- **Car identification from recorded laps** (experimental, not used by the driver): a model of the car is fitted from the signal logs and predicts where it will be one second ahead to about 0.3 m in ordinary driving on sessions it never saw; it does not yet foresee slides.

## Use the game without touching it

- **Menu navigator:** moves through the game's menus to the page you ask for, recognising pages from screenshots, with guards so it never starts, saves or deletes anything unless you allow it.
- **Full navigation test suite** (30 tours) to prove the tools still work after a change.
- **Weather forcing:** run a session in sunny, rainy or stormy conditions.

## Set up and protect your install

- **Guided setup** for a fresh clone: finds the game, asks for the profile and window size, sets the default environment (Simulation mode, no aids, markers off), creates the Python environment and a git baseline.
- **Safe launcher** that protects the shared `Documents\GTR2` folder, restores it afterwards and never lets two games run at once.
- **Window size tool** that sets and verifies the game's resolution.

## Diagnose

- **Crash-dump reader** that explains why the game crashed and keeps only the report.
- **Lap and session reports** (driving signals, sections, grip, vehicle envelope) for tuning.
- **Publishing check** that scans the repository for private data before anything is pushed.
- **Excursion report** for paired test batches (experimental): shows, per session, whether the car left the road and where, so a stall is never counted without its excursion record.
- **Safer, slightly faster Imola laps** (experimental): the learned grip map no longer rises during the out lap, and may rise on stretches run wide of the line when the grip allows; measured on Imola with the Maserati only.
- **Off-track measure and live grip responses** (experimental): the off-track report also gives seconds per event and how far beyond the line the car went; `--gm-limit/--gm-down` (grip map learns from off-tracks and slides) and `--corner-lift-rate` (throttle off when front grip is falling fast) cut off-tracks on Imola from 6.0 to 2.4 per session, but no session is clean yet. `--offroad-slip` (wheel-spin throttle governor off the road, `--offslip-clutch` for the clutch), `--anti-stall-assist` and `--sig-low` are opt-in and unproven; the off-road escape test still fails (planned).
- **Reliable designed-follower laps on Imola** (experimental): the designed follower drove 5 of 5 consecutive six-lap sessions with the Maserati without leaving the track or touching anything, at about 122.7 s a lap (the earlier reliable configuration: 11 of 11 at 126.4 s; the reference follower: about 118.5 to 121.7 s). Sessions start with no learned maps; one track and one car; a small sample. Test batches stop a failed session at its first off-track and log live, once per second.
- **Named driving models and a frozen pursuit reference** (experimental): test batches compare models by codename (`pursuit`, `designed`, ...) from one list, and the known-good pursuit driver is kept as a verified frozen copy, so work on one model cannot change what another is compared against.
- **Push policy as a git hook** (implemented): `.githooks/pre-push` blocks deletes, tags and force pushes, can require the user's single-use approval for the exact commit (`gtr2-push-approve.py`, off by default), and runs the offline tests, the privacy scanner and the changelog check, so the policy no longer depends on anyone's memory.
