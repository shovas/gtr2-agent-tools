"""Who steers each stretch of the lap, decided from the times of this session only (nothing is stored).

The lap is cut into sections. Each completed section is timed under the steering that drove it (`horizon` or the driver). `horizon` steers a section it
has no time for yet once it may drive at all; after `MIN_HORIZON` timings under `horizon` the driver gets it when its mean time is lower by more than
`MARGIN`, or, with the two times within `MARGIN` of each other, when `horizon` slid there on a larger share of its passes (by more than `SLIDE`): a slide
cuts the grip map and costs later laps, so only a real time gain pays for it. `--horizon-choose` of gtr2-drive-lap.py.
"""
import json

SECTION = 250.0      # m
MARGIN = 0.15        # s: the driver takes a section only when faster by more (a smaller difference is lap-to-lap noise; at 0.13 s it was given back the 1150 m corner it leaves the road at)

MIN_HORIZON = 3      # timings of `horizon` before the driver may take a section: its first pass of the 3000 m chicane was often slow (8.9 s) and, never retried, locked it out
SLIDE = 0.15         # share of passes with a slide: `horizon` above the driver by more loses a section it is not clearly faster in


class SectionChooser:
    def __init__(self, size=SECTION, margin=MARGIN):
        self.size, self.margin = size, margin
        self.times = {}                  # (section, by horizon) -> [seconds, ...]
        self.slides = {}                 # (section, by horizon) -> [passes, passes with a slide]
        self.slid = False                # a slide in the section being driven
        self.sec = None                  # the section being driven
        self.t0 = 0.0
        self.n = self.hz = 0
        self.whole = False               # entered at its start (or just after)

    def update(self, dist, now, by_horizon, ok=True, slid=False):
        """one control loop at lap distance `dist`; `ok` False: off the racing line, recovering - the section is not timed; `slid`: a loaded tyre is
        sliding (what cuts the grip map), counted whether the pass is timed or not."""
        sec = int(dist // self.size)
        if sec != self.sec:
            if self.sec is not None and self.n >= 20 and sec in (self.sec + 1, 0):
                share = self.hz / self.n
                if share > 0.9 or share < 0.1:
                    key = (self.sec, share > 0.5)
                    passes = self.slides.setdefault(key, [0, 0])
                    passes[0] += 1
                    passes[1] += self.slid
                    if self.whole:
                        self.times.setdefault(key, []).append(now - self.t0)
            self.whole = self.sec is not None and sec in (self.sec + 1, 0)
            self.sec, self.t0, self.n, self.hz, self.slid = sec, now, 0, 0, False
        if not ok:
            self.whole = False
        self.n += 1
        self.hz += bool(by_horizon)
        self.slid = self.slid or bool(slid)

    def use_horizon(self, dist):
        sec = int(dist // self.size)
        h, d = self.times.get((sec, True)), self.times.get((sec, False))
        if not h or not d or len(h) < MIN_HORIZON:
            return True
        slower = sum(h) / len(h) - sum(d) / len(d)
        if slower >= self.margin:
            return False
        return slower <= -self.margin or self.slide_share(sec, True) - self.slide_share(sec, False) <= SLIDE

    def slide_share(self, sec, by):
        passes = self.slides.get((sec, by))
        return passes[1] / passes[0] if passes else 0.0

    def save(self, path):
        """the section times and slides of a learning session, for its trial (gtr2-explore.py removes the file when the sequence ends)."""
        with open(path, "w", encoding="utf-8") as f:
            json.dump({name: [[sec, by, v] for (sec, by), v in getattr(self, name).items()] for name in ("times", "slides")}, f)

    def load(self, path):
        with open(path, encoding="utf-8") as f:
            for name, rows in json.load(f).items():
                setattr(self, name, {(sec, by): v for sec, by, v in rows})

    def summary(self):
        """-> {section start in m: (driver's mean, horizon's mean)} for the sections timed under both."""
        out = {}
        for (sec, by), v in self.times.items():
            if by and (sec, False) in self.times:
                d = self.times[(sec, False)]
                out[int(sec * self.size)] = (round(sum(d) / len(d), 2), round(sum(v) / len(v), 2))
        return dict(sorted(out.items()))
