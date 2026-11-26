
from utils.database import test_connection, load_table

try:
    result = test_connection()

    print("Connexion PostgreSQL réussie !")
    print("Database :", result[0])
    print("User :", result[1])
    print("Port :", result[2])

    df = load_table("bank_marketing", "monthly")

    print("\nBank Marketing - Monthly")
    print(df.head())
    print("\nNombre de lignes :", len(df))

except Exception as error:
    print("Erreur de connexion :", error)
