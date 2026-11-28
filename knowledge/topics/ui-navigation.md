# UI navigation: navigator, tours, suite, guards, start-up delay, weather, lap runner

Source: `docs/ui-navigation.md`, all 155 lines (read 2026-11-28). Summary; the sections are named in the source and each has dated measurements.

## Timing (2026-11-10 to 11-11)
- Fact: a verified step is 0.20 to 0.33 s (hover, hold and release 30 ms each, plus one or two looks). A 9-to-11 step tour takes 2.3 to 3.1 s. Clicks use 30 ms hover; with 0 ms hover clicks are lost (20 of 40 registered), so a hover is needed.
- Fact: what stays slow is the game: track load 3 to 7 s, leaving a session 0.45 s, game start-up about 5 s.
- Fact: the navigator's server (`nav_client.py`) saves about 0.2 s per CLI call; tours run in one process and never paid that cost. The server is optional complexity.

## Start-up delay: the display had gone to sleep (investigated 2026-11-13)
- Fact: Windows turns the display off after 10 idle minutes. A game started after that spends 8 to 15 s in the graphics driver creating its Direct3D device, with the window white. Measured: fast starts 5.5 to 6.5 s to the menu; 14 minutes idle with the display allowed to sleep 20.4 s; a forced short display-off reproduced nothing.
- Fact: the GPU is in its lowest idle state in both cases; the System log had no disk or storage faults; the slow starts are busy in `nvd3dum.dll` (the driver's Direct3D 9 part), not waiting for storage.
- Fix: the launcher (`Wake-Display` in `gtr2-launch.ps1`) keeps the display on (`SetThreadExecutionState`) and, if the display timeout has passed, nudges the mouse and waits `-WakeWait` (20 s; `-NoWakeDisplay` turns it off). 2 s did not work in the first, buggy attempt; 20 s works.

## Guards (the never-rules, enforced in code; `test_nav_guards.py`)
- Fact: the navigator never presses session start, save, delete, host or exit buttons without a flag. Flags: `--session-step`, `--popup-step`, `--season-step`, `--drive-step`, `--setting-step`, `--lan-step`, `--host-step`. Each tour declares its flags in its header.
- Fact: `--host-step` allows exactly one press (the games list's HOST, which opens host setup pages, not a game); the creating HOST is refused even with every flag. HOST, JOIN, REFRESH, STOP, DRIVE and the Add-server confirm are refused in LAN tours.
- Fact: a position (`@x,y`) gets the same button rules as the button it lands on.
- Fact: 41 offline tests (later 64 and 71 as tools grew) try every mapped button against every flag without the game.
- Incident (2026-11-11): a repeat-the-press fallback fired on an exit popup's tick and opened the multiplayer game list (nothing joined). The repeat is now never applied to popups, confirm pages or back buttons.

## Tours and the suite (2026-11-11)
- Fact: `scripts/gtr2-nav-suite.py` runs all tours in one order (game state leaks between tours). Results: 25 of 25 tours in 110 s (11-11 morning), 29 of 29 (273 steps, 333 s) after race tours, 30 of 30 (278 steps, 330 s) with the Unlock file (`SDNDTG.DYN`).
- Fact: run order matters: session tours first on a fresh game (Time Trial, Open Practice, school last; the Driving School tour changes the profile's track to Anderstorp).
- Fact: the suite refuses to start with the game running or uncommitted profile changes; it reverts `UserData` and `ReplayData` with git and checks `Documents\GTR2` against the snapshot.
- Fact: the season tours start the Official 2003 season and need a profile without a season; they are opt-in with `--season-step`. The user decided this is a dedicated test folder, so starting seasons is allowed (and reverted).

## Coverage (`coverage.py`, 2026-11-11)
- Fact: the menu file has 246 pages (74 popups). 150 pages have a reference (after the host setup pages); 141 are visited by a tour. About 82 are multiplayer or online pages (not mapped; they need a network or account). The rest need a game event or state (post-race, podium, challenge pass, unlock pages, overwrite confirms, quick and arcade garage).

## Page recognition and references
- Fact: references are compared with screenshots (`pagerec.py`, numpy and Pillow in `scripts/.venv`); the shipped set is 1280x720 (108 pages at first, 484 pictures now).
- Fact: a different player name does not break recognition in the pages the tours visit (tested with two other profile names, 2026-11-13). The control page of a brand-new profile does not match (no tour visits it that way).
- Fact: reference pictures carry no player name: the header name box (`pagerec.NAME_BOX`) and names in lists and tables were painted out and masked (235 and 27 pictures).
- Fact: the replay studio is recognised by its progress bar (the scene behind it changes), not by a reference.
- Fact: the "Leave Current Event?" popup is translucent; its reference is popup-only, refined with `gtr2-nav.py refine`. Refining track-specific pages over-masks and makes twins confusable: refine popups only.
- Fact: at a test size other than 1280x720, learning is needed (`gtr2-nav-suite.py --learn`, about 15 minutes); 640x480 learned and passed 30 of 30 (315 s). 1600x900 with the 1280x720 set failed (pages scored 2 to 4 against the limit of 2.0).

## Race tours, replays and weather
- Fact: `!SHORTRACE`, `!SHORTENDURANCE`, `!SHORTCHAMP`, `!NEXTSESSION` and `!RACE` are special path steps; `!RACE` presses Autopilot in the pause menu (the game's AI is used only for the navigation tests, not for driving).
- Fact: race lengths: 3 laps 23 to 40 s, a 24 hour race about 65 s, a championship round about 38 s.
- Fact: the game writes `Documents\GTR2\UserData\Log\weather.txt` at the start of every race session; the launcher restores it.
- Fact: weather forcing works with the file inside the install (`scripts/gtr2-weather.py apply|restore|run sunny|rainy|stormy`). Measured on the monitor: default track 20 and ambient 20; sunny 42 and 40; stormy and rainy 33 and 31 (rain icon).

## Other facts
- Fact: the intro movie plays on every launch and delays the menu by 9 to 10 s; the file `MovieFiles\SimBin.bik` is disabled by renaming (`.disabled`); the profile's `Play Movies` key does not stop it.
- Fact: `SDNDTG.DYN` (an empty file in the install root) unlocks the championships on the Custom tab; the game shows the 40 championships as open and fakes the totals (display only; `Career.blt` does not change). Not tested: whether it unlocks tracks or cars.
- Fact: the control check (`scripts/gtr2-control-check.py`, four modes) passes: 48 controls per mode, 43 to 45 changing on screen; spinner keys mapped from the sweep (some names inferred, not isolated).
- Fact: the lap runner in navigation (`gtr2-lap-check.py`) drives one lap and reports clean or not; Imola GP 2004 with the Murcielago: PASS, 0.00% off the road (2026-11-11).
- Fact: a player-name test (two extra profiles) passed 30 of 30 tours with each.
- Fact (2026-11-11): the hover check (`gtr2-hover-check.py`) found 252 silent buttons out of 1693 on 144 pages; most are a page's own tab, greyed buttons, or device rows without a device. A list of leads, not a defect list.
