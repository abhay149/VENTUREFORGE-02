
"use client";

import { useState } from "react";

type ScoreBreakdown = {
  market_opportunity: number;
  problem_clarity: number;
  feasibility: number;
  business_model: number;
  differentiation: number;
};

type AnalysisResponse = {
  idea: string;
  overall_score: number;
  verdict: string;
  score_breakdown: ScoreBreakdown;
  strengths: string[];
  risks: string[];
  recommendations: string[];
  methodology: string;
};

type ResearchResponse = {
  research_query?: {
    idea?: string;
    target_market?: string;
    country?: string;
  };
  news_evidence?: {
    status?: string;
    description?: string;
    result_count?: number;
    articles?: {
      title?: string;
      url?: string;
      source?: string;
      published_at?: string;
    }[];
    error?: string;
  };
  academic_evidence?: {
    status?: string;
    result_count?: number;
    description?: string;
    papers?: {
      title?: string;
      url?: string;
      publication_year?: number;
      publication_source?: string;
      cited_by_count?: number;
      relevance_score?: number;
    }[];
  };
  competitor_discovery?: {
    searches?: {
      label?: string;
      url?: string;
      purpose?: string;
    }[];
    warning?: string;
  };
  research_status?: string;
  interpretation_limits?: string[];
  evidence_summary?: {
    news_articles_found?: number;
    academic_papers_found?: number;
    competitors_verified?: number;
    note?: string;
  };
};

const API_URL = (
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8001"
).replace(/\/+$/, "");

function readableError(data: any, status: number) {
  const detail = data?.detail;

  if (Array.isArray(detail)) {
    return detail
      .map((item: { msg?: string }) => item.msg || "Invalid input")
      .join("; ");
  }

  if (typeof detail === "string") return detail;

  return `Request failed with HTTP ${status}.`;
}

function ScoreBar({
  label,
  score,
}: {
  label: string;
  score: number;
}) {
  const safeScore = Math.max(0, Math.min(100, score));

  return (
    <div className="form-group">
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          gap: 12,
          marginBottom: 7,
        }}
      >
        <strong>{label}</strong>
        <span>{safeScore}/100</span>
      </div>
      <div
        style={{
          height: 9,
          borderRadius: 20,
          background: "var(--border, #e5e7eb)",
          overflow: "hidden",
        }}
      >
        <div
          style={{
            height: "100%",
            width: `${safeScore}%`,
            background: "#e85b35",
            borderRadius: 20,
            transition: "width 250ms ease",
          }}
        />
      </div>
    </div>
  );
}

