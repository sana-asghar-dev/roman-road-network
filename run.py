#!/usr/bin/env python3
"""
run.py
======
Entry point for running the Roman Road Network Analysis Flask Dashboard.

Usage
-----
    python run.py
    # or with custom port/host:
    PORT=5000 python run.py
"""
import os
import sys
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app import create_app

app = create_app(os.environ.get("FLASK_CONFIG", "app.config.DevelopmentConfig"))

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "1") == "1"
    print(f" * Starting Roman Road Network Dashboard on http://127.0.0.1:{port}")
    app.run(host="127.0.0.1", port=port, debug=debug)

