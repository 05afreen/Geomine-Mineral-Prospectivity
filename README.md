# GeoMine â€“ Mineral Prospectivity Mapping

## Ecomine Take-Home Assignment â€“ AI/ML Track

## 1. Project Overview

GeoMine is an exploratory machine learning project developed to identify and rank areas that may have potential for Iron Oxide Copper Gold (IOCG) mineralisation.

The main goal is to use available geological and geophysical information to help exploration teams identify locations that may deserve further geological investigation.

The project uses raster-based geological features and known IOCG deposit locations to build a grid-based machine learning dataset. A Random Forest model then assigns a prospectivity score to each covered grid cell.

The model results are made available through a FastAPI backend and an interactive web map built with HTML, CSS, JavaScript and Leaflet.

The project also includes spatial validation, comparison with Geoscience Australia prospectivity maps, feature importance analysis, feature-group ablation, SHAP-based explanations, an interactive exploration dashboard and an AI Analyst.

The AI Analyst answers supported project-related questions using the available model results and project data. It is designed to provide evidence-based answers and acknowledge when information is unavailable.

For additional technical details, see:
- [System Architecture](ARCHITECTURE.md)
- [Technical Report](REPORT.md)
- [PDF Report](REPORT.pdf)
- [AI Usage Documentation](AI_USAGE.md)
- [Project Development Log](reports/PROJECT_DEVELOPMENT_LOG.md)

**Important:** The model score is an exploration screening indicator. It is not a confirmed mineral discovery and must not be interpreted as a calibrated probability of finding a deposit.

---

## Project at a Glance

| Item | Result |
|---|---|
| Study area | IOCG region, Australia |
| Modelling grid | 2 km |
| Input features | 31 raster-based features |
| Covered grid cells | 191,718 |
| Known positive cells | 25 |
| Machine learning model | Random Forest |
| Spatial validation | 50 km spatial blocks |
| Spatial blocks | 341 |
| Proxy ROC-AUC | 0.9576 |
| Proxy PR-AUC | 0.0136 |
| Capture at top 5% | 80% |
| Capture at top 10% | 84% |
| Capture at top 20% | 92% |

**Important:** These are exploratory proxy evaluation results. Unlabelled cells are not confirmed negative locations, and model scores are not calibrated deposit probabilities.

## Quick Start

**Requirements:** Python 3.11 and the project files from this repository.

From the project root, open PowerShell.

**1. Create and activate a virtual environment** (skip creation if `.venv` already exists):

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**2. Install application dependencies:**

```powershell
python -m pip install -r requirements.txt
```

**3. Start the API** in the first terminal:

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

**4. Start the frontend** in a second terminal, from the project root:

```powershell
python -m http.server 5500 --directory frontend
```

Open the dashboard at `http://127.0.0.1:5500`.

Useful links:

- API health: `http://127.0.0.1:8000/health`
- API documentation: `http://127.0.0.1:8000/docs`
- Project metadata: `http://127.0.0.1:8000/meta`

Keep both terminals running while using the dashboard.

## 2. Project Objectives

The main objectives of this project are:

1. Understand and explore the supplied IOCG datasets.
2. Prepare geological and geophysical information for machine learning.
3. Create a consistent 2 km modelling grid.
4. Map known IOCG deposits to grid cells.
5. Handle the limited number of known positive locations and the large unlabelled population carefully.
6. Train a Random Forest classification model.
7. Evaluate the model using spatial block validation.
8. Compare the model with the supplied Geoscience Australia prospectivity maps.
9. Understand model behaviour using feature importance, ablation and SHAP.
10. Make the results accessible through an API and an interactive map.

---

## 3. Data Sources

The assignment supplied multiple datasets and supporting files.

The main source files used during the project included:

- `149917_01_1.xlsx`
- `130587_00_1.zip`
- `IOCG_Input_Data.gdb`
- `IOCG_Prospectivity.gdb`

The geodatabases contained the spatial information used to prepare the modelling features and comparison layers.

The project separates the original data, processed results and trained model files so that the different stages of the work can be understood.

### 3.1 Data exploration

I started by checking the available files, data formats, geospatial layers, spatial coverage and feature information.

Two Jupyter notebooks were created for the initial work:

