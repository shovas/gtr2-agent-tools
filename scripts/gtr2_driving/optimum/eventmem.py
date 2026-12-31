"""What `optimum` learned in the practice session of one event, handed to the qualifying sessions of the same event (plan L, card Q-min).

Purpose: a real driver knows the track from practice when qualifying starts. The memory is the speed factor of each 250 m section and nothing
else; the live reactions are not stored. It belongs to one run of the game: gtr2-explore.py --event writes, uses and deletes it, and a memory
of another track, car, path or plan is refused. It is not a stored map of the track.
Usage (from gtr2-drive-lap.py): save(path, key, factors, laps) and load(path, key, n)."""
import json
import math


def key(aiw_stem, car, args):
    """What the factors are relative to: change any of these and they mean something else."""
    return {"layout": str(aiw_stem).lower(), "car": str(car).lower(), "path": str(args.optimum_path).replace("\\", "/").rsplit("/", 1)[-1],
            "pedals": args.optimum_pedals, "brake_decel": args.optimum_brake_decel, "lat_max": args.optimum_lat_max, "learn_up": args.optimum_learn_up,
            "grip_plan": args.optimum_grip_plan, "grip_target": args.optimum_grip_target, "factor_blend": args.optimum_factor_blend}


def save(path, k, factors, laps, rear=None, grip=None):
    """rear (plan M M3, optional): {"mu": the rear axle's at-limit grip in practice, "share": per section, the rear-limited share}. grip (optional): per
    section the sustained grip left on practice's last laps, nan where there is no corner or no reading (--optimum-finish)."""
    m = {"key": k, "laps": int(laps), "factors": [round(float(f), 5) for f in factors]}
    if rear:
        m["rear"] = rear
    if grip is not None:
        m["grip"] = [round(float(x), 3) if math.isfinite(x) else None for x in grip]
    path.write_text(json.dumps(m), encoding="utf-8")


def add_approach(path, ratios, demonstrated=None):
    """--optimum-approach: each 25 m cell's ceiling at practice's end, asked speed / first plan, and what was demonstrated there and in which conditions
    (a record, nothing drives by it). No memory there: nothing is written."""
    try:
        m = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    m["approach"] = [round(float(x), 5) for x in ratios]
    if demonstrated is not None:
        m["demonstrated"] = demonstrated
    path.write_text(json.dumps(m), encoding="utf-8")
    return True


def add_trim(path, factors):
    """--optimum-speed-test: each corner region's factor on the asked speed, kept by practice's test. No memory there: nothing is written."""
    try:
        m = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    m["trim"] = [round(float(x), 5) for x in factors]
    path.write_text(json.dumps(m), encoding="utf-8")
    return True


def load_trim(path, n):
    """The factors by corner region, or None (none saved, or not plausible: n regions wanted)."""
    try:
        r = [float(x) for x in json.loads(path.read_text(encoding="utf-8"))["trim"]]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return r if len(r) == n and all(0.95 <= x <= 1.05 for x in r) else None


def add_line(path, moves):
    """--optimum-line-fix: the tracker target's move by 10 m bin at practice's end, m. No memory there: nothing is written."""
    try:
        m = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    m["line"] = [round(float(x), 3) for x in moves]
    path.write_text(json.dumps(m), encoding="utf-8")
    return True


def load_line(path, n):
    """The moves by bin, or None (none saved, or not plausible: n bins wanted)."""
    try:
        r = [float(x) for x in json.loads(path.read_text(encoding="utf-8"))["line"]]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return r if len(r) == n and all(abs(x) <= 1.5 for x in r) else None


def load_approach(path, n, driven=False, over=0.0):
    """The ceilings by cell, or None (none saved, or not plausible: n cells wanted). driven: no cell above what practice asked and drove cleanly
    there (the ceiling itself stands a step over that, a step no lap has tried); a cell never certified keeps its ceiling. over: with driven, this
    share over what was driven (0.007), still never above the saved ceiling, so a held cell stays where it was held."""
    try:
        m = json.loads(path.read_text(encoding="utf-8"))
        r = [float(x) for x in m["approach"]]
        if driven:
            d = m["demonstrated"]
            if len(d) != len(r):
                return None
            r = [min(x, float(q["ratio"]) * (1.0 + over)) if q else x for x, q in zip(r, d)]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return r if len(r) == n and all(0.5 <= x <= 1.5 for x in r) else None


