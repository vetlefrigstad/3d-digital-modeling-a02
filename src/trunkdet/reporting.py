"""Plain-text results the report can quote."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from trunkdet.io import class_values


TREE_MD_COLUMNS = [
    ("tree_id", "ID"),
    ("centre_e", "E (m)"),
    ("centre_n", "N (m)"),
    ("diameter_m", "D (m)"),
    ("diameter_min_m", "D min"),
    ("diameter_max_m", "D max"),
    ("n_slices", "Snitt"),
    ("bbox_height_m", "Bokshøyde (m)"),
    ("z_min", "z min"),
    ("z_max", "z max"),
    ("h_min", "h min"),
    ("h_max", "h max"),
    ("inlier_ratio", "Inlier"),
    ("rms", "RMS (m)"),
    ("angular_coverage", "Vinkel"),
    ("quality_score", "Score"),
    ("plausible", "Plausible"),
    ("n_points", "Punkter"),
]


def _md_table(frame: pd.DataFrame, columns) -> str:
    if frame is None or frame.empty:
        return "_Ingen rader._\n"
    headers = [label for _, label in columns]
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for _, row in frame.iterrows():
        cells = []
        for key, _label in columns:
            value = row[key]
            if isinstance(value, (bool, np.bool_)):
                cells.append("true" if bool(value) else "false")
            elif isinstance(value, (float, np.floating)):
                cells.append("–" if not np.isfinite(value) else f"{float(value):.3f}")
            else:
                cells.append(str(int(value) if isinstance(value, (int, np.integer)) else value))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def _fmt(value, digits=3) -> str:
    if value is None or (isinstance(value, float) and not np.isfinite(value)):
        return "–"
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def write_results_summary(path, cfg: dict, info: dict, meta: dict, trunks: pd.DataFrame, experiments: pd.DataFrame | None, notes: str) -> None:
    box = cfg["data"]["bbox"]
    classes = ", ".join(str(code) for code in class_values(cfg["data"]["tree_value"]))
    selected = trunks[trunks["selected"]] if trunks is not None and len(trunks) and "selected" in trunks.columns else trunks
    exp_text = ""
    if experiments is not None and len(experiments):
        exp_text = _md_table(
            experiments,
            [
                ("experiment", "Forsøk"),
                ("parameter", "Parameter"),
                ("parameter_value", "Verdi"),
                ("n_trunks", "Stammer"),
                ("n_pass", "Godkjent"),
                ("median_diameter_m", "Median D (m)"),
                ("mean_inlier_ratio", "Inlier"),
                ("runtime_s", "Tid (s)"),
            ],
        )
    else:
        exp_text = "_Eksperimenttabellen skrives av scripts/run_experiments.py._\n"

    text = f"""# Resultater for TBA4256 oppgave 2

Dette dokumentet samler tallene rapporten trenger. Koden og figurene ligger i det offentlige repoet.

## Data

- Flis: `32-1-510-215-63.las` fra oppgave 1 (ALS, Trondheim, UTM 32N).
- Punkter i flisen: {info.get("n_points", info.get("n_tile", "–"))}.
- Klasser fra oppgave 1, extra-bytes-feltet `class`: 1 lav vegetasjon, 2 terreng, 5 bygning, 8 tre.
- Inngang til stammefunnet: `class` i {{{classes}}}. Terreng til DTM: `class == 2`. Klasse 1 er vegetasjon 0–2 m over bakken (ASPRS 3 i originalen). `h_min` = {cfg["slicing"]["h_min"]} m holder plenen ute.
- Bygninger er allerede skilt ut, så vegger gir ikke sirkler.
- Utsnitt (E min, E max, N min, N max): {box.get("xmin")}, {box.get("xmax")}, {box.get("ymin")}, {box.get("ymax")}.
- Tre-punkter i utsnittet: {info.get("n_tree_subset", "se cache")}.

Terrengfilteret er klassifiseringen fra oppgave 1. Høyde over bakken er `h = z − DTM(x, y)`, der DTM er laveste bakkepunkt i ruter på {cfg["ground"]["grid_size"]} m. Tomme ruter får høyden fra nærmeste fylte rute. Cloth Simulation Filter kjøres ikke på nytt i denne pipelinen. Parametre som kan oppgis for CSF i CloudCompare, hvis det beskrives fra oppgave 1, er scene type, cloth resolution, iterations og classification threshold.

## Hvorfor utsnittet

Utsnittet er et område på omtrent 200 m med trær langs Nidelva / parken nord for Øya, innenfor flisen som dekker E 568800–569600 og N 7033800–7034400. Hele flisen er for stor til gjentatte parameterforsøk, og ALS treffer mest i kronene. Nedre snitt brukes nettopp fordi stammen der er mindre skjult.

## Endelige parametre

Modus: `{cfg["mode"]}`.

