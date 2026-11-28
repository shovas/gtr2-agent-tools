# Excursions (700 m, 1150 m, 4500 m)

- Fact (fresh five-lap session, `signals_20261127_233533.csv`): the 700 m excursion occurs on every lap at about 50 m/s, with steering near −0.9 and heading error −8 to −11°.
- Fact: earliest visible divergence about 2 s before the event: steering reaches −0.45, front grip falls to 0.5 to 0.7 first, then yaw diverges (`docs/controller-competition.md`, 2026-11-27 entries).
- Interpretation: front-axle saturation was the leading candidate; the clamp test rejected its simplest form. Power oversteer is not supported for these events.
- Correction: the braking event first logged as "525 m" is at 1156 to 1187 m (the 1150 m stretch), braking at about 26 m/s, with the heading error changing sign (`docs/controller-competition.md`, 2026-11-28 correction). The 4500 m cluster is at about 18 m/s in first gear.
- Tested and rejected: the steering clamp at 0.35 above 40 m/s, guard off on both arms (the 700 m excursion still occurs every timed lap, 9bd5c86). Track-limit guard ablation: no change in count; guard shortens off-road time (f1da540).
- Open: causes of 1150 m and 4500 m; a matched guard replication is pre-registered for heading error at 1150 m (d8de688).

## Added 2026-11-28 (from `docs/controller-competition.md`, lines 1184 to 1215)
- Correction: the braking event first logged as "525 m" is at 1156 to 1187 m. The 500 to 575 m analysis looked at the wrong window and is void.
- Result (pre-registered, 1100 to 1200 m, five logs, 30 laps): no consistent difference between laps with and without the event in braking onset, onset speed, peak brake or minimum speed. Heading error at onset is more negative on event laps (-6.7 against -4.4 degrees) but not consistently across logs. Not explained by these measures.
- Observation (not a result): at the minimum-speed sample the heading error is about +22 degrees on every lap with the guard on and about +8 degrees with it off. A matched replication (two arms, two sessions each, guard on and off) is pre-registered (`d8de688`) and its outcome is not in this file.
