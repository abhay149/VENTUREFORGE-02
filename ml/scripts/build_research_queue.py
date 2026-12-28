
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data/research/yc_company_records_clean.csv"
OUTPUT = ROOT / "data/research/startup_research_queue.csv"

def main():
    df = pd.read_csv(INPUT, dtype=str).fillna("")

    # Keep only companies with descriptions worth researching.
    df["description_length"] = (
        df["description"].str.strip().str.len()
    )

    queue = df[
        (df["company_name"].str.strip() != "")
        & (df["description_length"] >= 25)
    ].copy()

    # These fields must be completed after checking evidence.
    queue["evidence_url_1"] = ""
    queue["evidence_url_2"] = ""
    queue["evidence_summary"] = ""
    queue["evidence_date"] = ""
    queue["research_category"] = ""
    queue["label_rationale"] = ""
    queue["reviewer"] = ""
    queue["review_status"] = "pending_evidence_review"

    columns = [
        "company_name",
        "description",
        "website",
        "batch",
        "industry",
        "status",
        "source_url",
        "evidence_url_1",
        "evidence_url_2",
        "evidence_summary",
        "evidence_date",
        "research_category",
        "label_rationale",
        "reviewer",
        "review_status",
    ]

    queue[columns].to_csv(OUTPUT, index=False)

    print("Research queue created.")
    print("Eligible descriptions:", len(queue))
    print("Output:", OUTPUT)
    print("\nReview status:")
    print(queue["review_status"].value_counts().to_string())
    print(
        "\nNo research labels were inferred from company status. "
        "Verify evidence before assigning any category."
    )

if __name__ == "__main__":
    main()
