
from pathlib import Path
from urllib.parse import urlparse
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

INPUT = ROOT / "data/research/startup_research_sample.csv"
OUTPUT = ROOT / "data/research/startup_website_audit.csv"


def normalize_url(value):
    value = str(value).strip()

    if not value:
        return "", "missing_url"

    if not value.startswith(("http://", "https://")):
        value = "https://" + value

    parsed = urlparse(value)

    if parsed.scheme not in {"http", "https"}:
        return value, "invalid_scheme"

    if not parsed.netloc or "." not in parsed.netloc:
        return value, "invalid_domain"

    return value, "url_format_ok"


def main():
    df = pd.read_csv(INPUT, dtype=str).fillna("")

    if "website" not in df.columns:
        raise ValueError("The input CSV has no 'website' column.")

    results = []

    for _, row in df.iterrows():
        website, audit_status = normalize_url(row["website"])

        results.append({
            "company_name": row["company_name"],
            "description": row["description"],
            "company_status": row["status"],
            "original_website": row["website"],
            "normalized_website": website,
            "url_audit_status": audit_status,
            "evidence_url_1": "",
            "evidence_url_2": "",
            "evidence_summary": "",
            "evidence_date": "",
            "research_category": "",
            "label_rationale": "",
            "review_status": "pending_manual_evidence_review",
        })

    audit = pd.DataFrame(results)
    audit.to_csv(OUTPUT, index=False)

    print("Website audit file created.")
    print("Rows:", len(audit))
    print("\nURL format results:")
    print(audit["url_audit_status"].value_counts().to_string())
    print("\nOutput:", OUTPUT)
    print(
        "\nNote: URL format checks do not prove that a website "
        "is online or that its claims are accurate."
    )


if __name__ == "__main__":
    main()
