
import pandas as pd
import numpy as np
import sqlite3
import json
import logging

from pathlib import Path
from datetime import datetime


# ============================================================
# 1. CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[2]

SILVER_DIR = BASE_DIR / "data" / "silver"

REPORT_DIR = BASE_DIR / "reports" / "data_quality" / "advanced"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

CHUNK_SIZE = 100_000
SAMPLE_SIZE = 2_000

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)


# ============================================================
# 2. SCHEMAS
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
# 3. SEPARATEURS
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
# 5. COLONNES ELIGIBLES POUR IQR
# ============================================================

IQR_COLUMNS = {

    "bank_marketing_clean.csv": [
        "age", "balance", "day", "duration",
        "campaign", "pdays"
    ],

    "creditcard_clean.csv": [
        "Time",
        "V1", "V2", "V3", "V4", "V5", "V6",
        "V7", "V8", "V9", "V10", "V11", "V12",
        "V13", "V14", "V15", "V16", "V17", "V18",
        "V19", "V20", "V21", "V22", "V23", "V24",
        "V25", "V26", "V27", "V28", "Amount"
    ],

    "paysim_clean.csv": [
        "amount", "oldbalanceOrg",
        "newbalanceOrig", "oldbalanceDest",
        "newbalanceDest"
    ]
}


# Valeurs speciales exclues du calcul IQR

IQR_EXCLUDED_VALUES = {

    "bank_marketing_clean.csv": {
        "pdays": [-1]
    }
}


# ============================================================
# 6. REGLES METIER
# ============================================================

def check_business_rules(filename, df):

    violations = {}

    def count(name, condition):
        violations[name] = int(condition.sum())

    if filename == "bank_marketing_clean.csv":

        count("age_inferieur_18", df["age"] < 18)

        count(
            "jour_invalide",
            ~df["day"].between(1, 31)
        )

        count("duration_negative", df["duration"] < 0)

        count("campaign_invalide", df["campaign"] < 1)

        count("pdays_invalide", df["pdays"] < -1)

        count("previous_negative", df["previous"] < 0)

        count(
            "target_y_invalide",
            ~df["y"].isin(["yes", "no"])
        )

    elif filename == "creditcard_clean.csv":

        count("Time_negative", df["Time"] < 0)

        count("Amount_negative", df["Amount"] < 0)

        count(
            "Class_invalide",
            ~df["Class"].isin([0, 1])
        )

    elif filename == "paysim_clean.csv":

        count("step_invalide", df["step"] < 1)

        count("amount_negative", df["amount"] < 0)

        for column in [
            "oldbalanceOrg",
            "newbalanceOrig",
            "oldbalanceDest",
            "newbalanceDest"
        ]:

            count(
                f"{column}_negative",
                df[column] < 0
            )

        count(
            "isFraud_invalide",
            ~df["isFraud"].isin([0, 1])
        )

        count(
            "isFlaggedFraud_invalide",
            ~df["isFlaggedFraud"].isin([0, 1])
        )

        valid_types = [
            "CASH_IN",
            "CASH_OUT",
            "DEBIT",
            "PAYMENT",
            "TRANSFER"
        ]

        count(
            "type_invalide",
            ~df["type"].isin(valid_types)
        )

    return violations


# ============================================================
# 7. INITIALISATION DES STATISTIQUES
# ============================================================

def initialize_statistics(columns):

    return {

        column: {
            "count": 0,
            "sum": 0.0,
            "sum_sq": 0.0,
            "min": None,
            "max": None
        }

        for column in columns
    }


# ============================================================
# 8. MISE A JOUR DES STATISTIQUES
# ============================================================

def update_statistics(
    stats,
    samples,
    df,
    columns,
    iqr_columns,
    excluded_values=None
):

    excluded_values = excluded_values or {}

    for column in columns:

        values = pd.to_numeric(
            df[column],
            errors="coerce"
        ).dropna()

        values = values[np.isfinite(values)]

        if values.empty:
            continue

        values = values.astype(float)

        # Statistiques descriptives
        stats[column]["count"] += len(values)

        stats[column]["sum"] += float(values.sum())

        stats[column]["sum_sq"] += float(
            np.square(values).sum()
        )

        current_min = float(values.min())
        current_max = float(values.max())

        if stats[column]["min"] is None:

            stats[column]["min"] = current_min
            stats[column]["max"] = current_max

        else:

            stats[column]["min"] = min(
                stats[column]["min"],
                current_min
            )

            stats[column]["max"] = max(
                stats[column]["max"],
                current_max
            )

        # Sampling uniquement pour les colonnes IQR
        if column not in iqr_columns:
            continue

        iqr_values = values[
            ~values.isin(
                excluded_values.get(column, [])
            )
        ]

        if iqr_values.empty:
            continue

        random_state = 42 + len(samples[column])

        sample = iqr_values.sample(
            n=min(SAMPLE_SIZE, len(iqr_values)),
            random_state=random_state
        )

        samples[column].append(
            sample.to_numpy()
        )


