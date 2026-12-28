
from pathlib import Path

import torch
from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
)

MODEL_DIR = (
    Path(__file__).resolve().parent
    / "artifacts"
    / "ventureforge-transformer"
)

MAX_LENGTH = 192


def load_model():
    if not MODEL_DIR.exists():
        raise FileNotFoundError(
            f"Trained model not found: {MODEL_DIR}"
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


def predict_startup(
    idea,
    target_market,
    budget_inr,
    stage,
    business_model,
    tokenizer,
    model,
    device,
):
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

    with torch.no_grad():
        outputs = model(**inputs)
        probabilities = torch.softmax(
            outputs.logits,
            dim=-1,
        )[0]

    predicted_class = int(
        torch.argmax(probabilities).item()
    )

    labels = model.config.id2label

    return {
        "prediction": labels[predicted_class],
        "class_id": predicted_class,
        "class_probabilities": {
            labels[i]: round(float(probabilities[i].item()), 4)
            for i in range(len(probabilities))
        },
        "model": "DistilBERT Transformer",
        "warning": (
            "Experimental result based on a very small synthetic "
            "dataset. Probabilities are model scores, not verified "
            "probabilities of startup success."
        ),
    }


if __name__ == "__main__":
    tokenizer, model, device = load_model()

    result = predict_startup(
        idea="An AI platform that helps small businesses manage inventory",
        target_market="Small businesses in India",
        budget_inr=500000,
        stage="Prototype",
        business_model="Monthly subscription",
        tokenizer=tokenizer,
        model=model,
        device=device,
    )

    print("\nVENTUREFORGE TRANSFORMER PREDICTION")
    print("=" * 45)
    print(f"Device: {device}")
    print(f"Prediction: {result['prediction']}")
    print("\nClass scores:")

    for label, score in result["class_probabilities"].items():
        print(f"  {label}: {score:.2%}")

    print(f"\nWarning: {result['warning']}")
