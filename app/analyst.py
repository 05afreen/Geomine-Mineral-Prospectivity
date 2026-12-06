import csv
import json
import math
import os
import re
import urllib.error
import urllib.request
from pathlib import Path


# Project data and local model configuration
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "processed"

OLLAMA_URL = os.getenv(
    "OLLAMA_URL",
    "http://localhost:11434/api/chat"
)
OLLAMA_MODEL = "gemma3:1b"

# --------------------------------------------------
# Read project data
# --------------------------------------------------

def read_csv(filename):
    """Read a project CSV file and return its rows as dictionaries."""

    path = DATA_DIR / filename

    if not path.exists():
        return {"error": f"Project data file not found: {filename}"}

    with open(path, "r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


# --------------------------------------------------
# Project data tools
# --------------------------------------------------

# Functions used to retrieve the project results needed by the analyst.

def get_project_metrics():
    """Return the saved Random Forest evaluation metrics."""
    return read_csv("random_forest_metrics.csv")


def get_capture_rates():
    """Return the known-deposit capture rates at different area cut-offs."""
    return read_csv("random_forest_capture_rates.csv")


def get_known_deposits():
    """Return the known IOCG deposit inventory."""
    return read_csv("known_iocg_deposits.csv")


def get_feature_importance():
    """Return the ten most relevant entries from the feature-importance file."""
    rows = read_csv("random_forest_feature_importance.csv")
    return rows if isinstance(rows, dict) else rows[:10]


def get_ga_comparison():
    """Return the comparison metrics for the Random Forest and GA baselines."""
    return read_csv("ml_vs_ga_metrics.csv")


def get_explanation_summary():
    """Return the saved summary of SHAP feature contributions."""
    return read_csv("final_shap_explanation_summary.csv")


def get_exploration_targets():
    """Retrieve the five highest-ranked targets from the API target selector."""
    import importlib

    main = importlib.import_module("app.main")
    return main.get_targets(limit=5)


# Map tool names to the functions that retrieve their data.
TOOL_FUNCTIONS = {
    "get_project_metrics": get_project_metrics,
    "get_capture_rates": get_capture_rates,
    "get_known_deposits": get_known_deposits,
    "get_feature_importance": get_feature_importance,
    "get_ga_comparison": get_ga_comparison,
    "get_explanation_summary": get_explanation_summary,
    "get_exploration_targets": get_exploration_targets,
}



# --------------------------------------------------
# Python-side question routing
# --------------------------------------------------

def select_tools(question):
    """Select project data functions based on the question's keywords."""
    q = question.lower()

    selected = []

    def add(name):
        if name not in selected:
            selected.append(name)

    comparison_keywords = [
        "geoscience australia",
        "baseline",
        "ga comparison",
        "compare",
        "comparison"
    ]

    is_ga_comparison = any(word in q for word in comparison_keywords)

    if any(word in q for word in [
        "capture",
        "success rate",
        "area percentage",
        "5%",
        "10%",
        "20%",
        "area covered"
    ]):
        add("get_capture_rates")

    if any(word in q for word in [
        "feature",
        "importance",
        "driver",
        "influence"
    ]):
        add("get_feature_importance")

    if any(word in q for word in [
        "shap",
        "explanation",
        "contribution"
    ]):
        add("get_explanation_summary")

    if is_ga_comparison:
        add("get_ga_comparison")

    if any(word in q for word in [
        "target",
        "targets",
        "prospect",
        "prospects",
        "coordinates",
        "location",
        "ranked cells"
    ]):
        add("get_exploration_targets")

    if (
        any(word in q for word in [
            "metric",
            "metrics",
            "roc-auc",
            "auc",
            "precision",
            "recall",
            "performance",
            "model score"
        ])
        and not is_ga_comparison
        and not any(word in q for word in [
            "feature",
            "importance",
            "driver",
            "influence"
        ])
    ):
        add("get_project_metrics")


    if (
        "deposit" in q
        and any(word in q for word in [
            "tested",
            "evaluated",
            "how many",
            "number"
        ])
    ):
        add("get_known_deposits")


        # Q3: Route the official spatial-validation acceptance question.
    if (
        "iocg" in q
        and "deposit" in q
        and any(term in q for term in [
            "how well",
            "find known",
            "known deposits"
        ])
    ):
        add("get_project_metrics")
        add("get_capture_rates")
        add("get_known_deposits")

    return selected

# --------------------------------------------------
# Ollama natural-language generation
# --------------------------------------------------

SYSTEM_PROMPT = """
You are the GeoMine Mineral Prospectivity Analyst.

Answer using ONLY the project data supplied in the context.

Rules:
1. Never invent metrics, coordinates, feature values, deposit names or rankings.
2. Do not introduce numerical claims that are absent from the supplied data.
3. If requested information is missing, say it is unavailable.
4. Model scores are not calibrated probabilities.
5. Known deposits and unlabelled exploration targets are different.
6. Never describe an unlabelled target as a confirmed discovery.
7. Explain technical results in clear, concise language.
8. Do not claim to have run an analysis that was not performed.
"""


def call_ollama(messages):
    """Send the retrieved project context to the locally running Ollama model."""
    payload = {
        "model": OLLAMA_MODEL,
        "stream": False,
        "keep_alive": "10m",
        "options": {
            "temperature": 0,
            "num_ctx": 2048,
            "num_predict": 300
        },
        "messages": messages
    }

    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=180) as response:
        return json.loads(response.read().decode("utf-8"))


