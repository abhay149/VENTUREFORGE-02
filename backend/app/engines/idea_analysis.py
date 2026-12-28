from pathlib import Path

import joblib
import pandas as pd

from app.schemas import (
    StartupIdeaRequest,
    StartupEvaluationResponse,
)
from app.engines.scoring import calculate_scores, weighted_score


BASE_DIR = Path(__file__).resolve().parents[2]
MODEL_PATH = BASE_DIR / "models" / "startup_classifier.joblib"


def get_model_prediction(request: StartupIdeaRequest):
    """Return an experimental legacy ML signal, or None if unavailable."""
    if not MODEL_PATH.exists():
        return None

    try:
        model = joblib.load(MODEL_PATH)

        features = pd.DataFrame(
            [
                {
                    "idea": request.idea,
                    "target_market": request.target_market,
                    "budget_inr": request.budget_inr,
                    "stage": request.stage,
                    "business_model": request.business_model,
                }
            ]
        )

        prediction = int(model.predict(features)[0])

        return {
            "prediction": prediction,
            "label": (
                "Promising pattern"
                if prediction == 1
                else "Needs more validation"
            ),
        }
    except Exception:
        # Keep the main assessment available if legacy ML inference fails.
        return None


def analyze_idea(
    request: StartupIdeaRequest,
) -> StartupEvaluationResponse:
    # The existing rule-based scoring engine remains the source
    # of the numeric score.
    scores = calculate_scores(
        idea=request.idea,
        target_market=request.target_market,
        budget_inr=request.budget_inr,
        stage=request.stage,
        business_model=request.business_model,
    )

    overall = weighted_score(scores)

    if overall >= 75:
        verdict = "Promising — validate with market research"
    elif overall >= 55:
        verdict = "Needs validation and refinement"
    else:
        verdict = "High uncertainty — revisit key assumptions"

    strengths = []
    risks = []
    recommendations = []

    if scores.problem_clarity >= 70:
        strengths.append(
            "The description contains identifiable problem or solution signals."
        )
    else:
        risks.append(
            "The customer problem and proposed solution need clearer definition."
        )
        recommendations.append(
            "Describe one specific customer problem and how your product solves it."
        )

    if scores.market_opportunity >= 70:
        strengths.append(
            "The target market is described more specifically."
        )
    else:
        risks.append(
            "Market size and willingness to pay have not been established."
        )
        recommendations.append(
            "Interview potential customers and estimate the addressable market."
        )

    if scores.business_model >= 70:
        strengths.append(
            "A potential revenue model has been identified."
        )
    else:
        risks.append("The revenue model needs clarification.")
        recommendations.append(
            "Specify who pays, what they pay for, and how often they pay."
        )

    if scores.differentiation < 70:
        risks.append(
            "Competitive differentiation has not been verified."
        )
        recommendations.append(
            "Compare at least five alternatives and identify a measurable advantage."
        )
    else:
        recommendations.append(
            "Test differentiation claims against real competing products."
        )

    # Preserve the existing legacy model signal if that model exists.
    # The DistilBERT Transformer is integrated separately through
    # transformer_engine.py and the evidence-analysis API.
    ml_result = get_model_prediction(request)

    if ml_result is not None:
        if ml_result["prediction"] == 1:
            strengths.append(
                "The experimental legacy ML model found patterns resembling "
                "examples labeled promising in its training dataset."
            )
        else:
            risks.append(
                "The experimental legacy ML model found patterns resembling "
                "examples labeled as needing more validation."
            )

        recommendations.append(
            "Treat the legacy ML signal as preliminary and validate the idea "
            "with real customers and market evidence."
        )

    recommendations.append(
        "Run a small pilot and collect evidence before committing a large budget."
    )

    if not strengths:
        strengths.append(
            "The idea can be assessed further once its customer "
            "and value proposition are clearer."
        )

    methodology = (
        "The numeric score is calculated by the existing heuristic scoring "
        "engine using the supplied description and inputs. "
        "It is not a probability of startup success. "
        "Verified live market data is not necessarily incorporated into "
        "this numeric score; consult the evidence-analysis report for "
        "the status of retrieved market evidence. "
        "VentureForge also integrates an experimental DistilBERT Transformer "
        "classifier that produces a supplementary idea-pattern prediction. "
        "The Transformer was fine-tuned on only 20 synthetic demonstration "
        "examples, so its predictions are preliminary and have not been "
        "validated on a representative real-world dataset. "
        "Its class scores are model outputs, not verified probabilities "
        "of startup success. The Transformer prediction does not change "
        "the numeric heuristic score."
    )

    if ml_result is not None:
        methodology += (
            " A separate legacy ML classifier also returned the experimental "
            f"label '{ml_result['label']}'. Its output is supplementary and "
            "does not change the numeric score."
        )

    return StartupEvaluationResponse(
        idea=request.idea,
        overall_score=overall,
        verdict=verdict,
        score_breakdown=scores,
        strengths=strengths,
        risks=risks,
        recommendations=list(dict.fromkeys(recommendations)),
        methodology=methodology,
    )
