# Launcher, configuration and VIDEOMODE (2026-11-10 to 11-13)

Source: `docs/launcher-and-config.md`, all 151 lines (read 2026-11-28). Summary; the sections are named.

## Why a launcher (sections "Launching with gtr2-launch.ps1", "Relative data paths")
- Fact: an unelevated `GTR2.exe` always reads `Documents\GTR2\Config.ini`. No `config=`, `-config=`, `+config=` or `-basepath` argument changed that (nine runs, 2026-11-10). The arguments reach the game (its trace echoes them) but select nothing.
- Fact: data paths in `Documents\GTR2\Config.ini` may be relative to the install (`LOGDIR=USERDATA\LOG\`, `REPLAYDIR=REPLAYDATA\`, `TIMETRIALDIR=TIMETRIAL\`, `DRIVINGSCHOOLDIR=GAMEDATA\DRIVINGSCHOOL\`). The game keeps them only if the Documents subfolders exist (even empty); otherwise it rebuilds the tree and rewrites the paths to absolute ones.
- Built: `scripts/gtr2-launch.ps1` swaps in the game folder's own config for the run, refuses when another GTR2 runs or a lock is held, always restores and verifies `Documents\GTR2` (SHA-256), and keeps a state file (process ids) so stale locks and orphans are cleaned by fact, not by waiting (`-Reap`, `-Restore`).
- Fact: only one GTR2 runs at a time. A second copy shows "GTR2 1.1000 has crashed" within 10 to 25 s and writes a minidump; it never runs alongside.
- Fact: the launcher's escape detector lists any file the game writes outside the install; a whole race was verified to stay inside the install.

## Clean-slate start (2026-11-10)
- Fact: with no `Documents\GTR2` the game writes a fullscreen default config, starts `GTR2Config` by itself, creates a placeholder profile (`PlayerNameNeverUsed`), and asks for a driver name on EXIT once (not reproduced later).
- Fact: a new profile's control defaults are keyboard (Accelerate A, Brake Z, Clutch Q), with the vJoy bindings absent. Creating a profile: type the name with hardware scancodes (`SendKeys` does nothing).

## Video mode: the 18 versus 72 question (2026-11-10, unresolved)
- Fact: on this machine `VIDEOMODE=18` with windowed mode switched the whole desktop to 1280x720 every time (six reproductions); `VIDEOMODE=72` opened a normal window (outer 320,180 to 1606,929). The same index that worked elsewhere did not work here.
- Fact: the difference is not in the compatibility layer (it is added by Windows after the first 18 attempt, so it is a consequence), the executable (two bytes differ), the plugins, the config values, the profile files, the launch method, or the session. A copy of the other folder's whole tree still switched the desktop at a new path. Only the other install's original path gave a window.
- Conclusion: a window at one location does not imply a window at another. A pinned `VIDEOMODE` must be verified at the path the game will run from. Not a general rule about indexes (only index 18 was tested at other paths).
- Fact: the dialog's list has 23 or 44 entries depending on the day (cause unknown). Index 18 is a 16-bit entry in the 44-entry list; 72 = 18 + 54 is the same 1280x720 mode in the 32-bit block. The +54 is an observation, not a proven layout.

## Resolution tool (`gtr2-set-resolution.ps1`, 2026-11-10 to 11-13)
- Fact: the dialog route can save the wrong index (18 for 1280x720 here), so the tool launches the game after saving and measures the window (client exactly the requested size, desktop unchanged). Any failure restores the previous config.
- Fact: drop-downs are chosen by their text, never by position (`-Dropdowns` lists them: video driver 1 option; resolution 44; refresh 60, 59 or 50 Hz; shader Auto, DirectX 9, 8, 7). Tested: `DirectX 9` selected and saved, then reset to Auto.
- Built: a scale-aware fit check (DPI scale multiplies the window size; only 100% was run on real hardware). `-Status` reports the last verified launch from `config\resolution-verified.json` and says NOT READY if the config or the path has changed.
- Fact: after an OK in the dialog, `GTR2Config` rewrites the config without `[AUTOLAUNCH]`; the launcher does not adopt that.

## Launcher hardening (2026-11-10 to 11-12)
- Fact: `-KillAfter` and the wait loop act only on the launcher's own process tree (earlier they killed any GTR2 by name, which would have stopped another session's game).
- Fact: before restoring, the launcher waits for foreign GTR2 processes (`-WaitOthers`, default 120 s); if one is still running it keeps the backup and exits 2.
- Fact: the default restore reverts only what the launcher changed and reports other files; `-Strict` restores byte for byte.
- Fact: a stuck launcher once lost an all-layout batch; the cause was not found, and the suite's wait now calls `-Reap`.

## Other facts
- Fact: time acceleration is the K key in this profile (the profile binds it per profile; `x` was unbound here). An autopilot 3-lap race takes about 35 s of real time with K against about 11 minutes without, and the result is the same (deterministic).
- Fact: Time Trial lap saving was not tested (the Time Trial pause menu has no Autopilot row, so no lap can be driven hands-free there). Driving School progress was not tested either.
- Fact: a `SDNDTG.DYN` and the movie file change the game's unlock and intro (see the UI navigation topic).
- Fact: the setup script asks for the shader level (`--shader`, default Auto); `DirectX 9` was tested and reset.
- Still open: the other install's different VIDEOMODE result; fullscreen; other machines; a real second session racing the launcher; whether the window size depends on the path (it did, for index 18).

## Resolved (2026-11-28, from `docs/crash-and-compat-layer.md`)
- The "18 versus 72" question is explained by the compatibility layer: it changes the mode list (16-bit entries first, a shift of 54), so the same mode has index 18 without the layer and 72 with it. Index 72 without the layer is out of range (the start-up crash). See `game-install-setup-and-crash.md`.
- The remaining open point is the 2026-11-10 runs in which fresh copies switched the desktop at 18 without a layer entry.
