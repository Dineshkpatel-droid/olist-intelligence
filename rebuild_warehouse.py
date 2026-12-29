"""Build a fresh Olist database and compare it with the original, without modifying it."""
import argparse
import io
import json
import os
import re
from datetime import datetime
from decimal import Decimal
from getpass import getpass
from pathlib import Path
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, text
from src.etl import NAMES, ZIP_COLUMNS, load_processed

ROOT = Path(__file__).resolve().parent
WAREHOUSE = ["dim_customer","dim_date","dim_product","dim_seller","fact_orders","fact_order_items","fact_payments"]
VIEWS = ["sales","orders","payments","reviews","business_kpis"]
OBJECTS = [f"staging.{x}" for x in NAMES] + [f"warehouse.{x}" for x in WAREHOUSE] + [f"semantic.{x}" for x in VIEWS]
EXPECTED = dict(zip(
    ['total_sales','total_freight','total_items_sold','total_orders','delivered_orders','cancelled_orders',
     'total_customers','avg_delivery_days','cancellation_rate','on_time_delivery_rate','avg_review_score','average_order_value'],
    ['13221498.11','2198275.64','110197','99441','96478','625','96096','12.50','0.63','93.23','4.09','137.04']))

def inspect_database(engine):
    with engine.begin() as conn:
        conn.exec_driver_sql("SET TRANSACTION READ ONLY")
        conn.exec_driver_sql("SET LOCAL statement_timeout = '300s'")
        conn.exec_driver_sql("SET LOCAL DateStyle = 'ISO, YMD'")
        results = {}
        for name in OBJECTS:
            # A sorted multiset of row hashes preserves duplicate rows and ignores physical ordering.
            q = f"""SELECT COUNT(*) AS rows,
                    md5(string_agg(h, '' ORDER BY h)) AS fingerprint
                    FROM (SELECT md5(row_to_json(t)::text) AS h FROM {name} t) q"""
            results[name] = dict(conn.execute(text(q)).mappings().one())
        metrics = dict(conn.execute(text("SELECT * FROM semantic.business_kpis")).mappings().one())
        return results, metrics

def load_staging(conn, folder):
    for table, stem in NAMES.items():
        frame = pd.read_csv(folder/(stem+".csv"), dtype=ZIP_COLUMNS)
        for col in frame.columns:
            if col.endswith("zip_code_prefix"):
                frame[col] = frame[col].str.zfill(5)
        columns = conn.execute(text("""SELECT column_name FROM information_schema.columns
            WHERE table_schema='staging' AND table_name=:table ORDER BY ordinal_position"""),
            {"table":table}).scalars().all()
        if set(columns)!=set(frame.columns) or len(columns)!=len(frame.columns):
            raise ValueError("Unexpected staging columns in "+table)
        buffer = io.StringIO()
        frame[columns].to_csv(buffer, index=False, header=False, lineterminator="\r\n")
        buffer.seek(0)
        quoted = ", ".join('"'+c.replace('"','""')+'"' for c in columns)
        with conn.connection.driver_connection.cursor() as cursor:
            cursor.copy_expert(f'COPY staging."{table}" ({quoted}) FROM STDIN WITH (FORMAT CSV)', buffer)
        count = conn.execute(text(f'SELECT COUNT(*) FROM staging."{table}"')).scalar_one()
        if count!=len(frame):
            raise ValueError("Row count mismatch: "+table)
        print(f"Loaded staging.{table}: {count:,}",flush=True)

def compare(reference, target, run):
    actual_objects, actual_metrics = target
    rows = []
    if reference:
        reference_objects, reference_metrics = reference
        for name in OBJECTS:
            old,new = reference_objects[name],actual_objects[name]
            rows.append(dict(object=name, original_rows=old["rows"], rebuilt_rows=new["rows"],
                             same_contents=old==new))
    else:
        reference_metrics = EXPECTED
        for name,new in actual_objects.items():
            rows.append(dict(object=name,rebuilt_rows=new["rows"]))
    pd.DataFrame(rows).to_csv(run/"warehouse_comparison.csv",index=False)
    metrics = []
    for name, value in reference_metrics.items():
        observed=actual_metrics.get(name)
        match = observed is not None and value is not None and Decimal(str(observed))==Decimal(str(value)) or observed is None and value is None
        metrics.append(dict(metric=name,expected=value,rebuilt=observed,match=match))
        print(f"{'PASS' if match else 'CHECK'} {name}: {observed} (expected {value})")
    pd.DataFrame(metrics).to_csv(run/"kpi_comparison.csv",index=False)
    (run/"rebuilt_snapshot.json").write_text(json.dumps(target,default=str,indent=2),encoding="utf-8")
    if reference:
        print("Exact content matches:",sum(r['same_contents'] for r in rows),"/",len(rows))
        for r in rows:
            if not r["same_contents"]: print("CHECK object:",r["object"])
    return all(m["match"] for m in metrics) and (not reference or all(r["same_contents"] for r in rows))

