# Data Sources — Roman Road Network Analysis
## AI-Assisted Analysis of the Roman Road Network in Italy
**DH Lab Seminar · Programming Projects · Autumn 2026**

*This document records the origin, licence, version, and usage of every external dataset and reference used in this project. It must be updated every time a new dataset is added or an existing one is revised.*

---

## 1. Primary Dataset: Itiner-e Roman Roads

| Attribute | Value |
|-----------|-------|
| **Full Title** | Itiner-e: A high-resolution dataset of roads of the Roman Empire |
| **Official URL** | https://itiner-e.org/ |
| **Data Download** | https://itiner-e.org/data (GeoJSON, GeoPackage, Shapefile) |
| **DOI / Citation** | de Soto, P., Pažout, A., Brughmans, T., Vahlstrup, P. B., et al. (2025). *Itiner-e: A high-resolution dataset of roads of the Roman Empire*. *Scientific Data*. https://doi.org/10.1038/s41597-025-06140-z |
| **Licence** | Creative Commons Attribution 4.0 International (CC BY 4.0) |
| **Format Used** | GeoJSON / GeoPackage (`.gpkg`) |
| **Access Date** | To be recorded upon actual download |
| **Version** | To be recorded from dataset metadata upon download |
| **Source CRS** | WGS84 (EPSG:4326) |

### Dataset Description
Itiner-e is a peer-reviewed, high-resolution geospatial dataset of Roman roads across the entire Roman Empire. It is derived from systematic digitisation of archaeological road evidence, combined with the Barrington Atlas, ORBIS, and other scholarly resources. The dataset provides:
- Road segment geometries as `LineString` features.
- Classification attributes (road type, certainty level, surface).
- References to Pleiades place IDs at road termini and major waypoints.
- Attribution of named Roman roads (Via Appia, Via Flaminia, Via Aemilia, etc.) where documented.

### Selection and Filtering for this Project
- Only segments within the Italian bounding box (lon: 6.5°–18.6°E, lat: 36.5°–47.2°N) are retained.
- Segments classified as `uncertain` or `modern reconstruction` are flagged and optionally excluded (documented in `docs/METHODOLOGY.md`).
- Reprojected to EPSG:32632 (UTM Zone 32N) for all metric operations.

### Known Limitations
- The dataset reflects the *current state of archaeological knowledge*, not all roads that historically existed.
- Some rural and minor roads are absent or uncertain.
- Temporal coverage spans the Republic through the late Empire; this project treats the network as a synchronic snapshot (broadly 1st–3rd century CE).
- The dataset does not include river or maritime routes.

### Schema (Expected Key Attributes — to be verified on actual download)
| Field | Type | Description |
|-------|------|-------------|
| `geometry` | LineString | Road segment geometry (WGS84) |
| `road_name` | str | Named Roman road (e.g., "Via Appia") — if available |
| `certainty` | str | Evidence certainty level |
| `pleiades_id` | int/str | Linked Pleiades place ID (where applicable) |

> **Live Download Note:** If the automated download script encounters authentication walls or redirects, the pipeline will log the exact URL attempted, provide CLI instructions to place the file manually in `data/raw/`, and pause before applying transformations. Column names will be inspected from the actual file before any processing.

---

## 2. Primary Dataset: Pleiades Gazetteer of Ancient Places

| Attribute | Value |
|-----------|-------|
| **Full Title** | Pleiades: A Gazetteer of Past Places |
| **Official URL** | https://pleiades.stoa.org/ |
| **Data Downloads** | https://pleiades.stoa.org/downloads |
| **Citation** | Pleiades. (2025). *Data for download: Pleiades Gazetteer of Ancient Places*. Pleiades Project. https://pleiades.stoa.org/downloads |
| **Licence** | Creative Commons Attribution 3.0 United States (CC BY 3.0 US) |
| **Format Used** | CSV (places dump: `pleiades-places-latest.csv.gz`) |
| **Access Date** | To be recorded upon download |
| **Version** | Latest snapshot (date-stamped in filename) |
| **Source CRS** | WGS84 (EPSG:4326) — decimal degrees |

### Dataset Description
Pleiades is the authoritative open gazetteer of ancient geographical places. Each record includes:
- A unique numeric `Pleiades ID` — used as the canonical primary key for cities in this project.
- Ancient and modern place names (`title`, `description`).
- Representative `representative_lat` / `representative_lon` coordinates.
- Place type classifications (`settlement`, `port`, `road`, etc.).
- Temporal attestation ranges.
- Bibliographic references and external links.

### Selection and Filtering for this Project
- Filtered to records within the Italian bounding box.
- Filtered to place types including `settlement`, `urban`, `colony`.
- The 45 cities in `src/cities_catalog.py` are matched to Pleiades records by their `pleiades_id`.
- Pleiades IDs serve as the canonical foreign key linking city records to Itiner-e road-terminus references.

### Known Limitations
- Coordinate accuracy varies: some places have broad bounding regions rather than precise point coordinates.
- Coverage is not exhaustive for rural and minor settlements.
- The dataset is a living resource that changes as new evidence is submitted.

