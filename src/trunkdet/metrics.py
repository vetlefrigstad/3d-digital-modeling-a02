"""Per-trunk quality score and the spatially spread selection of report trees."""

from __future__ import annotations

import numpy as np
import pandas as pd


def _clip01(value: float) -> float:
    return float(np.clip(value, 0.0, 1.0))


def quality_score(parts: dict, rms_ref: float = 0.15) -> float:
    """Weighted score in [0, 1].

    Weights: inlier ratio 0.25, angular coverage 0.18, RMS 0.12,
    number of slices 0.15, centre consistency 0.10, radius stability 0.12,
    crown presence 0.08.
    """
    inlier = _clip01(parts["inlier_ratio"])
    angular = _clip01(parts["angular_coverage"])
    rms_score = _clip01(1.0 - float(parts["rms"]) / rms_ref) if rms_ref > 0 else 0.0
    vertical = _clip01(float(parts["n_slices"]) / 4.0)
    consistency = _clip01(1.0 - float(parts["std_centre_m"]) / 0.30)
    radius_stability = _clip01(1.0 - float(parts["std_radius_m"]) / 0.15)
    crown = _clip01(float(parts["crown_points"]) / 5.0)
    return (
        0.25 * inlier
        + 0.18 * angular
        + 0.12 * rms_score
        + 0.15 * vertical
        + 0.10 * consistency
        + 0.12 * radius_stability
        + 0.08 * crown
    )


def select_spread(
    trunks: pd.DataFrame,
    top_n: int,
    min_separation_m: float,
    max_diameter_m: float | None = None,
    min_angular_coverage: float | None = None,
) -> pd.DataFrame:
    """Mark up to `top_n` trunks, preferring a high score and a minimum spacing.

    Diameter and angular-coverage limits are applied first and are not relaxed
    when fewer than `top_n` trunks remain.
    """
    trunks = trunks.copy()
    trunks["selected"] = False
    if trunks.empty or top_n <= 0:
        return trunks
    eligible = pd.Series(True, index=trunks.index)
    if max_diameter_m is not None:
        eligible &= trunks["diameter_m"] <= float(max_diameter_m)
    if min_angular_coverage is not None:
        eligible &= trunks["angular_coverage"] >= float(min_angular_coverage)
    work = trunks.loc[eligible].sort_values(["quality_score", "n_points"], ascending=[False, False])
    sep = float(min_separation_m)
    chosen: list = []
    while sep >= 2.0:
        chosen = []
        coords: list[tuple[float, float]] = []
        for idx, row in work.iterrows():
            if coords:
                dist = np.hypot(
                    row["centre_e"] - np.array([c[0] for c in coords]),
                    row["centre_n"] - np.array([c[1] for c in coords]),
                )
                if np.any(dist < sep):
                    continue
            chosen.append(idx)
            coords.append((float(row["centre_e"]), float(row["centre_n"])))
            if len(chosen) >= top_n:
                break
        if len(chosen) >= top_n:
            break
        sep *= 0.7
    if len(chosen) < top_n:
        for idx in work.index:
            if idx not in chosen:
                chosen.append(idx)
            if len(chosen) >= top_n:
                break
    trunks.loc[chosen, "selected"] = True
    return trunks
