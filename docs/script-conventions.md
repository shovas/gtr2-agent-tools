# Script conventions and deterministic tooling

Read this before writing or changing any script. Moved verbatim from `CLAUDE.md`.

## Prefer deterministic local tooling over inference

Goal: minimize AI token usage and spend. Inference is the expensive, non-repeatable path; a script is cheap, repeatable, and verifiable. Use inference for judgment and code for everything mechanical.

### Before starting any task

1. Check `scripts/README.md` for an existing script that does the job. If one exists, run it.
2. If not, check whether a standard local tool does it: `rg`, `sed`, `awk`, `jq`, `find`, `git`, the project's formatter, linter, test runner, and build tools.
3. Only work through the task directly if neither applies.

### When to write a script

Write a script when the task is deterministic (same input, same output) and at least one of these is true:

- It is likely to recur.
- It touches more than a handful of files or records.
- Doing it by hand would mean reading large files into context.

Typical cases: bulk renames, mechanical refactors, format conversions, data extraction, report generation, log analysis, validation checks, scaffolding.

Do not script tasks that need judgment (design decisions, ambiguous requirements, prose, code review), or one-off tasks where writing the script costs more than doing the work.

### Script conventions

- Save to `scripts/` with a descriptive name and a header comment giving purpose, usage, and an example.
- Take inputs as arguments; no hardcoded paths.
- Make scripts idempotent, with a `--dry-run` flag for anything that modifies or deletes.
- Exit non-zero with a clear message on failure.
- Add a one-line entry to `scripts/README.md`.
- Dependencies are allowed when they earn their place (more information or options than the standard library gives): pin the exact version in `scripts/requirements.txt`, install into `scripts/.venv`, and say in the script header what the dependency adds. Prefer the standard library when it is equally good, and keep optional extras optional (import inside a try) so a tool still runs without them.

### Compile hot code (user, 2026-12-06)

A Python script or module that runs at high CPU is compiled before it is used for real, not after the fan complains. "High" means a loop that must keep a rate (the 100 Hz driver and its solvers) or any worker that holds a core for minutes.

- **Order of work:** profile first (`cProfile`, as `scripts/gtr2-solve-profile.py` does), then compile the hot loops with numba (`@njit(cache=True)`), not the whole script. Only if numba cannot reach the cost, consider C or Rust (needs a compiler the user installs; `docs/horizon-human-model-program.md`, P2b/c).
- **The compiled path is the default.** Keep the plain numpy or Python version as the reference and the fallback behind a switch (`use_numba=False`, `--no-numba`), never as the default.
- **Prove equivalence.** Freeze costs from the reference code and check the compiled code against them (`gtr2-solve-profile.py --save/--check`, `test_horizon.py` `check_numba`), with a tolerance and a skip when numba is unavailable.
- **Make a fallback loud.** A tool that can fall back prints which path it took at start (the shadow worker does), so a slow run is not mistaken for a slow design.
- **Dependencies:** numba and llvmlite are pinned in `scripts/requirements.txt` and need the VC++ 2015-2022 x64 runtime (`DEPENDENCIES.md`); say in the header what numba adds. Beware `scripts/gtr2_ui/coverage.py`, which shadows the `coverage` package numba imports (`horizon/rollout_nb.py`, `_import_numba`).
- **Measure after:** record solve time, driver CPU and loop period in the program doc (section 12), not only the speed-up of the kernel.

### Keep context small

- Search and filter instead of reading whole files.
- Limit command output (`head`, `tail`, `wc`, `jq`) and summarize rather than dump.
- Verify with deterministic checks (tests, `diff`, lint, exit codes) rather than re-reading output.
- Do not spawn subagents for work a command can do.

### Close the loop