def load_grip(path, n):
    """The sustained grip left at practice's end by section (nan: none read), or None (none saved, or not plausible)."""
    try:
        g = [float("nan") if x is None else float(x) for x in json.loads(path.read_text(encoding="utf-8"))["grip"]]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return g if len(g) == n and all(x != x or 0.0 <= x <= 1.5 for x in g) else None


def unfinished(grip, over=0.84):
    """--optimum-finish: the corner sections whose learning practice did not finish: far more sustained grip left than the learner's target (0.72)."""
    return [x == x and x > over for x in grip]


def load_rear(path):
    """The practice rear capability saved with the factors, or None (none saved, or not plausible). The key is checked by load()."""
    try:
        r = json.loads(path.read_text(encoding="utf-8")).get("rear")
        mu, sh = float(r["mu"]), [float(x) for x in r["share"]]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
    return {"mu": mu, "share": sh} if 0.8 <= mu <= 1.8 and all(0.0 <= x <= 1.0 for x in sh) else None


def add_time(path, mult, pairs, hist=None, up=None):
    """Plan M: add the per-corner time learner's multipliers to a saved memory, after each practice lap pair. No memory there: nothing is written.
    hist, up (optional): what each pair measured and the corners whose faster side is still open (timelearn.pair_fit)."""
    try:
        m = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    m["time"] = {"mult": [round(float(x), 5) for x in mult], "pairs": int(pairs)}
    if hist is not None and up is not None:
        m["time"]["hist"] = [[[round(float(x), 5) for x in a], [round(float(x), 5) if math.isfinite(x) else None for x in e]] for a, e in hist]
        m["time"]["up"] = [bool(x) for x in up]
    path.write_text(json.dumps(m), encoding="utf-8")
    return True


def load_time(path, n):
    """The practice multipliers, or None (none saved, or not plausible). The key is checked by load()."""
    try:
        f = [float(x) for x in json.loads(path.read_text(encoding="utf-8"))["time"]["mult"]]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return f if len(f) == n and all(0.9 <= x <= 1.1 for x in f) else None


def load_time_hist(path, n):
    """(hist, up) for timelearn.pair_fit, or None (not saved, or not plausible)."""
    try:
        t = json.loads(path.read_text(encoding="utf-8"))["time"]
        hist = [([float(x) for x in a], [float("nan") if x is None else float(x) for x in e]) for a, e in t["hist"]]
        up = [bool(x) for x in t["up"]]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    ok = len(up) == n and hist and all(len(a) == n and len(e) == n and all(0.9 <= x <= 1.1 for x in a) and all(x != x or abs(x) <= 1.0 for x in e) for a, e in hist)
    return (hist, up) if ok else None


def load_time_pairs(path):
    """The lap pairs behind the practice multipliers (0 = none saved)."""
    try:
        return int(json.loads(path.read_text(encoding="utf-8"))["time"]["pairs"])
    except (OSError, ValueError, KeyError, TypeError):
        return 0


def add_tyre(path, cold, ref):
    """Plan M: the rear tyre temperature (K) at practice's first flying lap and the lowest at its learning laps. No memory there: nothing is written."""
    try:
        m = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    m["tyre"] = {"cold": round(float(cold), 1), "ref": round(float(ref), 1)}
    path.write_text(json.dumps(m), encoding="utf-8")
    return True


def load_tyre(path):
    """(cold, ref) in K, or None (none saved, not plausible, or less than 3 K apart)."""
    try:
        t = json.loads(path.read_text(encoding="utf-8"))["tyre"]
        cold, ref = float(t["cold"]), float(t["ref"])
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return (cold, ref) if 250.0 <= cold <= 450.0 and 250.0 <= ref <= 450.0 and ref - cold >= 3.0 else None


def load(path, k, n=None):
    """The factors as a list; ValueError when the memory is missing, of something else, or not plausible. n: the number of sections (None = not checked)."""
    try:
        m = json.loads(path.read_text(encoding="utf-8"))
        f = [float(x) for x in m["factors"]]
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise ValueError("no usable event memory in %s (%s)" % (path.name, type(e).__name__)) from None
    if m.get("key") != k:
        raise ValueError("the event memory is of something else: " + ", ".join("%s %r, now %r" % (a, (m.get("key") or {}).get(a), b) for a, b in k.items() if (m.get("key") or {}).get(a) != b))
    if not f or (n is not None and len(f) != n) or not all(math.isfinite(x) and 0.85 <= x <= 1.25 for x in f):      # 1.25: --optimum-learn-high may reach 1.20 (plan 12 section 59.2)
        raise ValueError("the event memory has %d factors from %s to %s: not plausible for this path" % (len(f), min(f, default=None), max(f, default=None)))
    return f
