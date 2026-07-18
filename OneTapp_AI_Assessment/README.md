# AI Powered FMCG Analytics Assistant

**OneTapp Consulting — AI Engineer Hiring Assessment**

An enterprise-grade conversational analytics assistant that transforms natural language business questions into SQL-driven insights for FMCG beverage sales data.

---

## Overview

Business users in Consumer Goods companies frequently ask questions like *"Did last month's promotion improve sales?"* or *"Which region had the highest revenue?"* Today, analysts manually build dashboards and SQL reports — delaying decisions.

This solution provides an **AI Assistant** that:

- Understands natural language questions
- Detects analytical intent
- Generates and executes SQL queries against SQLite
- Performs pandas-based analysis
- Returns business-friendly insights with actionable recommendations

Built with **Python**, **SQLite**, and **Pandas** — no paid APIs required for core functionality.

---

## Architecture

```
User Question → Intent Detection → SQL Generation → Database Query
    → Pandas Analysis → Business Insight Generator → NL Response
```

See [diagrams/architecture.md](diagrams/architecture.md) for detailed Mermaid diagrams.

### Key Design Decisions

| Decision | Rationale |
|----------|-----------|
| Rule-based intent detection (default) | Deterministic, zero-cost, interview-demo friendly |
| OpenAI abstraction (optional) | Supports LLM-enhanced paraphrase handling when API key available |
| SQLite + Pandas | Lightweight, portable, no infrastructure dependency |
| Modular clean architecture | Each layer independently testable and swappable |
| Template SQL generation | Prevents SQL injection; auditable query logic |

---

## Features

- **10+ Supported Question Types**: Promotions, regions, products, campaigns, inventory, trends
- **Reusable Analytics Engine**: Sales, Revenue, Promotion, Inventory, Regional, Campaign KPIs
- **Business Insight Generator**: Converts raw data into narratives with recommendations
- **Dual-Mode AI**: Rule-based (default) + optional OpenAI intent classification
- **Full ETL Pipeline**: CSV generation → SQLite load → indexed queries
- **Interactive CLI**: REPL mode for conversational analytics
- **Streamlit Web UI**: Dashboard, chat, charts, SQL explorer, and project docs

---

## Folder Structure

```
OneTapp_AI_Assessment/
├── README.md
├── requirements.txt
├── Design_Document.md
├── data/
│   └── sales_data.csv
├── database/
│   └── fmcg.db
├── sql/
│   ├── create_tables.sql
│   └── business_queries.sql
├── src/
│   ├── dataset_generator.py
│   ├── database_loader.py
│   ├── analytics_engine.py
│   ├── sql_generator.py
│   ├── ai_assistant.py
│   ├── app.py
│   └── streamlit_app.py
├── diagrams/
│   └── architecture.md
└── outputs/
    └── sample_results.md
```

---

## Installation

### Prerequisites

- Python 3.10+
- pip

### Setup

```bash
# Clone or navigate to project directory
cd OneTapp_AI_Assessment

# Create virtual environment (recommended)
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

# Install dependencies
pip install -r requirements.txt
```

### Generate Data & Database

```bash
# Step 1: Generate 1200-row FMCG dataset
python src/dataset_generator.py

# Step 2: Load into SQLite
python src/database_loader.py
```

Or let the app auto-bootstrap on first run.

---

## Usage

### Streamlit Web UI (Recommended)

**Option 1 — Double-click (opens Chrome/Edge automatically):**
```
run_app.bat
```

**Option 2 — Python launcher:**
```bash
python run_app.py
```

**Option 3 — Direct Streamlit:**
```bash
streamlit run src/streamlit_app.py
```

Then open in browser: **http://localhost:8501**

Opens a browser dashboard with:
- **Dashboard** — KPI cards, regional/product charts, monthly trends
- **AI Assistant** — Chat interface with sample question buttons
- **Analytics Explorer** — Regional, product, promotion, inventory deep-dives
- **SQL & Pipeline** — Intent detection, SQL execution, query results
- **Project Info** — Architecture, README, design document

### Interactive CLI Mode

```bash
python src/app.py
```

```
You: Did promotions increase sales?

Assistant:
**Question:** Did promotions increase sales?
**Intent:** promotion_effectiveness

**Insight:**
Yes, promotions increased sales. Promoted transactions averaged 312 units vs 245 units
without promotions — a **27.3% sales lift**.

Recommendation: Expand promotional coverage in underperforming regions...
```

### Single Question

```bash
python src/app.py -q "Which region had the highest sales?"
```

### Demo Mode (Generate Sample Results)

```bash
python src/app.py --demo
```

Output saved to `outputs/sample_results.md`.

### Optional: OpenAI Intent Detection

```bash
set OPENAI_API_KEY=your-key-here
python src/app.py --openai
```

---

## Supported Questions

| Category | Example Questions |
|----------|-------------------|
| Promotions | Did promotions increase sales? How effective were promotions? |
| Regions | Compare North and South. Which region had highest sales? |
| Products | Highest selling product? Top products by revenue? |
| Campaigns | Best campaign? Top campaigns? |
| Inventory | Which products reduced inventory? Inventory status? |
| Trends | Weekly sales trend? Monthly sales? Revenue last month? |
| Margins | Highest margin products? Average discount? |

---

## Screenshots

> **Placeholder:** Add screenshots of interactive CLI session and sample insights output here.

```
[Screenshot 1: Interactive CLI Session]
[Screenshot 2: Sample Business Insight Response]
[Screenshot 3: Architecture Diagram Render]
```

---

## Future Improvements

1. **Streamlit/Web UI** — Browser-based chat interface for business users
2. **RAG over Schema** — Embed table/column metadata for better SQL generation
3. **Query Validation Layer** — EXPLAIN-based SQL sanity checks before execution
4. **Multi-turn Conversation** — Context-aware follow-up questions
5. **Caching Layer** — Redis/in-memory cache for repeated KPI queries
6. **Authentication & RBAC** — Role-based access to sensitive metrics
7. **Export to PDF/PPT** — Automated insight report generation
8. **Real-time Data Pipeline** — Kafka/CDC integration for live dashboards

---

## Tech Stack

| Component | Technology |
|-----------|------------|
| Language | Python 3.10+ |
| Database | SQLite |
| Analytics | Pandas |
| AI (Optional) | OpenAI API |
| Architecture | Clean Architecture, OOP |

---

## Author

**OneTapp Consulting AI Engineer Assessment Submission**

Specialization: AI Engineer

---

## License

Assessment submission — for evaluation purposes only.
