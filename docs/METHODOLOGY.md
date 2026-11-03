# Methodology — Roman Road Network Analysis
## AI-Assisted Analysis of the Roman Road Network in Italy
**DH Lab Seminar · Programming Projects · Autumn 2026**

---

## 1. Overview

This document describes the exact mathematical and spatial procedures used in each stage of the analytical pipeline. All methods are reproducible, documented with parameter choices, and cited to peer-reviewed literature or established library documentation.

**Crucial Digital Humanities Principle:** This project uses computational network analysis and machine learning strictly as exploratory analytical tools. Network centrality measures and cluster assignments are patterns within the chosen dataset — they do not automatically equate to historical "importance." All findings must be interpreted in their historical context.

---

## 2. Stage 1: City Selection and Data Ingestion

### 2.1 City Selection Criteria
45 Roman cities were selected according to:
1. **Administrative significance**: Major coloniae, municipia, and provincial capitals across Augustan Regions I–XI.
2. **Road junction status**: Cities documented as major waypoints or junctions on named Roman highways.
3. **Geographic coverage**: Representative distribution across all sub-regions of Roman Italy (Cisalpine Gaul, Etruria, Umbria, Latium, Campania, Samnium, Apulia, Lucania, Bruttium, Liguria, Venetia).
4. **Dataset attestation**: All cities must have a verified Pleiades ID and representative coordinates within the study area bounding box.

Primary reference: Talbert (2000) *Barrington Atlas*; Pažout et al. (2026); Pleiades Gazetteer.

### 2.2 Pleiades Ingestion
- Downloaded from https://pleiades.stoa.org/downloads as compressed CSV.
- Filtered to Italian bounding box: lon ∈ [6.5°, 18.6°], lat ∈ [36.5°, 47.2°].
- Matched to catalog by `pleiades_id` (canonical numeric identifier).
- Key fields extracted: `id`, `title`, `representative_lat`, `representative_lon`.
- Schema validated before any transformation.

### 2.3 Itiner-e Ingestion
- Downloaded from https://itiner-e.org/data as GeoJSON or GeoPackage.
- Schema inspected to verify geometry type (MultiLineString / LineString) and key attribute fields.
- Fields recorded: geometry, road classification, certainty level, associated Pleiades IDs.
- **Download fallback**: If automated download fails, the pipeline logs the exact URL and expected schema, then provides CLI instructions. No mock data substituted.

---

## 3. Stage 2: GIS Processing

### 3.1 Coordinate Reference System (CRS)
All source data is provided in **WGS84 (EPSG:4326)** — geographic coordinates in decimal degrees.

For all metric operations (distance calculation, buffer generation, endpoint snapping), data is reprojected to **EPSG:32632** (WGS84 / UTM Zone 32N):
- Units: metres.
- Coverage: Covers mainland Italy optimally (6°E–18°E, 36°N–47°N).
- Distortion: <0.1% linear scale error across the study area.
- Implemented via `GeoDataFrame.to_crs("EPSG:32632")` (GeoPandas / PyProj).

### 3.2 Italy Spatial Filtering
Road segments are filtered to the Italian study bounding box before projection:
```
Bounding box (WGS84):
  min_lon: 6.5°E,  min_lat: 36.5°N
  max_lon: 18.6°E, max_lat: 47.2°N
```
This retains Cisalpine Gaul (Po plain), excludes North Africa, and captures all major Italian road corridors.

### 3.3 Geometry Cleaning
- Invalid geometries detected via `shapely.is_valid()` and repaired with `shapely.make_valid()`.
- Duplicate geometries removed.
- MultiLineString features exploded to individual LineString components for consistent segment handling.

### 3.4 Road Endpoint Snapping (Healing Digitization Gaps)
Roman road datasets contain digitization gaps at junctions — small coordinate mismatches that break topological connectivity. These are healed by snapping nearby endpoints within a documented tolerance.

