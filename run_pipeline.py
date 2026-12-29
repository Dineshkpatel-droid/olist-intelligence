"""Automate the existing Olist cleaning and test staging steps."""
import argparse
from pathlib import Path
from datetime import datetime
import os
from dotenv import load_dotenv
from src.etl import load_processed
from src.load_warehouse import load_test_staging

def main():
    root = Path(__file__).resolve().parent
    load_dotenv(root / ".env")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--load-staging", action="store_true", help="Also load a separate test staging schema in PostgreSQL")
    parser.add_argument("--raw", type=Path, default=root / "data" / "raw")
    args = parser.parse_args()
    output = root / "data" / "pipeline_runs" / datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    print("Run output:", output)
    processed = load_processed(args.raw, output)
    print("Quality checks passed; diagnostic flags are reported separately.")
    if args.load_staging:
        try:
            schema = load_test_staging(processed, os.getenv("DB_HOST","localhost"),
                         int(os.getenv("DB_PORT","5432")), os.getenv("DB_NAME","olist_warehouse"))
        except Exception as exc:
            print("Database staging failed:", type(exc).__name__)
            print("Existing warehouse and processed CSV files were not replaced. Verify your database connection and privileges.")
            return 1
        (output / "staging_schema.txt").write_text(schema, encoding="utf-8")
    print("Finished. Warehouse and semantic views were not rebuilt.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