# ============================================================
# 9. STATISTIQUES DESCRIPTIVES
# ============================================================

def calculate_statistics(stats):

    results = {}

    for column, values in stats.items():

        count = values["count"]

        if count == 0:
            continue

        mean = values["sum"] / count

        variance = (
            values["sum_sq"] / count
        ) - mean ** 2

        variance = max(0.0, variance)

        results[column] = {

            "count": count,

            "mean": round(mean, 4),

            "std": round(np.sqrt(variance), 4),

            "min": values["min"],

            "max": values["max"]

        }

    return results


# ============================================================
# 10. DETECTION DES DOUBLONS
# ============================================================

def initialize_duplicate_database(filename):

    db_path = REPORT_DIR / (
        filename.replace(
            ".csv",
            "_duplicates_temp.sqlite"
        )
    )

    if db_path.exists():
        db_path.unlink()

    connection = sqlite3.connect(db_path)

    connection.execute(
        """
        CREATE TABLE hashes (
            row_hash TEXT PRIMARY KEY
        )
        """
    )

    connection.commit()

    return connection, db_path


def update_duplicates(connection, df):

    hashes = pd.util.hash_pandas_object(
        df,
        index=False,
        categorize=True
    )

    rows = [
        (format(int(value), "016x"),)
        for value in hashes
    ]

    connection.executemany(
        "INSERT OR IGNORE INTO hashes VALUES (?)",
        rows
    )

    connection.commit()


def count_duplicates(connection, total_rows):

    unique_rows = connection.execute(
        "SELECT COUNT(*) FROM hashes"
    ).fetchone()[0]

    return int(total_rows - unique_rows)


# ============================================================
# 11. CALCUL DES SEUILS IQR
# ============================================================

def calculate_iqr_thresholds(samples):

    thresholds = {}

    for column, arrays in samples.items():

        if not arrays:
            continue

        values = np.concatenate(arrays)

        if len(values) < 4:
            continue

        q1 = float(np.quantile(values, 0.25))

        q3 = float(np.quantile(values, 0.75))

        iqr = q3 - q1

        lower = q1 - 1.5 * iqr

        upper = q3 + 1.5 * iqr

        thresholds[column] = {

            "Q1": round(q1, 4),

            "Q3": round(q3, 4),

            "IQR": round(iqr, 4),

            "lower_bound": round(lower, 4),

            "upper_bound": round(upper, 4)

        }

    return thresholds


# ============================================================
# 12. COMPTAGE DES OUTLIERS
# ============================================================

def count_outliers(filename, thresholds):

    file_path = SILVER_DIR / filename

    separator = SEPARATORS[filename]

    excluded_values = IQR_EXCLUDED_VALUES.get(
        filename, {}
    )

    outlier_counts = {
        column: 0
        for column in thresholds
    }

    reader = pd.read_csv(
        file_path,
        sep=separator,
        chunksize=CHUNK_SIZE
    )

    for chunk in reader:

        for column, limits in thresholds.items():

            values = pd.to_numeric(
                chunk[column],
                errors="coerce"
            )

            condition = (
                (values < limits["lower_bound"]) |
                (values > limits["upper_bound"])
            )

            excluded = values.isin(
                excluded_values.get(column, [])
            )

            condition = condition & ~excluded

            outlier_counts[column] += int(
                condition.sum()
            )

    return outlier_counts


# ============================================================
# 13. TRAITEMENT D'UN DATASET
# ============================================================

