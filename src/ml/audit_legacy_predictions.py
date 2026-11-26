
from pathlib import Path
import sys
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from sqlalchemy import text

from src.ml.batch_predict import (
    DATASETS,
    CHUNK_SIZE,
    load_models,
    predict_chunk
)

from dashboards.streamlit.utils.database import engine

# ==================================================
# AUDIT CONFIGURATION
# ==================================================

AUDIT_CHUNK_SIZE = 50000

# ==================================================
# MAIN AUDIT
# ==================================================

def main():

    bundles = load_models()

    with engine.connect() as conn:

        for name, config in DATASETS.items():

            print("\n" + "=" * 65)
            print("AUDITING:", name.upper())

            offset = 0
            total_checked = 0
            prediction_mismatches = 0
            probability_mismatches = 0
            threshold_mismatches = 0
            missing_rows = 0

            reader = pd.read_csv(
                config["path"],
                sep=config["separator"],
                chunksize=AUDIT_CHUNK_SIZE
            )

            for chunk_number, chunk in enumerate(reader, 1):

                results = predict_chunk(
                    name,
                    chunk,
                    bundles[name],
                    config
                )

                end = offset + len(chunk)

                old_rows = conn.execute(text(f"""
                    SELECT
                        source_row_id,
                        prediction,
                        probability,
                        threshold
                    FROM "{name}".predictions
                    WHERE file_id = 0
                      AND source_row_id >= :start
                      AND source_row_id < :end
                    ORDER BY source_row_id
                """), {
                    "start": offset,
                    "end": end
                }).fetchall()

                old = pd.DataFrame(
                    old_rows,
                    columns=[
                        "source_row_id",
                        "prediction",
                        "probability",
                        "threshold"
                    ]
                )

                expected_ids = list(range(offset, end))

                if old["source_row_id"].tolist() != expected_ids:

                    missing_rows += abs(
                        len(chunk) - len(old)
                    )

                    print(
                        f"Chunk {chunk_number}: "
                        "ROW ALIGNMENT ISSUE"
                    )

                    offset = end
                    continue

                new_predictions = results[
                    "prediction"
                ].to_numpy()

                old_predictions = old[
                    "prediction"
                ].to_numpy()

                prediction_mismatches += int(
                    (new_predictions != old_predictions).sum()
                )

                new_probabilities = results[
                    "probability"
                ].to_numpy()

                old_probabilities = old[
                    "probability"
                ].to_numpy(dtype=float)

                probability_mismatches += int(
                    (
                        abs(
                            new_probabilities -
                            old_probabilities
                        ) > 1e-7
                    ).sum()
                )

                new_threshold = results[
                    "threshold"
                ].to_numpy()

                old_threshold = old[
                    "threshold"
                ].to_numpy(dtype=float)

                threshold_mismatches += int(
                    (
                        abs(
                            new_threshold -
                            old_threshold
                        ) > 1e-12
                    ).sum()
                )

                total_checked += len(chunk)
                offset = end

                print(
                    f"Chunk {chunk_number} | "
                    f"Checked: {total_checked:,}"
                )

            print("\nAUDIT SUMMARY")
            print("Rows checked:", total_checked)
            print(
                "Prediction mismatches:",
                prediction_mismatches
            )
            print(
                "Probability mismatches:",
                probability_mismatches
            )
            print(
                "Threshold mismatches:",
                threshold_mismatches
            )
            print("Missing rows:", missing_rows)

            if (
                prediction_mismatches == 0
                and probability_mismatches == 0
                and threshold_mismatches == 0
                and missing_rows == 0
                and total_checked > 0
            ):

                print("RESULT: AUDIT PASSED")

            else:

                print("RESULT: INVESTIGATION REQUIRED")


if __name__ == "__main__":
    main()
