# Olist Warehouse Rebuild

This is the second part of the ETL upgrade. Part 1 must already be installed. Extract the ZIP into the project root. It contains a new runner and fills the three previously empty SQL files. If you have since written SQL in them, back those files up first. It does not change app.py, the AI agent, .env or the existing cleaning modules.

Run from the activated virtual environment:

    python rebuild_warehouse.py

This performs cleaning, creates a new PostgreSQL database named olist_warehouse_rebuild, loads the nine staging tables using PostgreSQL COPY, creates and populates the four dimensions and three facts, and creates all five semantic views. Log in with the PostgreSQL ETL account (typically postgres), not analytics_reader. The password is entered locally at the hidden prompt and is not saved by this script. The PostgreSQL account must have permission to create a database.

The existing database (DB_NAME or olist_warehouse) is only queried in a read-only transaction. The new database is separate; there is no switch of the application connection. If the target already exists, the runner refuses to replace it. For another run choose a new unused name, for example:

    python rebuild_warehouse.py --target-db olist_warehouse_rebuild_v2

The run writes quality_report.csv, dataset_summary.csv, warehouse_comparison.csv, kpi_comparison.csv and rebuilt_snapshot.json under data/pipeline_runs/<timestamp>.

## Verification

The five semantic view definitions, staging definitions, warehouse table definitions and primary/foreign key constraints came from your schema export. PostgreSQL schema-only exports omit historical population SQL. The warehouse INSERT statements are reconstructed from the existing structures and cleaning rules. Assumptions include calendar-day delivery duration, dates valid from purchase onward for delivered orders, on-time comparison at date granularity, unknown category fallback for untranslated products, and Sunday=0 day-of-week numbering. These choices are subject to comparison against the live original.

The runner compares row counts and sorted row-content MD5 fingerprints for all 21 objects, plus the 12 business KPIs. A content mismatch can also reflect formatting or representation (e.g. day names or numeric scale), and should be investigated before switching. Fingerprint comparison gives strong practical evidence on this static snapshot, not a mathematical proof of equality.

The SQL ran successfully with synthetic fixtures in a PostgreSQL-compatible engine. The real-data pipeline and Python COPY connection still require local verification.

For a fresh installation without the original database, use --no-reference. This builds the new database and compares the KPIs against the recorded Olist dataset values. It doesn't compare full table contents in that mode.

If a build fails after the database is created, a separate empty or unverified database can remain. No automatic deletion is performed. Use a new target suffix after fixing the issue.

Please do not change DB_NAME to the new database until differences have been reviewed. The schema dump intentionally excluded ownership and privileges, so the analytics_reader grants must be configured on the new database before any future dashboard switch. The existing application remains connected to its original database.

If any dependencies are missing, install from requirements-etl.txt supplied in Part 1.
