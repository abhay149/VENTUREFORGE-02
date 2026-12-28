
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

INPUT = ROOT / "data/research/startup_research_queue.csv"
OUTPUT = ROOT / "data/research/startup_research_sample.csv"

SAMPLE_SIZE = 20
RANDOM_SEED = 42


def main():
    df = pd.read_csv(INPUT, dtype=str).fillna("")

    # Select only records with usable descriptions.
    df["description"] = df["description"].str.strip()
    candidates = df[
        (df["company_name"].str.strip() != "")
        & (df["description"].str.len() >= 25)
    ].copy()

    if len(candidates) < SAMPLE_SIZE:
        raise ValueError(
            f"Only {len(candidates)} eligible records found."
        )

    # Reproducible random sample; no outcome labels are inferred.
    sample = candidates.sample(
        n=SAMPLE_SIZE,
        random_state=RANDOM_SEED,
    ).copy()

    sample["evidence_url_1"] = ""
    sample["evidence_url_2"] = ""
    sample["evidence_summary"] = ""
    sample["evidence_date"] = ""
    sample["research_category"] = ""
    sample["label_rationale"] = ""
    sample["reviewer"] = ""
    sample["review_status"] = "pending_evidence_review"

    sample.to_csv(OUTPUT, index=False)

    print("Research sample created.")
    print("Sample size:", len(sample))
    print("Random seed:", RANDOM_SEED)
    print("Output:", OUTPUT)
    print("\nSelected companies:")
    print(
        sample[["company_name", "status", "description"]]
        .to_string(index=False)
    )
    print(
        "\nAll labels remain blank until evidence is reviewed."
    )


if __name__ == "__main__":
    main()
