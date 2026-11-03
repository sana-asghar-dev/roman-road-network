# Architecture — Roman Road Network Analysis
## AI-Assisted Analysis of the Roman Road Network in Italy
**DH Lab Seminar · Programming Projects · Autumn 2026**

---

## 1. System Overview

This project implements a reproducible Python analytical pipeline and research-oriented web application that analyses the connectivity of 45 historically significant Roman cities in Italy using historical Roman road data.

The system is deliberately split into two distinct layers:

| Layer | Purpose | Directory |
|-------|---------|-----------|
| **Research Pipeline** | Deterministic data processing, network analysis, ML clustering, static output generation | `src/` + `scripts/` |
| **Web Dashboard** | Interactive exploration of pipeline results | `app/` |

The web layer **reads only from** `data/processed/` and `data/exports/` — it never re-runs analytical computations at request time.

---

## 2. Repository Structure

```text
roman-road-network/
├── app/                        # Flask web dashboard (visualization layer only)
│   ├── __init__.py             # Application factory (create_app)
│   ├── config.py               # Flask configuration (debug, secret key, data paths)
│   ├── routes/
│   │   ├── main.py             # GET /          — Overview & Top-10 summary
│   │   ├── map.py              # GET /map       — Interactive Folium map
│   │   ├── analysis.py         # GET /analysis  — Plotly centrality charts
│   │   ├── clustering.py       # GET /clustering — K-Means scatter & profiles
│   │   └── cities.py           # GET /cities    — Searchable city directory
│   ├── services/
│   │   └── data_loader.py      # Reads processed CSVs/GeoJSON; caches in memory
│   ├── templates/              # Jinja2 HTML templates (Bootstrap 5)
│   │   ├── base.html
│   │   ├── index.html
│   │   ├── map.html
│   │   ├── analysis.html
│   │   ├── clustering.html
│   │   ├── cities.html
│   │   └── methodology.html
│   └── static/
│       ├── css/                # Custom academic CSS overrides
│       ├── js/                 # Minimal vanilla JS (search filter)
│       └── img/                # Logo / hero images
│
├── src/                        # Pure research pipeline (no Flask)
│   ├── __init__.py
│   ├── config.py               # CRS constants, paths, ML parameters
│   ├── cities_catalog.py       # Canonical 45-city dataset + validation helpers
│   ├── ingestion.py            # Pleiades & Itiner-e loading, schema checks
│   ├── gis_processing.py       # CRS projection, geometry cleaning, snapping
│   ├── network_analysis.py     # NetworkX graph construction + centralities
│   ├── clustering.py           # StandardScaler + KMeans + Silhouette evaluation
│   └── visualization.py        # Matplotlib static maps, Folium HTML, CSV/MD exports
│
├── data/
│   ├── raw/                    # Original source files — NEVER modified
│   ├── interim/                # Projected, filtered, and snapped intermediate data
│   ├── processed/              # Final 45-city graph nodes + edges (CSV, GeoJSON)
│   └── exports/                # Publication outputs (PNG maps, Folium HTML, CSVs)
│
├── scripts/
│   └── run_pipeline.py         # Single CLI entry point for the full 5-stage pipeline
│
├── tests/
│   ├── test_ingestion.py
│   ├── test_gis_topology.py
│   ├── test_network_metrics.py
│   ├── test_clustering.py
│   └── test_flask_routes.py
│
├── docs/
│   ├── ARCHITECTURE.md         # ← this file
│   ├── DATA_SOURCES.md
│   ├── METHODOLOGY.md
│   ├── DEVELOPMENT_LOG.md
│   ├── RESEARCH_LIMITATIONS.md
│   └── PROJECT_REPORT.md
│
├── notebooks/                  # Optional exploratory Jupyter notebooks
├── .env.example
├── .gitignore
├── requirements.txt
├── README.md
└── run.py                      # Flask application entry point
```

---

## 3. Data Flow Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                     RESEARCH PIPELINE (src/)                    │
│                                                                 │
│  Stage 1: Ingestion                                             │
│  ┌──────────────┐    ┌──────────────────────┐                  │
│  │ cities_      │    │ ingestion.py          │                  │
│  │ catalog.py   │    │ - Load Pleiades CSV   │                  │
│  │ (45 cities)  │    │ - Load Itiner-e GeoJSON│                 │
│  └──────┬───────┘    └───────────┬──────────┘                  │
│         │                        │                              │
│  Stage 2: GIS Processing (gis_processing.py)                   │
│         │                        │                              │
│         ▼                        ▼                              │
│  ┌────────────────────────────────────┐                         │
│  │ - Reproject to EPSG:32632          │                         │
│  │ - Filter roads to Italy bbox       │                         │
│  │ - Clean/snap road endpoints (250m) │                         │
│  │ - Snap cities to road network      │                         │
│  │   (threshold: 10 km, warn >5 km)   │                         │
│  └─────────────────┬──────────────────┘                         │
│                    │  data/interim/                             │
│  Stage 3: Network Analysis (network_analysis.py)               │
│                    ▼                                            │
│  ┌────────────────────────────────────┐                         │
│  │ Stage A: Road topology graph        │                         │
│  │ Stage B: 45-node city-to-city graph │                         │
│  │ - Degree Centrality                 │                         │
│  │ - Betweenness Centrality (± weight) │                         │
│  └─────────────────┬──────────────────┘                         │
│                    │  data/processed/                           │
│  Stage 4: Clustering (clustering.py)                            │
│                    ▼                                            │
│  ┌────────────────────────────────────┐                         │
│  │ - StandardScaler                   │                         │
│  │ - KMeans(k=3, random_state=42)     │                         │
│  │ - Silhouette evaluation (k=2–5)    │                         │
│  └─────────────────┬──────────────────┘                         │
│                    │                                            │
│  Stage 5: Visualization (visualization.py)                      │
│                    ▼                                            │
│  ┌────────────────────────────────────┐                         │
│  │ - Matplotlib static map (PNG)      │                         │
│  │ - Folium interactive HTML          │                         │
│  │ - Top-10 CSV + Markdown table      │                         │
│  │ - Full results CSV + GeoJSON       │  data/exports/          │
│  └────────────────────────────────────┘                         │
└─────────────────────────────────────────────────────────────────┘
                              │
                    data/processed/ + data/exports/
                              │
