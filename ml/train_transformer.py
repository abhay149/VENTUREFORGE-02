
from pathlib import Path
import json
import random

import numpy as np
import pandas as pd
import torch

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split
from torch.utils.data import Dataset, DataLoader
from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
    get_linear_schedule_with_warmup,
)
from torch.optim import AdamW


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_PATH = PROJECT_ROOT / "ml" / "data" / "startup_ideas.csv"

OUTPUT_DIR = (
    PROJECT_ROOT
    / "ml"
    / "artifacts"
    / "ventureforge-transformer"
)

MODEL_NAME = "distilbert/distilbert-base-uncased"

RANDOM_SEED = 42
MAX_LENGTH = 192
BATCH_SIZE = 4
EPOCHS = 3
LEARNING_RATE = 2e-5

MIN_TOTAL_EXAMPLES = 20
MIN_EXAMPLES_PER_CLASS = 10

ID2LABEL = {
    0: "Needs more validation",
    1: "Promising pattern",
}

LABEL2ID = {
    "Needs more validation": 0,
    "Promising pattern": 1,
}


# --------------------------------------------------
# REPRODUCIBILITY
# --------------------------------------------------

def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)

    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)

    if torch.backends.mps.is_available():
        torch.mps.manual_seed(seed)


# --------------------------------------------------
# DATASET
# --------------------------------------------------

class StartupDataset(Dataset):
    def __init__(self, texts, labels, tokenizer):
        self.encodings = tokenizer(
            texts,
            truncation=True,
            padding="max_length",
            max_length=MAX_LENGTH,
            return_tensors="pt",
        )

        self.labels = torch.tensor(
            labels,
            dtype=torch.long,
        )

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, index):
        item = {
            key: value[index]
            for key, value in self.encodings.items()
        }

        item["labels"] = self.labels[index]

        return item


def build_text(row) -> str:
    """Combine startup idea attributes into Transformer input text."""

    return (
        f"Startup idea: {row['idea']}. "
        f"Target market: {row['target_market']}. "
        f"Estimated budget in INR: {row['budget_inr']}. "
        f"Stage: {row['stage']}. "
        f"Business model: {row['business_model']}."
    )


def load_and_validate_dataset() -> pd.DataFrame:
    print(f"Dataset path: {DATA_PATH}")

    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATA_PATH}\n"
            "Check that ml/data/startup_ideas.csv exists."
        )

    df = pd.read_csv(DATA_PATH)

    required = [
        "idea",
        "target_market",
        "budget_inr",
        "stage",
        "business_model",
        "label",
        "source",
    ]

    missing = [
        column
        for column in required
        if column not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Dataset is missing required columns: {missing}"
        )

    if df.empty:
        raise ValueError("The startup dataset is empty.")

    df = df[required].copy()

    text_columns = [
        "idea",
        "target_market",
        "stage",
        "business_model",
        "source",
    ]

    for column in text_columns:
        df[column] = (
            df[column]
            .fillna("")
            .astype(str)
            .str.strip()
        )

    df["budget_inr"] = pd.to_numeric(
        df["budget_inr"],
        errors="coerce",
    )

    df["label"] = pd.to_numeric(
        df["label"],
        errors="coerce",
    )

    invalid = (
        df["idea"].eq("")
        | df["target_market"].eq("")
        | df["stage"].eq("")
        | df["business_model"].eq("")
        | df["source"].eq("")
        | df["budget_inr"].isna()
        | (df["budget_inr"] < 0)
        | ~df["label"].isin([0, 1])
    )

    if invalid.any():
        raise ValueError(
            f"{int(invalid.sum())} invalid rows found. "
            "Correct the CSV before training."
        )

    df["label"] = df["label"].astype(int)

    # Remove duplicate ideas before splitting the dataset.
    df["idea_key"] = (
        df["idea"]
        .str.lower()
        .str.replace(r"\s+", " ", regex=True)
    )

    original_count = len(df)

    df = (
        df.drop_duplicates(
            subset=["idea_key"],
            keep="first",
        )
        .drop(columns=["idea_key"])
        .reset_index(drop=True)
    )

    removed = original_count - len(df)

    print(f"Duplicate ideas removed: {removed}")

    if df["label"].nunique() != 2:
        raise ValueError(
            "Both labels are required: 0 and 1."
        )

    class_counts = df["label"].value_counts()

    if class_counts.min() < MIN_EXAMPLES_PER_CLASS:
        raise ValueError(
            f"At least {MIN_EXAMPLES_PER_CLASS} examples "
            "per class are required for this experiment."
        )

    if len(df) < MIN_TOTAL_EXAMPLES:
        raise ValueError(
            f"At least {MIN_TOTAL_EXAMPLES} unique examples "
            "are required for this experiment."
        )

    print(f"Unique examples: {len(df)}")
    print(f"Label distribution: {class_counts.to_dict()}")
    print(
        "Source distribution: "
        f"{df['source'].value_counts().to_dict()}"
    )

    all_synthetic = df["source"].eq("synthetic_demo").all()

    if all_synthetic:
        print("\n" + "!" * 65)
        print("WARNING: ALL TRAINING DATA IS SYNTHETIC.")
        print(
            "This run demonstrates Transformer fine-tuning only."
        )
        print(
            "It does not establish real-world startup success accuracy."
        )
        print("!" * 65)

    return df


