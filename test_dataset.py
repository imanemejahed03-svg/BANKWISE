
import pandas as pd

# Charger le dataset
df = pd.read_csv("data/raw/bank-full.csv", sep=";")

# Afficher les premières lignes
print("Aperçu du dataset :")
print(df.head())

# Dimensions
print("\nDimensions du dataset :")
print(df.shape)

# Informations générales
print("\nInformations sur les colonnes :")
df.info()

# Vérifier les valeurs manquantes
print("\nValeurs manquantes :")
print(df.isnull().sum())

# Vérifier les doublons
print("\nNombre de doublons :")
print(df.duplicated().sum())
