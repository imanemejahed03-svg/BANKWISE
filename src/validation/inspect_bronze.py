
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
BRONZE_DIR = BASE_DIR / "data" / "bronze"

FILES = [
    "bank_marketing_clean.csv",
    "creditcard_clean.csv",
    "paysim_clean.csv"
]

for filename in FILES:

    file_path = BRONZE_DIR / filename

    print("\n" + "=" * 60)
    print(f"DATASET : {filename}")
    print("=" * 60)

    # Lecture de quelques lignes uniquement
    df = pd.read_csv(file_path, nrows=5, sep=None, engine="python")

    print("\nNombre de colonnes :", len(df.columns))
    print("\nColonnes :")

    for column in df.columns:
        print("-", column)

    print("\nTypes détectés :")
    print(df.dtypes)

    print("\nExemple de données :")
    print(df.head(3).to_string(index=False))
