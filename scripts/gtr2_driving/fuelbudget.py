r"""Fuel budget of a session (plan 12 section 59): will the fuel last the laps asked for?

Measured on the Maserati MC12 at Imola, 2026-12-17 (run records, start and end fuel from game memory): 50 L for 10 laps ended at 12.5 L, 28 L for 7
laps at 0.8 L, 18 L for 4 laps at 1.0 L. A straight line through them: about 3.3 L besides the laps (pit exit, start), then 3.42 L a lap (pace and fuel
load change it by under 0.2 L). On 2026-12-17 a 20-lap practice on 50 L ran dry on lap 14 and spun: the budget below refuses that before the game starts,
and the driver ends a session at the line when one more lap would not fit.
"""
LAP, START, RESERVE, FUEL_SETTING_OFFSET = 3.42, 3.3, 0.5, 1.0


def lap_litres(stem):
    """Litres a lap at a track (tracks.json, by AIW stem); Imola's figure for one that is not in the table."""
    import tracks
    t = tracks.by_stem(stem)
    return float(t["lap_litres"]) if t else LAP


def litres(setting):
    """Litres in the tank for a FuelSetting (the game's setting is litres minus one)."""
    return float(setting) + FUEL_SETTING_OFFSET


def laps_possible(start_litres, lap=LAP, start=START, reserve=RESERVE):
    """Whole laps (the first from the pits counted) that start_litres covers with the reserve left."""
    return max(0, int((start_litres - start - reserve) // lap))


def needed(laps, lap=LAP, start=START, reserve=RESERVE):
    """Litres for that many laps with the reserve."""
    return start + reserve + lap * max(0, laps)


def one_more_lap(fuel_now, lap=LAP, reserve=RESERVE):
    """At the line: does what is in the tank cover one more lap with the reserve?"""
    return fuel_now >= lap + reserve
