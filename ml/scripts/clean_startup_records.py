
from pathlib import Path
import json
import re
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data/research/yc_company_records.csv"
OUT = ROOT / "data/research"

def normalize_name(value):
    value = str(value).strip().lower()
    return re.sub(r"\s+", " ", value)

def main():
    if not INPUT.exists():
        raise FileNotFoundError(f"Input not found: {INPUT}")

    df = pd.read_csv(INPUT).fillna("")

    required = [
        "company_name", "description", "website", "batch",
        "industry", "status", "source_url", "collected_at"
    ]

    missing_columns = [c for c in required if c not in df.columns]
    if missing_columns:
        raise ValueError(f"Missing columns: {missing_columns}")

    df = df[required].copy()

    for column in required:
        df[column] = df[column].astype(str).str.strip()

    df["normalized_name"] = df["company_name"].map(normalize_name)

    # Keep records without descriptions for separate review.
    missing_descriptions = df[df["description"].eq("")].copy()
    missing_descriptions.to_csv(
        OUT / "yc_records_missing_descriptions.csv", index=False
    )

    # Keep records with no usable company name separate.
    missing_names = df[df["normalized_name"].eq("")].copy()
    missing_names.to_csv(OUT / "yc_records_missing_names.csv", index=False)

    valid_names = df[df["normalized_name"].ne("")].copy()

    # Preserve all extra records for manual duplicate review.
    duplicate_mask = valid_names.duplicated(
        subset=["normalized_name"], keep="first"
    )
    duplicates = valid_names[duplicate_mask].copy()
    duplicates.to_csv(OUT / "yc_possible_duplicates.csv", index=False)

    # One record per normalized company name; retain first occurrence.
    cleaned = valid_names.drop_duplicates(
        subset=["normalized_name"], keep="first"
    ).copy()

    # Add an explicit note: status is not a startup-idea quality label.
    cleaned["research_label"] = ""
    cleaned["label_evidence"] = ""
    cleaned["review_status"] = "not_reviewed"

    cleaned.to_csv(OUT / "yc_company_records_clean.csv", index=False)

    status_counts = (
        cleaned["status"].value_counts(dropna=False).to_dict()
    )

    report = {
        "input_file": str(INPUT),
        "input_rows": int(len(df)),
        "unique_normalized_names": int(
            cleaned["normalized_name"].nunique()
        ),
        "possible_duplicates_saved": int(len(duplicates)),
        "missing_descriptions_saved": int(len(missing_descriptions)),
        "missing_names_saved": int(len(missing_names)),
        "cleaned_rows": int(len(cleaned)),
        "status_counts_after_deduplication": status_counts,
        "labels_created": 0,
        "note": (
            "Company status is not an idea-quality label. "
            "Research labels must be added only after evidence review."
        ),
    }

    (OUT / "yc_cleaning_report.json").write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print("Cleaning and audit complete.")
    print(json.dumps(report, indent=2))
    print("\nOriginal data was not changed.")

if __name__ == "__main__":
    main()