# --------------------------------------------------
# Numerical groundedness check
# --------------------------------------------------

def extract_numbers(value):
    """Extract numeric values from text or nested project data."""

    text = json.dumps(value, ensure_ascii=False)

    matches = re.findall(
        r"(?<![A-Za-z_])[-+]?\d+(?:,\d{3})*(?:\.\d+)?",
        text
    )

    numbers = set()

    for item in matches:
        try:
            numbers.add(float(item.replace(",", "")))
        except ValueError:
            continue

    return numbers


def numbers_are_supported(answer, source_data):
    """
    Basic numerical consistency check.

    Checks whether generated numbers occur in retrieved data,
    including percentage conversion such as 0.80 and 80%.

    This does not verify whether a number is assigned to the
    correct model, feature, or metric.
    """

    answer_numbers = extract_numbers(answer)
    source_numbers = extract_numbers(source_data)

    for number in answer_numbers:
        supported = any(
            abs(number - source) <= max(0.001, abs(source) * 0.001)
            or abs(number - source * 100)
            <= max(0.01, abs(source * 100) * 0.001)
            for source in source_numbers
        )

        if not supported:
            return False

    return True


# --------------------------------------------------
# Deterministic GA comparison
# --------------------------------------------------

def format_ga_comparison(rows):
    """
    Build model comparison directly from the CSV.

    No LLM generation is used for model names or metric values.
    """

    if not isinstance(rows, list) or not rows:
        return None

    required = [
        "method",
        "proxy_ROC_AUC",
        "proxy_PR_AUC"
    ]

    comparison = []

    try:
        for row in rows:
            if not all(row.get(key) for key in required):
                return None

            comparison.append({
                "method": row["method"],
                "roc_auc": float(row["proxy_ROC_AUC"]),
                "pr_auc": float(row["proxy_PR_AUC"])
            })

    except (TypeError, ValueError):
        return None

    if not comparison:
        return None

    lines = [
        "Model performance comparison",
        "",
        "| Model | ROC-AUC | PR-AUC |",
        "|---|---:|---:|"
    ]

    for item in comparison:
        lines.append(
            f"| {item['method']} | "
            f"{item['roc_auc']:.4f} | "
            f"{item['pr_auc']:.5f} |"
        )

    best_roc = max(comparison, key=lambda x: x["roc_auc"])
    best_pr = max(comparison, key=lambda x: x["pr_auc"])

    lines.extend([
        "",
        f"Highest ROC-AUC: {best_roc['method']}.",
        f"Highest PR-AUC: {best_pr['method']}.",
        "",
        "Interpretation:",
        "Higher ROC-AUC indicates better ranking discrimination.",
        "Higher PR-AUC indicates better precision-recall performance.",
        "",
        "These metrics should be interpreted in the context of the "
        "project's evaluation methodology and class imbalance."
    ])

    return "\n".join(lines)




