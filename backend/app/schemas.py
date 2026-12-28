from typing import Literal

from pydantic import BaseModel, Field, ConfigDict


class StartupIdeaRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    idea: str = Field(
        ...,
        min_length=20,
        max_length=5000,
        description="Describe the startup idea",
    )
    target_market: str = Field(
        default="Not specified",
        max_length=500,
    )
    budget_inr: float = Field(
        default=100000.0,
        ge=0,
        le=1_000_000_000_000,
    )
    stage: Literal["idea", "research", "prototype", "launched"] = "idea"
    business_model: str = Field(
        default="Not specified",
        max_length=500,
    )
    country: str = Field(default="India", max_length=100)


class ScoreBreakdown(BaseModel):
    market_opportunity: int
    problem_clarity: int
    feasibility: int
    business_model: int
    differentiation: int


class StartupEvaluationResponse(BaseModel):
    idea: str
    overall_score: int
    verdict: str
    score_breakdown: ScoreBreakdown
    strengths: list[str]
    risks: list[str]
    recommendations: list[str]
    methodology: str


class MarketResearchRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    idea: str = Field(..., min_length=20, max_length=5000)
    target_market: str = Field(
        default="Not specified",
        max_length=500,
    )
    country: str = Field(default="India", max_length=100)


class MarketResearchResponse(BaseModel):
    research_query: dict
    news_evidence: dict
    academic_evidence: dict
    competitor_discovery: dict
    research_status: str
    interpretation_limits: list[str]


class CriteriaScoringRequest(BaseModel):
    """Ratings supplied for the expert-weighted criteria."""

    ratings: dict[str, float] = Field(
        ...,
        min_length=1,
        description="Criterion names mapped to ratings from 1 to 5",
    )


class DimensionScore(BaseModel):
    dimension: str
    score_out_of_5: float
    criteria_rated: int


class RatedCriterion(BaseModel):
    criterion: str
    dimension: str
    rating: float
    global_weight: float


class CriteriaScoringResponse(BaseModel):
    score_out_of_100: float
    score_out_of_5: float
    criteria_rated: int
    criteria_available: int
    coverage_percent: float
    dimensions: list[DimensionScore]
    criteria: list[RatedCriterion]
    interpretation: str


class CombinedStartupAnalysisResponse(BaseModel):
    startup_analysis: StartupEvaluationResponse
    criteria_status: str
    criteria_available: int
    criteria_rated: int
    coverage_percent: float
    next_step: str


class EvidenceAwareAnalysisResponse(BaseModel):
    startup_analysis: StartupEvaluationResponse
    market_research: MarketResearchResponse
    criteria_status: str
    criteria_available: int
    criteria_rated: int
    coverage_percent: float
    next_step: str
    scoring_warning: str

    # DistilBERT Transformer prediction.
    # An empty dictionary keeps the field optional for older responses.
    transformer_prediction: dict = Field(default_factory=dict)
