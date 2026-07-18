"""
Streamlit Frontend - FMCG Analytics AI Assistant.

Enterprise-grade web UI with dashboard, AI chat, analytics explorer,
data viewer, SQL pipeline transparency, and full project documentation.
"""

from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from ai_assistant import FMCGAIAssistant
from analytics_engine import AnalyticsEngine
from app import PROJECT_ROOT, SAMPLE_QUESTIONS, ensure_database
from database_loader import DatabaseLoader

# ---------------------------------------------------------------------------
# Page config & theme
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="FMCG Analytics AI Assistant | OneTapp",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

BRAND = {
    "primary": "#1E3A8A",
    "accent": "#2563EB",
    "success": "#059669",
    "warning": "#D97706",
    "bg": "#F1F5F9",
}

PAGES = [
    "Home",
    "Dashboard",
    "AI Assistant",
    "Analytics",
    "Data Explorer",
    "SQL Pipeline",
    "Documentation",
]

st.markdown(
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');
    html, body, [class*="css"] {{ font-family: 'Inter', sans-serif; }}
    .hero {{
        background: linear-gradient(135deg, {BRAND['primary']} 0%, {BRAND['accent']} 100%);
        padding: 2rem 2.5rem;
        border-radius: 16px;
        color: white;
        margin-bottom: 1.5rem;
        box-shadow: 0 10px 40px rgba(30, 58, 138, 0.25);
    }}
    .hero h1 {{ margin: 0; font-size: 2rem; font-weight: 700; }}
    .hero p {{ margin: 0.5rem 0 0; opacity: 0.92; font-size: 1.05rem; }}
    .badge {{
        display: inline-block;
        background: rgba(255,255,255,0.2);
        padding: 0.35rem 0.85rem;
        border-radius: 999px;
        font-size: 0.8rem;
        margin-right: 0.5rem;
        margin-top: 0.75rem;
    }}
    div[data-testid="stMetric"] {{
        background: white;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 14px 18px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.04);
    }}
    .card {{
        background: white;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 1.25rem;
        margin-bottom: 1rem;
        box-shadow: 0 2px 8px rgba(0,0,0,0.04);
    }}
    .footer {{
        text-align: center;
        color: #64748B;
        font-size: 0.85rem;
        padding: 2rem 0 1rem;
        border-top: 1px solid #E2E8F0;
        margin-top: 2rem;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def load_csv_data() -> pd.DataFrame:
    """Load CSV once (thread-safe read-only cache)."""
    csv_path = PROJECT_ROOT / "data" / "sales_data.csv"
    return pd.read_csv(csv_path) if csv_path.exists() else pd.DataFrame()


def reset_services() -> None:
    """Clear cached services (e.g. after DB connection error)."""
    for key in ("assistant", "engine"):
        st.session_state.pop(key, None)


def init_services() -> tuple[FMCGAIAssistant, AnalyticsEngine, pd.DataFrame]:
    """
    Bootstrap assistant and engine using session state.

    Uses check_same_thread=False so SQLite works across Streamlit reruns/threads.
    """
    if "assistant" not in st.session_state or "engine" not in st.session_state:
        db_path = ensure_database()
        conn = DatabaseLoader.get_connection(db_path, check_same_thread=False)
        engine = AnalyticsEngine(conn)
        st.session_state.engine = engine
        st.session_state.assistant = FMCGAIAssistant(analytics_engine=engine)

    raw_df = load_csv_data()
    return st.session_state.assistant, st.session_state.engine, raw_df


def _ensure_chat_state() -> None:
    """Initialize chat session state keys."""
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "pending_question" not in st.session_state:
        st.session_state.pending_question = None


def _msg_from_response(resp) -> dict:
    """Convert AssistantResponse to chat message."""
    insight = (resp.insight or "No insight generated.").replace("**", "")
    rec = resp.recommendation.replace("**", "") if resp.recommendation else ""
    text = f"**Insight**\n\n{insight}"
    if rec:
        text += f"\n\n**Recommendation**\n\n{rec}"
    return {
        "role": "assistant",
        "content": text,
        "intent": resp.intent,
        "data": resp.data,
        "sql": resp.sql_executed,
    }


def _process_pending_question(assistant: FMCGAIAssistant) -> None:
    """Process queued question at start of run (reliable Streamlit pattern)."""
    question = st.session_state.get("pending_question")
    if not question:
        return

    st.session_state.pending_question = None
    st.session_state.messages.append({"role": "user", "content": question})

    try:
        with st.spinner("Analyzing your question..."):
            resp = assistant.ask(question)
        st.session_state.messages.append(_msg_from_response(resp))
    except Exception as exc:
        st.session_state.messages.append({
            "role": "assistant",
            "content": f"**Error**\n\nCould not process question: {exc}",
            "intent": "error",
            "data": pd.DataFrame(),
            "sql": "",
        })
        reset_services()


def fmt_inr(value: float) -> str:
    """Format INR for display."""
    if value >= 10_000_000:
        return f"Rs.{value / 10_000_000:.2f} Cr"
    if value >= 100_000:
        return f"Rs.{value / 100_000:.2f} L"
    return f"Rs.{value:,.0f}"


def render_hero() -> None:
    """Top hero banner."""
    st.markdown(
        """
        <div class="hero">
            <h1>📊 FMCG Analytics AI Assistant</h1>
            <p>OneTapp Consulting Assessment · AI-Powered Beverage Sales Intelligence</p>
            <span class="badge">SQLite</span>
            <span class="badge">Pandas</span>
            <span class="badge">NLP Intent Detection</span>
            <span class="badge">1,200 Records</span>
            <span class="badge">6 Products · 4 Regions</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar(engine: AnalyticsEngine) -> str:
    """Sidebar navigation and live KPIs."""
    st.sidebar.image(
        "https://img.icons8.com/fluency/96/combo-chart.png",
        width=80,
    )
    st.sidebar.title("FMCG Analytics")
    st.sidebar.caption("Natural Language BI Assistant")

    page = st.sidebar.selectbox("Navigate", PAGES, label_visibility="collapsed")

    st.sidebar.markdown("---")
    st.sidebar.subheader("Live KPIs")
    try:
        sales = engine.get_sales_kpis()
        rev = engine.get_revenue_kpis()
        promo = engine.get_promotion_kpis()
        st.sidebar.metric("Revenue", fmt_inr(float(rev["total_revenue"].value)))
        st.sidebar.metric("Profit", fmt_inr(float(rev["total_profit"].value)))
        st.sidebar.metric("Promo Lift", f"{promo['sales_lift_pct'].value}%")
        st.sidebar.metric("Top Region", str(engine.get_top_region().value))
        st.sidebar.metric("Records", f"{sales['txn_count'].value:,}")
    except Exception:
        st.sidebar.warning("Loading metrics...")

    st.sidebar.markdown("---")
    st.sidebar.info(
        "**Pipeline:** Question → Intent → SQL → Analytics → Insight"
    )
    st.sidebar.caption(f"Updated: {datetime.now().strftime('%d %b %Y, %H:%M')}")

    return page


def page_home(engine: AnalyticsEngine, assistant: FMCGAIAssistant) -> None:
    """Landing page with overview."""
    st.subheader("Welcome")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(
            """
            <div class="card">
            <h4>🎯 Business Problem</h4>
            <p>Analysts manually build SQL reports and dashboards,
            delaying FMCG promotional and inventory decisions by days.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            """
            <div class="card">
            <h4>🤖 AI Solution</h4>
            <p>Ask questions in plain English. The assistant detects intent,
            runs SQL, analyzes data, and returns actionable business insights.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            """
            <div class="card">
            <h4>📈 Key Capabilities</h4>
            <p>Promotion analysis · Regional comparison · Campaign ROI ·
            Inventory tracking · Weekly/monthly trends · Product rankings</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("### Quick Insights")
    sales = engine.get_sales_kpis()
    rev = engine.get_revenue_kpis()
    promo = engine.get_promotion_kpis()
    best = engine.get_best_campaign()
    top_prod = engine.get_highest_selling_product()

    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Total Revenue", fmt_inr(float(rev["total_revenue"].value)))
    m2.metric("Units Sold", f"{sales['total_units'].value:,}")
    m3.metric("Promo Lift", f"{promo['sales_lift_pct'].value}%")
    m4.metric("Best Campaign", str(best.value)[:18])
    m5.metric("Top Product", str(top_prod.value))

    st.markdown("### Try a Sample Question")
    qcols = st.columns(2)
    for i, q in enumerate(SAMPLE_QUESTIONS[:6]):
        if qcols[i % 2].button(q, key=f"home_q_{i}", use_container_width=True):
            _ensure_chat_state()
            st.session_state.pending_question = q
            st.session_state["nav_page"] = "AI Assistant"
            st.rerun()

    st.markdown("### AI Pipeline")
    st.code(
        "User Question → Intent Detection → SQL Generation → SQLite Query\n"
        "→ Pandas Analysis → Business Insight → Recommendation → Response",
        language="text",
    )


def page_dashboard(engine: AnalyticsEngine) -> None:
    """Executive dashboard."""
    st.subheader("Executive Dashboard")

    sales = engine.get_sales_kpis()
    rev = engine.get_revenue_kpis()
    promo = engine.get_promotion_kpis()
    inv = engine.get_inventory_kpis()

    k1, k2, k3, k4, k5, k6 = st.columns(6)
    k1.metric("Revenue", fmt_inr(float(rev["total_revenue"].value)))
    k2.metric("Profit", fmt_inr(float(rev["total_profit"].value)))
    k3.metric("Units", f"{sales['total_units'].value:,}")
    k4.metric("Margin", f"{rev['avg_margin'].value}%")
    k5.metric("Promo Lift", f"{promo['sales_lift_pct'].value}%")
    k6.metric("Inv. Reduction", f"{inv['avg_reduction_pct'].value}%")

    r1, r2 = st.columns(2)
    with r1:
        regional = engine.get_regional_kpis()
        fig = px.bar(
            regional, x="region", y="total_revenue", color="region",
            title="Revenue by Region", text="total_revenue",
            color_discrete_sequence=["#2563EB", "#059669", "#D97706", "#7C3AED"],
        )
        fig.update_traces(texttemplate="Rs.%{text:,.0f}", textposition="outside")
        fig.update_layout(showlegend=False, height=400, plot_bgcolor="white")
        st.plotly_chart(fig, use_container_width=True)

    with r2:
        products = engine.get_top_products(6)
        fig2 = px.bar(
            products, x="total_units", y="product", orientation="h",
            title="Top Products (Units Sold)", color="total_revenue",
            color_continuous_scale="Blues",
        )
        fig2.update_layout(height=400, plot_bgcolor="white")
        st.plotly_chart(fig2, use_container_width=True)

    r3, r4 = st.columns(2)
    with r3:
        monthly = engine.get_monthly_sales()
        fig3 = px.area(
            monthly, x="month_name", y="total_revenue",
            title="Monthly Revenue Trend", markers=True,
        )
        fig3.update_traces(line_color="#2563EB", fillcolor="rgba(37,99,235,0.15)")
        fig3.update_layout(height=380, plot_bgcolor="white")
        st.plotly_chart(fig3, use_container_width=True)

    with r4:
        weekly = engine.get_weekly_sales().head(20)
        fig4 = px.line(
            weekly, x="week_num", y="total_revenue",
            title="Weekly Sales Trend (First 20 Weeks)", markers=True,
        )
        fig4.update_traces(line_color="#059669")
        fig4.update_layout(height=380, plot_bgcolor="white")
        st.plotly_chart(fig4, use_container_width=True)

    st.markdown("### Campaign & Category Breakdown")
    c1, c2 = st.columns(2)
    with c1:
        camps = engine.get_campaign_kpis().head(5)
        fig5 = px.pie(
            camps, names="campaign_name", values="total_revenue",
            title="Top Campaigns Share", hole=0.45,
            color_discrete_sequence=px.colors.qualitative.Set2,
        )
        st.plotly_chart(fig5, use_container_width=True)
    with c2:
        cats = engine.get_category_revenue()
        fig6 = px.bar(
            cats, x="category", y="total_revenue",
            title="Revenue by Category", color="category",
        )
        fig6.update_layout(showlegend=False, height=350)
        st.plotly_chart(fig6, use_container_width=True)


def page_chat(assistant: FMCGAIAssistant) -> None:
    """AI chat assistant."""
    st.subheader("AI Business Assistant")
    st.caption("Natural language → Intent → SQL → Insight → Recommendation")

    _ensure_chat_state()
    _process_pending_question(assistant)

    # Display chat history
    if not st.session_state.messages:
        st.info("Ask a question below or click a quick question button to get started.")

    for idx, msg in enumerate(st.session_state.messages):
        avatar = "🧑‍💼" if msg["role"] == "user" else "🤖"
        with st.chat_message(msg["role"], avatar=avatar):
            st.markdown(msg["content"])
            if msg.get("intent") and msg["role"] == "assistant":
                st.caption(f"Intent detected: `{msg['intent']}`")
            if msg.get("data") is not None and not msg["data"].empty:
                with st.expander("📋 Data Table", expanded=False):
                    st.dataframe(msg["data"], use_container_width=True, hide_index=True)
            if msg.get("sql"):
                with st.expander("🔍 SQL Query", expanded=False):
                    st.code(msg["sql"], language="sql")

    st.markdown("---")
    st.markdown("**Quick Questions**")
    for row in range(2):
        cols = st.columns(5)
        for i, q in enumerate(SAMPLE_QUESTIONS[row * 5 : (row + 1) * 5]):
            if cols[i].button(q[:35], key=f"chat_{row}_{i}", use_container_width=True):
                st.session_state.pending_question = q
                st.rerun()

    # Chat input — queue question for next run
    if prompt := st.chat_input("Ask a business question, e.g. Did promotions increase sales?"):
        st.session_state.pending_question = prompt
        st.rerun()

    if st.session_state.messages:
        b1, b2, b3 = st.columns(3)
        if b1.button("Clear Chat", use_container_width=True):
            st.session_state.messages = []
            st.session_state.pending_question = None
            st.rerun()
        if b2.button("Reset Connection", use_container_width=True):
            reset_services()
            st.session_state.messages = []
            st.rerun()
        with b3:
            export = "\n\n---\n\n".join(
                f"{m['role'].upper()}: {m['content']}" for m in st.session_state.messages
            )
            st.download_button(
                "Export Chat",
                export,
                file_name="chat_export.md",
                mime="text/markdown",
                use_container_width=True,
            )


def page_analytics(engine: AnalyticsEngine) -> None:
    """Analytics explorer."""
    st.subheader("Analytics Explorer")
    t1, t2, t3, t4, t5 = st.tabs(
        ["Regional", "Products", "Promotions", "Inventory", "Trends"]
    )

    with t1:
        reg = engine.get_regional_kpis()
        fig = go.Figure()
        fig.add_trace(go.Bar(name="Revenue", x=reg["region"], y=reg["total_revenue"], marker_color="#2563EB"))
        fig.add_trace(go.Bar(name="Profit", x=reg["region"], y=reg["total_profit"], marker_color="#059669"))
        fig.update_layout(barmode="group", title="Regional Performance", height=420)
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(reg, use_container_width=True, hide_index=True)
        st.markdown("**North vs South**")
        st.dataframe(engine.compare_regions("North", "South"), use_container_width=True, hide_index=True)

    with t2:
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Top Products**")
            st.dataframe(engine.get_top_products(10), use_container_width=True, hide_index=True)
        with c2:
            st.markdown("**Highest Margin**")
            st.dataframe(engine.get_highest_margin_products(10), use_container_width=True, hide_index=True)

    with t3:
        pk = engine.get_promotion_kpis()
        p1, p2, p3 = st.columns(3)
        p1.metric("Promoted Units", f"{pk['promo_avg_units'].value:.0f}")
        p2.metric("Non-Promo Units", f"{pk['non_promo_avg_units'].value:.0f}")
        p3.metric("Lift", f"{pk['sales_lift_pct'].value}%")
        promo_df = engine.get_promotion_effectiveness()
        fig = px.sunburst(
            promo_df, path=["promotion", "promotion_type"], values="avg_revenue",
            title="Promotion Effectiveness",
        )
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(engine.get_campaign_kpis(), use_container_width=True, hide_index=True)

    with t4:
        ik = engine.get_inventory_kpis()
        i1, i2, i3 = st.columns(3)
        i1.metric("Before", f"{ik['avg_inventory_before'].value:.0f}")
        i2.metric("After", f"{ik['avg_inventory_after'].value:.0f}")
        i3.metric("Reduction", f"{ik['avg_reduction_pct'].value}%")
        inv = engine.get_inventory_status()
        st.plotly_chart(
            px.bar(inv, x="region", y="avg_remaining", color="region", title="Inventory by Region"),
            use_container_width=True,
        )
        st.dataframe(engine.get_inventory_reduction_by_product(), use_container_width=True, hide_index=True)

    with t5:
        monthly = engine.get_monthly_sales()
        weekly = engine.get_weekly_sales()
        st.plotly_chart(
            px.line(monthly, x="month_name", y="total_revenue", markers=True, title="Monthly Trend"),
            use_container_width=True,
        )
        st.plotly_chart(
            px.line(weekly, x="week_num", y="total_revenue", title="Weekly Trend"),
            use_container_width=True,
        )


def page_data(raw_df: pd.DataFrame) -> None:
    """Raw data explorer."""
    st.subheader("Data Explorer")
    st.caption("Browse the FMCG sales dataset and schema")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Rows", f"{len(raw_df):,}")
    c2.metric("Columns", len(raw_df.columns))
    c3.metric("Products", raw_df["Product"].nunique() if not raw_df.empty else 0)
    c4.metric("Regions", raw_df["Region"].nunique() if not raw_df.empty else 0)

    st.markdown("### Filters")
    f1, f2, f3 = st.columns(3)
    regions = f1.multiselect("Region", sorted(raw_df["Region"].unique()) if not raw_df.empty else [])
    products = f2.multiselect("Product", sorted(raw_df["Product"].unique()) if not raw_df.empty else [])
    promo = f3.selectbox("Promotion", ["All", "Yes", "No"])

    filtered = raw_df.copy()
    if regions:
        filtered = filtered[filtered["Region"].isin(regions)]
    if products:
        filtered = filtered[filtered["Product"].isin(products)]
    if promo != "All":
        filtered = filtered[filtered["Promotion"] == promo]

    st.markdown(f"**Showing {len(filtered):,} of {len(raw_df):,} records**")
    st.dataframe(filtered, use_container_width=True, height=400)

    st.download_button(
        "Download Filtered CSV",
        filtered.to_csv(index=False),
        file_name="fmcg_filtered.csv",
        mime="text/csv",
    )

    st.markdown("### Column Schema")
    schema = pd.DataFrame({
        "Column": raw_df.columns,
        "Type": [str(raw_df[c].dtype) for c in raw_df.columns],
        "Sample": [str(raw_df[c].iloc[0]) if len(raw_df) else "" for c in raw_df.columns],
    })
    st.dataframe(schema, use_container_width=True, hide_index=True)


def page_sql(assistant: FMCGAIAssistant) -> None:
    """SQL pipeline tester."""
    st.subheader("SQL & AI Pipeline")
    st.markdown(
        """
        | Step | Component | Description |
        |------|-----------|-------------|
        | 1 | Intent Detector | Maps NL question to analytical intent |
        | 2 | SQL Generator | Produces parameterized SQL template |
        | 3 | Analytics Engine | Executes query on SQLite |
        | 4 | Insight Generator | Creates business narrative + recommendation |
        """
    )

    col1, col2 = st.columns([1, 2])
    with col1:
        st.markdown("**Supported Intents**")
        for intent in [
            "promotion_effectiveness", "regional_comparison", "top_region",
            "highest_selling", "top_campaigns", "inventory_status",
            "weekly_sales", "monthly_sales", "last_month_revenue",
        ]:
            st.code(intent)

    with col2:
        test_q = st.selectbox("Test Question", SAMPLE_QUESTIONS)
        custom_q = st.text_input("Or type custom question", placeholder="Compare East and West")
        question = custom_q.strip() if custom_q.strip() else test_q

        if st.button("Run Full Pipeline", type="primary"):
            try:
                with st.spinner("Running AI pipeline..."):
                    st.session_state.pipeline_result = assistant.ask(question)
                st.session_state.pipeline_question = question
            except Exception as exc:
                st.session_state.pipeline_result = None
                st.error(f"Pipeline error: {exc}")
                reset_services()

    if st.session_state.get("pipeline_result"):
        resp = st.session_state.pipeline_result
        st.divider()
        st.success(f"Question: {st.session_state.get('pipeline_question', '')}")
        st.markdown(f"**Intent:** `{resp.intent}`")

        st.markdown("**Business Insight**")
        st.info(resp.insight.replace("**", ""))

        if resp.recommendation:
            st.markdown("**Recommendation**")
            st.warning(resp.recommendation.replace("**", ""))

        st.markdown("**Executed SQL**")
        st.code(resp.sql_executed, language="sql")

        st.markdown("**Query Results**")
        st.dataframe(resp.data, use_container_width=True, hide_index=True)


def page_docs() -> None:
    """Project documentation."""
    st.subheader("Documentation")

    t1, t2, t3, t4 = st.tabs(["Overview", "Modules", "Architecture", "Sample Results"])

    with t1:
        st.markdown(
            """
            ### AI Powered FMCG Analytics Assistant
            **OneTapp Consulting — AI Engineer Assessment**

            Converts natural language business questions into SQL-driven insights
            for FMCG beverage sales across North, South, East, and West regions.

            **Products:** Coca-Cola, Pepsi, Sprite, Fanta, Maaza, Minute Maid
            """
        )
        st.markdown("**Supported Questions**")
        for i, q in enumerate(SAMPLE_QUESTIONS, 1):
            st.markdown(f"{i}. {q}")

    with t2:
        modules = [
            ("dataset_generator.py", "Generates 1200+ row synthetic FMCG dataset"),
            ("database_loader.py", "ETL: CSV → SQLite with indexes"),
            ("analytics_engine.py", "Reusable KPI functions (Sales, Promo, Region)"),
            ("sql_generator.py", "Intent detection + SQL template mapping"),
            ("ai_assistant.py", "Full NL → Insight pipeline orchestration"),
            ("app.py", "CLI entry point"),
            ("streamlit_app.py", "Web UI (this dashboard)"),
        ]
        for name, desc in modules:
            st.markdown(f"**`{name}`** — {desc}")

    with t3:
        arch = PROJECT_ROOT / "diagrams" / "architecture.md"
        if arch.exists():
            st.markdown(arch.read_text(encoding="utf-8"))
        st.code(
            "User → Streamlit → AI Assistant → Intent → SQL → SQLite → Pandas → Insight",
            language="text",
        )

    with t4:
        sample = PROJECT_ROOT / "outputs" / "sample_results.md"
        if sample.exists():
            st.markdown(sample.read_text(encoding="utf-8"))
        else:
            st.warning("Run `python src/app.py --demo` to generate sample results.")


def render_footer() -> None:
    """Page footer."""
    st.markdown(
        """
        <div class="footer">
        OneTapp Consulting AI Engineer Assessment · FMCG Analytics AI Assistant ·
        Python · SQLite · Pandas · Streamlit
        </div>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    """Application entry point."""
    render_hero()
    assistant, engine, raw_df = init_services()
    page = render_sidebar(engine)

    # Navigation override from home page sample questions
    if st.session_state.get("nav_page"):
        page = st.session_state.pop("nav_page")

    pages = {
        "Home": lambda: page_home(engine, assistant),
        "Dashboard": lambda: page_dashboard(engine),
        "AI Assistant": lambda: page_chat(assistant),
        "Analytics": lambda: page_analytics(engine),
        "Data Explorer": lambda: page_data(raw_df),
        "SQL Pipeline": lambda: page_sql(assistant),
        "Documentation": page_docs,
    }
    pages[page]()
    render_footer()


if __name__ == "__main__":
    main()
