"""app/routes/cities.py — City Explorer directory (/cities)"""
from flask import Blueprint, render_template, request
from app.services.data_loader import DataLoader

cities_bp = Blueprint("cities", __name__)

CLUSTER_LABELS = {
    "A": "High-Connectivity Hubs",
    "B": "Regional Connectors",
    "C": "Peripheral Cities",
}


@cities_bp.route("/cities")
def cities():
    all_cities = DataLoader.cities() or []
    is_ready = DataLoader.is_ready()

    # Search / filter
    query = request.args.get("q", "").strip().lower()
    cluster_filter = request.args.get("cluster", "").strip().upper()
    region_filter = request.args.get("region", "").strip()

    filtered = all_cities
    if query:
        filtered = [
            c for c in filtered
            if query in c.get("latin_name", "").lower()
            or query in c.get("modern_name", "").lower()
            or query in c.get("region", "").lower()
        ]
    if cluster_filter in ("A", "B", "C"):
        filtered = [c for c in filtered if c.get("cluster_label") == cluster_filter]
    if region_filter:
        filtered = [c for c in filtered if c.get("region", "") == region_filter]

    # Sort by betweenness_centrality descending
    filtered = sorted(filtered, key=lambda c: c.get("betweenness_centrality", 0), reverse=True)

    # Unique regions for filter dropdown
    regions = sorted({c.get("region", "") for c in all_cities if c.get("region")})

    return render_template(
        "cities.html",
        cities=filtered,
        all_cities=all_cities,
        is_ready=is_ready,
        query=query,
        cluster_filter=cluster_filter,
        region_filter=region_filter,
        regions=regions,
        cluster_labels=CLUSTER_LABELS,
        title="City Explorer",
    )

