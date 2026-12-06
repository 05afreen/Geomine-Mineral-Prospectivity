# FastAPI application for the GeoMine mineral prospectivity project.

""" The API loads the trained Random Forest model and provides endpoints
for prospectivity scoring, map data, exploration targets, cell
explanations, project metadata and AI Analyst queries.
"""

import joblib
import numpy as np
import math
import csv
import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from app.analyst import ask_analyst
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware


# --------------------------------------------------
# 1. Paths used by the API and model
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

MODEL_DIR = BASE_DIR / "data" / "models" / "model_artifacts"

MODEL_PATH = MODEL_DIR / "random_forest_model.joblib"
FEATURE_PATH = MODEL_DIR / "feature_columns.json"
INFO_PATH = MODEL_DIR / "model_info.json"

PROSPECTIVITY_RASTER = (
    BASE_DIR
    / "data"
    / "processed"
    / "random_forest_oof_prospectivity_2km.tif"
)


# --------------------------------------------------
# 2. Load the trained model and metadata
# --------------------------------------------------

model = joblib.load(MODEL_PATH)

with open(FEATURE_PATH, "r", encoding="utf-8") as file:
    FEATURE_COLUMNS = json.load(file)

with open(INFO_PATH, "r", encoding="utf-8") as file:
    MODEL_INFO = json.load(file)


# --------------------------------------------------
# 3. Set up the FastAPI application
# --------------------------------------------------

app = FastAPI(
    title="GeoMine Mineral Prospectivity API",
    description=(
        "API for IOCG mineral prospectivity scoring "
        "using a Random Forest model."
    ),
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# 4. Define request data structures
# --------------------------------------------------

class PredictionRequest(BaseModel):
    """Input feature values required for a prospectivity prediction."""

    features: dict[str, float]


class AnalystRequest(BaseModel):
    """Question submitted to the GeoMine AI Analyst."""

    question: str

# --------------------------------------------------
# 5. Basic API and model status (Health check)
# --------------------------------------------------

@app.get("/")
def home():
    """Return the API welcome message and documentation location."""
    return {
        "message": "GeoMine Mineral Prospectivity API",
        "status": "running",
        "docs": "/docs"
    }


@app.get("/health")
def health():
    """Report whether the API and trained model are available."""
    return {
        "status": "healthy",
        "model_loaded": model is not None,
        "feature_count": len(FEATURE_COLUMNS),
        "model_type": MODEL_INFO["model"]
    }


# --------------------------------------------------
# 6. 	Return the model's input features
# --------------------------------------------------

@app.get("/features")
def get_features():
    """Return the feature names and count expected by the model."""
    return {
        "feature_count": len(FEATURE_COLUMNS),
        "features": FEATURE_COLUMNS
    }


# --------------------------------------------------
# 7. Generate a prospectivity score
# --------------------------------------------------

@app.post("/predict")
def predict(request: PredictionRequest):

    """Validate input features and return a Random Forest score."""


    supplied_features = request.features

    # Check missing features
    missing = [
        feature for feature in FEATURE_COLUMNS
        if feature not in supplied_features
    ]

    # Check unexpected features
    extra = [
        feature for feature in supplied_features
        if feature not in FEATURE_COLUMNS
    ]

    if missing or extra:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "Invalid feature set",
                "missing_features": missing,
                "unexpected_features": extra
            }
        )

    # The model expects features in the same order used during training.
    values = np.array(
        [[supplied_features[name] for name in FEATURE_COLUMNS]],
        dtype=np.float32
    )

    # Reject NaN and infinite values
    if not np.isfinite(values).all():
        raise HTTPException(
            status_code=400,
            detail="Feature values must be finite numbers."
        )

    # Return the models ranking score; it is not a calibrated probability.
    score = float(model.predict_proba(values)[0, 1])

    predicted_class = int(model.predict(values)[0])

    return {
        "prospectivity_score": round(score, 6),
        "predicted_class": predicted_class,
        "score_interpretation": (
            "Model score, not a calibrated probability."
        ),
        "model": MODEL_INFO["model"],
        "grid_resolution": MODEL_INFO["grid_resolution"],
        "crs": MODEL_INFO["crs"]
    }

# --------------------------------------------------
# 8. Prepare prediction data for the map
# --------------------------------------------------