- `01_environment_check.ipynb` â€“ used to check the modelling environment and required libraries.
- `02_data_exploration.ipynb` â€“ used to explore the available datasets and their contents.

The exploration helped identify the raster-based features and understand the available spatial coverage.

### 3.2 Feature groups

The final modelling work used 31 raster-based input features.

For easier understanding, I grouped them into four feature families:

| Feature family | Meaning used in this project | Number of features |
|---|---|---:|
| S | Source | 7 |
| D | Drivers | 8 |
| P | Pathways | 5 |
| T | Deposition | 11 |
| **Total** | | **31** |

The original feature names were retained in the modelling dataset.

The feature groups were also used later for the ablation analysis.

---

## 4. Data Preparation and Grid Creation

### 4.1 Study area

The study area covered the available IOCG data within this geographic extent:

- Longitude: 130.25Â° E to 142.12Â° E
- Latitude: 13.11Â° S to 22.55Â° S

The original spatial reference was GDA94 (EPSG:4283).

For the modelling grid, I used EPSG:3577, the Australian Albers projected coordinate system.

A projected coordinate system is useful for this work because it allows distances and grid dimensions to be represented in metres.

### 4.2 Creating the 2 km grid

I used a grid resolution of 2 km.

Each grid cell represents approximately 4 square kilometres.

The reference grid contained 207,452 cells.

However, the supplied raster layers covered only 191,718 cells.

The remaining 15,734 cells were outside the available raster coverage.

I kept cells outside the raster coverage separate rather than assigning them a zero score. A cell without available input data should not automatically be treated as an area with low mineral potential.

### 4.3 Preparing the model features

I prepared the 31 raster feature values for the covered grid cells.

The final covered feature dataset contained:

- 191,718 covered grid cells.
- 31 input features.
- No missing feature values in the final covered feature dataset.
- No duplicate grid cell IDs.

These feature values were used for model training and prediction.

### 4.4 Known IOCG deposits and labels

The supplied deposit locations were used to identify known positive grid cells.

The deposit inventory contained 29 deposit records within the study area.

The spatial mapping results were:

| Item | Count |
|---|---:|
| Deposit records in the study area | 29 |
| Deposit records within raster coverage | 28 |
| Deposit records outside raster coverage | 1 |
| Unique known positive grid cells | 25 |

One deposit, Osborne, was outside the available raster coverage.

The 28 covered deposit records mapped to 25 unique positive cells because some deposit records shared the same grid cell.

The final label counts were:

| Label category | Number of cells |
|---|---:|
| Known positive cells | 25 |
| Unlabelled cells | 191,693 |
| **Total covered cells** | **191,718** |

### 4.5 Positive-unlabelled data

One important challenge was that only a small number of known positive cells were available.

The other cells did not have a known deposit label. However, this does not mean that they are confirmed negative locations.

Some unlabelled cells may contain undiscovered deposits.

For this reason, I treated the problem as a positive-unlabelled learning problem rather than assuming that every unlabelled cell was a true negative.

---

## 5. Machine Learning Approach

### 5.1 Why Random Forest?

I selected Random Forest as the main machine learning model.

The reasons for choosing it were:

- It can work with multiple input features.
- It can learn non-linear relationships.
- It can handle different geological indicators.
- It provides feature importance values.
- It is practical for an initial mineral prospectivity prototype.

### 5.2 Training approach

The dataset contained only 25 known positive cells compared with 191,693 unlabelled cells.

Training directly with the entire unlabelled population would create a very large imbalance and would also require making an unsafe assumption that all unlabelled cells are negative.

Instead, I used a sampled-unlabelled approach.

For each spatial validation fold:

1. The positive cells in the training portion were identified.
2. Up to five unlabelled cells were sampled for each positive cell.
3. The Random Forest model was trained using the positive and sampled-unlabelled examples.
4. The held-out spatial block was scored.
5. The process was repeated across the spatial blocks to produce out-of-fold predictions.

### 5.3 Spatial validation model settings

The main settings used during spatial validation were:

| Parameter | Value |
|---|---|
| Model | RandomForestClassifier |
| Number of trees | 100 |
| Maximum depth | 8 |
| Minimum samples per leaf | 2 |
| Maximum features | sqrt |
| Class weighting | balanced_subsample |
| Random seed | 2026 + fold number |

