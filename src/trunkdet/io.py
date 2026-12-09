"""LAS reading, cropping, and the in-memory tree cloud."""

from __future__ import annotations

import logging
from dataclasses import dataclass

import numpy as np

from .config import bbox_from_cfg
from .ground import DTM, build_dtm
from .paths import resolve

log = logging.getLogger(__name__)


@dataclass
class TreeCloud:
    x: np.ndarray
    y: np.ndarray
    z: np.ndarray
    h: np.ndarray
    dtm: DTM | None

    def ground_z(self, x, y) -> np.ndarray:
        x = np.asarray(x, dtype=np.float64)
        y = np.asarray(y, dtype=np.float64)
        if self.dtm is None:
            return np.zeros(np.broadcast(x, y).shape, dtype=np.float64)
        return self.dtm.sample(x, y)


def _field(las, name: str) -> np.ndarray:
    wanted = name.lower()
    for dim in las.point_format.dimension_names:
        if dim.lower() == wanted:
            return np.asarray(las[dim])
    raise KeyError(
        f"LAS dimension {name!r} not found. Available: {list(las.point_format.dimension_names)}"
    )


def class_counts(values: np.ndarray) -> dict[int, int]:
    codes, counts = np.unique(values, return_counts=True)
    return {int(code): int(count) for code, count in zip(codes, counts)}


def read_las(path) -> dict:
    import laspy

    path = resolve(path)
    if not path.is_file():
        raise FileNotFoundError(
            f"Point cloud not found: {path}. Place the Assignment 1 tile at data/32-1-510-215-63.las."
        )
    log.info("Reading %s", path)
    las = laspy.read(str(path))
    labels = np.rint(_field(las, "class")).astype(np.int16)
    asprs = np.asarray(las.classification).astype(np.int16)
    info = {
        "path": str(path),
        "n_points": int(len(las.points)),
        "class_counts": class_counts(labels),
        "asprs_counts": class_counts(asprs),
        "xmin": float(np.min(las.x)),
        "xmax": float(np.max(las.x)),
        "ymin": float(np.min(las.y)),
        "ymax": float(np.max(las.y)),
        "zmin": float(np.min(las.z)),
        "zmax": float(np.max(las.z)),
    }
    log.info(
        "Tile points=%d  class counts=%s  ASPRS counts=%s",
        info["n_points"],
        info["class_counts"],
        info["asprs_counts"],
    )
    cloud = {
        "x": np.asarray(las.x, dtype=np.float64),
        "y": np.asarray(las.y, dtype=np.float64),
        "z": np.asarray(las.z, dtype=np.float64),
        "labels": labels,
        "info": info,
    }
    return cloud


def _crop_mask(x, y, bbox, buffer_m: float) -> np.ndarray:
    xmin, xmax, ymin, ymax = bbox
    return (
        (x >= xmin - buffer_m)
        & (x <= xmax + buffer_m)
        & (y >= ymin - buffer_m)
        & (y <= ymax + buffer_m)
    )


