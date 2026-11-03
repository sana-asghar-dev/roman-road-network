"""
tests/test_cities_catalog.py
============================
Comprehensive pytest suite for src/cities_catalog.py.

Tests cover:
  - City count (must be 40–50 cities)
  - Required field presence for every record
  - Coordinate validity (WGS84 bounds and Italy bounding box)
  - Pleiades ID uniqueness
  - Region coverage (at least 5 different Augustan regions)
  - Helper function correctness (get_cities_dataframe, get_city_by_pleiades_id, etc.)
  - validate_catalog() returns no errors on the clean catalog
  - Historically expected cities are present
  - DataFrame schema and dtypes
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

# Ensure the project root is on sys.path so src imports work.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.cities_catalog import (
    CITIES,
    REQUIRED_FIELDS,
    get_cities_by_region,
    get_cities_dataframe,
    get_city_by_pleiades_id,
    summary,
    validate_catalog,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def cities():
    """Return the canonical CITIES list."""
    return CITIES


@pytest.fixture(scope="module")
def df():
    """Return the cities as a pandas DataFrame."""
    return get_cities_dataframe()


# ---------------------------------------------------------------------------
# 1. City count
# ---------------------------------------------------------------------------


class TestCityCount:
    def test_minimum_city_count(self, cities):
        """Must have at least 40 cities (seminar lower bound)."""
        assert len(cities) >= 40, (
            f"Expected ≥40 cities; got {len(cities)}. "
            "Check cities_catalog.py for missing entries."
        )

    def test_maximum_city_count(self, cities):
        """Must not exceed 50 cities (seminar upper bound)."""
        assert len(cities) <= 50, (
            f"Expected ≤50 cities; got {len(cities)}. "
            "Remove excess cities from cities_catalog.py."
        )

    def test_city_count_in_range(self, cities):
        """City count must fall in the [40, 50] range inclusive."""
        assert 40 <= len(cities) <= 50


# ---------------------------------------------------------------------------
# 2. Required fields
# ---------------------------------------------------------------------------


class TestRequiredFields:
    @pytest.mark.parametrize(
        "field",
        ["pleiades_id", "latin_name", "modern_name", "region", "region_label", "lon", "lat", "notes"],
    )
    def test_field_present_in_all_cities(self, cities, field):
        """Every city must have the required field."""
        missing = [c["latin_name"] for c in cities if field not in c]
        assert not missing, f"Field '{field}' missing from: {missing}"

    def test_no_empty_string_fields(self, cities):
        """String fields must not be empty or whitespace-only."""
        str_fields = ["latin_name", "modern_name", "region", "region_label", "notes"]
        errors = []
        for city in cities:
            name = city.get("latin_name", "<unknown>")
            for field in str_fields:
                val = city.get(field, "")
                if not isinstance(val, str) or not val.strip():
                    errors.append(f"{name}: '{field}' is empty")
        assert not errors, f"Empty string fields found:\n" + "\n".join(errors)


# ---------------------------------------------------------------------------
# 3. Coordinate validity
# ---------------------------------------------------------------------------


class TestCoordinates:
    def test_latitudes_in_wgs84_range(self, cities):
        """Latitude must be in [-90, 90]."""
        bad = [c["latin_name"] for c in cities if not (-90 <= c["lat"] <= 90)]
        assert not bad, f"Invalid latitudes: {bad}"

    def test_longitudes_in_wgs84_range(self, cities):
        """Longitude must be in [-180, 180]."""
        bad = [c["latin_name"] for c in cities if not (-180 <= c["lon"] <= 180)]
        assert not bad, f"Invalid longitudes: {bad}"

    def test_cities_within_italy_latitude_bounds(self, cities):
        """All cities must fall within Italy's generous latitude bounds [36.5, 47.5]."""
        bad = [
            (c["latin_name"], c["lat"])
            for c in cities
            if not (36.5 <= c["lat"] <= 47.5)
        ]
        assert not bad, f"Cities outside Italian latitude bounds: {bad}"

    def test_cities_within_italy_longitude_bounds(self, cities):
        """All cities must fall within Italy's generous longitude bounds [6.5, 18.6]."""
        bad = [
            (c["latin_name"], c["lon"])
            for c in cities
            if not (6.5 <= c["lon"] <= 18.6)
        ]
        assert not bad, f"Cities outside Italian longitude bounds: {bad}"

    def test_coordinates_are_numeric(self, cities):
        """Lat/lon must be numeric (float or int)."""
        bad = []
        for c in cities:
            if not isinstance(c["lat"], (int, float)):
                bad.append(f"{c['latin_name']}: lat={c['lat']!r} is not numeric")
            if not isinstance(c["lon"], (int, float)):
                bad.append(f"{c['latin_name']}: lon={c['lon']!r} is not numeric")
        assert not bad, "\n".join(bad)


