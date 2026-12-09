r"""The fourth driving model `optimum` (design `docs/fourth-model-plan.md`, mission plan `docs/optimum-implementation-plan-7.md`).

Modules (built card by card, plan G section 14.5):
    qp.py         box-constrained quadratic programme with a periodic banded Hessian (ADMM; numba with a plain reference)
    surface.py    surface classes beyond each line, from the game's own track files at runtime (plan G gap G12)
    corridor.py   per-metre limits for the car's centre, the exact four-tyre check
    carbook.py    the car from its own game files
    trajectory.py stage A: speed profile and convex path update
Needs numpy (pinned); numba optional (the plain path is the reference and the fallback, and says so).
"""
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_PARENT = os.path.dirname(_HERE)          # scripts/gtr2_driving: numba_import, limits, trackmap
if _PARENT not in sys.path:
    sys.path.insert(0, _PARENT)
