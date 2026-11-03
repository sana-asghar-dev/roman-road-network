#!/usr/bin/env python3
"""
scripts/run_pipeline.py
=======================
Single CLI entry point for the complete Roman Road Network Analysis pipeline.

Executes all 5 stages sequentially:
  Stage 1 — Ingestion    : Load and validate Pleiades CSV + Itiner-e roads.
  Stage 2 — GIS          : Reproject, clean geometries, snap cities to roads.
  Stage 3 — Network      : Build road topology + 45-node city graph, compute centralities.
  Stage 4 — Clustering   : StandardScaler + KMeans(k=3) + silhouette evaluation.
  Stage 5 — Visualization: Static map (PNG), Folium HTML, CSV/MD exports.

Usage
-----
  python scripts/run_pipeline.py [--skip-stages STAGE,STAGE] [--log-level LEVEL]

Options
-------
  --skip-stages   Comma-separated list of stages to skip (1,2,3,4,5).
  --log-level     Logging level: DEBUG, INFO, WARNING. Default: INFO.
  --no-map        Skip static and interactive map generation (faster for testing).

All outputs written to data/processed/ and data/exports/.

Reproducibility
---------------
  random_state=42, pinned requirements.txt, all CRS in src/config.py.

References
----------
  de Soto et al. (2025) Itiner-e — https://doi.org/10.1038/s41597-025-06140-z
  Pleiades (2025) — https://pleiades.stoa.org/downloads
"""

from __future__ import annotations

import argparse
import logging
import sys
import time
from pathlib import Path

# Ensure src/ is importable from scripts/
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.config import (
    CRS_PRIMARY,
    CITY_SNAP_THRESHOLD_M,
    CITY_SNAP_WARN_M,
    ENDPOINT_SNAP_TOLERANCE_M,
    EXPORTS_DIR,
    INTERIM_DIR,
    LOG_FORMAT,
    LOG_DATE_FORMAT,
    N_CLUSTERS_PRIMARY,
    PROCESSED_DIR,
    RAW_DIR,
    RANDOM_STATE,
    STATIC_MAP_DPI,
)


def setup_logging(level: str = "INFO") -> logging.Logger:
    """Configure root logger with timestamped formatter."""
    import colorlog

    handler = colorlog.StreamHandler()
    handler.setFormatter(
        colorlog.ColoredFormatter(
            "%(log_color)s%(asctime)s | %(levelname)-8s%(reset)s | %(name)s | %(message)s",
            datefmt=LOG_DATE_FORMAT,
            log_colors={
                "DEBUG": "cyan",
                "INFO": "green",
                "WARNING": "yellow",
                "ERROR": "red",
                "CRITICAL": "bold_red",
            },
        )
    )
    root_logger = logging.getLogger()
    root_logger.handlers = []
    root_logger.addHandler(handler)
    root_logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    return logging.getLogger("pipeline")


def setup_logging_plain(level: str = "INFO") -> logging.Logger:
    """Fallback plain logging (no colorlog dependency)."""
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format=LOG_FORMAT,
        datefmt=LOG_DATE_FORMAT,
    )
    return logging.getLogger("pipeline")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Roman Road Network Analysis — Full Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--skip-stages",
        default="",
        help="Comma-separated stage numbers to skip (e.g., '1,2')",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging verbosity (default: INFO)",
    )
    parser.add_argument(
        "--no-map",
        action="store_true",
        help="Skip map generation (faster for pipeline testing)",
    )
    return parser.parse_args()


# ---------------------------------------------------------------------------
# Stage runners
# ---------------------------------------------------------------------------


def stage1_ingestion(log: logging.Logger) -> tuple:
    """Stage 1: Load and validate Pleiades CSV and Itiner-e roads."""
    from src.ingestion import (
        filter_itinere_to_italy,
        filter_pleiades_to_italy,
        inspect_itinere_schema,
        load_itinere_roads,
        load_pleiades_csv,
    )
    from src.cities_catalog import get_cities_dataframe

    log.info("━━━ Stage 1: Data Ingestion ━━━")
    t0 = time.perf_counter()

    # Cities catalog
    catalog_df = get_cities_dataframe()
    log.info("City catalog: %d cities loaded from cities_catalog.py.", len(catalog_df))

    # Pleiades
    pleiades_raw = load_pleiades_csv(RAW_DIR)
    pleiades_italy = filter_pleiades_to_italy(pleiades_raw)

    # Itiner-e
    itinere_raw = load_itinere_roads(RAW_DIR)
    inspect_itinere_schema(itinere_raw)
    itinere_italy = filter_itinere_to_italy(itinere_raw)

    log.info("Stage 1 complete in %.1fs.", time.perf_counter() - t0)
    return catalog_df, pleiades_italy, itinere_italy


