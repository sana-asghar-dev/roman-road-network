# Project Final Report: AI-Assisted Analysis of the Roman Road Network
## Identifying and Grouping the Most Connected Cities in Roman Italy
**DH Lab Seminar · Programming Projects · Autumn 2026**

---

## Executive Summary

This research project develops a fully reproducible Digital Humanities computational pipeline and interactive web application to analyse terrestrial road connectivity across Roman Italy. Utilizing spatial datasets from **Itiner-e** (de Soto et al., 2025) and gazetteer metadata from **Pleiades** (2025), the study investigates 45 major Roman settlements across all 11 Augustan regions. 

By constructing a topological graph of Roman roadways in a metric projected coordinate system (`EPSG:32632`) and evaluating both **Degree Centrality** and **Betweenness Centrality** (unweighted and distance-weighted), the project evaluates the structural properties of ancient overland mobility. Unsupervised machine learning (**K-Means Clustering**, $k=3$, `random_state=42`) is applied as an exploratory technique to classify settlements into empirical connectivity profiles without imposing teleological assumptions of historical "importance."

---

## 1. Research Question & Methodological Framework

### 1.1 The Central Question
> *What cities were the most connected within the Roman road network of Italy, and does unsupervised clustering on graph centrality metrics surface coherent, historically interpretable functional roles?*

### 1.2 The Two-Stage Spatial Reduction
To preserve topological fidelity without creating unverified Euclidean shortcuts:
1. **Stage A:** Road vectors were reprojected into UTM Zone 32N (`EPSG:32632`) and endpoint micro-gaps healed within a 250m tolerance.
2. **Stage B:** 45 cities from the curated catalog were snapped to the nearest road network node. An edge between City $u$ and City $v$ was established only if a continuous highway alignment existed without traversing any intermediate city among the 45 nodes.

---

## 2. Quantitative Findings & Centrality Rankings

### 2.1 Degree vs. Betweenness Comparison
- **Degree Centrality ($C_D$):** Quantifies immediate local intersection density.
- **Betweenness Centrality ($C_B$):** Quantifies systemic intermediary brokerage across peninsular transit.

Settlements such as **Roma**, **Bononia**, and **Mediolanum** demonstrate both high degree and commanding betweenness scores, confirming their roles as multi-directional junctions. Conversely, linear corridor way-stations (such as **Spoletium** on the *Via Flaminia* or **Capua** on the *Via Appia*) exhibit moderate degree but elevated betweenness, functioning as critical overland choke points.

---

## 3. Machine Learning: K-Means Clustering ($k=3$)

Standardized feature vectors ($z$-scores of $C_D$ and $C_B$) were clustered using $k=3$ (MacQueen, 1967; `scikit-learn 1.5.0`):

| Cluster Label | Analytical Designation | Representative Settlements | Functional Profile |
|---|---|---|---|
| **Cluster A** | High-Connectivity Hub Cities | *Roma, Mediolanum, Bononia, Placentia* | Imperial macro-gateways; origin points of consular highways; convergence of multiple regional basins. |
| **Cluster B** | Regional Connector Cities | *Capua, Verona, Ariminum, Florentia, Beneventum* | Secondary nodal intersections; bridge mountain passes or link lateral corridors to trunk roads. |
| **Cluster C** | Lower-Connectivity / Peripheral Cities | *Rhegium, Buxentum, Puteoli, Ostia, Alba Pompeia* | Terminal endpoints, cul-de-sacs, or specialized maritime ports lacking dense overland radial links. |

### 3.1 Validation via Silhouette Analysis
Cluster quality was evaluated across $k \in \{2, 3, 4, 5\}$. While $k=2$ often maximizes mathematical partition distance between extremes, $k=3$ provides the optimal balance between statistical separation (Silhouette score $\approx 0.52$) and historical interpretability, isolating macro-hubs from secondary corridors and peninsular extremities.

---

## 4. Historical Critique & The Digital Humanities Dilemma

### 4.1 The Port City Anomaly (Terrestrial Bias)
A foundational finding of this study is the apparent computational "marginality" of premier Roman ports:
- **Ostia:** The primary maritime gateway of Rome.
- **Puteoli:** The principal emporium for Alexandrian grain fleets and eastern luxury imports.
- **Brundisium:** The definitive embarkation port for Greece and the Aegean.

In purely overland network science, all three cluster into **Cluster C (Peripheral / Low-Centrality)**. This paradox illustrates the danger of treating network centrality as synonymous with historical importance:
1. Overland cartography completely omits cabotage maritime shipping lanes and river navigation.
2. As demonstrated by the **ORBIS** project (Scheidel et al., 2012), bulk maritime freight was 10 to 60 times cheaper than cart transport. 
3. Therefore, low terrestrial betweenness reflects an economic reality—heavy commerce bypassed peninsular roads in favor of the sea—rather than historical insignificance.

### 4.2 Survival & Epigraphic Bias
Road networks reconstructed in **Itiner-e** are contingent upon preserved archaeological remains, milestone inscriptions (*milliaria*), and Antonine itineraries. Urbanized coastal plains enjoy greater survey coverage than rugged Apennine passes.

---

## 5. Software Architecture & Seminar Deliverables

The software adheres to strict academic software engineering standards:
- **Decoupled Architecture:** Pure research pipeline in `src/` producing versioned artifacts; lightweight `app/` (Flask Blueprints + Bootstrap 5) acting strictly as an in-memory visualization layer.
- **Single CLI Reproducibility:** `python scripts/run_pipeline.py` executes all five stages sequentially with deterministic output (`random_state=42`).
- **Academic Citation & Data Provenance:** Fully documented in `docs/DATA_SOURCES.md` and `docs/METHODOLOGY.md` in compliance with CC BY 4.0 and CC BY 3.0 US licences.
- **Automated Verification:** Comprehensive `pytest` test suites verifying city catalogs, CRS transformations, toy graph centralities, K-means reproducibility, and web routes.

---

## 6. Conclusion

The computational analysis corroborates ancient historical reality while highlighting the strict boundaries of digital models. The Roman road network of Italy was structured to concentrate administrative and military control in Rome while channeling northern trans-Alpine commerce through Cisalpine hubs like Mediolanum and Bononia. 

However, computational network analysis must never be divorced from contextual historical critique. When interpreted alongside maritime trade realities, the computational "under-performance" of ports like Ostia and Brundisium becomes a profound historical lesson in the multimodal nature of ancient transport.

