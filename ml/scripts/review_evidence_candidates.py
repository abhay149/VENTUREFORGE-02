
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

SOURCE = ROOT / "data/research/openalex_evidence_candidates_v2.csv"
OUTPUT = ROOT / "data/research/openalex_evidence_review.csv"

def classify(company, title):
    title = str(title).lower()

    rules = {
        "Bun": [
            "javascript", "runtime", "developer tools", "node.js",
            "package", "static analysis", "framework"
        ],
        "Powerdocs": [
            "document", "proposal", "sales", "business process",
            "workflow", "automation"
        ],
        "MetricWire": [
            "experience sampling", "mobile research", "mobile notification",
            "survey", "sampling", "smartphone"
        ],
        "Peer": [
            "freight", "transport", "brokerage", "logistics",
            "road freight", "digital platform"
        ],
        "EdotEnv": [
            "quantitative finance", "portfolio", "reinforcement learning",
            "machine learning", "financial agent", "statistical arbitrage"
        ],
    }

    matched = [
        term for term in rules.get(company, [])
        if term in title
    ]

    if len(matched) >= 2:
        return "possible_relevance", ", ".join(matched)

    if matched:
        return "needs_review", ", ".join(matched)

    return "needs_review", "No strong title keyword match"

def main():
    df = pd.read_csv(SOURCE, dtype=str).fillna("")

    classifications = [
        classify(row["company_name"], row["paper_title"])
        for _, row in df.iterrows()
    ]

    df["initial_screen"] = [x[0] for x in classifications]
    df["matched_title_terms"] = [x[1] for x in classifications]

    # Human review is still required. This script does not
    # accept papers as evidence or create startup-success labels.
    df["review_status"] = "pending_human_review"
    df["abstract_reviewed"] = "no"
    df["accepted_as_evidence"] = "no"
    df["review_notes"] = ""
    df["evidence_claim"] = ""
    df["evidence_type"] = ""

    df.to_csv(OUTPUT, index=False)

    print("Evidence review file created.")
    print("Total candidates:", len(df))
    print("\nInitial title screening:")
    print(df.groupby(["company_name", "initial_screen"]).size())
    print("\nOutput:", OUTPUT)
    print("No paper was automatically accepted as evidence.")

if __name__ == "__main__":
    main()