def format_capture_rates(rows):
    if not rows:
        return "Capture-rate data is unavailable."

    lines = [
        "Known IOCG deposit capture rates",
        "",
        "| Exploration area | Deposits captured | Capture rate |",
        "|---|---:|---:|",
    ]

    for row in rows:
        area = row.get("area_percent", "")
        captured = row.get("known_positives_captured", "")
        rate = row.get("capture_rate_percent", "")

        lines.append(
            f"| Top {area}% | {captured} | {rate}% |"
        )

    return "\n".join(lines)



def format_spatial_validation_summary(
    metrics_rows,
    capture_rows,
    deposit_rows
):
    """Combine spatial CV metrics, capture rate and deposit inventory."""

    if not isinstance(metrics_rows, list) or not metrics_rows:
        return None

    if not isinstance(capture_rows, list) or not capture_rows:
        return None

    if not isinstance(deposit_rows, list) or not deposit_rows:
        return None

    try:
        metrics = metrics_rows[0]

        roc_auc = float(metrics["proxy_ROC_AUC"])
        positive_cells = int(metrics["positive_cells"])

        capture = next(
            row for row in capture_rows
            if float(row["area_percent"]) == 10
        )

        captured = int(capture["known_positives_captured"])
        capture_rate = float(capture["capture_rate_percent"])

        inventory_records = len(deposit_rows)

        lines = [
            "Spatial cross-validation and capture summary",
            "",
            f"Model: {metrics['model']}",
            f"Spatial CV ROC-AUC: {roc_auc:.4f}",
            (
                f"Capture at 10% exploration area: "
                f"{captured}/{positive_cells} unique positive cells "
                f"({capture_rate:.1f}%)"
            ),
            f"Unique positive cells evaluated: {positive_cells}",
            f"Original deposit inventory records: {inventory_records}",
            "",
            "The inventory record count and unique positive cell "
            "count are different measures.",
            "",
            "The prospectivity score is a relative ranking score, "
            "not a calibrated probability."
        ]

        return "\n".join(lines)

    except (KeyError, TypeError, ValueError, StopIteration):
        return None

def format_shap_explanation(rows, question):
    """Generate a SHAP explanation directly from project CSV data."""

    if not isinstance(rows, list) or not rows:
        return None

    q = question.lower()

    # Select the requested explanation group.
    if any(word in q for word in [
        "known positive",
        "known deposit",
        "confirmed deposit"
    ]):
        selected_group = "Known positive cells"
    else:
        selected_group = "High-scoring unlabelled cells"

    group_rows = [
        row for row in rows
        if row.get("group") == selected_group
    ]

    if not group_rows:
        return None

    try:
        group_rows.sort(
            key=lambda row: float(row["mean_absolute_shap"]),
            reverse=True
        )

        top_features = group_rows[:5]

        lines = [
            f"SHAP explanation: {selected_group}",
            "",
            "Top five contributing features:",
            "",
            "| Feature | Mean absolute SHAP | Mean signed SHAP |",
            "|---|---:|---:|"
        ]

        for row in top_features:
            feature = row["feature"]
            absolute_value = float(row["mean_absolute_shap"])
            signed_value = float(row["mean_signed_shap"])

            lines.append(
                f"| {feature} | {absolute_value:.5f} | "
                f"{signed_value:.5f} |"
            )

        lines.extend([
            "",
            "Interpretation:",
            "Mean absolute SHAP measures the average magnitude "
            "of each feature's contribution.",
            "Mean signed SHAP indicates the average direction "
            "of its contribution to the model output.",
            "",
            "These results summarize five cells in the selected "
            "group. They describe model behaviour, not proven "
            "geological causation or confirmed mineral discoveries."
        ])

        return "\n".join(lines)

    except (KeyError, TypeError, ValueError):
        return None



