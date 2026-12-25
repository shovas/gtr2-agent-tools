r"""Read a block of plan M's rapid experiments right after a session: qualifying attempts by their best clean lap, test sessions by the time at the places named beforehand.

Purpose: docs/plan-m-rapid-experiments.md, "The loop", steps 1 to 3. The rules it applies are those of that file.
  attempt  the best counted lap (from the 2nd flying lap): no track limit in it, nor in the lap before it from braking for the last corner to the line
  touch    B minus A over the lever's places together (even drift taken out), its error from the laps on file (--noise), what the car did differently there, and the
           rest of the lap; then follow, repeat, or drop
  corners  for a block: every driver's clean counted laps against those of q2 (else q1, else m1, else the first driver), corner by corner, and where it loses for certain (over 0.03 s and twice the error)

usage: python -I scripts/gtr2-block-report.py [BLOCK_STAMP]                      every session of the block (default: the newest)
       python -I scripts/gtr2-block-report.py --runs ID [ID ...]                 qualifying sessions as attempts
       python -I scripts/gtr2-block-report.py --runs ID [ID] --places 430-900 [2050-2400] [--arms ABABA --first 3]    test sessions judged together
       python -I scripts/gtr2-block-report.py --noise ID [ID ...]                write the scatter file from ordinary sessions of one driver
Uses numpy. Reads scripts/gtr2_ui/runs; --noise writes runs/optimum/lap_noise.npz (times of flying laps 3 and up at every station)."""
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from gtr2_driving import tracks  # noqa: E402
from gtr2_driving.optimum import lapgrid, linetrial  # noqa: E402

RUNS = HERE / "gtr2_ui" / "runs"
NOISE = RUNS / "optimum" / "lap_noise.npz"
CARS = ("g_throttle", "g_brake", "g_steer", "opt_vplan", "gear")


def load(sid):
    run = json.loads((RUNS / ("run_%s.json" % sid)).read_text(encoding="utf-8"))
    named = Path(str(run["options"]["optimum_path"]).replace("\\", "/"))
    under = named.parts[max(i for i, p in enumerate(named.parts) if p == "runs") + 1:] if "runs" in named.parts else ("optimum", named.name)
    path = np.load(RUNS.joinpath(*under))      # another track's files sit in a folder of their own; the record masks the user's folder
    return run, {k: path[k] for k in path.files}


def track_of(run):
    """The track of a run record (tracks.json); Imola where the record does not say."""
    stem = Path(str(run["options"].get("aiw") or "4Imol.AIW").replace("\\", "/")).stem
    return tracks.by_stem(stem) or tracks.get()


def noise_file(track):
    """The scatter file of a track's laps (Imola keeps the plain name)."""
    return NOISE if track["name"] == tracks.DEFAULT else NOISE.with_name("lap_noise_%s.npz" % track["name"])


def last_corner(path):
    """Path distance where the last corner's region begins: the plan's speed peak before it, so its braking is inside."""
    at = linetrial.corners(path["s"], path["kappa"], path["v"])
    _, starts = linetrial.regions(at, path["v"])
    return float(path["s"][starts[-1]])


def limits(sid, run, path):
    """[(flying lap, path distance)] of the session's track limits."""
    text = (RUNS / run["files"]["events"]).read_text(encoding="utf-8", errors="replace")
    found = [(int(l), float(x), float(z)) for x, z, l in re.findall(r"OFFTRACK x=(\S+) z=(\S+) v=\S+ lap=(\d+)", text)]
    if not found:
        return []
    with open(RUNS / run["files"]["full"], encoding="utf-8", errors="replace") as f:
        rows = (l for l in f if not l.startswith("#"))
        head = next(rows).split(",")
        first = int(float(next(rows).split(",")[head.index("lap")]))
    s, _ = lapgrid.project(np.array([x for _, x, _ in found]), np.array([z for _, _, z in found]), path["x"], path["z"])
    return [(l - first, float(q) * float(path["s"][1] - path["s"][0])) for (l, _, _), q in zip(found, s)]


