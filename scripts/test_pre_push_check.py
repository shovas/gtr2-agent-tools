r"""Offline tests of the pre-push gate (scripts/pre-push-check.py): throwaway git repositories, no network, no game, nothing pushed.

    scripts\.venv\Scripts\python.exe -I scripts\test_pre_push_check.py
"""
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("pre_push_check", HERE / "pre-push-check.py")
pp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pp)


def g(cwd, *a):
    r = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@users.noreply.github.com"] + list(a), cwd=str(cwd), capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


class Gate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        g(base, "init", "-q", "-b", "main", "work")
        self.w = base / "work"
        (self.w / "a.txt").write_text("1")
        g(self.w, "add", "a.txt")
        g(self.w, "commit", "-q", "-m", "docs: one")
        self.c1 = g(self.w, "rev-parse", "HEAD")
        (self.w / "a.txt").write_text("2")
        g(self.w, "commit", "-q", "-am", "docs: two")
        self.c2 = g(self.w, "rev-parse", "HEAD")
        self.gd = Path(g(self.w, "rev-parse", "--absolute-git-dir"))

    def tearDown(self):
        self.tmp.cleanup()

    def line(self, lsha, rsha, lref="refs/heads/main", rref="refs/heads/main"):
        return "%s %s %s %s" % (lref, lsha, rref, rsha)

    def approve(self, sha=None, ref="refs/heads/main", created=1000.0):
        (self.gd / "push-approval.json").write_text(json.dumps({"sha": sha or self.c2, "ref": ref, "created": created}))

    def test_fast_forward_passes_structure(self):
        self.assertEqual(pp.structural_problems([self.line(self.c2, self.c1)], self.w), [])
        self.assertEqual(pp.structural_problems([self.line(self.c2, pp.ZERO)], self.w), [])

    def test_force_push_blocked(self):
        g(self.w, "checkout", "-q", "-b", "other", self.c1)
        (self.w / "b.txt").write_text("x")
        g(self.w, "add", "b.txt")
        g(self.w, "commit", "-q", "-m", "docs: fork")
        other = g(self.w, "rev-parse", "HEAD")
        p = pp.structural_problems([self.line(other, self.c2)], self.w)
        self.assertTrue(p and "not a fast-forward" in p[0])

    def test_delete_and_tag_blocked(self):
        self.assertTrue(pp.structural_problems([self.line(pp.ZERO, self.c1)], self.w))
        self.assertTrue(pp.structural_problems([self.line(self.c2, pp.ZERO, "refs/tags/v1", "refs/tags/v1")], self.w))

    def test_unknown_remote_tip_blocked(self):
        self.assertTrue(pp.structural_problems([self.line(self.c2, "1" * 40)], self.w))

    def test_no_approval_blocked(self):
        p = pp.approval_problems([self.line(self.c2, self.c1)], self.w, now=1100.0)
        self.assertTrue(p and "no push approval" in p[0])

    def test_matching_fresh_approval_passes(self):
        self.approve()
        self.assertEqual(pp.approval_problems([self.line(self.c2, self.c1)], self.w, now=1100.0), [])

    def test_stale_approval_blocked(self):
        self.approve()
        p = pp.approval_problems([self.line(self.c2, self.c1)], self.w, now=1000.0 + pp.APPROVAL_MAX_AGE_S + 1)
        self.assertTrue(p and "older than" in p[0])

    def test_approval_for_another_commit_or_ref_blocked(self):
        self.approve(sha=self.c1)
        self.assertTrue(pp.approval_problems([self.line(self.c2, self.c1)], self.w, now=1100.0))
        self.approve(ref="refs/heads/other")
        self.assertTrue(pp.approval_problems([self.line(self.c2, self.c1)], self.w, now=1100.0))

    def test_evaluate_stops_at_first_failing_stage(self):
        self.assertTrue(pp.evaluate([self.line(pp.ZERO, self.c1)], self.w, checks=False)[0].startswith("refs/heads/main: deleting"))
        self.assertEqual(pp.evaluate([self.line(self.c2, self.c1)], self.w, checks=False, require_approval=False), [])     # default: the checks decide
        self.assertTrue("no push approval" in pp.evaluate([self.line(self.c2, self.c1)], self.w, now=1100.0, checks=False, require_approval=True)[0])
        self.approve()
        self.assertEqual(pp.evaluate([self.line(self.c2, self.c1)], self.w, now=1100.0, checks=False, require_approval=True), [])


if __name__ == "__main__":
    unittest.main()