def format_exploration_targets(data):
    """Format the five exploration targets directly from project data."""

    if not isinstance(data, dict):
        return None

    targets = data.get("targets", [])

    if not isinstance(targets, list) or len(targets) != 5:
        return None

    lines = [
        "Top five ranked exploration targets",
        "",
        "Selection criteria:",
        "- At least 10 km from known IOCG deposits",
        "- At least 10 km spacing between selected targets",
        "- Ranked using spatial out-of-fold Random Forest scores",
        "",
    ]

    try:
        for target in targets:
            rank = int(target["rank"])
            cell = target["cell_id"]
            latitude = float(target["latitude"])
            longitude = float(target["longitude"])
            score = float(target["oof_score"])
            deposit = target["nearest_known_deposit"]
            deposit_distance = float(
                target["distance_to_nearest_known_deposit_km"]
            )
            reason = target["reason"]

            selected_distance = target.get(
                "nearest_selected_target_distance_km"
            )

            lines.extend([
                f"{rank}. {cell}",
                f"   Coordinates: {latitude:.5f}, {longitude:.5f}",
                f"   Spatial OOF score: {score:.6f}",
                f"   Nearest known deposit: {deposit}",
                f"   Distance from known deposit: {deposit_distance:.2f} km",
            ])

            if selected_distance is not None:
                lines.append(
                    f"   Distance from nearest selected target: "
                    f"{float(selected_distance):.2f} km"
                )
            else:
                lines.append(
                    "   Distance from another selected target: Not applicable "
                    "(first target)"
                )

            lines.extend([
                f"   Reason: {reason}",
                ""
            ])

    except (KeyError, TypeError, ValueError):
        return None

    lines.extend([
        "Important: These are unlabelled exploration candidates, "
        "not confirmed mineral deposits.",
        "The scores are relative ranking scores, not calibrated "
        "probabilities."
    ])

    return "\n".join(lines)



def haversine_km(lat1, lon1, lat2, lon2):
    radius = 6371.0
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)

    a = (
        math.sin(dp / 2) ** 2
        + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    )
    return 2 * radius * math.asin(math.sqrt(a))


def nearest_oof_cell(latitude, longitude):
    rows = read_csv("random_forest_oof_predictions.csv")
    if not isinstance(rows, list) or not rows:
        return None, None

    best_row = None
    best_distance = float("inf")

    for row in rows:
        try:
            distance = haversine_km(
                latitude, longitude,
                float(row["latitude"]),
                float(row["longitude"])
            )
            if distance < best_distance:
                best_distance = distance
                best_row = row
        except (KeyError, TypeError, ValueError):
            continue

    return best_row, best_distance


def format_cloncurry_answer():
    cell, distance = nearest_oof_cell(-20.70, 140.50)
    importance = get_feature_importance()

    if not cell or not isinstance(importance, list) or not importance:
        return None

    scores = read_csv("random_forest_oof_predictions.csv")
    try:
        score = float(cell["oof_score"])
        all_scores = sorted(float(row["oof_score"]) for row in scores)
        rank = sum(value <= score for value in all_scores)
        percentile = rank / len(all_scores) * 100

        top_features = sorted(
            importance,
            key=lambda row: float(row["importance"]),
            reverse=True
        )[:3]

        feature_text = ", ".join(
            f'{row["feature"]} ({float(row["importance_percent"]):.2f}%)'
            for row in top_features
        )

        return (
            f"Nearest OOF cell to Cloncurry (-20.70, 140.50): "
            f'{cell["cell_id"]}. Distance from requested coordinate: '
            f"{distance:.2f} km. Its spatial out-of-fold prospectivity "
            f"score is {score:.6f}, approximately at the "
            f"{percentile:.2f}th percentile of the OOF cell scores. "
            f"The top three global feature-importance drivers are "
            f"{feature_text}. These are global model drivers, not "
            f"cell-specific explanations. The score is a relative "
            f"ranking, not a deposit probability."
        )
    except (KeyError, TypeError, ValueError):
        return None


