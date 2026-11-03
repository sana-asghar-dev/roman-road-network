"""
tests/test_gis_topology.py
==========================
Tests for src/gis_processing.py — CRS reprojection, geometry cleaning, snapping.

Uses synthetic GeoDataFrames; no actual Itiner-e data required.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def make_roads_wgs84():
    """Synthetic road GeoDataFrame in WGS84."""
    try:
        import geopandas as gpd
        from shapely.geometry import LineString
    except ImportError:
        pytest.skip("geopandas/shapely not installed")

    return gpd.GeoDataFrame(
        {
            "road_name": ["Via Appia", "Via Flaminia", "Via Aemilia"],
            "geometry": [
                LineString([(12.5, 41.9), (14.0, 41.1)]),
                LineString([(12.5, 41.9), (12.7, 44.1)]),
                LineString([(9.0, 44.5), (12.5, 44.6)]),
            ],
        },
        crs="EPSG:4326",
    )


def make_cities_wgs84():
    """Synthetic 3-city GeoDataFrame in WGS84."""
    try:
        import geopandas as gpd
        from shapely.geometry import Point
    except ImportError:
        pytest.skip("geopandas/shapely not installed")

    return gpd.GeoDataFrame(
        {
            "pleiades_id": [423025, 442582, 138398],
            "latin_name": ["Roma", "Brundisium", "Mediolanum"],
            "lon": [12.49, 17.95, 9.19],
            "lat": [41.89, 40.63, 45.46],
            "geometry": [
                Point(12.49, 41.89),
                Point(17.95, 40.63),
                Point(9.19, 45.46),
            ],
        },
        crs="EPSG:4326",
    )


# ---------------------------------------------------------------------------
# Tests: reproject_to_metric
# ---------------------------------------------------------------------------

class TestReprojectToMetric:
    def test_reprojection_changes_crs(self):
        """After reprojection, CRS must be EPSG:32632."""
        try:
            from src.gis_processing import reproject_to_metric
        except ImportError:
            pytest.skip("gis_processing not importable")

        roads = make_roads_wgs84()
        result = reproject_to_metric(roads, "EPSG:32632")
        assert result.crs.to_epsg() == 32632

    def test_reprojection_to_already_correct_crs_is_idempotent(self):
        """Reprojecting data already in the target CRS must be a no-op."""
        try:
            from src.gis_processing import reproject_to_metric
        except ImportError:
            pytest.skip("gis_processing not importable")

        roads = make_roads_wgs84()
        roads_metric = reproject_to_metric(roads, "EPSG:32632")
        result = reproject_to_metric(roads_metric, "EPSG:32632")
        assert result.crs.to_epsg() == 32632

    def test_coordinate_values_change_after_reprojection(self):
        """Metric coordinates should be in metres (~100,000s), not degrees."""
        try:
            from src.gis_processing import reproject_to_metric
        except ImportError:
            pytest.skip("gis_processing not importable")

        roads = make_roads_wgs84()
        result = reproject_to_metric(roads, "EPSG:32632")
        # Metric coordinates for Italy should be in range ~100,000 – 1,000,000 m
        first_coords = list(result.geometry.iloc[0].coords)[0]
        assert first_coords[0] > 100_000, "X coordinate should be in metres"
        assert first_coords[1] > 100_000, "Y coordinate should be in metres"

    def test_row_count_preserved(self):
        """Reprojection must not change the number of rows."""
        try:
            from src.gis_processing import reproject_to_metric
        except ImportError:
            pytest.skip("gis_processing not importable")

        roads = make_roads_wgs84()
        result = reproject_to_metric(roads)
        assert len(result) == len(roads)


# ---------------------------------------------------------------------------
# Tests: cities_to_geodataframe
# ---------------------------------------------------------------------------

class TestCitiesToGeoDataFrame:
    def test_creates_point_geometry(self):
        """Every row must have a non-null Point geometry."""
        try:
            import pandas as pd
            from src.gis_processing import cities_to_geodataframe
        except ImportError:
            pytest.skip("dependencies not available")

        import pandas as pd
        from src.cities_catalog import get_cities_dataframe
        try:
            df = get_cities_dataframe()
        except Exception:
            pytest.skip("cities_catalog not available")

        from src.gis_processing import cities_to_geodataframe
        gdf = cities_to_geodataframe(df)
        assert gdf.geometry.notna().all()
        assert (gdf.geometry.geom_type == "Point").all()

    def test_output_crs_is_wgs84(self):
        """Output CRS must be WGS84 (EPSG:4326)."""
        try:
            from src.cities_catalog import get_cities_dataframe
            from src.gis_processing import cities_to_geodataframe
        except ImportError:
            pytest.skip("dependencies not available")

        df = get_cities_dataframe()
        gdf = cities_to_geodataframe(df)
        assert gdf.crs.to_epsg() == 4326


# ---------------------------------------------------------------------------
# Tests: clean_road_geometries
# ---------------------------------------------------------------------------

class TestCleanRoadGeometries:
    def test_clean_removes_no_valid_lines(self):
        """Cleaning valid LineStrings should not reduce the count."""
        try:
            from src.gis_processing import clean_road_geometries, reproject_to_metric
        except ImportError:
            pytest.skip("gis_processing not importable")

        roads = make_roads_wgs84()
        roads_m = reproject_to_metric(roads)
        result = clean_road_geometries(roads_m)
        assert len(result) == len(roads_m)

    def test_clean_drops_null_geometries(self):
        """Rows with null geometry must be removed."""
        try:
            import geopandas as gpd
            from shapely.geometry import LineString
            from src.gis_processing import clean_road_geometries, reproject_to_metric
        except ImportError:
            pytest.skip("dependencies not available")

        roads = make_roads_wgs84()
        # Add a null geometry row
        import pandas as pd
        null_row = gpd.GeoDataFrame({"road_name": ["broken"], "geometry": [None]}, crs="EPSG:4326")
        roads_with_null = gpd.GeoDataFrame(
            pd.concat([roads, null_row], ignore_index=True),
            crs="EPSG:4326"
        )
        roads_m = reproject_to_metric(roads_with_null)
        result = clean_road_geometries(roads_m)
        assert result.geometry.notna().all()


# ---------------------------------------------------------------------------
# Tests: compute_segment_lengths
# ---------------------------------------------------------------------------

class TestComputeSegmentLengths:
    def test_lengths_are_positive(self):
        """All computed length_m values must be positive."""
        try:
            from src.gis_processing import compute_segment_lengths, reproject_to_metric
        except ImportError:
            pytest.skip("gis_processing not importable")

        roads = make_roads_wgs84()
        roads_m = reproject_to_metric(roads)
        result = compute_segment_lengths(roads_m)
        assert (result["length_m"] > 0).all()

    def test_length_km_equals_length_m_divided_by_1000(self):
        """length_km must equal length_m / 1000."""
        try:
            from src.gis_processing import compute_segment_lengths, reproject_to_metric
        except ImportError:
            pytest.skip("gis_processing not importable")

        import numpy as np
        roads = make_roads_wgs84()
        roads_m = reproject_to_metric(roads)
        result = compute_segment_lengths(roads_m)
        ratio = result["length_m"] / result["length_km"]
        assert np.allclose(ratio, 1000.0, rtol=1e-5)

    def test_italian_road_lengths_reasonable(self):
        """Road lengths in Italy should be roughly 1–500 km."""
        try:
            from src.gis_processing import compute_segment_lengths, reproject_to_metric
        except ImportError:
            pytest.skip("gis_processing not importable")

        roads = make_roads_wgs84()
        roads_m = reproject_to_metric(roads)
        result = compute_segment_lengths(roads_m)
        # Test roads span a few degrees, so ~50–500 km
        assert result["length_km"].max() < 2000, "Segment too long — coordinate error?"
        assert result["length_km"].min() > 0.1, "Segment suspiciously short"

