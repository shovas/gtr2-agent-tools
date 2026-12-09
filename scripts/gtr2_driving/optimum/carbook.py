r"""Car book readers: the car's own game files as numbers (plan G card 2d; plan C section 4.1, the "Readers" bullet).

    book = CarBook("gt/maserati_mc12")
    book.hdc_value("Mass") -> [1250.0]                 # every number of a key's value (comment stripped); None when missing
    book.setting("RearBrake") -> value                  # *Range=(min, step, count) with *Setting=k -> min + step k; None when either is missing
    book.tyre_axles -> [front dict, rear dict]          # first compound of the .tyr named by TireBrand, its per-axle blocks in file order
    book.curves -> {"Lateral": (step, [values]), "Braking": ..., "Accel": ...}   # the .tyr's [SLIPCURVE] sections
    book.engine -> cargears.load(car): rev limit, torque curve, overall gear ratios
Files are read as bytes, latin1; keys by `^\s*Key\s*=`. Only reads. The forces, loads and the g-g-v come in cards 2e and 2f.
"""
import re

import numpy as np

from . import _HERE  # noqa: F401
import cargears  # noqa: E402

NUM = r"[-+]?\d+\.?\d*(?:[eE][-+]?\d+)?"


def nums(text):
    return [float(v) for v in re.findall(NUM, text)]


def raw(txt, key):
    m = re.search(r"^\s*%s\s*=\s*([^\r\n]*?)\s*(?://.*)?$" % re.escape(key), txt, re.M)
    return m.group(1).strip() if m else None


def value(txt, key):
    r = raw(txt, key)
    return None if r is None else nums(r)


def setting(txt, name):
    r, s = value(txt, name + "Range"), value(txt, name + "Setting")
    if not r or len(r) < 2 or not s:
        return None
    return r[0] + r[1] * s[0]


def slip_curves(txt):
    out = {}
    for sec in re.split(r"^\s*\[SLIPCURVE\]\s*$", txt, flags=re.M)[1:]:
        sec = re.split(r"^\s*\[", sec, maxsplit=1, flags=re.M)[0]
        name = (raw(sec, "Name") or "").strip('"')
        step = value(sec, "Step")
        data = sec.split("Data:", 1)
        if name and step and len(data) == 2:
            out[name] = (step[0], nums(data[1]))
    return out


def tyre_axles(txt, compound=0):
    """Per-axle dicts {key: raw value text} of one compound, front then rear (a block starts at DryLatLong)."""
    secs = re.split(r"^\s*\[COMPOUND\]\s*$", txt, flags=re.M)[1:]
    sec = re.split(r"^\s*\[(?!COMPOUND)", secs[compound], maxsplit=1, flags=re.M)[0]
    name = (raw(sec, "Name") or "").strip('"')
    blocks = [b for b in re.split(r"^\s*(?=DryLatLong\s*=)", sec, flags=re.M) if b.lstrip().startswith("DryLatLong")]
    out = []
    for b in blocks:
        d = {"compound": name}
        for m in re.finditer(r"^\s*(\w+)\s*=\s*([^\r\n]*?)\s*(?://.*)?$", b, re.M):
            d.setdefault(m.group(1), m.group(2).strip())
        out.append(d)
    return out


class CarBook:
    def __init__(self, car_key, root=None):
        import diag
        self.root = root or diag.game_root()
        self.hdc_path = cargears.find_hdc(car_key)
        self.hdc = self.hdc_path.read_bytes().decode("latin1")
        brand = (raw(self.hdc, "TireBrand") or "").strip('"')
        self.tyr_path = next((p for p in (self.root / "GameData" / "Teams").rglob("*.tyr") if p.stem.lower() == brand.lower()), None)
        if self.tyr_path is None:
            raise FileNotFoundError("tyre file for brand %r" % brand)
        self.tyr = self.tyr_path.read_bytes().decode("latin1")
        self.tyre_axles = tyre_axles(self.tyr)
        self.curves = slip_curves(self.tyr)
        self.engine = cargears.load(car_key)

    def hdc_value(self, key):
        return value(self.hdc, key)

    def setting(self, name):
        return setting(self.hdc, name)

    def tyre(self, axle, key):
        v = self.tyre_axles[axle].get(key)
        return None if v is None else nums(v)


# ---------------------------------------------------------------- aero (card 2e)
# Convention measured 2026-12-09 (plan G card 2e): the *Params polynomials take the setting's VALUE (min + step k: front wing 4, rear 20), and a
# lift or drag coefficient times v^2 is newtons directly (no 0.5 rho). Against 135,830 straight samples of 10 logs (total load 12249 + 2.632 v^2 N)
# that reading gives 2.558 at the logged rear ride height (2.8 % low; median load error -0.8 %); setting indexes give 1.959 (-8 %), values with
# 0.5 rho 1.567 (-12.5 %). The front share of the aero load is taken from the same logs: 0.43 (car-level calibration, allowed by G12).
AERO_FRONT_SHARE = 0.43


