# Steering clamp and track-limit guard

- Fact: `--steer-clamp V LIMIT` (off by default) limits the pursuit command to ±LIMIT at speed V and above, on the main track. It bound on 80 samples exactly at ±0.35 in its run.
- Fact: the 51 escaping samples are the track-limit guard. It adds 0.15 × 4 = 0.60 to the command when all four tyres are off the road; −0.35 − 0.60 = −0.95, then −1.00.
- Fact: the guard is active by default, via the `--fast` preset (live mode), not opt-in.
- Fact: with the guard off, the 700 m excursion still occurs on four events in five laps; events last about 3.0 s against about 2.0 s with the guard (small sample).
- Status: two clamp tests were rejected under their rules. The first was confounded by the guard (guard on); the second (guard off on both arms, clamp bound: 187 samples at ±0.35) still had five track-limit events on the timed laps, so the simple front-axle version is rejected (`docs/controller-competition.md`, 2026-11-28 verdict, 9bd5c86).

## Added 2026-11-28 (from `docs/controller-competition.md`, lines 1106 to 1165)
- Fact: every high-speed steering sample in the instrumented baseline is set by the pursuit law (`br` tag `pursuit-main`, 3131 of 3140 samples at 40 m/s and above; the chain reads main at the excursions).
- Fact: the clamp bound in its final run (187 samples at ±0.35 and none above 0.36 at 40 m/s and above). Its earlier "did not bind" statement was too strong.
- Correction: the out-lap explanation for the clamp exceptions is not supported (the car is on the racing line at every excursion sample).
- Fact: the guard ablation (`--live-off limit_guard`, five laps): events at 31.8, 152.0, 272.7 and 393.4 s (four, the same count as the baseline); off-road time about 3.0 s with the guard off against about 2.0 s with it on.
- Verdict on the front-axle clamp (9bd5c86): rejected. It bound as designed, and the 700 m excursion still occurred on five of five timed laps with longer off-road time.
