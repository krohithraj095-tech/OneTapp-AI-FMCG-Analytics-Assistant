"""
SQLite Database Loader for FMCG Sales Data.

WHY THIS MODULE EXISTS:
Separates data persistence from analytics logic (Single Responsibility Principle).
The loader reads CSV, applies schema DDL, bulk-inserts records, and creates indexes.
This mirrors enterprise ETL patterns where raw files land in a warehouse layer.
"""

from __future__ import annotations

import logging
import sqlite3
from pathlib import Path
from typing import Optional

import pandas as pd

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

# Column mapping: CSV headers -> SQLite snake_case columns
COLUMN_MAP: dict[str, str] = {
    "Date": "sale_date",
    "Week": "week_num",
    "Month": "month_name",
    "Region": "region",
    "State": "state",
    "Product": "product",
    "Category": "category",
    "Promotion": "promotion",
    "Promotion Type": "promotion_type",
    "Units Sold": "units_sold",
    "Revenue": "revenue",
    "Inventory Before": "inventory_before",
    "Inventory After": "inventory_after",
    "Discount %": "discount_pct",
    "Campaign Name": "campaign_name",
    "Cost": "cost",
    "Profit": "profit",
    "Margin": "margin_pct",
}


class DatabaseLoader:
    """
    Loads FMCG sales CSV into SQLite with schema enforcement.

    Supports idempotent reloads by dropping and recreating tables.
    """

    def __init__(
        self,
        db_path: Path,
        csv_path: Path,
        schema_path: Path,
    ) -> None:
        """
        Initialize the database loader.

        Args:
            db_path: Path to SQLite database file.
            csv_path: Path to source CSV data.
            schema_path: Path to create_tables.sql DDL script.
        """
        self.db_path = db_path
        self.csv_path = csv_path
        self.schema_path = schema_path

    def _execute_sql_script(self, conn: sqlite3.Connection, script_path: Path) -> None:
        """Execute a multi-statement SQL script."""
        sql = script_path.read_text(encoding="utf-8")
        conn.executescript(sql)
        logger.info("Executed schema script: %s", script_path.name)

    def _load_csv(self) -> pd.DataFrame:
        """Read and transform CSV to database column names."""
        if not self.csv_path.exists():
            raise FileNotFoundError(f"CSV not found: {self.csv_path}")

        df = pd.read_csv(self.csv_path)
        df = df.rename(columns=COLUMN_MAP)
        df = df.fillna({
            "promotion_type": "No Promotion",
            "campaign_name": "No Campaign",
        })
        logger.info("Loaded %d rows from CSV", len(df))
        return df

    def load(self) -> int:
        """
        Full ETL pipeline: schema creation + data insert.

        Returns:
            Number of rows inserted.
        """
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        df = self._load_csv()

        with sqlite3.connect(self.db_path) as conn:
            self._execute_sql_script(conn, self.schema_path)
            df.to_sql("sales_fact", conn, if_exists="append", index=False)
            row_count = conn.execute("SELECT COUNT(*) FROM sales_fact").fetchone()[0]

        logger.info("Database loaded: %s (%d rows)", self.db_path, row_count)
        return int(row_count)

    @staticmethod
    def get_connection(
        db_path: Path,
        check_same_thread: bool = True,
    ) -> sqlite3.Connection:
        """
        Create a connection for analytics queries.

        Args:
            db_path: Path to SQLite database.
            check_same_thread: Set False for Streamlit/multi-threaded apps.

        Returns:
            SQLite connection object.
        """
        if not db_path.exists():
            raise FileNotFoundError(f"Database not found: {db_path}. Run load() first.")
        conn = sqlite3.connect(str(db_path), check_same_thread=check_same_thread)
        conn.row_factory = sqlite3.Row
        return conn


def main() -> None:
    """CLI entry point for database loading."""
    project_root = Path(__file__).resolve().parent.parent
    loader = DatabaseLoader(
        db_path=project_root / "database" / "fmcg.db",
        csv_path=project_root / "data" / "sales_data.csv",
        schema_path=project_root / "sql" / "create_tables.sql",
    )
    rows = loader.load()
    print(f"Database loaded successfully: {rows} rows inserted.")


if __name__ == "__main__":
    main()
