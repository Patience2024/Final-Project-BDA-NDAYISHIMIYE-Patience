"""
PySpark batch processing and Spark SQL analytics for the AUCA project.

Run:
    spark-submit scripts/spark_batch_analytics.py --data-dir data --output-dir outputs
"""
import argparse
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql.functions import avg, col, count, explode, round as spark_round, sum as spark_sum, to_date, when


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--output-dir", default="outputs")
    args = parser.parse_args()

    spark = SparkSession.builder.appName("AUCA_Ecommerce_BigData_Analytics").getOrCreate()
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)

    transactions = spark.read.option("multiline", "true").json(f"{args.data_dir}/transactions.json")
    sessions = spark.read.option("multiline", "true").json(f"{args.data_dir}/sessions_*.json")
    users = spark.read.option("multiline", "true").json(f"{args.data_dir}/users.json")
    products = spark.read.option("multiline", "true").json(f"{args.data_dir}/products.json")

    transactions = transactions.dropna(subset=["transaction_id", "user_id"]).withColumn("txn_date", to_date(col("timestamp")))
    sessions = sessions.dropna(subset=["session_id", "user_id"]).withColumn("session_date", to_date(col("start_time")))

    # 1. Product popularity from nested transaction items.
    items = transactions.select("transaction_id", "txn_date", explode("items").alias("item"))
    product_sales = items.select(
        col("item.product_id").alias("product_id"),
        col("item.quantity").alias("quantity"),
        col("item.subtotal").alias("subtotal"),
    ).groupBy("product_id").agg(
        spark_sum("quantity").alias("total_quantity"),
        spark_round(spark_sum("subtotal"), 2).alias("product_revenue"),
    ).orderBy(col("total_quantity").desc())
    product_sales.coalesce(1).write.mode("overwrite").option("header", True).csv(str(out / "spark_top_products"))

    # 2. Revenue by payment method using Spark SQL.
    transactions.createOrReplaceTempView("transactions")
    revenue_by_payment = spark.sql("""
        SELECT payment_method,
               ROUND(SUM(total), 2) AS total_revenue,
               COUNT(*) AS transaction_count
        FROM transactions
        GROUP BY payment_method
        ORDER BY total_revenue DESC
    """)
    revenue_by_payment.coalesce(1).write.mode("overwrite").option("header", True).csv(str(out / "spark_revenue_by_payment"))

    # 3. Conversion rate and engagement by device type.
    conversion_by_device = sessions.groupBy(col("device_profile.type").alias("device_type")).agg(
        count("session_id").alias("sessions"),
        spark_sum(when(col("conversion_status") == "converted", 1).otherwise(0)).alias("converted_sessions"),
        spark_round(avg("duration_seconds"), 2).alias("avg_duration_seconds"),
    ).withColumn("conversion_rate", spark_round(col("converted_sessions") / col("sessions") * 100, 2))
    conversion_by_device.coalesce(1).write.mode("overwrite").option("header", True).csv(str(out / "spark_conversion_by_device"))

    # 4. Product category revenue by joining products and transaction items.
    product_revenue = items.select(
        col("item.product_id").alias("product_id"),
        col("item.subtotal").alias("subtotal"),
    ).join(products.select("product_id", "category_id", "subcategory_id"), "product_id", "left")
    category_revenue = product_revenue.groupBy("category_id").agg(
        spark_round(spark_sum("subtotal"), 2).alias("category_revenue"),
        count("product_id").alias("line_items"),
    ).orderBy(col("category_revenue").desc())
    category_revenue.coalesce(1).write.mode("overwrite").option("header", True).csv(str(out / "spark_category_revenue"))

    # 5. Integrated CLV-style output combining user profile, session engagement, and transaction history.
    user_txn = transactions.groupBy("user_id").agg(
        count("transaction_id").alias("purchase_count"),
        spark_round(spark_sum("total"), 2).alias("lifetime_value"),
    )
    user_engagement = sessions.groupBy("user_id").agg(
        count("session_id").alias("session_count"),
        spark_round(avg("duration_seconds"), 2).alias("avg_session_duration"),
    )
    clv = users.select("user_id", "geo_data.country").join(user_txn, "user_id", "left").join(user_engagement, "user_id", "left").fillna(0)
    clv.orderBy(col("lifetime_value").desc()).coalesce(1).write.mode("overwrite").option("header", True).csv(str(out / "integrated_customer_lifetime_value"))

    print("Spark analytics completed. Outputs written to:", out.resolve())
    spark.stop()


if __name__ == "__main__":
    main()
