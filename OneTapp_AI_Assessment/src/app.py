"""
FMCG Analytics Assistant - CLI Application Entry Point.

WHY THIS MODULE EXISTS:
Provides the user-facing interface for the AI Assistant.
Supports interactive REPL mode and single-query batch mode.
Demonstrates end-to-end pipeline execution for assessment evaluators.
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

# Ensure src is on path for module imports
SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from ai_assistant import FMCGAIAssistant
from analytics_engine import AnalyticsEngine
from database_loader import DatabaseLoader

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent

SAMPLE_QUESTIONS = [
    "Did promotions increase sales?",
    "Compare North and South regions.",
    "Which products reduced inventory?",
    "What is the highest selling product?",
    "What was the revenue last month?",
    "Which campaign performed the best?",
    "Which region had the highest sales?",
    "What is the inventory status?",
    "How effective were promotions?",
    "Show me the weekly sales trend.",
]


def ensure_database() -> Path:
    """
    Ensure database exists; run ETL if needed.

    Returns:
        Path to SQLite database.
    """
    db_path = PROJECT_ROOT / "database" / "fmcg.db"
    csv_path = PROJECT_ROOT / "data" / "sales_data.csv"

    if not csv_path.exists():
        logger.info("Generating dataset...")
        from dataset_generator import FMCGDatasetGenerator
        FMCGDatasetGenerator(seed=42, num_rows=1200).save_to_csv(csv_path)

    if not db_path.exists():
        logger.info("Loading database...")
        loader = DatabaseLoader(
            db_path=db_path,
            csv_path=csv_path,
            schema_path=PROJECT_ROOT / "sql" / "create_tables.sql",
        )
        loader.load()

    return db_path


def create_assistant(use_openai: bool = False) -> FMCGAIAssistant:
    """Factory method to create configured AI Assistant."""
    db_path = ensure_database()
    conn = DatabaseLoader.get_connection(db_path)
    engine = AnalyticsEngine(conn)
    api_key = os.getenv("OPENAI_API_KEY")
    return FMCGAIAssistant(
        analytics_engine=engine,
        use_openai=use_openai and bool(api_key),
        api_key=api_key,
    )


def run_interactive(assistant: FMCGAIAssistant) -> None:
    """Interactive REPL for conversational analytics."""
    print("\n" + "=" * 60)
    print("  FMCG Analytics AI Assistant - OneTapp Assessment")
    print("=" * 60)
    print("\nAsk business questions in natural language.")
    print("Type 'samples' for example questions, 'quit' to exit.\n")

    while True:
        try:
            question = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not question:
            continue
        if question.lower() in ("quit", "exit", "q"):
            print("Goodbye!")
            break
        if question.lower() == "samples":
            print("\nSample questions:")
            for i, q in enumerate(SAMPLE_QUESTIONS, 1):
                print(f"  {i}. {q}")
            print()
            continue

        response = assistant.ask(question)
        print(f"\nAssistant:\n{assistant.format_response(response)}\n")
        print("-" * 60)


def run_batch(assistant: FMCGAIAssistant, questions: list[str]) -> None:
    """Process a list of questions and print results."""
    for question in questions:
        response = assistant.ask(question)
        print(assistant.format_response(response))
        print("=" * 60)


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="FMCG Analytics AI Assistant - Natural Language Business Insights"
    )
    parser.add_argument(
        "-q", "--question",
        type=str,
        help="Single question to process (non-interactive mode)",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run all sample questions and save output",
    )
    parser.add_argument(
        "--openai",
        action="store_true",
        help="Enable OpenAI intent detection (requires OPENAI_API_KEY)",
    )
    args = parser.parse_args()

    assistant = create_assistant(use_openai=args.openai)

    if args.demo:
        output_path = PROJECT_ROOT / "outputs" / "sample_results.md"
        output_path.parent.mkdir(parents=True, exist_ok=True)
        results = []
        print("\n" + "=" * 64)
        print("  FMCG Analytics AI Assistant - DEMO RESULTS")
        print("=" * 64)
        for i, q in enumerate(SAMPLE_QUESTIONS, 1):
            resp = assistant.ask(q)
            formatted = assistant.format_response(resp)
            results.append(formatted)
            print(f"\n[{i}/{len(SAMPLE_QUESTIONS)}]")
            print(formatted)
            print("-" * 64)
        content = (
            "# Sample AI Assistant Results\n\n"
            "Generated by `python src/app.py --demo`\n\n"
            + "\n\n---\n\n".join(results)
        )
        output_path.write_text(content, encoding="utf-8")
        print(f"\nDemo complete. Results saved to: {output_path}")
        return

    if args.question:
        response = assistant.ask(args.question)
        print("\n" + assistant.format_response(response) + "\n")
        return

    run_interactive(assistant)


if __name__ == "__main__":
    main()