### 5.4 Final descriptive model

After the spatial validation work, I trained a final descriptive Random Forest model using all 25 known positive cells and 125 sampled unlabelled cells.

Its settings were:

| Parameter | Value |
|---|---|
| Model | RandomForestClassifier |
| Number of trees | 300 |
| Maximum depth | 8 |
| Minimum samples per leaf | 2 |
| Maximum features | sqrt |
| Class weighting | balanced_subsample |
| Random seed | 2026 |
| Positive training cells | 25 |
| Sampled unlabelled training cells | 125 |
| Input features | 31 |

The final model artifacts are stored in:

`data/models/model_artifacts/`

The files are:

- `random_forest_model.joblib`
- `feature_columns.json`
- `model_info.json`

**Important:** The final model produces a model score based on the sampled training setup. The score is not a calibrated probability of mineral discovery.

---

## 6. Spatial Block Validation

### 6.1 Why spatial validation?

A normal random train-test split can produce overly optimistic results when nearby locations have similar geological characteristics.

Nearby grid cells may share geological information. If they are randomly divided between training and testing, the model may be evaluated on locations that are very similar to locations it has already seen.

To reduce this issue, I used spatial block validation.

### 6.2 Validation setup

The study area was divided into spatial blocks of 50 km.

The validation setup contained:

| Item | Count |
|---|---:|
| Total spatial blocks | 341 |
| Blocks containing positive cells | 13 |
| Blocks without positive cells | 328 |
| Spatial block size | 50 km |

Each block was held out for validation while the model was trained using the other blocks.

This produced out-of-fold predictions for the covered grid cells.

The purpose was to check how well the model ranked known positive locations when their spatial block was not used for training.

### 6.3 Validation limitations

Only 25 unique positive cells were available, and these were spread across 13 spatial blocks.

This is a small number of positive examples.

The validation results should therefore be treated as exploratory. They do not prove that the model will perform equally well in every new exploration region.

---

## 7. Model Evaluation

The Random Forest model was evaluated using its spatial out-of-fold predictions.

### 7.1 Main evaluation metrics

| Metric | Result |
|---|---:|
| Proxy ROC-AUC | 0.9576 |
| Proxy PR-AUC | 0.0136 |
| Known positive cells | 25 |
| Total covered cells | 191,718 |

The ROC-AUC result indicates that the model ranked the known positive cells relatively well against the unlabelled population used for evaluation.

The PR-AUC is much lower, which is important to consider because the number of known positive cells is very small compared with the full study area.

These are proxy metrics. The unlabelled population is not a confirmed negative population.

### 7.2 Capture rate

I also checked how many known positive cells were captured when selecting the highest-scoring parts of the study area.

| Selected area | Cells selected | Known positive cells captured | Capture rate |
|---|---:|---:|---:|
| Top 5% | 9,586 | 20 | 80% |
| Top 10% | 19,172 | 21 | 84% |
| Top 20% | 38,344 | 23 | 92% |

For example, selecting the top 5% of covered cells captured 20 out of the 25 known positive cells.

This type of result can help an exploration team understand how much of the known deposit inventory is captured when prioritising only part of a large study area.

It does not prove that the selected locations contain undiscovered deposits.

### 7.3 Comparison with Geoscience Australia maps

I compared the Random Forest results with the supplied Geoscience Australia (GA) prospectivity maps.

The GA maps were used only as comparison baselines. They were not used as model input features or training labels.

| Method | Proxy ROC-AUC | Proxy PR-AUC |
|---|---:|---:|
| Random Forest | 0.9576 | 0.0136 |
| GA IOCG_Final | 0.8783 | 0.0019 |
| GA IOCG_C | 0.7963 | 0.0010 |

The capture rate comparison was:

| Method | Top 5% area | Top 10% area | Top 20% area |
|---|---:|---:|---:|
| Random Forest | 80% | 84% | 92% |
| GA IOCG_Final | 48% | 56% | 80% |
| GA IOCG_C | 36% | 36% | 40% |

In this evaluation, the Random Forest model produced higher proxy ROC-AUC and PR-AUC values than the two comparison maps.

