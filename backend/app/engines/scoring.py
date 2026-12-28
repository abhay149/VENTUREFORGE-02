
import re

from app.schemas import ScoreBreakdown


def _contains_any(text: str, terms: tuple[str, ...]) -> bool:
    return any(term in text for term in terms)


def calculate_scores(
    idea: str,
    target_market: str,
    budget_inr: float,
    stage: str,
    business_model: str,
) -> ScoreBreakdown:
    text = idea.lower()
    market = target_market.lower()
    model = business_model.lower()

    # Problem clarity: does the description identify a problem and solution?
    problem_terms = (
        "problem", "solve", "solves", "solution", "helps",
        "reduce", "improve", "automate", "save time", "pain point",
    )
    solution_terms = (
        "platform", "app", "application", "software", "service",
        "tool", "system", "marketplace", "connect", "ai",
    )

    problem = 45
    if _contains_any(text, problem_terms):
        problem += 20
    if _contains_any(text, solution_terms):
        problem += 15
    if len(text.split()) >= 35:
        problem += 10
    problem = min(problem, 100)

    # Market opportunity: explicit customer and market information help,
    # but this is not a measurement of real market size.
    market_score = 45
    if market not in ("", "not specified"):
        market_score += 25
    if _contains_any(text, (
        "student", "business", "customer", "company", "hospital",
        "farmer", "developer", "college", "small business",
    )):
        market_score += 15
    if _contains_any(text, (
        "india", "global", "worldwide", "bengaluru", "rural",
    )):
        market_score += 5
    market_score = min(market_score, 100)

    # Initial feasibility estimate. Budget alone cannot establish feasibility.
    feasibility = 60
    if budget_inr <= 0:
        feasibility -= 15
    elif budget_inr < 50000:
        feasibility -= 10
    elif budget_inr >= 500000:
        feasibility += 10

    if stage == "prototype":
        feasibility += 10
    elif stage == "launched":
        feasibility += 15
    elif stage == "research":
        feasibility += 5

    if len(text.split()) > 80:
        feasibility -= 5
    feasibility = max(0, min(feasibility, 100))

    # Business model: reward explicit descriptions, not particular models.
    business_score = 45
    if model not in ("", "not specified"):
        business_score += 30
    if _contains_any(text, (
        "subscription", "commission", "freemium", "advertising",
        "licensing", "transaction fee", "monthly fee", "sell",
    )):
        business_score += 25
    business_score = min(business_score, 100)

    # Differentiation: keywords indicate a claim to investigate,
    # not proven competitive advantage.
    differentiation = 45
    if _contains_any(text, (
        "unique", "different", "specialized", "personalized",
        "real-time", "offline", "underserved", "proprietary",
    )):
        differentiation += 20
    if _contains_any(text, (
        "existing alternatives", "competitors", "competitor",
        "competitor analysis", "compared with",
    )):
        differentiation += 15
    if len(text.split()) >= 50:
        differentiation += 10
    differentiation = min(differentiation, 100)

    return ScoreBreakdown(
        market_opportunity=market_score,
        problem_clarity=problem,
        feasibility=feasibility,
        business_model=business_score,
        differentiation=differentiation,
    )


def weighted_score(scores: ScoreBreakdown) -> int:
    total = (
        scores.market_opportunity * 0.25
        + scores.problem_clarity * 0.25
        + scores.feasibility * 0.20
        + scores.business_model * 0.15
        + scores.differentiation * 0.15
    )
    return round(total)
