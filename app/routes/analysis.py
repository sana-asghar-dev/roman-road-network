"""app/routes/analysis.py — Connectivity Analysis page (/analysis)"""
import json
from flask import Blueprint, render_template
from app.services.data_loader import DataLoader

analysis_bp = Blueprint("analysis", __name__)

CLUSTER_COLOURS = {"A": "#E69F00", "B": "#56B4E9", "C": "#009E73"}


@analysis_bp.route("/analysis")
def analysis():
    cities = DataLoader.cities() or []
    is_ready = DataLoader.is_ready()

    # Sort by betweenness_centrality for bar charts
    cities_sorted_bc = sorted(cities, key=lambda c: c.get("betweenness_centrality", 0), reverse=True)
    cities_sorted_dc = sorted(cities, key=lambda c: c.get("degree_centrality", 0), reverse=True)

    def make_bar_chart_data(sorted_cities, metric_col, title, colour_col="cluster_label"):
        labels = [c.get("latin_name", "?") for c in sorted_cities]
        values = [round(c.get(metric_col, 0), 5) for c in sorted_cities]
        colours = [CLUSTER_COLOURS.get(c.get(colour_col, ""), "#999") for c in sorted_cities]
        return {"labels": labels, "values": values, "colours": colours, "title": title}

    bc_chart = make_bar_chart_data(cities_sorted_bc, "betweenness_centrality",
                                   "Betweenness Centrality (Unweighted)")
    dc_chart = make_bar_chart_data(cities_sorted_dc, "degree_centrality",
                                   "Degree Centrality")
    bc_w_chart = make_bar_chart_data(
        sorted(cities, key=lambda c: c.get("betweenness_centrality_weighted", 0), reverse=True),
        "betweenness_centrality_weighted",
        "Betweenness Centrality (Distance-Weighted)",
    )

    diag = DataLoader.graph_diagnostics() or {}

    return render_template(
        "analysis.html",
        is_ready=is_ready,
        bc_chart=json.dumps(bc_chart),
        dc_chart=json.dumps(dc_chart),
        bc_w_chart=json.dumps(bc_w_chart),
        diagnostics=diag,
        title="Connectivity Analysis",
    )

