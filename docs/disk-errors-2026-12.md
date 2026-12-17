# Disk errors and our work: is there a link? (started 2026-12-16)

The user asked (2026-12-16) to resume work, watch the SSD, record any rise in errors and prove or refute a link with our work. The PC has one drive, a 525 GB SATA SSD of 2016. Windows logs event 51 (error during a paging operation) and NTFS event 140 (failed flush, nearly always "Write Protect Error").

## History (Windows log against the start and end of 700 logged sessions)

| Day | Hours driven | Errors | Of these while driving |
|---|---|---|---|
| 5 to 11 Dec (7 days) | 88.9 | **0** | 0 |
| 12 Dec | 7.8 | 161 | 0 |
| 13 Dec | 14.4 | 1190 | 166 |
| 14 Dec | 21.5 | **0** | 0 |
| 15 Dec | 22.6 | 25 | 15 |
| 16 Dec | 14.1 | 627 | 396 |

- Driving fills 64 % of the time, so errors falling in sessions by chance are expected.
- **Driving alone does not bring the errors on:** 110 hours on eight days without one. Of 577 errors during sessions since then, most fall in a few bursts.
- The burst of 12 December (23:15) began with no session running.
- The long burst of 16 December began at 14:58, two minutes or so after a mistaken copy of 25 GB started, and continued until Windows crashed at about 15:05. One case: it fits "heavy writing sets it off", it does not prove it.
- Errors come in bursts with days between them, and came back after both restarts (about 40 minutes after the one of 13 December, 2 minutes after today's). The drive, its cable or its port is the likely cause; our work can at most set a burst off.

## Test from 2026-12-16 16:50

A monitor writes disk load, queue and new errors every 10 s, with a flag for the game running. Compared: error rate while driving against idle, and the write load just before a burst against other times. Alarm: any failed flush, or 10 errors in 10 minutes; the queue then stops after the session that is running. No bulk copies.

### First run, 16:50 to 17:02 (L.72, stopped on its out lap)

| | Minutes | Event 51 | Failed flushes (140) |
|---|---|---|---|
| Game running (16:52:31 to 16:55:27) | 3 | 16 | 0 |
| Game closed | about 8 | 2 | 1 |

- The first error came at 16:54:38, about two minutes after the game started. The session was writing next to nothing (0.07 MB/s on average), so **heavy writing is not needed**.
- The rate was far higher with the game running, and fell when it closed. One run: this fits a link with the game running, it does not prove one, because bursts also begin and end with no game running (12 December).
- **Errors go on without the game:** 16:56:33, and at 16:59:39 a failed flush ("Write Protect Error"), four minutes after it closed. My own reading of old logs was under way in those minutes, so this was not an idle PC.
- A Windows service change (event 7040) came 2 s before the first error, and 28 s and 114 s before two earlier bursts, but not before the other ten: no pattern.

- **Afterwards, game closed:** no further error from 16:59:46 to 17:10, when the monitor was stopped. In all: 16 errors in 3 minutes with the game, 3 in about 16 minutes without.

**Decision (confirmed by the user, 2026-12-16):** driving paused, since writes are being refused. Proving the link would take several alternating periods with and without the game, each risking files on the only drive.

## New drive (from 2026-12-17)

The user replaced the SSD (466 GB, SATA) and allowed driving again. Checked at 00:12: both repositories pass `git fsck --full`, the game folder is clean, `Documents\GTR2` shows only its known harmless drift, and Windows has logged no disk error on the new drive. The monitor runs on during driving, with the same alarm; results are added below.

**First night of driving on it (2026-12-17, 00:14 to 08:19):** 32 game sessions with full logs, a sample every 10 s (2,801 rows). No bad block (event 51), no failed flush (event 140), no other disk error; the alarm never fired. Longest queue 33, highest rates 251 MB/s read and 17 MB/s write. Windows reports the drive as healthy. The old drive gave its first error two minutes into a session, so this is a clear difference; the monitor runs on.
