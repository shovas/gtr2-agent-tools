r"""Import numba from inside this repository (shared by `horizon/rollout_nb.py` and `limits_nb.py`).

numba imports the third-party `coverage` package; the repository has its own `scripts/gtr2_ui/coverage.py` (a report script that prints on import),
which shadows it whenever gtr2_ui is on sys.path (it is, in the driver and the worker). `import_numba()` imports with every directory that holds a
`coverage.py` taken off the path, and puts things back. It raises when numba is not installed or its runtime (the x64 Microsoft Visual C++
2015-2022 runtime on Windows) is missing: callers catch that and keep their plain Python or numpy version (docs/script-conventions.md, "Compile hot code").
"""
import os
import sys


def import_numba():
    saved_path, saved_mod = list(sys.path), sys.modules.get("coverage")
    sys.path[:] = [e for e in sys.path if not os.path.exists(os.path.join(e or ".", "coverage.py"))]
    if saved_mod is not None and not hasattr(saved_mod, "types"):
        del sys.modules["coverage"]
    try:
        import numba
        return numba
    finally:
        sys.path[:] = saved_path
        if saved_mod is not None and "coverage" in sys.modules and not hasattr(sys.modules["coverage"], "types"):
            sys.modules["coverage"] = saved_mod