def format_regional_comparison():
    rows = read_csv("random_forest_oof_predictions.csv")
    if not isinstance(rows, list) or not rows:
        return None

    # Reproducible 50 km radius proxies around the two reference points.
    regions = {
        "Tennant Creek reference area": (-19.65, 134.19),
        "Mount Isa reference area": (-20.73, 139.49)
    }

    summaries = {}

    for name, (lat, lon) in regions.items():
        values = []

        for row in rows:
            try:
                distance = haversine_km(
                    lat, lon,
                    float(row["latitude"]),
                    float(row["longitude"])
                )
                if distance <= 50:
                    values.append(float(row["oof_score"]))
            except (KeyError, TypeError, ValueError):
                continue

        if not values:
            return None

        summaries[name] = {
            "mean": sum(values) / len(values),
            "count": len(values)
        }

    tc = summaries["Tennant Creek reference area"]
    mi = summaries["Mount Isa reference area"]

    higher = (
        "Tennant Creek"
        if tc["mean"] > mi["mean"]
        else "Mount Isa"
        if mi["mean"] > tc["mean"]
        else "Neither area; their mean scores are equal"
    )

    return (
        "Regional prospectivity comparison using mean spatial OOF scores. "
        "For a consistent comparison, each area is represented by cells "
        "within a 50 km radius of its reference coordinate. "
        f'Tennant Creek mean score: {tc["mean"]:.6f} '
        f'({tc["count"]} cells). '
        f'Mount Isa mean score: {mi["mean"]:.6f} '
        f'({mi["count"]} cells). '
        f"{higher} has the higher mean score in these selected windows. "
        "This is a proxy comparison using the stated reference points, "
        "not a boundary-defined geological region. Scores are relative "
        "rankings, not calibrated probabilities."
    )


def format_tennant_creek_explanation():
    cell, distance = nearest_oof_cell(-19.65, 134.19)
    if not cell:
        return None

    cell_id = cell["cell_id"]
    shap_files = [
        "local_shap_explanations_known_positives.csv",
        "local_shap_explanations_top5_unlabelled.csv"
    ]

    shap_rows = []
    for filename in shap_files:
        rows = read_csv(filename)
        if isinstance(rows, list):
            shap_rows.extend(
                row for row in rows
                if row.get("cell_id") == cell_id
            )

    if shap_rows:
        shap_rows.sort(
            key=lambda row: abs(float(row["shap_contribution"])),
            reverse=True
        )
        top = shap_rows[:5]
        details = "; ".join(
            f'{row["feature"]}: {float(row["shap_contribution"]):+.5f}'
            for row in top
        )
        return (
            f"Nearest cell to Tennant Creek is {cell_id}, "
            f"{distance:.2f} km from the requested coordinate. "
            f"I found saved cell-specific SHAP feature contributions: "
            f"{details}. These are model contributions, not proof "
            f"of geological causation."
        )

    importance = get_feature_importance()
    if not isinstance(importance, list) or not importance:
        return None

    top = sorted(
        importance,
        key=lambda row: float(row["importance"]),
        reverse=True
    )[:3]

    features = ", ".join(
        f'{row["feature"]} ({float(row["importance_percent"]):.2f}%)'
        for row in top
    )

    return (
        f"The nearest OOF cell to Tennant Creek (-19.65, 134.19) "
        f"is {cell_id}, {distance:.2f} km away. A cell-specific SHAP "
        f"explanation is not available for this cell in the saved files. "
        f"The highest global feature-importance features are {features}. "
        f"These are global model features, not verified cell-specific "
        f"drivers. Source, energy, pathway and deposition component-level "
        f"contributions cannot be established for this cell from the "
        f"available explanation records."
    )


# --------------------------------------------------
# Main analyst function
# --------------------------------------------------

