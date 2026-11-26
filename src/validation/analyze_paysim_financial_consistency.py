
import pandas as pd
import numpy as np
import json

from pathlib import Path
from datetime import datetime


# ============================================================
# 1. CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[2]

DATA_PATH = BASE_DIR / "data" / "silver" / "paysim_clean.csv"

REPORT_DIR = BASE_DIR / "reports" / "data_quality" / "advanced"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

REPORT_PATH = REPORT_DIR / "paysim_financial_consistency_report.json"

CHUNK_SIZE = 100_000

# Tolérance pour les petites différences numériques
TOLERANCE = 0.01


# ============================================================
# 2. INITIALISATION
# ============================================================

transaction_types = [
    "CASH_IN",
    "CASH_OUT",
    "DEBIT",
    "PAYMENT",
    "TRANSFER"
]

results = {}

for transaction_type in transaction_types:

    for fraud_status in [0, 1]:

        key = f"{transaction_type}_fraud_{fraud_status}"

        results[key] = {

            "transaction_type": transaction_type,

            "isFraud": fraud_status,

            "total_transactions": 0,

            "origin_balance_checked": 0,

            "origin_balance_mismatch": 0,

            "destination_balance_checked": 0,

            "destination_balance_mismatch": 0,

            "origin_absolute_difference_sum": 0.0,

            "destination_absolute_difference_sum": 0.0

        }


# ============================================================
# 3. ANALYSE D'UN CHUNK
# ============================================================

def analyze_chunk(df):

    for transaction_type in transaction_types:

        for fraud_status in [0, 1]:

            mask = (
                (df["type"] == transaction_type) &
                (df["isFraud"] == fraud_status)
            )

            subset = df.loc[mask]

            if subset.empty:
                continue

            key = f"{transaction_type}_fraud_{fraud_status}"

            result = results[key]

            result["total_transactions"] += len(subset)

            # ------------------------------------------------
            # ORIGIN BALANCE
            # ------------------------------------------------

            # Variation attendue pour l'origine
            # CASH_IN : oldbalance + amount
            # Autres types : oldbalance - amount

            if transaction_type == "CASH_IN":

                expected_origin = (
                    subset["oldbalanceOrg"] +
                    subset["amount"]
                )

            else:

                expected_origin = (
                    subset["oldbalanceOrg"] -
                    subset["amount"]
                )

            origin_difference = (
                subset["newbalanceOrig"] -
                expected_origin
            ).abs()

            origin_valid = (
                np.isfinite(origin_difference) &
                np.isfinite(expected_origin)
            )

            origin_mismatch = (
                origin_valid &
                (origin_difference > TOLERANCE)
            )

            result["origin_balance_checked"] += int(
                origin_valid.sum()
            )

            result["origin_balance_mismatch"] += int(
                origin_mismatch.sum()
            )

            result["origin_absolute_difference_sum"] += float(
                origin_difference[origin_valid].sum()
            )

            # ------------------------------------------------
            # DESTINATION BALANCE
            # ------------------------------------------------

            # Pour CASH_OUT et TRANSFER :
            # destination devrait recevoir le montant.
            #
            # Pour CASH_IN, PAYMENT et DEBIT :
            # on ne suppose pas de règle ici.

            if transaction_type in ["CASH_OUT", "TRANSFER"]:

                expected_destination = (
                    subset["oldbalanceDest"] +
                    subset["amount"]
                )

                destination_difference = (
                    subset["newbalanceDest"] -
                    expected_destination
                ).abs()

                destination_valid = (
                    np.isfinite(destination_difference) &
                    np.isfinite(expected_destination)
                )

                destination_mismatch = (
                    destination_valid &
                    (destination_difference > TOLERANCE)
                )

                result["destination_balance_checked"] += int(
                    destination_valid.sum()
                )

                result["destination_balance_mismatch"] += int(
                    destination_mismatch.sum()
                )

                result["destination_absolute_difference_sum"] += float(
                    destination_difference[destination_valid].sum()
                )


