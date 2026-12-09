"""Seeded 3-point RANSAC circle fit.

The circle through three points follows the course implementation by Gefei Kong
(TBA4256 example code, MIT). Samples that are almost collinear are rejected.
The search is seeded so a config seed reproduces the same circles.
"""

from __future__ import annotations

import numpy as np


def theoretical_iterations(inlier_ratio: float, confidence: float = 0.99, sample_size: int = 3) -> float:
    """N = log(1 - p) / log(1 - w^s). A ratio of 1 means the first sample succeeds."""
    if inlier_ratio >= 0.999:
        return 1.0
    w = float(np.clip(inlier_ratio, 1e-6, 1.0 - 1e-9))
    return float(np.log(1.0 - confidence) / np.log(1.0 - w**sample_size))


def angular_coverage(xy: np.ndarray, cx: float, cy: float, n_bins: int = 12) -> float:
    """Fraction of equal angle sectors around the centre that contain an inlier."""
    if len(xy) == 0:
        return 0.0
    ang = np.arctan2(xy[:, 1] - cy, xy[:, 0] - cx)
    bins = np.floor((ang + np.pi) / (2.0 * np.pi) * n_bins).astype(np.int64)
    bins = np.clip(bins, 0, n_bins - 1)
    return float(np.unique(bins).size / n_bins)


def kasa_circle(xy: np.ndarray):
    """Algebraic (Kåsa) circle fit. Returns (cx, cy, r) or None."""
    if len(xy) < 3:
        return None
    x = xy[:, 0]
    y = xy[:, 1]
    design = np.column_stack((x, y, np.ones(len(xy))))
    target = -(x * x + y * y)
    coef, *_ = np.linalg.lstsq(design, target, rcond=None)
    d_coef, e_coef, f_coef = (float(v) for v in coef)
    cx = -d_coef / 2.0
    cy = -e_coef / 2.0
    radius_sq = cx * cx + cy * cy - f_coef
    if not np.isfinite(radius_sq) or radius_sq <= 0:
        return None
    return cx, cy, float(np.sqrt(radius_sq))


def _circles_from_triplets(p1, p2, p3):
    a = p2[:, 0] - p1[:, 0]
    b = p2[:, 1] - p1[:, 1]
    c = p3[:, 0] - p2[:, 0]
    d = p3[:, 1] - p2[:, 1]
    det = a * d - b * c
    b0 = p2[:, 0] ** 2 + p2[:, 1] ** 2 - p1[:, 0] ** 2 - p1[:, 1] ** 2
    b1 = p3[:, 0] ** 2 + p3[:, 1] ** 2 - p2[:, 0] ** 2 - p2[:, 1] ** 2
    with np.errstate(divide="ignore", invalid="ignore"):
        cx = (d * b0 - b * b1) / det / 2.0
        cy = (-c * b0 + a * b1) / det / 2.0
    radius = np.hypot(cx - p1[:, 0], cy - p1[:, 1])
    return cx, cy, radius, det


def _metrics(xy, cx, cy, radius, threshold):
    resid = np.abs(np.hypot(xy[:, 0] - cx, xy[:, 1] - cy) - radius)
    inliers = resid <= threshold
    n_in = int(inliers.sum())
    if n_in < 3:
        return None
    rms = float(np.sqrt(np.mean(resid[inliers] ** 2)))
    median = np.median(xy, axis=0)
    return {
        "c_x": float(cx),
        "c_y": float(cy),
        "r": float(radius),
        "err_mean": float(np.mean(resid)),
        "rms": rms,
        "n_points": int(len(xy)),
        "n_inliers": n_in,
        "inlier_ratio": float(n_in / len(xy)),
        "angular_coverage": angular_coverage(xy[inliers], cx, cy),
        "centre_offset": float(np.hypot(cx - median[0], cy - median[1])),
    }


