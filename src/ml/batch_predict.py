
from pathlib import Path
import sys
import msvcrt
import argparse
import keyring
import hashlib
import shutil
import subprocess

# ==================================================
# PROJECT PATH
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd

from sqlalchemy import text, create_engine
from psycopg2.extras import execute_values

from src.ml.model_loader import (
    load_bank_marketing,
    load_credit_card,
    load_paysim
)

from src.ingestion.file_watcher import discover_new_files

from src.ingestion.silver_merger import (
    merge_incoming_to_silver,
    validate_incoming_file,
    get_filename,
)

from dashboards.streamlit.utils.database import engine as reader_engine


# ==================================================
# CONFIGURATION
# ==================================================

CHUNK_SIZE = 50000

PROCESSED_DIR = PROJECT_ROOT / "data/processed"
REJECTED_DIR = PROJECT_ROOT / "data/rejected"

DATASETS = {
    "bank_marketing": {
        "path": PROJECT_ROOT / "data/silver/bank_marketing_clean.csv",
        "separator": ";",
        "target": "y",
        "positive_label": "Souscription probable",
        "negative_label": "Non-souscription probable"
    },

    "creditcard": {
        "path": PROJECT_ROOT / "data/silver/creditcard_clean.csv",
        "separator": ",",
        "target": "Class",
        "positive_label": "Fraudulent Transaction",
        "negative_label": "Legitimate Transaction"
    },

    "paysim": {
        "path": PROJECT_ROOT / "data/silver/paysim_clean.csv",
        "separator": ",",
        "target": "isFraud",
        "positive_label": "Fraudulent Transaction",
        "negative_label": "Legitimate Transaction"
    }
}


# ==================================================
# LOAD MODELS
# ==================================================

def load_models():

    print("\nLoading BANKWISE models...")

    bundles = {
        "bank_marketing": load_bank_marketing(),
        "creditcard": load_credit_card(),
        "paysim": load_paysim()
    }

    print("All models loaded successfully!")

    return bundles


# ==================================================
# FILE HASH
# ==================================================

def calculate_file_hash(path):

    sha256 = hashlib.sha256()

    with open(path, "rb") as file:

        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):
            sha256.update(chunk)

    return sha256.hexdigest()


# ==================================================
# PREDICTION
# ==================================================

def predict_chunk(name, chunk, bundle, config):

    target = config["target"]

    # Model features
    preprocessor = bundle.get("preprocessor")

    if preprocessor is not None:
        features = list(preprocessor.feature_names_in_)
    else:
        features = bundle.get("feature_names")

    if features is None:
        raise ValueError(
            f"Feature names unavailable: {name}"
        )

    # Verify required features
    missing = [
        col for col in features
        if col not in chunk.columns
    ]

    if missing:
        raise ValueError(
            f"{name}: Missing features: {missing}"
        )

    X = chunk[features].copy()

    # Optional target
    if target in chunk.columns:

        actual = chunk[target].astype(str).tolist()

        if name == "bank_marketing":

            mapped = (
                chunk[target]
                .astype(str)
                .str.strip()
                .str.lower()
            )

            if not mapped.isin(["yes", "no"]).all():
                raise ValueError(
                    "Unexpected Bank Marketing target values"
                )

        else:

            mapped = pd.to_numeric(
                chunk[target],
                errors="raise"
            )

            if not mapped.isin([0, 1]).all():
                raise ValueError(
                    f"Unexpected target values: {name}"
                )

    else:

        actual = [None] * len(chunk)

        print(
            f"[INFO] Target '{target}' absent. "
            "Actual labels will be NULL."
        )

    # Preprocessing
    if preprocessor is not None:
        X = preprocessor.transform(X)

    # Prediction
    model = bundle["model"]

    probabilities = model.predict_proba(X)

    positive_index = list(model.classes_).index(1)

    probabilities = probabilities[:, positive_index]

    threshold = float(bundle["threshold"])

    predictions = (
        probabilities >= threshold
    ).astype(int)

    labels = [
        config["positive_label"] if prediction == 1
        else config["negative_label"]
        for prediction in predictions
    ]

    return pd.DataFrame({
        "prediction": predictions.astype(int),
        "label": labels,
        "probability": probabilities.astype(float),
        "threshold": threshold,
        "actual_label": actual
    })


