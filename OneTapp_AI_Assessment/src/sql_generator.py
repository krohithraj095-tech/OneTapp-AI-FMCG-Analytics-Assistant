"""
SQL Generator - Intent-to-SQL Mapping Layer.

WHY THIS MODULE EXISTS:
Translates detected user intents into parameterized SQL queries.
Separating SQL generation from execution enables:
  - Unit testing of query logic independent of NLP
  - Safe parameterized queries (SQL injection prevention)
  - Dual-mode operation: rule-based templates + optional LLM enhancement

Design Decision: Template-based SQL is the default (no API cost, deterministic).
OpenAI integration is optional and layered on top for complex paraphrases.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from enum import Enum
from typing import Optional

logger = logging.getLogger(__name__)


class QueryIntent(str, Enum):
    """Supported analytical intents mapped from natural language."""

    TOP_PRODUCTS = "top_products"
    TOP_REGION = "top_region"
    REVENUE_BY_PROMOTION = "revenue_by_promotion"
    PROMOTION_EFFECTIVENESS = "promotion_effectiveness"
    INVENTORY_REDUCTION = "inventory_reduction"
    MONTHLY_SALES = "monthly_sales"
    WEEKLY_SALES = "weekly_sales"
    CATEGORY_REVENUE = "category_revenue"
    AVERAGE_DISCOUNT = "average_discount"
    HIGHEST_MARGIN = "highest_margin"
    TOP_CAMPAIGNS = "top_campaigns"
    PRODUCT_COMPARISON = "product_comparison"
    REGIONAL_COMPARISON = "regional_comparison"
    LAST_MONTH_REVENUE = "last_month_revenue"
    INVENTORY_STATUS = "inventory_status"
    HIGHEST_SELLING = "highest_selling"
    UNKNOWN = "unknown"


@dataclass
class GeneratedQuery:
    """Container for generated SQL and metadata."""

    intent: QueryIntent
    sql: str
    params: tuple = ()
    description: str = ""


# Keyword patterns for rule-based intent detection (fallback when no OpenAI)
INTENT_PATTERNS: list[tuple[QueryIntent, list[str]]] = [
    (QueryIntent.PROMOTION_EFFECTIVENESS, [
        r"promotion.*(increase|improve|effect|lift|impact|work)",
        r"did.*promotion",
        r"promotion.*sales",
        r"promo.*effective",
        r"how effective.*promotion",
        r"effective.*promotion",
    ]),
    (QueryIntent.REGIONAL_COMPARISON, [
        r"compare.*(north|south|east|west)",
        r"(north|south).*(vs|versus|and|compare)",
        r"regional.*compar",
    ]),
    (QueryIntent.INVENTORY_REDUCTION, [
        r"inventory.*(reduc|decreas|clear)",
        r"which.*product.*inventory",
        r"stock.*reduc",
    ]),
    (QueryIntent.HIGHEST_SELLING, [
        r"highest.*(sell|sold|sales).*product",
        r"top.*(sell|sold).*product",
        r"best.*selling",
        r"maximum.*unit",
    ]),
    (QueryIntent.LAST_MONTH_REVENUE, [
        r"revenue.*last.*month",
        r"last.*month.*(revenue|sales)",
        r"previous.*month",
    ]),
    (QueryIntent.TOP_CAMPAIGNS, [
        r"best.*campaign",
        r"top.*campaign",
        r"campaign.*(perform|best|top)",
    ]),
    (QueryIntent.TOP_REGION, [
        r"top.*region",
        r"highest.*region",
        r"which.*region.*(highest|best|top|maximum)",
        r"best.*perform.*region",
    ]),
    (QueryIntent.INVENTORY_STATUS, [
        r"inventory.*status",
        r"stock.*status",
        r"inventory.*level",
        r"current.*inventory",
    ]),
    (QueryIntent.WEEKLY_SALES, [
        r"weekly.*(sales|trend|revenue)",
        r"week.*(sales|trend)",
        r"sales.*by.*week",
    ]),
    (QueryIntent.MONTHLY_SALES, [
        r"monthly.*(sales|trend|revenue)",
        r"sales.*by.*month",
        r"month.*trend",
    ]),
    (QueryIntent.TOP_PRODUCTS, [
        r"top.*product",
        r"best.*product",
        r"product.*revenue",
        r"maximum.*revenue.*product",
    ]),
    (QueryIntent.REVENUE_BY_PROMOTION, [
        r"revenue.*promotion",
        r"promotion.*revenue",
    ]),
    (QueryIntent.CATEGORY_REVENUE, [
        r"category.*revenue",
        r"revenue.*category",
    ]),
    (QueryIntent.AVERAGE_DISCOUNT, [
        r"average.*discount",
        r"discount.*average",
        r"avg.*discount",
    ]),
    (QueryIntent.HIGHEST_MARGIN, [
        r"highest.*margin",
        r"best.*margin",
        r"margin.*product",
    ]),
    (QueryIntent.PRODUCT_COMPARISON, [
        r"compare.*product",
        r"product.*compar",
    ]),
]


class IntentDetector:
    """
    Detects analytical intent from natural language questions.

    Supports two modes:
      1. Rule-based regex matching (default, no API required)
      2. OpenAI-enhanced classification (optional)
    """

    def __init__(self, use_openai: bool = False, api_key: Optional[str] = None) -> None:
        """
        Initialize intent detector.

        Args:
            use_openai: Enable OpenAI-based intent classification.
            api_key: OpenAI API key (required if use_openai=True).
        """
        self.use_openai = use_openai
        self.api_key = api_key

    def detect(self, question: str) -> QueryIntent:
        """
        Classify user question into a QueryIntent.

        Args:
            question: Natural language business question.

        Returns:
            Detected QueryIntent enum value.
        """
        question_lower = question.lower().strip()
        logger.info("Detecting intent for: '%s'", question[:80])

        if self.use_openai and self.api_key:
            intent = self._detect_with_openai(question)
            if intent != QueryIntent.UNKNOWN:
                return intent

        for intent, patterns in INTENT_PATTERNS:
            for pattern in patterns:
                if re.search(pattern, question_lower):
                    logger.info("Rule-based intent detected: %s", intent.value)
                    return intent

        logger.warning("Could not classify intent, returning UNKNOWN")
        return QueryIntent.UNKNOWN

    def _detect_with_openai(self, question: str) -> QueryIntent:
        """Optional OpenAI intent classification."""
        try:
            from openai import OpenAI

            client = OpenAI(api_key=self.api_key)
            intents_list = ", ".join(i.value for i in QueryIntent if i != QueryIntent.UNKNOWN)
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "system",
                        "content": (
                            f"Classify FMCG analytics questions into one intent: {intents_list}. "
                            "Respond with ONLY the intent value, nothing else."
                        ),
                    },
                    {"role": "user", "content": question},
                ],
                max_tokens=30,
                temperature=0,
            )
            raw = response.choices[0].message.content.strip().lower()
            for intent in QueryIntent:
                if intent.value == raw:
                    logger.info("OpenAI intent detected: %s", intent.value)
                    return intent
        except Exception as exc:
            logger.warning("OpenAI intent detection failed, falling back to rules: %s", exc)
        return QueryIntent.UNKNOWN

    @staticmethod
    def extract_regions(question: str) -> tuple[str, str]:
        """Extract two regions from comparison questions."""
        question_lower = question.lower()
        regions = ["North", "South", "East", "West"]
        found = [r for r in regions if r.lower() in question_lower]
        if len(found) >= 2:
            return found[0], found[1]
        return "North", "South"


class SQLGenerator:
    """
    Maps QueryIntent to parameterized SQL templates.

    All queries target the sales_fact table with consistent naming.
    """

    SQL_TEMPLATES: dict[QueryIntent, str] = {
        QueryIntent.TOP_PRODUCTS: """
            SELECT product, SUM(units_sold) AS total_units,
                   ROUND(SUM(revenue), 2) AS total_revenue
            FROM sales_fact GROUP BY product ORDER BY total_revenue DESC LIMIT 10
        """,
        QueryIntent.TOP_REGION: """
            SELECT region, SUM(units_sold) AS total_units,
                   ROUND(SUM(revenue), 2) AS total_revenue
            FROM sales_fact GROUP BY region ORDER BY total_revenue DESC
        """,
        QueryIntent.REVENUE_BY_PROMOTION: """
            SELECT promotion, ROUND(SUM(revenue), 2) AS total_revenue,
                   ROUND(AVG(units_sold), 2) AS avg_units
            FROM sales_fact GROUP BY promotion ORDER BY total_revenue DESC
        """,
        QueryIntent.PROMOTION_EFFECTIVENESS: """
            SELECT promotion, ROUND(AVG(units_sold), 2) AS avg_units,
                   ROUND(AVG(revenue), 2) AS avg_revenue,
                   COUNT(*) AS txn_count
            FROM sales_fact GROUP BY promotion
        """,
        QueryIntent.INVENTORY_REDUCTION: """
            SELECT product,
                   ROUND(AVG(inventory_before - inventory_after), 2) AS avg_reduction,
                   ROUND(AVG(CASE WHEN inventory_before > 0
                       THEN (inventory_before - inventory_after) * 100.0 / inventory_before
                       ELSE 0 END), 2) AS reduction_pct
            FROM sales_fact WHERE promotion = 'Yes'
            GROUP BY product ORDER BY avg_reduction DESC
        """,
        QueryIntent.MONTHLY_SALES: """
            SELECT month_name, SUM(units_sold) AS total_units,
                   ROUND(SUM(revenue), 2) AS total_revenue
            FROM sales_fact GROUP BY month_name
            ORDER BY CASE month_name
                WHEN 'January' THEN 1 WHEN 'February' THEN 2 WHEN 'March' THEN 3
                WHEN 'April' THEN 4 WHEN 'May' THEN 5 WHEN 'June' THEN 6
                WHEN 'July' THEN 7 WHEN 'August' THEN 8 WHEN 'September' THEN 9
                WHEN 'October' THEN 10 WHEN 'November' THEN 11 ELSE 12 END
        """,
        QueryIntent.WEEKLY_SALES: """
            SELECT week_num, SUM(units_sold) AS total_units,
                   ROUND(SUM(revenue), 2) AS total_revenue
            FROM sales_fact GROUP BY week_num ORDER BY week_num
        """,
        QueryIntent.CATEGORY_REVENUE: """
            SELECT category, ROUND(SUM(revenue), 2) AS total_revenue,
                   SUM(units_sold) AS total_units
            FROM sales_fact GROUP BY category ORDER BY total_revenue DESC
        """,
        QueryIntent.AVERAGE_DISCOUNT: """
            SELECT promotion_type, ROUND(AVG(discount_pct), 2) AS avg_discount,
                   COUNT(*) AS count
            FROM sales_fact WHERE promotion = 'Yes'
            GROUP BY promotion_type ORDER BY avg_discount DESC
        """,
        QueryIntent.HIGHEST_MARGIN: """
            SELECT product, ROUND(AVG(margin_pct), 2) AS avg_margin,
                   ROUND(SUM(profit), 2) AS total_profit
            FROM sales_fact GROUP BY product ORDER BY avg_margin DESC LIMIT 10
        """,
        QueryIntent.TOP_CAMPAIGNS: """
            SELECT campaign_name, SUM(units_sold) AS total_units,
                   ROUND(SUM(revenue), 2) AS total_revenue
            FROM sales_fact WHERE campaign_name != 'No Campaign'
            GROUP BY campaign_name ORDER BY total_revenue DESC LIMIT 10
        """,
        QueryIntent.PRODUCT_COMPARISON: """
            SELECT product, region, SUM(units_sold) AS total_units,
                   ROUND(SUM(revenue), 2) AS total_revenue
            FROM sales_fact GROUP BY product, region
            ORDER BY product, total_revenue DESC
        """,
        QueryIntent.LAST_MONTH_REVENUE: """
            SELECT month_name, ROUND(SUM(revenue), 2) AS total_revenue,
                   SUM(units_sold) AS total_units
            FROM sales_fact
            WHERE month_name = (
                SELECT month_name FROM sales_fact ORDER BY sale_date DESC LIMIT 1
            )
            GROUP BY month_name
        """,
        QueryIntent.INVENTORY_STATUS: """
            SELECT region, ROUND(AVG(inventory_after), 2) AS avg_remaining,
                   ROUND(SUM(inventory_before - inventory_after), 2) AS total_consumed
            FROM sales_fact GROUP BY region ORDER BY avg_remaining ASC
        """,
        QueryIntent.HIGHEST_SELLING: """
            SELECT product, SUM(units_sold) AS total_units,
                   ROUND(SUM(revenue), 2) AS total_revenue
            FROM sales_fact GROUP BY product ORDER BY total_units DESC LIMIT 1
        """,
    }

    def generate(
        self,
        intent: QueryIntent,
        question: str = "",
    ) -> GeneratedQuery:
        """
        Generate SQL for a given intent.

        Args:
            intent: Classified query intent.
            question: Original question (used for region extraction).

        Returns:
            GeneratedQuery with SQL and parameters.
        """
        if intent == QueryIntent.REGIONAL_COMPARISON:
            region_a, region_b = IntentDetector.extract_regions(question)
            sql = """
                SELECT region, SUM(units_sold) AS total_units,
                       ROUND(SUM(revenue), 2) AS total_revenue,
                       ROUND(AVG(margin_pct), 2) AS avg_margin
                FROM sales_fact WHERE region IN (?, ?)
                GROUP BY region
            """
            return GeneratedQuery(
                intent=intent,
                sql=sql,
                params=(region_a, region_b),
                description=f"Compare {region_a} vs {region_b}",
            )

        if intent == QueryIntent.UNKNOWN:
            return GeneratedQuery(
                intent=intent,
                sql="SELECT COUNT(*) AS total_records FROM sales_fact",
                description="Fallback: dataset overview",
            )

        sql = self.SQL_TEMPLATES.get(intent, "")
        descriptions = {
            QueryIntent.TOP_PRODUCTS: "Top products by revenue",
            QueryIntent.PROMOTION_EFFECTIVENESS: "Promotion effectiveness analysis",
            QueryIntent.INVENTORY_REDUCTION: "Inventory reduction by product",
            QueryIntent.HIGHEST_SELLING: "Highest selling product",
            QueryIntent.TOP_CAMPAIGNS: "Top campaigns by revenue",
            QueryIntent.TOP_REGION: "Regional revenue ranking",
            QueryIntent.WEEKLY_SALES: "Weekly sales trend",
            QueryIntent.LAST_MONTH_REVENUE: "Last month revenue",
            QueryIntent.INVENTORY_STATUS: "Inventory status by region",
        }

        return GeneratedQuery(
            intent=intent,
            sql=sql.strip(),
            description=descriptions.get(intent, intent.value),
        )
