from __future__ import annotations

import pandas as pd


# ============================================================
# EXPECTED DATASET COLUMNS
# ============================================================

BANK_COLUMNS = [
    "age", "job", "marital", "education", "default",
    "balance", "housing", "loan", "contact", "day",
    "month", "duration", "campaign", "pdays",
    "previous", "poutcome", "y"
]

CREDIT_COLUMNS = (
    ["Time"]
    + [f"V{i}" for i in range(1, 29)]
    + ["Amount", "Class"]
)

PAYSIM_COLUMNS = [
    "step", "type", "amount", "nameOrig",
    "oldbalanceOrg", "newbalanceOrig", "nameDest",
    "oldbalanceDest", "newbalanceDest",
    "isFraud", "isFlaggedFraud"
]


# ============================================================
# VALIDATION
# ============================================================

def validate_columns(
    df: pd.DataFrame,
    expected_columns: list[str],
    dataset_name: str
) -> None:

    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"{dataset_name}: input must be a DataFrame")

    if not df.columns.is_unique:
        raise ValueError(f"{dataset_name}: duplicate column names detected")

    missing = set(expected_columns) - set(df.columns)
    unexpected = set(df.columns) - set(expected_columns)

    if missing or unexpected:
        raise ValueError(
            f"{dataset_name}: invalid columns. "
            f"Missing={sorted(missing)}, "
            f"Unexpected={sorted(unexpected)}"
        )


# ============================================================
# BANK MARKETING
# Original notebook: copy only, no cleaning operations
# ============================================================

def preprocess_bank_marketing(df: pd.DataFrame) -> pd.DataFrame:

    validate_columns(df, BANK_COLUMNS, "Bank Marketing")

    df_clean = df[BANK_COLUMNS].copy()

    return df_clean


# ============================================================
# CREDIT CARD FRAUD
# Original notebook: drop duplicate rows, keep first
# Scaling is performed separately during model preprocessing
# ============================================================

def preprocess_creditcard(df: pd.DataFrame) -> pd.DataFrame:

    validate_columns(df, CREDIT_COLUMNS, "Credit Card")

    df_clean = df[CREDIT_COLUMNS].drop_duplicates(
        keep="first"
    ).copy()

    return df_clean


# ============================================================
# PAYSIM
# Original notebook: drop duplicates and select 11 columns
# ============================================================

def preprocess_paysim(df: pd.DataFrame) -> pd.DataFrame:

    validate_columns(df, PAYSIM_COLUMNS, "PaySim")

    df_clean = df.drop_duplicates(
        keep="first"
    ).copy()

    df_clean = df_clean[PAYSIM_COLUMNS].copy()

    return df_clean


# ============================================================
# GENERAL PREPROCESSING ROUTER
# ============================================================

PREPROCESSORS = {
    "bank_marketing": preprocess_bank_marketing,
    "creditcard": preprocess_creditcard,
    "paysim": preprocess_paysim
}


def preprocess_dataset(
    dataset_name: str,
    df: pd.DataFrame
) -> pd.DataFrame:

    if dataset_name not in PREPROCESSORS:
        raise ValueError(
            f"Unknown dataset: {dataset_name}. "
            f"Supported: {list(PREPROCESSORS.keys())}"
        )

    return PREPROCESSORS[dataset_name](df)
