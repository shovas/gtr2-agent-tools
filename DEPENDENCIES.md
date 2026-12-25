# Dependencies

What to install for the tools in this repository to work fully. `python scripts\gtr2-setup.py --check-deps` prints this list with what it finds on your machine (and the guided setup shows it at the start); nothing is installed or changed by that check.

## What you need on the machine

| Need | Version | Required for | Notes |
|---|---|---|---|
| Windows | 10 or 11 | everything | The tools drive Win32 windows, scancode input and a Windows-only game. |
| GTR 2 - FIA GT Racing Game | the Steam release (app id 8790), or another install of the same game | everything | A 32-bit DirectX 9 game. The tools never contain game files: point them at the folder that holds `GTR2.exe`. |
| Windows PowerShell | 5.1 (ships with Windows) | launcher, resolution tool, setup steps | `gtr2-launch.ps1`, `gtr2-set-resolution.ps1`, `Tools\DocumentsGTR2.ps1`. |
| Python | 3.11 or newer | all Python tools, setup | Install from python.org or the Microsoft Store; "Add to PATH" helps. |
| git | any recent Git for Windows | reverting the game's profile files after tests, game-folder tracking | Setup can `git init` the game folder. Without git the suite cannot revert game-written files. |
| Game runtimes | the ones the game's own installer provides (DirectX 9, VC++ 2010 x86) | starting the game | If the game does not start, reinstall its redistributables (Steam: verify the game files). |
| Visual C++ 2015-2022 Redistributable, **x64** (optional) | 14.x (`vc_redist.x64.exe`, https://aka.ms/vs/17/release/vc_redist.x64.exe) | the compiled `horizon` controller: numba and llvmlite load `MSVCP140.dll` from it (Python itself ships only `VCRUNTIME140`). Without it `import numba` fails with "DLL load failed while importing _typeconv" and the controller falls back to numpy (about 11 ms a solve instead of about 2 ms) | Installed on the development machine on 2026-12-06 and verified (numba imports, results equal to numpy). Needs administrator rights; restart if the installer asks. |
| Visual C++ 2015-2022 Redistributable, x86 (optional) | 14.x (`vc_redist.x86.exe`) | nothing in this repository needs it today; recorded because 32-bit programs (the game and some of its tools) may | Installed on the development machine alongside the x64 one. |
| Visual C++ 2013 Redistributable, x86 and x64 (optional) | 12.0 (`vcredist_x86.exe`, `vcredist_x64.exe`) | nothing in this repository needs it today; recorded because older game components and other programs may (`msvcp120.dll`) | Installed on the development machine (both). |
| vJoy (optional) | 2.1.8 or compatible (for example the maintained fork at https://github.com/njz3/vJoy) | hands-free analog driving (`gtr2-drive-lap.py --input analog`, `gtr2-lap-check.py`) | A kernel driver: install it once with administrator rights. Configure device 1 with the X, Y, Z and Rx axes and 2 buttons, and bind the game profile's controls to it (steering X, Accelerate button 6, Brake button 8, shifts on buttons 1 and 2). See `docs/analog-driving.md`. Everything else works without vJoy. |

## Python packages (installed into `scripts\.venv`)

`python scripts\gtr2-setup.py` creates the environment and installs `scripts\requirements.txt`. By hand:

```powershell
python -m venv scripts\.venv
scripts\.venv\Scripts\pip install -r scripts\requirements.txt
```

| Package | Pinned | Used by | Required? |
|---|---|---|---|
| numpy | 2.5.4 | page recognition (`gtr2_ui/pagerec.py`), pause-menu reader, `gtr2-nav.py`, the suite; the car identification (`gtr2-vehicle-id.py`, `gtr2-fulllog-check.py`, `gtr2_driving/horizon/`, `test_horizon.py`) | yes, for navigation, the suite and the car identification |
| pillow | 13.0.0 | the same (image handling, baselines, diagnostic pictures) | yes, for navigation and the suite |
| mss | 10.2.0 | screen capture in `gtr2-nav.py` | yes, for navigation and the suite |
| capstone | 5.0.9 | disassembly in the crash report (`gtr2-crash-report.py`) | optional: the report works without it, minus the disassembly |
| pefile | 2024.8.26 | PE section names in the crash report | optional, same |
| scipy | 1.18.1 | constrained optimisation for plan L's minimum-time racing lines (`gtr2-mintime.py` and the whole-lap optimiser to come) | optional; installed 2026-12-14 at the user's request. Without it the minimum-time tools use their numpy search |
| casadi | 3.8.2 | offline experiments with whole-lap minimum-time lines (plan L section 41); no tool in the repository imports it yet; brings the Ipopt solver | optional; installed 2026-12-15 at the user's request. A test problem solves on Python 3.15.2; no tool imports it |
| scikit-learn | 1.10.0 | nothing yet: reserved for learning where the car differs from its model, with a confidence for each estimate (plan L) | optional; installed 2026-12-16 at the user's request; a test regression works. No tool imports it |
| polars | 2.2.0 (`rtcompat`) | nothing yet: reserved for reading the full logs (a 30 MB log with every column as numbers in 0.12 s against 1.8 s in plain Python; 7.6 MB as parquet) | optional; installed 2026-12-16 at the user's request. The `rtcompat` extra is needed on processors without AVX2: the plain build crashed on the test machine. No tool imports it |
| cma | 4.6.0 | nothing yet: reserved for tuning several noisy settings together | optional; installed 2026-12-16 at the user's request; a test problem solves. No tool imports it |
| matplotlib | 3.11.2 | the plot of a new line between its limits (`gtr2-optimum-plan.py --book`, `line.png`) | needed only for that mode; installed 2026-12-16 at the user's request |
| numba (with llvmlite 0.50.0) | 0.68.1 | compiled hot loops, the default path wherever it applies (docs/script-conventions.md, "Compile hot code"): the `horizon` controller's rollout (`gtr2_driving/horizon/rollout_nb.py`: a solve of 2.6 ms instead of 11 ms) and the geometric track-limit test of the driver's loop (`gtr2_driving/limits_nb.py`: 22 us instead of 1.9 ms per call, the driver's CPU from 26 to 9 percent of a core) | optional, installed 2026-12-06 at the user's request and working. **Needs the Visual C++ 2015-2022 x64 runtime (`MSVCP140.dll`, see the table above)**; without it `import numba` fails with "DLL load failed while importing _typeconv" and each compiled part falls back to its Python or numpy reference (slower, same answers) |

Everything else (the launcher, the resolution tool, the weather and file tools, the telemetry lap driver, the setup script, the crash-dump reader) uses only the standard library and PowerShell. `gtr2-setup.py` itself must stay standard-library only: it runs before the environment exists.

Adding a dependency: pin the exact version in `scripts\requirements.txt`, say in the script's header what it adds, keep optional extras optional (import inside a `try`), and add a row here. Run Python tools with `-I` (isolated mode).

## Which feature needs what

| Feature | Needs |
|---|---|
| Launch the game safely, set the window size (`gtr2-launch.ps1`, `gtr2-set-resolution.ps1`) | Windows, PowerShell 5.1, the game |
| Menu navigation, the full navigation suite, hover and control checks | the above + Python 3.11+, numpy, pillow, mss, git |
| Telemetry lap driving with the keyboard | the above (no vJoy) |
| Analog driving (`--input analog`, `gtr2-lap-check.py`) | the above + vJoy |
| Car identification from signal logs (`gtr2-vehicle-id.py`, `test_horizon.py`) | Python, numpy, recorded signal logs and the game's car and track files (no game run, no vJoy) |
| `optimum` driving model (planned; `docs/optimum-implementation-plan.md`) | Python, numpy, numba, the game's car and track files; no new package for the first stage (CasADi for the optional second stage is installed since 2026-12-15, not used yet) |
| Weather forcing, file watching | Python (standard library) |
| Crash reports (`gtr2-crash-report.py`) | Python; capstone and pefile for the full report |