@app.get("/map-data")
def get_map_data():
    """Return high-scoring cells and known positive cells for the map."""

    csv_path = (
        BASE_DIR
        / "data"
        / "processed"
        / "random_forest_oof_predictions.csv"
    )

    if not csv_path.exists():
        raise HTTPException(
            status_code=404,
            detail="OOF prediction file not found."
        )

    try:
        with open(csv_path, "r", encoding="utf-8", newline="") as file:
            rows = list(csv.DictReader(file))

        # Highest-ranked cells
        top_cells = sorted(
            rows,
            key=lambda row: float(row["oof_score"]),
            reverse=True
        )[:1000]

        # All known positive cells
        positive_cells = [
            row for row in rows
            if row["is_positive"] == "1"
        ]

        # Combine without duplicating cells
        combined = {
            row["cell_id"]: row
            for row in top_cells + positive_cells
        }

        map_cells = []

        for row in combined.values():
            map_cells.append({
                "cell_id": row["cell_id"],
                "longitude": float(row["longitude"]),
                "latitude": float(row["latitude"]),
                "is_positive": int(row["is_positive"]),
                "oof_score": float(row["oof_score"])
            })

        return {
            "total_grid_cells": len(rows),
            "known_positive_cells": len(positive_cells),
            "displayed_cells": len(map_cells),
            "cells": map_cells
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )



# --------------------------------------------------
# 9. Serve the prospectivity raster
# --------------------------------------------------

@app.get("/layers/prospectivity")
def get_prospectivity_layer():
    """Serve the saved out-of-fold prospectivity raster."""

    if not PROSPECTIVITY_RASTER.exists():
        raise HTTPException(
            status_code=404,
            detail="Prospectivity raster not found."
        )

    return FileResponse(
        path=PROSPECTIVITY_RASTER,
        media_type="image/tiff",
        filename="random_forest_oof_prospectivity_2km.tif"
    )

# --------------------------------------------------
# 9. Find spatially separated exploration targets
# --------------------------------------------------

@app.get("/targets")
def get_targets(limit: int = 5):
    """Rank unlabelled cells while keeping targets away from known deposits."""

    if limit < 1 or limit > 100:
        raise HTTPException(
            status_code=400,
            detail="Limit must be between 1 and 100."
        )

    oof_path = (
        BASE_DIR
        / "data"
        / "processed"
        / "random_forest_oof_predictions.csv"
    )

    deposits_path = (
        BASE_DIR
        / "data"
        / "processed"
        / "known_iocg_deposits.csv"
    )

    if not oof_path.exists():
        raise HTTPException(
            status_code=404,
            detail="OOF prediction file not found."
        )

    if not deposits_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Known IOCG deposit coordinates file not found."
        )

    # Great-circle distance in kilometres.
    def distance_km(lat1, lon1, lat2, lon2):

        earth_radius_km = 6371.0088

        lat1 = math.radians(lat1)
        lon1 = math.radians(lon1)
        lat2 = math.radians(lat2)
        lon2 = math.radians(lon2)

        delta_lat = lat2 - lat1
        delta_lon = lon2 - lon1

        a = (
            math.sin(delta_lat / 2) ** 2
            + math.cos(lat1)
            * math.cos(lat2)
            * math.sin(delta_lon / 2) ** 2
        )

        return 2 * earth_radius_km * math.asin(
            math.sqrt(a)
        )

    try:

        # Read OOF prediction data.
        with open(oof_path, "r", encoding="utf-8", newline="") as file:
            rows = list(csv.DictReader(file))

        # Read original deposit coordinates.
        with open(
            deposits_path, "r", encoding="utf-8-sig", newline=""
        ) as file:
            deposit_rows = list(csv.DictReader(file))

        if not deposit_rows:
            raise HTTPException(
                status_code=500,
                detail="No known deposit coordinates found."
            )

        # Store actual deposit names and coordinates.
        known_deposits = [
            {
                "name": row["deposit"],
                "latitude": float(row["latitude"]),
                "longitude": float(row["longitude"])
            }
            for row in deposit_rows
        ]

        # Keep unlabelled cells only.
        unlabelled_rows = [
            row for row in rows
            if row["is_positive"] == "0"
        ]

        # Sort by spatial out-of-fold score.
        unlabelled_rows.sort(
            key=lambda row: float(row["oof_score"]),
            reverse=True
        )

        # Apply distance filters so the shortlist does not simply
        # reproduce the locations of known deposits.

        minimum_deposit_distance_km = 10.0
        minimum_target_spacing_km = 10.0

        eligible_candidates = []

        # Exclude targets within 10 km of an original known deposit.
        for row in unlabelled_rows:

            latitude = float(row["latitude"])
            longitude = float(row["longitude"])

            nearest_deposit = min(
                known_deposits,
                key=lambda deposit: distance_km(
                    latitude,
                    longitude,
                    deposit["latitude"],
                    deposit["longitude"]
                )
            )

            nearest_distance = distance_km(
                latitude,
                longitude,
                nearest_deposit["latitude"],
                nearest_deposit["longitude"]
            )

            if nearest_distance < minimum_deposit_distance_km:
                continue

            eligible_candidates.append({
                "cell_id": row["cell_id"],
                "latitude": latitude,
                "longitude": longitude,
                "oof_score": float(row["oof_score"]),
                "nearest_known_deposit": nearest_deposit["name"],
                "distance_to_nearest_known_deposit_km":
                    round(nearest_distance, 2)
            })

        # Select high-scoring targets at least 10 km apart.
        selected_targets = []

        for candidate in eligible_candidates:

            too_close = False
            nearest_selected_distance = None

            for selected in selected_targets:

                separation = distance_km(
                    candidate["latitude"],
                    candidate["longitude"],
                    selected["latitude"],
                    selected["longitude"]
                )

                if (
                    nearest_selected_distance is None
                    or separation < nearest_selected_distance
                ):
                    nearest_selected_distance = separation

                if separation < minimum_target_spacing_km:
                    too_close = True
                    break

            if too_close:
                continue

            candidate["nearest_selected_target_distance_km"] = (
                round(nearest_selected_distance, 2)
                if nearest_selected_distance is not None
                else None
            )

            candidate["rank"] = len(selected_targets) + 1

            candidate["reason"] = (
                "High spatial out-of-fold Random Forest score; "
                "at least 10 km from original known IOCG deposits "
                "and at least 10 km from other selected targets."
            )

            selected_targets.append(candidate)

            if len(selected_targets) >= limit:
                break

        return {
            "requested_targets": limit,
            "returned_targets": len(selected_targets),
            "minimum_distance_from_known_deposits_km":
                minimum_deposit_distance_km,
            "minimum_spacing_between_targets_km":
                minimum_target_spacing_km,
            "ranking_method":
                "Greedy highest-score-first selection using spatial OOF scores",
            "known_deposit_records_used": len(known_deposits),
            "eligible_candidates_after_deposit_filter":
                len(eligible_candidates),
            "note": (
                "Targets are unlabelled exploration candidates, "
                "not confirmed mineral deposits. Distance filtering "
                "uses original deposit coordinates and is not an "
                "ML model input."
            ),
            "targets": selected_targets
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )



