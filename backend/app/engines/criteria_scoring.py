
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[3]
CRITERIA_PATH = (
    PROJECT_ROOT / "ml" / "data" / "startup_success_criteria.csv"
)


def load_criteria() -> pd.DataFrame:
    """Load expert-derived criteria and their global weights."""
    if not CRITERIA_PATH.exists():
        raise FileNotFoundError(
            f"Criteria file not found: {CRITERIA_PATH}"
        )

    criteria = pd.read_csv(CRITERIA_PATH)

    required = {"dimension", "criterion", "global_weight", "rank"}
    missing = required - set(criteria.columns)

    if missing:
        raise ValueError(
            f"Criteria CSV is missing columns: {sorted(missing)}"
        )

    criteria = criteria.dropna(
        subset=["dimension", "criterion", "global_weight"]
    ).copy()

    criteria["global_weight"] = pd.to_numeric(
        criteria["global_weight"], errors="raise"
    )

    if (criteria["global_weight"] < 0).any():
        raise ValueError("Criterion weights cannot be negative.")

    if criteria["global_weight"].sum() <= 0:
        raise ValueError("The total criterion weight must be positive.")

    return criteria


def score_criteria(ratings: dict[str, float]) -> dict:
    """
    Calculate a weighted score from user-supplied ratings.

    Each rating must be between 1 and 5.
    Only rated criteria are included; their weights are renormalized.
    Missing ratings are not silently treated as failures.
    """
    criteria = load_criteria()

    known_criteria = set(criteria["criterion"])
    unknown = set(ratings) - known_criteria

    if unknown:
        raise ValueError(
            f"Unknown criteria: {sorted(unknown)}"
        )

    if not ratings:
        raise ValueError("Provide at least one criterion rating.")

    for name, rating in ratings.items():
        if isinstance(rating, bool) or not isinstance(
            rating, (int, float)
        ):
            raise ValueError(f"Rating for {name!r} must be numeric.")

        if not 1 <= rating <= 5:
            raise ValueError(
                f"Rating for {name!r} must be between 1 and 5."
            )

    criteria["rating"] = criteria["criterion"].map(ratings)
    rated = criteria.dropna(subset=["rating"]).copy()

    rated_weight_total = float(rated["global_weight"].sum())

    if rated_weight_total <= 0:
        raise ValueError("Rated criteria must have positive total weight.")

    rated["normalized_weight"] = (
        rated["global_weight"] / rated_weight_total
    )

    rated["weighted_points"] = (
        rated["rating"] * rated["normalized_weight"]
    )

    score_out_of_5 = float(rated["weighted_points"].sum())
    score_out_of_100 = score_out_of_5 / 5 * 100

    dimensions = []

    for dimension, group in rated.groupby("dimension", sort=False):
        weight = float(group["global_weight"].sum())
        dimension_score = float(
            (group["rating"] * group["global_weight"]).sum() / weight
        )

        dimensions.append(
            {
                "dimension": dimension,
                "score_out_of_5": round(dimension_score, 2),
                "criteria_rated": int(len(group)),
            }
        )

    return {
        "score_out_of_100": round(score_out_of_100, 2),
        "score_out_of_5": round(score_out_of_5, 2),
        "criteria_rated": int(len(rated)),
        "criteria_available": int(len(criteria)),
        "coverage_percent": round(
            len(rated) / len(criteria) * 100, 2
        ),
        "dimensions": dimensions,
        "criteria": [
            {
                "criterion": row["criterion"],
                "dimension": row["dimension"],
                "rating": float(row["rating"]),
                "global_weight": float(row["global_weight"]),
            }
            for _, row in rated.iterrows()
        ],
        "interpretation": (
            "This is an expert-weighted preliminary assessment, "
            "not a probability of startup success. Its reliability "
            "depends on the quality of the supplied ratings and "
            "the available evidence."
        ),
    }