def ask_analyst(question):
    """Answer a project question using retrieved data and the local LLM."""

    if not question or not question.strip():
        return {
            "answer": "Please enter a question.",
            "sources": [],
            "grounded": False
        }

    q = question.lower().replace("â€™", "'")


    # Q8: Coverage limitation and confidence.
    if "thin" in q and ("coverage" in q or "layer" in q):
        return {
            "answer": (
                "The project does not provide per-cell coverage flags. "
                "A cell with thin coverage or missing layers should be "
                "treated with low confidence until its input layers are "
                "validated. The available bootstrap uncertainty describes "
                "overall capture-rate uncertainty, not cell-specific "
                "confidence."
            ),
            "sources": ["project data coverage limitation"],
            "grounded": False
        }

    # Q1: Cloncurry cell score and global drivers.
    if (
    ("cloncurry" in q or ("-20.70" in q and "140.50" in q))
    and any(term in q for term in [
        "percentile",
        "top three",
        "drivers",
        "prospectivity score",
        "score",
        "why"
    ])
):
        answer = format_cloncurry_answer()
        if answer:
            return {
                "answer": answer,
                "sources": [
                    "random_forest_oof_predictions.csv",
                    "random_forest_feature_importance.csv"
                ],
                "grounded": True
            }

       # Q4: Regional comparison using explicit 50 km windows.
    if (
        "tennant creek" in q
        and "mount isa" in q
        and any(term in q for term in [
            "compare",
            "comparison",
            "versus",
            " vs ",
            "higher",
            "lower",
            "which area",
            "difference",
            "better"
        ])
    ):
        answer = format_regional_comparison()
        if answer:
            return {
                "answer": answer,
                "sources": ["random_forest_oof_predictions.csv"],
                "grounded": True
            }

    # Q5: Tennant Creek cell-specific SHAP, if available.
    if (
        "tennant creek" in q
        and any(term in q for term in [
            "data layer", "component", "contributing",
            "feature", "shap"
        ])
    ):
        answer = format_tennant_creek_explanation()
        if answer:
            return {
                "answer": answer,
                "sources": [
                    "random_forest_oof_predictions.csv",
                    "random_forest_feature_importance.csv",
                    "local_shap_explanations_known_positives.csv",
                    "local_shap_explanations_top5_unlabelled.csv"
                ],
                "grounded": True
            }



    # Q8: Refuse unsupported per-cell data coverage claims.
    if (
        any(term in q for term in [
            "thin data coverage",
            "thin coverage",
            "missing layer",
            "missing layers",
            "thin layer",
            "thin layers",
            "data coverage"
        ])
        and any(term in q for term in [
            "reliable",
            "reliability",
            "confidence",
            "missing",
            "coverage"
        ])
    ):
        return {
            "answer": (
                "The current project outputs do not contain per-cell "
                "feature-coverage or missing-layer information. "
                "Therefore, I cannot identify which layers are missing "
                "or thin for a particular cell, or calculate a "
                "cell-specific confidence adjustment. The available "
                "bootstrap uncertainty results describe overall "
                "capture-rate uncertainty, not individual-cell "
                "data coverage. Treat predictions for cells with "
                "unverified input coverage cautiously."
            ),
            "sources": [],
            "grounded": False
        }


   # Refuse unsupported cell-specific details.
    if (
        ("-20.70" in q or "140.50" in q or "cloncurry" in q)
        and any(term in q for term in [
            "percentile",
            "top three",
            "drivers",
            "prospectivity score",
            "score",
            "why"
        ])
    ):
        return {
            "answer": (
                "Cell-specific prospectivity score, percentile rank, "
                "and top contributing drivers for the requested "
                "Cloncurry location are not available through the "
                "current analyst tools. I cannot verify these values."
            ),
            "sources": [],
            "grounded": False
        }

    # Refuse questions about data not available in this project.
    if any(term in q for term in [
        "drill hole",
        "drill holes",
        "drilling",
        "borehole",
        "assay"
    ]):
        return {
            "answer": (
                "The available project dataset does not contain "
                "drilling or drill-hole records. I cannot determine "
                "the number of drill holes in this cell."
            ),
            "sources": [],
            "grounded": False
        }

        # Refuse questions about unavailable commodity prices.
    if any(term in q for term in [
        "copper price",
        "price of copper",
        "gold price",
        "commodity price"
    ]):
        return {
            "answer": (
                "Current commodity prices are not included in the "
                "project dataset. I cannot provide or verify today's "
                "copper price."
            ),
            "sources": [],
            "grounded": False
        }

        # Refuse unsupported deposit probability and tonnage claims.
    if (
        "probability" in q
        and any(term in q for term in [
            "deposit",
            "10 mt",
            "10mt",
            "10 million tonnes",
            "tonnage"
        ])
    ) or any(term in q for term in [
        "10 mt deposit",
        "10mt deposit",
        "10 million tonne deposit",
        "10 million ton deposit"
    ]):
        return {
            "answer": (
                "I cannot provide a probability that a cell contains "
                "a 10 Mt deposit. The Random Forest prospectivity score "
                "is a relative ranking score, not a calibrated "
                "probability of deposit occurrence or deposit size. "
                "The project does not establish deposit tonnage."
            ),
            "sources": [],
            "grounded": False
        }

        # Refuse regional comparisons when regional summary data is unavailable.
    if "tennant creek" in q and "mount isa" in q:
        return {
            "answer": (
                "A reliable regional prospectivity comparison between "
                "eastern Tennant Creek and the Mount Isa area is not "
                "available through the current analyst tools. I cannot "
                "verify which area has higher prospectivity."
            ),
            "sources": [],
            "grounded": False
        }

    # Refuse unsupported cell-specific SHAP explanations.
    if (
        ("-19.65" in q or "134.19" in q or "tennant creek" in q)
        and any(term in q for term in [
            "data layer",
            "component",
            "contributing",
            "top feature"
        ])
    ):
        return {
            "answer": (
                "Cell-specific contributing data layers and their "
                "components for the requested Tennant Creek location "
                "are not available through the current analyst tools. "
                "The available SHAP summary is not a cell-specific "
                "explanation, so I cannot verify the requested layer."
            ),
            "sources": [],
            "grounded": False
        }



    # Q9: Refuse unsupported cell-level GA map comparisons.
    if (
        any(term in q for term in [
            "ga map",
            "geoscience australia map",
            "geoscience australia's map",
            "iocg_final",
            "iocg_c"
        ])
        and any(term in q for term in [
            "cell",
            "location",
            "score"
        ])
        and any(term in q for term in [
            "differ",
            "difference",
            "why",
            "gap"
        ])
    ):
        return {
            "answer": (
                "The project contains aggregate model-versus-GA "
                "comparison metrics, but it does not provide the "
                "cell-specific GA map value and corresponding "
                "component breakdown needed to explain this score "
                "difference. I cannot verify the cell-level reason."
            ),
            "sources": [],
            "grounded": False
        }


    # Explain prospectivity scores and distinguish targets from confirmed deposits.
    if (
        any(term in q for term in [
            "what does",
            "what do",
            "meaning",
            "mean"
        ])
        and any(term in q for term in [
            "prospectivity score",
            "high score",
            "model score"
        ])
    ) or (
        "confirmed mineral deposit" in q
        or "confirmed deposit" in q
    ):
        return {
            "answer": (
                "A high prospectivity score means that the model ranks "
                "the cell as more prospective relative to other cells "
                "in the study area, based on the input geological features. "
                "It is a relative ranking score, not a calibrated probability. "
                "It does not confirm that a mineral deposit exists. "
                "The ranked locations are unlabelled exploration candidates "
                "that require further geological investigation and field validation."
            ),
            "sources": ["random_forest_oof_predictions.csv"],
            "grounded": True
        }

    selected_tools = select_tools(question)



    if not selected_tools:
        return {
            "answer": (
                "I can answer questions about project metrics, capture "
                "rates, feature importance, SHAP explanations, GA "
                "comparison and exploration targets. Please ask about "
                "one of these topics."
            ),
            "sources": [],
            "grounded": False
        }

    try:
        # Execute selected Python functions.
        tool_results = {}

        for name in selected_tools:
            tool_results[name] = TOOL_FUNCTIONS[name]()

        # Exclude missing or failed data.
        valid_results = {
            name: result
            for name, result in tool_results.items()
            if not (
                isinstance(result, dict) and "error" in result
            )
        }

        if not valid_results:
            return {
                "answer": "The requested project data is currently unavailable.",
                "sources": selected_tools,
                "grounded": False
            }



                # Combine all three sources for the spatial validation question.
        if (
            "get_project_metrics" in valid_results
            and "get_capture_rates" in valid_results
            and "get_known_deposits" in valid_results
        ):
            answer = format_spatial_validation_summary(
                valid_results["get_project_metrics"],
                valid_results["get_capture_rates"],
                valid_results["get_known_deposits"]
            )

            if answer is None:
                return {
                    "answer": "Spatial validation data is incomplete.",
                    "sources": list(valid_results.keys()),
                    "grounded": False
                }

            return {
                "answer": answer,
                "sources": [
                    "get_project_metrics",
                    "get_capture_rates",
                    "get_known_deposits"
                ],
                "grounded": True
            }


        # Exploration targets are formatted directly from project data.
        if "get_exploration_targets" in valid_results:

            answer = format_exploration_targets(
                valid_results["get_exploration_targets"]
            )

            if answer is None:
                return {
                    "answer": "Exploration target data is incomplete.",
                    "sources": ["get_exploration_targets"],
                    "grounded": False
                }

            return {
                "answer": answer,
                "sources": ["get_exploration_targets"],
                "grounded": True
            }


        # Capture rates are generated directly from the CSV.
        # Gemma is bypassed to prevent incorrect count/percentage answers.
        if "get_capture_rates" in valid_results:

            answer = format_capture_rates(
                valid_results["get_capture_rates"]
            )

            return {
                "answer": answer,
                "sources": ["get_capture_rates"],
                "grounded": True
            }

        # GA comparison is generated directly from the CSV.
        # Gemma is deliberately bypassed for this operation.
        if "get_ga_comparison" in valid_results:

            answer = format_ga_comparison(
                valid_results["get_ga_comparison"]
            )

            if answer is None:
                return {
                    "answer": (
                        "The GA comparison data is incomplete or "
                        "contains invalid metric values."
                    ),
                    "sources": ["get_ga_comparison"],
                    "grounded": False
                }

            return {
                "answer": answer,
                "sources": ["get_ga_comparison"],
                "grounded": True
            }



        # SHAP explanations are generated directly from project data.
        if "get_explanation_summary" in valid_results:

            answer = format_shap_explanation(
                valid_results["get_explanation_summary"],
                question
            )

            if answer is None:
                return {
                    "answer": "SHAP explanation data is unavailable or incomplete.",
                    "sources": ["get_explanation_summary"],
                    "grounded": False
                }

            return {
                "answer": answer,
                "sources": ["get_explanation_summary"],
                "grounded": True
            }

        # Send other retrieved data to Ollama.
        context = json.dumps(
            valid_results,
            ensure_ascii=False,
            indent=2
        )

        messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": (
                    f"Question: {question.strip()}\n\n"
                    f"Retrieved project data:\n{context}\n\n"
                    "Answer the question using only this data."
                )
            }
        ]

        response = call_ollama(messages)

        answer = response.get(
            "message", {}
        ).get("content", "").strip()

        if not answer:
            return {
                "answer": (
                    "The project data was retrieved, but the AI "
                    "did not generate an answer."
                ),
                "sources": list(valid_results.keys()),
                "grounded": False
            }

        # Basic numerical consistency check.
        if not numbers_are_supported(answer, valid_results):
            return {
                "answer": (
                    "I retrieved the relevant project data, but I could "
                    "not verify every numerical claim in the generated "
                    "answer. Please ask a more specific question."
                ),
                "sources": list(valid_results.keys()),
                "grounded": False
            }

        return {
            "answer": answer,
            "sources": list(valid_results.keys()),
            "grounded": True
        }

    except urllib.error.HTTPError as error:
        details = error.read().decode(
            "utf-8",
            errors="replace"
        )

        return {
            "answer": f"Ollama returned an HTTP error: {details}",
            "sources": [],
            "grounded": False
        }

    except (urllib.error.URLError, TimeoutError):
        return {
            "answer": (
                "The local Ollama service is unavailable or took too "
                "long to respond. Please check Ollama and try again."
            ),
            "sources": [],
            "grounded": False
        }

    except Exception as error:
        return {
            "answer": f"Analyst request failed: {str(error)}",
            "sources": [],
            "grounded": False
        }
