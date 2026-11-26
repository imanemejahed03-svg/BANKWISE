
import pandas as pd
from pathlib import Path
from src.transformation.gold_loader import load_gold_table

print("=" * 70)
print("BANKWISE - GOLD BANK MARKETING")
print("=" * 70)

# 1. Charger Silver
input_file = Path("data/silver/bank_marketing_clean.csv")

df = pd.read_csv(input_file, sep=";")

print("Dimensions Silver :", df.shape)

# 2. Vérification des colonnes
required_columns = [
    "age", "job", "marital", "education",
    "balance", "housing", "loan", "month",
    "duration", "campaign", "y"
]

missing = [col for col in required_columns if col not in df.columns]

if missing:
    raise ValueError(f"Colonnes manquantes : {missing}")

# 3. Préparation
df["y"] = df["y"].astype(str).str.lower().str.strip()

df["subscription"] = (df["y"] == "yes").astype(int)

# 4. Gold Mart : Analyse par segment
gold_segments = (
    df.groupby(["job", "marital", "education"], dropna=False)
    .agg(
        total_contacts=("subscription", "count"),
        total_subscriptions=("subscription", "sum"),
        average_balance=("balance", "mean"),
        average_age=("age", "mean"),
        average_campaign_contacts=("campaign", "mean"),
        average_call_duration=("duration", "mean")
    )
    .reset_index()
)

gold_segments["conversion_rate"] = (
    gold_segments["total_subscriptions"]
    / gold_segments["total_contacts"] * 100
)

# 5. Gold Mart : Analyse mensuelle
gold_monthly = (
    df.groupby("month", dropna=False)
    .agg(
        total_contacts=("subscription", "count"),
        total_subscriptions=("subscription", "sum"),
        average_balance=("balance", "mean"),
        average_duration=("duration", "mean")
    )
    .reset_index()
)

gold_monthly["conversion_rate"] = (
    gold_monthly["total_subscriptions"]
    / gold_monthly["total_contacts"] * 100
)

# 6. Sauvegarde
output_dir = Path("data/gold")
output_dir.mkdir(parents=True, exist_ok=True)

gold_segments.to_csv(
    output_dir / "gold_bank_marketing_segments.csv",
    index=False
)

gold_monthly.to_csv(
    output_dir / "gold_bank_marketing_monthly.csv",
    index=False
)

# 8. Chargement PostgreSQL
load_gold_table(gold_segments, "bank_marketing", "segments")
load_gold_table(gold_monthly, "bank_marketing", "monthly")

# 7. Résumé
print("\nGOLD GENERATION TERMINÉE")

print("Total contacts :", len(df))
print("Total subscriptions :", df["subscription"].sum())

print(
    "Conversion rate :",
    round(df["subscription"].mean() * 100, 2),
    "%"
)

print("\nDimensions Gold Segments :", gold_segments.shape)
print("Dimensions Gold Monthly :", gold_monthly.shape)

print("\nFichiers générés :")
print("- gold_bank_marketing_segments.csv")
print("- gold_bank_marketing_monthly.csv")

print("\n" + "=" * 70)
print("BANKWISE GOLD - SUCCESS")
print("=" * 70)
