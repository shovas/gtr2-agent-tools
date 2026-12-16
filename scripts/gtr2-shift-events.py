"""Every gear change and clutch press in recorded signal logs, sorted by cause, with plots (plan 12 section 48). Reads logs only; needs no game.

Causes of a change up:   flare (revs not explained by the driven wheels: clutch in), wheelspin (wheels faster than the road), before-brake (given
back under the brake within a second), limiter, early. Of a change down: braking, used-up (back up within a second), throttle, incident (car under 8 m/s).
Chains: four gears alternating between the same two with both inner stays under --stay seconds. Clutch presses: at rest or rolling, length, revs.
polars and matplotlib are in requirements.txt.

    scripts/.venv/Scripts/python.exe -I scripts/gtr2-shift-events.py LOG.csv [LOG2.csv ...] [--stay 4] [--plot OUT.png --at SECONDS [--at ...]]
"""
import argparse, io, os, sys
import numpy as np, polars as pl
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "gtr2_driving"))
import cargears

COLS = ["t", "lap", "x", "z", "gear", "rpm", "speed_field", "pos_duty", "pos_brake", "g_clutch", "rot_lr", "rot_rr", "ax", "az", "load_lr", "load_rr"]


def load(path, car):
    b = open(path, "rb").read()
    d = pl.read_csv(io.BytesIO(b[b.find(b"t,game_dt"):]), comment_prefix="#", infer_schema_length=0, truncate_ragged_lines=True, columns=COLS).with_columns(pl.all().cast(pl.Float64, strict=False)).drop_nulls(["t", "gear", "rpm"]).fill_null(0.0)
    ratio = pl.col("gear").replace_strict({i + 1: g for i, g in enumerate(car["gears"])}, default=None, return_dtype=pl.Float64).forward_fill()
    return d.with_columns(((pl.col("rot_lr").abs() + pl.col("rot_rr").abs()) / 2 * ratio * 9.5493).alias("wheel_rpm"), ((pl.col("rot_lr").abs() + pl.col("rot_rr").abs()) / 2 * 0.335 / pl.col("speed_field").clip(1.0)).alias("slip"))


def events(d, limit, name=""):
    st = d.filter(pl.col("gear") >= 1).with_columns((pl.col("gear") != pl.col("gear").shift(1)).fill_null(True).cum_sum().alias("run"))
    r = st.group_by("run", maintain_order=True).agg(pl.col("gear").first(), pl.col("t").first(), pl.col("lap").first(), pl.col("x").first(), pl.col("z").first(), pl.col("speed_field").first().alias("v"), pl.col("pos_brake").first().alias("brk_in"),
        pl.col("pos_brake").last().alias("brk_out"), pl.col("pos_brake").tail(8).max().alias("brk_end"), pl.col("rpm").last().alias("rpm_out"), pl.col("wheel_rpm").last().alias("wheel_out"), pl.col("slip").last().alias("slip_out"), pl.col("pos_duty").last().alias("duty_out"), pl.col("speed_field").min().alias("v_min"))
    r = r.with_columns((pl.col("t").shift(-1) - pl.col("t")).alias("stay"), pl.col("gear").shift(1).alias("prev"), pl.col("gear").shift(-1).alias("next"), *[pl.col(c).shift(1).alias("p_" + c) for c in ("rpm_out", "wheel_out", "slip_out", "duty_out", "brk_out", "v_min")]).filter(pl.col("prev").is_not_null())
    up, back = pl.col("gear") > pl.col("prev"), (pl.col("next") == pl.col("prev")) & (pl.col("stay") < 1.0)
    return r.with_columns(pl.when(up & (pl.col("p_rpm_out") > 1.5 * pl.col("p_wheel_out").clip(600))).then(pl.lit("up: flare")).when(up & back & (pl.col("brk_end") > 0.05)).then(pl.lit("up: before-brake")).when(up & (pl.col("p_slip_out") > 1.12)).then(pl.lit("up: wheelspin"))
        .when(up & (pl.col("p_rpm_out") > 0.95 * limit)).then(pl.lit("up: limiter")).when(up).then(pl.lit("up: early")).when(pl.col("v_min") < 8.0).then(pl.lit("down: incident")).when(back).then(pl.lit("down: used-up")).when(pl.max_horizontal("p_brk_out", "brk_in") > 0.05).then(pl.lit("down: braking")).otherwise(pl.lit("down: throttle")).alias("cause"), pl.lit(name).alias("log"))


def chains(e, stay):
    return e.with_columns(pl.col("stay").shift(-1).alias("stay2"), pl.col("gear").shift(-2).alias("n2")).filter((pl.col("next") == pl.col("prev")) & (pl.col("n2") == pl.col("gear")) & (pl.col("stay") < stay) & (pl.col("stay2") < stay))


