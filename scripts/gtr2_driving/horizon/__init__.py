r"""The `horizon` driving model (planned in docs/third-model-plan.md). So far: signal-log loading, the car model and its fit, the
full-rate log, and the driver switch that still drives exactly as `designed`. This file imports nothing outside the standard library:
the driver imports the package."""


def delegate(args):
    """`--follower horizon` at step 0: drive with `designed`'s settings and record the full-rate log. -> True when it applied."""
    if args.follower != "horizon":
        return False
    args.follower, args.full_log = "designed", True
    return True
