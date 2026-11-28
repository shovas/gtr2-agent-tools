# Game install, setup script, default environment, and the start-up crash (2026-11-10 to 11-22)

Sources: `docs/setup-and-config.md`, `docs/game-install.md`, `docs/crash-and-compat-layer.md` (all read 2026-11-28).

## The install (`docs/game-install.md`)
- Fact: the game folder is an installed copy of the Steam release (app id 8790; 32-bit, DirectX 9). It is a git repository with no build, test or lint tools. The binaries are closed-source and read-only in practice.
- Fact: `Config.ini` (written by `GTR2Config.exe`) maps the game's directories (`SAVEDIR=UserData\`, `TRACKSDIR=LOCATIONS\`, `VEHICLESDIR=TEAMS\`, and others) and holds the graphics settings.
- Fact: `GameData/` holds game modes (`.gdb` plus UI `.txt`), tracks (`Locations/`, with `.gtr`, `.AIW` racing lines per layout, thumbnails), cars (`Teams/`), tyres (`.tyr`), drivers (`Talent/`), championships and driving-school lessons.
- Fact: `UserData/<Profile>/` is user save data: never delete or overwrite it.
- Fact: `Documents\GTR2` is shared with any other GTR2 install on the machine. A snapshot is kept in `_DocumentsGTR2/`; check drift with `Tools/DocumentsGTR2.ps1` before and after anything that launches the game (`Config.ini` and `sysinfo.txt` are rewritten on every GTR2Config start).
- Fact: `Support/` holds the dedicated-server and hosting notes (read before changing server setup).

## The setup script (`docs/setup-and-config.md`, 2026-11-13)
- Built: `scripts/gtr2-setup.py` detects the Steam install, profiles, work area and display scale, vJoy, git, and `Documents\GTR2`. It writes `gtr2-tools.json` (game root, resolution, profile, shader), creates the venv, initialises the game folder's git, runs the bootstrap launch when there is no local config, sets and verifies the window size, runs preflight, and offers the suite. It shows a review before any change.
- Tested end to end (2026-11-13) with the game folder's config deleted first: bootstrap, window verified at 1280x720, preflight OK, config byte-identical to the committed one, `Documents\GTR2` unchanged.
- Not tested: a machine without Steam or vJoy; a game folder that is not a git repository; the venv step; `--suite` through setup.
- Game-folder instructions: `templates/game-folder-CLAUDE.md` is copied in (or written beside a foreign `CLAUDE.md` for the user's agent to merge). Never overwrites.

## The default environment (user requirement, 2026-11-22)
- Fact: the tools drive the game in Simulation mode with every driving assist off and no corner or pit-spot markers. `ENVIRONMENT` in `gtr2-setup.py` lists the profile keys. The lap runner writes the same values before every run.
- Fact: the driver reads only the car's telemetry, the track geometry and its limits; nothing in the lap driver reads the screen.
- Fact: lap times with the aids on are not comparable with those without them (the aids were worth about 3 s at equal push).

## The start-up crash and the compatibility layer (`docs/crash-and-compat-layer.md`, 2026-11-13)
- Fact: in a new game folder `GTR2.exe` crashed right after `VidMan::Enter()` with `VIDEOMODE=72`, while the Steam path ran. The Steam path carries the Windows compatibility entry `DWM8And16BitMitigation`; the new path had none. Setting the process environment variable `__COMPAT_LAYER=DWM8And16BitMitigation` stops the crash; `gtr2-launch.ps1` sets it by default.
- Fact (the crash, from a minidump): access violation reading address 8 at the game's own start-up code. The code looks up mode `index` 72 in a list of 54 entries, gets NULL, and dereferences it without a check.
- **Resolution of the VIDEOMODE puzzle (this supersedes the open question in `launcher-and-video-mode`):** the compatibility layer changes what Direct3D enumerates. With the layer, GTR2Config lists 44 entries (22 at 16 bit, then 22 at 32 bit); without it, 23 entries. The 16-bit block comes first with the layer, so the same 32-bit 1280x720 mode moves from index 18 (no layer) to index 72 (layer), a shift of 54. A mismatch breaks two ways: index 72 without the layer is out of range (the crash); index 18 with the layer points at a 16-bit mode, and the desktop switches to 1280x720. The dialog saves whichever index is right for the layer setting in force.
- Consequence: the launcher always sets the layer, so GTR2Config and the game agree; use 72 here; never mix an index saved under one setting with the other.
- Open (from the same doc): the 2026-11-10 runs where fresh copies switched the desktop at 18 with no layer entry were not explained by this model.
- Built: `scripts/gtr2-crash-report.py` (standard library reader of minidumps; the report is kept, the dump is deleted by the suite).
