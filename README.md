# AUCA Big Data Analytics Final Project

**Project:** Distributed Multi-Model Analytics for E-commerce Data  
**Technologies:** MongoDB, HBase, Apache Spark/PySpark, Python, Matplotlib

This repository contains only the files required to reproduce the implementation and visualizations described in the technical report.

## Repository structure

```text
.
├── README.md
├── requirements.txt
└── scripts
    ├── dataset_generator.py
    ├── generate_charts.py
    ├── mongodb_loader.py
    ├── mongodb_queries.js
    ├── hbase_schema.hbase
    ├── hbase_loader.py
    ├── spark_batch_analytics.py
    └── integration_analytics.py
```

Generated files such as JSON datasets, Spark outputs, MongoDB/HBase data, and chart images are not included because they can be reproduced by running the scripts.

## 1. Install requirements

Create a virtual environment if preferred, then install the Python dependencies:

```bash
py -m pip install -r requirements.txt
```

You also need:

- Java/JDK installed and available through `java -version` for PySpark.
- MongoDB Community Server and MongoDB Shell for MongoDB work.
- HBase with Thrift server for the optional HBase loader.

## 2. Generate the dataset

For a laptop-friendly dataset:

```bash
py scripts/dataset_generator.py --out-dir data --users 1000 --products 500 --sessions 10000 --transactions 2500
```

For the larger assignment-scale dataset:

```bash
py scripts/dataset_generator.py --out-dir data --full
```

The generator creates:

- `data/users.json`
- `data/products.json`
- `data/categories.json`
- `data/transactions.json`
- `data/sessions_0.json`, `data/sessions_1.json`, etc.

## 3. Generate the four report charts

From the generated data:

```bash
py scripts/generate_charts.py --data-dir data --output-dir figures
```

To reproduce the submitted chart values quickly without generating the full dataset:

```bash
py scripts/generate_charts.py --demo --output-dir figures
```

The chart script creates:

- `figures/top_10_best_selling_products.png`
- `figures/conversion_rate_by_device_type.png`
- `figures/daily_revenue_trend_90_days.png`
- `figures/revenue_by_payment_method.png`

## 4. MongoDB implementation

Start MongoDB, then load the generated data:

```bash
py scripts/mongodb_loader.py --data-dir data --db ecommerce_analytics
```

Run the aggregation queries:

```bash
mongosh ecommerce_analytics scripts/mongodb_queries.js
```

The MongoDB queries perform:

- Top-selling products by quantity.
- Revenue by payment method.
- Product revenue by category.
- User segmentation by purchase frequency.
- Conversion rate by device type from session documents.

## 5. HBase implementation

Create the HBase tables in HBase shell:

```bash
hbase shell scripts/hbase_schema.hbase
```

Optional: load a representative subset of session data using HBase Thrift:

```bash
py scripts/hbase_loader.py --data-dir data --limit 10000
```

HBase is used for:

- `user_sessions`: user browsing activity with `user_id#reverse_timestamp#session_id` row keys.
- `product_daily_metrics`: product performance metrics over time with `product_id#yyyy-mm-dd` row keys.

## 6. Spark batch analytics

Run the PySpark analytics pipeline:

```bash
spark-submit scripts/spark_batch_analytics.py --data-dir data --output-dir outputs
```

The Spark script generates CSV outputs for:

- Product popularity.
- Revenue by payment method.
- Conversion rate by device type.
- Product category revenue.
- Integrated customer lifetime value.

## 7. Integrated analytics

Run the integrated CLV workflow using pandas:

```bash
py scripts/integration_analytics.py --data-dir data --output outputs/customer_lifetime_value.csv
```

This demonstrates the same integration logic described in the report: joining user profile, transaction history, and session engagement metrics.

## Notes for submission

1. Run the dataset generator first.
2. Run the chart script to produce the visualization outputs.
3. Run MongoDB, HBase, and Spark scripts according to the sections above.
4. Push this repository to GitHub together with your report.