def stage2_gis(catalog_df, itinere_italy, log: logging.Logger) -> tuple:
    """Stage 2: Reproject, clean, compute lengths, snap cities to roads."""
    from src.gis_processing import (
        cities_to_geodataframe,
        clean_road_geometries,
        compute_segment_lengths,
        export_snapping_report,
        reproject_to_metric,
        save_interim_gdf,
        snap_cities_to_roads,
    )

    log.info("━━━ Stage 2: GIS Processing ━━━")
    t0 = time.perf_counter()

    # Cities → GeoDataFrame → metric CRS
    cities_wgs = cities_to_geodataframe(catalog_df)
    cities_metric = reproject_to_metric(cities_wgs, CRS_PRIMARY)

    # Roads: reproject → clean → lengths
    roads_metric = reproject_to_metric(itinere_italy, CRS_PRIMARY)
    roads_clean = clean_road_geometries(roads_metric)
    roads_with_lengths = compute_segment_lengths(roads_clean)

    # Save interim road file
    roads_interim_path = INTERIM_DIR / "roads_italy_metric.gpkg"
    save_interim_gdf(roads_with_lengths, roads_interim_path)

    # Snap cities to road network
    snapped_cities = snap_cities_to_roads(
        cities_metric,
        roads_with_lengths,
        snap_threshold_m=CITY_SNAP_THRESHOLD_M,
        warn_threshold_m=CITY_SNAP_WARN_M,
    )

    # Export snapping report
    export_snapping_report(snapped_cities, INTERIM_DIR / "snapping_report.csv")

    log.info("Stage 2 complete in %.1fs.", time.perf_counter() - t0)
    return snapped_cities, roads_with_lengths


def stage3_network(snapped_cities, roads_metric, log: logging.Logger) -> tuple:
    """Stage 3: Build road topology + city-to-city graph, compute centralities."""
    from src.network_analysis import (
        build_city_graph,
        build_road_topology_graph,
        compute_centralities,
        compute_graph_diagnostics,
        export_graph_to_csv,
    )

    log.info("━━━ Stage 3: Network Analysis ━━━")
    t0 = time.perf_counter()

    # Stage A: Road topology graph
    G_road = build_road_topology_graph(roads_metric)

    # Stage B: City-to-city graph
    G_cities, city_node_map = build_city_graph(G_road, snapped_cities)

    # Graph diagnostics
    diagnostics = compute_graph_diagnostics(G_cities)

    # Centrality measures
    centrality_df = compute_centralities(G_cities)

    # Export
    export_graph_to_csv(centrality_df, diagnostics, PROCESSED_DIR)

    log.info("Stage 3 complete in %.1fs.", time.perf_counter() - t0)
    return G_cities, centrality_df, diagnostics


def stage4_clustering(centrality_df, log: logging.Logger) -> dict:
    """Stage 4: StandardScaler + KMeans(k=3) + evaluation."""
    from src.clustering import export_clustering_results, run_clustering_pipeline

    log.info("━━━ Stage 4: K-Means Clustering ━━━")
    t0 = time.perf_counter()

    results = run_clustering_pipeline(
        centrality_df,
        n_clusters=N_CLUSTERS_PRIMARY,
        random_state=RANDOM_STATE,
    )

    log.info(
        "KMeans(k=3): silhouette=%.4f, inertia=%.4f",
        results.get("silhouette_score") or -1,
        results.get("inertia") or -1,
    )

    export_clustering_results(results, EXPORTS_DIR, PROCESSED_DIR)

    log.info("Stage 4 complete in %.1fs.", time.perf_counter() - t0)
    return results


