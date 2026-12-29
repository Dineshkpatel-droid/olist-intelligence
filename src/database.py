import os
import pandas as pd

from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

database_url = URL.create(
    drivername="postgresql+psycopg2",
    username=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host=os.getenv("DB_HOST", "localhost"),
    port=int(os.getenv("DB_PORT", "5432")),
    database=os.getenv("DB_NAME")
)

engine = create_engine(
    database_url,
    pool_pre_ping=True
)


def test_connection():
    with engine.connect() as conn:
        result = conn.execute(text("""
            SELECT
                current_database() AS database,
                current_user AS username,
                current_setting(
                    'transaction_read_only'
                ) AS read_only
        """))

        return dict(result.mappings().one())


def execute_query(sql):
    from src.sql_validator import validate_sql

    safe_sql = validate_sql(sql)

    with engine.connect() as conn:
        with conn.begin():
            conn.execute(
                text("SET TRANSACTION READ ONLY")
            )

            conn.execute(
                text("SET LOCAL statement_timeout = '10s'")
            )

            return pd.read_sql_query(
                text(safe_sql),
                conn
            )


if __name__ == "__main__":
    print(test_connection())