def main():
    load_dotenv(ROOT/".env")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--target-db",default="olist_warehouse_rebuild")
    p.add_argument("--no-reference",action="store_true",help="For a fresh installation without an original database: compare KPIs with the recorded Olist snapshot")
    p.add_argument("--raw",type=Path,default=ROOT/"data"/"raw")
    args=p.parse_args()
    source=os.getenv("DB_NAME","olist_warehouse")
    if not re.fullmatch(r"olist_warehouse_rebuild(?:_[a-z0-9]+)?",args.target_db):
        p.error("Choose a new database named olist_warehouse_rebuild or olist_warehouse_rebuild_SUFFIX (lowercase letters/digits).")
    if args.target_db==source:
        p.error("Target must be separate from DB_NAME.")
    run=ROOT/"data"/"pipeline_runs"/datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    print("Output:",run,flush=True)
    try:
        load_processed(args.raw,run)
    except Exception as exc:
        print("Cleaning failed:",type(exc).__name__,str(exc))
        return 1
    user=input("PostgreSQL ETL username [postgres]: ").strip() or "postgres"
    password=getpass("PostgreSQL password: ")
    base=URL.create("postgresql+psycopg2",username=user,password=password,
                    host=os.getenv("DB_HOST","localhost"),port=int(os.getenv("DB_PORT","5432")),database="postgres")
    admin=create_engine(base,isolation_level="AUTOCOMMIT")
    target=reference_engine=None
    created=False
    try:
        with admin.connect() as conn:
            if conn.execute(text("SELECT 1 FROM pg_database WHERE datname=:n"),{"n":args.target_db}).scalar():
                print("Target already exists. Nothing overwritten. Use a new --target-db suffix.")
                return 1
        reference=None
        if not args.no_reference:
            reference_engine=create_engine(base.set(database=source))
            print("Reading original reference (read-only)...",flush=True)
            reference=inspect_database(reference_engine)
        with admin.connect() as conn:
            conn.exec_driver_sql(f'CREATE DATABASE "{args.target_db}"')
            created=True
        target=create_engine(base.set(database=args.target_db))
        with target.begin() as conn:
            conn.exec_driver_sql((ROOT/"sql"/"staging.sql").read_text(encoding="utf-8"))
            load_staging(conn,run)
            conn.exec_driver_sql((ROOT/"sql"/"warehouse.sql").read_text(encoding="utf-8"))
            conn.exec_driver_sql((ROOT/"sql"/"semantic.sql").read_text(encoding="utf-8"))
            print("Created dimensions, facts and views.",flush=True)
        matched=compare(reference,inspect_database(target),run)
        print("New database:",args.target_db)
        print("Reports:",run)
        print("Verification:", "PASS" if matched else "CHECK differences before switching the dashboard.")
        return int(not matched)
    except Exception as exc:
        print("Rebuild failed:",type(exc).__name__)
        if getattr(exc,"orig",None) is not None:
            diag=getattr(exc.orig,"diag",None)
            if diag and getattr(diag,"message_primary",None):
                # Avoid displaying credentials/connection URLs and arbitrary row data.
                print("PostgreSQL SQLSTATE:",getattr(exc.orig,"pgcode",None))
        if created: print("New database may remain empty or partially verified. Original database unchanged. Use a fresh suffix to retry.")
        else: print("Original database unchanged; target was not created.")
        return 1
    finally:
        for engine in (admin,target,reference_engine):
            if engine is not None:engine.dispose()

if __name__=="__main__":
    raise SystemExit(main())
