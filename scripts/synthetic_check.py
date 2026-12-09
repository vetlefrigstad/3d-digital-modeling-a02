"""Synthetic stems used to check the circle fit before the ALS tile is processed."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from trunkdet.config import apply_mode, load_config  # noqa: E402
from trunkdet.ground import build_dtm  # noqa: E402
from trunkdet.io import cloud_from_arrays  # noqa: E402
from trunkdet.pipeline import run_detection  # noqa: E402
from trunkdet.ransac_circle import theoretical_iterations  # noqa: E402


def _fail(message: str) -> None:
    print("FAIL:", message)
    sys.exit(1)


def make_scene(rng: np.random.Generator):
    xs = np.linspace(0.0, 20.0, 81)
    ys = np.linspace(-10.0, 10.0, 61)
    grid_x, grid_y = np.meshgrid(xs, ys)
    ground_x = grid_x.ravel()
    ground_y = grid_y.ravel()
    ground_z = 0.02 * ground_x
    dtm = build_dtm(ground_x, ground_y, ground_z, 1.0)

    stems = [(3.0, 0.0, 0.15), (8.0, 2.0, 0.25), (14.0, -1.5, 0.40)]
    chunks = []
    true_h = []
    for cx, cy, radius in stems:
        for height in np.arange(0.6, 3.6, 0.5):
            ang = rng.uniform(0.0, 2.0 * np.pi, 40)
            rad = radius + rng.normal(0.0, 0.008, 40)
            x = cx + rad * np.cos(ang)
            y = cy + rad * np.sin(ang)
            chunks.append(np.column_stack((x, y, height + 0.02 * x)))
            true_h.append(np.full(40, height))
    n_stem = sum(len(c) for c in chunks)
    fence_x = np.linspace(3.0, 15.0, 80)
    fence_y = np.full(80, -8.0) + rng.normal(0.0, 0.01, 80)
    fence_h = rng.uniform(0.8, 1.4, 80)
    chunks.append(np.column_stack((fence_x, fence_y, fence_h + 0.02 * fence_x)))
    true_h.append(fence_h)
    xyz = np.vstack(chunks)
    h_true = np.concatenate(true_h)
    h_est = xyz[:, 2] - dtm.sample(xyz[:, 0], xyz[:, 1])
    stem_err = np.abs(h_est[:n_stem] - h_true[:n_stem])
    if np.percentile(stem_err, 95) > 0.05:
        _fail(f"DTM height error is too large: p95={np.percentile(stem_err, 95):.3f} m")
    cloud = cloud_from_arrays(xyz[:, 0], xyz[:, 1], xyz[:, 2], h_est, dtm)
    return cloud, stems


def main() -> None:
    n_theory = theoretical_iterations(0.5)
    if abs(n_theory - 34.5) > 1.0:
        _fail(f"theoretical iterations for w=0.5 should be about 35, got {n_theory:.2f}")
    n_sparse = theoretical_iterations(0.3)
    if abs(n_sparse - 169) > 3:
        _fail(f"theoretical iterations for w=0.3 should be about 169, got {n_sparse:.2f}")

    cfg = apply_mode(load_config(ROOT / "configs" / "default.yml"))
    cloud, stems = make_scene(np.random.default_rng(1))
    first = run_detection(cloud, cfg)
    second = run_detection(cloud, cfg)
    trunks = first["trunks"].sort_values("centre_e")
    if len(trunks) != 3:
        _fail(f"expected 3 trunks, found {len(trunks)}\n{trunks}")
    again = second["trunks"].sort_values("centre_e")
    if not np.allclose(trunks["diameter_m"], again["diameter_m"], atol=1e-9):
        _fail("two runs with the same seed produced different diameters")
    for (_, row), (_cx, _cy, radius) in zip(trunks.iterrows(), stems):
        if abs(row["diameter_m"] - 2.0 * radius) > 0.03:
            _fail(f"diameter {row['diameter_m']:.3f} is far from {2 * radius:.3f}")
        if row["n_slices"] < 4:
            _fail(f"trunk at E={row['centre_e']:.2f} was found in only {row['n_slices']} slices")

    legacy = apply_mode(load_config(ROOT / "configs" / "default.yml"))
    legacy["mode"] = "legacy"
    legacy = apply_mode(legacy)
    legacy_result = run_detection(cloud, legacy)
    if legacy_result["trunks"] is None:
        _fail("legacy mode returned no table")
    print(
        f"OK: 3 stems, diameters {trunks['diameter_m'].round(3).tolist()}, "
        f"legacy trunks {len(legacy_result['trunks'])}"
    )


if __name__ == "__main__":
    main()