### Schema (Key Attributes Used)
| Field | Type | Description |
|-------|------|-------------|
| `id` | int | Canonical Pleiades numeric ID |
| `title` | str | Primary ancient place name |
| `representative_lat` | float | WGS84 representative latitude |
| `representative_lon` | float | WGS84 representative longitude |
| `place_types` | str | Comma-separated place type tags |
| `bbox` | str | Bounding box of the place |

---

## 3. Contextual Reference: ORBIS — Stanford Geospatial Network Model

| Attribute | Value |
|-----------|-------|
| **Full Title** | ORBIS: The Stanford Geospatial Network Model of the Roman World |
| **Official URL** | https://orbis.stanford.edu/ |
| **Citation** | Scheidel, W., Meeks, E., & Weiland, J. (2012). *ORBIS: The Stanford geospatial network model of the Roman world*. Stanford University. https://orbis.stanford.edu/ |
| **Licence** | Creative Commons Attribution 3.0 Unported (CC BY 3.0) |
| **Usage in this project** | **Contextual reference only** — used for historical transport cost and route context in the written discussion; NOT used as a substitute for Itiner-e road geometries |

### Usage Note
ORBIS models Roman transport costs (overland, river, maritime) with seasonal and directional weighting. Its network edges and maritime routes provide essential historical context for interpreting the terrestrial centrality results from our Itiner-e analysis. Specifically, ORBIS is cited when discussing why coastal ports (Brundisium, Puteoli, Ostia) may appear differently in terrestrial network analysis compared to their overall historical connectivity.

---

## 4. Key Academic References

### 4.1 Itiner-e Publication (Primary Road Dataset)
> de Soto, P., Pažout, A., Brughmans, T., Vahlstrup, P. B., Contreras Rodrigo, L., Coto-Sarmiento, M., Filet, C., Herrera Malatesta, E., Mazzamurro, M., Nielsen, M. L., Ølgaard, G. E., & Tol, G. (2025). Itiner-e: A high-resolution dataset of roads of the Roman Empire. *Scientific Data*. https://doi.org/10.1038/s41597-025-06140-z

**Relevance:** Provides the methodological basis for the Itiner-e dataset, its construction from archaeological evidence, and its spatial accuracy. Required citation for all uses of the dataset.

### 4.2 Network Science and Roman Roads
> Pažout, A., Brughmans, T., de Soto, P., Mazzamurro, M., Coto-Sarmiento, M., Filet, C., Herrera Malatesta, E., Nielsen, M. L., Ølgaard, G. E., & Vahlstrup, P. B. (2026). Network science reveals the structure and lasting impact of the Roman road system. *Nature Communications*, 17, 9551.

**Relevance:** Demonstrates the application of degree centrality, betweenness centrality, and network science methods to the Roman road network at empire-wide scale. Provides direct academic precedent and benchmarks against which our Italian sub-network results can be compared.

### 4.3 K-Means Clustering Algorithm
> MacQueen, J. B. (1967). Some methods for classification and analysis of multivariate observations. In *Proceedings of the Fifth Berkeley Symposium on Mathematical Statistics and Probability* (Vol. 1, pp. 281–297). University of California Press.

**Relevance:** Foundational paper establishing the K-means clustering algorithm used in Stage 4 of this pipeline.

### 4.4 Barrington Atlas
> Talbert, R. J. A. (Ed.). (2000). *Barrington Atlas of the Greek and Roman World*. Princeton University Press.

**Relevance:** Authoritative historical atlas used to cross-check city locations, road alignments, and regional assignments. Reference for disputed site identifications.

---

## 5. Software Libraries and Frameworks

All software is open-source. Full citations per library:

| Library | Version | Citation / URL |
|---------|---------|----------------|
| Python | 3.11+ | https://python.org |
| GeoPandas | 0.14.4 | Jordahl et al. (2014–). *geopandas*. https://geopandas.org |
| NetworkX | 3.3 | Hagberg, A. A., Schult, D. A., & Swart, P. J. (2008). *Exploring network structure, dynamics, and function using NetworkX*. Proceedings of the 7th Python in Science Conference. https://networkx.org |
| scikit-learn | 1.5.0 | Pedregosa, F. et al. (2011). Scikit-learn: Machine learning in Python. *JMLR*, 12, 2825–2830. https://scikit-learn.org |
| Matplotlib | 3.9.0 | Hunter, J. D. (2007). Matplotlib: A 2D graphics environment. *Computing in Science & Engineering*, 9(3), 90–95. https://matplotlib.org |
| Folium | 0.16.0 | https://python-visualization.github.io/folium/ |
| Plotly | 5.22.0 | https://plotly.com/python/ |
| Flask | 3.0.3 | https://flask.palletsprojects.com/ |
| Shapely | 2.0.4 | https://shapely.readthedocs.io/ |
| PyProj | 3.6.1 | https://pyproj4.github.io/pyproj/ |

---

## 6. Change Log

| Date | Changed By | Change Description |
|------|-----------|-------------------|
| 2026-11-04 | DH Roman Roads Project | Initial DATA_SOURCES.md created (Milestone 1–2) |