def presses(d):
    c = d.with_columns((pl.col("g_clutch") > 0.9).alias("in")).with_columns((pl.col("in") != pl.col("in").shift(1)).fill_null(True).cum_sum().alias("run"))
    return c.group_by("run", maintain_order=True).agg(pl.col("in").first(), pl.col("t").first(), (pl.col("t").last() - pl.col("t").first()).alias("held"), pl.col("lap").first(), pl.col("speed_field").first().alias("v"), pl.col("rpm").first(), pl.col("rpm").max().alias("rpm_max")).filter(pl.col("in") & (pl.col("v") > 3.0)).drop("in", "run")


def plot(d, at, out, before=2.0, after=5.0):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(5, len(at), figsize=(6.2 * len(at), 11), sharex="col", squeeze=False)
    for k, t0 in enumerate(at):
        w = d.filter(pl.col("t").is_between(t0 - before, t0 + after))
        t = w["t"].to_numpy() - t0
        g = w["gear"].to_numpy()
        a = ax[:, k]
        a[0].plot(t, w["rpm"], color="#c0392b", label="engine"); a[0].plot(t, w["wheel_rpm"], color="#2c6fbb", ls="--", label="implied by the rear wheels"); a[0].set_ylabel("rpm"); a[0].set_title("from t = %.1f s" % t0)
        a[1].step(t, np.where(g < 1, np.nan, g), color="#333333", where="post"); a[1].set_ylabel("gear"); a[1].set_yticks(range(1, 7))
        a[2].plot(t, w["pos_duty"], color="#2e8b57", label="throttle"); a[2].plot(t, w["pos_brake"], color="#c0392b", label="brake"); a[2].plot(t, w["g_clutch"], color="#7d5ba6", ls=":", lw=2, label="clutch in"); a[2].set_ylabel("pedals, 0 to 1")
        a[3].plot(t, -w["az"], color="#d9822b", label="forward"); a[3].plot(t, w["ax"].abs(), color="#2c6fbb", label="sideways"); a[3].set_ylabel("acceleration, m/s²")
        a[4].plot(t, (w["load_rr"] - w["load_lr"]) / (w["load_rr"] + w["load_lr"]).clip(1.0), color="#555555"); a[4].set_ylabel("rear load shift,\nright − left share"); a[4].set_xlabel("seconds")
        for i, x in enumerate(a):
            x.grid(alpha=0.25); x.spines[["top", "right"]].set_visible(False)
            if k == 0 and i in (0, 2, 3):
                x.legend(frameon=False, fontsize=8)
    fig.tight_layout(); fig.savefig(out, dpi=110); print("plot: %s" % os.path.basename(out))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("logs", nargs="+"); ap.add_argument("--stay", type=float, default=4.0); ap.add_argument("--car", default="gt/maserati_mc12"); ap.add_argument("--plot"); ap.add_argument("--at", type=float, action="append", default=[])
    args = ap.parse_args()
    car, E, C, P, laps = cargears.load(args.car), [], [], [], 0
    for f in args.logs:
        d = load(f, car)
        if len(d) < 500:
            continue
        laps += d["lap"].n_unique()
        e = events(d, car["limit"], os.path.basename(f)[5:20])
        E.append(e); C.append(chains(e, args.stay)); P.append(presses(d))
        if args.plot and args.at:
            plot(d, args.at, args.plot); args.plot = None
    e, c, p = pl.concat(E), pl.concat(C), pl.concat(P)
    pl.Config.set_tbl_rows(40); pl.Config.set_tbl_hide_dataframe_shape(True)
    print("%d logs, %d laps (with out laps)" % (len(E), laps))
    print(e.with_columns(pl.when(pl.col("lap") == 0).then(pl.lit("out")).otherwise(pl.lit("flying")).alias("part")).group_by("part", "cause").agg(pl.len().alias("n"), pl.col("stay").median().round(2).alias("stay_s"), pl.col("v").median().round(1).alias("speed")).sort("part", "cause"))
    print("chains with both stays under %.1f s:" % args.stay, len(c))
    print(c.group_by("prev", "gear", (pl.col("lap") == 0).alias("out_lap"), (pl.col("x") / 50).round().cast(pl.Int32).alias("x50"), (pl.col("z") / 50).round().cast(pl.Int32).alias("z50")).agg(pl.len().alias("n"), pl.col("cause").mode().first()).sort("n", descending=True).head(8))
    print("clutch presses while rolling: %d, median held %.2f s, %d with the engine over 7000 rpm" % (len(p), p["held"].median() or 0.0, (p["rpm_max"] > 7000).sum()))


if __name__ == "__main__":
    main()
