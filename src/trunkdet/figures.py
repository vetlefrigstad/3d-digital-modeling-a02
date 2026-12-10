"""Report figures. All files are PNG at 150 dpi or more."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyBboxPatch, Rectangle

plt.rcParams.update(
    {
        "axes.labelsize": 11,
        "axes.titlesize": 12,
        "font.size": 10,
        "figure.dpi": 120,
        "savefig.dpi": 150,
        "axes.grid": False,
    }
)


def _style_map(ax) -> None:
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("Easting (m)")
    ax.set_ylabel("Northing (m)")
    ax.tick_params(axis="x", labelrotation=25)
    ax.xaxis.set_major_locator(plt.MaxNLocator(4))


def _draw_circles(ax, circles: pd.DataFrame, colour="#111111", linewidth=1.2) -> None:
    if circles is None or circles.empty:
        return
    shown = circles[circles["kept"]] if "kept" in circles.columns else circles
    for _, row in shown.iterrows():
        ax.add_patch(
            plt.Circle((row["c_x"], row["c_y"]), row["r"], fill=False, ec=colour, lw=linewidth)
        )


def _densest_window(circles: pd.DataFrame, radius: float):
    if circles is None or circles.empty:
        return None
    shown = circles[circles["kept"]] if "kept" in circles.columns else circles
    if shown.empty:
        return None
    xy = shown[["c_x", "c_y"]].to_numpy(dtype=float)
    counts = np.array([np.sum(np.hypot(xy[:, 0] - x, xy[:, 1] - y) <= radius) for x, y in xy])
    x, y = xy[int(np.argmax(counts))]
    return float(x), float(y), float(radius)


def _save(fig, path: Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def plot_flowchart(path: Path) -> None:
    steps = [
        "Tree points and ground points",
        "Height above ground from a DTM",
        "Horizontal slices",
        "DBSCAN in each slice (x, y)",
        "RANSAC circle fit",
        "Quality filter",
        "DBSCAN on circle centres",
        "Bounding box per trunk",
        "Extract points from the tree cloud",
    ]
    fig, ax = plt.subplots(figsize=(7.2, 10))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, len(steps) + 0.4)
    ax.axis("off")
    ax.set_title("Trunk detection pipeline")
    for i, text in enumerate(steps):
        y = len(steps) - i - 0.2
        ax.add_patch(
            FancyBboxPatch(
                (1.5, y - 0.32),
                7.0,
                0.64,
                boxstyle="round,pad=0.04,rounding_size=0.08",
                facecolor="#e7f0fa",
                edgecolor="#1f4e79",
                linewidth=1.2,
            )
        )
        ax.text(5.0, y, text, ha="center", va="center")
        if i < len(steps) - 1:
            ax.annotate(
                "",
                xy=(5.0, y - 1.0 + 0.32),
                xytext=(5.0, y - 0.32),
                arrowprops={"arrowstyle": "->", "color": "#1f4e79", "lw": 1.2},
            )
    _save(fig, path)


def plot_input_subset(cloud, cfg, path: Path) -> None:
    rng = np.random.default_rng(0)
    n = cloud.x.size
    take = np.arange(n) if n <= 60000 else rng.choice(n, size=60000, replace=False)
    h_min = float(cfg["slicing"]["h_min"])
    h_max = float(cfg["slicing"]["h_max"])
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.2), constrained_layout=True)
    panels = (
        (axes[0], take, "Tree points coloured by height above ground"),
        (
            axes[1],
            take[(cloud.h[take] >= h_min) & (cloud.h[take] <= h_max)],
            f"Trunk band, {h_min:.1f}–{h_max:.1f} m above ground",
        ),
    )
    for ax, idx, title in panels:
        if len(idx) == 0:
            ax.set_title(title + " (no points)")
            ax.set_xlabel("Easting (m)")
            ax.set_ylabel("Northing (m)")
            continue
        sc = ax.scatter(
            cloud.x[idx],
            cloud.y[idx],
            c=cloud.h[idx],
            s=1,
            cmap="viridis",
            linewidths=0,
        )
        fig.colorbar(sc, ax=ax, label="Height above ground (m)", fraction=0.046, pad=0.04)
        ax.set_title(title)
        _style_map(ax)
    _save(fig, path)


def plot_tile_locator(x, y, h, ranked, path: Path) -> None:
    rng = np.random.default_rng(1)
    n = len(x)
    take = np.arange(n) if n <= 80000 else rng.choice(n, size=80000, replace=False)
    fig, ax = plt.subplots(figsize=(7.2, 6.2))
    sc = ax.scatter(x[take], y[take], c=h[take], s=1, cmap="viridis", linewidths=0)
    fig.colorbar(sc, ax=ax, label="Height above ground (m)", fraction=0.046, pad=0.04)
    colours = ["#d62728", "#ff7f0e", "#1f77b4", "#2ca02c", "#9467bd"]
    for rank, window in enumerate(ranked):
        width = window["xmax"] - window["xmin"]
        height = window["ymax"] - window["ymin"]
        ax.add_patch(
            Rectangle(
                (window["xmin"], window["ymin"]),
                width,
                height,
                fill=False,
                edgecolor=colours[rank % len(colours)],
                linewidth=1.6 if rank == 0 else 1.0,
                label=f"Candidate {rank + 1}",
            )
        )
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("Easting (m)")
    ax.set_ylabel("Northing (m)")
    ax.set_title("Tile overview and candidate subsets")
    ax.legend(loc="upper right", markerscale=3, fontsize=8)
    _save(fig, path)


def plot_example_slice(example: dict, path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 5.4), constrained_layout=True)
    if example is None:
        axes[0].set_title("No slice to show")
        _save(fig, path)
        return
    xy = example["xy"]
    labels = example["labels"]
    circles = example.get("circles")
    cmap = plt.colormaps["tab20"]
    for ax, title, window in (
        (axes[0], "Whole slice", None),
        (axes[1], "Zoom where circles are densest", _densest_window(circles, 12.0)),
    ):
        view = np.ones(len(xy), dtype=bool)
        if window is not None:
            cx, cy, radius = window
            view = np.hypot(xy[:, 0] - cx, xy[:, 1] - cy) <= radius
        shown = xy[view]
        shown_labels = labels[view]
        noise = shown_labels < 0
        ax.scatter(shown[noise, 0], shown[noise, 1], s=6, c="#c8c8c8", linewidths=0, label="Noise")
        cluster_ids = [int(v) for v in sorted(set(shown_labels.tolist())) if v >= 0]
        for i, lab in enumerate(cluster_ids):
            mask = shown_labels == lab
            ax.scatter(
                shown[mask, 0],
                shown[mask, 1],
                s=10,
                color=cmap(i % 20),
                linewidths=0,
            )
        _draw_circles(ax, circles, linewidth=1.3)
        if window is not None:
            ax.set_xlim(window[0] - window[2], window[0] + window[2])
            ax.set_ylim(window[1] - window[2], window[1] + window[2])
        _style_map(ax)
        ax.set_title(
            f"Slice {example['slice_id']} ({example['s_low']:.2f}–{example['s_high']:.2f} m)\n{title}"
        )
    _save(fig, path)


def plot_trunks_top(cloud, trunks: pd.DataFrame, path: Path) -> None:
    rng = np.random.default_rng(2)
    n = cloud.x.size
    take = np.arange(n) if n <= 50000 else rng.choice(n, size=50000, replace=False)
    fig, axes = plt.subplots(1, 2, figsize=(11.4, 5.6), constrained_layout=True)
    axes[0].scatter(cloud.x[take], cloud.y[take], s=1, c="#d0d0d0", linewidths=0)
    if trunks is not None and len(trunks):
        selected = trunks["selected"].astype(bool)
        axes[0].scatter(
            trunks.loc[~selected, "centre_e"],
            trunks.loc[~selected, "centre_n"],
            s=28,
            c="#1f77b4",
            zorder=3,
            label="Detected",
        )
        axes[0].scatter(
            trunks.loc[selected, "centre_e"],
            trunks.loc[selected, "centre_n"],
            s=36,
            c="#d62728",
            zorder=4,
            label="Selected",
        )
        for _, row in trunks.iterrows():
            axes[0].annotate(
                str(int(row["tree_id"])),
                (row["centre_e"], row["centre_n"]),
                textcoords="offset points",
                xytext=(4, 4),
                fontsize=7,
                color="#d62728" if bool(row["selected"]) else "#1f4e79",
            )
    _style_map(axes[0])
    axes[0].set_title("All detected trunks")
    axes[0].legend(loc="best", markerscale=1.2, fontsize=8)

    window = None
    if trunks is not None and len(trunks):
        pool = trunks[trunks["selected"].astype(bool)]
        if pool.empty:
            pool = trunks
        centres = trunks[["centre_e", "centre_n"]].to_numpy(dtype=float)
        best_count = -1
        anchor = (float(pool["centre_e"].iloc[0]), float(pool["centre_n"].iloc[0]))
        for east, north in pool[["centre_e", "centre_n"]].to_numpy(dtype=float):
            count = int(np.sum(np.hypot(centres[:, 0] - east, centres[:, 1] - north) <= 18.0))
            if count > best_count:
                best_count = count
                anchor = (float(east), float(north))
        window = (anchor[0], anchor[1], 18.0)
    ax = axes[1]
    if window is None:
        ax.set_title("No trunks")
    else:
        cx, cy, radius = window
        near = np.hypot(cloud.x - cx, cloud.y - cy) <= radius
        ax.scatter(cloud.x[near], cloud.y[near], s=4, c="#bdbdbd", linewidths=0)
        if trunks is not None:
            inside = (
                (trunks["centre_e"] >= cx - radius)
                & (trunks["centre_e"] <= cx + radius)
                & (trunks["centre_n"] >= cy - radius)
                & (trunks["centre_n"] <= cy + radius)
            )
            for _, row in trunks[inside].iterrows():
                colour = "#d62728" if bool(row["selected"]) else "#1f77b4"
                ax.add_patch(
                    plt.Circle(
                        (row["centre_e"], row["centre_n"]),
                        row["diameter_m"] / 2.0,
                        fill=False,
                        ec=colour,
                        lw=1.3,
                    )
                )
                ax.text(
                    row["centre_e"],
                    row["centre_n"],
                    str(int(row["tree_id"])),
                    color=colour,
                    fontsize=8,
                    ha="center",
                    va="bottom",
                )
        ax.set_xlim(cx - radius, cx + radius)
        ax.set_ylim(cy - radius, cy + radius)
        _style_map(ax)
        ax.set_title("True-scale circles in a 36 m window")
    _save(fig, path)


def plot_trunks_side(points: pd.DataFrame, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(8.2, 4.8))
    if points is None or points.empty:
        ax.set_title("No extracted trunk points")
        ax.set_xlabel("Easting (m)")
        ax.set_ylabel("Height above ground (m)")
        _save(fig, path)
        return
    span_x = float(points.x.max() - points.x.min())
    span_y = float(points.y.max() - points.y.min())
    horizontal = points.x if span_x >= span_y else points.y
    xlabel = "Easting (m)" if span_x >= span_y else "Northing (m)"
    sc = ax.scatter(
        horizontal,
        points.h,
        c=points.trunk_id,
        s=4,
        cmap="tab20",
        linewidths=0,
    )
    fig.colorbar(sc, ax=ax, label="Trunk id", fraction=0.046, pad=0.04)
    ax.set_xlabel(xlabel)
    ax.set_ylabel("Height above ground (m)")
    ax.set_title("Side view of extracted trunk points")
    _save(fig, path)


def _local_top(ax, pts, row):
    if pts.empty:
        ax.set_title(f"ID {int(row.tree_id)} (no points)")
        return
    mid = 0.5 * (float(row.h_min) + float(row.h_max))
    band = pts[(pts.h - mid).abs() <= max(0.3, 0.5 * (row.h_max - row.h_min) / max(row.n_slices, 1))]
    show = band if len(band) >= 8 else pts
    ax.scatter(show.x - row.centre_e, show.y - row.centre_n, s=8, c="#1f4e79", linewidths=0)
    ax.add_patch(
        plt.Circle((0, 0), row.diameter_m / 2.0, fill=False, ec="#d62728", lw=1.2)
    )
    limit = max(1.2, float(row.diameter_m))
    ax.set_xlim(-limit, limit)
    ax.set_ylim(-limit, limit)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("East of centre (m)")
    ax.set_ylabel("North of centre (m)")
    ax.set_title(
        f"ID {int(row.tree_id)}  D={row.diameter_m:.2f} m  bbox h={row.bbox_height_m:.2f} m"
    )


def _local_side(ax, pts, row):
    if pts.empty:
        return
    ax.scatter(pts.x - row.centre_e, pts.h, s=8, c="#1f4e79", linewidths=0)
    half_x = max(0.5 * (row.bbox_xmax - row.bbox_xmin), row.diameter_m)
    ax.add_patch(
        Rectangle(
            (-half_x, row.h_min),
            2 * half_x,
            max(row.h_max - row.h_min, 0.05),
            fill=False,
            ec="#d62728",
            lw=1.1,
        )
    )
    ax.set_xlabel("East of centre (m)")
    ax.set_ylabel("Height above ground (m)")
    ax.set_title("Extracted points and bbox")


def plot_trees_10(trunks: pd.DataFrame, points: pd.DataFrame, directory: Path) -> None:
    directory = Path(directory)
    selected = trunks[trunks["selected"]] if len(trunks) else trunks
    if selected is None or selected.empty:
        fig, ax = plt.subplots(figsize=(6, 3))
        ax.axis("off")
        ax.set_title("No trees selected")
        _save(fig, directory / "06_trees_10.png")
        return
    selected = selected.sort_values(["quality_score", "tree_id"], ascending=[False, True])
    n = len(selected)
    fig, axes = plt.subplots(n, 2, figsize=(8.4, max(2.3 * n, 3)), constrained_layout=True)
    if n == 1:
        axes = np.array([axes])
    single_dir = directory / "trees"
    single_dir.mkdir(parents=True, exist_ok=True)
    for row_i, (_, row) in enumerate(selected.iterrows()):
        pts = points[points.trunk_id == row.tree_id] if points is not None and len(points) else points
        if pts is None:
            pts = pd.DataFrame(columns=["x", "y", "z", "h", "trunk_id"])
        _local_top(axes[row_i, 0], pts, row)
        _local_side(axes[row_i, 1], pts, row)
        fig_one, ax_one = plt.subplots(1, 2, figsize=(8.2, 3.4), constrained_layout=True)
        _local_top(ax_one[0], pts, row)
        _local_side(ax_one[1], pts, row)
        _save(fig_one, single_dir / f"tree_{int(row.tree_id):02d}.png")
    _save(fig, directory / "06_trees_10.png")


def plot_experiment(summary: pd.DataFrame, experiment: str, xlabel: str, path: Path) -> None:
    sub = summary[summary["experiment"] == experiment].copy()
    fig, ax1 = plt.subplots(figsize=(6.4, 4.2))
    if sub.empty:
        ax1.set_title(experiment)
        _save(fig, path)
        return
    numeric = pd.to_numeric(sub["parameter_value"], errors="coerce")
    if numeric.notna().all():
        x = numeric.to_numpy()
        order = np.argsort(x)
        x = x[order]
        n_pass = sub["n_pass"].to_numpy()[order]
        diam = sub["median_diameter_m"].to_numpy()[order]
        ax2 = ax1.twinx()
        ax1.plot(x, n_pass, "o-", color="#1f77b4", label="Trunks passing quality")
        ax2.plot(x, diam, "s--", color="#d62728", label="Median diameter")
        ax1.set_xlabel(xlabel)
        ax1.set_ylabel("Trunks passing quality")
        ax2.set_ylabel("Median diameter (m)")
        lines1, labels1 = ax1.get_legend_handles_labels()
        lines2, labels2 = ax2.get_legend_handles_labels()
        ax1.legend(lines1 + lines2, labels1 + labels2, loc="best", fontsize=8)
    else:
        ax1.bar(sub["parameter_value"].astype(str), sub["n_pass"], color="#1f77b4")
        ax1.set_xlabel(xlabel)
        ax1.set_ylabel("Trunks passing quality")
    ax1.set_title(experiment)
    _save(fig, path)


def write_all_figures(cloud, result: dict, cfg: dict, figures_dir) -> None:
    figures_dir = Path(figures_dir)
    figures_dir.mkdir(parents=True, exist_ok=True)
    plot_flowchart(figures_dir / "01_flowchart.png")
    plot_input_subset(cloud, cfg, figures_dir / "02_input_subset.png")
    plot_example_slice(result.get("example_slice"), figures_dir / "03_example_slice.png")
    plot_trunks_top(cloud, result["trunks"], figures_dir / "04_trunks_top.png")
    plot_trunks_side(result["points"], figures_dir / "05_trunks_side.png")
    plot_trees_10(result["trunks"], result["points"], figures_dir)
