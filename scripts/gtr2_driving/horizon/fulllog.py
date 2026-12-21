r"""Full-rate log of the `horizon` model (step 0 of docs/third-model-plan.md): one row per control loop with the game's local velocity,
acceleration, rotation and driver inputs, the driver's commands and axis positions, and the four wheels. Standard library only.

Rows are flushed at least twice a second so a session can be watched while it runs. A logging problem is reported once and never stops
a drive. Each row holds the state read at the start of a loop and the commands and axis positions in effect at that moment.
Axes as the game gives them: local x to the car's left, y up, z backwards. Read the file with gtr2-fulllog-check.py.
"""
WHEELS = ("lf", "rf", "lr", "rr")
COLUMNS = (["t", "game_dt", "lap", "x", "y", "z", "vx", "vy", "vz", "ax", "ay", "az", "yaw", "rx", "ry", "rz", "rrx", "rry", "rrz",
            "speed_field", "gear", "rpm", "g_throttle", "g_brake", "g_steer", "g_clutch", "arm",
            "cmd_steer", "cmd_duty", "cmd_brake", "pos_steer", "pos_duty", "pos_brake"]
           + ["%s_%s" % (k, w) for w in WHEELS for k in ("rot", "defl", "ride", "load", "lat", "grip", "temp_k", "surface")]
           + ["rc_reads", "rc_steer", "rc_duty", "rc_brake", "rc_dsteer", "rc_dduty", "rc_dbrake"]
           + ["opt_s", "opt_vplan", "opt_ff", "opt_fb", "opt_pedal", "opt_int"]
           + ["%s_%s" % (k, w) for w in WHEELS for k in ("wear", "press", "btemp")]
           + ["opt_why"]
           + ["%s_%s" % (k, w) for w in WHEELS for k in ("tread0", "tread1", "tread2")]
           + ["thr_law", "thr_unwind", "thr_traction", "thr_grade", "thr_ease", "thr_final"]
           + ["dither", "thr_dither", "thr_hold"])      # plan 12 section 58: the throttle each stage allows      # plan H H.72: throttle cut by 1 the slip governor, 2 the wide lift      # plan H revision 8: wear (game value, meaning to verify), pressure, brake temperature      # plan H D6: optimum's pedal law terms (empty without optimum)


def format_row(t, tel, shared):
    pos = shared.get("pos") or (0.0, 0.0, 0.0)
    out = ["%.4f" % t, "%.5f" % tel["game_dt"], "%d" % tel["lap"]]
    out += ["%.3f" % v for v in tel["pos"]]
    out += ["%.4f" % v for v in (*tel["vel"], *tel["accel"])]
    out += ["%.3f" % tel["yaw"]]
    out += ["%.5f" % v for v in (*tel["rot"], *tel["rotacc"])]
    out += ["%.3f" % tel["speed_field"], "%d" % tel["gear"], "%.0f" % tel["rpm"]]
    out += ["%.4f" % v for v in tel["inputs"]]
    out += ["%.3f" % tel["arm"]]
    out += ["%.4f" % v for v in (shared["steer"], shared["duty"], shared["brake"], *pos)]
    for w, surface in zip(tel["wheels"], tel["surfaces"]):
        out += ["%.3f" % w["rot"], "%.5f" % w["defl"], "%.5f" % w["ride"], "%.1f" % w["load"], "%.1f" % w["lat"], "%.4f" % w["grip"],
                "%.2f" % (sum(w["temps"]) / 3.0), surface.replace(",", ";")]
    rc = shared.get("rc") or [0, 0, 0, 0, 0.0, 0.0, 0.0]      # plan H F7 read check: cumulative axis reads and mismatches per input, largest difference since the last row
    out += ["%d" % v for v in rc[:4]] + ["%.4f" % v for v in rc[4:7]]
    if shared.get("rc"):
        rc[4] = rc[5] = rc[6] = 0.0
    ol = shared.get("optlog")      # plan H D6: (s, v_plan, ff, fb, pedal, integral) of the last optimum pedal step
    out += ["%.2f" % v for v in ol] if ol else [""] * 6
    for w in tel["wheels"]:
        out += ["%.5f" % w.get("wear", 0.0), "%.2f" % w.get("press", 0.0), "%.1f" % w.get("btemp", 0.0)]
    out.append("%d" % shared.get("optwhy", 0))
    for w in tel["wheels"]:      # plan J setup: the three tread temperatures (K) in the game's order, for camber and pressure reading
        out += ["%.2f" % v for v in w["temps"]]
    th = shared.get("thr")
    out += ["%.3f" % v for v in th] if th and len(th) == 6 else [""] * 6
    out.append("%.4f" % shared.get("dither", 0.0))      # plan M review 2026-12-21 evening: --optimum-steer-dither offset in effect
    out += ["%.3f" % shared.get("thrdz", (0.0, 0))[0], "%d" % shared.get("thrdz", (0.0, 0))[1]]      # --optimum-throttle-dither: the trim drawn and the hold number
    return ",".join(out)


class FullLog:
    def __init__(self, path, comment):
        self.rows, self.flushed, self.error = 0, 0.0, None
        try:
            self.f = open(path, "w", encoding="utf-8", errors="replace", newline="\n")
            self.f.write("# %s\n%s\n" % (comment, ",".join(COLUMNS)))
        except OSError as e:
            self.f, self.error = None, e
            print("full log not opened (%s)" % e, flush=True)

    def row(self, t, tel, shared):
        if self.f is None:
            return
        try:
            self.f.write(format_row(t, tel, shared) + "\n")
            self.rows += 1
            if t - self.flushed >= 0.5:
                self.f.flush()
                self.flushed = t
        except Exception as e:      # never stop a drive for the log
            self.error = e
            print("full log stopped after %d rows (%s: %s)" % (self.rows, type(e).__name__, e), flush=True)
            self.close()

    def close(self):
        if self.f is not None:
            try:
                self.f.close()
            except OSError:
                pass
            self.f = None
