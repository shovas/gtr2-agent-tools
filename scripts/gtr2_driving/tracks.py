r"""The tracks the session tools can drive (plan Passport, card 0.2): their table is tracks.json beside this file. Imola is the default and
adds nothing: the driver's models name its files. Another track's own line and speed plan (gtr2-optimum-plan.py --book) are appended after the
model's options, which name Imola's. Standard library only.

Usage:  import tracks; t = tracks.get("oschersleben"); tracks.driver_options(t, 0.85)
        tracks.params_for(track_params, "4oschersleben", "gt/maserati_mc12")     # per-track settings plus the car's own (card 0.3)"""
import json
from pathlib import Path

TABLE = Path(__file__).resolve().with_name("tracks.json")
REPO = Path(__file__).resolve().parents[2]
DEFAULT = "imola"


def table():
    return json.loads(TABLE.read_text(encoding="utf-8"))


def names():
    return sorted(table())


def get(name=DEFAULT):
    t = table().get(name)
    if t is None:
        raise SystemExit("no track %r in %s (%s)" % (name, TABLE.name, ", ".join(names())))
    return dict(t, name=name)


def by_stem(stem):
    """The entry of an AIW file stem (any case), or None."""
    return next((dict(t, name=n) for n, t in table().items() if t["stem"].lower() == str(stem).lower()), None)


def files(track, grip=None):
    """(path file, plan file), relative to the repository, of a track's own line at an aimed grip; None for Imola.
    "line": a path file driven instead of the car book's at the table's grip (a line proved by driving, plan Passport stage 3)."""
    if not track.get("plan_dir"):
        if grip is not None:
            raise SystemExit("--grip goes with a track that has its own speed plans, not %s" % track["name"])
        return None
    tag = "%03d" % round(100 * (grip or track["grip"]))
    path = track["line"] if track.get("line") and tag == "%03d" % round(100 * track["grip"]) else "path_%s.npz" % tag
    return ("%s/%s" % (track["plan_dir"], path), "%s/plan_%s.json" % (track["plan_dir"], tag))


def driver_options(track, grip=None, check=True):
    """The driver options that name the track's own files ("" for Imola). check: refuse when a file is not there."""
    f = files(track, grip)
    if f is None:
        return ""
    missing = [x for x in f if check and not (REPO / x).exists()]
    if missing:
        raise SystemExit("no %s: make it with gtr2-optimum-plan.py --track %s --book %g" % (missing[0], track["name"], grip or track["grip"]))
    return "--optimum-path %s --plan-file %s" % f


def memory_file(track, car="gt/maserati_mc12"):
    """The driver's stored map for a track and car (gtr2-drive-lap.py's mem_file)."""
    return Path(__file__).resolve().parent / "learned" / ("%s_%s.json" % (track["stem"].lower(), car.replace("/", "_").lower()))


def drop_options(options, drop):
    """An option string without the options in `drop` and their values."""
    out, skip = [], False
    for tok in options.split():
        if tok.startswith("--"):
            skip = tok in drop
        if not skip:
            out.append(tok)
    return " ".join(out)


def params_for(all_params, stem, car):
    """track_params.json: the layout's own entry, after the car's settings where the layout is not the one they were measured on. A "car:<key>"
    entry names that layout ("from") and the options of it that name places there ("drop")."""
    extra = all_params.get(stem)
    c = all_params.get("car:" + str(car or "").lower())
    if c and stem != c["from"]:
        part = drop_options(all_params[c["from"]], c["drop"])
        extra = part + (" " + extra if extra else "")
    return extra
