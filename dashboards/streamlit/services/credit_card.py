
import pandas as pd

from services.model_loader import load_credit_card


def predict_credit_card(data: dict) -> dict:
    """Détection des fraudes Credit Card."""

    bundle = load_credit_card()

    model = bundle["model"]
    threshold = bundle["threshold"]
    feature_order = bundle["feature_names"]

    input_data = pd.DataFrame(
        [[data[column] for column in feature_order]],
        columns=feature_order
    )

    probabilities = model.predict_proba(input_data)
    positive_index = list(model.classes_).index(1)
    probability = float(probabilities[0][positive_index])

    prediction = int(probability >= threshold)

    return {
        "prediction": prediction,
        "probability": probability,
        "threshold": threshold,
        "label": (
            "Fraudulent Transaction"
            if prediction == 1
            else "Legitimate Transaction"
        )
    }
