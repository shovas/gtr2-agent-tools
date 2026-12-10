# Source: "Programming vehicles in games" (wassimulator blog), and what it means for us

Source: https://wassimulator.com/blog/programming-vehicles-in-games, by Wassim Alhajomar, dated 25 July 2025. It adapts a talk given at the Better Software Conference on 13 July 2025. **Examination depth: text complete.** The whole text was read on 2026-12-10, in two fetches that joined at character 39 932 and ended at the page footer. Figures, videos and the embedded demos were not seen.

## How authoritative it is for a simulation-tier driver like ours

**Short answer: a sound primer, not an authority.** Its concepts are correct and drawn from the standard literature. Its formulas are illustrative fits, not models to calibrate against. Nothing in it outranks the game's own files, our measurements, or the standard references it cites.

| Question | Evidence | Verdict |
|---|---|---|
| Who wrote it | The author describes themselves as a programmer, physician and maker. They shipped AV Racer, a 2D top-down racer whose handling they call faked, and are building a 3D engine. They follow motorsport and sim racing as an interest. No vehicle-dynamics training or industry simulation work is claimed | A capable practitioner and teacher, not a vehicle-dynamics specialist |
| Its intended level | Never called "simulation". The author says games are experiences, not physics engines. No game simulates everything, and each developer chooses what to fake. The aim is a car that "behaves like a car", with a base to extend. They admit their model "only scratches the surface" | Below a simulation-tier model in scope. It aims for believable handling, not reproduction of a specific car |
| Its sources | Milliken & Milliken, *Race Car Vehicle Dynamics*; S. K. Clark, *Mechanics of Pneumatic Tires*; Pacejka, *Tire and Vehicle Dynamics* (the Magic Formula); SAE J670 terminology; Calspan tyre test data (the combined envelope figure); named tyre models Pacejka-Sharp, Derated Fiala and Dugoff | The concepts trace to the field's standard references. **For depth, go to those books, not to this article.** Our reference folder already has Pacejka (`docs/driving-theory.md`) |
| What the author admits | Combined slip is "still" unsolved in their work. Their engine and wheel coupling is the best they had when writing. The torque curve was built by tinkering in Desmos, not fitted to data. Each tyre is one point, not a multi-zone patch. The drivetrain example's table and prose disagree (ratios 3.5 and 4.1 giving 9566 N against 4.2, 3.8 and about 9500 N) | Honest about its limits, and the limits are real |
| What a simulation tier needs that it leaves out | Tyre relaxation length (transient slip build-up): not mentioned. Weight transfer: named, not modelled. Suspension: a vertical spring only. Camber, toe, caster, anti-roll bars, dampers: future topics. Tyre temperature and wear, aerodynamics, differentials: future topics. Integrator choice and substepping for tyres and chassis: not discussed | Each of these matters in GTR 2's engine and to our failures: the slow trend over a stint (H.54 to H.56) is the kind of effect tyre wear and temperature produce |

**Where it is at our level or above:**
- **The physical picture of grip.** Grip as patch deformation, a continuum rather than a switch. Slip ratio and slip angle. Force rising to a peak and then falling. Load sensitivity. One shared force budget.
- **The driver's view of the grip boundary.** Trail braking is a gradual brake release as the steering goes in, keeping the car on the boundary without crossing it. This is what our trail release (`--optimum-trail-rate`) and friction-ellipse braking do.
- **The warning that faked handling hits a wall** once a racing driver tries it. This matches our experience with blanket fixes (memory note `no-blanket-fixes-live-judgement`).

**Where it is below our level:**
- The engine, tyre and chassis models themselves. Hand-tuned curves, a single contact point, combined slip done by proportional scaling, a rigid box. GTR 2's engine is far more detailed, and our planner reads the game's own `.hdc`, `.tbc` and engine files rather than fitted curves.
- Anything numeric. Its constants and its friction-ellipse shape are illustrative. Calspan's measured envelope is irregular and load-dependent, not an ellipse. That caution applies to our own `ellipse()` too: plan H D7 fitted a lateral limit of about 24 m/s2 from 3.3 million samples, a measured fit, but still an ellipse shape.

## Content (paraphrased, complete)

**Simulation loop.**
- For each vehicle, every step: engine, then each tyre, then the chassis, then integration, collision and contact resolution.

