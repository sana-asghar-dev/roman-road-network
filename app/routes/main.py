"""app/routes/main.py — Overview page (/)"""
from flask import Blueprint, current_app, render_template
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