export default function HomePage() {
  const [idea, setIdea] = useState("");
  const [industry, setIndustry] = useState("");
  const [targetAudience, setTargetAudience] = useState("");
  const [country, setCountry] = useState("India");
  const [budget, setBudget] = useState("500000");
  const [stage, setStage] = useState("idea");
  const [businessModel, setBusinessModel] = useState("");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [researchNotice, setResearchNotice] = useState("");
  const [report, setReport] = useState<AnalysisResponse | null>(null);
  const [research, setResearch] = useState<ResearchResponse | null>(null);

  async function handleSubmit(
    event: React.FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();
    setError("");
    setResearchNotice("");
    setReport(null);
    setResearch(null);

    if (idea.trim().length < 20) {
      setError("Describe your startup idea in at least 20 characters.");
      return;
    }

    const budgetValue = Number(budget);

    if (
      budget.trim() === "" ||
      !Number.isFinite(budgetValue) ||
      budgetValue < 0 ||
      budgetValue > 1_000_000_000_000
    ) {
      setError("Enter a valid budget between ₹0 and ₹1,000,000,000,000.");
      return;
    }

    setLoading(true);

    const commonFields = {
      idea: idea.trim(),
      target_market:
        targetAudience.trim() || industry.trim() || "Not specified",
      country: country.trim() || "India",
    };

    try {
      // Scoring and research run independently so a research outage
      // does not prevent the startup score from being shown.
      const analysisPromise = fetch(`${API_URL}/api/analyze`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ...commonFields,
          budget_inr: budgetValue,
          stage,
          business_model: businessModel.trim() || "Not specified",
        }),
      }).then(async (response) => {
        const data = await response.json().catch(() => null);

        if (!response.ok) {
          throw new Error(readableError(data, response.status));
        }

        if (
          !data ||
          typeof data.overall_score !== "number" ||
          !data.score_breakdown
        ) {
          throw new Error("The analysis API returned an unexpected response.");
        }

        return data as AnalysisResponse;
      });

      const researchPromise = fetch(`${API_URL}/api/research`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(commonFields),
      }).then(async (response) => {
        const data = await response.json().catch(() => null);

        if (!response.ok) {
          throw new Error(readableError(data, response.status));
        }

        return data as ResearchResponse;
      });

      const analysisResult = await analysisPromise;
      setReport(analysisResult);

      try {
        const researchResult = await researchPromise;
        setResearch(researchResult);

        if (researchResult.research_status !== "completed") {
          setResearchNotice(
            "The startup score is ready, but market research is partial or unavailable. Review the evidence source status below."
          );
        }
      } catch (researchError) {
        setResearchNotice(
          researchError instanceof Error
            ? `Startup score is ready. Market research failed: ${researchError.message}`
            : "Startup score is ready, but market research could not be loaded."
        );
      }

      window.setTimeout(() => {
        document.getElementById("report")?.scrollIntoView({
          behavior: "smooth",
          block: "start",
        });
      }, 50);
    } catch (submitError) {
      setError(
        submitError instanceof Error
          ? submitError.message
          : "Could not connect to VentureForge. Check that the backend is running."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <header className="site-header">
        <nav className="container nav">
          <a href="/" className="brand">
            <span className="brand-mark">V</span>
            <span>
              VENTURE<span className="accent-text">FORGE</span>
            </span>
          </a>
          <div className="nav-links">
            <a href="#how-it-works">How it works</a>
            <a href="#features">Features</a>
            <a href="#analyze" className="button">
              Evaluate an idea
            </a>
          </div>
        </nav>
      </header>

      <main>
        <section className="container hero">
          <div className="eyebrow">
            <span>✦</span> Evidence-driven startup intelligence
          </div>
          <h1>
            Turn your startup idea into an{" "}
            <span className="accent-text">evidence-backed decision.</span>
          </h1>
          <p className="lead">
            Evaluate market opportunity, business feasibility, differentiation,
            risks, and available market evidence in one report.
          </p>
          <div
            style={{
              display: "flex",
              justifyContent: "center",
              gap: 14,
              flexWrap: "wrap",
              marginTop: 30,
            }}
          >
            <a href="#analyze" className="button">
              Analyze your idea →
            </a>
            <a href="#how-it-works" className="button button-secondary">
              Explore the process
            </a>
          </div>
          <p className="muted" style={{ marginTop: 18, fontSize: 12 }}>
            Transparent scoring · Research status · Actionable next steps
          </p>
        </section>

        <section className="container section" id="analyze">
          <div className="section-heading">
            <h2>Evaluate your startup idea</h2>
            <p>
              Submit your idea to the evaluation engine and research service.
            </p>
          </div>

          <div
            style={{
              display: "grid",
              gridTemplateColumns:
                "repeat(auto-fit, minmax(min(100%, 320px), 1fr))",
              gap: 24,
              alignItems: "start",
            }}
          >
            <form className="panel" onSubmit={handleSubmit}>
              <div className="form-group">
                <label htmlFor="idea">Your startup idea *</label>
                <textarea
                  id="idea"
                  value={idea}
                  onChange={(event) => setIdea(event.target.value)}
                  placeholder="Describe the problem, your solution, and who will use it..."
                  minLength={20}
                  maxLength={5000}
                  required
                />
                <p className="form-hint">{idea.length} / 5000 characters</p>
              </div>

              <div className="form-group">
                <label htmlFor="industry">Industry</label>
                <input
                  id="industry"
                  value={industry}
                  onChange={(event) => setIndustry(event.target.value)}
                  placeholder="e.g. EdTech, FinTech"
                  maxLength={500}
                />
              </div>

              <div className="form-group">
                <label htmlFor="audience">Target customers</label>
                <input
                  id="audience"
                  value={targetAudience}
                  onChange={(event) => setTargetAudience(event.target.value)}
                  placeholder="e.g. College students"
                  maxLength={500}
                />
              </div>

              <div className="form-group">
                <label htmlFor="country">Target country</label>
                <input
                  id="country"
                  value={country}
                  onChange={(event) => setCountry(event.target.value)}
                  placeholder="India"
                  maxLength={100}
                />
              </div>

              <div className="form-group">
                <label htmlFor="businessModel">Business model</label>
                <input
                  id="businessModel"
                  value={businessModel}
                  onChange={(event) => setBusinessModel(event.target.value)}
                  placeholder="e.g. Commission, subscription, freemium"
                  maxLength={500}
                />
              </div>

              <div className="form-group">
                <label htmlFor="budget">Estimated initial budget (INR)</label>
                <input
                  id="budget"
                  type="number"
                  min="0"
                  max="1000000000000"
                  step="1000"
                  value={budget}
                  onChange={(event) => setBudget(event.target.value)}
                  required
                />
              </div>

              <div className="form-group">
                <label htmlFor="stage">Current stage</label>
                <select
                  id="stage"
                  value={stage}
                  onChange={(event) => setStage(event.target.value)}
                >
                  <option value="idea">Idea only</option>
                  <option value="research">Market research</option>
                  <option value="prototype">Prototype or MVP</option>
                  <option value="launched">Already launched</option>
                </select>
              </div>

              {error && (
                <div className="error" role="alert">
                  {error}
                </div>
              )}

              <button
                className="button button-full"
                type="submit"
                disabled={loading}
                style={{ marginTop: 8 }}
              >
                {loading ? "Evaluating and researching..." : "Analyze my idea →"}
              </button>

              <p className="form-hint" style={{ textAlign: "center", marginTop: 14 }}>
                Scores are estimates, not guarantees of startup success.
              </p>
            </form>

            <div>
              <div className="panel" style={{ marginBottom: 18 }}>
                <span className="eyebrow">01 · Opportunity</span>
                <h3>Is there a real market?</h3>
                <p>Review the customer problem and available demand signals.</p>
              </div>
              <div className="panel" style={{ marginBottom: 18 }}>
                <span className="eyebrow">02 · Competition</span>
                <h3>Can you stand out?</h3>
                <p>Explore alternatives and possible differentiation.</p>
              </div>
              <div className="panel">
                <span className="eyebrow">03 · Feasibility</span>
                <h3>Can you build it?</h3>
                <p>Review execution risks and practical next steps.</p>
              </div>
            </div>
          </div>
        </section>

        {report && (
          <section className="container section" id="report">
            <div className="section-heading">
              <div className="eyebrow">VentureForge report</div>
              <h2>Your startup evaluation</h2>
              <p>{report.idea}</p>
            </div>

            {researchNotice && (
              <div className="panel" role="status" style={{ marginBottom: 20 }}>
                <strong>Research status</strong>
                <p>{researchNotice}</p>
              </div>
            )}

            <div className="grid" style={{ marginBottom: 24 }}>
              <article className="metric">
                <div className="metric-value accent-text">
                  {report.overall_score}/100
                </div>
                <h3>Overall score</h3>
                <p>Heuristic startup evaluation score.</p>
              </article>
              <article className="metric">
                <div className="metric-value" style={{ fontSize: 24 }}>
                  {report.verdict}
                </div>
                <h3>Current verdict</h3>
                <p>Interpret alongside the score breakdown and risks.</p>
              </article>
              <article className="metric">
                <div className="metric-value accent-text">
                  {research?.research_status || "Pending"}
                </div>
                <h3>Research status</h3>
                <p>Availability of external research sources.</p>
              </article>
            </div>

            <div className="panel" style={{ marginBottom: 24 }}>
              <h3>Score breakdown</h3>
              <p className="form-hint">
                These scores come from your current backend evaluation logic.
              </p>
              <ScoreBar label="Market opportunity" score={report.score_breakdown.market_opportunity} />
              <ScoreBar label="Problem clarity" score={report.score_breakdown.problem_clarity} />
              <ScoreBar label="Feasibility" score={report.score_breakdown.feasibility} />
              <ScoreBar label="Business model" score={report.score_breakdown.business_model} />
              <ScoreBar label="Differentiation" score={report.score_breakdown.differentiation} />
            </div>

            <div
              style={{
                display: "grid",
                gridTemplateColumns:
                  "repeat(auto-fit, minmax(min(100%, 260px), 1fr))",
                gap: 18,
                marginBottom: 24,
              }}
            >
              <div className="panel">
                <h3>Strengths</h3>
                {report.strengths.length ? (
                  <ul>{report.strengths.map((item, index) => <li key={index}>{item}</li>)}</ul>
                ) : <p>No strengths were returned.</p>}
              </div>
              <div className="panel">
                <h3>Risks</h3>
                {report.risks.length ? (
                  <ul>{report.risks.map((item, index) => <li key={index}>{item}</li>)}</ul>
                ) : <p>No risks were returned.</p>}
              </div>
              <div className="panel">
                <h3>Recommendations</h3>
                {report.recommendations.length ? (
                  <ul>{report.recommendations.map((item, index) => <li key={index}>{item}</li>)}</ul>
                ) : <p>No recommendations were returned.</p>}
              </div>
            </div>

            <div className="panel" style={{ marginBottom: 24 }}>
              <h3>Methodology</h3>
              <p>{report.methodology}</p>
            </div>

            <div className="panel" style={{ marginBottom: 24 }}>
              <h3>Market research evidence</h3>

              {!research ? (
                <p>
                  Research data is unavailable for this submission. The startup
                  score is shown separately so a research outage does not hide it.
                </p>
              ) : (
                <>
                  <div className="grid" style={{ marginBottom: 18 }}>
                    <article className="metric">
                      <div className="metric-value accent-text">
                        {research.news_evidence?.result_count ?? 0}
                      </div>
                      <h3>News articles</h3>
                      <p>Status: {research.news_evidence?.status || "unknown"}</p>
                    </article>
                    <article className="metric">
                      <div className="metric-value accent-text">
                        {research.academic_evidence?.result_count ?? research.academic_evidence?.papers?.length ?? 0}
                      </div>
                      <h3>Academic papers</h3>
                      <p>Status: {research.academic_evidence?.status || "unknown"}</p>
                    </article>
                    <article className="metric">
                      <div className="metric-value accent-text">
                        {research.evidence_summary?.competitors_verified ?? 0}
                      </div>
                      <h3>Verified competitors</h3>
                      <p>Search links do not count as verified competitors.</p>
                    </article>
                  </div>

                  <h3>News evidence</h3>
                  {research.news_evidence?.articles?.length ? (
                    <ul>
                      {research.news_evidence.articles.map((article, index) => (
                        <li key={`${article.url || article.title || "news"}-${index}`}>
                          {article.url ? (
                            <a href={article.url} target="_blank" rel="noreferrer">
                              {article.title || article.url}
                            </a>
                          ) : (
                            article.title || "Untitled article"
                          )}
                          {article.source ? ` — ${article.source}` : ""}
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p>
                      No news articles are currently available.
                      {research.news_evidence?.error
                        ? ` Source message: ${research.news_evidence.error}`
                        : ""}
                    </p>
                  )}

                  <h3 style={{ marginTop: 24 }}>Academic papers</h3>
                  {research.academic_evidence?.papers?.length ? (
                    <ul>
                      {research.academic_evidence.papers.map((paper, index) => (
                        <li key={`${paper.url || paper.title || "paper"}-${index}`}>
                          {paper.url ? (
                            <a href={paper.url} target="_blank" rel="noreferrer">
                              {paper.title || paper.url}
                            </a>
                          ) : (
                            paper.title || "Untitled paper"
                          )}
                          {paper.publication_year ? ` (${paper.publication_year})` : ""}
                          {paper.publication_source ? ` — ${paper.publication_source}` : ""}
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p>No relevant academic papers were returned.</p>
                  )}

                  <h3 style={{ marginTop: 24 }}>Competitor discovery</h3>
                  {research.competitor_discovery?.searches?.length ? (
                    <ul>
                      {research.competitor_discovery.searches.map((item, index) => (
                        <li key={`${item.url || item.label || "search"}-${index}`}>
                          {item.url ? (
                            <a href={item.url} target="_blank" rel="noreferrer">
                              {item.label || "Open competitor search"}
                            </a>
                          ) : (
                            item.label || "Competitor search"
                          )}
                          {item.purpose ? ` — ${item.purpose}` : ""}
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p>No competitor discovery links were returned.</p>
                  )}

                  {research.competitor_discovery?.warning && (
                    <p className="form-hint">
                      {research.competitor_discovery.warning}
                    </p>
                  )}

                  {research.interpretation_limits?.length ? (
                    <>
                      <h3 style={{ marginTop: 24 }}>Evidence limitations</h3>
                      <ul>
                        {research.interpretation_limits.map((item, index) => (
                          <li key={index}>{item}</li>
                        ))}
                      </ul>
                    </>
                  ) : null}
                </>
              )}
            </div>

            <button
              className="button button-secondary"
              onClick={() => {
                setReport(null);
                setResearch(null);
                setResearchNotice("");
                document.getElementById("analyze")?.scrollIntoView({
                  behavior: "smooth",
                });
              }}
            >
              Analyze another idea
            </button>
          </section>
        )}

        <section className="container section" id="how-it-works">
          <div className="section-heading">
            <h2>From idea to informed decision</h2>
            <p>A structured process that makes assumptions visible.</p>
          </div>
          <div className="grid">
            <article className="metric">
              <div className="metric-value accent-text">01</div>
              <h3>Understand</h3>
              <p>Structure the problem, customers, and business model.</p>
            </article>
            <article className="metric">
              <div className="metric-value accent-text">02</div>
              <h3>Investigate</h3>
              <p>Review available research and identify evidence gaps.</p>
            </article>
            <article className="metric">
              <div className="metric-value accent-text">03</div>
              <h3>Evaluate</h3>
              <p>Show scores, risks, and practical validation steps.</p>
            </article>
          </div>
        </section>

        <section className="container section" id="features">
          <div className="panel" style={{ textAlign: "center" }}>
            <span className="eyebrow">Built for founders</span>
            <h2>Make decisions with evidence, not just enthusiasm.</h2>
            <p style={{ maxWidth: 650, margin: "0 auto 24px" }}>
              VentureForge aims to connect startup evaluation with product
              planning and software generation in later phases.
            </p>
            <a href="#analyze" className="button">Start your evaluation →</a>
          </div>
        </section>
      </main>

      <footer className="site-footer">
        <div className="container">
          <p>
            © {new Date().getFullYear()} VentureForge. Startup intelligence
            for better decisions.
          </p>
        </div>
      </footer>
    </>
  );
}
