"use client";

import { useState } from "react";

type AnalysisResponse = {
  idea: string;
  overall_score: number;
  verdict: string;
  score_breakdown: {
    market_opportunity: number;
    problem_clarity: number;
    feasibility: number;
    business_model: number;
    differentiation: number;
  };
  strengths: string[];
  risks: string[];
  recommendations: string[];
  methodology: string;
};

export default function HomePage() {
  const [idea, setIdea] = useState("");
  const [industry, setIndustry] = useState("");
  const [targetAudience, setTargetAudience] = useState("");
  const [budget, setBudget] = useState("500000");
  const [stage, setStage] = useState("idea");
  const [businessModel, setBusinessModel] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(
    event: React.FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();
    setError("");

    if (idea.trim().length < 20) {
      setError(
        "Please describe your startup idea in at least 20 characters."
      );
      return;
    }

    if (budget.trim() === "" || Number(budget) < 0 || !Number.isFinite(Number(budget))) {
      setError("Please enter a valid initial budget.");
      return;
    }

    setLoading(true);

    try {
      const apiBaseUrl = (
        process.env.NEXT_PUBLIC_API_URL ||
        "http://127.0.0.1:8001"
      ).replace(/\/+$/, "");

      const response = await fetch(`${apiBaseUrl}/api/analyze`, {
        method: "POST",
        headers: {
          Accept: "application/json",
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          idea: idea.trim(),
          target_market:
            targetAudience.trim() ||
            industry.trim() ||
            "Not specified",
          budget_inr: Number(budget),
          stage,
          business_model: businessModel.trim() || "Not specified",
          country: "India",
        }),
      });

      const data = await response.json().catch(() => null);

      if (!response.ok) {
        const detail = data?.detail;
        const message = Array.isArray(detail)
          ? detail
              .map((item: { msg?: string }) => item.msg || "Invalid input")
              .join("; ")
          : typeof detail === "string"
            ? detail
            : `Analysis failed with HTTP ${response.status}.`;

        throw new Error(message);
      }

      if (
        !data ||
        typeof data.overall_score !== "number" ||
        !data.score_breakdown ||
        !Array.isArray(data.strengths) ||
        !Array.isArray(data.risks) ||
        !Array.isArray(data.recommendations)
      ) {
        throw new Error(
          "The backend returned an unexpected report format. Please check the API response."
        );
      }

      const report: AnalysisResponse = data;

      sessionStorage.setItem(
        "ventureforge_latest_analysis",
        JSON.stringify(report)
      );

      window.location.assign("/analysis");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to connect to VentureForge. Check that the backend is running."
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
            <span>✦</span>
            Evidence-driven startup intelligence
          </div>

          <h1>
            Turn your startup idea into an{" "}
            <span className="accent-text">
              evidence-backed decision.
            </span>
          </h1>

          <p className="lead">
            Evaluate market opportunity, competition, feasibility, and
            business risks. Get a structured startup scorecard to help
            decide what to build next.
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
              Analyze your idea <span aria-hidden="true">→</span>
            </a>
            <a href="#how-it-works" className="button button-secondary">
              Explore the process
            </a>
          </div>

          <p className="muted" style={{ marginTop: 18, fontSize: 12 }}>
            Structured evaluation · Transparent scoring · Actionable insights
          </p>
        </section>

        <section className="container section" id="analyze">
          <div className="section-heading">
            <h2>Evaluate your startup idea</h2>
            <p>
              Describe your idea. VentureForge will submit it to the
              analysis backend.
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
                  placeholder="Example: An AI-powered platform that helps small retailers forecast demand and manage inventory..."
                  minLength={20}
                  maxLength={5000}
                  required
                />
                <p className="form-hint">
                  Explain the problem, your solution, and why people would
                  use it. {idea.length} characters
                </p>
              </div>

              <div className="form-group">
                <label htmlFor="industry">Industry</label>
                <input
                  id="industry"
                  value={industry}
                  onChange={(event) => setIndustry(event.target.value)}
                  placeholder="e.g. FinTech, EdTech, HealthTech"
                  maxLength={500}
                />
              </div>

              <div className="form-group">
                <label htmlFor="audience">Target customers</label>
                <input
                  id="audience"
                  value={targetAudience}
                  onChange={(event) => setTargetAudience(event.target.value)}
                  placeholder="e.g. College students, small businesses"
                  maxLength={500}
                />
              </div>

              <div className="form-group">
                <label htmlFor="businessModel">Business model</label>
                <input
                  id="businessModel"
                  value={businessModel}
                  onChange={(event) => setBusinessModel(event.target.value)}
                  placeholder="e.g. Subscription, commission, freemium"
                  maxLength={500}
                />
              </div>

              <div className="form-group">
                <label htmlFor="budget">
                  Estimated initial budget (INR)
                </label>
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
                {loading
                  ? "Analyzing your startup idea..."
                  : "Evaluate startup idea →"}
              </button>

              <p
                className="form-hint"
                style={{ textAlign: "center", marginTop: 14 }}
              >
                Results depend on the backend and available evidence.
                A score is an estimate, not a guarantee of success.
              </p>
            </form>

            <div>
              <div className="panel" style={{ marginBottom: 18 }}>
                <span className="eyebrow">01 · Opportunity</span>
                <h3>Is there a real market?</h3>
                <p>
                  Assess the customer problem, demand signals, market
                  opportunity, and potential growth.
                </p>
              </div>

              <div className="panel" style={{ marginBottom: 18 }}>
                <span className="eyebrow">02 · Competition</span>
                <h3>Can you stand out?</h3>
                <p>
                  Identify competing solutions, differentiation
                  opportunities, and barriers to entry.
                </p>
              </div>

              <div className="panel">
                <span className="eyebrow">03 · Feasibility</span>
                <h3>Can you build it?</h3>
                <p>
                  Examine technical complexity, estimated resources,
                  business risks, and recommended next steps.
                </p>
              </div>
            </div>
          </div>
        </section>

        <section className="container section" id="how-it-works">
          <div className="section-heading">
            <h2>From idea to informed decision</h2>
            <p>A structured process designed to make assumptions visible.</p>
          </div>

          <div className="grid">
            <article className="metric">
              <div className="metric-value accent-text">01</div>
              <h3>Understand</h3>
              <p>
                Convert the submitted idea into a structured business
                problem and evaluation requirements.
              </p>
            </article>

            <article className="metric">
              <div className="metric-value accent-text">02</div>
              <h3>Investigate</h3>
              <p>
                Compare market signals, available public data, competitors,
                and feasibility factors.
              </p>
            </article>

            <article className="metric">
              <div className="metric-value accent-text">03</div>
              <h3>Evaluate</h3>
              <p>
                Produce a scorecard, highlight risks, and recommend
                practical validation experiments.
              </p>
            </article>
          </div>
        </section>

        <section className="container section" id="features">
          <div className="panel" style={{ textAlign: "center" }}>
            <span className="eyebrow">Built for founders</span>
            <h2>Make decisions with evidence, not just enthusiasm.</h2>
            <p style={{ maxWidth: 650, margin: "0 auto 24px" }}>
              The long-term vision is to connect startup evaluation with
              product planning and software generation, so validated ideas
              can move toward implementation.
            </p>
            <a href="#analyze" className="button">
              Start your evaluation →
            </a>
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
