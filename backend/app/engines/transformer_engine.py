
from functools import lru_cache
from pathlib import Path

import torch
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
)

# Project root / ml / artifacts / saved model
PROJECT_ROOT = Path(__file__).resolve().parents[3]
MODEL_DIR = (
    PROJECT_ROOT
    / "ml"
    / "artifacts"
    / "ventureforge-transformer"
)

MAX_LENGTH = 192


@lru_cache(maxsize=1)
def load_transformer():
    """Load the saved model once and reuse it between requests."""
    if not (MODEL_DIR / "config.json").exists():
        raise FileNotFoundError(
            f"VentureForge Transformer model not found: {MODEL_DIR}"
        )

    tokenizer = AutoTokenizer.from_pretrained(MODEL_DIR)
    model = AutoModelForSequenceClassification.from_pretrained(
        MODEL_DIR
    )

    if torch.backends.mps.is_available():
        device = torch.device("mps")
    elif torch.cuda.is_available():
        device = torch.device("cuda")
    else:
        device = torch.device("cpu")

    model.to(device)
    model.eval()

    return tokenizer, model, device


def predict_startup_transformer(
    idea: str,
    target_market: str,
    budget_inr: float,
    stage: str,
    business_model: str,
) -> dict:
    """Return experimental Transformer classification scores."""

    tokenizer, model, device = load_transformer()

    text = (
        f"Startup idea: {idea}. "
        f"Target market: {target_market}. "
        f"Estimated budget in INR: {budget_inr}. "
        f"Stage: {stage}. "
        f"Business model: {business_model}."
    )

    inputs = tokenizer(
        text,
        return_tensors="pt",
        truncation=True,
        padding="max_length",
        max_length=MAX_LENGTH,
    )

    inputs = {
        key: value.to(device)
        for key, value in inputs.items()
    }

    with torch.inference_mode():
        outputs = model(**inputs)
        probabilities = torch.softmax(
            outputs.logits, dim=-1
        )[0].detach().cpu()

    predicted_class = int(probabilities.argmax().item())
    labels = model.config.id2label

    class_scores = {
        str(labels[i]): round(float(probabilities[i].item()), 4)
        for i in range(len(probabilities))
    }

    return {
        "prediction": str(labels[predicted_class]),
        "class_id": predicted_class,
        "class_scores": class_scores,
        "model_name": "DistilBERT Transformer",
        "model_device": str(device),
        "training_data": "20 synthetic demonstration examples",
        "experimental": True,
        "limitations": [
            "The model was fine-tuned on a very small synthetic dataset.",
            "Its predictions are not validated estimates of startup success.",
            "Class scores are model outputs, not verified success probabilities.",
        ],
    }
