"""One record per driving run: everything a later cause analysis needs, under one id that no later session overwrites.

events_live.log, live_status.json and signals_live.csv are rewritten by every session, so the learner's decisions of most sessions before
2026-12-17 are gone (plan 12, sections 54 to 56). RunRecord writes beside them, in the same folder:
    events_<id>.log     every live event (shifts, learned factors, incident cuts, governor actions), flushed line by line
    run_<id>.json       options, code version, log file names, fuel at the start, at each lap and at the end, the laps and the outcome;
                        written at the start and after each lap, so a run that is stopped or crashes still leaves its record
Only the standard library; a write that fails never stops a drive."""
import json
import os
import re
import subprocess
import time
from pathlib import Path


def version(root):
    """The commit the code runs from, with + when tracked files differ from it."""
    try:
        run = lambda *a: subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True, timeout=5, check=True).stdout.strip()
        return run("rev-parse", "--short", "HEAD") + ("+" if run("status", "--porcelain", "--untracked-files=no") else "")
    except (OSError, subprocess.SubprocessError):
        return None


class RunRecord:
    def __init__(self, folder, options, root=None, stamp=None):
        self.folder, base = Path(folder), stamp or time.strftime("%Y%m%d_%H%M%S")
        self.id, n = base, 1
        while (self.folder / ("run_%s.json" % self.id)).exists() or (self.folder / ("events_%s.log" % self.id)).exists():
            n += 1
            self.id = "%s_%d" % (base, n)
        self.data = {"id": self.id, "started": time.strftime("%Y-%m-%d %H:%M:%S"), "version": version(root) if root else None,
                     "options": {k: (str(v) if isinstance(v, Path) else v) for k, v in options.items() if not k.startswith("_")},
                     "files": {"events": "events_%s.log" % self.id}, "fuel_start": None, "fuel_end": None, "laps": [], "outcome": "running"}
        self.ev = None
        try:
            self.ev = (self.folder / self.data["files"]["events"]).open("x", encoding="utf-8", buffering=1)
        except OSError:
            pass
        self.write()

    def event(self, line):
        try:
            if self.ev is not None:
                self.ev.write(line)
        except (OSError, ValueError):
            pass

    def file(self, kind, path):
        if path is not None:
            self.data["files"][kind] = Path(str(path)).name

    def fuel(self, litres):
        """A reading: the first is the start, the latest the end (a reading of None is no reading, not an empty tank)."""
        if litres is not None:
            if self.data["fuel_start"] is None:
                self.data["fuel_start"] = round(float(litres), 2)
            self.data["fuel_end"] = round(float(litres), 2)

    def lap(self, row):
        self.data["laps"].append(dict(row))
        self.write()

    def write(self):
        try:
            text = json.dumps(self.data, default=str, indent=1)
            text = re.sub(r"(?i)([A-Z]:[\\/]+Users[\\/]+)[^\\/\"]+", r"\1<user>", text)
            tmp = self.folder / ("run_%s.json.tmp" % self.id)
            tmp.write_text(text, encoding="utf-8")
            os.replace(tmp, tmp.with_suffix(""))
        except (OSError, TypeError, ValueError):
            pass

    def close(self, outcome=None):
        self.data["outcome"], self.data["ended"] = outcome or "ended", time.strftime("%Y-%m-%d %H:%M:%S")
        self.write()
        if self.ev is not None:
            self.ev.close()
            self.ev = None
