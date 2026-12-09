"""Fit the chosen model on all data and save simulated futures for the app."""
import numpy as np

from lubbock_water import data, features, simulate
from lubbock_water.scenarios import YEARS

if __name__ == "__main__":
    table, weather, _ = features.load()
    out = {}
    for kind in simulate.WEATHER:
        # The same seed for every weather setting, so only the weather differs between them.
        use, trend, _ = simulate.simulate(table, weather, len(YEARS), n=3000, kind=kind)
        out[f"use_{kind}"] = use.astype("float32")
    out["trend"] = trend.astype("float32")
    np.savez_compressed(data.PROCESSED / "simulations.npz", **out)
    print({k: (v.shape, round(float(v.mean()), 3)) for k, v in out.items()})
