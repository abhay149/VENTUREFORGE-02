from pathlib import Path
import pandas as pd
import json

ROOT = Path(__file__).resolve().parent
DATASET_DIR = ROOT / "data" / "research" / "ventureforge_research_dataset"

input_file = DATASET_DIR / "startup_research_dataset.csv"
output_file = DATASET_DIR / "evidence_review_queue.csv"
summary_file = DATASET_DIR / "evidence_queue_summary.json"

if not input_file.exists():
    raise FileNotFoundError(
        f"Dataset not found: {input_file}\n"
        "Run build_research_dataset.py first."
    )

df = pd.read_csv(input_file, dtype=str).fillna("")

# Prioritize records with descriptions for human evidence review.
df["description_available"] = (
    df["description"].str.strip().ne("")
)

df["evidence_review_status"] = "pending"
df["evidence_quality"] = "not_assessed"
df["independent_source_count"] = 0
df["review_decision"] = "not_reviewed"

df["review_priority"] = df["description_available"].map({
    True: "description_available",
    False: "missing_description",
})

# Do not treat a company listing or website response as proof of success.
df["review_instruction"] = (
    "Find independent, dated evidence for specific claims. "
    "Record source URLs, publication dates, supported claims, "
    "limitations, and reviewer notes. Leave outcomes unknown "
    "unless supported by an explicit, documented definition."
)

df.to_csv(output_file, index=False)

summary = {
    "input_records": int(len(df)),
    "records_with_descriptions": int(
        df["description_available"].sum()
    ),
    "records_missing_descriptions": int(
        (~df["description_available"]).sum()
    ),
    "records_reviewed": 0,
    "records_with_independent_evidence": 0,
    "success_failure_labels_created": 0,
    "output": str(output_file.relative_to(ROOT)),
}

summary_file.write_text(
    json.dumps(summary, indent=2),
    encoding="utf-8",
)

print("Evidence review queue created.")
print(json.dumps(summary, indent=2))
print("\nPriority counts:")
print(df["review_priority"].value_counts().to_string())
print("\nFirst 5 queue records:")
print(
    df[[
        "research_record_id",
        "company_name",
        "description_available",
        "review_priority",
        "evidence_review_status",
        "review_decision",
    ]].head().to_string(index=False)
)
print("\nNo success/failure labels were generated.")
