# Source: "Programming vehicles in games" (wassimulator blog), and what it means for us

Source: https://wassimulator.com/blog/programming-vehicles-in-games, dated 25 July 2025, adapted from a talk at the Better Software Conference (13 July 2025). Read on 2026-12-10 through a fetch: the text was read verbatim up to the start of the section on combining longitudinal and lateral forces (about 40 of 48 thousand characters). The rest, the end of that section and the chassis integration, is known only from a model summary (marked **[summary]** below). Images, videos and interactive demos were not seen. **Examination depth: partial.**

**What kind of source it is:** a game developer's explanation of how to build a car model. The examples are their 2D game AV Racer, which faked its handling, and their later unnamed engine. It is not a description of GTR 2's physics, which is the isiMotor engine with its own tyre files. It is useful as a clear statement of the concepts our planner and models use, not as data about our car.

## Content (paraphrased)

**Simulation loop.**
- For each vehicle, every step: engine, then each tyre, then the chassis, then integration, collision and contact resolution.
- The subsystems are treated as black boxes with curves that can be tuned.

**Engine and drivetrain.**
- Torque passes through the gearbox and differential. Worked example: 200 Nm at 5000 rpm becomes about 9.5 kN at a 0.3 m wheel. The article's table and prose give different ratios, so its numbers are not exact.
- Example gear ratios: 2.50, 1.61, 1.10, 0.81, 0.68.
- The torque curve is the author's Gaussian-shaped fit, y = (a - b) exp(-(c (x - d))^2 / f^2) + b.
- Engine and driven wheel are two "chase the target" equations, stepped one after the other each frame:
  - engine: dR/dt = k0 T + k1 (R_expected_from_wheel - R) - k2 R
  - wheel: dw/dt = k0 (w_expected_from_engine - w) - k1 B - k2 w
- Iterating the pair a few times per frame couples them more tightly. The time step must be small against the gains, or the result overshoots.

**Tyres.**
- Grip comes from deformation of the contact patch, a continuum rather than a grip/slide switch. A non-zero slip ratio does not mean the tyre is sliding.
- Slip ratio: SR = w R_loaded / V - 1.
- Slip angle: the angle between the wheel's heading and its velocity.
- Force against slip rises, peaks, then falls. Under braking it falls more gently than under traction, and a locked wheel still gives some force.
- Pacejka's Magic Formula, y = D sin(C atan(B x - E (B x - atan(B x)))), is used per wheel for both the longitudinal and the lateral force.
- Load sensitivity: more vertical load gives more grip, but less than in proportion.
- Understeer, oversteer and neutral steer come from the slip angles at each axle. They should emerge from the tyre model and weight transfer, not be scripted.

**Combined slip.**
- One force budget is shared by the longitudinal and lateral directions.
- At a large slip angle little braking or drive force is left. Locked brakes leave almost no cornering grip.
- Hard braking in mid-corner can destabilise the car.
- **[summary]** The Coulomb form is Fx^2 + Fy^2 <= (mu Fz)^2. Measured envelopes are irregular and load-dependent; fits need ten or more coefficients per force. Named alternatives: Pacejka-Sharp, Derated Fiala, Dugoff. The author's own method computes Fx and Fy separately, then scales both down when their sum exceeds the limit. The author calls combined slip unsolved in their own work.

**Driver's view [summary].**
- A plot of lateral against longitudinal acceleration traces the grip boundary: heavy braking, then mid-corner, then throttle on exit.
- Trail braking moves along that boundary.

**Not covered:** steering geometry, aligning torque, suspension beyond a simple spring, aerodynamics, tyre temperature and wear, the differential, assists, and AI or driver inputs. The author lists most of these as future topics.

## Relevance to our goals

| Point in the source | Where it touches this project | Use |
|---|---|---|
| A shared force budget, with braking and cornering competing | `optimum`'s friction-ellipse braking work (`longitudinal.ellipse`, `later_braking`), plan H D7 (the measured envelope's lateral limit, about 24 m/s2) | Supports the design; nothing new to adopt |
| Hard braking in mid-corner destabilises; a locked wheel loses lateral grip | H.54 and H.55: the trail release (`--optimum-trail-rate`) adds brake while the car turns in. The lap-8 chicane offs show what happens when the brake comes off too early: the car rotates too far | A reason to scale the trail brake by the lateral load, not only to limit its release rate. A candidate if the integral reset (H.56) does not settle the chicane |
| Trail braking runs along the grip boundary (lateral against longitudinal acceleration) | A diagnostic for the D7 and D6 work: plot each corner's samples against the measured envelope | Adopt as a check on the chicane (D6): is the car inside or on the envelope when it over-rotates? |
| Grip as a continuum; non-zero slip is not sliding | The slip governor (`--optimum-slip 0.40`) and the driver's grip signals | Consistent with treating slip as a quantity to hold near its peak, not a binary limit |
| Load sensitivity | The planner's single grip level; weight transfer under braking loads the fronts | Card M (vehicle models): a load-dependent grip term is the natural next refinement once M1 to M3 are fitted |
| Understeer and oversteer emerge from axle slip angles | `horizon`'s slide work (the rear tyre curve's far end), plan H's tracking audits | Background; matches our finding that the rear curve's far end decides slides |
| Engine and wheel as coupled "chase" equations, a small step against the gains | Our 45 Hz and 100 Hz loop work (EF1), the speed integral (H.55: a term that kept growing) | A general caution: any feedback term needs bounded state and a step small against its gain. The H.55 integral had neither bound nor reset |
| Gear ratios and torque through the drivetrain | Plan H D2 (gear for the corner ahead uses the car's own `.hdc` and engine tables) | Nothing new: we read the game's real tables, not fitted curves |

## Limits

- Game-design guidance, not measurement. Its formulas are generic and its constants illustrative. Our car's numbers come from the game's files and our logs.
- The second half was read only as a summary, and the figures and demos not at all.
