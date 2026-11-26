
from pathlib import Path
import joblib


# Chemin principal du projet BANKWISE
PROJECT_ROOT = Path(__file__).resolve().parents[3]
MODELS_DIR = PROJECT_ROOT / "models"


def load_bank_marketing():
    """Charger le modèle Bank Marketing et ses composants."""

    model = joblib.load(
        MODELS_DIR / "bank_marketing_rf.pkl"
    )

    preprocessor = joblib.load(
        MODELS_DIR / "bank_marketing_preprocessor.pkl"
    )

    threshold = joblib.load(
        MODELS_DIR / "bank_marketing_threshold.pkl"
    )

    return {
        "model": model,
        "preprocessor": preprocessor,
        "threshold": float(threshold),
    }


def load_paysim():
    """Charger le modèle PaySim."""

    bundle = joblib.load(
        MODELS_DIR / "random_forest_paysim.pkl"
    )

    return {
        "model": bundle["model"],
        "preprocessor": bundle["preprocessor"],
        "threshold": float(bundle["threshold"]),
        "feature_names": bundle["feature_names"],
    }


def load_credit_card():
    """Charger le modèle Credit Card Fraud."""

    bundle = joblib.load(
        MODELS_DIR / "random_forest_smote.joblib"
    )

    return {
        "model": bundle["model"],
        "threshold": float(bundle["threshold"]),
        "feature_names": bundle["feature_names"],
    }
