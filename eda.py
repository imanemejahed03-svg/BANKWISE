
import pandas as pd

df = pd.read_csv("data/raw/bank-full.csv", sep=";")

# Statistiques descriptives
print("STATISTIQUES DESCRIPTIVES")
print(df.describe())

# Répartition des souscriptions
print("\nREPARTITION DES SOUSCRIPTIONS")
print(df["y"].value_counts())

# Pourcentages des souscriptions
print("\nTAUX DE SOUSCRIPTION")
print(df["y"].value_counts(normalize=True) * 100)

# Valeurs uniques par colonne
print("\nNOMBRE DE VALEURS UNIQUES")
print(df.nunique())
