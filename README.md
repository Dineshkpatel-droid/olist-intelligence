# Olist Intelligence

### AI-powered self-service business intelligence

Olist Intelligence turns questions written in everyday language into PostgreSQL queries and interactive dashboards. It combines a reproducible data warehouse, a governed semantic layer, and a Gemini-powered Text-to-SQL agent to give business users access to consistent e-commerce metrics.

This is an end-to-end data analytics portfolio project using historical Brazilian e-commerce data.

## Highlights

| Verified result | Value |
|---|---:|
| Source datasets | 9 |
| Source orders | 99,441 |
| Cleaned staging rows | 1,289,091 |
| Data warehouse | 4 dimensions + 3 facts |
| Semantic layer | 5 views, 12 metric definitions |
| Warehouse rebuild verification | 21/21 matching object checks |
| Business KPI verification | 12/12 matching KPIs |

## Application Screenshots

### Executive Dashboard
![Executive Dashboard](docs/dashboard.png)

### Finance Dashboard
![Finance Dashboard](docs/finance.png)

### AI-Powered Text-to-SQL
![Business Question](docs/text-to-sql1.png)

### Interactive Analysis Results
![Analysis Results](docs/text-to-sql2.png)

### AI-Generated SQL
![Generated SQL](docs/generated-sql.png)

### Personalized Dashboard
![Personalized Dashboard](docs/my-dashboard.png)


## The business problem

Business managers often need answers about sales, customers, payment methods, deliveries and satisfaction without relying on a separate SQL query from an analyst for every question. The same metrics should have consistent definitions across different dashboards.

The project provides:

- Role-specific dashboards for executive, sales, finance, operations, customer support and marketplace teams.
- Natural-language querying with generated SQL, tabular results and interactive charts.
- A shared semantic YAML model and SQL views that define approved business metrics.
- Date and geography filters, local dashboard personalization, pinned analyses and CSV downloads.
- Optional AI-generated interpretations of a limited preview of aggregate query results.
- A reproducible ETL workflow, data-quality reports and database verification.

The selected role changes the dashboard presentation. It does not implement user authentication or role-level data access.

## Architecture

```mermaid
flowchart TD
    A["9 Olist CSV files"] --> B["Python / Pandas ETL"]
    B --> C["Data quality checks"]
    C --> D["PostgreSQL staging · 9 tables"]
    D --> E["Star schema · 4 dimensions / 3 facts"]
    E --> F["Semantic SQL views + YAML"]
    F --> G["Role-specific dashboards"]
    H["Business question"] --> I["Gemini Text-to-SQL"]
    F -. "Metric definitions" .-> I
    I --> J["SQLGlot validation"]
    J --> K["Read-only PostgreSQL execution"]
    F --> K
    K --> L["Results, charts and insights"]
    G --> M["Streamlit + Plotly"]
    L --> M
```

## Dataset

[Olist Brazilian E-Commerce Public Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)

Download the original nine CSV files and put them in `data/raw/`. Raw and processed datasets are intentionally excluded from this repository. Use the original dataset according to its published terms.

| Dataset | Raw rows | Cleaned rows |
|---|---:|---:|
| Customers | 99,441 | 99,441 |
| Geolocation | 1,000,163 | 738,332 |
| Orders | 99,441 | 99,441 |
| Order items | 112,650 | 112,650 |
| Payments | 103,886 | 103,886 |
| Reviews | 99,224 | 99,224 |
| Products | 32,951 | 32,951 |
| Sellers | 3,095 | 3,095 |
| Category translations | 71 | 71 |
| **Total** | **1,550,922** | **1,289,091** |

## Data engineering and modelling

The ETL pipeline removes exact duplicate geolocation records, standardizes product attribute names, flags missing delivery timestamps and date-order anomalies, preserves optional missing data, fills unknown product categories and checks keys and table relationships.

| Warehouse object | Grain | Rows |
|---|---|---:|
| dim_customer | One per customer ID | 99,441 |
| dim_product | One per product | 32,951 |
| dim_seller | One per seller | 3,095 |
| dim_date | One per calendar date | 774 |
| fact_orders | One per order | 99,441 |
| fact_order_items | One per order item | 112,650 |
| fact_payments | One per recorded payment | 103,886 |

Different fact grains are kept separate to avoid multiplying sales, payments or review values.

### Semantic layer

| View | Purpose |
|---|---|
| `semantic.sales` | Delivered merchandise sales and freight at item grain |
| `semantic.orders` | Order activity and delivery performance at order grain |
| `semantic.payments` | Recorded payment transactions |
| `semantic.reviews` | Valid review scores and delivery context |
| `semantic.business_kpis` | Unfiltered aggregate business metrics |

The YAML model documents dimensions, measures, metric expressions and query rules. The agent generates SQL from the approved semantic layer. SQLGlot validation and a read-only database account provide additional safeguards. AI-generated SQL and insights should still be reviewed for analytical correctness.

## Business results

All values refer to the historical Olist snapshot. Money is in Brazilian reais (BRL).

| Metric | Value |
|---|---:|
| Delivered merchandise sales (excluding freight) | R$13,221,498.11 |
| Delivered freight charges | R$2,198,275.64 |
| Delivered items sold | 110,197 |
| Total orders | 99,441 |
| Delivered orders | 96,478 |
| Canceled orders | 625 |
| Distinct customers | 96,096 |
| Average valid delivery time | 12.50 days |
| Cancellation rate | 0.63% |
| On-time rate among classified deliveries | 93.23% |
| Mean valid review score | 4.09/5 |
| Average delivered order value | R$137.04 |

