
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

SAMPLE = ROOT / "data/research/startup_research_sample.csv"
CHECKS = ROOT / "data/research/startup_website_checks.csv"
OUTPUT = ROOT / "data/research/startup_evidence_review.csv"


def main():
    sample = pd.read_csv(SAMPLE, dtype=str).fillna("")
    checks = pd.read_csv(CHECKS, dtype=str).fillna("")

    # Keep one row per sampled company and attach its website check.
    check_columns = [
        "company_name",
        "final_url",
        "http_status",
        "check_result",
        "checked_at_utc",
    ]

    merged = sample.merge(
        checks[check_columns],
        on="company_name",
        how="left",
    )

    merged["evidence_source_type"] = ""
    merged["evidence_publication_date"] = ""
    merged["evidence_claim"] = ""
    merged["evidence_supports"] = ""
    merged["evidence_limitations"] = ""
    merged["research_category"] = ""
    merged["label_rationale"] = ""
    merged["reviewer"] = ""
    merged["review_status"] = "pending_independent_evidence"

    columns = [
        "company_name",
        "description",
        "status",
        "website",
        "final_url",
        "http_status",
        "check_result",
        "checked_at_utc",
        "evidence_url_1",
        "evidence_url_2",
        "evidence_source_type",
        "evidence_publication_date",
        "evidence_claim",
        "evidence_supports",
        "evidence_limitations",
        "research_category",
        "label_rationale",
        "reviewer",
        "review_status",
    ]

    merged[columns].to_csv(OUTPUT, index=False)

    print("Evidence review file created.")
    print("Companies:", len(merged))
    print("Pending evidence review:", len(merged))
    print("Assigned research categories:",
          (merged["research_category"].str.strip() != "").sum())
    print("Output:", OUTPUT)
    print(
        "\nNo labels were assigned automatically. "
        "A company description or HTTP status is not independent "
        "evidence of market viability."
    )


if __name__ == "__main__":
    main()
