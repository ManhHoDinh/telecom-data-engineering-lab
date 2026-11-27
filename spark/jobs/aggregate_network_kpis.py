"""Phase 8 PySpark KPI Aggregation Job (designed for Spark container or JDK-enabled host).

Computes regional and radio-technology network KPIs from Parquet lakehouse files
using broadcast join optimization for small dimension tables (`dim_cell`).
"""

from pathlib import Path


def run_spark_kpi_job(lakehouse_dir: str, output_dir: str) -> None:
    from pyspark.sql import SparkSession
    from pyspark.sql import functions as F

    spark = (
        SparkSession.builder.appName("telecom_network_kpi_aggregation")
        .config("spark.sql.shuffle.partitions", "8")
        .getOrCreate()
    )
    try:
        base = Path(lakehouse_dir)
        sessions = spark.read.parquet(str(base / "silver_network_sessions.parquet"))
        cells = spark.read.parquet(str(base / "gold_dim_cell.parquet"))

        # Broadcast small dimension table (`dim_cell`) to avoid shuffling large session events
        joined = sessions.join(
            F.broadcast(cells.select("cell_id", "region_name", "tech_code")),
            sessions["tower_id"] == cells["cell_id"],
            how="inner",
        )

        agg = (
            joined.withColumn("session_date", F.to_date("session_timestamp"))
            .groupBy("session_date", "region_name", "tech_code")
            .agg(
                F.count("*").alias("total_sessions"),
                F.round(F.sum("data_mb"), 2).alias("total_data_mb"),
                F.round(F.avg("throughput_mbps"), 2).alias("avg_throughput_mbps"),
                F.sum(F.when(F.col("dropped"), 1).otherwise(0)).alias("dropped_sessions"),
            )
            .withColumn(
                "drop_rate_pct",
                F.round(F.col("dropped_sessions") * 100.0 / F.col("total_sessions"), 2),
            )
        )
        agg.write.mode("overwrite").partitionBy("session_date").parquet(output_dir)
    finally:
        spark.stop()


if __name__ == "__main__":
    run_spark_kpi_job("data/processed/lakehouse", "data/processed/spark_kpis")
