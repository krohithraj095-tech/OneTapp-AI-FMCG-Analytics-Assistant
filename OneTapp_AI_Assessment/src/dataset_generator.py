"""
FMCG Beverage Sales Dataset Generator.

WHY THIS MODULE EXISTS:
Enterprise AI solutions require realistic, reproducible datasets for development
and demonstration. This module generates synthetic but statistically plausible
FMCG beverage sales data that mirrors real-world patterns (regional variance,
promotional lift, seasonal trends) without exposing proprietary client data.

Design Decision: Seeded random generation ensures reproducibility across runs,
which is critical for assessment evaluation and regression testing.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Final

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Logging Configuration
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Domain Constants - FMCG Beverage Category
# ---------------------------------------------------------------------------
PRODUCTS: Final[list[str]] = [
    "Coca-Cola",
    "Pepsi",
    "Sprite",
    "Fanta",
    "Maaza",
    "Minute Maid",
]

REGIONS: Final[dict[str, list[str]]] = {
    "North": ["Delhi", "Punjab", "Uttar Pradesh", "Haryana", "Rajasthan"],
    "South": ["Karnataka", "Tamil Nadu", "Kerala", "Andhra Pradesh", "Telangana"],
    "East": ["West Bengal", "Odisha", "Bihar", "Jharkhand", "Assam"],
    "West": ["Maharashtra", "Gujarat", "Goa", "Madhya Pradesh", "Chhattisgarh"],
}

CATEGORIES: Final[dict[str, str]] = {
    "Coca-Cola": "Carbonated Soft Drink",
    "Pepsi": "Carbonated Soft Drink",
    "Sprite": "Carbonated Soft Drink",
    "Fanta": "Carbonated Soft Drink",
    "Maaza": "Juice",
    "Minute Maid": "Juice",
}

PROMOTION_TYPES: Final[list[str]] = [
    "Price Discount",
    "BOGO",
    "Bundle Offer",
    "Cashback",
    "Display Promotion",
]

CAMPAIGNS: Final[list[str]] = [
    "Summer Splash 2025",
    "Festive Fizz",
    "Monsoon Refresh",
    "Cricket Season Special",
    "Back to School",
    "No Campaign",
]

MONTHS: Final[list[str]] = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]

# Base unit price (INR) per product - realistic FMCG pricing
BASE_PRICES: Final[dict[str, float]] = {
    "Coca-Cola": 40.0,
    "Pepsi": 38.0,
    "Sprite": 38.0,
    "Fanta": 36.0,
    "Maaza": 45.0,
    "Minute Maid": 50.0,
}

# Regional demand multipliers - South typically strong for beverages in India
REGION_MULTIPLIER: Final[dict[str, float]] = {
    "North": 1.15,
    "South": 1.35,
    "East": 0.95,
    "West": 1.20,
}


class FMCGDatasetGenerator:
    """
    Generates synthetic FMCG beverage sales transactions.

    Each row represents a daily aggregated sales record at
    region-state-product-promotion granularity.
    """

    def __init__(self, seed: int = 42, num_rows: int = 1200) -> None:
        """
        Initialize the dataset generator.

        Args:
            seed: Random seed for reproducibility.
            num_rows: Target number of rows to generate (minimum 1000).
        """
        if num_rows < 1000:
            raise ValueError("Dataset must contain at least 1000 rows per requirements.")
        self.seed = seed
        self.num_rows = num_rows
        self._rng = np.random.default_rng(seed)

    def generate(self) -> pd.DataFrame:
        """
        Generate the complete sales dataset.

        Returns:
            DataFrame with all required FMCG analytics columns.
        """
        logger.info("Generating %d rows of FMCG sales data (seed=%d)", self.num_rows, self.seed)

        start_date = datetime(2024, 1, 1)
        dates = [start_date + timedelta(days=int(d)) for d in self._rng.integers(0, 365, self.num_rows)]

        rows: list[dict] = []
        for sale_date in dates:
            region = self._rng.choice(list(REGIONS.keys()))
            state = self._rng.choice(REGIONS[region])
            product = self._rng.choice(PRODUCTS)
            promotion = self._rng.choice(["Yes", "No"], p=[0.45, 0.55])
            promo_type = self._rng.choice(PROMOTION_TYPES) if promotion == "Yes" else "No Promotion"
            campaign = self._rng.choice(CAMPAIGNS[:-1]) if promotion == "Yes" else "No Campaign"

            base_price = BASE_PRICES[product]
            region_mult = REGION_MULTIPLIER[region]

            # Seasonal factor: summer months boost beverage sales
            month_idx = sale_date.month - 1
            seasonal = 1.0 + (0.25 if month_idx in (3, 4, 5, 6) else 0.0)

            # Promotional lift: promotions increase units sold
            promo_lift = 1.0
            discount = 0.0
            if promotion == "Yes":
                discount = float(self._rng.uniform(5, 25))
                promo_lift = 1.0 + (discount / 100) * 1.8

            units = int(self._rng.integers(80, 450) * region_mult * seasonal * promo_lift)
            effective_price = base_price * (1 - discount / 100)
            revenue = round(units * effective_price, 2)

            inv_before = int(self._rng.integers(500, 2000))
            sold_ratio = min(units / inv_before, 0.6)
            inv_after = max(int(inv_before - units * sold_ratio), int(inv_before * 0.3))

            cost_per_unit = base_price * self._rng.uniform(0.55, 0.72)
            cost = round(units * cost_per_unit, 2)
            profit = round(revenue - cost, 2)
            margin = round((profit / revenue) * 100, 2) if revenue > 0 else 0.0

            week_num = sale_date.isocalendar()[1]

            rows.append({
                "Date": sale_date.strftime("%Y-%m-%d"),
                "Week": week_num,
                "Month": MONTHS[month_idx],
                "Region": region,
                "State": state,
                "Product": product,
                "Category": CATEGORIES[product],
                "Promotion": promotion,
                "Promotion Type": promo_type,
                "Units Sold": units,
                "Revenue": revenue,
                "Inventory Before": inv_before,
                "Inventory After": inv_after,
                "Discount %": round(discount, 2),
                "Campaign Name": campaign,
                "Cost": cost,
                "Profit": profit,
                "Margin": margin,
            })

        df = pd.DataFrame(rows)
        logger.info("Dataset generated: %d rows, %d columns", len(df), len(df.columns))
        return df

    def save_to_csv(self, output_path: Path) -> Path:
        """
        Generate dataset and persist to CSV.

        Args:
            output_path: Destination file path.

        Returns:
            Path to the saved CSV file.
        """
        df = self.generate()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(output_path, index=False)
        logger.info("Dataset saved to %s", output_path)
        return output_path


def main() -> None:
    """CLI entry point for dataset generation."""
    project_root = Path(__file__).resolve().parent.parent
    output = project_root / "data" / "sales_data.csv"
    generator = FMCGDatasetGenerator(seed=42, num_rows=1200)
    generator.save_to_csv(output)
    print(f"Dataset generated successfully: {output}")


if __name__ == "__main__":
    main()
