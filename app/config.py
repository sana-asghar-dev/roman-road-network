"""
app/config.py
=============
Flask configuration classes for the Roman Road Network dashboard.
"""
from __future__ import annotations

import os
from pathlib import Path

# Project root (two levels up from app/config.py)
_PROJECT_ROOT = Path(__file__).resolve().parent.parent


class BaseConfig:
    SECRET_KEY = os.environ.get("SECRET_KEY", "roman-roads-dev-key-change-in-prod")
    DEBUG = False
    TESTING = False

    # Data paths (pipeline outputs consumed by the web layer)
    PROCESSED_DIR = _PROJECT_ROOT / "data" / "processed"
    EXPORTS_DIR = _PROJECT_ROOT / "data" / "exports"

    # Project metadata
    PROJECT_TITLE = "AI-Assisted Analysis of the Roman Road Network"
    PROJECT_SUBTITLE = "Identifying and Grouping the Most Connected Cities in Roman Italy"
    SEMINAR = "DH Lab Seminar · Programming Projects · Autumn 2026"


class DevelopmentConfig(BaseConfig):
    DEBUG = True


class ProductionConfig(BaseConfig):
    DEBUG = False


class TestingConfig(BaseConfig):
    TESTING = True
    DEBUG = True
    # Use a temporary directory for test data
    WTF_CSRF_ENABLED = False

