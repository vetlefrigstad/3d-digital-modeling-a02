"""Rebuild the report figures from saved tables and the subset cache.

The example-slice panel is stored in data/figure_inputs.npz by main.py.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from trunkdet.config import apply_mode, load_config  # noqa: E402
from trunkdet.figures import write_all_figures  # noqa: E402
from trunkdet.io import TreeCloud  # noqa: E402
from trunkdet.paths import resolve  # noqa: E402


def main() -> None:
    cfg = apply_mode(load_config(ROOT / "configs" / "default.yml"))
    results = resolve(cfg["output"]["results_dir"])
    cache = np.load(results / "figure_inputs.npz")
    cloud = TreeCloud(cache["disp_x"], cache["disp_y"], cache["disp_z"], cache["disp_h"], None)
    circles = pd.read_csv(results / "circles.csv")
    example = {
        "slice_id": int(cache["slice_id"][0]),
        "s_low": float(cache["s_low"][0]),
        "s_high": float(cache["s_high"][0]),
        "xy": np.column_stack((cache["slice_x"], cache["slice_y"])),
        "labels": cache["slice_label"],
        "circles": circles[circles["slice_id"] == int(cache["slice_id"][0])],
    }
    points = pd.DataFrame(
        {
            "x": cache["trunk_x"],
            "y": cache["trunk_y"],
            "z": cache["trunk_z"],
            "h": cache["trunk_h"],
            "trunk_id": cache["trunk_id"],
        }
    )
    result = {
        "circles": circles,
        "trunks": pd.read_csv(results / "trees_all.csv"),
        "points": points,
        "example_slice": example,
    }
    write_all_figures(cloud, result, cfg, resolve(cfg["output"]["figures_dir"]))
    print("Wrote figures to", resolve(cfg["output"]["figures_dir"]))


if __name__ == "__main__":
    main()