def suggest_windows(x, y, h, window=200.0, step=40.0, h_min=0.5, h_max=4.0, top=5):
    """Rank square windows by how many 10 m cells look like separated stems."""
    band = (h >= h_min) & (h <= h_max)
    xb = x[band]
    yb = y[band]
    if xb.size == 0:
        raise RuntimeError("No tree points in the trunk height band; cannot choose a subset.")
    xmin = float(x.min())
    xmax = float(x.max())
    ymin = float(y.min())
    ymax = float(y.max())
    cell = 10.0
    nx = max(int(np.ceil((xmax - xmin) / cell)), 1)
    ny = max(int(np.ceil((ymax - ymin) / cell)), 1)
    ix = np.clip(np.floor((xb - xmin) / cell).astype(np.int64), 0, nx - 1)
    iy = np.clip(np.floor((yb - ymin) / cell).astype(np.int64), 0, ny - 1)
    hist = np.zeros((ny, nx), dtype=np.int32)
    np.add.at(hist, (iy, ix), 1)

    w = int(round(window / cell))
    s = max(int(round(step / cell)), 1)
    ranked = []
    for i0 in range(0, max(ny - w, 0) + 1, s):
        for j0 in range(0, max(nx - w, 0) + 1, s):
            sub = hist[i0 : i0 + w, j0 : j0 + w]
            moderate = int(np.sum((sub >= 8) & (sub <= 120)))
            dense = int(np.sum(sub > 300))
            occupied = int(np.sum(sub > 0))
            if occupied < 30:
                continue
            score = moderate - 2 * dense
            ranked.append(
                {
                    "score": score,
                    "xmin": xmin + j0 * cell,
                    "xmax": xmin + (j0 + w) * cell,
                    "ymin": ymin + i0 * cell,
                    "ymax": ymin + (i0 + w) * cell,
                    "band_points": int(sub.sum()),
                    "moderate_cells": moderate,
                }
            )
    ranked.sort(key=lambda item: (item["score"], item["moderate_cells"]), reverse=True)
    if not ranked:
        # Fall back to a window in the middle of the tile.
        cx = 0.5 * (xmin + xmax)
        cy = 0.5 * (ymin + ymax)
        half = window / 2
        ranked.append(
            {
                "score": 0,
                "xmin": cx - half,
                "xmax": cx + half,
                "ymin": cy - half,
                "ymax": cy + half,
                "band_points": int(xb.size),
                "moderate_cells": 0,
            }
        )
    return ranked[:top], hist, (xmin, ymin, cell)


def _scalar(value) -> float:
    return float(np.asarray(value).reshape(-1)[0])


def class_values(value) -> list[int]:
    """Accept one class id or a list. Order is kept, duplicates are dropped."""
    raw = value if isinstance(value, (list, tuple)) else [value]
    values: list[int] = []
    for item in raw:
        code = int(item)
        if code not in values:
            values.append(code)
    if not values:
        raise ValueError("tree_value must contain at least one class id")
    return values


def _label_mask(labels: np.ndarray, value) -> np.ndarray:
    return np.isin(labels, np.array(class_values(value), dtype=labels.dtype))


def cache_matches(cache_path, cfg, bbox) -> bool:
    if not cache_path.is_file():
        return False
    with np.load(cache_path, allow_pickle=False) as data:
        stored = tuple(float(v) for v in np.asarray(data["bbox"]).reshape(-1))
        same_box = np.allclose(stored, bbox, rtol=0, atol=1e-6)
        same_grid = abs(_scalar(data["grid_size"]) - float(cfg["ground"]["grid_size"])) < 1e-9
        same_file = str(np.asarray(data["las_path"]).reshape(-1)[0]) == str(resolve(cfg["data"]["las_path"]))
        if "tree_values" not in data.files:
            return False
        stored_classes = np.sort(np.asarray(data["tree_values"]).reshape(-1).astype(int))
        wanted = np.sort(np.array(class_values(cfg["data"]["tree_value"]), dtype=int))
        same_classes = np.array_equal(stored_classes, wanted)
    return bool(same_box and same_grid and same_file and same_classes)


