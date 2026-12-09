"""Merge slice circles into trunks and extract points from the tree cloud."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from .clustering import cluster_centres
from .metrics import quality_score

TRUNK_COLUMNS = [
    "tree_id",
    "centre_e",
    "centre_n",
    "diameter_m",
    "diameter_min_m",
    "diameter_max_m",
    "n_slices",
    "bbox_height_m",
    "z_min",
    "z_max",
    "h_min",
    "h_max",
    "inlier_ratio",
    "rms",
    "angular_coverage",
    "std_centre_m",
    "std_radius_m",
    "crown_points",
    "quality_score",
    "n_points",
    "bbox_xmin",
    "bbox_xmax",
    "bbox_ymin",
    "bbox_ymax",
    "selected",
]


def empty_trunks() -> pd.DataFrame:
    return pd.DataFrame(columns=TRUNK_COLUMNS)


def _crown_counter(cloud, h_min: float):
    high = cloud.h >= h_min
    if not np.any(high):
        return None
    return cKDTree(np.column_stack((cloud.x[high], cloud.y[high])))


def _crown_count(tree, cx: float, cy: float, radius: float) -> int:
    if tree is None:
        return 0
    count = tree.query_ball_point([cx, cy], r=radius, return_length=True)
    return int(np.atleast_1d(count)[0])


def build_trunks(circles: pd.DataFrame, cloud, cfg: dict) -> tuple[pd.DataFrame, pd.DataFrame, int]:
    """Return trunk table, extracted points, and the raw centre-cluster count."""
    if circles.empty or "trunk_id" not in circles.columns:
        return empty_trunks(), pd.DataFrame(columns=["x", "y", "z", "h", "trunk_id"]), 0

    labelled = circles[circles["trunk_id"] >= 0]
    raw_ids = sorted(int(v) for v in labelled["trunk_id"].unique())
    if not raw_ids:
        return empty_trunks(), pd.DataFrame(columns=["x", "y", "z", "h", "trunk_id"]), 0

    use_h = bool(cfg["slicing"]["use_height_above_ground"])
    global_z = cfg["bbox"]["z_mode"] == "global"
    if global_z:
        g_low = float(labelled["s_low"].min())
        g_high = float(labelled["s_high"].max())
    else:
        g_low = g_high = None

    crown_tree = _crown_counter(cloud, float(cfg["crown"]["h_min"]))
    margin = float(cfg["bbox"]["margin_xy"])
    min_slices = int(cfg["merge"]["min_slices"])
    records = []
    point_frames = []
    tree_id = 0
    for raw_id in raw_ids:
        group = labelled[labelled["trunk_id"] == raw_id]
        n_slices = int(group["slice_id"].nunique())
        if n_slices < min_slices:
            continue
        cx = float(np.median(group["c_x"]))
        cy = float(np.median(group["c_y"]))
        r_med = float(np.median(group["r"]))
        r_min = float(group["r"].min())
        r_max = float(group["r"].max())
        xmin = float((group["c_x"] - group["r"]).min() - margin)
        xmax = float((group["c_x"] + group["r"]).max() + margin)
        ymin = float((group["c_y"] - group["r"]).min() - margin)
        ymax = float((group["c_y"] + group["r"]).max() + margin)
        if global_z:
            s_low, s_high = g_low, g_high
        else:
            s_low = float(group["s_low"].min())
            s_high = float(group["s_high"].max())
        ground_z = float(cloud.ground_z(np.array([cx]), np.array([cy]))[0])
        in_xy = (
            (cloud.x >= xmin) & (cloud.x <= xmax) & (cloud.y >= ymin) & (cloud.y <= ymax)
        )
        if use_h:
            h_min, h_max = s_low, s_high
            z_min = ground_z + h_min
            z_max = ground_z + h_max
            selected = in_xy & (cloud.h >= h_min) & (cloud.h <= h_max)
        else:
            z_min, z_max = s_low, s_high
            h_min = z_min - ground_z
            h_max = z_max - ground_z
            selected = in_xy & (cloud.z >= z_min) & (cloud.z <= z_max)
        n_points = int(np.count_nonzero(selected))
        if n_points == 0:
            continue
        if len(group) > 1:
            std_centre = float(np.hypot(group["c_x"].std(ddof=0), group["c_y"].std(ddof=0)))
            std_radius = float(group["r"].std(ddof=0))
        else:
            std_centre = 0.0
            std_radius = 0.0
        record = {
            "tree_id": tree_id,
            "centre_e": cx,
            "centre_n": cy,
            "diameter_m": 2.0 * r_med,
            "diameter_min_m": 2.0 * r_min,
            "diameter_max_m": 2.0 * r_max,
            "n_slices": n_slices,
            "bbox_height_m": float(z_max - z_min),
            "z_min": float(z_min),
            "z_max": float(z_max),
            "h_min": float(h_min),
            "h_max": float(h_max),
            "inlier_ratio": float(group["inlier_ratio"].median()),
            "rms": float(group["rms"].median()),
            "angular_coverage": float(group["angular_coverage"].median()),
            "std_centre_m": std_centre,
            "std_radius_m": std_radius,
            "crown_points": _crown_count(crown_tree, cx, cy, float(cfg["crown"]["radius_m"])),
            "n_points": n_points,
            "bbox_xmin": xmin,
            "bbox_xmax": xmax,
            "bbox_ymin": ymin,
            "bbox_ymax": ymax,
            "selected": False,
        }
        record["quality_score"] = quality_score(record, rms_ref=float(cfg["filter"]["max_rms"]))
        records.append(record)
        point_frames.append(
            pd.DataFrame(
                {
                    "x": cloud.x[selected],
                    "y": cloud.y[selected],
                    "z": cloud.z[selected],
                    "h": cloud.h[selected],
                    "trunk_id": tree_id,
                }
            )
        )
        tree_id += 1

    trunks = pd.DataFrame.from_records(records, columns=TRUNK_COLUMNS) if records else empty_trunks()
    points = (
        pd.concat(point_frames, ignore_index=True)
        if point_frames
        else pd.DataFrame(columns=["x", "y", "z", "h", "trunk_id"])
    )
    return trunks, points, len(raw_ids)


def label_circle_trunks(circles: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """DBSCAN on kept circle centres. Noise and rejected circles get trunk_id -1."""
    circles = circles.copy()
    circles["trunk_id"] = -1
    if circles.empty:
        return circles
    kept = circles[circles["kept"]]
    min_samples = int(cfg["merge"]["min_samples"])
    if len(kept) < min_samples:
        return circles
    labels = cluster_centres(
        kept[["c_x", "c_y"]].to_numpy(),
        float(cfg["merge"]["eps"]),
        min_samples,
    )
    circles.loc[kept.index, "trunk_id"] = labels
    return circles
