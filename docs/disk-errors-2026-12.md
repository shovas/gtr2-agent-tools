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

Results: to be added here.