def stage5_visualization(clustering_results, roads_metric, no_map: bool, log: logging.Logger) -> None:
    """Stage 5: Generate static map, Folium interactive map, charts."""
    from src.visualization import create_centrality_chart, create_folium_map, create_static_map

    log.info("━━━ Stage 5: Visualization & Export ━━━")
    t0 = time.perf_counter()

    clustered_df = clustering_results["clustered_df"]

    # Reproject roads back to WGS84 for mapping
    roads_wgs = None
    if roads_metric is not None:
        try:
            roads_wgs = roads_metric.to_crs("EPSG:4326")
        except Exception as e:
            log.warning("Could not reproject roads to WGS84 for map: %s", e)

    if not no_map:
        # Static publication map
        static_map_path = EXPORTS_DIR / "roman_roads_map.png"
        create_static_map(clustered_df, roads_wgs, static_map_path, dpi=STATIC_MAP_DPI)

        # Interactive Folium map
        folium_path = EXPORTS_DIR / "roman_roads_interactive.html"
        create_folium_map(clustered_df, roads_wgs, folium_path)

        # Centrality bar chart
        chart_path = EXPORTS_DIR / "centrality_chart.png"
        create_centrality_chart(clustered_df, chart_path)
    else:
        log.info("Map generation skipped (--no-map).")

    log.info("Stage 5 complete in %.1fs.", time.perf_counter() - t0)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> int:
    args = parse_args()
    skip = {int(s.strip()) for s in args.skip_stages.split(",") if s.strip()}

    # Setup logging
    try:
        log = setup_logging(args.log_level)
    except ImportError:
        log = setup_logging_plain(args.log_level)

    log.info("=" * 60)
    log.info("Roman Road Network Analysis Pipeline")
    log.info("DH Lab Seminar · Autumn 2026")
    log.info("=" * 60)
    log.info("CRS: %s | random_state=%d | n_clusters=%d", CRS_PRIMARY, RANDOM_STATE, N_CLUSTERS_PRIMARY)
    log.info("Raw data dir: %s", RAW_DIR)
    log.info("Exports dir: %s", EXPORTS_DIR)
    if skip:
        log.info("Skipping stages: %s", skip)

    t_total = time.perf_counter()

    try:
        catalog_df = pleiades_italy = itinere_italy = None
        snapped_cities = roads_metric = None
        centrality_df = clustering_results = None

        # Stage 1
        if 1 not in skip:
            catalog_df, pleiades_italy, itinere_italy = stage1_ingestion(log)
        else:
            log.info("Stage 1 SKIPPED.")

        # Stage 2
        if 2 not in skip and catalog_df is not None and itinere_italy is not None:
            snapped_cities, roads_metric = stage2_gis(catalog_df, itinere_italy, log)
        else:
            log.info("Stage 2 SKIPPED.")

        # Stage 3
        if 3 not in skip and snapped_cities is not None and roads_metric is not None:
            G_cities, centrality_df, diagnostics = stage3_network(snapped_cities, roads_metric, log)
        else:
            log.info("Stage 3 SKIPPED.")

        # Stage 4
        if 4 not in skip and centrality_df is not None:
            clustering_results = stage4_clustering(centrality_df, log)
        else:
            log.info("Stage 4 SKIPPED.")

        # Stage 5
        if 5 not in skip:
            df_for_viz = (
                clustering_results["clustered_df"] if clustering_results
                else centrality_df
            )
            if df_for_viz is not None:
                stage5_visualization(
                    clustering_results or {"clustered_df": df_for_viz},
                    roads_metric,
                    no_map=args.no_map,
                    log=log,
                )
            else:
                log.warning("Stage 5 skipped: no data to visualize.")
        else:
            log.info("Stage 5 SKIPPED.")

    except FileNotFoundError as e:
        log.error("Missing data file: %s", e)
        log.error("Download the required datasets and place them in data/raw/. See docs/DATA_SOURCES.md.")
        return 1
    except Exception as e:
        log.exception("Pipeline failed: %s", e)
        return 1

    elapsed = time.perf_counter() - t_total
    log.info("=" * 60)
    log.info("Pipeline complete in %.1fs.", elapsed)
    log.info("Outputs in: %s", EXPORTS_DIR)
    log.info("=" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(main())

