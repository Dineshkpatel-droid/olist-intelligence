"""Data quality checks for the nine Olist source files."""
KEYS = {
    "orders": ["order_id"],
    "customers": ["customer_id"],
    "products": ["product_id"],
    "sellers": ["seller_id"],
    "order_items": ["order_id", "order_item_id"],
    "order_payments": ["order_id", "payment_sequential"],
    "product_category_name_translation": ["product_category_name"],
}
RELATIONSHIPS = [
    ("orders", "customer_id", "customers"),
    ("order_items", "order_id", "orders"),
    ("order_items", "product_id", "products"),
    ("order_items", "seller_id", "sellers"),
    ("order_payments", "order_id", "orders"),
    ("order_reviews", "order_id", "orders"),
]

def validate(tables):
    checks = []
    def check(name, count, blocking=True):
        checks.append(dict(check=name, count=int(count), blocking=blocking))
    for name, data in tables.items():
        check(f"{name}: empty table", int(data.empty))
    for name, keys in KEYS.items():
        data = tables[name]
        check(f"{name}: duplicate keys", data.duplicated(keys).sum())
        check(f"{name}: missing keys", data[keys].isna().any(axis=1).sum())
    for child, key, parent in RELATIONSHIPS:
        values = tables[child][key]
        check(f"{child}.{key}: unmatched {parent}", (values.isna() | ~values.isin(tables[parent][key])).sum())
    check("review scores outside 1–5 or missing", (~tables["order_reviews"]["review_score"].between(1,5)).sum())
    check("geolocation: duplicate rows after cleaning", tables["geolocation"].duplicated().sum())
    for col in tables["orders"]:
        if col.endswith("_flag"):
            check("orders: " + col, tables["orders"][col].sum(), False)
    return checks
