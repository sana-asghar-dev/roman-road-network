"""
tests/test_flask_routes.py
==========================
Pytest suite for Flask Web Dashboard endpoints.
Verifies HTTP 200 responses, template rendering, and key HTML elements across all 6 pages:
  - GET / (Overview)
  - GET /map (Interactive Map)
  - GET /analysis (Connectivity Analysis)
  - GET /clustering (K-Means Clusters)
  - GET /cities (City Explorer)
  - GET /methodology (Methodology & Sources)
"""
from __future__ import annotations

import sys
from pathlib import Path
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


@pytest.fixture
def client():
    """Create Flask test client with TestingConfig."""
    try:
        from app import create_app
        app = create_app("app.config.TestingConfig")
        with app.test_client() as client:
            yield client
    except ImportError as e:
        pytest.skip(f"Flask or dependencies not importable: {e}")


class TestFlaskRoutes:
    def test_overview_route(self, client):
        """GET / should return 200 and contain project branding."""
        response = client.get("/")
        assert response.status_code == 200
        html = response.data.decode("utf-8")
        assert "Roman Road Network" in html
        assert "Overview" in html

    def test_map_route(self, client):
        """GET /map should return 200 and contain map container."""
        response = client.get("/map")
        assert response.status_code == 200
        html = response.data.decode("utf-8")
        assert "Interactive" in html or "Spatial Network" in html or "Map" in html

    def test_map_embed_route(self, client):
        """GET /map/embed should return 200."""
        response = client.get("/map/embed")
        assert response.status_code == 200

    def test_analysis_route(self, client):
        """GET /analysis should return 200 and mention centralities."""
        response = client.get("/analysis")
        assert response.status_code == 200
        html = response.data.decode("utf-8")
        assert "Betweenness Centrality" in html
        assert "Degree Centrality" in html

    def test_clustering_route(self, client):
        """GET /clustering should return 200 and mention K-Means."""
        response = client.get("/clustering")
        assert response.status_code == 200
        html = response.data.decode("utf-8")
        assert "K-Means" in html or "Cluster" in html

    def test_cities_route(self, client):
        """GET /cities should return 200 and contain search form."""
        response = client.get("/cities")
        assert response.status_code == 200
        html = response.data.decode("utf-8")
        assert "City Explorer" in html or "Explorer" in html

    def test_cities_filter_query(self, client):
        """GET /cities?q=Roma should return 200."""
        response = client.get("/cities?q=Roma")
        assert response.status_code == 200

    def test_methodology_route(self, client):
        """GET /methodology should return 200 and reference Itiner-e and Pleiades."""
        response = client.get("/methodology")
        assert response.status_code == 200
        html = response.data.decode("utf-8")
        assert "Itiner-e" in html
        assert "Pleiades" in html

    def test_export_file_routes(self, client):
        """GET /exports/... and /data/exports/... should return 200 for static map."""
        res1 = client.get("/exports/roman_roads_map.png")
        assert res1.status_code == 200
        assert res1.mimetype == "image/png"

        res2 = client.get("/data/exports/roman_roads_map.png")
        assert res2.status_code == 200
        assert res2.mimetype == "image/png"

