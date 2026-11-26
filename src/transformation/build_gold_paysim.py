
import pandas as pd
from pathlib import Path
from src.transformation.gold_loader import load_gold_table

print("=" * 70)
print("BANKWISE - GOLD PAYSIM")
print("=" * 70)

# 1. Charger Silver
input_file = Path("data/silver/paysim_clean.csv")

# Charger uniquement les colonnes nécessaires
df = pd.read_csv(
    input_file,
    usecols=[
        "step",
        "type",
        "amount",
        "isFraud",
        "isFlaggedFraud"
    ],
    dtype={
        "step": "int32",
        "type": "category",
        "amount": "float64",
        "isFraud": "uint8",
        "isFlaggedFraud": "uint8"
    }
)

print("Dimensions Silver :", df.shape)

# 2. Vérification des données
required_columns = [
    "step", "type", "amount",
    "isFraud", "isFlaggedFraud"
]

if not all(col in df.columns for col in required_columns):
    raise ValueError("Colonnes manquantes")

if not set(df["isFraud"].unique()).issubset({0, 1}):
    raise ValueError("Valeurs invalides dans isFraud")

if not set(df["isFlaggedFraud"].unique()).issubset({0, 1}):
    raise ValueError("Valeurs invalides dans isFlaggedFraud")

if (df["amount"] < 0).any():
    raise ValueError("Montants négatifs détectés")

# 3. Préparation
df["fraud_amount"] = df["amount"].where(
    df["isFraud"] == 1, 0
)

# 4. Gold Mart : KPIs globaux
total_transactions = len(df)
fraud_transactions = int(df["isFraud"].sum())
flagged_transactions = int(df["isFlaggedFraud"].sum())

total_amount = df["amount"].sum()
total_fraud_amount = df["fraud_amount"].sum()

gold_kpis = pd.DataFrame([{
    "total_transactions": total_transactions,
    "total_amount": total_amount,
    "average_transaction_amount": df["amount"].mean(),
    "fraud_transactions": fraud_transactions,
    "legitimate_transactions": total_transactions - fraud_transactions,
    "fraud_rate_percent": fraud_transactions / total_transactions * 100,
    "total_fraud_amount": total_fraud_amount,
    "average_fraud_amount": (
        total_fraud_amount / fraud_transactions
        if fraud_transactions > 0 else 0
    ),
    "flagged_fraud_transactions": flagged_transactions
}])

# 5. Gold Mart : Analyse par type
gold_type = (
    df.groupby("type", observed=True)
    .agg(
        total_transactions=("amount", "count"),
        total_amount=("amount", "sum"),
        average_amount=("amount", "mean"),
        fraud_transactions=("isFraud", "sum"),
        flagged_fraud_transactions=("isFlaggedFraud", "sum"),
        fraud_amount=("fraud_amount", "sum")
    )
    .reset_index()
)

gold_type["fraud_rate_percent"] = (
    gold_type["fraud_transactions"]
    / gold_type["total_transactions"] * 100
)

# 6. Gold Mart : Analyse par step
gold_step = (
    df.groupby("step")
    .agg(
        total_transactions=("amount", "count"),
        total_amount=("amount", "sum"),
        average_amount=("amount", "mean"),
        fraud_transactions=("isFraud", "sum"),
        flagged_fraud_transactions=("isFlaggedFraud", "sum"),
        fraud_amount=("fraud_amount", "sum")
    )
    .reset_index()
)

gold_step["fraud_rate_percent"] = (
    gold_step["fraud_transactions"]
    / gold_step["total_transactions"] * 100
)

# 7. Sauvegarde
output_dir = Path("data/gold")
output_dir.mkdir(parents=True, exist_ok=True)

gold_kpis.to_csv(
    output_dir / "gold_paysim_kpis.csv",
    index=False
)

gold_type.to_csv(
    output_dir / "gold_paysim_by_type.csv",
    index=False
)

gold_step.to_csv(
    output_dir / "gold_paysim_by_step.csv",
    index=False
)

# 9. Chargement PostgreSQL
load_gold_table(gold_kpis, "paysim", "kpis")
load_gold_table(gold_type, "paysim", "by_type")
load_gold_table(gold_step, "paysim", "by_step")

# 8. Résumé
print("\nGOLD GENERATION TERMINÉE")

print("Total transactions :", total_transactions)
print("Total amount :", round(total_amount, 2))
print("Fraud transactions :", fraud_transactions)
print("Legitimate transactions :", total_transactions - fraud_transactions)
print("Fraud rate :", round(fraud_transactions / total_transactions * 100, 4), "%")
print("Total fraud amount :", round(total_fraud_amount, 2))
print("Flagged fraud transactions :", flagged_transactions)

print("\nDimensions Gold KPIs :", gold_kpis.shape)
print("Dimensions Gold Type :", gold_type.shape)
print("Dimensions Gold Step :", gold_step.shape)

print("\nFichiers générés :")
print("- gold_paysim_kpis.csv")
print("- gold_paysim_by_type.csv")
print("- gold_paysim_by_step.csv")

print("\n" + "=" * 70)
print("BANKWISE PAYSIM GOLD - SUCCESS")
print("=" * 70)
