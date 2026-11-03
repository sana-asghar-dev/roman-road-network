"""
tests/test_ingestion.py
=======================
Tests for src/ingestion.py — data loading, schema validation, and Italy filtering.

These tests use synthetic in-memory data to avoid network dependencies.
They test the schema validation, coordinate bounds checking, and filtering logic.
"""
from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# ---------------------------------------------------------------------------
# Synthetic data helpers (avoid requiring actual downloaded files)
# ---------------------------------------------------------------------------

def make_pleiades_df():
    """Create a minimal synthetic Pleiades DataFrame for testing."""
    import pandas as pd
    return pd.DataFrame({
        "id": [423025, 442582, 138398, 187290, 9999999],
        "title": ["Roma", "Brundisium", "Mediolanum", "Aquileia", "OutOfBounds"],
        "representative_lat": [41.89, 40.63, 45.46, 45.77, 51.5],   # last is London
        "representative_lon": [12.49, 17.95, 9.19, 13.37, -0.12],
        "description": ["Capital", "Port", "City", "Gateway", "Outside Italy"],
        "place_types": ["settlement", "settlement", "settlement", "settlement", "settlement"],
    })


def make_roads_gdf():
    """Create a minimal synthetic roads GeoDataFrame for testing."""
    import geopandas as gpd
    from shapely.geometry import LineString

    roads = gpd.GeoDataFrame(
        {
            "road_name": ["Via Appia", "Via Flaminia", "Via Aemilia"],
            "length_km": [10.5, 8.2, 15.0],
            "geometry": [
                LineString([(12.5, 41.9), (13.0, 41.5), (14.0, 41.0)]),
                LineString([(12.5, 41.9), (12.6, 42.5), (12.7, 44.0)]),
                LineString([(9.0, 44.5), (10.0, 44.6), (11.0, 44.7)]),
            ],
        },
        crs="EPSG:4326",
    )
    return roads


# ---------------------------------------------------------------------------
# Tests: filter_pleiades_to_italy
# ---------------------------------------------------------------------------

class TestFilterPleiadeToItaly:
    def test_filters_out_of_bounds_places(self):
        """Places outside Italy bounds must be excluded."""
        try:
            import pandas as pd
        except ImportError:
            pytest.skip("pandas not installed")

        from src.ingestion import filter_pleiades_to_italy
        df = make_pleiades_df()
        result = filter_pleiades_to_italy(df)
        assert "OutOfBounds" not in result["title"].values
        assert len(result) == 4

    def test_retains_italian_cities(self):
        """Core Italian cities must all be retained."""
        try:
            import pandas as pd
        except ImportError:
            pytest.skip("pandas not installed")

        from src.ingestion import filter_pleiades_to_italy
        df = make_pleiades_df()
        result = filter_pleiades_to_italy(df)
        assert "Roma" in result["title"].values
        assert "Brundisium" in result["title"].values
        assert "Aquileia" in result["title"].values

    def test_empty_input_returns_empty(self):
        """Empty input should return empty output without error."""
        try:
            import pandas as pd
        except ImportError:
            pytest.skip("pandas not installed")

        from src.ingestion import filter_pleiades_to_italy
        empty_df = pd.DataFrame(
            columns=["id", "title", "representative_lat", "representative_lon"]
        )
        result = filter_pleiades_to_italy(empty_df)
        assert len(result) == 0


# ---------------------------------------------------------------------------
# Tests: filter_itinere_to_italy
# ---------------------------------------------------------------------------

class TestFilterItinereToItaly:
    def test_filters_to_italy_bbox(self):
        """Only segments within Italy bounding box should be retained."""
        try:
            import geopandas as gpd
            from shapely.geometry import LineString
        except ImportError:
            pytest.skip("geopandas/shapely not installed")

        from src.ingestion import filter_itinere_to_italy

        roads = make_roads_gdf()
        result = filter_itinere_to_italy(roads)
        # All 3 test roads are within Italy bounds
        assert len(result) >= 2

    def test_result_is_geodataframe(self):
        """Result must be a GeoDataFrame."""
        try:
            import geopandas as gpd
        except ImportError:
            pytest.skip("geopandas not installed")

        from src.ingestion import filter_itinere_to_italy
        roads = make_roads_gdf()
        result = filter_itinere_to_italy(roads)
        assert isinstance(result, gpd.GeoDataFrame)

    def test_crs_preserved(self):
        """CRS must be preserved after filtering."""
        try:
            import geopandas as gpd
        except ImportError:
            pytest.skip("geopandas not installed")

        from src.ingestion import filter_itinere_to_italy
        roads = make_roads_gdf()
        result = filter_itinere_to_italy(roads)
        assert result.crs.to_epsg() == 4326


