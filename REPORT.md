# Mineral Prospectivity Modelling Report

**Iron Oxide Copper Gold (IOCG) Deposit Prediction**

## 1. Project Objective

This project develops a Random Forest prototype to rank areas with potential for IOCG mineralisation using geological and geophysical data. Spatial validation evaluates how well the model ranks known deposit locations.

## 2. Data Inventory and Label Construction

The study covers parts of Australia using an approximately 2 km grid. The original CRS is GDA94 (EPSG:4283); modelling uses GDA94 / Australian Albers (EPSG:3577).

**Data inventory**

| Data group | Features |
|---|---:|
| Source (S) | 7 |
| Drivers (D) | 8 |
| Pathways (P) | 5 |
| Deposition (T) | 11 |
| **Total** | **31** |

Of 29 known deposit records, 28 were within raster coverage and mapped to 25 unique positive cells. Osborne was outside coverage.

| Label category | Grid cells |
|---|---:|
| Known positive cells | 25 |
| Unlabelled cells | 191,693 |
| **Total covered cells** | **191,718** |

Known deposit cells were labelled positive; all remaining cells were unlabelled, not confirmed negative.

## 3. Modelling Method

A Random Forest classifier modelled non-linear relationships across 31 geological and geophysical features.

**Spatial-validation settings:** 100 trees, maximum depth 8, minimum leaf samples 2, balanced class weights and a fixed random seed. Sampled unlabelled cells were used during training. A separate final Random Forest generated descriptive prospectivity outputs.

**Scores are relative rankings, not calibrated discovery probabilities, deposit-size estimates or evidence of mineralisation.**

## 4. Spatial Validation and Results

To reduce the risk of nearby locations appearing in both training and testing data, spatial validation used 50 km blocks, holding out each block in turn. The 341 blocks comprised 13 with known positive cells and 328 without. Out-of-fold (OOF) predictions were used for evaluation.

**Random Forest validation**

| Metric | Result |
|---|---:|
| ROC-AUC | 0.9576 |
| PR-AUC | 0.0136 |
| Positives captured in top 5% | 80% |
| Positives captured in top 10% | 84% |
| Positives captured in top 20% | 92% |

ROC-AUC measures ranking separation; PR-AUC is useful for rare positives. Because unlabelled cells are not confirmed barren, these are positive-versus-unlabelled proxy metrics, not conventional classification performance or proof of discovery.

**Comparison with Geoscience Australia (GA) maps**

| Model / map | ROC-AUC | PR-AUC |
|---|---:|---:|
| Random Forest | 0.9576 | 0.0136 |
| GA IOCG_Final | 0.8783 | 0.0019 |
| GA IOCG_C | 0.7963 | 0.0010 |

GA maps were comparison baselines only, not model features or labels.

**Success-rate comparison**

| Area ranked | Random Forest | GA IOCG_Final | GA IOCG_C |
|---|---:|---:|---:|
| Top 5% | 80% | 48% | 36% |
| Top 10% | 84% | 56% | 36% |
| Top 20% | 92% | 80% | 40% |

**Random Forest success-rate curve**

| Area ranked | Positives captured | Capture rate |
|---:|---:|---:|
| 1% | 15/25 | 60% |
| 2% | 18/25 | 72% |
| 5% | 20/25 | 80% |
| 10% | 21/25 | 84% |
| 17% | 23/25 | 92% |
| 22% | 24/25 | 96% |
| 37% | 25/25 | 100% |

All known positives were captured within the top 37% of ranked areas. This reflects recovery of the available deposit inventory, not evidence of undiscovered deposits.

### 4.1 Feature Ablation Analysis

Each feature group was removed in turn to assess its effect.

| Experiment | ROC-AUC | PR-AUC |
|---|---:|---:|
| All features | 0.9576 | 0.0136 |
| Without Source (S) | 0.9424 | 0.0111 |
| Without Drivers (D) | 0.9306 | 0.0108 |
| Without Pathways (P) | 0.9555 | 0.0148 |
| Without Deposition (T) | 0.9682 | 0.0120 |

Removing Drivers caused the largest ROC-AUC decrease. Removing Source reduced both metrics. These results describe model behaviour, not geological causation, and are uncertain given the small positive sample.

## 5. Top 10 High-Ranking Unlabelled Targets

The following are the ten highest-scoring unlabelled cells in the OOF prediction file. They are investigation candidates, not confirmed deposits.

| Rank | Cell ID | Longitude | Latitude | Score |
|---:|---|---:|---:|---:|
| 1 | c_129_-1044 | 134.4754 | -19.4637 | 0.9978 |
| 2 | c_127_-1046 | 134.4379 | -19.5004 | 0.9978 |
| 3 | c_128_-1044 | 134.4563 | -19.4641 | 0.9978 |
| 4 | c_129_-1040 | 134.4740 | -19.3917 | 0.9978 |
| 5 | c_128_-1040 | 134.4549 | -19.3920 | 0.9978 |
| 6 | c_127_-1039 | 134.4354 | -19.3744 | 0.9978 |
| 7 | c_130_-1041 | 134.4934 | -19.4093 | 0.9978 |
| 8 | c_129_-1041 | 134.4743 | -19.4097 | 0.9978 |
| 9 | c_129_-1042 | 134.4747 | -19.4277 | 0.9942 |
| 10 | c_129_-1043 | 134.4751 | -19.4457 | 0.9942 |

These cells form one geographically close cluster within the same 50 km block, not ten independent targets. The AI analyst selects up to five spatially separated candidates, at least 10 km from known deposits and previously selected candidates. Its shortlist may differ from this table.

SHAP explanations for five high-ranking cells identified these contributing features across the explained cells: **P2a, S5, S2, S4, T1a, P3, D1b, D1c and D3**. These explain model behaviour for selected cells, not geological causation or every grid cell.

## 6. Failure Analysis and Limitations

Some known positive cells received low OOF scores:

| Cell ID | OOF score |
|---|---:|
| c_411_-1144 | 0.1201 |
| c_422_-1098 | 0.1943 |
| c_72_-1071 | 0.2390 |
| c_86_-1073 | 0.3203 |
| c_109_-1054 | 0.4623 |

The model did not rank every known deposit highly. Possible reasons include limited positive examples, geological differences, input-layer limitations and learning from unlabelled data. These are not confirmed causes for individual cells.

**Key limitations:**
1. Only 25 unique positive cells were available.
2. Unlabelled cells may contain undiscovered deposits.
3. Results depend on input-data quality and coverage.
4. Feature importance and SHAP explain model behaviour, not geological causation.
5. Scores are not calibrated probabilities or deposit-size estimates.
6. Cell-specific SHAP explanations are available only for selected saved cells.
7. Per-cell coverage flags and confidence estimates are not implemented. Bootstrap uncertainty describes overall capture-rate uncertainty, not individual-cell confidence.

## 7. Conclusion and Next Steps

Under 50 km spatial validation, the Random Forest achieved **0.9576 ROC-AUC** and captured **80% of known positives in the top 5%**. It outperformed the supplied GA maps on the reported evaluation metrics.

The model is an exploration-support ranking tool, not proof of mineralisation.

**Next steps:** Review high-ranking clusters with geological experts, investigate low-scoring known deposits, add verified examples, test independent areas and improve cell-level explanations.
