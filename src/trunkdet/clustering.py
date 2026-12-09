"""DBSCAN clustering of slice points and of circle centres."""

from __future__ import annotations

import os

# joblib warns on this macOS build when it cannot parse the physical core count.
os.environ.setdefault("LOKY_MAX_CPU_COUNT", "4")

import numpy as np
from sklearn.cluster import DBSCAN


def cluster_xy(xy: np.ndarray, eps: float, min_samples: int) -> np.ndarray:
    """Cluster in the xy plane. Returns -1 for noise."""
    xy = np.asarray(xy, dtype=np.float64)
    if xy.shape[0] < min_samples:
        return np.full(xy.shape[0], -1, dtype=int)
    model = DBSCAN(eps=float(eps), min_samples=int(min_samples))
    return model.fit_predict(xy)


def cluster_centres(centres: np.ndarray, eps: float, min_samples: int) -> np.ndarray:
    return cluster_xy(centres, eps, min_samples)
