r"""The git pre-push hook of this repository: docs/publishing.md as code, so that no person and no agent has to remember it.

git runs it (through `.githooks/pre-push`, installed by `scripts/gtr2-install-hooks.py`) with one line on stdin per ref to push:
`<local ref> <local sha> <remote ref> <remote sha>`. It blocks the push (exit 1) unless ALL of these hold:

  1. no ref is deleted, no tag is pushed, and every update is a fast-forward (no force push, no rewritten history);
  2. (optional, off by default; set GTR2_PUSH_REQUIRE_APPROVAL=1 to turn it on) a human approval exists for exactly this commit
     and ref: `.git/push-approval.json`, written by `scripts/gtr2-push-approve.py`, at most 30 minutes old, single use;
  3. the offline tests pass (`scripts/test_nav_guards.py`);
  4. the privacy scanner finds no BLOCK (`scripts/publish-check.py`);
  5. the changelog needs no tag (`scripts/changelog.py --check`).

By default the checks decide (owner decision, 2026-12-03: approved if the checks pass). The user's go-ahead in conversation stays the rule for
an agent (docs/publishing.md); the hook does not see the conversation. Only the user may bypass the hook, with `git push --no-verify`.
Standard library plus git only.
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ZERO = "0" * 40
APPROVAL_NAME = "push-approval.json"
APPROVAL_MAX_AGE_S = 30 * 60


def git(args, cwd=None):
    return subprocess.run(["git"] + args, cwd=str(cwd or ROOT), capture_output=True, text=True)


def git_dir(cwd=None) -> Path:
    r = git(["rev-parse", "--absolute-git-dir"], cwd)
    return Path(r.stdout.strip())


def structural_problems(lines, cwd=None):
    """Delete, tag and non-fast-forward pushes: the rules that need no human."""
    problems = []
    for ln in lines:
        parts = ln.split()
        if len(parts) != 4:
            continue
        lref, lsha, rref, rsha = parts
        if lsha == ZERO:
            problems.append("%s: deleting a remote ref needs the user's separate explicit yes (docs/publishing.md)" % rref)
            continue
        if lref.startswith("refs/tags/") or rref.startswith("refs/tags/"):
            problems.append("%s: tags and releases are not pushed unless the user asked for that (docs/publishing.md)" % rref)
            continue
        if rsha != ZERO:
            if git(["cat-file", "-e", rsha + "^{commit}"], cwd).returncode != 0:
                problems.append("%s: the remote tip %s is not known locally: cannot show this is a fast-forward (fetch first)" % (rref, rsha[:10]))
            elif git(["merge-base", "--is-ancestor", rsha, lsha], cwd).returncode != 0:
                problems.append("%s: not a fast-forward (a force push or rewritten history needs the user's separate explicit yes)" % rref)
    return problems


def approval_problems(lines, cwd=None, now=None):
    """The user's explicit go-ahead: a fresh token for exactly this commit and ref."""
    path = git_dir(cwd) / APPROVAL_NAME
    if not path.exists():
        return ["no push approval: the user runs `python -I scripts/gtr2-push-approve.py` to give the go-ahead for this push (agents never do)"]
    try:
        tok = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ["the push approval file is unreadable: ask the user to approve again"]
    now = time.time() if now is None else now
    if now - float(tok.get("created", 0)) > APPROVAL_MAX_AGE_S:
        return ["the push approval is older than %d minutes: ask the user to approve again" % (APPROVAL_MAX_AGE_S // 60)]
    problems = []
    for ln in lines:
        parts = ln.split()
        if len(parts) != 4 or parts[1] == ZERO:
            continue
        _, lsha, rref, _ = parts
        if tok.get("sha") != lsha or tok.get("ref") != rref:
            problems.append("%s: the approval is for %s %s, not for %s: the user must approve this commit" % (rref, tok.get("ref"), str(tok.get("sha"))[:10], lsha[:10]))
    return problems


def run_checks():
    py = str(ROOT / "scripts" / ".venv" / "Scripts" / "python.exe")
    if not Path(py).exists():
        py = sys.executable
    steps = [("offline tests", [py, "-I", "scripts/test_nav_guards.py"]),
             ("privacy scanner", [py, "-I", "scripts/publish-check.py"]),
             ("changelog check", [py, "-I", "scripts/changelog.py", "--check"])]
    problems = []
    for name, cmd in steps:
        r = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
        if r.returncode != 0:
            tail = (r.stdout + r.stderr).strip().splitlines()[-6:]
            problems.append("%s failed:\n    %s" % (name, "\n    ".join(tail)))
        else:
            print("pre-push: %s ok" % name)
    return problems


def evaluate(lines, cwd=None, now=None, checks=True, require_approval=None):
    if require_approval is None:
        require_approval = os.environ.get("GTR2_PUSH_REQUIRE_APPROVAL") == "1"
    problems = structural_problems(lines, cwd)
    if require_approval and not problems:
        problems += approval_problems(lines, cwd, now)
    if not problems and checks:
        problems += run_checks()
    return problems


def main():
    lines = [ln for ln in sys.stdin.read().splitlines() if ln.strip()]
    if not lines:
        return 0
    problems = evaluate(lines)
    if problems:
        print("pre-push: BLOCKED (docs/publishing.md)", file=sys.stderr)
        for p in problems:
            print("  - " + p, file=sys.stderr)
        return 1
    (git_dir() / APPROVAL_NAME).unlink(missing_ok=True)      # a token, if one was written, is single use
    print("pre-push: all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
