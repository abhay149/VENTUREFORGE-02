from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "research"
OUT = DATA / "ventureforge_research_dataset"

OUT.mkdir(parents=True, exist_ok=True)

source = DATA / "yc_company_records_clean.csv"
if not source.exists():
    raise FileNotFoundError(f"Missing source file: {source}")

df = pd.read_csv(source, dtype=str).fillna("")

# Keep only fields present in the source.
columns = [
    "company_name",
    "description",
    "website",
    "batch",
    "industry",
    "status",
    "source_url",
    "collected_at",
    "research_label",
    "label_evidence",
    "review_status",
]

columns = [column for column in columns if column in df.columns]
research = df[columns].copy()

# Add explicit fields for evidence collection and review.
defaults = {
    "evidence_url_1": "",
    "evidence_url_2": "",
    "evidence_publication_date": "",
    "evidence_claim": "",
    "evidence_supports": "",
    "evidence_limitations": "",
    "outcome_label": "",
    "outcome_label_definition": "",
    "reviewer": "",
    "review_notes": "",
}

for column, default in defaults.items():
    if column not in research.columns:
        research[column] = default

# Preserve uncertainty. Do not infer outcomes from company status.
research["evidence_status"] = "not_collected"
research["outcome_label_status"] = "unknown"
research["label_source_type"] = "none"

research["record_id"] = (
    research["company_name"].str.strip().str.lower()
)

research["record_id"] = research["record_id"].where(
    research["record_id"] != "",
    "missing_name"
)

research.insert(
    0,
    "research_record_id",
    [
        f"VF-{i:05d}"
        for i in range(1, len(research) + 1)
    ],
)

# Write a separate, review-ready dataset.
dataset_path = OUT / "startup_research_dataset.csv"
research.to_csv(dataset_path, index=False)

summary = {
    "source_file": str(source.relative_to(ROOT)),
    "output_file": str(dataset_path.relative_to(ROOT)),
    "records": int(len(research)),
    "records_with_descriptions": int(
        research["description"].str.strip().ne("").sum()
    ),
    "records_with_existing_labels": int(
        research["research_label"].str.strip().ne("").sum()
    ),
    "records_with_label_evidence": int(
        research["label_evidence"].str.strip().ne("").sum()
    ),
    "outcome_labels_assigned_by_this_script": 0,
    "important_limit": (
        "Company status is preserved as source data but is not "
        "converted into a startup success/failure label."
    ),
}

summary_path = OUT / "dataset_build_summary.json"
summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

print("\nResearch dataset created.")
print(json.dumps(summary, indent=2))
print("\nFirst 5 records:")
print(research.head().to_string(index=False))
print("\nOriginal source file was not modified.")
