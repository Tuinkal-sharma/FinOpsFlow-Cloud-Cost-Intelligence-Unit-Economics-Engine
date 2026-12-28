# FinOpsFlow: Cloud Cost Intelligence & Unit Economics Engine

FinOpsFlow combines AWS and Azure billing data into one schema and links it with user activity,
to answer: **how much does it cost to serve one premium user per day?**

## Problem
Each cloud provider uses its own billing format, so total spend and cost per customer are hard to compare.

## Architecture
```mermaid
flowchart LR
  A[AWS billing] --> C[FOCUS normalization]
  B[Azure billing] --> C
  C --> D[(DuckDB)]
  U[Daily active users] --> E[dbt models]
  D --> E
  E --> F[Dashboard]
  E --> G[Anomaly detection]
```

## Tech stack
Python, DuckDB, dbt, Apache Superset, scikit-learn (Isolation Forest)

## Dataset
All data is **synthetic**, created by `generate_data.py` (90 days, July to September 2026).

| File | Contents |
|---|---|
| `aws_cur.parquet` | AWS Cost and Usage Report style rows |
| `azure_billing.parquet` | Azure cost export style rows |
| `daily_active_users.parquet` | Active users and API calls per plan per day |

One AWS EC2 resource has a deliberate cost spike in the last 14 days, to test anomaly detection.

## How to run
```bash
pip install -r requirements.txt
python generate_data.py --rows 1000000
python normalize.py
```

The output uses a subset of FOCUS 1.0 columns.

## Progress
- [ ] Week 1: billing ingestion and DuckDB setup
- [ ] Week 2: FOCUS normalization and dbt models
- [ ] Mid review: schema audit and 10 million row speed test
- [ ] Week 3: unit economics and dashboard
- [ ] Week 4: anomaly detection, webhook and Sankey diagram

## Author
Tuinkal Sharma ([GitHub](https://github.com/Tuinkal-sharma))
