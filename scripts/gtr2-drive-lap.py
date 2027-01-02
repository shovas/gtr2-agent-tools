"""Drive the car round a lap with the keyboard, steering from the track's own waypoint file and the game's telemetry.

Purpose: complete a timed lap hands-free (Time Trial has no Autopilot), so file saves can be tested. Uses only the standard library today (adding dependencies is fine: pin them in scripts/requirements.txt, see CLAUDE.md).
Usage:   python scripts/gtr2-drive-lap.py --aiw GameData/Locations/Dubai/4Dubai.AIW [--fast] [--laps-crossed 2] [--total 900] [--dry-run]
Example: python scripts/gtr2-drive-lap.py --aiw GameData/Locations/Dubai/4Dubai.AIW --fast

Preconditions (nothing here starts the game or presses menus): the game runs windowed and in front, a Time Trial / Open Practice
session is loaded and DRIVE has been pressed (the car is in its garage box), and the profile binds the DRIVING keys to the keyboard
(A throttle, Z brake, comma/period steer, Alt shift up, Right Alt shift down, Q clutch) with manual gearbox. The plugin
Plugins/rFactorSharedMemoryMap.dll supplies the telemetry (position, heading, speed, gear, rpm, lap counter).

The control loop is the one proven in an earlier harness (pure pursuit on the AIW racing line, corner speeds from the
bends ahead, throttle and brake duty cycles from the speed error, gears from engine rpm), rewritten here without numpy, PIL or its
test harness. Its parameter presets (--fast: 60 m/s top speed, cornering 7.5 m/s^2, braking 6.0, up to 6th gear) were tuned there
for the Donington/Dubai layouts; nothing here has been tuned independently. Keyboard input only goes to the foreground window if it
is the game (title starts with "GTR2"); if the focus is lost the run aborts and releases the keys.
Stops when the lap counter has advanced --laps-crossed times (default 2: start timing, finish the lap), when the car has not moved
for 8 s, or after --total seconds.
"""
import argparse
import collections
import ctypes
import json
import math
import os
import subprocess
import sys
import threading
from types import SimpleNamespace
import time
from ctypes import wintypes
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "gtr2_driving"))
import limits  # noqa: E402
import pitzones  # noqa: E402
import cargears  # noqa: E402
import drivetrain  # noqa: E402
import racingline  # noqa: E402
import follower  # noqa: E402
from inputs import Follower, RackModel  # noqa: E402
import horizon  # noqa: E402
import tracks  # noqa: E402  (plan Passport: the car's settings on any track)
import fuelbudget  # noqa: E402  (plan 12 section 59: one more lap at the line?)
import runrecord  # noqa: E402  (one record per run: options, code version, events, fuel, laps)
import wear as gamewear  # noqa: E402  (tyre wear and fuel from the game's memory, read only; plan I S0)
from stuck import StuckWatch  # noqa: E402  (--recover: a car that goes nowhere)
from horizon import choose, fulllog, provoke, shadow  # noqa: E402
import telemetry  # noqa: E402
import cpumon  # noqa: E402
import vjoy  # noqa: E402
import trackmap  # noqa: E402
from telecheck import failing, hit_kind  # noqa: E402

user32 = ctypes.windll.user32
KEYEVENTF_EXTENDEDKEY, KEYEVENTF_KEYUP, KEYEVENTF_SCANCODE = 0x1, 0x2, 0x8
LAP_ALT = {}      # --optimum-lap-alt: the switch of a touch session (gtr2_driving/optimum/lapalt.py)
SCANCODES = {"ignition": 0x14, "starter": 0x15, "a": 0x1E, "z": 0x2C, "q": 0x10, "comma": 0x33, "period": 0x34, "alt": 0x38, "ralt": (0x38, True), "space": 0x39}
OFF_ROAD = ("GRAS", "GRV", "SAND", "DIRT", "MUD", "GRAV")


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD),
                ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]


class _U(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT), ("pad", ctypes.c_byte * 32)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("u", _U)]


state = {"run": True, "aborted": ""}


def game_in_front():
    h = user32.GetForegroundWindow()
    buf = ctypes.create_unicode_buffer(64)
    user32.GetWindowTextW(h, buf, 64)
    return buf.value.startswith("GTR2")


def press_key(name, hold=60):
    """Press and release one key (hardware scancode) while the game window is in front; abort the whole run otherwise."""
    if not state["run"]:
        return
    if not game_in_front():
        state["run"] = False
        state["aborted"] = "the game window lost the focus"
        return
    code = SCANCODES[name]
    ext = False
    if isinstance(code, tuple):
        code, ext = code
    flags = KEYEVENTF_SCANCODE | (KEYEVENTF_EXTENDEDKEY if ext else 0)
    # Wait `hold` ms after the key-UP as well: every pulse is half down, half up. The
    # controller's duty cycles and steering gains were tuned with that, so a key that is released at once would steer and
    # accelerate twice as hard (first runs here overshot the turn out of the box by 70 degrees).
    for f, wait in ((flags, hold / 1000.0), (flags | KEYEVENTF_KEYUP, hold / 1000.0)):
        i = INPUT(type=1)
        i.u.ki = KEYBDINPUT(0, code, f, 0, None)
        user32.SendInput(1, ctypes.byref(i), ctypes.sizeof(INPUT))
        time.sleep(wait)


def wrap(a):
    return (a + 180.0) % 360.0 - 180.0


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--input", choices=("keyboard", "analog"), default="keyboard",
                    help="keyboard: key pulses (default). analog: vJoy virtual joystick axes (steering X, throttle Z, brake Rx, shifts on "
                         "buttons 1/2); needs the analog profile bindings, see CLAUDE.md")
    ap.add_argument("--analog-steer", type=float, default=0.6, help="analog only: scale the steering command (0.6 passed at Imola; 1.0 and 0.3 failed in the garage box)")
    ap.add_argument("--analog-throttle", type=float, nargs=6, default=[0.6, 0.7, 0.85, 1.0, 1.0, 1.0], metavar="G",
                    help="analog only: throttle ceiling in gears 1 to 6 (full throttle in a low gear spins the car); also eased by "
                         "up to --analog-steer-ease of itself at full steering")
    ap.add_argument("--device", choices=("stick", "wheel"), default="stick", help="analog only: which hardware the vJoy axes stand for. stick: a joystick/gamepad, full steering range under one hand (the tuned default, unchanged). wheel: a rim turned through --wheel-degrees lock to lock, so the hand needs more travel per unit of axis (the steering speed limit becomes --wheel-hand-dps divided by half the range) and the axis is quantised to --wheel-bits")
    ap.add_argument("--wheel-degrees", type=float, default=900.0, help="wheel device: wheel rotation lock to lock in degrees (G27: 900)")
    ap.add_argument("--wheel-hand-dps", type=float, default=1000.0, help="wheel device: fastest hand rotation of the rim, degrees per second (a quick sawing hand is about 1000)")
    ap.add_argument("--wheel-bits", type=int, default=14, help="wheel device: steering axis resolution in bits (14 for a G27 in its native mode, from memory, not verified; vJoy itself has 15)")
    ap.add_argument("--wheel-pedal-bits", type=int, default=8, help="wheel device: throttle/brake/clutch pedal resolution in bits (stock G25/G27 potentiometer pedals: about 8 per community sources, not verified; a Leo Bodnar adapter gives 10, Hall sensor mods 12)")
    ap.add_argument("--analog-slew", type=float, default=3.0, help="analog only: top steering speed in full-lock units per second; 0 = no smoothing (the control loop runs at about 40 Hz measured 2026-11-17; a 100 Hz writer ramps between its commands)")
    ap.add_argument("--analog-accel", type=float, default=20.0, help="analog only: steering acceleration limit, units/s^2 (ramp up to speed, ramp down onto the new position)")
    ap.add_argument("--throttle-hold", type=float, default=0.0, help="throttle hold: no throttle while the heading error is above this many degrees (0 = off) and the yaw rate above --throttle-hold-yaw (candidate from docs/designed-follower-640m-stall.md, 2026-11-28; not yet tested in game)")
    ap.add_argument("--throttle-hold-yaw", type=float, default=20.0, help="throttle hold: yaw rate in degrees a second above which the hold applies (with --throttle-hold)")
    ap.add_argument("--yr-kh", type=float, default=0.05, help="yawrate follower only: heading-error gain on the curvature command (follower.yawrate; stable setting per docs/designed-follower-640m-stall.md)")
    ap.add_argument("--yr-kl", type=float, default=0.001, help="yawrate follower only: lateral-error gain on the curvature command (0.002 is unstable at kh 0.05)")
    ap.add_argument("--analog-inertia", type=float, default=1.0, help="analog only: steering rack/hand inertia (resists slowing down and reversing: the wheel carries on; 2.0 = twice as heavy, slower response). 0 = use the plain acceleration-limited follower instead of the rack model")
    ap.add_argument("--analog-friction", type=float, default=1.0, help="analog only: steering rack sliding friction, units/s^2 (drains speed while moving)")
    ap.add_argument("--analog-stiction", type=float, default=1.5, help="analog only: steering breakaway friction, units/s^2 (a push smaller than this does not start the wheel moving; resists accelerating from rest)")
    ap.add_argument("--analog-wn", type=float, default=14.0, help="analog only: rack model natural frequency at inertia 1, rad/s (damping ratio 0.9)")
    ap.add_argument("--analog-throttle-model", type=float, nargs=4, default=[0.7, 0.5, 0.8, 20.0], metavar=("INERTIA", "FRICTION", "STICTION", "WN"),
                    help="analog only: throttle pedal, same model as the steering ones (light, springy foot); INERTIA 0 = plain follower")
    ap.add_argument("--analog-brake-model", type=float, nargs=4, default=[1.2, 1.0, 1.5, 18.0], metavar=("INERTIA", "FRICTION", "STICTION", "WN"),
                    help="analog only: brake pedal (heavier and stiffer than the throttle); INERTIA 0 = plain follower")
    ap.add_argument("--analog-pedal-slew", type=float, default=5.0, help="analog only: top throttle/brake speed, units/s; 0 = off")
    ap.add_argument("--analog-pedal-accel", type=float, default=40.0, help="analog only: throttle/brake acceleration limit, units/s^2")
    ap.add_argument("--analog-steer-ease", type=float, default=0.4)
    ap.add_argument("--optimum-pedal-dt", type=float, default=0.0, help="plan H F1/F4: 0 = the pedal law's integral advances 10 ms per loop (the base); RATE > 0 = it advances the measured step times RATE (0.455 keeps the base's per-second behaviour of its 22 ms loop at any loop rate, for EF1; 1.0 is the design rate, EF4)")
    ap.add_argument("--optimum-track-interp", action="store_true", help="plan H F2: the tracker projects the car onto the path segment and interpolates heading, curvature and the preview point by arc length (without it the heading error steps 0.09 rad per 5 m path point in slow corners)")
    ap.add_argument("--optimum-gear-ahead", action="store_true", help="plan H C2a: from the braking zone of each corner, change down one gear at a time towards the gear for the plan's next speed minimum (the most thrust 3 m/s above it, the engine under 0.97 x limit 6 m/s above it), not the gear for the speed now; after the minimum the usual chooser. Reads optimum's own published pedals (F3a). Use with --optimum-blip")
    ap.add_argument("--optimum-gear-rpm", type=float, default=0.85, help="plan H C2a: a corner-ahead downshift only when the lower gear's rpm is at most this share of the limit (H.8: 0.92 spun the car entering x -1004 in 2nd)")
    ap.add_argument("--optimum-gear-lat", type=float, default=8.0, help="plan H C2a: no corner-ahead downshift while the lateral acceleration is at least this, m/s^2 (engine braking while turning unsettles the rear)")
    ap.add_argument("--optimum-gear-force-frac", type=float, default=0.0, help="plan H C2a: the corner-ahead gear is the highest one with at least this share of the best gear's force at the plan's minimum + 3 m/s (0 = the force-best gear)")
    ap.add_argument("--optimum-gear-lat-hard", type=float, default=0.0, help="plan H C2a with --optimum-gear-lat-plan: a measured lateral peak above this (m/s2) still blocks the downshift (0 = off)")
    ap.add_argument("--optimum-ab-pattern", default="", help="plan H revision 5: with --optimum-brake-alternate, the lap pattern from --optimum-brake-from-lap, B = the change on, A = off, repeated (e.g. BAAB for counterbalanced ABBA blocks; empty = BA alternation)")
    ap.add_argument("--optimum-s-cont", action="store_true", help="plan H F9 (revision 5): the car's position along the plan is its projection onto the path segment (continuous arc length), not the nearest waypoint's; used by the pedal law, gear planning, braking work and governors")
    ap.add_argument("--optimum-gear-own-brake", action="store_true", help="plan H F8 (revision 5): --optimum-gear-brake-only reads only optimum's own published brake, not shared[\"brake\"] (which can be designed's)")
    ap.add_argument("--optimum-gear-lat-plan", action="store_true", help="plan H C2a: the downshift guard uses the plan's lateral here (speed^2 x the path's curvature) instead of the measured lateral (H.28: braking kept the measured lateral high)")
    ap.add_argument("--optimum-sustained-drive", action="store_true", help="plan L K41: --optimum-learn-sustained raises no corner where the rear tyres under power were at their limit (L.84: the last corner was raised every lap on its spare front grip and got 0.08 s slower)")
    ap.add_argument("--optimum-gear-calm-down", action="store_true", help="plan L K40: on flying laps the general braking and thrust rules change gear only if the peak |lateral| over --optimum-gear-lat-win was under 8 m/s2, not just the current sample (L.83: a dip of one sample let a 3>2 through at 16 m/s2 in mid-corner, and the rear slid)")
    ap.add_argument("--optimum-gear-lat-win", type=float, default=0.0, help="plan H C2a: the lateral guard uses the peak |lateral| over this many seconds (0 = the current sample, as H.11)")
    ap.add_argument("--optimum-gear-brake-only", action="store_true", help="plan H C2a: corner-ahead downshifts only while braking (heel-and-toe), never on a lift (H.12, H.13: a lift-only 3>2 at x -545 went off)")
    ap.add_argument("--optimum-track-sideslip", type=float, nargs=2, default=None, metavar=("A", "C"), help="plan Passport: the tracker's lookahead error belongs to the direction of travel, not to the body's heading: in a steady turn the car moves path curvature x (A - C x speed^2) rad to the right of where it points (the MC12, measured at Oschersleben and Imola: 1.0 0.004). Use with --optimum-track-no-ahead and a smaller --optimum-ff: the half-sample heading and the large feedforward both stood in for this term (default: off)")
    ap.add_argument("--optimum-track-no-ahead", action="store_true", help="plan Passport: with --optimum-track-smooth, read the path heading at the car, not half a path sample ahead (see --optimum-track-sideslip)")
    ap.add_argument("--optimum-track-smooth", action="store_true", help="plan L K19: --optimum-track-interp with the heading read half a path sample (2.5 m) ahead, as the stepped tracker does on average, so the average steering stays the same and only the 5 m zigzag goes")
    ap.add_argument("--optimum-settle-yaw", type=float, default=0.0, metavar="RATE", help="plan Passport (with --optimum-settle): also hold the throttle while a swing is reversing, the car yawing faster than RATE rad/s towards the other side within 1 s of the last swing (0 = off; replayed, 0.5)")
    ap.add_argument("--optimum-settle", type=float, default=0.0, help="plan L K21: when the rear axle's slip angle swings past this many degrees on alternate sides twice, each within 1 s, hold the throttle to 0.3 at most until the swings have died away (0 = off; 5 fired only in the two runaway fishtails of 8 logs)")
    ap.add_argument("--optimum-bump-hold", type=float, default=0.0, help="plan L K20 (with --optimum-slip-axle): a slide that starts while that axle is light over a bump or kerb (under 0.7 of its own recent load) reaches the slip governor, or --optimum-ease, only if it lasts longer than this many seconds (0.15); 0 = off")
    ap.add_argument("--optimum-bump-slip", type=float, default=0.0, metavar="DEG", help="plan M, with --optimum-bump-hold: only while the rear axle's slip angle is under this many degrees (4.7): a bump on a nearly straight car, not a slide in a turn (0 = any)")
    ap.add_argument("--optimum-bump-after", type=float, default=0.0, metavar="S", help="plan M, with --optimum-bump-hold: and no longer than this many seconds after the axle's load is back (0.05): what still slides then slides under load (0 = the hold alone)")
    ap.add_argument("--optimum-path-drive", type=float, default=0.0, metavar="G", help="plan M brief c C1: where the K9 unwind cap holds the throttle under the pedal law, the throttle may rise by G x the speed-up that Laurense & Gerdes' speed feedback asks for (error at the centre of percussion, wn 1 rad/s, zeta 0.4, kf 1.5, ku 2.5), only while that error converges and the car is under 1 m outside the line; the later stages (slip governor, grade, K18 ease) still cut (0: off)")
    ap.add_argument("--optimum-handback-blend", type=float, default=0.0, metavar="SEC", help="plan M brief b item 5: bumpless hand-back: for SEC seconds after the tracker hands back, the steering moves from the command the tracker last applied to the incoming driver's, and while the sideslip is over 6 deg a countersteer may fade to zero but not reverse (0: off; 18 of 23 hand-backs came mid-countersteer with a 0.34 jump)")
    ap.add_argument("--optimum-gear-cache-refresh", action="store_true", help="plan M: refill the gear-ahead plan minima, plan copy and gear-stay cache after each practice factor update (they were filled once from the lap-1 plan; practice only, qualifying starts with fixed factors)")
    ap.add_argument("--optimum-learn-ease", type=float, default=0.0, metavar="R", help="plan M: from practice lap 5, a section where the K18 throttle ease cut in more than R times its share of laps 2-4 (and over 0.25 of the loops) counts as unsettled for the learner (lowered, as after an incident); the learner otherwise never sees the rear going off late in practice (2625 m weave, laps 10-11; 0: off)")
    ap.add_argument("--optimum-ease-repeat", type=float, default=0.0, metavar="SEC", help="plan M (with --optimum-ease-hold): only a second ease cut within SEC seconds of the last lowers the throttle ceiling (queue 39: lowering it after every cut cost about 1 s a lap; 0: every cut)")
    ap.add_argument("--optimum-ease-hold", type=float, default=0.0, metavar="RATE", help="plan M (with --optimum-ease): after an ease cut the throttle share comes back fast only to the share that broke the rear loose less 0.25, and above that at RATE a second (the 2625-2685 m weave: cut to 0.1 and back at full in 0.2 s, three times in 2 s; 0: off)")
    ap.add_argument("--optimum-ease-back", type=float, default=0.0, help="plan L K22 (with --optimum-ease and --optimum-settle): with the tail calm, the eased throttle comes back at up to this share a second as the axle's grip returns (off: 4)")
    ap.add_argument("--optimum-learn-light", type=float, default=0.0, help="plan L K23 (with --optimum-grip-plan): while learning, a front grip reading counts only while the front axle carries at least this share of its own recent load (3 s); a light axle over a kerb says nothing about the corner's spare grip (0: every reading counts)")
    ap.add_argument("--optimum-factor-blend", type=float, default=0.0, help="plan L K24: the learned section factors change evenly over this many metres at each section boundary instead of in one step (0: step)")
    ap.add_argument("--optimum-ease-calm", type=float, default=0.0, help="plan L K22 (with --optimum-ease-back): the tail counts as calm only this many seconds after its slip angle was last past the --optimum-settle limit (0: when its decaying peak is under the limit)")
    ap.add_argument("--optimum-ease", type=float, default=0.0, help="plan L K18 (with --optimum-slip-axle): the slip governor and the wide lift ease the throttle off in proportion, over this band of axle grip (0.2) centred on the governor threshold and over 0.5 m centred on --optimum-wide, and feed it back at 4 a second; without it both cut it to zero and give it back at once. 0 = off")
    ap.add_argument("--optimum-gear-stay", type=float, default=0.0, help="plan L K17: change down only into a gear the plan keeps for at least this many seconds, counted from the corner's slowest point to the revs at which the next upshift comes; road speed is read from revs corrected for wheel slip, and off the brake at the plan's pace there is no downshift at all. A shorter visit costs two shifts for almost no thrust (2-3-2-3 between neighbouring corners). 0 = off")
    ap.add_argument("--optimum-gear-flat", type=float, default=0.0, metavar="M", help="with --optimum-gear-ahead: a stretch within M m/s of a slow point counts as that corner from where it begins, so the downshift test does not hang on where on a flat stretch the lowest point falls (1.5 = the test's own margin; 0: the lowest point alone)")
    ap.add_argument("--optimum-gear-stay-drive", action="store_true", help="plan M (with --optimum-gear-stay): a gear's stay out of a corner is driven with its engine force under the plan (drivetrain.drive_stay), not read from the plan's speeds, which rise faster than the car accelerates: 2nd at the 3000 m corner was dropped in whole sessions for 3rd at a cost of 0.1 to 0.17 s a lap")
    ap.add_argument("--optimum-gear-min", type=int, default=2, help="plan H C2a: lowest gear the corner-ahead choice may pick (1st needs the traction work first)")
    ap.add_argument("--optimum-blip", type=float, default=0.0, help="plan H C1: heel-and-toe (allowed by the user, 2026-12-09): seconds of throttle held at --optimum-blip-level with the brake at each C2a downshift while braking; 0 = none")
    ap.add_argument("--optimum-blip-level", type=float, default=0.5, help="plan H C1: blip throttle (the .hdc's DownshiftBlipThrottle is 0.50)")
    ap.add_argument("--optimum-cold", type=float, nargs=3, default=None, metavar=("FACTOR", "T0", "T1"), help="plan H C11: the plan's speed times FACTOR while the front tyres' mean temperature (Celsius, measured live) is at or under T0, rising linearly to 1.0 at T1 (a state-dependent margin for cold tyres, not a lap number)")
    ap.add_argument("--optimum-int-reset", action="store_true", help="plan H H.56: the pedal law's speed integral starts each lap at 0 (it was never reset: H.54 and H.55 went off on lap 8 at the same point as the brake command at the chicane fell lap by lap); the value at each lap start is logged either way")
    ap.add_argument("--optimum-front-grade", type=float, default=0.0, help="plan H revision 9: graded throttle limit from the loaded front wheels' grip fraction: full throttle at this level, none at --optimum-slip, linear between (0 = off); logged as opt_why 4")
    ap.add_argument("--optimum-front-grade-from", type=int, default=0, help="plan H H.92: --optimum-front-grade acts only from this lap of the session (0 = from the start; 2 = as in the A/B sessions)")
    ap.add_argument("--optimum-ff-measured", type=int, default=0, help="plan H revision 9 (M2): 1 = the pedal law's drive feedforward uses the measured full-throttle acceleration table instead of the car book (the book is 3 to 51 percent high); the plan is unchanged")
    ap.add_argument("--optimum-tau", type=float, default=0.0, help="plan H H.133: the pedal law's preview time (s): the feedforward reads the plan this far ahead; 0 = TAU_P 0.15")
    ap.add_argument("--optimum-ki", type=float, default=0.0, help="plan H H.131: the pedal law's speed-integral gain (pedal per m/s x s); 0 = K_I 0.10")
    ap.add_argument("--optimum-int-freeze-brake", type=int, default=0, help="plan H H.127: 1 = with --optimum-int-drive-only the speed integral is held in braking zones (it wound up to about 217 in H.124)")
    ap.add_argument("--optimum-int-brake-frac", type=float, default=0.0, help="plan H H.123: with --optimum-int-drive-only 1, the share of the speed integral kept in braking zones (0 = none, 1 = all)")
    ap.add_argument("--optimum-kv-drive", type=float, default=0.0, help="plan H H.115: the pedal law's speed gain (pedal per m/s) where the feedforward drives (corner exits); 0 = K_V 0.15")
    ap.add_argument("--optimum-int-drive-only", type=int, default=0, help="plan H H.107: 1 = the pedal law's speed integral (about +0.53 pedal at its usual 5.3) acts only where the feedforward drives, not in braking zones, where it cancelled planned braking")
    ap.add_argument("--optimum-ab-keep-plan", action="store_true", help="plan H revision 9: with --optimum-brake-from-lap A/B, both arms keep the accepted plan (rebuilt zones) and braking settings; only --optimum-alt-arg values differ. Without it the off arm uses the plan before the zone rebuild (the E2 test)")
    ap.add_argument("--optimum-slip-release", type=float, default=10.0, help="plan H H.76: the slip governor's speed cap rises back at this rate, m/s2 (10 = the base)")
    ap.add_argument("--optimum-tau-turn", type=float, default=0.0, help="plan L K31, with --optimum-tau: the preview (s) while cornering; it blends in with the measured lateral acceleration, full at half of --optimum-lat-max; 0 = the same preview everywhere")
    ap.add_argument("--optimum-tau-throttle", type=float, default=0.0, help="plan H H.75: on a rising plan the pedal law previews this many seconds ahead instead of 0.15 (throttle anticipation; the pedal rate is unchanged); 0 = off")
    ap.add_argument("--optimum-measured-exits", action="store_true", help="plan H P1 (first form): the plan's exits rise no faster than the measured full-throttle acceleration (M2) after the plan's own lateral load; with --optimum-brake-from-lap it is part of the alternated work")
    ap.add_argument("--optimum-fb-clip", choices=("on", "off"), default=None, help="plan H revision 8: the braking feedback clip (feedback may not cancel planned braking while at or over the plan) on or off on its own; default: it follows --optimum-brake-map, as before")
    ap.add_argument("--optimum-slip-axle", type=float, default=0.0, help="plan L K14 (with --optimum-slip and --optimum-pedals): the slip governor acts when the load-weighted grip of an axle is below this (0.55), instead of the lowest single wheel below --optimum-slip; 0 = per wheel (the base)")
    ap.add_argument("--optimum-slip-load", type=float, default=0.0, help="plan H D14: the slip governor reads only wheels whose load is at least this share of the mean wheel load (0.35: an unloaded inner wheel no longer sets it off); 0 = all wheels (the base)")
    ap.add_argument("--optimum-grip-scale", type=float, default=0.0, help="plan H H.60: after each flying lap, the plan speed is scaled by 1 - K x (base - this lap's mean front grip fraction under more than 15 m/s2 lateral); base = the best of flying laps 1 and 2; event-scoped, nothing stored; 0 = off")
    ap.add_argument("--optimum-trail-ellipse", type=float, default=0.0, help="plan H H.59: with --optimum-trail-rate, the trailed brake is capped by a friction ellipse on the measured lateral acceleration with this limit, m/s2 (D7: about 24); 0 = off")
    ap.add_argument("--optimum-env-plan", type=float, default=0.0, help="plan L: at the learning freeze, rebuild the speed plan from the car's envelope measured in flying learning laps 2 on (this percentile of the lateral acceleration in pure cornering and of the braking deceleration, per 5 m/s band; corner limits and braking curves, no drive pass); event-scoped; 0 = off")
    ap.add_argument("--optimum-trail-rate", type=float, default=0.0, help="plan H H.54: release the brake at most this many pedal units per second while the throttle is below 0.2 (trail release); 0 = off")
    ap.add_argument("--optimum-gear-model-guard", action="store_true", help="plan H H.53: the shared gear model (outside a corner-ahead zone) downshifts only while optimum's own published brake is above 0.05; without it, a throttle lift mid-corner at 36 m/s chose 2nd and spun (H.51, H.52, x -530 z -410)")
    ap.add_argument("--publish-once", action="store_true", help="plan H F7: the axis thread sends only the commands the main loop publishes once at the end of each loop (steering, throttle, brake, scale, gear); without it the thread reads the shared values whenever it wakes and can send another model's command written earlier in the same loop (5.19: brake touches at a zero brake command, throttle dips at full command). The read check (full log columns rc_*) is logged either way")
    ap.add_argument("--focus-test", nargs=2, type=float, metavar=("START", "SECONDS"), help="experiment: at START s (once above 25 m/s) open a Notepad window in front of the game for SECONDS, and report the sim speed rate (distance moved / (speed x wall time)) before, during and after")
    ap.add_argument("--lane-margin", type=float, default=5.0, help="metres past the track's XPITOUT gate where the pit lane is taken to end (the pit speed cap and the no-shift rule stop applying there)")
    ap.add_argument("--no-lane-end", action="store_true", help="treat the whole pit chain as pit lane (the older behaviour)")
    ap.add_argument("--zones", action="store_true", help="analog only: apply this layout's slow zones from analog_tuned.json (scale the cornering limit by a factor inside lap-distance ranges where the car ran off the road)")
    ap.add_argument("--tuned", action="store_true", help="analog only: apply this layout's entry in gtr2_driving/analog_tuned.json (limits found by gtr2-tune-lap.py); overrides the same options given on the command line")
    ap.add_argument("--impact-accel", type=float, default=14.0, help="local acceleration (m/s^2) above which a sample counts as an impact (launches reach about 10.5, normal driving 7.5; the wall hits in the garage read 16 and 72)")
    ap.add_argument("--box-speed", type=float, default=2.5, help="speed cap (m/s) while driving straight out of the garage box to its pit-stop point")
    ap.add_argument("--box-exit-dist", type=float, default=4.5, help="start turning onto the pit lane when this close (m) to the box's pit-stop point; the car starts turning later than this by its steering lag")
    ap.add_argument("--box-pick", choices=("nearest", "align", "heading"), default="heading", help="how the car leaves its box: heading (default) = straight along its own heading until inside the pit lane, no pit-stop waypoints used (clean at Imola, Donington, Dubai, Hockenheim, Magny-Cours); nearest / align = straight at the nearest / best-aligned pit-stop waypoint (failed at Donington and Dubai)")
    ap.add_argument("--box-margin", type=float, default=0.7, help="with --box-pick heading: start merging when this many metres inside the pit lane's wide side")
    ap.add_argument("--box-yaw-bias", default="auto", help="with --box-pick heading: aim this many degrees off the car's own heading while driving straight out of the box (positive = the yaw angle grows), or auto (default) = pick it from the track's own wall meshes (gtr2_driving/boxplan.py: reads the .trk and .gtr; the first run of a layout and start takes several seconds, then it is cached). Anderstorp 3 needed -6 by hand")
    ap.add_argument("--box-max", type=float, default=14.0, help="with --box-pick heading: never drive straight further than this (m)")
    ap.add_argument("--box-straight-throttle", type=float, default=0.15, help="throttle ceiling for the straight run out of the garage box only (a walking-pace roll over the lip at the garage mouth; the box-throttle ceiling then applies to the merge)")
    ap.add_argument("--box-throttle", type=float, default=0.4, help="throttle ceiling while leaving the box and merging onto the pit lane line")
    ap.add_argument("--merge-speed", type=float, default=2.5, help="speed cap (m/s) while turning from the box onto the pit lane line, until the car is lined up (heading within 15 degrees, within 2.5 m of the line)")
    ap.add_argument("--merge-steer", type=float, default=1.0, help="analog only: steering scale during that merge (full lock is needed; the car is slow)")
    ap.add_argument("--no-box-path", action="store_true", help="steer from the start toward the pit lane line, as before (clips the garage wall at Imola); always the case for keyboard input")
    ap.add_argument("--pit-lookahead", type=float, nargs=2, default=[3.0, 0.4], metavar=("BASE", "PER_MS"), help="aim distance while on the pit chain: BASE + PER_MS * speed metres")
    ap.add_argument("--pit-lat-accel", type=float, default=3.0, help="cornering limit (m/s^2) for the planner while on the pit chain: Anderstorp's pit route has a 90 degree bend 5 to 6 m wide that the circuit limit took at 8 to 10 m/s (impact 245 m/s^2)")
    ap.add_argument("--no-pit-join", action="store_true", help="plan speed along the pit lane only (the old behaviour: the planner sees the lane end as a 97 degree bend and slows to about 5 m/s at the exit)")
    ap.add_argument("--trace", type=float, default=0.0, help="print every control loop (steer, yaw, rate, speed, position) for the first N seconds")
    ap.add_argument("--aiw", required=True, help="the track layout's AI waypoint file, e.g. GameData/Locations/Dubai/4Dubai.AIW")
    ap.add_argument("--fast", action="store_true", help="the proven fast preset (60 m/s, 7.5 lateral, 6.0 braking, 6th gear)")
    ap.add_argument("--speed", type=float, default=None, help="top speed m/s (default 6; --fast 60)")
    ap.add_argument("--pit-speed", type=float, default=None, help="pit lane speed m/s (default 8; --fast 16)")
    ap.add_argument("--lat-accel", type=float, default=None, help="cornering limit m/s^2 (default 2; --fast 7.5)")
    ap.add_argument("--decel", type=float, default=None, help="assumed braking m/s^2 (default 3; --fast 6)")
    ap.add_argument("--max-gear", type=int, default=None, help="default 3; --fast 6")
    ap.add_argument("--shift-rpm", type=float, default=None, help="default 6800; --fast 6300")
    ap.add_argument("--down-rpm", type=float, default=None, help="default 2800; --fast 3000")
    ap.add_argument("--lookahead", type=float, nargs=2, default=[5.0, 1.2], metavar=("BASE", "PER_MS"))
    ap.add_argument("--look-radius", type=float, default=0.0, help="shorten the aim distance in a tight corner to this fraction of the corner radius ahead (0 = off; 0.7 = aim no further than 70 percent of the radius), never below --look-min; the long straight-line aim distance cuts a hairpin by 3 to 5 m")
    ap.add_argument("--look-min", type=float, default=8.0)
    ap.add_argument("--ilc", type=float, default=0.0, help="--session-laps: iterative learning of the line: after each clean lap the aim point at every 10 m of the lap is moved by this fraction (0.3 to 0.7) of the sideways error the car had there, against the error (0 = off); the repeatable part of the follower error (the corner cut) shrinks lap by lap")
    ap.add_argument("--ilc-keep", type=float, default=0.85, help="--ilc: the share of the learned shift kept from lap to lap (under 1: it decays where the error does not repeat, so the correction cannot wind up)")
    ap.add_argument("--wall-clear", type=float, default=0.0, help="learn the walls: after an impact on the main line, the aim point within 60 m of it is kept this many metres clear of where the car was when it hit (the optimised line clips an apex kerb with a vertical face at 3126 m: 65 to 92 m/s^2); 0 = off")
    ap.add_argument("--ilc-max", type=float, default=1.5, help="--ilc: the largest aim point shift learned, metres")
    ap.add_argument("--restart-engine", action="store_true", help="--recover: start a stalled engine again with the Starter key (Ignition first on every second try); the lap runner binds both keys (T and Y)")
    ap.add_argument("--anti-stall", action="store_true", help="wheel device: clutch in when the revs fall under --stall-rpm below 20 m/s (a spin with no clutch aid stalls the engine and nothing restarts it)")
    ap.add_argument("--brake-achieved", action=argparse.BooleanOptionalAction, default=True, help="braking map: a stop that leaves the car more than --brake-short m/s over the planned speed lowers the planned braking of its speed bands to what the car delivered in that stop, and a stop whose pedal a limiter held back never raises it (the old probe read 'pedal never near full' as 'planned too early' even when the limiter, not the planner, kept it low)")
    ap.add_argument("--brake-learn-full-only", action="store_true", help="--brake-achieved: a stop whose pedal never reached 0.9 says nothing about what the car can brake (the plan asked for less than the car had), so it does not lower the learned braking numbers")
    ap.add_argument("--brake-short", type=float, default=3.0, help="--brake-achieved: m/s over the planned speed at which a stop counts as not having delivered the planned braking")
    ap.add_argument("--anti-stall-assist", action="store_true", help="--anti-stall: keep the clutch in with the throttle raised until the revs are back above 1.25 x --stall-rpm (or 4 s), then let it out; without it the clutch is out again after 1 s whatever the revs and the engine can still die (wheel device)")
    ap.add_argument("--meta-hold-slide", action="store_true", help="the session push is not raised after a clean lap in which the car slid (an outer tyre under --gm-slide grip while loaded) in any 20 m bin: a clean lap with no grip margin is not headroom")
    ap.add_argument("--gm-back-live", action="store_true", help="--grip-map: a slide cuts the bins back to where the car was last no faster than at the slide (from its own speed at each bin entry, at most 10 bins), not only the two before it: the speed must be shed over the braking distance, not 40 m")
    ap.add_argument("--gm-undo-raise", action="store_true", help="--grip-map: a slide cuts a bin from the value it had before this pass raised it (+--gm-up), so the raise and the cut do not net to a gain: the entry bins rose +0.10 per clean pass and the slide cut only 6 percent, so the approach speed crept up every lap")
    ap.add_argument("--gm-up-ahead", type=float, nargs=2, default=None, metavar=("BINS", "GRIP"), help="--grip-map: a bin is not raised while any of the next BINS bins ahead was passed with a mean outer-front grip below GRIP earlier in this session (the entry that feeds a bend the front tyres already struggled in does not gain speed lap by lap); estimated live from the car own passes, no fixed zone")
    ap.add_argument("--gm-up-slow", type=float, default=0.0, help="--grip-map: a bin that was cut after this session raised it climbs back by this step per clean pass instead of --gm-up (0 = off): the fast raise undoes a penalty in one pass, so the plan swings up and down every few laps (seen at the S before the 2570 m hairpin: planned speed 40 then 46 m/s in the next lap that broke)")
    ap.add_argument("--gm-up-outlap-cap", type=float, default=0.0, help="--grip-map: the out lap raises a bin only up to this value (0 = no cap); a gentler form of --gm-up-outlap-off that keeps part of the lap 1 pace")
    ap.add_argument("--gm-up-outlap-off", action="store_true", help="--grip-map: the out lap does not raise any bin (heal only). The out lap passes the x -888 bend (bins 33 to 36, 660 to 740 m) at 39.6 m/s with front grip 0.93 and raises those bins from 0.6 to 1.025, then flying lap 1 arrives at 43 m/s with the scale at 1.025 and the front tyres give 15 m/s^2, not the 22 the plan credits")
    ap.add_argument("--gm-up-grip", type=float, default=0.0, help="--grip-map: a bin is raised only if the outer front tyre kept at least this mean grip fraction over the bin (0 = off): a bin passed with the front tyre near its limit has no margin to raise, even if it did not slide (below the --gm-slide cut-off); the entry bins at x -550 climbed to 1.2-1.4 on clean laps and the car then ran wide in lap 5")
    ap.add_argument("--gm-low-grip", type=float, default=0.0, help="--grip-map: a loaded 20 m bin whose outer front tyre kept less than this mean grip fraction takes back this pass's raises of the --gm-low-back bins before it (the entry that fed it speed); 0 = off")
    ap.add_argument("--gm-low-back", type=int, default=6, help="--gm-low-grip: how many bins before the loaded one are taken back (20 m each)")
    ap.add_argument("--st-preview-slow", type=float, default=None, help="--follower designed: the feed-forward preview (seconds of travel) at low speed, blended up to --st-preview between --st-slow-v0 and --st-slow-v1 m/s (off = --st-preview at every speed); 0.2 everywhere failed the 38 m/s corner at x -880 on the out lap")
    ap.add_argument("--st-slow-v0", type=float, default=20.0)
    ap.add_argument("--st-slow-v1", type=float, default=30.0)
    ap.add_argument("--accel-ellipse", type=float, default=0.0, help="--ellipse: peak drive acceleration m/s^2 (0 = off); the planned speed 0.3 s ahead is capped at what the car can add with the cornering load in use (friction ellipse for the drive), so the plan does not ask for speed between two close apexes where the tyres are already at the limit (Imola chicane, 3060 to 3200 m)")
    ap.add_argument("--accel-near", type=float, default=0.0, help="--accel-ellipse acts only where a corner speed below 0.97 times the car speed lies within this many metres ahead (the next apex is close); 0 = everywhere")
    ap.add_argument("--accel-final", action="store_true", help="--accel-ellipse: apply the drive cap after the push, out-lap and lap 1 factors (queue 71: the push raised the capped plan back above the car speed)")
    ap.add_argument("--push-gm", type=float, nargs=2, default=None, metavar=("LO", "HI"), help="--grip-map: the session push factor fades linearly to 1 as the learned grip scale of the bin falls from HI to LO (0.6 is the floor): the chicane apex bins sit at the floor after slides and the push raised their plan from 14.4 to 15.7 m/s")
    ap.add_argument("--gm-trace", type=int, nargs=2, default=None, metavar=("LO", "HI"), help="--grip-map: print the raise/heal decision state of the 20 m bins LO to HI on every pass (diagnosis)")
    ap.add_argument("--gm-wide-ok", action="store_true", help="--grip-map: a bin run wide of the line may still be raised when the car carried at least the planned lateral load there and the mean outer front grip stayed at or above the raise gate (the Imola chicane, bins 155 to 158: wide by the smoothed line every pass with use 1.6 to 2.6 and grip 0.9, so the bins never rose from the 0.6 floor)")
    ap.add_argument("--ellipse-hold", type=float, default=0.0, help="--ellipse: metres after a loaded corner over which its cornering use still takes braking capacity (the car leaves a bend with the front grip at 0.3 to 0.5 and cannot brake at the full number at once); 0 = off")
    ap.add_argument("--brake-share-ratio", type=float, nargs=3, default=None, metavar=("R0","R1","SMIN"), help="--ellipse: the planner uses a smaller share of the braking map the more speed it has to shed: no change while the speed is under R0 times the slowest planned speed ahead, linear down to the share SMIN at R1 times (the 2570 m hairpin is a ratio of about 2.4, ordinary corners 1.3 to 1.8): braking is planned earlier only where the late braking of a big speed drop overlaps cornering the car cannot brake in")
    ap.add_argument("--stop-after-offtracks", type=int, default=0, help="end the session (normal cleanup, outcome \"stop: N off-tracks\") once this many track-limit events of at least 0.06 s have happened; 0 = never. For gate batches: a failed gate need not run its remaining laps")
    ap.add_argument("--sig-low", action="store_true", help="signal log: also write the rows below 8 m/s and while the car creeps (the default skips them), to see a stall or a launch")
    ap.add_argument("--stall-rpm", type=float, default=1300.0)
    ap.add_argument("--spin-gm", type=float, default=0.0, help="--anti-stall with --grip-map: after a spin, the planner's grip factor of the 140 m before it goes down by this fraction (0.04 = 4 percent) for the rest of the session")
    ap.add_argument("--brake-circle", type=float, default=0.0, help="--live: the brake pedal is limited to sqrt(1 - (lateral acceleration used / lateral limit)^2) of --brake-max, the lateral limit being this factor (0.8 to 1.2) times the live grip model; 0 = off")
    ap.add_argument("--no-overlap", type=float, default=0.0, help="the throttle is closed while the brake pedal is over this value (0.1 = a little brake already closes it; 0 = off, the old behaviour: brake 0.7 with throttle 1.0 on the entry to the 1469 m corner)")
    ap.add_argument("--spin-deg", type=float, default=30.0, help="--anti-stall: the clutch goes in at once when the car slides sideways by more than this many degrees at speed (a spin: the revs collapse in under a second)")
    ap.add_argument("--aim-step", action="store_true", help="aim at whole waypoints as before (the aim point jumps a waypoint spacing each time the nearest waypoint advances); the default interpolates the aim point exactly the lookahead distance along the line from the car")
    ap.add_argument("--steer-gain", type=float, default=25.0)
    ap.add_argument("--damping", type=float, default=90.0)
    ap.add_argument("--steer-period", type=float, default=0.4)
    ap.add_argument("--brake-gain", type=float, default=0.25, help="brake pedal per m/s over the target speed (default 0.25)")
    ap.add_argument("--impact-track", type=float, default=0.0, help="impact threshold on the racing line (m/s^2, 0 = --impact-accel). Live mode sets 20: ordinary bumps and kerb jolts of 14 to 20 are racing, walls read far higher (the garage wall hit read 16, so the garage exit keeps --impact-accel)")
    ap.add_argument("--impact-spike", type=float, default=0.0, help="m/s^2 an impact must rise above the median of the last six samples (0: off, the plain threshold alone). Use about 6 with high cornering limits (--lat-accel 9+), where the car itself pulls over 14 m/s^2 in a corner")
    ap.add_argument("--kerb-max-accel", type=float, default=60.0, help="a jolt on the racing line that looks like a kerb strike (mostly vertical, or kerb/rumble surfaces) counts as a kerb strike up to this many m/s^2; above it, or with no kerb sign, it is an impact (default 60: kerb strikes can be hard in real racing; garage wall hits read 72)")
    ap.add_argument("--tc-gain", type=float, default=0.0, help="traction-aware throttle: cut the throttle cap by this much per m/s^2 of measured lateral load above --tc-free (0: off)")
    ap.add_argument("--tc-free", type=float, default=6.0, help="lateral load (m/s^2) below which --tc-gain does nothing")
    ap.add_argument("--tc-floor", type=float, default=0.3, help="lowest throttle cap --tc-gain can reach")
    ap.add_argument("--line-opt", action="store_true", help="drive a time-optimal racing line found from the track's widths and the grip/braking/power numbers (gtr2_driving/racingline.py; cached per layout); replaces --line-smooth")
    ap.add_argument("--line-opt-zones", type=float, nargs="+", default=[], help="--line-opt only inside these lap-distance ranges: FROM TO [FROM TO ...] in metres (the file line elsewhere, fading over --line-opt-fade)")
    ap.add_argument("--line-opt-fade", type=float, default=100.0)
    ap.add_argument("--line-opt-margin", type=float, default=1.2, help="--line-opt: metres the car's side stays inside each white line")
    ap.add_argument("--line-corridor", default="", help="a line from the optimum model's corridor (JSON {\"offsets\": [...]}, one sideways offset per main-chain waypoint, metres towards the side trackmap.lateral counts positive, as written by gtr2-optimum-plan.py --export): applied like --line-opt's line, as designed's hand-back line on the same path (plan G S3); empty = off")
    ap.add_argument("--follower", choices=("pursuit", "stanley", "designed", "yawrate", "horizon"), default="pursuit", help="how the steering follows the line: horizon (the third model, docs/third-model-plan.md; so far it drives exactly as designed and writes the full-rate log), pursuit (aim at a point look-ahead metres ahead, the proven default) or stanley (cross-track and heading error at the car plus curvature feed-forward, with a steering gain learned from the car's own yaw response)")
    ap.add_argument("--steer-id", action="store_true", help="identify the steering while driving (yaw rate per steering command per m/s, per 10 m/s speed bin, steady stretches only) and record it in the result; does not change the steering yet. On in live mode")
    ap.add_argument("--brake-ff", type=float, default=0.0, help="brake feedforward share (0 = off): the brake follows the deceleration the planned speed curve asks for (as a share of the planned deceleration) plus the speed-error term")
    ap.add_argument("--live-off", default="", help="live mode: comma-separated live systems to switch off again for a test (grip_map, brake_ctl, brake_adapt, dyn, learn_hits, recover, live, live_fit, gear_opt, limit_guard, steer_id, hit_geometry, lat_guard, trap_escape, brake_margin, restart_engine)")
    ap.add_argument("--trap-escape", action="store_true", help="stuck in a gravel or sand trap (all four tyres off the road, below --off-gear-max m/s): hold a steady engine speed (--trap-rpm of the rev limit) in the lowest gear instead of the wheel-slip control's throttle cuts; a driver's technique, to be proven by --trap-test. On in live mode when proven")
    ap.add_argument("--offroad-slip", action="store_true", help="all four tyres off the road below --off-gear-max m/s: hold 1st gear and govern the throttle by the driven wheels' spin (rim speed against car speed) instead of an engine speed: ease off when the spin is above --offslip-target or the car slides sideways more than --offslip-slide degrees, open up slowly otherwise, never below --offslip-floor; replaces the rev-limited spinning (user, 29 Nov). The clutch is not modulated yet")
    ap.add_argument("--offslip-target", type=float, default=0.15, help="--offroad-slip: driven-wheel slip ratio to hold (loose surfaces peak at a low slip; an experiment value, judged by the exit)")
    ap.add_argument("--offslip-slide", type=float, default=25.0, help="--offroad-slip: degrees between heading and direction of travel above which the throttle is cut harder (the steering cannot hold the heading)")
    ap.add_argument("--offslip-up", type=float, default=0.6, help="--offroad-slip: throttle opening rate per second while the spin is under the target")
    ap.add_argument("--offslip-down", type=float, default=2.5, help="--offroad-slip: throttle closing rate per second (scaled up with the excess spin)")
    ap.add_argument("--offslip-floor", type=float, default=0.2, help="--offroad-slip: lowest throttle: under it the tyres grip up and the engine labours")
    ap.add_argument("--offslip-clutch", action="store_true", help="--offroad-slip: also meter the torque with the clutch, not only the throttle (user, 29 Nov): wheel device = analog pedal on the vJoy RY axis (needs --device wheel, Clutch In bound to it); keyboard = Q pressed and released in a 0.25 s cycle. The clutch goes in first when the spin is too high, the throttle is cut only when it is already well in")
    ap.add_argument("--offslip-clutch-rate", type=float, default=1.5, help="--offslip-clutch: clutch level change per second")
    ap.add_argument("--offslip-clutch-max", type=float, default=0.7, help="--offslip-clutch: deepest slip (1 = pedal fully in)")
    ap.add_argument("--offslip-start", type=float, default=0.7, help="--offroad-slip: the throttle the governor starts from when it takes over")
    ap.add_argument("--offslip-rpm-min", type=float, default=0.3, help="--offroad-slip: engine stall guard, share of the rev limit: below it the throttle goes to at least 0.9 and the clutch comes out, whatever the spin says")
    ap.add_argument("--offslip-rpm-hold", type=float, default=0.45, help="--offslip-clutch: share of the rev limit the clutch slip tries to keep the engine at or above (an engine dragged below it by the load slips the clutch more and keeps the throttle up; found in the Monza trap traces: 1st gear in sand at 3 m/s with a hard clutch drop bogs from 7000 rpm to a stall in 2 s)")
    ap.add_argument("--offslip-ref", type=float, default=3.0, help="--offroad-slip: car speed floor for the slip ratio, m/s")
    ap.add_argument("--trap-rpm", type=float, default=0.8, help="--trap-escape: engine speed to hold, share of the rev limit")
    ap.add_argument("--off-gear-max", type=float, default=15.0, help="all four tyres off the road: hold 1st gear (no up or down shifts) and hold the engine speed (--trap-escape) below this road speed, m/s; above it the gear optimiser takes over (was 8, which let 2nd lose the launch on gravel and sand)")
    ap.add_argument("--corner-lift", action=argparse.BooleanOptionalAction, default=True, help="on by default since 28 Nov (--no-corner-lift for the old behaviour): on the road above --corner-lift-speed, under power and off the brake, when the lowest wheel grip falls below --corner-lift-grip the throttle is held at no more than --corner-lift-duty for --corner-lift-hold seconds (a lift, not the wheel-slip cut): the fast corner that runs wide under power, docs/racecraft-controller-plan.md")
    ap.add_argument("--corner-lift-speed", type=float, default=35.0, help="--corner-lift: only above this road speed, m/s")
    ap.add_argument("--corner-lift-grip", type=float, default=0.6, help="--corner-lift: the lowest wheel grip fraction that triggers the lift")
    ap.add_argument("--corner-lift-duty", type=float, default=0.5, help="--corner-lift: the throttle ceiling during the lift")
    ap.add_argument("--corner-lift-rate", type=float, default=0.0, help="--corner-lift: also lift when the front grip is falling faster than this many fractions per second (smoothed) and is below 0.9, so the lift comes before the grip has collapsed (0 = off)")
    ap.add_argument("--corner-lift-hold", type=float, default=0.5, help="--corner-lift: seconds the lift is held after the trigger"); ap.add_argument("--overload-cap", type=float, default=0.0, help="live main track: while the front grip is below --overload-grip and a corner limit applies at the car's own waypoint (sig-log lvc under 100 m/s), the target speed is held at that limit times (1 + this fraction), so a car whose fronts are already overloaded brakes towards the local limit instead of taking the plan that assumed grip (0 = off; docs/designed-follower-640m-stall.md, 2026-12-01: the bend before the 2570 m hairpin)"); ap.add_argument("--overload-grip", type=float, default=0.55, help="--overload-cap: the front grip fraction below which the cap applies")
    ap.add_argument("--trap-steer", type=float, default=1.0, help="--trap-escape: largest steering (1 = full lock) while crawling in a trap (1 = no limit)")
    ap.add_argument("--trap-patience", type=float, default=1.0, help="--trap-escape: the stall recovery waits this many times longer before reversing out of a trap (the car is creeping, not stuck)")
    ap.add_argument("--trap-test",type=float, default=0.0, help="experiment: at this lap distance (m) on the first lap slow to --trap-speed, steer off to the left until stopped in the trap (all four tyres off the road, below 2 m/s for 1 s), then drive normally and time the escape back onto the road (result trap_test); the run ends after it")
    ap.add_argument("--trap-speed", type=float, default=18.0)
    ap.add_argument("--trap-pull", type=float, default=35.0, help="--trap-test: degrees of heading offset towards the left while running off")
    ap.add_argument("--lat-guard", action="store_true", help="a driver who is running wide slows: the target speed falls as the sideways error from the line grows beyond --lat-free (floor --lat-floor); on in live mode")
    ap.add_argument("--lat-free", type=float, default=2.5)
    ap.add_argument("--line-k", type=float, default=None, help="--line-opt: the downforce growth of the cornering grip the line optimiser plans with (default: --live-k, the planner's own), so the planner's value can be tested without moving the line")
    ap.add_argument("--line-obstacles", action="store_true", help="the line optimiser and --line-smooth keep clear of structures of the track's own collision meshes that stand inside the road width (the apex kerb blocks at Imola), not only of the road edges; the track-limit judging is unchanged")
    ap.add_argument("--obstacle-gap", type=float, default=0.3, help="--line-obstacles: the clearance (m) kept between the car's outline and such a structure; the follower's error is about 1 m rms, so 0.3 leaves it touching on a lap without learned corrections")
    ap.add_argument("--commit-margin", type=float, default=0.0, help="--live with --ellipse: no throttle while the car is more than this many m/s above the lowest speed the profile ahead asks for (a driver who still has to slow for a corner does not go back to the throttle on the way in); 0 = off")
    ap.add_argument("--lat-span", type=float, default=8.0)
    ap.add_argument("--lat-floor", type=float, default=0.5)
    ap.add_argument("--limit-brake-pen", type=float, default=0.0, help="live braking map: a track-limit event within 4 s of hard braking lowers the braking numbers of the speed bands from the limit speed up to the braking start speed by this share (0 = off)")
    ap.add_argument("--brake-margin", action="store_true", help="per-corner brake marker: a track-limit event within 4 s of hard braking moves the braking for that corner --bm-add m earlier (up to --bm-max), healing --bm-heal m per clean lap; on in live mode")
    ap.add_argument("--brake-plan-zones", type=float, nargs="+", default=[], help="lap-distance ranges FROM TO [FROM TO ...] in metres where the braking horizon (the car's lap distance plus its braking look-ahead) uses --brake-plan-zone-share instead of --brake-plan-share; empty = no zones")
    ap.add_argument("--brake-plan-zone-share", type=float, default=1.0, help="--brake-plan-zones: the braking share inside the zones")
    ap.add_argument("--brake-plan-share", type=float, default=1.0, help="live braking map: the planner uses this share of the map's deceleration (below 1 brakes earlier and arrives at corners at the planned speed instead of a few m/s over it)")
    ap.add_argument("--bm-add", type=float, default=30.0)
    ap.add_argument("--bm-min-speed", type=float, default=45.0, help="--brake-margin: only a stop that began above this speed (m/s) counts: a touch of the edge after a slow-corner stop is not a braking miss (Imola 4, 24 m/s: it cost 4 s a lap)")
    ap.add_argument("--bm-max", type=float, default=160.0)
    ap.add_argument("--bm-heal", type=float, default=3.0)
    ap.add_argument("--hit-geometry", action="store_true", help="classify a jolt by distance: it is an impact only when a near-vertical face of the track's own collision meshes (wall, barrier, fence) is within --hit-gap of the car's outline; with no structure there it is a bump (seam, kerb, dip). Every jolt over the limit is recorded with its distance and the structure's name (result geo_hits). On in live mode")
    ap.add_argument("--hit-gap", type=float, default=0.4, help="--hit-geometry: gap in metres to a structure that still counts as touching (position and heading are measured to about this much)")
    ap.add_argument("--steer-live", action="store_true", help="scale the pursuit steering by reference / measured yaw response per command at the current speed (needs --steer-id), so the heading loop keeps one time constant at every speed")
    ap.add_argument("--steer-live-ref", type=float, default=0.8, help="--steer-live: reference yaw response, rad/s per unit of steering command")
    ap.add_argument("--steer-live-min", type=float, default=0.7)
    ap.add_argument("--steer-clamp", type=float, nargs=2, default=None, metavar=("V", "LIMIT"), help="test (off by default): limit the pursuit steering to +-LIMIT of the lock on the main track at V m/s and above; the pre-registered test in docs/controller-competition.md")
    ap.add_argument("--steer-live-max", type=float, default=1.4)
    ap.add_argument("--st-learn", action="store_true", help="--follower stanley: adapt the steering gain per speed bin from the yaw response (off: use the measured table)")
    ap.add_argument("--st-wn", type=float, default=1.2, help="--follower designed: closed loop natural frequency, rad/s (gains are designed from speed: a = 2 zeta wn L / v, b = wn^2 L / v^2)")
    ap.add_argument("--plan-file", default="", help="a saved speed plan (JSON {\"dist\": [...], \"v\": [...]}, lap distance in metres and target speed in m/s, as written from a signal log's target_v column): on the main chain the target speed is this table at the car's lap distance, replacing the planner's live target, so two sessions can share one plan (empty = off)")
    ap.add_argument("--optimum-path", default="", help="the fourth model (plan G phase 4): optimum_path.npz from gtr2-optimum-plan.py --export; optimum's own tracker (gtr2_driving/optimum/tracker.py) computes a steering command every loop and logs it beside the steering in use to optimum_*.csv (shadow: it does not steer unless --optimum-steer); off by default")
    ap.add_argument("--optimum-slip", type=float, default=0.0, help="--optimum-steer: live slip governor: while the tracker steers, an axle grip (0..1) below this caps the target speed under the speed now (0 = off)")
    ap.add_argument("--optimum-ff", type=float, default=1.0, help="--optimum-path: scale of the tracker's steering feedforward (1 = wheelbase x curvature)")
    ap.add_argument("--optimum-pedals", type=float, default=0.0, help="--optimum-steer: optimum's own speed law drives the pedals while the tracker steers, on the path's plan at this grip scale (0 = designed's pedals)")
    ap.add_argument("--optimum-pedals-lam", action="store_true", help="--optimum-pedals: use the path file's v_lam plan (C0 grip per 250 m section) times --optimum-pedals as a speed factor (1 = as planned)")
    ap.add_argument("--optimum-learn", action="store_true", help="--optimum-pedals: learn a speed factor per 250 m section within this run (+2 %% per settled lap, -3 %% after a governor lift or 1.5 m off the path; 0.90 to 1.12); nothing is kept after the run")
    ap.add_argument("--optimum-lock-grip", type=float, default=0.0, help="plan H H.113: when the front axle's mean grip fraction falls under this, the optimum steering may not add lock beyond where it was (0 = off)")
    ap.add_argument("--optimum-learn-no-slide", action="store_true", help="plan H H.111: --optimum-learn marks a section bad only by its path error, not by the low-grip count (which fired in every corner at the limit, H.110)")
    ap.add_argument("--optimum-learn-err-room", type=float, default=0.0, metavar="M", help="plan L K42 (with --optimum-learn): a path error over --optimum-learn-err marks a section bad only where less than M metres of track are left on that side (2.0); 0 = always. The 2575 m corner was cut 3 percent on about every third lap for turning in 2 m inside the line with 6 m of track left")
    ap.add_argument("--optimum-learn-off-cap", type=float, default=0.0, metavar="CUT", help="plan Passport, with --optimum-learn: a section where the car went off the track is held CUT (0.03: 3 %%) below the learned factor it went off with for the rest of the event: not raised again, and not raised as unfinished for the attempts; 0 = off")
    ap.add_argument("--optimum-learn-skip-off", action="store_true", help="plan M, with --optimum-learn and --optimum-grip-plan: a practice lap with an off-track or a recovery, and the lap after it, change no section factor but the one where the trouble began; a practice without an off-track learns exactly as before; off by default")
    ap.add_argument("--optimum-learn-err-outside", action="store_true", help="plan Passport change 9 (with --optimum-learn): a path error inside the turn marks nothing bad, in the learner and in --optimum-approach: the car is turning more than the line asks, which less speed does not mend")
    ap.add_argument("--optimum-learn-err", type=float, default=2.0, help="--optimum-learn: the path error (m) that marks a section bad")
    ap.add_argument("--optimum-learn-up", type=float, default=0.02, help="--optimum-learn: the step up after a settled lap (0 = learn downward only)")
    ap.add_argument("--optimum-learn-laps", type=int, default=0, help="--optimum-learn: learn over this many flying laps, then hold the factors for the rest of the run (the trial); 0 = learn throughout")
    ap.add_argument("--optimum-wide", type=float, default=0.0, help="--optimum-pedals: lift while the car is more than this many metres outside the path on the outside of the turn and still drifting out (0 = off)")
    ap.add_argument("--optimum-brake-map", action="store_true", help="plan H M1: the pedal law maps a braking demand to pedal through the measured deceleration table (D3), not the book's linear cap")
    ap.add_argument("--optimum-brake-guard", type=float, default=0.0, help="plan H C7 (first version): braking-feasibility guard; when any plan speed within 300 m needs more than this deceleration (m/s2) after the pedal delay, the pedal goes to the measured threshold (0 = off; D3's threshold is 12.5, so 11.9 keeps 5 %%)")
    ap.add_argument("--optimum-brake-guard-margin", type=float, default=0.0, help="plan H C7: m/s over the plan's speed the guard allows (replay: the car clean-laps corner minimums above the plan's)")
    ap.add_argument("--optimum-brake-envelope", action="store_true", help="plan H C3/C7 envelope form: in a braking zone, over the plan's speed at the preview point (plus --optimum-brake-guard-margin) the pedal goes to the measured threshold; with --optimum-brake-decel and --optimum-lat-max the zones are the feasible envelope")
    ap.add_argument("--optimum-brake-keep-lat", type=float, default=0.5, metavar="SHARE", help="plan M, with --optimum-brake-decel: in a rebuilt braking zone a point that already corners at more than this share of the zone's lateral level keeps its old, slower speed (0.5: the rule of 2026-12-10). Higher: the braking curve reaches further into the turn-in, up to the zone's lateral level")
    ap.add_argument("--optimum-finish-from", type=int, default=1, metavar="LAP", help="plan M, with --optimum-finish: raise those sections only from this flying lap on (2: not on the warm-up lap, whose tyres are cold and whose time does not count)")
    ap.add_argument("--optimum-corner-gain-to", type=float, default=0.0, metavar="M", help="plan M, with --optimum-corner-gain: no corner is raised over this multiplier of the plan (1.025); one that practice took higher stays as learned; 0 = no ceiling")
    ap.add_argument("--optimum-pair-fit", action="store_true", help="plan M, with --optimum-time-learn and --optimum-event-load: each corner's speed from all of practice's lap pairs together (timelearn.pair_fit: every pair says where the best speed lies, not only which way to step), up to 6 %% over the plan; off = the multipliers practice ended on")
    ap.add_argument("--optimum-wide-back", type=float, default=0.0, metavar="X", help="plan M, with --optimum-time-learn: a corner where the car ran wide (over --optimum-wide) for more than --optimum-wide-back-over seconds on the warm-up lap is driven X slower from the next lap on (0.01: 1 %%): the learned speed asks more than the tyres have now; 0 = off")
    ap.add_argument("--optimum-wide-back-over", type=float, default=1.0, metavar="S", help="plan M: the seconds for --optimum-wide-back (measured: a corner that is wide for 1.0 s or more on the warm-up lap still is for 0.4 to 1.1 s on the laps after it; the others stay under 0.9 s)")
    ap.add_argument("--optimum-corner-gain", type=float, default=0.0, metavar="X", help="plan M, with --optimum-time-learn and --optimum-event-load: every corner's learned speed X higher in this session (0.01: 1 %%; negative: lower); a test of whether practice's corner speeds stop short; 0 = as learned")
    ap.add_argument("--optimum-finish", type=float, default=0.0, metavar="X", help="plan M, with --optimum-event-load: the sections with a corner where practice ended with far more sustained grip left than its target (over 0.84; it raises by about 1 %% a lap and stops with the last practice lap) are driven X faster than learned (0.04: 4 %%); 0 = as learned")
    ap.add_argument("--optimum-brake-decel-fast", type=float, default=0.0, metavar="A", help="plan M, with --optimum-brake-decel: the braking zones reckon with A m/s2 at 45 m/s and more, falling to --optimum-brake-decel at 35 m/s (downforce: measured 14.5 at full pedal over 40 m/s, 13.6 at 30 to 40); 0 = the same deceleration at every speed")
    ap.add_argument("--optimum-brake-keep-turn", type=float, default=0.0, metavar="RATE", help="plan M, with --optimum-brake-keep-lat over 0.5: where the plan's lateral acceleration changes faster than this (m/s3; the car goes from one turn straight into the opposite one) the braking reaches no further into the turn than the old rule (0.5); 0 = off")
    ap.add_argument("--optimum-brake-keep-learned", action="store_true", help="plan M, with --optimum-brake-keep-lat over 0.5 and --optimum-event-load: the braking reaches further into the turn-in only at corners where practice did not find that more speed costs time (learned multiplier 1 or more); off by default")
    ap.add_argument("--optimum-brake-min-gain", type=float, default=0.0, help="plan H E2: rebuilt braking zones whose planned gain is under this many seconds keep the old plan (0 = all zones rebuilt)")
    ap.add_argument("--optimum-lap-alt", default="", metavar="FIRST:PATTERN", help="plan M touch session: from flying lap FIRST the options of --optimum-alt-arg change lap by lap, B = with them, A = without (3:ABABA); nothing else changes at the switch, and it does not go with --optimum-brake-from-lap or --optimum-time-alt; off by default")
    ap.add_argument("--optimum-alt-arg", action="append", default=[], help="plan H within-session A/B: NAME=VALUE, the argument (e.g. optimum-ff=1.8) takes VALUE on the \"on\" laps only (with --optimum-brake-from-lap and --optimum-brake-alternate); repeatable")
    ap.add_argument("--optimum-alt-slip", type=float, default=0.0, help="plan H D14 by within-session A/B: --optimum-slip takes this value on the \"on\" laps only (0 = off)")
    ap.add_argument("--optimum-alt-scale", type=float, default=0.0, help="plan H L1 by within-session A/B: with --optimum-brake-from-lap (and --optimum-brake-alternate) the plan's speed is multiplied by this on the \"on\" laps only (0 = off)")
    ap.add_argument("--optimum-brake-alternate", action="store_true", help="plan H E2 method: with --optimum-brake-from-lap, the braking work on alternate laps only (on, off, on, ...), a within-session A/B against session drift")
    ap.add_argument("--optimum-brake-from-lap", type=int, default=0, help="plan H E2: the braking work (map, rebuilt zones, guard) only from this flying lap; earlier laps use the base law and plan (0 = always)")
    ap.add_argument("--optimum-grip-plan", type=float, default=0.0, help="plan J: with --optimum-learn, each 250 m section's factor is set from the loaded front axle's spare grip instead of the up/down rule: per learning lap the lowest load-weighted front grip while cornering (|lateral| > 8 m/s2), averaged over the learning laps, gives factor 1 + GAIN x (grip - 0.3), within 0.95..1.06 (sections without cornering stay 1); event-scoped like the learner; 0 = off")
    ap.add_argument("--optimum-grip-target", type=float, default=0.3, help="--optimum-grip-plan: the spare front grip a section is planned to keep (factor 1 at this grip)")
    ap.add_argument("--warm-laps", type=int, default=0, help="plan J J-warm: tyre and brake warming on the out lap and the first N-1 flying laps (1 = the out lap only, 2 = also the first flying lap): on straights (|steer| < 0.06, above 40 m/s) a steering weave of --warm-weave every 1.2 s and a hard brake pulse (0.8 for 0.35 s) every 5 s; 0 = off")
    ap.add_argument("--warm-weave", type=float, default=0.04, help="--warm-laps: weave steering amplitude (axis share)")
    ap.add_argument("--optimum-grip-rebrake", action="store_true", help="plan J: after --optimum-grip-plan sets the section factors, rebuild the braking zones (later_braking at --optimum-brake-decel) on the factored plan, so a faster corner is braked for later instead of the speed stepping at the section boundary")
    ap.add_argument("--optimum-grip-feasible", action="store_true", help="plan K (K2): with --optimum-grip-plan, the learned factors apply per corner (peak to peak of the base plan, the section holding the corner minimum decides) and the factored plan then passes the closed-lap braking feasibility pass at --optimum-brake-decel with the friction ellipse; removes the impossible steps at 250 m boundaries (audit: -55 and +47 m/s2 in J.7's plan); no forward pass, so exits stay a ceiling the car accelerates into")
    ap.add_argument("--optimum-accel-law", type=float, default=0.0, help="plan K K6: the acceleration-domain pedal law (no speed integral): braking from the plan's deceleration plus this gain (1/s) x the speed excess at the preview point, through the measured brake map; full throttle while under the plan; 0 = the speed-error law")
    ap.add_argument("--optimum-brake-rear", type=float, default=0.0, help="plan K K7 (stability before recovery): while the pedal law brakes, the brake is scaled down by the load-weighted rear grip when it falls under this level (pedal x max(0.25, grip / level)); a brake held through a direction change saturated the rear and spun the car (K.8 lap 6 at 2540 m); 0 = off")
    ap.add_argument("--optimum-overlap-kappa", type=float, default=0.0, help="plan K K8: with --optimum-accel-law, brake with the maintenance throttle held under it where the path curvature is at least this (1/m): trail braking with throttle overlap, as J.7 did by accident through the 1940 m corner and the S; 0 = off")
    ap.add_argument("--optimum-learn-scale", type=float, default=0.0, help="plan K: the plan speed scale during the learning laps of --optimum-learn (the trial laps run at 1.0); the clean controller went off only in learning laps (K.14); 0 = off")
    ap.add_argument("--optimum-unwind-kappa", type=float, default=0.0, help="plan K K9: with --optimum-accel-law, throttle above maintenance (+0.15) only once the turn opens (|kappa| half a second ahead under 0.9 x here) wherever |kappa| >= this; K.15 lap 7 took 0.84 throttle at the 1940 m corner's apex while the turn still tightened and ran wide; 0 = off")
    ap.add_argument("--optimum-brake-hold", type=float, default=1.0, help="plan K K10: with --optimum-accel-law, once braking toward a corner keep braking while the needed deceleration is at least this fraction of the onset (K.17 lap 10: a 0.45 to 0.04 brake gap mid-S, then a snap); 1 = off")
    ap.add_argument("--optimum-line-fix", type=float, default=0.0, metavar="M", help="with --optimum-path: where a practice lap ran over M metres outside the line in a turn, the tracker aims that much further inside on the next (10 m bins, gain 0.7, at most 1.5 m; the error is still judged against the intended line; event-scoped, attempts load it with --optimum-event-load) (0.6; 0 = off)")
    ap.add_argument("--optimum-learn-line", type=float, default=0.0, help="plan K K11: with --optimum-learn, the learning laps record the tracker's lateral error along the path (10 m bins); at the trial the path is moved by the 60 m-smoothed mean error, clipped to this many metres, so the tracker stops fighting a steady offset (K.15 to K.18: about -1.4 m on every lap at the S entry, the offs grow from it); event-scoped, 0 = off")
    ap.add_argument("--optimum-pedal-blend", type=float, default=0.0, help="plan L K16 (with --optimum-accel-law): brake and throttle are blended in and out over this speed band (m/s, 1.0) instead of switching at 0.3 m/s over or under the plan; ends the brake pulses inside braking zones (0 = switching, the base)")
    ap.add_argument("--optimum-unwind-entry", type=float, default=0.15, help="plan L K15 (with --optimum-unwind-kappa): the throttle the unwind gate allows over the maintenance throttle while the turn still tightens (the path's curvature has not peaked within half a second ahead): 0 = maintenance only, negative = less (down to no throttle); 0.15 = the same as after the peak (the base)")
    ap.add_argument("--optimum-unwind-lat", type=float, default=0.0, help="plan K K9b: with --optimum-unwind-kappa, the gate acts only where the lateral demand u^2 x |kappa| is at least this (m/s2): the 1940 m corner apex needs 17.5, the 3150 m chicane exit 6.3 (K.21 lost 0.33 s there to the gate); 0 = everywhere")
    ap.add_argument("--optimum-learn-load", action="store_true", help="plan J: --optimum-learn judges an axle slide by the load-weighted grip of its two wheels (the loaded outer wheel decides) instead of the plain mean; the plain mean counts the unloaded inner wheel (grip near 0 in every corner), which marked every corner section as sliding (H.110, H.111)")
    ap.add_argument("--optimum-fuel-scale", type=float, nargs=3, default=None, metavar=("L_FULL", "L_LIGHT", "SCALE_LIGHT"), help="plan I: the plan speed scale follows the fuel in the tank, read from game memory at each lap start (gtr2_driving/wear.py): 1 at L_FULL litres or more, SCALE_LIGHT at L_LIGHT or less, linear between (a light car holds a faster plan: I.5/I.8 at 16 L held 1.08 where 50 L held 1.06); logged as an OPTIMUM event; off by default")
    ap.add_argument("--optimum-lat-max", type=float, default=0.0, help="plan H: the friction ellipse's lateral limit, m/s2, for --optimum-brake-decel's rebuilt zones and --optimum-brake-guard (0 = straight-line braking, as before; the logs peak at about 20)")
    ap.add_argument("--optimum-unwind-ellipse", type=float, default=0.0, help="plan L K9c: the K9 unwind gate caps the throttle at what the friction ellipse of the measured lateral acceleration leaves at this lateral limit (m/s2), never under the K9 cap; the gate follows the car, not the planned curvature (0 = off)")
    ap.add_argument("--optimum-unwind-room", type=float, default=0.0, help="plan L K9d: with --optimum-unwind-ellipse, the extra throttle is scaled by the predicted room to the outside edge over the next second (path room minus the outside offset minus its drift x 1 s): none under 0.5 m, all at 0.5 + this (m); 0 = off")
    ap.add_argument("--optimum-gear-own-power", action="store_true", help="plan L K28: the upshift rules read the throttle and brake this model sent last, not the base driver's; without it the limiter rule waits while the base driver lifts and the car sits on the rev limiter at full throttle")
    ap.add_argument("--anti-stall-live", type=float, default=0.0, metavar="RPM", help="plan L K34, with --anti-stall: the clutch goes in only when the revs the driven wheels impose are about to fall under RPM (or in a spin) and comes out when they are 10 % above it with the brake off; wheels too slow for the gear: a lower gear, and in 1st a launch on a slipping clutch. Replaces the press under --stall-rpm for a fixed second. 0 = off; 1400 is the value checked offline (the engine idles at 1200 to 1300)")
    ap.add_argument("--optimum-gear-predict", type=float, default=0.0, metavar="S", help="plan L K35, with --optimum-gear-ahead: a change up at the limiter, or any change by the thrust model, is made only if driving both choices forward against the plan ahead (torque, interruption, next braking, tyres) shows it gains at least S seconds. 0 = off; 0.005 is the value checked offline")
    ap.add_argument("--optimum-gear-limiter-cost", type=float, default=0.01, metavar="S", help="with --optimum-gear-predict: what a second on the rev limiter counts as, in seconds of lap time (a preference, not physics: no driver sits on the limiter when there is time to change)")
    ap.add_argument("--optimum-gear-corner-predict", type=float, default=0.0, metavar="S", help="plan L K36 (with --optimum-gear-ahead): take the lower of two gears for a corner only if driving both out of it along the plan shows a gain of at least S seconds (0.012: above the error of the prediction); 0 = off")
    ap.add_argument("--flare-guard", type=float, default=0.0, metavar="RATIO", help="plan L K33: no limiter upshift and no change by the thrust model while they are above RATIO x the revs the driven wheels imply in this gear (clutch in with the throttle open; every gear, unlike --limiter-sanity; wheelspin does not trip it). 0 = off; 1.5 is the value checked offline")
    ap.add_argument("--optimum-gear-shift-rpm", type=float, default=0.0, metavar="RPM", help="plan L K29, with --optimum-gear-own-power: change up only when the revs are about to reach RPM (just under the limiter), not at the thrust model's 0.95 of it (0 = off)")
    ap.add_argument("--optimum-learn-high", type=float, default=1.12, help="plan 12 section 59.2: the highest section speed factor learning may reach (1.12 until 2026-12-18; two Imola sections reached it in practice)")
    ap.add_argument("--optimum-rear-cap", type=float, default=0.0, metavar="MAX", help="plan M M3: practice saves the rear axle's at-limit grip and which 250 m sections are rear-limited; qualifying measures the rear live and raises the frozen factor of rear-limited sections by sqrt(qualifying rear / practice rear), at most 1 + MAX, within --optimum-learn-high (gtr2_driving/optimum/capability.py; 0 = off)")
    ap.add_argument("--optimum-learn-step", type=float, default=0.015, help="plan 12 section 59.2: --optimum-learn-sustained moves a factor by at most this much a lap")
    ap.add_argument("--optimum-learn-sustained", type=float, default=0.0, metavar="GAIN", help="plan L K32, with --optimum-grip-plan: after each learning lap move a section's factor by GAIN x (lowest 0.3 s mean grip of the worse axle while cornering - --optimum-sustained-target), at most 1.5 %% a lap, 0.95 to 1.12, from the plan J factors of the first flying lap; a section without sustained cornering keeps its factor; 0 = plan J's single lowest front reading")
    ap.add_argument("--optimum-sustained-low", type=float, default=0.5, help="--optimum-learn-sustained: a section is slowed only where an axle's sustained grip falls under this; between it and the target the factor stays")
    ap.add_argument("--optimum-sustained-target", type=float, default=0.78, help="--optimum-learn-sustained: the sustained grip it steers to (the tyres' side force peaks at about 0.6)")
    ap.add_argument("--optimum-learn-unloaded", action="store_true", help="plan L K30, with --optimum-grip-plan: a section where the car never corners hard counts as full spare grip (factor up), not as no change; else the braking point there jumps by 12 m as the lateral passes 8 m/s^2 or not")
    ap.add_argument("--optimum-gear-top-lat", type=float, default=0.0, metavar="A", help="plan L K28, with --optimum-gear-stay: no lower gear for a corner if the plan still corners harder than A m/s^2 where that gear runs out of revs (0 = off)")
    ap.add_argument("--optimum-wide-ahead", type=float, default=0.0, help="plan L K26: with --optimum-ease, the wide easing acts on where the car will be this many seconds ahead at its present outward drift, not on where it is (0 = off)")
    ap.add_argument("--optimum-line-trial", type=int, default=0, metavar="SEED", help="plan L K39, an experiment for practice, not a driving model: each flying lap from the second shifts the line by up to 0.25 m at the entry, apex and exit of every corner by a seeded pattern, laps in mirrored pairs; read with scripts/gtr2-line-trial.py (0 = off)")
    ap.add_argument("--optimum-brake-lead", type=float, default=0.0, help="plan M (review 2026-12-21 evening, item 4): while the driver's own brake is on, the steering feedforward reads the path curvature this many seconds further ahead (only where that adds lock toward the coming turn), fading out over 0.3 s after the release: lock moves into the phase where the loaded front still turns the car (perturbation identification: about 75 %% of its effect at high lock under braking, near none just after the release). 0 = off")
    ap.add_argument("--optimum-brake-lead-alt", action="store_true", help="with --optimum-brake-lead: on only on even flying laps after --optimum-learn-laps (a paired diagnostic within one session); logged per lap")
    ap.add_argument("--optimum-throttle-dither", type=float, default=0.0, help="plan M (2026-12-21), an identification instrument, not a driving model: from flying lap 1, random holds of 0.3-0.6 s trim the throttle by this fraction (half of the holds, seeded per session) while the steering command is over 0.10 and the car is on the throttle, to measure what trimming buys in path error and costs in speed at lock; logged as the full-log columns thr_dither and thr_hold. A negative value adds that much throttle (capped at full) in those holds instead. 0 = off")
    ap.add_argument("--optimum-steer-dither", type=float, default=0.0, help="plan M (review 2026-12-21 evening), an identification instrument, not a driving model: from flying lap 1 a random piecewise-constant steering offset of -AMP, 0 or +AMP (each held 0.15-0.40 s, seeded per session) is added to the tracker's command, so the response to steering can be measured free of the feedback loop (logged as the full-log column dither). 0 = off")
    ap.add_argument("--optimum-line-trial-three", type=float, default=0.0, metavar="M", help="with --optimum-line-trial: each flying lap from the second shifts each place by -M, 0 or +M metres (every three laps each once) and leaves the planned speeds alone; gtr2-line-trial.py --three reads it (0 = the mirrored 0.25 m pattern)")
    ap.add_argument("--optimum-speed-pattern", nargs=3, default=None, metavar=("PATTERN", "AMP", "FIRST"), help="plan M, confirmation of a speed trial, not a driving model: after --optimum-learn-laps laps alternate between the planned speed with the per-corner PATTERN (one letter a corner: u = 1+AMP, d = 1-AMP, 0 = unchanged) and the flat plan; FIRST 0 starts with the pattern, 1 with the flat lap")
    ap.add_argument("--optimum-time-learn", type=float, nargs=2, default=None, metavar=("DELTA", "STEP"), help="plan M: learn each corner's planned speed from its time: after --optimum-learn-laps laps come in mirrored pairs at multiplier x (1 +- DELTA), and each corner steps STEP towards the faster side (0.96..1.04); the multipliers go into the event memory and qualifying starts with them")
    ap.add_argument("--optimum-time-alt", type=float, default=0.0, metavar="ADD", help="plan M diagnostic, qualifying only (with --optimum-event-load): on half of the flying laps (order ABBA from lap 2), plan ADD faster (0.01 = 1 %%) in the corners whose practice multiplier reached the most the lap pairs allow; which lap starts is drawn with the seed; off by default")
    ap.add_argument("--optimum-approach", type=float, nargs=2, default=None, metavar=("START", "STEP"), help="plan Passport, for a speed plan never driven: practice plans every corner at most START of the plan, then at most 1+STEP times the fastest it has driven there cleanly; after an off-track one STEP lower and held. The ceilings go to the event memory and hold in its later sessions")
    ap.add_argument("--optimum-holdback-release", action="store_true", help="plan Passport change 10 (with --optimum-approach and --optimum-learn): the section learner may raise a section the approach ceiling holds, since the ceiling bounds the speed asked by itself; a section held by a plan scale (cold tyres) still may not rise")
    ap.add_argument("--optimum-approach-grip-under", type=float, default=0.0, metavar="U", help="with --optimum-approach-grip: a fall of the front grip reading steps a cell back only where the reading is also under U (0.65: still near the tyre curve's peak, 0.6); 0 = any reading")
    ap.add_argument("--optimum-approach-grip", type=float, default=0.0, metavar="DROP", help="plan Passport change 11 (with --optimum-approach): where the front grip reading has fallen DROP under what the same 25 m read on its second and third flying passes, with the car faster there, the ceiling goes a step back and holds (0.15; 0 = off)")
    ap.add_argument("--optimum-approach-driven", action="store_true", help="plan Passport change 12 (with --optimum-event-load, after a practice with --optimum-approach): ask no more in any 25 m than practice asked there and drove cleanly, not the step over it that the saved ceiling allows")
    ap.add_argument("--optimum-approach-driven-over", type=float, default=0.0, metavar="X", help="with --optimum-approach-driven: ask up to this share over what practice drove cleanly (0.007: half the approach's own step), never above the ceiling practice saved, so a held place stays held; 0 = as driven")
    ap.add_argument("--optimum-approach-room", type=float, nargs=2, default=None, metavar=("ROOM", "LOSS"), help="with --optimum-approach: a pass with under ROOM m of track beside the car, LOSS m or more less than an earlier pass of the place kept, counts as trouble (0.5 0.4)")
    ap.add_argument("--optimum-approach-faster", type=float, default=0.0, metavar="STEP", help="plan Passport change 15 (with --optimum-approach): a 25 m cell whose last pass kept within 1 m of the line with over 1 m of road, followed the ask, lost no grip and was never in trouble climbs STEP over it instead of the approach's own step (0.03)")
    ap.add_argument("--optimum-approach-retry", action="store_true", help="with --optimum-approach: a clean pass that makes good the speed that failed wipes that trouble, so a cell is held only when the failure comes back before that")
    ap.add_argument("--optimum-approach-carry", type=float, default=0.0, metavar="X", help="with --optimum-approach: a 25 m cell the car gets this share less out of than it once did, though asked as much (0.04), sends the 100 m before it back to what was asked on that better pass, held: a braking zone is not certified by its own speed alone (0: off)")
    ap.add_argument("--optimum-approach-window", type=float, default=0.0, metavar="S", help="with --optimum-approach: a corner timed whole (100 m before to 150 m after its cornering) that a pass takes S seconds or more longer than the best, asked more, sends what was asked more back to that best pass, held the second time (0.05); experimental")
    ap.add_argument("--optimum-approach-lift", type=float, default=0.0, metavar="S", help="with --optimum-approach: a pass of a corner on which the slide easing took S seconds of full throttle more than it usually does there counts as trouble: the car got through on the throttle controller, not on the speed (0: off)")
    ap.add_argument("--optimum-approach-recheck", action="store_true", help="plan Passport change 13 (with --optimum-approach): a hold that rests on the path error alone is withdrawn when two later passes, slower at the spot, were off the line by the same amount (the speed was not the cause); a larger error still counts")
    ap.add_argument("--optimum-gear-to-brake", type=float, default=0.0, metavar="S", help="plan Passport change 14 (with --optimum-gear-ahead): take the lower of two gears for a corner only if it gains S seconds over the run to the next braking point, on the plan as it now stands (replaces --optimum-gear-corner-predict's forecast, which stops after 3 s and holds both cars at a plan saved on the first flying lap)")
    ap.add_argument("--optimum-cold-factors", action="store_true", help="plan Passport, with --optimum-cold-scale and --optimum-event-load: the speed increases practice learned by section (grip factors, and any raise of unfinished sections) are also applied only as far as the rear tyres have warmed")
    ap.add_argument("--optimum-cold-scale", action="store_true", help="plan M, with --optimum-time-learn in an event: in qualifying or race apply the learned speed increases only as far as the rear tyres have warmed, from their temperature at practice's first flying lap (0) to the lowest at its learning laps (1); off by default")
    ap.add_argument("--optimum-time-bold", type=float, default=0.0, metavar="SECONDS", help="plan M time learner: a lap pair that says a corner's faster or slower speed by more than this many seconds (per probe) moves it two steps, still under its cap; 0 = one step always (default)")
    ap.add_argument("--optimum-time-agree", type=float, default=0.0, metavar="NOISE", help="plan M time learner: a corner moves two steps where the mean of all its judged lap pairs (at least two) points the same way as the last pair and is over two errors from zero, NOISE being the scatter of a pair's time difference in seconds (0.060 measured, one value for all corners); still under its cap; 0 = one step always (default)")
    ap.add_argument("--optimum-time-hold", action="store_true", help="plan M time learner: both laps of a pair drive the section factors of its start, while the learner goes on updating them; a cut after an incident applies at once and the corners it touches are not timed in that pair; off by default (without it the factors change within a pair)")
    ap.add_argument("--optimum-time-seed", type=int, default=None, metavar="N", help="plan M: the seed of the time learner's probe signs; default: drawn per run and recorded in the run file (give it to repeat a run)")
    ap.add_argument("--optimum-time-learn-from", type=int, default=0, metavar="LAPS", help="plan M: the time learner's pairs start after this many flying laps (default: after --optimum-learn-laps); earlier than that, the section factors keep learning beside it")
    ap.add_argument("--optimum-speed-test", type=float, nargs=3, default=None, metavar=("AMP", "FIRST", "TAU"), help="plan Passport, practice (with --optimum-event-save) or a test session after it (with --optimum-event-load): for six flying laps from lap FIRST each corner region is asked AMP less, as planned or AMP more, after every ceiling; a region keeps the level that was quicker than as planned by more than TAU seconds, added to the event's memory; with --optimum-speed-trim too it is a second round, asking each level around what the first test kept, within 3 %% of the plan (speedtest.py)")
    ap.add_argument("--optimum-speed-trim", action="store_true", help="plan Passport, attempts (with --optimum-event-load): ask each corner region what practice's speed test kept for it")
    ap.add_argument("--optimum-speed-margin", type=float, default=0.0, metavar="X", help="plan Passport, attempts (with --optimum-event-load): ask X more than planned everywhere, after every ceiling, without a speed test (0.015; the control for --optimum-speed-trim); 0 = off")
    ap.add_argument("--optimum-speed-probe", type=float, nargs=2, default=None, metavar=("SEED", "AMP"), help="plan Passport, an experiment on the speed asked, not a driving model: from the third flying lap each corner region's speed, after every ceiling, is multiplied by 1-AMP, 1 or 1+AMP, every three laps each once; scripts/gtr2-line-trial.py --speed AMP reads what each corner's speed is worth")
    ap.add_argument("--optimum-speed-trial", type=float, nargs=2, default=None, metavar=("SEED", "AMP"), help="plan M, an experiment for practice, not a driving model: after --optimum-learn-laps every corner of the plan is driven with its planned speed times 1+AMP or 1-AMP, drawn from SEED, in laps mirrored in pairs; the learned factors stay fixed, so the time each corner gains or loses is measured causally")
    ap.add_argument("--optimum-factorial", type=float, nargs=3, default=None, metavar=("S", "AMP", "DV"), help="plan M (brief 2026-12-21 day), an experiment for practice, not a driving model: after --optimum-learn-laps the flying laps cycle ABCDDCBA at the corner nearest S m: A the base, B the line (entry AMP m to the inside, apex AMP m to the outside), C the speed shape (entry x(1-DV), apex and exit x(1+DV)), D both; the learned factors stay fixed")
    ap.add_argument("--optimum-release-trial", type=float, default=0.0, metavar="HOLD", help="plan M (brief 2026-12-21), an experiment for practice, not a driving model: on flying laps 1, 4, 5, 8, 9 (ABBA pairs) the last 0.25 of brake comes off over HOLD seconds while the throttle is low and the car is turning (|steer| > 0.08), more front load in the coast before the minimum; other laps unchanged (0 = off)")
    ap.add_argument("--optimum-line-shift", default=None, metavar="FILE", help="plan L K39: drive every lap on the line moved by the shifts gtr2-line-trial.py --shifts wrote, applied exactly as the trials did (after the braking zones are built)")
    ap.add_argument("--optimum-slide-time", type=float, default=0.0, metavar="S", help="plan L K38 (with --optimum-learn): a section counts as an incident when one slide (axle grip under 0.5, the rear only off the power) lasts S seconds (0.2); 0 = the old count of 10 control loops added up over the section, whose length depends on the loop rate")
    ap.add_argument("--optimum-unwind-ahead", type=float, default=0.0, metavar="V", help="plan L K37 (with --optimum-unwind-grip): also before the tightest point, while the plan stays at least V m/s over the car's speed for the next half second: a turn of nearly constant radius otherwise holds the throttle at the K9 cap all the way through (0 = off)")
    ap.add_argument("--no-fuel-guard", action="store_true", help="do not end the session at the line when the fuel left would not cover another lap (plan 12 section 59)")
    ap.add_argument("--optimum-wide-room", type=float, default=0.0, metavar="M", help="plan L K45: the throttle easing for running wide starts later where the track's edge is farther away, keeping M metres between the car's centre and the edge (0 = by the path error alone)")
    ap.add_argument("--optimum-traction-sup", type=float, default=None, metavar="M", help="plan 12 section 59.10 (K48): --optimum-traction's extra power only up to the highest throttle level whose 1.5 s rollout (path-tracking point mass, measured front limit) keeps M metres inside the room (0.5; without it, off)")
    ap.add_argument("--optimum-traction-room", type=float, default=0.0, metavar="M", help="plan 12 section 59.3 (K47): --optimum-traction's extra power only while the offset predicted 0.5 s ahead leaves M metres to the edge, fading to none at it (0.8; 0 = off)")
    ap.add_argument("--optimum-traction", type=float, default=0.0, metavar="SHARE", help="plan L K43: past the turn's tightest point allow the throttle both axles can carry now, computed from the wheels' loads and side forces, at this share of the measured peak force (0.96; 0 = off)")
    ap.add_argument("--optimum-room-power", type=float, default=None, metavar="M", help="plan L K46: limit --optimum-traction to the acceleration with which the car still fits on the track over the next second, keeping M metres between its centre and the edge (0 is a valid value; without it, off)")
    ap.add_argument("--optimum-light-wheel", action="store_true", help="plan L K44: with a driven wheel off the ground the throttle may only rise slowly, until both carry load again")
    ap.add_argument("--optimum-unwind-grip", type=float, default=0.0, help="plan L K25: past the turn's tightest point the K9 unwind gate also allows the throttle the tyres have left: none when the worse axle's load-weighted grip is at 0.6 (the measured peak of the tyre curve), all of it at this level; never under the K9 cap; not on the out-lap (0 = off)")
    ap.add_argument("--optimum-early-throttle", type=float, default=0.0, metavar="G", help="with --optimum-unwind-grip: from the second flying lap every corner region starts with all the spare exit throttle already at grip reading G; a region whose pass had more than 0.2 s of that pass's throttle taken back by the easing goes back to the usual level for the rest of the session (0.75; 0 = off)")
    ap.add_argument("--optimum-early-throttle-below", type=float, default=0.0, metavar="V", help="with --optimum-early-throttle: a corner whose planned minimum speed is V m/s or more gets no early throttle (2026-12-30; 0 = every corner is tried). Read off one car on two tracks, experimental")
    ap.add_argument("--optimum-unwind-grip-inside", type=float, default=0.0, metavar="G", help="with --optimum-unwind-grip: while the car is on or inside its line, all of the spare throttle is allowed already at grip reading G, rising back to --optimum-unwind-grip as the car is, or in 0.5 s would be, 0.5 m outside it (0 = off)")
    ap.add_argument("--optimum-unwind-under", type=float, default=0.0, help="plan L K9e: with --optimum-unwind-ellipse, the extra throttle applies only while the car is at least this far (m/s) under the plan's speed here; the plan is the feasible speed on the line, so the release cannot carry the car over it (0 = off)")
    ap.add_argument("--optimum-min-learn", type=float, default=0.0, help="plan L K12: event-scoped brake-target learner (with --optimum-accel-law): after each pass of a plan corner minimum, the braking target there rises by this gain x (plan minimum - the car's lowest speed within 80 m after it), 0 to 2.5 m/s, lowered again when the car overshoots; nothing is kept after the run (0 = off)")
    ap.add_argument("--optimum-brake-live", type=float, default=0.0, help="plan L K13 (with --optimum-accel-law): the threshold deceleration behind the brake map and the braking onset is the car's own, measured this run at a held threshold pedal, x this margin (0.97), 11 to 15 m/s2; it follows fuel and tyres and is not kept after the run (0 = the fixed map, 12.52)")
    ap.add_argument("--optimum-brake-decel", type=float, default=0.0, help="--optimum-pedals: rebuild each braking zone of the plan from this deceleration (m/s2), keeping the corner minimums (0 = off)")
    ap.add_argument("--optimum-event-save", default=None, metavar="NAME", help="practice of one event: when --optimum-learn-laps ends, write the learned section factors to gtr2_ui/runs/NAME (gtr2-explore.py --event deletes it when the event is over)")
    ap.add_argument("--optimum-event-load", default=None, metavar="NAME", help="qualifying of the same event: start with the section factors practice wrote to gtr2_ui/runs/NAME (it must exist and be of this track, car, path and plan) and learn nothing more")
    ap.add_argument("--optimum-learn-part", type=float, default=0.0, help="--optimum-learn: raise a section only where the throttle was partial for more than this share of its loops in the lap, with no slide or wide lift (0 = every settled section)")
    ap.add_argument("--optimum-learn-time", type=float, default=0.0, help="plan M: a practice raise is judged by elapsed time: when the lap after a section was raised took more than SEC longer over that section and the next (exit and straight) than the lap before it, the raise is undone and the section raised no more this session (0 = off)")
    ap.add_argument("--optimum-wn", type=float, default=2.5, help="the tracker's target closed-loop lateral bandwidth, rad/s (tracker.WN 2.5)")
    ap.add_argument("--optimum-steer-tau", type=float, default=0.0, help="plan M: the preview of the tracker's steering feedforward, s (0 = tracker.TAU 0.30, plan C's start value, never varied; the measured steering lag is about 0.1 to 0.15 s)")
    ap.add_argument("--optimum-steer", action="store_true", help="--optimum-path: the tracker steers the flying laps (the driver keeps the pedals, and takes the steering back past --horizon-off metres or --horizon-beta degrees of sideslip)")
    ap.add_argument("--plan-file-flying", action="store_true", help="--plan-file only on flying laps: the out lap (cold tyres and brakes) keeps the driver's own live target (plan G session 3.1: an out-lap off-track at full plan speed); off = the plan on every lap")
    ap.add_argument("--fgrip-steer", type=float, default=0.0, help="--follower designed with the wheel data (--dyn): when the front tyres' measured grip falls below this fraction, the steering command is scaled by grip / this, so the front tyres are not pushed further into saturation at turn-in (0 = off; about 0.9 to test)")
    ap.add_argument("--gear-cooldown", type=float, default=1.5, help="seconds after a shift before the gear optimiser may shift again (default 1.5; it was 0.35 until 28 Nov, which let the choice hunt, about 65 shifts per lap); a downshift under the brake and a rev-limiter upshift use their own shorter gaps")
    ap.add_argument("--limiter-sanity", type=float, default=0.5, help="the rev-limiter upshift (gear 3 and up) only fires when the rpm the speed and gear imply is above this share of the rev limit (0 = off). Default 0.5 since 2026-12-06: after a shift the clutch is in at full throttle and the engine flares to the limiter (7433 rpm) at 10 to 13 m/s, which made the rule upshift 4-5-6 and back on the out lap; it was off by default before")
    ap.add_argument("--apex-shift", type=float, default=0.0, help="metres of lateral aim offset (positive = physical left) between --apex-from and --apex-to lap distance: a wider arc through the apex (0 = off, as before)")
    ap.add_argument("--apex-from", type=float, default=1150.0, help="lap distance (m) where --apex-shift starts")
    ap.add_argument("--apex-to", type=float, default=1200.0, help="lap distance (m) where --apex-shift ends")
    ap.add_argument("--apex-taper", type=float, default=0.0, help="metres after --apex-to over which the --apex-shift eases linearly back to zero (0 = a step at --apex-to, as before)")
    ap.add_argument("--slide-release", type=float, default=0.0, help="degrees of slide (direction of travel against heading) above which the brake is released to zero while it is above 0.2 (0 = off, as before): the reactive turn-in test")
    ap.add_argument("--st-yaw-damp", type=float, default=0.0, help="--follower designed: yaw-rate damping of the designed law, degrees per second per unit of steering (0 = off, as before; 90 = the pursuit's damping); a test of whether damping the yaw rate removes the delay-limited oscillation")
    ap.add_argument("--st-lat-scale", type=float, default=1.0, help="--follower designed: multiplies the lateral (position) term of the designed law, which weakens with speed (1.0 = as before; a test of whether the weak position correction at speed causes the drift off the line)")
    ap.add_argument("--st-head-ahead", type=float, default=0.0, help="--follower designed: the heading error is measured to the line this many metres ahead (0 = the nearest waypoint, as before); the nearest waypoint lags the heading at the entry of a bend")
    ap.add_argument("--st-zeta",type=float, default=0.8, help="--follower designed: damping ratio")
    ap.add_argument("--st-k", type=float, default=1.0, help="--follower stanley: cross-track gain (1/s)")
    ap.add_argument("--st-ks", type=float, default=3.0, help="--follower stanley: speed softening of the cross-track term (m/s)")
    ap.add_argument("--st-ff", type=float, default=1.0, help="--follower stanley: scale of the curvature feed-forward")
    ap.add_argument("--st-preview", type=float, default=0.45, help="--follower stanley: seconds ahead the curvature is read for the feed-forward")
    ap.add_argument("--st-damp", type=float, default=90.0, help="--follower stanley: yaw-rate error damping, degrees per second per unit of steering")
    ap.add_argument("--wheelbase", type=float, default=2.7, help="wheelbase in metres, for --follower stanley")
    ap.add_argument("--line-smooth", type=int, default=0, help="passes of racing-line smoothing (0 = follow the AIW line as it is); a smoother line has lower curvature, so the speed planner allows more speed")
    ap.add_argument("--line-smooth-zones", type=float, nargs="+", default=[], help="with --line-smooth: smooth the line only inside these lap-distance ranges FROM TO [FROM TO ...] in metres (the file line elsewhere); the AI takes the 3000 m chicane at a radius of about 60 m where the file line has 24 m")
    ap.add_argument("--line-pin", type=float, default=0.0, help="with --line-smooth: keep the AIW line where the corner radius is under this many metres (tight chicanes have kerbs and bollards inside; 0 = smooth everywhere)")
    ap.add_argument("--line-margin", type=float, default=1.8, help="metres to stay inside the road edges when --line-smooth moves the line")
    ap.add_argument("--shift-rpms", type=float, nargs="+", default=None, metavar="RPM", help="upshift rpm for each gear (1>2, 2>3, ...), e.g. from gtr2-shift-points.py; overrides --shift-rpm")
    ap.add_argument("--dyn", action="store_true", help="real-time wheel monitoring: ease the throttle on driven-wheel slip and the brake on a locking wheel; replaces the per-gear throttle caps and the steering ease")
    ap.add_argument("--dyn-slip", type=float, default=0.10, help="--dyn: rear/front wheel speed excess (beyond the rolling baseline) the throttle tolerates before easing (default 0.10)")
    ap.add_argument("--dyn-brake-slip", type=float, default=0.12, help="--dyn: wheel slip against the car's speed the brake tolerates before easing (default 0.12)")
    ap.add_argument("--dyn-rear-brake-slip", type=float, default=0.25, help="--dyn: wheel slip against the car's speed the REAR axle tolerates under braking before the brake eases (the rear runs about 0.1 slow in every hard stop)")
    ap.add_argument("--dyn-gain", type=float, default=6.0, help="--dyn: pedal cut per unit of slip above the tolerance (default 6)")
    ap.add_argument("--dyn-rear-grip", type=float, default=0.0, help="--dyn: a rear tyre with a grip fraction below this while braking cuts the brake to --dyn-rear-brake-cut (0 = off; the front tyres already do this at --dyn-grip)")
    ap.add_argument("--dyn-rear-brake-cut", type=float, default=0.3, help="--dyn-rear-grip: the brake scale used when a rear tyre has lost its grip")
    ap.add_argument("--dyn-grip", type=float, default=0.4, help="--dyn: a driven (or front, braking) wheel with a grip fraction below this also cuts the pedal")
    ap.add_argument("--dyn-recover", type=float, default=3.0, help="--dyn: how fast a cut pedal comes back, fraction per second (default 3)")
    ap.add_argument("--trail-circle", type=float, default=0.0, help="friction circle for the brake: the brake pedal is scaled by sqrt(1 - (lateral acceleration / this)^2), lateral acceleration = speed x yaw rate, so the car finishes its braking as the steering comes on (a driver trail-brakes only as far as the tyres have grip left over from cornering; without Stability Control the Imola first corner spun at 1.2 push with the brake held through the turn-in); m/s^2, 0 = off, about 11 to 14")
    ap.add_argument("--brake-rise", type=float, default=0.0, help="the brake pedal may rise at most this fast, pedal units per second (0 = no limit, the pedal jumps from 0 to the gain-set value in one step); a real driver rolls onto the brake in 0.2 to 0.4 s so the weight moves to the front tyres first; about 3 to 5")
    ap.add_argument("--curv-span", type=float, default=12.0, help="--live: metres of line over which the planner measures the turn (curvature); a longer span smooths the waypoint noise of the file line and gives a larger local radius, so a higher corner speed, but starts slowing earlier and flattens tight corners")
    ap.add_argument("--meta-clean-climb", action="store_true", help="--session-laps: after a clean lap that is not faster than the best (the Soft tyres wear, so a later lap at a higher push can be slower), the next push climbs from the push just driven, not from the push of the best lap")
    ap.add_argument("--brake-kin", type=float, default=0.0, help="--live: kinematic braking, the pedal is at least (v^2 - vc^2) / (2 d) / this, the deceleration needed to reach the limiting corner's speed vc at its distance d, m/s^2 the car delivers at a full pedal (the measured braking envelope is 14 to 17); 0 = off")
    ap.add_argument("--ellipse", action="store_true", help="--live: the planner's braking envelope uses the friction ellipse (forward-backward planning with a g-g-v limit): the deceleration available towards a corner is reduced by the cornering load already used there, so the plan brakes before the turn-in and the kinematic brake follows that profile (the standard minimum-time speed profile of the autonomous-racing literature)")
    ap.add_argument("--kin-dmin", type=float, default=12.0, help="--brake-kin with --ellipse: distance ahead (m) over which the profile slope is taken")
    ap.add_argument("--kin-window", type=float, default=4.0, help="--brake-kin with --ellipse: the feedforward pedal acts when the car is within this many m/s of the planned speed (or above it)")
    ap.add_argument("--kin-lead", type=float, default=0.0, help="--brake-kin: metres before the corner by which the speed must be reached")
    ap.add_argument("--kin-min", type=float, default=1.5, help="--brake-kin: the least required deceleration (m/s^2) that starts the pedal")
    ap.add_argument("--stuck-launch", action="store_true", help="--recover: reverse and pull away with the engine speed held at --stuck-rpm and the clutch pedal slipped (wheel device), not a flat 0.6 throttle: with Auto Clutch off a stuck car in reverse or 1st on grass would not move")
    ap.add_argument("--stuck-rpm", type=float, default=0.55, help="--stuck-launch: engine speed to hold, share of the rev limit")
    ap.add_argument("--steer-scale-low", type=float, default=0.0, help="analog: steering scale (share of the lock) at low speed on the track, 0 = off; falls to --analog-steer between --steer-low-v1 and --steer-low-v2 m/s. The hairpins need more than the 0.6 of the lock: a car at 14 m/s turned on a 27 m radius where the track asked for 20")
    ap.add_argument("--steer-low-v1", type=float, default=15.0)
    ap.add_argument("--steer-low-v2", type=float, default=30.0)
    ap.add_argument("--raw-cap", type=float, default=0.0, help="--live: cap the planned corner speed at (1 + this) times the corner speed of the unsmoothed file line (0 = off); the smoothed line (--line-smooth) allows 33 percent more speed than the file line at the Imola chicane near 1100 m, which the car cannot take")
    ap.add_argument("--warmup", type=float, default=0.0, help="tyre warm-up: weave this many metres either side of the aim line on the out lap, on stretches planned faster than --warmup-vmin (0 = off)")
    ap.add_argument("--warmup-vmin", type=float, default=55.0)
    ap.add_argument("--warmup-period", type=float, default=70.0, help="--warmup: metres per weave cycle")
    ap.add_argument("--trail-floor", type=float, default=0.0, help="--trail-circle: the lowest brake scale (0 = the brake may be fully released)")
    ap.add_argument("--trail-min-speed", type=float, default=0.0, help="--trail-circle: the limiter acts only above this speed in m/s (0 = from 12 m/s, as before); isolates the limiter from the pit chain")
    ap.add_argument("--designed-curve", type=float, default=0.0, help="--follower designed: speed curve on the steering command: the road angle the grip allows at each speed, atan(wheelbase x this multiplier x 12 m/s^2 / v^2), divided by the steering gain at that speed, is the largest command (0 = off; 1.0 = the simulator's 12 m/s^2 grip; a single sensitivity multiplier, 50 percent is the neutral point in the plan of 2026-11-25)")
    ap.add_argument("--designed-cap", type=float, default=0.0, help="--follower designed: cap on the magnitude of the steering command above --designed-cap-speed (0 = off). The designed gains divide by the speed steering gain, so at 46 m/s a 23 deg heading error already commands about -0.9 (the 2026-11-25 lap-1 spin)")
    ap.add_argument("--designed-cap-speed", type=float, default=35.0, help="--designed-cap: the speed above which the cap applies (m/s)")
    ap.add_argument("--yaw-rise-cut", type=float, default=0.0, help="drive cut while the yaw rate is rising fast: the drive is scaled by 1 - K x (yaw acceleration - 0.5 rad/s^2), measured from the game's yaw rate (0 = off); the 2026-11-25 log had full throttle as the brake came off at 2467 m and yaw went from 15 to 41 deg/s by 2492 m")
    ap.add_argument("--throttle-circle-gear-max", type=int, default=0, help="--throttle-circle acts only in this gear or lower (0 = every gear): the chicane at 3100 m is taken in 2nd gear, where the throttle step breaks the rear loose; a global circle cost 1.2 to 2.5 s in queue 56")
    ap.add_argument("--throttle-circle", type=float, default=0.0, help="friction circle on the throttle: the drive is scaled by sqrt(1 - (v x yaw rate / this)^2) in m/s^2 (0 = off); a throttle step in a corner with lateral load left over the grip breaks the rear loose (2026-11-25 log: full throttle at 36 m/s when the brake came off at 2467 m, sideslip -2.5 to -4.5 deg and yaw 41 deg/s at 2492 m)")
    ap.add_argument("--dyn-min", type=float, default=0.25, help="--dyn: lowest throttle scale")
    ap.add_argument("--dyn-min-brake", type=float, default=0.3, help="--dyn: lowest brake scale")
    ap.add_argument("--live", action="store_true", help="live grip model: cornering and braking limits scale with the measured tyre load (downforce) and adapt while driving from the tyres' grip fraction, wheel lock and impacts (needs --dyn's wheel data); replaces --lat-accel and --decel on the racing line")
    ap.add_argument("--live-adapt", action="store_true", help="--live: also adapt the base grips while driving (unstable so far: the braking grip collapses to its floor; off by default)")
    ap.add_argument("--live-fit", action="store_true", help="--live: fit the downforce coefficient from tyre load against speed while driving instead of using --live-k")
    ap.add_argument("--live-brake-k", type=float, default=0.0, help="--live: how much braking grip grows with speed (0: constant; measured braking did not grow with speed)")
    ap.add_argument("--slow-zone", type=float, nargs=3, action="append", metavar=("FROM", "TO", "FACTOR"), default=[], help="scale the cornering limit by FACTOR between these lap distances (metres); may be given several times (the Imola chicane at about 3120 m); with --live or the plain planner")
    ap.add_argument("--car-key", default="", help="the car's key (gt/maserati_mc12), set by gtr2-lap-check.py; used by --gear-opt to read the engine and gear files")
    ap.add_argument("--gear-cap", type=float, default=0.95, help="with --gear-opt: a gear is ruled out when the rpm the car would have in it (with the 1.04 look-ahead while accelerating) is above this share of the rev limit; 0.95 upshifts at about 6850 rpm on the MC12 (limit 7400), the torque curve says the next gear never gives more wheel force, so later is better until the limiter")
    ap.add_argument("--gear-band", type=float, nargs=2, default=None, metavar=("LO","HI"), help="with --gear-opt: the thrust choice acts only outside this rpm band, and the gear is held inside it (off by default)")
    ap.add_argument("--no-downshift-zone", type=float, nargs=2, default=None, metavar=("FROM","TO"), help="test: no downshift while the lap distance is between FROM and TO metres (upshifts and the rest unchanged; a 1150 m test of the downshift through neutral in the corner, off by default)")
    ap.add_argument("--lift-zone", type=float, nargs=2, default=None, metavar=("FROM","TO"), help="test: the throttle may not fall faster than --lift-rate inside this lap-distance range (metres)")
    ap.add_argument("--lift-rate", type=float, default=0.0, help="test: the largest fall of the throttle per second inside --lift-zone (duty units per second; 0 = off)")
    ap.add_argument("--gear-model-duty", type=float, default=0.0, help="with --gear-opt: the thrust model chooses gears only at throttle duty at or above this (0 = always, as before); below it the rpm rule decides (the hybrid test: 0.9)")
    ap.add_argument("--gear-up-hyst", type=float, default=1.10, help="with --gear-opt: an upshift must give this much more wheel thrust than the current gear (1.04 = as before); a weak upshift margin lets the car climb straight back after a downshift (the hunting)")
    ap.add_argument("--gear-down-hyst", type=float, default=1.25, help="with --gear-opt: a downshift must give this much more wheel thrust than the current gear (1.04 = the old rule)")
    ap.add_argument("--gear-first-max", type=float, default=8.0, help="with --gear-opt: no downshift into 1st above this speed, m/s (99 = the old rule)")
    ap.add_argument("--gear-opt", action="store_true", help="pick the gear with the most wheel thrust from the car's own torque curve and gear ratios (down under braking for the corner exit speed), instead of upshift at a fixed rpm and downshift below --down-rpm")
    ap.add_argument("--aim-comp-max", type=float, default=2.5, help="the most --aim-comp moves the aim point, metres")
    ap.add_argument("--aim-comp-vmax", type=float, default=1000.0, help="--aim-comp only below this speed (m/s): the fast bends were thrown off the line by it, the slow corners are where the car cuts 3 to 5 m")
    ap.add_argument("--aim-comp", type=float, default=0.0, help="move the aim point outward by this fraction of the corner-cutting a pure-pursuit aim point would do (look x turn / 8); 0 = off")
    ap.add_argument("--edge-guard", type=float, default=0.0, help="live track-limit guard: degrees of extra heading correction back towards the line per metre the car is inside --edge-room of a white line (0 = off)")
    ap.add_argument("--edge-room", type=float, default=1.0, help="--edge-guard: distance in metres from the car's side to the white line where the guard starts")
    ap.add_argument("--edge-slow", type=float, default=0.1, help="--edge-guard: target speed cut per metre inside the guard distance")
    ap.add_argument("--car-half-width", type=float, default=1.0, help="half the car's width in metres, for the white-line distance")
    ap.add_argument("--grip-map", action="store_true", help="live cornering grip map: the grip the planner uses is a factor per 20 m of lap distance that the car itself moves while driving: up a little where it carried the load near the limit with every tyre gripping and stayed on the line, down at once (on the stretch before, too) where an outer tyre slid, the car ran wide or hit something; the out lap teaches the flying lap, nothing is set per track")
    ap.add_argument("--gm-up", type=float, default=0.10, help="--grip-map: factor gain per clean pass of a 20 m bin near the limit")
    ap.add_argument("--gm-down", type=float, default=0.02, help="--grip-map: factor loss when the car slides in a bin")
    ap.add_argument("--gm-max", type=float, default=1.6)
    ap.add_argument("--gm-min", type=float, default=0.6)
    ap.add_argument("--gm-use", type=float, default=0.85, help="--grip-map: share of the planned lateral load the car must reach in a bin before the factor may rise")
    ap.add_argument("--gm-heal", type=float, default=0.04, help="--grip-map: a clean pass of a bin below 1.0 raises its factor by this much even when the grip was not used to the limit")
    ap.add_argument("--gm-sev-min", type=float, default=0.0, help="--gm-sev: severity (0 to 1) below which a slide gets no extra loss, the scale then runs from 0 at this value to 1 at zero grip (0.6: only a slide under 20 percent grip is scaled)")
    ap.add_argument("--gm-sev", type=float, default=0.0, help="--grip-map: scale the loss when the car slides by how far the grip fell (0 = fixed --gm-down per slide; 4 = a slide at zero grip costs 5 times --gm-down per bin), so a corner entered far too fast is corrected in a pass or two instead of ten")
    ap.add_argument("--gm-limit", type=float, default=0.0, help="--grip-map: factor loss on the six 20 m bins before a track-limit event (all four tyres beyond the white line)")
    ap.add_argument("--gm-slide", type=float, default=0.50, help="--grip-map: grip fraction of an outer tyre under which it counts as sliding")
    ap.add_argument("--gm-wide-outside", action="store_true", help="--grip-map: in a loaded bend only an offset to the outside counts as run wide (--gm-line); an offset to the inside no longer stops a bin healing or rising")
    ap.add_argument("--gm-line", type=float, default=1.5, help="--grip-map: metres off the line beyond which a bin counts as run wide")
    ap.add_argument("--outlap-lift-speed", type=float, default=0.0, help="live mode: the corner lift speed (--corner-lift-speed) during the out lap only (0 = the same as the timed laps): a higher lift speed for the timed laps broke in the out lap at the bend x -890, z 170 and in the first bend after the pit exit, where the maps are not learned yet")
    ap.add_argument("--outlap-brake-share-ratio", type=float, nargs=3, default=None, metavar=("R0","R1","SMIN"), help="live mode: --brake-share-ratio for the out lap only (cold tyres and brakes: a special case, not a flying lap): the timed laps can use a later braking ratio without the out lap reaching it")
    ap.add_argument("--outlap-corner-lift-rate", type=float, default=0.0, help="live mode: --corner-lift-rate for the out lap only (0 = the same as the timed laps): cold tyres and brakes make the out lap a special case")
    ap.add_argument("--lap1-slip-decay", type=float, default=0.0, help="with --lap1-slip-scale: the speed factor fades back to 1 with this time constant in seconds (default 0 = it stays for the lap; the whole-lap penalty cost 7 s a lap in laps 1 and 2, the slide is only at the bend)")
    ap.add_argument("--lap1-slip-laps", type=int, default=1, help="with --lap1-slip-scale: the number of flying laps it applies to (default 1; the speed factor carries from lap to lap; at the x -888 bend the first two flying laps slide 6 to 7 m, lap 1 alone only moved lap 2)")
    ap.add_argument("--lap1-slip-scale", type=float, default=0.0, help="live mode: the first flying lap (cold tyres still): each time a front tyre's grip falls below 0.5 (at most every 2 s) the plan speed on that lap falls to this fraction of itself, down to 0.85; 0 = off (the out lap has its own --outlap-slip-scale)")
    ap.add_argument("--outlap-slip-scale", type=float, default=0.0, help="live mode: out lap only (cold tyres and brakes make it a special case): every time a tyre's measured grip falls below 0.5 (at most once in 2 s) the out lap's planned corner speeds are multiplied by this factor for the rest of the lap (0 = off): the out lap slows down after it has shown it has less grip than planned, then the timed laps run on the maps it taught")
    ap.add_argument("--outlap-st-preview-slow", type=float, default=-1.0, help="--follower designed: --st-preview-slow for the out lap only (negative = the same as the timed laps): cold tyres make the out lap a special case, so a steering preview that suits the timed laps need not reach it")
    ap.add_argument("--outlap-scale", type=float, default=0.97, help="live mode: the out lap (before the first lap change) is driven at this share of the planned corner and braking speeds: it is not a valid lap (cold tyres), it only teaches the maps")
    ap.add_argument("--mem-decay", type=float, default=0.0, help="--grip-map memory: at the start of a session every carried grip factor below 1.0 gains this much (up to 1.0), so penalties of earlier sessions fade unless the car slides there again; a lap 1 that crawled on a penalised bin never healed it (0 = off)")
    ap.add_argument("--fresh-memory", action="store_true", help="live mode: ignore the remembered maps at the start but save what this session learned over them (a campaign's first session)")
    ap.add_argument("--shadow", action="store_true", help="shadow mode (docs/third-model-plan.md step 6): a second process runs the horizon predictive controller on the telemetry and logs what it would command beside what this driver does; nothing reaches the car; use with --follower horizon (full-rate log)")
    ap.add_argument("--horizon-steer", action="store_true", help="step 7 of docs/third-model-plan.md: on the flying laps the horizon controller (the shadow process, implies --shadow) steers; this driver keeps the pedals and the out lap, the pit lane and every recovery, and takes the steering back when there is no fresh answer, the car is far from the controller's path or slides")
    ap.add_argument("--horizon-pedals", action="store_true", help="step 8 of docs/third-model-plan.md, with --horizon-steer: the controller also drives the pedals (throttle and brake from its plan) while it has the steering; this driver's pedals come back with the steering")
    ap.add_argument("--horizon-grips", type=float, nargs="+", default=None, help="--shadow, --horizon-steer: the grip scales the controller plans under (default 0.85 0.7; 1.0 0.88 went off at 2100 m, docs/third-model-plan.md, step 7 and 8 result)")
    ap.add_argument("--horizon-off", type=float, default=4.5, help="--horizon-steer: hand the steering back when the car is this many metres from the controller's path")
    ap.add_argument("--horizon-beta", type=float, default=10.0, help="--horizon-steer: hand the steering back at this sideslip, degrees")
    ap.add_argument("--loop-hz", type=float, default=None, help="the main loop's rate, Hz, paced by a deadline (docs/horizon-human-model-program.md, R-series). Default: 100 with the horizon driving model (--horizon-steer or --follower horizon), the old 20 ms sleep (about 43 Hz) otherwise; 0 = the old sleep")
    ap.add_argument("--horizon-predict-pedal", action="store_true", help="experiment, steering-only control: the controller plans with the pedal the driver is expected to use, remembered from the last pass over each place in this session")
    ap.add_argument("--horizon-from-lap", type=int, default=None, help="--horizon-steer: the flying lap from which the controller steers. Default 1; with --horizon-predict-pedal or --horizon-anchor-pedal 2, because their memory holds no flying lap before that")
    ap.add_argument("--horizon-anchor-pedal", action="store_true", help="experiment, --horizon-pedals: the controller searches its pedals around the pedal used at each place before it took over (--horizon-from-lap 2: the driver's flying lap)")
    ap.add_argument("--horizon-slip-cap", type=float, default=None, metavar="DEG", help="experiment: the tyre slip angle above which the controller's plans cost extra (default 7; the fitted rear tyre reaches 97 percent of its peak at 7)")
    ap.add_argument("--horizon-samples", type=int, default=384, metavar="N", help="candidate plans the controller draws per solve, the best quarter averaged (default 384, about 11 ms a solve with numba; was 96)")
    ap.add_argument("--horizon-settle", type=float, default=0.3, metavar="SHARE", help="share of the new samples the controller takes into its plan per solve, the rest is its last plan (default 0.3; 1 was noisy steering, docs/session-handoff.md)")
    ap.add_argument("--horizon-learn", default=None, metavar="NAME", help="learning session (docs/session-handoff.md 0a): write the remembered pedals of the fastest lap to gtr2_ui/runs/NAME at the end; use with --horizon-predict-pedal")
    ap.add_argument("--horizon-trial", default=None, metavar="NAME", help="trial session: read the remembered pedals of the learning session from gtr2_ui/runs/NAME (it must exist) and do not change them; the controller steers from flying lap 1")
    ap.add_argument("--horizon-choose", action="store_true", help="--horizon-steer: give each 250 m of the lap to whichever steering (the driver's or the controller's) has been faster there in this session; use with --horizon-from-lap 2 or later so the driver has a timed lap")
    ap.add_argument("--horizon-pedals-only", action="store_true", help="experiment, with --horizon-pedals: the controller's pedals only, the driver keeps the steering")
    ap.add_argument("--loop-profile", action="store_true", help="time each section of the main loop and print a table at the end (ms per loop: mean, 99th percentile, worst); costs about 20 clock reads per loop")
    ap.add_argument("--axis-hz", type=float, default=None, help="the rate of the thread that writes the vJoy axes through the input model, Hz. Default: 100 with the horizon driving model, the old 10 ms sleep otherwise")
    ap.add_argument("--horizon-hz", type=float, default=None, help="--shadow, --horizon-steer: how often the state is sent to the controller, Hz (the least time between packets; a worker that is busy drops older states). Any rate; default with the horizon driving model 50 (or the loop rate when that is lower), 25 otherwise. --loop-hz and --axis-hz set the other two rates")
    ap.add_argument("--horizon-workers", type=int, default=1, help="--shadow, --horizon-steer: controller processes fed in turn; one solve takes about 11 ms, so a 100 Hz answer rate needs two or more")
    ap.add_argument("--horizon-dt", type=float, default=None, help="--shadow, --horizon-steer: the controller's prediction step, s (default 0.06; 0.01 is the 100 Hz step, with 6 times the rollout cost)")
    ap.add_argument("--horizon-len", type=float, default=None, help="--shadow, --horizon-steer: the controller's look-ahead, s (default 1.5)")
    ap.add_argument("--predict-every", type=int, default=1, help="--shadow: a worker logs its predicted slip every this many solves (the extra rollout costs about 5 ms)")
    ap.add_argument("--shadow-model", default=str(Path(__file__).resolve().parent / "gtr2_driving" / "learned" / "4imol_gt_maserati_mc12.horizon_model_sss0all.json"), help="--shadow: the fitted car model")
    ap.add_argument("--shadow-path", default=str(Path(__file__).resolve().parent / "gtr2_driving" / "learned" / "4imol_gt_maserati_mc12.horizon_path.npz"), help="--shadow: the lap path and planned speeds (gtr2-plan-check.py --save-path)")
    ap.add_argument("--provoke", type=float, nargs=2, default=None, metavar=("FROM", "TO"), help="exploration only (docs/third-model-plan.md step 2, gtr2-explore.py): override the pedals in this lap-distance stretch to make the rear slide, one level of --provoke-levels per flying lap; off = absent")
    ap.add_argument("--provoke-kind", choices=("power", "brake"), default="power", help="--provoke: throttle at least the level, or throttle off and brake at least the level")
    ap.add_argument("--provoke-ignore-impacts", action="store_true", help="--provoke: keep provoking after an impact (a known harmless strike, such as the Imola seam, would otherwise end it)")
    ap.add_argument("--provoke-levels", type=float, nargs="+", default=[0.6, 0.8, 1.0], help="--provoke: pedal level on flying lap 1, 2, ...; none after the last")
    ap.add_argument("--provoke-abort", type=float, default=18.0, help="--provoke: sideslip in degrees at which the pedals go back to the driver for the rest of the pass")
    ap.add_argument("--full-log", action="store_true", help="instrument only: one row per control loop (local velocity, acceleration, rotation, the game's own inputs, commands, axis positions, wheels) to runs/full_<time>.csv, written while driving")
    ap.add_argument("--sig-log", action="store_true", help="E1 (instrument only, no control change): log 10 times a second the sideslip angle (velocity direction against heading), yaw rate, front and rear grip fractions, speed and lap distance to runs/signals_<time>.csv, with the track-limit and impact events, to check whether those cues lead a slide")
    ap.add_argument("--slip-ease", type=float, default=1.0, help="E-next from E1: while the rear grip fraction is under 0.5 with the yaw rate over 15 deg/s at speed (the cue that led 11 of 13 track-limit events by 1 to 2 s), scale the throttle by this (e.g. 0.8) and hold it for --slip-ease-hold seconds; 1.0 = off")
    ap.add_argument("--slip-ease-hold", type=float, default=1.0, help="--slip-ease: seconds the ease stays after the cue")
    ap.add_argument("--no-memory", action="store_true", help="live mode: do not load or save what the maps learned (scripts/gtr2_driving/learned/<layout>_<car>.json)")
    ap.add_argument("--geo-limits", action="store_true", help="no effect any more: the geometric track-limit test is the only rule and always on (kept so old command lines still parse)")
    ap.add_argument("--limit-trim", type=float, default=0.0, help="metres the boundary line is pulled inwards from the waypoint width (calibration of the white line; the widths reach 0.5 to 1 m past the road surface over the kerbs at Imola)")
    ap.add_argument("--wheel-track", type=float, default=1.65, help="fallback only, when the car files cannot be read: distance between the left and right wheels, metres")
    ap.add_argument("--tyre-half", type=float, default=0.15, help="fallback only, when the car files cannot be read: half the tyre width, metres")
    ap.add_argument("--session-laps", type=int, default=0, help="keep lapping: the out lap plus this many timed laps in one session, and adjust a push factor on the planned corner speeds lap by lap (--meta-*): a clean lap that is faster than the best raises it, an unclean lap or a slower one takes it back and shrinks the step. Raise --total and the lap check's --timeout with it")
    ap.add_argument("--meta-start", type=float, default=1.0, help="--session-laps: starting push factor")
    ap.add_argument("--meta-step", type=float, default=0.02, help="--session-laps: starting push step")
    ap.add_argument("--meta-grow", type=float, default=2.0, help="--session-laps: factor the push step grows by after each clean lap that beats the best (2 = doubling by default, a gallop; 1 = fixed step to the limit before the back-off bisects)")
    ap.add_argument("--limit-local", action="store_true", help="--session-laps with --grip-map: a track-limit event at a push above the best clean push lowers the grip factor of the corner's bins to best_push / push, so that corner stays at the best clean push while the global push climbs elsewhere (per-corner push)")
    ap.add_argument("--meta-step-max", type=float, default=0.04, help="--meta-grow: the largest push step")
    ap.add_argument("--meta-max", type=float, default=1.4)
    ap.add_argument("--meta-min", type=float, default=0.85)
    ap.add_argument("--line-seed-dry", action="store_true", help="with --line-opt: the optimiser starts from the game's own dry line (wp_path in the AIW) and refines it with the driver's own physics; the result is the driver's line, not the file's")
    ap.add_argument("--dry-line", action="store_true", help="drive the game's own dry racing line stored in the AIW (wp_path, the line the in-game AI follows) instead of the smoothed file line; the margin to the white lines is --line-margin")
    ap.add_argument("--limit-guard", action="store_true", help="track-limit prevention: when three tyres are already off the road surface (the fourth would void the lap), cut the throttle and steer back towards the line until a tyre is back on the road. Live mode turns it on")
    ap.add_argument("--limit-guard-throttle", type=float, default=0.3, help="--limit-guard: throttle ceiling while three tyres are off the road")
    ap.add_argument("--limit-guard-steer", type=float, default=0.15, help="--limit-guard: extra steering towards the line (units of the steering command) while three tyres are off the road, four times that if all four")
    ap.add_argument("--kerb-vert-share", type=float, default=0.5, help="a jolt counts as a kerb strike or bump (not an impact) when its vertical part is at least this share of it (or kerb surfaces are under a tyre). Live mode uses 0.35: measured at Imola, bumps under braking give 0.40 to 0.41, garage wall hits 0.01")
    ap.add_argument("--contact-min", type=float, default=10.0, help="record every jolt of at least this many m/s^2 (with the surfaces under the wheels) in the result's `contacts`, whatever the hit limits say; read them with gtr2-contact-stats.py")
    ap.add_argument("--kerb-mode", action="store_true", help="on a kerb or rumble strip (and for --kerb-hold seconds after): cap the throttle, ease the brake and hold the gear, so the kick does not become wheelspin, a lockup or an unloaded shift")
    ap.add_argument("--kerb-hold", type=float, default=0.4)
    ap.add_argument("--kerb-throttle", type=float, default=0.5, help="--kerb-mode: throttle ceiling on a kerb")
    ap.add_argument("--kerb-brake", type=float, default=0.6, help="--kerb-mode: brake scale on a kerb")
    ap.add_argument("--kerb-steer", type=float, default=1.0, help="--kerb-mode: steering scale on a kerb (1 = unchanged)")
    ap.add_argument("--recover", action="store_true", help="when the car has stopped (against a wall, spun) for --recover-after seconds while trying to drive, reverse out towards the line (neutral, reverse), then shift back up and carry on")
    ap.add_argument("--recover-after", type=float, default=2.0)
    ap.add_argument("--recover-max", type=int, default=6, help="--recover: attempts within 90 s of each other before the run gives up (the count restarts after 90 s without one)")
    ap.add_argument("--recover-dist", type=float, default=7.0, help="metres to back up")
    ap.add_argument("--brake-ctl", action="store_true", help="regulate the brake pedal by measured front-wheel slip: it rises towards the full pedal while the front wheels slip less than --brake-slip and falls fast when they slip more, so braking runs at the lock-up threshold")
    ap.add_argument("--brake-slip", type=float, default=0.12, help="--brake-ctl: front wheel slip to hold (fraction of the speed of the car)")
    ap.add_argument("--brake-ki", type=float, default=8.0, help="--brake-ctl: pedal change per second per unit of slip error")
    ap.add_argument("--brake-adapt", action="store_true", help="the braking number of the planner follows the deceleration the car achieves at the lock-up threshold, per speed bin (starts at --decel)")
    ap.add_argument("--learn-hits", action="store_true", help="a hard hit (impact or kerb strike over --learn-min m/s^2) makes the planner take that stretch of the lap slower from then on (the out lap teaches the flying lap); nothing is set per track")
    ap.add_argument("--learn-heal", type=float, default=0.05, help="--learn-hits in a lap session: each lap gives the zones learned from hits this much of their factor back")
    ap.add_argument("--learn-kerb-min", type=float, default=35.0, help="--learn-hits: a kerb strike must be at least this hard (m/s^2) to take a stretch slower and the braking number down; ordinary kerb strikes, 14 to 30, do not (impacts still teach from --learn-min)")
    ap.add_argument("--brake-learn-skip-outlap", action="store_true", help="--brake-adapt: the out lap does not lower the learned braking numbers (cold brakes and tyres: its stops fell short of the plan and set every band to the 8 m/s^2 floor)")
    ap.add_argument("--brake-heal", type=float, default=0.03, help="--brake-adapt in a lap session: each clean lap raises every learned braking number by this share (hits under braking lower them)")
    ap.add_argument("--learn-min", type=float, default=20.0)
    ap.add_argument("--debug-stall", type=float, nargs="+", default=None, metavar="T", help="test hook: press Ignition (engine off) T seconds into the drive, to exercise the engine restart; use with --debug-stop so that the car stands")
    ap.add_argument("--debug-stop", type=float, nargs=2, metavar=("AT", "SECONDS"), default=None, help="test hook: at AT seconds brake to a stop and hold for SECONDS, to exercise --recover")
    ap.add_argument("--live-lat", type=float, default=10.0, help="--live: starting cornering grip at rest, m/s^2")
    ap.add_argument("--live-brake", type=float, default=11.0, help="--live: starting braking grip at rest, m/s^2")
    ap.add_argument("--live-k", type=float, default=1.8e-4, help="--live: starting downforce coefficient (extra grip fraction per (m/s)^2); fitted live from tyre load against speed")
    ap.add_argument("--live-max", type=float, default=24.0, help="--live: ceiling for the adapted grips, m/s^2")
    ap.add_argument("--live-grip-lo", type=float, default=0.80, help="--live: front grip fraction under which cornering counts as sliding")
    ap.add_argument("--brake-allow", type=float, default=12.0, help="m/s^2 of longitudinal acceleration that our own braking explains on the main line and that impact detection ignores (0 counts it all; default 12)")
    ap.add_argument("--brake-max",type=float, default=0.9, help="brake pedal ceiling (default 0.9)")
    ap.add_argument("--brake-deadband", type=float, default=0.7, help="m/s over the target before braking starts (default 0.7)")
    ap.add_argument("--throttle-base", type=float, default=0.45, help="the throttle at exactly the target speed (0.45 = the old fixed value); more of it means more drive through a corner at the planned speed, and the throttle only falls to zero when the car is --throttle-base / --throttle-gain m/s over the target")
    ap.add_argument("--throttle-gain", type=float, default=0.25, help="throttle change per m/s under the target speed (default 0.25)")
    ap.add_argument("--guard-deg", type=float, default=18.0)
    ap.add_argument("--guard-span", type=float, default=50.0)
    ap.add_argument("--guard-floor", type=float, default=0.3)
    ap.add_argument("--pit-margin", type=float, default=2.6)
    ap.add_argument("--pit-aim", type=float, default=0.0,
                    help="aim this many metres to one side of the pit-lane line (positive = left, negative = right; clamped to stay inside "
                         "the lane). Time Trial puts a marshal and a car in the pit exit lane; -3 passes on the right.")
    ap.add_argument("--center-gain", type=float, default=0.0)
    ap.add_argument("--tight-radius", type=float, default=0.0)
    ap.add_argument("--tight-speed", type=float, default=7.0)
    ap.add_argument("--laps-crossed", type=int, default=2, help="stop after the lap counter has advanced this many times")
    ap.add_argument("--finish-extra", type=float, default=4.0, help="seconds to keep driving after that, then stop")
    ap.add_argument("--stop-at-merge", type=float, default=0.0, metavar="SECONDS", help="garage-exit test: stop SECONDS after merging onto the pit lane line (outcome 'merged')")
    ap.add_argument("--total", type=float, default=900.0, help="give up after this many seconds")
    ap.add_argument("--yaw-window", type=float, default=0.0, help="yaw rate from the yaw change over at least this many seconds (0 = the old one-read difference, the default); the one-read rate spikes when two reads come close together")
    ap.add_argument("--every", type=int, default=60, help="print a status line every N loops")
    ap.add_argument("--dry-run", action="store_true", help="read the telemetry and the track, print the plan, press no keys")
    ap.add_argument("--fixed", action="store_true", help="fixed-limit mode: the planner uses --lat-accel and --decel as given (and the per-track \"<stem>:fixed\" numbers of track_params.json) and none of the live systems start by themselves. The default for --fast is live: the cornering grip map, the braking map (--brake-ctl --brake-adapt), wheel control (--dyn), contact learning and stall recovery, starting from generic priors and adapting to what the car does")
    ap.add_argument("--no-track-params", action="store_true", help="ignore scripts/gtr2_driving/track_params.json")
    args = ap.parse_args()
    if args.optimum_time_learn and args.optimum_time_seed is None:      # recorded with the other options
        args.optimum_time_seed = 1 + int.from_bytes(os.urandom(3), "little")
    if args.optimum_lap_alt:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from gtr2_driving.optimum import lapalt as ola_
        if args.optimum_brake_from_lap or args.optimum_time_alt:
            ap.error("--optimum-lap-alt does not go with --optimum-brake-from-lap or --optimum-time-alt")
        if args.optimum_cold_scale and any(a_.partition("=")[0].strip().lstrip("-").replace("-", "_") in ola_.PLAN for a_ in args.optimum_alt_arg):
            ap.error("--optimum-cold-scale sets the plan anew while driving: compare options that shape the plan with it by whole sessions")
        try:
            LAP_ALT["alt"] = ola_.LapAlt(args.optimum_lap_alt, args.optimum_alt_arg, args)
        except ValueError as e_:
            ap.error(str(e_))
    if args.optimum_event_save or args.optimum_event_load:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from gtr2_driving.optimum import eventmem as oem_
        if args.optimum_event_save and args.optimum_event_load or not args.optimum_learn or not args.optimum_learn_laps or args.optimum_learn_line or args.optimum_env_plan or args.optimum_grip_feasible or args.optimum_grip_rebrake:
            ap.error("--optimum-event-save or --optimum-event-load (not both) goes with --optimum-learn and --optimum-learn-laps, without the learned line, envelope plan, --optimum-grip-feasible or --optimum-grip-rebrake")
        if args.optimum_speed_test and args.optimum_speed_probe:
            ap.error("--optimum-speed-test goes with --optimum-event-save or --optimum-event-load, not with --optimum-speed-probe")
        if args.optimum_speed_trim and (not args.optimum_event_load or args.optimum_speed_probe):
            ap.error("--optimum-speed-trim goes with --optimum-event-load, not with --optimum-speed-probe")
        if args.optimum_speed_margin and (not args.optimum_event_load or not 0 < args.optimum_speed_margin <= 0.02 or args.optimum_speed_probe or args.optimum_speed_test or args.optimum_speed_trim):
            ap.error("--optimum-speed-margin (0 to 0.02) goes with --optimum-event-load, not with --optimum-speed-probe, --optimum-speed-test or --optimum-speed-trim")
        if args.optimum_event_load:      # refused before anything else is loaded or started
            try:
                oem_.load(Path(__file__).resolve().parent / "gtr2_ui" / "runs" / args.optimum_event_load, oem_.key(Path(args.aiw).stem, args.car_key, args))
            except ValueError as e_:
                ap.error(str(e_))
    if args.session_laps > 0:
        args.laps_crossed = args.session_laps + 1
    # Per-track settings (gtr2_driving/track_params.json): maps an AIW file stem (lower case) to extra options for a
    # layout whose tight corners need something the others don't. They replace the same options given on the command line and
    # are applied before the --fast/slow preset fills in what is still unset.
    params_file = Path(__file__).resolve().parent / "gtr2_driving" / "track_params.json"
    all_params = {} if args.no_track_params or not params_file.exists() else json.loads(params_file.read_text())
    extra = tracks.params_for(all_params, Path(args.aiw).stem.lower(), args.car_key)
    if args.fixed and all_params.get(Path(args.aiw).stem.lower() + ":fixed"):
        extra = ((extra or "") + " " + all_params[Path(args.aiw).stem.lower() + ":fixed"]).strip()
    if extra:
        ap._option_string_actions["--aiw"].required = False       # re-parsing only the extras must not demand --aiw again
        keep = args.aiw
        ap.parse_known_args(extra.split(), namespace=args)
        args.aiw = keep
        print("track params for %s: %s" % (Path(args.aiw).stem.lower(), extra), flush=True)
    if args.tuned:
        tuned_file = Path(__file__).resolve().parent / "gtr2_driving" / "analog_tuned.json"
        entry = json.loads(tuned_file.read_text()).get(Path(args.aiw).stem.lower()) if tuned_file.exists() else None
        if entry is None:
            sys.exit("no tuned settings for %s in %s" % (Path(args.aiw).stem.lower(), tuned_file.name))
        ap._option_string_actions["--aiw"].required = False
        keep = args.aiw
        ap.parse_known_args(entry["args"].split(), namespace=args)
        args.aiw = keep
        print("tuned settings for %s: %s" % (Path(args.aiw).stem.lower(), entry["args"]), flush=True)
    if extra or args.tuned:      # the command line wins over the per-track and tuned settings: it is parsed again last, so an explicit flag is not replaced by a stored value (docs/racecraft-controller-plan.md)
        ap._option_string_actions["--aiw"].required = False
        keep = args.aiw
        ap.parse_known_args(sys.argv[1:], namespace=args)
        args.aiw = keep
        args.slow_zone = [z_ for i_, z_ in enumerate(args.slow_zone) if z_ not in args.slow_zone[:i_]]      # re-parsing the command line appends its --slow-zone entries a second time
        print("command line options applied after the track parameters", flush=True)
    if horizon.delegate(args):
        print("follower horizon (step 0 of docs/third-model-plan.md): drives as designed, full-rate log on", flush=True)
    if args.fast and not args.fixed:      # the default: live, dynamic, feedback driven; the numbers below are only the starting priors the maps adapt from
        if args.kerb_vert_share == 0.5:
            args.kerb_vert_share = 0.35
        if args.impact_track <= 0:
            args.impact_track = 20.0
        for name in ("grip_map", "brake_ctl", "brake_adapt", "dyn", "learn_hits", "recover", "live", "live_fit", "gear_opt", "limit_guard", "steer_id", "hit_geometry", "lat_guard", "trap_escape", "brake_margin", "restart_engine"):
            setattr(args, name, True)
        for name in [n_.strip().replace("-", "_") for n_ in args.live_off.split(",") if n_.strip()]:      # ablation: named live systems switched off again
            setattr(args, name, False)
        print("live mode: grip map, braking map, wheel control, contact learning, stall recovery (--fixed for fixed limits)", flush=True)
    slow = dict(speed=6.0, pit_speed=8.0, lat_accel=2.0, decel=3.0, max_gear=3, shift_rpm=6800.0, down_rpm=2800.0)
    fast = dict(speed=60.0 if args.fixed else 150.0, pit_speed=16.0, lat_accel=7.5 if args.fixed else 10.0, decel=6.0 if args.fixed else 12.0, max_gear=6, shift_rpm=6300.0, down_rpm=3000.0)
    for name, value in (fast if args.fast else slow).items():
        if getattr(args, name) is None:      # an explicit option always wins over the preset
            setattr(args, name, value)

    CLUTCH_HOLD_MS, CLUTCH_LEAD_S = 500, 0.15      # first-gear step (was 900 ms and 0.3 s; shortened 2026-11-14, a failed shift is retried up to 8 times)
    STAGE = lambda name: print("STAGE %s epoch=%.3f" % (name, time.time()), flush=True)      # start-up timing: compared with gtr2-lap-check.py's own stamps
    STAGE("script_started")
    track = trackmap.Track(args.aiw)
    def designed_limits_(steer_, speed, yawrate, fg_):
        # post-call limits of the designed follower, in the same order as before: front-grip steering limit (only steering that adds to the
        # rotation), speed curve, fixed cap above a speed. All off by default.
        if args.fgrip_steer > 0.0 and fg_ is not None and fg_ < args.fgrip_steer and steer_ * yawrate > 0.0:
            steer_ *= max(0.0, fg_ / args.fgrip_steer)
        if args.designed_curve > 0.0:
            v_c = max(speed, 3.0)
            lim_c = min(1.0, math.atan(args.wheelbase * 12.0 * args.designed_curve / (v_c * v_c)) / max(follower.steer_gain(v_c), 0.02))
            steer_ = max(-lim_c, min(lim_c, steer_))
        if args.designed_cap > 0.0 and speed > args.designed_cap_speed:
            steer_ = max(-args.designed_cap, min(args.designed_cap, steer_))
        return steer_
    for k_ in ("plan_file", "optimum_path", "optimum_line_shift"):      # a path relative to the tools repository (driving_models.json) also works when the driver runs elsewhere
        v_ = getattr(args, k_, "")
        if v_ and not Path(v_).is_absolute() and not Path(v_).exists() and (Path(__file__).resolve().parent.parent / v_).exists():
            setattr(args, k_, str(Path(__file__).resolve().parent.parent / v_))
    plan_tab_ = None
    if args.plan_file:      # --plan-file: a saved speed plan by lap distance (see the option's help)
        import json as json_p
        pj_ = json_p.loads(Path(args.plan_file).read_text(encoding="utf-8"))
        plan_tab_ = sorted(zip([float(d_) for d_ in pj_["dist"]], [float(v_) for v_ in pj_["v"]]))
        if not plan_tab_:
            raise SystemExit("--plan-file %s has no points" % args.plan_file)
    def plan_at_(d_):
        # linear interpolation in the saved table; the lap is periodic, so distances past the last point use the table's end
        pts_ = plan_tab_
        if d_ <= pts_[0][0] or d_ >= pts_[-1][0]:
            return pts_[0][1] if d_ <= pts_[0][0] else pts_[-1][1]
        for (d0_, v0_), (d1_, v1_) in zip(pts_, pts_[1:]):
            if d0_ <= d_ <= d1_:
                return v0_ + (v1_ - v0_) * (d_ - d0_) / max(d1_ - d0_, 1e-9)
        return pts_[-1][1]
    bounds_ = limits.Boundaries(track.main, trim=args.limit_trim)      # the boundary lines from the file as it is, before any line smoothing moves the waypoints
    wheels_geom = limits.car_wheels(args.car_key) if args.car_key else None      # the real tyre positions and widths from the car's wheel meshes
    print("track limits by geometry: tyre positions %s" % ("read from the car's wheel meshes (track %.3f / %.3f m, tyre widths %.2f / %.2f m)" % (wheels_geom[0]["left"] - wheels_geom[1]["left"], wheels_geom[2]["left"] - wheels_geom[3]["left"], wheels_geom[0]["width"], wheels_geom[2]["width"]) if wheels_geom else "FIXED fallback (car files not readable)"), flush=True)
    wheels_geom = wheels_geom or limits.default_wheels(track_half=args.wheel_track / 2, width=2 * args.tyre_half)
    if args.line_obstacles:      # structures of the track's own collision meshes inside the road width (kerb blocks, bollards): the line optimiser and the line smoothing treat them as the road edge
        try:
            import usable
            trk_u = next((q for q in Path(args.aiw).parent.iterdir() if q.suffix.lower() == ".trk" and q.stem.lower() == Path(args.aiw).stem.lower()), None)
            if trk_u is not None:
                ul_, ur_ = usable.usable_widths(track, trk_u, Path(args.aiw).stem, gap=args.obstacle_gap, log=lambda m: print(m, flush=True))
                usable.apply(track, ul_, ur_, log=lambda m: print(m, flush=True))
        except Exception as e_:
            print("line obstacles not read (%s): the road edges stay the limit" % e_, flush=True)
    if args.line_opt:
        ph = racingline.Physics(lat=args.lat_accel, decel=args.decel, kk=(args.line_k if args.line_k is not None else args.live_k) if args.live else 0.0)
        offs = racingline.cached_offsets(track, Path(args.aiw).stem, ph, margin=args.line_opt_margin, log=lambda m: print("racing line: " + m, flush=True), seed=([-w_.dry for w_ in track.main] if args.line_seed_dry else None))
        if args.line_opt_zones:      # the optimised line only inside these lap-distance ranges (from, to, ...), fading to the file line over --line-opt-fade metres outside them
            import numpy as np_z
            zz_ = list(zip(args.line_opt_zones[0::2], args.line_opt_zones[1::2]))
            def wt_(d_):
                return max([max(0.0, 1.0 - max(0.0, max(a_ - d_, d_ - b_)) / args.line_opt_fade) for a_, b_ in zz_] or [0.0])
            offs = np_z.array([o_ * wt_(w_.dist) for o_, w_ in zip(offs, track.main)])
        racingline.apply(track, offs)
        print("racing line applied: offsets %.1f to %.1f m (mean %.1f)" % (offs.min(), offs.max(), abs(offs).mean()), flush=True)
    if args.line_corridor:      # --line-corridor: the optimum model's path as the line (offsets per main-chain waypoint)
        import json as json_c
        import numpy as np_c
        offs_c = np_c.array(json_c.loads(Path(args.line_corridor).read_text(encoding="utf-8"))["offsets"], dtype=float)
        if len(offs_c) != len(track.main):
            raise SystemExit("--line-corridor %s has %d offsets for %d waypoints" % (args.line_corridor, len(offs_c), len(track.main)))
        racingline.apply(track, offs_c)
        print("corridor line applied: offsets %.1f to %.1f m (mean abs %.1f)" % (offs_c.min(), offs_c.max(), abs(offs_c).mean()), flush=True)
    if args.dry_line:
        import numpy as np_
        c0_, r0_, left_, right_ = racingline.geometry(track)
        offs_ = np_.array([-w_.dry for w_ in track.main])
        offs_ = np_.minimum(np_.maximum(offs_, -(right_ - args.line_margin)), left_ - args.line_margin)
        racingline.apply(track, offs_)
        print("the game's dry line applied: offsets %.1f to %.1f m (mean abs %.1f)" % (offs_.min(), offs_.max(), abs(offs_).mean()), flush=True)
    if args.line_smooth > 0 and not args.dry_line:
        zone_pin = args.line_pin
        print("racing line smoothed (%d passes, margin %.1f m): largest move %.1f m" % (args.line_smooth, args.line_margin, track.smooth_line(track.main, args.line_smooth, args.line_margin, pin_radius=zone_pin, zones=list(zip(args.line_smooth_zones[0::2], args.line_smooth_zones[1::2])) or None)), flush=True)
    tm = telemetry.Telemetry()
    first = tm.read()
    STAGE("telemetry_first_read")
    if first is None:
        sys.exit("no telemetry: is the game running with Plugins/rFactorSharedMemoryMap.dll loaded?")
    print("track '%s', car '%s'; waypoints: main %d, pit %d, lap length %.0f m; position (%.0f, %.0f), lap counter %d" % (
        first["track"], first["vehicle"], len(track.main), len(track.pit), track.lap_length, first["pos"][0], first["pos"][2], first["lap"]))
    # Start on whichever line is nearer: Open Practice starts in the garage box (pit lane), Time Trial puts the car on the main
    # straight shortly before the pit entry, already rolling.
    cand = []
    for ch in (track.pit, track.main):
        if ch:
            kk = track.nearest(ch, first["pos"][0], first["pos"][2])
            cand.append((math.hypot(ch[kk].x - first["pos"][0], ch[kk].z - first["pos"][2]), ch))
    d0, chain0 = min(cand, key=lambda c: c[0])
    print("nearest %s waypoint is %.1f m away" % ("pit-lane" if chain0 is track.pit else "racing-line", d0))
    if d0 > 40:
        sys.exit("the car is %.0f m from this layout's waypoints: wrong --aiw for the loaded track?" % d0)
    if args.dry_run:
        print("dry run: no keys pressed"); return
    if not game_in_front() and args.input == "keyboard":
        sys.exit("the game window is not in front; bring it forward and run again")

    # The pit chain's last waypoint has no successor (placeholder heading), so the speed planner read the join with the racing line as a
    # sharp bend and slowed the car to about 5 m/s just outside the pits. Plan along pit lane + racing line from the join instead.
    # Where the pit lane ends: the layout's .trk lists an xpitout trigger object (a box across the lane at the exit, mesh in the .gtr archive);
    # the pit-chain waypoint nearest its centre, plus a margin, is the end. Past it the pit speed cap and the no-shift rule stop applying:
    # the chain beyond can be a long service road (Anderstorp S: 650 m). No gate found (Hockenheim): the whole chain stays pit lane.
    lane_end_k = None
    if track.pit and not args.no_lane_end:
        try:
            gate = pitzones.pit_gates(args.aiw)["out"]
        except Exception as e:                                  # noqa: BLE001 - a missing or odd archive must not stop a lap
            gate = None
            print("pit exit gate: could not read (%s)" % e, flush=True)
        if gate:
            gk = track.nearest(track.pit, gate[0], gate[1])
            gd = math.hypot(track.pit[gk].x - gate[0], track.pit[gk].z - gate[1])
            if gd <= 15.0:
                lane_end_k, m = gk, 0.0
                while lane_end_k < len(track.pit) - 1 and m < args.lane_margin:
                    m += math.hypot(track.pit[lane_end_k + 1].x - track.pit[lane_end_k].x, track.pit[lane_end_k + 1].z - track.pit[lane_end_k].z)
                    lane_end_k += 1
        print("pit lane exit: %s" % ("waypoint %d of %d (gate at %.0f, %.0f, %.0f m from the chain)" % (lane_end_k, len(track.pit), gate[0], gate[1], gd) if lane_end_k is not None
                                       else "no usable xpitout gate: whole pit chain limited"), flush=True)
    lane_end_said = False
    joined = None
    if track.pit and track.main and not args.no_pit_join:
        jk = track.nearest(track.main, track.pit[-1].x, track.pit[-1].z)
        joined = list(track.pit[:-1]) + [track.main[(jk + i) % len(track.main)] for i in range(120)]
    # Garage exit: the pit chain's line starts at the lane, 10 m or so from the box, so steering at it from the box turns the car into the
    # bay's side wall (Imola: two impacts of 16 and 72 m/s^2 within 4 m). The AIW's pit-stop waypoints (branch 2 and up) sit in front of
    # each box; drive straight at the nearest one that is ahead of the car, then hand over to the pit lane line.
    box_target, merging = None, False
    lift_st = {"until": 0.0, "g": None, "t": 0.0, "rate": 0.0}
    outpen = {"f": 1.0, "t": -99.0}      # --outlap-slip-scale: the out lap's running speed factor after grip losses
    lap1pen = {"f": 1.0, "t": -99.0, "lap": -1}      # --lap1-slip-scale: the first flying lap's running speed factor after front grip losses
    offs = {"d": 0.4, "t": 0.0, "c": 0.0}      # --offroad-slip: the throttle the spin governor holds      # --corner-lift: the time the throttle ceiling lasts to
    if chain0 is track.pit and d0 > 5 and not args.no_box_path and args.input == "analog":   # keyboard steering cannot make the turn in the room (radius about 11 m against 7.7 m): see CLAUDE.md
        cands = []
        for w in track.wps:
            if w.branch >= 2:
                dd = math.hypot(w.x - first["pos"][0], w.z - first["pos"][2])
                ang = wrap(track.yaw_of(w.x - first["pos"][0], w.z - first["pos"][2]) - first["yaw"])
                if 3.0 < dd < 25.0:
                    cands.append((dd, ang, w))
        print("garage exit: start (%.1f, %.1f) yaw %.1f, pit line %.1f m away; pit-stop points within 25 m (distance, bearing off the car's heading): %s" % (
            first["pos"][0], first["pos"][2], first["yaw"], d0, ", ".join("%.1f m %+.0f deg" % (c[0], c[1]) for c in sorted(cands, key=lambda c: c[0])[:6])), flush=True)
        ok_c = [c for c in cands if abs(c[1]) < 35.0]
        if args.box_pick == "heading":
            # Drive straight along the car's own heading until it is inside the pit lane's wide side (where the garage fronts are), then merge.
            kk0 = track.nearest(track.pit, first["pos"][0], first["pos"][2])
            wide = max(track.pit[kk0].left, track.pit[kk0].right)
            box_heading = first["yaw"]
            box_stop_lat = wide + args.box_margin
            box_start = (first["pos"][0], first["pos"][2])
            print("garage exit: driving straight along the heading (%.1f deg) until within %.1f m of the pit line (lane %.1f wide on the garage side + %.1f margin), at most %.0f m" % (
                box_heading, box_stop_lat, wide, args.box_margin, args.box_max), flush=True)
            box_target = "heading"
            box_bias = 0.0
            if str(args.box_yaw_bias).lower() == "auto":
                try:
                    sys.path.insert(0, str(Path(__file__).resolve().parent / "gtr2_driving"))
                    import boxplan
                    trk_file = next((q for q in Path(args.aiw).parent.iterdir() if q.suffix.lower() == ".trk" and q.stem.lower() == Path(args.aiw).stem.lower()), None)
                    if trk_file is None:
                        raise FileNotFoundError("no .trk next to the AIW")
                    t_plan = time.time()
                    box_bias, box_gap, note = boxplan.plan(trk_file, box_start, box_heading, max(2.0, d0 - box_stop_lat) + 1.0)
                    print("garage exit: walls from the track meshes: %s -> yaw bias %+.0f deg (%.1f s)" % (note, box_bias, time.time() - t_plan), flush=True)
                except Exception as e:     # never stop a run for the planner: fall back to the straight heading
                    print("garage exit: wall planner unavailable (%s: %s), yaw bias 0" % (type(e).__name__, e), flush=True)
            else:
                box_bias = float(args.box_yaw_bias)
        elif ok_c:
            pick = min(ok_c, key=(lambda c: (abs(c[1]), c[0])) if args.box_pick == "align" else (lambda c: c[0]))
            box_target = pick[2]
            print("garage exit: driving straight to the pit-stop point (%.1f, %.1f), %.1f m ahead, %+.0f deg off the heading (--box-pick %s)" % (
                box_target.x, box_target.z, pick[0], pick[1], args.box_pick), flush=True)
    zones = []
    if args.zones:
        zf = Path(__file__).resolve().parent / "gtr2_driving" / "analog_tuned.json"
        ent = json.loads(zf.read_text()).get(Path(args.aiw).stem.lower()) if zf.exists() else None
        zones = (ent or {}).get("zones", [])
        print("slow zones: %s" % (zones or "none"), flush=True)

    def lat_at(a):
        for z in zones:
            if z[0] <= a.dist <= z[1]:
                return args.lat_accel * z[2]
        return args.lat_accel

    def bias_at(a):
        """Aim this many metres to one side of the racing line inside a zone's range (optional 4th zone value; positive = left)."""
        for z in zones:
            if len(z) > 3 and z[0] <= a.dist <= z[1]:
                return z[3]
        return 0.0
    shared = {"duty": 1.0, "steer": 0.0, "brake": 0.0, "gear": 1, "wt": time.time(), "scale": args.analog_steer, "rc": [0, 0, 0, 0, 0.0, 0.0, 0.0]}
    analog = args.input == "analog"
    joy = vjoy.VJoy(1).__enter__() if analog else None

    def pedal(m):
        return (RackModel(args.analog_pedal_slew, m[0], m[1], m[2], m[3], 0.0, 1.0) if m[0] > 0
                else Follower(args.analog_pedal_slew, args.analog_pedal_accel, 0.0, 1.0))

    steer_vmax = args.analog_slew if args.device == "stick" else args.wheel_hand_dps / (args.wheel_degrees / 2.0)   # wheel: the same hand speed covers fewer axis units when the rim turns 900 degrees for the whole range
    fol = {"steer": (RackModel(steer_vmax, args.analog_inertia, args.analog_friction, args.analog_stiction, args.analog_wn)
                     if args.analog_inertia > 0 else Follower(steer_vmax, args.analog_accel, -1.0, 1.0)),
           "throttle": pedal(args.analog_throttle_model),
           "brake": pedal(args.analog_brake_model)}

    def drive_analog():
        # steering X: right = above centre; throttle Z and brake Rx: below centre (each direction is half the axis)
        now_w = time.time()
        dt = min(0.1, now_w - shared["wt"])
        shared["wt"] = now_w
        st_, du_, br_, sc_, gr_, df_ = shared["steer"], shared["duty"], shared["brake"], shared["scale"], shared["gear"], shared.get("dyn_free", False)
        out_ = shared.get("out")      # plan H F7: the command set the main loop published at the end of its last loop
        if out_ is not None:
            rc_ = shared["rc"]      # read check: reads that differ from the published set (a command written earlier in an unfinished loop)
            rc_[0] += 1
            for i_, v_ in enumerate((st_, du_, br_)):
                d_ = abs(v_ - out_[i_])
                if d_ > 1e-9:
                    rc_[1 + i_] += 1
                    rc_[4 + i_] = max(rc_[4 + i_], d_)
            if args.publish_once:
                st_, du_, br_, sc_, gr_, df_ = out_
        x = fol["steer"].step(st_ * sc_, dt)
        cap = args.analog_throttle[max(1, min(6, gr_)) - 1] * (1.0 - args.analog_steer_ease * min(1.0, abs(st_)))
        if args.dyn and df_:      # the wheels are watched instead (see the dynamic control in the main loop); only on the racing line: the garage, the pit lane and the merge keep the per-gear caps (a full launch hit the garage wall at Zhuhai, Monza and Spa)
            cap = 1.0
        if args.tc_gain > 0:      # traction-aware: ease the throttle by the lateral load the car is carrying right now (measured, not commanded); the sliding car spins when the throttle stays high at the limit of grip
            cap *= max(args.tc_floor, 1.0 - args.tc_gain * max(0.0, shared.get("lat_load", 0.0) - args.tc_free))
        th = fol["throttle"].step(min(cap, du_), dt)
        br = fol["brake"].step(br_, dt)
        xa = 0.5 + 0.5 * x
        if args.device == "wheel":
            steps = (1 << args.wheel_bits) - 1      # the wheel reports whole steps of its sensor, not any fraction
            xa = round(xa * steps) / steps
        joy.axis("X", xa)
        if args.device == "wheel":      # pedal sensors report whole steps (stock G25/G27 pedals: about 8 bits, source-reported, not verified)
            ps_n = (1 << args.wheel_pedal_bits) - 1
            th, br = round(th * ps_n) / ps_n, round(br * ps_n) / ps_n
        joy.axis("Z", 0.5 - 0.5 * th)
        joy.axis("RX", 0.5 - 0.5 * br)
        shared["pos"] = (2.0 * xa - 1.0, th, br)      # the axis positions as sent (--full-log)
        cl_ = shared.get("clutch")
        if wheel_dev and (cl_ is not None or shared.get("clutch_on")):      # the off-road governor's clutch (--offslip-clutch): an analog pedal on the RY axis, bound to Clutch In in the wheel profile; released once when the governor lets go
            if not shared.get("clutch_on"):
                shared["clutch_tok"] = clutch_own.take("off-road governor")
            clutch_own.put(shared["clutch_tok"], cl_ or 0.0)
            if cl_ is None:
                clutch_own.done(shared["clutch_tok"])
            shared["clutch_on"] = cl_ is not None

    clutch_own = drivetrain.PedalOwner(lambda v_: clutch_write(v_))      # one writer at a time on the clutch axis

    def clutch_pwm_loop():
        """Keyboard clutch (Q) cannot be partial: it is pressed and released in a 0.25 s cycle, the share pressed being the clutch level (on-off-on-off), only while the off-road governor wants a clutch."""
        while state["run"]:
            cl_ = shared.get("clutch")
            if cl_ is None or cl_ < 0.05 or wheel_dev:
                time.sleep(0.03); continue
            hold_ = int(250 * min(1.0, cl_))
            press_key("q", hold=hold_)
            time.sleep(max(0.0, 0.25 - hold_ / 1000.0))

    runs_ = Path(__file__).resolve().parent / "gtr2_ui" / "runs"
    if args.horizon_trial and not (runs_ / args.horizon_trial).exists():
        ap.error("--horizon-trial: no memory of a learning session (%s)" % args.horizon_trial)
    if args.horizon_from_lap is None:
        args.horizon_from_lap = 2 if (args.horizon_predict_pedal or args.horizon_anchor_pedal) and not args.horizon_trial else 1
    horizon_run = bool(args.horizon_steer or args.follower == "horizon")
    loop_hz = args.loop_hz if args.loop_hz is not None else (100.0 if horizon_run else 0.0)
    axis_hz = args.axis_hz if args.axis_hz is not None else (100.0 if horizon_run else 0.0)
    solve_hz = args.horizon_hz or (min(50.0, loop_hz) if horizon_run and loop_hz > 0 else 25.0)      # the controller's rate: 50 Hz had no hand-backs in the game and costs half the solver of 100 (docs/horizon-human-model-program.md, section 14)

    def analog_loop():
        nxt = time.perf_counter()
        while state["run"]:
            drive_analog()
            if axis_hz > 0:      # paced by a deadline, so the rate is the asked one and not 10 ms plus the work
                nxt = max(nxt + 1.0 / axis_hz, time.perf_counter())
                time.sleep(max(0.0, nxt - time.perf_counter()))
            else:
                time.sleep(0.01)

    def shift(up, why="?"):
        try:      # the commanded shift, on the signal log's clock (for shift-timing analysis, not the game's gear field); a logging problem must never stop a drive
            sig.setdefault("shifts", []).append((round(time.time() - t0, 2), 1 if up else -1, why))
            live_event("SHIFT", time.time() - t0, x, z, speed, "%s: %s" % ("up" if up else "down", why))
        except Exception:
            pass
        if analog:
            def pulse():
                joy.button(1 if up else 2, True); time.sleep(0.12); joy.button(1 if up else 2, False)
            threading.Thread(target=pulse).start()
        else:
            threading.Thread(target=press_key, args=("alt" if up else "ralt",), kwargs={"hold": 120}).start()

    def brake_loop():
        while state["run"]:
            d = shared["brake"]
            if d < 0.05:
                time.sleep(0.1)
            else:
                press_key("z", hold=int(300 * d)); time.sleep(0.3 * (1 - d))

    def steer_loop():
        period = args.steer_period
        while state["run"]:
            amount = shared["steer"]
            if abs(amount) < 0.1:
                time.sleep(0.05); continue
            on = period * min(1.0, abs(amount) * 1.6)
            press_key("period" if amount > 0 else "comma", hold=int(on * 1000)); time.sleep(max(0.0, period - on))

    def throttle_loop():
        while state["run"]:
            d = shared["duty"]
            if d >= 0.98:
                press_key("a", hold=300)
            elif d <= 0.02:
                time.sleep(0.3)
            else:
                press_key("a", hold=int(300 * d)); time.sleep(0.3 * (1 - d))

    result = {"outcome": "timeout", "lap_changes": []}
    wheel_dev = analog and args.device == "wheel"

    def clutch_write(v):
        steps_n = (1 << args.wheel_pedal_bits) - 1
        joy.axis("RY", 0.5 - 0.5 * round(v * steps_n) / steps_n)

    def clutch_pedal():
        """Wheel device: the clutch is a foot pedal on the vJoy RY axis (below centre = pressed; the game binds Clutch In to (1, 10) in the wheel profile):
        pressed in 0.12 s, held for CLUTCH_HOLD_MS, let out over 0.25 s, in steps of the pedal's resolution."""
        tok_ = clutch_own.take("standing shift")
        def put(v):
            clutch_own.put(tok_, v)
        t_start = time.time()
        while time.time() - t_start < 0.12:
            put((time.time() - t_start) / 0.12); time.sleep(0.01)
        put(1.0); time.sleep(max(0.0, CLUTCH_HOLD_MS / 1000.0 - 0.12 - 0.25))
        t_start = time.time()
        while time.time() - t_start < 0.25:
            put(1.0 - (time.time() - t_start) / 0.25); time.sleep(0.01)
        put(0.0); clutch_own.done(tok_)

    def clutch_slip(hold_s, level=0.55, ramp_s=0.6):
        """Wheel device, stuck car (--stuck-launch): the clutch pedal slipped at `level` for hold_s seconds, then let out over ramp_s: the engine can rev while the car creeps off in 1st or reverse (Auto Clutch is off)."""
        tok_ = clutch_own.take("launch")
        def put(v):
            clutch_own.put(tok_, v)
        put(level); time.sleep(hold_s)
        t_s = time.time()
        while time.time() - t_s < ramp_s:
            put(level * (1.0 - (time.time() - t_s) / ramp_s)); time.sleep(0.02)
        put(0.0); clutch_own.done(tok_)

    def clutch_assist(max_s=6.0):
        """Anti-stall with revs (--anti-stall-assist): the clutch goes in and STAYS in while the throttle (raised by the main loop through shared["assist_until"]) brings the revs back above 1.25 x --stall-rpm, then it is let out over 0.6 s; the plain clutch_slip lets the clutch out after 1 s whatever the revs, which kills an engine that has had no throttle (Monza trap harness, 29 Nov: rpm 1298 -> 124 in 1.3 s)."""
        tok_ = clutch_own.take("anti-stall assist")
        def put(v):
            clutch_own.put(tok_, v)
        put(1.0)
        t_s = time.time()
        shared["assist_until"] = t_s + max_s
        while time.time() - t_s < max_s and state["run"] and (shared.get("rpm_now", 0.0) < 1.25 * args.stall_rpm or shared["brake"] > 0.1):      # revs back AND the brake off: a driver with a foot on the brake keeps the clutch in (letting it out on a braked car in 1st stalls the engine)
            time.sleep(0.02)
        shared["assist_until"] = 0.0
        t_s = time.time()
        while time.time() - t_s < 0.6:
            put(1.0 - (time.time() - t_s) / 0.6); time.sleep(0.02)
        put(0.0); clutch_own.done(tok_)

    threads = []
    try:
        # first gear, read from the telemetry: the car can start in any gear (the display showed 3 at the box). Alt shifts up and
        # Right Alt down, each with the clutch (Q) held; stop after 8 tries if the gear never reaches 1.
        # Time Trial starts the car already rolling (about 13 m/s in 3rd) at the pit lane and parks it by itself within ~15 s, so
        # with a moving car this step is skipped and the loop below takes over at once. Open Practice starts it at rest in the box.
        STAGE("gear_step_begin")
        for attempt in range(8):
            cur = tm.read()
            gear = cur["gear"]
            if gear == 1 or cur["speed"] > 2.0:
                break
            clutch = threading.Thread(target=clutch_pedal if wheel_dev else press_key, **({} if wheel_dev else {"args": ("q",), "kwargs": {"hold": CLUTCH_HOLD_MS}})); clutch.start()
            time.sleep(CLUTCH_LEAD_S)
            if analog:      # shift on the virtual joystick's buttons (1 up, 2 down); the clutch stays on keyboard Q unless the wheel device presses it on the RY axis
                joy.button(1 if gear < 1 else 2, True); time.sleep(0.1); joy.button(1 if gear < 1 else 2, False)
            else:
                press_key("alt" if gear < 1 else "ralt", hold=150)
            clutch.join()
            for _ in range(12):      # wait for the shift to show on the telemetry (at most 0.6 s) instead of a fixed 0.4 s
                if tm.read()["gear"] != gear:
                    break
                time.sleep(0.05)
        print("gear before moving off: %d" % tm.read()["gear"], flush=True)
        STAGE("gear_step_done")
        for fn in (((analog_loop, clutch_pwm_loop) if args.offslip_clutch and not wheel_dev else (analog_loop,)) if analog else (throttle_loop, steer_loop, brake_loop)):
            th = threading.Thread(target=fn); th.start(); threads.append(th)

        t0 = time.time()
        chain, k = chain0, None
        prev_yaw, prev_t, last_move, n, last_shift = None, time.time(), time.time(), 0, 0.0
        release_n_ = [0]      # --optimum-release-trial: loops with the slow release
        trail_prev_ = [None, time.time()]      # --optimum-trail-rate: last published brake and its time
        yaw_hist = []      # --yaw-window: (time, yaw) samples, so the rate spans a minimum time
        wall_hits = []      # --wall-clear: (lap distance, lateral position) of every impact on the main line
        mv = {"x": 0.0, "z": 0.0, "t": 0.0, "slide": 0.0}      # the direction of travel against the heading, from the last 0.1 s of position changes (a spin: the car slides sideways)
        ilc = {"corr": {}, "acc": {}}      # --ilc: learned aim point shift per 10 m of the lap (positive = left, like the aim offset) and this lap's sideways errors
        start_lap, last_lap, finish_at = first["lap"], first["lap"], None
        accum, prev_dist, by_distance = 0.0, None, False     # distance covered along the racing line: a fallback when the game's lap counter never moves (Hockenheim Short)
        off_samples = samples = 0
        geo = {"events": [], "open": None, "last": -9.0, "n": 0, "surf_only": 0, "geo_only": 0, "both": 0, "margins": []}
        limit_events, limit_open, limit_last = [], None, -9.0      # track limits: all four wheels beyond the white line (no wheel on a ROAD or DRAIN surface)
        peak_pit = peak_all = 0.0
        impacts, last_impact, bumps = [], -1.0, 0
        kerbs = []
        contacts = []
        last_contact = -9.0
        KERB_STR = ("BRICK", "RMBL", "RMBB", "CURB", "KERB")
        kerb_until = -1.0
        rec = {"phase": None, "n": 0, "t": 0.0, "x": 0.0, "z": 0.0, "shift": 0.0, "still": None}
        bcap = {"cap": 1.0}
        padec = {}
        bslip = {}
        lim_cut = {"t": -99.0}
        bev = {"on": False, "peak": 0.0, "lock": False, "bands": set(), "cut": False, "dsum": {}, "short": 0.0}
        learned = []        # (from lap distance, to lap distance, factor)
        meta = {"push": args.meta_start, "step": args.meta_step, "best": None, "best_push": args.meta_start, "t": None, "imp": 0, "bad_imp": 0, "lim": 0, "kerb": 0, "laps": []}
        mem_file = Path(__file__).resolve().parent / "gtr2_driving" / "learned" / ("%s_%s.json" % (Path(args.aiw).stem.lower(), (args.car_key or "car").replace("/", "_").lower()))
        gm = {}             # --grip-map: 20 m bin of lap distance -> factor on the planner's cornering grip
        gmh = {}
        guard_n = 0
        if args.grip_map and not args.no_memory and not args.fresh_memory and mem_file.exists():
            try:
                mem = json.loads(mem_file.read_text())
                gm.update({int(k_): float(v_) for k_, v_ in mem.get("gm", {}).items()})
                if args.mem_decay > 0.0:      # --mem-decay: penalties of earlier sessions fade at the start of each session (a slide writes a penalty, a crawl on it never heals it)
                    gm.update({k_: min(1.0, v_ + args.mem_decay) for k_, v_ in gm.items() if v_ < 1.0})
                padec.update({int(k_): float(v_) for k_, v_ in mem.get("padec", {}).items()})
                if args.session_laps > 0 and mem.get("meta"):      # a later session (fresh tyres) starts from the push that worked, with a small step
                    meta["push"] = meta["best_push"] = min(args.meta_max, max(args.meta_min, float(mem["meta"].get("push", args.meta_start))))
                    if float(mem["meta"].get("clean_frac", 1.0)) < 1.0:      # laps were unclean last session: the push was over the limit of the car, start lower by 0.02 per unclean lap of ten (8 clean 0.04, 5 clean 0.10)
                        meta["push"] = meta["best_push"] = max(args.meta_min, meta["push"] - 0.2 * (1.0 - float(mem["meta"]["clean_frac"])))
                        print("last session had only %.0f%% clean laps: carried push lowered to %.3f" % (100 * float(mem["meta"]["clean_frac"]), meta["push"]), flush=True)
                    meta["step"] = args.meta_step      # a new session starts with the full step again (the tyres are fresh)
                    meta["prev_best"] = mem["meta"].get("best_time")
                print("memory loaded from %s: %d grip bins, %d braking bands" % (mem_file.name, len(gm), len(padec)), flush=True)
            except Exception as e_:
                print("memory not read (%s)" % e_, flush=True)
        gms = {"bin": None, "use": 0.0, "slid": False, "wide": False, "up": 0, "down": 0, "t_dn": -9.0, "now": False}

        def learn_hit(a, dist):
            if not args.learn_hits or a < args.learn_min:
                return
            for i, (lo, hi, f) in enumerate(learned):
                if abs((lo + hi) / 2 - (dist - 60)) < 90:
                    learned[i] = (lo, hi, max(0.55, f * 0.85))
                    print("hit learned again at lap distance %d: zone factor %.2f" % (dist, learned[i][2]), flush=True)
                    return
            learned.append((dist - 150, dist + 30, 0.85 if a < 40 else 0.7))
            print("hit learned at lap distance %d (%.0f m/s^2): zone %d..%d factor %.2f" % (dist, a, dist - 150, dist + 30, learned[-1][2]), flush=True)

        def hit_braking(sp_):
            """a hard hit while braking: the braking number of the speed band (and the next one up) was too bold there; take it down for the rest of the run"""
            if args.brake_adapt and shared.get("brake", 0.0) > 0.3 and padec:
                bb = int(min(sp_, 79.0) // 10)
                for b_ in (bb, bb + 1):
                    if b_ in padec:
                        padec[b_] = max(8.0, padec[b_] * 0.88)
                print("hit under braking at %.0f m/s: braking numbers of the bands %d and %d lowered" % (sp_, bb * 10, bb * 10 + 10), flush=True)

        def zone_factor(w):
            f = gm.get(int(w.dist // 20), 1.0) if args.grip_map else 1.0
            for lo, hi, ff in args.slow_zone:
                if lo <= w.dist <= hi:
                    f = min(f, ff)
            for lo, hi, ff in learned:
                if lo <= w.dist <= hi:
                    f = min(f, ff)
            return f
        walls = None
        if args.hit_geometry:
            try:      # the track's own collision meshes: a jolt is a structure hit only when a near-vertical face is at (about) zero distance from the car's outline
                sys.path.insert(0, str(Path(__file__).resolve().parent / "gtr2_driving"))
                import hitgeom
                trk_f = next((q for q in Path(args.aiw).parent.iterdir() if q.suffix.lower() == ".trk" and q.stem.lower() == Path(args.aiw).stem.lower()), None)
                t_w = time.time()
                walls = hitgeom.WallIndex(trk_f) if trk_f is not None else None
                print("hit geometry: %s (%.1f s)" % ("%d wall faces from the track meshes, hit gap %.2f m" % (walls.count, args.hit_gap) if walls else "no .trk next to the AIW, acceleration rules only", time.time() - t_w), flush=True)
            except Exception as e:      # never stop a run for it: the acceleration rules stay
                walls = None
                print("hit geometry unavailable (%s: %s): acceleration rules only" % (type(e).__name__, e), flush=True)
        tt = {"phase": 0, "stuck_since": None, "t_stuck": None, "escape_s": None, "dist0": None}      # --trap-test state
        bmar = {}      # brake margin in metres by 40 m of lap distance (the corner's own position), --brake-margin
        bz = {"t": -99.0, "v0": 0.0}      # the last hard braking: when it was last on and the speed it began from
        geo_hits = []      # every jolt over the limit with its distance to the nearest structure (result geo_hits)
        bff = {"t": 0.0, "tv": 0.0, "a": 0.0}      # brake feedforward state (--brake-ff)
        se_until = 0.0      # --slip-ease: the throttle ease holds until this time
        brs = {"t": 0.0, "v": 0.0}      # --brake-rise: the pedal's last value and time
        sig = {"prev": None, "rows": [], "lim": 0}      # --sig-log
        runs_ = Path(__file__).resolve().parent / "gtr2_ui" / "runs"
        _gw = gamewear.Wear()      # per-lap tyre wear [FL FR RL RR] and fuel litres from game memory (the shared-memory wear field is always 1.0)
        runrec = runrecord.RunRecord(runs_, vars(args), root=Path(__file__).resolve().parent)      # events_<id>.log and run_<id>.json: the live files are overwritten by the next session
        runrec.fuel(_gw.fuel())
        flog = fulllog.FullLog(runs_ / ("full_%s.csv" % time.strftime("%Y%m%d_%H%M%S")), "layout %s car %s" % (args.aiw, args.car_key)) if args.full_log else None
        shd = None
        chooser = choose.SectionChooser() if args.horizon_choose else None
        if chooser is not None and args.horizon_trial:      # the learning session's section times (read only: the file is not written in a trial)
            chooser.load(runs_ / (args.horizon_trial + ".choose.json"))
        opt_ = None      # --optimum-path: the fourth model's tracker (shadow, or steering with --optimum-steer)
        if args.optimum_path:
            import numpy as np_
            sys.path.insert(0, str(Path(__file__).resolve().parent))      # the numba cache keys the module as gtr2_driving.optimum.tracker
            from gtr2_driving.optimum import tracker as otk_
            from horizon import model as ohm_
            d_ = np_.load(args.optimum_path)
            P_ = json.loads(Path(args.shadow_model).read_text())
            P_ = P_.get("params", P_)
            opt_ = {"trk": otk_.Tracker(otk_.Path(-d_["x"], -d_["z"]), ohm_.GAIN_V, P_["gain"], wn=args.optimum_wn, interp=args.optimum_track_interp or args.optimum_track_smooth, ahead=args.optimum_track_smooth and not args.optimum_track_no_ahead, sideslip=args.optimum_track_sideslip), "on": False, "n": 0, "back": 0,
                    "gv": np_.asarray(ohm_.GAIN_V, float), "g": np_.asarray(P_["gain"], float), "log": open(runs_ / ("optimum_%s.csv" % time.strftime("%Y%m%d_%H%M%S")), "w", encoding="utf-8", newline="")}
            if args.optimum_line_fix > 0.0:      # where the car keeps running wide, the tracker aims inside (linefix.py)
                from gtr2_driving.optimum import linefix as olf_
                opt_["lf"] = olf_.LineFix(len(d_["x"]), opt_["trk"].p.ds, args.optimum_line_fix, otk_.WHEELBASE)
            if args.optimum_pedals > 0.0:
                from gtr2_driving.optimum import carbook as ocb_, longitudinal as olo_, capability as ocap_
                opt_["s"] = d_["s"]
                opt_["path_s"] = (d_["x"], d_["z"], d_["s"])      # --optimum-learn-off-cap: where along the lap an off-track was
                opt_["v_plain"] = None
                opt_["axle_grip"] = olo_.axle_grip      # plan L K14
                if args.optimum_slip_axle > 0.0:      # plan L K20 (used while --optimum-bump-hold is over 0: a lap switch may turn it on and off)
                    opt_["bump"] = olo_.BumpHold(args.optimum_bump_hold, args.optimum_slip_axle + 0.5 * args.optimum_ease, slip_max=args.optimum_bump_slip, after=args.optimum_bump_after)
                opt_["lon"] = olo_.Longitudinal(d_["s"], (d_["v_lam"] * args.optimum_pedals) if args.optimum_pedals_lam else d_["v"] * math.sqrt(args.optimum_pedals / 0.85), ocb_.CarBook(args.car_key or "gt/maserati_mc12"))
                opt_["kappa"] = d_["kappa"]
                opt_["path_xz"] = (d_["x"], d_["z"])      # plan 12 section 59.10 (K48)
                opt_["sides"] = (np_.asarray(d_["room_l"], float), np_.asarray(d_["room_r"], float)) if "room_l" in d_ else None      # plan L K42
                opt_["room"] = np_.minimum(d_["room_l"], d_["room_r"]) if "room_l" in d_ else None      # plan L K9d: the path's smaller room, at exits the outside
                opt_["v_plain"] = opt_["lon"].v.copy()      # plan H E2: the plan before the braking rebuild (for --optimum-brake-from-lap)
                if args.optimum_brake_decel > 0.0:      # --optimum-brake-decel: rebuild the braking zones from this deceleration (plan G after 5.20)
                    G_ = opt_["lon"]
                    zones_ = lambda keep_, v_=G_.v.copy(), decel_=args.optimum_brake_decel, lat_=args.optimum_lat_max, fast_=args.optimum_brake_decel_fast: olo_.later_braking(G_.s, v_, decel_, lambda u_: float(np_.interp(u_, G_.gv, G_.drive)),      # plan H F6: the book's ax_drive is already net of drag
                                                                              kappa=d_["kappa"], lat_max=lat_, min_gain=args.optimum_brake_min_gain, keep_lat=keep_, turn_rate=args.optimum_brake_keep_turn, fast=fast_)
                    opt_["lon"].v = zones_(args.optimum_brake_keep_lat)
                    if args.optimum_brake_keep_learned:
                        opt_["keepup"] = opt_["lon"].v / zones_(0.5)
                    if LAP_ALT and ola_.PLAN & set(LAP_ALT["alt"].b):      # touch session: the plan of arm B against the one of arm A
                        b_ = LAP_ALT["alt"].b
                        opt_["planb"] = zones_(b_.get("optimum_brake_keep_lat", args.optimum_brake_keep_lat), decel_=b_.get("optimum_brake_decel", args.optimum_brake_decel), lat_=b_.get("optimum_lat_max", args.optimum_lat_max), fast_=b_.get("optimum_brake_decel_fast", args.optimum_brake_decel_fast)) / opt_["lon"].v
                        print("lap alt: arm B plans up to %.1f %% more speed in the braking zones, plan lap %.2f s against %.2f" % (100.0 * float(opt_["planb"].max() - 1.0), float(np_.sum(np_.diff(G_.s) / (G_.v * opt_["planb"])[:-1])), float(np_.sum(np_.diff(G_.s) / G_.v[:-1]))), flush=True)
                    for w_ in olo_.validate_plan(G_.s, G_.v, d_["kappa"], decel_max=max(args.optimum_brake_decel, args.optimum_brake_decel_fast) + 3.5):      # revision 9: check every rebuilt plan
                        print("optimum: plan check: " + w_, flush=True)
                    print("optimum: braking zones rebuilt at %.1f m/s2 (plan lap %.1f s)" % (args.optimum_brake_decel, float(np_.sum(np_.diff(G_.s) / G_.v[:-1]))), flush=True)
                if args.optimum_measured_exits:      # plan H P1 (first form): exits capped by the measured drive acceleration (M2) and the ellipse
                    opt_["lon"].v = olo_.measured_exits(opt_["lon"].s, opt_["lon"].v, d_["kappa"], lat_max=args.optimum_lat_max or 24.0)
                    print("optimum: exits on the measured drive (plan lap %.1f s)" % float(np_.sum(np_.diff(opt_["lon"].s) / opt_["lon"].v[:-1])), flush=True)
                opt_["lon"].brake_map = args.optimum_brake_map
                opt_["lon"].fb_clip = {"on": True, "off": False}.get(args.optimum_fb_clip)      # revision 8: separate from the brake map
                opt_["v_brk"] = opt_["lon"].v.copy()
                opt_["lon"].guard_decel = args.optimum_brake_guard
                opt_["lon"].guard_lat = args.optimum_lat_max
                opt_["lon"].guard_margin = args.optimum_brake_guard_margin
                opt_["lon"].guard_envelope = args.optimum_brake_envelope
                opt_["lon"].kappa = d_["kappa"]
                opt_["vbase"] = opt_["lon"].v.copy()
                opt_["v_first"] = opt_["vbase"]      # the plan before anything learned (--optimum-approach's ratios are to it)
                moved_ = 0.0      # m the line was shifted at each point, + = more room on the left
                if args.optimum_line_shift:      # plan L K39: the shifts that measured faster
                    from gtr2_driving.optimum import linetrial as olt_
                    t_ = opt_["trk"].p
                    sh_, am_, sp_ = olt_.load(args.optimum_line_shift, args.optimum_path)
                    X_, Y_, tf_, tm_ = olt_.LineTrial(d_["s"], t_.X, t_.Y, t_.psi, d_["kappa"], d_["v"], d_["room_l"], d_["room_r"], 0, am_).shifted(sh_)
                    opt_["trk"].p = otk_.Path(X_, Y_)
                    opt_["lon"].v = opt_["vbase"] = opt_["vbase"] * (tf_ if sp_ else 1.0)
                    moved_ = tm_
                    print("optimum: line shifted by up to %.2f m (%s)" % (float(np_.abs(tm_).max()), args.optimum_line_shift), flush=True)
                if args.optimum_line_trial:      # plan L K39; after --optimum-line-shift, a trial moves from the shifted line
                    from gtr2_driving.optimum import linetrial as olt_
                    t_ = opt_["trk"].p
                    opt_["trial"] = olt_.LineTrial(d_["s"], t_.X, t_.Y, t_.psi, d_["kappa"], d_["v"], d_["room_l"] + moved_, d_["room_r"] - moved_, args.optimum_line_trial, args.optimum_line_trial_three or 0.25, args.optimum_line_trial_three > 0.0)
                    opt_["vtrial"] = opt_["vbase"].copy()
                if args.optimum_speed_probe:
                    from gtr2_driving.optimum import linetrial as olt_
                    at_ = olt_.corners(d_["s"], d_["kappa"], d_["v"])
                    rid_, starts_ = olt_.regions(at_, d_["v"])
                    opt_["sprobe"] = {"rid": rid_, "n": len(at_)}
                    print("optimum speed probe: corners at " + " ".join("%.0f" % d_["s"][i_] for i_ in at_) + " m, regions from " + " ".join("%.0f" % d_["s"][i_] for i_ in starts_) + " m", flush=True)
                if args.optimum_speed_test or args.optimum_speed_trim or args.optimum_speed_margin:      # each corner a little slower and faster in practice, the quicker kept
                    from gtr2_driving.optimum import linetrial as olt_, speedtest as ost_
                    at_ = olt_.corners(d_["s"], d_["kappa"], d_["v"])
                    rid_, starts_ = olt_.regions(at_, d_["v"])
                    ds_ = float(d_["s"][1] - d_["s"][0])
                    if args.optimum_speed_test:
                        amp_, first_, tau_ = args.optimum_speed_test
                        seed_ = int(time.time()) % 1000000
                        base_ = None
                        if args.optimum_speed_trim:      # a second round: each level around what the event's first test kept
                            from gtr2_driving.optimum import eventmem as oem_
                            base_ = oem_.load_trim(Path(__file__).resolve().parent / "gtr2_ui" / "runs" / args.optimum_event_load, len(at_))
                            print("optimum speed test, second round: " + ("practice kept nothing, testing around the plan" if base_ is None else "around " + " ".join("%.3f" % q_ for q_ in base_)), flush=True)
                        opt_["stest"] = {"t": ost_.SpeedTest([float(d_["s"][i_]) for i_ in starts_] + [float(d_["s"][-1]) - 20.0], amp_, tau_, seed_, base_), "rid": rid_, "first": int(first_), "ds": ds_}
                        if base_ is not None:
                            opt_["trim"] = olt_.speed_shape(rid_, opt_["stest"]["t"].shift(-1), 1.0, ds_)
                        print("optimum speed test: seed %d, %g of the speed, flying laps %d to %d, kept from %g s; corners at " % (seed_, amp_, int(first_), int(first_) + ost_.LAPS - 1, tau_) + " ".join("%.0f" % d_["s"][i_] for i_ in at_) + " m", flush=True)
                    elif args.optimum_speed_margin:
                        opt_["trim"] = olt_.speed_shape(rid_, np_.ones(len(at_)), args.optimum_speed_margin, ds_)
                        print("optimum speed margin: %.3f more than planned everywhere" % args.optimum_speed_margin, flush=True)
                    else:
                        from gtr2_driving.optimum import eventmem as oem_
                        trim_ = oem_.load_trim(Path(__file__).resolve().parent / "gtr2_ui" / "runs" / args.optimum_event_load, len(at_))
                        if trim_ is None:
                            print("optimum speed trim: practice kept nothing (no speed test there)", flush=True)
                        else:
                            opt_["trim"] = olt_.speed_shape(rid_, np_.asarray(trim_) - 1.0, 1.0, ds_)
                            print("optimum speed trim: " + " ".join("%.3f" % q_ for q_ in trim_), flush=True)
                if args.optimum_speed_trial:      # plan M: a randomised speed screen, corner by corner
                    from gtr2_driving.optimum import linetrial as olt_
                    at_ = olt_.corners(d_["s"], d_["kappa"], d_["v"])
                    rid_, starts_ = olt_.regions(at_, d_["v"])
                    opt_["strial"] = {"v0": opt_["vbase"].copy(), "rid": rid_, "n": len(at_), "k": None}
                    print("optimum speed trial: corners at " + " ".join("%.0f" % d_["s"][i_] for i_ in at_) + " m, regions from " + " ".join("%.0f" % d_["s"][i_] for i_ in starts_) + " m", flush=True)
                if args.optimum_speed_pattern:      # plan M: the speed trial's measured pattern against the flat plan, alternate laps
                    from gtr2_driving.optimum import linetrial as olt_
                    at_ = olt_.corners(d_["s"], d_["kappa"], d_["v"])
                    rid_, starts_ = olt_.regions(at_, d_["v"])
                    opt_["strial"] = {"v0": opt_["vbase"].copy(), "rid": rid_, "n": len(at_), "k": None, "fix": olt_.pattern_signs(args.optimum_speed_pattern[0], len(at_))}
                    print("optimum speed pattern: %s amplitude %s, corners at " % (args.optimum_speed_pattern[0], args.optimum_speed_pattern[1]) + " ".join("%.0f" % d_["s"][i_] for i_ in at_) + " m", flush=True)
                if args.optimum_early_throttle > 0.0:
                    from gtr2_driving.optimum import linetrial as olt_
                    at_ = olt_.corners(d_["s"], d_["kappa"], d_["v"])
                    rid_, starts_ = olt_.regions(at_, d_["v"])
                    below_ = args.optimum_early_throttle_below      # a corner planned at this speed or more gets no early throttle at all
                    fast_ = [bool(d_["v"][i_] >= below_) for i_ in at_] if below_ > 0.0 else []
                    opt_["early"] = {"l": olo_.EarlyThrottle(len(starts_), fast_), "rid": rid_}
                    if fast_:
                        print("optimum early throttle: none in corners planned at %g m/s or more: " % below_ + " ".join("%.0f" % d_["s"][i_] for i_, f_ in zip(at_, fast_) if f_) + " m", flush=True)
                    print("optimum early throttle: level %g until a corner takes it back; regions from " % args.optimum_early_throttle + " ".join("%.0f" % d_["s"][i_] for i_ in starts_) + " m", flush=True)
                if args.optimum_time_learn:      # plan M: each corner's planned speed learned from its time
                    from gtr2_driving.optimum import linetrial as olt_, timelearn as otl_
                    at_ = olt_.corners(d_["s"], d_["kappa"], d_["v"])
                    rid_, starts_ = olt_.regions(at_, d_["v"])
                    tl_ = otl_.CornerTimeLearner([d_["s"][i_] for i_ in starts_] + [d_["s"][-1] - 5.0], *args.optimum_time_learn, seed=args.optimum_time_seed, bold=args.optimum_time_bold, agree=args.optimum_time_agree)
                    opt_["tlearn"] = {"l": tl_, "v0": opt_["vbase"].copy(), "rid": rid_, "pairs": 0}
                    print("optimum time learner: delta %g step %g, corners at " % tuple(args.optimum_time_learn) + " ".join("%.0f" % d_["s"][i_] for i_ in at_) + " m", flush=True)
                    if args.optimum_wide_back or (LAP_ALT and "optimum_wide_back" in LAP_ALT["alt"].b):
                        opt_["wwatch"] = otl_.WideWatch(tl_.n, args.optimum_wide_back_over)
                    if args.optimum_event_load:
                        m_ = oem_.load_time(runs_ / args.optimum_event_load, tl_.n)
                        if m_ is None:
                            print("event memory: no time multipliers from practice", flush=True)
                        else:
                            tl_.m = np_.array(m_)
                            if opt_.get("keepup") is not None:      # --optimum-brake-keep-learned: the old turn-in where practice found more speed slower
                                opt_["tlearn"]["v0"] = opt_["tlearn"]["v0"] / opt_["keepup"] * otl_.where_faster_paid(rid_, m_, opt_["keepup"])
                                if opt_.get("planb") is not None:
                                    opt_["planb"] = otl_.where_faster_paid(rid_, m_, opt_["planb"])
                                print("turn-in braking: further only at corners " + " ".join("%.0f" % d_["s"][i_] for i_, q_ in zip(at_, m_) if q_ >= 0.999) + " m", flush=True)
                            opt_["vbase"] = opt_["tlearn"]["v0"] * tl_.factor(rid_, None, float(d_["s"][1] - d_["s"][0]))
                            gb_ = LAP_ALT["alt"].b.get("optimum_corner_gain") if LAP_ALT else None
                            pb2_ = LAP_ALT["alt"].b.get("optimum_pair_fit") if LAP_ALT else None
                            gt_ = LAP_ALT["alt"].b.get("optimum_corner_gain_to") if LAP_ALT else None
                            if args.optimum_corner_gain or gb_ is not None or args.optimum_pair_fit or pb2_ is not None:
                                hi_ = oem_.load_time_hist(runs_ / args.optimum_event_load, tl_.n)
                                if hi_ is None and (args.optimum_pair_fit or pb2_):
                                    print("pair fit: practice saved no pairs, the corners stay as learned", flush=True)
                                mf_ = tl_.multipliers() if hi_ is None else otl_.pair_fit(hi_[0], tl_.multipliers(), hi_[1])
                                ma_, mc_ = [otl_.raised(mf_ if p_ else tl_.multipliers(), q_, c_) for p_, q_, c_ in ((args.optimum_pair_fit, args.optimum_corner_gain, args.optimum_corner_gain_to), (args.optimum_pair_fit if pb2_ is None else pb2_, args.optimum_corner_gain if gb_ is None else gb_, args.optimum_corner_gain_to if gt_ is None else gt_))]
                                print("corner speeds " + " ".join("%.3f" % x_ for x_ in ma_) + ("" if gb_ is None and pb2_ is None and gt_ is None else ", arm B " + " ".join("%.3f" % x_ for x_ in mc_)), flush=True)
                                ca_, cb_ = [tl_.shape(rid_, q_, float(d_["s"][1] - d_["s"][0])) for q_ in (ma_, mc_)]
                                opt_["vbase"] = opt_["tlearn"]["v0"] * ca_
                                if gb_ is not None or pb2_ is not None or gt_ is not None:      # touch session: arm B's corner speeds against arm A's
                                    opt_["planb"] = opt_.get("planb", 1.0) * cb_ / ca_
                            # lon.v follows with the section factors below, from vbase
                            print("event memory: time multipliers from practice " + " ".join("%.2f" % x_ for x_ in m_), flush=True)
                            if args.optimum_cold_scale:      # the increases only as far as the tyres are warm
                                t_ = oem_.load_tyre(runs_ / args.optimum_event_load)
                                if t_ is None:
                                    print("cold scale: no tyre temperatures from practice, not applied", flush=True)
                                else:
                                    opt_["warm"] = {"cold": t_[0], "ref": t_[1], "w": None, "t": -9.0, "ds": float(d_["s"][1] - d_["s"][0])}
                                    print("cold scale: learned increases from %.0f C (none) to %.0f C (all)" % (t_[0] - 273.15, t_[1] - 273.15), flush=True)
                            if args.optimum_time_alt:      # A: as learned; B: further where the pairs ran out
                                ds_ = float(d_["s"][1] - d_["s"][0])
                                mb_ = tl_.extended(oem_.load_time_pairs(runs_ / args.optimum_event_load), args.optimum_time_alt)
                                opt_["talt"] = {"v": (opt_["vbase"], opt_["tlearn"]["v0"] * tl_.shape(rid_, mb_, ds_)), "m": mb_}
                                print("time alt: B plans " + " ".join("%.3f" % x_ for x_ in mb_) + " against A " + " ".join("%.3f" % x_ for x_ in m_), flush=True)
                if args.optimum_factorial:      # plan M factorial (brief 2026-12-21 day)
                    from gtr2_driving.optimum import linetrial as olt_
                    t_ = opt_["trk"].p
                    ft_ = olt_.LineTrial(d_["s"], t_.X, t_.Y, t_.psi, d_["kappa"], d_["v"], d_["room_l"], d_["room_r"], 0)
                    fX_, fY_, fm_, fsh_, fs0_ = olt_.factorial(ft_, d_["s"], d_["v"], *args.optimum_factorial)
                    opt_["fac"] = {"P0": t_, "P1": otk_.Path(fX_, fY_), "v0": opt_["vbase"].copy(), "sh": fsh_, "cell": None, "cellf": olt_.factorial_cell}
                    print("optimum factorial: corner minimum at %.0f m, line moved by up to %.2f m, speed shape %.3f..%.3f" % (fs0_, float(np_.abs(fm_).max()), float(fsh_.min()), float(fsh_.max())), flush=True)
                opt_["f"] = np_.ones(int(d_["s"][-1] // 250.0) + 1)      # --optimum-learn: speed factor per 250 m section, this run only (no stored map, G12)
                if args.optimum_event_load:      # what practice learned in this event (plan L, Q-min)
                    opt_["f"] = np_.array(oem_.load(runs_ / args.optimum_event_load, oem_.key(Path(args.aiw).stem, args.car_key, args), len(opt_["f"])))
                    opt_["lon"].v = opt_["vbase"] * olo_.section_factors(d_["s"], opt_["f"], args.optimum_factor_blend)
                    print("event memory: factors from practice " + " ".join("%.3f" % f_ for f_ in opt_["f"]), flush=True)
                    finb_ = LAP_ALT["alt"].b.get("optimum_finish") if LAP_ALT else None
                    if args.optimum_finish > 0.0 or finb_ is not None:      # what practice left unfinished
                        gr_ = oem_.load_grip(runs_ / args.optimum_event_load, len(opt_["f"]))
                        if gr_ is None:
                            print("unfinished sections: practice saved no grip, nothing raised", flush=True)
                        else:
                            un_ = np_.array(oem_.unfinished(gr_))
                            fa_, fb_ = [opt_["f"] * np_.where(un_, 1.0 + q_, 1.0) for q_ in (args.optimum_finish, args.optimum_finish if finb_ is None else finb_)]
                            if finb_ is not None:      # touch session: arm B's factors against arm A's
                                opt_["planb"] = opt_.get("planb", 1.0) * olo_.section_factors(d_["s"], fb_, args.optimum_factor_blend) / olo_.section_factors(d_["s"], fa_, args.optimum_factor_blend)
                            if args.optimum_finish_from > 1:      # the raise waits for its lap (below, at the lap change)
                                opt_["finwait"] = fa_ / opt_["f"]
                            else:
                                opt_["f"] = fa_
                            opt_["lon"].v = opt_["vbase"] * olo_.section_factors(d_["s"], opt_["f"], args.optimum_factor_blend)
                            print("unfinished sections: " + (" ".join("%d m (grip %.2f)" % (250 * i_, gr_[i_]) for i_ in np_.flatnonzero(un_)) or "none") + ", raised by %g%s" % (args.optimum_finish, "" if finb_ is None else ", arm B by %g" % finb_), flush=True)
                    if args.optimum_cold_factors:      # what --optimum-cold-scale scales down with the time multipliers
                        opt_["f0"] = opt_["f"].copy()
                    if args.optimum_rear_cap > 0.0:      # plan M M3
                        opt_["rmem"] = oem_.load_rear(runs_ / args.optimum_event_load)
                        print("event memory: rear capability " + (("%.3f, rear-limited sections %s" % (opt_["rmem"]["mu"], [i_ for i_, v_ in enumerate(opt_["rmem"]["share"]) if v_ >= 0.5])) if opt_["rmem"] else "none saved"), flush=True)
                if args.optimum_learn and not args.optimum_event_load:      # what a lap did not exercise teaches nothing upward, whatever held it (holdback.py)
                    from gtr2_driving.optimum import linetrial as olt_, holdback as ohb_
                    at_ = olt_.corners(d_["s"], d_["kappa"], d_["v"])
                    opt_["hb"] = ohb_.Holdback(d_["s"], opt_["v_first"], d_["kappa"], olt_.regions(at_, d_["v"])[0])
                    if args.optimum_holdback_release:      # plan Passport change 10: a second count for the section learner, without the ceiling's holds
                        opt_["hbs"] = ohb_.Holdback(d_["s"], opt_["v_first"], d_["kappa"], olt_.regions(at_, d_["v"])[0])
                if args.optimum_approach or args.optimum_event_load:      # plan Passport: the ceiling of a plan never driven (in later sessions: the one practice saved)
                    from gtr2_driving.optimum import linetrial as olt_, approach as oap_
                    at_ = olt_.corners(d_["s"], d_["kappa"], d_["v"])
                    rid_ = olt_.regions(at_, d_["v"])[0]
                    saved_ = oem_.load_approach(runs_ / args.optimum_event_load, oap_.Approach.cells(d_["s"]), args.optimum_approach_driven, args.optimum_approach_driven_over) if args.optimum_event_load else None
                    if saved_ or args.optimum_approach and not args.optimum_event_load:
                        ap_ = oap_.Approach(d_["s"], opt_["v_first"], d_["kappa"], rid_, args.optimum_brake_decel or 10.5, *(args.optimum_approach or (1.0, 0.0)), room=args.optimum_approach_room, grip=args.optimum_approach_grip or None, under=args.optimum_approach_grip_under or None, retry=args.optimum_approach_retry, lift=args.optimum_approach_lift or None, recheck=args.optimum_approach_recheck, faster=args.optimum_approach_faster or None, carry=args.optimum_approach_carry or None, window=args.optimum_approach_window or None)
                        if saved_:
                            ap_.load(saved_)
                            print("approach: practice's ceilings by corner " + " ".join("%.3f" % q_ for q_ in ap_.r), flush=True)
                        else:
                            opt_["appr"] = ap_
                            print("approach: corners at most %g of the plan at first, then %g over what was driven; corners at " % (args.optimum_approach[0], args.optimum_approach[1]) + " ".join("%.0f" % d_["s"][i_] for i_ in at_) + " m", flush=True)
                        opt_["lon"].set_ceiling(ap_.ceiling())
                opt_["bad"] = np_.zeros_like(opt_["f"], dtype=bool)
                opt_["hold"] = np_.zeros_like(opt_["f"], dtype=bool)
                opt_["nlow"] = np_.zeros(len(opt_["f"]), dtype=int)
                opt_["npart"] = np_.zeros(len(opt_["f"]))      # --optimum-learn-part: loops on part throttle, and all loops, per section this lap
                opt_["ntot"] = np_.zeros(len(opt_["f"]))
                opt_["nease"], opt_["ease_hist"] = np_.zeros(len(opt_["f"])), []      # --optimum-learn-ease: loops with the K18 ease cutting, per section this lap
                opt_["lap"] = None
            opt_["log"].write("t,lap,x,z,speed,cmd,steer,e,dpsi,ff,fb,on\n")
            print("optimum tracker: path %s, %s" % (Path(args.optimum_path).name, "steers the flying laps" if args.optimum_steer else "shadow only"), flush=True)
            # what this run really drives with, read from the controller's own arrays, so that a log names its configuration (2026-12-15)
            print("RUNCHECK options " + " ".join("%s=%s" % (k_[8:], Path(str(v_)).name if k_.endswith("path") else v_) for k_, v_ in sorted(vars(args).items()) if k_.startswith("optimum_") and v_ not in (None, False, 0, 0.0)), flush=True)
            if args.optimum_pedals > 0.0:
                from gtr2_driving import telecheck as otc_
                vb_ = opt_["v_plain"] if args.optimum_pedals_lam else None
                for w_ in otc_.path_problems(d_["s"], d_["kappa"], vb_ if vb_ is not None else opt_["lon"].v, d_["v_lam"] * args.optimum_pedals if vb_ is not None else opt_["lon"].v):
                    print("RUNCHECK WARNING path: " + w_, flush=True)
                print("RUNCHECK plan lap %.2f s, largest lateral %.1f m/s2" % (float(np_.sum(np_.diff(opt_["lon"].s) / opt_["lon"].v[:-1])), float((opt_["lon"].v ** 2 * np_.abs(d_["kappa"])).max())), flush=True)
        hz = {"on": False, "n": 0, "back": 0, "why": {}}      # --horizon-steer: loops steered by the controller, loops handed back and why
        if args.horizon_steer:
            args.shadow = True
        if args.shadow:
            try:
                shd = shadow.Shadow(args.shadow_model, args.shadow_path, args.car_key, runs_ / ("shadow_%s.csv" % time.strftime("%Y%m%d_%H%M%S")), grips=args.horizon_grips,
                                     period=1.0 / solve_hz, workers=max(1, args.horizon_workers), predict_every=max(1, args.predict_every), dt=args.horizon_dt, horizon=args.horizon_len, predict_pedal=args.horizon_predict_pedal, anchor_pedal=args.horizon_from_lap if args.horizon_anchor_pedal else 0, learn_file=runs_ / args.horizon_learn if args.horizon_learn else None, trial_file=runs_ / args.horizon_trial if args.horizon_trial else None, slip_cap=args.horizon_slip_cap, samples=args.horizon_samples, settle=args.horizon_settle)
                print("shadow mode: horizon controller in its own process, log %s" % "shadow_*.csv", flush=True)
            except Exception as e:      # never stop a drive for it
                print("shadow mode not started (%s: %s)" % (type(e).__name__, e), flush=True)
        prov = provoke.Provoker(args.provoke[0], args.provoke[1], args.provoke_kind, args.provoke_levels, abort_deg=args.provoke_abort) if args.provoke else None
        if prov is not None:
            prov.ignore_impacts = args.provoke_ignore_impacts
        live_f = {"sig": None, "ev": None}      # real-time logs (policy 29 Nov): one flushed line per signal row and per event, so a test can be watched and stopped while it runs
        try:
            runrec.file("full", getattr(flog.f, "name", None) if flog is not None and flog.f is not None else None)
            runrec.file("optimum", opt_["log"].name if opt_ is not None else None)
            live_f["ev"] = (runs_ / "events_live.log").open("w", encoding="utf-8", buffering=1)
            if args.sig_log:
                live_f["sig"] = (runs_ / "signals_live.csv").open("w", encoding="utf-8", buffering=1)
                live_f["sig"].write("t,speed,sideslip,yawrate,front_grip,rear_grip,lap,x,z,plan_speed,gear,rpm,duty,brake,lat_err,line_off,target_v,herr,steer,aim,br,lat_fl,lat_fr,lat_rl,lat_rr,load_fl,load_fr,load_rl,load_rr,ax_lat,ax_long,ay_vert,lvc,ld,duty0,brake0,lim,a_lat,kk,gscale,cv0,cv1,ofg,org\n")
        except OSError:
            pass

        def live_event(kind, t_, x_, z_, speed_, info_=""):
            try:
                if live_f["ev"] is not None:
                    live_f["ev"].write("%.2f %s x=%.0f z=%.0f v=%.1f %s\n" % (t_, kind, x_, z_, speed_, info_))
            except OSError:
                pass
            runrec.event("%.2f %s x=%.0f z=%.0f v=%.1f %s\n" % (t_, kind, x_, z_, speed_, info_))
        sid = {"hist": [], "k": {}}      # steering identification (--steer-id): samples of yaw rate per steering command per m/s, by speed bin
        stn = {"g": {},"last": 0.0, "hist": [], "lat2": 0.0, "lat_n": 0, "lats": []}      # Stanley follower: learned steering gain per speed bin, cross-track statistics
        gearcar = cargears.load(args.car_key) if args.gear_opt and args.car_key else None
        print("gear optimisation: %s (car key %r, option %s)" % ("on, gears %s, limit %.0f" % ([round(x, 2) for x in gearcar["gears"]], gearcar["limit"]) if gearcar else "off", args.car_key, args.gear_opt), flush=True)
        live = {"a_lat": args.live_lat, "a_brk": args.live_brake, "kk": args.live_k, "sx": 0.0, "sy": 0.0, "sxx": 0.0, "sxy": 0.0, "n": 0, "t": 0.0, "lat_lo": 99.0, "lat_hi": 0.0, "brk_lo": 99.0, "brk_hi": 0.0, "pen": 0}
        dyn = {"t": 0.0, "tc": 1.0, "abs": 1.0, "radius": [], "base": [], "tc_n": 0, "thr_n": 0, "abs_n": 0, "brk_n": 0}
        pending = None      # the last impact on the main line, judged one sample later: a single-sample spike on plain road is a seam in the track mesh, not a collision
        steer_travel, last_steer = 0.0, 0.0      # sum of |change of the steering command| per loop on the main line: a jerkiness measure
        off_buckets = {}
        off_lat = {}
        max_lat = 0.0
        STAGE_MOVED = []
        merged_at = None
        ft = {"phase": 0, "until": 0.0, "proc": None, "sum": [[0.0, 0.0], [0.0, 0.0], [0.0, 0.0]], "prev": None}
        lp = {"next": time.perf_counter()}
        cpu = cpumon.CpuMonitor(runs_ / ("cpu_%s.csv" % time.strftime("%Y%m%d_%H%M%S")), solver_pids=lambda: [pr_.pid for pr_ in shd.procs] if shd is not None else [])
        cpu_loop, cpu_prev = [], [None]
        lps = cpumon.SectionTimer() if args.loop_profile else None
        print("loop rate: %s, axis thread: %s, controller packets: %s" % ("%.0f Hz" % loop_hz if loop_hz > 0 else "old sleep (about 43 Hz)", "%.0f Hz" % axis_hz if axis_hz > 0 else "old sleep", "%.0f Hz, %d worker(s)" % (solve_hz, args.horizon_workers)), flush=True)
        while state["run"] and time.time() - t0 < args.total:
            if lps: lps.mark("sleep")
            tel = tm.read()
            if tel is None:
                time.sleep(0.05); continue
            if lps: lps.mark("read")
            now = time.time()
            if cpu_prev[0] is not None:
                cpu_loop.append(1000.0 * (now - cpu_prev[0]))
            cpu_prev[0] = now
            if tel["speed"] > 0.3 and not STAGE_MOVED:
                STAGE_MOVED.append(1); STAGE("first_movement")
            x, z = tel["pos"][0], tel["pos"][2]
            yaw, speed = tel["yaw"], tel["speed"]
            dt = max(now - prev_t, 1e-3)
            if args.yaw_window > 0.0:      # yaw rate over at least yaw_window seconds: one short read interval cannot amplify a yaw step
                yaw_hist.append((now, yaw))
                while len(yaw_hist) > 2 and now - yaw_hist[1][0] >= args.yaw_window:
                    yaw_hist.pop(0)
                yawrate = 0.0 if len(yaw_hist) < 2 else wrap(yaw - yaw_hist[0][1]) / max(now - yaw_hist[0][0], 1e-3)
            else:
                yawrate = 0.0 if prev_yaw is None else wrap(yaw - prev_yaw) / dt
            prev_yaw, prev_t = yaw, now
            if lps: lps.mark("yaw")
            if flog is not None:
                flog.row(now - t0, tel, shared)
            if lps: lps.mark("flog")
            if shd is not None:
                shd.feed(now - t0, tel, shared)
            if lps: lps.mark("feed")
            if args.sig_log:
                if sig["prev"] is None or now - sig["prev"][2] >= 0.1:
                    stuck_ = now - last_move > 3.0      # keep logging while the car is stuck (the recovery attempts)
                    if sig["prev"] is not None and (speed > 8.0 or stuck_ or args.sig_low):
                        mvx, mvz = x - sig["prev"][0], z - sig["prev"][1]
                        if mvx * mvx + mvz * mvz > 0.25 or stuck_ or args.sig_low:
                            wl_ = tel["wheels"]
                            sig["rows"].append((round(now - t0, 2), round(speed, 1), round(wrap(track.yaw_of(mvx, mvz) - yaw), 1), round(yawrate, 1), round(min(w_["grip"] for w_ in wl_[:2]), 2), round(min(w_["grip"] for w_ in wl_[2:]), 2), tel["lap"], int(x), int(z), round(sig.get("tv", 0.0), 1), tel["gear"], int(tel["rpm"]), round(shared["duty"], 2), round(shared["brake"], 2), round(sig.get("lat", 0.0), 2), round(sig.get("line", 0.0), 2), round(sig.get("tvg", 0.0), 1), round(herr, 1), round(shared["steer"], 2), round(sig.get("aim", 0.0), 2), sig.get("br", ""), *[round(w_["lat"], 1) for w_ in tel["wheels"]], *[round(w_["load"], 1) for w_ in tel["wheels"]], round(tel["accel"][0], 2), round(tel["accel"][2], 2), round(tel["accel"][1], 2), round(sig.get("lvc", 0.0), 1), round(sig.get("ld", 0.0), 1), round(sig.get("duty0", 0.0), 2), round(sig.get("brake0", 0.0), 2), int(sig.get("lim", 0)), round(live["a_lat"], 2), round(live["kk"] * 1e4, 2), round(sig.get("gs", 1.0), 3), round(sig.get("cv0", 0.0), 1), round(sig.get("cv1", 0.0), 1), round(sig.get("ofg", -1.0), 2), round(sig.get("org", -1.0), 2)))
                            if live_f["sig"] is not None:
                                try:
                                    live_f["sig"].write(",".join(str(v_) for v_ in sig["rows"][-1]) + "\n")
                                except OSError:
                                    live_f["sig"] = None
                    sig["prev"] = (x, z, now)
            if lps: lps.mark("siglog")
            if args.focus_test:
                if ft["phase"] == 0 and now - t0 > args.focus_test[0] and speed > 25:
                    ft["phase"], ft["until"] = 1, now + args.focus_test[1]
                    si = subprocess.STARTUPINFO(); si.dwFlags = 1; si.wShowWindow = 7 if os.environ.get("GTR2_FT_NOACTIVATE") else 1     # 7 = minimised, not activated
                    ft["proc"] = subprocess.Popen(["notepad.exe"], startupinfo=si); ft["prev"] = None
                    print("focus test: Notepad opened at t=%.1f" % (now - t0), flush=True)
                elif ft["phase"] == 1 and now > ft["until"]:
                    ft["phase"] = 2; ft["prev"] = None
                    ft["proc"].kill(); print("focus test: Notepad closed at t=%.1f" % (now - t0), flush=True)
                if ft["prev"] is not None and speed > 15 and ft["phase"] in (0, 1, 2) and ft["sum"] is not None:
                    q = ft["prev"]; mv = ((x - q[0]) ** 2 + (z - q[1]) ** 2) ** 0.5
                    if (ft["phase"] == 0 and now - t0 > 5) or ft["phase"] > 0:
                        ft["sum"][ft["phase"]][0] += mv; ft["sum"][ft["phase"]][1] += speed * (now - q[2])
                ft["prev"] = (x, z, now)
            if speed > 0.3:
                last_move = now
            if tel["lap"] != last_lap:
                result["lap_changes"].append({"t": round(now - t0, 1), "lap": tel["lap"]})
                print("t=%5.1f lap counter %d -> %d" % (now - t0, last_lap, tel["lap"]), flush=True)
                last_lap = tel["lap"]
                ilc_lap, ilc["acc"] = ilc["acc"], {}      # the errors of the lap that just ended; a new lap starts empty
                if args.session_laps > 0 and finish_at is None:      # a lap is done: judge it and adjust the push for the next one (not once the run is finishing: the counter ticked again 20 s and 3.5 s after the last lap, Monza 4, and those were scored as laps of 20.13 s and 3.51 s)
                    n_imp = len([i_ for i_ in impacts if not i_.get("pit")])
                    n_lim = len([e_ for e_ in limit_events if e_["seconds"] >= 0.06])
                    clean_ = False
                    if meta["t"] is not None:      # the first change only ends the out lap
                        lt_ = now - meta["t"]
                        gt_ = round(tel["lap_start"] - meta["ls"], 3) if meta.get("ls") is not None and tel.get("lap_start", 0.0) > meta["ls"] else None      # the game's own lap time
                        print("SESSION game lap time %s s (clock %.3f)" % (gt_, lt_), flush=True)
                        d_imp, d_lim, d_kerb = n_imp - meta["imp"], n_lim - meta["lim"], len(kerbs) - meta["kerb"]
                        d_bad = len(failing(impacts)) - meta["bad_imp"]      # without the underbody on a kerb (user, 2026-12-17)
                        clean_ = d_bad == 0 and d_lim == 0      # kerb strikes no longer count (user, 2026-11-19): only an impact or all four wheels beyond the white line makes a lap unclean
                        if args.ilc > 0.0 and clean_:      # learn from this clean lap: move the aim point against the error the car had at each 10 m
                            for k_, v_ in ilc_lap.items():
                                if len(v_) >= 2:
                                    ilc["corr"][k_] = max(-args.ilc_max, min(args.ilc_max, args.ilc_keep * ilc["corr"].get(k_, 0.0) - args.ilc * sum(v_) / len(v_)))
                            print("ILC: %d bins learned, largest shift %.1f m" % (len(ilc["corr"]), max([abs(c_) for c_ in ilc["corr"].values()] or [0.0])), flush=True)
                        used_ = meta["push"]
                        slid_ = gms["down"] - meta.get("down0", 0)      # bins the car slid in during this lap
                        meta["down0"] = gms["down"]
                        if clean_:
                            meta["bad"] = 0
                            meta["run"] = meta.get("run", 0) + 1
                            if meta["run"] >= 3:      # three clean laps in a row: one failed lap is not a ceiling, the cap on the push is lifted so it can climb again
                                meta.pop("hi", None)
                        else:
                            meta["run"] = 0
                        if clean_ and (meta["best"] is None or lt_ < meta["best"]):
                            meta["best"], meta["best_push"] = lt_, used_
                            meta["map_best"] = meta.get("map0")      # the maps this fastest clean lap started with
                            meta["push"] = min(args.meta_max, used_ + meta["step"])
                            if meta.get("hi") is not None:
                                meta["push"] = min(meta["push"], used_ + 0.5 * max(0.0, meta["hi"] - used_))      # a push already failed: go only half way to it (bisection)
                            meta["step"] = min(args.meta_step_max, meta["step"] * args.meta_grow)      # gallop: a clean, faster lap makes the next step bigger (--meta-grow 2: 0.02, 0.04, 0.08 ...) until a lap fails and the back-off shrinks it
                        elif clean_:
                            ref_ = max(meta["best_push"], used_) if args.meta_clean_climb else meta["best_push"]      # --meta-clean-climb: a clean lap that is not faster (tyre wear, fuel) still shows the push is possible: climb from the push just driven
                            meta["push"] = min(args.meta_max, ref_ + 0.5 * meta["step"])
                            if meta.get("hi") is not None:
                                meta["push"] = min(meta["push"], ref_ + 0.5 * max(0.0, meta["hi"] - ref_))      # never above half way to a push that failed
                            meta["step"] = max(0.004, meta["step"] * 0.7)
                        else:      # an unclean lap: the maps already slow the corner where it happened (track-limit and hit responses), so the push is held; only a second unclean lap in a row takes it down
                            meta["bad"] = meta.get("bad", 0) + 1
                            meta["hi"] = min(meta.get("hi", 9.0), used_)      # the lowest push that went unclean in this session: later rises bisect towards it instead of galloping past it
                            if used_ <= meta["best_push"] + 1e-6:      # unclean at or below the best clean push: back off by the step
                                meta["push"] = max(args.meta_min, used_ - meta["step"])
                                meta["step"] = max(0.004, meta["step"] * 0.7)
                            else:
                                meta["push"] = 0.5 * (meta["best_push"] + used_)      # unclean above the best clean push: bisection, the next lap tries half way between the two
                        if args.meta_hold_slide and clean_ and slid_ > 0 and meta["push"] > used_:
                            print("SESSION hold: %d slid bin(s) in a clean lap, push held at %.3f (would be %.3f)" % (slid_, used_, meta["push"]), flush=True)
                            meta["push"] = used_
                        gmv_ = list(gm.values())
                        diag_ = {"gm_mean": round(sum(gmv_) / len(gmv_), 3) if gmv_ else 1.0, "gm_min": round(min(gmv_), 2) if gmv_ else 1.0, "learned": len(learned), "learned_min": round(min([f_ for _, _, f_ in learned], default=1.0), 2),
                                 "brake_mean": round(sum(padec.values()) / len(padec), 2) if padec else None, "tyre_wear": [round(x_, 5) for x_ in (_gw.read() or [])] or None, "fuel": (lambda f_: round(f_, 2) if f_ is not None else None)(_gw.fuel()), "tyre_temp": round(sum(sum(w_["temps"]) / 3 for w_ in tel["wheels"]) / 4, 1)}
                        print("SESSION diag: " + " ".join("%s=%s" % kv_ for kv_ in diag_.items()), flush=True)
                        meta["still"] = 0 if (clean_ and meta["best"] is not None and lt_ <= meta["best"] + 1e-9) else meta.get("still", 0) + 1
                        if meta["still"] >= 3 and meta["step"] < args.meta_step:      # no gain for three laps: the step has shrunk too far to explore, widen it again
                            meta["step"] = min(args.meta_step, meta["step"] * 2.0)
                            meta["still"] = 0
                        meta["laps"].append({"lap": tel["lap"] - 1, "time": round(lt_, 2), "game_time": gt_, "clean": clean_, **diag_, "impacts": d_imp, "floor_hits": d_imp - d_bad, "track_limits": d_lim, "kerbs": d_kerb, "push": round(used_, 3), "next_push": round(meta["push"], 3)})
                        runrec.fuel(diag_["fuel"])
                        runrec.lap(meta["laps"][-1])
                        print("SESSION lap %d: %.2f s, %s (impacts %d, track limits %d, kerb strikes %d, underbody on kerb %d) push %.3f -> %.3f, best %s" % (tel["lap"] - 1, lt_, "clean" if clean_ else "NOT clean", d_bad, d_lim, d_kerb, d_imp - d_bad, used_, meta["push"], ("%.2f" % meta["best"]) if meta["best"] else "none"), flush=True)
                    meta["map0"] = (dict(gm), dict(padec))
                    meta["t"], meta["imp"], meta["bad_imp"], meta["lim"], meta["kerb"] = now, n_imp, len(failing(impacts)), n_lim, len(kerbs)
                    meta["ls"] = tel.get("lap_start")
                    if clean_ and bmar:
                        for b_ in list(bmar):
                            bmar[b_] -= args.bm_heal
                            if bmar[b_] <= 0.0:
                                del bmar[b_]
                    if clean_ and args.brake_adapt and padec:      # braking numbers lowered by a hit under braking heal with clean laps too (the probe raises them only where the pedal stayed under 90%)
                        for bb_ in list(padec):
                            padec[bb_] = min(22.0, padec[bb_] * (1.0 + args.brake_heal))
                    if learned:      # zones learned from hits heal with the laps: a clean lap gives 5% back, a hit again takes it away
                        learned[:] = [(lo_, hi_, min(1.0, f_ + args.learn_heal)) for lo_, hi_, f_ in learned if f_ + args.learn_heal < 1.0]
            if finish_at is None and last_lap == start_lap and accum >= 1.1 * args.laps_crossed * track.lap_length:
                by_distance = True
                result["lap_changes"].append({"t": round(now - t0, 1), "lap": start_lap + 1, "by_distance": True})     # a time for the tuner, from the distance rule
                print("t=%5.1f the lap counter has not moved after %.0f m along the racing line (%.1f laps): counting the lap as done" % (now - t0, accum, accum / track.lap_length), flush=True)
            if finish_at is None and (last_lap - start_lap >= args.laps_crossed or by_distance):
                finish_at = now
                print("t=%5.1f lap counter advanced %d times: finishing in %.0f s" % (now - t0, args.laps_crossed, args.finish_extra), flush=True)
            if finish_at is not None and now - finish_at > args.finish_extra:
                result["outcome"] = "completed"; break

            k = track.nearest(chain, x, z, near=k) if k is not None else track.nearest(chain, x, z)
            if chain is track.pit and k >= len(chain) - 2:
                chain, k = track.main, track.nearest(track.main, x, z)
                print("t=%5.1f on the racing line at lap distance %.0f" % (now - t0, track.main[k].dist), flush=True)
            w = chain[k]
            if chain is track.main:
                if prev_dist is not None:
                    dd = (w.dist - prev_dist) % track.lap_length
                    if dd < 60.0:
                        accum += dd
                prev_dist = w.dist
            lat = track.lateral(w, x, z)
            samples += 1
            shared["lat_load"] = abs(tel["accel"][0])
            a_long = abs(tel["accel"][2])
            if shared.get("brake", 0.0) > 0.1:
                shared["brake_t"] = now
            if now - shared.get("brake_t", -9.0) < 0.5 and chain is track.main and args.brake_allow > 0:     # braking now or within the last half second (the pedal eases off before the load does)
                a_long = max(0.0, a_long - max(args.brake_allow, 1.1 * padec.get(int(min(speed, 79.0) // 10), 0.0) if (args.brake_adapt and padec) else args.brake_allow))      # live: the braking the car has shown it can do is not a collision either     # our own braking (a GT car stops at 11 to 15 m/s^2 with 1.0 g of grip and downforce) is not a collision: only what is beyond it counts
            a_h = math.hypot(tel["accel"][0], a_long)
            peak_all = max(peak_all, a_h)
            hist = shared.setdefault("a_hist", [])
            base = sorted(hist[-6:])[len(hist[-6:]) // 2] if hist else a_h
            if now - shared.get("hist_t", -9.0) >= 0.02:      # the window of the spike test is in time (about 0.28 s at the old loop), not in samples: a faster loop keeps the same window
                shared["hist_t"] = now
                hist.append(a_h)
                del hist[:-12]
            spiky = args.impact_spike <= 0 or a_h - base >= args.impact_spike or a_h > 2 * args.impact_accel      # a sustained load (cornering at 1.3 g, braking) is not a collision: only a jump over the last half second counts
            if chain is track.pit:
                peak_pit = max(peak_pit, a_h)
            if pending is not None and now > pending[2]:
                entry, peak, _t, kerb = pending
                pending = None
                if a_h < 0.3 * peak and not kerb and entry in impacts:     # gone by the next sample, nothing but road under the wheels: Donington's start/finish joins (44 to 92 m/s^2 at 52 m/s, steering 0) and Spa's (35 to 46 braking), one 20 ms spike each; the Monza Junior bollard hit lasts two samples
                    impacts.remove(entry)
                    bumps += 1
                    print("t=%5.1f BUMP (single-sample seam, %.1f m/s^2 at (%.1f, %.1f)): not counted as an impact" % (entry["t"], peak, entry["x"], entry["z"]), flush=True)
            if chain is track.main and a_h >= args.contact_min and now - last_contact > 0.3 and (a_h - base >= 3.0 or abs(tel["accel"][1]) >= 0.5 * args.contact_min):
                last_contact = now      # measure every jolt (also the small ones under the hit limits) with what is under the wheels, to set the limits from data (gtr2-contact-stats.py)
                kind_c = "impact" if (a_h > args.impact_accel and (a_h > args.kerb_max_accel or not (abs(tel["accel"][1]) >= args.kerb_vert_share * a_h or any(any(k in sf for k in KERB_STR) for sf in tel["surfaces"])))) else ("kerb" if a_h > args.impact_accel else "jolt")
                contacts.append({"t": round(now - t0, 2), "x": round(x, 1), "z": round(z, 1), "dist": int(w.dist), "a": round(a_h, 1), "vert": round(abs(tel["accel"][1]), 1), "lat": round(abs(tel["accel"][0]), 1), "long": round(abs(tel["accel"][2]), 1), "speed": round(speed, 1), "kind": kind_c, "surfaces": sorted(set(tel["surfaces"]))})
            geo_none, geo_gap, geo_name = False, None, None
            thr_g = args.impact_track if (args.impact_track > 0 and chain is track.main) else args.impact_accel
            if walls is not None and a_h > thr_g and now - last_impact > 0.3 and spiky:
                geo_gap, geo_name = walls.clearance(x, tel["pos"][1], z, tel["yaw"])
                geo_none = geo_gap is None or geo_gap > args.hit_gap      # no structure at the car: a seam, a kerb, a bump, not a wall
                geo_hits.append({"t": round(now - t0, 2), "x": round(x, 1), "z": round(z, 1), "a": round(a_h, 1), "gap": None if geo_gap is None else round(geo_gap, 2), "obj": geo_name, "pit": chain is track.pit})
            if a_h > args.impact_accel and now - last_impact > 0.3 and (((box_target is not None or merging or chain is track.pit) and abs(tel["accel"][1]) >= 0.3 * a_h) or (geo_none and chain is not track.main)):
                last_impact = now      # in the garage exit and on the pit lane (hit-locate showed the 14 to 15 m/s^2 jolts at the pit exits of Zhuhai 4 and Monza 4 sit on road-mesh seams, TRACK04 to TRACK05, 4 to 10 m from any wall): a jolt with a big vertical part is the lip at the garage mouth, not a wall (Zhuhai 4: 15 to 54 m/s^2 with vert 8 to 17; Anderstorp's pillar: 70 with vert 0.5). Everywhere else every jolt counts as an impact
                bumps += 1
                print("t=%5.1f BUMP %.1f m/s^2 at (%.1f, %.1f) speed %.1f accel (lat %.1f, vert %.1f, long %.1f)" % (now - t0, a_h, x, z, speed, tel["accel"][0], tel["accel"][1], tel["accel"][2]), flush=True)
            elif a_h > (args.impact_track if args.impact_track > 0 else args.impact_accel) and now - last_impact > 0.3 and spiky and chain is track.main and a_h <= args.kerb_max_accel and (abs(tel["accel"][1]) >= args.kerb_vert_share * a_h or any(any(k in sf for k in ("BRICK", "RMBL", "RMBB", "CURB", "KERB")) for sf in tel["surfaces"])):
                last_impact = now      # a kerb strike (real racing has them): a vertical-dominated jolt, or kerb/rumble surfaces under a wheel, on the racing line and below --kerb-max-accel; counted apart from impacts, the lap check allows a few
                kerbs.append({"t": round(now - t0, 2), "x": round(x, 1), "z": round(z, 1), "a": round(a_h, 1), "vert": round(abs(tel["accel"][1]), 1), "speed": round(speed, 1)})
                if a_h >= args.learn_kerb_min:      # kerb strikes are part of racing: only a hard one teaches the planner anything
                    learn_hit(a_h, w.dist)
                    hit_braking(speed)
                print("t=%5.1f KERB %.1f m/s^2 at (%.1f, %.1f) speed %.1f accel (lat %.1f, vert %.1f, long %.1f)" % (now - t0, a_h, x, z, speed, tel["accel"][0], tel["accel"][1], tel["accel"][2]), flush=True)
            elif geo_none and a_h > thr_g and now - last_impact > 0.3 and spiky:
                last_impact = now
                bumps += 1
                print("t=%5.1f BUMP %.1f m/s^2 at (%.1f, %.1f): no structure within %.2f m (nearest %s)" % (now - t0, a_h, x, z, args.hit_gap, "none within 6 m" if geo_gap is None else "%s at %.2f m" % (geo_name, geo_gap)), flush=True)
            elif a_h > (args.impact_track if (args.impact_track > 0 and chain is track.main) else args.impact_accel) and now - last_impact > 0.3 and spiky:
                last_impact = now
                impacts.append({"t": round(now - t0, 2), "x": round(x, 1), "z": round(z, 1), "a": round(a_h, 1), "pit": chain is track.pit, "gap": None if geo_gap is None else round(geo_gap, 2), "obj": geo_name, "kind": hit_kind(geo_name, tel["accel"][1], tel["accel"][0], tel["accel"][2]), "lap": tel["lap"]})
                live_event("IMPACT", now - t0, x, z, speed, "a=%.0f obj=%s kind=%s pit=%s lap=%d" % (a_h, geo_name, impacts[-1]["kind"], chain is track.pit, tel["lap"]))
                if chain is track.main and args.wall_clear > 0.0:
                    wall_hits.append((w.dist, track.lateral(w, x, z)))
                    print("t=%5.1f learned a wall at %.0f m, %.1f m from the centre line: the aim stays %.1f m clear" % (now - t0, w.dist, wall_hits[-1][1], args.wall_clear), flush=True)
                if chain is track.main:
                    learn_hit(a_h, w.dist)
                    hit_braking(speed)
                if args.live and args.live_adapt:
                    live["a_lat"] *= 0.93
                    live["a_brk"] *= 0.93
                    live["pen"] += 1
                if chain is track.main:
                    pending = (impacts[-1], a_h, now, any(any(k in sf for k in ("BRICK", "RMBL", "RMBB", "CURB", "KERB")) or any(bad in sf for bad in OFF_ROAD) for sf in tel["surfaces"]))
                print("t=%5.1f IMPACT %.1f m/s^2 at (%.1f, %.1f) speed %.1f accel (lat %.1f, vert %.1f, long %.1f) yaw %.1f" % (now - t0, a_h, x, z, speed, tel["accel"][0], tel["accel"][1], tel["accel"][2], tel["yaw"]), flush=True)
            if lps: lps.mark("events")
            if any(any(bad in s for bad in OFF_ROAD) for s in tel["surfaces"]):
                off_samples += 1
                if chain is track.main:      # where on the lap (20 m buckets of lap distance) and on what surface
                    key = "%d %s" % (int(w.dist // 20) * 20, ",".join(sorted({s for s in tel["surfaces"] if any(b in s for b in OFF_ROAD)})))
                    off_buckets[key] = off_buckets.get(key, 0) + 1
                    off_lat.setdefault(key, []).append(lat)      # lateral offset from the line at those samples (sign: see trackmap.lateral)
            geo_out = False
            if chain is track.main:      # a track limit is judged by geometry only: all four tyres wholly beyond the same boundary line (gtr2_driving/limits.py)
                yr_ = math.radians(tel["yaw"])
                geo_flags, gap_min = limits.wheels_beyond(bounds_, k, x, z, -math.sin(yr_), -math.cos(yr_), wheels_geom)      # gap_min: least distance of a tyre footprint inside its line (negative: beyond)
                geo_out = limits.all_four_beyond(geo_flags)
                surf_out = all(not any(k_ in sf.upper() for k_ in ("ROAD", "DRAIN")) for sf in tel["surfaces"])
                geo["n"] += 1
                geo["both"] += 1 if (geo_out and surf_out) else 0
                geo["geo_only"] += 1 if (geo_out and not surf_out) else 0
                geo["surf_only"] += 1 if (surf_out and not geo_out) else 0
                any_off = any(not any(k_ in sf.upper() for k_ in ("ROAD", "DRAIN")) for sf in tel["surfaces"])
                geo.setdefault("m_off" if any_off else "m_on", []).append(round(gap_min, 2))      # nearest white line (tyre centre) while a tyre is off the road surface / while all are on it
                if surf_out:
                    geo["margins"].append(round(gap_min, 2))      # where the white line is, in tyre metres, when the surface rule says off
                if geo_out:
                    if geo["open"] is None or now - geo["last"] > 0.5:
                        geo["open"] = {"t": round(now - t0, 2), "x": round(x, 1), "z": round(z, 1), "dist": int(w.dist), "seconds": 0.0, "surface": ",".join(sorted(set(tel["surfaces"])))}
                        geo["events"].append(geo["open"])
                    geo["open"]["seconds"] = round(geo["open"]["seconds"] + (now - geo["last"] if geo["last"] > 0 and now - geo["last"] < 0.2 else 0.02), 3)
                    geo["last"] = now
            if chain is track.main:
                if geo_out:      # a track-limit event: all four tyres wholly beyond the boundary line
                    if limit_open is None or now - limit_last > 0.5:
                        limit_open = {"t": round(now - t0, 2), "x": round(x, 1), "z": round(z, 1), "dist": int(w.dist), "seconds": 0.0, "surface": ",".join(sorted(set(tel["surfaces"])))}
                        limit_events.append(limit_open)
                        live_event("OFFTRACK", now - t0, x, z, speed, "lap=%d" % tel["lap"])
                        if now - bz["t"] < 4.0 and bz["v0"] >= args.bm_min_speed and tt["phase"] == 0 and last_lap != start_lap:      # off the road soon after hard braking: the braking for this corner was too late (Monza 4, first chicane: ran through into the gravel)
                            lo_b, hi_b = int(min(speed, 79.0) // 10), int(min(bz["v0"], 79.0) // 10)
                            if args.brake_adapt and padec and args.limit_brake_pen > 0:
                                for b_ in range(lo_b, hi_b + 1):
                                    if b_ in padec:
                                        padec[b_] = max(8.0, padec[b_] * (1.0 - args.limit_brake_pen))
                                print("t=%5.1f off the road after braking from %.0f m/s: braking numbers of the bands %d to %d lowered" % (now - t0, bz["v0"], lo_b * 10, hi_b * 10), flush=True)
                            if args.brake_margin:
                                for b_ in range(int(w.dist // 40) - 1, int(w.dist // 40) + 3):
                                    bmar[b_] = min(args.bm_max, bmar.get(b_, 0.0) + args.bm_add)
                                print("t=%5.1f off the road after braking from %.0f m/s at lap distance %d: braking for it moves %.0f m earlier" % (now - t0, bz["v0"], w.dist, bmar[int(w.dist // 40)]), flush=True)
                        if args.grip_map:      # live response: the corners before this point were taken too fast to stay inside the white lines; take their grip factor down now and for the next pass
                            for bb in range(int(w.dist // 20) - 6, int(w.dist // 20) + 1):
                                gm[bb] = max(args.gm_min, gm.get(bb, 1.0) * (1.0 - args.gm_limit))
                                if args.limit_local and args.session_laps > 0 and meta["push"] > meta["best_push"] + 1e-6:      # per-corner push: this corner failed at a push above the best clean one, so its bins go no higher than the best clean push while the global push keeps climbing elsewhere
                                    gm[bb] = min(gm[bb], max(args.gm_min, meta["best_push"] / meta["push"]))
                            gms["down"] += 1
                    limit_open["seconds"] = round(now - t0 - limit_open["t"], 2)
                    limit_open["depth"] = round(max(limit_open.get("depth", 0.0), -gap_min), 2)      # how far beyond the line, in metres: the farthest tyre footprint (gap_min is negative beyond the line); a longer excursion is worse than a short one
                    limit_last = now
            if lps: lps.mark("limits")
            if chain is track.main:
                max_lat = max(max_lat, abs(lat))

            look = args.lookahead[0] + args.lookahead[1] * speed
            if args.look_radius > 0.0 and chain is track.main:
                c_look = track.curvature_ahead(chain, k, look)[0]
                if c_look > 1e-4:
                    look = max(min(look, args.look_min), min(look, args.look_radius / c_look))
            if chain is track.pit:
                # a short aim distance in the pit lane: the narrow winding service roads at Estoril and Anderstorp (4 to 6 m wide, 90 degree
                # bends) were cut by 1.5 m or more with the circuit's 5 m + 1.2 per m/s, which put the car into the wall
                look = max(args.pit_lookahead[0] + args.pit_lookahead[1] * speed, 1.5 * abs(lat))
            target = track.ahead(chain, k, look) if args.aim_step else track.ahead_point(chain, k, look, x, z)
            if args.aim_comp != 0.0 and chain is track.main and speed < args.aim_comp_vmax:
                # aiming at a point on a bend cuts the corner by about look x turn / 8: move the aim point outward by that much (aim_comp 1 = all of it)
                a0 = chain[k]
                turn = math.atan2(a0.hx * target.hz - a0.hz * target.hx, a0.hx * target.hx + a0.hz * target.hz)      # positive: turning to the road's right
                sag = args.aim_comp * look * turn / 8.0
                sag = max(-args.aim_comp_max, min(args.aim_comp_max, sag))
                target = SimpleNamespace(x=target.x + target.hz * sag, z=target.z - target.hx * sag, hx=target.hx, hz=target.hz,
                                         left=target.left, right=target.right, dist=target.dist)
            edge_over = 0.0
            if args.edge_guard > 0.0 and chain is track.main:
                # live track-limit guard: the distance from the car's side to each white line (road width either side of the file's line,
                # corrected for the racing line's own sideways shift); inside the guard distance, steer back towards the line and ease off
                half = args.car_half_width
                left_room = (w.left - w.off) - lat - half          # positive lat and w.off point to the car's physical left
                right_room = (w.right + w.off) + lat - half
                room = min(right_room, left_room)
                if room < args.edge_room:
                    edge_over = args.edge_room - room
            margin = args.pit_margin if chain is track.pit else 0.0

            def wall_clamp(shift, d_):
                if args.wall_clear > 0.0 and chain is track.main:
                    for dw_, lw_ in wall_hits:
                        if abs(d_ - dw_) < 60.0:
                            shift = max(shift, lw_ + args.wall_clear) if lw_ < 0.0 else min(shift, lw_ - args.wall_clear)
                return shift

            def aim_offset(p):
                shift = args.pit_aim if chain is track.pit else (bias_at(p) if zones else 0.0)
                if p.left < margin:
                    shift = min(shift, -(margin - p.left))
                elif p.right < margin:
                    shift = max(shift, margin - p.right)
                lo, hi = -(p.right - 0.8), p.left - 0.8
                if hi < lo:
                    return 0.5 * (p.left - p.right)
                return max(lo, min(hi, wall_clamp(shift, p.dist)))
            lat_t, lat_here = aim_offset(target), aim_offset(w)
            if args.apex_shift != 0.0 and chain is track.main and args.apex_from <= target.dist <= args.apex_to + args.apex_taper:      # --apex-shift: a wider arc through the apex (metres; positive = physical left, the outside of the right-hand apex at about 1175 m); --apex-taper eases it back to zero after --apex-to
                f_ = 1.0 if target.dist <= args.apex_to else max(0.0, (args.apex_to + args.apex_taper - target.dist) / max(args.apex_taper, 1e-6))
                lat_t = max(-(target.right - 1.0), min(target.left - 1.0, lat_t + args.apex_shift * f_))
            if args.ilc > 0.0 and chain is track.main and not merging and box_target is None:
                lat_t = max(-(target.right - 1.0), min(target.left - 1.0, wall_clamp(lat_t + ilc["corr"].get(int(target.dist // 10), 0.0), target.dist)))
            if args.warmup > 0.0 and chain is track.main and tel["lap"] == 0 and speed > 25.0 and sig.get("tv", 0.0) > args.warmup_vmin and not merging and box_target is None:
                lat_t = max(-(target.right - 1.5), min(target.left - 1.5, lat_t + args.warmup * math.sin(2.0 * math.pi * target.dist / args.warmup_period)))      # tyre warm-up: weave on the out lap straights
            sig["aim"] = lat_t      # --sig-log: the aim point's sideways shift from the line (learned corrections, wall clearance, compensation)
            want = track.yaw_of(target.x - target.hz * lat_t - x, target.z + target.hx * lat_t - z)
            lat = lat - lat_here
            if args.ilc > 0.0 and chain is track.main and not merging and box_target is None and last_lap > start_lap:
                ilc["acc"].setdefault(int(w.dist // 10), []).append(lat)
            pull = 0.0 if chain is track.pit else max(-20.0, min(20.0, args.center_gain * lat))
            off4 = chain is track.main and all(not any(k_ in sf.upper() for k_ in ("ROAD", "DRAIN")) for sf in tel["surfaces"])      # all four tyres off the road surface
            on_road = any(any(k_ in sf.upper() for k_ in ("ROAD", "DRAIN")) for sf in tel["surfaces"])
            if args.trap_test > 0 and chain is track.main and tt["phase"] < 3 and not merging and box_target is None:
                if tt["phase"] == 0 and now - t0 > 20.0 and abs(w.dist - args.trap_test) < 12.0 and last_lap == start_lap:
                    tt["phase"], tt["dist0"] = 1, w.dist
                    print("t=%5.1f trap test: running off to the left at lap distance %d, speed %.1f" % (now - t0, w.dist, speed), flush=True)
                if tt["phase"] == 1:
                    pull = -args.trap_pull
                    if off4 and speed < 2.0:
                        tt["stuck_since"] = tt["stuck_since"] or now
                        if now - tt["stuck_since"] > 1.0:
                            tt["phase"], tt["t_stuck"] = 2, now
                            print("t=%5.1f trap test: stopped in the trap at (%.0f, %.0f), %.1f m from the line: escaping (trap-escape %s)" % (now - t0, x, z, abs(lat), "on" if args.trap_escape else "off"), flush=True)
                    else:
                        tt["stuck_since"] = None
                elif tt["phase"] == 2:
                    if on_road:
                        tt["phase"], tt["escape_s"] = 3, round(now - tt["t_stuck"], 2)
                        print("t=%5.1f trap test: back on the road after %.1f s" % (now - t0, tt["escape_s"]), flush=True)
                    elif now - tt["t_stuck"] > 90.0:
                        tt["phase"] = 3
                        print("t=%5.1f trap test: not out after 90 s" % (now - t0), flush=True)
                if tt["phase"] == 3:
                    result["outcome"] = "trap_test"; break
            if lps: lps.mark("target")
            if box_target is not None:
                if box_target == "heading":
                    done = chain is not track.pit or abs(track.lateral(w, x, z)) <= box_stop_lat or math.hypot(x - box_start[0], z - box_start[1]) > args.box_max
                else:
                    done = chain is not track.pit or math.hypot(box_target.x - x, box_target.z - z) < args.box_exit_dist
                if done:
                    print("t=%5.1f left the box path (%.1f m from the pit line)" % (now - t0, abs(track.lateral(w, x, z))), flush=True)
                    box_target, merging = None, chain is track.pit
                elif box_target == "heading":
                    want, pull = box_heading + box_bias, 0.0
                else:
                    want, pull = track.yaw_of(box_target.x - x, box_target.z - z), 0.0
            herr = wrap(want - yaw + pull)
            if edge_over > 0.0:
                herr += args.edge_guard * edge_over * (1.0 if lat > 0.0 else -1.0)      # the heading error already has the sign of the offset (measured): add to it
            if merging and (chain is not track.pit or (abs(herr) < 15.0 and abs(lat) < 2.5)):
                print("t=%5.1f merged onto the pit lane line" % (now - t0), flush=True)
                merging = False
                merged_at = now
            if args.stop_at_merge and merged_at is not None and now - merged_at >= args.stop_at_merge:
                result["outcome"] = "merged"; break
            shared["dyn_free"] = chain is track.main and not merging and box_target is None
            shared["scale"] = args.merge_steer if (merging or box_target is not None or chain is track.pit) else args.analog_steer   # slow in the pit lane: full lock (Anderstorp's 90 degree bend, 5 to 6 m wide)
            if args.steer_scale_low > 0.0 and chain is track.main and not merging and box_target is None:
                # more of the lock in slow corners: at 0.6 of the lock the tightest turn the car can make is a radius of about 18 m, the hairpins ask for less; the scale falls back to --analog-steer between --steer-low-v1 and --steer-low-v2
                fl_ = max(0.0, min(1.0, (speed - args.steer_low_v1) / max(args.steer_low_v2 - args.steer_low_v1, 1.0)))
                shared["scale"] = args.steer_scale_low + (args.analog_steer - args.steer_scale_low) * fl_
            if args.follower == "yawrate" and chain is track.main and not merging and box_target is None:
                # curvature-command follower (follower.yawrate): no steering-gain learning, no designed limits; see the option's help
                sig["br"] = "yawrate"  # --sig-log
                shared["steer"] = follower.yawrate(track, chain, k, x, z, yaw, speed, lat, kh=args.yr_kh, kl=args.yr_kl, wheelbase=args.wheelbase, gain=follower.steer_gain(max(speed, 1.0)))
            elif args.follower in ("stanley", "designed") and chain is track.main and not merging and box_target is None:
                # Stanley follower with curvature feed-forward (gtr2_driving/follower.py, tuned offline in gtr2-follower-sim.py): the steering gain is the
                # measured per speed table; --st-learn adapts it per speed bin from the car's own yaw response (it collapsed once while the car was oscillating)
                sp = max(speed, 1.0)
                gl = follower.steer_gain(sp)
                if args.st_learn:
                    b = int(min(sp, 79.0) // 10)
                    gl = stn["g"].get(b, gl)
                    cmd = shared["steer"]
                    stn["hist"].append(cmd)
                    del stn["hist"][:-8]
                    if abs(cmd) > 0.08 and speed > 8.0 and abs(tel["accel"][0]) < 9.0 and len(stn["hist"]) >= 8 and max(stn["hist"]) - min(stn["hist"]) < 0.05 and shared["brake"] < 0.1 and abs(lat) < 1.5:
                        meas = math.atan2(args.wheelbase * math.radians(yawrate), sp) / cmd
                        if 0.5 * gl < meas < 1.5 * gl:
                            stn["g"][b] = gl + 0.02 * (meas - gl)
                            gl = stn["g"][b]
                if args.follower == "designed":
                    sig["br"] = "designed"  # --sig-log
                    shared["steer"] = follower.designed(track, chain, k, x, z, yaw, speed, yawrate, lat, wn=args.st_wn, zeta=args.st_zeta, ff=args.st_ff, preview=args.st_preview, wheelbase=args.wheelbase, gain=gl, head_ahead=args.st_head_ahead, lat_scale=args.st_lat_scale, damp=args.st_yaw_damp, preview_slow=(args.outlap_st_preview_slow if args.outlap_st_preview_slow >= 0.0 and last_lap == start_lap else args.st_preview_slow), slow_v0=args.st_slow_v0, slow_v1=args.st_slow_v1)
                    shared["steer"] = designed_limits_(shared["steer"], speed, yawrate, shared.get("fgrip"))      # the designed follower's post-call limits (one place, see designed_limits_)
                else:
                    shared["steer"] = follower.stanley(track, chain, k, x, z, yaw, speed, yawrate, lat, k_cross=args.st_k, ks=args.st_ks, ff=args.st_ff, preview=args.st_preview, damp=args.st_damp, wheelbase=args.wheelbase, gain=gl)
            else:
                sl_ = 1.0
                if args.steer_live and chain is track.main and not merging and box_target is None:
                    # live loop gain: the car's measured yaw response per steering command at this speed (steer-id) against a reference response, so the
                    # heading loop has about the same time constant at every speed
                    b_ = int(min(speed, 79.0) // 10)
                    ks_ = sid["k"].get(b_, [])
                    if len(ks_) >= 20:
                        y_ = sorted(ks_[-200:])[len(ks_[-200:]) // 2] * (b_ * 10 + 5.0)
                        sl_ = max(args.steer_live_min, min(args.steer_live_max, args.steer_live_ref / max(y_, 0.1)))
                sig["br"] = "pursuit-main" if chain is track.main else "pursuit-pit"  # --sig-log: which branch set the steering, and whether the chain reads main or pit
                shared["steer"] = follower.pursuit_steer(herr, yawrate, args.steer_gain, args.damping, sl_)      # the steering law (follower.py); the target is chosen here
                if args.steer_clamp and chain is track.main and speed >= args.steer_clamp[0]:      # --steer-clamp V LIMIT: test only
                    shared["steer"] = max(-args.steer_clamp[1], min(args.steer_clamp[1], shared["steer"]))
            if args.steer_id and chain is track.main:
                # online identification of the steering: yaw rate per unit of command per metre/second (k = yaw rate / (steer x speed)), from steady stretches only
                cmd_ = shared["steer"]
                sid["hist"].append(cmd_)
                del sid["hist"][:-12]
                if abs(cmd_) > 0.06 and speed > 6.0 and len(sid["hist"]) >= 12 and max(sid["hist"]) - min(sid["hist"]) < 0.04 and shared["brake"] < 0.1 and abs(tel["accel"][0]) < 9.0:
                    sid["k"].setdefault(int(min(speed, 79.0) // 10), []).append(math.radians(yawrate) / (cmd_ * speed))
            if args.trap_escape and off4 and speed < 6.0 and tt["phase"] != 1 and args.trap_steer < 1.0:
                shared["steer"] = max(-args.trap_steer, min(args.trap_steer, shared["steer"]))      # full lock at a crawl in gravel only scrubs the front tyres sideways; a driver straightens the wheels and drives out
            if lps: lps.mark("follower")
            if chain is track.main and speed > 10.0:
                stn["lat2"] += lat * lat
                stn["lat_n"] += 1
                stn["lats"].append(abs(lat))
            if chain is track.main:
                steer_travel += abs(shared["steer"] - last_steer)
            last_steer = shared["steer"]

            def bpz_share(chain_, k_, v_, d_):
                # --brake-plan-zones: the braking share inside the zones is --brake-plan-zone-share; elsewhere --brake-plan-share
                if not args.brake_plan_zones:
                    return args.brake_plan_share
                zz_ = list(zip(args.brake_plan_zones[0::2], args.brake_plan_zones[1::2]))
                L_ = chain_[-1].dist + (chain_[1].dist - chain_[0].dist)
                horizon_ = 25.0 + v_ * v_ / (2.0 * max(d_, 1.0))
                dl_ = (chain_[k_].dist + horizon_) % L_
                return args.brake_plan_zone_share if any(a_ <= dl_ <= b_ for a_, b_ in zz_) else args.brake_plan_share
            decel_plan = args.decel
            if args.brake_adapt and padec:
                db = lambda sp_: int(min(sp_, 79.0) // 10)
                decel_plan = min(padec.get(db(speed), args.decel), padec.get(db(speed / 2.0), args.decel))
                decel_plan *= bpz_share(chain, k, speed, decel_plan)      # plan with part of what the map says the car can do: the pedal only acts on a speed error, so a plan at the limit is reached late
                if args.brake_share_ratio is not None and chain is track.main:
                    prof_r = getattr(track, "last_profile", None)
                    if prof_r:
                        r0_, r1_, smin_ = args.outlap_brake_share_ratio if (args.outlap_brake_share_ratio is not None and last_lap == start_lap) else args.brake_share_ratio
                        ratio_ = speed / max(min(v_ for _, v_ in prof_r), 5.0)
                        if ratio_ > r0_:
                            decel_plan *= 1.0 - (1.0 - smin_) * min(1.0, (ratio_ - r0_) / max(r1_ - r0_, 1e-6))
            window = 25.0 + speed * speed / (2.0 * decel_plan)
            if args.live and chain is track.main:
                a_brk_p = decel_plan if args.brake_adapt else live["a_brk"]      # the braking map's number when it is on
                window = 25.0 + speed * speed / (2.0 * a_brk_p * (1.0 + args.live_brake_k * speed * speed)) + (max(bmar.values()) if bmar else 0.0)
                corner_v, ld_ = track.speed_limit_live(chain, k, window, live["a_lat"], live["kk"], a_brk_p, span=args.curv_span, ellipse=args.ellipse, rawcap=args.raw_cap, kb=args.live_brake_k, scale=zone_factor if (args.slow_zone or learned or args.grip_map) else None, bmargin=(lambda w_: bmar.get(int(w_.dist // 40), 0.0)) if bmar else None, ehold=args.ellipse_hold, accel=args.accel_ellipse, v_now=speed, accel_near=args.accel_near)
                sig["cv0"] = corner_v      # the planner output before the out-lap, push and lap 1 factors (sig-log cv0)
                sig["ld"] = ld_      # distance to the point that sets the speed now (sig-log ld)
                sig["lvc"], _ = track.speed_limit_live(chain, k, 4.0, live["a_lat"], live["kk"], a_brk_p, span=args.curv_span, ellipse=False, rawcap=args.raw_cap, kb=args.live_brake_k, scale=zone_factor if (args.slow_zone or learned or args.grip_map) else None)      # the corner speed at the car's own waypoint before the push and the look-ahead (sig-log lvc)
                sig["gs"] = zone_factor(chain[k]) if (args.slow_zone or learned or args.grip_map) else 1.0      # the learned grip scale at this waypoint (sig-log gscale)
            else:
                corner_v, _ = track.speed_limit(joined if (chain is track.pit and joined) else chain, k, window, args.pit_lat_accel if chain is track.pit else (lat_at if zones else ((lambda w: args.lat_accel * zone_factor(w)) if (args.slow_zone or learned or args.grip_map) else args.lat_accel)), decel_plan, tight_radius=args.tight_radius, tight_speed=args.tight_speed)
            if args.grip_map and chain is track.main and last_lap == start_lap:
                if args.outlap_slip_scale > 0.0 and tel.get("wheels") and min(w_["grip"] for w_ in tel["wheels"][:2]) < 0.5 and now - outpen["t"] > 2.0 and outpen["f"] > 0.8:      # the front tyres only, and not below 0.8 of the plan: a rear dip on a kerb must not make the out lap crawl
                    outpen["f"] = max(0.8, outpen["f"] * args.outlap_slip_scale)
                    outpen["t"] = now
                    print("t=%5.1f out lap slip: front grip below 0.5 at x %.0f z %.0f, the out lap plan is now x %.2f" % (now - t0, tel["pos"][0], tel["pos"][2], args.outlap_scale * outpen["f"]), flush=True)
                corner_v *= args.outlap_scale * outpen["f"]
            elif args.session_laps > 0 and chain is track.main:
                if args.lap1_slip_scale > 0.0 and start_lap + 1 <= last_lap <= start_lap + args.lap1_slip_laps:
                    if args.lap1_slip_decay > 0.0 and lap1pen["f"] < 1.0:      # the penalty is local in time: it fades back to 1 with this time constant
                        lap1pen["f"] = 1.0 - (1.0 - lap1pen["f"]) * math.exp(-max(0.0, now - lap1pen.get("u", now)) / args.lap1_slip_decay)
                    lap1pen["u"] = now
                    if tel.get("wheels") and min(w_["grip"] for w_ in tel["wheels"][:2]) < 0.5 and now - lap1pen["t"] > 2.0 and lap1pen["f"] > 0.85:
                        lap1pen["f"] = max(0.85, lap1pen["f"] * args.lap1_slip_scale)
                        lap1pen["t"] = now
                        print("t=%5.1f lap 1 slip: front grip below 0.5 at x %.0f z %.0f, the lap 1 plan is now x %.2f" % (now - t0, tel["pos"][0], tel["pos"][2], lap1pen["f"]), flush=True)
                    corner_v *= lap1pen["f"]
                push_ = meta["push"]
                if args.push_gm and sig.get("gs", 1.0) < args.push_gm[1]:      # --push-gm: the push fades out where the learned grip scale of this bin is low (it fell after slides there)
                    push_ = 1.0 + (push_ - 1.0) * max(0.0, (sig.get("gs", 1.0) - args.push_gm[0]) / max(args.push_gm[1] - args.push_gm[0], 1e-6))
                corner_v *= push_
            in_lane = chain is track.pit and (lane_end_k is None or k <= lane_end_k)
            if chain is track.pit and not in_lane and not lane_end_said:
                lane_end_said = True
                print("t=%5.1f past the pit lane exit (waypoint %d of %d): pit speed cap off" % (now - t0, k, len(chain)), flush=True)
            vmax = args.pit_speed if in_lane else args.speed
            if chain is track.pit and abs(lat) > 3.0:
                vmax = min(vmax, 5.0)
            if args.accel_final and chain is track.main and getattr(track, "last_acap", None) is not None:
                corner_v = min(corner_v, track.last_acap)      # --accel-final: the drive cap applies to the final plan, after the push and lap factors
            sig["cv1"] = corner_v      # after the factors (sig-log cv1)
            target_v = max(3.0, min(vmax, corner_v))
            sig["lat"] = lat; sig["line"] = lat_here; sig["tv"] = target_v    # --sig-log: the planned speed
            if edge_over > 0.0:
                target_v = max(4.0, target_v * max(0.6, 1.0 - args.edge_slow * edge_over))
            if box_target is not None:
                target_v = min(target_v, args.box_speed)
            elif merging:
                target_v = min(target_v, args.merge_speed)
            over = abs(herr) - args.guard_deg
            if over > 0:
                target_v = max(4.0, target_v * max(args.guard_floor, 1.0 - over / args.guard_span))
            if args.lat_guard and chain is track.main and not merging and box_target is None and speed > 12.0 and tt["phase"] == 0:
                over_l = abs(lat) - args.lat_free      # running wide of the line: a driver lifts and brakes at once
                if over_l > 0:
                    target_v = max(4.0, target_v * max(args.lat_floor, 1.0 - over_l / args.lat_span))
            if args.trap_test > 0 and chain is track.main and tt["phase"] in (0, 1) and (tt["phase"] == 1 or abs(w.dist - args.trap_test) < 250.0 and now - t0 > 20.0 and last_lap == start_lap):
                target_v = min(target_v, args.trap_speed)      # trap test: arrive and run off slowly
            if plan_tab_ is not None and chain is track.main and not (args.plan_file_flying and last_lap == start_lap):      # --plan-file: the saved plan replaces the live target at this lap distance
                target_v = plan_at_(chain[k].dist)
            if opt_ is not None and args.optimum_steer and args.optimum_slip > 0.0 and chain is track.main and tel["lap"] - start_lap >= 1 and speed > 20.0 and tel.get("wheels"):      # 4b: the tracker's live slip governor: the lowest axle grip below --optimum-slip caps the target below the speed now, the cap rising again at 3 m/s^2 as grip returns
                g_ = min(min(w_["grip"] for w_ in tel["wheels"][:2]), min(w_["grip"] for w_ in tel["wheels"][2:4]))
                if args.optimum_slip_load > 0.0:      # plan H D14 (H.66): only wheels carrying at least this share of the mean load count; an unloaded inner wheel set off 76 % of the governor time in H.63
                    ml_ = sum(w_["load"] for w_ in tel["wheels"][:4]) / 4.0
                    gl_ = [w_["grip"] for w_ in tel["wheels"][:4] if w_["load"] >= args.optimum_slip_load * ml_]
                    g_ = min(gl_) if gl_ else 1.0
                gthr_ = args.optimum_slip
                if args.optimum_slip_axle > 0.0 and "axle_grip" in opt_:      # plan L K14: the load-weighted axle grip instead of the lowest wheel
                    g_, gthr_ = opt_["axle_grip"](tel["wheels"]), args.optimum_slip_axle
                    if opt_.get("bump") is not None:      # K20
                        bh_ = opt_["bump"]
                        bh_.hold, bh_.slip_max = args.optimum_bump_hold, args.optimum_bump_slip
                        gh_ = bh_.step(tel["wheels"], dt, math.degrees(math.atan2(tel["vel"][0] + olo_.TailSwing.REAR * tel["rot"][1], max(speed, 8.0))))
                        if args.optimum_bump_hold > 0.0:
                            if gh_ > g_ + 0.05 and g_ < bh_.grip_at:
                                opt_["nheld"] = [tel["lap"], opt_.get("nheld", [0, 0])[1] + 1]
                            g_ = opt_["g_held"] = gh_
                        else:
                            opt_.pop("g_held", None)
                cap_ = opt_.get("cap", 999.0)
                if g_ < gthr_ and shared["brake"] < 0.05:      # grip read under braking is the brake, not a slide (4.1d: the governor braked itself into a loop)
                    cap_ = cap_ if cap_ <= speed else min(cap_, max(speed - 1.0, speed * (1.0 - 0.5 * (gthr_ - g_))))      # a lift, not a stop; set once per slide, not lowered every loop
                else:
                    cap_ = cap_ + args.optimum_slip_release * dt if cap_ < 100.0 else 999.0      # released by time at 10 m/s^2 (3 held back every corner exit: 4.1e/f 12 s slow) whatever steers (a cap tied to the speed latched: session 4.1b crawled at 11 m/s)
                opt_["cap"] = cap_
                target_v = min(target_v, cap_)
            elif opt_ is not None and speed <= 20.0 and opt_.get("cap", 999.0) < 100.0:      # the release above runs only over 20 m/s: a cap set just under it held the car there for good (Oschersleben, 2026-12-25)
                opt_["cap"] += args.optimum_slip_release * dt
            if args.overload_cap > 0.0 and chain is track.main and speed > 20.0 and tel.get("wheels") and min(w_["grip"] for w_ in tel["wheels"][:2]) < args.overload_grip and sig.get("lvc", 150.0) < 100.0: target_v = min(target_v, max(sig["lvc"], 8.0) * (1.0 + args.overload_cap)); sig["ovl"] = 1      # --overload-cap: fronts overloaded, so no more than the local corner limit asks (limiter bit 32, set where lim is reset)
            sig["tvg"] = target_v      # the target speed after every guard (the logged plan_speed is before them)
            shared["duty"] = max(0.0, min(1.0, args.throttle_base + args.throttle_gain * (target_v - speed))) if speed > 1.5 else 1.0
            sig["duty0"] = shared["duty"]      # the throttle command before the limiters (sig-log column duty0); lim is a bit mask of the limiters that acted: 1 throttle hold, 2 dyn throttle cut, 4 dyn brake cut, 8 trail circle, 16 corner lift
            sig["lim"] = 32 if sig.pop("ovl", 0) else 0
            if args.throttle_hold > 0.0 and abs(herr) > args.throttle_hold and abs(yawrate) > args.throttle_hold_yaw and chain is track.main and rec["phase"] is None:
                sig["lim"] |= 1
                shared["duty"] = 0.0      # throttle hold (--throttle-hold): no power on a car that is rotated and turning; see docs/designed-follower-640m-stall.md
            shared["brake"] = max(0.0, min(args.brake_max, args.brake_gain * (speed - target_v - args.brake_deadband)))
            sig["brake0"] = shared["brake"]
            if args.brake_kin > 0.0 and chain is track.main and box_target is None and not merging and args.live:
                # kinematic braking: the deceleration needed to reach the limiting corner's speed at its distance, v^2 - vc^2 over 2 d, as a share of the deceleration the car delivers (--brake-kin, about 14 m/s^2
                # measured at 10 to 60 m/s); the pedal starts where the planner's envelope starts and follows the need, instead of waiting for a speed error
                prof_ = getattr(track, "last_profile", None) if args.ellipse else None
                if prof_ and len(prof_) > 2:
                    # the profile is the latest-braking envelope (decel limited by the ellipse): where it falls ahead of the car, the car is to brake at that slope as soon as it is at the envelope;
                    # the pedal is the slope over the deceleration the car delivers at a full pedal (feedforward), the speed-error pedal below adds the correction
                    d0_, v0_ = prof_[0]
                    j_ = next((q for q in prof_ if q[0] - d0_ >= args.kin_dmin), prof_[-1])
                    slope = (v0_ * v0_ - j_[1] * j_[1]) / (2.0 * max(j_[0] - d0_, 1.0))
                    if slope > args.kin_min and speed > v0_ - args.kin_window:
                        shared["brake"] = max(shared["brake"], min(args.brake_max, slope / args.brake_kin))
                lim_ = None if prof_ else getattr(track, "last_limit", None)
                if lim_ is not None and speed > lim_[0] + 1.0:
                    a_req = (speed * speed - lim_[0] * lim_[0]) / (2.0 * max(lim_[1] - args.kin_lead, 4.0))
                    if a_req > args.kin_min:
                        shared["brake"] = max(shared["brake"], min(args.brake_max, a_req / args.brake_kin))
            if args.brake_ff > 0.0 and chain is track.main and box_target is None and not merging:
                # feedforward: the deceleration the speed curve asks for right now (falling target speed x speed), as a share of what the braking map says the car can do,
                # added to the speed-error brake so the brake starts with the curve instead of after the error has built up
                dt_f = now - bff["t"]
                if 0.0 < dt_f < 0.2:
                    a_raw = max(0.0, (bff["tv"] - target_v) / dt_f) * 1.0
                    bff["a"] += min(1.0, dt_f / 0.15) * (a_raw - bff["a"])
                else:
                    bff["a"] = 0.0
                bff["t"], bff["tv"] = now, target_v
                if speed > target_v - 1.5 and bff["a"] > 0.5:
                    ff_ = min(1.0, args.brake_ff * bff["a"] / max(decel_plan, 4.0))
                    shared["brake"] = min(args.brake_max, max(shared["brake"], ff_ + shared["brake"] * 0.5))
            if args.commit_margin > 0.0 and chain is track.main and box_target is None and not merging and args.live and args.ellipse and speed > 12.0:
                prof_c = getattr(track, "last_profile", None)
                if prof_c and len(prof_c) > 2:
                    v_low = min(q_[1] for q_ in prof_c)
                    if speed > v_low + args.commit_margin and speed > prof_c[0][1] - args.kin_window:      # the car is at the braking envelope and a corner ahead still needs less speed than the car has: no throttle until the apex speed is reached, whatever the speed target does in between
                        shared["duty"] = 0.0
            if box_target is not None or merging:       # creeping out of the box: gentle throttle (a full launch reached 6.5 m/s in 3 m)
                cap = args.box_throttle
                if box_target is not None and not (speed < 0.4 and now - t0 > 2.5):      # the straight run out of the box: a walking-pace roll over the sill at the garage mouth (0.4 reached it at 3.5 to 4 m/s and jolted 15 to 54 m/s^2); 0.15 gives 2 m/s, no jolt. A car that has not moved after 2.5 s gets the old ceiling
                    cap = min(cap, args.box_straight_throttle)
                shared["duty"] = min(shared["duty"], cap)
            if lps: lps.mark("pedals")
            if args.dyn and chain is track.main and analog:
                # Real-time wheel monitoring (rFactor 1 shared-memory wheels: rotation rad/s, grip fraction), see docs/analog-driving.md.
                # Front wheels of this rear-drive car roll freely, so rear/front rotation measures driven-wheel slip; braking slip is
                # 1 - wheel speed (rotation x calibrated rolling radius) / car speed. The cut is immediate, the recovery is a ramp.
                wl = tel["wheels"]
                fr = (abs(wl[0]["rot"]) + abs(wl[1]["rot"])) / 2.0
                rr = (abs(wl[2]["rot"]) + abs(wl[3]["rot"])) / 2.0
                dt_d = max(0.001, min(0.2, now - dyn["t"]))
                dyn["t"] = now
                free = shared["brake"] < 0.02 and abs(tel["accel"][0]) < 2.5 and abs(tel["accel"][2]) < 3.0 and speed > 10.0 and fr > 1.0
                if free:
                    dyn["radius"].append(speed / fr)
                    dyn["base"].append(rr / fr - 1.0)
                    del dyn["radius"][:-300], dyn["base"][:-300]
                radius = sorted(dyn["radius"])[len(dyn["radius"]) // 2] if len(dyn["radius"]) >= 20 else 0.322
                base = sorted(dyn["base"])[len(dyn["base"]) // 2] if len(dyn["base"]) >= 20 else -0.03
                slip_drive = (rr / fr - 1.0 - base) if fr > 3.0 else 0.0
                target = max(args.dyn_min, 1.0 - args.dyn_gain * max(0.0, slip_drive - args.dyn_slip))
                shared["fgrip"] = min(w["grip"] for w in wl[:2])      # front tyres' grip for the steering limit (--fgrip-steer), read one control step later
                if min(wl[2]["grip"], wl[3]["grip"]) < args.dyn_grip:
                    target = min(target, 0.5)
                dyn["tc"] = target if target < dyn["tc"] else min(1.0, dyn["tc"] + args.dyn_recover * dt_d)
                # the rear axle runs about 10% slower than the car in every hard stop (brake bias), so it gets its own, looser tolerance
                slip_f = max(1.0 - abs(w["rot"]) * radius / max(speed, 0.1) for w in wl[:2]) if speed > 8.0 else 0.0
                slip_r = max(1.0 - abs(w["rot"]) * radius / max(speed, 0.1) for w in wl[2:]) if speed > 8.0 else 0.0
                excess = max(slip_f - args.dyn_brake_slip, slip_r - args.dyn_rear_brake_slip, 0.0)
                target_b = max(args.dyn_min_brake, 1.0 - args.dyn_gain * excess)
                if min(w["grip"] for w in wl[:2]) < args.dyn_grip:
                    target_b = min(target_b, 0.6)
                if args.dyn_rear_grip > 0.0 and min(w["grip"] for w in wl[2:]) < args.dyn_rear_grip:      # the rear tyres lost their grip while braking (a spin starting: Imola 500 m, rear grip 0.10, sideslip 21 deg): let the brake off
                    target_b = min(target_b, args.dyn_rear_brake_cut)
                dyn["abs"] = target_b if target_b < dyn["abs"] else min(1.0, dyn["abs"] + args.dyn_recover * dt_d)
                if shared["duty"] > 0.0:
                    dyn["tc_n"] += 1 if dyn["tc"] < 0.9 else 0
                    dyn["thr_n"] += 1
                if shared["brake"] > 0.1:
                    dyn["abs_n"] += 1 if dyn["abs"] < 0.9 else 0
                    dyn["brk_n"] += 1
                if args.slip_ease < 1.0:
                    if speed > 15.0 and min(wl[2]["grip"], wl[3]["grip"]) < 0.5 and abs(yawrate) > 15.0:
                        se_until = now + args.slip_ease_hold
                    if now < se_until:
                        shared["duty"] *= args.slip_ease
                if not ((args.trap_escape or args.offroad_slip) and off4 and speed < args.off_gear_max and tt["phase"] != 1):
                    shared["duty"] *= dyn["tc"]      # in a trap the slip control would cut the throttle on every spin of the wheels: the escape holds the engine speed instead (below)
                shared["brake"] *= dyn["abs"]
                if dyn["tc"] < 0.9:
                    sig["lim"] |= 2
                if dyn["abs"] < 0.9:
                    sig["lim"] |= 4
            if args.trail_circle > 0.0 and chain is track.main and speed > max(12.0, args.trail_min_speed) and shared["brake"] > 0.0:
                frac_ = min(1.0, abs(math.radians(yawrate)) * speed / args.trail_circle)
                shared["brake"] *= max(args.trail_floor, math.sqrt(max(0.0, 1.0 - frac_ * frac_)))
                if frac_ > 0.3:
                    lim_cut["t"] = now
                    sig["lim"] |= 8
            if args.throttle_circle > 0.0 and chain is track.main and speed > 12.0 and shared["duty"] > 0.0 and (args.throttle_circle_gear_max <= 0 or tel["gear"] <= args.throttle_circle_gear_max):
                ay_ = speed * abs(math.radians(yawrate))
                shared["duty"] *= math.sqrt(max(0.0, 1.0 - (ay_ / args.throttle_circle) ** 2))
            if args.yaw_rise_cut > 0.0 and chain is track.main and speed > 12.0:
                w_ = math.radians(yawrate)
                last_ = getattr(args, "_yr", None)
                args._yr = (w_, now)
                if last_ is not None and now > last_[1]:
                    rate_ = (abs(w_) - abs(last_[0])) / (now - last_[1])
                    if rate_ > 0.5:
                        shared["duty"] *= max(0.0, 1.0 - args.yaw_rise_cut * (rate_ - 0.5))
            shared["rpm_now"], shared["spd_now"] = tel["rpm"], speed
            shared["clutch"] = None      # set again below only while the off-road governor wants a clutch
            if shared.get("assist_until", 0.0) > time.time():      # --anti-stall-assist: the clutch is in, the engine needs revs to come back
                shared["duty"] = max(shared["duty"], 0.6)
                shared["brake"] = 0.0
            if chain is track.main and off4 and tt["phase"] == 1:
                shared["duty"], shared["brake"] = (0.6 if shared.get("assist_until", 0.0) > time.time() else 0.0), 0.4      # trap test: let the trap stop the car (the anti-stall assist keeps the revs up while the clutch is in)
            elif args.offroad_slip and chain is track.main and off4 and speed < args.off_gear_max and tel["gear"] >= 1 and tel.get("wheels"):
                # all four tyres off the road, 1st gear held: the throttle follows the DRIVEN-WHEEL SPIN (rim speed over car speed), not an engine speed. Spin above the target ->
                # ease off at once; spin below it and the car still straight -> open up slowly. Heading lost (the car slides sideways because the spinning tyres cannot hold the line) -> cut harder.
                # The floor keeps the engine pulling: below it the tyres grip up and the momentum is lost (user, 29 Nov).
                wl_o = tel["wheels"]
                r_o = sorted(dyn["radius"])[len(dyn["radius"]) // 2] if len(dyn["radius"]) >= 20 else 0.322
                rim_o = r_o * (abs(wl_o[2]["rot"]) + abs(wl_o[3]["rot"])) / 2.0
                spin_o = (rim_o - speed) / max(speed, args.offslip_ref)      # slip ratio against a floor speed so a standing car does not divide by zero
                if now - offs["t"] > 0.5:      # the governor has just taken over: start with enough throttle to keep the engine pulling
                    offs["d"], offs["c"] = args.offslip_start, 0.0
                dt_o = max(0.001, min(0.2, now - offs["t"]))
                offs["t"] = now
                lim_o = gearcar["limit"] if gearcar else 7500.0
                low_revs_o = tel["rpm"] / lim_o < args.offslip_rpm_min      # the engine is about to stall (a car crawling in 1st with little spin): the spin signal cannot see this
                rpm_sh_o = tel["rpm"] / lim_o
                deficit_o = max(0.0, (args.offslip_rpm_hold - rpm_sh_o) / 0.1) if args.offslip_clutch else 0.0      # engine bogging under the load of the sand: 0 at the held share of the rev limit, 1 per 10 percent below it
                over_o = (spin_o > args.offslip_target or mv["slide"] > args.offslip_slide) and not (low_revs_o and not args.offslip_clutch)
                excess_o = max(0.0, spin_o - args.offslip_target) + (1.0 if mv["slide"] > args.offslip_slide else 0.0)
                if args.offslip_clutch:      # the clutch meters the torque, so the engine keeps its revs (a throttle cut alone drops the revs, the tyres grip up and the momentum goes): slip the clutch first, cut the throttle only when the clutch is already well in
                    if over_o or deficit_o > 0.0:      # too much spin, or the engine is dragged down: slip the clutch more (it unloads the engine and the tyres); the throttle stays up for a bogging engine
                        offs["c"] = min(args.offslip_clutch_max, offs["c"] + args.offslip_clutch_rate * dt_o * (1.0 + excess_o + deficit_o))
                        if deficit_o > 0.0:
                            offs["d"] = max(offs["d"], 0.9)
                        elif offs["c"] >= 0.8 * args.offslip_clutch_max:
                            offs["d"] -= args.offslip_down * dt_o * (1.0 + excess_o)
                    else:
                        if offs["c"] > 0.0:
                            offs["c"] = max(0.0, offs["c"] - args.offslip_clutch_rate * dt_o)
                        else:
                            offs["d"] += args.offslip_up * dt_o
                    shared["clutch"] = offs["c"]
                elif over_o:
                    offs["d"] -= args.offslip_down * dt_o * (1.0 + excess_o)
                else:
                    offs["d"] += args.offslip_up * dt_o * (1.0 + 3.0 * max(0.0, 1.0 - max(spin_o, 0.0) / max(args.offslip_target, 1e-6)))      # no spin at all: open fast
                if low_revs_o:
                    offs["d"] = max(offs["d"], 0.9)
                    if not args.offslip_clutch:
                        offs["c"] = max(0.0, offs["c"] - 4.0 * args.offslip_clutch_rate * dt_o)      # the clutch out, the engine takes the load
                offs["d"] = max(args.offslip_floor, min(1.0, offs["d"]))
                shared["duty"] = offs["d"]
                shared["brake"] = 0.0
            elif args.trap_escape and chain is track.main and off4 and speed < args.off_gear_max and tel["gear"] >= 1:
                lim_ = gearcar["limit"] if gearcar else 7500.0
                shared["duty"] = max(0.15, min(1.0, 0.5 + 3.0 * (args.trap_rpm - tel["rpm"] / lim_)))      # steady engine speed, not a flat throttle: the wheels dig in when the throttle is high and stall when it is low (a floor at rear grip 0.8 was tried on 28 Nov and removed: in 1st below 15 m/s the revs stay under 54 percent with traction, so the rule never lifted there)
                shared["brake"] = 0.0
            if args.warm_laps > 0 and chain is track.main and last_lap - start_lap < args.warm_laps and speed > 40.0 and abs(shared["steer"]) < 0.06 and shared["brake"] < 0.05:      # plan J J-warm: heat tyres and brakes
                shared["steer"] += args.warm_weave * math.sin(2.0 * math.pi * now / 1.2)
                if (now % 5.0) < 0.35:
                    shared["brake"], shared["duty"] = 0.8, 0.0
            if lps: lps.mark("dyn")
            if args.corner_lift and chain is track.main and speed > (args.outlap_lift_speed if args.outlap_lift_speed > 0.0 and last_lap == start_lap else args.corner_lift_speed) and shared["brake"] < 0.05 and tel.get("wheels"):
                g_now = min(w_["grip"] for w_ in tel["wheels"][:2])      # front tyres
                if lift_st["g"] is not None and now > lift_st["t"]:      # smoothed fall of front grip per second: the cue comes before the grip has collapsed
                    lift_st["rate"] = 0.7 * lift_st["rate"] + 0.3 * (lift_st["g"] - g_now) / (now - lift_st["t"])
                lift_st["g"], lift_st["t"] = g_now, now
                early_ = args.corner_lift_rate > 0.0 and lift_st["rate"] > (args.outlap_corner_lift_rate if args.outlap_corner_lift_rate > 0.0 and last_lap == start_lap else args.corner_lift_rate) and g_now < 0.9
                if (min(w_["grip"] for w_ in tel["wheels"]) < args.corner_lift_grip or early_) and shared["duty"] > args.corner_lift_duty:
                    lift_st["until"] = now + args.corner_lift_hold
                if now < lift_st["until"]:
                    shared["duty"] = min(shared["duty"], args.corner_lift_duty)
                    sig["lim"] |= 16
            if args.brake_rise > 0.0 and chain is track.main:
                dt_r = max(0.001, min(0.2, now - brs["t"]))
                brs["t"] = now
                shared["brake"] = min(shared["brake"], brs["v"] + args.brake_rise * dt_r)      # a driver rolls onto the pedal: the weight has to move to the front tyres first
                brs["v"] = shared["brake"]
            if shared["brake"] > 0.3:
                if now - bz["t"] > 1.0:
                    bz["v0"] = speed      # a braking zone starts
                bz["t"] = now
            if args.brake_ctl and chain is track.main and analog:
                dt_b = max(0.001, min(0.2, now - bcap.get("t", now - 0.02)))
                bcap["t"] = now
                wl_b = tel["wheels"]
                rad = sorted(dyn["radius"])[len(dyn["radius"]) // 2] if len(dyn["radius"]) >= 20 else 0.322
                sf = max(1.0 - abs(w_["rot"]) * rad / max(speed, 0.1) for w_ in wl_b[:2]) if speed > 8.0 else 0.0
                if shared["brake"] > 0.05:
                    bcap["cap"] = max(0.25, min(1.0, bcap["cap"] + args.brake_ki * (args.brake_slip - sf) * dt_b))
                    if args.brake_adapt and shared["brake"] >= 0.9 * bcap["cap"] and speed > 12.0 and 0.5 * args.brake_slip < sf < 1.6 * args.brake_slip:
                        bb = int(min(speed, 79.0) // 10)
                        cur = padec.get(bb, args.decel)
                        padec[bb] = max(8.0, min(20.0, cur + 0.04 * (0.92 * tel["accel"][2] - cur)))
                    shared["brake"] = min(shared["brake"], bcap["cap"])
                else:
                    bcap["cap"] = min(1.0, bcap["cap"] + 2.0 * dt_b)
                if args.brake_adapt:      # probe: after each braking zone, if the pedal never needed to go near full and no wheel locked, the planner was braking earlier than the car needs: raise its braking number for the speed bands passed; if a wheel locked, lower it
                    if shared["brake"] > 0.05:
                        bev["on"] = True
                        bev["peak"] = max(bev["peak"], shared["brake"])
                        hb_ = bslip.setdefault(int(min(sf, 0.6) * 20), [0, 0.0])      # front slip histogram while braking (0.05 steps) with the mean deceleration
                        hb_[0] += 1
                        hb_[1] += -tel["accel"][2]
                        bev["lock"] = bev["lock"] or sf > 2.5 * args.brake_slip      # a front wheel well past the slip the brake holds (the rear axle runs slow in every stop, so only the front counts)
                        bev["bands"].add(int(min(speed, 79.0) // 10))
                        if args.brake_achieved and speed > 12.0:      # what the car delivered while the pedal was on, per speed band, and how far over the planned speed it still was
                            ds_ = bev["dsum"].setdefault(int(min(speed, 79.0) // 10), [0, 0.0])
                            ds_[0] += 1
                            ds_[1] += max(0.0, -tel["accel"][2])
                            bev["short"] = max(bev["short"], speed - target_v)
                        bev["cut"] = bev["cut"] or (args.brake_achieved and now - lim_cut["t"] < 0.3)      # a limiter (trail circle, brake circle) held the pedal back during this stop
                    elif bev["on"] and shared["brake"] < 0.02:
                        if args.brake_learn_skip_outlap and last_lap == start_lap:      # the out lap runs cold brakes and cold tyres: its stops say little about the braking the flying laps have (the map fell to the 8 m/s^2 floor in every band after the out lap's first stops)
                            pass
                        elif args.brake_achieved and bev["short"] > args.brake_short and not (args.brake_learn_full_only and bev["peak"] < 0.9):      # the stop left the car over the planned speed: the braking the plan counted on was not delivered, so plan with what was measured in this stop, whatever held the pedal back
                            for bb, (n_, s_) in bev["dsum"].items():
                                if n_ >= 6:
                                    padec[bb] = max(8.0, min(padec.get(bb, args.decel), 0.5 * padec.get(bb, args.decel) + 0.5 * s_ / n_))
                            print("t=%5.1f braking left the car %.1f m/s over the plan: planned decel by band %s" % (now - t0, bev["short"], {bb_: round(v_, 1) for bb_, v_ in sorted(padec.items())}), flush=True)
                        elif bev["lock"]:
                            for bb in bev["bands"]:
                                padec[bb] = max(8.0, padec.get(bb, args.decel) * 0.95)
                        elif bev["peak"] < 0.9 and len(bev["bands"]) >= 2 and not bev["cut"]:
                            for bb in bev["bands"]:
                                padec[bb] = min(22.0, padec.get(bb, args.decel) * 1.08)
                        bev.update(on=False, peak=0.0, lock=False, bands=set(), cut=False, dsum={}, short=0.0)
            if any(any(k_ in sf_ for k_ in KERB_STR) for sf_ in tel["surfaces"]):
                kerb_until = now + args.kerb_hold
            if args.limit_guard and chain is track.main and speed > 8.0:
                n_off = sum(1 for sf_ in tel["surfaces"] if not any(k_ in sf_.upper() for k_ in ("ROAD", "DRAIN")))
                if n_off >= 3:
                    shared["duty"] = min(shared["duty"], args.limit_guard_throttle)
                    shared["steer"] = max(-1.0, min(1.0, shared["steer"] + math.copysign(args.limit_guard_steer * (1 if n_off == 3 else 4), lat)))
                    guard_n += 1
            if args.kerb_mode and now < kerb_until and chain is track.main:
                shared["duty"] = min(shared["duty"], args.kerb_throttle)
                shared["brake"] *= args.kerb_brake
                shared["steer"] *= args.kerb_steer
            if args.lift_zone and args.lift_rate > 0.0 and chain is track.main and args.lift_zone[0] <= w.dist <= args.lift_zone[1]:      # --lift-rate: test only, a rate limit on the throttle lift inside the zone
                dprev_, tprev_ = shared.get("duty_prev", (shared["duty"], now))
                shared["duty"] = max(shared["duty"], dprev_ - args.lift_rate * max(0.0, now - tprev_))
            shared["duty_prev"] = (shared["duty"], now)
            if args.grip_map and chain is track.main and speed > 8.0:
                wl_g = tel["wheels"]
                b_now = int(w.dist // 20)
                cap_g = args.lat_accel * zone_factor(w) * (args.outlap_scale ** 2 if last_lap == start_lap else 1.0)      # the out lap plans less: the use is measured against that
                if b_now != gms["bin"]:
                    gms.setdefault("hist", {})[b_now] = speed      # the speed at the entry of each 20 m bin on this pass
                if gms["bin"] is not None and b_now != gms["bin"]:      # a 20 m bin is done: raise its factor if the car used the grip cleanly
                    if args.gm_trace and args.gm_trace[0] <= gms["bin"] <= args.gm_trace[1]:      # --gm-trace: the decision for this bin and pass
                        print("gm bin %d lap %d: gm %.3f slid %d wide %d use %.2f grip %.2f (gate %.2f, use gate %.2f) sev %.2f peak %.3f" % (gms["bin"], tel["lap"], gm.get(gms["bin"], 1.0), gms["slid"], gms["wide"], gms["use"], gms.get("gs", 0.0) / max(gms.get("gc", 0), 1), args.gm_up_grip, args.gm_use, gms.get("sev", 0.0), gms.get("peak", {}).get(gms["bin"], 0.0)), flush=True)
                    if not (args.gm_up_outlap_off and last_lap == start_lap) and not gms["slid"] and not (gms["wide"] and not (args.gm_wide_ok and gms["use"] >= 1.0 and gms.get("gc", 0) > 0 and gms.get("gs", 0.0) / gms["gc"] >= max(args.gm_up_grip, 0.85))) and gms["use"] >= args.gm_use and (args.gm_up_grip <= 0.0 or gms.get("gc", 0) == 0 or gms.get("gs", 0.0) / gms["gc"] >= args.gm_up_grip) and not (args.gm_up_ahead and any(gms.get("fgm", {}).get(gms["bin"] + k_, 9.0) < args.gm_up_ahead[1] for k_ in range(1, int(args.gm_up_ahead[0]) + 1))):
                        gms.setdefault("pre", {})[gms["bin"]] = (tel["lap"], gm.get(gms["bin"], 1.0))      # the value before this pass raised it (--gm-undo-raise)
                        up_ = args.gm_up_slow if args.gm_up_slow > 0.0 and gm.get(gms["bin"], 1.0) < gms.setdefault("peak", {}).get(gms["bin"], 0.0) - 0.02 else args.gm_up      # --gm-up-slow: recover from a cut slowly
                        cap_up_ = args.gm_up_outlap_cap if (args.gm_up_outlap_cap > 0.0 and last_lap == start_lap) else args.gm_max      # --gm-up-outlap-cap: the out lap raises a bin only up to this value
                        gm[gms["bin"]] = max(gm.get(gms["bin"], 1.0), min(cap_up_, gm.get(gms["bin"], 1.0) + up_))
                        gms.setdefault("peak", {})[gms["bin"]] = max(gms["peak"].get(gms["bin"], 0.0), gm[gms["bin"]])
                        gms["up"] += 1
                    elif not gms["slid"] and not gms["wide"] and gm.get(gms["bin"], 1.0) < 1.0:      # a clean pass heals an earlier penalty even where the grip was not used fully
                        gm[gms["bin"]] = min(1.0, gm[gms["bin"]] + args.gm_heal)
                    if args.gm_low_grip > 0.0 and gms.get("gc", 0) > 0 and gms.get("gs", 0.0) / gms["gc"] < args.gm_low_grip and gms["use"] >= args.gm_use:      # --gm-low-grip: this bin loaded the front tyres to the limit: the raises of the bins just before it (the entry that fed it speed) are taken back
                        for bb_ in range(gms["bin"] - args.gm_low_back, gms["bin"]):
                            pre_ = gms.get("pre", {}).get(bb_)
                            if pre_ is not None and pre_[0] == tel["lap"]:
                                gm[bb_] = min(gm.get(bb_, 1.0), pre_[1])
                    if gms.get("gc", 0) > 0:
                        gms.setdefault("fgm", {})[gms["bin"]] = gms.get("gs", 0.0) / gms["gc"]      # --gm-up-ahead: the mean outer-front grip of this bin on this pass
                    gms.update(use=0.0, slid=False, wide=False, gs=0.0, gc=0)
                gms["bin"] = b_now
                gms["use"] = max(gms["use"], abs(tel["accel"][0]) / max(cap_g, 1.0))
                front = wl_g[0] if wl_g[0]["load"] >= wl_g[1]["load"] else wl_g[1]
                gms["gs"] = gms.get("gs", 0.0) + front["grip"]      # mean outer-front grip over the bin (--gm-up-grip)
                gms["gc"] = gms.get("gc", 0) + 1
                rear = wl_g[2] if wl_g[2]["load"] >= wl_g[3]["load"] else wl_g[3]
                sig["ofg"], sig["org"] = front["grip"], rear["grip"]      # the outer (loaded) front and rear tyre grip the grip map uses (sig-log ofg, org); the logged front_grip is the minimum of both front wheels, which reads 0 when the inner wheel is unloaded on a kerb
                loaded = abs(tel["accel"][0]) > 0.5 * cap_g
                if loaded:      # distribution of the outer tyres' grip fraction against the lateral load (what "sliding" looks like on this car)
                    for nm_, wh_ in (("f", front), ("r", rear)):
                        hb = gmh.setdefault("%s%d" % (nm_, min(9, max(0, int(wh_["grip"] * 10)))), [0, 0.0])
                        hb[0] += 1
                        hb[1] += abs(tel["accel"][0])
                if abs(lat) > args.gm_line and not (args.gm_wide_outside and abs(tel["accel"][0]) > 0.5 * cap_g and lat * tel["accel"][0] > 0.0):      # --gm-wide-outside: lat and the lateral acceleration with the same sign = inside the bend
                    gms["wide"] = True
                gms["now"] = loaded and min(front["grip"], rear["grip"]) < args.gm_slide      # for --horizon-choose
                if gms["now"]:
                    gms["slid"] = True
                    sev_ = max(0.0, (args.gm_slide - min(front["grip"], rear["grip"])) / max(args.gm_slide, 1e-6))      # how far the grip fell below the slide threshold, 0 to 1
                    sev_ = max(0.0, (sev_ - args.gm_sev_min) / max(1e-6, 1.0 - args.gm_sev_min))      # --gm-sev-min: only the part of the severity above this counts
                    if gms.get("dn_bin") != b_now or sev_ > gms.get("sev", 0.0) + 0.25:      # once per 20 m bin and pass, again when the slide gets clearly worse: this bin and the two before it (entered too fast)
                        inc_ = args.gm_down * (1.0 + args.gm_sev * sev_) if gms.get("dn_bin") != b_now else args.gm_down * args.gm_sev * (sev_ - gms.get("sev", 0.0))      # --gm-sev: a slide at the grip cliff cuts the bins (1 + gm_sev) times as hard as a slide at the threshold
                        if gms.get("dn_bin") != b_now:
                            gms["down"] += 1
                        gms["dn_bin"], gms["sev"] = b_now, sev_
                        back_ = 2
                        if args.gm_back_live:
                            for k_ in range(1, 11):
                                v_k = gms.get("hist", {}).get(b_now - k_)
                                if v_k is None or v_k <= speed * 1.03:
                                    break
                                back_ = max(back_, k_)
                        for bb in range(b_now - back_, b_now + 1):
                            base_ = gm.get(bb, 1.0)
                            if args.gm_undo_raise:
                                pre_ = gms.get("pre", {}).get(bb)
                                if pre_ is not None and pre_[0] == tel["lap"]:
                                    base_ = min(base_, pre_[1])
                            gm[bb] = max(args.gm_min, base_ * (1.0 - inc_))
            if args.live and chain is track.main and speed > 8.0:
                wl = tel["wheels"]
                dtl = max(0.001, min(0.2, now - live["t"]))
                live["t"] = now
                v2 = speed * speed
                fz = sum(w["load"] for w in wl)
                if args.live_fit and fz > 1000.0:      # least squares Fz = F0 + F1 v^2 with a slow forgetting: kk = F1 / F0
                    for key, val in (("sx", v2), ("sy", fz), ("sxx", v2 * v2), ("sxy", v2 * fz)):
                        live[key] = live[key] * 0.9995 + val
                    live["n"] = live["n"] * 0.9995 + 1.0
                    den = live["n"] * live["sxx"] - live["sx"] ** 2
                    if live["n"] > 300 and den > 1e-3 * live["n"] * live["sxx"]:
                        f1 = (live["n"] * live["sxy"] - live["sx"] * live["sy"]) / den
                        f0 = (live["sy"] - f1 * live["sx"]) / live["n"]
                        if f0 > 3000.0 and f1 > 0.0:
                            live["kk"] = max(0.0, min(6e-4, f1 / f0))
                lat_cap, brk_cap = live["a_lat"] * (1.0 + live["kk"] * v2), live["a_brk"] * (1.0 + args.live_brake_k * v2)
                outer = wl[0] if wl[0]["load"] >= wl[1]["load"] else wl[1]
                if args.live_adapt and abs(tel["accel"][0]) > 0.6 * lat_cap:
                    if outer["grip"] < args.live_grip_lo:
                        live["a_lat"] *= 1.0 - 0.6 * dtl
                    elif outer["grip"] > 0.92 and abs(tel["accel"][0]) > 0.9 * lat_cap:
                        live["a_lat"] *= 1.0 + 0.10 * dtl
                if args.live_adapt and shared["brake"] > 0.5:
                    if dyn["abs"] < 0.9:
                        live["a_brk"] *= 1.0 - 0.8 * dtl
                    elif -tel["accel"][2] > 0.9 * brk_cap and dyn["abs"] > 0.97:
                        live["a_brk"] *= 1.0 + 0.10 * dtl
                live["a_lat"] = max(6.0, min(args.live_max, live["a_lat"]))
                live["a_brk"] = max(6.0, min(args.live_max, live["a_brk"]))
                live["lat_lo"], live["lat_hi"] = min(live["lat_lo"], live["a_lat"]), max(live["lat_hi"], live["a_lat"])
                live["brk_lo"], live["brk_hi"] = min(live["brk_lo"], live["a_brk"]), max(live["brk_hi"], live["a_brk"])
            if lps: lps.mark("guards_gear")
            if analog:
                shared["gear"] = tel["gear"]

            n += 1
            if now - t0 < args.trace:
                print("T %5.2f x=%7.1f z=%7.1f yaw=%7.1f rate=%+6.1f v=%5.2f herr=%+6.1f steer=%+5.2f duty=%.2f brake=%.2f gear=%d ax=%+6.1f ay=%+6.1f az=%+6.1f %s" % (
                    now - t0, x, z, yaw, yawrate, speed, herr, shared["steer"], shared["duty"], shared["brake"], tel["gear"], tel["accel"][0], tel["accel"][1], tel["accel"][2], "/".join(tel["surfaces"])), flush=True)
                if n % 25 == 0:
                    print("R %5.2f v=%.2f %s" % (now - t0, speed, tel["dump"].hex()), flush=True)
                wl = tel["wheels"]
                print("W %5.2f rpm=%5.0f rot=%s grip=%s load=%s lat=%s defl=%s" % (now - t0, tel["rpm"], ",".join("%.1f" % w["rot"] for w in wl), ",".join("%.2f" % w["grip"] for w in wl), ",".join("%.0f" % w["load"] for w in wl), ",".join("%.0f" % w["lat"] for w in wl), ",".join("%.3f" % w["defl"] for w in wl)), flush=True)
            glat_ = abs(tel["accel"][0])      # the lateral the general shift rules look at
            gat_ = None      # plan H C2a: the gear for the corner ahead while braking towards the plan's next minimum
            if opt_ is not None:      # plan H C2a: the peak |lateral| over the last --optimum-gear-lat-win s (H.12, H.13: a momentary dip between two corners let a 3>2 through at x -545)
                lq_ = opt_.setdefault("latq", collections.deque())
                lq_.append((now, abs(tel["accel"][0])))
                while lq_ and now - lq_[0][0] > args.optimum_gear_lat_win:
                    lq_.popleft()
                opt_["latpk"] = max(a_ for _, a_ in lq_)
                if args.optimum_gear_calm_down and tel["lap"] - start_lap >= 1:      # K40; the out lap keeps the old rule
                    glat_ = opt_["latpk"]
                if args.optimum_gear_lat_plan and opt_.get("lon") is not None and opt_["lon"].kappa is not None and opt_.get("s_now") is not None:
                    # plan H (H.28): the lateral the plan's curvature asks for here (v^2 kappa), not the measured one; threshold braking held
                    # the measured lateral at 12 to 21 into x -490 and blocked the early downshift, the late ones went mid-corner
                    L_ = opt_["lon"]
                    lm_ = opt_["latpk"]
                    opt_["latpk"] = speed * speed * abs(float(np_.interp(opt_["s_now"] % L_.length, L_.s, L_.kappa, period=L_.length)))
                    if args.optimum_gear_lat_hard > 0.0 and lm_ > args.optimum_gear_lat_hard:
                        # plan H (H.29 lap 5): measured lateral 25 to 28 in the kink before x -513, the plan's curvature low there: two
                        # downshifts went through mid-slide; past this measured level the measured value blocks again
                        opt_["latpk"] = lm_
            if args.optimum_gear_ahead and opt_ is not None and gearcar is not None and opt_.get("lon") is not None and opt_.get("s_now") is not None and chain is track.main and not in_lane and rec["phase"] is None and tel["lap"] - start_lap >= 1 and tel["gear"] >= 1 and tel["rpm"] > 500 and speed > 5.0:
                lo_ = opt_["lon"]
                if opt_.get("mins") is None:      # the plan's speed minima (lowest within 60 m either side)
                    vv_, ss_ = np_.asarray(lo_.v, float), np_.asarray(lo_.s, float)
                    opt_["mins"] = cargears.slow_points(ss_.tolist(), vv_.tolist(), lo_.ds, args.optimum_gear_flat)
                    if args.optimum_gear_flat > 0.0:
                        live_event("GEAR", now - t0, x, z, speed, "slow points (m at m/s): " + ", ".join("%.0f at %.1f" % p_ for p_ in sorted(opt_["mins"])))
                    opt_["ga_n"] = [0, 0]
                    opt_["plan_s"], opt_["plan_v"], opt_["stays"] = ss_.tolist(), vv_.tolist(), {}
                if args.optimum_gear_stay > 0.0 and speed > 20.0 and shared.get("out") is not None and shared["out"][2] < 0.02 and shared["out"][1] < 0.5 and now - last_shift > 0.5:      # K17 (this model's own last pedals; shared["brake"] and ["duty"] hold the base driver's here): revs per road speed with the wheels rolling; under braking the rear wheels slip 4 to 10 % and the revs read a lower road speed
                    ro_ = tel["rpm"] / (speed * gearcar["gears"][tel["gear"] - 1])
                    opt_["roll"] = ro_ if opt_.get("roll") is None else opt_["roll"] + drivetrain.share(0.02, dt) * (ro_ - opt_["roll"])
                dmin_ = None
                for sm_, vm_ in opt_["mins"]:
                    d_m = (sm_ - opt_["s_now"]) % lo_.length
                    if d_m < 400.0 and (dmin_ is None or d_m < dmin_[0]):
                        dmin_ = (d_m, vm_)
                if dmin_ is not None and speed > dmin_[1] + 1.5 and dmin_[0] < (speed * speed - dmin_[1] * dmin_[1]) / 14.0 + 40.0:
                    g_ = gearcar["gears"]
                    gear_, rpm_ = tel["gear"], tel["rpm"]
                    best_ = None
                    for n_ in range(max(1, args.optimum_gear_min), len(g_) + 1):
                        r_ = lambda v_: rpm_ * (g_[n_ - 1] / g_[gear_ - 1]) * v_ / speed
                        if args.optimum_gear_stay > 0.0 and opt_.get("roll") is not None:
                            r_ = lambda v_: opt_["roll"] * g_[n_ - 1] * v_
                        if r_(dmin_[1] + 6.0) > 0.97 * gearcar["limit"]:
                            continue
                        if args.optimum_gear_stay > 0.0 and n_ < gear_:      # K17: not into a gear that is used up at once
                            sk_ = (round(dmin_[0] + opt_["s_now"]) % int(lo_.length), n_)
                            st_c = opt_.setdefault("stays", {})
                            if sk_ not in st_c:
                                if args.optimum_gear_stay_drive and (opt_.get("pull") or opt_.get("roll")):      # plan M: the car's own acceleration in this gear
                                    st_c[sk_] = drivetrain.drive_stay(gearcar, n_, opt_.get("pull") or opt_["roll"], opt_.get("loss") or 2.0, (opt_["plan_s"], opt_["plan_v"], lo_.length, dmin_[0] + opt_["s_now"]), 0.97 * gearcar["limit"] / r_(1.0))
                                else:
                                    st_c[sk_] = cargears.planned_stay(opt_["plan_s"], opt_["plan_v"], lo_.length, dmin_[0] + opt_["s_now"], 0.97 * gearcar["limit"] / r_(1.0))
                                if args.optimum_gear_top_lat > 0.0 and lo_.kappa is not None:      # K28
                                    if opt_.get("plan_lat") is None or len(opt_["plan_lat"]) != len(opt_["plan_v"]):
                                        opt_["plan_lat"] = (np_.asarray(lo_.v, float) ** 2 * np_.abs(np_.asarray(lo_.kappa, float))).tolist()
                                    if cargears.planned_top_lateral(opt_["plan_s"], opt_["plan_v"], opt_["plan_lat"], lo_.length, dmin_[0] + opt_["s_now"], 0.97 * gearcar["limit"] / r_(1.0)) > args.optimum_gear_top_lat:
                                        st_c[sk_] = 0.0
                            if st_c[sk_] < args.optimum_gear_stay:
                                continue
                        f_ = cargears.torque(gearcar, r_(dmin_[1] + 3.0)) * g_[n_ - 1]
                        if best_ is None or f_ > best_[1]:
                            best_ = (n_, f_)
                    if best_ is not None and args.optimum_gear_force_frac > 0.0:
                        # plan H (H.31/H.32): the highest gear with at least this share of the best force; the force-best gear was 2nd into
                        # corners H.14 takes in 3rd or 4th, and its engine braking took the minimum 2 to 4 m/s under the plan
                        for n_ in range(len(g_), best_[0], -1):
                            r_ = rpm_ * (g_[n_ - 1] / g_[gear_ - 1]) * (dmin_[1] + 3.0) / speed
                            if cargears.torque(gearcar, r_) * g_[n_ - 1] >= args.optimum_gear_force_frac * best_[1]:
                                best_ = (n_, best_[1])
                                break
                    if best_ is not None and (args.optimum_gear_corner_predict > 0.0 or args.optimum_gear_to_brake > 0.0) and best_[0] < min(gear_, len(g_)) and (opt_.get("pull") or opt_.get("roll")):      # K36: the lower gear only if it lets the car leave the corner faster; a 2nd that gains nothing only loads the rear tyres
                        ck_ = (round(dmin_[0] + opt_["s_now"]) // 10 % int(lo_.length // 10 + 1), best_[0], tel["lap"])
                        cg_ = opt_.setdefault("corner_gain", {})
                        if ck_ not in cg_:
                            if args.optimum_gear_to_brake > 0.0:      # change 14
                                cg_[ck_] = drivetrain.exit_gain(gearcar, best_[0] + 1, best_[0], opt_.get("pull") or opt_["roll"], opt_.get("loss") or 2.0, (lo_.s.tolist(), (lo_.v * lo_.scale).tolist(), lo_.kappa.tolist(), lo_.length, dmin_[0] + opt_["s_now"]), (lo_.gv, lo_.drive), lat_max=args.optimum_lat_max or 24.0, decel=args.optimum_brake_decel or 10.5)
                            else:
                                cg_[ck_] = drivetrain.corner_gain(gearcar, best_[0] + 1, best_[0], opt_.get("pull") or opt_["roll"], opt_.get("loss") or 2.0, (opt_["plan_s"], opt_["plan_v"], lo_.length, dmin_[0] + opt_["s_now"]))
                            live_event("GEAR", now - t0, x, z, speed, "corner at %.1f m/s: gear %d instead of %d gains %.3f s" % (dmin_[1], best_[0], best_[0] + 1, cg_[ck_]))
                        if cg_[ck_] < (args.optimum_gear_to_brake or args.optimum_gear_corner_predict):
                            best_ = (best_[0] + 1, best_[1])
                    gat_ = best_[0] if best_ is not None else gear_
            pwr_, brk_, up_ok = shared["duty"], shared["brake"], None      # up_ok: K29 True or False, None = the old rules
            if args.optimum_gear_own_power and gearcar is not None and shared.get("out") is not None and opt_ is not None and opt_.get("lon") is not None and chain is track.main and rec["phase"] is None and tel["lap"] - start_lap >= 1:      # K28: the pedals this model sent last; shared's are the base driver's here
                pwr_, brk_ = shared["out"][1], shared["out"][2]
                if args.optimum_gear_shift_rpm > 0.0:      # K29
                    if opt_.get("shiftpt") is None:
                        opt_["shiftpt"] = cargears.ShiftPoint(args.optimum_gear_shift_rpm)
                    up_ok = opt_["shiftpt"].step(now, tel["rpm"], tel["gear"])
            flare_ = args.flare_guard > 0.0 and gearcar is not None and 1 <= tel["gear"] <= len(gearcar["gears"]) and cargears.flaring(tel["rpm"], (abs(tel["wheels"][2]["rot"]) + abs(tel["wheels"][3]["rot"])) / 2.0, gearcar["gears"][tel["gear"] - 1], args.flare_guard)      # K33
            def pred_(to_):      # K35: True = the change is not worth it. The loss is learned on the way: full throttle, no shift, wheels gripping
                if args.optimum_gear_predict <= 0.0 or gearcar is None or opt_ is None or not opt_.get("plan_v") or opt_.get("s_now") is None or opt_.get("roll") is None or opt_.get("loss") is None or tel["lap"] - start_lap < 1 or not 1 <= tel["gear"] <= len(gearcar["gears"]) or not 1 <= to_ <= len(gearcar["gears"]) or speed < 0.8 * opt_["plan_v"][int(opt_["s_now"] / opt_["lon"].length * len(opt_["plan_v"])) % len(opt_["plan_v"])]:
                    return False
                opt_["shift_gain"] = drivetrain.change_gain(gearcar, tel["gear"], to_, speed, opt_["pull"], opt_["loss"], (opt_["plan_s"], opt_["plan_v"], opt_["lon"].length, opt_["s_now"]), cap=opt_.get("acap"), limiter_cost=args.optimum_gear_limiter_cost)
                no_ = opt_["shift_gain"] < args.optimum_gear_predict * (3.0 if opt_.get("held") == tel["gear"] else 1.0)      # a gear once held stays held unless the change has become clearly better: a late change is the worst of the three
                opt_["held"] = tel["gear"] if no_ else None
                return no_
            if opt_ is not None and opt_.get("held") is not None and gearcar is not None and tel["rpm"] < 0.9 * gearcar["limit"]:
                opt_["held"] = None
            if args.optimum_gear_predict > 0.0 and gearcar is not None and opt_ is not None and opt_.get("roll") is not None and 1 <= tel["gear"] <= len(gearcar["gears"]) and tel["rpm"] < 0.985 * gearcar["limit"] and pwr_ > 0.98 and brk_ < 0.02 and now - last_shift > 0.4:
                whl_ = (abs(tel["wheels"][2]["rot"]) + abs(tel["wheels"][3]["rot"])) / 2.0 * gearcar["gears"][tel["gear"] - 1] * 9.5493
                spun_ = whl_ > 1.08 * opt_["roll"] * speed * gearcar["gears"][tel["gear"] - 1]
                opt_["acap"] = -tel["accel"][2] + (opt_.get("loss") or 1.5) if spun_ else None      # spinning now: more torque adds nothing
                if not spun_:
                    rp_ = tel["rpm"] / (speed * gearcar["gears"][tel["gear"] - 1])      # revs per road speed under power: about 3 % above the rolling value (tyre slip); with that one 4th seemed to have 2 m/s more in it than it has
                    opt_["pull"] = rp_ if opt_.get("pull") is None else opt_["pull"] + drivetrain.share(0.05, dt) * (rp_ - opt_["pull"])
                    ls_ = max(0.0, cargears.torque(gearcar, tel["rpm"]) * gearcar["gears"][tel["gear"] - 1] * opt_["pull"] / 9.5493 / 1265.0 + tel["accel"][2])
                    opt_["loss"] = ls_ if opt_.get("loss") is None else opt_["loss"] + drivetrain.share(0.05, dt) * (ls_ - opt_["loss"])
            if rec["phase"] is not None or (args.kerb_mode and now < kerb_until):
                pass
            elif gearcar is not None and chain is track.main and off4 and speed < args.off_gear_max and rec["phase"] is None and not in_lane:      # off the road below --off-gear-max: first gear, held (the throttle then follows the rpm, see --trap-escape); no up or down shifts on wheelspin
                if tel["gear"] != 1 and now - last_shift > 1.0:      # a gear read of 0 appears during a shift: a second after the last command, not 0.5
                    last_shift = now; shift(tel["gear"] < 1, "off the road: 1st")
            elif gearcar is not None and (chain is track.main or chain is track.pit) and not in_lane and 1 <= tel["gear"] < len(gearcar["gears"]) and not flare_ and (tel["rpm"] > 0.97 * gearcar["limit"] if up_ok is None else up_ok) and pwr_ > 0.5 and now - last_shift > 0.5 and (args.limiter_sanity <= 0.0 or tel["gear"] < 3 or speed / 0.322 * gearcar["gears"][tel["gear"] - 1] * 9.5493 > args.limiter_sanity * gearcar["limit"]) and not pred_(tel["gear"] + 1):      # --limiter-sanity: from 3rd gear the rpm the speed implies must be near the limit too (a stuck rpm read after a shift made lap 1 climb to 6th at 15 m/s); on the rev limiter under power: upshift whatever the lateral load or the pedals (the rpm fallback did this before the optimiser became the only chooser; the optimiser is blocked above 8 m/s^2 lateral, so fast corners sat on the limiter)
                last_shift = now; shift(True, "revs at the limiter")
            elif gat_ is not None:      # plan H C2a: towards the corner's gear, one at a time; no other shift in the zone (the limiter rule above still acts)
                g_ = gearcar["gears"]
                if tel["gear"] > gat_ and now - last_shift > 0.35 and tel["rpm"] * g_[tel["gear"] - 2] / g_[tel["gear"] - 1] <= args.optimum_gear_rpm * gearcar["limit"] and opt_.get("latpk", abs(tel["accel"][0])) < args.optimum_gear_lat and (not args.optimum_gear_brake_only or (shared.get("out") is not None and shared["out"][2] > 0.05) or (not args.optimum_gear_own_brake and shared["brake"] > 0.05)):
                    last_shift = now; shift(False, "corner ahead wants %d" % gat_)
                    opt_["ga_n"][0] += 1
                    pub_ = shared.get("out")      # F3a: optimum's own last published pedals, not designed's
                    if args.optimum_blip > 0.0 and pub_ is not None and pub_[2] > 0.05:
                        opt_["blip_until"] = now + args.optimum_blip
                        opt_["ga_n"][1] += 1
            elif gearcar is not None and now - last_shift > args.gear_cooldown and not in_lane and (chain is track.main or chain is track.pit) and brk_ < 0.05 and glat_ < 8.0 and pwr_ >= args.gear_model_duty:      # --gear-model-duty: the model path only at or above this throttle duty (0 = always, as before); below it the rpm rule decides
                gear, rpm = tel["gear"], tel["rpm"]
                flare = args.limiter_sanity > 0.0 and 3 <= gear <= len(gearcar["gears"]) and rpm > 1.5 * speed / 0.322 * gearcar["gears"][gear - 1] * 9.5493      # clutch in with the throttle open: the engine flares to the limiter while the wheels turn it slowly. The model would read the flare as revs to shift away from, and every shift keeps the clutch in a little longer (the out lap climbed 4-5-6 and back at 16 m/s, 6 Dec): hold the gear until the revs follow the speed again
                if gear >= 1:
                    scale = 1.0      # one scale at every throttle position: the 1.04 scale above half throttle flipped the choice as the pedal moved (shift hunting, 28 Nov)
                    # accelerating: the revs are about to rise. No gear change under braking or in a hard corner: a downshift without a rev-matching blip locks the rear wheels (tried: a spin at (-512, -401))
                    want = cargears.best_gear(gearcar, rpm, gear, scale, args.gear_cap, hysteresis=args.gear_up_hyst, down_hysteresis=args.gear_down_hyst, speed=speed, first_max=args.gear_first_max)
                    if args.no_downshift_zone and args.no_downshift_zone[0] <= w.dist <= args.no_downshift_zone[1] and want < gear:      # --no-downshift-zone: test only, no downshift inside the distance range
                        want = gear
                    if args.gear_band and args.gear_band[0] <= rpm <= args.gear_band[1]:      # --gear-band: inside the band the gear is held (the band is the hysteresis; the thrust choice acts only outside it)
                        want = gear
                    g = gearcar["gears"]
                    if want < gear and rpm * g[want - 1] / g[gear - 1] > 0.95 * gearcar["limit"]:
                        want = gear                                                          # the lower gear would over-rev at the speed we have now
                    if flare or flare_:
                        want = gear
                    if want < gear and args.optimum_gear_stay > 0.0 and opt_ is not None and opt_.get("plan_v") and opt_.get("s_now") is not None and speed > 0.8 * opt_["plan_v"][int(opt_["s_now"] / opt_["lon"].length * len(opt_["plan_v"])) % len(opt_["plan_v"])]:      # K17: no downshift off the brake at the plan's pace (3rd to 2nd at full throttle on an exit, and straight back); well under the plan (recovering) the old choice stands
                        want = gear
                    if want != gear and pred_(want):      # K35
                        want = gear
                    if want > gear and up_ok is not False:
                        last_shift = now; shift(True, "more thrust in %d" % want)
                    elif want < gear and not (args.optimum_gear_model_guard and not (shared.get("out") is not None and shared["out"][2] > 0.05)):      # --optimum-gear-model-guard (H.53): outside a corner zone, no downshift unless optimum itself brakes; H.51/H.52 dropped to 2nd under a lift mid-corner at x -530 z -410 and spun
                        last_shift = now; shift(False, "more thrust in %d" % want)
            elif gearcar is not None and chain is track.main and rec["phase"] is None and not in_lane and brk_ >= 0.05 and glat_ < 8.0 and tel["gear"] >= 2 and now - last_shift > 0.5:      # braking into a corner: the optimiser never downshifts under the brake (above), so the car kept too high a gear for the turn and went wide; a downshift is taken when the lower gear keeps the revs under 85% of the limit (no over-rev, a driven-wheel lock is the risk the 85% guards)
                gear, rpm = tel["gear"], tel["rpm"]
                want = cargears.best_gear(gearcar, rpm, gear, 1.0, args.gear_cap, hysteresis=args.gear_up_hyst, down_hysteresis=args.gear_down_hyst, speed=speed, first_max=args.gear_first_max)
                g_ = gearcar["gears"]
                if want < gear and rpm * g_[want - 1] / g_[gear - 1] <= 0.85 * gearcar["limit"]:
                    last_shift = now; shift(False, "braking")
            elif now - last_shift > 0.35 and not in_lane and not (args.gear_opt and gearcar is not None):      # with --gear-opt the optimiser is the only chooser on the road (one rule; the rpm rule below is for the other setups); only a debounce (the gear read-back lags the button); the game enforces the shift time
                gear, rpm = tel["gear"], tel["rpm"]
                if gear < args.max_gear and rpm > (args.shift_rpms[gear - 1] if args.shift_rpms and gear <= len(args.shift_rpms) else args.shift_rpm):
                    last_shift = now; shift(True, "shift rpm")
                elif gear > 1 and rpm < args.down_rpm:
                    last_shift = now; shift(False, "revs low")
            if args.debug_stop and args.debug_stop[0] <= now - t0 <= args.debug_stop[0] + args.debug_stop[1]:
                shared["duty"], shared["brake"] = 0.0, 1.0      # test hook: hold the car still to exercise the stall recovery
            if args.debug_stall and rec.get("stall_i", 0) < len(args.debug_stall) and now - t0 >= args.debug_stall[rec.get("stall_i", 0)]:
                rec["stall_i"] = rec.get("stall_i", 0) + 1      # test hook: switch the engine off (Ignition) to exercise the restart
                print("t=%5.1f test: ignition off" % (now - t0), flush=True)
                threading.Thread(target=press_key, args=("ignition",), kwargs={"hold": 200}).start()
            if now - mv["t"] >= 0.1:
                mdx_, mdz_ = x - mv["x"], z - mv["z"]
                mv["slide"] = abs(wrap(track.yaw_of(mdx_, mdz_) - yaw)) if mdx_ * mdx_ + mdz_ * mdz_ > 0.25 else 0.0
                mv["x"], mv["z"], mv["t"] = x, z, now
            def spin_lesson():      # a spin: the corner before this point was taken too fast; its grip factor down for the next pass
                for bb in range(int(w.dist // 20) - 7, int(w.dist // 20) + 1):
                    gm[bb] = max(args.gm_min, gm.get(bb, 1.0) * (1.0 - args.spin_gm))
                print("t=%5.1f spin (%.0f degrees sideways at %.0f m/s) at lap distance %d: the grip factor of the 140 m before it down by %.0f percent" % (now - t0, mv["slide"], speed, w.dist, 100 * args.spin_gm), flush=True)
            old_stall = True      # K34: False = the live clutch decides
            if args.anti_stall_live > 0.0 and args.anti_stall and wheel_dev and gearcar is not None:
                lc_ = rec.setdefault("live", drivetrain.LiveClutch(args.anti_stall_live))
                if lc_.state != "out" and clutch_own.token != rec.get("live_tok"):      # somebody else has the pedal: start again when it is free
                    lc_.state, lc_.pedal = "out", 0.0
                old_stall = speed <= 3.0 and lc_.state == "out" and clutch_own.name is None
                if chain is track.main and now - t0 > 20.0 and (lc_.state != "out" or clutch_own.name is None and rec["phase"] is None and rec.get("launch", 0.0) < now):
                    spin_ = speed > 5.0 and mv["slide"] > args.spin_deg
                    was_ = lc_.state
                    cl_p, down_ = lc_.step(now, (abs(tel["wheels"][2]["rot"]) + abs(tel["wheels"][3]["rot"])) / 2.0, tel["gear"], gearcar["gears"], tel["rpm"], gearcar["limit"], brk_, pwr_, spin_, speed, hold=rec["phase"] is not None)
                    if was_ == "out" and lc_.state != "out":
                        rec["live_tok"] = clutch_own.take("live anti-stall")
                    if was_ != lc_.state:
                        print("t=%5.1f clutch %s -> %s: %s (revs %.0f, gear %d, %.1f m/s)" % (now - t0, was_, lc_.state, lc_.why, tel["rpm"], tel["gear"], speed), flush=True)
                    if was_ != "out" or lc_.state != "out":
                        clutch_own.put(rec["live_tok"], cl_p)
                        if lc_.state == "out":
                            clutch_own.done(rec["live_tok"])
                    if down_ and rec["phase"] is None and now - last_shift > 0.4:
                        last_shift = now; shift(False, "clutch in: wheels too slow for this gear")
            spun_now = speed > 5.0 and mv["slide"] > args.spin_deg
            if not old_stall and spun_now and args.spin_gm > 0.0 and args.grip_map and chain is track.main and rec["phase"] is None and now - t0 > 20.0 and now - rec.get("t_spin", -99.0) > 1.5:      # K34 keeps the spin's lesson of the old branch
                rec["t_spin"] = now
                spin_lesson()
            if old_stall and args.anti_stall and wheel_dev and chain is track.main and ((tel["rpm"] < args.stall_rpm and 200.0 < tel["rpm"] and speed < 20.0) or (speed > 5.0 and mv["slide"] > args.spin_deg)) and rec["phase"] is None and rec.get("launch", 0.0) < now and now - t0 > 20.0 and now - rec.get("t_anti", -99.0) > 1.5:      # a spin drops the revs below idle in a low gear with no clutch aid: the engine stalls; a driver dips the clutch before it dies
                rec["t_anti"] = now
                if args.spin_gm > 0.0 and args.grip_map and spun_now:
                    spin_lesson()
                print("t=%5.1f revs %.0f at %.1f m/s: clutch in so the engine does not stall" % (now - t0, tel["rpm"], speed), flush=True)
                threading.Thread(target=clutch_assist if args.anti_stall_assist else clutch_slip, **({} if args.anti_stall_assist else {"args": (1.0, 1.0, 0.5)})).start()
            if tel["rpm"] > 500.0:
                rec["start_n"] = 0      # the engine runs: the next stall starts over with the Starter alone
            if speed > 3.0:
                rec["moved"] = True      # from here on a dead engine is a stall, also in the first 20 s (the garage barrier, 20261224_002712: the session ended after 8 s still, before a restart was allowed)
            if args.restart_engine and speed < 1.0 and tel["rpm"] < 200.0 and (now - t0 > 20.0 or rec.get("moved")) and now - rec.get("t_start", -99.0) > 4.0:      # a stalled engine: the Starter first (the ignition is normally still on); every further try toggles the Ignition first, so it is on for every other one
                rec["t_start"] = now
                rec["start_n"] = rec.get("start_n", 0) + 1
                if rec["start_n"] <= 4:
                    last_move = now      # an engine being restarted is not yet a stuck car: the session's "stopped moving" waits
                print("t=%5.1f engine stalled (rpm %.0f): %s" % (now - t0, tel["rpm"], "starter" if rec["start_n"] == 1 else "ignition, then starter"), flush=True)
                def restart_(n_=rec["start_n"]):
                    if n_ > 1:
                        press_key("ignition", hold=200)
                        time.sleep(0.4)
                    press_key("starter", hold=700)
                threading.Thread(target=restart_).start()
            if args.recover and chain is track.main and not merging and box_target is None:
                if speed < 1.0:
                    if rec["still"] is None:
                        rec["still"] = now
                else:
                    rec["still"] = None
                if rec["n"] and rec["phase"] is None and now - rec.get("t_last", 0.0) > 90.0:
                    rec["n"] = 0      # the attempts count within one trouble, not for the whole session
                if rec.get("watch") is None:
                    rec["watch"] = StuckWatch()
                pinned = rec["phase"] is None and rec["watch"].step(now, x, z)      # pushing against something: the speed jitters around 1 m/s, the car goes nowhere
                if rec["phase"] is None and (rec["still"] is not None and now - rec["still"] > args.recover_after * (args.trap_patience if (args.trap_escape and off4) else 1.0) or pinned) and now - t0 > 20.0 and rec["n"] < args.recover_max:
                    rec.update(phase="reverse", n=rec["n"] + 1, t=now, t_last=now, x=x, z=z, shift=0.0)
                    print("t=%5.1f stopped at (%.0f, %.0f): reversing out (attempt %d)" % (now - t0, x, z, rec["n"]), flush=True)
                    if args.ilc > 0.0 and ilc["corr"]:      # the learned aim shifts led here (or at least did not prevent it): forget them within 200 m of the incident, the line goes back to the baseline there
                        k0_ = int(w.dist // 10)
                        for k_ in [k_ for k_ in ilc["corr"] if abs(k_ - k0_) <= 20]:
                            ilc["corr"].pop(k_)
                        print("ILC: cleared the learned shifts within 200 m of the incident at %d m" % (k0_ * 10), flush=True)
                if rec["phase"] == "reverse":
                    g_now = tel["gear"]
                    if g_now > -1:
                        if now - rec["shift"] > 0.5:
                            rec["shift"] = now
                            shift(False, "recovery: reverse")
                        shared["duty"], shared["brake"], shared["steer"] = 0.0, 0.0, 0.0
                    else:
                        if args.stuck_launch and wheel_dev and not rec.get("slip"):
                            rec["slip"] = True
                            threading.Thread(target=clutch_slip, args=(1.2,)).start()
                        shared["duty"], shared["brake"] = ((max(0.2, min(1.0, 0.5 + 3.0 * (args.stuck_rpm - tel["rpm"] / (gearcar["limit"] if gearcar else 7500.0)))) if args.stuck_launch else 0.6), 0.0)      # hold the engine speed, not a flat throttle: in reverse on grass the wheels dig in or the engine bogs down
                        shared["steer"] = -max(-1.0, min(1.0, herr / 25.0))      # backing up: the wheel works the other way round
                        if math.hypot(x - rec["x"], z - rec["z"]) > args.recover_dist * (2.0 if abs(herr) > 100.0 else 1.0) or now - rec["t"] > 6.0:      # facing backwards after a spin: back up twice as far to turn the car round
                            rec["phase"] = "forward"
                            rec["shift"] = 0.0
                    if rec["phase"] == "reverse" and now - rec["t"] > 9.0:
                        rec["phase"] = "forward"
                elif rec["phase"] == "forward":
                    shared["duty"], shared["brake"] = 0.0, 0.0
                    if tel["gear"] < 1:
                        if now - rec["shift"] > 0.5:
                            rec["shift"] = now
                            shift(True, "recovery: forward")
                    else:
                        rec["phase"] = None
                        rec["still"] = None
                        rec["slip"] = False
                        if args.stuck_launch:
                            rec["launch"] = now + 2.5
                            if wheel_dev:
                                threading.Thread(target=clutch_slip, args=(1.0,)).start()
                        last_move = now
                        print("t=%5.1f back in gear %d, driving on" % (now - t0, tel["gear"]), flush=True)
            if lps: lps.mark("output_recover")
            if args.brake_circle > 0.0 and args.live and chain is track.main and rec["phase"] is None:      # the circle of traction (IRDC manual, Korf, Pacejka 1.3.4): the more of the grip the cornering uses, the less brake the tyres can add; braking also moves load forward and makes the car oversteer
                lim_c = args.brake_circle * live["a_lat"] * (1.0 + live["kk"] * speed * speed)
                used_c = min(1.0, abs(math.radians(yawrate) * speed) / max(lim_c, 1.0))
                shared["brake"] = min(shared["brake"], args.brake_max * math.sqrt(max(0.0, 1.0 - used_c * used_c)))
                if used_c > 0.3:
                    lim_cut["t"] = now
            if args.slide_release > 0.0 and chain is track.main and shared["brake"] > 0.2 and mv["slide"] > args.slide_release:      # --slide-release: a slide past the limit releases the brake (the turn-in test, docs/controller-competition.md)
                shared["brake"] = 0.0
            if args.no_overlap > 0.0 and chain is track.main and rec["phase"] is None and shared["brake"] > args.no_overlap:      # brake and throttle together (the throttle follows the speed error against the current target, the brake the corner ahead): the engine fights the brakes and the front tyres lose grip; with the brake on, the throttle is off
                shared["duty"] = 0.0
            if args.stuck_launch and rec.get("launch", 0.0) > now and speed < 5.0 and tel["gear"] >= 1:
                shared["duty"] = max(0.2, min(1.0, 0.5 + 3.0 * (args.stuck_rpm - tel["rpm"] / (gearcar["limit"] if gearcar else 7500.0))))      # after a recovery: pull away in 1st on the engine speed, not on a full throttle
            if prov is not None and chain is track.main and rec["phase"] is None:      # exploration sessions only (--provoke): last word on the pedals
                pd0_, pb0_ = shared["duty"], shared["brake"]
                shared["duty"], shared["brake"] = prov.update(tel["lap"] - start_lap, track.main[k].dist, speed, yawrate, math.degrees(math.atan2(-tel["vel"][0], -tel["vel"][2])), len([i_ for i_ in impacts if not i_.get("pit")]), shared["duty"], shared["brake"])
                shared["prov_ov"] = (shared["duty"], shared["brake"]) if (shared["duty"], shared["brake"]) != (pd0_, pb0_) else None      # the optimum pedal law writes after this: re-applied just before the publish
                for e_ in prov.take_events():
                    print("PROVOKE " + e_, flush=True)
                    live_event("PROVOKE", now - t0, x, z, speed, e_)
            if lps: lps.mark("misc")
            if shd is not None and args.horizon_steer and chain is track.main and rec["phase"] is None and tel["lap"] - start_lap >= args.horizon_from_lap and speed > 12.0 and (chooser is None or chooser.use_horizon(track.main[k].dist)):      # step 7: the controller steers the flying laps
                ans_, why_ = shd.steer_at(time.time()), None
                beta_ = abs(math.degrees(math.atan2(-tel["vel"][0], -tel["vel"][2])))
                if ans_ is None:
                    why_ = "no fresh answer"
                elif abs(ans_[2]) > args.horizon_off:
                    why_ = "over %.0f m from the path" % args.horizon_off
                elif beta_ > args.horizon_beta:
                    why_ = "sideslip over %.0f deg" % args.horizon_beta
                if why_ is None:
                    if not args.horizon_pedals_only:
                        shared["steer"] = max(-1.0, min(1.0, ans_[0]))
                    if args.horizon_pedals:
                        shared["duty"], shared["brake"] = max(0.0, min(1.0, ans_[3])), max(0.0, min(1.0, -ans_[3]))
                    hz["n"] += 1
                    if not hz["on"]:
                        hz["on"] = True
                        live_event("HORIZON", now - t0, x, z, speed, "controller steers")
                else:
                    hz["back"] += 1
                    hz["why"][why_] = hz["why"].get(why_, 0) + 1
                    if hz["on"]:
                        hz["on"] = False
                        live_event("HORIZON", now - t0, x, z, speed, "handed back: " + why_)
            if opt_ is not None and chain is track.main and speed > 5.0:      # --optimum-path: the fourth model's tracker, every loop
                if "lf" in opt_ and tel["lap"] != opt_.get("lflap"):      # --optimum-line-fix: once a lap the target moves; attempts take practice's
                    lf_, first_, opt_["lflap"] = opt_["lf"], "lflap" not in opt_, tel["lap"]
                    if args.optimum_event_load:
                        saved_ = oem_.load_line(runs_ / args.optimum_event_load, lf_.M) if first_ else None
                        if saved_:
                            lf_.load(saved_)
                        move_ = bool(saved_)
                    else:
                        move_ = not opt_.get("froze") and lf_.lap()
                    if move_:
                        p0_, sh_ = opt_.setdefault("p0", opt_["trk"].p), lf_.points()
                        p1_ = otk_.Path(p0_.X + sh_ * np_.cos(p0_.psi), p0_.Y - sh_ * np_.sin(p0_.psi))
                        p1_.psi, p1_.kappa, p1_.ds = p0_.psi, p0_.kappa, p0_.ds      # only the target's place moves
                        opt_["trk"].p = p1_
                        live_event("OPTIMUM", now - t0, x, z, speed, "line fix: target moved up to %.2f m, over %.0f m of the line" % (float(np_.abs(sh_).max()), float((np_.abs(sh_) > 0.1).sum()) * p0_.ds))
                ocmd_, oi_ = opt_["trk"].step(-x, -z, math.radians(tel["yaw"]), max(-tel["vel"][2], 1.0), tel["rot"][1])
                if "lf" in opt_:      # the error from the intended line, not from the moved target: all that judges the car reads this
                    oi_["e"] += float(opt_["lf"].applied[oi_["i"]])
                oi_["s"] = float(opt_["s"][min(oi_["i"], len(opt_["s"]) - 1)])
                if args.optimum_s_cont:      # plan H F9 (revision 5): the car's arc length projected onto the segment, not the nearest point's
                    P_, j_ = opt_["trk"].p, oi_["i"]
                    n_ = len(P_.X)
                    for jj_ in (j_, (j_ - 1) % n_):
                        j1_ = (jj_ + 1) % n_
                        sx_, sy_ = P_.X[j1_] - P_.X[jj_], P_.Y[j1_] - P_.Y[jj_]
                        f_ = ((-x - P_.X[jj_]) * sx_ + (-z - P_.Y[jj_]) * sy_) / max(sx_ * sx_ + sy_ * sy_, 1e-9)
                        if f_ >= 0.0 or jj_ != j_:
                            break
                    f_ = min(max(f_, 0.0), 1.0)
                    s0_ = float(opt_["s"][jj_ % len(opt_["s"])])
                    oi_["s"] = s0_ + f_ * float(np_.hypot(sx_, sy_))
                if args.optimum_ff != 1.0:      # the feedforward is wheelbase x curvature (no understeer): scale it (4.1h: the tracker steered 25 % less than designed on turn-in; replay slope 0.77)
                    ocmd_ = max(-1.0, min(1.0, ocmd_ + (args.optimum_ff - 1.0) * oi_["delta_ff"] / float(np_.interp(max(-tel["vel"][2], 1.0), opt_["gv"], opt_["g"]))))
                if args.optimum_brake_lead > 0.0 and tel["lap"] - start_lap >= 1:      # plan M review item 4: lead the lock into the braking phase
                    bl_on_ = not args.optimum_brake_lead_alt or (args.optimum_learn_laps > 0 and tel["lap"] - start_lap > args.optimum_learn_laps and (tel["lap"] - start_lap - args.optimum_learn_laps) % 2 == 0)
                    if opt_.get("bl_lap") != tel["lap"]:
                        opt_["bl_lap"] = tel["lap"]
                        live_event("OPTIMUM", now - t0, x, z, speed, "brake lead: lap %d %s" % (tel["lap"] - start_lap, "on" if bl_on_ else "off"))
                    if opt_.get("brk_own", 0.0) >= 0.05:
                        opt_["bl_t"] = now
                    fade_ = 1.0 - (now - opt_.get("bl_t", -99.0)) / 0.3
                    if bl_on_ and fade_ > 0.0:
                        P_, u_ = opt_["trk"].p, max(-tel["vel"][2], 1.0)
                        n_ = len(P_.kappa)
                        i0_ = (int(oi_["i"]) + int(u_ * opt_["trk"].tau / P_.ds)) % n_
                        i1_ = (i0_ + int(u_ * args.optimum_brake_lead / P_.ds)) % n_
                        k0_, k1_ = float(P_.kappa[i0_]), float(P_.kappa[i1_])
                        if k1_ * k0_ >= 0.0 and abs(k1_) > abs(k0_):      # more lock toward the same coming turn only
                            add_ = min(1.0, fade_) * args.optimum_ff * 2.70 * (k1_ - k0_) / float(np_.interp(u_, opt_["gv"], opt_["g"]))
                            ocmd_ = max(-1.0, min(1.0, ocmd_ + math.copysign(abs(add_), oi_["delta_ff"] if oi_["delta_ff"] != 0.0 else add_)))
                            opt_["bl_n"] = opt_.get("bl_n", 0) + 1
                obeta_ = abs(math.degrees(math.atan2(-tel["vel"][0], -tel["vel"][2])))
                ouse_ = (args.optimum_steer and rec["phase"] is None and tel["lap"] - start_lap >= 1 and speed > 12.0 and abs(oi_["e"]) < args.horizon_off
                         and obeta_ < args.horizon_beta)
                if "lf" in opt_ and ouse_ and not in_lane and not args.optimum_event_load and not opt_.get("froze"):
                    opt_["lf"].sample(oi_["i"], oi_["e"], oi_["delta_ff"])
                if args.optimum_lock_grip > 0.0 and tel.get("wheels"):      # plan H H.113: the lock limit at the front axle's peak (the 1940 m corner's wide runs: more lock, r +0.87)
                    gf_ = 0.5 * (tel["wheels"][0]["grip"] + tel["wheels"][1]["grip"])
                    if gf_ < args.optimum_lock_grip:      # the fronts are past their peak: the hands stop adding lock (hold the lock at which they went past it)
                        if opt_.get("lock") is None:
                            opt_["lock"] = abs(shared.get("steer", 0.0))
                            opt_["lock_n"] = opt_.get("lock_n", 0) + 1
                        if abs(ocmd_) > opt_["lock"] and ocmd_ * shared.get("steer", 0.0) >= 0.0:
                            ocmd_ = math.copysign(opt_["lock"], ocmd_)
                    else:
                        opt_["lock"] = None
                if args.optimum_steer_dither > 0.0 and ouse_:      # plan M review 2026-12-21 evening: the closed-loop identification instrument
                    dz_ = opt_.get("dz")
                    if dz_ is None:
                        import random as _rnd
                        dz_ = opt_["dz"] = {"t": 0.0, "v": 0.0, "rng": _rnd.Random(int(t0 * 1000) & 0xFFFFFFFF)}
                    if now >= dz_["t"]:
                        dz_["v"] = dz_["rng"].choice((-1.0, 0.0, 1.0)) * args.optimum_steer_dither
                        dz_["t"] = now + dz_["rng"].uniform(0.15, 0.40)
                    ocmd_ += dz_["v"]
                    shared["dither"] = dz_["v"]
                elif args.optimum_steer_dither > 0.0:
                    shared["dither"] = 0.0
                if ouse_:
                    shared["steer"] = max(-1.0, min(1.0, ocmd_))
                    opt_["last_cmd"] = shared["steer"]      # --optimum-handback-blend: the command last applied by the tracker
                    if opt_.get("lon") is not None and args.optimum_learn:      # --optimum-learn: mark the section unsettled (a governor lift or over 1.5 m off the path)
                        sec_ = min(int(oi_["s"] // 250.0), len(opt_["f"]) - 1)
                        if args.optimum_learn_off_cap > 0.0 and not args.optimum_event_load:      # plan Passport: where it went off, it is not raised again
                            for e_ in limit_events:
                                if e_["seconds"] >= 0.06 and not e_.get("capped"):
                                    e_["capped"] = True
                                    x_, z_, s_ = opt_["path_s"]
                                    so_ = float(s_[int(np_.argmin(np_.hypot(x_ - e_["x"], z_ - e_["z"])))])
                                    opt_["fcap"] = olo_.off_cap(opt_.get("fcap", np_.full(len(opt_["f"]), np_.inf)), opt_["f"], so_, args.optimum_learn_off_cap)
                                    opt_["f"] = np_.minimum(opt_["f"], opt_["fcap"])
                                    live_event("OPTIMUM", now - t0, x, z, speed, "off cap: off at %.0f m, held sections " % so_ + " ".join("%d (%.3f)" % (250 * i_, opt_["fcap"][i_]) for i_ in np_.flatnonzero(np_.isfinite(opt_["fcap"]))))
                        if args.optimum_rear_cap > 0.0 and tel.get("wheels"):      # plan M M3: the rear's capability from practice to qualifying
                            rc_ = opt_.setdefault("rcap", {"cap": ocap_.AxleCapability(), "nr": np_.zeros(len(opt_["f"])), "nf": np_.zeros(len(opt_["f"])), "lap": tel["lap"], "mass": None, "f0": np_.array(opt_["f"], float)})
                            if rc_["lap"] != tel["lap"]:
                                rc_["lap"] = tel["lap"]
                                rc_["cap"].lap()
                                fu_ = _gw.fuel()
                                rc_["mass"] = 1229.0 + 0.74 * fu_ if fu_ is not None else None
                                mm_ = (opt_.get("rmem") or {}).get("mu")
                                if args.optimum_event_load and mm_ and rc_["cap"].rear is not None:      # qualifying: raise the rear-limited sections
                                    sh_ = np_.asarray(opt_["rmem"]["share"], float)
                                    g_ = min(1.0 + args.optimum_rear_cap, max(1.0, math.sqrt(rc_["cap"].rear / mm_)))
                                    opt_["f"] = np_.where(sh_ >= 0.5, np_.minimum(rc_["f0"] * g_, args.optimum_learn_high), rc_["f0"])
                                    opt_["lon"].v = opt_["vbase"] * olo_.section_factors(opt_["s"], opt_["f"], args.optimum_factor_blend)
                                    live_event("OPTIMUM", now - t0, x, z, speed, "rear capability %.3f (practice %.3f): x%.4f in %d rear-limited sections" % (rc_["cap"].rear, mm_, g_, int((sh_ >= 0.5).sum())))
                            if rc_["mass"] is not None and tel["lap"] - start_lap >= (1 if args.optimum_event_load else 2):
                                _w = tel["wheels"]
                                W_ = sum(max(w_["load"], 0.0) for w_ in _w[:4])
                                if W_ > 3000.0 and speed > 15.0:
                                    ga_ = [_w[i_]["grip"] if _w[i_]["load"] >= _w[j_]["load"] else _w[j_]["grip"] for i_, j_ in ((0, 1), (2, 3))]
                                    mu_ = rc_["mass"] * math.hypot(tel["accel"][0], tel["accel"][2]) / W_
                                    rc_["cap"].step(mu_, ga_[0], ga_[1])
                                    if not args.optimum_event_load and (args.optimum_learn_laps <= 0 or tel["lap"] - start_lap <= args.optimum_learn_laps):      # practice's learning laps
                                        if ga_[1] < 0.85 and ga_[0] >= 0.9:
                                            rc_["nr"][sec_] += 1
                                        elif ga_[0] < 0.85 and ga_[1] >= 0.9:
                                            rc_["nf"][sec_] += 1
                        g2_ = min(0.5 * (tel["wheels"][0]["grip"] + tel["wheels"][1]["grip"]), 0.5 * (tel["wheels"][2]["grip"] + tel["wheels"][3]["grip"])) if tel.get("wheels") else 1.0
                        if args.optimum_learn_load and tel.get("wheels"):      # plan J: the loaded wheel decides
                            _w = tel["wheels"]
                            g2_ = min(sum(_w[i_]["grip"] * max(_w[i_]["load"], 0.0) for i_ in (0, 1)) / max(_w[0]["load"] + _w[1]["load"], 1.0), sum(_w[i_]["grip"] * max(_w[i_]["load"], 0.0) for i_ in (2, 3)) / max(_w[2]["load"] + _w[3]["load"], 1.0))      # axle means: one wheel on a kerb or in the air is not a slide (5.1d)
                        if opt_.get("widen"):      # a wide lift holds the section
                            opt_["hold"][sec_] = True
                        opt_["sliding"] = False
                        if args.optimum_slide_time > 0.0 and tel.get("wheels"):      # plan L K38: one slide of this many seconds, not loops added up
                            _w = tel["wheels"]
                            ga_ = [sum(_w[i_]["grip"] * max(_w[i_]["load"], 0.0) for i_ in p_) / max(sum(max(_w[i_]["load"], 0.0) for i_ in p_), 1.0) for p_ in ((0, 1), (2, 3))]
                            if opt_.setdefault("slide", olo_.SlideTimer()).step(now, sec_, ga_[0], ga_[1], (shared.get("out") or (0.0, 0.0, 0.0))[1] > 0.5, shared["brake"] >= 0.05) >= args.optimum_slide_time:
                                opt_["nlow"][sec_] = 10
                                opt_["sliding"] = True      # this loop, for the ceiling (--optimum-approach)
                        elif g2_ < 0.5 and shared["brake"] < 0.05:
                            opt_["nlow"][sec_] += 1
                        fl_ = True
                        if args.optimum_learn_light > 0.0 and tel.get("wheels"):      # K23
                            ld_ = max(tel["wheels"][0]["load"], 0.0) + max(tel["wheels"][1]["load"], 0.0)
                            lt_ = max(0.0, min(now - opt_.get("ld_t", now), 0.1))
                            opt_["ld_t"] = now
                            opt_["ld_ref"] = opt_.get("ld_ref", ld_) + (ld_ - opt_.get("ld_ref", ld_)) * lt_ / 3.0
                            fl_ = ld_ >= args.optimum_learn_light * opt_["ld_ref"]
                        if args.optimum_learn_sustained > 0.0 and tel.get("wheels"):      # plan L K32
                            if "sus" not in opt_:
                                opt_["sus"] = olo_.SustainedGrip(len(opt_["f"]), drive=args.optimum_sustained_drive)
                                opt_["sus"].HIGH, opt_["sus"].STEP = args.optimum_learn_high, args.optimum_learn_step      # plan 12 section 59.2
                            opt_["sus"].step(now, sec_, tel["wheels"], tel["accel"][0], (shared.get("out") or (0.0, 0.0, 0.0))[1] > 0.5, max((shared.get("out") or (0.0, 0.0, 0.0))[2], shared.get("pos", (0.0, 0.0, 0.0))[2]) > 0.05)      # the pedals this model sent last, and the brake still applied
                        if args.optimum_grip_plan > 0.0 and fl_ and tel.get("wheels") and abs(tel["accel"][0]) > 8.0:      # plan J: lowest loaded-front grip this lap per section
                            _w = tel["wheels"]
                            gf_ = sum(_w[i_]["grip"] * max(_w[i_]["load"], 0.0) for i_ in (0, 1)) / max(_w[0]["load"] + _w[1]["load"], 1.0)
                            gl_ = opt_.setdefault("gmin", np_.full(len(opt_["f"]), np_.nan))
                            gl_[sec_] = gf_ if np_.isnan(gl_[sec_]) else min(gl_[sec_], gf_)
                        if olo_.off_line(oi_["e"], oi_["delta_ff"], oi_["i"], opt_.get("sides"), args.optimum_learn_err, args.optimum_learn_err_room, args.optimum_learn_err_outside) or (opt_["nlow"][sec_] >= 10 and not args.optimum_learn_no_slide):      # a real excursion: off the path, or a sustained axle slide (10 loops, about 0.2 s) lowers the section (5.1b: the governor at 0.6 fires in ordinary limit cornering)
                            opt_["bad"][sec_] = True
                        elif opt_.get("cap", 999.0) < speed:      # a governor lift holds the section
                            opt_["hold"][sec_] = True
                        if args.optimum_learn_skip_off and tel["lap"] - start_lap >= 1:
                            up2_ = opt_.setdefault("upset", {"l": olo_.UpsetLap(), "lim": 0, "rec": rec["n"]})
                            n2_ = len([1 for e_ in limit_events if e_["seconds"] >= 0.06])
                            if n2_ > up2_["lim"] or rec["n"] > up2_["rec"]:
                                up2_["l"].trouble(sec_)
                            up2_["lim"], up2_["rec"] = n2_, rec["n"]
                        frozen_ = bool(args.optimum_event_load) or args.optimum_learn_laps > 0 and tel["lap"] - start_lap > args.optimum_learn_laps      # the trial: the learned factors are fixed
                        if args.optimum_learn_line > 0.0 and not frozen_ and abs(oi_["e"]) < 3.0:      # plan K K11: lateral error per 10 m bin
                            P_ = opt_["trk"].p
                            nb_ = max(1, int(round(10.0 / P_.ds)))
                            le_ = opt_.setdefault("le", np_.zeros((len(P_.X) // nb_ + 1, 2)))
                            le_[oi_["i"] // nb_] += (oi_["e"], 1.0)
                        if args.optimum_env_plan > 0.0 and not frozen_ and tel["lap"] - start_lap >= 2 and speed > 15.0:      # plan L: the envelope from this session's learning laps
                            ev_ = opt_.setdefault("env", {"lat": {}, "brk": {}})
                            bn_ = int(speed // 5.0)
                            al_ = -tel["accel"][2]
                            if abs(al_) < 2.0:
                                ev_["lat"].setdefault(bn_, []).append(abs(tel["accel"][0]))
                            elif al_ < -2.0 and shared["brake"] > 0.3:
                                ev_["brk"].setdefault(bn_, []).append(-al_)
                        if args.optimum_learn_scale > 0.0:      # plan K: a lower plan while learning
                            opt_["lon"].scale = 1.0 if frozen_ else args.optimum_learn_scale
                        if opt_["lap"] is not None and tel["lap"] != opt_["lap"] and frozen_ and not opt_.get("froze"):
                            opt_["froze"] = True
                            if args.optimum_learn_line > 0.0 and "le" in opt_:      # plan K K11: move the path to the learned line
                                P_ = opt_["trk"].p
                                nb_ = max(1, int(round(10.0 / P_.ds)))
                                le_ = opt_["le"]
                                m_ = np_.where(le_[:, 1] > 0, le_[:, 0] / np_.maximum(le_[:, 1], 1.0), 0.0)
                                m_ = np_.convolve(np_.r_[m_[-3:], m_, m_[:3]], np_.ones(7) / 7.0, mode="same")[3:-3]
                                m_ = np_.clip(m_, -args.optimum_learn_line, args.optimum_learn_line)
                                sh_ = m_[np_.arange(len(P_.X)) // nb_]
                                opt_["trk"].p = otk_.Path(P_.X + sh_ * np_.cos(P_.psi), P_.Y - sh_ * np_.sin(P_.psi))
                                live_event("OPTIMUM", now - t0, x, z, speed, "learned line: |shift| mean %.2f m, max %.2f m" % (float(np_.abs(sh_).mean()), float(np_.abs(sh_).max())))
                            live_event("OPTIMUM", now - t0, x, z, speed, "trial: factors fixed " + " ".join("%.2f" % f_ for f_ in opt_["f"]))
                            if args.optimum_event_save:
                                rc_ = opt_.get("rcap")
                                rx_ = None
                                if args.optimum_rear_cap > 0.0 and rc_ is not None and rc_["cap"].rear is not None:      # plan M M3
                                    tot_ = rc_["nr"] + rc_["nf"]
                                    rx_ = {"mu": round(float(rc_["cap"].rear), 5), "share": [round(float(r_ / t_), 3) if t_ >= 30 else 0.0 for r_, t_ in zip(rc_["nr"], tot_)]}
                                if "fcap" in opt_:      # --optimum-learn-off-cap; no reading for a held section, so --optimum-finish does not raise it
                                    opt_["f"] = np_.minimum(opt_["f"], opt_["fcap"])
                                    for q_ in opt_.get("sgrip", []):
                                        q_[np_.isfinite(opt_["fcap"])] = np_.nan
                                oem_.save(runs_ / args.optimum_event_save, oem_.key(Path(args.aiw).stem, args.car_key, args), opt_["f"], args.optimum_learn_laps, rear=rx_, grip=[float(np_.mean(q_[np_.isfinite(q_)])) if np_.isfinite(q_).any() else float("nan") for q_ in np_.array(opt_["sgrip"][-3:]).T] if opt_.get("sgrip") else None)
                                if "appr" in opt_:
                                    oem_.add_approach(runs_ / args.optimum_event_save, opt_["appr"].c, opt_["appr"].demonstrated())
                                    live_event("OPTIMUM", now - t0, x, z, speed, "approach state: " + json.dumps(opt_["appr"].state(), separators=(",", ":")))      # the memory ends with the event; the log stays
                                if "lf" in opt_:
                                    oem_.add_line(runs_ / args.optimum_event_save, opt_["lf"].sh)
                                print("event memory: saved to %s" % args.optimum_event_save, flush=True)
                            if args.optimum_env_plan > 0.0 and "env" in opt_:      # plan L: the plan from the measured envelope
                                ev_ = opt_["env"]
                                def env_pct_(d_, mn_):
                                    ks_ = sorted(k_ for k_ in d_ if len(d_[k_]) >= mn_)
                                    return np_.array([5.0 * k_ + 2.5 for k_ in ks_]), np_.array([float(np_.percentile(d_[k_], args.optimum_env_plan)) for k_ in ks_])
                                lv_, la_ = env_pct_(ev_["lat"], 30)
                                bv_, ba_ = env_pct_(ev_["brk"], 30)
                                if len(lv_) >= 3 and len(bv_) >= 3:
                                    G_ = opt_["lon"]
                                    ev_v_ = np_.arange(2.5, 100.0, 5.0)
                                    G_.v = olo_.env_plan(G_.s, opt_["kappa"], ev_v_, np_.interp(ev_v_, lv_, la_), np_.interp(ev_v_, bv_, ba_)) / max(G_.scale, 1e-3)
                                    live_event("OPTIMUM", now - t0, x, z, speed, "envelope plan: lateral " + " ".join("%.0f:%.1f" % q_ for q_ in zip(lv_, la_)) + " braking " + " ".join("%.0f:%.1f" % q_ for q_ in zip(bv_, ba_)))
                                else:
                                    live_event("OPTIMUM", now - t0, x, z, speed, "envelope plan: too few samples, plan kept")
                        if opt_.get("trial") is not None and tel["lap"] != opt_["lap"]:      # plan L K39: this lap's line, changed on the straight
                            X_, Y_, tf_, tg_ = opt_["trial"].lap(tel["lap"] - start_lap)
                            opt_["trk"].p = otk_.Path(X_, Y_)
                            if not opt_["trial"].three:
                                opt_["vbase"] = opt_["vtrial"] * tf_
                            live_event("OPTIMUM", now - t0, x, z, speed, "line trial: seed %d lap %d pattern %s" % (args.optimum_line_trial, tel["lap"] - start_lap, "".join("+" if g_ > 0 else "-" if g_ < 0 else "0" for g_ in tg_)))
                        if opt_.get("stest") is not None and tel["lap"] != opt_["lap"]:      # practice's speed test: judge the lap ended, set the lap begun
                            st6_, n_ = opt_["stest"], tel["lap"] - start_lap
                            t_, was_, now_ = st6_["t"], n_ - 1 - st6_["first"], n_ - st6_["first"]
                            if opt_["lap"] is not None and 0 <= was_ < ost_.LAPS:
                                t_.lap_end(was_)
                                if was_ == ost_.LAPS - 1:
                                    trim_ = t_.trim()
                                    kept_ = oem_.add_trim(runs_ / (args.optimum_event_save or args.optimum_event_load), trim_)      # after practice: into the memory the attempts load
                                    live_event("OPTIMUM", now - t0, x, z, speed, "speed test: kept " + " ".join("%.3f" % q_ for q_ in trim_) + ("" if kept_ else " (not saved: no event memory)"))
                            else:
                                t_.lap_drop()
                            g_ = t_.levels_for(now_) if 0 <= now_ < ost_.LAPS else np_.zeros(t_.n, int)
                            st6_["k"] = now_
                            opt_["lon"].set_probe(olt_.speed_shape(st6_["rid"], t_.shift(now_), 1.0, st6_["ds"]))
                            if 0 <= now_ < ost_.LAPS:
                                live_event("OPTIMUM", now - t0, x, z, speed, "speed test: lap %d pattern %s" % (n_, "".join("+" if q_ > 0 else "-" if q_ < 0 else "0" for q_ in g_)))
                        if opt_.get("sprobe") is not None and tel["lap"] != opt_["lap"]:      # this lap's speeds, changed on the straight
                            st5_, n_ = opt_["sprobe"], tel["lap"] - start_lap
                            g_ = olt_.levels(args.optimum_speed_probe[0], n_, st5_["n"]) if n_ >= 3 else np_.zeros(st5_["n"])
                            opt_["lon"].set_probe(olt_.speed_shape(st5_["rid"], g_, args.optimum_speed_probe[1], float(opt_["lon"].s[1] - opt_["lon"].s[0])))
                            live_event("OPTIMUM", now - t0, x, z, speed, "speed probe: seed %d lap %d pattern %s" % (args.optimum_speed_probe[0], n_, "".join("+" if q_ > 0 else "-" if q_ < 0 else "0" for q_ in g_)))
                        if opt_.get("strial") is not None and tel["lap"] != opt_["lap"] and args.optimum_learn_laps > 0 and tel["lap"] - start_lap > args.optimum_learn_laps:      # plan M speed trial: this lap's pattern
                            st2_ = opt_["strial"]
                            k_ = tel["lap"] - start_lap - args.optimum_learn_laps - 1
                            if "fix" in st2_:
                                on_ = (k_ + int(args.optimum_speed_pattern[2])) % 2 == 0
                                g_, amp_ = st2_["fix"] if on_ else 0.0 * st2_["fix"], float(args.optimum_speed_pattern[1])
                            else:
                                g_, amp_ = olt_.speed_signs(args.optimum_speed_trial[0], k_, st2_["n"]), args.optimum_speed_trial[1]
                            opt_["vbase"] = st2_["v0"] * olt_.speed_shape(st2_["rid"], g_, amp_, float(opt_["s"][1] - opt_["s"][0]))
                            opt_["lon"].v = opt_["vbase"] * olo_.section_factors(opt_["s"], opt_["f"], args.optimum_factor_blend)
                            live_event("OPTIMUM", now - t0, x, z, speed, "speed trial: lap %d k %d pattern %s" % (tel["lap"] - start_lap, k_, "".join("+" if q_ > 0 else "-" if q_ < 0 else "0" for q_ in g_)))
                        if opt_.get("tlearn") is not None:      # plan M time learner: region times every loop, the next lap's speeds at the line
                            st3_ = opt_["tlearn"]
                            tl_ = st3_["l"]
                            from_ = args.optimum_time_learn_from or args.optimum_learn_laps
                            if args.optimum_cold_scale and tel.get("wheels"):
                                rear_ = sum(sum(w_["temps"]) / 3.0 for w_ in tel["wheels"][2:4]) / 2.0
                                if args.optimum_event_save and otl_.note_tyre(st3_, tel["lap"] - start_lap, from_, rear_, opt_["lap"] is not None and tel["lap"] != opt_["lap"]):
                                    oem_.add_tyre(runs_ / args.optimum_event_save, st3_["cold"], st3_["ref"])      # practice: what the learned speeds were learned on
                                wm_ = opt_.get("warm")
                                if wm_ is not None and now - wm_["t"] >= 0.5:
                                    wm_["t"] = now
                                    w_now = otl_.warmth(rear_, wm_["cold"], wm_["ref"])
                                    if wm_["w"] is None or abs(w_now - wm_["w"]) >= 0.1 or (w_now in (0.0, 1.0) and w_now != wm_["w"]):
                                        wm_["w"] = w_now
                                        opt_["vbase"] = st3_["v0"] * tl_.shape(st3_["rid"], otl_.warm_scaled(tl_.m, w_now), wm_["ds"])
                                        if "f0" in opt_:      # --optimum-cold-factors: folded into the base, so that later factor changes keep it
                                            cf_ = olo_.section_factors(opt_["s"], otl_.warm_scaled(opt_["f0"], w_now), args.optimum_factor_blend) / olo_.section_factors(opt_["s"], opt_["f0"], args.optimum_factor_blend)
                                            opt_["vbase"] = opt_["vbase"] * cf_
                                        opt_["lon"].v = opt_["vbase"] * olo_.section_factors(opt_["s"], opt_["f"], args.optimum_factor_blend)
                                        live_event("OPTIMUM", now - t0, x, z, speed, "cold scale: %.2f of the learned increases (rear tyres %.0f C)" % (w_now, rear_ - 273.15))
                            if opt_["lap"] is not None and tel["lap"] != opt_["lap"] and not args.optimum_event_load and from_ > 0 and tel["lap"] - start_lap > from_:
                                k_ = tel["lap"] - start_lap - from_ - 1
                                st3_["k"] = k_
                                open_ = (tl_.up.copy(), tl_.down.copy())
                                held_ = opt_["hb"].take_corners() if "hb" in opt_ else None
                                if opt_.get("stest") is not None and 0 <= tel["lap"] - start_lap - 1 - opt_["stest"]["first"] < ost_.LAPS:
                                    held_ = np_.ones(tl_.n, bool)      # a speed-test lap asked other speeds: it teaches the time learner nothing
                                off_ = opt_["hb"].corners_in(np_.isfinite(opt_["fcap"])) if "hb" in opt_ and "fcap" in opt_ else None
                                if k_ > 0:
                                    e_ = tl_.lap_end(k_ - 1, held_, off_)
                                else:
                                    e_ = None
                                    tl_.reset_lap()
                                for j_ in np_.flatnonzero((open_[0] & ~tl_.up) | (open_[1] & ~tl_.down)):
                                    live_event("OPTIMUM", now - t0, x, z, speed, "time learner: corner %d of %d slid on the %s side, stepped back and closed; multiplier %.2f" % (j_ + 1, tl_.n, "faster" if open_[0][j_] and not tl_.up[j_] else "slower", tl_.m[j_]))
                                if e_ is None and args.optimum_event_save and k_ > 0:
                                    oem_.add_time(runs_ / args.optimum_event_save, tl_.m, st3_["pairs"], tl_.hist, tl_.up)
                                if e_ is not None:
                                    st3_["pairs"] += 1
                                    live_event("OPTIMUM", now - t0, x, z, speed, "time learner: pair %d, cost of the faster speed " % st3_["pairs"] + " ".join("-" if np_.isnan(q_) else "%+.3f" % q_ for q_ in e_) + "; multipliers " + " ".join("%.2f" % q_ for q_ in tl_.m))
                                    if args.optimum_event_save:
                                        oem_.add_time(runs_ / args.optimum_event_save, tl_.m, st3_["pairs"], tl_.hist, tl_.up)
                                opt_["vbase"] = st3_["v0"] * tl_.factor(st3_["rid"], k_, float(opt_["s"][1] - opt_["s"][0]))
                                if k_ % 2 == 0 or "f" not in st3_:      # the section factors hold for both laps of a pair: their rise would not cancel with a fixed pattern
                                    st3_["f"] = np_.array(opt_["f"], float)
                                opt_["lon"].v = opt_["vbase"] * olo_.section_factors(opt_["s"], st3_["f"], args.optimum_factor_blend)
                                live_event("OPTIMUM", now - t0, x, z, speed, "time learner: lap %d k %d speeds %s x %s" % (tel["lap"] - start_lap, k_, "".join("+" if q_ > 0 else "-" if q_ < 0 else "0" for q_ in tl_.probe(k_)), " ".join("%.3f" % q_ for q_ in tl_.multipliers(k_))))
                            elif opt_["lap"] is not None and tel["lap"] != opt_["lap"]:
                                tl_.reset_lap()
                                if opt_.get("talt") is not None:      # --optimum-time-alt: this lap's plan, set at the line
                                    arm_ = (0, 1, 1, 0)[(tel["lap"] - start_lap - 2) % 4] ^ (args.optimum_time_seed % 2)      # ABBA over laps 2 to 5: a steady drift cancels
                                    opt_["vbase"] = opt_["talt"]["v"][arm_]
                                    opt_["lon"].v = opt_["vbase"] * olo_.section_factors(opt_["s"], opt_["f"], args.optimum_factor_blend)
                                    live_event("OPTIMUM", now - t0, x, z, speed, "time alt: lap %d arm %s x %s" % (tel["lap"] - start_lap, "AB"[arm_], " ".join("%.3f" % q_ for q_ in (opt_["talt"]["m"] if arm_ else tl_.m))))
                            tl_.tick(float(oi_["s"]), now, math.degrees(math.atan2(tel["vel"][0], -tel["vel"][2])) if speed > 10.0 else 0.0)
                        if opt_.get("fac") is not None and tel["lap"] != opt_["lap"]:      # plan M factorial: this lap's cell, set on the straight
                            fc_ = opt_["fac"]["cellf"](tel["lap"] - start_lap, args.optimum_learn_laps)
                            fa_ = opt_["fac"]
                            fa_["cell"] = fc_
                            opt_["trk"].p = fa_["P1"] if fc_ in ("B", "D") else fa_["P0"]
                            opt_["vbase"] = fa_["v0"] * (fa_["sh"] if fc_ in ("C", "D") else 1.0)
                            opt_["lon"].v = opt_["vbase"] * olo_.section_factors(opt_["s"], opt_["f"], args.optimum_factor_blend)
                            live_event("OPTIMUM", now - t0, x, z, speed, "factorial: lap %d cell %s" % (tel["lap"] - start_lap, fc_ or "learning"))
                        if args.optimum_learn_time > 0.0 and not frozen_:      # plan M: section entry times of this lap
                            st_ = opt_.setdefault("st", {})
                            if opt_.get("st_lap") != tel["lap"]:
                                opt_["st_lap"] = tel["lap"]
                                opt_["st_prev"] = st_.copy()
                                st_.clear()
                            if sec_ <= 1 or sec_ - 1 in st_:      # in order from the line (the first loops of a lap can still read the last section)
                                st_.setdefault(sec_, now)
                        if opt_["lap"] is not None and tel["lap"] != opt_["lap"] and not frozen_:      # a lap ended: +2 % where settled, -3 % where not
                            was_ = np_.array(opt_["f"], float)      # the factors this lap was driven with, and where the plan was held back
                            hb_ = opt_["hb"].take_sections(len(was_)) if "hb" in opt_ else np_.zeros(len(was_), bool)
                            hr_ = opt_["hbs"].take_sections(len(was_)) if "hbs" in opt_ else hb_      # where nothing may be raised (--optimum-holdback-release: not for the ceiling)
                            nr_ = hr_ | (np_.isfinite(opt_["fcap"]) if "fcap" in opt_ else False)      # and where nothing may rise
                            if args.optimum_learn_time > 0.0:      # plan M: the factors the finished lap was driven on
                                lt_ = opt_.setdefault("lt", {"drv": opt_["f"].copy(), "pdrv": None, "ptimes": None, "blk": np_.zeros(len(opt_["f"]))})
                                sp_ = opt_.get("st_prev", {})
                                n_ = len(opt_["f"])
                                tm_ = np_.array([sp_[j_ + 1] - sp_[j_] if j_ in sp_ and j_ + 1 in sp_ else np_.nan for j_ in range(n_ - 1)])
                                if lt_["ptimes"] is not None and lt_["pdrv"] is not None and tel["lap"] - start_lap >= 3:
                                    for j_ in range(n_ - 2):
                                        dt_ = tm_[j_] + tm_[j_ + 1] - lt_["ptimes"][j_] - lt_["ptimes"][j_ + 1]
                                        if lt_["drv"][j_] > lt_["pdrv"][j_] + 1e-6 and dt_ > args.optimum_learn_time:
                                            lt_["blk"][j_] = lt_["pdrv"][j_]
                                            live_event("OPTIMUM", now - t0, x, z, speed, "elapsed-time check: section %d raised %.3f -> %.3f cost %+.3f s over it and the next: undone, held" % (250 * j_, lt_["pdrv"][j_], lt_["drv"][j_], dt_))
                                lt_["ptimes"], lt_["pdrv"] = tm_, lt_["drv"].copy()
                            if args.optimum_learn_ease > 0.0:      # plan M: a section whose ease cuts rise above its own early-lap level is unsettled (the 2625 m weave on laps 10-11: 0.22-0.44 of the loops against 0.14-0.17)
                                esh_ = opt_["nease"] / np_.maximum(opt_["ntot"], 1.0)
                                lk_ = tel["lap"] - start_lap - 1      # the lap that just ended
                                if 2 <= lk_ <= 4:
                                    opt_["ease_hist"].append(esh_.copy())
                                elif lk_ >= 5 and opt_["ease_hist"]:
                                    eb_ = np_.mean(np_.array(opt_["ease_hist"]), axis=0)
                                    hi_ = (esh_ > np_.maximum(0.25, args.optimum_learn_ease * eb_)) & (opt_["ntot"] > 50)
                                    if hi_.any():
                                        opt_["bad"] |= hi_
                                        live_event("OPTIMUM", now - t0, x, z, speed, "ease cuts above the early laps in sections " + " ".join("%d (%.2f vs %.2f)" % (250 * i_, esh_[i_], eb_[i_]) for i_ in np_.flatnonzero(hi_)))
                                opt_["nease"][:] = 0.0
                            up_ = ~opt_["hold"] if args.optimum_learn_part <= 0.0 else (~opt_["hold"]) & (opt_["npart"] > args.optimum_learn_part * np_.maximum(opt_["ntot"], 1.0))      # --optimum-learn-part: raise only where the throttle was partial (5.19: the reserve is in part-throttle sections)
                            opt_["f"] = np_.clip(np_.where(opt_["bad"], opt_["f"] * 0.97, np_.where(up_, opt_["f"] * (1.0 + args.optimum_learn_up), opt_["f"])), 0.9, args.optimum_learn_high)
                            skip_ = opt_["upset"]["l"].lap_end(len(opt_["f"])) if "upset" in opt_ else None
                            if skip_ is not None and args.optimum_grip_plan > 0.0 and "gain" in opt_:      # --optimum-learn-skip-off
                                opt_["f"] = opt_["gain"].learn(olo_.grip_factors(np_.nanmean(np_.array(opt_["gacc"]), axis=0), args.optimum_grip_plan, args.optimum_grip_target, args.optimum_learn_unloaded), skip_, lambda b_: b_, hold=nr_)
                                opt_["sus"].clear()
                                opt_["gmin"] = np_.full(len(opt_["f"]), np_.nan)
                                live_event("OPTIMUM", now - t0, x, z, speed, "lap with or after an off-track: nothing learned, cut in sections " + (" ".join("%d" % (250 * i_) for i_ in np_.flatnonzero(skip_)) or "none"))
                            elif args.optimum_grip_plan > 0.0 and tel["lap"] - start_lap >= 2:      # plan J: factors from the mean of the flying laps' spare front grip (the out lap is cold)
                                gl_ = opt_.get("gmin", np_.full(len(opt_["f"]), np_.nan))
                                acc_ = opt_.setdefault("gacc", [])
                                acc_.append(np_.where(hb_, np_.nan, gl_))      # a section held back reads as spare grip: no evidence
                                gm_ = np_.nanmean(np_.array(acc_), axis=0) if len(acc_) else gl_
                                opt_["f"] = olo_.grip_factors(gm_, args.optimum_grip_plan, args.optimum_grip_target, args.optimum_learn_unloaded)
                                if args.optimum_learn_sustained > 0.0 and "sus" in opt_:      # plan L K32: from the first flying lap's factors on, small steps on the sustained grip of both axles
                                    L_ = opt_["lon"]
                                    cs_ = np_.zeros(len(opt_["f"]), bool)      # the corner minimums of the plan this lap was driven on
                                    cs_[[min(int(L_.s[i_] // 250.0), len(cs_) - 1) for i_ in L_._minima()]] = True
                                    opt_["sus"].corner = cs_
                                    if "gain" not in opt_:
                                        opt_["gain"] = olo_.LearnedGain(len(opt_["f"]))
                                    low_ = []

                                    def sus_(f_):
                                        out_, g_ = opt_["sus"].learn(f_, args.optimum_learn_sustained, args.optimum_sustained_target, args.optimum_sustained_low)
                                        low_[:] = list(g_)
                                        return out_
                                    opt_["f"] = opt_["gain"].learn(opt_["f"], opt_["bad"], sus_, hold=nr_)
                                    if opt_["bad"].any():
                                        live_event("OPTIMUM", now - t0, x, z, speed, "incident cut in sections " + " ".join("%d" % (250 * i_) for i_ in np_.flatnonzero(opt_["bad"])))
                                    live_event("OPTIMUM", now - t0, x, z, speed, "sustained grip " + " ".join("-" if np_.isnan(g_) else "%.2f" % g_ for g_ in low_))
                                    if len(low_) == len(cs_):
                                        opt_.setdefault("sgrip", []).append(np_.where(cs_ & ~hb_, np_.array(low_, float), np_.nan))      # recorded for --optimum-finish; nothing here drives by it
                                opt_["gmin"] = np_.full(len(opt_["f"]), np_.nan)
                                live_event("OPTIMUM", now - t0, x, z, speed, "grip plan: front grip " + " ".join("-" if np_.isnan(g_) else "%.2f" % g_ for g_ in gm_))
                            elif args.optimum_grip_plan > 0.0:
                                opt_["f"] = np_.ones(len(opt_["f"]))
                                if "sus" in opt_:      # K32: the out lap is cold
                                    opt_["sus"].clear()
                                opt_["gmin"] = np_.full(len(opt_["f"]), np_.nan)
                            if args.optimum_learn_time > 0.0 and "lt" in opt_:      # plan M: held sections keep the value before the costly raise
                                bk_ = opt_["lt"]["blk"]
                                opt_["f"] = np_.where(bk_ > 0.0, np_.minimum(opt_["f"], bk_), opt_["f"])
                                opt_["lt"]["drv"] = opt_["f"].copy()
                            if "fcap" in opt_:      # --optimum-learn-off-cap
                                opt_["f"] = np_.minimum(opt_["f"], opt_["fcap"])
                            if hr_.any():      # nothing raised where the plan was held back
                                opt_["f"] = ohb_.settle(opt_["f"], was_, hr_)
                                live_event("OPTIMUM", now - t0, x, z, speed, "held back, not raised: sections " + " ".join("%d" % (250 * i_) for i_ in np_.flatnonzero(hr_)))
                            if "hbs" in opt_ and (hb_ & ~hr_).any():
                                live_event("OPTIMUM", now - t0, x, z, speed, "under the ceiling, free to rise: sections " + " ".join("%d" % (250 * i_) for i_ in np_.flatnonzero(hb_ & ~hr_)))
                            drive_ = opt_["f"]
                            if args.optimum_time_hold and opt_.get("tlearn") is not None and "k" in opt_["tlearn"]:      # plan M: the pair keeps the factors of its start
                                st4_ = opt_["tlearn"]
                                if st4_["k"] % 2 == 0 or "held" not in st4_:
                                    st4_["held"] = np_.array(opt_["f"], float)
                                else:
                                    new_ = otl_.held_factors(st4_["held"], opt_["f"], opt_["bad"])
                                    hit_ = st4_["l"].void(st4_["rid"], *(olo_.section_factors(opt_["s"], q_, args.optimum_factor_blend) for q_ in (st4_["held"], new_)))
                                    st4_["held"] = new_
                                    if len(hit_):
                                        live_event("OPTIMUM", now - t0, x, z, speed, "time learner: incident cut within a pair, not timed: corners " + " ".join("%d" % (q_ + 1) for q_ in hit_))
                                drive_ = st4_["held"]
                                live_event("OPTIMUM", now - t0, x, z, speed, "held factors k %d " % st4_["k"] + " ".join("%.4f" % q_ for q_ in drive_))
                            opt_["npart"][:] = 0.0
                            opt_["ntot"][:] = 0.0
                            opt_["bad"][:] = False
                            opt_["hold"][:] = False
                            opt_["nlow"][:] = 0
                            opt_["lon"].v = opt_["vbase"] * olo_.section_factors(opt_["s"], drive_, args.optimum_factor_blend)
                            if args.optimum_gear_cache_refresh:      # plan M item 7: the gear-ahead minima, plan copy and gear-stay cache were filled once from the lap-1 plan; refill them from the plan just learned
                                opt_["mins"] = None
                            if args.optimum_grip_feasible and args.optimum_grip_plan > 0.0:      # plan K K2: per-corner factors, braking-feasible plan
                                G_ = opt_["lon"]
                                G_.v = olo_.feasible(G_.s, opt_["vbase"] * olo_.corner_factors(G_.s, opt_["vbase"], opt_["f"]), args.optimum_brake_decel or 10.5, None, opt_["kappa"], args.optimum_lat_max or 24.0, forward=False)
                            if args.optimum_grip_rebrake and args.optimum_brake_decel > 0.0:      # plan J: braking zones follow the factored corner speeds
                                G_ = opt_["lon"]
                                G_.v = olo_.later_braking(G_.s, G_.v, args.optimum_brake_decel, lambda u_: float(np_.interp(u_, G_.gv, G_.drive)), kappa=opt_.get("kappa"), lat_max=args.optimum_lat_max, min_gain=args.optimum_brake_min_gain)
                            live_event("OPTIMUM", now - t0, x, z, speed, "learned factors " + " ".join("%.4f" % f_ for f_ in opt_["f"]))
                        opt_["lap"] = tel["lap"]
                    if "hb" in opt_ and opt_.get("s_now") is not None and chain is track.main:      # the learners' plan against the speed finally asked
                        L_ = opt_["lon"]
                        i_ = opt_["hb"].index(opt_["s_now"])
                        opt_["hb"].note(opt_["s_now"], L_.raw[i_], L_.v[i_] * L_.scale, speed)
                        if "hbs" in opt_:      # the plan under the ceiling against the speed asked: only a plan scale (cold tyres) holds here
                            opt_["hbs"].note(opt_["s_now"], L_.v[i_], L_.v[i_] * L_.scale, speed)
                    if "trim" in opt_ and not opt_.get("trim_on"):
                        opt_["lon"].set_probe(opt_["trim"])
                        opt_["trim_on"] = True
                    if opt_.get("stest") is not None and opt_.get("s_now") is not None and chain is track.main:      # region times, and where a test lap slid or left
                        st6_ = opt_["stest"]
                        t_, k_ = st6_["t"], st6_.get("k", -1)
                        if tel["lap"] == opt_["lap"]:
                            t_.tick(float(opt_["s_now"]), now)
                        i_ = int(np_.searchsorted(opt_["lon"].s, opt_["s_now"] % opt_["lon"].s[-1], "right")) - 1
                        if speed > 10.0 and abs(math.degrees(math.atan2(tel["vel"][0], -tel["vel"][2]))) > 9.0:
                            t_.bad(int(st6_["rid"][max(i_, 0)]), k_)
                        for e_ in limit_events:
                            if e_["seconds"] >= 0.06 and not e_.get("tested"):
                                e_["tested"] = True
                                x_, z_, s_ = opt_["path_s"]
                                so_ = float(s_[int(np_.argmin(np_.hypot(x_ - e_["x"], z_ - e_["z"])))])
                                for q_ in (so_, (so_ - 100.0) % float(s_[-1])):      # the region it left in, and the one before near its start
                                    t_.bad(int(st6_["rid"][max(int(np_.searchsorted(s_, q_, "right")) - 1, 0)]), k_)
                    if "appr" in opt_ and opt_.get("s_now") is not None and chain is track.main:      # plan Passport: practice works up from below
                        ap_, new_ = opt_["appr"], False
                        for e_ in limit_events:
                            if e_["seconds"] >= 0.06 and not e_.get("approached"):
                                e_["approached"] = True
                                x_, z_, s_ = opt_["path_s"]
                                so_ = float(s_[int(np_.argmin(np_.hypot(x_ - e_["x"], z_ - e_["z"])))])
                                ap_.off(so_)
                                new_ = True
                                live_event("OPTIMUM", now - t0, x, z, speed, "approach: off at %.0f m, cells held from " % so_ + (" ".join("%d" % (25 * i_) for i_ in np_.flatnonzero(ap_.held)) or "none") + " m")
                        cond_ = lambda: {"rear_c": round(sum(sum(w_["temps"]) / 3.0 for w_ in tel["wheels"][2:4]) / 2.0 - 273.15, 1) if tel.get("wheels") else None, "fuel_l": _gw.fuel()}
                        wide_ = "e_now" in opt_ and olo_.off_line(opt_["e_now"], opt_["turn_now"], opt_["i_now"], opt_.get("sides"), args.optimum_learn_err, args.optimum_learn_err_room, args.optimum_learn_err_outside)
                        room_ = olo_.edge_room(opt_["e_now"], opt_["i_now"], opt_["sides"]) if "e_now" in opt_ and opt_.get("sides") is not None else None
                        grip_ = None
                        if args.optimum_approach_grip > 0.0 and tel.get("wheels") and tel["inputs"][1] < 0.05:      # front grip off the brake, weighted by wheel load
                            _w = tel["wheels"]
                            grip_ = sum(_w[i_]["grip"] * max(_w[i_]["load"], 0.0) for i_ in (0, 1)) / max(max(_w[0]["load"], 0.0) + max(_w[1]["load"], 0.0), 1.0)
                        if ap_.lift and shared.get("thr") and tel["lap"] - start_lap >= 1 and not in_lane and rec["phase"] is None:      # the slide easing's cut: stage 4 against stage 3
                            dt_ = min(max(now - opt_.get("cut_t", now), 0.0), 0.2)
                            opt_["cut_t"] = now
                            eased_ = max(shared["thr"][3] - shared["thr"][4], 0.0) * dt_ if shared["thr"][4] > -0.05 else 0.0
                            if ap_.throttle(opt_["s_now"], eased_):
                                new_ = True
                                live_event("OPTIMUM", now - t0, x, z, speed, "approach: %.2f s of throttle cut here, %.2f usual: a step back" % (ap_.cut, float(np_.median(ap_.cuts[ap_.region]))))
                        warn_, lost_, slow_ = ap_.warning, ap_.lost, ap_.slow
                        if tel["lap"] - start_lap >= 1 and not in_lane and rec["phase"] is None and ap_.sample(opt_["s_now"], speed, opt_["lon"].plan_at(opt_["s_now"]), cond_, opt_.get("sliding", False) or wide_, room_, grip_, abs(opt_["e_now"]) if "e_now" in opt_ else None, bool(wide_ and not opt_.get("sliding", False)), now - t0):
                            new_ = True
                        if ap_.released:
                            live_event("OPTIMUM", now - t0, x, z, speed, "approach: path error unchanged on slower passes: holds withdrawn at " + " ".join("%d" % (25 * i_) for i_ in ap_.released) + " m")
                            ap_.released = []
                        if ap_.warning is not warn_:
                            live_event("OPTIMUM", now - t0, x, z, speed, "approach: grip warning at %d m, front grip %.2f from %.2f: a step back, held" % (25 * ap_.warning[0], ap_.warning[2], ap_.warning[1]))
                        if ap_.lost is not lost_:
                            live_event("OPTIMUM", now - t0, x, z, speed, "approach: %d m driven at %.3f of the plan, once %.3f: the way in goes back and is held" % (25 * ap_.lost[0], ap_.lost[2], ap_.lost[1]))
                        if ap_.slow is not slow_:
                            live_event("OPTIMUM", now - t0, x, z, speed, "approach: the corner from %d m took %.2f s, best %.2f: what was asked more goes back" % ap_.slow)
                        if new_:
                            opt_["lon"].set_ceiling(ap_.ceiling())
                        if tel["lap"] != opt_.get("appr_lap"):
                            opt_["appr_lap"] = tel["lap"]
                            live_event("OPTIMUM", now - t0, x, z, speed, "approach ceilings " + " ".join("%.3f" % q_ for q_ in ap_.r))
                            live_event("OPTIMUM", now - t0, x, z, speed, "demonstrated: %d of %d cornering cells certified, %d since contradicted, %d in trouble once or more, %d held, %d short of room, %d troubles made good, %d stepped back for a throttle cut" % (int(np_.isfinite(ap_.proven).sum()), int((ap_.pairs > 0).sum()), int(ap_.contradicted.sum()), int((ap_.troubled >= 0).sum()), int(ap_.held.sum()), int(ap_.tight.sum()), ap_.redeemed, ap_.lifted))
                    if opt_.get("lon") is not None and args.optimum_cold and tel.get("wheels"):      # plan H C11: cold front tyres, a smaller plan speed
                        tf_ = sum(sum(w_["temps"]) / 3.0 for w_ in tel["wheels"][:2]) / 2.0 - 273.15
                        cf_, c0_, c1_ = args.optimum_cold
                        opt_["lon"].scale = cf_ + (1.0 - cf_) * max(0.0, min(1.0, (tf_ - c0_) / max(c1_ - c0_, 0.1)))
                    if opt_.get("lon") is not None and args.optimum_grip_scale > 0.0 and tel.get("wheels"):      # plan H H.60: live front-grip estimate over the stint
                        gs_ = opt_.setdefault("gs", {"lap": tel["lap"], "sum": 0.0, "n": 0, "base": None})
                        if abs(tel["accel"][0]) > 15.0:
                            gs_["sum"] += min(tel["wheels"][0]["grip"], tel["wheels"][1]["grip"]); gs_["n"] += 1
                        if tel["lap"] != gs_["lap"]:
                            if gs_["n"] > 50 and tel["lap"] - start_lap >= 2:      # a complete flying lap just ended (the out lap is not measured)
                                cur_ = gs_["sum"] / gs_["n"]
                                gs_["base"] = cur_ if gs_["base"] is None else max(gs_["base"], cur_) if tel["lap"] - start_lap <= 3 else gs_["base"]
                                opt_["lon"].scale = 1.0 - args.optimum_grip_scale * max(0.0, gs_["base"] - cur_)
                                live_event("OPTIMUM", now - t0, x, z, speed, "front grip %.3f (base %.3f), plan scale %.3f" % (cur_, gs_["base"], opt_["lon"].scale))
                            gs_.update(lap=tel["lap"], sum=0.0, n=0)
                    if opt_.get("lon") is not None and args.optimum_fuel_scale and tel["lap"] != opt_.get("fuel_lap"):      # plan I: plan scale from the fuel load, once a lap
                        opt_["fuel_lap"] = tel["lap"]
                        fl_ = _gw.fuel()
                        if fl_ is not None:
                            lf_, ll_, sl_ = args.optimum_fuel_scale
                            opt_["lon"].scale = 1.0 + (sl_ - 1.0) * max(0.0, min(1.0, (lf_ - fl_) / max(lf_ - ll_, 1.0)))
                            live_event("OPTIMUM", now - t0, x, z, speed, "fuel %.1f L, plan scale %.4f" % (fl_, opt_["lon"].scale))
                    if opt_.get("lon") is not None and tel["lap"] != opt_.get("int_lap"):      # plan H H.56: the pedal integral at each lap start (logged; reset with --optimum-int-reset)
                        opt_["int_lap"] = tel["lap"]
                        live_event("OPTIMUM", now - t0, x, z, speed, "pedal integral %.2f%s" % (opt_["lon"].integral, ", reset" if args.optimum_int_reset else ""))
                        if args.optimum_int_reset:
                            opt_["lon"].integral = 0.0
                    if args.optimum_lap_alt:      # plan M touch session: named options by lap
                        arm_ = LAP_ALT["alt"].apply(tel["lap"] - start_lap, args)
                        if opt_.get("planb") is not None and LAP_ALT["alt"].arm(tel["lap"] - start_lap) != opt_.get("planarm", "A"):
                            opt_["planarm"] = LAP_ALT["alt"].arm(tel["lap"] - start_lap)
                            opt_["vbase"] = opt_["vbase"] * opt_["planb"] ** (1.0 if opt_["planarm"] == "B" else -1.0)
                            opt_["lon"].v = opt_["vbase"] * olo_.section_factors(opt_["s"], opt_["f"], args.optimum_factor_blend)
                        if arm_ is not None:
                            live_event("OPTIMUM", now - t0, x, z, speed, "lap alt: lap %d arm %s %s" % (tel["lap"] - start_lap, arm_, " ".join("%s=%s" % (k_, getattr(args, k_)) for k_ in LAP_ALT["alt"].b)))
                    if opt_.get("nheld") and opt_["nheld"][0] != tel["lap"]:      # --optimum-bump-hold, at the lap change
                        live_event("OPTIMUM", now - t0, x, z, speed, "bump slides: the throttle kept on in %d loops of the last lap" % opt_.pop("nheld")[1])
                    if opt_.get("finwait") is not None and tel["lap"] - start_lap >= args.optimum_finish_from:      # --optimum-finish-from
                        opt_["f"] = opt_["f"] * opt_.pop("finwait")
                        opt_["lon"].v = opt_["vbase"] * olo_.section_factors(opt_["s"], opt_["f"], args.optimum_factor_blend)
                        live_event("OPTIMUM", now - t0, x, z, speed, "unfinished sections raised from lap %d: factors %s" % (tel["lap"] - start_lap, " ".join("%.2f" % f_ for f_ in opt_["f"])))
                    if opt_.get("wwatch") is not None and tel["lap"] - start_lap >= 2:      # --optimum-wide-back
                        ww_ = opt_["wwatch"]
                        if ww_.back is None:
                            live_event("OPTIMUM", now - t0, x, z, speed, "wide back: corners %s (wide on the warm-up lap for %s s)" % (" ".join(str(j_ + 1) for j_ in np_.flatnonzero(ww_.close())) or "none", " ".join("%.2f" % q_ for q_ in ww_.t)))
                        if args.optimum_wide_back != opt_.get("wback", 0.0):
                            st5_, ds5_ = opt_["tlearn"], float(opt_["s"][1] - opt_["s"][0])
                            opt_["vbase"] = opt_["vbase"] * st5_["l"].shape(st5_["rid"], ww_.factor(args.optimum_wide_back), ds5_) / st5_["l"].shape(st5_["rid"], ww_.factor(opt_.get("wback", 0.0)), ds5_)
                            opt_["wback"] = args.optimum_wide_back
                            opt_["lon"].v = opt_["vbase"] * olo_.section_factors(opt_["s"], opt_["f"], args.optimum_factor_blend)
                    if opt_.get("lon") is not None and args.optimum_brake_from_lap > 0:      # plan H E2: the braking work only from this flying lap (lap 1 on the base law)
                        on_ = tel["lap"] - start_lap >= args.optimum_brake_from_lap and (not args.optimum_brake_alternate or (args.optimum_ab_pattern[(tel["lap"] - start_lap - args.optimum_brake_from_lap) % len(args.optimum_ab_pattern)] == "B" if args.optimum_ab_pattern else (tel["lap"] - start_lap - args.optimum_brake_from_lap) % 2 == 0))      # --optimum-brake-alternate: within-session A/B
                        if on_ != opt_.get("brk_on", None):
                            opt_["brk_on"] = on_
                            L_ = opt_["lon"]
                            keep_ = args.optimum_ab_keep_plan or on_      # revision 9: --optimum-ab-keep-plan = both arms keep the accepted plan and braking settings (only the alt arguments differ)
                            L_.brake_map, L_.guard_envelope = (args.optimum_brake_map, args.optimum_brake_envelope) if keep_ else (False, False)
                            L_.guard_decel = args.optimum_brake_guard if keep_ else 0.0
                            L_.v = opt_["v_brk"] if keep_ else opt_["v_plain"]
                            for na_, va_ in (a_.split("=", 1) for a_ in args.optimum_alt_arg):      # plan H: any argument by within-session A/B
                                k_ = na_.strip().lstrip("-").replace("-", "_")
                                opt_.setdefault("alt0", {}).setdefault(k_, getattr(args, k_))
                                t_ = type(opt_["alt0"][k_])      # revision 9: bool("False") is True; parse booleans by their text
                                setattr(args, k_, ((va_.strip().lower() in ("1", "true", "on", "yes")) if t_ is bool else t_(va_)) if on_ else opt_["alt0"][k_])
                            if args.optimum_ab_keep_plan:      # H.108: with keep-plan the brake map follows the (possibly alternated) argument, applied after the alt arguments
                                L_.brake_map = bool(args.optimum_brake_map)
                            if args.optimum_alt_slip > 0.0:      # plan H D14 by A/B: the slip governor's threshold on the "on" laps only
                                opt_.setdefault("slip0", args.optimum_slip)
                                args.optimum_slip = args.optimum_alt_slip if on_ else opt_["slip0"]
                            if args.optimum_alt_scale > 0.0:      # plan H L1 by A/B: the plan scaled on the "on" laps only
                                L_.scale = args.optimum_alt_scale if on_ else 1.0
                            live_event("OPTIMUM", now - t0, x, z, speed, "braking work %s" % ("on" if on_ else "off"))
                    if opt_.get("lon") is not None:      # --optimum-pedals: optimum's own speed law (gtr2_driving/optimum/longitudinal.py) on the path's plan
                        ldt_ = now - opt_["lt"] if opt_.get("lt") is not None else None      # plan H F1/F4: the pedal law's measured step
                        opt_["lt"] = now
                        opt_["lon"].int_drive_only = bool(args.optimum_int_drive_only)
                        opt_["lon"].kv_drive = args.optimum_kv_drive      # H.115: alternable
                        opt_["lon"].int_brake_frac = args.optimum_int_brake_frac      # H.123
                        opt_["lon"].int_freeze_brake = bool(args.optimum_int_freeze_brake)      # H.127
                        opt_["lon"].accel_law = args.optimum_accel_law      # plan K K6
                        opt_["lon"].overlap_kappa = args.optimum_overlap_kappa      # plan K K8
                        opt_["lon"].unwind_kappa = args.optimum_unwind_kappa      # plan K K9
                        opt_["lon"].unwind_lat = args.optimum_unwind_lat      # plan K K9b
                        opt_["lon"].unwind_entry = args.optimum_unwind_entry      # plan L K15
                        opt_["lon"].pedal_blend = args.optimum_pedal_blend      # plan L K16
                        opt_["lon"].unwind_ellipse = args.optimum_unwind_ellipse      # plan L K9c
                        opt_["lon"].unwind_ahead = args.optimum_unwind_ahead      # plan L K37
                        opt_["lon"].unwind_under = args.optimum_unwind_under      # plan L K9e
                        if args.optimum_unwind_grip > 0.0 and tel.get("wheels") and tel["lap"] - start_lap >= 1:      # plan L K25
                            if opt_.get("ugrip") is None:
                                opt_["ugrip"] = olo_.UnwindGrip(args.optimum_unwind_grip, args.optimum_unwind_grip_inside)
                            out25_ = 0.0
                            if args.optimum_unwind_grip_inside > 0.0:
                                if opt_.get("ugwide") is None:
                                    opt_["ugwide"] = olo_.WideAhead(0.5)
                                out25_ = opt_["ugwide"].step(oi_["e"], oi_["delta_ff"], ldt_ or 0.0)
                            w25_ = tel["wheels"]
                            gx_ = [sum(w25_[i_]["grip"] * max(w25_[i_]["load"], 0.0) for i_ in p_) / max(sum(max(w25_[i_]["load"], 0.0) for i_ in p_), 1.0) for p_ in ((0, 1), (2, 3))]
                            opt_["lon"].unwind_share = opt_["ugrip"].step(gx_[0], gx_[1], ldt_ or 0.0, out25_)
                            if "early" in opt_ and tel["lap"] - start_lap >= 2:      # --optimum-early-throttle: the lower level until a corner takes the throttle back; not on the warm-up lap, where cold tyres are eased anyway
                                if opt_.get("ugrip_early") is None:
                                    opt_["ugrip_early"] = olo_.UnwindGrip(args.optimum_early_throttle)
                                eb_ = opt_["ugrip_early"].step(gx_[0], gx_[1], ldt_ or 0.0)
                                dt_ = min(max(ldt_ or 0.0, 0.0), 0.1)
                                th_ = shared.get("thr")
                                cut_ = max(th_[3] - th_[4], 0.0) * dt_ if th_ and th_[4] > -0.05 and not in_lane and rec["phase"] is None else 0.0
                                add_ = max(eb_ - opt_["lon"].unwind_share, 0.0) * dt_ if opt_["lon"].unwind_open else 0.0
                                gone_, newly_ = opt_["early"]["l"].step(int(opt_["early"]["rid"][int(oi_["i"])]), add_, cut_)
                                if newly_:
                                    live_event("OPTIMUM", now - t0, x, z, speed, "early throttle off in corner region %d: %.2f s added, %.2f s taken back" % newly_)
                                if not gone_:
                                    opt_["lon"].unwind_share = eb_
                        else:
                            opt_["lon"].unwind_share = 0.0
                        if args.optimum_traction > 0.0 and gearcar is not None and tel.get("wheels") and tel["lap"] - start_lap >= 1 and 1 <= tel["gear"] <= len(gearcar["gears"]):      # plan L K43
                            if opt_.get("traction") is None:
                                opt_["traction"] = olo_.Traction(args.optimum_traction)
                            L3_, u3_ = opt_["lon"], max(-tel["vel"][2], 1.0)
                            ek_ = 1.0
                            if L3_.kappa is not None:      # the share of the turn left once the pedal acts
                                ka_, kb_ = (abs(float(np_.interp(q_ % L3_.length, L3_.s, L3_.kappa, period=L3_.length))) for q_ in (oi_["s"], oi_["s"] + 0.12 * u3_))
                                ek_ = max(0.6, min(1.0, kb_ / max(ka_, 1e-4)))
                            fu_ = olo_.Traction.full_force(cargears.torque(gearcar, tel["rpm"]), gearcar["gears"][tel["gear"] - 1])
                            L3_.unwind_drive = opt_["traction"].step(tel["wheels"], -float(tel["accel"][2]), u3_, fu_, ldt_ or 0.0, ek_)
                            if args.optimum_traction_room > 0.0 and opt_.get("sides") is not None and L3_.kappa is not None:      # plan 12 section 59.3 (K47)
                                k47_ = float(np_.interp(oi_["s"] % L3_.length, L3_.s, L3_.kappa, period=L3_.length))
                                g47_ = 1.0 if k47_ >= 0.0 else -1.0      # e and kappa positive to the right: a right bend runs out to the left
                                o47_ = -oi_["e"] * g47_
                                dr47_ = (o47_ - opt_["k47"][0]) / max(ldt_ or 0.02, 0.005) if opt_.get("k47") and opt_["k47"][1] == g47_ else 0.0
                                d47_ = dr47_ if not opt_.get("k47") else 0.8 * opt_["k47"][2] + 0.2 * dr47_
                                opt_["k47"] = (o47_, g47_, d47_)
                                sd47_ = opt_["sides"][0 if g47_ > 0.0 else 1]      # the narrowest room over the half second the prediction covers
                                r47_ = float(np_.min(sd47_[np_.arange(int(oi_["i"]), int(oi_["i"]) + max(1, int(0.5 * u3_ / float(opt_["s"][1] - opt_["s"][0]))) + 1) % len(sd47_)]))
                                L3_.unwind_drive *= olo_.room_share(o47_, d47_, r47_, band=args.optimum_traction_room)
                            if args.optimum_traction_sup is not None and opt_.get("sides") is not None:      # plan 12 section 59.10 (K48)
                                if opt_.get("k48") is None:
                                    from gtr2_driving.optimum import rollout as oro_
                                    opt_["k48"] = oro_.ExitSupervisor(opt_["s"], opt_["path_xz"][0], opt_["path_xz"][1], opt_["kappa"], opt_["sides"][0], opt_["sides"][1], args.optimum_traction_sup)
                                L3_.unwind_drive = min(L3_.unwind_drive, opt_["k48"].step(now - t0, x, z, u3_, float(shared.get("duty", 0.0)), int(oi_["i"])))
                            if args.optimum_room_power is not None and L3_.kappa is not None and opt_.get("sides") is not None:      # plan L K46
                                if opt_.get("rpower") is None:
                                    opt_["rpower"] = olo_.RoomPower(args.optimum_room_power)
                                rp_ = opt_["rpower"]
                                q46_ = (oi_["s"] + u3_ * rp_.HORIZON * (np_.arange(rp_.STEPS) + 0.5) / rp_.STEPS) % L3_.length
                                c46_ = np_.interp(q46_, L3_.s, L3_.kappa, period=L3_.length)
                                g46_ = 1.0 if c46_[0] >= 0.0 else -1.0      # kappa and e are positive to the right: a right bend runs out to the left
                                if opt_.get("rp_side") != g46_:      # another bend: the drift changes its sign with the side
                                    opt_["rp_side"], rp_.prev, rp_.w = g46_, None, -rp_.w
                                r46_ = np_.interp(q46_, opt_["s"], opt_["sides"][0 if g46_ > 0.0 else 1], period=L3_.length)
                                a46_ = rp_.step(tel["wheels"][0]["load"] + tel["wheels"][1]["load"], u3_, -oi_["e"] * g46_, (c46_ * g46_).tolist(), r46_.tolist(), ldt_ or 0.0)
                                L3_.unwind_drive = min(L3_.unwind_drive, rp_.pedal(a46_, u3_, fu_))
                        else:
                            opt_["lon"].unwind_drive = 0.0
                        opt_["lon"].min_learn = args.optimum_min_learn      # plan L K12
                        opt_["lon"].brake_live = args.optimum_brake_live      # plan L K13
                        if args.optimum_brake_live > 0.0 and ldt_ is not None:
                            opt_["lon"].observe_brake(float(tel["accel"][2]), float(tel["inputs"][1]), float(tel["accel"][0]), speed, ldt_)
                            if opt_["lon"].brake_meas is not None and abs(opt_["lon"].brake_meas - opt_.get("bm_said", 0.0)) >= 0.25:
                                opt_["bm_said"] = opt_["lon"].brake_meas
                                print("brake capability: measured %.2f m/s2, in use %.2f (lap %d)" % (opt_["lon"].brake_meas, opt_["lon"].brake_top(), tel["lap"] - start_lap), flush=True)
                        opt_["lon"].a_lat = abs(float(tel["accel"][0]))      # plan L K9c: measured lateral acceleration
                        if args.optimum_unwind_room > 0.0 and opt_.get("room") is not None and oi_ and "delta_ff" in oi_:      # plan L K9d: predicted room to the outside edge over the next second
                            ti_ = oi_; u_ = max(-tel["vel"][2], 1.0); ns_ = len(opt_["s"]); ds_ = float(opt_["s"][1] - opt_["s"][0])
                            ia_ = int(ti_["i"]); ib_ = ia_ + max(1, int(u_ * 1.0 / ds_))
                            rm_ = float(np_.min(opt_["room"][np_.arange(ia_, ib_ + 1) % ns_]))
                            out_ = abs(ti_["e"]) if ti_["e"] * ti_["delta_ff"] < 0.0 else -abs(ti_["e"])      # outside of the turn positive, as the wide lift reads it
                            dr_ = 0.8 * opt_.get("k9d_dr", 0.0) + 0.2 * (out_ - opt_.get("k9d_out", out_)) / max(ldt_ or 0.02, 0.005); opt_["k9d_out"], opt_["k9d_dr"] = out_, dr_; dr_ = max(0.0, dr_)      # drift outward, smoothed over about 5 loops
                            clr_ = rm_ - out_ - dr_ * 1.0
                            opt_["lon"].unwind_room = min(1.0, max(0.0, (clr_ - 0.5) / max(args.optimum_unwind_room, 0.1)))
                        else:
                            opt_["lon"].unwind_room = 1.0
                        opt_["lon"].brake_hold = args.optimum_brake_hold      # plan K K10
                        if opt_["lon"].kappa is None:
                            opt_["lon"].kappa = opt_.get("kappa")
                        if args.optimum_tau > 0.0:      # H.133: the pedal law's preview (pedal lag), alternable
                            opt_["lon"].tau = args.optimum_tau
                            if args.optimum_tau_turn > 0.0:      # plan L K31
                                opt_["lon"].tau = olo_.turn_preview(args.optimum_tau, args.optimum_tau_turn, tel["accel"][0], args.optimum_lat_max or 22.5)
                        if args.optimum_ki > 0.0:      # H.131: the speed integral's gain (alternable)
                            opt_["lon"].ki = args.optimum_ki      # H.107: alternable
                        if args.optimum_steer_tau > 0.0:      # plan M: the steering preview
                            opt_["trk"].tau = args.optimum_steer_tau
                        opt_["trk"].wn = args.optimum_wn      # H.102: read each loop so --optimum-alt-arg can alternate the tracker bandwidth
                        opt_["lon"].ff_measured = bool(args.optimum_ff_measured)      # revision 9 (M2): read each loop so --optimum-alt-arg can alternate it
                        opt_["lon"].tau_thr = args.optimum_tau_throttle      # read each loop so --optimum-alt-arg can alternate it
                        opd_, oinfo_ = opt_["lon"].step(oi_["s"], max(-tel["vel"][2], 1.0),
                                                   *((ldt_, args.optimum_pedal_dt) if args.optimum_pedal_dt > 0 and ldt_ is not None else ()))
                        shared["optlog"] = (oi_["s"], oinfo_.get("v_plan", 0.0), oinfo_.get("ff", 0.0), oinfo_.get("fb", 0.0), opd_, opt_["lon"].integral)      # plan H D6: logged in the full log
                        stg_ = [getattr(opt_["lon"], "law", opd_), min(1.0, getattr(opt_["lon"], "unwind_cap", 1.0)), getattr(opt_["lon"], "unwind_drive", 0.0)]      # plan 12 section 58: what each throttle stage allows
                        if args.optimum_path_drive > 0.0 and stg_[1] < stg_[0] - 0.02 and opd_ < stg_[0] and opt_.get("kappa") is not None and tel["lap"] - start_lap >= 1:      # plan M brief c C1: path-dynamics drive allowance (Laurense & Gerdes 2018)
                            sg_ = 1.0 if ocmd_ >= 0.0 else -1.0
                            ec_ = (oi_["e"] + 1.3 * math.sin(oi_["dpsi"])) * sg_      # error at the centre of percussion, positive outside the line (the side the feedback steers back into the turn)
                            pec_ = opt_.get("pec"); opt_["pec"] = (now, ec_)
                            if pec_ is not None and 0.0 < now - pec_[0] < 0.2:
                                dec_ = (ec_ - pec_[1]) / (now - pec_[0])
                                opt_["decf"] = dec_ if opt_.get("decf") is None else opt_["decf"] + drivetrain.share(0.1, now - pec_[0]) * (dec_ - opt_["decf"])
                                ka_ = abs(float(np_.interp(oi_["s"] % opt_["lon"].length, opt_["s"], opt_["kappa"], period=opt_["lon"].length)))
                                du_ = -(ec_ + 0.8 * opt_["decf"]) / max(2.0 * speed * ka_, 0.05)      # the speed change that imposes wn 1 rad/s, zeta 0.4 on the path error (the paper's gains)
                                opt_["duf"] = opt_.get("duf", 0.0) + (1.0 - math.exp(-1.5 * (now - pec_[0]))) * (max(0.0, min(3.0, du_)) - opt_.get("duf", 0.0))      # speed-command filter, kf 1.5 rad/s; only the speed-up side
                                if opt_["decf"] < 0.0 and ec_ < 1.0 and opt_["duf"] > 0.0:      # converging on the line, not far outside it
                                    add_ = min(stg_[0] - opd_, args.optimum_path_drive * 2.5 * opt_["duf"] / 6.0)      # ku 2.5 rad/s on the speed error, about 6 m/s2 at full throttle in these states
                                    if add_ > 0.0:
                                        opd_ += add_
                                        opt_["npd"] = opt_.get("npd", 0) + 1
                            else:
                                opt_["decf"] = None
                        why_ = 0      # plan H (H.72): why the throttle the pedal law asked for was cut; 1 slip governor, 2 wide lift (logged as opt_why)
                        ease_ = args.optimum_ease > 0.0 and args.optimum_slip_axle > 0.0 and bool(tel.get("wheels")) and tel["lap"] - start_lap >= 1 and speed > 20.0
                        if not ease_ and opt_.get("cap", 999.0) < speed and opd_ > 0.0:      # the slip governor still lifts
                            opd_ = 0.0
                            why_ |= 1
                        if args.optimum_front_grade > args.optimum_slip and opd_ > 0.0 and tel.get("wheels") and tel["lap"] - start_lap >= args.optimum_front_grade_from:      # H.92: from this lap (H.89, H.91 slid at the hairpin on lap 2 with it on from the out-lap; the A/B sessions start it on lap 2)      # revision 9: graded front-utilisation throttle limit (1940 m corner: power-on understeer, front grip 0.39 to 0.45 at the failing throttle)
                            mlf_ = sum(w_["load"] for w_ in tel["wheels"][:4]) / 4.0
                            gf_ = [w_["grip"] for w_ in tel["wheels"][:2] if w_["load"] >= args.optimum_slip_load * mlf_]
                            gf_ = min(gf_) if gf_ else 1.0
                            if gf_ < args.optimum_front_grade:      # throttle tapers from full at the upper level to none at the governor's threshold
                                lim_ = max(0.0, (gf_ - args.optimum_slip) / (args.optimum_front_grade - args.optimum_slip))
                                if opd_ > lim_:
                                    opd_ = lim_
                                    why_ |= 4
                        wide_ = oi_["e"] * oi_["delta_ff"] < 0.0 and oi_["e"] - opt_.get("pe", oi_["e"]) > 0.0 if oi_["e"] > 0 else oi_["e"] * oi_["delta_ff"] < 0.0 and oi_["e"] - opt_.get("pe", oi_["e"]) < 0.0
                        if opt_.get("wwatch") is not None and tel["lap"] - start_lap == 1:
                            opt_["wwatch"].step(opt_["tlearn"]["rid"][int(oi_["i"])], abs(oi_["e"]) if oi_["e"] * oi_["delta_ff"] < 0.0 else -abs(oi_["e"]), args.optimum_wide, ldt_ or 0.0)
                        stg_.append(opd_)      # after the slip governor and the front grade
                        if ease_:      # K18
                            if opt_.get("ease") is None:
                                opt_["ease"] = olo_.ThrottleEase(args.optimum_slip_axle, args.optimum_ease, args.optimum_wide, back=args.optimum_ease_back, hold=args.optimum_ease_hold, repeat=args.optimum_ease_repeat)
                            outw_ = abs(oi_["e"]) if wide_ else 0.0
                            if args.optimum_wide_ahead > 0.0:      # K26
                                if opt_.get("ahead") is None:
                                    opt_["ahead"] = olo_.WideAhead(args.optimum_wide_ahead)
                                pw_ = opt_["ahead"].step(oi_["e"], oi_["delta_ff"], now - opt_.get("ahead_t", now))
                                opt_["ahead_t"] = now
                                outw_ = max(outw_, pw_) if wide_ else 0.0
                            if args.optimum_wide_room > 0.0 and opt_.get("sides") is not None:      # K45
                                if opt_.get("ahead45") is None:
                                    opt_["ahead45"] = olo_.WideAhead(0.3)
                                pw_ = opt_["ahead45"].step(oi_["e"], oi_["delta_ff"], now - opt_.get("ahead45_t", now))
                                opt_["ahead45_t"] = now
                                if outw_ > 0.0:
                                    sd_ = opt_["sides"][1 if oi_["e"] > 0.0 else 0]
                                    n45_ = max(1, int(0.5 * speed / float(opt_["s"][1] - opt_["s"][0])))
                                    outw_ = max(0.0, olo_.wide_by_room(outw_, pw_, float(np_.min(sd_[np_.arange(int(oi_["i"]), int(oi_["i"]) + n45_ + 1) % len(sd_)])), args.optimum_wide, args.optimum_wide_room))
                            sh_ = opt_["ease"].step((opt_["g_held"] if "g_held" in opt_ else opt_["axle_grip"](tel["wheels"])) if opt_.get("brk_own", 0.0) < 0.05 else 1.0, outw_, now - opt_.get("ease_t", now), opt_.get("brk_own", 0.0) < 0.05 and opt_.get("swing") is not None and (now - opt_["swing"].t_side > args.optimum_ease_calm if args.optimum_ease_calm > 0.0 else opt_["swing"].peak < opt_["swing"].limit))      # grip read under braking is the brake, as for the governor; this model's own last brake: shared["brake"] holds the base driver's here (L.44 spun with the easing masked by it)
                            opt_["ease_t"] = now
                            if opd_ > 0.0 and sh_ < 1.0:
                                opd_ *= sh_
                                why_ |= 16
                        stg_.append(opd_)      # after the easing for running wide
                        if args.optimum_settle > 0.0 and tel["lap"] - start_lap >= 1:      # K21
                            if opt_.get("swing") is None:
                                opt_["swing"] = olo_.TailSwing(args.optimum_settle, yaw=args.optimum_settle_yaw)
                            was_ = opt_.get("swung", False)
                            opt_["swung"] = opt_["swing"].step(now, tel["vel"][0], tel["rot"][1], speed)
                            if opt_["swung"]:
                                if not was_:
                                    live_event("OPTIMUM", now - t0, x, z, speed, "the tail swings: throttle held down until it settles")
                                if opd_ > olo_.TailSwing.THROTTLE:
                                    opd_ = olo_.TailSwing.THROTTLE
                                    why_ |= 32
                        if args.optimum_light_wheel and tel.get("wheels") and tel["lap"] - start_lap >= 1:      # plan L K44
                            if opt_.get("light") is None:
                                opt_["light"] = olo_.LightWheel()
                            lw_ = opt_["light"].step(tel["wheels"][2]["load"], tel["wheels"][3]["load"], max(0.0, opd_), abs(tel["accel"][0]) > 5.0 and speed < 50.0, ldt_ or 0.0)
                            if opd_ > lw_ + 1e-6:
                                opd_ = lw_
                                why_ |= 64
                        if not ease_ and args.optimum_wide > 0.0 and abs(oi_["e"]) > args.optimum_wide and wide_ and opd_ > 0.0:      # --optimum-wide: running wide on the outside of the turn and still drifting out: lift (paired run 5: 0 to 2.9 m wide at 44 m/s, steering 10x the feedforward, grip read fine)
                            opd_ = 0.0
                            why_ |= 2
                            if not opt_.get("widen"):
                                live_event("OPTIMUM", now - t0, x, z, speed, "wide lift (%.1f m)" % oi_["e"])
                            opt_["widen"] = True
                        else:
                            opt_["widen"] = False
                        opt_["pe"] = oi_["e"]
                        if args.optimum_brake_rear > 0.0 and opd_ < 0.0 and tel.get("wheels"):      # plan K K7: ease the brake as the rear saturates
                            _w = tel["wheels"]
                            gr_ = sum(_w[i_]["grip"] * max(_w[i_]["load"], 0.0) for i_ in (2, 3)) / max(_w[2]["load"] + _w[3]["load"], 1.0)
                            if gr_ < args.optimum_brake_rear:
                                opd_ *= max(0.25, gr_ / args.optimum_brake_rear)
                                why_ |= 8
                        if args.optimum_throttle_dither != 0.0 and tel["lap"] - start_lap >= 1:      # plan M: the random draw runs on its own clock, so it is independent of the car's state
                            td_ = opt_.get("td")
                            if td_ is None:
                                import random as _rnd
                                td_ = opt_["td"] = {"t": 0.0, "v": 0.0, "n": 0, "rng": _rnd.Random(int(t0 * 1000) & 0xFFFFFFFF ^ 0x5A5A5A)}
                            if now >= td_["t"]:
                                td_["v"] = args.optimum_throttle_dither if td_["rng"].random() < 0.5 else 0.0
                                td_["n"] += 1
                                td_["t"] = now + td_["rng"].uniform(0.3, 0.6)
                            if opd_ > 0.0 and abs(shared.get("steer", 0.0)) > 0.10:
                                opd_ = opd_ * (1.0 - td_["v"]) if td_["v"] >= 0.0 else min(1.0, opd_ - td_["v"])      # negative AMP adds that much throttle instead
                            shared["thrdz"] = (td_["v"], td_["n"])
                        shared["duty"], shared["brake"] = max(0.0, opd_, getattr(opt_["lon"], "overlap", 0.0) if opd_ < 0.0 else 0.0), max(0.0, -opd_)
                        shared["optwhy"] = why_
                        shared["thr"] = stg_ + [opd_]      # law, K9 cap, K43 allowance, after governor/grade, after ease, final (before overlap and blip)
                        opt_["brk_own"] = shared["brake"]
                        opt_["s_now"] = oi_["s"]      # plan H C2a: where the car is on the plan
                        opt_["e_now"], opt_["i_now"], opt_["turn_now"] = oi_["e"], oi_["i"], oi_["delta_ff"]
                        if opt_.get("blip_until", 0.0) > now:      # plan H C1: heel-and-toe, the brake held
                            shared["duty"] = max(shared["duty"], args.optimum_blip_level)
                        if args.optimum_learn:      # --optimum-learn-part: count this loop after the pedal law has set the throttle (5.22: counted before, it read designed's command)
                            secp_ = min(int(oi_["s"] // 250.0), len(opt_["f"]) - 1)
                            opt_["ntot"][secp_] += 1
                            if shared.get("optwhy", 0) & 16:
                                opt_["nease"][secp_] += 1
                            if 0.05 < opd_ < 0.95:
                                opt_["npart"][secp_] += 1
                    opt_["n"] += 1
                else:
                    opt_["back"] += 1 if args.optimum_steer else 0
                    if args.optimum_handback_blend > 0.0 and args.optimum_steer and opt_.get("last_cmd") is not None:      # plan M brief b item 5: bumpless hand-back
                        if opt_["on"]:      # the tracker had the wheel until this loop: start from what it applied (18 of 23 hand-backs came mid-countersteer, the command jumping 0.34)
                            opt_["hb_t"], opt_["hb_s"] = now, opt_["last_cmd"]
                        w_hb = (now - opt_.get("hb_t", -99.0)) / args.optimum_handback_blend
                        if 0.0 <= w_hb < 1.0:
                            s_hb = opt_["hb_s"] + w_hb * (shared["steer"] - opt_["hb_s"])      # toward the incoming driver's command
                            if obeta_ > 6.0 and s_hb * opt_["hb_s"] < 0.0:      # still sliding: the correction may fade out but not reverse
                                s_hb = 0.0
                            shared["steer"] = max(-1.0, min(1.0, s_hb))
                            opt_["nhb"] = opt_.get("nhb", 0) + 1
                if ouse_ != opt_["on"] and args.optimum_steer:
                    opt_["on"] = ouse_
                    live_event("OPTIMUM", now - t0, x, z, speed, "tracker steers" if ouse_ else "handed back (%.1f m, %.0f deg)" % (oi_["e"], obeta_))
                opt_["log"].write("%.3f,%d,%.2f,%.2f,%.2f,%.4f,%.4f,%.3f,%.4f,%.4f,%.4f,%d\n" % (now - t0, tel["lap"], x, z, speed, ocmd_, shared["steer"], oi_["e"], oi_["dpsi"], oi_["delta_ff"], oi_["delta_fb"], 1 if ouse_ else 0))
            if chooser is not None and chain is track.main:      # time each section under whoever steered it
                chooser.update(track.main[k].dist, now, hz["n"] > hz.get("seen", 0), ok=rec["phase"] is None and tel["lap"] - start_lap >= 1, slid=gms["now"])
                hz["seen"] = hz["n"]
            if lps: lps.mark("steer_at")
            if n % args.every == 0:
                print("t=%5.1f %s k=%3d lat=%+5.1f herr=%+6.1f v=%4.1f->%4.1f gear=%d lap=%d" % (
                    now - t0, "main" if chain is track.main else "pit ", k, lat, herr, speed, target_v, tel["gear"], tel["lap"]), flush=True)
            if lps: lps.mark("print")
            wd_ = getattr(args, "_wd", None) or {"t": 0.0}      # live status for gtr2-watch.py: rewritten once a second, never blocks the loop
            args._wd = wd_
            if now - wd_["t"] > 1.0:
                wd_["t"] = now
                fnow_ = _gw.fuel()
                runrec.fuel(fnow_)
                if fnow_ is not None and not args.no_fuel_guard:      # plan 12 section 59: at the line, end the session when one more lap would not fit
                    if wd_.get("flap") != tel["lap"]:
                        wd_["flap"] = tel["lap"]
                        if tel["lap"] - start_lap >= 1 and not fuelbudget.one_more_lap(fnow_, lap=fuelbudget.lap_litres(Path(args.aiw).stem)):
                            print("fuel: %.1f L at the line does not cover another lap: session ended" % fnow_, flush=True)
                            live_event("FUEL", now - t0, x, z, speed, "%.1f L left: session ended at the line" % fnow_)
                            result["outcome"] = "stop: fuel for one more lap missing (%.1f L)" % fnow_
                            break
                cpu_row = cpu.sample(cpu_loop)
                cpu_loop.clear()
                try:
                    st_ = {"time": round(now, 2), "run_s": round(now - t0, 1), "lap": tel["lap"], "speed": round(speed, 1), "gear": tel["gear"],
                           "x": round(x, 1), "z": round(z, 1), "still_s": round(now - last_move, 1), "recover_attempts": rec["n"], "recovering": rec["phase"] is not None,
                           "offtracks": len([e_ for e_ in limit_events if e_["seconds"] >= 0.06]), "off_now": limit_open is not None and now - limit_last < 0.5,
                           "impacts": len([i_ for i_ in impacts if not i_.get("pit")]), "depth_max": max([e_.get("depth", 0.0) for e_ in limit_events] or [0.0])}
                    if cpu_row:
                        st_.update(cpu_total_pct=round(cpu_row[1]), cpu_driver_core_pct=round(cpu_row[2]), cpu_solvers_core_pct=round(cpu_row[3]), cpu_game_core_pct=round(cpu_row[4]) if cpu_row[4] == cpu_row[4] else None, loop_ms_median=round(cpu_row[5], 1))
                    tmp_ = Path(__file__).resolve().parent / "gtr2_ui" / "runs" / "live_status.json.tmp"
                    tmp_.write_text(json.dumps(st_), encoding="utf-8")
                    os.replace(tmp_, tmp_.with_suffix(""))
                except OSError:
                    pass
                stopreq_ = Path(__file__).resolve().parent / "gtr2_ui" / "runs" / "stop_request.json"      # written by gtr2-watch.py; the driver exits through its normal cleanup (inputs released, result written)
                if stopreq_.exists():
                    try:
                        why_ = json.loads(stopreq_.read_text(encoding="utf-8")).get("reason", "watcher")
                    except (OSError, ValueError):
                        why_ = "watcher"
                    try:
                        stopreq_.unlink()
                    except OSError:
                        pass
                    result["outcome"] = "stop requested: " + why_
                    break
            if lps: lps.mark("status")
            if args.stop_after_offtracks > 0 and len([e_ for e_ in limit_events if e_["seconds"] >= 0.06]) >= args.stop_after_offtracks:
                result["outcome"] = "stop: %d off-track(s)" % args.stop_after_offtracks
                break
            if now - last_move > 8.0:
                result["outcome"] = "stopped moving at x=%.0f z=%.0f" % (x, z); break
            if lps: lps.mark("checks")
            if args.optimum_trail_rate > 0.0:      # plan H H.54: the brake comes off at most this many pedal units a second while the throttle is low (a driver's trail release); H.53 showed the passing models relied on designed's leaked trailing brake
                pb_ = trail_prev_[0]; dt_ = min(0.1, max(0.0, now - trail_prev_[1]))
                hl_ = args.optimum_release_trial > 0.0 and (tel["lap"] - start_lap) % 4 in (0, 1) and tel["lap"] - start_lap >= 1      # plan M release trial: a hold lap
                if pb_ is not None and shared["brake"] < pb_ and shared["duty"] < (0.45 if hl_ else 0.2):      # hold laps: also against the maintenance throttle
                    rr_ = args.optimum_trail_rate
                    if hl_ and pb_ <= 0.25 and abs(shared["steer"]) > 0.08:      # plan M release trial: hold laps
                        rr_ = min(rr_, 0.25 / args.optimum_release_trial)
                        release_n_[0] += 1
                    tb_ = pb_ - rr_ * dt_
                    if args.optimum_trail_ellipse > 0.0:      # H.59: the trailed brake may use only what cornering leaves of the grip budget (friction ellipse on the measured lateral acceleration)
                        tb_ = min(tb_, pb_ * math.sqrt(max(0.0, 1.0 - (abs(tel["accel"][0]) / args.optimum_trail_ellipse) ** 2)))
                    shared["brake"] = max(shared["brake"], tb_)
                trail_prev_[0] = shared["brake"]; trail_prev_[1] = now
            if prov is not None and shared.get("prov_ov") is not None:      # --provoke with the optimum pedals: the disturbance is the last word
                if args.provoke_kind == "brake":
                    shared["duty"], shared["brake"] = 0.0, max(shared["brake"], shared["prov_ov"][1])
                else:
                    shared["duty"], shared["brake"] = max(shared["duty"], shared["prov_ov"][0]), 0.0
                shared["prov_ov"] = None
            shared["out"] = (shared["steer"], shared["duty"], shared["brake"], shared["scale"], shared["gear"], shared.get("dyn_free", False))      # plan H F7: one command set per loop, published in one assignment
            if loop_hz > 0:      # paced by a deadline; late means no sleep and no catching up
                lp["next"] = max(lp["next"] + 1.0 / loop_hz, time.perf_counter())
                time.sleep(max(0.0, lp["next"] - time.perf_counter()))
            else:
                time.sleep(0.02)
        if lps: print(lps.summary(), flush=True)
        if state["aborted"]:
            result["outcome"] = "aborted: " + state["aborted"]
        if args.focus_test:
            if ft["proc"] is not None and ft["proc"].poll() is None: ft["proc"].kill()
            print("FOCUS TEST sim rate (1.0 = real time): before %s, Notepad in front %s, after %s" % tuple(
                ("%.2f" % (a / b) if b > 1 else "n/a") for a, b in ft["sum"]), flush=True)
        result["lap_counter_missing"] = by_distance
        if args.session_laps > 0:
            result["session_laps"] = meta["laps"]
        if args.trap_test > 0:
            result["trap_test"] = {"phase": tt["phase"], "escape_s": tt["escape_s"], "dist": tt["dist0"], "trap_escape": args.trap_escape, "trap_rpm": args.trap_rpm}
        if args.hit_geometry:
            result["geo_hits"] = geo_hits[:60]
        if args.steer_id:
            result["steer_id"] = {str(b * 10): {"n": len(v_), "k_med": round(sorted(v_)[len(v_) // 2], 5), "k_p10": round(sorted(v_)[len(v_) // 10], 5), "k_p90": round(sorted(v_)[-1 - len(v_) // 10], 5)} for b, v_ in sorted(sid["k"].items()) if len(v_) >= 5}
        if geo["n"] > 0:
            mg = sorted(geo["margins"])
            result["geo"] = {"samples": geo["n"], "both": geo["both"], "geometric_only": geo["geo_only"], "surface_only": geo["surf_only"],
                             "events": [e_ for e_ in geo["events"] if e_["seconds"] >= 0.06][:10], "surface_off_margin_m": ([mg[0], mg[len(mg) // 10], mg[len(mg) // 2], mg[-1]] if mg else None),
                             "gap_any_tyre_off_road_surface(min,p5,p50,p95,n)": (lambda v_: [v_[0], v_[len(v_) // 20], v_[len(v_) // 2], v_[-1 - len(v_) // 20], len(v_)] if v_ else None)(sorted(geo.get("m_off", []))),
                             "gap_all_tyres_on_road_surface(min,p5,p50,p95,n)": (lambda v_: [v_[0], v_[len(v_) // 20], v_[len(v_) // 2], v_[-1 - len(v_) // 20], len(v_)] if v_ else None)(sorted(geo.get("m_on", [])))}
        if flog is not None:
            flog.close()
            print("full log: %d rows" % flog.rows, flush=True)
        try:
            print(cpu.summary(), flush=True)
            result["cpu"] = cpu.summary()
            cpu.close()
        except NameError:
            pass
        if opt_ is not None:
            opt_["log"].close()
            print("optimum tracker: %d loops steered, %d handed back" % (opt_["n"], opt_["back"]), flush=True)
            if args.optimum_release_trial > 0.0:
                print("release trial: slow release in %d loops" % release_n_[0], flush=True)
            if args.optimum_path_drive > 0.0:
                print("path-drive allowance active in %d loops" % opt_.get("npd", 0), flush=True)
        if shd is not None:
            shd.close()
            if args.horizon_steer:
                print("horizon steering: %d loops steered by the controller, %d handed back to the driver %s" % (hz["n"], hz["back"], hz["why"]), flush=True)
                if chooser is not None:
                    print("horizon section choice (driver s, horizon s): %s" % chooser.summary(), flush=True)
                    if args.horizon_learn:
                        chooser.save(runs_ / (args.horizon_learn + ".choose.json"))
        if args.sig_log and sig["rows"]:
            try:
                sf_ = Path(__file__).resolve().parent / "gtr2_ui" / "runs" / ("signals_%s.csv" % time.strftime("%Y%m%d_%H%M%S"))
                with sf_.open("w", encoding="utf-8") as f_:
                    f_.write("# layout %s car %s; sideslip and yawrate in degrees and degrees/s; events: track limits %s impacts %s depths %s\n" % (args.aiw, args.car_key, [(e_.get("t"), e_.get("seconds")) for e_ in limit_events if e_["seconds"] >= 0.06], [(i_["t"], i_["a"]) for i_ in impacts if not i_.get("pit")], [e_.get("depth") for e_ in limit_events if e_["seconds"] >= 0.06]))
                    f_.write("t,speed,sideslip,yawrate,front_grip,rear_grip,lap,x,z,plan_speed,gear,rpm,duty,brake,lat_err,line_off,target_v,herr,steer,aim,br,lat_fl,lat_fr,lat_rl,lat_rr,load_fl,load_fr,load_rl,load_rr,ax_lat,ax_long,ay_vert,lvc,ld,duty0,brake0,lim,a_lat,kk,gscale,cv0,cv1,ofg,org\n")
                    for r_ in sig["rows"]:
                        f_.write(",".join(str(v_) for v_ in r_) + "\n")
                runrec.file("signals", sf_)
                runrec.file("shifts", sf_.name.replace("signals_", "shifts_", 1))
                print("signals logged to %s (%d rows)" % (sf_.name, len(sig["rows"])), flush=True)
                with sf_.with_name(sf_.name.replace("signals_", "shifts_", 1)).open("w", encoding="utf-8") as s_:      # the commanded gear changes on the same clock as the signal rows (t, +1 up / -1 down)
                    s_.write("t,direction,reason\n")
                    for e_t, e_d, e_w in sig.get("shifts", []):
                        s_.write("%s,%d,%s\n" % (e_t, e_d, e_w.replace(",", ";")))
            except Exception as e_:
                print("signal log not written (%s)" % e_, flush=True)
        if args.grip_map and not args.no_memory and len(result["lap_changes"]) >= 2 and (args.session_laps > 0 or not [i_ for i_ in impacts if not i_.get("pit")]):      # a completed lap without impacts: remember what the maps learned
            try:
                mem_file.parent.mkdir(exist_ok=True)
                if args.session_laps > 0 and (meta["best"] is None or (meta.get("prev_best") is not None and meta["best"] >= meta["prev_best"] - 0.05)):
                    raise RuntimeError("this session was not faster than the remembered one (%s s): memory kept" % meta.get("prev_best"))
                gm_, padec_ = (meta.get("map_best") if args.horizon_learn else None) or (gm, padec)      # a learning session hands over its fastest clean lap, not its last
                mem_file.write_text(json.dumps({"gm": {str(k_): round(v_, 3) for k_, v_ in gm_.items()}, "padec": {str(k_): round(v_, 2) for k_, v_ in padec_.items()}, "meta": ({"push": round(meta["best_push"], 4), "step": round(meta["step"], 4), "best_time": round(meta["best"], 2), "clean_frac": round(sum(1 for l_ in meta["laps"] if l_["clean"]) / max(1, len(meta["laps"])), 2)} if args.session_laps > 0 and meta["best"] is not None else None)}))
                print("memory saved to %s" % mem_file.name, flush=True)
            except Exception as e_:
                print("memory not saved (%s)" % e_, flush=True)
        o_ = locals().get("opt_")      # plan H C7 (locals: a run that failed before the optimum set-up has none)
        if o_ is not None and o_.get("lon") is not None:
            result["optimum_guard_loops"] = o_["lon"].guard_n      # plan H C7
        runrec.file("cpu", getattr(getattr(cpu, "f", None), "name", None))
        runrec.close(result.get("outcome"))
        result.update(off_road_at=[[k, n, round(sum(off_lat[k]) / len(off_lat[k]), 1)] for k, n in sorted(off_buckets.items(), key=lambda kv: -kv[1])[:8]], impacts=(failing(impacts) + [i_ for i_ in impacts if i_ not in failing(impacts)])[:10], kerbs=kerbs[:10], contacts=contacts[:300],kerb_count=len(kerbs), recoveries=rec["n"], grip_map=({str(k_ * 20): round(v_, 2) for k_, v_ in sorted(gm.items()) if abs(v_ - 1.0) > 0.01} if args.grip_map else None), grip_map_hist={k_: [v_[0], round(v_[1] / max(v_[0], 1), 1)] for k_, v_ in sorted(gmh.items())}, brake_slip_hist={str(round(k_ / 20.0, 2)): [v_[0], round(v_[1] / max(v_[0], 1), 1)] for k_, v_ in sorted(bslip.items())}, limit_guard_samples=guard_n, grip_map_up=gms["up"], grip_map_down=gms["down"], learned_zones=[[int(a_), int(b_), round(f_, 2)] for a_, b_, f_ in learned], plan_decel={str(k_ * 10): round(v_, 1) for k_, v_ in sorted(padec.items())}, lat_rms=round(math.sqrt(stn["lat2"] / max(stn["lat_n"], 1)), 2), lat_p95=round(sorted(stn["lats"])[int(len(stn["lats"]) * 0.95)], 2) if stn["lats"] else 0.0, st_gain=[round(stn["g"].get(i, 0.0), 3) for i in range(8)], live_final=[round(live["a_lat"], 2), round(live["a_brk"], 2), round(live["kk"] * 1e4, 2)], live_range=[round(live["lat_lo"], 1), round(live["lat_hi"], 1), round(live["brk_lo"], 1), round(live["brk_hi"], 1)], live_penalties=live["pen"], track_limit_events=len([e for e in limit_events if e['seconds'] >= 0.06]), track_limit_seconds=round(sum(e['seconds'] for e in limit_events if e['seconds'] >= 0.06), 2), track_limit_list=[e for e in limit_events if e['seconds'] >= 0.06][:10], dyn_throttle_cut_share=round(dyn["tc_n"] / max(dyn["thr_n"], 1), 3), dyn_brake_cut_share=round(dyn["abs_n"] / max(dyn["brk_n"], 1), 3), pit_impacts=sum(1 for i in impacts if i["pit"]), bumps=bumps, peak_accel_pit=round(peak_pit, 1), peak_accel=round(peak_all, 1), seconds=round(time.time() - t0), off_road_share=round(off_samples / max(samples, 1), 4), steer_travel=round(steer_travel / max(samples, 1) * 100, 2), max_offset=round(max_lat, 1))
    finally:
        state["run"] = False
        shared["steer"] = shared["brake"] = 0.0
        for th in threads:
            th.join(timeout=5)
        # bring the car to a stop: hold the brake for a few seconds (the game window must still be in front)
        state["run"] = True
        if analog:
            joy.axis("X", 0.5); joy.axis("Z", 0.5); joy.axis("RX", 0.0)   # full brake for 4 s
            time.sleep(4.0)
            joy.__exit__()
        elif game_in_front():
            for _ in range(8):
                press_key("z", hold=400)
        state["run"] = False
    print("RESULT", json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
