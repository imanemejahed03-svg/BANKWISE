
import pandas as pd
from pathlib import Path
from src.transformation.gold_loader import load_gold_table

print("=" * 70)
print("BANKWISE - GOLD CREDIT CARD FRAUD")
print("=" * 70)

# 1. Charger Silver
input_file = Path("data/silver/creditcard_clean.csv")
df = pd.read_csv(input_file)

print("Dimensions Silver :", df.shape)

# 2. Vérification
required_columns = ["Time", "Amount", "Class"]

missing = [col for col in required_columns if col not in df.columns]

if missing:
    raise ValueError(f"Colonnes manquantes : {missing}")

if not set(df["Class"].dropna().unique()).issubset({0, 1}):
    raise ValueError("Valeurs inattendues dans Class")

# 3. Préparation
df["elapsed_hour"] = (df["Time"] // 3600).astype(int)

df["fraud_amount"] = df["Amount"].where(
    df["Class"] == 1, 0
)

# 4. Gold Mart : KPIs globaux
total_transactions = len(df)
fraud_transactions = int((df["Class"] == 1).sum())
legitimate_transactions = int((df["Class"] == 0).sum())

total_fraud_amount = df.loc[
    df["Class"] == 1, "Amount"
].sum()

average_fraud_amount = df.loc[
    df["Class"] == 1, "Amount"
].mean()

average_legitimate_amount = df.loc[
    df["Class"] == 0, "Amount"
].mean()

gold_kpis = pd.DataFrame([{
    "total_transactions": total_transactions,
    "fraud_transactions": fraud_transactions,
    "legitimate_transactions": legitimate_transactions,
    "fraud_rate_percent": fraud_transactions / total_transactions * 100,
    "total_fraud_amount": total_fraud_amount,
    "average_fraud_amount": average_fraud_amount,
    "average_legitimate_amount": average_legitimate_amount
}])

# 5. Gold Mart : Analyse par classe
gold_class = (
    df.groupby("Class")
    .agg(
        total_transactions=("Class", "count"),
        total_amount=("Amount", "sum"),
        average_amount=("Amount", "mean"),
        maximum_amount=("Amount", "max"),
        minimum_amount=("Amount", "min")
    )
    .reset_index()
)

gold_class["transaction_category"] = gold_class["Class"].map({
    0: "Legitimate",
    1: "Fraud"
})

# 6. Gold Mart : Analyse temporelle
gold_hourly = (
    df.groupby("elapsed_hour")
    .agg(
        total_transactions=("Class", "count"),
        fraud_transactions=("Class", "sum"),
        total_amount=("Amount", "sum"),
        fraud_amount=("fraud_amount", "sum"),
        average_amount=("Amount", "mean")
    )
    .reset_index()
)

gold_hourly["fraud_rate_percent"] = (
    gold_hourly["fraud_transactions"]
    / gold_hourly["total_transactions"] * 100
)

# 7. Sauvegarde
output_dir = Path("data/gold")
output_dir.mkdir(parents=True, exist_ok=True)

gold_kpis.to_csv(
    output_dir / "gold_creditcard_fraud_kpis.csv",
    index=False
)

gold_class.to_csv(
    output_dir / "gold_creditcard_fraud_by_class.csv",
    index=False
)

gold_hourly.to_csv(
    output_dir / "gold_creditcard_fraud_hourly.csv",
    index=False
)

# 9. Chargement PostgreSQL
load_gold_table(gold_kpis, "creditcard", "fraud_kpis")
load_gold_table(gold_class, "creditcard", "fraud_by_class")
load_gold_table(gold_hourly, "creditcard", "fraud_hourly")

# 8. Résumé
print("\nGOLD GENERATION TERMINÉE")

print("Total transactions :", total_transactions)
print("Fraud transactions :", fraud_transactions)
print("Legitimate transactions :", legitimate_transactions)

print(
    "Fraud rate :",
    round(fraud_transactions / total_transactions * 100, 4),
    "%"
)

print("Total fraud amount :", round(total_fraud_amount, 2))
print("Average fraud amount :", round(average_fraud_amount, 2))
print("Average legitimate amount :", round(average_legitimate_amount, 2))

print("\nDimensions Gold KPIs :", gold_kpis.shape)
print("Dimensions Gold Class :", gold_class.shape)
print("Dimensions Gold Hourly :", gold_hourly.shape)

print("\nFichiers générés :")
print("- gold_creditcard_fraud_kpis.csv")
print("- gold_creditcard_fraud_by_class.csv")
print("- gold_creditcard_fraud_hourly.csv")

print("\n" + "=" * 70)
print("BANKWISE CREDIT CARD GOLD - SUCCESS")
print("=" * 70)

