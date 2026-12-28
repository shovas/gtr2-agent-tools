"""Offline tests of the track argument (plan Passport, cards 0.1 to 0.3): a session asked for another track must not load an Imola path, plan,
stored map or place-named setting, and Imola stays as it was. No game is started.

usage: scripts/.venv/Scripts/python.exe -I scripts/test_tracks.py
Needs a configured game folder and the other track's line files (gtr2-optimum-plan.py --track oschersleben --book 0.85 0.92). Standard library only."""
import importlib.util
import json
import shlex
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "gtr2_driving"))
import fuelbudget  # noqa: E402
import tracks  # noqa: E402

FAILED = []
CAR = "gt/maserati_mc12"
PLACE = ("--line-opt", "--line-opt-margin", "--line-opt-zones")


def check(name, ok, detail=""):
    print("%s %s%s" % ("ok  " if ok else "FAIL", name, ": " + str(detail) if detail and not ok else ""))
    if not ok:
        FAILED.append(name)


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), HERE / (name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def last(args, option):
    """The value the driver uses: argparse keeps the last one."""
    where = [i for i, a in enumerate(args) if a == option]
    return args[where[-1] + 1] if where else None


def model(name):
    models = load("gtr2-paired").load_models()

    def options(n):
        m = models[n]
        return ((options(m["extends"]) + " ") if m.get("extends") else "") + m.get("options", "")

    base = options("sv2gowo-sss0")
    return options(name)[len(base):].strip()


def main():
    params = json.loads((HERE / "gtr2_driving" / "track_params.json").read_text())
    imola, osc = tracks.get(), tracks.get("oschersleben")

    for car in (CAR, "gt/lamborghini_murcielago"):
        check("Imola's settings are unchanged for %s" % car, tracks.params_for(params, "4imol", car) == params["4imol"])
    part = tracks.params_for(params, "4oschersleben", CAR).split()
    check("another track gets the car's settings", "--shift-rpms" in part and "--brake-gain" in part and "--anti-stall" in part, part)
    check("another track gets no place-named setting", not [a for a in part if a in PLACE], part)
    check("a car without measured settings gets none", tracks.params_for(params, "4oschersleben", "gt/lamborghini_murcielago") is None)
    for stem, extra in params.items():
        if not stem.startswith(("car:", "4imol")):
            check("%s keeps its own settings after the car's" % stem, tracks.params_for(params, stem, CAR).endswith(extra))

    check("Imola adds no driver options", tracks.driver_options(imola) == "")
    own = tracks.driver_options(osc).split()
    check("the other track names its own line and plan", "oschersleben" in last(own, "--optimum-path") and "oschersleben" in last(own, "--plan-file"), own)
    check("a proved line replaces the car book's at the table's grip only", tracks.files(osc)[0].endswith("line_kept2.npz") and tracks.files(osc, 0.85)[0].endswith("path_085.npz"), (tracks.files(osc), tracks.files(osc, 0.85)))
    check("stored maps are per track", tracks.memory_file(osc) != tracks.memory_file(imola) and tracks.memory_file(imola).name == "4imol_gt_maserati_mc12.json")

    check("Imola's fuel per lap is unchanged", fuelbudget.lap_litres("4Imol") == fuelbudget.LAP)
    check("four flying laps fit 15 L at the other track, three at Imola",
          fuelbudget.laps_possible(15, fuelbudget.lap_litres("4Oschersleben")) >= 4 and fuelbudget.laps_possible(15, fuelbudget.lap_litres("4Imol")) == 3)

    m1 = model("optimum-m1")
    py = [sys.executable, "-I", str(HERE / "gtr2-explore.py")]
    out = subprocess.run(py + ["--kind", "none", "--laps", "10", "--event", "4", "--event-sessions", "2", "--event-fuel", "14", "--track", "oschersleben", "--extra=" + m1],
                         capture_output=True, text=True).stdout
    for head in ("driver arguments: ", "trial arguments: "):
        line = next((l for l in out.splitlines() if l.startswith(head)), "")
        args = line[len(head):].split()
        check("event at another track, %s its own line and plan" % head.strip(": "),
              "oschersleben" in str(last(args, "--optimum-path")) and "oschersleben" in str(last(args, "--plan-file")), (last(args, "--optimum-path"), out[-300:]))
        check("event at another track, %s no place-named setting" % head.strip(": "), not [a for a in args if a in PLACE])

    block = load("gtr2-block")
    for kind, laps in (("attempt", 4), ("touch", 7)):
        args = block.session_args(m1, kind, laps, options="--optimum-finish 0.1", alt=["optimum-wide=1.5"], own=tracks.driver_options(osc))
        check("block %s session at another track loads its own files" % kind, "oschersleben" in last(args, "--optimum-path") and "oschersleben" in last(args, "--plan-file"))
    base = block.session_args(m1, "attempt", 3)
    check("block session at Imola is unchanged", "oschersleben" not in " ".join(base) and "optimum_path_l66" in last(base, "--optimum-path"))

    rep = load("gtr2-block-report")
    check("the report takes the track from the run", rep.track_of({"options": {"aiw": "x\\4Oschersleben.AIW"}})["pole"] == 83.543 and rep.track_of({"options": {}})["pole"] == 105.593)
    check("each track has its own scatter file", rep.noise_file(rep.tracks.get("oschersleben")) != rep.noise_file(rep.tracks.get()) and rep.noise_file(rep.tracks.get()) == rep.NOISE)

    print("%d check(s) failed" % len(FAILED) if FAILED else "all checks passed")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
