#!/usr/bin/env python3
"""A frozen copy of the driver as it was when the pursuit follower was known to be good, so later work on the designed follower
cannot change what the pursuit follower is compared against.

What is frozen: the whole driver stack of commit 4f564e4 (scripts/gtr2-drive-lap.py, scripts/gtr2_driving/ with its track_params.json
and analog_tuned.json), as a git worktree under .reference/ (git-ignored) at an annotated tag. The runners (lap check, paired) stay
current; only the driver is taken from the frozen copy, through GTR2_DRIVER_SCRIPT (gtr2-paired.py --a-driver / --b-driver).

What is NOT frozen: the per-machine learned state (scripts/gtr2_driving/learned/, line_cache/) is git-ignored, so the frozen copy
starts with an empty one. The pursuit laps recorded on 28 Nov were driven with the live machine's learned maps of that day, which
cannot be recovered. A reference batch therefore has to be re-measured once with the frozen driver (docs/pursuit-reference.md).

Usage:
  python -I scripts\\gtr2-pursuit-ref.py setup        create the tag and the worktree (once)
  python -I scripts\\gtr2-pursuit-ref.py check        verify the tag, the worktree and the driver hash; exit 1 if anything moved
  python -I scripts\\gtr2-pursuit-ref.py driver       print the frozen driver's path (for GTR2_DRIVER_SCRIPT)
  python -I scripts\\gtr2-pursuit-ref.py reset-state  empty the frozen copy's learned maps, so every reference batch starts the same
Standard library only.
"""
from __future__ import annotations

import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
TAG = "pursuit-reference-2026-11-28"
COMMIT = "4f564e479a6204611ac8c1f0219b7682e05e1cb3"       # the last commit before the 28 Nov gear, brake-parameter and corner-lift driver changes
DRIVER_SHA256 = "ad324f8a52ac36571dc6014cca0366dd2d97ded93ad0a7a84735e145d5325f1e"      # scripts/gtr2-drive-lap.py at COMMIT
REF = ROOT / ".reference" / "pursuit-2026-11-28"
DRIVER = REF / "scripts" / "gtr2-drive-lap.py"
STATE = ("learned", "line_cache")


def git(*args: str, cwd: Path = ROOT) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True, check=False)


def tag_commit() -> str | None:
    r = git("rev-parse", "--verify", "--quiet", TAG + "^{commit}")
    return r.stdout.strip() if r.returncode == 0 else None


def link_runs(worktree: Path) -> None:
    """The driver writes its signal and shift logs into its own scripts/gtr2_ui/runs; a junction to the live runs folder puts them where the
    paired runner looks (without it a frozen driver's sessions are reported as having no signal log)."""
    live = HERE / "gtr2_ui" / "runs"
    mine = worktree / "scripts" / "gtr2_ui" / "runs"
    live.mkdir(parents=True, exist_ok=True)
    if mine.is_symlink() or (mine.exists() and mine.samefile(live)):
        return
    if mine.exists():
        for f in mine.iterdir():
            if f.is_file() and not (live / f.name).exists():
                shutil.copy2(f, live / f.name)
        shutil.rmtree(mine)
    subprocess.run(["cmd", "/c", "mklink", "/J", str(mine), str(live)], capture_output=True, text=True, check=False)


def at(commit: str) -> int:
    """A worktree of any commit under .reference/at-<short hash>, for a bisection (print its driver path); same log junction."""
    r = git("rev-parse", "--verify", "--quiet", commit + "^{commit}")
    if r.returncode:
        print("unknown commit %s" % commit, file=sys.stderr)
        return 1
    full = r.stdout.strip()
    wt = ROOT / ".reference" / ("at-" + full[:7])
    if not (wt / "scripts" / "gtr2-drive-lap.py").exists():
        wt.parent.mkdir(parents=True, exist_ok=True)
        w = git("worktree", "add", "--detach", str(wt), full)
        if w.returncode:
            print(w.stderr, file=sys.stderr)
            return 1
    link_runs(wt)
    print(wt / "scripts" / "gtr2-drive-lap.py")
    return 0


def setup() -> int:
    if git("cat-file", "-e", COMMIT + "^{commit}").returncode != 0:
        print("commit %s is not in this repository" % COMMIT[:7], file=sys.stderr)
        return 1
    if tag_commit() is None:
        r = git("tag", "-a", TAG, COMMIT, "-m", "Driver as it was when the pursuit follower was the known-good reference (28 Nov 2026). Do not move.")
        if r.returncode:
            print(r.stderr, file=sys.stderr)
            return 1
        print("tag %s created at %s" % (TAG, COMMIT[:7]))
    if not DRIVER.exists():
        REF.parent.mkdir(parents=True, exist_ok=True)
        r = git("worktree", "add", "--detach", str(REF), TAG)
        if r.returncode:
            print(r.stderr, file=sys.stderr)
            return 1
        print("worktree created at %s" % REF.relative_to(ROOT))
    link_runs(REF)
    return check()


def check() -> int:
    problems = []
    tc = tag_commit()
    if tc != COMMIT:
        problems.append("tag %s is %s, expected %s" % (TAG, (tc or "missing")[:7], COMMIT[:7]))
    if not DRIVER.exists():
        problems.append("the frozen driver is missing (run setup)")
    else:
        h = hashlib.sha256(DRIVER.read_bytes()).hexdigest()
        if h != DRIVER_SHA256:
            problems.append("the frozen driver's hash changed: %s" % h)
        head = git("rev-parse", "HEAD", cwd=REF).stdout.strip()
        if head != COMMIT:
            problems.append("the worktree is at %s, expected %s" % (head[:7], COMMIT[:7]))
        dirty = git("status", "--porcelain", cwd=REF).stdout.strip()
        if dirty:
            problems.append("the worktree has changes:\n" + dirty)
    for p in problems:
        print("PROBLEM:", p)
    if not problems:
        print("frozen driver ok: %s (commit %s, sha256 %s)" % (DRIVER, COMMIT[:7], DRIVER_SHA256[:12]))
    return 1 if problems else 0


def reset_state() -> int:
    base = REF / "scripts" / "gtr2_driving"
    if not base.exists():
        print("no frozen copy; run setup", file=sys.stderr)
        return 1
    for name in STATE:
        shutil.rmtree(base / name, ignore_errors=True)
    print("learned state of the frozen copy emptied (%s)" % ", ".join(STATE))
    return 0


def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "setup":
        return setup()
    if cmd == "check":
        return check()
    if cmd == "driver":
        print(DRIVER)
        return 0 if DRIVER.exists() else 1
    if cmd == "reset-state":
        return reset_state()
    if cmd == "link-runs":
        link_runs(REF)
        return 0
    if cmd == "at" and len(sys.argv) > 2:
        return at(sys.argv[2])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