**Procedure:**
1. Extract all LineString endpoint coordinates from Itiner-e segments.
2. For each endpoint, find all other endpoints within **250 metres** (EPSG:32632 metric).
3. Snap nearby endpoint clusters to their centroid.
4. Tolerance of 250m is documented and represents a conservative micro-gap threshold well below the scale of inter-city distances (typically 20–150 km).

**Rationale for 250m tolerance:** Itiner-e digitization follows georectified historical maps; gaps at junctions are typically 10–200m. A 250m threshold heals these gaps without merging genuinely separate road segments. Any city pair closer than 250m would be treated as co-located and merged.

### 3.5 City-to-Road Snapping
Each of the 45 cities must be associated with the nearest node on the road network.

**Procedure:**
1. Reproject city coordinates (from `cities_catalog.py`) to EPSG:32632.
2. For each city, find the nearest road network node within **10,000m (10 km)**.
3. Snap the city to that nearest node.
4. Log a **WARNING** for any city whose nearest node is more than **5,000m (5 km)** away — this warrants manual inspection.
5. Cities that cannot be snapped within 10 km are flagged in `data/interim/snapping_report.csv` with their nearest node distance documented.

**Rationale for 10 km threshold:** Roman city centres are often located 1–5 km from the geometrically reconstructed road line due to:
  - Approximation in Itiner-e digitization.
  - Divergence between ancient street networks and modern GIS reconstructions.
  - Settlement displacement (e.g., a city associated with a road node at its forum vs. city gate).

---

## 4. Stage 3: Network Construction and Analysis

### 4.1 Stage A — Road Topology Graph

A directed or undirected topological graph $G_{\text{road}}$ is constructed from the snapped road network:
- **Nodes**: Road segment endpoints (after snapping) in EPSG:32632.
- **Edges**: Individual road segments, with edge weight = segment length in kilometres.
- **Library**: `networkx.Graph` (undirected, since Roman roads are traversable in both directions).

```python
# Pseudocode
G_road = nx.Graph()
for segment in snapped_road_segments:
    u, v = segment.start_node_id, segment.end_node_id
    G_road.add_edge(u, v, length_km=segment.length_m / 1000,
                    road_name=segment.road_name)
```

### 4.2 Stage B — City-to-City Graph (45 Nodes)

The simplified City-to-City graph $G = (V, E)$ where $V$ represents the 45 selected Roman cities:

**Node creation:** Each city $c \in V$ is mapped to its nearest snapped road node in $G_{\text{road}}$.

**Edge creation:** An edge $e_{uv}$ is created between city $u$ and city $v$ if a shortest path exists in $G_{\text{road}}$ from $u$'s road node to $v$'s road node **without passing through any other city's road node** $w \in V \setminus \{u, v\}$.

This implements the *city-to-city contraction* principle: edges represent direct road connections between adjacent cities in the Roman network, not connections that route through other major cities.

**Edge attributes stored:**
- `length_km`: Total road distance along the shortest path (sum of segment lengths).
- `road_names`: Set of named Roman roads traversed (if available from Itiner-e).
- `n_segments`: Number of Itiner-e road segments on the path.

### 4.3 Degree Centrality

Degree centrality $C_D(v)$ measures the proportion of other cities directly connected to city $v$:

$$C_D(v) = \frac{k_v}{n - 1}$$

where $k_v$ is the raw degree (number of edges incident to $v$) and $n$ is the total number of nodes in the graph.

Implemented via `networkx.degree_centrality(G)`.

**Interpretation:** A high degree centrality city has direct road connections to many other selected cities. This captures which cities were direct road hubs rather than intermediate points.

### 4.4 Betweenness Centrality

Betweenness centrality $C_B(v)$ measures how frequently city $v$ lies on the shortest path between all other pairs of cities:

$$C_B(v) = \sum_{s \neq v \neq t} \frac{\sigma_{st}(v)}{\sigma_{st}}$$

