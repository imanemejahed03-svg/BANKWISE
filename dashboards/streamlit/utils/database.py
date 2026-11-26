
import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

# Charger les variables d'environnement
APP_DIR = Path(__file__).resolve().parents[1]
load_dotenv(APP_DIR / ".env")

# Configuration PostgreSQL
DATABASE_URL = URL.create(
    drivername="postgresql+psycopg2",
    username=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host=os.getenv("DB_HOST", "127.0.0.1"),
    port=int(os.getenv("DB_PORT", "5433")),
    database=os.getenv("DB_NAME", "bankwise_dw"),
)

engine = create_engine(DATABASE_URL, pool_pre_ping=True)


def test_connection():
    """Tester la connexion PostgreSQL."""
    with engine.connect() as connection:
        return connection.execute(
            text("SELECT current_database(), current_user, inet_server_port()")
        ).fetchone()


def load_table(schema: str, table: str) -> pd.DataFrame:
    """Charger une table Gold depuis PostgreSQL."""

    allowed_schemas = {
        "bank_marketing",
        "creditcard",
        "paysim",
    }

    if schema not in allowed_schemas:
        raise ValueError("Schema non autorisé")

    query = f'SELECT * FROM "{schema}"."{table}"'

    return pd.read_sql_query(query, engine)
