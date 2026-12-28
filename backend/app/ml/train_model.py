from pathlib import Path

import joblib
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_PATH = BASE_DIR / "data" / "startup_ideas.csv"
MODEL_DIR = BASE_DIR / "models"
MODEL_PATH = MODEL_DIR / "startup_classifier.joblib"


def main():
    print("VentureForge model training started.")

    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_PATH}")

    df = pd.read_csv(DATA_PATH)
    required = [
        "idea", "target_market", "budget_inr",
        "stage", "business_model", "label"
    ]

    missing = set(required) - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")

    df = df[required].dropna().copy()
    df["idea"] = df["idea"].astype(str).str.strip()
    df["budget_inr"] = pd.to_numeric(
        df["budget_inr"], errors="coerce"
    )
    df["label"] = pd.to_numeric(
        df["label"], errors="coerce"
    )
    df = df.dropna()

    if df["label"].nunique() != 2:
        raise ValueError("Dataset must contain both labels: 0 and 1.")

    if df["label"].value_counts().min() < 2:
        raise ValueError("Each label needs at least two examples.")

    X = df[
        [
            "idea", "target_market", "budget_inr",
            "stage", "business_model"
        ]
    ]
    y = df["label"].astype(int)

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.25,
        random_state=42,
        stratify=y,
    )

    preprocessing = ColumnTransformer(
        transformers=[
            (
                "idea_text",
                TfidfVectorizer(
                    lowercase=True,
                    ngram_range=(1, 2),
                    max_features=5000,
                ),
                "idea",
            ),
            (
                "categories",
                OneHotEncoder(handle_unknown="ignore"),
                ["target_market", "stage", "business_model"],
            ),
            (
                "budget",
                StandardScaler(with_mean=False),
                ["budget_inr"],
            ),
        ]
    )

    model = Pipeline(
        steps=[
            ("preprocessing", preprocessing),
            (
                "classifier",
                LogisticRegression(
                    max_iter=1000,
                    class_weight="balanced",
                    random_state=42,
                ),
            ),
        ]
    )

    print(f"Usable examples: {len(df)}")
    print(f"Training examples: {len(X_train)}")
    print(f"Test examples: {len(X_test)}")
    print("Fitting model...")

    model.fit(X_train, y_train)
    predictions = model.predict(X_test)

    print(f"\nTest accuracy: {accuracy_score(y_test, predictions):.2%}")
    print(
        classification_report(
            y_test,
            predictions,
            labels=[0, 1],
            target_names=["Needs more validation", "Promising pattern"],
            zero_division=0,
        )
    )

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_PATH)

    print(f"Model saved to: {MODEL_PATH}")
    print(
        "Note: this is an experimental baseline trained on a tiny, "
        "manually labeled dataset—not a verified startup-success predictor."
    )


if __name__ == "__main__":
    main()
