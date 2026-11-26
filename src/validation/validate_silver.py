
import pandas as pd
import shutil
import json
import logging

from pathlib import Path
from datetime import datetime


# ============================================================
# 1. CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[2]

BRONZE_DIR = BASE_DIR / "data" / "bronze"
SILVER_DIR = BASE_DIR / "data" / "silver"

REPORT_DIR = BASE_DIR / "reports" / "data_quality"

SILVER_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

CHUNK_SIZE = 100_000

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)


# ============================================================
# 2. STRUCTURES ATTENDUES
# ============================================================

SCHEMAS = {

    "bank_marketing_clean.csv": [
        "age", "job", "marital", "education", "default",
        "balance", "housing", "loan", "contact", "day",
        "month", "duration", "campaign", "pdays",
        "previous", "poutcome", "y"
    ],

    "creditcard_clean.csv": [
        "Time", "V1", "V2", "V3", "V4", "V5", "V6",
        "V7", "V8", "V9", "V10", "V11", "V12", "V13",
        "V14", "V15", "V16", "V17", "V18", "V19",
        "V20", "V21", "V22", "V23", "V24", "V25",
        "V26", "V27", "V28", "Amount", "Class"
    ],

    "paysim_clean.csv": [
        "step", "type", "amount", "nameOrig",
        "oldbalanceOrg", "newbalanceOrig",
        "nameDest", "oldbalanceDest", "newbalanceDest",
        "isFraud", "isFlaggedFraud"
    ]
}


# ============================================================
# 3. SEPARATEURS CSV
# ============================================================

SEPARATORS = {
    "bank_marketing_clean.csv": ";",
    "creditcard_clean.csv": ",",
    "paysim_clean.csv": ","
}


# ============================================================
# 4. COLONNES NUMERIQUES
# ============================================================

NUMERIC_COLUMNS = {

    "bank_marketing_clean.csv": [
        "age", "balance", "day", "duration",
        "campaign", "pdays", "previous"
    ],

    "creditcard_clean.csv": [
        "Time", "V1", "V2", "V3", "V4", "V5",
        "V6", "V7", "V8", "V9", "V10", "V11",
        "V12", "V13", "V14", "V15", "V16",
        "V17", "V18", "V19", "V20", "V21",
        "V22", "V23", "V24", "V25", "V26",
        "V27", "V28", "Amount", "Class"
    ],

    "paysim_clean.csv": [
        "step", "amount", "oldbalanceOrg",
        "newbalanceOrig", "oldbalanceDest",
        "newbalanceDest", "isFraud", "isFlaggedFraud"
    ]
}


# ============================================================
# 5. VALIDATION DES CHUNKS
# ============================================================

def validate_chunk(filename, df):

    errors = []

    # --------------------------------------------------------
    # Valeurs manquantes
    # --------------------------------------------------------

    missing = df.isnull().sum()

    for column, count in missing.items():

        if count > 0:
            errors.append(
                f"{column}: {count} valeur(s) manquante(s)"
            )

    # --------------------------------------------------------
    # Vérification des types numériques
    # --------------------------------------------------------

    for column in NUMERIC_COLUMNS[filename]:

        converted = pd.to_numeric(
            df[column],
            errors="coerce"
        )

        invalid_count = (
            converted.isna() & df[column].notna()
        ).sum()

        if invalid_count > 0:

            errors.append(
                f"{column}: {invalid_count} valeur(s) non numériques"
            )

    # --------------------------------------------------------
    # Bank Marketing
    # --------------------------------------------------------

    if filename == "bank_marketing_clean.csv":

        if not df["y"].isin(["yes", "no"]).all():

            errors.append(
                "Valeurs invalides dans la colonne y"
            )

    # --------------------------------------------------------
    # Credit Card Fraud
    # --------------------------------------------------------

    elif filename == "creditcard_clean.csv":

        if not df["Class"].isin([0, 1]).all():

            errors.append(
                "Valeurs invalides dans la colonne Class"
            )

    # --------------------------------------------------------
    # PaySim
    # --------------------------------------------------------

    elif filename == "paysim_clean.csv":

        if not df["isFraud"].isin([0, 1]).all():

            errors.append(
                "Valeurs invalides dans isFraud"
            )

        if not df["isFlaggedFraud"].isin([0, 1]).all():

            errors.append(
                "Valeurs invalides dans isFlaggedFraud"
            )

    return errors


# ============================================================
# 6. TRAITEMENT ET VALIDATION D'UN DATASET
# ============================================================

