# Olist ETL automation — part 1

Merge these new files into the project folder. Keep your existing notebooks, app, src modules and SQL files. No existing project file needs replacement.

Run from the active virtual environment in PowerShell:

    python run_pipeline.py

This reads the nine original CSVs, applies the notebook transformations, checks primary keys, relationships and review scores, and writes a new timestamped folder under data/pipeline_runs. Each run contains the nine processed CSVs, quality_report.csv and dataset_summary.csv. Original raw and processed data remain unchanged.

The missing dates and date-order issues are recorded as diagnostic flags. Missing optional review text and product attributes are retained. Review IDs are not assumed unique. A violation of a mandatory check stops the run and writes the quality report first.

Optional PostgreSQL staging test (only after the cleaning run succeeds):

    python run_pipeline.py --load-staging

This repeats cleaning and creates a new timestamped staging_etl_* schema, using one database transaction. It prompts for the ETL account and password; the app's read-only user cannot create tables. The staging schema is separate from the live staging, warehouse and semantic schemas. To avoid repeated large copies, only run this once until the next stage. Existing objects remain intact.

If you are missing dependencies:

    python -m pip install -r requirements-etl.txt

## Missing SQL definitions

The uploaded staging.sql, warehouse.sql and semantic.sql were empty. The source notebook contains staging loads, but does not contain warehouse dimension/fact population or semantic view definitions. Export the current schema to let us reproduce existing objects accurately.

In PowerShell, from the project root:

    & "C:\Program Files\PostgreSQL\18\bin\pg_dump.exe" -h localhost -p 5432 -U postgres -d olist_warehouse --schema-only --no-owner --no-privileges --schema=staging --schema=warehouse --schema=semantic --file=warehouse_schema.sql

This exports definitions only, not data or role passwords. Enter the database password locally if prompted. If your PostgreSQL installation is in a different location, adjust the executable path. Upload warehouse_schema.sql after inspecting it for any secrets. If you saved the original SQL queries that populated fact and dimension tables (for example through pgAdmin query history), those are particularly useful too. A schema dump does not preserve historical INSERT or CREATE TABLE AS SELECT queries, so the warehouse load logic may still need to be recovered or reconstructed and validated.

Do not run the schema dump against the live warehouse; it is an export for inspection. No full rebuild is included yet.