# ---------------------------------------------------------------------------
# 4. Pleiades ID validity
# ---------------------------------------------------------------------------


class TestPleidesIds:
    def test_all_pleiades_ids_are_positive_integers(self, cities):
        """Pleiades IDs must be positive integers."""
        bad = [
            (c["latin_name"], c["pleiades_id"])
            for c in cities
            if not isinstance(c["pleiades_id"], int) or c["pleiades_id"] <= 0
        ]
        assert not bad, f"Invalid Pleiades IDs: {bad}"

    def test_pleiades_ids_are_unique(self, cities):
        """Each city must have a unique Pleiades ID."""
        ids = [c["pleiades_id"] for c in cities]
        duplicates = [pid for pid in set(ids) if ids.count(pid) > 1]
        assert not duplicates, (
            f"Duplicate Pleiades IDs found: {duplicates}. "
            "Check cities_catalog.py for entries with the same pleiades_id."
        )

    def test_pleiades_id_is_reasonable_range(self, cities):
        """Pleiades IDs should be in a plausible range (100_000 – 999_999)."""
        bad = [
            (c["latin_name"], c["pleiades_id"])
            for c in cities
            if not (100_000 <= c["pleiades_id"] <= 999_999)
        ]
        # This is a soft check — warn but not fail for edge cases
        if bad:
            import warnings
            warnings.warn(
                f"Cities with unusual Pleiades ID ranges (expected 100000–999999): {bad}"
            )


# ---------------------------------------------------------------------------
# 5. Region coverage
# ---------------------------------------------------------------------------


class TestRegionCoverage:
    EXPECTED_REGIONS = {
        "Regio I",   # Latium et Campania
        "Regio II",  # Apulia et Calabria
        "Regio VII", # Etruria
        "Regio VIII",# Aemilia
        "Regio X",   # Venetia et Histria
        "Regio XI",  # Transpadana
    }

    def test_minimum_five_regions_represented(self, cities):
        """The catalog must cover at least 5 distinct Augustan regions."""
        regions = {c["region"] for c in cities}
        assert len(regions) >= 5, (
            f"Expected ≥5 regions; got {len(regions)}: {regions}"
        )

    def test_expected_key_regions_present(self, cities):
        """Critical regions must be represented."""
        present_regions = {c["region"] for c in cities}
        missing = self.EXPECTED_REGIONS - present_regions
        assert not missing, (
            f"Expected regions not found in catalog: {missing}. "
            "These regions are historically essential for covering Roman Italy."
        )

    def test_region_labels_start_with_regio(self, cities):
        """All region codes must start with 'Regio'."""
        bad = [c["latin_name"] for c in cities if not c["region"].startswith("Regio")]
        assert not bad, f"Cities with non-standard region codes: {bad}"


# ---------------------------------------------------------------------------
# 6. Historically expected cities present
# ---------------------------------------------------------------------------


class TestHistoricallyExpectedCities:
    """Check that the most historically critical cities are in the catalog."""

    EXPECTED_LATIN_NAMES = {
        "Roma",
        "Capua",
        "Brundisium",
        "Mediolanum",
        "Aquileia",
        "Ariminum",
        "Bononia",
        "Beneventum",
        "Ancona",
    }

    def test_rome_is_present(self, cities):
        """Roma must always be in the catalog."""
        names = {c["latin_name"] for c in cities}
        assert "Roma" in names, "Roma (Rome) is missing from the cities catalog!"

    def test_all_expected_cities_present(self, cities):
        """All historically essential cities must be present."""
        names = {c["latin_name"] for c in cities}
        missing = self.EXPECTED_LATIN_NAMES - names
        assert not missing, (
            f"Historically expected cities missing from catalog: {missing}"
        )


# ---------------------------------------------------------------------------
# 7. validate_catalog() function
# ---------------------------------------------------------------------------


class TestValidateCatalog:
    def test_validate_catalog_returns_no_errors(self):
        """The built-in validate_catalog() must return an empty error list."""
        errors = validate_catalog()
        assert errors == [], (
            f"validate_catalog() returned {len(errors)} errors:\n"
            + "\n".join(f"  • {e}" for e in errors)
        )


