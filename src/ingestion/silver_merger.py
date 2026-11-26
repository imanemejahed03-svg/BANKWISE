from pathlib import Path
import hashlib
import os
import shutil

import pandas as pd
from sqlalchemy import text

from src.validation.validate_silver import (
    SCHEMAS,
    SEPARATORS,
    validate_chunk,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

SILVER_FILES = {
    "bank_marketing": "bank_marketing_clean.csv",
    "creditcard": "creditcard_clean.csv",
    "paysim": "paysim_clean.csv",
}

CHUNK_SIZE = 50000


def calculate_hash(path):
    sha256 = hashlib.sha256()

    with open(path, "rb") as file:
        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b"",
        ):
            sha256.update(chunk)

    return sha256.hexdigest()


def get_silver_path(dataset_name):
    if dataset_name not in SILVER_FILES:
        raise ValueError(f"Unknown dataset: {dataset_name}")

    return PROJECT_ROOT / "data" / "silver" / SILVER_FILES[dataset_name]


def get_filename(dataset_name):
    if dataset_name not in SILVER_FILES:
        raise ValueError(f"Unknown dataset: {dataset_name}")

    return SILVER_FILES[dataset_name]


def validate_incoming_file(path, filename):
    separator = SEPARATORS[filename]
    expected_columns = SCHEMAS[filename]

    if not path.exists() or path.stat().st_size == 0:
        raise ValueError("Incoming file is missing or empty")

    header = pd.read_csv(
        path,
        sep=separator,
        encoding="utf-8-sig",
        nrows=0,
    )

    if header.columns.tolist() != expected_columns:
        raise ValueError(
            f"Invalid CSV schema. Expected: {expected_columns}. "
            f"Received: {header.columns.tolist()}"
        )

    total_rows = 0

    with pd.read_csv(
        path,
        sep=separator,
        encoding="utf-8-sig",
        chunksize=CHUNK_SIZE,
    ) as reader:

        for chunk_number, chunk in enumerate(reader, start=1):

            errors = validate_chunk(filename, chunk)

            if errors:
                raise ValueError(
                    f"Validation failed in chunk {chunk_number}: "
                    + " | ".join(errors[:10])
                )

            total_rows += len(chunk)

    if total_rows == 0:
        raise ValueError("Incoming file contains no data rows")

    return total_rows


def get_merge_record(engine, file_id):
    with engine.connect() as conn:
        return conn.execute(
            text("""
                SELECT
                    file_id,
                    dataset_name,
                    silver_path,
                    incoming_file_hash,
                    base_silver_hash,
                    expected_silver_hash,
                    temp_path,
                    rows_to_merge,
                    status
                FROM public.silver_merge_log
                WHERE file_id = :file_id
                FOR UPDATE
            """),
            {"file_id": file_id},
        ).mappings().first()


def update_merge_record(engine, file_id, values):
    with engine.begin() as conn:
        conn.execute(
            text("""
                UPDATE public.silver_merge_log
                SET
                    base_silver_hash = :base_hash,
                    expected_silver_hash = :expected_hash,
                    temp_path = :temp_path,
                    rows_to_merge = :rows,
                    status = 'prepared',
                    merged_at = NULL
                WHERE file_id = :file_id
            """),
            {
                "file_id": file_id,
                "base_hash": values["base_hash"],
                "expected_hash": values["expected_hash"],
                "temp_path": values["temp_path"],
                "rows": values["rows"],
            },
        )


def register_prepared_merge(
    engine,
    file_id,
    dataset_name,
    silver_path,
    incoming_hash,
    base_hash,
    expected_hash,
    temp_path,
    rows,
):
    with engine.begin() as conn:
        conn.execute(
            text("""
                INSERT INTO public.silver_merge_log (
                    file_id,
                    dataset_name,
                    silver_path,
                    incoming_file_hash,
                    base_silver_hash,
                    expected_silver_hash,
                    temp_path,
                    rows_to_merge,
                    status
                )
                VALUES (
                    :file_id,
                    :dataset_name,
                    :silver_path,
                    :incoming_hash,
                    :base_hash,
                    :expected_hash,
                    :temp_path,
                    :rows,
                    'prepared'
                )
                ON CONFLICT (file_id)
                DO UPDATE SET
                    base_silver_hash = EXCLUDED.base_silver_hash,
                    expected_silver_hash = EXCLUDED.expected_silver_hash,
                    temp_path = EXCLUDED.temp_path,
                    rows_to_merge = EXCLUDED.rows_to_merge,
                    status = 'prepared',
                    merged_at = NULL
            """),
            {
                "file_id": file_id,
                "dataset_name": dataset_name,
                "silver_path": str(silver_path),
                "incoming_hash": incoming_hash,
                "base_hash": base_hash,
                "expected_hash": expected_hash,
                "temp_path": str(temp_path),
                "rows": rows,
            },
        )


def mark_merged(engine, file_id):
    with engine.begin() as conn:
        conn.execute(
            text("""
                UPDATE public.silver_merge_log
                SET status = 'merged',
                    merged_at = NOW()
                WHERE file_id = :file_id
            """),
            {"file_id": file_id},
        )


