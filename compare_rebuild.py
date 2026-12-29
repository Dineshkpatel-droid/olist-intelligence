"""Read-only diagnosis of the three Olist rebuild differences."""
from datetime import datetime
from getpass import getpass
from pathlib import Path
import os
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, text

ROOT = Path(__file__).resolve().parent
OBJECTS = {
    "warehouse.dim_date": ["date_id"],
    "warehouse.dim_product": ["product_id"],
    "semantic.sales": ["order_id", "order_item_id"],
}

def quote(identifier):
    return '"' + identifier.replace('"', '""') + '"'

def read(engine, name, keys):
    schema, relation = name.split(".")
    with engine.begin() as conn:
        conn.exec_driver_sql("SET TRANSACTION READ ONLY")
        conn.exec_driver_sql("SET LOCAL DateStyle = 'ISO, YMD'")
        conn.exec_driver_sql("SET LOCAL statement_timeout = '120s'")
        columns = conn.execute(text("""
            SELECT column_name FROM information_schema.columns
            WHERE table_schema = :s AND table_name = :t
            ORDER BY ordinal_position
        """), {"s": schema, "t": relation}).scalars().all()
        if not columns or not all(key in columns for key in keys):
            raise ValueError("Missing object or key in " + name)
        fields = ", ".join(f"{quote(c)}::text AS {quote(c)}" for c in columns)
        frame = pd.read_sql(text(f"SELECT {fields} FROM {quote(schema)}.{quote(relation)}"), conn)
        if frame[keys].isna().any().any() or frame.duplicated(keys).any():
            raise ValueError("Missing or duplicate comparison keys in " + name)
        return frame.set_index(keys)

def main():
    load_dotenv(ROOT / ".env")
    user = input("PostgreSQL username [postgres]: ").strip() or "postgres"
    password = getpass("PostgreSQL password: ")
    database = os.getenv("DB_NAME", "olist_warehouse")
    new_db = input("Rebuilt database [olist_warehouse_rebuild]: ").strip() or "olist_warehouse_rebuild"
    if new_db == database:
        raise SystemExit("Choose two different databases.")
    base = URL.create("postgresql+psycopg2", username=user, password=password,
        host=os.getenv("DB_HOST","localhost"), port=int(os.getenv("DB_PORT","5432")), database=database)
    a, b = create_engine(base), create_engine(base.set(database=new_db))
    report = []
    try:
        for name, keys in OBJECTS.items():
            print("\n" + name, flush=True)
            old = read(a, name, keys)
            new = read(b, name, keys)
            common = old.index.intersection(new.index)
            old_only = len(old.index.difference(new.index))
            new_only = len(new.index.difference(old.index))
            print(f"Original rows: {len(old):,} | Rebuilt rows: {len(new):,} | Original-only: {old_only} | Rebuild-only: {new_only}")
            report.append(dict(object=name,column="__keys__",different_rows=old_only+new_only,
                              original=str(old_only),rebuilt=str(new_only),pair_count=None))
            if set(old.columns) != set(new.columns):
                print("Column names differ")
                report.append(dict(object=name,column="__columns__",different_rows=None,
                                  original=str(old.columns.tolist()),rebuilt=str(new.columns.tolist()),pair_count=None))
            for col in old.columns.intersection(new.columns):
                before, after = old.loc[common,col], new.loc[common,col]
                same = (before.eq(after).fillna(False)) | (before.isna() & after.isna())
                count = int((~same).sum())
                if not count:
                    continue
                print(f"  {col}: {count:,} mismatched rows")
                pairs = pd.DataFrame({"original":before[~same].astype("string").fillna("<NULL>"),
                                      "rebuilt":after[~same].astype("string").fillna("<NULL>")})
                counts = pairs.value_counts().head(12)
                # Pair frequencies explain mapping/format differences, without including row identifiers.
                for (before_val,after_val),freq in counts.items():
                    print(f"    {before_val!r} -> {after_val!r}: {freq:,}")
                    report.append(dict(object=name,column=col,different_rows=count,
                        original=before_val,rebuilt=after_val,pair_count=int(freq)))
            del old,new
    except Exception as exc:
        print("Comparison failed:",type(exc).__name__)
        return 1
    finally:
        a.dispose()
        b.dispose()
    output=ROOT/("rebuild_differences_"+datetime.now().strftime("%Y%m%d_%H%M%S")+".csv")
    pd.DataFrame(report).to_csv(output,index=False,encoding="utf-8-sig")
    print("\nReport:", output)
    print("Comparison completed in read-only mode.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
