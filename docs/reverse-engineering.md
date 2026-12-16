# Reverse engineering of GTR2: what is known

**Policy (user, 2026-12-16):** all debugging, reverse engineering or disassembly of EXEs and other binaries is documented thoroughly, so knowledge grows step by step and later work can build on it; one day it may be enough to describe the game's code nearly completely.

**How to add an entry**
- Give the exe's SHA256 (below) and use **offsets from the module base (RVA)**, never run-time addresses: Windows loads the exe at a different address after a restart.
- Say how it was found, with the exact command, so it can be repeated.
- Mark each claim: **seen** (read in the code or in memory), **inferred** (with the reason), **open**.
- Keep failed leads too. Short code excerpts only; no game files and no dumps in this repository.
- Correct an old entry openly, with the date.

Tools: `scripts/gtr2-exe-look.py` (`info`, `code`, `refs`; read only, the game need not run), `scripts/gtr2-crash-report.py` (dumps), `scripts/gtr2-wear-hunt.py` (memory scans of the running game, read only).

## The exe

| | |
|---|---|
| SHA256 | `0d355d96975d1748bdab216c340a7277d69f8faa92f677fbafea0a832f26550f` (3,541,504 bytes, Steam, version 1.1000) |
| Kind | 32-bit x86, linker 10.0 (Visual C++ 2010: inferred), header date 2012-11-10 |
| Preferred base | 0x400000; relocatable, so the real base varies. Seen: 0xD00000 (dump of 2026-11-13), 0x6D0000 (2026-12-13), 0x710000 (2026-12-15) |
| Entry point | 0x24194C |
| `.text` | 0x1000, size 0x269E61 |
| `.rdata` | 0x26B000, size 0x74CFC |
| `.data` | 0x2E0000, size 0x862928, of which only 0x1C000 is in the file; the rest starts as zeros |
| `.rsrc`, `.reloc` | 0xB43000, 0xB72000 |
| Imports | Direct3D 9 (`d3d9`, `d3dx9_41`), DirectInput 8, Miles sound (`mss32`), Bink video (`binkw32`), `Net.dll` (103 functions, the game's own), `WS2_32`, `dbghelp` (crash dumps) |

In disassembly, absolute addresses are at the preferred base: subtract 0x400000 to get the offset.

## Functions

| Offset | What it does | Status |
|---|---|---|
| 0x207C80 | Linked list, get item by index. `ecx` = list, one argument = index. Returns the item, or 0 when the index is negative, at or past the count, or the chain ends early | seen |
| 0x1FD1B0 | The same for the list inside a larger object: adds 0x120 to `ecx`, jumps to 0x207C80 | seen |
| 0x19D450 | Reads four fields of list item *index* into up to four output pointers (each may be null). Arguments: index, out1 to out4 | seen; that the items are **display modes** is inferred (below) |
| 0x19D4A0 | Also starts from the same object with an index argument | seen; purpose open |
| 0x19D4E0 and 0x19E8F0 | The two callers of 0x19D450 (at 0x19D547 and 0x19EBA3) | seen; purpose open |
| 0x19D060 | Stores the object pointer at 0xB3A424 (at 0x19D085) | seen; probably creates the video object: inferred |

Function starts are found from the padding before them; they are not confirmed for every row.

## Structures

**Linked list** (used by 0x207C80): +0x00 first node, +0x0C count. **Node:** +0x00 item, +0x04 next node.

**List item read by 0x19D450:** the four outputs come from +0x08, +0x0C, +0x14 and +0x18; +0x10 is skipped. Probably width, height, colour depth and similar: inferred, the order is open.

**Object at 0xB3A424 (pointer):** holds such a list at +0x120.

## Data

| Offset | Type | Meaning | How found | Status |
|---|---|---|---|---|
| 0x546768 | double | player's fuel, litres | scan for a value that falls each lap, 2026-12-13; read back as 46.42 L | seen |
| 0x546C70, then every 0x500 | 4 doubles | tyre wear FL, FR, RL, RR (1.0 new) | `gtr2-wear-hunt.py --scan --dtype f8`, 10 laps, 2026-12-13 | seen |
| 0xB3A424 | pointer | object whose list 0x19D450 reads | disassembly, 2026-12-16 | seen |

**Code that uses them** (`refs`, 2026-12-16; references to the exact address only, so access through a pointer is missed):

| Data | Where |
|---|---|
| fuel 0x546768 | read at 0x180C4B; written at 0x183B70 and 0x191BEE |
| wear 0x546C70 | read at 0x0EB398 and 0x0EBBA9 with a register offset (indexed access), and at 0x0EE13D |

- The fuel and wear fields lie 0x508 apart, so they probably belong to one player-car object with wheel blocks of 0x500 bytes: inferred.
- The 2026-12-16 idea that the three wear readers show how wear affects grip is **wrong**: they are display code (below).

## Fuel and tyre wear in the code (2026-12-16)

Read with `gtr2-exe-look.py code` and `refs`; constants read from `.rdata`. Offsets written `car+` are in the per-car physics object.

**Fuel burn, function 0x188590** (argument: time step; seen):

```
fuel (car+0x431C) -= [car+0x433C] * [car+0x4328] * [car+0x3F04] * dt      ; skipped when fuel <= 0
if the result is not above 0: fuel = 0, and state [[car]+0x4BB8] = 9 if it was 0
mass (car+0x3EA4) = [car+0x3EC4] + [car+0x3EA0] + 0.74 * fuel
1/mass (car+0x3EA8)
```

- **Fuel weighs 0.74 kg a litre** (double at 0x2A1C50; seen, the unit is inferred). 10 L less is 7.4 kg less.
- The three factors are open. Likely a consumption rate from the setup or car file, the fuel multiplier of the game options, and an engine quantity (revs or load).
- Empty tank: code 9 probably marks the car as out of fuel: inferred.
- 0x183B30 sets a car's fuel and, for the player's car, the copy at 0x546768. 0x191BEE refreshes that copy. 0x180C4B goes the other way, from the copy into the car, and recomputes the mass: when it runs is open.

**Tyre wear shown to the player:** life = (wear - 0.6875) / 0.3125 (doubles at 0x26F938 and 0x26F930; seen at 0x0EB398, 0x0EBBA9, 0x0EE13D). So **1.0 is new and 0.6875 is worn out in the game's own display**; this confirms the value `scripts/gtr2_driving/wear.py` listed as unchecked. 0x0EE13D prints 100 - 100 * life with `%.0f`, the percentage worn, or `X` when the byte at 0x546C20 is set.

- **Player block:** per wheel 0x500 bytes from 0x546C20: +0x00 byte flag (wheel lost or tyre gone: inferred), +0x50 wear.
- **Car object:** per wheel 0xFC bytes from car+0x3F14, wear as a float at +0xB0. 0x191C90 to 0x191CEB copies the player block into it.

**Next leads:** the other uses of the 0.6875 constant at 0x04231D and 0x042390; readers of car+0x3F14+0xB0 for the effect of wear on grip; parameter names `WearRate` (string 0x2A0464, used at 0x169AF3), `FuelConsumption` (0x2A27D0, at 0x1958C7), `FuelEstimate` (0x2A27C0, at 0x1958E2), `PlayerFuelMult` (0x29E7C4, at 0x152C5E).

## Crash cases

**Start-up crash with a wrong `VIDEOMODE` (2026-11-13; explained in the code 2026-12-16).** Access violation reading address 8, at 0x19D46C. With `VIDEOMODE=72` and no compatibility layer the mode list has 54 entries:

```
19D45F  call 0x1FD1B0              ; item = list.get(index): 72 >= 54, returns 0
19D464  mov  ecx, [esp+8]          ; first output pointer
19D468  test ecx, ecx              ; the output pointer is checked ...
19D46C  mov  edx, [eax+8]          ; ... the item is not: reads address 0 + 8
```

The index is range-checked and the function reports failure by returning 0; the caller never tests for it. The earlier note gives the run-time addresses 0xEFD1B0 and 0xF07C80: with the base 0xD00000 of that dump they are 0x1FD1B0 and 0x207C80. Background and the effect of the compatibility layer: `docs/crash-and-compat-layer.md`.

**2026-12-16 15:05:44:** GTR2 started a dump during a session, seconds before Windows itself crashed with disk write errors. The dump is empty (0 bytes), so nothing can be learned from it. The disk is the likely cause, not shown.

## Telemetry conventions (rFactor 1 shared memory and the full logs)

| Field | Meaning | Check |
|---|---|---|
| `vx`, `vy`, `vz` | velocity in the **car's** axes, m/s; forwards is **negative** `vz` | `-vz`/speed is 0.997 to 1.000 over 10,000 samples, 2026-12-16 |
| sideslip | atan2(-vx, -vz) | as the driver computes it |
| `yaw` | heading in **degrees**, -180 to 180 | range in the logs |
| `ry` | yaw rate, rad/s | correlation 0.95 with the turn rate of the path |
| tyre temperatures | Kelvin | |
| tyre wear field of the plugin | always 1.0; use 0x546C70 | 2026-12-13 |

## File formats (readers in this repository)

| Format | Reader |
|---|---|
| track and car meshes `.gmt` and their materials | `gmt` (used by `scripts/gtr2_driving/optimum/surface.py`) |
| `.gtr` archives, garages and collision meshes | `garage` (same place; checks in `scripts/test_garage_map.py`) |
| minidumps | `scripts/gtr2_ui/minidump.py` |

## Leads that were not confirmed

- **Grid slot** (from the user's memory tool): 22,624 bytes per car, driver name at +21576, wheel block at +16164, wear floats at 16340, 16592, 16844 and 17096. The wear floats are unverified here. A float copy of the fuel was found at +17196.
- `GTR2.exe` imports `CreateMutexA` and `FindWindowA`; a second copy never opened its window. That this is the single-instance check is inferred.