# --------------------------------------------------
# MODEL TRAINING
# --------------------------------------------------

def main():
    print("\nVENTUREFORGE TRANSFORMER TRAINING")
    print("=" * 60)

    set_seed(RANDOM_SEED)

    df = load_and_validate_dataset()

    # Hold out data before fine-tuning.
    train_df, test_df = train_test_split(
        df,
        test_size=0.20,
        random_state=RANDOM_SEED,
        stratify=df["label"],
    )

    train_df = train_df.reset_index(drop=True)
    test_df = test_df.reset_index(drop=True)

    print(f"\nTraining examples: {len(train_df)}")
    print(f"Test examples: {len(test_df)}")

    if len(test_df) < 10:
        print(
            "WARNING: The test set is very small. "
            "Evaluation metrics will be highly uncertain."
        )

    if torch.backends.mps.is_available():
        device = torch.device("mps")
    elif torch.cuda.is_available():
        device = torch.device("cuda")
    else:
        device = torch.device("cpu")

    print(f"Device: {device}")
    print(f"Pretrained Transformer: {MODEL_NAME}")

    print("\nLoading tokenizer and pretrained model...")

    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)

    model = AutoModelForSequenceClassification.from_pretrained(
        MODEL_NAME,
        num_labels=2,
        id2label=ID2LABEL,
        label2id=LABEL2ID,
    )

    train_texts = [
        build_text(row)
        for _, row in train_df.iterrows()
    ]

    test_texts = [
        build_text(row)
        for _, row in test_df.iterrows()
    ]

    train_dataset = StartupDataset(
        train_texts,
        train_df["label"].tolist(),
        tokenizer,
    )

    test_dataset = StartupDataset(
        test_texts,
        test_df["label"].tolist(),
        tokenizer,
    )

    train_loader = DataLoader(
        train_dataset,
        batch_size=BATCH_SIZE,
        shuffle=True,
    )

    test_loader = DataLoader(
        test_dataset,
        batch_size=BATCH_SIZE,
        shuffle=False,
    )

    model.to(device)

    optimizer = AdamW(
        model.parameters(),
        lr=LEARNING_RATE,
        weight_decay=0.01,
    )

    total_steps = len(train_loader) * EPOCHS

    scheduler = get_linear_schedule_with_warmup(
        optimizer,
        num_warmup_steps=max(1, total_steps // 10),
        num_training_steps=total_steps,
    )

    # Fine-tune the pretrained Transformer.
    print("\nFine-tuning started.")

    for epoch in range(EPOCHS):
        model.train()
        total_loss = 0.0

        for batch in train_loader:
            batch = {
                key: value.to(device)
                for key, value in batch.items()
            }

            optimizer.zero_grad()

            outputs = model(**batch)
            loss = outputs.loss

            loss.backward()

            torch.nn.utils.clip_grad_norm_(
                model.parameters(),
                max_norm=1.0,
            )

            optimizer.step()
            scheduler.step()

            total_loss += loss.item()

        average_loss = total_loss / max(
            1,
            len(train_loader),
        )

        print(
            f"Epoch {epoch + 1}/{EPOCHS} "
            f"- training loss: {average_loss:.4f}"
        )

    # --------------------------------------------------
    # EVALUATION
    # --------------------------------------------------

    print("\nEvaluating on held-out test examples...")

    model.eval()

    all_predictions = []
    all_labels = []

    with torch.no_grad():
        for batch in test_loader:
            labels = batch["labels"].cpu().numpy()

            inputs = {
                key: value.to(device)
                for key, value in batch.items()
                if key != "labels"
            }

            outputs = model(**inputs)

            predictions = (
                outputs.logits
                .argmax(dim=-1)
                .cpu()
                .numpy()
            )

            all_predictions.extend(
                predictions.tolist()
            )

            all_labels.extend(
                labels.tolist()
            )

    metrics = {
        "experiment": "VentureForge experimental Transformer fine-tuning",
        "dataset": str(DATA_PATH),
        "total_unique_examples": len(df),
        "training_examples": len(train_df),
        "test_examples": len(all_labels),
        "label_distribution": {
            str(key): int(value)
            for key, value in df["label"].value_counts().items()
        },
        "accuracy": float(
            accuracy_score(all_labels, all_predictions)
        ),
        "precision_macro": float(
            precision_score(
                all_labels,
                all_predictions,
                average="macro",
                zero_division=0,
            )
        ),
        "recall_macro": float(
            recall_score(
                all_labels,
                all_predictions,
                average="macro",
                zero_division=0,
            )
        ),
        "f1_macro": float(
            f1_score(
                all_labels,
                all_predictions,
                average="macro",
                zero_division=0,
            )
        ),
        "confusion_matrix": confusion_matrix(
            all_labels,
            all_predictions,
            labels=[0, 1],
        ).tolist(),
        "model_name": MODEL_NAME,
        "random_seed": RANDOM_SEED,
        "epochs": EPOCHS,
        "batch_size": BATCH_SIZE,
        "learning_rate": LEARNING_RATE,
        "label_meaning": ID2LABEL,
        "synthetic_only": bool(
            df["source"].eq("synthetic_demo").all()
        ),
        "limitations": [
            "This is a small experimental dataset.",
            "Synthetic labels do not represent verified startup outcomes.",
            "Test metrics are unstable with a very small test set.",
            "Predictions are not validated investment advice.",
        ],
    }

    print("\nEvaluation metrics:")
    print(json.dumps(metrics, indent=2))

    print("\nClassification report:")
    print(
        classification_report(
            all_labels,
            all_predictions,
            labels=[0, 1],
            target_names=[
                ID2LABEL[0],
                ID2LABEL[1],
            ],
            zero_division=0,
        )
    )

    # --------------------------------------------------
    # SAVE MODEL AND RESULTS
    # --------------------------------------------------

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    model.save_pretrained(OUTPUT_DIR)
    tokenizer.save_pretrained(OUTPUT_DIR)

    evaluation_path = OUTPUT_DIR / "evaluation.json"

    with open(
        evaluation_path,
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            metrics,
            file,
            indent=2,
        )

    print("\n" + "=" * 60)
    print("TRAINING COMPLETE")
    print(f"Saved model: {OUTPUT_DIR}")
    print(f"Saved evaluation: {evaluation_path}")
    print(
        "The saved model is fine-tuned, but its predictive "
        "validity has not been established."
    )


if __name__ == "__main__":
    main()
