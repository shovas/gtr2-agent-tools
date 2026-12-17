"""Offline checks of gtr2-records.py: paths are cut, option sets come back, the size limits hold. Usage: python -I scripts/test_records.py"""
import importlib.util
import json
import sys
from pathlib import Path

spec = importlib.util.spec_from_file_location("records", Path(__file__).resolve().parent / "gtr2-records.py")
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)
bad = []


def check(name, ok, info=""):
    print("%s %s%s" % ("ok  " if ok else "FAIL", name, ": " + str(info) if info else ""))
    if not ok:
        bad.append(name)


U = "C:" + "\\Users\\" + "Someone"
got = R.clean({"a": ["--plan " + U + "\\x\\plan.json --b 1", "/c/" + "Users/Someone/y.csv"], "n": 1.5, "m": "C:/" + "Users<user>\\a\\b.AIW"})
check("absolute paths are cut to the file name", got == {"a": ["--plan <path>/plan.json --b 1", "<path>/y.csv"], "n": 1.5, "m": "<path>/b.AIW"}, got)
rec = lambda i, o, out="completed": {"id": "20261217_00000%d" % i, "options": o, "outcome": out, "laps": []}
days, sets = R.runs([rec(1, {"a": 1, "b": 2}), rec(2, {"a": 1, "b": 3, "c": 4}), rec(3, {"b": 2, "a": 1}), rec(4, {"a": 1}), rec(5, {}, "running")], {})
names = [json.loads(x)["options"] for x in days["20261217"]]
again = R.runs([rec(2, {"a": 1, "b": 3, "c": 4})], sets)[1]
check("equal options share a set, others keep the difference, a running one waits", names == ["o001", "o002", "o001", "o003"] and sets["o002"] == {"base": "o001", "changed": {"b": 3, "c": 4}, "removed": []}
      and sets["o003"]["removed"] == ["b"] and again == sets, names)
row = {"time": "2026-12-17 01:00:00", "layout": "x", "clean": True, "result": {"outcome": "completed", "session_laps": [{"lap": 1, "time": 106.0, "gm_mean": 1}]}}
res = R.results(json.dumps(row) + "\n{cut off")
check("results keep the laps and skip a cut-off line", len(res["2026-12-17"]) == 1 and json.loads(res["2026-12-17"][0])["laps"] == [{"lap": 1, "time": 106.0}])
check("limits: 5 MB at the first export, then 0.5 MB a day", R.over(5_100_000, 0, None) and not R.over(4_900_000, 0, None)
      and R.over(2_600_000, 2_000_000, 1.0) and not R.over(2_900_000, 2_000_000, 2.0) and not R.over(5_200_000, 5_000_000, 1.0))
print("%d failed" % len(bad))
sys.exit(1 if bad else 0)
