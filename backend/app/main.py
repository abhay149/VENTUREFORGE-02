
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.schemas import (
    StartupIdeaRequest,
    StartupEvaluationResponse,
    MarketResearchRequest,
    MarketResearchResponse,
    CriteriaScoringRequest,
    CriteriaScoringResponse,
    CombinedStartupAnalysisResponse,
    EvidenceAwareAnalysisResponse,
)
from app.engines.idea_analysis import analyze_idea
from app.engines.criteria_scoring import score_criteria, load_criteria
from app.services.market_research import research_market
from app.engines.transformer_engine import (
    predict_startup_transformer,
)


app = FastAPI(
    title="VentureForge API",
    description=(
        "Startup idea evaluation, market research, "
        "and evidence-aware assessment with an experimental "
        "Transformer classification model."
    ),
    version="1.2.0",
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3007",
        "http://127.0.0.1:3007",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_transformer_result(request: StartupIdeaRequest) -> dict:
    """Run the experimental Transformer without breaking the report."""
    try:
        return predict_startup_transformer(
            idea=request.idea,
            target_market=request.target_market,
            budget_inr=request.budget_inr,
            stage=request.stage,
            business_model=request.business_model,
        )
    except Exception as exc:
        # Preserve the existing report if the model is unavailable.
        return {
            "status": "unavailable",
            "model_name": "DistilBERT Transformer",
            "experimental": True,
            "error": str(exc),
            "limitations": [
                "The Transformer prediction could not be generated.",
                "The existing heuristic and market-research results "
                "are provided separately.",
            ],
        }


@app.get("/")
def home():
    return {
        "message": "Welcome to VentureForge API",
        "status": "running",
        "version": "1.2.0",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "VentureForge Backend",
    }


@app.post(
    "/api/analyze",
    response_model=StartupEvaluationResponse,
)
def evaluate_startup(request: StartupIdeaRequest):
    return analyze_idea(request)


@app.post(
    "/api/research",
    response_model=MarketResearchResponse,
)
def research_startup(request: MarketResearchRequest):
    return research_market(
        idea=request.idea,
        target_market=request.target_market,
        country=request.country,
    )


@app.post(
    "/api/criteria-score",
    response_model=CriteriaScoringResponse,
)
def evaluate_criteria(request: CriteriaScoringRequest):
    return score_criteria(request.ratings)


@app.post(
    "/api/analyze-with-criteria",
    response_model=CombinedStartupAnalysisResponse,
)
def analyze_with_criteria(request: StartupIdeaRequest):
    startup_analysis = analyze_idea(request)
    criteria_available = len(load_criteria())

    return {
        "startup_analysis": startup_analysis,
        "criteria_status": "awaiting_evidence_based_ratings",
        "criteria_available": criteria_available,
        "criteria_rated": 0,
        "coverage_percent": 0.0,
        "next_step": (
            "Collect evidence for each success criterion before "
            "assigning ratings or calculating the criteria score."
        ),
    }


@app.post(
    "/api/evidence-analysis",
    response_model=EvidenceAwareAnalysisResponse,
)
def evidence_aware_analysis(request: StartupIdeaRequest):
    startup_analysis = analyze_idea(request)

    market_research = research_market(
        idea=request.idea,
        target_market=request.target_market,
        country=request.country,
    )

    criteria_available = len(load_criteria())

    transformer_prediction = get_transformer_result(request)

    return {
        "startup_analysis": startup_analysis,
        "market_research": market_research,
        "transformer_prediction": transformer_prediction,
        "criteria_status": "awaiting_evidence_based_ratings",
        "criteria_available": criteria_available,
        "criteria_rated": 0,
        "coverage_percent": 0.0,
        "next_step": (
            "Review the research results and gather evidence for "
            "each success criterion before assigning ratings."
        ),
        "scoring_warning": (
            "The preliminary startup score is not a trained-model "
            "prediction. The expert-weighted criteria score is not "
            "calculated until evidence-based ratings are supplied. "
            "The Transformer classification is experimental and "
            "is not a validated estimate of startup success."
        ),
    }


@app.post("/api/transformer-predict")
def transformer_predict(request: StartupIdeaRequest):
    return get_transformer_result(request)
