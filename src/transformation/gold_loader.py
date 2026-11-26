
import pandas as pd

from dashboards.streamlit.utils.database import engine


ALLOWED_TABLES = {
    "creditcard": {
        "fraud_kpis",
        "fraud_by_class",
        "fraud_hourly",
    },
    "bank_marketing": {
        "segments",
        "monthly",
    },
    "paysim": {
        "kpis",
        "by_type",
        "by_step",
    },
}


def load_gold_table(dataframe, schema, table):

    if schema not in ALLOWED_TABLES:
        raise ValueError(f"Invalid schema: {schema}")

    if table not in ALLOWED_TABLES[schema]:
        raise ValueError(f"Invalid table: {table}")

    if dataframe.empty:
        raise ValueError("Empty Gold DataFrame. Loading cancelled.")

    if dataframe.columns.duplicated().any():
        raise ValueError("Duplicate columns detected.")

    dataframe = dataframe.copy()

    # PostgreSQL / pandas compatibility: convert uint64 to int64
    for column in dataframe.columns:
        if str(dataframe[column].dtype) == "uint64":
            max_value = dataframe[column].max()

            if max_value > 9223372036854775807:
                raise ValueError(
                    f"Column {column} exceeds PostgreSQL BIGINT limit"
                )

            dataframe[column] = dataframe[column].astype("int64")

    with engine.begin() as conn:

        columns = conn.exec_driver_sql(
            """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = %s
              AND table_name = %s
            ORDER BY ordinal_position
            """,
            (schema, table)
        ).fetchall()

        target_columns = [row[0] for row in columns]

        if not target_columns:
            raise ValueError(f"Table does not exist: {schema}.{table}")

        if list(dataframe.columns) != target_columns:
            raise ValueError(
                f"Column mismatch in {schema}.{table}.\n"
                f"Expected: {target_columns}\n"
                f"Received: {list(dataframe.columns)}"
            )

        stage = "_gold_staging"

        conn.exec_driver_sql(
            f'''
            CREATE TEMP TABLE "{stage}"
            ON COMMIT DROP AS
            SELECT * FROM "{schema}"."{table}"
            WITH NO DATA
            '''
        )

        dataframe.to_sql(
            stage,
            con=conn,
            if_exists="append",
            index=False,
            chunksize=1000
        )

        conn.exec_driver_sql(
            f'TRUNCATE TABLE "{schema}"."{table}"'
        )

        quoted_columns = ", ".join(
            f'"{column}"' for column in target_columns
        )

        conn.exec_driver_sql(
            f'''
            INSERT INTO "{schema}"."{table}" ({quoted_columns})
            SELECT {quoted_columns}
            FROM "{stage}"
            '''
        )

    print(
        f"SUCCESS: {schema}.{table} | "
        f"{len(dataframe)} rows loaded"
    )
