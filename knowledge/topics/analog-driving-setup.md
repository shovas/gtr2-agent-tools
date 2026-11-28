# Analog driving: setup, tuning, garage and pit exit

Source: `docs/analog-driving.md` (read 2026-11-28, lines 1 to 140 of 1065; the rest is pending in this pass). Sections are named by their headings.

## vJoy, inputs, modes (section "Analog driving via vJoy, lap tuning and garage exit", 2026-11-11)
- Fact: analog driving feeds a vJoy virtual joystick (vJoy 2.1.8). The committed profile binds steering X, accelerate Z below centre (code `(1, 6)`), brake Rx below centre (`(1, 8)`), shifts on buttons 1 and 2. Profile `Basic Controls` 0 (keyboard) or 2 (wheel, see below).
- Fact: a 100 Hz writer runs a rack model per axis (steering inertia 1.0, friction 1.0, stiction 1.5, wn 14). Purpose: inputs look human (the user's request).
- Fact: the lap runner sets the Simulation mode (`Difficulty Type="2"`) and manual shift, with spin recovery and opposite lock off. Steering Help, Brake Help, Stability Control, Auto Clutch and Invulnerability stay on, so lap times are not comparable with a game without the aids.

## Tuning results (same section)
- Fact (Imola, Murcielago, out lap from the pits, clean = under 0.5% off the road): keyboard 195.9 s; analog untuned 185.1 s; tuned 151.9 s (pass 5, with zones and offsets: cornering 13, braking 9, lookahead 5.0 + 1.2 v, steering scale 0.7, shift 7200 rpm, zones on).
- Fact: shift rpm stops at 7200 because of the Murcielago's rev limiter.
- Rejected: lookahead 1.0 and 1.4 (unclean); steering scale 0.6 and 0.8 (1.2% off road); cornering 13.5 (1.11% off road).
- Fact: the tuner (`scripts/gtr2-tune-lap.py`) runs a coordinate search with a fresh game launch per trial (about 3.5 min each).

## Garage exit (same section and "Garage exit generalised", 2026-11-12)
- Fact: a turn out of the box clipped the bay wall; the keyboard exit still hits the wall twice. The box path is analog-only (keyboard cannot make the ~11 m turn in the room). Not solved for keyboard.
- Fact: pit-stop waypoints do not line up with each garage. Default became `--box-pick heading` (drive straight along the car's heading, then merge), which cleared all five tested layouts with zero impacts.
- Fact: all 34 layouts run clean with the analog driver at default settings (2026-11-12) except Zhuhai 4 (0.55%); Zhuhai 4 then fixed with a line zone (`[1060,1180,0.85,-1.5]`).

## Focus loss (section "Focus loss pauses the sim completely", measured 2026-11-12)
- Fact: a window that takes focus stops the sim (rate 0.00), and it resumes when the window closes. A window started minimised without activation leaves the rate at 1.00. The profile key `Inactive Sleep Time` has no effect on this.
- Rule: anything the tools launch during a test must start minimised with no activation.

## Delay from DRIVE to first movement (2026-11-14)
- Fact: 9.2 s measured; shortened to 5.6 s (gear step 2.2 s to 1.0 s, a fixed 3 s settle replaced by a 0.6 s wait). The game's own monitor-to-cockpit change (about 3.2 s) remains and is not shortenable by the tools.

## Pit lane and exits (sections "Pit exit", "Pit lane exit from the track's XPITOUT object", "Anderstorp S crawls in 1st gear")
- Fact: the pit chain's last waypoint has a placeholder heading, which made the planner slow the car to about 5 m/s just outside the pits. Fixed (worth about 2.5 s).
- Fact: Anderstorp S: the pit chain is 1303 m (70% of the lap), and the driver never shifts on the pit chain, so it crawls in first gear. Open: allow rpm shifts on the chain; find a surface signal for leaving the pit lane; a geometric test is risky.
- Fact: the `.trk` exit object (`xpitout`) gives a lane end for 33 of 34 layouts; Anderstorp S's lane is about 60 waypoints, then a service road. Surface names do not mark the lane end.
- Open: the regression of the other pit exits after this change was interrupted (Estoril 3, Magny-Cours 4, Hockenheim GP, Zhuhai 4, Dubai 4, Donington 3 not rerun).

## Wheel selection and axes (section "Wheel selected in the game's control mappings", 2026-11-14)
- Fact: the game writes `Basic Controls="2"` and pedal bindings when a device is selected; `gtr2-select-wheel.py` applies the presets. The wheel profile uses a combined pedal axis (pedals on Y in the game's own layout), while the analog driver keeps separate Z and Rx.
- Fact: per-axis dead zone, sensitivity and centre settings apply to vJoy but the defaults are an identity, so nothing is gained by changing them.
- Fact: the stick and wheel devices differ in hand travel per axis unit (`--device wheel` limits steering speed to match a wheel). Pedal quantisation 8 bits (unverified figure for stock wheels).
- Result: full laps with the wheel input 8 of 9 clean; pit-lane exits 9 of 9.

## Garage walls from the track's own geometry (section "Wall-aware garage exit", 2026-11-14 and 2026-11-15)
- Fact: the garage walls are not in the AIW; they are collision meshes in the track's `.gtr` (MAS) archive, read by `gtr2_driving/mas.py`, `gmt.py`, `garage.py`, `boxplan.py`.
- Fact: `--box-yaw-bias auto` (default) plans the straight run from the walls; all 34 layouts pass with the Maserati (34 of 34) and Anderstorp 3 with all 24 cars.
- Fact: a vertical-dominant jolt at a garage mouth (Zhuhai 4, TVR) was an exit-speed effect (the straight run launched at 4 m/s; fix: `--box-straight-throttle` 0.15). Jolts inside the exit with vertical at least 0.3 of horizontal are logged BUMP, not impacts (the user's rule).
- Result: 72 of 72 garage exits (24 cars at random layouts, 3 each).
- Rejected: a kinematic model of the merge turn (no calibration data; removed). The merge turn is not covered by the planner.