def fit_circle_ransac(xy: np.ndarray, ransac_cfg: dict, rng: np.random.Generator):
    """Fit one circle. `score` is `inlier_count` or `mean_residual`."""
    xy = np.asarray(xy, dtype=np.float64)
    n = xy.shape[0]
    if n < 3:
        return None
    max_iter = int(ransac_cfg["max_iter"])
    threshold = float(ransac_cfg["threshold_dis"])
    score = ransac_cfg.get("score", "inlier_count")
    refine = bool(ransac_cfg.get("refine_least_squares", False))
    max_fit = int(ransac_cfg.get("max_fit_points", 4000))

    if n > max_fit:
        xy_fit = xy[rng.choice(n, size=max_fit, replace=False)]
    else:
        xy_fit = xy
    n_fit = xy_fit.shape[0]

    best = None
    done = 0
    batch = 80
    while done < max_iter:
        m = min(batch, max_iter - done)
        done += m
        idx = rng.integers(0, n_fit, size=(m, 3))
        distinct = (idx[:, 0] != idx[:, 1]) & (idx[:, 0] != idx[:, 2]) & (idx[:, 1] != idx[:, 2])
        if not np.any(distinct):
            continue
        idx = idx[distinct]
        cx, cy, radius, det = _circles_from_triplets(xy_fit[idx[:, 0]], xy_fit[idx[:, 1]], xy_fit[idx[:, 2]])
        valid = (
            np.isfinite(cx)
            & np.isfinite(cy)
            & np.isfinite(radius)
            & (np.abs(det) > 1e-4)
            & (radius >= 0.02)
            & (radius <= 5.0)
        )
        if not np.any(valid):
            continue
        cx = cx[valid]
        cy = cy[valid]
        radius = radius[valid]
        dist = np.hypot(xy_fit[None, :, 0] - cx[:, None], xy_fit[None, :, 1] - cy[:, None])
        resid = np.abs(dist - radius[:, None])
        inlier = resid <= threshold
        counts = inlier.sum(axis=1)
        mean_all = resid.mean(axis=1)
        mean_in = np.divide((resid * inlier).sum(axis=1), np.maximum(counts, 1))
        enough = counts >= 3
        if not np.any(enough):
            continue
        if score == "mean_residual":
            mean_all = np.where(enough, mean_all, np.inf)
            pick = int(np.argmin(mean_all))
            better = best is None or mean_all[pick] < best["err_mean"]
        else:
            # More inliers wins. Equal counts are broken by the mean inlier residual.
            counts_rank = np.where(enough, counts, -1)
            order = np.lexsort((mean_in, -counts_rank))
            pick = int(order[0])
            better = best is None or counts[pick] > best["n_inliers"] or (
                counts[pick] == best["n_inliers"] and mean_in[pick] < best["mean_in"]
            )
        if counts[pick] < 3:
            continue
        if better:
            best = {
                "c_x": float(cx[pick]),
                "c_y": float(cy[pick]),
                "r": float(radius[pick]),
                "err_mean": float(mean_all[pick]),
                "n_inliers": int(counts[pick]),
                "mean_in": float(mean_in[pick]),
            }
    if best is None:
        return None

    r_ransac = best["r"]
    fitted = _metrics(xy, best["c_x"], best["c_y"], best["r"], threshold)
    if fitted is None:
        return None
    fitted["r_ransac"] = float(r_ransac)

    if refine:
        inliers = np.abs(np.hypot(xy[:, 0] - fitted["c_x"], xy[:, 1] - fitted["c_y"]) - fitted["r"]) <= threshold
        refined = kasa_circle(xy[inliers])
        if refined is not None:
            cx, cy, radius = refined
            shift = float(np.hypot(cx - fitted["c_x"], cy - fitted["c_y"]))
            if 0.02 <= radius <= 5.0 and shift <= 1.0:
                updated = _metrics(xy, cx, cy, radius, threshold)
                if updated is not None and updated["n_inliers"] >= fitted["n_inliers"]:
                    updated["r_ransac"] = float(r_ransac)
                    fitted = updated
    return fitted
