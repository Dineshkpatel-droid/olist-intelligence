import sqlglot
import yaml

from pathlib import Path
from sqlglot import exp
from sqlglot.optimizer.scope import traverse_scope


BASE_DIR = Path(__file__).resolve().parent.parent

MODEL_PATH = BASE_DIR / "semantic" / "semantic_model.yaml"

with open(MODEL_PATH, encoding="utf-8") as file:
    semantic_model = yaml.safe_load(file)


ALLOWED_TABLES = {
    view["table"].lower()
    for view in semantic_model["views"].values()
}

ALLOWED_FUNCTIONS = {
    "SUM", "COUNT", "AVG", "MIN", "MAX",
    "ROUND", "COALESCE", "NULLIF", "ABS",
    "CAST", "TRY_CAST", "EXTRACT",
    "DATE_TRUNC", "TIMESTAMP_TRUNC",
    "LOWER", "UPPER", "LENGTH",
    "CASE", "IF", "ROW_NUMBER", "RANK",
    "DENSE_RANK", "LAG", "LEAD",
    "CEIL", "FLOOR", "TRIM",
    "TO_CHAR", "TIME_TO_STR"
}


def validate_sql(sql):

    if not sql or not sql.strip():
        raise ValueError("Empty SQL query.")

    statements = sqlglot.parse(sql, read="postgres")

    if len(statements) != 1:
        raise ValueError("Only one SQL statement is allowed.")

    query = statements[0]

    if not isinstance(query, exp.Select):
        raise ValueError("Only SELECT queries are allowed.")

    forbidden = {
        "Insert", "Update", "Delete", "Drop",
        "Create", "Alter", "TruncateTable",
        "Command", "Merge", "Grant", "Revoke",
        "Into", "Lock", "Copy", "Transaction",
        "Set", "Execute"
    }

    for node in query.walk():

        if type(node).__name__ in forbidden:
            raise ValueError(
                f"Forbidden operation: {type(node).__name__}"
            )

        if isinstance(node, exp.Func) and not isinstance(node, (exp.And, exp.Or)):

            if isinstance(node, exp.Anonymous):
                function_name = node.name.upper()
            else:
                function_name = node.sql_name().upper()

            if function_name not in ALLOWED_FUNCTIONS:
                raise ValueError(
                    f"Function not allowed: {function_name}"
                )

    # Validate physical tables, including tables inside CTEs
    physical_tables = set()

    for scope in traverse_scope(query):

        for source in scope.sources.values():

            if isinstance(source, exp.Table):

                if source.catalog:
                    raise ValueError(
                        "Database-qualified tables are not allowed."
                    )

                table_name = (
                    f"{source.db}.{source.name}".lower()
                )

                if table_name not in ALLOWED_TABLES:
                    raise ValueError(
                        f"Unauthorized table: {table_name}"
                    )

                physical_tables.add(table_name)

    if not physical_tables:
        raise ValueError(
            "Query must use an approved semantic view."
        )

    # Restrict the maximum number of returned rows
    safe_sql = query.sql(dialect="postgres")

    return f"""
        SELECT *
        FROM ({safe_sql}) AS validated_result
        LIMIT 1000
    """