def process_dataset(filename):

    print("\n" + "=" * 60)
    print(f"DATA QUALITY : {filename}")
    print("=" * 60)

    file_path = SILVER_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(file_path)

    separator = SEPARATORS[filename]

    expected_columns = SCHEMAS[filename]

    numeric_columns = NUMERIC_COLUMNS[filename]

    iqr_columns = IQR_COLUMNS[filename]

    excluded_values = IQR_EXCLUDED_VALUES.get(
        filename, {}
    )

    # Verification du schema
    header = pd.read_csv(
        file_path,
        sep=separator,
        nrows=0
    )

    if header.columns.tolist() != expected_columns:

        raise ValueError(
            "Structure Silver incorrecte"
        )

    print("[SUCCESS] Structure verifiee")

    # Initialisation
    stats = initialize_statistics(
        numeric_columns
    )

    samples = {
        column: []
        for column in iqr_columns
    }

    missing_counts = {
        column: 0
        for column in expected_columns
    }

    numeric_errors = {
        column: 0
        for column in numeric_columns
    }

    business_violations = {}

    total_rows = 0

    connection, db_path = initialize_duplicate_database(
        filename
    )

    try:

        # Premiere lecture
        reader = pd.read_csv(
            file_path,
            sep=separator,
            chunksize=CHUNK_SIZE
        )

        for chunk_number, chunk in enumerate(
            reader,
            start=1
        ):

            total_rows += len(chunk)

            # Valeurs manquantes
            missing = chunk.isnull().sum()

            for column, count in missing.items():

                missing_counts[column] += int(count)

            # Erreurs numeriques
            for column in numeric_columns:

                converted = pd.to_numeric(
                    chunk[column],
                    errors="coerce"
                )

                invalid_numeric = (
                    converted.isna() &
                    chunk[column].notna()
                )

                non_finite = (
                    converted.notna() &
                    ~np.isfinite(converted)
                )

                numeric_errors[column] += int(
                    (invalid_numeric | non_finite).sum()
                )

            # Statistiques
            update_statistics(
                stats,
                samples,
                chunk,
                numeric_columns,
                iqr_columns,
                excluded_values
            )

            # Doublons
            update_duplicates(
                connection,
                chunk
            )

            # Regles metier
            violations = check_business_rules(
                filename,
                chunk
            )

            for name, count in violations.items():

                business_violations[name] = (
                    business_violations.get(name, 0)
                    + count
                )

            print(
                f"Bloc {chunk_number} analyse : "
                f"{len(chunk)} lignes"
            )

        duplicate_count = count_duplicates(
            connection,
            total_rows
        )

    finally:

        connection.close()

        if db_path.exists():
            db_path.unlink()

    # Statistiques descriptives
    descriptive_stats = calculate_statistics(
        stats
    )

    # Seuils IQR
    iqr_thresholds = calculate_iqr_thresholds(
        samples
    )

    # Comptage des outliers
    outlier_counts = count_outliers(
        filename,
        iqr_thresholds
    )

    # Indicateurs
    total_missing = sum(
        missing_counts.values()
    )

    total_numeric_errors = sum(
        numeric_errors.values()
    )

    total_business_violations = sum(
        business_violations.values()
    )

    total_outliers = sum(
        outlier_counts.values()
    )

    # Statut
    if (
        total_missing > 0 or
        total_numeric_errors > 0 or
        total_business_violations > 0
    ):

        status = "INVALID"

    elif duplicate_count > 0:

        status = "VALID_WITH_WARNINGS"

    else:

        status = "VALID"

    # Rapport
    report = {

        "dataset": filename,

        "analysis_date": datetime.now().isoformat(),

        "status": status,

        "total_rows": total_rows,

        "total_columns": len(expected_columns),

        "duplicate_rows": duplicate_count,

        "missing_values": {

            "total": total_missing,

            "by_column": missing_counts

        },

        "numeric_errors": numeric_errors,

        "business_violations": {

            "total": total_business_violations,

            "details": business_violations

        },

        "descriptive_statistics": descriptive_stats,

        "iqr_analysis": {

            "method": "1.5 * IQR",

            "sampling_per_chunk": SAMPLE_SIZE,

            "thresholds": iqr_thresholds,

            "excluded_columns": [
                column
                for column in numeric_columns
                if column not in iqr_columns
            ],

            "excluded_values": excluded_values,

            "outlier_counts": outlier_counts,

            "total_outliers": total_outliers,

            "interpretation": (
                "Les outliers sont des anomalies statistiques "
                "potentielles et ne representent pas "
                "automatiquement des erreurs de donnees."
            )

        }

    }

    # Sauvegarde JSON
    report_path = REPORT_DIR / (
        filename.replace(
            ".csv",
            "_quality_report.json"
        )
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
            ensure_ascii=False,
            allow_nan=False
        )

    # Affichage
    print("\n---------- RESULTATS ----------")

    print("Nombre de lignes :", total_rows)

    print("Nombre de colonnes :", len(expected_columns))

    print("Doublons exacts :", duplicate_count)

    print("Valeurs manquantes :", total_missing)

    print("Erreurs numeriques :", total_numeric_errors)

    print(
        "Violations metier :",
        total_business_violations
    )

    print("Valeurs aberrantes IQR :", total_outliers)

    print("Statut :", status)

    print("Rapport :", report_path)

    return report


# ============================================================
# 14. EXECUTION PRINCIPALE
# ============================================================

def main():

    print("\n")
    print("=" * 60)
    print("       BANKWISE : SILVER DATA QUALITY")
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

    # Resume final
    print("\n")
    print("=" * 60)
    print("              RESUME FINAL")
    print("=" * 60)

    for result in results:

        print(
            f"{result['dataset']} : "
            f"{result['status']}"
        )

    print("\nRapports disponibles dans :")

    print(REPORT_DIR)

    print("=" * 60)


if __name__ == "__main__":

    main()