def build_temp_silver(
    silver_path,
    incoming_path,
    temp_path,
    dataset_name,
    filename,
):
    separator = SEPARATORS[filename]

    temp_path.parent.mkdir(parents=True, exist_ok=True)

    shutil.copy2(silver_path, temp_path)

    with open(temp_path, "rb") as file:
        file.seek(0, os.SEEK_END)
        file_size = file.tell()

        if file_size > 0:
            file.seek(-1, os.SEEK_END)
            last_byte = file.read(1)

            if last_byte not in (b"\n", b"\r"):
                with open(temp_path, "ab") as append_file:
                    append_file.write(b"\n")

    rows = 0

    with pd.read_csv(
        incoming_path,
        sep=separator,
        encoding="utf-8-sig",
        chunksize=CHUNK_SIZE,
    ) as reader:

        for chunk_number, chunk in enumerate(reader, start=1):

            errors = validate_chunk(filename, chunk)

            if errors:
                raise ValueError(
                    f"Validation failed in chunk {chunk_number}: "
                    + " | ".join(errors[:10])
                )

            chunk.to_csv(
                temp_path,
                mode="a",
                sep=separator,
                index=False,
                header=False,
                encoding="utf-8",
            )

            rows += len(chunk)

    if rows == 0:
        raise ValueError("No rows were merged")

    return rows


def merge_incoming_to_silver(
    engine,
    dataset_name,
    incoming_path,
    file_id,
    already_validated=False,
):
    incoming_path = Path(incoming_path)

    filename = get_filename(dataset_name)
    silver_path = get_silver_path(dataset_name)

    if not silver_path.exists():
        raise FileNotFoundError(
            f"Silver file not found: {silver_path}"
        )

    # One PostgreSQL session holds the dataset lock
    # throughout the complete merge and recovery process.
    lock_key = {
        "bank_marketing": 71001,
        "creditcard": 71002,
        "paysim": 71003,
    }.get(dataset_name)

    if lock_key is None:
        raise ValueError(f"Unknown dataset: {dataset_name}")

    with engine.connect() as lock_conn:
        lock_conn.execute(
            text("SELECT pg_advisory_lock(:lock_key)"),
            {"lock_key": lock_key},
        )

        try:
            incoming_hash = calculate_hash(incoming_path)

            existing = get_merge_record(engine, file_id)

            if existing:
                if existing["dataset_name"] != dataset_name:
                    raise ValueError("File ID belongs to another dataset")

                if existing["incoming_file_hash"] != incoming_hash:
                    raise ValueError(
                        "Incoming file hash differs from registered merge"
                    )

                if existing["status"] == "merged":
                    print(f"Already merged: file_id={file_id}")
                    return 0

                if existing["status"] == "prepared":
                    current_hash = calculate_hash(silver_path)

                    if current_hash == existing["expected_silver_hash"]:
                        mark_merged(engine, file_id)
                        print("Recovery: merge was already applied.")
                        return 0

                    if current_hash != existing["base_silver_hash"]:
                        raise RuntimeError(
                            "Silver changed unexpectedly. "
                            "Automatic recovery stopped to protect data."
                        )

                    temp_path = Path(existing["temp_path"])

                    if (
                        temp_path.exists()
                        and calculate_hash(temp_path)
                        == existing["expected_silver_hash"]
                    ):
                        os.replace(temp_path, silver_path)
                        mark_merged(engine, file_id)
                        print("Recovery: prepared Silver file applied.")
                        return int(existing["rows_to_merge"])

            if not already_validated:
                validate_incoming_file(incoming_path, filename)

            base_hash = calculate_hash(silver_path)

            temp_dir = silver_path.parent / ".staging"
            temp_path = temp_dir / f"silver_file_{file_id}.tmp"

            merged_rows = build_temp_silver(
                silver_path,
                incoming_path,
                temp_path,
                dataset_name,
                filename,
            )

            if calculate_hash(incoming_path) != incoming_hash:
                temp_path.unlink(missing_ok=True)
                raise RuntimeError("Incoming file changed during processing")

            if calculate_hash(silver_path) != base_hash:
                temp_path.unlink(missing_ok=True)
                raise RuntimeError("Silver changed during merge preparation")

            expected_hash = calculate_hash(temp_path)

            register_prepared_merge(
                engine=engine,
                file_id=file_id,
                dataset_name=dataset_name,
                silver_path=silver_path,
                incoming_hash=incoming_hash,
                base_hash=base_hash,
                expected_hash=expected_hash,
                temp_path=temp_path,
                rows=merged_rows,
            )

            os.replace(temp_path, silver_path)

            if calculate_hash(silver_path) != expected_hash:
                raise RuntimeError(
                    "Silver hash verification failed after replace"
                )

            mark_merged(engine, file_id)

            print("=" * 60)
            print("SILVER INCREMENTAL MERGE SUCCESS")
            print("Dataset:", dataset_name)
            print("File ID:", file_id)
            print("Rows added:", f"{merged_rows:,}")
            print("Silver:", silver_path)
            print("=" * 60)

            return merged_rows

        finally:
            lock_conn.execute(
                text("SELECT pg_advisory_unlock(:lock_key)"),
                {"lock_key": lock_key},
            )
            lock_conn.commit()

