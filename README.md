# Tree trunk detection (TBA4256 Assignment 2)

Detect individual tree trunks in an airborne laser-scanning point cloud by slicing the cloud at height above ground, clustering each slice with DBSCAN, fitting circles with RANSAC, and linking the circles into trunks.

The assignment asks for ten trees with a diameter and a bounding-box height, plus a short parameter study. This repository produces those tables and figures.

## Data

The pipeline is written for the Assignment 1 tile `32-1-510-215-63.las` (central Trondheim, UTM zone 32N, about 800 m by 600 m, about 21.6 million points).

Place the file here before running (it is git-ignored):

```text
data/32-1-510-215-63.las
```

Labels from Assignment 1 are stored in the extra-bytes field `class`:

| Value | Meaning        |
| ----- | -------------- |
| 1     | low vegetation |
| 2     | terrain        |
| 5     | building       |
| 8     | tree           |

The search uses `class` 1 and `class` 8. Class 1 is the 0–2 m vegetation band from Assignment 1 (ASPRS class 3), which is where the lower trunk returns sit. Class 8 is the taller vegetation. Terrain (`class == 2`) builds a 1 m minimum-z DTM. Height above ground is `h = z - DTM(x, y)`. Slices start at `h_min` = 0.5 m, so lawn returns in class 1 are left out. Empty DTM cells take the elevation of the nearest filled cell. Buildings are already removed, so walls are not offered to the circle fit.

The search runs on a subset of about 200 m. The bounding box is `data.bbox` in `configs/default.yml`. `python main.py --choose-subset` writes `figures/02b_tile_locator.png` and prints candidate windows.

## Install

Verified on macOS arm64 with Python 3.15 (Python 3.11 or 3.12 also matches the package list).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
python scripts/synthetic_check.py
python main.py --config configs/default.yml
python scripts/run_experiments.py
python scripts/make_figures.py
python scripts/export_for_cloudcompare.py
```

`main.py` runs the whole pipeline and writes:

- `results/trees_10.csv` — the ten report trees
- `results/trees_all.csv` — every accepted trunk
- `results/experiments_summary.csv` — after the experiment script
- `results/results_summary.md` — the numbers used in the report
- `figures/*.png`
- `results/trunks_for_cloudcompare.las` — trunk points with a `trunk_id` field

In CloudCompare, open the LAS file and colour by `trunk_id`. The CSV next to it can be opened by skipping no header and setting every column except x, y, z as a scalar field.

## Parameters

`configs/default.yml` is the configuration the pipeline runs. `scripts/run_experiments.py` writes one YAML file per run under `configs/experiments/`.

| Step | What is varied | Role |
| --- | --- | --- |
| Slicing | `h_min`, `h_max`, `delta_h` | Cross-sections below the crowns |
| DBSCAN | `eps`, `min_samples` | One cluster per stem in a slice |
| RANSAC | `max_iter`, `threshold_dis`, `seed`, `score` | Circle centre and radius |
| Filter | radius, inliers, inlier ratio, RMS, angular coverage, centre offset | Reject fences, walls and poor fits |
| Merge | `eps` on circle centres, `min_slices` | One id per trunk |
| Box | `margin_xy`, `z_mode` | Extract points from the original tree cloud |

RANSAC draws three points, solves the circle, and counts inliers as points with `|distance − r| ≤ threshold_dis`. The seed is fixed. Almost collinear samples are discarded. The primary score is the inlier count, with mean residual as a tie-break. A Kåsa least-squares fit then refines the inliers. The iteration count implied by an inlier ratio `w` is `N = log(1 − p) / log(1 − w³)` with `p = 0.99`.

A circle is a plausible trunk when the radius is between 0.05 m and 1.0 m, enough inliers lie on the circle, the residual is small, the inliers cover several directions around the centre, and the centre is close to the points. Circles are then linked across slices. Diameter is twice the median radius. The bounding-box height is the vertical span of that trunk's own slices (`z_mode: per_trunk`).

The quality score used to pick the ten trees is

`0.25·inlier ratio + 0.18·angular coverage + 0.12·RMS score + 0.15·slice count + 0.10·centre stability + 0.12·radius stability + 0.08·crown bonus`.

The ten trees are a high-score subset that is also spread across the area. Plausibility rule for the ten report trees; detection itself is unchanged. On top of that ranking, a trunk is reported only when its median diameter is at most 1.0 m and its angular coverage is at least 0.6. If fewer than ten trunks pass, the run reports that count and does not relax the rule.

Experiments, all on the same subset:

- E1 slice thickness 0.3, 0.5, 1.0 m
- E2 RANSAC threshold 0.05, 0.10, 0.20 m
- E3 RANSAC iterations 50, 200, 1000
- E4 DBSCAN eps 0.15, 0.30, 0.50 m
- E5 legacy course-code behaviour against this pipeline

Legacy mode slices raw z, keeps the lower slices only, requires the original point counts (200 / 500 / 50), scores by mean residual, and gives every trunk the same z range. It is there so the effect of those choices can be shown. It is not the method used for the ten trees.

## Outputs

`results/`, `figures/` and `configs/experiments/` are produced by the commands above. They are git-ignored. A fresh clone contains the program and this documentation; run `main.py` and `scripts/run_experiments.py` to recreate the tables and figures.

## Credits

Based on the example code by Gefei Kong in the TBA4256 course repository [3D-digital-modeling-NTNU](https://github.com/Alessiacosmos/3D-digital-modeling-NTNU) (`02-tree_trunk_det/`, MIT licence, copyright 2021–2024 Gefei Kong and Hongchao Fan). The pipeline was rewritten rather than copied.

Changes relative to that example:

- Pandas `DataFrame.append` and the `value_counts` column name are not used, so the code runs on current pandas.
- Slice limits and column names are parameters, not hard-coded positions.
- Height is measured above a DTM instead of as absolute z. The hard-coded filters `z < 330` and `y > -200` are not used.
- LAS/LAZ is read with laspy. open3d and pyntcloud are not required.
- Point-count thresholds are parameters, because the original values were set for dense terrestrial scans.
- Trunk points are extracted from the tree cloud, and each trunk keeps its own vertical range.
- RANSAC is seeded, rejects collinear samples, reports the inlier ratio and RMS, and can refine the circle by least squares.
- Circle quality adds angular coverage, centre offset, cross-slice consistency and a crown check.
- Parameter experiments and the report figures are produced by the scripts above.

## Licence

MIT. See [LICENSE](LICENSE). The original copyright line is unchanged.
