
import pandas as pd
import numpy as np

from pathlib import Path


# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[2]

DATA_PATH = BASE_DIR / "data" / "silver" / "paysim_clean.csv"

CHUNK_SIZE = 100_000

TOLERANCE = 0.01

# Deux dictionnaires indépendants
origin_results = {}
destination_results = {}


# ============================================================
# INITIALISATION DES RESULTATS
# ============================================================

def initialize_result():

    return {
        "transactions": 0,
        "checked": 0,
        "mismatch": 0
    }


# ============================================================
# ANALYSE DES COMPTES D'ORIGINE
# ============================================================

def analyze_origin(subset, transaction_type, fraud_status):

    for prefix, group in subset.groupby("origin_prefix"):

        key = (transaction_type, fraud_status, prefix)

        if key not in origin_results:
            origin_results[key] = initialize_result()

        result = origin_results[key]

        result["transactions"] += len(group)

        # Hypothèse de variation du solde d'origine
        if transaction_type == "CASH_IN":

            expected = (
                group["oldbalanceOrg"] +
                group["amount"]
            )

        else:

            expected = (
                group["oldbalanceOrg"] -
                group["amount"]
            )

        difference = (
            group["newbalanceOrig"] - expected
        ).abs()

        valid = np.isfinite(difference)

        mismatch = (
            valid &
            (difference > TOLERANCE)
        )

        result["checked"] += int(valid.sum())

        result["mismatch"] += int(mismatch.sum())


# ============================================================
# ANALYSE DES COMPTES DESTINATAIRES
# ============================================================

def analyze_destination(subset, transaction_type, fraud_status):

    for prefix, group in subset.groupby("destination_prefix"):

        key = (transaction_type, fraud_status, prefix)

        if key not in destination_results:
            destination_results[key] = initialize_result()

        result = destination_results[key]

        result["transactions"] += len(group)

        # Hypothèse : le destinataire reçoit le montant
        expected = (
            group["oldbalanceDest"] +
            group["amount"]
        )

        difference = (
            group["newbalanceDest"] - expected
        ).abs()

        valid = np.isfinite(difference)

        mismatch = (
            valid &
            (difference > TOLERANCE)
        )

        result["checked"] += int(valid.sum())

        result["mismatch"] += int(mismatch.sum())


# ============================================================
# ANALYSE D'UN BLOC
# ============================================================

def analyze_chunk(df):

    df = df.copy()

    df["origin_prefix"] = (
        df["nameOrig"].astype(str).str[0]
    )

    df["destination_prefix"] = (
        df["nameDest"].astype(str).str[0]
    )

    for transaction_type in df["type"].unique():

        for fraud_status in [0, 1]:

            subset = df[
                (df["type"] == transaction_type) &
                (df["isFraud"] == fraud_status)
            ]

            if subset.empty:
                continue

            # Analyse du compte d'origine
            analyze_origin(
                subset,
                transaction_type,
                fraud_status
            )

            # Analyse du compte destinataire
            if transaction_type in ["CASH_OUT", "TRANSFER"]:

                analyze_destination(
                    subset,
                    transaction_type,
                    fraud_status
                )


# ============================================================
# AFFICHAGE DES RESULTATS
# ============================================================

def display_results(title, results, metric_name):

    print("\n" + "=" * 65)
    print(title)
    print("=" * 65)

    for key, value in sorted(results.items()):

        rate = (
            value["mismatch"] /
            value["checked"] * 100
            if value["checked"] else None
        )

        print("\nGroupe :", key)

        print("Transactions :", value["transactions"])

        print("Transactions vérifiables :", value["checked"])

        if rate is not None:
            print(
                metric_name,
                ":", round(rate, 4), "%"
            )
        else:
            print(metric_name, ": Non calculable")


# ============================================================
# MAIN
# ============================================================

def main():

    print("=" * 65)
    print("BANKWISE : PAYSIM ACCOUNT TYPE INVESTIGATION")
    print("=" * 65)

    if not DATA_PATH.exists():

        raise FileNotFoundError(
            f"Fichier introuvable : {DATA_PATH}"
        )

    numeric_columns = [
        "amount",
        "oldbalanceOrg",
        "newbalanceOrig",
        "oldbalanceDest",
        "newbalanceDest",
        "isFraud"
    ]

    reader = pd.read_csv(
        DATA_PATH,
        chunksize=CHUNK_SIZE
    )

    total_rows = 0

    for number, chunk in enumerate(reader, start=1):

        for column in numeric_columns:

            chunk[column] = pd.to_numeric(
                chunk[column],
                errors="coerce"
            )

        analyze_chunk(chunk)

        total_rows += len(chunk)

        print(f"Bloc {number} analysé : {len(chunk)} lignes")

    # Résultats des deux analyses
    display_results(
        "RESULTATS : COMPTES D'ORIGINE",
        origin_results,
        "Origin mismatch"
    )

    display_results(
        "RESULTATS : COMPTES DESTINATAIRES",
        destination_results,
        "Destination mismatch"
    )

    print("\n" + "=" * 65)
    print("BILAN GENERAL")
    print("=" * 65)

    print("Total lignes analysées :", total_rows)

    print(
        "Transactions origine comptabilisées :",
        sum(v["transactions"] for v in origin_results.values())
    )

    print(
        "Transactions destination comptabilisées :",
        sum(v["transactions"] for v in destination_results.values())
    )

    print("\nAnalyse terminée.")


if __name__ == "__main__":
    main()
