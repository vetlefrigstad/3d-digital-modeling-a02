"""Thresholds that decide whether a fitted circle can belong to a trunk."""

from __future__ import annotations


def circle_passes(row: dict, filt: dict) -> bool:
    radius = row["r"]
    if radius < float(filt["r_min"]) or radius > float(filt["r_max"]):
        return False
    min_inliers = int(filt["min_inliers"])
    low = filt.get("min_inliers_low_slice")
    if low is not None and int(row["slice_id"]) <= int(filt["low_slice_max_index"]):
        min_inliers = int(low)
    if int(row["n_inliers"]) < min_inliers:
        return False
    if float(row["inlier_ratio"]) < float(filt["min_inlier_ratio"]):
        return False
    if float(row["rms"]) > float(filt["max_rms"]):
        return False
    if float(row["angular_coverage"]) < float(filt["min_angular_coverage"]):
        return False
    if float(row["centre_offset"]) > float(filt.get("max_centre_offset_m", 1.0e9)):
        return False
    return True