def _poly(c, x):
    return sum(k * x ** i for i, k in enumerate(c))


def _aero(self, h_rear=0.06):
    """-> (downforce coefficient, drag coefficient), N per (m/s)^2, at the setup's settings and rear ride height h_rear (m)."""
    fw, rw = self.setting("FW"), self.setting("RW")
    rad, duct = self.setting("Radiator") or 0.0, self.setting("BrakeDuct") or 0.0
    v = self.hdc_value
    lift = (_poly(v("FWLiftParams"), fw) + _poly(v("RWLiftParams"), rw) + v("BodyFore")[1] + v("RadiatorLift")[0] * rad
            + v("BrakeDuctLift")[0] * duct + _poly(v("DiffuserBase"), h_rear))
    drag = (_poly(v("FWDragParams"), fw) + _poly(v("RWDragParams"), rw) + v("BodyDragBase")[0] + v("RadiatorDrag")[0] * rad
            + v("BrakeDuctDrag")[0] * duct)
    return -lift, drag


CarBook.aero = _aero


# ---------------------------------------------------------------- tyre law and g-g-v (card 2f)
# Reading of the .tyr (plan C 4.1): peak mu = DryLatLong x load factor f(Fz), f the quadratic through f(0) = 1 with slope LoadSens[0] and
# f(LoadSens[2]) = LoadSens[1] (floored there); peak slip angle (rad) from LatPeak, linear in load up to its third number; the Lateral curve's
# argument is normalised so that its peak (index 11 x Step) sits at the peak slip. Checked 2026-12-09 on 10 held-out signal logs (102,545 rows)
# against the logged axle lateral force at the logged slip and load: as read, R2 rear 0.908, front 0.845 (gate 0.95 and 0.90: not met); with the
# fallback, a scale and a peak-slip multiplier per axle fitted on 20 other logs, R2 rear 0.984 and front 0.926 (gate met). CALIB holds those.
# Front slip uses horizon's fitted road-wheel angle per steering command (speed-sensitive steering off).
CALIB = {"scale": (0.773, 0.844), "peak": (1.00, 1.10)}       # (front, rear)
WHEELBASE, TRACK, CG_REAR_SHARE = 2.70, 1.65, 0.57          # horizon/model.py and limits.default_wheels; the .hdc gives no track width
FUEL_DENSITY = 0.74
# The envelope's peak grip: the force fit above is dominated by the unsaturated range; at the limit the logged axle forces over mass (99.5th
# percentile, 30 signal logs, 20 to 40 m/s, where the car does reach the limit in slow corners) are 1.79, 1.82, 2.06 g against the book's 1.52,
# 1.66, 1.85 g. GGV_GRIP multiplies the calibrated peak mu inside ggv() only, to match them. Above 40 m/s the car is not at the limit in
# the logs, so the book's growth with downforce is unchecked there: C0 (card 2i) is the test.
GGV_GRIP = 1.13
# Drive: wheel force = engine torque x overall ratio / rear radius x DRIVE_EFFICIENCY. Fitted 2026-12-09 (card 2i) on 369,985 full-throttle,
# straight, same-gear samples of 10 full logs: a = eff F / m - c v^2 / m gives eff 0.820 and c 0.451 N/(m/s)^2 (the book's drag is 0.450), R2 0.89.
DRIVE_EFFICIENCY = 0.82
# Brakes: at full pedal (g_brake 0.95 or more, 733 samples of 12 full logs of 2026-12-08) the car slows at 11.1 m/s^2 at 35 to 55 m/s, flat in
# speed (brake-torque limited, not grip); the book's 2 x BrakeTorque x pressure / radius gives 16.5 to 16.9. BRAKE_SCALE scales the book's
# brake torque to the measurement (session 3.1 went off twice at one corner on the unscaled plan; plan G 3b).
BRAKE_SCALE = 0.65


def _load_factor(self, axle, fz):
    s, fin, lf = self.tyre(axle, "LoadSens")
    c = (fin - 1.0 - s * lf) / lf ** 2
    return np.clip(1.0 + s * fz + c * fz * fz, fin, 1.0)


def _mu_peak(self, axle, fz, long=False, grip=1.0):
    return self.tyre(axle, "DryLatLong")[1 if long else 0] * _load_factor(self, axle, fz) * CALIB["scale"][axle] * grip


