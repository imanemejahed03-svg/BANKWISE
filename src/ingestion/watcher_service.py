import time
import os
import msvcrt
from datetime import datetime
from pathlib import Path

from src.ml.batch_predict import (
    PROJECT_ROOT,
    load_models,
    create_writer_engine,
    create_prediction_tables,
    process_incoming_files,
)

POLL_INTERVAL_SECONDS = 30

POWERBI_FLOW_URI = (
    "ms-powerautomate:/console/flow/run"
    "?workflowName=BANKWISE_POWERBI_REFRESH"
)


def launch_powerbi_refresh(completed_datasets):

    if not completed_datasets:
        return

    print(
        "\\nGold completed. Requesting Power BI refresh:",
        completed_datasets,
        flush=True
    )

    try:
        os.startfile(POWERBI_FLOW_URI)
        print(
            "POWER BI REFRESH FLOW LAUNCHED",
            flush=True
        )

    except Exception as error:
        print(
            "POWER BI FLOW LAUNCH ERROR:",
            type(error).__name__,
            str(error),
            flush=True
        )


def acquire_process_lock():

    lock_path = PROJECT_ROOT / ".bankwise_incoming.lock"
    lock_file = open(lock_path, "a+b")

    lock_file.seek(0, 2)

    if lock_file.tell() == 0:
        lock_file.write(b"\0")
        lock_file.flush()

    lock_file.seek(0)

    try:
        msvcrt.locking(
            lock_file.fileno(),
            msvcrt.LK_NBLCK,
            1
        )

        print("WATCHER PROCESS LOCK ACQUIRED", flush=True)
        return lock_file

    except OSError:
        lock_file.close()
        print(
            "ANOTHER BANKWISE INCOMING PROCESS IS RUNNING.",
            flush=True
        )
        return None


def main():

    lock_file = acquire_process_lock()

    if lock_file is None:
        return

    writer_engine = None

    try:

        print("=" * 70)
        print("BANKWISE - PERSISTENT INCOMING WATCHER")
        print("Polling interval:", POLL_INTERVAL_SECONDS, "seconds")
        print("=" * 70)

        # Load models only once, after acquiring the process lock.
        bundles = load_models()

        # Open the writer connection only once.
        writer_engine = create_writer_engine()
        create_prediction_tables(writer_engine)

        print("\nWATCHER STARTED", flush=True)

        while True:

            print(
                "\n[" + datetime.now().strftime("%Y-%m-%d %H:%M:%S") +
                "] Checking incoming files...",
                flush=True
            )

            try:
                # This function also processes the Gold refresh queue.
                completed_gold = process_incoming_files(
                    writer_engine,
                    bundles
                )

                if completed_gold:
                    launch_powerbi_refresh(completed_gold)

            except KeyboardInterrupt:
                raise

            except Exception as error:
                print(
                    "WATCHER CYCLE ERROR:",
                    type(error).__name__,
                    str(error),
                    flush=True
                )

            print(
                f"Next check in {POLL_INTERVAL_SECONDS} seconds.",
                flush=True
            )

            time.sleep(POLL_INTERVAL_SECONDS)

    except KeyboardInterrupt:
        print("\nWATCHER STOP REQUESTED.", flush=True)

    finally:

        if writer_engine is not None:
            writer_engine.dispose()
            print("WRITER CONNECTION CLOSED", flush=True)

        try:
            lock_file.seek(0)
            msvcrt.locking(
                lock_file.fileno(),
                msvcrt.LK_UNLCK,
                1
            )
            print("WATCHER PROCESS LOCK RELEASED", flush=True)

        finally:
            lock_file.close()


if __name__ == "__main__":
    main()
