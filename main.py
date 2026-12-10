"""Run the trunk pipeline from a YAML config."""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".mplconfig"))
os.environ.setdefault("LOKY_MAX_CPU_COUNT", "4")
sys.path.insert(0, str(ROOT / "src"))

from trunkdet.config import apply_mode, bbox_from_cfg, load_config  # noqa: E402
from trunkdet.figures import plot_tile_locator, write_all_figures  # noqa: E402
from trunkdet.io import load_subset, preview_for_subset  # noqa: E402
from trunkdet.paths import resolve  # noqa: E402
from trunkdet.pipeline import run_detection  # noqa: E402
from trunkdet.reporting import write_results_summary  # noqa: E402


def export_trunk_las(path: Path, points, write_csv: bool = True) -> None:
    import laspy
    import numpy as np

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if points is None or points.empty:
        logging.getLogger(__name__).warning("No trunk points to export.")
        return
    header = laspy.LasHeader(point_format=3, version="1.2")
    header.scales = np.array([0.001, 0.001, 0.001])
    header.offsets = np.array(
        [float(points.x.min()), float(points.y.min()), float(points.z.min())]
    )
    las = laspy.LasData(header)
    las.x = points.x.to_numpy()
    las.y = points.y.to_numpy()
    las.z = points.z.to_numpy()
    las.add_extra_dim(laspy.ExtraBytesParams(name="trunk_id", type=np.int32))
    las["trunk_id"] = points.trunk_id.to_numpy().astype(np.int32)
    las.write(str(path))
    if write_csv:
        points.to_csv(path.with_suffix(".csv"), index=False)
    logging.getLogger(__name__).info("Wrote %s (%d points)", path, len(points))


def export_individual_trunks(directory: Path, points) -> None:
    """One LAS file per accepted trunk. The combined export is unchanged."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    for old in directory.glob("trunk_*.las"):
        old.unlink()
    if points is None or points.empty:
        return
    for trunk_id, group in points.groupby("trunk_id"):
        export_trunk_las(directory / f"trunk_{int(trunk_id)}.las", group, write_csv=False)


def save_figure_inputs(cloud, result: dict, results_dir: Path) -> None:
    import numpy as np

    rng = np.random.default_rng(0)
    n = cloud.x.size
    take = np.arange(n) if n <= 60000 else rng.choice(n, size=60000, replace=False)
    example = result.get("example_slice") or {}
    xy = example.get("xy", np.zeros((0, 2)))
    labels = example.get("labels", np.zeros(0, dtype=np.int32))
    points = result["points"]
    np.savez_compressed(
        results_dir / "figure_inputs.npz",
        disp_x=cloud.x[take],
        disp_y=cloud.y[take],
        disp_z=cloud.z[take],
        disp_h=cloud.h[take],
        slice_x=xy[:, 0] if len(xy) else np.zeros(0),
        slice_y=xy[:, 1] if len(xy) else np.zeros(0),
        slice_label=labels,
        slice_id=np.array([example.get("slice_id", -1)]),
        s_low=np.array([example.get("s_low", np.nan)]),
        s_high=np.array([example.get("s_high", np.nan)]),
        trunk_x=points.x.to_numpy() if len(points) else np.zeros(0),
        trunk_y=points.y.to_numpy() if len(points) else np.zeros(0),
        trunk_z=points.z.to_numpy() if len(points) else np.zeros(0),
        trunk_h=points.h.to_numpy() if len(points) else np.zeros(0),
        trunk_id=points.trunk_id.to_numpy() if len(points) else np.zeros(0, dtype=np.int32),
    )


def save_tables(result: dict, results_dir: Path) -> None:
    results_dir.mkdir(parents=True, exist_ok=True)
    result["circles"].to_csv(results_dir / "circles.csv", index=False)
    result["slice_counts"].to_csv(results_dir / "slice_counts.csv", index=False)
    result["trunks"].to_csv(results_dir / "trees_all.csv", index=False)
    result["points"].to_csv(results_dir / "trunk_points.csv", index=False)
    selected = result["trunks"]
    if len(selected) and "selected" in selected.columns:
        selected = selected[selected["selected"]]
    if len(selected) and "quality_score" in selected.columns:
        selected = selected.sort_values(["quality_score", "n_points"], ascending=[False, False])
    selected.to_csv(results_dir / "trees_10.csv", index=False)
    meta_path = results_dir / "run_meta.json"
    meta = {key: _jsonable(value) for key, value in result["meta"].items()}
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")


def _jsonable(value):
    import numpy as np

    if isinstance(value, (np.floating, float)):
        if not np.isfinite(value):
            return None
        return float(value)
    if isinstance(value, (np.integer, int)):
        return int(value)
    return value


def choose_subset(cfg: dict, figures_dir: Path) -> None:
    x, y, h, ranked, info = preview_for_subset(cfg)
    figures_dir.mkdir(parents=True, exist_ok=True)
    plot_tile_locator(x, y, h, ranked, figures_dir / "02b_tile_locator.png")
    print("Tile bounds E", info["xmin"], info["xmax"], "N", info["ymin"], info["ymax"])
    print("Candidate windows, best first:")
    for rank, window in enumerate(ranked, start=1):
        print(
            f"{rank}: score={window['score']} band_points={window['band_points']} "
            f"moderate_cells={window['moderate_cells']} "
            f"xmin={window['xmin']:.1f} xmax={window['xmax']:.1f} "
            f"ymin={window['ymin']:.1f} ymax={window['ymax']:.1f}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Detect tree trunks in an ALS tile.")
    parser.add_argument("--config", default="configs/default.yml")
    parser.add_argument(
        "--choose-subset",
        action="store_true",
        help="Rank subset windows and write figures/02b_tile_locator.png.",
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    cfg = apply_mode(load_config(resolve(args.config)))
    figures_dir = resolve(cfg["output"]["figures_dir"])
    results_dir = resolve(cfg["output"]["results_dir"])
    if args.choose_subset or bbox_from_cfg(cfg) is None:
        choose_subset(cfg, figures_dir)
        if bbox_from_cfg(cfg) is None:
            print("Set data.bbox in the config, then run main.py again.")
            return
        if args.choose_subset:
            return

    cloud, info = load_subset(cfg)
    info["n_tree_subset"] = int(cloud.x.size)
    info.setdefault("n_points", info.get("n_tile"))
    result = run_detection(cloud, cfg)
    result["meta"]["n_tree_subset"] = int(cloud.x.size)
    save_tables(result, results_dir)
    save_figure_inputs(cloud, result, results_dir)
    write_all_figures(cloud, result, cfg, figures_dir)
    export_trunk_las(resolve(cfg["output"]["trunk_las"]), result["points"])
    export_individual_trunks(results_dir / "trunks", result["points"])
    experiments_path = results_dir / "experiments_summary.csv"
    experiments = None
    if experiments_path.is_file():
        import pandas as pd

        experiments = pd.read_csv(experiments_path)
    notes_path = results_dir / "discussion.md"
    notes = notes_path.read_text(encoding="utf-8") if notes_path.is_file() else ""
    write_results_summary(
        results_dir / "results_summary.md",
        cfg,
        info,
        result["meta"],
        result["trunks"],
        experiments,
        notes,
    )
    print(
        f"Trunks: {result['meta']['n_trunks']}. "
        f"Selected: {int(result['trunks']['selected'].sum()) if len(result['trunks']) else 0}. "
        f"Runtime: {result['meta']['runtime_s']:.1f} s."
    )


if __name__ == "__main__":
    main()
