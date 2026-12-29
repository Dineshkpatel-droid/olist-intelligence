"""Benchmark representative Olist queries before and after optional test indexes."""
import argparse
import json
import os
import statistics
from datetime import datetime
from getpass import getpass
from pathlib import Path

from dotenv import load_dotenv
import pandas as pd
from sqlalchemy import create_engine, URL, text

ROOT = Path(__file__).resolve().parent
QUERIES = {
    "overall_kpis": "SELECT * FROM semantic.business_kpis",
    "monthly_sales": """SELECT year, month, SUM(sales_amount) FROM semantic.sales
        GROUP BY year, month ORDER BY year, month""",
    "sales_2017_november": """SELECT product_category, SUM(sales_amount) FROM semantic.sales
        WHERE date_id >= DATE '2017-11-01' AND date_id < DATE '2017-12-01'
        GROUP BY product_category ORDER BY SUM(sales_amount) DESC LIMIT 10""",
    "state_category_sales": """SELECT product_category, SUM(sales_amount) FROM semantic.sales
        WHERE customer_state = 'SP' AND year = 2017
        GROUP BY product_category ORDER BY SUM(sales_amount) DESC LIMIT 10""",
    "delivery_by_state": """SELECT customer_state, AVG(delivery_days), COUNT(*) FROM semantic.orders
        WHERE date_id >= DATE '2018-01-01' AND date_id < DATE '2018-02-01'
        AND is_delivered = 1 GROUP BY customer_state""",
    "payment_mix": """SELECT payment_type, SUM(payment_value) FROM semantic.payments
        WHERE date_id >= DATE '2017-11-01' AND date_id < DATE '2017-12-01'
        GROUP BY payment_type""",
    "review_by_state": """SELECT customer_state, AVG(review_score) FROM semantic.reviews
        WHERE date_id >= DATE '2018-01-01' AND date_id < DATE '2018-02-01'
        GROUP BY customer_state""",
}
INDEXES = {
    "olist_idx_orders_date": "warehouse.fact_orders (date_id)",
    "olist_idx_sales_date": "warehouse.fact_order_items (date_id) WHERE order_status = 'delivered'",
    "olist_idx_payments_date": "warehouse.fact_payments (date_id)",
    "olist_idx_customer_state": "warehouse.dim_customer (customer_state)",
    "olist_idx_sales_customer": "warehouse.fact_order_items (customer_id) WHERE order_status = 'delivered'",
    "olist_idx_reviews_order": "staging.order_reviews (order_id)",
}
TABLES = ["warehouse.fact_orders", "warehouse.fact_order_items",
          "warehouse.fact_payments", "warehouse.dim_customer", "staging.order_reviews"]

def explain(conn, sql):
    result = conn.execute(text("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + sql)).scalar_one()
    doc = json.loads(result) if isinstance(result,str) else result
    return doc[0]

def measure(engine, phase, folder, repeats):
    rows = []
    with engine.begin() as conn:
        conn.exec_driver_sql("SET TRANSACTION READ ONLY")
        conn.exec_driver_sql("SET LOCAL statement_timeout = '120s'")
        for name, sql in QUERIES.items():
            explain(conn,sql)  # warm up, excluded from measurements
            timings = []
            plan = None
            for _ in range(repeats):
                plan = explain(conn,sql)
                timings.append(float(plan["Execution Time"]))
            elapsed = statistics.median(timings)
            rows.append(dict(query=name,phase=phase,median_ms=elapsed,
                             samples_ms=",".join(str(t) for t in timings),
                             shared_hit_blocks=plan["Plan"].get("Shared Hit Blocks",0),
                             shared_read_blocks=plan["Plan"].get("Shared Read Blocks",0)))
            (folder/f"{phase}_{name}.json").write_text(json.dumps(plan,indent=2,default=str),encoding="utf-8")
            print(f"{phase:>6} | {name:<24} | {elapsed:10.2f} ms",flush=True)
    return pd.DataFrame(rows)

def main():
    load_dotenv(ROOT/".env")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--database",default="olist_warehouse_rebuild_v2")
    p.add_argument("--apply",action="store_true",help="Create candidate indexes in the rebuild database")
    p.add_argument("--repeats",type=int,default=3,choices=range(1,11))
    args=p.parse_args()
    if args.apply and (not args.database.startswith("olist_warehouse_rebuild") or args.database==os.getenv("DB_NAME","olist_warehouse")):
        p.error("Index creation is restricted to a separate rebuild database.")
    user=input("PostgreSQL username [postgres]: ").strip() or "postgres"
    password=getpass("PostgreSQL password: ")
    engine=create_engine(URL.create("postgresql+psycopg2",username=user,password=password,
        host=os.getenv("DB_HOST","localhost"),port=int(os.getenv("DB_PORT","5432")),database=args.database))
    folder=ROOT/"data"/"performance_runs"/datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    folder.mkdir(parents=True,exist_ok=False)
    print("Database:",args.database)
    print("Output:",folder)
    try:
        if args.apply:
            with engine.begin() as conn:
                # Keep statistics fresh before both phases. Refuse a misleading second before/after run.
                for name in INDEXES:
                    if conn.execute(text("SELECT 1 FROM pg_indexes WHERE indexname=:n"),{"n":name}).scalar():
                        raise RuntimeError("Candidate index already exists: "+name+". Use read-only mode instead.")
                for table in TABLES:
                    conn.exec_driver_sql("ANALYZE "+table)
        before=measure(engine,"before",folder,args.repeats)
        before.to_csv(folder/"baseline.csv",index=False)
        if not args.apply:
            print("Read-only baseline complete.")
            return 0
        with engine.begin() as conn:
            conn.exec_driver_sql("SET LOCAL lock_timeout = '10s'")
            conn.exec_driver_sql("SET LOCAL statement_timeout = '120s'")
            for name,definition in INDEXES.items():
                conn.exec_driver_sql(f"CREATE INDEX {name} ON {definition}")
            for table in TABLES:
                conn.exec_driver_sql("ANALYZE "+table)
            sizes=conn.execute(text("""SELECT schemaname,tablename,indexname,
                    pg_relation_size((quote_ident(schemaname)||'.'||quote_ident(indexname))::regclass) AS bytes
                FROM pg_indexes WHERE indexname LIKE 'olist_idx_%' ORDER BY indexname""")).mappings().all()
            pd.DataFrame(sizes).to_csv(folder/"index_sizes.csv",index=False)
        after=measure(engine,"after",folder,args.repeats)
        after.to_csv(folder/"after.csv",index=False)
        result=before[["query","median_ms"]].merge(after[["query","median_ms"]],on="query",suffixes=("_before","_after"))
        result["change_percent"]=(100*(result.median_ms_after-result.median_ms_before)/result.median_ms_before.replace(0,float("nan"))).round(2)
        result.to_csv(folder/"performance_comparison.csv",index=False)
        print("\nNegative change_percent means faster; positive means slower.")
        print(result.to_string(index=False))
        print("\nReports:",folder)
        print("Indexes are candidates; keep only those justified by measurements. Original warehouse unchanged.")
        return 0
    except Exception as exc:
        print("Benchmark failed:",type(exc).__name__)
        if isinstance(exc,RuntimeError):
            print(str(exc))
        print("Check the report folder. If the index transaction committed, candidate indexes remain in the test database.")
        return 1
    finally:
        engine.dispose()

if __name__=="__main__":
    raise SystemExit(main())