# ==================================================
# DATABASE TABLES
# ==================================================

def create_prediction_tables(writer_engine):

    with writer_engine.begin() as conn:

        for schema in DATASETS:

            conn.execute(text(f"""
                CREATE TABLE IF NOT EXISTS
                "{schema}".predictions (

                    id BIGSERIAL PRIMARY KEY,
                    file_id BIGINT NOT NULL,
                    source_row_id BIGINT NOT NULL,
                    prediction INTEGER NOT NULL,
                    label TEXT NOT NULL,
                    probability DOUBLE PRECISION NOT NULL,
                    threshold DOUBLE PRECISION NOT NULL,
                    actual_label TEXT,
                    created_at TIMESTAMPTZ
                    DEFAULT CURRENT_TIMESTAMP
                )
            """))

            conn.execute(text(f"""
                CREATE UNIQUE INDEX IF NOT EXISTS
                ux_predictions_file_source_{schema}

                ON "{schema}".predictions
                (file_id, source_row_id)
            """))

            print(f"Table ready: {schema}.predictions")


# ==================================================
# SAVE PREDICTIONS
# ==================================================

def save_predictions(
    writer_engine,
    schema,
    file_id,
    results,
    source_ids
):

    if schema not in DATASETS:
        raise ValueError(f"Unknown schema: {schema}")

    if results.empty:
        return 0

    records = []

    for source_id, row in zip(
        source_ids,
        results.itertuples(index=False)
    ):

        actual_value = row.actual_label

        if pd.isna(actual_value):
            actual_value = None
        else:
            actual_value = str(actual_value)

        records.append((
            int(file_id),
            int(source_id),
            int(row.prediction),
            str(row.label),
            float(row.probability),
            float(row.threshold),
            actual_value
        ))

    query = f"""
        INSERT INTO "{schema}".predictions (

            file_id,
            source_row_id,
            prediction,
            label,
            probability,
            threshold,
            actual_label

        )

        VALUES %s

        ON CONFLICT (file_id, source_row_id)

        DO NOTHING

        RETURNING source_row_id
    """

    raw_connection = writer_engine.raw_connection()

    try:

        with raw_connection.cursor() as cursor:

            inserted_rows = execute_values(
                cursor,
                query,
                records,
                page_size=5000,
                fetch=True
            )

            inserted = len(inserted_rows)

        raw_connection.commit()

        return inserted

    except Exception:

        raw_connection.rollback()
        raise

    finally:

        raw_connection.close()


# ==================================================
# REGISTER FILE
# ==================================================

def register_file(writer_engine, name, path):

    if name not in DATASETS:
        raise ValueError(f"Unknown dataset: {name}")

    file_hash = calculate_file_hash(path)

    with writer_engine.begin() as conn:

        result = conn.execute(text("""
            INSERT INTO public.processed_files (

                dataset_name,
                file_name,
                file_path,
                file_hash,
                status

            )

            VALUES (

                :dataset_name,
                :file_name,
                :file_path,
                :file_hash,
                'pending'

            )

            ON CONFLICT (dataset_name, file_hash)

            DO NOTHING

            RETURNING file_id, status
        """), {

            "dataset_name": name,
            "file_name": path.name,
            "file_path": str(path.resolve()),
            "file_hash": file_hash

        }).fetchone()

        if result is None:

            result = conn.execute(text("""
                SELECT file_id, status

                FROM public.processed_files

                WHERE dataset_name = :dataset_name

                AND file_hash = :file_hash
            """), {

                "dataset_name": name,
                "file_hash": file_hash

            }).fetchone()

        if result is None:
            raise RuntimeError(
                f"Could not register file: {path.name}"
            )

        return result.file_id, result.status


