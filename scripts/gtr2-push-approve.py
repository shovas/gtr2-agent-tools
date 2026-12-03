r"""Give the explicit go-ahead for ONE push (docs/publishing.md). Run by the user, never by an agent.

    python -I scripts\gtr2-push-approve.py [--remote origin] [--branch main]

Shows what would be pushed, then writes `.git/push-approval.json` for exactly the current commit and branch. The pre-push hook
(`scripts/pre-push-check.py`) accepts it once, for 30 minutes, and deletes it. Nothing is pushed here.
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def git(*a):
    return subprocess.run(["git"] + list(a), cwd=str(ROOT), capture_output=True, text=True).stdout.strip()


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--remote", default="origin")
    ap.add_argument("--branch", default="main")
    a = ap.parse_args()
    sha = git("rev-parse", "HEAD")
    commits = git("log", "%s/%s..HEAD" % (a.remote, a.branch), "--oneline")
    print("Remote: %s (%s)" % (a.remote, git("remote", "get-url", a.remote)))
    print("Would push %d commit(s) to %s/%s:" % (len(commits.splitlines()) if commits else 0, a.remote, a.branch))
    print(commits or "(nothing)")
    if not commits:
        return 1
    tok = {"sha": sha, "ref": "refs/heads/%s" % a.branch, "created": time.time()}
    gd = Path(git("rev-parse", "--absolute-git-dir"))
    (gd / "push-approval.json").write_text(json.dumps(tok), encoding="utf-8")
    print("\nApproved for %s, valid 30 minutes, one push. Now run: git push %s %s" % (sha[:10], a.remote, a.branch))
    return 0


if __name__ == "__main__":
    sys.exit(main())