### Example business questions

- Which five product categories generate the most merchandise sales?
- Which customer states have the highest sales?
- How did monthly delivered sales change during 2017?
- What is the cancellation rate?
- Which payment method has the highest recorded payment value?
- What is the average delivery duration for each state?

## Verification and performance

### Reproducible pipeline

The full rebuild was run locally from the original CSV files. All 21 staging tables, warehouse tables and semantic views matched the original database's row counts and sorted row-content fingerprints. All 12 business KPIs matched exactly. Intermediate quality and comparison reports are generated locally.

### Text-to-SQL testing

Twenty questions were tested against known reference results. One full run matched 18/20; the other two returned API server errors. Both questions produced matching answers across the initial quick run and targeted retries. All 20 questions were answered correctly at least once, with intermittent API errors observed. This is a small evaluation set and does not establish general accuracy.

### PostgreSQL benchmarking

Seven representative queries were benchmarked on a separate verified rebuild database, using median PostgreSQL execution times from three measured executions.

| Query | Before indexing | After indexing | Runtime change |
|---|---:|---:|---:|
| Overall KPIs | 1,583.48 ms | 1,566.10 ms | -1.10% |
| Monthly sales | 342.69 ms | 334.85 ms | -2.29% |
| November 2017 sales | 320.34 ms | 319.64 ms | -0.22% |
| State/category sales | 350.53 ms | 346.36 ms | -1.19% |
| Delivery by state | 110.34 ms | 85.76 ms | **-22.28%** |
| Payment mix | 183.99 ms | 184.86 ms | +0.47% |
| Reviews by state | 185.68 ms | 183.76 ms | -1.04% |

Most changes were small. The largest observed reduction was 22.28% for the delivery-by-state query. These are local benchmark results for the candidate index set, not a claim of application-wide speedup. The original dashboard database was not modified. A materialized KPI view was also explored separately; no measured cache timing is reported here.

## Technology stack

| Layer | Technology |
|---|---|
| ETL and verification | Python, Pandas |
| Database | PostgreSQL, SQLAlchemy, psycopg2 |
| Modelling | Star schema, SQL views, YAML |
| AI | Google Gemini API |
| SQL validation | SQLGlot |
| Application | Streamlit, Plotly |
| Version control | Git, GitHub |

## Project structure

```text
.
├── app.py                     # Streamlit frontend
├── src/
│   ├── ai_agent.py
│   ├── database.py
│   ├── sql_validator.py
│   ├── etl.py
│   ├── data_quality.py
│   └── load_warehouse.py
├── semantic/
│   └── semantic_model.yaml
├── sql/
│   ├── staging.sql
│   ├── warehouse.sql
│   └── semantic.sql
├── run_pipeline.py
├── rebuild_warehouse.py
├── check_olist.py
├── compare_rebuild.py
├── benchmark_warehouse.py
├── requirements.txt
├── .env.example
└── README.md
```

The original exploratory notebooks and data are local working files. Add sanitized notebook copies separately if you wish to publish them.

## Local setup

The project was developed on Windows with Python 3.14.6 and PostgreSQL 18. Use a supported Python environment for your installed dependencies.

### 1. Install dependencies

From the project folder:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### 2. Configure credentials and download the data

Copy `.env.example` to `.env`. Set the Gemini API key, model and database connection values. Never commit real credentials. Place the nine Olist CSVs in `data/raw/`.

### 3. Rebuild the data warehouse

For a new local installation with PostgreSQL running:

```powershell
python rebuild_warehouse.py --no-reference
```

The runner creates `olist_warehouse_rebuild` and prompts for a PostgreSQL account with database-creation permission. It refuses to overwrite an existing target. With an existing original warehouse, omit `--no-reference` to compare its contents against the rebuild. See `WAREHOUSE_REBUILD_GUIDE.md` for details.

Create or reuse a restricted login such as `analytics_reader` in PostgreSQL. In pgAdmin, as an administrative user connected to the new database, grant only the access required by the application:

```sql
GRANT CONNECT ON DATABASE olist_warehouse_rebuild TO analytics_reader;
GRANT USAGE ON SCHEMA semantic TO analytics_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA semantic TO analytics_reader;
```

Set a strong password for the reader using your local database administration interface. Ensure it cannot modify application data and is not a superuser or table owner. Configure `.env` to use the reader and the verified database name. The ETL administrator credentials are entered separately when rebuilding.

### 4. Launch the application

```powershell
python -m streamlit run app.py
```

### 5. Optional tests

```powershell
python check_olist.py
python check_olist.py --quick
python check_olist.py --full
```

The first command is offline. Quick and full tests use your Gemini API quota and the configured database. For an index experiment on a separate rebuild:

```powershell
python benchmark_warehouse.py --database olist_warehouse_rebuild_v2 --apply
```

The benchmark refuses to apply candidate indexes to the configured original database. Use a separate rebuilt database that does not already have the candidate indexes installed.

## Limitations and future work

- The source is historical and has no payroll, employee, inventory or product-cost data.
- Role selection personalizes the dashboard; it is not access control.
- Local saved dashboards are not isolated multi-user accounts.
- Gemini can return incorrect SQL or temporary API errors, and live requests may be subject to provider limits.
- Cloud deployment requires a PostgreSQL database reachable from the hosting environment and secure secret management.

**Project status:** working local application and verified warehouse rebuild. Cloud deployment is a separate step.
