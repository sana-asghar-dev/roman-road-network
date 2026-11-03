"""app/routes/clustering.py — K-Means Clustering page (/clustering)"""
import json
from flask import Blueprint, render_template
from app.services.data_loader import DataLoader

clustering_bp = Blueprint("clustering", __name__)

CLUSTER_COLOURS = {"A": "#E69F00", "B": "#56B4E9", "C": "#009E73"}
CLUSTER_LABELS = {
    "A": "High-Connectivity Hub Cities",
    "B": "Intermediate / Regional Connector Cities",
    "C": "Lower-Connectivity / Peripheral Cities",
}


@clustering_bp.route("/clustering")
def clustering():
    cities = DataLoader.cities() or []
    cluster_profiles = DataLoader.cluster_profiles() or []
    kmeans_eval = DataLoader.kmeans_eval() or []
    is_ready = DataLoader.is_ready()

    # Scatter plot data: degree_centrality vs betweenness_centrality coloured by cluster
    scatter_traces = []
    for label in ["A", "B", "C"]:
        subset = [c for c in cities if c.get("cluster_label") == label]
        scatter_traces.append({
            "name": f"Cluster {label} — {CLUSTER_LABELS.get(label, '')}",
            "x": [round(c.get("degree_centrality", 0), 5) for c in subset],
            "y": [round(c.get("betweenness_centrality", 0), 5) for c in subset],
            "text": [c.get("latin_name", "?") for c in subset],
            "colour": CLUSTER_COLOURS.get(label, "#999"),
        })

    # Silhouette bar chart data
    sil_labels = [str(row.get("k", "")) for row in kmeans_eval]
    sil_values = [row.get("silhouette_score", 0) for row in kmeans_eval]
    inertia_values = [row.get("inertia", 0) for row in kmeans_eval]

    return render_template(
        "clustering.html",
        is_ready=is_ready,
        scatter_traces=json.dumps(scatter_traces),
        sil_labels=json.dumps(sil_labels),
        sil_values=json.dumps(sil_values),
        inertia_values=json.dumps(inertia_values),
        cluster_profiles=cluster_profiles,
        cluster_labels=CLUSTER_LABELS,
        title="Machine Learning Clusters",
    )

