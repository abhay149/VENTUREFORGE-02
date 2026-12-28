from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = PROJECT_ROOT / "ml" / "data" / "startup_ideas.csv"

REQUIRED_COLUMNS = [
    "idea",
    "target_market",
    "budget_inr",
    "stage",
    "business_model",
    "label",
    "source",
]


def main():
    print("VentureForge dataset validation started.")
    print(f"Dataset: {DATA_PATH}")

    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATA_PATH}"
        )

    df = pd.read_csv(DATA_PATH)

    missing = [
        column
        for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing required columns: {missing}"
        )

    df = df[REQUIRED_COLUMNS].copy()

    text_columns = [
        "idea",
        "target_market",
        "stage",
        "business_model",
        "source",
    ]

    for column in text_columns:
        df[column] = df[column].fillna("").astype(str).str.strip()

    df["budget_inr"] = pd.to_numeric(
        df["budget_inr"], errors="coerce"
    )

    df["label"] = pd.to_numeric(
        df["label"], errors="coerce"
    )

    empty_ideas = df["idea"].eq("")
    invalid_budget = (
        df["budget_inr"].isna()
        | (df["budget_inr"] < 0)
    )
    invalid_labels = ~df["label"].isin([0, 1])
    empty_sources = df["source"].eq("")

    invalid_rows = (
        empty_ideas
        | invalid_budget
        | invalid_labels
        | empty_sources
    )

    print(f"Total rows: {len(df)}")
    print(f"Invalid rows: {int(invalid_rows.sum())}")

    if invalid_rows.any():
        print("\nRows needing correction:")
        print(
            df.loc[
                invalid_rows,
                REQUIRED_COLUMNS,
            ].to_string(index=False)
        )

        raise ValueError(
            "Fix the invalid rows above, then run this script again."
        )

    df["label"] = df["label"].astype(int)

    before = len(df)

    df = df.drop_duplicates(
        subset=["idea"],
        keep="first",
    ).reset_index(drop=True)

    removed = before - len(df)

    print(f"Duplicate ideas removed from validation copy: {removed}")
    print(f"Unique ideas: {len(df)}")

    print("\nLabel distribution:")
    print(
        df["label"]
        .value_counts()
        .sort_index()
        .rename(index={
            0: "0 - Needs more validation",
            1: "1 - Promising pattern",
        })
        .to_string()
    )

    print("\nSource distribution:")
    print(df["source"].value_counts().to_string())

    print("\nDataset validation passed.")

    if df["label"].nunique() < 2:
        print(
            "WARNING: Both labels (0 and 1) are required "
            "before binary classification training."
        )

    if len(df) < 100:
        print(
            "WARNING: This dataset is small for Transformer "
            "fine-tuning. Evaluation may be unreliable."
        )

    print(
        "\nReminder: labels describe the supplied labeling criteria; "
        "they do not automatically represent actual startup success."
    )


if __name__ == "__main__":
    main()