def process_dataset(filename):

    file_path = BRONZE_DIR / filename

    print("\n" + "=" * 60)
    print(f"Validation : {filename}")
    print("=" * 60)

    # --------------------------------------------------------
    # Vérification de l'existence du fichier
    # --------------------------------------------------------

    if not file_path.exists():

        raise FileNotFoundError(
            f"Fichier introuvable : {file_path}"
        )

    separator = SEPARATORS[filename]

    # --------------------------------------------------------
    # Lecture de l'en-tête
    # --------------------------------------------------------

    header = pd.read_csv(
        file_path,
        sep=separator,
        nrows=0
    )

    actual_columns = header.columns.tolist()
    expected_columns = SCHEMAS[filename]

    if actual_columns != expected_columns:

        missing_columns = [
            col for col in expected_columns
            if col not in actual_columns
        ]

        extra_columns = [
            col for col in actual_columns
            if col not in expected_columns
        ]

        raise ValueError(
            "Structure du fichier incorrecte. "
            f"Colonnes détectées : {len(actual_columns)}. "
            f"Colonnes attendues : {len(expected_columns)}. "
            f"Colonnes manquantes : {missing_columns}. "
            f"Colonnes supplémentaires : {extra_columns}."
        )

    print("[SUCCESS] Structure correcte")
    print(f"Nombre de colonnes : {len(actual_columns)}")

    # --------------------------------------------------------
    # Lecture par blocs
    # --------------------------------------------------------

    reader = pd.read_csv(
        file_path,
        sep=separator,
        chunksize=CHUNK_SIZE
    )

    total_rows = 0
    total_missing = 0

    missing_by_column = {
        column: 0 for column in expected_columns
    }

    all_errors = []

    for chunk_number, chunk in enumerate(reader, start=1):

        total_rows += len(chunk)

        # Comptage des valeurs manquantes
        missing = chunk.isnull().sum()

        for column, count in missing.items():

            missing_by_column[column] += int(count)

        total_missing += int(missing.sum())

        # Validation du bloc
        chunk_errors = validate_chunk(
            filename,
            chunk
        )

        if chunk_errors:

            all_errors.extend(
                [
                    f"Bloc {chunk_number}: {error}"
                    for error in chunk_errors
                ]
            )

        print(
            f"Bloc {chunk_number} traité : "
            f"{len(chunk)} lignes"
        )

    # --------------------------------------------------------
    # Résultat de la validation
    # --------------------------------------------------------

    status = "VALID" if not all_errors else "INVALID"

    # --------------------------------------------------------
    # Rapport JSON
    # --------------------------------------------------------

    report = {

        "dataset": filename,

        "validation_date": datetime.now().isoformat(),

        "status": status,

        "separator": separator,

        "number_of_columns": len(expected_columns),

        "number_of_rows": total_rows,

        "chunk_size": CHUNK_SIZE,

        "missing_values": total_missing,

        "missing_values_by_column": missing_by_column,

        "errors": all_errors

    }

    report_path = REPORT_DIR / (
        filename.replace(".csv", "_report.json")
    )

    with open(
        report_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False
        )

    # --------------------------------------------------------
    # Copie vers Silver si VALID
    # --------------------------------------------------------

    if status == "VALID":

        destination = SILVER_DIR / filename

        shutil.copy2(
            file_path,
            destination
        )

        print(
            f"\n[SUCCESS] {filename} validé "
            "et copié dans Silver"
        )

    else:

        print(
            f"\n[FAILED] {filename} : "
            "erreurs détectées"
        )

        for error in all_errors[:20]:

            print(f" - {error}")

        if len(all_errors) > 20:

            print(
                f"... et {len(all_errors) - 20} "
                "autres erreurs"
            )

    print(f"Nombre de lignes : {total_rows}")
    print(f"Valeurs manquantes : {total_missing}")
    print(f"Statut : {status}")
    print(f"Rapport : {report_path}")

    return report


# ============================================================
# 7. EXECUTION PRINCIPALE
# ============================================================

def main():

    print("\n")
    print("=" * 60)
    print("       BANKWISE : BRONZE TO SILVER")
    print("=" * 60)

    results = []

    for filename in SCHEMAS.keys():

        try:

            result = process_dataset(filename)

            results.append(result)

        except Exception as error:

            logging.exception(
                f"Erreur sur {filename}"
            )

            results.append({

                "dataset": filename,

                "status": "FAILED",

                "errors": [str(error)]

            })

            print(
                f"\n[ERROR] {filename} : {error}"
            )

    # --------------------------------------------------------
    # Résumé final
    # --------------------------------------------------------

    print("\n")
    print("=" * 60)
    print("              RÉSUMÉ FINAL")
    print("=" * 60)

    for result in results:

        print(
            f"{result['dataset']} : "
            f"{result['status']}"
        )

    valid_count = sum(
        1 for result in results
        if result["status"] == "VALID"
    )

    print("\n")
    print(
        f"Datasets validés : "
        f"{valid_count}/{len(SCHEMAS)}"
    )

    print(
        f"Rapports disponibles : {REPORT_DIR}"
    )

    print("=" * 60)


# ============================================================
# 8. POINT D'ENTRÉE
# ============================================================

if __name__ == "__main__":

    main()
