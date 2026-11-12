"""app/routes/main.py — Overview page (/) and exports file server"""
from flask import Blueprint, current_app, render_template, send_from_directory, abort
from app.services.data_loader import DataLoader

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    stats = DataLoader.summary_stats()
    top10 = DataLoader.top10() or []
    is_ready = DataLoader.is_ready()
    return render_template(
        "index.html",
        stats=stats,
        top10=top10,
        is_ready=is_ready,
        title="Overview",
    )


@main_bp.route("/exports/<path:filename>")
@main_bp.route("/data/exports/<path:filename>")
def export_file(filename: str):
    """Serve pre-computed analytical export artifacts (300 DPI map, GeoJSON, CSVs)."""
    exports_dir = current_app.config.get("EXPORTS_DIR")
    if not exports_dir or not exports_dir.exists():
        abort(404)
    return send_from_directory(exports_dir, filename)

