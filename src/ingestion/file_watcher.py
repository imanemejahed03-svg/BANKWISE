
from pathlib import Path

# Racine du projet
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Dossiers d'entrée par dataset
INCOMING_DIRS = {
    "bank_marketing": PROJECT_ROOT / "data/incoming/bank_marketing",
    "creditcard": PROJECT_ROOT / "data/incoming/creditcard",
    "paysim": PROJECT_ROOT / "data/incoming/paysim",
}


def discover_new_files():
    """
    Détecte les fichiers CSV disponibles dans incoming.
    Ne modifie aucune donnée.
    """

    discovered = {}

    for dataset_name, folder in INCOMING_DIRS.items():

        discovered[dataset_name] = []

        folder.mkdir(parents=True, exist_ok=True)

        for file_path in sorted(folder.iterdir()):

            # Ignorer les fichiers non CSV
            if file_path.suffix.lower() != ".csv":
                continue

            # Ignorer les fichiers temporaires
            if file_path.name.startswith("~$"):
                continue

            # Ignorer les fichiers vides
            if not file_path.is_file() or file_path.stat().st_size == 0:
                print(f"[WARNING] Empty file ignored: {file_path.name}")
                continue

            discovered[dataset_name].append(file_path)

    return discovered


def main():

    print("\n" + "=" * 65)
    print("BANKWISE - FILE DISCOVERY")
    print("=" * 65)

    discovered = discover_new_files()

    total = 0

    for dataset_name, files in discovered.items():

        print(f"\nDataset: {dataset_name}")

        if not files:
            print("  No CSV files found.")
            continue

        for file_path in files:
            print(f"  [FOUND] {file_path.name}")
            total += 1

    print("\n" + "-" * 65)
    print(f"Total CSV files discovered: {total}")
    print("=" * 65)


if __name__ == "__main__":
    main()
