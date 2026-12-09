"""YAML config loading and the legacy parameter profile."""

from copy import deepcopy

import yaml


def load_config(path) -> dict:
    with open(path, encoding="utf-8") as handle:
        cfg = yaml.safe_load(handle)
    if not isinstance(cfg, dict):
        raise ValueError(f"Config must be a mapping: {path}")
    return cfg


def apply_mode(cfg: dict) -> dict:
    """Return a copy. Legacy restores the course-code behaviour on this pipeline.

    The legacy profile slices raw elevation, keeps only the lowest 11 of 30
    slices, scores circles by mean residual, and uses the original TLS
    thresholds. Modified mode slices height above ground.
    """
    cfg = deepcopy(cfg)
    mode = cfg.get("mode", "modified")
    cfg["mode"] = mode
    if mode != "legacy":
        cfg["slicing"]["use_height_above_ground"] = True
        cfg["slicing"]["max_slice_index"] = None
        return cfg

    cfg["slicing"]["use_height_above_ground"] = False
    cfg["slicing"]["tree_max_height"] = 20.0
    cfg["slicing"]["slice_num"] = 30
    cfg["slicing"]["max_slice_index"] = 10

    cfg["dbscan_slice"]["eps"] = 0.1
    cfg["dbscan_slice"]["min_samples"] = 5
    cfg["dbscan_slice"]["min_cluster_points"] = 200

    cfg["ransac"]["max_iter"] = 50
    cfg["ransac"]["threshold_dis"] = 0.15
    cfg["ransac"]["score"] = "mean_residual"
    cfg["ransac"]["refine_least_squares"] = False

    cfg["filter"]["r_min"] = 0.0
    cfg["filter"]["r_max"] = 2.0
    cfg["filter"]["min_inliers"] = 500
    cfg["filter"]["min_inliers_low_slice"] = 50
    cfg["filter"]["low_slice_max_index"] = 5
    cfg["filter"]["min_inlier_ratio"] = 0.0
    cfg["filter"]["max_rms"] = 1.0e9
    cfg["filter"]["min_angular_coverage"] = 0.0
    cfg["filter"]["max_centre_offset_m"] = 1.0e9

    cfg["merge"]["eps"] = 0.3
    cfg["merge"]["min_samples"] = 2
    cfg["merge"]["min_slices"] = 1

    cfg["bbox"]["margin_xy"] = 0.2
    cfg["bbox"]["z_mode"] = "global"
    return cfg


def set_nested(cfg: dict, dotted: str, value) -> None:
    keys = dotted.split(".")
    node = cfg
    for key in keys[:-1]:
        node = node[key]
    node[keys[-1]] = value


def bbox_from_cfg(cfg: dict):
    box = cfg["data"]["bbox"]
    values = [box.get("xmin"), box.get("xmax"), box.get("ymin"), box.get("ymax")]
    if any(value is None for value in values):
        return None
    xmin, xmax, ymin, ymax = (float(value) for value in values)
    if xmax <= xmin or ymax <= ymin:
        raise ValueError(f"Invalid bbox: {box}")
    return xmin, xmax, ymin, ymax