┌─────────────────────────────▼───────────────────────────────────┐
│                    FLASK WEB DASHBOARD (app/)                   │
│                                                                 │
│  data_loader.py reads processed outputs (one-time at startup)  │
│                                                                 │
│  Routes:                                                        │
│  GET /            → Overview + Top-10 table                    │
│  GET /map         → Embedded Folium map + road layer           │
│  GET /analysis    → Plotly degree & betweenness charts         │
│  GET /clustering  → Plotly scatter + cluster profiles          │
│  GET /cities      → Searchable city directory                  │
│  GET /methodology → Academic methodology + citations           │
└─────────────────────────────────────────────────────────────────┘
```

---

## 4. Key Design Decisions

### 4.1 CRS Strategy
All distance-dependent operations use **EPSG:32632** (UTM Zone 32N), which provides:
- Metric units (metres) for accurate distance and area calculations.
- Minimal distortion for mainland Italy (6°E–18°E, 36°N–47°N).
- Wide support across GeoPandas, PyProj, and QGIS.

Source coordinates (Pleiades, Itiner-e) are stored and exported in **EPSG:4326** (WGS84).

### 4.2 Two-Stage Graph Construction
The pipeline builds **two distinct graphs**:
1. **Road Topology Graph** — all snapped road segment nodes/edges; used purely for shortest-path routing.
2. **City-to-City Graph (45 nodes)** — derived from the road topology by computing shortest paths between city-pairs, retaining only edges where no other selected city interrupts the path.

This prevents spurious connections from simple Euclidean proximity.

### 4.3 Separation of Pipeline and Web
The Flask application is a **pure visualization layer**. It:
- Reads pre-computed CSV and GeoJSON files at startup via `data_loader.py`.
- Caches data in memory for the duration of the server process.
- Never re-runs analytical code during HTTP requests.

This ensures the web dashboard remains fast, reproducible, and independent of runtime environment differences.

### 4.4 Reproducibility
- All random operations use `random_state=42`.
- Pinned `requirements.txt` with exact package versions.
- All spatial operations documented with tolerances and CRS.
- `scripts/run_pipeline.py` is the single entry point reproducing all results.

---

## 5. Module Responsibilities

| Module | Responsibility | Inputs | Outputs |
|--------|---------------|--------|---------|
| `src/config.py` | Constants: paths, CRS, ML params | — | imported everywhere |
| `src/cities_catalog.py` | 45-city dataset, validation | — | `pd.DataFrame`, dicts |
| `src/ingestion.py` | Load & validate Pleiades + Itiner-e | `data/raw/` | `GeoDataFrame` |
| `src/gis_processing.py` | Project, clean, snap, filter | `GeoDataFrame` | snapped GDFs in `data/interim/` |
| `src/network_analysis.py` | Build graph, compute centralities | snapped GDFs | NetworkX graph, centrality CSV |
| `src/clustering.py` | Scale features, cluster, evaluate | centrality CSV | cluster assignments CSV |
| `src/visualization.py` | Static maps, Folium, CSV/MD exports | processed CSVs | `data/exports/` artifacts |
| `scripts/run_pipeline.py` | Orchestrates all 5 stages | CLI args | all outputs |
| `app/services/data_loader.py` | Load processed results for Flask | `data/processed/`, `data/exports/` | in-memory DataFrames |

---

## 6. Testing Strategy

Tests are organized by pipeline stage:

| Test File | Stage | Key Assertions |
|-----------|-------|---------------|
| `test_ingestion.py` | Stage 1 | Schema fields present, coordinate bounds valid, no nulls in key cols |
| `test_gis_topology.py` | Stage 2 | CRS reprojection correct, snapping within tolerance, geometry validity |
| `test_network_metrics.py` | Stage 3 | Graph connected, centrality sums correct on toy graph, degree/betweenness range [0,1] |
| `test_clustering.py` | Stage 4 | 3 clusters produced, `random_state=42` reproducibility, silhouette computed |
| `test_flask_routes.py` | Stage 6 | All routes return HTTP 200, key HTML elements present |

Run with: `pytest tests/ -v --tb=short`

---

## 7. Academic Reproducibility Checklist

- [ ] All datasets documented in `docs/DATA_SOURCES.md` with version, URL, licence, access date.
- [ ] All spatial transformations documented in `docs/METHODOLOGY.md`.
- [ ] `random_state=42` applied to all stochastic operations.
- [ ] `requirements.txt` pinned to exact versions.
- [ ] `scripts/run_pipeline.py` produces identical outputs on repeated runs.
- [ ] No hardcoded absolute paths (all paths via `src/config.py`).
- [ ] All figures include scale bars, north arrows, legends, and data source attributions.

