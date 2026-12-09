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
