"""Plan M: change named driver options lap by lap inside one session, to compare them on the same car and tyres (docs/plan-m-rapid-experiments.md, "Touch").

Purpose: arm A drives the session's own options, arm B the values given. The switch happens at the start line and changes nothing else (unlike plan H's
--optimum-brake-alternate, which also puts back the plan of the session's start). Outside the pattern the car drives arm A.
Usage (from gtr2-drive-lap.py --optimum-lap-alt 3:ABABA --optimum-alt-arg optimum-wide=1.5): alt = LapAlt(spec, pairs, args); alt.apply(lap, args) every
loop: the arm when it has just been set for a new flying lap, else None.
Only options the driver reads while driving can change this way: SETUP_ONLY lists those read once at the start; compare those by whole sessions. PLAN options
shape the speed plan: the driver builds both plans at the start and changes between them at the line."""

PLAN = {"optimum_pair_fit", "optimum_corner_gain", "optimum_corner_gain_to", "optimum_finish", "optimum_brake_keep_lat", "optimum_brake_decel", "optimum_brake_decel_fast", "optimum_lat_max"}

SETUP_ONLY = {"optimum_path", "optimum_event_load", "optimum_event_save", "optimum_time_learn", "optimum_time_learn_from", "optimum_time_seed", "optimum_time_bold", "optimum_time_agree",
              "optimum_learn_laps", "optimum_cold_scale", "optimum_lap_alt", "optimum_alt_arg", "optimum_line_trial", "optimum_line_shift",
              "optimum_speed_pattern", "optimum_speed_trial", "optimum_factorial", "optimum_fb_clip", "optimum_brake_guard_margin", "optimum_track_interp", "optimum_track_smooth",
              "optimum_bump_after", "optimum_measured_exits", "optimum_brake_keep_turn", "optimum_brake_keep_learned", "optimum_time_alt", "optimum_wide_back_over", "optimum_finish_from"}


def parse(text, like):
    """The value `text` as the type of the option's present value."""
    if isinstance(like, bool):
        if text.lower() not in ("1", "true", "on", "yes", "0", "false", "off", "no"):
            raise ValueError("%r is not yes or no" % text)
        return text.lower() in ("1", "true", "on", "yes")
    if isinstance(like, int):
        return int(text)
    if like is None or isinstance(like, float):
        return float(text)
    raise ValueError("an option of type %s cannot change by lap" % type(like).__name__)


class LapAlt:
    def __init__(self, spec, pairs, args):
        """spec: FIRST:PATTERN, the first flying lap of the pattern and its arms (3:ABABA); pairs: NAME=VALUE, the options of arm B. ValueError if it cannot work."""
        first, _, self.pattern = spec.partition(":")
        if not first.isdigit() or int(first) < 1 or not self.pattern or set(self.pattern) - set("AB"):
            raise ValueError("--optimum-lap-alt is FIRST:PATTERN with a pattern of A and B, for example 3:ABABA")
        if not pairs:
            raise ValueError("--optimum-lap-alt needs at least one --optimum-alt-arg NAME=VALUE")
        self.first, self.lap, self.a, self.b = int(first), None, {}, {}
        for pair in pairs:
            name, eq, value = pair.partition("=")
            key = name.strip().lstrip("-").replace("-", "_")
            if not eq or not hasattr(args, key):
                raise ValueError("no driver option %r" % name)
            if key in SETUP_ONLY:
                raise ValueError("%s is read once at the start: compare it by whole sessions" % name)
            self.a[key] = getattr(args, key)
            self.b[key] = parse(value.strip(), self.a[key])

    def arm(self, lap):
        """The arm of flying lap `lap`; A outside the pattern."""
        i = lap - self.first
        return self.pattern[i] if 0 <= i < len(self.pattern) else "A"

    def apply(self, lap, args):
        if lap == self.lap:
            return None
        self.lap = lap
        arm = self.arm(lap)
        for key, value in (self.b if arm == "B" else self.a).items():
            setattr(args, key, value)
        return arm if self.first <= lap < self.first + len(self.pattern) else None
