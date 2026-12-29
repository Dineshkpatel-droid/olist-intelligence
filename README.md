# Olist Intelligence

**AI-powered self-service business intelligence**

An end-to-end data analytics portfolio project using historical Brazilian e-commerce data. Business users can ask questions in everyday language, generate validated SQL and build personalized dashboards using a shared semantic layer.

[**Launch live application**](https://dineshkpatel-droid-olist-intelligence-app-xq8tbs.streamlit.app/) · [Technical documentation](TECHNICAL_DETAILS.md)

## Application gallery

Click any screenshot to view it at full size.

<table>
  <tr>
    <td width="33%" align="center"><a href="docs/dashboard.png"><img src="docs/dashboard.png" alt="Executive dashboard" width="300"></a><br><b>Executive dashboard</b></td>
    <td width="33%" align="center"><a href="docs/finance.png"><img src="docs/finance.png" alt="Finance dashboard" width="300"></a><br><b>Finance dashboard</b></td>
    <td width="33%" align="center"><a href="docs/text-to-sql1.png"><img src="docs/text-to-sql1.png" alt="Ask your data" width="300"></a><br><b>Ask your data</b></td>
  </tr>
  <tr>
    <td align="center"><a href="docs/text-to-sql2.png"><img src="docs/text-to-sql2.png" alt="Analysis results" width="300"></a><br><b>Analysis results</b></td>
    <td align="center"><a href="docs/generated-sql.png"><img src="docs/generated-sql.png" alt="Generated SQL" width="300"></a><br><b>Generated SQL</b></td>
    <td align="center"><a href="docs/my-dashboard.png"><img src="docs/my-dashboard.png" alt="Personalized dashboard" width="300"></a><br><b>My dashboard</b></td>
  </tr>
</table>

## What the application does

- Six business-role dashboards with interactive date, geography and business filters.
- Gemini Text-to-SQL, SQLGlot validation and read-only PostgreSQL access.
- Interactive charts, downloadable results, saved analyses and optional AI insights.
- Reproducible ETL, star schema, governed metrics and data-quality checks.

## Project highlights

| Metric | Result |
|---|---:|
| Original CSV datasets | 9 |
| Cleaned staging records | 1,289,091 |
| Total orders | 99,441 |
| Distinct customers | 96,096 |
| Delivered merchandise sales | R$13.22M |
| Warehouse model | 4 dimensions, 3 facts |
| Semantic layer | 5 views, 12 metrics |

## Architecture

```mermaid
flowchart LR
    A[Olist CSVs] --> B[Python ETL]
    B --> C[PostgreSQL star schema]
    C --> D[Semantic views]
    E[Business question] --> F[Gemini]
    M[YAML model] --> F
    F --> G[SQLGlot]
    G --> H[Read-only execution]
    D --> H
    H --> I[Streamlit + Plotly]
    D --> I
```

**Stack:** Python, Pandas, PostgreSQL, SQLAlchemy, YAML, Gemini API, SQLGlot, Streamlit, Plotly, Neon and GitHub.

## Validation

- **21/21** warehouse object checks and **12/12** KPI checks matched the reference rebuild.
- **18/20** correct in one Text-to-SQL evaluation run; all 20 matched at least once including retries (two API errors in the full run).
- **22.28%** lower median execution time for the delivery-by-state query in a local indexing benchmark, not an application-wide speedup.

## Documentation

- [Technical details and installation](TECHNICAL_DETAILS.md)
- [ETL guide](ETL_GUIDE.md) · [Warehouse rebuild guide](WAREHOUSE_REBUILD_GUIDE.md)
- [Semantic model](semantic/semantic_model.yaml) · [Original Olist dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)

## Demo limitations

Historical data, not live business transactions. AI answers can be incorrect. Role selection is a presentation preference, not access control. Saved profiles on the deployed demo are shared, not private multi-user accounts.

**Author:** [Dinesh Patel](https://github.com/Dineshkpatel-droid)
