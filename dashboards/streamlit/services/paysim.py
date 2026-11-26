
import pandas as pd

from services.model_loader import load_paysim


def predict_paysim(data: dict) -> dict:
    """Détection des transactions frauduleuses PaySim."""

    bundle = load_paysim()

    model = bundle["model"]
    preprocessor = bundle["preprocessor"]
    threshold = bundle["threshold"]

    feature_order = list(preprocessor.feature_names_in_)

    input_data = pd.DataFrame(
        [[data[column] for column in feature_order]],
        columns=feature_order
    )

    transformed_data = preprocessor.transform(input_data)

    probabilities = model.predict_proba(transformed_data)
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
