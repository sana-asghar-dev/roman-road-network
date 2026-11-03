"""
app/services/data_loader.py
============================
Centralized data loading service for the Flask dashboard.

Reads pre-computed pipeline outputs (CSV, GeoJSON) from
data/processed/ and data/exports/ once at application startup
and caches them in memory for the duration of the server process.

The web layer NEVER re-runs the analysis pipeline — it only reads
the outputs produced by scripts/run_pipeline.py.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


class DataLoader:
    """Singleton-style data cache for the Flask application."""

    _data: dict[str, Any] = {}
    _initialized: bool = False

    @classmethod
    def init_app(cls, app) -> None:
        """Load all pipeline outputs into memory at app startup."""
        processed_dir: Path = app.config.get("PROCESSED_DIR")
        exports_dir: Path = app.config.get("EXPORTS_DIR")
        if not processed_dir or not exports_dir:
            logger.error("PROCESSED_DIR or EXPORTS_DIR not set in Flask config.")
            return
        cls._load_all(processed_dir, exports_dir)
        cls._initialized = True
        logger.info("DataLoader initialized: %d datasets loaded.", len(cls._data))

    @classmethod
    def _load_all(cls, processed_dir: Path, exports_dir: Path) -> None:
        cls._data["cities"] = cls._load_csv(processed_dir / "clustered_cities.csv")
        if cls._data["cities"] is None:
            cls._data["cities"] = cls._load_csv(processed_dir / "centrality_results.csv")
        cls._data["top10"] = cls._load_csv(exports_dir / "top10_cities.csv")
        cls._data["cluster_profiles"] = cls._load_csv(exports_dir / "cluster_profiles.csv")
        cls._data["kmeans_eval"] = cls._load_csv(exports_dir / "kmeans_evaluation.csv")
        cls._data["graph_diagnostics"] = cls._load_csv(exports_dir / "graph_diagnostics.csv")
        cls._data["cities_geojson"] = cls._load_json(exports_dir / "clustered_cities.geojson")
        cls._data["folium_html_path"] = exports_dir / "roman_roads_interactive.html"
        cls._data["static_map_path"] = exports_dir / "roman_roads_map.png"
        cls._data["top10_md"] = cls._load_text(exports_dir / "top10_cities.md")
        for key, val in cls._data.items():
            if val is None:
                logger.warning("DataLoader: '%s' not loaded (pipeline output missing).", key)
            elif isinstance(val, Path):
                logger.info("DataLoader: '%s' → %s (%s).", key, val.name,
                            "found" if val.exists() else "MISSING")
            else:
                logger.info("DataLoader: '%s' loaded.", key)

    @classmethod
    def _load_csv(cls, path: Path):
        if not path.exists():
            return None
        try:
            import pandas as pd
            df = pd.read_csv(path)
            return df.to_dict(orient="records")
        except ImportError:
            # Fallback to stdlib csv module if pandas is not installed
            import csv
            try:
                with open(path, mode="r", encoding="utf-8") as f:
                    reader = csv.DictReader(f)
                    records = []
                    for row in reader:
                        converted = {}
                        for k, v in row.items():
                            if v is None or v == "":
                                converted[k] = None
                            else:
                                try:
                                    if "." in v or "e" in v.lower():
                                        converted[k] = float(v)
                                    else:
                                        converted[k] = int(v)
                                except ValueError:
                                    converted[k] = v
                        records.append(converted)
                    return records
            except Exception as e:
                logger.warning("Could not load CSV %s via stdlib csv: %s", path, e)
                return None
        except Exception as e:
            logger.warning("Could not load CSV %s: %s", path, e)
            return None

    @classmethod
    def _load_json(cls, path: Path):
        try:
            if not path.exists():
                return None
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.warning("Could not load JSON %s: %s", path, e)
            return None

    @classmethod
    def _load_text(cls, path: Path):
        try:
            if not path.exists():
                return None
            return path.read_text(encoding="utf-8")
        except Exception as e:
            logger.warning("Could not load text %s: %s", path, e)
            return None

    @classmethod
    def get(cls, key: str, default=None):
        return cls._data.get(key, default)

    @classmethod
    def cities(cls):
        return cls._data.get("cities")

    @classmethod
    def top10(cls):
        return cls._data.get("top10")

    @classmethod
    def cluster_profiles(cls):
        return cls._data.get("cluster_profiles")

    @classmethod
    def kmeans_eval(cls):
        return cls._data.get("kmeans_eval")

    @classmethod
    def graph_diagnostics(cls):
        data = cls._data.get("graph_diagnostics")
        if data and isinstance(data, list):
            return data[0]
        return None

    @classmethod
    def cities_geojson(cls):
        return cls._data.get("cities_geojson")

    @classmethod
    def folium_html_path(cls):
        return cls._data.get("folium_html_path")

    @classmethod
    def is_ready(cls) -> bool:
        return cls._data.get("cities") is not None

    @classmethod
    def summary_stats(cls) -> dict:
        cities = cls.cities() or []
        n_cities = len(cities)
        total_degree = sum(c.get("degree", 0) for c in cities)
        n_road_links = total_degree // 2
        cluster_counts: dict = {}
        for c in cities:
            label = c.get("cluster_label", "unknown")
            cluster_counts[label] = cluster_counts.get(label, 0) + 1
        diag = cls.graph_diagnostics() or {}
        return {
            "n_cities": n_cities,
            "n_road_links": n_road_links,
            "n_clusters": 3,
            "cluster_counts": cluster_counts,
            "density": diag.get("density", "N/A"),
            "is_connected": diag.get("is_connected", "N/A"),
            "diameter": diag.get("diameter", "N/A"),
            "avg_path_length_km": diag.get("avg_shortest_path_length_km", "N/A"),
        }
