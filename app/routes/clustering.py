"""app/routes/clustering.py — K-Means Clustering page (/clustering)"""
import json
from flask import Blueprint, render_template
from app.services.data_loader import DataLoader

clustering_bp = Blueprint("clustering", __name__)

CLUSTER_COLOURS = {"A": "#b45309", "B": "#0369a1", "C": "#047857"}
CLUSTER_LABELS = {
    "A": "Macro-Hub Cities",
    "B": "Regional Connectors",
    "C": "Peripheral & Maritime Termini",
}


@clustering_bp.route("/clustering")
def clustering():
    cities = DataLoader.cities() or []
    cluster_profiles = DataLoader.cluster_profiles() or []
    kmeans_eval = DataLoader.kmeans_eval() or []
    is_ready = DataLoader.is_ready()

    # Scatter plot traces by cluster with full hover text
    scatter_traces = []
    cities_by_cluster = {"A": [], "B": [], "C": []}

    for label in ["A", "B", "C"]:
        subset = [c for c in cities if c.get("cluster_label") == label]
        cities_by_cluster[label] = sorted(subset, key=lambda x: x.get("betweenness_centrality", 0), reverse=True)
        scatter_traces.append({
            "name": f"Cluster {label}: {CLUSTER_LABELS.get(label, '')}",
            "x": [round(float(c.get("degree_centrality", 0)), 5) for c in subset],
            "y": [round(float(c.get("betweenness_centrality", 0)), 5) for c in subset],
            "text": [c.get("latin_name", "?") for c in subset],
            "modern": [c.get("modern_name", "?") for c in subset],
            "region": [c.get("region", "") for c in subset],
            "degree": [c.get("degree", 0) for c in subset],
            "colour": CLUSTER_COLOURS.get(label, "#999"),
        })

    # Centroid trace
    centroids = []
    for prof in cluster_profiles:
        lbl = prof.get("cluster_label", "")
        if lbl in ["A", "B", "C"]:
            centroids.append({
                "cluster": lbl,
                "label": f"★ Centroid {lbl} ({CLUSTER_LABELS.get(lbl, '')})",
                "x": round(float(prof.get("mean_degree", 0)), 5),
                "y": round(float(prof.get("mean_betweenness", 0)), 5),
                "colour": CLUSTER_COLOURS.get(lbl, "#111"),
            })

    # Port cities for DH Paradox card
    port_ids = [423025, 432810, 442523, 462461, 413005]  # Ostia, Puteoli, Brundisium, Rhegium, Ancona
    port_cities = [c for c in cities if int(c.get("pleiades_id", 0)) in port_ids]

    # Evaluation metrics for k in [2, 3, 4, 5]
    sil_labels = [str(row.get("k", "")) for row in kmeans_eval]
    sil_values = [round(float(row.get("silhouette_score", 0)), 4) for row in kmeans_eval]
    inertia_values = [round(float(row.get("inertia", 0)), 2) for row in kmeans_eval]

    return render_template(
        "clustering.html",
        is_ready=is_ready,
        scatter_traces=json.dumps(scatter_traces),
        centroids=json.dumps(centroids),
        sil_labels=json.dumps(sil_labels),
        sil_values=json.dumps(sil_values),
        inertia_values=json.dumps(inertia_values),
        cluster_profiles=cluster_profiles,
        cluster_labels=CLUSTER_LABELS,
        cities_by_cluster=cities_by_cluster,
        port_cities=port_cities,
        title="Machine Learning Clusters",
    )

