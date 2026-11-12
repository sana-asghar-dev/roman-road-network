# Roman Road Network Analysis
## AI-Assisted Analysis of the Roman Road Network: Identifying and Grouping the Most Connected Cities in Roman Italy

**DH Lab Seminar · Programming Projects · Autumn 2026**  
**Scope:** Roman Italy, 45 historically significant cities

---

## Project Overview

This project implements a reproducible Python analytical pipeline and research-oriented web application analysing the connectivity of 45 historically significant Roman cities in Italy using the **Itiner-e** high-resolution Roman roads dataset.

The system:
1. Identifies 45 historically defensible Roman cities across Augustan Regions I–XI.
2. Processes Itiner-e road geometries and Pleiades settlement data.
3. Constructs a spatial City-to-City NetworkX graph.
4. Calculates Degree and Betweenness Centrality.
5. Applies K-means clustering (k=3) to group cities by connectivity profile.
6. Generates publication-ready maps, ranked tables, and an interactive Flask web dashboard.

> **Digital Humanities Principle:** This project uses computational methods as exploratory tools to surface patterns in historical data. Network centrality measures describe connectivity within the dataset — they do not automatically represent historical importance.

---

## Repository Structure

```
roman-road-network/
├── src/                    # Research pipeline (pure Python, no Flask)
├── app/                    # Flask web dashboard (reads pipeline outputs)
├── data/raw/               # Original downloaded datasets (not committed)
├── data/interim/           # Intermediate projected/filtered data
├── data/processed/         # Final node/edge tables and centrality results
├── data/exports/           # Publication outputs (maps, CSVs, Markdown)
├── scripts/run_pipeline.py # Single CLI entry point
├── tests/                  # pytest test suite
└── docs/                   # Architecture, methodology, data sources, dev log
```

---

## Quick Start

### 1. Clone and Set Up

```bash
git clone <repo-url>
cd roman-road-network
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env if needed (defaults work for local development)
```

### 3. Place Source Data

Download the required datasets into `data/raw/`:

| Dataset | Source | File(s) needed |
|---------|--------|----------------|
| **Itiner-e** Roman roads | https://itiner-e.org/data | `itinere_roads_italy.geojson` or `.gpkg` |
| **Pleiades** places | https://pleiades.stoa.org/downloads | `pleiades-places-latest.csv.gz` |

> The pipeline will log an error and pause if these files are missing, providing exact instructions.

### 4. Run the Full Pipeline

```bash
python scripts/run_pipeline.py
```

This executes all 5 stages:
1. Ingestion & validation
2. GIS processing (reproject to EPSG:32632, clean, snap)
3. Network construction & centrality analysis
4. K-means clustering (k=3)
5. Visualization & export

Outputs are written to `data/exports/`.

### 5. Launch the Web Dashboard

```bash
python run.py
```

Open http://localhost:5000 in your browser.

### 6. Deploy the Dashboard

The app is configured for Render with Gunicorn. See [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) for the complete GitHub-to-live deployment guide. The included `render.yaml` configures the build command, production settings, generated secret key, and health check.

---

## Data Sources

| Source | Purpose | Licence |
|--------|---------|---------|
| **Itiner-e** (de Soto et al., 2025) | Roman road geometries | CC BY 4.0 |
| **Pleiades** (2025) | Settlement names & coordinates | CC BY 3.0 US |
| **ORBIS** (Scheidel et al., 2012) | Contextual reference only | CC BY 3.0 |

Full citations and dataset documentation: [`docs/DATA_SOURCES.md`](docs/DATA_SOURCES.md)

---

## Running Tests

```bash
pytest tests/ -v --tb=short
```

To run with coverage:
```bash
pytest tests/ -v --cov=src --cov-report=term-missing
```

To lint:
```bash
ruff check src/ app/ scripts/ tests/
```

---

## Academic References

- de Soto, P., Pažout, A., Brughmans, T., et al. (2025). Itiner-e: A high-resolution dataset of roads of the Roman Empire. *Scientific Data*. https://doi.org/10.1038/s41597-025-06140-z
- MacQueen, J. B. (1967). Some methods for classification and analysis of multivariate observations. *Proceedings of the Fifth Berkeley Symposium*, 1, 281–297.
- Pažout, A., Brughmans, T., de Soto, P., et al. (2026). Network science reveals the structure and lasting impact of the Roman road system. *Nature Communications*, 17, 9551.
- Pleiades (2025). Data for download. https://pleiades.stoa.org/downloads
- Scheidel, W., Meeks, E., & Weiland, J. (2012). ORBIS: The Stanford geospatial network model of the Roman world. https://orbis.stanford.edu/

---

## Documentation

| Document | Description |
|----------|-------------|
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | System design, data flow, module responsibilities |
| [`docs/METHODOLOGY.md`](docs/METHODOLOGY.md) | Exact mathematical and GIS procedures |
| [`docs/DATA_SOURCES.md`](docs/DATA_SOURCES.md) | Dataset citations, licences, schema documentation |
| [`docs/DEVELOPMENT_LOG.md`](docs/DEVELOPMENT_LOG.md) | Session-by-session development diary |
| [`docs/RESEARCH_LIMITATIONS.md`](docs/RESEARCH_LIMITATIONS.md) | Documented scope and methodological limitations |

---

## Licence

**Code:** MIT Licence — see `LICENSE` file.  
**Data analysis outputs:** CC BY 4.0 — must attribute Itiner-e and Pleiades datasets.