# --------------------------------------------------
# 10. Project metadata and cell explanations
# --------------------------------------------------

OOF_PATH = (
    BASE_DIR / "data" / "processed"
    / "random_forest_oof_predictions.csv"
)

SHAP_FILES = [
    BASE_DIR / "data" / "processed"
    / "local_shap_explanations_known_positives.csv",
    BASE_DIR / "data" / "processed"
    / "local_shap_explanations_top5_unlabelled.csv",
]


def load_oof_rows():
    """Load the saved spatial out-of-fold predictions."""
    if not OOF_PATH.exists():
        raise HTTPException(
            status_code=404,
            detail="OOF prediction file not found."
        )

    with open(OOF_PATH, "r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def distance_km(lat1, lon1, lat2, lon2):
    """Calculate the great-circle distance between two coordinates."""
    radius = 6371.0088

    lat1, lon1 = math.radians(lat1), math.radians(lon1)
    lat2, lon2 = math.radians(lat2), math.radians(lon2)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    return 2 * radius * math.asin(math.sqrt(a))


def find_nearest_cell(lat, lon, rows):
    """Find the closest grid cell to the requested coordinates."""
    nearest = min(
        rows,
        key=lambda row: distance_km(
            lat, lon,
            float(row["latitude"]),
            float(row["longitude"])
        )
    )

    nearest_distance = distance_km(
        lat, lon,
        float(nearest["latitude"]),
        float(nearest["longitude"])
    )

    return nearest, nearest_distance


@app.get("/meta")
def get_meta():

    """Return project, model, feature and grid summary information."""
    rows = load_oof_rows()

    positive_count = sum(
        row["is_positive"] == "1" for row in rows
    )

    return {
        "project": "GeoMine Mineral Prospectivity",
        "model": MODEL_INFO,
        "feature_count": len(FEATURE_COLUMNS),
        "features": FEATURE_COLUMNS,
        "grid_cells": len(rows),
        "known_positive_cells": positive_count,
        "unlabelled_cells": len(rows) - positive_count,
        "grid_resolution": MODEL_INFO.get("grid_resolution"),
        "crs": MODEL_INFO.get("crs"),
        "score_source": "Spatial out-of-fold Random Forest predictions",
        "score_interpretation": (
            "Ranking score, not a calibrated probability "
            "or confirmed mineral deposit."
        )
    }


@app.get("/cell")
def get_cell(lat: float, lon: float):
    """Return the nearest grid cell and its out-of-fold score."""
    rows = load_oof_rows()

    cell, distance = find_nearest_cell(lat, lon, rows)

    score = float(cell["oof_score"])

    scores = [float(row["oof_score"]) for row in rows]

    percentile = (
        sum(value <= score for value in scores)
        / len(scores)
    ) * 100

    return {
        "cell_id": cell["cell_id"],
        "requested_location": {
            "latitude": lat,
            "longitude": lon
        },
        "matched_location": {
            "latitude": float(cell["latitude"]),
            "longitude": float(cell["longitude"])
        },
        "distance_to_cell_km": round(distance, 4),
        "spatial_block": cell["spatial_block"],
        "prospectivity_score": round(score, 6),
        "percentile": round(percentile, 2),
        "is_known_positive": cell["is_positive"] == "1",
        "score_interpretation": (
            "Spatial out-of-fold model score, not a calibrated "
            "probability or confirmation of mineralisation."
        ),
        "component_scores": None,
        "component_scores_status": (
            "Unavailable in the stored OOF prediction dataset."
        )
    }



@app.get("/explain")
def explain_cell(lat: float, lon: float):
    """Return stored SHAP explanations for the nearest grid cell, if available."""
    rows = load_oof_rows()

    cell, distance = find_nearest_cell(lat, lon, rows)
    cell_id = cell["cell_id"]

    explanations = []

    component_groups = {
        "Source": "S",
        "Energy": "D",
        "Pathway": "P",
        "Deposition": "T"
    }

    component_contributions = {
        name: 0.0 for name in component_groups
    }

    for shap_path in SHAP_FILES:
        if not shap_path.exists():
            continue

        with open(
            shap_path, "r", encoding="utf-8-sig", newline=""
        ) as file:
            for row in csv.DictReader(file):
                if row.get("cell_id") != cell_id:
                    continue

                feature = row.get("feature", "")
                contribution = float(row["shap_contribution"])

                explanations.append({
                    "feature": feature,
                    "feature_value": row.get("feature_value"),
                    "shap_contribution": contribution,
                    "direction": row.get("direction")
                })

                # Aggregate SHAP contributions by geological component
                prefix = feature[0] if feature else None

                for component, feature_prefix in component_groups.items():
                    if prefix == feature_prefix:
                        component_contributions[component] += contribution
                        break

    explanations.sort(
        key=lambda item: abs(item["shap_contribution"]),
        reverse=True
    )

    component_results = None

    if explanations:
        component_results = {
            name: {
                "shap_contribution": round(value, 6),
                "direction": (
                    "Increases score"
                    if value > 0
                    else "Decreases score"
                    if value < 0
                    else "No net contribution"
                )
            }
            for name, value in component_contributions.items()
        }

    return {
        "cell_id": cell_id,
        "latitude": float(cell["latitude"]),
        "longitude": float(cell["longitude"]),
        "distance_to_cell_km": round(distance, 4),
        "prospectivity_score": round(
            float(cell["oof_score"]), 6
        ),
        "explanation_available": bool(explanations),
        "explanation_method": (
            "Stored SHAP feature contributions aggregated "
            "into geological components"
            if explanations else None
        ),
        "component_contributions": component_results,
        "total_shap_contribution": (
            round(
                sum(
                    item["shap_contribution"]
                    for item in explanations
                ),
                6
            )
            if explanations else None
        ),
        "top_feature_contributions": explanations[:10],
        "limitations": (
            "SHAP explanations are available only for cells "
            "included in the stored explanation files. "
            "Component contributions are sums of feature-level "
            "SHAP values, not independent geological scores. "
            "They describe model behaviour, not geological "
            "causation. The total SHAP contribution alone does "
            "not equal the prediction score; the SHAP base "
            "value is also required to reconstruct the model output."
        )
    }



# --------------------------------------------------
# 11. Handle AI Analyst questions
# --------------------------------------------------

@app.post("/ask")
def analyst_ask(request: AnalystRequest):
    """Pass a user's question to the GeoMine AI Analyst."""

    if not request.question.strip():
        raise HTTPException(
            status_code=400,
            detail="Please enter a question."
        )

    return ask_analyst(request.question)