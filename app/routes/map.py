"""app/routes/map.py — Interactive Folium map page (/map)"""
from pathlib import Path
from flask import Blueprint, Response, render_template
from app.services.data_loader import DataLoader

map_bp = Blueprint("map", __name__)


@map_bp.route("/map")
def map_view():
    folium_path: Path | None = DataLoader.folium_html_path()
    has_map = bool(folium_path and folium_path.exists())
    is_ready = DataLoader.is_ready()
    cities = DataLoader.cities() or []
    cities_sorted = sorted(cities, key=lambda c: c.get("latin_name", ""))
    return render_template(
        "map.html",
        has_map=has_map,
        is_ready=is_ready,
        cities=cities_sorted,
        title="Interactive Roman Italy Map",
    )


@map_bp.route("/map/embed")
def map_embed():
    """Serves the standalone Folium HTML inside an isolated iframe to prevent CSS bleeding."""
    folium_path: Path | None = DataLoader.folium_html_path()
    if folium_path and folium_path.exists():
        html_content = folium_path.read_text(encoding="utf-8")
        return Response(html_content, mimetype="text/html")
    return Response(
        "<div style='font-family:sans-serif;padding:3rem;text-align:center;color:#6b7280;'>"
        "<p>Interactive map output not found. Please run the analytical pipeline.</p>"
        "</div>",
        mimetype="text/html",
    )