# ==================================================
# CLAIM FILE
# ==================================================

def claim_file(writer_engine, file_id):

    with writer_engine.begin() as conn:

        result = conn.execute(text("""
            UPDATE public.processed_files

            SET status = 'processing',
                started_at = CURRENT_TIMESTAMP,
                completed_at = NULL,
                error_message = NULL

            WHERE file_id = :file_id

            AND status IN ('pending', 'failed')

            RETURNING file_id
        """), {

            "file_id": file_id

        }).fetchone()

        return result is not None


# ==================================================
# PROGRESS
# ==================================================

def update_file_progress(
    writer_engine,
    file_id,
    processed_rows
):

    with writer_engine.begin() as conn:

        conn.execute(text("""
            UPDATE public.processed_files

            SET processed_rows = :processed_rows

            WHERE file_id = :file_id

            AND status = 'processing'
        """), {

            "file_id": file_id,
            "processed_rows": processed_rows

        })


# ==================================================
# COMPLETE FILE
# ==================================================

def complete_file(
    writer_engine,
    file_id,
    total_rows
):

    with writer_engine.begin() as conn:

        conn.execute(text("""
            UPDATE public.processed_files

            SET status = 'completed',
                total_rows = :total_rows,
                processed_rows = :total_rows,
                completed_at = CURRENT_TIMESTAMP,
                error_message = NULL

            WHERE file_id = :file_id
        """), {

            "file_id": file_id,
            "total_rows": total_rows

        })


# ==================================================
# FAIL FILE
# ==================================================

def fail_file(
    writer_engine,
    file_id,
    error
):

    with writer_engine.begin() as conn:

        conn.execute(text("""
            UPDATE public.processed_files

            SET status = 'failed',
                error_message = :error

            WHERE file_id = :file_id
        """), {

            "file_id": file_id,
            "error": str(error)[:5000]

        })


# ==================================================
# COUNT FILE PREDICTIONS
# ==================================================

def count_file_predictions(
    writer_engine,
    schema,
    file_id
):

    if schema not in DATASETS:
        raise ValueError(f"Unknown schema: {schema}")

    with writer_engine.connect() as conn:

        result = conn.execute(text(f"""
            SELECT COUNT(*)

            FROM "{schema}".predictions

            WHERE file_id = :file_id
        """), {

            "file_id": file_id

        }).scalar()

        return int(result or 0)


# ==================================================
# PROCESS DATASET
# ==================================================

def process_dataset(
    name,
    config,
    bundle,
    writer_engine=None,
    dry_run=False,
    file_id=None
):

    if name not in DATASETS:
        raise ValueError(f"Unknown dataset: {name}")

    path = Path(
        config.get("input_path", config["path"])
    )

    if not path.exists():
        raise FileNotFoundError(path)

    if not dry_run and (
        writer_engine is None or file_id is None
    ):
        raise ValueError(
            "writer_engine and file_id are required"
        )

    print("\n" + "=" * 65)
    print("PROCESSING:", name.upper())
    print("File:", path.name)

    total_processed = 0
    total_inserted = 0
    total_positive = 0

    with open(path, "r", encoding="utf-8-sig") as csv_file:

        reader = pd.read_csv(
            csv_file,
            sep=config["separator"],
            chunksize=CHUNK_SIZE
        )

        for chunk_number, chunk in enumerate(reader):

            start_id = total_processed

            source_ids = range(
                start_id,
                start_id + len(chunk)
            )

            results = predict_chunk(
                name,
                chunk,
                bundle,
                config
            )

            inserted = 0

            if not dry_run:

                inserted = save_predictions(
                    writer_engine,
                    name,
                    file_id,
                    results,
                    source_ids
                )

            total_processed += len(chunk)
            total_inserted += inserted

            total_positive += int(
                results["prediction"].sum()
            )

            if not dry_run:

                update_file_progress(
                    writer_engine,
                    file_id,
                    total_processed
                )

            print(
                f"Chunk {chunk_number + 1} | "
                f"Processed: {total_processed:,} | "
                f"Inserted: {total_inserted:,} | "
                f"Positive: {total_positive:,}"
            )

            if dry_run:
                break

    print("\nDataset:", name)
    print("Processed:", f"{total_processed:,}")
    print("Inserted:", f"{total_inserted:,}")
    print("Positive predictions:", f"{total_positive:,}")

    return total_processed, total_inserted