This comparison is based on the available known deposit inventory and the common covered study area. It should not be treated as independent proof of model performance.

---

## 8. Feature Importance

I examined the feature importance values from the final Random Forest model to understand which input features contributed most to the model.

The top 10 features were:

| Rank | Feature | Importance |
|---:|---|---:|
| 1 | D3_norm_int | 18.25% |
| 2 | P3_norm_int | 16.66% |
| 3 | P2a_norm_int | 14.99% |
| 4 | S6_norm_int | 8.27% |
| 5 | S4_norm_int | 5.40% |
| 6 | S5_norm_int | 5.26% |
| 7 | T1a_norm_int | 4.54% |
| 8 | S2_norm_int | 4.20% |
| 9 | P4_norm_int | 4.12% |
| 10 | D1b_norm_int | 3.10% |

The three highest-ranked features were D3, P3 and P2a.

These values provide an initial understanding of which input layers the model relied on most.

However, Random Forest impurity-based feature importance can be affected by correlated features. Feature importance does not prove that a feature causes mineralisation.

---

## 9. Feature Group Ablation Analysis

I performed an ablation analysis to understand how the model results changed when one feature family was removed at a time.

The original model was compared with four experiments:

- Without S features.
- Without D features.
- Without P features.
- Without T features.

The results were:

| Experiment | ROC-AUC | PR-AUC | Capture at 5% | Capture at 10% | Capture at 20% |
|---|---:|---:|---:|---:|---:|
| Original model | 0.9576 | 0.0136 | 80% | 84% | 92% |
| Without S | 0.9424 | 0.0111 | 84% | 92% | 92% |
| Without D | 0.9306 | 0.0108 | 76% | 84% | 84% |
| Without P | 0.9555 | 0.0148 | 72% | 76% | 96% |
| Without T | 0.9682 | 0.0120 | 84% | 88% | 96% |

Removing the D feature family caused a noticeable reduction in ROC-AUC and capture at 20%.

The results for P and T were mixed. For example, removing T increased ROC-AUC but reduced PR-AUC.

This shows that the effect of a feature family depends on the metric being considered.

The results are exploratory and should be checked again with more known deposit locations and repeated validation experiments.

---

## 10. Model Explainability Using SHAP

I also explored model explanations using SHAP to understand why selected cells received their scores.

The analysis included selected known positive cells and selected high-scoring unlabelled cells.

### 10.1 Selected high-scoring unlabelled cells

The five selected high-scoring unlabelled cells were:

- `c_127_-1046`
- `c_129_-1040`
- `c_128_-1040`
- `c_130_-1041`
- `c_129_-1041`

Their model scores were approximately 0.9978.

These scores are model outputs, not confirmed probabilities of finding a deposit.

### 10.2 Known positive and unlabelled cell comparison

The SHAP comparison showed that P2a, P3 and S5 appeared among the important contributors in both selected groups.

T1a and S4 showed stronger average SHAP contributions in the selected known positive cells.

S2 was more prominent in the selected high-scoring unlabelled cells.

This provides an initial view of how the model behaves for the selected cells.

The analysis used a small number of selected cells and fold-specific models. It should not be treated as a general geological rule or causal explanation.

---

## 11. Backend Development and API

I developed a FastAPI backend to make the trained Random Forest model, processed results, exploration targets and analysis outputs accessible through API endpoints.

The backend is implemented in:
- `app/main.py` â€“ API routes, model loading, predictions and data access.
- `app/analyst.py` â€“ AI Analyst logic and project-data tools.

### 11.1 API endpoints

| Endpoint | Method | Purpose |
|---|---|---|
| `/` | GET | Returns basic API information |
| `/health` | GET | Checks backend and model status |
| `/features` | GET | Retrieves model feature information |
| `/predict` | POST | Generates a prospectivity score from supplied feature values |
| `/map-data` | GET | Provides data for the interactive map |
| `/layers/prospectivity` | GET | Retrieves prospectivity layer data |
| `/targets` | GET | Retrieves ranked exploration target candidates |
| `/meta` | GET | Provides project and model metadata |
| `/cell` | GET | Retrieves information about a grid cell |
| `/explain` | GET | Retrieves available model explanation information |
| `/ask` | POST | Accepts project-related questions for the AI Analyst |