# ============================================================
# 4. LECTURE PAR CHUNKS
# ============================================================

def main():

    print("=" * 65)
    print("BANKWISE : PAYSIM FINANCIAL CONSISTENCY ANALYSIS")
    print("=" * 65)

    if not DATA_PATH.exists():

        raise FileNotFoundError(
            f"Fichier introuvable : {DATA_PATH}"
        )

    total_rows = 0

    reader = pd.read_csv(
        DATA_PATH,
        chunksize=CHUNK_SIZE
    )

    for chunk_number, chunk in enumerate(reader, start=1):

        # Conversion des colonnes numériques
        numeric_columns = [
            "amount",
            "oldbalanceOrg",
            "newbalanceOrig",
            "oldbalanceDest",
            "newbalanceDest",
            "isFraud"
        ]

        for column in numeric_columns:

            chunk[column] = pd.to_numeric(
                chunk[column],
                errors="coerce"
            )

        analyze_chunk(chunk)

        total_rows += len(chunk)

        print(
            f"Bloc {chunk_number} analysé : "
            f"{len(chunk)} lignes"
        )

    # ========================================================
    # 5. CALCUL DES INDICATEURS
    # ========================================================

    for key, result in results.items():

        origin_checked = result["origin_balance_checked"]

        destination_checked = result["destination_balance_checked"]

        if origin_checked > 0:

            result["origin_mismatch_rate"] = round(
                result["origin_balance_mismatch"] /
                origin_checked * 100,
                4
            )

            result["origin_mean_absolute_difference"] = round(
                result["origin_absolute_difference_sum"] /
                origin_checked,
                4
            )

        else:

            result["origin_mismatch_rate"] = None

            result["origin_mean_absolute_difference"] = None

        if destination_checked > 0:

            result["destination_mismatch_rate"] = round(
                result["destination_balance_mismatch"] /
                destination_checked * 100,
                4
            )

            result["destination_mean_absolute_difference"] = round(
                result["destination_absolute_difference_sum"] /
                destination_checked,
                4
            )

        else:

            result["destination_mismatch_rate"] = None

            result["destination_mean_absolute_difference"] = None

        result.pop("origin_absolute_difference_sum")

        result.pop("destination_absolute_difference_sum")

    # ========================================================
    # 6. RAPPORT FINAL
    # ========================================================

    report = {

        "dataset": "paysim_clean.csv",

        "analysis_date": datetime.now().isoformat(),

        "total_rows_analyzed": total_rows,

        "tolerance": TOLERANCE,

        "methodology": {

            "origin_balance": (
                "CASH_IN : oldbalanceOrg + amount. "
                "Other types : oldbalanceOrg - amount."
            ),

            "destination_balance": (
                "CASH_OUT et TRANSFER : "
                "oldbalanceDest + amount."
            ),

            "warning": (
                "Les différences sont des écarts à examiner, "
                "pas automatiquement des erreurs. "
                "Les comptes marchands et les règles propres "
                "à PaySim peuvent expliquer certains écarts."
            )

        },

        "results_by_type_and_fraud": results

    }

    with open(
        REPORT_PATH,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False,
            allow_nan=False
        )

    # ========================================================
    # 7. AFFICHAGE
    # ========================================================

    print("\n" + "=" * 65)

    print("RESULTATS FINANCIERS")

    print("=" * 65)

    for key, result in results.items():

        print("\n", key)

        print(
            "Transactions :",
            result["total_transactions"]
        )

        print(
            "Origin mismatch rate :",
            result["origin_mismatch_rate"],
            "%"
        )

        print(
            "Destination mismatch rate :",
            result["destination_mismatch_rate"],
            "%"
        )

    print("\nTotal lignes analysées :", total_rows)

    print("\nRapport sauvegardé :")

    print(REPORT_PATH)

    print("\nAnalyse terminée.")


if __name__ == "__main__":

    main()
