# GeoMine – System Architecture

## 1. End-to-End Workflow

```mermaid
flowchart TD
    A["Geoscience Australia Raster Layers"] --> B["Geospatial Data Preparation"]
    B --> C["2 km Grid and 31 Geological Features"]

    D["Known IOCG Deposit Inventory"] --> E["Positive-Unlabelled Labels"]
    C --> F["Positive-Unlabelled Training"]
    E --> F

    F --> G["Random Forest Model"]
    G --> H["50 km Spatial Block Validation"]
    H --> I["Out-of-Fold Predictions and Evaluation"]

    J["GA Prospectivity Map"] --> K["Independent GA Baseline Evaluation"]
    I --> K

    I --> L["Model Outputs, Metrics and Explanations"]
    L --> M["FastAPI Backend"]

    M --> N["Interactive Dashboard and Map"]
    M --> O["AI Analyst API"]
    O --> P["Grounded Data Tools"]
    P --> L
    O -. "Optional local LLM" .-> Q["Ollama"]

    N --> R["Exploration Target Review"]
```

## 2. Main Components

| Component | Responsibility |
|---|---|
| Data preparation | Processes geological raster and vector data |
| Feature engineering | Creates a 2 km grid with 31 geological features |
| Label preparation | Creates positive-unlabelled training labels from known IOCG deposits |
| Machine learning | Trains the Random Forest model |
| Spatial validation | Evaluates predictions using 50 km spatial blocks |
| GA baseline | Independently evaluates Geoscience Australia's prospectivity layers |
| Model outputs | Stores predictions, metrics, feature importance and explanations |
| FastAPI | Provides model, cell, target, layer and analyst endpoints |
| Frontend | Displays the prospectivity map, scores and exploration targets |
| AI Analyst | Answers supported questions using grounded project data tools |
| Ollama | Provides optional local language-model responses |

## 3. Important Design Decisions

- Geoscience Australia's prospectivity map is used as an independent baseline, not as a machine-learning input.
- Known IOCG deposits are used for positive-unlabelled label construction.
- Spatial validation uses 50 km blocks to reduce spatial leakage.
- Prospectivity scores are ranking scores and should not be interpreted as calibrated probabilities.
- The AI Analyst uses available project data and returns limitations when information is unavailable.
- Ollama is optional; the API and dashboard can operate without it.