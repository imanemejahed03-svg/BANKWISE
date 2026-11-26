
import pandas as pd

from services.model_loader import load_bank_marketing


def predict_bank_marketing(data: dict) -> dict:
    """Prédiction de souscription pour Bank Marketing."""

    bundle = load_bank_marketing()

    model = bundle["model"]
    preprocessor = bundle["preprocessor"]
    threshold = bundle["threshold"]

    # Respecter exactement l'ordre des variables d'entraînement
    feature_order = list(preprocessor.feature_names_in_)

    input_data = pd.DataFrame(
        [[data[column] for column in feature_order]],
        columns=feature_order
    )

    # Prétraitement
    transformed_data = preprocessor.transform(input_data)

    # Probabilité de souscription
    probabilities = model.predict_proba(transformed_data)
    positive_index = list(model.classes_).index(1)
    probability = float(probabilities[0][positive_index])

    # Décision selon le seuil original
    prediction = int(probability >= threshold)

    return {
        "prediction": prediction,
        "probability": probability,
        "threshold": threshold,
        "label": (
            "Souscription probable"
            if prediction == 1
            else "Non-souscription probable"
        )
    }
