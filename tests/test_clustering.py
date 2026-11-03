"""
tests/test_clustering.py
=========================
Tests for src/clustering.py — StandardScaler, KMeans, silhouette, cluster labels.

Uses synthetic centrality DataFrames with known structure.
Key invariants:
  - random_state=42 must produce identical results on repeated runs.
  - k=3 must produce exactly 3 cluster labels.
  - Cluster label A always assigned to highest-betweenness cluster.
  - Silhouette score returned for k=3.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def make_synthetic_centrality_df(n_cities: int = 18):
    """
    Create a synthetic centrality DataFrame with clear cluster structure.

    3 groups of 6 cities:
      - High: degree~0.8, betweenness~0.7
      - Medium: degree~0.4, betweenness~0.3
      - Low: degree~0.1, betweenness~0.05
    """
    try:
        import numpy as np
        import pandas as pd
    except ImportError:
        pytest.skip("numpy/pandas not installed")

    rng = np.random.default_rng(42)
    group_size = n_cities // 3

    degrees = (
        list(0.8 + rng.normal(0, 0.03, group_size)) +
        list(0.4 + rng.normal(0, 0.03, group_size)) +
        list(0.1 + rng.normal(0, 0.02, group_size))
    )
    betweennesses = (
        list(0.7 + rng.normal(0, 0.04, group_size)) +
        list(0.3 + rng.normal(0, 0.04, group_size)) +
        list(0.05 + rng.normal(0, 0.02, group_size))
    )

    degrees = [max(0, min(1, d)) for d in degrees]
    betweennesses = [max(0, min(1, b)) for b in betweennesses]

    return pd.DataFrame({
        "pleiades_id": range(100001, 100001 + n_cities),
        "latin_name": [f"City{i}" for i in range(n_cities)],
        "modern_name": [f"Modern{i}" for i in range(n_cities)],
        "region": ["Regio I"] * n_cities,
        "lon": [12.0 + i * 0.3 for i in range(n_cities)],
        "lat": [41.0 + i * 0.1 for i in range(n_cities)],
        "degree": [int(d * 8) for d in degrees],
        "degree_centrality": degrees,
        "betweenness_centrality": betweennesses,
        "betweenness_centrality_weighted": [b * 0.9 for b in betweennesses],
        "degree_rank": list(range(1, n_cities + 1)),
        "betweenness_rank": list(range(1, n_cities + 1)),
        "betweenness_weighted_rank": list(range(1, n_cities + 1)),
    })


# ---------------------------------------------------------------------------
# Tests: prepare_feature_matrix
# ---------------------------------------------------------------------------

class TestPrepareFeatureMatrix:
    def test_extracts_correct_columns(self):
        """Feature matrix must contain degree_centrality and betweenness_centrality."""
        try:
            import pandas as pd
        except ImportError:
            pytest.skip("pandas not installed")

        from src.clustering import FEATURE_COLS, prepare_feature_matrix
        df = make_synthetic_centrality_df()
        feature_df, cols = prepare_feature_matrix(df)
        assert cols == FEATURE_COLS
        assert list(feature_df.columns) == FEATURE_COLS

    def test_raises_on_missing_columns(self):
        """Must raise ValueError if required columns are absent."""
        try:
            import pandas as pd
        except ImportError:
            pytest.skip("pandas not installed")

        from src.clustering import prepare_feature_matrix
        import pandas as pd
        bad_df = pd.DataFrame({"pleiades_id": [1, 2], "degree_centrality": [0.5, 0.3]})
        # Missing betweenness_centrality
        with pytest.raises(ValueError, match="missing"):
            prepare_feature_matrix(bad_df)

    def test_raises_on_null_values(self):
        """Must raise ValueError if feature columns contain NaN."""
        try:
            import pandas as pd
            import numpy as np
        except ImportError:
            pytest.skip("pandas/numpy not installed")

        from src.clustering import prepare_feature_matrix
        df = make_synthetic_centrality_df()
        df.loc[0, "betweenness_centrality"] = float("nan")
        with pytest.raises(ValueError, match="[Nn]ull"):
            prepare_feature_matrix(df)


# ---------------------------------------------------------------------------
# Tests: standardize_features
# ---------------------------------------------------------------------------

class TestStandardizeFeatures:
    def test_scaled_features_have_zero_mean(self):
        """After StandardScaler, each feature column should have mean ≈ 0."""
        try:
            import numpy as np
        except ImportError:
            pytest.skip("numpy not installed")

        from src.clustering import prepare_feature_matrix, standardize_features
        df = make_synthetic_centrality_df()
        feature_df, _ = prepare_feature_matrix(df)
        X_scaled, scaler = standardize_features(feature_df)

        col_means = X_scaled.mean(axis=0)
        for i, mean in enumerate(col_means):
            assert abs(mean) < 1e-10, f"Column {i} mean not ≈ 0: {mean}"

    def test_scaled_features_have_unit_std(self):
        """After StandardScaler, each feature column should have std ≈ 1."""
        try:
            import numpy as np
        except ImportError:
            pytest.skip("numpy not installed")

        from src.clustering import prepare_feature_matrix, standardize_features
        df = make_synthetic_centrality_df()
        feature_df, _ = prepare_feature_matrix(df)
        X_scaled, scaler = standardize_features(feature_df)

        col_stds = X_scaled.std(axis=0)
        for i, std in enumerate(col_stds):
            assert abs(std - 1.0) < 0.01, f"Column {i} std not ≈ 1: {std}"

    def test_shape_preserved(self):
        """Scaled array must have same shape as input."""
        from src.clustering import prepare_feature_matrix, standardize_features
        df = make_synthetic_centrality_df()
        feature_df, _ = prepare_feature_matrix(df)
        X_scaled, _ = standardize_features(feature_df)
        assert X_scaled.shape == feature_df.shape


# ---------------------------------------------------------------------------
# Tests: run_kmeans (k=3, reproducibility)
# ---------------------------------------------------------------------------

class TestRunKmeans:
    def test_produces_exactly_3_clusters(self):
        """KMeans with n_clusters=3 must produce exactly 3 distinct labels."""
        from src.clustering import prepare_feature_matrix, run_kmeans, standardize_features
        df = make_synthetic_centrality_df()
        feature_df, _ = prepare_feature_matrix(df)
        X_scaled, _ = standardize_features(feature_df)
        _, labels, _ = run_kmeans(X_scaled, n_clusters=3, random_state=42)
        assert len(set(labels)) == 3

    def test_reproducibility_with_random_state(self):
        """Two runs with random_state=42 must produce identical labels."""
        from src.clustering import prepare_feature_matrix, run_kmeans, standardize_features
        import numpy as np

        df = make_synthetic_centrality_df()
        feature_df, _ = prepare_feature_matrix(df)
        X_scaled, _ = standardize_features(feature_df)

        _, labels1, inertia1 = run_kmeans(X_scaled, n_clusters=3, random_state=42)
        _, labels2, inertia2 = run_kmeans(X_scaled, n_clusters=3, random_state=42)

        assert np.array_equal(labels1, labels2), "Labels differ across runs with same random_state"
        assert inertia1 == pytest.approx(inertia2, rel=1e-6)

    def test_inertia_is_positive(self):
        """KMeans inertia must be a positive float."""
        from src.clustering import prepare_feature_matrix, run_kmeans, standardize_features
        df = make_synthetic_centrality_df()
        feature_df, _ = prepare_feature_matrix(df)
        X_scaled, _ = standardize_features(feature_df)
        _, _, inertia = run_kmeans(X_scaled, n_clusters=3, random_state=42)
        assert inertia > 0.0


# ---------------------------------------------------------------------------
# Tests: evaluate_clustering
# ---------------------------------------------------------------------------

class TestEvaluateClustering:
    def test_returns_rows_for_each_k(self):
        """Evaluation must return one row per k value."""
        from src.clustering import evaluate_clustering, prepare_feature_matrix, standardize_features
        df = make_synthetic_centrality_df()
        feature_df, _ = prepare_feature_matrix(df)
        X_scaled, _ = standardize_features(feature_df)
        eval_df = evaluate_clustering(X_scaled, k_range=range(2, 5), random_state=42)
        assert len(eval_df) == 3  # k ∈ {2, 3, 4}

    def test_silhouette_scores_in_valid_range(self):
        """Silhouette scores must be in [-1, 1]."""
        from src.clustering import evaluate_clustering, prepare_feature_matrix, standardize_features
        df = make_synthetic_centrality_df()
        feature_df, _ = prepare_feature_matrix(df)
        X_scaled, _ = standardize_features(feature_df)
        eval_df = evaluate_clustering(X_scaled, k_range=range(2, 5), random_state=42)

        for _, row in eval_df.iterrows():
            if row["silhouette_score"] is not None:
                assert -1.0 <= row["silhouette_score"] <= 1.0

    def test_k3_flagged_as_primary(self):
        """k=3 must be flagged as is_primary_selection=True."""
        from src.clustering import evaluate_clustering, prepare_feature_matrix, standardize_features
        df = make_synthetic_centrality_df()
        feature_df, _ = prepare_feature_matrix(df)
        X_scaled, _ = standardize_features(feature_df)
        eval_df = evaluate_clustering(X_scaled, k_range=range(2, 5), random_state=42)

        k3_rows = eval_df[eval_df["k"] == 3]
        assert len(k3_rows) == 1
        assert bool(k3_rows.iloc[0]["is_primary_selection"]) is True


# ---------------------------------------------------------------------------
# Tests: assign_cluster_labels
# ---------------------------------------------------------------------------

class TestAssignClusterLabels:
    def test_cluster_labels_are_a_b_c(self):
        """Cluster labels must be 'A', 'B', or 'C' for every city."""
        from src.clustering import (
            assign_cluster_labels, prepare_feature_matrix,
            run_kmeans, standardize_features,
        )
        df = make_synthetic_centrality_df()
        feature_df, _ = prepare_feature_matrix(df)
        X_scaled, _ = standardize_features(feature_df)
        kmeans, labels, _ = run_kmeans(X_scaled, n_clusters=3, random_state=42)

        result = assign_cluster_labels(df, labels, kmeans, X_scaled)
        valid_labels = {"A", "B", "C"}
        assert set(result["cluster_label"].unique()).issubset(valid_labels)

    def test_every_city_has_cluster_label(self):
        """No city should have a null cluster label."""
        from src.clustering import (
            assign_cluster_labels, prepare_feature_matrix,
            run_kmeans, standardize_features,
        )
        df = make_synthetic_centrality_df()
        feature_df, _ = prepare_feature_matrix(df)
        X_scaled, _ = standardize_features(feature_df)
        kmeans, labels, _ = run_kmeans(X_scaled, n_clusters=3, random_state=42)

        result = assign_cluster_labels(df, labels, kmeans, X_scaled)
        assert result["cluster_label"].notna().all()

    def test_hub_cluster_a_has_highest_betweenness(self):
        """
        Cluster A (hubs) must have a higher mean betweenness than cluster C (peripheral).
        """
        from src.clustering import (
            assign_cluster_labels, prepare_feature_matrix,
            run_kmeans, standardize_features,
        )
        df = make_synthetic_centrality_df()
        feature_df, _ = prepare_feature_matrix(df)
        X_scaled, _ = standardize_features(feature_df)
        kmeans, labels, _ = run_kmeans(X_scaled, n_clusters=3, random_state=42)

        result = assign_cluster_labels(df, labels, kmeans, X_scaled)
        mean_bc_A = result[result["cluster_label"] == "A"]["betweenness_centrality"].mean()
        mean_bc_C = result[result["cluster_label"] == "C"]["betweenness_centrality"].mean()
        assert mean_bc_A > mean_bc_C, (
            f"Cluster A mean betweenness ({mean_bc_A:.4f}) should exceed "
            f"Cluster C ({mean_bc_C:.4f})"
        )

