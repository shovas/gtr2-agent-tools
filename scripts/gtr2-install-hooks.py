r"""Install the repository's git hooks: point `core.hooksPath` at the tracked `.githooks/` folder (docs/publishing.md).

    python -I scripts\gtr2-install-hooks.py [--status]

Per clone, once. `--status` only reports. Uninstall with `git config --unset core.hooksPath`.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def git(*a):
    return subprocess.run(["git"] + list(a), cwd=str(ROOT), capture_output=True, text=True)


def main():
    cur = git("config", "--local", "--get", "core.hooksPath").stdout.strip()
    if "--status" in sys.argv:
        print("core.hooksPath = %s" % (cur or "(not set: the pre-push gate is NOT active)"))
        return 0 if cur == ".githooks" else 1
    git("update-index", "--chmod=+x", ".githooks/pre-push")
    git("config", "--local", "core.hooksPath", ".githooks")
    print("core.hooksPath = .githooks: the pre-push gate is active")
    return 0


if __name__ == "__main__":
    sys.exit(main())
