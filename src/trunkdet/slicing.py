"""Horizontal slices along height above ground, or along raw z in legacy mode."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class Slice:
    slice_id: int
    s_low: float
    s_high: float
    idx: np.ndarray


def _edges_from_thickness(low: float, high: float, thickness: float) -> np.ndarray:
    n = max(int(round((high - low) / thickness)), 1)
    edges = low + np.arange(n + 1, dtype=np.float64) * thickness
    edges = np.round(edges, 5)
    edges[0] = low
    edges[-1] = high
    return edges


def make_slices(cloud, cfg: dict) -> list[Slice]:
    slicing = cfg["slicing"]
    use_h = bool(slicing["use_height_above_ground"])
    if use_h:
        coord = cloud.h
        edges = _edges_from_thickness(
            float(slicing["h_min"]),
            float(slicing["h_max"]),
            float(slicing["delta_h"]),
        )
        source = np.arange(coord.size)
    else:
        limit = float(slicing["tree_max_height"])
        source = np.flatnonzero(cloud.z < limit)
        coord = cloud.z[source]
        if coord.size == 0:
            return []
        edges = np.linspace(float(coord.min()), float(min(limit, coord.max())), int(slicing["slice_num"]) + 1)

    max_index = slicing.get("max_slice_index")
    slices = []
    for i in range(len(edges) - 1):
        if max_index is not None and i > int(max_index):
            break
        low = float(edges[i])
        high = float(edges[i + 1])
        if i == len(edges) - 2:
            local = np.flatnonzero((coord >= low) & (coord <= high))
        else:
            local = np.flatnonzero((coord >= low) & (coord < high))
        if local.size == 0:
            continue
        slices.append(Slice(slice_id=i, s_low=low, s_high=high, idx=source[local]))
    return slices
