"""Load a separate staging schema for verification without replacing existing tables."""
from getpass import getpass
import pandas as pd
from .etl import NAMES, ZIP_COLUMNS

def load_test_staging(processed, host, port, database):
    from sqlalchemy import URL, create_engine, text
    from datetime import datetime
    username = input("PostgreSQL ETL username [postgres]: ").strip() or "postgres"
    password = getpass("PostgreSQL password: ")
    engine = create_engine(URL.create("postgresql+psycopg2", username=username,
                           password=password, host=host, port=port, database=database))
    schema = "staging_etl_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    try:
        # One transaction: either all nine staging tables are created and checked or none are.
        with engine.begin() as conn:
            conn.execute(text(f'CREATE SCHEMA "{schema}"'))
            for table, stem in NAMES.items():
                data = pd.read_csv(processed / (stem+".csv"), dtype=ZIP_COLUMNS)
                for col in data.columns:
                    if col.endswith("zip_code_prefix"):
                        data[col] = data[col].str.zfill(5)
                data.to_sql(table, con=conn, schema=schema, if_exists="fail",
                            index=False, chunksize=5000)
                actual = conn.execute(text(f'SELECT COUNT(*) FROM "{schema}"."{table}"')).scalar_one()
                if actual != len(data):
                    raise RuntimeError(f"Row count mismatch in {table}")
                print(f"Loaded {schema}.{table}: {actual:,} rows")
        print("Committed staging schema:", schema)
        return schema
    finally:
        engine.dispose()