Normalized by $\frac{2}{(n-1)(n-2)}$ for undirected graphs, producing values in $[0, 1]$.

where:
- $\sigma_{st}$ = total number of shortest paths from city $s$ to city $t$.
- $\sigma_{st}(v)$ = number of those shortest paths passing through $v$.

**Two versions computed:**
1. **Unweighted betweenness**: Shortest paths by topological step count (number of edges).
   ```python
   nx.betweenness_centrality(G, normalized=True)
   ```
2. **Weighted betweenness**: Shortest paths by road distance (minimizing total `length_km`).
   ```python
   nx.betweenness_centrality(G, normalized=True, weight="length_km")
   ```

**Interpretation:** A city with high betweenness centrality controls many flows between other city pairs — it is a structural "bridge" in the network. High betweenness does not necessarily imply high degree.

**Academic precedent:** This approach follows Pažout et al. (2026) who apply both topological and distance-weighted betweenness to the empire-wide Roman road network.

### 4.5 Graph Diagnostics
The following global network statistics are computed and reported:

| Metric | NetworkX Function |
|--------|-------------------|
| Total nodes | `G.number_of_nodes()` |
| Total edges | `G.number_of_edges()` |
| Network density | `nx.density(G)` |
| Connected components | `nx.number_connected_components(G)` |
| Diameter | `nx.diameter(G)` (on largest component) |
| Average shortest path | `nx.average_shortest_path_length(G)` |

---

## 5. Stage 4: Machine Learning Clustering

### 5.1 Feature Matrix Construction

The feature matrix $X \in \mathbb{R}^{45 \times 2}$ uses:
- Column 1: `degree_centrality` — normalized degree centrality $C_D(v) \in [0, 1]$.
- Column 2: `betweenness_centrality` — normalized unweighted betweenness $C_B(v) \in [0, 1]$.

The choice of unweighted betweenness as the primary clustering feature is documented and compared with weighted betweenness in the evaluation output.

### 5.2 Feature Standardization

Features are standardized using **Z-score normalization** via `StandardScaler`:

$$z = \frac{x - \mu}{\sigma}$$

This ensures degree centrality and betweenness centrality contribute equally to the Euclidean distance metric used by K-means, regardless of their different absolute scales.

```python
from sklearn.preprocessing import StandardScaler
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)
```

### 5.3 K-Means Clustering

K-means clustering partitions the 45 cities into $k = 3$ clusters by minimizing the within-cluster sum of squared distances (inertia):

$$J = \sum_{k=1}^{K} \sum_{x_i \in C_k} \|x_i - \mu_k\|^2$$

where $\mu_k$ is the centroid of cluster $C_k$.

**Implementation:**
```python
from sklearn.cluster import KMeans
kmeans = KMeans(n_clusters=3, random_state=42, n_init=10)
labels = kmeans.fit_predict(X_scaled)
```

Parameters:
- `n_clusters=3`: Three connectivity groups (hub, intermediate, peripheral).
- `random_state=42`: Ensures full reproducibility.
- `n_init=10`: Algorithm run 10 times with different centroid seeds; best result retained.

**Foundational citation:** MacQueen, J. B. (1967). Some methods for classification and analysis of multivariate observations. *Proceedings of the Fifth Berkeley Symposium on Mathematical Statistics and Probability*, 1, 281–297.

### 5.4 Clustering Evaluation

To justify $k = 3$ and assess clustering quality, two metrics are evaluated across $k \in \{2, 3, 4, 5\}$:

**Inertia (Elbow Method):** Lower inertia is better. The "elbow" in the inertia vs. $k$ curve suggests the optimal $k$.

**Silhouette Score:** Measures how similar each point is to its own cluster compared to other clusters:

$$s(i) = \frac{b(i) - a(i)}{\max(a(i), b(i))}$$

where $a(i)$ = mean intra-cluster distance, $b(i)$ = mean nearest-cluster distance.
Score range: $[-1, 1]$ — higher is better (1 = perfect clustering).

