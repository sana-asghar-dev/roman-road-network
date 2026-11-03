"""
tests/test_network_metrics.py
==============================
Tests for src/network_analysis.py — graph construction and centrality metrics.

Uses toy graphs with known analytical solutions for validation.
All centrality math is verified against NetworkX's own documentation.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# ---------------------------------------------------------------------------
# Helper: build a small toy graph with known centrality values
# ---------------------------------------------------------------------------

def make_toy_star_graph():
    """
    Star graph: centre node A connected to B, C, D, E.
    A has degree 4 (max), B/C/D/E have degree 1.
    A has betweenness = 1.0 (all paths go through A).
    B/C/D/E have betweenness = 0.0.
    """
    try:
        import networkx as nx
    except ImportError:
        pytest.skip("networkx not installed")

    G = nx.Graph()
    G.add_nodes_from(["A", "B", "C", "D", "E"])
    G.add_edges_from([("A", "B"), ("A", "C"), ("A", "D"), ("A", "E")])
    return G


def make_toy_path_graph():
    """
    Path graph: A - B - C - D - E
    A and E have degree 1, B and D have degree 2, C has degree 2.
    B and D have highest betweenness (they bridge two sides).
    """
    try:
        import networkx as nx
    except ImportError:
        pytest.skip("networkx not installed")

    G = nx.path_graph(5, create_using=nx.Graph())
    # Rename nodes 0..4 → A..E
    mapping = {i: chr(65 + i) for i in range(5)}
    return nx.relabel_nodes(G, mapping)


def make_toy_weighted_graph():
    """
    Triangle + extra node: A-B (1km), B-C (1km), A-C (10km), C-D (1km).
    Shortest path A→D = A→B→C→D = 3km (not through direct A→C = 11km).
    """
    try:
        import networkx as nx
    except ImportError:
        pytest.skip("networkx not installed")

    G = nx.Graph()
    G.add_edge("A", "B", length_km=1.0)
    G.add_edge("B", "C", length_km=1.0)
    G.add_edge("A", "C", length_km=10.0)
    G.add_edge("C", "D", length_km=1.0)
    return G


# ---------------------------------------------------------------------------
# Tests: degree centrality on toy graphs
# ---------------------------------------------------------------------------

class TestDegreeCentrality:
    def test_star_centre_has_maximum_degree_centrality(self):
        """In a star graph, the centre node must have degree_centrality = 1.0."""
        try:
            import networkx as nx
        except ImportError:
            pytest.skip("networkx not installed")

        G = make_toy_star_graph()
        dc = nx.degree_centrality(G)
        assert dc["A"] == pytest.approx(1.0), f"Expected 1.0, got {dc['A']}"

    def test_star_leaves_have_minimum_degree_centrality(self):
        """In a 5-node star, leaf nodes have degree_centrality = 1/(5-1) = 0.25."""
        try:
            import networkx as nx
        except ImportError:
            pytest.skip("networkx not installed")

        G = make_toy_star_graph()
        dc = nx.degree_centrality(G)
        for leaf in ["B", "C", "D", "E"]:
            assert dc[leaf] == pytest.approx(0.25), f"Expected 0.25 for {leaf}, got {dc[leaf]}"

    def test_degree_centrality_range_0_to_1(self):
        """All degree centrality values must be in [0, 1]."""
        try:
            import networkx as nx
        except ImportError:
            pytest.skip("networkx not installed")

        G = make_toy_path_graph()
        dc = nx.degree_centrality(G)
        for node, val in dc.items():
            assert 0.0 <= val <= 1.0, f"Degree centrality out of range for node {node}: {val}"


# ---------------------------------------------------------------------------
# Tests: betweenness centrality on toy graphs
# ---------------------------------------------------------------------------

class TestBetweennessCentrality:
    def test_star_centre_has_maximum_betweenness(self):
        """In a star graph, centre must have betweenness_centrality = 1.0."""
        try:
            import networkx as nx
        except ImportError:
            pytest.skip("networkx not installed")

        G = make_toy_star_graph()
        bc = nx.betweenness_centrality(G, normalized=True)
        assert bc["A"] == pytest.approx(1.0), f"Expected 1.0, got {bc['A']}"

    def test_star_leaves_have_zero_betweenness(self):
        """Star leaf nodes must have betweenness_centrality = 0.0."""
        try:
            import networkx as nx
        except ImportError:
            pytest.skip("networkx not installed")

        G = make_toy_star_graph()
        bc = nx.betweenness_centrality(G, normalized=True)
        for leaf in ["B", "C", "D", "E"]:
            assert bc[leaf] == pytest.approx(0.0), f"Expected 0.0 for {leaf}, got {bc[leaf]}"

    def test_betweenness_range_0_to_1(self):
        """All betweenness centrality values must be in [0, 1]."""
        try:
            import networkx as nx
        except ImportError:
            pytest.skip("networkx not installed")

        G = make_toy_path_graph()
        bc = nx.betweenness_centrality(G, normalized=True)
        for node, val in bc.items():
            assert 0.0 <= val <= 1.0, f"Betweenness out of range for {node}: {val}"

    def test_path_middle_node_has_highest_betweenness(self):
        """In a 5-node path, the middle node (C) must have the highest betweenness."""
        try:
            import networkx as nx
        except ImportError:
            pytest.skip("networkx not installed")

        G = make_toy_path_graph()
        bc = nx.betweenness_centrality(G, normalized=True)
        middle_node = "C"  # index 2 in 0-indexed path relabelled A..E
        max_node = max(bc, key=bc.get)
        assert max_node == middle_node, (
            f"Expected middle node C to have max betweenness; got {max_node}"
        )

    def test_weighted_betweenness_uses_shorter_path(self):
        """Weighted betweenness must route through short edges (B), not the 10km direct A-C."""
        try:
            import networkx as nx
        except ImportError:
            pytest.skip("networkx not installed")

        G = make_toy_weighted_graph()
        bc_unweighted = nx.betweenness_centrality(G, normalized=True)
        bc_weighted = nx.betweenness_centrality(G, normalized=True, weight="length_km")
        # B should have positive betweenness in weighted version (A→D goes through B)
        assert bc_weighted["B"] > 0, "B should be on weighted shortest path A→D"


# ---------------------------------------------------------------------------
# Tests: build_road_topology_graph
# ---------------------------------------------------------------------------

class TestBuildRoadTopologyGraph:
    def test_builds_graph_from_geodataframe(self):
        """Graph must have nodes and edges matching the road segments."""
        try:
            import geopandas as gpd
            import networkx as nx
            from shapely.geometry import LineString
        except ImportError:
            pytest.skip("dependencies not installed")

        from src.network_analysis import build_road_topology_graph

        roads = gpd.GeoDataFrame(
            {
                "length_km": [10.0, 20.0, 15.0],
                "road_name": ["Via Appia", "Via Flaminia", "Via Aemilia"],
                "geometry": [
                    LineString([(500000, 4600000), (510000, 4590000)]),
                    LineString([(500000, 4600000), (500500, 4650000)]),
                    LineString([(400000, 4950000), (450000, 4950000)]),
                ],
            },
            crs="EPSG:32632",
        )

        G = build_road_topology_graph(roads)
        assert G.number_of_nodes() >= 4  # 3 segments × 2 endpoints - shared nodes
        assert G.number_of_edges() == 3

    def test_edge_has_length_km_attribute(self):
        """Every edge must have a length_km attribute."""
        try:
            import geopandas as gpd
            from shapely.geometry import LineString
        except ImportError:
            pytest.skip("dependencies not installed")

        from src.network_analysis import build_road_topology_graph

        roads = gpd.GeoDataFrame(
            {
                "length_km": [12.5],
                "geometry": [LineString([(500000, 4600000), (512500, 4600000)])],
            },
            crs="EPSG:32632",
        )

        G = build_road_topology_graph(roads)
        for u, v, data in G.edges(data=True):
            assert "length_km" in data, "Edge missing length_km attribute"
            assert data["length_km"] >= 0

    def test_degenerate_single_point_segments_skipped(self):
        """Road segments with identical start/end coordinates must be skipped."""
        try:
            import geopandas as gpd
            from shapely.geometry import LineString
        except ImportError:
            pytest.skip("dependencies not installed")

        from src.network_analysis import build_road_topology_graph

        roads = gpd.GeoDataFrame(
            {
                "length_km": [0.0],
                "geometry": [LineString([(500000, 4600000), (500000, 4600000)])],
            },
            crs="EPSG:32632",
        )

        G = build_road_topology_graph(roads)
        assert G.number_of_edges() == 0  # Degenerate segment should be skipped


# ---------------------------------------------------------------------------
# Tests: compute_centralities
# ---------------------------------------------------------------------------

class TestComputeCentralities:
    def make_small_city_graph(self):
        """3-node city graph: Roma - Capua - Brundisium."""
        try:
            import networkx as nx
        except ImportError:
            pytest.skip("networkx not installed")

        G = nx.Graph()
        G.add_node(423025, latin_name="Roma", modern_name="Rome", region="Regio I",
                   lon=12.49, lat=41.89)
        G.add_node(432754, latin_name="Capua", modern_name="S. M. C. Vetere", region="Regio I",
                   lon=14.26, lat=41.09)
        G.add_node(442582, latin_name="Brundisium", modern_name="Brindisi", region="Regio II",
                   lon=17.95, lat=40.63)
        G.add_edge(423025, 432754, length_km=190.0)
        G.add_edge(432754, 442582, length_km=300.0)
        return G

    def test_returns_dataframe_with_correct_columns(self):
        """compute_centralities must return a DataFrame with required columns."""
        try:
            import networkx as nx
            import pandas as pd
        except ImportError:
            pytest.skip("networkx/pandas not installed")

        from src.network_analysis import compute_centralities

        G = self.make_small_city_graph()
        df = compute_centralities(G)

        required_cols = [
            "pleiades_id", "latin_name", "degree", "degree_centrality",
            "betweenness_centrality", "betweenness_centrality_weighted",
        ]
        for col in required_cols:
            assert col in df.columns, f"Missing column: {col}"

    def test_returns_one_row_per_city(self):
        """Output DataFrame must have one row per city node."""
        try:
            import networkx as nx
        except ImportError:
            pytest.skip("networkx not installed")

        from src.network_analysis import compute_centralities

        G = self.make_small_city_graph()
        df = compute_centralities(G)
        assert len(df) == G.number_of_nodes()

    def test_capua_is_hub_in_path_graph(self):
        """In Roma-Capua-Brundisium path, Capua must have highest betweenness."""
        try:
            import networkx as nx
        except ImportError:
            pytest.skip("networkx not installed")

        from src.network_analysis import compute_centralities

        G = self.make_small_city_graph()
        df = compute_centralities(G)
        capua_row = df[df["latin_name"] == "Capua"]
        assert len(capua_row) == 1
        capua_bc = capua_row["betweenness_centrality"].iloc[0]
        assert capua_bc == pytest.approx(1.0), (
            f"Capua betweenness should be 1.0 in Roma-Capua-Brundisium chain; got {capua_bc}"
        )

    def test_centrality_values_in_0_1_range(self):
        """All centrality values must be in [0, 1]."""
        try:
            import networkx as nx
        except ImportError:
            pytest.skip("networkx not installed")

        from src.network_analysis import compute_centralities

        G = self.make_small_city_graph()
        df = compute_centralities(G)

        for col in ["degree_centrality", "betweenness_centrality", "betweenness_centrality_weighted"]:
            assert (df[col] >= 0.0).all() and (df[col] <= 1.0).all(), (
                f"{col} has values outside [0, 1]: {df[col].tolist()}"
            )

    def test_rank_columns_present_and_valid(self):
        """Rank columns must be present and contain integers in [1, n_cities]."""
        try:
            import networkx as nx
        except ImportError:
            pytest.skip("networkx not installed")

        from src.network_analysis import compute_centralities

        G = self.make_small_city_graph()
        df = compute_centralities(G)
        n = len(df)

        for rank_col in ["degree_rank", "betweenness_rank"]:
            assert rank_col in df.columns
            assert df[rank_col].between(1, n).all(), (
                f"{rank_col} values outside [1, {n}]: {df[rank_col].tolist()}"
            )