# ==================================================
# MOVE FILE
# ==================================================

def move_file(path, destination):

    destination.mkdir(
        parents=True,
        exist_ok=True
    )

    target = destination / path.name

    if target.exists():

        target = destination / (
            f"{path.stem}_{calculate_file_hash(path)[:12]}"
            f"{path.suffix}"
        )

    shutil.move(
        str(path),
        str(target)
    )

    print("File moved to:", target)

    return target


# ==================================================
# INCOMING AUTOMATION
# ==================================================


# ==================================================
# GOLD REFRESH QUEUE
# ==================================================

GOLD_MODULES = {
    "bank_marketing": "src.transformation.build_gold_bank_marketing",
    "creditcard": "src.transformation.build_gold_creditcard_fraud",
    "paysim": "src.transformation.build_gold_paysim",
}


def enqueue_gold_refresh(writer_engine, dataset_name):

    if dataset_name not in GOLD_MODULES:
        raise ValueError(f"Unknown Gold dataset: {dataset_name}")

    with writer_engine.begin() as conn:
        conn.execute(
            text("""
                INSERT INTO public.gold_refresh_queue (
                    dataset_name,
                    status,
                    requested_at,
                    started_at,
                    completed_at,
                    attempts,
                    last_error
                )
                VALUES (
                    :dataset_name,
                    'pending',
                    NOW(),
                    NULL,
                    NULL,
                    0,
                    NULL
                )
                ON CONFLICT (dataset_name)
                DO UPDATE SET
                    status = 'pending',
                    requested_at = NOW(),
                    started_at = NULL,
                    completed_at = NULL,
                    attempts = 0,
                    last_error = NULL
            """),
            {"dataset_name": dataset_name}
        )

    print(f"Gold refresh queued: {dataset_name}")


def process_gold_refresh_queue(writer_engine):

    print("\n" + "=" * 70)
    print("BANKWISE - GOLD REFRESH PROCESSOR")
    print("=" * 70)

    completed_datasets = []
    failed_datasets = []

    for dataset_name, module_name in GOLD_MODULES.items():

        # Claim pending/failed jobs.
        # Recover jobs stuck in processing for more than 30 minutes.
        with writer_engine.begin() as conn:
            result = conn.execute(
                text("""
                    UPDATE public.gold_refresh_queue
                    SET
                        status = 'processing',
                        started_at = NOW(),
                        completed_at = NULL,
                        attempts = attempts + 1,
                        last_error = NULL
                    WHERE dataset_name = :dataset_name
                      AND (
                          status IN ('pending', 'failed')
                          OR (
                              status = 'processing'
                              AND started_at < NOW() - INTERVAL '30 minutes'
                          )
                      )
                    RETURNING dataset_name
                """),
                {"dataset_name": dataset_name}
            )

            claimed = result.scalar_one_or_none()

        if claimed is None:
            continue

        print(f"\nRefreshing Gold: {dataset_name}")

        try:
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    module_name
                ],
                cwd=str(PROJECT_ROOT),
                check=True,
                timeout=7200
            )

            with writer_engine.begin() as conn:
                conn.execute(
                    text("""
                        UPDATE public.gold_refresh_queue
                        SET
                            status = 'completed',
                            completed_at = NOW(),
                            last_error = NULL
                        WHERE dataset_name = :dataset_name
                    """),
                    {"dataset_name": dataset_name}
                )

            completed_datasets.append(dataset_name)
            print(f"GOLD REFRESH SUCCESS: {dataset_name}")

        except Exception as error:

            error_message = str(error)[:5000]

            with writer_engine.begin() as conn:
                conn.execute(
                    text("""
                        UPDATE public.gold_refresh_queue
                        SET
                            status = 'failed',
                            completed_at = NULL,
                            last_error = :error
                        WHERE dataset_name = :dataset_name
                    """),
                    {
                        "dataset_name": dataset_name,
                        "error": error_message
                    }
                )

            failed_datasets.append(dataset_name)
            print(f"GOLD REFRESH FAILED: {dataset_name}")
            print("Reason:", error_message)

    print("\nGOLD REFRESH PROCESSOR FINISHED")

    if failed_datasets:
        print("Power BI refresh postponed. Failed Gold:", failed_datasets)
        return []

    return completed_datasets



