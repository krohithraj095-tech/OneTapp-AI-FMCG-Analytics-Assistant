# Architecture Diagrams — FMCG Analytics AI Assistant

OneTapp Consulting AI Engineer Assessment

---

## 1. Overall System Architecture

```mermaid
flowchart TB
    subgraph Client Layer
        BU[Business User]
        CLI[CLI App - app.py]
    end

    subgraph AI Assistant Layer
        AA[FMCG AI Assistant]
        ID[Intent Detector]
        SG[SQL Generator]
        BIG[Business Insight Generator]
    end

    subgraph Analytics Layer
        AE[Analytics Engine]
        PD[Pandas DataFrames]
    end

    subgraph Data Layer
        CSV[(sales_data.csv)]
        SQL[(SQLite - fmcg.db)]
        DDL[create_tables.sql]
        BQ[business_queries.sql]
    end

    subgraph Optional
        OAI[OpenAI API]
    end

    BU --> CLI
    CLI --> AA
    AA --> ID
    ID --> SG
    ID -.->|optional| OAI
    SG --> AE
    AE --> SQL
    AE --> PD
    PD --> BIG
    BIG --> AA
    AA --> CLI
    CLI --> BU

    CSV -->|ETL| SQL
    DDL --> SQL
    BQ --> AE
```

---

## 2. Data Flow Diagram

```mermaid
flowchart LR
    A[Raw CSV Data] --> B[Database Loader]
    B --> C[SQLite DB with Indexes]
    C --> D[SQL Query Execution]
    D --> E[Pandas DataFrame]
    E --> F[KPI Computation]
    F --> G[Insight Generation]
    G --> H[Natural Language Response]

    subgraph ETL Pipeline
        A
        B
        C
    end

    subgraph Query Pipeline
        D
        E
        F
    end

    subgraph Response Pipeline
        G
        H
    end
```

---

## 3. AI Pipeline (NL to Insight)

```mermaid
sequenceDiagram
    participant User
    participant App as app.py
    participant Assistant as FMCGAIAssistant
    participant Intent as IntentDetector
    participant SQLGen as SQLGenerator
    participant Engine as AnalyticsEngine
    participant Insight as BusinessInsightGenerator

    User->>App: Natural Language Question
    App->>Assistant: ask(question)
    Assistant->>Intent: detect(question)
    Intent-->>Assistant: QueryIntent
    Assistant->>SQLGen: generate(intent)
    SQLGen-->>Assistant: GeneratedQuery (SQL + params)
    Assistant->>Engine: execute_query(sql)
    Engine-->>Assistant: pandas DataFrame
    Assistant->>Insight: generate(intent, df)
    Insight-->>Assistant: (insight, recommendation)
    Assistant-->>App: AssistantResponse
    App-->>User: Formatted NL Response
```

---

## 4. Module Dependency Graph

```mermaid
graph TD
    app[app.py] --> ai_assistant[ai_assistant.py]
    app --> database_loader[database_loader.py]
    app --> dataset_generator[dataset_generator.py]

    ai_assistant --> analytics_engine[analytics_engine.py]
    ai_assistant --> sql_generator[sql_generator.py]

    sql_generator --> analytics_engine
    database_loader --> create_tables[create_tables.sql]

    analytics_engine --> fmcg_db[(fmcg.db)]
    database_loader --> sales_csv[sales_data.csv]
    dataset_generator --> sales_csv
```

---

## 5. Intent-to-SQL Mapping

```mermaid
flowchart TD
    Q[User Question] --> R{Rule-Based Regex Match}
    R -->|Match| I[QueryIntent Enum]
    R -->|No Match| O{OpenAI Available?}
    O -->|Yes| I
    O -->|No| U[UNKNOWN Intent]

    I --> T[SQL Template Selection]
    U --> F[Fallback Overview Query]

    T --> P[Parameterized SQL]
    F --> P
    P --> E[Execute on SQLite]
    E --> N[NL Insight]
```

---

## Design Notes

- **Separation of Concerns**: Each module has a single responsibility
- **Dependency Inversion**: AI Assistant depends on abstractions (AnalyticsEngine), not concrete DB details
- **Fail-Safe Defaults**: Unknown intents fall back to dataset overview rather than crashing
- **Optional LLM Layer**: OpenAI enhances intent detection but is never required for core functionality
