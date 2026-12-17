"""Reading the car's telemetry the same way everywhere, and checks for the mistakes that have already cost a wrong conclusion
(docs/optimum-implementation-plan-12.md, 2026-12-15). numpy only.

Conventions, each checked against the game's own logs: wheels are in the order lf, rf, lr, rr. `grip` is the fraction of full adhesion
(1.0 rolling, about 0.9 in normal loaded cornering, under 0.7 sliding, near 0 locked or spinning): read it with the wheel's load, never
alone. In the full log `rx, ry, rz` are rates of rotation (rad/s, `ry` the yaw rate) and `rrx, rry, rrz` their rates of change."""
import numpy as np


def axle_grips(wheels):
    """(front, rear) grip, each the mean of the axle's two wheels weighted by load; 1.0 for an axle with no load."""
    out = []
    for pair in (wheels[:2], wheels[2:4]):
        w = [max(0.0, float(x["load"])) for x in pair]
        out.append(sum(a * float(x["grip"]) for a, x in zip(w, pair)) / sum(w) if sum(w) > 1.0 else 1.0)
    return tuple(out)


def is_rate_of(angle, rate, t, tol=0.25):
    """True when `rate` is the time derivative of `angle` (either sign): the rms error is under tol of the rate's own size."""
    d = np.gradient(np.unwrap(np.asarray(angle, float)), np.asarray(t, float))
    r = np.asarray(rate, float)
    size = max(float(np.sqrt(np.mean(d * d))), 1e-6)
    return min(float(np.sqrt(np.mean((d - r) ** 2))), float(np.sqrt(np.mean((d + r) ** 2)))) < tol * size


def path_problems(s, kappa, v_path, v_used, lat_max=26.0):
    """Why a path must not be driven with these speeds (empty = fine): the speeds in use are not the path's own, or they ask more lateral
    acceleration than lat_max on the path's own curvature (speeds made for another line)."""
    s, kappa, v_path, v_used = (np.asarray(x, float) for x in (s, kappa, v_path, v_used))
    out = []
    if len(v_path) != len(v_used) or np.abs(v_path - v_used).max() > 0.01:
        out.append("the speeds in use are not the path's own")
    lat = v_used ** 2 * np.abs(kappa) if len(v_used) == len(kappa) else np.zeros(1)
    if lat.max() > lat_max:
        out.append("%.1f m/s2 of lateral at %.0f m, over %.1f" % (lat.max(), s[int(lat.argmax())], lat_max))
    return out


KERB_FLOOR_VERT = 15.0      # m/s2


def hit_kind(obj, vert, lat, long_):
    """What an impact was, from the nearest structure's name and the acceleration (m/s2, car axes). "floor": a kerb and at least
    KERB_FLOOR_VERT of vertical, the underbody striking the kerb. "front", "rear" or "side": any other structure (a barrier, a wall), by the
    larger horizontal part (slowing = front). "unknown": a kerb without the vertical part, or no structure found; it is never excused.
    Limit from the logs of 2026-12: all 835 kerb hits had 21 or more, the 10 barrier hits 0.4 to 0.5 (it was 25, which left 21 kerb hits
    unknown; plan 12 section 56.8)."""
    if str(obj or "").lower().startswith("kerb"):
        return "floor" if abs(vert) >= KERB_FLOOR_VERT else "unknown"
    if not obj:
        return "unknown"
    return "side" if abs(lat) > abs(long_) else ("front" if long_ > 0.0 else "rear")


def failing(impacts):
    """The impacts that make a lap unclean: on the track, and not the underbody on a kerb (user, 2026-12-17). One without a kind (old results)
    counts."""
    return [i for i in impacts if not i.get("pit") and i.get("kind") != "floor"]