def save_cache(path, cloud: TreeCloud, cfg, bbox, info: dict) -> None:
    path = resolve(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    dtm = cloud.dtm
    np.savez_compressed(
        path,
        tree_x=cloud.x,
        tree_y=cloud.y,
        tree_z=cloud.z,
        tree_h=cloud.h,
        dtm_z=dtm.z,
        dtm_origin=np.array([dtm.xmin, dtm.ymin], dtype=np.float64),
        grid_size=np.array([dtm.grid], dtype=np.float64),
        bbox=np.array(bbox, dtype=np.float64),
        las_path=np.array(str(resolve(cfg["data"]["las_path"]))),
        n_tile=np.array([info["n_points"]], dtype=np.int64),
        tree_values=np.array(class_values(cfg["data"]["tree_value"]), dtype=np.int16),
    )
    log.info("Cached %d tree points to %s", cloud.x.size, path)


def load_cache(path) -> tuple[TreeCloud, dict]:
    with np.load(path, allow_pickle=False) as data:
        origin = np.asarray(data["dtm_origin"]).reshape(-1)
        dtm = DTM(
            float(origin[0]),
            float(origin[1]),
            _scalar(data["grid_size"]),
            np.array(data["dtm_z"]),
        )
        cloud = TreeCloud(
            np.array(data["tree_x"]),
            np.array(data["tree_y"]),
            np.array(data["tree_z"]),
            np.array(data["tree_h"]),
            dtm,
        )
        info = {
            "cache": str(path),
            "n_tile": int(_scalar(data["n_tile"])),
            "from_cache": True,
            "n_tree_subset": int(cloud.x.size),
        }
    log.info("Loaded cached subset with %d tree points", cloud.x.size)
    return cloud, info


def cloud_from_arrays(x, y, z, h, dtm) -> TreeCloud:
    return TreeCloud(
        np.asarray(x, dtype=np.float64),
        np.asarray(y, dtype=np.float64),
        np.asarray(z, dtype=np.float64),
        np.asarray(h, dtype=np.float64),
        dtm,
    )


def load_subset(cfg: dict) -> tuple[TreeCloud, dict]:
    """Load tree points inside the configured bbox, with height above ground."""
    bbox = bbox_from_cfg(cfg)
    if bbox is None:
        raise RuntimeError("data.bbox is empty. Run main.py --choose-subset first.")
    cache_path = resolve(cfg["data"]["cache_path"])
    if cache_matches(cache_path, cfg, bbox):
        return load_cache(cache_path)

    raw = read_las(cfg["data"]["las_path"])
    labels = raw["labels"]
    tree_value = class_values(cfg["data"]["tree_value"])
    ground_value = int(cfg["data"]["ground_value"])
    trees = _label_mask(labels, tree_value)
    ground = labels == ground_value
    if not np.any(trees):
        raise RuntimeError(f"No points with {cfg['data']['tree_field']} in {tree_value}")
    if not np.any(ground):
        raise RuntimeError(f"No points with {cfg['data']['ground_field']} == {ground_value}")

    buffer_m = float(cfg["data"]["ground_buffer_m"])
    tmask = trees & _crop_mask(raw["x"], raw["y"], bbox, 0.0)
    gmask = ground & _crop_mask(raw["x"], raw["y"], bbox, buffer_m)
    if tmask.sum() < 10:
        raise RuntimeError("The bbox contains fewer than 10 tree points.")
    if gmask.sum() < 10:
        raise RuntimeError("The bbox contains fewer than 10 ground points.")

    dtm = build_dtm(raw["x"][gmask], raw["y"][gmask], raw["z"][gmask], float(cfg["ground"]["grid_size"]))
    tx = raw["x"][tmask]
    ty = raw["y"][tmask]
    tz = raw["z"][tmask]
    h = tz - dtm.sample(tx, ty)
    cloud = cloud_from_arrays(tx, ty, tz, h, dtm)
    info = dict(raw["info"])
    info.update(
        {
            "from_cache": False,
            "n_tree_subset": int(tx.size),
            "n_ground_subset": int(gmask.sum()),
            "bbox": bbox,
        }
    )
    save_cache(cache_path, cloud, cfg, bbox, info)
    return cloud, info


def preview_for_subset(cfg: dict):
    """Read the whole tile and rank candidate bboxes. Used once, before the bbox is fixed."""
    raw = read_las(cfg["data"]["las_path"])
    labels = raw["labels"]
    trees = _label_mask(labels, cfg["data"]["tree_value"])
    ground = labels == int(cfg["data"]["ground_value"])
    grid = float(cfg["ground"]["grid_size"])
    # A 2 m grid is enough to rank windows and keeps the one-off preview fast.
    dtm = build_dtm(raw["x"][ground], raw["y"][ground], raw["z"][ground], max(grid, 2.0))
    tx = raw["x"][trees]
    ty = raw["y"][trees]
    tz = raw["z"][trees]
    h = tz - dtm.sample(tx, ty)
    ranked, hist, origin = suggest_windows(
        tx,
        ty,
        h,
        h_min=float(cfg["slicing"]["h_min"]),
        h_max=float(cfg["slicing"]["h_max"]),
    )
    info = dict(raw["info"])
    return tx, ty, h, ranked, info