# ---------------------------------------------------------------------------
# Tests: load_pleiades_csv — missing file handling
# ---------------------------------------------------------------------------

class TestLoadPleiadesMissingFile:
    def test_missing_file_raises_filenotfounderror(self, tmp_path):
        """FileNotFoundError must be raised when CSV is missing."""
        try:
            import pandas as pd
        except ImportError:
            pytest.skip("pandas not installed")

        from src.ingestion import load_pleiades_csv
        with pytest.raises(FileNotFoundError) as exc_info:
            load_pleiades_csv(raw_dir=tmp_path)
        assert "pleiades" in str(exc_info.value).lower() or "not found" in str(exc_info.value).lower()

    def test_missing_file_error_mentions_url(self, tmp_path, capsys):
        """Download instructions must be printed when file is missing."""
        try:
            import pandas as pd
        except ImportError:
            pytest.skip("pandas not installed")

        from src.ingestion import load_pleiades_csv
        try:
            load_pleiades_csv(raw_dir=tmp_path)
        except FileNotFoundError:
            pass
        captured = capsys.readouterr()
        assert "pleiades.stoa.org" in captured.out.lower()


# ---------------------------------------------------------------------------
# Tests: load_pleiades_csv — schema validation
# ---------------------------------------------------------------------------

class TestLoadPleiadesCsvSchema:
    def test_valid_csv_loads_successfully(self, tmp_path):
        """A valid Pleiades CSV must load without errors."""
        try:
            import pandas as pd
        except ImportError:
            pytest.skip("pandas not installed")

        from src.ingestion import load_pleiades_csv

        # Write a minimal valid CSV
        df = make_pleiades_df()
        csv_path = tmp_path / "pleiades-places-latest.csv"
        df.to_csv(csv_path, index=False)

        result = load_pleiades_csv(raw_dir=tmp_path)
        assert len(result) >= 4  # OutOfBounds has valid coords but gets filtered elsewhere
        assert "id" in result.columns
        assert "representative_lat" in result.columns

    def test_missing_required_columns_raises_valueerror(self, tmp_path):
        """CSV missing required columns must raise ValueError."""
        try:
            import pandas as pd
        except ImportError:
            pytest.skip("pandas not installed")

        from src.ingestion import load_pleiades_csv

        # CSV without representative_lat
        bad_df = pd.DataFrame({"id": [1, 2], "title": ["A", "B"]})
        csv_path = tmp_path / "pleiades-places-latest.csv"
        bad_df.to_csv(csv_path, index=False)

        with pytest.raises(ValueError) as exc_info:
            load_pleiades_csv(raw_dir=tmp_path)
        assert "missing required columns" in str(exc_info.value).lower()

    def test_out_of_range_coordinates_dropped(self, tmp_path):
        """Rows with coordinates outside WGS84 range must be dropped."""
        try:
            import pandas as pd
        except ImportError:
            pytest.skip("pandas not installed")

        from src.ingestion import load_pleiades_csv

        df = make_pleiades_df().copy()
        # Add a row with invalid latitude
        import pandas as pd_mod
        bad_row = pd_mod.DataFrame({
            "id": [777],
            "title": ["BadCoords"],
            "representative_lat": [999.0],
            "representative_lon": [12.5],
        })
        df_with_bad = pd_mod.concat([df, bad_row], ignore_index=True)
        csv_path = tmp_path / "pleiades-places-latest.csv"
        df_with_bad.to_csv(csv_path, index=False)

        result = load_pleiades_csv(raw_dir=tmp_path)
        assert "BadCoords" not in result.get("title", pd_mod.Series()).values


# ---------------------------------------------------------------------------
# Tests: load_itinere_roads — missing file handling
# ---------------------------------------------------------------------------

class TestLoadItinereMissingFile:
    def test_missing_file_raises_filenotfounderror(self, tmp_path):
        """FileNotFoundError must be raised when Itiner-e file is missing."""
        try:
            import geopandas as gpd
        except ImportError:
            pytest.skip("geopandas not installed")

        from src.ingestion import load_itinere_roads
        with pytest.raises(FileNotFoundError) as exc_info:
            load_itinere_roads(raw_dir=tmp_path)
        assert "itiner" in str(exc_info.value).lower() or "not found" in str(exc_info.value).lower()

    def test_download_instructions_printed(self, tmp_path, capsys):
        """Download instructions must include itiner-e.org URL."""
        try:
            import geopandas as gpd
        except ImportError:
            pytest.skip("geopandas not installed")

        from src.ingestion import load_itinere_roads
        try:
            load_itinere_roads(raw_dir=tmp_path)
        except FileNotFoundError:
            pass
        captured = capsys.readouterr()
        assert "itiner-e.org" in captured.out.lower()