| Parameter | Verdi | Begrunnelse |
| --- | --- | --- |
| Høydeintervall | {cfg["slicing"]["h_min"]}–{cfg["slicing"]["h_max"]} m | Under krona, over den laveste vegetasjonen og biler. |
| Snittykkelse delta_h | {cfg["slicing"]["delta_h"]} m | E1, minst 3 snitt: 0,3 m ga 21 stammer og median 0,82 m. 0,5 m ga 8 og median 1,28 m. 1,0 m ga 2 og median 1,13 m. Ingen lå i 0,15–0,80 m, så 0,3 m ble beholdt. |
| DBSCAN eps / min_samples | {cfg["dbscan_slice"]["eps"]} m / {cfg["dbscan_slice"]["min_samples"]} | E4: 0,15 m ga 0 stammer. 0,30 m ga 10 stammer og median 0,66 m. 0,50 m ga median 1,12 m. |
| Min. punkter i klynge | {cfg["dbscan_slice"]["min_cluster_points"]} | Originalen krevde 200, som er tilpasset tett TLS. |
| RANSAC iterasjoner | {cfg["ransac"]["max_iter"]} | E3: 50 og 200 ga begge 10 stammer. 50 ligger nærmere diameter 0,35 m (0,66 mot 0,73). 1000 ga 9 stammer. |
| RANSAC terskel | {cfg["ransac"]["threshold_dis"]} m | E2: 0,05 m ga 6 stammer, 0,10 m ga 9 med median 0,61 m. 0,20 m ga 21, men median 0,82 m. |
| RANSAC-score | {cfg["ransac"]["score"]} | Antall inliers, med gjennomsnittlig residual som tie-break. Frø = {cfg["ransac"]["seed"]}. |
| Radius | {cfg["filter"]["r_min"]}–{cfg["filter"]["r_max"]} m | Stammediameter 0.1–2.0 m. Originalen brukte r < 2 m. |
| Inliers / andel / RMS / vinkel | {cfg["filter"]["min_inliers"]} / {cfg["filter"]["min_inlier_ratio"]} / {cfg["filter"]["max_rms"]} m / {cfg["filter"]["min_angular_coverage"]} | Et godt sirkelsnitt skal ha nok punkter, lav feil og dekke flere retninger rundt senteret. |
| Senterforskyvning | {cfg["filter"]["max_centre_offset_m"]} m | Forkaster sirkler der senteret ligger langt fra punktene, typisk gjerder og vegger. |
| Sammenslåing | eps {cfg["merge"]["eps"]} m, min {cfg["merge"]["min_samples"]}, minst {cfg["merge"]["min_slices"]} snitt | Samme stamme i flere høyder. |
| Boks | margin {cfg["bbox"]["margin_xy"]} m, z-modus `{cfg["bbox"]["z_mode"]}` | Hver stamme får sitt eget høydeintervall. Punktene hentes fra treskyen, ikke fra RANSAC-inliers. |

Kvalitetsscore, 0–1: 0.25 inlier-andel + 0.18 vinkeldekning + 0.12 RMS-score + 0.15 antall snitt (mettet ved 4) + 0.10 stabilt senter + 0.12 stabil radius + 0.08 kronebonus (tre-punkter med h > {cfg["crown"]["h_min"]} m innen {cfg["crown"]["radius_m"]} m). De ti trærne er de med høyest score som samtidig ligger spredt i planet (startavstand {cfg["selection"]["min_separation_m"]} m, redusert hvis det ikke finnes ti så langt fra hverandre).

`plausible` er et flagg, ikke et utvalg. Det er true når median diameter er ≤ {cfg["selection"]["max_diameter_m"]} m og vinkeldekning er ≥ {cfg["selection"]["min_angular_coverage"]}. Alle stammer med minst {cfg["merge"]["min_slices"]} snitt rapporteres, rangert etter score. Deteksjonen er uendret.

Observert median inlier-andel: {_fmt(meta.get("median_inlier_ratio"))}. Teoretisk iterasjonstall N: {_fmt(meta.get("theoretical_iterations"), 0)}. Kjøretid for dette kjøret: {_fmt(meta.get("runtime_s"), 1)} s.

## Ti trær

{_md_table(selected, TREE_MD_COLUMNS)}

Diameter er 2 ganger median radius over snittene. Min og max er 2 ganger minste og største godkjente radius. Bokshøyde er z_max − z_min for boksen. h er høyde over bakken.

## Alle godkjente stammer

Antall: {0 if trunks is None else len(trunks)}. Median diameter: {_fmt(meta.get("median_diameter_m"))} m. Gjennomsnittlig inlier-andel blant godkjente sirkler: {_fmt(meta.get("mean_inlier_ratio"))}.

## Eksperimenter

{exp_text}

{notes}

## Kjente feil

ALS treffer sjelden selve stammen, så noen ekte trær mangler punkter under 4 m og blir ikke funnet. Lyktestolper og tynne stolper kan fortsatt ligne en liten sirkel. Gjerder gir en bue eller en linje; vinkeldekning og senterforskyvning skal fjerne de fleste. Tette kroner kan gi en klynge som ikke er en stamme. Boksen dekker det høydeintervallet der sirkler ble funnet, ikke hele trehøyden.

## Repo

https://github.com/vetlefrigstad/3d-digital-modeling-a02
"""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
