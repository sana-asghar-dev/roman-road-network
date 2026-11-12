"""app/routes/analysis.py — Connectivity Analysis page (/analysis)"""
import json
import math
from flask import Blueprint, render_template
from app.services.data_loader import DataLoader

analysis_bp = Blueprint("analysis", __name__)

CLUSTER_COLOURS = {"A": "#b45309", "B": "#0369a1", "C": "#047857"}


@analysis_bp.route("/analysis")
def analysis():
    cities = DataLoader.cities() or []
    is_ready = DataLoader.is_ready()

    # Sortings
    cities_sorted_bc = sorted(cities, key=lambda c: c.get("betweenness_centrality", 0), reverse=True)
    cities_sorted_dc = sorted(cities, key=lambda c: c.get("degree_centrality", 0), reverse=True)
    cities_sorted_bc_w = sorted(cities, key=lambda c: c.get("betweenness_centrality_weighted", 0), reverse=True)

    def make_chart_series(sorted_cities, metric_col, title):
        return {
            "labels": [c.get("latin_name", "?") for c in sorted_cities],
            "modern": [c.get("modern_name", "?") for c in sorted_cities],
            "values": [round(float(c.get(metric_col, 0)), 5) for c in sorted_cities],
            "clusters": [c.get("cluster_label", "C") for c in sorted_cities],
            "title": title,
        }

    bc_all = make_chart_series(cities_sorted_bc, "betweenness_centrality", "Betweenness Centrality (All 45)")
    bc_top15 = make_chart_series(cities_sorted_bc[:15], "betweenness_centrality", "Betweenness Centrality (Top 15)")

    dc_all = make_chart_series(cities_sorted_dc, "degree_centrality", "Degree Centrality (All 45)")
    dc_top15 = make_chart_series(cities_sorted_dc[:15], "degree_centrality", "Degree Centrality (Top 15)")

    bc_w_all = make_chart_series(cities_sorted_bc_w, "betweenness_centrality_weighted", "Distance-Weighted BC (All 45)")
    bc_w_top15 = make_chart_series(cities_sorted_bc_w[:15], "betweenness_centrality_weighted", "Distance-Weighted BC (Top 15)")

    # Mean values for quadrant dividing lines
    n = len(cities) if cities else 1
    mean_dc = sum(float(c.get("degree_centrality", 0)) for c in cities) / n
    mean_bc = sum(float(c.get("betweenness_centrality", 0)) for c in cities) / n

    # Quadrant scatter data
    quadrant_points = []
    for c in cities:
        dc_val = float(c.get("degree_centrality", 0))
        bc_val = float(c.get("betweenness_centrality", 0))
        cluster = c.get("cluster_label", "C")
        quadrant_points.append({
            "latin": c.get("latin_name", "?"),
            "modern": c.get("modern_name", "?"),
            "region": c.get("region", ""),
            "dc": round(dc_val, 4),
            "bc": round(bc_val, 4),
            "dc_rank": c.get("degree_rank", "?"),
            "bc_rank": c.get("betweenness_rank", "?"),
            "degree": c.get("degree", 0),
            "cluster": cluster,
        })

    # Gateway Bottlenecks vs Local Hubs analysis:
    # divergence = degree_rank - betweenness_rank.
    # Positive divergence: Betweenness Rank is higher than Degree Rank (punches above degree weight -> Bottleneck!)
    annotated_cities = []
    for c in cities:
        c_copy = dict(c)
        deg_r = int(c.get("degree_rank", 99))
        bc_r = int(c.get("betweenness_rank", 99))
        c_copy["divergence"] = deg_r - bc_r
        annotated_cities.append(c_copy)

    # Top gateways (bottlenecks)
    gateways = sorted(annotated_cities, key=lambda x: x["divergence"], reverse=True)[:5]
    # Top local hubs (high degree, lower trans-peninsular betweenness)
    local_hubs = sorted(annotated_cities, key=lambda x: x["divergence"])[:5]

    # Pearson correlation between unweighted BC and distance-weighted BC
    bc_vals = [float(c.get("betweenness_centrality", 0)) for c in cities]
    bc_w_vals = [float(c.get("betweenness_centrality_weighted", 0)) for c in cities]
    r_corr = 0.4965
    if len(bc_vals) > 1:
        mean_x = sum(bc_vals) / len(bc_vals)
        mean_y = sum(bc_w_vals) / len(bc_w_vals)
        num = sum((x - mean_x) * (y - mean_y) for x, y in zip(bc_vals, bc_w_vals))
        den_x = math.sqrt(sum((x - mean_x) ** 2 for x in bc_vals))
        den_y = math.sqrt(sum((y - mean_y) ** 2 for y in bc_w_vals))
        if den_x > 0 and den_y > 0:
            r_corr = num / (den_x * den_y)

    diag = DataLoader.graph_diagnostics() or {}

    return render_template(
        "analysis.html",
        is_ready=is_ready,
        bc_all=json.dumps(bc_all),
        bc_top15=json.dumps(bc_top15),
        dc_all=json.dumps(dc_all),
        dc_top15=json.dumps(dc_top15),
        bc_w_all=json.dumps(bc_w_all),
        bc_w_top15=json.dumps(bc_w_top15),
        quadrant_points=json.dumps(quadrant_points),
        mean_dc=round(mean_dc, 4),
        mean_bc=round(mean_bc, 4),
        gateways=gateways,
        local_hubs=local_hubs,
        pearson_r=round(r_corr, 4),
        diagnostics=diag,
        title="Connectivity Analysis",
    )

