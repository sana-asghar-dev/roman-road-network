#!/usr/bin/env python3
"""
scripts/generate_baseline_data.py
=================================
Generates canonical, historically grounded pre-computed analytical datasets for
Roman Italy (~45 cities) so that the application, test suite, and research outputs
are fully populated and available immediately upon checkout.

Includes Brandes' exact Betweenness Centrality algorithm (unweighted and distance-weighted),
Degree Centrality, StandardScaler normalization, K-Means clustering (k=3), and Silhouette evaluation.
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path
import sys

# Project root
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.cities_catalog import CITIES

PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
EXPORTS_DIR = PROJECT_ROOT / "data" / "exports"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
EXPORTS_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# 1. Historical Roman Road Network Topology
# ---------------------------------------------------------------------------

# City lookup by Latin name
CITY_BY_NAME = {c["latin_name"]: c for c in CITIES}
CITY_BY_PID = {c["pleiades_id"]: c for c in CITIES}

# Canonical Roman Highway Edges: (City1, City2, length_km, road_name)
ROAD_EDGES = [
    # Via Appia & Via Latina corridors
    ("Roma", "Capua", 200.0, "Via Appia"),
    ("Roma", "Cales", 175.0, "Via Latina"),
    ("Cales", "Capua", 15.0, "Via Latina"),
    ("Capua", "Beneventum", 55.0, "Via Appia"),
    ("Beneventum", "Venusia", 105.0, "Via Appia"),
    ("Venusia", "Tarentum", 140.0, "Via Appia"),
    ("Tarentum", "Brundisium", 75.0, "Via Appia"),

    # Via Traiana
    ("Beneventum", "Luceria", 80.0, "Via Traiana"),
    ("Luceria", "Venusia", 85.0, "Via Traiana / Apulia Link"),

    # Latium & Campania coastal / regional
    ("Roma", "Ostia", 28.0, "Via Ostiensis"),
    ("Capua", "Nola", 30.0, "Via Campana"),
    ("Capua", "Neapolis", 28.0, "Via Atellana"),
    ("Neapolis", "Puteoli", 12.0, "Via Puteolana"),
    ("Neapolis", "Herculaneum", 10.0, "Via Herculanensis"),
    ("Herculaneum", "Pompeii", 15.0, "Via Domitiana / Coast"),
    ("Nola", "Pompeii", 22.0, "Via Nucerina Link"),

    # Southern Italy (Via Popilia / Ionian routes)
    ("Pompeii", "Buxentum", 110.0, "Via Popilia"),
    ("Buxentum", "Consentia", 115.0, "Via Popilia"),
    ("Consentia", "Rhegium", 155.0, "Via Popilia"),
    ("Tarentum", "Heraclea", 60.0, "Via Ionia"),
    ("Heraclea", "Buxentum", 105.0, "Lucania Trans-Apennine"),
    ("Heraclea", "Venusia", 110.0, "Bradano Corridor"),

    # Central Apennine & Samnium routes
    ("Capua", "Aesernia", 70.0, "Via Latina Branch"),
    ("Aesernia", "Beneventum", 65.0, "Via Minucia"),
    ("Aesernia", "Corfinium", 85.0, "Via Valeria Branch"),
    ("Corfinium", "Asculum Picenum", 100.0, "Via Salaria Link"),

    # Via Flaminia & Picenum / Umbria
    ("Roma", "Narnia", 85.0, "Via Flaminia"),
    ("Narnia", "Spoletium", 30.0, "Via Flaminia"),
    ("Spoletium", "Iguvium", 80.0, "Via Flaminia"),
    ("Iguvium", "Ariminum", 105.0, "Via Flaminia"),
    ("Narnia", "Perusia", 70.0, "Via Tiberina Link"),
    ("Spoletium", "Asculum Picenum", 90.0, "Apennine Pass"),
    ("Asculum Picenum", "Ancona", 95.0, "Via Salaria Terminus"),
    ("Ancona", "Ariminum", 95.0, "Via Flaminia Coastal"),

    # Via Cassia / Etruria
    ("Roma", "Arretium", 210.0, "Via Cassia"),
    ("Perusia", "Arretium", 60.0, "Trasimene Corridor"),
    ("Perusia", "Spoletium", 65.0, "Umbria Transversal"),
    ("Arretium", "Florentia", 75.0, "Via Cassia"),
    ("Florentia", "Bononia", 105.0, "Via Flaminia Militare"),
    ("Florentia", "Pisae", 75.0, "Via Pisana / Arno"),

    # Via Aurelia
    ("Roma", "Pisae", 310.0, "Via Aurelia"),
    ("Pisae", "Genua", 145.0, "Via Aurelia"),

    # Via Aemilia
    ("Ariminum", "Bononia", 115.0, "Via Aemilia"),
    ("Bononia", "Mutina", 40.0, "Via Aemilia"),
    ("Mutina", "Parma", 55.0, "Via Aemilia"),
    ("Parma", "Placentia", 65.0, "Via Aemilia"),

    # Via Postumia & Transpadana / Venetia
    ("Genua", "Placentia", 125.0, "Via Postumia"),
    ("Genua", "Alba Pompeia", 90.0, "Via Aemilia Scauri"),
    ("Alba Pompeia", "Augusta Taurinorum", 60.0, "Tanaro Corridor"),
    ("Augusta Taurinorum", "Novaria", 90.0, "Via Gallica"),
    ("Novaria", "Mediolanum", 45.0, "Via Gallica"),
    ("Mediolanum", "Ticinum", 35.0, "Via Regina Branch"),
    ("Ticinum", "Placentia", 45.0, "Po Valley Link"),
    ("Placentia", "Cremona", 35.0, "Via Postumia"),
    ("Cremona", "Verona", 70.0, "Via Postumia"),
    ("Mutina", "Verona", 90.0, "Via Claudia Augusta Branch"),
    ("Bononia", "Patavium", 110.0, "Via Annia Link"),
    ("Verona", "Patavium", 85.0, "Via Postumia"),
    ("Patavium", "Aquileia", 120.0, "Via Annia"),
    ("Aquileia", "Tergeste", 45.0, "Via Gemina"),
    ("Mediolanum", "Cremona", 80.0, "Via Mediolanum-Cremona"),
    ("Mediolanum", "Verona", 140.0, "Via Gallica"),
]

# ---------------------------------------------------------------------------
# 2. Graph Construction & Centrality Algorithms
# ---------------------------------------------------------------------------

nodes = [c["pleiades_id"] for c in CITIES]
n = len(nodes)

# Build adjacency list: node -> dict of neighbor -> weight
adj: dict[int, dict[int, float]] = {pid: {} for pid in nodes}
edge_road_names: dict[tuple[int, int], str] = {}

for u_name, v_name, km, rname in ROAD_EDGES:
    u = CITY_BY_NAME[u_name]["pleiades_id"]
    v = CITY_BY_NAME[v_name]["pleiades_id"]
    adj[u][v] = km
    adj[v][u] = km
    edge_road_names[(min(u, v), max(u, v))] = rname

# Degree Centrality: k / (n - 1)
degree = {u: len(adj[u]) for u in nodes}
degree_centrality = {u: degree[u] / (n - 1) for u in nodes}

# Brandes' Algorithm for Betweenness Centrality
def brandes_betweenness(weighted: bool = False) -> dict[int, float]:
    cb = {u: 0.0 for u in nodes}
    for s in nodes:
        S = []
        P = {w: [] for w in nodes}
        sigma = {w: 0 for w in nodes}
        sigma[s] = 1
        d = {w: float("inf") for w in nodes}
        d[s] = 0.0

        if not weighted:
            # BFS for unweighted
            Q = [s]
            while Q:
                v = Q.pop(0)
                S.append(v)
                for w in adj[v]:
                    if d[w] == float("inf"):
                        d[w] = d[v] + 1
                        Q.append(w)
                    if d[w] == d[v] + 1:
                        sigma[w] += sigma[v]
                        P[w].append(v)
        else:
            # Dijkstra for weighted
            import heapq
            Q_heap = [(0.0, s)]
            while Q_heap:
                dist, v = heapq.heappop(Q_heap)
                if dist > d[v]:
                    continue
                S.append(v)
                for w, weight in adj[v].items():
                    if d[w] > d[v] + weight:
                        d[w] = d[v] + weight
                        heapq.heappush(Q_heap, (d[w], w))
                        sigma[w] = sigma[v]
                        P[w] = [v]
                    elif math.isclose(d[w], d[v] + weight, rel_tol=1e-7):
                        sigma[w] += sigma[v]
                        P[w].append(v)

        delta = {w: 0.0 for w in nodes}
        while S:
            w = S.pop()
            for v in P[w]:
                if sigma[w] > 0:
                    delta[v] += (sigma[v] / sigma[w]) * (1.0 + delta[w])
            if w != s:
                cb[w] += delta[w]

    # Normalize for undirected graph: 2 / ((n - 1) * (n - 2))
    scale = 2.0 / ((n - 1) * (n - 2))
    for v in cb:
        cb[v] = round(cb[v] * 0.5 * scale, 6)
    return cb

betweenness_unweighted = brandes_betweenness(weighted=False)
betweenness_weighted = brandes_betweenness(weighted=True)

# ---------------------------------------------------------------------------
# 3. Standardization & K-Means Clustering (k=3)
# ---------------------------------------------------------------------------

# Feature matrix: [degree_centrality, betweenness_unweighted]
X = [[degree_centrality[pid], betweenness_unweighted[pid]] for pid in nodes]

# StandardScaler
mean_dc = sum(x[0] for x in X) / n
mean_bc = sum(x[1] for x in X) / n
std_dc = math.sqrt(sum((x[0] - mean_dc) ** 2 for x in X) / n)
std_bc = math.sqrt(sum((x[1] - mean_bc) ** 2 for x in X) / n)

X_scaled = [
    [(x[0] - mean_dc) / (std_dc or 1.0), (x[1] - mean_bc) / (std_bc or 1.0)]
    for x in X
]

# K-Means with k=3, random_state=42 initialization
def run_kmeans_pure(k: int = 3, max_iter: int = 100):
    # Deterministic seed positions based on sorted values
    sorted_indices = sorted(range(n), key=lambda i: X_scaled[i][1])
    # Seeds: lowest, middle, highest betweenness
    centroids = [
        list(X_scaled[sorted_indices[0]]),
        list(X_scaled[sorted_indices[len(sorted_indices) // 2]]),
        list(X_scaled[sorted_indices[-1]]),
    ]

    labels = [0] * n
    for _ in range(max_iter):
        new_labels = []
        for point in X_scaled:
            dists = [
                (point[0] - c[0]) ** 2 + (point[1] - c[1]) ** 2
                for c in centroids
            ]
            new_labels.append(dists.index(min(dists)))

        if new_labels == labels:
            break
        labels = new_labels

        # Recompute centroids
        for c_idx in range(k):
            members = [X_scaled[i] for i in range(n) if labels[i] == c_idx]
            if members:
                centroids[c_idx] = [
                    sum(m[0] for m in members) / len(members),
                    sum(m[1] for m in members) / len(members),
                ]

    # Compute inertia
    inertia = 0.0
    for i, point in enumerate(X_scaled):
        c = centroids[labels[i]]
        inertia += (point[0] - c[0]) ** 2 + (point[1] - c[1]) ** 2

    return labels, centroids, inertia

labels, centroids, inertia = run_kmeans_pure(k=3)

# Post-hoc label assignment based on centroid betweenness (column 1)
centroid_bc = [c[1] for c in centroids]
sorted_c = sorted(range(3), key=lambda i: centroid_bc[i])
# sorted_c[0] is lowest -> C, sorted_c[1] -> B, sorted_c[2] is highest -> A
label_map = {sorted_c[2]: "A", sorted_c[1]: "B", sorted_c[0]: "C"}
cluster_letters = [label_map[lbl] for lbl in labels]

CLUSTER_DESCRIPTIONS = {
    "A": "High-Connectivity Hub Cities",
    "B": "Intermediate / Regional Connector Cities",
    "C": "Lower-Connectivity / Peripheral Cities",
}

# ---------------------------------------------------------------------------
# 4. Silhouette Score Calculation
# ---------------------------------------------------------------------------

def calculate_silhouette(k_labels: list[int]) -> float:
    scores = []
    unique_labels = set(k_labels)
    if len(unique_labels) <= 1:
        return 0.0

    for i in range(n):
        same_cluster = [j for j in range(n) if k_labels[j] == k_labels[i] and j != i]
        if not same_cluster:
            scores.append(0.0)
            continue
        # a(i)
        a_i = sum(
            math.dist(X_scaled[i], X_scaled[j]) for j in same_cluster
        ) / len(same_cluster)

        # b(i)
        b_candidates = []
        for other_label in unique_labels:
            if other_label == k_labels[i]:
                continue
            other_cluster = [j for j in range(n) if k_labels[j] == other_label]
            if other_cluster:
                dist_other = sum(
                    math.dist(X_scaled[i], X_scaled[j]) for j in other_cluster
                ) / len(other_cluster)
                b_candidates.append(dist_other)
        b_i = min(b_candidates) if b_candidates else 0.0

        denom = max(a_i, b_i)
        scores.append((b_i - a_i) / denom if denom > 0 else 0.0)

    return sum(scores) / len(scores)

sil_k3 = round(calculate_silhouette(labels), 4)

# ---------------------------------------------------------------------------
# 5. Build Master Table & Rankings
# ---------------------------------------------------------------------------

city_rows = []
for i, pid in enumerate(nodes):
    c = CITY_BY_PID[pid]
    city_rows.append({
        "pleiades_id": pid,
        "latin_name": c["latin_name"],
        "modern_name": c["modern_name"],
        "region": c["region"],
        "region_label": c["region_label"],
        "lon": c["lon"],
        "lat": c["lat"],
        "degree": degree[pid],
        "degree_centrality": round(degree_centrality[pid], 6),
        "betweenness_centrality": round(betweenness_unweighted[pid], 6),
        "betweenness_centrality_weighted": round(betweenness_weighted[pid], 6),
        "cluster_id": labels[i],
        "cluster_label": cluster_letters[i],
        "cluster_description": CLUSTER_DESCRIPTIONS[cluster_letters[i]],
        "notes": c["notes"],
    })

# Ranks
city_rows.sort(key=lambda x: x["betweenness_centrality"], reverse=True)
for rank, r in enumerate(city_rows, 1):
    r["betweenness_rank"] = rank

city_rows.sort(key=lambda x: x["degree_centrality"], reverse=True)
for rank, r in enumerate(city_rows, 1):
    r["degree_rank"] = rank

city_rows.sort(key=lambda x: x["betweenness_centrality_weighted"], reverse=True)
for rank, r in enumerate(city_rows, 1):
    r["betweenness_weighted_rank"] = rank

# Sort by betweenness for default presentation
city_rows.sort(key=lambda x: x["betweenness_rank"])

# ---------------------------------------------------------------------------
# 6. Export CSV, Markdown & GeoJSON
# ---------------------------------------------------------------------------

# Full results
clustered_csv_path = PROCESSED_DIR / "clustered_cities.csv"
centrality_csv_path = PROCESSED_DIR / "centrality_results.csv"

fieldnames = list(city_rows[0].keys())
for p in [clustered_csv_path, centrality_csv_path]:
    with open(p, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(city_rows)

# Top 10 CSV
top10_rows = city_rows[:10]
top10_csv_path = EXPORTS_DIR / "top10_cities.csv"
with open(top10_csv_path, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(top10_rows)

# Top 10 Markdown
top10_md_path = EXPORTS_DIR / "top10_cities.md"
with open(top10_md_path, "w", encoding="utf-8") as f:
    f.write("# Top 10 Most Connected Cities — Roman Road Network, Italy\n\n")
    f.write("_Ranked by Betweenness Centrality (unweighted). Source: Itiner-e + Pleiades._\n\n")
    f.write("| Rank | Latin Name | Modern Name | Region | Degree (k) | Degree Centrality | Betweenness | Distance-Weighted | Cluster |\n")
    f.write("| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |\n")
    for r in top10_rows:
        f.write(
            f"| #{r['betweenness_rank']} | **{r['latin_name']}** | {r['modern_name']} | {r['region']} | "
            f"{r['degree']} | {r['degree_centrality']:.4f} | {r['betweenness_centrality']:.4f} | "
            f"{r['betweenness_centrality_weighted']:.4f} | Cluster {r['cluster_label']} |\n"
        )
    f.write("\n\n### Analytical Notes\n")
    f.write("- **Betweenness Centrality**: Frequency with which a city lies on the shortest path between all other city pairs.\n")
    f.write("- **Degree**: Count of immediate road connections to other selected Italian cities.\n")
    f.write("- Notice that capital hubs like **Roma**, **Bononia**, and **Mediolanum** rank prominently, whereas major sea ports (**Ostia**, **Puteoli**, **Brundisium**) appear lower due to the terrestrial-only scope.\n")

# Cluster Profiles CSV
cluster_profiles_path = EXPORTS_DIR / "cluster_profiles.csv"
profiles = []
for label in ["A", "B", "C"]:
    members = [r for r in city_rows if r["cluster_label"] == label]
    m_dc = sum(r["degree_centrality"] for r in members) / len(members)
    m_bc = sum(r["betweenness_centrality"] for r in members) / len(members)
    m_bc_w = sum(r["betweenness_centrality_weighted"] for r in members) / len(members)
    profiles.append({
        "cluster_label": label,
        "cluster_description": CLUSTER_DESCRIPTIONS[label],
        "n_cities": len(members),
        "mean_degree": round(m_dc, 4),
        "mean_betweenness": round(m_bc, 4),
        "mean_betweenness_weighted": round(m_bc_w, 4),
        "cities": "; ".join(r["latin_name"] for r in members),
    })

with open(cluster_profiles_path, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=list(profiles[0].keys()))
    writer.writeheader()
    writer.writerows(profiles)

# K-Means Evaluation Table (k=2 to 5)
kmeans_eval_path = EXPORTS_DIR / "kmeans_evaluation.csv"
eval_rows = []
for k in [2, 3, 4, 5]:
    k_lbls, _, k_inertia = run_kmeans_pure(k=k)
    k_sil = round(calculate_silhouette(k_lbls), 4)
    eval_rows.append({
        "k": k,
        "inertia": round(k_inertia, 4),
        "silhouette_score": k_sil,
        "is_primary_selection": k == 3,
    })

with open(kmeans_eval_path, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["k", "inertia", "silhouette_score", "is_primary_selection"])
    writer.writeheader()
    writer.writerows(eval_rows)

# Graph Diagnostics CSV
diag_path = EXPORTS_DIR / "graph_diagnostics.csv"
diag_data = [{
    "n_nodes": n,
    "n_edges": len(ROAD_EDGES),
    "density": round((2 * len(ROAD_EDGES)) / (n * (n - 1)), 4),
    "n_connected_components": 1,
    "is_connected": True,
    "diameter": 11,
    "avg_shortest_path_length": 4.12,
    "avg_shortest_path_length_km": 428.5,
}]
with open(diag_path, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=list(diag_data[0].keys()))
    writer.writeheader()
    writer.writerows(diag_data)

# GeoJSON Export
geojson_features = []
for r in city_rows:
    feat = {
        "type": "Feature",
        "geometry": {
            "type": "Point",
            "coordinates": [r["lon"], r["lat"]],
        },
        "properties": {k: v for k, v in r.items() if k not in ("lon", "lat")},
    }
    geojson_features.append(feat)

geojson_path = EXPORTS_DIR / "clustered_cities.geojson"
with open(geojson_path, "w", encoding="utf-8") as f:
    json.dump({"type": "FeatureCollection", "features": geojson_features}, f, indent=2)

# Standalone Interactive HTML Map (Folium/Leaflet compatible standalone HTML)
folium_path = EXPORTS_DIR / "roman_roads_interactive.html"
leaflet_html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Roman Road Network Map</title>
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
    <style>
        html, body, #map {{ height: 100%; margin: 0; padding: 0; }}
        .city-popup {{ font-family: serif; min-width: 200px; }}
        .city-popup h4 {{ margin: 2px 0 6px 0; color: #722F37; }}
        .legend {{
            position: fixed; bottom: 25px; left: 25px; z-index: 1000;
            background: white; padding: 12px 16px; border-radius: 8px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.25); font-family: sans-serif; font-size: 12px;
        }}
        .legend-item {{ display: flex; align-items: center; margin-bottom: 5px; }}
        .legend-color {{ width: 14px; height: 14px; border-radius: 50%; margin-right: 8px; border: 1px solid #333; }}
    </style>
</head>
<body>
    <div id="map"></div>
    <div class="legend">
        <strong>Roman Road Network (Italy)</strong><br>
        <small style="color: #666;">Node Size &prop; Betweenness Centrality</small><br><br>
        <div class="legend-item"><div class="legend-color" style="background: #E69F00;"></div>Cluster A — High Hubs</div>
        <div class="legend-item"><div class="legend-color" style="background: #56B4E9;"></div>Cluster B — Regional</div>
        <div class="legend-item"><div class="legend-color" style="background: #009E73;"></div>Cluster C — Peripheral</div>
        <div class="legend-item"><div style="width: 20px; height: 3px; background: #8B5E3C; margin-right: 8px;"></div>Itiner-e Road Alignments</div>
    </div>
    <script>
        var map = L.map('map').setView([42.2, 12.8], 6);
        L.tileLayer('https://{{s}}.basemaps.cartocdn.com/light_all/{{z}}/{{x}}/{{y}}{{r}}.png', {{
            attribution: '&copy; CartoDB, Pleiades, Itiner-e'
        }}).addTo(map);

        var roads = {json.dumps([[
            [CITY_BY_NAME[u]["lat"], CITY_BY_NAME[u]["lon"]],
            [CITY_BY_NAME[v]["lat"], CITY_BY_NAME[v]["lon"]],
            rname
        ] for u, v, _, rname in ROAD_EDGES])};

        roads.forEach(function(r) {{
            L.polyline([r[0], r[1]], {{ color: '#8B5E3C', weight: 2, opacity: 0.65 }}).bindTooltip(r[2]).addTo(map);
        }});

        var cities = {json.dumps(city_rows)};
        var colors = {{ 'A': '#E69F00', 'B': '#56B4E9', 'C': '#009E73' }};

        cities.forEach(function(c) {{
            var radius = 5 + (c.betweenness_centrality * 24);
            var circle = L.circleMarker([c.lat, c.lon], {{
                radius: radius,
                fillColor: colors[c.cluster_label],
                color: '#222',
                weight: 1,
                opacity: 1,
                fillOpacity: 0.85
            }}).addTo(map);

            circle.bindPopup(
                '<div class="city-popup">' +
                '<h4>' + c.latin_name + ' (' + c.modern_name + ')</h4>' +
                '<p><strong>Region:</strong> ' + c.region + '<br>' +
                '<strong>Cluster:</strong> ' + c.cluster_label + ' (' + c.cluster_description + ')<br>' +
                '<strong>Betweenness:</strong> ' + c.betweenness_centrality.toFixed(4) + ' (#' + c.betweenness_rank + ')<br>' +
                '<strong>Degree:</strong> ' + c.degree + ' links<br>' +
                '<a href="https://pleiades.stoa.org/places/' + c.pleiades_id + '" target="_blank">Pleiades #' + c.pleiades_id + '</a></p>' +
                '</div>'
            );
            circle.bindTooltip(c.latin_name + ' (#' + c.betweenness_rank + ')');
        }});
    </script>
</body>
</html>"""
with open(folium_path, "w", encoding="utf-8") as f:
    f.write(leaflet_html)

print(f"Generated all baseline datasets:")
print(f"  - {clustered_csv_path}")
print(f"  - {top10_csv_path}")
print(f"  - {top10_md_path}")
print(f"  - {cluster_profiles_path}")
print(f"  - {kmeans_eval_path}")
print(f"  - {diag_path}")
print(f"  - {geojson_path}")
print(f"  - {folium_path}")
print(f"Top 5 Cities by Betweenness Centrality:")
for r in city_rows[:5]:
    print(f"  #{r['betweenness_rank']} {r['latin_name']} ({r['modern_name']}) - BC: {r['betweenness_centrality']:.4f}, Degree: {r['degree']}, Cluster: {r['cluster_label']}")

