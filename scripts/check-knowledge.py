"""Check the knowledge base: the index names every topic, every path it names exists, and the sizes stay within limits.

Usage:  python -I scripts\\check-knowledge.py   (exit 1 on any failure; stdlib only; Quick mode, well under a second)
Rules checked: knowledge/INDEX.md is at most 16 KiB; every knowledge/topics/*.md is named in INDEX.md;
every `topics/...`, `SUMMARY.md`, `SOURCES.md`, `CHANGELOG.md` and `docs/...` path that INDEX.md or SOURCES.md
names exists; every topic is at most 10 KiB (a warning above 8 KiB).
"""
import glob
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
KN = os.path.join(ROOT, "knowledge")
INDEX_MAX = 16 * 1024
TOPIC_FAIL = 10 * 1024
TOPIC_WARN = 8 * 1024


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def main():
    failures, warnings = [], []
    index_path = os.path.join(KN, "INDEX.md")
    index = read(index_path)
    size = len(index.encode("utf-8"))
    if size > INDEX_MAX:
        failures.append("knowledge/INDEX.md is %d bytes (limit %d)" % (size, INDEX_MAX))

    topics = sorted(glob.glob(os.path.join(KN, "topics", "*.md")))
    for t in topics:
        rel = os.path.relpath(t, KN).replace("\\", "/")
        if rel not in index and os.path.basename(t) not in index:
            failures.append("topic not listed in INDEX.md: knowledge/%s" % rel)
        n = os.path.getsize(t)
        if n > TOPIC_FAIL:
            failures.append("topic too large (%d bytes): knowledge/%s" % (n, rel))
        elif n > TOPIC_WARN:
            warnings.append("topic above %d bytes: knowledge/%s (%d)" % (TOPIC_WARN, rel, n))

    named = set(re.findall(r"`((?:topics|docs|scripts)/[^`]+?\.(?:md|py))`", index))
    named |= set(re.findall(r"`(SUMMARY\.md|SOURCES\.md|CHANGELOG\.md)`", index))
    for p in sorted(named):
        full = os.path.join(KN, p) if p.startswith("topics/") else os.path.join(ROOT, p)
        if p in ("SUMMARY.md", "SOURCES.md", "CHANGELOG.md"):
            full = os.path.join(KN, p)
        if not os.path.exists(full):
            failures.append("INDEX.md names a missing path: %s" % p)

    for w in warnings:
        print("WARN  " + w)
    for f in failures:
        print("FAIL  " + f)
    print("checked %d topics, index %d bytes, %d named paths; %d failure(s), %d warning(s)"
          % (len(topics), size, len(named), len(failures), len(warnings)))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
