
import shutil
import logging
from pathlib import Path

# Chemin principal du projet
BASE_DIR = Path(__file__).resolve().parents[2]

# Dossier des données originales
RAW_DIR = BASE_DIR / "data" / "raw"

# Dossier Bronze
BRONZE_DIR = BASE_DIR / "data" / "bronze"

# Configuration des logs
LOG_DIR = BASE_DIR / "reports" / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    filename=LOG_DIR / "ingestion.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    encoding="utf-8"
)

# Fichiers originaux à ingérer
FILES = {
    "bank_marketing_raw.csv": RAW_DIR / "bank-full.csv",
    "creditcard_raw.csv": RAW_DIR / "credit_card" / "creditcard.csv",
    "paysim_raw.csv": RAW_DIR / "paysim" / "PS_20174392719_1491204439457_log.csv"
}


def ingest_data():

    BRONZE_DIR.mkdir(parents=True, exist_ok=True)

    print("=== BANKWISE : RAW TO BRONZE INGESTION ===")

    success_count = 0
    error_count = 0

    for destination_name, source_file in FILES.items():

        destination_file = BRONZE_DIR / destination_name

        try:
            if not source_file.exists():
                raise FileNotFoundError(
                    f"Fichier source introuvable : {source_file}"
                )

            # Copie sans transformation
            shutil.copy2(source_file, destination_file)

            # Vérification de la copie
            if source_file.stat().st_size != destination_file.stat().st_size:
                raise IOError("La taille du fichier copié est différente")

            message = (
                f"Ingestion réussie : {destination_name} "
                f"({source_file.stat().st_size} bytes)"
            )

            logging.info(message)
            print(f"[SUCCESS] {message}")
            success_count += 1

        except Exception as error:

            logging.error(f"{destination_name} : {error}")
            print(f"[ERROR] {destination_name} : {error}")
            error_count += 1

    print("\n========== INGESTION SUMMARY ==========")
    print(f"Fichiers réussis : {success_count}")
    print(f"Fichiers échoués : {error_count}")
    print("=======================================")


if __name__ == "__main__":
    ingest_data()
