"""Reproduce the transformations saved in 01_data_exploration.ipynb."""
from pathlib import Path
import pandas as pd
from .data_quality import validate

NAMES = {name: f"olist_{name}_dataset" for name in (
    "customers", "geolocation", "orders", "order_items", "order_payments",
    "order_reviews", "products", "sellers")}
NAMES["product_category_name_translation"] = "product_category_name_translation"
DATES = ["order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
         "order_delivered_customer_date", "order_estimated_delivery_date"]
ZIP_COLUMNS = {f"{name}_zip_code_prefix":"string" for name in ("customer","seller","geolocation")}

def extract(raw):
    raw = Path(raw)
    files = {n: raw / (stem + ".csv") for n,stem in NAMES.items()}
    missing = [str(f) for f in files.values() if not f.is_file()]
    if missing:
        raise FileNotFoundError("Missing source files: " + ", ".join(missing))
    # Read ZIP codes as originally inferred in the notebook. Padding happens during staging.
    return {n: pd.read_csv(f) for n, f in files.items()}

def transform(tables):
    result = dict(tables)
    orders = tables["orders"].copy()
    for col in DATES:
        orders[col] = pd.to_datetime(orders[col], errors="raise")
    delivered = orders["order_status"].eq("delivered")
    flags = {"missing_approval_flag": DATES[1], "missing_carrier_flag": DATES[2],
             "missing_delivery_flag": DATES[3]}
    for flag, col in flags.items():
        orders[flag] = delivered & orders[col].isna()
    orders["missing_timestamp_flag"] = orders[list(flags)].any(axis=1)
    pairs = {"approval_before_purchase": (1,0), "carrier_before_purchase": (2,0),
             "carrier_before_approval": (2,1), "delivery_before_carrier": (3,2),
             "delivery_before_purchase": (3,0)}
    for flag, (a,b) in pairs.items():
        orders[flag+"_flag"] = orders[DATES[a]] < orders[DATES[b]]
    result["orders"] = orders
    products = tables["products"].copy()
    products["product_category_name"] = products["product_category_name"].fillna("unknown")
    result["products"] = products.rename(columns={
        "product_name_lenght": "product_name_length",
        "product_description_lenght": "product_description_length"})
    result["geolocation"] = tables["geolocation"].drop_duplicates().reset_index(drop=True)
    return result

def load_processed(raw, output):
    tables = extract(raw)
    cleaned = transform(tables)
    checks = validate(cleaned)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    pd.DataFrame(checks).to_csv(output / "quality_report.csv", index=False)
    pd.DataFrame([
        dict(dataset=n, raw_rows=len(tables[n]), processed_rows=len(d), columns=len(d.columns),
             missing_values=int(d.isna().sum().sum()), duplicate_rows=int(d.duplicated().sum()))
        for n,d in cleaned.items()]).to_csv(output / "dataset_summary.csv", index=False)
    failed = [c["check"] for c in checks if c["blocking"] and c["count"]]
    if failed:
        raise ValueError("Data quality checks failed; see quality_report.csv: " + ", ".join(failed))
    for name, data in cleaned.items():
        data.to_csv(output / (NAMES[name] + ".csv"), index=False)
        print(f"Processed {name}: {len(data):,} rows")
    return output