def _slip_peak(self, axle, fz):
    lo, hi, lf = self.tyre(axle, "LatPeak")
    return (lo + (hi - lo) * np.clip(fz / lf, 0.0, 1.0)) * CALIB["peak"][axle]


def _lat_force(self, axle, alpha, fz):
    """Lateral force (N, same sign as alpha) of one tyre at slip angle alpha (rad) and load fz (N)."""
    step, cur = self.curves["Lateral"]
    cur = np.asarray(cur)
    x = np.abs(alpha) / _slip_peak(self, axle, fz) * np.argmax(cur)
    return np.sign(alpha) * _mu_peak(self, axle, fz) * fz * np.interp(x, np.arange(len(cur)), cur)


def _mass(self):
    fuel = (self.setting("Fuel") or 0.0) * FUEL_DENSITY
    return self.hdc_value("Mass")[0] + fuel


def _ggv(self, speeds=np.arange(10.0, 86.0, 1.0), h_rear=0.05, grip=GGV_GRIP):
    """-> dict of arrays over `speeds`: ay_max, ax_drive, ax_brake (m/s^2, ax_brake negative). Steady state, friction ellipse between them."""
    g = 9.81
    m = _mass(self)
    h = self.hdc_value("CGHeight")[0] + h_rear
    down, drag = self.aero(h_rear)
    a_f, b_r = WHEELBASE * CG_REAR_SHARE, WHEELBASE * (1.0 - CG_REAR_SHARE)
    radius = self.tyre(1, "Radius")[0]
    bt = self.hdc_value("BrakeTorque")[0] * (self.setting("BrakePressure") or 1.0) * BRAKE_SCALE
    rear_b = self.setting("RearBrake") or 0.5
    out = {"v": speeds, "ay_max": [], "ax_drive": [], "ax_brake": []}
    for v in speeds:
        fz_f = m * g * (1 - CG_REAR_SHARE) + AERO_FRONT_SHARE * down * v * v
        fz_r = m * g * CG_REAR_SHARE + (1 - AERO_FRONT_SHARE) * down * v * v
        ay = 10.0
        for _ in range(30):                                   # lateral transfer split by static share (v1)
            dt_f = m * ay * h / TRACK * (1 - CG_REAR_SHARE)
            dt_r = m * ay * h / TRACK * CG_REAR_SHARE
            ff = sum(_mu_peak(self, 0, z, grip=grip) * z for z in (fz_f / 2 + dt_f / 2, max(fz_f / 2 - dt_f / 2, 0.0)))
            fr = sum(_mu_peak(self, 1, z, grip=grip) * z for z in (fz_r / 2 + dt_r / 2, max(fz_r / 2 - dt_r / 2, 0.0)))
            new = min(ff * WHEELBASE / (m * b_r), fr * WHEELBASE / (m * a_f))
            if abs(new - ay) < 1e-4:
                break
            ay = 0.5 * (ay + new)
        out["ay_max"].append(ay)
        # drive: rear tyres' longitudinal grip and the engine (best gear at this speed)
        best = 0.0
        for ratio in self.engine["gears"]:
            rpm = v / radius * ratio * 60 / (2 * np.pi)
            if rpm <= self.engine["limit"]:
                best = max(best, cargears.torque(self.engine, rpm) * ratio / radius * DRIVE_EFFICIENCY)
        ax = 3.0
        for _ in range(30):
            zr = fz_r + m * ax * h / WHEELBASE
            new = (min(best, _mu_peak(self, 1, zr / 2, True, grip=grip) * zr) - drag * v * v) / m
            if abs(new - ax) < 1e-4:
                break
            ax = 0.5 * (ax + new)
        out["ax_drive"].append(ax)
        ab = 10.0
        for _ in range(30):
            zf, zr = fz_f + m * ab * h / WHEELBASE, max(fz_r - m * ab * h / WHEELBASE, 0.0)
            grip_f = _mu_peak(self, 0, zf / 2, True, grip=grip) * zf
            grip_r = _mu_peak(self, 1, zr / 2, True, grip=grip) * zr
            torque_f, torque_r = 2 * bt * (1 - rear_b) / radius, 2 * bt * rear_b / radius
            new = (min(grip_f, torque_f) + min(grip_r, torque_r) + drag * v * v) / m
            if abs(new - ab) < 1e-4:
                break
            ab = 0.5 * (ab + new)
        out["ax_brake"].append(-ab)
    return {k: np.asarray(v) for k, v in out.items()}


CarBook.mass = _mass
CarBook.mu_peak = _mu_peak
CarBook.slip_peak = _slip_peak
CarBook.lat_force = _lat_force
CarBook.ggv = _ggv