**Engine and drivetrain.**
- Torque passes through the gearbox and differential to the wheel. Example gear ratios: 2.50, 1.61, 1.10, 0.81, 0.68.
- The torque curve is a Gaussian-shaped fit, y = (a - b) exp(-(c (x - d))^2 / f^2) + b.
- Engine and driven wheel are two "chase the target" equations, stepped one after the other each frame:
  - engine: dR/dt = k0 T + k1 (R_from_wheel - R) - k2 R
  - wheel: dw/dt = k0 (w_from_engine - w) - k1 B - k2 w
- Iterating the pair a couple of times per frame couples them more tightly. The time step must be small against the gains, or the result overshoots. The approach is credited to Demetri Spanos.

**Tyres.**
- Slip ratio: SR = w/w0 - 1 (SAE J670) or w R_loaded / V - 1 (Calspan). The author notes the name is misleading: it measures deformation, not sliding.
- Slip angle: the angle between the wheel's heading and its velocity.
- Force against slip rises, peaks, then falls. Under braking it falls more gently than under traction, and a locked wheel still gives some force.
- Pacejka's Magic Formula, y = D sin(C atan(B x - E (B x - atan(B x)))), is used for both directions. Real fits need ten or more coefficients per force.
- Laterally, the front of the patch grips while the rear slides. Load sensitivity: grip grows with load, but less than in proportion.
- Understeer, oversteer and neutral steer come from the slip angles at each axle. They should emerge from the model rather than be scripted.

**Combined slip.**
- Coulomb form: F = sqrt(Fx^2 + Fy^2) <= mu Fz.
- Real tyres spend the budget unevenly. Calspan's measured envelope, with lines of constant slip angle and slip ratio, is irregular and load-dependent. Its example point: about 1400 lb lateral with 200 lb traction.
- The author's method: compute Fx and Fy separately; scale both down to an ellipse when they exceed it; reduce each curve's peak as the other slip grows.

**Driver's view.**
- G-force plots trace the boundary. Heavy braking is high longitudinal and low lateral; mid-corner is high lateral with almost no pedal; on exit the throttle rises as the steering unwinds.
- Trail braking lets the brake off as the steering goes in. Beyond the boundary the tyres slide fully and control is lost.

**Chassis.**
- Each tyre's force: F = Fs + k0 Ft + k1 Fl, where k0 and k1 are scaled by slip ratio and slip angle.
- The forces are applied to a rigid box and integrated with Newton's second law. Suspension is a vertical spring only.

**Next topics the author lists, not covered here:** suspension geometry, anti-roll bars and dampers, tyre expansion, temperature and wear, aerodynamics, differentials, ABS and ESP, and steering rate limits.

## Relevance to our goals

| Point in the source | Where it touches this project | Use |
|---|---|---|
| A shared force budget; trail braking as a gradual release as the steering goes in | `optimum`'s friction-ellipse braking (`longitudinal.ellipse`, `later_braking`); the trail release `--optimum-trail-rate` (H.54 onwards) | Confirms the design. A refinement to consider: tie the release to the steering or lateral load, not only to time (the author's description) |
| Hard braking in mid-corner destabilises; a locked wheel loses lateral grip | The H.54 to H.56 chicane offs (over-rotation after an early release) | Background for D6 |
| The measured envelope is irregular and load-dependent, not an ellipse | Plan H D7's ellipse fit (lateral 24 m/s2) | Check the fit's residuals by direction before trusting it near the limit, for example braking-while-turning against straight-line braking |
| G-force plot against the boundary | D6 chicane audit, D7 | Adopt: plot each corner's samples against the measured envelope |
| Load sensitivity; weight transfer changes grip | The planner's single grip level; card M (vehicle models) | A load-dependent grip term for M once M1 to M3 are fitted |
| Tyre temperature and wear exist but are out of its scope | The lap-8 trend (H.54 to H.56): the margin at the 1940 m corner shrinks over the stint | Points to measuring grip by lap (tyre wear and temperature in our logs) rather than lap-to-lap noise |
| Feedback terms need a time step small against their gains | Our loop work (EF1) and the pedal law's integral (H.55, H.56) | A general caution |

## Limits of this entry

- Figures, demos and the linked videos were not seen, including the Calspan and BeamNG tyre video.
- The judgement of authority rests on the article's own statements and its cited sources, not on an outside review of the author.
