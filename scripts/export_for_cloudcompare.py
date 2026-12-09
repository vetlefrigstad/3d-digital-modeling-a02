"""Write extracted trunk points as LAS (and CSV) with a trunk_id field.

Open the LAS or CSV in CloudCompare. For the CSV, mark every column except
x, y and z as a scalar field and colour by trunk_id.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from main import export_trunk_las  # noqa: E402


def main() -> None:
    import pandas as pd

    from trunkdet.config import load_config
    from trunkdet.paths import resolve

    cfg = load_config(ROOT / "configs" / "default.yml")
    csv_path = resolve(cfg["output"]["results_dir"]) / "trunk_points.csv"
    if not csv_path.is_file():
        raise SystemExit(f"Missing {csv_path}. Run main.py first.")
    points = pd.read_csv(csv_path)
    export_trunk_las(resolve(cfg["output"]["trunk_las"]), points)


if __name__ == "__main__":
    main()
