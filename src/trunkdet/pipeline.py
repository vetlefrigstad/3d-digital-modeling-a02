"""End-to-end detection from a tree cloud and a config."""

from __future__ import annotations

import logging
import time

import numpy as np
import pandas as pd
from tqdm import tqdm

from .clustering import cluster_xy
from .filtering import circle_passes
from .metrics import select_spread
from .ransac_circle import fit_circle_ransac, theoretical_iterations
from .slicing import make_slices
from .trunks import build_trunks, label_circle_trunks

log = logging.getLogger(__name__)

CIRCLE_COLUMNS = [
    "slice_id",
    "s_low",
    "s_high",
    "cluster_id",
    "c_x",
    "c_y",
    "r",
    "r_ransac",
    "err_mean",
    "rms",
    "n_points",
    "n_inliers",
    "inlier_ratio",
    "angular_coverage",
    "centre_offset",
    "kept",
    "trunk_id",
]


def empty_circles() -> pd.DataFrame:
    return pd.DataFrame(columns=CIRCLE_COLUMNS)


def _subsample(xy, labels, limit, rng):
    if len(xy) <= limit:
        return xy, labels
    take = rng.choice(len(xy), size=limit, replace=False)
    return xy[take], labels[take]


def run_detection(cloud, cfg: dict) -> dict:
    """Slice, cluster, fit circles, merge trunks, and select the report trees."""
    started = time.perf_counter()
    slices = make_slices(cloud, cfg)
    log.info("Slices with points: %d", len(slices))
    rows = []
    slice_counts = []
    example = None
    best_kept = -1
    preview_rng = np.random.default_rng(int(cfg["ransac"]["seed"]))
    min_cluster = int(cfg["dbscan_slice"]["min_cluster_points"])
    eps = float(cfg["dbscan_slice"]["eps"])
    min_samples = int(cfg["dbscan_slice"]["min_samples"])

    for sl in tqdm(slices, desc="slices", unit="slice"):
        xy = np.column_stack((cloud.x[sl.idx], cloud.y[sl.idx]))
        labels = cluster_xy(xy, eps, min_samples)
        n_clusters = int(len(set(labels) - {-1}))
        slice_counts.append(
            {
                "slice_id": sl.slice_id,
                "s_low": sl.s_low,
                "s_high": sl.s_high,
                "n_points": int(len(sl.idx)),
                "n_clusters": n_clusters,
            }
        )
        kept_here = 0
        for lab in sorted(int(v) for v in set(labels) if v >= 0):
            members = np.flatnonzero(labels == lab)
            if members.size < min_cluster:
                continue
            rng = np.random.default_rng([int(cfg["ransac"]["seed"]), int(sl.slice_id), int(lab)])
            fitted = fit_circle_ransac(xy[members], cfg["ransac"], rng)
            if fitted is None:
                continue
            row = {
                "slice_id": sl.slice_id,
                "s_low": sl.s_low,
                "s_high": sl.s_high,
                "cluster_id": lab,
                **fitted,
            }
            row["kept"] = circle_passes(row, cfg["filter"])
            row["trunk_id"] = -1
            rows.append(row)
            if row["kept"]:
                kept_here += 1
        if kept_here > best_kept:
            preview_xy, preview_labels = _subsample(xy, labels, 25000, preview_rng)
            example = {
                "slice_id": sl.slice_id,
                "s_low": sl.s_low,
                "s_high": sl.s_high,
                "xy": preview_xy,
                "labels": preview_labels,
            }
            best_kept = kept_here

    circles = pd.DataFrame.from_records(rows, columns=CIRCLE_COLUMNS) if rows else empty_circles()
    circles = label_circle_trunks(circles, cfg)
    if example is not None and not circles.empty:
        example["circles"] = circles[circles["slice_id"] == example["slice_id"]].copy()
    elif example is not None:
        example["circles"] = empty_circles()

    trunks, points, n_raw = build_trunks(circles, cloud, cfg)
    selection = cfg["selection"]
    top_n = int(selection["top_n"])
    trunks = select_spread(
        trunks,
        top_n,
        float(selection["min_separation_m"]),
        max_diameter_m=float(selection["max_diameter_m"]),
        min_angular_coverage=float(selection["min_angular_coverage"]),
    )
    n_selected = int(trunks["selected"].sum()) if len(trunks) else 0
    if len(trunks):
        n_eligible = int(
            (
                (trunks["diameter_m"] <= float(selection["max_diameter_m"]))
                & (trunks["angular_coverage"] >= float(selection["min_angular_coverage"]))
            ).sum()
        )
    else:
        n_eligible = 0
    if n_eligible < top_n:
        log.info(
            "Plausibility rule for the ten report trees; detection itself is unchanged. "
            "%d trunks passed diameter <= %.2f m and angular coverage >= %.2f; selected %d of %d.",
            n_eligible,
            float(selection["max_diameter_m"]),
            float(selection["min_angular_coverage"]),
            n_selected,
            top_n,
        )
    kept_ratio = circles.loc[circles["kept"], "inlier_ratio"] if not circles.empty else pd.Series(dtype=float)
    median_w = float(kept_ratio.median()) if len(kept_ratio) else float("nan")
    if np.isfinite(median_w):
        n_theory = theoretical_iterations(median_w, float(cfg["ransac"].get("confidence", 0.99)))
        log.info(
            "Median inlier ratio %.3f -> theoretical RANSAC iterations N=%.0f (p=%.2f, s=3)",
            median_w,
            n_theory,
            float(cfg["ransac"].get("confidence", 0.99)),
        )
    else:
        n_theory = float("nan")

    runtime = time.perf_counter() - started
    log.info(
        "Circles %d kept %d, raw trunks %d, reported %d, selected %d, runtime %.1f s",
        len(circles),
        int(circles["kept"].sum()) if len(circles) else 0,
        n_raw,
        len(trunks),
        int(trunks["selected"].sum()) if len(trunks) else 0,
        runtime,
    )
    return {
        "circles": circles,
        "trunks": trunks,
        "points": points,
        "slice_counts": pd.DataFrame(slice_counts),
        "example_slice": example,
        "meta": {
            "runtime_s": runtime,
            "n_circles": int(len(circles)),
            "n_circles_kept": int(circles["kept"].sum()) if len(circles) else 0,
            "n_trunks_raw": n_raw,
            "n_trunks": int(len(trunks)),
            "n_pass": int(len(trunks)),
            "median_inlier_ratio": median_w,
            "mean_inlier_ratio": float(kept_ratio.mean()) if len(kept_ratio) else float("nan"),
            "median_diameter_m": float(trunks["diameter_m"].median()) if len(trunks) else float("nan"),
            "mean_diameter_m": float(trunks["diameter_m"].mean()) if len(trunks) else float("nan"),
            "theoretical_iterations": n_theory,
            "n_slices_used": int(len(slices)),
        },
    }