def attempt(sid, times=None):
    """(best clean counted lap or None, text). times: a list that gets the time in each corner's region (from its braking on) of every clean counted lap."""
    run, path = load(sid)
    off, corner = limits(sid, run, path), last_corner(path)
    good, text = [], []
    for l in run.get("laps", []):
        t = l.get("game_time") or l["time"]
        bad = any(k == l["lap"] for k, _ in off) or l.get("track_limits", 0) > 0 or not l.get("clean", True)
        carried = any(k == l["lap"] - 1 and s >= corner for k, s in off)
        if l["lap"] >= 2 and not bad and not carried:
            good.append(t)
        text.append("%.3f%s" % (t, " limit" if bad else " void: last corner before it" if carried else " warm-up" if l["lap"] == 1 else ""))
    best = min(good) if good else None
    track = track_of(run)
    pole, record = track["pole"], track["record"] or 0.0
    g = lapgrid.laps(RUNS / run["files"]["full"], path, ("gear",))
    held = {l: corner_gears(g[l], path) for l in g if l >= 2}
    text.append("gears " + " ".join("".join(map(str, x.values())) for x in held.values()))
    if times is not None:
        ds, cut = float(path["s"][1] - path["s"][0]), borders(path)
        clean = {l["lap"] for l in run.get("laps", []) if l["lap"] >= 2 and l.get("clean", True) and l.get("track_limits", 0) == 0}
        times += [[float(g[l]["T"][int(b // ds)] - g[l]["T"][int(a // ds)]) for a, b in zip(cut, cut[1:])] for l in g if l in clean]
    return best, "%s: %s | %s" % (sid, "MISS, no clean lap" if best is None else "best %.3f%s" % (best, " NEW RECORD" if best < record else " under the pole" if best < pole else ""), ", ".join(text))


def borders(path):
    """Where each corner's region begins (the plan's speed peak before it, so its braking and its exit are inside), with the lap's start and end."""
    _, starts = linetrial.regions(linetrial.corners(path["s"], path["kappa"], path["v"]), path["v"])
    return [0.0] + sorted(float(path["s"][i]) for i in starts if path["s"][i] > 0.0) + [float(path["s"][-1])]


def sections(times, cut):
    """{driver: laps by region} against the first driver: difference and error (s) by region, and the regions where a driver loses for certain."""
    names = [n for n, t in times.items() if len(t) > 1]
    out = {}
    for n in names[1:]:
        a, b = np.array(times[names[0]]), np.array(times[n])
        d, err = b.mean(0) - a.mean(0), np.sqrt(a.var(0, ddof=1) / len(a) + b.var(0, ddof=1) / len(b))
        out[n] = (d, err)
        print("%s against %s by corner region (s, + slower): %s" % (n, names[0], "  ".join("%.0f-%.0f %+.3f (%.3f)" % (x, y, p, q) for x, y, p, q in zip(cut, cut[1:], d, err))))
        bad = ["%.0f-%.0f m" % (x, y) for x, y, p, q in zip(cut, cut[1:], d, err) if p >= 0.03 and p > 2.0 * q]
        if bad:
            print("  LOSES at %s: find out why before a proof" % ", ".join(bad))
    return out


def corner_gears(lap, path):
    """{corner's path distance: gear held from 5 to 25 m after its slowest point}."""
    out = {}
    for i in linetrial.corners(path["s"], path["kappa"], path["v"]):
        i = int(i)
        k = i + int(np.argmin(lap["v"][max(i - 8, 0):i + 9])) - min(i, 8)
        out[int(path["s"][i])] = int(round(float(np.median(lap["gear"][k + 1:k + 6]))))
    return out


def ranges(texts):
    out = [tuple(float(x) for x in t.split("-")) for t in texts]
    if any(len(r) != 2 or r[1] <= r[0] for r in out):
        raise SystemExit("--places: FROM-TO in metres, TO past the lap's end when it runs over the line")
    return out


def split(T, B, lap):
    """B minus A with an even drift by lap taken out: least squares on arm, lap and a level per session."""
    lap, ses = np.asarray([l for _, l in lap], float), [s for s, _ in lap]
    M = np.column_stack([B] + ([lap - lap.mean()] if len(T) > 3 else []) + [[float(s == q) for s in ses] for q in dict.fromkeys(ses)])
    keep = np.isfinite(T)
    if keep.sum() < M.shape[1] or len(set(np.asarray(B)[keep])) < 2:
        return float("nan"), float("nan")
    inv = np.linalg.pinv(M[keep].T @ M[keep])
    return float((inv @ M[keep].T @ T[keep])[0]), float(np.sqrt(inv[0, 0]))


def scatter(places, ds, noise=NOISE):
    """Lap-to-lap scatter (s) of the time over `places` together, and of the rest of the lap, from the sessions on file: consecutive laps of one session."""
    if not noise.exists():
        return float("nan"), float("nan")
    z = np.load(noise)
    here, rest = [], []
    for sid in dict.fromkeys(z["sid"]):
        g = {int(l): {"T": t} for l, t in zip(z["lap"][z["sid"] == sid], z["T"][z["sid"] == sid])}
        end = ds * (z["T"].shape[1] - 1)      # a stretch over the line: its second part from the same lap's start, since not every next lap is on file
        parts = [p for a, b in places for p in ([(a, b)] if b <= end else [(a, end), (0.0, b - end)])]
        row = {l: (sum(lapgrid.between(g, l, a, b, ds) for a, b in parts), g[l]["T"][-1] - g[l]["T"][0]) for l in g}
        for l in row:
            if l + 1 in row and np.isfinite(row[l][0] + row[l + 1][0]):
                here.append(row[l + 1][0] - row[l][0])
                rest.append(row[l + 1][1] - row[l][1] - here[-1])
    return (float(np.std(here, ddof=1) / 2 ** 0.5), float(np.std(rest, ddof=1) / 2 ** 0.5)) if len(here) > 5 else (float("nan"), float("nan"))


def touch(sids, places, arms, first):
    rows, lost, what, gears = [], [], {}, []
    for sid, pattern in zip(sids, arms):
        run, path = load(sid)
        ds = float(path["s"][1] - path["s"][0])
        g = lapgrid.laps(RUNS / run["files"]["full"], path, CARS)
        off, corner = limits(sid, run, path), last_corner(path)
        logged = dict((int(l), a) for l, a in re.findall(r"lap alt: lap (\d+) arm (\w)", (RUNS / run["files"]["events"]).read_text(encoding="utf-8", errors="replace")))
        for i, arm in enumerate(pattern):
            l = first + i
            if logged and logged.get(l) != arm:
                print("%s lap %d: the log says arm %s, not %s" % (sid, l, logged.get(l), arm))
            if any(k == l for k, _ in off) or any(k == l - 1 and s >= corner for k, s in off) or l not in g:
                lost.append((sid, l, arm))
                continue
            t = [lapgrid.between(g, l, a, b, ds) for a, b in places]
            rows.append((sid, l, arm, sum(t), g[l]["T"][-1] - g[l]["T"][0], t))
            gears.append(corner_gears(g[l], path))
            for j, (a, b) in enumerate(places):
                q = slice(int(a // ds), min(int(b // ds), len(g[l]["v"]) - 1) + 1)
                dt = np.diff(g[l]["T"][q])
                mid = lambda x: 0.5 * (x[1:] + x[:-1])
                what.setdefault((j, arm), []).append([g[l]["v"][q][0], g[l]["v"][q].min(), g[l]["v"][q][-1], (dt * mid(g[l]["g_throttle"][q])).sum(), (dt * (mid(g[l]["g_brake"][q]) > 0.05)).sum(),
                                                      np.abs(g[l]["slip"][q]).max(), np.abs(g[l]["e"][q]).max(), g[l]["D"][q][-1] - g[l]["D"][q][0], g[l]["opt_vplan"][q].min()])
    for sid in sids:      # a record lap in a test session counts as our time, and starts a closer look at the lever when it is a B lap
        best, text = attempt(sid)
        print("%s best clean lap %s%s" % (sid, "none" if best is None else "%.3f" % best, " NEW RECORD" if best is not None and best < (track_of(load(sid)[0])["record"] or 0.0) else ""))
    B = np.array([r[2] == "B" for r in rows], float)
    key = [(r[0], r[1]) for r in rows]
    here, f = split(np.array([r[3] for r in rows]), B, key)
    rest, f2 = split(np.array([r[4] - r[3] for r in rows]), B, key)
    sd, sdr = scatter(places, ds, noise_file(track_of(run)))
    for r in rows:
        print("%s lap %d %s  places %.3f  lap %.3f" % r[:5])
    for s, q in {c: [x[c] for x in gears] for c in (gears[0] if gears else {})}.items():      # a gear that flips from lap to lap costs or gains more than most levers
        if len(set(q)) > 1:
            print("  GEAR differs at %d m: %s" % (s, " ".join("%s%d:%d" % (r[2], r[1], x) for r, x in zip(rows, q))))
    for sid, l, arm in lost:
        print("%s lap %d %s  LOST" % (sid, l, arm))
    names = ("entry m/s", "lowest m/s", "exit m/s", "full throttle s", "braking s", "sideslip deg", "off path m", "metres", "lowest plan")
    for j, (a, b) in enumerate(places):
        if (j, "A") in what and (j, "B") in what:
            A_, B_ = np.mean(what[(j, "A")], 0), np.mean(what[(j, "B")], 0)
            print("  %g to %g m, A and B minus A: " % (a, b) + ", ".join("%s %.2f %+.2f" % x for x in zip(names, A_, B_ - A_)))
    err, errr = sd * f, sdr * f2
    print("places together: B minus A %+.3f s, error %.3f | rest of the lap %+.3f s, error %.3f" % (here, err, rest, errr))
    lb = sum(arm == "B" for _, _, arm in lost)
    if lb:
        verdict = "DROP: %d B laps lost" % lb if lb > 1 else "SMALLER AMOUNT: a B lap was lost"
    elif not np.isfinite(here + err):
        verdict = "no verdict: too few laps or no scatter file (--noise)"
    elif rest > 2.0 * errr:
        verdict = "DROP: the rest of the lap loses it"
    elif here >= 0.0:
        verdict = "DROP: not faster at its places"
    elif -here >= 0.03 and -here > 2.0 * err:
        verdict = "FOLLOW, if the car changed as intended"
    else:
        verdict = "IN BETWEEN: repeat once and judge both together" if len(sids) == 1 else "DROP: still in between after the repeat"
    print("verdict: " + verdict)
    return here, err


def block(stamp):
    feeds = sorted(RUNS.glob("block_2*.jsonl"))
    feed = RUNS / ("block_%s.jsonl" % stamp) if stamp else feeds[-1] if feeds else None
    if feed is None or not feed.exists():
        raise SystemExit("no such block")
    read = lambda p: [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []
    items, best, tests, times, cut, pole = read(feed), {}, {}, {}, None, tracks.get()["pole"]
    for r in read(feed.with_name(feed.name + ".done")):
        item = items[r["n"] - 1]
        if not r["run"]:
            print("%d %s: no record (%s)" % (r["n"], r["name"], r["message"] or r["outcome"]))
        elif item["kind"] == "attempt":
            b, text = attempt(r["run"], times.setdefault(item.get("driver", item["name"]), []))
            cut = cut or borders(load(r["run"])[1])
            pole = track_of(load(r["run"])[0])["pole"]
            print("%-14s %s" % (item.get("driver", item["name"]), text))
            best.setdefault(item.get("driver", item["name"]), []).append(b)
        else:
            tests.setdefault(item["name"], []).append((r["run"], item))
    for name, x in tests.items():
        print("\n%s: %s at %s" % (name, " ".join(x[0][1]["alt"]), " ".join(x[0][1]["places"])))
        touch([q for q, _ in x], ranges(x[0][1]["places"]), [i["pattern"] for _, i in x], x[0][1]["laps"] - len(x[0][1]["pattern"]) + 1)
    if best:
        print()
    for name, b in best.items():
        ok = [q for q in b if q is not None]
        print("%-14s %d attempts, %d missed%s, under the pole %d" % (name, len(b), len(b) - len(ok), ", mean best %.3f" % np.mean(ok) if ok else "", sum(q < pole for q in ok)))
    if cut:      # against the qualifying driver where the block has it, whoever drove first
        sections(dict(sorted(times.items(), key=lambda x: {"q2": 0, "q1": 1, "m1": 2}.get(x[0], 3))), cut)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stamp", nargs="?", default="")
    ap.add_argument("--runs", nargs="+", default=[], metavar="ID")
    ap.add_argument("--places", nargs="+", default=[], metavar="FROM-TO")
    ap.add_argument("--arms", nargs="+", default=["ABABA"], help="one pattern for all --runs, or one for each")
    ap.add_argument("--first", type=int, default=3, help="the flying lap the pattern starts on")
    ap.add_argument("--noise", nargs="+", default=[], metavar="ID")
    a = ap.parse_args()
    if a.noise:
        sid, lap, T = [], [], []
        for i in a.noise:
            run, path = load(i)
            noise = noise_file(track_of(run))
            for l, g in lapgrid.laps(RUNS / run["files"]["full"], path).items():
                if l >= 3:
                    sid.append(i), lap.append(l), T.append(g["T"])
        np.savez_compressed(noise, sid=np.array(sid), lap=np.array(lap), T=np.array(T), s=path["s"])
        print("%d laps of %d sessions written to %s" % (len(T), len(a.noise), noise.name))
    elif a.runs and a.places:
        touch(a.runs, ranges(a.places), a.arms * len(a.runs) if len(a.arms) == 1 else a.arms, a.first)
    elif a.runs:
        for i in a.runs:
            print(attempt(i)[1])
    else:
        block(a.stamp)


if __name__ == "__main__":
    main()
