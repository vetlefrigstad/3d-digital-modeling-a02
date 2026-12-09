"""Parameter experiments E1–E5 on the cached subset."""

from __future__ import annotations

import sys
from copy import deepcopy
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from trunkdet.config import apply_mode, load_config, set_nested  # noqa: E402
from trunkdet.figures import plot_experiment  # noqa: E402
from trunkdet.io import load_subset  # noqa: E402
from trunkdet.paths import resolve  # noqa: E402
from trunkdet.pipeline import run_detection  # noqa: E402


def _row(result, experiment, parameter, value) -> dict:
    meta = result["meta"]
    return {
        "experiment": experiment,
        "parameter": parameter,
        "parameter_value": value,
        "n_slices_used": meta["n_slices_used"],
        "n_circles": meta["n_circles"],
        "n_circles_kept": meta["n_circles_kept"],
        "n_trunks": meta["n_trunks_raw"],
        "n_pass": meta["n_pass"],
        "mean_diameter_m": meta["mean_diameter_m"],
        "median_diameter_m": meta["median_diameter_m"],
        "mean_inlier_ratio": meta["mean_inlier_ratio"],
        "runtime_s": round(meta["runtime_s"], 2),
    }


def _better(candidate: dict, incumbent: dict | None) -> bool:
    if incumbent is None:
        return True
    def key(item):
        diameter = item["median_diameter_m"]
        plausible = isinstance(diameter, float) and diameter == diameter and 0.15 <= diameter <= 0.80
        centre = diameter if plausible else 0.35
        return (plausible, item["n_pass"], -abs(centre - 0.35))
    return key(candidate) > key(incumbent)


def _run(cloud, cfg, experiment, parameter, value, rows, exp_dir: Path):
    cfg = apply_mode(cfg)
    exp_dir.mkdir(parents=True, exist_ok=True)
    safe = str(value).replace(".", "p")
    with (exp_dir / f"{experiment}_{parameter}_{safe}.yml").open("w", encoding="utf-8") as handle:
        yaml.safe_dump(cfg, handle, sort_keys=False)
    print(f"=== {experiment} {parameter}={value} ===", flush=True)
    result = run_detection(cloud, cfg)
    row = _row(result, experiment, parameter, value)
    rows.append(row)
    print(
        f"    trunks {row['n_trunks']} pass {row['n_pass']} "
        f"median D {row['median_diameter_m']} runtime {row['runtime_s']} s",
        flush=True,
    )
    return row


def main() -> None:
    base = load_config(ROOT / "configs" / "default.yml")
    cloud, _info = load_subset(apply_mode(deepcopy(base)))
    rows: list[dict] = []
    exp_dir = ROOT / "configs" / "experiments"
    figures = resolve(base["output"]["figures_dir"])

    best = None
    best_dh = base["slicing"]["delta_h"]
    for value in (0.3, 0.5, 1.0):
        cfg = deepcopy(base)
        set_nested(cfg, "slicing.delta_h", value)
        row = _run(cloud, cfg, "E1", "delta_h", value, rows, exp_dir)
        if _better(row, best):
            best = row
            best_dh = value

    best = None
    best_threshold = base["ransac"]["threshold_dis"]
    for value in (0.05, 0.10, 0.20):
        cfg = deepcopy(base)
        set_nested(cfg, "slicing.delta_h", best_dh)
        set_nested(cfg, "ransac.threshold_dis", value)
        row = _run(cloud, cfg, "E2", "threshold_dis", value, rows, exp_dir)
        if _better(row, best):
            best = row
            best_threshold = value

    best = None
    best_iter = base["ransac"]["max_iter"]
    for value in (50, 200, 1000):
        cfg = deepcopy(base)
        set_nested(cfg, "slicing.delta_h", best_dh)
        set_nested(cfg, "ransac.threshold_dis", best_threshold)
        set_nested(cfg, "ransac.max_iter", value)
        row = _run(cloud, cfg, "E3", "max_iter", value, rows, exp_dir)
        if _better(row, best):
            best = row
            best_iter = value

    best = None
    best_eps = base["dbscan_slice"]["eps"]
    for value in (0.15, 0.30, 0.50):
        cfg = deepcopy(base)
        set_nested(cfg, "slicing.delta_h", best_dh)
        set_nested(cfg, "ransac.threshold_dis", best_threshold)
        set_nested(cfg, "ransac.max_iter", best_iter)
        set_nested(cfg, "dbscan_slice.eps", value)
        row = _run(cloud, cfg, "E4", "eps", value, rows, exp_dir)
        if _better(row, best):
            best = row
            best_eps = value

    for mode in ("legacy", "modified"):
        cfg = deepcopy(base)
        cfg["mode"] = mode
        if mode == "modified":
            set_nested(cfg, "slicing.delta_h", best_dh)
            set_nested(cfg, "ransac.threshold_dis", best_threshold)
            set_nested(cfg, "ransac.max_iter", best_iter)
            set_nested(cfg, "dbscan_slice.eps", best_eps)
        _run(cloud, cfg, "E5", "mode", mode, rows, exp_dir)

    summary = pd.DataFrame(rows)
    out = resolve(base["output"]["results_dir"]) / "experiments_summary.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    summary.to_csv(out, index=False)
    plot_experiment(summary, "E1", "Slice thickness (m)", figures / "exp_E1_slice_thickness.png")
    plot_experiment(summary, "E2", "RANSAC distance threshold (m)", figures / "exp_E2_ransac_threshold.png")
    plot_experiment(summary, "E3", "RANSAC iterations", figures / "exp_E3_ransac_iterations.png")
    plot_experiment(summary, "E4", "DBSCAN eps (m)", figures / "exp_E4_dbscan_eps.png")
    plot_experiment(summary, "E5", "Pipeline", figures / "exp_E5_legacy_vs_modified.png")
    print("Chosen:", f"delta_h={best_dh}", f"threshold={best_threshold}", f"max_iter={best_iter}", f"eps={best_eps}")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