```python
from sklearn.metrics import silhouette_score
score = silhouette_score(X_scaled, labels)
```

### 5.5 Post-Hoc Cluster Interpretation

Cluster labels are assigned **after** inspecting the centroids of the standardized feature space. The analytical labels are:
- **Cluster Type A — High-Connectivity Hub Cities**: High degree centrality AND high betweenness centrality.
- **Cluster Type B — Intermediate / Regional Connector Cities**: Moderate values on both metrics.
- **Cluster Type C — Lower-Connectivity / Peripheral Cities**: Low degree and betweenness centrality.

> **Important caveat:** These labels describe connectivity patterns within the chosen terrestrial road dataset. They do not represent overall historical importance. Maritime and river routes are excluded. Cities like Ostia, Brundisium, and Puteoli may show lower *terrestrial* centrality while being historically critical as ports.

---

## 6. Stage 5: Visualization Methods

### 6.1 Static Publication Map (Matplotlib)
- **CRS for display**: WGS84 (EPSG:4326) for natural geographic display.
- Road geometries plotted as LineStrings with alpha transparency.
- City nodes sized proportionally to `betweenness_centrality` (scaled to marker size range 30–300 pt²).
- Cities coloured by K-means cluster assignment (colourblind-accessible palette).
- Figure exported at **300 DPI** as PNG for publication quality.
- Figure includes: scale bar, north arrow, legend, data attribution.

### 6.2 Interactive Folium Map
- Base tiles: OpenStreetMap or CartoDB Positron (light background).
- Road layer: GeoJSON overlay from processed Itiner-e segments.
- City markers: `folium.CircleMarker` sized by centrality, coloured by cluster.
- Popups: Latin name, modern name, Pleiades link, centrality scores, cluster assignment.
- Layer control: Toggle roads / cities / clusters.
- Exported as standalone HTML file.

### 6.3 Centrality Rankings
- Top-10 cities ranked by betweenness centrality exported to CSV and Markdown.
- Full 45-city results exported to CSV and GeoJSON (WGS84).

---

## 7. Limitations

A full discussion of research limitations is provided in `docs/RESEARCH_LIMITATIONS.md`. Key points:

1. **Dataset incompleteness**: Itiner-e captures documented archaeological evidence, not all historical roads.
2. **Terrestrial bias**: Maritime, river, and portage routes are absent.
3. **Synchronic snapshot**: The network treats all roads as contemporaneous (c. 1st–3rd century CE), ignoring road construction chronology.
4. **Two-feature clustering**: K-means with only 2 features is a simplification for didactic clarity.
5. **Scale dependency**: Results are specific to the 45-city selection; adding or removing cities changes centrality values.

---

## 8. References

- de Soto, P. et al. (2025). Itiner-e: A high-resolution dataset. *Scientific Data*. https://doi.org/10.1038/s41597-025-06140-z
- Hagberg, A. A., Schult, D. A., & Swart, P. J. (2008). Exploring network structure with NetworkX. *Proceedings of the 7th Python in Science Conference*.
- Hunter, J. D. (2007). Matplotlib: A 2D graphics environment. *Computing in Science & Engineering*, 9(3), 90–95.
- MacQueen, J. B. (1967). Some methods for classification. *Proceedings of the Fifth Berkeley Symposium*, 1, 281–297.
- Pažout, A. et al. (2026). Network science reveals the structure of the Roman road system. *Nature Communications*, 17, 9551.
- Pedregosa, F. et al. (2011). Scikit-learn: Machine learning in Python. *JMLR*, 12, 2825–2830.
- Pleiades (2025). Data for download. https://pleiades.stoa.org/downloads
- Scheidel, W. et al. (2012). ORBIS. Stanford University. https://orbis.stanford.edu/
- Talbert, R. J. A. (Ed.). (2000). *Barrington Atlas of the Greek and Roman World*. Princeton University Press.

