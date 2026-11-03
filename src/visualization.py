"""
src/visualization.py
====================
Static Matplotlib maps, interactive Folium HTML map, and export helpers.

Outputs generated (all in data/exports/):
  - roman_roads_map.png         — 300 DPI static publication map
  - roman_roads_interactive.html — Standalone Folium interactive map
  - top10_cities.csv / .md      — (also written by network_analysis.py)
  - clustered_cities.geojson    — (also written by clustering.py)

References
----------
- Matplotlib: Hunter (2007). Computing in Science & Engineering, 9(3), 90–95.
- Folium: https://python-visualization.github.io/folium/
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import geopandas as gpd
    import pandas as pd

logger = logging.getLogger(__name__)

# Colourblind-accessible cluster palette (Okabe–Ito)
CLUSTER_COLOURS = {
    "A": "#E69F00",  # Orange   — Hub cities
    "B": "#56B4E9",  # Sky blue — Regional connectors
    "C": "#009E73",  # Green    — Peripheral cities
    "unknown": "#999999",
}

CLUSTER_LEGEND_LABELS = {
    "A": "Cluster A — High-Connectivity Hubs",
    "B": "Cluster B — Regional Connectors",
    "C": "Cluster C — Peripheral Cities",
}


# ---------------------------------------------------------------------------
# Static Matplotlib map
# ---------------------------------------------------------------------------


def create_static_map(
    clustered_df: "pd.DataFrame",
    roads_gdf: "gpd.GeoDataFrame | None",
    output_path: Path,
    dpi: int = 300,
    figsize: tuple = (14, 16),
) -> None:
    """
    Generate a publication-quality static map of Roman Italy.

    Features:
      - Road network (if roads_gdf provided) as thin grey lines.
      - City nodes sized by betweenness centrality (scaled 30–300 pt²).
      - City nodes coloured by K-Means cluster label.
      - City labels for high-betweenness cities.
      - Legend, scale annotation, data attribution footer.

    Parameters
    ----------
    clustered_df : pd.DataFrame
        Clustered cities with lon, lat, betweenness_centrality, cluster_label.
    roads_gdf : gpd.GeoDataFrame or None
        Italian road segments in WGS84 (EPSG:4326) for background layer.
        Pass None to omit road lines.
    output_path : Path
        Output file path (PNG recommended).
    dpi : int
        Export resolution. Default: 300.
    figsize : tuple
        Figure dimensions in inches. Default: (14, 16).
    """
    import matplotlib.patches as mpatches
    import matplotlib.pyplot as plt
    import numpy as np

    logger.info("Creating static publication map → %s (DPI=%d)...", output_path, dpi)

    fig, ax = plt.subplots(figsize=figsize, facecolor="#F5F0E8")
    ax.set_facecolor("#E8F4F8")  # Light blue background for sea

    # --- Draw road network ---
    if roads_gdf is not None and len(roads_gdf) > 0:
        try:
            roads_gdf.plot(
                ax=ax,
                color="#8B7355",
                linewidth=0.4,
                alpha=0.6,
                zorder=2,
                label="Roman roads (Itiner-e)",
            )
            logger.info("Roads plotted: %d segments.", len(roads_gdf))
        except Exception as e:
            logger.warning("Could not plot roads: %s", e)

    # --- Scale marker sizes by betweenness centrality ---
    bc = clustered_df["betweenness_centrality"].values
    bc_min, bc_max = bc.min(), bc.max()
    bc_range = bc_max - bc_min if bc_max > bc_min else 1.0
    # Scale to marker area 30–350 pt² (np.sqrt for visual radius scaling)
    marker_sizes = 30 + 320 * ((bc - bc_min) / bc_range) ** 0.7

    # --- Draw city markers by cluster ---
    for label in ["A", "B", "C"]:
        mask = clustered_df["cluster_label"] == label
        if not mask.any():
            continue
        subset = clustered_df[mask]
        sizes = marker_sizes[mask.values]
        colour = CLUSTER_COLOURS.get(label, "#999999")

        ax.scatter(
            subset["lon"], subset["lat"],
            s=sizes,
            c=colour,
            edgecolors="black",
            linewidths=0.5,
            alpha=0.88,
            zorder=5,
            label=CLUSTER_LEGEND_LABELS.get(label, label),
        )

    # --- Labels for top-15 cities by betweenness ---
    label_threshold = clustered_df["betweenness_centrality"].nlargest(15).min()
    for _, row in clustered_df.iterrows():
        if row["betweenness_centrality"] >= label_threshold:
            ax.annotate(
                row["latin_name"],
                xy=(row["lon"], row["lat"]),
                xytext=(4, 4),
                textcoords="offset points",
                fontsize=6.5,
                fontfamily="serif",
                color="#2C1810",
                zorder=6,
                bbox=dict(boxstyle="round,pad=0.15", fc="white", alpha=0.6, ec="none"),
            )

    # --- Map extent: Italy ---
    ax.set_xlim(6.5, 18.8)
    ax.set_ylim(36.4, 47.4)

    # --- Title and labels ---
    ax.set_title(
        "Roman Road Network — Italy\nCity Connectivity Analysis",
        fontsize=14, fontfamily="serif", fontweight="bold", pad=14, color="#2C1810",
    )
    ax.set_xlabel("Longitude (°E) · WGS84", fontsize=9, color="#555")
    ax.set_ylabel("Latitude (°N) · WGS84", fontsize=9, color="#555")

    # --- Legend ---
    legend_patches = [
        mpatches.Patch(color=CLUSTER_COLOURS[l], label=CLUSTER_LEGEND_LABELS[l])
        for l in ["A", "B", "C"]
    ]
    size_handles = [
        ax.scatter([], [], s=30, c="#888", edgecolors="black", lw=0.5, label="Low centrality"),
        ax.scatter([], [], s=150, c="#888", edgecolors="black", lw=0.5, label="Medium centrality"),
        ax.scatter([], [], s=330, c="#888", edgecolors="black", lw=0.5, label="High centrality"),
    ]
    legend = ax.legend(
        handles=legend_patches + size_handles,
        title="K-Means Cluster (k=3)\n& Node size = Betweenness Centrality",
        title_fontsize=8,
        fontsize=8,
        loc="lower left",
        framealpha=0.9,
        edgecolor="#888",
    )
    ax.add_artist(legend)

    # --- Attribution footer ---
    fig.text(
        0.5, 0.01,
        "Data: Itiner-e (de Soto et al., 2025, CC BY 4.0) · Pleiades (2025, CC BY 3.0 US)\n"
        "DH Lab Seminar · Autumn 2026",
        ha="center", fontsize=7, color="#777", style="italic",
    )

    # --- Grid ---
    ax.grid(True, linestyle="--", alpha=0.3, color="#999", zorder=1)
    ax.tick_params(labelsize=8)

    plt.tight_layout(rect=[0, 0.03, 1, 1])
    plt.savefig(output_path, dpi=dpi, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    logger.info("Static map saved: %s", output_path)


# ---------------------------------------------------------------------------
# Interactive Folium map
# ---------------------------------------------------------------------------


def create_folium_map(
    clustered_df: "pd.DataFrame",
    roads_gdf: "gpd.GeoDataFrame | None",
    output_path: Path,
    center_lat: float = 42.5,
    center_lon: float = 12.5,
    zoom: int = 6,
) -> None:
    """
    Generate an interactive standalone Folium HTML map.

    Features:
      - CartoDB Positron base tiles (clean, light background).
      - Road network as a GeoJSON overlay layer (if roads_gdf provided).
      - City CircleMarkers sized by betweenness centrality, coloured by cluster.
      - Rich popups: Latin name, modern name, Pleiades link, centrality scores,
        cluster label, region.
      - LayerControl: toggle roads/cities.
      - Legend as custom HTML control.

    Parameters
    ----------
    clustered_df : pd.DataFrame
        Clustered cities with all required columns.
    roads_gdf : gpd.GeoDataFrame or None
        Italian road segments in WGS84 (EPSG:4326). Pass None to omit.
    output_path : Path
        Output .html file path.
    """
    import folium
    import folium.plugins

    logger.info("Creating Folium interactive map → %s...", output_path)

    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=zoom,
        tiles="OpenStreetMap",
        attr=(
            "Map tiles &copy; OpenStreetMap contributors; "
            "Road data: Itiner-e (de Soto et al., 2025, CC BY 4.0); "
            "Settlements: Pleiades (2025, CC BY 3.0 US)"
        ),
    )

    # --- Road network layer ---
    if roads_gdf is not None and len(roads_gdf) > 0:
        try:
            road_layer = folium.FeatureGroup(name="Roman Roads (Itiner-e)", show=True)
            folium.GeoJson(
                roads_gdf.__geo_interface__,
                style_function=lambda f: {
                    "color": "#8B5E3C",
                    "weight": 1.2,
                    "opacity": 0.55,
                },
                tooltip=folium.GeoJsonTooltip(
                    fields=[c for c in ["road_name", "length_km"] if c in roads_gdf.columns],
                    aliases=["Road Name", "Length (km)"],
                    sticky=False,
                ),
            ).add_to(road_layer)
            road_layer.add_to(m)
            logger.info("Road layer added to Folium map: %d segments.", len(roads_gdf))
        except Exception as e:
            logger.warning("Could not add road layer to Folium map: %s", e)

    # --- City markers by cluster ---
    bc = clustered_df["betweenness_centrality"].values
    bc_min, bc_max = bc.min(), bc.max()
    bc_range = bc_max - bc_min if bc_max > bc_min else 1.0

    for label in ["A", "B", "C"]:
        cluster_layer = folium.FeatureGroup(
            name=f"Cluster {label} — {CLUSTER_LEGEND_LABELS.get(label, label)}",
            show=True,
        )
        colour = CLUSTER_COLOURS.get(label, "#999999")
        mask = clustered_df["cluster_label"] == label
        subset = clustered_df[mask]

        for _, row in subset.iterrows():
            bc_val = float(row["betweenness_centrality"])
            # Radius: 4–18 px
            radius = 4 + 14 * ((bc_val - bc_min) / bc_range) ** 0.6

            pleiades_url = f"https://pleiades.stoa.org/places/{int(row['pleiades_id'])}"

            popup_html = f"""
            <div style="font-family:serif; min-width:220px;">
              <h4 style="margin:4px 0; color:#5C3317;">{row['latin_name']}</h4>
              <p style="margin:2px 0; font-size:12px; color:#555;">{row['modern_name']}</p>
              <hr style="margin:6px 0; border-color:#ddd;">
              <table style="font-size:11px; width:100%;">
                <tr><td><b>Region:</b></td><td>{row['region']}</td></tr>
                <tr><td><b>Cluster:</b></td><td>{label} — {CLUSTER_LEGEND_LABELS.get(label,'')}</td></tr>
                <tr><td><b>Degree centrality:</b></td><td>{row['degree_centrality']:.4f} (rank #{row.get('degree_rank','?')})</td></tr>
                <tr><td><b>Betweenness:</b></td><td>{row['betweenness_centrality']:.4f} (rank #{row.get('betweenness_rank','?')})</td></tr>
                <tr><td><b>Betweenness (km-weighted):</b></td><td>{row.get('betweenness_centrality_weighted',0):.4f}</td></tr>
                <tr><td><b>Direct connections:</b></td><td>{int(row['degree'])}</td></tr>
              </table>
              <p style="margin:6px 0 2px; font-size:10px;">
                <a href="{pleiades_url}" target="_blank">Pleiades #{int(row['pleiades_id'])}</a>
              </p>
            </div>"""

            folium.CircleMarker(
                location=[row["lat"], row["lon"]],
                radius=radius,
                color="black",
                weight=0.6,
                fill=True,
                fill_color=colour,
                fill_opacity=0.85,
                popup=folium.Popup(popup_html, max_width=280),
                tooltip=f"{row['latin_name']} ({row['modern_name']}) — Cluster {label}",
            ).add_to(cluster_layer)

        cluster_layer.add_to(m)

    # --- Layer control ---
    folium.LayerControl(collapsed=False).add_to(m)

    # --- Custom legend ---
    legend_html = """
    <div style="position:fixed; bottom:30px; left:30px; z-index:9999;
                background:#fff; padding:12px 16px; border-radius:8px;
                border:1px solid #ccc; font-family:serif; font-size:12px;
                box-shadow: 2px 2px 6px rgba(0,0,0,0.2);">
      <b style="font-size:13px;">K-Means Clusters (k=3)</b><br>
      <small style="color:#666;">Node size ∝ Betweenness Centrality</small><br><br>
      <span style="background:#E69F00;width:12px;height:12px;border-radius:50%;display:inline-block;border:1px solid #333;"></span>
        Cluster A — High-Connectivity Hubs<br>
      <span style="background:#56B4E9;width:12px;height:12px;border-radius:50%;display:inline-block;border:1px solid #333;"></span>
        Cluster B — Regional Connectors<br>
      <span style="background:#009E73;width:12px;height:12px;border-radius:50%;display:inline-block;border:1px solid #333;"></span>
        Cluster C — Peripheral Cities<br><br>
      <small style="color:#888;">Road data: Itiner-e (CC BY 4.0)<br>Settlements: Pleiades (CC BY 3.0 US)</small>
    </div>"""
    m.get_root().html.add_child(folium.Element(legend_html))

    m.save(str(output_path))
    logger.info("Folium interactive map saved: %s", output_path)


# ---------------------------------------------------------------------------
# Centrality bar chart (Matplotlib, for static export)
# ---------------------------------------------------------------------------


def create_centrality_chart(
    centrality_df: "pd.DataFrame",
    output_path: Path,
    metric: str = "betweenness_centrality",
    top_n: int = 20,
    figsize: tuple = (12, 7),
) -> None:
    """
    Create a horizontal bar chart of top cities by centrality metric.

    Parameters
    ----------
    centrality_df : pd.DataFrame
        Centrality results (may include cluster_label column).
    output_path : Path
        Output PNG path.
    metric : str
        Column to rank by.
    top_n : int
        Number of top cities to display.
    """
    import matplotlib.pyplot as plt

    df = centrality_df.nlargest(top_n, metric).copy()
    df = df.sort_values(metric, ascending=True)

    colours = [CLUSTER_COLOURS.get(row.get("cluster_label", "unknown"), "#999")
               for _, row in df.iterrows()]

    fig, ax = plt.subplots(figsize=figsize, facecolor="white")
    bars = ax.barh(df["latin_name"], df[metric], color=colours, edgecolor="black", linewidth=0.4)

    ax.set_xlabel(
        metric.replace("_", " ").title() + " (normalized 0–1)",
        fontsize=10,
    )
    ax.set_title(
        f"Top {top_n} Roman Cities by {metric.replace('_', ' ').title()}\n(Roman Italy, Itiner-e dataset)",
        fontsize=12, fontfamily="serif", fontweight="bold",
    )
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    ax.tick_params(labelsize=9)

    # Legend patches
    import matplotlib.patches as mpatches
    patches = [mpatches.Patch(color=CLUSTER_COLOURS[l], label=CLUSTER_LEGEND_LABELS[l])
               for l in ["A", "B", "C"] if l in CLUSTER_COLOURS]
    ax.legend(handles=patches, fontsize=8, loc="lower right")

    fig.text(0.5, -0.02,
             "Data: Itiner-e (de Soto et al., 2025) · Pleiades (2025) · DH Lab Seminar 2026",
             ha="center", fontsize=7, color="#888", style="italic")

    plt.tight_layout()
    plt.savefig(output_path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    logger.info("Centrality bar chart saved: %s", output_path)