def process_incoming_files(writer_engine, bundles):

    print("\n" + "=" * 70)
    print("BANKWISE - INCOMING BATCH AUTOMATION")
    print("=" * 70)

    discovered = discover_new_files()

    total_files = 0
    successful = 0
    skipped = 0
    failed = 0

    for name, files in discovered.items():

        if name not in DATASETS:
            print(f"Unknown dataset ignored: {name}")
            continue

        print("\n" + "#" * 65)
        print("DATASET:", name.upper())

        for file_path in files:

            total_files += 1
            file_id = None

            print("\nNew file:", file_path.name)

            try:

                file_id, status = register_file(
                    writer_engine,
                    name,
                    file_path
                )

                print("File ID:", file_id)
                print("Status:", status)

                if status == "completed":

                    move_file(
                        file_path,
                        PROCESSED_DIR / name
                    )

                    skipped += 1
                    continue

                if status == "processing":

                    print("File already processing.")
                    skipped += 1
                    continue

                if not claim_file(
                    writer_engine,
                    file_id
                ):

                    skipped += 1
                    continue

                # Validate the complete incoming CSV before predictions
                filename = get_filename(name)

                validated_rows = validate_incoming_file(
                    file_path,
                    filename
                )

                print("Validation successful:", validated_rows, "rows")

                config = DATASETS[name].copy()
                config["input_path"] = file_path

                processed, inserted = process_dataset(
                    name,
                    config,
                    bundles[name],
                    writer_engine,
                    dry_run=False,
                    file_id=file_id
                )

                # Incremental Silver merge with recovery tracking
                merged_rows = merge_incoming_to_silver(
                    writer_engine,
                    name,
                    file_path,
                    file_id,
                    already_validated=True
                )

                print("Silver rows merged:", merged_rows)

                complete_file(
                    writer_engine,
                    file_id,
                    processed
                )

                # Silver is updated: schedule its Gold transformation.
                enqueue_gold_refresh(
                    writer_engine,
                    name
                )

                move_file(
                    file_path,
                    PROCESSED_DIR / name
                )

                successful += 1

                print("\nSUCCESS:", file_path.name)
                print("Processed:", processed)
                print("Inserted:", inserted)

            except Exception as error:

                print(
                    f"\nERROR: {file_path.name}: {error}"
                )

                if file_id is not None:

                    try:

                        fail_file(
                            writer_engine,
                            file_id,
                            error
                        )

                    except Exception as db_error:

                        print(
                            "Database status update failed:",
                            db_error
                        )

                    try:

                        partial_count = count_file_predictions(
                            writer_engine,
                            name,
                            file_id
                        )

                    except Exception:

                        partial_count = -1

                    if partial_count == 0:

                        if file_path.exists():

                            try:

                                move_file(
                                    file_path,
                                    REJECTED_DIR / name
                                )

                            except Exception as move_error:

                                print(
                                    "Move failed:",
                                    move_error
                                )

                    else:

                        print(
                            "File retained in incoming for recovery."
                        )

                else:

                    print(
                        "File retained because registration failed."
                    )

                failed += 1

    print("\n" + "=" * 70)
    print("BANKWISE AUTOMATION SUMMARY")
    print("=" * 70)

    print("Total discovered:", total_files)
    print("Successful:", successful)
    print("Skipped:", skipped)
    print("Failed:", failed)

    # Also retries previously failed or pending Gold refreshes,
    # even when no new CSV files were discovered.
    completed_gold = process_gold_refresh_queue(writer_engine)
    return completed_gold


