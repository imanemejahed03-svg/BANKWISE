
import pandas as pd
from pathlib import Path

# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[2]

DATA_PATH = BASE_DIR / "data" / "silver" / "paysim_clean.csv"

CHUNK_SIZE = 100_000

origin_counts = {}
destination_counts = {}

# ============================================================
# ANALYSIS
# ============================================================

def analyze_chunk(df):

    df["origin_prefix"] = (
        df["nameOrig"].astype(str).str[0]
    )

    df["destination_prefix"] = (
        df["nameDest"].astype(str).str[0]
    )

    # Origin accounts
    origin_group = df.groupby(
        ["type", "isFraud", "origin_prefix"]
    ).size()

    for key, count in origin_group.items():

        origin_counts[key] = (
            origin_counts.get(key, 0) + int(count)
        )

    # Destination accounts
    destination_group = df.groupby(
        ["type", "isFraud", "destination_prefix"]
    ).size()

    for key, count in destination_group.items():

        destination_counts[key] = (
            destination_counts.get(key, 0) + int(count)
        )


# ============================================================
# MAIN
# ============================================================

def main():

    print("=" * 65)
    print("BANKWISE : PAYSim ACCOUNT DISTRIBUTION")
    print("=" * 65)

    total_rows = 0

    reader = pd.read_csv(
        DATA_PATH,
        chunksize=CHUNK_SIZE
    )

    for number, chunk in enumerate(reader, start=1):

        analyze_chunk(chunk)

        total_rows += len(chunk)

        print(f"Bloc {number} analysé")

    print("\n" + "=" * 65)
    print("ORIGIN ACCOUNT DISTRIBUTION")
    print("=" * 65)

    for key, count in sorted(origin_counts.items()):

        print(key, ":", count)

    print("\n" + "=" * 65)
    print("DESTINATION ACCOUNT DISTRIBUTION")
    print("=" * 65)

    for key, count in sorted(destination_counts.items()):

        print(key, ":", count)

    print("\nTotal lignes :", total_rows)

    print("\nAnalyse terminée.")


if __name__ == "__main__":
    main()