# ---------------------------------------------------------------------------
# 8. DataFrame helper
# ---------------------------------------------------------------------------


class TestGetCitiesDataframe:
    EXPECTED_COLUMNS = [
        "pleiades_id",
        "latin_name",
        "modern_name",
        "region",
        "region_label",
        "lon",
        "lat",
        "notes",
    ]

    def test_dataframe_has_expected_columns(self, df):
        """DataFrame must have all required columns in the correct order."""
        assert list(df.columns) == self.EXPECTED_COLUMNS, (
            f"DataFrame columns mismatch.\n"
            f"  Expected: {self.EXPECTED_COLUMNS}\n"
            f"  Got:      {list(df.columns)}"
        )

    def test_dataframe_row_count_matches_cities(self, df, cities):
        """DataFrame row count must match len(CITIES)."""
        assert len(df) == len(cities)

    def test_dataframe_no_null_lat_lon(self, df):
        """lat and lon columns must have no null values."""
        assert df["lat"].notna().all(), "Null values found in 'lat' column"
        assert df["lon"].notna().all(), "Null values found in 'lon' column"

    def test_dataframe_no_null_pleiades_id(self, df):
        """pleiades_id must have no null values."""
        assert df["pleiades_id"].notna().all()

    def test_dataframe_pleiades_id_dtype(self, df):
        """pleiades_id must be integer dtype."""
        assert df["pleiades_id"].dtype in ("int64", "int32"), (
            f"pleiades_id dtype expected int, got {df['pleiades_id'].dtype}"
        )

    def test_dataframe_lat_lon_dtype(self, df):
        """lat and lon must be float dtype."""
        assert df["lat"].dtype == "float64", f"lat dtype: {df['lat'].dtype}"
        assert df["lon"].dtype == "float64", f"lon dtype: {df['lon'].dtype}"


# ---------------------------------------------------------------------------
# 9. get_city_by_pleiades_id helper
# ---------------------------------------------------------------------------


class TestGetCityByPleidesId:
    def test_lookup_known_city_rome(self):
        """Looking up Rome by its Pleiades ID (423025) must succeed."""
        city = get_city_by_pleiades_id(423025)
        assert city is not None, "Roma not found by Pleiades ID 423025"
        assert city["latin_name"] == "Roma"

    def test_lookup_returns_none_for_unknown_id(self):
        """Looking up a non-existent Pleiades ID must return None."""
        result = get_city_by_pleiades_id(999999999)
        assert result is None

    def test_lookup_mediolanum(self):
        """Mediolanum (Milan) must be findable by Pleiades ID."""
        city = get_city_by_pleiades_id(138398)
        assert city is not None, "Mediolanum not found by Pleiades ID 138398"
        assert city["latin_name"] == "Mediolanum"

    def test_lookup_brundisium(self):
        """Brundisium (Brindisi) must be findable by Pleiades ID."""
        city = get_city_by_pleiades_id(442582)
        assert city is not None, "Brundisium not found by Pleiades ID 442582"
        assert city["latin_name"] == "Brundisium"


# ---------------------------------------------------------------------------
# 10. get_cities_by_region helper
# ---------------------------------------------------------------------------


class TestGetCitiesByRegion:
    def test_regio_i_returns_cities(self):
        """Regio I (Latium et Campania) must return at least 2 cities."""
        cities = get_cities_by_region("Regio I")
        assert len(cities) >= 2, f"Expected ≥2 cities in Regio I; got {len(cities)}"

    def test_regio_xi_contains_mediolanum(self):
        """Regio XI (Transpadana) must contain Mediolanum."""
        cities = get_cities_by_region("Regio XI")
        names = [c["latin_name"] for c in cities]
        assert "Mediolanum" in names

    def test_unknown_region_returns_empty_list(self):
        """An invalid region name must return an empty list, not raise an error."""
        cities = get_cities_by_region("Regio XXVII")
        assert cities == []


# ---------------------------------------------------------------------------
# 11. summary() function
# ---------------------------------------------------------------------------


class TestSummary:
    def test_summary_returns_string(self):
        """summary() must return a non-empty string."""
        result = summary()
        assert isinstance(result, str)
        assert len(result) > 10

    def test_summary_mentions_roma(self):
        """summary() output must mention Roma."""
        result = summary()
        assert "Roma" in result