### 11.2 Interactive API documentation

FastAPI provides automatically generated API documentation.

After starting the backend, these endpoints are available:

- API root: `http://127.0.0.1:8000/`
- Health check: `http://127.0.0.1:8000/health`
- Project metadata: `http://127.0.0.1:8000/meta`
- Interactive Swagger documentation: `http://127.0.0.1:8000/docs`

### 11.3 Backend validation

The local backend was tested successfully.

The health endpoint returned:

| Check | Result |
|---|---|
| API status | Healthy |
| Model loaded | True |
| Feature count | 31 |
| Model type | RandomForestClassifier |

The metadata, exploration targets and AI Analyst endpoints were also exercised during local validation.
## 12. Frontend and Interactive Exploration Dashboard

I developed a browser-based dashboard using HTML, CSS, JavaScript and Leaflet.

The frontend is implemented in:

`frontend/index.html`

It communicates with the FastAPI backend to display the processed prospectivity results and exploration information.

### 12.1 Interactive prospectivity map

The map provides a geographical view of the available prospectivity results and known IOCG deposit locations.

It helps users explore the spatial distribution of model scores and understand where the model identifies relatively higher-ranked areas.

### 12.2 Exploration target candidates

The dashboard retrieves ranked exploration candidates through the `/targets` API endpoint.

The target selection uses the following criteria:

- Candidates are at least 10 km from known IOCG deposits.
- Selected candidates are at least 10 km apart from one another.
- Candidates are ranked using spatial out-of-fold Random Forest scores.

These are unlabelled exploration candidates, not confirmed mineral discoveries.

### 12.3 Cell information and explanations

The backend provides cell information and available explanation outputs through the `/cell` and `/explain` endpoints.

These endpoints allow the application to retrieve information about selected grid cells and display the explanations available in the saved project outputs.

Cell-specific explanations are not available for every location.

### 12.4 Manual prediction

The frontend includes a feature input section that sends feature values to the `/predict` endpoint.

This demonstrates how the saved Random Forest model can generate a score from supplied feature values.

Test inputs should not be confused with real geological observations.

### 12.5 Application architecture

The frontend communicates with the FastAPI backend, which accesses the saved model artifacts and processed project outputs.

For the complete workflow, see [ARCHITECTURE.md](ARCHITECTURE.md).
---

## 13. AI Analyst and Grounded Question Answering

The project includes an AI Analyst that allows users to ask questions about the mineral prospectivity results in natural language.

The AI Analyst is implemented in:

`app/analyst.py`


It connects question answering with project-data tools so that supported answers can be based on actual project outputs rather than unsupported assumptions.

### 13.1 What the AI Analyst can do

The AI Analyst supports questions about:

- Prospectivity scores for selected locations.
- Model evaluation metrics.
- Spatial cross-validation results.
- Ranked exploration targets.
- Comparison between selected geographical areas.
- Available feature importance and SHAP results.
- Comparison with the supplied Geoscience Australia baseline metrics.

### 13.2 Grounded answers and limitations

The analyst is designed to distinguish between information available in the project and information that is not available.

For example, it does not invent:
- Drill-hole counts when drilling data is unavailable.
- Current commodity prices.
- Cell-specific explanations when no local SHAP result is available.
- Cell-specific coverage or confidence values when these are not implemented.
- Deposit probabilities or tonnage estimates from uncalibrated ranking scores.

The Random Forest score is a relative prospectivity ranking, not a calibrated probability of mineral discovery.

### 13.3 AI Analyst evaluation

I created an evaluation script to test the AI Analyst against 10 project-related questions based on the assignment's acceptance criteria.

The evaluation checks whether the analyst:
- Retrieves project metrics and location scores from available project-data tools.
- Provides ranked exploration targets with coordinates, scores and selection reasons.
- Answers questions about spatial validation and regional comparisons.
- Distinguishes global feature importance from cell-specific explanations.
- Refuses to invent information that is not available in the dataset.
- Explains that prospectivity scores are relative ranking scores, not calibrated deposit probabilities.

**Evaluation results**

| Evaluation result | Count |
|---|---:|
| Total questions | 10 |
| Passed | 10 |
| Failed | 0 |
| Errors | 0 |

All 10 evaluation cases passed.