# ==================================================
# WRITER CONNECTION
# ==================================================

def create_writer_engine():

    password = keyring.get_password(
        "BANKWISE_POSTGRES",
        "bankwise_writer"
    )

    if not password:
        raise RuntimeError(
            "bankwise_writer credential not found in Windows Credential Manager."
        )

    writer_url = reader_engine.url.set(
        username="bankwise_writer",
        password=password
    )

    return create_engine(
        writer_url,
        pool_pre_ping=True
    )


# ==================================================
# MAIN
# ==================================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--dry-run",
        action="store_true"
    )

    parser.add_argument(
        "--incoming",
        action="store_true"
    )

    args = parser.parse_args()

    if args.dry_run and args.incoming:
        parser.error(
            "--dry-run and --incoming cannot be combined"
        )

    bundles = load_models()

    incoming_lock_file = None

    if args.incoming:

        lock_path = PROJECT_ROOT / ".bankwise_incoming.lock"
        incoming_lock_file = open(lock_path, "a+b")

        incoming_lock_file.seek(0, 2)

        if incoming_lock_file.tell() == 0:
            incoming_lock_file.write(b"\\0")
            incoming_lock_file.flush()

        incoming_lock_file.seek(0)

        try:
            msvcrt.locking(
                incoming_lock_file.fileno(),
                msvcrt.LK_NBLCK,
                1
            )

            print("INCOMING PROCESS LOCK ACQUIRED")

        except OSError:
            incoming_lock_file.close()
            incoming_lock_file = None

            print(
                "INCOMING ALREADY RUNNING. "
                "This execution will stop safely."
            )
            return

    writer_engine = None

    try:

        if not args.dry_run:

            writer_engine = create_writer_engine()

            create_prediction_tables(writer_engine)

        if args.incoming:

            process_incoming_files(
                writer_engine,
                bundles
            )

            return

        total_processed = 0
        total_inserted = 0

        for name, config in DATASETS.items():

            print("\n" + "#" * 65)
            print("DATASET:", name.upper())

            if args.dry_run:

                processed, inserted = process_dataset(
                    name,
                    config,
                    bundles[name],
                    dry_run=True
                )

            else:

                file_id, status = register_file(
                    writer_engine,
                    name,
                    config["path"]
                )

                print("File ID:", file_id)
                print("Status:", status)

                if status in ("completed", "processing"):
                    continue

                if not claim_file(
                    writer_engine,
                    file_id
                ):
                    continue

                try:

                    processed, inserted = process_dataset(
                        name,
                        config,
                        bundles[name],
                        writer_engine,
                        file_id=file_id
                    )

                    complete_file(
                        writer_engine,
                        file_id,
                        processed
                    )

                except Exception as error:

                    fail_file(
                        writer_engine,
                        file_id,
                        error
                    )

                    raise

            total_processed += processed
            total_inserted += inserted

        print("\n" + "=" * 65)
        print("BANKWISE LEGACY SUMMARY")
        print("=" * 65)

        print("Processed:", total_processed)
        print("Inserted:", total_inserted)

        if args.dry_run:
            print("DRY RUN: No database insertion.")

    finally:

        if incoming_lock_file is not None:

            try:
                incoming_lock_file.seek(0)
                msvcrt.locking(
                    incoming_lock_file.fileno(),
                    msvcrt.LK_UNLCK,
                    1
                )
                print("INCOMING PROCESS LOCK RELEASED")

            finally:
                incoming_lock_file.close()

        if writer_engine is not None:
            writer_engine.dispose()


# ==================================================
# ENTRY POINT
# ==================================================

if __name__ == "__main__":
    main()
