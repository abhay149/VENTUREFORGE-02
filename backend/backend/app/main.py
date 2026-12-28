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
)

from app.engines.idea_analysis import analyze_idea
from app.engines.criteria_scoring import score_criteria
from app.services.market_research import research_market


app = FastAPI(
    title="VentureForge API",
    description=(
        "Startup idea evaluation, market research, "
        "and decision-support API"
    ),
    version="1.1.0",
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


@app.get("/")
def home():
    return {
        "message": "Welcome to VentureForge API",
        "status": "running",
        "version": "1.1.0",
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

    return {
        "startup_analysis": startup_analysis,
        "criteria_status": "awaiting_evidence_based_ratings",
        "criteria_available": 13,
        "criteria_rated": 0,
        "coverage_percent": 0.0,
        "next_step": (
            "Collect evidence for each success criterion before "
            "assigning ratings or calculating the criteria score."
        ),
    }