Six evaluation cases tested whether the analyst would correctly acknowledge unavailable or unsupported information. These included cell-specific SHAP explanations, drilling data, current copper prices, cell-specific coverage information, cell-level GA comparisons and calibrated deposit probabilities or tonnage estimates. These cases passed because the analyst acknowledged the limitations rather than inventing answers.

The evaluation result demonstrates that the analyst behaved as expected on these 10 test cases. It does not establish that every possible question will be answered correctly.

The full question transcripts and evaluation notes are available in `eval/summary.md` and `eval/results.json`.


### 13.4 Evaluation files

The evaluation files are stored in the `eval/` directory.

| File | Purpose |
|---|---|
| `run_eval.py` | Runs the 10 AI Analyst evaluation questions |
| `results.json` | Stores the evaluation results |
| `summary.md` | Contains the evaluation summary, answers and question transcripts |

Run the evaluation from the project root after starting the backend:

```powershell
python -m eval.run_eval
```

The evaluation uses the locally configured AI Analyst. If the local language model is unavailable, the evaluation may not complete successfully.

## 14 Technical Challenges

### 14.1 Windows geospatial library restrictions

I initially worked on setting up the required Python environment on a Windows laptop using Python 3.11.

During installation and import checks, I encountered DLL loading errors involving compiled geospatial and data-science libraries.

The error indicated that Windows Application Control was blocking some compiled files.

I checked the Python version, package installation and Windows security status.

Because the laptop was a company device, I did not want to disable or bypass its security policies.

Instead, I used Google Colab for the geospatial data preparation and modelling work.

This allowed me to use the required geospatial libraries without changing the laptop's security settings.

### 14.2 Large geospatial files

The supplied geodatabases contained large spatial files.

Some extracted geodatabase table files were close to 490 MB.

This required attention to storage, processing time and the available spatial coverage.

I kept the raw datasets separate from the processed results and model artifacts.

### 14.3 Limited known positive locations

Only 25 unique covered grid cells were identified as positive.

The remaining cells were unlabelled, not confirmed negative.

This created a significant class imbalance and required careful handling during training and evaluation.

### 14.4 Avoiding misleading validation

Nearby grid cells can share similar geological characteristics.

I therefore used 50 km spatial blocks rather than relying only on a random train-test split.

This was intended to provide a more realistic evaluation of the model's ability to rank known positive locations in held-out spatial areas.

### 14.5 Connecting the model to an application

After the modelling work, I connected the saved model artifacts to FastAPI and built a frontend map.

This allowed the project to demonstrate the results through an application rather than only through notebooks and CSV files.

---
## 15. Project Structure

The repository is organised into application code, model artifacts, processed analysis outputs, evaluation files, notebooks and documentation.

```text
geomine-mineral-prospectivity/
â”‚
â”œâ”€â”€ app/
â”‚   â”œâ”€â”€ main.py
â”‚   â””â”€â”€ analyst.py
â”‚
â”œâ”€â”€ data/
â”‚   â”œâ”€â”€ models/
â”‚   â”‚   â””â”€â”€ model_artifacts/
â”‚   â”‚       â”œâ”€â”€ random_forest_model.joblib
â”‚   â”‚       â”œâ”€â”€ feature_columns.json
â”‚   â”‚       â””â”€â”€ model_info.json
â”‚   â”‚
â”‚   â””â”€â”€ processed/
â”‚       â”œâ”€â”€ known_iocg_deposits.csv
â”‚       â”œâ”€â”€ random_forest_oof_predictions.csv
â”‚       â”œâ”€â”€ random_forest_oof_prospectivity_2km.tif
â”‚       â”œâ”€â”€ random_forest_metrics.csv
â”‚       â”œâ”€â”€ random_forest_capture_rates.csv
â”‚       â”œâ”€â”€ random_forest_feature_importance.csv
â”‚       â”œâ”€â”€ ml_vs_ga_metrics.csv
â”‚       â”œâ”€â”€ ml_vs_ga_capture_comparison.csv
â”‚       â”œâ”€â”€ baseline_vs_ablation_comparison.csv
â”‚       â””â”€â”€ SHAP, uncertainty and other analysis outputs
â”‚
â”œâ”€â”€ eval/
â”‚   â”œâ”€â”€ run_eval.py
â”‚   â”œâ”€â”€ results.json
â”‚   â””â”€â”€ summary.md
â”‚
â”œâ”€â”€ frontend/
â”‚   â””â”€â”€ index.html
â”‚
â”œâ”€â”€ notebooks/
â”‚   â”œâ”€â”€ 01_environment_check.ipynb
â”‚   â””â”€â”€ 02_data_exploration.ipynb
â”‚
â”œâ”€â”€ reports/
â”‚   â””â”€â”€ PROJECT_DEVELOPMENT_LOG.md
â”‚
â”œâ”€â”€ AI_USAGE.md
â”œâ”€â”€ ARCHITECTURE.md
â”œâ”€â”€ REPORT.md
â”œâ”€â”€ REPORT.pdf
â”œâ”€â”€ README.md
â”œâ”€â”€ Dockerfile
â”œâ”€â”€ docker-compose.yml
â”œâ”€â”€ .dockerignore
â”œâ”€â”€ .env.example
â”œâ”€â”€ .gitignore
â”œâ”€â”€ requirements.txt
â””â”€â”€ requirements-colab.txt
```

