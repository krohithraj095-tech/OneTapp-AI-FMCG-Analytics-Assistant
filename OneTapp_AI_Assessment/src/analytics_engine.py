"""
Analytics Engine - Reusable KPI Computation Layer.

WHY THIS MODULE EXISTS:
Business intelligence logic should be decoupled from NLP/SQL generation.
This engine provides deterministic, testable KPI functions that both the
AI Assistant and direct API consumers can invoke. Mirrors enterprise
"metrics layer" patterns (dbt metrics, LookML, etc.).
"""

from __future__ import annotations

import logging
import sqlite3
from dataclasses import dataclass
from typing import Any, Optional

import pandas as pd

logger = logging.getLogger(__name__)


@dataclass
class KPIResult:
    """Structured KPI output for downstream insight generation."""

    metric_name: str
    value: Any
    unit: str = ""
    details: Optional[dict[str, Any]] = None


class AnalyticsEngine:
    """
    Reusable analytics functions over FMCG sales_fact table.

    All methods return pandas DataFrames or KPIResult objects for
    consistent consumption by the AI Assistant pipeline.
    """

    def __init__(self, connection: sqlite3.Connection) -> None:
        """
        Initialize analytics engine with active DB connection.

        Args:
            connection: SQLite connection with row_factory set.
        """
        self.conn = connection

    def execute_query(self, sql: str, params: tuple = ()) -> pd.DataFrame:
        """
        Execute SQL and return results as DataFrame.

        Args:
            sql: Parameterized SQL query.
            params: Query bind parameters.

        Returns:
            Query results as pandas DataFrame.
        """
        try:
            df = pd.read_sql_query(sql, self.conn, params=params)
            logger.debug("Query returned %d rows", len(df))
            return df
        except Exception as exc:
            logger.error("Query execution failed: %s", exc)
            raise

    # ------------------------------------------------------------------
    # Sales KPIs
    # ------------------------------------------------------------------

    def get_sales_kpis(self) -> dict[str, KPIResult]:
        """Compute aggregate sales KPIs."""
        sql = """
            SELECT
                SUM(units_sold) AS total_units,
                ROUND(SUM(revenue), 2) AS total_revenue,
                ROUND(AVG(units_sold), 2) AS avg_units_per_txn,
                COUNT(*) AS transaction_count
            FROM sales_fact
        """
        row = self.execute_query(sql).iloc[0]
        total_units = row["total_units"] or 0
        total_revenue = row["total_revenue"] or 0
        avg_units = row["avg_units_per_txn"] or 0
        txn_count = row["transaction_count"] or 0
        return {
            "total_units": KPIResult("Total Units Sold", int(total_units), "units"),
            "total_revenue": KPIResult("Total Revenue", float(total_revenue), "INR"),
            "avg_units": KPIResult("Avg Units per Transaction", float(avg_units), "units"),
            "txn_count": KPIResult("Transaction Count", int(txn_count), "records"),
        }

    def get_monthly_sales(self) -> pd.DataFrame:
        """Monthly sales aggregation ordered chronologically."""
        sql = """
            SELECT month_name, SUM(units_sold) AS total_units,
                   ROUND(SUM(revenue), 2) AS total_revenue
            FROM sales_fact
            GROUP BY month_name
            ORDER BY CASE month_name
                WHEN 'January' THEN 1 WHEN 'February' THEN 2 WHEN 'March' THEN 3
                WHEN 'April' THEN 4 WHEN 'May' THEN 5 WHEN 'June' THEN 6
                WHEN 'July' THEN 7 WHEN 'August' THEN 8 WHEN 'September' THEN 9
                WHEN 'October' THEN 10 WHEN 'November' THEN 11 ELSE 12 END
        """
        return self.execute_query(sql)

    def get_weekly_sales(self) -> pd.DataFrame:
        """Weekly sales trend."""
        sql = """
            SELECT week_num, SUM(units_sold) AS total_units,
                   ROUND(SUM(revenue), 2) AS total_revenue
            FROM sales_fact GROUP BY week_num ORDER BY week_num
        """
        return self.execute_query(sql)

    # ------------------------------------------------------------------
    # Revenue KPIs
    # ------------------------------------------------------------------

    def get_revenue_kpis(self) -> dict[str, KPIResult]:
        """Revenue and profit KPIs."""
        sql = """
            SELECT ROUND(SUM(revenue), 2) AS total_revenue,
                   ROUND(SUM(profit), 2) AS total_profit,
                   ROUND(AVG(margin_pct), 2) AS avg_margin
            FROM sales_fact
        """
        row = self.execute_query(sql).iloc[0]
        return {
            "total_revenue": KPIResult("Total Revenue", float(row["total_revenue"]), "INR"),
            "total_profit": KPIResult("Total Profit", float(row["total_profit"]), "INR"),
            "avg_margin": KPIResult("Average Margin", float(row["avg_margin"]), "%"),
        }

    def get_last_month_revenue(self) -> KPIResult:
        """Revenue for the most recent month in dataset."""
        sql = """
            SELECT month_name, ROUND(SUM(revenue), 2) AS total_revenue,
                   SUM(units_sold) AS total_units
            FROM sales_fact
            WHERE month_name = (
                SELECT month_name FROM sales_fact ORDER BY sale_date DESC LIMIT 1
            )
            GROUP BY month_name
        """
        df = self.execute_query(sql)
        if df.empty:
            return KPIResult("Last Month Revenue", 0, "INR")
        row = df.iloc[0]
        return KPIResult(
            f"Revenue - {row['month_name']}",
            float(row["total_revenue"]),
            "INR",
            {"month": row["month_name"], "units": int(row["total_units"])},
        )

    def get_category_revenue(self) -> pd.DataFrame:
        """Revenue breakdown by product category."""
        sql = """
            SELECT category, ROUND(SUM(revenue), 2) AS total_revenue,
                   SUM(units_sold) AS total_units
            FROM sales_fact GROUP BY category ORDER BY total_revenue DESC
        """
        return self.execute_query(sql)

    # ------------------------------------------------------------------
    # Promotion KPIs
    # ------------------------------------------------------------------

    def get_promotion_kpis(self) -> dict[str, KPIResult]:
        """Promotion effectiveness metrics."""
        sql = """
            SELECT promotion,
                   ROUND(AVG(units_sold), 2) AS avg_units,
                   ROUND(AVG(revenue), 2) AS avg_revenue,
                   COUNT(*) AS txn_count
            FROM sales_fact GROUP BY promotion
        """
        df = self.execute_query(sql)
        promo = df[df["promotion"] == "Yes"]
        non_promo = df[df["promotion"] == "No"]

        lift_pct = 0.0
        if not promo.empty and not non_promo.empty:
            promo_units = float(promo.iloc[0]["avg_units"])
            non_units = float(non_promo.iloc[0]["avg_units"])
            if non_units > 0:
                lift_pct = round(((promo_units - non_units) / non_units) * 100, 2)

        return {
            "promo_avg_units": KPIResult(
                "Promoted Avg Units", float(promo.iloc[0]["avg_units"]) if not promo.empty else 0, "units"
            ),
            "non_promo_avg_units": KPIResult(
                "Non-Promoted Avg Units",
                float(non_promo.iloc[0]["avg_units"]) if not non_promo.empty else 0,
                "units",
            ),
            "sales_lift_pct": KPIResult("Promotional Sales Lift", lift_pct, "%"),
        }

    def get_promotion_effectiveness(self) -> pd.DataFrame:
        """Detailed promotion vs non-promotion comparison."""
        sql = """
            SELECT promotion, promotion_type,
                   ROUND(AVG(units_sold), 2) AS avg_units,
                   ROUND(AVG(revenue), 2) AS avg_revenue,
                   ROUND(AVG(discount_pct), 2) AS avg_discount
            FROM sales_fact GROUP BY promotion, promotion_type
            ORDER BY avg_revenue DESC
        """
        return self.execute_query(sql)

    def get_average_discount(self) -> KPIResult:
        """Average discount across promotional transactions."""
        sql = """
            SELECT ROUND(AVG(discount_pct), 2) AS avg_discount,
                   COUNT(*) AS promo_count
            FROM sales_fact WHERE promotion = 'Yes'
        """
        row = self.execute_query(sql).iloc[0]
        return KPIResult(
            "Average Promotional Discount",
            float(row["avg_discount"]),
            "%",
            {"promo_count": int(row["promo_count"])},
        )

    # ------------------------------------------------------------------
    # Inventory KPIs
    # ------------------------------------------------------------------

    def get_inventory_kpis(self) -> dict[str, KPIResult]:
        """Inventory consumption and reduction metrics."""
        sql = """
            SELECT ROUND(AVG(inventory_before), 2) AS avg_inv_before,
                   ROUND(AVG(inventory_after), 2) AS avg_inv_after,
                   ROUND(AVG(inventory_before - inventory_after), 2) AS avg_reduction
            FROM sales_fact
        """
        row = self.execute_query(sql).iloc[0]
        reduction_pct = 0.0
        if row["avg_inv_before"] > 0:
            reduction_pct = round(
                (float(row["avg_reduction"]) / float(row["avg_inv_before"])) * 100, 2
            )
        return {
            "avg_inventory_before": KPIResult("Avg Inventory Before", float(row["avg_inv_before"]), "units"),
            "avg_inventory_after": KPIResult("Avg Inventory After", float(row["avg_inv_after"]), "units"),
            "avg_reduction_pct": KPIResult("Avg Inventory Reduction", reduction_pct, "%"),
        }

    def get_inventory_reduction_by_product(self) -> pd.DataFrame:
        """Products with highest inventory reduction during promotions."""
        sql = """
            SELECT product,
                   ROUND(AVG(inventory_before - inventory_after), 2) AS avg_reduction,
                   ROUND(AVG(CASE WHEN inventory_before > 0
                       THEN (inventory_before - inventory_after) * 100.0 / inventory_before
                       ELSE 0 END), 2) AS reduction_pct
            FROM sales_fact WHERE promotion = 'Yes'
            GROUP BY product ORDER BY avg_reduction DESC
        """
        return self.execute_query(sql)

    def get_inventory_status(self) -> pd.DataFrame:
        """Regional inventory status overview."""
        sql = """
            SELECT region,
                   ROUND(AVG(inventory_after), 2) AS avg_remaining,
                   ROUND(SUM(inventory_before - inventory_after), 2) AS total_consumed
            FROM sales_fact GROUP BY region ORDER BY avg_remaining ASC
        """
        return self.execute_query(sql)

    # ------------------------------------------------------------------
    # Regional KPIs
    # ------------------------------------------------------------------

    def get_regional_kpis(self) -> pd.DataFrame:
        """Regional performance summary."""
        sql = """
            SELECT region, SUM(units_sold) AS total_units,
                   ROUND(SUM(revenue), 2) AS total_revenue,
                   ROUND(SUM(profit), 2) AS total_profit
            FROM sales_fact GROUP BY region ORDER BY total_revenue DESC
        """
        return self.execute_query(sql)

    def compare_regions(self, region_a: str, region_b: str) -> pd.DataFrame:
        """
        Side-by-side comparison of two regions.

        Args:
            region_a: First region name.
            region_b: Second region name.

        Returns:
            Comparison DataFrame.
        """
        sql = """
            SELECT region, SUM(units_sold) AS total_units,
                   ROUND(SUM(revenue), 2) AS total_revenue,
                   ROUND(AVG(margin_pct), 2) AS avg_margin
            FROM sales_fact WHERE region IN (?, ?)
            GROUP BY region
        """
        return self.execute_query(sql, (region_a, region_b))

    def get_top_region(self) -> KPIResult:
        """Identify highest revenue region."""
        df = self.get_regional_kpis()
        if df.empty:
            return KPIResult("Top Region", "N/A")
        top = df.iloc[0]
        return KPIResult(
            "Top Region by Revenue",
            str(top["region"]),
            details={
                "revenue": float(top["total_revenue"]),
                "units": int(top["total_units"]),
            },
        )

    # ------------------------------------------------------------------
    # Campaign KPIs
    # ------------------------------------------------------------------

    def get_campaign_kpis(self) -> pd.DataFrame:
        """Campaign performance ranked by revenue."""
        sql = """
            SELECT campaign_name, SUM(units_sold) AS total_units,
                   ROUND(SUM(revenue), 2) AS total_revenue,
                   ROUND(SUM(profit), 2) AS total_profit
            FROM sales_fact WHERE campaign_name != 'No Campaign'
            GROUP BY campaign_name ORDER BY total_revenue DESC
        """
        return self.execute_query(sql)

    def get_best_campaign(self) -> KPIResult:
        """Return top-performing campaign."""
        df = self.get_campaign_kpis()
        if df.empty:
            return KPIResult("Best Campaign", "N/A")
        top = df.iloc[0]
        return KPIResult(
            "Best Campaign",
            str(top["campaign_name"]),
            details={
                "revenue": float(top["total_revenue"]),
                "units": int(top["total_units"]),
            },
        )

    # ------------------------------------------------------------------
    # Product KPIs
    # ------------------------------------------------------------------

    def get_top_products(self, limit: int = 5) -> pd.DataFrame:
        """Top products by revenue."""
        sql = """
            SELECT product, SUM(units_sold) AS total_units,
                   ROUND(SUM(revenue), 2) AS total_revenue,
                   ROUND(AVG(margin_pct), 2) AS avg_margin
            FROM sales_fact GROUP BY product ORDER BY total_revenue DESC LIMIT ?
        """
        return self.execute_query(sql, (limit,))

    def get_highest_margin_products(self, limit: int = 5) -> pd.DataFrame:
        """Products with highest profit margins."""
        sql = """
            SELECT product, ROUND(AVG(margin_pct), 2) AS avg_margin,
                   ROUND(SUM(profit), 2) AS total_profit
            FROM sales_fact GROUP BY product ORDER BY avg_margin DESC LIMIT ?
        """
        return self.execute_query(sql, (limit,))

    def get_highest_selling_product(self) -> KPIResult:
        """Single top product by units sold."""
        sql = """
            SELECT product, SUM(units_sold) AS total_units,
                   ROUND(SUM(revenue), 2) AS total_revenue
            FROM sales_fact GROUP BY product ORDER BY total_units DESC LIMIT 1
        """
        df = self.execute_query(sql)
        if df.empty:
            return KPIResult("Highest Selling Product", "N/A")
        row = df.iloc[0]
        return KPIResult(
            str(row["product"]),
            int(row["total_units"]),
            "units",
            {"revenue": float(row["total_revenue"])},
        )
