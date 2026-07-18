"""
AI Assistant - End-to-End Conversational Analytics Pipeline.

WHY THIS MODULE EXISTS:
Orchestrates the full NL-to-insight pipeline:
  Question -> Intent -> SQL -> Query -> Analytics -> Business Insight -> Response

This is the "agent" layer that enterprise users interact with.
Modular design allows swapping intent detection (rules vs LLM) without
changing analytics or response generation logic.

Agentic AI Pattern:
The assistant autonomously plans (intent), executes (SQL), analyzes (pandas),
and synthesizes (insights) — mirroring a human analyst workflow.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Optional

import pandas as pd

from analytics_engine import AnalyticsEngine, KPIResult
from sql_generator import GeneratedQuery, IntentDetector, QueryIntent, SQLGenerator

logger = logging.getLogger(__name__)


@dataclass
class AssistantResponse:
    """Structured response from the AI Assistant."""

    question: str
    intent: str
    sql_executed: str
    data: pd.DataFrame
    insight: str
    recommendation: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


class BusinessInsightGenerator:
    """
    Converts raw analytics DataFrames into business-friendly narratives.

    WHY: Business users need actionable language, not tabular SQL output.
    This layer applies domain-specific formatting and recommendation logic.
    """

    @staticmethod
    def _format_inr(amount: float) -> str:
        """Format currency in Indian numbering (Lakhs/Crores). Uses Rs. for Windows console safety."""
        if amount >= 10_000_000:
            return f"Rs.{amount / 10_000_000:.2f}Cr"
        if amount >= 100_000:
            return f"Rs.{amount / 100_000:.2f}L"
        return f"Rs.{amount:,.2f}"

    def generate(
        self,
        intent: QueryIntent,
        df: pd.DataFrame,
        question: str,
        analytics: AnalyticsEngine,
    ) -> tuple[str, str]:
        """
        Generate business insight and recommendation from query results.

        Args:
            intent: Detected query intent.
            df: Query result DataFrame.
            question: Original user question.
            analytics: AnalyticsEngine for supplementary KPIs.

        Returns:
            Tuple of (insight_text, recommendation_text).
        """
        handlers = {
            QueryIntent.PROMOTION_EFFECTIVENESS: self._insight_promotion_effectiveness,
            QueryIntent.REGIONAL_COMPARISON: self._insight_regional_comparison,
            QueryIntent.INVENTORY_REDUCTION: self._insight_inventory_reduction,
            QueryIntent.HIGHEST_SELLING: self._insight_highest_selling,
            QueryIntent.LAST_MONTH_REVENUE: self._insight_last_month_revenue,
            QueryIntent.TOP_CAMPAIGNS: self._insight_top_campaigns,
            QueryIntent.TOP_REGION: self._insight_top_region,
            QueryIntent.INVENTORY_STATUS: self._insight_inventory_status,
            QueryIntent.WEEKLY_SALES: self._insight_weekly_sales,
            QueryIntent.MONTHLY_SALES: self._insight_monthly_sales,
            QueryIntent.TOP_PRODUCTS: self._insight_top_products,
            QueryIntent.REVENUE_BY_PROMOTION: self._insight_revenue_by_promotion,
            QueryIntent.CATEGORY_REVENUE: self._insight_category_revenue,
            QueryIntent.AVERAGE_DISCOUNT: self._insight_average_discount,
            QueryIntent.HIGHEST_MARGIN: self._insight_highest_margin,
            QueryIntent.PRODUCT_COMPARISON: self._insight_product_comparison,
        }

        handler = handlers.get(intent, self._insight_generic)
        return handler(df, analytics)

    def _insight_promotion_effectiveness(
        self, df: pd.DataFrame, analytics: AnalyticsEngine
    ) -> tuple[str, str]:
        kpis = analytics.get_promotion_kpis()
        lift = kpis["sales_lift_pct"].value
        promo_units = kpis["promo_avg_units"].value
        non_units = kpis["non_promo_avg_units"].value

        if lift > 0:
            insight = (
                f"Yes, promotions increased sales. Promoted transactions averaged "
                f"{promo_units:.0f} units vs {non_units:.0f} units without promotions — "
                f"a **{lift}% sales lift**."
            )
            rec = (
                "Recommendation: Expand promotional coverage in underperforming regions "
                "and prioritize high-lift promotion types (BOGO, Bundle Offer)."
            )
        else:
            insight = (
                f"Promotions showed limited impact. Promoted avg: {promo_units:.0f} units, "
                f"Non-promoted avg: {non_units:.0f} units."
            )
            rec = "Recommendation: Review discount depth and promotion type mix."
        return insight, rec

    def _insight_regional_comparison(
        self, df: pd.DataFrame, analytics: AnalyticsEngine
    ) -> tuple[str, str]:
        if df.empty or len(df) < 2:
            return "Insufficient data for regional comparison.", ""

        df_sorted = df.sort_values("total_revenue", ascending=False)
        leader = df_sorted.iloc[0]
        runner = df_sorted.iloc[1]
        rev_diff_pct = 0.0
        if runner["total_revenue"] > 0:
            rev_diff_pct = round(
                ((leader["total_revenue"] - runner["total_revenue"]) / runner["total_revenue"]) * 100, 1
            )

        insight = (
            f"**{leader['region']}** region outperformed **{runner['region']}** with "
            f"{self._format_inr(float(leader['total_revenue']))} revenue "
            f"({rev_diff_pct}% higher). "
            f"Units sold: {int(leader['total_units']):,} vs {int(runner['total_units']):,}."
        )
        rec = f"Recommendation: Increase inventory allocation and marketing spend for {leader['region']}."
        return insight, rec

    def _insight_inventory_reduction(
        self, df: pd.DataFrame, analytics: AnalyticsEngine
    ) -> tuple[str, str]:
        if df.empty:
            return "No inventory reduction data available.", ""
        top = df.iloc[0]
        avg_pct = float(df["reduction_pct"].mean()) if "reduction_pct" in df.columns else 0
        insight = (
            f"**{top['product']}** achieved the highest inventory reduction "
            f"({float(top['avg_reduction']):.0f} units avg). "
            f"Overall promotional inventory reduced by **{avg_pct:.1f}%** on average."
        )
        rec = "Recommendation: Replicate successful clearance strategies for slow-moving SKUs."
        return insight, rec

    def _insight_highest_selling(
        self, df: pd.DataFrame, analytics: AnalyticsEngine
    ) -> tuple[str, str]:
        if df.empty:
            return "No product sales data found.", ""
        row = df.iloc[0]
        insight = (
            f"**{row['product']}** is the highest selling product with "
            f"**{int(row['total_units']):,} units** sold, generating "
            f"{self._format_inr(float(row['total_revenue']))} in revenue."
        )
        rec = f"Recommendation: Ensure adequate stock levels for {row['product']} across all regions."
        return insight, rec

    def _insight_last_month_revenue(
        self, df: pd.DataFrame, analytics: AnalyticsEngine
    ) -> tuple[str, str]:
        if df.empty:
            return "No revenue data for the latest month.", ""
        row = df.iloc[0]
        monthly = analytics.get_monthly_sales()
        trend_note = ""
        if len(monthly) >= 2:
            latest_rev = float(monthly.iloc[-1]["total_revenue"])
            prev_rev = float(monthly.iloc[-2]["total_revenue"])
            if prev_rev > 0:
                change = round(((latest_rev - prev_rev) / prev_rev) * 100, 1)
                direction = "increased" if change > 0 else "decreased"
                trend_note = f" Revenue {direction} by **{abs(change)}%** vs prior month."

        insight = (
            f"**{row['month_name']}** revenue: {self._format_inr(float(row['total_revenue']))} "
            f"from {int(row['total_units']):,} units sold.{trend_note}"
        )
        rec = "Recommendation: Align promotional calendar with peak demand months."
        return insight, rec

    def _insight_top_campaigns(
        self, df: pd.DataFrame, analytics: AnalyticsEngine
    ) -> tuple[str, str]:
        if df.empty:
            return "No campaign data available.", ""
        top = df.iloc[0]
        insight = (
            f"**{top['campaign_name']}** is the best performing campaign with "
            f"{self._format_inr(float(top['total_revenue']))} revenue and "
            f"{int(top['total_units']):,} units sold."
        )
        rec = "Recommendation: Scale the top campaign's mechanics to upcoming seasonal windows."
        return insight, rec

    def _insight_top_region(
        self, df: pd.DataFrame, analytics: AnalyticsEngine
    ) -> tuple[str, str]:
        if df.empty:
            return "No regional data available.", ""
        top = df.iloc[0]
        total_rev = df["total_revenue"].sum()
        share = round((top["total_revenue"] / total_rev) * 100, 1) if total_rev > 0 else 0
        insight = (
            f"**{top['region']}** is the top region with "
            f"{self._format_inr(float(top['total_revenue']))} revenue "
            f"({share}% of total) and {int(top['total_units']):,} units sold."
        )
        rec = f"Recommendation: Use {top['region']} as benchmark for other regions."
        return insight, rec

    def _insight_inventory_status(
        self, df: pd.DataFrame, analytics: AnalyticsEngine
    ) -> tuple[str, str]:
        if df.empty:
            return "No inventory status data.", ""
        lowest = df.iloc[0]
        highest = df.iloc[-1]
        insight = (
            f"**{lowest['region']}** has the lowest remaining inventory "
            f"({float(lowest['avg_remaining']):.0f} units avg). "
            f"**{highest['region']}** holds the highest ({float(highest['avg_remaining']):.0f} units)."
        )
        rec = f"Recommendation: Replenish stock in {lowest['region']} to avoid stockouts."
        return insight, rec

    def _insight_weekly_sales(
        self, df: pd.DataFrame, analytics: AnalyticsEngine
    ) -> tuple[str, str]:
        if df.empty:
            return "No weekly sales data.", ""
        peak = df.loc[df["total_revenue"].idxmax()]
        trough = df.loc[df["total_revenue"].idxmin()]
        insight = (
            f"Weekly sales peak at **Week {int(peak['week_num'])}** "
            f"({self._format_inr(float(peak['total_revenue']))}). "
            f"Lowest week: **Week {int(trough['week_num'])}** "
            f"({self._format_inr(float(trough['total_revenue']))})."
        )
        rec = "Recommendation: Schedule promotions around historically low-demand weeks."
        return insight, rec

    def _insight_monthly_sales(
        self, df: pd.DataFrame, analytics: AnalyticsEngine
    ) -> tuple[str, str]:
        if df.empty:
            return "No monthly sales data.", ""
        peak = df.loc[df["total_revenue"].idxmax()]
        insight = (
            f"**{peak['month_name']}** recorded peak sales at "
            f"{self._format_inr(float(peak['total_revenue']))} "
            f"({int(peak['total_units']):,} units)."
        )
        rec = "Recommendation: Pre-build inventory 4-6 weeks before peak month."
        return insight, rec

    def _insight_top_products(
        self, df: pd.DataFrame, analytics: AnalyticsEngine
    ) -> tuple[str, str]:
        if df.empty:
            return "No product data.", ""
        top3 = df.head(3)
        lines = [
            f"{i+1}. **{row['product']}** — {self._format_inr(float(row['total_revenue']))}"
            for i, (_, row) in enumerate(top3.iterrows())
        ]
        insight = "Top products by revenue:\n" + "\n".join(lines)
        rec = f"Recommendation: Focus trade spend on {top3.iloc[0]['product']}."
        return insight, rec

    def _insight_revenue_by_promotion(
        self, df: pd.DataFrame, analytics: AnalyticsEngine
    ) -> tuple[str, str]:
        promo_row = df[df["promotion"] == "Yes"] if "promotion" in df.columns else pd.DataFrame()
        if promo_row.empty:
            return "No promotional revenue data.", ""
        rev = float(promo_row.iloc[0]["total_revenue"])
        insight = f"Promotions generated **{self._format_inr(rev)}** in total revenue."
        rec = "Recommendation: Optimize promotion ROI by tracking margin alongside revenue."
        return insight, rec

    def _insight_category_revenue(
        self, df: pd.DataFrame, analytics: AnalyticsEngine
    ) -> tuple[str, str]:
        if df.empty:
            return "No category data.", ""
        top = df.iloc[0]
        insight = (
            f"**{top['category']}** leads with {self._format_inr(float(top['total_revenue']))} revenue."
        )
        rec = "Recommendation: Expand juice portfolio in high-growth regions."
        return insight, rec

    def _insight_average_discount(
        self, df: pd.DataFrame, analytics: AnalyticsEngine
    ) -> tuple[str, str]:
        kpi = analytics.get_average_discount()
        insight = f"Average promotional discount is **{kpi.value}%** across {kpi.details.get('promo_count', 0)} transactions."
        rec = "Recommendation: Test lower discount depths to protect margins."
        return insight, rec

    def _insight_highest_margin(
        self, df: pd.DataFrame, analytics: AnalyticsEngine
    ) -> tuple[str, str]:
        if df.empty:
            return "No margin data.", ""
        top = df.iloc[0]
        insight = (
            f"**{top['product']}** has the highest margin at **{float(top['avg_margin']):.1f}%** "
            f"with {self._format_inr(float(top['total_profit']))} total profit."
        )
        rec = f"Recommendation: Prioritize {top['product']} in premium channel placements."
        return insight, rec

    def _insight_product_comparison(
        self, df: pd.DataFrame, analytics: AnalyticsEngine
    ) -> tuple[str, str]:
        if df.empty:
            return "No product comparison data.", ""
        summary = df.groupby("product")["total_revenue"].sum().sort_values(ascending=False).head(3)
        lines = [f"**{prod}**: {self._format_inr(float(rev))}" for prod, rev in summary.items()]
        insight = "Product revenue comparison:\n" + "\n".join(lines)
        rec = "Recommendation: Balance portfolio between volume leaders and margin contributors."
        return insight, rec

    def _insight_generic(
        self, df: pd.DataFrame, analytics: AnalyticsEngine
    ) -> tuple[str, str]:
        kpis = analytics.get_sales_kpis()
        insight = (
            f"Dataset overview: {kpis['total_units'].value:,} units sold, "
            f"{self._format_inr(float(kpis['total_revenue'].value))} total revenue "
            f"across {kpis['txn_count'].value:,} transactions."
        )
        rec = "Try asking about promotions, regions, products, or campaigns for deeper insights."
        return insight, rec


class FMCGAIAssistant:
    """
    Main AI Assistant orchestrating the full analytics pipeline.

    Pipeline:
        1. Intent Detection (rule-based or OpenAI)
        2. SQL Generation (template-based)
        3. Database Query Execution
        4. Pandas Analysis
        5. Business Insight Generation
        6. Natural Language Response
    """

    def __init__(
        self,
        analytics_engine: AnalyticsEngine,
        use_openai: bool = False,
        api_key: Optional[str] = None,
    ) -> None:
        """
        Initialize the AI Assistant.

        Args:
            analytics_engine: Configured AnalyticsEngine instance.
            use_openai: Enable OpenAI for intent detection.
            api_key: OpenAI API key.
        """
        self.analytics = analytics_engine
        self.intent_detector = IntentDetector(use_openai=use_openai, api_key=api_key)
        self.sql_generator = SQLGenerator()
        self.insight_generator = BusinessInsightGenerator()
        logger.info("FMCG AI Assistant initialized (OpenAI=%s)", use_openai)

    def ask(self, question: str) -> AssistantResponse:
        """
        Process a natural language business question end-to-end.

        Args:
            question: User's business question in natural language.

        Returns:
            AssistantResponse with insight, data, and metadata.
        """
        logger.info("Processing question: %s", question)

        # Step 1: Intent Detection
        intent = self.intent_detector.detect(question)

        # Step 2: SQL Generation
        generated: GeneratedQuery = self.sql_generator.generate(intent, question)

        # Step 3: Database Query
        df = self.analytics.execute_query(generated.sql, generated.params)

        # Step 4: Pandas Analysis (additional derived metrics if needed)
        df = self._enrich_dataframe(intent, df)

        # Step 5 & 6: Business Insight + NL Response
        insight, recommendation = self.insight_generator.generate(
            intent, df, question, self.analytics
        )

        response = AssistantResponse(
            question=question,
            intent=intent.value,
            sql_executed=generated.sql.strip(),
            data=df,
            insight=insight,
            recommendation=recommendation,
            metadata={
                "description": generated.description,
                "row_count": len(df),
            },
        )

        logger.info("Response generated for intent: %s", intent.value)
        return response

    def _enrich_dataframe(self, intent: QueryIntent, df: pd.DataFrame) -> pd.DataFrame:
        """Apply additional pandas transformations for specific intents."""
        if intent == QueryIntent.WEEKLY_SALES and not df.empty and len(df) > 1:
            df = df.copy()
            df["wow_change_pct"] = df["total_revenue"].pct_change().round(4) * 100
        if intent == QueryIntent.MONTHLY_SALES and not df.empty and len(df) > 1:
            df = df.copy()
            df["mom_change_pct"] = df["total_revenue"].pct_change().round(4) * 100
        return df

    def format_response(self, response: AssistantResponse) -> str:
        """
        Format AssistantResponse as clean, assessment-ready output.

        Args:
            response: Structured assistant response.

        Returns:
            Formatted string for display.
        """
        # Strip markdown bold markers for cleaner console / doc output
        insight = response.insight.replace("**", "")
        recommendation = response.recommendation.replace("**", "")

        lines = [
            f"Question : {response.question}",
            f"Intent   : {response.intent}",
            "",
            "Insight:",
            insight,
            "",
        ]
        if recommendation:
            lines.extend([recommendation, ""])
        if not response.data.empty:
            lines.append("Data Summary:")
            lines.append(response.data.head(10).to_string(index=False))
        return "\n".join(lines)
