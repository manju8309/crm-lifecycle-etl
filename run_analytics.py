
import sqlite3
from contextlib import closing

import pandas as pd

from src.config import BASE_DIR, DB_PATH, OUTPUT_DIR


SQL_PATH = BASE_DIR / "sql" / "analytics.sql"

RESULTS_DIR = OUTPUT_DIR / "analytics"

QUERY_NAMES = [
    "lifecycle_distribution",
    "team_workload",
    "renewal_lifetime_value",
    "source_qualification_rate",
    "high_severity_customers"
]


def run_analytics():

    if not DB_PATH.exists():
        raise FileNotFoundError(
            "Warehouse not found. Run python pipeline.py first."
        )

    RESULTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    sql_text = SQL_PATH.read_text(
        encoding="utf-8"
    )

    # Remove standalone SQL comments.
    sql_text = "\n".join(
        line for line in sql_text.splitlines()
        if not line.strip().startswith("--")
    )

    queries = [
        query.strip()
        for query in sql_text.split(";")
        if query.strip()
    ]

    if len(queries) != len(QUERY_NAMES):
        raise ValueError(
            "Expected exactly five analytics queries"
        )

    report = [
        "# CRM Lifecycle Analytics Results",
        "",
        "Reference date: 2026-11-16",
        ""
    ]

    with closing(sqlite3.connect(DB_PATH)) as conn:

        for index, (name, query) in enumerate(
            zip(QUERY_NAMES, queries),
            start=1
        ):

            result = pd.read_sql_query(
                query,
                conn
            )

            result.to_csv(
                RESULTS_DIR / f"{name}.csv",
                index=False
            )

            heading = (
                f"Question {index}: "
                f"{name.replace('_', ' ').title()}"
            )

            print("\n" + "=" * 70)
            print(heading)
            print("=" * 70)

            print(
                result.to_string(index=False)
            )

            report.extend([
                f"## {heading}",
                "",
                "```text",
                result.to_string(index=False),
                "```",
                ""
            ])

    report_path = (
        BASE_DIR / "sql" / "analytics_results.md"
    )

    report_path.write_text(
        "\n".join(report),
        encoding="utf-8"
    )

    print("\n" + "=" * 70)
    print("ANALYTICS COMPLETED SUCCESSFULLY")
    print(f"Queries executed: {len(queries)}")
    print(f"Results folder: {RESULTS_DIR}")
    print(f"Report: {report_path}")
    print("=" * 70)


if __name__ == "__main__":
    run_analytics()
