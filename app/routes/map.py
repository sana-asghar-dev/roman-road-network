"""app/routes/map.py — Interactive Folium map page (/map)"""
from pathlib import Path
from flask import Blueprint, render_template
from app.services.data_loader import DataLoader

map_bp = Blueprint("map", __name__)


@map_bp.route("/map")
def map_view():
    folium_path: Path | None = DataLoader.folium_html_path()
    folium_html = None
    if folium_path and folium_path.exists():
        folium_html = folium_path.read_text(encoding="utf-8")
    is_ready = DataLoader.is_ready()
    return render_template(
        "map.html",
        folium_html=folium_html,
        is_ready=is_ready,
        title="Interactive Roman Italy Map",
    )