**Directory explanation**

- `app/` â€“ FastAPI backend, model-serving routes and AI Analyst logic.
- `data/models/` â€“ saved Random Forest model and its metadata.
- `data/processed/` â€“ processed deposit inventory, predictions, evaluation metrics, comparisons and explanation outputs.
- `eval/` â€“ AI Analyst evaluation script, results and transcripts.
- `frontend/` â€“ interactive browser-based dashboard.
- `notebooks/` â€“ environment checks and initial data exploration.
- `reports/` â€“ project development log.
- `ARCHITECTURE.md` â€“ end-to-end system architecture.
- `REPORT.md` and `REPORT.pdf` â€“ technical project report.
- `AI_USAGE.md` â€“ documentation of AI-assisted development.
- `Dockerfile` and `docker-compose.yml` â€“ container configuration.
- `.env.example` â€“ example environment configuration.

The original large datasets in `data/raw/` are excluded from the Git repository. The processed outputs and model artifacts required by the application are included.

---

## 16. Main Output Files

### 16.1 Model artifacts

Location:

`data/models/model_artifacts/`

Files:

- `random_forest_model.joblib` â€“ saved final Random Forest model.
- `feature_columns.json` â€“ expected model input feature names and order.
- `model_info.json` â€“ model settings and training information.

### 16.2 Processed results

Location:

`data/processed/`

The main analysis outputs include:

- `known_iocg_deposits.csv`
- `random_forest_metrics.csv`
- `random_forest_capture_rates.csv`
- `random_forest_oof_predictions.csv`
- `random_forest_oof_prospectivity_2km.tif`
- `random_forest_feature_importance.csv`
- `ml_vs_ga_metrics.csv`
- `ml_vs_ga_capture_comparison.csv`
- `baseline_vs_ablation_comparison.csv`
- `random_forest_success_rate_curve.csv`
- `final_shap_explanation_summary.csv`
- `local_shap_explanations_known_positives.csv`
- `local_shap_explanations_top5_unlabelled.csv`
- `shap_known_vs_unlabelled_comparison.csv`
- `spatial_block_bootstrap_uncertainty.csv`

These files contain the analysis outputs used in the modelling report and evaluation.

---

## 17. Installation and Running the Application

The project uses separate environments for local application serving and geospatial modelling.

The local Windows environment is used for the FastAPI backend and frontend. Google Colab was used for geospatial modelling because of the Windows Application Control restrictions encountered on the laptop.

### 17.1 Requirements

The local application requirements are listed in:

`requirements.txt`

The geospatial and modelling environment requirements are listed separately in:

`requirements-colab.txt`

### 17.2 Start the backend

Open PowerShell in the project root directory.

Activate the virtual environment if it is not already active:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install the local application requirements if needed:

```powershell
python -m pip install -r requirements.txt
```

Start FastAPI:

```powershell
python -m uvicorn app.main:app --reload
```

The backend will be available at:

`http://127.0.0.1:8000`

The interactive API documentation is available at:

`http://127.0.0.1:8000/docs`

### 17.3 Start the frontend

