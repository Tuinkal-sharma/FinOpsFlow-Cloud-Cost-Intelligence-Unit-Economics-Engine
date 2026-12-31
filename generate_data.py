"""Create mock AWS, Azure and user-activity data as Parquet files.
All data is synthetic. Usage: python generate_data.py --rows 1000000
"""
import argparse
import os

import duckdb

parser = argparse.ArgumentParser()
parser.add_argument("--rows", type=int, default=1_000_000, help="total billing rows")
# Use parse_known_args() to prevent Jupyter notebook arguments from crashing the script
args, _ = parser.parse_known_args()

os.makedirs("data/raw", exist_ok=True)
con = duckdb.connect()
aws_rows = args.rows * 6 // 10
azure_rows = args.rows - aws_rows
DAYS = 90                  # 1 Jul 2026 to 28 Sep 2026
SPIKE_START = 76           # last 14 days: a "bad deployment"

# AWS Cost and Usage Report style. The CSV/Parquet column names follow CUR.
con.execute(f"""
COPY (
  WITH base AS (
    SELECT i, (hash(i::VARCHAR || 'day') % {DAYS})::INT AS d, (hash(i::VARCHAR || 'svc') % 4)::INT AS s,
           (hash(i::VARCHAR || 'res') % 20)::INT AS r, (hash(i::VARCHAR || 'amt') % 1000) / 1000.0 AS u
    FROM range({aws_rows}) t(i)
  ), costed AS (
    SELECT *, ['AmazonEC2','AmazonRDS','AmazonS3','AWSDataTransfer'][s+1] AS product,
           (0.2 + u) * [1.0, 0.8, 0.2, 0.3][s+1]
             * CASE WHEN s = 0 AND r = 7 AND d >= {SPIKE_START} THEN 25 ELSE 1 END AS cost
    FROM base
  )
  SELECT DATE '2026-07-01' + d AS "lineItem/UsageStartDate",
         'aws-' || (i % 3 + 1) AS "lineItem/UsageAccountId",
         product AS "lineItem/ProductCode",
         product || '-res-' || r AS "lineItem/ResourceId",
         'Usage' AS "lineItem/LineItemType",
         round(cost, 6) AS "lineItem/UnblendedCost",
         'USD' AS "lineItem/CurrencyCode"
  FROM costed
) TO 'data/raw/aws_cur.parquet' (FORMAT PARQUET)
""")

# Azure cost export style: different names for the same ideas.
con.execute(f"""
COPY (
  WITH base AS (
    SELECT i, (hash(i::VARCHAR || 'az') % {DAYS})::INT AS d, (hash(i::VARCHAR || 'azsvc') % 4)::INT AS s,
           (hash(i::VARCHAR || 'azres') % 20)::INT AS r, (hash(i::VARCHAR || 'azamt') % 1000) / 1000.0 AS u
    FROM range({azure_rows}) t(i)
  )
  SELECT DATE '2026-07-01' + d AS "Date",
         'azure-sub-' || (i % 2 + 1) AS "SubscriptionId",
         ['Virtual Machines','SQL Database','Storage','Bandwidth'][s+1] AS "MeterCategory",
         'az-res-' || s || '-' || r AS "ResourceId",
         'Usage' AS "ChargeType",
         round((0.2 + u) * [1.0, 0.8, 0.2, 0.3][s+1], 6) AS "CostInBillingCurrency",
         'USD' AS "BillingCurrency"
  FROM base
) TO 'data/raw/azure_billing.parquet' (FORMAT PARQUET)
""")

# Business data: daily active users and API calls per plan.
con.execute(f"""
COPY (
  SELECT DATE '2026-07-01' + d::INT AS usage_date, plan,
         (CASE plan WHEN 'premium' THEN 1000 ELSE 8000 END
           + (hash(d, plan) % 100))::INT AS active_users,
         (CASE plan WHEN 'premium' THEN 60000 ELSE 90000 END
           + (hash(d, plan, 'api') % 5000))::INT AS api_calls
  FROM range({DAYS}) t(d), (VALUES ('premium'), ('free')) p(plan)
) TO 'data/raw/daily_active_users.parquet' (FORMAT PARQUET)
""")
print(f"Done: {aws_rows:,} AWS rows, {azure_rows:,} Azure rows, {DAYS * 2} user rows in data/raw/")