Open a second PowerShell terminal in the project root directory.

Run:

```powershell
python -m http.server 5500 --directory frontend
```

Open the frontend in a browser:

`http://127.0.0.1:5500`

Keep both terminals running while using the application.

### 17.4 Geospatial modelling environment

The geospatial modelling environment uses the packages listed in:

`requirements-colab.txt`

The modelling work was performed in Google Colab to avoid changing the security settings of the company laptop.

The local application requirements and the Colab modelling requirements serve different purposes and should not be treated as one identical environment.

### 17.5 Docker configuration

The repository includes a `Dockerfile`, `docker-compose.yml` and `.dockerignore` for container-based deployment.

The intended configuration provides:
- A FastAPI backend service.
- A frontend service served through Nginx.
- Port mappings for accessing the application locally.
- Environment-based configuration for the optional local Ollama connection.

**Validation note:** Docker execution could not be verified in the development environment because the Docker Desktop Linux engine was unavailable. The Docker configuration is included in the repository, but a successful container build and end-to-end Docker run have not been confirmed.

The locally running FastAPI backend and frontend were tested separately without Docker.

---

## 18. Limitations

The project has several limitations.

1. **Small positive dataset:** Only 25 unique covered grid cells were labelled as positive.
2. **Unlabelled population:** Cells without known deposits are not confirmed negative locations.
3. **Model score:** The output is not a calibrated probability of finding a deposit.
4. **Spatial coverage:** The model was evaluated on 191,718 cells covered by the input raster layers.
5. **Spatial validation:** Only 13 of the 341 spatial blocks contained known positive cells.
6. **Feature importance:** Random Forest impurity-based importance can be affected by correlated features.
7. **SHAP interpretation:** The selected-cell explanations are based on a small number of cells and should not be treated as general geological rules.
8. **External validation:** The model has not been independently validated using a separate deposit inventory or a new exploration region.
9. **Exploration confirmation:** High-scoring locations require geological review and field investigation.
10. **Prototype status:** The application is an exploratory prototype and is not a production exploration decision system.

---

## 19. Future Improvements

The project provides an initial end-to-end mineral prospectivity prototype. The following improvements would make it more reliable and useful for further exploration work:

- Collect more verified IOCG deposit locations to improve the available training evidence.
- Improve the positive-unlabelled learning approach and investigate alternative PU strategies.
- Test additional machine learning models and compare their spatial validation performance.
- Repeat spatial validation using different spatial block arrangements.
- Improve uncertainty estimates and introduce per-cell data coverage indicators.
- Extend cell-specific explanations and validate that feature contributions are consistent with model outputs.
- Improve the target-ranking process using additional geological review criteria.
- Build a fully reproducible pipeline from the original data downloads to the final model and reports.
- Add automated tests for API scoring, explanation logic and application behaviour.
- Improve the AI Analyst's coverage of cell-specific explanations, data coverage and comparisons with the GA baseline.
- Improve deployment documentation and validate the Docker setup on a machine with a working Docker environment.

These are proposed improvements and should not be confused with functionality already implemented in the current prototype.
---

## 20. Conclusion

This project demonstrates an exploratory mineral prospectivity workflow using the available IOCG datasets.

I explored the supplied data, prepared 31 raster-based input features, created a 2 km modelling grid, mapped known deposit locations to positive cells and trained a Random Forest model.

I evaluated the model using 50 km spatial blocks and compared its results with the supplied Geoscience Australia prospectivity maps.

The spatial out-of-fold results produced a proxy ROC-AUC of 0.9576. The model captured 80% of known positive cells within the top 5% of covered grid cells.

I also performed feature importance analysis, feature-group ablation and SHAP-based explanations to better understand model behaviour.

Finally, I connected the saved model and results to a FastAPI backend and developed an interactive map interface to make the results easier to explore.

The main learning from this project is that mineral prospectivity modelling is not only about achieving a high evaluation score. Data quality, unlabelled locations, spatial validation, model explanations and limitations are equally important.

GeoMine is an initial decision-support prototype. It can help prioritise locations for further geological investigation, but it cannot replace expert geological interpretation or field verification.

---

## 21. Data Attribution

Contains data from Geoscience Australia, licensed under CC BY 4.0.
